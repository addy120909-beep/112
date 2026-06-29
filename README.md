# Mission Control

AI Trading Research Platform for OKX BTC/ETH research, demo execution, shadow sampling, dataset building, and Mission Control observation.

## Latest Update - 2026-06-29 UI-2 Mission Control Readability Agent Switching

UI-2 is complete for Mission Control readability, information architecture, and read-only agent switching.

- UI-2 report: `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`
- Screenshots: `reports/ui/mission_control_ui2_readability_after.png`, `reports/ui/mission_control_ui2_agent_traderagent.png`, `reports/ui/mission_control_ui2_agent_risksentinel.png`, `reports/ui/mission_control_ui2_agent_chiefarbiter.png`
- New agent directory: `src/trading_system/mission_control/agent_directory.py`
- Updated UI/ViewModel/window: `control_room.py`, `view_model.py`, `theme.py`, `window.py`
- New tests: `tests/test_mission_control_ui2_readability.py`, `tests/test_mission_control_agent_switching.py`
- Status: `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`

Runtime behavior: Mission Control remains read-only. Agent switching only changes local UI observation state and does not mutate backend strategy or send network commands. Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.

Safety: no execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added. SIM-2 was not stopped, restarted, modified, or used as a screenshot source by UI-2.

## Latest Update - 2026-06-29 UI-1 Mission Control Information Hierarchy Polish

UI-1 is complete for Mission Control information hierarchy, visual density, Chinese source-label readability, and documentary-style panel polish.

- UI-1 report: `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`
- Screenshots: `reports/ui/mission_control_ui1_polish.png`, `reports/ui/mission_control_ui1_before.png`, `reports/ui/mission_control_ui1_after.png`
- Updated display layer: `src/trading_system/mission_control/control_room.py`, `view_model.py`, `theme.py`
- Updated display mapper: `src/trading_system/mission_control/v4_events/view_mapper.py`
- UI polish tests: `tests/test_mission_control_ui_polish.py`
- Status: `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`

Runtime behavior: Mission Control remains read-only. Live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`. UI-1 only improves source badges, panel hierarchy, audit-only wording, reference-image alignment, fallback chart labeling, and documentary presentation.

Safety: no execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added. SIM-2 was not stopped, restarted, or modified by UI-1.

## Latest Update - 2026-06-29 Stage 2D PySide Live Reliability Hardening

ADR-0017 Stage 2D is complete for read-only live WebSocket reliability hardening.

- Stage 2D report: `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`
- Safe smoke evidence: `reports/acceptance/pyside-v4-live-ui-stage2d-smoke-20260629-015334.md`
- Hardened client: `src/trading_system/mission_control/v4_events/live_ws_client.py`
- Updated session/cache bridge: `live_observation_session.py`, `live_event_cache_bridge.py`
- New tests: `tests/test_pyside_v4_live_reconnect.py`, `tests/test_pyside_v4_live_degraded_mode.py`, `tests/test_pyside_v4_live_smoke_safety.py`
- Status: `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`

Runtime behavior: live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`. When explicitly enabled, the live observation path now has heartbeat, stale detection, reconnect/backoff, degraded fallback labeling, and safe shutdown. Stage 1.5 replay/local fallback remains available.

Safety: no execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added.

## Latest Update - 2026-06-29 Stage 2C PySide Live ViewModel UI Overlay

ADR-0017 Stage 2C is complete for read-only Mission Control overlay integration.

- Stage 2C report: `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`
- New session: `src/trading_system/mission_control/v4_events/live_observation_session.py`
- Updated mapper/ViewModel/window: `view_mapper.py`, `view_model.py`, `window.py`
- New tests: `tests/test_pyside_v4_live_view_model_overlay.py`, `tests/test_pyside_v4_live_ui_integration.py`
- Status: `ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY`

