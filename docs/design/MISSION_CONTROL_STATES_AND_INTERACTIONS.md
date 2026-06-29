# Mission Control States And Interactions

## 1. 状态设计原则

Mission Control 的状态变化必须帮助用户判断“当前画面能不能信、应该如何解读”，而不是制造交易控制感。所有状态都要保留只读边界：

- 不出现执行、审批、策略 mutation、learning promotion 控件。
- fallback、replay、degraded、stale、missing 不得显示成 live。
- `EXECUTION_CANDIDATE` 和 `EXECUTION_INTENT` 只能显示为审计事件。
- 任何按钮或选择器只能改变 UI 观察视角、筛选、展开详情，不能影响 SIM2。

## 2. 全局状态矩阵

| 状态 | 主要变化区域 | 颜色变化 | 文本变化 | 突出指标 | 禁用或限制 | 防误导要求 |
| --- | --- | --- | --- | --- | --- | --- |
| sim2 未连接 | TopStatusBar、AnomalyMonitor、所有 source badge | 灰色/红色 | `未连接`、`等待事件流` | connectionState、lastError | 禁用依赖 live 的展开项 | 不显示“实时流”，保留最后数据需标 `DEGRADED_CACHED` |
| sim2 正在连接 | TopStatusBar、ChartPanel、Timeline | 橙色/蓝色 | `连接中`、`等待首次事件` | reconnectCount、updatedAt | 禁用刷新/重连操作按钮，第一版不提供 | 不显示健康或运行中 |
| sim2 已连接且健康 | TopStatusBar、source badge | 绿色/青色 | `运行中`、`实时流` | latest event time、riskLevel | 无 mutation 操作 | 仍显示只读观察 |
| sim2 已连接但数据延迟 | TopStatusBar、AISelfNarration、Risk、Chart | 橙色 | `数据可能已过期`、`旁白可能已过期` | staleCount、lastEventAge | 不启用 live-only 视觉高亮 | stale 数据不能标为 live |
| sim2 风险告警 | RiskMonitor、DecisionTimeline、TopStatusBar | 红色/橙色 | `风险哨兵否决`、`RISK_OFF` | vetoReason、exposureScore、internalConflict | 禁止任何交易式操作 | 不写“已阻止真实下单”，写“否决候选 / 仅审计” |
| sim2 API 异常 | AnomalyMonitor、TopStatusBar、Risk | 红色 | `API 异常`、`只读降级` | apiExceptions、lastError | 不提供重启或修复按钮 | 不把 API 异常后的快照当实时账户事实 |
| sim2 WebSocket 异常 | TopStatusBar、AnomalyMonitor、source badge | 红/橙 | `WebSocket 异常`、`重连中` | websocketExceptions、reconnectCount | 不提供手动重连按钮 | 保留缓存需标 `DEGRADED_CACHED` |
| 无持仓 | PositionCard、RiskMonitor | 灰/蓝 | `暂无持仓，AI 处于观察状态` | active=false | 不显示平仓/加仓入口 | 不显示 mock 仓位、mock PnL |
| 有持仓 | PositionCard、RiskMonitor、TopStatusBar | 依据 PnL/risk | `持仓观察`、source/freshness | symbol、PnL、riskScore、freshness | 无交易操作 | 持仓事实只来自可信快照/只读缓存 |
| 等待确认 | AISelfNarration、DecisionTimeline | 蓝/橙 | `等待确认`、`下一步确认条件` | confidence、nextAction | 不提供确认下单 | “确认”仅指证据确认，不是人工交易确认 |
| 观察中 | TopStatusBar、AISelfNarration | 蓝/青 | `观察中`、`OBSERVE` | marketMood、perception confidence | 无 mutation | 不暗示自动交易 |
| 学习中 | LearningGrowth、LearningAudit、DecisionTimeline | 蓝/绿 | `学习中`、`display-only` | reward、regret、promotionGate | 不提供 promote/approve | 不写学习已生效到实盘 |
| 放弃交易 | AISelfNarration、DecisionTimeline、Risk | 橙/灰 | `放弃交易候选`、`收益未覆盖成本` | regretScore、vetoReason、riskScore | 禁用交易式 CTA | 表达为“候选被放弃 / 未发生真实交易” |
| 记录样本 | DecisionTimeline、DecisionLogStrip、LearningAudit | 蓝 | `记录样本`、`RECORD_SAMPLE` | memoryWrites、trajectoryId | 不提供写入按钮 | 记录样本不是下单 |
| 异常恢复中 | TopStatusBar、AnomalyMonitor | 橙 | `恢复中`、`缓存降级` | reconnectCount、degradedReason | 不允许用户触发进程控制 | 恢复中数据按 degraded 解读 |

