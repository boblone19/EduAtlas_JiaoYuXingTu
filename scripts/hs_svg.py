# -*- coding: utf-8 -*-
"""把教材里的「可计算结构图」生成为内联 SVG（第 1 批：8.3-1 条形图、第八章框图、图 5.3-9/10）。

规矩（见 docs/DECISIONS.md D-501）：
  · 图内最小字不小于正文的 0.8 倍，先定字号再反推 viewBox；
  · 套色沿用教材：曲线 #e5007d、辅助线 #2aa8e0、指示箭头 #f0a020、结构框 #2fa8e0；
  · 曲线用参数化控制点，不手绘近似；
  · 数据来自正文表格的图才用真实数据，示意类图按原图形态重建。

用法：python scripts/hs_svg.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "output" / "web" / "hs" / "img"

# 图跟着册走：每册 <book>/img/。写盘前按图名找它现属的那一册（回迁后一张图只在一册里），
# 五册都没有就退回 hs/img 并提示人工移入——不按图名猜册号，猜错会把图写进别的册。
MATH = ROOT / "output" / "web" / "hs" / "math"
BOOK_IMG = [MATH / b / "img" for b in
            ("math-a-g1a", "math-a-g1b", "math-a-g2a", "math-a-g2b", "math-a-g2c")]


def dst_of(name):
    """返回这张图应当写入的路径：落在它现属那册的 img/ 下。"""
    for d in BOOK_IMG:
        if (d / name).exists():
            return d / name
    print("! %s 不在任何册的 img/ 里，先落 hs/img，请人工移入对应册" % name)
    return IMG / name


# ---------------------------------------------------------------- 8.3-1 等高堆积条形图
JIA = 10 / 43.0   # 甲校优秀率（表 8.3-2：10 / 43）
YI = 7 / 45.0     # 乙校优秀率（表 8.3-2：7 / 45）


def fig831() -> str:
    """图 8.3-1：甲、乙两校数学成绩优秀率的等高堆积条形图。viewBox 400×300。"""
    x0, x1, y0, y1 = 56, 270, 22, 250   # 绘图区
    h = y1 - y0
    grid, ticks = [], []
    for i in range(6):
        v = i / 5.0
        y = y1 - v * h
        grid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x0, y, x1, y))
        ticks.append('<text x="%.1f" y="%.1f" text-anchor="end">%.1f</text>' % (x0 - 8, y + 4.5, v))

    def stack(cx, rate, label):
        bw = 52
        yb = y1 - rate * h
        return (
            '<rect x="%.1f" y="%.1f" width="%d" height="%.1f" fill="#1a8fc0"/>'
            '<rect x="%.1f" y="%.1f" width="%d" height="%.1f" fill="#f05a22"/>'
            '<text x="%.1f" y="272" text-anchor="middle" font-size="14">%s</text>'
            % (cx - bw / 2, yb, bw, y1 - yb,
               cx - bw / 2, y0, bw, yb - y0,
               cx, label)
        )

    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300" role="img"
     aria-label="甲、乙两校数学成绩优秀率的等高堆积条形图">
  <rect width="400" height="300" fill="#fff"/>
  <g stroke="#c9c9c9" stroke-width="1">%(grid)s</g>
  <rect x="%(x0)d" y="%(y0)d" width="%(w)d" height="%(h)d" fill="none"
        stroke="#9a9a9a" stroke-width="1"/>
  <g font-family="SimSun, 宋体, serif" font-size="13" fill="#1a1a1a">%(ticks)s</g>
  %(b1)s
  %(b2)s
  <g font-family="SimSun, 宋体, serif" font-size="14" fill="#1a1a1a">
    <rect x="292" y="66" width="13" height="13" fill="#f05a22"/>
    <text x="312" y="77">优秀</text>
    <rect x="292" y="106" width="13" height="13" fill="#1a8fc0"/>
    <text x="312" y="117">不优秀</text>
  </g>
</svg>
""" % {"grid": "".join(grid), "ticks": "".join(ticks), "x0": x0, "y0": y0,
       "w": x1 - x0, "h": h, "b1": stack(110, JIA, "甲校"), "b2": stack(216, YI, "乙校")}


# ---------------------------------------------------------------- 第八章知识结构框图
S18 = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 306" role="img"
     aria-label="第八章知识结构框图：成对数据分为数值变量与分类变量两条研究路线">
  <rect width="1200" height="306" fill="#fff"/>
  <g fill="none" stroke="#2fa8e0" stroke-width="1.9" stroke-linecap="square">
    <rect x="34" y="109" width="218" height="72"/>
    <rect x="555" y="69" width="201" height="70"/>
    <rect x="555" y="208" width="185" height="70"/>
    <rect x="840" y="38" width="310" height="63"/>
    <rect x="840" y="147" width="310" height="63"/>
    <rect x="840" y="214" width="200" height="66"/>
    <path d="M252 145 H284 V88 H555"/>
    <path d="M284 145 V229 H555"/>
    <path d="M756 104 H780 V69.5 H840"/>
    <path d="M780 104 V178.5 H840"/>
    <path d="M740 243 H840"/>
  </g>
  <g font-family="SimSun, 宋体, serif" font-size="26" fill="#1a1a1a" text-anchor="middle">
    <text x="143" y="154">成对数据</text>
    <text x="417" y="80">数值变量</text>
    <text x="417" y="221">分类变量</text>
    <text x="655" y="113">相关性</text>
    <text x="647" y="252">2×2 列联表</text>
    <text x="995" y="78">样本相关系数</text>
    <text x="995" y="187">一元线性回归模型</text>
    <text x="940" y="256">独立性检验</text>
  </g>
</svg>
"""


# ---------------------------------------------------------------- 图 5.3-9 / 5.3-10
S532 = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 320" role="img"
     aria-label="图 5.3-9 与图 5.3-10：跳水高度函数的极大值点与导数正负">
  <defs>
    <marker id="ax" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#222"/></marker>
    <marker id="or" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7.5" markerHeight="7.5"
            orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#f0a020"/></marker>
  </defs>
  <rect width="760" height="320" fill="#fff"/>
  <g stroke="#222" stroke-width="2" fill="none" stroke-linecap="round">
    <line x1="96" y1="258" x2="96" y2="52" marker-end="url(#ax)"/>
    <line x1="76" y1="258" x2="268" y2="258" marker-end="url(#ax)"/>
  </g>
  <g font-family="Times New Roman, serif" font-style="italic" font-size="22" fill="#222">
    <text x="78" y="46">h</text>
    <text x="256" y="288">t</text>
    <text x="70" y="286">O</text>
    <text x="106" y="286">a</text>
    <text x="148" y="286">b</text>
  </g>
  <path d="M96 212 C97 156 103 106 117 101 C133 99 148 178 153 252 C155 276 157 292 158 302"
        fill="none" stroke="#e5007d" stroke-width="2.6" stroke-linecap="round"/>
  <line x1="118" y1="107" x2="118" y2="258" stroke="#2aa8e0" stroke-width="2"
        stroke-dasharray="7 6"/>
  <ellipse cx="118" cy="101" rx="15" ry="12" fill="none" stroke="#222" stroke-width="1.5"
           stroke-dasharray="4 4"/>
  <path d="M134 106 L448 250" stroke="#f0a020" stroke-width="2" fill="none"
        marker-end="url(#or)"/>
  <line x1="392" y1="118" x2="748" y2="118" stroke="#2aa8e0" stroke-width="2.6"/>
  <path d="M478 268 C496 186 512 118 566 116 C620 118 636 186 654 268"
        fill="none" stroke="#e5007d" stroke-width="2.6" stroke-linecap="round"/>
  <line x1="566" y1="118" x2="566" y2="284" stroke="#2aa8e0" stroke-width="2"
        stroke-dasharray="7 6"/>
  <text x="566" y="100" text-anchor="middle" font-family="Times New Roman, serif"
        font-style="italic" font-size="23" fill="#222">h′(a)=0</text>
  <text x="428" y="178" text-anchor="middle" font-family="SimSun, 宋体, serif"
        font-size="19" fill="#1a1a1a">单调递增</text>
  <text x="420" y="210" text-anchor="end" font-family="Times New Roman, serif"
        font-style="italic" font-size="21" fill="#1a1a1a">h′(t)</text>
  <text x="425" y="210" text-anchor="start" font-family="Times New Roman, serif"
        font-size="21" fill="#1a1a1a">&gt;0</text>
  <text x="702" y="178" text-anchor="middle" font-family="SimSun, 宋体, serif"
        font-size="19" fill="#1a1a1a">单调递减</text>
  <text x="694" y="210" text-anchor="end" font-family="Times New Roman, serif"
        font-style="italic" font-size="21" fill="#1a1a1a">h′(t)</text>
  <text x="699" y="210" text-anchor="start" font-family="Times New Roman, serif"
        font-size="21" fill="#1a1a1a">&lt;0</text>
</svg>
"""


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    figs = [("t831.svg", fig831()), ("s18.svg", S18), ("s532.svg", S532)]
    figs += c18_all()
    figs += c13a()
    figs += c13b()
    figs += c13c()
    figs += c13d()
    figs += c13e()
    figs += c13f()
    figs += c13g()
    for name, txt in figs:
        p = dst_of(name)
        p.write_text(txt, encoding="utf-8")
        print("%-12s %6.1f KB" % (name, p.stat().st_size / 1024.0))


# ================================================================= 第 18 章 · 散点与残差系列
# 原始观测值全部取自节页正文的表格，不另行构造：
#   表 8.1-1 成年人年龄与脂肪含量 14 组；表 8.2-1 父亲/儿子身高 14 组（残差见 8.2-2 的表）；
#   表 8.2-3 胸径/树高 12 组；短跑纪录 1896–1968 共 8 组（含变换后的 x）。
FATHER = [(174, 176), (170, 176), (173, 170), (169, 170), (182, 185), (172, 176), (180, 178),
          (172, 174), (168, 170), (166, 168), (182, 178), (173, 172), (164, 165), (180, 182)]
RESID_F = [1.057, 4.413, -4.104, -0.748, 3.345, 2.735, -1.977, 0.735, 0.091, -0.231,
           -3.655, -2.104, -1.553, 2.023]
DBH = [(18.1, 18.8), (20.1, 19.2), (22.2, 21.0), (24.4, 21.0), (26.0, 22.1), (28.3, 22.1),
       (29.6, 22.4), (32.4, 22.6), (33.7, 23.0), (35.7, 24.3), (38.3, 23.9), (40.2, 24.7)]
RESID_D = [-0.6, -0.7, 0.6, 0.1, 0.8, 0.2, 0.2, -0.3, -0.2, 0.6, -0.5, -0.2]
SPRINT = [(1896, 11.80), (1912, 10.60), (1921, 10.40), (1930, 10.30), (1936, 10.20),
          (1956, 10.10), (1960, 10.00), (1968, 9.95)]
XFORM = [(0.00, 11.80), (2.83, 10.60), (3.26, 10.40), (3.56, 10.30), (3.71, 10.20),
         (4.11, 10.10), (4.17, 10.00), (4.29, 9.95)]
FAT = [(23, 9.5), (27, 17.8), (39, 21.2), (41, 25.9), (45, 27.5), (49, 26.3), (50, 28.2),
       (53, 29.6), (54, 30.2), (56, 31.4), (57, 30.8), (58, 33.5), (60, 35.2), (61, 34.6)]

W, H = 640, 376
PX0, PX1, PY0, PY1 = 66, 596, 56, 300   # 绘图区（含浅蓝底）


def _scatter(pts, xlim, ylim, xt, yt, xl, yl, lines=(), resid=None, formula=None,
             color="#e2603c", bg="blue", r=4.2) -> str:
    """通用散点图：浅蓝绘图区 + 横网格 + 轴箭头 + 可选的直线/残差竖线/公式标注。"""
    def sx(x):
        return PX0 + (x - xlim[0]) / float(xlim[1] - xlim[0]) * (PX1 - PX0)

    def sy(y):
        return PY1 - (y - ylim[0]) / float(ylim[1] - ylim[0]) * (PY1 - PY0)

    grid = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (PX0, sy(v), PX1, sy(v))
                   for v in yt)
    ytxt = "".join('<text x="%d" y="%.1f" text-anchor="end">%s</text>' % (PX0 - 10, sy(v) + 6.5, v)
                   for v in yt)
    xtxt = "".join('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (sx(v), PY1 + 26, v)
                   for v in xt)

    dots = "".join('<circle cx="%.1f" cy="%.1f" r="%.1f"/>' % (sx(x), sy(y), r) for x, y in pts)

    seg = []
    for ln in lines:
        seg.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
                   % (sx(ln[0]), sy(ln[1]), sx(ln[2]), sy(ln[3]), ln[4], ln[5],
                      ' stroke-dasharray="6 5"' if len(ln) > 6 and ln[6] else ""))
    resid_svg = ""
    if resid:
        b0, b1 = resid
        resid_svg = "".join(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e0483c" stroke-width="1.6"/>'
            % (sx(x), sy(y), sx(x), sy(b0 + b1 * x)) for x, y in pts)
    fx = ""
    if formula:
        txt, ax, ay = formula
        fx = ('<text x="%.1f" y="%.1f" font-family="Times New Roman, serif" '
              'font-style="italic" font-size="17" fill="#111">%s</text>' % (sx(ax), sy(ay), txt))

    panel = ('<rect x="%d" y="%d" width="%d" height="%d" fill="#d8eaf8"/>'
             % (PX0, PY0, PX1 - PX0, PY1 - PY0)) if bg == "blue" else ""
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %(w)d %(h)d" role="img">
  <rect width="%(w)d" height="%(h)d" fill="#fff"/>
  %(panel)s
  <g stroke="#94a3ad" stroke-width="1">%(grid)s</g>
  <g stroke="#1a1a1a" stroke-width="1.6" fill="none">
    <line x1="%(PX0)d" y1="%(PY1)d" x2="%(PX0)d" y2="44"/>
    <line x1="48" y1="%(PY1)d" x2="612" y2="%(PY1)d"/>
    <path d="M%(PX0)d 52 l-5 10 h10 z" fill="#1a1a1a" stroke="none"/>
    <path d="M604 %(PY1)d l10 -5 v10 z" fill="#1a1a1a" stroke="none"/>
  </g>
  <g font-family="SimSun, 宋体, serif" font-size="19" fill="#1a1a1a">
    %(ytxt)s
    %(xtxt)s
    <text x="%(PX0)d" y="36" font-size="21">%(yl)s</text>
    <text x="%(xlx).1f" y="%(xly).1f" text-anchor="end" font-size="20"
          stroke="#fff" stroke-width="3.5" paint-order="stroke">%(xl)s</text>
  </g>
  %(resid)s
  <g fill="%(color)s">%(dots)s</g>
  %(seg)s
  %(fx)s