Runtime behavior: live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`. When explicitly enabled, Mission Control can read the live/replay merged EventCache overlay and show `V4_LIVE_WS_EVENT` source labels in read-only panels. Stage 1.5 replay fallback remains available when live is disabled.

Safety: no execution, approval, strategy mutation, learning promotion, OKX order path, Python Trade Engine path, or POST/write-back path was added. Stage 2D reconnect/backoff hardening is still future work.

## Latest Update - 2026-06-29 Stage 2B PySide Live Event Cache Integration

ADR-0017 is accepted for Stage 2A + Stage 2B only. The PySide read-only live WebSocket client skeleton and live event cache integration have been implemented.

- ADR: `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
- Review report: `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`
- Stage 2A report: `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`
- Stage 2B report: `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`
- New modules: `src/trading_system/mission_control/v4_events/live_ws_types.py`, `live_ws_policy.py`, `live_ws_client.py`
- Updated cache: `src/trading_system/mission_control/v4_events/event_cache.py`
- Bridge: `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`
- New tests: `tests/test_pyside_v4_live_ws_client.py`, `tests/test_pyside_v4_live_event_cache.py`, `tests/test_pyside_v4_live_event_cache_bridge.py`
- Status: `ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION`

Runtime behavior: live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`. Replay and live events can now be merged into a dedicated read-only EventCache bridge with dedupe, stable local ids, source/type distributions, conflict counts, malformed/unknown counters, and execution-audit counters. The cache is not attached to UI or `MissionControlViewModel`. Stage 1.5 replay fallback is unchanged.

Safety: no PySide runtime UI behavior changed, no strategy/OKX/Trade Engine/execution/learning path changed, outbound mutation messages are rejected, and `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` remain audit-only inbound events.

## Latest Update - 2026-06-28 Mission Control Layout Proportion Pass

The PySide Mission Control desktop UI has received a second frame-proportion refinement pass to better match the original white-blue reference image.

- The main frame now uses responsive sizing instead of a single fixed desktop proportion.
- The left column now includes a read-only current episode preview below profile, vitals, holding, and watchlist.
- The AI self-narrative panel now uses a reference-like horizontal layout with main quote, next action, goal/action/confidence, and memory recap.
- The app was restarted through the current project entry only. Running Mission Control PID: `28408`.
- Latest visual evidence:
  - `reports/ui/mission_control_v4_layout_pass_5.png`
  - `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`

Safety: this remains a UI layout pass only. No trading controls, OKX order path, Python Trade Engine, strategy execution, learning promotion, or V4 replay safety behavior changed.

## Previous Update - 2026-06-28 Mission Control Layout Proportion Pass

The PySide Mission Control desktop UI has been resized and rearranged toward the original white-blue reference layout.

- The app now starts maximized by default.
- The main frame is now: top status bar, left AI profile/vitals/holding/watchlist column, center documentary stage, right monitoring/audit stack.
- Episode replay now sits inside the center documentary stage.
- Panel density, card spacing, fonts, and chart heights were reduced so the main regions fit in a 1680x960 view.
- Screenshot: `reports/ui/mission_control_v4_layout_pass_2.png`.
- Running refreshed Mission Control PID: `28004`.

Safety: this was a UI layout pass only. No trading controls, OKX order path, Python Trade Engine, strategy execution, learning promotion, or V4 replay safety behavior changed.

## Latest Update - 2026-06-28 PySide V4 Replay E2E Acceptance

Stage 1.5 has validated the real V4 Gateway `/replay` -> PySide Mission Control read-only path.

- Added `scripts/run_pyside_v4_replay_e2e.ps1`.
- Added acceptance report: `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`.
- `ReplayClient` now supports both `MISSION_CONTROL_V4_REPLAY_URL` and `V4_GATEWAY_URL`.
- V4 event normalization maps unknown event types to `UNKNOWN_EVENT`.
- V4 replay event cache and normalizer now dedupe repeated events.
- Council and counterfactual overlays now show stronger replay evidence, including proposals, votes, conflict, veto, arbiter action, winning/dissenting agents, actual action, and audit-only execution candidate status.

Validation:

```powershell
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Latest successful E2E report:
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`

Safety boundary:
- PySide remains read-only / replay-only.
- No PySide WebSocket subscription was added.
- No PySide POST/write-back path was added.
- No OKX order path or Python Trade Engine path was connected.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display data.

## Latest Update - 2026-06-28 Mission Control Single Window Fix

The PySide Mission Control desktop app now opens as one observation window only.

- Fixed `src/trading_system/mission_control/control_room.py`: `MetricCard.caption` is always attached to its card layout and is hidden when empty.
- Root cause: empty caption labels were created without being added to a parent layout; later refreshes made some `QLabel#SmallText` controls visible as independent `pythonw` top-level windows.
- Added a regression test in `tests/test_desktop_client.py` that fails if Mission Control creates any visible top-level window besides the main `MissionControlWindow`.
- Restarted only the Mission Control process. Current Mission Control PID after the fix: `15336`.
- Existing Dual Core supervisor PID `27436` and strategy PID `14704` were not stopped or restarted.

