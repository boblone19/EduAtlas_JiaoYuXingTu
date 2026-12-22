# -*- coding: utf-8 -*-
"""把 marble_scopes.py 的四块对照画成一页：output/web/marble.html。

D-227：原来只有「数学 × 小学六年」一张图（标题「同样六年」）。现在四块并列：
数学·小学 / 数学·初中 / 科学 / 历史——每块自己的 Marble 年龄带、自己的分母、自己的换算率，
判定阈值共用一条，所以四块的「缺 / 更细」可以互相读。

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
def panel_math_pri(s):
    import build_marble_compare as M
    meas = next(r for r in s["rows"] if r["domain"] == "Measurement")
    frac = next(r for r in s["rows"] if r["domain"] == "Fractions")
    import unit_theme as UT
    frac_dec = sum(1 for c in M.main if UT.UNIT_THEME[c["unit_id"]] == "小数")
    lede = (
        "两个体系不是同一种东西：Marble 按「可教的一个想法」切，一条能单独教、单独测；"
        "我们按教材的单元目标切，一条是一册书一个单元里的一句话。所以条数差 %.2f 倍是粒度差，不是谁更全。"
        "真正要比的是：<b>扣掉这个粒度差之后，哪一块谁切得更细</b>。我们的 %d 条里，"
        "有 <b>%d 条是从教材的活动单元里补回来的</b>——那几块教材编成了活动页，当初整块记成一条 activity，"
        "里面的知识点一条都没进图。" % (s["rate"], s["n_our"], s["n_sup"]))
    notes = "\n".join([
        note("测量那一行",
             "补录前这一行只有 %d 条，对它 %d 条，判「它细得多」。差的那些不是教材没教——"
             "时间（认钟表、年月日、24 时计时法）、人民币（元角分、换钱找零）、"
             "质量（克千克吨、读秤）、长度测量（身体尺）在教材里编成了活动单元，抽取时整块记成一条 activity。"
             "按原页补回 %d 条以后，我方 %d 条比它 %d 条，翻成「我细得多」。"
             % (meas["orig"], meas["mar"], meas["sup"], meas["our"], meas["mar"])),
        note("分数这一行",
             "结论完全取决于小数放哪：本图按 Marble 的切法把小数并进 Fractions，于是 %d 比 %d、判「我略细」；"
             "若按教材口径让小数独立成一线（小数那 %d 条划走），立刻变成 %d 比 %d、判「它细得多」。"
             "同一个领域，两个相反结论。" % (frac["our"], frac["mar"], frac_dec,
                                            frac["our"] - frac_dec, frac["mar"])),
        note("补录的粒度",
             "%d 条是按「一个板块一条」补的，和 <code>concepts.json</code> 一样粗。"
             "若按 Marble 的 micro-topic 拆，光时间一块就能拆出二三十条，测量会一路「更细」到失真。"
             % s["n_sup"]),
        note("结构差异",
             "Marble 的数学 %d 条之间有 %s 条前置边（hard/soft + 一句理由），同一个概念可以跨年龄反复出现；"
             "我们一条概念绑一册教材的一条目标，没有前置边，先后关系只能从册次读。"
             "所以这张图只能比「切得细不细」，比不了「先学什么后学什么」。" % (s["n_all"], "{:,}".format(s["n_edges"]))),
    ])
    return dict(
        kicker="对照 ① · 人教版小学数学 × Marble taxonomy（同一把六年尺）",
        h1="同样六年，Marble 切成 %d 条，我们切成 %d 条" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径四条，改任何一条结论都会翻：<b>①</b> 每个教材主题只挂一个 Marble domain，"
               "挂法按 Marble 的切法（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；"
               "<b>②</b> Marble 侧只取年龄整段落在 5–13 岁的 %d 条（本项目 1–6 年级 = 6–12 岁，前后各放宽 1 岁）；"
               "<b>③</b> 本项目算 <b>%d 条 = 进图 %d + 补录 %d</b>，activity / review 本身仍不入；"
               "<b>④</b> 补录的粒度与 <code>concepts.json</code> 一致——一个板块一条，不按 Marble 的 micro-topic 拆细。"
               % (s["n_mar"], s["n_our"], s["n_orig"], s["n_sup"])),
        stats=[("Marble 数学全量", "%d 条" % s["n_all"]),
               ("小学段可比", "%d 条" % s["n_mar"]),
               ("本项目", "%d 条" % s["n_our"]),
               ("粒度换算率", "%.2f" % s["rate"])],
        legend=[("light", "Marble（小学段）"), ("dark", "本项目"), ("hatch", "斜纹 = 活动页补录")],
        notes=notes)


def panel_math_jun(s):
    rows = {r["domain"]: r for r in s["rows"]}
    geo, alg = rows["Geometry"], rows["Algebra"]
    lede = (
        "初中这块是上一块的对折：Marble 的数学重心压在 5–13 岁，"
        "整段落在 11–16 岁的只有 <b>%d 条</b>；我们七至九年级 %d 册 %d 个单元切出 <b>%d 条</b>"
        "（其中湘教补充册 %d 册 %d 条），按它的粒度折算率只有 <b>%.2f</b>。"
        "也就是说：<b>初中数学是我们比它细</b>，而且是它一条 ≈ 我们 %.1f 条那种细。"
        % (s["n_mar"], s["n_books"], s["n_units"], s["n_our"], s["n_hn_books"], s["n_hn"],
           s["rate"], 1 / s["rate"]))
    zero = [r["domain"] for r in s["rows"]
            if r["our"] == 0 and r["verdict"] == "只有它有"]
    notes = "\n".join([
        note("几何、代数两块",
             "它是 %d / %d、我们 %d / %d，两块都判「我细得多」。"
             "不是它不讲几何代数——它把大量几何代数放在 5–13 岁段（小学那块里 Geometry %d、Algebra %d），"
             "初中段只留了收尾的几条。"
             % (geo["mar"], geo["our"], alg["mar"], alg["our"],
                panel_math_pri.n_geo, panel_math_pri.n_alg)),
        note("四行「只有它有」",
             "%s 这一组在初中段它是 %d 条、我们 0 条，看着像我们缺；"
             "其实是年龄带口径：这几块它全放在小学段（5–13 岁），初中段只剩零星几条。"
             "同一批内容，换一条年龄带就换了结论——这也是为什么两块必须分开摆，不能合成一行。"
             % ("、".join(zero) or "（无）",
                sum(rows[d]["mar"] for d in zero))),
        note("数学思维 9 条只有我有",
             "教材初中把「运算律、推理、数学建模」编成了独立的一列（教材的「数学活动」「探究」），"
             "Marble 在 11–16 岁段没有对应域。这条反过来证：判定阈值对两边是对称的，不是只挑它的长处。"),
        note("年龄不是年级",
             "Marble 的 ageRange 是近似区间，不是中国册次。这里用 11–16 岁对 7–9 年级（12–15 岁），"
             "前后各放宽 1 岁，和小学那块同一个做法；若要严格同岁，这一块只剩 %d 条可比。"
             % sum(1 for r in s["rows"] if r["mar"])),
    ])
    return dict(
        kicker="对照 ② · 人教版初中数学 × Marble taxonomy（另一把三年尺）",
        h1="初中三年，Marble 只剩 %d 条，我们切到 %d 条" % (s["n_mar"], s["n_our"]),
        lede=lede,
        scope=("口径三条：<b>①</b> Marble 侧取 ageRange 整段落在 11–16 岁的 %d 条，"
               "对应七至九年级 12–15 岁，前后各放宽 1 岁；<b>②</b> 我方取 <code>concepts.json</code> 里 "
               "grade ≥ 7 的 concept + skill <b>%d 条</b>（人教 %d 册 %d 单元 + 湘教补充 %d 册 %d 条，补录 %d 条），"
               "「综合实践」单元不挂主题、不入；<b>③</b> 主题→domain 沿用同一张 "
               "<code>marble_map.json</code>，判定阈值与上一块完全相同。"
               % (s["n_mar"], s["n_our"], s["n_books"], s["n_units"], s["n_hn_books"],
                  s["n_hn"], s["n_sup"])),
        stats=[("Marble 数学全量", "514 条"),
               ("初中段可比", "%d 条" % s["n_mar"]),
               ("本项目", "%d 条" % s["n_our"]),
               ("粒度换算率", "%.2f" % s["rate"])],
        legend=[("light", "Marble（11–16 岁）"), ("dark", "本项目（7–9 年级）")],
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
    lede = (
        "历史这块只有一边：Marble 有 <b>%d 个域 %d 条</b>，从古埃及、古希腊罗马到中世纪、近现代，"
        "外加「历史思维」和「家庭与社区史」两域；我们<b>还没有人教历史册</b>，所以这一栏不是对照，"
        "是<b>照它开册的目录</b>。人教历史七至九年级 6 册抽完以后，这张图才有第二根条。"
        % (s["n_dom_mar"], s["n_mar"]))
    notes = "\n".join([
        note("它的切法",
             "它按<b>文明 / 时段</b>切域，不按中国教材的「朝代 + 主题」切："
             "古埃及、古希腊罗马、中世纪各成一域，近现代史只有 15 条，"
             "「历史思维」（怎么读史料、怎么判因果）单列 11 条。"),
        note("照它开册的顺序",
             "先补「历史思维」（11 条，方法层，能跨册复用），再按文明域补内容；"
             "「家庭与社区史」7 条是我们教材里完全没有的一域，最省事的做法是并进七年级上册的开学单元。"),
        note("对比方法不变",
             "抽完 6 册以后，照数学那块做：每个单元挂一个域，扣掉整体粒度差再看哪块谁细。"
             "映射表另开一份 <code>marble_hist_map.json</code>，脚本不用改。"),
    ])
    return dict(
        kicker="对照 ④ · 人教历史（待补）× Marble History（按 domain）",
        h1="历史：它 %d 个域 %d 条，我们 0 条" % (s["n_dom_mar"], s["n_mar"]),
        lede=lede,
        scope=("口径两条：<b>①</b> Marble 侧取 History 全部 %d 条（%s）；"
               "<b>②</b> 我方 = 0 条 —— 人教历史 7–9 年级 6 册尚未抽取，"
               "本栏只摆海外侧的域清单，不编造我方的数。" % (s["n_mar"], s["band"])),
        stats=[("Marble History", "%d 条 / %d 域" % (s["n_mar"], s["n_dom_mar"])),
               ("我方册数", "0 册"),
               ("可比性", "待补册")],
        legend=[("light", "Marble History"), ("dark", "我方（暂无）")],
        notes=notes)


# 上一块图注要引这一块的数，先算出来挂上去
import build_marble_compare as _M  # noqa: E402
panel_math_pri.n_geo = next(r["mar"] for r in _M.rows if r["domain"] == "Geometry")
panel_math_pri.n_alg = next(r["mar"] for r in _M.rows if r["domain"] == "Algebra")

TOKENS_CSS = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

TABS = [("math-pri", "数学 · 小学"), ("math-jun", "数学 · 初中"),
        ("sci", "科学"), ("hist", "历史")]

panels = []
for i, s in enumerate(S.SCOPES):
    p = {"math-pri": panel_math_pri, "math-jun": panel_math_jun,
         "sci": panel_sci, "hist": panel_hist}[s["id"]](s)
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
<title>Marble × 人教版：按领域对照（数学 · 科学 · 历史）</title>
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
  <p class="topline">对照 · Marble os-taxonomy v1 × 本项目（人教版）——按 Marble 的 domain 维度，四块各用各的尺子</p>
  <nav class="tabs">%(tabs)s</nav>
%(panels)s
  <footer>
    数据：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1 的
    <code>data/topics.json</code>（1810 条，ODbL-1.0 / CC-BY-SA-4.0）与 <code>dependencies.json</code>；
    本项目 <code>data/derived/concepts.json</code>（数学）、<code>data/derived/phy|chem/*/knowledge_index.json</code>
    （物理 / 化学单元目标）、<code>data/derived/concepts_supplement.json</code>（活动页补录）。
    映射表 <code>marble_map.json</code>（数学主题→域）、<code>marble_sci_map.json</code>（物理化学单元→域）。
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
