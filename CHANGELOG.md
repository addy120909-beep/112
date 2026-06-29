# CHANGELOG

## 2026-06-29 Mission Control UI-2 Readability Agent Switching

- Completed UI-2 as `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.
- Added read-only agent directory and agent selection support for:
  - `TraderAgent`
  - `ConservativeGuardian`
  - `MomentumScout`
  - `ArbitrageSpecialist`
  - `ContrarianAnalyst`
  - `RiskSentinel`
  - `ChiefArbiter`
- Added `MissionControlViewModel.with_selected_agent()` as a local display transform.
- Added `QComboBox#AgentSelector` in the AI dossier and preserved selected-agent state in the Mission Control refresh loop.
- Reduced right-column density with `QTabWidget#RightMonitorTabs`.
- Improved selected-agent narrative, vitals, council/risk emphasis, and episode framing.
- Increased episode card readability and left-column selected-agent metric readability.
- Added `tests/test_mission_control_ui2_readability.py` and `tests/test_mission_control_agent_switching.py`.
- Added acceptance report `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`.
- Generated UI-2 screenshots under `reports/ui/mission_control_ui2_*.png`.
- Did not stop, restart, modify, or clean up SIM-2.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_mission_control_ui2_readability`: 3 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest discover -s tests`: 186 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-29 Mission Control UI-1 Information Hierarchy Polish

- Completed UI-1 as `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.
- Deepened UI-1 after reference-image review while keeping the same white/ice-blue Mission Control direction.
- Unified source-label display with Chinese-first badges for live, replay, degraded, local file, Python snapshot, fallback, missing, disconnected, connecting, reconnecting, stale, and error states.
- Reworked Mission Control panels for clearer hierarchy:
  - TopStatusBar source/read-only status.
  - AI profile and vitals snapshot source chips.
  - Watchlist fallback-chart labeling.
  - AI self narrative documentary beats.
  - AI internal committee summary.
  - Cognitive decision timeline.
  - Episode replay scene cards.
  - Counterfactual review.
  - Risk sentinel emphasis.
  - Learning audit display-only state.
- Shortened V4 learning and promotion-gate UI summaries so they read as display-only audit facts instead of dense payload fragments.
- Extended `tests/test_mission_control_ui_polish.py`.
- Updated report `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md` with reference-image alignment and SIM-2 interaction sections.
- Refreshed screenshots under `reports/ui/mission_control_ui1_*.png`.
- Did not stop, restart, modify, or clean up SIM-2.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_mission_control_ui_polish`: 9 tests OK.
- `python -m unittest discover -s tests`: 179 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Stage 2D smoke runner was deferred in this UI-1 pass to avoid possible interference with running SIM-2.

## 2026-06-29 PySide Live WebSocket Stage 2D Reliability Hardening

- Added heartbeat, stale detection, reconnect/backoff with jitter, max reconnect attempts, and expanded diagnostics to `ReadOnlyV4LiveWebSocketClient`.
- Added `RECONNECTING` and `STALE` states plus Stage 2D config/env fields in `live_ws_types.py`.
- Updated live observation session fallback labeling for `RECONNECTING`, `STALE`, `DEGRADED`, `ERROR`, and disconnected cached states.
- Added read-only replay resync hook after successful reconnect.
- Added `STALE` source label support and fixed live risk conflict-score rendering.
- Added safe Stage 2D smoke runner `scripts/run_pyside_v4_live_ui_stage2d_smoke.ps1`.
- Added `tests/test_pyside_v4_live_reconnect.py`, `tests/test_pyside_v4_live_degraded_mode.py`, and `tests/test_pyside_v4_live_smoke_safety.py`.
- Added acceptance report `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`.
- Live WebSocket remains disabled by default.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_pyside_v4_live_ws_client`: 19 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`: 18 tests OK.
- `python -m unittest tests.test_pyside_v4_live_view_model_overlay`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_ui_integration`: 10 tests OK.
- `python -m unittest tests.test_pyside_v4_live_reconnect`: 13 tests OK.
- `python -m unittest tests.test_pyside_v4_live_degraded_mode`: 11 tests OK.
- `python -m unittest tests.test_pyside_v4_live_smoke_safety`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 170 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS.

## 2026-06-29 PySide Live WebSocket Stage 2C ViewModel UI Overlay

- Added `ReadOnlyV4LiveObservationSession` in `src/trading_system/mission_control/v4_events/live_observation_session.py`.
- Connected the live/replay merged EventCache overlay into `MissionControlViewModel` when live observation is explicitly enabled.
- Kept Stage 1.5 `V4ReplayAdapter` behavior when `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- Updated `MissionControlWindow` to start/stop the read-only live observation session only when enabled and to use coalesced timer refreshes.
- Updated `MissionControlViewModel` source status display so `V4_LIVE_WS_EVENT`, `V4_REPLAY_EVENT`, `DEGRADED_CACHED`, `LOCAL_EVENT_FILE`, `FALLBACK`, and `MISSING` remain visible.
- Extended V4 event mapping for `MIND_STATE_UPDATE` and `PERCEPTION_UPDATE`.
- Added read-only V4 risk/audit metrics for `RiskMonitorPanel`.
- Added `tests/test_pyside_v4_live_view_model_overlay.py`.
- Added `tests/test_pyside_v4_live_ui_integration.py`.
- Added acceptance report `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`.
- Live WebSocket remains disabled by default.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_pyside_v4_live_ws_client`: 19 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`: 18 tests OK.
- `python -m unittest tests.test_pyside_v4_live_view_model_overlay`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_ui_integration`: 10 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 138 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-29 PySide Live WebSocket Stage 2B Event Cache Integration

- Accepted ADR-0017 for Stage 2A + Stage 2B only.
- Added `V4_LIVE_WS_EVENT` and `DEGRADED_CACHED` source labels.
- Added read-only `V4LiveEventCache` in `src/trading_system/mission_control/v4_events/event_cache.py`.
- Added `ReadOnlyLiveEventCacheBridge` in `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`.
- Updated `ReadOnlyV4LiveWebSocketClient` so an injected cache can receive normalized live events.
- Added `tests/test_pyside_v4_live_event_cache.py`.
- Added `tests/test_pyside_v4_live_event_cache_bridge.py`.
- Added acceptance report `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`.
- Replay + live events dedupe by event id; live source label wins on duplicate ids.
- Missing event ids get stable local ids; invalid timestamps use `received_at`.
- Diagnostics now include source/type distributions, conflict, malformed, unknown, and execution-audit counters.
- Max cache size is enforced and oldest events are discarded.
- UI and `MissionControlViewModel` remain untouched.

Validation:

- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`: 18 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_event_cache_bridge tests.test_pyside_v4_live_ws_client`: 45 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter tests.test_mission_control`: 20 tests OK.
- `python -m unittest discover -s tests`: 120 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-29 PySide Live WebSocket Stage 2A Client Skeleton