Validation:

```powershell
python -m py_compile src\trading_system\mission_control\control_room.py src\trading_system\mission_control\window.py
python -m unittest tests.test_desktop_client
python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Result: all Python tests passed, project status check passed, and Windows window enumeration showed `VISIBLE_COUNT=1` for the Mission Control process.

## Latest Update - 2026-06-28 Legacy Desktop Terminal Removed

The legacy PySide desktop trading terminal has been removed as a runnable UI. From now on, the only desktop terminal is the white-blue Mission Control observation interface.

- Active project root: `E:\ai软件\量化研究`.
- Backup-only directory: `E:\ai\策略软件`.
- The desktop has one project shortcut: `Mission Control.lnk`.
- `Mission Control.lnk` uses `pythonw.exe -B scripts\run_mission_control.py` with working directory `E:\ai软件\量化研究`.
- The old desktop shortcut named `策略软件.lnk` has been deleted.
- `scripts/run_desktop_client.py` remains only as a compatibility launcher and forwards to `trading_system.mission_control.app.main`.
- `src/trading_system/desktop/windows/main_window.py` remains only as a compatibility alias for `MissionControlWindow`.
- `src/trading_system/desktop/services/` and `src/trading_system/desktop/models.py` have been removed.
- Shared non-UI candle data now lives in `src/trading_system/shared/market_data.py`.
- Strategy helper modules that were previously under `desktop.services` now live under `src/trading_system/live/`.

Safety boundary:

- No trading button was added.
- No OKX order path was changed.
- No Python Trade Engine behavior was changed.
- Dual Core supervisor and strategy processes were not stopped or restarted.
- Mission Control remains read-only observation.

## Latest Update - 2026-06-28 PySide Read-Only V4 Replay Adapter

ADR-0016 is accepted and Stage 1 has been implemented for the real PySide desktop Mission Control app.

- ADR: `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`
- Adapter module: `src/trading_system/mission_control/v4_events/`
- Desktop wiring: `src/trading_system/mission_control/window.py`
- View-model overlay: `src/trading_system/mission_control/view_model.py`
- Tests: `tests/test_pyside_v4_replay_adapter.py`

Stage 1 is read-only / replay-only:

- PySide fetches V4 events through HTTP `GET /replay` when available.
- If gateway replay is unavailable, PySide falls back to local Stage 1 audit files under `reports/council_execution/...`.
- V4 events are overlaid onto existing PySide narrative, timeline, counterfactual, learning, council, and episode views.
- Source labels are visible: `V4_REPLAY_EVENT`, `LOCAL_EVENT_FILE`, `FALLBACK`, `MISSING`, and Python snapshot remains the base data source.

Safety boundary:

- No WebSocket subscription in Stage 1.
- No backend commands.
- No OKX calls from the V4 adapter.
- No Python Trade Engine calls.
- No order placement.
- No learning promotion.
- No strategy mutation.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are audit-only display data.
- PySide Mission Control default OKX reads are disabled unless `MISSION_CONTROL_ALLOW_OKX_READS=1` is explicitly set.

Validation:

```powershell
python -m py_compile <mission-control-v4-events-and-ui-files>
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
python -m unittest discover -s tests
$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Resolve-Path 'src').Path; python -c "import sys; from PySide6.QtWidgets import QApplication; from trading_system.mission_control.window import MissionControlWindow; app=QApplication(sys.argv); w=MissionControlWindow(refresh_ms=60000); print(type(w.centralWidget()).__name__); print(w.page.council.status.value.text()); app.quit()"
```

## Latest Update - 2026-06-28 Engineering Baseline Stabilization

Baseline validation is now stable after the visual-review acceptance pass.

- Added `scripts/use_local_node.ps1` to use the project-local Node.js runtime without relying on global PATH.
- Added `scripts/run_v4_smoke.ps1` for safe gateway/backend/frontend smoke testing with automatic free ports and owned-PID cleanup only.
- Latest smoke report: `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`.
- Full baseline report: `docs/acceptance/baseline-stabilization-2026-06-28.md`.
- Validation passed: Python unittest discovery, TypeScript typecheck, TypeScript build, gateway health smoke, backend startup smoke, frontend startup smoke, PySide offscreen mount smoke, and project status check.

Current blocker:
- Global `git` is not on PATH and `.git` is empty with no `.git/HEAD`, so `git status` / `git diff` cannot be trusted until repository metadata is repaired.

It is safe to proceed to an ADR for a PySide read-only V4 event adapter. Do not implement or start the adapter until the ADR is accepted.

## Latest Update - 2026-06-28 Mission Control V4 UI Implementation Pass

The real desktop Mission Control app has been redesigned to match the white-blue "AI Trader Documentary OS V4" reference UI.

- Desktop framework confirmed: Python + PySide6, not Electron/Tauri/React.
- Launch entry remains `scripts/run_mission_control.py`.
- App entry is `src/trading_system/mission_control/app.py`.
- Default visible window is `MissionControlWindow` in `src/trading_system/mission_control/window.py`.
- New default central widget is `MissionControlPage` from `src/trading_system/mission_control/control_room.py`.
- New centralized data adapter is `src/trading_system/mission_control/view_model.py`.
- New theme tokens are in `src/trading_system/mission_control/theme.py`.

The new UI includes:

- Top status bar.
- Left AI profile, vitals, positions, and watchlist.
- Center AI self-narrative, current goal, next action, decision timeline, market perception map, chart, and cognition summary.
- Right risk monitor, learning audit, behavior quality, anomaly monitor, counterfactual summary, and V4.2 council summary.
- Bottom episode timeline / decision log.

Safety boundary:

- This is a UI-only observation pass.
- No trading button was added.
- No OKX order path was changed.
- No Python Trade Engine behavior was changed.
- No strategy parameter, `execution_allowed`, `sampling_mode`, or `simulated_trading` behavior was changed.
- ADR-0015 remains Stage 1 dry-run audit only; Stage 2 simulated orders remain unauthorized.

Validation:

```powershell
python -m py_compile src/trading_system/mission_control/app.py src/trading_system/mission_control/window.py src/trading_system/mission_control/view_model.py src/trading_system/mission_control/theme.py src/trading_system/mission_control/control_room.py
python -m unittest tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

