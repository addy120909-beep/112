# Architecture Blueprint

本文件是 Mission Control / AI Trading Research Platform 的核心技术蓝图。任何新 AI、Agent 或开发者必须在做架构、模块、策略、UI、数据库、Agent 边界相关工作前阅读本文件。

如果新功能违反本架构，不得直接开发；必须先提出架构修改方案，等待人工批准。

## V4.2 Multi-Agent Strategy Council Addendum

AI Trader Documentary OS V4.2 adds a shadow-only internal council layer to the independent TypeScript Documentary OS.

```mermaid
flowchart LR
  Market["Market Tick"] --> Perception["Perception Engine"]
  Perception --> Mind["Mind State Machine"]
  Mind --> Decision["Existing Decision Engine"]
  Decision --> Council["Multi-Agent Council"]
  Council --> Proposals["Agent Proposals"]
  Proposals --> Critiques["Agent Critiques"]
  Critiques --> Conflict["Conflict Scorer"]
  Conflict --> Vote["Voting Engine"]
  Vote --> Veto["RiskSentinel Veto"]
  Veto --> Arbiter["ChiefArbiter / Arbitration Engine"]
  Arbiter --> Candidate["Blocked Shadow Execution Candidate"]
  Arbiter --> Counterfactual["Counterfactual Engine"]
  Counterfactual --> Learning["Agent Learning Update"]
  Learning --> Memory["Agent Memory Store"]
  Memory --> Bus["Event Bus"]
  Bus --> Gateway["WebSocket Gateway"]
  Gateway --> UI["React Documentary UI"]
```

Architecture boundaries:
- The council consumes immutable snapshots from market, perception, and mind state.
- Agents return structured proposal / critique outputs; they cannot mutate state or write events directly.
- CouncilEngine is the only coordinator for proposals, critiques, conflict, vote, veto, arbiter decision, agent memory, and agent learning.
- `ExecutionValidationLayer` converts any execution candidate into a blocked shadow event.
- V4.2 must not import or call existing Python OKX order execution paths.
- Any future bridge from V4.2 to execution requires a new ADR and explicit human approval.

## 第一章：系统定位

本项目不是单一交易机器人，也不是普通量化交易软件。

本项目是一个长期运行的 AI Trading Research Platform，目标是构建一个可解释、可审计、可持续进化的 AI 交易研究系统。交易只是平台能力之一，研究、学习、风控、解释、审计和交接同等重要。

系统采用四层架构：

- Agent：承担研究、执行、风控、优化、协调等职责边界。
- Event：所有关键动作必须事件化，可追溯、可解释、可审计。
- Service：封装外部 API、运行服务、通知、日志、UI 读取和策略执行能力。
- Memory：保存项目长期记忆、交易记忆、研究记忆、运行状态和知识库。

核心原则：

- Mission Control 是 AI 的观察、解释、监控、审计、风险与研究进化中心。
- Agent 不能越权。
- AI 决策必须解释 WHY / EVIDENCE / CONFIDENCE / RISK / NEXT ACTION。
- 自动优化只能进入 shadow / pending approval，不能直接改策略或实盘。
- 实盘永远需要人工批准。

## 第二章：整体架构图

```mermaid
flowchart TB
    subgraph External["外部系统"]
        OKXAPI["OKX API<br/>REST Private/Public"]
        OKXWS["OKX WebSocket<br/>Market Stream"]
    end

    subgraph Services["Service Layer"]
        ExecutionEngine["Execution Engine<br/>OKXClient / order APIs"]
        StrategyEngine["Strategy Engine<br/>Dual Core V3.1 / future strategies"]
        TradeEngine["Trade Engine<br/>strict execution gate"]
        SamplingEngine["Sampling Engine<br/>high recall samples"]
        ShadowTradeEngine["Shadow Trade Engine<br/>record only"]
        DatasetBuilder["Dataset Builder<br/>training rows"]
        RiskEngine["Risk Engine<br/>risk checks / soft stop / exposure"]
        LearningEngine["Learning Engine<br/>research scoring / pattern mining"]
        BacktestEngine["Backtest Engine<br/>historical simulation / stress test"]
        NotificationService["Notification Service<br/>local logs / future alerts"]
        LoggingSystem["Logging System<br/>events.jsonl / csv / runtime logs"]
    end

    subgraph Agents["Agent Layer"]
        ManagerAgent["Manager Agent<br/>coordination / Mission state"]
        ResearchAgent["Research Agent<br/>research only"]
        TraderAgent["Trader Agent<br/>execution only"]
        RiskAgent["Risk Agent<br/>risk only"]
        OptimizerAgent["Optimizer Agent<br/>suggest optimization only"]
    end

    subgraph Memory["Memory Layer"]
        ProjectMemory["Project Memory<br/>project_memory/*.md"]
        KnowledgeBase["Knowledge Base<br/>knowledge/ + reports / research findings / prompts"]
        Database["Database<br/>SQLite trade/research/snapshot"]
        RuntimeState["Runtime State<br/>runtime/*.json"]
        PromptLibrary["Prompt Library<br/>project_memory/PROMPTS.md"]
    end

    subgraph UI["Observation Layer"]
        MissionControl["Mission Control<br/>PySide6 AI observation terminal"]
        Dashboard["FastAPI / Dash Dashboard<br/>REST + WebSocket"]
    end

    OKXAPI --> ExecutionEngine
    OKXWS --> StrategyEngine
    OKXWS --> MissionControl

    ExecutionEngine --> TraderAgent
    StrategyEngine --> SamplingEngine
    StrategyEngine --> TradeEngine
    SamplingEngine --> ShadowTradeEngine
    ShadowTradeEngine --> DatasetBuilder
    TradeEngine --> TraderAgent
    RiskEngine --> RiskAgent
    LearningEngine --> ResearchAgent
    BacktestEngine --> OptimizerAgent

    TraderAgent --> LoggingSystem
    TraderAgent --> Database
    TraderAgent --> RuntimeState
    RiskAgent --> LoggingSystem
    ResearchAgent --> Database
    ResearchAgent --> KnowledgeBase
    OptimizerAgent --> KnowledgeBase
    OptimizerAgent --> RuntimeState
    ManagerAgent --> MissionControl

    LoggingSystem --> MissionControl
    Database --> MissionControl
    RuntimeState --> MissionControl
    KnowledgeBase --> MissionControl
    ProjectMemory --> ManagerAgent
    PromptLibrary --> ResearchAgent
    PromptLibrary --> OptimizerAgent

    ExecutionEngine --> Dashboard
    LoggingSystem --> Dashboard
    RuntimeState --> Dashboard
    NotificationService --> MissionControl
```

