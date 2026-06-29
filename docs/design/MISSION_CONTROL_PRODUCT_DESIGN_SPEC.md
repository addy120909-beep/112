# Mission Control Product Design Spec

## 1. 页面定位

`Mission Control / AI 交易员观察台` 是 AI Trader Documentary OS V4 的只读观察界面。它不是交易控制台，不承担下单、审批、策略变更或 learning promotion。页面目标是在 SIM2 24 小时测试期间，把 AI 交易员的状态、推理、风险、市场认知、学习审计和异常恢复放在同一个高密度观察台里，让用户能快速判断：

- AI 当前在看什么。
- AI 为什么等待、记录、学习或放弃交易。
- 当前数据来自实时流、回放、Python 快照、本地文件、缓存降级还是 fallback。
- 哪些信息是真实观察事实，哪些只是 mock/fallback 展示。
- 是否存在会影响解读的风险、延迟、异常或审计边界。

页面必须保持“观察台”语义：UI 可以展示 `EXECUTION_CANDIDATE` 和 `EXECUTION_INTENT`，但只能以“执行候选审计 / 执行意图审计”呈现，不能暗示已经下单或允许用户执行。

## 2. 核心用户视角

核心用户是正在观察 SIM2、V4 Gateway、PySide Mission Control 和 React/Vite 原型接入状态的研究者或工程协作者。用户的主要心智不是“我要交易”，而是：

- 我需要知道系统是否还健康。
- 我需要知道 AI 为什么没有交易。
- 我需要知道风险哨兵是否介入。
- 我需要知道学习和审计事件是否产生，但不能被误导成已生效到实盘。
- 我需要在 SIM2 测试期间逐步接入 UI，不破坏正在运行的测试。

因此第一版设计优先服务“可读、可追溯、可降级、可接入”，视觉贴近目标截图，但不以装饰复杂度压过数据契约。

## 3. 页面叙事结构

页面叙事按从全局到细节、从当前状态到证据链的顺序组织：

1. 顶部状态栏：回答“现在是什么阶段，连接是否健康，风险是否升高”。
2. 左栏档案和生命体征：回答“当前观察的是哪个 AI 人格，它的状态如何”。
3. 中央 AI 自述：回答“AI 此刻如何解释市场和自己的行动”。
4. 中央决策时间线：回答“刚刚发生了哪些关键认知节点”。
5. 中央市场认知：回答“市场图表、感知摘要和关键指标是否支持当前判断”。
6. 右栏风险、学习、人格、异常：回答“系统有哪些约束、成长和故障信号”。
7. 底部决策日志：回答“近期事件如何形成一条可回放的纪录片线索”。

这条叙事要比单纯堆指标更重要。每个卡片都必须带一个简短判断句或 source label，避免用户只看到数字却不知道该如何解读。

## 4. 信息优先级

P0 信息必须首屏可见，并且在异常时高亮：

- `connectionState`，包括未连接、连接中、健康、stale、degraded、error。
- `sourceLabel`，至少覆盖实时流、回放、缓存降级、本地事件文件、Python快照、回退数据、缺失。
- 当前阶段 `stage` 和当前动作 `action`，例如 OBSERVE、WAIT、LEARNING、RISK_OFF。
- 风险等级、RiskSentinel veto、execution audit-only 状态。
- AI 自述的一句话结论和下一步确认条件。
- 市场主标的价格、变化、认知状态和图表是否为 fallback。

P1 信息用于解释 P0：

- 生命体征：confidence、stability、riskSensitivity、memoryWrites、safeMode。
- 决策时间线最近 5-6 个节点。
- 学习审计摘要：reward、regret、strategy version、promotion gate。
- 异常统计：API、WebSocket、stale、malformed、unknown、reconnect。

P2 信息可折叠、截断或延后增强：

- 复杂人格特征细节。
- 全量委员会投票矩阵。
- 长文本事件 payload。
- 复杂图表指标，如多条 EMA、VaR 细分、资金费率细节。
- 装饰性科技线条、扫描光、强动效。

## 5. 主要使用场景

1. SIM2 运行期间只读观察：确认测试未被 UI 干扰，数据源状态清楚。
2. 实时/回放混合诊断：判断当前画面使用的是 live、replay、cache 还是 fallback。
3. 风险介入复盘：查看 RiskSentinel、execution candidate、dry-run intent 是否只作为审计事件出现。
4. 决策解释：通过 AI 自述和时间线理解 WAIT、OBSERVE、RECORD_SAMPLE、RISK_OFF 的原因。
5. 学习审计：确认 learning update、strategy version、promotion gate 只是 display-only。
6. 低分辨率巡视：在 1440x850 或更低窗口下保持核心信息可读，允许左右栏滚动。

