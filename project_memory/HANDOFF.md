# Handoff

## 对话与交付语言规则

用户已明确要求：后续对话、阶段说明、验收摘要和项目记忆交接，除关键代码、命令、文件路径、环境变量、测试名、验收状态标识等必须保留原文的技术标识外，其余主体表述统一使用中文。英文标题或英文主体词如果必须出现，应追加中文备注。

## 2026-06-29 OKX Demo 24H Paper Trading Test

Current state:
- `OKX_DEMO_24H_PAPER_TRADING_TEST` is running.
- Active PID: `8636`.
- Started at 2026-06-29 05:37:57 local time.
- Target duration: 86400 seconds.
- Expected completion: 2026-06-30 05:37:57 local time.
- This is OKX demo/paper trading only, not live trading.

Command:
- `python -B scripts\run_okx_demo_autotrader_3d.py --duration-seconds 86400 --poll-seconds 15.0 --strategy-profile learning_sampler`

Safety:
- All OKX requests force `x-simulated-trading: 1`.
- OKX demo only: YES.
- Real trading disabled: YES.
- live_execution: false.
- approved_for_live: false.
- UI read-only: YES.
- UI mutation requests: NO.
- Do not switch to real trading without explicit user approval.

Gate check:
- Credential source: `OKX_API_* mapped demo-only by explicit user confirmation`.
- Balance read-only check: `/api/v5/account/balance`, result code `0`.
- Account config read-only check: `/api/v5/account/config`, result code `0`.
- OKX raw `posMode`: `long_short_mode`.
- Normalized `OKX_POSITION_MODE`: `long_short`.

Evidence:
- Runtime state: `runtime/okx_demo_24h_paper_trading_state.json`.
- Running report: `docs/acceptance/okx-demo-24h-paper-trading-running-report.md`.
- Samples: `reports/okx_demo_24h/samples.jsonl`.
- Start evidence: `reports/okx_demo_24h/okx_demo_24h_start_20260629-053757.json`.
- Strategy events: `策略交易日志/events.jsonl`.

Observed demo-only event counts as of 2026-06-29 05:39:01:
- `order=2`.
- `fill=35`.
- `position_opened=2`.
- `leverage_set=2`.
- `position_heartbeat=3`.

Validation:
- `python -m py_compile scripts\run_okx_demo_autotrader_3d.py scripts\run_okx_demo_24h_paper_trading_test.py scripts\sample_okx_demo_24h_paper_trading_test.py scripts\stop_okx_demo_24h_paper_trading_test.py src\trading_system\execution\okx_client.py`: PASS.
- `python -m unittest tests.test_okx_client`: 9 tests OK.
- `python -B scripts\sample_okx_demo_24h_paper_trading_test.py`: PASS.
- `git status --short`: not run because `git` is not available in current PATH.

Next safe step:
- Continue periodic sampling.
- Do not stop PID `8636` unless safety is violated or the user asks.
- At 24 hour completion, create the final OKX demo 24H acceptance report.
- Do not claim this running report is final acceptance.

## 2026-06-29 SIM-2 Two-Hour Live Observation

Current state:
- SIM-2 completed the requested two-hour observation duration.
- Acceptance decision is `PARTIAL_ACCEPTED_SIM_2`.
- Observation duration was 7207.312 seconds.
- Gateway URL during the run was `http://127.0.0.1:51323`.
- Gateway/backend were started by the SIM-2 runner and cleaned after project-path and run-token validation.
- The pre-existing strategy runtime was not cleaned by the SIM-2 runner.

Runtime mode:
- sampling_mode: true.
- simulated_trading: true.
- shadow_mode: inferred_shadow_only.
- live_execution: false.
- approved_for_live: false.

Key evidence:
- Report: `docs/acceptance/sim2-two-hour-live-observation-report.md`.
- JSON: `reports/acceptance/sim2-two-hour-live-observation.json`.
- Screenshots: `reports/ui/sim2/mission_control_sim2_t000.png` through `mission_control_sim2_t120.png`.

Safety confirmation:
- No real orders.
- No OKX order path call.
- No Python Trade Engine execution call.
- No UI commands.
- No PySide POST `/events`.
- No PySide mutation requests.
- No learning promotion to live strategy.
- No strategy `approved_for_live`.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.