Visual check output:

- `reports/ui/mission_control_v4_ui_pass.png`

## Latest Update - 2026-06-28 ADR-0015 Stage 2 Draft Reverted

The attempted Stage 2 simulated-order draft has been reverted. ADR-0015 remains accepted only for Stage 1 dry-run audit.

- Stage 1 remains audit-only: `EXECUTION_INTENT` records only.
- `CouncilExecutionBridge` only supports `disabled` and `dry_run` modes.
- `SIMULATED_ORDER` is not a valid event type.
- No simulated order path, OKX call, or Python Trade Engine call is connected.
- Stage 2 simulated trading requires a new explicit human confirmation after Stage 1 evidence and rollback drill.
- Live / production execution remains hard-blocked.

Latest verification replay: `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`.

## Previous Update - 2026-06-28 ADR-0015 Stage 1 Dry-Run Bridge

ADR-0015 has been accepted for Stage 1 only. A dry-run Council Execution Bridge now records auditable `EXECUTION_INTENT` events from eligible shadow `EXECUTION_CANDIDATE` events.

- Bridge module: `backend/src/execution/CouncilExecutionBridge.ts`
- Self-test: `backend/src/execution/councilExecutionBridgeSelfTest.ts`
- Docs: `docs/council-execution-bridge-stage-1.md`, `docs/council-execution-bridge-verification.md`, `docs/council-execution-rollback-plan.md`
- Output when enabled: `reports/council_execution/dry_run_intents.jsonl` and `reports/council_execution/rejected_intents.jsonl`
- New event: `EXECUTION_INTENT`

Safety boundary:

- Stage 1 is dry-run audit only.
- `EXECUTION_INTENT.execution_allowed=false` is mandatory.
- `EXECUTION_INTENT.approved_for_live=false` is mandatory.
- The bridge does not call OKX.
- The bridge does not call the Python Trade Engine.
- Stage 2 simulated trading still requires separate validation evidence and explicit human approval.

This workspace now includes a project-local portable Node.js under `.tools/` for validation. Standard commands still work when Node.js is on PATH:

