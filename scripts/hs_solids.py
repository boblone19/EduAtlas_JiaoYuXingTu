# -*- coding: utf-8 -*-
"""立体几何示意图生成器（D-501 的 A 类产路：可计算结构图 → 纯 SVG）。

投影：正交立体投影，先绕 Z 转方位角 az、再按仰角 el 俯视

    屏幕 x = cx + s·(x·cos az − y·sin az)
    屏幕 y = cy − s·z·cos el − s·(x·sin az + y·cos az)·sin el

±X 对称（az=0 时 X 轴正对屏幕水平），+Y 朝屏幕里即靠上——这是教材立体图的画法。
（固定斜二测会让后方顶点单向偏移、整排图看着歪，见 D-517。）

体：底面是水平面上的多边形（逆时针），顶面可以是等长的另一圈顶点（棱柱/棱台）
或单个 apex（棱锥）。可见性按「侧面投影后的有向面积与底面反号」判定，对任意凸
底面都成立；底边、侧棱跟着所属侧面走，被遮挡的画教材惯用的青色虚线。

用法：python scripts/hs_solids.py           # 写出全部 SVG 到 output/web/hs/img
"""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "output" / "web" / "hs" / "img"

INK = "#1a1a1a"       # 轮廓
HID = "#2aa8e0"       # 被遮挡的棱（教材惯用的青色虚线）
PINK = "#e6007e"      # 引线
LW = 2.2


class Cam:
    """正交立体投影相机（说明见模块 docstring）。"""

    def __init__(self, cx, cy, s, az=0.0, el=18.0):
        self.cx, self.cy, self.s = cx, cy, s
        self.ca, self.sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        self.ce, self.se = math.cos(math.radians(el)), math.sin(math.radians(el))

    def __call__(self, x, y, z=0.0):
        px = x * self.ca - y * self.sa
        py = x * self.sa + y * self.ca
        return (self.cx + self.s * px,
                self.cy - self.s * z * self.ce - self.s * py * self.se)


def _fmt(pts):
    return " ".join("%.1f,%.1f" % p for p in pts)


