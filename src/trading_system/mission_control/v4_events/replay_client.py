from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ReplayFetchResult:
    events: list[dict[str, Any]]
    endpoint: str


class ReplayClient:
    def __init__(self, endpoint: str | None = None, timeout_seconds: float | None = None) -> None:
        self.endpoint = endpoint or _resolve_replay_endpoint()
        self.timeout_seconds = timeout_seconds if timeout_seconds is not None else _float_env(
            "MISSION_CONTROL_V4_REPLAY_TIMEOUT_SECONDS",
            0.7,
        )

    def fetch(self) -> ReplayFetchResult:
        request = Request(self.endpoint, method="GET", headers={"accept": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310 - read-only local replay endpoint.
                body = response.read(2_000_000).decode("utf-8", errors="replace")
        except HTTPError as exc:
            raise RuntimeError(f"V4 replay HTTP error {exc.code}") from exc
        except URLError as exc:
            raise RuntimeError(f"V4 replay unavailable: {exc.reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError("V4 replay request timed out") from exc

        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise RuntimeError("V4 replay returned invalid JSON") from exc
        events = _events_from_payload(data)
        return ReplayFetchResult(events=events, endpoint=self.endpoint)


def _events_from_payload(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        events = data.get("events")
        if isinstance(events, list):
            return [item for item in events if isinstance(item, dict)]
    return []


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _resolve_replay_endpoint() -> str:
    explicit = os.getenv("MISSION_CONTROL_V4_REPLAY_URL")
    if explicit:
        return explicit
    gateway_url = os.getenv("V4_GATEWAY_URL")
    if gateway_url:
        return _gateway_replay_url(gateway_url)
    return "http://127.0.0.1:8787/replay"


def _gateway_replay_url(gateway_url: str) -> str:
    parts = urlsplit(gateway_url.strip())
    path = parts.path.rstrip("/")
    if path.endswith("/events"):
        path = path[: -len("/events")]
    if path.endswith("/replay"):
        replay_path = path
    else:
        replay_path = f"{path}/replay" if path else "/replay"
    return urlunsplit((parts.scheme or "http", parts.netloc, replay_path, "", ""))
