# ADR-0013: Learning And Evolution Loop V4.1

Number: ADR-0013

Date: 2026-06-28

Status: Accepted

## Context

AI Trader Documentary OS V4 has a real-time event pipeline:

Market Tick -> Perception -> Mind State -> Decision -> Memory -> Counterfactual -> Stream Gateway -> Frontend.

The next required capability is a closed learning and evolution loop that turns passive simulation into adaptive intelligence. This affects event contracts, backend pipeline ordering, memory semantics, strategy parameter versioning, and frontend observability.

The main safety risk is accidental self-modification of live or demo trading behavior. The Constitution forbids automatic strategy/parameter changes without human approval.

## Options

### Option A: Directly mutate execution strategy parameters

Pros:
- Fastest feedback path.

Cons:
- Violates the Constitution.
- Can silently change trading behavior.
- Hard to audit and roll back.

### Option B: Shadow learning with versioned candidate strategies

Pros:
- Learning is continuous and observable.
- Parameter drift is traceable.
- Safe promotion gate can validate improvement without execution authority.
- Does not touch the existing Python Trade Engine.

Cons:
- Requires more event types and UI surfaces.
- Does not immediately improve live/demo trading execution.

### Option C: Offline-only learning reports

Pros:
- Very safe.

Cons:
- Not a real closed loop.
- Does not make V4.1 adaptive in real time.

## Decision

Use Option B.

Implement V4.1 as a shadow-only learning and evolution loop:

- Collect complete trajectories.
- Simulate or ingest outcomes.
- Compute deterministic rewards.
- Generate learning updates.
- Apply parameter drift only to the V4.1 shadow strategy state.
- Generate versioned strategy candidates.
- Run a safe promotion gate.
- Publish all changes as events.
- Write learning memories.

No learning output may directly modify the existing Python Trade Engine, live/demo execution settings, order path, or production deployment.

## Consequences

Pros:
- V4.1 becomes self-evolving in observable simulation.
- Every adjustment has reason, parameters, and performance delta.
- Failure replay and learning audit become first-class UI concepts.
- Human approval remains mandatory before any execution integration.

Risks:
- Future developers may mistake candidate versions for execution permission.
- Too many versions can create noise without pruning.
- Reward quality depends on outcome quality.

Future constraints:
- `executionApproved` must remain false in this scaffold.
- Strategy versions can be `shadow` or `candidate`; `validated` requires a future ADR and human approval.
- Any bridge from V4.1 strategy versions to the existing Python Trade Engine requires a new ADR.

## Future Modification

Allowed only if:

- The Constitution remains the highest priority.
- A future ADR defines validation evidence, rollback, and manual approval flow.
- V4.1 learning stays explainable, traceable, and replayable.
