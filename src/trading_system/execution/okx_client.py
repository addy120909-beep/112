from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class Transport(Protocol):
    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: str | None,
        timeout: float,
    ) -> dict[str, Any]:
        ...


class UrllibTransport:
    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: str | None,
        timeout: float,
    ) -> dict[str, Any]:
        data = body.encode("utf-8") if body is not None else None
        request = Request(url=url, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = response.read().decode("utf-8")
        except HTTPError as exc:
            error_payload = exc.read().decode("utf-8", errors="replace")
            raise OKXAPIError(f"HTTP {exc.code}: {error_payload}") from exc
        except URLError as exc:
            raise OKXAPIError(f"Network error: {exc}") from exc
        return json.loads(payload)


class RequestsTransport:
    def __init__(self) -> None:
        try:
            import requests  # type: ignore
        except ImportError as exc:
            raise OKXAPIError("requests is not installed.") from exc
        self._requests = requests

    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: str | None,
        timeout: float,
    ) -> dict[str, Any]:
        try:
            response = self._requests.request(
                method=method,
                url=url,
                headers=headers,
                data=body,
                timeout=timeout,
            )
        except self._requests.RequestException as exc:
            raise OKXAPIError(f"Network error: {exc}") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise OKXAPIError(f"HTTP {response.status_code}: {response.text}") from exc
        if response.status_code >= 400:
            raise OKXAPIError(f"HTTP {response.status_code}: {payload}")
        return payload


class OKXAPIError(RuntimeError):
    pass


@dataclass(frozen=True)
class OKXAuth:
    api_key: str
    secret_key: str
    passphrase: str

    @classmethod
    def from_env(cls) -> "OKXAuth":
        api_key = os.getenv("OKX_API_KEY", "").strip()
        secret_key = os.getenv("OKX_SECRET_KEY", "").strip()
        passphrase = os.getenv("OKX_PASSPHRASE", "").strip()
        if not api_key or not secret_key or not passphrase:
            raise OKXAPIError(
                "Missing OKX credentials. Set OKX_API_KEY, OKX_SECRET_KEY, "
                "and OKX_PASSPHRASE in environment variables."
            )
        return cls(api_key=api_key, secret_key=secret_key, passphrase=passphrase)


@dataclass(frozen=True)
class OKXClientConfig:
    base_url: str = "https://www.okx.com"
    simulated_trading: bool = True
    timeout: float = 10.0
    max_retries: int = 2
    retry_delay_seconds: float = 0.4

    @classmethod
    def from_env(cls) -> "OKXClientConfig":
        simulated = os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0"
        return cls(
            base_url=os.getenv("OKX_BASE_URL", "https://www.okx.com").rstrip("/"),
            simulated_trading=simulated,
        )


