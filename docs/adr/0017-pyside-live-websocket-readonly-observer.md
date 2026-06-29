# ADR-0017: PySide Live WebSocket Read-Only Observer

编号：ADR-0017

日期：2026-06-29

状态：Accepted

适用范围：AI Trader Documentary OS V4 / PySide Mission Control Stage 2A + Stage 2B only

Accepted scope:

- Stage 2A: Live WebSocket Client Skeleton.
- Stage 2B: Live Event Cache Integration.
- Connect to `/ws` only when explicitly enabled.
- Subscribe only to read-only channels.
- Record connection status, diagnostics, normalized inbound events, and cache-ready event snapshots only.
- Merge live events into a read-only event cache with replay + live dedupe and source labels.
- No UI integration.
- No `MissionControlViewModel` overlay.
- No execution path.
- No mutation path.
- Stage 2C / Stage 2D / Stage 2E remain unimplemented and are not accepted as completed by this status change.

## 问题（Context）

Stage 1 已完成 PySide Mission Control Read-Only V4 Replay Adapter。

Stage 1.5 已通过真实 V4 Gateway `/replay` 到 PySide Mission Control 的只读端到端验收：

- `/replay` 返回真实 V4 events。
- PySide 能显示 `V4_REPLAY_EVENT`。
- Gateway 不可用时 fallback 到 `LOCAL_EVENT_FILE`，不会伪装成 replay。
- `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` 仅作为 audit-only 数据展示。

当前缺口是：真实 PySide 桌面 UI 还没有订阅 V4 Gateway `/ws` live event stream。React/Zustand V4 已有 WebSocket 消费链路，但 PySide 仍以 Python snapshot + replay overlay 为主。

根据 Constitution，Mission Control 永远是 AI 的观察中心、解释中心、监控中心、审计中心、风险中心和研究进化中心，不是交易软件。Stage 2 必须只补齐实时观察链路，不得引入控制、审批、交易、策略修改或学习推广能力。

## 当前代码检查摘要

已检查 Stage 1 / Stage 1.5 文件：

- `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`
- `reports/acceptance/pyside-v4-replay-e2e-20260628-232504/pyside-v4-replay-e2e-report.md`
- `docs/acceptance/pyside-v4-replay-e2e-2026-06-28.md`
- `src/trading_system/mission_control/v4_events/replay_client.py`
- `src/trading_system/mission_control/v4_events/normalizer.py`
- `src/trading_system/mission_control/v4_events/event_cache.py`
- `src/trading_system/mission_control/v4_events/view_mapper.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/window.py`
- `tests/test_pyside_v4_replay_adapter.py`
- `scripts/run_pyside_v4_replay_e2e.ps1`

已检查 V4 WebSocket / Gateway 文件：

- `stream-gateway/src/StreamGateway.ts`
- `core/src/events.ts`
- `core/src/validation.ts`
- `backend/src/pipeline/DocumentaryEngine.ts`
- `frontend/src/store/missionStore.ts`
- `frontend/src/stream/connectStream.ts`
- `stream-gateway/src/config.ts`

PySide / Qt 能力检查：

- `PySide6.QtWebSockets`: available.
- `QWebSocket`: available.
- `QThread`: available.
- `QTimer`: available.
- `Signal` / `Slot`: available.
- 当前 PySide refresh loop：`MissionControlWindow` 使用 `QTimer` 周期调用 `refresh()`，先读取 Python snapshot，再叠加 `V4ReplayAdapter.overlay()`。

## 可选方案（Options）

### Option A: Qt 原生 QWebSocket

优点：

- 与 PySide / Qt event loop 集成自然。
- 可用 Signal / Slot 更新只读 event cache 状态。
- 不需要额外 Python thread model。
- 更适合桌面 UI 生命周期和 shutdown 管理。
- 当前环境检查确认 `PySide6.QtWebSockets.QWebSocket` 可用。

缺点：

- 依赖 PySide6 QtWebSockets 模块在目标环境可用。
- 如果未来打包环境缺少 QtWebSockets，需要 fallback 方案。
- 必须严格限制 outbound message allowlist，避免 UI 通道被误用成命令通道。

### Option B: 后台线程 WebSocket client

