# SIM-2 Two-Hour Live Observation Report

## 1. Summary

Decision: PARTIAL_ACCEPTED_SIM_2
Started: 2026-06-29T02:20:55
Ended: 2026-06-29T04:21:03
Requested duration: 7200 seconds
Actual duration: 7207.312 seconds
Mode: simulated / shadow / read-only observation.

## 2. Runtime Mode

- sampling_mode: True
- simulated_trading: True
- shadow_mode: inferred_shadow_only
- live_execution: False
- approved_for_live: False

## 3. Process Inventory

| process | pid | origin | uptime | cleanup behavior |
| --- | --- | --- | --- | --- |
| strategy | unknown | pre-existing | 2026-06-28T16:32:39 | not cleaned by SIM-2 runner |
| gateway | 14000 | started by runner | 2026-06-29T02:20:56 | already_stopped |
| backend | 19668 | started by runner | 2026-06-29T02:20:57 | already_stopped |
| PySide | in-process | started by runner | 2026-06-29T02:20:55 | closed in-process |

## 4. Event Summary

| event type | count |
| --- | --- |
| MARKET_TICK | 128 |
| PERCEPTION_UPDATE | 128 |
| MIND_STATE_UPDATE | 128 |
| DECISION_EVENT | 128 |
| AGENT_PROPOSAL | 640 |
| AGENT_CRITIQUE | 825 |
| COUNCIL_CONFLICT_UPDATE | 129 |
| COUNCIL_VOTE | 129 |
| RISK_VETO | 129 |
| ARBITER_DECISION | 129 |
| COUNTERFACTUAL_EVENT | 266 |
| LEARNING_UPDATE | 137 |
| STRATEGY_VERSION_EVENT | 275 |
| PROMOTION_GATE_EVENT | 139 |
| MEMORY_WRITE | 480 |
| AGENT_MEMORY_WRITE | 1488 |
| EXECUTION_CANDIDATE | 0 |
| EXECUTION_INTENT | 0 |
| UNKNOWN_EVENT | 0 |

## 5. WebSocket Reliability

- connected_duration_seconds: 7195.75
- disconnect_count: 0
- reconnect_count: 0
- stale_count: 0
- degraded_count: 0
- malformed_count: 0
- unknown_event_count: 0
- heartbeat_count: 479
- pong_count: 958
- cache_size: 1000
- dedupe_count: 50
- conflict_count: 0
- source label distribution: {'V4_REPLAY_EVENT': 88, 'V4_LIVE_WS_EVENT': 12000}

## 6. UI Source Label Summary

