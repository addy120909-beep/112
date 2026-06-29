# ADR-0004：Project Memory

编号：ADR-0004

日期：2026-06-28

状态：Accepted

## 问题（Context）

聊天上下文会丢失、压缩、换会话，不能作为长期项目记忆。如果项目依赖聊天记录，新 AI 无法稳定恢复目标、架构、规则、进度和决策。

## 可选方案（Options）

### 方案 A：继续依赖聊天上下文

优点：

- 初期无需维护文档。
- 交流自然。

缺点：

- 上下文会丢失。
- 新 AI 无法可靠接手。
- 决策容易反复讨论。

### 方案 B：只依赖代码和 README

优点：

- 文件少。
- 维护成本低。

缺点：

- README 难以承载架构、规则、状态、下一步、决策、ADR、Prompt。
- 代码不能表达全部产品原则和长期记忆。

### 方案 C：建立 Project Memory

优点：

- 长期记忆可持久化。
- 新 AI 可快速恢复上下文。
- 状态、下一步、决策、规则、Prompt、ADR 可分工记录。

缺点：

- 每次开发结束必须维护文档。
- 需要纪律和检查脚本。

## 最终决定（Decision）

选择方案 C：所有知识必须写入 Project Memory，不能依赖聊天上下文。

Project Memory 是长期事实来源。聊天记录只是临时上下文。

## 影响（Consequences）

优点：

- 新 AI 可在 10 分钟内恢复项目。
- 决策和规则不随会话丢失。
- 开发交接更可靠。

风险：

- 如果开发者不更新文档，Project Memory 会过期。

未来限制：

- 开发结束必须更新 README、CURRENT_STATUS、NEXT_TASK、CHANGELOG、HANDOFF 和 session summary。
- 重大决策必须写入 ADR。

## 未来是否允许修改？

默认不允许取消 Project Memory。

允许条件：

- 必须有更强的长期记忆机制替代。
- 必须新增 ADR。
- 必须保证新 AI 可以无聊天上下文接手。

