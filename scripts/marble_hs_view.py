# -*- coding: utf-8 -*-
"""高中带：Marble 9–12 年级（14–18 岁，含预科）104 条 ↔ 我方高中数学（人教A版五册 113 节 214 条）。

为什么要单独做一张表：Marble 的高中段和 3–15 岁那 514 条不是同一个池子——
它按年级排出 104 条，我方的五册是 2019 课标教材，两边颗粒度、深浅都不同，
所以不并进 514 条那张覆盖率表，也不参与 1.22 那类换算率，只单列一带来比。

判定沿用四个状态，但「学前有」换成「初中已编」：
  has     我方高中教材有对应节（可一条对多条节）
  form    教材里有这个内容，但概念层是空的 —— 这是我方自己的洞
  junior  初中已编（Marble 9 年级这一带里，我们放在七–九年级做了，高中不复编）
  none    教材不列

判定来源两种，逐条可核：
  ① 判域点名：data/derived/marble_map_hs.json 每节的 why 里点到哪条 Marble 主题，
     就把那条主题记成 has，并回填领走它的节；
  ② 人工对位：判域没点到的 48 条（判域是「每节挑一条最像的」得出的，天然有漏），
     按教材实况人工补判，写在本文件的 MANUAL 里。

产物：data/derived/marble_coverage_hs.json（唯一权威表）
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TOPICS = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")
MAPHS = os.path.join(ROOT, "data", "derived", "marble_map_hs.json")
OUT = os.path.join(ROOT, "data", "derived", "marble_coverage_hs.json")

STATE_CN = {"has": "有", "form": "形有", "junior": "初中已编", "none": "无"}
STATE_ORDER = ("has", "form", "junior", "none")
DOMAIN_CN = {
    "Algebra": "代数",
    "Geometry": "几何",
    "Probability": "概率论",
    "Number Representation & Place Value": "数的表示与位值",
    "Data & Statistics": "数据与统计",
    "Mathematical Thinking": "数学思维",
}

# 人工对位：只写判域没点到的条目。值 = (状态, 最接近的节 key 列表)
MANUAL = {
    "Operations with Rational and Irrational Numbers": ("has", ["g1a:4.1"]),
    "Reasoning with Quantities and Units": ("junior", []),
    "Complex Solutions of Polynomial Equations": ("form", ["g1b:7.1", "g1b:7.2"]),
    "Arithmetic of Polynomials": ("junior", []),
    "Zeros, Factors and the Remainder Theorem": ("none", []),
    "Polynomial Identities": ("junior", []),
    "Rational Expressions and Their Operations": ("junior", []),
    "Solving Quadratic Equations": ("has", ["g1a:2.3"]),
    "Radical and Simple Rational Equations": ("junior", []),
    "Solving Linear Systems Algebraically": ("junior", []),
    "Linear and Quadratic Systems": ("junior", []),
    "Matrices and Linear Systems": ("none", []),
    "Rearranging Formulas": ("junior", []),
    "Reading the Structure of Expressions": ("form", ["g1a:5.5"]),
    "Equivalent Forms of Expressions": ("has", ["g1a:5.5", "g1a:2.1"]),
    "Comparing Functions in Different Representations": ("has", ["g1a:3.1"]),
    "Graphing Linear and Quadratic Functions": ("has", ["g1a:2.3"]),
    "Graphing Rational Functions": ("none", []),
    "Graphing Exponential and Logarithmic Functions": ("has", ["g1a:4.2", "g1a:4.4"]),
    "Interpreting Parameters of Exponential Functions": ("has", ["g1a:4.2", "g1a:4.5"]),
    "Combining and Composing Functions": ("form", ["g1a:3.2", "g2b:5.2.3"]),
    "Transformations of Function Graphs": ("has", ["g1a:5.6", "g1a:5.4"]),
    "Inverse Functions": ("form", ["g1a:4.2", "g1a:4.4"]),
    "Exponential Growth Compared with Polynomial Growth": ("has", ["g1a:4.5", "g1a:3.3"]),
    "Matrices and Their Operations": ("none", []),
    "Inverse Trigonometric Functions and Equations": ("none", []),
    "Limits and How to Estimate Them": ("none", []),
    "Continuity and the Intermediate Value Theorem": ("none", []),
    "Antiderivatives and Indefinite Integrals": ("none", []),
    "Accumulation and the Definite Integral": ("none", []),
    "The Fundamental Theorem of Calculus": ("none", []),
    "Areas and Volumes by Integration": ("none", []),
    "Average Value and Net Change": ("form", ["g2b:5.1.1"]),
    "Slope Fields and Separable Equations": ("none", []),
    "Exponential and Logistic Growth Models": ("form", ["g2b:5.3.1", "g2b:5.3.2"]),
    "Infinite Series and Convergence Tests": ("none", []),
    "Power Series and Taylor Polynomials": ("none", []),
    "Determinants and Linear Transformations": ("none", []),
    "Rigid Motions and Congruence": ("junior", []),
    "Formal Constructions and Inscribed Polygons": ("junior", []),
    "Similarity Transformations and the AA Criterion": ("junior", []),
    "Using Similarity Criteria": ("junior", []),
    "Circle Angle Relationships": ("junior", []),
    "Modelling with Geometry and Density": ("form", ["g1b:8.3"]),
    "Parametric Equations and Curves": ("none", []),
    "Polar Coordinates and Polar Curves": ("none", []),
    "Vector-Valued Functions and Motion in the Plane": ("form", ["g1b:6.4"]),
    "Expected Payoff and Fair Decisions": ("has", ["g2c:7.3.1"]),
}


def _load(p):
    return json.load(io.open(p, encoding="utf-8"))


def build():
    topics = [t for t in _load(TOPICS)["topics"] if t.get("subject") == "Mathematics"]
    mp = _load(MAPHS)
    secs = {}
    mine = {}
    for bid, b in mp["books"].items():
        for u in b["units"]:
            for s in u["sections"]:
                secs[s["key"]] = {"key": s["key"], "title": s["title"],
                                  "book": b.get("title") or bid, "no": s["no"],
                                  "goals": s.get("goals") or 0}
                d = mine.setdefault(s["domain"], {"sections": 0, "goals": 0})
                d["sections"] += 1
                d["goals"] += s.get("goals") or 0
    names = [t["name"] for t in topics]
    # 判域点名：从 marble_map_hs 里读 why
    by_why = {}
    for bid, b in mp["books"].items():
        for u in b["units"]:
            for s in u["sections"]:
                why = s.get("why") or ""
                for n in names:
                    if n.lower() in why.lower():
                        by_why.setdefault(n, []).append(s["key"])
    rows = []
    for t in topics:
        n = t["name"]
        if n in by_why:
            state, keys, basis = "has", by_why[n], "判域点名"
        elif n in MANUAL:
            state, keys = MANUAL[n]
            basis = "人工对位"
        else:
            state, keys, basis = "none", [], "未判"
        rows.append({
            "code": t["id"], "name": n, "domain": t["domain"],
            "domain_cn": DOMAIN_CN.get(t["domain"], t["domain"]),
            "type": t.get("type"), "centrality": t.get("centrality"),
            "age": [t.get("ageRangeStart"), t.get("ageRangeEnd")],
            "state": state, "basis": basis,
            "sections": [secs[k] for k in keys if k in secs],
            "keys": keys,
        })
    rows.sort(key=lambda r: (list(DOMAIN_CN).index(r["domain"])
                             if r["domain"] in DOMAIN_CN else 99,
                             STATE_ORDER.index(r["state"]), r["name"]))
    doms = []
    for dname, dcn in DOMAIN_CN.items():
        rs = [r for r in rows if r["domain"] == dname]
        if not rs:
            continue
        c = {s: sum(1 for r in rs if r["state"] == s) for s in STATE_ORDER}
        doms.append({"name": dname, "cn": dcn, "total": len(rs), "counts": c,
                     "rows": rs,
                     "mine_sections": mine.get(dname, {}).get("sections", 0),
                     "mine_goals": mine.get(dname, {}).get("goals", 0)})
    tot = {s: sum(1 for r in rows if r["state"] == s) for s in STATE_ORDER}
    return {
        "version": 1,
        "note": "Marble 9–12 年级（14–18 岁，含预科）104 条 ↔ 我方高中数学五册；"
                "四态 has/form/junior/none；不并进 514 条那张表、不参与换算率。",
        "band": {"label": "高中 · 9–12 年级 / 预科", "age": [14, 18], "total": len(rows)},
        "totals": tot,
        "mine": {"sections": sum(v["sections"] for v in mine.values()),
                 "goals": sum(v["goals"] for v in mine.values())},
        "domains": doms,
        "rows": rows,
    }


def write_json(data=None):
    data = data or build()
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return data


# ---------------------------------------------------------------- 渲染
CSS = """
<style>
.hsb{margin:26px 0 0}
.hsb .lead{margin:0 0 12px;font-size:12.8px;line-height:1.85;color:#5c5c64}
.hsb .lead b{color:#8a5a12}
.hsb table{width:100%;border-collapse:collapse;font-size:12.4px;line-height:1.55}
.hsb th,.hsb td{border-bottom:1px solid #e6e7eb;padding:7px 8px;text-align:left;vertical-align:top}
.hsb th{font-weight:600;color:#6a6f78;font-size:11.6px;background:#f7f8fa;white-space:nowrap}
.hsb td.ct,.hsb th.ct{text-align:center;white-space:nowrap}
.hsb td.num{font-variant-numeric:tabular-nums}
.hsb h3{margin:22px 0 8px;font-size:13.5px;color:#2f3138;font-weight:600}
.hsb h3 span{font-weight:400;color:#8f939c;font-size:11.8px;margin-left:8px}
.hsb .st{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;white-space:nowrap}
.hsb .st-has{background:#e8f0fa;color:#1e63b0}
.hsb .st-form{background:#fbf1e2;color:#b0741f}
.hsb .st-junior{background:#e7f3ee;color:#2f7d5f}
.hsb .st-none{background:#f2f3f5;color:#8a8d96}
.hsb .secs{color:#3c4657}
.hsb .secs i{color:#8f939c;font-style:normal;font-size:11.4px}
.hsb .basis{color:#9a9aa2;font-size:11.2px;white-space:nowrap}
.hsb .sum td.tot{font-weight:600}
</style>
"""


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("%", "&#37;"))


def _age(a):
    if not a or a[0] is None:
        return "—"
    return "%s–%s" % (a[0], a[1] if a[1] is not None else a[0])


def _secs_cell(r):
    if not r["sections"]:
        return "—"
    parts = []
    for s in r["sections"]:
        parts.append('<span class="secs">%s <i>%s %s</i></span>'
                     % (_esc(s["title"]), _esc(s["book"]), _esc(s["no"])))
    return "<br>".join(parts)


def summary_table(d):
    h = ['<table class="sum"><thead><tr><th>域</th><th class="ct">它（条）</th>'
         '<th class="ct">我（节）</th><th class="ct">我（条）</th>']
    for s in STATE_ORDER:
        h.append('<th class="ct">%s</th>' % STATE_CN[s])
    h.append('</tr></thead><tbody>')
    for dom in d["domains"]:
        c = dom["counts"]
        h.append('<tr><td>%s <i style="color:#8f939c;font-style:normal;font-size:11.4px">%s</i></td>'
                 '<td class="ct num">%d</td><td class="ct num">%d</td><td class="ct num">%d</td>'
                 % (_esc(dom["cn"]), _esc(dom["name"]), dom["total"],
                    dom["mine_sections"], dom["mine_goals"]))
        for s in STATE_ORDER:
            h.append('<td class="ct num">%d</td>' % c[s])
        h.append('</tr>')
    t = d["totals"]
    h.append('<tr class="tot"><td class="tot">合计</td><td class="ct num">%d</td>'
             '<td class="ct num">%d</td><td class="ct num">%d</td>'
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"]))
    for s in STATE_ORDER:
        h.append('<td class="ct num">%d</td>' % t[s])
    h.append('</tr></tbody></table>')
    return "".join(h)


def rows_table(rows):
    h = ['<table><thead><tr><th>Marble 条目</th><th class="ct">年龄</th>'
         '<th class="ct">判定</th><th>我方最近的节</th><th class="ct">来源</th>'
         '</tr></thead><tbody>']
    for r in rows:
        h.append('<tr><td>%s</td><td class="ct num">%s</td>'
                 '<td class="ct"><span class="st st-%s">%s</span></td>'
                 '<td>%s</td><td class="basis">%s</td></tr>'
                 % (_esc(r["name"]), _age(r["age"]), r["state"], STATE_CN[r["state"]],
                    _secs_cell(r), _esc(r["basis"])))
    h.append('</tbody></table>')
    return "".join(h)


def section(d, mode="tab", lead=None):
    """mode=tab：给 marble-cover.html 用的隐藏区块（配 tab 按钮）；mode=direct：给课标对位页用的常显区块。"""
    hidden = ' hidden' if mode == "tab" else ''
    h = ['<section id="hs" class="hsb dom"%s>' % hidden, CSS]
    h.append('<h2>高中 · 9–12 年级 / 预科<span class="n">它 %d 条 · 我 %d 节 %d 条</span></h2>'
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"]))
    if lead:
        h.append('<p class="lead">%s</p>' % lead)
    else:
        h.append('<p class="lead">这一带拿 Marble 的 <b>%d 条</b>（14–18 岁，9–12 年级含预科）逐条问我方'
                 '<b>高中数学五册</b>（人教A版 2019，113 节 214 条）。它<b>不并进上面的 514 条</b>——'
                 '两带年龄、颗粒度都不同，也不参与 1.22 那类换算率，只单列。</p>' % d["band"]["total"])
    h.append('<p class="lead">判定四态同上面的口径，只把「学前有」换成 <b>初中已编</b>：'
             'Marble 的 9 年级在我们是初三，那部分内容七–九年级已经编过，高中不复编——'
             '这不算缺口，但也不算高中教材的活，所以单列一态，不混进「有」里去凑覆盖率。</p>')
    h.append(summary_table(d))
    h.append('<p class="lead">逐条：<b>有</b>＝我方高中教材有对应节；<b>形有</b>＝教材里有、概念层空；'
             '「来源」列写这条的判定怎么来的——<b>判域点名</b>是 <code>marble_map_hs.json</code> 里'
             '某节的 why 点了它的名，<b>人工对位</b>是判域没点到、按教材实况补判的。</p>')
    for dom in d["domains"]:
        c = dom["counts"]
        h.append('<h3>%s<span>它 %d · 我 %d 节 %d 条 · 有 %d／形有 %d／初中已编 %d／无 %d</span></h3>'
                 % (_esc(dom["cn"]), dom["total"], dom["mine_sections"], dom["mine_goals"],
                    c["has"], c["form"], c["junior"], c["none"]))
        h.append(rows_table(dom["rows"]))
    h.append('</section>')
    return "".join(h)


def tab_button(d):
    return ('<button class="tab" data-t="hs">高中 9–12 年级 / 预科'
            '<i>14–18 岁</i><span>%d</span></button>' % d["band"]["total"])


def md_section(d):
    L = []
    t = d["totals"]
    L.append("\n## 高中带 · 9–12 年级 / 预科（Marble %d 条）\n" % d["band"]["total"])
    L.append("Marble 的高中段（14–18 岁，9–12 年级含预科）单列一带，不与上面 514 条合并，"
             "也不参与 1.22 那类换算率。四态里「学前有」换成 **初中已编**"
             "（Marble 9 年级＝我方初三，七–九年级已编、高中不复编）。\n")
    L.append("| 域 | 它（条） | 我（节） | 我（条） | 有 | 形有 | 初中已编 | 无 |")
    L.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for dom in d["domains"]:
        c = dom["counts"]
        L.append("| %s（%s） | %d | %d | %d | %d | %d | %d | %d |"
                 % (dom["cn"], dom["name"], dom["total"], dom["mine_sections"],
                    dom["mine_goals"], c["has"], c["form"], c["junior"], c["none"]))
    L.append("| **合计** | %d | %d | %d | %d | %d | %d | %d |"
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"],
                t["has"], t["form"], t["junior"], t["none"]))
    L.append("\n判定来源：**判域点名**（`marble_map_hs.json` 某节 why 点到它）与 "
             "**人工对位**（判域未点到、按教材实况补判）。逐条判定表 "
             "`data/derived/marble_coverage_hs.json`，生成脚本 `scripts/marble_hs_view.py`。\n")
    return "\n".join(L)


if __name__ == "__main__":
    d = write_json()
    print("高中带 %d 条 → %s" % (len(d["rows"]), OUT))
    print("四态：", d["totals"])
    for dom in d["domains"]:
        print("  %-28s 它 %2d | 我 %2d 节 %3d 条 | 有 %2d 形有 %2d 初中 %2d 无 %2d"
              % (dom["cn"], dom["total"], dom["mine_sections"], dom["mine_goals"],
                 dom["counts"]["has"], dom["counts"]["form"],
                 dom["counts"]["junior"], dom["counts"]["none"]))
