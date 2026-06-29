# Handoff

## 2026-06-29 UI-2 Mission Control Readability Agent Switching

Current status:
- UI-2 completed as `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.
- Mission Control now has read-only AI dossier agent switching via `QComboBox#AgentSelector`.
- Supported agents: `TraderAgent`, `ConservativeGuardian`, `MomentumScout`, `ArbitrageSpecialist`, `ContrarianAnalyst`, `RiskSentinel`, `ChiefArbiter`.
- Right-side monitor density is reduced with tabs: 风险, 委员会, 反事实, 成长, 异常.
- Agent switching updates local display state only: dossier, vitals, narrative, council/risk emphasis, learning/memory context, and episode framing.
- Live WebSocket remains disabled by default: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- SIM-2 was not stopped, restarted, modified, cleaned up, or used as a screenshot source.

Created/updated:
- `src/trading_system/mission_control/agent_directory.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/theme.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_mission_control_ui2_readability.py`
- `tests/test_mission_control_agent_switching.py`
- `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`
- `reports/ui/mission_control_ui2_*.png`

Safety boundary:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide UI.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- Agent switching sends no network command and does not mutate backend strategy.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.
- fallback/replay/degraded/stale are not displayed as live.

Validation:
- `python -m unittest tests.test_mission_control_ui2_readability`: 3 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- Stage 1.5 / 2A / 2B / 2C / 2D and Mission Control regression tests passed.
- `python -m unittest discover -s tests`: 186 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- Stage 2D smoke runner was not rerun in this UI-2 pass to avoid possible SIM-2 interference.

Next:
- Future UI-3 can polish long payload summarization and responsive spacing.
- Future SIM-3 / Alpha-1 planning must preserve the read-only safety boundary.

## 2026-06-29 UI-1 Mission Control Information Hierarchy Polish

Current status:
- UI-1 completed as `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.
- Mission Control source labels are Chinese-first and visible in key panels.
- Internal source labels remain preserved for diagnostics/tests.
- The UI-1 pass was deepened against the white/ice-blue reference image.
- AI profile, vitals, watchlist, market fallback chart, learning audit, and promotion-gate display now have clearer source/read-only cues.
- Live WebSocket remains disabled by default: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- This was a UI information hierarchy and visual density pass only.
- SIM-2 was not stopped, restarted, modified, or cleaned up by this work.

Created/updated:
- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `tests/test_mission_control_ui_polish.py`
- `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`
- `reports/ui/mission_control_ui1_polish.png`
- `reports/ui/mission_control_ui1_before.png`
- `reports/ui/mission_control_ui1_after.png`

Safety boundary:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide UI.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.
- fallback/replay/degraded are not displayed as live.

Validation:
- `python -m unittest tests.test_mission_control_ui_polish`: 9 tests OK.
- `python -m unittest discover -s tests`: 179 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- Stage 2D smoke runner was not rerun in this UI-1 pass to avoid any chance of interfering with running SIM-2.

Next:
- Future UI-2 may polish payload-level Chinese copy and long-text wrapping.
- Future SIM-3 / Stage 2E planning must preserve the read-only safety boundary.

## 2026-06-29 Stage 2D PySide Live Reliability Hardening

Current status:
- Stage 2D completed as `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`.
- Live WebSocket remains disabled by default: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- When explicitly enabled, the read-only live observation path now has heartbeat, stale detection, reconnect/backoff with jitter, degraded fallback labeling, and safe shutdown.

Created/updated:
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

Safety boundary:
- No OKX calls from PySide live overlay.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- No execution, approval, strategy mutation, or learning promotion controls.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.
- Stage 1.5 replay fallback remains available.

Validation:
- Stage 1.5, Stage 2A, Stage 2B, Stage 2C, Stage 2D unit tests, Mission Control tests, full discovery, project status, and Stage 2D safe smoke passed.
- `python -m unittest discover -s tests`: 170 tests OK.
- `scripts/check_project_status.ps1`: PASS with known global git PATH notice.
- `scripts/run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS; gateway restart full smoke is deferred unless run with `-RestartGateway`.

Next:
- Future SIM-2 / Stage 2E work should remain read-only unless a separate ADR and explicit approval changes the boundary.
- Do not add execution controls or mutation paths.

## 2026-06-29 Stage 2C PySide Live ViewModel UI Overlay

Current status:
- Stage 2C completed as `ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY`.
- Live WebSocket remains disabled by default: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- When explicitly enabled, Mission Control can display read-only `V4_LIVE_WS_EVENT` overlay data from the live/replay merged EventCache.

Created/updated:
- `src/trading_system/mission_control/v4_events/live_observation_session.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_pyside_v4_live_view_model_overlay.py`
- `tests/test_pyside_v4_live_ui_integration.py`
- `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`

Safety boundary:
- No OKX calls from PySide live overlay.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- No execution, approval, strategy mutation, or learning promotion controls.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` display as audit-only.
- Stage 1.5 replay fallback remains available when live is disabled.

Validation:
- Stage 2A, Stage 2B, Stage 2C, Stage 1.5, Mission Control, full unittest discovery, and project status checks passed.
- `python -m unittest discover -s tests`: 138 tests OK.
- `scripts/check_project_status.ps1`: PASS with known global git PATH notice.

Next:
- Stage 2D should handle reconnect/backoff/degraded hardening before treating live UI observation as operationally robust.
- Keep all future work read-only unless a separate ADR and explicit user approval says otherwise.

## 2026-06-29 ADR-0017 PySide Live WebSocket Read-Only Observer

Current status:
- ADR-only stage completed.
- ADR-0017 status: `Proposed`.
- No Stage 2 implementation has started.

Created:
- `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
- `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`

