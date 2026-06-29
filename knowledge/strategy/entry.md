# Entry

## 定义

入场是策略从观察转为建立仓位的动作。

## 作用

为 strategy 相关功能提供统一概念定义，避免多个 Agent 对同一概念产生不同解释。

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

## 注意事项

使用前必须确认本条目是否与 Constitution、Architecture、ADR 一致。

ADR-0010 后，入场执行必须经过 Trade Engine 严格审核。p-value 不得作为 `p_value < 0.05` 的单一开关；必须转换为连续 `cointegration_score`，并结合 Z 值、成本覆盖、风险状态、beta 稳定性等多指标。near-miss 与 borderline 信号只能记录 shadow sample，不等于入场。

## 参考文献

- `CONSTITUTION.md`
- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`
- `docs/adr/0010-sampling-shadow-dataset-architecture.md`

## 版本历史

- 2026-06-28：初版知识条目。
- 2026-06-28：补充 ADR-0010 入场与采样分离规则。
