# Council Execution Bridge Stage 1

Stage 1 is a dry-run audit bridge for AI Trader Documentary OS V4.2.

It converts eligible shadow `EXECUTION_CANDIDATE` events into `EXECUTION_INTENT` audit records only.

It does not execute orders.

It does not call OKX.

It does not call the Python Trade Engine.

It does not change `execution_allowed`, `sampling_mode`, `simulated_trading`, strategy parameters, or live/demo mode.

## Runtime Flags

Default behavior is disabled:

```text
COUNCIL_EXECUTION_BRIDGE_ENABLED=false
COUNCIL_EXECUTION_MODE=disabled
COUNCIL_EXECUTION_KILL_SWITCH=false
```

To run Stage 1 dry-run auditing:

```text
COUNCIL_EXECUTION_BRIDGE_ENABLED=true
COUNCIL_EXECUTION_MODE=dry_run
COUNCIL_EXECUTION_AUDIT_DIR=reports/council_execution
COUNCIL_EXECUTION_KILL_SWITCH_PATH=runtime/council_execution_kill_switch.json
```

If the kill switch env var is true, or the kill switch file exists with `{"enabled": true}`, every candidate is rejected.

## Event Flow

```mermaid
flowchart LR
  Candidate["EXECUTION_CANDIDATE shadow only"] --> Bridge["CouncilExecutionBridge"]
  Bridge --> Gates["Stage 1 Gate Matrix"]
  Gates --> Intent["EXECUTION_INTENT audit event"]
  Intent --> Jsonl["dry_run_intents.jsonl / rejected_intents.jsonl"]
  Gates --> Blocked["execution_allowed=false"]
```

## Gate Matrix

Stage 1 checks:

- BridgeEnabled
- Stage1DryRunMode
- KillSwitch
- CandidateShape
- ShadowCandidateOnly
- NotLiveApproved
- CandidateIsExecutionCandidate
- SupportedAction
- NotDuplicate
- NoOrderCalls

Any failed gate produces a rejected `EXECUTION_INTENT` with `execution_allowed=false`.

## Output Files

```text
reports/council_execution/
  dry_run_intents.jsonl
  rejected_intents.jsonl
```

Each record includes:

- `intent_id`
- `candidate_id`
- `decision_id`
- `stage=stage_1_dry_run`
- `mode=dry_run`
- `dry_run=true`
- `execution_allowed=false`
- `approved_for_live=false`
- gate results
- rejection reason if blocked
- source candidate trace
- risk controls proving OKX and Trade Engine calls are forbidden

## Safety Rule

`EXECUTION_INTENT` is not an order request.

`EXECUTION_INTENT` is not live approval.

`EXECUTION_INTENT` is not simulated trading approval.

It is only an audit artifact for replay, validation, and future human review.
