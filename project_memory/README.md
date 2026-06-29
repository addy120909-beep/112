# Project Memory

## 2026-06-28 Mission Control Single Window Fix

Mission Control now opens as one visible observation window only.

Root cause:
- `MetricCard.caption` in `src/trading_system/mission_control/control_room.py` was created even when empty but was not always added to a layout.
- Later refreshes populated and displayed some orphan `QLabel#SmallText` widgets as independent `pythonw` top-level windows.

Fix:
- `MetricCard.caption` is always added to its card layout.
- Empty caption text is hidden with `setVisible(False)`.
- Added a regression test so Mission Control may not create visible top-level widgets other than the main `MissionControlWindow`.

Runtime:
- Mission Control was restarted only after the fix.
- Current Mission Control PID: `15336`.
- Dual Core supervisor PID `27436` and strategy PID `14704` were left untouched.

Validation:
- Offscreen Qt top-level widget check: one visible `MissionControlWindow`.
- Real Windows enumeration for PID `15336`: `VISIBLE_COUNT=1`.
- Full Python unittest discovery: 67 tests OK.
- Project status check: PASS, with known global git PATH notice.

## 2026-06-28 Legacy Desktop Terminal Removed

The old PySide desktop trading terminal has been removed as a runnable UI. The project now keeps only the new white-blue Mission Control desktop observation terminal.

Directory rule:
- Active project root: `E:\ai软件\量化研究`.
- Backup-only directory: `E:\ai\策略软件`.
- All new outputs, code, documents, logs, shortcuts, and generated artifacts belong in the active project root unless the user explicitly asks for a backup copy.
- `E:\ai\策略软件` must not be used as a startup path.
- Future agents should not compare old/new project versions by default; the backup directory is historical reference only.

Current desktop entry rules:
- Use `python scripts/run_mission_control.py` for the real desktop UI.
- Desktop contains one project shortcut: `Mission Control.lnk`.
- `Mission Control.lnk` runs `pythonw.exe -B scripts\run_mission_control.py` with working directory `E:\ai软件\量化研究`.
- The old desktop shortcut named `策略软件.lnk` has been deleted.
- `scripts/run_desktop_client.py` is compatibility only and forwards to Mission Control.
- `src/trading_system/desktop/windows/main_window.py` is compatibility only and aliases `MissionControlWindow`.
- `src/trading_system/desktop/services/` and `src/trading_system/desktop/models.py` no longer exist.

Current code ownership:
- UI belongs in `src/trading_system/mission_control/`.
- Shared non-UI candle data belongs in `src/trading_system/shared/market_data.py`.
- Strategy/runtime helpers belong in `src/trading_system/live/`.
- Do not recreate an old trading terminal, debug terminal, or manual trading UI.

Safety:
- Mission Control remains read-only observation.
- No trading buttons.
- No OKX order path change.
- No Python Trade Engine change.
- Supervisor PID `27436` and strategy PID `14704` were not touched by this cleanup.

## 2026-06-28 PySide Read-Only V4 Replay Adapter

ADR-0016 is accepted and implemented for Stage 1.

What changed:
- Added `docs/adr/0016-pyside-readonly-v4-replay-adapter.md`.
- Added `src/trading_system/mission_control/v4_events/`.
- Updated `src/trading_system/mission_control/window.py` to overlay V4 replay data on the existing PySide Mission Control snapshot.
- Updated `src/trading_system/mission_control/view_model.py` so V4 events can populate narrative, decision timeline, counterfactual, learning, council summary, and episode timeline.
- Updated `src/trading_system/mission_control/data_reader.py` so PySide Mission Control no longer actively reads OKX by default; explicit opt-in requires `MISSION_CONTROL_ALLOW_OKX_READS=1`.
- Added `tests/test_pyside_v4_replay_adapter.py`.

Safety:
- Stage 1 is replay/read-only only.
- No V4 WebSocket subscription was implemented.
- No trading execution logic changed.
- No UI command path was added.
- No OKX order path or Python Trade Engine path was connected.
- `EXECUTION_CANDIDATE` and `EXECUTION_INTENT` remain audit-only display data.

Current verification:
- `python -m unittest tests.test_pyside_v4_replay_adapter`: 4 tests OK.
- `python -m unittest tests.test_mission_control`: 8 tests OK.
- `python -m unittest discover -s tests`: 69 tests OK.
- PySide offscreen mount printed `MissionControlPage` and `LOCAL_EVENT_FILE: Stage 1 audit replay`.

