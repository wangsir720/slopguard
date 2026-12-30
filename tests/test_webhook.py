"""Webhook Server 自检：health / packs / check / eval / regress / auth / 404，并与 CLI 同源比对。"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(ROOT, "webhook_server.py")
CLI = os.path.join(ROOT, "slopguard.py")


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _req(base, path, payload=None, key=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-API-Key"] = key
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(base + path, data=data, headers=headers,
                                 method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def _wait(base):
    for _ in range(100):
        try:
            st, _ = _req(base, "/health")
            if st == 200:
                return True
        except Exception:
            time.sleep(0.1)
    return False


def _start(port, token=None):
    env = os.environ.copy()
    env.pop("SLOPGUARD_TOKEN", None)
    if token:
        env["SLOPGUARD_TOKEN"] = token
    p = subprocess.Popen([sys.executable, SERVER, "--port", str(port)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    base = "http://127.0.0.1:%d" % port
    assert _wait(base), "server not up"
    return p, base


def _cli_check(path):
    out = subprocess.run([sys.executable, CLI, "--json", "check", path],
                         capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)


def run():
    port = _free_port()
    p, base = _start(port)
    try:
        st, r = _req(base, "/health")
        assert st == 200 and r["ok"] and r["service"] == "slopguard"
        print("PASS health")

        st, r = _req(base, "/packs")
        assert st == 200 and r["data"]["packs"][0]["pack"] == "b2b-resume"
        print("PASS packs", [x["file"] for x in r["data"]["packs"]])

        before = os.path.join(ROOT, "examples", "before.txt")
        st, r = _req(base, "/check", {"text": open(before, encoding="utf-8").read()})
        assert st == 200 and r["ok"]
        cli = _cli_check(before)
        cli.pop("name", None)  # CLI 的 check 输出附带文件名，逐字段对比时去掉
        assert r["data"] == cli, "webhook 与 CLI 输出不一致"
        print("PASS check 与 CLI 逐字段一致:", r["data"]["verdict"], r["data"]["score"], "hits", r["data"]["hit_count"])

        st, r = _req(base, "/check", {"text": "单条输入返回判定与原文回指，边界为形式层。"})
        assert st == 200 and r["data"]["verdict"] == "pass" and r["data"]["score"] == 100
        print("PASS check clean pass 100")

        st, r = _req(base, "/eval", {"texts": ["其实非常深度，赋能闭环", "单条输入返回判定与原文回指，边界为形式层。"]})
        ev = r["data"]
        assert st == 200 and ev["total"] == 2 and ev["fail"] == 1 and ev["pass"] == 1
        print("PASS eval", ev["pass"], ev["review"], ev["fail"])

        st, r = _req(base, "/regress", {
            "baseline": [{"name": "a", "score": 100, "verdict": "pass"}],
            "texts": [{"name": "a", "text": "单条输入返回判定与原文回指，边界为形式层。"}]})
        assert st == 200 and r["data"]["drift_count"] == 0
        print("PASS regress drift 0")

        st, r = _req(base, "/check", {"text": ""})
        assert st == 400 and r["ok"] is False
        print("PASS 空文本 400")

        st, r = _req(base, "/nope")
        assert st == 404
        print("PASS 未知路径 404")

        st, r = _req(base, "/stats")
        s = r["data"]
        assert st == 200 and r["ok"]
        assert s["requests"]["total"] == 4 and s["requests"]["check"] == 2
        assert s["requests"]["eval"] == 1 and s["requests"]["regress"] == 1
        assert s["requests"]["errors"] == 1, s["requests"]
        assert s["checks"]["count"] == 2
        assert s["checks"]["verdicts"] == {"pass": 1, "review": 0, "fail": 1}, s["checks"]
        assert s["checks"]["avg_score"] == 50.0 and s["checks"]["min_score"] == 0 \
            and s["checks"]["max_score"] == 100
        assert s["evals"]["count"] == 1 and s["evals"]["texts"] == 2
        assert s["regress"]["count"] == 1 and s["regress"]["drift_total"] == 0
        assert s["by_pack"].get("b2b-resume") == 4, s["by_pack"]
        assert s["last"]["endpoint"] == "/regress"
        # 隐私口径：统计里不出现原文、也不出现 IP 字段
        blob = json.dumps(s, ensure_ascii=False)
        assert "单条输入返回判定与原文回指" not in blob and "127.0.0.1" not in blob
        print("PASS stats 聚合计数与隐私口径", s["checks"]["verdicts"])

        # 多规则包经 webhook 同样可用，且统计按包分开计数
        st, r = _req(base, "/check", {"text": "其实保证一定能全面赋能，绝对没问题。", "pack": "presales"})
        assert st == 200 and r["data"]["pack"] == "presales"
        assert r["data"]["verdict"] == "fail"
        st, r = _req(base, "/stats")
        assert r["data"]["by_pack"].get("presales") == 1, r["data"]["by_pack"]
        assert r["data"]["requests"]["check"] == 3
        print("PASS stats 按规则包计数")

        st, r = _req(base, "/stats/reset", {})
        assert st == 200 and r["data"]["reset"] is True
        st, r = _req(base, "/stats")
        assert r["data"]["requests"]["total"] == 0 and r["data"]["checks"]["count"] == 0
        print("PASS stats reset 清零")
    finally:
        p.terminate()
        p.wait(timeout=5)

    # 鉴权
    port2 = _free_port()
    p2, base2 = _start(port2, token="test-token")
    try:
        st, r = _req(base2, "/check", {"text": "单条输入返回判定与原文回指，边界为形式层。"})
        assert st == 401
        st, r = _req(base2, "/check", {"text": "单条输入返回判定与原文回指，边界为形式层。"}, key="test-token")
        assert st == 200 and r["data"]["verdict"] == "pass"
        st, r = _req(base2, "/stats")
        assert st == 401, "/stats 在开启鉴权时必须校验令牌"
        st, r = _req(base2, "/stats", key="test-token")
        assert st == 200 and r["data"]["checks"]["count"] == 1
        print("PASS auth 401/200（含 /stats）")
    finally:
        p2.terminate()
        p2.wait(timeout=5)


if __name__ == "__main__":
    run()
    print("ALL 12 WEBHOOK PASSED")
