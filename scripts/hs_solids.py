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


def wrap(w, h, body, label_text, bg="#fff"):
    """bg=None 时不留底色，用于嵌在有底色容器里的图（如 8.4-11 在「观察」框内）。"""
    base = "" if bg is None else '<rect width="%d" height="%d" fill="%s"/>' % (w, h, bg)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" '
            'aria-label="%s">%s%s</svg>'
            % (w, h, label_text, base, body))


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


# ------------------------------------------------------------------ 图 8.1-10 圆柱
def s8110() -> str:
    """图 8.1-10：圆柱——左为着色体，右为线稿，标注轴/母线/底面/侧面。"""
    W, H = 794, 357
    s = ['<defs><linearGradient id="g10cyl" x1="0" y1="0" x2="1" y2="0">'
         '<stop offset="0" stop-color="#e6f0f8"/><stop offset=".26" stop-color="#a8c6dc"/>'
         '<stop offset=".54" stop-color="#6d95b5"/><stop offset=".8" stop-color="#8fb3cd"/>'
         '<stop offset="1" stop-color="#c2d9e9"/></linearGradient></defs>']

    # 左：着色圆柱
    x0, t0, b0, r0, s0 = 152.0, 82.0, 286.0, 116.0, 30.0
    s.append('<path d="M%.1f,%.1f L%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f L%.1f,%.1f '
             'A%.1f,%.1f 0 0 1 %.1f,%.1f Z" fill="url(#g10cyl)"/>'
             % (x0 - r0, t0, x0 - r0, b0, r0, s0, x0 + r0, b0, x0 + r0, t0, r0, s0, x0 - r0, t0))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#d8e8f4"/>' % (x0, t0, r0, s0))

    # 右：线稿
    x1, t1, b1, r1, s1 = 468.0, 88.0, 282.0, 104.0, 27.0
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#d9e8f4" stroke="%s" '
             'stroke-width="2.2"/>' % (x1, t1, r1, s1, INK))
    # 底面：前半实、后半虚
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2"/>' % (x1 - r1, b1, r1, s1, x1 + r1, b1, INK))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2" stroke-dasharray="9 6"/>' % (x1 - r1, b1, r1, s1, x1 + r1, b1, INK))
    # 左右轮廓
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (x1 - r1, t1, x1 - r1, b1, INK))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (x1 + r1, t1, x1 + r1, b1, INK))

    # 轴（黑虚线，贯穿）
    s.append('<line x1="%.1f" y1="16" x2="%.1f" y2="342" stroke="%s" stroke-width="2.8" '
             'stroke-dasharray="13 9"/>' % (x1, x1, INK))
    # 轴顶端的旋转箭头
    s.append('<path d="M%.1f,26 A26,11 0 0 1 %.1f,26" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (x1 - 26, x1 + 26, PINK))
    s.append('<path d="M%.1f,20 L%.1f,26 L%.1f,32" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (x1 + 26, x1 + 20, x1 + 26, PINK))

    # 顶面半径 A′—O′、底面半径 A—O（青虚线）
    s.append('<g stroke="%s" stroke-width="2.0" stroke-dasharray="9 6" fill="none">' % HID)
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1 - r1, t1, x1, t1))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x1 - r1, b1, x1, b1))
    s.append("</g>")
    # 母线：左 A′—A 在轮廓上、右 B′—B 在面内侧
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.6"/>'
             % (x1 - r1, t1, x1 - r1, b1, PINK))
    bx = x1 + 0.72 * r1
    dy = 0.694 * s1
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.6"/>'
             % (bx, t1 + dy, bx, b1 + dy, PINK))
    # 心点 O′、O
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (x1, t1, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (x1, b1, INK))

    def tx(x, y, t, anchor="middle", fs=30):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    s.append(tx(x1 - r1 - 6, t1 - 8, "A\u2032", "end"))
    s.append(tx(x1 + 6, t1 - 10, "O\u2032", "middle"))
    s.append(tx(bx + 8, t1 + dy - 10, "B\u2032", "start"))
    s.append(tx(x1 - r1 - 6, b1 + 20, "A", "end"))
    s.append(tx(x1 + 8, b1 + 30, "O", "start"))
    s.append(tx(bx + 10, b1 + dy + 22, "B", "start"))
    # 四条引线
    s.append('<g stroke="%s" stroke-width="1.5">' % PINK)
    s.append('<line x1="536" y1="20" x2="498" y2="24"/>')
    s.append('<line x1="352" y1="140" x2="372" y2="136"/>')
    s.append('<line x1="352" y1="212" x2="404" y2="252"/>')
    s.append('<line x1="600" y1="150" x2="576" y2="148"/>')
    s.append("</g>")
    s.append(tx(540, 26, "轴", "start"))
    s.append(tx(348, 146, "母线", "end"))
    s.append(tx(348, 218, "底面", "end"))
    s.append(tx(604, 156, "侧面", "start"))
    return wrap(W, H, "".join(s),
                "图 8.1-10 圆柱 OO′：旋转轴、母线、底面、侧面")


# ------------------------------------------------------------------ 图 8.1-11 圆锥
def s8111() -> str:
    """图 8.1-11：圆锥——左着色，右线稿，标 S/A/B/O 与母线、半径。"""
    W, H = 500, 363
    s = ['<defs><linearGradient id="g11cone" x1="0" y1="0" x2="1" y2="0">'
         '<stop offset="0" stop-color="#eaf8f4"/><stop offset=".24" stop-color="#a5dbd0"/>'
         '<stop offset=".52" stop-color="#4fae9e"/><stop offset=".78" stop-color="#7fcabd"/>'
         '<stop offset="1" stop-color="#cbeee7"/></linearGradient></defs>']
    # 左：着色圆锥
    ax, ay, arx, ary, asx, asy = 92.0, 306.0, 83.0, 26.0, 92.0, 48.0
    s.append('<path d="M%.1f,%.1f L%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f Z" fill="url(#g11cone)"/>'
             % (asx, asy, ax - arx, ay, arx, ary, ax + arx, ay))
    # 右：线稿
    sx, sy, ox, oy, rx, ry = 396.0, 50.0, 394.0, 308.0, 100.0, 30.0
    # 底面：前半实、后半虚
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2"/>' % (ox - rx, oy, rx, ry, ox + rx, oy, INK))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2" stroke-dasharray="9 6"/>' % (ox - rx, oy, rx, ry, ox + rx, oy, INK))
    # 右侧轮廓（顶点到底面右端）
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (sx, sy, ox + rx, oy, INK))
    # 轴
    s.append('<line x1="%.1f" y1="4" x2="%.1f" y2="356" stroke="%s" stroke-width="2.6" '
             'stroke-dasharray="12 8"/>' % (ox, ox, INK))
    # 旋转箭头
    s.append('<path d="M%.1f,14 A26,10 0 0 1 %.1f,14" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (ox - 26, ox + 26, PINK))
    s.append('<path d="M%.1f,8 L%.1f,14 L%.1f,20" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (ox + 26, ox + 20, ox + 26, PINK))
    A = (ox - rx, oy)
    B = (ox + 0.60 * rx, oy + 0.80 * ry)
    # 两条母线
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.6"/>'
             % (sx, sy, A[0], A[1], HID))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.6"/>'
             % (sx, sy, B[0], B[1], PINK))
    # 半径 A—O、O—B
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.0" '
             'stroke-dasharray="8 5"/>' % (A[0], A[1], ox, oy, HID))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.0" '
             'stroke-dasharray="8 5"/>' % (ox, oy, B[0], B[1], PINK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (ox, oy, INK))

    def tx(x, y, t, anchor="middle", fs=30):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    s.append(tx(sx - 6, sy + 4, "S", "end"))
    s.append(tx(A[0] - 6, A[1] + 6, "A", "end"))
    s.append(tx(ox, oy + 26, "O", "middle"))
    s.append(tx(B[0] + 10, B[1] + 18, "B", "start"))
    return wrap(W, H, "".join(s), "图 8.1-11 圆锥 SO：母线、底面、半径")


# ------------------------------------------------------------------ 图 8.1-12 圆台
def _ell_pt(Cx, Cy, RX, RY, ROT, th):
    a = math.radians(ROT)
    return (Cx + RX * math.cos(th) * math.cos(a) - RY * math.sin(th) * math.sin(a),
            Cy + RX * math.cos(th) * math.sin(a) + RY * math.sin(th) * math.cos(a))


def _ell_tangents(Cx, Cy, RX, RY, ROT, V):
    """从外点 V 向旋转椭圆作切线，返回两条切点的参数角。"""
    a = math.radians(ROT)
    ca, sa = math.cos(a), math.sin(a)

    def g(t):
        ct, st = math.cos(t), math.sin(t)
        dx = -RX * st * ca - RY * ct * sa
        dy = -RX * st * sa + RY * ct * ca
        qx, qy = _ell_pt(Cx, Cy, RX, RY, ROT, t)
        return (qx - V[0]) * dy - (qy - V[1]) * dx

    roots, N = [], 1440
    pt, pg = 0.0, g(0.0)
    for i in range(1, N + 1):
        t = 2 * math.pi * i / N
        cg = g(t)
        if pg * cg < 0:
            lo, hi, glo = pt, t, pg
            for _ in range(50):
                mid = (lo + hi) / 2.0
                if glo * g(mid) <= 0:
                    hi = mid
                else:
                    lo, glo = mid, g(mid)
            roots.append((lo + hi) / 2.0)
        pt, pg = t, cg
    return roots


def _cone_d(Cx, Cy, RX, RY, ROT, V, n=40):
    """斜置圆锥的侧影路径：顶点 V + 底面椭圆远侧弧。"""
    ts = _ell_tangents(Cx, Cy, RX, RY, ROT, V)
    if len(ts) < 2:
        ts = [0.0, math.pi]
    t1, t2 = ts[0], ts[1]
    sp = (t2 - t1) % (2 * math.pi)
    c1 = [t1 + sp * i / n for i in range(n + 1)]
    c2 = [t2 + (2 * math.pi - sp) * i / n for i in range(n + 1)]

    def _avg(pth):
        return sum(math.dist(_ell_pt(Cx, Cy, RX, RY, ROT, t), V) for t in pth) / len(pth)

    pth = c1 if _avg(c1) > _avg(c2) else c2
    return "M%.1f,%.1f L" % V + " L".join(
        "%.1f,%.1f" % _ell_pt(Cx, Cy, RX, RY, ROT, t) for t in pth) + " Z"


def s8112() -> str:
    """图 8.1-12：圆台——左为截去的锥体 + 圆台，右为线稿（S、O′、O）。"""
    W, H = 587, 311
    s = ['<defs><linearGradient id="g12t" x1="0" y1="0" x2="1" y2="0">'
         '<stop offset="0" stop-color="#eaf2fa"/><stop offset=".24" stop-color="#a9c8e0"/>'
         '<stop offset=".52" stop-color="#5f8ab0"/><stop offset=".8" stop-color="#8cb0ce"/>'
         '<stop offset="1" stop-color="#cbe0ef"/></linearGradient>',
         '<linearGradient id="g12c" x1="0" y1="1" x2="1" y2="0">'
         '<stop offset="0" stop-color="#cfe2f2"/><stop offset=".32" stop-color="#9dbfd9"/>'
         '<stop offset=".58" stop-color="#5d87ad"/><stop offset=".82" stop-color="#8aafcb"/>'
         '<stop offset="1" stop-color="#c6dcec"/></linearGradient></defs>']
    # ---- 左：圆台 + 上方截去的锥体
    tcx, tcy, rtx, rty = 148.0, 176.0, 100.0, 24.0
    bcx, bcy, rbx, rby = 148.0, 282.0, 140.0, 27.0
    s.append('<path d="M%.1f,%.1f L%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f L%.1f,%.1f '
             'A%.1f,%.1f 0 0 1 %.1f,%.1f Z" fill="url(#g12t)"/>'
             % (tcx - rtx, tcy, bcx - rbx, bcy, rbx, rby, bcx + rbx, bcy,
                tcx + rtx, tcy, rtx, rty, tcx - rtx, tcy))
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#d7e7f4"/>'
             % (tcx, tcy, rtx, rty))
    # 上方截去的倒锥：底面椭圆在左下（近圆视角），顶点在右上
    Cx, Cy, RX, RY, ROT = 92.0, 82.0, 52.0, 34.0, -25.0
    V = (196.0, 32.0)
    s.append('<ellipse cx="%.0f" cy="%.0f" rx="%.0f" ry="%.0f" transform="rotate(%.0f %.0f %.0f)" '
             'fill="#d3e5f3"/>' % (Cx, Cy, RX, RY, ROT, Cx, Cy))
    s.append('<path d="%s" fill="#9dbfd9"/>' % _cone_d(Cx, Cy, RX, RY, ROT, V))
    s.append('<ellipse cx="%.0f" cy="%.0f" rx="%.0f" ry="%.0f" transform="rotate(%.0f %.0f %.0f)" '
             'fill="none" stroke="%s" stroke-width="1.8"/>' % (Cx, Cy, RX, RY, ROT, Cx, Cy, INK))
    # ---- 右：线稿
    S = (470.0, 30.0)
    k = (145.0 - 30.0) / (265.0 - 30.0)
    ocx, ocy_b, orb, orb_y = 470.0, 265.0, 104.0, 29.0
    ory_t, ort, tyy = orb_y * k, orb * k, 145.0
    # 下底面：前实后虚
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2"/>' % (ocx - orb, ocy_b, orb, orb_y, ocx + orb, ocy_b, INK))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2" stroke-dasharray="9 6"/>'
             % (ocx - orb, ocy_b, orb, orb_y, ocx + orb, ocy_b, INK))
    # 上底面：整椭圆（青色）
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="none" stroke="%s" '
             'stroke-width="2.6"/>' % (ocx, tyy, ort, ory_t, HID))
    # 轮廓：上底面两端 → 下底面两端
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (ocx - ort, tyy, ocx - orb, ocy_b, INK))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (ocx + ort, tyy, ocx + orb, ocy_b, INK))
    # S 到上底面两端的虚线（截去的锥面）
    s.append('<g stroke="%s" stroke-width="2.0" stroke-dasharray="8 6">' % INK)
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (S[0], S[1], ocx - ort, tyy))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (S[0], S[1], ocx + ort, tyy))
    s.append("</g>")
    # 轴 O′—O
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.4" '
             'stroke-dasharray="11 7"/>' % (ocx, tyy, ocx, ocy_b, INK))
    # 旋转箭头
    s.append('<path d="M%.1f,12 A22,9 0 0 1 %.1f,12" fill="none" stroke="%s" stroke-width="2.0"/>'
             % (S[0] - 22, S[0] + 22, PINK))
    s.append('<path d="M%.1f,6 L%.1f,12 L%.1f,18" fill="none" stroke="%s" stroke-width="2.0"/>'
             % (S[0] + 22, S[0] + 16, S[0] + 22, PINK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (ocx, tyy, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (ocx, ocy_b, INK))

    def tx(x, y, t, anchor="middle", fs=30):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    s.append(tx(S[0] - 8, S[1] + 4, "S", "end"))
    s.append(tx(ocx - 22, tyy + 6, "O\u2032", "end"))
    s.append(tx(ocx - 14, ocy_b + 8, "O", "end"))
    return wrap(W, H, "".join(s), "图 8.1-12 圆台：由圆锥截得，上底面 O′、下底面 O")


# ------------------------------------------------------------------ 图 8.1-13 球
def s8113() -> str:
    """图 8.1-13：球——左着色球，右线稿（球心 O、半径、直径、赤道虚椭圆）。"""
    W, H = 663, 300
    s = ['<defs><radialGradient id="g13ball" cx=".32" cy=".28" r=".82">'
         '<stop offset="0" stop-color="#ffb3a3"/><stop offset=".35" stop-color="#e0655c"/>'
         '<stop offset=".72" stop-color="#b83a34"/><stop offset="1" stop-color="#8b2722"/>'
         '</radialGradient></defs>']
    # 左：着色球
    s.append('<circle cx="98" cy="152" r="92" fill="url(#g13ball)"/>')
    # 右：线稿球
    Cx, Cy, R = 340.0, 158.0, 110.0
    s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (Cx, Cy, R, INK))
    # 赤道：整条虚线椭圆（左右略微超出圆）
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="34" fill="none" stroke="%s" '
             'stroke-width="2.0" stroke-dasharray="9 6"/>' % (Cx, Cy, R + 4, INK))
    # 竖直轴
    s.append('<line x1="%.1f" y1="6" x2="%.1f" y2="%d" stroke="%s" stroke-width="2.4" '
             'stroke-dasharray="12 8"/>' % (Cx, Cx, H - 2, INK))
    # 旋转箭头
    s.append('<path d="M%.1f,22 A26,11 0 0 1 %.1f,22" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (Cx - 26, Cx + 26, PINK))
    s.append('<path d="M%.1f,15 L%.1f,22 L%.1f,29" fill="none" stroke="%s" stroke-width="2.2"/>'
             % (Cx + 26, Cx + 19, Cx + 26, PINK))
    # 直径（水平粉虚线）
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2" '
             'stroke-dasharray="9 6"/>' % (Cx, Cy, Cx + R, Cy, PINK))
    # 半径（青色实线，指向右上球面）
    rx_ = Cx + R * 0.7071
    ry_ = Cy - R * 0.7071
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (Cx, Cy, rx_, ry_, HID))
    # 另一条半径（左下，青色虚线，与教材对称）
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.0" '
             'stroke-dasharray="8 6"/>' % (Cx, Cy, Cx - R * 0.7071, Cy + R * 0.7071, HID))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (Cx, Cy, INK))

    def tx(x, y, t, anchor="start", fs=26):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="#222">%s</text>' % (x, y, anchor, fs, t))

    # 三条引线 + 词条
    s.append('<g stroke="%s" stroke-width="1.6" fill="none">' % PINK)
    s.append('<line x1="492" y1="48" x2="%.1f" y2="%.1f"/>' % ((Cx + rx_) / 2 + 8, (Cy + ry_) / 2 - 4))
    s.append('<line x1="492" y1="112" x2="%.1f" y2="%.1f"/>' % (Cx + R * 0.68, Cy - 2))
    s.append('<polyline points="492,178 %.1f,208 %.1f,%.1f"/>'
             % (Cx + 84, Cx + 10, Cy + 12))
    s.append("</g>")
    s.append(tx(498, 56, "半径"))
    s.append(tx(498, 118, "直径"))
    s.append(tx(498, 172, "球心"))
    s.append('<text x="%.0f" y="%.0f" text-anchor="end" font-size="26" font-family="SimSun,serif" '
             'fill="#222" stroke="#fff" stroke-width="4" paint-order="stroke">O</text>'
             % (Cx - 12, Cy + 10))
    return wrap(W, H, "".join(s), "图 8.1-13 球：球心 O、半径、直径")


# ------------------------------------------------------------------ 图 8.1-15 组合旋转体
def s8115() -> str:
    """图 8.1-15：左为直角梯形 ABCD（绕轴），右为圆柱上接圆锥的组合体截面。"""
    W, H = 611, 417
    s = []
    DASH = 'stroke-dasharray="16 6 3 6"'

    def tx(x, y, t, anchor="middle", fs=26, fill="#222"):
        return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
                'font-family="SimSun,serif" fill="%s">%s</text>' % (x, y, anchor, fs, fill, t))

    # ---- 左：直角梯形（截面图形）
    ax = 50.0
    s.append('<line x1="%.1f" y1="8" x2="%.1f" y2="400" stroke="%s" stroke-width="2.2" %s/>'
             % (ax, ax, HID, DASH))
    s.append('<polyline points="%.1f,50 %.1f,175 %.1f,322 %.1f,318" fill="none" stroke="%s" '
             'stroke-width="2.4" stroke-linejoin="round"/>' % (ax, 180.0, 180.0, ax, HID))
    s.append(tx(ax - 10, 44, "A", "end"))
    s.append(tx(ax - 10, 330, "B", "end"))
    s.append(tx(192, 182, "D", "start"))
    s.append(tx(192, 330, "C", "start"))

    # ---- 右：组合体
    cx, ty, by, rx, ry = 460.0, 180.0, 330.0, 112.0, 32.0
    # 轴
    s.append('<line x1="%.1f" y1="8" x2="%.1f" y2="400" stroke="%s" stroke-width="2.2" %s/>'
             % (cx, cx, HID, DASH))
    # 顶面椭圆：前半实、后半虚
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2"/>' % (cx - rx, ty, rx, ry, cx + rx, ty, INK))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2" stroke-dasharray="9 6"/>' % (cx - rx, ty, rx, ry, cx + rx, ty, INK))
    # 底面椭圆：前半实、后半虚
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 0 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2"/>' % (cx - rx, by, rx, ry, cx + rx, by, INK))
    s.append('<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.2" stroke-dasharray="9 6"/>' % (cx - rx, by, rx, ry, cx + rx, by, INK))
    # 圆柱左轮廓 + 圆锥左母线（黑）
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (cx - rx, ty, cx - rx, by, INK))
    s.append('<line x1="%.1f" y1="48" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2.2"/>'
             % (cx, cx - rx, ty, INK))
    # 蓝色截面：A→D（锥右母线）、D→C（柱右轮廓）、C→B（底面半径）
    s.append('<polyline points="%.1f,48 %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" '
             'stroke-width="2.4" stroke-linejoin="round"/>'
             % (cx, cx + rx, ty, cx + rx, by, cx, by, HID))
    # 粉色虚线：E—D、B—C
    s.append('<g stroke="%s" stroke-width="2.2" stroke-dasharray="10 7">' % PINK)
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (cx + 8, ty, cx + rx, ty))
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (cx + 8, by, cx + rx, by))
    s.append("</g>")
    # 中心点
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (cx, ty, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (cx, by, INK))
    # 字母
    s.append(tx(cx - 24, 42, "A", "end"))
    s.append(tx(cx + 14, ty - 8, "E", "start"))
    s.append(tx(cx + 14, by + 24, "B", "start"))
    s.append(tx(cx + rx + 10, ty + 6, "D", "start"))
    s.append(tx(cx + rx + 10, by + 6, "C", "start"))
    return wrap(W, H, "".join(s), "图 8.1-15 圆柱与圆锥的组合体及其轴截面 ABCD")


# ------------------------------------------------------------------ 图 8.1-4 长方体
def s814() -> str:
    """图 8.1-4：左为着色长方体，右为线稿 ABCD-A′B′C′D′。"""
    W, H = 1405, 255
    base = [(-1.5, -0.9), (1.5, -0.9), (1.5, 0.9), (-1.5, 0.9)]
    top = [(x, y, 1.9) for x, y in base]
    camL = Cam(210, 194, 78, az=-25, el=18)
    camR = Cam(1090, 194, 78, az=-25, el=18)
    s = [solid(base, camL, top=top, side_colors={0: "#a9c2a2", 1: "#8cab8f"},
               top_fill="#c8dabe", base_fill="#a9c2a2", no_hidden=True),
         solid(base, camR, top=top)]
    for p, t, dx, dy, an in [
            (base[0], "A", -8, 12, "end"), (base[1], "B", 8, 12, "start"),
            (base[2], "C", 8, 6, "start"), (base[3], "D", -6, 8, "end"),
            (top[0], "A\u2032", -8, -4, "end"), (top[1], "B\u2032", 6, -6, "start"),
            (top[2], "C\u2032", 6, -2, "start"), (top[3], "D\u2032", -4, -6, "end")]:
        s.append(label(camR, p[0], p[1], p[2] if len(p) > 2 else 0.0, t, dx, dy, an, fs=28))
    return wrap(W, H, "".join(s), "图 8.1-4 长方体 ABCD-A′B′C′D′")


# ------------------------------------------------------------------ 习题：简单立体 / 平面图
def s81x1() -> str:
    """练习第 1 题：长方体 ABCD-A₁B₁C₁D₁ 的线稿（8 个顶点，隐藏棱青色虚线）。"""
    W, H = 316, 221
    # 316×221 的画布偏矮：cy 下移 + s 收小，让顶面后角 D₁ 的文字（fs 28）不顶出上边
    cam = Cam(158, 180, 60, az=-25, el=18)
    base = [(-1.5, -0.9), (1.5, -0.9), (1.5, 0.9), (-1.5, 0.9)]
    top = [(x, y, 2.0) for x, y in base]
    s = [solid(base, cam, top=top)]
    for p, t, dx, dy, an in [
            (base[0], "A", -10, 12, "end"), (base[1], "B", 10, 12, "start"),
            (base[2], "C", 10, 6, "start"), (base[3], "D", -8, 8, "end"),
            (top[0], "A\u2081", -4, -6, "end"), (top[1], "B\u2081", 6, -8, "start"),
            (top[2], "C\u2081", 6, -2, "start"), (top[3], "D\u2081", -4, -6, "end")]:
        s.append(label(cam, p[0], p[1], p[2] if len(p) > 2 else 0.0, t, dx, dy, an, fs=28))
    return wrap(W, H, "".join(s), "长方体 ABCD-A₁B₁C₁D₁")