def _area2(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s


def _ring(n, rad, rot, z=0.0, shift=(0.0, 0.0)):
    """水平面上的正 n 边形顶点（3D 坐标），角度 rot 起、每 2π/n 一个。"""
    out = []
    for i in range(n):
        a = math.radians(rot) + 2.0 * math.pi * i / n
        out.append((rad * math.cos(a) + shift[0],
                    rad * math.sin(a) + shift[1], z))
    return out


def solid(base, cam, apex=None, top=None, side_fill=None, base_fill=None,
          top_fill=None, side_colors=None, hidden_extra=(), visible_extra=(),
          no_hidden=False):
    """任意凸多面体的斜面示意。

    base       底面顶点 [(x, y), ...]，从上方看逆时针
    apex       棱锥顶点 (x, y, z)
    top        棱柱/棱台顶面顶点 [(x, y, z), ...]，与 base 等长
    side_fill  可见侧面统填色；side_colors 按侧面序号单独给色（优先）
    hidden_extra / visible_extra  额外的虚线/实线线段（3D 端点对），供辅助线用
    no_hidden  不画被遮挡的棱（教材里的着色立体图只画轮廓，不画虚线）
    """
    b = [cam(x, y) for (x, y, _) in [(p[0], p[1], 0.0) for p in base]]
    n = len(b)
    if apex is not None:
        ap = cam(*apex)
        t = [ap] * n
        sides = [[b[i], b[(i + 1) % n], ap] for i in range(n)]
    else:
        t = [cam(*p) for p in top]
        sides = [[b[i], b[(i + 1) % n], t[(i + 1) % n], t[i]] for i in range(n)]

    neg = _area2(b) < 0.0
    vis = [(_area2(sp) > 0) != neg for sp in sides]

    s = []
    if base_fill:
        s.append('<polygon points="%s" fill="%s"/>' % (_fmt(b), base_fill))
    if side_fill or side_colors:
        for i in range(n):
            if vis[i]:
                col = (side_colors or {}).get(i, side_fill)
                if col:
                    s.append('<polygon points="%s" fill="%s"/>' % (_fmt(sides[i]), col))
    if top_fill and apex is None:
        s.append('<polygon points="%s" fill="%s"/>' % (_fmt(t), top_fill))

    hid, vls = [], []
    for i in range(n):
        j = (i + 1) % n
        # 底面第 i 条边：跟着第 i 个侧面走
        (vls if vis[i] else hid).append((b[i], b[j]))
        # 侧棱 i：属于第 i-1 与第 i 两个侧面，任一可见即实线
        (vls if (vis[i - 1] or vis[i]) else hid).append((b[i], t[i]))
    if apex is None:
        for i in range(n):
            vls.append((t[i], t[(i + 1) % n]))
    for (p, q) in hidden_extra:
        hid.append((cam(*p), cam(*q)))
    for (p, q) in visible_extra:
        vls.append((cam(*p), cam(*q)))

    if hid and not no_hidden:
        s.append('<g stroke="%s" stroke-width="%d" stroke-dasharray="9 7">%s</g>'
                 % (HID, LW, "".join(
                     '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (a + b2)
                     for a, b2 in hid)))
    s.append('<g stroke="%s" stroke-width="%d" stroke-linejoin="round">%s</g>'
             % (INK, LW, "".join(
                 '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (a + b2)
                 for a, b2 in vls)))
    return "".join(s)


def prismoid(n, rad, H, cam, rot=90.0, top_shift=(0.0, 0.0), top_rad=None,
             side_fill=None, base_fill=None, top_fill=None):
    """正 n 边形的棱柱 / 棱台 / 棱锥（top_rad=0 即棱锥）。"""
    rt = rad if top_rad is None else top_rad
    base = _ring(n, rad, rot)
    if rt <= 0.0:
        return solid(base, cam, apex=(top_shift[0], top_shift[1], H),
                     side_fill=side_fill, base_fill=base_fill, top_fill=top_fill)
    top = _ring(n, rt, rot, H, top_shift)
    return solid(base, cam, top=top, side_fill=side_fill,
                 base_fill=base_fill, top_fill=top_fill)


def label(cam, x, y, z, text, dx=0.0, dy=0.0, anchor="middle", fs=26, italic=True):
    """顶点字母：默认斜体 Times，带白描边压在线上也能看清。"""
    px, py = cam(x, y, z)
    return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%d" '
            'font-family="Times New Roman,serif"%s fill="#111" stroke="#fff" '
            'stroke-width="3.4" paint-order="stroke">%s</text>'
            % (px + dx, py + dy, anchor, fs, ' font-style="italic"' if italic else "", text))


def leader(cam, p, q, text, fs=25, anchor="end", color=PINK, dy=6):
    """引线标注：从标注点 p 拉一条粉色直线到文字 q（两端都是 3D 坐标）。"""
    a, b = cam(*p), cam(*q)
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.4"/>'
            % (a + b + (color,)) +
            '<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%d" '
            'font-family="SimSun,宋体,serif" fill="#111">%s</text>'
            % (b[0], b[1] + dy, anchor, fs, text))


def wrap(w, h, body, label_text):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" '
            'aria-label="%s"><rect width="%d" height="%d" fill="#fff"/>%s</svg>'
            % (w, h, label_text, w, h, body))


# ------------------------------------------------------------------ 图 8.1-6 四种棱柱
def s816() -> str:
    """图 8.1-6：四种棱柱——(1) 三棱柱直立 (2) 三棱柱斜 (3) 五棱柱直立 (4) 四棱柱斜。"""
    W, H = 1020, 213
    body = []
    body.append(prismoid(3, 0.68, 1.20, Cam(92, 178, 115), rot=90))
    body.append(prismoid(3, 0.68, 1.20, Cam(305, 178, 115), rot=90, top_shift=(0.34, 0.20)))
    body.append(prismoid(5, 0.72, 1.20, Cam(600, 178, 115), rot=90))
    body.append(prismoid(4, 0.62, 1.20, Cam(880, 178, 115), rot=45, top_shift=(0.14, 0.10)))
    return wrap(W, H, "".join(body),
                "图 8.1-6 四种棱柱：(1) 三棱柱 (2) 斜三棱柱 (3) 五棱柱 (4) 斜四棱柱")