Inspection result:
- Stage 1.5 replay path remains GET `/replay` + local audit fallback.
- Gateway `/ws` supports `SUBSCRIBE`, `REPLAY`, and `PING`.
- Gateway channel mapping includes `agents`, `council`, `risk`, `decision`, `learning`, `memory`, `market`, and `mind`.
- `PySide6.QtWebSockets.QWebSocket` is available in the current environment.
- `QThread`, `QTimer`, `Signal`, and `Slot` are available.

Recommended future implementation:
- Use Qt native `QWebSocket` first.
- Use `QThread` worker only as fallback if QtWebSockets is unavailable in a target runtime.
- Start with Stage 2A only after user acceptance: connect `/ws`, subscribe read-only channels, record status, do not connect UI.

Safety boundary:
- No live WebSocket client was implemented.
- No PySide runtime behavior changed.
- No `MissionControlViewModel` merge logic changed.
- No strategy code changed.
- No OKX code changed.
- No Python Trade Engine code changed.
- No POST `/events`.
- No `/execute`, `/orders`, or `/trade`.
- No UI execution approval path.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.

Next:
- Wait for explicit user acceptance of ADR-0017 before implementation.
- If accepted, implement Stage 2A only.

## 2026-06-28 Mission Control Framework Proportion Refinement

User feedback:
- The AI observation terminal still did not match the original reference UI proportions closely enough.
- Many areas were still hard to see in full screen.

Current result:
- The real PySide Mission Control frame has been refined again and restarted.
- Current Mission Control PID: `28408`.
- Dual Core supervisor PID `27436` and sampling strategy PID `14704` were not stopped or restarted.

What changed:
- `src/trading_system/mission_control/control_room.py`
  - Added responsive layout sizing based on actual window width/height.
  - Rebalanced left, center, and right columns toward the original white-blue reference image.
  - Reworked AI self-narrative into a horizontal quote / next-action / recap layout.
  - Added `NowPlayingEpisodePanel` to fill the left-column bottom area using existing episode data.
- `runtime/capture_mission_control_layout.py`
  - Updated the output path to the latest layout screenshot.
- Documentation and Project Memory were updated.

Visual evidence:
- `reports/ui/mission_control_v4_layout_pass_5.png`
- `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py`: pass.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Safety:
- UI-only layout refinement.
- No trading controls were added.
- No OKX order path, Python Trade Engine, strategy execution, learning promotion, V4 replay adapter safety behavior, or ADR-0015 dry-run bridge boundary was changed.

Next:
- User should visually inspect PID `28408`.
- If still too cramped, tune panel heights/responsive breakpoints only.
- Keep Mission Control observation-only.

## 2026-06-28 Mission Control Layout Proportion Pass

User requested the current AI observation terminal proportions be moved closer to the original reference image because too many areas were not visible even in full screen.

What changed:
- Updated `src/trading_system/mission_control/control_room.py`.
- Updated `src/trading_system/mission_control/theme.py`.
- Updated `src/trading_system/mission_control/app.py`.
- App now launches maximized by default.
- Layout now follows:
  - top status bar
  - fixed left column: AI profile, vitals, current holding, watchlist
  - center documentary stage: AI narrative, decision timeline, market cognition map, episode replay
  - fixed right audit stack: risk, behavior, exceptions, learning, counterfactual, council
- Episode replay moved from root bottom into center stage.
- Vitals moved out of profile into an independent panel.
- Right side is compact fixed-height instead of scroll-first.
- Text bars fixed by making QLabel backgrounds transparent.

Evidence:
- Screenshot: `reports/ui/mission_control_v4_layout_pass_2.png`.
- Refreshed Mission Control PID: `28004`.

Validation:
- `python -m py_compile src\trading_system\mission_control\app.py src\trading_system\mission_control\control_room.py src\trading_system\mission_control\theme.py`: pass.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 OK.
- `scripts/check_project_status.ps1`: PASS, with known global git PATH notice.

Safety:
- UI-only layout pass.
- No trade buttons.
- No OKX order path.
- No Python Trade Engine.
- No strategy execution change.
- No V4 adapter safety change.

## 2026-06-28 PySide V4 Replay E2E Acceptance

Stage 1.5 for PySide Read-Only V4 Replay has passed.

What changed:
- Added `scripts/run_pyside_v4_replay_e2e.ps1`.
- Added `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`.
- `ReplayClient` accepts `MISSION_CONTROL_V4_REPLAY_URL` or derives `/replay` from `V4_GATEWAY_URL`.
- V4 replay normalization dedupes events and maps unknown event types to `UNKNOWN_EVENT`.
- V4 cache stores deduped overlays.
- PySide Council / Counterfactual / Episode overlay text now exposes richer V4 replay evidence:
  - agent proposals
  - agent critiques
  - council vote
  - conflict score
  - risk veto
  - arbiter final action
  - winning agents
  - dissenting agents
  - actual counterfactual action
  - audit-only execution candidate / intent status

Successful acceptance report:
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`

Key evidence:
- Real replay URL during test: `http://127.0.0.1:29830/replay`.
- Replay returned 1200 events.
- Event types included `MARKET_TICK`, `PERCEPTION_UPDATE`, `MIND_STATE_UPDATE`, `DECISION_EVENT`, `AGENT_PROPOSAL`, `AGENT_CRITIQUE`, `COUNCIL_CONFLICT_UPDATE`, `COUNCIL_VOTE`, `RISK_VETO`, `ARBITER_DECISION`, `COUNTERFACTUAL_EVENT`, `LEARNING_UPDATE`, `MEMORY_WRITE`, `AGENT_MEMORY_WRITE`, `AGENT_LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, and `EXECUTION_CANDIDATE`.
- Positive PySide offscreen validation showed source label `V4_REPLAY_EVENT`.
- Fallback PySide offscreen validation did not crash and showed `LOCAL_EVENT_FILE`, not fake replay.

Important nuance:
- The temporary backend naturally produced council, arbiter, counterfactual, learning, memory, and risk events.
- Because the short run did not naturally produce an execution candidate quickly enough, the acceptance runner transparently injected one audit-only `EXECUTION_CANDIDATE` seed into the gateway to validate display/safety behavior.
- That seed was recorded in the report as `seeded_execution_audit_event=True`.
- PySide did not emit it and still only used replay reads.

Validation:
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30`: PASS.
- `python -m unittest discover -s tests`: 75 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Safety boundary:
- PySide remains read-only / replay-only.
- No PySide WebSocket subscription was implemented.
- No UI command path was added.
- No PySide POST `/events`.
- No PySide calls to `/execute`, `/orders`, `/trade`.
- No OKX call from the V4 adapter.
- No Python Trade Engine call.
- No strategy mutation or learning promotion.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are displayed only as audit data.

