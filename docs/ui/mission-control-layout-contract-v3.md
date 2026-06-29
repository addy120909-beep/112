# Mission Control Layout Contract V3

UI-3 rebuilds the PySide Mission Control surface from the TARGET_REFERENCE_UI framework. CURRENT_BAD_UI is treated only as a defect reference, not as a base layout to patch.

## 1.1 Layout Contract

Target framework:

```text
Window
├── TopStatusBar: 64-76px
├── MainGrid
│   ├── LeftColumn: 22%
│   ├── CenterStage: 52%
│   └── RightColumn: 26%
└── BottomEpisodeTimeline: 160-190px
```

The proportions may adjust slightly for available width, but the primary structure must remain:

- Left profile column
- Center narrative stage
- Right monitoring stack
- Bottom episode replay

The default page is MissionControlPageV3. Legacy UI is available only through `MISSION_CONTROL_USE_LEGACY_UI=1`.

## 1.2 Required Visual Style

- White / ice-blue main background.
- Deep blue body text.
- Blue highlight for active observation state.
- Cyan live status.
- Orange risk / degraded status.
- Green healthy status.
- Rounded cards with thin blue borders.
- Clear headings and hierarchy.
- Do not use dense form-style input boxes as the dominant visual language.
- Do not use compressed table-like status windows as the main design.
- Do not show raw JSON.
- Do not show mojibake or unreadable square glyphs.
- Do not show clipped fragments as primary content.

## 1.3 Current UI Failures

- Top status bar is too crowded.
- AI self narrative text is truncated.
- AI self narrative does not feel like documentary narration.
- AI profile space allocation is poor.
- AI profile agent switching is not prominent enough.
- Vital text is too small.
- Current position fields look like a form and are hard to read.
- Market perception chart has too much ineffective blank space.
- AI cognitive summary text is too small.
- Right-side panel is crushed into narrow tabs, making content unreadable.
- Right-side risk, council, counterfactual, and learning information do not form a clear hierarchy.
- Bottom episode replay cards are too small.
- Source labels are numerous but not informative enough.
- Chinese and English are mixed too densely.
- Missing data appears as blank space or unexplained dashes.
- Audit-only semantics are not prominent enough.
- The overall screen does not resemble TARGET_REFERENCE_UI.

## 1.4 Target UI Modules

### TopStatusBar

- Mission Control | AI交易员观察台
- 当前阶段
- 运行时长
- 市场情绪
- 当前人格 / 策略模式
- 风险等级
- 在线状态
- 数据源状态
- 只读观察 / Shadow / Audit-only
- 当前时间

### LeftColumn

- AI交易员档案
- 智能体切换器
- 生命体征
- 当前持仓
- 观察标的
- 当前播放 / 当前片段

### CenterStage

- AI自述 / 实时旁白
- 当前目标
- 下一步行动
- 决策时间线
- 市场感知 / 认知地图
- AI认知摘要
- 关键指标

### RightColumn

- 风险哨兵 / 风险监控
- AI内部委员会
- 反事实复盘
- 学习审计 / 今日成长
- 人格特征 / 行为质量
- 异常监控

### BottomEpisodeTimeline

- 剧集回放 / 决策日志
- 当前片段
- scene cards
- source labels
- audit / shadow markers

## 2. Sizing Rules

- Minimum width: 1440px or larger.
- Minimum height: 850px or larger.
- Preferred width: 1672px.
- Preferred height: 941px.
- If the window is smaller, the main region may scroll.
- LeftColumn may scroll vertically.
- RightColumn may scroll vertically.
- BottomEpisodeTimeline may scroll horizontally.
- Text readability wins over forcing every panel into a fixed small height.

## 3. Readability Rules

- App title: about 18px.
- Panel title: about 14px.
- Card title: about 13px.
- Body text: about 12px.
- Secondary text: about 11px.
- Metric value: 16-20px.
- Badge text: about 11px.
- Primary body text must not be below 11px.
- Body labels must word-wrap.
- Long text must have a tooltip with the full original content.
- Main UI shows summarized content.
- Raw event payloads must not dominate the UI.
- Missing fields must explain themselves, for example `暂无实时数据`, `当前使用回放`, `数据缺失`, or `等待事件流`.

## 4. Source Labels

Internal label display names:

- `V4_LIVE_WS_EVENT` -> 实时流
- `V4_REPLAY_EVENT` -> 回放
- `DEGRADED_CACHED` -> 缓存降级
- `LOCAL_EVENT_FILE` -> 本地事件文件
- `REAL_PYTHON_SNAPSHOT` -> Python快照
- `FALLBACK` -> 回退数据
- `MISSING` -> 缺失
- `DISCONNECTED` -> 未连接
- `CONNECTING` -> 连接中
- `RECONNECTING` -> 重连中
- `STALE` -> 过期
- `ERROR` -> 错误

Fallback, replay, degraded, and stale states must never be displayed as live.

## 5. Audit Language

- `EXECUTION_CANDIDATE` -> 执行候选审计
- `EXECUTION_INTENT` -> 执行意图审计
- Risk Veto -> 风险哨兵否决
- Arbiter Decision -> 首席仲裁决策
- Agent Proposal -> 策略人格观点
- Agent Critique -> 内部质疑
- Council Vote -> 委员会投票
- Counterfactual -> 反事实复盘
- Learning Update -> 学习更新
- Memory Write -> 记忆写入
- Promotion Gate -> 晋级门审计
- Shadow -> 影子模式
- Audit-only -> 仅审计

Forbidden UI text:

- 已下单
- 已执行交易
- 点击执行
- 批准交易
- 上线策略
- 自动实盘
- 学习已生效到实盘
- 确认下单
- 一键执行
- 开启实盘
- 立即交易

## 6. Agent Switching Contract

Supported agents:

- TraderAgent -> 主交易员
- ConservativeGuardian -> 保守守门员
- MomentumScout -> 动量侦察员
- ArbitrageSpecialist -> 套利专家
- ContrarianAnalyst -> 逆向分析师
- RiskSentinel -> 风险哨兵
- ChiefArbiter -> 首席仲裁者

Agent switching is UI-only:

- It changes selected view model state.
- It updates profile, vitals, narrative, council highlight, and episode context.
- It sends no network commands.
- It does not mutate backend strategy.
- It does not call OKX.
- It does not call Python Trade Engine.
- It does not POST `/events`.
- It does not affect SIM-2 runtime.

## 7. Safety Boundary

UI-3 remains read-only / observation-only:

- PySide does not call OKX.
- PySide does not call Python Trade Engine.
- PySide does not POST `/events`.
- PySide does not call `/execute`, `/orders`, or `/trade`.
- UI does not expose execution controls.
- UI does not expose approval controls.
- UI does not expose strategy mutation controls.
- UI does not expose learning promotion controls.
- `EXECUTION_CANDIDATE` remains audit-only.
- `EXECUTION_INTENT` remains audit-only.
- SIM-2 must not be stopped, restarted, killed, or modified by UI-3.
