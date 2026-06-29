from __future__ import annotations

import json
import ctypes
import math
import os
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv
from trading_system.mission_control.models import (
    AccountCenterMetrics,
    BrainLog,
    ExceptionCenterMetrics,
    LearningAudit,
    MissionControlSnapshot,
    OverviewMetrics,
    PositionRisk,
    RiskCenterMetrics,
    TopStatus,
)


ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
LOG_DIR = Path(os.getenv("OKX_STRATEGY_LOG_DIR", str(ROOT / "策略交易日志")))
EVENTS_PATH = LOG_DIR / "events.jsonl"
DB_PATH = LOG_DIR / "trade_memory.db"
RUNTIME_STATE_PATH = Path(
    os.getenv("OKX_STRATEGY_RUNTIME_STATE", str(ROOT / "runtime" / "strategy_runtime_state.json"))
)
RESEARCH_STATE_PATH = Path(
    os.getenv("OKX_RESEARCH_MONITOR_STATE", str(ROOT / "runtime" / "two_day_research_monitor_active.json"))
)


class MissionControlReader:
    def __init__(self) -> None:
        self._last_cpu_times: tuple[int, int, int] | None = None
        self._okx_client: OKXClient | None = None
        self._live_lock = threading.Lock()
        self._live_refreshing = False
        self._live_cache_at = 0.0
        self._live_cache: dict[str, Any] = {"account": {}, "positions": [], "prices": {}, "markets": {}}
        self._live_error = ""
        self._events_cache_key: tuple[int, int, int] | None = None
        self._events_cache: list[dict[str, Any]] = []
        self._json_cache: dict[str, tuple[int, int, dict[str, Any]]] = {}
        self._trade_stats_cache_at = 0.0
        self._trade_stats_cache: dict[str, Any] | None = None
        self._learning_cache_at = 0.0
        self._learning_cache_key = ""
        self._learning_cache: LearningAudit | None = None

    def snapshot(self) -> MissionControlSnapshot:
        events = self._read_events(3000)
        runtime_state = self._read_json(RUNTIME_STATE_PATH)
        research_state = self._read_json(RESEARCH_STATE_PATH)
        research_score = research_state.get("last_score") or {}
        live = self._live_okx_snapshot()
        live_positions = None if self._live_error or self._live_cache_at <= 0 else live.get("positions", [])
        live_account = live.get("account") or {}
        fallback_account = self._latest_account(events)
        equity = self._to_float((live_account or fallback_account).get("totalEq"))
        positions = self._positions(events, live_positions, live.get("prices") or {}, equity, live.get("markets") or {})
        trade_stats = self._trade_stats()
        overview = self._overview(events, research_score, positions, trade_stats, live_account)
        market_score = overview.market_score
        risk_score = self._risk_score(positions)
        return MissionControlSnapshot(
            top_status=self._top_status(events, runtime_state),
            overview=overview,
            account_center=self._account_center(overview, trade_stats),
            risk_center=self._risk_center(overview, positions, trade_stats),
            exception_center=self._exception_center(events),
            decision={
                "市场结构": self._market_structure(events),
                "市场评分": market_score,
                "交易评分": str(research_score.get("score", "--")),
                "风险评分": str(risk_score),
                "AI信心": overview.ai_confidence,
                "AI建议": self._ai_advice(research_score, positions),
                "AI解释": self._latest_explanation(events, research_score),
                "预计下一动作": self._next_action(events, positions),
            },
            brain_logs=self._brain_logs(events),
            positions=positions,
            learning=self._learning_audit(research_score),
            refreshed_at=datetime.now().strftime("%H:%M:%S"),
        )

    def _top_status(self, events: list[dict[str, Any]], runtime_state: dict[str, Any]) -> TopStatus:
        latest = events[-1] if events else {}
        event_name = str(latest.get("event") or "")
        latest_ts = self._parse_time(str(latest.get("ts") or ""))
        age = (datetime.now() - latest_ts).total_seconds() if latest_ts else 999999
        if "exception" in event_name or age > 120:
            status = "异常"
        elif "research" in event_name or "backtest" in event_name:
            status = "学习"
        else:
            status = "运行"
        return TopStatus(
            ai_status=status,
            current_agent=self._agent_for_event(event_name),
            current_task=self._task_for_event(latest),
            uptime=self._uptime(runtime_state.get("started_at")),
            cpu=self._system_cpu(),
            memory=self._system_memory(),
            threads=str(threading.active_count()),
            websocket="运行" if age < 120 else "异常",
            api_status="异常" if self._live_error else ("正常" if self._live_cache_at > 0 or self._has_recent_api_success(events) else "未知"),
        )

    def _overview(
        self,
        events: list[dict[str, Any]],
        research_score: dict[str, Any],
        positions: list[PositionRisk],
        trade_stats: dict[str, Any],
        live_account: dict[str, Any] | None = None,
    ) -> OverviewMetrics:
        account = live_account or self._latest_account(events)
        market_score = self._market_score(events)
        risk = self._risk_score(positions)
        confidence = self._confidence(market_score, risk, research_score)
        floating_pnl = sum(
            self._money_to_float(position.pnl)
            for position in positions
            if position.direction not in {"--", "", "等待"}
        )
        return OverviewMetrics(
            ai_confidence=f"{confidence:.0f}%",
            market_score=f"{market_score:.0f}",
            total_equity=self._money(account.get("totalEq")),
            today_pnl=self._signed_money(self._to_float(trade_stats["today_pnl"]) + floating_pnl),
            cumulative_pnl=self._signed_money(self._to_float(trade_stats["cumulative_pnl"]) + floating_pnl),
            max_drawdown=f"{trade_stats['max_drawdown']:.2f}%",
            liquidation_probability=self._liquidation_probability(positions),
            consecutive_losses=str(trade_stats["consecutive_losses"]),
        )

    def _brain_logs(self, events: list[dict[str, Any]]) -> list[BrainLog]:
        logs = [self._event_to_brain_log(event) for event in events[-100:]]
        return list(reversed(logs))

    def _positions(
        self,
        events: list[dict[str, Any]],
        live_positions: list[dict[str, Any]] | None = None,
        live_prices: dict[str, Any] | None = None,
        equity: float = 0.0,
        live_markets: dict[str, dict[str, Any]] | None = None,
    ) -> list[PositionRisk]:
        open_trades = self._open_trades()
        live_authoritative = live_positions is not None
        live_prices = live_prices or {}
        live_markets = live_markets or {}
        positions = live_positions if live_authoritative else self._latest_positions_from_events(events, open_trades)
        if live_authoritative and not positions:
            open_trades = {}
        if not positions and not open_trades:
            return [
                self._empty_position("BTC-USDT-SWAP", live_prices, live_markets, events),
                self._empty_position("ETH-USDT-SWAP", live_prices, live_markets, events),
            ]
        result: list[PositionRisk] = []
        for item in positions:
            symbol = str(item.get("instId") or "--")
            pos = self._to_float(item.get("pos"))
            if pos == 0:
                continue
            margin = self._to_float(item.get("margin") or item.get("imr"))
            upl = self._to_float(item.get("upl"))
            current = self._to_float(item.get("markPx") or item.get("last") or live_prices.get(symbol))
            liq = self._to_float(item.get("liqPx"))
            market = live_markets.get(symbol) or {}
            managed = open_trades.get(symbol, {})
            average = self._to_float(item.get("avgPx") or item.get("openAvgPx") or managed.get("entry_price"))
            leverage = self._to_float(item.get("lever")) or self._to_float(managed.get("leverage"))
            return_pct = upl / margin * 100 if margin else 0.0
            position_value = self._position_value(symbol, abs(pos), current or average)
            liquidation_distance = self._liquidation_distance(current, liq)
            risk_score = self._position_risk_score(current, liq, return_pct)
            recommended_size, recommendation_reason = self._recommended_position(position_value, return_pct, current, liq)
            stop_loss = self._stop_loss_text(managed, current, position_value)
            take_profit = self._take_profit_text(managed, position_value)
            data_source = "OKX实时持仓" if live_authoritative else "本地事件推断"
            plain_advice = self._plain_position_advice(
                is_active=True,
                risk_level=self._position_risk_level(current, liq),
                return_pct=return_pct,
                liquidation_distance=liquidation_distance,
                stop_loss=stop_loss,
                take_profit=take_profit,
                data_source=data_source,
            )
            result.append(
                PositionRisk(
                    symbol=symbol,
                    direction=str(item.get("posSide") or item.get("side") or "net"),
                    leverage=f"{leverage:.0f}x" if leverage else "--",
                    current_price=self._price(current),
                    price_change_24h=self._price_change_24h(market),
                    price_updated_at=self._price_updated_at(market),
                    price_age=self._price_age_text(market),
                    price_freshness=self._price_freshness_text(market),
                    quantity=self._quantity(pos),
                    average_price=self._price(average),
                    position_value=self._money(position_value),
                    holding_time=self._holding_time(managed),
                    margin=self._money(margin),
                    pnl=self._signed_money(upl),
                    return_pct=f"{return_pct:+.2f}%" if margin else "--",
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    liquidation_price=self._price(liq),
                    liquidation_distance=liquidation_distance,
                    var95=self._var95(current, managed),
                    recommended_size=recommended_size,
                    recommended_leverage=self._recommended_leverage(leverage),
                    recommendation_reason=recommendation_reason,
                    risk_level=self._position_risk_level(current, liq),
                    risk_score=f"{risk_score}/100 分",
                    suggestion=self._position_suggestion(current, liq, return_pct),
                    plain_advice=plain_advice,
                    data_source=data_source,
                )
            )
        for symbol, trade in open_trades.items():
            if any(position.symbol == symbol for position in result):
                continue
            market = live_markets.get(symbol) or {}
            current = self._to_float(live_prices.get(symbol))
            stop_loss = self._stop_loss_text(trade, current, 0.0)
            take_profit = self._take_profit_text(trade, 0.0)
            result.append(
                PositionRisk(
                    symbol=symbol,
                    direction=str(trade.get("direction") or "--"),
                    leverage=f"{self._to_float(trade.get('leverage')):.0f}x",
                    current_price=self._price(current),
                    price_change_24h=self._price_change_24h(market),
                    price_updated_at=self._price_updated_at(market),
                    price_age=self._price_age_text(market),
                    price_freshness=self._price_freshness_text(market),
                    quantity="--",
                    average_price=self._price(trade.get("entry_price")),
                    position_value="--",
                    holding_time=self._holding_time(trade),
                    margin="--",
                    pnl=self._signed_money(trade.get("final_pnl")),
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    liquidation_price="--",
                    liquidation_distance="--",
                    recommended_size="0%",
                    recommended_leverage=self._recommended_leverage(self._to_float(trade.get("leverage"))),
                    recommendation_reason="无法读取实时持仓，仅显示交易记忆中的 open 记录。",
                    risk_level="未知",
                    risk_score="--",
                    suggestion="观察",
                    plain_advice=self._plain_position_advice(
                        is_active=True,
                        risk_level="未知",
                        return_pct=0.0,
                        liquidation_distance="--",
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        data_source="本地交易记忆",
                    ),
                    data_source="本地交易记忆，非实时账户确认",
                )
            )
        return result

    def _learning_audit(self, research_score: dict[str, Any]) -> LearningAudit:
        now = time.monotonic()
        cache_key = json.dumps(research_score, sort_keys=True, default=str)
        if self._learning_cache and self._learning_cache_key == cache_key and now - self._learning_cache_at < 30.0:
            return self._learning_cache
        suggestions = self._strategy_suggestions()
        reports = self._report_summaries()
        audit = LearningAudit(
            recent_patterns=reports[:4] or ["等待两天模拟交易样本。"],
            winning_features=["等待盈利样本。"] if int(research_score.get("wins") or 0) == 0 else ["盈利样本已出现，等待研究报告更新。"],
            losing_features=[f"最大连续亏损：{research_score.get('max_consecutive_losses', '--')}"],
            recent_backtests=["最近回测状态：等待新假设。"],
            optimization_suggestions=suggestions[:6] or ["暂无新优化建议。"],
            recent_upgrades=["V1.5 Mission Control 数据流接入。"],
            version_history=self._changelog_items(),
        )
        self._learning_cache = audit
        self._learning_cache_key = cache_key
        self._learning_cache_at = now
        return audit

    def _event_to_brain_log(self, event: dict[str, Any]) -> BrainLog:
        name = str(event.get("event") or "")
        timestamp = str(event.get("ts") or "")[-8:] or "--"
        agent = self._agent_for_event(name)
        if name == "signal_scan":
            symbol = str(event.get("symbol") or event.get("inst_id") or "")
            score = self._event_market_score(event)
            return BrainLog(timestamp, agent, f"{symbol}趋势评分{score:.0f}", self._signal_detail(event), "分析")
        if name == "dual_core_brain":
            action = str(event.get("action") or "观察")
            return BrainLog(timestamp, "TraderAgent", f"双核套利：{action}", self._dual_core_detail(event), "分析")
        if name == "dual_core_hedge_updated":
            return BrainLog(timestamp, "ResearchAgent", "更新动态对冲系数", f"hedge={self._fmt(event.get('hedge_ratio'))}", "研究")
        if name == "dual_core_params_evolved":
            return BrainLog(timestamp, "OptimizerAgent", "参数进化完成", json.dumps(event.get("new") or {}, ensure_ascii=False), "学习")
        if name == "dual_core_position_opened":
            return BrainLog(timestamp, "TraderAgent", "双核策略开仓", self._dual_core_opened_detail(event), "交易")
        if name == "dual_core_position_added":
            return BrainLog(
                timestamp,
                "TraderAgent",
                "双核策略加仓",
                f"追加名义金额={self._money(event.get('add_notional'))} Z={self._fmt(event.get('z_score'))} 入场={self._fmt(event.get('entry_z'))}",
                "交易",
            )
        if name == "dual_core_position_closed":
            return BrainLog(timestamp, "TraderAgent", "双核策略平仓", f"{event.get('inst_id', '--')} 原因：{event.get('reason', '--')}", "交易")
        if name == "signal_rejected":
            return BrainLog(timestamp, "RiskAgent", "拒绝交易", f"原因：{event.get('reason', '--')}", "风控")
        if name == "position_opened":
            return BrainLog(timestamp, "TraderAgent", "执行开仓", json.dumps(event, ensure_ascii=False)[:160], "交易")
        if name == "position_added":
            return BrainLog(timestamp, "TraderAgent", "执行加仓", json.dumps(event, ensure_ascii=False)[:160], "交易")
        if name == "position_heartbeat":
            position = event.get("position") or {}
            if event.get("strategy_version") == "v3.1":
                legs = []
                for item in event.get("positions") or []:
                    legs.append(
                        f"{item.get('instId', '--')} {item.get('posSide', '--')} "
                        f"{item.get('lever', '--')}x 浮盈亏={self._signed_money(item.get('upl'))} "
                        f"爆仓价={self._price(item.get('liqPx'))}"
                    )
                detail = (
                    f"模式={position.get('mode', '--')} Z={self._fmt(position.get('zScore'))} "
                    f"入场={self._fmt(position.get('entryZ'))} PnL={self._signed_money(position.get('pnl'))} "
                    f"持仓={self._fmt(position.get('ageSeconds'))}秒 候选={position.get('reasonCandidate') or '继续持有'} | "
                    + " | ".join(legs)
                )
                return BrainLog(timestamp, "TraderAgent", "管理持仓", detail, "交易")
            detail = (
                f"{position.get('instId', '--')} {position.get('posSide', '--')} "
                f"{position.get('lever', '--')}x 浮盈亏={self._signed_money(position.get('upl'))} "
                f"爆仓价={self._price(position.get('liqPx'))}"
            )
            return BrainLog(timestamp, "TraderAgent", "管理持仓", detail, "交易")
        if name == "stop_moved_to_break_even":
            return BrainLog(timestamp, "RiskAgent", "止损推至保本", json.dumps(event, ensure_ascii=False)[:160], "风控")
        if "exception" in name or "failed" in name:
            return BrainLog(timestamp, "RiskAgent", "异常记录", json.dumps(event, ensure_ascii=False)[:160], "异常")
        return BrainLog(timestamp, agent, self._event_title(name), json.dumps(event, ensure_ascii=False)[:160], "运行")

    def _decision_state(self) -> dict[str, str]:
        return {}

    def _dual_core_detail(self, event: dict[str, Any]) -> str:
        mode = str(event.get("mode") or "--")
        action = str(event.get("action") or "--")
        why = str(event.get("why") or "--")
        if event.get("strategy_version") == "v3.1" and mode == "stat_arb":
            cost = event.get("cost_breakdown") if isinstance(event.get("cost_breakdown"), dict) else {}
            cost_detail = (
                f"总成本率={self._pct(event.get('expected_cost_pct'))} "
                f"费率={self._pct(cost.get('fee'))} 盘口={self._pct(cost.get('spread'))} "
                f"滑点={self._pct(cost.get('slippage'))} 资金={self._pct(cost.get('funding'))} 单腿={self._pct(cost.get('leg_risk'))}"
                if cost
                else f"总成本率={self._pct(event.get('expected_cost_pct'))}"
            )
            return (
                f"模式={mode} 动作={action} | "
                f"Z={self._fmt(event.get('z_score'))} 入场={self._fmt(event.get('entry_z'))} 止损Z={self._fmt(event.get('stop_z'))} | "
                f"市场={event.get('market_state', '--')} β={self._fmt(event.get('beta'))} 相关={self._fmt(event.get('corr'))} | "
                f"ADF={self._fmt(event.get('adf_pvalue'))} EG={self._fmt(event.get('engle_granger_pvalue'))} ADF失败={event.get('adf_failures', '--')} | "
                f"Hurst={self._fmt(event.get('hurst'))} 半衰期={self._fmt(event.get('half_life_hours'))}h | "
                f"预期收益率={self._pct(event.get('expected_edge_pct'))} {cost_detail} | WHY={why}"
            )
        if event.get("strategy_version") == "v3.1" and mode == "trend_enhancement":
            return (
                f"模式={mode} 动作={action} | "
                f"标记价={self._price_usdt(event.get('mark_price'))} EMA20={self._price_usdt(event.get('ema20'))} "
                f"ATR={self._price_usdt(event.get('atr'))} ADX={self._fmt(event.get('adx'))} "
                f"量能={event.get('volume_ok', '--')} 4H={self._pct(event.get('four_hour_return'))}"
            )
        if event.get("strategy_version") in {"v3.0", "v3.1"} and mode == "stat_arb":
            return (
                f"模式={mode} 动作={action} | "
                f"Z={self._fmt(event.get('z_score'))} / 入场阈值={self._fmt(event.get('entry_z'))} / 止损Z={self._fmt(event.get('stop_z'))} | "
                f"β={self._fmt(event.get('beta'))} 相关={self._fmt(event.get('corr'))} ADF={self._fmt(event.get('adf_pvalue'))} "
                f"Hurst={self._fmt(event.get('hurst'))} 半衰期={self._fmt(event.get('half_life_hours'))}h | "
                f"预期收益率={self._pct(event.get('expected_edge_pct'))} 成本率={self._pct(event.get('expected_cost_pct'))} | "
                f"WHY={why}"
            )
        if event.get("strategy_version") in {"v3.0", "v3.1"} and mode == "trend_enhancement":
            return (
                f"模式={mode} 动作={action} | "
                f"标记价={self._price_usdt(event.get('mark_price'))} EMA20={self._price_usdt(event.get('ema20'))} "
                f"ATR={self._price_usdt(event.get('atr'))} ADX={self._fmt(event.get('adx'))} "
                f"量能={event.get('volume_ok', '--')}"
            )
        return (
            f"模式={mode} Z={self._fmt(event.get('z_score'))} "
            f"阈值={self._fmt(event.get('entry_z'))}/{self._fmt(event.get('exit_z'))} "
            f"对冲={self._fmt(event.get('hedge_ratio'))} WHY={why}"
        )

    def _dual_core_opened_detail(self, event: dict[str, Any]) -> str:
        trade = event.get("trade") if isinstance(event.get("trade"), dict) else {}
        legs = trade.get("legs") if isinstance(trade.get("legs"), list) else []
        total = 0.0
        parts = []
        for leg in legs:
            if not isinstance(leg, dict):
                continue
            inst_id = str(leg.get("inst_id") or "--")
            size = abs(self._to_float(leg.get("size")))
            entry = self._to_float(leg.get("entry_mark"))
            notional = self._position_value(inst_id, size, entry)
            total += notional
            parts.append(
                f"{inst_id} {leg.get('side', '--')} 名义金额={self._money(notional)} 入场价={self._price_usdt(entry)} 杠杆={leg.get('leverage', '--')}x"
            )
        mode = trade.get("mode") or "--"
        reason = event.get("reason") or "--"
        leg_text = " | ".join(parts) if parts else "明细等待账户确认"
        return f"模式={mode} 总名义金额={self._money(total)} 原因={reason} | {leg_text}"

    def _live_okx_snapshot(self) -> dict[str, Any]:
        if not _env_enabled("MISSION_CONTROL_ALLOW_OKX_READS", default=False):
            with self._live_lock:
                self._live_error = "Mission Control OKX reads disabled by ADR-0016 read-only observer boundary."
            return dict(self._live_cache)
        now = time.monotonic()
        ttl = self._to_float(os.getenv("MISSION_CONTROL_LIVE_TTL_SECONDS", "5")) or 5.0
        with self._live_lock:
            cache = dict(self._live_cache)
            should_refresh = now - self._live_cache_at >= ttl and not self._live_refreshing
            if should_refresh:
                self._live_refreshing = True
        if should_refresh:
            thread = threading.Thread(target=self._refresh_live_cache, name="MissionControlOKXRefresh", daemon=True)
            thread.start()
        return cache

    def _refresh_live_cache(self) -> None:
        now = time.monotonic()
        try:
            client = self._live_client()
            prices, markets = self._live_market_snapshot(client)
            with self._live_lock:
                current = dict(self._live_cache)
                current.update({"prices": prices, "markets": markets})
                self._live_cache = current
                self._live_cache_at = now

            account_response = client.get_balance("USDT")
            positions_response = client.get_positions(inst_type="SWAP")
            account = ((account_response.get("data") or [{}])[0]) or {}
            positions = [
                position
                for position in positions_response.get("data") or []
                if self._to_float(position.get("pos")) != 0
            ]
            with self._live_lock:
                self._live_cache = {"account": account, "positions": positions, "prices": prices, "markets": markets}
                self._live_cache_at = now
                self._live_error = ""
        except Exception as exc:
            with self._live_lock:
                self._live_error = str(exc)
                self._live_cache_at = now
        finally:
            with self._live_lock:
                self._live_refreshing = False

    def _live_market_snapshot(self, client: OKXClient) -> tuple[dict[str, float], dict[str, dict[str, Any]]]:
        prices: dict[str, float] = {}
        markets: dict[str, dict[str, Any]] = {}
        fetched_at = datetime.now()
        for symbol in ["BTC-USDT-SWAP", "ETH-USDT-SWAP"]:
            response = client.get_ticker(symbol)
            item = ((response.get("data") or [{}])[0]) or {}
            mark_response: dict[str, Any] = {}
            try:
                mark_response = client.get_mark_price(symbol)
            except Exception:
                mark_response = {}
            mark_item = ((mark_response.get("data") or [{}])[0]) or {}
            price = self._to_float(mark_item.get("markPx") or item.get("last") or item.get("askPx") or item.get("bidPx"))
            if price:
                prices[symbol] = price
            markets[symbol] = {
                "price": price,
                "last": self._to_float(item.get("last")),
                "markPx": self._to_float(mark_item.get("markPx")),
                "open24h": self._to_float(item.get("open24h")),
                "sodUtc0": self._to_float(item.get("sodUtc0")),
                "sodUtc8": self._to_float(item.get("sodUtc8")),
                "ts": self._to_float(mark_item.get("ts") or item.get("ts")),
                "fetched_at": fetched_at,
                "source": "OKX mark price + ticker" if mark_item else "OKX ticker",
            }
        return prices, markets

    def _live_client(self) -> OKXClient:
        if self._okx_client is None:
            self._okx_client = OKXClient(
                config=OKXClientConfig(
                    simulated_trading=True,
                    timeout=2.0,
                    max_retries=1,
                    retry_delay_seconds=0.2,
                )
            )
        return self._okx_client

    def _read_events(self, limit: int) -> list[dict[str, Any]]:
        if not EVENTS_PATH.exists():
            return []
        stat = EVENTS_PATH.stat()
        cache_key = (stat.st_mtime_ns, stat.st_size, limit)
        if self._events_cache_key == cache_key:
            return list(self._events_cache)
        events: list[dict[str, Any]] = []
        for line in self._tail_lines(EVENTS_PATH, limit):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        self._events_cache_key = cache_key
        self._events_cache = events
        return events

    def _read_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        stat = path.stat()
        key = str(path)
        cached = self._json_cache.get(key)
        if cached and cached[0] == stat.st_mtime_ns and cached[1] == stat.st_size:
            return dict(cached[2])
        try:
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            self._json_cache[key] = (stat.st_mtime_ns, stat.st_size, data)
            return data
        except json.JSONDecodeError:
            return {}

    def _tail_lines(self, path: Path, limit: int) -> list[str]:
        if limit <= 0:
            return []
        block_size = 65536
        data = b""
        with path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            position = handle.tell()
            while position > 0 and data.count(b"\n") <= limit:
                read_size = min(block_size, position)
                position -= read_size
                handle.seek(position)
                data = handle.read(read_size) + data
        return data.decode("utf-8", errors="replace").splitlines()[-limit:]

    def _latest_account(self, events: list[dict[str, Any]]) -> dict[str, Any]:
        for event in reversed(events):
            if event.get("event") == "bootstrap_account":
                return (((event.get("response") or {}).get("data") or [{}])[0]) or {}
        return {}

    def _latest_positions_from_events(self, events: list[dict[str, Any]], open_trades: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        open_trades = open_trades or {}
        for event in reversed(events):
            if self._event_age_seconds(event) > 300:
                continue
            if event.get("event") == "position_heartbeat":
                if not open_trades:
                    continue
                positions = event.get("positions")
                if isinstance(positions, list):
                    return positions
                position = event.get("position")
                if isinstance(position, dict):
                    return [position]
            if event.get("event") == "bootstrap_positions":
                data = ((event.get("response") or {}).get("data") or [])
                return data if isinstance(data, list) else []
        return []

    def _event_age_seconds(self, event: dict[str, Any]) -> float:
        try:
            ts = str(event.get("ts") or event.get("time") or "")
            if not ts:
                return 999999.0
            return max(0.0, (datetime.now() - datetime.fromisoformat(ts)).total_seconds())
        except ValueError:
            return 999999.0

    def _open_trades(self) -> dict[str, dict[str, Any]]:
        if not DB_PATH.exists():
            return {}
        try:
            with sqlite3.connect(DB_PATH) as connection:
                connection.row_factory = sqlite3.Row
                rows = connection.execute("SELECT * FROM trades WHERE status = 'open'").fetchall()
                return {str(row["symbol"]): dict(row) for row in rows}
        except sqlite3.Error:
            return {}

    def _trade_stats(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._trade_stats_cache and now - self._trade_stats_cache_at < 10.0:
            return dict(self._trade_stats_cache)
        stats: dict[str, Any] = {
            "today_pnl": 0.0,
            "cumulative_pnl": 0.0,
            "max_drawdown": 0.0,
            "consecutive_losses": 0,
            "max_consecutive_losses": 0,
            "closed_count": 0,
            "win_rate": "--",
            "profit_loss_ratio": "--",
            "profit_factor": "--",
            "sharpe": "样本不足",
            "sortino": "样本不足",
            "calmar": "样本不足",
            "fee_ratio": "--",
            "funding_fee_ratio": "--",
            "var95": "样本不足",
            "cvar95": "样本不足",
        }
        if not DB_PATH.exists():
            self._trade_stats_cache = stats
            self._trade_stats_cache_at = now
            return stats
        today = datetime.now().date().isoformat()
        try:
            with sqlite3.connect(DB_PATH) as connection:
                connection.row_factory = sqlite3.Row
                rows = []
                if self._table_exists(connection, "research_trades"):
                    rows.extend(connection.execute("SELECT * FROM research_trades ORDER BY closed_at").fetchall())
                if self._table_exists(connection, "trades"):
                    rows.extend(connection.execute("SELECT * FROM trades WHERE status = 'closed' ORDER BY closed_at").fetchall())
        except sqlite3.Error:
            return stats
        rows = sorted(rows, key=lambda row: str(dict(row).get("closed_at") or dict(row).get("updated_at") or ""))
        equity = 0.0
        peak = 0.0
        consecutive = 0
        max_consecutive = 0
        pnl_values: list[float] = []
        return_values: list[float] = []
        wins: list[float] = []
        losses: list[float] = []
        fees = 0.0
        funding_fees = 0.0
        for row in rows:
            item = dict(row)
            pnl = self._to_float(item.get("final_pnl"))
            pnl_values.append(pnl)
            return_pct = self._to_float(item.get("return_pct"))
            if return_pct:
                return_values.append(return_pct)
            if pnl > 0:
                wins.append(pnl)
            elif pnl < 0:
                losses.append(pnl)
            fees += abs(self._to_float(item.get("fees") or item.get("fee")))
            funding_fees += abs(self._to_float(item.get("funding_fee") or item.get("funding_rate")))
            stats["cumulative_pnl"] = float(stats["cumulative_pnl"]) + pnl
            if str(item.get("closed_at") or "").startswith(today):
                stats["today_pnl"] = float(stats["today_pnl"]) + pnl
            equity += pnl
            peak = max(peak, equity)
            if peak:
                stats["max_drawdown"] = max(float(stats["max_drawdown"]), (peak - equity) / abs(peak) * 100)
            if pnl < 0:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0
        stats["consecutive_losses"] = consecutive
        stats["max_consecutive_losses"] = max_consecutive
        stats["closed_count"] = len(pnl_values)
        gross_profit = sum(wins)
        gross_loss = abs(sum(losses))
        gross_abs_pnl = sum(abs(value) for value in pnl_values)
        if pnl_values:
            stats["win_rate"] = f"{len(wins) / len(pnl_values) * 100:.1f}%"
        if wins and losses:
            stats["profit_loss_ratio"] = f"1:{(sum(wins) / len(wins)) / abs(sum(losses) / len(losses)):.2f}"
        elif wins:
            stats["profit_loss_ratio"] = "仅盈利样本"
        elif losses:
            stats["profit_loss_ratio"] = "仅亏损样本"
        if gross_loss > 0:
            stats["profit_factor"] = f"{gross_profit / gross_loss:.2f}"
        elif gross_profit > 0:
            stats["profit_factor"] = "∞"
        if gross_abs_pnl > 0:
            stats["fee_ratio"] = f"{fees / gross_abs_pnl * 100:.2f}%"
            stats["funding_fee_ratio"] = f"{funding_fees / gross_abs_pnl * 100:.2f}%"
        if len(return_values) >= 3:
            stats["sharpe"] = self._ratio(return_values)
            downside = [value for value in return_values if value < 0]
            stats["sortino"] = self._ratio(return_values, downside)
        if float(stats["max_drawdown"]) > 0 and return_values:
            stats["calmar"] = f"{sum(return_values) / float(stats['max_drawdown']):.2f}"
        if len(pnl_values) >= 3:
            stats["var95"] = self._var95_from_pnl(pnl_values)
            stats["cvar95"] = self._cvar95_from_pnl(pnl_values)
        self._trade_stats_cache = stats
        self._trade_stats_cache_at = now
        return stats

    def _account_center(self, overview: OverviewMetrics, trade_stats: dict[str, Any]) -> AccountCenterMetrics:
        return AccountCenterMetrics(
            total_equity=overview.total_equity,
            today_pnl=overview.today_pnl,
            cumulative_pnl=overview.cumulative_pnl,
            max_drawdown=overview.max_drawdown,
            sharpe=str(trade_stats.get("sharpe", "--")),
            calmar=str(trade_stats.get("calmar", "--")),
            sortino=str(trade_stats.get("sortino", "--")),
            win_rate=str(trade_stats.get("win_rate", "--")),
            profit_loss_ratio=str(trade_stats.get("profit_loss_ratio", "--")),
            fee_ratio=str(trade_stats.get("fee_ratio", "--")),
            funding_fee_ratio=str(trade_stats.get("funding_fee_ratio", "--")),
        )

    def _risk_center(
        self,
        overview: OverviewMetrics,
        positions: list[PositionRisk],
        trade_stats: dict[str, Any],
    ) -> RiskCenterMetrics:
        active = [position for position in positions if position.direction not in {"--", ""}]
        recommended_leverage = self._aggregate_recommended(active, "recommended_leverage", "等待")
        recommended_position = self._aggregate_recommended(active, "recommended_size", "空仓观察")
        equity = self._money_to_float(overview.total_equity)
        max_allowed_loss = self._money(equity * 0.02) if equity else "--"
        today_loss = abs(min(0.0, self._money_to_float(overview.today_pnl)))
        budget_left = max(0.0, equity * 0.02 - today_loss) if equity else 0.0
        auto_stop = "正常"
        if int(trade_stats.get("consecutive_losses") or 0) >= 4:
            auto_stop = "连续亏损触发预警"
        if self._to_float(str(overview.max_drawdown).replace("%", "")) >= 50:
            auto_stop = "回撤触发停机"
        return RiskCenterMetrics(
            var95=str(trade_stats.get("var95") or self._aggregate_recommended(active, "var95", "--")),
            cvar95=str(trade_stats.get("cvar95") or "--"),
            liquidation_probability=overview.liquidation_probability,
            recommended_leverage=recommended_leverage,
            recommended_position=recommended_position,
            consecutive_losses=overview.consecutive_losses,
            max_allowed_loss=max_allowed_loss,
            today_risk_budget=self._money(budget_left) if equity else "--",
            auto_stop_status=auto_stop,
        )

    def _exception_center(self, events: list[dict[str, Any]]) -> ExceptionCenterMetrics:
        api_events = {
            "dual_core_api_degraded",
            "order_book_cost_failed",
            "order_book_slippage_failed",
            "leverage_set_failed",
        }
        trade_events = {
            "dual_core_pair_open_failed",
            "dual_core_reduce_failed",
            "dual_core_leg_cleanup_failed",
        }
        risk_events = {
            "risk_exception",
            "risk_failed",
            "risk_alert",
        }

        def event_name(event: dict[str, Any]) -> str:
            return str(event.get("event", "")).lower()

        def event_text(event: dict[str, Any]) -> str:
            return " ".join(
                str(event.get(key, ""))
                for key in ["event", "reason", "error", "message", "msg", "exception", "kind"]
            ).lower()

        def count_if(predicate) -> int:
            return sum(1 for event in events if predicate(event))

        def is_api_exception(event: dict[str, Any]) -> bool:
            name = event_name(event)
            text = event_text(event)
            if name in api_events:
                return True
            if name in {"exception", "dual_core_exception"}:
                return any(token in text for token in ["okxapierror", "network", "http", "ssl", "timeout", "api"])
            return False

        def is_websocket_exception(event: dict[str, Any]) -> bool:
            text = event_text(event)
            return "websocket" in text and any(token in text for token in ["exception", "failed", "error"])

        def is_thread_exception(event: dict[str, Any]) -> bool:
            text = event_text(event)
            return "thread" in text and any(token in text for token in ["exception", "failed", "error"])

        def is_trade_exception(event: dict[str, Any]) -> bool:
            name = event_name(event)
            text = event_text(event)
            if name in trade_events:
                return True
            if name in {"exception", "dual_core_exception"}:
                return any(token in text for token in ["order", "trade", "position"]) and any(token in text for token in ["failed", "error", "exception"])
            return False

        def is_risk_exception(event: dict[str, Any]) -> bool:
            name = event_name(event)
            text = event_text(event)
            return name in risk_events or ("risk" in text and any(token in text for token in ["exception", "failed", "error"]))

        reconnect_events = [event for event in events if "reconnect" in str(event.get("event", "")).lower()]
        latest_reconnect = str(reconnect_events[-1].get("ts", ""))[-8:] if reconnect_events else "无"
        return ExceptionCenterMetrics(
            api_exceptions=f"{count_if(is_api_exception)} 次",
            websocket_exceptions=f"{count_if(is_websocket_exception)} 次",
            thread_exceptions=f"{count_if(is_thread_exception)} 次",
            trade_exceptions=f"{count_if(is_trade_exception)} 次",
            risk_exceptions=f"{count_if(is_risk_exception)} 次",
            reconnect_records=f"{len(reconnect_events)} 次 / 最近 {latest_reconnect}",
        )

    def _strategy_suggestions(self) -> list[str]:
        if not DB_PATH.exists():
            return []
        try:
            with sqlite3.connect(DB_PATH) as connection:
                connection.row_factory = sqlite3.Row
                if not self._table_exists(connection, "strategy_suggestions"):
                    return []
                rows = connection.execute(
                    "SELECT title, proposed_change, status FROM strategy_suggestions ORDER BY created_at DESC LIMIT 10"
                ).fetchall()
                return [f"{row['title']}：{row['proposed_change']}（{row['status']}）" for row in rows]
        except sqlite3.Error:
            return []

    def _report_summaries(self) -> list[str]:
        report_dir = LOG_DIR / "research_reports"
        if not report_dir.exists():
            return []
        items = []
        for path in sorted(report_dir.glob("*.md"), key=lambda item: item.stat().st_mtime, reverse=True)[:4]:
            items.append(path.name)
        return items

    def _changelog_items(self) -> list[str]:
        path = ROOT / "CHANGELOG.md"
        if not path.exists():
            return []
        lines = [line.strip("- ").strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
        return [line for line in lines if line and not line.startswith("#")][:8]

    def _market_score(self, events: list[dict[str, Any]]) -> float:
        scores = [self._event_market_score(event) for event in events[-20:] if event.get("event") == "signal_scan"]
        return sum(scores[-4:]) / len(scores[-4:]) if scores else 0.0

    def _event_market_score(self, event: dict[str, Any]) -> float:
        ema20 = self._to_float(event.get("ema20"))
        ema60 = self._to_float(event.get("ema60"))
        rsi = self._to_float(event.get("rsi"))
        atr = self._to_float(event.get("atr"))
        trend = min(35.0, abs(ema20 - ema60) / max(abs(ema60), 1.0) * 7000)
        rsi_score = max(0.0, 30.0 - abs(50.0 - rsi)) if rsi else 0.0
        volatility = min(25.0, atr / max(abs(ema60), 1.0) * 12000)
        return max(0.0, min(100.0, trend + rsi_score + volatility + 10))

    def _risk_score(self, positions: list[PositionRisk]) -> int:
        active = [position for position in positions if position.direction not in {"--", ""}]
        if not active:
            return 15
        if any(position.risk_level in {"高", "危险"} for position in active):
            return 80
        if any(position.risk_level == "中" for position in active):
            return 55
        return 30

    def _confidence(self, market_score: float, risk_score: int, research_score: dict[str, Any]) -> float:
        trade_score = self._to_float(research_score.get("score"))
        confidence = market_score * 0.45 + trade_score * 0.35 + max(0, 100 - risk_score) * 0.20
        return max(0.0, min(100.0, confidence))

    def _market_structure(self, events: list[dict[str, Any]]) -> str:
        score = self._market_score(events)
        if score >= 70:
            return "趋势"
        if score >= 40:
            return "震荡"
        return "混沌"

    def _ai_advice(self, research_score: dict[str, Any], positions: list[PositionRisk]) -> str:
        if any(position.suggestion == "减仓" for position in positions):
            return "REDUCE（减仓）"
        if int(self._to_float(research_score.get("score"))) < 60:
            return "WAIT（等待）"
        return "WAIT（等待）"

    def _latest_explanation(self, events: list[dict[str, Any]], research_score: dict[str, Any]) -> str:
        for event in reversed(events):
            if event.get("event") == "dual_core_brain":
                why = str(event.get("why") or "")
                if why:
                    return f"双核v3：{why}"
            if event.get("event") == "signal_rejected":
                return f"拒绝交易：{event.get('reason', '--')}"
            if event.get("event") == "signal_scan":
                return self._signal_detail(event)
        return str(research_score.get("reason") or "等待更多策略样本。")

    def _next_action(self, events: list[dict[str, Any]], positions: list[PositionRisk]) -> str:
        if any(position.direction not in {"--", ""} for position in positions):
            return "管理仓位，持续检查止损止盈。"
        latest = events[-1] if events else {}
        if latest.get("event") == "signal_scan":
            return "继续分析BTC/ETH，等待高质量信号。"
        if latest.get("event") == "dual_core_brain":
            action = str(latest.get("action") or "WAIT")
            if action == "WAIT":
                return "继续等待价差达到动态阈值，并确认收益覆盖成本。"
            return "准备执行双核策略动作，并检查盘口、资金费率和清算距离。"
        return "等待下一轮检测。"

    def _task_for_event(self, event: dict[str, Any]) -> str:
        name = str(event.get("event") or "")
        symbol = str(event.get("symbol") or "")
        if name == "signal_scan" and symbol:
            return f"分析{symbol}"
        if name in {"position_opened", "position_added", "position_heartbeat", "trade_closed", "dual_core_position_opened", "dual_core_position_closed"}:
            return "管理仓位"
        if name.startswith("dual_core"):
            return "双核套利观察"
        if "research" in name or "backtest" in name:
            return "学习交易"
        return "等待信号"

    def _agent_for_event(self, event_name: str) -> str:
        if event_name in {"signal_scan", "signal", "order", "position_opened", "position_added", "position_heartbeat", "trade_closed", "dual_core_brain", "dual_core_position_opened", "dual_core_position_closed"}:
            return "TraderAgent"
        if event_name in {"dual_core_hedge_updated"}:
            return "ResearchAgent"
        if event_name in {"dual_core_params_evolved"}:
            return "OptimizerAgent"
        if "risk" in event_name or "rejected" in event_name or "stop" in event_name:
            return "RiskAgent"
        if "research" in event_name or "backtest" in event_name or "analysis" in event_name:
            return "ResearchAgent"
        return "ManagerAgent"

    def _event_title(self, event_name: str) -> str:
        mapping = {
            "demo_autotrader_started": "AI交易进程启动",
            "demo_mode_forced": "确认模拟盘",
            "bootstrap_account": "读取账户",
            "bootstrap_positions": "读取持仓",
            "api_reconnected": "API自动重连",
        }
        return mapping.get(event_name, event_name or "运行事件")

    def _signal_detail(self, event: dict[str, Any]) -> str:
        return (
            f"EMA20={self._price_usdt(event.get('ema20'))} "
            f"EMA60={self._price_usdt(event.get('ema60'))} "
            f"RSI={self._fmt(event.get('rsi'))} "
            f"ATR={self._price_usdt(event.get('atr'))}"
        )

    def _has_recent_api_success(self, events: list[dict[str, Any]]) -> bool:
        return any(event.get("event") in {"bootstrap_account", "bootstrap_positions", "api_reconnected"} for event in events[-200:])

    def _liquidation_probability(self, positions: list[PositionRisk]) -> str:
        active = [position for position in positions if position.direction not in {"--", ""}]
        if not active:
            return "0.00%"
        if any(position.risk_level == "危险" for position in active):
            return "高"
        if any(position.risk_level == "高" for position in active):
            return "中"
        return "低"

    def _position_risk_level(self, current: float, liquidation: float) -> str:
        if current <= 0 or liquidation <= 0:
            return "未知"
        distance = abs(current - liquidation) / current * 100
        if distance < 1.0:
            return "危险"
        if distance < 2.0:
            return "高"
        if distance < 4.0:
            return "中"
        return "低"

    def _position_risk_score(self, current: float, liquidation: float, return_pct: float) -> int:
        if current <= 0:
            return 50
        if liquidation <= 0:
            base = 8
        else:
            distance = abs(current - liquidation) / current * 100
            if distance <= 0:
                base = 100
            elif distance < 1:
                base = 90
            elif distance < 2:
                base = 75
            elif distance < 4:
                base = 55
            elif distance < 8:
                base = 35
            else:
                base = 15
        if return_pct < -5:
            base += 15
        elif return_pct < -3:
            base += 10
        elif return_pct < -1:
            base += 5
        elif return_pct > 2:
            base -= 5
        return max(1, min(100, int(round(base))))

    def _position_suggestion(self, current: float, liquidation: float, return_pct: float) -> str:
        level = self._position_risk_level(current, liquidation)
        if level in {"危险", "高"}:
            return "减仓"
        if return_pct < -3:
            return "平仓"
        if current > 0:
            return "继续持有"
        return "等待"

    def _recommended_leverage(self, leverage: float) -> str:
        if leverage <= 0:
            return "--"
        if leverage >= 80:
            return "50"
        if leverage >= 50:
            return f"{max(1, min(100, int(leverage * 0.8)))}"
        return f"{max(1, min(100, int(round(leverage))))}"

    def _recommended_position(self, position_value: float, return_pct: float, current: float, liquidation: float) -> tuple[str, str]:
        risk_level = self._position_risk_level(current, liquidation)
        if position_value <= 0:
            return "0%", "没有有效实时仓位，推荐保持空仓观察。"
        if risk_level in {"危险", "高"}:
            return "50%", f"清算距离偏近，风险等级={risk_level}，建议把当前仓位降到约 50%。"
        if return_pct < -3:
            return "0%", f"收益率 {return_pct:.2f}% 已低于亏损阈值，建议平仓或等待组合止损执行。"
        if risk_level == "中":
            return "75%", "清算距离进入中等风险区，建议降低 25% 暴露。"
        return "100%", "当前清算距离充足且未触发亏损阈值，推荐仓位与当前仓位一致。"

    def _empty_position(
        self,
        symbol: str,
        live_prices: dict[str, Any],
        live_markets: dict[str, dict[str, Any]],
        events: list[dict[str, Any]],
    ) -> PositionRisk:
        market = live_markets.get(symbol) or {}
        symbol_brief = "BTC" if "BTC" in symbol else "ETH" if "ETH" in symbol else symbol
        latest_reason = self._latest_wait_reason(symbol_brief, events)
        return PositionRisk(
            symbol=symbol,
            current_price=self._price(market.get("price") or live_prices.get(symbol)),
            price_change_24h=self._price_change_24h(market),
            price_updated_at=self._price_updated_at(market),
            price_age=self._price_age_text(market),
            price_freshness=self._price_freshness_text(market),
            suggestion="等待",
            plain_advice=f"无持仓。AI 正在观察 {symbol_brief}，暂时没有足够好的开仓理由。{latest_reason}",
            data_source=str(market.get("source") or "OKX ticker / 本地缓存"),
        )

    def _latest_wait_reason(self, symbol: str, events: list[dict[str, Any]]) -> str:
        for event in reversed(events[-80:]):
            event_symbol = str(event.get("symbol") or event.get("instId") or "")
            if symbol not in event_symbol and event.get("mode") != "stat_arb":
                continue
            why = str(event.get("why") or "")
            if why:
                return f"最近原因：{self._plain_wait_reason(why)}"
        return "最近原因：等待更清晰的价格优势。"

    def _plain_wait_reason(self, why: str) -> str:
        mapping = {
            "cointegration_filter_failed": "BTC/ETH 关系还不够稳定",
            "engle_granger_failed": "协整检验还没通过",
            "z_not_extreme": "价差还没偏离到值得出手",
            "edge_less_than_0.35x_cost": "预期收益还不够覆盖交易成本",
            "edge_less_than_0.5x_cost": "预期收益还不够覆盖交易成本",
            "api_cooldown": "API 刚抖动过，系统先保守等待",
        }
        parts = [part.strip() for part in why.split(",") if part.strip()]
        plain = [mapping.get(part, part) for part in parts[:3]]
        return "；".join(plain) if plain else "等待更多证据。"

    def _liquidation_distance(self, current: float, liquidation: float) -> str:
        if current <= 0 or liquidation <= 0:
            return "--"
        return f"{abs(current - liquidation) / current * 100:.2f}%"

    def _price_change_24h(self, market: dict[str, Any]) -> str:
        price = self._to_float(market.get("price") or market.get("last"))
        day_open = self._to_float(market.get("sodUtc0") or market.get("sodUtc8") or market.get("open24h"))
        if price <= 0 or day_open <= 0:
            return "--"
        return f"{(price - day_open) / day_open * 100:+.2f}%"

    def _price_updated_at(self, market: dict[str, Any]) -> str:
        ts = self._market_timestamp_seconds(market)
        if ts <= 0:
            fetched_at = market.get("fetched_at")
            if isinstance(fetched_at, datetime):
                return fetched_at.strftime("%H:%M:%S")
            return "--"
        return datetime.fromtimestamp(ts).strftime("%H:%M:%S")

    def _price_age_text(self, market: dict[str, Any]) -> str:
        ts = self._market_timestamp_seconds(market)
        if ts <= 0:
            fetched_at = market.get("fetched_at")
            if isinstance(fetched_at, datetime):
                age = max(0, int((datetime.now() - fetched_at).total_seconds()))
            else:
                return "--"
        else:
            age = max(0, int(time.time() - ts))
        if age < 60:
            return f"{age} 秒前"
        minutes, seconds = divmod(age, 60)
        return f"{minutes}分{seconds}秒前"

    def _price_freshness_text(self, market: dict[str, Any]) -> str:
        ts = self._market_timestamp_seconds(market)
        if ts <= 0:
            return "等待实时价格"
        age = max(0, int(time.time() - ts))
        if age > 30:
            return "价格可能过期"
        if age > 10:
            return "价格数据变慢"
        return "价格实时"

    def _market_timestamp_seconds(self, market: dict[str, Any]) -> float:
        ts = self._to_float(market.get("ts"))
        if ts > 1_000_000_000_000:
            return ts / 1000.0
        if ts > 1_000_000_000:
            return ts
        return 0.0

    def _plain_position_advice(
        self,
        *,
        is_active: bool,
        risk_level: str,
        return_pct: float,
        liquidation_distance: str,
        stop_loss: str,
        take_profit: str,
        data_source: str,
    ) -> str:
        if not is_active:
            return "无持仓。AI 正在观察市场，暂时不需要管理仓位。"
        source_note = "实时账户已确认" if "OKX实时" in data_source else "注意：这不是实时账户确认"
        if risk_level in {"危险", "高"}:
            risk_text = f"强平距离只有 {liquidation_distance}，仓位风险已经偏高。"
        elif risk_level == "中":
            risk_text = f"强平距离约 {liquidation_distance}，需要继续盯紧。"
        elif risk_level == "低":
            risk_text = f"强平距离约 {liquidation_distance}，当前离危险线较远。"
        else:
            risk_text = "暂时无法确认强平距离。"
        pnl_text = "目前是浮盈。" if return_pct > 0 else "目前是浮亏。" if return_pct < 0 else "盈亏接近持平。"
        stop_text = "止盈止损已有规则。" if stop_loss != "--" or take_profit != "--" else "暂时没有明确止盈止损价。"
        return f"{pnl_text}{risk_text}{stop_text}{source_note}。"

    def _position_value(self, symbol: str, quantity: float, price: float) -> float:
        if quantity <= 0 or price <= 0:
            return 0.0
        if "BTC" in symbol:
            contract_value = 0.01
        elif "ETH" in symbol:
            contract_value = 0.1
        else:
            contract_value = 1.0
        return quantity * contract_value * price

    def _quantity(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:,.4f}".rstrip("0").rstrip(".") if number else "--"

    def _holding_time(self, trade: dict[str, Any]) -> str:
        opened_at = str(trade.get("opened_at") or "")
        if not opened_at:
            seconds = self._to_float(trade.get("holding_seconds"))
        else:
            opened = self._parse_time(opened_at)
            seconds = max(0.0, (datetime.now() - opened).total_seconds()) if opened else self._to_float(trade.get("holding_seconds"))
        if seconds <= 0:
            return "--"
        hours, remainder = divmod(int(seconds), 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{hours}h {minutes}m" if hours else f"{minutes}m"

    def _stop_loss_text(self, managed: dict[str, Any], current: float, position_value: float) -> str:
        price = self._price(managed.get("stop_loss_price"))
        if price != "--":
            amount = self._price_stop_amount(managed, current)
            return f"{price} / 约 {self._signed_money(-amount)}" if amount > 0 else price
        amount = self._portfolio_stop_amount(managed, position_value)
        return f"约 {self._signed_money(-amount)}"

    def _take_profit_text(self, managed: dict[str, Any], position_value: float) -> str:
        price = self._price(managed.get("take_profit_price"))
        if price != "--":
            return price
        amount = self._portfolio_stop_amount(managed, position_value) * 5
        return f"约 {self._signed_money(amount)}"

    def _portfolio_stop_amount(self, managed: dict[str, Any], position_value: float) -> float:
        if position_value > 0:
            return position_value * 0.005
        notional = self._raw_notional(managed)
        if notional > 0:
            return notional * 0.005
        entry = self._to_float(managed.get("entry_price"))
        leverage = max(1.0, self._to_float(managed.get("leverage")) or 1.0)
        if entry > 0:
            return entry / leverage * 0.005
        return 0.0

    def _raw_notional(self, managed: dict[str, Any]) -> float:
        raw = managed.get("raw_json")
        if not raw:
            return 0.0
        try:
            payload = json.loads(str(raw))
        except json.JSONDecodeError:
            return 0.0
        return self._to_float(payload.get("notional"))

    def _price_stop_amount(self, managed: dict[str, Any], current: float) -> float:
        entry = self._to_float(managed.get("entry_price"))
        stop = self._to_float(managed.get("stop_loss_price"))
        if entry <= 0 or stop <= 0:
            return 0.0
        notional = self._to_float(managed.get("notional"))
        if notional <= 0:
            notional = self._to_float(managed.get("entry_price"))
        return abs(entry - stop) / max(current or entry, 1e-9) * notional

    def _var95(self, current: float, managed: dict[str, Any]) -> str:
        stop = self._to_float(managed.get("stop_loss_price"))
        if current > 0 and stop > 0:
            return f"{abs(current - stop) / current * 100:.2f}%"
        return "--"

    def _ratio(self, values: list[float], denominator_values: list[float] | None = None) -> str:
        base = denominator_values if denominator_values is not None else values
        if len(values) < 3 or len(base) < 2:
            return "样本不足"
        avg = sum(values) / len(values)
        variance = sum((value - sum(base) / len(base)) ** 2 for value in base) / len(base)
        std = math.sqrt(variance)
        if std == 0:
            return "∞" if avg > 0 else "0.00"
        return f"{avg / std:.2f}"

    def _var95_from_pnl(self, values: list[float]) -> str:
        losses = sorted(value for value in values if value < 0)
        if not losses:
            return "0.0000 USDT"
        index = max(0, math.ceil(len(losses) * 0.05) - 1)
        return self._signed_money(losses[index])

    def _cvar95_from_pnl(self, values: list[float]) -> str:
        losses = sorted(value for value in values if value < 0)
        if not losses:
            return "0.0000 USDT"
        index = max(1, math.ceil(len(losses) * 0.05))
        return self._signed_money(sum(losses[:index]) / index)

    def _aggregate_recommended(self, positions: list[PositionRisk], attr: str, empty: str) -> str:
        values = [str(getattr(position, attr)) for position in positions if str(getattr(position, attr)) not in {"", "--"}]
        if not values:
            return empty
        unique = []
        for value in values:
            if value not in unique:
                unique.append(value)
        return " / ".join(unique[:3])

    def _system_cpu(self) -> str:
        if os.name != "nt":
            return "--"
        try:
            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime", ctypes.c_ulong)]

            def to_int(value: FILETIME) -> int:
                return (int(value.dwHighDateTime) << 32) + int(value.dwLowDateTime)

            idle = FILETIME()
            kernel = FILETIME()
            user = FILETIME()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
                return "--"
            current = (to_int(idle), to_int(kernel), to_int(user))
            if self._last_cpu_times is None:
                self._last_cpu_times = current
                return "采样中"
            idle_delta = current[0] - self._last_cpu_times[0]
            system_delta = (current[1] - self._last_cpu_times[1]) + (current[2] - self._last_cpu_times[2])
            self._last_cpu_times = current
            if system_delta <= 0:
                return "--"
            return f"{max(0.0, min(100.0, (system_delta - idle_delta) / system_delta * 100)):.1f}%"
        except Exception:
            return "--"

    def _system_memory(self) -> str:
        if os.name != "nt":
            return "--"
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return "--"
            used_gb = (status.ullTotalPhys - status.ullAvailPhys) / 1024**3
            total_gb = status.ullTotalPhys / 1024**3
            return f"{status.dwMemoryLoad:.0f}% / {used_gb:.1f}G/{total_gb:.1f}G"
        except Exception:
            return "--"

    def _money_to_float(self, value: Any) -> float:
        text = str(value or "")
        for token in ["USDT", ",", "+", "%"]:
            text = text.replace(token, "")
        return self._to_float(text.strip())

    def _table_exists(self, connection: sqlite3.Connection, table_name: str) -> bool:
        return connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        ).fetchone() is not None

    def _parse_time(self, value: str) -> datetime | None:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None

    def _uptime(self, started_at: Any) -> str:
        start = self._parse_time(str(started_at or ""))
        if not start:
            return "--"
        seconds = max(0, int((datetime.now() - start).total_seconds()))
        hours, remainder = divmod(seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{hours}小时{minutes}分钟"

    def _to_float(self, value: Any) -> float:
        try:
            if value in (None, ""):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _money(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:,.2f} USDT" if number else "--"

    def _signed_money(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:+,.4f} USDT" if number else "0.0000 USDT"

    def _price(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:,.2f}" if number else "--"

    def _price_usdt(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:,.2f} USDT" if number else "--"

    def _pct(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number * 100:+.2f}%" if number else "0.00%"

    def _fmt(self, value: Any) -> str:
        number = self._to_float(value)
        return f"{number:.2f}" if number else "--"


def _env_enabled(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}
