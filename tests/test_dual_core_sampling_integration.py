from __future__ import annotations

import argparse
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_dual_core_arbitrage_evolver_v3 import (  # noqa: E402
    DualCoreArbitrageEvolverV3,
    RegressionState,
    SpreadState,
)


class DualCoreSamplingIntegrationTest(unittest.TestCase):
    def _args(self, tmp: Path) -> argparse.Namespace:
        return argparse.Namespace(
            timeout=1,
            max_retries=1,
            retry_delay_seconds=0,
            log_dir=tmp / "logs",
            memory_db=tmp / "trade_memory.db",
            state_path=tmp / "state.json",
            shadow_state_path=tmp / "shadow_params.json",
            sampling_budget_path=tmp / "budget.json",
            shadow_samples_path=tmp / "shadow_samples.jsonl",
            dataset_path=tmp / "dataset.csv",
            daily_sample_budget=200,
            sampling_dedup_window_seconds=300,
            sampling_max_samples_per_bucket_per_hour=10,
            enable_future_return_labeler=True,
            future_label_horizons="15m,30m,1h,4h",
            enable_structured_block_reasons=True,
            enable_sampling_dataset_report=True,
            cost_coverage_multiple=0.35,
            max_adf_failures=2,
            max_beta_jump=0.18,
            slippage_probe_notional=5000,
            trade_cointegration_score=0.7,
            sampling_mode=True,
            sampling_intrabar_spread=True,
            entry_bar="1m",
            signal_bar="1H",
            min_gross_notional_equity_fraction=0.02,
            stat_risk_fraction=0.004,
            stat_stop_distance_pct=0.008,
            stat_max_gross_leverage=6.0,
            min_leverage=20,
            max_leverage=50,
            margin_mode="isolated",
            max_order_latency_ms=1000,
            api_degraded_cost_penalty_pct=0.001,
            api_cooldown_seconds=90,
            order_book_fallback_multiplier=3.0,
            slippage_rate=0.001,
            taker_fee_rate=0.0005,
            leg_risk_cost_pct=0.0002,
            latency_risk_cost_pct=0.0001,
        )

    def test_borderline_pvalue_records_shadow_without_engle_hard_fail(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runner = DualCoreArbitrageEvolverV3(self._args(Path(directory)))
            runner._expected_pair_cost_breakdown = MagicMock(return_value={"total": 0.001})  # type: ignore[method-assign]
            runner._api_cooldown_active = MagicMock(return_value=False)  # type: ignore[method-assign]
            runner._circuit_breaker_active = MagicMock(return_value=False)  # type: ignore[method-assign]
            runner._recent_closed_stats = MagicMock(return_value={"consecutive_losses": 0, "today_pnl_pct": 0.0})  # type: ignore[method-assign]

            regression = RegressionState(
                alpha=0.0,
                beta=1.0,
                corr=0.9,
                adf_pvalue=0.02,
                hurst=0.3,
                half_life_hours=12,
                beta_jump=0.0,
                cointegration_ok=False,
                stat_weight=0.5,
                trend_weight=0.5,
                engle_granger_pvalue=0.08,
                cointegration_score=0.6,
            )
            spread = SpreadState(
                residual=0.01,
                robust_z=0.7,
                entry_z=1.0,
                stop_z=3.0,
                expected_edge_pct=0.002,
                expected_cost_pct=0.001,
                sample_count=120,
                latest_timestamp="2026-06-28T12:00:00Z",
            )

            opened = runner._try_stat_arb(regression, spread)

            self.assertFalse(opened)
            events = (Path(directory) / "logs" / "events.jsonl").read_text(encoding="utf-8")
            self.assertIn("shadow_trade_sample_recorded", events)
            self.assertIn("cointegration_score_not_trade_grade", events)
            self.assertNotIn("engle_granger_failed", events)
            self.assertTrue((Path(directory) / "dataset.csv").exists())

    def test_trade_engine_safety_rejects_shadow_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runner = DualCoreArbitrageEvolverV3(self._args(Path(directory)))
            from trading_system.live.sampling_architecture import SignalFeatures, cointegration_score

            signal = SignalFeatures(
                timestamp="2026-06-28T12:00:00Z",
                symbol="BTC/ETH",
                spread=0.0,
                zscore=2.0,
                entry_z=1.0,
                p_value=0.02,
                cointegration_score=cointegration_score(0.02),
                volatility=0.01,
            )
            decision = runner.trade_engine.decide(signal, [])

            self.assertFalse(runner._trade_execution_safety_check(signal, decision, source="shadow_trade"))
            events = (Path(directory) / "logs" / "events.jsonl").read_text(encoding="utf-8")
            self.assertIn("execution_rejected_by_safety_assertion", events)
            self.assertIn("forbidden_signal_source:shadow_trade", events)

    def test_trade_engine_safety_rejects_evolution_sources_and_unpromoted_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runner = DualCoreArbitrageEvolverV3(self._args(Path(directory)))
            from trading_system.live.sampling_architecture import SignalFeatures, cointegration_score

            signal = SignalFeatures(
                timestamp="2026-06-28T12:00:00Z",
                symbol="BTC/ETH",
                spread=0.0,
                zscore=2.0,
                entry_z=1.0,
                p_value=0.02,
                cointegration_score=cointegration_score(0.02),
                volatility=0.01,
            )
            decision = runner.trade_engine.decide(signal, [])

            self.assertFalse(runner._trade_execution_safety_check(signal, decision, source="evolution_backtest"))
            self.assertFalse(runner._trade_execution_safety_check(signal, decision, source="mutated_genome"))
            self.assertFalse(runner._trade_execution_safety_check(signal, decision, source="trade_engine", candidate_strategy={"promotion_status": "mutated"}))


if __name__ == "__main__":
    unittest.main()