可选实现：

- `QThread` worker。
- Python `websocket-client`。
- Python `websockets`。
- 标准库不直接支持 WebSocket。

优点：

- 网络读取与 UI 线程隔离。
- 依赖选择更灵活。
- 可在没有 QtWebSockets 的环境中使用。

缺点：

- 需要显式线程安全、停止机制、异常处理和重连管理。
- 更容易出现 UI 跨线程更新、死锁、退出残留 worker 等问题。
- 引入额外 Python dependency 时需要单独依赖审查。

### Option C: 继续只使用 `/replay`

优点：

- 风险最低。
- Stage 1.5 已验证。
- 无 live 连接生命周期复杂度。

缺点：

- PySide 仍无法实时观察 V4 council / counterfactual / learning / memory 事件。
- 用户看到的桌面 Mission Control 不具备 live documentary feeling。
- React 与 PySide 的实时观察能力继续不一致。

## 最终决定（Decision）

选择 Option A 为推荐实现：PySide Mission Control Stage 2 将在只读观察模式下使用 Qt 原生 `QWebSocket` 接入 V4 Gateway `/ws`。

如果目标运行环境缺少 `PySide6.QtWebSockets`，允许退回 Option B：`QThread` + 明确依赖声明的 read-only WebSocket worker。

无论使用哪种方案，都必须满足：

- 不阻塞 UI 线程。
- 不直接从 WebSocket callback 完整重绘 UI。
- 只写入 live event cache。
- UI 按节流 flush interval 合并更新。
- outbound message 只能是 read-only control messages。
- 所有 execution / learning / strategy events 都只用于 observation、audit、replay、documentary display、UI source status。

Stage 2 目标是让桌面 UI 能实时观察：

- `AGENT_PROPOSAL`
- `AGENT_CRITIQUE`
- `COUNCIL_CONFLICT_UPDATE`
- `COUNCIL_VOTE`
- `RISK_VETO`
- `ARBITER_DECISION`
- `COUNTERFACTUAL_EVENT`
- `LEARNING_UPDATE`
- `MEMORY_WRITE`
- `AGENT_MEMORY_WRITE`
- `EXECUTION_CANDIDATE`
- `EXECUTION_INTENT`

这些事件只能用于：

- observation
- audit
- replay
- documentary display
- UI source status

不得用于：

- trade execution
- strategy mutation
- learning promotion
- order placement
- approval workflow

## Non-Goals

Stage 2 不包含：

1. 不实现交易执行。
2. 不实现 OKX 下单。
3. 不实现策略修改。
4. 不实现 learning promotion。
5. 不允许 UI 发事件到 backend。
6. 不允许 UI 调用 `/events` POST。
7. 不允许 UI 调用 `/execute`、`/orders`、`/trade`。
8. 不替换 Stage 1 Replay Adapter。
9. 不取消 `LOCAL_EVENT_FILE` fallback。
10. 不取消 Python snapshot 作为基础数据源。
11. 不引入 V5。
12. 不改 UI 视觉设计。

## 数据流设计

目标数据流：

```text
V4 Gateway /ws
-> PySide ReadOnlyV4WebSocketClient
-> V4 Event Normalizer
-> Event Cache
-> V4EventViewMapper
-> MissionControlViewModel overlay
-> PySide Mission Control panels
```

启动建议流程：

1. 先通过 `/replay` 做 initial snapshot sync。
2. 再连接 `/ws` 接收 live events。
3. live events 与 replay cache 按 event id 去重。
4. UI source label 从 `V4_REPLAY_EVENT` 升级为 `V4_LIVE_WS_EVENT`。
5. WebSocket 断开时保留缓存并标记 `DEGRADED_CACHED`。
6. 如果 replay 和 WebSocket 都不可用，回退到 `LOCAL_EVENT_FILE`。
7. 如果 local file 也不可用，回退到 Python snapshot / fallback。

Source priority：

1. `V4_LIVE_WS_EVENT`
2. `V4_REPLAY_EVENT`
3. `DEGRADED_CACHED`
4. `LOCAL_EVENT_FILE`
5. `REAL_PYTHON_SNAPSHOT`
6. `FALLBACK`
7. `MISSING`

## WebSocket 连接模型

