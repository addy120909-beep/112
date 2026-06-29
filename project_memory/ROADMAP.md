# Roadmap

## V1 Mission Control

目标：建立 AI 策略观察台。

状态：进行中，主体已完成。

已完成：

- PySide6 Mission Control 作为主界面。
- AI Brain、持仓监控、账户中心、风险中心、异常中心、学习审计。
- 只读定位，不提供人工交易按钮。
- 接入 events、TradeMemory、runtime state、research reports、OKX 实时账户/持仓。

仍需完成：

- 修正部分历史中文编码乱码。
- 增加更稳定的 UI 回归验证。
- 将 Project Memory 阅读流程固化到开发习惯。

## V2 AI Explain

目标：让 AI 的每个动作都有可解释链路。

计划：

- 标准化 BrainLog 字段：WHY、Evidence、Confidence、Next、Risk。
- 每笔开仓/不开仓都可追溯到信号和拒绝原因。
- 将策略事件转成用户可读解释，减少乱码和重复文本。

## V3 Learning

目标：建立长期学习闭环。

计划：

- ResearchAgent 自动归因交易样本。
- 两天 / 多天模拟盘评分报告。
- 按 signal_source、market regime、成本、资金费率拆解胜率和盈亏。
- 策略建议默认 pending approval。

## V4 Optimizer

目标：安全参数优化。

计划：

- 回测和 shadow 参数候选分离。
- OptimizerAgent 只能写 shadow，不直接覆盖主策略。
- 参数候选必须包含收益、回撤、样本数、风险说明和适用市场状态。

## V5 Production

目标：严格安全闸后的生产化。

计划：

- Production 必须手动开启 `OKX_SIMULATED_TRADING=0` 和 `OKX_PRODUCTION_CONFIRM=YES`。
- 实盘前必须满足评分、样本数、收益、Profit Factor、最大连亏等条件。
- 增加只读/执行权限分离、异常熔断、人工确认和完整审计。

