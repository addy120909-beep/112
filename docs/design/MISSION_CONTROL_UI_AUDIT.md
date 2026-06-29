# Mission Control UI Audit

## 1. Audit Scope

审计对象：

- 目标截图：`E:/谷歌下载/ChatGPT Image 2026年6月28日 18_05_06.png`
- 现有目标文档：`docs/UI_TARGET_MISSION_CONTROL.md`
- 数据契约：`docs/SIM2_UI_DATA_CONTRACT.md`
- 任务拆分：`docs/CODEX_UI_TASKS.md`
- SIM2 验收反馈：`docs/acceptance/sim2-two-hour-live-observation-report.md`
- 当前 PySide V3 / React 原型结构

审计目标：判断目标截图如何转化为可落地、可接 SIM2、可维护、不会误导交易状态的 UI 规范。

## 2. 目标图的优点

1. 叙事结构明确：左侧是 AI 档案和状态，中间是 AI 自述、时间线、市场认知，右侧是风险、学习、人格、异常，底部是日志回放。用户能形成“AI 交易员正在观察市场”的整体印象。
2. 视觉方向统一：浅色背景、蓝白色调、细线边框、玻璃拟态卡片和蓝色高亮形成清楚的科技观察台风格。
3. 状态芯片使用恰当：顶部阶段、运行时长、风险等级、在线状态等信息适合用 chip 呈现，便于扫读。
4. 中央 AI 自述很有产品价值：它把机器事件转成第一人称解释，比直接堆 raw event 更容易理解。
5. 时间线和底部日志互补：上方 timeline 适合展示关键认知节点，底部 cards 适合形成纪录片式事件回放。
6. 风险和学习被放在右侧：符合用户观察优先级，风险顶部、学习和异常随后，便于测试期间快速定位问题。

## 3. 信息密度是否过高

目标图信息密度偏高，但在 `1920x1080` 下是可接受的。风险在于第一版工程实现如果照图完整复制，会同时引入过多组件、状态和数据映射，导致 SIM2 接入风险增加。

密度高的具体表现：

- 顶栏状态芯片较多，若中文文案稍长就会拥挤。
- 右栏同时放风险、学习、人格、异常、Learning Audit，且每块都有多个指标。
- 中央市场图表右侧又有摘要和指标，容易在数据缺失时出现“看起来很多，实际无源”的假繁荣。
- 底部日志 cards 有图片、波形、badge、source、时间和描述，真实事件文本稍长就会截断。

结论：目标图适合做最终方向，但第一版必须减少装饰和次级指标，把 source label、风险审计、AI 自述和异常状态放在首位。

## 4. 视觉噪音偏多的区域

1. 顶栏右侧装饰：通知、设置、旋转科技圆环等对 SIM2 接入没有帮助，第一版可保留图标位但不做复杂动效。
2. 卡片边角科技线：大量斜线、扫描线和角标会增加 CSS/QSS 复杂度，且容易和真实状态 chip 抢注意力。
3. 底部背景电路纹理：视觉完成度高，但工程价值低，第一版建议砍掉。
4. ReplayCard 的 waveform 和缩略图：有氛围，但真实数据接入前容易变成装饰。第一版可用简单状态条和文本替代。
5. 右栏多层嵌套小卡：如果每个指标都加边框、阴影和 icon，会让视觉层级过碎。

## 5. 指标层级不清的区域

1. 风险监控：账户总值、今日收益、VaR、回撤、胜率等都很醒目，但 RiskSentinel veto 和 audit-only 应该拥有更高层级。
2. 学习审计：reward、样本、版本、promotion gate、操作纪要混在一起时，用户难以判断哪些是事实、哪些是建议。
3. 人格特征：四个圆环看起来同等重要，但 patience、discipline、risk awareness 是否真实来自 SIM2 需要明确 source。
4. 当前持仓：目标图里资产和收益数字很醒目，若真实持仓缺失，必须以“观察状态”替代，不能用 mock 数字撑版面。
5. 市场图表：价格、EMA、认知摘要和关键指标并列，第一版应突出 `chartIsFallback` 和 `sourceLabel`。

## 6. 难以真实接 sim2 的卡片

第一版不建议强行完整接入：

- PersonaQualityCard：人格分数多数需要 agent profile、mind bias、learning update 聚合，可先 fallback。
- ReplayCard 的缩略图和 waveform：缺少真实媒体源，容易成为装饰。
- 复杂 ChartPanel：如果没有稳定 OHLC/series 数据，不应做复杂蜡烛图。
- LearningAuditCard 的完整文件/版本列表：SIM2 payload 可能是序列化对象，需要 adapter 拆字段后再上。
- Right side 全量委员会/反事实/学习组合：真实数据字段不稳定时先做摘要，不做全量矩阵。

