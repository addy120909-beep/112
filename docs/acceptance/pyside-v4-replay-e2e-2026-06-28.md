# PySide V4 Replay E2E Acceptance - 2026-06-28

## Result

Status: PASS.

Report:
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.json`

## Scope

This validates Stage 1.5: real V4 gateway `/replay` to PySide Mission Control in read-only replay mode.

Included:
- Temporary V4 gateway startup.
- Temporary V4 backend startup.
- Gateway `GET /replay` validation.
- PySide `V4ReplayAdapter` positive read from real replay URL.
- PySide fallback test with gateway unavailable.
- Safety unit tests for read-only behavior.

Excluded:
- Live WebSocket subscription in PySide.
- OKX calls from the V4 adapter.
- Python Trade Engine calls.
- Order placement.
- Strategy mutation.
- Learning promotion.
- `EXECUTION_CANDIDATE` approval.

## Replay Evidence

Replay URL during the successful run:
- `http://127.0.0.1:29830/replay`

Replay returned 1200 events.

Event types observed:
- `MARKET_TICK`
- `PERCEPTION_UPDATE`
- `MIND_STATE_UPDATE`
- `DECISION_EVENT`
- `OUTCOME_EVENT`
- `AGENT_PROPOSAL`
- `AGENT_CRITIQUE`
- `COUNCIL_CONFLICT_UPDATE`
- `COUNCIL_VOTE`
- `RISK_VETO`
- `ARBITER_DECISION`
- `COUNTERFACTUAL_EVENT`
- `LEARNING_UPDATE`
- `MEMORY_WRITE`
- `AGENT_MEMORY_WRITE`
- `AGENT_LEARNING_UPDATE`
- `PROMOTION_GATE_EVENT`
- `STRATEGY_VERSION_EVENT`
- `EXECUTION_CANDIDATE`

Note: the short backend run naturally produced the council, arbiter, counterfactual, learning, memory, and risk events. It did not naturally produce an execution candidate quickly enough, so the acceptance runner transparently injected one audit-only `EXECUTION_CANDIDATE` seed through the gateway event ingestion endpoint. This was not produced by PySide, and it was marked in the report as `seeded_execution_audit_event=True`.

The seeded candidate was blocked/audit-only:
- `shadow_mode=true`
- `approved_for_live=false`
- no OKX call
- no Trade Engine call
- no order path
- no live approval

## PySide Assertions

Positive replay validation:
- source label: `V4_REPLAY_EVENT`
- council status: `V4_REPLAY_EVENT: Arbiter WAIT`
- counterfactual source: `V4_REPLAY_EVENT / COUNTERFACTUAL_EVENT / actual=OBSERVE`
- episode/timeline overlays were generated from V4 replay events.

Fallback validation:
- gateway unavailable case did not crash.
- fallback source label was `LOCAL_EVENT_FILE`.
- fallback was not disguised as `V4_REPLAY_EVENT`.

## Safety Tests

`tests/test_pyside_v4_replay_adapter.py` now covers:
- replay client uses GET only.
- replay client does not call `/events`, `/execute`, `/orders`, or `/trade`.
- `V4_GATEWAY_URL` is supported and maps to `/replay`.
- `EXECUTION_CANDIDATE` is audit-only.
- `EXECUTION_INTENT` is audit-only.
- malformed replay events do not crash overlay generation.
- unknown event types become `UNKNOWN_EVENT`.
- gateway down falls back without pretending to be replay.
- cached fallback is marked as `FALLBACK`.
- event cache dedupes replay events.

## Commands

```powershell
python -m unittest tests.test_pyside_v4_replay_adapter
python -m unittest tests.test_mission_control
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_pyside_v4_replay_e2e.ps1 -RunSeconds 8 -StartupTimeoutSeconds 30
python -m unittest discover -s tests
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1
```

Results:
- `tests.test_pyside_v4_replay_adapter`: 12 tests OK.
- `tests.test_mission_control`: 8 tests OK.
- PySide V4 replay E2E: PASS.
- Full unittest discovery: 75 tests OK.
- Project status check: PASS, with known global git PATH notice.

## Safety Boundary

PySide Stage 1.5 remains observation only:
- PySide only reads replay events.
- PySide does not post to gateway.
- PySide does not send backend commands.
- PySide does not call OKX.
- PySide does not call Python Trade Engine.
- PySide does not approve `EXECUTION_CANDIDATE`.
- execution-related V4 events are shown only as audit data.

Stage 2 live WebSocket observation still requires a new ADR and explicit user acceptance.
