# -*- coding: utf-8 -*-
"""生成 output/web/enmap.html —— 小学英语，按「Marble 英语域 × 话题 × 册次」排开

与数学（主题 × 册次）、语文（能力线 × 册次）同一套规矩，只是多了一层：
  一列 = 一个 Marble 英语域，列的先后 = 该域在教材里第一次出现的（册, 单元）
  列里一根固定的竖桩 = 一条话题（单元场景）
  一个点 = 一条能做的事（单元目标 / 教材印的功能问句）

**两个版本，同一张图，页面上切换**（D-255）：
  xs = 湘少版（湖南少年儿童出版社，主编白解红）小学 8 册。
       点 = 教材正文前那张 Objectives & Tasks 目标表的 can-do 句。
       五下、六下两册是改版后的新排版，教材没印目标表，行内留空。
  rj = 人教版（人民教育出版社）小学 8 册。
       人教版 8 册都没有 Objectives 表，点 = 各单元 Let's talk 里的功能问句原文，
       问句取不到就退到单元名；话题桩 = 单元名。

两套的域都用 marble_scopes.cls_en 判，所以横轴是同一把尺子。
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
RJ = os.path.join(EN, "_renjiao")
NEWED = os.path.join(EN, "_new_edition")   # 湘少版五下/六下的补录，见 extract_en_new_edition.py
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
TPL = os.path.join(ROOT, "web", "templates", "enmap.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "enmap.html")

LAYERS = ["一年级上", "一年级下", "三年级上", "三年级下", "四年级上", "四年级下",
          "五年级上", "五年级下", "六年级上", "六年级下"]
BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b", "en-g6a", "en-g6b"]
BOOKS_RJ = ["en-rj3a", "en-rj3b", "en-rj4a", "en-rj4b", "en-rj5a", "en-rj5b",
            "en-rj6a", "en-rj6b"]
# 湘少版里这两册是 2024 改版的新排版，教材没印 Objectives & Tasks 目标表，
# 条目改从正文取（Let's Practise 问句 → Listen and Say 功能句 → 单元名），产物在 _new_edition/
BOOKS_NEW = ["en-g5b", "en-g6b"]
SRC_CN = {"Practise": "Practise 问句", "Listen": "对话问句", "Title": "单元名"}
LIDX = {b: i + 2 for i, b in enumerate(BOOKS)}     # 最下两行留给 一年级上/一年级下 的预备层
LIDX.update({b: i + 2 for i, b in enumerate(BOOKS_RJ)})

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
PAD_LEFT, PAD_TOP, PAD_BOTTOM, PAD_RIGHT = 88, 50, 250, 28
ROWH = 64
PW = 13            # 桩距
DOM_PAD = 18       # 列内左右留白
DOM_GAP = 10       # 列间距

# ---- 话题的「用途」分组：域里再分一次 ----
# 口语交际一列 40+ 根桩全是「能说点什么」，彼此没有先后关系，读起来是一排平行的钉子。
# 所以按「这条话题在拿语言干什么」再分组（外加预备级一组）：从事物 → 人 → 场景 → 活动 → 人际 → 想法。
TOPIC_GROUP = [
    ("预备级", ["Listening & Speaking"]),
    ("识别与描述事物", ["School things", "Body", "Colours", "Animals", "Fruit", "Clothes",
                    "Food", "Pets", "Nature", "Places", "School subjects", "Numbers", "Positions",
                    # 五下/六下：单元名当桩（这几条讲地点与自然）
                    "There’s a post office near my school", "Our Earth looks like this in space",
                    "Look at these beautiful places in the world"]),
    ("描述人、情绪、状态", ["Describing people", "Feelings", "Healthy diet", "Self-care", "Family",
                    "He’s kind to children", "We should learn to take care of ourselves",
                    "I’m not afraid!"]),
    ("场景与时间", ["Time", "Birthdays", "Weather", "Seasons", "Daily life", "Home",
                "School", "Transport", "Shopping",
                "When’s your birthday?", "Where were you yesterday?", "Where did you go?"]),
    ("活动、爱好、工作", ["Sports", "Hobbies", "Jobs", "Chores",
                  "Let’s make a kite", "I’ll make a beautiful card", "Who was first?",
                  "A family outing", "Anne wanted to dance"]),
    ("人际、道德、社会话题", ["Peer interaction", "Helping each other", "Caring for elderly people",
                      "Rules", "Festivals", "The environment", "Natural disasters",
                      "Modern world", "Greetings", "Names",
                      "Don’t talk here", "Can you show me the way to the Xinhua Hotel?",
                      "Planting trees is good for us", "International Children’s Day"]),
    ("表达想法与逻辑", ["Plans", "Comparison", "Solving problems",
                  "We’re going to read stories", "We’re going to do some research",
                  "Some stories are more interesting"]),
]

# 人教版的桩是单元名（教材目录印的那一行），44 个互不相同的说法，按同一套用途语义分组。
# 组数与语义和湘少版一致，只是组名同一批；预备级不适用于人教版（没有预备层）。
TOPIC_GROUP_RJ = [
    ("识别与描述事物", ["School things", "Toys", "Drinks and fruits", "Food", "Clothes",
                    "Animals", "Colours", "My classroom", "School subjects", "Around the world"]),
    ("描述人、情绪、状态", ["Friends", "My family", "My class", "My feelings", "Be yourself", "Heroes"]),
    ("场景与时间", ["Weather", "Seasons", "My day", "Last weekend", "Special days",
                "Celebration days", "Then and now", "My school calendar", "Transport",
                "Where did you go?"]),
    ("活动、爱好、工作", ["Sports", "Hobbies", "Fun activities", "Jobs", "Workplaces",
                   "After-school activities", "Weekend activities", "Travelling",
                   "Planting and growing"]),
    ("人际、道德、社会话题", ["Greetings", "Putting things in order", "A tidy house",
                      "Work quietly!", "Asking for directions"]),
    ("表达想法与逻辑", ["My favourite season", "When is the art show?", "Whose dog is it?",
                  "How tall are you?"]),
]


# 教材没给「用途」，但这一列必须有先后，所以这几个话题的归属是我补的（不是教材原文）
TOPIC_ADDED = ["Greetings", "Names", "Numbers", "Positions", "Family",
               "Solving problems", "Listening & Speaking"]


def _gidx(groups):
    out = {}
    for gi, (_gn, arr) in enumerate(groups):
        for t in arr:
            out[t] = gi
    return out


GIDX = _gidx(TOPIC_GROUP)
GIDX_RJ = _gidx(TOPIC_GROUP_RJ)


def items_xs():
    """湘少版：concepts.json 里 subject=en 的目标 + themes.json 的话题 + 五下/六下补录。"""
    unit_meta, theme_of = {}, {}
    for bid in BOOKS:
        th = json.load(open(os.path.join(EN, bid, "themes.json"), encoding="utf-8"))
        uj = json.load(open(os.path.join(EN, bid, "units.json"), encoding="utf-8"))
        for u in uj["units"]:
            unit_meta["%s-u%d" % (bid, u["no"])] = dict(
                u, book=bid, uid="%s-u%d" % (bid, u["no"]),
                li=LIDX[bid], fromContents=th["source"] == "contents")
        for no_s, theme in th["units"].items():
            theme_of["%s-u%s" % (bid, no_s)] = theme

    _d = json.load(open(CONCEPTS, encoding="utf-8"))
    _raw = [c for c in _d["concepts"]
            if c["subject"] in ("en", "eng") and c["unit_id"] in unit_meta]

    items = []
    for i, c in enumerate(_raw):
        u = unit_meta[c["unit_id"]]
        items.append({
            "i": i, "dom": MS.cls_en(c), "name": c["name"], "src": "目标表",
            "pile": theme_of.get(c["unit_id"]) or u["name"],
            "li": u["li"], "no": u["no"], "book": u["book"], "unit": u["uid"],
            "uname": u["name"], "pg": (u.get("pages") or {}).get("printed_start"),
            "href": "en/%s/index.html?u=%s" % (u["book"], u["uid"]),
            "prep": 0,
        })
    # 五下、六下：教材换了版式、没印目标表，条目从正文取（见 extract_en_new_edition.py）。
    # 桩 = 单元名（这两册不给话题栏），浮层里标出每条是从哪种板块来的。
    for bid in BOOKS_NEW:
        d = json.load(open(os.path.join(NEWED, bid + ".json"), encoding="utf-8"))
        for u in d["units"]:
            for txt in u["practise"]:
                items.append({
                    "i": len(items), "dom": MS.cls_en({"name": txt}), "name": txt,
                    "src": SRC_CN.get(u.get("src"), u.get("src")),
                    "pile": u["name"], "li": LIDX[bid], "no": u["no"],
                    "book": bid, "unit": "%s-u%d" % (bid, u["no"]),
                    "uname": u["name"], "pg": u.get("printed_start"),
                    "href": "en/%s/index.html?u=%s-u%d" % (bid, bid, u["no"]),
                    "prep": 0,
                })
    for p in PREP:
        items.append(dict(p, i=len(items), dom=MS.SPEAK, li=p["li"], no=p["no"],
                          unit="%s-u%d" % (p["book"], p["no"]), pg=None, prep=1, src=None))
    return items


def items_rj():
    """人教版：_renjiao/*.json 里的功能问句，桩 = 单元名。"""
    items = []
    for bid in BOOKS_RJ:
        d = json.load(open(os.path.join(RJ, bid + ".json"), encoding="utf-8"))
        for u in d["units"]:
            for k, txt in enumerate(u["practise"]):
                items.append({
                    "i": len(items), "dom": MS.cls_en({"name": txt}), "name": txt,
                    "pile": u["name"], "li": LIDX[bid], "no": u["no"],
                    "book": bid, "unit": "%s-u%d" % (bid, u["no"]),
                    "uname": u["name"], "pg": u.get("printed_start"),
                    "href": "", "prep": 0,
                })
    return items


def build(variant):
    """variant: xs | rj —— 返回 payload 与制图要用的中间量。"""
    is_rj = variant == "rj"
    items = items_rj() if is_rj else items_xs()
    groups = TOPIC_GROUP_RJ if is_rj else TOPIC_GROUP
    gidx = GIDX_RJ if is_rj else GIDX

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

    # 桩序 = 先按用途组，组内再按该话题在这个域里第一次出现的（册, 单元）
    def _pile_key(d, p):
        it = by_pile[d][p][0]
        return (gidx.get(p, len(groups)), it["li"], it["no"], it["i"])

    _unmapped = sorted({p for d in by_pile for p in by_pile[d] if p not in gidx})
    assert not _unmapped, "有话题没进用途分组，先补 TOPIC_GROUP%s：%s" % (
        "_RJ" if is_rj else "", "、".join(_unmapped))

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
            cnt_li = collections.Counter(it["li"] for it in arr)
            for it in arr:
                k = per[it["li"]]
                per[it["li"]] += 1
                n_k = cnt_li[it["li"]]
                off = (k - (n_k - 1) / 2.0) * step if n_k > 1 else 0
                points.append({
                    "x": px, "y": round(ROWY[it["li"]] + off, 1), "r": 3.4,
                    "di": di, "pi": pi, "li": it["li"], "dom": d,
                    "pile": p, "name": it["name"],
                    "book": it["book"], "unit": it["unit"], "no": it["no"],
                    "uname": it["uname"], "pg": it["pg"], "href": it["href"],
                    "prep": it["prep"], "src": it.get("src"),
                })
            # 同桩相邻两点连一缕（跨册就长、同册就短）
            ps = [pt for pt in points if pt["di"] == di and pt["pi"] == pi]
            for a, b in zip(ps, ps[1:]):
                links.append({"d": di, "x1": a["x"], "y1": a["y"],
                              "x2": b["x"], "y2": b["y"]})
        f = min(by_dom[d], key=lambda it: (it["li"], it["no"], it["i"]))
        # 组：桩已按组排好，所以同组连续，扫一遍就知道每组的 x 范围
        grp = []
        for pi, p in enumerate(pl):
            gi = gidx[p]
            if not grp or grp[-1]["gi"] != gi:
                grp.append({"gi": gi, "name": groups[gi][0], "i0": pi, "i1": pi, "n": 0})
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

    # 空行：有单元但没有一条条目
    _cnt = collections.Counter(it["li"] for it in items)
    _nbook = len({it["li"] for it in items if not it["prep"]})
    rows = []
    for i in range(len(LAYERS)):
        rows.append({"label": LAYERS[i], "y": ROWY[i], "li": i,
                     "n": _cnt.get(i, 0),
                     "empty": 1 if i >= 2 and _cnt.get(i, 0) == 0 else 0})

    # 口语交际那一列的桩按来源拆三个数：教材目录页原样 / 我补的归属 / 五下六下的单元名
    _spk_col = next((d for d in doms if d["dom"] == MS.SPEAK), None)
    _unit_piles = set()
    if not is_rj:
        for _b in BOOKS_NEW:
            _dn = json.load(open(os.path.join(NEWED, _b + ".json"), encoding="utf-8"))
            _unit_piles |= {_u["name"] for _u in _dn["units"]}
    _sp = [p["name"] for p in _spk_col["piles"]] if _spk_col else []
    _t_unit = sum(1 for p in _sp if p in _unit_piles)
    _t_add = sum(1 for p in _sp if p in TOPIC_ADDED)
    _t_raw = len(_sp) - _t_unit - _t_add

    payload = {
        "W": W, "H": H, "padLeft": PAD_LEFT, "padTop": PAD_TOP,
        "padBottom": PAD_BOTTOM, "padRight": PAD_RIGHT,
        "variant": variant,
        "publisher": "人民教育出版社" if is_rj else "湖南少年儿童出版社",
        "doms": doms, "rows": rows, "points": points, "links": links,
        "stats": {
            "items": len(items), "ndom": len(doms),
            "piles": sum(d["np"] for d in doms),
            "books": _nbook,
            "empty": [LAYERS[r["li"]] for r in rows if r["empty"]],
            "spkPiles": len(_sp), "topicRaw": _t_raw,
            "topicAdd": _t_add, "topicUnit": _t_unit,
        },
    }
    return payload, dict(items=items, by_dom=by_dom, doms=doms, rows=rows,
                         groups=groups, is_rj=is_rj)


def reads(payload, ctx):
    """每版各写一套「图上看不出来的事」，数字全从本版 payload 现算。"""
    items, by_dom, doms = ctx["items"], ctx["by_dom"], ctx["doms"]
    is_rj = ctx["is_rj"]
    _nodom = [d for d in MS.EN_DOM_CN if d not in by_dom]
    _spk = len(by_dom.get(MS.SPEAK, []))
    _top = max(doms, key=lambda d: d["n"])
    _repeat = [p for d in doms for p in d["piles"] if p["n"] > 1]
    _cross = [p for d in doms for p in d["piles"] if len(p["books"]) > 1]
    _noitem = [r["label"] for r in payload["rows"] if r["empty"]]
    _tp = max(((d["name"], p) for d in doms for p in d["piles"]),
              key=lambda t: (len(t[1]["books"]), t[1]["n"]))
    _tp_desc = "「%s」（%s域）跨 %d 册 %d 条 —— %s" % (
        _tp[1]["name"], _tp[0], len(_tp[1]["books"]), _tp[1]["n"],
        " / ".join(LAYERS[i] for i in _tp[1]["books"]))
    n = len(items)

    if is_rj:
        notes = [
            ("这版是<b>人教版</b>，不是湘少版",
             "人教版小学 8 册（三上–六下，人民教育出版社）正文前<b>没有</b>湘少版那张 Objectives &amp; Tasks "
             "目标表，所以「能做什么」不是抄教材的目标栏，而是<b>取每个单元 Let’s talk 里的功能问句原文</b>"
             "（%d 条点里 %d 条这样来的），问句取不到才退到单元名。每一条都能回到教材那一页，没有造句。"
             % (n, sum(1 for it in items if it["name"].endswith("?")))),
            ("单元名就是话题桩",
             "人教版不给话题栏，所以桩用<b>目录页印的单元名</b>（Greetings、School things…），"
             "44 个不同说法分六组，和湘少版那六组同一套语义。同名跨册（Animals 三下/四上、My day 四上/五下）"
             "在图上串成一根桩、一条长线——人教版真的把同一件事讲了两遍。"),
            ("一根柱：%s 占了 %d%%" % (_top["name"], round(_top["n"] * 100.0 / n)),
             "%s %d 条，摊在 %d 条话题上；其余 %d 列加起来 %d 条。"
             "和湘少版同一个原因：小学英语的单元目标本来就是「围绕一个场景能说几句」，"
             "而人教版把这件事写成了对话里的问句。" % (
                 _top["name"], _top["n"], _top["np"], len(doms) - 1, n - _top["n"])),
            ("%d 个域有落点，另外 %d 个是空的" % (len(doms), len(_nodom)),
             "%s 这 %d 个域在人教版这条口径下 0 条。不是说教材没有阅读写作："
             "6 册都有 Read and write、Story time，只是那些内容没被抽成「能做的问句」。"
             % ("、".join(MS.EN_DOM_CN[d] for d in _nodom) or "无", len(_nodom))),
        ]
        if _noitem:
            notes.append(("这两行是空的，不是零",
                          "%s 里没有抽到功能句，图上照实留空。" % "、".join(_noitem)))
    else:
        _by_src = collections.Counter(it.get("src") or "—" for it in items)
        _nt = _by_src.get("目标表", 0)
        _np2 = n - _nt
        notes = [
            ("%d 条里 %d 条抄目标表，%d 条取自正文" % (n, _nt, _np2),
             "三上到六上这 6 册正文前印着 <code>Objectives &amp; Tasks</code> 目标表，%d 条 can-do 句照抄；"
             "<b>五下、六下是 2024 改版的新版式，没印这张表</b>，那 %d 条改从正文取："
             "Let’s Practise 的完整问句 %d 条、Listen and Say 里的功能句 %d 条、"
             "问句取不到才退到单元名 %d 条。浮层里每一条都标了来源，"
             "所以这张图是<b>两档料</b>——前 %d 条是教材自己写的目标，后 %d 条是我从课文里挑的句子。"
             % (_nt, _np2, _by_src.get("Practise 问句", 0), _by_src.get("对话问句", 0),
                _by_src.get("单元名", 0), _nt, _np2)),
            ("只有 %d 列，是因为条目本身是「能做什么」" % len(doms),
             "英语这 %d 条条目 type 全是 <code>function</code>——"
             "抽的是每个单元「学生能听会说能做什么」，不是知识点。所以 %d 个域里有落点的只有 %d 个，"
             "%s 这 %d 个域在小学 8 册 0 条。这是抽取口径的产物，不是说教材没有阅读和写作："
             "六上一册就有 Read and write 板块，只是那些内容没被抽成条目。"
             % (n, len(MS.EN_DOM_CN), len(doms),
                "、".join(MS.EN_DOM_CN[d] for d in _nodom), len(_nodom))),
            ("一根柱：%s 占了 %d%%" % (_top["name"], round(_top["n"] * 100.0 / n)),
             "%s %d 条，摊在 %d 条话题上，平均一条话题 %.1f 条；其余 %d 列加起来才 %d 条。"
             "形状难看但是实话——小学英语的单元目标本来就是「围绕一个场景能说几句」。"
             % (_top["name"], _top["n"], _top["np"], _top["n"] / float(_top["np"]),
                len(doms) - 1, n - _top["n"])),
            ("话题会隔册回来",
             "%d 根桩里 %d 根装了两条以上、%d 根跨册出现——跨册的那些就是图上拉得长的那几缕。"
             "同册内就重复的桩有 %d 根。"
             % (payload["stats"]["piles"], len(_repeat), len(_cross),
                len([p for p in _repeat if len(p["books"]) == 1]))),
            ("五下、六下的桩是一整句，别的原因",
             "这两册不给话题栏，桩就用<b>目录页印的单元名</b>（整句，如「Let’s make a kite」），"
             "所以那两根桩比别人长、读起来像标题。它仍按同一套用途分进六组，"
             "跨册不会和前面的话题并成一根——教材换版式了，话题栏没得对。"),
        ]

    html = "".join('<div class="note"><b>%s</b><span>%s</span></div>' % (a, b)
                   for a, b in notes)
    return html, _tp, _tp_desc


def main():
    tpl = open(TPL, encoding="utf-8").read()
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

    px, cx = build("xs")
    pr, cr = build("rj")
    reads_xs, tp_xs, tpdesc_xs = reads(px, cx)
    reads_rj, tp_rj, tpdesc_rj = reads(pr, cr)

    html = tpl.replace("{{TOKENS}}", tokens)
    html = html.replace("/*__DATA_XS__*/null", json.dumps(px, ensure_ascii=False))
    html = html.replace("/*__DATA_RJ__*/null", json.dumps(pr, ensure_ascii=False))

    def fill(h, p, r, tp, tpdesc, pre):
        s = p["stats"]
        return (h.replace("{{%sN_DOMS}}" % pre, str(s["ndom"]))
                 .replace("{{%sN_PILES}}" % pre, str(s["piles"]))
                 .replace("{{%sN_ITEMS}}" % pre, str(s["items"]))
                 .replace("{{%sN_BOOKS}}" % pre, str(s["books"]))
                 .replace("{{%sN_SPK_PILES}}" % pre, str(s["spkPiles"]))
                 .replace("{{%sN_TOPIC_RAW}}" % pre, str(s["topicRaw"]))
                 .replace("{{%sN_TOPIC_ADD}}" % pre, str(s["topicAdd"]))
                 .replace("{{%sN_TOPIC_UNIT}}" % pre, str(s["topicUnit"]))
                 .replace("{{%sTOP_PILE}}" % pre, tp[1]["name"])
                 .replace("{{%sTOP_PILE_DOM}}" % pre, tp[0])
                 .replace("{{%sTOP_PILE_DESC}}" % pre, tpdesc)
                 .replace("{{%sREADS}}" % pre, r))

    html = fill(html, px, reads_xs, tp_xs, tpdesc_xs, "")
    html = fill(html, pr, reads_rj, tp_rj, tpdesc_rj, "RJ_")

    _v = vocab_stat()
    html = (html.replace("{{V_TOKENS}}", str(_v["tokens"]))
                .replace("{{V_UNIQUE}}", str(_v["unique"]))
                .replace("{{V_REPEAT}}", str(len(_v["repeated"])))
                .replace("{{V_AVG}}", str(_v["perUnit"]["avg"]))
                .replace("{{V_MIN}}", str(_v["perUnit"]["min"]))
                .replace("{{V_MAX}}", str(_v["perUnit"]["max"]))
                .replace("{{V_NOTE}}", _v["note"]))
    html = html.replace('viewBox="0 0 1000 700"',
                        'viewBox="0 0 %d %d"' % (px["W"], px["H"]))

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)

    for tag, p, ctx in (("湘少版", px, cx), ("人教版", pr, cr)):
        print("%s 条目 %d | 域 %d | 桩 %d | 画布 %d × %d | 空行 %s" % (
            tag, p["stats"]["items"], p["stats"]["ndom"], p["stats"]["piles"],
            p["W"], p["H"], p["stats"]["empty"] or "无"))
        for d in p["doms"]:
            print("  %-10s %3d 条 %2d 桩 宽 %4d 首现 %s"
                  % (d["name"], d["n"], d["np"], d["w"], d["from"]))
    print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
    if "{{" in html:
        print("!! 残留模板占位")


if __name__ == "__main__":
    main()
