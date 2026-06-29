from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from itertools import product
from typing import Any, Callable, Iterable

import pandas as pd

from trading_system.backtest.engine import BacktestConfig, BacktestEngine
from trading_system.backtest.models import BacktestResult
from trading_system.backtest.strategy import Strategy


@dataclass(frozen=True)
class OptimizationResult:
    parameters: dict[str, Any]
    score: float
    backtest: BacktestResult


def parameter_grid(space: dict[str, Iterable[Any]]) -> list[dict[str, Any]]:
    keys = list(space.keys())
    values = [list(space[key]) for key in keys]
    return [dict(zip(keys, combination)) for combination in product(*values)]


class ThreadedParameterOptimizer:
    def __init__(
        self,
        config: BacktestConfig,
        strategy_factory: Callable[[dict[str, Any]], Strategy],
        objective: Callable[[BacktestResult], float] | None = None,
        max_workers: int | None = None,
    ) -> None:
        self.config = config
        self.strategy_factory = strategy_factory
        self.objective = objective or default_objective
        self.max_workers = max_workers

    def run(
        self,
        candles: pd.DataFrame,
        search_space: dict[str, Iterable[Any]],
    ) -> list[OptimizationResult]:
        jobs = parameter_grid(search_space)
        results: list[OptimizationResult] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self._run_one, candles, parameters): parameters
                for parameters in jobs
            }
            for future in as_completed(futures):
                results.append(future.result())
        return sorted(results, key=lambda item: item.score, reverse=True)

    def _run_one(
        self,
        candles: pd.DataFrame,
        parameters: dict[str, Any],
    ) -> OptimizationResult:
        strategy = self.strategy_factory(parameters)
        engine = BacktestEngine(config=self.config, strategy=strategy)
        backtest = engine.run(candles.copy(deep=False), parameters=parameters)
        score = self.objective(backtest)
        return OptimizationResult(parameters=parameters, score=score, backtest=backtest)


def default_objective(result: BacktestResult) -> float:
    total_return = result.metrics["total_return"]
    max_drawdown = result.metrics["max_drawdown"]
    trade_count = result.metrics["trade_count"]
    if trade_count < 3:
        return -1_000.0 + total_return
    return total_return - 1.5 * max_drawdown

