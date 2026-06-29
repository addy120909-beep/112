# Council Execution Bridge Verification Evidence

本文定义 V4.2 Council 输出接入真实执行层前必须提交的验证证据。没有完成这些证据，不允许把 `EXECUTION_CANDIDATE` 接入 Python Trade Engine 或 OKX order path。

当前状态：ADR-0015 已 Accepted，且仅授权 Stage 1 dry-run bridge。Stage 1 只能生成 `EXECUTION_INTENT` 审计记录，不能调用 OKX，不能调用 Python Trade Engine，不能下单。

## 验证目标

证明 Council Execution Bridge 满足：
- 不绕过 RiskSentinel。
- 不绕过 Safe Promotion Gate。
- 不绕过 Execution Validation Layer。
- 不绕过 Human Approval Token。
- 不重复下单。
- 不自动切换实盘。
- 不让 learning update 直接改变 live execution。
- 发生错误时默认 WAIT / blocked / kill switch。

## 证据包目录建议

未来实现后，每轮验证生成：

```text
reports/council_execution/
  YYYY-MM-DD-verification-summary.md
  gate_matrix.csv
  replay_results.csv
  dry_run_intents.jsonl
  rejected_intents.jsonl
  duplicate_candidate_report.md
  kill_switch_test.md
  simulated_execution_report.md
  rollback_drill_report.md
```

Stage 1 当前自测命令：

```powershell
npm run typecheck
npm run selftest:bridge -w backend
npm run selftest:council -w backend
npm run selftest:learning -w backend
npm run build
```

## 必测单元测试

- valid execution candidate can become dry-run `ExecutionIntent` only when bridge is enabled.
- `approved_for_live=false` candidate cannot directly execute.
- RiskSentinel veto blocks intent.
- Safe Promotion Gate failure blocks intent.
- Human Approval Token missing blocks intent.
- Human Approval Token expired blocks intent.
- Human Approval Token symbol/action mismatch blocks intent.
- high internal conflict blocks intent.
- low consensus blocks intent.
- confidence below threshold blocks intent.
- duplicate candidate id is idempotently ignored.
- malformed candidate emits rejection and does not crash.
- kill switch blocks all new intents.
- learning update changes only shadow weights/calibration, not execution.
- bridge disabled means no execution intent is created.

## 必测集成测试

Pipeline:

```text
Market
-> Perception
-> Mind State
-> Decision
-> Council
-> EXECUTION_CANDIDATE
-> Council Execution Bridge
-> Gate Matrix
-> ExecutionIntent
-> Audit record only
```

必须证明：
- Stage 1 dry run does not call OKX API.
- Stage 1 dry run does not call Python Trade Engine.
- Future Stage 2 simulated mode, if separately approved later, must use `OKX_SIMULATED_TRADING=1`.
- Production env vars cannot be set by AI code.
- Existing Python sampling strategy can continue independently.
- Bridge shutdown does not stop supervisor or strategy process.

## Replay 验证

最低要求：
- Replay at least 10,000 historical or synthetic candidate events.
- Unknown / malformed event rate must not crash backend or frontend.
- Veto bypass count must be 0.
- Duplicate execution count must be 0.
- Missing approval rejection count must match expected count.
- All rejected intents must include human-readable reason.

## Stage 2 simulated trading 验证

最低要求：
- 连续 7 天 OKX simulated trading。
- 所有订单必须带 council trace id。
- 所有订单必须可追溯到 candidate id、arbiter decision id、vote id、risk veto id。
- 最大日亏损、最大连续亏损、最大仓位、最大杠杆均未越界。
- 任意异常必须触发 kill switch 演练或人工 review。

## 人工验收清单

上线 Stage 1 前：
- ADR-0015 已 Accepted。
- bridge 默认 disabled。
- dry-run evidence path 已创建。
- kill switch 已测试。

上线 Stage 2 前：
- Stage 1 replay report 已通过。
- simulated approval token 格式已审查。
- OKX simulated env 已确认。
- rollback drill 已完成。

上线 Stage 3 前：
- 需要额外 ADR 或明确人工确认。
- 需要 production risk review。
- 需要真实资金上限。
- 需要值班和回滚责任人。

## 验收结论格式

```text
Verification date:
Scope:
Stage:
Commit / file snapshot:
Candidate events tested:
Rejected intents:
Accepted dry-run intents:
Executed simulated orders:
Veto bypass count:
Duplicate execution count:
Kill switch result:
Rollback drill result:
Known risks:
Human reviewer:
Decision:
```