数据流：

- OKX REST / WebSocket 进入 Execution Engine、Strategy Engine 和 Mission Control 只读快照。
- Strategy Engine 产生候选信号。
- Risk Engine 审核风险。
- Trader Agent 只在模拟盘或人工批准实盘条件下执行。
- Logging System、Database、Runtime State 保存事件、交易和状态。
- Research / Learning / Backtest 读取历史数据与交易记忆，产生研究结论和优化建议。
- Mission Control 只读聚合状态，解释 AI 当前正在做什么。

事件流：

- 服务与 Agent 发布事件到 Logging System。
- Mission Control、Research Agent、Risk Agent、Manager Agent 订阅或读取事件。
- 事件必须保留时间、来源、动作、原因、风险和相关数据。

控制流：

- 人工批准权高于所有自动化。
- Manager Agent 协调状态，不直接交易。
- Risk Agent 可以阻止新开仓或提示停止。
- Optimizer Agent 只能生成 shadow / pending approval。
- Trader Agent 只执行已批准策略和风险通过的动作。

## 第三章：Agent 架构

### Manager Agent

职责：

- 协调系统状态。
- 聚合 Agent 输出。
- 驱动 Mission Control 的可解释视图。
- 生成当前 AI 状态、目标、风险、下一步。

输入：

- Project Memory。
- Runtime State。
- events.jsonl。
- TradeMemory。
- Research reports。
- Risk summaries。

输出：

- Mission Control Snapshot。
- AI Brain 展示内容。
- Handoff / 当前状态建议。

生命周期：

- 随 Mission Control 或后台协调服务运行。
- 只读聚合，不直接修改策略。

依赖：

- Mission Control Reader。
- Logging System。
- Project Memory。
- Database。

不能做什么：

- 不能直接交易。
- 不能修改策略参数。
- 不能绕过 Risk Agent。

可以调用：

- Mission Control。
- Memory System。
- Logging System。
- Knowledge Base。

禁止调用：

- 下单接口。
- 实盘切换接口。
- Optimizer 参数写回接口。

### Research Agent

职责：

- 研究交易样本。
- 采集 OKX 历史记录。
- 标准化研究交易。
- 输出研究报告和策略建议。

输入：

- OKX 历史订单、成交、账单、持仓、资金费率、清算数据。
- trade_memory.db。
- market_snapshot.db。
- reports。
- events.jsonl。

输出：

- Research reports。
- research_trades。
- strategy_suggestions，默认 pending_approval。
- Research score。

生命周期：

- 可定时运行。
- 可由人工触发。
- 不常驻交易循环。

依赖：

- ResearchDatabase。
- OKXHistoryCollector。
- AIResearcher。
- ResearchScorer。
- Knowledge Base。

不能做什么：

- 永不交易。
- 不得下单。
- 不得修改策略参数。
- 不得部署策略。

可以调用：

- `trading_system.research.*`
- `trading_system.execution.OKXClient` 的只读历史接口。
- Database 研究表。
- Reports / Knowledge Base。

禁止调用：

- 下单、撤单、设置杠杆、切换实盘相关接口。
- Strategy Engine 写接口。

### Trader Agent

职责：

- 执行已批准策略。
- 管理模拟盘订单、持仓和退出。
- 写入交易记忆和执行事件。

输入：

- Strategy Engine 信号。
- Risk Agent 审核结果。
- OKX 行情、订单簿、账户、持仓。
- 已批准参数。

输出：

- Orders / fills / signals。
- position heartbeat。
- trade_memory。
- runtime state。
- execution events。

生命周期：

- 策略运行期间常驻。
- 可由 supervisor 管理。
- 出现异常时 degraded / stop。

依赖：

- Strategy Engine。
- Execution Engine。
- Risk Engine。
- TradeJournal。
- TradeMemory。

