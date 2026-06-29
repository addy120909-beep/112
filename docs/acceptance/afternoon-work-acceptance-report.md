# Afternoon Work Acceptance Report

日期：2026-06-28

模式：READ / TEST / REPORT ONLY

## 1. Executive Summary

今天下午完成的主要成果是：真实桌面 Mission Control 已从旧的工程状态窗口，切换为白蓝色 AI Trader Documentary OS V4 风格观察界面；独立 TypeScript V4 / V4.1 / V4.2 monorepo 也包含 Event Bus、Stream Gateway、Learning Loop、Multi-Agent Council、ADR-0015 Stage 1 dry-run bridge 等模块。

验收结论：桌面 UI 可进入视觉验收；但不能宣布完整系统完成。原因是当前真实桌面 PySide6 UI 仍主要读取 Python 策略快照和本地事件文件，不直接消费 React/Zustand V4 WebSocket store；V4 TypeScript 实时端到端 smoke 在本机端口环境中出现不稳定；依赖审计仍存在 Vite/esbuild 漏洞。

## 2. Repository Inventory

| 项目 | 状态 |
| --- | --- |
| 工作目录 | `E:\ai软件\量化研究` |
| Git | 全局 `git` 不在 PATH；`.git` 目录存在但为空，未发现 `.git/HEAD`，无法确认 branch/status |
| Python | `Python 3.11.9` |
| Python 项目 | `pyproject.toml` 声明 `requires-python >=3.12`，当前解释器低于声明版本但测试可运行 |
| 桌面框架 | Python + PySide6 |
| 桌面启动入口 | `scripts/run_mission_control.py` |
| 桌面 App 入口 | `src/trading_system/mission_control/app.py` |
| 桌面主窗口 | `src/trading_system/mission_control/window.py` |
| 默认 Mission Control UI | `MissionControlPage` in `src/trading_system/mission_control/control_room.py` |
| 桌面数据源 | `MissionControlReader().snapshot()` |
| TypeScript monorepo | npm workspaces: `core`, `backend`, `stream-gateway`, `frontend` |
| Node/npm | 全局不可用；项目本地 `.tools/node-v20.20.2-win-x64` 可用，Node `v20.20.2` / npm `10.8.2` |
| React 前端入口 | `frontend/src/main.tsx`，直接渲染 `MissionControlShell` |
| 前端状态管理 | Zustand: `frontend/src/store/missionStore.ts` |
| Stream Gateway | `stream-gateway/src/StreamGateway.ts` |
| Event schema | `core/src/events.ts`, `core/src/validation.ts` |
| Backend pipeline | `backend/src/pipeline/DocumentaryEngine.ts` |
| 当前运行进程 | Mission Control PID `7880`; supervisor PID `27436`; strategy PID `14704` |

可用脚本摘要：

| 区域 | 脚本 |
| --- | --- |
| Root npm | `dev`, `dev:gateway`, `dev:backend`, `dev:frontend`, `build`, `typecheck` |
| Backend npm | `dev`, `build`, `start`, `typecheck`, `selftest:learning`, `selftest:council`, `selftest:bridge`, `replay:bridge` |
| Frontend npm | `dev`, `build`, `typecheck`, `preview` |
| Stream Gateway npm | `dev`, `build`, `start`, `typecheck` |
| Python | `python -m unittest discover -s tests`, `python scripts/run_mission_control.py`, `scripts/check_project_status.ps1` |

## 3. UI Implementation Status

### 3.1 Mounting

新 UI 已挂载为真实桌面默认界面：

- `scripts/run_mission_control.py` 将 `src` 加入 `sys.path` 后调用 `trading_system.mission_control.app.main()`
- `src/trading_system/mission_control/app.py` 创建 `QApplication`、加载 `MISSION_CONTROL_QSS`、打开 `MissionControlWindow`
- `src/trading_system/mission_control/window.py` 导入 `MissionControlPage`，并执行 `self.setCentralWidget(self.page)`
- offscreen smoke 输出 `MissionControlPage`

### 3.2 Visual Status

已观察截图：`reports/ui/mission_control_v4_ui_pass.png`

