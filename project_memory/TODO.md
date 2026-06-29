# TODO

## V4.2 High Priority

- Review completed Stage 1 replay evidence: `reports/council_execution/stage1_replay_2026-06-28T13-05-27-241Z/verification-summary.md`.
- Run rollback drill for `runtime/council_execution_kill_switch.json` and record the drill report.
- Verify V4.2 frontend stream rendering for `AGENT_PROPOSAL`, `COUNCIL_VOTE`, `RISK_VETO`, `ARBITER_DECISION`, blocked `EXECUTION_CANDIDATE`, and dry-run `EXECUTION_INTENT`.
- Confirm V4.2 `EXECUTION_CANDIDATE` remains `shadow_mode=true` and `approved_for_live=false` in runtime events.
- Confirm every `EXECUTION_INTENT` remains `dry_run=true`, `execution_allowed=false`, and `approved_for_live=false`.
- Keep V4.2 isolated from Python Trade Engine and OKX order execution. Stage 2 simulated trading requires new explicit human approval after Stage 1 evidence.
- Review npm audit findings for Vite/esbuild in a separate dependency-maintenance task.

## 高优先级

- 给 Project Memory 增加强制 preflight / CI，防止开发结束忘记更新。
- 为 Mission Control 增加轻量 UI 回归验证。
- 等待用户确认后，重启 Mission Control / supervisor / Dual Core V3.1 sampling strategy，使异常分类与 API 降级冷却优化进入运行态。
- 整理 Dual Core V3.1 运行命令和参数说明。
- 准备 Python 3.12 + pytest 开发环境。
- 排查 PySide / Qt 与 dashboard 测试混跑时的退出码异常。
- 增加运行态健康检查摘要，定期复核 Mission Control、supervisor 和 sampling strategy 是否仍在更新。

## 中优先级

- 标准化 BrainLog 事件字段。
- 补充 API_MAP 中 OKX 私有下单、撤单、杠杆接口的完整字段说明。
- 将 ResearchAgent 的策略建议展示到 Mission Control 更清晰的位置。
- 为 shadow 参数候选增加可读评分卡。
- 整理 reports 目录中的关键报告索引。

## 低优先级

- 清理旧 desktop 终端中与当前 Mission Control 理念冲突的按钮文案。
- 给 `project_memory/` 增加模板文件。
- 统一中英文术语。
- 增加更多 Mermaid 架构图。
