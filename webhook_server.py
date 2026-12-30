#!/usr/bin/env python3
"""slopguard Webhook Server（零第三方依赖，HTTP + JSON）。

L3 嵌入层：把同一套确定性内核包成标准 HTTP 入口，任何系统（APP / SaaS / 企业系统 /
工作流引擎 / 客服后台）按文档 POST 一段文案，即可拿到与 CLI、MCP 完全一致的结果。
不需要打开网页，也不需要先接 MCP 协议——「别人想接就能接」。

端点（POST，application/json）：
  POST /check     {"text": "...", "pack": "b2b-resume", "allow_person": false}
  POST /eval      {"texts": ["...", "..."], "pack": "b2b-resume"}
  POST /regress   {"baseline": [{"name":"a","score":100,"verdict":"pass"}],
                   "texts": [{"name":"a","text":"..."}]}
  GET  /packs     列出可用规则包
  GET  /health    健康检查
  GET  /usage     端点与边界说明
  GET  /stats     审计统计（聚合计数与分数，不保存原文）
  POST /stats/reset  清零统计（需鉴权开启时须带令牌）

鉴权（可选）：启动时设 SLOPGUARD_TOKEN 或 --token，请求须带
  X-API-Key: <token>   或   Authorization: Bearer <token>
不设置则不校验（本地/内网使用）。

启动：
  python webhook_server.py --host 127.0.0.1 --port 8787
  SLOPGUARD_TOKEN=secret python webhook_server.py --port 8787
  python webhook_server.py --port 8787 --stats-file stats.json   # 统计落盘，重启不丢

边界：只判形式与套话；语义不打分；不补造事实；不承诺收益。
统计口径：只记录聚合计数与分数（请求数 / 各判定数 / 均分 / 命中数 / 字数 / 规则包），
不保存待检原文，不保存调用方 IP，不保存请求头。
"""
import argparse
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mcp_server as mcp  # noqa: E402  （与 MCP 同源，复用同一 dispatch）
import slopguard as sg  # noqa: E402

VERSION = "0.2.0"
PROTOCOL = "webhook/1.0"
MAX_BODY = 2 * 1024 * 1024  # 2MB

USAGE = {
    "service": "slopguard",
    "version": VERSION,
    "protocol": PROTOCOL,
    "summary": "中文对外文案发前体检（确定性规则，零第三方依赖，与 CLI / MCP 同源）",
    "endpoints": {
        "POST /check": "单条发前体检；body 需含 text，可选 pack / allow_person",
        "POST /eval": "批量统计；body 需含 texts",
        "POST /regress": "回归门；body 需含 baseline、texts",
        "GET  /packs": "列出可用规则包",
        "GET  /health": "健康检查",
        "GET  /usage": "本说明",
        "GET  /stats": "审计统计：请求数 / 各判定数 / 均分 / 命中数 / 规则包分布（不含原文）",
        "POST /stats/reset": "清零统计（空 body 即可）",
    },
    "verdict": {"pass": ">= 80 放行", "review": "60 ~ 79 待复核", "fail": "< 60 拦截"},
    "auth": "可选：X-API-Key: <token> 或 Authorization: Bearer <token>",
    "boundary": "只判形式与套话；语义不打分；不补造事实；不承诺收益。",
    "privacy": "统计只保留聚合计数与分数；不保存待检原文、不保存调用方 IP。",
}

START_TS = time.time()
STATS_FILE = None
STATS_LOCK = threading.Lock()


def _now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _blank_stats():
    return {
        "since": _now_iso(),
        "requests": {"total": 0, "check": 0, "eval": 0, "regress": 0, "errors": 0},
        "checks": {"count": 0, "pass": 0, "review": 0, "fail": 0,
                   "score_sum": 0, "min_score": None, "max_score": None,
                   "hit_sum": 0, "chars_sum": 0},
        "evals": {"count": 0, "texts": 0, "pass": 0, "review": 0, "fail": 0, "block_rate_sum": 0.0},
        "regress": {"count": 0, "samples": 0, "drift_total": 0},
        "by_pack": {},
        "last": None,
    }


STATS = _blank_stats()


