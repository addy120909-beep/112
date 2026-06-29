from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


FORBIDDEN_GENOME_KEYS = {
    "exchange_mode",
    "simulated_trading",
    "sampling_mode",
    "api_key",
    "api_secret",
    "passphrase",
    "order_execution_path",
    "order_execution_function",
    "execution_allowed",
    "source",
}

VALID_PROMOTION_STATUS = {
    "base",
    "mutated",
    "backtest_passed",
    "shadow_passed",
    "candidate",
    "rejected",
    "retired",
}


@dataclass(frozen=True)
class GenomeValidationResult:
    valid: bool
    errors: list[str]


def load_genome(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    result = validate_genome(payload)
    if not result.valid:
        raise ValueError("; ".join(result.errors))
    payload["_path"] = str(path)
    return payload


def load_genomes(directory: Path, include_mutated: bool = True) -> list[dict[str, Any]]:
    if not directory.exists():
        return []
    paths = sorted(directory.glob("*.json"))
    if include_mutated and (directory / "mutated").exists():
        paths.extend(sorted((directory / "mutated").glob("*.json")))
    genomes = []
    for path in paths:
        genomes.append(load_genome(path))
    return genomes


def save_genome(genome: dict[str, Any], path: Path) -> None:
    result = validate_genome(genome)
    if not result.valid:
        raise ValueError("; ".join(result.errors))
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = {key: value for key, value in genome.items() if not key.startswith("_")}
    path.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")


def validate_genome(genome: dict[str, Any]) -> GenomeValidationResult:
    errors: list[str] = []
    missing = [key for key in ("strategy_id", "family", "version", "enabled", "entry_rules", "exit_rules", "filters", "risk_limits", "regime_bias", "mutation_bounds", "promotion_status") if key not in genome]
    if missing:
        errors.append(f"missing_required_fields:{','.join(missing)}")
    forbidden = sorted(_find_forbidden_keys(genome))
    if forbidden:
        errors.append(f"forbidden_fields:{','.join(forbidden)}")
    if genome.get("enabled") is not False:
        errors.append("genome_enabled_must_default_false")
    if genome.get("promotion_status") not in VALID_PROMOTION_STATUS:
        errors.append("invalid_promotion_status")
    risk_limits = genome.get("risk_limits") if isinstance(genome.get("risk_limits"), dict) else {}
    if risk_limits.get("shadow_only") is not True:
        errors.append("risk_limits.shadow_only_must_be_true")
    if risk_limits.get("candidate_requires_trade_engine") is not True:
        errors.append("candidate_requires_trade_engine_must_be_true")
    return GenomeValidationResult(valid=not errors, errors=errors)


def _find_forbidden_keys(value: Any, prefix: str = "") -> set[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            full = f"{prefix}.{key}" if prefix else str(key)
            if str(key) in FORBIDDEN_GENOME_KEYS:
                found.add(full)
            found.update(_find_forbidden_keys(item, full))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.update(_find_forbidden_keys(item, f"{prefix}[{index}]"))
    return found