已存在的主要区域：

| 区域 | 组件 |
| --- | --- |
| 顶部状态栏 | `TopStatusBar` |
| AI交易员档案 | `AIProfilePanel` |
| 生命体征 | `VitalsGrid` |
| 当前持仓 | `PositionOverview` |
| 观察标的 | `WatchlistPanel` |
| AI自述 / 实时旁白 | `AISelfNarrativePanel` |
| 决策时间线 | `DecisionTimeline` |
| 市场感知 / 认知地图 | `MarketPerceptionMap` |
| 风险监控 | `RiskMonitorPanel` |
| 学习审计 / 今日成长 | `LearningAuditPanel` |
| 人格特征 / 行为质量 | `BehaviorQualityPanel` |
| 异常监控 | `ExceptionMonitorPanel` |
| 反事实摘要 | `CounterfactualPanel` |
| Multi-Agent Council 摘要 | `MultiAgentCouncilSummary` |
| 底部剧集回放 | `EpisodeTimeline` |

视觉判断：白蓝色未来控制室风格已基本成立，旧的纯工程状态窗口不再是默认视图。部分内容仍有文字截断、信息密度偏高、局部英文/中文混排和乱码风险，属于后续 UI/UX 优化项。

## 4. System Architecture Status

| 系统 | 状态 | 证据 |
| --- | --- | --- |
| Python Mission Control | CONNECTED | `MissionControlReader().snapshot()` -> `MissionControlViewModel` -> `MissionControlPage` |
| Python Dual Core sampling strategy | CONNECTED | PID `14704`; `runtime/strategy_runtime_state.json` 显示 `running`, `sampling_mode=true`, `simulated_trading=true` |
| V4 Event Bus | CONNECTED | `core/src/eventBus.ts` |
| V4 Event validation | CONNECTED | `core/src/validation.ts` |
| V4 Stream Gateway | PARTIALLY CONNECTED | 独立 gateway smoke `/health` 成功；端到端 smoke 不稳定 |
| V4 Backend pipeline | CONNECTED in TS monorepo | `DocumentaryEngine.ts` 发布 market/perception/mind/decision/council/learning/memory events |
| V4 React frontend | CONNECTED in TS monorepo | `MissionControlShell` + `connectMissionStream` + Zustand store |
| PySide UI 到 V4 WebSocket | MISSING | PySide6 桌面仍使用 Python snapshot，不直接订阅 V4 WebSocket |
| Multi-Agent Council | CONNECTED in TS monorepo | `backend/src/agents/` + selftest passed |
| ADR-0015 Stage 1 dry-run bridge | CONNECTED as audit only | selftest/replay passed; no OKX/Python Trade Engine calls |

## 5. Test Results

