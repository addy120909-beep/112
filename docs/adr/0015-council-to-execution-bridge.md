# ADR-0015 Council To Execution Bridge

编号：ADR-0015

日期：2026-06-28

状态：Accepted

适用范围：Stage 1 dry-run only

## 问题（Context）

AI Trader Documentary OS V4.2 已经实现 Multi-Agent Strategy Council，并能产生 `EXECUTION_CANDIDATE`。当前该事件是 shadow-only：`shadow_mode=true`，`approved_for_live=false`，不会触达 Python Trade Engine、OKX order path、`execution_allowed`、`sampling_mode` 或 `simulated_trading`。

用户确认希望未来把 Council 输出接入执行层，但这属于 Constitution 第五章与第十三章规定的最高风险变更：涉及交易流程、执行权限、实盘保护、Agent 边界、学习闭环和风险闸门。因此本 ADR 定义允许接入的阶段、闸门、验证证据和回滚要求。

2026-06-28，用户明确接受 ADR-0015 并授权开始 Stage 1 dry-run bridge 实现。该授权只允许生成可审计 `ExecutionIntent`，不允许调用 OKX，不允许调用下单函数，不允许把 `EXECUTION_CANDIDATE` 解释为交易许可。

2026-06-28，用户进一步撤销“Stage 1 可接入模拟下单”的草稿方向，并重新确认：Stage 1 仍然只做审计；模拟下单属于 Stage 2；实盘仍然被硬阻断。Stage 2 需要新的显式人工确认、验证证据和回滚演练后才能开始。

## 可选方案（Options）

### 方案 A：继续永久 shadow-only

优点：
- 最安全。
- 不影响现有 Python Trade Engine。
- 不引入新资金风险。

缺点：
- Council 永远只能观察，无法验证“多 Agent 决策 -> 执行结果”的闭环质量。
- 无法评估 RiskSentinel / ChiefArbiter 对真实执行层的约束效果。

### 方案 B：直接让 `EXECUTION_CANDIDATE` 调用现有下单逻辑

优点：
- 实现路径最短。
- 能最快看到 Council 触发订单。

缺点：
- 违反 Constitution 的实盘保护原则。
- 容易绕过 RiskSentinel、Safe Promotion Gate、人工批准和现有执行校验。
- `EXECUTION_CANDIDATE` 会从“候选事件”被误用为“交易许可”。
- 回滚困难，容易造成重复下单或非预期持仓。

### 方案 C：建立受控 Council Execution Bridge（已选择）

优点：
- Council 仍不直接交易，只输出候选。
- 独立桥接层把候选转换为 `ExecutionIntent`，再经过完整闸门。
- Stage 1 默认 disabled / dry-run，只记录审计证据。
- 可审计、可回放、可回滚。
- 保留 Python Trade Engine 作为唯一执行边界。

缺点：
- 需要更多验证、状态文件、证据记录和运行监控。
- 不能一次性接实盘，必须分阶段推进。

## 最终决定（Decision）

选择方案 C：建立受控 Council Execution Bridge。

当前已接受并实现的范围只有 Stage 1 dry-run bridge。Stage 1 只允许生成 `EXECUTION_INTENT` 审计事件，不允许模拟下单，不允许实盘，不允许触达 Python Trade Engine 或 OKX。

```mermaid
flowchart LR
  Council["Multi-Agent Council"] --> Candidate["EXECUTION_CANDIDATE"]
  Candidate --> Bridge["Council Execution Bridge"]
  Bridge --> Intent["EXECUTION_INTENT audit only"]
  Intent --> Audit["dry_run_intents / rejected_intents"]
  Intent --> Blocked["execution_allowed=false"]
  Candidate -. future Stage 2 only .-> SimGate["Simulated Execution Gate"]
  SimGate -. requires new approval .-> Engine["Python Trade Engine"]
  Engine -. blocked until future approval .-> OKX["OKX API"]
```

## 强制阶段

### Stage 0 - Documentation Only

- 已完成。
- 只允许新增 ADR、验证证据计划、回滚方案、Project Memory。
- 不允许改执行代码。

### Stage 1 - Bridge Dry Run

