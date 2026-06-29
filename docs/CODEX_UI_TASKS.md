# Codex UI Tasks / Mission Control 后续 UI 任务拆分

## 1. 当前工作边界

本阶段只产出文档和实施计划，不直接重写 UI，不更换技术栈，不引入重型 UI 框架，不删除 SIM2 相关逻辑，不把 SIM2 数据写死在组件里。

后续所有 UI 工作必须遵守：

- 主体沟通和文档表述使用中文；代码、路径、命令、环境变量、测试名和验收标识可保留英文。
- PySide Mission Control 保持只读观察。
- React/Vite 前端保持原技术栈。
- SIM2 不被停止、重启、修改或干扰。
- 不新增执行、审批、策略控制、learning promotion 控件。
- 不运行旧的不安全 E2E 脚本。

## 2. 已读关键结构

### 2.1 桌面 PySide

- `scripts/run_mission_control.py`
- `src/trading_system/mission_control/app.py`
- `src/trading_system/mission_control/window.py`
- `src/trading_system/mission_control/control_room_v3.py`
- `src/trading_system/mission_control/control_room.py`
- `src/trading_system/mission_control/ui_components.py`
- `src/trading_system/mission_control/theme.py`
- `src/trading_system/mission_control/source_labels.py`
- `src/trading_system/mission_control/agent_directory.py`
- `src/trading_system/mission_control/view_model.py`
- `src/trading_system/mission_control/data_reader.py`
- `src/trading_system/mission_control/models.py`
- `src/trading_system/mission_control/v4_events/*`

### 2.2 React/Vite 原型

- `frontend/src/store/missionStore.ts`
- `frontend/src/stream/connectStream.ts`
- `frontend/src/components/MissionControlShell.tsx`
- `frontend/src/components/top/TopStatusBar.tsx`
- `frontend/src/components/left/LeftPanel.tsx`
- `frontend/src/components/center/CenterStage.tsx`
- `frontend/src/components/right/RightPanel.tsx`
- `frontend/src/components/timeline/BottomEpisodeTimeline.tsx`
- `frontend/src/components/agents/*`
- `frontend/src/components/learning/*`
- `frontend/src/styles.css`

### 2.3 SIM2、Gateway、Core、构建

- `scripts/run_sim2_two_hour_live_observation.py`
- `scripts/run_pyside_v4_live_ui_sim2_observer.py`
- `scripts/run_sim2_test_matrix.py`
- `docs/acceptance/sim2-two-hour-live-observation-report.md`
- `reports/acceptance/sim2-two-hour-live-observation.json`
- `reports/ui/sim2/*.png`
- `core/src/events.ts`
- `core/src/validation.ts`
- `stream-gateway/src/StreamGateway.ts`
- `package.json`
- `frontend/package.json`
- `backend/package.json`
- `stream-gateway/package.json`
- `core/package.json`

## 3. 建议组件拆分

### 3.1 PySide

当前默认页面是 `MissionControlPageV3`。后续不要继续把所有逻辑塞进单个文件，建议按区域逐步拆分：

| 建议组件 | 当前对应 | 职责 |
| --- | --- | --- |
| `TopGlobalStatusBarV3` | `V3TopStatusBar` | 顶部状态栏 |
| `AITraderProfilePanelV3` | `AIProfilePanelV3` | AI 档案和智能体切换 |
| `VitalsGridV3` | `VitalsGridV3` | 生命体征 |
| `PositionOverviewV3` | `PositionOverviewV3` | 当前持仓 |
| `WatchlistPanelV3` | `WatchlistPanelV3` | 观察标的 |
| `CurrentPlaybackPanelV3` | `CurrentPlaybackPanelV3` | 当前播放 |
| `AISelfNarrativePanelV3` | `AISelfNarrativePanelV3` | 中央 AI 自述 |
| `DecisionTimelineV3` | `DecisionTimelineV3` | 决策时间线 |
| `MarketPerceptionMapV3` | `MarketPerceptionMapV3` | 市场感知 / 认知地图 |
| `RiskMonitorPanelV3` | `RightMonitorStackV3.risk` | 风险监控 |
| `CouncilSummaryPanelV3` | `RightMonitorStackV3.council` | AI 内部委员会 |
| `CounterfactualPanelV3` | `RightMonitorStackV3.counterfactual` | 反事实复盘 |
| `LearningAuditPanelV3` | `RightMonitorStackV3.learning` | 学习审计 |
| `BehaviorQualityPanelV3` | `RightMonitorStackV3.behavior` | 人格质量 |
| `ExceptionMonitorPanelV3` | `RightMonitorStackV3.exceptions` | 异常监控 |
| `EpisodeTimelineV3` | `EpisodeTimelineV3` | 底部剧集回放 |