| Command | Result | Notes |
| --- | --- | --- |
| `git --version` | FAIL | 全局 `git` 不在 PATH |
| `git branch --show-current` | FAIL | 全局 `git` 不在 PATH |
| `git status --short` | FAIL | 全局 `git` 不在 PATH |
| Read `.git/HEAD` | FAIL | `.git` 目录存在但为空，无 `HEAD` |
| `python -m py_compile ...mission_control...` | PASS | 桌面 UI 相关 Python 文件编译通过 |
| `python -m unittest tests.test_mission_control` | PASS | 8 tests OK |
| `python -m unittest discover -s tests` | PASS | 65 tests OK；有 Dash/Starlette deprecation warnings |
| `python -m pytest --version` | FAIL | 当前 Python 环境未安装 `pytest` |
| `scripts/check_project_status.ps1` | PASS | Project Memory 齐全；git 不在 PATH |
| `.tools/node.../node.exe --version` | PASS | `v20.20.2` |
| `.tools/node.../npm.cmd --version` | PASS | `10.8.2` |
| `node --version` | FAIL | 全局 `node` 不在 PATH |
| `npm --version` | FAIL | 全局 `npm` 不在 PATH |
| `npm run typecheck` without temporary PATH | FAIL | npm script 内部找不到 `npm` / `node` |
| `npm run typecheck` with temporary local Node PATH | PASS | core/gateway/backend/frontend typecheck passed |
| `npm run selftest:council -w backend` with temporary PATH | PASS | Council self-test passed |
| `npm run selftest:learning -w backend` with temporary PATH | PASS | Shadow learning self-test passed |
| `npm run selftest:bridge -w backend` with temporary PATH | PASS | Bridge self-test passed |
| `npm run build` with temporary PATH | PASS | core/gateway/backend/frontend build passed |
| `npm run replay:bridge -w backend` with temporary PATH | PASS | 10,000 replay; veto bypass 0; OKX calls 0; Python Trade Engine calls 0 |
| `npm audit --audit-level=moderate` | FAIL | 2 vulnerabilities: 1 moderate, 1 high; force fix would install breaking Vite |
| `npm run lint` | FAIL | Missing script: `lint` |
| `npm test` | FAIL | Missing script: `test` |
| Stream Gateway smoke `/health` | PASS | `http://127.0.0.1:8787/health` returned 200 when gateway started cleanly |
| Backend dev startup smoke | PASS | backend process started and stayed running during short smoke |
| Frontend Vite smoke | PASS | `http://127.0.0.1:5173` returned 200 |
| Gateway + Backend e2e smoke on default port | PARTIAL / FAIL | `/replay` returned events, but gateway startup hit `EADDRINUSE`; likely leftover dev process |
| Gateway + Backend e2e smoke on temporary port | FAIL | `8877` was occupied by `KCliBaseService.exe`; replay returned protocol conflict; backend logged repeated `fetch failed` |
| PySide offscreen mount smoke | PASS | central widget is `MissionControlPage` |

测试事故记录：

- 临时端口 `8877` smoke 时，端口实际由非项目进程 `KCliBaseService.exe` 占用。
- 清理测试端口时误停该非项目进程；随后服务状态检查显示 `KCliBaseService` 已处于 `Running`，StartMode 为 `Auto`。
- 此事故不属于项目代码缺陷，但说明 smoke 测试脚本需要更严格的进程归属检查。

## 6. Runtime Flow Verification

| Step | Status | Evidence / Notes |
| --- | --- | --- |
| Market Tick | CONNECTED | `MarketFeedSimulator` -> `DocumentaryEngine` publishes `MARKET_TICK` |
| Perception Engine | CONNECTED | `PerceptionEngine.interpret()` -> `PERCEPTION_UPDATE` |
| Mind State Machine | CONNECTED | `MindStateService.transition()` -> `MIND_STATE_UPDATE` |
| Decision Engine | CONNECTED | `DecisionEngine.decide()` + `NarrativeEngine.narrate()` -> `DECISION_EVENT` |
| Multi-Agent Council | CONNECTED | `CouncilEngine.evaluate()` called after `DECISION_EVENT` |
| Agent Proposals | CONNECTED | `AGENT_PROPOSAL` events published |
| Agent Critiques | CONNECTED | `AGENT_CRITIQUE` events published |
| Conflict Scoring | CONNECTED | `COUNCIL_CONFLICT_UPDATE` event published |
| Voting | CONNECTED | `COUNCIL_VOTE` event published |
| RiskSentinel Veto | CONNECTED | `RISK_VETO` event published |
| ChiefArbiter Decision | CONNECTED | `ARBITER_DECISION` event published |
| Council Counterfactual | CONNECTED | Extra `COUNTERFACTUAL_EVENT` for council decision |
| Execution Candidate | CONNECTED / SHADOW | `EXECUTION_CANDIDATE` only if arbiter qualifies; validation forces `shadow_mode=true` |
| ADR-0015 Bridge | CONNECTED / AUDIT ONLY | `EXECUTION_INTENT` dry-run audit only |
| Outcome | CONNECTED | `OUTCOME_EVENT` |
| Counterfactual Evaluation | CONNECTED | Standard `COUNTERFACTUAL_EVENT` |
| Learning Loop Update | CONNECTED | `LEARNING_UPDATE`, `STRATEGY_VERSION_EVENT`, `PROMOTION_GATE_EVENT` |
| Memory Update | CONNECTED | `MEMORY_WRITE`, `AGENT_MEMORY_WRITE` |
| Event Bus | CONNECTED | `EventBus.publish()` validates and buffers |
| WebSocket Gateway | PARTIALLY CONNECTED | code supports `/ws`, `/events`, `/replay`, subscriptions; e2e smoke unstable on local ports |
| Frontend Store | CONNECTED in React V4 | `missionStore.ingest()` handles all major V4/V4.2 events |
| Mission Control UI Rendering | PARTIALLY CONNECTED | React UI consumes WebSocket; real desktop PySide UI consumes Python snapshot, not V4 store |