Next safe task:
- Visual inspect the desktop Mission Control V4 source labels and documentary panels.
- If live V4 WebSocket observation is desired, create and accept a new Stage 2 ADR first.

## 2026-06-28 Mission Control Single Window Fix

User reported that opening Mission Control produced many small windows that could not be closed.

Finding:
- The active desktop shortcut was already correct:
  - `C:\Users\Administrator\Desktop\Mission Control.lnk`
  - `pythonw.exe -B scripts\run_mission_control.py`
  - working directory `E:\ai软件\量化研究`
- The old desktop terminal was not the cause.
- Offscreen Qt inspection showed many orphan top-level `QLabel#SmallText` widgets.
- Some of those orphan labels became visible on refresh and appeared as small `pythonw` windows.

Fix:
- Updated `src/trading_system/mission_control/control_room.py`.
- `MetricCard.caption` is now always added to the card layout.
- Empty captions are hidden with `setVisible(False)` instead of being left outside the layout.
- Added `tests.test_desktop_client.DesktopClientCompatibilityTest.test_mission_control_shows_only_one_visible_top_level_window`.

Runtime:
- Restarted only Mission Control.
- Current Mission Control PID: `15336`.
- Current Dual Core supervisor PID remains `27436`.
- Current Dual Core strategy PID remains `14704`.

Validation:
- Offscreen Qt top-level widget check: only `MissionControlWindow` visible.
- Real Windows enumeration for PID `15336`: `VISIBLE_COUNT=1`.
- `python -m py_compile src\trading_system\mission_control\control_room.py src\trading_system\mission_control\window.py`: pass.
- `python -m unittest tests.test_desktop_client`: 3 OK.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter`: 12 OK.
- `python -m unittest discover -s tests`: 67 OK.
- `scripts/check_project_status.ps1`: pass, with known notice that global `git` is not on PATH.

Safety:
- No strategy code changed.
- No OKX path changed.
- No Trade Engine behavior changed.
- No UI trade buttons added.
- No supervisor or strategy restart.

## 2026-06-28 Legacy Desktop Terminal Removed

The project now keeps only the new white-blue Mission Control desktop terminal.

What changed:
- Removed old runnable desktop terminal services and data models:
  - `src/trading_system/desktop/services/`
  - `src/trading_system/desktop/models.py`
- Kept `src/trading_system/desktop/` only as a compatibility namespace.
- `scripts/run_desktop_client.py` forwards to `trading_system.mission_control.app.main`.
- `src/trading_system/desktop/windows/main_window.py` aliases `MissionControlWindow`.
- Shared candle data is now in `src/trading_system/shared/market_data.py`.
- Former non-UI helpers are now under `src/trading_system/live/`.

Directory rule:
- Active project root is `E:\ai软件\量化研究`.
- `E:\ai\策略软件` is backup-only historical material.
- Do not write new output into `E:\ai\策略软件`.
- Do not use `E:\ai\策略软件` as a startup path.

Desktop shortcut:
- Only `C:\Users\Administrator\Desktop\Mission Control.lnk` should remain for this project.
- It uses `pythonw.exe -B scripts\run_mission_control.py`.
- Its working directory is `E:\ai软件\量化研究`.
- The old desktop shortcut named `策略软件.lnk` has been deleted.

Validation:
- `python -m py_compile ...` passed for launchers and migrated modules.
- `python -m unittest tests.test_desktop_client tests.test_mission_control tests.test_pyside_v4_replay_adapter tests.test_okx_ws_market_data tests.test_health_monitor` passed: 18 OK.
- Offscreen legacy `MainWindow` mount prints `MissionControlPage` / `MissionControlRoot`.
- Desktop shortcut inventory confirms only `Mission Control.lnk` points to this project.

Safety:
- No trade buttons.
- No OKX order path change.
- No Python Trade Engine change.
- No strategy restart.
- Supervisor PID `27436` and strategy PID `14704` were left untouched.

## 2026-06-28 Mission Control Entry-Point Correction

User saw the old UI again.

Finding:
- Current Mission Control code was still correct.
- `window.py` imports `MissionControlPage`.
- Offscreen launch printed `MissionControlPage` / `MissionControlRoot`.
- The likely old UI came from a stale `scripts/run_desktop_client.py` path before it was changed to forward to Mission Control.

Fix:
- `scripts/run_desktop_client.py` now launches `trading_system.mission_control.app.main`.
- The old visible terminal UI path has been removed; there is no legacy UI mode.
- Fresh Mission Control started as PID `15704`.

Validation:
- Py compile passed.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter` passed: 12 tests OK.

## 2026-06-28 PySide Read-Only V4 Replay Adapter

Latest state:
- ADR-0016 is accepted.
- Stage 1 PySide read-only V4 replay overlay is implemented.
- The real desktop Mission Control remains Python + PySide6.
- Launch command remains `python scripts/run_mission_control.py`.

