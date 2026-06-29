# Mission Control Component Spec

## 1. 组件总原则

所有组件只接收归一化后的 ViewModel/selector 数据，不直接读取 SIM2 文件、runtime json、WebSocket 原始 envelope 或 raw event payload。组件负责展示、状态呈现和轻量交互，不负责业务推断、source 判定、审计语义转换或交易逻辑。

每个主卡必须支持：

- `sourceLabel`
- `sourceText`
- `sourceTone`
- `updatedAt`
- `isFallback`
- `isAuditOnly`
- `staleReason`
- `errorMessage`

React 后续建议由 `frontend/src/store/selectors.ts` 输出这些字段；PySide 已有 `MissionControlViewModel` 和 `with_v4_overlay()`，后续可通过 `sim2_ui_adapter.py` 补齐。

## 2. 通用状态规则

| 状态 | 展示规则 |
| --- | --- |
| loading | 使用稳定尺寸 skeleton 或“连接中 / 等待事件流”，不改变布局高度 |
| empty | 使用明确空态文案，例如“暂无持仓，AI 处于观察状态” |
| warning | 使用橙色 chip、边框或指标强调，说明风险或降级原因 |
| error | 使用红色 chip 和短错误摘要，保留只读观察 |
| sim2 disconnected | 显示 `DISCONNECTED` / `MISSING`，保留最后可读缓存但不标为 live |
| mock fallback | 显示 `FALLBACK` 或 `MISSING`，文案说明“回退数据 / 非实时” |

组件不应该包含：

- OKX 调用、Trade Engine 调用、`POST /events`、`/execute`、`/orders`、`/trade`。
- 策略 mutation、learning promotion、审批、执行按钮。
- 从 raw event payload 中自行拼业务文案。
- hardcoded SIM2 样例数据。
- 把 replay、fallback、degraded、stale 显示为 live。

## 3. MissionControlShell

职责：页面根容器，组织顶栏、三栏主布局和底部日志。负责连接数据层生命周期，但不解析业务字段。

输入数据字段：

- `viewModel.topStatus`
- `viewModel.left`
- `viewModel.center`
- `viewModel.right`
- `viewModel.episodes`
- `connectionState`

展示优先级：顶栏 > AI 自述 > 风险 > 异常 > 市场 > 学习 > 装饰。

视觉结构：浅蓝背景，`TopStatusBar` 固定在顶部，`mainGrid` 使用左 23%、中 50%、右 27%，卡片 gap 12px。

状态：loading 时显示顶栏连接中和主区域 skeleton；disconnected 时保留 shell，不卸载卡片；fallback 时全局 source badge 变为 fallback/missing。

不应该包含的逻辑：不直接遍历 raw events，不做 SIM2 adapter 映射，不决定 execution audit 文案。

## 4. TopStatusBar

职责：展示全局运行状态、数据源、风险、当前人格、时间和只读边界。

输入数据字段：

- `stage`
- `uptime`
- `marketMood`
- `activeAgent`
- `strategyMode`
- `riskLevel`
- `riskTone`
- `connectionState`
- `sourceLabel`
- `sourceText`
- `readOnlyMode`
- `currentTime`
- `currentDate`
- `degradedReason`

展示优先级：连接状态、source、风险、阶段、时间。

视觉结构：横向状态芯片，标题左侧，source/read-only/time 右侧。source badge 独立展示。

状态：connecting 显示“连接中”；healthy 显示“运行中 / 实时流”；stale/degraded 使用橙色；error 使用红色；fallback 使用灰色。

不应该包含的逻辑：不触发重连按钮，不修改 `MISSION_CONTROL_ENABLE_V4_LIVE_WS`，不启动或停止进程。

## 5. AgentProfileCard

职责：展示当前 AI 交易员身份、角色、观察对象、成长阶段和只读状态。

输入数据字段：

- `agentId`
- `displayName`
- `role`
- `agentType`
- `currentState`
- `growthStage`
- `primaryDuty`
- `availableAgents`
- `recentEvents`
- `memory`
- `sourceLabel`

展示优先级：displayName/agentId、role、currentState、source。

视觉结构：左侧 AI 头像或头像资产，右侧名称和角色，顶部可选 agent selector，底部 source/read-only chips。