不能做什么：

- 永不学习。
- 不得生成优化结论。
- 不得自改参数。
- 不得自行切实盘。

可以调用：

- Execution Engine 的已批准执行接口。
- Risk Engine 检查接口。
- Logging System。
- TradeMemory。

禁止调用：

- Learning Engine 参数优化写入。
- Project Memory 修改。
- 实盘切换逻辑，除非人工批准且 Production 安全闸满足。

### Risk Agent

职责：

- 审核风险。
- 监控杠杆、爆仓距离、组合止损、连续亏损、API 异常。
- 阻止不合格新开仓。
- 给 Mission Control 提供风险解释。

输入：

- 当前持仓。
- 账户权益。
- 价格与波动。
- strategy runtime。
- TradeMemory 统计。
- API / WebSocket 异常。

输出：

- RiskAlert。
- risk score。
- soft stop / freeze suggestion。
- position risk summary。

生命周期：

- 随策略循环或 Mission Control 刷新持续运行。

依赖：

- Risk Engine。
- Execution Engine 只读账户/持仓。
- TradeMemory。
- Logging System。

不能做什么：

- 永不优化。
- 不得修改策略参数。
- 不得绕过人工批准。

可以调用：

- Risk Engine。
- read-only OKX positions/account。
- Logging System。

禁止调用：

- Optimizer 写回。
- 下单接口，除非未来明确设计 reduce-only emergency executor 并经人工批准。

### Optimizer Agent

职责：

- 运行回测。
- 评估参数候选。
- 提出优化建议。
- 写入 shadow 参数和 pending approval 建议。

输入：

- Backtest results。
- Research reports。
- TradeMemory。
- Market snapshots。
- Historical OHLCV / funding。

输出：

- shadow params。
- optimization reports。
- StrategySuggested event。
- pending approval suggestion。

生命周期：

- 离线或低频运行。
- 不进入交易执行循环。

依赖：

- Backtest Engine。
- Learning Engine。
- Knowledge Base。
- Project Memory。

不能做什么：

- 永不直接修改策略。
- 不得自动部署新版本。
- 不得直接切换参数到 Trader Agent。

可以调用：

- Backtest Engine。
- Research outputs。
- Shadow state writer。
- Reports。

禁止调用：

- Execution Engine 下单接口。
- Trader Agent runtime 参数热更新接口，除非人工批准且架构已有审批通道。

## 第四章：核心模块

### Strategy Engine

职责：

- 生成策略候选信号。
- 当前主线是 BTC/ETH Dual Core V3.1。
- 维护策略状态、信号阈值、持仓逻辑和退出逻辑。

输入：

- OKX 行情。
- 历史 K 线。
- funding。
- 已批准参数。
- Risk Engine 反馈。

输出：

- SignalGenerated。
- strategy runtime state。
- managed trade state。

依赖：

- Execution Engine 只读行情。
- Risk Engine。
- TradeMemory。
- Logging System。

异常处理：

- API 异常进入 degraded。
- 数据不足时等待，不开仓。
- 风险检查失败时冻结新开仓。

### Trade / Sampling / Shadow / Dataset Engines

职责：

- Trade Engine：严格执行层，只判断候选是否允许进入真实模拟盘执行路径，不负责提高样本数量。
- Sampling Engine：高召回采样层，发现 near-miss、borderline、趋势启动但未确认样本，并维护每日最小采样预算。
- Shadow Trade Engine：影子交易层，只记录 shadow sample / shadow trend，写入审计日志，永不调用交易所下单接口。
- Dataset Builder：训练数据构建层，把 shadow sample 和 trade sample 统一输出为训练数据行。

输入：

- Engle-Granger p-value 转换后的 `cointegration_score`。
- zscore、entry_z、spread、volatility、ADX、volume ratio、EMA slope。
- 趋势检测与确认状态。
- Trade Engine 的严格阻断原因。

输出：

- `shadow_trade_sample_recorded` / `trade_sample_recorded` 事件。
- `策略交易日志/shadow_samples.jsonl`。
- `策略交易日志/training_dataset.csv`。
- `runtime/dual_core_sampling_budget.json`。

依赖：

- `src/trading_system/live/sampling_architecture.py`
- `TradeJournal`
- Dual Core V3.1 策略循环。

异常处理：

- shadow sample 必须写 `execution_allowed=false`。
- future return 可先为空，但 Dataset Builder 必须标记 `pending_future_return_fill`。
- Sampling Engine 不得绕过 Risk Engine 或 Trade Engine 执行交易。
- p-value 不得再作为 `p_value < 0.05` 的单一交易开关，必须先转换为连续 `cointegration_score`。

### Execution Engine

职责：

- 封装 OKX REST API。
- 处理签名、模拟盘头、重试、错误封装。
- 提供只读和执行接口。

输入：

- OKX credentials。
- order request。
- account / market request。

输出：

- account snapshot。
- positions。
- fills / orders。
- execution result。

依赖：

- `trading_system.execution.okx_client.OKXClient`
- OKX REST API。

异常处理：

- HTTP / network error 封装为 OKXAPIError。
- 失败事件写入 Logging System。
- 执行失败不得静默吞掉。

### Learning Engine

职责：

