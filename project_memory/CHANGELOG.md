# Project Memory Changelog

## 2026-06-29 OKX Demo 24H Paper Trading Test Started

- Started `OKX_DEMO_24H_PAPER_TRADING_TEST` as a running 24 hour demo-only paper trading test.
- Active PID: `8636`.
- Target duration: `86400` seconds.
- Expected completion: 2026-06-30 05:37:57 local time.
- Added safe runner: `scripts/run_okx_demo_24h_paper_trading_test.py`.
- Added sampler: `scripts/sample_okx_demo_24h_paper_trading_test.py`.
- Added stop helper: `scripts/stop_okx_demo_24h_paper_trading_test.py`.
- Added running report: `docs/acceptance/okx-demo-24h-paper-trading-running-report.md`.
- Added `OKXClient.get_account_config()` for read-only account mode detection.
- Updated the 24h runner to read OKX account config and normalize `posMode`.
- The successful run detected OKX raw `posMode=long_short_mode` and uses normalized `OKX_POSITION_MODE=long_short`.
- Observed OKX demo virtual order and fill events under forced `x-simulated-trading: 1`.
- As of the 2026-06-29 05:39:01 sample: `order=2`, `fill=35`, `position_opened=2`, `leverage_set=2`.
- Earlier hard-coded `net` attempts were stopped only after project PID command-line validation; non-project processes were not killed.
- This is not a completed 24 hour acceptance and does not imply live trading readiness.

Validation:

- `python -m py_compile scripts\run_okx_demo_autotrader_3d.py scripts\run_okx_demo_24h_paper_trading_test.py scripts\sample_okx_demo_24h_paper_trading_test.py scripts\stop_okx_demo_24h_paper_trading_test.py src\trading_system\execution\okx_client.py`: PASS.
- `python -m unittest tests.test_okx_client`: 9 tests OK.
- `python -B scripts\sample_okx_demo_24h_paper_trading_test.py`: PASS; PID `8636` running.
- `git status --short`: not run because `git` is not available in current PATH.

## 2026-06-29 Mission Control UI-3 Layout Contract Rewrite

- Completed UI-3 as `PARTIAL_ACCEPTED_UI3`.
- Added `docs/ui/mission-control-layout-contract-v3.md`.
- Added `src/trading_system/mission_control/control_room_v3.py` with `MissionControlPageV3`.
- Made `MissionControlPageV3` the default Mission Control UI.
- Preserved legacy UI fallback through `MISSION_CONTROL_USE_LEGACY_UI=1`.
- Added/updated V3 UI helpers, source labels, theme rules, and window font/QSS fallback.
- Updated tests for V3 default UI, legacy fallback, layout contract, agent switching, and readability.
- Generated V3 screenshots under `reports/ui/mission_control_layout_v3_*.png`.
- Added `docs/acceptance/mission-control-layout-v3-rewrite-report.md`.
- Live WebSocket remains disabled by default.
- Agent switching remains UI-only and does not mutate backend strategy.
- SIM-2 was not stopped, restarted, modified, cleaned up, or used as a runtime dependency.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_mission_control_layout_contract_v3`: 5 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest tests.test_mission_control_ui2_readability`: 4 tests OK.
- `python -m unittest tests.test_desktop_client`: 4 tests OK.
- Stage 1.5 / 2A / 2B / 2C / 2D focused regressions passed.
- `python -m unittest discover -s tests`: 193 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known git PATH notice.

Reason for partial:

- The V3 default UI now follows the target reference framework, but strict 1:1 visual reproduction still needs UI-4 polish for central narrative, right-column density, bottom scene cards, avatar richness, and market chart fidelity.

## 2026-06-29 SIM-2 Two-Hour Live Observation

- Completed the requested SIM-2 observation window as `PARTIAL_ACCEPTED_SIM_2`.
- Ran V4 Gateway / Backend / PySide live observation for 7207.312 seconds in simulated / shadow / read-only mode.
- Used auto-selected Gateway port `51323` for the observation run.
- Observed `V4_LIVE_WS_EVENT` and replay seed data in Mission Control without adding UI controls or mutation paths.
- Generated `docs/acceptance/sim2-two-hour-live-observation-report.md`.
- Generated `reports/acceptance/sim2-two-hour-live-observation.json`.
- Generated screenshots under `reports/ui/sim2/mission_control_sim2_t*.png`.
- Safety boundary was preserved: no real orders, no OKX order path call, no Python Trade Engine execution, no PySide POST `/events`, no mutation request, no learning promotion, and no live strategy approval.
- WebSocket reliability over the run: connected duration 7195.75 seconds; disconnect, reconnect, stale, degraded, malformed, and unknown counts were all 0; heartbeat count 479; pong count 958; cache size 1000.
- Full acceptance was blocked by two read-only PySide test failures:
  - `python -m unittest tests.test_pyside_v4_live_view_model_overlay`
  - `python -m unittest tests.test_pyside_v4_replay_adapter`
- `python -m unittest discover -s tests` failed with those same 2 failures.
- Node selftests and project status check passed.
- No live trading readiness is implied by this result.

## 2026-06-29 Mission Control UI-2 Readability Agent Switching

- Completed UI-2 as `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.
- Added read-only agent directory and selected-agent display support for TraderAgent, ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, and ChiefArbiter.
- Added `MissionControlViewModel.with_selected_agent()` as a local UI-only transform.
- Added `QComboBox#AgentSelector` in the AI dossier.
- Reduced right-column density with `RightMonitorTabs`.
- Improved selected-agent vitals, narrative, council/risk emphasis, learning/memory context, and episode framing.
- Added `tests/test_mission_control_ui2_readability.py`.
- Added `tests/test_mission_control_agent_switching.py`.
- Added `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`.
- Generated UI-2 screenshots under `reports/ui/mission_control_ui2_*.png`.
- Live WebSocket remains disabled by default.
- SIM-2 was not stopped, restarted, modified, cleaned up, or used as a screenshot source.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_mission_control_ui2_readability`: 3 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest discover -s tests`: 186 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.

## 2026-06-29 Mission Control UI-1 Information Hierarchy Polish

- Completed UI-1 as `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.
- Added Chinese-first source badges and preserved internal source labels for diagnostics/tests.
- Improved information hierarchy in TopStatusBar, AI self narrative, decision timeline, episode replay, counterfactual review, risk sentinel, learning audit, behavior/exception panels, and AI internal committee.
- Added `tests/test_mission_control_ui_polish.py`.
- Added `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`.
- Generated `reports/ui/mission_control_ui1_before.png`, `reports/ui/mission_control_ui1_after.png`, and `reports/ui/mission_control_ui1_polish.png`.
- Live WebSocket remains disabled by default.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest tests.test_mission_control_ui_polish`: 8 tests OK.
- `python -m unittest discover -s tests`: 178 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS.

## 2026-06-29 PySide Live WebSocket Stage 2D Reliability Hardening

- Completed Stage 2D as `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`.
- Added heartbeat, stale detection, reconnect/backoff with jitter, reconnect max attempts, and expanded diagnostics to the read-only live WebSocket client.
- Added `RECONNECTING` and `STALE` state/source support.
- Updated live observation session degraded/fallback source labeling.
- Added read-only replay resync hook after successful reconnect.
- Added safe Stage 2D smoke runner.
- Added `tests/test_pyside_v4_live_reconnect.py`.
- Added `tests/test_pyside_v4_live_degraded_mode.py`.
- Added `tests/test_pyside_v4_live_smoke_safety.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`.
- Live WebSocket remains disabled by default.
- No execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

Validation:

- `python -m unittest discover -s tests`: 170 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS.

## 2026-06-29 Stage 2C PySide Live ViewModel UI Overlay

Changes:
- Added `src/trading_system/mission_control/v4_events/live_observation_session.py`.
- Updated `src/trading_system/mission_control/window.py` to use live observation only when explicitly enabled.
- Updated `src/trading_system/mission_control/view_model.py` so live/replay/cache source labels are visible in Mission Control panels.
- Updated `src/trading_system/mission_control/v4_events/view_mapper.py` for mind/perception events and audit-only execution display.
- Added `tests/test_pyside_v4_live_view_model_overlay.py`.
- Added `tests/test_pyside_v4_live_ui_integration.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`.

Reason:
- Stage 2B merged live/replay events into EventCache diagnostics only. Stage 2C connects that read-only overlay into the desktop Mission Control ViewModel and panels.

Impact:
- PySide panels can display `V4_LIVE_WS_EVENT` when live observation is explicitly enabled.
- Live WebSocket remains disabled by default.
- Stage 1.5 replay/local fallback remains available.
- No execution, approval, mutation, OKX, Python Trade Engine, or POST/write-back path was added.
- Stage 2D reconnect/backoff hardening remains future work.

