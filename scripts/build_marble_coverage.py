# -*- coding: utf-8 -*-
"""第二层：以 Marble 的 concept 为基准，逐条判我方覆盖（四态），逐域推进。

读 data/derived/marble_coverage.json（唯一权威判定表，多域）→
  docs/marble-coverage.md         报告
  output/web/marble-cover.html    页面（按域切换）

四态：has 我方有对应 / form 教材有形概念层缺 / guide 教材不编但《3—6岁指南》有目标 / none 两边都不列。
guide 只对 6 岁前条目成立（指南只覆盖 3–6 岁），且只从 none 里升上来：
教材已经编了的（has/form）就按教材算，不能因为有学前目标就把我们自己的概念层洞抹掉。
"""
import io
import json
import os
import re
import sys
from html import unescape

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# D-738：②G9＋③ 段（Marble G9–G12 ＋ 大学预科 104 条 ↔ 人教A版五册）单列一带，
# 不并进下面 514 条那张表，也不参与换算率。判定表与区块都在 marble_hs_view.py。
import marble_hs_view as hsv  # noqa: E402
# D-772 补记五：英文条目名下面补一行中文，数据源 data/marble_name_zh.json（674 条）
import marble_name_zh as MZ  # noqa: E402

HS = hsv.write_json()

MARBLE = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
DEPS = os.path.join(ROOT, "data", "cache", "marble", "dependencies.json")
COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
GUIDE = os.path.join(ROOT, "data", "derived", "pre6_guide.json")
# 《3—6岁指南》里被撞上的目标句，已经收成「概念」（短名 + 原文 + 罩住的条目）。
# 有了它，覆盖率页第二列（我方最接近的概念）在学前段就不再是「—」。
CONC = os.path.join(ROOT, "data", "derived", "pre6_concepts.json")
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
SUPP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
OUT_MD = os.path.join(ROOT, "docs", "marble-coverage.md")
OUT_HTML = os.path.join(ROOT, "output", "web", "marble-cover.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")

DOMAIN_CN = {
    "Measurement": "测量", "Fractions": "分数 · 小数 · 百分数", "Geometry": "几何",
    "Multiplication & Division": "乘除", "Mathematical Thinking": "数学思维",
    "Number Representation & Place Value": "数的表示与位值",
    "Data & Statistics": "数据与统计", "Addition & Subtraction": "加减",
    "Algebra": "代数", "Ratio & Proportion": "比与比例",
    "Counting & Cardinality": "数数与基数", "Probability": "概率",
}
STATE_CN = {"has": "有", "form": "形有", "guide": "学前有", "none": "无"}
STATE_ORDER = ("has", "form", "guide", "none")

cov = json.load(open(COV, encoding="utf-8"))
gd = json.load(open(GUIDE, encoding="utf-8"))
gmap = {r["id"]: r for r in gd["items"]}
gtg = gd["targets"]
gc = json.load(open(CONC, encoding="utf-8"))
gconc = {}                       # marble 条目 id -> 它落到的《指南》概念
for _c in gc["concepts"]:
    for _m in _c["marbles"]:
        gconc[_m["id"]] = _c
GTG_SHORT = {"G1": "目标1", "G2": "目标2", "G3": "目标3"}
gdom = {}
for _d in cov["domains"]:
    for _it in _d["items"]:
        gdom[_it["id"]] = _d.get("cn") or DOMAIN_CN.get(_d["domain"], _d["domain"])
mt = {x["id"]: x for x in json.load(open(MARBLE, encoding="utf-8"))["topics"]
      if x["subject"] == "Mathematics"}
mine = {}
for c in json.load(open(CONCEPTS, encoding="utf-8"))["concepts"]:
    if c["subject"] == "math":
        mine[c["id"]] = c
for c in json.load(open(SUPP, encoding="utf-8"))["concepts"]:
    mine[c["id"]] = c
edges_all = json.load(open(DEPS, encoding="utf-8"))["dependencies"]

# 我方基数与判定表实际引用：页面上必须写清楚「比的池子是多大」，否则百分比没有分母。
# 初中六册并进来以后，这个分母从「小学 12 册」变成「一至九年级」，不写就等于藏了半张牌。
ours_used = {o for d in cov["domains"] for it in d["items"] for o in (it.get("ours") or [])}
N_MINE = len(mine)
N_MINE_P = sum(1 for c in mine.values() if (c.get("grade") or 99) <= 6)
N_MINE_J = N_MINE - N_MINE_P
N_CON = sum(1 for c in mine.values() if not c["id"].startswith("c:sup"))
N_CON_P = sum(1 for c in mine.values()
              if not c["id"].startswith("c:sup") and (c.get("grade") or 99) <= 6)
N_CON_J = N_CON - N_CON_P
N_SUP = N_MINE - N_CON
N_USED = len(ours_used)
N_USED_P = sum(1 for i in ours_used
               if ((mine.get(i) or {}).get("grade") or 99) <= 6)
N_USED_J = N_USED - N_USED_P

all_n = {}
for x in mt.values():
    all_n[x["domain"]] = all_n.get(x["domain"], 0) + 1


def short_ours(i):
    c = mine[i]
    nm = c["name"] if len(c["name"]) <= 14 else c["name"][:14] + "…"
    return "%s「%s」" % (c["book_id"].split("-")[-1], nm)


bad = []
res = []
for dm in cov["domains"]:
    D, items = dm["domain"], dm["items"]
    for it in items:
        if it["id"] not in mt:
            bad.append("Marble 里没有这个 id：%s" % it["id"])
        if it["state"] not in ("has", "form", "none"):
            bad.append("state 非法：%s（%s）" % (it["state"], it["name"]))
        if it["state"] == "has" and not it["ours"]:
            bad.append("判「有」但没指我方 id：%s" % it["name"])
        for o in it["ours"]:
            if o not in mine:
                bad.append("我方没有这个 id：%s（%s）" % (o, it["name"]))
        # 四态：只有「教材没有、但学前指南有目标」的 6 岁前条目才升成 guide
        it["st0"] = it["state"]
        g = gmap.get(it["id"])
        if g and g["verdict"] in ("strong", "part"):
            if not (it.get("pre6") or it["age"][0] <= 5):
                bad.append("指南只覆盖 3–6 岁，这条不该进学前对照：%s（%d–%d 岁）"
                           % (it["name"], it["age"][0], it["age"][1]))
            if it["state"] == "none":
                it["state"] = "guide"
    extra = sorted(set(x["id"] for x in mt.values() if x["domain"] == D)
                   - set(it["id"] for it in items))
    if extra:
        bad.append("%s 有 %d 条没判：%s" % (D, len(extra), "、".join(extra[:5])))

    n = len(items)
    cnt = {s: sum(1 for x in items if x["state"] == s) for s in STATE_CN}
    cover = (cnt["has"] + cnt["form"]) / float(n)
    concept = cnt["has"] / float(n)
    ids = set(x["id"] for x in items)
    st = {x["id"]: x["state"] for x in items}
    nm = {x["id"]: x["name"] for x in items}
    hard_in = [e for e in edges_all
               if e["strength"] == "hard" and e["topicId"] in ids and e["prerequisiteId"] in ids]
    breaks = [e for e in hard_in
              if st[e["topicId"]] == "has" and st[e["prerequisiteId"]] == "none"]
    halfs = [e for e in hard_in
             if st[e["topicId"]] == "has" and st[e["prerequisiteId"]] == "form"]
    pre = [x for x in items if x.get("pre6")]
    pri = [x for x in items if x["age"][1] <= 13]
    pcnt = {s: sum(1 for x in pri if x["state"] == s) for s in STATE_CN}
    pcover = (pcnt["has"] + pcnt["form"]) / float(len(pri)) if pri else 0
    pconcept = pcnt["has"] / float(len(pri)) if pri else 0
    res.append({"domain": D, "cn": dm.get("cn") or DOMAIN_CN.get(D, D), "items": items,
                "n": n, "cnt": cnt, "cover": cover, "concept": concept,
                "hard": hard_in, "breaks": breaks, "halfs": halfs, "pre": pre, "nm": nm,
                "pn": len(pri), "pcnt": pcnt, "pcover": pcover, "pconcept": pconcept,
                "alo": min(x["age"][0] for x in items),      # 本域最早出现几岁
                "ahi": max(x["age"][1] for x in items),      # 本域最深到几岁
                "used": len({o for x in items for o in x["ours"]})})
if bad:
    raise SystemExit("判定表有问题：\n  " + "\n  ".join(bad))

# 顺序按「这个域从几岁开始」排，起始年龄小的在前——跟教材从内圈往外读、跟孩子真实进度一致。
# 同龄先看跨度（收得早的在前），再按条数多的在前，最后中文名兜底。
# 之前是照 marble_coverage.json 里域的先后画（那是判定时随手排的），读起来没有任何线索。
res.sort(key=lambda r: (r["alo"], r["ahi"], -r["n"], r["cn"]))

# ---- 归位到 math_taxonomy 那棵树（D-725）：块 / 分支 / 子分支 / 域 ----
# 域自己仍按起始年龄排，但整页先按树走一遍，读起来才是「算术 → 数论 → 初等代数」这种层次。
# 带行只做小计（覆盖 / 概念化按条数加权），不带判定：判定的单位是域。
import math_taxonomy as MT                                     # noqa: E402

_by_dom = {r["domain"]: r for r in res}
_gs = MT.groups()
_buf, _rbuf = [], []
for _g in _gs:
    if _g["kind"] == "block":
        _buf, _rbuf = [], []
        _g["subs"] = _buf
    elif _g["kind"] == "branch":
        _rbuf = []
        _g["subs"] = _rbuf
    else:
        _buf.append(_g)
        _rbuf.append(_g)
        _g["subs"] = [_g]
_sub_by_name = {g["cn"]: g for g in _gs if g["kind"] == "sub"}
# 扁平化时 hs_sections 没带过来，节数从 taxonomy 的子分支原字典里取
_HS_SEC = {t[2]["cn"]: len(t[2].get("hs_sections") or []) for t in MT.iter_subs()}
def _path(domain):
    parts = []
    for g in _gs:
        if g["kind"] == "block" and any(domain in x["domains"] for x in g["subs"]):
            parts = ["%s、%s" % (g["no"], g["cn"])]
        elif g["kind"] == "branch" and any(domain in x["domains"] for x in g["subs"]):
            parts = parts[:1] + [g["cn"]]
    parts.append(MT.sub_of(domain) or "未归位")
    return " › ".join(parts)


DOM_PATH = {r["domain"]: _path(r["domain"]) for r in res}