Known blocker for full SIM-2 acceptance:
- `python -m unittest tests.test_pyside_v4_live_view_model_overlay` failed.
- `python -m unittest tests.test_pyside_v4_replay_adapter` failed.
- `python -m unittest discover -s tests` failed with those same 2 failures.

Next safe step:
- Fix the two read-only PySide test regressions and re-run full unittest discovery and project status.
- Keep Mission Control read-only and observation-only.
- Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default outside explicit observation runs.
- Do not declare live trading readiness or add execution / approval / mutation controls.

## 2026-06-29 UI-2 Mission Control Readability Agent Switching

Current state:
- UI-2 is complete as `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.
- Mission Control now supports read-only agent switching in the AI dossier.
- Supported agents: TraderAgent, ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, ChiefArbiter.
- Right monitor density is reduced with tabs: 风险, 委员会, 反事实, 成长, 异常.
- Agent switching updates local display state only and sends no network command.
- Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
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

Do not regress:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide UI.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- Keep agent switching UI-only.
- Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.
- Do not show fallback/replay/degraded/stale as live.
- Do not stop, restart, modify, or clean up SIM-2 if it is running.

Validation:
- `python -m unittest tests.test_mission_control_ui2_readability`: 3 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest discover -s tests`: 186 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.

Next:
- Future UI-3 can polish payload summarization and responsive spacing.
- Future SIM-3 / Alpha-1 planning must preserve the read-only safety boundary.

## 2026-06-29 UI-1 Mission Control Information Hierarchy Polish

Current state:
- UI-1 is complete as `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.
- Mission Control source labels are Chinese-first and visible in key panels.
- Internal source labels remain preserved for diagnostics/tests.
- Reference-image alignment was deepened for the white/ice-blue control-room layout.
- AI profile, vitals, watchlist, market fallback chart, learning audit, and promotion-gate display have clearer source/read-only cues.
- Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- This was a UI information hierarchy and visual density pass only.
- SIM-2 was not stopped, restarted, modified, or cleaned up by UI-1.

Created/updated:
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/theme.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `tests/test_mission_control_ui_polish.py`
- `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`
- `reports/ui/mission_control_ui1_polish.png`
- `reports/ui/mission_control_ui1_before.png`
- `reports/ui/mission_control_ui1_after.png`

Do not regress:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide UI.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.
- Do not show fallback/replay/degraded/stale as live.
- Do not stop, restart, modify, or clean up SIM-2 if it is running.

Validation:
- `python -m unittest tests.test_mission_control_ui_polish`: 9 tests OK.
- `python -m unittest discover -s tests`: 179 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- Stage 2D smoke runner was deferred in this UI-1 pass to avoid possible SIM-2 interference.

Next:
- Future UI-2 may polish payload-level Chinese copy and long-text wrapping.
- Future SIM-3 / Stage 2E planning must preserve the read-only safety boundary.

## 2026-06-29 Stage 2D PySide Live Reliability Hardening

Current state:
- Stage 2D is complete as `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`.
- Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- When explicitly enabled, read-only live observation has heartbeat, stale detection, reconnect/backoff with jitter, degraded/fallback source labels, and safe shutdown.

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

Do not regress:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide live overlay/session.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.

Validation:
- `python -m unittest discover -s tests`: 170 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS.

Next:
- Future SIM-2 / Stage 2E planning only, with read-only safety boundary preserved.
- Do not declare full real-time desktop mode complete until a separate acceptance explicitly covers it.

## 2026-06-29 Stage 2C PySide Live ViewModel UI Overlay

Current state:
- Stage 2C is complete as `ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY`.
- Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- When explicitly enabled, read-only live/replay EventCache overlay can reach `MissionControlViewModel` and existing Mission Control panels.

Created/updated:
- `src/trading_system/mission_control/v4_events/live_observation_session.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_pyside_v4_live_view_model_overlay.py`
- `tests/test_pyside_v4_live_ui_integration.py`
- `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`

Do not regress:
- No execution buttons.
- No approval buttons.
- No strategy mutation controls.
- No learning promotion controls.
- No OKX calls from PySide live overlay/session.
- No Python Trade Engine calls.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.

Next:
- Stage 2D: reconnect/backoff/degraded hardening only.
- Do not declare full real-time desktop mode complete until Stage 2E E2E acceptance passes.

## 2026-06-29 ADR-0017 PySide Live WebSocket Read-Only Observer

Current state:
- ADR-only work is complete.
- ADR-0017 remains `Proposed`.
- No live WebSocket implementation has been added.

Created:
- `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
- `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`

