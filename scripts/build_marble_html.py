# -*- coding: utf-8 -*-
"""把 marble_scopes.py 的五块对照画成一页：output/web/marble.html。

D-232：四块是 数学 / 科学 / 历史 / 语文（D-239 加第五块 英语）——每块自己的 Marble 分母、自己的换算率，
判定阈值共用一条，所以四块的「缺 / 更细」可以互相读。
数学不再切学段（D-227 那版切成两块，同一领域在两块里会得出相反结论）。
语文对的是 Marble English：两边都是母语课程，切的是同一种东西。

复用首页那份节页皮 web/templates/guide.css（冷纸 #f6f6f8 + 蓝 #0b63b6），
页面自己的规则写在它后面覆盖；双击即用、不联网。

D-718：本页从暖纸 tokens.css 换到首页皮。两页原本是两套视觉体系
（首页冷纸白卡小圆角、本页暖纸大圆角胶囊签），换完只剩一套。
只换皮不碰数据与判定——五块的口径、换算率、徽章阈值一字未动。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import marble_scopes as S  # noqa: E402

GUIDE_CSS_PATH = os.path.join(ROOT, "web", "templates", "guide.css")
OUT = os.path.join(ROOT, "output", "web", "marble.html")

W = 1120
LAB_W = 252
BAR_X = 258
BAR_W = 452
BADGE_X = 760
BADGE_W = 96
ROW_H = 58
LEAF_H = 64         # D-724：带子集灰字的子分支行（块带 / 分支带高度见 _row_h）
TOP = 22

M_LIGHT = "#bfe0f4"   # 它那条：浅蓝，取首页 --blue-tag
M_DARK = "#0b63b6"    # 我那条：首页主蓝
INK = "#1b1b1f"       # 首页正文墨色
SUB = "#4a4a52"       # 首页次级墨色
LINE = "#e4e5e9"       # 首页分隔线


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def tip(txt):
    """悬停解读的公共出口（D-768）：样式与脚本在 TPL 里，这里只挂属性。"""
    return ' data-tip="%s"' % (txt or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


# 判定词表：徽章只印「缺 +12」这种缩写，气泡补算式与这句人话
VMEAN = {
    "它细得多": "它把这一块拆得比我们细得多（偏离 ≥ +25%）——同一片内容它切成更多小条目，看的是切分粒度，不是它教得多。",
    "它略细": "它略细（偏离 +8%~+25%）：粒度差一点，不补内容，可借它的切法检查我方条目过粗的地方。",
    "相当": "两侧折算后相当（偏离 −8%~+8%）：这一格可以当作一一对上。",
    "我略细": "我方略细（偏离 −8%~−25%）：同一片内容我们切得更细，条目更多。",
    "我细得多": "我方细得多（偏离 ≤ −25%）：我们把它的一格拆成了好几格（教材目录本来就更碎）。",
    "只有它有": "我方 0 条：它这一格我们教材完全没有对应内容——是真缺口还是超纲，要看课标有没有要求。",
    "只有我有": "它 0 条：它没有单列这一格，我们教材有——多为本土编排（如位置与方向）。",
    "同名异实": "两侧名字像、内容不是一回事：名字对上不等于条目对上，按「同名异实」记，不硬凑。",
}


def _badge_tip(r, txt, v):
    """徽章气泡：先算式、再这枚徽章在说什么、最后差在哪。数字一律现算，不写死。"""
    mar, our = r["mar"], r["our"]
    head = "这一行：它 %d 条 · 我 %d 条。" % (mar, our)
    if r.get("fill"):
        return (head + "\n徽章「%s」＝它这一层没有单列的域（Marble 原表里没这一格），"
                "而我们教材确实有这 %d 条内容，所以只标补位，不给「缺 / 更细」判定。" % (txt, our))
    if "gran" in r:
        return (head + "\n徽章「%s」＝两侧只是条数比，不判缺：它一条＝一个能力点，我一条＝一个单元目标，"
                "两个单位不同，相减没有意义。真判定在逐条迁移的三类（可迁移 / 需改造 / 不适用）。" % txt)
    want, dev = r.get("want"), r.get("dev")
    body = head
    if want and our and dev is not None:
        body += ("\n换算率 %.2f ＝ 它的条数 ÷ 我方的条数（同义：我方 %d 条按它的粒度折算应有 %.1f 条）。"
                 "它实际 %d 条，相差 %+d 条，偏离 %+.0f%%。"
                 % (want / float(our), our, want, mar, int(round(mar - want)), dev * 100))
    if mar == 0 and our == 0:
        body += "\n两侧都是 0 条：它这一层没有这个格、我们教材也没有，这一行只是占位。"
    elif our == 0:
        body += "\n我方 0 条，没有换算可比。"
    elif mar == 0:
        body += "\n它 0 条，没有换算可比。"
    else:
        body += "\n它 %d 条对我 %d 条，换算率 %.2f。" % (mar, our, (mar / float(our)) if our else 0)
    body += "\n徽章「%s」＝" % txt
    body += VMEAN.get(v, "两侧按同一把尺子折算后的判定。")
    if v in ("它细得多", "它略细") and want:
        body += ("\n这不是「我们少了 %d 条内容」：它 %d 条里多数是它把一条拆成多条，"
                 "真缺口要去课标页看 need。" % (int(round(mar - want)), mar))
    return body


def _rate_tip(s):
    """「粒度换算率」那枚胶囊的气泡：整块最容易被当成成绩单的数字。"""
    return ("粒度换算率 %.2f ＝ 它的 %d 条 ÷ 我方的 %d 条。"
            "它不是分数、也不是覆盖率：>1 说明同一片内容它切得比我方细（它的「一条」比我方小），"
            "<1 说明我方更细。它只说明两侧条目的单位差多少，用来把两边折算到同一把尺子上，然后才谈「缺 / 更细」。"
            % (s["rate"], s["n_mar"], s["n_our"]))




def wrap_name(name, limit=26):
    """长 domain 名按 ' & ' 折成两行——SVG 没有自动换行。"""
    if len(name) <= limit or " & " not in name:
        return [name]
    head, tail = name.split(" & ", 1)
    return [head, "& " + tail]


def ticks(rows):
    """刻度步长按两侧最大条数取整（60 上限那版是给小学那块的，别的块不能照抄）。"""
    mx = max(max(r["mar"] for r in rows), max(r["our"] for r in rows)) or 1
    for step in (5, 10, 20, 25, 50, 100):
        if mx / float(step) <= 6:
            return step
    return 100


def _en_lines(r):
    """英文名折行：SVG 不会自动换行，名字长了会钻到条下面（压住它的正是后画的深蓝条）。"""
    en = r.get("en") or ""
    if not en:
        return [""]
    tx = 36 if r.get("ind") else 18
    room = (LAB_W - tx - 4) / 6.4          # 12.5px 下大约能放几个字符
    if len(en) <= room:
        return [en]
    if " & " in en:
        head, tail = en.split(" & ", 1)
        return [head, "& " + tail]
    words, acc = en.split(" "), ""
    for i, w in enumerate(words):
        if acc and len(acc) + len(w) > len(en) / 2.0:
            return [acc.strip(), " ".join(words[i:])]
        acc += w + " "
    return [en]


def _row_h(r):
    """每行高度：块带 46、分支带 36、子分支带 34、结构位小字 32、带子集的 64、普通行 58。"""
    k = r.get("kind", "leaf")
    if k in ("block", "sub", "mid", "grey"):
        return {"block": 46, "sub": 36, "mid": 34, "grey": 32}[k]
    if r.get("themes") or r.get("dom"):
        return LEAF_H + 16 * (len(_en_lines(r)) - 1 if r.get("zh") else 0)
    return ROW_H


def chart(rows):
    """一张双条图。左 = Marble，右 = 我方；斜纹那段 = 活动页补录（只有小学那块有）。

    D-724：数学那块的分类补了两级——三大块（块带）与分支（分支带）都只做小计、不画条，
    父级条数是孩子相加，画成条会跟子行混读；本学段没有内容的分支压成一行结构位小字；
    子分支行下面再挂一行灰字列我方子集（人教主题），子集条数相加就等于该行「我」。
    """
    # 刻度必须按两侧最大取，不能只看 Marble 侧：
    # 科学那块物质与材料 82 条 > Marble 最大 59，只按 59 定标尺，我方那条会冲出图外压住徽章
    leaf = [r for r in rows if r.get("kind", "leaf") == "leaf"]
    mx = max(max(r["mar"] for r in leaf), max(r["our"] for r in leaf)) or 1
    unit = BAR_W / float(mx)
    h = TOP + sum(_row_h(r) for r in rows) + 46
    out = []
    A = out.append
    A('<defs><pattern id="hsup" width="8" height="8" patternUnits="userSpaceOnUse" '
      'patternTransform="rotate(45)">'
      '<line x1="0" y1="0" x2="0" y2="8" stroke="#f6f6f8" stroke-width="2.4" opacity=".75"/>'
      '</pattern></defs>')
    y = TOP
    prev = None
    for r in rows:
        k = r.get("kind", "leaf")
        if k in ("block", "sub", "mid"):
            tall = {"block": 46, "sub": 36, "mid": 34}[k]
            fill = "#e7e9ef" if k == "block" else ("#f1f2f5" if k == "sub" else "#f7f8fa")
            A('<rect x="0" y="%d" width="%d" height="%d" rx="4" fill="%s"/>'
              % (y + 4, W, tall - 12, fill))
            if k == "mid":
                # 第三层：子分支带（算术 / 欧几里得几何），只做小计，孩子是域行
                A('<text x="42" y="%d" font-size="12.5" font-weight="600" fill="#4a4a52">'
                  '%s · %s · %d 个域</text>'
                  % (y + 22, esc(r["cn"]), esc(r["en"]), r["n"]))
                A('<text x="%d" y="%d" text-anchor="end" font-size="11.5" fill="#6a6a72">'
                  '它 %d 条 · 我 %d 条</text>' % (W - 12, y + 22, r["mar"], r["our"]))
                y += tall
                prev = k
                continue
            if k == "block":
                A('<text x="12" y="%d" font-size="13.5" font-weight="700" fill="%s">'
                  '%s · %s</text>' % (y + 26, INK, esc(r["cn"]), esc(r["en"])))
                A('<text x="%d" y="%d" text-anchor="end" font-size="12" fill="#6a6a72">'
                  '它 %d 条 · 我 %d 条</text>' % (W - 12, y + 26, r["mar"], r["our"]))
            else:
                A('<text x="26" y="%d" font-size="12.5" font-weight="600" fill="%s">'
                  '%s · %s · %d 个子分支</text>'
                  % (y + 24, "#4a4a52", esc(r["cn"]), esc(r["en"]), r["n"]))
                A('<text x="%d" y="%d" text-anchor="end" font-size="11.5" fill="#6a6a72">'
                  '它 %d 条 · 我 %d 条</text>' % (W - 12, y + 24, r["mar"], r["our"]))
            y += tall
            prev = k
            continue
        if k == "grey":
            A('<text x="26" y="%d" font-size="11.5" fill="#8a8a92">%s</text>'
              % (y + 20, esc(r.get("text", ""))))
            y += _row_h(r)
            prev = "grey"
            continue
        tx = 36 if r.get("ind") else (18 if r.get("child") or r.get("zh") else 0)
        ml = r["mar"] * unit
        ol = r["our"] * unit
        if r.get("zh"):
            # 数学那块：子分支是「我们的名字」，中文在前，英文跟着
            A('<text x="%d" y="%d" font-size="13.5" font-weight="600" fill="%s">%s%s</text>'
              % (tx, y + 15, INK, esc(r["cn"]),
                 "（补位）" if r.get("fill") else ""))
            for i, ln in enumerate(_en_lines(r)):
                A('<text x="%d" y="%d" font-size="12.5" fill="%s">%s</text>'
                  % (tx, y + 33 + 16 * i, SUB, esc(ln)))
        else:
            nm = wrap_name(r["domain"])
            sub = r["cn"] + ("（补录 %d）" % r["sup"] if r["sup"] else "")
            if len(nm) == 1:
                A('<text x="%d" y="%d" font-size="13.5" font-weight="600" fill="%s">%s</text>'
                  % (tx, y + 14, INK, esc(nm[0])))
                A('<text x="%d" y="%d" font-size="12.5" fill="%s">%s</text>'
                  % (tx, y + 32, SUB, esc(sub)))
            else:
                A('<text x="%d" y="%d" font-size="12.5" font-weight="600" fill="%s">%s</text>'
                  % (tx, y + 11, INK, esc(nm[0])))
                A('<text x="%d" y="%d" font-size="12.5" font-weight="600" fill="%s">%s</text>'
                  % (tx, y + 26, INK, esc(nm[1])))
                A('<text x="%d" y="%d" font-size="12.5" fill="%s">%s</text>'
                  % (tx, y + 43, SUB, esc(sub)))
        A('<rect x="%d" y="%d" width="%.1f" height="11" rx="3" fill="%s"/>'
          % (BAR_X, y + 8, max(ml, 2), M_LIGHT))
        if r["our"]:
            o_in = (r["our"] - r["sup"]) * unit
            o_sup = r["sup"] * unit
            A('<rect x="%d" y="%d" width="%.1f" height="11" rx="3" fill="%s"/>'
              % (BAR_X, y + 23, max(ol, 2), M_DARK))
            if r["sup"]:
                A('<rect x="%.1f" y="%d" width="%.1f" height="11" rx="3" fill="url(#hsup)"/>'
                  % (BAR_X + o_in, y + 23, max(o_sup, 2)))
                A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#f6f6f8" stroke-width="1.5"/>'
                  % (BAR_X + o_in, y + 23, BAR_X + o_in, y + 34))
        A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
          % (BAR_X + ml + 6, y + 17, "#9a9aa2", r["mar"]))
        if r["our"]:
            A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
              % (BAR_X + ol + 6, y + 32, "#0a4f92", r["our"]))
        v = r["verdict"] if "verdict" in r else None
        if r.get("fill"):
            # 补位行：它没有对口域，只写「我方几条」，不给缺/细判定
            bg, bd, fg = "#eaf4fb", "#bfe0f4", "#0a4f92"
            txt = "补位 %d 条" % r["our"]
        elif "gran" in r:
            # 英语块专用：只给两侧条数比，不出「缺」。它一条 = 一个能力点，我一条 = 一个单元目标，
            # 125 : 2 读成「缺 123 条」会变成假缺口——真判定在逐条迁移三类里。
            bg, bd, fg = "#fafbfc", "#e4e5e9", "#8a8a92"
            txt = ("%d : %d" % (r["mar"], r["our"])) if r["our"] else "仅它有"
        elif v in ("它细得多", "它略细"):
            bg, bd, fg = "#fdf8ee", "#e3c489", "#8a5a12"
            txt = "缺 %+d" % round(r["gap"])
        elif v in ("我细得多", "我略细"):
            bg, bd, fg = "#eaf4fb", "#bfe0f4", "#0a4f92"
            txt = "更细 %d" % round(-r["gap"])
        elif v == "相当":
            bg, bd, fg = "#fafbfc", "#e4e5e9", "#8a8a92"
            txt = "相当"
        elif v == "只有我有":
            bg, bd, fg = "#eaf4fb", "#bfe0f4", "#0a4f92"
            txt = "只有我有"
        elif v == "同名异实":
            bg, bd, fg = "#fafbfc", "#e4e5e9", "#8a8a92"
            txt = "同名异实"
        else:
            bg, bd, fg = "#fdf8ee", "#e3c489", "#8a5a12"
            txt = "只有它有"
        A('<g class="bdg"%s>' % tip(_badge_tip(r, txt, v)))
        A('<rect x="%d" y="%d" width="%d" height="22" rx="11" fill="%s" stroke="%s"/>'
          % (BADGE_X, y + 6, BADGE_W, bg, bd))
        A('<text x="%d" y="%d" text-anchor="middle" font-size="11.5" fill="%s">%s</text>'
          % (BADGE_X + BADGE_W / 2, y + 21, fg, txt))
        A('</g>')
        if r.get("themes") or r.get("dom"):
            # 子集灰字：我这一行 = 下面这些教材主题相加，所以只列数、不画条；
            # 单域的子分支行（初等代数 / 概率论 …）先把它的域名摆出来，读者才知道它对的是哪一格
            parts = " · ".join("%s %d%s" % (t["cn"], t["n"],
                                            "（补 %d）" % t["sup"] if t["sup"] else "")
                               for t in (r.get("themes") or []))
            txt = ("它 %s %d 条；" % (r["dom"], r["mar"]) if r.get("dom") else "")
            txt += ("我 %d 条 = %s" % (r["our"], parts)) if parts else "我 0 条"
            A('<text x="%d" y="%d" font-size="11.5" fill="#8f939c">%s</text>'
              % (tx, y + 52 + 16 * (len(_en_lines(r)) - 1 if r.get("zh") else 0), esc(txt)))
        if prev == "leaf":
            A('<line x1="0" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
              % (y - 6, W, y - 6, LINE))
        y += _row_h(r)
        prev = "leaf"
    ay = y - 6
    A('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
      % (BAR_X, ay, BAR_X + BAR_W, ay, LINE))
    st = ticks(leaf)
    t = 0
    while t * unit <= BAR_W:
        x = BAR_X + t * unit
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e4e5e9"/>' % (x, ay, x, ay + 5))
        A('<text x="%.1f" y="%d" text-anchor="middle" font-size="11" fill="#9a9aa2">%d</text>'
          % (x, ay + 19, t))
        t += st
    return h, "\n".join(out)


def note(title, body):
    return ('    <div class="note"><b>%s</b><span>%s</span></div>' % (title, body))


def chn_author_tail(domain_cn, word):
    """语文块里补一句「已有作者条目待接入」。D-705 的 60 条来自课外专项讲义，单独计 n_author，
    不并入本页的 our；这里只做提示，条目数与判定表都从 chn_skill_framework.json 现读，不硬编码。"""
    import json
    p = os.path.join(ROOT, "data", "derived", "chn", "chn_skill_framework.json")
    if not os.path.exists(p):
        return ""
    try:
        n = (json.load(open(p, encoding="utf-8")).get("meta") or {}).get("by_domain_author", {}).get(domain_cn, 0)
    except Exception:
        return ""
    if not n:
        return ""
    return ("<br><br>另：课外专项讲义里已备 <b>%d 条</b>可接入的%s条目（标 <code>src=author</code>，"
            "带讲义文件与页，见 <code>data/derived/chn/chn_skill_framework.json</code> 的 <code>authored</code>），"
            "<b>本轮不计入本格</b>——它是我们补的，不是教材本来有的。" % (n, word))


# ---------------- 各块自己的文案 ----------------
def panel_math(s):
    import collections
    import json
    import build_marble_compare as M
    import math_taxonomy as MT
    import unit_theme as UT
    n_dec = sum(1 for c in json.load(open(M.CONCEPTS, encoding="utf-8"))["concepts"]
                if c["subject"] == "math" and c["type"] in ("concept", "skill")
                and not c["book_id"].endswith("-hn")
                and UT.UNIT_THEME.get(c["unit_id"]) == "小数")
    # Marble 侧同名域的年龄带分布：用来解释「它这块细不细」而不是空口说
    def _band(d, lo, hi):
        return sum(1 for x in M.mall if x["domain"] == d
                   and x["ageRangeStart"] >= lo and x["ageRangeEnd"] <= hi)
    n_geo_pri, n_geo_jun = _band("Geometry", 5, 13), _band("Geometry", 11, 15)
    # 学段覆盖：Marble 数学到几岁、我们这条线到几岁——页面上要能自证，不能只靠口头。
    # n_pre6 是「整条落在 6 岁前」（end<6），n_pre6_start 是「从 6 岁前起编」（start<6）。
    # 两个数差很远（0 对 67），页面上必须分开说，否则同一句话两种读法、和覆盖率页的
    # 「3–6 岁 · 6 岁前」那些行对不上（D-729 修）。
    n_ge16 = sum(1 for x in M.mall if x["ageRangeEnd"] >= 16)
    n_pre6 = sum(1 for x in M.mall if x["ageRangeEnd"] < 6)
    n_pre6_start = sum(1 for x in M.mall if x["ageRangeStart"] < 6)
    hi_mar = max(x["ageRangeEnd"] for x in M.mall)
    lo_mar = min(x["ageRangeStart"] for x in M.mall)
    # 高中扩展（data/marble_hs/topics_hs.json）：9–12 年级数学，D-759 大学预科细条目并入后 169 条。它不在 topics.json 的
    # 514 条里，本面板的图表也只画 514 条，所以这里只取「几个域、多大年龄、共几条」用于说明，
    # 绝不并进 s["n_mar"]，否则条数、换算率、图上的行全会跟着动（并入是高中线单独一轮的事）。
    hs = json.load(open(os.path.join(ROOT, "data", "marble_hs", "topics_hs.json"),
                        encoding="utf-8"))["topics"]
    n_hs = len(hs)
    hs_lo = min(x["ageRangeStart"] for x in hs)
    hs_hi = max(x["ageRangeEnd"] for x in hs)
    n_hs_dom = len({x["domain"] for x in hs})
    rows = {r["domain"]: r for r in s["rows"]}
    geo, mea, frac = rows["Geometry"], rows["Measurement"], rows["Fractions"]
    mdiv, cnt = rows["Multiplication & Division"], rows["Counting & Cardinality"]
    n_struct = (sum(len(b.get("empty") or []) for b in MT.BLOCKS)
                + sum(len(br.get("empty") or [])
                      for b in MT.BLOCKS for br in b.get("branches", [])))
    n_leaf = len([r for r in s["tree"] if r.get("kind") == "leaf"])
    # 高中带（D-737）：它侧 104 条按域、我侧 214 条按节判出来的域，两边都摊在同一张表上。
    # 判域表是 data/derived/marble_map_hs.json（按节判，一章跨域的情形在那一层就分好了）。
    hs_of_dom = collections.Counter(x["domain"] for x in hs)
    hs_map = json.load(open(os.path.join(ROOT, "data", "derived", "marble_map_hs.json"),
                            encoding="utf-8"))
    our_by_dom = collections.Counter()
    n_hs_sec = 0
    for _b in hs_map["books"].values():
        for _u in _b["units"]:
            for _s in _u["sections"]:
                n_hs_sec += 1
                our_by_dom[_s["domain"]] += _s.get("goals") or 0
    n_hs_our = sum(our_by_dom.values())
    n_hs_books = len(hs_map["books"])
    n_hs_units = sum(len(b["units"]) for b in hs_map["books"].values())
    hs_rows = []
    for d, nn in hs_of_dom.most_common():
        hs_rows.append((d, nn, our_by_dom.get(d, 0)))
    # 高中带的域中文名：Marble 的 Number 在高中指的是「数系与运算」（复数、根式），
    # 不能沿用 K-9 那张表里的「数的表示与位值」，否则读者会以为是位值那一块。
    HS_CN = {"Number": "数系与运算"}
    hs_tbl = "".join(
        '<tr><td class="d">%s <i>%s</i></td><td%s>%d</td><td%s>%d</td></tr>'
        % (HS_CN.get(d) or M.DOMAIN_CN.get(d, d), d,
           tip("「它」＝ Marble 在 %s 域、②G9＋③ 带里的条目数 %d 条"
               "（起点 14 岁起，含 ② 里的 G9 那一年；Marble 原表 topics.json 按起点归段）。" % (d, nn)), nn,
           tip("「我」＝ 我方人教 A 版 5 册（必修 ＋ 选择性必修）在 %s 域的内容条数 %d 条，"
               "来自 concepts 层，不是教材页数。" % (d, o)), o)
        for d, nn, o in hs_rows)
    hs_band = ('<table class="hstb"><thead><tr>'
               '<th%s>②G9＋③ 带 · 域</th><th%s>它</th><th%s>我</th></tr></thead>'
               '<tbody>%s<tr class="sum"><td>合计</td><td>%d</td><td>%d</td></tr></tbody></table>'
               % (tip("②G9＋③ 带 ＝ ② G7–G9 里起点 14 岁（G9）那一年 ＋ ③ G10–G12 / AP 整段，合起来 14–18 岁。"
                      "这一带单列成这张窄表，不并进上面的图与换算率——同一把尺子不能同时量两个年龄带。"),
                  tip("「它」＝ Marble 在这一带、这个域里的条目数。逐条按起点年龄归段：G9 那 22 条算 ②，15–18 岁那 147 条算 ③。"),
                  tip("「我」＝ 我方在这一带、这个域的内容条数（人教 A 版 5 册：必修两册 ＋ 选择性必修三册）。"),
                  hs_tbl, len(hs), n_hs_our))
    lede = (
        "这一块不再切学段（小学 / 七–九年级）。同一套 taxonomy、同一个科目，切两段只是换年龄带，"
        "同一个领域在小学段说「它细」、在七–九年级段说「我细」——那是尺子被截成两段，不是两个结论。"
        "Marble 数学原表 <b>%d 条</b>（3–15 岁；按 6＋3＋3 归段，480 条在 ① PreK–G6、34 条在 ② G7–G9），另有 <b>②G9＋③ 段 %d 条</b>（14–18 岁；按起点归段，起点 14 岁（G9）的 22 条在 ② G7–G9、15–18 岁的 147 条在 ③ G10–G12 / AP）"
        "——下面凡写<b>「②G9＋③」</b>就是 ② 里的 G9 那一年 ＋ ③ 整段；这一块单列成下面<b>②G9＋③ 带</b>那张小表，不并进上面的图与换算率。我们人教 %d 册 %d 个单元切出 <b>%d 条</b>"
        "（小学 %d 条 / 七–九年级 %d 条，其中活动页补录 %d 条），换算率 <b>%.2f</b>；"
        "人教 A 版另有 %d 册 %d 章 %d 节切出 <b>%d 条</b>（15–18 岁）。"
        "两张原表都只有<b>一层</b>：它 %d 个平级 domain、我们 %d 个主题，中间没有父级——"
        "所以加减、乘除、分数会跟几何、代数并排成六格，看着像六个平级学科。"
        "本页在那层上面补了两级：<b>%d 个块</b>（基础与逻辑 / 纯数学 / 应用与交叉）→"
        "<b>%d 个分支</b>（代数学 / 几何学与拓扑学 / 分析学 / 离散数学 …）→"
        "<b>%d 个子分支</b>（算术 / 数论 / 初等代数 / 线性代数 / 几何 / 解析几何 / 微积分 / 微分方程 /"
        " 组合数学 / 概率论 / 数理统计 / 数学思维与推理）。"
        "子分支里有多个域的（算术 6 格、几何 2 格）再展开成<b>域行</b>，一个域一行、各自两条；"
        "一至九年级这 18 册确实没有内容的 <b>%d 个结构位</b>（拓扑学、微分几何、代数几何 …）压成一行小字，不占条数。"
        % (s["n_mar"], n_hs, s["n_books"], s["n_units"], s["n_our"], s["n_pri"], s["n_jun"],
           s["n_sup"], s["rate"], n_hs_books, n_hs_units, n_hs_sec, n_hs_our,
           len(rows), 23,
           len(MT.BLOCKS),
           sum(len(b.get("branches") or []) for b in MT.BLOCKS),
           len(list(MT.iter_subs())), n_struct))
    notes = "\n".join([
        note("加减、乘除为什么不再各占一行",
             "Marble 把「数与运算」这一族切成六格<b>平级</b>域：数数与基数 %d、数的表示与位值 %d、"
             "加减 %d、乘除 %d、分数 %d、比与比例 %d——六格并排，像六个平级学科，其实是同一条线。"
             "本页把它们收进一条子分支带「算术 %d / %d」，六格在带下各自留行、各自两条，"
             "判定仍用原来那条阈值。唯一的改动在乘除那一格：它从 %d 条变成 %d 条，"
             "因为「因数与倍数」那 3 条挪去了数论补位（见下面第 3 条）。"
             % (cnt["mar"], rows["Number Representation & Place Value"]["mar"],
                rows["Addition & Subtraction"]["mar"], mdiv["mar"], frac["mar"],
                rows["Ratio & Proportion"]["mar"], 234, 125, mdiv["our"] + 3, mdiv["our"])),
        note("算术那 125 条是怎么加出来的",
             "数的认识 37 + 加减法 14 + 乘除法 23 + 分数 22 + 小数 16 + 比和比例 8 + 百分数 5 = 125。"
             "按 Marble 的口径，小数并进<b>分数</b>那一格（59 对我 38），百分数并进<b>比与比例</b>"
             "（18 对我 13）——所以带下六行的「我」不是六个教材主题，而是七个小主题按 Marble 的口径合过之后的样子；"
             "灰字就是每行的账，相加正好等于该行与带上的数。"),
        note("两行「补位」是什么意思",
             "数论 %d 条、解析几何 %d 条，都是<b>它没有单列域</b>、而教材确实有内容的地方："
             "因数与倍数（质数合数、公因数公倍数）原算在乘除里，位置与方向（数对、方向与距离、"
             "平面直角坐标系）原算在几何里。补齐父级时把它们各自归位，代价是那两格跟着变："
             "乘除 %d→%d 条、几何 %d→%d 条，判定相应变动——这两行因此只写「补位几条」，"
             "不给「缺 / 更细」的徽章。"
             % (3, 6, mdiv["our"] + 3, mdiv["our"], geo["our"] + 6, geo["our"])),
        note("结构位小字：%d 个本学段没内容的分支" % n_struct,
             "线性代数、抽象代数、微分几何、代数几何、拓扑学、微积分、实分析与复分析、微分方程、"
             "泛函分析、调和分析、组合数学、图论、运筹学与最优化、计算数学与数值分析、博弈论、"
             "信息论与密码学、金融数学与精算学、数理逻辑、集合论、范畴论——人教 18 册只到九年级，"
             "这些确实还没有。列它们的用处是：这张图是<b>完整的一棵树</b>，不是只画有数的那几枝；"
             "将来开 G9–12 与大学先修册，就照这些位置往里填。"),
        note("数学思维那一格是过程，不是内容",
             "它 %d 条 / 我 %d 条，两边都不是「一块知识」：它是写过程、选策略、找规律。"
             "我这里的 %d 条其实是运算律与四则混合运算——严格说属算术。本页按 Marble 的合并方式"
             "把它单列成子分支；若把它并进算术，算术会变成 %d 条。"
             % (rows["Mathematical Thinking"]["mar"], rows["Mathematical Thinking"]["our"],
                rows["Mathematical Thinking"]["our"], 125 + rows["Mathematical Thinking"]["our"])),
        note("分数这一行取决于小数放哪",
             "本页按 Marble 的切法把小数并进分数：分数 %d 对我 %d（%d = 分数 22 + 小数 %d）。"
             "若让小数在算术里独立成一行，分数会掉到 22 对 %d，判定跟着翻。"
             "同一块内容，两个相反结论——所以小数放哪要先说清。"
             % (frac["mar"], frac["our"], frac["our"], n_dec, frac["mar"])),
        note("几何与测量为什么合成一行带",
             "几何 %d 对我 %d、测量 %d 对我 %d，两边都判「我细得多 / 相当」，"
             "所以并进「欧几里得几何」这条带（测量是它的度量部分：周长、面积、体积、单位换算）。"
             "它几何那 %d 条里有 %d 条落在 5–13 岁段、11–15 岁段只剩 %d 条；"
             "教材的几何是逐年累加的（一年级认图形、四年级角与平行、六年级圆、八上全等、九下相似与圆），"
             "几乎每册都开一块，合起来就是我们条数多。"
             % (geo["mar"], geo["our"], mea["mar"], mea["our"],
                geo["mar"], n_geo_pri, n_geo_jun)),
        note("学段两带：它 3–15 岁 ＋ 14–18 岁，我 6–15 岁 ＋ 15–18 岁",
             "Marble 这条线是<b>两段</b>接起来的：Marble 原表 <b>%d 条</b>落在 %d–%d 岁（整条落在 6 岁前的 %d 条，"
             "但从 6 岁前起编的有 %d 条），我们补的 ②G9＋③ 段 <code>data/marble_hs/topics_hs.json</code> 再加 "
             "<b>Mathematics %d 条</b>（G9–G12、%d–%d 岁、复用 %d 个域，锚点是 ccss-math 9–12 码加 "
             "AP 微积分 / AP Precalculus / IB 数学 AA HL）。我们这边同样是两段：人教小学数学 12 册 + 七–九年级 6 册 = "
             "<b>%d 条</b>（6–15 岁），人教 A 版 <b>%d 册 %d 章 %d 节</b> 已建概念层、切出 "
             "<b>%d 条</b>（15–18 岁，D-730~736 落盘）。所以这科不再是「它有我没有」——现在两边都是两带，"
             "②G9＋③ 这一段该逐域比一次，结果就在下面这张带上。"
             % (s["n_mar"], lo_mar, hi_mar, n_pre6, n_pre6_start, n_hs, hs_lo, hs_hi,
                n_hs_dom, s["n_our"], n_hs_books, n_hs_units, n_hs_sec, n_hs_our)),
        note("②G9＋③ 带：六域逐条比，我侧按教材切得更碎",
             "这一段它 %d 条（含大学预科细条目）、我 %d 条，但分布很不均匀（见下表）：%s。"
             "读法同上面那张图——条数多不等于更深，只说明我们把同一块切得更碎（人教一册一章一节地切目标，"
             "Marble 一条主题往往盖住一整章）。<b>微分方程</b>这一格是它有我无：人教 A 版没有独立的微分方程章，"
             "斜率场与可分离方程只在导数应用里点到为止。"
             % (n_hs, n_hs_our,
                "、".join("%s 它 %d 对我 %d" % (M.DOMAIN_CN.get(d, d), nn, o) for d, nn, o in hs_rows))),
        note("结构差异",
             "Marble 的 %d 条之间有 %s 条前置边（hard/soft + 一句理由），同一个概念可以跨年龄反复出现；"
             "我们一条概念绑一册教材的一条目标，没有前置边，先后关系只能从册次读。"
             "这张图能比「切得细不细」，比不了「先学什么后学什么」。"
             % (s["n_all"], "{:,}".format(s["n_edges"]))),
    ])
    return dict(
        kicker="对照 ① · 人教版数学（一至九年级 18 册 ＋ 人教A版五册）× Marble Mathematics"
               "（原表 %d 条 ＋ ②G9＋③ 段 %d 条）" % (s["n_mar"], n_hs),
        h1="Marble 数学原表 %d 条 ＋ ②G9＋③ 段 %d 条，我们 18 册 %d 条 ＋ 人教A版 %d 条"
           % (s["n_mar"], n_hs, s["n_our"], n_hs_our),
        lede=lede,
        scope=("口径五条，改任何一条结论都会翻：<b>①</b> 每个教材主题只挂一个 Marble 域，"
               "挂法按 Marble 的切法（小数并进 Fractions、百分数并进 Ratio &amp; Proportion、"
               "运算律进 Mathematical Thinking），不按教材的切法；"
               "<b>②</b> Marble 侧取原表 Mathematics 全部 %d 条，<b>不切年龄带</b>——"
               "因为我方是 18 册全域，切年龄就没有可比的一边；②G9＋③ 扩展那 %d 条不并进这张图与换算率"
               "（图只画基础带那一层），②G9＋③ 带单列成上面那张小表，逐域对 %d 对我 %d（<b>①</b> ＋ <b>②G9＋③</b> 合起来就是 <b>PreK–G12 ＋ 大学预科</b>整段 3–18 岁）；"
               "<b>③</b> 我方 = 进图 %d 条 + 活动页补录 %d 条 = <b>%d 条</b>，activity / review 不入，"
               "「整理和复习」这类跨主题单元不挂域；<b>④</b> 湘教补充册（hn）不算「人教版数学」，"
               "单列在口径里、不进分母；<b>⑤</b> 块 / 分支 / 子分支三层与那 %d 个结构位是本页加的"
               "<b>展示层</b>，Marble 原表 %d 个 domain 平级无父级——三层只做小计与归位，"
               "条数、换算率、判定阈值一个字没改（唯一一处归位改动：因数与倍数→数论、位置与方向→解析几何）。"
               % (s["n_mar"], n_hs, n_hs, n_hs_our, s["n_orig"], s["n_sup"], s["n_our"],
                  n_struct, len(rows))),
        stats=[("Marble 数学", "原表 %d 条 ＋ ②G9＋③ 段 %d 条" % (s["n_mar"], n_hs)),
               ("人教版", "18 册 %d 条 + 人教A版 %d 条" % (s["n_our"], n_hs_our)),
               ("学段", "它 3–15 ＋ 14–18 岁 / 我 6–15 ＋ 15–18 岁"),
               ("树的层级", "3 块 / %d 子分支 / %d 行" % (len(list(MT.iter_subs())), n_leaf)),
               ("粒度换算率", "%.2f" % s["rate"], _rate_tip(s))],
        extra=hs_band,
        pill=("↗ 数学结构总图", "math-taxonomy.html", "只看分类、不含任何条数的纯结构页"),
        legend=[("light", "Marble Mathematics"), ("dark", "人教版（18 册）"),
                ("hatch", "斜纹 = 活动页补录"),
                ("text", "灰字 = 我方子集（相加即该行「我」）；带 = 只做小计")],
        notes=notes)


def panel_sci(s):
    rows = {r["domain"]: r for r in s["rows"]}
    matter = rows["Matter & Materials"]
    inq = rows["Scientific Inquiry"]
    zero = [r for r in s["rows"] if r["our"] == 0]
    lede = (
        "科学这一块两边都不是同一个东西：Marble 的 Science 是 <b>%d 个域 %d 条</b>，"
        "横跨生命、物质、地球、太空、恐龙、极地、雨林；我们的科学是<b>人教物理 3 册 + 化学 2 册</b>，"
        "%d 个单元 <b>%d 条单元目标</b>，只落在 %d 个域里。"
        "所以真正值得看的是：<b>哪几个域我们切得更细，剩下哪些域我们一条都没有</b>。"
        % (s["n_dom_mar"], s["n_mar"], s["n_units"], s["n_our"], s["n_dom_our"]))
    notes = "\n".join([
        note("%d 个域我们 0 条" % len(zero),
             "%s。这些不是「教材没教」，是我们<b>还没有小学科学册</b>："
             "生命科学、地球与宇宙、以及恐龙 / 极地 / 雨林这类主题式单元，人教小学科学的 6 册一条都没抽。"
             "这一栏就是待办清单，照它开册最省事。"
             % "、".join(r["cn"] for r in zero)),
        note("物质与材料 82 比 40",
             "化学 %d 个单元里有 %d 个挂在这一域（空气氧气、物质构成、水、碳与碳的氧化物、金属、溶液、酸碱盐……）。"
             "它是按「一个想法一条」切 40 条，我们是按单元目标切 82 条——这一域我们细，但细在「目标句」这一层。"
             % (11, sum(1 for k in ("chem:2", "chem:3", "chem:4", "chem:5", "chem:6",
                                    "chem:8", "chem:9", "chem:10", "chem:11"))),
             ),
        note("科学探究 5 比 38",
             "这是我们最薄的一域：只有化学第一单元「走进化学世界」的 5 条目标落在探究上，"
             "物理三册的目标句都写成了知识点、没写「怎么做实验」。它那边有 38 条是问句式的探究想法"
             "（怎么观察、怎么记录、怎么比）。这一域不是缺内容，是缺<b>写法</b>。"),
        note("年龄不可比",
             "Marble Science 的 %d 条整段落在 5–13 岁；我们物理化学是八年级、九年级（13–15 岁）。"
             "两块年龄带只在一头擦边，所以这里<b>只比域覆盖与切得细不细，不比教得早晚</b>。"
             "要真比年龄，得先有小学科学册。" % s["n_mar"]),
    ])
    return dict(
        kicker="对照 ③ · 人教物理 + 化学 × Marble Science（按 domain）",
        h1="科学：它 %d 个域 %d 条，我们 %d 个域 %d 条目标" % (s["n_dom_mar"], s["n_mar"],
                                                          s["n_dom_our"], s["n_our"]),
        lede=lede,
        scope=("口径三条：<b>①</b> 我方 = 物理 22 单元 %d 条目标 + 化学 11 单元 %d 条目标，"
               "一条 = 教材一节课的目标句；<b>②</b> 每个单元只挂一个 Marble domain，"
               "挂法按 Marble 的切法（电学并进 Energy、磁与力并进 Forces &amp; Motion），"
               "映射表 <code>data/derived/marble_sci_map.json</code>；"
               "<b>③</b> Marble 侧取 Science 全部 %d 条，不切年龄——因为两块年龄带本来就不重叠。"
               % (s["n_phy_goals"], s["n_chem_goals"], s["n_mar"])),
        stats=[("Marble Science", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("人教物理 + 化学", "%d 条 / %d 单元" % (s["n_our"], s["n_units"])),
               ("覆盖到的域", "%d 个" % s["n_dom_our"]),
               ("粒度换算率", "%.2f" % s["rate"], _rate_tip(s))],
        legend=[("light", "Marble Science"), ("dark", "人教物理 + 化学（单元目标）")],
        notes=notes)


def panel_hist(s):
    by = {r["domain"]: r for r in s["rows"]}
    anq, med = by["Antiquity"], by["Medieval Times"]
    mod, early = by["Modern History"], by["Early Societies"]
    lede = (
        "这块换了尺子：Marble 的<b>古埃及 30 条</b>和<b>古希腊罗马 31 条</b>并成一格<b>上古</b>，"
        "其余 5 格沿用它的原域。这样我们 34 个单元 %d 课<b>一个不落</b>——"
        "秦汉、魏晋南北朝、隋唐、辽宋夏金元、明清不再是「落不进任何一格」，而是按自己的时序摊开："
        "夏商周秦汉进上古（与古埃及、罗马同期），魏晋到清进中古（与欧洲中世纪同期）。"
        "但并完必须说清一件事：<b>只有上古、中古两格是同内容、同期</b>，比粗细才有意义；"
        "另外四格名字撞上了、装的东西不一样，只列条数，不给倍数。"
        % s["n_our"])
    notes = "\n".join([
        note("近现代 %d 条：全是澳加殖民地史" % mod["mar"],
             "这 15 条逐条看是：澳洲 1788 英国殖民、1901 联邦与宪法、1901 后移民故事；"
             "加拿大新法兰西、1780–1850 社区生活、Métis、犹太裔加拿大史。"
             "<b>没有一条是欧洲近代史，也没有一条是世界近现代通史。</b>"
             "我们这一格放的是中国近现代 46 课加两次世界大战与冷战 33 课——"
             "两边都叫「近现代」，装的是两个国家各自怎么建国，所以这格不给倍数。"),
        note("早期社会 %d 条：加拿大原住民" % early["mar"],
             "这两条是「First Nations and Inuit 社区生活」与「早期社群里的领袖」。"
             "我们的同名单元是史前时期（元谋人、北京人、仰韶与龙山）——"
             "同叫「早期社会」，一个讲北美社群，一个讲中国史前考古。2 比 3 看着很齐，是巧合。"),
        note("明清为什么放进中古",
             "明清（1368–1840）在欧洲中世纪（5–15 世纪）之外，这正是「中世纪」这个译名装不下的地方，"
             "所以这一格中文名用<b>中古</b>、口径放到 5–19 世纪。"
             "没有放进近现代，是因为中国近代以 1840 为界，把明清算成近代会直接错一代。"),
        note("上古为什么能比",
             "这一格两边同内容、同期：它讲尼罗河、法老、金字塔，与城邦、军团、神话；"
             "我们讲夏商周、秦汉、古代亚非、古代欧洲。%d 条对 %d 课（折 %.1f 条），它厚 %.1f 倍。"
             "这个倍数里两种写法都在起作用——它是专题式（一个金字塔能拆成几条），"
             "我们是通史式（一课一个朝代），所以读作<b>篇幅差</b>，不是覆盖率差。"
             % (anq["mar"], anq["our"], anq["want"], anq["mar"] / anq["want"])),
        note("历史思维 / 家庭社区 = 0",
             "「怎么读史料、怎么判因果」它单列 %d 条，我们散在各单元的「材料研读」「问题思考」栏目里，"
             "抽取时并进课内，没有独立成线。家庭与社区史（口述史、家史、社区变迁）我们完全没有这一域，"
             "七上开学单元最接近，但那是「适应初中」不是「家史」。"
             % by["Historical Thinking"]["mar"]),
    ])
    return dict(
        kicker="对照 ③ · 人教版历史（6 册 34 单元）× Marble History（换成时代尺子）",
        h1="换成时代尺子：中古 %d : %d 几乎齐平，上古它厚 %.1f 倍"
        % (med["mar"], med["our"], anq["mar"] / anq["want"]),
        lede=lede,
        scope=("口径三条：<b>①</b> Marble 侧取 History 全部 %d 条，按 <code>HIST_MERGE</code> 把"
               "古埃及（30）与古希腊罗马（31）并成「上古」（61），其余 5 格原样不动；"
               "<b>②</b> 我方颗粒是<b>课</b>（134 课），34 个单元按 <code>HIST_UNITS</code> 全量挂 6 格，"
               "没有 None、没有兜底桶；<b>③</b> 只有上古、中古两格算倍率（同内容同期），"
               "倍率按换算率 %.2f 把我方课折成条再算；其余四格只列条数、不给倍数。"
               % (s["n_mar"], s["rate"])),
        stats=[("Marble History", "%d 条 / 6 段" % s["n_mar"]),
               ("人教历史", "%d 册 %d 单元 %d 课" % (s["n_books"], s["n_units"], s["n_our"])),
               ("落空的课", "0 课"),
               ("能比的段", "%d / 6" % s["n_cmp"]),
               ("粒度换算率", "%.2f" % s["rate"], _rate_tip(s))],
        legend=[("light", "Marble History"), ("dark", "人教历史（按课计）")],
        notes=notes)


# ---------------- 语文 × Marble English ----------------
def panel_chn(s):
    rows = {r["domain"]: r for r in s["rows"]}
    read, gram, wr, pron = (rows["Reading Comprehension"], rows["Grammar & Punctuation"],
                            rows["Writing Composition"], rows["Phonics & Word Reading"])
    voc, spell, speak = (rows["Vocabulary"], rows["Spelling & Word Study"],
                         rows["Speaking & Listening"])
    lede = (
        "语文这块对的是 Marble 的 <b>English</b>——两边都是母语课程，切的是同一种东西："
        "认字 / 词语 / 阅读 / 写作 / 口语 / 语法标点 / 书写 / 思维。"
        "它 <b>%d 条 / %d 个域</b>，我们人教 %d 册 %d 个单元 <b>%d 条</b>"
        "（小学 %d 条单元目标 + 七至九年级 %d 条单元条目），换算率 <b>%.2f</b>——它一条 ≈ 我们 %.1f 条。"
        % (s["n_mar"], s["n_dom_mar"], s["n_books"], s["n_units"], s["n_our"],
           s["n_pri_goals"], s["n_jun_items"], s["rate"], 1 / s["rate"]))
    notes = "\n".join([
        note("阅读理解 %d 对 %d" % (read["our"], read["mar"]),
             "中文教材是以课文为轴的：一册 8 个单元、每单元 3–4 篇课文，"
             "课文本身是一条、阅读方法又是一条，所以「阅读」这一格自然占掉大头。"
             "它把阅读理解拆得更细（推断、主旨、结构、作者意图各成一条），但总量只有 %d 条。"
             % read["mar"]),
        note("语法与标点 %d 对 %d" % (gram["our"], gram["mar"]),
             "它把语法与标点单列成 %d 条（大写、句末标点、逗号、引号、从句），"
             "我们的语法点散在「语文园地」「词句段运用」里，抽成目标句以后只剩 %d 条。"
             "这一格差得最多，原因在抽取口径：中文教材不把语法编成独立目标行。%s"
             % (gram["mar"], gram["our"], chn_author_tail("语法与标点", "语法"))),
        note("它 Spelling & Word Study %d 条，我们 0" % spell["mar"],
             "英语的拼写是独立的线（自然拼读、拼写规则、词形变化）；中文没有拼写测验，"
             "字形辨误并进识字与书写两项，所以这一格空着。"
             "空着是结论，不是漏数——如果硬把「形近字」塞进来，等于把中文削成英文的形状。%s"
             % chn_author_tail("字形与词语", "字形与词语")),
        note("字词认读 %d 对 %d、词语积累 %d 对 %d" % (pron["our"], pron["mar"], voc["our"], voc["mar"]),
             "它 Phonics &amp; Word Reading %d 条，我们的拼音与识字 %d 条；"
             "它 Vocabulary %d 条，我们的词语积累 %d 条。中文的识字量压力在低年级集中释放"
             "（一上就要认 300 字），所以这两格我们明显更密。"
             % (pron["mar"], pron["our"], voc["mar"], voc["our"])),
        note("写作 %d 对 %d、口语交际 %d 对 %d" % (wr["our"], wr["mar"], speak["our"], speak["mar"]),
             "写作两边最接近（%d 对 %d，判「%s」）；口语交际我们 %d 条，"
             "来自每册的「口语交际」栏目与「复述/讲述」类目标。"
             % (wr["our"], wr["mar"], wr["verdict"], speak["our"])),
    ])
    return dict(
        kicker="对照 ④ · 人教版语文（18 册）× Marble English（母语课程，按 domain）",
        h1="它的 English 切成 %d 条，我们的语文切成 %d 条" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径四条：<b>①</b> Marble 侧取 English 全部 %d 条 / %d 个域（%s）；"
               "<b>②</b> 我方 = 小学 %d 个单元的 <b>%d 条单元目标</b>（<code>goals</code>）"
               "+ 七至九年级 %d 个单元的 <b>%d 条单元条目</b>（课文 / 写作 / 阅读综合实践 / 名著导读 …）；"
               "<b>③</b> 每条只挂一个域，挂法按教材栏目词（「口语交际」「习作」「标点」「识字」…），"
               "不按语义猜，规则写在 <code>marble_scopes.py</code> 的 <code>cls_goal / cls_item</code>；"
               "<b>④</b> 这是<b>课程分项</b>的对照，不是内容对照——中文的「识字」对英文的"
               "「Phonics & Word Reading」，是位置对位置，不是同一个字对同一个词。"
               % (s["n_mar"], s["n_dom_mar"], s["band"],
                  s["n_pri_units"], s["n_pri_goals"], s["n_jun_units"], s["n_jun_items"])),
        stats=[("Marble English", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("人教语文", "%d 册 %d 单元 %d 条" % (s["n_books"], s["n_units"], s["n_our"])),
               ("小学 / 七至九年级", "%d / %d 条" % (s["n_pri_goals"], s["n_jun_items"])),
               ("粒度换算率", "%.2f" % s["rate"], _rate_tip(s))],
        legend=[("light", "Marble English"), ("dark", "人教语文（单元目标 / 条目）")],
        notes=notes)


# ---------------- 英语 × Marble English（D-239 / D-663 重定口径） ----------------
def panel_eng(s):
    import json
    rows = {r["domain"]: r for r in s["rows"]}
    read, gram, wr, pron = (rows["Reading Comprehension"], rows["Grammar & Punctuation"],
                            rows["Writing Composition"], rows["Phonics & Word Reading"])
    voc, spell, speak, th = (rows["Vocabulary"], rows["Spelling & Word Study"],
                             rows["Speaking & Listening"], rows["English Thinking"])
    hand = rows["Handwriting & Transcription"]
    st = {}
    for t in json.load(open(S.ENG_IDX, encoding="utf-8"))["topics"]:
        k = (t["stage"], t["verdict"])
        st[k] = st.get(k, 0) + 1
    lede = (
        "这一块对的是 <b>Marble English 全部 %d 条</b>：base %d 条（3–14 岁，英国国家课程识字路线）"
        "+ ②G9＋③ 扩展 %d 条（14–18 岁，CCSS ELA）。（语文那块只取 base %d 条——母语课对 K–8，"
        "两块从 D-663 起<b>不是同一批条目</b>了。）"
        "它 %d 条对我们的 %d 条单元目标，<b>但这不是同一把尺子量两遍</b>：它一条 = 一个能力点，"
        "我们一条 = 一个单元目标（每单元 2–4 条「能做什么」）。所以这条块的徽章改成两侧<b>条数比</b>，"
        "不再出「缺」——真判定是逐条落的三类迁移：<b>可迁移 %d / 需改造 %d / 不适用 %d</b>。"
        % (s["n_mar"], s["n_base"], s["n_hs"], s["n_base"], s["n_mar"], s["n_our"],
           s["n_t"], s["n_a"], s["n_na"]))
    notes = "\n".join([
        note("语法格全可迁移",
             "它的语法与标点 %d 条里 %d 条判可迁移——EFL 语法课本来就要讲时态、从句、冠词、"
             "标点这些，可以直接拿来当单元能力点。这一格不需要改造。"
             % (gram["mar"], gram["t"])),
        note("阅读条数是粒度",
             "它的阅读 %d 条拆成推断 / 主旨 / 结构 / 证据 / 略读扫描各一条；"
             "我们整册只有 %d 条单元目标落在这一格——因为我们把阅读算进课文，没单列成目标。"
             "条数比 %d : %d 是<b>登记粒度</b>差，不是阅读教学缺口；其中 %d 条判需改造（文学分析要向短文本降维）。"
             % (read["mar"], read["our"], read["mar"], read["our"], read["a"])),
        note("不适用 %d 条" % s["n_na"],
             "拆开是：拼写 %d + 书写 %d + 学科读写 17（rh_ / rst_ / whst_ 三组）+ "
             "美国建国文献与澳原住民文学 6。外语课不设拼写规则与听写、不设握笔与连笔；"
             "学科读写属内容学科，英语课不承担；文献与文学史是课程语境，换一门课就不成立。"
             "<b>这一格空着是结论。</b>"
             % (spell["na"], hand["na"])),
        note("②G9＋③ 段只借 %d 条" % st.get(("hs", "transferable"), 0),
             "年龄带落在 14–18 岁那 %d 条里，%d 条是文学分析、修辞三诉求、研究论文与引用规范——"
             "方向可用，但载体是母语课，要降到「短文本 + 观点加理由」才挂得上（判需改造 %d 条）。"
             "所以 ②G9＋③ 段能直接借的只有 %d 条。"
             % (st.get(("hs", "transferable"), 0) + st.get(("hs", "adapt"), 0)
                + st.get(("hs", "not_applicable"), 0),
                st.get(("hs", "adapt"), 0), st.get(("hs", "adapt"), 0),
                st.get(("hs", "transferable"), 0))),
        note("分母还缺 17 册",
             "概念层（<code>concepts.json</code>）只建了 %d 册 %d 个单元 %d 条；全站是 %d 册 %d 个单元。"
             "差的 %d 册（人教小学 13 册 + 人教高中 7 册 + 湘少 g5b/g6b 两个无单元目标页）还没抽单元目标，"
             "所以这条分母偏小——<b>分母要等那 17 册补完才齐</b>。"
             % (s["n_books"], s["n_units"], s["n_our"], s["n_all_books"], s["n_all_units"],
                s["n_all_books"] - s["n_books"])),
    ])
    return dict(
        kicker="对照 ⑤ · 英语（28 册里概念层已建 %d 册）× Marble English（%d 条，母语课程）"
               % (s["n_books"], s["n_mar"]),
        h1="它的 English 切成 %d 条，我们的英语切成 %d 条单元目标" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径五条：<b>①</b> Marble 侧 = base %d + ②G9＋③ 扩展 %d = <b>%d 条</b> / %d 个域（%s）；"
               "语文那块只用 base %d 条，两块分母不同、<b>不可比</b>；"
               "<b>②</b> 我方 = <code>concepts.json</code> 里 subject=en 的 <b>%d 条</b>单元目标"
               "（小学 %d + 七–九年级 %d），只覆盖 %d 册 %d 单元；全站 %d 册 %d 单元；"
               "<b>③</b> 徽章给两侧<b>条数比</b>，不出「缺 / 更细」——粒度不同（它一条 = 能力点，"
               "我一条 = 单元目标），判缺会造出假缺口；"
               "<b>④</b> 真判定是逐条迁移三类（<code>data/derived/marble_en_index.json</code>，"
               "规则见 <code>build_marble_en_index.py</code>）：可迁移 %d / 需改造 %d / 不适用 %d；"
               "<b>⑤</b> 每条我方目标只挂一个域，规则仍是 <code>cls_en</code>：按教材动词判，"
               "语法只认术语、不认 <code>use</code>。"
               % (s["n_base"], s["n_hs"], s["n_mar"], s["n_dom_mar"], s["band"], s["n_base"],
                  s["n_our"], s["n_pri"], s["n_jun"], s["n_books"], s["n_units"],
                  s["n_all_books"], s["n_all_units"], s["n_t"], s["n_a"], s["n_na"])),
        stats=[("Marble English", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("我方单元目标", "%d 册 %d 单元 %d 条" % (s["n_books"], s["n_units"], s["n_our"])),
               ("全站规模", "%d 册 %d 单元" % (s["n_all_books"], s["n_all_units"])),
               ("迁移三类", "%d / %d / %d" % (s["n_t"], s["n_a"], s["n_na"]))],
        legend=[("light", "Marble English（%d 条）" % s["n_mar"]),
                ("dark", "我方单元目标（%d 条）" % s["n_our"])],
        notes=notes)


GUIDE_CSS = (open(GUIDE_CSS_PATH, encoding="utf-8").read()
             if os.path.exists(GUIDE_CSS_PATH) else "")

TABS = [("math", "数学"), ("sci", "科学"), ("hist", "历史"), ("chn", "语文"), ("eng", "英语")]

panels = []
for i, s in enumerate(S.SCOPES):
    p = {"math": panel_math, "sci": panel_sci,
         "hist": panel_hist, "chn": panel_chn, "eng": panel_eng}[s["id"]](s)
    # 数学那块画的是三层树（块带 / 分支带 / 结构位 / 子分支行），其余四块仍是域级平铺行
    h, svg = chart(s["tree"] if s["id"] == "math" else s["rows"])
    chartbox = ('<div class="chart"><svg viewBox="0 0 %d %d" role="img" '
                'aria-label="%s 的对照图">\n%s\n  </svg></div>'
                % (W, h, s["id"], svg))
    legend_html = ('<div class="legend">%s</div>' % "".join(
        ('<span><i class="hatch"></i>%s</span>' % t) if k == "hatch"
        else ('<span style="color:#8f939c">%s</span>' % t) if k == "text"
        else ('<span><i style="background:%s"></i>%s</span>'
              % (M_LIGHT if k == "light" else M_DARK, t))
        for k, t in p["legend"]))
    stat_html = "".join('<li%s>%s <b>%s</b></li>'
                        % (tip(it[2]) if len(it) > 2 else "", it[0], it[1])
                        for it in p["stats"])
    if p.get("pill"):
        _t, _href, _tip = p["pill"]
        stat_html += ('<li class="pill"><a href="%s" title="%s">%s</a></li>'
                      % (_href, _tip, _t))
    panels.append("""
  <div class="panel" role="tabpanel" id="pn-%(id)s" aria-labelledby="tb-%(id)s"%(on)s>
  <p class="eyebrow">%(kicker)s</p>
  <h3>%(h1)s</h3>
  <p class="lede">%(lede)s</p>
  <p class="scope">%(scope)s</p>
  <ul class="stats">%(stats)s</ul>
  %(extra)s
  %(chartbox)s
  %(legend)s
  <div class="notes">
    <p class="noteshead">图上看不出来的几件事</p>
