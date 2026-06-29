from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evolution.fitness_evaluator import FitnessEvaluator  # noqa: E402
from evolution.genome_loader import load_genomes, validate_genome  # noqa: E402
from evolution.mutation_engine import MUTATION_WHITELIST, MutationEngine  # noqa: E402
from evolution.promotion_gate import PromotionConfig, PromotionGate  # noqa: E402


class EvolutionEngineTest(unittest.TestCase):
    def test_base_genomes_are_safe_configs(self) -> None:
        genomes = load_genomes(ROOT / "strategy_genomes", include_mutated=False)

        self.assertGreaterEqual(len(genomes), 4)
        for genome in genomes:
            self.assertTrue(validate_genome(genome).valid)
            self.assertFalse(genome["enabled"])
            self.assertEqual(genome["promotion_status"], "base")

    def test_mutation_only_changes_whitelisted_field(self) -> None:
        genome = load_genomes(ROOT / "strategy_genomes", include_mutated=False)[0]
        with tempfile.TemporaryDirectory() as tmp:
            mutation = MutationEngine(Path(tmp), max_mutations_per_cycle=1).mutate(genome)

        diff_keys = set(mutation["mutation_diff"].keys())
        self.assertTrue(diff_keys <= MUTATION_WHITELIST)
        self.assertFalse(mutation["enabled"])
        self.assertEqual(mutation["promotion_status"], "mutated")
        self.assertNotIn("simulated_trading", mutation)
        self.assertNotIn("execution_allowed", mutation)
        self.assertNotIn("source", mutation)

    def test_forbidden_genome_fields_are_rejected(self) -> None:
        genome = load_genomes(ROOT / "strategy_genomes", include_mutated=False)[0]
        genome["simulated_trading"] = True

        result = validate_genome(genome)

        self.assertFalse(result.valid)
        self.assertTrue(any("forbidden_fields" in error for error in result.errors))

    def test_fitness_uses_only_filled_labels_and_insufficient_data_does_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dataset = Path(tmp) / "training_dataset.csv"
            with dataset.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=["label_status", "strategy_branch", "future_spread_return_1h", "future_spread_return_4h", "max_favorable_excursion_1h", "max_adverse_excursion_1h", "regime_type", "timestamp"])
                writer.writeheader()
                writer.writerow({"label_status": "filled", "strategy_branch": "stat_arb", "future_spread_return_1h": "0.01", "future_spread_return_4h": "0.02", "max_favorable_excursion_1h": "0.03", "max_adverse_excursion_1h": "-0.01", "regime_type": "mean_reversion_favorable", "timestamp": "2026-06-28T00:00:00Z"})
                writer.writerow({"label_status": "pending_future_return_fill", "strategy_branch": "stat_arb", "future_spread_return_1h": "999", "future_spread_return_4h": "999", "max_favorable_excursion_1h": "999", "max_adverse_excursion_1h": "0", "regime_type": "mean_reversion_favorable", "timestamp": "2026-06-28T01:00:00Z"})
            genome = load_genomes(ROOT / "strategy_genomes", include_mutated=False)[0]

            row = FitnessEvaluator(dataset, min_fitness_samples=2).evaluate([genome])[0]

            self.assertEqual(row["filled_label_count"], 1)
            self.assertEqual(row["fitness_status"], "insufficient_data")
            self.assertLess(row["avg_future_spread_return_4h"], 1)

    def test_promotion_candidate_is_not_execution_allowed(self) -> None:
        rows = [
            {
                "strategy_id": "g1",
                "family": "stat_arb",
                "selection": "backtest_passed",
                "filled_label_count": 500,
                "regime_coverage_days": 7,
                "avg_future_spread_return_4h": 0.01,
                "win_rate_4h": 0.53,
                "max_drawdown_proxy": 0.01,
                "overfit_penalty": 0.1,
                "regime_coverage": 2,
                "no_data_leakage_detected": True,
            }
        ]

        result = PromotionGate(PromotionConfig()).evaluate(rows)[0]

        self.assertEqual(result["promotion_status"], "candidate")
        self.assertFalse(result["execution_allowed"])
        self.assertTrue(result["candidate_strategy"])


if __name__ == "__main__":
    unittest.main()
