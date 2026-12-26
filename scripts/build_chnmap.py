# -*- coding: utf-8 -*-
"""生成 output/web/chnmap.html —— 小学语文 12 册，同一张点阵

一张图，四条信息：
  纵轴 一年级上–六年级下 共 12 册；横轴分三个区——
    ① 一二年级区（6 列）：那四册教材没有「单元要素」扉页，用**单元目标**归类，一个单元一类一个点
    ② 读区（8 列）、③ 写区（8 列）：三上–六下 128 条单元要素原文归成的 16 条能力线
两套数据来源不同，但画法一样：同一层高、同一种圆点、同一条竖线连相邻册。
区别写在区标题、tooltip（「目标」/「要素」）和页头说明里，不混在数据里。
"""
import json, os, re, collections
from pathlib import Path

from chn_lines import LINES, KIND
from chn_buckets import build_payload as build_buckets
import marble_scopes as MS

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SRC = ROOT / "data" / "derived" / "chn_lines.json"
TPL = ROOT / "web" / "templates" / "chnmap.html"
TOKENS = ROOT / "web" / "templates" / "tokens.css"
OUT = ROOT / "output" / "web" / "chnmap.html"

LOW = ["一年级上", "一年级下", "二年级上", "二年级下"]
HIGH = ["三年级上", "三年级下", "四年级上", "四年级下", "五年级上", "五年级下", "六年级上", "六年级下"]
LAYERS = LOW + HIGH
LIDX = {k: i for i, k in enumerate(LAYERS)}

COL = 40
ROW_OFF = 9
BAND_PAD = 12
MIN_W = 78
BASE_W = 58
ZONE_GAP = 26
LAYER_GAP = 62
PAD_TOP, PAD_BOTTOM, PAD_LEFT, PAD_RIGHT = 54, 96, 92, 30

H = PAD_TOP + (len(LAYERS) - 1) * LAYER_GAP + PAD_BOTTOM

# 一二年级：教材没有「◎ 语文要素」扉页（unit_elements.json 的 units 为空）。
# 这里用 data/derived/chn/low_elements.json —— 从单元目标**归纳**出的 13 条「要素式」表述，
# 归到同样的 16 条能力线上，画法与三到六年级一致，用**空心点**标明「不是教材原文」。
LOW_BOOKS = [("chn-g1a", "一年级上"), ("chn-g1b", "一年级下"), ("chn-g2a", "二年级上"), ("chn-g2b", "二年级下")]
HIGH_BOOKS = [("chn-g3a", "三年级上"), ("chn-g3b", "三年级下"), ("chn-g4a", "四年级上"), ("chn-g4b", "四年级下"),
              ("chn-g5a", "五年级上"), ("chn-g5b", "五年级下"), ("chn-g6a", "六年级上"), ("chn-g6b", "六年级下")]
# 先决三列（拼音/识字/写字）画到**有数据的所有册**：
# 三至五年级的单元目标里也写着「认识本单元 20 个生字，会写 23 个字」，一直写到 五年级下，
# 六年级上/六年级下 才是真的没有。以前只画 LOW_BOOKS，图上就读成「三年级起不识字了」。
BOOKS12 = LOW_BOOKS + HIGH_BOOKS
_low_meta = dict(LOW_BOOKS)
_low_raw = json.loads((DER / "low_elements.json").read_text(encoding="utf-8"))
_idx_cache = {}


