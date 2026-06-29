# 2026-06-28 ADR-0015 Accepted For Stage 1 Dry-Run Bridge

Decision: Council-to-execution bridge is accepted for Stage 1 dry run only.

Reason: The user explicitly accepted ADR-0015 and asked to start Stage 1 implementation. Constitution still forbids automatic strategy modification, order execution, or live mode switching without human approval.

Impact: V4.2 may now convert eligible shadow `EXECUTION_CANDIDATE` events into auditable `EXECUTION_INTENT` dry-run records. `EXECUTION_INTENT` must keep `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`. The bridge must not call OKX, Python Trade Engine, or any order path. Stage 2 simulated trading remains unauthorized until Stage 1 evidence and rollback validation are reviewed and explicitly approved.

# 2026-06-28 ADR-0015 Council Execution Bridge Proposed

Decision: A Council-to-execution bridge may be designed only through ADR-0015, staged validation, and rollback controls. Current status is Proposed, not Accepted.

Reason: Connecting V4.2 Council output to execution touches the highest-risk Constitution areas: live/simulated order path, human approval, risk gates, Agent boundaries, and automatic strategy behavior. The project must design and verify before coding.

Impact: No execution bridge code is allowed until the user explicitly accepts ADR-0015. `EXECUTION_CANDIDATE` remains a shadow-only candidate. Stage 1, if accepted later, must be dry-run only and must not call OKX or place orders.

# 2026-06-28 V4.2 Multi-Agent Strategy Council Decision

Decision: AI Trader Documentary OS V4.2 uses a shadow-only Multi-Agent Strategy Council.

Reason: The user should be able to observe internal AI strategy personalities, disagreement, critique, voting, RiskSentinel veto, ChiefArbiter synthesis, and agent learning over time without creating a new trading bot or bypassing the existing safety layers.

Impact: V4.2 may emit agent proposals, critiques, council votes, risk vetoes, arbiter decisions, blocked execution candidates, agent memory writes, and agent learning updates. V4.2 must not modify the existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading`. `EXECUTION_CANDIDATE` is not live permission and must remain `shadow_mode=true` / `approved_for_live=false`. Any future execution integration requires a new ADR and explicit human approval.

# 2026-06-28 V4.1 Shadow Learning Decision

Decision: AI Trader Documentary OS V4.1 uses a shadow-only Learning + Evolution Loop.

Reason: The system must become adaptive and traceable without violating the Constitution rule that AI cannot automatically modify strategies, parameters, deployment, or live execution.

Impact: V4.1 may collect trajectories, compute reward, generate parameter drift, create shadow strategy versions, write learning memories, and expose Learning Audit / Strategy Evolution / Failure Replay UI. It must not modify the existing Python Trade Engine, OKX order path, `execution_allowed`, `sampling_mode`, or `simulated_trading`. Any future promotion into execution requires a new ADR and human approval.

# Decisions

## 2026-06-28 今日治理体系正式启用

决定：今天新增和完善的 Constitution、Project Memory、Architecture Blueprint、ADR 体系、Knowledge Base、Handoff 与会话总结流程全部正式启用。

原因：用户已确认 ADR 体系和 Architecture Blueprint，并明确今日新增内容直接正式使用。

影响：后续开发不再把这些文档视为草案。任何新会话、Agent、Prompt、架构调整、策略修改、UI 修改或风险逻辑修改，都必须遵守这些正式规则。

## 2026-06-28 建立 Project Knowledge Base

决定：建立 `knowledge/`，作为项目统一知识库。

原因：Agent、Prompt、AI 回答和开发需要稳定概念来源，避免凭记忆回答、重复解释和同一概念多个版本。

影响：任何 Agent 开发、Prompt 编写或新概念开发前，必须先查询 Knowledge Base。新概念必须先建立知识文档，再开发代码。重大知识体系变化必须新增 ADR。

## 2026-06-28 建立 ADR 架构决策记录

决定：建立 `docs/adr/`，用 Architecture Decision Records 永久记录重要设计决策。

原因：重大决策不能只散落在聊天、README 或普通文档中；未来 AI 不得重复讨论已经接受的决策。

影响：重大架构调整、新增/删除 Agent、修改数据库、UI 理念、交易流程、学习逻辑、风险逻辑时，必须先新增 ADR，等待确认，再开发。旧 ADR 不直接改写，推翻必须新增 ADR。

## 2026-06-28 Constitution 是最高规则

决定：根目录 `CONSTITUTION.md` 是本项目最高优先级文件。

原因：项目需要一个不会随聊天上下文、短期需求、局部优化而摇摆的长期宪法。

影响：任何 Agent、AI、未来版本和优化都不能违反 Constitution。若请求或开发内容与 Constitution 冲突，必须停止并提示用户，等待人工确认。

## 2026-06-28 Constitution 高风险红线加固

决定：将未来最容易违反 Constitution 的场景正式写入 `CONSTITUTION.md` 第十三章，并让 `scripts/check_project_status.ps1` 检查 Constitution 是否存在。

原因：高风险点不能只存在于聊天总结里，必须成为永久红线。

影响：UI 交易化、Optimizer 越权、Agent 边界破坏、大改无设计、实盘安全闸绕过、黑盒逻辑、文档缺失、数据不可追溯，未来都必须先停止并检查。

## 2026-06-28 Project Memory 是长期记忆

决定：项目长期记忆不再依赖聊天上下文，而是写入 `project_memory/`。

原因：聊天上下文会丢失、压缩或换会话；项目文件可被新 Codex 实例读取。

影响：每次开始读 Memory，每次结束更新 Memory。

## Mission Control 不是交易软件

决定：Mission Control 是 AI 量化基金观察台，不是人工交易终端。

原因：项目核心是观察 AI、解释 AI、审计风险，而不是给人快速下单。

影响：禁止在 Mission Control 增加人工买入、卖出、平仓、加仓按钮。

## 使用 PySide6 做 Mission Control

决定：Mission Control 使用 PySide6。

原因：项目已经有 PySide6 桌面基础，适合本地观察台、SQLite/日志读取、低延迟刷新和离线可用。

影响：主观察体验优先在 `src/trading_system/mission_control/` 演进。

## 保留 FastAPI / Dash Dashboard

决定：保留 dashboard 后端和 Web UI，但不是当前主产品入口。

原因：API、WebSocket 和 Dash 页面仍有价值，可用于本地服务、外部观察和测试。

影响：不要删除 `src/trading_system/dashboard/`。

## Agent 拆分为职责模型

决定：ResearchAgent、TraderAgent、RiskAgent、OptimizerAgent、ManagerAgent 是长期架构概念。

原因：它们帮助分离研究、执行、风险、优化、解释，降低 AI 自动改策略的风险。

影响：即使代码暂未完全进程化，也要按 Agent 边界设计功能。

## 策略建议默认 pending approval

决定：AIResearcher / Optimizer 产生的建议不能自动上线，默认写入 `pending_approval`。

原因：量化策略存在资金风险，自动上线会扩大错误影响。

影响：任何自动优化只能先进入 shadow / pending 状态。

## 默认模拟盘

决定：所有自动交易默认 OKX 模拟盘。

原因：当前处于研究与验证阶段。

影响：实盘需要显式环境变量和人工确认，不可由 AI 自行切换。

## Dual Core V3.1 是当前策略主线

决定：当前策略主线是 BTC/ETH Dual Core Arbitrage Evolver V3.1。

原因：它比早期趋势策略更强调协整、成本、风险和样本学习。

影响：除非用户明确要求，下一步不应回到早期 aggressive_high_leverage 方向。
