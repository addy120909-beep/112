# Arbiter Decision Rules V4.2

ChiefArbiter does not analyze raw market directly. It receives:

- agent proposals
- critiques
- conflict score
- weighted vote
- RiskSentinel veto

Rules:

- If `risk_vetoed=true`, final action is `WAIT` or `REDUCE_RISK`.
- If `internal_conflict > 0.75`, final action defaults to `WAIT` unless confidence is above `0.9` and risk is low.
- If `consensus_score < 0.55`, final action is `WAIT` or `OBSERVE`.
- `execution_candidate=true` only when:
  - no risk veto
  - consensus score >= `0.65`
  - confidence >= `0.7`
  - conflict <= `0.6`
  - action is BUY or SELL

Even when true, the candidate remains shadow-only and blocked from live execution.