## 7. Data Binding Status

### REAL DATA

- 桌面顶部阶段、运行时长、在线状态：来自 `runtime/strategy_runtime_state.json` 和 events。
- 桌面持仓/标记价/OKX日涨跌：优先来自 OKX client live snapshot；失败时回退本地缓存/事件推断。
- 桌面风险、账户、异常：来自 `MissionControlReader` 对 live snapshot、events、runtime state 的聚合。
- 桌面学习审计：来自研究报告/Project Memory 相关文件聚合。
- React V4 store：真实消费 WebSocket gateway 的 V4 event stream。
- V4 backend：真实发布 `MARKET_TICK` 到 `PROMOTION_GATE_EVENT` 等事件。

### FALLBACK DATA

- PySide watchlist 在无持仓或无实时价格时回退 BTC/ETH 静态观察项和 `_fallback_wave()`。
- PySide market chart 在缺少价格点时使用 fallback 波形。
- PySide narrative / next action 在缺少字段时使用 `MissionControlViewModel.fallback()` 或默认说明。
- PySide counterfactual 是基于当前 snapshot 的解释性 fallback，不是直接来自 V4 `COUNTERFACTUAL_EVENT`。

### HARDCODED / STATIC DATA

- PySide AI codename fallback: `TraderAgent`。
- PySide role/personality/growth stage 有规则化文本和默认值。
- PySide Multi-Agent Council summary 主要检查 `backend/src/agents` 是否存在，并显示静态安全说明；不是实时 council stream。
- React TopStatusBar title 为 `Mission Control V4`，不是桌面中文标题。

### MISSING DATA

- PySide 桌面未直接订阅 V4 WebSocket。
- PySide 桌面未实时显示每个 internal agent proposal / critique / vote / arbiter decision 的完整细节。
- PySide 桌面未直接显示 ADR-0015 `EXECUTION_INTENT` audit stream。
- React V4 UI 与现有 Python Dual Core runtime 之间没有只读 adapter。

## 8. Defect Registry

### A. Blocking Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A-001 | HIGH | Repo state | `.git`, shell PATH | 无法确认 git branch/status；`.git` 目录为空且全局 git 不可用 | `git` 命令失败；`.git/HEAD` missing | 安装/加入 Git PATH；确认仓库元数据是否损坏 | true |
| A-002 | HIGH | E2E runtime | `backend` + `stream-gateway` | TypeScript V4 端到端 smoke 在本机端口环境下不稳定 | default port hit `EADDRINUSE`; temporary port hit protocol conflict/fetch failed | 建立固定 smoke 脚本，自动选择空闲端口并校验进程归属 | true |

### B. Major Functional Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B-001 | HIGH | Data flow | PySide Mission Control | 真实桌面 UI 未接入 V4 WebSocket/Zustand event stream | `MissionControlWindow` uses `MissionControlReader`; no WebSocket client in PySide UI | 增加只读 V4 stream adapter，不连接执行层 | true |
| B-002 | HIGH | Product integration | Python runtime vs TS V4 | V4/V4.1/V4.2 是独立 monorepo，尚未与 Python Dual Core runtime 做统一事件桥接 | V4 backend uses simulator; Python strategy writes local events/json | 建立只读 Python->V4 event adapter ADR | true |
| B-003 | MEDIUM | Runtime env | Node/npm PATH | 全局 node/npm 不可用，npm 脚本需临时 PATH 才能运行 | direct `node/npm` failed | 提供 `scripts/use_local_node.ps1` 或记录固定启动方式 | true |

