# BTC

## 定义

BTC 是系统当前核心研究标的之一，主要指 OKX BTC-USDT-SWAP 永续合约及其相关现货、指数、标记价格数据。

## 作用

作为市场主风险资产，提供趋势、波动、资金费率、流动性和跨资产关系信号。

## 为什么存在

Dual Core V3.1 以 BTC/ETH 关系为核心，BTC 是组合中的主要腿之一。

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

## 参考文献

- `CONSTITUTION.md`
- `project_memory/ARCHITECTURE.md`
- `docs/adr/README.md`

## 版本历史

- 2026-06-28：初版知识条目。
