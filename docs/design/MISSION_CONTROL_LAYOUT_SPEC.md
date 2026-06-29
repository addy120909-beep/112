# Mission Control Layout Spec

## 1. 设计视口

目标视口：`1920x1080` 桌面端。该页面面向高密度观察，不做营销式 hero，不做大留白。首屏目标是在不缩小主文字到不可读的前提下展示：

- 顶部全局状态栏。
- 左栏 AI 档案、生命体征、持仓、观察标的、当前回放。
- 中栏 AI 自述、决策时间线、市场认知、决策日志。
- 右栏风险、学习、人格、异常、学习审计。

低于 `1440x850` 时不强行塞满全部内容，优先启用列内滚动和中心区域压缩。

## 2. 1920x1080 主布局

推荐主结构：

```text
MissionControlShell
├── TopStatusBar: 64-72px
└── MainGrid: calc(100vh - top - margins)
    ├── LeftColumn: 23%
    ├── CenterColumn: 50%
    └── RightColumn: 27%
```

推荐尺寸，按 `1920px` 宽度和 `16px` 页面边距计算：

| 区域 | 宽度比例 | 推荐宽度 | 备注 |
| --- | --- | --- | --- |
| 页面边距 | 固定 | 14-16px | 四周一致，避免贴边 |
| 列间距 | 固定 | 12px | 三栏之间保持细密但可读 |
| 左栏 | 23% | 430-440px | 目标图左栏较宽，适合档案和小卡 |
| 中栏 | 50% | 940-960px | 主叙事和图表区域 |
| 右栏 | 27% | 500-520px | 高密度监控堆叠 |

若实现必须继承现有 PySide `22/52/26` 比例，可以接受，但 React 版本建议向 `23/50/27` 靠拢，以匹配目标图右栏信息密度。

## 3. 顶部状态栏

高度建议：`64-72px`，默认 `68px`。

结构顺序：

1. 菜单图标和 Mission Control logo。
2. 标题：`Mission Control | AI交易员观察台`。
3. 状态芯片：当前阶段。
4. 状态芯片：运行时长。
5. 状态芯片：市场情绪。
6. 状态芯片：当前人格 / 策略模式。
7. 状态芯片：风险等级。
8. 状态芯片：在线状态。
9. source badge 和只读模式 badge。
10. 当前时间和日期。

规则：

- 顶栏不显示长段落。
- 每个状态值最多 8-12 个中文字符，超出显示 tooltip 或截断。
- source badge 必须独立可见，不要拼接在长句末尾。
- 风险、异常、stale 状态颜色优先于装饰。

## 4. 左栏卡片顺序和高度

| 顺序 | 组件 | 推荐高度 | 说明 |
| --- | --- | --- | --- |
| 1 | `AgentProfileCard` | 210-250px | AI 头像、角色、agent selector、source/read-only badge |
| 2 | `VitalSignsCard` | 150-190px | 2x2 或 2x3 生命体征，第一版建议 2x2 |
| 3 | `PositionCard` | 110-145px | 无持仓时显示观察状态，不展示表单式空字段 |
| 4 | `WatchlistCard` | 105-130px | BTC/ETH 或当前观察标的，带 mini sparkline |
| 5 | `ReplayCard` | 135-170px | 当前片段，作为底部日志的轻量摘要 |

左栏在 `1920x1080` 下应尽量无滚动。若内容超过可用高度，允许左栏垂直滚动，滚动条只在 hover 或需要时出现。

## 5. 中栏卡片顺序和高度

| 顺序 | 组件 | 推荐高度 | 说明 |
| --- | --- | --- | --- |
| 1 | `AISelfNarrationCard` | 155-205px | 中央主叙事，包含 quote、recap、next action |
| 2 | `DecisionTimelineCard` | 115-150px | 5-6 个节点，横向时间线 |
| 3 | `MarketCognitionCard` | 330-405px | 左侧 chart，右侧 insight 和 metrics |
| 4 | `DecisionLogStrip` | 145-180px | 横向 scene cards，可水平滚动 |

