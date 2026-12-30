# slopguard Webhook 接入文档（L3 · 任意系统可调用）

> **一句话**：POST 一段文本过来，返回「放不放行 / 命中什么 / 回指原句 / 怎么改 / 保留边界 / 确定性改写」。
> 零第三方依赖（Python 标准库），与 CLI、MCP 共用同一套确定性内核。**不用打开网页，也不用先接 MCP。**

```
你的系统（APP / SaaS / 企业系统 / 工作流 / 客服后台）
        │  POST /check  {"text": "..."}
        ▼
slopguard webhook_server.py（L3 嵌入层）
        ▼
slopguard 确定性内核（同一套规则包 b2b-resume v0.2.0，10 条规则 / 7 维度）
```

## 1. 30 秒跑起来

```bash
python webhook_server.py --host 127.0.0.1 --port 8787
# 可选鉴权：SLOPGUARD_TOKEN=your-secret python webhook_server.py --port 8787

curl -s http://127.0.0.1:8787/check -H "Content-Type: application/json" \
  -d '{"text":"其实这个方案非常深度，赋能了整个生态"}'
```

返回（节选，实测输出）：

```json
{
  "ok": true,
  "data": {
    "score": 20, "verdict": "fail", "label": "拦截",
    "hit_count": 4, "rule_count": 4,
    "hits": [
      {"rule_id": "S-ADJ-01", "title": "空泛形容词", "severity": 3,
       "spans": ["深度"], "pos": [8], "deduct": 25,
       "why": "空泛形容词没有可核验口径，面试与评审一追问就穿帮",
       "fix": "用三种硬句式替代：硬决定句／边界句／口径句",
       "keep": "行业固定术语或原文有明确对象与数字支撑时保留"}
    ],
    "dims": {"connectives": 1, "antithesis": 0, "dash": 0, "emotion": 1,
             "adjectives": 1, "cliche": 1, "person": 0},
    "rewrite": "这个方案非常深度，赋能了整个生态",
    "rewrite_changed": true, "rewrite_score": 35,
    "rewrite_note": "确定性替换（可提分）",
    "chars": 18, "pack": "b2b-resume", "pack_version": "0.2.0"
  }
}
```

## 2. 端点

| 方法 & 路径 | 作用 | 请求体（JSON） |
|---|---|---|
| `GET /health` | 健康检查 | — |
| `GET /usage` | 端点 / 判定阈值 / 边界说明 | — |
| `GET /packs` | 列出可用规则包（文件名 / 版本 / 规则数） | — |
| `GET /stats` | 审计统计（请求数 / 判定分布 / 均分 / 命中数 / 规则包分布） | — |
| `POST /stats/reset` | 清零统计 | `{}` |
| `POST /check` | 单条发前体检 | `{"text": "…", "pack": "b2b-resume", "allow_person": false}` |
| `POST /eval` | 批量统计（均分 / 拦截率 / Top 规则） | `{"texts": ["…", "…"], "pack": "b2b-resume"}` |
| `POST /regress` | 回归门（与基线比对漂移是否 0） | `{"baseline": [{"name":"a","score":100,"verdict":"pass"}], "texts": [{"name":"a","text":"…"}]}` |

- 响应统一信封：成功 `{"ok": true, "data": {...}}`，失败 `{"ok": false, "error": "…"}`。
- 判定阈值：`pass` ≥ 80（放行）· `review` 60–79（待复核）· `fail` < 60（拦截）。
- `pack` 可传包名（`b2b-resume` / `presales` / `cs-reply`）或文件名，省略走默认包。
- `allow_person: true` 豁免第一人称规则（口语、客服、邮件场景用；`cs-reply` 包本身不含第一人称规则）。
- 文本上限 8000 字；请求体上限 2MB。

## 2.1 三套规则包

| `pack` | 版本 | 规则 / 维度 | 适用文本 |
|---|---|---|---|
| `b2b-resume`（默认） | 0.2.0 | 10 / 7 | 简历、方案、售前材料、客户邮件 |
| `presales` | 0.1.0 | 11 / 9 | 售前方案、客户邮件、答疑、报价（新增「无证据承诺」「绝对化用语」） |
| `cs-reply` | 0.1.0 | 8 / 8 | 客服回复、FAQ、工单回执（新增「模板化开场」「空道歉无动作」「推诿式表达」） |

```bash
curl -s http://127.0.0.1:8787/check -H "Content-Type: application/json" \
  -d '{"text":"我们保证一定能全面赋能，绝对是最优的方案","pack":"presales"}'
# → 实测 20 字 / 2 分 / 拦截；命中 P-PRO-01 无证据承诺、P-ADJ-01、P-CLI-01、P-ABS-01、P-PER-01（5 条规则 8 处）

curl -s http://127.0.0.1:8787/check -H "Content-Type: application/json" \
  -d '{"text":"亲亲，非常抱歉，请您理解，这个不是我们的问题","pack":"cs-reply"}'
# → 实测 22 字 / 52 分 / 拦截；命中 C-PUSH-01 推诿式表达、C-MECH-01 模板化开场、C-APO-01 空道歉无动作（3 条规则 4 处）
```

## 2.2 审计统计 `GET /stats`

给「这套门禁到底拦了多少、拦在哪」一个可核对的数，不需要自己再写埋点：

```bash
curl -s http://127.0.0.1:8787/stats | python -m json.tool
```