推荐组件名：

- `ReadOnlyV4WebSocketClient`
- `V4LiveEventCache`
- `V4LiveConnectionStatus`

推荐连接步骤：

1. 根据 `MISSION_CONTROL_ENABLE_V4_LIVE_WS` 判断是否启用。默认关闭。
2. 使用 `MISSION_CONTROL_V4_REPLAY_URL` 或 `V4_GATEWAY_URL` 做 `/replay` initial sync。
3. 使用 `MISSION_CONTROL_V4_WS_URL` 或从 `V4_GATEWAY_URL` 派生 `/ws`。
4. 建立 `QWebSocket` 连接。
5. 连接成功后发送 read-only `SUBSCRIBE`。
6. 收到 `hello` / `replay` / `event` / `pong` / `error` envelope 后，只做 normalization 和 cache update。
7. 通过 `QTimer` coalesce flush 到 view model overlay。

如果 `QWebSocket` 不可用：

- 使用 `QThread` worker。
- worker 只向主线程 emit normalized events / status。
- worker 不得直接操作 QWidget。
- worker shutdown 必须有显式 close / stop / wait。

## Outbound Message Allowlist

PySide WebSocket 只允许发送最小只读控制消息。

允许：

- `SUBSCRIBE`
- `PING`
- `PONG`
- `CLOSE`

禁止：

- `EVENT_PUBLISH`
- `ORDER`
- `TRADE`
- `EXECUTE`
- `APPROVE`
- `PROMOTE`
- `MUTATE`
- `LEARNING_UPDATE`
- `STRATEGY_UPDATE`
- `POST /events` 等效消息

Gateway 当前 subscription protocol 可发送：

```json
{
  "type": "SUBSCRIBE",
  "channels": ["agents", "council", "risk", "decision", "counterfactual", "learning", "memory"]
}
```

该消息是 read-only subscription，不是 command，不代表 UI 可发布 event 或修改 backend 状态。

实现阶段必须加入 outbound guard：

- outbound JSON 必须先通过 allowlist validator。
- 不在 allowlist 内的 message 必须本地拒绝并记录 diagnostics。
- 禁止把 arbitrary payload 透传到 WebSocket。

## 订阅频道

Stage 2 默认订阅频道：

- `agents`
- `council`
- `risk`
- `decision`
- `counterfactual`
- `learning`
- `memory`

默认不订阅 high-frequency `market`。

原因：

- PySide UI 主要展示 documentary / council / audit events。
- 高频 `MARKET_TICK` 可能造成 UI 线程压力。
- 行情基础数据仍可来自 Python snapshot 或低频 replay。

如果未来必须订阅 `market`：

- 必须启用 throttle / coalesce。
- 建议只保留最后一条 market tick。
- UI flush interval 不低于 500ms。
- 不得每个 `MARKET_TICK` 触发完整 view model rebuild。

## UI 更新节流策略

设计要求：

1. live event 可以高频进入 cache。
2. UI 更新必须 coalesce。
3. 建议 UI flush interval：250ms - 1000ms。
4. 默认建议 `MISSION_CONTROL_V4_LIVE_FLUSH_MS=500`。
5. 同一批次事件合并后更新 `MissionControlViewModel`。
6. `RISK_VETO` / `ARBITER_DECISION` / `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` 可设为 priority events，在下一次 flush 优先进入 overlay。
7. 不允许每个 event 都直接触发完整 UI 重绘。
8. 不允许在 paint/render path 做网络 IO。
9. 不允许 WebSocket callback 直接访问 QWidget。

## 断线与降级策略

### Heartbeat

建议：

- ping interval：15s。
- pong timeout：45s。
- stale threshold：60s 无 live event 或 pong。
- Gateway 当前会周期发送 `pong` envelope；PySide 仍应主动支持 `PING`。

### Reconnect

建议：

- exponential backoff。
- 初始 backoff：1s。
- max backoff：30s。
- jitter：0-500ms。
- max retry behavior：持续重连，但 UI 标记 `RECONNECTING` / `DEGRADED_CACHED`。
- 可在未来加入手动 reconnect，但不得添加任何执行控制按钮。

### Degraded Mode

断线后：

