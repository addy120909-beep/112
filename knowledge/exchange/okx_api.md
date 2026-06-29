# OKX API

## 定义

OKX API 是当前系统接入行情、账户、持仓、订单和历史数据的主要外部接口。

## 作用

为 exchange 相关功能提供统一概念定义，避免多个 Agent 对同一概念产生不同解释。

## 为什么存在

Knowledge Base 是项目唯一可信知识来源；该条目用于统一术语、输入输出、依赖和注意事项。

## 适用范围

适用于开发、Prompt 编写、Agent 行为解释、Mission Control 展示和研究报告。

## 输入

相关市场数据、系统状态、Project Memory、事件日志、研究报告。

## 输出

统一定义、解释字段、风险提示、开发引用依据。

## 数据来源

Project Memory、Architecture Blueprint、ADR、OKX 数据、TradeMemory、reports。

## 更新方式

概念变化时先更新本知识条目；重大设计变化必须新增 ADR。

## 依赖关系

依赖 CONSTITUTION、Architecture、ADR、Project Memory。

## 相关模块

视具体功能关联 execution、mission_control、research、live、backtest、dashboard。

## 相关Agent

Research Agent、Trader Agent、Risk Agent、Optimizer Agent、Manager Agent 按职责引用。

## 相关Prompt

- `project_memory/PROMPTS.md`
- 新会话启动 Prompt
- 策略改动安全 Prompt
- Mission Control UI Prompt

## 相关API

视具体条目关联 OKX REST/WebSocket、本地 FastAPI 或 SQLite。

## 常见错误

凭记忆解释、重复定义、跳过数据来源、把建议当成已批准动作。

异常分类必须区分：

- 真实 API 异常：HTTP、Network、SSL、timeout、OKX error code、订单簿/持仓/账户接口降级。
- 风控拒绝原因：`cointegration_filter_failed`、`engle_granger_failed`、`z_not_extreme`、`edge_less_than_*x_cost` 等，这些表示策略主动等待，不是 API 故障。
- 执行异常：下单、撤单、减仓、清理单腿失败，必须与普通 WAIT 原因分开统计。

当订单簿、K 线、持仓或账户接口降级时，策略不得低估交易成本；应进入短暂 API 冷却或使用保守成本估计。

## 注意事项

使用前必须确认本条目是否与 Constitution、Architecture、ADR 一致。

## 参考文献

- `CONSTITUTION.md`
- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`

## 版本历史

- 2026-06-28：初版知识条目。
- 2026-06-28：补充 OKX API 异常、风控拒绝原因和执行异常的分类规则。
