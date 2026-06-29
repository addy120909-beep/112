# Multi-Agent Council Testing Strategy

Backend self-test entry:

```powershell
npm run selftest:council -w backend
```

Required checks covered by the self-test script:

- every registered agent returns a valid proposal
- malformed proposal is rejected by event validation
- agent timeout falls back without crashing council
- RiskSentinel veto blocks execution candidates
- high conflict forces WAIT
- low consensus forces WAIT
- malformed event becomes UNKNOWN_EVENT
- learning updates vote weights only
- council strategy version remains shadow-only

Manual integration checks after Node.js is available:

```powershell
npm install
npm run typecheck
npm run selftest:learning -w backend
npm run selftest:council -w backend
npm run build
npm run dev
```

Frontend checks:

- WebSocket receives `AGENT_PROPOSAL`, `COUNCIL_VOTE`, `ARBITER_DECISION`.
- Zustand store updates agent proposals, critiques, votes, vetoes and arbiter decisions.
- Risk veto banner is read-only.
- No buy/sell/open/close manual execution controls appear in Mission Control.