- 分析交易样本。
- 识别盈利/亏损模式。
- 生成研究结论。

输入：

- research_trades。
- market_snapshots。
- trade_memory。
- reports。

输出：

- learning summary。
- research reports。
- StrategySuggested draft。

依赖：

- ResearchDatabase。
- AIResearcher。
- ResearchScorer。
- Knowledge Base。

异常处理：

- 样本不足时输出“不足以判断”。
- 数据不可追溯时禁止生成实盘建议。

### Risk Engine

职责：

- 管理风险规则。
- 计算爆仓距离、VaR/CVaR、连续亏损、日内风险预算、杠杆建议。
- 统一给 Trader Agent 和 Mission Control 提供风险判断。

输入：

- account。
- positions。
- price。
- TradeMemory stats。
- runtime errors。

输出：

- RiskAlert。
- risk score。
- allow / block decision。
- risk explanation。

依赖：

- Execution Engine 只读快照。
- TradeMemory。
- Runtime State。

异常处理：

- 风险数据缺失时默认保守。
- 无法确认安全时禁止新开仓。

### Backtest Engine

职责：

- 历史回测。
- 参数评估。
- 压力测试。
- 为 Optimizer 提供证据。

输入：

- historical OHLCV。
- funding history。
- strategy params。
- cost model。

输出：

- backtest report。
- metrics。
- equity curve。
- candidate params。

依赖：

- `trading_system.backtest.*`
- `scripts/run_dual_core_backtest_1m_v3.py`
- reports。

异常处理：

- 数据缺口必须记录。
- 回测区间必须写明。
- 不能把回测结果直接当作实盘批准。

### Mission Control

职责：

- AI 观察中心。
- AI 解释中心。
- AI 监控、审计、风险与研究进化中心。

输入：

- events.jsonl。
- trade_memory.db。
- runtime state。
- research reports。
- OKX read-only live snapshot。
- Project Memory。

输出：

- MissionControlSnapshot。
- AI Brain。
- Account / Risk / Exception / Learning panels。
- Handoff context。

依赖：

- `trading_system.mission_control.*`
- Execution Engine 只读接口。
- Database。
- Logging System。

异常处理：

- 读取失败显示异常，不隐藏。
- API 异常时使用缓存和本地事件降级。
- 不提供人工交易入口。

### Memory System

职责：

- 保存长期项目记忆。
- 保存交易和研究记忆。
- 支持新 AI 快速恢复上下文。

输入：

- development updates。
- session summaries。
- trade records。
- research results。
- runtime state。

输出：

- README / CURRENT_STATUS / NEXT_TASK / CHANGELOG / HANDOFF。
- trade_memory。
- research memory。
- knowledge docs。

依赖：

- `project_memory/`
- SQLite。
- runtime JSON。

异常处理：

- 文档未更新则开发未完成。
- 文档与代码冲突时停止并修正文档。

### Knowledge Base

职责：

- 存放统一概念、术语、指标、Agent 知识、模块知识、研究报告、回测报告、策略建议和经验结论。
- 为 Research / Optimizer / Manager 提供长期知识。
- 为 Agent 开发、Prompt 编写和新概念开发提供唯一可信知识来源。

输入：

- reports。
- research_reports。
- session summaries。
- prompts。
- knowledge documents。

输出：

- unified definitions。
- strategy suggestions。
- explanations。
- learning audit。
- prompt references。

依赖：

- `knowledge/`
- `reports/`
- `策略交易日志/research_reports/`
- `project_memory/`

异常处理：

- 不可追溯报告不能用于实盘建议。
- Knowledge Base 与 Constitution 冲突时，以 Constitution 为准并停止开发。
- 同一概念出现多个版本时，必须先整理知识文档。

### Prompt Library

职责：

- 保存可复用 prompt。
- 规范新 AI 和 Agent 的工作方式。

输入：

- approved prompts。
- constitution constraints。
- agent templates。

输出：

- new session prompt。
- development close prompt。
- strategy safety prompt。

依赖：

- `project_memory/PROMPTS.md`
- `CONSTITUTION.md`

异常处理：

- prompt 不得覆盖 Constitution。

### Notification

职责：

- 发送关键状态、异常、风险、执行提示。
- 当前以本地日志和 UI 提示为主，未来可接 Telegram / email / desktop notification。

输入：

- RiskAlert。
- Execution error。
- MissionUpdated。
- system health。

输出：

- local notification。
- notification log。
- future external alert。

依赖：

- Logging System / future notification module. The removed legacy desktop services namespace must not be used.
- Logging System。

异常处理：

- 通知失败必须写日志。
- 通知失败不得影响风控执行。

### Logger

职责：

- 记录事件、订单、信号、异常、运行状态。
- 提供审计链路。

输入：

- Agent events。
- engine events。
- exceptions。
- state updates。

输出：

- `events.jsonl`
- orders / fills / signals CSV。
- runtime logs。

依赖：

- `TradeJournal`
- `JsonlExecutionLogger`
- filesystem。

异常处理：

- 写入失败必须显示异常。
- 关键交易事件不得只存在内存中。

## 第五章：数据流

