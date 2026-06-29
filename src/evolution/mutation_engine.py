from __future__ import annotations

import copy
import hashlib
import random
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .genome_loader import save_genome


MUTATION_WHITELIST = {
    "entry_rules.min_zscore",
    "entry_rules.max_zscore",
    "entry_rules.min_cointegration_score",
    "entry_rules.max_half_life",
    "entry_rules.max_beta_jump",
    "filters.min_edge_cost_multiple",
    "filters.min_volume_ratio",
    "filters.max_orderbook_cost",
    "exit_rules.take_profit_zscore",
    "exit_rules.stop_loss_zscore",
    "exit_rules.max_holding_minutes",
    "regime_bias",
}

MUTATION_BLACKLIST = {
    "exchange_mode",
    "simulated_trading",
    "sampling_mode",
    "api_config",
    "order_execution_function",
    "loss_stop_hard_limits",
    "trade_engine_safety_assertions",
    "source",
    "execution_allowed",
}


class MutationEngine:
    def __init__(self, output_dir: Path, max_mutations_per_cycle: int = 20, seed: int = 11) -> None:
        self.output_dir = output_dir
        self.max_mutations_per_cycle = max(0, int(max_mutations_per_cycle))
        self.random = random.Random(seed)

    def generate(self, genomes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        mutations: list[dict[str, Any]] = []
        if not genomes or self.max_mutations_per_cycle <= 0:
            return mutations
        per_parent = max(1, self.max_mutations_per_cycle // len(genomes))
        for genome in genomes:
            for _ in range(per_parent):
                if len(mutations) >= self.max_mutations_per_cycle:
                    break
                mutation = self.mutate(genome)
                path = self.output_dir / f"{mutation['strategy_id']}.json"
                save_genome(mutation, path)
                mutations.append(mutation)
        return mutations

    def mutate(self, genome: dict[str, Any]) -> dict[str, Any]:
        parent_id = str(genome.get("strategy_id"))
        mutation = copy.deepcopy({key: value for key, value in genome.items() if not str(key).startswith("_")})
        bounds = mutation.get("mutation_bounds") if isinstance(mutation.get("mutation_bounds"), dict) else {}
        mutable_fields = [field for field in bounds if field in MUTATION_WHITELIST]
        if not mutable_fields:
            mutable_fields = ["regime_bias"]
        field = self.random.choice(mutable_fields)
        old_value = _get_nested(mutation, field)
        new_value = self._mutated_value(old_value, bounds.get(field), field)
        _set_nested(mutation, field, new_value)
        created_at = datetime.now(UTC).isoformat(timespec="seconds")
        mutation_id = self._mutation_id(parent_id, field, old_value, new_value, created_at)
        mutation["strategy_id"] = f"{parent_id}_{mutation_id}"
        mutation["parent_id"] = parent_id
        mutation["enabled"] = False
        mutation["promotion_status"] = "mutated"
        mutation["mutation_id"] = mutation_id
        mutation["mutation_diff"] = {field: {"old": old_value, "new": new_value}}
        mutation["mutation_created_at"] = created_at
        mutation["mutation_reason"] = f"bounded whitelist mutation on {field}"
        return mutation

    def _mutated_value(self, old_value: Any, bounds: Any, field: str) -> Any:
        if field == "regime_bias" and isinstance(old_value, dict):
            result = dict(old_value)
            if result:
                key = self.random.choice(sorted(result))
                result[key] = round(max(0.0, min(1.5, float(result[key]) + self.random.uniform(-0.15, 0.15))), 4)
            return result
        if isinstance(bounds, list) and len(bounds) == 2:
            low = float(bounds[0])
            high = float(bounds[1])
            base = float(old_value or low)
            span = high - low
            value = max(low, min(high, base + self.random.uniform(-0.12 * span, 0.12 * span)))
            return int(round(value)) if isinstance(old_value, int) else round(value, 6)
        return old_value

    def _mutation_id(self, parent_id: str, field: str, old_value: Any, new_value: Any, created_at: str) -> str:
        payload = f"{parent_id}|{field}|{old_value}|{new_value}|{created_at}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _get_nested(payload: dict[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def _set_nested(payload: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current = payload
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value
