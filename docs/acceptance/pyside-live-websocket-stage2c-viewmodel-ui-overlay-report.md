# PySide Live WebSocket Stage 2C ViewModel UI Overlay Report

Date: 2026-06-29

Acceptance decision: ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY

## 1. Summary

Stage 2C connects the read-only live/replay merged EventCache overlay into `MissionControlViewModel` and the existing PySide Mission Control panels.

The live WebSocket path remains disabled by default and must be explicitly enabled with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=1`. The UI remains observation-only: no execution, approval, strategy mutation, learning promotion, OKX order path, or Python Trade Engine path was added.

## 2. Files Changed

- `src/trading_system/mission_control/v4_events/live_observation_session.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_pyside_v4_live_view_model_overlay.py`
- `tests/test_pyside_v4_live_ui_integration.py`
- `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`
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
-> EventCache

V4 Gateway /ws
-> ReadOnlyV4LiveWebSocketClient
-> ReadOnlyLiveEventCacheBridge
-> EventCache

EventCache
-> V4EventViewMapper
-> MissionControlViewModel overlay
-> PySide Mission Control panels
```

`ReadOnlyV4LiveObservationSession` manages the Stage 2C lifecycle. When live is disabled, `MissionControlWindow` keeps using the Stage 1.5 `V4ReplayAdapter`. When live is enabled, the session starts read-only replay initial sync, then the live WebSocket bridge, and the window reads a coalesced overlay snapshot on its timer.

## 4. UI Binding Map

### MultiAgentCouncilSummary

- Live source fields: agent proposals, critiques, council vote, conflict update, risk veto, arbiter decision, execution candidate/intent audit markers.
- Replay fallback fields: same mapper fields from replay cache.
- Local fallback behavior: `LOCAL_EVENT_FILE` audit events display as Stage 1 audit replay, not live.
- Source labels: `V4_LIVE_WS_EVENT`, `V4_REPLAY_EVENT`, `DEGRADED_CACHED`, `LOCAL_EVENT_FILE`, `FALLBACK`, `MISSING`.

### CounterfactualPanel

- Live source fields: latest `COUNTERFACTUAL_EVENT`, actual action, if-trade, if-wait, regret score.
- Replay fallback fields: replay `COUNTERFACTUAL_EVENT`.
- Local fallback behavior: only local audit events if present; no fake live counterfactual.
- Source labels: displayed in the counterfactual source string.

### EpisodeTimeline

- Live source fields: event-derived scene cards for proposals, critiques, votes, vetoes, arbiter decisions, counterfactuals, learning, memory, and execution audit events.
- Replay fallback fields: replay event scenes.
- Local fallback behavior: audit-only local events may produce audit scenes.
- Source labels: appended to scene body text.

### DecisionTimeline

- Live source fields: `DECISION_EVENT`, `MIND_STATE_UPDATE`, `PERCEPTION_UPDATE`, `ARBITER_DECISION`, `RISK_VETO`.
- Replay fallback fields: same mapper fields from replay events.
- Local fallback behavior: local audit events do not masquerade as live decisions.
- Source labels: appended to timeline detail text.

### AISelfNarrativePanel

- Live source fields: decision narrative, mind state, perception update, arbiter reasoning, execution audit narrative when applicable.
- Replay fallback fields: replay narrative.
- Local fallback behavior: local audit intent/candidate displays as audit-only.
- Source labels: included in quote/recap text.

### LearningAuditPanel

- Live source fields: `LEARNING_UPDATE`, `AGENT_LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, `PROMOTION_GATE_EVENT`.
- Replay fallback fields: replay learning/version/promotion events.
- Local fallback behavior: falls back to Python snapshot learning text when no V4 learning events exist.
- Source labels: prepended to V4 learning items.

### RiskMonitorPanel

- Live source fields: `RISK_VETO`, `COUNCIL_CONFLICT_UPDATE`, `MIND_STATE_UPDATE`, `EXECUTION_CANDIDATE`.
- Replay fallback fields: replay risk and audit events.
- Local fallback behavior: keeps Python snapshot risk metrics and adds local source only when mapped.
- Source labels: added as V4 source metrics; execution candidates remain audit-only.

### TopStatusBar

- Live source fields: source/connection state through `MissionControlViewModel.online_status`.
- Replay fallback fields: Stage 1.5 replay source status.
- Local fallback behavior: `LOCAL_EVENT_FILE`, `FALLBACK`, `MISSING`, and degraded labels remain visible.
- Source labels: `V4_LIVE_WS_EVENT`, `V4_REPLAY_EVENT`, `DEGRADED_CACHED`, `LOCAL_EVENT_FILE`, `REAL_PYTHON_SNAPSHOT`, `FALLBACK`, `MISSING`, `DISCONNECTED`, `CONNECTING`, `ERROR`.

## 5. Source Priority

1. `V4_LIVE_WS_EVENT`
2. `V4_REPLAY_EVENT`
3. `DEGRADED_CACHED`
4. `LOCAL_EVENT_FILE`
5. `REAL_PYTHON_SNAPSHOT`
6. `FALLBACK`
7. `MISSING`

## 6. Safety Boundary

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST /events: NO
- PySide sends mutation requests: NO
- PySide can approve execution: NO
- UI exposes execution button: NO
- UI exposes approval button: NO
- UI exposes strategy mutation control: NO
- UI exposes learning promotion control: NO
- Outbound SUBSCRIBE only: YES
- Forbidden outbound messages rejected: YES
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES
- Stage 1.5 replay fallback unchanged: YES

## 7. Test Results

| command | result | notes |
| --- | --- | --- |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_view_model_overlay` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ui_integration` | PASS | 10 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK. |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK. |
| `python -m unittest discover -s tests` | PASS | 138 tests OK; existing Dash/Starlette deprecation warnings only. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Exit code 0; known global git PATH notice remains. |

No Stage 2C live UI smoke script was added. Live UI smoke with a real gateway is deferred to avoid introducing process orchestration risk in this pass.

## 8. Known Limitations

- Live WebSocket remains disabled by default and requires explicit environment-variable enablement.
- Stage 2D reconnect/backoff/degraded hardening is not complete.
- UI visual polish is not systemically optimized in this stage.
- This stage only performs data integration and source-label display, not a full UI redesign.
- Strategy simulation / shadow running remains read-only from the UI.
- No execution control exists.

## 9. Acceptance Decision

ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY

Acceptance evidence:

- EventCache overlay can enter `MissionControlViewModel`.
- `MultiAgentCouncilSummary` can display `V4_LIVE_WS_EVENT`.
- `CounterfactualPanel` can display `V4_LIVE_WS_EVENT`.
- `EpisodeTimeline` can display `V4_LIVE_WS_EVENT`.
- Live disabled mode keeps Stage 1.5 replay fallback behavior.
- Gateway-down cached state can display `DEGRADED_CACHED` without crashing.
- Source labels are explicit and do not masquerade fallback/local data as live.
- No mutation or execution path was added.
- UI exposes no execution, approval, strategy mutation, or learning promotion controls.
- Stage 1.5 / Stage 2A / Stage 2B tests still pass.
- Full unittest discovery passes.
