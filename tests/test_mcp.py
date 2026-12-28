"""MCP Server 自检：initialize / tools/list / tools/call 全链路。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(ROOT, "mcp_server.py")


def call(msg):
    p = subprocess.run([sys.executable, SERVER], input=json.dumps(msg, ensure_ascii=False) + "\n",
                       capture_output=True, text=True, encoding="utf-8")
    line = [l for l in p.stdout.splitlines() if l.strip()][-1]
    return json.loads(line)


def run():
    init = call({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "slopguard"
    print("PASS initialize")

    tools = call({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in tools["result"]["tools"]}
    assert names == {"guard_check", "guard_eval", "guard_regress", "guard_packs"}
    print("PASS tools/list", sorted(names))

    r = call({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "guard_check", "arguments": {"text": "其实这个方案非常深度，赋能了整个生态"}}})
    res = json.loads(r["result"]["content"][0]["text"])
    assert res["verdict"] in ("fail", "review") and res["hit_count"] > 0
    assert all("keep" in h for h in res["hits"])
    print("PASS guard_check", res["verdict"], res["score"], "hits", res["hit_count"])

    r2 = call({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
               "params": {"name": "guard_eval", "arguments": {"texts": [
                   "其实非常深度，赋能闭环", "单条输入返回判定与原文回指，边界为形式层。"]}}})
    ev = json.loads(r2["result"]["content"][0]["text"])
    assert ev["total"] == 2 and ev["fail"] == 1 and ev["pass"] == 1
    print("PASS guard_eval", ev["pass"], ev["review"], ev["fail"])

    r3 = call({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
               "params": {"name": "guard_packs", "arguments": {}}})
    pk = json.loads(r3["result"]["content"][0]["text"])
    assert pk["packs"][0]["pack"] == "b2b-resume"
    print("PASS guard_packs", pk["packs"])

    r4 = call({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
               "params": {"name": "guard_regress", "arguments": {
                   "baseline": [{"name": "a", "score": 100, "verdict": "pass"}],
                   "texts": [{"name": "a", "text": "单条输入返回判定与原文回指，边界为形式层。"}]}}})
    rg = json.loads(r4["result"]["content"][0]["text"])
    assert rg["drift_count"] == 0
    print("PASS guard_regress drift", rg["drift_count"])


if __name__ == "__main__":
    run()
    print("ALL MCP PASSED")