# 小节与 tab 也按树序：子分支内保留「起始年龄小的在前」。
_ix = {d: i for i, d in enumerate(d for g in _gs if g["kind"] == "sub" for d in g["domains"])}
res.sort(key=lambda r: (_ix.get(r["domain"], 999), r["alo"], r["ahi"], -r["n"], r["cn"]))

# ---- 按 12 个子分支成节：Marble 域降为节内小标题，②G9＋③ 段 169 条并进同一节（D-763）----
# 原来 13 个 tab ＝ Marble 12 个域 + 高中单独一带；现在 12 个 tab ＝ math_taxonomy 的 12 个子分支，
# 一个子分支里可能并着 1–6 个 Marble 域（算术 6 个、几何 2 个），高中条目按 HS_SUB 落进来。
SLUG = {"数学思维与推理": "thinking", "算术": "arithmetic", "数论": "number-theory",
        "初等代数": "algebra", "线性代数": "linear-algebra", "几何": "geometry",
        "解析几何": "analytic-geometry", "微积分": "calculus",
        "微分方程": "differential-equations", "组合数学": "combinatorics",
        "概率论": "probability", "数理统计": "statistics"}

_gs_tree = [g for g in _gs if g["kind"] == "sub"]
SUB_ALL = [g["cn"] for g in _gs_tree]
SUB_PATH = {}
for _b in _gs:
    if _b["kind"] != "block":
        continue
    for _br in _b["subs"]:
        for _s in _br["subs"]:
            SUB_PATH[_s["cn"]] = ("%s、%s › %s" % (_b["no"], _b["cn"], _br["cn"]))

HS_ROW = HS["rows"]
HS_BY_SUB = {}
for _r in HS_ROW:
    HS_BY_SUB.setdefault(_r.get("sub") or "未归位", []).append(_r)
SUB_BY_DOM = {r["domain"]: MT.sub_of(r["domain"]) or "未归位" for r in res}
SUB_ROWS = {}
for r in res:
    SUB_ROWS.setdefault(SUB_BY_DOM[r["domain"]], []).append(r)
_orphan = set(HS_BY_SUB) - set(SUB_ALL)
if _orphan:
    raise SystemExit("高中条目落到了不存在的子分支：%s" % "、".join(sorted(_orphan)))


def agg(rows):
    """带行小计：条数直接加，两个百分比按条数重新算（不是百分比平均）。"""
    if not rows:
        return None
    n = sum(r["n"] for r in rows)
    pn = sum(r["pn"] for r in rows)
    c = {k: sum(r["cnt"][k] for r in rows) for k in ("has", "form", "guide", "none")}
    pc = {k: sum(r["pcnt"][k] for r in rows) for k in ("has", "form", "guide", "none")}
    return {"n": n, "pn": pn, "cnt": c, "pcnt": pc, "rows": rows,
            "cover": (c["has"] + c["form"]) / float(n) if n else 0,
            "concept": c["has"] / float(n) if n else 0,
            "pcover": (pc["has"] + pc["form"]) / float(pn) if pn else 0,
            "pconcept": pc["has"] / float(pn) if pn else 0}


def _merge4(rows, hrows):
    """整行四态（D-772）：把 PreK–G9 基础池与 14–18 岁扩展层的判定合到同一行。
    池只有 has/form/guide/none；扩展层多一个 junior（我方七–九年级册已编过、高中册不单列）。
    guide（学前有）不单列一格，留在「无」里，tip 里单说。"""
    pc = {k: sum(r["cnt"][k] for r in rows) for k in ("has", "form", "guide", "none")}
    hc = {k: sum(1 for x in hrows if x["state"] == k) for k in ("has", "form", "junior", "none")}
    return {"has": pc["has"] + hc["has"], "form": pc["form"] + hc["form"],
            "junior": hc["junior"],
            # 学前有（guide）是从池的 none 里升上来的，格子只留四态时并回「无」，tip 里单说
            "none": pc["none"] + pc["guide"] + hc["none"], "guide": pc["guide"]}


# ---- 三段学制 6＋3＋3（D-763 补记七）：① PreK–G6（3–11 岁）② G7–G9（12–14 岁）
#      ③ G10–G12 ＋ 大学预科（15–18 岁）。PreK/K 并进第一段、大学预科并进第三段，
#      正好是 G1–G6 / G7–G9 / G10–G12 的 6+3+3。条目一律**按起点归段**（它第一次出现的那一段），
#      跨段的长条目只计一次，不重复、不遗漏。
_BANDS = [("① PreK–G6", 3, 11), ("② G7–G9", 12, 14), ("③ G10–G12 ＋ 大学预科", 15, 18)]


def _band_items(rows, i):
    lo, hi = _BANDS[i][1], _BANDS[i][2]
    return [it for r in rows for it in r["items"] if lo <= it["age"][0] <= hi]


def _band_hs(hrows, i):
    lo, hi = _BANDS[i][1], _BANDS[i][2]
    return [r for r in hrows if lo <= r["age"][0] <= hi]


def _band_stat(rows, i):
    """某一段里的基础池条目：条数 / 四态 / 覆盖 / 概念化（分母只算这一段）。"""
    items = _band_items(rows, i)
    n = len(items)
    cnt = {s: sum(1 for x in items if x["state"] == s) for s in ("has", "form", "guide", "none")}
    return n, cnt, ((cnt["has"] + cnt["form"]) / float(n) if n else 0), (cnt["has"] / float(n) if n else 0)


judged = {r["domain"] for r in res}
todo = [(d, all_n.get(d, 0)) for d in DOMAIN_CN if d not in judged]
todo.sort(key=lambda x: -x[1])

# ============ md ============
L = []
A = L.append
A("# Marble 数学 × 我方：概念覆盖（第二层，逐域）")
A("")
A("> 基准面：Marble `data/topics.json` 里 Mathematics 某 domain 的**全部条目**，不按年龄切。"
  "判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；"
  "生成脚本 `scripts/build_marble_coverage.py`。")
A("")
A("## 总览")
A("")
A("表按 <code>docs/math-taxonomy.md</code> 的树排：块 → 分支 → 子分支 → 域。**带行（加粗）只做"
  "小计**：条数直接加，两个百分比按条数重新算，不是百分比平均；判定的单位仍是域。"
  "同一子分支内的域按**起始年龄**排（小的在前），同龄按跨度、再按条数——这条顺序不是 Marble 给的，"
  "是这里定的：它读起来等于「孩子几岁会撞上这一块」。")
A("")
A("| 域（按三层树排） | 年龄 | 基准条数 | 其中小学段 | 有 | 形有 | 学前有 | 无 | 池内覆盖 | 池内概念化 | 小学段覆盖 |")
A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
def _md_band(label, a):
    A("| **%s** | — | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%.0f%%** | **%.0f%%** | **%.0f%%** |"
      % (label, a["n"], a["pn"],
         a["cnt"]["has"], a["cnt"]["form"], a["cnt"]["guide"], a["cnt"]["none"],
         a["cover"] * 100, a["concept"] * 100, a["pcover"] * 100))


for _g in _gs:
    if _g["kind"] == "block":
        a = agg([r for s2 in _g["subs"] for d in s2["domains"] if (r := _by_dom.get(d))])
        if a:
            _md_band("%s、%s · %s" % (_g["no"], _g["cn"], _g["en"]), a)
    elif _g["kind"] == "branch":
        a = agg([r for s2 in _g["subs"] for d in s2["domains"] if (r := _by_dom.get(d))])
        if a:
            _md_band(_g["cn"], a)
    else:
        rows = [_by_dom[d] for d in _g["domains"] if d in _by_dom]
        a = agg(rows)
        if a:
            _md_band(_g["cn"] + "", a)
        for r in rows:
            A("| %s · %s | %d–%d 岁 | %d | %d | %d | %d | %d | %d | %.0f%% | %.0f%% | %.0f%% |"
              % (r["cn"], r["domain"], r["alo"], r["ahi"], r["n"], r["pn"], r["cnt"]["has"],
                 r["cnt"]["form"], r["cnt"]["guide"], r["cnt"]["none"],
                 r["cover"] * 100, r["concept"] * 100, r["pcover"] * 100))
A("")
A("### ②G9＋③ 段 169 条按子分支（D-763）")
A("")
A("页面上不再单独开一带：这 %d 条按<br>我方的节 / 概念族归到 12 个子分支，和基础池条目同节并列。"
  "数论那格 Marble 侧本来就没有条目，组合数学只有 3 条、微分方程 6 条，全在 ②G9＋③ 段才出现。" % len(HS_ROW))
A("")
A("三段按 6＋3＋3 切，条目**按起点归段**：① PreK–G6（3–11 岁）② G7–G9（12–14 岁）"
  "③ G10–G12 / AP（15–18 岁）。页面② 融合显示（基础池 34 ＋ 自建 22 ＝ 56）、③ 只写 G10–G12 / AP，"
  "不点「自建」；账仍是 480 ＋ 56 ＋ 147 ＝ 683，底账 480 ＋ 34 ＋ 22 ＋ 147 ＝ 683。")
A("")
A("**百分比的分母**（页面是一张 7 列表：格子里印 `(分子/分母)`，鼠标悬停还会给出这一格的算式与含义）："
  "列序照算式走——① PreK–G6 · ② G7–G9 · ③ G10–G12 / AP 三段条数，接着是这一行判出来的四态"
  "（条数正好是 ①＋②＋③），最后是拿四态算出来的「覆盖 / 概念化」。"
  "两者的分母都是**整行**＝这一子分支 PreK–AP 的全部条目（全表 **683** 条），和条数同一个口径，"
  "不是只算池内 514 条。原先单列的「14–18 岁段覆盖」已撤（它是 ②③ 的重算，多数行与整行覆盖同值），"
  "那一段的读数改挂在「覆盖」「四态」的悬停气泡末行（分母 169 条，另一把尺子，别和整行覆盖比大小）。"
  "本文件上面那张逐域表仍是**池内口径**（分母 ＝ 该 Marble 域的 PreK–G9 条目，全表 514 条）——"
  "域表和子分支行的分母不同，两个数不要横着比。")
