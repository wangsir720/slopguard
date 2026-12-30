# slopguard · 中文 B 端对外文案的发前质检门禁

> 把「这份简历/方案/客户邮件能不能发」做成**可机检、可回指、给改法、可回归**的确定性门禁。
> 零第三方依赖，Python 标准库即可。内核沿用 EvalDesk 的 `guard + regress`，场景聚焦中文 B 端职场文案。
> <!-- mcp-name: io.github.wangsir720/slopguard -->

## 三套规则包（同一内核，换场景不换代码）

| 规则包 | 版本 | 规则 / 维度 | 面向什么文本 | 增量能力 |
|---|---|---|---|---|
| `rules/b2b-resume.json`（默认） | 0.2.0 | 10 条 / 7 维 | 简历、方案、售前材料、客户邮件 | 基础形式规则 |
| `rules/presales.json` | 0.1.0 | 11 条 / 9 维 | 售前方案、客户邮件、答疑、报价说明 | **无证据承诺**（保证/一定能/百分百）、**绝对化用语**（最优/绝对/行业第一） |
| `rules/cs-reply.json` | 0.1.0 | 8 条 / 8 维 | 客服回复、FAQ、工单回执、话术模板 | **模板化开场**、**空道歉无动作**、**推诿式表达**（请您理解/请您自行）；默认不设第一人称规则 |

```bash
python slopguard.py --pack rules/presales.json check "我们保证一定能全面赋能，绝对是最优的方案"
python slopguard.py --pack rules/cs-reply.json check "亲亲，非常抱歉，请您理解，这个不是我们的问题"
```

## 实机演示

![slopguard 实机演示](dist/slopguard-demo.gif)

> 6 帧全部来自本地真实 CLI 运行（输入 → 逐句回指/依据/改法/保留边界 → 改写后放行 → 回归门 → 批量评测），无合成结果。

## 与市面 humanizer 的区别（定位，不是功能堆砌）

| | 泛化去 AI 味 Skill（Humanizer-zh / qu-ai-wei / deai-zh） | **slopguard** |
|---|---|---|
| 目标 | 把文章改得更像人写（改写型） | **发前能不能发 + 改完有没有改坏（门禁 / AI Evals）** |
| 场景 | 博客、文章、公文、社媒 | **简历、售前方案、客户邮件、汇报** |
| 输出 | 终稿（主观、不可回归） | 逐条回指 + 依据 + 改法 + **保留边界** + 分数 + **回归门** |
| 可核验 | 靠盲评/自评 | 确定性脚本，可复跑、可进 CI/Agent 工作流 |

**诚实口径**：命中=待检提示，不是强制删除（连接语/破折号按 2026-09 后行业共识只在无作用时提示）；只判形式与套话、语义不打分；不补造数字、不改确定程度（可能≠一定）、不保证通过任何 AI 检测器。

## 四种形态（一键上手）

> PyPI 发行名是 `slopguard-zh`（`slopguard` 与已存在的 `slop-guard` 归一化后同名，被 PyPI 拒收）；装完命令行仍叫 `slopguard` / `slopguard-mcp` / `slopguard-webhook`。
> `pip install slopguard-zh`

```bash
# 1) Skill：Claude Code / Codex / Cursor
npx skills add wangsir720/slopguard

# 2) MCP Server：任意 MCP 客户端（暴露 guard_check / guard_eval / guard_regress / guard_packs）
#    {"mcpServers": {"slopguard": {"command": "python", "args": ["/abs/path/slopguard/mcp_server.py"]}}}

# 3) Webhook（L3 嵌入层）：任意系统 POST 即用，不用打开网页、不用先接 MCP
python webhook_server.py --port 8787
#    POST http://127.0.0.1:8787/check  {"text":"..."}  →  与 CLI / MCP 同源输出
#    详见 WEBHOOK接入文档.md

# 4) 通用提示词：任意 AI 对话粘贴 QUICKSTART.md 即用
#    dist/slopguard.skill 可一键上传 Claude.ai / Desktop
```

## 第一份实测（before / after，b2b-resume v0.2.0）

| 样本 | 分数 | 判定 | 说明 |
|---|---|---|---|
| `examples/before.txt`（211 字典型 AI 味） | 见 `examples/baseline.json` | 拦截 | 空泛形容词、AI 套话、对偶、连接语、破折号、口语动词、情绪词、第一人称 |
| `examples/after.txt`（114 字名词化陈述） | 100 | 放行 | 无命中 |

