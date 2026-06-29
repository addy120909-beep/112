# Prompts

## 新会话启动 Prompt

```text
你是本项目的新 Codex 实例。不要立即写代码。

请先按顺序阅读：
1. project_memory/README.md
2. project_memory/CURRENT_STATUS.md
3. project_memory/NEXT_TASK.md
4. project_memory/DECISIONS.md
5. project_memory/RULES.md

读完后，用简短中文确认你理解：
- 项目目标
- 当前阶段
- 下一步任务
- 不能违反的规则

然后再开始执行 NEXT_TASK。
```

## 开发结束 Prompt

```text
本次开发结束前，请确认已经更新：
- project_memory/CURRENT_STATUS.md
- project_memory/NEXT_TASK.md
- project_memory/CHANGELOG.md
- project_memory/SESSION_SUMMARIES/YYYY-MM-DD-session.md

如果没有更新，不要宣布开发完成。
```

## 策略改动安全 Prompt

```text
本次如果涉及策略、下单、杠杆、止损、实盘、OKX API 私有接口：
- 先说明风险影响。
- 默认保持模拟盘。
- 不允许绕过 pending_approval。
- 不允许自动切换实盘。
- 修改后更新 DECISIONS / RULES / API_MAP 中受影响内容。
```

## Mission Control UI Prompt

```text
Mission Control 是 AI 量化观察台，不是交易软件。

任何 UI 改动必须服务于：
- AI 是否健康
- 是否赚钱
- 正在做什么
- 为什么这么做
- 风险在哪里
- 下一步准备做什么

禁止增加人工交易按钮。
```