# ------------------------------------------------------------------ 图 8.1-7 三棱锥
S817_BASE = [(-0.95, -0.62), (0.42, -0.80), (1.05, 0.18), (-0.35, 0.52)]
S817_APEX = (-0.12, -0.12, 1.66)


def s817() -> str:
    """图 8.1-7：棱锥——左为着色立体，右为线稿，标注顶点/侧棱/底面/侧面。"""
    W, H = 687, 251
    body = []
    # 左：着色体（顶面聚成 S，正面浅蓝、右侧面稍深）
    camL = Cam(176, 200, 104)
    body.append(solid(S817_BASE, camL, apex=S817_APEX,
                      side_colors={0: "#b6cfe1", 1: "#6d95b5"}, no_hidden=True))
    # 右：线稿 + 顶点字母 + 引线
    camR = Cam(478, 200, 104)
    body.append(solid(S817_BASE, camR, apex=S817_APEX,
                      base_fill="#cfe2f3", side_colors={1: "#f6ddc8"}))
    body.append(label(camR, *S817_APEX, "S", dx=0, dy=-12))
    body.append(label(camR, -0.95, -0.62, 0, "A", dx=-8, dy=20))
    body.append(label(camR, 0.42, -0.80, 0, "B", dx=6, dy=20))
    body.append(label(camR, 1.05, 0.18, 0, "C", dx=14, dy=6))
    body.append(label(camR, -0.35, 0.52, 0, "D", dx=-2, dy=-8))
    # 引线：顶点→S 右侧、侧棱→SA 中点、底面→底面内部、侧面→SBC 面
    body.append(leader(camR, (-0.12, -0.12, 1.66), (0.42, -0.05, 1.66), "顶点", anchor="start", dy=4))
    body.append(leader(camR, (-0.62, -0.42, 0.78), (-0.95, -0.62, 0.86), "侧棱", anchor="end", dy=4))
    body.append(leader(camR, (-0.10, -0.12, 0.0), (-1.28, -0.22, 0.0), "底面", anchor="end", dy=16))
    body.append(leader(camR, (0.72, -0.30, 0.72), (0.58, -0.92, 1.10), "侧面", anchor="start", dy=-2))
    return wrap(W, H, "".join(body),
                "图 8.1-7 棱锥：底面 ABCD 是多边形，其余各面都是有公共顶点 S 的三角形")


# ------------------------------------------------------------------ 图 8.1-5 六棱柱
S815_R, S815_H, S815_ROT = 0.78, 1.55, -120.0


def s815() -> str:
    """图 8.1-5：六棱柱——左为着色立体，右为线稿，标注侧面/侧棱/底面/顶点。"""
    W, H = 792, 301
    body = []
    ring = _ring(6, S815_R, S815_ROT)
    b2 = [(p[0], p[1]) for p in ring]
    top = [(p[0], p[1], S815_H) for p in ring]

    camL = Cam(180, 246, 118)
    body.append(solid(b2, camL, top=top, top_fill="#cfe0ee",
                      side_colors={0: "#bcd5e6", 1: "#6d95b5", 5: "#9fc0d8"},
                      no_hidden=True))

    camR = Cam(596, 246, 118)
    body.append(solid(b2, camR, top=top, base_fill="#e2e2e2", top_fill="#cfe2f3",
                      side_colors={5: "#f6ddc8"}))

    # 顶点字母：A…F 在底面、A′…F′ 在顶面
    pts_b = [("A", -6, 22), ("B", 8, 22), ("C", 16, 8), ("D", 8, -8),
             ("E", -8, -8), ("F", -18, 6)]
    for i, (t, dx, dy) in enumerate(pts_b):
        body.append(label(camR, b2[i][0], b2[i][1], 0, t, dx=dx, dy=dy))
        body.append(label(camR, b2[i][0], b2[i][1], S815_H, t + "\u2032", dx=dx, dy=dy - 4))
    # 引线：侧面→FA 面中部、侧棱→A-A′、底面→底面中前、顶点→C
    body.append(leader(camR, (-0.585, -0.34, 0.72), (-1.14, -0.30, 0.86), "侧面", anchor="end", dy=4))
    body.append(leader(camR, (-0.39, -0.675, 0.52), (-1.10, -0.62, 0.38), "侧棱", anchor="end", dy=4))
    body.append(leader(camR, (0.0, -0.30, 0.0), (-1.12, -0.78, 0.0), "底面", anchor="end", dy=18))
    body.append(leader(camR, (0.78, 0.0, 0.0), (1.14, 0.10, 0.0), "顶点", anchor="start", dy=18))
    return wrap(W, H, "".join(body),
                "图 8.1-5 六棱柱 ABCDEF-A′B′C′D′E′F′：标注侧面、侧棱、底面、顶点")


