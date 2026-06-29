# UI Target: Mission Control / AI 交易员观察台

## 1. 目标定位

`Mission Control / AI 交易员观察台` 是 AI Trader Documentary OS V4 的只读观察界面。目标不是交易控制台，而是一个高密度、清晰、浅色科技风的观察仪表盘，用来展示 SIM2、V4 Gateway、replay/live overlay、Python snapshot 和本地 fallback 共同形成的 AI 交易员纪录片视角。

界面必须保持：

- 浅色科技风、蓝白色调、玻璃拟态卡片、细蓝色边框。
- 状态芯片、时间线、风险监控、学习审计、交易日志、市场图表组合。
- 高信息密度，但每个字可读、每个状态可辨认。
- 只读观察，不提供执行、审批、策略变更或 learning promotion 控制。
- fallback / replay / degraded / stale / missing 不伪装成 live。

## 2. 1920x1080 目标布局比例

目标窗口按 `1920x1080` 设计。若桌面窗口小于目标尺寸，主区域允许滚动，不能压缩到文字不可读。

```text
Window
├── TopGlobalStatusBar: 64-72px
├── MainGrid: 约 760-800px
│   ├── LeftColumn: 20-22%, 360-410px
│   ├── CenterStage: 51-54%, 900-980px
│   └── RightColumn: 24-27%, 430-500px
└── BottomEpisodeDecisionLog: 150-180px
```

推荐尺寸：

| 区域 | 目标宽高 | 说明 |
| --- | --- | --- |
| 顶部全局状态栏 | `100% x 64-72px` | 图标化状态芯片，不遮挡文字 |
| 左侧列 | `360-410px` | AI 档案、生命体征、持仓、观察标的、左侧剧集回放 |
| 中央舞台 | `900-980px` | AI 自述、决策时间线、市场感知 / 认知地图、底部日志 |
| 右侧列 | `430-500px` | 风险、学习、人格质量、异常、Learning Audit |
| 底部时间线 | `100% x 150-180px` | 横向滚动卡片，不压扁 |

## 3. 视觉 Token

| Token | 建议值 | 用途 |
| --- | --- | --- |
| `color.background.app` | `#f3f8ff` / `#f6fbff` | 应用背景 |
| `color.background.card` | `rgba(255,255,255,0.86)` | 玻璃卡片 |
| `color.background.cardSoft` | `#fbfdff` | 子卡片、metric |
| `color.text.primary` | `#123056` | 深蓝正文 |
| `color.text.secondary` | `#627d9f` | 次级说明 |
| `color.brand.primary` | `#0b7cf5` | 主蓝色强调 |
| `color.brand.cyan` | `#00a8d8` | 实时流、连接 |
| `color.status.health` | `#078a5a` | 健康、通过 |
| `color.status.warn` | `#c06a00` | 风险、降级、等待 |
| `color.status.error` | `#c44545` | 错误、异常 |
| `color.border.subtle` | `#cfe2ff` | 外层卡片边框 |
| `color.border.inner` | `#d8e8ff` | 子卡片边框 |
| `radius.panel` | `8-12px` | 主卡片圆角 |
| `radius.chip` | `999px` | 状态芯片 |
| `shadow.panel` | `0 10px 35px rgba(56,116,198,0.08)` | 轻量玻璃阴影 |
| `spacing.page` | `12-16px` | 页面外边距 |
| `spacing.grid` | `12-14px` | 主栅格间距 |
| `spacing.card` | `12-16px` | 卡片内边距 |
| `font.title` | `18-20px / 700-800` | 应用标题 |
| `font.panelTitle` | `14-15px / 700` | 面板标题 |
| `font.body` | `12-13px` | 正文 |
| `font.secondary` | `11-12px` | 次级文本 |
| `font.metric` | `16-22px / 700` | 指标值 |

文字规则：

- 主要正文不得小于 `11px`。
- 主要说明必须允许换行，长文本提供 tooltip 或详情区。
- 禁止把 raw JSON 放在主界面。
- 缺失字段统一显示“暂无实时数据 / 当前使用回放 / 当前使用本地文件 / 当前使用 Python快照 / 数据缺失 / 等待事件流”。
- 禁止主界面出现无解释的 `-- / --` 或空白输入框。

## 4. 区域拆分与职责

### 4.1 顶部全局状态栏

职责：

- 展示系统全局运行状态和数据源状态。
- 用图标化状态芯片表达阶段、运行时长、市场情绪、当前人格、风险等级、在线状态、只读观察边界和当前时间。
- 不承载复杂详情，不出现挤压小框。

需要字段：