```mermaid
sequenceDiagram
    participant OKX as OKX API / WebSocket
    participant SE as Strategy Engine
    participant RA as Risk Agent / Risk Engine
    participant TA as Trader Agent
    participant EX as Execution Engine
    participant LOG as Logging System
    participant DB as Database / Memory
    participant LE as Learning Engine
    participant OPT as Optimizer Agent
    participant MC as Mission Control
    participant PM as Project Memory

    OKX->>SE: MarketUpdated(price, candles, funding)
    SE->>SE: AI analysis / signal evaluation
    SE->>LOG: StrategyObserved / BrainLog
    SE->>RA: SignalGenerated(candidate)
    RA->>RA: risk review
    alt risk approved
        RA->>TA: RiskApproved(signal)
        TA->>EX: execute approved order
        EX->>OKX: REST order / account call
        OKX-->>EX: order result / fills
        EX-->>TA: execution result
        TA->>LOG: OrderFilled / PositionHeartbeat
        TA->>DB: update TradeMemory
    else risk blocked
        RA->>LOG: RiskAlert(block reason)
        RA->>MC: risk explanation
    end
    LOG->>MC: event stream
    DB->>MC: trade / research memory
    DB->>LE: historical trades / snapshots
    LE->>LOG: LearningCompleted
    LE->>DB: research results
    LE->>OPT: evidence for optimization
    OPT->>DB: StrategySuggested(pending approval)
    OPT->>PM: document suggestion summary
    MC->>PM: current status / handoff updates
```

步骤说明：

1. 行情进入：OKX REST / WebSocket 提供价格、K 线、资金费率、订单簿。
2. AI 分析：Strategy Engine 分析市场结构和策略条件。
3. 信号产生：Strategy Engine 输出候选 SignalGenerated。
4. 采样分层：Sampling Engine 记录 near-miss / borderline / 未确认趋势样本。
5. 影子记录：Shadow Trade Engine 写入 shadow samples，绝不下单。
6. 数据集构建：Dataset Builder 输出统一训练 features / labels。
7. 严格执行：Trade Engine 只允许高置信号进入 Risk Agent / Trader Agent。
8. 风控审核：Risk Agent / Risk Engine 决定 allow / block。
9. 执行交易：Trader Agent 调用 Execution Engine，默认模拟盘。
10. 记录日志：Logging System 写事件、订单、异常和持仓心跳。
11. 学习分析：Learning Engine 读取交易与市场快照，生成研究结果。
12. 优化建议：Optimizer Agent 只生成 shadow / pending approval。
13. 更新 Memory：Project Memory 记录长期状态和交接。
14. Mission Control 显示：只读聚合 AI 状态、风险、解释和学习成果。

## 第六章：目录结构

```text
E:\ai软件\量化研究
├─ CONSTITUTION.md
├─ HANDOFF.md
├─ CHANGELOG.md
├─ pyproject.toml
├─ .env / .env.example / .env.production.example
├─ project_memory/
├─ src/trading_system/
│  ├─ mission_control/
│  ├─ desktop/
│  ├─ dashboard/
│  ├─ execution/
│  ├─ live/
│  ├─ shared/
│  ├─ research/
│  └─ backtest/
├─ scripts/
├─ tests/
├─ runtime/
├─ data/
├─ reports/
├─ logs/
└─ 策略交易日志/
```

目录说明：

- `CONSTITUTION.md`：最高规则。维护者：人工 + Manager Agent 辅助。
- `HANDOFF.md`：根目录交接入口。维护者：每次开发结束的当前 Agent。
- `project_memory/`：永久项目记忆。放愿景、架构、状态、下一步、决策、规则、API、Agent、Prompt、会话总结。维护者：所有开发会话必须维护。
- `knowledge/`：项目知识库。放市场、交易所、策略、风险、AI、Agent、Mission Control、数据库、回测、统计、部署等概念知识。维护者：所有 Agent 和 Prompt 作者。
- `src/trading_system/mission_control/`：当前主 UI。维护者：Manager Agent / UI 开发者。只读观察，不交易。
- `src/trading_system/desktop/`：兼容命名空间。旧桌面交易可视化终端已删除；旧入口只允许转发到新版 Mission Control。
- `src/trading_system/dashboard/`：FastAPI / Dash 本地后端与 Web dashboard。维护者：服务层开发者。
- `src/trading_system/execution/`：OKX API 封装。维护者：Execution Engine 开发者。高风险模块。
- `src/trading_system/live/`：交易记忆、日志、表现分析、市场特征。维护者：Trader / Risk / Learning 相关开发者。
- `src/trading_system/shared/`：非 UI 共享数据结构。维护者：对应模块开发者；不得放置界面或执行入口。
- `src/trading_system/research/`：研究数据库、采集、评分、研究员。维护者：Research Agent 开发者。
- `src/trading_system/backtest/`：回测框架、策略、优化。维护者：Optimizer / Backtest 开发者。
- `scripts/`：运行入口、采集、回测、检查脚本。维护者：对应模块开发者。
- `tests/`：测试。维护者：每个改动的作者。
- `runtime/`：运行态 JSON。维护者：运行服务自动写入，开发者不得手工伪造状态。
- `data/`：历史数据缓存。维护者：Research / Backtest。
- `reports/`：回测、压力测试、分析报告。维护者：Research / Optimizer。
- `logs/`：执行验证、桌面终端等日志。维护者：Logger / services。
- `策略交易日志/`：主交易日志、TradeMemory、events、research_reports。维护者：Trader / Logger / Research。

