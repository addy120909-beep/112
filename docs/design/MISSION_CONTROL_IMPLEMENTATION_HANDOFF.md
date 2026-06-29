# Mission Control Implementation Handoff

## 1. 目标

本 handoff 面向后续 Codex 工程实现。实现目标不是一次性重写 UI，而是在不影响 SIM2 24 小时测试的前提下，逐步把 Mission Control 接近目标截图，并保持只读、可降级、可审计、可回归。

推荐最终设计方向：方向 B，更工程可落地、减少装饰、优先稳定。

## 2. 推荐文件结构

### React/Vite

建议新增或逐步调整：

```text
frontend/src/
├── adapters/
│   └── sim2MissionAdapter.ts
├── store/
│   ├── missionStore.ts
│   └── selectors.ts
├── components/
│   ├── common/
│   │   ├── MetricCard.tsx
│   │   ├── MiniSparkline.tsx
│   │   ├── ProgressBar.tsx
│   │   ├── ProgressRing.tsx
│   │   ├── SectionHeader.tsx
│   │   ├── SourceBadge.tsx
│   │   └── StatusChip.tsx
│   ├── top/
│   │   └── TopStatusBar.tsx
│   ├── left/
│   │   ├── AgentProfileCard.tsx
│   │   ├── PositionCard.tsx
│   │   ├── VitalSignsCard.tsx
│   │   └── WatchlistCard.tsx
│   ├── center/
│   │   ├── AISelfNarrationCard.tsx
│   │   ├── ChartPanel.tsx
│   │   ├── DecisionTimelineCard.tsx
│   │   ├── InsightPanel.tsx
│   │   └── MarketCognitionCard.tsx
│   ├── right/
│   │   ├── AnomalyMonitorCard.tsx
│   │   ├── LearningGrowthCard.tsx
│   │   ├── PersonaQualityCard.tsx
│   │   └── RiskMonitorCard.tsx
│   └── timeline/
│       ├── DecisionLogStrip.tsx
│       ├── LogEventCard.tsx
│       └── TimelineNode.tsx
└── styles.css
```

第一轮不需要一次创建全部组件。先建立 selector 和 4-6 个核心展示组件。

### PySide

现有结构已经接近目标图，优先不要重写：

```text
src/trading_system/mission_control/
├── control_room_v3.py
├── view_model.py
├── data_reader.py
├── models.py
├── theme.py
├── ui_components.py
├── source_labels.py
├── agent_directory.py
└── v4_events/
```

建议后续新增：

```text
src/trading_system/mission_control/
├── sim2_ui_adapter.py
├── ui_selectors.py
└── ui_text.py
```

## 3. 推荐组件拆分

第一轮优先组件：

- `TopStatusBar`
- `AgentProfileCard`
- `VitalSignsCard`
- `PositionCard`
- `AISelfNarrationCard`
- `DecisionTimelineCard`
- `RiskMonitorCard`
- `AnomalyMonitorCard`
- `DecisionLogStrip`
- `SourceBadge`
- `StatusChip`
- `MetricCard`

第二轮补齐：

- `WatchlistCard`
- `MarketCognitionCard`
- `ChartPanel`
- `InsightPanel`
- `LearningGrowthCard`
- `LearningAuditCard`

第三轮增强：

- `PersonaQualityCard`
- `ReplayCard`
- `ProgressRing`
- `MiniSparkline`
- `LogEventCard` visual polish
- 委员会投票/冲突细节

## 4. 推荐样式落点

React：

- 第一轮继续使用 `frontend/src/styles.css`，先增加 `:root` CSS variables。
- 不引入 Tailwind、MUI、Ant Design、ECharts 等重型 UI/图表框架。
- 可使用现有 CSS Grid/Flex。
- 若后续需要图标，优先使用已有依赖；当前 `frontend/package.json` 未包含 lucide，不为第一轮强行新增。

PySide：

- 继续使用 `src/trading_system/mission_control/theme.py` 的 `MISSION_CONTROL_QSS`。
- `ui_components.py` 保留通用小组件。
- 不把新样式散落到业务 widget 内联字符串里。

## 5. 推荐数据 ViewModel

React selector 输出建议：

```ts
export interface DashboardViewModel {
  topStatus: TopStatusView;
  agent: AgentProfileView;
  vitals: VitalMetricView[];
  position: PositionView;
  watchlist: WatchSymbolView[];
  narrative: NarrativeView;
  timeline: TimelineNodeView[];
  market: MarketCognitionView;
  risk: RiskMonitorView;
  learning: LearningView;
  behavior: BehaviorView;
  anomalies: AnomalyView;
  episodes: EpisodeView[];
}
```

通用 Panel 字段：