Validation:
- Stage 2A, Stage 2B, Stage 2C, Stage 1.5, Mission Control, full unittest discovery, and project status checks passed.
- `python -m unittest discover -s tests`: 138 tests OK.

## 2026-06-29 ADR-0017 PySide Live WebSocket Read-Only Observer

Changes:
- Added `docs/adr/0017-pyside-live-websocket-readonly-observer.md`.
- Added `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`.
- Updated `docs/adr/README.md`.

Reason:
- Stage 1.5 replay E2E passed, and the next safe step is to design live PySide WebSocket observation before any implementation.

Impact:
- ADR-0017 defines a future Stage 2 read-only `/ws` observer design.
- Recommended architecture is Qt native `QWebSocket` with read-only SUBSCRIBE/PING/PONG/CLOSE allowlist, replay initial sync, event cache merge/dedupe, source labels, reconnect/degraded fallback, and staged implementation.
- No runtime implementation code changed.
- No PySide live WebSocket client exists yet.
- No strategy, OKX, Python Trade Engine, execution command, learning promotion, or approval path changed.

Validation:
- ADR and report files exist.
- Runtime tests are run separately and should be unaffected because this was docs-only.

## 2026-06-28 Mission Control Framework Proportion Refinement

Changes:
- Updated `src/trading_system/mission_control/control_room.py` with responsive large-frame sizing.
- Reworked AI self-narrative into a reference-like horizontal composition.
- Added a left-column read-only `NowPlayingEpisodePanel` fed by existing episode data.
- Updated `runtime/capture_mission_control_layout.py` to write the latest screenshot path.
- Generated screenshots:
  - `reports/ui/mission_control_v4_layout_pass_5.png`
  - `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`
- Restarted only Mission Control. Current Mission Control PID: `28408`.

Reason:
- User reported the full-screen AI observation terminal still did not match the original UI reference proportions closely enough and many areas were hard to see.

Impact:
- The visible PySide Mission Control now follows the reference framework more closely:
  - top status bar
  - five-part left observation column
  - wider center documentary stage
  - compact right monitoring/audit column
  - center-bottom episode replay
- This remains observation-only UI work.
- No strategy, OKX order path, Python Trade Engine, learning promotion, or V4 execution safety behavior changed.

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py`: passed.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-28 Mission Control Layout Proportion Pass

Changes:
- Updated `src/trading_system/mission_control/control_room.py` to better match the original white-blue reference layout.
- Updated `src/trading_system/mission_control/theme.py` to reduce font/card density and remove unintended label background bars.
- Updated `src/trading_system/mission_control/app.py` so Mission Control opens maximized by default.
- Generated screenshot `reports/ui/mission_control_v4_layout_pass_2.png`.
- Started refreshed Mission Control PID `28004`.

Reason:
- User reported the currently opened AI observation terminal proportions were not close enough to the provided UI image and too many sections were invisible even full screen.

Impact:
- Main frame now follows reference direction: top status bar, left profile/vitals/holding/watchlist, center documentary stage, right monitoring/audit stack, center-bottom episode replay.
- This is still a read-only UI layout pass.
- No trading controls or execution paths were added.

Validation:
- `python -m py_compile src\trading_system\mission_control\app.py src\trading_system\mission_control\control_room.py src\trading_system\mission_control\theme.py`: passed.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.

## 2026-06-28 PySide V4 Replay E2E Acceptance

Changes:
- Added `scripts/run_pyside_v4_replay_e2e.ps1` for Stage 1.5 real V4 Gateway `/replay` to PySide Mission Control read-only E2E acceptance.
- Added `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`.
- Updated `src/trading_system/mission_control/v4_events/replay_client.py` to support `V4_GATEWAY_URL` and derive `/replay`.
- Updated V4 event normalization to dedupe replay events and map unknown types to `UNKNOWN_EVENT`.
- Updated V4 event cache to store deduped overlays.
- Updated V4 view mapper to expose richer council, counterfactual, episode, and audit-only execution evidence.
- Expanded `tests/test_pyside_v4_replay_adapter.py` to 12 safety and fallback tests.

Reason:
- Stage 1 had verified local audit fallback; Stage 1.5 needed real gateway replay to PySide UI acceptance.
- PySide must consume V4 events without gaining execution, OKX, Trade Engine, mutation, or command ability.

Impact:
- PySide Mission Control can now read real V4 replay events via `MISSION_CONTROL_V4_REPLAY_URL` or `V4_GATEWAY_URL`.
- Source labels are stronger and fallback is not disguised as `V4_REPLAY_EVENT`.
- Stage 2 live WebSocket observation remains out of scope and requires a new ADR.

Validation:
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30`: PASS.
- `python -m unittest discover -s tests`: 75 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Successful report: `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`.

Safety:
- No PySide WebSocket.
- No PySide POST/write-back path.
- No OKX call from the V4 adapter.
- No Python Trade Engine call.
- No strategy mutation.
- No learning promotion.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display data.

## 2026-06-28 Mission Control Single Window Fix

Changes:
- Fixed `MetricCard.caption` in `src/trading_system/mission_control/control_room.py`.
- Caption labels are now always attached to their card layout and hidden when empty.
- Added `tests.test_desktop_client.DesktopClientCompatibilityTest.test_mission_control_shows_only_one_visible_top_level_window`.
- Restarted only Mission Control after the fix.

Reason:
- User reported that opening Mission Control produced multiple small `pythonw` windows that could not be closed.
- Investigation showed orphan `QLabel#SmallText` widgets were becoming visible top-level windows.

Impact:
- Mission Control now opens as one visible observation window only.
- Future UI changes have regression coverage for top-level orphan widgets.
- No trading behavior, OKX path, Python Trade Engine path, supervisor process, or strategy process was changed.

Verification:
- Offscreen Qt check showed only one visible `MissionControlWindow`.
- Real Windows enumeration for PID `15336` showed `VISIBLE_COUNT=1`.
- Py compile passed.
- Related tests passed.
- Full unittest discovery passed: 67 tests OK.
- Project status check passed with the known git PATH notice.

## 2026-06-28 Legacy Desktop Terminal Removed

Changes:
- Deleted the old runnable PySide desktop terminal services and models.
- Kept `src/trading_system/desktop/` only as a compatibility namespace.
- Migrated shared candle data to `src/trading_system/shared/market_data.py`.
- Migrated non-UI helper modules to `src/trading_system/live/`.
- Deleted old desktop shortcuts and recreated a single clean `Mission Control.lnk`.
- Recorded `E:\ai\策略软件` as backup-only and `E:\ai软件\量化研究` as the active project root.

Reason:
- User still saw the previous UI from the desktop shortcut and explicitly requested deleting the old terminal so only the new terminal remains.

Impact:
- There is no old visible desktop terminal mode left in this project.
- Legacy imports of `MainWindow` open the new `MissionControlWindow`.
- Future UI work must happen in `src/trading_system/mission_control/`.
- Strategy code no longer imports `trading_system.desktop.models`.
- Future outputs must go to the active project root, not the backup directory.

Verification:
- Py compile passed.
- 18 related unittest tests passed.
- Offscreen legacy `MainWindow` mount confirmed `MissionControlPage` / `MissionControlRoot`.

Safety:
- No strategy execution logic changed.
- No OKX order path changed.
- No Python Trade Engine changed.
- Existing supervisor and strategy processes were not restarted.

## 2026-06-28 Mission Control Entry-Point Correction

Changes:
- Updated `scripts/run_desktop_client.py` to launch the new PySide Mission Control app only.
- Removed the old visible desktop terminal UI path.
- Started fresh Mission Control process PID `15704`.

Reason:
- User saw the old UI again. Code inspection showed `MissionControlWindow` still used `MissionControlPage`; the likely issue was launching the legacy desktop client entry.

Impact:
- Both common desktop launch scripts now default to the white-blue Mission Control UI.
- Legacy terminal remains available but is no longer the accidental default.
- No strategy execution, OKX order path, Trade Engine, learning, or V4 adapter behavior changed.

