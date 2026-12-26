# -*- coding: utf-8 -*-
"""立体几何示意图生成器（D-501 的 A 类产路：可计算结构图 → 纯 SVG）。

做法：斜二测投影 (X, Y, Z) → 屏幕
    屏幕 x = cx + (X + kx·Y)·s
    屏幕 y = cy − (Z + ky·Y)·s
XOY 是水平面，+Y 朝屏幕里（所以 Y 越大越靠上、越靠右），Z 是高度。

几何体一律由「底面正 n 边形 + 高度 + 顶面平移」定义，因此棱柱、棱锥、棱台（以及
圆柱/圆锥/圆台）共用一套可见性判定：底面投影的下半圈是朝向观察者的一面，画实线；
上半圈被挡住，画教材惯用的青色虚线。侧棱只有在它两侧的侧面都被挡住时才虚线。

用法：python scripts/hs_solids.py           # 写出全部 SVG 到 output/web/hs/img
"""
from __future__ import annotations

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "output" / "web" / "hs" / "img"

INK = "#1a1a1a"       # 轮廓
HID = "#2aa8e0"       # 被遮挡的棱（教材惯用的青色虚线）
LW = 2.2


class Cam:
    """正交立体投影：先绕 Z 转方位角 az，再按仰角 el 俯视。

        屏幕 x = cx + s·(x·cos az − y·sin az)
        屏幕 y = cy − s·z·cos el − s·(x·sin az + y·cos az)·sin el

    ±X 对称（az=0 时 X 轴正对屏幕水平方向），+Y 朝屏幕里即靠上——这正是教材立体
    图的画法，比固定斜二测更接近原图（斜二测会让后方顶点单向偏移、图看着歪）。
    """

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


def _ring(n, rad, rot, z, cam, shift=(0.0, 0.0)):
    """水平面上的正 n 边形（角度 rot 起、每 2π/n 一个顶点），整体平移 shift 后投影。"""
    out = []
    for i in range(n):
        a = math.radians(rot) + 2.0 * math.pi * i / n
        out.append(cam(rad * math.cos(a) + shift[0], rad * math.sin(a) + shift[1], z))
    return out


def prismoid(n, rad, H, cam, rot=90.0, top_shift=(0.0, 0.0), top_rad=None,
             side_fill=None, base_fill=None, top_fill=None):
    """棱柱 / 棱台 / 棱锥的通用体：底面 n 边形（半径 rad，高 0）→ 顶面（半径 top_rad，高 H）。

    top_rad=0 就是棱锥；top_shift 非零就是斜棱柱。返回 SVG 片段（面填充 → 虚线 → 实线）。
    """
    rt = rad if top_rad is None else top_rad
    base = _ring(n, rad, rot, 0.0, cam)
    top = _ring(n, rt, rot, H, cam, top_shift)
    cyb = sum(p[1] for p in base) / n

    # 第 i 个侧面由 base[i] → base[i+1] → top[i+1] → top[i] 围成；
    # 底边中点在屏幕下方（y 更大）即朝向观察者。
    front = []
    for i in range(n):
        j = (i + 1) % n
        my = (base[i][1] + base[j][1]) / 2.0
        front.append(my > cyb)

    s = []
    if side_fill:
        for i in range(n):
            if front[i]:
                j = (i + 1) % n
                s.append('<polygon points="%s" fill="%s"/>'
                         % (_fmt([base[i], base[j], top[j], top[i]]), side_fill))
    if base_fill:
        s.append('<polygon points="%s" fill="%s"/>' % (_fmt(base), base_fill))
    if top_fill:
        s.append('<polygon points="%s" fill="%s"/>' % (_fmt(top), top_fill))

    # 被遮挡的棱：底面后半圈的边、两侧面都朝后的侧棱
    hid = []
    for i in range(n):
        j = (i + 1) % n
        if not front[i]:
            hid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                       % (base[i] + base[j]))
        if (not front[i - 1]) and (not front[i]):
            hid.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                       % (base[i] + top[i]))
    if hid:
        s.append('<g stroke="%s" stroke-width="%d" stroke-dasharray="9 7" '
                 'stroke-linecap="butt">%s</g>' % (HID, LW, "".join(hid)))

    vis = []
    for i in range(n):
        j = (i + 1) % n
        if front[i]:
            vis.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                       % (base[i] + base[j]))
        vis.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (top[i] + top[j]))
        if front[i - 1] or front[i]:
            vis.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                       % (base[i] + top[i]))
    s.append('<g stroke="%s" stroke-width="%d" stroke-linejoin="round">%s</g>'
             % (INK, LW, "".join(vis)))
    return "".join(s)


def wrap(w, h, body, label):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" '
            'aria-label="%s"><rect width="%d" height="%d" fill="#fff"/>%s</svg>'
            % (w, h, label, w, h, body))


# ------------------------------------------------------------------ 图 8.1-6 四种棱柱
def s816() -> str:
    """图 8.1-6：四种棱柱——(1) 三棱柱直立 (2) 三棱柱斜 (3) 五棱柱直立 (4) 四棱柱斜。"""
    W, H = 1020, 213
    body = []

    # (1) 三棱柱：一条边朝前，后顶点朝后
    c1 = Cam(92, 178, 115)
    body.append(prismoid(3, 0.68, 1.20, c1, rot=90))
    # (2) 斜三棱柱：顶面向右上平移
    c2 = Cam(305, 178, 115)
    body.append(prismoid(3, 0.68, 1.20, c2, rot=90, top_shift=(0.34, 0.20)))
    # (3) 五棱柱
    c3 = Cam(600, 178, 115)
    body.append(prismoid(5, 0.72, 1.20, c3, rot=90))
    # (4) 斜四棱柱：正方形，四角朝前后左右
    c4 = Cam(880, 178, 115)
    body.append(prismoid(4, 0.62, 1.20, c4, rot=45, top_shift=(0.14, 0.10)))

    return wrap(W, H, "".join(body),
                "图 8.1-6 四种棱柱：(1) 三棱柱 (2) 斜三棱柱 (3) 五棱柱 (4) 斜四棱柱")


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    figs = [("s81-6.svg", s816())]
    for name, txt in figs:
        p = IMG / name
        p.write_text(txt, encoding="utf-8")
        print("%-12s %6.1f KB" % (name, p.stat().st_size / 1024.0))


if __name__ == "__main__":
    main()