```powershell
npm install
npm run typecheck
npm run selftest:bridge -w backend
npm run selftest:council -w backend
npm run selftest:learning -w backend
npm run build
```

## Previous Update - 2026-06-28 V4.2 Multi-Agent Strategy Council

AI Trader Documentary OS has been extended to V4.2 with a shadow-only Multi-Agent Strategy Council:

- Backend council modules: `backend/src/agents/`
- Internal agents: ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, ChiefArbiter
- Council flow: Market -> Perception -> Mind State -> Existing Decision -> Agent Proposals -> Critiques -> Conflict -> Vote -> Risk Veto -> Arbiter -> Shadow Candidate -> Counterfactual -> Learning -> Memory -> Stream -> UI
- New events: `AGENT_PROPOSAL`, `AGENT_CRITIQUE`, `COUNCIL_VOTE`, `COUNCIL_CONFLICT_UPDATE`, `RISK_VETO`, `ARBITER_DECISION`, `EXECUTION_CANDIDATE`, `EXECUTION_INTENT`, `AGENT_MEMORY_WRITE`, `AGENT_LEARNING_UPDATE`, `AGENT_ERROR`
- Frontend panels: Multi-Agent Council, Debate Timeline, Conflict Viewer, Vote Matrix, Risk Veto Banner, Arbiter Decision, Agent Memory, Agent Performance
- ADR: `docs/adr/0014-multi-agent-strategy-council-v4-2.md`
- Docs: `docs/multi-agent-council.md`, `docs/agent-event-contracts.md`, `docs/risk-veto-system.md`, `docs/arbiter-decision-rules.md`, `docs/frontend-agent-ui.md`

Safety boundary:

- V4.2 is shadow-only by default.
- No individual agent can execute trades.
- `EXECUTION_CANDIDATE` is an auditable candidate event, not live execution permission.
- RiskSentinel veto, Safe Promotion Gate, execution validation, and human approval remain required.
- It does not modify the existing Python Trade Engine, OKX order execution, `execution_allowed`, `sampling_mode`, or `simulated_trading`.

Run after installing Node.js 20+:

```powershell
npm install
npm run typecheck
npm run selftest:council -w backend
npm run dev
```

## Previous Update - 2026-06-28 V4.1 Learning + Evolution Loop

AI Trader Documentary OS has been upgraded to V4.1 shadow learning:

- Backend learning modules: `backend/src/learning/`
- Closed loop: Market -> Perception -> Mind State -> Decision -> Outcome -> Counterfactual -> Reward -> Learning Update -> Strategy Version -> Promotion Gate -> Memory
- New events: `OUTCOME_EVENT`, `LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, `PROMOTION_GATE_EVENT`
- Frontend panels: Learning Audit, Strategy Evolution Tree, Failure Replay
- ADR: `docs/adr/0013-learning-evolution-loop-v4-1.md`
- Event contracts: `docs/event-contracts-v4.md`

Safety boundary:

- V4.1 learning is shadow-only.
- It does not modify the existing Python Trade Engine.
- It does not modify OKX order execution, `execution_allowed`, `sampling_mode`, or `simulated_trading`.
- `executionApproved=false` and promotion gate approval remains blocked until a future ADR and explicit human approval.

Run after installing Node.js 20+:

```powershell
npm install
npm run typecheck
npm run selftest:learning -w backend
npm run dev
```

## Previous Update - 2026-06-28 V4.0-AC

AI Trader Documentary OS V4 monorepo scaffold has been generated as a standalone real-time event-driven system:

- Shared core: `core/`
- Backend engine: `backend/`
- WebSocket stream gateway: `stream-gateway/`
- React observer UI: `frontend/`
- V4 docs: `docs/ai-trader-documentary-os-v4.md`, `docs/event-contracts-v4.md`
- ADR: `docs/adr/0012-ai-trader-documentary-os-v4-monorepo.md`

Run after installing Node.js 20+:

```powershell
npm install
npm run dev
```

This V4 scaffold is independent from the current Python strategy runtime. It does not modify Trade Engine, simulated sampling, live/demo settings, or order execution.

Regime Intelligence Layer v1 (Rule-Based) has been refined as the first core V4.0 module:

- Core modules: `src/regime/regime_features.py`, `src/regime/regime_classifier.py`, `src/regime/regime_utils.py`, `src/regime/regime_reporter.py`
- Batch entry: `scripts/run_regime_classifier.py`
- Outputs: `策略交易日志/training_dataset.csv`, `策略交易日志/regime_samples.jsonl`, `策略交易日志/regime_report.md`, `策略交易日志/regime_report.json`
- Current report run: 459 samples, regime coverage 100%, unknown rate 0%, classifier exceptions 0

This layer is labeling-only. It does not predict price, does not place orders, does not modify Trade Engine, and does not change `execution_allowed`, `sampling_mode`, or `simulated_trading`.

Dual Core Arbitrage Evolver V4.0-AC, Regime-Guided Evolution Engine, is implemented as a shadow/backtest/candidate-only research layer:

- Regime Intelligence: `src/regime/`
- Strategy Genome configs: `strategy_genomes/`
- Evolution Engine: `src/evolution/`
- Scripts: `scripts/run_regime_classifier.py`, `scripts/run_evolution_cycle.py`, `scripts/analyze_evolution_results.py`
- Reports: `策略交易日志/regime_report.*`, `evolution_fitness_report.*`, `evolution_selection_report.*`, `promotion_gate_report.*`, `evolution_analysis_report.*`

V4.0-AC does not place orders, does not bypass Trade Engine, and does not change live/demo execution thresholds.

## Latest Update - 2026-06-28 Sampling Data Quality

Dual Core Arbitrage Evolver V3.1 now has a sampling data-quality layer on top of ADR-0010:

- Future Return Labeler: `src/dataset/future_return_labeler.py`
- Sampling Dataset Report: `scripts/analyze_sampling_dataset.py`
- Dedup and regime bucket tracking in `runtime/dual_core_sampling_budget.json`
- Structured block reasons expanded into `training_dataset.csv`
- Trade Engine safety assertions that reject `shadow_trade` and `sampling_only` sources before order execution

This update improves shadow/sampling dataset quality. It does not relax the real Trade Engine thresholds or increase the intended real/demo order frequency.

This project does not rely on chat history as long-term memory. New Codex / AI sessions must start from project files.

## Start Here

Read these before development:

1. `CONSTITUTION.md`
2. `project_memory/README.md`
3. `project_memory/CURRENT_STATUS.md`
4. `project_memory/NEXT_TASK.md`
5. `project_memory/DECISIONS.md`
6. `project_memory/RULES.md`

For architecture or strategy work, also read:

- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`
- `docs/adr/0010-sampling-shadow-dataset-architecture.md`
- `knowledge/README.md`
- `project_memory/API_MAP.md`
- `project_memory/AGENTS.md`

## Current System

- Main UI: Mission Control, a read-only AI observation and risk explanation terminal.
- Main strategy: Dual Core Arbitrage Evolver V3.1 on OKX simulated trading.
- Current architecture: Agent + Event + Service + Memory.
- Current strategy refactor: ADR-0010 accepted and implemented with Trade Engine, Sampling Engine, Shadow Trade Engine, and Dataset Builder.
- Live trading remains forbidden unless explicitly approved by a human and production safety gates are satisfied.

## Common Commands

```powershell
python scripts/run_mission_control.py
python scripts/run_dual_core_arbitrage_evolver_v3.py --sampling-mode
python scripts/run_dual_core_strategy_supervisor.py
python scripts/run_regime_classifier.py
python scripts/run_evolution_cycle.py
python scripts/analyze_evolution_results.py
python src/dataset/future_return_labeler.py --price-csv path\to\future_prices.csv
python scripts/analyze_sampling_dataset.py
python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

## Key Outputs

Correct current paths:

- `策略交易日志/events.jsonl`: main event stream.
- `策略交易日志/shadow_samples.jsonl`: ADR-0010 shadow samples, never executable orders.
- `策略交易日志/training_dataset.csv`: unified training dataset rows.
- `策略交易日志/sampling_dataset_report.md`: sampling data-quality report.
- `策略交易日志/sampling_dataset_report.json`: machine-readable sampling report.

- `策略交易日志/events.jsonl`: main event stream.
- `策略交易日志/shadow_samples.jsonl`: ADR-0010 shadow samples, never executable orders.
- `策略交易日志/training_dataset.csv`: unified training dataset rows.
- `runtime/dual_core_sampling_budget.json`: daily sampling budget counter.
- `runtime/strategy_runtime_state.json`: strategy runtime state.