状态：empty 时显示静态 agent directory；fallback 时显示“暂无该智能体实时事件”；disconnected 时保留当前选择但禁用任何依赖实时事件的高亮。

不应该包含的逻辑：agent switching 只改 UI selected state，不发送网络命令，不影响 SIM2。

## 6. VitalSignsCard

职责：展示当前智能体或系统生命体征。

输入数据字段：

- `vitals[].label`
- `vitals[].value`
- `vitals[].delta`
- `vitals[].tone`
- `vitals[].progress`
- `sourceLabel`

展示优先级：confidence、stability、risk sensitivity、memory/learning/safe mode。

视觉结构：2x2 metric cards，必要时 2x3。每张卡包含图标、label、value、delta/progress。

状态：loading 保留 4 个 skeleton；empty 显示“暂无该智能体指标”；warning 用橙色值；error 用红色并说明 source。

不应该包含的逻辑：不自行计算交易风险，只展示 selector 输出。

## 7. PositionCard

职责：显示当前持仓或观察状态，避免用户误以为存在真实交易。

输入数据字段：

- `positions[].symbol`
- `active`
- `stateLabel`
- `markPrice`
- `positionSide`
- `averagePrice`
- `positionValue`
- `unrealizedPnl`
- `riskScore`
- `freshness`
- `sourceLabel`
- `plainAdvice`

展示优先级：是否有持仓、symbol、PnL、freshness、source。

视觉结构：单张 position summary，最多显示 1 个主持仓；无持仓时使用观察状态卡。

状态：无持仓显示“暂无持仓，AI 处于观察状态”；stale 显示“持仓快照可能过期”；fallback 不显示 mock PnL。

不应该包含的逻辑：不根据 V4 overlay 覆盖真实账户事实字段，不提供平仓/开仓按钮。

## 8. WatchlistCard

职责：展示观察标的、价格变化和 mini sparkline。

输入数据字段：

- `watchlist[].symbol`
- `price`
- `dayChange`
- `tone`
- `sparkline`
- `chartIsFallback`
- `sourceLabel`

展示优先级：BTC/ETH 或当前主标的，价格和变化。

视觉结构：每个标的一行，左 symbol，中 price/change，右 mini sparkline。

状态：无行情时显示 fallback sparkline 和“非实时”；stale/degraded 时 chip 变橙；error 时保留最近值并提示错误。

不应该包含的逻辑：不自行订阅市场，不伪造实时价格。

## 9. ReplayCard

职责：展示当前片段摘要，与底部完整日志互补。

输入数据字段：

- `currentEpisode.title`
- `body`
- `time`
- `badge`
- `sourceLabel`
- `auditMarker`

展示优先级：active episode、audit marker、source。

视觉结构：小缩略视觉 + 标题 + 两行摘要 + waveform/进度条。

状态：empty 显示“等待事件流”；audit-only 显示灰色审计 chip；fallback 显示“回退片段”。

不应该包含的逻辑：不播放真实音视频，不拉取外部资产，不处理 raw payload。

## 10. AISelfNarrationCard

职责：中央主叙事，解释当前理解、犹豫、动作和下一步确认条件。

输入数据字段：

- `narrative.quote`
- `recap`
- `currentGoal`
- `nextAction`
- `confidence`
- `action`
- `sourceLabel`
- `staleNote`

展示优先级：quote、action、nextAction、source。

视觉结构：大段旁白卡，左侧 quote mark，中间叙事，右侧 next action 小面板。

状态：loading 显示“等待事件流形成旁白”；stale 显示“旁白可能已过期”；fallback 明确“暂无该智能体实时事件”。

不应该包含的逻辑：不把英文 diagnostic reason 原样堆入主文案，不宣称交易已发生。

## 11. DecisionTimelineCard

职责：展示最近 5-6 个关键认知节点。

输入数据字段：

- `timeline[].time`
- `title`
- `detail`
- `eventType`
- `active`
- `tone`
- `sourceLabel`
- `auditMarker`

展示优先级：active 当前节点、risk veto、decision、learning、memory。

视觉结构：横向线性时间线，节点图标、时间、标题、短 detail，当前节点可加蓝色边框。

状态：empty 显示“等待决策事件”；warning 节点橙色；audit-only 节点必须显示“仅审计”。

