# PySide Live WebSocket Stage 2B EventCache Integration Report

Date: 2026-06-29

Acceptance decision: ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION

## 1. Summary

Stage 2B implemented read-only live WebSocket event integration into EventCache.

The implemented path is:

```text
V4 Gateway /replay initial sync
-> ReadOnlyV4ReplayClient
-> V4 Event Normalizer
-> EventCache

V4 Gateway /ws live stream
-> ReadOnlyV4LiveWebSocketClient
-> V4 Event Normalizer
-> ReadOnlyLiveEventCacheBridge
-> EventCache

EventCache
-> diagnostics snapshot only
```

This stage does not connect EventCache to `MissionControlViewModel` or UI panels.

## 2. Files Changed

- `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
- `docs/adr/README.md`
- `src/trading_system/mission_control/v4_events/types.py`
- `src/trading_system/mission_control/v4_events/event_cache.py`
- `src/trading_system/mission_control/v4_events/live_ws_client.py`
- `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`
- `tests/test_pyside_v4_live_event_cache.py`
- `tests/test_pyside_v4_live_event_cache_bridge.py`
- `docs/acceptance/pyside-live-websocket-stage2b-event-cache-report.md`
- `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`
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
-> ReadOnlyV4ReplayClient
-> V4 Event Normalizer
-> EventCache

V4 Gateway /ws
-> ReadOnlyV4LiveWebSocketClient
-> ReadOnlyLiveEventCacheBridge
-> EventCache

EventCache
-> diagnostics only
```

Explicit non-integration:

- No `MissionControlViewModel` integration yet.
- No UI panel update yet.
- No `MissionControlWindow` startup behavior change.
- No automatic live WebSocket startup.

## 4. EventCache Behavior

Source labels supported:

- `V4_LIVE_WS_EVENT`
- `V4_REPLAY_EVENT`
- `DEGRADED_CACHED`
- `LOCAL_EVENT_FILE`
- `REAL_PYTHON_SNAPSHOT`
- `FALLBACK`
- `MISSING`
- `DISCONNECTED`
- `CONNECTING`
- `RECONNECTING`
- `ERROR`

Dedupe rules:

- Same event id appears once.
- Live event can update a replay event source label to `V4_LIVE_WS_EVENT`.
- If same id payload is unchanged, it is deduped.
- If same id payload differs, latest received version is kept and `conflict_count` increments.
- Missing event id gets a stable local id.
- Invalid timestamp uses `received_at`.
- Max events defaults to 1000.
- Over max size discards oldest events.

Diagnostics:

- `cache_size`
- `max_events`
- `total_ingested`
- `live_ingested`
- `replay_ingested`
- `local_file_ingested`
- `deduped_count`
- `conflict_count`
- `malformed_count`
- `unknown_count`
- `execution_audit_count`
- `last_event_type`
- `last_source_label`
- `last_received_at`
- `source_distribution`
- `type_distribution`

Execution audit handling:

- `EXECUTION_CANDIDATE` enters cache only as audit-only inbound event.
- `EXECUTION_INTENT` enters cache only as audit-only inbound event.
- Neither event can be approved or executed by PySide.

## 5. Safety Boundary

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
- ViewModel integration added: NO

## 6. Tests

| command | result | notes |
| --- | --- | --- |
| `python -m py_compile src\trading_system\mission_control\v4_events\types.py src\trading_system\mission_control\v4_events\event_cache.py src\trading_system\mission_control\v4_events\live_event_cache_bridge.py tests\test_pyside_v4_live_event_cache_bridge.py` | PASS | Bridge and enhanced cache compile. |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_ws_client` | PASS | Stage 2B/2A compatibility. |
| `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_event_cache_bridge tests.test_pyside_v4_live_ws_client` | PASS | 45 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter tests.test_mission_control` | PASS | 20 tests OK; Stage 1.5 and Mission Control unchanged. |
| `python -m unittest discover -s tests` | PASS | 120 tests OK. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Known note: global `git` is not on PATH. |

No Stage 2B smoke script was added. Live smoke is deferred to avoid introducing process orchestration risk in this pass.

## 7. Known Limitations

- No `MissionControlViewModel` overlay yet.
- No UI panels display `V4_LIVE_WS_EVENT` yet.
- Reconnect/backoff remains Stage 2D.
- Source labels in UI remain Stage 1.5 until Stage 2C.
- Stage 2C is required before desktop UI becomes live-updating.
- Risk / arbiter / veto / execution audit events are not yet retained beyond the global cache max; long-retention critical audit sub-cache remains future work.

## 8. Acceptance Decision

ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION

Acceptance evidence:

- Replay events can enter EventCache.
- Live events can enter EventCache.
- Replay + live dedupe is effective.
- Diagnostics are available.
- `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` remain audit-only.
- No mutation / execution path exists.
- No UI integration exists.
- Stage 1.5 tests still pass.
- Stage 2A tests still pass.
- Full unittest discovery passes.
