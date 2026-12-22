# -*- coding: utf-8 -*-
"""把 marble_scopes.py 的四块对照画成一页：output/web/marble.html。

D-232：四块是 数学 / 科学 / 历史 / 语文——每块自己的 Marble 分母、自己的换算率，
判定阈值共用一条，所以四块的「缺 / 更细」可以互相读。
数学不再切小学 / 初中（D-227 那版切成两块，同一领域在两块里会得出相反结论）。
语文对的是 Marble English：两边都是母语课程，切的是同一种东西。

复用全站 tokens.css（纸色底 + 数学蓝），双击即用、不联网。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import marble_scopes as S  # noqa: E402

TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "marble.html")

W = 1120
LAB_W = 252
BAR_X = 258
BAR_W = 452
BADGE_X = 760
BADGE_W = 96
ROW_H = 58
TOP = 22

M_LIGHT = "#b9cde5"
M_DARK = "#1e63b0"
INK = "#2e2a26"
SUB = "#4a453d"
LINE = "#ecdfca"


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
    mx = max(max(r["mar"] for r in rows), max(r["our"] for r in rows)) or 1
    unit = BAR_W / float(mx)
    h = TOP + ROW_H * len(rows) + 46
    out = []
    A = out.append
    A('<defs><pattern id="hsup" width="8" height="8" patternUnits="userSpaceOnUse" '
      'patternTransform="rotate(45)">'
      '<line x1="0" y1="0" x2="0" y2="8" stroke="#fff8ee" stroke-width="2.4" opacity=".75"/>'
      '</pattern></defs>')
    for i, r in enumerate(rows):
        y = TOP + i * ROW_H
        ml = r["mar"] * unit
        ol = r["our"] * unit
        nm = wrap_name(r["domain"])
        sub = r["cn"] + ("（补录 %d）" % r["sup"] if r["sup"] else "")
        if len(nm) == 1:
            A('<text x="0" y="%d" font-size="13.5" font-weight="600" fill="%s">%s</text>'
              % (y + 14, INK, esc(nm[0])))
            A('<text x="0" y="%d" font-size="12.5" fill="%s">%s</text>'
              % (y + 32, SUB, esc(sub)))
        else:
            A('<text x="0" y="%d" font-size="12.5" font-weight="600" fill="%s">%s</text>'
              % (y + 11, INK, esc(nm[0])))
            A('<text x="0" y="%d" font-size="12.5" font-weight="600" fill="%s">%s</text>'
              % (y + 26, INK, esc(nm[1])))
            A('<text x="0" y="%d" font-size="12.5" fill="%s">%s</text>'
              % (y + 43, SUB, esc(sub)))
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
                A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#fff8ee" stroke-width="1.5"/>'
                  % (BAR_X + o_in, y + 23, BAR_X + o_in, y + 34))
        A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
          % (BAR_X + ml + 6, y + 17, "#9a9284", r["mar"]))
        if r["our"]:
            A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
              % (BAR_X + ol + 6, y + 32, "#6f89ab", r["our"]))
        v = r["verdict"]
        if v in ("它细得多", "它略细"):
            bg, bd, fg = "#fdf3e4", "#f0dcc0", "#8a4d12"
            txt = "缺 %+d" % round(r["gap"])
        elif v in ("我细得多", "我略细"):
            bg, bd, fg = "#eaf1fa", "#c9dcf2", "#154a86"
            txt = "更细 %d" % round(-r["gap"])
        elif v == "相当":
            bg, bd, fg = "#f4ebdc", "#ecdfca", "#7a7168"
            txt = "相当"
        elif v == "只有我有":
            bg, bd, fg = "#eaf1fa", "#c9dcf2", "#154a86"
            txt = "只有我有"
        else:
            bg, bd, fg = "#fdf3e4", "#f0dcc0", "#8a4d12"
            txt = "只有它有"
        A('<rect x="%d" y="%d" width="%d" height="22" rx="11" fill="%s" stroke="%s"/>'
          % (BADGE_X, y + 6, BADGE_W, bg, bd))
        A('<text x="%d" y="%d" text-anchor="middle" font-size="11.5" fill="%s">%s</text>'
          % (BADGE_X + BADGE_W / 2, y + 21, fg, txt))
        if i:
            A('<line x1="0" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
              % (y - 6, W, y - 6, LINE))
    ay = TOP + ROW_H * len(rows) - 6
    A('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
      % (BAR_X, ay, BAR_X + BAR_W, ay, "#d9cdb8"))
    st = ticks(rows)
    t = 0
    while t * unit <= BAR_W:
        x = BAR_X + t * unit
        A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#d9cdb8"/>' % (x, ay, x, ay + 5))
        A('<text x="%.1f" y="%d" text-anchor="middle" font-size="11" fill="#b3a893">%d</text>'
          % (x, ay + 19, t))
        t += st
    return h, "\n".join(out)


def note(title, body):
    return ('    <div class="note"><b>%s</b><span>%s</span></div>' % (title, body))


# ---------------- 四块各自的文案 ----------------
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
        % (s["n_mar"], s["n_books"], s["n_units"], s["n_our"], s["n_pri"], s["n_jun"],
           s["n_sup"], s["rate"]))
    notes = "\n".join([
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
        scope=("口径四条，改任何一条结论都会翻：<b>①</b> 每个教材主题只挂一个 Marble domain，"
               "挂法按 Marble 的切法（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；"
               "<b>②</b> Marble 侧取 Mathematics 全部 %d 条，<b>不切年龄带</b>——"
               "因为我方是 18 册全域，切年龄就没有可比的一边；"
               "<b>③</b> 我方 = 进图 %d 条 + 活动页补录 %d 条 = <b>%d 条</b>，activity / review 不入，"
               "「整理和复习」这类跨主题单元不挂域；<b>④</b> 湘教补充册（hn）不算「人教版数学」，"
               "单列在口径里、不进分母。" % (s["n_mar"], s["n_orig"], s["n_sup"], s["n_our"])),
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
    rows = {r["domain"]: r for r in s["rows"]}
    mod, eg, early = rows["Modern History"], rows["Ancient Egypt"], rows["Early Societies"]
    gr, med = rows["Ancient Greece & Rome"], rows["Medieval Times"]
    lede = (
        "这一块两边都有册了：Marble History <b>%d 条 / %d 个域</b>，"
        "我们人教 %d 册 %d 个单元 <b>%d 课</b>，换算率 <b>%.2f</b>——颗粒几乎一样粗。"
        "但按它这 7 个域逐个挂上去，<b>%d 课（%d 个单元）落不进任何一格</b>："
        "秦汉、魏晋南北朝、隋唐、辽宋夏金元、明清（至鸦片战争前）。"
        "它的分类是「西方文明史 + 家庭社区史」，没有「中国王朝」这一格。"
        % (s["n_mar"], s["n_dom_mar"], s["n_books"], s["n_units"], s["n_our"], s["rate"],
           s["n_unmapped"], s["n_unmapped_units"]))
    notes = "\n".join([
        note("落不进的那 %d 课" % s["n_unmapped"],
             "中国古代史占了人教历史的一半，而它的 7 个域里只有「早期社会」（史前与早期文明）"
             "和「近现代史」能接住零散几课，中间两千年中国史在它的 taxonomy 里没有位置。"
             "本图不硬塞：把这几课显式记成「它的域里没有这一格」，"
             "不让它悄悄消失在分母里。"),
        note("古埃及 %d 条、古希腊罗马 %d 条" % (eg["mar"], gr["mar"]),
             "它把古埃及单列成 %d 条（尼罗河、法老、金字塔、象形文字），"
             "古希腊罗马 %d 条；人教只在九上「文明的产生和古代亚非文明」「古代欧洲文明」"
             "两单元里各用一课带过（古埃及 %d 课、古希腊罗马 %d 课）。这是详略差，不是我们讲少了世界史。"
             % (eg["mar"], gr["mar"], eg["our"], gr["our"])),
        note("近现代史 %d 课对 %d 条" % (mod["our"], mod["mar"]),
             "中国近现代史（八上、八下）与两次世界大战、冷战（九上后半、九下）全压在它这一格里，"
             "于是「我细得多」。分母被前面那 %d 课抽走以后，这一格的倍数没有比较意义——"
             "看条数，看判定要看落空那一行。" % s["n_unmapped"]),
        note("历史思维 %d 条只有它有" % rows["Historical Thinking"]["mar"],
             "「怎么读史料、怎么判因果」它单列 11 条；我们散在各单元的「材料研读」「问题思考」栏目里，"
             "抽取时算进课内，没有独立成线。要补的话最省事：从六册活动课里单拎一层。"),
        note("家庭与社区史 %d 条只有它有" % rows["Family & Community History"]["mar"],
             "口述史、家族史、社区变迁——我们教材里完全没有这一域。"
             "七年级上册开学单元最接近，但那是「适应初中」不是「家史」。"),
    ])
    return dict(
        kicker="对照 ③ · 人教版历史（6 册 34 单元）× Marble History（按 domain）",
        h1="它 %d 个域 %d 条，我们 134 课里有 %d 课落不进它的格"
        % (s["n_dom_mar"], s["n_mar"], s["n_unmapped"]),
        lede=lede,
        scope=("口径三条：<b>①</b> Marble 侧取 History 全部 %d 条（%s）；"
               "<b>②</b> 我方颗粒是<b>课</b>（134 课），不是单元目标——历史教材的教学单元是课，"
               "用单元比会把 34 单元对 122 条造成 4 倍虚差；"
               "<b>③</b> 每个单元按它的 7 个域显式挂一次（<code>marble_scopes.py</code> 的 "
               "<code>HIST_UNITS</code>），挂不上的记 None，不猜。" % (s["n_mar"], s["band"])),
        stats=[("Marble History", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("人教历史", "%d 册 %d 单元 %d 课" % (s["n_books"], s["n_units"], s["n_our"])),
               ("落不进它的格", "%d 课" % s["n_unmapped"]),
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
             "这一格差得最多，原因在抽取口径：中文教材不把语法编成独立目标行。" % (gram["mar"], gram["our"])),
        note("它 Spelling & Word Study %d 条，我们 0" % spell["mar"],
             "英语的拼写是独立的线（自然拼读、拼写规则、词形变化）；中文没有拼写测验，"
             "字形辨误并进识字与书写两项，所以这一格我们空着。"
             "空着是结论，不是漏数——如果硬把「形近字」塞进来，等于把中文削成英文的形状。"),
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


TOKENS_CSS = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

TABS = [("math", "数学"), ("sci", "科学"), ("hist", "历史"), ("chn", "语文")]

panels = []
for i, s in enumerate(S.SCOPES):
    p = {"math": panel_math, "sci": panel_sci,
         "hist": panel_hist, "chn": panel_chn}[s["id"]](s)
    h, svg = chart(s["rows"])
    stat_html = "".join('<li>%s <b>%s</b></li>' % (k, v) for k, v in p["stats"])
    legend_html = "".join(
        ('<span><i class="hatch"></i>%s</span>' % t) if k == "hatch"
        else ('<span><i style="background:%s"></i>%s</span>'
              % (M_LIGHT if k == "light" else M_DARK, t))
        for k, t in p["legend"])
    panels.append("""
  <section class="panel%(on)s" id="p-%(id)s">
  <p class="kicker">%(kicker)s</p>
  <h1>%(h1)s</h1>
  <p class="lede">%(lede)s</p>
  <p class="scope">%(scope)s</p>
  <ul class="stats">%(stats)s</ul>
  <div class="chart"><svg viewBox="0 0 %(w)d %(h)d" role="img" aria-label="%(id)s 的 domain 双条对照">