Verification:
- Offscreen launch confirmed `MissionControlPage` / `MissionControlRoot`.
- Py compile passed.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter` passed: 12 tests OK.

## 2026-06-28 PySide Read-Only V4 Replay Adapter

Changes:
- Added ADR-0016: `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`.
- Updated `docs/adr/README.md`.
- Added `src/trading_system/mission_control/v4_events/` with replay client, normalizer, event cache, source status, and view mapper.
- Updated `src/trading_system/mission_control/window.py` to apply the V4 overlay after the Python snapshot.
- Updated `src/trading_system/mission_control/view_model.py` to merge V4 replay data into the existing PySide UI model.
- Updated `src/trading_system/mission_control/data_reader.py` to disable active OKX reads by default for PySide Mission Control, with explicit opt-in via `MISSION_CONTROL_ALLOW_OKX_READS=1`.
- Added `tests/test_pyside_v4_replay_adapter.py`.

Reason:
- The real PySide desktop UI still relied mainly on Python snapshot/fallback data while React/Zustand consumed V4 events.
- Stage 1 needed a safe read-only replay bridge into PySide without WebSocket, execution, OKX, learning promotion, or strategy mutation.

Impact:
- PySide Mission Control can now display V4 replay/audit data in narrative, timeline, counterfactual, learning, council, and episode sections.
- Gateway `/replay` is preferred when available.
- Local Stage 1 council execution audit files are used as fallback.
- Source labels expose whether data came from `V4_REPLAY_EVENT`, `LOCAL_EVENT_FILE`, `FALLBACK`, or `MISSING`.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are audit-only display data.
- No trading execution path was added.

Verification:
- Py compile of changed Mission Control adapter/UI files passed.
- `python -m unittest tests.test_pyside_v4_replay_adapter` passed: 4 tests OK.
- `python -m unittest tests.test_mission_control` passed: 8 tests OK.
- `python -m unittest discover -s tests` passed: 69 tests OK.
- PySide offscreen mount smoke passed: `MissionControlPage`, `LOCAL_EVENT_FILE: Stage 1 audit replay`.

## 2026-06-28 Engineering Baseline Stabilization

Changes:
- Created pre-change backup under `reports/backups/baseline-stabilization-20260628-215945`.
- Added `scripts/use_local_node.ps1`.
- Added `scripts/run_v4_smoke.ps1`.
- Added `docs/acceptance/baseline-stabilization-2026-06-28.md`.
- Removed one invalid oversized intermediate smoke JSON generated by the pre-fix runner.
- Updated README, CURRENT_STATUS, NEXT_TASK, CHANGELOG, HANDOFF, and session summary.

Reason:
- Stabilize the engineering baseline before further development after `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.
- Ensure validation no longer depends on global Node/npm.
- Ensure smoke testing does not kill unrelated processes occupying ports.

Impact:
- npm commands can be run through the project-local Node.js runtime.
- Gateway/backend/frontend smoke can run on random free ports and clean up only processes started by the smoke runner.
- Latest smoke report is `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`.
- No trading execution logic changed.
- No UI-to-execution path was added.
- PySide V4 event adapter was not started.
- ADR-0015 remains Stage 1 dry-run audit only.

Verification:
- `python -m unittest discover -s tests` passed: 65 tests OK.
- `npm run typecheck` passed using project-local Node/npm.
- `npm run build` passed using project-local Node/npm.
- `scripts/run_v4_smoke.ps1` passed.
- PySide offscreen mount smoke passed and printed `MissionControlPage`.
- `scripts/check_project_status.ps1` passed with git unavailable notice.

Remaining blocker:
- Global `git` is unavailable and `.git` is empty with no `.git/HEAD`, so `git status` and `git diff` cannot be trusted.

## 2026-06-28 Mission Control V4 UI Implementation Pass

Changes:
- Confirmed the real desktop app is Python + PySide6.
- Added `src/trading_system/mission_control/control_room.py` with the new white-blue Mission Control control-room UI.
- Added `src/trading_system/mission_control/view_model.py` as the centralized snapshot-to-UI data adapter and fallback layer.
- Added `src/trading_system/mission_control/theme.py` for reusable white-blue QSS theme tokens.
- Rewrote `src/trading_system/mission_control/window.py` so the default visible desktop central widget is `MissionControlPage`.
- Updated `src/trading_system/mission_control/app.py` to apply the new theme and load Windows Chinese fonts.
- Generated `reports/ui/mission_control_v4_ui_pass.png` as a visual regression screenshot.
- Started the refreshed desktop Mission Control process with PID `7880`.

Reason:
- User requested a frontend UI implementation pass to match the attached high-fidelity white-blue AI Trader Documentary OS V4 reference image in the actual desktop Mission Control app.

Impact:
- The old engineering/program-status dashboard is no longer the default desktop screen.
- The UI now emphasizes AI self-narrative, current goal, next action, decision timeline, risk, learning, behavior quality, and episode replay.
- Data remains bound to `MissionControlReader().snapshot()` where available.
- Fallback values are centralized in `MissionControlViewModel`.
- No strategy or execution behavior changed.
- No trading buttons were added.

Verification:
- `python -m py_compile src/trading_system/mission_control/app.py src/trading_system/mission_control/window.py src/trading_system/mission_control/view_model.py src/trading_system/mission_control/theme.py src/trading_system/mission_control/control_room.py` passed.
- `python -m unittest tests.test_mission_control` passed: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` passed.
- Offscreen launch confirmed `MissionControlPage` is the default central widget.

## 2026-06-28 ADR-0015 Stage 2 Draft Reverted

Changes:
- Restored `backend/src/pipeline/DocumentaryEngine.ts` to publish only `EXECUTION_INTENT` from `CouncilExecutionBridge.evaluate(...)`.
- Removed the interrupted draft path that attempted to publish `SIMULATED_ORDER`.
- Restricted `backend/src/execution/CouncilExecutionBridge.ts` to current Stage 1 modes: `disabled` and `dry_run`.
- Rewrote `docs/adr/0015-council-to-execution-bridge.md` so the accepted scope is Stage 1 dry-run only.
- Updated bridge verification and rollback docs to state that Stage 1 ends at audit records only.
- Updated README, Project Memory, Handoff, TODO, and session summary to prevent future AI instances from treating Stage 2 simulated trading as authorized.

Reason:
- User explicitly revoked the previous step and clarified: Stage 1 remains audit only; simulated orders are Stage 2; live execution remains hard-blocked.

Impact:
- `SIMULATED_ORDER` is not a valid event type.
- Stage 1 cannot simulate orders.
- Stage 1 cannot call OKX.
- Stage 1 cannot call Python Trade Engine.
- `EXECUTION_INTENT` remains `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- Stage 2 simulated trading remains unauthorized until a separate explicit human confirmation after Stage 1 evidence and rollback drill.

Verification:
- `npm run typecheck` passed.
- `npm run selftest:bridge -w backend` passed.
- `npm run selftest:council -w backend` passed.
- `npm run selftest:learning -w backend` passed.
- `npm run replay:bridge -w backend` passed and generated `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`.
- Replay summary: 10,000 synthetic candidates, veto bypass 0, duplicate execution 0, order-call allowed 0, simulated orders 0, OKX calls 0, Python Trade Engine calls 0.
- `npm run build` passed.
- `python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control` passed: 16 tests OK.
- `scripts/check_project_status.ps1` passed; global git remains unavailable on PATH.

## 2026-06-28 ADR-0015 Stage 1 Dry-Run Bridge Implemented

Changes:
- Updated ADR-0015 status to `Accepted`.
- Added `backend/src/execution/CouncilExecutionBridge.ts`.
- Added `backend/src/execution/councilExecutionBridgeSelfTest.ts`.
- Added `EXECUTION_INTENT` event contract and validation in `core/src/events.ts` and `core/src/validation.ts`.
- Integrated Stage 1 bridge after `EXECUTION_CANDIDATE` publication in `backend/src/pipeline/DocumentaryEngine.ts`.
- Updated stream gateway subscriptions, frontend stream subscriptions, Zustand store, and Arbiter read-only card for dry-run audit status.
- Added `docs/council-execution-bridge-stage-1.md`.
- Updated `.env.example`, README, ADR index, event contracts, Project Memory, CHANGELOG, and HANDOFF.
- Installed project-local portable Node.js v20.20.2 / npm 10.8.2 under `.tools/`.
- Installed npm dependencies and generated `package-lock.json`.

Reason:
- User explicitly accepted ADR-0015 and requested Stage 1 dry-run bridge implementation plus Node/npm installation and validation.

