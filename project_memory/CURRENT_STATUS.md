# Current Status

## 2026-06-29 对话与交付语言规则

用户已明确要求：以后对话、阶段说明、报告摘要和项目交接内容，除关键代码、命令、文件路径、环境变量、测试名、验收状态标识等必须保留原文的技术标识外，其余主体表述统一使用中文。若必须使用英文标题或英文主体词，应在后面补充中文备注，避免只给英文说明。

## 2026-06-29 OKX Demo 24H Paper Trading Test

Current result: `RUNNING_OKX_DEMO_24H_PAPER_TRADING_TEST`.

Started:
- Started OKX demo-only 24 hour paper trading test at 2026-06-29 05:37:57 local time.
- Active PID: `8636`.
- Command: `python -B scripts\run_okx_demo_autotrader_3d.py --duration-seconds 86400 --poll-seconds 15.0 --strategy-profile learning_sampler`.
- Expected completion: 2026-06-30 05:37:57 local time.

Gate check:
- Credential source: `OKX_API_* mapped demo-only by explicit user confirmation`.
- All OKX requests force `x-simulated-trading: 1`.
- OKX account balance read-only check passed with result code `0`.
- OKX account config read-only check passed with result code `0`.
- OKX raw `posMode`: `long_short_mode`.
- Normalized `OKX_POSITION_MODE`: `long_short`.

Safety:
- OKX demo only: YES.
- OKX simulated trading: YES.
- Real trading disabled: YES.
- live_execution: false.
- approved_for_live: false.
- UI read-only: YES.
- UI mutation requests: NO.
- This is not live trading readiness.

Observed demo-only events:
- OKX demo virtual orders were sent.
- OKX demo fills were observed.
- `position_opened` events were observed.
- As of the 2026-06-29 05:39:01 sample: `order=2`, `fill=35`, `position_opened=2`, `leverage_set=2`.

Artifacts:
- Running report: `docs/acceptance/okx-demo-24h-paper-trading-running-report.md`.
- Runtime state: `runtime/okx_demo_24h_paper_trading_state.json`.
- Samples: `reports/okx_demo_24h/samples.jsonl`.
- Start evidence: `reports/okx_demo_24h/okx_demo_24h_start_20260629-053757.json`.
- Strategy events: `策略交易日志/events.jsonl`.

Validation:
- `python -m py_compile scripts\run_okx_demo_autotrader_3d.py scripts\run_okx_demo_24h_paper_trading_test.py scripts\sample_okx_demo_24h_paper_trading_test.py scripts\stop_okx_demo_24h_paper_trading_test.py src\trading_system\execution\okx_client.py`: PASS.
- `python -m unittest tests.test_okx_client`: 9 tests OK.
- `python -B scripts\sample_okx_demo_24h_paper_trading_test.py`: PASS; PID `8636` running.
- `git status --short`: not run because `git` is not available in current PATH.

Do not claim yet:
- Do not claim the 24 hour test is complete.
- Do not claim real/live trading readiness.
- Do not switch to real OKX trading without explicit user approval.

## 2026-06-29 UI-3 Mission Control Layout Contract Rewrite

Current result: `PARTIAL_ACCEPTED_UI3`.

Completed:
- Added the V3 layout contract at `docs/ui/mission-control-layout-contract-v3.md`.
- Added `MissionControlPageV3` and made it the default Mission Control page.
- Preserved legacy fallback through `MISSION_CONTROL_USE_LEGACY_UI=1`.
- Rebuilt the main UI frame around a TARGET_REFERENCE_UI-style top bar, left AI dossier, center narrative stage, right monitoring stack, and bottom episode timeline.
- Added Chinese-first source labels and preserved hidden internal labels for diagnostics/tests.
- Kept agent switching UI-only for TraderAgent, ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, and ChiefArbiter.
- Added app style/font fallback in `MissionControlWindow` for direct test/screenshot instantiation.
- Generated V3 screenshots under `reports/ui/mission_control_layout_v3_*.png`.
- Created `docs/acceptance/mission-control-layout-v3-rewrite-report.md`.

Runtime behavior:
- Default UI: `MissionControlPageV3`.
- Legacy UI fallback: `MISSION_CONTROL_USE_LEGACY_UI=1`.
- Mission Control remains read-only and observation-only.
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` remains the default unless explicitly enabled.
- fallback, replay, degraded, stale, missing, and error states remain visibly distinct from live.
- Agent switching changes only local UI state and does not mutate backend strategy.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- PySide sends mutation requests: NO.
- UI exposes execution/approval/strategy mutation/learning promotion controls: NO.
- Agent switching sends network commands: NO.
- Agent switching mutates backend strategy: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display events.
- SIM-2 was not stopped, restarted, modified, cleaned up, or used as a runtime dependency.

Validation:
- `python -m unittest tests.test_mission_control_layout_contract_v3`: 5 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest tests.test_mission_control_ui2_readability`: 4 tests OK.
- `python -m unittest tests.test_desktop_client`: 4 tests OK.
- Stage 1.5 / 2A / 2B / 2C / 2D focused regressions passed.
- `python -m unittest discover -s tests`: 193 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Why partial:
- V3 is structurally much closer to TARGET_REFERENCE_UI, but not a strict 1:1 visual reproduction yet.
- Some right-column summaries, bottom scene cards, avatar quality, and market visualization still need UI-4 polish.

Next safe work:
- UI-4: continue visual-density/readability polish on top of `MissionControlPageV3`.
- Keep the read-only safety boundary and do not add execution, approval, strategy mutation, or learning promotion controls.

## 2026-06-29 SIM-2 Two-Hour Live Observation Acceptance

Current result: `PARTIAL_ACCEPTED_SIM_2`.

Completed:
- Ran the V4 Gateway / Backend / PySide live observation chain for 7207.312 seconds in simulated / shadow / read-only mode.
- Used the SIM-2 safe runner with an auto-selected free port and runner-owned PID cleanup only.
- Observed `V4_LIVE_WS_EVENT` flowing into Mission Control panels.
- Captured screenshots under `reports/ui/sim2/`.
- Created `docs/acceptance/sim2-two-hour-live-observation-report.md`.
- Created JSON evidence at `reports/acceptance/sim2-two-hour-live-observation.json`.

Runtime mode:
- sampling_mode: true.
- simulated_trading: true.
- shadow_mode: inferred_shadow_only.
- live_execution: false.
- approved_for_live: false.

Safety:
- Real orders placed: NO.
- OKX order path called: NO.
- Python Trade Engine execution called: NO.
- UI issued commands: NO.
- PySide POST `/events`: NO.
- PySide mutation requests: NO.
- learning promoted live strategy: NO.
- strategy approved_for_live: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only.

Why partial:
- The two-hour observation and safety boundary passed.
- Full acceptance was blocked because `python -m unittest discover -s tests` had 2 failures:
  - `tests.test_pyside_v4_live_view_model_overlay`
  - `tests.test_pyside_v4_replay_adapter`
- Project status check and Node selftests passed.

Next safe work:
- Fix the two read-only PySide test regressions before upgrading SIM-2 to full acceptance.
- Then continue UI-1/UI-3 style Mission Control readability and density work only if the read-only safety boundary remains preserved.
- Do not declare live trading readiness.

## 2026-06-29 UI-2 Mission Control Readability Agent Switching

Current result: `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.

Completed:
- Added read-only Mission Control agent switching in the AI dossier.
- Added `AgentProfile` directory for `TraderAgent`, `ConservativeGuardian`, `MomentumScout`, `ArbitrageSpecialist`, `ContrarianAnalyst`, `RiskSentinel`, and `ChiefArbiter`.
- Added selected-agent ViewModel fields and `with_selected_agent()` local display transform.
- Added right-side monitor tabs to reduce panel density.
- Improved selected-agent vitals, narrative, council/risk emphasis, learning/memory context, and episode framing.
- Generated UI-2 screenshots under `reports/ui/`.
- Added UI-2 readability and agent-switching tests.
- Created `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`.
- SIM-2 was not stopped, restarted, modified, cleaned up, or used as a screenshot source.

Runtime behavior:
- Mission Control remains read-only.
- Agent switching changes only local UI observation state.
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` remains the default.
- fallback, replay, degraded, stale, missing, and error states remain visibly distinct from live.
- Stage 1.5 replay/local fallback remains available.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- UI exposes execution/approval/strategy mutation/learning promotion controls: NO.
- Agent switching sends network commands: NO.
- Agent switching mutates backend strategy: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display events.

Validation:
- `python -m unittest tests.test_mission_control_ui2_readability`: 3 tests OK.
- `python -m unittest tests.test_mission_control_agent_switching`: 4 tests OK.
- `python -m unittest discover -s tests`: 186 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Stage 2D smoke runner was deferred in this UI-2 pass to avoid possible SIM-2 interference.

Next safe work:
- Future UI-3: long payload summarization and responsive polish.
- Future SIM-3 / Alpha-1 planning only if the read-only safety boundary is preserved.

## 2026-06-29 UI-1 Mission Control Information Hierarchy Polish