A("")
A("| 子分支 | ① PreK–G6 | ② G7–G9 | ③ G10–G12 / AP | 整行 | 覆盖 | 概念化 | 有·形有·已编·无 | 只挂大学预科锚 |")
A("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |")
for _sn in SUB_ALL:
    _rows, _hrows = SUB_ROWS.get(_sn, []), HS_BY_SUB.get(_sn, [])
    _n1 = len(_band_items(_rows, 0))
    _n2 = len(_band_items(_rows, 1)) + len(_band_hs(_hrows, 1))
    _n3 = len(_band_hs(_hrows, 2))
    _tot = _n1 + _n2 + _n3
    _g4 = _merge4(_rows, _hrows)
    A("| %s | %d | %d | %d | %d | %s | %s | %d · %d · %d · %d | %d |"
      % (_sn, _n1, _n2, _n3, _tot,
         ("%.0f%%（%d/%d）" % (100.0 * (_g4["has"] + _g4["form"]) / _tot,
                              _g4["has"] + _g4["form"], _tot)) if _tot else "—",
         ("%.0f%%（%d/%d）" % (100.0 * _g4["has"] / _tot, _g4["has"], _tot)) if _tot else "—",
         _g4["has"], _g4["form"], _g4["junior"], _g4["none"],
         sum(1 for r in _hrows if r["track"] == "pre")))
A("")
A("四态：**有**＝我方有概念；**形有**＝教材有内容、概念层空（我们自己的洞）；"
  "**学前有**＝教材不编，但《3—6岁儿童学习与发展指南》数学认知里有这条目标（不是缺口）；"
  "**无**＝教材和指南都不列。`学前有`只可能出现在 6 岁前的条目上——指南只覆盖 3–6 岁。")
A("")
A("比的是什么池子（这句比百分比重要）：我方基数 **%d 条**＝教材概念 %d"
  "（一至六年级 %d · 七至九年级 %d）+ 活动页补录 %d；判定表实际引用到 **%d 条**（小学 %d · 七至九年级 %d）。"
  "剩下 %d 条没被引用不是漏判——本层是从 Marble 的条目出发问「我方有没有」，"
  "Marble 没有对应提问的概念，天然不会出现在这张表里。"
  % (N_MINE, N_CON, N_CON_P, N_CON_J, N_SUP, N_USED, N_USED_P, N_USED_J, N_MINE - N_USED))
A("")
A("「小学段」＝年龄上界 ≤13 的条目。这一列留着的唯一用途是跟第一层同尺"
  "（第一层只比小学 12 册那六年）。本层的判定表已经含七至九年级六册——"
  "几何、代数、数据与统计、概率、比与比例这几个深到 14–15 岁的域，"
  "全量口径是拿人教版一至九年级整条线在比，不是「七至九年级不在范围」式的免责。")
A("")
if todo:
    A("待判 %d 个域：%s。" % (len(todo), "、".join("%s %d 条" % (DOMAIN_CN[d], n) for d, n in todo)))
    A("")
    A("这里的条数是**该域全部条目**（含 11–13 岁段），所以比第一层「小学段」的数字大；"
      "多出来的是七至九年级段条目，判定时同样一条不切——切了就等于预设「我们不需要」。")
    A("")

GV = {"strong": "强", "part": "部分", "none": "无"}
_g = [x for x in gd["items"] if x["verdict"] != "none"]
A("## 6 岁前：25 条对《3—6岁儿童学习与发展指南》")
A("")
A("教材从 1 年级（6 岁）开始编，Marble 有一批条目从 3–5 岁就起。判它们「缺失」之前，"
  "得先问一句中国这套课程在这个年龄有没有目标——答案是教育部 2012 年那份指南，"
  "数学认知列在科学领域下，三条目标。")
A("")
A("**结果：%d 条指南有目标（强 %d / 部分 %d），%d 条两边都不列。**"
  "有目标的那批不是缺口，是「入学前就该有、教材默认孩子带着进来」。"
  % (len(_g), sum(1 for x in _g if x["verdict"] == "strong"),
     sum(1 for x in _g if x["verdict"] == "part"),
     sum(1 for x in gd["items"] if x["verdict"] == "none")))
A("")
A("| Marble 条目 | 年龄 | 领域 | 教材 | 指南目标 · 年龄档 | 指南原文 | 判定 |")
A("|---|---|---|---|---|---|---|")
_st0 = {x["id"]: x.get("st0", x["state"]) for r in res for x in r["items"]}
for x in sorted(gd["items"], key=lambda x: (x["age"][0], x["name"])):
    if x["verdict"] == "none":
        A("| %s | %d–%d 岁 | %s | %s | — | — | 无 |"
          % (x["name"], x["age"][0], x["age"][1], gdom.get(x["id"], "—"),
             STATE_CN[_st0.get(x["id"], "none")]))
    else:
        A("| %s | %d–%d 岁 | %s | %s | %s · %s | 「%s」 | %s |"
          % (x["name"], x["age"][0], x["age"][1], gdom.get(x["id"], "—"),
             STATE_CN[_st0.get(x["id"], "none")],
             gtg[x["target"]]["name"].split(" ")[0], x["band"], x["quote"], GV[x["verdict"]]))
A("")
A("逐条判定的理由、以及「部分」为什么只算部分，见 `docs/pre6-guide-mapping.md`"
  "（由 `scripts/build_pre6_guide.py` 从同一份 `pre6_guide.json` 生成，两边不会漂）。")
A("")

for r in res:
    n, cnt = r["n"], r["cnt"]
    A("---")
    A("")
    A("## %s（%d–%d 岁）：%d 条，教材讲了 %.0f%%，概念化 %.0f%%"
      % (r["cn"], r["alo"], r["ahi"], n, r["cover"] * 100, r["concept"] * 100))
    A("")
    A("<code>%s</code>" % DOM_PATH[r["domain"]])
    A("")
    A("四态：**有** %d / **形有** %d / **学前有** %d / **无** %d。"
      "教材覆盖度 =（有+形有）/ %d = %.0f%%；概念化率 = 有 / %d = %.0f%%。"
      % (cnt["has"], cnt["form"], cnt["guide"], cnt["none"], n, r["cover"] * 100, n, r["concept"] * 100))
    A("")
    if r["pn"] != n:
        A("只看小学段（年龄上界 ≤13）的 %d 条：有 %d / 形有 %d / 学前有 %d / 无 %d，"
          "覆盖 **%.0f%%**、概念化 **%.0f%%**；另外 %d 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。"
          % (r["pn"], r["pcnt"]["has"], r["pcnt"]["form"], r["pcnt"]["guide"], r["pcnt"]["none"],
             r["pcover"] * 100, r["pconcept"] * 100, n - r["pn"]))
        A("")
    if r["pre"]:
        pc = {s: sum(1 for x in r["pre"] if x["state"] == s) for s in STATE_CN}
        A("6 岁前那 %d 条单独记：有 %d、形有 %d、学前有 %d、无 %d。"
          "这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。"
          % (len(r["pre"]), pc["has"], pc["form"], pc["guide"], pc["none"]))
        A("")
    A("### 形有 %d 条" % cnt["form"])
    A("")
    for x in [y for y in r["items"] if y["state"] == "form"]:
        o = ("→ " + "、".join(short_ours(i) for i in x["ours"])) if x["ours"] else ""
        A("- **%s**（%d–%d 岁）%s  %s" % (x["name"], x["age"][0], x["age"][1], o, x["note"]))
    A("")
    if cnt["guide"]:
        A("### 学前有 %d 条" % cnt["guide"])
        A("")
        A("教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，"
          "也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。")
        A("")
        for x in [y for y in r["items"] if y["state"] == "guide"]:
            A("- **%s**（%d–%d 岁）%s" % (x["name"], x["age"][0], x["age"][1], x["note"]))
        A("")
    A("### 无 %d 条" % cnt["none"])
    A("")
    for x in [y for y in r["items"] if y["state"] == "none"]:
        A("- **%s**（%d–%d 岁）%s" % (x["name"], x["age"][0], x["age"][1], x["note"]))
    A("")
    A("### 前置断层")
    A("")
    A("两端都落在本域的硬前置边 %d 条：真断层 %d、半断层 %d。"
      % (len(r["hard"]), len(r["breaks"]), len(r["halfs"])))
    A("")
    for e in sorted(r["breaks"], key=lambda e: e["prerequisiteId"]):
        A("- 缺 **%s** → 却教了 **%s**" % (r["nm"][e["prerequisiteId"]], r["nm"][e["topicId"]]))
    for e in sorted(r["halfs"], key=lambda e: e["prerequisiteId"]):
        A("- **%s**（形有）→ **%s**（有）" % (r["nm"][e["prerequisiteId"]], r["nm"][e["topicId"]]))
    A("")

L.append(hsv.md_section(HS))
open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("写出 %s（%d 行）" % (OUT_MD, len(L)))
for r in res:
    print("%-22s %d 条：有 %d / 形有 %d / 学前有 %d / 无 %d；覆盖 %.0f%%，概念化 %.0f%%；断层 真%d/半%d"
          % (r["domain"], r["n"], r["cnt"]["has"], r["cnt"]["form"], r["cnt"]["guide"],
             r["cnt"]["none"], r["cover"] * 100, r["concept"] * 100,
             len(r["breaks"]), len(r["halfs"])))
print("待判 %d 域：%s" % (len(todo), "、".join(d for d, _ in todo)))


# ============ html ============
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def age_txt(x):
    a, b = x["age"][0], x["age"][1]
    rng = ("%d 岁" % a) if a == b else ("%d–%d 岁" % (a, b))
    return rng + ("　·　6 岁前" if x.get("pre6") else "")


def conc_cell(c):
    """我方这一列对学前条目怎么写：教材没有，但《指南》有目标句——那就是我们这边最接近的概念。
    写成「学前·目标2｜量的属性：大小·多少·高矮·长短（3~4岁）」，不带原文（原文进第三列）。"""
    return ('<i class="pt">学前·%s</i>%s<span class="age">%s</span>'
            % (GTG_SHORT.get(c["target"], c["target"]), esc(c["name"]), esc(c["band"])))


def note_html(x):
    """第三列：教材那边的情形 + （有概念时）《指南》原文。
    判定表里的 note 是「教材情形｜【学前指南】…原文…」这种拼法，这里把后半换成干净的原文引用，
    免得同一个概念在第二列、第三列各说一遍还说法不同。"""
    n = x["note"]
    i = n.find("｜【")
    if i < 0:
        return esc(n)
    head = esc(n[:i])
    c = gconc.get(x["id"])
    if c and c.get("quote"):
        return head + ('<span class="gq">《指南》原文：「%s」</span>' % esc(c["quote"]))
    return head + esc(n[i + 1:])


