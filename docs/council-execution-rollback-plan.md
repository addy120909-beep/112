# Council Execution Bridge Rollback Plan

本文定义未来 Council Execution Bridge 出现异常时的回滚方案。没有可演练的回滚方案，不允许实现或启用 bridge。

## 回滚原则

- 优先阻断新订单。
- 优先保留审计证据。
- 不影响现有 Python sampling strategy，除非风险来自同一执行路径。
- 不自动平真实仓位；真实仓位处理必须人工确认。
- simulated 仓位可按预先批准的 reduce-only 流程处理。

## 强制开关

未来实现必须提供：

```text
COUNCIL_EXECUTION_BRIDGE_ENABLED=false
COUNCIL_EXECUTION_MODE=disabled | dry_run
COUNCIL_EXECUTION_KILL_SWITCH=true
```

并支持一个本地 kill-switch 文件：

```text
runtime/council_execution_kill_switch.json
```

示例：

```json
{
  "enabled": true,
  "reason": "manual_rollback",
  "timestamp": "2026-06-28T00:00:00Z",
  "operator": "human"
}
```

## 即时回滚步骤

1. 打开 kill switch：
   - `COUNCIL_EXECUTION_KILL_SWITCH=true`
   - 或写入 `runtime/council_execution_kill_switch.json`
2. 关闭 bridge：
   - `COUNCIL_EXECUTION_BRIDGE_ENABLED=false`
3. 停止 bridge 进程或 bridge worker。
4. 保留并复制证据：
   - candidate events
   - execution intents
   - gate results
   - order request payloads
   - order response payloads
   - error logs
5. 验证无新 intent 产生。
6. 验证无新 order request 发出。
7. 检查是否存在 council-managed positions。
8. 如存在 simulated positions，可按预案 reduce-only 处理。
9. 如存在 production positions，停止自动处理，等待人工确认。

## 回滚后验证

必须记录：
- rollback start time
- rollback end time
- bridge enabled state
- kill switch state
- last accepted candidate id
- last generated intent id
- last order id
- open positions before rollback
- open positions after rollback
- whether any new orders appeared after kill switch

## 恢复条件

只有满足以下条件，才允许重新启用 bridge：
- root cause 已记录。
- 修复方案已 review。
- replay test 通过。
- kill switch test 再次通过。
- Human Approval Token 重新签发。
- Project Memory / CHANGELOG / HANDOFF 已更新。

## 回滚演练频率

- Stage 1 dry run：每次实现改动后演练。
- Stage 2 simulated：至少每 7 天演练一次。
- Stage 3 production canary：每次 canary 前必须演练。

## 禁止事项

- 禁止通过删除日志来回滚。
- 禁止在不明原因时重新开启 bridge。
- 禁止让 AI 自动关闭 kill switch。
- 禁止让 AI 自动切换 production。
- 禁止在 UI 中加入手动交易按钮来“临时修复”问题。
