# Next Task

## Next Task During OKX Demo 24H Paper Trading Test

OKX Demo 24H is currently running as `RUNNING_OKX_DEMO_24H_PAPER_TRADING_TEST`.

Primary next step:
1. Keep observing PID `8636` until the 24 hour target is reached around 2026-06-30 05:37:57 local time.
2. Periodically run `python -B scripts\sample_okx_demo_24h_paper_trading_test.py`.
3. Confirm safety flags remain demo-only: `OKX_SIMULATED_TRADING=1`, `OKX_DEMO_ONLY=1`, `OKX_REAL_TRADING_DISABLED=1`, `OKX_LIVE_TRADING_DISABLED=1`, `live_execution=false`, `approved_for_live=false`.
4. Track `order`, `fill`, `position_opened`, `position_heartbeat`, exceptions, reconnects, and any OKX rejection events.
5. At the end of 24 hours, create the final OKX demo 24H acceptance report.

Do not do next:
1. Do not stop PID `8636` unless safety is violated or the user asks.
2. Do not switch to OKX real/live trading.
3. Do not set `OKX_SIMULATED_TRADING=0`.
4. Do not set `OKX_PRODUCTION_CONFIRM=YES`.
5. Do not declare the 24 hour test complete before the duration is actually reached.
6. Do not claim live trading readiness.
7. Do not add UI execution, approval, strategy mutation, or learning promotion controls.

Useful commands:
```powershell
python -B scripts\sample_okx_demo_24h_paper_trading_test.py
Get-CimInstance Win32_Process -Filter "ProcessId=8636" | Select-Object ProcessId,CommandLine,CreationDate,WorkingSetSize | Format-List
Get-Content -Tail 120 -LiteralPath '策略交易日志\events.jsonl'
```

Reference artifacts:
- `docs/acceptance/okx-demo-24h-paper-trading-running-report.md`
- `runtime/okx_demo_24h_paper_trading_state.json`
- `reports/okx_demo_24h/samples.jsonl`
- `reports/okx_demo_24h/okx_demo_24h_start_20260629-053757.json`

## Next Task After UI-3 Mission Control Layout Contract Rewrite

UI-3 is partially accepted as `PARTIAL_ACCEPTED_UI3`.

Primary next step:
1. Continue with UI-4 visual-density and readability polish on top of `MissionControlPageV3`.
2. Focus UI-4 on the remaining visible issues: central narrative polish, right-column summary density, bottom episode card readability, richer AI avatar treatment, and market chart quality.
3. Keep `MissionControlPageV3` as the default UI.
4. Keep `MISSION_CONTROL_USE_LEGACY_UI=1` as the legacy fallback.
5. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default outside explicit observation runs.
6. Preserve Stage 1.5 replay/local fallback and Stage 2A/2B/2C/2D safety boundaries.
7. Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.

Do not do next:
1. Do not add trading buttons.
2. Do not add approval buttons.
3. Do not add strategy control buttons.
4. Do not add learning promotion controls.
5. Do not call OKX from PySide UI or live overlay.
6. Do not call Python Trade Engine.
7. Do not POST `/events`.
8. Do not call `/execute`, `/orders`, or `/trade`.
9. Do not make agent switching mutate backend strategy.
10. Do not stop, restart, modify, clean up, or depend on SIM-2 unless a future stage explicitly requests a safe observer.
11. Do not declare live trading readiness.

Useful validation commands:
```powershell
python -m unittest tests.test_mission_control_layout_contract_v3
python -m unittest tests.test_mission_control_agent_switching
python -m unittest tests.test_mission_control_ui2_readability
python -m unittest tests.test_desktop_client
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Reference report:
- `docs/acceptance/mission-control-layout-v3-rewrite-report.md`

## Next Task After SIM-2 Two-Hour Live Observation

SIM-2 completed the requested two-hour run but is accepted only as `PARTIAL_ACCEPTED_SIM_2`.

Primary next step:
1. Fix the two read-only PySide regression failures that blocked full SIM-2 acceptance.
2. Re-run the focused failing tests:
   - `python -m unittest tests.test_pyside_v4_live_view_model_overlay`
   - `python -m unittest tests.test_pyside_v4_replay_adapter`
3. Re-run `python -m unittest discover -s tests`.
4. Re-run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`.
5. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default outside explicit observation runs.
6. Keep Mission Control read-only and observation-only.

