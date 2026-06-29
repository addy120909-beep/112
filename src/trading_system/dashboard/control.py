from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from trading_system.dashboard.time_utils import utc_now

ActionName = Literal[
    "start",
    "stop",
    "pause",
    "resume",
    "close_position",
    "emergency_close_all",
]


@dataclass
class TradingControlParams:
    leverage: int = 10
    risk_per_trade: float = 0.01
    take_profit_pct: float = 0.007
    stop_loss_pct: float = 0.0035


@dataclass
class TradingControlState:
    strategy_status: str = "停止"
    params: TradingControlParams = field(default_factory=TradingControlParams)
    last_action: str = ""
    last_result: str = ""
    updated_at: str = field(default_factory=utc_now)


class TradingEngineController:
    def __init__(self, state_path: Path, logs_dir: Path, simulated_trading: bool = True) -> None:
        self.state_path = state_path
        self.logs_dir = logs_dir
        self.simulated_trading = simulated_trading
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self._exchange: Any | None = None

    def get_state(self) -> TradingControlState:
        if not self.state_path.exists():
            return TradingControlState()
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        params = TradingControlParams(**raw.get("params", {}))
        return TradingControlState(
            strategy_status=raw.get("strategy_status", "停止"),
            params=params,
            last_action=raw.get("last_action", ""),
            last_result=raw.get("last_result", ""),
            updated_at=raw.get("updated_at", utc_now()),
        )

    def update_params(self, params: TradingControlParams) -> TradingControlState:
        state = self.get_state()
        state.params = params
        return self._save_and_log(state, "update_params", "参数已更新")

    def execute(self, action: ActionName, params: TradingControlParams | None = None) -> TradingControlState:
        state = self.get_state()
        if params is not None:
            state.params = params

        if action == "start":
            state.strategy_status = "等待信号"
            return self._save_and_log(state, action, "策略已启动，等待信号")
        if action == "stop":
            state.strategy_status = "停止"
            return self._save_and_log(state, action, "策略已停止，不再开新仓")
        if action == "pause":
            state.strategy_status = "暂停"
            return self._save_and_log(state, action, "策略已暂停")
        if action == "resume":
            state.strategy_status = "等待信号"
            return self._save_and_log(state, action, "策略已恢复")
        if action == "close_position":
            result = self.close_positions(["BTC-USDT-SWAP", "ETH-USDT-SWAP"])
            state.strategy_status = "平仓中"
            return self._save_and_log(state, action, result)
        if action == "emergency_close_all":
            result = self.close_positions(["BTC-USDT-SWAP", "ETH-USDT-SWAP"])
            state.strategy_status = "紧急平仓"
            return self._save_and_log(state, action, result)
        raise ValueError(f"未知控制动作: {action}")

    def close_positions(self, inst_ids: list[str]) -> str:
        if not self._has_credentials():
            return "未配置OKX凭证，已记录平仓请求但未发送交易指令"

        closed: list[str] = []
        skipped: list[str] = []
        errors: list[str] = []
        for inst_id in inst_ids:
            try:
                positions = self.exchange.privateGetAccountPositions(
                    {"instType": "SWAP", "instId": inst_id}
                )
                for position in positions.get("data", []):
                    size = abs(float(position.get("pos") or 0))
                    if size <= 0:
                        continue
                    pos_side = position.get("posSide") or "net"
                    side = "sell" if pos_side in ("long", "net") else "buy"
                    payload = {
                        "instId": inst_id,
                        "tdMode": position.get("mgnMode") or "isolated",
                        "side": side,
                        "ordType": "market",
                        "sz": str(size),
                        "reduceOnly": "true",
                        "clOrdId": f"dash{int(time.time())}"[:32],
                    }
                    if pos_side != "net":
                        payload["posSide"] = pos_side
                    result = self.exchange.privatePostTradeOrder(payload)
                    data = result.get("data") or [{}]
                    if str(data[0].get("sCode", "0")) == "0":
                        closed.append(f"{inst_id}:{pos_side}:{size}")
                    else:
                        errors.append(f"{inst_id}:{data[0].get('sMsg', result)}")
                if not any(item.startswith(inst_id) for item in closed + errors):
                    skipped.append(inst_id)
            except Exception as exc:
                self._exchange = None
                errors.append(f"{inst_id}:{exc}")

        parts = []
        if closed:
            parts.append("已发送平仓: " + ", ".join(closed))
        if skipped:
            parts.append("无持仓: " + ", ".join(skipped))
        if errors:
            parts.append("错误: " + " | ".join(errors))
        return "；".join(parts) if parts else "没有需要平仓的仓位"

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

    def _save_and_log(
        self,
        state: TradingControlState,
        action: str,
        result: str,
    ) -> TradingControlState:
        state.last_action = action
        state.last_result = result
        state.updated_at = utc_now()
        self.state_path.write_text(
            json.dumps(asdict(state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self._append_log(action, result, asdict(state))
        return state

    def _append_log(self, action: str, result: str, payload: dict[str, Any]) -> None:
        path = self.logs_dir / "dashboard_control_events.jsonl"
        record = {
            "ts": utc_now(),
            "event": f"dashboard_{action}",
            "message": result,
            "payload": payload,
        }
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    def _has_credentials(self) -> bool:
        return all(
            os.getenv(name, "").strip()
            for name in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE"]
        )