```ts
export interface PanelMeta {
  sourceLabel: SourceLabel;
  sourceText: string;
  sourceTone: "live" | "replay" | "degraded" | "fallback" | "missing" | "error" | "audit" | "snapshot";
  updatedAt?: string;
  staleReason?: string;
  isFallback: boolean;
  isAuditOnly: boolean;
  errorMessage?: string;
}
```

PySide 可继续使用 dataclass，如 `NarrativeView`、`TimelineStep`、`MarketView`、`RiskView`，并由 `sim2_ui_adapter.py` 统一补齐 source/fallback/audit 字段。

## 6. UI 组件和 DashboardViewModel 字段映射

| UI 组件 | DashboardViewModel 字段 | 现有来源 |
| --- | --- | --- |
| `MissionControlShell` | whole view model | React selectors / PySide `MissionControlViewModel` |
| `TopStatusBar` | `topStatus` | `mindState`、live diagnostics、runtime state |
| `AgentProfileCard` | `agent` | agent directory、agent events |
| `VitalSignsCard` | `vitals` | `MIND_STATE_UPDATE`、`AGENT_PROPOSAL.mind_bias`、`AGENT_LEARNING_UPDATE` |
| `PositionCard` | `position` | Python snapshot positions，本地只读日志推断 |
| `WatchlistCard` | `watchlist` | `MARKET_TICK`、Python market cache |
| `ReplayCard` | `episodes[0]` | event-derived scenes |
| `AISelfNarrationCard` | `narrative` | `DECISION_EVENT`、`MIND_STATE_UPDATE`、`PERCEPTION_UPDATE`、`ARBITER_DECISION` |
| `DecisionTimelineCard` | `timeline` | decision/risk/learning/memory events |
| `MarketCognitionCard` | `market` | `MARKET_TICK`、`PERCEPTION_UPDATE` |
| `ChartPanel` | `market.chart` | chart points or fallback |
| `InsightPanel` | `market.summary`, `market.metrics` | perception selector |
| `RiskMonitorCard` | `risk` | `RISK_VETO`、`COUNCIL_CONFLICT_UPDATE`、`EXECUTION_CANDIDATE`、`EXECUTION_INTENT` |
| `LearningGrowthCard` | `learning.summary` | `LEARNING_UPDATE`、`AGENT_LEARNING_UPDATE` |
| `PersonaQualityCard` | `behavior` | agent profile、mind bias、learning update |
| `AnomalyMonitorCard` | `anomalies` | live diagnostics、`SYSTEM_ERROR`、`UNKNOWN_EVENT` |
| `LearningAuditCard` | `learning.audit` | `LEARNING_UPDATE.reward`、`STRATEGY_VERSION_EVENT`、`PROMOTION_GATE_EVENT` |
| `DecisionLogStrip` | `episodes` | all observation events mapped to scenes |
| `MetricCard` | `*.metrics[]` | selector output |
| `StatusChip` | `PanelMeta` or status field | selector output |
| `SourceBadge` | `PanelMeta.sourceLabel` | selector output |

## 7. 第一轮实现范围

目标：建立数据边界和最小可读 UI，不做大规模视觉重写。

范围：

1. React 新增 `frontend/src/store/selectors.ts` 或等价 selector。
2. React 新增 `frontend/src/adapters/sim2MissionAdapter.ts`，只做 pure mapping。
3. 抽出 `SourceBadge`、`StatusChip`、`MetricCard`。
4. TopStatusBar 改为读取 selector 输出，显示 source/read-only/risk/connection。
5. LeftPanel 拆出 `AgentProfileCard`、`VitalSignsCard`、`PositionCard` 的最小版本。
6. CenterStage 拆出 `AISelfNarrationCard` 和 `DecisionTimelineCard` 的最小版本。
7. RightPanel 拆出 `RiskMonitorCard` 和 `AnomalyMonitorCard`。
8. 保持 mock fallback，但必须由 adapter/selector 提供，不写死在组件内部。

不做：

- 不接真实 OKX mutation。
- 不重写 PySide。
- 不启停 SIM2。
- 不实现完整目标图所有卡片。
- 不引入新重型 UI 框架。

## 8. 第二轮实现范围

目标：补齐目标图核心视觉和市场认知。

范围：

1. 增加 CSS variables，并将现有 `styles.css` 主色、卡片、chip、metric 改为 token。
2. 实现 `WatchlistCard`。
3. 实现 `MarketCognitionCard`、`ChartPanel`、`InsightPanel`。
4. 实现 `LearningGrowthCard` 和简化 `LearningAuditCard`。
5. 改造 `DecisionLogStrip` 为横向 scene cards。
6. 补充 selector 测试，覆盖 fallback、stale、audit-only、missing。