Do not do next:
1. Do not add trading buttons.
2. Do not add approval buttons.
3. Do not add strategy control buttons.
4. Do not add learning promotion controls.
5. Do not call OKX from PySide UI or live overlay.
6. Do not call Python Trade Engine.
7. Do not POST `/events`.
8. Do not call `/execute`, `/orders`, or `/trade`.
9. Do not declare live trading readiness.
10. Do not introduce V5.

SIM-2 evidence:
- `docs/acceptance/sim2-two-hour-live-observation-report.md`
- `reports/acceptance/sim2-two-hour-live-observation.json`
- `reports/ui/sim2/mission_control_sim2_t000.png`
- `reports/ui/sim2/mission_control_sim2_t030.png`
- `reports/ui/sim2/mission_control_sim2_t060.png`
- `reports/ui/sim2/mission_control_sim2_t090.png`
- `reports/ui/sim2/mission_control_sim2_t120.png`

## Next Task After UI-2 Mission Control Readability Agent Switching

UI-2 is complete and accepted as `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.

Primary next step:
1. Plan future UI-3 polish only if needed.
2. Keep Mission Control read-only and observation-only.
3. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default.
4. Preserve Stage 1.5 replay/local fallback and Stage 2A/2B/2C/2D safety boundaries.
5. Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.
6. Do not stop, restart, modify, or clean up SIM-2 while it is running.
7. Treat Stage 2D smoke as deferred whenever it could interfere with SIM-2.

Do not do next:
1. Do not add trading buttons.
2. Do not add UI approval of `EXECUTION_CANDIDATE`.
3. Do not call OKX from PySide UI or live overlay.
4. Do not call Python Trade Engine.
5. Do not POST `/events`.
6. Do not call `/execute`, `/orders`, or `/trade`.
7. Do not make agent switching mutate backend strategy.
8. Do not modify strategy versions or learning parameters.
9. Do not declare live trading readiness, full real-time desktop mode, or SIM-2 completion from UI-2 alone.

Useful validation commands:
```powershell
python -m unittest tests.test_mission_control_ui2_readability
python -m unittest tests.test_mission_control_agent_switching
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Reference report:
- `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`

## Next Task After UI-1 Mission Control Information Hierarchy Polish

UI-1 is complete and accepted as `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.

Primary next step:
1. Plan future UI-2 polish only if needed.
2. Keep Mission Control read-only and observation-only.
3. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default.
4. Preserve Stage 1.5 replay/local fallback and Stage 2A/2B/2C/2D safety boundaries.
5. Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.
6. Do not stop, restart, modify, or clean up SIM-2 while it is running.
7. Treat Stage 2D smoke as deferred whenever it could interfere with SIM-2.

Do not do next:
1. Do not add trading buttons.
2. Do not add UI approval of `EXECUTION_CANDIDATE`.
3. Do not call OKX from PySide UI or live overlay.
4. Do not call Python Trade Engine.
5. Do not POST `/events`.
6. Do not call `/execute`, `/orders`, or `/trade`.
7. Do not modify strategy versions or learning parameters.
8. Do not declare full real-time desktop mode or live trading readiness.

Useful validation commands:
```powershell
python -m unittest tests.test_mission_control_ui_polish
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Reference report:
- `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`

## Next Task After Stage 2D PySide Live Reliability Hardening

Stage 2D is complete and accepted as `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`.

Primary next step:
1. Plan future SIM-2 / Stage 2E validation only.
2. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default.
3. Keep PySide Mission Control read-only and observation-only.
4. Preserve Stage 1.5 `/replay`, `LOCAL_EVENT_FILE`, and Python snapshot fallback.
5. Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.

Do not do next:
1. Do not add trading buttons.
2. Do not add UI approval of `EXECUTION_CANDIDATE`.
3. Do not call OKX from PySide live overlay/session.
4. Do not call Python Trade Engine.
5. Do not POST `/events`.
6. Do not call `/execute`, `/orders`, or `/trade`.
7. Do not modify strategy versions or learning parameters.
8. Do not declare full real-time desktop mode complete until a separate Stage 2E/SIM acceptance passes.

