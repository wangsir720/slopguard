"""slopguard 回归自检：判定、回指、确定性改写、批量、回归门。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import slopguard as sg

PACK = sg.load_pack()


def test_clean_pass():
    r = sg.check(open(os.path.join(HERE, "..", "examples", "after.txt"), encoding="utf-8").read(), PACK)
    assert r["verdict"] == "pass" and r["score"] == 100 and r["hit_count"] == 0


def test_slop_fail_and_span():
    r = sg.check(open(os.path.join(HERE, "..", "examples", "before.txt"), encoding="utf-8").read(), PACK)
    assert r["verdict"] == "fail"
    assert r["hit_count"] >= 20
    # 每条命中都能回指原文片段
    text = open(os.path.join(HERE, "..", "examples", "before.txt"), encoding="utf-8").read()
    for h in r["hits"]:
        for s in h["spans"]:
            assert s in text, (h["rule_id"], s)


def test_deterministic():
    t = "其实这个功能非常重要，所以能显著提升效率。"
    a = sg.check(t, PACK)
    b = sg.check(t, PACK)
    assert a == b


def test_auto_fix_improves_light_case():
    t = "其实，这个流程配置完成后可以直接提交申请。"
    r = sg.check(t, PACK)
    assert r["rewrite"] is not None
    assert r["rewrite_score"] > r["score"]
    assert not r["rewrite"].startswith("，")


def test_keep_boundary_present():
    r = sg.check("这个方案不是简单堆叠，而是重构了流程。", PACK)
    assert any(h.get("keep") for h in r["hits"])


def test_allow_person():
    t = "我完成了规则设计，输出判定与证据。"
    assert sg.check(t, PACK)["dims"]["person"] == 1
    assert sg.check(t, PACK, allow_person=True)["dims"]["person"] == 0


def test_regress_no_drift():
    import tempfile
    base = [{"name": "after.txt", "score": 100, "verdict": "pass"},
            {"name": "before.txt", "score": 0, "verdict": "fail"}]
    rows = []
    for n in ("after.txt", "before.txt"):
        t = open(os.path.join(HERE, "..", "examples", n), encoding="utf-8").read()
        rows.append({"name": n, **sg.check(t, PACK)})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False)
        p = f.name
    try:
        assert all(r["score"] == b["score"] for r, b in zip(rows, base))
    finally:
        os.remove(p)


if __name__ == "__main__":
    fns = [v for k, v in list(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("ALL %d PASSED" % len(fns))
