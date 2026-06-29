from __future__ import annotations

import argparse
import json
import math
import os
import signal
import sqlite3
import statistics
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXAPIError, OKXClient, OKXClientConfig, load_dotenv
from trading_system.live.market_features import calculate_market_features
from trading_system.live.sampling_architecture import (
    DatasetBuilder,
    SamplingEngine,
    ShadowTradeEngine,
    SignalFeatures,
    TradeEngine,
    as_event_payload,
    cointegration_score,
    structured_block_reasons,
)
from trading_system.live.trade_journal import TradeJournal
from trading_system.live.trade_memory import TradeMemory
from trading_system.shared.market_data import CandleViewData


BTC = "BTC-USDT-SWAP"
ETH = "ETH-USDT-SWAP"
SYMBOLS = {"BTC": BTC, "ETH": ETH}
STRATEGY_VERSION = "v3.1"


@dataclass
class RegressionState:
    alpha: float
    beta: float
    corr: float
    adf_pvalue: float
    hurst: float
    half_life_hours: float
    beta_jump: float
    cointegration_ok: bool
    stat_weight: float
    trend_weight: float
    engle_granger_pvalue: float = 1.0
    cointegration_score: float = 0.0
    adf_failures: int = 0
    market_state: str = "unknown"
    volatility_btc: float = 0.0
    volatility_eth: float = 0.0
    previous_adf_pvalue: float = 1.0


@dataclass
class SpreadState:
    residual: float
    robust_z: float
    entry_z: float
    stop_z: float
    expected_edge_pct: float
    expected_cost_pct: float
    market_state: str = "unknown"
    funding_adjustment_z: float = 0.0
    cost_breakdown: dict[str, float] | None = None
    sample_count: int = 0
    latest_timestamp: str = ""


@dataclass
class ManagedLeg:
    inst_id: str
    side: str
    size: float
    entry_mark: float
    leverage: int
    trade_id: str


@dataclass
class ManagedTrade:
    trade_id: str
    mode: str
    opened_at: str
    entry_z: float
    tranche: int
    regression: RegressionState
    legs: list[ManagedLeg]
    risk_actions: list[str] | None = None