### C. UI / UX Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C-001 | MEDIUM | Desktop UI | `control_room.py` screenshot | 部分卡片文字截断，右侧内容密度偏高 | screenshot shows truncated learning/version text | 后续做 responsive text/scroll refinement | true |
| C-002 | MEDIUM | Desktop UI | `window.py`, screenshot | 中文标题在 `window.py` 文本有 mojibake 表象，但截图标题正常 | `setWindowTitle("Mission Control | AI浜...")`; screenshot title normal | 统一文件编码/字符串，避免窗口标题乱码 | true |
| C-003 | LOW | React UI | `frontend/src/components/top/TopStatusBar.tsx` | React UI 标题仍是英文 `Mission Control V4`，与桌面中文目标不完全一致 | static scan | 后续 i18n / 中文文案统一 | true |

### D. Data Binding Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D-001 | HIGH | Council UI | `view_model.py::_council_view` | PySide council 摘要是存在性/静态说明，不是实时事件 | `_council_view()` only checks `backend/src/agents` exists | 接入只读 council event replay/stream | true |
| D-002 | MEDIUM | Counterfactual UI | `view_model.py::_counterfactual` | PySide counterfactual 为本地解释，不是 V4 counterfactual event | static scan | 区分 Python local explanation 与 V4 counterfactual stream | true |
| D-003 | MEDIUM | Market chart | `view_model.py::_market_view` | 缺价格点时使用 fallback wave，可能被误认为真实行情 | `chart_is_fallback` exists but UI提示有限 | 明确显示“模拟/回退图形”标签 | true |

### E. Architecture Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E-001 | HIGH | Architecture | Python + TS dual tracks | 两套 Mission Control 观察层并存：PySide 真实桌面、React V4 独立 OS | both stacks present, not unified | 明确架构边界，定义只读桥接层 | true |
| E-002 | MEDIUM | Event validation | `core/src/validation.ts` | 部分事件只做浅层 payload 校验 | e.g. `RISK_VETO` only checks `vetoed` boolean | 补齐 JSON schema / stricter validation | true |
| E-003 | MEDIUM | Dev process | npm dev smoke | dev 启动脚本不做端口占用检测，易遗留子进程 | `EADDRINUSE`, orphan child cleanup | 增加 smoke runner 和 cleanup trap | true |

### F. Safety / Risk Defects

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-001 | LOW | Stage 1 bridge | `CouncilExecutionBridge.ts` | 代码安全字段良好，但 Stage 1 dry-run bridge 一旦手动启用仍需操作审计 | selftest/replay pass | 增加 kill-switch drill 和 operator checklist | true |
| F-002 | MEDIUM | Test safety | Smoke cleanup | 临时端口测试误停非项目服务，说明清理规则不够安全 | `KCliBaseService` incident | 后续 smoke 脚本只杀已记录 PID 树且校验 CommandLine | true |
| F-003 | LOW | Production scripts | `scripts/run_okx_production_autotrader.py` | Production 脚本存在，但有显式确认 gate | static scan | 保持人工批准与环境 gate；后续加入只读验收检查 | true |

### G. Testing Gaps

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G-001 | HIGH | JS tests | root/package | 无统一 `npm test` | missing script | 增加 vitest/jest 或集中 selftest script | true |
| G-002 | MEDIUM | Lint | root/package | 无 `npm run lint` | missing script | 增加 ESLint/TS lint | true |
| G-003 | MEDIUM | Python dev deps | environment | `pytest` 未安装 | `No module named pytest` | 安装 dev extras 或改文档用 unittest | true |
| G-004 | MEDIUM | Desktop UI visual regression | reports/ui | 有截图但无自动像素/布局回归测试 | screenshot exists only | 增加 offscreen screenshot + image diff smoke | true |
| G-005 | MEDIUM | Frontend store tests | `frontend/src/store` | 未发现 frontend store 单测 | static inventory | 增加 store ingest tests | true |

### H. Security / Vulnerability Notes