## 第七章：数据库设计

### trade_memory

位置：`策略交易日志/trade_memory.db`

主要表：

- `trades`：交易主记忆。
- `raw_okx_records`：OKX 原始历史数据。
- `research_trades`：标准化研究交易。
- `okx_collection_runs`：采集任务记录。
- `strategy_suggestions`：待审批策略建议。

`trades` 主要字段：

- `trade_id`
- `opened_at`
- `closed_at`
- `symbol`
- `direction`
- `leverage`
- `entry_price`
- `exit_price`
- `stop_loss_price`
- `take_profit_price`
- `signal_source`
- `ema` / `ema20` / `ema60`
- `rsi`
- `atr`
- `funding_rate`
- `oi_change`
- `holding_seconds`
- `max_unrealized_profit`
- `max_unrealized_loss`
- `final_pnl`
- `status`
- `raw_json`

更新频率：

- 开仓、持仓更新、平仓时更新。
- Mission Control 读取时使用缓存。

### market_snapshot

位置：`策略交易日志/market_snapshot.db`

主要表：

- `market_snapshots`

用途：

- 保存交易附近的市场环境。
- 为 Research Agent 复盘胜负样本提供上下文。

主要字段：

- `snapshot_id`
- `trade_id`
- `snapshot_at`
- `symbol`
- `btc_price`
- `eth_price`
- `volume`
- `ema20` / `ema60` / `ema120`
- `rsi`
- `macd`
- `atr`
- `funding_rate`
- `open_interest`
- `liquidation_value`
- `volatility`
- `session_name`
- `macro_events_json`
- `news_events_json`
- `raw_json`

更新频率：

- 交易相关采样时写入。
- 后续可扩展为定期市场快照。

### research

位置：通常复用 `trade_memory.db` 中 research 表，也可未来拆为独立 `research.db`。

表：

- `raw_okx_records`
- `research_trades`
- `okx_collection_runs`
- `strategy_suggestions`

用途：

- 保存研究源数据、标准化交易、采集记录和 pending approval 建议。

更新频率：

- 研究采集任务运行时更新。
- AIResearcher 生成建议时更新。

### logs

位置：

- `策略交易日志/events.jsonl`
- `策略交易日志/orders.csv`
- `策略交易日志/fills.csv`
- `策略交易日志/signals.csv`
- `logs/**`

用途：

- 事件审计。
- 执行追踪。
- 异常排查。

更新频率：

- 策略循环、执行、异常、监控刷新时实时或准实时写入。

### reports

位置：

- `reports/**`
- `策略交易日志/research_reports/**`

用途：

- 回测报告。
- 压力测试。
- 研究评分。
- 策略建议。

更新频率：

- 回测 / 研究任务完成时更新。

### knowledge

位置：

- `project_memory/`
- `reports/`
- `策略交易日志/research_reports/`

用途：

- 长期架构、规则、决策、经验和 Prompt。

更新频率：

- 每次开发结束必须更新 Project Memory。
- 每次研究和优化完成应更新报告。

## 第八章：事件系统

事件设计目标：让所有关键动作可追溯、可解释、可审计。

核心事件：

- `MarketUpdated`：行情更新。发布者：OKX WebSocket / market data service。订阅者：Strategy Engine、Mission Control。
- `SignalGenerated`：策略候选信号。发布者：Strategy Engine。订阅者：Risk Agent、Logging System。
- `RiskAlert`：风险提示或阻断。发布者：Risk Agent。订阅者：Trader Agent、Mission Control、Logger。
- `RiskApproved`：风控通过。发布者：Risk Agent。订阅者：Trader Agent。
- `OrderSubmitted`：订单提交。发布者：Trader Agent / Execution Engine。订阅者：Logger、Mission Control。
- `OrderFilled`：订单成交。发布者：Execution Engine。订阅者：Trader Agent、TradeMemory、Mission Control。
- `PositionHeartbeat`：持仓心跳。发布者：Trader Agent。订阅者：Mission Control、Risk Agent、Logger。
- `ResearchFinished`：研究完成。发布者：Research Agent。订阅者：Manager Agent、Knowledge Base。
- `LearningCompleted`：学习分析完成。发布者：Learning Engine。订阅者：Optimizer Agent、Mission Control。
- `StrategySuggested`：策略建议生成。发布者：Optimizer Agent / Research Agent。订阅者：Project Memory、Mission Control、人工审批。
- `MissionUpdated`：Mission Control 状态刷新。发布者：Manager Agent。订阅者：UI。
- `SystemDegraded`：系统降级。发布者：任意服务。订阅者：Risk Agent、Mission Control、Notification。

现有事件承载：

- `events.jsonl` 是当前主事件流。
- 部分 runtime JSON 是状态流。
- 后续可引入正式 EventBus，但不得破坏当前可审计日志。

## 第九章：生命周期

