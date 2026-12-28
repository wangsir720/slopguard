#!/usr/bin/env python3
"""用真实 CLI 输出渲染一段可分享的实机演示（GIF + 静态配图）。

所有命令与输出均为本地真实运行 slopguard.py 的结果，不编造。
依赖：Python 标准库 + PIL（本机已装）+ Edge 无头。
"""
import json
import os
import subprocess
import sys
import urllib.parse

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "dist")
CLI = os.path.join(ROOT, "slopguard.py")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PY = sys.executable


def run_cli(args):
    p = subprocess.run([PY, CLI] + args, capture_output=True, text=True, encoding="utf-8")
    return (p.stdout + p.stderr).strip()


def main():
    os.makedirs(OUT, exist_ok=True)
    # 真实运行三条命令
    before = run_cli(["check", "examples/before.txt"])
    after = run_cli(["check", "examples/after.txt"])
    regress = run_cli(["regress", "examples/baseline.json", "examples/"])
    eval_out = run_cli(["eval", "examples/"])
    data = {"before": before, "after": after, "regress": regress, "eval": eval_out}

    # 生成逐帧 HTML：frame 0..7 逐步展示
    raw_before = open(os.path.join(ROOT, "examples", "before.txt"), encoding="utf-8").read().strip()
    raw_after = open(os.path.join(ROOT, "examples", "after.txt"), encoding="utf-8").read().strip()
    frames = [
        ("① 输入典型 AI 味文案 → 发前体检",
         "$ python slopguard.py check examples/before.txt\n\n"
         "【输入】\n" + raw_before + "\n\n"
         "【判定】" + (before.splitlines()[0] if before else "")),
        ("② 逐句回指 + 依据 + 改法 + 保留边界（节选）",
         "\n".join(before.splitlines()[:16])),
        ("③ 全部命中：8 条规则 / 28 处",
         "\n".join(before.splitlines()[:30])),
        ("④ 改成专业文案后再体检 → 放行",
         "$ python slopguard.py check examples/after.txt\n\n"
         "【输入】\n" + raw_after + "\n\n" + after),
        ("⑤ 回归门：确认改动 0 回退",
         "$ python slopguard.py regress examples/baseline.json examples/\n\n" + regress),
        ("⑥ 批量评测：拦截率与 Top 规则",
         "$ python slopguard.py eval examples/\n\n" + eval_out),
    ]
    html = build_html(frames)
    html_path = os.path.join(HERE, "demo.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    # 用 Edge 无头逐帧截图
    shots = []
    for i in range(len(frames)):
        url = "file:///" + urllib.parse.quote(html_path.replace("\\", "/"), safe="/:") + "?frame=%d" % i
        png = os.path.join(HERE, "shot_%d.png" % i)
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-sandbox",
                        "--window-size=1280,720", "--hide-scrollbars",
                        "--screenshot=" + png, url],
                       capture_output=True, text=True)
        shots.append(png)

    # 合成 GIF（每帧 1.8 秒）与静态首屏图
    imgs = [Image.open(p).convert("RGB") for p in shots]
    gif_path = os.path.join(OUT, "slopguard-demo.gif")
    imgs[0].save(gif_path, save_all=True, append_images=imgs[1:], duration=1800, loop=0, optimize=True)
    hero_path = os.path.join(OUT, "slopguard-hero.png")
    imgs[0].save(hero_path)
    with open(os.path.join(HERE, "demo_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("built", gif_path, os.path.getsize(gif_path), "bytes;", len(frames), "frames")
    print("built", hero_path)


def build_html(frames):
    import html as H
    cards = []
    for i, (title, body) in enumerate(frames):
        cards.append(
            '<div class="frame" id="f%d"><div class="step">%s</div>'
            '<pre>%s</pre></div>' % (i, H.escape(title), H.escape(body))
        )
    return """<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#0d1117;color:#e6edf3;font-family:"Cascadia Code",Consolas,"Microsoft YaHei",monospace;
 width:1280px;height:720px;overflow:hidden;display:flex;flex-direction:column}
.bar{height:44px;background:#161b22;border-bottom:1px solid #30363d;display:flex;align-items:center;
 padding:0 20px;gap:10px}
.dot{width:12px;height:12px;border-radius:50%}
.title{color:#8b949e;font-size:14px;margin-left:12px}
.brand{margin-left:auto;color:#58a6ff;font-weight:bold;font-size:15px}
.wrap{flex:1;padding:22px 28px;display:flex;flex-direction:column;gap:12px}
.header{font-size:26px;font-weight:bold;color:#f0f6fc}
.sub{font-size:15px;color:#8b949e}
.frame{display:none;flex:1;flex-direction:column;gap:10px;overflow:hidden}
.frame.on{display:flex}
.step{font-size:18px;color:#58a6ff;font-weight:bold}
pre{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:16px 18px;
 font-size:14px;line-height:1.5;color:#c9d1d9;white-space:pre-wrap;word-break:break-all;
 flex:1;overflow:hidden}
.foot{height:34px;color:#6e7681;font-size:12px;display:flex;align-items:center;padding:0 28px}
</style></head><body>
<div class="bar"><span class="dot" style="background:#ff5f56"></span>
<span class="dot" style="background:#ffbd2e"></span><span class="dot" style="background:#27c93f"></span>
<span class="title">slopguard · 发前质检门禁 · 实机演示</span>
<span class="brand">github.com/wangsir720/slopguard</span></div>
<div class="wrap"><div class="header">中文 B 端文案发前门禁</div>
<div class="sub">逐句回指 · 依据 · 改法 · 保留边界 · 回归门 ｜ 零第三方依赖</div>
__CARDS__
</div><div class="foot">真实 CLI 运行输出 · npx skills add wangsir720/slopguard · MIT</div>
<script>
var f = new URLSearchParams(location.search).get('frame') || '0';
document.getElementById('f'+f).classList.add('on');
</script></body></html>""".replace("__CARDS__", "\n".join(cards))


if __name__ == "__main__":
    main()