| ID | Severity | Area | File / Module | Description | Evidence | Suggested Future Fix | do_not_fix_now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H-001 | HIGH | Dependencies | `vite/esbuild` | `npm audit` reports 2 vulnerabilities, including high | `npm audit --audit-level=moderate` failed | 升级 Vite/esbuild；先评估 breaking changes | true |
| H-002 | MEDIUM | WebSocket | `StreamGateway.ts` | 有 backpressure limit，但无 auth/rate limit | static scan | 增加本机绑定/认证/rate limit 策略 | true |
| H-003 | LOW | HTTP ingestion | `StreamGateway.ts` | `/events` 接受无认证 HTTP POST | static scan | 生产前加 token/signature 或仅绑定 localhost | true |

## 9. Safety Rule Status

| Rule | Status | Evidence |
| --- | --- | --- |
| 1. No individual agent can execute trades | ENFORCED | Agents only return proposals; `ExecutionValidationLayer` only emits shadow candidate |
| 2. No council decision can bypass RiskSentinel | ENFORCED | `CouncilEngine.evaluateRiskVeto`; missing sentinel vetoes |
| 3. No learning update can directly modify live execution | ENFORCED | `StrategyVersionPayload.executionApproved=false`; promotion gate blocked in selftest |
| 4. No execution_candidate can be true if risk_vetoed=true | ENFORCED | `validateArbiterDecision` rejects this |
| 5. High internal conflict falls back to WAIT | ENFORCED | `ArbitrationEngine` high conflict rule; selftest passed |
| 6. Low consensus falls back to WAIT or OBSERVE | ENFORCED | `ArbitrationEngine` low consensus rule; selftest passed |
| 7. Failed RiskSentinel triggers RISK_OFF or SAFE_MODE | PARTIALLY ENFORCED | Agent runtime fallback uses `SAFE_MODE` error + `REDUCE_RISK`; not directly a MindState `RISK_OFF` transition |
| 8. Failed ChiefArbiter falls back to WAIT | ENFORCED | `ArbitrationEngine` catch block returns WAIT |
| 9. Event validation rejects malformed events safely | PARTIALLY ENFORCED | `EventBus` converts invalid to `UNKNOWN_EVENT`; `EventPublisher` throws on invalid local publish |
| 10. Default mode is SHADOW | ENFORCED | `EXECUTION_CANDIDATE.shadow_mode=true`; bridge disabled/dry-run only; replay OKX calls 0 |

## 10. Acceptance Decision

Decision: `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`

原因：

- 桌面 Mission Control 可以启动，默认 central widget 已是 `MissionControlPage`。
- 新白蓝色 UI 已可见，并覆盖核心视觉区域。
- Python 侧单测和全量 unittest 通过。
- TypeScript 侧 typecheck/build/selftests/replay 在临时 PATH 下通过。
- 但完整实时系统不能标为 alpha：PySide 桌面并未直接消费 V4 WebSocket stream，V4 端到端 smoke 在本机端口/协议环境中不稳定，依赖审计仍有漏洞，git 状态也无法验收。

## 11. Recommended Next Work Session

优先级建议：

1. 建立安全的 smoke runner：自动找空闲端口，记录 PID 树，只清理自己启动的进程。
2. 修复 git / repo metadata：让 `git status` 能用于验收。
3. 固化本地 Node PATH：增加 `scripts/use_local_node.ps1` 或文档化固定命令。
4. 为 PySide Mission Control 增加只读 V4 event adapter 设计方案，先 ADR，不接执行层。
5. 补齐 `npm test` / `npm run lint`。
6. 处理 Vite/esbuild audit，先评估 breaking change。
7. 做 UI 第二轮视觉细节：右侧文本截断、中文标题编码、fallback 图表标签。

## 12. Suggested Git Commit / Tag

不建议立即打正式 release tag，因为 git 状态不可验收且 V4 e2e smoke 不稳定。

如果后续 git 恢复可用，建议 commit message：

```text
chore: record afternoon Mission Control V4 acceptance report
```

建议临时 tag：

```text
acceptance/2026-06-28-visual-review
```

该 tag 只能表示视觉验收候选，不表示 alpha 或 production ready。
