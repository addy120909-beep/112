from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SurvivalSelector:
    def select(self, fitness_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        selections = []
        for row in fitness_rows:
            status = row.get("fitness_status")
            if status == "strong":
                selection = "backtest_passed"
                reason = "fitness_status strong with sufficient labeled samples"
            elif status == "passed":
                selection = "keep_mutated"
                reason = "fitness_status passed but not strong"
            elif status == "neutral":
                selection = "keep_for_more_data"
                reason = "fitness neutral; more samples required"
            elif status == "failed":
                selection = "rejected"
                reason = "fitness failed"
            else:
                selection = "pending_more_samples"
                reason = "insufficient labeled samples"
            selections.append({**row, "selection": selection, "pass_reason": reason if selection != "rejected" else "", "reject_reason": reason if selection == "rejected" else ""})
        return selections

    def write_reports(self, selections: list[dict[str, Any]], md_path: Path, json_path: Path) -> None:
        md_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps({"selection": selections}, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = ["# Evolution Selection Report", "", "| strategy_id | fitness_status | selection | reason |", "| --- | --- | --- | --- |"]
        for row in selections:
            reason = row.get("pass_reason") or row.get("reject_reason") or ""
            lines.append(f"| {row.get('strategy_id')} | {row.get('fitness_status')} | {row.get('selection')} | {reason} |")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