def s81x9() -> str:
    """练习第 9 题：平行四边形 ABCD。"""
    W, H = 111, 237
    P = [(28, 64), (24, 206), (88, 184), (92, 40)]
    s = ['<polygon points="%s" fill="none" stroke="#1a9be0" stroke-width="3.4" '
         'stroke-linejoin="round"/>' % " ".join("%d,%d" % p for p in P)]
    for (x, y), t, dx, dy, an in [(P[0], "A", -6, -4, "end"), (P[1], "B", -6, 12, "end"),
                                  (P[2], "C", 2, 12, "start"), (P[3], "D", 2, -6, "middle")]:
        s.append('<text x="%d" y="%d" text-anchor="%s" font-size="30" '
                 'font-family="Times New Roman,serif" font-style="italic" fill="#111">%s</text>'
                 % (x + dx, y + dy, an, t))
    return wrap(W, H, "".join(s), "平行四边形 ABCD")


def s81p4() -> str:
    """练习第 3 题：三角形 ABC。"""
    W, H = 170, 278
    P = [(38, 22), (32, 252), (140, 176)]
    s = ['<polygon points="%s" fill="none" stroke="#1a9be0" stroke-width="3.6" '
         'stroke-linejoin="round"/>' % " ".join("%d,%d" % p for p in P)]
    for (x, y), t, dx, dy, an in [(P[0], "A", -8, 12, "end"), (P[1], "B", -8, 4, "end"),
                                  (P[2], "C", 6, 12, "start")]:
        s.append('<text x="%d" y="%d" text-anchor="%s" font-size="30" '
                 'font-family="Times New Roman,serif" font-style="italic" fill="#111">%s</text>'
                 % (x + dx, y + dy, an, t))
    return wrap(W, H, "".join(s), "三角形 ABC")


def s81x8() -> str:
    """练习第 8 题：长方体 A′B′C′D′-ABCD 被平面截出的四边形 EFGH。

    蓝色斜二测线稿（隐藏棱 A-D、D-D′、D-C 走蓝虚线），截面米色平涂、粉色描边：
    E 在 A′B′ 上、H 在 D′C′ 上、G 在 C′C 上、F 在 B′B 上，其中 H-G 段被盒体挡住走粉虚线。
    顶点核对：A′+C′=(342,115) 与 B′+D′=(341,120) 对齐，是平行四边形。
    """
    W, H = 346, 231
    A, B, C, D = (28, 217), (253, 217), (317, 149), (88, 152)
    A1, B1, C1, D1 = (30, 91), (252, 90), (312, 24), (89, 30)
    E, F, G2, H2 = (177, 97), (250, 162), (310, 96), (240, 31)
    s = [_pg([E, H2, G2, F], SUM_BEI, 0, fill=SUM_BEI)]
    for a, b in ((A, B), (A, A1), (B, B1), (A1, B1), (B, C), (C, C1),
                 (B1, C1), (D1, C1), (A1, D1)):
        s.append(_ln(a, b, LINE_BLUE, 2.6))
    for a, b in ((A, D), (D, D1), (D, C)):
        s.append(_ln(a, b, LINE_BLUE, 2.4, "11 7"))
    for a, b, dsh in ((E, H2, None), (H2, G2, "10 7"), (G2, F, None), (F, E, None)):
        s.append(_ln(a, b, MAG, 3.0, dsh))
    s += [_tx(10, 83, "A\u2032", "middle", 27),
          _tx(266, 102, "B\u2032", "middle", 27),
          _tx(315, 16, "C\u2032", "middle", 27),
          _tx(86, 22, "D\u2032", "middle", 27),
          _tx(6, 226, "A", "middle", 27),
          _tx(268, 228, "B", "middle", 27),
          _tx(330, 156, "C", "middle", 27),
          _tx(64, 158, "D", "middle", 27),
          _tx(172, 85, "E", "middle", 27),
          _tx(230, 186, "F", "middle", 27),
          _tx(330, 100, "G", "middle", 27),
          _tx(247, 20, "H", "middle", 27)]
    return wrap(W, H, "".join(s), "练习第 8 题 长方体被平面截出的四边形 EFGH")


def _ellfill(cx, cy, rx, ry, color):
    """实心椭圆（多边形拟合，配合 _arc 画前后半弧）。"""
    n = 72
    pts = [(cx + rx * math.cos(2 * math.pi * i / n),
            cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return _pg(pts, color, 0, fill=color)


def s81x5() -> str:
    """练习第 5 题：两幅组合体——(1) 圆锥与圆台同底相接，(2) 圆锥立在长方体顶面上。

    两幅的底面椭圆都用米色平涂，前弧黑实线、后弧蓝虚线（后弧被体挡住）。
    (2) 的长方体走斜二测，隐藏棱（左上、顶后、左后竖、底后、左下）全是蓝虚线，
    顶面扁椭圆与底面四边形同色——与原图一致。
    """
    W, H = 432, 271
    s = []
    # ---- (1) 圆锥 + 圆台
    P1, C1, R1, C2, R2 = (95, 3), (85, 115), (82, 20), (83, 185), (40, 11)
    s.append(_ellfill(C1[0], C1[1], R1[0], R1[1], SUM_BEI))
    s.append(_ellfill(C2[0], C2[1], R2[0], R2[1], SUM_BEI))
    s.append(_arc(C1[0], C1[1], R1[0], R1[1], 0, 180, INK, 2.8))
    s.append(_arc(C1[0], C1[1], R1[0], R1[1], 180, 360, LINE_BLUE, 2.6, "10 7"))
    s.append(_arc(C2[0], C2[1], R2[0], R2[1], 0, 180, INK, 2.8))
    s.append(_arc(C2[0], C2[1], R2[0], R2[1], 180, 360, LINE_BLUE, 2.6, "10 7"))
    s.append(_ln(P1, (C1[0] - R1[0], C1[1]), INK, 2.8))
    s.append(_ln(P1, (C1[0] + R1[0], C1[1]), INK, 2.8))
    s.append(_ln((C1[0] - R1[0], C1[1]), (C2[0] - R2[0], C2[1]), INK, 2.8))
    s.append(_ln((C1[0] + R1[0], C1[1]), (C2[0] + R2[0], C2[1]), INK, 2.8))
    # ---- (2) 圆锥 + 长方体
    FX0, FX1, FY0, FY1 = 229, 382, 146, 210      # 前面
    DX, DY = 46, -23                             # 斜二测深度
    BX0, BX1 = FX0 + DX, FX1 + DX
    BY0, BY1 = FY0 + DY, FY1 + DY
    EB = (328, 135, 100, 12)                     # 顶面扁椭圆
    P2 = (329, 31)
    s.append(_pg([(FX0, FY1), (FX1, FY1), (BX1, BY1), (BX0, BY1)], SUM_BEI, 0, fill=SUM_BEI))
    s.append(_ellfill(EB[0], EB[1], EB[2], EB[3], SUM_BEI))
    s.append(_arc(EB[0], EB[1], EB[2], EB[3], 0, 180, INK, 2.8))
    s.append(_arc(EB[0], EB[1], EB[2], EB[3], 180, 360, LINE_BLUE, 2.6, "10 7"))
    for a, b in (((FX0, FY0), (FX1, FY0)), ((FX0, FY0), (FX0, FY1)),
                 ((FX0, FY1), (FX1, FY1)), ((FX1, FY0), (FX1, FY1)),
                 ((FX1, FY0), (BX1, BY0)), ((FX1, FY1), (BX1, BY1)),
                 ((BX1, BY0), (BX1, BY1))):
        s.append(_ln(a, b, INK, 2.8))
    for a, b in (((FX0, FY0), (BX0, BY0)), ((BX0, BY0), (BX1, BY0)),
                 ((BX0, BY0), (BX0, BY1)), ((BX0, BY1), (BX1, BY1)),
                 ((FX0, FY1), (BX0, BY1))):
        s.append(_ln(a, b, LINE_BLUE, 2.6, "10 7"))
    s.append(_ln(P2, (228, 145), INK, 2.8))
    s.append(_ln(P2, (424, 124), INK, 2.8))
    s.append(_ln(P2, (330, 147), INK, 2.8))
    s.append(_ln(P2, (272, 125), LINE_BLUE, 2.6, "10 7"))
    s += [_tx(85, 255, "(1)", "middle", 29),
          _tx(328, 255, "(2)", "middle", 29)]
    return wrap(W, H, "".join(s), "练习第 5 题 圆锥与圆台、圆锥与长方体")


def s81x4() -> str:
    """练习第 4 题：三幅台体——(1)(2) 四棱台、(3) 圆台，上底面洋红、蓝虚线补出被截去的锥体。

    (1) 的「还原顶点」在画布上方（y<0），四根蓝虚线由蓝通道逐行扫描定出来
    （A′→(64,0)、D′→(54,0) 竖直、B′→(96,0)、C′→(81,0)），照原样画到画布上沿；
    (2) 的四根虚线共点于 (320,7)，是严格的棱锥顶点。
    (3) 的圆台被原裁图从右侧切断，右边一律画到画布外，由 viewBox 自然裁剪。
    """
    W, H = 575, 287
    DK = "10 7"  # 蓝虚线节距（与原图一致）
    s = []
    # ---------- (1) 四棱台：上底面 a1b1c1d1 为粉色平行四边形
    A1, B1, C1, D1 = (5, 226), (123, 225), (171, 179), (54, 179)
    a1, b1, c1, d1 = (28, 141), (114, 141), (140, 120), (53, 120)
    s.append(_pg([a1, b1, c1, d1], PINK_FILL, 0, fill=PINK_FILL))
    for p, q in ((A1, a1), (B1, b1), (C1, c1), (A1, B1), (B1, C1)):
        s.append(_ln(p, q, INK, 2.6))
    for p, q in ((C1, D1), (D1, A1), (d1, D1)):
        s.append(_ln(p, q, LINE_BLUE, 2.4, DK))
    for p, q in ((a1, (64, 0)), (d1, (54, 0)), (b1, (97, 0)), (c1, (81, 0))):
        s.append(_ln(p, q, LINE_BLUE, 2.4, DK))
    s.append(_pg([a1, b1, c1, d1], MAG, 3.2))
    # ---------- (2) 更高的四棱台
    A2, B2, C2, D2 = (238, 226), (366, 225), (418, 176), (290, 176)
    a2, b2, c2, d2 = (280, 120), (344, 130), (367, 93), (304, 81)
    PK = (320, 7)
    s.append(_pg([a2, b2, c2, d2], PINK_FILL, 0, fill=PINK_FILL))
    for p, q in ((A2, a2), (B2, b2), (C2, c2), (A2, B2), (B2, C2)):
        s.append(_ln(p, q, INK, 2.6))
    for p, q in ((C2, D2), (D2, A2), (d2, D2)):
        s.append(_ln(p, q, LINE_BLUE, 2.4, DK))
    for p in (a2, b2, c2, d2):
        s.append(_ln(p, PK, LINE_BLUE, 2.4, DK))
    s.append(_pg([a2, b2, c2, d2], MAG, 3.2))
    # ---------- (3) 圆台（原裁图把右侧切断，超出画布的部分交给 viewBox 裁）
    # 下底：黑实测（483,186）→（550,223）→ 右侧 → 上端蓝虚线弧，拟合出 c=(550,186) rx67 ry37
    BC, BR = (550, 186), (67, 37)
    s.append(_arc(BC[0], BC[1], BR[0], BR[1], 180, 360, LINE_BLUE, 2.4, DK))
    s.append(_arc(BC[0], BC[1], BR[0], BR[1], 0, 180, INK, 2.6))
    s.append(_ln((530, 71), (483, 186), INK, 2.6))
    # 上底：斜置椭圆，中心/半轴/倾角由洋红描边 26 点最小二乘拟合（c=(560,83)、32×18、+28°）
    s.append('<g transform="rotate(28 560 83)">')
    s.append(_ellfill(560, 83, 32, 18, PINK_FILL))
    s.append(_arc(560, 83, 32, 18, 0, 360, MAG, 3.0))
    s.append("</g>")
    # 还原圆锥的两条虚线母线，向上汇于画布外
    s.append(_ln((531, 66), (560, 0), LINE_BLUE, 2.4, DK))
    s.append(_ln((578, 58), (554, 0), LINE_BLUE, 2.4, DK))
    s += [_tx(90, 281, "(1)", "middle", 29, False),
          _tx(325, 281, "(2)", "middle", 29, False),
          _tx(562, 281, "(3)", "middle", 29, False)]
    return wrap(W, H, "".join(s), "练习第 4 题 四棱台、四棱台与圆台")


def s81x2() -> str:
    """练习第 2 题：七个小几何体，问「哪些是棱柱」。

    七格各自量出可见线框照抄，不按 3D 一致性去「修正」——原书这几格本就画得松
    （例如 (2) 三根竖棱长 157/85/143、(6) 上下底面并不相似），改成严格模型反而
    会偏离书上图形，而本题恰恰靠外观判断。逐格判类见 D-542。
    """
    W, H = 929, 629
    DK = "12 11"
    LWX = 3.0
    s = []

    def edges(pairs, color=INK, lw=LWX, dash=None):
        for p, q in pairs:
            s.append(_ln(p, q, color, lw, dash))

    # (1) 三棱柱：矩形面 V1V2V4V5 朝前，左端三角面 V1V5H 全隐，右端三角面 V2V4V3 可见
    V1, V2, V3, V4, V5, H1 = (124, 84), (274, 85), (287, 140), (219, 185), (67, 186), (139, 139)
    edges([(V1, V2), (V2, V3), (V3, V4), (V4, V5), (V5, V1), (V2, V4)])
    edges([(V1, H1), (H1, V5), (H1, V3)], LINE_BLUE, LWX, DK)
    # (2) 三棱柱（竖放）：上三角面 ABC、下三角面 FEG，下底 FE 在后被挡
    A2, B2, C2 = (392, 2), (536, 72), (424, 69)
    E2, F2, G2 = (536, 157), (392, 157), (424, 213)
    edges([(A2, B2), (B2, C2), (C2, A2), (A2, F2), (B2, E2), (C2, G2),
           (F2, G2), (G2, E2)])
    edges([(F2, E2)], LINE_BLUE, LWX, DK)
    # (3) 长方体
    A3, B3, C3, D3 = (656, 76), (746, 76), (796, 24), (706, 24)
    a3, b3, c3, d3 = (656, 220), (746, 220), (796, 172), (706, 172)
    edges([(A3, B3), (B3, C3), (C3, D3), (D3, A3), (A3, a3), (B3, b3),
           (a3, b3), (b3, c3), (c3, C3)])
    edges([(D3, d3), (d3, c3), (d3, a3)], LINE_BLUE, LWX, DK)
    # (4) 圆柱：上下底同径椭圆 c(54,392)/(54,540)，rx49.5 ry27.5（按黑线实测）
    s.append(_arc(54, 392, 49.5, 27.5, 0, 360, INK, LWX))
    edges([((4.5, 392), (4.5, 540)), ((103.5, 392), (103.5, 540))])
    s.append(_arc(54, 540, 49.5, 27.5, 0, 180, INK, LWX))
    s.append(_arc(54, 540, 49.5, 27.5, 180, 360, LINE_BLUE, LWX, DK))
    # (5) 六棱柱：正面六边形（上平、两肩斜、两竖、下平），背面只露两根竖棱与两根底棱
    P1, P2, P3 = (266, 317), (303, 317), (355, 369)
    P4, P5, P6 = (355, 550), (213, 550), (213, 369)
    edges([(P1, P2), (P2, P3), (P3, P4), (P4, P5), (P5, P6), (P6, P1)])
    edges([((267, 317), (267, 497)), ((302, 317), (302, 497)),
           ((267, 497), (213, 550)), ((302, 497), (355, 550))], LINE_BLUE, LWX, DK)
    # (6) 四棱台：上底四面可见，下底的后顶点 H 藏在内侧
    T1, T2, T3, T4 = (522, 366), (590, 370), (569, 412), (501, 409)
    B1, B2, B3, H2 = (455, 547), (618, 547), (685, 465), (525, 466)
    edges([(T1, T2), (T2, T3), (T3, T4), (T4, T1), (T1, B1), (T2, B3),
           (T3, B2), (B1, B2), (B2, B3)])
    edges([(T1, H2), (H2, B3), (H2, B1)], LINE_BLUE, LWX, DK)
    # (7) 三棱锥
    S7, A7, B7, C7 = (833, 345), (763, 515), (902, 513), (923, 440)
    edges([(S7, A7), (S7, B7), (S7, C7), (A7, B7), (B7, C7)])
    edges([(A7, C7)], LINE_BLUE, LWX, DK)

    s += [_tx(165, 280, "(1)", "middle", 31, False),
          _tx(464, 280, "(2)", "middle", 31, False),
          _tx(731, 280, "(3)", "middle", 31, False),
          _tx(58, 624, "(4)", "middle", 31, False),
          _tx(294, 624, "(5)", "middle", 31, False),
          _tx(561, 624, "(6)", "middle", 31, False),
          _tx(828, 624, "(7)", "middle", 31, False)]
    return wrap(W, H, "".join(s), "练习第 2 题 七个小几何体")


GREEN_X7 = "#83bbaf"  # 8.1 练习第 7 题：着色面青绿平涂（原图实测 131,187,175）


def s81x7() -> str:
    """练习第 7 题：一个展开图 + 四个着色的长方体（A/B/C/D）。

    左边展开图按实测网格照抄：竖列 x 78..254 / y 52..348，左右两片 y 126..200，
    格间折痕走虚线（原图 6 亮 6 暗），切口走实线；中格、左右两片与最下格着色。
    右边四个箱体是同一套斜二测画法（前脸两条竖边 + 顶面 + 右侧面），逐箱量出
    P1/P2、高 h 与纵深向量 off，差别只在着色面——A 只侧面、B 只顶面、
    C 三面全着、D 顶面加前脸。着色面就是选项信息，必须按原图逐面核对（见 D-543）。
    """
    W, H = 1019, 452
    LWX = 2.6
    DK7 = "6 6"
    s = []

    def edges(pairs, color=INK, lw=LWX, dash=None):
        for p, q in pairs:
            s.append(_ln(p, q, color, lw, dash))

    def box(P1, P2, h, off, green):
        """斜二测箱体：P1/P2 为前脸左上/右上，h 前脸高，off 纵深向量。"""
        x1, y1 = P1
        x2, y2 = P2
        P3, P4 = (x2, y2 + h), (x1, y1 + h)
        dx, dy = off
        Q1, Q2 = (x1 + dx, y1 + dy), (x2 + dx, y2 + dy)
        Q3, Q4 = (x2 + dx, y2 + dy + h), (x1 + dx, y1 + dy + h)
        faces = {"top": [P1, P2, Q2, Q1], "front": [P1, P2, P3, P4],
                 "side": [P2, Q2, Q3, P3]}
        for k in green:
            s.append(_pg(faces[k], "none", 0, GREEN_X7))
        edges([(P4, P1), (P1, Q1), (Q1, Q2), (Q2, Q3), (Q3, P3), (P3, P4),
               (P2, Q2), (P2, P3)])

    # ---- 左：展开图
    s.append(_pg([(78, 126), (254, 126), (254, 200), (78, 200)], "none", 0, GREEN_X7))
    s.append(_pg([(78, 275), (254, 275), (254, 348), (78, 348)], "none", 0, GREEN_X7))
    s.append(_pg([(4, 126), (78, 126), (78, 200), (4, 200)], "none", 0, GREEN_X7))
    s.append(_pg([(254, 126), (328, 126), (328, 200), (254, 200)], "none", 0, GREEN_X7))
    edges([((78, 52), (254, 52)), ((254, 52), (254, 126)), ((254, 200), (254, 275)),
           ((254, 275), (254, 348)), ((254, 348), (78, 348)), ((78, 348), (78, 275)),
           ((78, 275), (78, 200)), ((78, 200), (78, 126)), ((78, 126), (78, 52))])
    edges([((4, 126), (4, 200)), ((4, 200), (78, 200)),
           ((254, 200), (328, 200)), ((328, 200), (328, 126)), ((328, 126), (254, 126))])
    edges([((78, 126), (254, 126)), ((78, 200), (254, 200)), ((78, 275), (254, 275))],
          INK, LWX, DK7)

    # ---- 右：四个长方体（着色面组合不同）
    box((450, 113), (524, 145), 72, (149, -65), ("side",))
    box((770, 69), (844, 98), 74, (148.5, -64), ("top",))
    box((471, 332), (546, 362), 71, (148, -62), ("top", "front", "side"))
    box((791, 313), (865, 345), 72, (151, -64), ("top", "front"))

    s += [_tx(626, 216, "(A)", "middle", 29, False),
          _tx(945, 217, "(B)", "middle", 29, False),
          _tx(622, 443, "(C)", "middle", 29, False),
          _tx(963, 436, "(D)", "middle", 29, False)]
    return wrap(W, H, "".join(s), "练习第 7 题 展开图与四个长方体")


# ================================================================== 8.2 立体图形的直观图
BLUE = "#2aa8e0"      # 教材里的青色坐标轴 / 母线
LINE_BLUE = "#1a9be0"  # 8.1 练习线稿的蓝色（含隐藏棱虚线）
SUM_BEI = "#efe0ca"    # 8.1 练习第 5/8 题：截面米色平涂
PINK_FILL = "#fad5e6"  # 8.1 练习第 4 题：上底面浅粉平涂


def _ln(a, b, color=INK, lw=LW, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
            % (a[0], a[1], b[0], b[1], color, lw, d))


def _pg(pts, color=INK, lw=LW, fill="none", dash=None, close=True):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    tag = "polygon" if close else "polyline"
    return ('<%s points="%s" fill="%s" stroke="%s" stroke-width="%.1f"%s '
            'stroke-linejoin="round"/>' % (tag, _fmt(pts), fill, color, lw, d))


def _tx(x, y, t, anchor="middle", fs=30, italic=True, font="Times New Roman,serif"):
    return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" font-family="%s"%s '
            'fill="#111"%s>%s</text>'
            % (x, y, anchor, fs, font, ' font-style="italic"' if italic else "",
               ' stroke="#fff" stroke-width="3" paint-order="stroke"', t))


def _arc(cx, cy, rx, ry, a0, a1, color=INK, lw=LW, dash=None):
    """椭圆弧折线拟合（A 命令在两点接近长轴直径时会退化成直线，见 D-523）。"""
    n = 48
    pts = []
    for i in range(n + 1):
        th = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(th), cy + ry * math.sin(th)))
    return _pg(pts, color, lw, dash=dash, close=False)


def _arr(x, y, ang, color=INK, size=12.0):
    """指向 ang 度的实心小三角箭头（ang 为屏幕角度，0=右、90=下）。"""
    a = math.radians(ang)
    p2 = (x - size * math.cos(a - 0.36), y - size * math.sin(a - 0.36))
    p3 = (x - size * math.cos(a + 0.36), y - size * math.sin(a + 0.36))
    return '<polygon points="%s" fill="%s"/>' % (_fmt([(x, y), p2, p3]), color)


def s823() -> str:
    """图 8.2-3：正方形 ABCD 与它的斜二测直观图 A′B′C′D′。

    画布比原 PNG 高 33px（203→236）：原裁图里 D/C 的字母是压在边框上的，
    fs=30 的斜体字放进 203 高会顶出画布，所以上下各留出字身。
    """
    W, H = 656, 236
    s = []
    sq = [(30, 210), (210, 210), (210, 30), (30, 30)]
    s.append(_pg(sq))
    # 斜二测：横不变 180，纵向减半 → 45° 斜边 90、水平投影 64
    dst = [(375, 208), (555, 208), (619, 144), (439, 144)]
    s.append(_pg(dst))
    for (x, y), t, dx, dy, an in [
            (sq[0], "A", -12, 12, "end"), (sq[1], "B", 8, 12, "start"),
            (sq[2], "C", 8, 12, "start"), (sq[3], "D", -12, 12, "end"),
            (dst[0], "A\u2032", -4, 26, "end"), (dst[1], "B\u2032", 4, 26, "start"),
            (dst[2], "C\u2032", 6, -2, "start"), (dst[3], "D\u2032", -2, -8, "end")]:
        s.append(_tx(x + dx, y + dy, t, an))
    return wrap(W, H, "".join(s), "图 8.2-3 正方形 ABCD 与它的斜二测直观图 A′B′C′D′")


def _cyl(x, t, b, rx, ry, s, lw=LW, dash_back=True):
    """水平放置圆柱的线稿：顶椭圆整圈、底前半实后半虚、两条轮廓母线。"""
    out = [_arc(x, t, rx, ry, 0, 360, INK, lw),
           _arc(x, b, rx, ry, 0, 180, INK, lw)]
    if dash_back:
        out.append(_arc(x, b, rx, ry, 180, 360, INK, lw, "9 7"))
    out.append(_ln((x - rx, t), (x - rx, b), INK, lw))
    out.append(_ln((x + rx, t), (x + rx, b), INK, lw))
    return "".join(out)


