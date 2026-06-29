# Mission Control UI-1 Information Hierarchy Polish Report（Mission Control UI-1 信息层级优化报告）

## 1. Summary（摘要）

UI-1 deepened the PySide Mission Control display layer: information hierarchy, visual density, Chinese-first source labels, read-only audit wording, and documentary-style presentation now align more closely with the white/ice-blue reference image.

This stage did not change SIM-2, strategy execution, OKX behavior, Python Trade Engine behavior, Stage 2D WebSocket reliability core logic, or any mutation/write-back path.

Current acceptance decision: `ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`.

## 2. Files Changed（修改文件）

- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `tests/test_mission_control_ui_polish.py`
- `docs/acceptance/mission-control-ui1-information-hierarchy-polish-report.md`
- `reports/ui/mission_control_ui1_polish.png`
- `reports/ui/mission_control_ui1_after.png`
- `README.md`
- `CHANGELOG.md`
- `HANDOFF.md`
- `project_memory/CURRENT_STATUS.md`
- `project_memory/NEXT_TASK.md`
- `project_memory/CHANGELOG.md`
- `project_memory/HANDOFF.md`
- `project_memory/SESSION_SUMMARIES/2026-06-29-session.md`

## 3. Visual Improvements（视觉优化）

| Panel | UI-1 improvement |
| --- | --- |
| TopStatusBar | Keeps the white/blue status strip, visible source chip, read-only Shadow/Audit-only chip, and compact state cards. |
| AIProfilePanel | Adds a Chinese-first Python snapshot chip and read-only profile context, closer to the reference left-side AI dossier. |
| VitalsGrid | Adds an explicit data-source chip for base vitals and keeps compact life-sign cards. |
| PositionOverview | Preserves read-only position display and marks unavailable positions as observation-only rather than fake holdings. |
| WatchlistPanel | Adds Python snapshot and fallback-chart chips so sparklines cannot be mistaken for live market data. |
| AISelfNarrativePanel | Keeps structured documentary beats: current understanding, hesitation, current action, next confirmation condition. |
| MultiAgentCouncilSummary | Reads as an internal AI committee, with final arbiter, conflict, consensus, winning/dissenting agents, and audit-only marker. |
| DecisionTimeline | Shows cognitive state transitions with per-node source chips and audit markers. |
| EpisodeTimeline | Presents V4 events as scene cards with Chinese event names, source chips, and audit-only labels. |
| CounterfactualPanel | Keeps actual action, if-trade, if-wait, regret score, and audit-only source context. |
| MarketPerceptionMap | Adds explicit fallback chart marking; fallback waves are labeled `回退图形 / 非实时行情`. |
| RiskMonitorPanel | Emphasizes RiskSentinel and execution-candidate audit-only state. |
| LearningAuditPanel | Uses shorter Chinese learning/promotion summaries and display-only wording. |
| BehaviorQualityPanel | Keeps auxiliary behavior gauges compact. |
| ExceptionMonitorPanel | Keeps reconnect/stale/degraded diagnostics low intensity and read-only. |

## 4. Reference Image Alignment（参考图对齐）

- Top status bar: closer to the reference image through a white/blue strip, compact cards, time block, source chip, and read-only mode chip.
- Left AI dossier: closer through AI profile, abstract avatar, snapshot source chips, vitals, holding, watchlist, and now-playing scene card.
- Center narrative stage: closer through the AI self-narrative panel, decision timeline, market/cognition map, and bottom episode replay.
- Right monitoring area: closer through stacked risk, learning, behavior, exception, council, and counterfactual cards.
- Bottom episode replay: uses scene cards and source chips rather than raw logs.

## 5. Data-Source Clarity（数据来源清晰度）

| Internal label | UI display | UI rule |
| --- | --- | --- |
| `V4_LIVE_WS_EVENT` | 实时流 | Blue/cyan badge; only shown for explicit live events. |
| `V4_REPLAY_EVENT` | 回放 | Replay badge; never shown as live. |
| `DEGRADED_CACHED` | 缓存降级 | Amber degraded badge; never shown as live. |
| `LOCAL_EVENT_FILE` | 本地事件文件 | Local-file badge. |
| `REAL_PYTHON_SNAPSHOT` | Python快照 | Snapshot badge for base account/position/profile facts. |
| `FALLBACK` | 回退数据 | Fallback badge; never shown as live. |
| `MISSING` | 缺失 | Missing badge rather than blank UI. |
| `DISCONNECTED` | 未连接 | Disconnected state badge. |
| `CONNECTING` | 连接中 | Connecting state badge. |
| `RECONNECTING` | 重连中 | Reconnecting state badge. |
| `STALE` | 过期 | Stale badge; never shown as live. |
| `ERROR` | 错误 | Visible non-panic error badge. |

