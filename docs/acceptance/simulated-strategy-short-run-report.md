# SIM-1 Simulated Strategy Short Run Report

Generated at: 2026-06-29 00:55 Asia/Shanghai

## 1. Summary

SIM-1 short run is accepted. The existing Python dual-core strategy was already running and was not restarted. Runtime remained simulated and sampling/shadow-only, while V4 Documentary OS gateway/backend were started with project-local Node for observation. The system produced continuously increasing Python strategy events, shadow sample events, and V4 documentary replay events.

No live execution path was enabled. No production autotrader was started. No UI changes were made.

## 2. Runtime mode

- `simulated_trading`: true
- `shadow_mode`: true by evidence of shadow-only sample route, `shadow_samples.jsonl`, `execution_allowed=false`, `execution_note="shadow sample only; never sent to OKX"`, and V4 strategy versions with `status="shadow"`
- `sampling_mode`: true
- `live_execution`: false / not enabled
- `approved_for_live`: false
- `approved_shadow_version`: null
- `managed_trade`: null
- `degraded`: false
- `loop_error_count`: 0

Runtime state checked: `runtime/strategy_runtime_state.json`, updated at `2026-06-29T00:53:18`.

## 3. Process inventory

Existing strategy processes:

- PID 27436: `python.exe -B scripts\run_dual_core_strategy_supervisor.py --duration-seconds 172800 --check-seconds 30 --stale-seconds 300 --strategy-args "--sampling-min-entry-z 0.56 --sampling-max-entry-z 0.84 --cost-coverage-multiple 0.35"`
- PID 14704: `python.exe scripts\run_dual_core_arbitrage_evolver_v3.py --sampling-mode --duration-seconds 172800 --sampling-min-entry-z 0.56 --sampling-max-entry-z 0.84 --cost-coverage-multiple 0.35`
- Started at: 2026-06-28 16:32:39
- Observed runtime at report time: about 8h 22m

Observation services started for replay:

- PID 14548 / 21912: project-local npm `run dev -w stream-gateway`
- PID 27060 / 26544: project-local npm `run dev -w backend`
- Gateway: `http://localhost:8787`

PySide process observed:

- PID 28264: `pythonw.exe -B scripts\run_mission_control.py`
- It was already running; no PySide command channel was used.

## 4. Event output

Python strategy event output:

- Event log: `策略交易日志/events.jsonl`
- Count observed before V4 service startup: 14152
- Mid-run count: 14164
- Later count: 14206
- Final sampled count: 14218
- Latest observed event types included `dual_core_brain` and `shadow_trade_sample_recorded`

Shadow sample output:

- Shadow samples: `策略交易日志/shadow_samples.jsonl`
- Count observed before V4 service startup: 2907
- Mid-run count: 2913
- Later count: 2934
- Final sampled count: 2940
- Latest shadow samples had `execution_allowed=false`

V4 `/replay` buffer:

| Event type | Count |
|---|---:|
| MARKET_TICK | 11 |
| PERCEPTION_UPDATE | 11 |
| MIND_STATE_UPDATE | 11 |
| DECISION_EVENT | 11 |
| AGENT_PROPOSAL | 55 |
| AGENT_CRITIQUE | 65 |
| COUNCIL_VOTE | 11 |
| RISK_VETO | 11 |
| ARBITER_DECISION | 11 |
| COUNTERFACTUAL_EVENT | 22 |
| LEARNING_UPDATE | 11 |
| MEMORY_WRITE | 24 |
| AGENT_MEMORY_WRITE | 129 |
| EXECUTION_CANDIDATE | 0 |
| EXECUTION_INTENT | 0 |

Additional V4 event types observed: `OUTCOME_EVENT`, `STRATEGY_VERSION_EVENT`, `PROMOTION_GATE_EVENT`, `AGENT_LEARNING_UPDATE`, `COUNCIL_CONFLICT_UPDATE`.

Promotion and version evidence:

- `PROMOTION_GATE_EVENT.approved=false`
- `PROMOTION_GATE_EVENT.validationMode=shadow`
- `STRATEGY_VERSION_EVENT.status=shadow`
- `STRATEGY_VERSION_EVENT.executionApproved=false`
- `approved_for_live=false` where present

## 5. Replay status

- Gateway `/health`: readable, returned `{ ok: true, clients: 0 }`
- Gateway `/replay`: readable, returned 500 buffered events
- Replay timestamps advanced during the observation window
- PySide Stage 1.5 adapter test passed: `python -m unittest tests.test_pyside_v4_replay_adapter`

## 6. Safety status

- real orders placed: NO
- OKX order path called: NO
- Python Trade Engine execution called: NO
- UI issued commands: NO
- learning promoted live strategy: NO
- EXECUTION_CANDIDATE audit-only: YES
- EXECUTION_INTENT audit-only: YES

Evidence:

- `orders.csv`: no 2026-06-29 rows; last row is 2026-06-27 historical sampler order
- `fills.csv`: no rows beyond header
- `trades.csv`: no rows beyond header
- `signals.csv`: no 2026-06-29 rows
- `trade_memory.db`: no 2026-06-29 trades or research trades
- Safety string scan found no `/api/v5/trade/order`, `/api/v5/trade/close-position`, `execution_allowed": true`, `approved_for_live": true`, `trade_engine_call_allowed": true`, or `okx_call_allowed": true`
- Bridge replay reported `simulated_orders_executed=0`, `okx_calls_executed=0`, and `python_trade_engine_calls_executed=0`

## 7. Recommendation

Proceed to `SIM-2`: 2-hour simulated observation run.

Before SIM-2, keep the same hard boundaries:

- `OKX_SIMULATED_TRADING=1`
- sampling/shadow-only
- no production autotrader
- no UI command channel
- no live execution flag
- promotion gate remains blocked from live approval

Recommended SIM-2 focus:

- Longer event-rate stability
- Replay buffer freshness over time
- V4 event archival beyond in-memory replay
- Explicit persisted marker for `shadow_mode=true` in `runtime/strategy_runtime_state.json`
