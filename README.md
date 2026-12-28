# slopguard · 中文 B 端对外文案的发前质检门禁

> 把「这份简历/方案/客户邮件能不能发」做成**可机检、可回指、给改法、可回归**的确定性门禁。
> 零第三方依赖，Python 标准库即可。内核沿用 EvalDesk 的 `guard + regress`，场景聚焦中文 B 端职场文案。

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

## 三种形态（一键上手）

```bash
# 1) Skill：Claude Code / Codex / Cursor
npx skills add wangsir720/slopguard

# 2) MCP Server：任意 MCP 客户端（暴露 guard_check / guard_eval / guard_regress / guard_packs）
#    {"mcpServers": {"slopguard": {"command": "python", "args": ["/abs/path/slopguard/mcp_server.py"]}}}

# 3) 通用提示词：任意 AI 对话粘贴 QUICKSTART.md 即用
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

## 目录
- `slopguard.py`：零依赖 CLI（check / eval / regress）
- `mcp_server.py`：零依赖 MCP Server（stdio JSON-RPC）
- `SKILL.md`：Agent 原生入口；`agents/openai.yaml`：Codex/ChatGPT 元数据
- `rules/b2b-resume.json`：可插拔场景规则包（10 条规则 / 7 维度，种子来自作者真实文案口径）
- `QUICKSTART.md` + `pack.py` + `dist/slopguard.skill`：三形态分发
- `examples/` + `tests/`

## 与 EvalDesk Web 台的关系
同一确定性内核的两种外壳：`slopguard`（Skill/CLI/MCP，主战场，拿真实复用）＋ 魔搭创空间 EvalDesk Web 台（演示门面 + 可视化回归工作台，保留）。

## 作者
王立斌 @wangsir720 · GitHub https://github.com/wangsir720/slopguard · Gitee https://gitee.com/binliwang/slopguard

故事与自证见 [STORY.md](STORY.md)（本篇故事文本经 slopguard 自身检查 100 分 / 0 命中）。