不应该包含的逻辑：不把 `EXECUTION_CANDIDATE` 写为已执行，不显示原始 JSON。

## 12. MarketCognitionCard

职责：市场图表、认知摘要和关键指标组合容器。

输入数据字段：

- `market.primarySymbol`
- `price`
- `change`
- `chartPoints`
- `chartIsFallback`
- `summary[]`
- `metrics[]`
- `sourceLabel`
- `chartNote`
- `perception.regimeType`
- `trendDirection`
- `signalQuality`
- `confidence`
- `riskSignals[]`

展示优先级：chart source、价格、perception summary、risk signals。

视觉结构：左侧 `ChartPanel` 占约 65%，右侧 `InsightPanel` 占约 35%，底部关键指标 2x2。

状态：无点位时 `ChartPanel` 显示“回退图形 / 非实时行情”；stale 时 chart note 橙色；error 时 insight panel 显示错误摘要。

不应该包含的逻辑：不自己计算指标，不把 fallback chart 当真实行情。

## 13. ChartPanel

职责：展示市场走势或 fallback 图形。

输入数据字段：

- `symbol`
- `price`
- `change`
- `points[]`
- `overlays[]`
- `isFallback`
- `sourceLabel`
- `chartNote`

展示优先级：真实点位 > fallback note > grid。

视觉结构：浅色 chart surface、网格线、主线/蜡烛、少量均线。第一版可以用现有简化 canvas/SVG/Qt painter，不引入重型图表库。

状态：loading 为 grid skeleton；empty/fallback 显示明确说明；error 保留边框和错误 chip。

不应该包含的逻辑：不请求行情 API，不展示不可解释的装饰图。

## 14. InsightPanel

职责：展示 AI 认知摘要和关键指标。

输入数据字段：

- `summary[]`
- `metrics[].label`
- `metrics[].value`
- `metrics[].tone`
- `riskSignals[]`
- `sourceLabel`

展示优先级：认知摘要、risk signals、关键指标。

视觉结构：顶部 bullet 摘要，底部 2x2 metric cards。

状态：empty 显示“暂无市场感知事件”；warning 高亮 riskSignals；fallback 显示来源说明。

不应该包含的逻辑：不直接把 perception payload 整体序列化。

## 15. RiskMonitorCard

职责：高可见展示风险等级、风险暴露、veto 和 execution audit-only。

输入数据字段：

- `riskLevel`
- `riskVetoActive`
- `vetoReason`
- `exposureScore`
- `maxDrawdown`
- `varEstimate`
- `internalConflict`
- `executionAuditStatus`
- `metrics[]`
- `sentinelNote`
- `sourceLabel`

展示优先级：risk veto、audit-only、exposure、account risk metrics。

视觉结构：顶部风险标题和 source，全局健康；2x3 metric grid；风险暴露 progress bar；sentinel note。

状态：risk alert 使用红/橙强调；API/WebSocket 异常时显示风险数据降级；fallback 不显示虚假的 0 风险。

不应该包含的逻辑：不提供“解除否决”“确认交易”“执行”类操作。

## 16. LearningGrowthCard

职责：展示今日学习成长摘要。

输入数据字段：

- `patterns[]`
- `wins[]`
- `behavior[]`
- `suggestions[]`
- `versions[]`
- `rewardScore`
- `regretScore`
- `sourceLabel`
- `displayNote`

展示优先级：reward/regret、corrected pattern、display-only note。

视觉结构：三张或四张小 metric/summary cards，附 display-only chip。

状态：empty 显示“等待学习轨迹”；warning 显示 regret 较高；fallback 显示“学习数据缺失”。

不应该包含的逻辑：不出现 approve/promote/mutate 控件，不宣称学习已进入实盘。

## 17. PersonaQualityCard

职责：展示当前人格质量、行为张力和决策偏好。

输入数据字段：

- `gauges[].label`
- `value`
- `progress`
- `tone`
- `traits[]`
- `style`
- `decisionBias`
- `tradingFrequency`
- `selectedAgentId`
- `sourceLabel`

展示优先级：4 个 gauge、核心 traits、当前风格。

视觉结构：4 个 progress ring + trait chips + 一行风格说明。

状态：无 agent event 时显示 agent directory fallback；warning 显示风险意识或纪律下降；error 不隐藏卡片。