class DualCoreArbitrageEvolverV3:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.client = OKXClient(
            config=OKXClientConfig(
                simulated_trading=True,
                timeout=args.timeout,
                max_retries=args.max_retries,
                retry_delay_seconds=args.retry_delay_seconds,
            )
        )
        self.journal = TradeJournal(args.log_dir)
        self.memory = TradeMemory(args.memory_db)
        self.trade_engine = TradeEngine(args.trade_cointegration_score)
        self.sampling_engine = SamplingEngine(
            args.sampling_budget_path,
            args.daily_sample_budget,
            args.sampling_dedup_window_seconds,
            args.sampling_max_samples_per_bucket_per_hour,
        )
        self.shadow_trade_engine = ShadowTradeEngine(args.shadow_samples_path)
        self.dataset_builder = DatasetBuilder(args.dataset_path)
        self.stop_requested = False
        self.instrument_specs: dict[str, dict[str, float | str]] = {}
        self.candle_cache: dict[tuple[str, str, int], tuple[float, list[CandleViewData]]] = {}
        self.position_cache: tuple[float, list[dict[str, Any]]] = (0.0, [])
        self.mark_price_cache: dict[str, tuple[float, float]] = {}
        self.book_cost_cache: dict[tuple[str, str], tuple[float, dict[str, float]]] = {}
        self.api_error_backoff: dict[str, float] = {}
        self.api_cooldown_until = 0.0
        self.api_cooldown_reason = ""
        self.metric_history: dict[str, list[float]] = {"hurst": [], "half_life": [], "adf": [], "eg": [], "beta": []}
        self.managed: ManagedTrade | None = self._load_state()
        self.last_beta = 0.0
        self.last_adf_pvalue = 1.0
        self.adf_consecutive_failures = 0
        self.last_engle_granger_pvalue = 1.0
        self.last_full_cointegration_at = datetime.min.replace(tzinfo=UTC)
        self.cointegration_frozen = False
        self.cointegration_tests_available = True
        self.last_param_eval_date = ""
        self.shadow_state = self._load_shadow_state()
        self.loop_error_count = 0
        self.last_error: str | None = None
        self.degraded = False

    def run(self) -> None:
        self._assert_demo_mode()
        started = datetime.now()
        deadline = started + timedelta(seconds=self.args.duration_seconds)
        self.journal.event(
            "dual_core_started",
            strategy="双核套利进化者 V3.1 - 真实协整风控版",
            simulated_trading=True,
            started_at=started.isoformat(timespec="seconds"),
            deadline=deadline.isoformat(timespec="seconds"),
            strategy_version=STRATEGY_VERSION,
            risk_model="real_adf_engle_granger_dynamic_half_life_order_book_cost",
        )
        self._write_runtime_state(started, deadline)
        while datetime.now() < deadline and not self.stop_requested:
            try:
                self._maybe_daily_parameter_review()
                btc_1h = self._fetch_candles(BTC, self.args.signal_bar, self.args.regression_window_hours)
                eth_1h = self._fetch_candles(ETH, self.args.signal_bar, self.args.regression_window_hours)
                if len(btc_1h) < 120 or len(eth_1h) < 120:
                    self.journal.event("dual_core_brain", mode="v3_wait_data", action="等待数据", btc=len(btc_1h), eth=len(eth_1h))
                    time.sleep(self.args.poll_seconds)
                    continue
                regression = self._regression_state(btc_1h, eth_1h)
                spread_btc = btc_1h
                spread_eth = eth_1h
                if self.args.sampling_mode and self.args.sampling_intrabar_spread:
                    btc_1m = self._fetch_candles(BTC, self.args.entry_bar, self.args.sampling_z_window_minutes)
                    eth_1m = self._fetch_candles(ETH, self.args.entry_bar, self.args.sampling_z_window_minutes)
                    if len(btc_1m) >= 80 and len(eth_1m) >= 80:
                        spread_btc = btc_1m
                        spread_eth = eth_1m
                spread = self._spread_state(spread_btc, spread_eth, regression)
                positions = self._fetch_positions()
                if self.managed or positions:
                    self._manage_existing(regression, spread, positions)
                else:
                    opened = self._try_stat_arb(regression, spread)
                    if not opened:
                        self._try_trend_enhancement(regression)
                self.loop_error_count = 0
                self.last_error = None
                self.degraded = False
                self._write_runtime_state(started, deadline)
                time.sleep(self.args.poll_seconds)
            except KeyboardInterrupt:
                self.stop_requested = True
            except Exception as exc:
                self.loop_error_count += 1
                self.last_error = f"{type(exc).__name__}: {exc}"
                self.degraded = True
                self._log_api_error("dual_core_loop", exc, event="dual_core_exception")
                self._write_runtime_state(started, deadline, status="degraded")
                time.sleep(self.args.error_sleep_seconds)
        self.journal.event("dual_core_stopped", strategy_version=STRATEGY_VERSION, stopped_at=datetime.now().isoformat(timespec="seconds"))

    def _try_stat_arb(self, regression: RegressionState, spread: SpreadState) -> bool:
        why = []
        cost_multiple = self.args.cost_coverage_multiple
        side_btc = "sell" if spread.robust_z > 0 else "buy"
        side_eth = "buy" if spread.robust_z > 0 else "sell"
        if not regression.cointegration_ok:
            why.append("cointegration_filter_failed")
        if not self.cointegration_tests_available:
            why.append("real_cointegration_test_unavailable")
        if regression.adf_failures >= self.args.max_adf_failures:
            why.append("adf_failed_twice")
        if regression.beta_jump > self.args.max_beta_jump:
            why.append("beta_jump_too_large")
        if abs(spread.robust_z) < spread.entry_z:
            why.append("z_not_extreme")
        cost_breakdown = self._expected_pair_cost_breakdown(side_btc, side_eth, self.args.slippage_probe_notional)
        live_cost_pct = cost_breakdown["total"]
        if spread.expected_edge_pct <= cost_multiple * live_cost_pct:
            why.append(f"edge_less_than_{cost_multiple:g}x_cost")
        if self._api_cooldown_active():
            why.append("api_degraded_cooldown")
        if self._circuit_breaker_active():
            why.append("circuit_breaker_active")
        features = SignalFeatures(
            timestamp=spread.latest_timestamp,
            symbol="BTC/ETH",
            spread=spread.residual,
            zscore=spread.robust_z,
            entry_z=spread.entry_z,
            p_value=regression.engle_granger_pvalue,
            cointegration_score=regression.cointegration_score,
            volatility=(regression.volatility_btc + regression.volatility_eth) / 2,
        )
        trade_decision = self.trade_engine.decide(features, why)
        sampling_decision = self.sampling_engine.decide(features)
        if sampling_decision.sample_required or trade_decision.reasons:
            if "near_miss_zscore" in sampling_decision.reasons:
                sample_type = "near_miss"
            elif "borderline_cointegration_score" in sampling_decision.reasons:
                sample_type = "borderline"
            else:
                sample_type = "rejected_market_state"
            self._record_shadow_sample(
                sample_type,
                features,
                sampling_decision if sampling_decision.sample_required else trade_decision,
                route="stat_arb",
                strategy_branch="stat_arb",
                label_target="mean_reversion",
                direction="short_btc_long_eth" if spread.robust_z > 0 else "long_btc_short_eth",
                beta=regression.beta,
                block_reason=why,
            )
        recent_stats = self._recent_closed_stats()
        self.journal.event(
            "dual_core_brain",
            strategy_version=STRATEGY_VERSION,
            mode="stat_arb",
            action="WAIT" if why else "OPEN_PAIR",
            z_score=spread.robust_z,
            entry_z=spread.entry_z,
            stop_z=spread.stop_z,
            alpha=regression.alpha,
            beta=regression.beta,
            corr=regression.corr,
            adf_pvalue=regression.adf_pvalue,
            engle_granger_pvalue=regression.engle_granger_pvalue,
            cointegration_score=regression.cointegration_score,
            adf_failures=regression.adf_failures,
            hurst=regression.hurst,
            half_life_hours=regression.half_life_hours,
            market_state=regression.market_state,
            stat_weight=regression.stat_weight,
            expected_edge_pct=spread.expected_edge_pct,
            expected_cost_pct=live_cost_pct,
            required_edge_pct=cost_multiple * live_cost_pct,
            cost_coverage_multiple=cost_multiple,
            sampling_mode=bool(self.args.sampling_mode),
            spread_bar=self.args.entry_bar if self.args.sampling_mode and self.args.sampling_intrabar_spread else self.args.signal_bar,
            spread_sample_count=spread.sample_count,
            spread_latest_timestamp=spread.latest_timestamp,
            funding_adjustment_z=spread.funding_adjustment_z,
            cost_breakdown=cost_breakdown,
            beta_jump=regression.beta_jump,
            cointegration_frozen=self.cointegration_frozen,
            consecutive_losses=recent_stats.get("consecutive_losses", 0),
            today_pnl_pct=recent_stats.get("today_pnl_pct", 0.0),
            why=",".join(why) if why else "log residual is outside robust dynamic threshold",
            **as_event_payload(trade_decision),
        )
        if trade_decision.reasons:
            return False
        if not self._trade_execution_safety_check(features, trade_decision, source="trade_engine"):
            return False
        equity = self._account_equity()
        risk_amount = equity * self.args.stat_risk_fraction
        tranche_fraction = self._tranche_fraction(abs(spread.robust_z), spread.entry_z, current_tranche=0)
        gross_notional = min(
            risk_amount / max(self.args.stat_stop_distance_pct, 0.001),
            equity * self.args.stat_max_gross_leverage * regression.stat_weight,
        ) * tranche_fraction
        gross_notional = max(0.0, gross_notional)
        min_gross_notional = equity * self.args.min_gross_notional_equity_fraction
        if gross_notional <= min_gross_notional:
            self.journal.event(
                "dual_core_signal_rejected",
                strategy_version=STRATEGY_VERSION,
                reason="notional_too_small",
                gross_notional=gross_notional,
                min_gross_notional=min_gross_notional,
                sampling_mode=bool(self.args.sampling_mode),
            )
            return False
        trade_id = self._trade_id("v3pa")
        btc_mark = self._mark_price(BTC)
        eth_mark = self._mark_price(ETH)
        btc_weight, eth_weight = self._volatility_neutral_weights(regression)
        btc_notional = gross_notional * btc_weight
        eth_notional = gross_notional * eth_weight
        leverage = self._stat_leverage(gross_notional, equity)
        opened_tranche = 1 if tranche_fraction < 0.99 else 3
        legs: list[ManagedLeg] = []
        try:
            legs.append(self._open_leg(trade_id, BTC, side_btc, btc_notional, btc_mark, leverage, self._source_name("stat_arb"), opened_tranche))
            legs.append(self._open_leg(trade_id, ETH, side_eth, eth_notional, eth_mark, leverage, self._source_name("stat_arb"), opened_tranche))
        except Exception as exc:
            self.journal.event(
                "dual_core_pair_open_failed",
                strategy_version=STRATEGY_VERSION,
                trade_id=trade_id,
                opened_legs=[asdict(leg) for leg in legs],
                action="reduce_only_cleanup_opened_legs",
                error=str(exc),
            )
            self._close_specific_legs(legs, "pair_open_failed_single_leg_protection")
            raise
        self.managed = ManagedTrade(
            trade_id=trade_id,
            mode="stat_arb",
            opened_at=datetime.now().isoformat(timespec="seconds"),
            entry_z=spread.robust_z,
            tranche=opened_tranche,
            regression=regression,
            legs=legs,
        )
        self._save_state(self.managed)
        self.journal.event(
            "dual_core_position_opened",
            strategy_version=STRATEGY_VERSION,
            trade=asdict(self.managed),
            reason="stat_arb_log_residual_v3_1_sampling" if self.args.sampling_mode else "stat_arb_log_residual_v3_1",
            sampling_mode=bool(self.args.sampling_mode),
        )
        self._record_trade_sample(
            features,
            route="stat_arb",
            strategy_branch="stat_arb",
            label_target="mean_reversion",
            direction="short_btc_long_eth" if spread.robust_z > 0 else "long_btc_short_eth",
            beta=regression.beta,
        )
        return True

    def _try_trend_enhancement(self, regression: RegressionState) -> bool:
        if regression.trend_weight <= 0 or self._circuit_breaker_active():
            return False
        if self._api_cooldown_active():
            self.journal.event(
                "dual_core_brain",
                strategy_version=STRATEGY_VERSION,
                mode="api_cooldown",
                action="WAIT",
                why="api_degraded_cooldown",
                cooldown_seconds=round(self._api_cooldown_remaining(), 1),
                cooldown_reason=self.api_cooldown_reason,
            )
            return False
        candidates: list[dict[str, Any]] = []
        for symbol, inst_id in SYMBOLS.items():
            one_h = self._fetch_candles(inst_id, self.args.signal_bar, 80)
            one_m = self._fetch_candles(inst_id, self.args.entry_bar, 40)
            if len(one_h) < 40 or len(one_m) < 10:
                continue
            features = calculate_market_features(one_h)
            closes = [item.close for item in one_h]
            highs = [item.high for item in one_h]
            lows = [item.low for item in one_h]
            ema_slope = features.ema20 - self._ema(closes[:-5], 20)
            donchian_high = max(highs[-21:-1])
            donchian_low = min(lows[-21:-1])
            adx_value = self._adx(one_h, 14)
            median_volume = statistics.median([item.volume for item in one_h[-20:]])
            volume_ratio = one_h[-1].volume / max(median_volume, 1e-9)
            volume_ok = volume_ratio >= 1.0
            mark = self._mark_price(inst_id)
            side = ""
            four_hour_return = one_h[-1].close / max(one_h[-5].close, 1e-9) - 1 if len(one_h) >= 5 else 0.0
            trend_detected = adx_value > self.args.trend_detection_adx or ema_slope > 0
            buy_breakout = mark > features.ema20 + 1.5 * features.atr and ema_slope > 0 and four_hour_return > 0 and one_h[-1].close > donchian_high
            sell_breakout = mark < features.ema20 - 1.5 * features.atr and ema_slope < 0 and four_hour_return < 0 and one_h[-1].close < donchian_low
            trend_confirmed = volume_ok and (buy_breakout or sell_breakout)
            signal_features = SignalFeatures(
                timestamp=str(one_h[-1].timestamp),
                symbol=symbol,
                spread=mark - features.ema20,
                zscore=(mark - features.ema20) / max(features.atr, 1e-9),
                entry_z=1.0,
                p_value=regression.engle_granger_pvalue,
                cointegration_score=regression.cointegration_score,
                volatility=features.atr / max(mark, 1e-9),
                adx=adx_value,
                ema_slope=ema_slope,
                volume_ratio=volume_ratio,
                trend_detected=trend_detected,
                trend_confirmed=trend_confirmed,
            )
            if trend_detected and not trend_confirmed:
                decision = self.sampling_engine.decide(signal_features)
                self._record_shadow_sample(
                    "shadow_trend",
                    signal_features,
                    decision,
                    route="trend_enhancement",
                    strategy_branch="trend",
                    label_target="trend_continuation",
                    direction="trend_pending",
                    block_reason=["trend_not_confirmed", "volume_not_confirmed", "breakout_not_confirmed"],
                )
            if trend_confirmed and buy_breakout and adx_value >= self.args.min_adx:
                side = "buy"
            elif trend_confirmed and sell_breakout and adx_value >= self.args.min_adx:
                side = "sell"
            self.journal.event(
                "dual_core_brain",
                strategy_version=STRATEGY_VERSION,
                mode="trend_enhancement",
                symbol=symbol,
                action="WAIT" if not side else ("BUY" if side == "buy" else "SELL"),
                mark_price=mark,
                ema20=features.ema20,
                atr=features.atr,
                ema_slope=ema_slope,
                adx=adx_value,
                volume_ok=volume_ok,
                volume_ratio=volume_ratio,
                trend_detected=trend_detected,
                trend_confirmed=trend_confirmed,
                four_hour_return=four_hour_return,
            )
            if not side:
                continue
            strength = abs((mark - features.ema20) / max(features.atr, 1e-9)) + adx_value / 100 + abs(four_hour_return) * 10
            candidates.append(
                {
                    "symbol": symbol,
                    "inst_id": inst_id,
                    "side": side,
                    "mark": mark,
                    "features": features,
                    "signal_features": signal_features,
                    "strength": strength,
                }
            )
        if not candidates:
            return False
        candidates.sort(key=lambda item: item["strength"], reverse=True)
        chosen = candidates[0]
        equity = self._account_equity()
        risk_amount = equity * self.args.trend_risk_fraction
        features = chosen["features"]
        mark = float(chosen["mark"])
        stop_distance = max(features.atr * 1.5 / max(mark, 1e-9), 0.003)
        notional = min(risk_amount / stop_distance, equity * self.args.trend_max_gross_leverage * regression.trend_weight)
        if notional <= equity * 0.02:
            return False
        leverage = self._trend_leverage(regression, features, mark)
        trade_id = self._trade_id("v31tr")
        trend_decision = self.trade_engine.decide(chosen["signal_features"], [])
        if not self._trade_execution_safety_check(chosen["signal_features"], trend_decision, source="trade_engine"):
            return False
        leg = self._open_leg(trade_id, str(chosen["inst_id"]), str(chosen["side"]), notional, mark, leverage, "dual_core_v3_1_trend", 1)
        self.managed = ManagedTrade(
            trade_id=trade_id,
            mode="trend",
            opened_at=datetime.now().isoformat(timespec="seconds"),
            entry_z=0.0,
            tranche=1,
            regression=regression,
            legs=[leg],
        )
        self._save_state(self.managed)
        self.journal.event("dual_core_position_opened", strategy_version=STRATEGY_VERSION, trade=asdict(self.managed), reason="trend_enhancement_v3_1_single_strongest_asset")
        trend_features = chosen["signal_features"]
        self._record_trade_sample(
            trend_features,
            route="trend_enhancement",
            strategy_branch="trend",
            label_target="trend_continuation",
            direction=str(chosen["side"]),
        )
        return True

    def _manage_existing(self, regression: RegressionState, spread: SpreadState, positions: list[dict[str, Any]]) -> None:
        if self.managed is None:
            self.managed = self._managed_from_positions(positions, regression)
            self._save_state(self.managed)
        if self.managed is None:
            return
        mark_prices = {BTC: self._mark_price(BTC), ETH: self._mark_price(ETH)}
        pnl = self._portfolio_pnl(mark_prices)
        equity = self._account_equity()
        age = self._age_seconds(self.managed.opened_at)
        self._sync_trade_memory_metrics(mark_prices, age)
        reason = ""
        if self.managed.mode == "stat_arb":
            if abs(spread.robust_z) <= self.args.exit_z:
                reason = "z_mean_reversion"
            elif self._should_take_profit_early(pnl, equity, spread):
                reason = "adaptive_profit_lock"
            elif abs(spread.robust_z) >= max(spread.stop_z, spread.entry_z + 1.0):
                reason = "spread_stop_z"
            elif not regression.cointegration_ok:
                reason = "cointegration_lost"
            elif self._should_exit_before_funding(spread):
                reason = "funding_unfavorable_after_half_reversion"
            elif age >= self._dynamic_time_stop_seconds(regression):
                reason = "dynamic_half_life_time_stop"
            elif self._adf_rapidly_deteriorated(regression):
                actions = self.managed.risk_actions or []
                if "adf_rapid_deterioration_half_reduce" not in actions:
                    self._reduce_positions(positions, 0.5, "adf_rapid_deterioration_half_reduce")
                    actions.append("adf_rapid_deterioration_half_reduce")
                    self.managed.risk_actions = actions
                    self._save_state(self.managed)
        if not reason and pnl <= -equity * self.args.portfolio_stop_fraction:
            reason = "portfolio_loss_stop"
        if not reason and self._liquidation_distance_danger(positions, mark_prices):
            reason = "liquidation_distance_stop"
        if not reason and self.managed.mode != "stat_arb" and age >= self.args.time_stop_seconds:
            reason = "time_stop"
        if not reason and self.managed.mode == "stat_arb":
            self._maybe_add_tranche(regression, spread, mark_prices)
        self.journal.event(
            "position_heartbeat",
            strategy_version=STRATEGY_VERSION,
            inst_id="DUAL_CORE_V3",
            positions=[self._position_summary(item) for item in positions],
            position={
                "mode": self.managed.mode,
                "tradeId": self.managed.trade_id,
                "ageSeconds": age,
                "zScore": spread.robust_z,
                "entryZ": spread.entry_z,
                "pnl": pnl,
                "markPrices": mark_prices,
                "reasonCandidate": reason,
                "dynamicTimeStopSeconds": self._dynamic_time_stop_seconds(regression) if self.managed.mode == "stat_arb" else self.args.time_stop_seconds,
            },
        )
        if reason:
            self._close_all_positions(reason)

    def _open_leg(
        self,
        trade_id: str,
        inst_id: str,
        side: str,
        notional: float,
        mark: float,
        leverage: int,
        source: str,
        tranche: int,
    ) -> ManagedLeg:
        self._set_leverage(inst_id, leverage, side)
        size = self._notional_to_size(inst_id, notional, mark)
        response = self.client.place_order(
            inst_id=inst_id,
            side=side,
            size=size,
            order_type="market",
            margin_mode=self.args.margin_mode,
            client_order_id=self._client_order_id("v3op", inst_id),
            pos_side=self._pos_side(side),
        )
        leg_trade_id = self._leg_trade_id(trade_id, tranche, inst_id)
        features = calculate_market_features(self._fetch_candles(inst_id, self.args.signal_bar, 80))
        self.memory.open_trade(
            trade_id=leg_trade_id,
            symbol=inst_id,
            direction=side,
            leverage=float(leverage),
            entry_price=mark,
            stop_loss_price=0.0,
            take_profit_price=0.0,
            signal_source=source,
            ema=features.ema,
            ema20=features.ema20,
            ema60=features.ema60,
            rsi=features.rsi,
            atr=features.atr,
            volume=features.volume,
            funding_rate=self._funding_rate(inst_id),
            oi_change=0.0,
            raw_json=json.dumps({"notional": notional, "mark": mark, "tranche": tranche, "response": response}, ensure_ascii=False),
        )
        self.journal.event(
            "dual_core_order_sent",
            strategy_version=STRATEGY_VERSION,
            inst_id=inst_id,
            side=side,
            size=size,
            notional=notional,
            leverage=leverage,
            tranche=tranche,
            leg_trade_id=leg_trade_id,
            response=response,
        )
        return ManagedLeg(inst_id=inst_id, side=side, size=float(size), entry_mark=mark, leverage=leverage, trade_id=leg_trade_id)

    def _close_all_positions(self, reason: str) -> None:
        positions = self._fetch_positions()
        mark_prices = {BTC: self._mark_price(BTC), ETH: self._mark_price(ETH)}
        for position in positions:
            pos = self._to_float(position.get("pos"))
            if pos == 0:
                continue
            inst_id = str(position.get("instId"))
            pos_side = str(position.get("posSide") or "").lower()
            side = "sell" if pos_side in {"long", "net"} and pos > 0 else "buy"
            response = self.client.place_order(
                inst_id=inst_id,
                side=side,
                size=self._format_size(abs(pos)),
                order_type="market",
                margin_mode=str(position.get("mgnMode") or self.args.margin_mode),
                client_order_id=self._client_order_id("v3cl", inst_id),
                pos_side=pos_side if pos_side in {"long", "short"} else None,
                reduce_only=True,
            )
            pnl = self._to_float(position.get("upl"))
            self.journal.event("dual_core_position_closed", strategy_version=STRATEGY_VERSION, inst_id=inst_id, reason=reason, mark_price=mark_prices.get(inst_id), pnl=pnl, response=response)
            if self.managed:
                for leg in self.managed.legs:
                    if leg.inst_id == inst_id:
                        self.memory.close_trade(
                            leg.trade_id,
                            exit_price=mark_prices.get(inst_id, 0.0),
                            final_pnl=self._leg_unrealized_pnl(leg, mark_prices),
                        )
        self.managed = None
        self._save_state(None)

    def _close_specific_legs(self, legs: list[ManagedLeg], reason: str) -> None:
        mark_prices = {BTC: self._mark_price(BTC), ETH: self._mark_price(ETH)}
        for leg in legs:
            close_side = "sell" if leg.side == "buy" else "buy"
            try:
                response = self.client.place_order(
                    inst_id=leg.inst_id,
                    side=close_side,
                    size=self._format_size(abs(leg.size)),
                    order_type="market",
                    margin_mode=self.args.margin_mode,
                    client_order_id=self._client_order_id("v31lg", leg.inst_id),
                    pos_side=self._pos_side(leg.side),
                    reduce_only=True,
                )
                self.journal.event(
                    "dual_core_leg_cleanup_sent",
                    strategy_version=STRATEGY_VERSION,
                    inst_id=leg.inst_id,
                    reason=reason,
                    response=response,
                )
                self.memory.close_trade(
                    leg.trade_id,
                    exit_price=mark_prices.get(leg.inst_id, 0.0),
                    final_pnl=self._leg_unrealized_pnl(leg, mark_prices),
                )
            except Exception as exc:
                self.journal.event(
                    "dual_core_leg_cleanup_failed",
                    strategy_version=STRATEGY_VERSION,
                    inst_id=leg.inst_id,
                    reason=reason,
                    error=str(exc),
                )

    def _regression_state(self, btc: list[CandleViewData], eth: list[CandleViewData]) -> RegressionState:
        x = [math.log(item.close) for item in btc[-self.args.regression_window_hours:]]
        y = [math.log(item.close) for item in eth[-self.args.regression_window_hours:]]
        alpha, beta = self._ridge_ols(y, x, self.args.ridge_lambda)
        residuals = [xv - alpha - beta * yv for xv, yv in zip(x, y)]
        corr = self._corr(x, y)
        half_life_raw = self._half_life(residuals)
        hurst_raw = self._hurst(residuals)
        adf_raw, engle_granger_raw = self._cointegration_tests(x, y, residuals)
        half_life = self._smoothed_metric("half_life", half_life_raw, 9)
        hurst = self._smoothed_metric("hurst", hurst_raw, 9)
        adf_pvalue = self._smoothed_metric("adf", adf_raw, 5)
        engle_granger_pvalue = self._smoothed_metric("eg", engle_granger_raw, 3)
        coint_score = cointegration_score(engle_granger_pvalue)
        if adf_pvalue >= self.args.max_adf_pvalue:
            self.adf_consecutive_failures += 1
        else:
            self.adf_consecutive_failures = 0
        beta_jump = abs(beta - self.last_beta) / abs(self.last_beta) if self.last_beta else 0.0
        self.last_beta = beta
        btc_features = calculate_market_features(btc[-80:])
        eth_features = calculate_market_features(eth[-80:])
        volatility_btc = btc_features.atr / max(btc[-1].close, 1e-9)
        volatility_eth = eth_features.atr / max(eth[-1].close, 1e-9)
        market_state = self._market_state(volatility_btc, volatility_eth, beta_jump, corr)
        cointegration_ok = (
            corr > self.args.min_corr
            and adf_pvalue < self.args.max_adf_pvalue
            and coint_score > self.args.trade_cointegration_score
            and hurst < self.args.max_hurst
            and self.args.min_half_life_hours <= half_life <= self.args.max_half_life_hours
            and self.adf_consecutive_failures < self.args.max_adf_failures
        )
        if beta_jump > self.args.max_beta_jump:
            cointegration_ok = False
        if self.cointegration_tests_available and cointegration_ok:
            self.cointegration_frozen = False
            self.last_full_cointegration_at = datetime.now(UTC)
        elif not self.cointegration_tests_available:
            self.cointegration_frozen = True
        elif self.adf_consecutive_failures >= self.args.max_adf_failures:
            self.cointegration_frozen = True
        if self.cointegration_frozen:
            stat_weight = 0.0
        elif market_state == "stable":
            stat_weight = 0.85
        elif market_state == "medium":
            stat_weight = 0.60
        else:
            stat_weight = 0.0
        trend_weight = min(self.args.trend_max_weight, max(0.0, 1.0 - stat_weight))
        previous_adf_pvalue = self.last_adf_pvalue
        state = RegressionState(
            alpha,
            beta,
            corr,
            adf_pvalue,
            hurst,
            half_life,
            beta_jump,
            cointegration_ok and not self.cointegration_frozen,
            stat_weight,
            trend_weight,
            engle_granger_pvalue=engle_granger_pvalue,
            cointegration_score=coint_score,
            adf_failures=self.adf_consecutive_failures,
            market_state=market_state,
            volatility_btc=volatility_btc,
            volatility_eth=volatility_eth,
            previous_adf_pvalue=previous_adf_pvalue,
        )
        self.last_adf_pvalue = adf_pvalue
        self.last_engle_granger_pvalue = engle_granger_pvalue
        return state

    def _spread_state(self, btc: list[CandleViewData], eth: list[CandleViewData], regression: RegressionState) -> SpreadState:
        x = [math.log(item.close) for item in btc[-self.args.z_window_hours:]]
        y = [math.log(item.close) for item in eth[-self.args.z_window_hours:]]
        residuals = [xv - regression.alpha - regression.beta * yv for xv, yv in zip(x, y)]
        residual = residuals[-1]
        median = statistics.median(residuals)
        mad = statistics.median([abs(item - median) for item in residuals]) or 1e-9
        robust_z = (residual - median) / (1.4826 * mad)
        abs_z = sorted(abs(item - median) / (1.4826 * mad) for item in residuals)
        q95 = abs_z[min(len(abs_z) - 1, int(len(abs_z) * 0.95))]
        side_btc = "sell" if robust_z > 0 else "buy"
        side_eth = "buy" if robust_z > 0 else "sell"
        funding_adjustment = self._funding_entry_adjustment(side_btc, side_eth)
        entry_z, stop_z = self._market_adjusted_thresholds(q95, regression.market_state, funding_adjustment)
        edge = abs(robust_z) - self.args.exit_z
        expected_edge_pct = max(0.0, edge * self.args.edge_per_z_pct)
        cost_breakdown = self._expected_pair_cost_breakdown(side_btc, side_eth, self.args.slippage_probe_notional)
        return SpreadState(
            residual,
            robust_z,
            entry_z,
            stop_z,
            expected_edge_pct,
            cost_breakdown["total"],
            market_state=regression.market_state,
            funding_adjustment_z=funding_adjustment,
            cost_breakdown=cost_breakdown,
            sample_count=len(residuals),
            latest_timestamp=str(btc[-1].timestamp if btc else ""),
        )

    def _ridge_ols(self, y: list[float], x: list[float], ridge: float) -> tuple[float, float]:
        y_mean = sum(y) / len(y)
        x_mean = sum(x) / len(x)
        var_y = sum((item - y_mean) ** 2 for item in y)
        cov = sum((yv - y_mean) * (xv - x_mean) for xv, yv in zip(x, y))
        beta = cov / (var_y + ridge) if var_y else 0.0
        alpha = x_mean - beta * y_mean
        return alpha, beta

    def _half_life(self, residuals: list[float]) -> float:
        if len(residuals) < 20:
            return 999.0
        lag = residuals[:-1]
        delta = [residuals[i] - residuals[i - 1] for i in range(1, len(residuals))]
        _, beta = self._ridge_ols(lag, delta, 1e-9)
        if beta >= 0:
            return 999.0
        return max(0.0, -math.log(2) / beta)

    def _hurst(self, values: list[float]) -> float:
        if len(values) < 80:
            return 0.5
        lags = [2, 4, 8, 16, 32]
        tau = []
        for lag in lags:
            diffs = [values[i] - values[i - lag] for i in range(lag, len(values))]
            std = statistics.pstdev(diffs) if len(diffs) > 2 else 0.0
            if std > 0:
                tau.append((math.log(lag), math.log(std)))
        if len(tau) < 2:
            return 0.5
        xs, ys = zip(*tau)
        _, slope = self._ridge_ols(list(xs), list(ys), 1e-9)
        return max(0.0, min(1.0, slope))

    def _cointegration_tests(self, x: list[float], y: list[float], residuals: list[float]) -> tuple[float, float]:
        try:
            from statsmodels.tsa.stattools import adfuller, coint  # type: ignore

            adf_pvalue = float(adfuller(residuals, autolag="AIC")[1])
            engle_granger_pvalue = float(coint(x, y, autolag="AIC")[1])
            self.cointegration_tests_available = True
            return adf_pvalue, engle_granger_pvalue
        except Exception as exc:
            self.journal.event("cointegration_test_unavailable", strategy_version=STRATEGY_VERSION, error=str(exc), action="freeze_new_stat_arb_entries")
            self.cointegration_tests_available = False
            return 1.0, 1.0

    def _market_state(self, volatility_btc: float, volatility_eth: float, beta_jump: float, corr: float) -> str:
        avg_vol = (volatility_btc + volatility_eth) / 2
        if corr < self.args.min_corr or beta_jump > self.args.max_beta_jump:
            return "unstable"
        if avg_vol <= self.args.low_volatility_pct and beta_jump <= self.args.max_beta_jump * 0.5:
            return "stable"
        if avg_vol <= self.args.high_volatility_pct and beta_jump <= self.args.max_beta_jump:
            return "medium"
        return "high_volatility"

    def _market_adjusted_thresholds(self, q95: float, market_state: str, funding_adjustment: float) -> tuple[float, float]:
        if self.args.sampling_mode:
            if market_state == "stable":
                low, high = self.args.sampling_min_entry_z, min(self.args.sampling_max_entry_z, 1.0)
                stop = self._clip(self.args.stop_z - 0.5, 2.6, 3.2)
            elif market_state == "medium":
                low, high = max(self.args.sampling_min_entry_z, 0.9), self.args.sampling_max_entry_z
                stop = self._clip(self.args.stop_z - 0.3, 2.8, 3.4)
            else:
                low, high = max(self.args.sampling_min_entry_z, 1.0), min(1.4, self.args.sampling_max_entry_z + 0.2)
                stop = self._clip(self.args.stop_z, 3.0, 3.6)
            entry = self._clip(q95, low, high)
            return self._clip(entry + funding_adjustment, self.args.sampling_min_entry_z, self.args.sampling_max_entry_z), stop
        if market_state == "stable":
            entry = self._clip(q95, 1.8, 2.1)
            stop = self._clip(self.args.stop_z - 0.2, 3.2, 3.5)
        elif market_state == "medium":
            entry = self._clip(q95, 2.1, 2.4)
            stop = self._clip(self.args.stop_z, 3.5, 3.8)
        else:
            entry = self._clip(q95, 2.4, 2.8)
            stop = self._clip(self.args.stop_z + 0.4, 3.8, 4.2)
        return self._clip(entry + funding_adjustment, self.args.min_entry_z, self.args.max_entry_z), stop

    def _smoothed_metric(self, name: str, value: float, window: int) -> float:
        history = self.metric_history.setdefault(name, [])
        if math.isfinite(value):
            history.append(value)
        del history[:-window]
        if not history:
            return value
        return statistics.median(history)

    def _corr(self, a: list[float], b: list[float]) -> float:
        if len(a) != len(b) or len(a) < 3:
            return 0.0
        am = sum(a) / len(a)
        bm = sum(b) / len(b)
        cov = sum((x - am) * (y - bm) for x, y in zip(a, b))
        av = math.sqrt(sum((x - am) ** 2 for x in a))
        bv = math.sqrt(sum((y - bm) ** 2 for y in b))
        return cov / (av * bv) if av and bv else 0.0

    def _adx(self, candles: list[CandleViewData], period: int = 14) -> float:
        if len(candles) < period * 2 + 1:
            return 0.0
        plus_dm: list[float] = []
        minus_dm: list[float] = []
        true_ranges: list[float] = []
        for index in range(1, len(candles)):
            current = candles[index]
            previous = candles[index - 1]
            up_move = current.high - previous.high
            down_move = previous.low - current.low
            plus_dm.append(up_move if up_move > down_move and up_move > 0 else 0.0)
            minus_dm.append(down_move if down_move > up_move and down_move > 0 else 0.0)
            true_ranges.append(
                max(
                    current.high - current.low,
                    abs(current.high - previous.close),
                    abs(current.low - previous.close),
                )
            )
        dx_values: list[float] = []
        for index in range(period, len(true_ranges) + 1):
            tr = sum(true_ranges[index - period:index])
            if tr <= 0:
                continue
            plus_di = 100 * sum(plus_dm[index - period:index]) / tr
            minus_di = 100 * sum(minus_dm[index - period:index]) / tr
            denom = plus_di + minus_di
            if denom > 0:
                dx_values.append(100 * abs(plus_di - minus_di) / denom)
        return sum(dx_values[-period:]) / min(period, len(dx_values)) if dx_values else 0.0

    def _portfolio_pnl(self, mark_prices: dict[str, float]) -> float:
        if not self.managed:
            return 0.0
        pnl = 0.0
        for leg in self.managed.legs:
            pnl += self._leg_unrealized_pnl(leg, mark_prices)
        return pnl

    def _leg_unrealized_pnl(self, leg: ManagedLeg, mark_prices: dict[str, float]) -> float:
        mark = mark_prices.get(leg.inst_id, leg.entry_mark)
        notional = self._size_notional(leg.inst_id, leg.size, leg.entry_mark)
        direction = 1 if leg.side == "buy" else -1
        return notional * direction * ((mark - leg.entry_mark) / max(leg.entry_mark, 1e-9))

    def _sync_trade_memory_metrics(self, mark_prices: dict[str, float], holding_seconds: float) -> None:
        if not self.managed:
            return
        for leg in self.managed.legs:
            self.memory.update_open_metrics(
                leg.trade_id,
                current_unrealized_pnl=self._leg_unrealized_pnl(leg, mark_prices),
                holding_seconds=holding_seconds,
            )

    def _maybe_add_tranche(self, regression: RegressionState, spread: SpreadState, mark_prices: dict[str, float]) -> None:
        if not self.managed or self.managed.tranche >= 3:
            return
        if self._api_cooldown_active():
            self.journal.event(
                "dual_core_add_rejected",
                strategy_version=STRATEGY_VERSION,
                reason="api_degraded_cooldown",
                cooldown_seconds=round(self._api_cooldown_remaining(), 1),
                cooldown_reason=self.api_cooldown_reason,
            )
            return
        if not regression.cointegration_ok:
            return
        target_fraction = self._tranche_fraction(abs(spread.robust_z), spread.entry_z, self.managed.tranche)
        if target_fraction <= 0:
            return
        side_btc = "sell" if spread.robust_z > 0 else "buy"
        side_eth = "buy" if spread.robust_z > 0 else "sell"
        live_cost_pct = self._expected_pair_cost_breakdown(side_btc, side_eth, self.args.slippage_probe_notional)["total"]
        if spread.expected_edge_pct <= self.args.cost_coverage_multiple * live_cost_pct:
            return
        if not self._hedge_quality_ok(regression):
            self.journal.event(
                "dual_core_add_rejected",
                strategy_version=STRATEGY_VERSION,
                reason="hedge_quality_not_ok",
                beta_jump=regression.beta_jump,
                volatility_btc=regression.volatility_btc,
                volatility_eth=regression.volatility_eth,
            )
            return
        equity = self._account_equity()
        tranche_notional = min(
            equity * self.args.stat_risk_fraction / max(self.args.stat_stop_distance_pct, 0.001),
            equity * self.args.stat_max_gross_leverage * regression.stat_weight,
        ) * target_fraction
        if tranche_notional <= equity * self.args.min_gross_notional_equity_fraction:
            return
        leverage = self._stat_leverage(tranche_notional, equity)
        trade_id = self.managed.trade_id
        next_tranche = self.managed.tranche + 1
        btc_weight, eth_weight = self._volatility_neutral_weights(regression)
        new_legs = [
            self._open_leg(trade_id, BTC, side_btc, tranche_notional * btc_weight, mark_prices[BTC], leverage, self._source_name("stat_arb_add"), next_tranche),
            self._open_leg(trade_id, ETH, side_eth, tranche_notional * eth_weight, mark_prices[ETH], leverage, self._source_name("stat_arb_add"), next_tranche),
        ]
        self.managed.legs.extend(new_legs)
        self.managed.tranche = next_tranche
        self._save_state(self.managed)
        self.journal.event(
            "dual_core_position_added",
            strategy_version=STRATEGY_VERSION,
            tranche=self.managed.tranche,
            add_notional=tranche_notional,
            z_score=spread.robust_z,
            entry_z=spread.entry_z,
            sampling_mode=bool(self.args.sampling_mode),
        )

    def _tranche_fraction(self, abs_z: float, entry_z: float, current_tranche: int) -> float:
        if current_tranche <= 0:
            if abs_z >= entry_z + 0.8:
                return 0.50
            if abs_z >= entry_z + 0.4:
                return 0.35
            if abs_z >= entry_z:
                return 0.20 if self.args.sampling_mode else 0.30
        if current_tranche == 1 and abs_z >= entry_z + 0.35:
            return 0.30
        if current_tranche == 2 and abs_z >= entry_z + 0.70:
            return 0.40
        return 0.0

    def _volatility_neutral_weights(self, regression: RegressionState) -> tuple[float, float]:
        btc_vol = max(regression.volatility_btc, 1e-6)
        eth_vol = max(regression.volatility_eth, 1e-6)
        btc_raw = 1.0 / btc_vol
        eth_raw = max(abs(regression.beta), 0.1) / eth_vol
        total = btc_raw + eth_raw
        if total <= 0:
            return 0.5, 0.5
        btc_weight = btc_raw / total
        eth_weight = eth_raw / total
        cap = self.args.max_leg_risk_weight
        btc_weight = self._clip(btc_weight, 1.0 - cap, cap)
        eth_weight = 1.0 - btc_weight
        return btc_weight, eth_weight

    def _hedge_quality_ok(self, regression: RegressionState) -> bool:
        if regression.beta_jump > self.args.max_beta_jump * 0.75:
            return False
        weights = self._volatility_neutral_weights(regression)
        return max(weights) <= self.args.max_leg_risk_weight

    def _funding_entry_adjustment(self, side_btc: str, side_eth: str) -> float:
        net = self._net_funding_rate_for_pair(side_btc, side_eth, (0.5, 0.5))
        if net <= -self.args.favorable_funding_threshold:
            return -0.15
        if net >= self.args.unfavorable_funding_threshold:
            return 0.20
        if net > 0:
            return 0.10
        return 0.0

    def _expected_pair_cost_breakdown(self, side_btc: str, side_eth: str, notional: float) -> dict[str, float]:
        btc_book = self._order_book_cost_pct(BTC, side_btc, notional)
        eth_book = self._order_book_cost_pct(ETH, side_eth, notional)
        funding = max(0.0, self._net_funding_rate_for_pair(side_btc, side_eth, (0.5, 0.5)))
        breakdown = {
            "fee": 4 * self.args.taker_fee_rate,
            "spread": btc_book["spread"] + eth_book["spread"],
            "slippage": btc_book["slippage"] + eth_book["slippage"],
            "funding": funding,
            "leg_risk": self.args.leg_risk_cost_pct,
            "latency": self.args.latency_risk_cost_pct if self.args.max_order_latency_ms > 0 else 0.0,
            "api_degraded": self.args.api_degraded_cost_penalty_pct * (btc_book.get("fallback", 0.0) + eth_book.get("fallback", 0.0)),
        }
        if self.args.sampling_mode:
            breakdown["sampling_discount"] = -sum(breakdown.values()) * self.args.sampling_cost_discount
        breakdown["total"] = sum(breakdown.values())
        return breakdown

    def _expected_round_trip_cost_pct(self, *inst_ids: str) -> float:
        total = 0.0
        for inst_id in inst_ids:
            total += 2 * (self.args.taker_fee_rate + self._order_book_slippage_pct(inst_id, self.args.slippage_probe_notional))
        total += abs(self._funding_rate(BTC) - self._funding_rate(ETH))
        return total

    def _order_book_cost_pct(self, inst_id: str, side: str, notional: float) -> dict[str, float]:
        cache_key = (inst_id, side)
        cached = self.book_cost_cache.get(cache_key)
        try:
            data = ((self.client.get_order_book(inst_id=inst_id, depth=50).get("data") or [{}])[0]) or {}
            asks = data.get("asks") or []
            bids = data.get("bids") or []
            if not asks or not bids:
                return {"spread": self.args.slippage_rate, "slippage": self.args.slippage_rate}
            ask = self._to_float(asks[0][0])
            bid = self._to_float(bids[0][0])
            mid = (ask + bid) / 2
            if mid <= 0:
                return {"spread": self.args.slippage_rate, "slippage": self.args.slippage_rate}
            levels = asks if side == "buy" else bids
            vwap = self._book_vwap(levels, notional)
            spread = max(0.0, (ask - bid) / mid)
            slippage = abs(vwap - (ask if side == "buy" else bid)) / mid if vwap > 0 else self.args.slippage_rate
            result = {"spread": spread, "slippage": max(self.args.slippage_rate, slippage)}
            self.book_cost_cache[cache_key] = (time.monotonic(), result)
            return result
        except Exception as exc:
            self._log_api_error(f"order_book_cost:{inst_id}", exc, event="order_book_cost_failed", inst_id=inst_id)
            if cached and time.monotonic() - cached[0] < 300.0:
                return self._conservative_book_cost(cached[1])
            fallback_cost = self.args.slippage_rate * self.args.order_book_fallback_multiplier
            return {"spread": fallback_cost, "slippage": fallback_cost, "fallback": 1.0}

    def _order_book_slippage_pct(self, inst_id: str, notional: float) -> float:
        try:
            data = ((self.client.get_order_book(inst_id=inst_id, depth=50).get("data") or [{}])[0]) or {}
            asks = data.get("asks") or []
            bids = data.get("bids") or []
            ask_px = self._book_vwap(asks, notional)
            bid_px = self._book_vwap(bids, notional)
            mid = (self._to_float(asks[0][0]) + self._to_float(bids[0][0])) / 2 if asks and bids else 0.0
            if mid <= 0 or ask_px <= 0 or bid_px <= 0:
                return self.args.slippage_rate
            return max(self.args.slippage_rate, max(abs(ask_px - mid), abs(mid - bid_px)) / mid)
        except Exception as exc:
            self._log_api_error(f"order_book_slippage:{inst_id}", exc, event="order_book_slippage_failed", inst_id=inst_id)
            return self.args.slippage_rate * self.args.order_book_fallback_multiplier

    def _conservative_book_cost(self, cost: dict[str, float]) -> dict[str, float]:
        multiplier = max(1.0, self.args.order_book_fallback_multiplier)
        return {
            "spread": max(self.args.slippage_rate, cost.get("spread", self.args.slippage_rate) * multiplier),
            "slippage": max(self.args.slippage_rate, cost.get("slippage", self.args.slippage_rate) * multiplier),
            "fallback": 1.0,
        }

    def _book_vwap(self, levels: list[list[str]], notional: float) -> float:
        remaining = notional
        weighted = 0.0
        filled_notional = 0.0
        for level in levels:
            price = self._to_float(level[0])
            size = self._to_float(level[1])
            level_notional = price * size
            take = min(remaining, level_notional)
            if take <= 0:
                continue
            weighted += price * take
            filled_notional += take
            remaining -= take
            if remaining <= 0:
                break
        if filled_notional <= 0:
            return 0.0
        return weighted / filled_notional

    def _liquidation_distance_danger(self, positions: list[dict[str, Any]], mark_prices: dict[str, float]) -> bool:
        for position in positions:
            inst_id = str(position.get("instId"))
            mark = mark_prices.get(inst_id) or self._to_float(position.get("markPx"))
            liq = self._to_float(position.get("liqPx"))
            if mark <= 0 or liq <= 0:
                continue
            atr_1h = calculate_market_features(self._fetch_candles(inst_id, self.args.signal_bar, 80)).atr
            if abs(mark - liq) < 3 * atr_1h:
                return True
        return False

    def _dynamic_time_stop_seconds(self, regression: RegressionState) -> float:
        hours = self._clip(
            regression.half_life_hours * self.args.half_life_hold_multiplier,
            self.args.min_dynamic_time_stop_hours,
            self.args.max_dynamic_time_stop_hours,
        )
        return hours * 3600

    def _adf_rapidly_deteriorated(self, regression: RegressionState) -> bool:
        return regression.previous_adf_pvalue < self.args.max_adf_pvalue and regression.adf_pvalue > self.args.adf_rapid_deterioration_pvalue

    def _should_exit_before_funding(self, spread: SpreadState) -> bool:
        if not self.managed or self.managed.mode != "stat_arb":
            return False
        seconds_to_funding = self._seconds_to_next_funding()
        if seconds_to_funding > self.args.funding_exit_window_seconds:
            return False
        net_funding = self._net_funding_rate_for_managed()
        z_reverted_half = abs(spread.robust_z) <= max(self.args.exit_z, abs(self.managed.entry_z) * 0.5)
        return net_funding > self.args.unfavorable_funding_threshold and z_reverted_half

    def _reduce_positions(self, positions: list[dict[str, Any]], fraction: float, reason: str) -> None:
        for position in positions:
            pos = self._to_float(position.get("pos"))
            if pos == 0:
                continue
            inst_id = str(position.get("instId"))
            pos_side = str(position.get("posSide") or "").lower()
            side = "sell" if pos_side in {"long", "net"} and pos > 0 else "buy"
            size = self._floor_to_step(abs(pos) * fraction, float(self._instrument_specs(inst_id)["lot_sz"]))
            if size <= 0:
                continue
            try:
                response = self.client.place_order(
                    inst_id=inst_id,
                    side=side,
                    size=self._format_size(size),
                    order_type="market",
                    margin_mode=str(position.get("mgnMode") or self.args.margin_mode),
                    client_order_id=self._client_order_id("v31rd", inst_id),
                    pos_side=pos_side if pos_side in {"long", "short"} else None,
                    reduce_only=True,
                )
                self.journal.event("dual_core_position_reduced", strategy_version=STRATEGY_VERSION, inst_id=inst_id, fraction=fraction, reason=reason, response=response)
            except Exception as exc:
                self.journal.event("dual_core_reduce_failed", strategy_version=STRATEGY_VERSION, inst_id=inst_id, reason=reason, error=str(exc))

    def _circuit_breaker_active(self) -> bool:
        stats = self._recent_closed_stats()
        if stats["consecutive_losses"] >= 3:
            return True
        if stats["today_loss_pct"] >= self.args.daily_soft_stop_pct:
            return True
        return False

    def _api_cooldown_active(self) -> bool:
        return time.monotonic() < self.api_cooldown_until

    def _api_cooldown_remaining(self) -> float:
        return max(0.0, self.api_cooldown_until - time.monotonic())

    def _recent_closed_stats(self) -> dict[str, float]:
        if not self.args.memory_db.exists():
            return {"consecutive_losses": 0, "today_pnl_pct": 0.0, "today_loss_pct": 0.0, "net_pnl": 0.0}
        today = datetime.now().date().isoformat()
        try:
            with sqlite3.connect(self.args.memory_db) as connection:
                connection.row_factory = sqlite3.Row
                rows = connection.execute(
                    "SELECT closed_at, final_pnl FROM trades WHERE status='closed' AND signal_source LIKE 'dual_core_v3%' ORDER BY closed_at"
                ).fetchall()
        except sqlite3.Error:
            return {"consecutive_losses": 0, "today_pnl_pct": 0.0, "today_loss_pct": 0.0, "net_pnl": 0.0}
        consecutive = 0
        today_pnl = 0.0
        net_pnl = 0.0
        for row in rows:
            pnl = self._to_float(row["final_pnl"])
            net_pnl += pnl
            if pnl < 0:
                consecutive += 1
            else:
                consecutive = 0
            if str(row["closed_at"]).startswith(today):
                today_pnl += pnl
        equity = self._account_equity()
        today_pnl_pct = today_pnl / equity if equity else 0.0
        return {
            "consecutive_losses": consecutive,
            "today_pnl_pct": today_pnl_pct,
            "today_loss_pct": abs(today_pnl_pct) if today_pnl_pct < 0 else 0.0,
            "net_pnl": net_pnl,
        }

    def _today_pnl_pct(self) -> float:
        return self._recent_closed_stats().get("today_pnl_pct", 0.0)

    def _maybe_daily_parameter_review(self) -> None:
        now = datetime.now(UTC)
        today = now.date().isoformat()
        if now.hour != 0 or self.last_param_eval_date == today:
            return
        self.last_param_eval_date = today
        stats = self._recent_closed_stats()
        candidate = {
            "created_at": now.isoformat(timespec="seconds"),
            "status": "shadow",
            "entry_z_range": [self.args.min_entry_z, self.args.max_entry_z],
            "exit_z": self.args.exit_z,
            "stop_z": self.args.stop_z,
            "stat_risk_fraction": self.args.stat_risk_fraction,
            "fitness": {
                "net_pnl": stats.get("net_pnl", 0.0),
                "max_dd_penalty": "pending_backtest",
                "cvar95_penalty": "pending_backtest",
                "turnover_penalty": "pending_backtest",
                "liquidation_risk_penalty": "live_guarded",
                "parameter_drift_penalty": 0.0,
            },
            "promotion_rule": "shadow must outperform baseline for 48-72h and requires manual approval",
            "adr_0010_note": "Sampling, shadow and dataset layers are isolated from trade execution.",
        }
        self.shadow_state.setdefault("candidates", []).append(candidate)
        self.shadow_state["updated_at"] = now.isoformat(timespec="seconds")
        self._save_shadow_state()
        self.journal.event(
            "dual_core_params_evolved",
            strategy_version=STRATEGY_VERSION,
            mode="shadow_only",
            message="daily parameter candidates are generated for shadow review only; live demo params are not force-replaced",
            training_window_days=180,
            validation_window_days=30,
            stress_window_days=7,
            candidate=candidate,
        )

    def _record_shadow_sample(self, sample_type: str, features: SignalFeatures, decision: Any, **extra: Any) -> None:
        direction = str(extra.get("direction") or "")
        metadata = self.sampling_engine.enrich_sample(features, direction=direction)
        allowed, skip_reason = self.sampling_engine.should_record_sample(metadata, features.timestamp)
        if not allowed:
            self.journal.event(
                "shadow_trade_sample_skipped",
                strategy_version=STRATEGY_VERSION,
                sample_type=sample_type,
                symbol=features.symbol,
                skip_reason=skip_reason,
                **metadata,
            )
            return
        raw_reasons = extra.pop("block_reason", None) or extra.pop("block_reasons_raw", None) or getattr(decision, "reasons", [])
        structured_reasons = structured_block_reasons(raw_reasons)
        sample = self.shadow_trade_engine.record(
            sample_type,
            features,
            decision,
            strategy_version=STRATEGY_VERSION,
            sampling_mode=bool(self.args.sampling_mode),
            execution_note="shadow sample only; never sent to OKX",
            small_position_sampling_proposal=bool(
                0.3 < features.cointegration_score <= self.args.trade_cointegration_score
            ),
            sample_source="shadow_trade",
            **metadata,
            **structured_reasons,
            **extra,
        )
        self.dataset_builder.append(sample, source="dual_core_v3_1_shadow")
        self.sampling_engine.record_sample_acceptance(metadata, features.timestamp)
        self.journal.event(
            "shadow_trade_sample_recorded",
            strategy_version=STRATEGY_VERSION,
            sample_type=sample_type,
            symbol=features.symbol,
            p_value=features.p_value,
            cointegration_score=features.cointegration_score,
            zscore=features.zscore,
            sample_hash=metadata["sample_hash"],
            regime_bucket=metadata["regime_bucket"],
            primary_block_reason=structured_reasons["primary_block_reason"],
            sample_path=str(self.args.shadow_samples_path),
            dataset_path=str(self.args.dataset_path),
            **as_event_payload(decision),
        )

    def _record_trade_sample(self, features: SignalFeatures, **extra: Any) -> None:
        decision = self.trade_engine.decide(features, [])
        direction = str(extra.get("direction") or "")
        metadata = self.sampling_engine.enrich_sample(features, direction=direction)
        sample = {
            "timestamp": features.timestamp or datetime.now(UTC).isoformat(timespec="seconds"),
            "sample_type": "trade_candidate",
            "symbol": features.symbol,
            "spread": features.spread,
            "p_value": features.p_value,
            "cointegration_score": features.cointegration_score,
            "zscore": features.zscore,
            "entry_z": features.entry_z,
            "adx": features.adx,
            "volume_ratio": features.volume_ratio,
            "ema_slope": features.ema_slope,
            "volatility": features.volatility,
            "trade": 1,
            "future_return_15m": "",
            "future_return_30m": "",
            "future_return_1h": features.future_return_1h,
            "future_return_4h": features.future_return_4h,
            "future_spread_return_15m": "",
            "future_spread_return_30m": "",
            "future_spread_return_1h": "",
            "future_spread_return_4h": "",
            "label_status": "pending_future_return_fill",
            "label_filled_at": "",
            "label_error": "",
            "label_method": "pending_future_return_fill",
            "execution_allowed": decision.execution_allowed,
            "sample_source": "trade_engine",
            **metadata,
            **structured_block_reasons([]),
            **extra,
        }
        self.dataset_builder.append(sample, source="dual_core_v3_1_trade")
        self.sampling_engine.record_sample_acceptance(metadata, features.timestamp)
        self.journal.event(
            "trade_sample_recorded",
            strategy_version=STRATEGY_VERSION,
            symbol=features.symbol,
            p_value=features.p_value,
            cointegration_score=features.cointegration_score,
            zscore=features.zscore,
            dataset_path=str(self.args.dataset_path),
        )

    def _trade_execution_safety_check(
        self,
        features: SignalFeatures,
        decision: Any,
        source: str,
        candidate_strategy: dict[str, Any] | None = None,
    ) -> bool:
        reason = ""
        if self.args.sampling_mode and not bool(getattr(decision, "execution_allowed", False)):
            reason = "sampling_mode_signal_not_execution_allowed"
        elif source in {"shadow_trade", "sampling_only", "evolution_backtest", "mutated_genome"}:
            reason = f"forbidden_signal_source:{source}"
        elif candidate_strategy is not None and candidate_strategy.get("promotion_status") != "candidate":
            reason = "candidate_strategy_not_promoted"
        elif features.cointegration_score < self.args.trade_cointegration_score:
            reason = "cointegration_score_below_trade_threshold"
        if not reason:
            return True
        self.journal.event(
            "dual_core_signal_rejected",
            strategy_version=STRATEGY_VERSION,
            reason="execution_rejected_by_safety_assertion",
            execution_rejected_by_safety_assertion=True,
            safety_assertion_reason=reason,
            signal_source=source,
            sampling_mode=bool(self.args.sampling_mode),
            execution_allowed=bool(getattr(decision, "execution_allowed", False)),
            cointegration_score=features.cointegration_score,
            trade_cointegration_score=self.args.trade_cointegration_score,
            symbol=features.symbol,
        )
        return False

    def _fetch_candles(self, inst_id: str, bar: str, limit: int) -> list[CandleViewData]:
        cache_key = (inst_id, bar, limit)
        ttl = 300.0 if bar.lower() in {"1h", "1H".lower()} or bar == "1H" else 10.0
        cached = self.candle_cache.get(cache_key)
        if cached and time.monotonic() - cached[0] < ttl:
            return cached[1]
        rows: list[list[Any]] = []
        try:
            response_rows = self.client.get_candles(inst_id=inst_id, bar=bar, limit=min(limit, 100)).get("data") or []
        except Exception as exc:
            if cached:
                self._log_api_error(f"candles:{inst_id}:{bar}", exc, event="dual_core_api_degraded", inst_id=inst_id, bar=bar, using_cache=True)
                return cached[1]
            raise
        rows.extend(response_rows)
        cursor = min((int(row[0]) for row in response_rows), default=0)
        while len(rows) < limit and cursor > 0:
            try:
                older = self.client.get_history_candles(
                    inst_id=inst_id,
                    bar=bar,
                    limit=min(100, limit - len(rows)),
                    after=str(cursor),
                ).get("data") or []
            except Exception as exc:
                self._log_api_error(f"history_candles:{inst_id}:{bar}", exc, event="dual_core_api_degraded", inst_id=inst_id, bar=bar, using_partial=True)
                break
            if not older:
                break
            rows.extend(older)
            next_cursor = min(int(row[0]) for row in older)
            if next_cursor >= cursor:
                break
            cursor = next_cursor
            time.sleep(0.05)
        rows = list(reversed(rows[:limit]))
        candles = [
            CandleViewData(timestamp=str(row[0]), open=float(row[1]), high=float(row[2]), low=float(row[3]), close=float(row[4]), volume=float(row[5]))
            for row in rows
        ]
        self.candle_cache[cache_key] = (time.monotonic(), candles)
        return candles

    def _fetch_positions(self) -> list[dict[str, Any]]:
        try:
            rows = self.client.get_positions(inst_type="SWAP").get("data") or []
            positions = [row for row in rows if self._to_float(row.get("pos")) != 0]
            self.position_cache = (time.monotonic(), positions)
            return positions
        except Exception as exc:
            cached_at, positions = self.position_cache
            if positions and time.monotonic() - cached_at < 120.0:
                self._log_api_error("positions", exc, event="dual_core_api_degraded", using_cache=True)
                return positions
            if self.managed is None:
                self._log_api_error("positions", exc, event="dual_core_api_degraded", using_empty_positions=True)
                return []
            raise

    def _mark_price(self, inst_id: str) -> float:
        cached = self.mark_price_cache.get(inst_id)
        try:
            data = ((self.client.get_mark_price(inst_id).get("data") or [{}])[0]) or {}
            price = self._to_float(data.get("markPx")) or self._ticker_price(inst_id)
            if price:
                self.mark_price_cache[inst_id] = (time.monotonic(), price)
            return price
        except Exception as exc:
            if cached and time.monotonic() - cached[0] < 120.0:
                self._log_api_error(f"mark_price:{inst_id}", exc, event="dual_core_api_degraded", inst_id=inst_id, using_cache=True)
                return cached[1]
            raise

    def _ticker_price(self, inst_id: str) -> float:
        data = ((self.client.get_ticker(inst_id).get("data") or [{}])[0]) or {}
        return self._to_float(data.get("last"))

    def _funding_rate(self, inst_id: str) -> float:
        try:
            data = ((self.client.get_funding_rate(inst_id).get("data") or [{}])[0]) or {}
            return self._to_float(data.get("fundingRate"))
        except Exception:
            return 0.0

    def _funding_info(self, inst_id: str) -> dict[str, Any]:
        try:
            return ((self.client.get_funding_rate(inst_id).get("data") or [{}])[0]) or {}
        except Exception:
            return {}

    def _seconds_to_next_funding(self) -> float:
        times = []
        now_ms = int(time.time() * 1000)
        for inst_id in (BTC, ETH):
            funding_time = int(self._to_float(self._funding_info(inst_id).get("fundingTime")))
            if funding_time > now_ms:
                times.append((funding_time - now_ms) / 1000)
        if times:
            return min(times)
        now = datetime.now(UTC)
        next_hour = ((now.hour // 8) + 1) * 8
        next_day = now.date()
        if next_hour >= 24:
            next_hour -= 24
            next_day = next_day + timedelta(days=1)
        next_funding = datetime(next_day.year, next_day.month, next_day.day, next_hour, tzinfo=UTC)
        return max(0.0, (next_funding - now).total_seconds())

    def _net_funding_rate_for_pair(self, side_btc: str, side_eth: str, weights: tuple[float, float]) -> float:
        btc_rate = self._funding_rate(BTC)
        eth_rate = self._funding_rate(ETH)
        btc_cost = btc_rate if side_btc == "buy" else -btc_rate
        eth_cost = eth_rate if side_eth == "buy" else -eth_rate
        return weights[0] * btc_cost + weights[1] * eth_cost

    def _net_funding_rate_for_managed(self) -> float:
        if not self.managed:
            return 0.0
        total = 0.0
        gross = 0.0
        for leg in self.managed.legs:
            notional = self._size_notional(leg.inst_id, leg.size, leg.entry_mark)
            rate = self._funding_rate(leg.inst_id)
            total += notional * (rate if leg.side == "buy" else -rate)
            gross += notional
        return total / gross if gross else 0.0

    def _should_take_profit_early(self, pnl: float, equity: float, spread: SpreadState) -> bool:
        if not self.managed or self.managed.mode != "stat_arb" or pnl <= 0:
            return False
        if pnl >= equity * self.args.profit_lock_equity_fraction:
            return True
        entry_z = abs(self.managed.entry_z)
        if entry_z <= 0:
            return False
        reverted = max(0.0, (entry_z - abs(spread.robust_z)) / entry_z)
        return reverted >= self.args.partial_reversion_take_profit_fraction and pnl >= equity * self.args.min_profit_lock_equity_fraction

    def _account_equity(self) -> float:
        try:
            data = ((self.client.get_balance("USDT").get("data") or [{}])[0]) or {}
        except Exception as exc:
            self._log_api_error("account_equity", exc, event="dual_core_api_degraded", using_default_equity=True)
            return self._latest_equity_from_runtime()
        total = self._to_float(data.get("totalEq"))
        if total:
            return total
        details = data.get("details") or []
        usdt = next((item for item in details if item.get("ccy") == "USDT"), {})
        return self._to_float(usdt.get("availEq") or usdt.get("availBal"))

    def _set_leverage(self, inst_id: str, leverage: int, side: str) -> None:
        leverage = int(self._clip(leverage, self.args.min_leverage, self.args.max_leverage))
        try:
            self.client.set_leverage(inst_id=inst_id, leverage=str(leverage), margin_mode=self.args.margin_mode, pos_side=self._pos_side(side))
            self.journal.event("dual_core_leverage_set", strategy_version=STRATEGY_VERSION, inst_id=inst_id, leverage=leverage)
        except Exception as exc:
            self._log_api_error("set_leverage", exc, event="leverage_set_failed", inst_id=inst_id, leverage=leverage)
            raise

    def _notional_to_size(self, inst_id: str, notional: float, price: float) -> str:
        specs = self._instrument_specs(inst_id)
        contract_notional = self._contract_notional(specs, price)
        raw = notional / contract_notional if contract_notional else 0.0
        size = max(float(specs["min_sz"]), self._floor_to_step(raw, float(specs["lot_sz"])))
        return self._format_size(size)

    def _size_notional(self, inst_id: str, size: float, price: float) -> float:
        return size * self._contract_notional(self._instrument_specs(inst_id), price)

    def _instrument_specs(self, inst_id: str) -> dict[str, float | str]:
        if inst_id in self.instrument_specs:
            return self.instrument_specs[inst_id]
        data = ((self.client.get_instrument(inst_id).get("data") or [{}])[0]) or {}
        specs: dict[str, float | str] = {
            "ct_val": self._to_float(data.get("ctVal")) or 1.0,
            "lot_sz": self._to_float(data.get("lotSz")) or 1.0,
            "min_sz": self._to_float(data.get("minSz") or data.get("lotSz")) or 1.0,
            "ct_val_ccy": str(data.get("ctValCcy") or ""),
        }
        self.instrument_specs[inst_id] = specs
        return specs

    def _contract_notional(self, specs: dict[str, float | str], price: float) -> float:
        if str(specs.get("ct_val_ccy") or "").upper() in {"USDT", "USD"}:
            return float(specs["ct_val"])
        return float(specs["ct_val"]) * price

    def _managed_from_positions(self, positions: list[dict[str, Any]], regression: RegressionState) -> ManagedTrade | None:
        if not positions:
            return None
        trade_id = self._trade_id("v3restore")
        legs = []
        counters: dict[str, int] = {}
        for position in positions:
            inst_id = str(position.get("instId"))
            pos_side = str(position.get("posSide") or "long").lower()
            counters[inst_id] = counters.get(inst_id, 0) + 1
            legs.append(
                ManagedLeg(
                    inst_id=inst_id,
                    side="sell" if pos_side == "short" else "buy",
                    size=abs(self._to_float(position.get("pos"))),
                    entry_mark=self._to_float(position.get("avgPx") or position.get("openAvgPx")),
                    leverage=int(self._to_float(position.get("lever")) or 2),
                    trade_id=self._leg_trade_id(trade_id, counters[inst_id], inst_id),
                )
            )
        return ManagedTrade(trade_id, "restored", datetime.now().isoformat(timespec="seconds"), 0.0, 1, regression, legs)

    def _position_summary(self, position: dict[str, Any]) -> dict[str, Any]:
        return {key: position.get(key) for key in ["instId", "posSide", "pos", "lever", "avgPx", "markPx", "upl", "uplRatio", "liqPx", "mgnMode"]}

    def _stat_leverage(self, gross_notional: float, equity: float) -> int:
        gross_multiple = gross_notional / equity if equity else 1.0
        if self.args.sampling_mode:
            selected = self.args.min_leverage + int(min(1.0, gross_multiple / max(self.args.stat_max_gross_leverage, 1e-9)) * (self.args.max_leverage - self.args.min_leverage))
        else:
            selected = math.ceil(gross_multiple * self.args.leverage_multiplier)
        return int(self._clip(selected, self.args.min_leverage, self.args.max_leverage))

    def _trend_leverage(self, regression: RegressionState, features: Any, mark: float) -> int:
        atr_pct = features.atr / max(mark, 1e-9)
        if atr_pct <= self.args.low_volatility_pct:
            selected = self.args.max_leverage
        elif regression.market_state == "stable":
            selected = int((self.args.min_leverage + self.args.max_leverage) / 2)
        else:
            selected = self.args.min_leverage
        return int(self._clip(selected, self.args.min_leverage, self.args.max_leverage))

    def _source_name(self, suffix: str) -> str:
        profile = "sampling" if self.args.sampling_mode else "live_demo"
        return f"dual_core_v3_1_{profile}_{suffix}"

    def _leg_trade_id(self, trade_id: str, tranche: int, inst_id: str) -> str:
        return f"{trade_id}_T{max(1, int(tranche))}_{inst_id.split('-')[0]}"

    def _log_api_error(self, key: str, exc: Exception, event: str, **payload: Any) -> None:
        now = time.monotonic()
        if event in {"dual_core_api_degraded", "order_book_cost_failed", "order_book_slippage_failed"}:
            self.api_cooldown_until = max(self.api_cooldown_until, now + self.args.api_cooldown_seconds)
            self.api_cooldown_reason = key
        next_allowed = self.api_error_backoff.get(key, 0.0)
        if now < next_allowed:
            return
        self.api_error_backoff[key] = now + self.args.api_error_log_backoff_seconds
        self.journal.event(
            event,
            strategy_version=STRATEGY_VERSION,
            kind=type(exc).__name__,
            error=str(exc),
            **payload,
        )

    def _latest_equity_from_runtime(self) -> float:
        path = ROOT / "runtime" / "strategy_runtime_state.json"
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            equity = self._to_float(payload.get("total_equity") or payload.get("equity"))
            if equity:
                return equity
        except Exception:
            pass
        return 0.0

    def _ema(self, values: list[float], period: int) -> float:
        if not values:
            return 0.0
        alpha = 2 / (period + 1)
        current = values[0]
        for value in values[1:]:
            current = alpha * value + (1 - alpha) * current
        return current

    def _clip(self, value: float, low: float, high: float) -> float:
        return max(low, min(high, value))

    def _floor_to_step(self, value: float, step: float) -> float:
        return int(value / step) * step if step > 0 else value

    def _format_size(self, value: float) -> str:
        return f"{value:.8f}".rstrip("0").rstrip(".")

    def _to_float(self, value: Any) -> float:
        try:
            if value in (None, ""):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _age_seconds(self, opened_at: str) -> float:
        try:
            return max(0.0, (datetime.now() - datetime.fromisoformat(opened_at)).total_seconds())
        except ValueError:
            return 0.0

    def _pos_side(self, side: str) -> str:
        return "long" if side == "buy" else "short"

    def _client_order_id(self, prefix: str, inst_id: str) -> str:
        return f"{prefix}{inst_id.replace('-', '').lower()[:8]}{int(time.time() * 1000)}"[:32]

    def _trade_id(self, prefix: str) -> str:
        return f"{prefix}{int(time.time() * 1000)}"

    def _assert_demo_mode(self) -> None:
        if os.getenv("OKX_SIMULATED_TRADING", "1").strip() == "0":
            raise OKXAPIError("Dual Core V3 is locked to OKX simulated trading.")
        self.journal.event("dual_core_demo_mode_forced", strategy_version=STRATEGY_VERSION, simulated_trading=True)

    def _load_state(self) -> ManagedTrade | None:
        if not self.args.state_path.exists():
            return None
        try:
            payload = json.loads(self.args.state_path.read_text(encoding="utf-8"))
            if not payload:
                return None
            regression = RegressionState(**payload["regression"])
            legs = [ManagedLeg(**item) for item in payload.get("legs", [])]
            counters: dict[str, int] = {}
            for leg in legs:
                if "_T" in leg.trade_id:
                    continue
                counters[leg.inst_id] = counters.get(leg.inst_id, 0) + 1
                leg.trade_id = self._leg_trade_id(str(payload["trade_id"]), counters[leg.inst_id], leg.inst_id)
            return ManagedTrade(payload["trade_id"], payload["mode"], payload["opened_at"], float(payload.get("entry_z", 0.0)), int(payload.get("tranche", 1)), regression, legs)
        except Exception:
            return None

    def _save_state(self, state: ManagedTrade | None) -> None:
        self.args.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.args.state_path.write_text(json.dumps(asdict(state) if state else {}, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_shadow_state(self) -> dict[str, Any]:
        if not self.args.shadow_state_path.exists():
            return {"candidates": [], "approved_version": None, "updated_at": ""}
        try:
            return json.loads(self.args.shadow_state_path.read_text(encoding="utf-8"))
        except Exception:
            return {"candidates": [], "approved_version": None, "updated_at": ""}

    def _save_shadow_state(self) -> None:
        self.args.shadow_state_path.parent.mkdir(parents=True, exist_ok=True)
        self.args.shadow_state_path.write_text(json.dumps(self.shadow_state, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_runtime_state(self, started: datetime, deadline: datetime, status: str = "running") -> None:
        path = ROOT / "runtime" / "strategy_runtime_state.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                    "status": status,
                    "degraded": bool(self.degraded),
                    "loop_error_count": self.loop_error_count,
                    "last_error": self.last_error,
                    "started_at": started.isoformat(timespec="seconds"),
                    "deadline_at": deadline.isoformat(timespec="seconds"),
                    "strategy_profile": "dual_core_arbitrage_evolver_v3_1",
                    "sampling_mode": bool(self.args.sampling_mode),
                    "sampling_note": "learning-only demo sampling; not a live-trading approval signal" if self.args.sampling_mode else "",
                    "simulated_trading": True,
                    "symbols": [BTC, ETH],
                    "managed_trade": asdict(self.managed) if self.managed else None,
                    "shadow_candidates": len(self.shadow_state.get("candidates", [])),
                    "approved_shadow_version": self.shadow_state.get("approved_version"),
                    "min_leverage": self.args.min_leverage,
                    "max_leverage": self.args.max_leverage,
                    "cost_coverage_multiple": self.args.cost_coverage_multiple,
                    "trade_cointegration_score": self.args.trade_cointegration_score,
                    "daily_sample_budget": self.args.daily_sample_budget,
                    "enable_future_return_labeler": bool(self.args.enable_future_return_labeler),
                    "future_label_horizons": str(self.args.future_label_horizons),
                    "sampling_dedup_window_seconds": self.args.sampling_dedup_window_seconds,
                    "sampling_max_samples_per_bucket_per_hour": self.args.sampling_max_samples_per_bucket_per_hour,
                    "enable_structured_block_reasons": bool(self.args.enable_structured_block_reasons),
                    "enable_sampling_dataset_report": bool(self.args.enable_sampling_dataset_report),
                    "enable_regime_intelligence": bool(self.args.enable_regime_intelligence),
                    "enable_evolution_engine": bool(self.args.enable_evolution_engine),
                    "evolution_shadow_only": bool(self.args.evolution_shadow_only),
                    "max_mutations_per_cycle": self.args.max_mutations_per_cycle,
                    "min_fitness_samples": self.args.min_fitness_samples,
                    "min_promotion_samples": self.args.min_promotion_samples,
                    "min_promotion_regime_days": self.args.min_promotion_regime_days,
                    "max_overfit_penalty": self.args.max_overfit_penalty,
                    "candidate_does_not_bypass_trade_engine": bool(self.args.candidate_does_not_bypass_trade_engine),
                    "shadow_samples_path": str(self.args.shadow_samples_path),
                    "dataset_path": str(self.args.dataset_path),
                    "poll_seconds": self.args.poll_seconds,
                    "cointegration_frozen": self.cointegration_frozen,
                    "api_cooldown_seconds": round(self._api_cooldown_remaining(), 1),
                    "api_cooldown_reason": self.api_cooldown_reason if self._api_cooldown_active() else "",
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Dual Core Arbitrage Evolver V3.1 on OKX demo trading.")
    parser.add_argument("--duration-seconds", type=int, default=172800)
    parser.add_argument("--poll-seconds", type=float, default=3)
    parser.add_argument("--signal-bar", default="1H")
    parser.add_argument("--entry-bar", default="1m")
    parser.add_argument("--regression-window-hours", type=int, default=1440)
    parser.add_argument("--z-window-hours", type=int, default=240)
    parser.add_argument("--cointegration-refresh-seconds", type=float, default=3600)
    parser.add_argument("--min-corr", type=float, default=0.75)
    parser.add_argument("--max-adf-pvalue", type=float, default=0.05)
    parser.add_argument("--max-engle-granger-pvalue", type=float, default=0.05, help="Deprecated by ADR-0010; kept for CLI compatibility only.")
    parser.add_argument("--trade-cointegration-score", type=float, default=0.7)
    parser.add_argument("--max-adf-failures", type=int, default=2)
    parser.add_argument("--adf-rapid-deterioration-pvalue", type=float, default=0.10)
    parser.add_argument("--max-hurst", type=float, default=0.48)
    parser.add_argument("--min-half-life-hours", type=float, default=4)
    parser.add_argument("--max-half-life-hours", type=float, default=48)
    parser.add_argument("--max-beta-jump", type=float, default=0.18)
    parser.add_argument("--ridge-lambda", type=float, default=1e-6)
    parser.add_argument("--min-entry-z", type=float, default=1.8)
    parser.add_argument("--max-entry-z", type=float, default=2.8)
    parser.add_argument("--sampling-mode", action="store_true")
    parser.add_argument("--sampling-min-entry-z", type=float, default=0.8)
    parser.add_argument("--sampling-max-entry-z", type=float, default=1.2)
    parser.add_argument("--sampling-intrabar-spread", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--sampling-z-window-minutes", type=int, default=240)
    parser.add_argument("--sampling-cost-discount", type=float, default=0.35)
    parser.add_argument("--daily-sample-budget", type=int, default=200)
    parser.add_argument("--enable-future-return-labeler", type=_parse_bool, default=True)
    parser.add_argument("--future-label-horizons", default="15m,30m,1h,4h")
    parser.add_argument("--sampling-dedup-window-seconds", type=int, default=300)
    parser.add_argument("--sampling-max-samples-per-bucket-per-hour", type=int, default=10)
    parser.add_argument("--enable-structured-block-reasons", type=_parse_bool, default=True)
    parser.add_argument("--enable-sampling-dataset-report", type=_parse_bool, default=True)
    parser.add_argument("--enable-regime-intelligence", type=_parse_bool, default=True)
    parser.add_argument("--enable-evolution-engine", type=_parse_bool, default=True)
    parser.add_argument("--evolution-shadow-only", type=_parse_bool, default=True)
    parser.add_argument("--max-mutations-per-cycle", type=int, default=20)
    parser.add_argument("--min-fitness-samples", type=int, default=100)
    parser.add_argument("--min-promotion-samples", type=int, default=500)
    parser.add_argument("--min-promotion-regime-days", type=int, default=7)
    parser.add_argument("--max-overfit-penalty", type=float, default=0.35)
    parser.add_argument("--candidate-does-not-bypass-trade-engine", type=_parse_bool, default=True)
    parser.add_argument("--cost-coverage-multiple", type=float, default=0.5)
    parser.add_argument("--min-gross-notional-equity-fraction", type=float, default=0.02)
    parser.add_argument("--exit-z", type=float, default=0.5)
    parser.add_argument("--stop-z", type=float, default=3.6)
    parser.add_argument("--edge-per-z-pct", type=float, default=0.004)
    parser.add_argument("--taker-fee-rate", type=float, default=0.0005)
    parser.add_argument("--slippage-rate", type=float, default=0.001)
    parser.add_argument("--slippage-probe-notional", type=float, default=5_000)
    parser.add_argument("--leg-risk-cost-pct", type=float, default=0.0002)
    parser.add_argument("--latency-risk-cost-pct", type=float, default=0.0001)
    parser.add_argument("--max-order-latency-ms", type=float, default=1000)
    parser.add_argument("--favorable-funding-threshold", type=float, default=0.00005)
    parser.add_argument("--unfavorable-funding-threshold", type=float, default=0.00010)
    parser.add_argument("--funding-exit-window-seconds", type=float, default=900)
    parser.add_argument("--low-volatility-pct", type=float, default=0.008)
    parser.add_argument("--high-volatility-pct", type=float, default=0.018)
    parser.add_argument("--half-life-hold-multiplier", type=float, default=2.0)
    parser.add_argument("--min-dynamic-time-stop-hours", type=float, default=6)
    parser.add_argument("--max-dynamic-time-stop-hours", type=float, default=120)
    parser.add_argument("--min-adx", type=float, default=25)
    parser.add_argument("--trend-detection-adx", type=float, default=15)
    parser.add_argument("--stat-risk-fraction", type=float, default=0.004)
    parser.add_argument("--trend-risk-fraction", type=float, default=0.002)
    parser.add_argument("--portfolio-stop-fraction", type=float, default=0.005)
    parser.add_argument("--stat-stop-distance-pct", type=float, default=0.008)
    parser.add_argument("--stat-max-gross-leverage", type=float, default=6.0)
    parser.add_argument("--trend-max-gross-leverage", type=float, default=2.0)
    parser.add_argument("--trend-max-weight", type=float, default=0.20)
    parser.add_argument("--daily-soft-stop-pct", type=float, default=0.025)
    parser.add_argument("--time-stop-seconds", type=float, default=1800)
    parser.add_argument("--min-leverage", type=int, default=20)
    parser.add_argument("--max-leverage", type=int, default=50)
    parser.add_argument("--leverage-multiplier", type=float, default=12.0)
    parser.add_argument("--profit-lock-equity-fraction", type=float, default=0.0015)
    parser.add_argument("--min-profit-lock-equity-fraction", type=float, default=0.0005)
    parser.add_argument("--partial-reversion-take-profit-fraction", type=float, default=0.35)
    parser.add_argument("--max-leg-risk-weight", type=float, default=0.62)
    parser.add_argument("--margin-mode", default=os.getenv("OKX_MARGIN_MODE", "isolated"))
    parser.add_argument("--timeout", type=float, default=12)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--retry-delay-seconds", type=float, default=1)
    parser.add_argument("--error-sleep-seconds", type=float, default=5)
    parser.add_argument("--api-error-log-backoff-seconds", type=float, default=300)
    parser.add_argument("--api-cooldown-seconds", type=float, default=90)
    parser.add_argument("--order-book-fallback-multiplier", type=float, default=3.0)
    parser.add_argument("--api-degraded-cost-penalty-pct", type=float, default=0.001)
    parser.add_argument("--log-dir", type=Path, default=ROOT / "策略交易日志")
    parser.add_argument("--memory-db", type=Path, default=ROOT / "策略交易日志" / "trade_memory.db")
    parser.add_argument("--state-path", type=Path, default=ROOT / "runtime" / "dual_core_arbitrage_v3_state.json")
    parser.add_argument("--shadow-state-path", type=Path, default=ROOT / "runtime" / "dual_core_shadow_params.json")
    parser.add_argument("--shadow-samples-path", type=Path, default=ROOT / "策略交易日志" / "shadow_samples.jsonl")
    parser.add_argument("--dataset-path", type=Path, default=ROOT / "策略交易日志" / "training_dataset.csv")
    parser.add_argument("--sampling-budget-path", type=Path, default=ROOT / "runtime" / "dual_core_sampling_budget.json")
    return parser.parse_args()


def _parse_bool(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    lowered = value.strip().lower()
    if lowered in {"1", "true", "yes", "y", "on"}:
        return True
    if lowered in {"0", "false", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError(f"invalid boolean value: {value}")


def main() -> None:
    load_dotenv(ROOT / ".env")
    os.environ["OKX_SIMULATED_TRADING"] = "1"
    os.environ.setdefault("OKX_POSITION_MODE", "long_short")
    args = parse_args()
    runner = DualCoreArbitrageEvolverV3(args)

    def stop(_signum: int, _frame: Any) -> None:
        runner.stop_requested = True
        runner.journal.event("dual_core_stop_signal_received", strategy_version=STRATEGY_VERSION)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    runner.run()


if __name__ == "__main__":
    main()
