# -*- coding: utf-8 -*-
"""生成 output/web/chnmap.html —— 小学语文 12 册，同一张点阵

一张图，四条信息：
  纵轴 1上–6下 共 12 册；横轴分三个区——
    ① 一二年级区（6 列）：那四册教材没有「单元要素」扉页，用**单元目标**归类，一个单元一类一个点
    ② 读区（8 列）、③ 写区（8 列）：三上–六下 128 条单元要素原文归成的 16 条能力线
两套数据来源不同，但画法一样：同一层高、同一种圆点、同一条竖线连相邻册。
区别写在区标题、tooltip（「目标」/「要素」）和页头说明里，不混在数据里。
"""
import json, os, re, collections
from pathlib import Path

from chn_lines import LINES, KIND
from chn_buckets import build_payload as build_buckets

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SRC = ROOT / "data" / "derived" / "chn_lines.json"
TPL = ROOT / "web" / "templates" / "chnmap.html"
TOKENS = ROOT / "web" / "templates" / "tokens.css"
OUT = ROOT / "output" / "web" / "chnmap.html"

LOW = ["1上", "1下", "2上", "2下"]
HIGH = ["3上", "3下", "4上", "4下", "5上", "5下", "6上", "6下"]
LAYERS = LOW + HIGH
LIDX = {k: i for i, k in enumerate(LAYERS)}

COL = 20
ROW_OFF = 9
BAND_PAD = 12
MIN_W = 78
ZONE_GAP = 26
LAYER_GAP = 62
PAD_TOP, PAD_BOTTOM, PAD_LEFT, PAD_RIGHT = 54, 122, 68, 26

H = PAD_TOP + (len(LAYERS) - 1) * LAYER_GAP + PAD_BOTTOM

# 一二年级：教材没有「◎ 语文要素」扉页（unit_elements.json 的 units 为空）。
# 这里用 data/derived/chn/low_elements.json —— 从单元目标**归纳**出的 13 条「要素式」表述，
# 归到同样的 16 条能力线上，画法与三到六年级一致，用**空心点**标明「不是教材原文」。
LOW_BOOKS = [("chn-g1a", "1上"), ("chn-g1b", "1下"), ("chn-g2a", "2上"), ("chn-g2b", "2下")]
_low_meta = dict(LOW_BOOKS)
_low_raw = json.loads((DER / "low_elements.json").read_text(encoding="utf-8"))
_idx_cache = {}


def _unit_of(book, uid):
    if book not in _idx_cache:
        _idx_cache[book] = json.loads(
            (DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    return next(u for u in _idx_cache[book]["units"] if u["unit_id"] == uid)


low_rows = []
for e in _low_raw["items"]:
    if e["line"] not in KIND:
        raise SystemExit("归纳出的线名不在 16 条里：%s" % e["line"])
    u = _unit_of(e["book"], e["unit_id"])
    lessons = u.get("lessons") or []
    first_l = next((x for x in lessons if re.search(r"-l\d+$", x)),
                   lessons[0] if lessons else None)
    low_rows.append({
        "line": e["line"], "b": _low_meta[e["book"]], "u": u["name"], "i": 0,
        "n": e["text"], "basis": e["basis"], "p": None, "bid": e["book"], "l": first_l,
        "derived": 1,
        "href": ("chn/%s/index.html?l=%s" % (e["book"], first_l)) if first_l
                else "chn/%s/index.html" % e["book"],
    })

data = json.loads(SRC.read_text(encoding="utf-8"))
by_name = {l["name"]: l for l in data["lines"]}

missing = sorted(set(by_name) - set(KIND))
if missing:
    raise SystemExit("有能力线没标读/写：%s" % missing)

for r in low_rows:
    by_name[r["line"]]["items"].append(r)

# 区顺序：读区 → 写区（一二年级的归纳点并入同一条线，不再单开列）
order = ([n for n in LINES if KIND[n] == "read"]
         + [n for n in LINES if KIND[n] == "write"])

points = []
themes = []
x = PAD_LEFT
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
                    "text": it["n"], "all": it.get("all") or [],
                    "pg": it["p"],
                    "pos": (arr.index(it) + 1), "total": by_name[name]["n"],
                    "zw": 1 if kind == "write" else 0,
                    "dv": it.get("derived", 0),
                    "basis": it.get("basis", ""),
                    "href": it.get("href") or (
                        ("chn/%s/index.html?l=%s" % (it["bid"], it["l"])) if it.get("l") else ""),
                })
        x += width
    zones.append({
        "name": {"read": "读 · 读懂别人写的",
                 "write": "写 · 自己写出来"}[kind],
        "x": zx, "w": x - zx, "y": PAD_TOP - 26, "h": H - PAD_BOTTOM - PAD_TOP + 40,
        "titleY": PAD_TOP - 26 - 14,
        "fill": {"read": "#faf4e8", "write": "#f3f7ee"}[kind],
    })
    x += ZONE_GAP

W = x - ZONE_GAP + PAD_RIGHT

longest = max(themes, key=lambda t: t["n"])
derived_n = sum(1 for p in points if p["dv"])

payload = {
    "W": round(W), "H": H,
    "padTop": PAD_TOP, "padBottom": PAD_BOTTOM, "padLeft": PAD_LEFT, "padRight": PAD_RIGHT,
    "layers": [{"label": LAYERS[i], "y": H - PAD_BOTTOM - i * LAYER_GAP} for i in range(len(LAYERS))],
    "lines": themes,
    "zones": zones,
    "points": points,
    "longest": {"name": longest["name"], "n": longest["n"]},
    "lowN": derived_n,
    "lowNote": _low_raw["note"],
}

tpl = TPL.read_text(encoding="utf-8")
tokens = TOKENS.read_text(encoding="utf-8") if TOKENS.exists() else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
# 第二块只留四条读数，数字仍由 chn_buckets.py 的 assert 守着
html = html.replace("/*__SK__*/null",
                    json.dumps(build_buckets(), ensure_ascii=False))
# 22 列比原来宽 470px，等比缩会把这 13px 的层标签缩到 8px；固定一个接近 1:1 的宽度，让容器去滚
html = html.replace('viewBox="0 0 1700 700"',
                    'style="width:%dpx" viewBox="0 0 %d %d"' % (int(W * 0.75), payload["W"], H))
html = html.replace('role="img" aria-label="小学语文 128 条单元要素按册次与能力线排布的可视化"',
                    'role="img" aria-label="小学语文 12 册的单元要素与单元目标按册次与列排布的可视化"')

OUT.write_text(html, encoding="utf-8")

print("点 %d 条 | 线 %d 条（其中一二年级归纳 %d 条）| 画布 %d × %d" % (
    len(points), len(themes), derived_n, payload["W"], H))
for t in themes:
    bells = ",".join(LAYERS[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  [%s] %-12s %2d 次 | 单册最多 %d | %s" % (
        {"read": "R", "write": "W"}[t["kind"]], t["name"], t["n"],
        t["maxCount"], bells))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
