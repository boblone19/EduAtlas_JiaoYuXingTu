# -*- coding: utf-8 -*-
"""把 marble_scopes.py 的五块对照画成一页：output/web/marble.html。

D-232：四块是 数学 / 科学 / 历史 / 语文（D-239 加第五块 英语）——每块自己的 Marble 分母、自己的换算率，
判定阈值共用一条，所以四块的「缺 / 更细」可以互相读。
数学不再切小学 / 初中（D-227 那版切成两块，同一领域在两块里会得出相反结论）。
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
GROUP_H = 46        # 一级分组带的高度（D-722：数学那块「父级小计 + 缩进子域」）
TOP = 22

M_LIGHT = "#bfe0f4"   # 它那条：浅蓝，取首页 --blue-tag
M_DARK = "#0b63b6"    # 我那条：首页主蓝
INK = "#1b1b1f"       # 首页正文墨色
SUB = "#4a4a52"       # 首页次级墨色
LINE = "#e4e5e9"       # 首页分隔线


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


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


def chart(rows):
    """一张双条图。左 = Marble，右 = 我方；斜纹那段 = 活动页补录（只有小学那块有）。"""
    # 刻度必须按两侧最大取，不能只看 Marble 侧：
    # 科学那块物质与材料 82 条 > Marble 最大 59，只按 59 定标尺，我方那条会冲出图外压住徽章
    leaf = [r for r in rows if not r.get("group")]
    mx = max(max(r["mar"] for r in leaf), max(r["our"] for r in leaf)) or 1
    unit = BAR_W / float(mx)
    h = TOP + sum(GROUP_H if r.get("group") else ROW_H for r in rows) + 46
    out = []
    A = out.append
    A('<defs><pattern id="hsup" width="8" height="8" patternUnits="userSpaceOnUse" '
      'patternTransform="rotate(45)">'
      '<line x1="0" y1="0" x2="0" y2="8" stroke="#f6f6f8" stroke-width="2.4" opacity=".75"/>'
      '</pattern></defs>')
    y = TOP
    for i, r in enumerate(rows):
        if r.get("group"):
            # 一级分组带：只做小计，不画双条（父级的条数=几个孩子相加，画成条会和子域混读）
            A('<rect x="0" y="%d" width="%d" height="%d" rx="4" fill="#f0f1f4"/>'
              % (y + 6, W, GROUP_H - 14))
            A('<text x="12" y="%d" font-size="13.5" font-weight="600" fill="%s">%s · %s</text>'
              % (y + 26, INK, esc(r["cn"]), esc(r["en"])))
            A('<text x="%d" y="%d" text-anchor="end" font-size="12" fill="#5f5f67">'
              '它 %d 条 · 我 %d 条 · %d 个子域</text>'
              % (W - 12, y + 26, r["mar"], r["our"], r["n"]))
            y += GROUP_H
            continue
        tx = 18 if r.get("child") else 0
        ml = r["mar"] * unit
        ol = r["our"] * unit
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
        if "gran" in r:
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
        A('<rect x="%d" y="%d" width="%d" height="22" rx="11" fill="%s" stroke="%s"/>'
          % (BADGE_X, y + 6, BADGE_W, bg, bd))
        A('<text x="%d" y="%d" text-anchor="middle" font-size="11.5" fill="%s">%s</text>'
          % (BADGE_X + BADGE_W / 2, y + 21, fg, txt))
        if i and not rows[i - 1].get("group"):
            A('<line x1="0" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
              % (y - 6, W, y - 6, LINE))
        y += ROW_H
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
    import json
    import build_marble_compare as M
    import unit_theme as UT
    n_dec = sum(1 for c in json.load(open(M.CONCEPTS, encoding="utf-8"))["concepts"]
                if c["subject"] == "math" and c["type"] in ("concept", "skill")
                and not c["book_id"].endswith("-hn")
                and UT.UNIT_THEME.get(c["unit_id"]) == "小数")
    # Marble 侧同名域的年龄带分布：用来解释「它这块细不细」而不是空口说
    def _band(d, lo, hi):
        return sum(1 for x in M.mall if x["domain"] == d
                   and x["ageRangeStart"] >= lo and x["ageRangeEnd"] <= hi)
    n_geo_pri, n_geo_jun = _band("Geometry", 5, 13), _band("Geometry", 11, 16)
    n_alg_pri, n_alg_jun = _band("Algebra", 5, 13), _band("Algebra", 11, 16)
    rows = {r["domain"]: r for r in s["rows"]}
    geo, alg = rows["Geometry"], rows["Algebra"]
    cnt = rows["Counting & Cardinality"]
    frac = rows["Fractions"]
    lede = (
        "这一块不再切小学 / 初中。同一套 taxonomy、同一个科目，切两段只是换年龄带，"
        "同一个领域在小学段说「它细」、在初中段说「我细」——那是尺子被截成两段，不是两个结论。"
        "Marble 数学全量 <b>%d 条</b>，我们人教 %d 册 %d 个单元切出 <b>%d 条</b>"
        "（小学 %d 条 / 初中 %d 条，其中活动页补录 %d 条），换算率 <b>%.2f</b>："
        "两边颗粒差不多一样粗，所以这一块可以逐个领域直接比，不用先做年龄折算。"
        "它的 %d 个 domain 里同族的归在两道路组带下：数与运算 %d 个子域、测量·数据·概率 %d 个子域；"
        "几何 / 代数 / 数学思维不成组，仍各自一行。"
        % (s["n_mar"], s["n_books"], s["n_units"], s["n_our"], s["n_pri"], s["n_jun"],
           s["n_sup"], s["rate"], len(s["rows"]),
           len(s["groups"][0]["kids"]), len(s["groups"][1]["kids"])))
    notes = "\n".join([
        note("为什么上面多了两道分组带",
             "Marble 原表（<code>topics.json</code>）的 %d 个数学 domain 是<b>平级</b>的，没有父级；"
             "可它把「数与运算」这一个家族切成了六格（数数与基数 / 数的表示与位值 / 加减 / 乘除 / 分数 / 比与比例），"
             "六格并排看着像六个平级学科。本页在上面加一层组带，把同族的合到一起："
             "组带只做<b>小计</b>（它 %d 条 / 我 %d 条），子域下面仍然是它自己那两行条数与判定，"
             "条数、换算率、徽章阈值一个字没改。"
             % (len(s["rows"]), s["groups"][0]["mar"], s["groups"][0]["our"])),
        note("两个可以翻的分组判断",
             "「比与比例」挂在数与运算下——它讲的是数量之间的关系（倍数、单价、按比分配），不是式的运算；"
             "若按「比例是函数的前置」把它挪到代数下，代数那行会从 %d 条变成 %d 条。"
             "「概率」和测量、数据放在一组——小学到初中它都跟统计一起教；"
             "要单列成第 6 个一级域也只动摆法，不动数。"
             % (alg["mar"], alg["mar"] + rows["Ratio & Proportion"]["mar"])),
        note("几何那一行",
             "它 %d 条，我们 %d 条，判「我细得多」。它这 %d 条里有 %d 条落在 5–13 岁段、"
             "11–16 岁段只剩 %d 条；而教材的几何是逐年累加的（一年级认图形、四年级角与平行、"
             "六年级圆、八上全等、九下相似与圆），几乎每册都开一块，合起来就是我们条数多。"
             % (geo["mar"], geo["our"], geo["mar"], n_geo_pri, n_geo_jun)),
        note("代数那一行",
             "它 %d 条，我们 %d 条。原因一样：它的代数 %d 条在 5–13 岁段、%d 条在 11–16 岁段，"
             "而人教从七年级上册的有理数、整式、一元一次方程到九上的二次函数是一条贯通的线，"
             "所以高年龄段是我们密得多。" % (alg["mar"], alg["our"], n_alg_pri, n_alg_jun)),
        note("数数与基数 %d 条只有它有" % cnt["mar"],
             "它有一整格是「数数、一一对应、基数」——那是 3–6 岁的前数学；"
             "人教从一年级上册「20 以内数的认识」起步，没有把「数数」单列成一条线，"
             "所以这一格我们是 0。不是缺，是学段起点不同。"),
        note("分数这一行取决于小数放哪",
             "本图按 Marble 的切法把小数并进 Fractions，于是 %d 比 %d。"
             "若按教材口径让小数独立成一线（小数那 %d 条划走），分数立刻掉到 %d 条，判定会翻。"
             "同一块内容，两个相反结论。" % (frac["mar"], frac["our"], n_dec, frac["our"] - n_dec)),
        note("结构差异",
             "Marble 的 %d 条之间有 %s 条前置边（hard/soft + 一句理由），同一个概念可以跨年龄反复出现；"
             "我们一条概念绑一册教材的一条目标，没有前置边，先后关系只能从册次读。"
             "这张图能比「切得细不细」，比不了「先学什么后学什么」。"
             % (s["n_all"], "{:,}".format(s["n_edges"]))),
    ])
    return dict(
        kicker="对照 ① · 人教版数学（小学 + 初中 18 册）× Marble Mathematics（全量 514 条）",
        h1="Marble 数学切成 %d 条，我们 18 册切成 %d 条" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径五条，改任何一条结论都会翻：<b>①</b> 每个教材主题只挂一个 Marble domain，"
               "挂法按 Marble 的切法（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；"
               "<b>②</b> Marble 侧取 Mathematics 全部 %d 条，<b>不切年龄带</b>——"
               "因为我方是 18 册全域，切年龄就没有可比的一边；"
               "<b>③</b> 我方 = 进图 %d 条 + 活动页补录 %d 条 = <b>%d 条</b>，activity / review 不入，"
               "「整理和复习」这类跨主题单元不挂域；<b>④</b> 湘教补充册（hn）不算「人教版数学」，"
               "单列在口径里、不进分母；<b>⑤</b> 两条分组带是本页加的<b>展示层</b>，"
               "Marble 原表 %d 个 domain 平级无父级，组带只做小计，不新增、不合并任何一条。"
               % (s["n_mar"], s["n_orig"], s["n_sup"], s["n_our"], len(s["rows"]))),
        stats=[("Marble 数学", "%d 条" % s["n_mar"]),
               ("本项目人教", "%d 册 %d 条" % (s["n_books"], s["n_our"])),
               ("小学 / 初中", "%d / %d 条" % (s["n_pri"], s["n_jun"])),
               ("粒度换算率", "%.2f" % s["rate"])],
        legend=[("light", "Marble Mathematics"), ("dark", "本项目（人教 18 册）"),
                ("hatch", "斜纹 = 活动页补录")],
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
               ("粒度换算率", "%.2f" % s["rate"])],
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
               ("粒度换算率", "%.2f" % s["rate"])],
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
        "（小学 %d 条单元目标 + 初中 %d 条单元条目），换算率 <b>%.2f</b>——它一条 ≈ 我们 %.1f 条。"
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
               "+ 初中 %d 个单元的 <b>%d 条单元条目</b>（课文 / 写作 / 阅读综合实践 / 名著导读 …）；"
               "<b>③</b> 每条只挂一个域，挂法按教材栏目词（「口语交际」「习作」「标点」「识字」…），"
               "不按语义猜，规则写在 <code>marble_scopes.py</code> 的 <code>cls_goal / cls_item</code>；"
               "<b>④</b> 这是<b>课程分项</b>的对照，不是内容对照——中文的「识字」对英文的"
               "「Phonics & Word Reading」，是位置对位置，不是同一个字对同一个词。"
               % (s["n_mar"], s["n_dom_mar"], s["band"],
                  s["n_pri_units"], s["n_pri_goals"], s["n_jun_units"], s["n_jun_items"])),
        stats=[("Marble English", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("人教语文", "%d 册 %d 单元 %d 条" % (s["n_books"], s["n_units"], s["n_our"])),
               ("小学 / 初中", "%d / %d 条" % (s["n_pri_goals"], s["n_jun_items"])),
               ("粒度换算率", "%.2f" % s["rate"])],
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
        "+ 高中扩展 %d 条（14–18 岁，CCSS ELA）。（语文那块只取 base %d 条——母语课对 K–8，"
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
        note("高中只借 %d 条" % st.get(("hs", "transferable"), 0),
             "年龄带落在 14–18 岁那 %d 条里，%d 条是文学分析、修辞三诉求、研究论文与引用规范——"
             "方向可用，但载体是母语课，要降到「短文本 + 观点加理由」才挂得上（判需改造 %d 条）。"
             "所以高中能直接借的只有 %d 条。"
             % (st.get(("hs", "transferable"), 0) + st.get(("hs", "adapt"), 0)
                + st.get(("hs", "not_applicable"), 0),
                st.get(("hs", "adapt"), 0), st.get(("hs", "adapt"), 0),
                st.get(("hs", "transferable"), 0))),
        note("分母还缺 17 册",
             "概念层（<code>concepts.json</code>）只建了 %d 册 %d 个单元 %d 条；全站是 %d 册 %d 个单元。"
             "差的 %d 册（人教小学 13 册 + 高中 7 册 + 湘少 g5b/g6b 两个无单元目标页）还没抽单元目标，"
             "所以这条分母偏小——<b>分母要等那 17 册补完才齐</b>。"
             % (s["n_books"], s["n_units"], s["n_our"], s["n_all_books"], s["n_all_units"],
                s["n_all_books"] - s["n_books"])),
    ])
    return dict(
        kicker="对照 ⑤ · 英语（28 册里概念层已建 %d 册）× Marble English（%d 条，母语课程）"
               % (s["n_books"], s["n_mar"]),
        h1="它的 English 切成 %d 条，我们的英语切成 %d 条单元目标" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径五条：<b>①</b> Marble 侧 = base %d + 高中扩展 %d = <b>%d 条</b> / %d 个域（%s）；"
               "语文那块只用 base %d 条，两块分母不同、<b>不可比</b>；"
               "<b>②</b> 我方 = <code>concepts.json</code> 里 subject=en 的 <b>%d 条</b>单元目标"
               "（小学 %d + 初中 %d），只覆盖 %d 册 %d 单元；全站 %d 册 %d 单元；"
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
    h, svg = chart(s.get("drawn") or s["rows"])
    chartbox = ('<div class="chart"><svg viewBox="0 0 %d %d" role="img" '
                'aria-label="%s 的 domain 双条对照">\n%s\n  </svg></div>'
                % (W, h, s["id"], svg))
    legend_html = ('<div class="legend">%s</div>' % "".join(
        ('<span><i class="hatch"></i>%s</span>' % t) if k == "hatch"
        else ('<span><i style="background:%s"></i>%s</span>'
              % (M_LIGHT if k == "light" else M_DARK, t))
        for k, t in p["legend"]))
    stat_html = "".join('<li>%s <b>%s</b></li>' % (k, v) for k, v in p["stats"])
    panels.append("""
  <div class="panel" role="tabpanel" id="pn-%(id)s" aria-labelledby="tb-%(id)s"%(on)s>
  <p class="eyebrow">%(kicker)s</p>
  <h3>%(h1)s</h3>
  <p class="lede">%(lede)s</p>
  <p class="scope">%(scope)s</p>
  <ul class="stats">%(stats)s</ul>
  %(chartbox)s
  %(legend)s
  <div class="notes">
    <p class="noteshead">图上看不出来的几件事</p>