Useful validation commands:
```powershell
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10
```

Reference report:
- `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`

## Next Task After Stage 2C PySide Live ViewModel UI Overlay

Stage 2C is complete and accepted as `ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY`.

Primary next step:
1. Begin only Stage 2D: reconnect/backoff/degraded hardening for the read-only live observation path.
2. Keep `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` as the default.
3. Add heartbeat, reconnect backoff, stale detection, degraded cached labeling, and safe shutdown only.
4. Preserve Stage 1.5 `/replay` and `LOCAL_EVENT_FILE` fallback.
5. Keep `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` audit-only.

Do not do next:
1. Do not add trading buttons.
2. Do not add UI approval of `EXECUTION_CANDIDATE`.
3. Do not call OKX from PySide live overlay/session.
4. Do not call Python Trade Engine.
5. Do not POST `/events`.
6. Do not call `/execute`, `/orders`, or `/trade`.
7. Do not modify strategy versions or learning parameters.
8. Do not declare full real-time desktop mode complete until Stage 2E E2E acceptance passes.

Useful validation commands:
```powershell
python -m unittest tests.test_pyside_v4_live_ws_client
python -m unittest tests.test_pyside_v4_live_event_cache
python -m unittest tests.test_pyside_v4_live_event_cache_bridge
python -m unittest tests.test_pyside_v4_live_view_model_overlay
python -m unittest tests.test_pyside_v4_live_ui_integration
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Reference report:
- `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`

## Next Task After Stage 2B PySide Live Event Cache Integration

Stage 2B is complete and accepted as `ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION`.

Primary next step:
1. Begin only Stage 2C: MissionControlViewModel Overlay.
2. Stage 2C may map cached live events into a view-model overlay with `V4_LIVE_WS_EVENT` source labels.
3. Stage 2C must preserve Python snapshot as the base source.
4. Stage 2C must preserve Stage 1.5 `/replay` and `LOCAL_EVENT_FILE` fallback.
5. Stage 2C must keep live WebSocket disabled by default unless explicitly enabled through environment variables.

Do not do next:
1. Do not add trading buttons.
2. Do not add UI approval of `EXECUTION_CANDIDATE`.
3. Do not call OKX from PySide live adapter.
4. Do not call Python Trade Engine.
5. Do not POST `/events`.
6. Do not call `/execute`, `/orders`, or `/trade`.
7. Do not modify strategy versions or learning parameters.
8. Do not declare full real-time desktop mode complete until Stage 2E E2E acceptance passes.

Useful validation commands:
```powershell
python -m unittest tests.test_pyside_v4_live_ws_client tests.test_pyside_v4_live_event_cache
python -m unittest tests.test_pyside_v4_live_event_cache_bridge
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

## Next Task After Stage 2A PySide Live WebSocket Client Skeleton

Stage 2A is complete and accepted as `ACCEPTED_STAGE_2A_CLIENT_SKELETON`.

Primary next step:
1. Begin only Stage 2B: Live Event Cache Integration.
2. Stage 2B may merge live WebSocket events into an event cache with event id dedupe and source labels.
3. Stage 2B must preserve Stage 1.5 replay fallback.
4. Stage 2B must keep live WebSocket disabled by default unless explicitly enabled through environment variables.
5. Stage 2B must still not update PySide UI panels.
6. Stage 2B must still not connect live overlay into `MissionControlViewModel`; that belongs to Stage 2C.

Do not do next:
1. Do not connect PySide UI to live events yet.
2. Do not modify UI panels.
3. Do not modify Mission Control visual layout.
4. Do not call OKX from the live WebSocket adapter.
5. Do not call Python Trade Engine.
6. Do not POST `/events`.
7. Do not call `/execute`, `/orders`, or `/trade`.
8. Do not allow UI to approve `EXECUTION_CANDIDATE`.
9. Do not modify strategy versions or learning parameters.
10. Do not declare full real-time desktop mode complete.

