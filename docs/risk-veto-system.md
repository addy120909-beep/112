# Risk Veto System V4.2

RiskSentinel has hard veto power over council decisions.

Veto triggers include:

- RiskSentinel risk score above veto threshold.
- Any agent risk score reaches extreme range.
- Confidence-risk gap is too large.
- Mind State is `RISK_OFF`.
- RiskSentinel is missing or fails critically.

When vetoed:

- Arbiter final action must be `WAIT` or `REDUCE_RISK`.
- `execution_candidate=false`.
- Optional `EXECUTION_CANDIDATE` event is not emitted.
- Frontend shows a read-only Risk Veto banner.

RiskSentinel failure is treated as SAFE_MODE / RISK_OFF behavior.
