# -*- coding: utf-8 -*-
"""生成 output/web/enmap.html —— 小学英语 8 册，按「Marble 英语域 × 话题 × 册次」排开

与数学（主题 × 册次）、语文（能力线 × 册次）同一套规矩，只是多了一层：
  一列 = 一个 Marble 英语域，列的先后 = 该域在教材里第一次出现的（册, 单元）
  列里一根固定的竖桩 = 一条话题（单元场景）
  一个点 = 一条单元目标

英语条目（type 全是 function）不像数学概念那样自带「主题」，
所以二级靠话题撑起来：`data/derived/en/<book>/themes.json` 里按单元归并出来的话题名。
同一个话题在同一个域里只占一根桩，跨册出现就往上串成一缕——「这条场景讲过几次」在图上是一根竖线。

五下、六下两册的 units/*.json 里 objectives 是空的（条目还没抽），
所以那两行有册名、没有点。图上照实留空，不拿 0 去顶。
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marble_scopes as MS

from en_vocab import stat as vocab_stat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符
EN = os.path.join(ROOT, "data", "derived", "en")
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
TPL = os.path.join(ROOT, "web", "templates", "enmap.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "enmap.html")

LAYERS = ["一年级上", "一年级下", "三年级上", "三年级下", "四年级上", "四年级下",
          "五年级上", "五年级下", "六年级上", "六年级下"]
BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b", "en-g6a", "en-g6b"]
LIDX = {b: i + 2 for i, b in enumerate(BOOKS)}     # 最下两行留给 一年级上/一年级下 的预备层

# 一年级上/一年级下 不是教材（英语教材从三年级起），这两格指向已有的家长指南 en/prep.html：
# 课标把 1–2 年级定为「预备级，以视听说为主」，所以这两年做的是同一件事，图上就是一个话题讲两次。
PREP = [
    {"book": "en-p1a", "li": 0, "no": 1,
     "uname": "预备级第一年：每天 15 分钟听、每周 3 次看图读、每天 5 句指令",
     "name": "预备级第一年：每天 15 分钟听、每周 3 次看图读、每天 5 句指令",
     "pile": "Listening & Speaking", "href": "en/prep.html"},
    {"book": "en-p1b", "li": 1, "no": 1,
     "uname": "预备级第二年：同一套做法往下走，两级都「以视听说为主」",
     "name": "预备级第二年：同一套做法往下走，两级都「以视听说为主」",
     "pile": "Listening & Speaking", "href": "en/prep.html"},
]

# 版面：纵轴是册次（一年级上 在最下、六年级下 在最上），横轴是域，列里是话题桩——同一朝向。
# 桩距压到 13：44 根桩的那一列也只有 572 宽，整幅能塞进 1225 的容器，不用横向拖。
PAD_LEFT, PAD_TOP, PAD_BOTTOM, PAD_RIGHT = 88, 50, 250, 28
ROWH = 64
PW = 13            # 桩距
DOM_PAD = 18       # 列内左右留白
DOM_GAP = 10       # 列间距

# ---- 话题的「用途」分组：域里再分一次 ----
# 口语交际一列 44 根桩全是「能说点什么」，彼此没有先后关系，读起来是一排平行的钉子。
# 所以按「这条话题在拿语言干什么」再分六组（外加预备级一组）：从事物 → 人 → 场景 → 活动 → 人际 → 想法。
# 组的先后是用户定的（从具体到抽象），组内仍按教材首现；一个话题属于哪一组是话题自己的属性，
# 与它落在哪个域无关，所以词汇、拼读那几列也套同一套（那几列的桩本来就取自同一批话题）。
TOPIC_GROUP = [
    ("预备级", ["Listening & Speaking"]),
    ("识别与描述事物", ["School things", "Body", "Colours", "Animals", "Fruit", "Clothes",
                    "Food", "Pets", "Nature", "Places", "School subjects", "Numbers", "Positions"]),
    ("描述人、情绪、状态", ["Describing people", "Feelings", "Healthy diet", "Self-care", "Family"]),
    ("场景与时间", ["Time", "Birthdays", "Weather", "Seasons", "Daily life", "Home",
                "School", "Transport", "Shopping"]),
    ("活动、爱好、工作", ["Sports", "Hobbies", "Jobs", "Chores"]),
    ("人际、道德、社会话题", ["Peer interaction", "Helping each other", "Caring for elderly people",
                      "Rules", "Festivals", "The environment", "Natural disasters",
                      "Modern world", "Greetings", "Names"]),
    ("表达想法与逻辑", ["Plans", "Comparison", "Solving problems"]),
]
GIDX = {}
for _gi, (_gn, _arr) in enumerate(TOPIC_GROUP):
    for _t in _arr:
        GIDX[_t] = _gi

# ---- 读数据 ----
unit_meta, theme_of = {}, {}
for bid in BOOKS:
    th = json.load(open(os.path.join(EN, bid, "themes.json"), encoding="utf-8"))
    uj = json.load(open(os.path.join(EN, bid, "units.json"), encoding="utf-8"))
    for u in uj["units"]:
        unit_meta["%s-u%d" % (bid, u["no"])] = dict(u, book=bid, uid="%s-u%d" % (bid, u["no"]),
                                                    li=LIDX[bid], fromContents=th["source"] == "contents")
    for no_s, theme in th["units"].items():
        theme_of["%s-u%s" % (bid, no_s)] = theme

_d = json.load(open(CONCEPTS, encoding="utf-8"))
_raw = [c for c in _d["concepts"] if c["subject"] in ("en", "eng") and c["unit_id"] in unit_meta]

items = []
for i, c in enumerate(_raw):
    u = unit_meta[c["unit_id"]]
    items.append({
        "i": i, "dom": MS.cls_en(c), "name": c["name"],
        "pile": theme_of.get(c["unit_id"]) or u["name"],
        "li": u["li"], "no": u["no"], "book": u["book"], "unit": u["uid"],
        "uname": u["name"], "pg": (u.get("pages") or {}).get("printed_start"),
        "href": "en/%s/index.html?u=%s" % (u["book"], u["uid"]),
        "prep": 0,
    })
for p in PREP:
    items.append(dict(p, i=len(items), dom=MS.SPEAK, li=p["li"], no=p["no"],
                      unit="%s-u%d" % (p["book"], p["no"]), pg=None, prep=1))

# ---- 三层分组 ----
by_dom = collections.defaultdict(list)
for it in items:
    by_dom[it["dom"]].append(it)
by_pile = {d: collections.defaultdict(list) for d in by_dom}
for d, arr in by_dom.items():
    for it in arr:
        by_pile[d][it["pile"]].append(it)
for d in by_pile:
    for arr in by_pile[d].values():
        arr.sort(key=lambda it: (it["li"], it["no"], it["i"]))

# 列序 = 每个域第一次出现的（册, 单元）——和语文、数学同一套：列的先后就是教材时间轴
def _first_of(d):
    it = min(by_dom[d], key=lambda it: (it["li"], it["no"], it["i"]))
    return (it["li"], it["no"], it["i"])

dom_order = sorted(by_dom, key=_first_of)
# 桩序 = 先按用途组（组的先后由 TOPIC_GROUP 定），组内再按该话题在这个域里第一次出现的（册, 单元）
def _pile_key(d, p):
    it = by_pile[d][p][0]
    return (GIDX.get(p, len(TOPIC_GROUP)), it["li"], it["no"], it["i"])

_unmapped = sorted({p for d in by_pile for p in by_pile[d] if p not in GIDX})
assert not _unmapped, "有话题没进用途分组，先补 TOPIC_GROUP：%s" % "、".join(_unmapped)

# ---- 版面 ----
ROWY = [round(PAD_TOP + (len(LAYERS) - 1 - i) * ROWH, 1) for i in range(len(LAYERS))]
H = round(PAD_TOP + len(LAYERS) * ROWH + PAD_BOTTOM)

doms, points, links = [], [], []
x = PAD_LEFT + DOM_GAP
for di, d in enumerate(dom_order):
    pl = sorted(by_pile[d], key=lambda p: _pile_key(d, p))
    nb = len(pl)
    w = nb * PW + DOM_PAD
    piles = []
    for pi, p in enumerate(pl):
        px = round(x + DOM_PAD / 2.0 + (pi + 0.5) * PW, 1)
        arr = by_pile[d][p]
        books = sorted({it["li"] for it in arr})
        piles.append({"name": p, "x": px, "n": len(arr), "books": books,
                      "recur": len(books)})
        # 同一桩同一册下若有多条，纵向错开（先出现的在下面），间距按该桩单册最多条数收
        per = collections.Counter()
        mx = max(collections.Counter(it["li"] for it in arr).values())
        step = min(13.0, 52.0 / max(1, mx - 1))
        for it in arr:
            k = per[it["li"]]
            per[it["li"]] += 1
            n_k = collections.Counter(it2["li"] for it2 in arr)[it["li"]]
            off = (k - (n_k - 1) / 2.0) * step if n_k > 1 else 0
            points.append({
                "x": px, "y": round(ROWY[it["li"]] + off, 1), "r": 3.4,
                "di": di, "pi": pi, "li": it["li"], "dom": d,
                "pile": p, "name": it["name"],
                "book": it["book"], "unit": it["unit"], "no": it["no"],
                "uname": it["uname"], "pg": it["pg"], "href": it["href"],
                "prep": it["prep"],
            })
        # 同桩相邻两点连一缕（跨册就长、同册就短）
        ps = [pt for pt in points if pt["di"] == di and pt["pi"] == pi]
        for a, b in zip(ps, ps[1:]):
            links.append({"d": di, "x1": a["x"], "y1": a["y"], "x2": b["x"], "y2": b["y"]})
    f = min(by_dom[d], key=lambda it: (it["li"], it["no"], it["i"]))
    # 组：桩已按组排好，所以同组连续，扫一遍就知道每组的 x 范围
    grp = []
    for pi, p in enumerate(pl):
        gi = GIDX[p]
        if not grp or grp[-1]["gi"] != gi:
            grp.append({"gi": gi, "name": TOPIC_GROUP[gi][0], "i0": pi, "i1": pi, "n": 0})
        grp[-1]["i1"] = pi
        grp[-1]["n"] += 1
    for g in grp:
        g["x0"] = round(x + DOM_PAD / 2.0 + g["i0"] * PW, 1)
        g["x1"] = round(x + DOM_PAD / 2.0 + (g["i1"] + 1) * PW, 1)
        g["cx"] = round((g["x0"] + g["x1"]) / 2.0, 1)
    doms.append({
        "dom": d, "name": MS.EN_DOM_CN.get(d, d),
        "x": round(x, 1), "w": round(w, 1), "cx": round(x + w / 2.0, 1),
        "n": len(by_dom[d]), "np": nb, "piles": piles, "groups": grp,
        "from": "%s 第 %d 单元" % (LAYERS[f["li"]], f["no"]),
        "fromPrep": 1 if f["prep"] else 0,
        "fromDom": MS.EN_DOM_CN.get(d, d),
    })
    x += w + DOM_GAP

W = round(x - DOM_GAP + PAD_RIGHT)

# 空行：有单元但没有一条条目（五下、六下）
_cnt = collections.Counter(it["li"] for it in items)
_nbook = len({it["li"] for it in items if not it["prep"]})
rows = []
for i in range(len(LAYERS)):
    rows.append({"label": LAYERS[i], "y": ROWY[i], "li": i,
                 "n": _cnt.get(i, 0), "empty": 1 if i >= 2 and _cnt.get(i, 0) == 0 else 0})

payload = {
    "W": W, "H": H, "padLeft": PAD_LEFT, "padTop": PAD_TOP, "padBottom": PAD_BOTTOM,
    "padRight": PAD_RIGHT,
    "doms": doms, "rows": rows, "points": points, "links": links,
    "stats": {
        "items": len(items), "ndom": len(doms),
        "piles": sum(d["np"] for d in doms),
        "books": _nbook,
        "empty": [LAYERS[r["li"]] for r in rows if r["empty"]],
    },
}

# ---------- 图上看不出来的四件事 ----------
_ment = [it for it in items if not it["prep"]]
_nodom = [d for d in MS.EN_DOM_CN if d not in by_dom]
_spk = len(by_dom[MS.SPEAK])
_top = max(doms, key=lambda d: d["n"])
_repeat = [p for d in doms for p in d["piles"] if p["n"] > 1]
_cross = [p for d in doms for p in d["piles"] if len(p["books"]) > 1]
_noitem = [r["label"] for r in rows if r["empty"]]
# 最长的一根桩（跨册最多），底部那条说明要用
_tp = max(((d["name"], p) for d in doms for p in d["piles"]),
          key=lambda t: (len(t[1]["books"]), t[1]["n"]))
_tp_desc = "「%s」（%s域）跨 %d 册 %d 条 —— %s" % (
    _tp[1]["name"], _tp[0], len(_tp[1]["books"]), _tp[1]["n"],
    " / ".join(LAYERS[i] for i in _tp[1]["books"]))

reads = "".join('<div class="note"><b>%s</b><span>%s</span></div>' % (a, b) for a, b in [
    ("只有 %d 列，是因为条目本身是「能做什么」" % len(doms),
     "英语这 %d 条条目（data/derived/concepts.json 里 subject=en）type 全是 <code>function</code>——"
     "抽的是每个单元「学生能听会说能做什么」，不是知识点。所以 %d 个域里有落点的只有 %d 个，"
     "%s 这 %d 个域在小学 8 册 0 条。这是抽取口径的产物，不是说教材没有阅读和写作："
     "六上一册就有 Read and write 板块，只是那些内容没被抽成条目。"
     % (len(items), len(MS.EN_DOM_CN), len(doms), "、".join(MS.EN_DOM_CN[d] for d in _nodom), len(_nodom))),
    ("一根柱：%s 占了 %d%%" % (_top["name"], round(_top["n"] * 100.0 / len(items))),
     "%s %d 条，摊在 %d 条话题上，平均一条话题 %.1f 条；其余 %d 列加起来才 %d 条。"
     "形状难看但是实话——小学英语的单元目标本来就是「围绕一个场景能说几句」，"
     "所以这一列不是「分类分歪了」，而是教材自己就把绝大部份目标写成了说话。"
     % (_top["name"], _top["n"], _top["np"], _top["n"] / float(_top["np"]),
        len(doms) - 1, len(items) - _top["n"])),
    ("话题会隔册回来",
     "%d 根桩里 %d 根装了两条以上、%d 根跨册出现——跨册的那些就是图上拉得长的那几缕，"
     "一条场景隔一两个学期再讲一遍。同册内就重复的桩有 %d 根。"
     % (payload["stats"]["piles"], len(_repeat), len(_cross),
        len([p for p in _repeat if len(p["books"]) == 1]))),
    ("两行是空的，不是零",
     "%s 两册有单元、有话题，但 <code>units/*.json</code> 里 objectives 是空的——条目还没抽。"
     "图上照实留空。别把它读成「这两册没有内容」。" % "、".join(_noitem) if _noitem else
     "8 册都有条目。"),
])
tpl = open(TPL, encoding="utf-8").read()
tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
html = (html.replace("{{N_DOMS}}", str(len(doms)))
            .replace("{{N_PILES}}", str(payload["stats"]["piles"]))
            .replace("{{N_ITEMS}}", str(len(items)))
            .replace("{{N_BOOKS}}", str(payload["stats"]["books"]))
            .replace("{{TOP_PILE}}", _tp[1]["name"])
            .replace("{{TOP_PILE_DOM}}", _tp[0])
            .replace("{{TOP_PILE_DESC}}", _tp_desc))
html = html.replace("{{READS}}", reads)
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

print("条目 %d | 域 %d | 桩 %d | 画布 %d × %d | 空行 %s"
      % (len(items), len(doms), payload["stats"]["piles"], W, H, _noitem))
for d in doms:
    print("  %-8s %3d 条 %2d 桩 宽 %4d 首现 %s" % (d["name"], d["n"], d["np"], d["w"], d["from"]))
print("无落点的域：%s" % ("、".join(MS.EN_DOM_CN[d] for d in _nodom) or "无"))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