Current result: `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.

Completed:
- Unified Mission Control source-label display with Chinese-first visible badges while preserving internal labels.
- Deepened reference-image alignment for the white/ice-blue Mission Control layout.
- Improved panel hierarchy and visual density in TopStatusBar, AI profile, vitals, watchlist, AI self narrative, decision timeline, market perception, episode replay, counterfactual review, risk sentinel, learning audit, and AI internal committee.
- Added audit-only wording for `EXECUTION_CANDIDATE` and `EXECUTION_INTENT`.
- Added clearer `PROMOTION_GATE_EVENT` / learning-update display-only wording.
- Marked fallback charts as `回退图形 / 非实时行情`.
- Added UI-1 regression tests and acceptance report.
- Generated UI-1 screenshots under `reports/ui/`.
- SIM-2 was not stopped, restarted, modified, or cleaned up by UI-1.

Runtime behavior:
- Mission Control remains read-only.
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` remains the default.
- fallback, replay, degraded, stale, missing, and error states remain visibly distinct from live.
- Stage 1.5 replay/local fallback remains available.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- UI exposes execution/approval/strategy mutation/learning promotion controls: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display events.

Validation:
- `python -m unittest tests.test_mission_control_ui_polish`: 9 tests OK.
- `python -m unittest discover -s tests`: 179 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Stage 2D smoke runner was deferred in this UI-1 pass to avoid possible SIM-2 interference.

Next safe work:
- Future UI-2 payload-level Chinese copy polish and long-text wrapping.
- Future SIM-3 / Stage 2E planning only if the read-only safety boundary is preserved.

## 2026-06-29 PySide Live WebSocket Stage 2D Reliability Hardening

Current result: `ACCEPTED_STAGE_2D_RECONNECT_DEGRADED_HARDENING`.

Completed:
- Added heartbeat, stale detection, reconnect/backoff with jitter, reconnect max attempts, and expanded diagnostics to the read-only live WebSocket client.
- Added `RECONNECTING` and `STALE` state/source support.
- Updated live observation session degraded/fallback source labeling.
- Added read-only replay resync hook after successful reconnect.
- Added safe Stage 2D smoke runner.
- Added Stage 2D reconnect, degraded mode, and smoke runner safety tests.
- Added `docs/acceptance/pyside-live-websocket-stage2d-reconnect-degraded-hardening-report.md`.

Runtime behavior:
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` remains the default.
- Live WebSocket is not started unless explicitly enabled.
- When enabled, heartbeat, stale detection, reconnect/backoff, degraded cached labels, and safe close are available.
- Gateway-down fallback does not masquerade as live.
- Stage 1.5 replay/local fallback remains available.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- PySide sends mutation requests: NO.
- PySide can approve execution: NO.
- UI exposes execution/approval/strategy mutation/learning promotion controls: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display events.

Validation:
- `python -m unittest discover -s tests`: 170 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10`: PASS.

Next safe work:
- Future SIM-2 / Stage 2E planning while preserving read-only safety boundary.
- Do not add execution controls or mutation paths.

## 2026-06-29 PySide Live WebSocket Stage 2C ViewModel UI Overlay

Current result: `ACCEPTED_STAGE_2C_VIEWMODEL_UI_OVERLAY`.

Completed:
- Added `ReadOnlyV4LiveObservationSession`.
- Connected explicit live observation snapshots into `MissionControlViewModel`.
- Updated `MissionControlWindow` to keep Stage 1.5 replay fallback when live is disabled and to use live overlay only when explicitly enabled.
- Updated V4 event mapping for live/replay source labels, mind/perception events, risk/veto/audit display, and panel-visible source labels.
- Added Stage 2C ViewModel and UI integration tests.
- Added `docs/acceptance/pyside-live-websocket-stage2c-viewmodel-ui-overlay-report.md`.

Runtime behavior:
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` remains the default.
- Live WebSocket is not started unless explicitly enabled.
- When enabled, EventCache overlay can reach `MissionControlViewModel` and existing PySide panels.
- Source labels remain visible and are not faked: `V4_LIVE_WS_EVENT`, `V4_REPLAY_EVENT`, `DEGRADED_CACHED`, `LOCAL_EVENT_FILE`, `FALLBACK`, `MISSING`.
- Stage 1.5 replay/local fallback remains unchanged when live is disabled.
- Stage 2D reconnect/backoff hardening is not complete.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- PySide sends mutation requests: NO.
- PySide can approve execution: NO.
- UI exposes execution/approval/strategy mutation/learning promotion controls: NO.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display events.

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

Next safe work:
- Stage 2D: reconnect/backoff/degraded hardening for the read-only live observation path.
- Do not add execution controls or mutation paths.

## 2026-06-29 PySide Live WebSocket Stage 2B Event Cache Integration

Current result: `ACCEPTED_STAGE_2B_EVENT_CACHE_INTEGRATION`.

Completed:
- Accepted ADR-0017 for Stage 2A + Stage 2B only.
- Added `V4_LIVE_WS_EVENT` and `DEGRADED_CACHED` source labels in `src/trading_system/mission_control/v4_events/types.py`.
- Added `V4LiveEventCache` in `src/trading_system/mission_control/v4_events/event_cache.py`.
- Added `ReadOnlyLiveEventCacheBridge` in `src/trading_system/mission_control/v4_events/live_event_cache_bridge.py`.
- Updated `ReadOnlyV4LiveWebSocketClient` to optionally write normalized live events into an injected cache.
- Added `tests/test_pyside_v4_live_event_cache.py`.
- Added `tests/test_pyside_v4_live_event_cache_bridge.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2b-event-cache-integration-report.md`.

Runtime behavior:
- live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- live events can enter a dedicated read-only cache only when a caller explicitly injects that cache.
- replay + live events dedupe by event id.
- live source label wins for duplicate event ids.
- missing event ids get stable local ids.
- invalid timestamps use `received_at`.
- max cache size is enforced.
- degraded cached snapshots are labeled `DEGRADED_CACHED`.
- diagnostics include source/type distributions, conflict, malformed, unknown, and execution-audit counters.
- UI panels are not updated.
- `MissionControlViewModel` is not connected.
- Stage 1.5 replay and local file fallback remain unchanged.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- PySide sends mutation requests: NO.
- PySide can approve execution: NO.
- `EXECUTION_CANDIDATE` inbound remains audit-only.
- `EXECUTION_INTENT` inbound remains audit-only.

Validation:
- `python -m unittest tests.test_pyside_v4_live_event_cache`: 8 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache_bridge`: 18 tests OK.
- `python -m unittest tests.test_pyside_v4_live_event_cache tests.test_pyside_v4_live_event_cache_bridge tests.test_pyside_v4_live_ws_client`: 45 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter tests.test_mission_control`: 20 tests OK.
- `python -m unittest discover -s tests`: 120 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Next safe work:
- Stage 2C: MissionControlViewModel Overlay.
- Stage 2C must remain read-only and must not add UI execution controls, OKX calls, Trade Engine calls, strategy mutation, or learning promotion.

## 2026-06-29 PySide Live WebSocket Stage 2A Client Skeleton

Current result: `ACCEPTED_STAGE_2A_CLIENT_SKELETON`.

Completed:
- Accepted ADR-0017 for Stage 2A only.
- Added `src/trading_system/mission_control/v4_events/live_ws_types.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_policy.py`.
- Added `src/trading_system/mission_control/v4_events/live_ws_client.py`.
- Added `tests/test_pyside_v4_live_ws_client.py`.
- Added `docs/acceptance/pyside-live-websocket-stage2a-client-skeleton-report.md`.

Runtime behavior:
- live WebSocket remains disabled by default with `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0`.
- The client can connect to `/ws` only when explicitly enabled and `connect()` is called.
- The client sends only read-only `SUBSCRIBE` through an outbound allowlist.
- The client normalizes inbound events and records diagnostics only.
- The client is not attached to UI.
- The client is not attached to `MissionControlViewModel`.
- The client is not attached to `EventCache`.
- Stage 1.5 replay and local file fallback remain unchanged.

Safety:
- PySide calls OKX: NO.
- PySide calls Trade Engine: NO.
- PySide sends POST `/events`: NO.
- PySide sends mutation requests: NO.
- PySide can approve execution: NO.
- Forbidden outbound messages are rejected.
- `EXECUTION_CANDIDATE` inbound is audit-only.
- `EXECUTION_INTENT` inbound is audit-only.

Validation:
- `python -m py_compile src\trading_system\mission_control\v4_events\live_ws_types.py src\trading_system\mission_control\v4_events\live_ws_policy.py src\trading_system\mission_control\v4_events\live_ws_client.py tests\test_pyside_v4_live_ws_client.py`: PASS.
- `python -m unittest tests.test_pyside_v4_live_ws_client`: 19 tests OK.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 94 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

Next safe work:
- Stage 2B: Live Event Cache Integration.
- Stage 2B must still avoid UI panel updates and `MissionControlViewModel` overlay unless Stage 2C is explicitly accepted.

## 2026-06-29 ADR-0017 PySide Live WebSocket Read-Only Observer

Current mode: DESIGN / ADR ONLY.

Completed:
- Inspected Stage 1 / Stage 1.5 PySide replay adapter and acceptance evidence.
- Inspected V4 Gateway `/ws`, event schema, validation, documentary pipeline, React store, and frontend stream subscription.
- Checked PySide/Qt capability:
  - `PySide6.QtWebSockets` available.
  - `QWebSocket` available.
  - `QThread`, `QTimer`, `Signal`, and `Slot` available.
- Created `docs/adr/0017-pyside-live-websocket-readonly-observer.md`.
- Created `docs/acceptance/pyside-live-websocket-readonly-observer-adr-review.md`.

Decision status:
- ADR-0017 is `Proposed`, not yet accepted.
- Recommended future implementation approach: Qt native `QWebSocket` first; `QThread` worker fallback only if QtWebSockets is unavailable.

Safety:
- No live WebSocket client was implemented.
- No PySide runtime behavior was changed.
- No MissionControlViewModel merge logic was changed.
- No strategy code changed.
- No OKX code changed.
- No Python Trade Engine code changed.
- No POST `/events`, `/execute`, `/orders`, or `/trade`.
- No UI execution approval path.

## 2026-06-28 Mission Control Framework Proportion Refinement

User reported that the opened AI observation terminal still did not match the original reference image proportions closely enough and that important areas were hard to see even full screen.

Completed:
- Refined the PySide Mission Control framework toward the original white-blue UI reference.
- Added responsive sizing for the main frame instead of relying on fixed 1680x960 panel sizes.
- Rebalanced the desktop layout:
  - top status bar
  - left AI profile / vitals / current holding / watchlist / current episode preview
  - center documentary stage with AI narrative, decision timeline, market cognition map, and episode replay
  - right compact monitoring/audit stack
- Reworked the AI self-narrative panel into a horizontal reference-like composition with a main quote, next action block, goal/action/confidence, and memory recap.
- Added `NowPlayingEpisodePanel` using existing episode data only.
- Restarted only Mission Control. Current Mission Control PID: `28408`.
- Left Dual Core supervisor PID `27436` and sampling strategy PID `14704` untouched.

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py`: passed.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Visual screenshots:
  - `reports/ui/mission_control_v4_layout_pass_5.png`
  - `reports/ui/mission_control_v4_layout_pass_5_1440x900.png`