不应该包含的逻辑：不改变 agent 参数，不写回人格权重。

## 18. AnomalyMonitorCard

职责：展示 API、WebSocket、thread、trade、risk、reconnect 等异常统计。

输入数据字段：

- `connectionState`
- `apiExceptions`
- `websocketExceptions`
- `threadExceptions`
- `tradeExceptions`
- `riskExceptions`
- `reconnectRecords`
- `staleCount`
- `malformedEvents`
- `unknownEvents`
- `lastError`
- `recovery`
- `sourceLabel`

展示优先级：WebSocket/API error、stale、reconnect、lastError。

视觉结构：2x3 或 2x2 compact metrics，异常为 0 时弱化。

状态：disconnected/error 使用红色；recovering 使用橙色；healthy 使用绿色但不夸张。

不应该包含的逻辑：不提供手动重连按钮，不 kill/restart 进程。

## 19. LearningAuditCard

职责：展示学习审计证据，比 LearningGrowthCard 更偏 proof 和 audit。

输入数据字段：

- `trajectoryId`
- `reward`
- `riskPenalty`
- `stabilityScore`
- `correctnessScore`
- `missedOpportunityPenalty`
- `finalScore`
- `explanation`
- `strategyVersion`
- `promotionGate`
- `approved`
- `reason`
- `agentMemories[]`
- `sourceLabel`

展示优先级：promotion gate、reward/final score、risk penalty、reason。

视觉结构：分区列表或 compact cards，避免长对象序列化。

状态：empty 显示“暂无学习审计事件”；warning 显示 promotion gate blocked；fallback 不显示虚假分数。

不应该包含的逻辑：不出现 promotion 按钮，不写策略版本。

## 20. DecisionLogStrip

职责：横向展示 scene cards，形成底部纪录片事件线。

输入数据字段：

- `episodes[].sceneType`
- `time`
- `title`
- `description`
- `badge`
- `active`
- `tone`
- `sourceLabel`
- `shadowMarker`
- `auditMarker`
- `linkedEventId`

展示优先级：active card、risk/audit events、latest events。

视觉结构：横向滚动卡片，单卡宽 `220-270px`，含 badge、source、time、title、2 行 description。

状态：empty 显示 1 张等待卡；audit-only 卡片必须有灰色 chip；error 卡片只展示摘要。

不应该包含的逻辑：不内嵌 raw JSON，不做无限列表。

## 21. MetricCard

职责：复用指标单元。

输入数据字段：

- `label`
- `value`
- `delta`
- `caption`
- `tone`
- `progress`
- `sourceLabel`

展示优先级：value、label、delta/caption。

视觉结构：小卡，固定最小高度，value 使用较高权重。

状态：loading skeleton；empty 显示“暂无数据”；warning/error 只改变颜色和 caption。

不应该包含的逻辑：不格式化复杂业务对象，格式化由 selector 完成。

## 22. StatusChip

职责：表达状态、source、audit-only、risk、mode。

输入数据字段：

- `label`
- `tone`
- `kind`
- `tooltip`

展示优先级：source/audit/risk 优先。

视觉结构：小型 chip，支持 icon+text。长文本不换行，tooltip 承载完整说明。

状态：live/replay/degraded/fallback/error/audit 各有固定颜色。

不应该包含的逻辑：不根据内部 label 自行推断业务含义，tone 由调用方传入。

## 23. SectionHeader

职责：卡片标题、右侧动作位和 source badge 容器。

输入数据字段：

- `title`
- `subtitle`
- `sourceLabel`
- `rightLabel`
- `statusTone`

展示优先级：title、source、subtitle。

视觉结构：左侧蓝色竖线或图标 + title，右侧 source/status。

状态：error 时右侧 status 变红；missing 时显示缺失。

不应该包含的逻辑：不放真实操作按钮，第一版只允许“查看全部”类非 mutation 文案，但可先不实现点击。

## 24. MiniSparkline

职责：小型趋势线。

输入数据字段：

- `points[]`
- `tone`
- `isFallback`
- `label`

展示优先级：points；fallback note tooltip。

视觉结构：固定高度 `24-32px`，轻量线条。

状态：无点位不留空，显示淡色 baseline；fallback tooltip 写“非实时”。

