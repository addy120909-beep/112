# Mission Control Layout V3 Rewrite Report

## 1. Summary

UI-3 rebuilt the PySide Mission Control shell around a new `MissionControlPageV3` instead of continuing to patch the compressed legacy layout.

Result: `PARTIAL_ACCEPTED_UI3`.

What is complete:
- `MissionControlPageV3` exists and is the default Mission Control page.
- Legacy UI fallback remains available through `MISSION_CONTROL_USE_LEGACY_UI=1`.
- The main frame now follows the TARGET_REFERENCE_UI contract: top status bar, left AI dossier, center narrative stage, right monitoring stack, and bottom episode replay.
- Agent switching is available and remains UI-only.
- Source labels are Chinese-first and preserve internal source ids for diagnostics/tests.
- Read-only safety boundaries are preserved.
- Regression tests, full unittest discovery, and project status checks pass.

Why this is partial:
- The new UI is structurally much closer to the target reference, but it is not yet a strict 1:1 visual reproduction.
- Some right-column and bottom timeline density still needs UI-4 polish.
- The avatar and market visualization are functional but not yet as rich as the target reference.

## 2. Why UI-2 Was Insufficient

UI-2 improved readability and agent switching but was still built on the old compressed surface.

Remaining UI-2 problems:
- UI-2 still had text truncation under realistic desktop density.
- UI-2 still displayed too much information in narrow regions.
- UI-2 did not fully match the TARGET_REFERENCE_UI frame.
- UI-2 did not fully solve the right-column structure because it still depended on tab-like compression.
- UI-2 was not good enough as an Alpha-1 default interface.

## 3. Layout Contract

Reference: `docs/ui/mission-control-layout-contract-v3.md`.

Implemented frame:

```text
Window
├── TopStatusBar
├── MainGrid
│   ├── LeftColumn
│   ├── CenterStage
│   └── RightColumn
└── BottomEpisodeTimeline
```

The new page preserves the target hierarchy:
- Left: AI trader dossier, agent selector, vitals, position, watchlist, current playback.
- Center: AI self narrative, decision timeline, market perception / cognitive map.
- Right: risk, council, counterfactual, learning, behavior quality, exceptions.
- Bottom: horizontal episode replay / decision log cards.

## 4. Files Changed

- `docs/ui/mission-control-layout-contract-v3.md`
- `src/trading_system/mission_control/control_room_v3.py`
- `src/trading_system/mission_control/source_labels.py`
- `src/trading_system/mission_control/ui_components.py`
- `src/trading_system/mission_control/theme.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_mission_control_layout_contract_v3.py`
- `tests/test_mission_control_ui2_readability.py`
- `tests/test_desktop_client.py`
- `docs/acceptance/mission-control-layout-v3-rewrite-report.md`

Generated screenshots:
- `reports/ui/mission_control_layout_v3_before.png`
- `reports/ui/mission_control_layout_v3_after.png`
- `reports/ui/mission_control_layout_v3_target_reference.png`
- `reports/ui/mission_control_layout_v3_agent_traderagent.png`
- `reports/ui/mission_control_layout_v3_agent_risksentinel.png`
- `reports/ui/mission_control_layout_v3_agent_chiefarbiter.png`
- `reports/ui/mission_control_layout_v3_agent_momentumscout.png`
- `reports/ui/mission_control_layout_v3_agent_arbitragespecialist.png`

## 5. Default UI

- MissionControlPageV3 default: YES.
- Legacy fallback available: YES.
- Legacy env var: `MISSION_CONTROL_USE_LEGACY_UI=1`.
- The default switch is implemented in `src/trading_system/mission_control/window.py`.
- `MissionControlWindow` now also applies Mission Control font/QSS when tests or direct instantiation bypass `mission_control.app`.

## 6. Defects Fixed From CURRENT_BAD_UI