New files:
- `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`
- `src/trading_system/mission_control/v4_events/__init__.py`
- `src/trading_system/mission_control/v4_events/adapter.py`
- `src/trading_system/mission_control/v4_events/types.py`
- `src/trading_system/mission_control/v4_events/replay_client.py`
- `src/trading_system/mission_control/v4_events/normalizer.py`
- `src/trading_system/mission_control/v4_events/event_cache.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/v4_events/source_status.py`
- `tests/test_pyside_v4_replay_adapter.py`

Changed files:
- `src/trading_system/mission_control/window.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/data_reader.py`
- `docs/adr/README.md`
- README / CHANGELOG / Project Memory docs

Runtime behavior:
- PySide builds the existing Python snapshot first.
- Then it overlays V4 replay/audit data from gateway `GET /replay`.
- If gateway is unavailable or empty, it tries local Stage 1 audit files under `reports/council_execution/...`.
- If neither source is available, it displays degraded source status and keeps Python snapshot fallback.

Safety:
- No WebSocket subscription was added.
- No POST/write-back/client command path exists.
- The V4 adapter does not import OKX, Trade Engine, strategy mutation, or learning promotion code.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are displayed as audit-only.
- PySide Mission Control default OKX reads are disabled unless `MISSION_CONTROL_ALLOW_OKX_READS=1` is explicitly set.

Validation:
```powershell
python -m py_compile <changed Mission Control files>
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
python -m unittest discover -s tests
$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Resolve-Path 'src').Path; python -c "import sys; from PySide6.QtWidgets import QApplication; from trading_system.mission_control.window import MissionControlWindow; app=QApplication(sys.argv); w=MissionControlWindow(refresh_ms=60000); print(type(w.centralWidget()).__name__); print(w.page.council.status.value.text()); app.quit()"
```

Observed offscreen output:
- `MissionControlPage`
- `LOCAL_EVENT_FILE: Stage 1 audit replay`

Next safe task:
- Visual review the real desktop window.
- If live WebSocket observation is desired, draft a new ADR for Stage 2 first.

Do not do next:
- Do not connect PySide to live execution, simulated execution, OKX order paths, Python Trade Engine, learning promotion, strategy mutation, or `EXECUTION_CANDIDATE` approval.

## 2026-06-28 Engineering Baseline Stabilization

Current acceptance state:
- `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.
- Baseline validation is stable enough to proceed to ADR design for a PySide read-only V4 event adapter.

New tooling:
- `scripts/use_local_node.ps1`: enables project-local `.tools/node-v20.20.2-win-x64` for the current PowerShell session.
- `scripts/run_v4_smoke.ps1`: runs gateway/backend/frontend startup smoke with free ports, PID-tree recording, command-line-validated cleanup, and report output.

Latest evidence:
- Baseline report: `docs/acceptance/baseline-stabilization-2026-06-28.md`.
- Latest smoke report: `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`.
- Backup: `reports/backups/baseline-stabilization-20260628-215945`.

Validation passed:
```powershell
python -m unittest discover -s tests
. .\scripts\use_local_node.ps1 -Quiet; npm run typecheck
. .\scripts\use_local_node.ps1 -Quiet; npm run build
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_v4_smoke.ps1
$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Resolve-Path 'src').Path; python -c 'import sys; from PySide6.QtWidgets import QApplication; from trading_system.mission_control.window import MissionControlWindow; app=QApplication(sys.argv); w=MissionControlWindow(); print(type(w.centralWidget()).__name__); app.quit()'
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

Runtime state after validation:
- Mission Control PID `7880`.
- Dual Core supervisor PID `27436`.
- Dual Core strategy PID `14704`.
- No project Node/npm dev process remains after smoke cleanup.

Blocker:
- Global `git` is unavailable.
- `.git` is empty and `.git/HEAD` is missing.
- Do not claim `git status` or `git diff` evidence until repository metadata is repaired.

Next safe task:
- Draft ADR for PySide read-only V4 event adapter.
- Do not implement or start the adapter before ADR acceptance.

Do not do next:
- Do not add product features.
- Do not modify trading execution logic.
- Do not connect UI to live or simulated execution.
- Do not implement V5.
- Do not start the PySide WebSocket adapter yet.
- Do not change ADR-0015 Stage 1 from dry-run audit only.

## 2026-06-28 Mission Control V4 UI Implementation Pass

Latest UI state:
- The real desktop Mission Control app is Python + PySide6.
- Launch command: `python scripts/run_mission_control.py`.
- Main app entry: `src/trading_system/mission_control/app.py`.
- Main window: `src/trading_system/mission_control/window.py`.
- Default visible central widget: `MissionControlPage` from `src/trading_system/mission_control/control_room.py`.

New files:
- `src/trading_system/mission_control/control_room.py`: white-blue control room UI.
- `src/trading_system/mission_control/view_model.py`: centralized data mapping and fallback layer.
- `src/trading_system/mission_control/theme.py`: QSS theme tokens.

Current process state:
- Mission Control PID `7880`.
- Dual Core supervisor PID `27436`.
- Dual Core strategy PID `14704`.
- Strategy remains OKX simulated sampling mode.

Safety:
- This was a UI-only observation pass.
- No trading controls were added.
- No OKX order path was changed.
- No Python Trade Engine path was changed.
- No strategy parameters, `execution_allowed`, `sampling_mode`, or `simulated_trading` were changed.
- ADR-0015 remains Stage 1 dry-run audit only.