- Accepted ADR-0017 for Stage 2A only.
- Added read-only PySide live WebSocket skeleton:
  - `src/trading_system/mission_control/v4_events/live_ws_types.py`
  - `src/trading_system/mission_control/v4_events/live_ws_policy.py`
  - `src/trading_system/mission_control/v4_events/live_ws_client.py`
- Added `tests/test_pyside_v4_live_ws_client.py`.
- Added acceptance report `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`.
- Default remains `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- The client is not connected to UI, `MissionControlViewModel`, or `EventCache`.
- Stage 1.5 `/replay` and `LOCAL_EVENT_FILE` fallback remain unchanged.
- Forbidden outbound messages such as `ORDER`, `TRADE`, `EXECUTE`, `APPROVE`, `PROMOTE`, `MUTATE`, `LEARNING_UPDATE`, `STRATEGY_UPDATE`, `EXECUTION_CANDIDATE`, and `EXECUTION_INTENT` are rejected.

Validation:

- `python -m py_compile src\trading_system\mission_control\v4_events\live_ws_types.py src\trading_system\mission_control\v4_events\live_ws_policy.py src\trading_system\mission_control\v4_events\live_ws_client.py tests\test_pyside_v4_live_ws_client.py`: PASS.
- `python -m unittest tests.test_pyside_v4_live_ws_client`: 19 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 94 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-29 ADR-0017 PySide Live WebSocket Read-Only Observer

- Created ADR-0017 for Stage 2 PySide live WebSocket read-only observation design.
- Created ADR review report: `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`.
- Confirmed current environment has `PySide6.QtWebSockets.QWebSocket`, plus `QThread`, `QTimer`, `Signal`, and `Slot`.
- Recommendation: use Qt native `QWebSocket` first; use `QThread` worker only as fallback if QtWebSockets is unavailable in a target runtime.
- Scope is ADR-only. No live WebSocket client was implemented.
- Safety: no PySide runtime behavior changed, no MissionControlViewModel merge logic changed, no strategy changed, no OKX code changed, no Python Trade Engine changed, no POST `/events`, no `/execute`, `/orders`, `/trade`, and no execution approval path.

## 2026-06-28 Mission Control Framework Proportion Refinement

- Refined the real PySide Mission Control frame toward the original white-blue reference image after visual comparison.
- Added responsive layout sizing for the main control-room frame instead of relying on one fixed 1680x960 layout.
- Rebalanced the major regions:
  - left column now includes AI profile, vitals, current holding, watchlist, and a read-only current episode preview
  - center stage keeps AI narrative, decision timeline, market cognition map, and episode replay visible
  - right column keeps risk, behavior, exception, learning, counterfactual, and council panels visible as compact audit blocks
- Reworked AI self-narrative into a reference-like horizontal composition: main quote, next action block, goal/action/confidence, and memory recap.
- Added `NowPlayingEpisodePanel`, reusing existing episode data only; no new product feature or command path was introduced.
- Restarted only the Mission Control observation window. New Mission Control PID: `28408`.
- Screenshot evidence:
  - `reports/ui/mission_control_v4_layout_pass_5.png`
  - `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`
- Safety: UI layout only; no trade buttons, no OKX order path, no Python Trade Engine, no strategy execution, no learning promotion, and no V4 adapter safety change.
- Validation passed:
  - `python -m py_compile src\trading_system\mission_control\control_room.py`
  - `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
  - `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-28 Mission Control Layout Proportion Pass

- Adjusted the real PySide Mission Control UI proportions toward the original white-blue reference image.
- Rebuilt the visible large framework as a fixed control-room composition:
  - top status bar
  - left AI profile / vitals / current holdings / watchlist
  - center documentary stage with AI narrative, decision timeline, market cognition map, and episode replay
  - right monitoring and audit stack
- Moved episode replay into the center stage, matching the reference layout direction.
- Made vitals its own left-column panel instead of being nested inside the profile card.
- Changed right-side panels to compact fixed-height blocks so the main right-side areas are visible in a 1680x960 view.
- Reduced margins, card padding, font sizes, chart heights, and card widths to improve screen fit.
- Added transparent QLabel styling to remove unintended pale text bars.
- Changed app launch to `showMaximized()` so desktop startup opens the observation terminal maximized by default.
- Screenshot evidence: `reports/ui/mission_control_v4_layout_pass_2.png`.
- Started refreshed Mission Control PID `28004`.
- Safety: UI layout only; no trade buttons, no OKX order path, no Python Trade Engine, no strategy execution, no learning promotion, and no V4 adapter safety change.
- Validation passed:
  - `python -m py_compile src\trading_system\mission_control\app.py src\trading_system\mission_control\control_room.py src\trading_system\mission_control\theme.py`
  - `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
  - `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.

## 2026-06-28 PySide V4 Replay E2E Acceptance

- Completed Stage 1.5 acceptance for the real V4 Gateway `/replay` -> PySide Mission Control read-only path.
- Added `scripts/run_pyside_v4_replay_e2e.ps1`, a safe acceptance runner with random free ports, recorded process trees, command-line-validated cleanup, replay event reporting, PySide positive replay validation, and fallback validation.
- Added `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`.
- Updated `src/trading_system/mission_control/v4_events/replay_client.py` so `V4_GATEWAY_URL` can be used and safely mapped to `/replay`.
- Updated `src/trading_system/mission_control/v4_events/normalizer.py` to dedupe events and map unknown V4 event types to `UNKNOWN_EVENT`.
- Updated `src/trading_system/mission_control/v4_events/event_cache.py` to store deduped overlays.
- Updated `src/trading_system/mission_control/v4_events/view_mapper.py` so PySide Council / Counterfactual / Episode overlays expose proposals, critiques, council vote, conflict, risk veto, arbiter decision, winning/dissenting agents, actual action, and audit-only execution candidate details.
- Expanded `tests/test_pyside_v4_replay_adapter.py` from 4 to 12 tests, covering GET-only replay, forbidden mutation endpoints, unknown/malformed events, audit-only `EXECUTION_CANDIDATE` / `EXECUTION_INTENT`, dedupe, gateway-down fallback, and cached fallback labels.
- Successful E2E run: `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`.
- Replay evidence: 1200 events including market, perception, mind, decision, council, arbiter, risk veto, counterfactual, learning, memory, and execution-candidate audit event types.
- Safety: PySide still does not use WebSocket, POST `/events`, OKX, Python Trade Engine, orders, strategy mutation, learning promotion, or `EXECUTION_CANDIDATE` approval.
- Validation passed:
  - `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
  - `python -m unittest tests.test_mission_control`: 8 tests OK.
  - `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30`: PASS.
  - `python -m unittest discover -s tests`: 75 tests OK.
  - `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-28 Mission Control Single Window Fix

- Fixed the issue where launching Mission Control opened multiple small `pythonw` windows that could not be closed normally.
- Root cause: `MetricCard.caption` labels in `src/trading_system/mission_control/control_room.py` were created even when empty but were only added to the card layout when initially non-empty. Later UI refreshes set text and made those orphan `QLabel#SmallText` widgets visible as top-level windows.
- Changed `MetricCard` so caption labels are always attached to the card layout and are only shown/hidden based on content.
- Added regression coverage in `tests/test_desktop_client.py` to assert that the Mission Control desktop app has no visible top-level widgets besides the main window.
- Restarted only Mission Control. New Mission Control PID: `15336`.
- Left Dual Core supervisor PID `27436` and strategy PID `14704` untouched.
- Validation passed:
  - `python -m py_compile src\trading_system\mission_control\control_room.py src\trading_system\mission_control\window.py`
  - `python -m unittest tests.test_desktop_client`
  - `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter`
  - `python -m unittest discover -s tests`
  - `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`