def rows_html(xs):
    out = []
    for x in xs:
        c = gconc.get(x["id"])
        if x["ours"]:
            ours = "、".join(esc(short_ours(i)) for i in x["ours"])
        elif c:
            ours = conc_cell(c)
        else:
            ours = "—"
        out.append(
            '<tr class="s-%s"><td class="nm">%s%s<span class="age">%s</span></td>'
            '<td class="ours">%s</td><td class="why">%s</td></tr>'
            % (x["state"], esc(x["name"]), MZ.zh_line(x["name"]), age_txt(x), ours, note_html(x)))
    return "\n".join(out)


def barhtml(r):
    out = []
    for s in STATE_ORDER:
        if not r["cnt"][s]:
            continue
        w = r["cnt"][s] / float(r["n"]) * 100
        out.append('<span class="seg %s" style="width:%.2f%%"><b>%d</b></span>' % (s, w, r["cnt"][s]))
    return "".join(out)


def dom_block(r):
    def pick(eid, xs):
        n = next((x["name"] for x in xs if x["id"] == eid), eid)
        return '<b>%s</b><i class="inzh">%s</i>' % (esc(n), esc(MZ.zh(n)))
    brk = "".join('<li>缺 %s → 却教了 %s</li>' % (pick(e["prerequisiteId"], r["items"]),
                                                pick(e["topicId"], r["items"]))
                  for e in sorted(r["breaks"], key=lambda e: e["prerequisiteId"])) or "<li>（无）</li>"
    half = "".join('<li>%s（形有）→ %s（有）</li>' % (pick(e["prerequisiteId"], r["items"]),
                                                   pick(e["topicId"], r["items"]))
                   for e in sorted(r["halfs"], key=lambda e: e["prerequisiteId"])) or "<li>（无）</li>"
    h = ['<div class="db">']
    h.append('<h3 class="dd">Marble 域：%s<i class="en">%s</i><span class="n">%d–%d 岁 · %d 条 · 教材覆盖 %.0f%% · 概念化 %.0f%%</span></h3>'
             % (r["cn"], esc(r["domain"]), r["alo"], r["ahi"],
                r["n"], r["cover"] * 100, r["concept"] * 100))
    h.append('<div class="bar">%s</div>' % barhtml(r))
    h.append('<div class="scale"><span>0</span><span>有 %d · 形有 %d · 学前有 %d · 无 %d</span><span>%d</span></div>'
             % (r["cnt"]["has"], r["cnt"]["form"], r["cnt"]["guide"], r["cnt"]["none"], r["n"]))
    h.append('<h3>形有<span class="n">%d 条 · 教材有、概念层空</span></h3>' % r["cnt"]["form"])
    h.append('<p class="sub">最该动手的一批：内容就在教材里，漏在我们自己的抽取上。</p>')
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>差在哪</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "form"]))
    if r["cnt"]["guide"]:
        h.append('<h3>学前有<span class="n">%d 条 · 教材不编、《3—6岁指南》有目标</span></h3>' % r["cnt"]["guide"])
        h.append('<p class="sub">这批不算缺口：入学前就该有，教材默认孩子带着它进来。'
                 '不补成「教材概念」，但要记得它是这一块的起点。</p>')
        h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>教材不编，指南怎么说</th></tr></thead><tbody>%s</tbody></table>'
                 % rows_html([x for x in r["items"] if x["state"] == "guide"]))
    h.append('<h3>无<span class="n">%d 条 · 教材不编、指南也没有</span></h3>' % r["cnt"]["none"])
    h.append('<p class="sub">两套都不列：一半是结构差异（Marble 把成人建模拆到 5 岁），一半是该补的缺口。</p>')
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>为什么不在这里</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "none"]))
    h.append('<h3>有<span class="n">%d 条 · 已经对上的</span></h3>' % r["cnt"]["has"])
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方概念</th><th>说明</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "has"]))
    h.append('<h3>前置断层<span class="n">教了结论，没教前提</span></h3>')
    h.append('<div class="card"><p class="k">两端都落在本域的硬前置边 %d 条</p>' % len(r["hard"]))
    h.append('<p>它不问「谁先教」，只问「缺了哪一环」。一条断层只说明「这一环我们没写下来」，'
             '不等于孩子一定不会，更不等于教材漏教。</p>')
    h.append('<p><b>真断层 %d 条</b>（终点我有、起点我无）：</p><ul class="breaks">%s</ul>' % (len(r["breaks"]), brk))
    h.append('<p><b>半断层 %d 条</b>（终点我有、起点只是形有）：</p><ul class="breaks">%s</ul>' % (len(r["halfs"]), half))
    h.append('</div>')
    return "\n".join(h)


def sub_section(name, first):
    rows = SUB_ROWS.get(name, [])
    hrows = HS_BY_SUB.get(name, [])
    g = _sub_by_name[name]
    h = ['<section id="s-%s" class="branch dom"%s>' % (SLUG[name], "" if first else " hidden")]
    _n1 = len(_band_items(rows, 0))
    _n2 = len(_band_items(rows, 1))
    _h2 = len(_band_hs(hrows, 1))
    _h3 = len(_band_hs(hrows, 2))
    h.append('<h2><small class="path">%s</small>%s<i class="en">%s</i>'
             '<span class="n">① PreK–G6 %d 条 · ② G7–G9 %d 条 · ③ G10–G12 / AP %d 条</span></h2>'
             % (esc(SUB_PATH.get(name, "")), name, esc(g.get("en") or ""),
                _n1, _n2 + _h2, _h3))
    if rows:
        h.append('<p class="sub">Marble 那侧把它拆成 %d 个域：%s。下面按域排，域内四态照旧；'
                 '域小节里的百分比是<b>池内口径</b>（分母 ＝ 该域的 PreK–G9 条目），'
                 '我们补的那批在节末单列——所以域标题上的百分比会比上面表格里这一行的整行覆盖低或高一点。</p>'
                 % (len(rows), "、".join("%s %d 条" % (r["cn"], r["n"]) for r in rows)))
    elif hrows:
        h.append('<p class="sub">Marble 那侧<b>没有这个域</b>——它的 3–15 岁条目里没有一格落在这里；'
                 '这一节里的内容全部来自 ③ G10–G12 / AP 这一段（我方 %d 节）。</p>' % _HS_SEC.get(name, 0))
    else:
        h.append('<p class="sub">Marble 那侧<b>没有这个域</b>，②G9＋③ 段 169 条也<b>没有一条</b>落进来——'
                 '这一枝在本页只是登记位，不占条目；我方教材里这一块的主题见'
                 '<a href="marble-curriculum.html">对照页</a>第 2.2 节的补位子分支。</p>')
    for r in rows:
        h.append(dom_block(r))
    if hrows:
        h.append(hsv.section_sub(HS, name, hrows))
    h.append('</section>')
    return "\n".join(h)


def _tab_n(name):
    _rows = SUB_ROWS.get(name, [])
    _hr = HS_BY_SUB.get(name, [])
    return (len(_band_items(_rows, 0)), len(_band_items(_rows, 1)) + len(_band_hs(_hr, 1)),
            len(_band_hs(_hr, 2)))


tabs = "".join('<button class="tab%s" data-t="s-%s">%s<i class="en">%s</i><i>① %d · ② %d · ③ %d</i></button>'
               % (" on" if i == 0 else "", SLUG[sn], sn, esc(_sub_by_name[sn].get("en") or ""),
                  _tab_n(sn)[0], _tab_n(sn)[1], _tab_n(sn)[2])
               for i, sn in enumerate(SUB_ALL))

secs = "\n".join(sub_section(sn, i == 0) for i, sn in enumerate(SUB_ALL))
BD = ' style="background:var(--paper-2);font-weight:600"'


def _html_band(label, a):
    return ('<tr class="bd"%s><td>%s</td><td class="ct">—</td><td class="ct">%d</td>'
            '<td class="ct">%d</td><td>小计 %d 个域</td><td class="ct">%.0f%%</td>'
            '<td class="ct">%.0f%%</td><td class="ct">%.0f%%</td></tr>'
            % (BD, esc(label), a["n"], a["pn"], len(a["rows"]), a["cover"] * 100,
               a["concept"] * 100, a["pcover"] * 100))


def _html_dom(r):
    return ('<tr><td>%s<i class="en">%s</i></td><td class="ct">%d–%d 岁</td>'
            '<td class="ct">%d</td><td class="ct">%d</td><td>已判</td><td class="ct">%.0f%%</td>'
            '<td class="ct">%.0f%%</td><td class="ct">%.0f%%</td></tr>'
            % (r["cn"], esc(r["domain"]), r["alo"], r["ahi"], r["n"], r["pn"],
               r["cover"] * 100, r["concept"] * 100, r["pcover"] * 100))


def _name_cell(sn):
    return '<td>%s<i class="en">%s</i></td>' % (sn, esc(_sub_by_name[sn].get("en") or ""))


def _pc(a, b):
    """百分比后面直接把分子/分母写出来，读者不用拿左边的条数去倒推。"""
    if not b:
        return "—"
    return '%.0f%%<i>（%d/%d）</i>' % (a * 100.0 / b, a, b)


def _slice_line(band, hc):
    """14–18 岁那一段的切片读数——D-772 补记一 撤掉那一列后，这句话挂在「覆盖」与「四态」的气泡里。"""
    if not band:
        return "只看 14–18 岁这一段：这一段没有条目"
    return ("只看 14–18 岁这一段：%.0f%%（%d/%d）＝（有 %d ＋ 形有 %d）÷ %d 条"
            % (100.0 * (hc["has"] + hc["form"]) / band,
               hc["has"] + hc["form"], band, hc["has"], hc["form"], band))


def _tip_cover(c, n, n1, n2, n3, sl=None):
    """悬停解读：把这一格的算式和差额写成人话。分母是整行（D-772）。"""
    if not n:
        return "这一子分支在整个 PreK–AP 段都没有条目"
    cov = c["has"] + c["form"]
    extra = ("（「无」里另 %d 条学前有：教材不编、但《指南》有目标，按没讲到计入分母）"
             % c["guide"]) if c["guide"] else ""
    return ("覆盖 %.0f%%＝（有 %d ＋ 形有 %d）÷ 整行 %d 条\n"
            "分母 ＝ ① %d ＋ ② %d ＋ ③ %d，是这一子分支 PreK 到 AP 的全部条目\n"
            "说的是「教材讲到没有」；讲到的 %d 条里有 %d 条只是讲过、没编成概念\n"
            "没讲到的 %d 条：教材与《指南》都不列%s\n%s"
            % (cov * 100.0 / n, c["has"], c["form"], n, n1, n2, n3,
               cov, c["form"], c["none"], extra, _slice_line(*sl) if sl else ""))