## 9. 第三轮实现范围

目标：视觉追平和产品化增强。

范围：

1. 增加 `PersonaQualityCard` progress rings。
2. 增强 bottom log card 的缩略视觉和 active 状态。
3. 增加可展开只读详情。
4. 增加 chart tooltip 或 crosshair，如果数据稳定。
5. 对 PySide 和 React 的 token 进行对齐。
6. 做截图回归和低分辨率检查。

## 10. 禁止事项

后续工程实现不得：

- 重写整个前端。
- 引入新的重型 UI 框架。
- 改 sim2 逻辑。
- 修改现有交易逻辑。
- 停止、重启、kill SIM2。
- 新增 OKX mutation。
- 新增 Python Trade Engine 调用。
- 发送 `POST /events`。
- 调用 `/execute`、`/orders`、`/trade`。
- 新增执行、审批、策略控制、learning promotion 控件。
- 把 mock 数据写死到组件内部。
- 让 UI 组件直接依赖 sim2 原始输出。
- 把 fallback/replay/degraded/stale 显示为 live。
- 把 `EXECUTION_CANDIDATE` 显示成真实执行。
- 把 `EXECUTION_INTENT` 显示成已下单。
- 为了酷炫牺牲可读性。
- 过度动画。
- 一次性实现所有卡片。

## 11. 验收标准

第一轮验收：

- React typecheck 通过。
- selector 能输出 `DashboardViewModel` 或等价结构。
- 每个主 panel 有 source label。
- disconnected、connecting、healthy、stale、risk alert、API error、WebSocket error、fallback 状态有明确展示。
- `EXECUTION_CANDIDATE` 和 `EXECUTION_INTENT` 显示为 audit-only。
- 无持仓状态不显示 mock 仓位。
- Learning 不显示 raw serialized object。
- 页面在 1440px 宽度下没有主要文字互相覆盖。
- 不新增任何 mutation 路径。

第二轮验收：

- 目标图三栏比例接近 `23/50/27`。
- Chart fallback 明确标注非实时。
- 右栏风险/学习/异常层级可扫读。
- 底部日志横向滚动可用。
- CSS variables 覆盖主要颜色、字号、间距、圆角、阴影。

第三轮验收：

- 桌面和低分辨率截图对比通过。
- PySide/React source label 语义一致。
- 动效不影响可读性或布局稳定。

## 12. build/typecheck/test 命令

不涉及 SIM2 的安全命令：

```powershell
npm run typecheck
npm run build -w frontend
python -m unittest tests.test_mission_control
python -m unittest tests.test_mission_control_layout_contract_v3
python -m unittest tests.test_mission_control_agent_switching
python -m unittest tests.test_mission_control_ui2_readability
```

谨慎命令，只有确认不会干扰当前 SIM2 时再运行：

```powershell
python -m unittest tests.test_pyside_v4_live_view_model_overlay
python -m unittest tests.test_pyside_v4_live_degraded_mode
```

不要在第一轮实现中运行会启动、停止或控制 SIM2 的 observer/smoke 脚本，除非用户明确要求。

## 13. 必须保留 mock fallback 的位置

必须保留：

- AI 头像和 agent profile 静态说明。
- 无 agent 实时事件时的人格旁白。
- 无市场点位时的 fallback sparkline/chart。
- 无持仓时的观察状态。
- 无 learning events 时的 learning empty state。
- 无 decision events 时的 timeline empty state。
- gateway disconnected 时的 cached/fallback UI。

要求：fallback 由 adapter/selector 输出，组件只展示，不在组件内部创建业务 mock。

## 14. 等 sim2 adapter 后再接的位置

等 `sim2_ui_adapter.py` 或 React `sim2MissionAdapter.ts` 稳定后再接：

- 完整 `PositionCard` 事实字段。
- `LearningAuditCard` reward/promotion/version 细分。
- `PersonaQualityCard` 真实人格指标。
- `RiskMonitorCard` execution audit status 细分。
- `MarketCognitionCard` 复杂 chart points。
- `DecisionLogStrip` 全事件类型映射。
- WebSocket diagnostics 的 stale/malformed/unknown/reconnect 细分。

## 15. 建议下一条 Codex 工程实现命令

建议下一条命令：

```text
请只做第一轮实现：在 React/Vite 前端新增 Mission Control selector/view model 层和 SourceBadge、StatusChip、MetricCard 三个通用组件；改 TopStatusBar、LeftPanel、CenterStage、RightPanel 只消费 selector 输出；保留现有视觉和 fallback；不要改 sim2、不要改交易逻辑、不要启动或停止 SIM2。完成后运行 npm run typecheck 和 npm run build -w frontend。
```

