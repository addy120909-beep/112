# SIM2 UI Data Contract / SIM2 到 Mission Control 的 UI 数据契约

## 1. 目的

本文定义 SIM2、V4 Gateway、PySide Mission Control 和 React/Vite 原型之间的只读 UI 数据边界。目标是让 UI 可以使用 SIM2 真实观察数据、V4 replay/live events、Python snapshot 和本地 fallback，同时避免把 SIM2 数据直接写死在 UI 组件里。

核心原则：

- UI 组件只接收已经归一化的 view model / selector 数据。
- SIM2 真实数据、mock 数据和 fallback 数据必须有明确 source label。
- UI 不发送执行、审批、策略变更或 learning promotion 请求。
- UI 不停止、不重启、不干扰 SIM2。

## 2. 当前已读关键代码入口

### 2.1 PySide 桌面 Mission Control

| 文件 | 角色 |
| --- | --- |
| `scripts/run_mission_control.py` | 桌面 Mission Control 启动入口 |
| `src/trading_system/mission_control/app.py` | PySide app 包装入口 |
| `src/trading_system/mission_control/window.py` | 主窗口、refresh loop、V4 overlay 接入、legacy fallback |
| `src/trading_system/mission_control/control_room_v3.py` | 当前默认 `MissionControlPageV3` 页面 |
| `src/trading_system/mission_control/control_room.py` | legacy 页面 |
| `src/trading_system/mission_control/ui_components.py` | PySide UI helper 和卡片组件 |
| `src/trading_system/mission_control/theme.py` | PySide 主题和 QSS |
| `src/trading_system/mission_control/source_labels.py` | source label、event label、audit label 映射 |
| `src/trading_system/mission_control/agent_directory.py` | 智能体目录和 alias |

### 2.2 PySide 数据与状态

| 文件 | 角色 |
| --- | --- |
| `src/trading_system/mission_control/view_model.py` | `MissionControlViewModel` 和各 panel view 数据 |
| `src/trading_system/mission_control/data_reader.py` | Python snapshot、本地日志、runtime state、可选只读 OKX cache |
| `src/trading_system/mission_control/models.py` | snapshot dataclass |
| `src/trading_system/mission_control/v4_events/event_cache.py` | replay/live merged event cache |
| `src/trading_system/mission_control/v4_events/live_observation_session.py` | 只读 live observation session |
| `src/trading_system/mission_control/v4_events/live_ws_client.py` | 只读 WebSocket client |
| `src/trading_system/mission_control/v4_events/view_mapper.py` | V4 events 到 overlay 的映射 |
| `src/trading_system/mission_control/v4_events/replay_client.py` | `/replay` 只读 client |

### 2.3 React/Vite 原型

| 文件 | 角色 |
| --- | --- |
| `frontend/src/store/missionStore.ts` | Zustand 状态管理，按 event type 累积数据 |
| `frontend/src/stream/connectStream.ts` | WebSocket `/ws` 连接和 SUBSCRIBE |
| `frontend/src/components/MissionControlShell.tsx` | React 主布局 shell |
| `frontend/src/components/top/TopStatusBar.tsx` | 顶部状态栏 |
| `frontend/src/components/left/LeftPanel.tsx` | 左侧原型 |
| `frontend/src/components/center/CenterStage.tsx` | 中央原型 |
| `frontend/src/components/right/RightPanel.tsx` | 右侧原型 |
| `frontend/src/components/timeline/BottomEpisodeTimeline.tsx` | 底部时间线 |
| `frontend/src/components/agents/*` | agent / council 原型组件 |
| `frontend/src/components/learning/*` | learning 原型组件 |
| `frontend/src/styles.css` | React 原型 CSS token 和布局 |

### 2.4 Gateway、Core、构建脚本和 SIM2

| 文件 | 角色 |
| --- | --- |
| `core/src/events.ts` | V4 event types 和 payload 类型 |
| `core/src/validation.ts` | event validation |
| `stream-gateway/src/StreamGateway.ts` | `/ws`、`/replay`、`/events` gateway |
| `package.json` | monorepo workspace、dev/build/typecheck |
| `frontend/package.json` | Vite frontend build/dev |
| `backend/package.json` | backend dev/selftest/replay scripts |
| `stream-gateway/package.json` | gateway dev/build |
| `core/package.json` | core build |
| `scripts/run_sim2_two_hour_live_observation.py` | SIM2 两小时 live observation runner |
| `scripts/run_pyside_v4_live_ui_sim2_observer.py` | SIM2 期间 PySide 只读 observer |
| `scripts/run_sim2_test_matrix.py` | SIM2 测试矩阵 |
| `docs/acceptance/sim2-two-hour-live-observation-report.md` | SIM2 验收报告 |
| `reports/acceptance/sim2-two-hour-live-observation.json` | SIM2 结构化验收产物 |
| `reports/ui/sim2/*.png` | SIM2 UI 截图样本 |