</svg>
""" % {"w": W, "h": H, "panel": panel, "grid": grid, "ytxt": ytxt, "xtxt": xtxt,
       "PX0": PX0, "PY1": PY1, "yl": yl, "xl": xl, "xlx": PX1, "xly": PY1 + 54,
       "resid": resid_svg,
       "dots": dots, "seg": "".join(seg), "fx": fx, "color": color}


F_XT = [160, 165, 170, 175, 180, 185]
F_YT = [160, 165, 170, 175, 180, 185, 190]
D_XT = [15, 20, 25, 30, 35, 40, 45]
D_YT = [16, 18, 20, 22, 24, 26]
S_XT = [1890, 1900, 1910, 1920, 1930, 1940, 1950, 1960, 1970]
S_YT = [9.5, 10.0, 10.5, 11.0, 11.5, 12.0]


def c18_all():
    """第 18 章 15 张图（散点 / 直线 / 残差），返回 (文件名, svg) 列表。"""
    out = []
    out.append(("t811.svg", _scatter(
        FAT, (14, 66), (0, 42), [15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65], [0, 5, 10, 15, 20, 25, 30, 35, 40],
        "年龄/岁", "脂肪含量/%", color="#d81b60", bg="white")))

    out.append(("t821.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm")))
    out.append(("t822.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm",
                                     lines=[(165, 166, 182, 185, "#1b8fe0", 2.2)])))
    out.append(("t823.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm",
                                     lines=[(164, 162, 183, 186, "#1b8fe0", 2.2)])))
    out.append(("t824.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm",
                                     lines=[(163, 171, 183, 179, "#1a1a1a", 2.0),
                                            (164, 167.5, 182.5, 184, "#1b8fe0", 2.2),
                                            (164, 165.5, 182, 185.5, "#e5007d", 2.2)])))
    out.append(("t825.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm",
                                     lines=[(164, 166, 182, 184, "#1b8fe0", 2.2)],
                                     resid=(28.957, 0.839))))
    out.append(("t826.svg", _scatter(FATHER, (160, 186), (160, 191), F_XT, F_YT,
                                     "父亲身高/cm", "儿子身高/cm",
                                     lines=[(164, 166.5, 182, 181.7, "#1b8fe0", 2.2)],
                                     formula=("y=0.839x+28.957", 165, 172))))
    out.append(("t827.svg", _scatter(
        [(FATHER[i][0], RESID_F[i]) for i in range(len(FATHER))],
        (160, 186), (-5, 5.4), F_XT, [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5],
        "父亲身高/cm", "残差/cm")))

    out.append(("t829.svg", _scatter(DBH, (15, 46), (16, 26.6), D_XT, D_YT,
                                     "胸径/cm", "树高/m")))
    out.append(("t8210.svg", _scatter(DBH, (15, 46), (16, 26.6), D_XT, D_YT,
                                      "胸径/cm", "树高/m",
                                      lines=[(18, 19.3, 41, 25.1, "#1b8fe0", 2.2)],
                                      formula=("h=0.249 3d+14.84", 29.2, 19.1))))
    out.append(("t8211.svg", _scatter(
        [(DBH[i][0], RESID_D[i]) for i in range(len(DBH))],
        (15, 46), (-1.05, 1.05), D_XT, [-1.0, -0.5, 0.0, 0.5, 1.0],
        "胸径/cm", "残差/m")))

    out.append(("t8212.svg", _scatter(SPRINT, (1890, 1978), (9.5, 12.1), S_XT, S_YT,
                                      "年份", "纪录/s", color="#1a1a1a", r=3.6)))
    # t8213（图 8.2-13：散点 + 经验回归直线）已改成页内可拖动组件 w8213（D-515），
    # 这里不再生成，免得重建时又冒出一张没人引用的矢量图。
    out.append(("t8214.svg", _scatter(XFORM, (-0.2, 5), (9.5, 12.1), [0, 1, 2, 3, 4, 5], S_YT,
                                      "x", "Y/s", color="#1a1a1a", r=3.6)))
    out.append(("t8215.svg", _scatter(XFORM, (-0.2, 5), (9.5, 12.1), [0, 1, 2, 3, 4, 5], S_YT,
                                      "x", "Y/s", color="#1a1a1a", r=3.6,
                                      lines=[(-0.2, 11.62, 4.4, 9.86, "#e5007d", 2.0)])))
    out += c18_rest()
    return out


# ------------------------------------------------------------- 子图工具：十字轴 / L 形轴小图
def _sub(ox, oy, w, h, xlim, ylim, xt, yt, pts, fill="#d81b60", r=3.2, fs=15,
         panel="#d8eaf8", mode="cross", xl=None, yl=None, num=True, O=True,
         dot_alpha=None, grid=None, style="math"):
    """在 (ox,oy,w,h) 区域里画一张小散点图（十字轴或 L 形轴），返回 svg 片段。"""
    ix0, ix1 = ox + (52 if style == "data" else 40), ox + w - 24
    iy0, iy1 = oy + 32, oy + h - 26

    def sx(x):
        return ix0 + (x - xlim[0]) / float(xlim[1] - xlim[0]) * (ix1 - ix0)

    def sy(y):
        return iy1 - (y - ylim[0]) / float(ylim[1] - ylim[0]) * (iy1 - iy0)

    p = ['<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (ox, oy, w, h, panel)]
    if grid:
        p.append('<g stroke="#94a3ad" stroke-width="1">%s</g>' % "".join(
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (ix0, sy(v), ix1, sy(v)) for v in grid))

    if mode == "cross":
        cy, cx = sy(0), sx(0)
        p.append('<g stroke="#1a1a1a" stroke-width="1.5" fill="none">'
                 '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>'
                 '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d"/>'
                 '<path d="M%d %.1f l10 -4.5 v9 z" fill="#1a1a1a" stroke="none"/>'
                 '<path d="M%.1f %d l-4.5 -10 h9 z" fill="#1a1a1a" stroke="none"/>'
                 '</g>' % (ix0 - 10, cy, ix1 + 16, cy, cx, iy1 + 10, cx, iy0 - 14,
                           ix1 + 8, cy, cx, iy0 - 6))
    else:
        p.append('<g stroke="#1a1a1a" stroke-width="1.5" fill="none">'
                 '<line x1="%d" y1="%d" x2="%d" y2="%d"/>'
                 '<line x1="%d" y1="%d" x2="%d" y2="%d"/>'
                 '<path d="M%d %d l10 -4.5 v9 z" fill="#1a1a1a" stroke="none"/>'
                 '<path d="M%d %d l-4.5 -10 h9 z" fill="#1a1a1a" stroke="none"/>'
                 '</g>' % (ix0, iy1, ix1 + 16, iy1, ix0, iy1, ix0, iy0 - 14,
                           ix1 + 8, iy1, ix0, iy0 - 6))

    # 刻度 + 数字
    tk = []
    for v in xt:
        if mode == "cross":
            tk.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                      % (sx(v), sy(0) - 6, sx(v), sy(0) + 6))
            if num:
                tk.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d">%s</text>'
                          % (sx(v), sy(0) + 26, fs, v))
        else:
            tk.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d"/>' % (sx(v), iy1, sx(v), iy1 + 7))
            if num:
                tk.append('<text x="%.1f" y="%d" text-anchor="middle" font-size="%d">%s</text>'
                          % (sx(v), iy1 + 26, fs, v))
    for v in yt:
        if mode == "cross":
            tk.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                      % (sx(0) - 6, sy(v), sx(0) + 6, sy(v)))
            if num:
                tk.append('<text x="%.1f" y="%.1f" text-anchor="end" font-size="%d">%s</text>'
                          % (sx(0) - 10, sy(v) + 5, fs, v))
        else:
            tk.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (ix0 - 7, sy(v), ix0, sy(v)))
            if num:
                tk.append('<text x="%d" y="%.1f" text-anchor="end" font-size="%d">%s</text>'
                          % (ix0 - 11, sy(v) + 5, fs, v))
    p.append('<g stroke="#1a1a1a" stroke-width="1.3">%s</g>' % "".join(
        s for s in tk if s.startswith("<line")))
    p.append('<g font-family="SimSun, 宋体, serif" fill="#1a1a1a">%s</g>' % "".join(
        s for s in tk if s.startswith("<text")))

    if mode == "cross" and O:
        p.append('<text x="%.1f" y="%.1f" font-family="Times New Roman, serif" font-style="italic"'
                 ' font-size="%d" fill="#1a1a1a">O</text>' % (sx(0) + 12, sy(0) + 26, fs))
    if xl:
        if style == "math":
            p.append('<text x="%d" y="%.1f" font-family="Times New Roman, serif" font-style="italic"'
                     ' font-size="%d" fill="#1a1a1a">%s</text>'
                     % (ix1 + 14, (sy(0) if mode == "cross" else iy1) + 7, fs + 1, xl))
        else:
            p.append('<text x="%d" y="%.1f" text-anchor="end" font-family="SimSun, 宋体, serif"'
                     ' font-size="%d" fill="#1a1a1a" stroke="#fff" stroke-width="3.5"'
                     ' paint-order="stroke">%s</text>' % (ix1 - 4, iy1 - 20, fs, xl))
    if yl:
        if style == "math":
            p.append('<text x="%.1f" y="%d" text-anchor="end" font-family="Times New Roman, serif"'
                     ' font-style="italic" font-size="%d" fill="#1a1a1a">%s</text>'
                     % (sx(0) - 7 if mode == "cross" else ix0 + 2, iy0 - 3, fs + 1, yl))
        else:
            p.append('<text transform="translate(%d,%.1f) rotate(-90)" text-anchor="middle"'
                     ' font-family="SimSun, 宋体, serif" font-size="%d" fill="#1a1a1a">%s</text>'
                     % (ox + 15, (oy + h) / 2.0, fs, yl))

    dot_svg = []
    for (x, y) in pts:
        dot_svg.append('<circle cx="%.1f" cy="%.1f" r="%.1f"/>' % (sx(x), sy(y), r))
    op = ' fill-opacity="%s"' % dot_alpha if dot_alpha else ""
    p.append('<g fill="%s"%s>%s</g>' % (fill, op, "".join(dot_svg)))
    return "".join(p)


def _wrap(w, h, body, bg="#fff"):
    # width/height 必须写上：只给 viewBox 时 <img> 没有固有尺寸，页面的
    # `.fig img{max-width:100%;height:auto}` 会把高度按浏览器默认的 2:1 算，图被压扁。
    # bg 传 None/"" 时不画底：浮在带底色提示框里的插图不能糊一块白矩形。
    rect = ('<rect width="%d" height="%d" fill="%s"/>' % (w, h, bg)) if bg else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">'
            '%s%s</svg>' % (w, h, w, h, rect, body))


def _cloud(n, xlim, ylim, slope, seed, noise=0.28, lo=None, hi=None):
    """确定性点云：x 在 [lo,hi] 均匀，y 沿一条直线加噪声（用于"形态示意"类插图）。"""
    import random
    rnd = random.Random(seed)
    lo = xlim[0] + (xlim[1] - xlim[0]) * 0.08 if lo is None else lo
    hi = xlim[1] - (xlim[1] - xlim[0]) * 0.08 if hi is None else hi
    m = (ylim[1] - ylim[0]) * 0.05
    pts = []
    for i in range(n):
        x = lo + (hi - lo) * (i + 0.5) / n + rnd.uniform(-0.35, 0.35) * (hi - lo) / n
        y = (ylim[0] + ylim[1]) / 2.0 + slope * (x - (lo + hi) / 2.0)
        y += rnd.gauss(0, noise * (ylim[1] - ylim[0]))
        pts.append((x, max(ylim[0] + m, min(ylim[1] - m, y))))
    return pts


def c18_rest():
    """第 18 章剩余 12 张：带坐标的示意散点、数据图、曲线拟合图。"""
    out = []

    # 图 8.1-3：含离群点的散点（点位置按原图读出）
    out.append(("t813.svg", _wrap(630, 340, _sub(
        0, 0, 630, 340, (-33, 17), (-21, 12), [-30, -25, -20, -15, -10, -5, 0, 5, 10, 15],
        [-20, -15, -10, -5, 0, 5, 10],
        [(-27, -18), (-21.5, -9.5), (-9, -6), (-7.5, -2.5), (-6, 0.3), (-3.5, 0.5), (0.7, 0.3),
         (3.2, 2.2), (4.8, 2.6), (6.5, 4.2), (7.8, 3.7), (9.5, 6.2), (11.5, 8.0), (13.5, 7.4)],
        r=4.0, fs=17, xl="x", yl="y"))))

    # 图 8.1-6：居民年收入与 A 商品销售额（表 8.1-2 十个年度）
    out.append(("t816.svg", _scatter(
        [(32.2, 25.0), (31.1, 30.0), (32.9, 34.0), (35.8, 37.0), (37.1, 39.0),
         (38.0, 41.0), (39.0, 42.0), (43.0, 44.0), (44.6, 48.0), (46.0, 51.0)],
        (29, 50), (20, 56), [30, 35, 40, 45, 50], [20, 25, 30, 35, 40, 45, 50, 55],
        "居民年收入/亿元", "A 商品销售额/万元", color="#e2603c", bg="white", r=4.0)))

    # 图 8.1-7：体重、臂展分别对身高（表 8.1-3 共 25 人）
    W25 = [(173, 55), (179, 71), (175, 52), (179, 62), (182, 82), (173, 63), (180, 55),
           (170, 81), (169, 54), (177, 54), (177, 59), (178, 67), (174, 56), (166, 66),
           (176, 61), (176, 49), (175, 60), (169, 48), (184, 86), (169, 58), (182, 54),
           (171, 58), (177, 61), (173, 58), (173, 51)]
    A25 = [(173, 169), (179, 170), (175, 172), (179, 177), (182, 174), (173, 166), (180, 174),
           (170, 169), (169, 166), (177, 176), (177, 170), (178, 174), (174, 170), (166, 161),
           (176, 166), (176, 165), (175, 173), (169, 162), (184, 189), (169, 164), (182, 170),
           (171, 164), (177, 173), (173, 165), (173, 169)]
    body = _sub(0, 0, 470, 420, (164, 187), (45, 90), [165, 170, 175, 180, 185], [45, 55, 65, 75, 85],
                W25, r=3.2, fs=15, xl="身高/cm", yl="体重/kg", mode="L", style="data")
    body += _sub(490, 0, 470, 420, (164, 187), (158, 192), [165, 170, 175, 180, 185],
                 [160, 170, 180, 190], A25, r=3.2, fs=15, xl="身高/cm", yl="臂展/cm", mode="L",
                 style="data")
    out.append(("t817.svg", _wrap(960, 420, body)))

    # 图 8.1-2：正相关 / 负相关 / 不相关 三小图
    body = ""
    for i, (slope, seed) in enumerate(((1.0, 11), (-1.0, 12), (0.0, 13))):
        body += _sub(i * 333, 0, 333, 300, (0, 14), (0, 14), [0, 2, 4, 6, 8, 10, 12, 14],
                     [0, 2, 4, 6, 8, 10, 12, 14],
                     _cloud(13, (0, 14), (0, 14), slope, seed, noise=0.10),
                     r=3.0, fs=13, mode="L",
                     xl="x" if i == 2 else None, yl="y" if i == 0 else None)
        body += ('<text x="%d" y="332" text-anchor="middle" font-family="SimSun, 宋体, serif"'
                 ' font-size="16" fill="#1a1a1a">（%d）</text>' % (i * 333 + 166, i + 1))
    out.append(("t812.svg", _wrap(1000, 345, body)))

    # 图 8.1-4：正相关 / 负相关 两小图（十字轴，无刻度数字）
    body = ""
    for i, (slope, seed) in enumerate(((0.70, 21), (-0.70, 22))):
        body += _sub(i * 360, 0, 360, 330, (-5.4, 5.4), (-5.4, 5.4), [-4, -2, 0, 2, 4],
                     [-4, -2, 0, 2, 4], _cloud(13, (-5, 5), (-5, 5), slope, seed, noise=0.11),
                     r=3.2, fs=14, num=False, xl="x", yl="y")
        body += ('<text x="%d" y="362" text-anchor="middle" font-family="SimSun, 宋体, serif"'
                 ' font-size="16" fill="#1a1a1a">（%d）</text>' % (i * 360 + 180, i + 1))
    out.append(("t814.svg", _wrap(720, 376, body)))

    # 图 8.1-5：四小图带样本相关系数
    body = ""
    conf = [(0.62, 31, "r≈0.97", 0.075), (-0.62, 32, "r≈-0.85", 0.14),
            (0.20, 33, "r≈0.24", 0.42), (-0.05, 34, "r≈-0.05", 0.46)]
    for i, (slope, seed, lab, noise) in enumerate(conf):
        ox, oy = (i % 2) * 430, (i // 2) * 350
        body += _sub(ox, oy, 420, 310, (-4, 4), (-4, 4), [-3, -2, -1, 0, 1, 2, 3],
                     [-3, -2, -1, 0, 1, 2, 3],
                     _cloud(22, (-4, 4), (-4, 4), slope, seed, noise=noise),
                     r=3.0, fs=13, num=False, panel="#d8eaf8")
        body += ('<text x="%d" y="%d" text-anchor="middle" font-family="Times New Roman, serif"'
                 ' font-size="15" fill="#1a1a1a" font-style="italic">%s</text>'
                 % (ox + 210, oy + 336, lab))
    out.append(("t815.svg", _wrap(860, 700, body)))

    # 题 8.1 第 1 题：四小图判读
    shapes = [(0.75, 41, 0.10), (-0.75, 42, 0.10), (0.0, 43, 0.70), (-0.15, 44, 0.40)]
    body = ""
    for i, (slope, seed, noise) in enumerate(shapes):
        ox, oy = (i % 2) * 340, (i // 2) * 300
        body += _sub(ox, oy, 330, 280, (-3, 2), (-2, 2), [-3, -2, -1, 0, 1, 2], [-2, -1, 0, 1, 2],
                     _cloud(15, (-3, 2), (-2, 2), slope, seed, noise=noise), r=3.0, fs=13)
        body += ('<text x="%d" y="%d" text-anchor="middle" font-family="SimSun, 宋体, serif"'
                 ' font-size="15" fill="#1a1a1a">（%d）</text>' % (ox + 165, oy + 300, i + 1))
    out.append(("t8x1.svg", _wrap(680, 600, body)))

    # 复习参考题 8 第 2 题：四小图
    shapes = [(-0.8, 51, 0.09), (-0.75, 52, 0.24), (0.0, 53, 0.62), (0.72, 54, 0.11)]
    body = ""
    for i, (slope, seed, noise) in enumerate(shapes):
        ox, oy = (i % 2) * 340, (i // 2) * 300
        body += _sub(ox, oy, 330, 280, (0, 10), (0, 10), [0, 2, 4, 6, 8, 10], [0, 2, 4, 6, 8, 10],
                     _cloud(16, (0, 10), (0, 10), slope, seed, noise=noise), r=3.0, fs=13,
                     xl="x" if i % 2 else None, yl="y" if i == 0 else None, mode="L")
        body += ('<text x="%d" y="%d" text-anchor="middle" font-family="SimSun, 宋体, serif"'
                 ' font-size="15" fill="#1a1a1a">（%d）</text>' % (ox + 165, oy + 300, i + 1))
    out.append(("t8q2.svg", _wrap(680, 600, body)))

    # 图 8.2-8：残差图的四种典型形态（米色底，无刻度）
    body = ""
    p1 = _cloud(45, (0, 10), (-3, 3), 0.0, 61, noise=0.14)
    p2 = [(x, y * (0.15 + 0.075 * x)) for (x, y) in _cloud(45, (0, 10), (-3, 3), 0.0, 62,
                                                           noise=0.34)]
    p3 = [(x, -0.085 * (x - 5) ** 2 + 0.55 * y) for (x, y) in _cloud(45, (0, 10), (-3, 3), 0.0,
                                                                     63, noise=0.30)]
    p4 = _cloud(45, (0, 10), (-3, 3), 0.0, 64, noise=0.14) + [(1.6, -2.6), (7.2, 2.7), (9.1, -2.4)]
    sets = [(p1, "（1）"), (p2, "（2）"), (p3, "（3）"), (p4, "（4）")]
    for i, (pts, lab) in enumerate(sets):
        ox, oy = (i % 2) * 430, (i // 2) * 320
        body += _sub(ox, oy, 420, 300, (0, 10), (-3, 3), [0, 5, 10], [-3, 0, 3], pts,
                     r=2.4, fs=12, num=False, panel="#f6f1e4", mode="L", style="data",
                     yl="残差" if i % 2 == 0 else None, xl="观测时间" if i >= 2 else None)
        body += ('<text x="%d" y="%d" text-anchor="middle" font-family="SimSun, 宋体, serif"'
                 ' font-size="15" fill="#1a1a1a">%s</text>' % (ox + 210, oy + 322, lab))
    out.append(("t828.svg", _wrap(860, 680, body)))

    # 复习参考题 8 第 1 题：六点散点（坐标按原图读出）
    out.append(("r8q1.svg", _wrap(560, 340, _sub(
        0, 0, 560, 340, (-0.15, 3.35), (-0.3, 8.8), [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0],
        [0, 2, 4, 6, 8],
        [(0.15, 0.3), (0.7, 0.8), (1.3, 2.1), (1.9, 4.7), (2.5, 5.4), (3.1, 7.2)],
        r=4.0, fs=17, mode="L", xl="x", yl="y"))))

    # 复习参考题 8 第 2 题后的残差散点
    out.append(("r8q2.svg", _wrap(560, 360, _sub(
        0, 0, 560, 360, (-0.3, 3.3), (-3, 3), [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0],
        [-3, -2, -1, 0, 1, 2, 3], _cloud(40, (0, 3.0), (-2.2, 2.2), 0.0, 71, noise=0.30),
        fill="#f06292", r=2.2, fs=15, mode="cross", dot_alpha="0.55", xl="x", yl="残差"))))

    # 图 8.2-16 / 8.2-17：直线模型与对数模型的比较
    T20 = [1896, 1912, 1921, 1930, 1936, 1956, 1960, 1968, 1983, 1988,
           1991, 1991, 1994, 1996, 1999, 2005, 2007, 2008, 2008, 2009]
    Y20 = [11.80, 10.60, 10.40, 10.30, 10.20, 10.10, 10.00, 9.95, 9.93, 9.92,
           9.90, 9.86, 9.85, 9.84, 9.79, 9.77, 9.74, 9.72, 9.69, 9.58]
    n14 = 14
    mt = sum(T20[:n14]) / float(n14)
    my = sum(Y20[:n14]) / float(n14)
    sb = sum((T20[i] - mt) * (Y20[i] - my) for i in range(n14)) / \
        sum((T20[i] - mt) ** 2 for i in range(n14))
    sa = my - sb * mt                      # ① 关于 t 的线性经验回归

    def _curve(fn, x0, x1, n=90):
        return " ".join("%.1f,%.1f" % (mx(xx), myy(fn(xx))) for xx in
                        [x0 + (x1 - x0) * i / float(n) for i in range(n + 1)])

    ix0, ix1, iy1, iy0 = 70, 600, 300, 56

    def mx(t):
        return ix0 + (t - 1890) / float(2014 - 1890) * (ix1 - ix0)

    def myy(y):
        return iy1 - (y - 9.5) / float(12.1 - 9.5) * (iy1 - iy0)

    def _base(extra):
        s = ['<rect x="%d" y="%d" width="%d" height="%d" fill="#d8eaf8"/>'
             % (ix0, iy0, ix1 - ix0, iy1 - iy0)]
        s.append('<g stroke="#94a3ad" stroke-width="1">%s</g>' % "".join(
            '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (ix0, myy(v), ix1, myy(v))
            for v in [9.5, 10.0, 10.5, 11.0, 11.5, 12.0]))
        s.append('<g stroke="#1a1a1a" stroke-width="1.4" fill="none">'
                 '<line x1="%d" y1="%d" x2="%d" y2="%d"/><line x1="%d" y1="%d" x2="%d" y2="%d"/>'
                 '<path d="M%d %d l10 -4.5 v9 z" fill="#1a1a1a" stroke="none"/>'
                 '<path d="M%d %d l-4.5 -10 h9 z" fill="#1a1a1a" stroke="none"/></g>'
                 % (ix0, iy1, ix1 + 18, iy1, ix0, iy1, ix0, iy0 - 14,
                    ix1 + 10, iy1, ix0, iy0 - 6))
        s.append('<g font-family="SimSun, 宋体, serif" font-size="17" fill="#1a1a1a">%s</g>'
                 % "".join('<text x="%d" y="%.1f" text-anchor="end">%s</text>'
                           % (ix0 - 8, myy(v) + 6, v) for v in
                           [9.5, 10.0, 10.5, 11.0, 11.5, 12.0]))
        s.append('<g font-family="SimSun, 宋体, serif" font-size="17" fill="#1a1a1a">%s</g>'
                 % "".join('<text x="%.1f" y="%d" text-anchor="middle">%s</text>'
                           % (mx(v), iy1 + 24, v) for v in
                           [1890, 1910, 1930, 1950, 1970, 1990, 2010]))
        s.append('<text x="%d" y="38" font-family="Times New Roman, serif" font-style="italic"'
                 ' font-size="19" fill="#1a1a1a">Y</text>' % (ix0 + 12))
        s.append('<text x="%d" y="38" font-family="SimSun, 宋体, serif" font-size="18"'
                 ' fill="#1a1a1a">/s</text>' % (ix0 + 28))
        s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif"'
                 ' font-style="italic" font-size="19" fill="#1a1a1a">t</text>' % (ix1 + 24, iy1 + 24))
        s.append(extra)
        return "".join(s)

    red = ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e5007d" stroke-width="2"/>'
           % (mx(1896), myy(sa + sb * 1896), mx(1972), myy(sa + sb * 1972)))
    blue = ('<polyline points="%s" fill="none" stroke="#1b8fe0" stroke-width="2.6"/>'
            % _curve(lambda t: -0.4264398 * __import__("math").log(t - 1895) + 11.8012653,
                     1896, 2010))
    dots = "".join('<circle cx="%.1f" cy="%.1f" r="3.3"/>' % (mx(T20[i]), myy(Y20[i]))
                   for i in range(n14))
    green = "".join('<circle cx="%.1f" cy="%.1f" r="3.3" fill="#1a9e4b"/>'
                    % (mx(T20[i]), myy(Y20[i])) for i in range(8, 20))
    black8 = "".join('<circle cx="%.1f" cy="%.1f" r="3.3"/>' % (mx(T20[i]), myy(Y20[i]))
                     for i in range(8))

    out.append(("t8216.svg", _wrap(640, 340, _base(
        blue + red + '<g fill="#1a1a1a">' + dots + '</g>'))))
    out.append(("t8217.svg", _wrap(640, 340, _base(
        blue + red + '<g fill="#1a1a1a">' + black8 + '</g>' + green))))
    return out


# ================================================================= 第 13 章 · 圆锥曲线（椭圆系列）
# 教材原图全是示意结构图（本章无数据表可依），几何量按原图重新量取：
#   图 3.1-2/3（s311b/c）椭圆横纵比约 2:1、几乎撑满版心宽；
#   图 3.1-4（s311d）为竖放的窄图；图 3.1-5（s311e）圆撑满、内接虚线椭圆；
#   图 3.1-6（s311f）为虚线椭圆 + 两条玫红弦。
# 页面按 28%~30% 宽显示（约 230px），故 viewBox 480 宽、字号 19，落到屏上约 9px。
S13, CX13, CY13 = 85.0, 240.0, 176.0
BLUE13, PINK13, INK13 = "#1aa3e0", "#e5007d", "#111"


def p13(x, y):
    """数学坐标 → 屏幕坐标（S13 px / 单位）。"""
    return (CX13 + x * S13, CY13 - y * S13)


def _mtxt(base, sub, x, y, anchor="middle", fs=28, fill=INK13):
    """Times 斜体数学标签；sub 非空时按下标缩小 0.7 倍。白描边保证压在曲线上也清楚。"""
    head = ('<text x="%.1f" y="%.1f" text-anchor="%s" font-family="Times New Roman, Times, serif" '
            'font-style="italic" font-size="%d" fill="%s" stroke="#fff" stroke-width="3.6" '
            'paint-order="stroke" stroke-linejoin="round">%s' % (x, y, anchor, fs, fill, base))
    if sub:
        return head + '<tspan font-size="%d" dy="4">%s</tspan></text>' % (int(fs * 0.7), sub)
    return head + "</text>"


def _arrow(x1, y1, x2, y2, wid=1.7, color=INK13):
    """直线 + 实心三角箭头（朝向 x2,y2）。"""
    dx, dy = x2 - x1, y2 - y1
    L = (dx * dx + dy * dy) ** 0.5 or 1.0
    ux, uy = dx / L, dy / L
    bx, by = x2 - ux * 11, y2 - uy * 11
    px, py = -uy, ux
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>'
            '<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s"/>'
            % (x1, y1, bx, by, color, wid,
               x2, y2, bx + px * 4.8, by + py * 4.8, bx - px * 4.8, by - py * 4.8, color))


def _axes13(xm=2.8, ym=2.0, ox=True, w=480):
    """十字坐标轴：x 轴 −xm..xm、y 轴 −ym..ym，带箭头与斜体 x/y（O 可选）。"""
    y0 = p13(0, 0)[1]
    x1 = p13(xm, 0)[0]
    ytop = p13(0, ym)[1]
    ybot = p13(0, -ym)[1]
    s = [_arrow(p13(-xm, 0)[0], y0, x1, y0)]
    s.append(_arrow(CX13, ybot, CX13, ytop))
    s.append(_mtxt("x", "", min(x1 + 7, w - 15), y0 + 26, anchor="start"))
    s.append(_mtxt("y", "", CX13 + 11, ytop + 24, anchor="start"))
    if ox:
        s.append(_mtxt("O", "", CX13 - 17, CY13 + 24))
    return "".join(s)


def _ell13(a, b, color=BLUE13, dash=None, wid=2.4):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
            'stroke-width="%.1f"%s/>' % (CX13, CY13, a * S13, b * S13, color, wid, d))


def _seg13(p, q, color=PINK13, wid=1.9, dash=None):
    (x1, y1), (x2, y2) = p13(*p), p13(*q)
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
            % (x1, y1, x2, y2, color, wid, d))


def _dot13(p, r=3.6, color=INK13):
    x, y = p13(*p)
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, color)


A13, B13 = 2.45, 1.21          # 横放椭圆标准尺寸（横纵比 ≈ 2:1，同教材原图）
C13 = (A13 * A13 - B13 * B13) ** 0.5   # ≈ 2.25


def e311b() -> str:
    """图 3.1-2：椭圆上一点 M 与两焦点连线（椭圆定义的图示）。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 85.0, 240.0, 176.0
    mx = 1.02
    my = B13 * (1 - (mx / A13) ** 2) ** 0.5
    s = [_axes13(2.78, 2.0), _ell13(A13, B13)]
    s.append(_seg13((-C13, 0), (mx, my)))
    s.append(_seg13((C13, 0), (mx, my)))
    for p in ((-C13, 0), (C13, 0), (mx, my)):
        s.append(_dot13(p))
    x, y = p13(-C13, 0)
    s.append(_mtxt("F", "1", x - 16, y + 30))
    x, y = p13(C13, 0)
    s.append(_mtxt("F", "2", x + 18, y + 30))
    x, y = p13(mx, my)
    s.append(_mtxt("M", "", x + 4, y - 10))
    return _wrap(480, 352, "".join(s))