- `stage`
- `uptime`
- `market_mood`
- `personality`
- `risk_level`
- `risk_tone`
- `online_status`
- `online_tone`
- `source_label`
- `source_text`
- `source_note`
- `current_time`
- `current_date`
- `degraded_reason`

数据边界：

- SIM2 / V4 / Python snapshot 可以提供状态值。
- mock 只能用于缺失时的占位说明。
- 顶部状态不得触发任何网络 mutation。

组件命名建议：

- PySide：`TopGlobalStatusBarV3`
- React：`TopGlobalStatusBar`

### 4.2 左侧 AI 交易员档案

职责：

- 展示当前观察对象的身份、角色、职责、成长阶段和只读状态。
- 支持智能体切换，但切换只改变 UI 观察视角。
- 明确显示 source label 和只读 / shadow / audit-only。

需要字段：

- `selected_agent_id`
- `selected_agent_name`
- `selected_agent_role`
- `selected_agent_type`
- `selected_agent.current_state`
- `selected_agent.growth_stage`
- `selected_agent.primary_duty`
- `available_agents`
- `selected_agent.source_label`
- `selected_agent.recent_events`
- `selected_agent.memory`

数据边界：

- 智能体目录来自 `agent_directory.py` 或前端常量，但不得由 UI 写回策略。
- 最近事件、记忆和观点来自 V4 overlay / SIM2 events。
- 缺失时显示回退说明，不伪造实时事件。

组件命名建议：

- PySide：`AITraderProfilePanelV3`
- React：`AITraderProfilePanel`

### 4.3 左侧生命体征

职责：

- 用 2x2 或 2x3 metric cards 展示当前智能体或系统的核心生命体征。
- 指标值必须大而清楚，说明短句化。

需要字段：

- `vitals[].label`
- `vitals[].value`
- `vitals[].delta`
- `vitals[].tone`
- `vitals[].progress`
- `selected_agent_id`
- `source_label`

数据边界：

- SIM2 真实状态优先来自 `MIND_STATE_UPDATE`、`AGENT_PROPOSAL`、`AGENT_LEARNING_UPDATE`、ViewModel agent vitals。
- mock 只能作为“暂无该智能体实时事件”的 fallback 模板。

组件命名建议：

- PySide：`VitalsGridV3`
- React：`VitalsGrid`

### 4.4 左侧当前持仓

职责：

- 显示当前持仓或观察状态，避免表单式空字段。
- 清楚标注数据源，不能把 Python snapshot 或本地推断伪装成 live。

需要字段：

- `positions[].symbol`
- `positions[].active`
- `positions[].state_label`
- `positions[].current_price`
- `positions[].day_change`
- `positions[].direction`
- `positions[].average_price`
- `positions[].position_value`
- `positions[].pnl`
- `positions[].risk_score`
- `positions[].plain_advice`
- `positions[].data_source`
- `positions[].freshness`

数据边界：

- 真实持仓基础字段来自现有 Python snapshot / 本地日志推断 / 可选只读 OKX 缓存，不由 V4 overlay 覆盖事实字段。
- SIM2 可以提供 shadow / observation 状态，但不得显示成真实下单。
- 缺失时显示“暂无持仓，AI 处于观察状态”。

组件命名建议：

- PySide：`PositionOverviewV3`
- React：`PositionOverviewPanel`

### 4.5 左侧观察标的

职责：

- 显示观察中的交易对、价格、涨跌、简化 sparkline 和数据源。
- fallback 图形必须标注非实时。

需要字段：

- `watchlist[].symbol`
- `watchlist[].price`
- `watchlist[].day_change`
- `watchlist[].tone`
- `watchlist[].sparkline`
- `market.source_label`
- `market.chart_is_fallback`
- `market.chart_note`

数据边界：

- SIM2 / V4 `MARKET_TICK` 可提供行情观察。
- Python snapshot 可提供 BTC / ETH 只读价格。
- 无数据时使用 fallback sparkline，并标注“非实时 / 回退图形”。

组件命名建议：

- PySide：`WatchlistPanelV3`
- React：`WatchlistPanel`

### 4.6 左侧剧集回放

职责：

- 提供当前播放 / 当前片段的轻量摘要。
- 与底部完整时间线互补，不重复塞满。

需要字段：

- `episodes[0].title`
- `episodes[0].body`
- `episodes[0].time`
- `episodes[0].source_label`
- `episodes[0].audit_marker`
- `selected_agent_id`

数据边界：

- 来自 ViewModel episodes 或 V4 event-derived scene。
- mock 只能显示“等待事件流”。

组件命名建议：

- PySide：`CurrentPlaybackPanelV3`
- React：`CurrentPlaybackPanel`

### 4.7 中央 AI 自述

职责：