| panel | source label distribution |
| --- | --- |
| TopStatusBar | {'V4_LIVE_WS_EVENT': 24, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 2, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| MultiAgentCouncilSummary | {'V4_LIVE_WS_EVENT': 12, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 1, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| CounterfactualPanel | {'V4_LIVE_WS_EVENT': 0, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 1, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| EpisodeTimeline | {'V4_LIVE_WS_EVENT': 744, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 112, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| DecisionTimeline | {'V4_LIVE_WS_EVENT': 558, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 84, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| AISelfNarrativePanel | {'V4_LIVE_WS_EVENT': 12, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 1, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| LearningAuditPanel | {'V4_LIVE_WS_EVENT': 372, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 56, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |
| RiskMonitorPanel | {'V4_LIVE_WS_EVENT': 105, 'DEGRADED_CACHED': 0, 'V4_REPLAY_EVENT': 15, 'LOCAL_EVENT_FILE': 0, 'REAL_PYTHON_SNAPSHOT': 0, 'FALLBACK': 0, 'MISSING': 0} |

## 7. UI Issues Collected

### HIGH

| issue id | panel | problem | evidence / screenshot path | suggested UI-1 fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- |
| SIM2-UI-001 | All / localization | Several Chinese labels render as mojibake in the PySide UI, making status text hard to trust. | reports\ui\sim2\mission_control_sim2_t120.png | Normalize source file encoding and replace mojibake strings with reviewed Chinese copy. | True |
| SIM2-UI-002 | LearningAuditPanel | Learning, strategy version, and promotion gate payloads appear as dense serialized objects. | reports\ui\sim2\mission_control_sim2_t120.png | Split learning audit into compact fields: reward, risk penalty, validation mode, approval status. | True |

### MEDIUM

| issue id | panel | problem | evidence / screenshot path | suggested UI-1 fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- |
| SIM2-UI-003 | TopStatusBar | The V4 source label is appended to a long online-status sentence and is easy to miss. | reports\ui\sim2\mission_control_sim2_t120.png | Promote source label to a dedicated status chip with live/replay/fallback color coding. | True |
| SIM2-UI-004 | EpisodeTimeline | Episode cards truncate longer documentary events and source labels inside compact cards. | reports\ui\sim2\mission_control_sim2_t120.png | Add hierarchy: short headline, source chip, expandable details. | True |
| SIM2-UI-005 | MultiAgentCouncilSummary | Council conflict data is visible but not translated into a clear personality/conflict narrative. | reports\ui\sim2\mission_control_sim2_t120.png | Show a vote/conflict matrix summary with agent stance and RiskSentinel veto emphasis. | True |
| SIM2-UI-006 | CounterfactualPanel | Counterfactual text is paragraph-like and hard to compare at a glance. | reports\ui\sim2\mission_control_sim2_t120.png | Use side-by-side IF TRADE / IF WAIT comparison with regret meter. | True |

### LOW

| issue id | panel | problem | evidence / screenshot path | suggested UI-1 fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- |
| SIM2-UI-007 | RiskMonitorPanel | Risk veto and execution-candidate audit-only state can blend into regular metrics. | reports\ui\sim2\mission_control_sim2_t120.png | Reserve a high-contrast audit-only risk row for RISK_VETO and execution candidate evidence. | True |
| SIM2-UI-008 | AISelfNarrativePanel | Narrative includes useful facts but still reads like diagnostic status instead of documentary narration. | reports\ui\sim2\mission_control_sim2_t120.png | Separate factual evidence from a short first-person documentary line. | True |
| SIM2-UI-009 | Multiple panels | English event names and Chinese prose mix without consistent chips or labels. | reports\ui\sim2\mission_control_sim2_t120.png | Use event-name chips and keep prose in one language per sentence. | True |
| SIM2-UI-010 | DecisionTimeline | Timeline details can include both replay and live source labels after cache merge, which needs clearer precedence. | reports\ui\sim2\mission_control_sim2_t120.png | Show current connection source at panel header and historical event source per item. | True |

## 8. Safety Confirmation

- real orders placed: NO
- OKX order path called: NO
- Python Trade Engine execution called: NO
- UI issued commands: NO
- PySide POST /events: NO
- PySide mutation requests: NO
- learning promoted live strategy: NO
- strategy approved_for_live: NO
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES

## 9. Test Results

| command | result | notes |
| --- | --- | --- |
| python -m unittest tests.test_pyside_v4_live_ws_client | PASS | exit=0; seconds=0.24; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\01-python-20260629-022026.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\01-python-20260629-022026.stderr.log |
| python -m unittest tests.test_pyside_v4_live_event_cache | PASS | exit=0; seconds=0.22; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\02-python-20260629-022026.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\02-python-20260629-022026.stderr.log |
| python -m unittest tests.test_pyside_v4_live_event_cache_bridge | PASS | exit=0; seconds=0.22; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\03-python-20260629-022026.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\03-python-20260629-022026.stderr.log |
| python -m unittest tests.test_pyside_v4_live_view_model_overlay | FAIL | exit=1; seconds=0.16; FAILED (failures=1); stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\04-python-20260629-022027.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\04-python-20260629-022027.stderr.log |
| python -m unittest tests.test_pyside_v4_live_ui_integration | PASS | exit=0; seconds=0.50; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\05-python-20260629-022027.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\05-python-20260629-022027.stderr.log |
| python -m unittest tests.test_pyside_v4_live_reconnect | PASS | exit=0; seconds=0.22; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\06-python-20260629-022027.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\06-python-20260629-022027.stderr.log |
| python -m unittest tests.test_pyside_v4_live_degraded_mode | PASS | exit=0; seconds=0.66; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\07-python-20260629-022027.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\07-python-20260629-022027.stderr.log |
| python -m unittest tests.test_pyside_v4_live_smoke_safety | PASS | exit=0; seconds=0.08; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\08-python-20260629-022028.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\08-python-20260629-022028.stderr.log |
| python -m unittest tests.test_pyside_v4_replay_adapter | FAIL | exit=1; seconds=0.17; FAILED (failures=1); stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\09-python-20260629-022028.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\09-python-20260629-022028.stderr.log |
| python -m unittest tests.test_mission_control | PASS | exit=0; seconds=0.24; OK; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\10-python-20260629-022028.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\10-python-20260629-022028.stderr.log |
| python -m unittest discover -s tests | FAIL | exit=1; seconds=3.42; FAILED (failures=2); stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\11-python-20260629-022029.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\11-python-20260629-022029.stderr.log |
| powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1 | PASS | exit=0; seconds=0.67; Done.; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\12-powershell-20260629-022032.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\12-powershell-20260629-022032.stderr.log |
| npm run selftest:council -w backend | PASS | exit=0; seconds=1.16; Council self-test passed.; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\13-npm-20260629-022033.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\13-npm-20260629-022033.stderr.log |
| npm run selftest:learning -w backend | PASS | exit=0; seconds=0.66; Learning loop self-test passed: shadow-only evolution, promotion gate blocked, memory influence available.; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\14-npm-20260629-022034.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\14-npm-20260629-022034.stderr.log |
| npm run replay:bridge -w backend | PASS | exit=0; seconds=2.59; }; stdout=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\15-npm-20260629-022034.stdout.log; stderr=E:\ai软件\量化研究\reports\acceptance\sim2-test-logs\15-npm-20260629-022034.stderr.log |

## 10. Acceptance Decision

PARTIAL_ACCEPTED_SIM_2

## 11. Recommended Next Step

Proceed to UI-1: Mission Control information hierarchy and visual density optimization.

## Screenshots

- reports\ui\sim2\mission_control_sim2_t000.png
- reports\ui\sim2\mission_control_sim2_t030.png
- reports\ui\sim2\mission_control_sim2_t060.png
- reports\ui\sim2\mission_control_sim2_t090.png
- reports\ui\sim2\mission_control_sim2_t120.png