Impact:
- Eligible shadow `EXECUTION_CANDIDATE` events can now produce auditable `EXECUTION_INTENT` dry-run records when the bridge is explicitly enabled.
- Stage 1 still cannot execute orders.
- `EXECUTION_INTENT` is fixed to `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- No OKX order path, Python Trade Engine, `execution_allowed`, `sampling_mode`, or `simulated_trading` behavior was changed.
- Stage 2 simulated trading remains unauthorized.

Verification:
- `npm install` completed after temporarily adding the project-local portable Node directory to PATH for that command.
- `npm run typecheck` passed.
- `npm run selftest:council -w backend` passed.
- `npm run selftest:learning -w backend` passed.
- `npm run selftest:bridge -w backend` passed.
- `npm run replay:bridge -w backend` passed and generated `reports/council_execution/stage1_replay_2026-06-28T12-46-33-010Z/verification-summary.md`.
- `npm run build` passed.
- Static safety scan found no OKX or Python Trade Engine calls in the new bridge path.
- `npm install` reports 2 audit findings; no force update was applied.

## 2026-06-28 ADR-0015 Council To Execution Bridge Proposed

Changes:
- Added `docs/adr/0015-council-to-execution-bridge.md` with status `Proposed`.
- Added `docs/council-execution-bridge-verification.md`.
- Added `docs/council-execution-rollback-plan.md`.
- Updated `docs/adr/README.md`.
- Updated Project Memory current status, next task, decisions, and rules.

Reason:
- User confirmed intent to connect V4.2 Council output to real execution layer, but requested ADR, validation evidence, and rollback plan.

Impact:
- No execution code was changed.
- No OKX order path was changed.
- No Python Trade Engine behavior was changed.
- V4.2 remains shadow-only until ADR-0015 is explicitly accepted.

## 2026-06-28 AI Trader Documentary OS V4.2 Multi-Agent Strategy Council

Changes:
- Accepted ADR-0014: Multi-Agent Strategy Council V4.2.
- Added `backend/src/agents/` with runtime isolation, sandbox timeout, registry, policies, council engines, agent memory, agent performance, schemas, and a council self-test.
- Added internal council agents: ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, ChiefArbiter.
- Extended `core/src/events.ts` and `core/src/validation.ts` with V4.2 agent/council/risk/arbiter events.
- Integrated council events into `backend/src/pipeline/DocumentaryEngine.ts` after existing Decision Engine output and before V4.1 outcome/learning continuation.
- Added stream gateway support for `agents`, `council`, and `risk` channels, replay filtering, and heartbeat.
- Added frontend read-only council UI under `frontend/src/components/agents/` and extended Zustand store.
- Added V4.2 docs for council architecture, event contracts, risk veto, arbiter rules, frontend agent UI, and testing strategy.

Reason:
- User requested V4.2 Multi-Agent Strategy Council so the AI trader can show internal personalities, disagreement, debate, voting, veto, arbiter decisions, and learning over time.

Impact:
- V4.2 provides a real-time documentary observation layer for internal strategy voices.
- All council decisions remain shadow-only.
- `EXECUTION_CANDIDATE` is an auditable blocked candidate, not live execution permission.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not modified.

Verification:
- Root and backend package JSON parse successfully.
- Static event coverage scan confirms V4.2 event types are wired across core/backend/gateway/frontend/docs.
- Static safety scan found no OKX/order execution calls in V4.2 agent/UI files and no approved live execution flags.
- Background Python sampling strategy remains running: supervisor PID `27436`, strategy PID `14704`, `degraded=false`.
- Node.js/npm are not available in this shell, so TypeScript typecheck/build/dev/selftest could not be executed locally.

## 2026-06-28 AI Trader Documentary OS V4.1 Learning + Evolution Loop

Changes:
- Accepted ADR-0013: Learning And Evolution Loop V4.1.
- Added backend learning modules: Experience Collector, Outcome Simulator, Reward Function, Strategy Evolution Engine, Learning Loop Engine, and a learning self-test entry.
- Extended event contracts with `OUTCOME_EVENT`, `LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, and `PROMOTION_GATE_EVENT`.
- Updated `DocumentaryEngine` pipeline to run outcome, counterfactual, reward, learning update, strategy versioning, promotion gate, and memory writes in closed-loop order.
- Added decaying shadow `memoryInfluence` feedback into V4 observation simulation only.
- Fixed V4 mind-state risk score threshold handling from 0-1 clamping to 0-100 clamping.
- Added frontend Learning Audit, Strategy Evolution Tree, and Failure Replay panels.
- Updated gateway/frontend event subscriptions and Zustand store.
- Updated V4 docs, event contracts, README, Project Memory architecture, API map, rules, decisions, handoff, and session summary.

Reason:
- User requested the critical Learning + Evolution Loop to upgrade V4 from static simulation into adaptive intelligence.
- Constitution requires learning and optimization to be explainable, traceable, shadow-safe, and manually approved before execution.

