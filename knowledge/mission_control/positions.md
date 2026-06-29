# Positions Panel

## 定义

Positions Panel 是 Mission Control 展示市场价格、当前持仓事实、仓位风险和 AI 白话解释的只读区域。它不是交易面板，不提供开仓、平仓、加仓或减仓按钮。

## 作用

帮助用户快速理解：

- 当前是否有仓位。
- 当前标记价和 24 小时涨跌幅。
- 数据更新时间和数据是否新鲜。
- 如有仓位，开仓均价、持仓量、浮动盈亏、预估强平价、止盈止损价。
- AI 用最简单的白话说明这个仓位现在是否安全、为什么继续观察、风险在哪里。

## 为什么存在

Mission Control 的 UI 原则要求“服务于理解，而不是展示指标”。旧持仓区容易变成字段堆叠；Positions Panel V1 清晰版必须把指标翻译成用户能立即理解的风险语言。

## 适用范围

适用于开发、Prompt 编写、Agent 行为解释、Mission Control 展示和研究报告。

## 输入

- OKX 持仓数据。
- OKX ticker / mark price 数据。
- 本地 TradeMemory open 记录。
- 策略事件日志。
- Mission Control snapshot 刷新时间。

## 输出

- 无持仓状态。
- 当前标记价。
- 24 小时涨跌幅。
- 数据更新时间 / 秒级新鲜度。
- 开仓均价、持仓量、浮动盈亏、预估强平价、止盈止损价。
- 强平距离。
- 数据来源可信度。
- AI 白话解释。

## 数据来源

- OKX `account/positions`。
- OKX `market/ticker`。
- OKX `markPx` / `last`。
- 本地 `trade_memory.db`。
- `策略交易日志/events.jsonl`。

## 更新方式

概念变化时先更新本知识条目；重大设计变化必须新增 ADR。

## 依赖关系

依赖 CONSTITUTION、Architecture、ADR、Project Memory。

## 相关模块

- `src/trading_system/mission_control/models.py`
- `src/trading_system/mission_control/data_reader.py`
- `src/trading_system/mission_control/widgets.py`
- `src/trading_system/execution/okx_client.py`

## 相关Agent

Research Agent、Trader Agent、Risk Agent、Optimizer Agent、Manager Agent 按职责引用。

## 相关Prompt

- `project_memory/PROMPTS.md`
- 新会话启动 Prompt
- 策略改动安全 Prompt
- Mission Control UI Prompt

## 相关API

- OKX REST `GET /api/v5/account/positions`
- OKX REST `GET /api/v5/market/ticker`
- 本地 SQLite `trade_memory.db`

## 常见错误

- 把持仓区做成交易软件面板。
- 增加人工交易按钮。
- 只显示 `liqPx`、`upl`、`avgPx` 等原始字段，不给白话解释。
- 不显示数据更新时间，导致用户误以为旧价格仍然实时。
- 把本地交易记忆推断误称为实时账户持仓。
- 把策略规则止损误写成交易所真实挂单价。
- 把 OKX ticker `sodUtc8` 误当作用户页面上的日涨跌唯一口径。
- 把收益率、成本率、滑点率等比例指标强行写成 USDT。

## 注意事项

- 空仓时显示“无持仓”，但仍显示价格、24h 涨跌和数据更新时间。
- `OKX日涨跌` 优先使用 OKX ticker `sodUtc0`，fallback 才使用 `sodUtc8` / `open24h`。
- 金额、名义金额、保证金和浮动盈亏必须显示 USDT；收益率、成本率、费率、滑点率和 4H 涨跌必须显示百分比。
- 开仓时必须优先显示风险理解字段：浮动盈亏、强平距离、止盈止损、AI 白话解释。
- 数据超过 10 秒未刷新应提示“价格数据变慢”；超过 30 秒应提示“价格可能过期”。
- 公开行情应优先刷新；账户 / 持仓私有接口短暂失败时，不应阻塞标记价、OKX日涨跌和更新时间显示。
- 止盈止损必须区分“已设置价格”“策略规则”“未设置”。
- 组合策略场景下，后续应提示 BTC / ETH 是否成对持仓。

## 参考文献

- `CONSTITUTION.md`
- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`

## 版本历史

- 2026-06-28：初版知识条目。
- 2026-06-28：补充 V1 清晰版持仓卡定义，要求只读、白话解释、数据新鲜度和风险理解优先。
- 2026-06-28：补充 OKX 日涨跌 `sodUtc0` 优先口径，以及最近观察 / AI 剧本的 USDT 与百分比单位规则。
- 2026-06-28：补充公开行情优先刷新规则，避免私有账户接口抖动拖慢价格显示。
