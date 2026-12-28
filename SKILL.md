---
name: slopguard
description: 中文 B 端对外文案（简历、方案、售前材料、客户邮件、汇报）的发前质检门禁。逐句检查空泛形容词、AI 腔套话、对偶、口语连接语、破折号与情绪词，回指到具体原句、给依据与改法、标保留边界，并可跑回归门确认改动没有改坏。触发词：发前检查、文案体检、简历措辞、检查 AI 味、去 AI 味、改得专业点、slop、guard_check。
---

# slopguard · 发前 AI 味门禁

把「这份对外文案能不能发」做成**可机检、可回指、给改法、可回归**的确定性门禁。零第三方依赖，Python 标准库即可。

**定位（与泛化 humanizer 的区别）**：不做「替你重写成更口语」，而是做「**发布前质检 + 回归门**」——针对简历、方案、售前材料、客户邮件这类需要专业密度的中文 B 端文本，逐条回指、给依据与保留边界，改完一版可跑 `regress` 确认没有引入回退。

## 何时触发
- 简历、售前方案、客户邮件、汇报、对外文案发送/提交前
- 用户说「发前检查」「文案体检」「简历措辞优化」「检查下是不是太 AI」

## 怎么用
`<dir>` 为本 Skill 文件夹路径：

```bash
python <dir>/slopguard.py check "这段话——其实非常深度，赋能了整个生态"
python <dir>/slopguard.py check path/to/draft.txt
python <dir>/slopguard.py eval path/to/drafts/            # 拦截率 / Top 规则
python <dir>/slopguard.py regress examples/baseline.json path/to/drafts/  # 回归门
python <dir>/slopguard.py check draft.txt --allow-person  # 豁免第一人称
python <dir>/slopguard.py check draft.txt --pack <dir>/rules/<场景包>.json
```

也可用 MCP Server：`python <dir>/mcp_server.py`（stdio JSON-RPC），工具 `guard_check` / `guard_eval` / `guard_regress` / `guard_packs`。

## 输出口径（必须如实转述，不夸大）
- 每条命中：规则号、**原文回指片段**、依据、改法、**保留边界**
- 判定：100 起按严重度扣分，`>=80 放行`、`>=60 待复核`、其余 `拦截`
- **命中=待检提示，不是强制删除**：连接语、破折号等按 2026-09 后行业共识只在无作用时提示，保留边界已逐条写明
- **只判形式与套话，语义不打分；不补造数字、不改确定程度（可能≠一定）、不保证通过任何 AI 检测器**；改不动的明确建议人工处理

## 规则包
`rules/` 下可插拔，默认 `b2b-resume.json`（10 条规则 / 7 维度，种子来自作者真实使用的文案口径）。每条含 `id/title/dimension/severity/words|regex/why/fix/keep/auto_fix`。改完务必跑 `regress`。
