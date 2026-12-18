#!/usr/bin/env python3
"""GitHub Pages 소스 -> Cloudflare Pages 배포본(dist/cf) 생성.

소스는 canonical/og:url/sitemap이 github.io 주소로 되어 있으므로,
도메인 문자열만 pages.dev로 치환한 사본을 만든다.
"""
import os
import re
import shutil
import sys

BASE_GH = "https://ryudohyun550.github.io/free-wep-tool/"
BASE_CF = "https://yudo-webtools.pages.dev/"

root = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(root), "dist-cf")

if os.path.exists(out):
    shutil.rmtree(out)
os.makedirs(out)

n = 0
for entry in sorted(os.listdir(root)):
    if entry in (".git", "README.md", "tools"):
        continue
    src = os.path.join(root, entry)
    if os.path.isdir(src):
        shutil.copytree(src, os.path.join(out, entry))
        n += 1
    elif entry.endswith((".html", ".xml", ".txt")):
        shutil.copy2(src, os.path.join(out, entry))
        n += 1

for dirpath, _dirs, files in os.walk(out):
    for fn in files:
        if not fn.endswith((".html", ".xml", ".txt")):
            continue
        fp = os.path.join(dirpath, fn)
        s = open(fp, encoding="utf-8").read()
        s = re.sub(r"<!-- cwa:github-io -->.*?<!-- /cwa:github-io -->\n?", "", s, flags=re.S)
        s2 = s.replace(BASE_GH, BASE_CF)
        if s2 != s:
            open(fp, "w", encoding="utf-8").write(s2)
print("built", out, n, "entries")
