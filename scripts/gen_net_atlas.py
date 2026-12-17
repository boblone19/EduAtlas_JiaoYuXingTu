"""枚举正方体的全部展开图形状，去重后写出 data/knowledge/math-g5b/net_atlas.json。

做法：12 条棱里选 7 条剪开（共 792 种），留 5 条若把 6 个面连成一棵树，就按
`web/vendor/boxnet.js` 里 boxNet 的同一套几何（rest 顶点 → 绕公共棱转 90° → place）
把 6 个面铺到平面上，得到每个面的格子坐标；再对格子集合做 8 种旋转/翻转 + 平移
归一化去重，剩下的就是「形状不同的展开图」。

    python scripts/gen_net_atlas.py
"""

import itertools
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "knowledge" / "math-g5b" / "net_atlas.json"

FACES = ["下", "上", "前", "后", "左", "右"]
EDGES = ["下前", "下后", "下左", "下右", "上前", "上后", "上左", "上右",
         "前左", "前右", "后左", "后右"]

L = W = 0.5          # 正方体：棱长 1
H = 1.0

# 面的静止位置：中心、两条半轴（x 向右、y 向后、z 向上，下面在 z=0）
F = {
    "下": ([0, 0, 0], [L, 0, 0], [0, W, 0]),
    "上": ([0, 0, H], [L, 0, 0], [0, W, 0]),
    "前": ([0, -W, H / 2], [L, 0, 0], [0, 0, H / 2]),
    "后": ([0, W, H / 2], [L, 0, 0], [0, 0, H / 2]),
    "左": ([-L, 0, H / 2], [0, W, 0], [0, 0, H / 2]),
    "右": ([L, 0, H / 2], [0, W, 0], [0, 0, H / 2]),
}


def add(a, b, s=1.0):
    return [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s]


def sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross3(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def rot(q, p, d, th):
    """绕过 p、方向 d（单位向量）的轴转 th（罗德里格斯公式）。"""
    v = sub(q, p)
    c, s = math.cos(th), math.sin(th)
    k = dot(d, v) * (1 - c)
    cr = cross3(d, v)
    return [p[0] + v[0] * c + cr[0] * s + d[0] * k,
            p[1] + v[1] * c + cr[1] * s + d[1] * k,
            p[2] + v[2] * c + cr[2] * s + d[2] * k]


REST = {}
for f in FACES:
    c, a, b = F[f]
    REST[f] = [add(add(c, a, -1), b, -1), add(add(c, a, 1), b, -1),
               add(add(c, a, 1), b, 1), add(add(c, a, -1), b, 1)]


def model(cut):
    """照 boxNetModel：连通片数、留几条棱、能不能展平。"""
    cs = set(cut)
    root = {f: f for f in FACES}

    def find(f):
        while root[f] != f:
            root[f] = root[root[f]]
            f = root[f]
        return f

    kept = [e for e in EDGES if e not in cs]
    for e in kept:
        root[find(e[0])] = find(e[1])
    pieces = len({find(f) for f in FACES})
    ok = pieces == 1 and len(kept) == 5
    parent, order, queue, seen = {}, [], ["下"], {"下"}
    while queue:
        f = queue.pop(0)
        for e in kept:
            g = e[1] if e[0] == f else e[0] if e[1] == f else None
            if g and g not in seen:
                seen.add(g)
                parent[g] = (f, e)
                order.append(g)
                queue.append(g)
    return ok, pieces, kept, parent, order


def same_vertex(g, a):
    return any(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) < 1e-9 for b in REST[g])


