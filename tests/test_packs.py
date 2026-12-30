"""多规则包自检：presales / cs-reply 两包可加载、判定符合预期、与 CLI / guard_packs 同源。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import slopguard as sg  # noqa: E402

CLI = os.path.join(ROOT, "slopguard.py")
RULES = os.path.join(ROOT, "rules")

PRESALES = sg.load_pack(os.path.join(RULES, "presales.json"))
CS = sg.load_pack(os.path.join(RULES, "cs-reply.json"))

PRESALES_BEFORE = ("其实，我们的方案能够全面赋能客户业务流程，打通数据闭环——显著提升协作效率。"
                   "这不是简单的系统上线，而是深度陪伴客户完成数字化转型。"
                   "我们保证项目一定能如期上线，并且提供百分百的售后保障，绝对是最优的选择，欢迎随时沟通。")
PRESALES_AFTER = ("方案覆盖订单、库存、结算三条主流程，接口按客户现有 ERP 的字段对齐。"
                  "上线分两期：一期 4 周完成订单与库存，二期 3 周完成结算。"
                  "验收口径为三条主流程在测试环境跑通，异常单据可回溯到原始流水。")

CS_BEFORE = ("亲亲，非常抱歉给您带来不便，请您理解，这个不是我们的问题，"
             "我们保证一定能帮您处理好，绝对是全网最优的方案，请您自行操作一下哦~")
CS_AFTER = ("您好，订单 A2031 显示已发出但物流单号未更新。今天 18:00 前会向仓库确认揽收记录，"
            "确认后把单号发到您的手机。若 24 小时内仍无揽收信息，可走补发流程，我这边直接提交，不需要您重复申请。")


def test_pack_meta():
    assert PRESALES["pack"] == "presales" and PRESALES["version"] == "0.1.0"
    assert CS["pack"] == "cs-reply" and CS["version"] == "0.1.0"
    assert len(PRESALES["rules"]) == 11 and len(CS["rules"]) == 8
    # 每个维度都在 dimensions 里声明过，每条规则字段齐全
    for p in (PRESALES, CS):
        dims = {d for d, _ in p["dimensions"]}
        ids = set()
        for r in p["rules"]:
            assert r["dimension"] in dims, r["id"]
            assert r["id"] not in ids, r["id"]
            ids.add(r["id"])
            for k in ("title", "severity", "why", "fix", "keep"):
                assert r.get(k), (r["id"], k)
            assert ("regex" in r) or r.get("words"), r["id"]
            assert str(r["severity"]) in p["scoring"]["deduct"], r["id"]


def test_presales_before_fail():
    r = sg.check(PRESALES_BEFORE, PRESALES)
    assert r["verdict"] == "fail", r["score"]
    assert r["score"] == 0
    ids = {h["rule_id"] for h in r["hits"]}
    assert {"P-CON-01", "P-ADJ-01", "P-CLI-01", "P-DAS-01", "P-ANT-01",
            "P-PER-01", "P-PRO-01", "P-ABS-01"} <= ids, ids
    # 承诺与绝对化两类是售前包相对 b2b-resume 的增量
    b2b = sg.load_pack()
    assert sg.check(PRESALES_BEFORE, b2b)["score"] <= r["score"]


def test_presales_after_pass():
    r = sg.check(PRESALES_AFTER, PRESALES)
    assert r["verdict"] == "pass" and r["score"] == 100 and r["hit_count"] == 0, r["hits"]


def test_presales_person_waiver():
    t = "我们今天完成了接口联调，明天提交联调记录。"
    assert sg.check(t, PRESALES)["dims"]["person"] == 1
    assert sg.check(t, PRESALES, allow_person=True)["dims"]["person"] == 0


def test_cs_before_fail():
    r = sg.check(CS_BEFORE, CS)
    assert r["verdict"] == "fail" and r["score"] == 12, r["score"]
    ids = {h["rule_id"] for h in r["hits"]}
    assert {"C-MECH-01", "C-APO-01", "C-PUSH-01", "C-ABS-01", "C-ADJ-01"} <= ids, ids


def test_cs_after_pass():
    r = sg.check(CS_AFTER, CS)
    assert r["verdict"] == "pass" and r["score"] == 100 and r["hit_count"] == 0, r["hits"]


def test_cs_no_person_rule():
    # 客服回复默认不把「我这边」当问题
    assert "person" not in {d for d, _ in CS["dimensions"]}
    assert all(r["dimension"] != "person" for r in CS["rules"])
    assert sg.check("我这边已经提交补发，24 小时内出库。", CS)["dims"].get("person", 0) == 0


def test_cli_pack_flag_and_listing():
    out = subprocess.run([sys.executable, CLI, "--pack", os.path.join(RULES, "cs-reply.json"),
                          "--json", "check", CS_AFTER],
                         capture_output=True, text=True, encoding="utf-8")
    r = json.loads(out.stdout)
    assert r["pack"] == "cs-reply" and r["verdict"] == "pass" and r["score"] == 100

    import mcp_server as mcp
    packs = mcp._dispatch("guard_packs", {})["packs"]
    got = {p["pack"]: p for p in packs}
    assert {"b2b-resume", "presales", "cs-reply"} <= set(got), got.keys()
    assert got["presales"]["rules"] == 11 and got["cs-reply"]["rules"] == 8


if __name__ == "__main__":
    fns = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("ALL %d PACK TESTS PASSED" % len(fns))