Visible badges prefer Chinese display text. Internal labels are preserved in hidden labels and tooltips for diagnostics/tests.

## 6. Documentary Narrative Improvements（纪录片叙事优化）

- AI self narrative is organized into four short documentary beats.
- EpisodeTimeline uses Chinese scene names for proposal, critique, vote, veto, arbiter, counterfactual, learning, memory, candidate audit, and intent audit events.
- MultiAgentCouncilSummary frames the V4 council as an internal personality committee.
- CounterfactualPanel compares actual/wait/trade paths without implying execution.
- RiskMonitorPanel marks veto and execution-candidate evidence as audit-only.
- LearningAuditPanel displays learning updates and promotion gates as observation-only summaries.
- MarketPerceptionMap labels fallback charts clearly as non-real-time.

## 7. Safety Boundary（安全边界）

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST /events: NO
- PySide sends mutation requests: NO
- UI exposes execution button: NO
- UI exposes approval button: NO
- UI exposes strategy mutation control: NO
- UI exposes learning promotion control: NO
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES
- fallback displayed as live: NO
- replay displayed as live: NO
- degraded displayed as live: NO
- stale displayed as live: NO
- SIM-2 was not stopped: YES

## 8. Screenshots（截图）

- `reports/ui/mission_control_ui1_polish.png`
- `reports/ui/mission_control_ui1_before.png`
- `reports/ui/mission_control_ui1_after.png`
- `reports/ui/sim2/mission_control_sim2_t000.png` read as prior SIM-2 evidence only; not modified by UI-1.

## 9. Test Results（测试结果）

| command | result | notes |
| --- | --- | --- |
| `python -m unittest tests.test_mission_control_ui_polish` | PASS | 9 tests OK. |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ws_client` | PASS | 19 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_event_cache_bridge` | PASS | 18 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_view_model_overlay` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_ui_integration` | PASS | 10 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_reconnect` | PASS | 13 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_degraded_mode` | PASS | 11 tests OK. |
| `python -m unittest tests.test_pyside_v4_live_smoke_safety` | PASS | 8 tests OK. |
| `python -m unittest tests.test_pyside_v4_replay_adapter` | PASS | 12 tests OK. |
| `python -m unittest discover -s tests` | PASS | 179 tests OK. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1` | PASS | Known non-blocking notice: global `git` not on PATH. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_live_ui_stage2d_smoke.ps1 -RunSeconds 10` | DEFERRED | Deferred this UI-1 pass to avoid any chance of interfering with running SIM-2. |

## 10. Remaining UI Issues（剩余 UI 问题）

### blocking

- None.

### non-blocking

- Some gateway payload details still contain compact English tags when the source event itself uses English fields.
- The market chart remains a simplified fallback visualization when real chart data is unavailable.
- Right-column density is improved but still a candidate for a dedicated UI-2 pass.

### future UI-2

- Further payload-level Chinese prose polishing.
- Better adaptive wrapping for very long agent reasoning text.
- Optional tooltip pass for source priority and event provenance.
- Optional chart component upgrade if real market series is available.

## 11. SIM-2 Interaction（SIM-2 交互）

- SIM-2 was running during this UI-1 pass: YES, per user instruction/context.
- UI-1 stopped SIM-2: NO.
- UI-1 restarted SIM-2: NO.
- UI-1 modified SIM-2 runtime: NO.
- UI-1 used SIM-2 snapshots/data: YES, read-only existing report/screenshot were inspected.
- Stage 2D smoke runner was deferred in this UI-1 pass to avoid possible SIM-2 interference.

## 12. Acceptance Decision（验收结论）

`ACCEPTED_UI1_INFORMATION_HIERARCHY_POLISH`

Acceptance criteria met:

1. UI does not crash.
2. Source labels are clearer and Chinese-first.
3. Major panel hierarchy is clearer.
4. UI broadly aligns with the white/blue reference image.
5. `EXECUTION_CANDIDATE` displays as audit-only.
6. `EXECUTION_INTENT` displays as audit-only.
7. fallback does not masquerade as live.
8. replay does not masquerade as live.
9. degraded does not masquerade as live.
10. stale does not masquerade as live.
11. No execution button.
12. No approval button.
13. No strategy control button.
14. No learning promotion control.
15. Tests passed.
16. Offscreen mount and screenshots passed.
17. Stage 1.5 / 2A / 2B / 2C / 2D regression tests passed.
18. SIM-2 was not stopped or interfered with.
