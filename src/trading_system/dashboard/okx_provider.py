from __future__ import annotations

import os
from typing import Any

from trading_system.dashboard.schemas import (
    AccountSnapshot,
    PositionSnapshot,
    PositionsResponse,
)
from trading_system.dashboard.state_reader import RuntimeStateReader
from trading_system.dashboard.time_utils import utc_now


class OKXDashboardProvider:
    def __init__(
        self,
        state_reader: RuntimeStateReader,
        simulated_trading: bool = True,
    ) -> None:
        self.state_reader = state_reader
        self.simulated_trading = simulated_trading
        self._exchange: Any | None = None

    def get_account(self) -> AccountSnapshot:
        if not self._has_credentials():
            return AccountSnapshot(
                status="not_configured",
                updated_at=utc_now(),
                message="未配置OKX_API_KEY / OKX_SECRET_KEY / OKX_PASSPHRASE",
            )
        try:
            response = self.exchange.privateGetAccountBalance({"ccy": "USDT"})
            data = (response.get("data") or [{}])[0]
            details = data.get("details", [])
            usdt = next((item for item in details if item.get("ccy") == "USDT"), {})
            total_equity = self._to_float(data.get("totalEq"))
            available_margin = self._to_float(usdt.get("availBal"))
            unrealized_pnl = self._to_float(data.get("upl"))
            return AccountSnapshot(
                status="ok",
                total_equity=total_equity,
                available_margin=available_margin,
                unrealized_pnl=unrealized_pnl,
                today_pnl=0.0,
                cumulative_pnl=0.0,
                updated_at=utc_now(),
            )
        except Exception as exc:
            self._exchange = None
            return AccountSnapshot(status="error", updated_at=utc_now(), message=str(exc))

    def get_positions(self) -> PositionsResponse:
        if not self._has_credentials():
            return PositionsResponse(
                status="not_configured",
                positions=[],
                updated_at=utc_now(),
                message="未配置OKX_API_KEY / OKX_SECRET_KEY / OKX_PASSPHRASE",
            )
        try:
            response = self.exchange.privateGetAccountPositions({"instType": "SWAP"})
            positions = [
                self._position_from_okx(position)
                for position in response.get("data", [])
                if self._to_float(position.get("pos")) != 0
            ]
            return PositionsResponse(status="ok", positions=positions, updated_at=utc_now())
        except Exception as exc:
            self._exchange = None
            return PositionsResponse(
                status="error",
                positions=[],
                updated_at=utc_now(),
                message=str(exc),
            )

    @property
    def exchange(self) -> Any:
        if self._exchange is None:
            self._exchange = self._make_exchange()
        return self._exchange

    def _make_exchange(self) -> Any:
        import ccxt  # type: ignore

        headers = {"x-simulated-trading": "1"} if self.simulated_trading else {}
        return ccxt.okx(
            {
                "apiKey": os.environ["OKX_API_KEY"].strip(),
                "secret": os.environ["OKX_SECRET_KEY"].strip(),
                "password": os.environ["OKX_PASSPHRASE"].strip(),
                "enableRateLimit": True,
                "options": {"defaultType": "swap"},
                "headers": headers,
            }
        )

    def _position_from_okx(self, position: dict[str, Any]) -> PositionSnapshot:
        state = self.state_reader.read()
        inst_id = str(position.get("instId", ""))
        symbol = self._inst_id_to_symbol(inst_id)
        entry_price = self._to_float(position.get("avgPx") or position.get("openAvgPx"))
        current_price = self._to_float(position.get("markPx") or position.get("last"))
        leverage = self._to_float(position.get("lever"))
        margin = self._to_float(position.get("margin"))
        unrealized = self._to_float(position.get("upl"))
        return_pct = unrealized / margin if margin else 0.0
        stop_loss = 0.0
        take_profit = 0.0
        if state.get("inst_id") == inst_id:
            stop_loss = self._to_float(state.get("stop_price"))
            take_profit = self._to_float(state.get("take_profit_price"))
        return PositionSnapshot(
            symbol=symbol,
            side=str(position.get("posSide") or position.get("side") or ""),
            leverage=leverage,
            entry_price=entry_price,
            current_price=current_price,
            return_pct=return_pct,
            stop_loss=stop_loss,
            take_profit=take_profit,
            unrealized_pnl=unrealized,
            liquidation_price=self._to_float(position.get("liqPx")),
            updated_at=utc_now(),
        )

    def _has_credentials(self) -> bool:
        return all(
            os.getenv(name, "").strip()
            for name in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE"]
        )

    def _inst_id_to_symbol(self, inst_id: str) -> str:
        if inst_id.endswith("-SWAP"):
            base = inst_id.removesuffix("-SWAP").replace("-", "/")
            return f"{base}:USDT"
        return inst_id

    def _to_float(self, value: Any) -> float:
        try:
            if value in (None, ""):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

