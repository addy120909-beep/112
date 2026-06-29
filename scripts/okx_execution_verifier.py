from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import load_dotenv


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def symbol_to_inst_id(symbol: str) -> str:
    if symbol.endswith(":USDT"):
        return symbol.removesuffix(":USDT").replace("/", "-") + "-SWAP"
    return symbol.replace("/", "-")


def mask(value: str, keep: int = 4) -> str:
    if len(value) <= keep * 2:
        return "*" * len(value)
    return f"{value[:keep]}...{value[-keep:]}"


@dataclass
class ErrorStats:
    network_errors: int = 0
    exchange_errors: int = 0
    order_errors: int = 0
    reconnects: int = 0
    duplicate_order_blocks: int = 0
    tg_errors: int = 0
    unexpected_errors: int = 0


@dataclass
class VerifierState:
    run_id: str = ""
    symbol: str = "BTC/USDT:USDT"
    inst_id: str = "BTC-USDT-SWAP"
    pos_side: str = "long"
    size: str = "1"
    leverage: int = 10
    status: str = "idle"
    entry_order_id: str = ""
    exit_order_id: str = ""
    entry_client_order_id: str = ""
    exit_client_order_id: str = ""
    entry_price: float = 0.0
    stop_price: float = 0.0
    take_profit_price: float = 0.0
    opened_at: str = ""
    closed_at: str = ""
    close_reason: str = ""
    last_update: str = field(default_factory=utc_now)


