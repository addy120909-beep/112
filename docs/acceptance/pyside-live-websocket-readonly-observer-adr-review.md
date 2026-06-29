# PySide Live WebSocket Read-Only Observer ADR Review

Date: 2026-06-29

Status: ADR_ONLY_COMPLETED

## 1. Summary

This stage completed design / ADR work only.

No live WebSocket client was implemented.
No PySide runtime behavior was changed.
No `MissionControlViewModel` merge logic was changed.
No trading strategy was changed.
No OKX code was changed.
No Python Trade Engine code was changed.
No execution entry was added.
No UI command path was added.

The purpose of this ADR is to define how PySide Mission Control may later subscribe to V4 Gateway `/ws` in read-only observation mode.

## 2. Files Inspected

Stage 1 / Stage 1.5:

- `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`
- `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`
- `src/trading_system/mission_control/v4_events/replay_client.py`
- `src/trading_system/mission_control/v4_events/normalizer.py`
- `src/trading_system/mission_control/v4_events/event_cache.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/v4_events/adapter.py`
- `src/trading_system/mission_control/v4_events/source_status.py`
- `src/trading_system/mission_control/v4_events/types.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_pyside_v4_replay_adapter.py`
- `scripts/run_pyside_v4_replay_e2e.ps1`

V4 WebSocket / Gateway:

- `stream-gateway/src/StreamGateway.ts`
- `stream-gateway/src/config.ts`
- `core/src/events.ts`
- `core/src/validation.ts`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `frontend/src/store/missionStore.ts`
- `frontend/src/stream/connectStream.ts`

PySide / Qt capability check:

- `PySide6.QtWebSockets`: available.
- `QWebSocket`: available.
- `QThread`: available.
- `QTimer`: available.
- `Signal` / `Slot`: available.

## 3. ADR Path

- `docs/adr/0017-pyside-live-websocket-readonly-observer.md`

## 4. Recommended Architecture

Recommended choice:

- Prefer Qt native `QWebSocket` because it integrates cleanly with PySide / Qt event loop and current environment supports it.
- Use `QThread` worker only as fallback if `PySide6.QtWebSockets` is unavailable in a target packaging/runtime environment.

Recommended Stage 2 flow:

```text
Initial /replay sync
-> QWebSocket read-only /ws subscription
-> V4 Event Normalizer
-> EventCache merge and dedupe
-> V4EventViewMapper
-> MissionControlViewModel overlay
-> PySide panels with visible source labels
```

Source priority:

1. `V4_LIVE_WS_EVENT`
2. `V4_REPLAY_EVENT`
3. `DEGRADED_CACHED`
4. `LOCAL_EVENT_FILE`
5. `REAL_PYTHON_SNAPSHOT`
6. `FALLBACK`
7. `MISSING`

Default subscription channels:

- `agents`
- `council`
- `risk`
- `decision`
- `counterfactual`
- `learning`
- `memory`

Default exclusion:

- Do not subscribe to high-frequency `market` by default.

UI update policy:

- live events may enter cache frequently.
- UI flush must be coalesced.
- recommended flush interval: 250ms - 1000ms.
- default proposed value: 500ms.
- no network IO in paint/render path.
- no full UI redraw per event.

Fallback:

- on WebSocket disconnect, mark `DEGRADED_CACHED`.
- keep cached events.
- attempt `/replay`.
- if replay fails, use `LOCAL_EVENT_FILE`.
- if local file fails, use Python snapshot/fallback.

## 5. Safety Boundary

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST `/events`: NO
- PySide sends mutation requests: NO
- PySide can approve execution: NO
- `EXECUTION_CANDIDATE` audit-only: YES
- `EXECUTION_INTENT` audit-only: YES
- Gateway unavailable fallback remains: YES

Stage 2 is live observation, not live control.

## 6. Implementation Stages

Stage 2A: Live WebSocket Client Skeleton

- Connect only to `/ws`.
- Subscribe only to read-only channels.
- Record status only.
- Do not connect to UI.

Stage 2B: Live Event Cache Integration

- live events enter EventCache.
- replay + live dedupe.
- source labels distinguish live, replay, degraded, local file, fallback.

Stage 2C: MissionControlViewModel Overlay

- live overlay enters view model.
- panels display `V4_LIVE_WS_EVENT`.
- Python snapshot remains base source.

Stage 2D: Disconnect / Reconnect / Fallback

- heartbeat.
- reconnect.
- replay fallback.
- local file fallback.
- degraded cached status.
- shutdown cleanup.

Stage 2E: E2E Acceptance

- safe runner.
- gateway live.
- PySide offscreen smoke.
- unit / integration / safety tests.
- acceptance report.

## 7. Risks

- WebSocket dependency availability: `QWebSocket` exists now, but packaged environments may omit QtWebSockets.
- UI thread blocking: live event bursts can freeze PySide if every event triggers UI rebuild.
- duplicate events: initial replay + live stream can show the same event twice without id dedupe.
- reconnect storms: aggressive reconnect loops can stress gateway.
- stale cached data mistaken as live: source label must move to `DEGRADED_CACHED`, not remain live.
- high-frequency events overwhelming UI: do not subscribe to `market` by default; throttle if needed.
- accidental outbound mutation message: outbound allowlist must reject everything except `SUBSCRIBE`, `PING`, `PONG`, `CLOSE`.
- source label confusion: panels must visibly distinguish live, replay, degraded, local, fallback, missing.

## 8. Acceptance Criteria For Implementation

Stage 2 implementation may begin only after:

1. ADR-0017 is explicitly accepted by the user.
2. Implementation is constrained to Stage 2A first.
3. live WebSocket remains disabled by default via environment variable.
4. outbound message allowlist is implemented before any WebSocket connect is enabled.
5. tests are prepared for safety boundaries before UI integration.
6. no strategy / OKX / Trade Engine files are included in the implementation scope.
7. rollback path to Stage 1.5 `/replay` is preserved.

Stage 2 implementation acceptance requires:

- unit tests for event parsing, dedupe, allowlist, cache limit, disconnect fallback.
- integration tests with gateway live events.
- safety tests proving no POST `/events`, `/execute`, `/orders`, `/trade`, OKX, Trade Engine, or approval path.
- PySide offscreen smoke with gateway live and gateway down.
- report proving source labels change to `V4_LIVE_WS_EVENT` and degrade correctly.

## 9. Recommended Next Command

Do not execute implementation yet.

Recommended next user command:

```text
接受 ADR-0017，开始 Stage 2A：Live WebSocket Client Skeleton，只连接 /ws、只订阅 read-only channels、只记录状态、不接 UI。
```