回指示例：`[S-ANT-01] 回指「不是简单的工具堆叠，而是」→ 依据「对偶是 AI 与营销文案的高频节奏模板」→ 改法「直接陈述结论」→ 保留边界「事实纠错/范围排除时不改」`。

## 命令

```bash
python slopguard.py check "文本"                    # 单条体检
python slopguard.py check file.txt                  # 单文件
python slopguard.py eval examples/                  # 批量统计：拦截率 / Top 规则
python slopguard.py --json check examples/ > baseline.json
python slopguard.py regress baseline.json examples/ # 回归门
python slopguard.py check file.txt --allow-person   # 豁免第一人称
python slopguard.py check file.txt --pack rules/<场景包>.json
python pack.py                                      # 生成 dist/slopguard.skill 一键包
```

## 自检
- `python tests/test_slopguard.py` → 7/7（判定 / 回指 / 确定性 / 自动改写提分 / 保留边界 / 人称豁免 / 回归无漂移）
- `python tests/test_mcp.py` → 6/6（initialize / tools/list / guard_check / guard_eval / guard_packs / guard_regress）
- `python tests/test_webhook.py` → 12/12（health / packs / check 与 CLI 逐字段一致 / eval / regress / 400 / 404 / **stats 聚合与隐私口径** / **stats 按包计数** / **stats reset** / 鉴权）
- `python tests/test_packs.py` → 8/8（presales 与 cs-reply 两包元数据 / 拦截样例 / 放行样例 / 人称豁免 / CLI `--pack` / guard_packs 列出三包）

## 目录
- `slopguard.py`：零依赖 CLI（check / eval / regress）
- `mcp_server.py`：零依赖 MCP Server（stdio JSON-RPC）
- `webhook_server.py`：零依赖 HTTP Webhook 服务（L3 嵌入层，`/check` `/eval` `/regress` `/packs` `/health` `/stats`）
- `SKILL.md`：Agent 原生入口；`agents/openai.yaml`：Codex/ChatGPT 元数据
- `WEBHOOK接入文档.md`：给任何系统按文档 POST 接入的说明（含鉴权、示例、适用域、统计口径）
- `rules/b2b-resume.json`：默认包（10 条规则 / 7 维度）
- `rules/presales.json`：售前包（11 条规则 / 9 维度）；`rules/cs-reply.json`：客服包（8 条规则 / 8 维度）
- `QUICKSTART.md` + `pack.py` + `dist/slopguard.skill`：分发
- `server.json`：MCP Registry 发布元数据（待 PyPI 包就绪后 `mcp-publisher publish`）
- `examples/` + `tests/`

## 审计统计（`/stats`）

Webhook 内置聚合统计，给「这套门禁到底拦下了多少、拦在哪」一个可核对的数：

```bash
curl -s http://127.0.0.1:8787/stats | python -m json.tool
# requests.total / check / eval / regress / errors
# checks.verdicts{p pass, review, fail} / avg_score / min_score / max_score / avg_hits / total_chars
# evals.texts / avg_block_rate ；regress.drift_total / drift_rate ；by_pack 各包调用数
```

- 只记聚合计数与分数：**不保存待检原文、不保存调用方 IP、不保存请求头**
- `POST /stats/reset` 清零；`--stats-file stats.json` 可落盘，重启不丢


## 与 EvalDesk Web 台的关系
同一确定性内核的两种外壳：`slopguard`（Skill/CLI/MCP，主战场，拿真实复用）＋ 魔搭创空间 EvalDesk Web 台（演示门面 + 可视化回归工作台，保留）。

## 许可

- 仓库根 `LICENSE`：EvalDesk 开源许可协议 v1.0（适用于代码本体，限制同类多租户 SaaS 托管）。
- 技能包 `SKILL.md` 及其分发副本（`dist/slopguard/`、ClawHub 上架件）按 **MIT-0** 分发，便于在 OpenClaw / ClawHub 等技能市场被安装与二次分发。

## 作者
王立斌 @wangsir720 · GitHub https://github.com/wangsir720/slopguard · Gitee https://gitee.com/binliwang/slopguard

故事与自证见 [STORY.md](STORY.md)（本篇故事文本经 slopguard 自身检查 100 分 / 0 命中）。