def s827() -> str:
    """图 8.2-7：圆柱的直观图——左图带 x′/x/z 三轴与 A′O′B′、AOB，右图为成品。"""
    W, H = 589, 353
    s = []
    # 左：带轴
    lx, lrx, lry, lty, lby = 139.0, 71.0, 17.0, 66.0, 292.0
    s.append(_cyl(lx, lty, lby, lrx, lry, s=0))
    # x′ 轴过顶面中心、x 轴过底面中心、z 轴即旋转轴
    s.append(_ln((10, lty), (296, lty), BLUE, 2.4))
    s.append(_arr(300, lty, 0, BLUE))
    s.append(_ln((10, lby), (302, lby), BLUE, 2.4))
    s.append(_arr(306, lby, 0, BLUE))
    s.append(_ln((lx, 10), (lx, 344), PINK, 2.4))
    s.append(_arr(lx, 8, -90, PINK))
    s.append(_tx(320, lty + 30, "x\u2032", "middle"))
    s.append(_tx(326, lby + 30, "x", "middle"))
    s.append(_tx(lx - 12, 26, "z", "end"))
    # 顶面直径 A′B′、底面直径 AB（青虚线）
    s.append(_ln((lx - lrx, lty), (lx + lrx, lty), BLUE, 2.0, "8 6"))
    s.append(_ln((lx - lrx, lby), (lx + lrx, lby), BLUE, 2.0, "8 6"))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (lx, lty, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (lx, lby, INK))
    s.append(_tx(lx - lrx - 8, lty + 26, "A\u2032", "end"))
    s.append(_tx(lx + 8, lty - 10, "O\u2032", "start"))
    s.append(_tx(lx + lrx + 8, lty + 26, "B\u2032", "start"))
    s.append(_tx(lx - lrx - 8, lby + 22, "A", "end"))
    s.append(_tx(lx + 8, lby + 24, "O", "start"))
    s.append(_tx(lx + lrx + 8, lby + 22, "B", "start"))
    # 右：成品
    rx2, rx3 = 508.5, 75.5
    ry2, t2, b2 = 17.0, 81.0, 321.0
    s.append(_cyl(rx2, t2, b2, rx3, ry2, s=0))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (rx2, t2, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (rx2, b2, INK))
    s.append(_tx(rx2 + 10, t2 + 4, "O\u2032", "start"))
    s.append(_tx(rx2 + 10, b2 + 4, "O", "start"))
    return wrap(W, H, "".join(s), "图 8.2-7 圆柱的直观图（斜二测画法）")


def s828() -> str:
    """图 8.2-8：圆锥的直观图 SO（母线青色、轴粉色虚线）。"""
    W, H = 231, 232
    s = []
    sx, sy = 116.0, 34.0
    ox, oy, rx, ry = 116.0, 200.0, 110.0, 29.0
    s.append(_ln((sx, sy), (ox - rx, oy), BLUE, 2.6))
    s.append(_ln((sx, sy), (ox + rx, oy), BLUE, 2.6))
    s.append(_arc(ox, oy, rx, ry, 0, 180, INK, LW))
    s.append(_arc(ox, oy, rx, ry, 180, 360, INK, LW, "9 7"))
    s.append(_ln((sx, sy), (ox, oy), PINK, 2.4, "10 7"))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (ox, oy, INK))
    s.append(_tx(sx, sy - 8, "S"))
    s.append(_tx(ox, oy + 26, "O"))
    return wrap(W, H, "".join(s), "图 8.2-8 圆锥的直观图 SO")


def s829() -> str:
    """图 8.2-9：球的直观图——左只画赤道椭圆，右加一条经线椭圆。"""
    W, H = 520, 229
    s = []
    for cx, attr in ((116.0, "O\u2032"), (404.0, "O")):
        cy, r = 115.0, 112.0
        s.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" '
                 'stroke-width="%.1f"/>' % (cx, cy, r, INK, LW))
        s.append(_arc(cx, cy, r, 30.0, 0, 360, BLUE, 2.4, "10 8"))
        s.append(_tx(cx - 8, cy + 8, attr, "end"))
    # 右球的经线（粉色虚线竖椭圆）
    s.append(_arc(404.0, 115.0, 52.0, 112.0, 0, 360, PINK, 2.2, "9 7"))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (404.0, 115.0, INK))
    return wrap(W, H, "".join(s), "图 8.2-9 球的直观图：赤道椭圆与经线椭圆")


def s82x7() -> str:
    """习题 8.2 第 7 题：球在圆锥上，三视图（正视图=圆+倒三角，俯视图=同心圆）。"""
    W, H = 373, 466
    s = []
    for cx in (76.0, 296.0):
        s.append('<circle cx="%.1f" cy="36" r="33" fill="none" stroke="%s" stroke-width="2.6"/>'
                 % (cx, BLUE))
        s.append(_pg([(cx - 68, 70), (cx + 68, 70), (cx, 216)]))
        s.append(_tx(cx, 246, "正视图" if cx < 100 else "侧视图",
                     font="SimSun,宋体,serif", italic=False))
    s.append('<circle cx="75" cy="352" r="72" fill="none" stroke="%s" stroke-width="%.1f"/>'
             % (INK, LW))
    s.append('<circle cx="75" cy="352" r="33" fill="none" stroke="%s" stroke-width="2.6"/>' % BLUE)
    s.append(_tx(75, 452, "俯视图", font="SimSun,宋体,serif", italic=False))
    return wrap(W, H, "".join(s), "习题 8.2 第 7 题 几何体的三视图")


def s826() -> str:
    """图 8.2-6：左为斜二测坐标系下画底面正方形 ABCD，右为长方体的直观图。"""
    W, H = 892, 311
    s = []
    # ── 左：坐标系 + 底面 ABCD 与四条侧棱起笔
    ox, oy = 52.0, 272.0
    s.append(_ln((ox, oy), (ox, 12), PINK, 2.6))
    s.append(_arr(ox, 8, -90, PINK))
    s.append(_ln((ox, oy), (392, oy), PINK, 2.6))
    s.append(_arr(396, oy, 0, PINK))
    s.append(_ln((ox, oy), (192, 150), PINK, 2.6))
    s.append(_arr(196, 146, -40, PINK))
    s.append(_tx(ox - 14, 26, "z", "end"))
    s.append(_tx(388, oy + 34, "x"))
    s.append(_tx(176, 138, "y"))
    A = (ox, oy)
    B = (ox + 256, oy)
    D = (ox + 64, oy - 62)
    C = (ox + 320, oy - 62)
    s.append(_pg([A, B, C, D]))
    # 四条向上的侧棱（画法示意，length 取原图比例）
    for p, t, dy in ((A, "A\u2032", 148), (D, "D\u2032", 146), (B, "B\u2032", 146), (C, "C\u2032", 146)):
        s.append(_ln((p[0], p[1]), (p[0], p[1] - dy)))
    s.append(_tx(ox - 14, oy - 140, "A\u2032", "end"))
    s.append(_tx(D[0] - 4, D[1] - 152, "D\u2032", "end"))
    s.append(_tx(B[0] - 12, B[1] - 160, "B\u2032", "end"))
    s.append(_tx(C[0] + 10, C[1] - 152, "C\u2032", "start"))
    s.append(_tx(A[0] + 10, A[1] + 34, "O(A)", "start"))
    s.append(_tx(D[0] - 10, D[1] + 10, "D", "end"))
    s.append(_tx(B[0] + 4, B[1] + 30, "B", "start"))
    s.append(_tx(C[0] + 10, C[1] + 15, "C", "start"))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (ox, oy - 152, INK))

    # ── 右：长方体 ABCD-A′B′C′D′（虚棱青色）
    a = (540.0, 287.0)
    b = (793.0, 287.0)
    dx, dy = 50.0, -78.0
    up = 144.0
    A1 = (a[0], a[1] - up)
    B1 = (b[0], b[1] - up)
    D1 = (a[0] + dx, a[1] + dy)
    C1 = (b[0] + dx, b[1] + dy)
    Dt = (D1[0], D1[1] - up)
    Ct = (C1[0], C1[1] - up)
    # 遮挡棱：A—D、D—D′、D—C
    s.append(_pg([a, D1], HID, 3.2, dash="9 7", close=False))
    s.append(_pg([D1, Dt], HID, 3.2, dash="9 7", close=False))
    s.append(_pg([D1, C1], HID, 3.2, dash="9 7", close=False))
    # 可见棱
    for u, v in ((a, b), (b, B1), (B1, A1), (A1, a), (A1, Dt), (Dt, Ct),
                 (Ct, C1), (C1, b), (B1, Ct), (Ct, Dt)):
        s.append(_ln(u, v, INK, 3.0))
    s.append(_tx(a[0] - 14, a[1] + 26, "A", "end"))
    s.append(_tx(b[0] + 10, b[1] + 26, "B", "start"))
    s.append(_tx(A1[0] - 14, A1[1] + 6, "A\u2032", "end"))
    s.append(_tx(B1[0] + 12, B1[1] + 6, "B\u2032", "start"))
    s.append(_tx(Dt[0] - 2, Dt[1] - 12, "D\u2032", "middle"))
    s.append(_tx(Ct[0] + 10, Ct[1] - 8, "C\u2032", "start"))
    s.append(_tx(D1[0] - 4, D1[1] + 6, "D", "end"))
    s.append(_tx(C1[0] + 10, C1[1] + 14, "C", "start"))
    return wrap(W, H, "".join(s),
                "图 8.2-6 斜二测画法：底面正方形 ABCD 与长方体 ABCD-A′B′C′D′ 的直观图")


def s8210() -> str:
    """图 8.2-10：左为圆在 x′/x 轴上的直观图（两个椭圆）与 z 轴上的 P，
    右为圆锥 SO 被平行于底面的平面截去上部后的圆台。"""
    W, H = 742, 414
    s = []
    # ── 左
    ox = 180.0
    s.append(_ln((ox, 8), (ox, 400), PINK, 2.4))
    s.append(_arr(ox, 6, -90, PINK))
    s.append(_tx(ox - 14, 24, "z", "end"))
    for cy, rx, ry, tlab in ((155.0, 115.0, 33.0, "x\u2032"), (300.0, 122.0, 35.0, "x")):
        s.append(_arc(ox, cy, rx, ry, 0, 360, INK, LW))
        s.append(_ln((8, cy), (368, cy), BLUE, 2.2))
        s.append(_arr(372, cy, 0, BLUE))
        s.append(_tx(358, cy + 30, tlab, "middle"))
    s.append('<circle cx="%.1f" cy="58" r="3.8" fill="%s"/>' % (150.0, INK))
    s.append(_tx(166, 66, "P", "start"))
    s.append(_tx(ox - 92, 182, "A\u2032", "end"))
    s.append(_tx(ox + 96, 182, "B\u2032", "start"))
    s.append(_tx(ox - 10, 168, "O\u2032", "end"))
    s.append(_tx(ox - 100, 330, "A", "end"))
    s.append(_tx(ox + 104, 330, "B", "start"))
    s.append(_tx(ox - 10, 322, "O", "end"))

    # ── 右：圆台（上底 rx 105 / 下底 rx 110，顶点 P 在 600,32）
    px, py = 600.0, 34.0
    uty, uby = 185.0, 320.0
    urx, ury = 105.0, 30.0
    brx, bry = 110.0, 32.0
    s.append(_ln((px, py), (px - urx, uty), INK, 2.4))
    s.append(_ln((px, py), (px + urx, uty), INK, 2.4))
    s.append(_arc(px, uty, urx, ury, 0, 180, INK, LW))          # 上底前半（可见）
    s.append(_arc(px, uty, urx, ury, 180, 360, BLUE, 2.2))      # 上底后半（在锥内，青色）
    s.append(_arc(px, uby, brx, bry, 0, 180, INK, LW))
    s.append(_arc(px, uby, brx, bry, 180, 360, BLUE, 2.2, "9 7"))
    s.append(_ln((px - urx, uty), (px - brx, uby), INK, 2.4))
    s.append(_ln((px + urx, uty), (px + brx, uby), INK, 2.4))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (px, uty, INK))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (px, uby, INK))
    s.append(_tx(px, py - 12, "P"))
    s.append(_tx(px - urx - 12, uty + 6, "A\u2032", "end"))
    s.append(_tx(px + urx + 12, uty + 6, "B\u2032", "start"))
    s.append(_tx(px + 10, uty + 14, "O\u2032", "start"))
    s.append(_tx(px - brx - 12, uby + 8, "A", "end"))
    s.append(_tx(px + brx + 12, uby + 8, "B", "start"))
    s.append(_tx(px + 10, uby + 20, "O", "start"))
    return wrap(W, H, "".join(s),
                "图 8.2-10 圆的直观图（x′/x 轴上的两个椭圆）与圆台的直观图")


def s822() -> str:
    """图 8.2-2：平行投影示意——青色窗户投到地面上的灰色影区。"""
    W, H = 389, 220
    s = []
    s.append(_pg([(95, 128), (384, 128), (333, 214), (44, 214)], INK, 2.0, "#f0e0ca"))
    s.append(_pg([(168, 152), (296, 152), (272, 198), (144, 198)], "none", 0.0, "#a7a9ab"))
    s.append(_pg([(186, 10), (314, 10), (309, 74), (181, 74)], PINK, 2.2, "#aae0f9"))
    for a, b in (((186, 12), (145, 196)), ((182, 72), (168, 150)),
                 ((308, 72), (295, 150)), ((313, 12), (271, 196))):
        s.append(_ln(a, b, PINK, 2.4))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        s.append(_arr(b[0], b[1], ang, PINK, 11.0))
    return wrap(W, H, "".join(s), "图 8.2-2 平行投影：窗户在地面上的投影")


def s825() -> str:
    """图 8.2-5：水平放置的圆画成不同位置、不同大小的椭圆（蓝底八枚）。"""
    W, H = 383, 279
    s = ['<rect x="4" y="3" width="375" height="276" fill="#aae0f9" stroke="%s" '
         'stroke-width="2"/>' % INK]
    for cx, cy, rx, ry in ((81.5, 92.0, 45.5, 63.0), (178.0, 81.0, 27.0, 50.0),
                           (249.0, 68.0, 19.0, 37.0), (304.0, 52.5, 13.0, 21.5),
                           (74.0, 222.5, 13.0, 21.5), (127.0, 218.0, 19.0, 37.0),
                           (194.5, 211.0, 27.5, 50.0), (279.5, 195.0, 45.5, 63.0)):
        s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#fff" '
                 'stroke="%s" stroke-width="2.4"/>' % (cx, cy, rx, ry, PINK))
    return wrap(W, H, "".join(s), "图 8.2-5 水平放置的圆的直观图")


def _obl(p, cx, cy, k=1.0):
    """斜二测：屏幕增量 (dx,dy) → (dx − dy/2·√2/2, dy/2·√2/2)，再把中心挪到 (cx,cy)。

    纵向减半 = 数学 y 分量乘 0.5，方向转 45°，故两轴系数都是 0.5·sin45°≈0.3536。
    """
    dx, dy = p[0] - cx, p[1] - cy
    f = 0.35355339059 * k
    return (cx + dx - f * dy, cy + f * dy)


def s824() -> str:
    """图 8.2-4：正六边形 ABCDEF 的斜二测——(1) 原形 (2) 带坐标系的直观图 (3) 成品。"""
    W, H = 1022, 320
    s = []
    R = 96.0
    o1 = (142.0, 170.0)
    pts = [(o1[0] + R * math.cos(math.radians(a)), o1[1] + R * math.sin(math.radians(a)))
           for a in (180, 120, 60, 0, -60, -120)]
    s.append(_pg(pts))
    # 坐标系（1）
    s.append(_ln((4, o1[1]), (300, o1[1]), PINK, 2.4))
    s.append(_arr(305, o1[1], 0, PINK))
    s.append(_ln((o1[0], 8), (o1[0], 312), PINK, 2.4))
    s.append(_arr(o1[0], 5, -90, PINK))
    s.append(_tx(300, o1[1] + 30, "x"))
    s.append(_tx(o1[0] + 18, 22, "y"))
    # M、N（y 轴与上/下边的交点）、O
    s.append(_tx(pts[5][0] - 8, pts[5][1] - 4, "F", "end"))
    s.append(_tx(pts[4][0] + 8, pts[4][1] - 4, "E", "start"))
    s.append(_tx(pts[0][0] - 10, pts[0][1] + 10, "A", "end"))
    s.append(_tx(pts[1][0] - 8, pts[1][1] + 26, "B", "end"))
    s.append(_tx(pts[2][0] + 8, pts[2][1] + 26, "C", "start"))
    s.append(_tx(pts[3][0] + 12, pts[3][1] - 4, "D", "start"))
    s.append(_tx(o1[0] + 12, pts[5][1] - 2, "M", "start"))
    s.append(_tx(o1[0] + 12, pts[1][1] + 24, "N", "start"))
    s.append(_tx(o1[0] - 12, o1[1] + 12, "O", "end"))

    # (2) 斜二测六边形 + x′/y′ 轴
    o2 = (515.0, 181.0)
    q = [_obl(p, o1[0], o1[1]) for p in pts]
    q = [(o2[0] + (p[0] - o1[0]), o2[1] + (p[1] - o1[1])) for p in q]
    s.append(_pg(q))
    s.append(_ln((350, o2[1]), (676, o2[1]), PINK, 2.4))
    s.append(_arr(681, o2[1], 0, PINK))
    s.append(_ln((432, 268), (596, 88), PINK, 2.4))
    s.append(_arr(598, 86, -48, PINK))
    s.append(_tx(670, o2[1] + 30, "x\u2032"))
    s.append(_tx(592, 78, "y\u2032"))
    s.append(_tx(q[0][0] - 10, q[0][1] - 6, "A\u2032", "end"))
    s.append(_tx(q[1][0] - 8, q[1][1] + 24, "B\u2032", "end"))
    s.append(_tx(q[2][0] + 8, q[2][1] + 24, "C\u2032", "start"))
    s.append(_tx(q[3][0] + 12, q[3][1] - 6, "D\u2032", "start"))
    s.append(_tx(q[4][0] + 6, q[4][1] - 8, "E\u2032", "start"))
    s.append(_tx(q[5][0] - 6, q[5][1] - 8, "F\u2032", "end"))
    s.append(_tx((q[5][0] + q[4][0]) / 2 + 8, q[5][1] - 6, "M\u2032", "start"))
    s.append(_tx((q[1][0] + q[2][0]) / 2 - 8, q[1][1] + 24, "N\u2032", "end"))
    s.append(_tx(o2[0] - 12, o2[1] + 12, "O\u2032", "end"))

    # (3) 成品（同形，略移位）
    o3 = (875.0, 185.0)
    r = [(o3[0] + (p[0] - o2[0]), o3[1] + (p[1] - o2[1])) for p in q]
    s.append(_pg(r))
    s.append(_tx(r[0][0] - 10, r[0][1] - 6, "A\u2032", "end"))
    s.append(_tx(r[1][0] - 8, r[1][1] + 24, "B\u2032", "end"))
    s.append(_tx(r[2][0] + 8, r[2][1] + 24, "C\u2032", "start"))
    s.append(_tx(r[3][0] + 12, r[3][1] - 4, "D\u2032", "start"))
    s.append(_tx(r[4][0] + 6, r[4][1] - 10, "E\u2032", "start"))
    s.append(_tx(r[5][0] - 6, r[5][1] - 10, "F\u2032", "end"))
    return wrap(W, H, "".join(s),
                "图 8.2-4 正六边形 ABCDEF 的斜二测：(1) 原形 (2) 画法 (3) 直观图")


# ================================================================== 8.3 / 8.4 平面与多面体
CYAN = "#00a0e9"      # 8.4 起教材画平面用的亮青
MAG = "#e6007e"       # 直线用粉
GRAY = "#7d7d7d"      # 8.6.2 起教材改用灰虚线画被遮挡的棱 / 被平面挡住的线
BG_BLUE = "#eaf4fb"   # 「观察」类浅蓝框的纸色（与 build_hs_pages 的 BLUE=(234,244,251) 对齐）


def _dot(x, y, r=3.4):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, INK)


def _quad(p, color=INK, lw=2.6):
    """平面表示：教材的斜二测平行四边形，p = 左上、右上、右下、左下。"""
    return _pg(p, color, lw, close=True)


def s831() -> str:
    """图 8.3-1：正四面体 P-ABC，A 在底面内部（被遮挡的三条棱用青虚线）。"""
    W, H = 303, 246
    P, B, C, A = (150, 26), (93, 220), (265, 220), (176, 180)
    s = [_pg([P, B, C], INK, 2.7),
         _ln(P, A, HID, 2.7, "10 7"), _ln(A, B, HID, 2.7, "10 7"),
         _ln(A, C, HID, 2.7, "10 7")]
    s.append(_tx(150, 20, "P", fs=28))
    s.append(_tx(86, 238, "B", "end", fs=28))
    s.append(_tx(272, 238, "C", "start", fs=28))
    s.append(_tx(188, 172, "A", "start", fs=28))
    return wrap(W, H, "".join(s), "图 8.3-1 正四面体 P-ABC")


def s843() -> str:
    """图 8.4-3：平面 α 内的三点 A、B、C。"""
    W, H = 397, 117
    s = [_quad([(150, 6), (380, 6), (284, 96), (54, 96)])]
    s += [_dot(163, 87), _dot(272, 87), _dot(241, 21)]
    s.append(_tx(83, 99, "α", fs=30))
    s.append(_tx(177, 101, "A", "start", fs=30))
    s.append(_tx(287, 101, "C", "start", fs=30))
    s.append(_tx(256, 32, "B", "start", fs=30))
    return wrap(W, H, "".join(s), "图 8.4-3 平面 α 内的三点 A、B、C")


def s844() -> str:
    """图 8.4-4：平面 α 内的直线 l，l 上取 A、B 两点。原裁图切掉了上边，这里补全。"""
    W, H = 341, 124
    s = [_quad([(85, 6), (325, 6), (247, 115), (7, 115)])]
    s.append(_ln((88, 34), (247, 87), MAG, 3.2))
    s += [_dot(123, 47), _dot(217, 75)]
    s.append(_tx(47, 102, "α", fs=30))
    s.append(_tx(112, 66, "A", fs=30))
    s.append(_tx(206, 96, "B", fs=30))
    s.append(_tx(178, 40, "l", fs=30))
    return wrap(W, H, "".join(s), "图 8.4-4 平面 α 内的直线 l 与两点 A、B")


def s8414() -> str:
    """图 8.4-14：两个平面 α（青）与 β（黑），表示平面与平面的平行位置关系。"""
    W, H = 279, 203
    s = [_quad([(67, 3), (270, 3), (206, 80), (3, 80)], CYAN, 2.8),
         _quad([(80, 123), (277, 123), (203, 198), (6, 198)], INK, 2.8)]
    s.append(_tx(37, 70, "α", fs=30))
    s.append(_tx(47, 179, "β", fs=30))
    return wrap(W, H, "".join(s), "图 8.4-14 平面 α 与平面 β")


def s8417() -> str:
    """图 8.4-17：直线与平面相交——直线上点 A 在面外、B 在面内，面内另有直线 a。"""
    W, H = 334, 245
    s = [_quad([(99, 90), (331, 90), (236, 185), (4, 185)])]
    s.append(_ln((135, 4), (194, 238), MAG, 3.2))
    s.append(_ln((92, 156), (235, 156), CYAN, 4.6))
    s += [_dot(144, 38), _dot(163, 121)]
    s.append(_tx(37, 177, "α", fs=30))
    s.append(_tx(175, 32, "A", "start", fs=30))
    s.append(_tx(181, 112, "B", "start", fs=30))
    s.append(_tx(135, 146, "a", fs=30))
    return wrap(W, H, "".join(s), "图 8.4-17 直线与平面相交")


def s8411() -> str:
    """图 8.4-11：长方体 ABCD-A′B′C′D′，被遮挡的棱 D′D、AD、DC 用青虚线。

    原裁图四周贴边，A/B 与 A′ 的字母被切掉一半，重画时补足留白。
    """
    W, H = 400, 290
    A1, B1, C1, D1 = (40, 140), (270, 140), (312, 100), (80, 100)
    A, B, C, D = (40, 250), (270, 250), (312, 210), (80, 210)
    s = [_quad([A1, B1, C1, D1], INK, 2.7),
         _ln(B1, B, INK, 2.7), _ln(C1, C, INK, 2.7), _ln(A1, A, INK, 2.7),
         _ln(A, B, INK, 2.7), _ln(B, C, INK, 2.7),
         _ln(D1, D, HID, 2.7, "10 7"), _ln(A, D, HID, 2.7, "10 7"),
         _ln(D, C, HID, 2.7, "10 7")]
    s.append(_tx(32, 134, "A′", "end", fs=30))
    s.append(_tx(70, 92, "D′", fs=30))
    s.append(_tx(320, 94, "C′", "start", fs=30))
    s.append(_tx(262, 132, "B′", "end", fs=30))
    s.append(_tx(30, 250, "A", "end", fs=30))
    s.append(_tx(276, 250, "B", "start", fs=30))
    s.append(_tx(320, 208, "C", "start", fs=30))
    s.append(_tx(56, 204, "D", "end", fs=30))
    return wrap(W, H, "".join(s), "图 8.4-11 长方体 ABCD-A′B′C′D′", bg=None)


# ================================================================== 8.5 直线、平面的平行
# 本节 s85-1/12/13/17 都是同一个「长方体模型」，共用一套顶点：前面是矩形 A′B′BA，
# 后面向右上偏移 (42,-42)。教材原图逐张略有差异（裁图边界不同），统一到一套几何后
# 页面上一串图才是同一个长方体，不会看起来忽胖忽瘦。
BX_A1, BX_B1, BX_B, BX_A = (36, 66), (270, 66), (270, 192), (36, 192)
BX_OFF = (42, -42)


