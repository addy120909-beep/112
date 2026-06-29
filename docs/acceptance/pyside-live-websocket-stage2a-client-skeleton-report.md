# PySide Live WebSocket Stage 2A Client Skeleton Report

Date: 2026-06-29

Acceptance decision: ACCEPTED_STAGE_2A_CLIENT_SKELETON

## 1. Summary

Stage 2A implemented a read-only live WebSocket client skeleton for PySide Mission Control.

The client can be explicitly enabled to connect to the V4 Gateway `/ws`, send a read-only `SUBSCRIBE`, receive live event envelopes, normalize inbound events with the existing V4 normalizer, and expose diagnostics.

This stage did not connect live events to UI, `MissionControlViewModel`, or `EventCache`.

## 2. Files Changed

- `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
- `src/trading_system/mission_control/v4_events/live_ws_types.py`
- `src/trading_system/mission_control/v4_events/live_ws_policy.py`
- `src/trading_system/mission_control/v4_events/live_ws_client.py`
- `tests/test_pyside_v4_live_ws_client.py`
- `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`
- `README.md`
- `CHANGELOG.md`
- `HANDOFF.md`
- `project_memory/CURRENT_STATUS.md`
- `project_memory/NEXT_TASK.md`
- `project_memory/CHANGELOG.md`
- `project_memory/HANDOFF.md`
- `project_memory/SESSION_SUMMARIES/2026-06-29-session.md`

## 3. ADR Acceptance

ADR-0017 is accepted only for:

- Stage 2A only.
- Live WebSocket Client Skeleton only.
- No UI integration.
- No `MissionControlViewModel` overlay.
- No `EventCache` integration.
- No execution path.
- No mutation path.

Stage 2B / Stage 2C / Stage 2D / Stage 2E are not implemented and are not accepted as completed.

## 4. Architecture

```text
V4 Gateway /ws
-> ReadOnlyV4LiveWebSocketClient
-> outbound allowlist
-> inbound JSON parse
-> V4 normalizer
-> diagnostics only
```

Current Stage 2A boundaries:

- No `EventCache` integration yet.
- No `MissionControlViewModel` integration yet.
- No UI panel update yet.
- No live WebSocket auto-start.
- No write-back to backend.

## 5. Config

Environment variables and safe defaults:

- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`
- `MISSION_CONTROL_V4_WS_URL=ws://127.0.0.1:8787/ws`
- `MISSION_CONTROL_V4_LIVE_CHANNELS=agents,council,risk,decision,counterfactual,learning,memory`
- `MISSION_CONTROL_V4_LIVE_MAX_EVENTS=1000`
- `MISSION_CONTROL_V4_LIVE_FLUSH_MS=500`

Additional safe defaults:

- `connect_timeout_ms=5000`
- `ping_interval_ms=15000`
- `pong_timeout_ms=10000`

## 6. Safety Boundary

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST /events: NO
- PySide sends mutation requests: NO
- PySide can approve execution: NO
- Outbound SUBSCRIBE only: YES
- Forbidden outbound messages rejected: YES
- `EXECUTION_CANDIDATE` inbound audit-only: YES
- `EXECUTION_INTENT` inbound audit-only: YES
- Stage 1.5 replay fallback unchanged: YES
- UI integration added: NO

## 7. Tests

| command | result | notes |
| --- | --- | --- |
| `python -m py_compile src\trading_system\mission_control\v4_events\live_ws_types.py src\trading_system\mission_control\v4_events\live_ws_policy.py src\trading_system\mission_control\v4_events\live_ws_client.py tests\test_pyside_v4_live_ws_client.py` | PASS | New Stage 2A modules compile. |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK; Stage 1.5 unchanged. |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK; UI behavior unchanged. |
| `python -m unittest discover -s tests` | PASS | 94 tests OK. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Known note: global `git` is not on PATH. |

No Stage 2A smoke script was added or run. This stage does not start gateway/backend/frontend processes, so no new PID cleanup path was needed.

## 8. Known Limitations

- No `EventCache` integration yet.
- No `MissionControlViewModel` overlay yet.
- No UI live update yet.
- Reconnect/backoff is not fully implemented.
- Heartbeat timers are not fully implemented.
- Stage 2B is required before using live events in overlay cache.
- Stage 2C is required before UI panels display `V4_LIVE_WS_EVENT`.

## 9. Acceptance Decision

ACCEPTED_STAGE_2A_CLIENT_SKELETON

Acceptance evidence:

- Client default is disabled.
- QWebSocket skeleton exists.
- Outbound allowlist is active.
- Forbidden outbound messages are rejected.
- Inbound events safely normalize.
- Malformed inbound JSON does not crash.
- No mutation / execution path exists.
- Stage 1.5 replay tests still pass.
- Full unittest discovery passes.