## 3. sim2 未连接

页面变化：

- `TopStatusBar` online status 显示 `未连接`，source badge 显示 `DISCONNECTED` 或 `MISSING`。
- `AISelfNarrationCard` 显示“等待事件流形成旁白”。
- `DecisionTimelineCard` 显示空态节点“等待决策事件”。
- `ChartPanel` 可显示 fallback chart，但必须写“回退图形 / 非实时行情”。
- `AnomalyMonitorCard` 高亮 connectionState 和 lastError。

颜色变化：灰色 source，错误原因可红色，等待状态可橙色。

指标突出：connectionState、lastError、lastEventAge。

禁用或限制：不显示任何 live-only badge，不提供重连按钮。

防误导：如果保留旧数据，只能标 `DEGRADED_CACHED`，不能继续显示“实时流”。

## 4. sim2 正在连接

页面变化：

- 顶栏显示 `连接中`。
- 主卡片保持稳定尺寸，不闪烁重排。
- 时间线保留最近缓存或空态。
- 异常卡显示 reconnectCount。

颜色变化：连接中 chip 使用橙色或蓝色，避免绿色。

文本变化：`连接中，等待首次事件`、`数据源尚未确认`。

指标突出：reconnectCount、sourceLabel、updatedAt。

禁用或限制：不出现“刷新 live”按钮；agent selector 可用，但只改变观察视角。

防误导：连接中不能写成“运行中”。

## 5. sim2 已连接且健康

页面变化：

- 顶栏 source 显示 `V4_LIVE_WS_EVENT` 或明确实时来源。
- 风险、市场、时间线使用最新事件。
- `DecisionLogStrip` 追加最新 scene cards。

颜色变化：online 绿色，live source 青色，active timeline 蓝色。

文本变化：`运行中`、`实时流`、`只读观察`。

指标突出：latest event time、riskLevel、currentAction。

禁用或限制：仍不出现执行或审批操作。

防误导：健康只代表观察链路健康，不代表允许交易。

## 6. sim2 已连接但数据延迟

页面变化：

- 顶栏 online 可保持 connected，但 source/status 显示 `STALE`。
- AI 自述显示 `staleNote`。
- Chart 和 Risk 说明 last updated。
- 异常卡突出 staleCount。

颜色变化：橙色 chip 和边框提示，不使用绿色 live 强调。

文本变化：`数据可能已过期`、`旁白可能已过期`、`按降级状态解读`。

指标突出：lastEventAge、staleCount、updatedAt。

禁用或限制：不显示 live-only 动效或闪烁。

防误导：stale 数据不能用于“当前风险健康”式强判断。

## 7. sim2 风险告警

页面变化：

- `RiskMonitorCard` 置顶高亮，显示 vetoReason 和 exposureScore。
- `DecisionTimelineCard` 插入或高亮风险节点。
- 顶栏 risk chip 显示 `中等`、`高` 或 `RISK_OFF`。
- AI 自述下一步强调等待或放弃候选。

颜色变化：风险暴露使用橙色，高风险/veto 使用红色。

文本变化：`风险哨兵否决`、`候选进入仅审计状态`、`等待风险恢复`。

指标突出：riskVetoActive、vetoReason、internalConflict、executionAuditStatus。

禁用或限制：禁止任何“确认”类 CTA，查看详情只能读。

防误导：不能写“已阻止真实交易”，除非数据源证明真实执行链路存在；推荐写“候选被否决 / 未发生真实交易”。

## 8. sim2 API 异常

页面变化：

- `AnomalyMonitorCard` API metric 红色。
- `TopStatusBar` source 变 `ERROR` 或 `DEGRADED_CACHED`。
- Risk/Position 加 freshness 警示。

颜色变化：API 异常红色，降级缓存橙色。

文本变化：`API 异常，界面保持只读降级`。

指标突出：apiExceptions、lastError、freshness。

禁用或限制：不提供“重启 API”“重新下单”等操作。

防误导：API 异常时账户、持仓、价格不能显示成实时事实。

## 9. sim2 WebSocket 异常

页面变化：

- 顶栏 online 显示 `WebSocket 异常` 或 `重连中`。
- `AnomalyMonitorCard` WebSocket metric 红色或橙色。
- Timeline/Log 使用缓存或回放时标明 source。

颜色变化：error 红色，reconnecting 橙色，cache 灰色。

文本变化：`WebSocket 异常`、`缓存降级`、`不伪装为实时流`。

指标突出：websocketExceptions、reconnectCount、malformedEvents。

禁用或限制：不提供手动重连按钮。

防误导：缓存数据不能继续显示 live source。