Impact:
- V4.1 can now collect trajectories, compute deterministic rewards, generate parameter drift, create shadow strategy versions, write learning memories, and visualize learning in the frontend.
- V4.1 remains independent from the existing Python strategy runtime.
- No existing Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading` behavior was modified.

Verification:
- JSON package files parse successfully.
- Static event coverage scan confirms V4.1 event types are wired across core/backend/gateway/frontend/docs.
- `node`, `npm`, and `git` are not available in the current shell, so TypeScript typecheck/build/dev/selftest could not be executed locally.


## 2026-06-28 AI Trader Documentary OS V4 Monorepo Hardening

修改内容:
- Routed `stream-gateway` ingestion through shared `EventBus`.
- Changed `core`, `backend`, and `stream-gateway` package/module output to CommonJS for stable `node dist/index.js` runtime behavior after build.
- Updated root `typecheck` script to build `core` before dependent workspace checks.
- Added V4 recovery notes to `project_memory/README.md`.
- Added V4 architecture supplement to `project_memory/ARCHITECTURE.md`.
- Added V4 Stream Gateway API contract to `project_memory/API_MAP.md`.

原因:
- Ensure the V4 monorepo has no orphan event backbone, fewer Node module-resolution risks, and enough Project Memory context for a new AI to resume safely.

影响:
- Standard install/build flow is more robust once Node.js/npm are installed.
- V4 remains observation/simulation-only.
- Existing Python strategy runtime and order execution path were not changed.

验证:
- All package and tsconfig JSON files parse successfully.
- Static scan found no mojibake markers in new TS/TSX source files.
- `node` and `npm` are not available in this shell, so TypeScript compile/build/dev could not be executed here.
- Background simulated sampling strategy remains running with supervisor PID `27436` and strategy PID `14704`.

## 2026-06-28 AI Trader Documentary OS V4 Monorepo Scaffold

修改内容:
- Added root npm workspace config.
- Added `/core` shared event contracts, validation, event bus, and deterministic mind state machine.
- Added `/backend` with market simulator, perception engine, mind state service, decision engine, narrative engine, memory system, counterfactual engine, and full pipeline.
- Added `/stream-gateway` with HTTP event ingestion, WebSocket subscriptions, replay buffer, backpressure safety, reconnect support, and unknown event fallback.
- Added `/frontend` React + TypeScript app with Zustand store and stream-driven Mission Control shell.
- Added V4 docs and ADR-0012.

原因:
- User requested a full runnable monorepo scaffold for AI Trader Documentary Operating System V4 based on the previously generated architecture.

影响:
- V4 now has an independent event-driven scaffold with a complete pipeline from market simulation to frontend rendering.
- Existing Python strategy runtime, simulated sampling process, Trade Engine, and Mission Control desktop process were not modified.
- V4 decisions remain observation/simulation only and are not execution permission.

验证:
- JSON configs parse successfully.
- Static file scan completed for the new TS/TSX files.
- Node.js/npm are not available in this shell, so npm install/build/dev could not be executed locally.

## 2026-06-28 Regime Intelligence Layer v1 Rule-Based Refinement

修改内容:
- Added `src/regime/regime_utils.py`.
- Updated `src/regime/regime_features.py` to keep regime feature extraction current/historical only.
- Rebuilt `src/regime/regime_classifier.py` to match the requested Regime v1 rule set and exact labels.
- Rebuilt `src/regime/regime_reporter.py` to generate enriched CSV, `regime_samples.jsonl`, and Markdown/JSON reports with required distributions.
- Expanded `tests/test_regime_intelligence.py` with leakage isolation, exact rule checks, report/schema checks, and 10000-sample stability.
- Ran `scripts/run_regime_classifier.py` against the current training dataset.

原因:
- User requested the first core V4.0 module: Regime Intelligence Layer v1 (Rule-Based), focused on stable, explainable market regime labels for later strategy evaluation and evolution.

影响:
- `策略交易日志/training_dataset.csv` now has stable regime fields.
- `策略交易日志/regime_samples.jsonl` and `策略交易日志/regime_report.md/json` are generated from the batch classifier.
- Latest report shows 459 rows, 100% regime coverage, 0% unknown, and 0 classifier exceptions.
- The module remains labeling-only and does not affect Trade Engine, execution, live/demo mode, `execution_allowed`, `sampling_mode`, or `simulated_trading`.

验证:
- Py compile passed for regime modules, script, and tests.
- 32 related unittest tests passed.
- Current dataset classifier run passed.

## 2026-06-28 V4.0-AC Regime-Guided Evolution Engine

修改内容:
- Accepted ADR-0011.
- Added Regime Intelligence modules under `src/regime/`.
- Added Evolution Engine modules under `src/evolution/`.
- Added base strategy genomes under `strategy_genomes/`.
- Added V4.0-AC scripts:
  - `scripts/run_regime_classifier.py`
  - `scripts/run_evolution_cycle.py`
  - `scripts/analyze_evolution_results.py`
- Expanded dataset schema with regime fields.
- Extended Trade Engine safety assertions for `evolution_backtest`, `mutated_genome`, and candidate genome checks.
- Added V4.0-AC config args/runtime state fields.
- Added tests for regime, evolution, and safety boundaries.

原因:
- User accepted ADR-0011 and requested implementation of V4.0-AC.
- Goal is market regime recognition plus strategy genome evolution experiment lab, not increased trade frequency.

影响:
- V4.0-AC is now available as local shadow/backtest/candidate-only research tooling.
- Generated reports under `策略交易日志/`.
- Current promotion candidate count is 0 due to insufficient filled labels and conservative promotion gate.
- No order execution path, live/demo mode, or Trade Engine threshold was relaxed.

验证:
- 29 related unittest tests passed.
- Regime classifier, evolution cycle, and evolution analysis scripts ran successfully.

## 2026-06-28 ADR-0011 Proposed: Regime-Guided Evolution Engine

修改内容:
- Added `docs/adr/0011-regime-guided-evolution-engine.md`.
- Updated `docs/adr/README.md` with ADR-0011 index addendum.
- Updated `project_memory/CURRENT_STATUS.md` and `project_memory/NEXT_TASK.md`.

原因:
- User requested V4.0-AC, which is a major architecture, learning, data schema, and risk-boundary change.
- Constitution requires design and confirmation before implementation.

影响:
- V4.0-AC implementation is blocked until the user accepts ADR-0011.
- No strategy code, runtime process, order path, or Trade Engine threshold was changed.

## 2026-06-28 Sampling Mode Data Quality Optimization

修改内容:
- Extended ADR-0010 sampling architecture with dedup, regime buckets, structured block reasons, expanded dataset schema, and budget counters.
- Added `src/dataset/future_return_labeler.py`.
- Added `scripts/analyze_sampling_dataset.py`.
- Added Trade Engine fail-closed safety assertions before order execution.
- Added argparse config for future labeling, label horizons, dedup window, per-bucket hourly cap, structured block reasons, and dataset report.
- Added/updated tests for sampling architecture, Dual Core integration, labeler, and report generation.
- Generated current sampling dataset reports under `策略交易日志/`.

原因:
- Improve shadow/sampling dataset quality for future AI training without increasing real/demo order frequency.
- Preserve Trade Engine strict thresholds and prevent shadow/sampling signals from polluting execution.

影响:
- `training_dataset.csv` now has expanded fields for branch/type/target, bucket metadata, block reasons, future labels, MFE/MAE, and label status.
- `runtime/dual_core_sampling_budget.json` can track dedup and bucket-limit skips.
- New code requires a simulated strategy restart before it affects the running sampling process.
- No live trading switch. No relaxation of `trade-cointegration-score=0.7`, real entry zscore, real cost coverage, loss stops, API cooldown, or order execution path.

验证:
- `python -m py_compile ...` passed for changed modules and tests.
- `python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_future_return_labeler tests.test_sampling_dataset_report tests.test_mission_control` passed: 20 tests OK.
- `python scripts\analyze_sampling_dataset.py` passed.
- `python src\dataset\future_return_labeler.py --dataset-path runtime\missing_labeler_test.csv --shadow-samples-path runtime\missing_shadow_test.jsonl` passed.
- `scripts\check_project_status.ps1` passed; git remains unavailable on PATH.

## 2026-06-28 ADR-0010 模拟盘采样策略重启

修改内容：

- 按用户确认重启 Dual Core V3.1 模拟盘 sampling strategy。
- 停止旧 supervisor PID 8512 和旧 strategy PID 6180。
- 使用同样临时采样参数启动新 supervisor / strategy：
  - `--sampling-min-entry-z 0.56`
  - `--sampling-max-entry-z 0.84`
  - `--cost-coverage-multiple 0.35`
- 新 supervisor PID 27436。
- 新 strategy PID 14704。
- 未重启 Mission Control，未切换实盘。

原因：

- ADR-0010 代码已实现，但旧 strategy 进程仍是实现前启动的旧代码；必须重启模拟盘采样策略后，Trade / Sampling / Shadow / Dataset 四层架构才会进入运行态。

影响：

- `runtime/strategy_runtime_state.json` 已显示新启动时间 `2026-06-28T16:32:39`。
- runtime 已出现 `trade_cointegration_score=0.7`、`daily_sample_budget=200`、`shadow_samples_path`、`dataset_path`。
- `events.jsonl` 已出现 `shadow_trade_sample_recorded`、`cointegration_score`、`layer_route`、`execution_allowed=false`、`trend_detected`、`trend_confirmed`。
- `策略交易日志/shadow_samples.jsonl` 已开始写入 shadow 样本。
- `策略交易日志/training_dataset.csv` 已开始写入训练数据行。
- shadow 样本保持 `execution_allowed=false`，未触发真实交易。

验证：

- 进程确认：supervisor PID 27436，strategy PID 14704。
- runtime 确认：`running`、`degraded=false`、`simulated_trading=true`、`sampling_mode=true`。
- 日志确认：`shadow_trade_sample_recorded` 已出现。
- 文件确认：`shadow_samples.jsonl` 和 `training_dataset.csv` 已开始写入。

## 2026-06-28 ADR-0010 采样架构实现

修改内容：

- 将 `docs/adr/0010-sampling-shadow-dataset-architecture.md` 状态从 Proposed 更新为 Accepted。
- 新增根目录 `README.md`，作为新会话入口。
- 新增 `src/trading_system/live/sampling_architecture.py`：
  - Trade Engine：严格执行层。
  - Sampling Engine：高召回采样层。
  - Shadow Trade Engine：只记录，不下单。
  - Dataset Builder：统一训练数据输出。
- 修改 `scripts/run_dual_core_arbitrage_evolver_v3.py`：
  - Engle-Granger p-value 改为连续 `cointegration_score=max(0, 1 - p_value / 0.2)`。
  - `score > 0.7` 才允许进入严格执行层。
  - `0.3 < score <= 0.7` 进入 shadow / sampling 记录。
  - near-miss Z 值、borderline 协整分和趋势未确认信号写入 shadow sample。
  - 趋势分支拆为 detection 和 confirmation；未确认趋势只记录 shadow trend。
  - 新增每日采样预算参数和输出路径。
- 新增测试：
  - `tests/test_sampling_architecture.py`
  - `tests/test_dual_core_sampling_integration.py`
- 更新 Architecture、API_MAP、AGENTS、Knowledge Base、Project Memory、Handoff 和 session summary。

原因：

- 用户确认按 ADR-0010 重构，目标是提高市场采样密度和 AI 训练数据质量，同时保留原策略严格执行逻辑。

影响：

- 采样和真实执行被拆分，shadow sample 不允许触发真实交易。
- 训练数据输出新增 `策略交易日志/training_dataset.csv`。
- shadow 样本输出新增 `策略交易日志/shadow_samples.jsonl`，并固定 `execution_allowed=false`。
- 运行中的 Dual Core V3.1 PID 6180 未重启，当前新架构尚未进入运行态；需要下一步重启模拟盘策略。
- 未切换实盘，未绕过人工审批，未启动或停止任何当前交易进程。

验证：

- `python -m py_compile src/trading_system/live/sampling_architecture.py scripts/run_dual_core_arbitrage_evolver_v3.py tests/test_sampling_architecture.py tests/test_dual_core_sampling_integration.py src/trading_system/mission_control/data_reader.py` 通过。
- `python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control` 通过，13 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。

## 2026-06-28 ADR-0010 采样、影子交易与训练数据架构

修改内容：

- 新增 `docs/adr/0010-sampling-shadow-dataset-architecture.md`。
- 更新 `docs/adr/README.md` ADR 索引。
- 更新 Project Memory，记录该重构必须等待确认后再开发。

原因：

- 用户要求重构策略系统，将收益优化优先级下调，提升市场采样密度和 AI 训练数据质量，并保留严格执行层。
- 该请求涉及重大架构调整、交易流程、学习逻辑、风险逻辑和训练数据 schema，必须先新增 ADR。

影响：

- 当前代码尚未修改。
- 当前策略参数尚未修改。
- 当前运行进程未重启。
- 下一步需要用户确认“按 ADR-0010 开始实现”，然后才能进入代码重构。

验证：

- ADR 文件已创建。
- Project Memory 已同步下一步。

## 2026-06-28 策略开仓条件诊断

修改内容：

- 只读检查当前策略开仓条件是否过于苛刻。
- 读取 runtime state、当前进程启动参数、Dual Core V3.1 开仓条件代码和 `events.jsonl`。
- 统计自 14:43:33 重启以来的 93 次 stat_arb 扫描和 184 次 trend_enhancement 事件。
- 未修改策略代码、未修改参数、未重启策略。

原因：

- 用户询问当前策略开仓条件是否太苛刻，需要先用证据定位是哪一层门禁造成开仓少。

影响：

- 结论写入 Project Memory：当前 `entry_z=0.84` 已是放宽 30% 后参数，开仓少主要不是 Z 阈值，而是 Engle-Granger / cointegration 门禁和趋势分支确认条件。
- 后续若要增加模拟盘采样，应先设计采样专用门禁方案并等待人工确认。

验证 / 数据：

- stat_arb：93 次，开仓相关事件 0 次。
- `cointegration_filter_failed`：93/93。
- `engle_granger_failed`：93/93。
- Z 值通过：8/93。
- 成本覆盖通过：13/93。
- ADF 通过：93/93。
- Engle-Granger 通过：0/93，p-value 约 0.124-0.141，高于当前 `<0.05` 门槛。
- trend_enhancement：BTC 量能 93/93 未通过；ETH ADX 较强但 4H 变化幅度不足。

## 2026-06-28 Mission Control 流畅度检查与设置保存

修改内容：

- 按用户要求检查本次更新是否还有其他 bug。
- 跑 Mission Control 单元测试、py_compile、Project Memory 状态检查、进程检查和 OKX 网络实测。
- 发现一个启动体验问题：Mission Control 初次刷新时，如果账户 / 持仓私有接口较慢，公开行情价格也会延迟显示。
- 修复 `_refresh_live_cache()`：先刷新 OKX 公开行情并写入缓存，再刷新账户和持仓。
- 补充单元测试，覆盖“公开行情成功、私有账户接口失败时，行情缓存仍保留”的场景。
- 重启 Mission Control，新 PID 22612；未重启 supervisor PID 8512 或 strategy PID 6180。

原因：

- 用户要求保证 Mission Control 整体使用流畅度，并保存本次更新设置。

影响：

- Mission Control 打开或刷新时，标记价、OKX日涨跌、更新时间和秒级新鲜度更快可见。
- 私有账户 / 持仓 API 短暂变慢时，公开行情不会被一起拖住。
- 不影响策略逻辑，不切换实盘，不修改交易参数。

验证：

- `python -m unittest tests.test_mission_control` 通过，8 tests OK。
- `python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py src/trading_system/mission_control/app.py tests/test_mission_control.py` 通过。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过。
- OKX 网络实测确认 BTC/ETH 标记价、`OKX日涨跌`、更新时间和秒级新鲜度正常显示。

## 2026-06-28 OKX 日涨跌口径与 UI 单位修正

修改内容：

- 修正 Mission Control `OKX日涨跌` 计算口径。
- 旧口径优先使用 OKX ticker `sodUtc8`，会导致 BTC 页面显示约 `-0.16%` 时，Mission Control 可能显示约 `-1.06%`。
- 新口径优先使用 `sodUtc0`，fallback 为 `sodUtc8` / `open24h`。
- 最近观察和 AI 交易剧本中的价格类字段补充 `USDT`。
- AI Brain / 最近观察中的开仓、加仓名义金额、持仓金额和浮动盈亏显示 `USDT`。
- AI Brain / 最近观察中的预期收益率、成本率、费率、盘口、滑点、资金费率、4H 涨跌显示 `%`，避免把比例误写成 USDT。
- 补充 Mission Control 单元测试，覆盖 OKX 日涨跌优先级、heartbeat USDT 单位、双核策略日志单位和开仓名义金额。

原因：

- 用户指出 OKX 页面 BTC 今日涨跌约 `-0.16%`，而 UI 显示 `-1.06%`；需要与用户看到的 OKX 日涨跌口径保持一致。
- 用户要求最近观察和 AI 剧本单位更清楚，避免裸数字造成误解。

影响：

- Mission Control 展示层更接近 OKX 页面日涨跌口径。
- UI 单位更清晰：金额用 USDT，比例仍按真实含义显示 `%`。
- 不影响策略逻辑，不切换实盘，不修改 supervisor 或 strategy 进程。

验证：

- `python -m unittest tests.test_mission_control` 通过，7 tests OK。
- `python -m py_compile src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py tests/test_mission_control.py` 通过。

## 2026-06-28 清空模拟仓与持仓卡口径调整

修改内容：

- 按用户要求清空此前用于查看 UI 的 OKX 模拟盘观察仓。
- 使用 OKX 模拟盘 `close_position` 平掉：
  - ETH-USDT-SWAP long `0.06` 张。
  - BTC-USDT-SWAP long `0.02` 张。
- 只读确认 OKX 模拟盘 `open_positions=[]`。
- 调整 Mission Control 持仓卡：
  - 主字段不再用 `0.02` 这类合约张数显示持仓量。
  - 开仓时显示 `持仓金额`，即 USDT 名义金额。
  - 涨跌幅标签改为 `OKX日涨跌`。
  - 涨跌幅优先使用 OKX ticker `sodUtc8` 日开盘口径，fallback 为 `sodUtc0` / `open24h`。
  - 风险从文字等级补充为 `风险分`，范围 1-100 分。
- 只重启 Mission Control，新 PID 19844；未重启 supervisor PID 8512 或 strategy PID 6180。

原因：

- 用户看完观察仓后要求清空仓位，并要求持仓界面字段更贴近日常理解。

影响：

- OKX 模拟盘当前无观察仓。
- Mission Control 持仓卡更符合“白话、风险可理解”的 UI 原则。
- 不影响策略逻辑，不切换实盘，不修改策略参数。

验证：

- OKX 只读确认 `open_positions=[]`。
- `python -m unittest tests.test_mission_control` 通过，4 tests OK。
- `python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py tests/test_mission_control.py` 通过。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。

## 2026-06-28 OKX 模拟盘小额观察仓

修改内容：

- 按用户明确要求，为查看新版持仓界面，分别买入约 10 USDT 的 BTC 和 ETH。
- 确认 OKX client 当前为 `simulated_trading=true`。
- 首次尝试设置杠杆未带 `posSide`，OKX 返回 `51000 Parameter posSide error`，该错误发生在下单前，未创建仓位。
- 按账户双向持仓模式重试，使用 `posSide=long`。
- BTC-USDT-SWAP：1x isolated long，`0.02` 张，实际约 `12.01 USDT`。
- ETH-USDT-SWAP：1x isolated long，`0.06` 张，实际约 `9.41 USDT`。
- 开仓后 snapshot 二次刷新确认 2 个 active positions。
- 为让 UI 立即显示持仓，只重启 Mission Control，新 PID 6772；未重启 supervisor PID 8512 或 strategy PID 6180。

原因：

- 用户需要看到开仓状态下 V1 清晰版持仓卡的实际展示效果。

影响：

- OKX 模拟盘当前有两个小额观察仓。
- 这些仓位不是策略信号，不是实盘，不应作为策略效果结论。
- Mission Control 应显示新版持仓卡的开仓状态。

验证：

- OKX `get_positions(instType=SWAP)` 返回 BTC 和 ETH 两个 long 持仓。
- `MissionControlReader().snapshot()` 二次刷新确认 2 个 active positions。
- `python -m unittest tests.test_mission_control` 通过，3 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。

## 2026-06-28 Mission Control 新版持仓卡重启确认

修改内容：

- 排查用户反馈“重启后没看到新版持仓卡”。
- 确认原 Mission Control PID 26248 启动于 14:42:36，是持仓卡 redesign 前的旧进程。
- 停止旧 Mission Control PID 26248。
- 启动新版 Mission Control PID 24084，启动时间 15:14:50。
- 未重启 Dual Core supervisor PID 8512。
- 未重启 Dual Core V3.1 sampling strategy PID 6180。

原因：

- 用户看到的仍是旧 Mission Control 进程，新 UI 代码没有进入运行态。

影响：

- 新版持仓卡现在应在 Mission Control 新窗口中显示。
- 策略采样运行不受影响。
- 没有切换实盘，没有修改策略参数。

验证：

- `python -m unittest tests.test_mission_control` 通过，3 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。
- 进程检查确认 Mission Control PID 24084、supervisor PID 8512、strategy PID 6180 正在运行。

## 2026-06-28 Mission Control V1 清晰版持仓卡

修改内容：

- 更新 `knowledge/mission_control/positions.md`，明确 Positions Panel 是只读持仓风险说明卡，不是交易面板。
- 扩展 `PositionRisk` 数据模型，新增 24 小时涨跌幅、价格更新时间、数据新鲜度、强平距离、白话解释和数据来源字段。
- 扩展 Mission Control live market snapshot，读取 OKX ticker 和 mark price，用于展示标记价、24 小时涨跌幅和秒级更新时间。
- 重做 `PositionCards` 展示结构：
  - 空仓显示“无持仓”。
  - 开仓显示开仓均价、持仓量、浮动盈亏、预估强平价、强平距离、止盈止损价 / 规则。
  - AI 建议翻译成白话说明。
  - 显示数据来源，避免把本地记忆推断误认为实时持仓。
- 补充 Mission Control 单元测试，覆盖空仓价格、24 小时涨跌幅和白话解释字段。

原因：

- 用户要求重新设计监控持仓区，并确认采用 V1 清晰版持仓卡方案。

影响：

- Mission Control 持仓区更符合“观察中心 / 解释中心 / 风险中心”的定位。
- 不新增任何交易按钮。
- 不修改策略、不修改交易逻辑、不切换实盘。
- 当前 Mission Control 进程是在修改前启动的，需要人工确认重启后才能看到新版 UI。

验证：

- `python -m unittest tests.test_mission_control` 通过，3 tests OK。
- `python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py src/trading_system/mission_control/app.py tests/test_mission_control.py` 通过。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。

## 2026-06-28 临时放宽开仓门槛 30%

修改内容：

- 按用户确认执行“放宽开仓门槛 30%”。
- 通过临时运行参数重启模拟盘 sampling strategy，而不是修改默认策略参数。
- 当前启动参数为 `--sampling-min-entry-z 0.56`、`--sampling-max-entry-z 0.84`、`--cost-coverage-multiple 0.35`。
- 当前进程：Mission Control PID 26248；Dual Core supervisor PID 8512；Dual Core V3.1 sampling strategy PID 6180。
- 记录运行态验证结果：`strategy_runtime_state.json` 为 `running`、`degraded=false`、`loop_error_count=0`、`cost_coverage_multiple=0.35`。
- 记录 events 验证结果：`events.jsonl` 已出现 `entry_z=0.84`、`cost_coverage_multiple=0.35`、`edge_less_than_0.35x_cost`。

原因：

- 用户希望临时提高模拟盘采样成交机会，便于观察更多样本。

影响：

- 临时降低采样开仓门槛和成本覆盖要求，可能增加模拟盘采样频率。
- 不影响默认策略参数。
- 不切换实盘。
- 不绕过人工审批、shadow 参数或 Production 安全闸。

验证：

- `python -m unittest tests.test_mission_control` 通过，2 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。

## 2026-06-28 API / 交易异常分析与稳定性优化

修改内容：

- 分析 `events.jsonl`、runtime state、研究监控日志和巡检报告，区分真实 API 异常、交易执行异常和正常风控等待原因。
- 修复 Mission Control 异常中心统计逻辑，避免把 `engle_granger_failed`、`cointegration_filter_failed`、`z_not_extreme` 等正常等待原因误报为交易异常。
- 为 Dual Core V3.1 增加 API 降级冷却：订单簿、K 线、持仓、标记价格等 API 降级后短暂禁止新开仓 / 加仓候选。
- 为订单簿失败增加保守成本 fallback：使用更高滑点倍数和 `api_degraded` 成本惩罚，避免 API 抖动时低估交易成本。
- 补充 Knowledge Base 中 OKX API 和 Logs 的异常分类规则。
- 增加 Mission Control 单元测试，覆盖“风控等待原因不算异常”的场景。

原因：

- 用户反馈 API 异常和交易异常过多，需要分析根因并优化。

影响：

- Mission Control 的异常中心会更准确地区分真实异常和策略主动等待。
- 策略在订单簿 / API 抖动期间更保守，减少缓存或 fallback 成本导致的误判。
- 当前运行中的策略进程是在修改前启动的，新逻辑需要人工确认重启后才会生效。

验证：

- `python -m unittest tests.test_mission_control` 通过，2 tests OK。
- `python -m py_compile scripts/run_dual_core_arbitrage_evolver_v3.py src/trading_system/mission_control/data_reader.py tests/test_mission_control.py` 通过。
- `scripts/check_project_status.ps1` 通过。

## 2026-06-28 今日治理体系正式启用

修改内容：

- 用户确认 ADR 体系和 Architecture Blueprint。
- 用户确认今日新增的 Constitution、Project Memory、ADR、Architecture Blueprint、Knowledge Base、Handoff 与会话总结流程直接正式使用。
- 补齐 `docs/adr/0009-knowledge-base.md`，并更新 ADR 索引。
- 清理 TODO / Known Issues 中“后台进程未确认”的旧表述。

原因：

- 需要把今天建立的治理文档从“初版/等待确认”提升为正式项目规则。

影响：

- 后续新会话和开发必须直接执行这些规则，不再重复请求是否启用。
- 重大设计变化仍需新增 ADR 并等待人工批准。
- Knowledge Base 已正式成为项目唯一可信知识来源。

## 2026-06-28 Phase 4 确认与后台状态检查

修改内容：

- 用户确认 Project Knowledge Base 初版。
- 只读检查 Project Memory、Knowledge Base、runtime 状态、events 日志和相关后台进程。
- 确认 Mission Control、Dual Core supervisor、Dual Core V3.1 sampling strategy 正在运行。
- 更新 CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。

原因：

- Phase 4 完成后，需要按 Project Memory 流程记录确认结果，并确认下一步运行状态。

影响：

- 当前策略仍处于 OKX 模拟盘 sampling mode，不是实盘准入信号。
- 没有访问 OKX 网络/API，没有启动、停止或修改任何交易进程。
- 下一步应继续只读监控，发现异常先记录并等待人工确认。

## 2026-06-28 Phase 4 Project Knowledge Base

修改内容：

- 新增 `knowledge/` 项目知识库。
- 新增一级分类：market、exchange、strategy、risk、ai、architecture、agents、mission_control、database、backtest、statistics、python、deployment。
- 按统一模板创建首批知识文档。
- 新增 ADR-0009：Project Knowledge Base。
- 同步更新 README、ARCHITECTURE、RULES、DECISIONS、CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。

原因：

- 用户要求 Knowledge Base 成为项目唯一可信知识来源，任何 Agent、Prompt、AI 和开发必须优先引用。

影响：

- 任何 Agent 开发前必须先查询 Knowledge Base。
- 任何 Prompt 编写必须引用 Knowledge Base。
- 任何新概念必须先建立知识文档，再开发代码。

## 2026-06-28 Phase 3 ADR 架构决策记录

修改内容：

- 新增 `docs/adr/` 目录。
- 新增 `docs/adr/README.md` 和 `docs/adr/ADR_TEMPLATE.md`。
- 新增 ADR-0001 至 ADR-0008：
  - ADR-0001 项目定位。
  - ADR-0002 Mission Control。
  - ADR-0003 Multi-Agent。
  - ADR-0004 Project Memory。
  - ADR-0005 UI 设计原则。
  - ADR-0006 风险原则。
  - ADR-0007 学习原则。
  - ADR-0008 OKX API。
- 同步更新 README、ARCHITECTURE、RULES、DECISIONS、CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。

原因：

- 用户要求建立 Architecture Decision Records，永久记录重要设计决策。
- 未来任何重大设计变化必须先新增 ADR，等待确认，再开发。

影响：

- Accepted ADR 不得直接改写。
- 推翻旧决策必须新增 ADR。
- 新增/删除 Agent、修改数据库、UI 理念、交易流程、学习逻辑、风险逻辑等都必须新增 ADR。

## 2026-06-28 Phase 2 Architecture Blueprint

修改内容：

- 重写 `project_memory/ARCHITECTURE.md` 为完整系统架构蓝图。
- 新增根目录 `ARCHITECTURE.md`，作为架构入口并指向正式蓝图。
- 架构蓝图覆盖系统定位、整体架构图、Agent 架构、核心模块、数据流、目录结构、数据库设计、事件系统、生命周期、未来扩展、依赖关系和 AI 开发规则。
- 更新 README、CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。

原因：

- 用户要求建立 Phase 2 系统架构蓝图，让新 AI 在 10 分钟内理解系统。
- Constitution 要求重大开发先设计、再讨论、再开发。

影响：

- 以后任何架构、模块、策略、UI、数据库、Agent 边界相关开发必须先阅读 `project_memory/ARCHITECTURE.md`。
- 如果新功能违反架构，禁止直接开发，必须先提出架构修改方案并等待批准。

## 2026-06-28 Constitution 高风险红线优化

修改内容：

- 在 `CONSTITUTION.md` 新增第十三章：高风险违反点与防护机制。
# 2026-06-29 PySide Live WebSocket Stage 2B Event Cache Integration

修改内容：

- ADR-0017 已接受到 Stage 2B 范围。
- 在 `src/trading_system/mission_control/v4_events/types.py` 新增 `V4_LIVE_WS_EVENT` 和 `DEGRADED_CACHED` source labels。
- 在 `src/trading_system/mission_control/v4_events/event_cache.py` 新增 `V4LiveEventCache`。
- 新增 `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`。
- `ReadOnlyV4LiveWebSocketClient` 支持注入 cache，把 normalized live events 写入 cache。
- 新增 `tests/test_pyside_v4_live_event_cache.py`。
- 新增 `tests/test_pyside_v4_live_event_cache_bridge.py`。
- 新增 `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`。

安全边界：

- live WebSocket 默认关闭：`MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`。
- 本阶段未接 UI。
- 本阶段未接 `MissionControlViewModel`。
- EventCache diagnostics 已包含 source/type distribution、conflict、malformed、unknown、execution audit counters。
- Stage 1.5 `/replay` 和 `LOCAL_EVENT_FILE` fallback 未改变。
- 未新增 OKX、Python Trade Engine、POST `/events`、`/execute`、`/orders`、`/trade`、策略变更、学习推广或执行审批路径。

验证：

- `python -m unittest tests.test_pyside_v4_live_event_cache`：8 tests OK。
- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`：18 tests OK。
- `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_event_cache_bridge tests.test_pyside_v4_live_ws_client`：45 tests OK。
- `python -m unittest tests.test_pyside_v4_replay_adapter tests.test_mission_control`：20 tests OK。
- `python -m unittest discover -s tests`：120 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`：PASS，已知 `git` 不在 PATH。

# 2026-06-29 PySide Live WebSocket Stage 2A Client Skeleton

修改内容：

- ADR-0017 已接受，但仅限 Stage 2A。
- 新增 `src/trading_system/mission_control/v4_events/live_ws_types.py`。
- 新增 `src/trading_system/mission_control/v4_events/live_ws_policy.py`。
- 新增 `src/trading_system/mission_control/v4_events/live_ws_client.py`。
- 新增 `tests/test_pyside_v4_live_ws_client.py`。
- 新增 `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`。

安全边界：

- live WebSocket 默认关闭：`MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`。
- 本阶段未接 UI。
- 本阶段未接 `MissionControlViewModel`。
- 本阶段未接 `EventCache`。
- Stage 1.5 `/replay` 和 `LOCAL_EVENT_FILE` fallback 未改变。
- 禁止的 outbound 消息会被拒绝，包括 `ORDER`、`TRADE`、`EXECUTE`、`APPROVE`、`PROMOTE`、`MUTATE`、`LEARNING_UPDATE`、`STRATEGY_UPDATE`、`EXECUTION_CANDIDATE`、`EXECUTION_INTENT`。
- `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` inbound 只作为 audit-only event normalize。

验证：

- `python -m unittest tests.test_pyside_v4_live_ws_client`：19 tests OK。
- `python -m unittest tests.test_pyside_v4_replay_adapter`：12 tests OK。
- `python -m unittest tests.test_mission_control`：8 tests OK。
- `python -m unittest discover -s tests`：94 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`：PASS，已知 `git` 不在 PATH。

