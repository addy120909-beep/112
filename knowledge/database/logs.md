# Logs

## 定义

Logs 是事件、执行、异常和运行状态的审计记录。

## 作用

为 database 相关功能提供统一概念定义，避免多个 Agent 对同一概念产生不同解释。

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

不要用简单关键词把所有 `failed` 都算作异常。策略解释中的 `engle_granger_failed`、`cointegration_filter_failed` 是风控等待原因，属于正常决策证据；只有事件类型或错误字段表明 API、线程、订单、仓位、风险模块故障时，才进入异常中心。

## 注意事项

使用前必须确认本条目是否与 Constitution、Architecture、ADR 一致。

## 参考文献

- `CONSTITUTION.md`
- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`

## 版本历史

- 2026-06-28：初版知识条目。
- 2026-06-28：补充日志异常分类规则，避免把风控等待原因误报为交易异常。