不应该包含的逻辑：不拉取数据，不计算指标。

## 25. ProgressRing

职责：人格质量、行为指标的环形进度。

输入数据字段：

- `label`
- `value`
- `progress`
- `tone`
- `caption`

展示优先级：progress、value、label。

视觉结构：直径 `52-72px`，中心显示值，下方 label。

状态：loading 显示淡色环；warning/error 改变环颜色。

不应该包含的逻辑：不把缺失进度默认当 100 或 0，缺失应显示 `MISSING`。

## 26. ProgressBar

职责：风险暴露、confidence、learning progress 等线性进度。

输入数据字段：

- `value`
- `max`
- `tone`
- `label`
- `thresholdLabel`

展示优先级：value 和阈值说明。

视觉结构：细线进度条，高 `6-8px`。

状态：warning/error 改变颜色；missing 显示灰色空条。

不应该包含的逻辑：不自行设定风控阈值。

## 27. TimelineNode

职责：时间线中的单个节点。

输入数据字段：

- `time`
- `title`
- `detail`
- `icon`
- `active`
- `tone`
- `sourceLabel`
- `auditMarker`

展示优先级：active、title、audit marker。

视觉结构：圆点/图标 + 时间 + 标题 + 一行 detail。

状态：active 蓝色；risk warning 橙/红；audit-only 灰色 chip。

不应该包含的逻辑：不决定事件类型中文映射。

## 28. LogEventCard

职责：底部日志里的单个事件卡。

输入数据字段：

- `sceneType`
- `time`
- `title`
- `description`
- `sourceLabel`
- `auditMarker`
- `tone`
- `thumbnailKind`

展示优先级：title、source、audit marker、description。

视觉结构：顶部 badges，左侧缩略图或图标，右侧文本。

状态：fallback 卡片显示“等待事件流”；execution audit 卡片显示“仅审计”。

不应该包含的逻辑：不展示 raw event id 为主内容，不可点击触发 mutation。

## 29. 逐组件状态补充

以下状态补充是强制合同。前文已经定义每个组件的职责、输入字段、展示优先级、视觉结构和禁止逻辑；本表补齐每个组件的 loading、empty、warning、error、sim2 disconnected 和 mock fallback 状态。