- 成为中央主视觉，用纪录片旁白方式解释当前理解、当前犹豫、当前行动和下一步确认条件。
- 文字必须完整可读，不显示碎片化英文 reason。

需要字段：

- `narrative.quote`
- `narrative.recap`
- `narrative.current_goal`
- `narrative.next_action`
- `narrative.confidence`
- `narrative.action`
- `narrative.source_label`
- `narrative.stale_note`
- `selected_agent_id`

数据边界：

- V4 `DECISION_EVENT`、`MIND_STATE_UPDATE`、`PERCEPTION_UPDATE`、`ARBITER_DECISION` 优先。
- agent switching 可使用模板化 fallback，但必须标注 fallback。

组件命名建议：

- PySide：`AISelfNarrativePanelV3`
- React：`AISelfNarrativePanel`

### 4.8 中央决策时间线

职责：

- 展示最近 5-6 个核心认知节点：观察、怀疑、学习、风险否决、仲裁、反事实、记忆写入。
- 每个节点最多两行，长文本进 tooltip。

需要字段：

- `timeline[].time`
- `timeline[].title`
- `timeline[].detail`
- `timeline[].active`
- `timeline[].tone`
- `timeline[].source_label`
- `timeline[].audit_marker`

数据边界：

- 来自 V4 events 和 ViewModel timeline。
- `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` 只能显示“审计 / shadow”，不能显示已执行。

组件命名建议：

- PySide：`DecisionTimelineV3`
- React：`DecisionTimeline`

### 4.9 中央市场感知 / 认知地图

职责：

- 组合市场图表、认知摘要和关键指标。
- 不允许出现大面积无信息空白。

需要字段：

- `market.primary_symbol`
- `market.price`
- `market.change`
- `market.chart_points`
- `market.chart_is_fallback`
- `market.summary`
- `market.metrics`
- `market.source_label`
- `market.chart_note`
- React 原型中的 `perception.regimeType`
- React 原型中的 `perception.trendDirection`
- React 原型中的 `perception.signalQuality`
- React 原型中的 `perception.confidence`

数据边界：

- SIM2 / V4 `MARKET_TICK`、`PERCEPTION_UPDATE` 优先。
- Python snapshot 可作为只读行情 fallback。
- 无真实行情时必须显示“当前为回退图形 / 非实时行情”。

组件命名建议：

- PySide：`MarketPerceptionMapV3`
- React：`MarketPerceptionMap`

### 4.10 中央底部剧集回放 / 决策日志

职责：

- 展示横向 scene cards，记录 AI 观察和决策过程。
- 每张卡片展示场景类型、source badge、时间、标题、一句话描述、shadow / audit marker。

需要字段：

- `episodes[].time`
- `episodes[].title`
- `episodes[].body`
- `episodes[].badge`
- `episodes[].active`
- `episodes[].tone`
- `episodes[].source_label`
- `episodes[].audit_marker`

数据边界：

- V4 event-derived scenes 优先。
- React 可从 `decisions`、`riskVetoes`、`arbiterDecisions`、`counterfactuals`、`agentProposals` 等 selector 聚合。
- fallback 不显示成 live。

组件命名建议：

- PySide：`EpisodeTimelineV3`
- React：`BottomEpisodeDecisionLog`

### 4.11 右侧风险监控

职责：

- 高可见展示风险等级、RiskSentinel veto、风险暴露、最大回撤、VaR、内部冲突和 execution audit status。

需要字段：

- `risk.metrics`
- `risk.exposure_score`
- `risk.exposure_text`
- `risk.health_text`
- `risk.tone`
- `risk.source_label`
- `risk.sentinel_note`
- React 原型中的 `riskVetoes`
- React 原型中的 `executionCandidates`
- React 原型中的 `executionIntents`

数据边界：

- `RISK_VETO` 优先。
- execution-related events 只能 audit-only。
- 不显示任何执行按钮。

组件命名建议：

- PySide：`RiskMonitorPanelV3`
- React：`RiskMonitorPanel`

### 4.12 右侧学习审计 / 今日成长

职责：

- 展示 learning updates、memory writes、corrected pattern、strategy version event 和 promotion gate status。
- 强调 display-only。

需要字段：

- `learning.patterns`
- `learning.wins`
- `learning.behavior`
- `learning.suggestions`
- `learning.versions`
- `learning.source_label`
- `learning.display_note`
- React 原型中的 `learningUpdates`
- React 原型中的 `strategyVersions`
- React 原型中的 `promotionGates`
- React 原型中的 `agentLearningUpdates`

数据边界：

- `LEARNING_UPDATE`、`AGENT_LEARNING_UPDATE`、`STRATEGY_VERSION_EVENT`、`PROMOTION_GATE_EVENT` 只显示。
- 不提供 approve / promote / mutate 控件。