- Real Windows enumeration for PID `15336` showed one visible top-level window: `Mission Control | AI交易员观察台`.

## 2026-06-28 Legacy Desktop Terminal Removed
- Removed the legacy visible PySide desktop trading terminal from the project.
- Deleted `src/trading_system/desktop/services/` and `src/trading_system/desktop/models.py`.
- Kept `src/trading_system/desktop/` only as a compatibility namespace; legacy `MainWindow` now aliases the new `MissionControlWindow`.
- Moved shared candle data to `src/trading_system/shared/market_data.py`.
- Moved non-UI strategy helpers to `src/trading_system/live/auto_strategy.py`, `src/trading_system/live/health_monitor.py`, and `src/trading_system/live/okx_ws_market_data.py`.
- Recreated the desktop shortcut so only `Mission Control.lnk` remains, pointing to the current project Mission Control entry.
- Recorded `E:\ai\策略软件` as backup-only; all new outputs belong in `E:\ai软件\量化研究`.
- Validation passed: py_compile, 18 related unittest tests, and offscreen `MainWindow` mount showing `MissionControlPage` / `MissionControlRoot`.
- Safety: no strategy execution, OKX order path, Python Trade Engine, supervisor, strategy process, learning, or V4 adapter behavior was changed.

## 2026-06-28 Mission Control Entry-Point Correction
- Updated `scripts/run_desktop_client.py` so it launches only the new PySide Mission Control app.
- Removed the old visible desktop terminal path; there is no legacy UI mode.
- Started fresh Mission Control PID `15704`.
- Validation passed: offscreen `MissionControlPage` / `MissionControlRoot`, py_compile, and 12 related unittest tests.

## 2026-06-28 PySide Read-Only V4 Replay Adapter
- Accepted ADR-0016 for PySide Stage 1 read-only V4 replay overlay.
- Added `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`.
- Added `src/trading_system/mission_control/v4_events/`.
- Updated `src/trading_system/mission_control/window.py` so the real PySide desktop Mission Control overlays V4 replay/audit data on top of the existing Python snapshot.
- Updated `src/trading_system/mission_control/view_model.py` to display V4 replay events in narrative, timeline, counterfactual, council, learning, and episode views.
- Updated `src/trading_system/mission_control/data_reader.py` so Mission Control no longer actively reads OKX by default; `MISSION_CONTROL_ALLOW_OKX_READS=1` is required for explicit read-only opt-in.
- Added `tests/test_pyside_v4_replay_adapter.py`.
- Safety: no WebSocket subscription, no backend commands, no OKX order path, no Python Trade Engine path, no strategy mutation, no learning promotion, and no approval of `EXECUTION_CANDIDATE`.
- Validation passed: adapter tests, Mission Control tests, full Python unittest discovery, and PySide offscreen mount smoke.

## 2026-06-28 Engineering Baseline Stabilization
- Created pre-change backup: `reports/backups/baseline-stabilization-20260628-215945`.
- Added `scripts/use_local_node.ps1` for project-local Node.js v20.20.2 / npm 10.8.2 session PATH activation.
- Added `scripts/run_v4_smoke.ps1` for safe V4 smoke validation with random free ports, recorded PID trees, command-line-validated cleanup, and smoke reports.
- Added `docs/acceptance/baseline-stabilization-2026-06-28.md`.
- Ran Python unittest discovery, TypeScript typecheck, TypeScript build, gateway/backend/frontend smoke, PySide offscreen mount smoke, and project status check.
- Latest smoke report: `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`.
- Confirmed no project Node/npm dev process remains after smoke cleanup.
- Confirmed Mission Control PID `7880`, Dual Core supervisor PID `27436`, and strategy PID `14704` remain running.
- Documented git blocker: global `git` is unavailable and `.git` is empty with no `.git/HEAD`.
- Safety: no product feature changes, no trading execution changes, no UI-to-execution wiring, no V5 work, no PySide WebSocket adapter start, ADR-0015 remains Stage 1 dry-run audit only.

## 2026-06-28 Mission Control V4 UI Implementation Pass
- Confirmed the real desktop app is Python + PySide6.
- Replaced the default Mission Control desktop screen with the new white-blue AI Trader Documentary OS V4 control-room UI.
- Added `src/trading_system/mission_control/control_room.py`.
- Added `src/trading_system/mission_control/view_model.py`.
- Added `src/trading_system/mission_control/theme.py`.
- Updated `src/trading_system/mission_control/window.py` so `MissionControlPage` is the default central widget.
- Updated `src/trading_system/mission_control/app.py` to apply the new theme and load Windows Chinese fonts.
- Generated visual screenshot `reports/ui/mission_control_v4_ui_pass.png`.
- Started new Mission Control desktop process PID `7880`.
- Safety: UI-only pass; no trading buttons, no OKX order path changes, no Python Trade Engine changes, no strategy parameter changes, no `execution_allowed`, `sampling_mode`, or `simulated_trading` changes.
- Verification passed: Py compile, `python -m unittest tests.test_mission_control`, and `scripts/check_project_status.ps1`.

## 2026-06-28 ADR-0015 Stage 1 Dry-Run Bridge
- Accepted ADR-0015 for Stage 1 dry run only.
- Added `backend/src/execution/CouncilExecutionBridge.ts`.
- Added `backend/src/execution/councilExecutionBridgeSelfTest.ts`.
- Added `EXECUTION_INTENT` event schema and validation.
- Wired the bridge after V4.2 `EXECUTION_CANDIDATE` publication.
- Updated stream gateway, frontend stream/store, and read-only Arbiter card for dry-run audit visibility.
- Added `docs/council-execution-bridge-stage-1.md`.
- Added disabled-by-default bridge env vars to `.env.example`.
- Installed project-local Node.js v20.20.2 / npm 10.8.2 under `.tools/` and installed npm dependencies.
- Verification passed: `npm run typecheck`, `npm run selftest:council -w backend`, `npm run selftest:learning -w backend`, `npm run selftest:bridge -w backend`, and `npm run build`.
- Replay verification passed: `npm run replay:bridge -w backend` generated `reports/council_execution/stage1_replay_2026-06-28T12-46-33-010Z/verification-summary.md` with veto bypass 0, duplicate execution 0, order-call allowed 0, OKX calls 0, Python Trade Engine calls 0.
- Safety: Stage 1 writes audit intents only; `execution_allowed=false`; no OKX calls; no Python Trade Engine calls; no `sampling_mode` or `simulated_trading` changes.