Key inspection facts:
- Stage 1.5 remains read-only GET `/replay` plus `LOCAL_EVENT_FILE` fallback.
- Gateway `/ws` currently supports `SUBSCRIBE`, `REPLAY`, and `PING`.
- Recommended channels for future PySide live observer: `agents`, `council`, `risk`, `decision`, `counterfactual`, `learning`, `memory`.
- Do not subscribe to high-frequency `market` by default.
- Current environment has `PySide6.QtWebSockets.QWebSocket`.
- `QThread`, `QTimer`, `Signal`, and `Slot` are available.

Recommended future implementation:
- Prefer Qt native `QWebSocket`.
- Fallback to `QThread` worker only if QtWebSockets is unavailable in a target runtime.
- Start with Stage 2A only after explicit user acceptance.

Do not do before acceptance:
- Do not implement live WebSocket client.
- Do not modify PySide runtime behavior.
- Do not modify `MissionControlViewModel`.
- Do not change strategy, OKX, Python Trade Engine, execution bridge, or learning promotion.
- Do not add UI commands or execution approval.

## 2026-06-28 Mission Control Framework Proportion Refinement

Current desktop behavior:
- Opening Mission Control should show the refined white-blue observation terminal.
- Current Mission Control PID: `28408`.
- Dual Core supervisor PID `27436` and Dual Core sampling strategy PID `14704` were left running and were not restarted.

What changed:
- `src/trading_system/mission_control/control_room.py`
  - Added responsive layout sizing.
  - Rebalanced left/center/right proportions toward the original reference UI.
  - Reworked the AI narrative panel into a horizontal documentary-style composition.
  - Added a read-only `NowPlayingEpisodePanel` using existing episode data.
- `runtime/capture_mission_control_layout.py`
  - Points to `reports/ui/mission_control_v4_layout_pass_5.png`.

Visual evidence:
- `reports/ui/mission_control_v4_layout_pass_5.png`.
- `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`.

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py`: pass.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 OK.
- `scripts/check_project_status.ps1`: pass, global git still unavailable.

Do not regress:
- Keep Mission Control read-only.
- Do not add trading buttons.
- Do not connect UI to OKX orders, Python Trade Engine, strategy execution, learning promotion, or execution-candidate approval.
- If the layout is still too dense, tune responsive breakpoints, panel heights, or text shortening only.

## 2026-06-28 Mission Control Single Window Fix

Current desktop behavior:
- Opening Mission Control should show one visible observation window only.
- Current Mission Control PID: `15336`.
- Real Windows enumeration after restart showed `VISIBLE_COUNT=1`.

Root cause:
- `MetricCard.caption` labels in `src/trading_system/mission_control/control_room.py` were only added to the layout if their initial text was non-empty.
- Later refreshes populated orphan `QLabel#SmallText` widgets, which Windows displayed as small independent `pythonw` windows.

Fix:
- `MetricCard.caption` is always added to the card layout.
- Empty captions are hidden instead of left unattached.
- Regression test added in `tests/test_desktop_client.py`.

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py src\trading_system\mission_control\window.py`: pass.
- `python -m unittest tests.test_desktop_client`: 3 OK.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter`: 12 OK.
- `python -m unittest discover -s tests`: 67 OK.
- `scripts/check_project_status.ps1`: pass, global git still unavailable.

Do not regress:
- Do not create UI child widgets that are conditionally left outside a parent layout.
- If a child may become visible later, attach it to a layout during initialization.
- Keep Mission Control read-only. Do not add trading controls or execution calls.

Runtime left untouched:
- Dual Core supervisor PID `27436`.
- Dual Core strategy PID `14704`.

## 2026-06-28 Legacy Desktop Terminal Removed

Current desktop truth:
- Only the new white-blue Mission Control terminal is supported.
- Old PySide desktop trading terminal services and models have been deleted.
- `src/trading_system/desktop/` is compatibility only.
- `E:\ai软件\量化研究` is the active project root.
- `E:\ai\策略软件` is backup-only and must not be used for new outputs by default.

Entrypoints:
- `python scripts/run_mission_control.py` opens the real Mission Control UI.
- `scripts/run_desktop_client.py` forwards to the Mission Control app.
- `trading_system.desktop.windows.main_window.MainWindow` aliases `MissionControlWindow`.