def _boxat(A1, B, off, lw=2.7, dash="10 7", hid=None):
    """按「前面矩形左上 A1、右下 B + 后面偏移 off」生成长方体的 12 条棱。

    hid 用来换被遮挡三条棱的虚线颜色：8.5 / 8.6.1 的教材图是青虚线，
    8.6.2 的图是灰虚线，所以留一个口子。
    """
    hid = hid or HID
    B1 = (B[0], A1[1])
    A = (A1[0], B[1])
    D1 = (A1[0] + off[0], A1[1] + off[1])
    C1 = (B1[0] + off[0], B1[1] + off[1])
    C = (B[0] + off[0], B[1] + off[1])
    D = (A[0] + off[0], A[1] + off[1])
    pts = dict(A1=A1, B1=B1, C1=C1, D1=D1, A=A, B=B, C=C, D=D)
    s = [_quad([A1, B1, B, A], INK, lw),
         _ln(A1, D1, INK, lw), _ln(D1, C1, INK, lw), _ln(B1, C1, INK, lw),
         _ln(C1, C, INK, lw), _ln(C, B, INK, lw),
         _ln(D1, D, hid, lw, dash), _ln(A, D, hid, lw, dash), _ln(D, C, hid, lw, dash)]
    return s, pts


def _box(lw=2.7, dash="10 7"):
    """长方体 ABCD-A′B′C′D′ 的 12 条棱；被遮挡的 D′D、AD、DC 走青虚线。"""
    return _boxat(BX_A1, BX_B, BX_OFF, lw, dash)


def _boxlab(p, fs=26):
    """八个顶点字母，位置照教材：后面的字母贴顶面/右侧，前面的贴外框。"""
    return [_tx(p["D1"][0] - 2, p["D1"][1] - 8, "D\u2032", "middle", fs),
            _tx(p["C1"][0] + 4, p["C1"][1] - 6, "C\u2032", "start", fs),
            _tx(p["A1"][0] - 6, p["A1"][1] + 10, "A\u2032", "end", fs),
            _tx(p["B1"][0] + 6, p["B1"][1] + 12, "B\u2032", "start", fs),
            _tx(p["C"][0] + 8, p["C"][1] + 8, "C", "start", fs),
            _tx(p["B"][0] + 6, p["B"][1] + 12, "B", "start", fs),
            _tx(p["A"][0] - 6, p["A"][1] + 12, "A", "end", fs),
            _tx(p["D"][0] - 8, p["D"][1] + 10, "D", "end", fs)]


def s851() -> str:
    """图 8.5-1：长方体模型，DC∥AB、A′B′∥AB。图嵌在「观察」浅蓝框里，故不留白底。"""
    s, p = _box()
    s += _boxlab(p)
    return wrap(342, 219, "".join(s), "图 8.5-1 长方体 ABCD-A′B′C′D′", bg=None)


def s8512() -> str:
    """图 8.5-12：在平面 A′ADD′ 内画 EF∥A′A（E 在 A′D′ 上、F 在 AD 上），
    A′A 与 EF 都平行于平面 D′DCC′，但所在平面与它相交——说明两条平行线不够判定面面平行。
    """
    s, p = _box()
    E = (49.0, 53.0)
    F = (49.0, 179.0)
    s.append(_ln(E, F, MAG, 2.8, "9 6"))
    s += _boxlab(p)
    s.append(_tx(42, 50, "E", "end", 26))
    s.append(_tx(57, 191, "F", "start", 26))
    return wrap(345, 223, "".join(s),
                "图 8.5-12 长方体中的直线 EF（EF∥A′A）", bg=None)


def s8513() -> str:
    """图 8.5-13：平面 ABCD 内相交直线 AC、BD（粉虚）分别平行于
    平面 A′B′C′D′ 内的 A′C′、B′D′（青实），据此判定面面平行。
    """
    s, p = _box()
    s.append(_ln(p["A1"], p["C1"], CYAN, 2.8))
    s.append(_ln(p["B1"], p["D1"], CYAN, 2.8))
    s.append(_ln(p["A"], p["C"], MAG, 2.8, "9 6"))
    s.append(_ln(p["B"], p["D"], MAG, 2.8, "9 6"))
    s += _boxlab(p)
    return wrap(339, 220, "".join(s),
                "图 8.5-13 长方体中的 AC、BD 与 A′C′、B′D′", bg=None)


def s8517() -> str:
    """图 8.5-17：B′D′ 在平面 A′C′ 内，平面 A′C′∥平面 AC，
    所以 B′D′ 与平面 AC 无公共点——引出两平行平面内直线的位置关系。
    """
    s, p = _box()
    s.append(_ln(p["D1"], p["B1"], MAG, 3.0))
    s += _boxlab(p)
    return wrap(340, 228, "".join(s),
                "图 8.5-17 长方体中的直线 B′D′ 与平面 AC", bg=None)


def s858() -> str:
    """图 8.5-8：平面 α 与平面外的一条直线 a——直线与平面平行。"""
    W, H = 329, 164
    s = [_quad([(89, 79), (322, 79), (243, 158), (7, 158)]),
         _ln((115, 24), (270, 24), CYAN, 3.0),
         _tx(196, 20, "a", fs=27),
         _tx(42, 153, "α", fs=27)]
    return wrap(W, H, "".join(s), "图 8.5-8 直线 a 与平面 α", bg=None)


def s859() -> str:
    """图 8.5-9：两个相交平面 α、β——a⊂β、b⊂α，二者都平行于交线。

    β 画成三条边（上、左、右）的开口折线，底边由 α∩β 的交线补上；
    交线在 α 内被 β 遮住的一段走虚线（教材原图即如此）。
    """
    W, H = 414, 180
    s = [_quad([(106, 123), (410, 98), (252, 175), (6, 175)]),
         _pg([(106, 123), (77, 8), (329, 6), (350, 123)], INK, 2.6, close=False),
         _ln((110, 124), (346, 96), INK, 2.4, "9 7"),
         _ln((114, 64), (302, 64), CYAN, 3.0),
         _ln((109, 125), (349, 125), MAG, 3.0),
         _tx(104, 32, "β", fs=27),
         _tx(50, 163, "α", fs=27),
         _tx(204, 58, "a", fs=27),
         _tx(213, 146, "b", fs=27)]
    return wrap(W, H, "".join(s), "图 8.5-9 两个相交平面 α、β 内的直线 a、b", bg=None)


def s8514() -> str:
    """图 8.5-14：平面 β 内两条相交直线 a、b 交于 P，下方是平面 α。"""
    W, H = 372, 249
    s = [_quad([(110, 2), (369, 2), (277, 100), (4, 100)], CYAN, 2.8),
         _quad([(100, 150), (369, 148), (277, 244), (2, 244)], CYAN, 2.8),
         _ln((127, 19), (260, 83), MAG, 3.0),
         _ln((96, 71), (285, 33), MAG, 3.0),
         _tx(50, 95, "β", fs=27),
         _tx(42, 233, "α", fs=27),
         _tx(113, 30, "b", fs=27),
         _tx(303, 40, "a", fs=27),
         _tx(189, 78, "P", fs=27)]
    return wrap(W, H, "".join(s), "图 8.5-14 平面 β 内相交直线 a、b 与平面 α", bg=None)


def s8519() -> str:
    """图 8.5-19：平面 α∥β，平面 γ 与它们分别交于 AC、BD，γ 被 β 遮挡的一段走虚线。

    AC、BD 在各自平面内是青实线，γ 的两条侧棱（A→B、C→D）是粉线；
    粉线在 α 平面以上被遮住的部分不画（教材原图从 α 前边才开始可见）。
    """
    W, H = 326, 245
    s = [_quad([(88, 4), (314, 4), (246, 75), (20, 75)]),
         _quad([(79, 166), (307, 166), (229, 239), (9, 239)])]
    # β 的上边被 γ 穿过，中段改虚线
    s += [_ln((79, 166), (107, 166), INK, 2.6),
          _ln((107, 166), (207, 166), INK, 2.4, "9 7"),
          _ln((207, 166), (307, 166), INK, 2.6)]
    s += [_ln((129, 42), (237, 42), CYAN, 3.0),
          _ln((94, 199), (201, 199), CYAN, 3.0),
          _ln((120, 78), (93, 197), MAG, 3.0),
          _ln((230, 78), (203, 198), MAG, 3.0),
          _tx(126, 34, "A", fs=27),
          _tx(240, 35, "C", fs=27),
          _tx(89, 227, "B", fs=27),
          _tx(206, 226, "D", fs=27),
          _tx(118, 188, "γ", fs=27),
          _tx(48, 68, "α", fs=27),
          _tx(46, 232, "β", fs=27)]
    return wrap(W, H, "".join(s), "图 8.5-19 平面 γ 与平行平面 α、β 的交线 AC、BD", bg=None)


# ================================================================== 8.6.1 / 8.6.2 垂直关系
# 8.6 节的正方体比 8.5 的长方体更像立方体（前面矩形接近正方形、后偏移更陡），
# 所以不复用 BX_* 那套顶点，另立一套。
C86_A1, C86_B, C86_OFF = (40, 84), (235, 275), (58, -47)
# s86-1 在「观察」框里，视角更仰（后偏移 -70），单独一套
S861_A1, S861_B, S861_OFF = (58, 110), (249, 305), (57, -70)


def _cube86(fs=28):
    return _boxat(C86_A1, C86_B, C86_OFF)


def s861() -> str:
    """图 8.6-1：正方体中的 A′C′——它和 AB 是异面直线，用来引出「异面直线所成的角」。

    图在「观察」浅蓝框里，故不留白底。
    """
    W, H = 378, 336
    s, p = _boxat(S861_A1, S861_B, S861_OFF)
    s.append(_ln(p["A1"], p["C1"], MAG, 3.0))
    s += _boxlab(p, fs=28)
    return wrap(W, H, "".join(s), "图 8.6-1 正方体 ABCD-A′B′C′D′ 中的直线 A′C′", bg=None)


def s862() -> str:
    """图 8.6-2：异面直线 a、b 与平移后相交的 a′、b′。

    左图的 b 穿过平面 α 时中间断开（教材画法：被平面挡住的一段不画）。
    """
    W, H = 602, 246
    s = [_quad([(105, 76), (350, 74), (250, 174), (4, 174)]),
         _ln((108, 139), (229, 138), INK, 2.6),
         _ln((163, 8), (187, 108), MAG, 3.0),
         _ln((221, 179), (237, 234), MAG, 3.0),
         _tx(45, 176, "α", fs=27),
         _tx(171, 34, "b", fs=27),
         _tx(245, 141, "a", fs=27)]
    # 右：平移后的 a′、b′ 交于 O，青色小弧标出所成的角
    s += [_ln((437, 108), (566, 108), INK, 2.6),
          _ln((468, 5), (553, 239), MAG, 3.0),
          _arc(487, 112, 23, 23, 4, 66, CYAN, 2.4),
          _tx(482, 26, "b′", fs=27),
          _tx(576, 114, "a′", "start", 27),
          _tx(470, 130, "O", "end", 27)]
    return wrap(W, H, "".join(s), "图 8.6-2 异面直线 a、b 与平移后相交的 a′、b′", bg=None)


def s863() -> str:
    """图 8.6-3：例 1 的正方体——直线 BA′（粉）与底面两条对角线 AC、BD（青虚线）。"""
    W, H = 333, 306
    s, p = _cube86()
    s += [_ln(p["A"], p["C"], HID, 2.4, "9 7"),
          _ln(p["B"], p["D"], HID, 2.4, "9 7"),
          _ln(p["A1"], p["B"], MAG, 3.0)]
    s += _boxlab(p, fs=28)
    return wrap(W, H, "".join(s), "图 8.6-3 正方体中的直线 BA′ 与 AC、BD", bg=None)


def s864() -> str:
    """图 8.6-4：正方体中的 A′B、A′C′、BC′ 三条面对角线（粉），求它们与 CC′ 等所成的角。"""
    W, H = 336, 309
    s, p = _cube86()
    s += [_ln(p["A"], p["C"], HID, 2.4, "9 7"),
          _ln(p["B"], p["D"], HID, 2.4, "9 7"),
          _ln(p["A1"], p["B"], MAG, 2.8),
          _ln(p["A1"], p["C1"], MAG, 2.8),
          _ln(p["B"], p["C1"], MAG, 2.8)]
    s += _boxlab(p, fs=27)
    return wrap(W, H, "".join(s), "图 8.6-4 正方体中的三条面对角线", bg=None)