Safety:
- UI-only layout refinement.
- No trade buttons.
- No OKX order path changed.
- No Python Trade Engine changed.
- No strategy execution changed.
- No learning promotion changed.
- No V4 replay/bridge safety boundary changed.

## 2026-06-28 Mission Control Layout Proportion Pass

User reported that the opened AI observation terminal did not match the original UI reference proportions and many areas were not visible even in full screen.

Completed:
- Reworked the PySide Mission Control large layout toward the reference image:
  - fixed top status bar
  - left AI profile / vitals / position / watchlist column
  - center documentary stage with narrative, decision timeline, market cognition map, and episode replay
  - right monitoring/audit column with risk, behavior, exceptions, learning, counterfactual, and council
- Moved Episode Timeline into the center documentary stage instead of using it as a separate root-bottom block.
- Removed the nested vitals panel inside AI profile and made vitals its own left-column panel.
- Changed right column from scroll-first to fixed compact blocks so all major panels are visible in a 1680x960 frame.
- Reduced margins, font sizes, chart/panel heights, and card density.
- Made default app launch maximized through `MissionControlWindow.showMaximized()`.
- Kept all UI changes read-only; no trading controls, OKX order path, Python Trade Engine, strategy, execution, or V4 safety boundary changed.

Validation:
- `python -m py_compile src\trading_system\mission_control\app.py src\trading_system\mission_control\control_room.py src\trading_system\mission_control\theme.py`: passed.
- `python -m unittest tests.test_mission_control tests.test_desktop_client`: 11 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.
- Offscreen screenshot generated: `reports/ui/mission_control_v4_layout_pass_2.png`.
- New Mission Control process started: PID `28004`.

## 2026-06-28 PySide V4 Replay E2E Acceptance

Stage 1.5 PySide Read-Only V4 Replay E2E acceptance is complete and passing.

Completed:
- Added `scripts/run_pyside_v4_replay_e2e.ps1`.
- Added `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`.
- Updated `src/trading_system/mission_control/v4_events/replay_client.py` to support `V4_GATEWAY_URL` by deriving `/replay`.
- Updated `normalizer.py` to dedupe events and map unknown V4 event types to `UNKNOWN_EVENT`.
- Updated `event_cache.py` to store deduped overlays.
- Updated `view_mapper.py` to enrich Council / Counterfactual / Episode overlays with proposals, critiques, votes, conflict score, veto, arbiter decision, winning/dissenting agents, actual action, and audit-only execution state.
- Expanded `tests/test_pyside_v4_replay_adapter.py` to 12 tests.

Acceptance evidence:
- Successful report: `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`.
- Temporary replay URL: `http://127.0.0.1:29830/replay`.
- Replay returned 1200 events.
- Event types included market, perception, mind, decision, council, arbiter, risk veto, counterfactual, learning, memory, strategy version, and execution-candidate audit events.
- PySide positive offscreen validation source label: `V4_REPLAY_EVENT`.
- PySide fallback offscreen validation source label: `LOCAL_EVENT_FILE`, not fake replay.
- No project Node/npm/cmd dev process remained after the runner cleanup.

Safety:
- PySide remains read-only / replay-only.
- No PySide WebSocket subscription.
- No PySide POST `/events`.
- No PySide `/execute`, `/orders`, `/trade` calls.
- No OKX call from the V4 adapter.
- No Python Trade Engine call.
- No strategy mutation.
- No learning promotion.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are audit-only display data.

Important nuance:
- The backend short run naturally produced council, arbiter, counterfactual, learning, memory, and risk events.
- The acceptance runner injected one transparent audit-only `EXECUTION_CANDIDATE` seed because the short run did not naturally produce an execution candidate fast enough.
- The seed was recorded as `seeded_execution_audit_event=True`; it was not emitted by PySide and did not create any order path.

Validation:
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30`: PASS.
- `python -m unittest discover -s tests`: 75 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: PASS, with known global git PATH notice.

## 2026-06-28 Mission Control Single Window Fix

User reported that opening Mission Control produced many small `pythonw` windows that could not be closed.

Current result:
- Fixed.
- Opening the desktop Mission Control now produces one visible observation window only.
- Real Windows enumeration for current Mission Control PID `15336` shows `VISIBLE_COUNT=1`.

Root cause:
- `MetricCard.caption` labels in `src/trading_system/mission_control/control_room.py` were created without being added to a parent layout when the initial caption was empty.
- Later UI refreshes populated those orphan `QLabel#SmallText` widgets and made them visible as independent top-level windows.

Completed:
- Updated `MetricCard` so `caption` is always added to the card layout.
- Empty captions are hidden with `setVisible(False)`.
- Added regression test `test_mission_control_shows_only_one_visible_top_level_window` in `tests/test_desktop_client.py`.
- Restarted only Mission Control after the fix.

Current processes:
- Mission Control PID `15336`.
- Dual Core supervisor PID `27436`.
- Dual Core V3.1 sampling strategy PID `14704`.

Safety:
- No strategy code changed.
- No OKX order path changed.
- No Python Trade Engine behavior changed.
- No supervisor or strategy restart.
- No UI trading controls added.

Validation:
- `python -m py_compile src\trading_system\mission_control\control_room.py src\trading_system\mission_control\window.py`: passed.
- `python -m unittest tests.test_desktop_client`: 3 tests OK.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `python -m unittest discover -s tests`: 67 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1`: passed, with known global git PATH notice.

## 2026-06-28 Legacy Desktop Terminal Removed

User requested deleting the previous desktop terminal and keeping only the new Mission Control terminal.

Directory rule:
- `E:\ai软件\量化研究` is the only active project root.
- `E:\ai\策略软件` is backup-only and must not receive new output by default.
- Desktop startup must use the active project root only.

Completed:
- Deleted old runnable desktop terminal code:
  - `src/trading_system/desktop/services/`
  - `src/trading_system/desktop/models.py`
- Kept `src/trading_system/desktop/` only as a compatibility namespace.
- `scripts/run_desktop_client.py` launches the new Mission Control app only.
- `src/trading_system/desktop/windows/main_window.py` aliases `MissionControlWindow`.
- Moved shared candle data to `src/trading_system/shared/market_data.py`.
- Moved former non-UI helpers to:
  - `src/trading_system/live/auto_strategy.py`
  - `src/trading_system/live/health_monitor.py`
  - `src/trading_system/live/okx_ws_market_data.py`
- Deleted the desktop shortcuts that existed before this pass:
  - `C:\Users\Administrator\Desktop\Mission Control.lnk`
  - the old non-Mission-Control project shortcut
- Recreated a single clean shortcut:
  - `C:\Users\Administrator\Desktop\Mission Control.lnk`
  - target: `pythonw.exe`
  - arguments: `-B scripts\run_mission_control.py`
  - working directory: `E:\ai软件\量化研究`

Safety status:
- No UI trading controls were added.
- No OKX order path was changed.
- No Python Trade Engine behavior was changed.
- No strategy parameters were changed.
- Existing supervisor PID `27436` and strategy PID `14704` were not stopped or restarted.

Validation:
- Py compile passed for launchers and migrated modules.
- 18 related unittest tests passed.
- Offscreen legacy `MainWindow` mount printed `MissionControlPage` and `MissionControlRoot`.

## 2026-06-28 Mission Control Entry-Point Correction

User reported the visible Mission Control looked like the previous version.

Inspection result:
- `src/trading_system/mission_control/window.py` was not reverted.
- Offscreen launch confirmed the current Mission Control central widget is still `MissionControlPage` with object name `MissionControlRoot`.
- The likely cause is launching the older desktop client entry `scripts/run_desktop_client.py`, which opens `src/trading_system/desktop/windows/main_window.py` and the old `OKX BTC/ETH strategy visualization terminal`.

Fix:
- Updated `scripts/run_desktop_client.py` so it launches the new PySide Mission Control app only.
- Removed the old visible desktop terminal mode.
- Started a fresh Mission Control window through `scripts/run_mission_control.py`, PID `15704`.

Validation:
- Offscreen check printed `MissionControlPage` and `MissionControlRoot`.
- `python -m py_compile scripts/run_desktop_client.py scripts/run_mission_control.py src/trading_system/mission_control/window.py` passed.
- `python -m unittest tests.test_mission_control tests.test_pyside_v4_replay_adapter` passed: 12 tests OK.

## 2026-06-28 PySide Read-Only V4 Replay Adapter

Current acceptance state remains `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.