```mermaid
stateDiagram-v2
    [*] --> Boot
    Boot --> ReadConstitution
    ReadConstitution --> LoadProjectMemory
    LoadProjectMemory --> LoadConfig
    LoadConfig --> InitDatabase
    InitDatabase --> LoadAgents
    LoadAgents --> ConnectOKX
    ConnectOKX --> LoadStrategy
    LoadStrategy --> StartServices
    StartServices --> StartMissionControl
    StartMissionControl --> ListenLoop
    ListenLoop --> ResearchCycle
    ListenLoop --> TradingCycle
    ListenLoop --> RiskCycle
    ListenLoop --> MissionRefresh
    ResearchCycle --> ListenLoop
    TradingCycle --> ListenLoop
    RiskCycle --> ListenLoop
    MissionRefresh --> ListenLoop
    ListenLoop --> ShutdownRequested
    ShutdownRequested --> SaveRuntimeState
    SaveRuntimeState --> FlushLogs
    FlushLogs --> UpdateProjectMemory
    UpdateProjectMemory --> GenerateHandoff
    GenerateHandoff --> [*]
```

系统启动：

1. 读取 `CONSTITUTION.md`。
2. 读取 Project Memory。
3. 加载 `.env` 和安全配置。
4. 初始化数据库。
5. 加载 Agent。
6. 连接 OKX，只读优先。
7. 加载已批准策略。
8. 启动 Mission Control。
9. 开始监听行情、事件和运行状态。

系统关闭：

1. 停止新任务。
2. 保存 runtime state。
3. flush logs。
4. 写入必要 TradeMemory / reports。
5. 更新 CURRENT_STATUS / NEXT_TASK / CHANGELOG。
6. 生成或更新 HANDOFF。

## 第十章：未来扩展

允许扩展：

- 新 Agent，但必须定义职责、输入、输出、生命周期、依赖、禁止行为。
- 新交易所，但必须通过 Exchange Adapter，不得污染 Strategy / Agent 层。
- 新策略，但必须接入 Strategy Engine 接口、Risk Engine 审核和 Logging System。
- 新模型，但必须可解释、可审计、可回滚。
- 新通知渠道，但不得影响风控主链路。
- 新数据库表，但必须更新本文件和 API_MAP。

禁止直接修改：

- Constitution 原则，除非人工明确批准。
- Agent 边界。
- 实盘安全闸。
- Mission Control 观察台定位。
- pending approval 流程。
- Project Memory 结束更新规则。

未来接口要求：

- Agent 输出必须包含 WHY / EVIDENCE / CONFIDENCE / RISK / NEXT ACTION。
- 策略信号必须先经过 Risk Engine。
- 优化结果必须先进入 shadow / pending approval。
- 执行接口必须区分 simulated / production。
- 所有核心事件必须写日志。

## 第十一章：依赖关系

```mermaid
flowchart LR
    Constitution["CONSTITUTION.md"] --> ProjectMemory["Project Memory"]
    ProjectMemory --> ManagerAgent
    ProjectMemory --> PromptLibrary

    OKXClient["Execution Engine / OKXClient"] --> DashboardProvider
    OKXClient --> StrategyEngine
    OKXClient --> ResearchCollector

    StrategyEngine --> RiskEngine
    RiskEngine --> TraderAgent
    TraderAgent --> OKXClient
    TraderAgent --> TradeMemory
    TraderAgent --> Logger

    ResearchCollector --> ResearchDatabase
    ResearchDatabase --> LearningEngine
    LearningEngine --> OptimizerAgent
    BacktestEngine --> OptimizerAgent
    OptimizerAgent --> KnowledgeBase

    Logger --> MissionControl
    TradeMemory --> MissionControl
    RuntimeState --> MissionControl
    KnowledgeBase --> MissionControl
    ManagerAgent --> MissionControl

    DashboardProvider --> Dashboard
    Logger --> Dashboard
```

依赖规则：

- 低层服务不依赖 UI。
- Execution Engine 不依赖 Strategy Engine。
- Strategy Engine 不直接依赖 Mission Control。
- Research / Optimizer 不调用交易执行接口。
- Mission Control 只读聚合，不写交易逻辑。
- Project Memory 可被所有 Agent 阅读，但只有开发结束流程更新。
- 禁止循环依赖。

## 第十二章：AI 开发规则

以后任何开发必须先阅读：

1. `CONSTITUTION.md`
2. `project_memory/ARCHITECTURE.md`
3. `docs/adr/README.md`
4. `knowledge/README.md`
5. `project_memory/CURRENT_STATUS.md`
6. `project_memory/NEXT_TASK.md`
7. `project_memory/DECISIONS.md`
8. `project_memory/RULES.md`

任何开发前必须检查是否涉及 ADR。

任何 Agent 开发、Prompt 编写或新概念开发前，必须先查询 Knowledge Base。新概念必须先建立知识文档，再开发代码。

如果涉及以下事项，必须先新增 ADR，等待确认，再开发：

- 重大架构调整。
- 新增 Agent。
- 删除 Agent。
- 修改数据库。
- 修改 UI 理念。
- 修改交易流程。
- 修改学习逻辑。
- 修改风险逻辑。

如果发现新功能违反架构：

1. 禁止直接开发。
2. 输出违反的章节和原因。
3. 提出架构修改方案。
4. 等待人工批准。

如果新功能需要修改架构：

