# Agent Event Contracts V4.2

All V4.2 events use the shared envelope:

```json
{
  "id": "string",
  "timestamp": "ISO-8601",
  "type": "AGENT_PROPOSAL",
  "source": "agent_runtime",
  "payload": {}
}
```

New event types:

- `AGENT_PROPOSAL`
- `AGENT_CRITIQUE`
- `COUNCIL_CONFLICT_UPDATE`
- `COUNCIL_VOTE`
- `RISK_VETO`
- `ARBITER_DECISION`
- `EXECUTION_CANDIDATE`
- `EXECUTION_INTENT`
- `AGENT_MEMORY_WRITE`
- `AGENT_LEARNING_UPDATE`
- `AGENT_ERROR`

Validation rules:

- Proposal confidence and risk score are `0..1`.
- Expected reward must be finite.
- Reasoning is required.
- Risk veto blocks execution candidates.
- Execution candidates must be `shadow_mode=true` and `approved_for_live=false`.
- Stage 1 execution intents must be `stage=stage_1_dry_run`, `mode=dry_run`, `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.

Unknown or malformed events are converted to `UNKNOWN_EVENT` by the shared EventBus and must not crash backend or frontend.

Example `EXECUTION_CANDIDATE` payload:

```json
{
  "candidate_id": "council_00000001:execution_candidate:123",
  "decision_id": "council_00000001:arbiter:123",
  "timestamp": 123,
  "symbol": "BTC-USDT",
  "action": "BUY",
  "shadow_mode": true,
  "approved_for_live": false,
  "validation_status": "blocked_shadow_mode",
  "required_gates": ["RiskSentinel", "SafePromotionGate", "ExecutionValidationLayer", "HumanApproval"],
  "reason": "Shadow execution candidate only."
}
```

Example Stage 1 `EXECUTION_INTENT` payload:

```json
{
  "intent_id": "dry_intent_candidate_1",
  "candidate_id": "candidate_1",
  "decision_id": "decision_1",
  "created_at": "2026-06-28T12:00:00.000Z",
  "candidate_timestamp": 1782657600000,
  "stage": "stage_1_dry_run",
  "mode": "dry_run",
  "symbol": "BTC-USDT-SWAP",
  "action": "BUY",
  "dry_run": true,
  "execution_allowed": false,
  "approved_for_live": false,
  "status": "recorded_dry_run",
  "rejection_reason": null,
  "idempotency_key": "stage1:candidate_1",
  "audit_path": "reports/council_execution/dry_run_intents.jsonl",
  "gate_results": [
    {
      "gate": "NoOrderCalls",
      "passed": true,
      "reason": "passed"
    }
  ],
  "source_candidate": {
    "validation_status": "blocked_shadow_mode",
    "shadow_mode": true,
    "approved_for_live": false,
    "reason": "Shadow execution candidate only."
  },
  "risk_controls": {
    "bridge_enabled": true,
    "kill_switch_active": false,
    "human_approval_required": true,
    "okx_call_allowed": false,
    "trade_engine_call_allowed": false
  }
}
```

`EXECUTION_INTENT` is an audit artifact. It is not an order request and must not be consumed by OKX or the Python Trade Engine.
