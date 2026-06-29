# ADR-0012: AI Trader Documentary OS V4 Monorepo

编号: ADR-0012

日期: 2026-06-28

状态: Accepted

## 问题（Context）

Mission Control V4 needs a runnable production-grade scaffold for an AI Trader Documentary Operating System. The system must be real-time, event-driven, and state-machine based. It must not be a UI-only dashboard and must not interfere with the existing Trade Engine or simulated sampling strategy.

## 可选方案（Options）

### 方案 A：继续在现有 PySide Mission Control 内堆叠 V4 逻辑

优点:
- Reuses existing desktop UI.

缺点:
- Blurs UI and intelligence boundaries.
- Harder to stream events to multiple clients.
- Harder to share schemas between backend and UI.

### 方案 B：建立独立 TypeScript monorepo

优点:
- Shared contracts between backend, gateway, and frontend.
- Clear service boundaries.
- React UI can remain a pure visualization layer.
- Event schemas and state machine are centralized in `/core`.

缺点:
- Requires Node.js runtime.
- Adds a second application stack next to the current Python system.

### 方案 C：Python backend + React frontend split

优点:
- Reuses Python experience.

缺点:
- Requires duplicated schemas or generated bindings.
- More friction for frontend state contracts.

## 最终决定（Decision）

Use方案 B: an independent TypeScript monorepo with:

- `/core`
- `/backend`
- `/stream-gateway`
- `/frontend`
- `/docs`

This scaffold is an observation and simulation system only. It does not modify the existing trading strategy, Trade Engine, simulated trading mode, or execution safety gates.

## 影响（Consequences）

优点:
- Full event-driven flow is explicit.
- Mind state machine is deterministic and shared.
- Frontend has no intelligence logic.
- Gateway supports replay and real-time streaming.

风险:
- Current machine may need Node.js installed before local execution.
- Future integration with existing Python runtime requires an adapter.

未来限制:
- V4 UI must remain observation-only.
- V4 events cannot imply trading permission.
- Any connection from V4 Decision Engine to real execution requires a new ADR and explicit human approval.

## 未来是否允许修改？

允许细化，但不能 remove:
- event backbone
- deterministic state machine
- safe fallback state
- no-execution boundary
- frontend-as-visualization-only boundary
