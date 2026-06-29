# Mission Control UI-2 Readability Agent Switching Report（Mission Control UI-2 可读性与智能体切换报告）

## 1. Summary（摘要）

UI-2 completed a focused Mission Control readability and information-architecture pass. It adds read-only agent switching in the AI dossier, reduces right-column density with tabs, increases episode-card readability, improves source-label clarity, and keeps the UI in the same white/ice-blue Mission Control direction.

This stage did not stop, restart, modify, or clean up SIM-2. It did not change Stage 2D WebSocket reliability core logic, strategy execution, OKX behavior, Python Trade Engine behavior, or any mutation/write-back path.

Current acceptance decision: `ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`.

## 2. Current Screenshot Defects Addressed（当前截图缺陷修复）

| Defect | UI-2 response |
| --- | --- |
| 文字显示不全 | Increased readable panel space, added stronger wrapping, raised scene-card width, and kept important fields as short summaries. |
| 卡片拥挤 | Rebalanced left/center/right proportions and moved the overpacked right stack into tabs. |
| source label 不清 | Kept Chinese visible labels while preserving internal labels in hidden text/tooltips. |
| 右侧过密 | Added `RightMonitorTabs`: 风险, 委员会, 反事实, 成长, 异常. |
| AI自述不可读 | Kept the four-beat narrative structure: 当前理解, 当前犹豫, 当前行动, 下一步确认条件. |
| 市场图空白过大 | Market perception now keeps a compact chart plus readable AI cognition summary and core metrics. |
| 剧集卡片不可读 | Episode cards are wider and horizontally scrollable; latest scenes use source/audit badges. |
| AI档案不能切换智能体 | Added `AgentSelector` and read-only selected-agent ViewModel transform. |
| 中英混排 | Added Chinese roles, source names, event names, and agent-specific narrative copy. |
| fallback/缺失数据不清 | Missing/fallback/degraded/stale states remain distinct and never render as live. |
| audit-only 不清 | `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain “执行候选审计 / 执行意图审计”. |
| 风险/veto 不突出 | RiskSentinel receives dedicated wording, vitals, risk panel note, and veto-oriented narrative. |

## 3. Files Changed（修改文件）

- `src/trading_system/mission_control/agent_directory.py`
- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/theme.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_mission_control_agent_switching.py`
- `tests/test_mission_control_ui2_readability.py`
- `reports/ui/mission_control_ui2_readability_before.png`
- `reports/ui/mission_control_ui2_readability_after.png`
- `reports/ui/mission_control_ui2_agent_traderagent.png`
- `reports/ui/mission_control_ui2_agent_risksentinel.png`
- `reports/ui/mission_control_ui2_agent_chiefarbiter.png`
- `reports/ui/mission_control_ui2_agent_momentumscout.png`
- `reports/ui/mission_control_ui2_agent_arbitragespecialist.png`
- `docs/acceptance/mission-control-ui2-readability-agent-switching-report.md`

Memory/docs updated after implementation:

- `README.md`
- `CHANGELOG.md`
- `HANDOFF.md`
- `project_memory/CURRENT_STATUS.md`
- `project_memory/NEXT_TASK.md`
- `project_memory/CHANGELOG.md`
- `project_memory/HANDOFF.md`
- `project_memory/SESSION_SUMMARIES/2026-06-29-session.md`

## 4. Layout Changes（布局变化）

| Region | UI-2 behavior |
| --- | --- |
| TopStatusBar | Keeps compact mission status, runtime, market mood, selected personality, risk, connection/source state, and read-only/audit mode. |
| Left Column | AI dossier now contains “观察对象” selector, selected-agent identity, roster, source badges, vitals, position/watchlist, and current scene. |
| Center Stage | Main documentary reading surface: AI self narrative, cognitive transition, market/cognition map, and episode replay. |
| Right Column | Dense monitoring stack moved into `QTabWidget#RightMonitorTabs` to reduce visual pressure. |
| Bottom Timeline | Episode replay uses wider horizontal scene cards instead of forcing every event into narrow cards. |

## 5. Agent Switching（智能体切换）

`available_agents` includes:

- `TraderAgent` -> 主交易员
- `ConservativeGuardian` -> 保守守门员
- `MomentumScout` -> 动量侦察员
- `ArbitrageSpecialist` -> 套利专家
- `ContrarianAnalyst` -> 逆向分析师
- `RiskSentinel` -> 风险哨兵
- `ChiefArbiter` -> 首席仲裁者

`selected_agent_id` defaults to `TraderAgent`. `MissionControlViewModel.with_selected_agent(agent_id)` is a pure local display transform. It changes the selected dossier, vitals, narrative, council emphasis, risk note, learning display, and episode framing, but it does not call the backend, mutate strategy, post events, approve execution, or touch SIM-2.

The UI mechanism is `QComboBox#AgentSelector` in `AIProfilePanel`, plus `MissionControlPage.select_agent()` for tests/screenshots. Missing or unknown agent ids normalize back to `TraderAgent`, so missing data shows fallback/missing observations without crashing.

## 6. Panel Improvements（面板优化）

| Panel | UI-2 improvement |
| --- | --- |
| TopStatusBar | Keeps status chips compact and source/read-only state visible. |
| AIProfilePanel | Adds obvious “观察对象” selector, roster, selected-agent role/type/source, and read-only wording. |
| VitalsGrid | Supports selected-agent metrics such as risk alertness, veto strength, momentum sensitivity, spread confidence, and arbiter confidence. |
| PositionOverview | Remains read-only and keeps account/position facts sourced from Python snapshot rather than V4 overlay. |
| WatchlistPanel | Keeps fallback chart/source badges so non-real-time visuals are not mistaken for live market data. |
| AISelfNarrativePanel | Shows agent-specific four-beat narrative copy instead of raw fragments. |
| DecisionTimeline | Keeps recent cognitive/event nodes with source/audit markers. |
| MarketPerceptionMap | Shows a compact chart, core market metrics, and AI cognition summary. |
| RiskMonitorPanel | Emphasizes veto, execution-candidate audit state, and selected-agent risk note. |
| MultiAgentCouncilSummary | Displays committee state and selected-agent viewpoint without raw payload dumping. |
| CounterfactualPanel | Keeps actual/if-trade/if-wait/regret comparison and source marker. |
| LearningAuditPanel | Remains “今日成长” / display-only with no promotion control. |
| BehaviorQualityPanel | Stays auxiliary and no longer competes with higher priority right-side panels. |
| ExceptionMonitorPanel | Stays low-priority in the 异常 tab. |
| EpisodeTimeline | Wider scene cards, source badges, audit/shadow markers, and horizontal scroll. |

## 7. Source Label Clarity（数据源标签清晰度）

| Internal label | Chinese display | Masquerade rule |
| --- | --- | --- |
| `V4_LIVE_WS_EVENT` | 实时流 | Only explicit live events may show live. |
| `V4_REPLAY_EVENT` | 回放 | Never shown as live. |
| `DEGRADED_CACHED` | 缓存降级 | Never shown as live. |
| `LOCAL_EVENT_FILE` | 本地事件文件 | Never shown as live. |
| `REAL_PYTHON_SNAPSHOT` | Python快照 | Base account/position/profile facts only. |
| `FALLBACK` | 回退数据 | Never shown as live. |
| `MISSING` | 缺失 | Visible missing state, not blank. |
| `DISCONNECTED` | 未连接 | Connection state only. |
| `CONNECTING` | 连接中 | Connection state only. |
| `RECONNECTING` | 重连中 | Connection state only. |
| `STALE` | 过期 | Never shown as live. |
| `ERROR` | 错误 | Visible error state. |

## 8. Documentary Improvements（纪录片表达优化）

- AI 自述: selected-agent voice now changes between trader, guardian, scout, arbitrage, contrarian, risk, and arbiter perspectives.
- 内部委员会: council summary can highlight the selected personality while preserving the full committee context.
- 反事实复盘: if-trade vs if-wait remains explicit and audit-only.
- 剧集回放: V4 events appear as scene cards instead of raw logs.
- 风险哨兵: RiskSentinel gets veto-first wording and risk-focused metrics.
- 今日成长: learning updates remain display-only and do not look like buttons.
- 认知地图: market cognition is summarized in readable bullets and core metrics.