def s866() -> str:
    """图 8.6-6：平面 α 内两条平行线 a、a′ 与穿过平面于 O 的直线 b。"""
    W, H = 358, 237
    s = [_quad([(104, 81), (341, 80), (255, 177), (13, 177)]),
         _ln((164, 20), (186, 107), CYAN, 3.0),
         _ln((198, 163), (211, 234), CYAN, 3.0),
         _ln((104, 111), (245, 111), MAG, 3.0),
         _ln((104, 152), (245, 150), MAG, 3.0),
         _tx(175, 23, "b", fs=27),
         _tx(164, 106, "O", "end", 27),
         _tx(257, 124, "a′", "start", 27),
         _tx(250, 157, "a", "start", 27),
         _tx(48, 166, "α", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-6 平面 α 内的 a、a′ 与穿过平面的 b", bg=None)


def s86x2() -> str:
    """图 8.6-x2（练习第 2 题）：长方体模型，供作异面直线所成角。

    画布只有 329 宽，比 8.5 的长方体窄，所以顶点整体内收，
    否则 C 的字母会被裁在右边界外。
    """
    W, H = 329, 228
    s, p = _boxat((30, 64), (258, 194), (42, -42))
    s += _boxlab(p, fs=27)
    return wrap(W, H, "".join(s), "练习第 2 题 长方体 ABCD-A′B′C′D′", bg=None)


def s86x3() -> str:
    """图 8.6-x3（练习第 3 题）：长方体模型。"""
    W, H = 337, 230
    s, p = _boxat((30, 66), (258, 196), (42, -42))
    s += _boxlab(p, fs=27)
    return wrap(W, H, "".join(s), "练习第 3 题 长方体 ABCD-A′B′C′D′", bg=None)


# ══════════════════════════════════════ 8.6.2 直线与平面垂直
def _txs(x, y, main, sub, anchor="middle", fs=26, dy=None, subfs=None):
    """带下标的标注（A₁、B₁）。Times 里没有 U+2081 的字形，直接排会变豆腐块，
    所以拆成主轴 + 下沉小一号的副轴。

    dy/subfs 默认按 fs 折算（历史各图都用这套），需要贴原书小下标时可显式传
    dy=3、subfs≈0.7fs（8.3 习题第 3 题的 A₁/B₁/C₁ 实测下沉 3px、字号 21）。
    """
    dy = int(round(fs * 0.34)) if dy is None else dy
    subfs = int(round(fs * 0.72)) if subfs is None else subfs
    return ('<text x="%.0f" y="%.0f" text-anchor="%s" font-size="%d" '
            'font-family="Times New Roman,serif" font-style="italic" fill="#111" '
            'stroke="#fff" stroke-width="3" paint-order="stroke">%s'
            '<tspan dy="%d" font-size="%d">%s</tspan></text>'
            % (x, y, anchor, fs, main, dy, subfs, sub))



def s869() -> str:
    """图 8.6-9：直线 l 穿过平面 α 于 P。

    l 在平面内的那一段是断开的——教材不让线穿进不透明的平面里。
    """
    W, H = 335, 263
    s = [_quad([(96, 128), (326, 128), (242, 184), (8, 184)]),
         _ln((153, 12), (153, 150), MAG, 2.8),
         _ln((153, 185), (153, 255), MAG, 2.8),
         _tx(137, 160, "P", fs=28),
         _tx(57, 180, "α", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-9 直线 l 与平面 α 交于点 P", bg=None)


def s8612() -> str:
    """图 8.6-12：a、b 两条平行直线同时穿过平面 α。

    原图裁切把平面左角切在画布外（左下角落在 x<0），这里按完整平行四边形
    重排：边长与斜移都按 45° 斜二测，比例不变，只是不再被裁。
    """
    W, H = 329, 228
    s = [_quad([(101, 117), (326, 117), (231, 214), (6, 214)]),
         _ln((98, 7), (98, 173), CYAN, 2.8),
         _ln((198, 7), (198, 173), CYAN, 2.8),
         _tx(80, 30, "a", fs=27),
         _tx(175, 30, "b", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-12 平行直线 a、b 与平面 α", bg=None)


def s8613() -> str:
    """图 8.6-13：平面 α 内两条相交直线 m、n，与穿过平面的平行线 a、b。"""
    W, H = 383, 226
    s = [_quad([(107, 114), (377, 114), (273, 218), (2, 218)]),
         _ln((152, 5), (152, 171), CYAN, 2.8),
         _ln((252, 5), (252, 171), CYAN, 2.8),
         _ln((176, 135), (232, 193), MAG, 2.6),
         _ln((122, 200), (245, 155), MAG, 2.6),
         _tx(196, 138, "n", fs=27),
         _tx(156, 208, "m", fs=27),
         _tx(40, 216, "α", fs=26)]
    return wrap(W, H, "".join(s), "图 8.6-13 平面 α 内的 m、n 与穿过平面的 a、b", bg=None)


def s8614() -> str:
    """图 8.6-14：斜线 l 与平面 α 所成的角 θ。

    A 是斜足，粉线是 l 在 α 内的射影，过 P 的竖直线在 O 处落足，
    θ 就是 l 与射影的夹角（教材把 θ 标在斜足 A 处）。
    """
    W, H = 381, 258
    s = [_quad([(113, 93), (360, 93), (267, 185), (19, 185)]),
         _ln((94, 140), (285, 140), MAG, 2.6),
         _ln((277, 17), (165, 152), CYAN, 2.6),
         _ln((165, 152), (92, 229), CYAN, 2.4, "8 6"),
         _ln((250, 3), (250, 248), CYAN, 2.6),
         _arc(175, 140, 26, 26, -50, 0, CYAN, 2.6),
         _tx(62, 178, "α", fs=26),
         _tx(154, 132, "A", fs=26),
         _tx(227, 66, "P", fs=26),
         _tx(236, 168, "O", fs=26),
         _tx(288, 32, "l", fs=26),
         _tx(215, 134, "\u03b8", fs=25)]
    return wrap(W, H, "".join(s), "图 8.6-14 直线 l 与平面 α 所成的角 θ", bg=None)


def s8616() -> str:
    """图 8.6-16：长方体模型，被遮挡的三条棱走灰虚线（8.6.2 起教材换了颜色）。

    图在浅蓝框里，底色随容器，所以自己刷一层同色而不是留白。
    """
    W, H = 402, 279
    s, p = _boxat((56, 117), (287, 251), (39, -41), hid=GRAY)
    s += [_tx(30, 122, "A\u2032", "end", 27),
          _tx(277, 112, "B\u2032", "end", 27),
          _tx(334, 68, "C\u2032", "start", 27),
          _tx(97, 66, "D\u2032", "middle", 27),
          _tx(37, 267, "A", "end", 27),
          _tx(290, 267, "B", "start", 27),
          _tx(340, 205, "C", "start", 27),
          _tx(76, 210, "D", "end", 27)]
    return wrap(W, H, "".join(s), "图 8.6-16 长方体 ABCD-A′B′C′D′", bg=BG_BLUE)


def s8617() -> str:
    """图 8.6-17：a、b 两条直线都穿过平面 α——a 用青色、b 用墨色，与原图一致。"""
    W, H = 363, 273
    s = [_quad([(108, 120), (342, 120), (252, 211), (18, 211)]),
         _ln((159, 22), (159, 160), CYAN, 2.6),
         _ln((159, 204), (159, 269), CYAN, 2.6),
         _ln((229, 22), (229, 160), INK, 2.6),
         _ln((229, 204), (229, 264), INK, 2.6),
         _tx(146, 46, "a", fs=26),
         _tx(211, 44, "b", fs=26),
         _tx(59, 203, "α", fs=26)]
    return wrap(W, H, "".join(s), "图 8.6-17 直线 a、b 与平面 α", bg=BG_BLUE)


def s8618() -> str:
    """图 8.6-18：互相垂直的平面 α、β，β 内 b′⊥c、b 斜交，α 内 a⊥α。

    α 的上边被竖立的 β 挡住的那一段走灰虚线；β 的底边就是 α 与 β 的交线。
    """
    W, H = 414, 350
    s = [_pg([(189, 109), (293, 4), (293, 230), (189, 334)], INK, 2.7),
         _ln((116, 232), (189, 232), INK, 2.7),
         _ln((189, 232), (293, 232), GRAY, 2.4, "9 7"),
         _ln((293, 232), (402, 232), INK, 2.7),
         _ln((116, 232), (11, 332), INK, 2.7),
         _ln((11, 332), (297, 332), INK, 2.7),
         _ln((297, 332), (402, 232), INK, 2.7),
         _ln((229, 119), (229, 298), CYAN, 2.6),
         _ln((264, 119), (229, 300), CYAN, 2.6),
         _ln((132, 146), (132, 313), MAG, 2.6),
         _tx(282, 62, "\u03b2", fs=26),
         _tx(377, 256, "\u03b1", fs=26),
         _tx(289, 252, "c", fs=26),
         _tx(238, 328, "O", fs=26),
         _tx(123, 176, "a", fs=26),
         _tx(205, 148, "b\u2032", fs=26),
         _tx(277, 140, "b", fs=26)]
    return wrap(W, H, "".join(s), "图 8.6-18 平面 α 与平面 β 内垂直于交线的直线", bg=None)


def s8619() -> str:
    """图 8.6-19：α 内两条平行直线 AA₁、BB₁ 都垂直于 α 与 β 的交线。

    α 的后边与左边穿过竖立的 β，被挡住的部分走灰虚线。
    """
    W, H = 399, 226
    s = [_pg([(67, 7), (335, 7), (335, 165), (67, 165)], INK, 2.7),
         _ln((116, 112), (335, 112), GRAY, 2.4, "9 7"),
         _ln((335, 112), (389, 112), INK, 2.7),
         _ln((116, 112), (67, 163), GRAY, 2.4, "9 7"),
         _ln((67, 163), (11, 219), INK, 2.7),
         _ln((11, 219), (284, 219), INK, 2.7),
         _ln((284, 219), (389, 112), INK, 2.7),
         _ln((108, 50), (306, 50), MAG, 2.8),
         _ln((148, 50), (148, 162), CYAN, 2.6),
         _ln((269, 50), (269, 162), CYAN, 2.6),
         _tx(83, 37, "\u03b2", fs=26),
         _tx(37, 212, "\u03b1", fs=26),
         _tx(150, 42, "A", fs=26),
         _tx(273, 42, "B", fs=26),
         _tx(213, 78, "l", fs=26),
         _txs(148, 190, "A", "1", fs=26),
         _txs(265, 190, "B", "1", fs=26)]
    return wrap(W, H, "".join(s), "图 8.6-19 α 内的 AA₁、BB₁ 与平面 β", bg=None)


# ══════════════════════════════════════ 8.6.3 平面与平面垂直
SLO = "#6f93a6"        # 8.6.3 里 a、b 这类浅钢蓝辅助线（比青线淡、比灰深）
GRN863 = "#eaf4ef"     # 图 8.6-29 自带的浅绿纸色


def s86321() -> str:
    """图 8.6-21：两个相交平面 α、β，交线 l，A、B 在 l 上，P∈α、Q∈β。

    β 走青色描边、α 走墨色（与原图一致）；l 与 β 的右下边重合，所以 l 也走青色。
    """
    W, H = 396, 228
    s = [_quad([(13, 66), (190, 17), (252, 111), (73, 165)], CYAN, 2.6),
         _quad([(75, 165), (250, 110), (377, 151), (204, 208)], INK, 2.7),
         _ln((75, 165), (250, 110), CYAN, 2.8),
         _dot(173, 57), _dot(283, 154),
         _tx(181, 74, "Q", "start", 27),
         _tx(293, 169, "P", "start", 27),
         _tx(56, 179, "A", fs=27),
         _tx(265, 107, "B", "start", 27),
         _tx(44, 95, "\u03b2", fs=27),
         _tx(204, 194, "\u03b1", fs=27),
         _tx(179, 146, "l", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-21 平面 α 与 β 相交于 l", bg=None)


def s86323() -> str:
    """图 8.6-23：α、β 交于 l，O∈l，OB⊂β、OA⊂α——两个面都走墨色，只有 OB、OA 是青色。"""
    W, H = 396, 222
    s = [_quad([(13, 63), (190, 14), (250, 106), (75, 158)], INK, 2.7),
         _quad([(75, 158), (250, 106), (381, 148), (203, 207)], INK, 2.7),
         _ln((154, 62), (194, 124), CYAN, 2.8),
         _ln((194, 124), (288, 148), CYAN, 2.8),
         _tx(45, 92, "\u03b2", fs=27),
         _tx(140, 73, "B", fs=27),
         _tx(293, 160, "A", "start", 27),
         _tx(178, 152, "O", fs=27),
         _tx(205, 202, "\u03b1", fs=27),
         _tx(131, 129, "l", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-23 α 与 β 交于 l，OB⊂β、OA⊂α", bg=None)


def s86324a() -> str:
    """图 8.6-24 a：竖立的 β 立在水平面 α 上，α 的后边穿过 β。

    α 的上边在 β 后被挡住的一段走虚线；β 的底边就是交线，是实线。
    """
    W, H = 318, 161
    s = [_quad([(47, 3), (278, 3), (278, 117), (47, 117)], MAG, 2.6),
         _ln((80, 80), (274, 82), INK, 2.4, "9 7"),
         _ln((274, 82), (311, 83), INK, 2.7),
         _ln((311, 83), (233, 157), INK, 2.7),
         _ln((233, 157), (7, 157), INK, 2.7),
         _ln((7, 157), (80, 80), INK, 2.7),
         _tx(60, 39, "\u03b2", fs=27),
         _tx(41, 153, "\u03b1", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-24 a 平面 α 与平面 β 垂直", bg=None)


def s86324b() -> str:
    """图 8.6-24 b：β 竖直立在 α 上，α 的上边在 β 后的一段走虚线。"""
    W, H = 318, 194
    s = [_ln((78, 114), (127, 114), INK, 2.7),
         _ln((127, 114), (196, 114), INK, 2.4, "9 7"),
         _ln((196, 114), (313, 114), INK, 2.7),
         _ln((313, 114), (239, 189), INK, 2.7),
         _ln((239, 189), (4, 189), INK, 2.7),
         _ln((4, 189), (78, 114), INK, 2.7),
         _pg([(127, 74), (196, 6), (196, 114), (127, 182)], MAG, 2.6),
         _tx(183, 57, "\u03b2", fs=27),
         _tx(37, 185, "\u03b1", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-24 b 平面 α 与平面 β 垂直", bg=None)


def s86326() -> str:
    """图 8.6-26：长方体 ABCD-A′B′C′D′，被遮挡的 D′D、AD、DC 走青虚线。"""
    W, H = 352, 232
    s, p = _boxat((38, 76), (272, 211), (41, -42))
    s += [_tx(24, 80, "A\u2032", "end", 27),
          _tx(266, 70, "B\u2032", "end", 27),
          _tx(318, 25, "C\u2032", "start", 27),
          _tx(83, 26, "D\u2032", "middle", 27),
          _tx(30, 219, "A", "end", 27),
          _tx(276, 228, "B", "start", 27),
          _tx(320, 174, "C", "start", 27),
          _tx(74, 172, "D", "end", 27)]
    return wrap(W, H, "".join(s), "图 8.6-26 长方体 ABCD-A′B′C′D′", bg=None)


def s86329() -> str:
    """图 8.6-29：竖立的 β 与水平面 α 相交，β 内 b、α 内 a 分别与交线成角。

    α 的上边穿过 β、被挡住的一段走灰虚线；图自带浅绿纸色，铺一层同色。
    """
    W, H = 432, 291
    s = [_ln((111, 175), (148, 175), INK, 2.7),
         _ln((148, 175), (243, 175), GRAY, 2.4, "9 7"),
         _ln((243, 175), (425, 175), INK, 2.7),
         _ln((425, 175), (323, 275), INK, 2.7),
         _ln((323, 275), (14, 275), INK, 2.7),
         _ln((14, 275), (111, 175), INK, 2.7),
         _pg([(148, 120), (243, 30), (243, 182), (148, 268)], INK, 2.7),
         _ln((166, 216), (218, 84), SLO, 2.6),
         _ln((148, 268), (350, 195), SLO, 2.6),
         _tx(61, 261, "\u03b1", fs=27),
         _tx(162, 151, "\u03b2", fs=27),
         _tx(213, 137, "b", fs=27),
         _tx(212, 235, "a", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-29 α 内的 a、β 内的 b 与交线成角", bg=GRN863)


def s86330() -> str:
    """图 8.6-30：二面角的平面角——a 是交线，b⊂β、c⊂α 都过 a 上的 A。

    β 的底边就是交线，由青色的 a 覆盖，所以 β 只画三条边。
    """
    W, H = 444, 285
    s = [_ln((111, 169), (152, 169), INK, 2.7),
         _ln((152, 169), (244, 169), GRAY, 2.4, "9 7"),
         _ln((244, 169), (424, 169), INK, 2.7),
         _ln((424, 169), (327, 265), INK, 2.7),
         _ln((327, 265), (19, 265), INK, 2.7),
         _ln((19, 265), (111, 169), INK, 2.7),
         _pg([(152, 264), (152, 116), (244, 19), (244, 167)], INK, 2.7, close=False),
         _ln((152, 264), (244, 167), CYAN, 2.8),
         _ln((200, 116), (200, 214), MAG, 2.8),
         _ln((200, 214), (309, 214), MAG, 2.8),
         _dot(200, 214),
         _tx(165, 141, "\u03b2", fs=27),
         _tx(211, 145, "b", fs=27),
         _tx(60, 261, "\u03b1", fs=27),
         _tx(181, 218, "A", fs=27),
         _tx(295, 206, "c", fs=27),
         _tx(186, 236, "a", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-30 二面角 α-l-β 的平面角", bg=None)


def s86331a() -> str:
    """图 8.6-31 a：竖立的 α 与水平 β 相交，α 内 a 过 P 斜穿，b 也是 α 内的线。"""
    W, H = 336, 219
    s = [_quad([(99, 119), (331, 119), (233, 214), (4, 214)], INK, 2.7),
         _pg([(145, 211), (145, 95), (240, 3), (240, 118)], CYAN, 2.6, close=False),
         _ln((145, 211), (240, 118), CYAN, 2.6),
         _ln((197, 84), (216, 180), MAG, 2.8),
         _ln((196, 111), (196, 161), CYAN, 2.6),
         _dot(197, 84),
         _tx(230, 49, "\u03b1", fs=27),
         _tx(188, 89, "P", fs=27),
         _tx(213, 114, "a", fs=27),
         _tx(182, 149, "b", fs=27),
         _tx(232, 144, "c", fs=27),
         _tx(47, 211, "\u03b2", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-31 a α 内的 a、b 与平面 β", bg=None)


def s86331b() -> str:
    """图 8.6-31 b：P 在交线 c 上，α 内 a、β 内 b 都过 P，a⊥c、b⊥c。"""
    W, H = 335, 228
    s = [_ln((98, 129), (147, 129), INK, 2.7),
         _ln((147, 129), (238, 129), GRAY, 2.4, "9 7"),
         _ln((238, 129), (330, 129), INK, 2.7),
         _ln((330, 129), (234, 223), INK, 2.7),
         _ln((234, 223), (4, 223), INK, 2.7),
         _ln((4, 223), (98, 129), INK, 2.7),
         _pg([(147, 211), (147, 107), (238, 22), (238, 130)], CYAN, 2.6, close=False),
         _ln((147, 211), (238, 130), CYAN, 2.6),
         _ln((213, 20), (196, 167), MAG, 2.8),
         _ln((196, 91), (196, 167), CYAN, 2.6),
         _dot(196, 167),
         _tx(226, 56, "\u03b1", fs=27),
         _tx(221, 94, "a", fs=27),
         _tx(184, 121, "b", fs=27),
         _tx(234, 158, "c", fs=27),
         _tx(199, 203, "P", fs=27),
         _tx(45, 216, "\u03b2", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-31 b P 在交线 c 上，α 内 a、β 内 b", bg=None)


def s86332() -> str:
    """图 8.6-32：α 竖直、β 水平，β 内的 a 与 α 内的 b 都垂直于交线。"""
    W, H = 349, 267
    s = [_quad([(103, 164), (342, 164), (247, 258), (7, 258)], INK, 2.7),
         _pg([(114, 254), (114, 99), (210, 6), (210, 161)], CYAN, 2.6, close=False),
         _ln((114, 254), (210, 161), CYAN, 2.6),
         _ln((263, 114), (263, 160), MAG, 2.8),
         _ln((263, 170), (263, 206), MAG, 2.8),
         _ln((166, 114), (166, 204), CYAN, 2.6),
         _tx(193, 47, "\u03b1", fs=27),
         _tx(152, 152, "b", fs=27),
         _tx(254, 143, "a", fs=27),
         _tx(46, 254, "\u03b2", fs=27)]
    return wrap(W, H, "".join(s), "图 8.6-32 α 内的 b 与 β 内的 a", bg=None)


def s863t4() -> str:
    """练习 t4：三棱柱 ABC-A₁B₁C₁，A₁B 走粉色，过 P、Q 的截面线走青虚线。

    原裁图把 A₁、C₁ 压在画布顶边上，下标被切；这里整幅下移 14px 留出字身。
    """
    W, H = 300, 344
    s = [_ln((34, 20), (259, 20), INK, 2.7),
         _ln((34, 20), (152, 80), INK, 2.7),
         _ln((152, 80), (259, 20), INK, 2.7),
         _ln((34, 20), (34, 254), INK, 2.7),
         _ln((152, 80), (152, 313), INK, 2.7),
         _ln((259, 20), (259, 254), INK, 2.7),
         _ln((34, 254), (259, 254), INK, 2.4, "9 7"),
         _ln((34, 254), (153, 313), INK, 2.7),
         _ln((153, 313), (259, 254), INK, 2.7),
         _ln((34, 22), (151, 310), MAG, 2.8),
         _ln((93, 167), (259, 136), CYAN, 2.4, "8 6"),
         _dot(93, 167), _dot(259, 136),
         _txs(16, 12, "A", "1", "middle", 27),
         _txs(268, 12, "C", "1", "middle", 27),
         _txs(149, 73, "B", "1", "middle", 27),
         _tx(14, 264, "A", "end", 27),
         _tx(280, 267, "C", "start", 27),
         _tx(154, 327, "B", "middle", 27),
         _tx(78, 187, "P", fs=27),
         _tx(279, 153, "Q", "start", 27)]
    return wrap(W, H, '<g transform="translate(0,14)">' + "".join(s) + "</g>",
                "练习 三棱柱 ABC-A₁B₁C₁ 与截面", bg=None)


def s863t5() -> str:
    """练习 t5：四棱锥 P-ABCD，AD、DB 走粉色，AC、DC、PO 是虚线，PC 走青色。"""
    W, H = 372, 393
    s = [_ln((194, 34), (37, 265), INK, 2.7),
         _ln((194, 34), (123, 362), INK, 2.7),
         _ln((194, 34), (80, 216), INK, 2.7),
         _ln((37, 265), (88, 321), MAG, 2.8),
         _ln((88, 321), (123, 362), MAG, 2.8),
         _ln((123, 362), (332, 265), INK, 2.7),
         _ln((38, 265), (329, 264), INK, 2.4, "9 7"),
         _ln((90, 321), (330, 266), INK, 2.4, "9 7"),
         _ln((194, 40), (194, 292), INK, 2.4, "9 7"),
         _ln((194, 34), (332, 265), CYAN, 2.8),
         _dot(88, 321),
         _tx(188, 27, "P", fs=27),
         _tx(18, 271, "A", "end", 27),
         _tx(130, 389, "B", fs=27),
         _tx(351, 274, "C", "start", 27),
         _tx(58, 323, "D", "end", 27),
         _tx(192, 317, "O", fs=27)]
    return wrap(W, H, "".join(s), "练习 四棱锥 P-ABCD", bg=None)


def s863t11() -> str:
    """练习 t11：正方体，A₁ 与底面内 P 连粉虚线，B 与 C₁C 上 Q 连青线。"""
    W, H = 338, 296
    s, p = _boxat((43, 87), (238, 279), (59, -46), hid=INK)
    s += [_pg([(46, 92), (52, 120), (57, 150), (61, 180), (64, 212), (66, 246)],
              MAG, 2.6, dash="8 6", close=False),
          _ln((238, 279), (297, 139), CYAN, 2.8),
          _dot(66, 246), _dot(297, 139),
          _txs(22, 80, "A", "1", "middle", 27),
          _txs(223, 81, "B", "1", "middle", 27),
          _txs(302, 29, "C", "1", "middle", 27),
          _txs(104, 33, "D", "1", "middle", 27),
          _tx(20, 283, "A", "end", 27),
          _tx(250, 292, "B", "start", 27),
          _tx(307, 233, "C", "start", 27),
          _tx(123, 232, "D", "end", 27),
          _tx(89, 279, "P", fs=27),
          _tx(313, 154, "Q", "start", 27)]
    return wrap(W, H, "".join(s), "练习 正方体中的 A₁P 与 BQ", bg=None)


def s863t12() -> str:
    """练习 t12：l₁∥l₂ 与 l 相交成 ∠1、∠2；下方 m 与另一条直线交于 O。"""
    W, H = 298, 320
    s = [_ln((11, 79), (278, 161), INK, 2.7),
         _ln((89, 18), (89, 194), MAG, 2.8),
         _ln((198, 25), (198, 200), MAG, 2.8),
         _arc(89, 103, 17, 17, -78, 10, CYAN, 2.4),
         _arc(198, 137, 18, 18, -82, 7, CYAN, 2.4),
         _ln((20, 253), (221, 315), CYAN, 2.6),
         _ln((231, 255), (55, 315), CYAN, 2.6),
         _txs(103, 24, "l", "1", "start", 27),
         _txs(215, 29, "l", "2", "start", 27),
         _tx(285, 168, "l", "start", 27),
         _tx(110, 100, "1", fs=26),
         _tx(222, 131, "2", fs=26),
         _tx(236, 251, "m", "start", 27),
         _tx(135, 314, "O", fs=27)]
    return wrap(W, H, "".join(s), "练习 平行线 l₁、l₂ 与 l 所成的角", bg=None)


def s863t14() -> str:
    """练习 t14：四棱锥 V-ABCD，VO 是锥高，DC 粉虚线、AC 青虚线，BC 走青色。"""
    W, H = 365, 303
    s = [_ln((169, 31), (37, 174), INK, 2.7),
         _ln((169, 31), (129, 272), INK, 2.7),
         _ln((169, 31), (323, 132), INK, 2.7),
         _ln((169, 31), (80, 216), INK, 2.7),
         _ln((37, 174), (80, 216), INK, 2.7),
         _ln((80, 216), (129, 272), INK, 2.7),
         _ln((129, 272), (323, 132), CYAN, 2.8),
         _ln((37, 174), (323, 132), CYAN, 2.4, "8 6"),
         _ln((80, 216), (323, 132), MAG, 2.4, "8 6"),
         _ln((169, 31), (168, 186), MAG, 2.4, "8 6"),
         _tx(176, 26, "V", fs=27),
         _tx(19, 184, "A", "end", 27),
         _tx(139, 300, "B", fs=27),
         _tx(344, 140, "C", "start", 27),
         _tx(68, 244, "D", "end", 27),
         _tx(168, 220, "O", fs=27)]
    return wrap(W, H, "".join(s), "练习 四棱锥 V-ABCD", bg=None)


def s863t15() -> str:
    """练习 t15：正方形 S G₃G₂G₁，SF、SE、EF 青色，S G₂ 粉色交 EF 于 D。"""
    W, H = 278, 236
    s = [_quad([(37, 28), (234, 28), (234, 216), (37, 216)], INK, 2.7),
         _ln((37, 28), (232, 126), CYAN, 2.6),
         _ln((37, 28), (138, 214), CYAN, 2.6),
         _ln((138, 214), (232, 126), CYAN, 2.6),
         _ln((37, 28), (234, 216), MAG, 2.6),
         _dot(186, 169),
         _tx(26, 34, "S", fs=27),
         _txs(243, 33, "G", "3", "start", 27),
         _txs(241, 230, "G", "2", "start", 27),
         _txs(30, 232, "G", "1", "middle", 27),
         _tx(247, 135, "F", "start", 27),
         _tx(138, 234, "E", fs=27),
         _tx(186, 159, "D", "end", 27)]
    return wrap(W, H, "".join(s), "练习 正方形 S G₃G₂G₁ 中的线段", bg=None)


def s863t18() -> str:
    """练习 t18：四面体 V-ABC，AC 走青色虚线。"""
    W, H = 303, 264
    s = [_ln((243, 60), (33, 137), INK, 2.7),
         _ln((243, 60), (163, 236), INK, 2.7),
         _ln((243, 60), (264, 136), INK, 2.7),
         _ln((33, 137), (163, 236), INK, 2.7),
         _ln((163, 236), (264, 136), INK, 2.7),
         _ln((33, 137), (264, 136), CYAN, 2.4, "8 6"),
         _tx(19, 148, "A", "end", 27),
         _tx(243, 56, "V", fs=27),
         _tx(279, 148, "C", "start", 27),
         _tx(182, 257, "B", fs=27)]
    return wrap(W, H, "".join(s), "练习 四面体 V-ABC", bg=None)


def s863t19() -> str:
    """练习 t19：三棱柱 ABC-A₁B₁C₁，AB₁ 走粉色，A₁C 走青色虚线。"""
    W, H = 320, 318
    s = [_ln((50, 39), (277, 39), INK, 2.7),
         _ln((50, 39), (202, 96), INK, 2.7),
         _ln((202, 96), (277, 39), INK, 2.7),
         _ln((50, 39), (50, 246), INK, 2.7),
         _ln((202, 96), (202, 302), INK, 2.7),
         _ln((277, 39), (277, 246), INK, 2.7),
         _ln((50, 246), (277, 246), INK, 2.4, "9 7"),
         _ln((50, 246), (202, 302), INK, 2.7),
         _ln((202, 302), (277, 246), INK, 2.7),
         _ln((50, 246), (202, 96), MAG, 2.8),
         _ln((50, 39), (277, 246), CYAN, 2.4, "8 6"),
         _txs(18, 36, "A", "1", "middle", 27),
         _txs(275, 33, "C", "1", "middle", 27),
         _txs(222, 116, "B", "1", "middle", 27),
         _tx(28, 256, "A", "end", 27),
         _tx(289, 254, "C", "start", 27),
         _tx(222, 315, "B", "middle", 27)]
    return wrap(W, H, "".join(s), "练习 三棱柱 ABC-A₁B₁C₁", bg=None)


# ============================================== 8 章末小结 · 复习参考题（第 4/8/9/11/12/13/14 题）
SUM_BLUE = "#a9e0f9"     # 第 4 题：四角浅蓝
SUM_TAN1 = "#e3d3c6"     # 第 8 题：顶面浅棕
SUM_TAN2 = "#cdb8ac"     # 第 8 题：前/右面深棕
SUM_ORG = "#fee6c1"      # 第 7 题：斜棱柱顶面橙
SUM_GRY = "#d0d2d4"      # 第 7 题：投影底面灰


def _txr(x, y, t, fs=26, rot=-90, anchor="middle"):
    """旋转文字（竖排尺寸数字用），白描边压断尺寸线。"""
    return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%d" '
            'font-family="Times New Roman,serif" transform="rotate(%d %.1f %.1f)" fill="#111" '
            'stroke="#fff" stroke-width="3.4" paint-order="stroke">%s</text>'
            % (x, y, anchor, fs, rot, x, y, t))


def s8sumq4() -> str:
    """复习参考题第 4 题：正方形被 8 条过中心的线段切成 8 块，四角填浅蓝，标注 x / 5 / 10。

    坐标全部来自原图画线量测：正方形 (9,9)-(246,246)，八条射线落在各边中点上下
    127.5±58 处，图心 O=(127.5,127.5)。"5" 恰好是 O 到底边的距离、"10" 的一半，可自校验。
    """
    W, H = 294, 288
    O = (127.5, 127.5)
    T1, T2 = (69.5, 9), (185.5, 9)
    R1, R2 = (246, 69.5), (246, 185.5)
    B1, B2 = (185.5, 246), (69.5, 246)
    L1, L2 = (9, 185.5), (9, 69.5)
    s = []
    for kite in ([(9, 9), T1, O, L2], [T2, (246, 9), R1, O],
                 [R2, (246, 246), B1, O], [B2, (9, 246), L1, O]):
        s.append(_pg(kite, SUM_BLUE, 0, fill=SUM_BLUE))
    s.append(_pg([(9, 9), (246, 9), (246, 246), (9, 246)], INK, 2.4))
    for p in (T1, T2, R1, R2, B1, B2, L1, L2):
        s.append(_ln(O, p, INK, 1.9))
    # 右侧整体高度 10
    s.append(_ln((275, 9), (275, 246), INK, 1.5))
    s.append(_arr(275, 9, 270, INK, 9))
    s.append(_arr(275, 246, 90, INK, 9))
    s.append(_txr(278, 128, "10"))
    # 中心到底边 5
    s.append(_ln((127.5, 127.5), (127.5, 246), INK, 1.5))
    s.append(_arr(127.5, 127.5, 270, INK, 9))
    s.append(_arr(127.5, 246, 90, INK, 9))
    s.append(_txr(136, 187, "5"))
    # 底边两落点之间 x
    s.append(_ln((68, 246), (68, 283), GRAY, 1.5))
    s.append(_ln((189, 246), (189, 283), GRAY, 1.5))
    s.append(_ln((68, 264), (189, 264), INK, 1.5))
    s.append(_arr(68, 264, 180, INK, 9))
    s.append(_arr(189, 264, 0, INK, 9))
    s.append(_tx(128, 273, "x", "middle", 26))
    return wrap(W, H, "".join(s), "复习参考题 第 4 题 正方形分割与尺寸标注", bg=None)


def s8sumq8() -> str:
    """复习参考题第 8 题：正方体 ABCD-A₁B₁C₁D₁，E 在 B₁C₁ 上，虚线 CE。

    原图三面都带浅棕套色（顶面浅、前右面深），这里按同样两层**平涂**还原（不叠半透明）；
    E 落在 B₁C₁ 上（实测 (242,80)，代回 B₁C₁ 得 y=80.5，吻合）。
    """
    W, H = 333, 294
    A, B, C, D = (41, 281), (237, 281), (296, 233), (102, 233)
    A1, B1, C1, D1 = (41, 86), (235, 86), (295, 39), (102, 39)
    E = (242, 80)
    s = []
    s.append(_pg([A1, B1, C1, D1], SUM_TAN1, 0, fill=SUM_TAN1))
    s.append(_pg([A, B, B1, A1], SUM_TAN2, 0, fill=SUM_TAN2))
    s.append(_pg([B, C, C1, B1], SUM_TAN2, 0, fill=SUM_TAN2))
    for a, b in ((A, B), (B, C), (A, A1), (B, B1), (C, C1),
                 (A1, B1), (B1, C1), (C1, D1), (D1, A1)):
        s.append(_ln(a, b, INK, 2.2))
    for a, b in ((D1, D), (D, A), (D, C)):
        s.append(_ln(a, b, INK, 2.0, "9 7"))
    s.append(_ln(E, C, MAG, 2.8, "9 8"))
    s.append(_dot(E[0], E[1]))
    s += [_txs(102, 27, "D", "1", "middle", 26),
          _txs(20, 82, "A", "1", "middle", 26),
          _txs(212, 118, "B", "1", "middle", 26),
          _txs(286, 21, "C", "1", "middle", 26),
          _tx(121, 226, "D", "middle", 26),
          _tx(27, 289, "A", "middle", 26),
          _tx(246, 288, "B", "middle", 26),
          _tx(314, 234, "C", "start", 26),
          _tx(217, 68, "E", "middle", 26)]
    return wrap(W, H, "".join(s), "复习参考题 第 8 题 正方体 ABCDA₁B₁C₁D₁", bg=None)


def s8sumq9() -> str:
    """复习参考题第 9 题：三棱锥 P-ABC，D 为 AB 中点、E 为 PB 中点，DE 为实线粉。

    AB、PB 走青色（原图强调的两条棱），AC 是被遮挡的黑虚线；D/E 都落在对应棱的中点
    （代回线段核对：D=(90,208)=AB 中点，E=(188,133)=PB 中点）。
    """
    W, H = 267, 261
    P, A, B, C = (227, 32), (31, 181), (149, 235), (229, 183)
    D = (90, 208)
    E = (188, 133)
    s = []
    s.append(_ln(P, A, INK, 2.3))
    s.append(_ln(P, C, INK, 2.3))
    s.append(_ln(B, C, INK, 2.3))
    s.append(_ln(A, C, INK, 2.0, "9 7"))
    s.append(_ln(P, B, CYAN, 2.8))
    s.append(_ln(A, B, CYAN, 2.8))
    s.append(_ln(D, E, MAG, 2.8))
    s += [_tx(226, 27, "P", "middle", 27),
          _tx(16, 205, "A", "middle", 27),
          _tx(146, 260, "B", "middle", 27),
          _tx(240, 191, "C", "start", 27),
          _tx(74, 239, "D", "middle", 27),
          _tx(198, 142, "E", "middle", 27)]
    return wrap(W, H, "".join(s), "复习参考题 第 9 题 三棱锥 P-ABC", bg=None)


def s8sumq11() -> str:
    """复习参考题第 11 题：四面体 A-BCD，M 在 AD 上，P 在 BM 上，Q 在 AC 上。

    青虚线 B→M、粉虚线 P→Q；BD 被遮挡走黑虚线。P=(162,166) 代回 BM 得 y=166，
    Q=(202,224) 代回 AC 得 x=202，都为交点。
    """
    W, H = 322, 308
    A, B, C, D = (283, 33), (31, 213), (174, 291), (283, 212)
    M, P, Q = (283, 123), (162, 166), (202, 224)
    s = []
    for a, b in ((A, B), (A, C), (A, D), (B, C), (C, D)):
        s.append(_ln(a, b, INK, 2.3))
    s.append(_ln(B, D, INK, 2.0, "9 7"))
    s.append(_ln(B, M, CYAN, 2.6, "9 7"))
    s.append(_ln(P, Q, MAG, 2.6, "8 7"))
    s += [_tx(283, 24, "A", "middle", 27),
          _tx(17, 219, "B", "middle", 27),
          _tx(174, 306, "C", "middle", 27),
          _tx(290, 222, "D", "start", 27),
          _tx(299, 132, "M", "middle", 27),
          _tx(151, 168, "P", "middle", 27),
          _tx(176, 248, "Q", "middle", 27)]
    return wrap(W, H, "".join(s), "复习参考题 第 11 题 四面体 A-BCD", bg=None)


def s8sumq12() -> str:
    """复习参考题第 12 题：正方体中平面 A₁BC₁ 与体对角线 B₁D 交于 H（△A₁C₁B 的重心）。

    斜二测：A₁(40,86) B₁(229,86) C₁(289,37) D₁(102,37)，底面同宽下移 186。三条粉线是
    平面 A₁BC₁ 的三边，四条青虚线是隐藏棱 + B₁D；H=(185,132) 与重心
    ((40+289+229)/3,(86+37+272)/3)=(186,132) 吻合，也在 B₁D 上。
    """
    W, H = 326, 286
    A, B, C, D = (40, 272), (229, 272), (289, 222), (102, 222)
    A1, B1, C1, D1 = (40, 86), (229, 86), (289, 37), (102, 37)
    HQ = (185, 132)
    s = []
    for a, b in ((A, B), (B, C), (A, A1), (B, B1), (C, C1),
                 (A1, B1), (B1, C1), (C1, D1), (D1, A1)):
        s.append(_ln(a, b, INK, 2.2))
    for a, b in ((D1, D), (D, A), (D, C), (B1, D)):
        s.append(_ln(a, b, CYAN, 2.2, "9 7"))
    for a, b in ((A1, C1), (A1, B), (B, C1)):
        s.append(_ln(a, b, MAG, 2.6))
    s.append(_dot(HQ[0], HQ[1], 3.8))
    s += [_txs(16, 86, "A", "1", "middle", 26),
          _txs(102, 27, "D", "1", "middle", 26),
          _txs(212, 77, "B", "1", "middle", 26),
          _txs(280, 16, "C", "1", "middle", 26),
          _tx(81, 228, "D", "middle", 26),
          _tx(167, 137, "H", "middle", 26),
          _tx(12, 278, "A", "middle", 26),
          _tx(232, 285, "B", "middle", 26),
          _tx(300, 233, "C", "start", 26)]
    return wrap(W, H, "".join(s), "复习参考题 第 12 题 正方体中的平面 A₁BC₁", bg=None)


def s8sumq13() -> str:
    """复习参考题第 13 题：三棱锥 P-ABC（∠ACB=90°，PA⊥底面），M 为 PB 中点。

    PA 竖直、M=(170,163) 为 PB 中点；AB 在底面被遮，走青虚线；AM 走粉虚线。
    """
    W, H = 342, 330
    P, A, B, C = (35, 70), (35, 257), (305, 256), (115, 307)
    M = (170, 163)
    s = []
    for a, b in ((P, A), (P, B), (P, C), (A, C), (B, C)):
        s.append(_ln(a, b, INK, 2.3))
    s.append(_ln(A, B, CYAN, 2.6, "9 7"))
    s.append(_ln(A, M, MAG, 2.6, "8 7"))
    s += [_tx(24, 73, "P", "middle", 27),
          _tx(22, 273, "A", "middle", 27),
          _tx(319, 269, "B", "middle", 27),
          _tx(115, 325, "C", "middle", 27),
          _tx(184, 154, "M", "middle", 27)]
    return wrap(W, H, "".join(s), "复习参考题 第 13 题 三棱锥 P-ABC", bg=None)


def s8sumq14() -> str:
    """复习参考题第 14 题：四棱锥 P-ABCD，M 为 PD 中点。

    底面用斜二测：A(31,151) B(94,196) C(278,195)，D=A+C-B=(215,150)——代回后 AD 为
    水平线、DC∥AB，与原图青虚线位置一致；M=(168,90) 是 PD 中点。
    """
    W, H = 298, 217
    P, A, B, C, D = (121, 31), (31, 151), (94, 196), (278, 195), (215, 150)
    M = (168, 90)
    s = []
    for a, b in ((P, A), (P, B), (P, C), (A, B), (B, C)):
        s.append(_ln(a, b, INK, 2.3))
    for a, b in ((A, D), (D, C), (P, D)):
        s.append(_ln(a, b, CYAN, 2.2, "9 7"))
    s.append(_ln(A, M, MAG, 2.4, "8 7"))
    s += [_tx(116, 27, "P", "middle", 26),
          _tx(17, 159, "A", "middle", 26),
          _tx(92, 216, "B", "middle", 26),
          _tx(280, 212, "C", "middle", 26),
          _tx(187, 148, "D", "middle", 26),
          _tx(146, 95, "M", "middle", 26)]
    return wrap(W, H, "".join(s), "复习参考题 第 14 题 四棱锥 P-ABCD", bg=None)


def s8sumq7() -> str:
    """复习参考题第 7 题：斜棱柱 ABCD-A′B′C′D′ 与它在平面 α 上的投影。

    顶面 ABCD 是平行四边形（A+C 与 B+D 都落在 (562,151)，实测差 2px），底面
    A′B′C′D′ 是压扁后的同形四边形——原图就是这样画的（投影到斜平面被压扁），
    不按严格平移重排，以保持与原图一致的观感。DD′ 与 D′C′ 走洋红虚线，α 上边
    被柱体挡住的一段（x 172→321）走黑虚线，其余三段实线。
    """
    W, H = 459, 296
    A, B, C, D = (201, 75), (313, 123), (362, 78), (248, 26)
    A2, B2, C2, D2 = (128, 253), (260, 248), (307, 204), (174, 204)
    s = []
    # 两块平涂：底面灰、顶面橙（左下列先画，顶面后画压在上层）
    s.append(_pg([A2, B2, C2, D2], SUM_GRY, 0, fill=SUM_GRY))
    s.append(_pg([A, B, C, D], SUM_ORG, 0, fill=SUM_ORG))
    # 平面 α：上边中段被柱体遮住
    s.append(_ln((135, 167), (10, 291), INK, 2.0))
    s.append(_ln((10, 291), (324, 291), INK, 2.0))
    s.append(_ln((449, 167), (324, 291), INK, 2.0))
    s.append(_ln((135, 167), (172, 167), INK, 2.0))
    s.append(_ln((172, 167), (321, 167), INK, 1.9, "9 7"))
    s.append(_ln((321, 167), (449, 167), INK, 2.0))
    # 柱体侧棱与底面
    for a, b in ((A, A2), (B, B2), (C, C2)):
        s.append(_ln(a, b, INK, 2.3))
    s.append(_ln(D, D2, MAG, 2.6, "8 6"))
    s.append(_ln(A2, B2, INK, 2.4))
    s.append(_ln(B2, C2, INK, 2.2))
    s.append(_ln(A2, D2, INK, 1.7))
    s.append(_ln(D2, C2, MAG, 2.6, "8 6"))
    # 顶面四边
    for a, b in ((A, B), (B, C), (C, D), (D, A)):
        s.append(_ln(a, b, INK, 2.3))
    s += [_tx(239, 27, "D", "middle", 27),
          _tx(184, 76, "A", "middle", 27),
          _tx(377, 78, "C", "middle", 27),
          _tx(311, 114, "B", "middle", 27),
          _tx(104, 256, "A\u2032", "middle", 27),
          _tx(272, 270, "B\u2032", "middle", 27),
          _tx(327, 204, "C\u2032", "start", 27),
          _tx(196, 192, "D\u2032", "middle", 27),
          _tx(44, 283, "\u03b1", "middle", 28)]
    return wrap(W, H, "".join(s), "复习参考题 第 7 题 斜棱柱在平面 α 上的投影", bg=None)


X2_FRONT = "#d25942"  # 8.3 习题第 2 题：4×4×4 小正方体堆的三面主色（原图为渲染图，取中位色）
X2_TOP = "#e4785c"
X2_RIGHT = "#b72930"
X2_LINE = "#3a1c19"

X6_FRONT = "#d8bb9a"  # 8.3 习题第 6 题：烟筒（正四棱台＋正四棱柱）各面平涂色，原图实测
X6_SIDE = "#c2a385"
X6_DEEP = "#b79170"
X6_LINE = "#211f1e"

X3_CREAM = "#fdf0ce"  # 8.3 习题第 4 题：圆锥侧面平涂（原图实测 253,240,206）
X3_CYAN = "#23a8d8"   # 第 3/4 题的青色虚线（水的远棱、圆柱侧壁与椭圆），原图实测 39,168,216
X3_MAG = "#c21a6e"    # 第 4 题的轴线洋红，原图实测 194,24,113


def s83x2() -> str:
    """习题第 2 题：棱长 4 的正方体由 64 个单位小正方体拼成（三面各 4×4 分格）。

    原图是带高光的 3D 渲染，页面只按 141px 显示，高光在那里根本看不见；
    按三面中位色平涂 + 分格线重画，分格本身就是这道题要数的信息。
    前脸 x 6..190 / y 72..255，纵深向量 (64,−66)，三面各 4 等分。
    """
    W, H = 262, 264
    x0, x1, y0, y1 = 6, 190, 72, 255
    DX, DY = 64, -66
    N = 4
    ddx, ddy = DX / float(N), DY / float(N)
    w, h = (x1 - x0) / float(N), (y1 - y0) / float(N)
    L = 2.8
    s = []

    def L4(pts, fill):
        s.append(_pg(pts, "none", 0, fill))

    # 三面平涂（先填后描）
    L4([(x0, y0), (x1, y0), (x1 + DX, y0 + DY), (x0 + DX, y0 + DY)], X2_TOP)
    L4([(x1, y0), (x1 + DX, y0 + DY), (x1 + DX, y1 + DY), (x1, y1)], X2_RIGHT)
    L4([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], X2_FRONT)

    def ln(a, b):
        s.append(_ln(a, b, X2_LINE, L))

    # 前脸分格
    for i in range(1, N):
        ln((x0 + i * w, y0), (x0 + i * w, y1))
        ln((x0, y0 + i * h), (x1, y0 + i * h))
    # 顶面分格：沿纵深方向（横向 4 条）＋沿前棱方向（3 条）
    for i in range(1, N):
        ln((x0 + i * w, y0), (x0 + i * w + DX, y0 + DY))
        ln((x0 + i * ddx, y0 + i * ddy), (x1 + i * ddx, y0 + i * ddy))
    # 右侧面分格：沿纵深方向（纵向 4 条）＋竖分格（3 条）
    for i in range(1, N):
        ln((x1, y0 + i * h), (x1 + DX, y0 + i * h + DY))
        ln((x1 + i * ddx, y0 + i * ddy), (x1 + i * ddx, y1 + i * ddy))
    # 外轮廓
    s.append(_pg([(x0, y0), (x1, y0), (x1 + DX, y0 + DY), (x0 + DX, y0 + DY)],
                 X2_LINE, L))
    s.append(_pg([(x1, y0), (x1 + DX, y0 + DY), (x1 + DX, y1 + DY), (x1, y1)],
                 X2_LINE, L))
    s.append(_pg([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], X2_LINE, L))
    return wrap(W, H, "".join(s), "习题第 2 题 4×4×4 小正方体")


def s83x1x2() -> str:
    """习题第 1、2 题：左「菱形 AECF 内一点 B 连成四块、D 为虚线交点」，右「正方体过三顶点的截面」。

    两题共用一张裁图，图内的「（第 1 题）（第 2 题）」是书里印在图下的，裁图时一起进来了，
    页面上没有 figcap，所以这里仍用黑字画在图内，保持版面不变。
    左图实测：E(175,30) A(27,150) C(319,182) F(174,299) B(123.5,181.5) D(228,149)；
    实线 8 条（菱形四边 + E–B、B–C、A–B、B–F），蓝虚线 4 条（A–D 水平、D–C、E–D、D–F），
    虚线一个周期 24px（12 亮 12 暗）；书里 C–F 与 A–F 不在同一点收口（差 5px），取中间值单点收口。
    右图：前脸 (542.5,130)-(702,130)-(702,332)-(542.5,332)，纵深向量 (50.5,−52)；
    截面三角形为前上左顶点、后上右顶点、前下右顶点三点连线，浅蓝平涂 + 蓝边。
    """
    W, H = 758, 397
    LWX = 2.5
    DK = "12 12"
    s = []

    def ln(a, b, color=INK, lw=LWX, dash=None):
        s.append(_ln(a, b, color, lw, dash))

    # ---- 左：第 1 题
    E1, A1, C1, F1, B1, D1 = (175, 30), (27, 150), (319, 182), (174, 299), (123.5, 181.5), (228, 149)
    for a, b in ((A1, E1), (E1, C1), (C1, F1), (F1, A1),
                 (E1, B1), (B1, C1), (A1, B1), (B1, F1)):
        ln(a, b, INK, 2.5)
    for a, b in ((A1, D1), (D1, C1), (E1, D1), (D1, F1)):
        ln(a, b, LINE_BLUE, 2.4, DK)
    s += [_tx(175.5, 22, "E", "middle", 28),
          _tx(12, 155, "A", "middle", 28),
          _tx(340, 190, "C", "middle", 28),
          _tx(169, 329, "F", "middle", 28),
          _tx(110, 207, "B", "middle", 28),
          _tx(245.5, 144, "D", "middle", 28)]

    # ---- 右：第 2 题（正方体 + 截面）
    # 前后两面各自的四点实测：前脸 159.5×202，后面 160×204，纵深 (50,−52)（书里略有出入，按书照抄）
    P = [(542.5, 130.0), (702.0, 130.0), (702.0, 332.0), (542.5, 332.0)]
    Q = [(592.5, 78.0), (752.5, 78.0), (752.5, 282.0), (592.5, 282.0)]
    tri = [P[0], Q[1], P[2]]
    s.append(_pg(tri, "none", 0, SUM_BLUE))
    # 可见棱
    for a, b in ((P[0], P[1]), (P[1], P[2]), (P[2], P[3]), (P[3], P[0]),
                 (P[0], Q[0]), (Q[0], Q[1]), (Q[1], P[1]),
                 (Q[1], Q[2]), (P[2], Q[2])):
        ln(a, b, INK, LWX)
    # 隐藏棱（虚线）
    for a, b in ((Q[0], Q[3]), (Q[3], Q[2]), (P[3], Q[3])):
        ln(a, b, INK, LWX, "11 13")
    # 截面三角形的蓝色边
    for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
        ln(a, b, LINE_BLUE, 3.0)

    s += [_tx(177, 388, "\uff08\u7b2c 1 \u9898\uff09", "middle", 31, False),
          _tx(649, 388, "\uff08\u7b2c 2 \u9898\uff09", "middle", 31, False)]
    return wrap(W, H, "".join(s), "习题第 1、2 题")


def s83x6() -> str:
    """习题第 6 题：烟筒（下部正四棱台、上部正四棱柱），带 40/80/10/50 四个尺寸。

    原图 `s83-x6x7.webp` 把第 6 题和第 7 题（六角螺母**照片**）印在同一张裁图里，
    照片那半不能矢量，所以在这里按题号拆开：本图只取左半（原图 x 0..300、y 0..340），
    右半另存 `s83-x7.webp`。拆分后两半的显示宽按各自 viewBox/像素宽算，与原图同比例。

    实测（原图 1x 坐标）：棱柱前脸 x 50.8..163.5、y 46..269，纵深向量 (39.5,−38)；
    棱台上底＝棱柱下底，下底边 50 是上底边 40 的 1.25 倍（实测 140.6 / 112.7），
    垂直方向再下移 22px，四个侧面按此生成，不逐点手写。
    """
    W, H = 300, 340
    LWP, LWF = 2.6, 3.2
    s = []

    FTL, FTR = (50.8, 46.0), (163.5, 46.0)
    FBL, FBR = (50.8, 269.0), (163.5, 269.0)
    BTL, BTR, BBL, BBR = (90.3, 8.0), (203.0, 8.0), (90.3, 231.0), (203.0, 231.0)
    S1, S2, S3, S4 = (37.0, 292.0), (177.6, 292.0), (78.0, 254.0), (217.0, 254.0)

    # 着色面（先铺，再压线）
    s.append(_pg([FTL, FTR, BTR, BTL], "none", 0, SUM_BEI))
    s.append(_pg([FTL, FTR, FBR, FBL], "none", 0, X6_FRONT))
    s.append(_pg([FTR, BTR, BBR, FBR], "none", 0, X6_SIDE))
    s.append(_pg([FBL, FBR, S2, S1], "none", 0, X6_SIDE))
    s.append(_pg([FBR, BBR, S4, S2], "none", 0, X6_DEEP))

    # 棱柱可见棱
    for a, b in ((FTL, FTR), (FTR, BTR), (BTR, BTL), (BTL, FTL),
                 (FTL, FBL), (FTR, FBR), (FBR, FBL),
                 (BTR, BBR), (BBR, FBR)):
        s.append(_ln(a, b, X6_LINE, LWP))
    # 棱柱被挡的三条棱：青虚线（原图就是蓝虚线）
    for a, b in ((BTL, BBL), (BBL, BBR), (FBL, BBL)):
        s.append(_ln(a, b, LINE_BLUE, 2.8, "9 7"))
    # 棱台可见棱
    for a, b in ((FBL, S1), (FBR, S2), (BBR, S4), (S1, S2), (S2, S4)):
        s.append(_ln(a, b, X6_LINE, LWF))
    # 棱台被挡的三条棱：黑虚线
    for a, b in ((BBL, S3), (S3, S4), (S1, S3)):
        s.append(_ln(a, b, X6_LINE, 2.6, "8 7"))

    # ── 尺寸标注（蓝色，两端实心小箭头）
    def dim(a, b, ext=(), text=None, fs=30, rot=0, tp=(0, 0)):
        s.append(_ln(a, b, LINE_BLUE, 1.5))
        for p, q in ext:
            s.append(_ln(p, q, LINE_BLUE, 1.0))
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        s.append(_arr(b[0], b[1], ang, LINE_BLUE, 9.5))
        s.append(_arr(a[0], a[1], ang + 180, LINE_BLUE, 9.5))
        if text:
            if rot:
                s.append(_txr(tp[0], tp[1], text, fs, rot))
            else:
                s.append(_tx(tp[0], tp[1], text, "middle", fs, False))

    # 40：量顶面的纵深边（界线是两条水平短线）
    dim((30, 42), (66, 4), [((42, 3), (88, 3)), ((7, 43), (47, 43))],
        "40", 30, -47, (33.5, 24))
    # 80：量棱柱的高
    dim((228.5, 228), (228.5, 6), [((205, 4), (248, 4)), ((206, 228), (248, 228))],
        "80", 30, 90, (217, 117.5))
    # 10：量棱台的高（界线垂直于侧棱）
    dim((41, 264), (30, 281), [((32, 257), (49, 267)), ((19, 282), (36, 292))],
        "10", 30, -42, (19.5, 272))
    # 50：量棱台下底边长（尺寸线被数字压断）
    s.append(_ln((37, 315), (88, 315), LINE_BLUE, 1.5))
    s.append(_ln((128, 315), (177, 315), LINE_BLUE, 1.5))
    s.append(_ln((37, 292), (37, 335), LINE_BLUE, 1.0))
    s.append(_ln((177, 292), (177, 335), LINE_BLUE, 1.0))
    s.append(_arr(37, 315, 180, LINE_BLUE, 9.5))
    s.append(_arr(177, 315, 0, LINE_BLUE, 9.5))
    s.append(_tx(107, 326, "50", "middle", 30, False))

    return wrap(W, H, "".join(s), "习题第 6 题 烟筒（正四棱台＋正四棱柱）")


def s83x3x4() -> str:
    """习题第 3、4 题：左「直三棱柱盛水」＋ 右「圆锥挖去圆柱」的共用裁图改纯 SVG。

    原图 `s83-x3x4.webp`（877×384）是一张共用裁图，两个题注「（第 3 题）」「（第 4 题）」
    也烤在位图里（页面是 `band(127,78,96,524,232,"…")`，没传 `cap_text`）。两幅都是线稿＋
    平涂，直接按原坐标重画成一张 SVG，页面仍是一个 `band`，显示宽 474px 不变。

    第 3 题：三棱柱 ABC-A₁B₁C₁ 横放，面 AA₁B₁B 水平（水就盛在这个面上），水面过 AC、BC、
    A₁C₁、B₁C₁ 的中点。实测顶点 A(26,298.5) A₁(300,298.5) C(65.7,111.5) C₁(341,111.5)
    B(83,230.5) B₁(356,230.5)——四个中点代回去共面（近边 M_AC-M_A₁C₁ 水平、远边与它平行），
    与题干「水面恰好过这四个中点」自洽。水面的近边落在前脸 CC₁A₁A 上（实线），远边和左边
    被体挡住（青虚线），右边落在右端面 A₁B₁C₁ 上（实线）。

    第 4 题：圆锥 P-O，P(744,22.5)、底面椭圆心 (743.5,280.5) rx=126.5 ry=40.5；过 PO 中点
    O′(744,151.5) 的截面为底面挖去圆柱，圆柱投影半径 65、上下椭圆 ry=20.8（=40.5×65/126.5），
    侧壁与上下椭圆都画青虚线（都在圆锥里，被挡）。两条母线按书里的画法连到椭圆的左右极点。
    圆锥后半个底弧黑虚线，轴线洋红虚线并在 O 处折向右侧极点。
    """
    W, H = 877, 384
    s = []

    def _half(cx, cy, rx, ry, a0, a1, n=48):
        return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
                for i in range(n + 1)]

    # ══ 第 3 题：三棱柱盛水
    A, A1 = (26.0, 298.5), (300.0, 298.5)
    C, C1 = (65.7, 111.5), (341.0, 111.5)
    B, B1 = (83.0, 230.5), (356.0, 230.5)
    MAC = ((A[0] + C[0]) / 2.0, (A[1] + C[1]) / 2.0)          # 46, 205
    MA1C1 = ((A1[0] + C1[0]) / 2.0, (A1[1] + C1[1]) / 2.0)    # 320.5, 205
    MBC = ((B[0] + C[0]) / 2.0, (B[1] + C[1]) / 2.0)          # 74.4, 171
    MB1C1 = ((B1[0] + C1[0]) / 2.0, (B1[1] + C1[1]) / 2.0)    # 348.5, 171

    # 水的三块：水面（近边到远边的平行四边形）、前脸水面以下、右端面水面以下
    s.append(_pg([MAC, MA1C1, MB1C1, MBC], SUM_BLUE, 0, fill=SUM_BLUE))
    s.append(_pg([MAC, MA1C1, A1, A], SUM_BLUE, 0, fill=SUM_BLUE))
    s.append(_pg([MA1C1, MB1C1, B1, A1], SUM_BLUE, 0, fill=SUM_BLUE))

    for a, b in ((C, C1), (C, A), (C1, A1), (C1, B1), (B1, A1), (A, A1),
                 (MAC, MA1C1), (MA1C1, MB1C1)):
        s.append(_ln(a, b, INK, 2.6))
    for a, b in ((C, B), (A, B), (B, B1), (MBC, MB1C1), (MBC, MAC)):
        s.append(_ln(a, b, X3_CYAN, 2.4, "13 9"))

    s.append(_tx(53, 119, "C", "middle", 30))
    s.append(_txs(362, 122, "C", "1", "middle", 30, dy=3, subfs=21))
    s.append(_tx(70, 236, "B", "middle", 30))
    s.append(_txs(377, 241, "B", "1", "middle", 30, dy=3, subfs=21))
    s.append(_tx(14, 313, "A", "middle", 30))
    s.append(_txs(314, 314, "A", "1", "middle", 30, dy=3, subfs=21))

    # ══ 第 4 题：圆锥挖去圆柱
    P, O, Op = (744.0, 22.5), (744.0, 280.5), (744.0, 151.5)
    CX, CY, RX, RY = 743.5, 280.5, 126.5, 40.5
    LCX, RCX = 679.0, 809.0          # 圆柱两壁
    CRX, CRY = 65.0, 20.8            # 圆柱椭圆

    # 圆锥：底面椭圆整块米黄 + 母线围出的侧面
    s.append(_ellfill(CX, CY, RX, RY, X3_CREAM))
    s.append(_pg([P] + _half(CX, CY, RX, RY, 0, 180), X3_CREAM, 0, fill=X3_CREAM))
    # 圆柱：上椭圆整块灰 + 两壁围出的内壁
    s.append(_ellfill(744, 151.5, CRX, CRY, SUM_GRY))
    s.append(_pg([(LCX, 151.5), (RCX, 151.5)] + _half(744, 280.5, CRX, CRY, 0, 180),
                 SUM_GRY, 0, fill=SUM_GRY))

    s.append(_arc(CX, CY, RX, RY, 0, 180, INK, 2.8))            # 底面椭圆前弧
    s.append(_arc(CX, CY, RX, RY, 180, 360, INK, 2.6, "9 8"))   # 后弧被圆柱挡住
    s.append(_ln(P, (CX - RX, CY), INK, 2.8))
    s.append(_ln(P, (CX + RX, CY), INK, 2.8))
    s.append(_arc(744, 151.5, CRX, CRY, 0, 180, X3_CYAN, 2.6))
    s.append(_arc(744, 151.5, CRX, CRY, 180, 360, X3_CYAN, 2.4, "10 8"))
    s.append(_arc(744, 280.5, CRX, CRY, 0, 180, X3_CYAN, 2.4, "10 8"))
    s.append(_arc(744, 280.5, CRX, CRY, 180, 360, X3_CYAN, 2.4, "10 8"))
    s.append(_ln((LCX, 151.5), (LCX, 280.5), X3_CYAN, 2.4, "10 8"))
    s.append(_ln((RCX, 151.5), (RCX, 280.5), X3_CYAN, 2.4, "10 8"))
    s.append(_ln(P, O, X3_MAG, 2.4, "10 7"))
    s.append(_ln(O, (CX + RX, CY), X3_MAG, 2.4, "10 7"))
    s.append(_dot(744, 151.5, 3.6))
    s.append(_dot(744, 280.5, 3.6))

    s.append(_tx(731, 22, "P", "middle", 30))
    s.append(_tx(723, 163, "O′", "middle", 30))
    s.append(_tx(723, 292, "O", "middle", 30))

    # ══ 两个题注（烤在位图里的，按原位置重排）
    s.append(_tx(205.5, 375, "（第 3 题）", "middle", 29, False))
    s.append(_tx(744, 375, "（第 4 题）", "middle", 29, False))

    return wrap(W, H, "".join(s), "习题第 3 题 直三棱柱盛水 / 第 4 题 圆锥挖去圆柱")


def s83x9() -> str:
    """习题第 9 题：奖杯的三视图（原图 `s83-x9.webp`，699×847 整张裁图）。

    三个视图＋十处尺寸标注＋三个视图名＋题注全都烤在这张位图里，图里没有照片/手绘/
    分式，属 A 类：按原坐标整张重画成一张 SVG。页面仍是**一个 band**、仍是 `width:377px`
    （`wof` 对 viewBox 宽算出的值不变），版面零改动。

    量出来的结构与尺寸（三个视图按约 14.6px/单位等比例画，最大偏差 ≤3px，照原坐标走不"修正"）：
      正视：立壁 8×20 矩形 (183.5,61)-(300.5,355.5)，球 d=4 圆心 (242,34.5) r=29，
            底托梯形 上边 y=356 跨 166..319、下边 y=385 跨 96..389（高 2）。
      侧视：立壁 4 宽 (549..608)×(63..355.5)，球 (578.5,34) r=29.4，
            底托 上边 y=356 跨 516..639、下边 y=384.5 跨 462..694（深 16）。
      俯视：外框 20×16 (97.5,512)-(389.5,745.5)；底托上面 10×8 (171,570.5)-(316.5,687.5)；
            立壁 8×4 (185.5,600)-(302.5,657.5)；球 d=4 圆心 (243.5,628.75) r=28.75；
            四条棱线连外框四角与 10×8 四角。

    尺寸标注全照原图：左栏 4/20/2 竖排（数字转 −90°、尺寸线在数字处断开，2 太窄所以两端
    箭头都画在段外），正视图里的 8 与侧视图里的 4 是横排、数字在尺寸线下方，俯视图上方
    20 的数字在线上方、10 的在下方，左侧 16/8 竖排。

    原书用的是窄体字，数字用 `textLength` 压到实测宽度，否则 Times 会宽出 30%、
    在 0.54 的显示比例下一眼看出胖。字位误差按墨迹盒实测收到 ≤2px。
    """
    W, H = 699, 847
    s = []
    BL, LW_ = X3_CYAN, 2.2          # 三视图线稿：蓝色细线（原图采样 #21a6d6）
    TK, TL = "#555", 1.1            # 界线（引出短线）比尺寸线浅一档
    AS = 13                         # 箭头尺寸（实测箭头长 12、半宽 4.5）

    def tick(x0, y0, x1, y1):
        s.append(_ln((x0, y0), (x1, y1), TK, TL))

    def seg(x0, y0, x1, y1):
        s.append(_ln((x0, y0), (x1, y1), INK, 1.9))

    def num(x, y, t, tl, fs=31):
        """横排尺寸数字：textLength 压成原书窄体宽度。"""
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" '
                 'font-family="Times New Roman,serif" textLength="%.1f" lengthAdjust="spacingAndGlyphs" '
                 'fill="#111" stroke="#fff" stroke-width="3" paint-order="stroke">%s</text>'
                 % (x, y, fs, tl, t))

    def rnum(x, y, t, tl, fs=32):
        """竖排尺寸数字（转 −90°），白描边压断尺寸线。"""
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-size="%d" '
                 'font-family="Times New Roman,serif" textLength="%.1f" lengthAdjust="spacingAndGlyphs" '
                 'transform="rotate(-90 %.1f %.1f)" fill="#111" stroke="#fff" stroke-width="3.4" '
                 'paint-order="stroke">%s</text>' % (x, y, fs, tl, x, y, t))

    # ── 正视图
    s.append(_pg([(183.5, 61), (300.5, 61), (300.5, 355.5), (183.5, 355.5)], BL, LW_))
    s.append(_arc(242, 34.5, 29.0, 29.0, 0, 360, BL, LW_))
    s.append(_pg([(166, 356), (96.3, 385), (389, 385), (319, 356)], BL, LW_))

    # ── 侧视图
    s.append(_pg([(549, 63), (608, 63), (608, 355.5), (549, 355.5)], BL, LW_))
    s.append(_arc(578.5, 34, 29.4, 29.4, 0, 360, BL, LW_))
    s.append(_pg([(516, 356), (462, 384.5), (694, 384.5), (639, 356)], BL, LW_))

    # ── 俯视图
    s.append(_pg([(97.5, 512), (389.5, 512), (389.5, 745.5), (97.5, 745.5)], BL, LW_))
    s.append(_pg([(171, 570.5), (316.5, 570.5), (316.5, 687.5), (171, 687.5)], BL, LW_))
    s.append(_pg([(185.5, 600), (302.5, 600), (302.5, 657.5), (185.5, 657.5)], BL, LW_))
    s.append(_arc(243.5, 628.75, 28.75, 28.75, 0, 360, BL, LW_))
    for a, b in (((97.5, 512), (171, 570.5)), ((389.5, 512), (316.5, 570.5)),
                 ((97.5, 745.5), (171, 687.5)), ((389.5, 745.5), (316.5, 687.5))):
        s.append(_ln(a, b, BL, LW_))

    # ── 正视图左栏：4 / 20 / 2（数字转 −90°，尺寸线在数字处断开）
    for ty in (5, 61.5, 355, 385):
        tick(19, ty, 81, ty)
    seg(51.5, 5, 51.5, 26)
    seg(51.5, 46, 51.5, 61.5)
    s.append(_arr(51.5, 5, 270, INK, AS))
    s.append(_arr(51.5, 61.5, 90, INK, AS))
    rnum(59, 35, "4", 14)
    seg(51.5, 61.5, 51.5, 173)
    seg(51.5, 239, 51.5, 355)
    s.append(_arr(51.5, 61.5, 270, INK, AS))
    s.append(_arr(51.5, 355, 90, INK, AS))
    rnum(58, 210, "20", 32)
    s.append(_arr(51.5, 385, 270, INK, AS))
    rnum(61.5, 371, "2", 12)

    # ── 正视图里的 8、侧视图里的 4（横排，数字在尺寸线下方）
    seg(184, 117, 300, 117)
    s.append(_arr(184, 117, 180, INK, AS))
    s.append(_arr(300, 117, 0, INK, AS))
    s.append(_tx(241, 148.5, "8", "middle", 31, False))
    seg(550, 117, 607, 117)
    s.append(_arr(550, 117, 180, INK, AS))
    s.append(_arr(607, 117, 0, INK, AS))
    num(579.5, 149, "4", 15)

    # ── 俯视图上方 20 / 10
    tick(98.75, 450, 98.75, 470)
    tick(389.5, 450, 389.5, 470)
    seg(99, 459.5, 226, 459.5)
    seg(260, 459.5, 389, 459.5)
    s.append(_arr(99, 459.5, 180, INK, AS))
    s.append(_arr(389, 459.5, 0, INK, AS))
    num(244.5, 466.5, "20", 27)
    tick(171, 484, 171, 503)
    tick(316.5, 484, 316.5, 503)
    seg(172.5, 494.5, 227, 494.5)
    seg(257, 494.5, 315.5, 494.5)
    s.append(_arr(171, 494.5, 180, INK, AS))
    s.append(_arr(316.5, 494.5, 0, INK, AS))
    num(240, 504.5, "10", 25)

    # ── 俯视图左侧 16 / 8（数字转 −90°）
    tick(4, 512, 44, 512)
    tick(4, 745.5, 44, 745.5)
    seg(24, 512, 24, 607.5)
    seg(24, 650.5, 24, 745.5)
    s.append(_arr(24, 512, 270, INK, AS))
    s.append(_arr(24, 745.5, 90, INK, AS))
    rnum(30, 626, "16", 32)
    tick(49, 570.5, 82, 570.5)
    tick(49, 687.5, 82, 687.5)
    seg(64, 570.5, 64, 618)
    seg(64, 641, 64, 687.5)
    s.append(_arr(64, 570.5, 270, INK, AS))
    s.append(_arr(64, 687.5, 90, INK, AS))
    rnum(73, 627.5, "8", 12.5)

    # ── 视图名与题注
    s.append(_tx(248.5, 423, "正视图", "middle", 31, False))
    s.append(_tx(580.5, 423.5, "侧视图", "middle", 31, False))
    s.append(_tx(246, 791, "俯视图", "middle", 31, False))
    s.append(_tx(352, 839, "（第 9 题）", "middle", 31, False))

    return wrap(W, H, "".join(s), "习题第 9 题 奖杯的三视图")


# ------------------------------------------------------------------ 图 8.3-5 球面小网格与小锥体
S835_FILL = "#aae0f9"   # 球面平涂（原图实测 170,224,249，与 SUM_BLUE 同值）
S835_LINE = "#41c7f4"   # 球轮廓与经线/纬线（原图实测 65,199,244，比轮廓线蓝得多）
S835_MAG = "#ec008b"    # 洋红：小四边 ABCD、四条虚线、右侧剖开的小锥体（原图实测 236,0,139）

# 球面上的经线/纬线：原图这层是**手绘感的椭球网格**，按理想正交投影拟合残差 3–20px（形状对
# 不上），所以不参数化，改为按 PDF 原页 6× 渲染逐条描线（步进 3–6px、断口跳 7–40px），
# 再 RDP 简化成折线；坐标已换算到本图 SVG 单位（1 单位 = 2px@6×）。共 34 条：
# 11 条纬线 + 13 条经线，另有极区/贴轮廓的短段。
S835_GRID = (
    "77.8 104.0 93.4 68.1 101.1 55.6 130.5 26.0 140.9 18.1 152.5 12.5 180.9 4.4 194.0 4.2 209.0 8.1 227.0 9.3 258.9 20.0 286.2 32.3 304.6 45.0 325.0 65.4 349.0 96.1 358.0 111.7 371.9 153.0 375.1 174.0 375.3 208.5 372.2 229.5 358.5 271.1 349.0 287.9 327.0 316.3 299.8 342.5 283.8 352.8 259.7 363.5 232.5 373.0 223.5 375.1 208.5 375.9 193.5 379.8 184.5 379.8 167.2 375.0 152.7 365.5 135.5 348.2 124.3 331.4 108.5 292.5 100.1 267.0 99.0 257.2",
    "134.4 22.5 151.1 13.0 175.0 5.6 186.6 4.0 195.5 4.4 210.5 8.3 227.0 9.3 250.8 17.0 275.7 26.6 283.6 42.5 303.5 63.9 323.1 91.1 331.0 107.3 341.7 140.0 346.8 168.3 346.9 210.0 343.3 237.0 333.0 267.9 322.1 294.6 314.4 304.6 307.0 317.6 273.2 351.0 260.3 359.5 247.0 364.3 214.0 366.2 200.5 368.4 179.8 368.3 132.0 362.5 117.2 357.8 107.7 351.5 89.5 334.5 74.5 319.4 62.4 304.3 36.8 294.5 31.7 290.1 19.0 262.1 7.8 229.0 4.6 205.0 4.6 175.8",
    "223.8 11.2 200.6 4.6 186.0 4.2 171.0 8.1 151.5 9.6 117.3 21.6 93.8 32.3 74.3 46.0 53.0 67.6 33.0 92.6 21.5 112.7 9.5 148.0 4.5 179.5 4.6 205.0 8.1 230.5 19.0 262.1 30.3 287.4 49.1 313.4 70.1 334.5 91.9 350.4 115.0 362.3 149.5 373.8 172.0 375.9 187.0 379.8 203.0 378.4 217.7 372.3 229.5 363.5 244.5 348.3 251.9 338.1 266.4 309.0 279.2 270.0 284.7 240.0 287.0 195.0 286.7 160.5 282.5 129.8",
    "330.8 110.2 318.1 82.1 304.5 62.9 284.5 42.1 256.1 22.1 246.5 17.5 210.5 6.4 168.5 6.5 146.2 13.5 118.9 24.6 103.6 35.5 82.5 56.7 62.5 82.1 52.6 99.3 35.4 153.1 32.1 182.7 34.3 199.1 34.5 224.5 40.0 250.0 48.5 275.3 56.0 291.2 78.5 322.5 106.1 350.5 123.0 361.3 161.5 375.5 175.0 378.0 212.5 376.9 233.4 369.1 253.9 353.5 274.5 333.4 283.9 320.4 297.5 294.4 311.0 254.0 313.5 242.8",
    "14.2 133.8 8.7 151.0 4.7 175.0 4.6 205.0 7.3 226.0 21.1 267.3 31.0 288.9 36.6 294.5 89.5 313.4 140.5 324.5 167.5 327.5 235.0 326.2 263.5 321.2 307.7 306.9 338.6 303.8 349.0 288.8 362.5 258.4 371.9 230.5 375.4 205.0 375.3 175.0 371.3 151.0 359.5 115.2 351.9 100.0 334.0 75.8 320.0 60.0 303.4 44.0 283.4 30.8 258.9 20.0 225.5 9.0 210.5 8.3 195.5 4.4 186.6 4.0 178.0 4.9 159.2 10.2",
    "22.5 110.6 10.5 143.5 5.5 169.0 5.1 211.0 9.4 236.5 13.5 251.4 18.1 256.6 30.4 262.5 103.0 285.4 128.5 290.0 161.1 293.5 222.5 293.0 251.0 290.0 285.5 283.0 330.8 269.0 353.6 258.8 363.3 252.5 368.4 245.1 374.4 215.0 374.9 171.5 370.8 149.0 360.0 116.2 354.1 103.9 347.0 92.7 328.0 68.7 306.9 47.0 287.6 33.1 258.9 20.0 231.5 10.5 186.6 4.0 175.0 5.6 151.8 12.8",
    "68.2 250.8 62.7 218.5 62.5 190.0 63.7 158.5 68.5 131.5 80.5 96.9 95.7 63.8 107.0 49.0 138.0 20.0 147.2 14.5 160.0 10.0 178.0 4.9 186.6 4.0 195.5 4.4 210.5 8.3 227.0 9.3 246.5 15.5 275.7 26.6 283.6 42.5 311.6 72.4 317.3 80.7 329.5 107.1 342.0 142.5 347.0 175.5 346.8 215.7 342.3 241.0 329.0 281.1 320.0 298.0 299.0 325.4 279.0 346.0 266.0 356.0 254.5 362.0 244.0 364.8 214.0 366.2 199.0 368.5 179.8 368.3 135.8 363.0",
    "71.8 261.2 66.8 245.5 62.5 214.0 63.6 160.0 67.6 134.5 80.5 96.9 95.7 63.8 107.0 49.0 135.2 22.0 149.7 13.5 180.9 4.4 194.0 4.2 209.0 8.1 227.0 9.3 258.9 20.0 286.2 32.3 312.0 51.2 328.0 67.0 348.5 94.2 360.9 119.0 372.0 153.5 375.0 176.0 374.7 213.5 370.4 237.5 359.5 269.2 351.0 284.5 327.0 316.3 305.9 337.5 288.1 350.4 259.7 363.5 232.5 373.0 188.2 380.0",
    "106.8 96.8 100.2 117.0 93.2 162.0 93.0 195.0 95.5 241.5 101.0 270.0 111.5 300.9 123.6 329.9 135.5 348.4 149.5 363.0 165.0 373.9 183.5 379.6 194.0 379.8 210.5 375.6 230.0 373.9 264.5 362.4 287.8 350.6 313.9 331.0 330.0 314.8 340.0 302.3 351.2 284.9 364.0 254.4 372.7 226.0 375.5 203.5 375.1 173.5 370.9 149.5 358.5 112.7 348.0 94.0 328.0 68.7 306.9 47.0 287.6 33.1 258.9 20.0 231.5 10.5 209.0 8.1 197.0 4.7 188.8 4.0",
    "201.2 4.6 186.0 4.2 171.0 8.1 151.5 9.6 118.6 21.0 93.8 32.3 76.7 44.0 61.0 59.0 45.0 77.1 26.5 102.8 20.5 115.2 8.7 151.0 4.7 175.0 4.5 203.5 7.8 229.0 14.0 248.5 29.6 286.2 34.4 293.1 61.6 304.6 107.5 318.1 155.5 326.3 184.0 327.5 225.7 327.3 252.5 323.2 279.5 317.0 315.2 305.0 334.4 296.4 346.6 288.9 351.8 283.9 362.5 258.4 372.2 229.0 375.4 205.0 375.3 175.0 371.3 151.0 365.8 133.8",
    "202.8 4.9 187.5 4.1 171.0 8.1 151.5 9.6 118.6 21.0 93.8 32.3 76.7 44.0 61.0 59.0 45.0 77.1 27.3 101.4 20.5 115.2 8.7 151.0 4.7 175.0 4.5 203.5 9.0 233.5 20.5 265.9 32.5 291.2 36.8 294.5 61.6 303.7 86.5 331.5 106.1 350.5 120.1 359.9 141.3 368.5 166.0 376.8 175.0 378.0 209.5 377.6 233.4 369.1 260.5 347.5 274.5 333.4 282.3 323.1 296.9 295.9 311.0 254.0 316.3 225.5 317.5 194.0 317.4 165.5 311.8 133.2",
    "223.8 11.2 202.0 4.9 189.0 4.0 171.0 8.1 153.0 9.3 133.5 15.5 113.4 23.3 89.5 35.0 73.1 47.0 50.0 71.1 31.0 95.5 20.5 114.7 9.6 146.5 5.5 169.0 5.3 212.5 9.7 238.0 13.5 251.4 16.9 255.8 51.4 271.0 97.0 284.1 143.5 291.8 184.0 293.5 224.5 293.2 251.5 289.9 278.5 284.5 343.7 263.5 356.2 257.3 366.5 249.2 370.1 239.0 374.4 215.0 374.5 168.5 370.0 146.0 355.8 107.1",
    "276.8 55.2 271.5 47.5 249.4 25.5 238.7 17.7 229.9 13.5 204.5 5.6 192.5 4.0 180.5 5.1 159.7 12.9 145.0 26.5 135.5 37.7 123.6 53.9 117.1 66.2 100.6 115.5 95.9 139.5 93.0 166.5 93.0 195.0 95.5 241.5 101.0 270.0 118.4 320.8 140.0 351.7 159.0 370.4 166.1 374.0 184.0 379.5 195.7 379.8 204.5 378.0 215.2 373.8 226.1 366.5 249.1 342.3 266.4 309.0 279.2 270.0 284.9 238.5 287.0 166.5 281.9 127.0 276.6 107.9",
    "278.8 53.9 244.8 22.0 234.0 15.1 220.0 10.0 200.6 4.6 189.0 4.0 171.0 8.1 148.5 10.5 118.6 21.0 96.6 30.8 73.1 47.0 50.0 71.1 31.0 95.5 20.0 115.8 14.6 129.4 14.4 133.0 19.6 139.0 43.0 155.5 62.2 166.0 120.5 185.2 147.5 189.7 196.5 192.5 220.5 191.1 265.5 183.4 312.9 167.5 331.2 158.3 353.8 142.5 363.7 134.5 365.3 129.2 352.3 100.8 327.5 68.1 301.4 42.5 288.7 33.8 275.1 27.5",
    "300.4 43.6 287.1 55.9 283.2 57.9 279.7 57.6 271.5 47.5 243.0 20.5 231.3 14.0 201.5 4.8 174.5 5.6 145.6 15.6 131.7 24.5 110.5 46.0 90.5 73.5 80.5 93.0 72.5 115.5 65.5 145.5 62.0 177.0 62.3 214.1 67.1 247.0 84.5 299.6 105.0 330.9 133.1 361.1 157.0 374.5 164.0 376.4 216.1 376.5 274.4 358.2 306.1 336.0 333.5 310.0 347.4 291.6 356.5 272.6",
    "278.8 53.9 247.3 24.0 234.0 15.1 200.5 4.6 184.1 4.1 179.1 5.9 159.0 27.1 151.9 38.6 146.5 51.5 139.1 74.0 132.8 101.0 128.9 125.0 125.5 159.1 127.0 240.0 129.8 265.5 134.2 290.7 146.5 333.1 156.5 353.6 178.5 377.7 183.2 379.6 190.5 380.0 208.5 376.5 216.2 373.3 228.3 365.0 241.5 351.9 250.1 340.9 266.4 309.0 279.2 270.0 284.9 238.5 287.0 166.5 281.9 127.0 276.6 107.9",
    "144.9 15.8 130.6 25.5 110.5 46.0 90.5 73.5 83.0 87.3 73.0 115.0 66.3 142.0 62.6 165.7 62.5 194.0 63.6 224.0 67.7 249.5 80.0 285.7 93.8 316.4 104.5 332.2 119.5 347.5 138.2 363.5 149.1 370.4 169.0 377.4 178.0 378.5 206.5 378.2 227.2 372.0 240.4 364.5 257.3 350.5 274.5 333.4 283.9 320.4 298.0 293.0 312.3 249.5 316.4 224.0 317.2 164.0 312.9 137.0 301.0 96.9",
    "6.8 177.5 34.9 192.4 53.9 200.5 86.5 211.5 118.0 219.2 163.0 225.9 214.0 226.1 241.0 223.2 266.5 218.6 315.9 203.5 338.6 193.3 365.2 178.3 372.8 172.6 374.4 166.9 369.0 141.5 360.0 115.7 348.5 95.1 330.5 71.6 305.2 45.5 288.7 33.8 265.1 22.7 227.0 9.3 209.0 8.1 194.0 4.2 179.4 4.6 151.1 13.0 140.9 18.1 131.6 25.0 103.5 52.8",
    "8.2 223.8 24.9 231.5 53.0 241.0 90.0 251.9 115.5 257.0 160.5 262.0 232.5 261.5 283.6 254.5 316.5 245.5 353.4 230.8 367.1 222.0 373.7 215.8 375.0 209.0 374.5 168.5 370.4 147.5 359.0 113.7 350.0 97.0 334.0 75.8 320.0 60.0 302.1 43.0 284.8 31.5 250.8 17.0 227.0 9.3 209.0 8.1 194.0 4.2 179.4 4.6 152.5 12.5 142.3 17.2 130.0 26.5",
    "14.8 135.1 46.8 158.1 76.3 172.0 101.5 180.4 128.5 186.7 166.0 191.7 230.0 189.9 257.0 185.6 314.1 167.0 332.6 157.4 360.4 137.5 365.4 131.5 360.0 115.7 348.5 95.1 325.5 65.9 308.5 48.5 298.7 40.5 287.3 33.0 265.1 22.7 228.5 9.6 209.0 8.1 194.0 4.2 182.3 4.2 160.0 10.0 144.8 15.7 131.6 25.0 103.0 53.3 94.1 66.6 82.8 91.4",
    "84.8 300.1 67.1 247.0 62.5 214.0 63.9 157.0 67.6 134.5 78.5 102.0 93.4 68.1 99.3 58.2 107.0 49.0 132.7 24.0 146.0 15.1 160.0 10.0 181.0 4.4 189.8 4.1 193.4 5.9 199.4 14.5 202.9 24.0 212.6 73.2 213.2 91.0 215.4 104.5 218.5 170.6 218.0 239.5 212.2 311.5 208.2 337.0 201.4 364.0 194.5 377.8",
    "240.5 70.5 251.3 125.0 254.5 159.1 253.0 240.0 250.0 267.0 245.8 290.7 238.5 319.0 226.9 347.9 218.5 360.0 202.5 376.9 198.1 379.4 189.5 380.0 177.5 378.4 163.8 373.3 150.6 364.0 135.5 348.4 125.0 332.8 116.5 313.4 99.8 265.5 95.1 238.5 93.0 195.0 93.2 162.0 100.6 115.5 117.2 65.5",
    "301.0 96.9 312.9 137.0 317.4 165.5 316.4 224.0 312.6 248.0 300.5 284.5 289.7 308.9 287.7 338.5 265.6 356.4 244.5 364.6 226.5 365.2 211.5 367.5 169.9 367.7 156.5 364.7 141.5 364.0 128.0 361.0 108.7 359.3 95.6 352.0 62.5 326.0 43.5 306.7 31.8 290.2 19.0 262.1 9.0 233.5 4.6 205.0 4.5 179.5 10.2 145.8",
    "301.0 96.9 313.5 140.0 317.4 165.5 317.5 194.0 316.1 227.0 312.3 249.5 299.7 287.5 298.1 321.0 294.8 331.9 281.0 345.0 261.7 358.7 247.0 364.3 214.0 366.2 200.5 368.4 184.1 368.5 132.0 362.5 121.5 359.5 112.9 355.4 105.5 349.5 76.5 321.5 62.4 304.3 33.4 292.2 20.5 265.9 7.5 227.5 4.6 205.0 4.5 179.5 8.0 154.8",
    "169.2 328.2 161.0 326.1 144.5 325.1 119.3 320.8 71.6 308.0 63.5 301.9 51.5 282.3 37.0 238.0 33.1 214.3 33.1 174.0 38.0 142.5 48.0 113.4 61.2 83.7 67.3 74.4 93.1 70.4 110.5 45.6 137.0 20.5 147.1 15.0 177.5 5.0 203.0 5.0 235.0 15.6 250.5 26.5 271.5 47.5 279.7 57.6 283.2 57.9 287.1 55.9 300.4 43.6",
    "79.8 43.2 95.4 54.2 108.1 60.0 137.9 69.9 164.5 74.4 215.5 74.1 234.7 70.4 237.6 68.3 238.2 66.0 232.0 47.0 221.5 27.6 202.5 7.1 194.6 4.1 178.0 4.9 144.8 15.7 131.6 25.0 103.0 53.3 94.1 66.6 83.5 89.6 67.0 137.5 63.6 160.0 62.5 214.0 68.2 250.8",
    "118.0 21.6 134.2 31.0 148.0 36.0 181.0 42.0 206.5 41.8 232.0 37.3 266.1 24.8 270.9 24.1 287.4 33.5 316.1 56.5 336.5 76.9 348.4 93.9 360.5 120.2 372.2 155.0 375.4 182.0 374.9 212.0 370.5 236.0 355.6 277.2 333.5 308.6 308.0 335.5",
    "300.4 43.6 288.4 54.9 280.9 58.0 249.4 25.5 232.6 14.5 206.0 5.6 192.6 4.0 185.5 7.1 179.5 18.0 170.5 53.5 164.1 110.0 162.5 162.5 162.5 249.5 165.4 290.0 172.0 338.0 184.8 377.8",
    "346.6 217.8 347.0 175.5 343.6 148.5 333.0 116.1 319.6 85.0 305.5 64.1 285.5 43.0 252.0 19.7 207.5 6.1 170.0 6.3 150.5 12.0 121.9 22.9 106.6 33.0 82.0 57.2 65.3 76.9 63.0 82.8",
    "25.4 108.9 43.6 120.6 62.1 129.0 115.0 145.6 140.5 150.2 166.0 152.9 213.7 153.2 254.0 148.1 311.0 130.5 332.7 120.3 353.4 105.6",
    "240.1 70.2 247.1 100.1 251.8 130.8 249.7 143.6 244.6 149.7 209.8 153.4 173.0 153.5 132.5 149.0 105.5 143.4 62.3 129.0 43.6 120.6 25.4 108.9",
    "49.5 73.0 74.0 91.0 87.2 98.0 119.5 108.9 145.0 114.5 172.0 117.5 220.0 117.2 248.5 113.2 274.0 106.6",
    "311.8 124.6 325.9 124.0 340.5 116.1 353.4 105.6",
    "301.6 94.2 315.6 86.4 331.9 73.6",
)


def s835() -> str:
    W, H = 579, 384
    s = []
    CX, CY, RX, RY = 190.0, 192.0, 186.0, 188.0

    # ── 球面：平涂 + 轮廓
    s.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" '
             'stroke-width="1.4"/>' % (CX, CY, RX, RY, S835_FILL, S835_LINE))

    # ── 经线/纬线：按 PDF 原图 6× 渲染逐条描出、RDP 简化后的折线（SVG 单位）
    for row in S835_GRID:
        v = [float(t) for t in row.split()]
        pts = [(v[i], v[i + 1]) for i in range(0, len(v) - 1, 2)]
        s.append(_pg(pts, S835_LINE, 1.25, close=False))

    # ── 球面上的小四边 ABCD（先填平涂盖住网格，再描洋红）
    A_, D_ = (260.9, 65.4), (281.2, 59.6)
    C_, B_ = (301.0, 97.1), (274.6, 105.7)
    s.append(_pg([A_, D_, C_, B_], S835_MAG, 3.5, fill=S835_FILL))
    s.append(_pg([A_, D_, C_, B_], S835_MAG, 3.5))

    # ── O 到四顶点的虚线
    O_ = (188.0, 191.5)
    for p in (A_, D_, C_, B_):
        s.append(_ln(O_, p, S835_MAG, 2.8, dash="5.5 5.5"))
    s.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#1a1a1a"/>' % O_)

    # ── 右侧剖开的小锥体
    Oc = (441.75, 190.5)
    Ac, Dc = (515.1, 67.8), (531.1, 61.6)
    Cc, Bc = (551.9, 97.0), (529.2, 105.9)
    for a, b in ((Oc, Ac), (Oc, Cc), (Ac, Bc), (Ac, Dc), (Dc, Cc), (Cc, Bc)):
        s.append(_ln(a, b, S835_MAG, 3.5))
    for a, b in ((Oc, Bc), (Oc, Dc)):
        s.append(_ln(a, b, S835_MAG, 2.8, dash="5.5 5.5"))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="#1a1a1a"/>' % Oc)

    # ── 顶点标注
    for x, y, t in ((247.1, 72.3, "A"), (283.3, 54.8, "D"), (316.3, 105.8, "C"),
                    (275.0, 128.8, "B"), (183.8, 220.3, "O"),
                    (503.1, 66.8, "A"), (535.3, 57.8, "D"), (564.8, 106.3, "C"),
                    (512.5, 115.8, "B"), (426.3, 214.8, "O")):
        s.append(_tx(x, y, t))

    return wrap(W, H, "".join(s), "图 8.3-5 球面分成 n 个小网格时的小锥体")


# ------------------------------------------------------------------ 图 8.3-6 圆柱内接球
S836_BLUE = "#00adef"   # 球的轮廓虚线（原图实测 0,173,239，比 HID 更亮）
S836_MAG = "#ec008b"    # 洋红：半径 R 的尺寸线与其引出线（原图实测 236,0,139）


def s836() -> str:
    """图 8.3-6：球内接于圆柱，标注球的半径 R 与球心 O（替换 `s83-6.webp` 239×408）。

    纯线稿＋点划线＋虚线，无照片/手绘/分式 → A 类，整张重画成 SVG。
    viewBox 就取旧位图的像素尺寸 239×408（1 单位 = 3× 渲染的 1px = 6× 的 2px），
    `wof` 按 viewBox 宽算出的显示宽 129px 与位图一致，版面零改动。

    量测（PDF 第 126 页 clip (452,46)-(552,210) 按 6× 渲染，再换算到本坐标系：
    x = x6/2 − 19、y = y6/2 − 40.5；换算完再按旧位图逐列扫描对齐，整体 y 又下移 0.85
    ——两套渲染的裁切原点差半像素，纯按公式走黑实线会比位图高 1px）：

      圆柱  侧线 x=5、x=234.5（col 量得 46..50 / 505..509，线宽 5px@6× = 2.2）,
            上端超出顶面切点约 7（原图就这样画）,y 86.9…330.9。
      三个椭圆 圆心都在 x=119.75,rx≈115、ry≈50.7,即同一套扁率：
            顶面 (119.75, 94.1) 整圈实线（俯视可见整个上底）；
            赤道 (119.75, 201.4) 前弧实线、后弧黑虚线；
            底面 (119.75, 323.6) 前弧实线、后弧黑虚线（被柱体挡住）。
            三个圆心/上下顶点的读数为 166/369、381/583、625/828（6×）,
            拟合残差 ≤2px@6×。
      球    轮廓是虚线椭圆 (119.75, 205.3) 112.9×113.8 —— 球藏在柱内所以整圈虚线；
            与上下底并不严格相切（原图球心比两底中点高 3px、半径小 1.8）,照原样。
      点划线 x=119.75 贯穿 y 3.9…404.4,长划 36、点 5.5、间隔 6.5（实测 72/11/13 @6×）。
      三个黑点 (119.75, 91.9 / 201.4 / 321.9) r 3.25：上底中心（球与上底的切点）、球心 O、
            下底中心；三点都比所在椭圆的圆心高约 2（原图如此,不改）。
      洋红  实线折线「上底中心 → (52, 134.4) → (52, 360.4)」＝直径 2R 的尺寸线（画在柱体左侧
            并带引出线）；两条虚线引出线 球心→(52,243.4)、下底中心→(52,360.4),
            即把 R 的两个端点引到尺寸线上（实测段长 60 / 间隔 30 @6×）。
      字母  R 墨迹盒 (70,196)-(85,215)、O (122,197)-(146,216),均为 Times 斜体,
            fs30 的 cap 高 19.9 与之相符。
    """
    W, H = 239, 408
    CX = 119.75
    s = []

    # ── 圆柱：两条侧线
    for x in (5.0, 234.5):
        s.append(_ln((x, 86.9), (x, 330.9), INK, 2.4))

    # ── 三个椭圆（顶面整圈实线；赤道与底面的后弧为虚线）
    s.append('<ellipse cx="%.2f" cy="94.1" rx="114.75" ry="50.75" fill="none" '
             'stroke="%s" stroke-width="2.4"/>' % (CX, INK))
    for cy, rx, ry in ((201.4, 115.25, 50.5), (323.6, 114.75, 50.75)):
        s.append(_arc(CX, cy, rx, ry, 0, 180, INK, 2.4))
        s.append(_arc(CX, cy, rx, ry, 180, 360, INK, 2.4, "28 17"))

    # ── 球：整圈虚线椭圆（球藏在柱体内）
    s.append('<ellipse cx="119.88" cy="205.3" rx="114.25" ry="114.34" fill="none" stroke="%s" '
             'stroke-width="1.9" stroke-dasharray="14.5 8.5"/>' % S836_BLUE)

    # ── 轴：点划线
    s.append(_ln((CX, 3.9), (CX, 404.4), INK, 1.9, "36 6.5 5.5 6.5"))

    # ── 洋红：2R 的尺寸线（实线折线）＋ 两条虚线引出线；先画线、后盖点
    s.append(_pg([(CX, 91.9), (52, 134.4), (52, 360.4)], S836_MAG, 2.4, close=False))
    s.append(_ln((CX, 201.4), (52, 243.4), S836_MAG, 2.4, "30 15"))
    s.append(_ln((CX, 321.9), (52, 360.4), S836_MAG, 2.4, "30 15"))

    # ── 三个切点/球心（压在洋红起点上，与原图一致）
    for y in (91.9, 201.4, 321.9):
        s.append(_dot(CX, y, 3.25))

    # ── 标注
    s.append(_tx(78.5, 216.5, "R"))
    s.append(_tx(138, 217, "O"))

    return wrap(W, H, "".join(s), "图 8.3-6 球内接于圆柱，球的半径为 R、球心为 O")


S833_FILL = "#aae0f9"   # 侧面展开图的平涂（原图实测 170,224,249，与 S835_FILL 同值）
S833_MAG = "#ec008b"    # 圆柱/圆锥/圆台的母线（原图实测 236,0,139，与 S836_MAG 同值）
S833_CYAN = "#00adef"   # 半径 r、r′ 的青色虚线（原图实测 0,173,239，与 S836_BLUE 同值）


def s833() -> str:
    """图 8.3-3：圆柱、圆锥、圆台的侧面展开图（替换 `s83-3.webp` 1193×378）。

    纯线稿＋平涂，没有照片/手绘/分式 → A 类，整张重画成 SVG。viewBox 取旧位图尺寸
    1193×378（1 单位 = 3× 渲染的 1px = 6× 的 2px），`wof` 算出的显示宽 644px 与位图一致，
    版面零改动。三组「立体图 ＋ 展开图」从左到右排，中间一组与右侧一组的展开图是扇形/扇环。

    量测（PDF 第 123 页 clip (60,630)-(545,762) 按 6× 渲染，换算 x = x6/2 − 19、
    y = y6/2 − 40；与旧位图做 1:1 掩膜对齐后最优点在 (x6,y6)=(200,30)，即
    x = (x6−200)/2、y = (y6−30)/2，直接取这对常数）：

      公共  黑线一律 2.5（5px@6×，椭圆/母线/虚线弧同宽），洋红母线 2.7，青虚线 2.6，
            黑点 r 3.25（13px@6×）。三个立体图的椭圆扁率统一 ≈0.435，即同一套 3D 变换：
            圆柱 (56.0, 165.33/340.02) 52.1×22.7；圆锥底 (565.7, 343.04) 68.5×29.8；
            圆台顶 (904.26, 173.61) 24.8×10.2、底 (904.10, 342.54) 68.1×29.5。
            底面椭圆一律「前弧实线 + 后弧黑虚线」，顶面整圈实线。
      圆柱  两条母线 x=3.94 / 108.08（= 圆心 ± rx，与椭圆极点重合），y 165.33…340.02；
            展开矩形 从右母线 (108.1,165.5) 到 (422.5,340.5)，上、下、右三边黑虚线 12/12，
            内部平涂；「2πr」在矩形下方 (268, 369.5) 居中。
      圆锥  顶点 (565.4,167.3)（两条母线拟合求交），母线端点 (501.0,332.4)/(632.5,335.7)；
            扇形 圆心=顶点、R=187.25（填充边界实测 186.0 ＋ 半个线宽），
            角度 −61.8°…+68.3°（右侧边界就是那条洋红母线，故只画一条虚线半径＋整段虚线弧）；
            「2πr」沿弧切向旋转 −59°（原图三字中心连线实测 −58.6°）。
      圆台  母线 (878.6,174.8)→(836.9,336.2)、(929.9,173.3)→(970.6,334.7)；
            扇环 圆心 (902,62)、内弧 R=113.0（填充 114.3 − 半线宽）、外弧 R=290.0（填充 288.7 ＋ 半线宽），
            内弧 75.84°→7.2°、外弧 6.6°→75.84°；左侧直边就是那条洋红母线（圆心到母线角度 75.84°
            与内弧端点同角，原图即如此），右侧直边是近水平的虚线（(1014,76)→(1190,95)，
            比真径向差 0.6°，照原样画）。两条字：2πr′ 在弧内蓝底上（无白描边）、2πr 在弧外。
            圆台顶面另有两条细洋红引线 1.2：(881.5,155.5)→(890.5,173.5) 从 r′ 字引到青色半径、
            (906.5,177)→(913,193) 从圆心引到 O′ 字——原图把小椭圆的 O′ 与 r′ 都摆在外面。
      半径  三条青虚线都从圆心黑点画到椭圆边界、角度 −24°/−16.7°/−15.4°（实测），
            刻度 5.6/6.4；圆台顶面 r′ 是向左近水平（−173°）。
    """
    W, H = 1193, 378
    s = []

    def apts(cx, cy, R, a0, a1, n=120):
        return [(cx + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 cy + R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    def blk(lw=2.5):
        return lw

    def ell(cx, cy, rx, ry):                       # 整圈实线椭圆
        s.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="none" '
                 'stroke="%s" stroke-width="%.1f"/>' % (cx, cy, rx, ry, INK, blk()))

    def cylbase(cx, cy, rx, ry):                   # 底面：前弧实线 + 后弧黑虚线
        s.append(_arc(cx, cy, rx, ry, 0, 180, INK, blk()))
        s.append(_arc(cx, cy, rx, ry, 180, 360, INK, blk(), "12 12"))

    def rad(cx, cy, ang, rx, ry, tag=None):        # 青色半径：圆心 → 椭圆边界
        a = math.radians(ang)
        t = 1.0 / math.sqrt((math.cos(a) / rx) ** 2 + (math.sin(a) / ry) ** 2)
        s.append(_ln((cx, cy), (cx + t * math.cos(a), cy + t * math.sin(a)),
                     S833_CYAN, 2.6, "5.6 6.4"))

    def txr(x, y, t, rot, fs=30, halo=True):
        h = ' stroke="#fff" stroke-width="3" paint-order="stroke"' if halo else ""
        s.append('<text x="%.1f" y="%.1f" dy="0.32em" text-anchor="middle" font-size="%d" '
                 'font-family="Times New Roman,serif" font-style="italic" '
                 'transform="rotate(%.1f %.1f %.1f)" fill="#111"%s>%s</text>'
                 % (x, y, fs, rot, x, y, h, t))

    # ── 左：圆柱 + 矩形展开图
    CRX, CRY, CXT, CXB = 52.10, 22.70, 165.33, 340.02
    CX = 56.01
    s.append('<rect x="108.1" y="165.5" width="314.4" height="175.0" fill="%s"/>' % S833_FILL)
    s.append(_ln((108.1, 165.5), (422.5, 165.5), INK, blk(), "12 12"))
    s.append(_ln((108.1, 340.5), (422.5, 340.5), INK, blk(), "12 12"))
    s.append(_ln((422.5, 165.5), (422.5, 340.5), INK, blk(), "12 12"))
    for x in (CX - CRX, CX + CRX):
        s.append(_ln((x, CXT), (x, CXB), S833_MAG, 2.7))
    ell(CX, CXT, CRX, CRY)
    cylbase(56.04, CXB, 52.17, 22.65)
    rad(56.04, CXB, 156.0, 52.17, 22.65)
    s.append(_dot(56.01, 165.33, 3.25))
    s.append(_dot(56.04, 340.02, 3.25))
    s.append(_tx(38.75, 179, "O′"))
    s.append(_tx(71, 356, "O"))
    s.append(_tx(34.5, 345.5, "r"))
    s.append(_tx(121.3, 262, "l"))
    s.append(_tx(268, 369.5, "2πr"))

    # ── 中：圆锥 + 扇形展开图
    APX, APY = 565.4, 167.3
    KRX, KRY, KCY = 68.46, 29.83, 343.04
    Rk, KA0, KA1 = 187.25, -61.8, 68.3
    s.append(_pg([(APX, APY)] + apts(APX, APY, Rk, KA0, KA1), "none", 0, S833_FILL))
    s.append(_pg(apts(APX, APY, Rk, KA0, KA1), INK, blk(), dash="12 12", close=False))
    s.append(_ln((APX, APY), apts(APX, APY, Rk, KA0, KA0)[0], INK, blk(), "13 11"))
    cylbase(565.70, KCY, KRX, KRY)
    s.append(_ln((APX, APY), (501.0, 332.4), S833_MAG, 2.7))
    s.append(_ln((APX, APY), (632.5, 335.7), S833_MAG, 2.7))
    s.append(_dot(564.83, 342.45, 3.25))
    rad(564.83, 342.45, 165.3, KRX, KRY)
    s.append(_tx(553.5, 167.5, "S"))
    s.append(_tx(610.8, 250, "l"))
    s.append(_tx(535, 348, "r"))
    s.append(_tx(583, 349.5, "O"))
    txr(744.75, 262.25, "2πr", -59)

    # ── 右：圆台 + 扇环展开图
    TRX, TRY, TCY = 24.81, 10.23, 173.61
    BRX, BRY, BCY = 68.12, 29.51, 342.54
    RCX, RCY, RIN, ROUT = 902.0, 62.0, 113.0, 290.0
    AI0, AI1, AO1 = 75.84, 6.4, 5.6
    ring = apts(RCX, RCY, RIN, AI0, AI1) + apts(RCX, RCY, ROUT, AO1, AI0)
    s.append(_pg(ring, "none", 0, S833_FILL))
    s.append(_pg(apts(RCX, RCY, RIN, AI0, AI1), INK, blk(), dash="12 12", close=False))
    s.append(_ln(apts(RCX, RCY, RIN, AI1, AI1)[0], apts(RCX, RCY, ROUT, AO1, AO1)[0],
                 INK, blk(), "12 12"))
    s.append(_pg(apts(RCX, RCY, ROUT, AO1, AI0), INK, blk(), dash="12 12", close=False))
    ell(904.26, TCY, TRX, TRY)
    cylbase(904.10, BCY, BRX, BRY)
    s.append(_ln((878.6, 174.8), (836.9, 336.2), S833_MAG, 2.7))
    s.append(_ln((929.9, 173.3), (970.6, 334.7), S833_MAG, 2.7))
    s.append(_ln((881.5, 155.5), (890.5, 173.5), S833_MAG, 1.2))     # r′ 引出线
    s.append(_ln((906.5, 177.0), (913.0, 193.0), S833_MAG, 1.2))     # O′ 引出线
    s.append(_dot(904.25, 173.55, 3.25))
    s.append(_dot(904.00, 342.94, 3.25))
    rad(904.00, 342.94, 164.8, BRX, BRY)
    rad(904.25, 173.55, 174.3, TRX, TRY)
    s.append(_tx(882, 159.5, "r′"))
    s.append(_tx(916, 214.5, "O′"))
    s.append(_tx(962.3, 265, "l"))
    s.append(_tx(876.5, 347, "r"))
    s.append(_tx(916.5, 361.5, "O"))
    txr(999.75, 153.75, "2πr′", -46, halo=False)
    txr(1103.25, 295.75, "2πr", -42)

    return wrap(W, H, "".join(s),
                "图 8.3-3 圆柱、圆锥、圆台的侧面展开图：圆柱展开成矩形，"
                "圆锥展开成半径 l、弧长 2πr 的扇形，圆台展开成扇环、两弧长分别为 2πr 与 2πr′")


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    figs = [("s81-6.svg", s816()), ("s81-7.svg", s817()), ("s81-5.svg", s815()),
            ("s81-8.svg", s818()), ("s81-9.svg", s819()), ("s81-2.svg", s812()),
            ("s81-3.svg", s813()), ("s81-10.svg", s8110()), ("s81-11.svg", s8111()),
            ("s81-12.svg", s8112()), ("s81-13.svg", s8113()), ("s81-15.svg", s8115()),
            ("s81-x1.svg", s81x1()), ("s81-x9.svg", s81x9()), ("s81-p4.svg", s81p4()),
            ("s81-x8.svg", s81x8()), ("s81-x5.svg", s81x5()),
            ("s81-x4.svg", s81x4()),
            ("s81-x2.svg", s81x2()),
            ("s81-x7.svg", s81x7()),
            ("s81-4.svg", s814()),
            ("s82-3.svg", s823()), ("s82-7.svg", s827()), ("s82-8.svg", s828()),
            ("s82-9.svg", s829()), ("s82-x7.svg", s82x7()), ("s82-6.svg", s826()),
            ("s82-10.svg", s8210()), ("s82-2.svg", s822()), ("s82-5.svg", s825()),
            ("s82-4.svg", s824()),
            ("s83-1.svg", s831()), ("s83-x2.svg", s83x2()), ("s83-x1x2.svg", s83x1x2()),
            ("s83-x6.svg", s83x6()), ("s83-x3x4.svg", s83x3x4()),
            ("s83-x9.svg", s83x9()),
            ("s83-5.svg", s835()), ("s83-6.svg", s836()), ("s83-3.svg", s833()),
            ("s84-3.svg", s843()), ("s84-4.svg", s844()),
            ("s84-14.svg", s8414()), ("s84-17.svg", s8417()), ("s84-11.svg", s8411()),
            ("s85-1.svg", s851()), ("s85-12.svg", s8512()),
            ("s85-13.svg", s8513()), ("s85-17.svg", s8517()),
            ("s85-8.svg", s858()), ("s85-9.svg", s859()),
            ("s85-14.svg", s8514()), ("s85-19.svg", s8519()),
            ("s86-1.svg", s861()), ("s86-2.svg", s862()), ("s86-3.svg", s863()),
            ("s86-4.svg", s864()), ("s86-6.svg", s866()),
            ("s86-x2.svg", s86x2()), ("s86-x3.svg", s86x3()),
            ("s86-9.svg", s869()), ("s86-12.svg", s8612()), ("s86-13.svg", s8613()),
            ("s86-14.svg", s8614()), ("s86-16.svg", s8616()), ("s86-17.svg", s8617()),
            ("s86-18.svg", s8618()), ("s86-19.svg", s8619()),
            ("s863-21.svg", s86321()), ("s863-23.svg", s86323()),
            ("s863-24a.svg", s86324a()), ("s863-24b.svg", s86324b()),
            ("s863-26.svg", s86326()), ("s863-29.svg", s86329()),
            ("s863-30.svg", s86330()), ("s863-31a.svg", s86331a()),
            ("s863-31b.svg", s86331b()), ("s863-32.svg", s86332()),
            ("s863-t4.svg", s863t4()), ("s863-t5.svg", s863t5()),
            ("s863-t11.svg", s863t11()), ("s863-t12.svg", s863t12()),
            ("s863-t14.svg", s863t14()), ("s863-t15.svg", s863t15()),
            ("s863-t18.svg", s863t18()), ("s863-t19.svg", s863t19()),
            ("s8sum-q4.svg", s8sumq4()), ("s8sum-q7.svg", s8sumq7()),
            ("s8sum-q8.svg", s8sumq8()),
            ("s8sum-q9.svg", s8sumq9()), ("s8sum-q11.svg", s8sumq11()),
            ("s8sum-q12.svg", s8sumq12()), ("s8sum-q13.svg", s8sumq13()),
            ("s8sum-q14.svg", s8sumq14())]
    for name, txt in figs:
        p = dst_of(name)
        p.write_text(txt, encoding="utf-8")
        print("%-12s %6.1f KB" % (name, p.stat().st_size / 1024.0))


if __name__ == "__main__":
    main()