- 先更新 Architecture Blueprint。
- 再新增或引用 ADR。
- 再更新 ROADMAP / DECISIONS / API_MAP / AGENTS。
- 再开发代码。
- 最后更新 CURRENT_STATUS / NEXT_TASK / CHANGELOG / HANDOFF。

## 输出摘要

### 1. Mermaid 架构图

见第二章“整体架构图”。

### 2. Mermaid 数据流图

见第五章“数据流”。

### 3. Mermaid 生命周期图

见第九章“生命周期”。

### 4. 项目目录树

见第六章“目录结构”。

### 5. 每个模块职责说明

见第四章“核心模块”。

## AI Trader Documentary OS V4 独立实时架构补充

2026-06-28 新增的 V4 monorepo 是独立观察 / 模拟系统，服务于 AI Trader Documentary Operating System V4。它采用 TypeScript 全栈：

- `core/`：唯一共享事件契约、事件校验、EventBus、Mind State Machine。
- `backend/`：模拟市场输入、感知、心智状态、决策、叙事、记忆、反事实推演。
- `stream-gateway/`：实时事件网关，负责 HTTP 接入、WebSocket 广播、订阅、回放和背压保护。
- `frontend/`：React + Zustand 观察 UI，只订阅事件并渲染，不做交易判断。

V4 实时事件流：

```mermaid
flowchart LR
    Market["Market Feed Simulator / Adapter"] --> Perception["Perception Engine"]
    Perception --> Mind["Mind State Machine"]
    Mind --> Decision["Decision Engine"]
    Decision --> Narrative["Narrative Engine"]
    Narrative --> Memory["Memory System"]
    Narrative --> Counterfactual["Counterfactual Engine"]
    Memory --> Gateway["Stream Gateway"]
    Counterfactual --> Gateway
    Gateway --> Store["Frontend Zustand Store"]
    Store --> UI["Documentary Mission Control UI"]
```

V4 安全边界：

- V4 不修改现有 Python `src/trading_system/` 策略和执行路径。
- V4 Decision Event 不等于交易许可。
- V4 UI 不得提供开仓、平仓、加仓、减仓按钮。
- 任何未来从 V4 接入真实 Trade Engine 的行为都必须新增 ADR 并等待人工批准。

## AI Trader Documentary OS V4.1 Learning + Evolution Loop 补充

V4.1 在 V4 实时事件系统上新增自我学习与策略进化闭环。该闭环只运行在 shadow learning mode，不进入现有 Python Trade Engine，不修改 OKX 下单路径，不修改 `execution_allowed`、`sampling_mode` 或 `simulated_trading`。

V4.1 后端新增模块：

- `backend/src/learning/ExperienceCollector.ts`：采集完整轨迹，格式为 Market -> Perception -> MindState -> Decision -> Outcome -> Counterfactual。
- `backend/src/learning/OutcomeSimulator.ts`：生成确定性的影子结果，用于训练反馈，不代表真实盈亏。
- `backend/src/learning/RewardFunction.ts`：计算 reward score、risk penalty、stability score、decision correctness、missed opportunity penalty 和 final score。
- `backend/src/learning/StrategyEvolutionEngine.ts`：根据轨迹和 reward 生成参数漂移、影子策略版本和 safe promotion gate 数据。
- `backend/src/learning/LearningLoopEngine.ts`：协调 outcome、trajectory、reward、learning update、strategy version、promotion gate，并把学习记忆以小幅衰减形式反馈到下一轮 V4 观察模拟。

V4.1 前端新增观察组件：

- `frontend/src/components/learning/LearningAuditPanel.tsx`：展示 reward / final score / risk penalty / shadow mode。
- `frontend/src/components/learning/StrategyEvolutionTree.tsx`：展示版本时间线、performance delta、execution blocked 状态。
- `frontend/src/components/learning/FailureReplayPanel.tsx`：展示高 regret 决策与 corrected behavior。

V4.1 事件流：

```mermaid
flowchart LR
    Market["MARKET_TICK"] --> Perception["PERCEPTION_UPDATE"]
    Perception --> Mind["MIND_STATE_UPDATE"]
    Mind --> Decision["DECISION_EVENT"]
    Decision --> Outcome["OUTCOME_EVENT"]
    Outcome --> Counterfactual["COUNTERFACTUAL_EVENT"]
    Counterfactual --> Learning["LEARNING_UPDATE"]
    Learning --> Version["STRATEGY_VERSION_EVENT"]
    Version --> Gate["PROMOTION_GATE_EVENT"]
    Gate --> Memory["MEMORY_WRITE episodic/learning/failed/corrected"]
    Learning --> Influence["Shadow Memory Influence"]
    Influence --> Perception
    Influence --> Mind
    Influence --> Decision
```

V4.1 安全规则：

- `LearningUpdatePayload.shadowMode` 必须为 `true`。
- `StrategyVersionPayload.executionApproved` 必须为 `false`。
- `PromotionGatePayload.approved` 当前必须为 `false`，即使 reward、regret、stability 条件满足，也只能提示“需要未来 ADR 和人工批准”。
- `memoryInfluence` 只能影响 V4 观察模拟中的感知权重、决策信心和心智稳定度，不能接入真实或模拟交易执行层。
- 任何把 V4.1 strategy version 提升到现有 Python Trade Engine 的行为，必须先新增 ADR，等待人工确认后再开发。

