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

# 一二年级：教材没有「单元要素」页，用单元目标按类归。六类覆盖那四册全部 140 条目标。
LOW_BOOKS = [("chn-g1a", "1上"), ("chn-g1b", "1下"), ("chn-g2a", "2上"), ("chn-g2b", "2下")]
LOW_LINES = ["识字写字", "拼音", "语言知识", "朗读背诵", "口语交际", "写话"]


def low_kind(g):
    t, tx = g["type"], g["text"]
    if t in ("read_char", "write_char"):
        return "识字写字"
    if t.startswith("pinyin"):
        return "拼音"
    if t == "skill":
        if tx.startswith("口语交际《"):
            return "口语交际"
        if tx.startswith("写话《"):
            return "写话"
        return "语言知识"
    if t in ("text", "culture"):
        return "朗读背诵"
    return "语言知识"


low_items = collections.defaultdict(list)
for bid, lab in LOW_BOOKS:
    d = json.loads((DER / bid / "knowledge_index.json").read_text(encoding="utf-8"))
    for u in d["units"]:
        bucket = collections.defaultdict(list)
        for g in (u.get("goals") or []):
            bucket[low_kind(g)].append(g["text"])
        # 书页只认 ?l=<课>，没有 ?u=；落到该单元的第一课，单元名就在页面上
        lessons = u.get("lessons") or []
        first_l = next((x for x in lessons if re.search(r"-l\d+$", x)),
                       lessons[0] if lessons else None)
        href = ("chn/%s/index.html?l=%s" % (bid, first_l)) if first_l else "chn/%s/index.html" % bid
        for name, texts in bucket.items():
            low_items[name].append({
                "b": lab, "u": u["name"], "i": 0,
                "n": texts[0] if len(texts) == 1 else "%s 等 %d 条" % (texts[0], len(texts)),
                "all": texts, "p": None, "bid": bid, "l": first_l,
                "href": href,
            })

data = json.loads(SRC.read_text(encoding="utf-8"))
by_name = {l["name"]: l for l in data["lines"]}

missing = sorted(set(by_name) - set(KIND))
if missing:
    raise SystemExit("有能力线没标读/写：%s" % missing)

for name in LOW_LINES:
    items = sorted(low_items.get(name, []), key=lambda it: (LIDX[it["b"]], it["u"]))
    by_name[name] = {"name": name, "items": items, "n": len(items)}

# 区顺序：一二年级 → 读 → 写
order = (LOW_LINES
         + [n for n in LINES if KIND[n] == "read"]
         + [n for n in LINES if KIND[n] == "write"])
kind_of = dict(KIND)
for n in LOW_LINES:
    kind_of[n] = "low"

points = []
themes = []
x = PAD_LEFT
zones = []

for zi, kind in enumerate(("low", "read", "write")):
    names = [n for n in order if kind_of[n] == kind]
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
                    "low": 1 if kind == "low" else 0,
                    "href": it.get("href") or (
                        ("chn/%s/index.html?l=%s" % (it["bid"], it["l"])) if it.get("l") else ""),
                })
        x += width
    # 低段区只覆盖下面四层：上面是空的，就不用整片底色，免得看成「低段到三年级就没了」
    if kind == "low":
        zy = H - PAD_BOTTOM - (len(LOW) - 1) * LAYER_GAP - 26
        zh = (len(LOW) - 1) * LAYER_GAP + 52
    else:
        zy = PAD_TOP - 26
        zh = H - PAD_BOTTOM - PAD_TOP + 40
    zones.append({
        "name": {"low": "一二年级 · 单元目标（教材没有要素栏）",
                 "read": "读 · 读懂别人写的",
                 "write": "写 · 自己写出来"}[kind],
        "x": zx, "w": x - zx, "y": zy, "h": zh, "titleY": zy - 14,
        "fill": {"low": "#f8f1e3", "read": "#faf4e8", "write": "#f3f7ee"}[kind],
    })
    x += ZONE_GAP

W = x - ZONE_GAP + PAD_RIGHT

longest = max([t for t in themes if t["kind"] != "low"], key=lambda t: t["n"])
low_n = sum(t["n"] for t in themes if t["kind"] == "low")

payload = {
    "W": round(W), "H": H,
    "padTop": PAD_TOP, "padBottom": PAD_BOTTOM, "padLeft": PAD_LEFT, "padRight": PAD_RIGHT,
    "layers": [{"label": LAYERS[i], "y": H - PAD_BOTTOM - i * LAYER_GAP} for i in range(len(LAYERS))],
    "lines": themes,
    "zones": zones,
    "points": points,
    "longest": {"name": longest["name"], "n": longest["n"]},
    "lowN": low_n, "lowLines": len(LOW_LINES),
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

print("点 %d 条 | 线 %d 条（低段 %d 条 / %d 条目标）| 画布 %d × %d" % (
    len(points), len(themes), len(LOW_LINES), low_n, payload["W"], H))
for t in themes:
    bells = ",".join(LAYERS[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  [%s] %-12s %2d 次 | 单册最多 %d | %s" % (
        {"low": "低", "read": "R", "write": "W"}[t["kind"]], t["name"], t["n"],
        t["maxCount"], bells))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