- 当前唯一授权阶段。
- 新增 bridge，但只写 `ExecutionIntent` 审计日志或 rejected intent 审计记录。
- 不调用 OKX。
- 不调用下单函数。
- 不调用 Python Trade Engine。
- 所有 intent 必须 `execution_allowed=false`。
- 所有 intent 必须 `dry_run=true`。
- 所有 intent 必须 `approved_for_live=false`。

### Stage 2 - Simulated Trading Only

- 未来阶段，当前未授权执行。
- 必须在 Stage 1 证据、回滚演练和单独人工确认完成后才能开始。
- 模拟下单只能在明确的模拟盘执行路径中发生。
- 必须保持 `approved_for_live=false`。
- 必须保持 live / production hard block。
- 禁止调用 production / live order path。
- 单笔风险、频率、重复下单、冷却、持仓冲突必须全部通过。

### Stage 3 - Limited Production Canary

- 当前硬阻断。
- 必须新增 ADR 或本 ADR 的明确 accepted update。
- 必须有独立验证报告。
- 必须显式配置 `OKX_SIMULATED_TRADING=0`、`OKX_PRODUCTION_CONFIRM=YES`、人工批准 token、回滚值班方案。
- 默认不进入此阶段。

## Stage 1 强制闸门

Stage 1 `EXECUTION_INTENT` 必须满足：

- `stage=stage_1_dry_run`
- `mode=dry_run`
- `dry_run=true`
- `execution_allowed=false`
- `approved_for_live=false`
- `risk_controls.okx_call_allowed=false`
- `risk_controls.trade_engine_call_allowed=false`
- `risk_controls.human_approval_required=true`
- bridge 默认 disabled。
- kill switch 可立即阻断新 intent。
- duplicate candidate 必须幂等拒绝。
- malformed candidate 必须安全拒绝。

## 禁止行为

- 禁止 agent 直接调用下单。
- 禁止 `EXECUTION_CANDIDATE` 直接调用 Trade Engine。
- 禁止 `EXECUTION_INTENT` 被消费为订单请求。
- 禁止 Stage 1 模拟下单。
- 禁止 UI 增加交易按钮。
- 禁止学习更新直接改变 live execution。
- 禁止绕过 RiskSentinel veto。
- 禁止绕过 Human Approval Token。
- 禁止默认开启 bridge。
- 禁止自动切换实盘。
- 禁止自动切换 production canary。
- 禁止在没有提醒用户并获得用户判断前接入实盘。
- 禁止把 `approved_for_live=false` 的候选解释为交易许可。

## 影响（Consequences）

优点：
- 为 Council 到执行层提供可审计路径。
- 保持 Agent 边界，避免单个 agent 交易。
- Stage 1 只产生审计证据，不产生订单风险。
- 保持 Python Trade Engine 为唯一执行边界。
- 引入明确验证和回滚。

风险：
- 即使只是 dry-run，也可能被未来代码误读为执行许可。
- 如果 UI 表达不清，用户可能误把候选当成真实批准。
- 如果未来进入 Stage 2 / Stage 3，将产生更高执行风险。

未来限制：
- Stage 1 dry-run 已实现并保留为审计模式。
- Stage 2 simulated trading 未授权，必须单独确认。
- Production canary / live trading 需要额外人工确认、提醒用户判断、验证报告和回滚值班方案。
- 所有执行 intent 和 gate result 必须持久化。

## 验证证据要求

详见 `docs/council-execution-bridge-verification.md`。

Stage 1 最低验收：
- 100% veto bypass 测试为 0。
- 100% malformed event 不崩溃。
- 100% duplicate candidate 不重复下单。
- 100% kill switch 生效。
- 100% unapproved candidate 被拒绝。
- Stage 1 dry run 至少 10,000 个候选事件无 crash。
- OKX calls 为 0。
- Python Trade Engine calls 为 0。
- simulated orders 为 0。

## 回滚方案

详见 `docs/council-execution-rollback-plan.md`。

Stage 1 最低回滚能力：
- 单开关关闭 bridge。
- kill switch 立即阻断新 intent。
- 不影响现有 Python sampling strategy。
- 不产生 council-managed positions。

## 未来是否允许修改？

允许，但必须新增 ADR 或明确修订本 ADR 状态。

允许条件：
- 不违反 Constitution。
- 不降低人工批准要求。
- 不把 UI 改成交易软件。
- 不绕过 RiskSentinel、Safe Promotion Gate、Execution Validation Layer。
- 有完整验证证据和回滚演练记录。