- 将 UI 交易化、Optimizer 越权、Agent 边界破坏、大改无设计、实盘安全闸、黑盒逻辑、文档缺失、数据不可追溯固化为永久红线。
- 更新 `scripts/check_project_status.ps1`，检查 `CONSTITUTION.md` 并输出 Constitution 自检提示。
- 同步更新 README、RULES、DECISIONS、CURRENT_STATUS、CHANGELOG、HANDOFF 和 session summary。

原因：

- 用户要求优化未来最容易违反 Constitution 的地方。
- 高风险点必须从聊天回答升级为项目永久规则。

影响：

- 后续开发前可以通过状态检查脚本看到 Constitution 自检提示。
- 与第十三章红线冲突的需求必须停止并等待人工确认。

## 2026-06-28 Constitution 建立

修改内容：

- 新增根目录 `CONSTITUTION.md`，作为项目最高优先级规则。
- 更新 `project_memory/README.md`、`RULES.md`、`DECISIONS.md`、`CURRENT_STATUS.md`、`NEXT_TASK.md`。
- 更新根目录 `HANDOFF.md` 与 `project_memory/HANDOFF.md`，要求新会话先读 Constitution。
- 更新本日 session summary。

原因：

- 用户要求建立项目宪法，确保任何 Agent、AI、未来版本和优化都不能违反长期使命、解释性、实盘保护、Agent 边界和文档原则。

