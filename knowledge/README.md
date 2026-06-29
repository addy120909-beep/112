# Knowledge Base

Knowledge Base 是 Mission Control / AI Trading Research Platform 的唯一可信知识来源。

任何 Agent、Prompt、AI 和开发工作必须优先引用 Knowledge Base。禁止凭记忆回答，禁止重复解释，禁止同一个概念出现多个版本。

## 定位

Knowledge Base 保存项目内稳定概念、术语、指标、模块、Agent、数据、风险、部署和运行知识。

它与其他长期文档的关系：

- `CONSTITUTION.md`：最高规则。
- `project_memory/ARCHITECTURE.md`：系统蓝图。
- `docs/adr/`：重要架构决策记录。
- `knowledge/`：统一概念和可复用知识。
- `project_memory/`：项目状态、规则、下一步和会话记忆。

## 维护方式

- 新概念必须先建立知识文档，再开发代码。
- 已有概念必须先更新对应知识文档，再修改实现或 Prompt。
- 如果知识变化涉及重大设计决策，必须新增 ADR。
- 如果知识与 Constitution 冲突，以 Constitution 为准，停止开发并等待人工确认。
- 如果知识与 Architecture 冲突，先提出 Architecture 修改方案。

## 引用规则

任何 Agent 开发前：

1. 读取 `CONSTITUTION.md`。
2. 读取 `project_memory/ARCHITECTURE.md`。
3. 查询 `knowledge/` 中相关概念。
4. 如涉及重大决策，查询 `docs/adr/`。
5. 再开始设计或开发。

任何 Prompt 编写：

- 必须引用相关知识文档。
- 不得覆盖 Constitution。
- 不得创造与 Knowledge Base 冲突的新定义。

任何 AI 回答：

- 优先引用 Knowledge Base。
- 不确定时说明未知并建议补充知识文档。
- 不得凭记忆解释项目内已有概念。

## 更新规则

每次新增或修改知识文档时，必须同步更新：

- 本 README 的分类说明（如新增分类）。
- `project_memory/CURRENT_STATUS.md`。
- `project_memory/NEXT_TASK.md`。
- `project_memory/CHANGELOG.md`。
- `HANDOFF.md`。
- `project_memory/SESSION_SUMMARIES/YYYY-MM-DD-session.md`。

## 一级分类

- `market/`：市场结构、标的、成交、波动、资金费率等。
- `exchange/`：OKX API、WebSocket、账户、仓位、订单、杠杆等。
- `strategy/`：指标、入场、出场、仓位、止损、止盈等。
- `risk/`：风险评分、VaR、CVaR、回撤、风险预算等。
- `ai/`：AI 思考、证据、信心、学习、优化、记忆等。
- `architecture/`：架构概念与模式。
- `agents/`：Agent 职责和边界。
- `mission_control/`：Mission Control 各视图和信息设计。
- `database/`：TradeMemory、MarketSnapshot、日志、报告等。
- `backtest/`：回测指标和评价方法。
- `statistics/`：概率、贝叶斯、采样、置信区间等。
- `python/`：Python 工程实践。
- `deployment/`：Windows、Linux、Docker、云部署、备份等。

## 版本历史

- 2026-06-28：建立 Knowledge Base 目录、README 和首批知识条目，并正式启用为项目唯一可信知识来源。
