# ADR-0009：Project Knowledge Base

编号：ADR-0009

日期：2026-06-28

状态：Accepted

## 问题（Context）

项目已经建立 Constitution、Project Memory、Architecture Blueprint 和 ADR 体系，但 Agent、Prompt、AI 回答和后续开发仍需要一个统一的概念来源。

如果没有 Knowledge Base，同一个概念可能在聊天、Prompt、代码注释、报告和文档中出现多个版本，未来 AI 容易凭记忆回答、重复解释，甚至使用过期定义。

## 可选方案（Options）

### 方案 A：继续依赖聊天上下文和开发者记忆

优点：

- 短期成本最低。
- 不需要维护额外文档。

缺点：

- 聊天上下文会丢失或压缩。
- 新 AI 无法稳定恢复项目知识。
- 同一个概念容易出现多个版本。
- 与 Project Memory 的长期目标冲突。

### 方案 B：只依赖 Project Memory 中的综合文档

优点：

- 文档数量较少。
- 可以集中描述项目状态和规则。

缺点：

- 不适合承载大量细分概念。
- Agent、Prompt、指标、策略、数据库、部署知识会混在一起。
- 后续检索和引用成本高。

### 方案 C：建立独立 `knowledge/` Project Knowledge Base

优点：

- 每个概念有唯一主定义。
- Agent、Prompt 和开发可以按分类引用。
- 新概念必须先建知识文档，降低黑盒和重复定义风险。
- 与 Constitution、Architecture、ADR、Project Memory 形成清晰分工。

缺点：

- 需要持续维护。
- 初期条目可能偏模板化，需要随着开发逐步充实。

## 最终决定（Decision）

选择方案 C：建立独立 `knowledge/` Project Knowledge Base，并将其作为项目唯一可信知识来源。

原因：

- Project Memory 负责长期状态和流程记忆，Knowledge Base 负责稳定概念和可复用知识。
- Architecture Blueprint 负责系统结构，ADR 负责重大决策，Knowledge Base 负责术语、指标、模块、Agent、Prompt 和 API 关联知识。
- 任何 Agent、Prompt、AI 和开发工作必须优先引用 Knowledge Base，禁止凭记忆创造新定义。

## 影响（Consequences）

优点：

- 新 AI 可以通过 `knowledge/README.md` 快速定位项目知识。
- 同一个概念只允许一个主定义。
- 新概念先建知识文档，再开发代码。
- Prompt 编写必须引用相关知识条目。

风险：

- 如果 Knowledge Base 不维护，会变成过期知识来源。
- 初期知识条目需要在真实开发中继续补充数据来源、字段和案例。

未来限制：

- 不能在 Prompt、代码或聊天中绕过 Knowledge Base 定义项目核心概念。
- 如果知识变化涉及重大设计决策，必须新增 ADR。
- 如果 Knowledge Base 与 Constitution 冲突，以 Constitution 为准并停止开发。

## 未来是否允许修改？

允许补充和细化 Knowledge Base 条目。

允许条件：

- 修改不违反 Constitution。
- 修改不破坏 Architecture Blueprint。
- 修改不推翻 Accepted ADR。
- 如果需要改变 Knowledge Base 的定位或维护规则，必须新增 ADR。