| 组件 | loading | empty | warning | error | sim2 disconnected | mock fallback |
| --- | --- | --- | --- | --- | --- | --- |
| `MissionControlShell` | 顶栏显示连接中，三栏保留 skeleton | 显示空面板骨架和等待事件流 | 全局边框不变，风险/异常卡高亮 | 顶栏 error chip，主布局不卸载 | source 为 `DISCONNECTED`，保留最后缓存但标降级 | 全局 source 为 `FALLBACK`，所有 mock 由 selector 注入 |
| `TopStatusBar` | `连接中`，时间继续显示 | `等待事件流`，source 为 `MISSING` | 风险、stale、reconnecting chip 橙色 | source 为 `ERROR`，展示短错误 | online 显示 `未连接` | 显示 `回退数据`，不显示实时流 |
| `AgentProfileCard` | agent selector 可显示静态目录 | 展示默认 TraderAgent 档案 | 当前状态或 source 橙色 | 角色保留，错误写入 source tooltip | 仅展示静态档案和 missing source | 显示“暂无该智能体实时事件” |
| `VitalSignsCard` | 4 个固定 skeleton metric | `暂无该智能体指标` | 对应 metric 橙色 | 对应 metric 红色，caption 说明 | 显示缺失指标，不沿用 live 语义 | 使用 agent profile fallback 并标明 `FALLBACK` |
| `PositionCard` | 显示持仓快照加载中 | `暂无持仓，AI 处于观察状态` | freshness 或 risk 橙色 | 持仓事实不可确认，隐藏 PnL 强判断 | 显示 `持仓数据未连接` | 不显示 mock 仓位或 mock PnL |
| `WatchlistCard` | sparkline skeleton | `暂无观察行情` | stale/degraded 行橙色 | 价格区域显示错误提示 | 保留最后价格需标缓存降级 | fallback sparkline 标 `非实时` |
| `ReplayCard` | 当前片段加载中 | `等待事件流` | audit/risk 片段橙色 | 片段摘要失败，保留 source | 显示 disconnected 片段空态 | 显示回退片段，不做真实播放暗示 |
| `AISelfNarrationCard` | `等待事件流形成旁白` | `暂无 AI 自述` | stale 或 hesitation 橙色 | 显示“旁白生成失败，保持只读” | 显示“未连接，暂无实时旁白” | 使用模板旁白并标 fallback |
| `DecisionTimelineCard` | 时间线 skeleton 节点 | `等待决策事件` | 风险/延迟节点橙色 | 错误节点红色，仅摘要 | 保留空线和 disconnected source | fallback 节点不得伪造成真实事件 |
| `MarketCognitionCard` | chart grid 和指标 skeleton | `暂无市场感知事件` | riskSignals 或 stale 橙色 | insight 显示错误摘要 | chart/insight 都标 disconnected | fallback chart 标 `非实时行情` |
| `ChartPanel` | 显示稳定网格 skeleton | 显示空网格和缺失说明 | stale/degraded note 橙色 | 图表区域显示错误 chip | `DISCONNECTED` badge，不画 live 线 | 可画 fallback 线，但必须写非实时 |
| `InsightPanel` | bullet skeleton | `暂无认知摘要` | riskSignals 高亮 | 错误摘要替代 bullet | source 显示 disconnected | 使用模板摘要并标 fallback |
| `RiskMonitorCard` | 风险 metric skeleton | `暂无风险事件`，不默认 0 风险 | risk/veto 橙或红 | 风险源错误，禁止健康结论 | 显示风险数据未连接 | fallback 不显示虚假低风险 |
| `LearningGrowthCard` | learning metric skeleton | `等待学习轨迹` | regret 或 promotion blocked 橙色 | 学习事件解析错误 | 显示 learning disconnected | 使用 display-only fallback |
| `PersonaQualityCard` | progress rings skeleton | `暂无人格质量事件` | 风险意识/纪律橙色 | 人格指标错误，保留静态 profile | 显示静态人格 fallback | agent directory fallback，标 `FALLBACK` |
| `AnomalyMonitorCard` | diagnostics skeleton | `暂无异常诊断` 不等于健康 | reconnect/stale 橙色 | API/WS/system error 红色 | 主状态为 disconnected | 无 diagnostics 时显示缺失，不显示 0 异常 |
| `LearningAuditCard` | audit rows skeleton | `暂无学习审计事件` | promotion gate blocked 橙色 | payload 解析错误，隐藏 raw object | 显示 disconnected/missing | fallback 不显示 reward 假分数 |
| `DecisionLogStrip` | 横向 skeleton cards | 1 张 `等待事件流` 卡 | risk/audit card 高亮 | 错误卡只展示摘要 | 保留空 strip 和 disconnected badge | fallback cards 标 `FALLBACK` |
| `MetricCard` | 固定尺寸 skeleton | `暂无数据` | value/caption 橙色 | value/caption 红色 | source/caption 显示 disconnected | value 不伪造，caption 写 fallback reason |
| `StatusChip` | `连接中` 或 shimmer 轻态 | `缺失` | 橙色 | 红色 | `未连接` 灰/红 | `回退数据` 灰色 |
| `SectionHeader` | title 保留，右侧 loading source | title + `暂无数据` | 右侧 status 橙色 | 右侧 status 红色 | source 为 disconnected | source 为 fallback/missing |
| `MiniSparkline` | 淡色 baseline | baseline + no data tooltip | 线条橙色 | 隐藏点位，显示 error tooltip | baseline + disconnected tooltip | fallback 点位必须标非实时 |
| `ProgressRing` | 淡色空环 | 显示 `MISSING` | 环色橙色 | 环色红色 | label 显示 disconnected | 不把缺失默认成 0 或 100 |
| `ProgressBar` | 淡色空条 | 显示缺失 label | bar 橙色 | bar 红色或空条 | disconnected caption | fallback value 必须来自 selector 标记 |
| `TimelineNode` | 节点 skeleton | `等待事件` | 节点橙色 | 节点红色，仅摘要 | source badge disconnected | fallback 节点显示回退说明 |
| `LogEventCard` | card skeleton | `等待事件流` | risk/audit badge 橙/灰 | 错误摘要，不显示 raw JSON | disconnected source badge | fallback card 不显示为 live |