# ------------------------------------------------------------------ 图 8.1-8 棱台
S818_BASE = [(-1.00, -0.50), (0.20, -0.85), (1.05, -0.05), (-0.25, 0.55)]
S818_K, S818_H = 0.55, 0.95


def _frustum(base, k, h):
    """由底面与相似比 k、高 h 得顶面点列，以及原棱锥顶点（侧棱延长交点）。"""
    cx = sum(p[0] for p in base) / len(base)
    cy = sum(p[1] for p in base) / len(base)
    top = [(cx + k * (x - cx), cy + k * (y - cy), h) for (x, y) in base]
    return top, (cx, cy, h / (1.0 - k))


def s818() -> str:
    """图 8.1-8：棱台——左两幅着色体（原棱锥 + 截出的棱台），右为线稿，标注上/下底面与 O。"""
    W, H = 1020, 360
    body = []
    top, o = _frustum(S818_BASE, S818_K, S818_H)
    b2 = [(p[0], p[1]) for p in S818_BASE]

    # 左一：被截的原棱锥（绿色），左二：棱台（绿色）
    cam1 = Cam(100, 300, 100, el=28)
    body.append(solid([(x * 0.92, y * 0.92) for (x, y) in b2], cam1, apex=o,
                      side_colors={0: "#8fb59a", 1: "#6f9977"}, no_hidden=True))
    cam2 = Cam(330, 300, 100, el=28)
    body.append(solid(b2, cam2, top=top, top_fill="#d6e4d5",
                      side_colors={0: "#8fb59a", 1: "#6f9977"}, no_hidden=True))

    # 右：线稿 + 虚线侧棱延长线交于 O
    camR = Cam(800, 288, 118, el=28)
    body.append(solid(b2, camR, top=top, base_fill="#dcdcdc", top_fill="#cfe2f3",
                      hidden_extra=[(o, t) for t in top]))
    body.append(label(camR, *o, "O", dx=0, dy=-14))
    for i, t in enumerate("ABCD"):
        body.append(label(camR, b2[i][0], b2[i][1], 0, t, dx=(-10, 4, 14, 0)[i], dy=(18, 20, 6, -4)[i]))
        body.append(label(camR, *top[i], t + "\u2032",
                          dx=(-14, 6, 18, 2)[i], dy=(-4, -10, -10, -8)[i]))
    # 引线：上底面→A′B′C′D′ 面内、下底面→ABCD 面内
    body.append(leader(camR, (-0.10, -0.30, S818_H), (1.02, -0.10, S818_H), "上底面", anchor="start", dy=6))
    body.append(leader(camR, (0.34, -0.20, 0.0), (1.00, -0.62, 0.0), "下底面", anchor="start", dy=16))
    return wrap(W, H, "".join(body),
                "图 8.1-8 棱台：用平行于棱锥底面的平面截棱锥，截面与底面之间的部分；O 为原棱锥顶点")


