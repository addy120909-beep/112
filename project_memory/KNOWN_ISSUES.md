# Known Issues

## PowerShell 中文显示

现象：PowerShell 未设置 UTF-8 时，读取中文文件可能显示乱码。

处理：已新增 `scripts/use_utf8_console.ps1` 和 `scripts/check_project_status.ps1`。用 UTF-8 读取后，根目录 `CHANGELOG.md`、dashboard、desktop、mission_control 目标文件中文正常。

建议：新会话若看到中文乱码，先执行 `. .\scripts\use_utf8_console.ps1`。

## 后台进程状态需定期复核

现象：2026-06-28 13:00:52 已确认 Mission Control、Dual Core supervisor、Dual Core V3.1 sampling strategy 正在运行，且 runtime state 与 events 日志仍在更新。但后台进程状态会随系统重启、异常退出或人工操作变化。

影响：如果只读旧状态文件，未来仍可能误判策略是否真实运行。

建议：下一次涉及策略运行前，继续只读检查进程、runtime state、events 日志最新时间；如需确认 OKX 模拟盘持仓，必须先说明会进行网络/API 只读检查并获得必要权限。

## 运行中进程尚未加载最新异常优化

现象：2026-06-28 已修复 Mission Control 异常分类，并为 Dual Core V3.1 增加 API 降级冷却与订单簿失败保守成本。但当前 supervisor 和 sampling strategy 是在修改前启动的。

影响：代码已通过验证，但运行中策略进程不会自动加载新逻辑。

建议：等待用户人工确认后，再重启 Mission Control / supervisor / sampling strategy；不要由 AI 自动重启。

## 已修复：异常中心误报风控等待原因

现象：Mission Control 曾通过关键词统计异常，可能把 `engle_granger_failed`、`cointegration_filter_failed` 等正常风控等待原因计入异常。

影响：用户会看到 API / 交易异常数量偏高，误以为策略执行故障。

处理：已改为基于事件类型和错误字段分类，只把真实 API、WebSocket、线程、交易执行和风险故障计入异常中心。

## `git` 不可用

现象：本次执行 `git status --short` 失败，提示 git 未识别。

影响：无法通过 git 直接确认工作区变更。

建议：需要版本控制信息时，先安装/定位 git，或通过文件清单人工核对。`scripts/check_project_status.ps1` 会明确报告此状态。

## npm audit reports Vite / esbuild development-server vulnerabilities

Phenomenon: after installing the V4 TypeScript monorepo dependencies, `npm audit --audit-level=moderate` reports 2 findings through Vite/esbuild.

Impact: the advisory concerns the development server dependency chain. The proposed fix is `npm audit fix --force`, which would install a breaking Vite major-version upgrade.

Current decision: do not run `npm audit fix --force` inside the ADR-0015 bridge implementation because it is unrelated and may create frontend build churn.

Suggested follow-up: handle as a separate dependency-maintenance task: review Vite upgrade path, run frontend build/UI smoke checks, and update lockfile intentionally.

## `pytest` 未安装

现象：`python -m pytest ...` 失败，提示 `No module named pytest`。当前 `python` 是 3.11.9，而 `pyproject.toml` 声明项目需要 Python >=3.12。

影响：无法使用 pytest 入口运行测试；部分 Python 3.12 语义未来可能在 3.11 下不兼容。

建议：后续准备 Python 3.12 环境并安装 dev 依赖。当前相关测试可临时用 `python -m unittest ...` 运行。

## PySide / Qt 组合测试退出码异常

现象：`python -m unittest tests.test_mission_control tests.test_dashboard_backend tests.test_desktop_client` 曾输出 `OK`，但 PowerShell `$LASTEXITCODE=-1073740791`。

影响：混合 dashboard 和 PySide desktop 测试时，测试结果可能通过但进程退出阶段返回异常码。

建议：临时分开运行：

```powershell
python -m unittest tests.test_mission_control tests.test_dashboard_backend
python -m unittest tests.test_desktop_client
```

两条命令当前均通过且退出码为 0。

## 实盘风险

现象：项目包含 production 脚本和 OKX 私有接口。

影响：误配置可能带来真实资金风险。

建议：保持默认模拟盘；实盘必须人工确认。

## Project Memory 目前靠规范执行

现象：已有 `scripts/check_project_status.ps1` 轻量检查，但尚无自动 preflight / CI 强制每次结束更新 Memory。

影响：未来会话可能忘记更新长期记忆。

建议：增加脚本检查当天 `CURRENT_STATUS`、`NEXT_TASK`、`CHANGELOG`、`SESSION_SUMMARIES` 是否更新。
## 已修复：V4.2 Node Toolchain Not Available In Current Shell

Phenomenon: `node` and `npm` were not available in PATH, and no bundled workspace Node runtime was configured.

Impact: V4.2 TypeScript typecheck, build, dev server, and self-tests could not be executed locally.

Resolution: project-local portable Node.js v20.20.2 / npm 10.8.2 was installed under `.tools/`. Use a command-local PATH prefix when running npm commands if system PATH still lacks Node.

Current verification: `npm run typecheck`, `npm run selftest:council -w backend`, `npm run selftest:learning -w backend`, `npm run selftest:bridge -w backend`, and `npm run build` passed.