## 7. 应该简化的地方

第一版应简化：

- 顶栏只保留 6 个核心 chip：阶段、运行时长、市场情绪、风险、连接、source。
- 左栏只实现档案、生命体征、持仓、观察标的。
- 中栏实现 AI 自述、决策时间线、市场认知基础图表。
- 右栏实现风险监控和异常监控，Learning 只做摘要。
- 底部日志显示纯文本 scene cards，不做图片和复杂 waveform。
- 卡片装饰只保留细边框、浅阴影、蓝色标题标记。

## 8. 应该保留的地方

必须保留：

- 三栏结构和顶部状态栏。
- 浅色蓝白科技风。
- 每个主 panel 的 source badge。
- AI 自述作为中央主视觉。
- 决策时间线。
- 风险监控置顶。
- 异常监控。
- 底部横向决策日志。
- read-only / audit-only / shadow 语义。

这些是目标图与当前产品价值的核心，不应为了“工程简化”砍掉。

## 9. 容易导致前端复杂度过高的设计

1. 复杂 1:1 图表还原：多层 EMA、蜡烛、坐标、交互 tooltip 会引入较大实现成本。
2. 每张卡片都有独立动效：刷新期间容易造成布局抖动和性能问题。
3. 多层嵌套滚动：右栏、Learning Audit、日志同时滚动会让用户迷失。
4. source label 到处重复长文本：必须用 compact badge + tooltip，否则文本密度爆炸。
5. 图片化 AI 头像和卡片缩略图：如果没有真实资产，手写 SVG/CSS art 不符合 Product Design 资产规则，第一版应沿用现有 Qt painter/简化 avatar 或以后用真实资产。
6. 组件直接消费 store raw arrays：会导致每个组件都重复处理 audit-only、fallback、stale 和中文映射。

## 10. 第一版工程实现应该砍掉的装饰

第一版建议砍掉：

- 页面底部电路背景。
- 顶栏右侧旋转圆环或复杂光效。
- 卡片角落大量斜线纹理。
- ReplayCard 的复杂 waveform。
- 底部 scene card 图片缩略图。
- ChartPanel 的复杂蜡烛和多条均线，如果没有真实 chart points。
- 过多 icon 装饰，只保留状态语义 icon 或 lucide/现有图标位。
- 自动播放/闪烁/扫描动画。

保留轻量视觉：

- 细蓝边框。
- 8px 卡片圆角。
- 浅阴影。
- 状态 chip。
- 蓝色 section marker。
- 简单 sparkline/progress。

## 11. 第二版再增强的动效和细节

第二版可增强：

- source badge 的微弱状态脉冲，仅 live healthy 使用。
- 决策时间线节点进入动画。
- ChartPanel tooltip 和 crosshair。
- Risk alert 轻量闪烁，但需可关闭或低频。
- 底部日志卡 active 状态过渡。
- 更真实的 AI 头像或生成资产。
- Learning Audit 可展开详情 drawer。
- 委员会投票矩阵和人格冲突可视化。

增强前提：ViewModel/selector、source label、audit-only、fallback 和 stale 状态已经稳定。

## 12. 当前实现与目标图差距

React/Vite 原型：

- 已有 `MissionControlShell`、`TopStatusBar`、`LeftPanel`、`CenterStage`、`RightPanel`、learning 和 agents 组件。
- 当前组件直接从 Zustand store 取字段，缺少统一 selector/view model。
- 目标图中的 Position、Watchlist、DecisionTimeline、Risk 细分、异常、人格质量等还没有完整组件化。
- CSS 已经接近浅色蓝白卡片，但 token 未充分变量化。

PySide V3：

- 已有更接近目标图的 `MissionControlPageV3`、`V3TopStatusBar`、`AIProfilePanelV3`、`RiskMonitorPanelV3`、`EpisodeTimelineV3` 等。
- 已有 `MissionControlViewModel`、source label、audit label、agent switching 和 V4 overlay。
- SIM2 验收报告仍指出中文乱码、Learning Audit 序列化、source label 不突出、episode 截断、风险 audit 混入普通指标等问题。

## 13. 第一版 UI 验收重点

第一版不以“像截图 100%”为验收，而以以下标准验收：

- 每个主 panel 有 source badge。
- fallback/replay/degraded/stale 不会显示为 live。
- AI 自述能解释当前 action 和 nextAction。
- RiskSentinel veto 和 execution audit-only 明显可见。
- 无持仓状态不显示 mock 仓位。
- WebSocket/API 异常有独立异常卡。
- Learning Audit 不显示 raw serialized object。
- 不新增任何 execution、approval、strategy mutation、learning promotion 控件。