ADR-0016 has been accepted and Stage 1 has been implemented.

Completed:
- Added `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`.
- Added PySide V4 read-only adapter package: `src/trading_system/mission_control/v4_events/`.
- Wired `MissionControlWindow` to build the normal Python snapshot first, then overlay V4 replay/audit data.
- Added source labels: `V4_REPLAY_EVENT`, `LOCAL_EVENT_FILE`, `FALLBACK`, `MISSING`, while Python snapshot remains the base source.
- Mapped V4 events into existing PySide narrative, timeline, counterfactual, council, learning, and episode sections.
- Added local audit-file fallback for Stage 1 council execution reports when gateway `/replay` is unavailable.
- Disabled default active OKX reads from PySide Mission Control unless `MISSION_CONTROL_ALLOW_OKX_READS=1` is explicitly set.
- Added adapter tests in `tests/test_pyside_v4_replay_adapter.py`.

Safety status:
- Read-only/replay-only.
- No V4 WebSocket subscription.
- No UI-to-backend command path.
- No OKX order path.
- No Python Trade Engine call.
- No strategy mutation.
- No learning promotion.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` are displayed only as audit/observation data.

Validation passed:
- Py compile of changed Mission Control adapter/UI files.
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 4 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 69 tests OK.
- PySide offscreen mount smoke: `MissionControlPage`, council source text `LOCAL_EVENT_FILE: Stage 1 audit replay`.

Known baseline blocker remains:
- Global `git` is unavailable on PATH; `.git` is empty/missing `.git/HEAD`, so `git status` / `git diff` still cannot be used as evidence.

## 2026-06-28 Engineering Baseline Stabilization

Current acceptance state remains `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.

Completed in this baseline pass:
- Created safe pre-change backup: `reports/backups/baseline-stabilization-20260628-215945`.
- Added `scripts/use_local_node.ps1` so npm commands can use `.tools/node-v20.20.2-win-x64` without global PATH.
- Added `scripts/run_v4_smoke.ps1` for safe V4 gateway/backend/frontend smoke testing.
- Smoke runner now selects free ports, records started process trees, validates command lines before cleanup, never kills unrelated port owners, writes reports, and checks for newly remaining project Node/npm processes after cleanup.
- Latest passing smoke report: `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`.
- Baseline report: `docs/acceptance/baseline-stabilization-2026-06-28.md`.

Validation passed:
- `python -m unittest discover -s tests`: 65 tests OK.
- `npm run typecheck` using project-local Node/npm: PASS.
- `npm run build` using project-local Node/npm: PASS.
- Gateway health smoke: PASS.
- Backend startup smoke: PASS.
- Frontend startup smoke: PASS.
- PySide offscreen mount smoke: `MissionControlPage`.
- `scripts/check_project_status.ps1`: PASS, with git unavailable notice.

Current blockers:
- Global `git` is not available on PATH.
- `.git` exists but is empty and has no `.git/HEAD`.
- `git status` and `git diff` cannot be used until Git and repository metadata are repaired.

Safety status:
- No product features were added.
- No UI defects were fixed beyond validation tooling.
- No trading execution logic was changed.
- No UI-to-live-execution path was connected.
- No V5 work was started.
- PySide WebSocket adapter was not started.
- ADR-0015 remains Stage 1 dry-run audit only.

Runtime state after validation:
- Mission Control PID `7880`.
- Dual Core supervisor PID `27436`.
- Dual Core strategy PID `14704`.
- No project Node/npm dev process remains after smoke cleanup.

## 2026-06-28 Mission Control V4 UI Implementation Pass

The real desktop Mission Control interface has been redesigned to match the attached white-blue AI Trader Documentary OS V4 reference.

Completed:
- Confirmed the visible desktop app is Python + PySide6, not Electron/Tauri/React.
- Confirmed startup path: `scripts/run_mission_control.py` -> `trading_system.mission_control.app.main()` -> `MissionControlWindow`.
- Replaced the default central widget with `MissionControlPage`.
- Added `src/trading_system/mission_control/control_room.py` for the control-room UI.
- Added `src/trading_system/mission_control/view_model.py` as a centralized data mapping/fallback layer.
- Added `src/trading_system/mission_control/theme.py` for the white-blue QSS theme.
- Updated `src/trading_system/mission_control/app.py` to load the new theme and configure Windows Chinese fonts.
- Updated `src/trading_system/mission_control/window.py` so launch now shows the new UI by default.
- Generated visual check screenshot: `reports/ui/mission_control_v4_ui_pass.png`.
- Started the refreshed desktop Mission Control process: PID `7880`.

Visible regions now present:
- Top status bar.
- Left AI profile panel, life vitals, current positions, and watch symbols.
- Center AI self-narrative, current goal, next action, decision timeline, market perception map, chart, and AI cognition summary.
- Right risk monitor, learning audit, behavior quality, anomaly monitor, counterfactual summary, and Multi-Agent Council summary.
- Bottom episode timeline / decision log.

Safety status:
- UI-only observation pass.
- No trading controls were added.
- No OKX order path was changed.
- No Python Trade Engine behavior was changed.
- No strategy parameter was changed.
- No `execution_allowed`, `sampling_mode`, or `simulated_trading` behavior was changed.
- ADR-0015 still remains Stage 1 dry-run audit only.

Verification:
- `python -m py_compile src/trading_system/mission_control/app.py src/trading_system/mission_control/window.py src/trading_system/mission_control/view_model.py src/trading_system/mission_control/theme.py src/trading_system/mission_control/control_room.py` passed.
- `python -m unittest tests.test_mission_control` passed: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` passed.
- Offscreen launch confirmed central widget is `MissionControlPage`.

Current processes:
- Mission Control PID `7880`.
- Dual Core supervisor PID `27436`.
- Dual Core strategy PID `14704`.

## 2026-06-28 ADR-0015 Stage 2 Draft Reverted

User explicitly requested reverting the previous interrupted step: keep Stage 1 dry-run definition unchanged, keep Stage 1 as audit only, keep simulated orders as Stage 2, and keep live execution hard-blocked.

Completed:
- Restored `backend/src/pipeline/DocumentaryEngine.ts` to call `CouncilExecutionBridge.evaluate(...)` only.
- Removed the attempted `SIMULATED_ORDER` publication from the V4 pipeline.
- Restricted `CouncilExecutionBridge` runtime mode type to `disabled | dry_run`; `simulated` and `production_canary` are not accepted by the current Stage 1 implementation.
- Rewrote `docs/adr/0015-council-to-execution-bridge.md` so ADR-0015 is `Accepted` with scope limited to Stage 1 dry-run only.
- Updated `docs/council-execution-rollback-plan.md` and `docs/council-execution-bridge-verification.md` so current Stage 1 flow ends at audit records, not a Python Trade Engine adapter.

Safety status:
- Stage 1 remains dry-run audit only.
- `EXECUTION_INTENT` remains `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- `SIMULATED_ORDER` is not a valid event type.
- No OKX order path, Python Trade Engine call, simulated order path, `execution_allowed`, `sampling_mode`, or `simulated_trading` behavior was changed.
- Stage 2 simulated trading is not authorized.
- Live / production execution remains hard-blocked.

Verification:
- `npm run typecheck` passed using project-local Node.js.
- `npm run selftest:bridge -w backend` passed.
- `npm run selftest:council -w backend` passed.
- `npm run selftest:learning -w backend` passed.
- `npm run replay:bridge -w backend` passed: 10,000 synthetic candidates, veto bypass 0, duplicate execution 0, order-call allowed 0, simulated orders 0, OKX calls 0, Python Trade Engine calls 0.
- Latest replay report: `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`.
- `npm run build` passed.
- `python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control` passed: 16 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` passed; global `git` is still not on PATH.

## 2026-06-28 ADR-0015 Stage 1 Dry-Run Bridge Implemented

User explicitly accepted ADR-0015 and authorized Stage 1 dry-run bridge implementation.

Completed:
- Updated `docs/adr/0015-council-to-execution-bridge.md` status to `Accepted`.
- Added `backend/src/execution/CouncilExecutionBridge.ts`.
- Added `backend/src/execution/councilExecutionBridgeSelfTest.ts`.
- Extended `core/src/events.ts` and `core/src/validation.ts` with `EXECUTION_INTENT`.
- Integrated the bridge after `EXECUTION_CANDIDATE` publication in `backend/src/pipeline/DocumentaryEngine.ts`.
- Updated stream gateway subscriptions and frontend store for `EXECUTION_INTENT`.
- Updated read-only Arbiter UI to show dry-run audit status without adding trading controls.
- Added `docs/council-execution-bridge-stage-1.md`.
- Updated `.env.example` with disabled-by-default bridge flags.
- Installed project-local portable Node.js v20.20.2 / npm 10.8.2 under `.tools/` and installed npm dependencies.

Safety status:
- Stage 1 is dry-run audit only.
- Bridge defaults to disabled.
- When enabled, `COUNCIL_EXECUTION_MODE` must be `dry_run`.
- Every `EXECUTION_INTENT` has `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- The bridge does not call OKX.
- The bridge does not call the Python Trade Engine.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Stage 2 simulated trading is not authorized yet.