影响：

- 未来开发前必须先做 Constitution 自检。
- 与 Constitution 冲突的开发必须停止并提示用户。
- 文档结束同步范围提升为 README、CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。

## 2026-06-28 UTF-8 控制台与状态检查修复

修改内容：

- 新增 `scripts/use_utf8_console.ps1`，用于把当前 PowerShell 会话切到 UTF-8。
- 新增 `scripts/check_project_status.ps1`，用于检查 Project Memory 文件、git 可用性和常见中文乱码标记。
- 确认根目录 `CHANGELOG.md`、dashboard、desktop、mission_control 目标文件在 UTF-8 输出下中文正常。
- 更新 README、CURRENT_STATUS、NEXT_TASK、KNOWN_ISSUES、TODO 和会话总结。

原因：

- 修复此前“中文乱码”和“git 不可用”两个问题的可诊断性。
- 让后续 Codex 实例有固定命令读取中文和检查状态。

影响：

- 后续遇到 PowerShell 中文乱码时，应先运行 `. .\scripts\use_utf8_console.ps1`。
- 后续开始开发可运行 `scripts/check_project_status.ps1` 做快速健康检查。
- `git` 仍需要外部安装或加入 PATH，本次未修改系统环境。

验证：

- `scripts/check_project_status.ps1` 通过，未发现常见乱码标记。
- `python -m unittest tests.test_mission_control tests.test_dashboard_backend` 通过，4 tests OK，退出码 0。
- `python -m unittest tests.test_desktop_client` 通过，2 tests OK，退出码 0。
- 三组测试混在同一个 Python 进程时曾出现 `OK` 但 `$LASTEXITCODE=-1073740791`，分开运行正常。
- `python -m pytest ...` 未成功，因为当前 Python 环境未安装 `pytest`。

