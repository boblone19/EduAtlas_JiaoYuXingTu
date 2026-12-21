# -*- coding: utf-8 -*-
"""语文能力线：把 128 条单元要素按 16 条能力线串起来 -> data/derived/chn_lines.json

只读 unit_elements.json（原文）+ chn_lines.py（人工映射），不编内容。
一条线里的条目按「册次 -> 单元 -> 要素序号」排，所以 pos 就是「这条能力第几次出现」。
"""
import json, os, collections

from chn_lines import LINES, M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
OUT = os.path.join(ROOT, "data", "derived", "chn_lines.json")

BOOKS = ["chn-g%d%s" % (g, s) for g in range(1, 7) for s in "ab"]
CN = "一二三四五六"                      # 册次写法统一成「一年级上」，不用「1上」
LABEL = {}
for g in range(1, 7):
    LABEL["chn-g%da" % g] = "%s年级上" % CN[g - 1]
    LABEL["chn-g%db" % g] = "%s年级下" % CN[g - 1]

seq = collections.OrderedDict((k, []) for k in LINES)
missing, extra = [], []
raw = {}

# 单元 -> 该单元第一课，供跨册跳转用（跳到那一册的那一课，不是册首）
first = {}
for b in BOOKS:
    ip = os.path.join(ROOT, "data", "derived", "chn", b, "knowledge_index.json")
    if not os.path.exists(ip):
        continue
    for u in json.load(open(ip, encoding="utf-8")).get("units") or []:
        ls = u.get("lessons") or []
        if ls:
            first[(b, u.get("name"))] = ls[0]

for b in BOOKS:
    p = os.path.join(ROOT, "data", "derived", "chn", b, "unit_elements.json")
    if not os.path.exists(p):
        continue
    units = json.load(open(p, encoding="utf-8")).get("units") or {}
    raw[b] = list(units.keys())
    for uname, v in units.items():
        for i, t in enumerate(v.get("items") or []):
            key = "%s|%s|%d" % (b, uname, i)
            line = M.get(key)
            if not line:
                missing.append(key)
                continue
            seq[line].append({
                "b": LABEL[b], "bid": b, "u": uname, "i": i,
                "p": v.get("printed_page"), "n": t,
                "l": first.get((b, uname)),
            })

for k in M:
    if k not in missing:
        b, u, i = k.split("|")
        if b not in raw or u not in raw[b]:
            extra.append(k)

lines = []
by_book = collections.defaultdict(dict)

for name in LINES:
    arr = seq[name]
    total = len(arr)
    for pos, it in enumerate(arr, 1):
        rec = {
            "line": name, "pos": pos, "total": total,
            "prev": [dict(o) for o in arr[max(0, pos - 3):pos - 1]][::-1],
            "next": [dict(o) for o in arr[pos:pos + 2]],
            "sib": [dict(o) for o in arr if o["bid"] == it["bid"] and o is not it][:2],
        }
        by_book[it["bid"]].setdefault(it["u"], []).append(rec)
    lines.append({
        "name": name, "n": total,
        "books": sorted({o["bid"] for o in arr}, key=BOOKS.index),
        "items": arr,
    })

payload = {
    "note": "语文单元要素按能力线归并。来源：教材单元扉页 ◎ 引导语原文；"
            "一二年级教材不明示要素，故 一年级上-二年级下 为空，不补。",
    "lines": lines,
    "by_book": by_book,
}

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

n = sum(l["n"] for l in lines)
print("线 %d 条 / 条目 %d / 覆盖 %d 册" % (len(lines), n, len(by_book)))
for l in sorted(lines, key=lambda x: -x["n"]):
    print("  %-12s %3d  次  %2d 册  %s" % (
        l["name"], l["n"], len(l["books"]),
        "/".join(LABEL[b] for b in l["books"])))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if missing:
    print("!! 有要素没归线：", missing)
if extra:
    print("!! 映射里有对不上的单元：", extra)