Verification:
- `npm install` completed with project-local Node after adding portable Node to the command PATH.
- `npm run typecheck` passed.
- `npm run selftest:council -w backend` passed.
- `npm run selftest:learning -w backend` passed.
- `npm run selftest:bridge -w backend` passed.
- `npm run replay:bridge -w backend` passed: 10,000 synthetic candidates, veto bypass 0, duplicate execution 0, order-call allowed 0, simulated orders 0, OKX calls 0, Python Trade Engine calls 0.
- Stage 1 replay report: `reports/council_execution/stage1_replay_2026-06-28T12-46-33-010Z/verification-summary.md`.
- `npm run build` passed.
- Static safety scan found no OKX or Python Trade Engine calls in the new bridge path; matches are only safety fields/docs such as `okx_call_allowed=false`.
- `npm install` reports 2 dependency audit findings (1 moderate, 1 high); no `npm audit fix --force` was run because it may introduce breaking dependency changes.

## 2026-06-28 ADR-0015 Council To Execution Bridge Proposed

User confirmed intent to connect V4.2 Council output to the real execution layer, with ADR, validation evidence, and rollback plan.

Constitution / ADR self-check:
- This touches live/simulated execution path, trading flow, risk gates, human approval, and Agent boundaries.
- Direct implementation is not allowed yet.
- Added `docs/adr/0015-council-to-execution-bridge.md` with status `Proposed`.
- Added validation evidence plan: `docs/council-execution-bridge-verification.md`.
- Added rollback plan: `docs/council-execution-rollback-plan.md`.
- Updated `docs/adr/README.md` index.

Current state:
- No execution bridge code has been implemented.
- V4.2 remains shadow-only.
- `EXECUTION_CANDIDATE` remains not live permission.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Waiting for explicit user acceptance of ADR-0015 before any bridge implementation.

## 2026-06-28 AI Trader Documentary OS V4.2 Multi-Agent Strategy Council

Implemented V4.2 as a shadow-only internal strategy council for the independent TypeScript AI Trader Documentary OS.

Completed:
- Accepted ADR-0014 and recorded the V4.2 multi-agent council decision.
- Added backend agent runtime under `backend/src/agents/runtime/` with immutable snapshots, sandbox timeout, output validation, and safe fallbacks.
- Added policies for ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, and ChiefArbiter.
- Added council engines under `backend/src/agents/council/`: CouncilEngine, DebateEngine, VotingEngine, ConflictScorer, ArbitrationEngine, and ExecutionValidationLayer.
- Added agent-specific memory and performance stores.
- Extended shared core event contracts and runtime validation with V4.2 agent/council/risk/arbiter events.
- Integrated council evaluation into `backend/src/pipeline/DocumentaryEngine.ts` after the existing `DECISION_EVENT` while preserving V4.1 outcome, counterfactual, learning, promotion, and memory flow.
- Updated stream gateway channel filters for `agents`, `council`, and `risk`.
- Updated frontend Zustand store and added read-only council UI components.
- Added V4.2 documentation: multi-agent council architecture, event contracts, risk veto, arbiter rules, frontend agent UI, and testing strategy.
- Added backend council self-test entry: `npm run selftest:council -w backend`.

Safety status:
- V4.2 is shadow-only.
- No individual agent can execute trades.
- `EXECUTION_CANDIDATE` is not live permission; it remains `shadow_mode=true` and `approved_for_live=false`.
- Council strategy versions keep `executionApproved=false` and `approved_for_live=false`.
- RiskSentinel veto blocks execution candidates.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Background Python simulated sampling strategy was not stopped or restarted.

Verification:
- `python -m json.tool package.json`, `backend/package.json`, `frontend/package.json`, and `stream-gateway/package.json` passed.
- Static event coverage scan confirms V4.2 events are present across core, backend, stream-gateway, frontend, docs, and Project Memory.
- Static safety scan found no OKX/order execution calls in V4.2 agent/UI files and no live-approved execution flags.
- Event publication order was aligned to documentary flow: proposals -> critiques -> conflict -> vote -> risk veto -> arbiter decision.
- `node`, `npm`, and bundled Node runtime are not available in the current shell, so TypeScript typecheck/build/dev/selftest could not be executed locally.

## 2026-06-28 AI Trader Documentary OS V4.1 Learning + Evolution Loop

Implemented V4.1 as a shadow-only self-learning loop for the independent TypeScript AI Trader Documentary OS.

Completed:
- Accepted ADR-0013 and recorded the V4.1 learning/evolution decision.
- Added learning modules under `backend/src/learning/`:
  - `ExperienceCollector.ts`
  - `OutcomeSimulator.ts`
  - `RewardFunction.ts`
  - `StrategyEvolutionEngine.ts`
  - `LearningLoopEngine.ts`
  - `learningLoopSelfTest.ts`
- Extended core event contracts with:
  - `OUTCOME_EVENT`
  - `LEARNING_UPDATE`
  - `STRATEGY_VERSION_EVENT`
  - `PROMOTION_GATE_EVENT`
- Updated backend pipeline to enforce:
  - Market -> Perception -> Mind State -> Decision -> Outcome -> Counterfactual -> Learning -> Strategy Version -> Promotion Gate -> Memory.
- Added small decaying `memoryInfluence` feedback into V4 observation simulation only: perception weighting, decision confidence, and mind-state stability.
- Fixed V4 mind state risk score handling so 0-100 risk thresholds can actually trigger `RISK_OFF`.
- Extended Memory System with learning, failed-decision, and corrected-pattern memory writes.
- Added frontend learning panels:
  - Learning Audit Panel
  - Strategy Evolution Tree
  - Failure Replay Panel
- Updated gateway and frontend subscriptions for all V4.1 events.
- Updated V4 docs, event contracts, README, Architecture Blueprint, API Map, rules, decisions, handoff, and session summary.

Safety status:
- V4.1 is shadow-only.
- `executionApproved=false` for generated strategy versions.
- `PROMOTION_GATE_EVENT.approved=false`; human approval and a future ADR are required for execution integration.
- Existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, and `simulated_trading` were not changed.
- Background Python simulated sampling strategy was not stopped or restarted.

Verification:
- Package JSON files parse successfully.
- Static event coverage scan confirms new events are present in core, backend, stream-gateway, frontend, docs, and Project Memory.
- `node`, `npm`, and `git` are not available in the current shell, so TypeScript typecheck/build/dev/selftest could not be executed locally.


## 2026-06-28 AI Trader Documentary OS V4 Monorepo Scaffold

Final hardening completed:
- `stream-gateway` now routes all accepted events through shared `EventBus`, so validation, unknown-event fallback, replay buffering, and WebSocket broadcast share one backbone.
- Node-side packages `core`, `backend`, and `stream-gateway` now build as CommonJS to avoid Node runtime failures from extensionless ESM imports after `tsc` output.
- Root `npm run typecheck` now typechecks and builds `core` before checking dependent workspaces.
- `project_memory/README.md`, `project_memory/ARCHITECTURE.md`, and `project_memory/API_MAP.md` now include V4 monorepo recovery notes and stream gateway contracts.
- Background Python simulated sampling strategy remains untouched and running: supervisor PID `27436`, strategy PID `14704`, `simulated_trading=true`, `sampling_mode=true`, `degraded=false`.

Accepted ADR-0012 and generated an independent production-grade TypeScript monorepo scaffold for AI Trader Documentary Operating System V4.

Implemented:
- Root npm workspace:
  - `package.json`
  - `tsconfig.base.json`
- Shared core:
  - `core/src/events.ts`
  - `core/src/validation.ts`
  - `core/src/stateMachine.ts`
  - `core/src/eventBus.ts`
- Backend engine:
  - market simulator / adapter interface
  - perception engine
  - deterministic mind state machine service
  - decision engine
  - narrative engine
  - episodic/pattern memory store
  - counterfactual engine
  - full documentary pipeline
- Stream gateway:
  - HTTP `POST /events`
  - HTTP `GET /health`
  - HTTP `GET /replay`
  - WebSocket `/ws`
  - subscriptions
  - event replay buffer
  - backpressure disconnect
  - unknown event fallback
- Frontend:
  - React + TypeScript + Zustand
  - `MissionControlShell`
  - `LeftPanel`
  - `CenterStage`
  - `RightPanel`
  - `BottomEpisodeTimeline`
  - WebSocket stream client with reconnect and bad-message guard
- Docs:
  - `docs/ai-trader-documentary-os-v4.md`
  - `docs/event-contracts-v4.md`
  - `docs/adr/0012-ai-trader-documentary-os-v4-monorepo.md`

