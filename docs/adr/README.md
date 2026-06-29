# Architecture Decision Records

## Latest ADR Index Addendum

- ADR-0017: PySide Live WebSocket Read-Only Observer (Accepted for Stage 2A + Stage 2B only). Stage 2A adds a disabled-by-default read-only `QWebSocket` client skeleton; Stage 2B adds read-only live event cache merge/dedupe/source labels. No UI, `MissionControlViewModel`, execution, or mutation integration is included.
- ADR-0016: PySide Read-Only V4 Replay Adapter (Accepted; scope is Stage 1 read-only replay only). PySide may consume `/replay` and local event files as observation overlays, but must not open WebSocket subscriptions, call OKX, call Python Trade Engine, write back to V4, approve `EXECUTION_CANDIDATE`, or mutate strategy/learning state.
- ADR-0015: Council To Execution Bridge (Accepted; scope is Stage 1 dry run only). The bridge may write auditable `ExecutionIntent` records with `execution_allowed=false`; it must not call OKX, Python Trade Engine, simulated order code, or any order path. Stage 2 simulated trading remains future work requiring separate explicit human approval.
- ADR-0014: Multi-Agent Strategy Council V4.2 (Accepted). Shadow-only internal strategy personalities, debate, voting, RiskSentinel veto, ChiefArbiter arbitration, and execution-candidate events that are not live execution permission.
- ADR-0013: Learning And Evolution Loop V4.1 (Accepted). Shadow-only closed learning loop with reward computation, parameter drift, strategy versioning, safe promotion gate, and no direct execution modification.
- ADR-0012: AI Trader Documentary OS V4 Monorepo (Accepted). Independent TypeScript monorepo for the real-time observation/simulation system; not connected to Trade Engine execution.
- ADR-0011: Regime-Guided Evolution Engine V4.0-AC (Accepted). Implemented as shadow/backtest/candidate-only research tooling; candidates are not execution permission.

本目录永久记录 Mission Control / AI Trading Research Platform 的重要架构决策。

ADR 是不可变决策记录：

- 已接受的 ADR 不应被直接改写。
- 如果需要推翻、替换或重大修正某个 ADR，必须新增一份 ADR。
- 新 ADR 可以将旧 ADR 标记为 Superseded，但不能删除旧 ADR。
- 任何 AI 不得重复讨论已经由 Accepted ADR 确定的决策，除非提出新的 ADR。

## 状态

- Proposed：已提出，等待确认。
- Accepted：已接受，当前有效。
- Deprecated：不推荐继续使用，但历史仍保留。
- Superseded：已被后续 ADR 替代。

## 何时必须新增 ADR

发生以下任一情况，必须新增 ADR：

- 重大架构调整。
- 新增 Agent。
- 删除 Agent。
- 修改数据库结构或长期数据存储策略。
- 修改 UI 理念。
- 修改交易流程。
- 修改学习逻辑。
- 修改风险逻辑。
- 修改实盘保护原则。
- 修改 Project Memory / Constitution / Architecture 的核心规则。

## 开发流程

任何开发前：

1. 读取 `CONSTITUTION.md`。
2. 读取 `project_memory/ARCHITECTURE.md`。
3. 检查本次工作是否涉及 ADR。
4. 如果涉及重大设计变化，先新增 ADR。
5. 等待人工确认。
6. 再开发。

## 当前 ADR 索引

- ADR-0001：项目定位。
- ADR-0002：Mission Control。
- ADR-0003：Multi-Agent。
- ADR-0004：Project Memory。
- ADR-0005：UI 设计原则。
- ADR-0006：风险原则。
- ADR-0007：学习原则。
- ADR-0008：OKX API。
- ADR-0009：Project Knowledge Base。
- ADR-0010：采样、影子交易与训练数据架构（Accepted）。