Next safe work:
- Visually inspect the running desktop UI with the new replay overlay labels.
- If live WebSocket is desired later, create/accept a new ADR first. Do not implement it as part of Stage 1.
- Do not connect PySide to execution, simulated execution, OKX order paths, Python Trade Engine, learning promotion, or strategy mutation.

## 2026-06-28 Engineering Baseline Stabilization

Baseline validation has been stabilized after `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.

Read first for current evidence:
- `docs/acceptance/baseline-stabilization-2026-06-28.md`
- `reports/smoke/v4-smoke-20260628-221058/smoke-report.md`

New tooling:
- `scripts/use_local_node.ps1` enables project-local `.tools/node-v20.20.2-win-x64` for the current PowerShell session.
- `scripts/run_v4_smoke.ps1` runs safe V4 gateway/backend/frontend smoke validation with free ports and owned-PID cleanup only.

Current blocker:
- Global `git` is not available.
- `.git` is empty and `.git/HEAD` is missing.
- Do not rely on `git status` or `git diff` until repository metadata is repaired.

Next safe work:
- Draft ADR for a PySide read-only V4 event adapter.
- Do not implement or start the adapter before ADR acceptance.
- Do not connect UI to live or simulated execution.

## 2026-06-28 Mission Control V4 UI Implementation Pass

The real desktop Mission Control UI has been replaced with the white-blue "AI Trader Documentary OS V4" control-room interface.

Desktop stack confirmed:
- Framework: Python + PySide6.
- Launch entry: `scripts/run_mission_control.py`.
- App entry: `src/trading_system/mission_control/app.py`.
- Main window: `src/trading_system/mission_control/window.py`.
- Default visible screen: `MissionControlPage` from `src/trading_system/mission_control/control_room.py`.

New UI modules:
- `src/trading_system/mission_control/control_room.py`: top status bar, AI profile, vitals, positions, watchlist, AI self-narrative, decision timeline, market perception map, risk monitor, learning audit, behavior quality, anomaly monitor, counterfactual, council summary, episode timeline.
- `src/trading_system/mission_control/view_model.py`: centralized mapping from `MissionControlSnapshot` to UI-friendly documentary view data and safe fallbacks.
- `src/trading_system/mission_control/theme.py`: reusable white-blue PySide6 QSS theme tokens.

Data source:
- The UI still uses `MissionControlReader().snapshot()`.
- No strategy, OKX order, Python Trade Engine, `execution_allowed`, `sampling_mode`, or `simulated_trading` path was modified.
- Missing backend fields are handled in `MissionControlViewModel`, not scattered through components.

Runtime status:
- New Mission Control desktop process started: PID `7880`.
- Existing Dual Core supervisor remains PID `27436`.
- Existing Dual Core strategy remains PID `14704`.
- Strategy remains simulated sampling mode.

Verification:
- `python -m py_compile src/trading_system/mission_control/app.py src/trading_system/mission_control/window.py src/trading_system/mission_control/view_model.py src/trading_system/mission_control/theme.py src/trading_system/mission_control/control_room.py` passed.
- `python -m unittest tests.test_mission_control` passed: 8 tests OK.
- `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1` passed.
- Offscreen visual screenshot generated at `reports/ui/mission_control_v4_ui_pass.png`.

## AI Trader Documentary OS V4.2 Multi-Agent Strategy Council

2026-06-28 Stage 2 simulated-order draft has been reverted. ADR-0015 remains accepted only for Stage 1 dry-run audit. Stage 1 is still `EXECUTION_INTENT` audit only; `CouncilExecutionBridge` supports only `disabled` and `dry_run`; `SIMULATED_ORDER` is not a valid event type; no OKX call, Python Trade Engine call, simulated order path, or live execution path is connected. Stage 2 simulated trading requires separate explicit human confirmation after Stage 1 evidence and rollback drill. Live / production execution remains hard-blocked.

2026-06-28 ADR-0015 was accepted for Stage 1 dry run only. A `CouncilExecutionBridge` now converts eligible shadow `EXECUTION_CANDIDATE` events into auditable `EXECUTION_INTENT` records when explicitly enabled with `COUNCIL_EXECUTION_BRIDGE_ENABLED=true` and `COUNCIL_EXECUTION_MODE=dry_run`.

Stage 1 bridge files:
- `backend/src/execution/CouncilExecutionBridge.ts`
- `backend/src/execution/councilExecutionBridgeSelfTest.ts`
- `docs/council-execution-bridge-stage-1.md`

Stage 1 bridge safety:
- `EXECUTION_INTENT` is an audit artifact, not an order request.
- `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false` are mandatory.
- The bridge does not call OKX.
- The bridge does not call Python Trade Engine.
- Stage 2 simulated trading still requires validation evidence, rollback drill, and explicit human approval.

2026-06-28 added V4.2 as a shadow-only internal strategy council for the independent TypeScript Documentary OS. This is not a new trading bot and does not replace the existing Python Trade Engine.

Key modules:
- `backend/src/agents/runtime/`: immutable agent context, registry, runtime, sandbox timeout.
- `backend/src/agents/policies/`: ConservativeGuardian, MomentumScout, ArbitrageSpecialist, ContrarianAnalyst, RiskSentinel, ChiefArbiter.
- `backend/src/agents/council/`: CouncilEngine, DebateEngine, VotingEngine, ConflictScorer, ArbitrationEngine, ExecutionValidationLayer.
- `backend/src/agents/memory/`: agent memory and performance stores.
- `frontend/src/components/agents/`: read-only council observation UI.
- `docs/adr/0014-multi-agent-strategy-council-v4-2.md`: accepted V4.2 architecture decision.

V4.2 event flow:
`Market -> Perception -> Mind State -> Existing Decision -> Agent Proposals -> Critiques -> Conflict Score -> Weighted Vote -> RiskSentinel Veto -> ChiefArbiter Decision -> Shadow Execution Candidate -> Counterfactual -> Agent Learning -> Agent Memory -> Event Bus -> WebSocket -> Frontend`.

Safety boundary:
- All council behavior is shadow-only by default.
- No individual agent may execute trades.
- `EXECUTION_CANDIDATE` is an auditable blocked candidate event, not live execution permission.
- `ExecutionCandidatePayload.shadow_mode=true` and `approved_for_live=false`.
- Council strategy versions keep `executionApproved=false` and `approved_for_live=false`.
- RiskSentinel veto blocks execution candidates.
- ChiefArbiter failure falls back to WAIT.
- RiskSentinel failure falls back to SAFE_MODE / REDUCE_RISK behavior.
- Do not connect V4.2 council output to OKX, Python Trade Engine, `execution_allowed`, `sampling_mode`, or `simulated_trading` without a new ADR and explicit human approval.

Current local limitation:
- This shell has no `node` / `npm` in PATH and no bundled Node runtime. JSON/static scans were run, but `npm run typecheck`, `npm run build`, and `npm run selftest:council -w backend` still require Node.js 20+ / npm 10+.

## AI Trader Documentary OS V4.1 Learning + Evolution Loop

2026-06-28 新增 V4.1 shadow learning 闭环。它是在独立 TypeScript monorepo 上运行的 AI 行为学习与进化观察层，不是现有 Python Trade Engine 的执行入口。

关键目录：
- `backend/src/learning/`：Experience Collector、Outcome Simulator、Reward Function、Strategy Evolution Engine、Learning Loop Engine。
- `frontend/src/components/learning/`：Learning Audit、Strategy Evolution Tree、Failure Replay。
- `core/src/events.ts`：新增 `OUTCOME_EVENT`、`LEARNING_UPDATE`、`STRATEGY_VERSION_EVENT`、`PROMOTION_GATE_EVENT`。
- `docs/adr/0013-learning-evolution-loop-v4-1.md`：V4.1 架构决策，状态 Accepted。

V4.1 闭环：

`Market -> Perception -> Mind State -> Decision -> Outcome -> Counterfactual -> Reward -> Learning Update -> Strategy Version -> Promotion Gate -> Memory -> 下一轮 V4 观察模拟`

安全边界：
- V4.1 只允许 shadow learning。
- `StrategyVersionPayload.executionApproved=false`。
- `PromotionGatePayload.approved=false`，即使 shadow 指标满足，也必须等待未来 ADR 和人工批准。
- `memoryInfluence` 只能微调 V4 观察模拟中的感知权重、决策信心和心智稳定度。
- 不得把 V4.1 strategy version 自动接入现有 Python Trade Engine，不得修改 OKX 下单路径、`execution_allowed`、`sampling_mode` 或 `simulated_trading`。

运行入口：

```powershell
npm install
npm run typecheck
npm run selftest:learning -w backend
npm run dev
```

当前环境注意：本机 shell 当前没有 `node` / `npm`，所以 V4.1 只能完成静态检查，不能在本环境直接启动。

## AI Trader Documentary OS V4 Monorepo

2026-06-28 已新增独立 TypeScript monorepo，用于 AI Trader Documentary Operating System V4。它是实时、事件驱动、状态机驱动的 AI 意识观察系统，不是现有 Python Trade Engine 的替代品，也不是交易执行入口。

目录：

- `core/`：共享事件契约、事件校验、EventBus、确定性 Mind State Machine。
- `backend/`：Market Feed Simulator、Perception Engine、Mind State Service、Decision Engine、Narrative Engine、Memory System、Counterfactual Engine、DocumentaryEngine pipeline。
- `stream-gateway/`：HTTP 事件接入、WebSocket `/ws`、订阅、回放缓冲、背压保护。
- `frontend/`：React + TypeScript + Zustand 只读观察 UI。
- `docs/ai-trader-documentary-os-v4.md`：V4 系统架构说明。
- `docs/event-contracts-v4.md`：V4 事件契约。
- `docs/adr/0012-ai-trader-documentary-os-v4-monorepo.md`：V4 monorepo 架构决策。

V4 强制数据流：

`Market Tick -> Perception Engine -> Mind State Machine -> Decision Engine -> Narrative Engine -> Memory System -> Counterfactual Engine -> Stream Gateway -> Frontend Store -> UI Rendering`

安全边界：

- V4 决策不是交易许可。
- V4 不连接现有 Python 下单路径。
- 未经新 ADR 和人工明确批准，不得把 V4 Decision Engine 输出接入 Trade Engine。
- Frontend 只能可视化事件，不得承担智能判断或交易执行。

运行入口：

```powershell
npm install
npm run typecheck
npm run build
npm run dev
```

本机如果没有 Node.js 20+ / npm 10+，需要先安装或加入 PATH。

本目录是本项目的永久记忆层。聊天记录只当作临时上下文；新的 Codex / AI / 开发会话必须先读这里，再开始动代码。

最高规则：先阅读根目录 `CONSTITUTION.md`。如果任何请求、设计、优化或开发内容与 Constitution 冲突，必须停止并提示用户。尤其注意 Constitution 第十三章的高风险违反点与防护机制。

## 五分钟恢复指南

项目名称：`okx-trend-trading-system`

项目目标：建立一个围绕 OKX BTC/ETH 永续合约的量化研究、模拟盘验证、AI 复盘和 Mission Control 观察系统。核心不是做一个人工交易软件，而是让人能清楚观察 AI 策略正在想什么、为什么行动、是否健康、是否值得继续研究。

当前阶段：V1 Mission Control 已成主界面；策略主线已演进到 Dual Core Arbitrage Evolver V3.1，运行在 OKX 模拟盘，强调 BTC/ETH 协整、风险约束、学习采样和人工审批。Production 仍不是默认目标，实盘必须人工批准并满足安全闸。

当前确认状态：Constitution、Project Memory、Architecture Blueprint、ADR 体系、Knowledge Base、Handoff 与会话总结流程已正式启用，不再视为草案。2026-06-28 14:46:31 检查确认 Mission Control、Dual Core supervisor、Dual Core V3.1 sampling strategy 正在运行；策略为 `simulated_trading=true`、`sampling_mode=true`，不是实盘准入信号。

最新运行状态：2026-06-28 已按用户确认执行“放宽开仓门槛 30%”。这是临时模拟盘采样运行配置，不是默认策略参数修改，也不是实盘准入。当前 supervisor 使用 `--sampling-min-entry-z 0.56 --sampling-max-entry-z 0.84 --cost-coverage-multiple 0.35` 启动 Dual Core V3.1 sampling strategy。`runtime/strategy_runtime_state.json` 显示 `running`、`degraded=false`、`loop_error_count=0`、`cost_coverage_multiple=0.35`；`events.jsonl` 已出现 `entry_z=0.84` 和 `edge_less_than_0.35x_cost`。

最新策略条件诊断：2026-06-28 16:00 后检查显示，当前开仓不活跃的主因不是 `entry_z` 过高。自 14:43:33 重启以来，93 次 stat_arb 扫描中 `entry_z=0.84`，Z 值通过 8/93，成本覆盖通过 13/93，但 Engle-Granger 协整检验通过 0/93，`cointegration_filter_failed` 和 `engle_granger_failed` 出现 93/93。趋势增强分支也偏严格：BTC 量能全部未通过，ETH 虽 ADX 较强但 4H 变化幅度不足。结论：若目标是增加模拟盘采样，应优先讨论采样模式下的协整 / 趋势门禁，而不是继续单纯降低 `entry_z`。

最新架构实现：用户已确认按 ADR-0010 实现采样、影子交易与训练数据架构。ADR-0010 状态已改为 Accepted。已新增 `src/trading_system/live/sampling_architecture.py`，并把 Dual Core V3.1 接入 Trade Engine、Sampling Engine、Shadow Trade Engine、Dataset Builder。Engle-Granger p-value 不再作为 `<0.05` 单一交易开关，而是转换为 `cointegration_score=max(0, 1 - p_value / 0.2)`；高置信号进入严格执行层，borderline / near-miss / 趋势未确认信号写入 shadow sample 和训练数据，不允许直接下单。新增输出：`策略交易日志/shadow_samples.jsonl`、`策略交易日志/training_dataset.csv`、`runtime/dual_core_sampling_budget.json`。

最新运行态：2026-06-28 16:32 已按用户确认重启 Dual Core V3.1 模拟盘 sampling strategy。旧 supervisor PID 8512 和旧 strategy PID 6180 已停止；新 supervisor PID 27436，新 strategy PID 14704。仍使用临时采样参数 `--sampling-min-entry-z 0.56 --sampling-max-entry-z 0.84 --cost-coverage-multiple 0.35`，仍为 `simulated_trading=true`。`runtime/strategy_runtime_state.json` 已出现 ADR-0010 新字段 `trade_cointegration_score=0.7`、`daily_sample_budget=200`、`shadow_samples_path`、`dataset_path`。`events.jsonl` 已出现 `shadow_trade_sample_recorded`，`shadow_samples.jsonl` 和 `training_dataset.csv` 已开始写入样本，shadow 样本为 `execution_allowed=false`。

最新异常优化状态：2026-06-28 已分析 API / 交易异常。主要原因是 Mission Control 把 `engle_granger_failed`、`cointegration_filter_failed` 等正常风控等待原因误计为异常，同时凌晨确有 OKX 网络/API 抖动。已修正 Mission Control 异常分类，并为 Dual Core V3.1 增加 API 降级冷却和订单簿失败保守成本。当前策略已重启，相关稳定性优化已进入运行态。

最新 UI 状态：2026-06-28 已完成 Mission Control V1 清晰版持仓卡。持仓区改为只读观察卡，显示当前标记价、24 小时涨跌幅、数据更新时间 / 秒级新鲜度；空仓显示“无持仓”；开仓显示开仓均价、持仓量、浮动盈亏、预估强平价、强平距离、止盈止损价 / 规则，并用白话解释风险。用户反馈重启后未看到新版，排查发现 Mission Control 仍是旧 PID 26248；已停止旧进程并启动新 Mission Control PID 24084，策略和 supervisor 未重启。

最新模拟盘持仓：2026-06-28 用户要求清空观察仓，已在 OKX 模拟盘 close-position 平掉 BTC-USDT-SWAP long `0.02` 张和 ETH-USDT-SWAP long `0.06` 张；只读确认 `open_positions=[]`。本次同时调整 Mission Control 持仓卡：持仓量改为显示 USDT 名义金额；风险改为 `1-100 分`。随后用户发现 BTC 日涨跌与 OKX 页面不一致，原因是 UI 曾使用 `sodUtc8`，已改为 OKX ticker `sodUtc0 -> sodUtc8 -> open24h` 优先级。最近观察和 AI 剧本也已补充明确单位：金额 / 名义金额 / 盈亏显示 USDT，收益率 / 成本率 / 4H 涨跌显示百分比。随后完成流畅度检查，修复“账户/持仓接口慢时公开行情也延迟显示”的问题：公开行情现在优先刷新，私有账户/持仓随后更新。已只重启 Mission Control，新 PID `22612`；supervisor PID `8512` 和 strategy PID `6180` 未重启。

技术栈：

- Python 3.12
- PySide6：Mission Control 只读观察终端。旧桌面交易终端已删除，仅保留兼容转发壳。
- FastAPI + Dash：本地 dashboard 后端和 Web UI
- SQLite：交易记忆、研究数据、市场快照
- OKX REST / WebSocket：行情、账户、持仓、订单、历史数据
- pandas / numpy / statsmodels / plotly / pyqtgraph：研究、回测、统计和图表

## 运行入口

常用入口：

```powershell
python scripts/run_mission_control.py
python scripts/run_dashboard_backend.py --host 127.0.0.1 --port 8000
python scripts/run_dual_core_arbitrage_evolver_v3.py --sampling-mode
python scripts/run_dual_core_strategy_supervisor.py
python scripts/run_ai_researcher.py
python scripts/generate_daily_performance_analysis.py
```

测试入口：

```powershell
python -m pytest
```

注意：本环境可能没有全局 `git`。如果需要版本状态，先确认 `git` 是否可用。

中文显示与项目状态检查：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

如果 PowerShell 直接读取中文文件出现乱码，先在当前会话中执行：

```powershell
. .\scripts\use_utf8_console.ps1
```

## 目录结构

- `src/trading_system/mission_control/`：当前主界面，Mission Control，只读观察台。
- `src/trading_system/desktop/`：兼容命名空间。旧 PySide6 交易可视化终端已删除；旧入口只转发到新版 Mission Control。
- `src/trading_system/shared/`：非 UI 共享数据结构，例如 `CandleViewData`。
- `src/trading_system/dashboard/`：FastAPI / Dash 本地控制台后端与 Web 前端。
- `src/trading_system/execution/`：OKX 客户端、签名、REST API 封装。
- `src/trading_system/live/`：TradeMemory、TradeJournal、表现分析、市场特征。
- `src/trading_system/live/sampling_architecture.py`：ADR-0010 四层采样架构，包含 Trade Engine、Sampling Engine、Shadow Trade Engine、Dataset Builder。
- `src/trading_system/research/`：OKX 历史采集、研究数据库、AIResearcher、评分。
- `src/trading_system/backtest/`：回测框架、指标、策略、优化。
- `scripts/`：策略运行、研究、回测、采集、执行验证脚本。
- `scripts/use_utf8_console.ps1`：把当前 PowerShell 会话切到 UTF-8，避免中文显示乱码。
- `scripts/check_project_status.ps1`：检查 Project Memory、git 可用性和常见乱码标记。
- `runtime/`：运行态 JSON，例如策略状态、控制状态、shadow 参数。
- `策略交易日志/`：交易日志、SQLite 数据库、events.jsonl、研究报告。
- `reports/`：回测、压力测试、分析报告。
- `docs/adr/`：Architecture Decision Records，永久记录重大设计决策。
- `knowledge/`：Project Knowledge Base，统一概念、术语、指标、Agent、模块和 Prompt 引用知识。
- `tests/`：单元测试与集成测试。
- `project_memory/`：本永久记忆系统。

## Agent 介绍

项目以多 Agent 心智组织，但目前多为代码模块和 UI 表达，不一定是独立进程。

- ResearchAgent：采集 OKX 历史数据、归因交易、生成报告和策略建议。
- TraderAgent：执行模拟盘策略，例如 Dual Core V3.1。
- RiskAgent：检查杠杆、爆仓距离、组合止损、API 异常、软停止。
- OptimizerAgent：回测、参数候选、shadow-only 参数评估。
- ManagerAgent：Mission Control 聚合状态、解释当前任务、提示下一步。

详细职责见 `AGENTS.md`。

## 必读文档顺序

每次新会话开始必须按顺序阅读：

1. `CONSTITUTION.md`
2. `project_memory/README.md`
3. `project_memory/CURRENT_STATUS.md`
4. `project_memory/NEXT_TASK.md`
5. `project_memory/DECISIONS.md`
6. `project_memory/RULES.md`

如果要改架构，再读：

- `project_memory/PROJECT_VISION.md`
- `project_memory/ARCHITECTURE.md`
- `ARCHITECTURE.md`
- `docs/adr/README.md`
- `knowledge/README.md`
- `project_memory/API_MAP.md`
- `project_memory/AGENTS.md`
- `project_memory/KNOWN_ISSUES.md`
- `project_memory/HANDOFF.md`

## 结束开发必须更新

任何开发会话结束前，必须更新：

- `README.md`
- `CURRENT_STATUS.md`
- `NEXT_TASK.md`
- `CHANGELOG.md`
- `HANDOFF.md`
- `SESSION_SUMMARIES/YYYY-MM-DD-session.md`

如果没有更新这些文件，不允许认为本次开发完成。