## 3. 数据源分层

```text
SIM2 runtime / logs / reports
├── runtime/strategy_runtime_state.json
├── 策略交易日志/events.jsonl
├── 策略交易日志/shadow_samples.jsonl
├── reports/acceptance/sim2-two-hour-live-observation.json
└── reports/ui/sim2/*.png

V4 Gateway
├── GET /replay
└── WS /ws

PySide data path
├── MissionControlReader.snapshot()
├── V4ReplayAdapter / ReadOnlyV4LiveObservationSession
├── EventCache
├── V4EventViewMapper
├── MissionControlViewModel
└── MissionControlPageV3

React prototype data path
├── connectMissionStream()
├── useMissionStore.ingest(event)
├── future selectors / adapter
└── MissionControlShell components
```

## 4. Mock 数据与 SIM2 真实数据边界

| 类型 | 允许用途 | 禁止用途 | 必须标记 |
| --- | --- | --- | --- |
| SIM2 真实数据 | 展示 runner 状态、事件流、shadow observation、学习审计、risk veto | 直接写死到 UI 组件；伪装成 live order | `V4_LIVE_WS_EVENT`、`V4_REPLAY_EVENT`、`REAL_PYTHON_SNAPSHOT` 或具体来源 |
| V4 live events | 展示实时观察事件 | 触发执行、审批、策略变更 | `V4_LIVE_WS_EVENT` |
| V4 replay events | 初始同步、回放 fallback | 显示为实时流 | `V4_REPLAY_EVENT` |
| EventCache degraded cache | gateway 断开时保留最后可读状态 | 显示为 live | `DEGRADED_CACHED` |
| 本地事件文件 | gateway 不可用时 fallback | 显示为 live/replay | `LOCAL_EVENT_FILE` |
| Python snapshot | 基础状态、持仓、行情、runtime 只读摘要 | 被 V4 overlay 覆盖真实账户事实字段 | `REAL_PYTHON_SNAPSHOT` |
| mock / template | 空状态、缺失数据提示、agent 旁白 fallback | 伪造 SIM2 真实事件、伪造实盘状态 | `FALLBACK` 或 `MISSING` |

## 5. 建议新增的数据适配层位置

### 5.1 PySide

建议新增：

- `src/trading_system/mission_control/sim2_ui_adapter.py`

职责：

- 从 `MissionControlSnapshot`、`V4MissionOverlay`、SIM2 report json 和 local event files 提取 UI 所需字段。
- 输出稳定的中间数据结构，供 `MissionControlViewModel.from_snapshot()` 或 `with_v4_overlay()` 使用。
- 统一 fallback 文案、source label、audit-only marker。
- 不创建 QWidget，不访问网络，不发送命令。

可选拆分：

- `src/trading_system/mission_control/ui_selectors.py`
- `src/trading_system/mission_control/ui_text.py`

### 5.2 React/Vite

建议新增：

- `frontend/src/adapters/sim2MissionAdapter.ts`
- `frontend/src/store/selectors.ts`

职责：

- 把 `useMissionStore` 中的 raw event arrays 映射为 panel view models。
- 给每个 panel 输出 `sourceLabel`、`isFallback`、`isAuditOnly`、`staleReason`。
- 避免组件直接遍历大量 raw events。
- 避免组件里写死 SIM2 样例。

## 6. 标准 UI View 数据形状

建议 PySide 和 React 各自保持语言内类型，但字段语义一致。

```text
PanelView
├── title
├── source_label
├── source_text
├── source_tone
├── status
├── items[]
├── metrics[]
├── updated_at
├── stale_reason
├── audit_only
└── fallback_reason
```

规则：

- 每个 panel 至少有 `source_label`。
- 若 `source_label != V4_LIVE_WS_EVENT`，UI 不得使用“实时流”文案。
- 若 event type 是 `EXECUTION_CANDIDATE` 或 `EXECUTION_INTENT`，必须设置 `audit_only=true`。
- 若字段缺失，适配层负责填充 fallback reason，组件不自行猜测。

## 7. 区域字段契约

### 7.1 顶部全局状态栏

字段：

- `stage`
- `uptime`
- `marketMood`
- `activeAgent`
- `strategyMode`
- `riskLevel`
- `connectionState`
- `sourceLabel`
- `readOnlyMode`
- `currentTime`

SIM2 来源：