def e311c() -> str:
    """图 3.1-3：椭圆上顶点 P 与两焦点构成的三角形（|PF₁|+|PF₂|=2a）。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 85.0, 240.0, 176.0
    s = [_axes13(2.78, 2.0), _ell13(A13, B13)]
    s.append(_seg13((-C13, 0), (0, B13)))
    s.append(_seg13((C13, 0), (0, B13)))
    for p in ((-C13, 0), (C13, 0), (0, B13)):
        s.append(_dot13(p))
    x, y = p13(-C13, 0)
    s.append(_mtxt("F", "1", x - 16, y + 30))
    x, y = p13(C13, 0)
    s.append(_mtxt("F", "2", x + 18, y + 30))
    x, y = p13(0, B13)
    s.append(_mtxt("P", "", x + 10, y - 8, anchor="start"))
    return _wrap(480, 352, "".join(s))


def e311d() -> str:
    """图 3.1-4：焦点在 y 轴上的椭圆（竖放窄图）+ 椭圆上一点到两焦点的虚线。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 66.0, 128.0, 214.0
    a, b = 2.2, 1.2            # a 为竖直半轴
    c = (a * a - b * b) ** 0.5
    body = []
    body.append(_arrow(CX13, p13(0, -2.55)[1], CX13, p13(0, 2.66)[1]))
    body.append(_arrow(p13(-1.05, 0)[0], CY13, p13(1.86, 0)[0], CY13))
    body.append(_mtxt("y", "", CX13 + 10, p13(0, 2.66)[1] + 5, anchor="start"))
    body.append(_mtxt("x", "", p13(1.86, 0)[0] + 7, CY13 + 26, anchor="start"))
    body.append(_mtxt("O", "", CX13 - 18, CY13 + 24))
    body.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
                'stroke-width="2.4"/>' % (CX13, CY13, b * S13, a * S13, BLUE13))
    m = (-b * 0.99, 0.62)
    for p in ((0, c), (0, -c)):
        body.append(_seg13(m, p, dash="7 6"))
    for p in ((0, c), (0, -c), m):
        body.append(_dot13(p))
    x, y = p13(0, c)
    body.append(_mtxt("F", "2", x + 18, y + 7, anchor="start"))
    x, y = p13(0, -c)
    body.append(_mtxt("F", "1", x + 18, y + 7, anchor="start"))
    return _wrap(268, 440, "".join(body))