Verification:
```powershell
python -m py_compile src/trading_system/mission_control/app.py src/trading_system/mission_control/window.py src/trading_system/mission_control/view_model.py src/trading_system/mission_control/theme.py src/trading_system/mission_control/control_room.py
python -m unittest tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

Visual screenshot:
- `reports/ui/mission_control_v4_ui_pass.png`

Next:
- Visually inspect the real desktop window and adjust spacing/copy if needed.
- Keep Mission Control read-only and explanatory.
- Do not connect UI actions to trade execution.

## 2026-06-28 ADR-0015 Stage 2 Draft Reverted

Latest user clarification:
- Keep Stage 1 dry-run definition unchanged.
- Stage 1 remains audit only.
- Simulated orders are Stage 2.
- Live / production execution remains hard-blocked.

Current boundary:
- `CouncilExecutionBridge` supports only `disabled` and `dry_run`.
- `EXECUTION_INTENT` is the only Stage 1 bridge output.
- `SIMULATED_ORDER` is not a valid event type.
- `EXECUTION_INTENT` must stay `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- No OKX call is connected.
- No Python Trade Engine call is connected.
- No simulated order path is connected.
- Stage 2 requires separate explicit user confirmation after Stage 1 evidence and rollback drill.

Validation passed after the revert:
```powershell
npm run typecheck
npm run selftest:bridge -w backend
npm run selftest:council -w backend
npm run selftest:learning -w backend
npm run replay:bridge -w backend
npm run build
python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

Latest replay evidence:
- `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`
- PASS: simulated orders 0, OKX calls 0, Python Trade Engine calls 0.

## 2026-06-28 ADR-0015 Stage 1 Dry-Run Bridge Implemented

User explicitly accepted ADR-0015 and authorized Stage 1 dry-run bridge implementation.

Created / changed:
- `backend/src/execution/CouncilExecutionBridge.ts`
- `backend/src/execution/councilExecutionBridgeSelfTest.ts`
- `core/src/events.ts`
- `core/src/validation.ts`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `stream-gateway/src/config.ts`
- `stream-gateway/src/StreamGateway.ts`
- `frontend/src/stream/connectStream.ts`
- `frontend/src/store/missionStore.ts`
- `frontend/src/components/agents/ArbiterDecisionCard.tsx`
- `docs/council-execution-bridge-stage-1.md`
- `.env.example`
- `package-lock.json`

Current boundary:
- ADR-0015 is Accepted for Stage 1 dry run only.
- `EXECUTION_CANDIDATE` may be converted into `EXECUTION_INTENT` only when `COUNCIL_EXECUTION_BRIDGE_ENABLED=true` and `COUNCIL_EXECUTION_MODE=dry_run`.
- `EXECUTION_INTENT` is only an audit artifact.
- `EXECUTION_INTENT.execution_allowed=false` is mandatory.
- The bridge does not call OKX.
- The bridge does not call Python Trade Engine.
- Existing Python order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Stage 2 simulated trading is not authorized.

Validation passed:
```powershell
npm run typecheck
npm run selftest:council -w backend
npm run selftest:learning -w backend
npm run selftest:bridge -w backend
npm run replay:bridge -w backend
npm run build
```

Replay evidence:
- `reports/council_execution/stage1_replay_2026-06-28T12-46-33-010Z/verification-summary.md`
- Result: PASS, 10,000 synthetic candidates, veto bypass 0, duplicate execution 0, order-call allowed 0, OKX calls 0, Python Trade Engine calls 0.

Environment:
- Project-local portable Node.js v20.20.2 / npm 10.8.2 is under `.tools/`.
- `.tools/`, `node_modules/`, and `dist/` are ignored.
- `package-lock.json` was generated for dependency reproducibility.
- `npm install` reports 2 audit findings; no force fix was applied.

Next:
- Run Stage 1 replay evidence according to `docs/council-execution-bridge-verification.md`.
- Verify `reports/council_execution/dry_run_intents.jsonl` and `rejected_intents.jsonl`.
- Do not move to Stage 2 without explicit user approval after validation and rollback drill.

## 2026-06-28 ADR-0015 Council To Execution Bridge Proposed

User asked to connect V4.2 Council output to the real execution layer, with ADR, validation evidence, and rollback plan.

Created:
- `docs/adr/0015-council-to-execution-bridge.md`
- `docs/council-execution-bridge-verification.md`
- `docs/council-execution-rollback-plan.md`

Current boundary:
- ADR-0015 is Proposed, not Accepted.
- Do not implement bridge code yet.
- Do not connect `EXECUTION_CANDIDATE` to Python Trade Engine or OKX order execution.
- V4.2 remains shadow-only.

Next required user phrase:
`接受 ADR-0015，开始 Stage 1 dry run bridge 实现。`

## 2026-06-28 AI Trader Documentary OS V4.2 Multi-Agent Strategy Council

Implemented V4.2 as a shadow-only internal strategy council for the independent TypeScript Documentary OS.

Key files:
- `docs/adr/0014-multi-agent-strategy-council-v4-2.md`
- `backend/src/agents/`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `core/src/events.ts`
- `core/src/validation.ts`
- `stream-gateway/src/StreamGateway.ts`
- `frontend/src/store/missionStore.ts`
- `frontend/src/components/agents/`
- `docs/multi-agent-council.md`
- `docs/agent-event-contracts.md`
- `docs/risk-veto-system.md`
- `docs/arbiter-decision-rules.md`
- `docs/frontend-agent-ui.md`

Runtime flow:
Market -> Perception -> Mind State -> Existing Decision -> Agent Proposals -> Critiques -> Conflict Score -> Weighted Vote -> RiskSentinel Veto -> ChiefArbiter -> Shadow Execution Candidate -> Counterfactual -> Agent Learning -> Memory -> Event Bus -> WebSocket -> Frontend.

Safety boundary:
- Default mode is shadow.
- No individual agent executes trades.
- `EXECUTION_CANDIDATE` is not live permission and stays `approved_for_live=false`.
- RiskSentinel failure falls back to SAFE_MODE / REDUCE_RISK behavior.
- ChiefArbiter failure falls back to WAIT.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Background Python simulated sampling strategy remained running: supervisor PID `27436`, strategy PID `14704`, `simulated_trading=true`, `sampling_mode=true`, `degraded=false`.

Environment note:
- Current shell has no `node`, `npm`, or bundled Node runtime; run npm validation after installing Node.js 20+ / npm 10+.

Next validation commands:
```powershell
npm install
npm run typecheck
npm run selftest:council -w backend
npm run selftest:learning -w backend
npm run build
npm run dev
```

## 2026-06-28 AI Trader Documentary OS V4.1 Learning + Evolution Loop

Implemented V4.1 shadow learning and strategy evolution for the independent TypeScript Documentary OS.

Key files:
- `docs/adr/0013-learning-evolution-loop-v4-1.md`
- `core/src/events.ts`
- `core/src/stateMachine.ts`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `backend/src/learning/ExperienceCollector.ts`
- `backend/src/learning/OutcomeSimulator.ts`
- `backend/src/learning/RewardFunction.ts`
- `backend/src/learning/StrategyEvolutionEngine.ts`
- `backend/src/learning/LearningLoopEngine.ts`
- `backend/src/learning/learningLoopSelfTest.ts`
- `frontend/src/components/learning/LearningAuditPanel.tsx`
- `frontend/src/components/learning/StrategyEvolutionTree.tsx`
- `frontend/src/components/learning/FailureReplayPanel.tsx`

Runtime flow:
Market -> Perception -> Mind State -> Decision -> Outcome -> Counterfactual -> Learning Update -> Strategy Version -> Promotion Gate -> Memory -> next V4 observation cycle.

Safety boundary:
- V4.1 is shadow-only.
- Generated strategy versions must keep `executionApproved=false`.
- Promotion gate must keep `approved=false` until a future ADR and human approval.
- V4.1 must not modify existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading`.
- Background simulated sampling strategy was not stopped or restarted during this work.