class JsonlLogger:
    def __init__(self, log_dir: Path) -> None:
        log_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        self.event_path = log_dir / f"execution_events_{stamp}.jsonl"
        self.error_path = log_dir / f"execution_errors_{stamp}.jsonl"
        self.event_path.touch(exist_ok=True)
        self.error_path.touch(exist_ok=True)

    def event(self, event: str, **payload: Any) -> None:
        self._write(self.event_path, {"ts": utc_now(), "event": event, **payload})

    def error(self, event: str, **payload: Any) -> None:
        self._write(self.error_path, {"ts": utc_now(), "event": event, **payload})

    def _write(self, path: Path, payload: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")


class TelegramNotifier:
    def __init__(self, logger: JsonlLogger, stats: ErrorStats) -> None:
        self.token = os.getenv("TG_BOT_TOKEN", "").strip()
        self.chat_id = os.getenv("TG_CHAT_ID", "").strip()
        self.logger = logger
        self.stats = stats

    @property
    def enabled(self) -> bool:
        return bool(self.token and self.chat_id)

    def send(self, text: str) -> None:
        if not self.enabled:
            self.logger.event("tg_disabled", message=text)
            return
        try:
            import requests  # type: ignore

            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            response = requests.post(
                url,
                json={"chat_id": self.chat_id, "text": text},
                timeout=10,
            )
            response.raise_for_status()
        except Exception as exc:
            self.stats.tg_errors += 1
            self.logger.error("tg_send_failed", error=str(exc))


class StateStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> VerifierState:
        if not self.path.exists():
            return VerifierState()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return VerifierState(**data)

    def save(self, state: VerifierState) -> None:
        state.last_update = utc_now()
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(asdict(state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp_path.replace(self.path)


class OKXExecutionVerifier:
    def __init__(
        self,
        exchange: Any,
        state_store: StateStore,
        logger: JsonlLogger,
        notifier: TelegramNotifier,
        stats: ErrorStats,
        args: argparse.Namespace,
    ) -> None:
        self.exchange = exchange
        self.state_store = state_store
        self.logger = logger
        self.notifier = notifier
        self.stats = stats
        self.args = args
        self.state = state_store.load()
        self.state.symbol = args.symbol
        self.state.inst_id = symbol_to_inst_id(args.symbol)
        self.state.pos_side = args.pos_side
        self.state.size = str(args.size)
        self.state.leverage = args.leverage
        if not self.state.run_id:
            self.state.run_id = uuid.uuid4().hex[:10]
        self.state_store.save(self.state)

    def run(self) -> None:
        started = time.monotonic()
        deadline = started + self.args.duration_seconds
        self.logger.event(
            "verifier_started",
            api_key=mask(os.getenv("OKX_API_KEY", "")),
            symbol=self.state.symbol,
            simulated=os.getenv("OKX_SIMULATED_TRADING", "1") != "0",
            duration_seconds=self.args.duration_seconds,
        )
        self.notifier.send(f"OKX模拟盘执行验证启动：{self.state.symbol}")

        self.restore_position_state()
        self.set_leverage()
        if not self.has_open_position():
            self.open_position()

        while time.monotonic() < deadline:
            try:
                self.restore_position_state()
                if self.has_open_position():
                    ticker = self.fetch_ticker()
                    self.evaluate_exit(ticker)
                else:
                    self.logger.event("no_position_idle")
                    if self.args.single_cycle:
                        break
                if self.args.single_cycle and self.state.status in ("closed", "idle"):
                    break
                time.sleep(self.args.poll_seconds)
            except KeyboardInterrupt:
                self.logger.event("interrupted")
                raise
            except Exception as exc:
                self.stats.unexpected_errors += 1
                self.logger.error("loop_error", error=str(exc))
                self.reconnect()

        if self.has_open_position() and self.args.close_on_finish:
            self.close_position("finish_time_exit")
        self.write_summary()
        self.notifier.send("OKX模拟盘执行验证结束")

    def set_leverage(self) -> None:
        payload = {
            "instId": self.state.inst_id,
            "lever": str(self.state.leverage),
            "mgnMode": "isolated",
            "posSide": self.state.pos_side,
        }
        result = self.call_with_retry(
            lambda: self.exchange.privatePostAccountSetLeverage(payload),
            operation="set_leverage",
        )
        self.logger.event("leverage_set", payload=payload, result=result)

    def open_position(self) -> None:
        if self.has_open_position():
            self.stats.duplicate_order_blocks += 1
            self.logger.event("duplicate_open_blocked", state=asdict(self.state))
            return
        self.restore_position_state()
        if self.has_open_position():
            self.stats.duplicate_order_blocks += 1
            self.logger.event("duplicate_open_blocked_after_reconcile", state=asdict(self.state))
            return

        client_order_id = self.new_client_order_id("op")
        payload = {
            "instId": self.state.inst_id,
            "tdMode": "isolated",
            "side": "buy",
            "posSide": self.state.pos_side,
            "ordType": "market",
            "sz": self.state.size,
            "clOrdId": client_order_id,
        }
        result = self.call_with_retry(
            lambda: self.exchange.privatePostTradeOrder(payload),
            operation="open_position",
        )
        data = result.get("data") or [{}]
        if str(data[0].get("sCode", "0")) != "0":
            self.stats.order_errors += 1
            raise RuntimeError(f"open failed: {result}")

        self.state.status = "opening"
        self.state.entry_client_order_id = client_order_id
        self.state.entry_order_id = data[0].get("ordId", "")
        self.state.opened_at = utc_now()
        self.state_store.save(self.state)
        self.logger.event("open_order_sent", payload=payload, result=result)
        self.notifier.send(f"模拟盘开仓订单已发送：{self.state.inst_id} sz={self.state.size}")
        time.sleep(self.args.after_order_sleep_seconds)
        self.restore_position_state()

    def close_position(self, reason: str) -> None:
        if not self.has_open_position():
            self.logger.event("close_skipped_no_position", reason=reason)
            return
        client_order_id = self.new_client_order_id("cl")
        payload = {
            "instId": self.state.inst_id,
            "tdMode": "isolated",
            "side": "sell",
            "posSide": self.state.pos_side,
            "ordType": "market",
            "sz": self.state.size,
            "reduceOnly": "true",
            "clOrdId": client_order_id,
        }
        result = self.call_with_retry(
            lambda: self.exchange.privatePostTradeOrder(payload),
            operation="close_position",
        )
        data = result.get("data") or [{}]
        if str(data[0].get("sCode", "0")) != "0":
            self.stats.order_errors += 1
            raise RuntimeError(f"close failed: {result}")
        self.state.status = "closing"
        self.state.exit_client_order_id = client_order_id
        self.state.exit_order_id = data[0].get("ordId", "")
        self.state.close_reason = reason
        self.state.closed_at = utc_now()
        self.state_store.save(self.state)
        self.logger.event("close_order_sent", reason=reason, payload=payload, result=result)
        self.notifier.send(f"模拟盘平仓订单已发送：{self.state.inst_id} reason={reason}")
        time.sleep(self.args.after_order_sleep_seconds)
        self.restore_position_state()

    def evaluate_exit(self, ticker: dict[str, Any]) -> None:
        last_price = float((ticker.get("data") or [{}])[0].get("last", 0))
        self.logger.event(
            "risk_check",
            last_price=last_price,
            stop_price=self.state.stop_price,
            take_profit_price=self.state.take_profit_price,
        )
        if self.args.trigger_test == "stop_loss":
            self.close_position("stop_loss_test")
            return
        if self.args.trigger_test == "take_profit":
            self.close_position("take_profit_test")
            return
        if self.state.stop_price and last_price <= self.state.stop_price:
            self.close_position("stop_loss")
            return
        if self.state.take_profit_price and last_price >= self.state.take_profit_price:
            self.close_position("take_profit")
            return
        if self.args.max_hold_seconds > 0 and self.state.opened_at:
            opened = datetime.fromisoformat(self.state.opened_at)
            if (datetime.now(UTC) - opened).total_seconds() >= self.args.max_hold_seconds:
                self.close_position("max_hold_time_exit")

    def restore_position_state(self) -> None:
        positions = self.call_with_retry(
            lambda: self.exchange.privateGetAccountPositions(
                {"instType": "SWAP", "instId": self.state.inst_id}
            ),
            operation="fetch_positions",
        )
        active = None
        for position in positions.get("data", []):
            if (
                position.get("instId") == self.state.inst_id
                and position.get("posSide", self.state.pos_side) == self.state.pos_side
                and float(position.get("pos") or 0) > 0
            ):
                active = position
                break

        if active:
            entry_price = float(active.get("avgPx") or active.get("openAvgPx") or 0)
            self.state.status = "open"
            self.state.entry_price = entry_price
            self.state.stop_price = entry_price * (1 - self.args.stop_loss_bps / 10_000)
            self.state.take_profit_price = entry_price * (1 + self.args.take_profit_bps / 10_000)
            if not self.state.opened_at:
                self.state.opened_at = utc_now()
            self.logger.event("position_restored", position=active, state=asdict(self.state))
        else:
            if self.state.status in ("open", "opening", "closing"):
                self.logger.event("position_absent_after_reconcile", previous_state=asdict(self.state))
            self.state.status = "closed" if self.state.entry_order_id else "idle"
            self.state.entry_price = 0.0
            self.state.stop_price = 0.0
            self.state.take_profit_price = 0.0
        self.state_store.save(self.state)

    def has_open_position(self) -> bool:
        return self.state.status == "open" and self.state.entry_price > 0

    def fetch_ticker(self) -> dict[str, Any]:
        return self.call_with_retry(
            lambda: self.exchange.publicGetMarketTicker({"instId": self.state.inst_id}),
            operation="fetch_ticker",
        )

    def call_with_retry(self, func: Callable[[], Any], operation: str) -> Any:
        last_error: Exception | None = None
        for attempt in range(self.args.max_retries + 1):
            try:
                return func()
            except Exception as exc:
                last_error = exc
                message = str(exc)
                if "Network" in message or "SSLError" in message or "timeout" in message.lower():
                    self.stats.network_errors += 1
                else:
                    self.stats.exchange_errors += 1
                self.logger.error(
                    "api_call_failed",
                    operation=operation,
                    attempt=attempt,
                    error=message,
                )
                if attempt >= self.args.max_retries:
                    break
                self.reconnect()
                time.sleep(self.args.retry_sleep_seconds * (attempt + 1))
        raise RuntimeError(f"{operation} failed after retries: {last_error}")

    def reconnect(self) -> None:
        self.stats.reconnects += 1
        self.logger.event("reconnect_requested")
        self.exchange = make_exchange()

    def new_client_order_id(self, prefix: str) -> str:
        return f"{prefix}{int(time.time())}{self.state.run_id}"[:32]

    def write_summary(self) -> None:
        summary_path = self.logger.event_path.parent / "execution_summary.json"
        payload = {
            "ts": utc_now(),
            "state": asdict(self.state),
            "errors": asdict(self.stats),
            "event_log": str(self.logger.event_path),
            "error_log": str(self.logger.error_path),
        }
        summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.logger.event("summary_written", summary=payload)
        print(json.dumps(payload, ensure_ascii=False, indent=2))


def make_exchange() -> Any:
    try:
        import ccxt  # type: ignore
    except ImportError as exc:
        raise SystemExit("缺少ccxt依赖，请先安装ccxt。") from exc

    api_key = os.getenv("OKX_API_KEY", "").strip()
    secret_key = os.getenv("OKX_SECRET_KEY", "").strip()
    passphrase = os.getenv("OKX_PASSPHRASE", "").strip()
    if not api_key or not secret_key or not passphrase:
        raise SystemExit("缺少OKX_API_KEY / OKX_SECRET_KEY / OKX_PASSPHRASE。")

    simulated = os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0"
    if not simulated:
        raise SystemExit("执行验证脚本只允许OKX_SIMULATED_TRADING=1。")
    return ccxt.okx(
        {
            "apiKey": api_key,
            "secret": secret_key,
            "password": passphrase,
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
            "headers": {"x-simulated-trading": "1"},
        }
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OKX模拟盘执行验证守护进程")
    parser.add_argument("--symbol", default="BTC/USDT:USDT")
    parser.add_argument("--pos-side", default="long")
    parser.add_argument("--size", default="1")
    parser.add_argument("--leverage", type=int, default=10)
    parser.add_argument("--duration-seconds", type=int, default=72 * 3600)
    parser.add_argument("--poll-seconds", type=float, default=10.0)
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--retry-sleep-seconds", type=float, default=2.0)
    parser.add_argument("--after-order-sleep-seconds", type=float, default=2.0)
    parser.add_argument("--stop-loss-bps", type=float, default=35.0)
    parser.add_argument("--take-profit-bps", type=float, default=70.0)
    parser.add_argument("--max-hold-seconds", type=float, default=0.0)
    parser.add_argument("--trigger-test", choices=["none", "stop_loss", "take_profit"], default="none")
    parser.add_argument("--single-cycle", action="store_true")
    parser.add_argument("--close-on-finish", action="store_true")
    return parser.parse_args()


def main() -> None:
    load_dotenv(ROOT / ".env")
    args = parse_args()
    logger = JsonlLogger(ROOT / "logs" / "okx_execution_verifier")
    stats = ErrorStats()
    notifier = TelegramNotifier(logger, stats)
    store = StateStore(ROOT / "runtime" / "okx_execution_verifier" / "state.json")
    verifier = OKXExecutionVerifier(
        exchange=make_exchange(),
        state_store=store,
        logger=logger,
        notifier=notifier,
        stats=stats,
        args=args,
    )
    verifier.run()


if __name__ == "__main__":
    main()
