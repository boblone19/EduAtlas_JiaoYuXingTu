# -*- coding: utf-8 -*-
"""生成 output/web/enmap.html —— 小学英语 81 个单元按「话题 × 册次」排开

数学那张是「主题 × 册次」的网格，语文是「能力线 × 册次」，这张是「话题 × 册次」。
三者口径不同，形状也不同：数学和语文是纵向的链，英语是**话题带**——
一个单元就是一个话题，81 个单元落在 57 个话题上，其中 16 个话题讲过不止一次。

数据来源 data/derived/en/<book>/themes.json（见 scripts/extract_en_themes.py）：
  units = 归并后的话题名，raw = 教材目录上的原话。
五年级下、六年级下 那两册的教材没有话题栏（另一套版式），话题是按单元标题人工定的，
图上用**空心点**标出来，不跟教材原话混在一起。

分两个区：
  上区「反复出现的话题」按出现次数降序，读的是「哪条线真的回来了」；
  下区「只讲一次的话题」按册次排，读的是「每册新开了哪些话题」。
"""
import collections
import json
import os

from en_vocab import stat as vocab_stat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
EN = os.path.join(ROOT, "data", "derived", "en")
TPL = os.path.join(ROOT, "web", "templates", "enmap.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "enmap.html")

LAYERS = ["一年级上", "一年级下", "三年级上", "三年级下", "四年级上", "四年级下", "五年级上", "五年级下", "六年级上", "六年级下"]
BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b", "en-g6a", "en-g6b"]
LIDX = {b: i + 2 for i, b in enumerate(BOOKS)}     # 横轴最左两格留给 一年级上/一年级下 的预备层

# 一年级上/一年级下 不是教材（英语教材从三年级起）。这两格指向已有的家长指南 en/prep.html：
# 课标把 1–2 年级定为「预备级，以视听说为主」，所以这两年做的是同一件事，图上就是一个话题讲两次。
PREP = [
    {"book": "en-p1a", "li": 0, "no": 1,
     "name": "预备级第一年：每天 15 分钟听、每周 3 次看图读、每天 5 句指令",
     "theme": "Listening & Speaking", "href": "en/prep.html"},
    {"book": "en-p1b", "li": 1, "no": 1,
     "name": "预备级第二年：同一套做法往下走，两级都「以视听说为主」",
     "theme": "Listening & Speaking", "href": "en/prep.html"},
]

# 版面：纵轴是册次（一年级上 在最下、六年级下 在最上），横轴是话题——和语文、数学那两张同一个朝向。
# 话题比册多得多（56 对 10），所以列窄、行高，话题名竖排在底下。
PAD_LEFT, PAD_TOP, PAD_BOTTOM, PAD_RIGHT = 78, 46, 158, 34
COLW = 30
ROWH = 64
ZONE_GAP = 26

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

# ---- 排序：整张图按话题第一次出现的册次排（与数学、语文同一套：列的先后 = 教材时间轴）----
# 旧版把「反复出现的话题」按次数降序摆左边、单次话题摆右边，读的是「哪条线真的回来了」；
# 但那是按分类法读数，不是教材顺序——三上第 3 单元的 Numbers 会被推到最右边去。
# 「回来了」这件事改由列底那个 ×N 承担，不再靠列的左右位置表达。
multi = sorted([t for t, a in by_theme.items() if len(a) > 1],
               key=lambda t: (by_theme[t][0]["li"], by_theme[t][0]["no"], -len(by_theme[t]), t))
single = sorted([t for t, a in by_theme.items() if len(a) == 1],
                key=lambda t: (by_theme[t][0]["li"], by_theme[t][0]["no"], t))
order = sorted(by_theme, key=lambda t: (by_theme[t][0]["li"], by_theme[t][0]["no"],
                                        -len(by_theme[t]), t))

# 图上比教材多一条话题：预备级那两格（一年级上/一年级下）共用「Listening & Speaking」。
# 分区标题和统计条要分清「教材 17 条」和「图上 18 条」，否则和下面读数打架。
_prep_only = [t for t in multi if all(u.get("prep") for u in by_theme[t])]
_multi_ment = [t for t in multi if t not in _prep_only]
assert len(_multi_ment) == 17 and len(_prep_only) == 1, "预备级那条话题变了，标题要重写"

# ---- 版面：纵轴册次（一年级上 最下、六年级下 最上），横轴话题；左边一区是「回来过的」，右边是「只讲一次的」----
ROWY = [round(PAD_TOP + (len(LAYERS) - 1 - i) * ROWH, 1) for i in range(len(LAYERS))]  # 册 i 的行中线
H = round(PAD_TOP + len(LAYERS) * ROWH + PAD_BOTTOM)

x = PAD_LEFT
themes, points, separators = [], [], []
# 不再分「反复区 / 单次区」两块底色：列序就是教材时间轴，一条话题讲过几次写在列底的 ×N 上
separators.append({
    "x": round(x, 1), "zone": 0,
    "text": "%d 条话题按第一次出现的册次排 —— 列底的 ×N 是它被讲过几次"
            % len(by_theme),
})
for name in order:
        arr = by_theme[name]
        cnt = [0] * len(LAYERS)
        for u in arr:
            cnt[u["li"]] += 1
        cx = x + COLW / 2.0
        themes.append({
            "name": name, "x": round(cx, 1), "n": len(arr), "counts": cnt,
            "zone": 0, "recur": len(arr), "books": [u["book"] for u in arr],
            "raws": sorted({u["raw"] for u in arr if u["raw"] != name}),
        })
        # 同一册同一话题下若有两个单元，上下错开：先出现的那个在下面
        per = collections.Counter()
        for u in arr:
            k = per[u["li"]]
            per[u["li"]] += 1
            y = ROWY[u["li"]] + (7 - k * 14)
            points.append({
                "x": round(cx, 1), "y": round(y, 1), "r": 5.2,
                "col": len(themes) - 1, "li": u["li"],
                "book": u["book"], "unit": u["uid"], "no": u["no"],
                "name": u["name"], "pg": u["page"], "theme": name,
                "raw": u["raw"], "hollow": 1 if not u["fromContents"] else 0,
                "prep": 1 if u.get("prep") else 0,
                "href": u.get("href") or ("en/%s/index.html?u=%s" % (u["book"], u["uid"])),
            })
        x += COLW

W = round(x + PAD_RIGHT)

links = []
for ci, t in enumerate(themes):
    ps = [p for p in points if p["col"] == ci]
    for a, b in zip(ps, ps[1:]):
        links.append({"x1": a["x"], "y1": a["y"], "x2": b["x"], "y2": b["y"],
                      "gap": b["li"] - a["li"]})

payload = {
    "W": W, "H": H, "padLeft": PAD_LEFT, "padTop": PAD_TOP, "padBottom": PAD_BOTTOM,
    "cols": themes,
    "rows": [{"label": LAYERS[i], "y": ROWY[i], "li": i} for i in range(len(LAYERS))],
    "points": points, "links": links, "seps": separators,
    "stats": {
        "units": len(units), "themes": len(themes),
        "multi": len(_multi_ment), "single": len(single),
        # 「最长一条」要按次数取，不能拿 multi[0]——multi 现在按首现排序，头一条是预备级那条 2 次的
        "top": (lambda t: {"name": t, "n": len(by_theme[t])})(
            max(multi, key=lambda t: (len(by_theme[t]), -by_theme[t][0]["li"]))) if multi else None,
        "manual": sum(1 for u in units if not u["fromContents"]),
    },
}

# ---------- 图上看不出来的四件事 ----------
# 与数学那张（build_map.py 的 READS）同一套做法：分成两块回答不同的问题——
# 上面 5 条 note 答「这一条话题怎么回事」，这里答「整张图的形状是怎么来的」。
# 口径统一用**教材里的 81 个单元**，图上最左两格预备级不算（它不是单元，是两年同一件事）。
_ment = [u for u in units if not u.get("prep")]
_bt = collections.defaultdict(list)
for u in _ment:
    _bt[u["theme"]].append(u)
_multi2 = [t for t, a in _bt.items() if len(a) > 1]
_single2 = [t for t, a in _bt.items() if len(a) == 1]
_cross = [t for t in _multi2 if len({u["li"] for u in _bt[t]}) > 1]
_same = [t for t in _multi2 if len({u["li"] for u in _bt[t]}) == 1]
# 同一册内部出现两次的话题（与「只在本册重复」是两件事，别混）
_inbook = {}
for _t, _a in _bt.items():
    _c = collections.Counter(u["li"] for u in _a)
    if max(_c.values()) > 1:
        _inbook[_t] = [u for u in _a if _c[u["li"]] > 1]
_n_units = collections.Counter(u["li"] for u in _ment)
_seen, _new = set(), collections.Counter()
for u in sorted(_ment, key=lambda u: (u["li"], u["no"])):
    if u["theme"] not in _seen:
        _seen.add(u["theme"])
        _new[u["li"]] += 1
_half = len(_new) // 2                         # 前四册 / 后四册（li 2–5 / 6–9）
_front_new = sum(_new[i] for i in range(2, 2 + _half))
_back_new = sum(_new[i] for i in range(2 + _half, 2 + 2 * _half))
_front_u = sum(_n_units[i] for i in range(2, 2 + _half))
_back_u = sum(_n_units[i] for i in range(2 + _half, 2 + 2 * _half))

assert len(_ment) == 81 and len(_bt) == 55, "教材单元/话题数变了，读数要重算"
assert len(_multi2) == 17 and len(_single2) == 38, "多次/单次的分法变了"
assert len(_same) == 0, "出现了「只在本册重复、不跨册」的话题，第 2 条要重写"
assert set(_inbook) == {"Festivals", "Helping each other"}, "当册内重复两次的话题变了"
# 当册重复的那几个单元，写成「六年级上 第 3 单元」这样，免得文案与数据脱节
_parts = []
for _t, _a in _inbook.items():
    _c2 = collections.Counter(u["li"] for u in _a)
    _parts.append("%s（%s）" % (_t, " / ".join(
        "%s 第 %d 单元" % (LAYERS[u["li"]], u["no"]) for u in _a if _c2[u["li"]] > 1)))
_inbook_txt = "；".join(_parts)
assert _new[2] == _n_units[2] == 10, "三年级上 不再是 10 个单元 10 个新话题"
assert max(_n_units.values()) == 12 and _n_units[2 + _half + 1] == 12, "五年级下 不再是唯一 12 单元的册"

reads = "".join('<div class="note"><b>%s</b><span>%s</span></div>' % (a, b) for a, b in [
    ("一半在还账",
     "55 条话题里 %d 条只讲一次（装 %d 个单元），回来的 %d 条装下其余 %d 个单元——"
     "一半以上的单元在讲已经出现过的话题。图上只标了 ×N，所以「%d 对 %d」这个比例得算才看得见。"
     % (len(_single2), len(_single2), len(_multi2),
        len(_ment) - len(_single2), len(_ment) - len(_single2), len(_single2))),
    ("隔册回来",
     "回来的 %d 条全部隔了至少一册，没有一条是「只在本册重复」的——"
     "所以这套教材的复习基本是下个学期再开一次，而不是当册巩固；图上连线越长，隔得越久。"
     "当册内就重复的只有 %d 条：%s。"
     % (len(_multi2), len(_inbook), _inbook_txt)),
    ("越开越少",
     "三年级上 10 个单元全是新话题，到 六年级下 只剩 %d 个新的。前四册开 %d 条新话题（%d 个单元），"
     "后四册只开 %d 条（%d 个单元）——后四册有 %d 个单元在还旧账。图上只看得出「越往上越稀」，稀到什么程度得算。"
     % (_new[9], _front_new, _front_u, _back_new, _back_u, _back_u - _back_new)),
    ("一册十格",
     "除了 五年级下 12 个、六年级下 9 个，其余六册都是 10 个单元——英语是按「每学期 10 个话题」切平的，"
     "所以图上每一行都是十来个点，横着看过去很匀。数学那张不是：一册 7–10 个单元，"
     "行的高低一样但格子疏密差得多。"),
])
tpl = open(TPL, encoding="utf-8").read()
tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
# 话题数会随归并变（57 -> 55），正文里的两个数字从数据来
html = (html.replace("{{N_MULTI}}", str(len(_multi_ment)))
            .replace("{{N_SINGLE}}", str(len(single)))
            .replace("{{N_THEMES}}", str(len(themes))))
html = html.replace("{{READS}}", reads)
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
                                 ",".join(LAYERS[u["li"]] for u in by_theme[t])))
print("\n只讲一次的 %d 条：" % len(single))
for i in range(0, len(single), 4):
    print("   " + " / ".join(single[i:i + 4]))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