Environment note:
- Current shell has no `node`, `npm`, or `git`; run npm validation after installing Node.js 20+ / npm 10+.

Next validation commands:
```powershell
npm install
npm run typecheck
npm run selftest:learning -w backend
npm run build
npm run dev
```


## 2026-06-28 AI Trader Documentary OS V4 Monorepo Hardening

Final scaffold hardening completed.

Changes:
- `stream-gateway/src/StreamGateway.ts` now ingests through shared `EventBus`.
- `core`, `backend`, and `stream-gateway` now build as CommonJS to avoid Node `dist` runtime issues from extensionless ESM imports.
- Root `npm run typecheck` now builds `core` before checking gateway/backend/frontend.
- `project_memory/README.md`, `project_memory/ARCHITECTURE.md`, and `project_memory/API_MAP.md` include V4 recovery and API notes.

Verification:
- Package and tsconfig JSON files parse successfully.
- Static scan found no mojibake markers in new TS/TSX source.
- `node` and `npm` are not available in this shell, so `npm install`, `npm run typecheck`, `npm run build`, and `npm run dev` were not executed locally.

Runtime safety:
- Existing Python Trade Engine and order path were not changed.
- Background simulated sampling remains running: supervisor PID `27436`, strategy PID `14704`, `simulated_trading=true`, `sampling_mode=true`, `degraded=false`.

## 2026-06-28 AI Trader Documentary OS V4 Monorepo

Generated an independent TypeScript monorepo scaffold for AI Trader Documentary Operating System V4.

Key folders:
- `core/`: shared event contracts, validation, event bus, deterministic mind state machine.
- `backend/`: market simulator, perception, mind state service, decision, narrative, memory, counterfactual, full pipeline.
- `stream-gateway/`: HTTP event ingestion, WebSocket stream, subscription registry, replay buffer, backpressure safety.
- `frontend/`: React + TypeScript + Zustand observer UI.
- `docs/ai-trader-documentary-os-v4.md`
- `docs/event-contracts-v4.md`
- `docs/adr/0012-ai-trader-documentary-os-v4-monorepo.md`

Runtime flow:
Market Tick -> Perception -> Mind State -> Decision -> Narrative -> Memory -> Counterfactual -> Stream Gateway -> Frontend Store -> UI.

Important safety:
- This is independent from the existing Python strategy runtime.
- No Trade Engine, order path, simulated sampling, live/demo setting, `execution_allowed`, `sampling_mode`, or `simulated_trading` was changed.
- V4 decisions are not execution permission.

Environment note:
- Current shell does not have `node` or `npm` on PATH. Install Node.js 20+ before running `npm install`, `npm run typecheck`, `npm run build`, or `npm run dev`.

## 2026-06-28 Regime Intelligence Layer v1

Implemented the first core V4.0 Regime Intelligence Layer v1 as a rule-based, labeling-only module.

Key files:
- `src/regime/regime_utils.py`
- `src/regime/regime_features.py`
- `src/regime/regime_classifier.py`
- `src/regime/regime_reporter.py`
- `scripts/run_regime_classifier.py`
- `tests/test_regime_intelligence.py`

Generated outputs:
- `策略交易日志/training_dataset.csv`
- `策略交易日志/regime_samples.jsonl`
- `策略交易日志/regime_report.md`
- `策略交易日志/regime_report.json`

Current result:
- Latest classifier run processed 459 rows.
- Regime coverage: 1.0.
- Unknown rate: 0.0.
- Classification exceptions: 0.
- Current dataset has no filled future spread-return labels, so report label-return stats are empty by design.

Safety:
- No Trade Engine code changed.
- No order path changed.
- Did not modify `execution_allowed`, `sampling_mode`, or `simulated_trading`.
- Regime classifier does not use `future_return_*`, `future_spread_return_*`, MFE, or MAE.
## 2026-06-29 PySide Live WebSocket Stage 2B Handoff

Stage 2B is complete and accepted as `ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION`.