```json
{"ok": true, "data": {
  "service": "slopguard", "since": "2026-12-30T22:10:03+08:00", "uptime_seconds": 42.7,
  "requests": {"total": 5, "check": 3, "eval": 1, "regress": 1, "errors": 0},
  "checks": {"count": 3, "verdicts": {"pass": 1, "review": 0, "fail": 2},
             "avg_score": 40.0, "min_score": 0, "max_score": 100,
             "avg_hits": 4.67, "total_chars": 61, "pass_rate": 33.3},
  "evals": {"count": 1, "texts": 2, "verdicts": {"pass": 1, "review": 0, "fail": 1}, "avg_block_rate": 50.0},
  "regress": {"count": 1, "samples": 1, "drift_total": 0, "drift_rate": 0.0},
  "by_pack": {"b2b-resume": 3, "presales": 1, "cs-reply": 1},
  "last": {"at": "…", "endpoint": "/check", "pack": "presales", "verdict": "fail", "score": 0, "hit_count": 6, "chars": 20},
  "privacy": "只统计聚合计数与分数；不保存待检原文、不保存调用方 IP、不保存请求头。"
}}
```

口径与边界：
- **只记聚合**：请求数、判定分布、均分、命中数、字数、各规则包调用数、最后一条的元信息
- **不记内容**：不保存待检原文、不保存调用方 IP、不保存请求头 —— 所以 `/stats` 可以直接给业务方看
- 开启鉴权时 `/stats` 与 `/stats/reset` 都需带令牌
- 加 `--stats-file stats.json`（或 `SLOPGUARD_STATS_FILE`）落盘，重启后统计不丢；`POST /stats/reset` 清零


## 3. 鉴权（可选）

启动时设 `SLOPGUARD_TOKEN=…`（或 `--token …`）。开启后请求须带其一：

```
X-API-Key: your-secret
Authorization: Bearer your-secret
```

没带或带错 → `401 {"ok": false, "error": "unauthorized"}`。不设置则不校验（本地 / 内网使用）。
`/health` 与 `/usage` 不需要鉴权；`/packs`、`/stats`、`/stats/reset`、`/check`、`/eval`、`/regress` 需要。

## 4. 嵌入示例（发送前 hook）

```js
// 前端 / Node 侧：发送按钮前调一下
async function guardBeforeSend(text) {
  const r = await fetch("http://127.0.0.1:8787/check", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": TOKEN },
    body: JSON.stringify({ text, pack: "b2b-resume" }),
  }).then(r => r.json());
  if (!r.ok) throw new Error(r.error);
  if (r.data.verdict === "fail")   return { allow: false, data: r.data }; // 拦截，先改再发
  if (r.data.verdict === "review") return { allow: true, warn: true, data: r.data }; // 待复核
  return { allow: true, data: r.data }; // 放行
}
```

```python
import json, urllib.request

def guard_check(text, base="http://127.0.0.1:8787", token=None):
    req = urllib.request.Request(
        base + "/check",
        data=json.dumps({"text": text}, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 **(({"X-API-Key": token}) if token else {})},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]
```

## 5. 适用场景（从「简历 / 售前」扩大为：会发出去、会留痕、可能被截图或追问的正式文本）

| 大类 | 具体文本 |
|---|---|
| 求职 | 简历、自荐信、求职邮件、作品集文案 |
| 商务 / 售前 | 方案、报价说明、客户邮件、答疑、投标材料 |
| 汇报 | 周报、述职 / 晋升材料、OKR 自评、会议纪要、复盘 |
| 对外发布 | 公告、公众号、工作号朋友圈、招聘 JD、产品介绍 |
| 客服 | 话术模板、FAQ 回复 |
| 内部协同 | 评审意见、立项书、需求说明 |

> 一条判断标准：**「这句话发出去会不会被截图、被追问、被逐条核对」**——会，就值得过一遍门禁。

## 6. 不属于适用域时会怎样（不会误伤，也别当质量分）

日常闲聊、口头对话、纯数据、代码不在适用域。实测（b2b-resume v0.2.0）：

| 输入 | 结果 |
|---|---|
| `今天吃饭了没` | **100 分 · 放行 · 0 命中**（`未命中 AI 味规则`） |
| `今天吃饭了没，我刚吃完正准备出门` | **92 分 · 放行**，仅命中第一人称 `S-PER-01`（-8） |

- 100 分只表示「没命中 AI 味规则」，**不是**「这句话质量高」。
- 口语 / 客服场景传 `allow_person: true` 即可豁免第一人称。
- 门禁的职责是「拦下会出事的句子」，不是评价一切文本。

## 7. 错误码

| 状态码 | 含义 |
|---|---|
| 200 | 成功（`ok: true`） |
| 400 | JSON 不合法 / 缺字段 / 文本为空 / 超 8000 字 / 未知规则包 / 未知工具 |
| 401 | 令牌缺失或错误（仅开启鉴权时） |
| 404 | 路径不存在 |

## 8. 边界声明（写进任何接入文档都要带上）

只判形式与套话；**语义不打分**；不补造事实、不保证通过任何 AI 检测器；**不承诺收益**。
命中 = 待检提示，不是强制删除；「保留边界」（`keep`）字段给出什么情况下不该改。

## 9. 自检

```bash
python tests/test_webhook.py   # 12/12：health / packs / check 与 CLI 逐字段一致 / eval / regress / 400 / 404 / stats 聚合与隐私 / stats 按包 / stats reset / 鉴权
python tests/test_packs.py     # 8/8：presales 与 cs-reply 两包拦截与放行样例、CLI --pack、guard_packs 三包
```
