from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.backtest.data import normalize_ohlcv
from trading_system.backtest.engine import BacktestConfig, BacktestEngine
from trading_system.backtest.optimization import ThreadedParameterOptimizer
from trading_system.backtest.strategy import DonchianBreakoutParams, DonchianBreakoutStrategy


def synthetic_trend_data(rows: int = 260) -> pd.DataFrame:
    timestamps = pd.date_range("2024-01-01", periods=rows, freq="4h", tz="UTC")
    close = []
    price = 100.0
    for index in range(rows):
        if index < 80:
            price += 0.03
        elif index < 170:
            price += 0.9
        else:
            price += 0.12
        close.append(price)

    data = pd.DataFrame(
        {
            "datetime": timestamps,
            "open": [value * 0.999 for value in close],
            "high": [value * 1.001 for value in close],
            "low": [value * 0.999 for value in close],
            "close": close,
            "volume": [100.0 + index for index in range(rows)],
            "funding_rate": [0.0001 if index % 8 == 0 else 0.0 for index in range(rows)],
        }
    )
    return normalize_ohlcv(data, symbol="BTC/USDT:USDT")


class BacktestFrameworkTest(unittest.TestCase):
    def test_backtest_runs_with_leverage_fees_funding_and_slippage(self) -> None:
        candles = synthetic_trend_data()
        strategy = DonchianBreakoutStrategy(
            DonchianBreakoutParams(
                entry_period=20,
                exit_period=10,
                trend_ema_period=30,
                atr_period=14,
                require_volume_filter=False,
                risk_fraction=0.01,
                leverage=10.0,
            )
        )
        config = BacktestConfig(
            symbol="BTC/USDT:USDT",
            initial_equity=10_000,
            leverage=10.0,
            taker_fee_rate=0.0005,
            slippage_bps=2.0,
        )
        result = BacktestEngine(config, strategy).run(candles)

        self.assertGreaterEqual(result.final_equity, 0)
        self.assertIn("max_drawdown", result.metrics)
        self.assertGreaterEqual(result.metrics["trade_count"], 1)
        self.assertTrue(any(trade.fees > 0 for trade in result.trades))

    def test_threaded_optimizer_returns_sorted_results(self) -> None:
        candles = synthetic_trend_data()
        config = BacktestConfig(symbol="BTC/USDT:USDT", leverage=10.0)

        def factory(parameters: dict[str, object]) -> DonchianBreakoutStrategy:
            return DonchianBreakoutStrategy(
                DonchianBreakoutParams(
                    entry_period=int(parameters["entry_period"]),
                    exit_period=10,
                    trend_ema_period=30,
                    atr_period=14,
                    require_volume_filter=False,
                    leverage=10.0,
                )
            )

        optimizer = ThreadedParameterOptimizer(
            config=config,
            strategy_factory=factory,
            max_workers=2,
        )
        results = optimizer.run(candles, {"entry_period": [15, 20, 25]})

        self.assertEqual(len(results), 3)
        self.assertGreaterEqual(results[0].score, results[-1].score)


if __name__ == "__main__":
    unittest.main()