%(svg)s
  </svg></div>
  <div class="legend">%(legend)s</div>
  <div class="notes">
    <p class="noteshead">图上看不出来的几件事</p>
%(notes)s
  </div>
  </section>""" % dict(on="" if i == 0 else " hide", id=s["id"], kicker=p["kicker"], h1=p["h1"],
                       lede=p["lede"], scope=p["scope"], stats=stat_html, w=W, h=h, svg=svg,
                       legend=legend_html, notes=p["notes"]))

tab_html = "".join(
    '<button class="tab%s" data-p="%s">%s</button>' % (" on" if i == 0 else "", pid, name)
    for i, (pid, name) in enumerate(TABS))

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble × 人教版：按领域对照（数学 · 科学 · 历史 · 语文）</title>
<style>
%(tokens)s
  *{box-sizing:border-box}
  .wrap{max-width:1180px;margin:0 auto;padding:34px 20px 70px}
  .topline{margin:0 0 14px;font-size:12.5px;letter-spacing:.06em;color:var(--muted)}
  .tabs{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 26px;padding:0 0 14px;border-bottom:1px solid var(--line)}
  .tab{padding:8px 15px;border:1px solid var(--line);border-radius:999px;background:var(--card);
       font:inherit;font-size:13px;color:#57534c;cursor:pointer}
  .tab:hover{border-color:var(--brand-line);color:var(--brand)}
  .tab.on{background:var(--brand);border-color:var(--brand);color:#fff}
  .panel.hide{display:none}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
  h1{margin:0 0 10px;font-size:30px;line-height:1.3;letter-spacing:-.01em}
  .lede{margin:0 0 20px;max-width:66ch;font-size:15px;color:#57534c}
  .scope{margin:0 0 22px;max-width:66ch;padding-left:13px;border-left:2px solid var(--brand);
         font-size:13.5px;line-height:1.8;color:#6d675b}
  .scope b{color:#3f3b35;font-weight:600}
  .stats{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px;padding:0;list-style:none}
  .stats li{padding:7px 13px;border:1px solid var(--brand-line);border-radius:999px;
            background:var(--card);font-size:13px;color:#3f3b35}
  .stats b{color:var(--brand);font-weight:650}
  .chart{margin:0 0 8px;overflow-x:auto;overflow-y:hidden}
  .chart svg{display:block;width:100%%;min-width:1000px;height:auto}
  .legend{display:flex;flex-wrap:wrap;gap:18px;margin:12px 0 30px;font-size:12.5px;color:#57534c}
  .legend i{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:2px;vertical-align:1px}
  .legend i.hatch{width:12px;height:12px;border-radius:2px;vertical-align:0;
                  background:repeating-linear-gradient(45deg,#fff8ee 0 2px,transparent 2px 5px),%(dark)s}
  .notes{margin:0 0 30px;padding:16px 18px 10px;border:1px solid var(--line);border-radius:var(--radius-sm);
         background:var(--card)}
  .noteshead{margin:0 0 8px;font-size:12px;letter-spacing:.06em;color:var(--muted)}
  .note{display:grid;grid-template-columns:118px 1fr;gap:14px;padding:8px 0;font-size:13px;
        line-height:1.7;border-top:1px solid rgba(0,0,0,.055)}
  .note:first-of-type{border-top:none}
  .note b{font-weight:600;color:var(--brand)}
  .note span{color:#5f5a51}
  footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);
         font-size:12px;line-height:1.8;color:#8a8275}
  footer a{color:var(--brand)}
  @media (max-width:820px){.note{grid-template-columns:1fr;gap:2px}}
</style>
</head>
<body class="subj-math">
<div class="wrap">
  <p class="topline">对照 · Marble os-taxonomy v1 × 本项目（人教版）——按 Marble 的 domain 维度，四块各用各的尺子（数学 / 科学 / 历史 / 语文）</p>
  <nav class="tabs">%(tabs)s</nav>
%(panels)s
  <footer>
    数据：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1 的
    <code>data/topics.json</code>（1810 条，ODbL-1.0 / CC-BY-SA-4.0）与 <code>dependencies.json</code>；
    本项目 <code>data/derived/concepts.json</code>（数学）、<code>data/derived/phy|chem/*/knowledge_index.json</code>
    （物理 / 化学单元目标）、<code>data/derived/hist/*/outline.json</code>（历史六册）、
    <code>data/derived/chn/*</code>（语文 18 册）、<code>data/derived/concepts_supplement.json</code>（活动页补录）。
    映射表 <code>marble_map.json</code>（数学主题→域）、<code>marble_sci_map.json</code>（物理化学单元→域）、
    <code>marble_scopes.py</code> 内 <code>HIST_UNITS</code>（历史单元→域）与
    <code>cls_goal / cls_item</code>（语文条目→域）。
    生成脚本 <code>scripts/marble_scopes.py</code> + <code>scripts/build_marble_html.py</code>。
    四块都只做领域级对照，不做逐条匹配——两边的「一条」不是同一个东西。
  </footer>
</div>
<script>
(function(){
  var tabs=document.querySelectorAll('.tab');
  function show(id){
    for(var i=0;i<tabs.length;i++){
      var on=tabs[i].getAttribute('data-p')===id;
      tabs[i].className='tab'+(on?' on':'');
      document.getElementById('p-'+tabs[i].getAttribute('data-p')).className='panel'+(on?'':' hide');
    }
  }
  for(var i=0;i<tabs.length;i++){
    tabs[i].addEventListener('click',function(){show(this.getAttribute('data-p'));});
  }
  var want=(location.search.match(/[?&]s=([a-z-]+)/)||[])[1];
  if(want&&document.getElementById('p-'+want)) show(want);
})();
</script>
</body>
</html>
"""

html = HTML % {"tokens": TOKENS_CSS, "tabs": tab_html, "panels": "".join(panels), "dark": M_DARK}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）" % (OUT, len(html.encode("utf-8"))))
for s in S.SCOPES:
    print("  %-22s Marble %3d / 我 %3d" % (s["title"], s["n_mar"], s["n_our"]))