%(notes)s
  </div>
  </div>""" % dict(on="" if i == 0 else " hidden", id=s["id"], kicker=p["kicker"], h1=p["h1"],
                    lede=p["lede"], scope=p["scope"], stats=stat_html,
                    chartbox=chartbox, extra=p.get("extra", ""), legend=legend_html, notes=p["notes"]))

# 页签照首页那副骨架：role=tab + aria-selected，右上角一枚 <em> 记 Marble 侧条数
tab_html = "".join(
    '<button type="button" role="tab" id="tb-%s" aria-controls="pn-%s" aria-selected="%s"'
    ' data-p="%s" tabindex="%s">%s<em>%d</em></button>'
    % (pid, pid, "true" if i == 0 else "false", pid, "0" if i == 0 else "-1",
       name, S.BY_ID[pid]["n_mar"])
    for i, (pid, name) in enumerate(TABS))

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble × 人教版各科教材：按领域对照（数学 · 科学 · 历史 · 语文 · 英语）</title>
<style>
%(guide)s
/* ==========================================================================
   本页自己的规则：一律按首页节页皮的口径写，写在 guide.css 后面覆盖。
   骨架同首页（吸顶栏 + 扉页带 + 白卡 + 下划线页签），但只有一栏——
   图表 min-width 1000，单栏卡片内宽 1092 才装得下；走两栏只剩 840，
   图要重新缩、徽章与长域名折行全得重算，不值当。
   ========================================================================== */
.layout{grid-template-columns:minmax(0,1fr);gap:0}
/* 扉页左侧：标题与那行竖线说明并排，与首页「课本指南 | 一册一页总览…」同一副排法 */
.hero-title{display:flex;align-items:flex-end;gap:20px;flex-wrap:wrap}
.panel[hidden]{display:none}
.card .eyebrow{margin:0 0 8px;font:400 11.5px/1.8 "Microsoft YaHei",sans-serif;
  letter-spacing:.12em;color:#9a9aa2}
.card h3{margin:0 0 12px;font-size:19px;line-height:1.55;font-weight:600;letter-spacing:.01em}
.card .lede{font-size:17px;line-height:2.02;margin:0 0 16px;text-indent:2em;text-align:justify}
.card .lede b{font-weight:600;color:#1b1b1f;white-space:nowrap}
/* 口径段：不用读本那套首行缩进，缩进会把「① ② ③ ④」四条挤成一段 */
.card .scope{margin:0 0 18px;padding:12px 15px;border-left:2px solid var(--blue-tag);
  background:#fbfdff;text-indent:0;text-align:left;
  font:400 13px/1.9 "Songti SC","Source Han Serif SC",SimSun,serif;color:#5f5f67}
.card .scope b{color:#1b1b1f;font-weight:600}
/* 计数：小胶囊，取首页 .tg 的口径，不用品牌色填充 */
.stats{display:flex;flex-wrap:wrap;gap:7px;margin:0 0 20px;padding:0;list-style:none}
.stats li{padding:3px 10px;border:1px solid var(--line);border-radius:999px;background:#fafbfc;
  font:400 12.5px/1.7 "Microsoft YaHei",sans-serif;color:#8a8a92;white-space:nowrap}
.stats b{color:var(--blue-deep);font-weight:600}
.stats li.pill{padding:0;border-color:var(--blue-tag);background:var(--blue-soft)}
.stats li.pill a{display:block;padding:3px 11px;color:var(--blue);font-weight:600}
.stats li.pill a:hover{background:#dcecf8;border-radius:999px}
.stats li[data-tip],[data-tip]{cursor:help}
[data-tip]:hover{text-decoration:underline dotted rgba(11,99,182,.45);text-underline-offset:3px}
.bdg{cursor:help}
.tip{position:fixed;z-index:99;max-width:310px;padding:9px 11px;border-radius:6px;
  background:#1b1b1f;color:#f6f6f8;font:400 12px/1.75 "Microsoft YaHei",sans-serif;
  white-space:pre-line;box-shadow:0 6px 22px rgba(0,0,0,.22);pointer-events:none}
.chart{margin:4px 0 4px;overflow-x:auto;overflow-y:hidden}
.chart svg{display:block;width:100%%;min-width:1000px;height:auto}
.legend{display:flex;flex-wrap:wrap;gap:18px;margin:12px 0 26px;
  font:400 12.5px/1.7 "Microsoft YaHei",sans-serif;color:#8a8a92}
.legend i{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:2px;vertical-align:1px}
.legend i.hatch{width:12px;height:12px;border-radius:2px;vertical-align:0;
  background:repeating-linear-gradient(45deg,#f6f6f8 0 2px,transparent 2px 5px),%(dark)s}
/* 「图上看不出来的几件事」：卡内再嵌一层浅底盒，沿用首页 .inst 的写法 */
.notes{margin:0;padding:15px 18px 6px;border:1px solid var(--line);border-radius:8px;background:#fcfdff}
.card .noteshead{margin:0 0 8px;font:600 11.5px/1.8 "Microsoft YaHei",sans-serif;
  letter-spacing:.14em;color:#9a9aa2;text-indent:0;text-align:left}
.note{display:grid;grid-template-columns:118px 1fr;gap:14px;padding:9px 0;
  font:400 13px/1.9 "Microsoft YaHei",sans-serif;color:#5c5c64;
  border-top:1px solid var(--line-soft)}
.note:first-of-type{border-top:none}
/* 高中带小表（D-737）：图只画 K-9 那一层，高中 104 对 214 摆成一张窄表，跟着图后面 */
.hstb{margin:10px 0 0;border-collapse:collapse;font:400 12px/1.7 "Microsoft YaHei",sans-serif;
  width:auto;max-width:560px}
.hstb th{font:600 10.6px/1.8 "Microsoft YaHei",sans-serif;letter-spacing:.1em;color:#9a9aa2;
  text-align:left;padding:0 10px 4px;border-bottom:1px solid var(--line)}
.hstb th:nth-child(2),.hstb th:nth-child(3){text-align:right;width:64px}
.hstb td{padding:4px 10px;border-bottom:1px solid var(--line-soft);color:#5c5c64}
.hstb td.d{color:#2b2b33}
.hstb td.d i{font-style:normal;color:#9a9aa2;font-size:10.6px;margin-left:6px}
.hstb td:nth-child(2),.hstb td:nth-child(3){text-align:right;font-variant-numeric:tabular-nums}
.hstb tr.sum td{border-bottom:none;font-weight:600;color:#2b2b33}
.note b{font-weight:600;color:var(--blue-deep)}
footer code{font-size:11.5px;color:#6a6a72}
footer a{border-bottom:1px solid var(--blue-tag)}
@media (max-width:1080px){
  .hero .in{padding:28px 20px 18px}
  .layout{padding:0 20px 60px}
}
@media (max-width:820px){.note{grid-template-columns:1fr;gap:2px}}
@media print{
  .tabs{display:none}
  .panel[hidden]{display:block}
  .panel+.panel{margin-top:22px;padding-top:22px;border-top:1px solid var(--line)}
}
</style>
</head>
<body class="guide">
<header class="gbar"><div class="in">
  <b class="home"><a href="index.html">课本学习工具</a></b>
  <span class="book">对照层</span>
  <span class="sep">/</span><span class="cur">Marble 覆盖条</span>
  <div class="right">Marble os-taxonomy v1 × 人教版各科教材　·　五块各用各的尺子<span class="wide-only">　·　双击打开，不联网</span></div>
</div></header>

<div class="hero"><div class="in">
  <div class="hero-top">
    <div class="hero-title">
      <h1>Marble<span>对照</span></h1>
      <p class="kick"><span class="nw">① 数学</span>　·　<span class="nw">② 科学</span>　·　<span class="nw">③ 历史</span>　·　<span class="nw">④ 语文</span>　·　<span class="nw">⑤ 英语</span></p>
    </div>
    <p class="hero-act"><a href="index.html">← 回课本指南</a></p>
  </div>
  <p class="lead">Marble 按 domain 切知识点，我们的教材按单元切课时，两边「一条」不是同一个东西。这一页按 Marble 的 domain 维度做五块对照：<b>每块自己的 Marble 分母、自己「我方」的分母、自己的换算率</b>，判定阈值共用一条，所以五块之间可以互相读。</p>
</div></div>

<main class="layout">
<div class="col">
  <section class="card" id="compare">
    <h2>五块对照</h2>
    <p class="sub">一个页签一块：同一个 domain 上下两条，<b>浅蓝 = Marble 条数</b>、<b>深蓝 = 我方条数</b>，条尾数字即条数，右侧徽章是判定；<b>徽章、条数胶囊、②G9＋③ 带那张小表都能悬停</b>——算式与含义摊在气泡里</p>
    <div class="tabs" role="tablist" aria-label="按对照块切换">%(tabs)s</div>
%(panels)s
  </section>
</div>
</main>

<footer>
  数据：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1 的
  <code>data/topics.json</code>（1810 条，ODbL-1.0 / CC-BY-SA-4.0）与 <code>dependencies.json</code>；
  我们 <code>data/derived/concepts.json</code>（数学 / 英语）、<code>data/derived/phy|chem/*/knowledge_index.json</code>
  （物理 / 化学单元目标）、<code>data/derived/hist/*/outline.json</code>（历史六册）、
  <code>data/derived/chn/*</code>（语文 18 册）、<code>data/derived/concepts_supplement.json</code>（活动页补录）。
  映射表 <code>marble_map.json</code>（数学主题→域）、<code>marble_sci_map.json</code>（物理化学单元→域）、
  <code>marble_scopes.py</code> 内 <code>HIST_UNITS</code>（历史单元→域）与
  <code>cls_goal / cls_item</code>（语文条目→域）与 <code>cls_en</code>（英语目标→域）。
  生成脚本 <code>scripts/marble_scopes.py</code> + <code>scripts/build_marble_html.py</code>。
  五块都只做领域级对照，不做逐条匹配——两边的「一条」不是同一个东西。
</footer>
<script>
(function(){
  var tabs=[].slice.call(document.querySelectorAll('.tabs [role=tab]'));
  function show(id){
    tabs.forEach(function(t){
      var on=t.getAttribute('data-p')===id;
      t.setAttribute('aria-selected',on?'true':'false');
      t.tabIndex=on?0:-1;
      var pn=document.getElementById(t.getAttribute('aria-controls'));
      if(pn) pn.hidden=!on;
    });
  }
  tabs.forEach(function(t){
    t.addEventListener('click',function(){show(t.getAttribute('data-p'));});
  });
  var want=(location.search.match(/[?&]s=([a-z-]+)/)||[])[1];
  if(want&&document.getElementById('pn-'+want)) show(want);
})();

/* 悬停解读（D-768）：把数字背后的算式与含义挂在 [data-tip] / svg g.bdg 上，
   与 marble-cover.html 同一套：气泡跟鼠标走，右侧不够翻左侧、下方不够翻上方，滚动即收。 */
(function(){
  var tip=document.createElement('div');
  tip.className='tip';
  tip.style.display='none';
  document.body.appendChild(tip);
  function host(el){
    while(el&&el!==document.body){
      if(el.getAttribute&&el.getAttribute('data-tip')) return el;
      el=el.parentNode;
    }
    return null;
  }
  function show(el,x,y){
    tip.textContent=el.getAttribute('data-tip');
    tip.style.display='block';
    var r=tip.getBoundingClientRect(),w=window.innerWidth,h=window.innerHeight;
    var left=x+16,top=y+18;
    if(left+r.width>w-8) left=Math.max(8,x-16-r.width);
    if(top+r.height>h-8) top=Math.max(8,y-18-r.height);
    tip.style.left=left+'px';tip.style.top=top+'px';
  }
  function hide(){tip.style.display='none';}
  document.addEventListener('mousemove',function(e){
    var el=host(e.target);
    if(el) show(el,e.clientX,e.clientY); else hide();
  });
  document.addEventListener('mouseleave',hide);
  window.addEventListener('scroll',hide,true);
  document.addEventListener('focusin',function(e){
    var el=host(e.target);
    if(el){var b=el.getBoundingClientRect();show(el,b.left,b.bottom+6);}
  });
  document.addEventListener('focusout',hide);
})();
</script>
</body>
</html>
"""

html = HTML % {"guide": GUIDE_CSS, "tabs": tab_html, "panels": "".join(panels), "dark": M_DARK}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）" % (OUT, len(html.encode("utf-8"))))
for s in S.SCOPES:
    print("  %-22s Marble %3d / 我 %3d" % (s["title"], s["n_mar"], s["n_our"]))