def _tip_concept(c, n, n1, n2, n3):
    if not n:
        return "这一子分支在整个 PreK–AP 段都没有条目"
    gap = n - c["has"]
    jn = "＋ 已编 %d 条（我方七–九年级册编过、高中册不单列）" % c["junior"] if c["junior"] else ""
    return ("概念化 %.0f%%＝有 %d ÷ 整行 %d 条（① %d ＋ ② %d ＋ ③ %d）\n"
            "说的是「我方概念层编到没有」\n"
            "差的 %d 条＝形有 %d 条（教材有内容、概念层是空的，这是我们自己的洞）＋ 无 %d 条%s"
            % (c["has"] * 100.0 / n, c["has"], n, n1, n2, n3, gap, c["form"], c["none"], jn))


def _tip_four(c, n, n1, n2, n3, sl=None):
    if not n:
        return "这一子分支在整个 PreK–AP 段都没有条目"
    return ("四态合计 %d 条 ＝ ① %d ＋ ② %d ＋ ③ %d（右边的覆盖 / 概念化就从这四态算）\n"
            "有 %d＝我方概念层有这条｜形有 %d＝教材有内容、概念层空｜"
            "已编 %d＝我方七–九年级册编过、高中册不单列｜无 %d＝两边都不列\n"
            "做加法：%d ＋ %d ＋ %d ＋ %d ＝ %d\n%s"
            % (n, n1, n2, n3, c["has"], c["form"], c["junior"], c["none"],
               c["has"], c["form"], c["junior"], c["none"],
               c["has"] + c["form"] + c["junior"] + c["none"],
               _slice_line(*sl) if sl else ""))


def _cell_pc(a, b, label, tip):
    if not b:
        return '<td class="ct">—</td>'
    return ('<td class="ct"><span class="pc" tabindex="0" data-tip="%s">%.0f%%<i>（%d/%d）</i></span></td>'
            % (esc(tip), a * 100.0 / b, a, b))


def _cell_four(c, tot, n1, n2, n3, sl=None):
    if not tot:
        return '<td class="ct">—</td>'
    # 每组「色点＋条数」各自成块：宽窗口一行排开，窄窗口只在组与组之间折行，
    # 不会把「●449」拆成两行（D-772 补记二：列宽一摊满，900px 下合计行会顶到邻格）
    return ('<td class="ct"><span class="pc" tabindex="0" data-tip="%s">'
            '<span class="g"><i class="d h"></i>%d</span> '
            '<span class="g"><i class="d f"></i>%d</span> '
            '<span class="g"><i class="d j"></i>%d</span> '
            '<span class="g"><i class="d n"></i>%d</span>'
            '</span></td>'
            % (esc(_tip_four(c, tot, n1, n2, n3, sl)),
               c["has"], c["form"], c["junior"], c["none"]))


def _verdict(tot, c):
    """只按四态读数说一句话，不编故事。"""
    if not tot:
        return "—"
    cov = c["has"] + c["form"]
    if tot < 5:
        return "样本小（%d 条），只作定位" % tot
    if cov / float(tot) >= 0.85:
        return "基本接上"
    if c["none"] / float(tot) >= 0.5:
        return "缺口为主：无 %d 条（%d%%）" % (c["none"], round(100.0 * c["none"] / tot))
    if c["form"] >= c["has"]:
        return "概念层空：形有 %d 条" % c["form"]
    return "半接：无 %d · 形有 %d" % (c["none"], c["form"])


# ---- 一张表 7 列（用户口径：不分表，靠悬停解读）：① 条数 · ② 条数 · ③ 条数 ·
#      四态 · 覆盖 · 概念化，每格带 data-tip 说明算法与含义 ----
# D-772：覆盖 / 概念化 / 四态 的分母改成**整行**（① ＋ ② ＋ ③ ＝ PreK–AP 全部条目）。
# D-772 补记一：列序改成 ① ② ③ → 四态 → 覆盖 / 概念化（先摆原料，再摆由它算出来的两个数）；
#        撤掉「14–18 岁段覆盖」那一列——它是 ②③ 的重算，和整行覆盖只在 ② 含池条目时才有差别，
#        数字改挂到「覆盖」「四态」的气泡里（`_slice_line`），想看单段读数鼠标移上去就有。
def _html_sub(sn):
    rows, hrows = SUB_ROWS.get(sn, []), HS_BY_SUB.get(sn, [])
    n1 = len(_band_items(rows, 0))
    n2 = len(_band_items(rows, 1)) + len(_band_hs(hrows, 1))
    n3 = len(_band_hs(hrows, 2))
    tot = n1 + n2 + n3
    c = _merge4(rows, hrows)
    band = len(hrows)
    hc = {k: sum(1 for r in hrows if r["state"] == k) for k in ("has", "form", "junior", "none")}
    sl = (band, hc)
    return ("<tr>%s<td class=\"ct\">%d</td><td class=\"ct\">%d</td><td class=\"ct\">%d</td>%s%s%s</tr>"
            % (_name_cell(sn), n1, n2, n3,
               _cell_four(c, tot, n1, n2, n3, sl),
               _cell_pc(c["has"] + c["form"], tot, "覆盖", _tip_cover(c, tot, n1, n2, n3, sl)),
               _cell_pc(c["has"], tot, "概念化", _tip_concept(c, tot, n1, n2, n3))))


T0 = "".join(_html_sub(sn) for sn in SUB_ALL)

_n3 = sum(r["n"] for r in res)               # 基础池全部（3–15 岁）514
_n480 = sum(len(_band_items(res, 0)) for _ in [0])   # ① PreK–G6 起点 ≤11
_ntail = sum(len(_band_items(res, 1)) for _ in [0])  # ② G7–G9 里的基础池条目
_nh = len(HS_ROW)
_h2 = sum(len(_band_hs(HS_ROW, 1)) for _ in [0])     # 自建 169 落在 ②
_h3 = sum(len(_band_hs(HS_ROW, 2)) for _ in [0])     # 自建 169 落在 ③
_hc = {k: sum(1 for r in HS_ROW if r["state"] == k) for k in ("has", "form", "junior", "none")}
_n2t = _ntail + _h2                      # ② G7–G9 融合后：基础池 34 ＋ 自建 22

_a1 = [agg(SUB_ROWS.get(sn, [])) for sn in SUB_ALL]
_a1 = [a for a in _a1 if a]
_p1 = {k: sum(a["cnt"][k] for a in _a1) for k in ("has", "form", "guide", "none")}
_pn1 = sum(a["n"] for a in _a1)
# 整行口径（D-772）：合计行的分母是 ①＋②＋③ 的 683 条，不是池内 514 条
_g4 = _merge4([r for sn in SUB_ALL for r in SUB_ROWS.get(sn, [])], HS_ROW)
_nall = _n480 + _n2t + _h3
if _nall != _pn1 + _nh:
    raise SystemExit("整行口径对不上：① ＋ ② ＋ ③ ＝ %d，两条池相加 ＝ %d" % (_nall, _pn1 + _nh))
if (_g4["has"] + _g4["form"] + _g4["junior"] + _g4["none"]) != _nall:
    raise SystemExit("整行四态之和 %d ≠ 整行条数 %d"
                     % (_g4["has"] + _g4["form"] + _g4["junior"] + _g4["none"], _nall))

T0 += ('<tr class="tot"><td>合计 <i class="en">%d ＋ %d ＋ %d ＝ %d</i></td>'
       '<td class="ct">%d</td><td class="ct">%d</td><td class="ct">%d</td>%s%s%s</tr>'
       % (_n480, _n2t, _h3, _nall, _n480, _n2t, _h3,
          _cell_four(_g4, _nall, _n480, _n2t, _h3, (_nh, _hc)),
          _cell_pc(_g4["has"] + _g4["form"], _nall, "覆盖",
                   _tip_cover(_g4, _nall, _n480, _n2t, _h3, (_nh, _hc))),
          _cell_pc(_g4["has"], _nall, "概念化",
                   _tip_concept(_g4, _nall, _n480, _n2t, _h3))))


r0 = res[0]
if len(res) <= 3:
    h1 = "、".join("%s %d 条成概念 %.0f%%" % (r["cn"], r["n"], r["concept"] * 100) for r in res)
else:
    lo = min(res, key=lambda r: r["concept"])
    hi = max(res, key=lambda r: r["concept"])
    h1 = ("%d 个 Marble 域全部判完，域内概念化从 %.0f%%（%s）到 %.0f%%（%s）"
          % (len(res), lo["concept"] * 100, lo["cn"], hi["concept"] * 100, hi["cn"])
          + ("，还有 %d 个待判" % len(todo) if todo else "——没有待判的领域了"))

