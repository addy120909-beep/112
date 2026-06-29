# ADR-0010：采样、影子交易与训练数据架构

编号：ADR-0010

日期：2026-06-28

状态：Accepted

## 问题（Context）

当前 Dual Core V3.1 策略以严格交易执行为中心，适合保护资金风险，但对 AI 训练样本不友好。

最近诊断显示，当前模拟盘采样参数已经放宽到 `entry_z=0.84` 和 `cost_coverage_multiple=0.35`，但开仓少的主因不是 Z 值，而是 Engle-Granger / cointegration 门禁和趋势确认门禁。若继续只降低参数，会增加误交易风险，却不一定提升训练数据质量。

项目目标不是普通交易软件，而是 AI Trading Research Platform。因此需要把“是否执行交易”和“是否记录训练样本”彻底分离：

- Trade Engine 继续严格，只负责真正执行。
- Sampling Engine 高召回，只负责发现边界样本。
- Shadow Trade Engine 只记录，不执行。
- Dataset Builder 统一生成可训练数据。

本 ADR 解决的问题：

- 禁止 p-value 作为二值交易开关导致样本稀疏。
- 增加 near-miss、borderline、趋势启动但未确认等训练样本。
- 保留原策略严格盈利逻辑作为执行层。
- 让所有学习数据可追溯、可审计、可复盘。

## 可选方案（Options）

### 方案 A：继续降低现有策略阈值

优点：

- 改动小。
- 能快速增加部分交易机会。

缺点：

- 会混淆“采样”和“交易执行”。
- 可能让严格执行层变松，违反风险原则。
- 不能保证 near-miss 数据被系统化记录。
- 仍可能被其他门禁过滤到没有训练数据。

### 方案 B：在现有策略内直接添加 shadow 日志

优点：

- 中等改动。
- 能记录一部分未成交信号。

缺点：

- 策略文件会继续膨胀。
- 采样、执行、学习数据构建边界不清。
- 后续 Dataset Builder 和 Mission Control 难以复用统一接口。

### 方案 C：拆分为 Trade / Sampling / Shadow / Dataset 四层

优点：

- 执行层保持严格，风险边界清晰。
- 采样层可以高召回，不影响真实交易。
- 影子交易统一记录边界情况。
- Dataset Builder 统一输出训练 features / labels。
- 符合 Constitution 的可解释、可审计、长期进化目标。

缺点：

- 改动较大。
- 需要新增模块、测试和事件。
- 需要维护未来收益标签的补全流程。

## 最终决定（Decision）

选择方案 C：建立 Trade Engine + Sampling Engine + Shadow Trade Engine + Dataset Builder 四层架构。

### 1. 分层职责

Trade Engine：

- 严格执行层。
- 保留原有严格盈利逻辑和风控逻辑。
- 只有高置信号才允许真实模拟盘下单。
- 不负责提高样本数量。

Sampling Engine：

- 高召回采样层。
- 负责发现边界信号、near-miss 信号、趋势早期信号。
- 负责保证每日最小采样数量。
- 不直接下单。

Shadow Trade Engine：

- 影子交易层。
- 只记录 shadow sample / shadow trade。
- 不允许触发真实交易。
- 记录 WHY / EVIDENCE / CONFIDENCE / RISK / NEXT ACTION。

Dataset Builder：

- 训练数据构建层。
- 统一读取 shadow sample + trade sample。
- 输出 features / labels。
- 必须可追溯数据来源、生成时间和标签方式。

### 2. Engle-Granger p-value 改为连续评分

禁止使用 `p_value < 0.05` 作为唯一二值交易开关。

定义：

```text
cointegration_score = max(0, 1 - p_value / 0.2)
```

使用规则：

- `score > 0.7`：允许进入 Trade Engine 严格执行审核。
- `0.3 < score <= 0.7`：进入 Shadow Trade Engine，并允许 small position sampling proposal；是否执行仍必须经过 Trade Engine 和 Risk Engine。
- `score <= 0.3`：只采样，不交易。

注意：

