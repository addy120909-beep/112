# Multi-Agent Strategy Council V4.2

V4.2 adds an internal strategy council to AI Trader Documentary OS. It is an observation and explanation layer, not a new trading bot.

```mermaid
flowchart LR
  Market["Market Snapshot"] --> Perception["Shared Perception Snapshot"]
  Perception --> Runtime["Agent Runtime + Sandbox"]
  Runtime --> Proposals["Agent Proposals"]
  Proposals --> Debate["Critiques + Debate"]
  Debate --> Conflict["Conflict Scoring"]
  Conflict --> Vote["Weighted Voting"]
  Vote --> Sentinel["RiskSentinel Veto"]
  Sentinel --> Arbiter["ChiefArbiter Decision"]
  Arbiter --> Candidate["Shadow EXECUTION_CANDIDATE"]
  Candidate --> Bridge["Stage 1 Council Execution Bridge"]
  Bridge --> Intent["Dry-run EXECUTION_INTENT audit"]
  Arbiter --> Counterfactual["Counterfactual Evaluation"]
  Counterfactual --> Learning["Learning Loop"]
  Learning --> Memory["Agent Memory + Performance"]
Memory --> Stream["Event Bus + WebSocket"]
Stream --> UI["Mission Control Observation UI"]
```

Runtime pipeline:

`Market -> Perception -> Mind State -> Existing Decision -> Council Proposals -> Critiques -> Conflict -> Vote -> Risk Veto -> Arbiter -> Council Counterfactual -> Agent Learning -> Memory -> Event Bus -> WebSocket -> Frontend`

Agents:

- ConservativeGuardian: capital preservation, prefers WAIT / REDUCE_RISK.
- MomentumScout: trend continuation and breakout shadow proposals.
- ArbitrageSpecialist: spread, liquidity and market-neutral structure.
- ContrarianAnalyst: exhaustion and false-breakout challenge voice.
- RiskSentinel: veto authority.
- ChiefArbiter: synthesizes proposals, critiques, votes and veto; does not execute.

Safety:

- Default mode is shadow.
- No individual agent can execute.
- `EXECUTION_CANDIDATE` is an auditable candidate event, not execution permission.
- Stage 1 `EXECUTION_INTENT` is an auditable dry-run bridge record, not an order request.
- `approved_for_live=false` and `executionApproved=false` stay default.
- Existing Python Trade Engine and OKX order paths are untouched.

Run commands after Node.js 20+ / npm 10+ are available:

```powershell
npm install
npm run selftest:council -w backend
npm run typecheck
npm run dev
```