建议新增 helper：

- `src/trading_system/mission_control/sim2_ui_adapter.py`
- `src/trading_system/mission_control/ui_selectors.py`
- `src/trading_system/mission_control/ui_text.py`

### 3.2 React/Vite

建议把原型组件拆为：

| 建议组件 | 当前对应 | 职责 |
| --- | --- | --- |
| `TopGlobalStatusBar` | `TopStatusBar` | 顶部全局状态 |
| `AITraderProfilePanel` | `LeftPanel` 子区 | AI 档案 |
| `VitalsGrid` | `LeftPanel` 子区 | 生命体征 |
| `PositionOverviewPanel` | 暂缺 | 当前持仓 |
| `WatchlistPanel` | 暂缺 | 观察标的 |
| `CurrentPlaybackPanel` | 暂缺 | 左侧当前播放 |
| `AISelfNarrativePanel` | `CenterStage` 子区 | AI 自述 |
| `DecisionTimeline` | 暂缺 | 决策时间线 |
| `MarketPerceptionMap` | `CenterStage` 子区 | 市场感知 |
| `BottomEpisodeDecisionLog` | `BottomEpisodeTimeline` | 底部日志 |
| `RiskMonitorPanel` | `RightPanel` 子区 | 风险监控 |
| `LearningGrowthAuditPanel` | `LearningAuditPanel` | 今日成长 |
| `BehaviorQualityPanel` | 暂缺 | 人格质量 |
| `ExceptionMonitorPanel` | 暂缺 | 异常监控 |
| `LearningAuditPanel` | 已有 | learning 审计 |

建议新增：

- `frontend/src/adapters/sim2MissionAdapter.ts`
- `frontend/src/store/selectors.ts`
- `frontend/src/components/common/SourceBadge.tsx`
- `frontend/src/components/common/StatusChip.tsx`
- `frontend/src/components/common/MetricCard.tsx`

## 4. 建议 SIM2 数据适配层位置

### 4.1 PySide 优先位置

首选：

- `src/trading_system/mission_control/sim2_ui_adapter.py`

原因：

- 靠近 `view_model.py` 和 `data_reader.py`。
- 可以在不创建 QWidget 的情况下测试数据映射。
- 可以统一处理 source label、fallback、audit-only、缺失字段。
- 可以避免 `control_room_v3.py` 继续膨胀。

适配层输入：

- `MissionControlSnapshot`
- `V4MissionOverlay`
- `ReadOnlyV4LiveObservationSession` diagnostics
- SIM2 report json，可选只读
- local event file，可选只读

适配层输出：

- panel view dictionaries 或 dataclass。
- 最终由 `MissionControlViewModel` 消费。

### 4.2 React 优先位置

首选：

- `frontend/src/adapters/sim2MissionAdapter.ts`
- `frontend/src/store/selectors.ts`

原因：

- `useMissionStore` 当前已经存 raw event arrays。
- 组件应读取 selector 输出，不直接解析 raw events。
- 后续可在 selector 层统一 source label 和 audit-only。

## 5. 后续分区改造顺序

### 任务 1：建立数据适配层和 selector

范围：

- 新增 PySide `sim2_ui_adapter.py`。
- 新增 React `sim2MissionAdapter.ts` / `selectors.ts`。
- 不改 UI 外观。

验收：

- 能把 SIM2 / V4 event 映射为各 panel 的稳定字段。
- fallback、missing、degraded、stale、audit-only 均有明确标记。

