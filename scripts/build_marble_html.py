# -*- coding: utf-8 -*-
"""把 build_marble_compare.py 的结果画成一张对照图：output/web/marble.html。

复用全站 tokens.css（纸色底 + 数学蓝），双击即用、不联网。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# 直接借对照脚本的统计，不重复一遍口径
import build_marble_compare as C  # noqa: E402

TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "marble.html")

rows = C.rows
RATE = C.RATE
N_MAR, N_OUR_ORIG, N_OUR_SUP = len(C.mpri), C.N_OUR_ORIG, C.N_OUR_SUP
N_OUR = N_OUR_ORIG + N_OUR_SUP
N_OUR_MAIN = len(C.main)
N_ALL = len(C.mall)

W = 1120
LAB_W = 252
BAR_X = 258
BAR_W = 452
BADGE_X = 760
BADGE_W = 96
ROW_H = 58
TOP = 22
H = TOP + ROW_H * len(rows) + 46
MAX = max(r["mar"] for r in rows)
UNIT = BAR_W / float(MAX)


def wrap_name(name, limit=26):
    """长 domain 名按 ' & ' 折成两行——SVG 没有自动换行。"""
    if len(name) <= limit or " & " not in name:
        return [name]
    head, tail = name.split(" & ", 1)
    return [head, "& " + tail]

M_LIGHT = "#b9cde5"
M_DARK = "#1e63b0"
INK = "#2e2a26"
MUTED = "#7a7168"
SUB = "#4a453d"
LINE = "#ecdfca"

svg = []
A = svg.append

# 补录段的斜纹：整条仍是同一种深蓝，只在补回来的那半盖上纸色斜线——
# 远看是一根条，近看能数出「哪半是补的」
A('<defs><pattern id="hsup" width="8" height="8" patternUnits="userSpaceOnUse" '
  'patternTransform="rotate(45)">'
  '<line x1="0" y1="0" x2="0" y2="8" stroke="#fff8ee" stroke-width="2.4" opacity=".75"/>'
  '</pattern></defs>')


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---- 行（图例放在页面里，SVG 不重复一遍）----
for i, r in enumerate(rows):
    y = TOP + i * ROW_H
    ml = r["mar"] * UNIT
    ol = r["our"] * UNIT
    # 左标签：英文 domain 名 + 中文名（中文行带上补录条数），计数不用再写一遍——
    # 两条的尾巴数字就在条末端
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
    # 两条
    A('<rect x="%d" y="%d" width="%.1f" height="11" rx="3" fill="%s"/>'
      % (BAR_X, y + 8, max(ml, 2), M_LIGHT))
    if r["our"]:
        # 整条先铺满（含补录），再把补回来的那半盖上纸色斜纹
        o_in = (r["our"] - r["sup"]) * UNIT
        o_sup = r["sup"] * UNIT
        A('<rect x="%d" y="%d" width="%.1f" height="11" rx="3" fill="%s"/>'
          % (BAR_X, y + 23, max(ol, 2), M_DARK))
        if r["sup"]:
            A('<rect x="%.1f" y="%d" width="%.1f" height="11" rx="3" fill="url(#hsup)"/>'
              % (BAR_X + o_in, y + 23, max(o_sup, 2)))
            A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#fff8ee" stroke-width="1.5"/>'
              % (BAR_X + o_in, y + 23, BAR_X + o_in, y + 34))
    # 尾巴数字
    A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
      % (BAR_X + ml + 6, y + 17, "#9a9284", r["mar"]))
    if r["our"]:
        A('<text x="%.0f" y="%d" font-size="11.5" fill="%s">%d</text>'
          % (BAR_X + ol + 6, y + 32, "#6f89ab", r["our"]))
    # 徽章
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
    else:
        bg, bd, fg = "#fdf3e4", "#f0dcc0", "#8a4d12"
        txt = "只有它有"
    A('<rect x="%d" y="%d" width="%d" height="22" rx="11" fill="%s" stroke="%s"/>'
      % (BADGE_X, y + 6, BADGE_W, bg, bd))
    A('<text x="%d" y="%d" text-anchor="middle" font-size="11.5" fill="%s">%s</text>'
      % (BADGE_X + BADGE_W / 2, y + 21, fg, txt))
    # 分隔线
    if i:
        A('<line x1="0" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
          % (y - 6, W, y - 6, LINE))

# ---- 底部刻度 ----
ay = TOP + ROW_H * len(rows) - 6
A('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>'
  % (BAR_X, ay, BAR_X + BAR_W, ay, "#d9cdb8"))
for t in (0, 10, 20, 30, 40, 50, 60):
    x = BAR_X + t * UNIT
    A('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#d9cdb8"/>' % (x, ay, x, ay + 5))
    A('<text x="%.1f" y="%d" text-anchor="middle" font-size="11" fill="#b3a893">%d</text>'
      % (x, ay + 19, t))

TOKENS_CSS = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>小学数学 × Marble：按领域对照</title>
<style>
%(tokens)s
  *{box-sizing:border-box}
  .wrap{max-width:1180px;margin:0 auto;padding:34px 20px 70px}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
  h1{margin:0 0 10px;font-size:30px;line-height:1.3;letter-spacing:-.01em}
  .lede{margin:0 0 20px;max-width:64ch;font-size:15px;color:#57534c}
  .scope{margin:0 0 22px;max-width:64ch;padding-left:13px;border-left:2px solid var(--brand);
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
  .note{display:grid;grid-template-columns:104px 1fr;gap:14px;padding:8px 0;font-size:13px;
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
  <p class="kicker">对照 · 人教版小学数学 × Marble taxonomy（同一把六年尺）</p>
  <h1>同样六年，Marble 切成 %(n_mar)d 条，我们切成 %(n_our)d 条</h1>
  <p class="lede">两个体系不是同一种东西：Marble 按「可教的一个想法」切，一条能单独教、单独测；
  我们按教材的单元目标切，一条是一册书一个单元里的一句话。所以条数差 %(rate).2f 倍是粒度差，不是谁更全。
  真正要比的是：<b>扣掉这个粒度差之后，哪一块谁切得更细</b>。我们的 %(n_our)d 条里，
  有 <b>%(n_sup)d 条是从教材的活动单元里补回来的</b>——那几块教材编成了活动页，当初整块记成一条 activity，
  里面的知识点一条都没进图。</p>
  <p class="scope">口径四条，改任何一条结论都会翻：<b>①</b> 每个教材主题只挂一个 Marble domain，
  挂法按 Marble 的切法（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；
  <b>②</b> Marble 侧只取年龄整段落在 5–13 岁的 %(n_mar)d 条（本项目 1–6 年级 = 6–12 岁，前后各放宽 1 岁）；
  <b>③</b> 本项目算 <b>%(n_our)d 条 = 进图 %(n_orig)d + 补录 %(n_sup)d</b>，activity / review 本身仍不入——
  这一层只取小学 12 册，初中六册 197 条不在同一把尺上（见第二层）；
  <b>④</b> 补录的粒度与 <code>concepts.json</code> 一致——一个板块一条，不按 Marble 的 micro-topic 拆细。</p>
  <ul class="stats">
    <li>Marble 数学全量 <b>%(n_all)d</b> 条</li>
    <li>小学段可比 <b>%(n_mar)d</b> 条</li>
    <li>本项目 <b>%(n_our)d</b> 条<span style="color:#8a8275">（进图 %(n_orig)d + 补录 %(n_sup)d）</span></li>
    <li>粒度换算率 <b>%(rate).2f</b></li>
  </ul>

  <div class="chart">
    <svg viewBox="0 0 %(w)d %(h)d" role="img" aria-label="12 个 domain 的双条对照">
%(svg)s
    </svg>
  </div>
  <div class="legend">
    <span><i style="background:%(light)s"></i>Marble（小学段）</span>
    <span><i style="background:%(dark)s"></i>本项目</span>
    <span><i class="hatch"></i>斜纹那段 = 活动页补录</span>
    <span>徽章「缺 +n」= 按我们的粒度，这块还少 n 条；「更细 n」= 这块我们比它多切了 n 条</span>
  </div>

  <div class="notes">
    <p class="noteshead">图上看不出来的四件事</p>
    <div class="note"><b>测量那一行</b><span>补录前这一行只有 %(meas_orig)d 条，对它 %(meas_mar)d 条，判「它细得多」。
      差的那些不是教材没教——时间（认钟表、年月日、24 时计时法）、
      人民币（元角分、换钱找零）、质量（克千克吨、读秤）、长度测量（身体尺）在教材里编成了活动单元，
      抽取时整块记成一条 activity，里面一条知识点都没进图。按原页补回 %(meas_sup)d 条以后，
      我方 %(meas_our)d 条比它 %(meas_mar)d 条，翻成「我细得多」。<b>第一层到这里定稿。</b></span></div>
    <div class="note"><b>分数这一行</b><span>结论完全取决于小数放哪：本图按 Marble 的切法把小数并进 Fractions，
      于是 %(frac_our)d 比 %(frac_mar)d、判「我略细」；若按教材口径让小数独立成一线
      （小数那 %(frac_dec)d 条从这一行划走），立刻变成 %(frac_alt)d 比 %(frac_mar)d、判「它细得多」。
      同一个领域，两个相反结论。</span></div>
    <div class="note"><b>补录的粒度</b><span>%(n_sup)d 条是按「一个板块一条」补的，和 <code>concepts.json</code> 一样粗。
      若按 Marble 的 micro-topic 拆，光时间一块就能拆出二三十条，测量会一路「更细」到失真；
      反过来若只补到单元级（4 条），测量仍会显示「缺」。粒度选在课时目标这一层，是为了让两边还能比。</span></div>
    <div class="note"><b>结构差异</b><span>Marble 的 %(n_all)d 条之间有 1,213 条前置边（hard/soft + 一句理由），
      同一个概念可以跨年龄反复出现；我们一条概念绑一册教材的一条目标，没有前置边，
      先后关系只能从册次读。所以这张图只能比「切得细不细」，比不了「先学什么后学什么」——那是第二层。</span></div>
  </div>

  <footer>
    数据：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1 的
    <code>data/topics.json</code>（数学 %(n_all)d 条，ODbL-1.0 / CC-BY-SA-4.0）；本项目
    <code>data/derived/concepts.json</code>（小学 12 册口径 %(n_orig)d 条，全库 422 条含初中六册）与其补录层
    <code>data/derived/concepts_supplement.json</code>（%(n_sup)d 条，每条带印刷页页码）。
    映射表 <code>data/derived/marble_map.json</code>，
    生成脚本 <code>scripts/build_marble_compare.py</code> + <code>scripts/build_marble_html.py</code>。
    这张图只做领域级对照，不做逐条匹配——两边的「一条」不是同一个东西。
  </footer>
</div>
</body>
</html>
"""

MEAS = next(r for r in rows if r["domain"] == "Measurement")
FRAC = next(r for r in rows if r["domain"] == "Fractions")
# 小数在 Fraction 域里被并进去的那几条：图注里的反事实要用真数，不能手写
import unit_theme as _UT  # noqa: E402
FRAC_DEC = sum(1 for c in C.main if _UT.UNIT_THEME[c["unit_id"]] == "小数")

html = HTML % {
    "tokens": TOKENS_CSS,
    "n_mar": N_MAR, "n_our": N_OUR, "n_orig": N_OUR_ORIG, "n_sup": N_OUR_SUP,
    "n_all": N_ALL, "rate": RATE,
    "meas_mar": MEAS["mar"], "meas_our": MEAS["our"],
    "meas_orig": MEAS["orig"], "meas_sup": MEAS["sup"],
    "frac_mar": FRAC["mar"], "frac_our": FRAC["our"],
    "frac_dec": FRAC_DEC, "frac_alt": FRAC["our"] - FRAC_DEC,
    "w": W, "h": H, "svg": "\n".join(svg),
    "light": M_LIGHT, "dark": M_DARK,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节，%d 行）" % (OUT, len(html.encode("utf-8")), len(rows)))