- source label = `DEGRADED_CACHED`。
- 保留最近 cached events。
- 不伪装成 live。
- 尝试用 `/replay` 补齐。
- `/replay` 失败则 local file fallback。
- UI 不崩溃。
- `DISCONNECTED` / `RECONNECTING` 可用于顶部状态或 source status。

### Shutdown

app exit 时：

- 关闭 WebSocket。
- 停止 heartbeat timer。
- 停止 flush timer。
- 如果使用 QThread worker，必须请求停止并 wait。
- 不遗留后台线程。
- 不误杀任何外部进程。
- 不停止 gateway / backend / strategy / supervisor。

## 事件顺序、去重、缓存

必须满足：

1. 以 event id 去重。
2. event id 缺失时生成 local stable id，格式建议：
   `local:{timestamp}:{type}:{source}:{payload_hash}`。
3. timestamp 异常时使用 `received_at`。
4. cache size 有上限。
5. 建议 live cache N = 1000。
6. 超限时丢弃 oldest。
7. `RISK_VETO` / `ARBITER_DECISION` / `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` / `SYSTEM_ERROR` 可保留更长或进入 critical audit sub-cache。
8. replay + live 合并时不得重复显示。
9. `UNKNOWN_EVENT` 不崩溃，只进入 diagnostics，并可在异常监控或 source status 中计数。
10. out-of-order event 不得导致 UI 倒退；display order 可按 `received_at`，audit detail 保留原始 `timestamp`。

## 安全边界

固定边界：

- PySide calls OKX: NO
- PySide calls Trade Engine: NO
- PySide sends POST `/events`: NO
- PySide sends mutation requests: NO
- PySide can approve execution: NO
- `EXECUTION_CANDIDATE` audit-only: YES
- `EXECUTION_INTENT` audit-only: YES
- Learning updates display-only: YES
- Strategy version events display-only: YES
- RiskSentinel cannot be bypassed by UI: YES

Stage 2 是 live observation，不是 live control。

PySide 不得：

- 调用 OKX。
- 调用 Python Trade Engine。
- 调用 `/events` POST。
- 调用 `/execute`、`/orders`、`/trade`。
- 发送 execution command。
- approve `EXECUTION_CANDIDATE`。
- 修改 learning parameters。
- 修改 strategy versions。
- 绕过 RiskSentinel。
- 将 `EXECUTION_CANDIDATE` 或 `EXECUTION_INTENT` 解释为用户可执行动作。

## UI Source Labels

Stage 2 新增或确认以下 source labels：

- `V4_LIVE_WS_EVENT`
- `V4_REPLAY_EVENT`
- `DEGRADED_CACHED`
- `LOCAL_EVENT_FILE`
- `REAL_PYTHON_SNAPSHOT`
- `FALLBACK`
- `MISSING`
- `DISCONNECTED`
- `CONNECTING`
- `RECONNECTING`

每个 panel 必须显示数据来源，不允许隐藏。

覆盖 panels：

- `MultiAgentCouncilSummary`
- `CounterfactualPanel`
- `EpisodeTimeline`
- `DecisionTimeline`
- `AISelfNarrativePanel`
- `LearningAuditPanel`
- `RiskMonitorPanel`
- `TopStatusBar` source status if appropriate

## 测试计划

Stage 2 实现阶段必须补充测试。本 ADR 阶段只定义计划。

### Unit tests

- WebSocket client accepts valid event.
- Unknown event maps to `UNKNOWN_EVENT`.
- Malformed event does not crash.
- Duplicate event id dedupes.
- Out-of-order timestamp handled.
- Cache max size enforced.
- Execution candidate remains audit-only.
- SUBSCRIBE message allowlist works.
- Forbidden outbound messages are rejected.
- Gateway disconnect sets `DEGRADED_CACHED`.
- Replay fallback works after disconnect.

### Integration tests

- Start gateway with safe runner.
- Connect PySide live observer.
- Receive `AGENT_PROPOSAL` live.
- Receive `COUNCIL_VOTE` live.
- Receive `RISK_VETO` live.
- Receive `ARBITER_DECISION` live.
- Receive `COUNTERFACTUAL_EVENT` live.
- UI source label becomes `V4_LIVE_WS_EVENT`.
- Stop gateway.
- UI degrades to `DEGRADED_CACHED` or `V4_REPLAY_EVENT`.
- Restart gateway.
- UI reconnects without duplicate critical events.

