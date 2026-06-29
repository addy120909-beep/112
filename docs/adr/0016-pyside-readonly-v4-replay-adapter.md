# ADR-0016 PySide Read-Only V4 Replay Adapter

编号：ADR-0016

日期：2026-06-28

状态：Accepted

适用范围：Stage 1 read-only / replay only

## 问题（Context）

真实桌面 Mission Control 使用 PySide6。当前 PySide 界面主要通过 Python `MissionControlReader` 读取策略快照、本地日志和本地 fallback 数据；React/Zustand V4 已经消费 V4 event stream，但 PySide 尚未直接消费 V4 documentary / council / counterfactual / learning 事件。

这造成一个核心缺口：用户启动桌面 Mission Control 时，看到的 V4.2 Council、反事实、学习审计等区域仍主要是静态说明或 Python 快照推断，而不是 V4 事件事实。

同时，Constitution 要求 Mission Control 永远是观察中心、解释中心、审计中心和风险中心，不得变成交易软件。本阶段必须只补齐观察链路，不能引入任何执行控制。

## 可选方案（Options）

### 方案 A：保持 PySide 只读 Python snapshot

优点：
- 风险最低。
- 不触碰 V4 event system。
- 不影响现有桌面启动。

缺点：
- PySide 桌面继续看不到真实 V4 event replay。
- Council / counterfactual / learning UI 与 V4 后端事实脱节。
- 新 AI 接手时容易误判桌面已经完整接入 V4。

### 方案 B：PySide 直接订阅 V4 WebSocket

优点：
- 实时性最好。
- 与 React/Zustand 数据链路一致。

缺点：
- 本阶段用户明确禁止 live WebSocket subscription。
- 需要更多连接生命周期、重连和线程安全设计。
- 容易把 Stage 1 从只读 replay 扩大成实时运行层。

### 方案 C：PySide 增加只读 V4 replay overlay（已选择）

优点：
- 只通过 HTTP GET `/replay` 或本地事件文件读取，不打开命令通道。
- 不触达 OKX、Python Trade Engine、学习参数和策略版本修改。
- 可在 gateway 不可用时保留 Python snapshot 和本地 fallback。
- 能让现有 PySide UI 显示 V4 documentary / council / counterfactual / learning 审计数据。

缺点：
- 不是实时 WebSocket。
- Gateway replay buffer 为空时只能显示本地事件文件或降级状态。
- 需要在 UI 中明确标注数据来源，避免把审计事件误读为执行许可。

## 最终决定（Decision）

选择方案 C：PySide Mission Control 在 Stage 1 中消费 V4 事件的只读 replay overlay。

Stage 1 包括：
- 通过 HTTP GET `/replay` 一次性读取或轮询 replay buffer。
- 如果 gateway 不可用，读取可用的本地 V4 审计事件文件。
- 将 V4 event envelope 规范化为 PySide view model overlay。
- 在 UI 文案中显示来源标签：
  - `REAL_PYTHON_SNAPSHOT`
  - `V4_REPLAY_EVENT`
  - `LOCAL_EVENT_FILE`
  - `FALLBACK`
  - `MISSING`
- 把 documentary/council/counterfactual/learning 事件显示为观察与审计数据。

Stage 1 排除：
- live WebSocket subscription。
- execution control。
- order placement。
- learning promotion。
- strategy mutation。
- OKX calls。
- Python Trade Engine calls。
- 任何 UI 到 backend/trading/runtime 的命令。

## 数据所有权

- Python `MissionControlReader` 仍是现有运行快照的基础来源。
- V4 Replay Adapter 是 documentary / council / counterfactual / learning 的 overlay 来源。
- 如果 Python snapshot 与 V4 replay 信息冲突，UI 必须通过 source label 暴露来源，而不是隐藏冲突。
- V4 replay overlay 不拥有交易状态，不拥有策略参数，不拥有执行权限。

## 安全边界

Stage 1 必须满足：
- no trade execution path。
- no backend command emission。
- no mutation of live strategy。
- no write-back to V4 backend。
- no OKX integration。
- no Python Trade Engine integration。
- no approval of `EXECUTION_CANDIDATE`。
- `EXECUTION_CANDIDATE` 和 `EXECUTION_INTENT` 只能作为 audit / observation 数据显示。

现有 PySide `MissionControlReader` 曾包含 OKX 读取路径。为了满足本 ADR，桌面观察台默认不得主动调用 OKX；如未来需要重新启用任何 OKX 读取，必须明确说明它仍是只读 market/account observation，并接受单独安全审查。

## 失败行为

如果 gateway 失败：
- UI 保持可用。
- 显示 degraded source status。
- 保留本进程内上一次成功的 V4 overlay。
- 如果没有缓存，则尝试本地事件文件。
- 如果本地事件也不可用，则回落到 Python snapshot 和现有 fallback。
- 失败不得 crash UI。
- 失败不得触发交易、策略更新、学习推广或 OKX 请求。

## Stage 2 Note

Stage 2 可以在未来增加 live WebSocket adapter，但必须新建或更新 ADR，并经过人工确认。本次 Stage 1 禁止实现 WebSocket 订阅。

## 影响（Consequences）

优点：
- PySide 桌面开始显示真实 V4 replay / audit 数据。
- Council、反事实、学习审计不再只依赖静态 fallback。
- 观察链路与执行链路保持隔离。
- Gateway 不可用时仍能降级运行。

风险：
- 用户可能误读 `EXECUTION_CANDIDATE` 为执行许可，因此 UI 文案必须标注 audit only。
- Replay buffer 为空时，PySide 仍可能显示旧缓存或本地 dry-run 审计文件，不代表实时状态。
- 未来实现 WebSocket 时容易越界，因此必须另行 ADR。

未来限制：
- Stage 1 adapter 不得新增 POST、WebSocket、命令队列或执行 API。
- 不得把 V4 event overlay 写回 Python runtime state。
- 不得把 replay data 用作交易决策输入。
- 不得在 UI 中加入交易按钮。

## 未来是否允许修改？

允许，但必须新增 ADR 或明确更新本 ADR 状态。

允许条件：
- 不违反 Constitution。
- 保持 PySide Mission Control 只读观察定位。
- 保持 `EXECUTION_CANDIDATE` audit-only。
- 不绕过 RiskSentinel、Safe Promotion Gate、人类批准或执行验证层。
- 对任何 WebSocket、执行、策略 mutation、学习 promotion 的新增能力都必须先获得人工确认。
