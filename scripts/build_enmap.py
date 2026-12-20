# -*- coding: utf-8 -*-
"""生成 output/web/enmap.html —— 小学英语 81 个单元按「话题 × 册次」排开

数学那张是「主题 × 册次」的网格，语文是「能力线 × 册次」，这张是「话题 × 册次」。
三者口径不同，形状也不同：数学和语文是纵向的链，英语是**话题带**——
一个单元就是一个话题，81 个单元落在 57 个话题上，其中 16 个话题讲过不止一次。

数据来源 data/derived/en/<book>/themes.json（见 scripts/extract_en_themes.py）：
  units = 归并后的话题名，raw = 教材目录上的原话。
5下、6下 那两册的教材没有话题栏（另一套版式），话题是按单元标题人工定的，
图上用**空心点**标出来，不跟教材原话混在一起。

分两个区：
  上区「反复出现的话题」按出现次数降序，读的是「哪条线真的回来了」；
  下区「只讲一次的话题」按册次排，读的是「每册新开了哪些话题」。
"""
import collections
import json
import os

from en_vocab import stat as vocab_stat

ROOT = r"D:\Bob\Documents\Github\elementary-school"
EN = os.path.join(ROOT, "data", "derived", "en")
TPL = os.path.join(ROOT, "web", "templates", "enmap.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "enmap.html")

LAYERS = ["1上", "1下", "3上", "3下", "4上", "4下", "5上", "5下", "6上", "6下"]
BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b", "en-g6a", "en-g6b"]
LIDX = {b: i + 2 for i, b in enumerate(BOOKS)}     # 横轴最左两格留给 1上/1下 的预备层

# 1上/1下 不是教材（英语教材从三年级起）。这两格指向已有的家长指南 en/prep.html：
# 课标把 1–2 年级定为「预备级，以视听说为主」，所以这两年做的是同一件事，图上就是一个话题讲两次。
PREP = [
    {"book": "en-p1a", "li": 0, "no": 1,
     "name": "预备级第一年：每天 15 分钟听、每周 3 次看图读、每天 5 句指令",
     "theme": "Listening & Speaking", "href": "en/prep.html"},
    {"book": "en-p1b", "li": 1, "no": 1,
     "name": "预备级第二年：同一套做法往下走，两级都「以视听说为主」",
     "theme": "Listening & Speaking", "href": "en/prep.html"},
]

PAD_LEFT, PAD_TOP, PAD_BOTTOM, PAD_RIGHT = 196, 48, 56, 34
COLW = 96
ROWH = 21
ZONE_GAP = 30

# ---- 读数据 ----
units = [dict(p, uid=p["book"] + "-u1", page=None, raw=p["theme"],
              fromContents=False, prep=True) for p in PREP]
for bid in BOOKS:
    th = json.load(open(os.path.join(EN, bid, "themes.json"), encoding="utf-8"))
    uj = json.load(open(os.path.join(EN, bid, "units.json"), encoding="utf-8"))
    meta = {u["no"]: u for u in uj["units"]}
    for no_s, theme in th["units"].items():
        no = int(no_s)
        u = meta.get(no, {})
        units.append({
            "book": bid, "li": LIDX[bid], "no": no,
            "uid": "%s-u%d" % (bid, no),
            "name": u.get("name", ""),
            "page": (u.get("pages") or {}).get("printed_start"),
            "theme": theme,
            "raw": th.get("raw", {}).get(no_s, theme),
            "fromContents": th["source"] == "contents",
        })

by_theme = collections.defaultdict(list)
for u in units:
    by_theme[u["theme"]].append(u)
for arr in by_theme.values():
    arr.sort(key=lambda u: u["li"])

# ---- 排序：反复出现的在上（次数降序、同次数按首层），只讲一次的在下（按册次）----
multi = sorted([t for t, a in by_theme.items() if len(a) > 1],
               key=lambda t: (-len(by_theme[t]), by_theme[t][0]["li"], t))
single = sorted([t for t, a in by_theme.items() if len(a) == 1],
                key=lambda t: (by_theme[t][0]["li"], t))
order = multi + single

y = PAD_TOP
themes, points, separators = [], [], []
for zone, names in enumerate((multi, single)):
    if zone == 1:
        y += ZONE_GAP
    separators.append({
        "y": y - 8,
        "text": ("%d 条话题讲过不止一次 —— 上面这些线才是「真的回来了」" % len(multi))
                if zone == 0 else
                ("%d 条话题只讲一次 —— 每册新开的话题都在这儿" % len(single)),
    })
    y += 18
    for name in names:
        arr = by_theme[name]
        cnt = [0] * len(LAYERS)
        for u in arr:
            cnt[u["li"]] += 1
        themes.append({
            "name": name, "y": y, "n": len(arr), "counts": cnt,
            "zone": zone, "books": [u["book"] for u in arr],
            "raws": sorted({u["raw"] for u in arr if u["raw"] != name}),
        })
        # 同一册同一话题下若有两个单元，左右错开
        per = collections.Counter()
        for u in arr:
            k = per[u["li"]]
            per[u["li"]] += 1
            x = PAD_LEFT + u["li"] * COLW + COLW / 2.0 + (k * 13 - 6.5 if k else 0)
            points.append({
                "x": round(x, 1), "y": y, "r": 5.2,
                "row": len(themes) - 1, "li": u["li"],
                "book": u["book"], "unit": u["uid"], "no": u["no"],
                "name": u["name"], "pg": u["page"], "theme": name,
                "raw": u["raw"], "hollow": 1 if not u["fromContents"] else 0,
                "prep": 1 if u.get("prep") else 0,
                "href": u.get("href") or ("en/%s/index.html?u=%s" % (u["book"], u["uid"])),
            })
        y += ROWH

H = round(y + PAD_BOTTOM)
NCOL = 2 + len(BOOKS)
W = PAD_LEFT + NCOL * COLW + PAD_RIGHT

links = []
for t in themes:
    ps = [p for p in points if p["row"] == themes.index(t)]
    for a, b in zip(ps, ps[1:]):
        links.append({"x1": a["x"], "y1": a["y"], "x2": b["x"], "y2": b["y"],
                      "gap": b["li"] - a["li"]})

payload = {
    "W": W, "H": H, "padLeft": PAD_LEFT, "padTop": PAD_TOP,
    "cols": [{"label": LAYERS[i], "x": PAD_LEFT + i * COLW + COLW / 2.0} for i in range(NCOL)],
    "rows": themes, "points": points, "links": links, "seps": separators,
    "stats": {
        "units": len(units), "themes": len(themes),
        "multi": len(multi), "single": len(single),
        "top": {"name": multi[0], "n": len(by_theme[multi[0]])} if multi else None,
        "manual": sum(1 for u in units if not u["fromContents"]),
    },
}

tpl = open(TPL, encoding="utf-8").read()
tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
# 话题数会随归并变（57 -> 55），正文里的两个数字从数据来
html = (html.replace("{{N_MULTI}}", str(len(multi)))
            .replace("{{N_SINGLE}}", str(len(single))))
# 词这一层的数字：650 个词只有 8 个回来，这条注释的分量比图本身还重
_v = vocab_stat()
html = (html.replace("{{V_TOKENS}}", str(_v["tokens"]))
            .replace("{{V_UNIQUE}}", str(_v["unique"]))
            .replace("{{V_REPEAT}}", str(len(_v["repeated"])))
            .replace("{{V_AVG}}", str(_v["perUnit"]["avg"]))
            .replace("{{V_MIN}}", str(_v["perUnit"]["min"]))
            .replace("{{V_MAX}}", str(_v["perUnit"]["max"]))
            .replace("{{V_NOTE}}", _v["note"]))
html = html.replace('viewBox="0 0 1000 700"', 'viewBox="0 0 %d %d"' % (W, H))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)

print("单元 %d | 话题 %d（多次 %d / 单次 %d）| 画布 %d × %d"
      % (len(units), len(themes), len(multi), len(single), W, H))
print("\n反复出现的：")
for t in multi:
    print("  %-24s %d 次  %s" % (t, len(by_theme[t]),
                                 ",".join(LAYERS[LIDX[u["book"]]] for u in by_theme[t])))
print("\n只讲一次的 %d 条：" % len(single))
for i in range(0, len(single), 4):
    print("   " + " / ".join(single[i:i + 4]))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
