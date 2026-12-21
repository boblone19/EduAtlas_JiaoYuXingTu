# -*- coding: utf-8 -*-
"""生成 output/web/mathematics.html —— 人教版数学 18 册（小学 12 + 初中 6）按册次与主题排开的概念地图

主题归属按单元显式指定（不靠关键词猜）。活动与复习不进主图，单列。
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
SRC = os.path.join(ROOT, "data", "derived", "concepts.json")
TPL = os.path.join(ROOT, "web", "templates", "mathematics.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "mathematics.html")

# ---------- 主题映射与册次顺序抽到 unit_theme.py，网格图 / 星图 / 链条三处共用 ----------
from unit_theme import (UNIT_THEME, LAYERS, LAYER_LABEL, THEME_ORDER, THEME_NOTE,
                        book_of)

COL = 20          # 带内列距（两层错开后排成两行）
ROW_OFF = 10      # 同层两行之间的上下偏移
BAND_PAD = 11
LAYER_GAP = 60
# 左边距要装得下「一年级上」这种四字册名：字号 17、右对齐锚在 padLeft-16，
# 旧的 66 只留出 50px，头一个字被 SVG 左边界切掉，屏幕上读成「年级上」（2026-12-21 用户报的）
# 底部要装下两排旋转 -40° 的主题名（最长「运算与数量关系」7 字 ≈ 88px，竖向量约 57px），
# 旧的 118 只够一排，第二排被 SVG 底边切掉一截
PAD_TOP, PAD_BOTTOM, PAD_LEFT, PAD_RIGHT = 54, 152, 104, 26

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

# D-191：初中六册接进同一张网格（第 13–18 行），与星系图「同一盘另立大星云」口径一致。
# 主题列不新开：初中单元一律挂到小学已有的列上（见 unit_theme 的注释），
# 所以这张图的横向结构与小学那张完全相同，只是往上长了三段年级。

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

# 小学 12 册与初中 6 册的分界：画在 六年级下 与 七年级上 之间，让「往上三段是初中」不用数格子
STAGE_Y = H - PAD_BOTTOM - 11.5 * LAYER_GAP

payload = {
    "W": round(W), "H": H, "stageY": round(STAGE_Y, 1),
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
            .replace("{{N_OFF}}", str(len(offchain)))
            .replace("{{N_MAIN}}", str(len(points)))
            .replace("{{N_GOAL}}", str(len(points) + len(offchain))))

# 「只看图会问的几件事」：只给写了 THEME_NOTE 的主题出条，按 THEME_ORDER 顺序
notes = "".join(
    '<div class="note"><b>%s</b><span>%s</span></div>' % (th, THEME_NOTE[th])
    for th in THEME_ORDER if th in THEME_NOTE)
html = html.replace("{{NOTES}}", notes)

# ---------- 图上看不出来的四件事 ----------
# 逐列图注回答「这一列装了什么」，这一块回答「整张图的形状是怎么来的」。
# 每条都由 UNIT_THEME 算出来，key 关系用 assert 守住：数据一变脚本就报错，
# 不让图上的话和数脱节（和语文那张图下方那几条读数是同一套做法）。
# 这里的读数按 18 册（小学 12 + 初中 6）算，和图上画的完全同一批点：
# 早先只数小学 12 册，是因为初中不在图上；接了初中还只数小学，就会出现
# 「圆只在一册出现过」这种和右侧图例自相矛盾的话（圆在六上、九上各一段）。
# 统计基数用「画进主图的那些单元」，不是整张 UNIT_THEME：
# 六上「生活中的负数」在 UNIT_THEME 里归数的认识，但它是活动页、图上没有点，
# 按 UNIT_THEME 数会写成「跨 8 册」，而读者在图上只数得到 7 册。
_unit_theme = {c["unit_id"]: UNIT_THEME[c["unit_id"]] for c in main}
_th_units = collections.Counter(t for t in _unit_theme.values() if t != "综合实践")
_th_books = collections.defaultdict(set)
for _u, _t in _unit_theme.items():
    if _t != "综合实践":
        _th_books[_t].add(book_of(_u))
_once = sorted((t for t in _th_books if len(_th_books[t]) == 1),
               key=lambda t: sorted(_th_books[t])[0])
_g1a = [u for u in UNIT_THEME if book_of(u) == "math-g1a"]
NUM = ("数的认识", "加减法", "乘除法", "运算与数量关系")
GEO = ("平面图形", "立体图形", "线与角", "观察物体",
       "图形的运动", "周长", "面积", "体积与容积", "圆")
_g1a_num = [u for u in _g1a if UNIT_THEME[u] in NUM]
_g1a_geo = [u for u in _g1a if UNIT_THEME[u] in GEO]

assert _th_units["数的认识"] == 9 and len(_th_books["数的认识"]) == 7, "数的认识的口径变了"
assert len(_once) == 3 and _once == ["周长", "因数与倍数", "比和比例"], "只在一册出现的主题变了，读数要重算"
assert len(_g1a_num) == 4 and len(_g1a_geo) == 1, "一上的单元结构变了，读数要重写"

# 每册的条数（只算画进主图的点）：用来看负担分布，18 册全算
_per_book = collections.Counter(p["li"] for p in points)
_li_of = dict((l, i) for i, l in enumerate(LAYER_LABEL))
_busy = max(_per_book, key=lambda i: _per_book[i])
_thin_n = min(_per_book.values())
_thin_labs = [LAYER_LABEL[i] for i in sorted(_per_book) if _per_book[i] == _thin_n]
_top3 = _th_units.most_common(3)
_n_unit = sum(_th_units.values())
assert LAYER_LABEL[_busy] == "八年级下", "最挤的一册变了，读数要重写"
assert _thin_labs == ["一年级上", "二年级上", "二年级下"], "最稀的册变了（原来是三册并列），读数要重写"

reads = "".join('<div class="note"><b>%s</b><span>%s</span></div>' % (a, b) for a, b in [
    ("只教一次",
     "%d 条线里只有 %d 条只在一册出现过：%s。它们不像「贯穿九年的能力」，"
     "更像「安排在某一个学期的一件事」——图上看着单薄，是教材就这么排的，不是漏抽。"
     "反过来，数的认识、平面图形、式与方程从一年级一直长到九年级，那几列密到发黑也不是凑出来的。"
     % (len(THEME_ORDER), len(_once), "、".join(_once))),
    ("三成单元",
     "%d 个知识单元里，前三条线（%s）就占了 %d 个，接近三成；其余 %d 条线分七成。"
     "所以这图不是均匀的网格——左边几列又高又密，右边很多列只有一个格。"
     % (_n_unit, " / ".join("%s %d" % (t, n) for t, n in _top3),
        sum(n for _, n in _top3), len(_th_units) - 3)),
    ("负担不均",
     "%s 一册 %d 条，是最稀的%s（%s，各 %d 条）的三倍多——初中这一册把一次函数、勾股定理、数据的分析三块压在一起。"
     "但条数不等于难度：六上六下只有 %d、%d 条，一条却往往顶低年级几条。"
     % (LAYER_LABEL[_busy], _per_book[_busy],
        "三册" if len(_thin_labs) > 1 else "一册", "、".join(_thin_labs), _thin_n,
        _per_book[_li_of["六年级上"]], _per_book[_li_of["六年级下"]])),
    ("一年级",
     "一上 7 个单元里 %d 个是认数与加减（20 以内），图形只有 %d 个，"
     "另外 2 个是综合实践。低年级的重心在数，不在形——这张图最下面那几格的密度就是这么来的。"
     % (len(_g1a_num), len(_g1a_geo))),
])
html = html.replace("{{READS}}", reads)

# viewBox 按实际宽度修正
html = html.replace('viewBox="0 0 1700 792"', 'viewBox="0 0 %d %d"' % (payload["W"], H))
# 1:1 画：宽高写进 svg 属性，配合模板里 .chart svg{width:auto}，不按容器缩（缩了字就读不出来）
html = html.replace('<svg id="map" viewBox="0 0 %d %d"' % (payload["W"], H),
                    '<svg id="map" width="%d" height="%d" viewBox="0 0 %d %d"'
                    % (payload["W"], H, payload["W"], H))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)

# D-153：map.html 改名 mathematics.html（"map" 一个词同时指数学网格图和所有地图，读不出是什么）。
# D-154：跳转壳不再落在 output/web/ 根上，统一收进 _legacy/_redirects/ 当"旧地址映射表"存档。
from _redirect import STUB_DIR, write_stub
write_stub(os.path.join(ROOT, STUB_DIR, "map.html"), "../../mathematics.html",
           "数学概念地图已改名为 mathematics.html", label="mathematics.html")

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