中栏是主舞台，不建议整栏滚动。若高度不足，先压缩 `DecisionLogStrip`，再压缩 chart 高度，最后让页面整体出现垂直滚动。AI 自述不可被压到低于 `140px`。

## 6. 右栏卡片顺序和高度

| 顺序 | 组件 | 推荐高度 | 说明 |
| --- | --- | --- | --- |
| 1 | `RiskMonitorCard` | 185-235px | 风险指标、RiskSentinel、execution audit-only |
| 2 | `LearningGrowthCard` | 115-155px | 今日成长、reward/regret 摘要 |
| 3 | `PersonaQualityCard` | 125-165px | 4 个 progress ring + trait chips |
| 4 | `AnomalyMonitorCard` | 95-130px | API、WebSocket、thread、reconnect |
| 5 | `LearningAuditCard` | 170-230px | reward、promotion gate、version、recent docs |

右栏允许垂直滚动。风险卡必须保持在顶部，不随滚动消失。若后续实现 sticky，只允许 sticky 卡片本身，不要固定整个右栏。

## 7. 卡片间距和页面边距

| Token | 建议值 |
| --- | --- |
| 页面外边距 | `14-16px` |
| 顶栏与主区域间距 | `10-12px` |
| 主列间距 | `12px` |
| 卡片垂直间距 | `10-12px` |
| 主卡内边距 | `12-14px` |
| 子卡内边距 | `8-10px` |
| metric grid gap | `8px` |
| timeline node gap | `16-24px` |

卡片圆角保持克制：主卡 `8px`，子卡 `6px`，状态 chip `999px` 或 `6px` 均可，但不要出现大量超大圆角。

## 8. 溢出处理

文本溢出：

- 标题最多 1 行，长标题 tooltip。
- 主要叙事最多 3-4 行，完整内容 tooltip 或详情区。
- 时间线节点最多 2 行。
- 日志卡正文最多 2 行。
- source badge 不换行，不压缩主文本到不可读。

数据溢出：

- raw event payload 不进入主界面。
- 学习审计长对象必须拆为 reward、risk penalty、version、promotion gate、reason。
- 事件列表只显示最近 5-8 条，完整列表由后续详情面板承载。

图表溢出：

- ChartPanel 必须有稳定高度和 `min-height`。
- 没有真实 chart points 时显示“回退图形 / 非实时行情”，不要留空白图。
- 低高度时隐藏次级指标，不缩小坐标文字到不可读。

## 9. 低分辨率降级策略

`>= 1680px`：

- 三栏完整展示。
- 中央图表和底部日志都在首屏内。

`1440px - 1679px`：

- 继续三栏，但左栏约 `22%`，中栏约 `51%`，右栏约 `27%`。
- 右栏启用垂直滚动。
- `DecisionLogStrip` 可以缩到 `130-150px`。

`1200px - 1439px`：

- 保持三栏会导致文字风险，建议两栏：左栏和右栏可折叠为上下监控栈，中栏优先。
- 顶栏状态芯片只保留阶段、风险、连接、source、时间。

`< 1200px`：

- 降级为单列或双列观察模式。
- 不追求目标截图还原，只保证状态、AI 自述、风险、异常、日志可读。

## 10. 滚动规则

不允许滚动：

- `TopStatusBar` 不滚动。
- 顶栏中的 source badge 和风险状态不能被水平滚动隐藏。
- `AISelfNarrationCard` 第一屏核心内容不应被内部滚动条截断。

允许滚动：

- `LeftColumn` 垂直滚动，仅在高度不足时。
- `RightColumn` 垂直滚动，风险卡优先可见。
- `DecisionLogStrip` 水平滚动。
- Learning Audit 详情后续可内部滚动，但第一版建议限制条目数量。

避免：

- 卡片内部嵌套多个滚动条。
- 页面整体滚动、右栏滚动、卡片内部滚动三层同时出现。
- 横向页面滚动。

