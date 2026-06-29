# AI Trader Documentary Operating System V4

This document describes the runnable V4 monorepo scaffold.

## V4.1 Learning + Evolution Loop

V4.1 upgrades the scaffold into Self-Evolving AI Trader Documentary OS V4.1.

This is a shadow-only learning system. It learns from simulated outcomes and counterfactual regret, generates traceable strategy versions, and exposes the evolution history to the UI. It does not modify the existing Python Trade Engine and does not approve execution.

New backend modules:

- `ExperienceCollector`: records trajectories as Market -> Perception -> MindState -> Decision -> Outcome.
- `OutcomeSimulator`: creates deterministic shadow outcomes.
- `RewardFunction`: computes reward, risk penalty, stability score, correctness score, missed opportunity penalty, and final score.
- `StrategyEvolutionEngine`: evaluates trajectories, computes reward, applies parameter drift, and creates shadow strategy versions.
- `LearningLoopEngine`: coordinates outcome, reward, evolution, promotion gate, and memory influence.

New frontend modules:

- `LearningAuditPanel`: reward and final score trend.
- `StrategyEvolutionTree`: shadow version timeline and blocked execution state.
- `FailureReplayPanel`: high-regret decisions and corrected behavior.

Closed loop:

```text
Market Data
-> Perception
-> Mind State
-> Decision
-> Outcome
-> Counterfactual Evaluation
-> Reward Computation
-> Learning Update
-> Strategy Adjustment
-> Memory Update
-> Back to Perception / Mind / Decision as small shadow memory influence
```

Safety:

- `shadowMode=true` for learning updates.
- Strategy versions are `shadow` in this scaffold.
- `executionApproved=false` for every generated version.
- `PROMOTION_GATE_EVENT.approved=false` until a future ADR and human approval define promotion.
- Memory influence only nudges V4 observation confidence/stability. It is not connected to OKX orders or the existing Python strategy runtime.

## Purpose

AI Trader Documentary OS V4 is a real-time, event-driven, state-machine-based observation system. It is not a trading dashboard and not an execution terminal. The UI visualizes backend intelligence events.

## Monorepo Structure

```text
/
  core/             Shared event contracts, validation, event bus, state machine
  backend/          Market simulator, perception, mind, decision, memory, counterfactual pipeline
  stream-gateway/   HTTP event ingestion and WebSocket streaming gateway
  frontend/         React + TypeScript observer UI
  docs/             Architecture and event contracts
```

## Full Runtime Flow

```text
Market Tick
-> Perception Engine
-> Mind State Machine
-> Decision Engine
-> Memory System
-> Outcome Simulator
-> Counterfactual Engine
-> Learning Loop / Strategy Evolution / Promotion Gate
-> Event Bus / Stream Gateway
-> Frontend Zustand Store
-> Mission Control UI Rendering
```

## Services

### Core

- Defines `MissionEvent`.
- Defines supported event types.
- Validates events.
- Defines deterministic mind state transitions.
- Provides fallback safe state: `OBSERVING`.

### Backend

- Runs a market feed simulator.
- Converts ticks into perception signals.
- Selects a single active mind state.
- Generates explainable decisions.
- Writes in-memory episodic/pattern memories.
- Simulates shadow outcomes for learning.
- Generates if-trade / if-wait counterfactuals.
- Generates shadow learning updates, strategy versions, and promotion gate events.
- Writes learning, failed-decision, and corrected-pattern memories.
- Publishes every stage to the stream gateway.

### Stream Gateway

- Accepts `POST /events`.
- Serves `GET /health`.
- Serves `GET /replay`.
- Provides WebSocket `/ws`.
- Supports subscription messages.
- Keeps last N events in replay buffer.
- Enforces WebSocket backpressure safety.
- Converts invalid events into `UNKNOWN_EVENT` instead of crashing.

### Frontend

- React + TypeScript + Zustand.
- Connects to WebSocket stream.
- Replays initial event history.
- Updates UI state from events only.
- Renders AI mind state, perception, decisions, memory, and counterfactuals.
- Renders learning audit, strategy evolution tree, and failure replay.

## State Machine

States:

- `OBSERVING`
- `WAITING`
- `LEARNING`
- `CONFUSED`
- `EXECUTING`
- `RECOVERY`
- `RISK_OFF`

Priority:

```text
RISK_OFF > RECOVERY > EXECUTING > CONFUSED > LEARNING > OBSERVING > WAITING
```

Fallback:

```text
OBSERVING
```

Invalid transitions are blocked and replaced by safe fallback.

## Run

Install Node.js 20+ and npm 10+.

```powershell
npm install
npm run dev
```

Individual services:

```powershell
npm run dev:gateway
npm run dev:backend
npm run dev:frontend
npm run selftest:learning -w backend
```

URLs:

- Gateway health: `http://localhost:8787/health`
- Gateway WebSocket: `ws://localhost:8787/ws`
- Frontend: `http://localhost:5173`