# hsv.css() 自带 <style></style>，这里只要规则本身，否则会有一段 CSS 被当正文打出来
EXTRA_CSS = hsv.css().strip().removeprefix("<style>").removesuffix("</style>") + """
  h2 .path{display:block;font-size:11.5px;font-weight:400;letter-spacing:.04em;
    color:var(--muted);margin:0 0 3px}
  /* D-763：12 个子分支成节，Marble 域降为节内小节 */
  h3.dd{margin:30px 0 8px;font-size:15px;letter-spacing:-.005em}
  h3.dd .n{color:#9a9aa2;font-weight:400;font-size:12px;margin-left:8px}
  h3.dd i.en{display:inline;margin-left:8px;font-size:11.5px;color:#c9ccd4}
  .branch h2{margin-top:18px}
  /* 用户口径：一张表（8 列）＋ 悬停解读；每格印 (分子/分母)，悬停给出算式与含义 */
  table.ov2{table-layout:fixed}
  table.ov2 th{white-space:normal;line-height:1.35;font-size:11px}
  table.ov2 td:not(:first-child){white-space:nowrap}
  table.ov2 th:nth-child(1),table.ov2 td:nth-child(1){width:17%}
  table.ov2 th:nth-child(2),table.ov2 td:nth-child(2){width:10%}
  table.ov2 th:nth-child(3),table.ov2 td:nth-child(3){width:10%}
  table.ov2 th:nth-child(4),table.ov2 td:nth-child(4){width:12%}
  /* 四态是整行口径，一位数会变三位（合计 449·118·13·103） */
  table.ov2 th:nth-child(5),table.ov2 td:nth-child(5){width:18%}
  table.ov2 th:nth-child(6),table.ov2 td:nth-child(6){width:16.5%}
  table.ov2 th:nth-child(7),table.ov2 td:nth-child(7){width:16.5%}
  /* 第一列表头：中文一行、来源一行小字，省得括号把那行挤到换行 */
  table.ov2 th .src{display:block;font-weight:400;font-size:10px;letter-spacing:0;
    color:#c2c5cd;margin-top:2px}
  /* 数字列一律右对齐：一位数与三位数共用同一条右缘，眼睛只扫一列竖线，
     不会出现「数都堆在格子左边、右边留一大片白」的错位感；表头跟着右对齐。
     四态是色点成组，居中比靠左更像一格图例；最右列 14px 内缩，不贴边框。 */
  table.ov2 th:nth-child(2),table.ov2 td:nth-child(2),
  table.ov2 th:nth-child(3),table.ov2 td:nth-child(3),
  table.ov2 th:nth-child(4),table.ov2 td:nth-child(4),
  table.ov2 th:nth-child(6),table.ov2 td:nth-child(6),
  table.ov2 th:nth-child(7),table.ov2 td:nth-child(7){text-align:right}
  table.ov2 th:nth-child(5),table.ov2 td:nth-child(5){text-align:center}
  table.ov2 td:nth-child(5){white-space:normal}
  table.ov2 span.g{display:inline-block;white-space:nowrap}
  /* 窄窗口（笔记本半屏、900 上下）：把子分支与四态的余量让一点给两个百分比列，
     表头字号降 0.6px，「① PreK–G6」这类两段式标题就不在连字符处断行了 */
  @media (max-width:1040px){
    table.ov2 th{font-size:10.4px}
    table.ov2 th:nth-child(1),table.ov2 td:nth-child(1){width:21%}
    table.ov2 th:nth-child(5),table.ov2 td:nth-child(5){width:16%}
    table.ov2 th:nth-child(6),table.ov2 td:nth-child(6){width:15.5%}
    table.ov2 th:nth-child(7),table.ov2 td:nth-child(7){width:15.5%}
  }
  table.ov2 tr.tot td:nth-child(1) .n{white-space:nowrap}
  table.ov2 th[data-tip]{cursor:help}
  table.ov2 th[data-tip]:after{content:"?";display:inline-block;width:11px;height:11px;
    margin-left:4px;border-radius:50%;border:1px solid #c9ccd4;color:#9a9aa2;font-size:8.5px;
    line-height:10px;text-align:center;vertical-align:1px;font-weight:400}
  .ct i{font-style:normal;font-size:10.4px;color:#9a9aa2;margin-left:1px;letter-spacing:0}
  span.pc{border-bottom:1px dotted rgba(110,110,120,.55);cursor:help;outline:none}
  span.pc:focus{border-bottom-style:solid;border-bottom-color:#5b8fc9}
  i.d{display:inline-block;width:7px;height:7px;border-radius:50%;margin:0 4px 0 0}
  i.h{background:#2f7d5c}
  i.f{background:#b98a2e}
  i.j{background:#4a6fa5}
  i.n{background:#c25050}
  p.lg{display:flex;flex-wrap:wrap;gap:4px 18px;margin:14px 0 10px;font-size:11.8px;color:#5c5c64}
  p.lg span{white-space:nowrap}
  p.lg i.d{width:8px;height:8px;margin-right:5px}
  p.lg .use{color:#8a5a12}
  div.tip{position:fixed;z-index:99;display:none;max-width:310px;padding:8px 11px;border-radius:8px;
    background:#23232b;color:#f2f2f5;font-size:11.6px;line-height:1.72;white-space:pre-line;
    box-shadow:0 12px 30px rgba(0,0,0,.24);pointer-events:none}
  tr.tot td{font-weight:600;background:var(--paper-2)}
  table.ov3{table-layout:fixed}
  table.ov3 th:nth-child(1),table.ov3 td:nth-child(1){width:30%}
  table.ov3 th:nth-child(2),table.ov3 td:nth-child(2){width:22%}
  table.ov3 th:nth-child(3),table.ov3 td:nth-child(3){width:13%}
  table.ov3 th:nth-child(4),table.ov3 td:nth-child(4){width:17.5%}
  table.ov3 th:nth-child(5),table.ov3 td:nth-child(5){width:17.5%}
  /* 同 ov2：域级这张表原来五列加起来只 89%，右半张空着、数挤在左边；
     条数与两个百分比一律右对齐，最后两列的百分数落在同一条右缘上 */
  table.ov3 th:nth-child(3),table.ov3 td:nth-child(3),
  table.ov3 th:nth-child(4),table.ov3 td:nth-child(4),
  table.ov3 th:nth-child(5),table.ov3 td:nth-child(5){text-align:right}
"""
tokens_css = (open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else "") + EXTRA_CSS

TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble × 我方：概念覆盖</title>
<style>
__TOKENS__
  *{box-sizing:border-box}
  body{background:var(--paper)}
  .wrap{max-width:1080px;margin:0 auto;padding:34px 20px 70px}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
  h1{margin:0 0 12px;font-size:28px;line-height:1.34;letter-spacing:-.01em}
  /* 正文与表格共用同一栏宽（1040），不再用 ch 卡在左半边：
     原来 .lede 66ch／.rule 68ch／.sub 72ch 三段各停在不同位置，右半边整片空着，
     跟下面的表一比，像文字被挤到一边（D-772 补记三） */
  .lede{margin:0 0 20px;font-size:15.5px;line-height:1.82;color:#5f5f67}
  .lede b{color:#1b1b1f}
  .rule{margin:0 0 22px;padding:2px 0 2px 14px;border-left:2px solid var(--brand);
        font-size:13.8px;line-height:1.86;color:#6a6a72}
  .rule b{color:#1b1b1f;font-weight:600}
  h2{font-size:18px;margin:26px 0 10px;letter-spacing:-.01em}
  h3{font-size:15px;margin:28px 0 6px}
  h2 .n,h3 .n{color:#9a9aa2;font-weight:400;font-size:12.5px;margin-left:8px}
  .sub{margin:0 0 13px;font-size:13.8px;line-height:1.8;color:#6a6a72}
  .bar{display:flex;height:20px;margin:10px 0 6px;border-radius:4px;overflow:hidden}
  .bar .seg{display:flex;align-items:center;justify-content:center;font-size:11px;color:#fff}
  .bar .has{background:#1e63b0}.bar .form{background:#d08a2c}.bar .guide{background:#2f7d5f}
  .bar .none{background:#c9ccd4;color:#4a4a52}
  .scale{display:flex;justify-content:space-between;font-size:11.5px;color:#9a9aa2;margin:0 0 8px}
  table{width:100%;border-collapse:collapse;font-size:12.6px;background:var(--card);
        border:1px solid var(--line);border-radius:6px;overflow:hidden}
  th{text-align:left;font-weight:600;font-size:11.3px;letter-spacing:.04em;color:#9a9aa2;
     padding:8px 10px;border-bottom:1px solid var(--line);background:#f4f5f7}
  td{padding:8px 10px;border-bottom:1px solid rgba(0,0,0,.05);vertical-align:top;line-height:1.6}
  tr:last-child td{border-bottom:none}
  td.nm{width:31%;font-weight:600;color:#1b1b1f}
  /* D-772 补记五：英文条目名下面那行中文译名（比年龄重一档，别抢英文的位置） */
  td.nm i.zh{display:block;font-style:normal;font-weight:400;font-size:12.4px;
             color:#55555e;margin-top:2px;line-height:1.45}
  td.nm .age{display:block;font-weight:400;font-size:11.3px;color:#9a9aa2;margin-top:2px}
  /* 断层列表里的英文点名后面跟中文（同行，浅一点） */
  i.inzh{font-style:normal;font-weight:400;font-size:11.4px;color:#7a7a83;margin-left:5px}
  /* D-215 / D-232：领域中文旁边带英文原词（Marble 的 domain 名），省得读者自己去对英文 */
  i.en{display:block;font-style:normal;font-size:11px;color:#c9ccd4;margin-top:1px}
  /* 节标题里英文跟在中文后面同一行，不占一行高度 */
  h2 i.en{display:inline;margin-left:9px;font-size:12px;letter-spacing:.01em}
  /* tab 里英文另起一行（按钮窄，同行会挤掉年龄与条数） */
  .tab i.en{display:block;margin:1px 0 0;font-size:10.5px;line-height:1.35}
  td.ours{width:25%;color:#0a4f92}
  /* 学前段：教材没有、但《指南》有目标句——第二列给概念，不是「—」 */
  td.ours i.pt{font-style:normal;font-size:11px;line-height:1;padding:3px 6px;border-radius:999px;
    background:#e9f2ea;color:#2f7d5f;margin-right:6px;white-space:nowrap;vertical-align:1px}
  td.ours .age{display:block;font-size:11.3px;color:#9a9aa2;margin-top:3px}
  td.why .gq{display:block;margin-top:5px;color:#3f6b58;font-size:12.4px}
  td.why ul.ml{margin:0;padding-left:16px}
  td.why ul.ml li{margin:2px 0}
  td.why i.v{font-style:normal;font-size:10.5px;padding:1px 5px;border-radius:999px;margin-left:5px}
  td.why i.v.strong{background:#e4efe7;color:#2f7d5f}
  td.why i.v.part{background:#eceef2;color:#a2701f}
  td.why{color:#5c5c64}
  td.ct{text-align:right;font-variant-numeric:tabular-nums;color:#5f5f67;white-space:nowrap}
  /* D-215：也给第一列留点余地，英文名一加，窄屏上「3–15 岁」「已判」会被挤成两行 */
  table th:first-child,table td:first-child{min-width:118px}
  /* D-215：概览表八列，英文名一进第一列，其余列会被挤到两行。定死列宽 + 除首列外不换行 */
  table.ov{table-layout:fixed}
  table.ov th{white-space:normal;line-height:1.35;font-size:11px}
  table.ov td:not(:first-child){white-space:nowrap}
  table.ov th:nth-child(1),table.ov td:nth-child(1){width:24%;min-width:0}
  table.ov th:nth-child(2),table.ov td:nth-child(2){width:11%}
  table.ov th:nth-child(3),table.ov td:nth-child(3){width:10%}
  table.ov th:nth-child(4),table.ov td:nth-child(4){width:11%}
  table.ov th:nth-child(5),table.ov td:nth-child(5){width:10%}
  table.ov th:nth-child(6),table.ov td:nth-child(6),
  table.ov th:nth-child(7),table.ov td:nth-child(7),
  table.ov th:nth-child(8),table.ov td:nth-child(8){width:11.3%}
  tr.s-form td.nm{box-shadow:inset 3px 0 0 #d08a2c}
  tr.s-none td.nm{box-shadow:inset 3px 0 0 #c9ccd4}
  tr.s-guide td.nm{box-shadow:inset 3px 0 0 #2f7d5f}
  table.gt{table-layout:fixed}
  table.gt th:first-child,table.gt td:first-child{width:30%}
  table.gt th:nth-child(2),table.gt td:nth-child(2){width:10%;white-space:nowrap}
  table.gt th:nth-child(3),table.gt td:nth-child(3){width:auto}
  table.gt th:nth-child(4),table.gt td:nth-child(4){width:64px;text-align:center;white-space:nowrap;color:#5f5f67}
  /* 概念索引这张表第四列放的是条目清单，不能挤成 64px */
  table.gtp th:nth-child(1),table.gtp td:nth-child(1){width:24%}
  table.gtp th:nth-child(2),table.gtp td:nth-child(2){width:11%}
  table.gtp th:nth-child(3),table.gtp td:nth-child(3){width:34%}
  table.gtp th:nth-child(4),table.gtp td:nth-child(4){width:31%;text-align:left;white-space:normal}
  tr.s-has td.nm{box-shadow:inset 3px 0 0 #1e63b0}
  tr.todo td{color:#c9ccd4;background:#f4f5f7}
  .tabs{display:flex;gap:8px;flex-wrap:wrap;margin:26px 0 0;padding:0 0 0;border-bottom:1px solid var(--line)}
  /* 视图切换（跟下面 12 个节 tab 不是一组：那组切 .dom，这组切 .view） */
  .vtabs{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 0;padding:0;border-bottom:1px solid var(--line)}
  .vtab{appearance:none;border:none;background:none;cursor:pointer;padding:9px 14px;font:inherit;
        font-size:13.5px;color:#8f939c;border-bottom:2px solid transparent;margin-bottom:-1px}
  .vtab i{display:block;margin:2px 0 0;font-style:normal;font-size:10.8px;color:#c9ccd4}
  .vtab.on{color:#1e63b0;border-bottom-color:#1e63b0;font-weight:600}
  .vtab.on i{color:#5b8fc9}
  .view{padding-top:12px}
  .view[hidden]{display:none}
  .tab{appearance:none;border:none;background:none;cursor:pointer;padding:9px 13px;font:inherit;
       font-size:13.5px;color:#8f939c;border-bottom:2px solid transparent;margin-bottom:-1px}
  .tab span{margin-left:7px;font-size:11.5px;color:#c9ccd4;font-variant-numeric:tabular-nums}
  .tab i{margin-left:7px;font-style:normal;font-size:11px;color:#c9ccd4;font-variant-numeric:tabular-nums}
  .tab.on i{color:#5b8fc9}
  .tab.on{color:#1e63b0;border-bottom-color:#1e63b0;font-weight:600}
  .dom{padding-top:6px}
  .breaks{margin:0 0 10px;padding-left:18px;font-size:12.8px;line-height:1.9;color:#5c5c64}
  .breaks b{color:#8a5a12}
  .card{margin:0 0 26px;padding:15px 18px 6px;border:1px solid var(--line);border-radius:var(--radius-sm);
        background:var(--card)}
  .card p{margin:0 0 8px;font-size:12.8px;line-height:1.8;color:#5c5c64}
  .card .k{font-size:11.8px;letter-spacing:.06em;color:var(--muted);margin:0 0 8px}
  footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);
         font-size:12px;line-height:1.8;color:#9a9aa2}
  footer a{color:var(--brand)}
</style>
</head>
<body class="subj-math">
<div class="wrap">
  <p class="kicker">对照 · 人教版数学（一–九年级 ＋ 人教A版五册）× Marble taxonomy · PreK–G12 ＋ 大学预科（3–18 岁）</p>
  <h1>以 Marble 的概念为基准，不按年龄：__H1__</h1>
  <p class="lede">年龄只说明「什么时候教」，概念才说明「教没教」。基准是 Marble 每个领域里的
  <b>全部条目</b>，一条不切；然后逐条问我方：有没有？</p>
  <p class="lede"><b>整页范围是 PreK–G12 ＋ 大学预科（3–18 岁）</b>，按 6＋3＋3 学制切成<b>三段、按起点归段、互不重复</b>：
  <b>① PreK–G6（3–11 岁）</b>——G1–G6 这 6 年，PreK / K 并进来；
  <b>② G7–G9（12–14 岁）</b>——中间那 3 年；
  <b>③ G10–G12 ＋ 大学预科（15–18 岁）</b>——收尾那 3 年，北美把 G12 之后那层单叫「大学预科」（college prep）。
  条目一律<b>按它第一次出现的年龄归段</b>（跨段的长条目只计一次），所以三段刚好铺满 3–18 岁：
  ① __NB1__ 条、② __NB2T__ 条、③ __NH3B__ 条，
  合计 <b>__NB1__ ＋ __NB2T__ ＋ __NH3B__ ＝ 683 条</b>。
  「覆盖 / 概念化 / 四态」的分母就是<b>这一行的整行</b>——① ＋ ② ＋ ③ 全部条目（全表 683 条），
  和左边的条数同一个口径：一行说的是「这个子分支从 PreK 到 AP 讲到几成」，
  不是只算 PreK–G9 那 514 条、也不是只算 14–18 岁那 169 条。
  列的走法就是算式：先三段条数（① ② ③），再四态（由这一行的条目判出来，条数正好是 ①＋②＋③），
  最后两个百分数（覆盖、概念化）——都由前面的格子算出来，所以放在最右。</p>
  <p class="sub">Marble 侧<b>不设初中 / 高中</b>：原表只给年龄，本文按 <b>grade ＝ 年龄 − 5</b> 换算（G1 ＝ 6 岁、G9 ＝ 14 岁、18 岁 ＝ 大学预科），所以按 6＋3＋3 切成 <b>① PreK–G6</b>、<b>② G7–G9</b>、<b>③ G10–G12 ＋ 大学预科</b>，三段在年级轴上正好拼成 3–18 岁、不重复；「G7–G9 已编」指我方七–九年级那几册已编过，不是 Marble 有「初中」这个概念。页面文件名仍叫 <code>marble-hs.html</code>，属历史命名，不随口径改；那页按学科切换，锚是学科代号（<code>#math</code>、<code>#sci</code>…），单条用条目 id。北美把 G12 之后那一层单叫「大学预科」（college prep，AP Precalculus / AP 微积分 AB·BC / IB 数学 AA HL 就挂在那儿），所以整页范围按北美写法写成 <b>PreK–G12 ＋ 大学预科</b>。</p>
  <p class="rule">判定四种，中间两态最重要：<b>有</b>＝我方有对应概念（可一条对多条）；
  <b>形有</b>＝教材里有这个内容，但概念层是空的（活动页、开篇、练习里）——
  <b>这是我们自己的洞，不是教材的</b>；<b>学前有</b>＝教材不编、但《3—6岁儿童学习与发展指南》
  数学认知里有这条目标——<b>不是缺口</b>；<b>无</b>＝教材和指南都不列。</p>
  <p class="sub">本页只做<b>数学</b>：概念级对照要我方先有概念层，科学 / 历史 / 语文还没有。
  它们的<b>域级</b>对照（Marble 20 域 560 条 / 7 域 122 条 / 9 域 327 条）在
  <a href="marble.html?s=sci">marble.html</a> 第 ②③④ 块。</p>

  <h2>两张对照账本<span class="n">同一个池子，两种切法：按我方子分支 / 按 Marble 域</span></h2>
  <p class="sub">两张表都是 <b>12 行</b>，但<b>分母不是同一把尺子</b>，看数之前先认清：
  「按子分支」那张按整行 PreK–AP <b>683 条</b>算（① ② ③ 三段就是这 683 条的拆法）；
  「按 Marble 域」那张只数这个域在 <b>3–15 岁段</b>的条目（域级池 514 条这一层），
  所以它的两个百分比叫「域内」，别和按子分支那张横着比高低。</p>

  <nav class="vtabs">
    <button class="vtab on" data-v="v-sub">按子分支<i>math-taxonomy 的树 · 12 行</i></button>
    <button class="vtab" data-v="v-dom">按 Marble 域<i>域没丢，只是进了节 · 12 行</i></button>
  </nav>

  <section class="view" id="v-sub">
  <p class="sub"><b>① __NB1__ 条 · ② __NB2T__ 条 · ③ __NH3B__ 条，合计 683 条</b>。6＋3＋3 怎么落到年级轴上：<b>① PreK–G6</b>＝G1–G6 这 6 年（PreK / K 并进来，3–11 岁）·
  <b>② G7–G9</b>＝中间 3 年（12–14 岁）· <b>③ G10–G12 / AP</b>＝收尾 3 年（15–18 岁，即 G10–G12 ＋ 大学预科那一层）；
  每列只数起点落在这一段的条目，三段相加正好 683。</p>
  <p class="lg"><span><i class="d h"></i>有＝我方概念层有这条</span>
  <span><i class="d f"></i>形有＝教材有内容、概念层空（我们的洞）</span>
  <span><i class="d j"></i>已编＝我方七–九年级那几册已编过</span>
  <span><i class="d n"></i>无＝教材与《指南》都不列</span>
  <span class="use">把鼠标移到<b>百分比</b>或<b>四态</b>那格上（键盘 Tab 也行），会浮出这一格怎么算、差在哪</span></p>
  <table class="ov2"><thead><tr>
    <th>子分支<span class="src">math-taxonomy 的树</span></th>
    <th class="ct" data-tip="「① PreK–G6」＝起点年龄 ≤11 岁的条目数（只数起点，跨段的长条目只算一次）">① PreK–G6<br><i>3–11 岁</i></th>
    <th class="ct" data-tip="「② G7–G9」＝起点 12–14 岁的条目&#10;＝Marble 原表（PreK–G8）里起点在这一段的 34 条 ＋ 我们补的起点 14 岁的 22 条">② G7–G9<br><i>12–14 岁</i></th>
    <th class="ct" data-tip="「③ G10–G12 / AP」＝起点 15–18 岁的条目（G10–G12 ＋ 大学预科）">③ G10–G12 / AP<br><i>15–18 岁</i></th>
    <th class="ct" data-tip="四态是这一行的全部条目判出来的，条数就是 ① ＋ ② ＋ ③ 之和（合计 683 条）&#10;有＝我方概念层有｜形有＝教材有内容、概念层空｜已编＝我方七–九年级册编过、高中册不单列｜无＝两边都不列（含 4 条学前有）&#10;右边两个百分比就是拿这四个数算的">有 · 形有 · 已编 · 无</th>
    <th class="ct" data-tip="「覆盖」＝（有 ＋ 形有）÷ 这一行的整行条数&#10;分母 ＝ ① ＋ ② ＋ ③，是这个子分支 PreK 到 AP 的全部条目（本列合计 683 条）&#10;覆盖 − 概念化 ＝ 教材讲了、我方没编成概念那部分&#10;悬停格子里还会给出「只看 14–18 岁这一段」的读数">覆盖</th>
    <th class="ct" data-tip="「概念化」＝有 ÷ 这一行的整行条数（① ＋ ② ＋ ③，合计 683 条）&#10;说的是「我方概念层编到没有」&#10;差的那些＝形有（教材有内容、概念层空）＋ 无（两边都不列）＋ 已编（初中册编过、高中册不单列）">概念化</th>
  </tr></thead>
  <tbody>__T0__</tbody></table>
  <p class="sub">一级单元是<b>我方 12 个子分支</b>（<code>docs/math-taxonomy.md</code> 那棵树），
  不是 Marble 的 12 个域：Marble 的「代数」仍只对应初等代数，但「算术」那 6 个域（数数与基数、
  数的表示与位值、加减、乘除、分数、比与比例）在这一节里合成一格，几何那 2 个（几何、测量）合成一格。
  节内先按域排（域内四态照旧），我们补的 169 条按我方节 / 概念族落到各自子分支，排在域之后。
  数论那格 Marble 侧本来就没有域，只有我方教材主题（见对照页第 2.2 节）。</p>
  <p class="sub">比的是什么池子：我方基数 <b>__OURS__ 条</b>＝教材概念 __CON__（一至六年级 __CONP__ ·
  七至九年级 __CONJ__）+ 活动页补录 __SUP__；判定表实际引用到 <b>__USED__ 条</b>
  （小学 __USEDP__ · 七至九年级 __USEDJ__）。
  剩 __UNUSED__ 条没被引用不是漏判——这层是从 Marble 的条目出发问「我方有没有」，
  Marble 没有对应提问的概念天然不在这张表上。</p>
  <p class="sub">三段怎么算（6＋3＋3：6 年 / 3 年 / 3 年，各段年龄与年数见表上方那行小字）：「① PreK–G6」＝年龄起点 ≤11 的条目；
  「② G7–G9」＝起点落在 12–14 岁的全部条目（基础池里起点在小学、一路教到七至九年级的长条目，加上起点 14 岁（G9）的条目，合起来算）；
  「③ G10–G12 / AP」＝起点 15–18 岁的条目，就是 G10–G12 ＋ 大学预科那一层（AP Precalculus / AP 微积分 AB·BC / IB 数学 AA HL 挂在这儿）。
  四态是整行口径（① ＋ ② ＋ ③ ＝ 683 条），右边「覆盖 / 概念化」就是拿这四态算的；
  想看「只看 14–18 岁这一段接上没有」，把鼠标移到「覆盖」或四态那格上，气泡末行单独给一段的读数
  （是另一把尺子，分母 169 条，别和整行覆盖比大小）。跨段的长条目按起点只计一次，所以三段相加正好 683。
  本层判定表已含七至九年级六册，所以几何、代数、数据与统计、概率、比与比例这几个深到 14–15 岁的域，
  全量口径是拿一至九年级整条线在比，不再有「七至九年级本就不在范围」的免责。</p>
  </section>

  <section class="view" id="v-dom" hidden>
  <p class="sub"><b>域没丢，只是进了节。</b>Marble 的 12 个域没有一个是漏判——每个域都落在上表某一格：
  算术那 6 个域（数数与基数、数的表示与位值、加减、乘除、分数、比与比例）合成「算术」一格，
  几何那 2 个（几何、测量）合成「几何」一格，其余一对一。这张表是反查用的：
  想知道「Marble 的比与比例，我方接没接上」，就在这一行找。</p>
  <table class="ov3"><thead><tr>
    <th>Marble 域</th><th>落在子分支</th>
    <th class="ct" data-tip="这个域在 3–15 岁段的条目数（域级池 514 条这一层）&#10;14–18 岁那 169 条按我方子分支落、不按域落，所以不计入本列">3–15 岁条</th>
    <th class="ct" data-tip="「域内覆盖」＝（有 ＋ 形有）÷ 本列的 3–15 岁条数&#10;分母只数本域、只到 15 岁，所以一般比上面「按子分支」那张的覆盖高&#10;两张表不是同一把尺子，别横比">域内覆盖</th>
    <th class="ct" data-tip="「域内概念化」＝有 ÷ 本列的 3–15 岁条数&#10;同样只数本域、只到 15 岁">域内概念化</th>
  </tr></thead><tbody>__CROSS__</tbody></table>
  <p class="sub">为什么这两个百分比叫「域内」：分母是本域的 <b>3–15 岁条</b>（域级池 514 条这一层）。
  我们补的 169 条按我方子分支落、不按域落，只数域就掺不进 ③ 那一段。
  域内覆盖高不等于整行覆盖高——同一个落点在上表按 683 条算，通常更低；
  「数学思维」就是例子：域内概念化 24%（12/50），落到「数学思维与推理」那一行是 27%（14/52）。</p>
  </section>

  <nav class="tabs">__TABS__</nav>
__SECS__

  <footer>
    基准：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1，
    Mathematics 各 domain 全部条目（含 6 岁前）。判定表 <code>data/derived/marble_coverage.json</code>
    （唯一权威源，逐条可核），生成脚本 <code>scripts/build_marble_coverage.py</code>。
    __TDF__
  </footer>
</div>
<script>
document.querySelectorAll('.vtab').forEach(function (b) {
  b.addEventListener('click', function () {
    document.querySelectorAll('.vtab').forEach(function (x) { x.classList.remove('on'); });
    document.querySelectorAll('.view').forEach(function (s) { s.hidden = true; });
    b.classList.add('on');
    document.getElementById(b.dataset.v).hidden = false;
  });
});
document.querySelectorAll('.tab').forEach(function (b) {
  b.addEventListener('click', function () {
    document.querySelectorAll('.tab').forEach(function (x) { x.classList.remove('on'); });
    document.querySelectorAll('.dom').forEach(function (s) { s.hidden = true; });
    b.classList.add('on');
    document.getElementById(b.dataset.t).hidden = false;
  });
});
(function () {
  var h = location.hash.slice(1);
  if (!h) return;
  document.querySelectorAll('.tab').forEach(function (x) { x.classList.toggle('on', x.dataset.t === h); });
  document.querySelectorAll('.dom').forEach(function (s) { s.hidden = (s.id !== h); });
})();
/* 悬停解读：把 data-tip 的文字浮在该格上方；键盘 Tab 到 .pc 上也能出 */
(function () {
  var tip = null;
  function hide() { if (tip) tip.style.display = 'none'; }
  function show(el, cx, cy) {
    if (!tip) {
      tip = document.createElement('div');
      tip.className = 'tip';
      document.body.appendChild(tip);
    }
    tip.textContent = el.getAttribute('data-tip');
    tip.style.display = 'block';
    var t = tip.getBoundingClientRect(), left, top;
    if (cx != null) {                       /* 跟着鼠标走，不挡表格和表头 */
      left = cx + 16;
      top = cy + 18;
      if (left + t.width > window.innerWidth - 8) left = cx - t.width - 16;
      if (top + t.height > window.innerHeight - 8) top = cy - t.height - 18;
    } else {                                /* 键盘 Tab：贴在格子上方，放不下就放下方 */
      var r = el.getBoundingClientRect();
      left = r.left + r.width / 2 - t.width / 2;
      top = r.top - t.height - 8;
      if (top < 8) top = r.bottom + 8;
    }
    left = Math.max(8, Math.min(left, window.innerWidth - t.width - 8));
    top = Math.max(8, Math.min(top, window.innerHeight - t.height - 8));
    tip.style.left = left + 'px';
    tip.style.top = top + 'px';
  }
  document.addEventListener('mouseover', function (e) {
    var el = e.target.closest ? e.target.closest('[data-tip]') : null;
    if (el) show(el, e.clientX, e.clientY); else hide();
  });
  document.addEventListener('focusin', function (e) {
    var el = e.target.closest ? e.target.closest('[data-tip]') : null;
    if (el) show(el, null, null);
  });
  document.addEventListener('focusout', hide);
  window.addEventListener('scroll', hide, { passive: true });
})();
</script>
</body>
</html>
"""

def _html_dom_cross(r):
    return ('<tr><td>%s<i class="en">%s</i></td><td>%s</td><td class="ct">%d</td>'
            '<td class="ct">%.0f%%</td><td class="ct">%.0f%%</td></tr>'
            % (r["cn"], esc(r["domain"]), SUB_BY_DOM[r["domain"]], r["n"], r["cover"] * 100,
               r["concept"] * 100))


CROSS = "".join(_html_dom_cross(r) for r in res)

repl = {"__TOKENS__": tokens_css, "__CROSS__": CROSS,
        "__NH3__": str(_n3), "__NHH__": str(_nh), "__N480__": str(_n480), "__NTAIL__": str(_ntail),
        "__NB1__": str(_n480), "__NB2__": str(_ntail), "__NH2__": str(_h2), "__NH3B__": str(_h3),
    "__NB2T__": str(_n2t),
        "__H1__": h1, "__TABS__": tabs, "__T0__": T0,
        "__SECS__": secs, "__JD__": str(len(res)), "__TD__": str(len(todo)),
        "__OURS__": str(N_MINE), "__OURSP__": str(N_MINE_P), "__OURSJ__": str(N_MINE_J),
        "__CON__": str(N_CON), "__CONP__": str(N_CON_P), "__CONJ__": str(N_CON_J),
        "__SUP__": str(N_SUP),
        "__USED__": str(N_USED), "__USEDP__": str(N_USED_P), "__USEDJ__": str(N_USED_J),
        "__UNUSED__": str(N_MINE - N_USED),
        "__TDF__": ("另有 %d 个领域待判，全判完才谈「我方完整度是多少」。" % len(todo) if todo
                    else "领域已全部判完（%d 个），两份账本就是当前口径。" % len(res))}
html = TPL
for k, v in repl.items():
    html = html.replace(k, v)
# D-772 补记五：这一页实际写出来的每个 Marble 英文名都得有中文，缺一条就停
_zh_names = set(unescape(x).strip() for x in re.findall(r'<td class="nm">([^<]+)', html))
print("条目中文核对：%d 个英文名，译名表 %d 条" % (len(_zh_names), MZ.audit(_zh_names)))
open(OUT_HTML, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）" % (OUT_HTML, len(html.encode("utf-8"))))