# ------------------------------------------------------------------ 图 8.1-9 多面体关系
def s819() -> str:
    """图 8.1-9：多面体的分类关系（集合示意，纯矢量，不带立体投影）。"""
    W, H = 1200, 310
    BLUE, CY, MG, INK2 = "#b9d1ea", "#00a0e9", "#e6007e", "#333333"

    def ell(cx, cy, rx, ry, stroke, fill="none", sw=2.6):
        return ('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="%s" stroke="%s" '
                'stroke-width="%.1f"/>' % (cx, cy, rx, ry, fill, stroke, sw))

    def tx(x, y, s, fs=30, anchor="middle"):
        return ('<text x="%d" y="%d" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, s))

    s = ['<rect x="0" y="0" width="%d" height="%d" fill="#dbe3ec"/>' % (W, H)]
    s.append(tx(32, 48, "多面体", 30, anchor="start"))
    # 左：棱锥 ⊃ 四面体
    s.append(ell(240, 165, 170, 105, INK2, BLUE, 3.0))
    s.append(ell(282, 170, 102, 70, CY))
    s.append(tx(108, 178, "棱锥"))
    s.append(tx(282, 180, "四面体"))
    # 中：棱柱 = 直棱柱 ∪ 平行六面体，交 = 长方体
    s.append(ell(625, 165, 200, 105, INK2, BLUE, 3.0))
    s.append(ell(570, 165, 110, 85, CY))
    s.append(ell(700, 165, 100, 85, CY))
    s.append(ell(632, 165, 38, 50, MG))
    s.append(tx(620, 84, "棱柱"))
    s.append(tx(515, 178, "直棱柱"))
    s.append(tx(738, 152, "平行"))
    s.append(tx(738, 190, "六面体"))
    s.append(tx(632, 176, "长方体", 21))
    # 右：棱台
    s.append(ell(998, 170, 178, 100, INK2, BLUE, 3.0))
    s.append(tx(998, 180, "棱台"))
    return wrap(W, H, "".join(s),
                "图 8.1-9 多面体的分类：棱锥与四面体、棱柱与直棱柱/平行六面体（交为长方体）、棱台")


# ------------------------------------------------------------------ 图 8.1-2 多面体的面/棱/顶点
S812_A = (-1.14, 1.62, 0.0)
S812_B = (-0.38, 0.76, 0.0)
S812_C = (1.10, 1.14, 0.0)
S812_E = (-0.14, 1.17, 1.58)
S812_F = (-0.14, 1.17, -1.44)


def s812() -> str:
    """图 8.1-2：双三棱锥（六面体），标注面（EAB，橙色）、棱（EC）、顶点（C），
    内部虚线为截面 △ABC 与上下顶点连线。"""
    W, H = 300, 329
    cam = Cam(150, 230, 105, el=30)
    P = {k: cam(*v) for k, v in [("A", S812_A), ("B", S812_B), ("C", S812_C),
                                ("E", S812_E), ("F", S812_F)]}

    def seg(p, q, dash=False, w=LW):
        x1, y1 = P[p]
        x2, y2 = P[q]
        return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                'stroke-width="%.1f"%s/>'
                % (x1, y1, x2, y2, INK, w, ' stroke-dasharray="9 7"' if dash else ""))

    s = ['<polygon points="%s" fill="#f6ddc8"/>' % _fmt([P["E"], P["A"], P["B"]])]
    # 被遮挡：截面 △ABC 的 AC 边、上下顶点连线
    s.append('<g stroke="%s" stroke-width="%d" stroke-dasharray="9 7">' % (HID, LW - 0.2))
    for p, q in [("A", "C"), ("E", "F")]:
        x1, y1 = P[p]
        x2, y2 = P[q]
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1, y1, x2, y2))
    s.append("</g>")
    s.append('<g stroke="%s" stroke-width="%d" stroke-linejoin="round">' % (INK, LW))
    for p, q in [("E", "A"), ("E", "B"), ("E", "C"), ("A", "B"), ("B", "C"),
                 ("A", "F"), ("B", "F"), ("C", "F")]:
        x1, y1 = P[p]
        x2, y2 = P[q]
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1, y1, x2, y2))
    s.append("</g>")

    def tx(x, y, t, anchor="middle", fs=21):
        return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    ax, ay = P["A"]
    s.append(tx(ax - 12, ay + 6, "A", "end"))
    bx, by = P["B"]
    s.append(tx(bx - 10, by + 16, "B", "end"))
    cx, cy = P["C"]
    s.append(tx(cx + 10, cy + 8, "C", "start"))
    ex, ey = P["E"]
    s.append(tx(ex, ey - 10, "E"))
    fx, fy = P["F"]
    s.append(tx(fx, fy + 18, "F"))
    # D：截面与轴线在投影上的交点附近（辅助点，不参与几何）
    s.append(tx(152, 140, "D"))
    # 三条标注引线：面 / 棱 / 顶点
    s.append('<g stroke="%s" stroke-width="1.4">' % PINK)
    s.append('<line x1="92" y1="42" x2="114" y2="102"/>')
    s.append('<line x1="252" y1="96" x2="214" y2="114"/>')
    s.append('<line x1="264" y1="182" x2="262" y2="280"/>')
    s.append("</g>")
    s.append(tx(56, 34, "面", "start"))
    s.append(tx(258, 96, "棱", "start"))
    s.append(tx(230, 288, "顶点", "middle"))
    return wrap(W, H, "".join(s),
                "图 8.1-2 多面体的面（橙色三角形）、棱（EC）、顶点（C）")