Guaranteed flow:
Market Tick -> Perception Engine -> Mind State Machine -> Decision Engine -> Narrative Engine -> Memory System -> Counterfactual Engine -> Stream Gateway -> Frontend Store -> UI rendering.

Safety:
- This scaffold is independent from the existing Python strategy runtime.
- No Trade Engine, simulated sampling strategy, live/demo settings, `execution_allowed`, `sampling_mode`, or order execution path was changed.
- UI remains observation-only.

Verification:
- JSON package/config files parse successfully.
- Static scan completed for newly added TS/TSX files.
- Node.js/npm are not installed in the current shell, so `npm install`, `npm run build`, and `npm run dev` could not be executed locally in this environment.

## 2026-06-28 Regime Intelligence Layer v1 Refined

Dual Core Arbitrage Evolver V4.0 now has the first core Regime Intelligence Layer v1 rule-based implementation aligned with the user's requested exact labels and safety constraints.

Implemented / refined:
- Added `src/regime/regime_utils.py` for named thresholds and safe helpers.
- Updated `src/regime/regime_features.py` to extract only current/historical regime features and keep future-label leakage detection separate.
- Rebuilt `src/regime/regime_classifier.py` with exact v1 rules:
  - `volatility_regime`: low / mid / high
  - `trend_regime`: trend_up / trend_down / weak_trend / no_trend
  - `stationarity_regime`: strong_stationary / weak_stationary / non_stationary
  - `liquidity_regime`: thin / normal / unknown
  - `correlation_regime`: highly_correlated / moderately_correlated / low_correlated / unknown
  - `regime_type`: mean_reversion_favorable / trend_favorable / liquidity_thin / transition_zone / noise_dominated / breakout_preparation / unknown
  - `allowed_strategy_families`: includes `trend_shadow`
- Rebuilt `src/regime/regime_reporter.py` to enrich `training_dataset.csv`, write `regime_samples.jsonl`, and generate `regime_report.md/json`.
- Expanded `tests/test_regime_intelligence.py` with leakage isolation, exact label checks, output schema checks, report label stats, and 10000-sample stability coverage.

Current generated result:
- `策略交易日志/training_dataset.csv` enriched with stable regime fields.
- `策略交易日志/regime_samples.jsonl` generated.
- `策略交易日志/regime_report.md` and `.json` generated.
- Latest report: 459 rows, regime coverage 1.0, unknown rate 0.0, classifier exceptions 0.
- Current dataset has no filled `future_spread_return` labels, so report label-return stats are empty by design.

Safety status:
- No Trade Engine code changed.
- No order execution path changed.
- Did not modify `execution_allowed`, `sampling_mode`, or `simulated_trading`.
- Classification does not use `future_return_*`, `future_spread_return_*`, MFE, or MAE.
- Future labels are used only for post-classification reporting when present.

Verification:
- `python -m py_compile src\regime\regime_utils.py src\regime\regime_features.py src\regime\regime_classifier.py src\regime\regime_reporter.py scripts\run_regime_classifier.py tests\test_regime_intelligence.py` passed.
- `python -m unittest tests.test_regime_intelligence tests.test_evolution_engine tests.test_dual_core_sampling_integration tests.test_sampling_architecture tests.test_future_return_labeler tests.test_sampling_dataset_report tests.test_mission_control` passed: 32 tests OK.
- `python scripts\run_regime_classifier.py` passed and processed the current dataset.

## 2026-06-28 V4.0-AC Implemented

ADR-0011 has been accepted and Dual Core Arbitrage Evolver V4.0-AC, Regime-Guided Evolution Engine, has been implemented.

Implemented:
- `src/regime/`: Regime Features, Regime Classifier, Regime Reporter.
- `strategy_genomes/`: four base genome configs and `mutated/` output directory.
- `src/evolution/`: Genome Loader, Mutation Engine, Fitness Evaluator, Survival Selector, Promotion Gate.
- Scripts:
  - `scripts/run_regime_classifier.py`
  - `scripts/run_evolution_cycle.py`
  - `scripts/analyze_evolution_results.py`
- Dataset Builder schema now includes regime fields.
- Dual Core safety assertions reject `evolution_backtest` and `mutated_genome` sources and require candidate genomes to have `promotion_status="candidate"`.
- Dual Core argparse/runtime state now includes V4.0-AC config values.
- Tests added for regime and evolution safety boundaries.

Safety status:
- V4.0-AC is shadow/backtest/candidate-only.
- Evolution Engine does not place orders.
- Mutation Engine cannot modify Trade Engine safety parameters.
- Regime Intelligence does not use future labels.
- Promotion Gate produces candidates only and writes `execution_allowed=false`.
- No live/demo order threshold was relaxed.

Generated reports:
- `策略交易日志/regime_report.md`
- `策略交易日志/regime_report.json`
- `策略交易日志/regime_samples.jsonl`
- `策略交易日志/evolution_fitness_report.csv`
- `策略交易日志/evolution_fitness_report.md`
- `策略交易日志/evolution_fitness_report.json`
- `策略交易日志/evolution_selection_report.md`
- `策略交易日志/evolution_selection_report.json`
- `策略交易日志/promotion_gate_report.md`
- `策略交易日志/promotion_gate_report.json`
- `策略交易日志/evolution_analysis_report.md`
- `策略交易日志/evolution_analysis_report.json`

Verification:
- `python -m unittest tests.test_regime_intelligence tests.test_evolution_engine tests.test_dual_core_sampling_integration tests.test_sampling_architecture tests.test_future_return_labeler tests.test_sampling_dataset_report tests.test_mission_control` passed: 29 tests OK.
- `python scripts\run_regime_classifier.py` passed with 357 rows.
- `python scripts\run_evolution_cycle.py --max-mutations-per-cycle 4` passed with 4 base genomes, 4 mutations, 0 candidates.
- `python scripts\analyze_evolution_results.py` passed.

## 2026-06-28 V4.0-AC ADR Proposed

User requested Dual Core Arbitrage Evolver V4.0-AC: Regime-Guided Evolution Engine.

Constitution / ADR self-check:
- This is a major architecture, learning logic, data schema, and risk-boundary change.
- Direct implementation is not allowed before design confirmation.
- Added `docs/adr/0011-regime-guided-evolution-engine.md` with status `Proposed`.
- Updated `docs/adr/README.md` index addendum.

Current state:
- No V4.0-AC code has been implemented yet.
- Waiting for user confirmation of ADR-0011 before creating regime, genome, evolution, promotion, scripts, tests, and docs.

Safety boundary preserved:
- Evolution Engine must not place orders.
- Mutation Engine must not modify Trade Engine safety parameters.
- Regime Intelligence must not use future labels.
- Promotion Gate can only produce candidate strategies, not execution permission.

## 2026-06-28 Sampling Data Quality Update

Dual Core Arbitrage Evolver V3.1 has been upgraded for sampling-mode dataset quality. This update is for shadow/sampling data quality, not for increasing real/demo order frequency.

Completed:
- Extended `src/trading_system/live/sampling_architecture.py` with sample dedup, regime buckets, structured block reasons, expanded dataset schema, and budget counters.
- Added `src/dataset/future_return_labeler.py` to backfill future return labels when future price data is available.
- Added `scripts/analyze_sampling_dataset.py` to generate `策略交易日志/sampling_dataset_report.md` and `.json`.
- Added Trade Engine safety assertions in `scripts/run_dual_core_arbitrage_evolver_v3.py` to fail closed for `shadow_trade`, `sampling_only`, and below-threshold cointegration signals.
- Added CLI config: `--enable-future-return-labeler`, `--future-label-horizons`, `--sampling-dedup-window-seconds`, `--sampling-max-samples-per-bucket-per-hour`, `--enable-structured-block-reasons`, `--enable-sampling-dataset-report`.
- Added tests for dedup, structured block reasons, safety assertions, future return labeling, and dataset reports.

Important runtime note:
- The currently running strategy process may still be PID `14704` from before this code update. The new sampling data-quality logic will enter runtime only after restarting the simulated sampling strategy. Do not switch live trading.