## 10. 无持仓

页面变化：

- `PositionCard` 显示观察状态，弱化价格表单字段。
- `RiskMonitorCard` 显示无持仓风险或 exposure 低，但若无真实数据不能默认 0。

颜色变化：蓝/灰为主。

文本变化：`暂无持仓，AI 处于观察状态`。

指标突出：active=false、sourceLabel、freshness。

禁用或限制：不显示平仓/加仓/止损止盈操作。

防误导：不展示 mock position、mock PnL。

## 11. 有持仓

页面变化：

- `PositionCard` 展示 symbol、方向、价格、PnL、risk score、freshness。
- `RiskMonitorCard` 展示持仓相关 risk metrics。
- 顶栏风险等级可随持仓风险变化。

颜色变化：盈利绿色，亏损/风险橙或红，source 仍按来源。

文本变化：`持仓观察`、`Python快照` 或明确只读来源。

指标突出：PnL、riskScore、freshness、liquidationDistance。

禁用或限制：仍无交易操作。

防误导：持仓事实不能被 V4 overlay 文本覆盖。

## 12. 等待确认

页面变化：

- AI 自述强调 currentHesitation 和 nextConfirmation。
- Timeline 当前节点显示 `等待确认`。
- MarketCognition 显示需要确认的信号。

颜色变化：蓝色为主，风险或不确定性用橙色。

文本变化：`等待确认`、`继续观察，不触发交易动作`。

指标突出：confidence、signalQuality、nextAction。

禁用或限制：不显示“确认下单”。

防误导：确认指证据确认，不是用户交易确认。

## 13. 观察中

页面变化：

- 顶栏 stage 或 action 显示 `观察中` / `OBSERVE`。
- AI 自述说明正在观察的市场结构。
- 日志卡继续记录 observation events。

颜色变化：蓝色 active，online 健康时可绿色。

文本变化：`OBSERVE（观察）`、`只读观察`。

指标突出：marketMood、perception confidence、watchlist。

禁用或限制：无 mutation。

防误导：观察不是自动交易。

## 14. 学习中

页面变化：

- `LearningGrowthCard` 和 `LearningAuditCard` 高亮学习事件。
- Timeline 出现 `学习更新` 或 `记录样本`。
- 顶栏可显示阶段 `学习中`。

颜色变化：蓝/绿为主，promotion blocked 用橙色。

文本变化：`学习更新：仅观察`、`display-only`、`晋级门审计`。

指标突出：rewardScore、regretScore、promotionGateStatus。

禁用或限制：不出现 approve/promote/mutate。

防误导：不写“学习已生效到实盘”。

## 15. 放弃交易

页面变化：

- AI 自述 action 显示 `WAIT` 或“放弃候选”。
- Timeline 显示放弃原因。
- Risk/Counterfactual 显示收益未覆盖成本或风险否决。

颜色变化：橙/灰，避免过强失败红色，除非风险告警。

文本变化：`放弃交易候选`、`未发生真实交易`、`收益未覆盖成本`。

指标突出：regretScore、riskScore、ifTrade/ifWait。

禁用或限制：不提供“重新执行”。

防误导：放弃的是候选，不是取消已下单交易。

## 16. 记录样本

页面变化：

- Timeline 节点显示 `记录样本`。
- DecisionLogStrip 新增 sample card。
- LearningAudit 显示 trajectoryId 或 memoryWrites。

颜色变化：蓝色。

文本变化：`RECORD_SAMPLE`、`样本记录：只读审计`。

指标突出：memoryWrites、trajectoryId、linkedEventId。

禁用或限制：不提供手动写样本按钮。

防误导：记录样本不是下单或实盘执行。

## 17. 异常恢复中

页面变化：

- 顶栏显示 `恢复中` 或 `重连中`。
- AnomalyMonitor 显示 reconnectCount 和 recovery。
- 其他卡保留最后可读状态，但 source 变降级。

颜色变化：橙色为主。

文本变化：`异常恢复中`、`缓存降级，不伪装为实时`。

指标突出：reconnectCount、degradedReason、lastError。

禁用或限制：不提供进程控制。

防误导：恢复中不能显示“全局健康”。

## 18. 允许的交互

允许：

- 观察对象切换：只改变 UI selected agent。
- 横向滚动 DecisionLogStrip。
- hover tooltip 显示完整 source、长文案、事件摘要。
- 展开只读详情，后续可做。
- 筛选显示不同 event type，后续可做，但只影响本地 UI。

不允许：

- 执行、审批、上线、promote、mutate。
- 重启、停止、kill SIM2。
- 发送网络 mutation。
- 通过 UI 改写 runtime state。