def flatten(kept, parent, order):
    """完全展开后，每个面的中心落在平面上的哪个整数格点。"""
    axis = {}
    for f in order:
        g, e = parent[f]
        shared = [a for a in REST[f] if same_vertex(g, a)]
        d = sub(shared[1], shared[0])
        n = math.hypot(*d)
        d = [d[0] / n, d[1] / n, d[2] / n]
        mid = add(shared[0], d, n / 2)
        cg = F[g][0]
        sign = 1 if dot(sub(rot(F[f][0], shared[0], d, math.pi / 2), mid), sub(cg, mid)) < 0 else -1
        axis[f] = (shared[0], d, sign)

    def place(f, q):
        g = f
        while g in parent:
            p, d, sign = axis[g]
            q = rot(q, p, d, sign * math.pi / 2)
            g = parent[g][0]
        return q

    cells = {}
    for f in FACES:
        pts = [place(f, q) for q in REST[f]]
        if any(abs(p[2]) > 1e-6 for p in pts):
            return None                      # 没真正展平
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        cells[f] = (round(cx), round(cy))
        if any(abs(cx - round(cx)) > 1e-6 or abs(cy - round(cy)) > 1e-6 for p in [pts[0]]):
            return None
    if len(set(cells.values())) != 6:
        return None                          # 有面重叠
    return cells


D4 = [
    lambda i, j: (i, j), lambda i, j: (-j, i), lambda i, j: (-i, -j), lambda i, j: (j, -i),
    lambda i, j: (i, -j), lambda i, j: (j, i), lambda i, j: (-i, j), lambda i, j: (-j, -i),
]


def canon(cells):
    best = None
    for t in D4:
        pts = [t(i, j) for i, j in cells]
        mi = min(p[0] for p in pts)
        mj = min(p[1] for p in pts)
        key = tuple(sorted((p[0] - mi, p[1] - mj) for p in pts))
        if best is None or key < best:
            best = key
    return best


def kind_of(key):
    """按经典的四类分：一四一 / 二三一 / 二二二（阶梯） / 三三。"""
    rows, cols = {}, {}
    for i, j in key:
        rows[j] = rows.get(j, 0) + 1
        cols[i] = cols.get(i, 0) + 1
    if 4 in rows.values() or 4 in cols.values():
        return "1-4-1"
    r3 = sum(1 for v in rows.values() if v == 3)
    c3 = sum(1 for v in cols.values() if v == 3)
    if c3 >= 2 or r3 >= 2:
        return "3-3"
    if c3 or r3:
        return "2-3-1"
    return "2-2-2"


def main():
    total = ok_count = 0
    shapes = {}
    for cut in itertools.combinations(EDGES, 7):
        total += 1
        ok, pieces, kept, parent, order = model(cut)
        if not ok:
            continue
        ok_count += 1
        cells = flatten(kept, parent, order)
        if cells is None:
            continue
        key = canon(list(cells.values()))
        shapes.setdefault(key, []).append(cut)

    rows = []
    for key, cuts in shapes.items():
        w = max(p[0] for p in key) + 1
        h = max(p[1] for p in key) + 1
        rows.append({
            "cells": [list(p) for p in key],
            "w": w,
            "h": h,
            "kind": kind_of(key),
            "cuts": len(cuts),
        })
    order_kind = {"1-4-1": 0, "2-3-1": 1, "3-3": 2, "2-2-2": 3}
    rows.sort(key=lambda r: (order_kind[r["kind"]], -r["w"], r["cells"]))

    out = {
        "_说明": "正方体展开图的全部形状（去重后）。由 scripts/gen_net_atlas.py 算出，"
                 "不是教材原文：教材五下 p43 练习十第 2 题只问「能展开成多少种不同的形状」，不给答案。",
        "unit": "math-g5b-u3",
        "page": 43,
        "count": len(rows),
        "labels_note": "形状相同即同一种，面上写「上/下/前/后/左/右」的方式不唯一，所以图里只画形状不标面名。",
        "enum": {
            "cut_total": total,
            "cut_ok": ok_count,
            "labeled_shapes": sum(len(v) for v in shapes.values()),
        },
        "shapes": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"剪法 {total} 种 → 能展平 {ok_count} 种 → 形状去重 {len(rows)} 种")
    for r in rows:
        print(f"  {r['kind']:>6}  {r['w']}×{r['h']}  剪法 {r['cuts']:>2} 种  {r['cells']}")


if __name__ == "__main__":
    main()