def _unit_of(book, uid):
    if book not in _idx_cache:
        _idx_cache[book] = json.loads(
            (DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    return next(u for u in _idx_cache[book]["units"] if u["unit_id"] == uid)


low_rows = []
for e in _low_raw["items"]:
    if e["line"] not in KIND:
        raise SystemExit("归纳出的线名不在 16 条里：%s" % e["line"])
    u = _unit_of(e["book"], e["unit_id"])
    lessons = u.get("lessons") or []
    first_l = next((x for x in lessons if re.search(r"-l\d+$", x)),
                   lessons[0] if lessons else None)
    low_rows.append({
        "line": e["line"], "b": _low_meta[e["book"]], "u": u["name"], "i": 0,
        "n": e["text"], "basis": e["basis"], "p": None, "bid": e["book"], "l": first_l,
        "derived": 1,
        "href": ("chn/%s/index.html?l=%s" % (e["book"], first_l)) if first_l
                else "chn/%s/index.html" % e["book"],
    })

# 先决三层：拼音 / 识字 / 写字。它们**同样是教材要求**（每个单元都写着要认几个字、写几个字），
# 只是排在读写之前。所以用**同一种圆点**、同一套连线规则，一个单元一个点，
# 只靠「列的分组 + 区标题 + 底色」说明它们的层级，不靠形状。
BASE = [
    ("拼音", lambda g: g["type"].startswith("pinyin")),
    ("识字", lambda g: g["type"] == "read_char"),
    ("写字", lambda g: g["type"] == "write_char"),
]
BASE_ORDER = [n for n, _ in BASE]

# ---------- Marble 语文 9 域（D-244）：横轴的分组尺子 ----------
# 域与中文名不另写一套：直接取 marble_scopes.CHN_CN —— marble.html「语文」面板、
# map3d-pair 人教盘用的同一张表，三处逐字相同。19 条线（先决 3 + 能力线 16）逐条挂一个域；
# 图上 5 列 = 5 个域，线是列里的一根竖桩（见下面主循环的说明）。
# D-244 曾按「一域一带、带里一条线一列」做成 19 列，理由是「一列里 8 条线只能靠浮层分辨」；
# D-245 用户要求与数学页同构（域直接作横轴），实测改成 5 列 + 每线固定竖桩后，
# 线反而更好认：一根竖桩 = 一条线，点竖着排，连线不再斜穿织成网。
DOM_OF_LINE = {
    "拼音": "Phonics & Word Reading",
    "识字": "Phonics & Word Reading",
    "写字": "Handwriting & Transcription",
    "想象画面": "Reading Comprehension",
    "把握主要内容": "Reading Comprehension",
    "体会感情与人物": "Reading Comprehension",
    "理解词句": "Vocabulary",
    "看清文章怎么写": "Reading Comprehension",
    "留心观察": "Reading Comprehension",
    "阅读策略": "Reading Comprehension",
    "查资料": "Reading Comprehension",
    "写人": "Writing Composition",
    "写事": "Writing Composition",
    "写景写物": "Writing Composition",
    "介绍与说明": "Writing Composition",
    "编故事": "Writing Composition",
    "实用写作": "Writing Composition",
    "表达真情实感": "Writing Composition",
    "谋篇布局": "Writing Composition",
}
DOM_CN = MS.CHN_CN                        # 9 个域的中文名，与对照页同字
DOM_ORDER = [d for d in MS.CHN_CN if d in set(DOM_OF_LINE.values())]
DOM_FILL = {
    "Reading Comprehension": "#faf4e8",
    "Writing Composition": "#f3f7ee",
    "Phonics & Word Reading": "#f6efe1",
    "Vocabulary": "#f8f1f4",
    "Handwriting & Transcription": "#f1f4f8",
}
# 这两个域的空白是"教材那两册不写这句话"，要在带上注一句；其余域的空层就是真没这条线。
# 带窄（字词认读 182 / 词语积累 78 / 书写 104），注解必须短，否则会和邻带的标题叠在一起。
DOM_NOTE = {
    "Phonics & Word Reading": "六上六下无「认字」句",
    "Handwriting & Transcription": "六上六下无「写字」句",
}

data = json.loads(SRC.read_text(encoding="utf-8"))
by_name = {l["name"]: l for l in data["lines"]}

missing = sorted(set(by_name) - set(KIND))
if missing:
    raise SystemExit("有能力线没标读/写：%s" % missing)

for name in BASE_ORDER:
    by_name[name] = {"name": name, "items": [], "n": 0}
    KIND[name] = "base"

# 教材把「认识 43 个生字，会写 24 个字」写成**一句话**，抽取时整句 type 标成 read_char，
# 于是「会写」跟着落进识字列。这里从原句里把「会写 N 个字」拆出来喂给写字列——
# 数字是原文里的，只拆不改，原句照样留在识字列。
WRITE_RE = re.compile(r"会写\s*(\d+)\s*个字")
READ_RE = re.compile(r"认识[^\d，。]{0,8}(\d+)\s*个(?:生)?字")

for bid, lab in BOOKS12:
    d = _idx_cache.get(bid) or json.loads(
        (DER / bid / "knowledge_index.json").read_text(encoding="utf-8"))
    _idx_cache[bid] = d
    for u in d["units"]:
        lessons = u.get("lessons") or []
        first_l = next((x for x in lessons if re.search(r"-l\d+$", x)),
                       lessons[0] if lessons else None)
        href = ("chn/%s/index.html?l=%s" % (bid, first_l)) if first_l \
               else ("chn/%s/index.html" % bid)
        goals = u.get("goals") or []
        py_hits = [g["text"] for g in goals if g["type"].startswith("pinyin")]
        rd_hits = [g["text"] for g in goals if g["type"] == "read_char"]
        wr_hits = [g["text"] for g in goals if g["type"] == "write_char"]
        wr_split = []
        for t in rd_hits:
            m = WRITE_RE.search(t)
            if m:
                wr_split.append({"n": int(m.group(1)), "src": t})
        wr_all = list(wr_hits) + [
            "会写 %d 个字（原句：「%s」）" % (s["n"], s["src"]) for s in wr_split]

        for name, hits in (("拼音", py_hits), ("识字", rd_hits), ("写字", wr_all)):
            if not hits:
                continue
            if name == "写字" and wr_split:
                n_txt = "会写 %d 个字" % sum(s["n"] for s in wr_split)
            elif name == "识字":
                # 识字点只说「认多少」，把「会写 N 个字」留给写字列——两个维度不混在一句里
                parts = ["认识 %s 个字" % m.group(1)
                         for m in (READ_RE.search(t) for t in rd_hits) if m]
                n_txt = "、".join(parts) if parts else hits[0]
            else:
                n_txt = hits[0] if len(hits) == 1 else "%s 等 %d 条" % (hits[0], len(hits))
            by_name[name]["items"].append({
                "b": lab, "u": u["name"], "i": 0, "n": n_txt,
                "all": hits, "p": None, "bid": bid, "l": first_l,
                "base": 1, "href": href,
            })

for name in BASE_ORDER:
    by_name[name]["n"] = len(by_name[name]["items"])
    if not by_name[name]["items"]:
        raise SystemExit("先决列「%s」一条都没有" % name)

for r in low_rows:
    by_name[r["line"]]["items"].append(r)

# 列顺序：按 Marble 域分组（域的先后 = CHN_CN 的表序），域内保持原来的线序。
# 注意这不是教学顺序：Marble 把 写作 排在 阅读 之后、字词认读 之前，页面上写明了。
_orig = {n: i for i, n in enumerate(BASE_ORDER + LINES)}
order = []
for _d in DOM_ORDER:
    order += sorted([n for n in BASE_ORDER + LINES if DOM_OF_LINE[n] == _d],
                    key=lambda n: _orig[n])

# D-246：列的先后改成**教材时间轴**——按每个域最早出现的（年级、单元）排。
# 语文的事实顺序是「先认字写字，再读，再写」：字词认读、书写 一年级上 第一单元就有，
# 阅读理解 到 一年级上 第六单元才出现，写作 要到 二年级上。
# 之前按 Marble 表序排（阅读理解打头），读起来像「先学阅读」，与教材顺序相反。
_UNO = {}
for _bid, _lab in BOOKS12:
    for _k, _u in enumerate(_idx_cache[_bid]["units"]):
        _UNO[(_lab, _u["name"])] = _k


def _first_of(dom):
    """这个域最早一次出现的位置：(册序, 单元序, 单元内条序)。返回 (key, 册名, 单元名)。"""
    best = None
    for n in BASE_ORDER + LINES:
        if DOM_OF_LINE[n] != dom:
            continue
        for it in by_name[n]["items"]:
            k = (LIDX[it["b"]], _UNO.get((it["b"], it["u"]), 0), it.get("i", 0))
            if best is None or k[:2] < best[0][:2]:
                best = (k, it["b"], it["u"])
    return best


_FIRST = {d: _first_of(d) for d in DOM_ORDER}
AXIS_ORDER = sorted(DOM_ORDER, key=lambda d: _FIRST[d][0][:2] if _FIRST[d] else (99, 99))

# 图上的列按 AXIS_ORDER，密度表的行也跟着这个顺序 —— 图和表读起来要能对上号
_order_axis = []
for _d in AXIS_ORDER:
    _order_axis += [n for n in order if DOM_OF_LINE[n] == _d]

points = []
themes = []
x = PAD_LEFT
zones = []

# D-245：横轴回到数学那张的样子——**一列 = 一个域**，共 5 列。
# 上一版（D-244）是「一域一带、带里一条线一列」19 列，域只写在带的标题上，
# 读者第一眼看到的还是 19 条线，域没有成为轴。这一版把线收进域列里：
#
# 列里的每个小槽 = 一条线，槽位固定（同一条线 12 层都落在同一个 x），
# 点竖着往上下排，连线近似竖桩而不是斜穿整列的网。
# 一列里有几根桩 = 这个域下有几条线（阅读理解 7 根、写作 8 根）。
# 若让"同层按线的顺序从左排到右"，每条线在每层的 x 都会漂，
# 7 条线的连线就互相斜穿织成一张网——第一版（v=801）实测就是那样，看不出线。
# 槽宽按该线单册最多点数定：最多 8 点的那条（识字）要 4 列 × 2 行。
for zi, dom in enumerate(AXIS_ORDER):
    names = [n for n in order if DOM_OF_LINE[n] == dom]
    metas = []
    slotW = 0
    for name in names:
        _per = collections.Counter(i["b"] for i in by_name[name]["items"])
        _mxn = max(_per.values()) if _per else 1
        # 一条线在一册里的点排成一行：一行放得下就不折行，层内不会出现上下错位，
        # 单元先后也只剩「左→右」一个方向，读起来不会有第二种解释。
        _ncol = max(1, _mxn)
        _wslot = max(40, _ncol * 12 + 14)
        metas.append((name, _wslot, _ncol))
        slotW += _wslot
    width = max(MIN_W, slotW + BAND_PAD * 2)
    arr_all = [it for n in names for it in by_name[n]["items"]]
    per = collections.Counter(it["b"] for it in arr_all)
    max_n = max(per.values()) if per else 1
    counts = [per.get(LAYERS[k], 0) for k in range(len(LAYERS))]
    # 桩中心：先按槽宽排一遍 x（点还没生成，只算位置）
    slotX = []
    _sx = x + (width - slotW) / 2.0
    for _nm, _ws, _nc in metas:
        slotX.append(round(_sx + _ws / 2.0, 1))
        _sx += _ws
    themes.append({
        "name": DOM_CN[dom], "dom": dom, "x": x, "cx": x + width / 2.0, "w": width,
        "n": len(arr_all), "counts": counts, "maxCount": max_n,
        "sep": zi > 0, "flat": 1, "lineN": len(names), "lines": names, "slotX": slotX,
        "labelY": H - PAD_BOTTOM + 30, "from": (_FIRST[dom][1] + " 起") if _FIRST[dom] else "",
    })
    left0 = x + (width - slotW) / 2.0
    sx = left0
    for name, wslot, ncol in metas:
        items = by_name[name]["items"]
        for li in range(len(LAYERS)):
            group = [i for i in items if i["b"] == LAYERS[li]]
            # 单元名是「第一单元·识字」这种中文数字，直接按字符串排会变成
            # 一 < 七 < 三 < 二 < 五（码点序），必须换成册内单元序再排。
            group.sort(key=lambda i: (_UNO.get((i["b"], i["u"]), 0), i["i"]))
            # 一册放得下一行就居中一行；放不下才折两行，先出现的单元在下行。
            # 这样只有一格点的册（比如三上阅读策略各线）不会从层线上错开 9px。
            one_row = len(group) <= ncol
            ucol = len(group) if one_row else ncol
            inner = (wslot - max(1, min(ncol, ucol)) * 12) / 2.0
            for k, it in enumerate(group):
                col, row = (k, 0) if one_row else (k % ncol, k // ncol)
                px = sx + inner + (col + .5) * 12
                # 一册里点不超过 2 行；先出现的单元画在下面那一行 —— 整页是「越往上越晚」，
                # 册内也用同一个方向，读者才不会把「第一单元」看成排在第八单元之后。
                off = 0 if one_row else (-ROW_OFF if row else ROW_OFF)
                py = H - PAD_BOTTOM - li * LAYER_GAP + off
                points.append({
                    "x": round(px, 1), "y": py, "r": 4.4,
                    "t": zi, "li": li,
                    "book": it["b"], "unit": it["u"], "line": name,
                    "dom": dom,
                    "text": it["n"], "all": it.get("all") or [],
                    "pg": it["p"],
                    "pos": (items.index(it) + 1), "total": by_name[name]["n"],
                    "zw": 1 if name in KIND and KIND[name] == "write" else 0,
                    "dv": it.get("derived", 0),
                    "base": it.get("base", 0),
                    "basis": it.get("basis", ""),
                    "href": it.get("href") or (
                        ("chn/%s/index.html?l=%s" % (it["bid"], it["l"])) if it.get("l") else ""),
                })
        slotX.append(round(sx + wslot / 2.0, 1))
        sx += wslot
    # 每列自带极淡底色（与 map3d-pair 同一个域的色系）；不写标题——底部列标签就是域名
    zones.append({
        "name": "", "x": x, "w": width, "y": PAD_TOP - 26,
        "h": H - PAD_BOTTOM - PAD_TOP + 40,
        "titleY": 0, "note": "", "noteY": 0, "fill": DOM_FILL[dom],
    })
    x += width
    if zi < len(DOM_ORDER) - 1:
        x += ZONE_GAP

W = x + PAD_RIGHT

longest = max(((n, len(by_name[n]["items"])) for n in order), key=lambda t: t[1])
derived_n = sum(1 for p in points if p["dv"])
base_n = sum(1 for p in points if p.get("base"))

# 字数核对：单元目标里的「认识 N / 会写 M」相加，与附录自报的「本册要求…」对一下。
# 差出来的部分在语文园地和识字表里（那些不是单元目标），所以图上点只代表「这一单元要多少」。
_audit = []
_tot_r = _tot_w = _uniq_r = _uniq_w = 0
for bid, lab in LOW_BOOKS:
    _ur = _uw = 0
    _stated = []
    for u in _idx_cache[bid]["units"]:
        for g in (u.get("goals") or []):
            _t = g["text"]
            if "本册" in _t:
                _stated.append(_t)
                continue
            for m in READ_RE.finditer(_t):
                _ur += int(m.group(1))
            for m in WRITE_RE.finditer(_t):
                _uw += int(m.group(1))
    _tot_r += _ur
    _tot_w += _uw
    _st = _idx_cache[bid].get("stats") or {}
    _uniq_r += _st.get("read_char_unique") or 0
    _uniq_w += _st.get("write_char_unique") or 0
    _audit.append({"book": lab, "r": _ur, "w": _uw, "stated": _stated,
                   "uq_r": _st.get("read_char_unique"), "uq_w": _st.get("write_char_unique")})

_a1 = next(a for a in _audit if a["book"] == "一年级上")
_sr = _sw = None
for _t in _a1["stated"]:
    _m = re.search(r"认识\s*(\d+)", _t)
    if _m:
        _sr = int(_m.group(1))
    _m = re.search(r"会写\s*(\d+)", _t)
    if _m:
        _sw = int(_m.group(1))

if _sr and _sw:
    char_note = (
        "<b>范围</b>：识字、写字两列画到 <b>五年级下</b>；下面这组字数<b>只算一二年级四册</b>，"
        "因为要和课标对一二年级的「认识 1600 个左右、会写 800 个」比。"
        "<b>字数口径</b>：图上每个点只说「这一单元要求多少」，不能相加当全册量。"
        "四册单元目标相加 %d / %d，按字去重后是 <b>%d / %d</b>（含语文园地、课文与书后识字表）；"
        "课标对一二年级是「认识 1600 个左右、会写 800 个」——写数 800 正好对上，认字多出的 %d 个在园地。"
        "单册看：一年级上 目标只加到 <b>%d / %d</b>，与识字表自报的 %d / %d 差 %d / %d，全在园地。"
        % (_tot_r, _tot_w, _uniq_r, _uniq_w, _uniq_r - 1600,
           _a1["r"], _a1["w"], _sr, _sw, _sr - _a1["r"], _sw - _a1["w"]))
else:
    char_note = ""

# 18 册全量分布：只为页面上那句对比（"9 域里 8 个有数、只有字形与词语是 0"）。
# 口径与 marble.html 语文面板一致——逐条单元目标 cls_goal / 逐条初中条目 cls_item，合计 685。
_dom18 = collections.Counter()
for bid in MS.PRI_BOOKS:
    _j = _idx_cache.get(bid) or json.loads(
        (DER / bid / "knowledge_index.json").read_text(encoding="utf-8"))
    for u in _j["units"]:
        for g in u.get("goals") or []:
            _dom18[MS.cls_goal(g)] += 1
for bid in MS.JUN_BOOKS:
    _j = json.loads((DER / bid / "outline.json").read_text(encoding="utf-8"))
    for u in _j["units"]:
        for it in u.get("items") or []:
            _dom18[MS.cls_item(it)] += 1

payload = {
    "W": round(W), "H": H,
    "padTop": PAD_TOP, "padBottom": PAD_BOTTOM, "padLeft": PAD_LEFT, "padRight": PAD_RIGHT,
    "layers": [{"label": LAYERS[i], "y": H - PAD_BOTTOM - i * LAYER_GAP} for i in range(len(LAYERS))],
    "lines": themes,
    # 19 条线各自的 12 册分布：密度表用它。图上一列是一个域，线的层面只剩这张表了。
    "rows19": [{
        "name": n, "dom": DOM_OF_LINE[n], "domCn": DOM_CN[DOM_OF_LINE[n]],
        "kind": KIND[n], "n": len(by_name[n]["items"]),
        "counts": [collections.Counter(i["b"] for i in by_name[n]["items"]).get(LAYERS[k], 0)
                   for k in range(len(LAYERS))],
        "maxCount": max(collections.Counter(i["b"] for i in by_name[n]["items"]).values()),
    } for n in _order_axis],
    "zones": zones,
    "points": points,
    "longest": {"name": longest[0], "n": longest[1]},
    "lowN": derived_n,
    "baseN": base_n,
    "lowNote": _low_raw["note"],
    # 9 域里哪几个有落点、哪几个空——空的那几个要在页面上写出来，别让读者以为是漏画。
    # 顺序 = 图上列的先后（教材时间轴），每项带上它最早出现的那一册那一单元。
    "doms": [{"en": d, "cn": DOM_CN[d], "fill": DOM_FILL[d],
              "lines": sum(1 for n in order if DOM_OF_LINE[n] == d),
              "n": sum(by_name[n]["n"] for n in order if DOM_OF_LINE[n] == d),
              "from": (_FIRST[d][1] + " · " + _FIRST[d][2]) if _FIRST[d] else ""}
             for d in AXIS_ORDER],
    "domAll": len(MS.CHN_CN),
    "domEmpty": [MS.CHN_CN[d] for d in MS.CHN_CN if d not in DOM_ORDER],
    "doms18": [{"cn": MS.CHN_CN[d], "n": _dom18.get(d, 0)} for d in MS.CHN_CN],
    "total18": sum(_dom18.values()),
}

# ---------- 只看图会问的几件事 · 一列一句 ----------
# 门槛与数学、英语两张一样：只写「只看图会误读」的列。名字和内容对得上的
# （写人 / 写事 / 编故事 / 介绍与说明 / 表达真情实感 / 把握主要内容 / 看清文章怎么写）
# 一律不写——写了只会把图注堆成说明书。
_N_READ = len(by_name["识字"]["items"])
_N_WRITE = len(by_name["写字"]["items"])
LINE_NOTE = {
    "拼音": "只有 一年级上 三个点——第二、三、四单元，八课拼音装在这三个单元里（声母韵母、拼读、整体认读）。"
           "之后教材不再设拼音单元，但每个生字都注音：这条线到 一年级上 就断，不等于三年级以后不碰拼音。",
    "识字": "一个点 = 一个单元的「认识 N 个生字」，<b>不是 N 个字</b>；%d 条铺在 一年级上–五年级下。"
           "六年级上、六年级下 一条都没有：不是不认字，是那两册的单元目标不再写这句。"
           "把点数当识字量、或者把各点数字相加当全册字数，都会算重。" % _N_READ,
    "写字": "和识字列是<b>同一句教材话拆出来的</b>：「认识 43 个生字，会写 24 个字」——认识的数进识字列，"
           "会写的数进写字列。两列点数几乎一样，正是因为每单元两句话都出现；"
           "混成一列会把「会写」重复算一遍。",
    "想象画面": "三年级上→四年级上 连着四册，五年级上、五年级下 两年没有，六年级上 又回来一条（从所读的内容想开去）。"
             "空档不是漏抽——那两年教材的要素给的是别的（提高阅读速度、古典名著）。",
    "体会感情与人物": "16 条，是 16 条线里最长的。三年级上 没有：那一册的要素在教「新鲜感的词句」和「预测」，"
                 "情感体会从 三年级下 才写进要素。一路铺到 六年级下，而且越往后越细——"
                 "从「体会感情」到「通过动作、语言、神态体会内心」。",
    "理解词句": "一年级上 一条、三年级上到 五年级下 几条，六年级上、六年级下 <b>一条都没有</b>。六年级的要素全部转向篇章"
             "（中心意思、详略、用具体事例说明观点）——不是不学词句，是它不再单独作为一条要素出现。",
    "留心观察": "三年级上 到 四年级上 就结束，之后再不出现。教材的「观察」只有三个单元："
             "三年级上 第五单元（体会作者的观察）、三年级下 第一单元（把观察到的东西写清楚）、"
             "四年级上 第三单元（连续观察、写观察日记）。五年级起换成「体会作者怎么表达」。",
    "阅读策略": "几乎每册一条，因为教材每学期设一个<b>策略单元</b>：三年级上 预测、三年级上 带着问题默读、"
             "四年级上 提问、四年级上 批注、四年级下 提问并试着解决、五年级上 提高阅读速度、五年级下 古典名著、六年级上 按目的选方法。"
             "它们不是「同一件事越来越难」，是八个彼此不同的方法，所以这条线没有「递进」可读。",
    "查资料": "叫「查资料」却归在<b>阅读理解</b>这个域里：因为这一步先要把资料读进来。它一半的落点在写"
           "（编小诗集、介绍世界遗产、写研究报告、写策划书），但教材把它写成读的要求"
           "（「收集、整理资料」），所以归在读，不归在写。",
    "写景写物": "只有 三年级下、四年级下、五年级上 六条，之后不再写景写物。六年级的写换了分法：不再按「写什么」分，"
             "而按「怎么写」分（围绕中心意思、详略、用具体事例说明观点）。",
    "实用写作": "八个点就是<b>八种文体，每种只出现一次</b>：留言条（二年级上）→ 日记（三年级上）→ 书信（四年级上）→ "
             "读后感、研究报告（五年级下）→ 倡议书（六年级上）→ 作品梗概、策划书（六年级下）。"
             "这条线读的是「又学了一种新格式」，不是同一种能力越来越强。",
    "谋篇布局": "五年级上 才真正开始：列提纲、分段表述、围绕中心选材。二年级上 那两个点（开头空两格、"
             "用「早上」「过了一会儿」按时序）讲的是<b>格式与顺序</b>，是归纳出来的，"
             "原本的要素里没有「结构」这层意思。",
}
line_notes = "".join(
    '<div class="note"><b>%s</b><span>%s</span></div>' % (n, LINE_NOTE[n])
    for n in order if n in LINE_NOTE)

tpl = TPL.read_text(encoding="utf-8")
tokens = TOKENS.read_text(encoding="utf-8") if TOKENS.exists() else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
# 第二块只留四条读数，数字仍由 chn_buckets.py 的 assert 守着
html = html.replace("/*__SK__*/null",
                    json.dumps(build_buckets(), ensure_ascii=False))
html = html.replace("{{CHAR_NOTE}}", char_note)
html = html.replace("{{LINE_NOTES}}", line_notes)
html = (html.replace("{{N_READ}}", str(_N_READ))
            .replace("{{N_WRITE}}", str(_N_WRITE)))
# D-244：不再往 svg 上写死 width。以前这里写 `style="width:%dpx"`（画布 × 0.75，约 1300），
# 内联样式压过 CSS 的 width:100%，于是容器 1225 时算出 1303——横向滚动条常驻，
# 窗口拉多大都差那一截（与 D-243 数学页同一个坑，只是藏在生成脚本里）。
# 现在只留 viewBox，宽度交给 CSS：width:100%（宽屏铺满）+ min-width:1180（窄屏兜底）。
html = html.replace('viewBox="0 0 1700 700"', 'viewBox="0 0 %d %d"' % (payload["W"], H))
html = html.replace('role="img" aria-label="小学语文 128 条单元要素按册次与能力线排布的可视化"',
                    'role="img" aria-label="小学语文 12 册的单元要素与单元目标按册次与列排布的可视化"')

# 已并进节页体系的册：链接改走册桥（prim/chn/<book>/<book>-unit.html?l=…），
# 老的 chn/<book>/index.html 对那些册已退役，不替换就会点出 404。
import re as _re

def _bridge(m):
    book = m.group(1)
    tgt = ROOT / "output" / "web" / "prim" / "chn" / book / (book + "-unit.html")
    return ("prim/chn/%s/%s-unit.html" % (book, book)) if tgt.exists() else m.group(0)

html = _re.sub(r"chn/(chn-g\d[a-b])/index\.html", _bridge, html)
OUT.write_text(html, encoding="utf-8")

print("点 %d 条（先决 %d / 能力线 %d / 归纳 %d）| 列 %d | 画布 %d × %d" % (
    len(points), base_n, len(points) - base_n - derived_n, derived_n, len(themes), payload["W"], H))
for t in themes:
    bells = ",".join(LAYERS[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  [%d 线] %-6s %2d 次 | 单册最多 %d | %s" % (
        t["lineN"], t["name"], t["n"], t["maxCount"], bells))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