- 文字显示不全: improved with V3 wrapped labels, larger scene cards, and app-level font/QSS fallback.
- 卡片拥挤: improved by replacing the old compressed page with V3 columns and stacked cards.
- source label 不清: improved with Chinese source badges and preserved hidden internal labels.
- 右侧过密: improved by replacing narrow top tabs with stacked right-column cards.
- AI自述不可读: improved with a dedicated narrative stage, though UI-4 polish is still needed.
- 市场图空白过大: improved with a compact line/candle-style fallback chart and visible non-real-time marker.
- 剧集卡片不可读: improved with wider horizontal cards and source/audit markers.
- AI档案不能切换智能体: fixed with `QComboBox#AgentSelector` and agent chips.
- 中英混排: reduced through source/audit/event label localization and detail polishing.
- fallback/缺失数据不清: improved with `回退数据`, `缺失`, `Python快照`, `回放`, `实时流`, and related markers.
- audit-only 不清: improved with `影子模式 / 仅审计`, `执行候选审计`, and `执行意图审计`.
- 风险/veto 不突出: improved with RiskSentinel source/status emphasis.
- 页面像状态窗口而不是控制室: improved by using the reference-style top/left/center/right/bottom control-room frame.

## 7. Agent Switching

Supported agents:
- `TraderAgent` -> 主交易员
- `ConservativeGuardian` -> 保守守门员
- `MomentumScout` -> 动量侦察员
- `ArbitrageSpecialist` -> 套利专家
- `ContrarianAnalyst` -> 逆向分析师
- `RiskSentinel` -> 风险哨兵
- `ChiefArbiter` -> 首席仲裁者

Behavior:
- Default `selected_agent_id` is `TraderAgent`.
- Switching changes local ViewModel/UI state only.
- Switching updates AI dossier, vitals, narrative, council/risk emphasis, learning/memory context, and episode context.
- Missing agent data falls back to a safe explanation and does not crash.

Safety:
- Agent switching sends no network command.
- Agent switching does not call OKX.
- Agent switching does not call Python Trade Engine.
- Agent switching does not POST `/events`.
- Agent switching does not mutate backend strategy.
- Agent switching does not affect SIM-2 runtime.

## 8. Panel Mapping To TARGET_REFERENCE_UI

TopStatusBar:
- Shows Mission Control title, current phase, uptime, market mood, current persona, risk level, online/source status, read-only/shadow/audit marker, and current time.

AIProfilePanel:
- Shows AI trader dossier, agent selector, agent chips, avatar block, codename, role, uptime, growth stage, source, and read-only safety boundary.

VitalsGrid:
- Shows selected-agent vitals as readable metric cards with progress bars.

PositionOverview:
- Shows current position summary, mark price, direction, PnL, data source, and no-position fallback text.

WatchlistPanel:
- Shows observed symbols with price/change and sparkline.

CurrentPlaybackPanel:
- Shows current episode/card with source and timestamp.

AISelfNarrativePanel:
- Shows narrative source badge, readable narration, current understanding, hesitation, action, next confirmation condition, goal, next action, and recap.

DecisionTimeline:
- Shows recent event-derived decision nodes with source badge and audit marker.

MarketPerceptionMap:
- Shows price/change, fallback chart marker, compact chart, AI cognitive summary, and key metrics.

RiskMonitorPanel:
- Shows risk metrics, risk exposure, RiskSentinel note, source label, and audit-only status.

MultiAgentCouncilSummary:
- Shows final action, consensus/conflict, winning/dissenting agents, source label, and audit marker.

CounterfactualPanel:
- Shows actual choice, if-trade path, if-wait path, regret score, and source.

LearningAuditPanel:
- Shows learning patterns and suggestions as display-only observations.

BehaviorQualityPanel:
- Shows patience, discipline, adaptability/risk awareness style gauges and selected-agent traits.

ExceptionMonitorPanel:
- Shows WebSocket/API/trade/risk exception metrics.

EpisodeTimeline:
- Shows horizontal scene cards with type, source, timestamp, title, summary, and audit/shadow markers.

## 9. Source Label Clarity

