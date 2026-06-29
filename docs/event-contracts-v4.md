# Event Contracts V4

## V4.1 Learning + Evolution Addendum

V4.1 extends the event backbone into a closed, shadow-only learning loop:

```text
MARKET_TICK
-> PERCEPTION_UPDATE
-> MIND_STATE_UPDATE
-> DECISION_EVENT
-> OUTCOME_EVENT
-> COUNTERFACTUAL_EVENT
-> LEARNING_UPDATE
-> STRATEGY_VERSION_EVENT
-> PROMOTION_GATE_EVENT
-> MEMORY_WRITE
```

Safety rule:

- Learning events can adjust only V4.1 shadow strategy state.
- `executionApproved` must remain `false` in this scaffold.
- `PROMOTION_GATE_EVENT.approved` must remain `false` until a future ADR and human approval define execution integration.
- No V4.1 event is allowed to change the existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading`.

## Base Event

```json
{
  "id": "uuid",
  "timestamp": "2026-06-28T18:05:06.000Z",
  "type": "MARKET_TICK",
  "source": "market_data",
  "payload": {}
}
```

## Event Types

- `MARKET_TICK`
- `PERCEPTION_UPDATE`
- `MIND_STATE_UPDATE`
- `DECISION_EVENT`
- `OUTCOME_EVENT`
- `MEMORY_WRITE`
- `COUNTERFACTUAL_EVENT`
- `LEARNING_UPDATE`
- `STRATEGY_VERSION_EVENT`
- `PROMOTION_GATE_EVENT`
- `SYSTEM_ERROR`
- `CLIENT_SUBSCRIBED`
- `UNKNOWN_EVENT`

## Market Tick

```json
{
  "symbol": "BTC-USDT-SWAP",
  "price": 60385.4,
  "markPrice": 60384.6,
  "volume": 1520,
  "volumeRatio": 1.22,
  "spreadBps": 4.2,
  "volatility": 0.008,
  "timestamp": "2026-06-28T18:05:06.000Z"
}
```

## Perception Update

```json
{
  "symbol": "BTC-USDT-SWAP",
  "regimeType": "liquidity_thin",
  "trendDirection": "flat",
  "signalQuality": 0.42,
  "confidence": 0.58,
  "riskSignals": ["liquidity_thin"],
  "observations": ["spread 8.2 bps"]
}
```

## Mind State Update

```json
{
  "previousState": "OBSERVING",
  "activeState": "LEARNING",
  "trigger": "sample_or_memory_signal",
  "stabilityScore": 0.74,
  "confidence": 0.78,
  "safeMode": false,
  "reason": "A learning sample or memory update is more important than immediate action."
}
```

## Decision Event

```json
{
  "action": "RECORD_SAMPLE",
  "confidence": 0.58,
  "reasoning": "Market is useful as a learning sample, not an execution signal.",
  "timestamp": "2026-06-28T18:05:06.000Z",
  "executionAllowed": false,
  "evidence": ["regime:liquidity_thin"]
}
```

## Memory Write

```json
{
  "memoryType": "pattern",
  "key": "BTC-USDT-SWAP:LEARNING:RECORD_SAMPLE",
  "summary": "LEARNING -> RECORD_SAMPLE: Market is useful as a learning sample.",
  "linkedEventIds": ["uuid"],
  "importance": 0.66
}
```

## Counterfactual Event

```json
{
  "baseDecisionAction": "RECORD_SAMPLE",
  "ifTrade": {
    "expectedOutcome": "Higher chance of noisy or costly execution.",
    "riskDelta": 42
  },
  "ifWait": {
    "expectedOutcome": "More data can be collected while avoiding weak execution.",
    "riskDelta": 21
  },
  "regretScore": 0.21,
  "conclusion": "Waiting or recording sample is favored."
}
```

## Outcome Event

```json
{
  "decisionAction": "RECORD_SAMPLE",
  "symbol": "BTC-USDT-SWAP",
  "simulated": true,
  "profitOutcome": 0.124,
  "riskExposure": 0.31,
  "missedOpportunity": 0.08,
  "observationWindowMs": 60000,
  "outcomeQuality": 0.71,
  "reason": "Deterministic V4.1 shadow outcome from confidence, signal quality, liquidity, volatility, and mind stability."
}
```

## Learning Update

```json
{
  "trajectoryId": "traj_00000042",
  "shadowMode": true,
  "reward": {
    "trajectoryId": "traj_00000042",
    "rewardScore": 0.66,
    "riskPenalty": 0.14,
    "stabilityScore": 0.74,
    "correctnessScore": 0.82,
    "missedOpportunityPenalty": 0.02,
    "finalScore": 0.5,
    "explanation": "reward=0.66 riskPenalty=0.14 stability=0.74 regret=0.18"
  },
  "currentVersion": "v4.1.3",
  "suggestedVersion": "v4.1.4",
  "parameterDrift": {
    "entryThreshold": 0.625,
    "riskSensitivity": 0.57
  },
  "learningEvents": ["trajectory:traj_00000042", "final_score:0.5", "regime:transition_zone"],
  "memoryInfluence": {
    "perceptionWeightDelta": 0.002,
    "decisionConfidenceDelta": 0.006,
    "mindStabilityDelta": 0.01
  }
}
```

## Strategy Version Event

```json
{
  "version": "v4.1.4",
  "parentVersion": "v4.1.3",
  "status": "shadow",
  "parameters": {
    "entryThreshold": 0.625,
    "exitThreshold": 0.414,
    "riskSensitivity": 0.57,
    "volatilityFilter": 0.497,
    "confidenceFloor": 0.512,
    "regimeBias": {
      "mean_reversion_favorable": 0.58,
      "trend_favorable": 0.54,
      "liquidity_thin": 0.22,
      "transition_zone": 0.372,
      "noise_dominated": 0.18,
      "breakout_preparation": 0.44,
      "unknown": 0.2
    }
  },
  "changedParameters": {
    "entryThreshold": 0.625,
    "riskSensitivity": 0.57
  },
  "reason": "Shadow drift from trajectory traj_00000042.",
  "performanceDelta": 0,
  "createdAt": "2026-06-28T18:05:06.000Z",
  "executionApproved": false
}
```

## Promotion Gate Event

```json
{
  "version": "v4.1.4",
  "approved": false,
  "validationMode": "shadow",
  "consistentRewardImprovement": true,
  "reducedRegretScore": true,
  "stableMindStateTransitions": true,
  "reason": "Shadow candidate only. Human approval and a future ADR are required before execution integration."
}
```