Verification:
- `python -m py_compile src\trading_system\live\sampling_architecture.py scripts\run_dual_core_arbitrage_evolver_v3.py src\dataset\future_return_labeler.py scripts\analyze_sampling_dataset.py tests\test_sampling_architecture.py tests\test_dual_core_sampling_integration.py tests\test_future_return_labeler.py tests\test_sampling_dataset_report.py` passed.
- `python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_future_return_labeler tests.test_sampling_dataset_report tests.test_mission_control` passed: 20 tests OK.
- `python scripts\analyze_sampling_dataset.py` passed on current dataset and generated report files.
- `python src\dataset\future_return_labeler.py --dataset-path runtime\missing_labeler_test.csv --shadow-samples-path runtime\missing_shadow_test.jsonl` passed.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` passed; git is still not on PATH.

更新时间：2026-06-28

## 当前项目状态

项目已经具备完整雏形：OKX API 封装、模拟盘策略、TradeMemory、研究模块、回测模块、FastAPI dashboard、PySide6 desktop terminal，以及当前主入口 Mission Control。

今天已建立永久 Project Memory 系统，新增 `project_memory/`、`project_memory/HANDOFF.md` 和根目录 `HANDOFF.md`。随后已修复“中文乱码判断不清”的问题：确认项目文档和目标源码本身是 UTF-8 正常内容，并新增 UTF-8 控制台脚本与状态检查脚本，后续可稳定读取中文。现在已新增根目录 `CONSTITUTION.md`，作为整个项目的最高规则，并已把最容易违反 Constitution 的场景升级为第十三章永久红线。Phase 2 已完成 Architecture Blueprint：`project_memory/ARCHITECTURE.md` 已扩展为完整系统架构蓝图，根目录新增 `ARCHITECTURE.md` 作为入口。Phase 3 已建立 `docs/adr/` 架构决策记录体系和 ADR-0001 至 ADR-0009。Phase 4 已建立 `knowledge/` Project Knowledge Base。用户已确认 ADR 体系、Architecture Blueprint 和今日新增治理文档全部正式启用。

## 当前开发阶段

阶段：V1 Mission Control + V3.1 策略采样 / 学习验证。

重点：

- Mission Control 是主界面。
- Dual Core Arbitrage Evolver V3.1 是当前策略主线。
- 默认运行 OKX 模拟盘。
- 采样模式用于学习样本，不是实盘准入信号。
- Research / Optimizer 只产生报告和候选，不能自动上线。

## 已完成

- `src/trading_system/mission_control/`：AI 观察台 UI、数据读取、状态聚合。
- `src/trading_system/execution/okx_client.py`：OKX REST 客户端，含公开和私有接口。
- `src/trading_system/live/trade_memory.py`：SQLite 交易记忆。
- `src/trading_system/research/`：历史采集、研究库、AIResearcher、ResearchScorer。
- `scripts/run_dual_core_arbitrage_evolver_v3.py`：Dual Core V3.1 策略，支持 sampling mode、协整检验、风险约束、shadow 参数。
- `src/trading_system/dashboard/`：FastAPI API、WebSocket、Dash 前端。
- `tests/`：覆盖交易记忆、研究、回测、OKX client、Mission Control、dashboard、desktop 等。
- `project_memory/`：永久记忆系统第一版。
- `HANDOFF.md`：根目录交接入口。
- `CONSTITUTION.md`：项目最高规则，所有 Agent / AI / 未来版本必须遵守。
- `ARCHITECTURE.md`：根目录架构入口，指向 Project Memory 中的正式蓝图。
- `project_memory/ARCHITECTURE.md`：完整系统架构蓝图。
- `docs/adr/`：ADR 架构决策记录目录，包含 README、模板和 ADR-0001 至 ADR-0009。
- `knowledge/`：Project Knowledge Base，包含市场、交易所、策略、风险、AI、Agent、Mission Control、数据库、回测、统计、部署等知识分类。
- `scripts/use_utf8_console.ps1`：PowerShell UTF-8 会话初始化脚本。
- `scripts/check_project_status.ps1`：Project Memory、git、乱码标记检查脚本。

## 未完成

- Mission Control 还缺少自动截图 / UI 回归检查。
- Project Memory 已有轻量检查脚本，但还没有强制性 preflight / CI。
- 当前 Python 是 3.11.9，`pytest` 未安装；已用 `unittest` 完成轻量验证。
- 后台状态已确认：Mission Control、Dual Core V3.1 sampling 策略和 supervisor 仍在运行。

## 正在开发

当前没有继续策略或 UI 开发。本次任务已完成 Phase 4 Project Knowledge Base 确认、本地后台策略进程与模拟盘采样状态检查，并将今日新增治理体系标记为正式启用。随后完成 API / 交易异常原因分析与小范围稳定性优化：Mission Control 异常中心不再把风控等待原因误报为交易异常，Dual Core V3.1 增加 API 降级冷却和订单簿失败保守成本。用户随后确认按“放宽开仓门槛 30%”执行；已通过临时运行参数重启模拟盘 sampling strategy，提高采样成交机会，未修改默认策略参数，未切换实盘。

已完成 Mission Control V1 清晰版持仓卡 redesign：Positions Panel 继续保持只读观察，不提供任何交易按钮。新版卡片显示标记价、24 小时涨跌幅、数据更新时间 / 秒级新鲜度；空仓显示“无持仓”和最近等待原因；开仓显示开仓均价、持仓量、浮动盈亏、预估强平价、强平距离、止盈止损价 / 规则、数据来源和 AI 白话解释。该 UI 修改已写入 `knowledge/mission_control/positions.md`。用户反馈重启后未看到新版，排查发现旧 Mission Control PID 26248 仍在运行；已停止旧进程并启动新 PID 24084。

用户要求分别买入约 10 USDT 的 BTC 和 ETH，以查看新版持仓界面。此前已确认 `OKX_SIMULATED_TRADING=true`，并在 OKX 模拟盘开 1x isolated long：BTC-USDT-SWAP `0.02` 张，实际约 `12.01 USDT`；ETH-USDT-SWAP `0.06` 张，实际约 `9.41 USDT`。随后用户要求清空仓位，已在 OKX 模拟盘 close-position 平掉这两个观察仓；只读确认 `open_positions=[]`。这些仓位是人工请求的 UI 观察仓，不是策略信号，不是实盘。

用户同时要求持仓量不要显示 `0.02` 这类张数，而要用 USDT 显示；OKX 24h 涨跌幅应显示欧易日涨跌幅；底部风险用 1-100 分表示。已完成 UI 调整：持仓卡开仓状态显示 `持仓金额`（USDT 名义金额），风险显示 `风险分`，例如 `8/100 分`。用户随后指出 OKX 页面 BTC 今日涨跌约 `-0.16%` 而 UI 显示 `-1.06%`；排查确认 UI 旧口径使用 `sodUtc8`，现已改为优先使用 OKX ticker `sodUtc0`，fallback 为 `sodUtc8` / `open24h`。最近观察和 AI 剧本中金额 / 名义金额 / 盈亏显示 USDT，收益率 / 成本率 / 4H 涨跌显示百分比，避免裸数字误解。本次流畅度检查发现并修复一个启动体验问题：账户/持仓接口慢或失败时，公开行情不再被阻塞，价格、OKX日涨跌和秒级更新时间会优先显示。已只重启 Mission Control，新 PID 22612；策略和 supervisor 未重启。

用户询问当前策略开仓条件是否太苛刻。已只读分析当前运行参数、runtime state、代码开仓门禁和 `events.jsonl`。结论：当前采样参数已经是放宽 30% 后的 `entry_z=0.84` / `cost_coverage_multiple=0.35`，单纯 Z 阈值不是最大问题。自 14:43:33 重启后 93 次 stat_arb 扫描无开仓；`cointegration_filter_failed` 和 `engle_granger_failed` 均为 93/93，Engle-Granger p-value 约 0.124-0.141，当前阈值为 `<0.05`，通过率 0%。Z 值通过 8/93，成本覆盖通过 13/93。趋势增强分支也偏严格：BTC 量能 93/93 未通过，ETH 虽 ADX 强但 4H 变化幅度不足。未修改策略参数，未重启策略。

用户随后要求直接重构策略为 Trade Engine、Sampling Engine、Shadow Trade Engine、Dataset Builder，以提升市场采样密度和 AI 训练数据质量。该请求涉及重大架构调整、交易流程、学习逻辑、风险逻辑和数据 schema，按 Constitution 与 ADR 规则不能直接改代码。已新增 `docs/adr/0010-sampling-shadow-dataset-architecture.md`，状态为 Proposed，等待用户确认后再实现。

用户已确认“按 ADR-0010 开始实现”，本次已完成代码重构第一版。ADR-0010 状态已改为 Accepted。新增 `src/trading_system/live/sampling_architecture.py`，包含 Trade Engine、Sampling Engine、Shadow Trade Engine、Dataset Builder；新增测试 `tests/test_sampling_architecture.py` 和 `tests/test_dual_core_sampling_integration.py`。Dual Core V3.1 已接入四层架构：Engle-Granger p-value 转为连续 `cointegration_score=max(0, 1 - p_value / 0.2)`；`score > 0.7` 才允许进入严格执行层；`0.3 < score <= 0.7` 进入 shadow / sampling 记录；near-miss Z 值、borderline 协整分和趋势启动未确认都会写 shadow sample。趋势系统已拆为宽松 detection 与严格 confirmation：未确认趋势记录 `shadow_trend`，确认趋势才允许进入原执行路径。Dataset Builder 输出 `策略交易日志/training_dataset.csv`，Shadow Trade Engine 输出 `策略交易日志/shadow_samples.jsonl`，每日采样预算状态写入 `runtime/dual_core_sampling_budget.json`。本次未切换实盘，未启动或停止当前策略进程；运行中的 PID 6180 仍是旧代码，需重启策略后新架构才进入运行态。

用户随后确认重启模拟盘 sampling strategy。已停止旧 supervisor PID 8512 和旧 strategy PID 6180，并以相同模拟盘采样参数启动新 supervisor PID 27436 和新 strategy PID 14704。新运行态已写入 `runtime/strategy_runtime_state.json`：`started_at=2026-06-28T16:32:39`、`simulated_trading=true`、`sampling_mode=true`、`cost_coverage_multiple=0.35`、`trade_cointegration_score=0.7`、`daily_sample_budget=200`、`shadow_samples_path` 和 `dataset_path`。`events.jsonl` 已出现 `shadow_trade_sample_recorded`、`cointegration_score`、`layer_route`、`execution_allowed=false`、`trend_detected`、`trend_confirmed` 等 ADR-0010 字段；`策略交易日志/shadow_samples.jsonl` 和 `策略交易日志/training_dataset.csv` 已开始写入样本。未切换实盘，未改 Mission Control。

## 最近重要事实

- 根目录 `CHANGELOG.md` 记录了 2026-06-26 至 2026-06-27 的大量历史；用 UTF-8 控制台读取时中文正常。
- 策略 V3.1 默认参数包括 `--poll-seconds 3`、`--min-leverage 20`、`--max-leverage 50`、`--cost-coverage-multiple 0.5`。
- `scripts/run_dual_core_arbitrage_evolver_v3.py` 在 `main()` 中强制 `OKX_SIMULATED_TRADING=1`。
- Production 脚本存在，但必须显式安全确认。
- 2026-06-28 13:00:52，本地 `runtime/strategy_runtime_state.json` 显示 Dual Core V3.1 处于 `running`，`simulated_trading=true`，`sampling_mode=true`，`managed_trade=null`。
- 2026-06-28 13:00:52，`策略交易日志/events.jsonl` 仍在更新，最近事件均为 `dual_core_brain` / `WAIT`。
- 历史相关进程：Mission Control PID 24716；Dual Core supervisor PID 25148；Dual Core V3.1 sampling strategy PID 8552。
- `runtime/dual_core_shadow_params.json` 有 1 个 shadow candidate，`approved_version=null`，仍需人工批准才能提升。
- `runtime/two_day_research_monitor_active.json` 最近研究评分为 8，决策为“继续模拟”，原因是策略样本不足，禁止接入实盘。
- 2026-06-28 14:37:02，只读检查显示 Mission Control PID 8228、Dual Core supervisor PID 25148、Dual Core V3.1 sampling strategy PID 8552 正在运行。
- 2026-06-28 14:36:48，`runtime/strategy_runtime_state.json` 仍为 `running`、`degraded=false`、`loop_error_count=0`、`last_error=null`，`events.jsonl` 仍在更新。
- 异常分析结论：大量 `engle_granger_failed`、`cointegration_filter_failed`、`z_not_extreme`、`edge_less_than_*x_cost` 是正常风控等待原因，不是 API 或交易异常。
- 真实 API 异常主要集中在凌晨 OKX 网络/API 抖动、订单簿接口失败、positions / balance / leverage 等接口失败；午间 supervisor 重启后当前状态健康。
- 2026-06-28 14:43:33 起，已按用户确认重启模拟盘采样策略，临时放宽开仓门槛 30%：`--sampling-min-entry-z 0.56`、`--sampling-max-entry-z 0.84`、`--cost-coverage-multiple 0.35`。
- 2026-06-28 14:46:31，当前相关进程：Mission Control PID 26248；Dual Core supervisor PID 8512；Dual Core V3.1 sampling strategy PID 6180。
- 2026-06-28 14:46:31，`runtime/strategy_runtime_state.json` 显示 `running`、`degraded=false`、`loop_error_count=0`、`last_error=null`、`sampling_mode=true`、`simulated_trading=true`、`cost_coverage_multiple=0.35`、`api_cooldown_seconds=0.0`。
- 2026-06-28 14:46:26，`策略交易日志/events.jsonl` 已记录新参数：`entry_z=0.84`、`cost_coverage_multiple=0.35`、`why=edge_less_than_0.35x_cost`。说明临时放宽阈值已进入运行态。
- 2026-06-28，Mission Control 持仓区已改为 V1 清晰版持仓卡。15:14:50 已启动新版 Mission Control PID 24084；旧 PID 26248 已停止。Dual Core supervisor PID 8512 和 sampling strategy PID 6180 未重启。
- 2026-06-28 15:21:30，为让 UI 立即显示用户手动模拟盘观察仓，只重启 Mission Control，新 PID 6772；旧 PID 24084 已停止。Dual Core supervisor PID 8512 和 sampling strategy PID 6180 未重启。
- 当前 OKX 模拟盘观察仓已清空；`get_positions(instType=SWAP)` 只读确认没有非零持仓。
- 2026-06-28 15:50:25，为加载 OKX 日涨跌 `sodUtc0` 口径、最近观察 / AI 剧本单位修正和行情优先刷新修复，只重启 Mission Control，新 PID 22612；Dual Core supervisor PID 8512 和 sampling strategy PID 6180 未重启。
- 2026-06-28 16:00 后，策略开仓条件诊断显示：开仓少主要卡在 Engle-Granger / cointegration 门禁和趋势分支确认条件，不是单纯卡在 `entry_z`。
- 2026-06-28 已提出 ADR-0010：采样、影子交易与训练数据架构。当前未改代码、未改策略参数、未重启策略。
- 2026-06-28 已按用户确认实现 ADR-0010 第一版。当前代码已改，测试通过；随后已重启模拟盘 sampling strategy，新架构已进入运行态。

## 本次验证

- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1`：通过；Project Memory 齐全，未发现常见乱码标记，git 不在 PATH。
- `python -m pytest tests/test_mission_control.py tests/test_dashboard_backend.py tests/test_desktop_client.py`：未运行成功，原因是当前 Python 环境没有安装 `pytest`。
- `python -m unittest tests.test_mission_control tests.test_dashboard_backend`：通过，4 tests OK，退出码 0。
- `python -m unittest tests.test_desktop_client`：通过，2 tests OK，退出码 0。
- 三组测试混在同一个 Python 进程时曾出现 `OK` 但 `$LASTEXITCODE=-1073740791`，疑似 PySide/Qt 退出阶段环境问题；分开运行正常。
- `powershell` 只读检查后台进程：确认 Mission Control、supervisor、Dual Core V3.1 sampling strategy 正在运行。
- 未访问 OKX 网络/API，未启动、停止或修改任何交易进程。
- `python -m unittest tests.test_mission_control`：通过，2 tests OK。
- `python -m py_compile scripts/run_dual_core_arbitrage_evolver_v3.py src/trading_system/mission_control/data_reader.py tests/test_mission_control.py`：通过。
- `python -m unittest tests.test_mission_control`：在本次临时阈值重启后再次通过，2 tests OK。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1`：在本次临时阈值重启后通过；git 仍不在 PATH。
- `python -m unittest tests.test_mission_control`：持仓卡 redesign 后通过，3 tests OK。
- `python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py src/trading_system/mission_control/app.py tests/test_mission_control.py`：通过。
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1`：持仓卡 redesign 后通过；git 仍不在 PATH。
- 用户反馈未看到新版后，确认 Mission Control 新 PID 24084 正在运行；`python -m unittest tests.test_mission_control` 再次通过，3 tests OK；`scripts/check_project_status.ps1` 再次通过。
- 模拟盘观察仓开仓后，`MissionControlReader().snapshot()` 二次刷新确认 2 个 active positions。
- 开仓并重启 Mission Control 后，`python -m unittest tests.test_mission_control` 通过，3 tests OK；`scripts/check_project_status.ps1` 通过。
- 清空观察仓后，OKX 只读确认 `open_positions=[]`。
- UI 调整后，`python -m unittest tests.test_mission_control` 通过，4 tests OK。
- UI 调整后，`python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py tests/test_mission_control.py` 通过。
- UI 调整后，`scripts/check_project_status.ps1` 通过；git 仍不在 PATH。
- OKX 日涨跌和单位修正后，`python -m unittest tests.test_mission_control` 通过，7 tests OK。
- OKX 日涨跌和单位修正后，`python -m py_compile src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py tests/test_mission_control.py` 通过。
- 流畅度检查后，`python -m unittest tests.test_mission_control` 通过，8 tests OK。
- 流畅度检查后，`python -m py_compile src/trading_system/mission_control/models.py src/trading_system/mission_control/data_reader.py src/trading_system/mission_control/widgets.py src/trading_system/mission_control/app.py tests/test_mission_control.py` 通过。
- 带 OKX 网络实测确认 BTC/ETH 标记价、`OKX日涨跌`、更新时间和秒级新鲜度可正常显示；Mission Control 已重启为 PID 22612。
- 策略条件诊断只读完成：统计 `events.jsonl` 自 14:43:33 以来 93 次 stat_arb 和 184 次 trend_enhancement 事件；未改代码、未改参数、未重启策略。
- ADR-0010 实现后，`python -m py_compile src/trading_system/live/sampling_architecture.py scripts/run_dual_core_arbitrage_evolver_v3.py tests/test_sampling_architecture.py tests/test_dual_core_sampling_integration.py src/trading_system/mission_control/data_reader.py` 通过。
- ADR-0010 实现后，`python -m unittest tests.test_sampling_architecture tests.test_dual_core_sampling_integration tests.test_mission_control` 通过，13 tests OK。
- ADR-0010 实现后，`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` 通过；git 仍不在 PATH。
- ADR-0010 重启后，确认新进程：supervisor PID 27436、strategy PID 14704。
- ADR-0010 重启后，确认 runtime 新字段：`trade_cointegration_score=0.7`、`daily_sample_budget=200`、`shadow_samples_path`、`dataset_path`。
- ADR-0010 重启后，确认 `events.jsonl` 出现 `shadow_trade_sample_recorded`，并确认 `shadow_samples.jsonl` / `training_dataset.csv` 开始写入。
