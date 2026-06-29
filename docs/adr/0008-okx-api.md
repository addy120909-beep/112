# ADR-0008：OKX API

编号：ADR-0008

日期：2026-06-28

状态：Accepted

## 问题（Context）

当前系统围绕 OKX BTC/ETH 永续合约研究和模拟盘运行，需要明确 OKX API 的边界：OKX 是外部执行与数据来源，不应污染 Agent、Strategy、Mission Control 的核心架构。

## 可选方案（Options）

### 方案 A：在各模块中直接调用 OKX API

优点：

- 实现快。
- 模块可以按需调用。

缺点：

- API 逻辑分散。
- 难以审计权限和模拟盘/实盘边界。
- 难以支持未来新交易所。

### 方案 B：通过统一 Execution Engine / OKXClient 封装

优点：

- API 边界清晰。
- 易于控制模拟盘、实盘、安全闸。
- 易于测试和扩展交易所适配器。

缺点：

- 初期封装成本更高。
- 需要维护接口规范。

### 方案 C：使用第三方库直接作为核心边界

优点：

- 开发较快。
- 可以复用成熟库能力。

缺点：

- 项目安全闸和审计边界不够明确。
- 第三方接口变化可能影响核心架构。

## 最终决定（Decision）

选择方案 B：OKX API 必须通过统一 Execution Engine / OKXClient 封装。

当前 OKX 是主要交易所和数据来源，但系统架构必须保留未来 Exchange Adapter 扩展空间。

## 影响（Consequences）

优点：

- 模拟盘/实盘边界可控。
- API 错误处理集中。
- Agent 不直接接触外部交易细节。
- 未来可扩展新交易所。

风险：

- Execution Engine 成为高风险模块，需要严格测试。
- OKX API 变更需要及时更新封装和 API_MAP。

未来限制：

- Mission Control 只能只读调用。
- Research Agent 只能使用只读历史接口。
- Trader Agent 执行必须经过 Risk Agent 审核。
- 实盘接口必须受 Production 安全闸保护。

## 未来是否允许修改？

允许。

允许条件：

- 新增交易所或重构 API 边界必须新增 ADR。
- 必须同步更新 Architecture、API_MAP、Execution Engine 测试和安全规则。