Desktop shortcut:
- Only `Mission Control.lnk` should exist for this project.
- It runs `pythonw.exe -B scripts\run_mission_control.py`.
- Its working directory is `E:\ai软件\量化研究`.
- The old desktop shortcut named `策略软件.lnk` has been deleted.

Validation:
- Py compile passed.
- 18 related unittest tests passed.
- Offscreen old `MainWindow` import mounts `MissionControlPage` / `MissionControlRoot`.
- Desktop shortcut inventory confirms only `Mission Control.lnk` points to this project.

Do not restore:
- `src/trading_system/desktop/services/`
- `src/trading_system/desktop/models.py`
- old manual trading/debug terminal UI.

## 2026-06-28 Mission Control Entry-Point Correction

Finding:
- Mission Control code was not reverted.
- The old-looking UI likely came from the legacy desktop client entry.

Fix:
- `scripts/run_desktop_client.py` now launches the new Mission Control only.
- The old visible desktop terminal mode has been removed.
- Fresh Mission Control PID: `15704`.

Validation:
- Offscreen `MissionControlPage` / `MissionControlRoot`.
- Related tests: 12 OK.

## 2026-06-28 PySide Read-Only V4 Replay Adapter

ADR-0016 is accepted and Stage 1 is implemented.

What changed:
- Added `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`.
- Added `src/trading_system/mission_control/v4_events/`.
- Updated `src/trading_system/mission_control/window.py` to overlay V4 replay events after the Python snapshot.
- Updated `src/trading_system/mission_control/view_model.py` to display V4 replay data in existing PySide UI sections.
- Updated `src/trading_system/mission_control/data_reader.py` so PySide default OKX reads are disabled unless `MISSION_CONTROL_ALLOW_OKX_READS=1`.
- Added `tests/test_pyside_v4_replay_adapter.py`.

Current data flow:
- Python `MissionControlReader` remains the base snapshot source.
- V4 adapter reads gateway `GET /replay` only.
- If gateway fails or is empty, adapter reads local Stage 1 council execution audit jsonl files.
- Overlay source labels are visible in UI text.

Hard safety boundary:
- No WebSocket in Stage 1.
- No POST or backend command emission.
- No OKX call from V4 adapter.
- No Python Trade Engine call.
- No order placement.
- No learning promotion.
- No strategy mutation.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are audit-only.

Validation:
- Adapter tests: 4 OK.
- Mission Control tests: 8 OK.
- Full Python unittest discovery: 69 OK.
- PySide offscreen mount: `MissionControlPage`, `LOCAL_EVENT_FILE: Stage 1 audit replay`.

Next:
- Visual review the desktop UI.
- New ADR required before any live WebSocket observation adapter.
- Continue preserving ADR-0015 Stage 1 dry-run audit only.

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

User asked to confirm connecting Council output to the real execution layer with ADR, validation evidence, and rollback plan.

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

Implemented V4.2 as a shadow-only council layer for the independent TypeScript Documentary OS.

Key files:
- `docs/adr/0014-multi-agent-strategy-council-v4-2.md`
- `backend/src/agents/`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `core/src/events.ts`
- `core/src/validation.ts`
- `stream-gateway/src/StreamGateway.ts`
- `frontend/src/store/missionStore.ts`
- `frontend/src/components/agents/`

Safety:
- No individual agent can execute trades.
- RiskSentinel has hard veto power.
- ChiefArbiter can only produce a shadow `EXECUTION_CANDIDATE`.
- `EXECUTION_CANDIDATE` remains `shadow_mode=true` and `approved_for_live=false`.
- Existing Python Trade Engine and OKX order path were not touched.
- Existing simulated sampling strategy stayed running: supervisor PID `27436`, strategy PID `14704`.

Validation still needed after installing Node.js 20+ / npm 10+:
```powershell
npm install
npm run typecheck
npm run selftest:council -w backend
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
## 2026-06-28 PySide V4 Replay E2E Acceptance

Stage 1.5 is complete and passing.

New/changed files:
- `scripts/run_pyside_v4_replay_e2e.ps1`
- `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`
- `src/trading_system/mission_control/v4_events/replay_client.py`
- `src/trading_system/mission_control/v4_events/normalizer.py`
- `src/trading_system/mission_control/v4_events/event_cache.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `tests/test_pyside_v4_replay_adapter.py`

