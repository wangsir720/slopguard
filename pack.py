#!/usr/bin/env python3
"""把 slopguard 打成一键安装包 slopguard.skill（zip，供 Claude.ai / Desktop 上传）。

零第三方依赖。三形态交付对齐社区已验证打法：
  1. Skill 文件夹（ Claude Code / Codex / Cursor：npx skills add 或复制到 ~/.claude/skills ）
  2. slopguard.skill 一键上传包（ Claude.ai / Desktop 网页直接上传 ）
  3. QUICKSTART.md 通用提示词（ 任意 AI 对话粘贴即用 ）
"""
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dist")
PKG = os.path.join(OUT, "slopguard")

FILES = [
    "SKILL.md", "slopguard.py", "mcp_server.py", "webhook_server.py", "QUICKSTART.md",
    "WEBHOOK接入文档.md", "rules/b2b-resume.json", "rules/presales.json",
    "rules/cs-reply.json", "agents/openai.yaml",
]


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.isdir(PKG):
        shutil.rmtree(PKG)
    os.makedirs(PKG, exist_ok=True)
    for rel in FILES:
        src = os.path.join(HERE, rel)
        dst = os.path.join(PKG, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    skill_path = os.path.join(OUT, "slopguard.skill")
    with zipfile.ZipFile(skill_path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, names in os.walk(PKG):
            for n in sorted(names):
                p = os.path.join(root, n)
                z.write(p, os.path.relpath(p, PKG))
    print("built", skill_path, os.path.getsize(skill_path), "bytes")


if __name__ == "__main__":
    main()
