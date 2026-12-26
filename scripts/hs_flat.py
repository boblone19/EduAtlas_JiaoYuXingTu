# -*- coding: utf-8 -*-
"""平面向量插图生成器（第 6 章起，D-501 的 A 类产路：可计算结构图 → 纯 SVG）。

坐标一律用「旧位图像素」：viewBox 与换下来的 webp 同尺寸，换图时页面里的显示宽度
不动，版面零改动。量测来自 E:\\Temp\\fm.py（PDF 6× 渲染 → 与位图整数平移对齐 →
分色掩膜 + Hough（含聚簇去重）+ 字形组 + 小圆点），每个 fig 的 docstring 里记着实测
端点与对齐量，便于复核或在别的册复用。

用法：python scripts/hs_flat.py            # 写出全部 SVG 到 output/web/hs/img
"""
from __future__ import annotations

import math

from hs_solids import IMG, INK, _arr, _ln, wrap

LW = 2.4              # 位图里线身约 2.3–2.5px（6× 量测 4.5–5px）
AH = 13.0             # 箭头长（6× 量测约 26–30px）
MAG = "#e40084"       # 洋红向量（实测 228,0,132）
CYA = "#00a8e4"       # 青向量（实测 0,168,228）
GRY = "#808080"

LAT = "Times New Roman,Times,serif"
CJK = "Songti SC,Source Han Serif SC,SimSun,serif"


def _dot(x, y, r=4.0, c=INK):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, c)


def parse(svg, name="?"):
    """写出前先自检 XML：属性里出现裸引号时浏览器只显示破图，构建阶段就得炸。"""
    import xml.etree.ElementTree as ET

    try:
        ET.fromstring(svg)
    except ET.ParseError as e:
        raise SystemExit("%s 不是合法 SVG：%s" % (name, e))


def _t(x, y, t, fs=30, anchor="start", italic=False, font=LAT, tlen=None):
    """y 是基线。教材里这些字母压在空白处，不加白描边（原图没有描边）。

    `tlen` 给整串的推进宽度：教材的「（起点）」这类汉字标签字距比默认宽，靠
    textLength 把 4 个字撑到实测字盒宽度，字身大小仍由 fs 控制。
    """
    return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%g" font-family="%s"%s%s '
            'fill="%s">%s</text>'
            % (x, y, anchor, fs, font, ' font-style="italic"' if italic else "",
               ' textLength="%.1f" lengthAdjust="spacing"' % tlen if tlen else "", INK, t))


def _vig(a, b, c=MAG, lw=LW, size=AH):
    """a→b 的向量：线身 + b 端实心小三角。"""
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    k = max(0.0, (L - size * 0.62) / L)
    m = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    return _ln(a, m, c, lw) + _arr(b[0], b[1], ang, c, size)


# ------------------------------------------------------------------ 6.1 平面向量的概念
def f613():
    """图 6.1-3：向量 a 从起点 A 指向终点 B（378×209，对齐 ox=0 oy=74）。

    实测：洋红 (15.5,165.5)→(260,13)；两端实心点 (263.8,10.2) r4.0、(12.8,168.8) r4.0；
    右上「B(终点)」B 起 x267、括号与汉字起 x302、基线 26（字形盒 y5.5–29.5，宽 66.5）；
    左下「A(起点)」A 起 x11、括号起 x41.5、基线 202（字形盒 y182.5–206，宽 82——书上
    这行的字距比上面那行宽，用 textLength 撑开，见 _t）。
    """
    W, H = 378, 209
    s = [_vig((15.5, 165.5), (260.0, 13.0), MAG),
         _dot(12.8, 168.8), _dot(263.8, 10.2),
         _t(267, 26, "B", 30, italic=True),
         _t(302, 26, "(终点)", 23, font=CJK, tlen=68),
         _t(11, 202, "A", 30, italic=True),
         _t(41.5, 202, "(起点)", 23, font=CJK, tlen=84)]
    return wrap(W, H, "".join(s), "图 6.1-3 一个向量：从起点 A 指向终点 B")


def f615():
    """图 6.1-5：两个方向不同的向量 a、b（234×214，对齐 ox=0 oy=23）。

    实测：洋红 (187.5,210.5)→(6.5,28)；青 (105,7)→(228.5,130.5)；
    标签 a 字形盒 x107–120 y102.5–116、b x158.5–171.5 y32.5–53（基线=盒底）。
    """
    W, H = 234, 214
    s = [_vig((187.5, 210.5), (6.5, 28.0), MAG),
         _vig((105.0, 7.0), (228.5, 130.5), CYA),
         _t(107, 116, "a", 30, italic=True),
         _t(158.5, 53, "b", 30, italic=True)]
    return wrap(W, H, "".join(s), "图 6.1-5 两个方向不同的向量 a、b")


def f616():
    """图 6.1-6：两个方向相同的向量 a、b（215×201，对齐 ox=6 oy=10）。

    实测：洋红 (9,153)→(127.5,5.5)；青 (90,198)→(208.5,50)；
    标签 a 字形盒 x55–68 y58.5–72、b x133–146 y101–121。
    """
    W, H = 215, 201
    s = [_vig((9.0, 153.0), (127.5, 5.5), MAG),
         _vig((90.0, 198.0), (208.5, 50.0), CYA),
         _t(55, 72, "a", 30, italic=True),
         _t(133, 121, "b", 30, italic=True)]
    return wrap(W, H, "".join(s), "图 6.1-6 两个方向相同的向量 a、b")


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    figs = [("s61-3.svg", f613()),
            ("s61-5.svg", f615()),
            ("s61-6.svg", f616())]
    for name, svg in figs:
        parse(svg, name)        # 属性里再有裸引号会整张图变破图（6.1 第一版就踩了）
        (IMG / name).write_text(svg, encoding="utf-8")
        print(name, len(svg))


if __name__ == "__main__":
    main()
