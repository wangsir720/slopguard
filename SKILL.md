---
name: slopguard
version: "0.2.0"
license: MIT-0
description: 中文 B 端对外文案（简历、方案、售前材料、客户邮件、汇报）的发前体检 Skill。在用户要点发送/提交前，按「回读 → 逐句回指 → 确定性改写 → 回归门」四步跑完，回指到具体原句、给依据与改法、标保留边界，确定性替换只做可保证准确的替换、改不动转人工。触发词：发前检查、发前体检、文案体检、简历措辞、检查 AI 味、去 AI 味、改得专业点、slop、guard_check、别让 AI 自己验收。
---

# slopguard · 发前 AI 味体检

> **主钩子：AI 帮你写的话，别让 AI 自己验收。**

把「这份对外文案能不能发」做成可机检、可回指、给改法、可回归的确定性流程。零第三方依赖，Python 标准库即可。**只在发送/提交前触发**，不是通用改写器，也不是"再套一个大模型评审"。

## 何时触发

- 简历、售前方案、客户邮件、汇报、对外文案**即将发送/提交前**
- 用户说「发前检查」「文案体检」「简历措辞优化」「检查下是不是太 AI」

## 标准流程（四步，按序执行）

> 这是 Skill 相对 MCP 工具层的核心价值：**把"怎么用工具做完一件事"编排成稳定流程**。每一步的输入、输出、验收标准都写死，不满意就停在这一步，不静默跳过。

### 第 1 步 · 回读（Read-back）
把待发文案按句切分，逐句过一遍，确认本段是"对外文本"而非代码/数据。
- 输入：待检文本或文件路径
- 输出：句子清单 + 总字数（按 Unicode 字符计）
- 验收：每个命中都能指回原文的下标（offset），不能只给总分

```bash
python <dir>/slopguard.py check "这段话——其实非常深度，赋能了整个生态"
python <dir>/slopguard.py check path/to/draft.txt
```

### 第 2 步 · 逐句回指（Cite）
对每一句给出：规则号 + 原文回指片段 + 依据（why）+ 改法（fix）+ 保留边界（keep）。
- **命中 = 待检提示，不是强制删除**；连接语、破折号按 2026-09 后行业共识只在无作用时提示
- 验收：每条命中都有原文片段与下标，没有"泛指这段有问题"的结论

### 第 3 步 · 确定性改写（Rewrite）
只执行规则包里 `auto_fix` 声明的、可保证准确的替换；改不动的明确建议人工处理。
- 输出：改写后全文 + 复评分（`_bare_score` 确定性复评）
- **边界**：不补造数字、不改确定程度（可能≠一定）、不保证通过任何 AI 检测器；语义质量不打分
- 验收：改写后复评分可复算，同一输入同一输出（0 漂移）

### 第 4 步 · 回归门（Regress）
改写后与基线比对，确认没有引入回退。
```bash
python <dir>/slopguard.py regress examples/baseline.json path/to/drafts/
```
- 输出：`drift_count` + 每条 drift 的分数差与判定变化
- 验收：`drift_count == 0` 才算这轮改动可发；非 0 则停在人工复核，不放行

## 入口（同一内核，四种形态）

```bash
python <dir>/slopguard.py eval path/to/drafts/            # 批量：拦截率 / Top 规则
python <dir>/slopguard.py check draft.txt --allow-person   # 豁免第一人称
python <dir>/slopguard.py check draft.txt --pack <dir>/rules/<场景包>.json
```

Agent 调用（MCP，stdio JSON-RPC 2.0）：
```bash
python <dir>/mcp_server.py
```
工具：`guard_check` / `guard_eval` / `guard_regress` / `guard_packs`。
返回 MCP 2025-06-18 `structuredContent`（原生 dict），Agent 可直接消费，无需解析 JSON 字符串；`content` 保留给旧客户端，两者同源。

配置示例：
```json
{"mcpServers": {"slopguard": {"command": "python", "args": ["/abs/path/mcp_server.py"]}}}
```

## 输出口径（必须如实转述，不夸大）

- 判定：100 起按严重度扣分，`>=80 放行`、`>=60 待复核`、其余 `拦截`
- 只判**形式与套话**，语义不打分；不补造数字、不改确定程度、不保证通过任何 AI 检测器
- 改不动的明确建议人工处理，不硬改

## 异常处理（失败时怎么做，不要静默）

| 情况 | 处理 |
|---|---|
| 文件路径不存在 / 编码错误 | 报错并停止，不猜测内容 |
| 规则包缺失或格式错误 | 报具体文件名，回退默认包前先告知用户 |
| `auto_fix` 与原文下标冲突 | 跳过该条替换，标为"需人工"，不强行替换 |
| `regress` 出现 drift | `drift_count` 非 0 时停止放行，回给人复核 |
| MCP 调用返回 `isError: true` | 把 error 原文转述，不说"已通过" |

## 规则包

`rules/` 下可插拔，三套（同一内核，换场景不换代码）：

| 包 | 版本 | 规则 / 维度 | 场景 |
|---|---|---|---|
| `b2b-resume.json`（默认） | 0.2.0 | 10 / 7 | 简历、方案、售前材料、客户邮件 |
| `presales.json` | 0.1.0 | 11 / 9 | 售前方案、客户邮件、答疑、报价说明（多「无证据承诺」「绝对化用语」） |
| `cs-reply.json` | 0.1.0 | 8 / 8 | 客服回复、FAQ、工单回执、话术模板（多「模板化开场」「空道歉」「推诿式表达」，无第一人称规则） |

每条含 `id/title/dimension/severity/words|regex/why/fix/keep/auto_fix`。换包：`--pack rules/<场景包>.json`；改完务必跑 `regress`。