Useful validation commands:
```powershell
python -m unittest tests.test_pyside_v4_live_ws_client
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

## Next Task After ADR-0017 PySide Live WebSocket Read-Only Observer

1. User should review ADR-0017:
   - `docs/adr/0017-pyside-live-websocket-readonly-observer.md`
2. User should review the ADR report:
   - `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`
3. Do not implement Stage 2 until ADR-0017 is explicitly accepted.
4. If accepted, begin only Stage 2A:
   - Live WebSocket Client Skeleton
   - connect only to `/ws`
   - subscribe only to read-only channels
   - record status only
   - do not connect to UI
5. Keep live WebSocket disabled by default through `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
6. Preserve Stage 1.5 `/replay` and `LOCAL_EVENT_FILE` fallback.
7. Do not change strategy, OKX, Python Trade Engine, execution bridge, learning promotion, UI trading controls, or `EXECUTION_CANDIDATE` approval.

## Next Task After Mission Control Framework Proportion Refinement

1. User should visually inspect the running Mission Control PID `28408`.
2. Confirm whether the large frame now feels close enough to the original reference image:
   - top status bar
   - left profile / vitals / holding / watchlist / current episode preview
   - center AI narrative / timeline / market cognition / episode replay
   - right risk / behavior / exception / learning / counterfactual / council stack
3. If the user still reports missing content, adjust only UI density, panel heights, text truncation, or responsive breakpoints.
4. Do not add trade buttons.
5. Do not change OKX order paths, Python Trade Engine, strategy execution, learning promotion, V4 replay safety, or ADR-0015 dry-run audit boundaries.
6. Current visual evidence:
   - `reports/ui/mission_control_v4_layout_pass_5.png`
   - `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`

## Next Task After Mission Control Layout Proportion Pass

1. User should visually inspect the running Mission Control PID `28004`.
2. Confirm the large frame now matches the reference direction:
   - top status bar
   - left AI profile / vitals / holdings / watchlist
   - center documentary stage
   - right monitoring/audit stack
   - center-bottom episode replay
3. If anything is still too cramped, adjust only display density, text shortening, or panel heights.
4. Do not add trade buttons.
5. Do not change strategy execution, OKX order paths, Python Trade Engine, V4 replay safety, learning promotion, or `EXECUTION_CANDIDATE` handling.
6. Current visual evidence: `reports/ui/mission_control_v4_layout_pass_2.png`.

## Next Task After PySide V4 Replay E2E Acceptance

Stage 1.5 is complete. The real V4 Gateway `/replay` -> PySide Mission Control read-only path has passed E2E acceptance.

Primary next step:
1. Visually inspect the desktop Mission Control window and confirm V4 replay source labels are understandable in:
   - AI 自述 / 实时旁白
   - 决策时间线
   - 反事实摘要
   - Multi-Agent Council
   - 学习审计
   - 剧集回放 / 决策日志
2. Use the latest acceptance evidence:
   - `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`
   - `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`
3. Keep PySide Stage 1 read-only:
   - no WebSocket subscription
   - no POST `/events`
   - no `/execute`, `/orders`, `/trade`
   - no OKX call from the V4 adapter
   - no Python Trade Engine call
   - no strategy mutation
   - no learning promotion
   - no `EXECUTION_CANDIDATE` approval
4. If live V4 WebSocket observation is desired, create and accept a new Stage 2 ADR before implementation.
5. If product UI refinements are needed, only improve display/labels/readability; do not add trading controls or execution commands.