def e311e() -> str:
    """图 3.1-5：大圆与内接虚线椭圆——小圆上点 P、椭圆上点 M、x 轴上点 D 三点共线且 MD⊥OD。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 82.0, 240.0, 196.0
    a, b, r = 2.0, 1.56, 2.15
    xr = 0.95
    py = (r * r - xr * xr) ** 0.5
    my = b * (1 - (xr / a) ** 2) ** 0.5
    s = [_axes13(2.85, 2.22)]
    s.append(_ell13(a, b, dash="8 7", wid=2.2))
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (CX13, CY13, r * S13, INK13))
    s.append(_seg13((xr, py), (xr, 0)))
    for p in ((xr, py), (xr, my), (xr, 0)):
        s.append(_dot13(p))
    dx, dy = p13(xr, 0)
    s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="1.6"/>'
             % (dx + 15, dy, dx + 15, dy - 15, dx, dy - 15, INK13))
    x, y = p13(xr, py)
    s.append(_mtxt("P", "", x + 6, y + 8, anchor="start"))
    x, y = p13(xr, my)
    s.append(_mtxt("M", "", x + 7, y - 3, anchor="start"))
    x, y = p13(xr, 0)
    s.append(_mtxt("D", "", x + 5, y + 28, anchor="start"))
    return _wrap(480, 404, "".join(s))


def e311f() -> str:
    """图 3.1-6：虚线椭圆内的两条玫红弦（A、B 与 M 为弦上/交点）。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 74.0, 240.0, 190.0
    a, b = 2.9, 2.0
    s = [_axes13(3.0, 2.3), _ell13(a, b, dash="8 7", wid=2.2)]
    A, B = (-2.58, -0.85), (2.42, -1.05)
    M = (0.85, 0.92)
    s.append(_seg13((-2.74, -0.94), (2.72, 1.90)))
    s.append(_seg13((-0.35, 2.28), (2.52, -1.14)))
    for p in (A, B, M):
        s.append(_dot13(p, r=3.4))
    x, y = p13(*A)
    s.append(_mtxt("A", "", x - 15, y + 28))
    x, y = p13(*B)
    s.append(_mtxt("B", "", x + 6, y + 30, anchor="start"))
    x, y = p13(*M)
    s.append(_mtxt("M", "", x + 9, y - 7, anchor="start"))
    return _wrap(480, 380, "".join(s))


def c13a():
    return [("s311b.svg", e311b()), ("s311c.svg", e311c()), ("s311d.svg", e311d()),
            ("s311e.svg", e311e()), ("s311f.svg", e311f())]


# ================================================================= 第 13 章 · 13.1.2 椭圆的简单几何性质
# 与 13.1.1 共用 _axes13 / _ell13 / _seg13 / _dot13 / _mtxt，尺寸按原图重新量：
#   图 3.1-7/8（a-c 的几何意义、顶点）用横放标准椭圆 a=2.45、b=1.21；
#   图 3.1-12/13（例 6、例 7）是 x²/25+y²/9=1，椭圆 5:3，例 6 的准线 x=25/4 画在右侧；
#   第 6、9 题是"圆内定点/圆上动点"的轨迹图，圆半径按 1 与 2 归一化。


def e312a() -> str:
    """图 3.1-7：椭圆的外接矩形与 a、b、c 的几何意义（O-B₂-F₂ 直角三角形）。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 85.0, 240.0, 176.0
    a, b, c = A13, B13, C13
    s = [_axes13(2.78, 2.0), _ell13(a, b)]
    x0, x1 = CX13 - a * S13, CX13 + a * S13
    y0, y1 = CY13 - b * S13, CY13 + b * S13
    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" '
             'stroke-width="1.6" stroke-dasharray="8 5"/>' % (x0, y0, x1 - x0, y1 - y0, INK13))
    s.append(_seg13((0, 0), (c, 0), color=PINK13, wid=2.2))
    s.append(_seg13((0, 0), (0, b), color=PINK13, wid=2.2))
    s.append(_seg13((c, 0), (0, b), color=PINK13, wid=2.2))
    for p in ((-c, 0), (c, 0), (0, b), (0, -b)):
        s.append(_dot13(p))
    s.append(_mtxt("A", "1", x0 - 14, CY13 - 12))
    s.append(_mtxt("A", "2", x1 + 16, CY13 - 12))
    s.append(_mtxt("B", "2", CX13 + 18, y0 - 12))
    s.append(_mtxt("B", "1", CX13 + 4, y1 + 32))
    s.append(_mtxt("F", "1", p13(-c, 0)[0] - 16, CY13 + 30))
    s.append(_mtxt("F", "2", p13(c, 0)[0] + 18, CY13 + 30))
    s.append(_mtxt("b", "", CX13 - 20, p13(0, b / 2)[1] + 8))
    s.append(_mtxt("c", "", p13(c / 2, 0)[0], CY13 + 30))
    s.append(_mtxt("a", "", p13(c / 2, b / 2)[0] + 18, p13(c / 2, b / 2)[1] - 14))
    return _wrap(480, 352, "".join(s))


def e312b() -> str:
    """图 3.1-8：椭圆的四个顶点 A₁、A₂、B₁、B₂。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 85.0, 240.0, 176.0
    a, b = A13, B13
    s = [_axes13(2.78, 2.0), _ell13(a, b)]
    for p in ((-a, 0), (a, 0), (0, b), (0, -b)):
        s.append(_dot13(p))
    s.append(_mtxt("A", "1", CX13 - a * S13 - 14, CY13 - 12, fs=25))
    s.append(_mtxt("A", "2", CX13 + a * S13 + 16, CY13 - 12, fs=25))
    s.append(_mtxt("B", "2", CX13 + 26, CY13 - b * S13 - 12))
    s.append(_mtxt("B", "1", CX13 + 4, CY13 + b * S13 + 32))
    return _wrap(480, 352, "".join(s))


def e312c() -> str:
    """图 3.1-9：左组「同扁平度、大小不同」的一族相似椭圆，右组「更扁」的一族对比。"""
    def nest(cx, cy, a0, ratio, color, n=5, da=0.16):
        out = []
        for i in range(n):
            a = a0 + i * da
            out.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" '
                       'stroke="%s" stroke-width="1.9" opacity="%.2f"/>'
                       % (cx, cy, a * 62, a * ratio * 62, color, 0.55 + 0.09 * i))
        return "".join(out)

    s = [nest(136, 104, 0.62, 0.62, BLUE13), nest(366, 104, 0.62, 0.40, PINK13)]
    return _wrap(500, 210, "".join(s), bg=None)


def e312d() -> str:
    """图 3.1-10：保持 a=1.81 不变、把 c 从 1.2 调到 1.5，椭圆由「较圆」变「较扁」。"""
    S = 62.0
    cx, cy = 352.0, 168.0
    a = 1.81
    pairs = [(1.20, BLUE13), (1.50, PINK13)]
    s = ['<rect x="1" y="1" width="518" height="326" fill="#cfe4f5" stroke="#7f9db4" stroke-width="2"/>']
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5"/>'
             % (cx - 130, cy, cx + 132, cy, INK13))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.5"/>'
             % (cx, cy - 120, cx, cy + 118, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="25" fill="%s" stroke="#cfe4f5" stroke-width="3.4" '
             'paint-order="stroke">x</text>' % (cx + 136, cy + 26, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="25" fill="%s" stroke="#cfe4f5" stroke-width="3.4" '
             'paint-order="stroke">y</text>' % (cx + 10, cy - 126, INK13))
    for c, col in pairs:
        b = (a * a - c * c) ** 0.5
        s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
                 'stroke-width="2.4"/>' % (cx, cy, a * S, b * S, col))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="25" fill="%s" stroke="#cfe4f5" stroke-width="3.4" '
             'paint-order="stroke">O</text>' % (cx - 20, cy + 30, INK13))
    def txt(x, y, t, col, fs=25):
        return ('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
                'font-style="italic" font-size="%d" fill="%s">%s</text>' % (x, y, fs, col, t))

    # 左侧参数块：两组「c＝…／a＝…／c 比 a＝…」，第三行按教材原图写成竖排分数
    for gi, (col, cv, av, ev) in enumerate([(BLUE13, "1.2", "1.81", "0.66"),
                                            (PINK13, "1.5", "1.81", "0.83")]):
        y = 44 + gi * 150
        s.append(txt(24, y, "c＝" + cv, col))
        s.append(txt(24, y + 40, "a＝" + av, col))
        s.append(txt(24, y + 82, "c", col))
        s.append('<line x1="22" y1="%.1f" x2="44" y2="%.1f" stroke="%s" stroke-width="1.8"/>'
                 % (y + 89, y + 89, col))
        s.append(txt(24, y + 112, "a", col))
        s.append(txt(52, y + 96, "＝" + ev, col))
    return _wrap(520, 330, "".join(s))


