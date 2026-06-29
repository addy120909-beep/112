from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOG_DIR = ROOT / "策略交易日志"
LABEL_FIELDS = [
    "future_return_15m",
    "future_return_30m",
    "future_return_1h",
    "future_return_4h",
    "future_spread_return_15m",
    "future_spread_return_30m",
    "future_spread_return_1h",
    "future_spread_return_4h",
    "max_favorable_excursion_1h",
    "max_adverse_excursion_1h",
    "max_favorable_excursion_4h",
    "max_adverse_excursion_4h",
    "label_status",
    "label_filled_at",
    "label_error",
]

HORIZON_MINUTES = {"15m": 15, "30m": 30, "1h": 60, "4h": 240}


@dataclass(frozen=True)
class PricePoint:
    timestamp: datetime
    btc: float | None = None
    eth: float | None = None
    symbol_prices: dict[str, float] | None = None


class FutureReturnLabeler:
    """Backfills future-return labels without changing strategy parameters."""

    def __init__(
        self,
        shadow_samples_path: Path = DEFAULT_LOG_DIR / "shadow_samples.jsonl",
        dataset_path: Path = DEFAULT_LOG_DIR / "training_dataset.csv",
        price_points: Iterable[PricePoint] | None = None,
        horizons: Iterable[str] = ("15m", "30m", "1h", "4h"),
    ) -> None:
        self.shadow_samples_path = shadow_samples_path
        self.dataset_path = dataset_path
        self.price_points = sorted(list(price_points or []), key=lambda item: item.timestamp)
        self.horizons = [item for item in horizons if item in HORIZON_MINUTES]

    def run(self) -> dict[str, int]:
        summary = {"csv_rows": 0, "jsonl_rows": 0, "filled": 0, "pending": 0, "error": 0}
        csv_summary = self._fill_csv()
        jsonl_summary = self._fill_jsonl()
        for key, value in csv_summary.items():
            summary[key] = summary.get(key, 0) + value
        for key, value in jsonl_summary.items():
            summary[key] = summary.get(key, 0) + value
        return summary

    def fill_record(self, record: dict[str, Any]) -> dict[str, Any]:
        updated = dict(record)
        if not self._needs_label(updated):
            return updated
        try:
            timestamp = _parse_datetime(str(updated.get("timestamp") or ""))
            if timestamp is None:
                return self._mark_error(updated, "missing_or_invalid_timestamp")
            if not self.price_points:
                return self._mark_pending(updated, "future_price_data_missing")
            result = self._calculate_labels(updated, timestamp)
            if result is None:
                return self._mark_pending(updated, "future_price_data_insufficient")
            updated.update(result)
            updated["label_status"] = "filled"
            updated["label_filled_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            updated["label_error"] = ""
            return updated
        except Exception as exc:
            return self._mark_error(updated, f"{type(exc).__name__}: {exc}")

    def _fill_csv(self) -> dict[str, int]:
        summary = {"csv_rows": 0, "filled": 0, "pending": 0, "error": 0}
        if not self.dataset_path.exists():
            return summary
        with self.dataset_path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            fieldnames = list(reader.fieldnames or [])
        for field in LABEL_FIELDS:
            if field not in fieldnames:
                fieldnames.append(field)
        updated_rows = []
        for row in rows:
            updated = self.fill_record(row)
            updated_rows.append(updated)
            summary["csv_rows"] += 1
            self._count_status(summary, updated)
        with self.dataset_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in updated_rows:
                writer.writerow({field: row.get(field, "") for field in fieldnames})
        return summary

    def _fill_jsonl(self) -> dict[str, int]:
        summary = {"jsonl_rows": 0, "filled": 0, "pending": 0, "error": 0}
        if not self.shadow_samples_path.exists():
            return summary
        updated_lines = []
        for line in self.shadow_samples_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                updated = self.fill_record(record)
            except Exception as exc:
                updated = {"raw": line, "label_status": "error", "label_error": f"{type(exc).__name__}: {exc}"}
            updated_lines.append(json.dumps(updated, ensure_ascii=False, default=str))
            summary["jsonl_rows"] += 1
            self._count_status(summary, updated)
        self.shadow_samples_path.write_text("\n".join(updated_lines) + ("\n" if updated_lines else ""), encoding="utf-8")
        return summary

    def _calculate_labels(self, record: dict[str, Any], timestamp: datetime) -> dict[str, Any] | None:
        base = self._price_at_or_after(timestamp)
        if base is None:
            return None
        max_horizon = max(HORIZON_MINUTES[item] for item in self.horizons)
        end = self._price_at_or_after(timestamp + timedelta(minutes=max_horizon))
        if end is None:
            return None
        labels: dict[str, Any] = {}
        for horizon in self.horizons:
            point = self._price_at_or_after(timestamp + timedelta(minutes=HORIZON_MINUTES[horizon]))
            if point is None:
                return None
            labels[f"future_return_{horizon}"] = self._single_asset_return(record, base, point)
            labels[f"future_spread_return_{horizon}"] = self._spread_return(record, base, point)
        mfe_1h, mae_1h = self._excursions(record, base, timestamp, 60)
        mfe_4h, mae_4h = self._excursions(record, base, timestamp, 240)
        labels["max_favorable_excursion_1h"] = mfe_1h
        labels["max_adverse_excursion_1h"] = mae_1h
        labels["max_favorable_excursion_4h"] = mfe_4h
        labels["max_adverse_excursion_4h"] = mae_4h
        return labels

    def _single_asset_return(self, record: dict[str, Any], base: PricePoint, future: PricePoint) -> float | str:
        symbol = str(record.get("symbol") or "").upper()
        if "ETH" in symbol and "BTC/ETH" not in symbol and base.eth and future.eth:
            return future.eth / base.eth - 1.0
        if base.btc and future.btc:
            return future.btc / base.btc - 1.0
        price_key = symbol.replace("/", "-")
        if base.symbol_prices and future.symbol_prices and price_key in base.symbol_prices and price_key in future.symbol_prices:
            return future.symbol_prices[price_key] / base.symbol_prices[price_key] - 1.0
        return ""

    def _spread_return(self, record: dict[str, Any], base: PricePoint, future: PricePoint) -> float | str:
        if not (base.btc and base.eth and future.btc and future.eth):
            return ""
        beta = _to_float(record.get("beta")) or 1.0
        direction = str(record.get("direction") or "").lower()
        zscore = _to_float(record.get("zscore"))
        base_spread = math.log(base.btc) - beta * math.log(base.eth)
        future_spread = math.log(future.btc) - beta * math.log(future.eth)
        spread_change = future_spread - base_spread
        short_spread = "short_btc" in direction or zscore > 0
        return -spread_change if short_spread else spread_change

    def _excursions(self, record: dict[str, Any], base: PricePoint, timestamp: datetime, horizon_minutes: int) -> tuple[float | str, float | str]:
        values: list[float] = []
        end = timestamp + timedelta(minutes=horizon_minutes)
        for point in self.price_points:
            if timestamp < point.timestamp <= end:
                value = self._spread_return(record, base, point)
                if isinstance(value, float):
                    values.append(value)
        if not values:
            return "", ""
        return max(values), min(values)

    def _price_at_or_after(self, timestamp: datetime) -> PricePoint | None:
        for point in self.price_points:
            if point.timestamp >= timestamp:
                return point
        return None

    def _needs_label(self, record: dict[str, Any]) -> bool:
        if str(record.get("label_status") or "") == "pending_future_return_fill":
            return True
        return any(record.get(field) in (None, "") for field in ("future_return_1h", "future_return_4h"))

    def _mark_pending(self, record: dict[str, Any], reason: str) -> dict[str, Any]:
        record["label_status"] = "pending_future_return_fill"
        record.setdefault("label_filled_at", "")
        record["label_error"] = reason
        return record

    def _mark_error(self, record: dict[str, Any], error: str) -> dict[str, Any]:
        record["label_status"] = "error"
        record.setdefault("label_filled_at", "")
        record["label_error"] = error
        return record

    def _count_status(self, summary: dict[str, int], record: dict[str, Any]) -> None:
        status = str(record.get("label_status") or "pending_future_return_fill")
        if status == "filled":
            summary["filled"] += 1
        elif status == "error":
            summary["error"] += 1
        else:
            summary["pending"] += 1


def load_price_points(path: Path) -> list[PricePoint]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    points = []
    for row in rows:
        timestamp = _parse_datetime(str(row.get("timestamp") or row.get("datetime") or ""))
        if timestamp is None:
            continue
        prices = {key: _to_float(value) for key, value in row.items() if key not in {"timestamp", "datetime"}}
        points.append(
            PricePoint(
                timestamp=timestamp,
                btc=prices.get("btc") or prices.get("BTC") or prices.get("BTC-USDT-SWAP"),
                eth=prices.get("eth") or prices.get("ETH") or prices.get("ETH-USDT-SWAP"),
                symbol_prices=prices,
            )
        )
    return points


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill future-return labels for Dual Core sampling datasets.")
    parser.add_argument("--shadow-samples-path", type=Path, default=DEFAULT_LOG_DIR / "shadow_samples.jsonl")
    parser.add_argument("--dataset-path", type=Path, default=DEFAULT_LOG_DIR / "training_dataset.csv")
    parser.add_argument("--price-csv", type=Path, default=None, help="Optional CSV with timestamp, btc, eth columns.")
    parser.add_argument("--future-label-horizons", default="15m,30m,1h,4h")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    horizons = [item.strip() for item in str(args.future_label_horizons).split(",") if item.strip()]
    price_points = load_price_points(args.price_csv) if args.price_csv else []
    labeler = FutureReturnLabeler(args.shadow_samples_path, args.dataset_path, price_points, horizons)
    print(json.dumps(labeler.run(), ensure_ascii=False, indent=2))
    return 0


def _parse_datetime(value: str) -> datetime | None:
    text = value.strip()
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        if text.isdigit():
            number = int(text)
            if number > 10_000_000_000:
                return datetime.fromtimestamp(number / 1000, UTC)
            return datetime.fromtimestamp(number, UTC)
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    except ValueError:
        return None


def _to_float(value: Any) -> float:
    try:
        if value in (None, ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


if __name__ == "__main__":
    sys.exit(main())