- `runtime/strategy_runtime_state.json`
- V4 `MIND_STATE_UPDATE`
- live session diagnostics
- `reports/acceptance/sim2-two-hour-live-observation.json`

mock 边界：

- 仅可在缺失时显示“等待事件流 / 数据缺失”。

### 7.2 左侧 AI 交易员档案

字段：

- `agentId`
- `displayName`
- `role`
- `agentType`
- `currentState`
- `growthStage`
- `primaryDuty`
- `recentEvents`
- `memory`
- `sourceLabel`

SIM2 来源：

- `AGENT_PROPOSAL`
- `AGENT_CRITIQUE`
- `AGENT_MEMORY_WRITE`
- `AGENT_LEARNING_UPDATE`
- `RISK_VETO`
- `ARBITER_DECISION`

mock 边界：

- agent directory 可以提供静态角色说明。
- 当前状态和 recent events 不得伪造为 live。

### 7.3 左侧生命体征

字段：

- `confidence`
- `stability`
- `riskSensitivity`
- `patience`
- `aggressiveness`
- `uncertaintyTolerance`
- `memoryWrites`
- `safeMode`

SIM2 来源：

- `MIND_STATE_UPDATE`
- `AGENT_PROPOSAL.mind_bias`
- `AGENT_LEARNING_UPDATE`

mock 边界：

- 无 agent 事件时使用 agent profile fallback。

### 7.4 左侧当前持仓

字段：

- `symbol`
- `stateLabel`
- `markPrice`
- `positionSide`
- `unrealizedPnl`
- `riskScore`
- `freshness`
- `sourceLabel`

SIM2 来源：

- Python snapshot 的 `positions`
- local event file 的推断持仓
- SIM2 shadow 事件只作为观察补充

mock 边界：

- 无持仓时显示观察状态。
- 不得用 mock 显示真实仓位。

### 7.5 左侧观察标的

字段：

- `symbol`
- `price`
- `change`
- `sparkline`
- `sourceLabel`
- `chartIsFallback`

SIM2 来源：

- `MARKET_TICK`
- Python snapshot market cache

mock 边界：

- fallback sparkline 必须标注非实时。

### 7.6 中央 AI 自述

字段：

- `currentUnderstanding`
- `currentHesitation`
- `currentAction`
- `nextConfirmation`
- `currentGoal`
- `nextAction`
- `confidence`
- `sourceLabel`
- `staleNote`

SIM2 来源：

- `DECISION_EVENT.narrative`
- `DECISION_EVENT.reasoning`
- `MIND_STATE_UPDATE.reason`
- `PERCEPTION_UPDATE.observations`
- `ARBITER_DECISION`

mock 边界：

- agent 旁白模板可用于 fallback，但必须显示“暂无该智能体实时事件”。

### 7.7 中央决策时间线

字段：

- `time`
- `title`
- `detail`
- `eventType`
- `sourceLabel`
- `auditMarker`
- `active`

SIM2 来源：

- `DECISION_EVENT`
- `MIND_STATE_UPDATE`
- `RISK_VETO`
- `ARBITER_DECISION`
- `COUNTERFACTUAL_EVENT`
- `MEMORY_WRITE`
- `AGENT_MEMORY_WRITE`

mock 边界：

- 缺失时显示“等待决策事件”。

### 7.8 中央市场感知 / 认知地图

字段：

- `primarySymbol`
- `price`
- `change`
- `regimeType`
- `trendDirection`
- `signalQuality`
- `confidence`
- `riskSignals`
- `observations`
- `chartPoints`
- `chartNote`
- `sourceLabel`

SIM2 来源：

- `MARKET_TICK`
- `PERCEPTION_UPDATE`

mock 边界：

- 仅允许 fallback chart，不允许伪造实时行情。

### 7.9 中央底部剧集回放 / 决策日志

字段：

- `sceneType`
- `time`
- `title`
- `description`
- `sourceLabel`
- `shadowMarker`
- `auditMarker`
- `linkedEventId`

SIM2 来源：

- 所有 V4 observation events。
- 事件类型映射由适配层完成。

mock 边界：

- 无事件时显示“等待事件流”。

### 7.10 右侧风险监控

字段：

- `riskLevel`
- `riskVetoActive`
- `vetoReason`
- `exposureScore`
- `maxDrawdown`
- `varEstimate`
- `internalConflict`
- `executionAuditStatus`
- `sourceLabel`

SIM2 来源：

- `RISK_VETO`
- `COUNCIL_CONFLICT_UPDATE`
- `EXECUTION_CANDIDATE`
- `EXECUTION_INTENT`
- Python snapshot risk metrics

mock 边界：