%(notes)s
  </div>
  </div>""" % dict(on="" if i == 0 else " hidden", id=s["id"], kicker=p["kicker"], h1=p["h1"],
                    lede=p["lede"], scope=p["scope"], stats=stat_html,
                    chartbox=chartbox, legend=legend_html, notes=p["notes"]))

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
<title>Marble × 本项目各科教材：按领域对照（数学 · 科学 · 历史 · 语文 · 英语）</title>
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
  <div class="right">Marble os-taxonomy v1 × 本项目各科教材　·　五块各用各的尺子<span class="wide-only">　·　双击打开，不联网</span></div>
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
    <p class="sub">一个页签一块：同一个 domain 上下两条，<b>浅蓝 = Marble 条数</b>、<b>深蓝 = 我方条数</b>，条尾数字即条数，右侧徽章是判定</p>
    <div class="tabs" role="tablist" aria-label="按对照块切换">%(tabs)s</div>
%(panels)s
  </section>
</div>
</main>

<footer>
  数据：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1 的
  <code>data/topics.json</code>（1810 条，ODbL-1.0 / CC-BY-SA-4.0）与 <code>dependencies.json</code>；
  本项目 <code>data/derived/concepts.json</code>（数学 / 英语）、<code>data/derived/phy|chem/*/knowledge_index.json</code>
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