## 6. SIM2 测试期间的 UI 目标

2026-06-29 SIM2 24 小时测试期间，UI 的目标是逐步接入、低风险观察，不追求一次性完成全截图还原。

测试期间必须做到：

- 不停止、不重启、不 kill、不修改 SIM2 runner。
- 不新增 OKX mutation、Python Trade Engine 调用、`POST /events`、`/execute`、`/orders` 或 `/trade`。
- 不让 UI 组件直接依赖 SIM2 原始输出。
- 每个主 panel 都通过 ViewModel/selector 接收归一化字段。
- 保留 mock fallback，但必须有 `FALLBACK` 或 `MISSING` 标记。
- `MISSION_CONTROL_ENABLE_V4_LIVE_WS=0` 保持默认，只有明确观察任务才可启用。
- 第一版只做少量核心卡片接入，不把所有卡片一次性实现。

## 7. 必须实时显示的信息

实时或准实时优先显示：

- 顶栏在线状态、连接状态、source label、stale/degraded/error reason。
- 当前阶段、当前动作、运行时长、当前时间。
- Market tick 主标的价格和变化，如果来自 `MARKET_TICK`。
- 最新 `MIND_STATE_UPDATE`、`DECISION_EVENT`、`PERCEPTION_UPDATE`。
- 最新 `RISK_VETO`、`COUNCIL_CONFLICT_UPDATE`、`EXECUTION_CANDIDATE`、`EXECUTION_INTENT` 的审计状态。
- WebSocket diagnostics：reconnect、stale、malformed、lastError。
- 是否无持仓或有持仓。持仓事实优先来自 Python snapshot 或明确只读账户快照。

## 8. 可以 mock fallback 的信息

以下信息可以使用 mock/fallback，但必须展示 `FALLBACK`、`MISSING`、`REAL_PYTHON_SNAPSHOT` 或 `V4_REPLAY_EVENT`：

- AI 头像、档案静态描述、人格角色说明。
- 没有真实图表点时的 fallback sparkline 或 chart skeleton。
- 没有 agent 事件时的人格旁白模板。
- 没有 learning update 时的空状态文案。
- 没有 episode 时的“等待事件流”卡片。
- 低风险、无持仓、无异常的占位状态。

fallback 文案必须说明缺失原因，例如“暂无该智能体实时事件”“当前为回退图形 / 非实时行情”“等待事件流”，不能只显示 `--`。

## 9. 必须避免误导用户的信息

以下表达禁止出现在主 UI，除非作为“禁止词扫描”说明文档出现：

- 已下单、已执行交易、确认下单、立即交易、一键执行。
- 批准交易、上线策略、开启实盘、自动实盘。
- 学习已生效到实盘。
- 将 `EXECUTION_CANDIDATE` 写成真实执行。
- 将 `EXECUTION_INTENT` 写成已下单。
- 将 replay、fallback、degraded、stale、missing 显示成实时流。
- 将 Python snapshot 或本地文件推断伪装成 live account。
- 将 mock 价格、mock 持仓、mock PnL 当作真实账户事实。

## 10. 设计方向比较

| 方向 | 定义 | 视觉完成度 | 工程复杂度 | SIM2 接入风险 | 后续可维护性 | 24 小时测试期间适合程度 |
| --- | --- | --- | --- | --- | --- | --- |
| A 高密度 Mission Control | 最大程度贴近目标截图，三栏满信息、玻璃拟态、细线装饰、图表和时间线全部上屏。 | 最高 | 最高 | 高，容易为了还原视觉跳过 adapter 边界 | 中，组件数量多且状态复杂 | 中低，适合数据契约稳定后推进 |
| B 工程稳定版 | 保留浅色科技风和三栏结构，先接 TopStatus、AI 自述、风险、异常、核心时间线，减少装饰。 | 中高 | 中 | 低，能先验证 ViewModel/selector | 高，组件边界清晰 | 最高 |
| C 产品清晰版 | 更强调层级和解释，减少高密度面板，牺牲一部分科技感，适合长期产品化。 | 中 | 中低 | 低 | 最高 | 中高，但与目标截图差异较大 |

推荐方向：B。

原因：SIM2 正在 24 小时测试，当前最重要的是稳定接入、明确 source label、修复误导风险和降低 UI 对运行链路的扰动。B 可以保留目标图的浅色蓝白、高密度、玻璃卡片、状态芯片和时间线语言，同时把第一版范围控制在可验证的核心卡片上。A 适合第二阶段视觉追平，C 适合后续产品化重排。