def _load_stats():
    """若指定了 --stats-file 且文件存在，则从磁盘恢复统计。"""
    if not STATS_FILE or not os.path.isfile(STATS_FILE):
        return
    try:
        with open(STATS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        blank = _blank_stats()
        for k, v in blank.items():
            if k in data:
                if isinstance(v, dict) and isinstance(data[k], dict):
                    v.update(data[k])
                else:
                    blank[k] = data[k]
        with STATS_LOCK:
            STATS.clear()
            STATS.update(blank)
    except Exception:
        pass  # 统计文件损坏不影响服务


def _flush_stats():
    if not STATS_FILE:
        return
    try:
        with STATS_LOCK:
            snapshot = json.dumps(STATS, ensure_ascii=False, indent=2)
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            f.write(snapshot)
    except Exception:
        pass


def _record_error():
    with STATS_LOCK:
        STATS["requests"]["errors"] += 1
    _flush_stats()


def _pack_key(pack_name, data):
    """统计里的规则包键：去掉 .json 与路径，缺省记 b2b-resume。"""
    key = (pack_name or data.get("pack") or "b2b-resume").strip()
    key = os.path.basename(key)
    return key[:-5] if key.endswith(".json") else key


def _record(endpoint, pack_name, data):
    """只记录聚合计数与分数，不落原文、不落 IP。"""
    with STATS_LOCK:
        r = STATS["requests"]
        r["total"] += 1
        r[endpoint] += 1
        key = _pack_key(pack_name, data)
        STATS["by_pack"][key] = STATS["by_pack"].get(key, 0) + 1
        if endpoint == "check":
            c = STATS["checks"]
            c["count"] += 1
            c[data["verdict"]] += 1
            sc = data["score"]
            c["score_sum"] += sc
            c["min_score"] = sc if c["min_score"] is None else min(c["min_score"], sc)
            c["max_score"] = sc if c["max_score"] is None else max(c["max_score"], sc)
            c["hit_sum"] += data["hit_count"]
            c["chars_sum"] += data["chars"]
            STATS["last"] = {"at": _now_iso(), "endpoint": "/check", "pack": data.get("pack", key),
                             "verdict": data["verdict"], "score": sc,
                             "hit_count": data["hit_count"], "chars": data["chars"]}
        elif endpoint == "eval":
            e = STATS["evals"]
            e["count"] += 1
            e["texts"] += data.get("total", 0)
            for k in ("pass", "review", "fail"):
                e[k] += data.get(k, 0)
            e["block_rate_sum"] += data.get("block_rate", 0) or 0
            STATS["last"] = {"at": _now_iso(), "endpoint": "/eval", "pack": key,
                             "total": data.get("total", 0), "avg_score": data.get("avg_score", 0),
                             "fail": data.get("fail", 0)}
        else:
            g = STATS["regress"]
            g["count"] += 1
            g["samples"] += data.get("samples", 0)
            g["drift_total"] += data.get("drift_count", 0)
            STATS["last"] = {"at": _now_iso(), "endpoint": "/regress", "pack": key,
                             "samples": data.get("samples", 0), "drift_count": data.get("drift_count", 0)}
    _flush_stats()


def _reset_stats():
    with STATS_LOCK:
        STATS.clear()
        STATS.update(_blank_stats())
    _flush_stats()


def _stats_view():
    with STATS_LOCK:
        s = json.loads(json.dumps(STATS))
    c, e, g = s["checks"], s["evals"], s["regress"]
    n = c["count"]
    return {
        "service": "slopguard",
        "since": s["since"],
        "uptime_seconds": round(time.time() - START_TS, 1),
        "requests": s["requests"],
        "checks": {
            "count": n,
            "verdicts": {"pass": c["pass"], "review": c["review"], "fail": c["fail"]},
            "avg_score": round(c["score_sum"] / n, 1) if n else None,
            "min_score": c["min_score"], "max_score": c["max_score"],
            "avg_hits": round(c["hit_sum"] / n, 2) if n else None,
            "total_chars": c["chars_sum"],
            "pass_rate": round(c["pass"] * 100.0 / n, 1) if n else None,
        },
        "evals": {
            "count": e["count"], "texts": e["texts"],
            "verdicts": {"pass": e["pass"], "review": e["review"], "fail": e["fail"]},
            "avg_block_rate": round(e["block_rate_sum"] / e["count"], 1) if e["count"] else None,
        },
        "regress": {
            "count": g["count"], "samples": g["samples"], "drift_total": g["drift_total"],
            "drift_rate": round(g["drift_total"] * 100.0 / g["samples"], 1) if g["samples"] else None,
        },
        "by_pack": s["by_pack"],
        "last": s["last"],
        "privacy": "只统计聚合计数与分数；不保存待检原文、不保存调用方 IP、不保存请求头。",
    }


def _pack_path(pack):
    """接受包名（b2b-resume / b2b-resume.json）或文件路径，返回绝对路径。"""
    if not pack:
        return None
    if os.path.isfile(pack):
        return pack
    cand = pack if pack.endswith(".json") else pack + ".json"
    path = os.path.join(sg.RULES_DIR, os.path.basename(cand))
    if not os.path.isfile(path):
        raise ValueError("未知规则包: %s" % pack)
    return path


def _call(tool, args, pack=None):
    args = dict(args or {})
    if pack:
        args["pack"] = _pack_path(pack)
    return mcp._dispatch(tool, args)


class Handler(BaseHTTPRequestHandler):
    server_version = "slopguard-webhook/" + VERSION
    token = None

    def log_message(self, fmt, *args):  # 精简 access log 到 stderr
        sys.stderr.write("[slopguard-webhook] " + (fmt % args) + "\n")

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _auth_ok(self):
        if not self.token:
            return True
        key = self.headers.get("X-API-Key") or ""
        if not key:
            auth = self.headers.get("Authorization") or ""
            if auth.lower().startswith("bearer "):
                key = auth[7:].strip()
        return key == self.token

    def _read_json(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > MAX_BODY:
            raise ValueError("body 过大（上限 2MB）")
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            raise ValueError("请求体不是合法 JSON")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/health":
            return self._send(200, {"ok": True, "service": "slopguard",
                                    "version": VERSION, "protocol": PROTOCOL})
        if path == "/usage":
            return self._send(200, {"ok": True, "data": USAGE})
        if path == "/packs":
            if not self._auth_ok():
                return self._send(401, {"ok": False, "error": "unauthorized"})
            try:
                return self._send(200, {"ok": True, "data": mcp._dispatch("guard_packs", {})})
            except Exception as e:
                return self._send(400, {"ok": False, "error": str(e)})
        if path == "/stats":
            if not self._auth_ok():
                return self._send(401, {"ok": False, "error": "unauthorized"})
            return self._send(200, {"ok": True, "data": _stats_view()})
        return self._send(404, {"ok": False, "error": "not found",
                                "endpoints": ["/health", "/usage", "/packs", "/stats",
                                              "/check", "/eval", "/regress", "/stats/reset"]})

    def do_POST(self):
        path = self.path.split("?")[0]
        if not self._auth_ok():
            return self._send(401, {"ok": False, "error": "unauthorized"})
        if path == "/stats/reset":
            _reset_stats()
            return self._send(200, {"ok": True, "data": {"reset": True}})
        if path not in ("/check", "/eval", "/regress"):
            return self._send(404, {"ok": False, "error": "not found"})
        try:
            body = self._read_json()
        except ValueError as e:
            _record_error()
            return self._send(400, {"ok": False, "error": str(e)})
        if not isinstance(body, dict):
            _record_error()
            return self._send(400, {"ok": False, "error": "请求体须为 JSON 对象"})
        try:
            if path == "/check":
                if "text" not in body:
                    raise ValueError("缺字段 text")
                res = _call("guard_check", body, body.get("pack"))
                _record("check", body.get("pack"), res)
            elif path == "/eval":
                if "texts" not in body:
                    raise ValueError("缺字段 texts")
                res = _call("guard_eval", body, body.get("pack"))
                _record("eval", body.get("pack"), res)
            else:
                if "baseline" not in body or "texts" not in body:
                    raise ValueError("缺字段 baseline / texts")
                res = _call("guard_regress", body, body.get("pack"))
                _record("regress", body.get("pack"), res)
            self._send(200, {"ok": True, "data": res})
        except Exception as e:
            _record_error()
            self._send(400, {"ok": False, "error": str(e)})


def main():
    global STATS_FILE, START_TS
    p = argparse.ArgumentParser(description="slopguard Webhook Server（零第三方依赖）")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--token", default=os.environ.get("SLOPGUARD_TOKEN", ""))
    p.add_argument("--stats-file", default=os.environ.get("SLOPGUARD_STATS_FILE", ""),
                   help="统计落盘路径（JSON）；留空则只在内存")
    a = p.parse_args()
    Handler.token = a.token or None
    STATS_FILE = a.stats_file or None
    START_TS = time.time()
    _load_stats()
    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    print("slopguard webhook listening on http://%s:%d (auth=%s)" %
          (a.host, a.port, "on" if Handler.token else "off"))
    sys.stdout.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
