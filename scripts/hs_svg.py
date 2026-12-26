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
    for name, txt in (("t831.svg", fig831()), ("s18.svg", S18), ("s532.svg", S532)):
        p = IMG / name
        p.write_text(txt, encoding="utf-8")
        print("%-10s %6.1f KB" % (name, p.stat().st_size / 1024.0))


if __name__ == "__main__":
    main()
