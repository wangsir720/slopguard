#!/usr/bin/env python3
"""slopguard MCP Server（零第三方依赖，stdio JSON-RPC 2.0）。

定位（工具层）：把同一套确定性内核暴露成 Agent 可调用的工具，
让 Claude Code / Codex / OpenCode / QClaw 在「用户要点发送/提交」这一步
自动发现并调用，而不是让人打开网页工作台。Web 页只是门面，工具层才是产品。

工具：
  - guard_check   单条发前体检（回指 + 依据 + 改法 + 保留边界）
  - guard_eval    批量统计（拦截率 / Top 规则）
  - guard_regress 与基线比对（回归门）
  - guard_packs   列出可用规则包

输出：MCP 2025-06-18 结构化输出（structuredContent = 原生 dict），Agent 可直接
消费，无需从 text 里解析 JSON；content 保留给只读 text 的旧客户端，两者同源。

配置（Claude Desktop / Cursor / Codex 的 mcp 配置）：
  {"mcpServers": {"slopguard": {"command": "python", "args": ["/abs/path/mcp_server.py"]}}}
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import slopguard as sg

PROTOCOL_VERSION = "2025-06-18"

TOOLS = [
    {
        "name": "guard_check",
        "description": "对一段中文 B 端对外文案做发前体检，返回分数、判定、逐条回指原句、依据、改法与保留边界，以及可自动替换时的确定性改写。只判形式与套话，不判语义、不补造事实。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "待检文本"},
                "pack": {"type": "string", "description": "规则包路径，默认 b2b-resume.json"},
                "allow_person": {"type": "boolean", "description": "豁免第一人称规则，默认 false", "default": False},
            },
            "required": ["text"],
        },
    },
    {
        "name": "guard_eval",
        "description": "批量评测多个文本，返回均分、拦截率与 Top 命中规则。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "texts": {"type": "array", "items": {"type": "string"}, "description": "待检文本数组"},
                "pack": {"type": "string", "description": "规则包路径"},
                "allow_person": {"type": "boolean", "default": False},
            },
            "required": ["texts"],
        },
    },
    {
        "name": "guard_regress",
        "description": "对一组文本与基线分数比对，检测规则或文案改动是否引入回退。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "baseline": {"type": "array", "description": "基线数组，元素含 name/score/verdict"},
                "texts": {"type": "array", "items": {"type": "object", "description": "元素含 name/text"}},
                "pack": {"type": "string", "description": "规则包路径"},
                "allow_person": {"type": "boolean", "default": False},
            },
            "required": ["baseline", "texts"],
        },
    },
    {
        "name": "guard_packs",
        "description": "列出 rules/ 目录下的可用规则包及版本、规则数。",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _pack(path):
    return sg.load_pack(path) if path else sg.load_pack()


def _dispatch(name, args):
    pack = _pack(args.get("pack"))
    allow = bool(args.get("allow_person", False))
    if name == "guard_check":
        return sg.check(args["text"], pack, allow)
    if name == "guard_eval":
        rows = [{"name": "t%d" % i, **sg.check(t, pack, allow)} for i, t in enumerate(args["texts"])]
        total = len(rows)
        vc = {"pass": 0, "review": 0, "fail": 0}
        rc = {}
        for r in rows:
            vc[r["verdict"]] += 1
            for h in r["hits"]:
                rc[h["rule_id"]] = rc.get(h["rule_id"], 0) + len(h["spans"])
        return {
            "total": total,
            "avg_score": round(sum(r["score"] for r in rows) / total, 1) if total else 0,
            "pass": vc["pass"], "review": vc["review"], "fail": vc["fail"],
            "block_rate": round(vc["fail"] * 100.0 / total, 1) if total else 0,
            "top_rules": [{"rule_id": k, "hits": v} for k, v in sorted(rc.items(), key=lambda x: -x[1])],
        }
    if name == "guard_regress":
        base_map = {x["name"]: x for x in args["baseline"]}
        drift = []
        for item in args["texts"]:
            r = {"name": item["name"], **sg.check(item["text"], pack, allow)}
            b = base_map.get(r["name"])
            if not b:
                drift.append({"name": r["name"], "change": "新增样本"})
            elif r["score"] != b["score"] or r["verdict"] != b["verdict"]:
                drift.append({"name": r["name"], "score_delta": r["score"] - b["score"],
                              "verdict": "%s→%s" % (b["verdict"], r["verdict"])})
        return {"samples": len(args["texts"]), "drift_count": len(drift), "drift": drift}
    if name == "guard_packs":
        out = []
        rules_dir = sg.RULES_DIR
        for f in sorted(os.listdir(rules_dir)):
            if f.endswith(".json"):
                p = sg.load_pack(os.path.join(rules_dir, f))
                out.append({"file": f, "pack": p["pack"], "version": p["version"],
                            "name": p["name"], "rules": len(p["rules"])})
        return {"packs": out}
    raise ValueError("未知工具: %s" % name)


def handle(msg):
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "slopguard", "version": "0.2.0"},
        }}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params", {})
        try:
            res = _dispatch(p["name"], p.get("arguments", {}))
            # 结构化输出：Agent 可直接读 structuredContent，无需解析 text 里的 JSON 字符串；
            # content 保留给只读 text 的旧客户端，两者同源、逐字段一致（0 漂移）。
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}],
                "structuredContent": res,
                "isError": False,
            }}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": "error: %s" % str(e)}],
                "isError": True,
            }}
    if mid is not None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found"}}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