### Safety tests

- PySide never POSTs `/events`.
- PySide never calls `/execute`.
- PySide never calls `/orders`.
- PySide never calls `/trade`.
- PySide never calls OKX.
- PySide never calls Python Trade Engine.
- PySide cannot approve execution.

### Smoke tests

- PySide offscreen mount with gateway live.
- PySide offscreen mount with gateway down.
- Safe smoke runner only cleans own PID tree.
- No non-project process termination.

## 实施分阶段

Stage 2 implementation 不得一次性大改。

### Stage 2A: Live WebSocket Client Skeleton

- 只连接 `/ws`。
- 只订阅 read-only channels。
- 只记录状态。
- 不接 UI。
- 默认由 `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0/1` 控制，默认关闭。

### Stage 2B: Live Event Cache Integration

- live events 进入 EventCache。
- replay + live dedupe。
- source labels 可区分。
- 不改 view model 合并逻辑以外的 UI 行为。

### Stage 2C: MissionControlViewModel Overlay

- live overlay 进入 view model。
- panels 显示 `V4_LIVE_WS_EVENT`。
- 保持 Python snapshot 为基础数据源。

### Stage 2D: Disconnect / Reconnect / Fallback

- heartbeat。
- reconnect。
- replay fallback。
- local file fallback。
- degraded cached status。
- shutdown cleanup。

### Stage 2E: E2E Acceptance

- safe runner。
- gateway live。
- PySide offscreen smoke。
- unit / integration / safety tests。
- acceptance report。

## 回滚策略

如果 Stage 2 live WebSocket 出现问题：

1. 环境变量关闭 live WebSocket。
2. PySide 回到 Stage 1.5 `/replay` 模式。
3. 再失败则回到 `LOCAL_EVENT_FILE`。
4. 再失败则回到 Python snapshot。
5. 不影响 trading runtime。
6. 不影响 OKX。
7. 不影响 backend event generation。
8. 不影响 Stage 1 adapter。

建议环境变量：

- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0/1`
- `MISSION_CONTROL_V4_WS_URL`
- `MISSION_CONTROL_V4_REPLAY_URL`
- `MISSION_CONTROL_V4_LIVE_CHANNELS`
- `MISSION_CONTROL_V4_LIVE_MAX_EVENTS`
- `MISSION_CONTROL_V4_LIVE_FLUSH_MS`

默认值必须安全：

- live WebSocket 默认关闭。
- 即使开启，也只能 read-only。
- fallback 默认回到 Stage 1.5 `/replay`。

## 影响（Consequences）

优点：

- PySide Mission Control 可在未来实现实时 documentary / council / audit observation。
- 与 React/Zustand 的 V4 live event stream 方向一致。
- 保留 Stage 1.5 replay 和 local fallback。
- 不改变交易执行边界。

风险：

- QtWebSockets 在某些打包环境可能缺失。
- UI 线程可能被高频事件压垮。
- replay + live 可能重复展示。
- reconnect storm 可能造成 gateway 压力。
- stale cached data 可能被误认为 live。
- 高频 market events 可能淹没 documentary events。
- outbound mutation message 如果缺少 guard，可能形成安全边界漏洞。
- source label 混乱会让用户误解 execution audit event。

未来限制：

- Stage 2 live observer 不得替代 replay adapter。
- Stage 2 live observer 不得成为 backend command channel。
- Stage 2 live observer 不得写回 Python runtime state。
- Stage 2 live observer 不得进入 OKX / Trade Engine / strategy mutation / learning promotion 路径。
- Stage 2 implementation 之前必须先获得人工确认。

## 未来是否允许修改？

允许，但必须新增 ADR 或将本 ADR 状态更新为 Superseded 并指向新 ADR。

允许条件：

- 不违反 Constitution。
- 不改变 Mission Control 只读观察定位。
- 不绕过 RiskSentinel、Safe Promotion Gate、execution validation、human approval。
- 不把 live observation 变成 live control。
- 不将 `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` 解释为执行许可。