### 任务 2：固定 UI token

范围：

- PySide `theme.py` 和 `ui_components.py` 提供统一颜色、字号、间距、badge 样式。
- React `styles.css` 抽出 token。

验收：

- 主色、边框、卡片、chip、字体层级一致。
- 不改变数据链路。

### 任务 3：顶部状态栏稳定化

范围：

- 修复刷新导致的小弹窗、状态栏过密、文本遮挡。
- 只优化顶部栏和 refresh/coalesce 的 UI 行为。

验收：

- 打开桌面 Mission Control 不再持续弹小窗口。
- 状态栏文本可读。
- 不影响 SIM2。

### 任务 4：左侧高风险遮挡区域

范围：

- 生命体征。
- 当前持仓。
- 观察标的。
- AI 档案中的 agent selector。

验收：

- 左侧不再出现文字遮挡。
- 当前持仓缺失时显示观察状态。
- 智能体切换只改 UI state。

### 任务 5：中央主舞台

范围：

- AI 自述。
- 决策时间线。
- 市场感知 / 认知地图。

验收：

- AI 自述包含当前理解、当前犹豫、当前行动、下一步确认条件。
- 市场图不再大面积空白。
- fallback chart 明确标注非实时。

### 任务 6：右侧监控列

范围：

- 风险监控。
- AI 内部委员会。
- 反事实。
- 学习审计。
- 人格质量。
- 异常监控。

验收：

- 右侧 stacked cards 可读。
- RiskSentinel veto 高可见。
- Learning / promotion gate 只读显示。

### 任务 7：底部剧集回放 / 决策日志

范围：

- 横向 scene card。
- source badge。
- shadow / audit-only marker。

验收：

- 卡片宽度足够。
- 不显示 raw JSON。
- execution-related events 显示为审计。

### 任务 8：截图和回归测试

范围：

- PySide offscreen mount。
- 文字可读性断言。
- source label 断言。
- 禁止词扫描。

验收：

- 生成 before / after 截图。
- 现有 Stage 1.5 / 2A / 2B / 2C / 2D 回归通过。
- 不运行会干扰 SIM2 的脚本。

## 6. 禁止项

任何后续 UI 任务都不得：

- 重写整个项目。
- 更换技术栈。
- 引入重型 UI 框架。
- 删除 SIM2 逻辑。
- 把 SIM2 数据写死在 UI 组件里。
- 停止、重启或 kill SIM2。
- kill 非项目进程。
- 新增 OKX mutation。
- 新增 Python Trade Engine 调用。
- 发送 `POST /events`。
- 调用 `/execute`、`/orders`、`/trade`。
- 新增执行按钮。
- 新增审批按钮。
- 新增策略控制按钮。
- 新增 learning promotion 控件。
- 把 fallback / replay / degraded / stale 显示成 live。
- 把 `EXECUTION_CANDIDATE` 写成真实执行。
- 把 `EXECUTION_INTENT` 写成已下单。

## 7. 建议测试清单

最小测试优先级：

1. `python -m unittest tests.test_mission_control`
2. `python -m unittest tests.test_mission_control_layout_contract_v3`
3. `python -m unittest tests.test_mission_control_agent_switching`
4. `python -m unittest tests.test_mission_control_ui2_readability`
5. `python -m unittest tests.test_pyside_v4_live_view_model_overlay`
6. `python -m unittest tests.test_pyside_v4_live_degraded_mode`

React 原型后续可补：

1. `npm run typecheck`
2. `npm run build -w frontend`

注意：

- 当前文档任务不执行这些命令。
- 涉及 SIM2 的 smoke / observer 只有确认不会干扰正在运行的 SIM2 时才可执行。

## 8. 下一步最小可执行任务

建议下一步只做：

> 新增 `src/trading_system/mission_control/sim2_ui_adapter.py`，为顶部状态栏、左侧生命体征、当前持仓和右侧异常监控提供只读 panel view 数据，并补充对应 unittest。

不建议下一步直接做：

- 重新布局整个 UI。
- 重写 `control_room_v3.py`。
- 改 SIM2 runner。
- 启动或停止 SIM2。
