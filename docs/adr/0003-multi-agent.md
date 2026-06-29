# ADR-0003：Multi-Agent

编号：ADR-0003

日期：2026-06-28

状态：Accepted

## 问题（Context）

系统需要研究、交易、风控、优化、协调等能力。如果使用一个超级 Agent，短期看似简单，但会导致职责混乱、越权、黑盒化和安全风险。

## 可选方案（Options）

### 方案 A：一个超级 Agent

优点：

- 架构表面简单。
- 实现初期快。

缺点：

- 难以解释行为边界。
- 容易同时研究、优化、交易，违反实盘保护原则。
- 出错后难以定位责任。

### 方案 B：按功能拆分为多个 Agent

优点：

- 职责边界清晰。
- 更容易审计和测试。
- 风险更可控。

缺点：

- 需要协调机制。
- 需要定义输入、输出、生命周期和禁止行为。

### 方案 C：完全不用 Agent，只用模块

优点：

- 技术实现直接。
- 避免 Agent 概念复杂度。

缺点：

- 难以表达 AI 系统中的职责与行为边界。
- 不利于 Mission Control 展示 AI 当前角色和任务。

## 最终决定（Decision）

选择方案 B：采用 Multi-Agent 架构。

固定核心 Agent：

- Research Agent：只负责研究，永不交易。
- Trader Agent：只负责执行，永不学习。
- Risk Agent：只负责风险，永不优化。
- Optimizer Agent：只负责提出优化，永不直接修改。
- Manager Agent：只负责协调，永不直接交易。

## 影响（Consequences）

优点：

- 责任清晰。
- 避免越权。
- Mission Control 可以解释每个 Agent 的状态。

风险：

- Agent 协调成本更高。
- 未来新增 Agent 必须补齐边界定义。

未来限制：

- 不得让单个 Agent 同时拥有研究、优化和交易权限。
- 新增或删除 Agent 必须新增 ADR。

## 未来是否允许修改？

允许。

允许条件：

- 新增 Agent、删除 Agent 或改变 Agent 职责时必须新增 ADR。
- 必须同步更新 Architecture、AGENTS、RULES 和 Handoff。