Validation commands to keep using:
```powershell
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

## Next Task After Mission Control Single Window Fix

1. User should open `C:\Users\Administrator\Desktop\Mission Control.lnk` and confirm only one Mission Control observation window appears.
2. If more windows appear again, first run the top-level Qt/Windows window enumeration before changing UI code.
3. Keep `MetricCard.caption` and future dynamic child widgets attached to a parent layout even when hidden or empty.
4. Do not create hidden labels/widgets that are only conditionally inserted into layouts after initialization.
5. Continue keeping Mission Control read-only:
   - no buy/sell/open/close buttons
   - no OKX order calls
   - no Python Trade Engine calls
   - no learning or strategy mutation from UI
6. Preserve current runtime unless explicitly asked:
   - Mission Control PID `15336`
   - Dual Core supervisor PID `27436`
   - Dual Core strategy PID `14704`
7. Known baseline issue remains: global `git` is not on PATH, so `git status` / `git diff` are still unavailable.

## Next Task After Legacy Desktop Terminal Removal

1. Visually open desktop `Mission Control` shortcut and confirm the white-blue `MissionControlPage` appears.
2. If any old-looking manual trading / debug terminal appears, treat it as a wrong external shortcut or stale process; do not restore old code.
3. Keep `src/trading_system/desktop/` as compatibility only.
4. Do not recreate `src/trading_system/desktop/services/` or `src/trading_system/desktop/models.py`.
5. New UI work belongs in `src/trading_system/mission_control/`.
6. Shared non-UI market data belongs in `src/trading_system/shared/`.
7. Runtime/strategy helpers belong in `src/trading_system/live/`.
8. Do not add buy/sell/open/close controls to Mission Control.
9. Treat `E:\ai\策略软件` as backup-only. Do not write new outputs there unless the user explicitly asks for backup export.
10. Keep only one desktop project shortcut: `Mission Control.lnk`.

## Next Task After Mission Control Entry-Point Correction

1. Check the visible desktop windows.
2. The correct current UI is launched by `python scripts/run_mission_control.py` and should show the white-blue `MissionControlPage`.
3. If a dark/old `OKX BTC/ETH strategy visualization terminal` window is visible, close that old window; it is the legacy desktop client.
4. `scripts/run_desktop_client.py` now launches the new Mission Control app only.
5. There is no legacy desktop terminal mode.

## Next Task After PySide Read-Only V4 Replay Adapter

Primary next step:
1. Visually inspect the real desktop Mission Control window and confirm the V4 replay source labels appear in the narrative/council/counterfactual/episode areas.
2. Confirm that fallback behavior is understandable when gateway `/replay` is unavailable. Current offscreen smoke showed `LOCAL_EVENT_FILE: Stage 1 audit replay`.
3. If live V4 data is needed beyond replay, draft a new ADR for PySide Stage 2 live WebSocket observation. Do not implement WebSocket without ADR acceptance.

Do not do next:
1. Do not connect PySide UI to live execution.
2. Do not connect PySide UI to simulated execution.
3. Do not add trade buttons.
4. Do not let PySide approve or consume `EXECUTION_CANDIDATE` as an action.
5. Do not call OKX from the V4 adapter.
6. Do not call Python Trade Engine from PySide.
7. Do not mutate strategy versions or learning parameters from PySide.
8. Do not change ADR-0015 Stage 1 dry-run audit boundary.

If OKX read-only account/market data is temporarily needed in PySide:
- It now requires explicit opt-in via `MISSION_CONTROL_ALLOW_OKX_READS=1`.
- This must remain read-only observation and must not become an order path.

## Next Task After Engineering Baseline Stabilization

Primary next step:
1. Draft an ADR for a PySide read-only V4 event adapter.
2. The adapter design must be read-only observation only.
3. Do not implement or start the adapter until the ADR is accepted.
4. Do not connect PySide UI to live execution, simulated execution, OKX order paths, Python Trade Engine, `execution_allowed`, `sampling_mode`, or `simulated_trading`.
5. Preserve ADR-0015 Stage 1 as dry-run audit only.

Before larger implementation work:
1. Repair repository metadata so `git status` and `git diff` can be trusted.
2. Current blocker: global `git` is not on PATH and `.git` is empty with no `.git/HEAD`.
3. Continue using project-local Node/npm through:
   ```powershell
   . .\scripts\use_local_node.ps1
   ```
4. Re-run baseline smoke when needed:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_v4_smoke.ps1
   ```
5. Use latest baseline report as evidence:
   `docs/acceptance/baseline-stabilization-2026-06-28.md`.

## Next Task After Mission Control V4 UI Pass

1. Visually inspect the running desktop Mission Control window, PID `7880`.
2. Confirm the default startup screen is the new white-blue AI Trader Documentary OS V4 UI, not the old engineering dashboard.
3. Check the main regions on a normal desktop display:
   - top status bar
   - left AI profile / vitals / positions / watchlist
   - center narrative / decision timeline / market perception map
   - right risk / learning / behavior / anomaly / counterfactual / council summary
   - bottom episode timeline
