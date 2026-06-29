# ADR-0014 Multi-Agent Strategy Council V4.2

编号：ADR-0014

日期：2026-06-28

状态：Accepted

## 问题（Context）

AI Trader Documentary OS V4.1 已经具备实时事件流、Mind State Machine、Decision Engine、Counterfactual Engine、Learning Loop、Strategy Evolution Engine、Shadow Learning Mode 和 Safe Promotion Gate。下一步需要让用户能够观察 AI 内部多个策略人格如何产生分歧、互相批判、投票、被风险否决，并由最终仲裁者综合为 shadow decision。

该能力涉及新增 Agent、事件类型、学习指标、风险否决和前端观察 UI，因此必须用 ADR 固化安全边界，避免未来 AI 将 council 误接为交易执行入口。

## 可选方案（Options）

方案 A：继续使用单一 Decision Engine。

优点：实现简单，现有管线不变。

缺点：无法表达多视角分歧、风险否决和内部辩论，不能满足 Documentary OS 的“观察 AI 思考过程”目标。

方案 B：新增多个可直接交易的策略 Agent。

优点：行动能力强。

缺点：违反 Constitution 和 V4.1 shadow-only 安全原则，容易绕过 Risk Gate、Safe Promotion Gate 和人工批准。

方案 C：新增 Multi-Agent Strategy Council，所有 agent 默认 shadow-only，只有 ChiefArbiter 可输出执行候选，且候选仍必须被 RiskSentinel、Safe Promotion Gate 和现有执行验证层阻断或审批。

优点：满足可观察、可解释、可审计、多人格辩论和学习需求，同时不改变现有执行路径。

缺点：事件和 UI 更复杂，需要维护 agent-specific memory 与 council metrics。

## 最终决定（Decision）

采用方案 C。

V4.2 新增 Multi-Agent Strategy Council：

- ConservativeGuardian
- MomentumScout
- ArbitrageSpecialist
- ContrarianAnalyst
- RiskSentinel
- ChiefArbiter

所有 agent 只能接收 immutable snapshot，返回结构化 proposal / critique / veto / arbitration output。Agent 不得直接写 Event Bus，不得修改全局状态，不得执行交易。

Council 默认运行在 shadow mode。`EXECUTION_CANDIDATE` 只代表“可审计候选事件”，不是交易许可，且必须满足：

- RiskSentinel 未 veto。
- consensus score 达标。
- confidence 达标。
- internal conflict 可接受。
- Safe Promotion Gate 和现有 execution validation layer 仍然阻断自动执行。

如果 validation layer 缺失，V4.2 必须实现 shadow-only validation payload，并默认 `approvedForLive=false`。

## 影响（Consequences）

优点：

- 用户可以观察 AI 内部策略人格、分歧、投票、风险否决和仲裁过程。
- agent-level memory / learning metrics 可以成为未来 evolution 的审计数据。
- 不影响现有 Python Trade Engine、OKX 下单路径、`execution_allowed`、`sampling_mode`、`simulated_trading`。

风险：

- 事件数量增加，需要 gateway replay 和 frontend store 保持轻量。
- UI 容易滑向 debug panel，必须保持 documentary observation 风格。
- 未来最容易误把 `EXECUTION_CANDIDATE` 当作真实执行许可，必须在代码和文档中反复标记 shadow-only。

未来限制：

- 单个 agent 永远不能执行交易。
- RiskSentinel failure 必须进入 SAFE_MODE / RISK_OFF。
- ChiefArbiter failure 必须 fallback WAIT。
- 学习更新只能调整 shadow vote weight、confidence calibration、proposal threshold、critique sensitivity。
- strategy version 中 council 相关变化默认 `approved_for_live=false`。

## 未来是否允许修改？

允许，但必须新增 ADR，且至少满足：

- 不违反 Constitution。
- 保持 Mission Control 观察定位。
- 保持 human approval final authority。
- 提供风险影响、回滚方式、验证证据。
- 明确是否仍与 Python Trade Engine 隔离。
