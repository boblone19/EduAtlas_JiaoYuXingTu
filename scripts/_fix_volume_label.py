# -*- coding: utf-8 -*-
"""把册次写法统一成「一年级上 / 一年级下」（原来散着 一年级上 / 一年级下 / 三年级上 ...）。

规则：数字 1–6 紧跟「上/下」，且前面不是数字或字母 —— 换成「X年级上/X年级下」。
不改 DECISIONS.md：那是变更记录，旧条目保留当时的写法。
JSON 一律按原文替换（不做 dump），所以格式、缩进、键序都不动；值里才可能出现中文，键不受影响。
"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CN = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六"}
PAT = re.compile(r"(?<![0-9A-Za-z\u4e00-\u9fff])([1-6])([上下])")
SKIP = {"DECISIONS.md"}
ROOTS = ["data/derived", "scripts", "web", "docs"]
EXT = (".json", ".py", ".html", ".css", ".js", ".md")

total = 0
for r in ROOTS:
    for dp, dn, fn in os.walk(os.path.join(ROOT, r)):
        if "_legacy" in dp or "node_modules" in dp:
            continue
        for f in fn:
            if not f.endswith(EXT) or f in SKIP:
                continue
            p = os.path.join(dp, f)
            s = io.open(p, encoding="utf-8", errors="surrogateescape").read()
            n = len(PAT.findall(s))
            if not n:
                continue
            s2 = PAT.sub(lambda m: CN[m.group(1)] + "年级" + m.group(2), s)
            io.open(p, "w", encoding="utf-8", errors="surrogateescape").write(s2)
            total += n
            if n >= 5:
                print("  %5d  %s" % (n, os.path.relpath(p, ROOT)))
print("共替换 %d 处" % total)
