# PySide Live WebSocket Stage 2D Reconnect Degraded Hardening Report

Date: 2026-06-29

Acceptance decision: ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING

## 1. Summary

Stage 2D implements heartbeat, reconnect/backoff, stale detection, degraded/fallback source labeling, and a safe live UI smoke runner for the read-only PySide V4 live observation path.

Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`. No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

## 2. Files Changed

- `src/trading_system/mission_control/v4_events/live_ws_types.py`
- `src/trading_system/mission_control/v4_events/live_ws_client.py`
- `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`
- `src/trading_system/mission_control/v4_events/live_observation_session.py`
- `src/trading_system/mission_control/v4_events/types.py`
- `src/trading_system/mission_control/view_model.py`
- `tests/test_pyside_v4_live_reconnect.py`
- `tests/test_pyside_v4_live_degraded_mode.py`
- `tests/test_pyside_v4_live_smoke_safety.py`
- `scripts/run_pyside_v4_live_ui_stage2d_smoke.ps1`
- `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`
- `README.md`
- `CHANGELOG.md`
- `HANDOFF.md`
- `project_memory/CURRENT_STATUS.md`
- `project_memory/NEXT_TASK.md`
- `project_memory/CHANGELOG.md`
- `project_memory/HANDOFF.md`
- `project_memory/SESSION_SUMMARIES/2026-06-29-session.md`

## 3. Architecture

```text
V4 Gateway /replay
-> initial sync
-> EventCache

V4 Gateway /ws
-> ReadOnlyV4LiveWebSocketClient
-> heartbeat / reconnect / stale detection
-> ReadOnlyLiveEventCacheBridge
-> EventCache
-> V4EventViewMapper
-> MissionControlViewModel overlay
-> PySide panels
```

## 4. Connection Lifecycle

- `CONNECTING`: explicit `connect()` opened the configured `/ws`.
- `CONNECTED`: socket connected.
- `SUBSCRIBING`: read-only `SUBSCRIBE` outbound message is being sent.
- `SUBSCRIBED`: subscription is active; heartbeat timer runs.
- `STALE`: pong or live event has not been seen within configured thresholds.
- `RECONNECTING`: disconnected/error path scheduled exponential backoff reconnect with jitter.
- `DEGRADED`: reconnect attempts exhausted or heartbeat send failed.
- `DISCONNECTED`: socket disconnected before reconnect scheduling.
- `CLOSED`: caller explicitly closed the client; reconnect is disabled.

## 5. Fallback Behavior

1. Live success displays `V4_LIVE_WS_EVENT`.
2. Live disconnect with cache displays `DEGRADED_CACHED`.
3. Replay cache displays `V4_REPLAY_EVENT`.
4. Local audit file fallback displays `LOCAL_EVENT_FILE`.
5. Python snapshot source remains `REAL_PYTHON_SNAPSHOT` where used by overlay/status.
6. Empty/unavailable sources display `FALLBACK` / `MISSING` / connection state labels.
7. Fallback/local/replay sources are not displayed as live.

## 6. Smoke Runner Safety

- Auto-selects free ports.
- Records started PIDs.
- Cleans only PID trees started by the runner.
- Verifies `CommandLine` before cleanup.
- Does not kill non-project processes.
- If a port is occupied by a non-project process, it selects another port.
- Writes smoke report output.
- Old unsafe E2E scripts were not run.

Latest smoke evidence:

- `reports/acceptance/pyside-v4-live-ui-stage2d-smoke-20260629-015334.md`
- Live probe: `V4_LIVE_WS_EVENT`, `SUBSCRIBED`, 92 live events ingested.
- Gateway-down probe: fallback label `LOCAL_EVENT_FILE`; not masquerading as live.
- Gateway restart full smoke: deferred unless the script is run with `-RestartGateway`.

## 7. UI Binding Map

- TopStatusBar: displays `V4_LIVE_WS_EVENT`, `V4_REPLAY_EVENT`, `DEGRADED_CACHED`, `LOCAL_EVENT_FILE`, `REAL_PYTHON_SNAPSHOT`, `FALLBACK`, `MISSING`, `DISCONNECTED`, `CONNECTING`, `RECONNECTING`, `STALE`, `ERROR`.
- MultiAgentCouncilSummary: displays source label plus live/replay/degraded council and audit-only execution markers.
- CounterfactualPanel: displays source label plus cached/degraded counterfactual marker when available.
- EpisodeTimeline: displays event-derived scene source markers.
- DecisionTimeline: displays source marker through overlay timeline details.
- AISelfNarrativePanel: displays source label in V4 narrative quote/recap.
- LearningAuditPanel: displays V4 learning/version/promotion items as display-only with source labels.
- RiskMonitorPanel: displays risk/veto/conflict/execution-audit metrics with stale/degraded source markers.

## 8. Safety Boundary

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST /events: NO
- PySide sends mutation requests: NO
- PySide can approve execution: NO
- UI exposes execution button: NO
- UI exposes approval button: NO
- UI exposes strategy mutation control: NO
- UI exposes learning promotion control: NO
- Outbound SUBSCRIBE/PING/PONG/CLOSE only: YES
- Forbidden outbound messages rejected: YES
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES
- Stage 1.5 replay fallback unchanged: YES
- Smoke runner only kills own PIDs: YES

## 9. Test Results

| command | result | notes |
| --- | --- | --- |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_view_model_overlay` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ui_integration` | PASS | 10 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_reconnect` | PASS | 13 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_degraded_mode` | PASS | 11 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_smoke_safety` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK. |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK. |
| `python -m unittest discover -s tests` | PASS | 170 tests OK; existing Dash/Starlette deprecation warnings only. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Exit code 0; known global git PATH notice remains. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10` | PASS | Live UI source label and gateway-down fallback smoke passed; restart smoke deferred. |

## 10. Known Limitations

- Live WebSocket remains disabled by default and requires explicit environment variables.
- UI visual issues are not systematically optimized in this stage.
- This stage hardens reliability/degraded behavior; it is not a UI redesign.
- Gateway restart full smoke is deferred by default and can be run with `-RestartGateway`.
- No execution control exists.

## 11. Acceptance Decision

ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING

Acceptance evidence:

- Heartbeat is implemented.
- Stale detection is implemented.
- Reconnect/backoff with jitter and max attempts is implemented.
- Degraded cached/source fallback labels are implemented.
- UI smoke no longer crashes on live conflict/risk events.
- Live disabled mode keeps Stage 1.5 fallback available.
- Gateway-down smoke does not masquerade fallback as live.
- Safe smoke runner does not kill non-project processes.
- No mutation or execution path was added.
- UI exposes no execution, approval, strategy mutation, or learning promotion controls.
- Stage 1.5 / Stage 2A / Stage 2B / Stage 2C tests still pass.
- Full unittest discovery passes.