def e312e() -> str:
    """（第 1 题）椭圆与其四个顶点的玫红示意（细分与图 3.1-8 相同，只是配色）。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 64.0, 176.0, 132.0
    a, b = 2.3, 1.2
    s = [_axes13(2.55, 1.72, w=352), _ell13(a, b, color=PINK13)]
    for p in ((-a, 0), (a, 0), (0, b), (0, -b)):
        s.append(_dot13(p))
    s.append(_mtxt("A", "1", CX13 - a * S13 - 12, CY13 - 12, fs=25))
    s.append(_mtxt("A", "2", CX13 + a * S13 + 14, CY13 - 12, fs=25))
    s.append(_mtxt("B", "2", CX13 + 26, CY13 - b * S13 - 10, fs=25))
    s.append(_mtxt("B", "1", CX13 + 4, CY13 + b * S13 + 30, fs=25))
    return _wrap(352, 272, "".join(s))


def e312g() -> str:
    """图 3.1-12：例 6 的轨迹图——椭圆、右焦点 F(4,0)、准线 l: x=25/4，d 为 M 到 l 的距离。"""
    S, cx, cy = 36.0, 224.0, 172.0
    a, b, c = 5.0, 3.0, 4.0
    lens = 6.25

    def q(x, y):
        return (cx + x * S, cy - y * S)

    s = []
    s.append(_arrow(q(-6.3, 0)[0], cy, q(6.5, 0)[0], cy))
    s.append(_arrow(cx, q(0, -4.0)[1], cx, q(0, 4.1)[1]))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">x</text>' % (q(6.5, 0)[0] + 2, cy + 28, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">y</text>' % (cx + 10, q(0, 4.1)[1] + 24, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">O</text>' % (cx - 20, cy + 31, INK13))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
             'stroke-width="2.4"/>' % (cx, cy, a * S, b * S, INK13))
    # 准线 l: x = 25/4
    lx = q(lens, 0)[0]
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (lx, q(0, -3.6)[1], lx, q(0, 3.9)[1], BLUE13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">l</text>' % (lx, q(0, 3.9)[1] - 4, INK13))
    mx, my = 1.5, b * (1 - (1.5 / a) ** 2) ** 0.5
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="7 5"/>' % (q(mx, my)[0], q(mx, my)[1], lx, q(mx, my)[1], PINK13))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="7 5"/>' % (q(mx, my)[0], q(mx, my)[1], q(c, 0)[0], q(c, 0)[1], PINK13))
    s.append(_dot13_point(q(mx, my)))
    s.append(_dot13_point(q(c, 0)))
    s.append(_dot13_point(q(lens, my)))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">M</text>' % (q(mx, my)[0] + 4, q(mx, my)[1] - 12, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">F</text>' % (q(c, 0)[0] - 6, q(c, 0)[1] + 34, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">H</text>' % (lx - 17, q(lens, my)[1] + 27, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">d</text>' % ((q(mx, my)[0] + lx) / 2, q(mx, my)[1] - 12, INK13))
    return _wrap(480, 344, "".join(s))


def _dot13_point(xy, r=3.8):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (xy[0], xy[1], r, INK13)


def e312h() -> str:
    """图 3.1-13：例 7 的图——椭圆与一束平行直线 l（4x−5y+m=0 的两条位置）。"""
    S, cx, cy = 30.0, 240.0, 200.0
    a, b = 5.0, 3.0

    def q(x, y):
        return (cx + x * S, cy - y * S)

    s = []
    s.append(_arrow(q(-7.9, 0)[0], cy, q(7.9, 0)[0], cy))
    s.append(_arrow(cx, q(0, -6.3)[1], cx, q(0, 6.4)[1]))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">x</text>' % (q(7.9, 0)[0] + 2, cy + 28, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">y</text>' % (cx + 12, q(0, 6.4)[1] + 22, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="27" fill="%s">O</text>' % (cx - 20, cy + 31, INK13))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
             'stroke-width="2.4"/>' % (cx, cy, a * S, b * S, BLUE13))
    for p in ((-4, 0), (4, 0)):
        s.append(_dot13_point(q(*p)))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="25" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">F<tspan font-size="17" dy="4">1</tspan></text>'
             % (q(-4, 0)[0] - 4, q(-4, 0)[1] + 32, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="25" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">F<tspan font-size="17" dy="4">2</tspan></text>'
             % (q(4, 0)[0] + 6, q(4, 0)[1] + 32, INK13))
    # 两条平行直线：y = (4/5)x + m/5，m=26 时截距 5.2（椭圆上方相离，标 l），
    # m=−33 时截距 −6.6（椭圆下方相离），两线均与椭圆无公共点
    for k, (m, lab) in enumerate([(26.0, "l"), (-33.0, "")]):
        bb = m / 5.0
        xa, xb = (-4.6, -0.4) if k == 0 else (1.2, 6.2)
        ya = 0.8 * xa + bb
        yb = 0.8 * xb + bb
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.1"/>'
                 % (q(xa, ya)[0], q(xa, ya)[1], q(xb, yb)[0], q(xb, yb)[1], PINK13))
        if lab:
            lx, ly = q(-3.5, 0.8 * -3.5 + bb)
            s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
                     'font-style="italic" font-size="27" fill="%s" stroke="#fff" stroke-width="3.6" '
                     'paint-order="stroke">l</text>' % (lx - 12, ly - 12, INK13))
    return _wrap(480, 400, "".join(s))


def e312i() -> str:
    """（第 6 题）圆 O、圆内定点 A、圆上动点 P，AP 的垂直平分线 l 与半径 OP 交于 Q。"""
    S, cx, cy = 112.0, 180.0, 150.0
    r = 1.0
    P = (0.15, 0.989)
    A = (0.62, -0.25)

    def q(x, y):
        return (cx + x * S, cy - y * S)

    # Q = OP 上一点且 |QP| = |QA|（即 AP 垂直平分线与 OP 的交点）
    dx, dy = A[0] - P[0], A[1] - P[1]
    mx, my = (P[0] + A[0]) / 2.0, (P[1] + A[1]) / 2.0
    t = (dx * (P[0] - mx) + dy * (P[1] - my)) / (dx * dx + dy * dy)
    Q = (P[0] + t * dx, P[1] + t * dy)
    # AP 垂直平分线方向
    nx, ny = -dy, dx
    L = (nx * nx + ny * ny) ** 0.5
    nx, ny = nx / L, ny / L
    s = []
    s.append(_arrow(q(-1.35, 0)[0], cy, q(1.45, 0)[0], cy))
    s.append(_arrow(cx, q(0, -1.42)[1], cx, q(0, 1.34)[1]))
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.3"/>'
             % (cx, cy, r * S, INK13))
    s.append(_seg13_screen(q(P[0], P[1]), q(A[0], A[1]), "#1b7fc4", 2.0))
    s.append(_seg13_screen(q(0.0, 0.0), q(P[0], P[1]), INK13, 2.0))
    s.append(_seg13_screen(q(mx - nx * 0.9, my - ny * 0.9), q(mx + nx * 0.95, my + ny * 0.95), PINK13, 2.1))
    for p in (P, A, Q):
        s.append(_dot13_point(q(*p)))
    # 直角标记：画在 AP 中点，两边分别沿 AP 与垂直平分线
    mpx, mpy = q(mx, my)
    ux, uy = (q(*A)[0] - q(*P)[0]), (q(*A)[1] - q(*P)[1])
    L2 = (ux * ux + uy * uy) ** 0.5
    ux, uy = ux / L2, uy / L2
    wx, wy = -uy, ux
    kb = 15.0
    s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="1.7"/>'
             % (mpx + ux * kb, mpy + uy * kb,
                mpx + ux * kb + wx * kb, mpy + uy * kb + wy * kb,
                mpx + wx * kb, mpy + wy * kb, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">P</text>' % (q(*P)[0] + 16, q(*P)[1] - 6, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">A</text>' % (q(*A)[0] + 18, q(*A)[1] + 6, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">Q</text>' % (q(*Q)[0] - 18, q(*Q)[1] - 4, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">O</text>' % (cx - 18, cy + 30, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">l</text>' % (q(mx + nx * 0.95, my + ny * 0.95)[0] + 4,
                                                q(mx + nx * 0.95, my + ny * 0.95)[1] - 4, INK13))
    return _wrap(360, 316, "".join(s))


def _seg13_screen(a, b, color=PINK13, wid=2.0, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
            % (a[0], a[1], b[0], b[1], color, wid, d))


def e312j() -> str:
    """（第 9 题）圆 x²+y²=4 上的点 P、垂足 D、DP 延长线上的 M（|DM|:|DP|=3:2）。"""
    S, cx, cy = 58.0, 176.0, 172.0
    r = 2.0
    P = (1.2, 1.6)
    D = (P[0], 0.0)
    M = (P[0], P[1] * 1.5)

    def q(x, y):
        return (cx + x * S, cy - y * S)

    s = []
    s.append(_arrow(q(-2.55, 0)[0], cy, q(2.7, 0)[0], cy))
    s.append(_arrow(cx, q(0, -2.35)[1], cx, q(0, 2.4)[1]))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s">x</text>' % (q(2.7, 0)[0] + 2, cy + 28, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="start" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s">y</text>' % (cx + 12, q(0, 2.4)[1] + 22, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s">O</text>' % (cx - 18, cy + 30, INK13))
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.3"/>'
             % (cx, cy, r * S, BLUE13))
    s.append(_seg13_screen(q(*D), q(*M), PINK13, 2.0))
    for p in (P, D, M):
        s.append(_dot13_point(q(*p)))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">M</text>' % (q(*M)[0] + 17, q(*M)[1] + 4, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">P</text>' % (q(*P)[0] - 17, q(*P)[1] + 4, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman, serif" '
             'font-style="italic" font-size="26" fill="%s" stroke="#fff" stroke-width="3.6" '
             'paint-order="stroke">D</text>' % (q(*D)[0] + 5, q(*D)[1] + 30, INK13))
    return _wrap(352, 330, "".join(s))


def c13b():
    return [("s312a.svg", e312a()), ("s312b.svg", e312b()), ("s312c.svg", e312c()),
            ("s312d.svg", e312d()), ("s312e.svg", e312e()), ("s312g.svg", e312g()),
            ("s312h.svg", e312h()), ("s312i.svg", e312i()), ("s312j.svg", e312j())]


# ============================================================ 13.2 双曲线
def _hyp13(a, b, color=BLUE13, dash=None, wid=2.4, xr=None, n=56, branch=0):
    """左右开口双曲线 x²/a² − y²/b² = 1 的两支（折线采样，屏幕坐标）。

    branch=0 两支都画，1 只画右支，−1 只画左支。
    """
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    xr = a * 2.3 if xr is None else xr
    out = []
    for sgn in ((1, -1) if branch == 0 else (branch,)):
        for vs in (1, -1):
            pts = []
            for i in range(n + 1):
                x = a + (xr - a) * i / float(n)
                y = b * (((x / a) ** 2 - 1.0) ** 0.5)
                pts.append(p13(sgn * x, vs * y))
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"%s/>'
                       % (" ".join("%.1f,%.1f" % q for q in pts), color, wid, d))
    return "".join(out)


def _hypv13(a, b, color=BLUE13, dash=None, wid=2.4, yr=None, n=56):
    """上下开口双曲线 y²/a² − x²/b² = 1 的两支。"""
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    yr = a * 2.3 if yr is None else yr
    out = []
    for sgn in (1, -1):
        for vs in (1, -1):
            pts = []
            for i in range(n + 1):
                y = a + (yr - a) * i / float(n)
                x = b * (((y / a) ** 2 - 1.0) ** 0.5)
                pts.append(p13(vs * x, sgn * y))
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"%s/>'
                       % (" ".join("%.1f,%.1f" % q for q in pts), color, wid, d))
    return "".join(out)


def _dl13(x, y, left, right="", fs=19, gap=92):
    """数据面板一行：左列 left，右列 right（相对 x 偏移 92）。"""
    o = ('<text x="%.1f" y="%.1f" font-family="Times New Roman, Times, serif" '
         'font-size="%d" fill="%s">%s</text>' % (x, y, fs, INK13, left))
    if right:
        o += ('<text x="%.1f" y="%.1f" font-family="Times New Roman, Times, serif" '
              'font-size="%d" fill="%s">%s</text>' % (x + gap, y, fs, INK13, right))
    return o


def _sub13(base, sub):
    """斜体变量 + 下标（Times）。用于数据面板里的 |MF₁| 一类。"""
    return ('<tspan font-style="italic">%s</tspan><tspan font-size="15" dy="4">%s</tspan>'
            '<tspan font-size="21" dy="-4">%s</tspan>' % (base, sub, ""))


def e321a() -> str:
    """图 3.2-1：P 在 AB 上，以 F₁/F₂ 为圆心的两圆交于 M、M′，轨迹为椭圆。"""
    S = 30.0
    s = []
    # 直线 l（蓝色虚线）+ 定点 A、B 与动点 P
    s.append('<line x1="18" y1="44" x2="420" y2="44" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="11 6"/>' % BLUE13)
    s.append(_mtxt("l", "", 26, 28, anchor="start", fs=24))
    Ax, Px, Bx = 150.0, 150.0 + 3.92 * S, 150.0 + 4.85 * S
    for x in (Ax, Px, Bx):
        s.append('<circle cx="%.1f" cy="44" r="3.4" fill="%s"/>' % (x, INK13))
    s.append(_mtxt("A", "", Ax, 28, fs=24))
    s.append(_mtxt("P", "", Px - 9, 28, fs=24))
    s.append(_mtxt("B", "", Bx + 12, 28, fs=24))
    # 焦半径相等的两圆：圆心 F₁ 半径 |PA|、圆心 F₂ 半径 |PB|
    F1 = (290.0, 285.0)
    F2 = (290.0 + 4.0 * S, 285.0)
    r1 = (Px - Ax)
    r2 = (Bx - Px)
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="9 6"/>' % (F1[0], F1[1], r1, INK13))
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (F2[0], F2[1], r2, BLUE13))
    for p in (F1, F2):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (p[0], p[1], INK13))
    s.append(_mtxt("F", "1", F1[0] - 26, F1[1] - 10, fs=24))
    s.append(_mtxt("F", "2", F2[0] - 22, F2[1] + 14, fs=24))
    # 两个交点 M、M′
    Mx = F1[0] + 3.81 * S
    My1 = F1[1] - 0.911 * S
    My2 = F1[1] + 0.911 * S
    s.append(_seg13_screen((Mx, My1), (Mx, My2), INK13, 1.7, "4 4"))
    for yy in (My1, My2):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (Mx, yy, INK13))
    s.append(_mtxt("M", "", Mx + 17, My1 - 6, fs=24))
    s.append(_mtxt("M", "′", Mx + 21, My2 + 18, fs=24))
    # 数据面板（与原截图同四行）
    s.append(_dl13(12, 100, '<tspan font-style="italic">|PA|</tspan>=3.92',
                   '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">1</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=3.92', gap=84))
    s.append(_dl13(12, 132, '<tspan font-style="italic">|PB|</tspan>=0.93',
                   '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">2</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=0.93', gap=84))
    s.append(_dl13(12, 176, '<tspan font-style="italic">|PA|+|PB|</tspan>=4.85', gap=84))
    s.append(_dl13(12, 210, '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">1'
                   '</tspan><tspan font-size="19" dy="-4">|+|MF</tspan>'
                   '<tspan font-size="14" dy="4">2</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=4.85', gap=84))
    return _wrap(440, 340, "".join(s))


def e321b() -> str:
    """图 3.2-2：P 在 AB 外，|PA|−|PB| 为定值，两圆交点轨迹是双曲线两支。"""
    global S13, CX13, CY13
    S = 14.0
    F1 = (260.0, 252.0)
    S13, CX13, CY13 = S, F1[0], F1[1]
    s = []
    s.append('<line x1="18" y1="42" x2="420" y2="42" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="11 6"/>' % BLUE13)
    s.append(_mtxt("l", "", 26, 26, anchor="start", fs=24))
    Ax, Px, Bx = 200.0, 200.0 + 5.97 * S, 200.0 + 5.97 * S - 1.12 * S
    for x in (Ax, Bx, Px):
        s.append('<circle cx="%.1f" cy="42" r="3.4" fill="%s"/>' % (x, INK13))
    s.append(_mtxt("A", "", Ax, 26, fs=24))
    s.append(_mtxt("B", "", Bx - 7, 26, fs=24))
    s.append(_mtxt("P", "", Px + 13, 26, fs=24))
    F2 = (F1[0] + 5.0 * S, F1[1])
    r1 = (Px - Ax)
    r2 = (Px - Bx)
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.9" '
             'stroke-dasharray="9 6"/>' % (F1[0], F1[1], r1, INK13))
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (F2[0], F2[1], r2, BLUE13))
    # 双曲线：2a=4.85、2c=5.0，渐近线很陡，与原教材图一致
    a2, c2 = 4.85 / 2.0, 3.0
    b2 = (c2 * c2 - a2 * a2) ** 0.5
    s.append(_hyp13(a2, b2, BLUE13, wid=2.2, xr=8.0))
    for p in (F1, F2):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (p[0], p[1], INK13))
    s.append(_mtxt("F", "1", F1[0] - 24, F1[1] - 12, fs=24))
    s.append(_mtxt("F", "2", F2[0] - 24, F2[1] + 16, fs=24))
    Mx = F1[0] + 5.939 * S
    My1 = F1[1] - 0.61 * S
    My2 = F1[1] + 0.61 * S
    s.append(_seg13_screen((Mx, My1), (Mx, My2), INK13, 1.7, "4 4"))
    for yy in (My1, My2):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (Mx, yy, INK13))
    s.append(_mtxt("M", "", Mx + 18, My1 - 8, fs=24))
    s.append(_pr13("M", Mx + 22, My2 + 22, 24))
    s.append(_dl13(12, 76, '<tspan font-style="italic">|PA|</tspan>=5.97',
                   '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">1</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=5.97', gap=84))
    s.append(_dl13(12, 106, '<tspan font-style="italic">|PB|</tspan>=1.12',
                   '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">2</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=1.12', gap=84))
    s.append(_dl13(12, 146, '<tspan font-style="italic">|PA|−|PB|</tspan>=4.85', gap=84))
    s.append(_dl13(12, 176, '<tspan font-style="italic">|MF</tspan><tspan font-size="14" dy="4">1'
                   '</tspan><tspan font-size="19" dy="-4">|−|MF</tspan>'
                   '<tspan font-size="14" dy="4">2</tspan>'
                   '<tspan font-size="19" dy="-4">|</tspan>=4.85', gap=84))
    return _wrap(440, 340, "".join(s))


def e321c() -> str:
    """图 3.2-3：焦点在 x 轴的双曲线，M 到两焦点连线。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 68.0, 200.0, 168.0
    a, b = 1.0, 0.78
    c = (a * a + b * b) ** 0.5
    s = [_axes13(2.62, 2.02, w=400)]
    s.append(_hyp13(a, b, BLUE13, wid=2.4, xr=2.35))
    F1, F2 = (-c, 0), (c, 0)
    s.append(_dot13(F1))
    s.append(_dot13(F2))
    M = (1.62, b * ((1.62 / a) ** 2 - 1) ** 0.5)
    s.append(_dot13(M))
    s.append(_seg13(M, F1, PINK13, 1.9, dash="8 5"))
    s.append(_seg13(M, F2, PINK13, 1.9, dash="8 5"))
    s.append(_mtxt("F", "1", p13(*F1)[0] + 2, p13(*F1)[1] + 30))
    s.append(_mtxt("F", "2", p13(*F2)[0] + 2, p13(*F2)[1] + 30))
    s.append(_mtxt("M", "", p13(*M)[0] + 18, p13(*M)[1] - 2))
    return _wrap(400, 336, "".join(s))


def e321d() -> str:
    """图 3.2-4：焦点在 y 轴的双曲线（上下开口），M 在左上支。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 60.0, 180.0, 200.0
    a, b = 1.0, 0.86
    c = (a * a + b * b) ** 0.5
    s = [_axes13(2.62, 2.72, w=360)]
    s.append(_hypv13(a, b, BLUE13, wid=2.4, yr=2.1))
    F1, F2 = (0, -c), (0, c)
    s.append(_dot13(F1))
    s.append(_dot13(F2))
    M = (-b * ((1.55 / a) ** 2 - 1) ** 0.5, 1.55)
    s.append(_dot13(M))
    s.append(_seg13(M, F1, PINK13, 1.9, dash="8 5"))
    s.append(_seg13(M, F2, PINK13, 1.9, dash="8 5"))
    s.append(_mtxt("F", "1", p13(*F1)[0] + 14, p13(*F1)[1] + 26))
    s.append(_mtxt("F", "2", p13(*F2)[0] + 14, p13(*F2)[1] - 6))
    s.append(_mtxt("M", "", p13(*M)[0] - 20, p13(*M)[1] - 2))
    return _wrap(360, 400, "".join(s))


def e321e() -> str:
    """图 3.2-5：例 2 的坐标系图——A、B 在 x 轴上，P 在双曲线右支上。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 68.0, 200.0, 168.0
    a, c = 1.0, 400.0 / 340.0
    b = (c * c - a * a) ** 0.5
    s = [_axes13(2.62, 2.02, w=400)]
    s.append(_hyp13(a, b, BLUE13, wid=2.4, xr=2.35, branch=1))
    s.append(_hyp13(a, b, BLUE13, wid=2.0, dash="9 6", xr=2.35, branch=-1))
    A, B = (-c, 0), (c, 0)
    s.append(_dot13(A))
    s.append(_dot13(B))
    P = (1.62, b * ((1.62 / a) ** 2 - 1) ** 0.5)
    s.append(_dot13(P))
    s.append(_seg13(P, A, PINK13, 2.0))
    s.append(_seg13(P, B, PINK13, 2.0))
    s.append(_mtxt("A", "", p13(*A)[0] - 4, p13(*A)[1] + 30))
    s.append(_mtxt("B", "", p13(*B)[0] + 4, p13(*B)[1] + 30))
    s.append(_mtxt("P", "", p13(*P)[0] + 16, p13(*P)[1] - 6))
    return _wrap(400, 336, "".join(s))


def e321f() -> str:
    """图 3.2-6：A、B 在 x 轴上，AM 与 BM 的斜率之积为 4/9，交于 M。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 46.0, 168.0, 214.0
    s = [_axes13(3.4, 2.0, w=460)]
    A, B = (-1.0, 0.0), (1.0, 0.0)
    m1, m2 = 0.5, 4.0 / 9.0 / 0.5
    xm = (m2 * B[0] - m1 * A[0]) / (m2 - m1)
    ym = m1 * (xm - A[0])
    s.append(_seg13((-2.4, m1 * (-2.4 - A[0])), (xm + 0.42, m1 * (xm + 0.42 - A[0])), BLUE13, 2.2))
    s.append(_seg13((0.18, m2 * (0.18 - B[0])), (xm + 0.14, m2 * (xm + 0.14 - B[0])), BLUE13, 2.2))
    s.append(_dot13(A))
    s.append(_dot13(B))
    s.append(_dot13((xm, ym)))
    s.append(_mtxt("A", "", p13(*A)[0] + 2, p13(*A)[1] + 30))
    s.append(_mtxt("B", "", p13(*B)[0] + 2, p13(*B)[1] + 30))
    s.append(_mtxt("M", "", p13(xm, ym)[0] + 6, p13(xm, ym)[1] - 16))
    return _wrap(460, 300, "".join(s), bg=None)


def c13c():
    return [("s321a.svg", e321a()), ("s321b.svg", e321b()), ("s321c.svg", e321c()),
            ("s321d.svg", e321d()), ("s321e.svg", e321e()), ("s321f.svg", e321f())]


# ============================================================ 13.2.2 双曲线的简单几何性质


def _vl13(x, y1, y2, color=PINK13, wid=2.2, dash=None):
    """屏幕竖线。"""
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
            % (x, y1, x, y2, color, wid, d))


def _lx13(x1, y1, x2, y2, color=INK13, wid=2.0, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
            % (x1, y1, x2, y2, color, wid, d))


def _it(t, fs=21, sub="", sup=""):
    """一行斜体数学标签（变量斜体，数字正体由调用方拼）。"""
    out = '<tspan font-style="italic">%s</tspan>' % t
    if sub:
        out += '<tspan font-size="%.0f" dy="5">%s</tspan><tspan font-size="%.0f" dy="-5"></tspan>' % (
            fs * 0.72, sub, fs * 0.72)
    if sup:
        out += '<tspan font-size="%.0f" dy="-9">%s</tspan><tspan font-size="%.0f" dy="9"></tspan>' % (
            fs * 0.72, sup, fs * 0.72)
    return out


def _pr13(base, x, y, fs=20):
    """带撇的标签（A′、M′）：撇用上标位，不能走下标 tspan。"""
    return ('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" fill="%s">'
            '<tspan font-style="italic">%s</tspan><tspan dy="-7" font-size="%d">′</tspan></text>'
            % (x, y, fs, INK13, base, int(fs * 0.9)))


def e322a() -> str:
    """图 3.2-7：双曲线与直线 x=±a，说明 |x|≥a。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 54.0, 176.0, 172.0
    a, b = 1.0, 1.02
    s = [_axes13(3.05, 2.9, ox=False, w=360)]
    s.append(_hyp13(a, b, BLUE13, wid=2.3, xr=2.62))
    for sg in (1, -1):
        s.append(_vl13(p13(sg * a, 0)[0], p13(0, 2.72)[1], p13(0, -2.72)[1]))
    c = (a * a + b * b) ** 0.5
    for sg, lab in ((-1, "1"), (1, "2")):
        px, py = p13(sg * c, 0)
        s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (px, py, INK13))
        s.append(_mtxt("F", lab, px - 24 if sg < 0 else px + 4, py + 32, fs=21))
    s.append(_mtxt("O", "", CX13 - 20, CY13 + 30, fs=22))
    s.append('<text x="%.1f" y="42" text-anchor="middle" font-size="20" fill="%s">'
             '<tspan font-style="italic">x</tspan>=<tspan font-style="italic">a</tspan></text>'
             % (p13(a, 0)[0], INK13))
    s.append('<text x="%.1f" y="330" text-anchor="middle" font-size="20" fill="%s">'
             '<tspan font-style="italic">x</tspan>=−<tspan font-style="italic">a</tspan></text>'
             % (p13(-a, 0)[0], INK13))
    return _wrap(360, 344, "".join(s))

