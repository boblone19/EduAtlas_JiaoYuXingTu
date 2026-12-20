# -*- coding: utf-8 -*-
"""生成 output/web/map.html —— 小学数学 193 条概念按册次与主题排开的概念地图

主题归属按 102 个单元显式指定（不靠关键词猜）。活动与复习不进主图，单列。
"""
import json, os, collections

ROOT = r"D:\Bob\Documents\Github\elementary-school"
SRC = os.path.join(ROOT, "data", "derived", "concepts.json")
TPL = os.path.join(ROOT, "web", "templates", "map.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "map.html")

# ---------- 主题映射与册次顺序抽到 unit_theme.py，网格图 / 星图 / 链条三处共用 ----------
from unit_theme import UNIT_THEME, LAYERS, LAYER_LABEL, THEME_ORDER, THEME_NOTE

COL = 20          # 带内列距（两层错开后排成两行）
ROW_OFF = 10      # 同层两行之间的上下偏移
BAND_PAD = 11
LAYER_GAP = 60
PAD_TOP, PAD_BOTTOM, PAD_LEFT, PAD_RIGHT = 54, 118, 66, 26

H = PAD_TOP + (len(LAYERS) - 1) * LAYER_GAP + PAD_BOTTOM

data = json.load(open(SRC, encoding="utf-8"))
cs = [c for c in data["concepts"] if c["subject"] == "math"]

missing = sorted(set(c["unit_id"] for c in cs) - set(UNIT_THEME))
if missing:
    raise SystemExit("有单元没有指定主题：%s" % missing)

offchain = []
main = []
for c in cs:
    theme = UNIT_THEME[c["unit_id"]]
    if theme == "综合实践" or c["type"] not in ("concept", "skill"):
        offchain.append(c)
    else:
        c["_theme"] = theme
        main.append(c)

# 层内排序位置
layer_of = {}
for i, (g, s) in enumerate(LAYERS):
    layer_of[(g, s)] = i

by_theme = collections.defaultdict(list)
for c in main:
    by_theme[c["_theme"]].append(c)

# 主题按教材先出现的顺序排（THEME_ORDER，从 UNIT_THEME 反推），不按条数。
# 按条数降序会让「乘除法」跑到「数的认识」左边——一上 u2 就在认 20 以内的数，
# 两位数乘除要到二上，列序要跟教材走，不跟条数走。
_ti = {t: i for i, t in enumerate(THEME_ORDER)}
_extra = sorted(t for t in by_theme if t not in _ti)
if _extra:
    raise SystemExit("有主题没进 THEME_ORDER：%s" % _extra)
theme_order = sorted(by_theme.keys(), key=lambda t: _ti[t])

points = []
themes = []
x = PAD_LEFT
for ti, name in enumerate(theme_order):
    items = by_theme[name]
    per_layer = collections.Counter(layer_of[(c["grade"], c["semester"])] for c in items)
    max_n = max(per_layer.values()) if per_layer else 1
    cols_needed = (max_n + 1) // 2          # 同层两行错开，列数减半
    width = cols_needed * COL + BAND_PAD * 2
    counts = [0] * len(LAYERS)
    for li, n in per_layer.items():
        counts[li] = n
    themes.append({
        "name": name, "x": x, "cx": x + width / 2.0, "w": width,
        "n": len(items), "counts": counts, "maxCount": max_n,
        "sep": ti > 0, "band": ti % 2 == 0,
        "labelY": (H - PAD_BOTTOM + 20) if ti % 2 == 0 else (H - PAD_BOTTOM + 54),
    })
    # 每层内按单元序、再按 id 排
    for li in range(len(LAYERS)):
        group = [c for c in items if layer_of[(c["grade"], c["semester"])] == li]
        group.sort(key=lambda c: (c["unit_index"] or 0, c["id"]))
        for k, c in enumerate(group):
            col, row = k // 2, k % 2
            px = x + BAND_PAD + (col + 0.5) * COL
            py = H - PAD_BOTTOM - li * LAYER_GAP + (ROW_OFF if row else -ROW_OFF)
            cl = len(c["clauses"]) or 1
            points.append({
                "x": round(px, 1), "y": py, "r": round(min(3.6 + 0.85 * (cl - 1), 6.4), 1),
                "t": ti, "li": li,
                "book": LAYER_LABEL[li], "unit": c["unit_name"] or "",
                "name": c["name"], "text": c["text"],
                "pg": c["printed_page"], "ty": c["type"],
                "tyCn": "概念" if c["type"] == "concept" else "技能",
            })
    x += width

W = x + PAD_RIGHT

longest = max(themes, key=lambda t: t["n"])

payload = {
    "W": round(W), "H": H,
    "padTop": PAD_TOP, "padBottom": PAD_BOTTOM, "padLeft": PAD_LEFT, "padRight": PAD_RIGHT,
    "layers": [{"label": LAYER_LABEL[i], "y": H - PAD_BOTTOM - i * LAYER_GAP}
               for i in range(len(LAYERS))],
    "themes": themes,
    "points": points,
    "longest": {"name": longest["name"], "n": longest["n"]},
    "offchain": [{"book": LAYER_LABEL[layer_of[(c["grade"], c["semester"])]],
                  "unit": c["unit_name"] or "", "text": c["text"]} for c in offchain],
}

tpl = open(TPL, encoding="utf-8").read()
tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
html = tpl.replace("{{TOKENS}}", tokens).replace(
    "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
# 主题数会随拆分变（20 -> 23），正文里的数字一律从数据来，别再写死
html = (html.replace("{{N_THEME}}", str(len(themes)))
            .replace("{{N_CHAIN}}", str(len(themes)))
            .replace("{{N_OFF}}", str(len(offchain))))

# 「只看图会问的几件事」：只给写了 THEME_NOTE 的主题出条，按 THEME_ORDER 顺序
notes = "".join(
    '<div class="note"><b>%s</b><span>%s</span></div>' % (th, THEME_NOTE[th])
    for th in THEME_ORDER if th in THEME_NOTE)
html = html.replace("{{NOTES}}", notes)

# viewBox 按实际宽度修正
html = html.replace('viewBox="0 0 1700 792"', 'viewBox="0 0 %d %d"' % (payload["W"], H))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)

print("主图 %d 条 | 未上链 %d 条 | 主题 %d 个" % (len(points), len(offchain), len(themes)))
print("画布 %d × %d" % (payload["W"], H))
print("\n主题（按教材顺序）:")
for t in themes:
    bells = ",".join(LAYER_LABEL[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  %-10s %2d 条 | 最大单册 %d | %s" % (t["name"], t["n"], t["maxCount"], bells))
print("\n最长链: %s %d 条" % (longest["name"], longest["n"]))
print("\n未上链 %d 条（活动/复习）:" % len(offchain))
for c in offchain[:6]:
    print("   ", LAYER_LABEL[layer_of[(c["grade"], c["semester"])]], c["unit_name"], "|", c["text"][:40])
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")
