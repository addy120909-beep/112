from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from evolution.fitness_evaluator import FitnessEvaluator  # noqa: E402
from evolution.genome_loader import load_genomes  # noqa: E402
from evolution.mutation_engine import MutationEngine  # noqa: E402
from evolution.promotion_gate import PromotionConfig, PromotionGate  # noqa: E402
from evolution.survival_selector import SurvivalSelector  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run V4.0-AC shadow-only evolution cycle.")
    parser.add_argument("--genome-dir", type=Path, default=ROOT / "strategy_genomes")
    parser.add_argument("--dataset-path", type=Path, default=ROOT / "策略交易日志" / "training_dataset.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "策略交易日志")
    parser.add_argument("--max-mutations-per-cycle", type=int, default=20)
    parser.add_argument("--min-fitness-samples", type=int, default=100)
    parser.add_argument("--min-promotion-samples", type=int, default=500)
    parser.add_argument("--min-promotion-regime-days", type=int, default=7)
    parser.add_argument("--max-overfit-penalty", type=float, default=0.35)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    genomes = load_genomes(args.genome_dir, include_mutated=False)
    mutations = MutationEngine(args.genome_dir / "mutated", args.max_mutations_per_cycle).generate(genomes)
    all_genomes = genomes + mutations
    evaluator = FitnessEvaluator(args.dataset_path, args.min_fitness_samples)
    fitness_rows = evaluator.evaluate(all_genomes)
    evaluator.write_reports(
        fitness_rows,
        args.output_dir / "evolution_fitness_report.csv",
        args.output_dir / "evolution_fitness_report.md",
        args.output_dir / "evolution_fitness_report.json",
    )
    selector = SurvivalSelector()
    selections = selector.select(fitness_rows)
    selector.write_reports(
        selections,
        args.output_dir / "evolution_selection_report.md",
        args.output_dir / "evolution_selection_report.json",
    )
    gate = PromotionGate(
        PromotionConfig(
            min_labeled_samples=args.min_promotion_samples,
            min_regime_coverage_days=args.min_promotion_regime_days,
            max_overfit_penalty=args.max_overfit_penalty,
        )
    )
    promotion = gate.evaluate(selections)
    gate.write_reports(
        promotion,
        args.output_dir / "promotion_gate_report.md",
        args.output_dir / "promotion_gate_report.json",
    )
    print(
        json.dumps(
            {
                "base_genomes": len(genomes),
                "mutated_genomes": len(mutations),
                "fitness_rows": len(fitness_rows),
                "candidate_count": sum(1 for row in promotion if row.get("candidate_strategy")),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