What changed:
- ADR-0017 is accepted for Stage 2A + Stage 2B only.
- Added `V4_LIVE_WS_EVENT` and `DEGRADED_CACHED` source labels.
- Added `V4LiveEventCache` in `src/trading_system/mission_control/v4_events/event_cache.py`.
- Added `ReadOnlyLiveEventCacheBridge` in `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`.
- Updated `ReadOnlyV4LiveWebSocketClient` so callers may inject a cache for normalized live events.
- Added `tests/test_pyside_v4_live_event_cache.py`.
- Added `tests/test_pyside_v4_live_event_cache_bridge.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`.

Safety:
- live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- The cache is not attached to UI.
- The cache is not attached to `MissionControlViewModel`.
- Diagnostics include source/type distributions, conflict, malformed, unknown, and execution-audit counters.
- No PySide OKX call, Python Trade Engine call, POST `/events`, `/execute`, `/orders`, `/trade`, strategy mutation, learning promotion, or execution approval path was added.
- Stage 1.5 `/replay` fallback remains unchanged.

Validation:
- `python -m unittest tests.test_pyside_v4_live_event_cache`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`: 18 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_event_cache_bridge tests.test_pyside_v4_live_ws_client`: 45 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter tests.test_mission_control`: 20 tests OK.
- `python -m unittest discover -s tests`: 120 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Next safe step:
- Stage 2C: MissionControlViewModel Overlay.
- Stage 2C may map cached live events into a view-model overlay with `V4_LIVE_WS_EVENT` source labels, but must remain read-only and must not add execution controls.

## 2026-06-29 PySide Live WebSocket Stage 2A Handoff

Stage 2A is complete and accepted as `ACCEPTED_STAGE_2A_CLIENT_SKELETON`.

What changed:
- ADR-0017 is accepted for Stage 2A only.
- Added `src/trading_system/mission_control/v4_events/live_ws_types.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_policy.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_client.py`.
- Added `tests/test_pyside_v4_live_ws_client.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`.

Safety:
- live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- The client is not attached to UI, `MissionControlViewModel`, or `EventCache`.
- No PySide OKX call, Python Trade Engine call, POST `/events`, `/execute`, `/orders`, `/trade`, strategy mutation, learning promotion, or execution approval path was added.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are inbound audit-only records.
- Stage 1.5 `/replay` fallback remains unchanged.

Validation:
- `python -m unittest tests.test_pyside_v4_live_ws_client`: 19 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 94 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Next safe step:
- Stage 2B: Live Event Cache Integration.
- Stage 2B may put live events into the existing event cache with dedupe/source labels, but still must not update UI panels or attach live overlay to `MissionControlViewModel` unless Stage 2C is explicitly accepted.

- Regime labels are for strategy evaluation/evolution only, not execution permission.

## 2026-06-28 V4.0-AC Implemented

ADR-0011 has been accepted and implemented.

Key files:
- `src/regime/`
- `src/evolution/`
- `strategy_genomes/`
- `scripts/run_regime_classifier.py`
- `scripts/run_evolution_cycle.py`
- `scripts/analyze_evolution_results.py`

Safety:
- V4.0-AC is shadow/backtest/candidate-only.
- Candidate does not mean execution permission.
- Promotion Gate writes `execution_allowed=false`.
- Trade Engine rejects `evolution_backtest` and `mutated_genome`.
- No live/demo order path was changed.

Current result:
- Regime classifier processed current dataset.
- Evolution cycle generated 4 mutations in the verification run.
- Candidate count is 0.

## 2026-06-28 V4.0-AC Handoff

User requested Dual Core Arbitrage Evolver V4.0-AC: Regime-Guided Evolution Engine.

Action taken:
- Created `docs/adr/0011-regime-guided-evolution-engine.md`.
- Status is `Proposed`.
- Updated ADR index and Project Memory.

Important:
- Do not implement V4.0-AC code until the user accepts ADR-0011.
- This request involves major architecture, learning logic, data schema, and risk-boundary changes.
- No order path or live/demo execution behavior was changed in this step.

## 2026-06-28 Sampling Data Quality Handoff

New code has been implemented for Dual Core Arbitrage Evolver V3.1 sampling-mode data quality:

- `src/trading_system/live/sampling_architecture.py`: dedup, regime buckets, structured block reasons, expanded dataset schema.
- `scripts/run_dual_core_arbitrage_evolver_v3.py`: new config args and fail-closed Trade Engine safety assertions.
- `src/dataset/future_return_labeler.py`: future return and spread-return label backfill.
- `scripts/analyze_sampling_dataset.py`: Markdown and JSON dataset quality report.
- Tests added/updated: `tests/test_sampling_architecture.py`, `tests/test_dual_core_sampling_integration.py`, `tests/test_future_return_labeler.py`, `tests/test_sampling_dataset_report.py`.

Safety boundary:
- This update does not relax `trade-cointegration-score=0.7`, real entry zscore, real cost coverage threshold, loss stops, API cooldown, or order execution path.
- Shadow/sampling samples remain non-executable; `shadow_trade` and `sampling_only` sources are rejected before order execution.
- Keep OKX simulated trading only.

Runtime note:
- Existing strategy PID may still be `14704` from before this code update. Restart the simulated sampling strategy before expecting dedup/bucket/label/report config to appear in runtime state.

Useful commands:
```powershell
python scripts\analyze_sampling_dataset.py
python src\dataset\future_return_labeler.py --price-csv path\to\future_prices.csv
python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_future_return_labeler tests.test_sampling_dataset_report tests.test_mission_control
```

本项目已经建立永久 Project Memory 系统，并建立最高规则 `CONSTITUTION.md`。

新 Codex / AI / 开发者接手时，不要依赖聊天记录，不要立即写代码。先读：

1. `CONSTITUTION.md`
2. `project_memory/ARCHITECTURE.md`
3. `docs/adr/README.md`
4. `knowledge/README.md`
5. `project_memory/README.md`
6. `project_memory/CURRENT_STATUS.md`
7. `project_memory/NEXT_TASK.md`
8. `project_memory/DECISIONS.md`
9. `project_memory/RULES.md`

当前下一步见：`project_memory/NEXT_TASK.md`

本次交接要点：

- 项目是 OKX BTC/ETH 量化研究与 Mission Control 观察系统。
- 今日新增的 Constitution、Project Memory、Architecture Blueprint、ADR 体系、Knowledge Base、Handoff 与会话总结流程已正式启用。
- Mission Control 是主入口，不是交易软件。
- 当前策略主线是 OKX 模拟盘 Dual Core V3.1。
- 实盘必须人工批准，不能由 AI 自动切换。
- 与 `CONSTITUTION.md` 冲突的请求必须停止并等待人工确认。
- 特别检查 `CONSTITUTION.md` 第十三章的高风险红线。
- 架构相关开发必须先读 `project_memory/ARCHITECTURE.md`；违反架构必须先提修改方案。
- 重大设计变化必须先检查 `docs/adr/`；如涉及 ADR，先新增 ADR，等待确认。
- Agent、Prompt 或新概念开发必须先查 `knowledge/`；禁止凭记忆回答。
- Phase 4 Knowledge Base 已正式启用。
- 2026-06-28 14:46:31 检查确认：Mission Control PID 26248、Dual Core supervisor PID 8512、Dual Core V3.1 sampling strategy PID 6180 正在运行。
- 当前策略状态：`running`、`simulated_trading=true`、`sampling_mode=true`、`managed_trade=null`、`degraded=false`、`loop_error_count=0`；events 日志仍在更新。
- 用户已确认按“放宽开仓门槛 30%”执行；当前为临时模拟盘采样运行参数：`--sampling-min-entry-z 0.56`、`--sampling-max-entry-z 0.84`、`--cost-coverage-multiple 0.35`。
- `events.jsonl` 已出现 `entry_z=0.84`、`cost_coverage_multiple=0.35` 和 `edge_less_than_0.35x_cost`，说明临时阈值已进入运行态。
- 已完成 API / 交易异常分析：大量 `*_failed` 是正常风控等待原因，不是执行异常；Mission Control 异常分类已修复。
- Dual Core V3.1 已增加 API 降级冷却和订单簿失败保守成本，当前策略已重启，稳定性优化已进入运行态。
- 本次没有切换实盘，没有修改默认策略参数，没有绕过人工审批流程。
- 已完成 Mission Control V1 清晰版持仓卡 redesign：显示标记价、24h 涨跌、秒级更新时间、无持仓、开仓均价、持仓量、浮动盈亏、预估强平价、强平距离、止盈止损价 / 规则和 AI 白话解释。
- 用户反馈重启后未看到新版，排查确认 PID 26248 仍是旧进程；已停止 PID 26248 并启动新版 Mission Control PID 24084。
- Dual Core supervisor PID 8512 和 sampling strategy PID 6180 未重启。
- 持仓区仍然是只读观察面板，没有新增任何交易按钮。
- 用户明确要求分别买入约 10 USDT 的 BTC 和 ETH 查看持仓界面；已在 OKX 模拟盘开 1x isolated long：BTC `0.02` 张约 `12.01 USDT`，ETH `0.06` 张约 `9.41 USDT`。
- 当前 Mission Control 已再次只重启为 PID 6772，以刷新显示这两个观察仓。
- 这两个仓位是人工 UI 观察仓，不是策略信号，不是实盘；用户看完后如要求平仓，只能用模拟盘 reduce-only 平仓。
- 用户随后要求清空仓位，已在 OKX 模拟盘 close-position 平掉 BTC/ETH 两个观察仓；只读确认 `open_positions=[]`。
- 持仓卡已调整：持仓金额用 USDT 名义金额；涨跌幅为 `OKX日涨跌`，优先使用 OKX ticker `sodUtc0`，fallback 为 `sodUtc8` / `open24h`；风险显示为 1-100 分。
- 最近观察和 AI 交易剧本已明确单位：金额 / 名义金额 / 盈亏显示 USDT；收益率 / 成本率 / 4H 涨跌显示百分比。
- 已完成流畅度检查，并修复公开行情被私有账户 / 持仓接口拖慢的问题；行情现在优先刷新。
- 当前 Mission Control PID 22612；supervisor PID 8512、strategy PID 6180 未重启。
- 当前策略开仓条件诊断：`entry_z=0.84` 已是放宽后采样参数，开仓少主要卡在 Engle-Granger / cointegration 门禁。自 14:43:33 起 93 次 stat_arb 中 Engle-Granger 通过 0 次，趋势分支也因量能 / 4H 幅度不足未触发。后续若要提高成交量，应先设计采样专用门禁方案，等待用户确认。
- 用户已确认按 ADR-0010 实现 Trade Engine / Sampling Engine / Shadow Trade Engine / Dataset Builder。ADR-0010 已改为 Accepted，代码第一版已完成。
- 新增 `src/trading_system/live/sampling_architecture.py`，Dual Core V3.1 已接入连续 `cointegration_score`、near-miss shadow sample、趋势 detection/confirmation 拆分、每日采样预算和 Dataset Builder。
- 新增输出：`策略交易日志/shadow_samples.jsonl`、`策略交易日志/training_dataset.csv`、`runtime/dual_core_sampling_budget.json`。
- 用户已确认重启模拟盘 sampling strategy。旧 supervisor PID 8512 和旧 strategy PID 6180 已停止；新 supervisor PID 27436，新 strategy PID 14704。
- ADR-0010 已进入运行态：`events.jsonl` 出现 `shadow_trade_sample_recorded`，`shadow_samples.jsonl` 和 `training_dataset.csv` 已开始写入，shadow 样本 `execution_allowed=false`。
- 每次开发结束必须更新 Project Memory 的状态、下一步、变更记录和会话总结。
