# -*- coding: utf-8 -*-
"""生成 output/web/chnmap.html —— 小学语文按两条轴排开

视图①「能力线 × 册次」：128 条单元要素原文，只画三上–六下 8 层，一二年级教材不设单元要素页。
视图②「概念 / 识字 / 方法」：436 条单元目标按类别堆叠，12 册全含（含一二年级）。
两条轴性质不同，放在同一页用视图切换，但各自独立成块、数据分两次注入。
"""
import json, os, collections

from chn_lines import LINES, KIND
from chn_buckets import build_payload as build_buckets

ROOT = r"D:\Bob\Documents\Github\elementary-school"
SRC = os.path.join(ROOT, "data", "derived", "chn_lines.json")
TPL = os.path.join(ROOT, "web", "templates", "chnmap.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "chnmap.html")

LOW = ["1上", "1下", "2上", "2下"]      # 一二年级：教材没有单元要素页，只画类别条
HIGH = ["3上", "3下", "4上", "4下", "5上", "5下", "6上", "6下"]
LAYERS = LOW + HIGH                     # 纵轴 12 层，低段 4 层只有类别带
LIDX = {k: i for i, k in enumerate(LAYERS)}

COL = 20
ROW_OFF = 9
BAND_PAD = 12
MIN_W = 88
ZONE_GAP = 20
LAYER_GAP = 62
BAND_W = 108        # 左侧「一二年级」类别带宽度
BAND_GAP = 30
PAD_TOP, PAD_BOTTOM, PAD_LEFT, PAD_RIGHT = 54, 122, 68, 26

H = PAD_TOP + (len(LAYERS) - 1) * LAYER_GAP + PAD_BOTTOM

data = json.load(open(SRC, encoding="utf-8"))
by_name = {l["name"]: l for l in data["lines"]}

missing = sorted(set(by_name) - set(KIND))
if missing:
    raise SystemExit("有能力线没标读/写：%s" % missing)

# 读区在前、写区在后；区内按次数降序
order = ([n for n in LINES if KIND[n] == "read"]
         + [n for n in LINES if KIND[n] == "write"])
order.sort(key=lambda n: 0)  # 保持 LINES 里的语义顺序，不按次数打乱

points = []
themes = []
x = PAD_LEFT + BAND_W + BAND_GAP
zones = []

for zi, kind in enumerate(("read", "write")):
    names = [n for n in order if KIND[n] == kind]
    zx = x
    for name in names:
        arr = by_name[name]["items"]
        per = collections.Counter(i["b"] for i in arr)
        max_n = max(per.values()) if per else 1
        cols = (max_n + 1) // 2
        width = max(MIN_W, cols * COL + BAND_PAD * 2)
        counts = [per.get(LAYERS[k], 0) for k in range(len(LAYERS))]
        themes.append({
            "name": name, "x": x, "cx": x + width / 2.0, "w": width,
            "n": len(arr), "counts": counts, "maxCount": max_n,
            "sep": name != names[0], "kind": kind,
            "labelY": (H - PAD_BOTTOM + 28) if (names.index(name) % 2 == 0)
                      else (H - PAD_BOTTOM + 76),
        })
        # 同层多条形内居中错开成两行
        for li in range(len(LAYERS)):
            group = [i for i in arr if i["b"] == LAYERS[li]]
            group.sort(key=lambda i: (i["u"], i["i"]))
            ncol = max(1, cols)
            left = x + (width - ncol * COL) / 2.0
            for k, it in enumerate(group):
                col, row = k // 2, k % 2
                px = left + (min(col, ncol - 1) + 0.5) * COL
                py = H - PAD_BOTTOM - li * LAYER_GAP + (ROW_OFF if row else -ROW_OFF)
                points.append({
                    "x": round(px, 1), "y": py, "r": 4.7,
                    "t": len(themes) - 1, "li": li,
                    "book": it["b"], "unit": it["u"], "line": name,
                    "text": it["n"], "pg": it["p"],
                    "pos": (by_name[name]["items"].index(it) + 1), "total": by_name[name]["n"],
                    "zw": 1 if kind == "write" else 0,
                    "href": ("chn/%s/index.html?l=%s" % (it["bid"], it["l"])) if it.get("l") else "",
                })
        x += width
    zones.append({
        "name": "读 · 读懂别人写的" if kind == "read" else "写 · 自己写出来",
        "x": zx, "w": x - zx,
        "fill": "#faf4e8" if kind == "read" else "#f3f7ee",
    })
    x += ZONE_GAP

W = x - ZONE_GAP + PAD_RIGHT

longest = max(themes, key=lambda t: t["n"])

sk_payload = build_buckets()      # 第二视图的数据（12 册三桶，口径在 chn_buckets.py）

# 左侧「一二年级」类别带：这四册没有单元要素页，画不出能力线点，
# 但它们的单元目标是有类别的（概念 / 识字 / 说 / 写 / 其他），画成四根堆叠横条。
SEG_ORDER = [("con", "#b4691f"), ("lit", "#dfb183"), ("oral", "#a3b072"),
             ("compose", "#4c5a2d"), ("other", "#c9cfb8")]
BAND_MAX = float(sk_payload["maxTotal"])
band_rows = []
for i, bk in enumerate(sk_payload["books"][:len(LOW)]):
    segs, acc = [], 0.0
    for key, col in SEG_ORDER:
        n = bk.get(key, 0)
        if not n:
            continue
        seg_w = BAND_W * n / BAND_MAX
        segs.append({"x": round(PAD_LEFT + acc, 1), "w": round(seg_w, 1), "c": col, "n": n})
        acc += seg_w
    band_rows.append({"label": bk["label"], "total": bk["total"], "segs": segs,
                      "detail": "概念 %d · 识字 %d · 说 %d · 写 %d · 其他 %d" % (
                          bk["con"], bk["lit"], bk["oral"], bk["compose"], bk["other"])})
payload = {
    "W": round(W), "H": H,
    "padTop": PAD_TOP, "padBottom": PAD_BOTTOM, "padLeft": PAD_LEFT, "padRight": PAD_RIGHT,
    "layers": [{"label": LAYERS[i], "y": H - PAD_BOTTOM - i * LAYER_GAP} for i in range(len(LAYERS))],
    "lines": themes,
    "zones": zones,
    "points": points,
    "lowband": {"x": PAD_LEFT, "w": BAND_W,
                "rows": [dict(r, y=H - PAD_BOTTOM - i * LAYER_GAP) for i, r in enumerate(band_rows)]},
    "longest": {"name": longest["name"], "n": longest["n"]},
}

tpl = open(TPL, encoding="utf-8").read()
tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
html = html.replace("/*__SK__*/null", json.dumps(sk_payload, ensure_ascii=False))
html = html.replace('viewBox="0 0 1700 700"', 'viewBox="0 0 %d %d"' % (payload["W"], H))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)

print("点 %d 条 | 线 %d 条 | 画布 %d × %d" % (len(points), len(themes), payload["W"], H))
for t in themes:
    bells = ",".join(LAYERS[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  [%s] %-12s %2d 次 | 单册最多 %d | %s" % (
        KIND[t["name"]][0].upper(), t["name"], t["n"], t["maxCount"], bells))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
