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

# ---------- 102 个单元 → 主题 ----------
UNIT_THEME = {
    "math-g1a-u1": "综合实践", "math-g1a-u2": "数的认识", "math-g1a-u3": "数的认识",
    "math-g1a-u4": "图形的认识", "math-g1a-u5": "数的认识", "math-g1a-u6": "加减法",
    "math-g1a-u7": "综合实践",
    "math-g1b-u1": "图形的认识", "math-g1b-u2": "加减法", "math-g1b-u3": "数的认识",
    "math-g1b-u4": "加减法", "math-g1b-u5": "加减法", "math-g1b-u6": "加减法",
    "math-g1b-u7": "常见的量", "math-g1b-u8": "综合实践",
    "math-g2a-u1": "统计", "math-g2a-u2": "乘除法", "math-g2a-u3": "乘除法",
    "math-g2a-u4": "综合实践", "math-g2a-u5": "常见的量", "math-g2a-u6": "常见的量",
    "math-g2a-u7": "乘除法", "math-g2a-u8": "综合实践",
    "math-g2b-u1": "常见的量", "math-g2b-u2": "乘除法", "math-g2b-u3": "乘除法",
    "math-g2b-u4": "数的认识", "math-g2b-u5": "加减法", "math-g2b-u6": "综合实践",
    "math-g2b-u7": "综合实践",
    "math-g3a-u1": "图形的认识", "math-g3a-u2": "运算与数量关系", "math-g3a-u3": "常见的量",
    "math-g3a-u4": "常见的量", "math-g3a-u5": "乘除法", "math-g3a-u6": "综合实践",
    "math-g3a-u7": "图形的认识", "math-g3a-u8": "分数", "math-g3a-u9": "综合实践",
    "math-g3b-u1": "图形的运动", "math-g3b-u2": "乘除法", "math-g3b-u3": "周长",
    "math-g3b-u4": "面积", "math-g3b-u5": "统计", "math-g3b-u6": "常见的量",
    "math-g3b-u7": "小数", "math-g3b-u8": "综合实践",
    "math-g4a-u1": "数的认识", "math-g4a-u2": "数的认识", "math-g4a-u3": "图形的认识",
    "math-g4a-u4": "乘除法", "math-g4a-u5": "运算与数量关系", "math-g4a-u6": "图形的认识",
    "math-g4a-u7": "统计", "math-g4a-u8": "综合实践", "math-g4a-u9": "综合实践",
    "math-g4b-u1": "运算与数量关系", "math-g4b-u2": "图形的认识", "math-g4b-u3": "运算与数量关系",
    "math-g4b-u4": "小数", "math-g4b-u5": "图形的认识", "math-g4b-u6": "小数",
    "math-g4b-u7": "图形的运动", "math-g4b-u8": "统计", "math-g4b-u9": "综合实践",
    "math-g4b-u10": "综合实践",
    "math-g5a-u1": "图形的认识", "math-g5a-u2": "小数", "math-g5a-u3": "小数",
    "math-g5a-u4": "图形的运动", "math-g5a-u5": "式与方程", "math-g5a-u6": "面积",
    "math-g5a-u7": "综合实践", "math-g5a-u8": "可能性", "math-g5a-u9": "综合实践",
    "math-g5b-u1": "图形的认识", "math-g5b-u2": "因数与倍数", "math-g5b-u3": "体积与容积",
    "math-g5b-u4": "综合实践", "math-g5b-u5": "分数", "math-g5b-u6": "图形的运动",
    "math-g5b-u7": "分数", "math-g5b-u8": "综合实践", "math-g5b-u9": "统计",
    "math-g5b-u10": "综合实践", "math-g5b-u11": "综合实践",
    "math-g6a-u1": "位置与方向", "math-g6a-u2": "分数", "math-g6a-u3": "分数",
    "math-g6a-u4": "数的认识", "math-g6a-u5": "圆", "math-g6a-u6": "综合实践",
    "math-g6a-u7": "百分数", "math-g6a-u8": "综合实践", "math-g6a-u9": "综合实践",
    "math-g6b-u1": "数的认识", "math-g6b-u2": "百分数", "math-g6b-u3": "百分数",
    "math-g6b-u4": "体积与容积", "math-g6b-u5": "比和比例", "math-g6b-u6": "比和比例",
    "math-g6b-u7": "综合实践",
}

LAYERS = [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (3, "a"), (3, "b"),
          (4, "a"), (4, "b"), (5, "a"), (5, "b"), (6, "a"), (6, "b")]
LAYER_LABEL = ["%d%s" % (g, "上" if s == "a" else "下") for g, s in LAYERS]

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

# 主题按条数降序
theme_order = sorted(by_theme.keys(), key=lambda t: (-len(by_theme[t]), t))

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

# viewBox 按实际宽度修正
html = html.replace('viewBox="0 0 1700 792"', 'viewBox="0 0 %d %d"' % (payload["W"], H))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)

print("主图 %d 条 | 未上链 %d 条 | 主题 %d 个" % (len(points), len(offchain), len(themes)))
print("画布 %d × %d" % (payload["W"], H))
print("\n主题（按条数）:")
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