## 2026-06-28 Memory System 初始建立

修改内容：

- 新建 `project_memory/` 永久记忆系统。
- 新建 `SESSION_SUMMARIES/` 会话总结目录。
- 新建 `project_memory/HANDOFF.md` 和根目录 `HANDOFF.md` 作为交接入口。
- 写入项目愿景、架构、路线图、当前状态、下一步、规则、决策、API、Agent、问题和提示词。

原因：

- 用户明确要求项目不再依赖聊天上下文作为长期记忆。
- 新 Codex 实例需要能在上下文完全丢失后，通过项目文件恢复目标、设计理念、进度和下一步。

影响：

- 以后每次开发开始必须先读 Project Memory。
- 以后每次开发结束必须更新状态、下一步、变更记录和会话总结。
- 项目长期记忆的权威来源变为 `project_memory/`。
# 2026-06-29 UI-1 Reference Alignment Deepening

- Deepened Mission Control UI-1 after reviewing the white/ice-blue reference image.
- Added clearer Python snapshot source chips to AI profile, vitals, and watchlist panels.
- Added explicit fallback-chart labeling so fallback waves are not mistaken for live market data.
- Shortened V4 learning and promotion-gate display text into Chinese read-only summaries.
- Extended UI polish tests for connecting/reconnecting/disconnected/stale/error states, promotion-gate audit wording, learning display-only wording, and additional forbidden execution phrases.
- Refreshed `reports/ui/mission_control_ui1_polish.png` and `reports/ui/mission_control_ui1_after.png`.
- Preserved read-only safety boundaries; no execution, approval, strategy mutation, learning promotion, OKX, Trade Engine, POST, or mutation path was added.
- SIM-2 was not stopped, restarted, modified, or cleaned up.