组件命名建议：

- PySide：`LearningAuditPanelV3`
- React：`LearningGrowthAuditPanel`

### 4.13 右侧人格特征 / 行为质量

职责：

- 展示 patience、discipline、adaptability、risk awareness、当前观察智能体行为张力。

需要字段：

- `behavior.gauges`
- `behavior.traits`
- `behavior.style`
- `behavior.decision_bias`
- `behavior.trading_frequency`
- `selected_agent_id`

数据边界：

- 可由 ViewModel 从 agent profile、mind bias、learning update 聚合。
- 无 agent 事件时显示 fallback 模板。

组件命名建议：

- PySide：`BehaviorQualityPanelV3`
- React：`BehaviorQualityPanel`

### 4.14 右侧异常监控

职责：

- 低优先级展示 WebSocket 异常、stale count、reconnect count、malformed events、degraded count。
- 异常为 0 时弱化，异常非 0 时高亮。

需要字段：

- `exceptions.metrics`
- `exceptions.recovery`
- live diagnostics 中的 `state`
- live diagnostics 中的 `reconnect_attempts`
- live diagnostics 中的 `malformed_count`
- live diagnostics 中的 `stale_count`
- live diagnostics 中的 `last_error`

数据边界：

- 来自 `ReadOnlyV4LiveObservationSession` diagnostics 或本地 fallback。
- 只展示，不触发重连按钮或进程控制。

组件命名建议：

- PySide：`ExceptionMonitorPanelV3`
- React：`ExceptionMonitorPanel`

### 4.15 右侧 Learning Audit

职责：

- 比“今日成长”更偏审计证据：显示 reward、regret、version、promotion gate、display-only note。

需要字段：

- `learningUpdates[].reward`
- `learningUpdates[].failedDecision`
- `strategyVersions[].version`
- `strategyVersions[].status`
- `promotionGates[].approved`
- `promotionGates[].reason`
- `agentMemories`

数据边界：

- SIM2 和 V4 event 可以进入该区域。
- mock 只能作为空状态，不得宣称 learning 已生效到实盘。

组件命名建议：

- PySide：可作为 `LearningAuditPanelV3` 的子区块。
- React：`LearningAuditPanel`

## 5. Source Label 中文映射

| 内部 label | UI 显示 |
| --- | --- |
| `V4_LIVE_WS_EVENT` | 实时流 |
| `V4_REPLAY_EVENT` | 回放 |
| `DEGRADED_CACHED` | 缓存降级 |
| `LOCAL_EVENT_FILE` | 本地事件文件 |
| `REAL_PYTHON_SNAPSHOT` | Python快照 |
| `FALLBACK` | 回退数据 |
| `MISSING` | 缺失 |
| `DISCONNECTED` | 未连接 |
| `CONNECTING` | 连接中 |
| `RECONNECTING` | 重连中 |
| `STALE` | 过期 |
| `ERROR` | 错误 |

规则：

- 每个主 panel 至少显示一个 source badge。
- replay / degraded / stale / fallback / missing 不得显示为实时流。
- source label 是信息层级，不应堆叠成不可读文本。

## 6. 不允许破坏的现有功能

- `MissionControlWindow` 默认加载桌面 Mission Control。
- `MISSION_CONTROL_USE_LEGACY_UI=1` legacy fallback。
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` 默认关闭 live WebSocket。
- Stage 1.5 replay fallback。
- Stage 2A / 2B / 2C / 2D 只读 live/replay overlay 链路。
- SIM2 runner 和报告产物。
- React/Vite 原型的 Zustand store 和 stream gateway 基础连接。
- `EXECUTION_CANDIDATE` / `EXECUTION_INTENT` audit-only 语义。
- 禁止新增 OKX mutation、Trade Engine 调用、`POST /events`、`/execute`、`/orders`、`/trade`。
- 禁止新增执行、审批、策略 mutation、learning promotion 控件。

## 7. 后续分区改造顺序

1. 建立 UI 数据适配层和 selector，不先改视觉。
2. 固定 PySide QSS / React CSS token。
3. 稳定顶部全局状态栏，解决刷新弹窗和状态 chip 过密。
4. 优先修左侧生命体征、当前持仓、观察标的的文字遮挡。
5. 优化中央 AI 自述和市场感知图表，减少空白。
6. 优化右侧风险、学习、委员会、异常堆叠信息层级。
7. 优化底部剧集回放 / 决策日志横向卡片。
8. 增加截图回归和 offscreen mount 可读性测试。
9. 最后再做 1:1 视觉细节微调，不在数据契约稳定前重写全部 UI。
