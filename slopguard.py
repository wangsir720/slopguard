#!/usr/bin/env python3
"""slopguard — 确定性「AI 味文案体检」CLI（零第三方依赖）。

把主观的「一眼看出是 AI 写的」拆成可机检、可回指、给改法、可回归的确定性规则。
同一套内核来自 EvalDesk 的 guard 设计：规则通道确定结论，证据回指原文，确定性改写并复评。

用法：
  python slopguard.py check "这句话——其实非常深度，赋能了整个生态"
  python slopguard.py check examples/before.txt
  python slopguard.py eval examples/
  python slopguard.py regress examples/baseline.json examples/after.txt
  python slopguard.py check <文本> --json
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_RULES = os.path.join(HERE, "rules")


def _rules_dir():
    """规则包目录：源码目录优先；pip 安装后回落到 wheel 的数据目录（share/slopguard/rules）。"""
    cands = [SRC_RULES, os.path.join(sys.prefix, "share", "slopguard", "rules")]
    try:
        import site
        cands.append(os.path.join(site.getuserbase(), "share", "slopguard", "rules"))
    except Exception:
        pass
    for d in cands:
        if os.path.isdir(d):
            return d
    return SRC_RULES


RULES_DIR = _rules_dir()
DEFAULT_PACK = os.path.join(RULES_DIR, "b2b-resume.json")


def load_pack(path=DEFAULT_PACK):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _spans(text, rule):
    """回指命中原文片段：返回 [(片段, 起始下标)]，保证每条命中都能指到原句。"""
    out = []
    if "regex" in rule:
        for m in re.finditer(rule["regex"], text):
            out.append((m.group(0), m.start()))
    for w in rule.get("words", []):
        start = 0
        while True:
            i = text.find(w, start)
            if i < 0:
                break
            out.append((w, i))
            start = i + len(w)
    out.sort(key=lambda x: x[1])
    # 合并重叠片段（同一段被多条词命中时以最长为准）
    merged = []
    for span, pos in out:
        if merged and pos < merged[-1][1]:
            if len(span) > len(merged[-1][0]):
                merged[-1] = (span, pos, pos + len(span))
            continue
        merged.append((span, pos, pos + len(span)))
    return [(s, p) for s, p, _ in merged]


def _clean_punct(t):
    """删连接语后的标点收尾：去行首逗号、合并重复逗号、去逗号紧跟句末标点。"""
    t = re.sub(r"^[，,、\s]+", "", t)
    t = re.sub(r"[，,]{2,}", "，", t)
    t = re.sub(r"[，,](?=[。！？；.!?;]|$)", "", t)
    return t.strip()


def _auto_fix(text, rules_hit):
    """确定性替换：仅对命中的规则执行其 auto_fix，不硬编无法保证准确的改写。"""
    t = text
    changed = False
    for rule in rules_hit:
        for a, b in rule.get("auto_fix", []):
            if a in t:
                t = t.replace(a, b)
                changed = True
    if changed:
        t = _clean_punct(t)
    return (t, True) if changed else (None, False)


def check(text, pack=None, allow_person=False):
    pack = pack or load_pack()
    text = (text or "").strip()
    if not text:
        raise ValueError("文本不能为空")
    if len(text) > 8000:
        raise ValueError("文本过长（上限 8000 字）")

    sc = pack["scoring"]
    score = sc["base"]
    hits = []
    dims = {d: 0 for d, _ in pack["dimensions"]}
    applied = []
    for rule in pack["rules"]:
        if allow_person and rule["dimension"] == "person":
            continue
        spans = _spans(text, rule)
        if not spans:
            continue
        deduct = sc["deduct"][str(rule["severity"])]
        score = max(0, score - deduct)
        dims[rule["dimension"]] += 1
        hits.append({
            "rule_id": rule["id"], "title": rule["title"],
            "dimension": rule["dimension"], "severity": rule["severity"],
            "spans": [s for s, _ in spans], "pos": [p for _, p in spans],
            "why": rule["why"], "fix": rule["fix"], "keep": rule.get("keep", ""),
            "deduct": deduct,
        })
        applied.append(rule)

    hits.sort(key=lambda h: (-h["severity"], h["pos"][0]))
    # 判定阈值：>=pass 放行，>=review 待复核，否则拦截
    verdict = "pass" if score >= sc["verdict"]["pass"] else (
        "review" if score >= sc["verdict"]["review"] else "fail")
    label = {"pass": "放行", "review": "待复核", "fail": "拦截"}[verdict]

    rewrite, rw_changed, rw_score, rw_note = None, False, None, ""
    if hits:
        cand, ok = _auto_fix(text, applied)
        if ok and cand and cand != text:
            rewrite = cand
            rw_changed = True
            rw_score = _bare_score(cand, pack, allow_person)
            if rw_score <= score:
                rw_note = "确定性替换未提分，建议按 fix 人工改写"
            else:
                rw_note = "确定性替换（可提分）"
        else:
            rw_note = "命中需人工改写项，确定性替换无法保证准确"
    else:
        rw_note = "未命中 AI 味规则"

    return {
        "score": score, "verdict": verdict, "label": label,
        "hit_count": sum(len(h["spans"]) for h in hits),
        "rule_count": len(hits), "hits": hits, "dims": dims,
        "rewrite": rewrite, "rewrite_changed": rw_changed,
        "rewrite_score": rw_score, "rewrite_note": rw_note,
        "chars": len(text), "pack": pack["pack"], "pack_version": pack["version"],
    }


def _bare_score(text, pack, allow_person=False):
    sc = pack["scoring"]
    score = sc["base"]
    for rule in pack["rules"]:
        if allow_person and rule["dimension"] == "person":
            continue
        if _spans(text, rule):
            score = max(0, score - sc["deduct"][str(rule["severity"])])
    return score


def _read_targets(target):
    """target 可以是单个文件、目录或文本字面量。"""
    if os.path.isdir(target):
        files = sorted(glob.glob(os.path.join(target, "**", "*.txt"), recursive=True))
        files += sorted(glob.glob(os.path.join(target, "**", "*.md"), recursive=True))
        return [(os.path.basename(f), open(f, encoding="utf-8").read()) for f in files if not os.path.basename(f).startswith("baseline")]
    if os.path.isfile(target):
        return [(os.path.basename(target), open(target, encoding="utf-8").read())]
    return [("<stdin>", target)]


def cmd_check(a, pack):
    targets = _read_targets(a.text)
    results = []
    for name, text in targets:
        results.append({"name": name, **check(text, pack, a.allow_person)})
    if a.json:
        print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=2))
        return
    for r in results:
        print("=== %s | %s %d 分 | 命中 %d 处 / %d 条规则 | %d 字" %
              (r["name"], r["label"], r["score"], r["hit_count"], r["rule_count"], r["chars"]))
        for h in r["hits"]:
            print("  [%s] %s (严重度 %d, -%d)" % (h["rule_id"], h["title"], h["severity"], h["deduct"]))
            print("       回指: %s" % " / ".join("「%s」" % s for s in h["spans"]))
            print("       依据: %s" % h["why"])
            print("       改法: %s" % h["fix"])
            if h.get("keep"):
                print("       保留边界: %s" % h["keep"])
        if r["rewrite"]:
            print("  确定性改写 → %d 分: %s" % (r["rewrite_score"], r["rewrite"]))
        print("  说明: %s\n" % r["rewrite_note"])


def cmd_eval(a, pack):
    targets = _read_targets(a.target)
    rows = [{"name": n, **check(t, pack, a.allow_person)} for n, t in targets]
    total = len(rows)
    vc = {"pass": 0, "review": 0, "fail": 0}
    rule_cnt = {}
    for r in rows:
        vc[r["verdict"]] += 1
        for h in r["hits"]:
            rule_cnt[h["rule_id"]] = rule_cnt.get(h["rule_id"], 0) + len(h["spans"])
    top = sorted(rule_cnt.items(), key=lambda x: -x[1])
    out = {
        "total": total, "avg_score": round(sum(r["score"] for r in rows) / total, 1) if total else 0,
        "pass": vc["pass"], "review": vc["review"], "fail": vc["fail"],
        "block_rate": round(vc["fail"] * 100.0 / total, 1) if total else 0,
        "top_rules": [{"rule_id": k, "hits": v} for k, v in top],
        "per_file": [{"name": r["name"], "score": r["score"], "verdict": r["verdict"],
                      "hit_count": r["hit_count"]} for r in rows],
    }
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    print("样本数 %d | 均分 %.1f | 放行 %d / 待复核 %d / 拦截 %d (拦截率 %.1f%%)" %
          (out["total"], out["avg_score"], out["pass"], out["review"], out["fail"], out["block_rate"]))
    print("Top 命中规则: " + ", ".join("%s×%d" % (k, v) for k, v in top))
    print("逐篇: " + " | ".join("%s=%d(%s)" % (x["name"], x["score"], x["verdict"]) for x in out["per_file"]))


def cmd_regress(a, pack):
    """回归门：与基线快照比对，检测规则改动是否引入回退/漂移。"""
    with open(a.baseline, encoding="utf-8") as f:
        base = json.load(f)
    base_map = {x["name"]: x for x in base} if isinstance(base, list) else {base["name"]: base}
    targets = _read_targets(a.target)
    rows = [{"name": n, **check(t, pack, a.allow_person)} for n, t in targets]
    drift = []
    for r in rows:
        b = base_map.get(r["name"])
        if not b:
            drift.append({"name": r["name"], "change": "新增样本"})
            continue
        ds = r["score"] - b["score"]
        if ds != 0 or r["verdict"] != b["verdict"]:
            drift.append({"name": r["name"], "score_delta": ds,
                          "verdict": "%s→%s" % (b["verdict"], r["verdict"])})
    out = {"baseline": a.baseline, "samples": len(rows), "drift_count": len(drift), "drift": drift}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    print("回归 %d 篇 | 与基线差异 %d 处" % (out["samples"], out["drift_count"]))
    for d in drift:
        print("  ", d)
    if not drift:
        print("  全部一致，无回退")


def main():
    p = argparse.ArgumentParser(prog="slopguard", description="确定性 AI 味文案体检")
    p.add_argument("--pack", default=DEFAULT_PACK, help="规则包路径")
    p.add_argument("--allow-person", action="store_true", help="豁免第一人称规则")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="单条/单文件体检")
    c.add_argument("text", help="文本、文件路径或目录")
    e = sub.add_parser("eval", help="批量评测并统计")
    e.add_argument("target", help="文件或目录")
    r = sub.add_parser("regress", help="与基线快照做回归对比")
    r.add_argument("baseline", help="基线 JSON（check --json 的输出）")
    r.add_argument("target", help="文件或目录")
    a = p.parse_args()
    pack = load_pack(a.pack)
    {"check": cmd_check, "eval": cmd_eval, "regress": cmd_regress}[a.cmd](a, pack)


if __name__ == "__main__":
    main()