def e322b() -> str:
    """图 3.2-8：顶点 A₁A₂、虚轴端点 B₁B₂ 与 a、b。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 52.0, 182.0, 186.0
    a, b = 1.0, 0.95
    s = [_axes13(2.95, 2.9, ox=False, w=366)]
    s.append(_hyp13(a, b, BLUE13, wid=2.3, xr=2.5))
    x1, x2 = p13(-a, 0)[0], p13(a, 0)[0]
    y1, y2 = p13(0, b)[1], p13(0, -b)[1]
    for yy in (y1, y2):
        s.append(_lx13(x1, yy, x2, yy, PINK13, 2.0, "7 5"))
    for xx in (x1, x2):
        s.append(_vl13(xx, y1, y2, PINK13, 2.0, "7 5"))
    c = (a * a + b * b) ** 0.5
    for x, y in ((-a, 0), (a, 0), (0, b), (0, -b), (-c, 0), (c, 0)):
        px, py = p13(x, y)
        s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (px, py, INK13))
    s.append(_mtxt("A", "1", x1 - 22, y1 - 16, fs=20))
    s.append(_mtxt("A", "2", x2 + 20, y1 - 22, fs=20))
    s.append(_mtxt("B", "2", CX13 + 22, y1 - 8, fs=20))
    s.append(_mtxt("B", "1", CX13 + 24, y2 + 24, fs=20))
    s.append(_mtxt("F", "1", p13(-c, 0)[0] - 20, y2 + 30, fs=20))
    s.append(_mtxt("F", "2", p13(c, 0)[0] + 18, y2 + 30, fs=20))
    s.append(_mtxt("O", "", CX13 - 22, CY13 + 30, fs=22))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="20" fill="%s">'
             '<tspan font-style="italic">b</tspan></text>' % (CX13 - 20, y1 + 36, INK13))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="20" fill="%s">'
             '<tspan font-style="italic">a</tspan></text>' % (CX13 + 26, CY13 + 30, INK13))
    return _wrap(366, 364, "".join(s))

def e322c() -> str:
    """图 3.2-9：x²/9−y²/4=1 的渐近线与矩形，M 到渐近线的距离 d。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 36.0, 214.0, 170.0
    a, b = 3.0, 2.0
    s = [_axes13(5.9, 4.1, ox=False, w=440)]
    x1, x2 = p13(-a, 0)[0], p13(a, 0)[0]
    y1, y2 = p13(0, b)[1], p13(0, -b)[1]
    for yy in (y1, y2):
        s.append(_lx13(x1, yy, x2, yy, BLUE13, 1.9, "8 5"))
    for xx in (x1, x2):
        s.append(_vl13(xx, y1, y2, BLUE13, 1.9, "8 5"))
    k = b / a
    for sg in (1, -1):
        s.append(_lx13(p13(-5.7, -sg * k * 5.7)[0], p13(0, -sg * k * 5.7)[1],
                       p13(5.7, sg * k * 5.7)[0], p13(0, sg * k * 5.7)[1], INK13, 2.0))
    s.append(_hyp13(a, b, BLUE13, wid=2.3, xr=5.75))
    # M 在右支，Q 是 M 到渐近线 2x−3y=0 的垂足
    mx = 4.7
    my = b * ((mx / a) ** 2 - 1) ** 0.5
    dd = abs(2 * mx - 3 * my) / 13 ** 0.5
    nx, ny = 2 / 13 ** 0.5, -3 / 13 ** 0.5
    qx, qy = mx - dd * nx, my - dd * ny
    s.append(_lx13(p13(qx, qy)[0], p13(qx, qy)[1], p13(mx, my)[0], p13(mx, my)[1], PINK13, 2.2))
    for x, y in ((mx, my), (qx, qy)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (p13(x, y) + (INK13,)))
    s.append(_mtxt("M", "", p13(mx, my)[0] + 18, p13(mx, my)[1] + 30, fs=21))
    s.append(_mtxt("Q", "", p13(qx, qy)[0] + 10, p13(qx, qy)[1] - 14, fs=21))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="21" fill="%s">'
             '<tspan font-style="italic">d</tspan></text>'
             % ((p13(qx, qy)[0] + p13(mx, my)[0]) / 2 + 16,
                (p13(qx, qy)[1] + p13(mx, my)[1]) / 2 - 8, INK13))
    c = (a * a + b * b) ** 0.5
    for x, y, bs, sb, dx, dy in ((-a, 0, "A", "1", -6, -14), (a, 0, "A", "2", 20, -14),
                                 (0, b, "B", "2", 26, -8), (0, -b, "B", "1", 26, 26),
                                 (-c, 0, "F", "1", -24, 32), (c, 0, "F", "2", 18, 32)):
        px, py = p13(x, y)
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (px, py, INK13))
        s.append(_mtxt(bs, sb, px + dx, py + dy, fs=20))
    s.append(_mtxt("O", "", CX13 - 20, CY13 + 34, fs=22))
    return _wrap(440, 340, "".join(s))

def e322d2() -> str:
    """图 3.2-10（2）：冷却塔轴截面示意（单叶双曲面）。"""
    cx = 90.0
    top, neck, bot = 52.0, 150.0, 346.0
    rtop, rneck, rbot = 32.0, 20.0, 68.0
    s = []
    for sg in (-1, 1):
        # 上半段：上口 -> 喉部；下半段：喉部 -> 下口（都按双曲线的「先缓后急」取控制点）
        s.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="2.2"/>'
                 % (cx + sg * rtop, top, cx + sg * (rtop + 6), top + 34,
                    cx + sg * (rneck + 8), neck - 42, cx + sg * rneck, neck, INK13))
        s.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="2.2"/>'
                 % (cx + sg * rneck, neck, cx + sg * (rneck + 40), neck + 74,
                    cx + sg * (rbot - 4), bot - 48, cx + sg * rbot, bot, INK13))
        # 塔面上的经线（内缩约 8 px 的同形虚线）
        s.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="1.7" stroke-dasharray="10 7"/>'
                 % (cx + sg * (rtop - 9), top + 6, cx + sg * (rtop - 5), top + 36,
                    cx + sg * (rneck - 1), neck - 40, cx + sg * (rneck - 9), neck, BLUE13))
        s.append('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="1.7" stroke-dasharray="10 7"/>'
                 % (cx + sg * (rneck - 9), neck, cx + sg * (rneck + 30), neck + 74,
                    cx + sg * (rbot - 14), bot - 48, cx + sg * (rbot - 9), bot - 4, BLUE13))
    for cy, rr, ry, col, wid in ((top, rtop, 9.5, INK13, 2.2), (neck, rneck, 6.5, PINK13, 2.3),
                                 (bot, rbot, 18.0, INK13, 2.2)):
        s.append('<path d="M%.1f %.1f A%.1f %.1f 0 0 0 %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="%.1f"/>' % (cx - rr, cy, rr, ry, cx + rr, cy, col, wid))
        s.append('<path d="M%.1f %.1f A%.1f %.1f 0 0 1 %.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="%.1f" stroke-dasharray="9 6"/>'
                 % (cx - rr, cy, rr, ry, cx + rr, cy, col, wid))
    s.append(_vl13(cx, top - 14, bot + 12, INK13, 1.7, "12 6 3 6"))
    return _wrap(180, 272, "".join(s), bg=None)


def e322d3() -> str:
    """图 3.2-10（3）：冷却塔轴截面建系，上口 13、喉部 12、下口 25。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 4.0, 132.0, 80.0
    a, bb = 12.0, 25.0
    hh = 5 * bb / 12.0
    yb = hh - 55.0
    xc = a * (1 + (hh / bb) ** 2) ** 0.5
    xb = a * (1 + (yb / bb) ** 2) ** 0.5
    s = [_axes13(27.0, 7.6, ox=False, w=264)]
    s.append(_arrow(CX13, p13(0, -47.0)[1], CX13, p13(0, hh + 7.0)[1]))
    s.append(_hyp13(a, bb, BLUE13, wid=2.3, xr=25.0, n=64))
    s.append(_lx13(p13(-xc, hh)[0], p13(0, hh)[1], p13(xc, hh)[0], p13(0, hh)[1],
                   PINK13, 2.0, "8 5"))
    s.append(_lx13(p13(-xb, yb)[0], p13(0, yb)[1], p13(xb, yb)[0], p13(0, yb)[1],
                   PINK13, 2.0, "8 5"))
    pts = [(-a, 0, "A", "′", -24, -14), (a, 0, "A", "", 14, -14),
           (-xc, hh, "C", "′", -28, 8), (xc, hh, "C", "", 12, 8),
           (-xb, yb, "B", "′", -28, 20), (xb, yb, "B", "", 12, 20)]
    for x, y, bs, sb, dx, dy in pts:
        px, py = p13(x, y)
        s.append('<circle cx="%.1f" cy="%.1f" r="3.8" fill="%s"/>' % (px, py, INK13))
        if sb == "′":
            s.append(_pr13(bs, px + dx, py + dy, 21))
        else:
            s.append(_mtxt(bs, sb, px + dx, py + dy, fs=21))
    s.append(_mtxt("O", "", CX13 - 18, CY13 + 28, fs=20))
    s.append(_mtxt("12", "", CX13 + 32, CY13 + 30, fs=20))
    s.append(_mtxt("13", "", CX13 + 24, p13(0, hh)[1] - 10, fs=20))
    s.append(_mtxt("25", "", CX13 + 24, p13(0, yb)[1] - 10, fs=20))
    return _wrap(264, 288, "".join(s))

def e322e() -> str:
    """图 3.2-11：例 5 的轨迹，F(4,0) 与准线 l: x=9/4。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 44.0, 172.0, 182.0
    a, b = 3.0, 7 ** 0.5
    s = [_axes13(5.0, 3.4, ox=False, w=420)]
    s.append(_hyp13(a, b, PINK13, dash="9 6", wid=2.1, xr=5.1))
    lx = 9 / 4.0
    s.append(_vl13(p13(lx, 0)[0], p13(0, 3.2)[1], p13(0, -3.2)[1], INK13, 2.2))
    s.append(_mtxt("l", "", p13(lx, 0)[0] + 14, p13(0, 3.2)[1] + 12, fs=22))
    mx = 4.6
    my = b * ((mx / a) ** 2 - 1) ** 0.5
    mxs, mys = p13(mx, my)
    hxs, hys = p13(lx, my)
    fxs, fys = p13(4.0, 0)
    s.append(_lx13(hxs, hys, mxs, mys, BLUE13, 2.2))
    s.append(_lx13(mxs, mys, fxs, fys, BLUE13, 2.2))
    s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="1.7"/>'
             % (hxs + 12, hys, hxs + 12, hys + 12, hxs, hys + 12, INK13))
    for x, y in ((mx, my), (lx, my), (4.0, 0)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.8" fill="%s"/>' % (p13(x, y) + (INK13,)))
    s.append(_mtxt("M", "", mxs + 22, mys + 2, fs=21))
    s.append(_mtxt("H", "", hxs - 24, hys + 6, fs=21))
    s.append(_mtxt("F", "", fxs + 10, fys + 34, fs=21))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="21" fill="%s">'
             '<tspan font-style="italic">d</tspan></text>'
             % ((hxs + mxs) / 2, hys - 12, INK13))
    s.append(_mtxt("O", "", CX13 - 22, CY13 + 32, fs=22))
    return _wrap(420, 356, "".join(s))