4. If the real desktop still shows an old window, close the old Mission Control process and restart:
   `python scripts/run_mission_control.py`
5. Keep future UI work read-only and explanatory. Do not add buy/sell/open/close buttons.
6. If adding real V4.2 council stream data into the PySide6 desktop later, do it as read-only event visualization. Do not connect council output to execution.
7. Continue leaving ADR-0015 at Stage 1 dry-run audit only unless the user explicitly confirms a future Stage 2.
8. Preserve existing Dual Core supervisor PID `27436` and strategy PID `14704` unless the user asks to restart them.

## Next Task: Verify ADR-0015 Stage 1 Dry-Run Bridge

1. Keep Stage 1 dry-run only.
2. Do not enable Stage 2 simulated trading.
3. Do not add `SIMULATED_ORDER` or any simulated order event in Stage 1.
4. Do not connect `EXECUTION_INTENT` or `EXECUTION_CANDIDATE` to Python Trade Engine or OKX order execution.
5. If running the V4 backend with bridge auditing, use only:
   - `COUNCIL_EXECUTION_BRIDGE_ENABLED=true`
   - `COUNCIL_EXECUTION_MODE=dry_run`
   - `COUNCIL_EXECUTION_KILL_SWITCH=false`
6. Verify generated audit files:
   - `reports/council_execution/dry_run_intents.jsonl`
   - `reports/council_execution/rejected_intents.jsonl`
7. Every intent must contain:
   - `dry_run=true`
   - `execution_allowed=false`
   - `approved_for_live=false`
   - `risk_controls.okx_call_allowed=false`
   - `risk_controls.trade_engine_call_allowed=false`
8. Run:
   - `npm run typecheck`
   - `npm run selftest:bridge -w backend`
   - `npm run selftest:council -w backend`
   - `npm run selftest:learning -w backend`
   - `npm run build`
9. Review Stage 1 replay evidence:
   - `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`
   - `reports/council_execution/stage1_replay_2026-06-28T12-46-33-010Z/verification-summary.md`
10. Run and record a rollback drill using `runtime/council_execution_kill_switch.json`.
11. Stage 2 simulated trading requires a new explicit user confirmation after Stage 1 replay evidence and rollback drill are complete.

## Next Task After V4.2 Multi-Agent Strategy Council

1. Install Node.js 20+ and npm 10+ or add them to PATH.
2. Run:
   - `npm install`
   - `npm run typecheck`
   - `npm run selftest:council -w backend`
   - `npm run build`
   - `npm run dev`
3. Verify stream flow in V4 UI:
   - `AGENT_PROPOSAL` appears after the existing `DECISION_EVENT`.
   - `AGENT_CRITIQUE` appears after proposals.
   - `COUNCIL_CONFLICT_UPDATE` and `COUNCIL_VOTE` arrive before `RISK_VETO`.
   - `ARBITER_DECISION` arrives after `RISK_VETO`.
   - optional `EXECUTION_CANDIDATE` is shown as blocked shadow-only, not live approval.
4. Verify safety fields:
   - execution candidates show `shadow_mode=true`.
   - execution candidates show `approved_for_live=false`.
   - strategy versions show `executionApproved=false` and `approved_for_live=false`.
   - frontend never renders council output as executable permission.
5. Keep V4.2 independent from the existing Python Trade Engine. Any future bridge from council decisions to execution requires a new ADR, validation evidence, rollback design, and explicit human approval.
6. Continue monitoring the existing Python simulated sampling strategy separately; do not stop or restart it unless the user asks.

## Next Task After V4.1 Learning + Evolution Loop

1. Install Node.js 20+ and npm 10+ or add them to PATH.
2. Run:
   - `npm install`
   - `npm run typecheck`
   - `npm run selftest:learning -w backend`
   - `npm run build`
   - `npm run dev`