Acceptance report:
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`

Evidence:
- Real V4 replay returned 1200 events.
- PySide positive offscreen validation showed `V4_REPLAY_EVENT`.
- PySide fallback validation showed `LOCAL_EVENT_FILE`, not fake replay.
- Event types included council, arbiter, risk veto, counterfactual, learning, memory, and execution-candidate audit coverage.

Important nuance:
- The backend short run naturally produced council, arbiter, counterfactual, learning, memory, and risk events.
- The acceptance runner transparently injected one audit-only `EXECUTION_CANDIDATE` seed because the short run did not naturally produce a candidate fast enough.
- The report marks this as `seeded_execution_audit_event=True`.
- PySide did not emit this event and still only reads replay.

Safety:
- Stage 1.5 is read-only / replay-only.
- No PySide WebSocket.
- No PySide POST `/events`.
- No `/execute`, `/orders`, `/trade`.
- No OKX call from the V4 adapter.
- No Python Trade Engine call.
- No strategy mutation or learning promotion.
- No `EXECUTION_CANDIDATE` approval.

Validation:
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 OK.
- `python -m unittest tests.test_mission_control`: 8 OK.
- `scripts/run_pyside_v4_replay_e2e.ps1`: PASS.
- `python -m unittest discover -s tests`: 75 OK.
- `scripts/check_project_status.ps1`: PASS, with known global git PATH notice.

Next:
- Visual inspect desktop labels.
- If live WebSocket observation is desired, create/accept Stage 2 ADR first.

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

Runtime:
- live WebSocket defaults to disabled: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- live events enter the cache only when a caller explicitly injects `V4LiveEventCache`.
- The cache dedupes replay + live by event id.
- Live source label wins on duplicate ids.
- Missing event ids get stable local ids.
- Invalid timestamps use `received_at`.
- Diagnostics include source/type distributions, conflict, malformed, unknown, and execution-audit counters.
- The cache is not attached to UI.
- The cache is not attached to `MissionControlViewModel`.

Safety:
- No OKX call.
- No Python Trade Engine call.
- No POST `/events`.
- No `/execute`, `/orders`, `/trade`.
- No mutation outbound message.
- No execution approval API.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only inbound events.
- Stage 1.5 replay fallback remains unchanged.

Next safe step:
- Stage 2C: MissionControlViewModel Overlay.
- Do not add execution controls or approval workflows.

## 2026-06-29 PySide Live WebSocket Stage 2A Handoff

Stage 2A is complete and accepted as `ACCEPTED_STAGE_2A_CLIENT_SKELETON`.

What changed:
- ADR-0017 is accepted for Stage 2A only.
- Added `src/trading_system/mission_control/v4_events/live_ws_types.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_policy.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_client.py`.
- Added `tests/test_pyside_v4_live_ws_client.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`.

Runtime:
- live WebSocket defaults to disabled: `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- `ReadOnlyV4LiveWebSocketClient` is a skeleton only.
- It is not attached to UI.
- It is not attached to `MissionControlViewModel`.
- It is not attached to `EventCache`.
- It records diagnostics and normalized inbound events only.

Safety:
- No OKX call.
- No Python Trade Engine call.
- No POST `/events`.
- No `/execute`, `/orders`, `/trade`.
- No mutation outbound message.
- No execution approval API.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only inbound events.
- Stage 1.5 replay fallback remains unchanged.

Next safe step:
- Stage 2B: Live Event Cache Integration.
- Do not connect UI panels or `MissionControlViewModel` until Stage 2C is explicitly accepted.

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

这是 Project Memory 内部交接文档。根目录 `HANDOFF.md` 是外层入口，本文件是长期记忆目录内的同等副本。根目录 `CONSTITUTION.md` 是项目最高规则。

新 Codex / AI / 开发者接手时：

1. 不要依赖聊天记录。
2. 不要立即写代码。
3. 先读根目录 `CONSTITUTION.md`，再读 `ARCHITECTURE.md`、`docs/adr/README.md`、`knowledge/README.md`、`README.md`、`CURRENT_STATUS.md`、`NEXT_TASK.md`、`DECISIONS.md`、`RULES.md`。
4. 确认理解项目目标、当前阶段、下一步和禁止事项后，再开始开发。

当前交接要点：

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