- p-value 不再作为单一交易开关。
- Trade Engine 仍可使用多指标组合，包括 Z 值、成本覆盖、风险预算、API 状态、beta 稳定性、Hurst、half-life、资金费率等。
- 任何真实执行仍必须通过 Risk Engine。

### 3. Near-Miss Shadow Sample

以下任一条件满足时必须记录 shadow sample：

- `zscore` 在 `(entry_z * 0.6, entry_z)` 区间。
- `cointegration_score` 在 `0.3 ~ 0.7` 区间。
- 趋势刚启动但未确认。

记录字段：

- `timestamp`
- `symbol`
- `spread`
- `zscore`
- `p_value`
- `cointegration_score`
- `volatility`
- `adx`
- `ema_slope`
- `future_return_1h`
- `future_return_4h`

约束：

- shadow sample 不允许触发真实交易。
- future return 可以先为空，后续由 Dataset Builder 补全。
- 所有样本必须写入可审计存储。

### 4. 趋势系统拆分

Trend Detection（宽松）：

- `adx > 15` OR `ema_slope > 0`

Trend Confirmation（严格）：

- `volume spike` AND `price breakout`

逻辑：

```text
if trend_detected:
    if trend_confirmed:
        execute_trade()
    else:
        record_shadow_trend()
```

约束：

- Detection 只负责发现训练样本。
- Confirmation 才允许进入 Trade Engine。
- 未确认趋势必须记录 shadow trend，不能静默丢弃。

### 5. Sampling Budget

默认每日最小采样量：

```text
daily_sample_budget = 200
```

如果真实交易和自然 shadow 样本不足：

- 启用强制 sampling mode。
- 放宽过滤用于记录 borderline signals。
- 不执行交易。

约束：

- sampling budget 只保证训练数据，不保证交易数量。
- 不得把强制采样解释为交易信号。

### 6. Dataset Builder 输出

features：

- `p_value`
- `cointegration_score`
- `zscore`
- `adx`
- `volume_ratio`
- `ema_slope`
- `volatility`

labels：

- `trade`：0 / 1
- `future_return_1h`
- `future_return_4h`

输出要求：

- 同一 schema 同时覆盖 shadow sample 和 trade sample。
- 标签生成必须记录生成时间、价格来源、未来收益计算方式。
- 数据不可追溯时不得进入训练集。

### 7. 禁止行为

- 禁止使用 `p_value < 0.05` 作为交易单一开关。
- 禁止单一指标决定交易。
- 禁止过滤后无数据输出。
- 禁止 Shadow Trade Engine 下单。
- 禁止 Dataset Builder 修改策略参数。
- 禁止 Sampling Engine 绕过 Risk Engine 执行交易。

## 影响（Consequences）

优点：

- 高频数据采样能力提高。
- 训练数据质量和覆盖面提高。
- near-miss / borderline 情况可追溯。
- 原有严格交易逻辑保留为 Trade Engine。
- 符合 AI Trading Research Platform 定位。

风险：

- 模块增多，测试成本提高。
- 如果 shadow sample 与 real trade 事件命名不清，Mission Control 可能误解为真实交易。
- 如果 future return 补全逻辑有偏差，会污染训练集。
- 如果 sampling budget 太高，可能产生低质量样本。

未来限制：

- 所有新增采样事件必须显式标注 `sample_type` 和 `execution_allowed=false`。
- Mission Control 必须区分真实交易、shadow trade、sampling sample。
- Dataset Builder 输出 schema 变更必须更新 Architecture / API_MAP / Knowledge Base。
- 若未来允许 small position sampling，也必须新增 ADR 或明确人工批准，并通过 Risk Engine。

## 未来是否允许修改？

是否允许：

允许细化，不允许取消执行层与采样层隔离。

允许条件：

- 新方案必须更可解释、更可审计，且不削弱实盘保护原则。
- 若修改交易执行权限、学习数据 schema、数据库结构或风险门禁，必须新增 ADR。
- 如果需要推翻本 ADR，必须新增一份 ADR，不能直接修改本文件。