def e322f() -> str:
    """图 3.2-12：过右焦点倾斜角 30° 的直线交双曲线于 A、B。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 45.0, 204.0, 152.0
    a, b, c = 3 ** 0.5, 6 ** 0.5, 3.0
    s = [_axes13(4.6, 3.3, ox=False, w=420)]
    s.append(_hyp13(a, b, BLUE13, wid=2.3, xr=4.55))
    k = 3 ** 0.5 / 3
    xA, yA = -3.0, -2 * 3 ** 0.5
    xB, yB = 9 / 5.0, -2 * 3 ** 0.5 / 5
    s.append(_lx13(p13(-4.15, k * (-4.15 - 3))[0], p13(0, k * (-4.15 - 3))[1],
                   p13(4.75, k * (4.75 - 3))[0], p13(0, k * (4.75 - 3))[1], PINK13, 2.2))
    for x, y in ((xA, yA), (xB, yB), (-c, 0), (c, 0)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (p13(x, y) + (INK13,)))
    s.append(_mtxt("A", "", p13(xA, yA)[0] + 20, p13(xA, yA)[1] + 24, fs=21))
    s.append(_mtxt("B", "", p13(xB, yB)[0] - 26, p13(xB, yB)[1] + 2, fs=21))
    s.append(_mtxt("F", "1", p13(-c, 0)[0] - 16, p13(0, 0)[1] + 30, fs=21))
    s.append(_mtxt("F", "2", p13(c, 0)[0] + 16, p13(0, 0)[1] + 30, fs=21))
    s.append(_mtxt("O", "", CX13 - 20, CY13 + 28, fs=22))
    return _wrap(420, 336, "".join(s))


def e322g() -> str:
    """习题 3.2 第 5 题：圆 O 外定点 A，P 在圆上，AP 的垂直平分线 l 交 OP 于 Q。"""
    global S13, CX13, CY13
    S13, CX13, CY13 = 72.0, 110.0, 116.0
    s = ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.3"/>'
         % (CX13, CY13, S13, INK13)]
    P_ = (0.0, 1.0)
    A_ = (2.4, -1.0)
    Q_ = (0.0, -1.44)
    # 垂直平分线 l：y = 1.2(x − 1.2)
    pts = []
    for xx in (-0.30, 2.34):
        pts.append(p13(xx, 1.2 * (xx - 1.2)))
    s.append(_lx13(pts[0][0], pts[0][1], pts[1][0], pts[1][1], BLUE13, 2.2))
    # OP 连线（延长到 Q）
    s.append(_lx13(p13(*P_)[0], p13(*P_)[1], p13(*Q_)[0], p13(*Q_)[1], BLUE13, 2.0))
    # PA
    s.append(_lx13(p13(*P_)[0], p13(*P_)[1], p13(*A_)[0], p13(*A_)[1], PINK13, 2.2))
    for x, y in (P_, A_, Q_, (0.0, 0.0)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.8" fill="%s"/>' % (p13(x, y) + (INK13,)))
    s.append(_mtxt("P", "", p13(*P_)[0] - 6, p13(*P_)[1] - 12, fs=22))
    s.append(_mtxt("A", "", p13(*A_)[0] + 16, p13(*A_)[1] + 14, fs=22))
    s.append(_mtxt("Q", "", p13(*Q_)[0] + 18, p13(*Q_)[1] + 6, fs=22))
    s.append(_mtxt("O", "", CX13 - 24, CY13 - 6, fs=22))
    s.append(_mtxt("l", "", pts[1][0] - 6, pts[1][1] - 8, fs=22))
    return _wrap(330, 296, "".join(s))


def c13d():
    return [("s322a.svg", e322a()), ("s322b.svg", e322b()), ("s322c.svg", e322c()),
            ("s322d2.svg", e322d2()), ("s322d3.svg", e322d3()), ("s322e.svg", e322e()),
            ("s322f.svg", e322f()), ("s322g.svg", e322g())]



# ============================================================ 13.3.1 抛物线及其标准方程


def _arw13(x1, y1, x2, y2, color=INK13, wid=1.9, h=5.2):
    """画布仅 90 来像素的小图用细箭头（_arrow 的箭头按 480 画布设计，太大）。"""
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - h * math.cos(a), y2 - h * math.sin(a)
    px, py = h * 0.62 * -math.sin(a), h * 0.62 * math.cos(a)
    return ('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s"/>'
            '<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="%.1f"/>'
            % (x2, y2, bx + px, by + py, bx - px, by - py, color,
               x1, y1, bx + px * 0.9, by + py * 0.9, color, wid))


# ============================================================ 13.3.1 抛物线及其标准方程


def _arw13(x1, y1, x2, y2, color=INK13, wid=1.5, h=4.6):
    """画布只有 96 来像素的小图专用细箭头（_arrow 的箭头按 480 画布设计，太大）。"""
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - h * math.cos(a), y2 - h * math.sin(a)
    px, py = h * 0.60 * -math.sin(a), h * 0.60 * math.cos(a)
    return ('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s"/>'
            '<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" stroke-width="%.1f"/>'
            % (x2, y2, bx + px, by + py, bx - px, by - py, color,
               x1, y1, bx + px * 0.9, by + py * 0.9, color, wid))


def _par13(vx, vy, fant, xr, vs=1, color=BLUE13, wid=2.2, n=52, dash=None):
    """屏幕抛物线：顶点 (vx, vy)、焦准距 fant（屏幕像素），x′∈[0, xr]，vs 选上下支。

    y′² = 2·fant·x′；顶点到焦点的距离是 fant/2，到准线也是 fant/2。
    """
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    pts = []
    for i in range(n + 1):
        x = xr * i / float(n)
        y = (2.0 * fant * x) ** 0.5
        pts.append((vx + x, vy + vs * y))
    return ('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"%s/>'
            % (" ".join("%.1f,%.1f" % q for q in pts), color, wid, d))


def _vert13(vx, vy, f, yr, vs=1, color=BLUE13, wid=2.2, n=48):
    """屏幕抛物线 y′ = vs·(x′)²/(2f)：vs=+1 开口向下，vs=−1 开口向上。"""
    pts = []
    for i in range(n + 1):
        x = -yr + 2.0 * yr * i / float(n)
        pts.append((vx + x, vy + vs * (x * x) / (2.0 * f)))
    return ('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"/>'
            % (" ".join("%.1f,%.1f" % q for q in pts), color, wid))


def _hpar13(vx, vy, f, yr, vs=1, color=BLUE13, wid=2.2, n=48):
    """屏幕抛物线 x′ = vs·(y′)²/(2f)：vs=+1 开口向右，vs=−1 开口向左。"""
    pts = []
    for i in range(n + 1):
        y = -yr + 2.0 * yr * i / float(n)
        pts.append((vx + vs * (y * y) / (2.0 * f), vy + y))
    return ('<polyline points="%s" fill="none" stroke="%s" stroke-width="%.1f"/>'
            % (" ".join("%.1f,%.1f" % q for q in pts), color, wid))


def e331a() -> str:
    """图 3.3-1：H 在准线 l 上，MH⊥l，线段 HF 的中垂线 m 交 MH 的延长线于 M。"""
    s = []
    s.append(_lx13(52, 8, 52, 176, INK13, 2.0))
    s.append(_mtxt("l", "", 40, 168, fs=20))
    s.append(_lx13(8, 134, 200, 7, BLUE13, 2.0))
    s.append(_mtxt("m", "", 30, 96, fs=20))
    H, M, F = (52, 52), (116, 52), (116, 116)
    s.append(_lx13(*H, *M, "#e07b00", 2.0))
    s.append(_lx13(*M, *F, "#e07b00", 2.0))
    s.append(_lx13(*H, *F, "#e07b00", 2.0))
    s.append(_par13(84, 116, 64, 44, 1, PINK13, 2.2, dash="2 4"))
    s.append(_par13(84, 116, 64, 32, -1, PINK13, 2.2, dash="2 4"))
    for x, y in (H, M, F, (84, 84)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("H", "", H[0] - 15, H[1] - 11, fs=20))
    s.append(_mtxt("M", "", M[0] + 18, M[1] - 8, fs=20))
    s.append(_mtxt("F", "", F[0] + 4, F[1] + 31, fs=20))
    s.append(_mtxt("E", "", 72, 76, fs=20))
    return _wrap(210, 184, "".join(s), bg=None)


def e331b() -> str:
    """图 3.3-2：准线 l 过垂足 K，O 是 KF 的中点，M 在抛物线上，d＝|MH|。"""
    s = [_arrow(14, 100, 150, 100), _arrow(68, 172, 68, 8)]
    s.append(_mtxt("x", "", 138, 122, fs=19))
    s.append(_mtxt("y", "", 78, 15, fs=19))
    s.append(_vl13(30, 18, 166, INK13, 1.9))
    s.append(_mtxt("l", "", 18, 32, fs=19))
    s.append(_par13(68, 100, 76, 36, 1))
    s.append(_par13(68, 100, 76, 36, -1))
    Mx, My = 104, 26
    s.append(_lx13(30, My, Mx, My, PINK13, 1.9))
    s.append(_lx13(Mx, My, 106, 100, PINK13, 1.9))
    s.append(_mtxt("d", "", 46, My - 10, fs=18))
    for x, y in ((30, 100), (68, 100), (106, 100), (Mx, My), (30, My)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.0" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("K", "", 22, 124, fs=19))
    s.append(_mtxt("O", "", 52, 124, fs=19))
    s.append(_mtxt("F", "", 108, 124, fs=19))
    s.append(_mtxt("M", "", Mx + 17, My + 4, fs=19))
    s.append(_mtxt("H", "", 20, My + 21, fs=19))
    return _wrap(160, 180, "".join(s))


def _pq(kind) -> str:
    """四种开口的抛物线小图（96×96）。水平开口 f=24（顶点到焦点 12），
    垂直开口 f=14 —— 竖向空间更紧，教材原图里竖直那两把的焦点也确实更贴近顶点。"""
    s = []
    if kind == "r":
        s = [_arw13(4, 48, 90, 48), _arw13(40, 90, 40, 6)]
        s.append(_mtxt("x", "", 76, 68, fs=14))
        s.append(_mtxt("y", "", 48, 18, fs=14))
        s.append(_vl13(28, 18, 78, PINK13, 2.0))
        s.append(_mtxt("l", "", 24, 84, fs=14))
        s.append(_hpar13(40, 48, 24.0, 30, 1))
        s.append('<circle cx="52" cy="48" r="2.6" fill="%s"/>' % INK13)
        s.append(_mtxt("F", "", 55, 66, fs=14))
        s.append(_mtxt("O", "", 27, 66, fs=14))
    elif kind == "l":
        s = [_arw13(6, 48, 92, 48), _arw13(56, 90, 56, 6)]
        s.append(_mtxt("x", "", 78, 68, fs=14))
        s.append(_mtxt("y", "", 64, 18, fs=14))
        s.append(_vl13(68, 18, 78, PINK13, 2.0))
        s.append(_mtxt("l", "", 72, 84, fs=14))
        s.append(_hpar13(56, 48, 24.0, 30, -1))
        s.append('<circle cx="44" cy="48" r="2.6" fill="%s"/>' % INK13)
        s.append(_mtxt("F", "", 25, 66, fs=14))
        s.append(_mtxt("O", "", 61, 66, fs=14))
    elif kind == "u":
        s = [_arw13(4, 52, 90, 52), _arw13(40, 90, 40, 4)]
        s.append(_mtxt("x", "", 76, 72, fs=14))
        s.append(_mtxt("y", "", 48, 17, fs=14))
        s.append(_lx13(10, 64, 70, 64, PINK13, 2.0))
        s.append(_mtxt("l", "", 13, 60, fs=14))
        s.append(_vert13(40, 52, 14.0, 28, -1))
        s.append('<circle cx="40" cy="45" r="2.6" fill="%s"/>' % INK13)
        s.append(_mtxt("F", "", 22, 47, fs=14))
        s.append(_mtxt("O", "", 24, 72, fs=14))
    else:
        s = [_arw13(4, 44, 90, 44), _arw13(40, 6, 40, 92)]
        s.append(_mtxt("x", "", 76, 64, fs=14))
        s.append(_mtxt("y", "", 48, 16, fs=14))
        s.append(_lx13(10, 32, 70, 32, PINK13, 2.0))
        s.append(_mtxt("l", "", 13, 28, fs=14))
        s.append(_vert13(40, 44, 14.0, 28, 1))
        s.append('<circle cx="40" cy="51" r="2.6" fill="%s"/>' % INK13)
        s.append(_mtxt("F", "", 22, 55, fs=14))
        s.append(_mtxt("O", "", 47, 62, fs=14))
    return _wrap(96, 96, "".join(s))


def e331c() -> str:
    return _pq("r")


def e331d() -> str:
    return _pq("l")


def e331e() -> str:
    return _pq("u")


def e331f() -> str:
    return _pq("d")


def e331h() -> str:
    """图 3.3-3（1）：一束平行波束射入抛物面，反射后聚于焦点。"""
    vx, vy, fant = 20.0, 98.0, 45.0
    s = [_par13(vx, vy, fant, 86, 1), _par13(vx, vy, fant, 86, -1)]
    s.append(_vl13(104, 6, 186, INK13, 1.7, "9 6"))
    beams = (56, 74, 138, 156)
    for yy in beams:
        xy = vx + (yy - vy) ** 2 / (2 * fant)
        s.append(_lx13(128, yy, xy + 2, yy, PINK13, 1.7))
        s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="1.7"/>' % (xy + 9, yy - 3.8, xy, yy, xy + 9, yy + 3.8, PINK13))
    for yy in (56, 156):
        xy = vx + (yy - vy) ** 2 / (2 * fant)
        s.append(_lx13(xy, yy, 101, vy, PINK13, 1.7))
        s.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="%s" '
                 'stroke-width="1.7"/>' % (91, vy - 5.5, 101, vy, 91, vy + 5.5, PINK13))
    # 馈源：喇叭口 + 小箱 + 支杆
    s.append('<rect x="99" y="92" width="15" height="12" rx="1.5" fill="#c9d3da" stroke="%s" '
             'stroke-width="1.3"/>' % INK13)
    s.append('<rect x="112" y="95" width="12" height="6" rx="1" fill="#c9d3da" stroke="%s" '
             'stroke-width="1.3"/>' % INK13)
    s.append(_lx13(124, vy, 134, vy, INK13, 2.0))
    s.append(_lx13(101, vy, 90, vy, INK13, 1.4, "4 3"))
    s.append(_mtxt("(1)", "", 70, 206, fs=17))
    return _wrap(140, 210, "".join(s), bg=None)


def e331i() -> str:
    """图 3.3-3（2）：顶点在原点、焦点在 x 轴的抛物线，A(1, 2.4)、B(1, −2.4)。"""
    O = (78.0, 100.0)
    S = 28.0
    fx = O[0] + 1.44 * S
    s = [_arrow(6, O[1], 156, O[1]), _arrow(O[0], 194, O[0], 6)]
    s.append(_mtxt("x", "", 142, O[1] + 25, fs=19))
    s.append(_mtxt("y", "", O[0] + 9, 14, fs=19))
    s.append(_vl13(O[0] - 1.44 * S, 26, 172, PINK13, 1.8, "6 4"))
    s.append(_mtxt("l", "", O[0] - 1.44 * S - 13, 172, fs=18))
    s.append(_vl13(O[0] + S, 22, 178, INK13, 1.6))
    s.append(_par13(O[0], O[1], 2 * 1.44 * S, 40, 1))
    s.append(_par13(O[0], O[1], 2 * 1.44 * S, 40, -1))
    for x, y in ((O[0] + S, O[1] - 2.4 * S), (O[0] + S, O[1] + 2.4 * S), (fx, O[1]), O):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("A", "", O[0] + S + 17, O[1] - 2.4 * S - 1, fs=19))
    s.append(_mtxt("B", "", O[0] + S + 17, O[1] + 2.4 * S + 13, fs=19))
    s.append(_mtxt("F", "", fx + 2, O[1] + 28, fs=19))
    s.append(_mtxt("O", "", O[0] - 19, O[1] + 24, fs=19))
    s.append(_mtxt("(2)", "", 80, 193, fs=17))
    return _wrap(160, 200, "".join(s))


def c13e():
    return [("s331a.svg", e331a()), ("s331b.svg", e331b()), ("s331c.svg", e331c()),
            ("s331d.svg", e331d()), ("s331e.svg", e331e()), ("s331f.svg", e331f()),
            ("s331h.svg", e331h()), ("s331i.svg", e331i())]



# ============================================================ 13.3.2 抛物线的简单几何性质


def e332a() -> str:
    """图 3.3-4：直线 l 过焦点 F 交抛物线于 A、B，A′、B′ 在准线上。"""
    O, a = (67.0, 95.0), 17.8
    fant = 2.0 * a
    s = [_arrow(30, 95, 152, 95), _arrow(67, 182, 67, 8)]
    s.append(_mtxt("x", "", 136, 118, fs=19))
    s.append(_mtxt("y", "", 79, 17, fs=19))
    s.append(_vl13(O[0] - a, 16, 172, INK13, 1.9))
    s.append(_par13(O[0], O[1], fant, 84, 1))
    s.append(_par13(O[0], O[1], fant, 84, -1))
    A, B = (138.7, 23.5), (71.5, 112.9)
    s.append(_lx13(28, 138, 146, 14, PINK13, 2.0))
    s.append(_mtxt("l", "", 148, 44, fs=19))
    s.append(_lx13(O[0] - a, A[1], A[0], A[1], INK13, 1.7))
    s.append(_lx13(O[0] - a, B[1], B[0], B[1], INK13, 1.7))
    for x, y in ((O[0] - a, A[1]), (O[0] - a, B[1])):
        s.append('<path d="M%.1f %.1f h9 M%.1f %.1f v9" fill="none" stroke="%s" '
                 'stroke-width="1.3"/>' % (x, y, x, y, INK13))
    for x, y in (A, B, (O[0] + a, 95)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("A", "", A[0] - 9, A[1] - 10, fs=19))
    s.append(_mtxt("B", "", B[0] - 18, B[1] + 18, fs=19))
    s.append(_pr13("A", O[0] - a - 22, A[1] + 2, fs=19))
    s.append(_pr13("B", O[0] - a - 22, B[1] + 2, fs=19))
    s.append(_mtxt("F", "", O[0] + a + 3, 122, fs=19))
    s.append(_mtxt("O", "", O[0] - 20, 122, fs=19))
    return _wrap(160, 190, "".join(s))


def e332b() -> str:
    """图 3.3-5：过 F 的弦 AB，直线 OA 交准线于 D，DB 平行于 x 轴。"""
    O, a = (68.0, 100.0), 28.0
    s = [_arrow(22, 100, 150, 100), _arrow(68, 186, 68, 8)]
    s.append(_mtxt("x", "", 134, 123, fs=19))
    s.append(_mtxt("y", "", 77, 16, fs=19))
    s.append(_vl13(O[0] - a, 16, 178, INK13, 1.9))
    s.append(_mtxt("l", "", 28, 34, fs=19))
    s.append(_par13(O[0], O[1], 2 * a, 56, 1))
    s.append(_par13(O[0], O[1], 2 * a, 44, -1))
    A, B, D = (116.9, 26.0), (84.0, 142.4), (40.0, 142.4)
    s.append(_lx13(A[0], A[1], B[0], B[1], INK13, 2.0))
    s.append(_lx13(A[0] + 7, A[1] - 6, O[0], O[1], PINK13, 2.0))
    s.append(_lx13(D[0] - 14, D[1], B[0] + 44, D[1], PINK13, 2.0))
    for x, y in (A, B, D, (O[0] + a, 100)):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("A", "", A[0] + 2, A[1] - 9, fs=19))
    s.append(_mtxt("B", "", B[0] + 16, B[1] - 4, fs=19))
    s.append(_mtxt("D", "", D[0] - 24, D[1] + 2, fs=19))
    s.append(_mtxt("F", "", O[0] + a + 1, 123, fs=19))
    s.append(_mtxt("O", "", O[0] - 18, 123, fs=19))
    return _wrap(155, 190, "".join(s))


def e332c() -> str:
    """图 3.3-6：B 在过 C 的竖直线上，M 在 OB 上，矩形 DMEC 与交点 P（P 在 OE 与 MD 的交点）。"""
    s = [_arrow(30, 55, 160, 55), _arrow(38, 158, 38, 8)]
    s.append(_mtxt("x", "", 146, 78, fs=19))
    s.append(_mtxt("y", "", 47, 16, fs=19))
    O, C, D, B, M, E = ((38, 55), (128, 55), (95, 55), (128, 145),
                        (95, 105), (128, 105))
    P = (95.0, 86.7)
    s.append(_lx13(*O, *B, PINK13, 2.0))
    s.append(_lx13(*O, *E, PINK13, 2.0))
    s.append(_lx13(M[0], M[1], M[0], D[1], BLUE13, 2.0))
    s.append(_lx13(M[0], M[1], E[0], E[1], BLUE13, 2.0))
    s.append(_lx13(C[0], C[1], B[0], B[1], BLUE13, 2.0))
    for x, y in (O, C, D, B, M, E, P):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.8" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("O", "", O[0] - 18, O[1] + 22, fs=19))
    s.append(_mtxt("C", "", C[0] + 2, C[1] - 10, fs=19))
    s.append(_mtxt("D", "", D[0] - 2, D[1] - 10, fs=19))
    s.append(_mtxt("B", "", B[0] + 12, B[1] + 12, fs=19))
    s.append(_mtxt("M", "", M[0] - 20, M[1] + 14, fs=19))
    s.append(_mtxt("E", "", E[0] + 13, E[1] + 4, fs=19))
    s.append(_mtxt("P", "", P[0] + 15, P[1] - 2, fs=19))
    return _wrap(165, 165, "".join(s))


def e332d() -> str:
    """图 3.3-7：抛物拱 AOB，AB 为水平弦。"""
    A, O, B = (14.0, 92.0), (65.0, 22.0), (116.0, 92.0)
    k = (92.0 - 22.0) / ((65.0 - 14.0) ** 2)
    pts = []
    for i in range(49):
        x = 14.0 + 102.0 * i / 48.0
        pts.append((x, 22.0 + k * (x - 65.0) ** 2))
    s = ['<polyline points="%s" fill="none" stroke="%s" stroke-width="2.6"/>'
         % (" ".join("%.1f,%.1f" % q for q in pts), INK13)]
    s.append(_lx13(A[0], A[1], B[0], B[1], BLUE13, 1.8, "7 5"))
    s.append(_lx13(O[0], O[1] + 6, O[0], A[1], BLUE13, 1.8, "7 5"))
    for x, y in (A, O, B):
        s.append('<circle cx="%.1f" cy="%.1f" r="3.0" fill="%s"/>' % (x, y, INK13))
    s.append('<rect x="%.1f" y="%.1f" width="7" height="7" fill="%s" '
             'transform="rotate(45 65 92)"/>' % (61.5, 88.5, BLUE13))
    s.append(_mtxt("O", "", O[0] + 3, O[1] - 10, fs=19))
    s.append(_mtxt("A", "", A[0] - 2, A[1] + 20, fs=19))
    s.append(_mtxt("B", "", B[0] - 4, B[1] + 20, fs=19))
    return _wrap(130, 120, "".join(s))


def e332f() -> str:
    """习题第 5 题：F 为焦点，M 在抛物线上，∠MFx＝60°。"""
    O, a = (24.0, 62.0), 16.0
    s = [_arrow(4, 62, 78, 62), _arrow(24, 116, 24, 4)]
    s.append(_mtxt("x", "", 68, 80, fs=15))
    s.append(_mtxt("y", "", 31, 12, fs=15))
    s.append(_par13(O[0], O[1], 2 * a, 44, 1))
    s.append(_par13(O[0], O[1], 2 * a, 30, -1))
    M, F = (59.4, 28.4), (40.0, 62.0)
    s.append(_lx13(F[0], F[1], M[0], M[1], PINK13, 2.2))
    for x, y in (M, F):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("M", "", M[0] - 10, M[1] - 9, fs=15))
    s.append(_mtxt("F", "", F[0] - 9, F[1] + 17, fs=15))
    s.append(_mtxt("O", "", O[0] - 19, O[1] + 17, fs=15))
    return _wrap(80, 120, "".join(s))


def e332g() -> str:
    """习题第 6 题：直线 y＝x−2 与抛物线 y²＝2x 交于 A、B，O 为原点。"""
    O = (22.0, 54.0)
    S = 10.0
    s = [_arrow(4, 54, 78, 54), _arrow(22, 112, 22, 4)]
    s.append(_mtxt("x", "", 68, 72, fs=15))
    s.append(_mtxt("y", "", 29, 12, fs=15))
    s.append(_par13(O[0], O[1], 2 * 0.5 * S, 50, 1))
    s.append(_par13(O[0], O[1], 2 * 0.5 * S, 44, -1))
    A, B = (29.6, 66.4), (74.4, 21.6)
    s.append(_lx13(12, 62, 70, 4, INK13, 2.0))
    s.append(_lx13(A[0], A[1], B[0], B[1], PINK13, 2.2))
    for x, y in (A, B, (27.0, 54.0)):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("A", "", A[0] + 8, A[1] + 12, fs=15))
    s.append(_mtxt("B", "", B[0] + 3, B[1] - 7, fs=15))
    s.append(_mtxt("F", "", 14, 62, fs=15))
    s.append(_mtxt("O", "", O[0] - 18, O[1] - 3, fs=15))
    return _wrap(80, 116, "".join(s))


def e332h() -> str:
    """习题第 7 题：吊车梁鱼腹部分 AOB 宽 7 m、高 0.7 m。"""
    A, B, O = (20.0, 50.0), (110.0, 50.0), (65.0, 72.0)
    k = (72.0 - 50.0) / (45.0 ** 2)
    pts = []
    for i in range(49):
        x = 20.0 + 90.0 * i / 48.0
        pts.append((x, 72.0 - k * (x - 65.0) ** 2))
    s = ['<path d="M8 18 H122 V50 H110 %s H20 V50 H8 Z" fill="#c9d3da" stroke="%s" '
         'stroke-width="1.6"/>' % (" ".join("L%.1f %.1f" % q for q in pts), INK13)]
    # 尺寸 7
    s.append(_arrow(20, 94, 110, 94))
    s.append(_arrow(110, 94, 20, 94))
    s.append(_mtxt("7", "", 65, 91, fs=15))
    # 尺寸 0.7（竖排，放右侧）
    s.append(_arrow(126, 50, 126, 72))
    s.append(_arrow(126, 72, 126, 50))
    s.append('<text x="136" y="61" font-size="14" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif" transform="rotate(-90 136 61)">0.7</text>'
             % INK13)
    s.append(_arrow(8, 72, 132, 72))
    s.append(_arrow(65, 84, 65, 8))
    s.append(_mtxt("A", "", A[0] + 4, A[1] - 8, fs=15))
    s.append(_mtxt("B", "", B[0] - 8, B[1] - 8, fs=15))
    s.append(_mtxt("O", "", O[0] - 4, O[1] + 16, fs=15))
    s.append(_mtxt("x", "", 120, 92, fs=15))
    s.append(_mtxt("y", "", 71, 14, fs=15))
    return _wrap(144, 104, "".join(s))


def c13f():
    return [("s332a.svg", e332a()), ("s332b.svg", e332b()), ("s332c.svg", e332c()),
            ("s332d.svg", e332d()), ("s332f.svg", e332f()), ("s332g.svg", e332g()),
            ("s332h.svg", e332h())]




# ============================================================ 第 13 章小结 · 复习参考题


def _box13(x, y, w, h, txt, color=BLUE13, fs=13):
    """结构框图里的白底描边小方框（文字居中）。"""
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fff" stroke="%s" '
            'stroke-width="1"/>' % (x, y, w, h, color)
            + '<text x="%.1f" y="%.1f" font-size="%d" fill="#1a1a1a" text-anchor="middle" '
              'font-family="Songti SC,SimSun,serif">%s</text>'
              % (x + w / 2.0, y + h / 2.0 + fs * 0.36, fs, txt))


def _dbl13(x1, y1, x2, y2, color=INK13, wid=1.1, h=4.0):
    """双向尺寸箭头（两端都是实心三角）。"""
    return (_lx13(x1, y1, x2, y2, color, wid) + _arw13(x2, y2, x1, y1, color, wid, h)
            + _arw13(x1, y1, x2, y2, color, wid, h))


def e13a() -> str:
    """第 13 章知识结构框图。"""
    L = BLUE13
    s = ['<g stroke="%s" stroke-width="1" fill="none">' % L]
    s.append('<path d="M210 32 V44 M46 44 H374 M46 44 V58 M210 44 V58 M374 44 V58"/>')
    s.append('<path d="M46 84 V100 M210 84 V100 M374 84 V100 M46 100 H374"/>')
    s.append('<path d="M210 100 V118"/>')
    s.append('<path d="M210 146 V176 M210 204 V234 M210 262 V294"/>')
    s.append('<path d="M302 249 H322 M322 241 V368"/>')
    for yy in (241, 269, 297, 325, 358):
        s.append('<path d="M322 %d H340"/>' % yy)
    for x, y in ((210, 116), (210, 174), (210, 232), (210, 292)):
        s.append('<path d="M%.1f %.1f l-3.4 -5.6 h6.8 Z" fill="%s" stroke="none"/>' % (x, y, L))
    s.append('</g>')
    s.append(_box13(145, 6, 130, 26, "用平面截圆锥"))
    s.append(_box13(1, 58, 90, 26, "椭圆"))
    s.append(_box13(165, 58, 90, 26, "双曲线"))
    s.append(_box13(329, 58, 90, 26, "抛物线"))
    s.append(_box13(125, 120, 170, 26, "三种圆锥曲线的定义"))
    s.append(_box13(118, 178, 184, 26, "三种圆锥曲线的标准方程"))
    s.append(_box13(118, 236, 184, 26, "三种圆锥曲线的几何性质"))
    s.append(_box13(125, 296, 170, 26, "三种圆锥曲线的应用"))
    s.append('<text x="218" y="168" font-size="13" fill="#1a1a1a" '
             'font-family="Songti SC,SimSun,serif">坐标法</text>')
    for i, t in enumerate(("范围", "顶点", "对称性", "离心率")):
        s.append(_box13(340, 229 + i * 28, 72, 22, t))
    s.append('<rect x="340" y="338" width="72" height="40" fill="#fff" stroke="%s" '
             'stroke-width="1"/>' % L)
    s.append('<text x="376" y="355" font-size="12" fill="#1a1a1a" text-anchor="middle" '
             'font-family="Songti SC,SimSun,serif">渐近线</text>')
    s.append('<text x="376" y="370" font-size="9.5" fill="#1a1a1a" text-anchor="middle" '
             'font-family="Songti SC,SimSun,serif">（双曲线）</text>')
    return _wrap(420, 386, "".join(s))


def e13b() -> str:
    """复习参考题第 1 题：以 OA 为半径的圆与椭圆的交点。"""
    O = (68.0, 86.0)
    s = [_arw13(10, 86, 146, 86), _arw13(68, 150, 68, 20)]
    s.append(_mtxt("x", "", 140, 104, fs=16))
    s.append(_mtxt("y", "", 76, 26, fs=16))
    s.append('<circle cx="%.1f" cy="%.1f" r="44" fill="none" stroke="%s" stroke-width="1.9"/>'
             % (O[0], O[1], BLUE13))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="40" ry="27" fill="none" stroke="%s" '
             'stroke-width="1.9"/>' % (O[0], O[1], PINK13))
    for xx in (108.0, 24.0, 90.0):
        s.append('<circle cx="%.1f" cy="86" r="2.6" fill="%s"/>' % (xx, INK13))
    s.append(_mtxt("A", "", 118, 80, fs=16))
    s.append(_mtxt("B", "", 14, 80, fs=16))
    s.append(_mtxt("F", "2", 98, 105, fs=16))
    s.append(_mtxt("O", "", 52, 105, fs=16))
    return _wrap(158, 168, "".join(s))


def e13c() -> str:
    """复习参考题第 8 题：椭圆上的 P、B 与两个焦点。"""
    O = (72.0, 76.0)
    s = [_arw13(6, 76, 144, 76), _arw13(72, 140, 72, 14)]
    s.append(_mtxt("x", "", 138, 94, fs=16))
    s.append(_mtxt("y", "", 80, 22, fs=16))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="52" ry="36" fill="none" stroke="%s" '
             'stroke-width="1.9"/>' % (O[0], O[1], BLUE13))
    P, B, F1, F2, A = (36.0, 50.0), (76.0, 40.5), (36.0, 76.0), (108.0, 76.0), (124.0, 76.0)
    s.append(_lx13(P[0], P[1], B[0], B[1], PINK13, 1.9))
    s.append(_lx13(P[0], P[1], F1[0], F1[1], PINK13, 1.9))
    for x, y in (P, B, F1, F2, A):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("P", "", P[0] - 11, P[1] - 4, fs=16))
    s.append(_mtxt("B", "", B[0] + 11, B[1] + 2, fs=16))
    s.append(_mtxt("F", "1", F1[0] - 13, F1[1] + 18, fs=16))
    s.append(_mtxt("F", "2", F2[0] + 1, F2[1] + 18, fs=16))
    s.append(_mtxt("A", "", A[0] + 11, A[1] - 3, fs=16))
    s.append(_mtxt("O", "", O[0] - 16, O[1] + 18, fs=16))
    return _wrap(148, 148, "".join(s))


def e13d() -> str:
    """复习参考题第 10 题：过 O 的两条射线交抛物线于 A、B，O 到 AB 的垂足 D。"""
    O = (50.0, 75.0)
    s = [_arw13(8, 75, 142, 75), _arw13(50, 142, 50, 14)]
    s.append(_mtxt("x", "", 134, 93, fs=16))
    s.append(_mtxt("y", "", 58, 24, fs=16))
    s.append(_par13(O[0], O[1], 60.0, 40, 1))
    s.append(_par13(O[0], O[1], 60.0, 35, -1))
    A, B, D = (62.0, 37.0), (76.0, 131.0), (67.8, 72.1)
    s.append(_lx13(O[0], O[1], 69, 14, INK13, 1.9))
    s.append(_lx13(O[0], O[1], 79, 140, INK13, 1.9))
    s.append(_lx13(69, 14, 79, 140, PINK13, 1.9))
    s.append(_lx13(O[0], O[1], D[0], D[1], PINK13, 1.9))
    for x, y in (A, B, D, O):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>' % (x, y, INK13))
    s.append(_mtxt("A", "", A[0] + 13, A[1] - 5, fs=16))
    s.append(_mtxt("B", "", B[0] + 13, B[1] + 11, fs=16))
    s.append(_mtxt("D", "", D[0] + 12, D[1] - 5, fs=16))
    s.append(_mtxt("O", "", O[0] - 15, O[1] + 17, fs=16))
    return _wrap(148, 148, "".join(s))


def e13e() -> str:
    """复习参考题第 14 题：抛物线形隧道截面，标注 6 m／2 m／3 m／3 m／8 m。"""
    GY = 100.0          # 地面
    SW = 15.0           # 每米像素
    s = [_lx13(12, GY, 170, GY, INK13, 1.6)]
    pts = []
    for i in range(49):
        x = -60.0 + 120.0 * i / 48.0
        pts.append("%.1f %.1f" % (90 + x, 70.0 - 60.0 * (1 - (x / 60.0) ** 2)))
    s.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2"/>'
             % (" ".join(pts), BLUE13))
    s.append(_lx13(30, 70, 30, GY, INK13, 1.6))
    s.append(_lx13(150, 70, 150, GY, INK13, 1.6))
    for x in (90,):
        s.append(_vl13(x, 70, GY, INK13, 1.1, "5 4"))
    s.append(_lx13(30, 70, 150, 70, INK13, 1.1, "5 4"))
    for xx in (45, 135):
        s.append(_lx13(xx, 90, xx, 100, INK13, 1.2))
    s.append(_mtxt("A", "", 38, 94, fs=13))
    s.append(_mtxt("B", "", 140, 94, fs=13))
    s.append('<text x="126" y="26" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Songti SC,SimSun,serif">抛物线</text>' % INK13)
    s.append(_dbl13(16, 10, 16, GY))
    s.append('<text x="10" y="58" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif" transform="rotate(-90 10 58)">6 m</text>'
             % INK13)
    s.append(_dbl13(162, 70, 162, GY))
    s.append('<text x="172" y="88" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif" transform="rotate(-90 172 88)">2 m</text>'
             % INK13)
    s.append(_dbl13(45, 112, 90, 112))
    s.append(_dbl13(90, 112, 135, 112))
    s.append('<text x="66" y="109" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif">3 m</text>' % INK13)
    s.append('<text x="114" y="109" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif">3 m</text>' % INK13)
    s.append(_dbl13(30, 132, 150, 132))
    s.append('<text x="90" y="148" font-size="12" fill="%s" text-anchor="middle" '
             'font-family="Times New Roman,serif">8 m</text>' % INK13)
    for x in (30, 150):
        s.append(_vl13(x, GY, 136, INK13, 0.9, "3 3"))
    return _wrap(182, 154, "".join(s))


def c13g():
    return [("s13a.svg", e13a()), ("s13b.svg", e13b()), ("s13c.svg", e13c()),
            ("s13d.svg", e13d()), ("s13e.svg", e13e())]



if __name__ == "__main__":
    main()
