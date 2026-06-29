from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime
from typing import Any

import websockets

from trading_system.shared.market_data import CandleViewData


DEFAULT_SYMBOLS = {
    "BTC": "BTC-USDT-SWAP",
    "ETH": "ETH-USDT-SWAP",
}


class OKXWebSocketKlineService:
    """Maintains a local BTC/ETH candle cache from OKX WebSocket pushes."""

    def __init__(
        self,
        symbols: dict[str, str] | None = None,
        bar: str = "1m",
        limit: int = 180,
        on_event: Callable[[str, str], None] | None = None,
    ) -> None:
        self.symbols = symbols or DEFAULT_SYMBOLS
        self.bar = bar
        self.limit = limit
        self.on_event = on_event
        self.url = os.getenv(
            "OKX_WS_BUSINESS_URL",
            "wss://ws.okx.com:8443/ws/v5/business",
        )
        self._candles: dict[str, deque[CandleViewData]] = {
            symbol: deque(maxlen=limit) for symbol in self.symbols
        }
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._status = "initialized"
        self._last_message_at = 0.0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._thread_main,
            name="okx-ws-kline",
            daemon=True,
        )
        self._thread.start()

    def stop(self, timeout: float = 6.0) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def restart(self) -> None:
        self.stop()
        self.start()

    def snapshot(self) -> dict[str, list[CandleViewData]]:
        with self._lock:
            return {symbol: list(candles) for symbol, candles in self._candles.items()}

    @property
    def is_alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    @property
    def status(self) -> str:
        return self._status

    @property
    def last_message_at(self) -> float:
        return self._last_message_at

    def is_stale(self, max_age_seconds: float = 90.0) -> bool:
        if self._last_message_at <= 0:
            return True
        return time.time() - self._last_message_at > max_age_seconds

    def _thread_main(self) -> None:
        try:
            asyncio.run(self._run_forever())
        except Exception as exc:  # pragma: no cover - defensive background guard
            self._set_status("stopped", f"market websocket stopped: {exc}")

    async def _run_forever(self) -> None:
        reconnect_delay = 1.0
        while not self._stop_event.is_set():
            try:
                await self._connect_once()
                reconnect_delay = 1.0
            except Exception as exc:
                if self._stop_event.is_set():
                    break
                self._set_status("reconnecting", f"market websocket reconnecting: {exc}")
                await asyncio.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 1.6, 20.0)
        self._set_status("stopped", "market websocket stopped")

    async def _connect_once(self) -> None:
        async with websockets.connect(
            self.url,
            ping_interval=None,
            close_timeout=5,
            max_queue=256,
        ) as websocket:
            await websocket.send(json.dumps(self._subscribe_message()))
            self._set_status("connected", "OKX websocket kline connected")
            while not self._stop_event.is_set():
                try:
                    raw_message = await asyncio.wait_for(websocket.recv(), timeout=5)
                except TimeoutError:
                    await websocket.send("ping")
                    continue
                if raw_message == "pong":
                    continue
                self._last_message_at = time.time()
                self._handle_message(str(raw_message))

    def _subscribe_message(self) -> dict[str, Any]:
        channel = f"candle{self.bar}"
        return {
            "op": "subscribe",
            "args": [
                {"channel": channel, "instId": inst_id}
                for inst_id in self.symbols.values()
            ],
        }

    def _handle_message(self, raw_message: str) -> None:
        try:
            payload = json.loads(raw_message)
        except json.JSONDecodeError:
            self._set_status("warning", f"market websocket invalid json: {raw_message[:80]}")
            return

        event = payload.get("event")
        if event == "subscribe":
            return
        if event == "error":
            self._set_status("error", f"market websocket error: {payload}")
            return

        arg = payload.get("arg") or {}
        inst_id = arg.get("instId")
        symbol = self._symbol_from_inst_id(str(inst_id or ""))
        if not symbol:
            return
        for candle in payload.get("data") or []:
            parsed = self._parse_candle(candle)
            if parsed:
                self._upsert_candle(symbol, parsed)

    def _parse_candle(self, row: list[Any]) -> CandleViewData | None:
        if len(row) < 6:
            return None
        try:
            timestamp = datetime.fromtimestamp(float(row[0]) / 1000).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            return CandleViewData(
                timestamp=timestamp,
                open=float(row[1]),
                high=float(row[2]),
                low=float(row[3]),
                close=float(row[4]),
                volume=float(row[5]),
            )
        except (TypeError, ValueError, OSError):
            return None

    def _upsert_candle(self, symbol: str, candle: CandleViewData) -> None:
        with self._lock:
            candles = self._candles.setdefault(symbol, deque(maxlen=self.limit))
            if candles and candles[-1].timestamp == candle.timestamp:
                candles[-1] = candle
                return
            for index, existing in enumerate(candles):
                if existing.timestamp == candle.timestamp:
                    candles[index] = candle
                    return
            candles.append(candle)

    def _symbol_from_inst_id(self, inst_id: str) -> str | None:
        for symbol, mapped_inst_id in self.symbols.items():
            if mapped_inst_id == inst_id:
                return symbol
        return None

    def _set_status(self, status: str, message: str) -> None:
        self._status = status
        if self.on_event:
            self.on_event("market", message)