Visible labels:
- `V4_LIVE_WS_EVENT` -> 实时流
- `V4_REPLAY_EVENT` -> 回放
- `DEGRADED_CACHED` -> 缓存降级
- `LOCAL_EVENT_FILE` -> 本地事件文件
- `REAL_PYTHON_SNAPSHOT` -> Python快照
- `FALLBACK` -> 回退数据
- `MISSING` -> 缺失
- `DISCONNECTED` -> 未连接
- `CONNECTING` -> 连接中
- `RECONNECTING` -> 重连中
- `STALE` -> 过期
- `ERROR` -> 错误

Internal labels are preserved in hidden diagnostic labels for regression tests. Fallback, replay, degraded, stale, and missing states are never displayed as live.

## 10. Safety Boundary

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST `/events`: NO
- PySide sends mutation requests: NO
- UI exposes execution button: NO
- UI exposes approval button: NO
- UI exposes strategy mutation control: NO
- UI exposes learning promotion control: NO
- Agent switching mutates backend strategy: NO
- Agent switching sends network command: NO
- `EXECUTION_CANDIDATE` audit-only: YES
- `EXECUTION_INTENT` audit-only: YES
- fallback displayed as live: NO
- replay displayed as live: NO
- degraded displayed as live: NO
- stale displayed as live: NO
- SIM-2 was not stopped: YES

## 11. Screenshots

- `reports/ui/mission_control_layout_v3_before.png`
- `reports/ui/mission_control_layout_v3_after.png`
- `reports/ui/mission_control_layout_v3_target_reference.png`
- `reports/ui/mission_control_layout_v3_agent_traderagent.png`
- `reports/ui/mission_control_layout_v3_agent_risksentinel.png`
- `reports/ui/mission_control_layout_v3_agent_chiefarbiter.png`
- `reports/ui/mission_control_layout_v3_agent_momentumscout.png`
- `reports/ui/mission_control_layout_v3_agent_arbitragespecialist.png`

Screenshots were generated from isolated UI fixtures. No SIM-2 process was stopped, restarted, modified, or cleaned up.

## 12. Test Results

| command | result | notes |
| --- | --- | --- |
| `python -m unittest tests.test_mission_control_layout_contract_v3` | PASS | 5 tests OK |
| `python -m unittest tests.test_mission_control_agent_switching` | PASS | 4 tests OK |
| `python -m unittest tests.test_mission_control_ui2_readability` | PASS | 4 tests OK |
| `python -m unittest tests.test_desktop_client` | PASS | 4 tests OK |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK |
| `python -m unittest tests.test_pyside_v4_live_event_cache` | PASS | 8 tests OK |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK |
| `python -m unittest tests.test_pyside_v4_live_view_model_overlay` | PASS | 8 tests OK |
| `python -m unittest tests.test_pyside_v4_live_ui_integration` | PASS | 10 tests OK |
| `python -m unittest tests.test_pyside_v4_live_reconnect` | PASS | 13 tests OK |
| `python -m unittest tests.test_pyside_v4_live_degraded_mode` | PASS | 11 tests OK |
| `python -m unittest tests.test_pyside_v4_live_smoke_safety` | PASS | 8 tests OK |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK |
| `python -m unittest discover -s tests` | PASS | 193 tests OK; warnings only from third-party Dash/Starlette deprecations |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Known environment notice: git is not on PATH |

Stage 2D live smoke runner was not run during UI-3 to avoid any chance of interfering with SIM-2 or external processes.

## 13. Acceptance Decision

`PARTIAL_ACCEPTED_UI3`

Acceptance basis:
- `MissionControlPageV3` is now default.
- Legacy fallback is available.
- Main layout is significantly closer to TARGET_REFERENCE_UI.
- Agent switching works and is UI-only.
- Source labels and audit labels are preserved.
- UI exposes no execution, approval, strategy mutation, or learning promotion controls.
- Stage 1.5 / 2A / 2B / 2C / 2D regressions pass.
- Full unittest discovery passes.
- SIM-2 was not stopped, restarted, modified, or used as a runtime dependency.

Remaining reason for partial:
- The implementation is not yet a strict 1:1 visual reproduction of TARGET_REFERENCE_UI.
- Some right-column summaries and bottom scene cards still need UI-4 visual-density polish.
- The AI avatar and market chart are functional approximations rather than target-level art/market visualization.