3. Verify stream flow in V4 UI:
   - `OUTCOME_EVENT` appears after `DECISION_EVENT`.
   - `COUNTERFACTUAL_EVENT` appears after `OUTCOME_EVENT`.
   - `LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, and `PROMOTION_GATE_EVENT` arrive in frontend store.
   - Learning Audit, Strategy Evolution Tree, and Failure Replay render without layout overflow.
4. Confirm safety fields remain blocked:
   - strategy versions show `executionApproved=false`.
   - promotion gate shows `approved=false`.
   - frontend displays execution as blocked, not approved.
5. Keep V4.1 independent from existing Python Trade Engine. Any future bridge from V4.1 strategy versions to execution requires a new ADR and explicit human approval.
6. Continue monitoring existing Python simulated sampling strategy separately; do not stop or restart it unless the user asks.


## Next Task After V4 Monorepo Scaffold

1. Install Node.js 20+ and npm 10+ on this machine or add them to PATH.
2. Run:
   - `npm install`
   - `npm run typecheck`
   - `npm run build`
   - `npm run dev`
3. Open:
   - Gateway health: `http://localhost:8787/health`
   - Frontend: `http://localhost:5173`
4. Verify realtime flow:
   - backend emits `MARKET_TICK`
   - gateway replays and broadcasts events
   - frontend Zustand store updates `mindState`, `perception`, `decisions`, `memoryStream`, and `counterfactuals`
5. Keep V4 as observation/simulation only. Do not connect V4 decisions to the existing Trade Engine without a new ADR and explicit human approval.
6. If Chinese UI copy is required in the V4 React scaffold, add it through an i18n dictionary after confirming the local encoding/tooling path is stable.
7. Keep `core`, `backend`, and `stream-gateway` as CommonJS builds unless a future ADR explicitly changes the Node runtime/module strategy.
8. If V4 ever consumes existing Python strategy events, build a read-only adapter first; do not wire V4 `DECISION_EVENT` into Trade Engine without a new ADR and human approval.

## Next Task After Regime Intelligence Layer v1

1. Keep Regime Intelligence as labeling-only. Do not connect regime labels directly to order execution.
2. Continue accumulating samples in simulated sampling mode.
3. Fill `future_return_1h`, `future_return_4h`, and future spread-return labels only through the labeler/backfill flow when valid future price data is available.
4. Re-run:
   - `python scripts\run_regime_classifier.py`
   - `python scripts\run_evolution_cycle.py`
   - `python scripts\analyze_evolution_results.py`
5. Review `策略交易日志/regime_report.md` for regime distribution drift. Current dataset is mostly `breakout_preparation` and `liquidity_thin`; do not treat either as execution permission.
6. If future work exposes regime labels in Mission Control, keep the UI read-only and explanatory.

## Next Task After V4.0-AC Implementation

1. Keep V4.0-AC in shadow/backtest/candidate-only mode.
2. Review generated reports:
   - `策略交易日志/regime_report.md`
   - `策略交易日志/evolution_fitness_report.md`
   - `策略交易日志/evolution_selection_report.md`
   - `策略交易日志/promotion_gate_report.md`
   - `策略交易日志/evolution_analysis_report.md`
3. Because current filled labels are insufficient for promotion, continue accumulating labeled samples. Candidate count is currently 0.
4. Do not promote any genome to execution. A candidate is not execution permission.
5. If future work connects V4.0-AC outputs to Mission Control UI, keep it read-only and explanatory.

## Completed: ADR-0011 Confirmation

ADR-0011 was accepted by the user and V4.0-AC has been implemented. Keep this section as historical context only.

## Next Task After Sampling Data Quality Update

1. Restart the simulated Dual Core V3.1 sampling strategy so the new sampling data-quality code is loaded. Keep `OKX_SIMULATED_TRADING=1`; do not switch live trading.
2. After restart, verify `runtime/strategy_runtime_state.json` includes the new config values:
   - `sampling_dedup_window_seconds=300`
   - `sampling_max_samples_per_bucket_per_hour=10`
   - `enable_future_return_labeler=true`
   - `enable_sampling_dataset_report=true`
3. Watch `runtime/dual_core_sampling_budget.json` for:
   - `dedup_skipped_count`
   - `bucket_limit_skipped_count`
   - `samples_by_regime_bucket`
