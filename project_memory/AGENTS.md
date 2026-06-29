# Agents

## V4.2 Internal Strategy Council Agents

These agents live inside the independent TypeScript AI Trader Documentary OS. They are internal strategy personalities for observation and learning, not separate trading bots.

Common rules:
- Receive immutable market / perception / mind-state snapshots only.
- Return structured outputs only.
- Do not mutate global state.
- Do not write directly to Event Bus.
- Do not execute trades.
- Run in shadow mode by default.

ConservativeGuardian:
- Role: capital preservation, patience, drawdown avoidance.
- Output bias: WAIT / REDUCE_RISK when risk is unclear.

MomentumScout:
- Role: trend continuation and breakout preparation.
- Output bias: BUY / SELL only as shadow directional proposals when momentum aligns.

ArbitrageSpecialist:
- Role: spread, relationship, market-neutral opportunity interpretation.
- Output bias: market-neutral statistical-arbitrage style proposals.

ContrarianAnalyst:
- Role: exhaustion, false breakout, mean reversion, challenge consensus.
- Output bias: opposing critiques and cautious reversal hypotheses.

RiskSentinel:
- Role: exposure, volatility, liquidity, abnormality, veto power.
- Output bias: hard veto and REDUCE_RISK fallback.
- Failure behavior: SAFE_MODE / REDUCE_RISK.

ChiefArbiter:
- Role: final synthesis of proposals, critiques, votes, and risk veto.
- It does not analyze raw market directly.
- Runtime arbitration is implemented by `ArbitrationEngine`; failure must return WAIT.
- Only Arbiter may emit a shadow `EXECUTION_CANDIDATE`, and it is still blocked by validation and human approval requirements.

## ResearchAgent

职责：

- 采集 OKX 历史成交、订单、账单、持仓、资金费率、清算等数据。
- 标准化研究交易。
- 分析盈利/亏损样本共性。
- 生成研究报告和策略建议。

输入：

- OKX 历史 REST 数据。
- `trade_memory.db`
- `market_snapshot.db`
- `events.jsonl`

输出：

- `research_reports/*.md`
- `research_trades`
- `strategy_suggestions`，默认 `pending_approval`
- `Two_Day_Live_Score.md` / `Two_Day_Final_Score.md`

生命周期：

- 可定时运行。
- 可人工触发。
- 不允许自动修改正在运行的交易策略。

## TraderAgent

职责：

- 执行模拟盘交易策略。
- 当前主线是 `DualCoreArbitrageEvolverV3`。
- 维护托管仓位、开平仓、分批、止盈止损、持仓心跳。
- 通过 Trade Engine 严格执行层执行高置信号。

输入：

- OKX 行情、订单簿、持仓、账户。
- 策略参数。
- runtime state。
- RiskAgent 约束。

输出：

- orders / fills / signals。
- `events.jsonl`
- `trade_memory.db`
- `runtime/strategy_runtime_state.json`
- `runtime/dual_core_arbitrage_v3_state.json`
- `trade_sample_recorded` 事件和训练数据中的真实交易样本行。

生命周期：

- 默认模拟盘。
- 可由 supervisor 管理。
- 出现异常时进入 degraded 或停止。
- 不负责提高采样密度；采样由 Sampling Engine / Shadow Trade Engine 处理。

## RiskAgent

职责：

- 检查爆仓距离、组合止损、连续亏损、杠杆、单腿风险、API 异常。
- 阻止不符合风险要求的新开仓。
- 在协整失效、ADF 连续失败、资金费率不利等情况下建议减仓或平仓。

输入：

- TraderAgent 当前仓位。
- OKX 实时持仓和价格。
- TradeMemory 统计。
- runtime 错误状态。

输出：

- 风险状态。
- 软停止 / 冻结新开仓 / reduce-only 清理建议。
- Mission Control 风险中心指标。

生命周期：

- 随策略循环持续运行。
- Mission Control 只读展示 RiskAgent 结论。

## OptimizerAgent

职责：

- 回测参数。
- 生成 shadow 参数候选。
- 评估收益、回撤、成本、风险和样本稳定性。

输入：

- 历史 1m / 1H K 线。
- funding history。
- TradeMemory 和研究报告。
- 回测配置。

输出：

- `reports/dual_core/*.md`
- `runtime/dual_core_shadow_params.json`
- 待审批参数建议。

生命周期：

- 离线或低频运行。
- 不允许直接覆盖主策略参数。

## ManagerAgent

职责：

- 聚合所有 Agent 状态。
- 解释 AI 当前任务、健康、风险、收益和下一步。
- 作为 Mission Control 的心智核心。

输入：

- events。
- runtime state。
- OKX live snapshot。
- TradeMemory。
- research reports。
- shadow 参数状态。

输出：

- Mission Control Snapshot。
- AI Brain 日志展示。
- Playbook / 学习审计 / 异常中心。

生命周期：

- 随 Mission Control UI 刷新。
- 只读，不交易。
