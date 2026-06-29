# ADR-0015 Accepted Stage 1 Execution Bridge Rules

- ADR-0015 is Accepted for Stage 1 dry run only.
- `CouncilExecutionBridge` may consume `EXECUTION_CANDIDATE` and write `EXECUTION_INTENT` audit records only.
- `EXECUTION_INTENT` is not an order request, not live approval, and not simulated trading approval.
- Every `EXECUTION_INTENT` must keep `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- Stage 1 must not call OKX.
- Stage 1 must not call Python Trade Engine or any order placement function.
- Bridge defaults must remain disabled unless explicitly enabled with `COUNCIL_EXECUTION_BRIDGE_ENABLED=true` and `COUNCIL_EXECUTION_MODE=dry_run`.
- Kill switch must block all new dry-run intents when active.
- Stage 2 simulated trading requires validation evidence, rollback drill, and a new explicit human confirmation.
- Production canary requires additional ADR / accepted update, production risk review, and explicit human approval.

# V4.2 Multi-Agent Council Rules

- V4.2 council output is shadow-only by default.
- No individual internal agent may execute trades.
- RiskSentinel has hard veto power; if it fails, the system must fall back to SAFE_MODE / REDUCE_RISK behavior.
- ChiefArbiter may synthesize final council decisions, but failure must fall back to WAIT.
- `EXECUTION_CANDIDATE` is not live permission; it must keep `shadow_mode=true` and `approved_for_live=false`.
- Council strategy versions must keep `executionApproved=false` and `approved_for_live=false`.
- Learning may adjust shadow vote weights, confidence calibration, thresholds, and critique sensitivity only; it must not directly change live execution behavior.
- Do not connect V4.2 to OKX order execution, Python Trade Engine, `execution_allowed`, `sampling_mode`, or `simulated_trading` without a new ADR and explicit human approval.

# V4.1 Learning / Evolution Rules

- AI Trader Documentary OS V4.1 can only run shadow learning.
- `LEARNING_UPDATE` may create memory influence, but it can only affect V4 observation simulation: perception weighting, decision confidence, and mind-state stability.
- `STRATEGY_VERSION_EVENT` can only create shadow/candidate observation objects; `executionApproved` must stay `false`.
- `PROMOTION_GATE_EVENT.approved` must stay `false`; passing shadow metrics is not execution permission.
- V4.1 strategy versions must not be written into the existing Python Trade Engine automatically.
- V4.1 must not modify OKX order paths, `execution_allowed`, `sampling_mode`, `simulated_trading`, or any live/demo execution parameter.
- Any future execution integration requires a new ADR, human approval, validation evidence, and rollback design.

# Rules

## 会话规则

- 每次新会话开始，不要立即写代码。
- 必须先读：根目录 `CONSTITUTION.md`、`README.md`、`CURRENT_STATUS.md`、`NEXT_TASK.md`、`DECISIONS.md`、`RULES.md`。
- 开发前必须检查本次修改是否违反 `CONSTITUTION.md`；如果违反，停止开发并提示用户。
- 开发前必须检查是否涉及 ADR；如果涉及重大设计变化，先新增 ADR，等待确认，再开发。
- 开发前必须查询 `knowledge/`；任何新概念必须先建立知识文档，再开发代码。
- 任何 Prompt 编写必须引用 Knowledge Base，不得凭记忆创造新定义。
- 完成开发前必须更新：`README.md`、`CURRENT_STATUS.md`、`NEXT_TASK.md`、`CHANGELOG.md`、`HANDOFF.md`、`SESSION_SUMMARIES/YYYY-MM-DD-session.md`。
- 如果没有更新这些文件，不允许认为本次开发结束。

## 产品规则

- Mission Control 不是交易软件。
- 不允许在 Mission Control 增加人工交易按钮。
- 不允许改变“AI 观察台 / 解释台 / 风险审计台”的核心理念。
- UI 必须优先回答：AI 是否健康、是否赚钱、正在做什么、为什么这么做、下一步是什么、风险在哪里。
- Constitution 第十三章列出的 UI 交易化、Optimizer 越权、Agent 边界破坏、大改无设计、实盘安全闸、黑盒逻辑、文档缺失和数据不可追溯，全部视为永久红线。

## 交易安全规则

- 默认只运行 OKX 模拟盘。
- 不允许 AI 自动切换实盘。
- Production 必须显式配置 `OKX_SIMULATED_TRADING=0` 和 `OKX_PRODUCTION_CONFIRM=YES`。
- 不允许硬编码 API Key、Secret Key、Passphrase。
- 不允许绕过评分、样本数、Profit Factor、最大连亏等准入要求。
- 策略建议必须先 `pending_approval`。
- shadow 参数不能直接覆盖主策略参数。

## 架构规则

- 不要破坏 `src/trading_system/` 模块边界。
- 不要删除 `desktop`、`dashboard`、`research`、`backtest`，除非用户明确要求并完成迁移文档。
- 不要随意改数据库结构；如果必须改，更新 `ARCHITECTURE.md` 和 `API_MAP.md`。
- 不要用聊天结论替代文档结论；重要决定写入 `DECISIONS.md`。
- 已接受 ADR 不得直接改写；推翻旧决策必须新增 ADR。
- 同一个概念只能有一个 Knowledge Base 主定义；发现重复定义时先整理知识文档。

## 开发规则

- 改代码前先看现有模式。
- 小改动做小验证，高风险改动做更完整测试。
- 修 UI 只修 UI，除非用户明确要求，不要顺手改策略。
- 修策略必须说明风险影响。
- 修文档也要更新 Project Memory。