4. Run `python scripts\analyze_sampling_dataset.py` after new samples accumulate.
5. Run `python src\dataset\future_return_labeler.py --price-csv <future_price_csv>` only when future BTC/ETH price data is available. Without future price data, labels should remain `pending_future_return_fill`.

Do not relax `trade-cointegration-score=0.7`, real entry zscore, real cost coverage, loss stops, API cooldown, or the order execution path.

下一步：继续观察 ADR-0010 四层采样架构运行质量，重点检查 shadow sample / training dataset 是否持续稳定写入，并准备后续 future_return_1h / future_return_4h 标签补全方案。

当前确认的本地状态：

- Mission Control PID 22612，启动时间 2026-06-28 15:50:25，已加载最新版 UI。
- 旧 Dual Core supervisor PID 8512 已停止。
- 旧 Dual Core V3.1 sampling strategy PID 6180 已停止。
- 新 Dual Core supervisor PID 27436，启动时间 2026-06-28 16:32:39。
- 新 Dual Core V3.1 sampling strategy PID 14704，启动时间 2026-06-28 16:32:39。
- ADR-0010 已进入运行态。
- 策略仍在模拟盘 sampling mode，临时参数仍为 `--sampling-min-entry-z 0.56`、`--sampling-max-entry-z 0.84`、`--cost-coverage-multiple 0.35`。
- OKX 模拟盘观察仓已清空，`open_positions=[]`。

持仓卡当前口径：

- 空仓显示“无持仓”。
- 开仓时“持仓金额”显示 USDT 名义金额，不显示合约张数作为主字段。
- 涨跌幅标签为 `OKX日涨跌`，优先使用 OKX ticker `sodUtc0`，fallback 才使用 `sodUtc8` / `open24h`。
- 风险显示 `风险分`，范围 1-100 分，分数越高越危险。
- 最近观察和 AI 剧本中，金额 / 名义金额 / 盈亏显示 USDT；收益率 / 成本率 / 4H 涨跌显示百分比。
- 公开行情优先刷新：即使账户/持仓接口短暂变慢，价格、OKX日涨跌和秒级更新时间也应先显示。
- 仍然不包含任何开仓、平仓、加仓、减仓按钮。

具体动作：

1. 用户继续观察 UI 是否有卡顿、字段空白或口径不一致。
2. 如仍需调整，只改 Mission Control 展示层，不改策略或执行逻辑。
3. 不要切换实盘，不要把 UI 观察仓作为策略样本结论。
4. 若用户确认满意，本口径保持为当前正式设置。

策略条件诊断后的建议：

- 不建议继续单纯降低 `entry_z`，因为当前主阻塞是 Engle-Granger / cointegration 门禁。
- 如果用户要提高成交量，应先提出方案并等待确认，例如采样模式下放宽 Engle-Granger、增加 near-miss shadow sample、或单独建立 trend sampling profile。
- 不要直接修改策略参数；任何进一步放宽都必须明确是模拟盘采样，不是实盘准入。

ADR-0010 当前状态：

- 已提出 `docs/adr/0010-sampling-shadow-dataset-architecture.md`。
- 状态为 Accepted。
- 已完成第一版代码实现和测试。
- 新增 `src/trading_system/live/sampling_architecture.py`。
- 新增 `tests/test_sampling_architecture.py`、`tests/test_dual_core_sampling_integration.py`。
- 新数据输出为 `策略交易日志/shadow_samples.jsonl`、`策略交易日志/training_dataset.csv`、`runtime/dual_core_sampling_budget.json`。

建议动作：

1. 继续观察 `events.jsonl` 中 `shadow_trade_sample_recorded` / `trade_sample_recorded` 的频率和字段完整性。
2. 定期抽查 `shadow_samples.jsonl` 中所有 shadow 样本是否 `execution_allowed=false`。
3. 检查 `training_dataset.csv` 是否持续累积 features / labels 行。
4. 设计 future_return_1h / future_return_4h 标签补全任务，但不要让 Dataset Builder 修改策略参数。
5. 后续如给 Mission Control 增加 shadow / dataset 可视化，只做观察，不加入交易按钮。