- execution audit 只能显示“执行候选审计 / 执行意图审计”。

### 7.11 右侧学习审计 / 今日成长

字段：

- `rewardScore`
- `regretScore`
- `learningEvents`
- `correctedPattern`
- `strategyVersion`
- `promotionGateStatus`
- `displayOnlyNote`
- `sourceLabel`

SIM2 来源：

- `LEARNING_UPDATE`
- `AGENT_LEARNING_UPDATE`
- `STRATEGY_VERSION_EVENT`
- `PROMOTION_GATE_EVENT`

mock 边界：

- 不得显示“已生效到实盘”。

### 7.12 右侧人格特征 / 行为质量

字段：

- `patience`
- `discipline`
- `adaptability`
- `riskAwareness`
- `decisionBias`
- `tradingFrequency`
- `selectedAgentTraits`
- `sourceLabel`

SIM2 来源：

- `AGENT_PROPOSAL.mind_bias`
- `AGENT_LEARNING_UPDATE`
- agent directory fallback

mock 边界：

- fallback traits 必须标注 fallback。

### 7.13 右侧异常监控

字段：

- `connectionState`
- `staleCount`
- `reconnectCount`
- `malformedEvents`
- `unknownEvents`
- `lastError`
- `degradedReason`
- `sourceLabel`

SIM2 来源：

- live WebSocket diagnostics。
- SIM2 observer report。

mock 边界：

- 无 diagnostics 时显示“未连接 / 缺失”，不显示正常。

### 7.14 右侧 Learning Audit

字段：

- `trajectoryId`
- `reward`
- `riskPenalty`
- `stabilityScore`
- `correctnessScore`
- `missedOpportunityPenalty`
- `finalScore`
- `explanation`
- `promotionGate`
- `sourceLabel`

SIM2 来源：

- `LEARNING_UPDATE.reward`
- `PROMOTION_GATE_EVENT`
- `STRATEGY_VERSION_EVENT`

mock 边界：

- 不显示任何 approve 控件。

## 8. Event Type 到 UI Scene 映射

| Event type | UI 场景 |
| --- | --- |
| `AGENT_PROPOSAL` | 策略人格观点 |
| `AGENT_CRITIQUE` | 内部质疑 |
| `COUNCIL_VOTE` | 委员会投票 |
| `COUNCIL_CONFLICT_UPDATE` | 内部冲突 |
| `RISK_VETO` | 风险哨兵否决 |
| `ARBITER_DECISION` | 首席仲裁决策 |
| `COUNTERFACTUAL_EVENT` | 反事实复盘 |
| `DECISION_EVENT` | 决策事件 |
| `MIND_STATE_UPDATE` | 认知状态 |
| `PERCEPTION_UPDATE` | 市场感知 |
| `LEARNING_UPDATE` | 学习更新 |
| `AGENT_LEARNING_UPDATE` | 人格学习更新 |
| `STRATEGY_VERSION_EVENT` | 策略版本审计 |
| `PROMOTION_GATE_EVENT` | 晋级门审计 |
| `MEMORY_WRITE` | 记忆写入 |
| `AGENT_MEMORY_WRITE` | 人格记忆写入 |
| `EXECUTION_CANDIDATE` | 执行候选审计 |
| `EXECUTION_INTENT` | 执行意图审计 |
| `AGENT_ERROR` | 智能体异常 |
| `SYSTEM_ERROR` | 系统异常 |
| `UNKNOWN_EVENT` | 未知事件 |

## 9. 不允许破坏的功能和边界

- 不删除 SIM2 runner。
- 不停止、不重启、不干扰正在运行的 SIM2。
- 不把 SIM2 数据直接写死在 UI 组件里。
- 不新增 OKX 调用。
- 不新增 Python Trade Engine 调用。
- 不发送 `POST /events`。
- 不调用 `/execute`、`/orders`、`/trade`。
- 不新增执行按钮。
- 不新增审批按钮。
- 不新增策略控制按钮。
- 不新增 learning promotion 控制。
- 不把 fallback / replay / degraded / stale 显示为 live。
- 不把 `EXECUTION_CANDIDATE` 显示为真实执行。
- 不把 `EXECUTION_INTENT` 显示为已下单。

## 10. 验证建议

文档之后的第一个实现任务应只做适配层和 selector 测试，不做大规模 UI 重写。

建议测试方向：

- PySide adapter 单元测试：source label、fallback、audit-only、字段缺失。
- React selector 单元测试：raw events 到 panel view model。
- 禁止词扫描：执行、审批、策略 mutation、实盘 promotion。
- offscreen mount：确认组件读取 adapter 输出，不直接读取 SIM2 文件。