# ------------------------------------------------------------------ 图 8.1-3 旋转体
def s813() -> str:
    """图 8.1-3：平面曲线 OAA′O′ 绕轴 OO′ 旋转成的旋转体（母线粉、轴蓝、遮挡处虚线）。"""
    W, H = 210, 329
    AXL = 105.0
    T_CY, T_RX, T_RY = 72.0, 78.0, 17.0
    B_CY, B_RX, B_RY = 250.0, 72.0, 16.0
    s = []
    # 轴（蓝虚线，贯穿上下）
    s.append('<line x1="%.1f" y1="8" x2="%.1f" y2="322" stroke="#00a0e9" '
             'stroke-width="2.6" stroke-dasharray="14 9"/>' % (AXL, AXL))
    # 底面：前半实线、后半虚线
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="%.1f"/>'
             % (AXL - B_RX, B_CY, B_RX, B_RY, AXL + B_RX, B_CY, INK, LW))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="%.1f" stroke-dasharray="10 7"/>'
             % (AXL - B_RX, B_CY, B_RX, B_RY, AXL + B_RX, B_CY, INK, LW))
    # 顶面整圆
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
             'stroke-width="%.1f"/>' % (AXL, T_CY, T_RX, T_RY, INK, LW))
    # 右轮廓（实）
    s.append('<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="%.1f"/>'
             % (AXL + T_RX, T_CY, 190, 120, 190, 205, AXL + B_RX, B_CY, INK, LW))
    # 左母线 A′→A（粉实线）
    s.append('<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.4"/>'
             % (AXL - T_RX, T_CY, 22, 120, 22, 205, AXL - B_RX, B_CY, PINK))
    # 母线 A′→O′→B′（粉实线）
    s.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.4"/>' % (AXL - T_RX, T_CY, AXL, T_CY, 152, 60, PINK))
    # B′→B（被遮的旋转母线，粉虚线）
    s.append('<path d="M152,60 C166,120 160,185 145,237" fill="none" stroke="%s" '
             'stroke-width="2.4" stroke-dasharray="10 8"/>' % PINK)

    def tx(x, y, t, anchor="middle", fs=21):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    s.append(tx(8, 62, "A\u2032", "end"))
    s.append(tx(158, 52, "B\u2032", "start"))
    s.append(tx(112, 90, "O\u2032", "start"))
    s.append(tx(24, 272, "A", "end"))
    s.append(tx(140, 234, "B", "start"))
    s.append(tx(112, 272, "O", "start"))
    # "轴" 标注
    s.append('<line x1="58" y1="20" x2="98" y2="20" stroke="%s" stroke-width="1.4"/>' % PINK)
    s.append(tx(12, 27, "轴", "start"))
    return wrap(W, H, "".join(s),
                "图 8.1-3 旋转体：平面曲线 OAA′O′ 绕轴 OO′ 旋转形成的曲面所围成的几何体")


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    figs = [("s81-6.svg", s816()), ("s81-7.svg", s817()), ("s81-5.svg", s815()),
            ("s81-8.svg", s818()), ("s81-9.svg", s819()), ("s81-2.svg", s812()),
            ("s81-3.svg", s813())]
    for name, txt in figs:
        p = IMG / name
        p.write_text(txt, encoding="utf-8")
        print("%-12s %6.1f KB" % (name, p.stat().st_size / 1024.0))


if __name__ == "__main__":
    main()