class OKXClient:
    def __init__(
        self,
        auth: OKXAuth | None = None,
        config: OKXClientConfig | None = None,
        transport: Transport | None = None,
    ) -> None:
        self.auth = auth
        self.config = config or OKXClientConfig()
        self.transport = transport or self._default_transport()

    def get_balance(self, currency: str = "USDT") -> dict[str, Any]:
        return self.get_private("/api/v5/account/balance", {"ccy": currency})

    def get_account_config(self) -> dict[str, Any]:
        return self.get_private("/api/v5/account/config")

    def get_positions(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
    ) -> dict[str, Any]:
        params = {"instType": inst_type}
        if inst_id:
            params["instId"] = inst_id
        return self.get_private("/api/v5/account/positions", params)

    def get_ticker(self, inst_id: str = "BTC-USDT-SWAP") -> dict[str, Any]:
        return self.get_public("/api/v5/market/ticker", {"instId": inst_id})

    def get_order_book(self, inst_id: str = "BTC-USDT-SWAP", depth: int = 50) -> dict[str, Any]:
        return self.get_public("/api/v5/market/books", {"instId": inst_id, "sz": str(depth)})

    def get_candles(
        self,
        inst_id: str = "BTC-USDT-SWAP",
        bar: str = "5m",
        limit: int = 100,
    ) -> dict[str, Any]:
        return self.get_public(
            "/api/v5/market/candles",
            {"instId": inst_id, "bar": bar, "limit": str(limit)},
        )

    def get_history_candles(
        self,
        inst_id: str = "BTC-USDT-SWAP",
        bar: str = "1m",
        limit: int = 100,
        after: str | None = None,
        before: str | None = None,
    ) -> dict[str, Any]:
        params = {"instId": inst_id, "bar": bar, "limit": str(limit)}
        if after:
            params["after"] = after
        if before:
            params["before"] = before
        return self.get_public("/api/v5/market/history-candles", params)

    def get_history_mark_price_candles(
        self,
        inst_id: str = "BTC-USDT-SWAP",
        bar: str = "1m",
        limit: int = 100,
        after: str | None = None,
    ) -> dict[str, Any]:
        params = {"instId": inst_id, "bar": bar, "limit": str(limit)}
        if after:
            params["after"] = after
        return self.get_public("/api/v5/market/history-mark-price-candles", params)

    def get_history_index_candles(
        self,
        inst_id: str = "BTC-USDT",
        bar: str = "1m",
        limit: int = 100,
        after: str | None = None,
    ) -> dict[str, Any]:
        params = {"instId": inst_id, "bar": bar, "limit": str(limit)}
        if after:
            params["after"] = after
        return self.get_public("/api/v5/market/history-index-candles", params)

    def get_instrument(self, inst_id: str = "BTC-USDT-SWAP") -> dict[str, Any]:
        return self.get_public(
            "/api/v5/public/instruments",
            {"instType": "SWAP", "instId": inst_id},
        )

    def get_funding_rate(self, inst_id: str = "BTC-USDT-SWAP") -> dict[str, Any]:
        return self.get_public("/api/v5/public/funding-rate", {"instId": inst_id})

    def get_mark_price(self, inst_id: str = "BTC-USDT-SWAP") -> dict[str, Any]:
        return self.get_public(
            "/api/v5/public/mark-price",
            {"instType": "SWAP", "instId": inst_id},
        )

    def get_index_ticker(self, inst_id: str = "BTC-USDT-SWAP") -> dict[str, Any]:
        return self.get_public("/api/v5/market/index-tickers", {"instId": inst_id})

    def get_open_interest(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
    ) -> dict[str, Any]:
        params = {"instType": inst_type}
        if inst_id:
            params["instId"] = inst_id
        return self.get_public("/api/v5/public/open-interest", params)

    def set_leverage(
        self,
        inst_id: str,
        leverage: str,
        margin_mode: str = "isolated",
        pos_side: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "instId": inst_id,
            "lever": str(leverage),
            "mgnMode": margin_mode,
        }
        if pos_side:
            payload["posSide"] = pos_side
        return self.post_private("/api/v5/account/set-leverage", payload)

    def place_order(
        self,
        inst_id: str,
        side: str,
        size: str,
        order_type: str = "market",
        margin_mode: str = "isolated",
        client_order_id: str | None = None,
        pos_side: str | None = None,
        reduce_only: bool = False,
        price: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "instId": inst_id,
            "tdMode": margin_mode,
            "side": side,
            "ordType": order_type,
            "sz": size,
        }
        if client_order_id:
            payload["clOrdId"] = client_order_id
        if pos_side:
            payload["posSide"] = pos_side
        if reduce_only:
            payload["reduceOnly"] = "true"
        if price is not None:
            payload["px"] = price
        return self.post_private("/api/v5/trade/order", payload)

    def close_position(
        self,
        inst_id: str,
        margin_mode: str = "isolated",
        pos_side: str | None = None,
        client_order_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "instId": inst_id,
            "mgnMode": margin_mode,
        }
        if pos_side:
            payload["posSide"] = pos_side
        if client_order_id:
            payload["clOrdId"] = client_order_id
        return self.post_private("/api/v5/trade/close-position", payload)

    def get_order(
        self,
        inst_id: str,
        order_id: str | None = None,
        client_order_id: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instId": inst_id}
        if order_id:
            params["ordId"] = order_id
        if client_order_id:
            params["clOrdId"] = client_order_id
        return self.get_private("/api/v5/trade/order", params)

    def get_fills(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        order_id: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if order_id:
            params["ordId"] = order_id
        return self.get_private("/api/v5/trade/fills", params)

    def get_fills_history(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        order_id: str | None = None,
        begin: str | None = None,
        end: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if order_id:
            params["ordId"] = order_id
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/trade/fills-history", params)

    def get_orders_history(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        state: str | None = None,
        begin: str | None = None,
        end: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if state:
            params["state"] = state
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/trade/orders-history", params)

    def get_orders_history_archive(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        state: str | None = None,
        begin: str | None = None,
        end: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if state:
            params["state"] = state
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/trade/orders-history-archive", params)

    def get_account_bills(
        self,
        inst_type: str = "SWAP",
        currency: str = "USDT",
        begin: str | None = None,
        end: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "ccy": currency, "limit": str(limit)}
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/account/bills", params)

    def get_account_bills_archive(
        self,
        inst_type: str = "SWAP",
        currency: str = "USDT",
        begin: str | None = None,
        end: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "ccy": currency, "limit": str(limit)}
        if begin:
            params["begin"] = begin
        if end:
            params["end"] = end
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/account/bills-archive", params)

    def get_positions_history(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        mgn_mode: str | None = None,
        type_: str | None = None,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if mgn_mode:
            params["mgnMode"] = mgn_mode
        if type_:
            params["type"] = type_
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_private("/api/v5/account/positions-history", params)

    def get_funding_rate_history(
        self,
        inst_id: str,
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instId": inst_id, "limit": str(limit)}
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_public("/api/v5/public/funding-rate-history", params)

    def get_liquidation_orders(
        self,
        inst_type: str = "SWAP",
        inst_id: str | None = None,
        state: str = "filled",
        before: str | None = None,
        after: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        params: dict[str, str] = {"instType": inst_type, "state": state, "limit": str(limit)}
        if inst_id:
            params["instId"] = inst_id
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        return self.get_public("/api/v5/public/liquidation-orders", params)

    def cancel_order(
        self,
        inst_id: str,
        order_id: str | None = None,
        client_order_id: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, str] = {"instId": inst_id}
        if order_id:
            payload["ordId"] = order_id
        if client_order_id:
            payload["clOrdId"] = client_order_id
        return self.post_private("/api/v5/trade/cancel-order", payload)

    def get_public(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        return self._request("GET", path, params=params, auth_required=False)

    def get_private(self, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
        return self._request("GET", path, params=params, auth_required=True)

    def post_private(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", path, payload=payload, auth_required=True)

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        auth_required: bool = False,
    ) -> dict[str, Any]:
        query = f"?{urlencode(params)}" if params else ""
        request_path = f"{path}{query}"
        body = json.dumps(payload, separators=(",", ":")) if payload is not None else None
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "okx-trend-trading-system/0.1",
        }
        if self.config.simulated_trading:
            headers["x-simulated-trading"] = "1"
        if auth_required:
            headers.update(self._auth_headers(method, request_path, body))

        url = f"{self.config.base_url}{request_path}"
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                response = self.transport.request(
                    method=method,
                    url=url,
                    headers=headers,
                    body=body,
                    timeout=self.config.timeout,
                )
                self._raise_for_okx_error(response)
                return response
            except OKXAPIError as exc:
                last_error = exc
                if attempt >= self.config.max_retries:
                    break
                time.sleep(self.config.retry_delay_seconds * (attempt + 1))
        raise OKXAPIError(str(last_error))

    def _default_transport(self) -> Transport:
        try:
            return RequestsTransport()
        except OKXAPIError:
            return UrllibTransport()

    def _auth_headers(
        self,
        method: str,
        request_path: str,
        body: str | None,
    ) -> dict[str, str]:
        if self.auth is None:
            self.auth = OKXAuth.from_env()
        timestamp = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        prehash = f"{timestamp}{method.upper()}{request_path}{body or ''}"
        digest = hmac.new(
            self.auth.secret_key.encode("utf-8"),
            prehash.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        signature = base64.b64encode(digest).decode("utf-8")
        return {
            "OK-ACCESS-KEY": self.auth.api_key,
            "OK-ACCESS-SIGN": signature,
            "OK-ACCESS-TIMESTAMP": timestamp,
            "OK-ACCESS-PASSPHRASE": self.auth.passphrase,
        }

    def _raise_for_okx_error(self, response: dict[str, Any]) -> None:
        code = str(response.get("code", "0"))
        if code != "0":
            raise OKXAPIError(f"OKX error code={code}: {response}")
        for item in response.get("data") or []:
            if not isinstance(item, dict):
                continue
            item_code = str(item.get("sCode", "0"))
            if item_code != "0":
                raise OKXAPIError(f"OKX item error code={item_code}: {response}")


def load_dotenv(path: str | os.PathLike[str] = ".env") -> None:
    env_path = os.fspath(path)
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            clean_key = key.strip().lstrip("\ufeff")
            os.environ.setdefault(clean_key, value.strip().strip('"').strip("'"))