## 2026-06-28 ADR-0015 Council To Execution Bridge Proposed
- Added `docs/adr/0015-council-to-execution-bridge.md` with status `Proposed`.
- Added `docs/council-execution-bridge-verification.md`.
- Added `docs/council-execution-rollback-plan.md`.
- Updated ADR index and Project Memory.
- No execution bridge code was implemented.
- No Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading` changes.
- V4.2 remains shadow-only until explicit acceptance of ADR-0015.

## 2026-06-28 AI Trader Documentary OS V4.2 Multi-Agent Strategy Council
- Accepted ADR-0014 for a shadow-only Multi-Agent Strategy Council.
- Added backend council modules under `backend/src/agents/`: runtime, sandbox, registry, policies, council engines, memory, performance, schemas, and self-test entry.
- Added internal agents: ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, ChiefArbiter.
- Extended core event contracts and runtime validation with agent proposal, critique, vote, conflict, veto, arbiter, execution candidate, agent memory, agent learning, and agent error events.
- Integrated council events into `DocumentaryEngine` without replacing the V4.1 decision/learning pipeline.
- Added stream-gateway council/agent/risk channel subscriptions, replay filtering, and heartbeat.
- Added frontend read-only council UI components and Zustand store state for agents, proposals, critiques, votes, vetoes, arbiter decisions, memory, and learning metrics.
- Added docs for council architecture, event contracts, risk veto, arbiter rules, frontend UI, and testing strategy.
- Safety: all council outputs are shadow-only; `EXECUTION_CANDIDATE` remains blocked with `approved_for_live=false`; no Python Trade Engine or OKX order path changes.
- Verification: JSON package parsing and static event/safety scans passed; Node.js/npm are not available, so npm typecheck/build/selftest were not run locally.

## 2026-06-28 AI Trader Documentary OS V4 Monorepo
- Added independent TypeScript monorepo scaffold: `core`, `backend`, `stream-gateway`, `frontend`.
- Added shared event schemas, deterministic mind state machine, event validation, and stream gateway.
- Added backend market simulation, perception, decision, narrative, memory, and counterfactual pipeline.
- Added React + Zustand observer UI wired to WebSocket events.
- Added docs and ADR-0012.
- Existing trading runtime and execution path were not changed.

## 2026-06-28 Regime Intelligence Layer v1
- Added rule-based Regime Intelligence v1 utilities and exact classifier labels.
- Enriched `策略交易日志/training_dataset.csv` with regime fields.
- Generated `策略交易日志/regime_samples.jsonl` and `策略交易日志/regime_report.md/json`.
- Added tests for no-lookahead behavior, schema stability, and 10000-sample batch stability.
- No Trade Engine, execution mode, `execution_allowed`, `sampling_mode`, or `simulated_trading` changes.

## 2026-06-28 ADR-0010 采样架构实现
- Accepted ADR-0010 and implemented Trade Engine / Sampling Engine / Shadow Trade Engine / Dataset Builder.
- Replaced Engle-Granger p-value hard gate in Dual Core V3.1 with continuous `cointegration_score`.
- Added shadow sample and training dataset outputs for near-miss, borderline, and unconfirmed trend cases.
- Added sampling architecture tests and Dual Core integration test.

## 2026-06-27 V3.1 Sampling 杠杆与高频采样修复
- 已停止旧模拟盘策略进程，并通过 OKX 模拟盘 `reduce_only` 市价单清空 BTC/ETH 旧 2x 持仓。
- 已把旧开仓本地记录补记为已平仓，原因标注为 `manual_clear_2x_leverage_upgrade`，并清空 `runtime/dual_core_arbitrage_v3_state.json` 托管状态，避免重启误恢复旧仓。
- 修复统计套利杠杆长期固定在 2x 的问题：新增 `--min-leverage 20`、`--max-leverage 50`、`--leverage-multiplier`，新订单保证金杠杆按 20-50 倍区间选择。
- 修复趋势增强模块的 2x 上限，新趋势订单同样使用 20-50 倍杠杆区间。
- 设置杠杆失败现在会阻止开仓，不再记录 warning 后继续下单，避免实际杠杆与策略预期不一致。
- 执行频率从 10 秒提升到 3 秒；采样模式新增 1m intrabar 价差更新，1H 仍负责回归/协整框架，1m 用于更快生成学习样本。
- 成本覆盖默认改为 `0.5x`，最小名义仓位阈值降到权益 `2%`，统计套利最大总名义从 `4x` 提到 `6x`，用于两天模拟采样。
- 新增自适应止盈锁定：组合盈利达到权益阈值，或 Z 已回归一定比例且有利润时，提前平仓锁定样本。
- 新增对冲质量检查：波动率中性权重单腿风险占比过高、beta 跳变偏大时禁止加仓。
- 新增单腿开仓失败保护：若 BTC/ETH 任一腿开仓失败，已成交腿会立即尝试 reduce-only 清理，避免套利组合变成裸方向仓。
- 修复日内软熔断判断：`today_pnl_pct` 为亏损比例正数，触发条件改为大于等于阈值。
- 已重启新模拟盘进程，当前 PID 为 `21332`。

## 2026-06-27 Mission Control 止盈止损金额化
- 左侧持仓监控的止损/止盈不再显示抽象规则，改为具体 USDT 金额。
- 统计套利无单腿固定止盈止损价时，按当前单腿仓位金额估算：止损约为仓位金额 `0.5%`，止盈按 `1:5` 目标显示。
- 若后续策略写入明确止损价，则显示“价格 / 约亏损金额”。

## 2026-06-27 Mission Control 布局按草图修正
- 持仓监控恢复为左侧固定宽度列，并纵向拉到底部，BTC/ETH 上下排列。
- AI Brain 与 AI交易剧本放在同一中间列，AI交易剧本位于 AI Brain 正下方，左边框严格对齐。
- 右侧从上到下整理为账户中心、风控中心、异常中心、学习审计，右下角卡片填充更规整。
- 持仓卡片改回适合窄栏的 2 列信息布局，推荐原因等长文本独占整行，减少文字被遮挡。
- 学习审计改为右侧 2 列卡片布局，提升右下角可读性。

## 2026-06-27 Mission Control 布局整理
- 主界面重新排布：中部左侧为 AI Brain，右侧为 AI交易剧本、账户中心、风控中心、异常中心，左右顶部对齐。
- 持仓监控移动到底部，改为固定 BTC 在上、ETH 在下的双行卡片，不再通过滚动查看。
- 持仓卡片字段重新分组，关键数值以 4 列摘要展示，推荐原因等长文本单独横跨整行，减少遮挡。
- AI交易剧本右移到 AI Brain 右侧，并压缩卡片间距，避免底部区域拥挤。
- 账户中心、风控中心、异常中心改为 3 列紧凑摘要，右侧区域更整齐。
- 学习审计卡片改为 3 列布局并增加最小高度，减少文字被裁切。
- 全局字体、边距、行距做轻量压缩，优先保证所有文字清晰可见。

## 2026-06-27 Mission Control 持仓监控信息增强
- 持仓监控新增：当前仓位金额、持仓数量、持仓均价、持仓时间。
- 推荐仓位改为百分比显示，例如 `100%`、`75%`、`50%`、`0%`。
- 推荐杠杆改为 `1-100` 的数字显示，不再使用“维持/降低”等模糊文本。
- 持仓卡片新增“推荐原因”，解释当前仓位和推荐仓位是否一致，以及不一致的触发原因。
- AI Brain 增加 Position（仓位）解释，能看到推荐仓位、当前仓位金额、推荐杠杆和原因。
- 止盈止损显示改为规则化展示：统计套利无单腿固定价时显示“组合止损：PnL/Z/时间”和“价差回归/时间止盈”，避免误以为空缺。
- 修复 Mission Control 首次打开时 OKX 实时快照尚未预热，可能短暂误判为空仓的问题。

## 2026-06-27 V3.1 异常降噪与交易记忆修复
- 修复统计套利加仓复用 `trade_id` 的问题：新订单腿改为 `组合ID_T批次_币种`，避免第二批加仓覆盖第一批交易记忆。
- 平仓写入 TradeMemory 时改为按每条腿独立估算 PnL，避免同一币种多批腿重复记录整仓浮盈亏。
- OKX K线、持仓、标记价、盘口成本读取增加缓存降级：短时 SSL EOF 或网络抖动时优先使用最近有效快照继续管理持仓。
- `order_book_cost_failed`、`dual_core_exception` 等同类 API 异常增加退避日志，默认 300 秒内同类错误最多记录一次，减少异常中心刷屏。
- 设置杠杆失败在已有托管仓位时改为记录 warning 并继续管理，避免 OKX 短时拒绝导致持仓管理中断。
- 已生成修复前备份：`runtime/dual_core_arbitrage_v3_state.before_trade_id_fix.json` 与 `策略交易日志/trade_memory.before_trade_id_fix.db`。
- 当前运行中采样进程仍在管理已有模拟盘仓位；实时迁移/重启需等待人工明确批准短暂停止策略循环。

## 2026-06-27 Mission Control V1.8.1 性能与实时价格优化
- Mission Control 默认刷新间隔从 `500ms` 调整为 `1500ms`，并增加刷新重入保护，避免慢 I/O 造成界面刷新堆积。
- OKX 账户、持仓、BTC/ETH ticker 改为后台线程刷新；UI 使用最近快照，不再在主线程等待网络请求。
- `events.jsonl` 读取改为尾部读取并按文件 mtime/size 缓存，避免日志变大后每次刷新全量读文件。
- `trade_memory.db` 统计与学习审计摘要增加短缓存，降低 SQLite 和报告文件扫描频率。
- 持仓监控新增 BTC/ETH 当前价显示；空仓观察卡片也显示最新 ticker，方便确认行情连接是否正常。
- 持仓卡片增加内容签名，数据未变化时不再重复销毁和重建卡片，减少 UI 抖动。
- AI Brain 增加内容签名，思维流未变化时不再重复渲染 100 条 HTML 日志，进一步降低卡顿。

## 2026-06-27 V3.1 Sampling Mode 学习采样
- 采样运行参数升级：按用户要求将每笔最低名义仓位提高到 `2%` 账户权益。
- 为保证最低 2% 能实际触发，采样运行使用 `--stat-risk-fraction 0.0006`，初始 30% tranche 约对应 `2.25%` 账户权益名义仓位。
- 采样阈值固定到 `Z_entry=0.8`，仍属于原定 `0.8~1.2` 采样区间，目标是尽快产生可学习成交样本。
- 采样收益估算敏感度调整为 `--edge-per-z-pct 0.012`，成本覆盖仍为 `0.5x`。
- 新增 `--sampling-mode`，明确标记为“只为学习的模拟盘采样”，不作为实盘准入依据。
- 采样模式支持独立 Z 阈值：`--sampling-min-entry-z 0.8`、`--sampling-max-entry-z 1.2`。
- 成本覆盖从正式策略默认 `2.0x` 改为可配置 `--cost-coverage-multiple`，采样运行使用 `0.5x`。
- 新增 `--min-gross-notional-equity-fraction`，采样运行使用极小名义仓位门槛，避免正式策略的 5% 名义门槛阻止学习样本。
- 采样订单的 `signal_source` 会写为 `dual_core_v3_1_sampling_*`，与正式策略样本隔离。

## 2026-06-27 双核套利进化者 V3.1 真实协整升级
- 策略版本号升级为 `v3.1`，运行态 profile 改为 `dual_core_arbitrage_evolver_v3_1`。
- 统计套利准入取消 ADF proxy：改为真实 `ADF + Engle-Granger` 协整检验；若运行环境缺少 `statsmodels`，统计套利冻结新开仓并记录 `cointegration_test_unavailable`。
- 新增 ADF 连续失败风控：ADF p-value 连续 2 次失效禁止新开仓；若 p-value 从 `<0.05` 快速恶化到 `>0.10`，已有仓位 reduce-only 减半。
- 协整过滤升级为：`ADF < 0.05`、`Engle-Granger < 0.05`、`Hurst < 0.48`、`half_life` 在 `4h~48h`。
- 统计套利持仓时间改为动态时间止损：`MaxHoldingTime = 2.0 * half_life`，并限制在 `6h~120h`。
- 临近资金费结算 15 分钟且净资金费不利、价差已回归超过 50% 时，优先平仓。
- 成本过滤升级为盘口成本拆分：手续费、bid/ask spread、L2 order book 滑点、资金费率、单腿成交风险、延迟风险。
- `Z_entry` 改为市场状态分层：稳定协整、中等波动、高波动分别使用不同入场/止损区间，并叠加资金费率方向调节。
- 仓位分配从 50/50 改为波动率中性：BTC/ETH 名义权重按 ATR 百分比与动态 beta 调整。
- 趋势增强权重默认下调至最高 20%，ADX 默认门槛提高到 25，只交易相对最强的一条腿。
- 回测框架同步 V3.1 真实协整准入、动态 half-life 时间止损、波动率中性仓位和新默认参数。
- Mission Control 的 AI Brain 增加 V3.1 字段展示：EG p-value、ADF 失败次数、市场状态、成本拆分和 4H 趋势过滤。
- `pyproject.toml` 新增 `statsmodels>=0.14` 依赖声明。

## 2026-06-27 双核套利进化者 v3.1 优化落实
- 已停止旧 v3 策略和旧 v3 回测进程，确认 OKX 模拟盘空仓后升级。
- OKX 客户端新增订单簿接口 `/api/v5/market/books`，用于实时估算盘口滑点。
- v3 实时策略新增盘口 VWAP 滑点估算，`ExpectedCost` 不再只用固定滑点。
- v3 实时策略新增分批建仓：首次 30%，`Z_entry+0.5` 再加 30%，`Z_entry+1.0` 再加 40%，每次加仓重新检查协整、成本、风险。
- v3 实时策略新增真实 ADX 计算，趋势增强不再使用简单 ADX proxy。
- v3 实时策略新增 Hurst、半衰期、ADF p-value 平滑，降低单次异常数据造成频繁冻结/解冻的概率。
- v3 实时策略新增真实 ADF 优先逻辑：若本机安装 `statsmodels` 则使用 `adfuller`，否则自动 fallback 到 proxy 并记录 `adf_fallback_proxy`。
- v3 实时策略新增 shadow 参数状态文件：`runtime/dual_core_shadow_params.json`；每日候选参数只进入 shadow，不直接替换主参数。
- v3 回测新增资金费率历史缓存，按 OKX funding-rate-history 在结算点对持仓名义扣/收资金费。
- Mission Control 的 AI Brain 增加 v3 专属解释字段：Z、阈值、β、corr、ADF、Hurst、半衰期、ExpectedEdge、ExpectedCost、WHY。
- 已完成升级后烟雾测试：策略短测、v3回测小样本、Mission Control 编译均通过。

## 2026-06-27 双核套利进化者 v3.0 风险约束升级
- 已停止 v2 实盘模拟策略与 v2 一年回测后台任务，确认 OKX 模拟盘为空仓后再升级。
- 新增 `scripts/run_dual_core_arbitrage_evolver_v3.py`，强制运行 OKX 模拟盘。
- 价差模型从 `BTC - beta * ETH` 升级为 `ln(BTC) - alpha - beta * ln(ETH)` 的 log price residual。
- 对冲系数升级为滚动 Ridge OLS；短周期 beta 跳变过大时禁止开仓。
- 新增稳定性过滤器：相关性、ADF近似、Hurst、半衰期、beta jump；协整失效时冻结新开仓，只允许管理/平仓。
- Z-Score 升级为 MAD 稳健 Z，开仓阈值使用最近分布 Q95 并限制在 1.8-2.8。
- 止损从单腿 last price 改为组合 PnL、价差 Z 止损、标记价格清算距离止损。
- 杠杆逻辑重写：仓位由风险决定，杠杆只作为保证金效率；统计套利总名义 2-5 倍优先，趋势策略 1-2 倍优先。
- 成本过滤升级：开仓前要求 `ExpectedEdge > 2 * ExpectedCost`，成本包含四笔成交手续费/滑点与净资金费率近似。
- 自学习机制改为 shadow-only 参数评估：每日只生成候选和记录，不暴力替换正在运行参数。
- 新增 OKX 历史标记价、指数价 K线接口。
- 新增 `scripts/run_dual_core_backtest_1m_v3.py`：回测使用 last/mark/index 三套 1m 数据，信号严格在 1H 收盘后、下一根 1m 执行。
- 已完成 v3 小样本烟雾测试报告：`reports/dual_core/Dual_Core_V3_Backtest_1m_smoke.md`。
- 已启动 v3 完整一年 1m 回测后台任务，报告目标：`reports/dual_core/Dual_Core_V3_Backtest_1m.md`。
- 回测终点默认使用最近一根完整 1分钟K线，避免 2026-06-27 未闭合数据造成未来函数。

## 2026-06-27 Mission Control 实时账户/持仓与双核一年回测
- Mission Control 账户中心改为优先读取 OKX 模拟盘实时账户，每 2 秒节流刷新，500ms UI 刷新期间使用缓存。
- Mission Control 持仓监控改为优先读取 OKX 模拟盘实时持仓；当实时 API 成功返回空仓时，不再回退旧 `position_heartbeat`，避免已平仓仓位继续显示。
- 今日收益与累计收益展示叠加当前浮动盈亏，便于观察持仓期间的实时波动；数据库已平仓统计保持不变。
- 新增 OKX 历史 K 线接口 `get_history_candles()`，用于拉取 `/api/v5/market/history-candles`。
- 新增 `scripts/run_dual_core_backtest_1m.py`：支持 BTC/ETH 一年 1m K 线缓存、双核套利回测、手续费/滑点计入、参数进化轨迹与 Markdown 报告输出。
- 已完成小样本烟雾测试报告：`reports/dual_core/Dual_Core_Backtest_1m_smoke.md`。
- 已启动完整一年 1m 回测后台任务，报告目标：`reports/dual_core/Dual_Core_Backtest_1m_2025-06-27_2026-06-27.md`。

## 2026-06-27 双核套利进化者 v2.0
- 已停止旧的 `learning_sampler` 高频趋势策略与两天研究监控进程。
- 已通过 OKX 模拟盘 API 清空所有 SWAP 持仓；启动新策略前确认模拟盘为空仓。
- 新增 `scripts/run_dual_core_arbitrage_evolver.py`，强制运行于 OKX 模拟盘，不允许直接进入实盘。
- 策略核心：BTC/ETH 统计套利，基于 `BTC - hedge_ratio * ETH` 的 Z-Score 开平仓。
- 动态对冲系数：每 6 小时使用 BTC/ETH 1H 收盘价 OLS beta 自动更新。
- 开仓阈值：`entry_z=2.0`；平仓阈值：`exit_z=0.5`；参数保存至 `runtime/dual_core_params.json`。
- 辅助趋势增强：统计套利空仓时，若 1H 主趋势满足 `价格 > EMA20 + 2*ATR` 或反向跌破，则用 1m 价格执行小仓位趋势交易。
- 动态杠杆：按 ATR 百分比在 20x-80x 内自适应选择。
- 风控：单次保证金 0.3%，组合风险止损 0.8%，硬止损 1.5%，时间止损 30 分钟。
- AI 学习机制：每日 UTC 00:00 根据最近双核策略交易结果轻量进化 `entry_z/exit_z`，并记录 `dual_core_params_evolved` 事件。
- Mission Control 已识别 `dual_core_brain`、动态对冲系数、参数进化、双核开仓/平仓和持仓心跳事件。
- 当前后台模拟盘进程启动参数：2 天、10 秒轮询、1H 主信号、1m 精确入场。
- 完整一年 1m 回测尚未阻塞实盘模拟启动；后续将单独拉取 2025-06-27 至 2026-06-27 数据并生成报告。

## 2026-06-27 Mission Control V1.8 高频模拟学习与持仓心跳
- 将 OKX 模拟盘自动交易切换为 `learning_sampler` 学习采样模式：1m K 线、3 秒轮询、20 秒交易冷却、50x-80x 杠杆、单次保证金占用 5%。
- 增加多策略信号来源：趋势跟随、回踩确认、微突破/微跌破、RSI 反转探针、动量探针、趋势探针，便于两天后按信号类型复盘胜率和盈亏。
- 修复交易日志字段冲突：订单记录中的 `event` 字段改为 `action`，避免 `TradeJournal.event()` 参数冲突导致下单流程中断。
- `learning_sampler` 默认兼容 OKX 双向持仓模式，避免未显式继承 `OKX_POSITION_MODE` 时设置杠杆失败。
- 增加持仓心跳 `position_heartbeat`，每 15 秒记录当前持仓、浮盈亏、爆仓价、止损、止盈，Mission Control 可实时展示左侧持仓卡片。
- Mission Control 持仓读取逻辑改为优先读取最新 `position_heartbeat`，不再只依赖启动时的 `bootstrap_positions`。
- 修复加仓失败刷异常的问题：OKX 因可用保证金不足拒绝加仓时，记录为 `pyramid_order_rejected` 风控事件，并延后下一次加仓检查。
- 当前仍仅运行 OKX 模拟盘；两天结束后生成评分报告，实盘准备必须等待人工批准。

## 2026-06-27 Mission Control V1.7.5
- 修复 AI交易剧本区域在真实窗口中可能被底部高度压缩、看起来没有内容的问题。
- AI交易剧本从 2x2 卡片改为单列可滚动卡片，默认窗口下能稳定看到第一条 BTC 剧本。
- 底部区域高度从 2 提升到 3，AI Brain 仍保持最大核心权重，但 Playbook 不再被挤没。
- Playbook 文本增加最小可视高度，避免内容被裁剪成空白。

## 2026-06-27 Mission Control V1.7.4
- 主布局重新调配为左中右结构：左侧持仓监控，中部 AI Brain（AI大脑），右侧账户/风控/异常中心。
- AI Brain 提升为最大视觉权重，作为核心观察区域放在界面中部。
- 持仓监控从底部移动到 AI Brain 左侧，改为纵向滚动列表，更适合持续观察当前仓位。
- 删除持仓区中的“当前操作信号、BTC观察、ETH观察、加减仓纪律”卡片，避免与 AI Brain 和 Playbook 重复。
- 右侧账户中心、风控中心改为 2 列紧凑布局，并保留滚动查看能力。
- 底部改为 AI交易剧本 + 学习审计，减少空置区域，让核心信息占据更大面积。

## 2026-06-27 Mission Control V1.7.3
- 底部布局升级为三列：持仓监控、AI交易剧本、学习审计，减少空置区域。
- 新增 AI交易剧本（Playbook）模块，展示 BTC 剧本、ETH 剧本、拒绝交易规则、风控接管条件。
- AI交易剧本会结合当前操作信号、趋势评分、AI信心、风控状态和 BTC/ETH 最近观察日志生成只读计划。
- 继续保持观察台定位：不增加人工交易按钮，不修改策略、不改变交易引擎，仅展示 AI 下一步可能如何行动。

## 2026-06-27 Mission Control V1.7.2
- AI Brain 顶部新增操作信号条，直接显示当前建议：观望、准备开仓、继续持有、加仓、减仓、平仓或风控观察。
- 每条 AI Brain 思维日志新增“操作信号”，趋势评分之外能看到明确动作倾向。
- 持仓监控区域新增 AI 交易计划：当前操作信号、BTC观察、ETH观察、加减仓纪律。
- 空仓时持仓区不再大面积空白，会展示 AI 正在等待什么信号，以及为什么不行动。
- 操作信号只来自已有只读快照、持仓建议、风控状态和 AI 建议，不改变交易引擎、不提供人工交易按钮。

## 2026-06-27 Mission Control V1.7.1
- 优化整体布局，解决账户中心、风控中心、异常中心在全屏下仍显示不完整的问题。
- 右侧账户/风控/异常区域改为独立滚动信息栏，确保所有指标都能查看。
- 顶部状态栏改为更薄的无标题状态条，降低高度占用。
- 持仓监控删除重复资金摘要，总资产、今日收益、最大回撤、爆仓概率统一只在账户中心/风控中心展示。
- AI Brain（AI大脑）改为最新分析在最上方，默认停在顶部，向下滚动查看更早历史。
- 压缩指标卡片间距、字号和边距，提高浅色极简界面的信息密度。

## 2026-06-27 Mission Control V1.7
- UI 风格切换为浅色极简科技风，减少深色控制台压迫感，保留清晰的蓝色信号线与绿色/红色状态提示。
- 新增完整状态栏：AI状态、当前任务、运行时间、CPU、内存、线程数、WebSocket、API状态。
- 新增账户中心：总权益、今日收益、累计收益、最大回撤、夏普、Calmar、Sortino、胜率、盈亏比、手续费占比、资金费率占比。
- 新增风控中心：VAR95、CVAR95、爆仓概率、推荐杠杆、推荐仓位、连续亏损次数、最大允许亏损、今日风险预算、自动停机状态。
- 新增异常中心：API异常、WebSocket异常、线程异常、交易异常、风控异常、自动重连记录。
- Mission Control 事件读取窗口从最近 600 条扩展到最近 3000 条，避免日志增长后账户快照丢失。
- 增强只读数据聚合：从 `trade_memory.db` 计算胜率、盈亏比、手续费占比、资金费率占比、VAR95、CVAR95 等指标。
- CPU 与内存状态改为通过 Windows 系统接口读取，不增加额外依赖。
- 仍然只修改 Mission Control 观察层，没有修改交易引擎、OKX API、Agent、数据库结构、风控执行或策略下单逻辑。

## 2026-06-27 Mission Control V1.6.1
- 仅升级 Mission Control UI/UX，未修改交易引擎、Agent、数据库、OKX API、风控和策略逻辑。
- 持仓监控区域新增资金摘要：总资产、今日收益、最大回撤、爆仓概率。
- Pulse（脉搏）模块新增总资产显示，让右上角能同时回答“AI 是否赚钱”和“账户体量是多少”。
- 顶部改成 AI 身份牌 + AI 自述结构，强调“电脑里住着一个 AI 交易员”的观察感。
- AI Brain（AI大脑）日志块视觉升级：更强的深色层次、左侧信号线、WHY（原因）、Evidence（证据）、Confidence（信心）、NEXT（下一步）更清晰。
- Agent 卡片、持仓卡片、学习审计卡片统一为控制舱风格，降低默认 Qt 控件感。
- 保留只观察定位：没有交易按钮，没有人工下单入口，策略修改仍等待人工批准。

## 2026-06-27 Mission Control V1.6
- 仅升级 UI/UX，未修改交易引擎、Agent、数据库、OKX API、风控和策略逻辑。
- 废弃 V1.5 的分页表格式界面，改为单屏 AI 交易员观察台。
- AI Brain（AI大脑）成为主区域，实时展示最近 100 条 AI 思维日志，并支持搜索、过滤、折叠和导出。
- 新增 Pulse（脉搏）模块，集中显示今日收益、风险、AI 信心、当前建议和预计下一动作。
- Agent 区域改为状态卡片：Trader（交易员）、Research（研究员）、Risk（风控官）、Optimizer（优化员），支持点击查看职责详情。
- 持仓区域改为卡片式展示，显示方向、杠杆、收益、止损、止盈、爆仓价、VAR95、推荐仓位、推荐杠杆、风险等级和 AI 建议。
- Learning Audit（学习审计）改为研究笔记卡，展示最近发现、盈利特征、亏损特征、回测、优化建议、升级和版本历史。
- 明确保持观察台定位：禁止交易按钮，禁止人工下单入口，重点回答 AI 是否健康、是否赚钱、正在做什么、为什么这么做、下一步准备做什么。

## 2026-06-26 AI量化研究员系统

- 2026-06-27 新增 Mission Control（AI量化基金监控中心）V1.5：
  - 当前交易终端定位废弃，新增独立 `trading_system.mission_control` 客户端。
  - V1.5 只保留 4 个页面：总览（Overview）、AI思维（Brain）、持仓与风控、学习审计。
  - 不显示K线、不显示折线图、不做动画、不提供任何交易按钮。
  - 500ms 刷新本地数据流。
  - 数据源：`events.jsonl`、`trade_memory.db`、`strategy_runtime_state.json`、`two_day_research_monitor_active.json`、研究报告目录。
  - 支持 AI思维最近100条、搜索、过滤、导出、点击查看详情。
  - 新增启动脚本：`scripts/run_mission_control.py`。
- 2026-06-27 启动高杠杆模拟实验策略：
  - 停止旧模拟交易核心 PID：18996。
  - 启动新模拟交易核心 PID：21864。
  - 策略模式：`aggressive_high_leverage`。
  - 单次保证金占用：账户权益 5%。
  - 动态杠杆：50x-80x。
  - 止损：ATR 自适应，限制在约 0.35%-0.65%。
  - 止盈：约 1.6R。
  - 保本：浮盈达到约 0.6R 后止损推到保本附近。
  - 加仓：浮盈达到约 1R 且趋势过滤仍通过时，最多加仓 1 次，加仓规模为初始仓位 50%。
  - 目标：先观察能否把 strategy 样本胜率提高到 60%。
  - 仍然仅限 OKX 模拟盘，不自动接入实盘。
- 新增并启动两天模拟交易研究监控器：
  - 脚本：`scripts/run_two_day_demo_research_monitor.py`
  - 监控周期：2026-06-26 23:54:46 至 2026-06-28 23:54:46
  - 后台进程 PID：3952
  - 每 30 分钟只读采集一次 OKX 历史数据，并生成研究报告和评分。
  - 评分报告：`策略交易日志/research_reports/Two_Day_Live_Score.md`
  - 最终报告：`策略交易日志/research_reports/Two_Day_Final_Score.md`
  - 不会自动接入实盘，是否接入实盘必须人工批准。
- 新增 `ResearchScorer`：
  - 低于 80 分不接入实盘。
  - `strategy` 样本少于 10 笔不接入实盘。
  - 累计收益未转正不接入实盘。
  - Profit Factor 低于 1.5 不接入实盘。
  - 最大连续亏损达到 4 次不接入实盘。
- 已按人工确认写入交易来源归因机制：
  - `research_trades.trade_source` 新增来源字段。
  - 自动策略订单识别为 `strategy`。
  - 执行验证、手动测试、`codex`/`dash` 来源订单识别为 `execution_test`。
  - AI研究员优先分析 `strategy` 样本；没有策略样本时才退回全量样本并在报告中标明。
  - 本次变更只影响研究归因，不改变实盘/模拟盘下单逻辑。
- 新增 `trading_system.research` 研究模块：
  - `ResearchDatabase`：在 `trade_memory.db` 中保存 OKX 原始历史数据、标准化研究交易、采集运行记录和待审批策略建议。
  - `MarketSnapshotDatabase`：建立 `market_snapshot.db`，为逐笔交易市场环境回溯预留完整字段。
  - `OKXHistoryCollector`：只读采集 OKX 历史成交、委托、持仓、账单、归档账单和资金费率历史。
  - `AIResearcher`：分析盈利/亏损交易共性，生成研究报告和策略建议。
- 新增脚本：
  - `scripts/collect_okx_research_data.py`
  - `scripts/run_ai_researcher.py`
- OKX 客户端新增历史接口：
  - `/api/v5/trade/fills-history`
  - `/api/v5/trade/orders-history`
  - `/api/v5/trade/orders-history-archive`
  - `/api/v5/account/bills-archive`
  - `/api/v5/account/positions-history`
  - `/api/v5/public/funding-rate-history`
  - `/api/v5/public/liquidation-orders`
- 已完成一次真实只读采集验证：
  - 原始 OKX 记录：648 条
  - 标准化研究交易：4 笔
  - 生成待审批策略建议：2 条
- 安全机制：
  - AI 只有建议权。
  - 所有策略建议默认写入 `pending_approval` 状态。
  - 未经人工批准，不会修改或上线任何实盘策略。
- 已知情况：
  - OKX `positions-history` 某一分页返回 500，采集器已改为容错模式：记录警告并继续采集其他接口。

## 2026-06-26

- 新增 TradeMemory 模块，使用 sqlite 保存全部交易记忆，默认数据库：
  - `策略交易日志/trade_memory.db`
- TradeMemory 已记录字段：
  - 时间、币种、方向、杠杆、开仓价格、平仓价格、止损价格、止盈价格
  - 信号来源、EMA、EMA20、EMA60、RSI、ATR、成交量
  - 资金费率、OI变化、持仓时间、最大浮盈、最大浮亏、最终收益
- OKX 客户端新增公共市场数据接口：
  - 当前资金费率 `/api/v5/public/funding-rate`
  - 当前持仓量 `/api/v5/public/open-interest`
- 模拟盘自动交易脚本已接入 TradeMemory：
  - 开仓时写入信号和指标快照
  - 持仓中持续更新最大浮盈/最大浮亏
  - 平仓时写入平仓价格、持仓时间和最终收益
- 修复模拟盘运行脚本中的中文乱码，日志目录统一为 `策略交易日志`。
- 新增 TradeMemory 单元测试和 sqlite 表结构校验。

- 新增 Production 模式安全门：必须显式配置 `OKX_SIMULATED_TRADING=0` 与 `OKX_PRODUCTION_CONFIRM=YES` 才允许进入实盘运行。
- 新增 `.env.production.example`，实盘凭证仅通过环境变量或本地 `.env` 注入，禁止硬编码到源码。
- 新增每日交易表现分析模块：
  - 自动统计胜率、盈亏比、最大回撤、累计收益、手续费占比、资金费率占比、连续亏损次数。
  - 自动发现异常：无成交、回撤超阈值、连续亏损、手续费偏高、资金费率偏高、API异常。
  - 自动生成优化建议。
  - 自动生成 BUG 修复方案。
- 新增 `scripts/generate_daily_performance_analysis.py`，可手动生成每日表现分析。
- 新增 `scripts/run_okx_production_autotrader.py`，提供 Production 启动入口；未满足安全条件时只写日志和分析报告，不会下单。
- 保留 OKX 模拟盘三天自动交易入口 `scripts/run_okx_demo_autotrader_3d.py`。

## 安全说明

- 本次没有硬编码任何 API Key、Secret Key 或 Passphrase。
- 当前环境未检测到 OKX 凭证，因此未真正启动实盘交易。
- Production 模式必须由用户在本机 `.env` 中显式确认。