## 9. Safety Boundary（安全边界）

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST /events: NO
- PySide sends mutation requests: NO
- UI exposes execution button: NO
- UI exposes approval button: NO
- UI exposes strategy mutation control: NO
- UI exposes learning promotion control: NO
- Agent switching mutates backend strategy: NO
- Agent switching sends network command: NO
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES
- fallback displayed as live: NO
- replay displayed as live: NO
- degraded displayed as live: NO
- stale displayed as live: NO
- SIM-2 was not stopped: YES

## 10. Screenshots（截图）

- `reports/ui/mission_control_ui2_readability_before.png`
- `reports/ui/mission_control_ui2_readability_after.png`
- `reports/ui/mission_control_ui2_agent_traderagent.png`
- `reports/ui/mission_control_ui2_agent_risksentinel.png`
- `reports/ui/mission_control_ui2_agent_chiefarbiter.png`
- `reports/ui/mission_control_ui2_agent_momentumscout.png`
- `reports/ui/mission_control_ui2_agent_arbitragespecialist.png`

Not generated:

- `reports/ui/mission_control_ui2_sim2_live_snapshot.png` was deferred because UI-2 did not read, stop, restart, or manipulate the running SIM-2 process. The UI-2 evidence screenshots were generated from an isolated offscreen in-memory fixture.

## 11. Test Results（测试结果）

| command | result | notes |
| --- | --- | --- |
| `python -m unittest tests.test_mission_control_ui2_readability` | PASS | 3 tests OK. |
| `python -m unittest tests.test_mission_control_agent_switching` | PASS | 4 tests OK. |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK. |
| `python -m unittest tests.test_mission_control_ui_polish` | PASS | 9 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_view_model_overlay` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ui_integration` | PASS | 10 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_reconnect` | PASS | 13 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_degraded_mode` | PASS | 11 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_smoke_safety` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK. |
| `python -m unittest discover -s tests` | PASS | 186 tests OK; dependency deprecation warnings only. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Known non-blocking notice: global `git` not on PATH. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10` | DEFERRED | Deferred in UI-2 to avoid any chance of stopping, restarting, or touching running SIM-2. |

## 12. Remaining UI Issues（剩余 UI 问题）

### blocking

- None.

### non-blocking

- Some payload-derived text still contains compact English keys when the incoming event payload uses English field names.
- Full-window screenshots still show dense information because Mission Control is a high-density desktop surface.
- Right-side tabs reduce density, but each tab can still receive a dedicated UI-3 content polish pass.

### future UI-3

- Better payload summarization for V4 event dictionaries.
- More robust tooltip/expand detail behavior for long reasons.
- Stronger responsive rules for smaller-than-16:9 windows.
- Optional per-agent visual highlighting inside the council tab.

### future Alpha-1

- Alpha planning must stay separate from UI polish and must not add execution controls without an explicit safety review.

## 13. Acceptance Decision（验收结论）

`ACCEPTED_UI2_READABILITY_AGENT_SWITCHING`

Acceptance criteria met:

1. UI does not crash.
2. Major text is readable and no common mojibake markers are detected by project status scan.
3. Large-scale truncation is significantly reduced.
4. Right-column density is significantly improved with tabs.
5. AI self narrative remains structured and readable.
6. Episode replay uses wider readable cards.
7. Source labels are clear and preserve internal labels.
8. fallback/replay/degraded/stale do not masquerade as live.
9. AI dossier supports agent switching.
10. TraderAgent, RiskSentinel, and ChiefArbiter screenshots were generated.
11. Agent switching does not affect backend strategy.
12. Agent switching sends no mutation/network command.
13. No execution, approval, strategy mutation, or learning promotion control exists.
14. Required UI-2, Stage 1.5, Stage 2A, Stage 2B, Stage 2C, Stage 2D, Mission Control, and full discovery tests passed.
15. Offscreen mount and screenshots passed.
16. SIM-2 was not stopped, restarted, modified, cleaned up, or used as a screenshot source.
