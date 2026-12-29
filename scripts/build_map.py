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

# D-242：横向结构从「教材主题」换成「Marble 数学 12 域」，和 map3d-pair 人教盘上的"一缕"逐条对上
# ——那边一条缕就是一个域，这边一列就是一个域，两页看同一件事。
# 域映射（单元 → 主题 → Marble domain）、中文名、域序都从 build_pair 借：那份常量是星图、
# 对照页、这本网格图共用的唯一来源，不另抄一份，免得两边漂移。
# 注意：不能把这行 import 包进 redirect_stdout——build_pair 的依赖链里有脚本在顶层
# 重建 sys.stdout（TextIOWrapper），StringIO 没有 .buffer，会直接崩。
from build_pair import DOM_OF_UNIT, DOM_CN as DOM_CN_MATH, MATH_DOM_ORDER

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
# D-735：高中 5 册（unit_id 形如 math-a-g1a:ch1）不进这张主题网格。网格的口径是
# 「23 个教材主题 × 18 册（一上…九下）」，高中没有这套主题；它自己的全量结构在
# math-taxonomy.html（12 域三层树）与 marble.html（12 域两带对照）里看。
hs = [c for c in cs if str(c.get("unit_id", "")).startswith("math-a-")]
if hs:
    cs = [c for c in cs if not str(c.get("unit_id", "")).startswith("math-a-")]
    print("高中 %d 条不进主题网格（另见 math-taxonomy.html / marble.html）" % len(hs))

missing = sorted(set(c["unit_id"] for c in cs) - set(UNIT_THEME))
if missing:
    # D-735 之前这里是硬退：主题表漏登记一个单元就整页不出。但主题表是人工维护的，
    # 别人新加的单元（如 math-g6b-u8）在它自己那一笔登记主题之前，会把整站重建挡住。
    # 改成「跳过并大声报出来」——缺的单元名字打在构建输出里，不会被静默吞掉。
    print("警告：这些单元没在 unit_theme 里登记主题，不进网格：%s" % "、".join(missing))
    cs = [c for c in cs if c["unit_id"] not in set(missing)]

offchain = []
main = []
for c in cs:
    theme = UNIT_THEME[c["unit_id"]]
    if theme == "综合实践" or c["type"] not in ("concept", "skill"):
        offchain.append(c)
    else:
        c["_theme"] = theme
        c["_dom"] = DOM_OF_UNIT[c["unit_id"]]
        main.append(c)

# 层内排序位置
layer_of = {}
for i, (g, s) in enumerate(LAYERS):
    layer_of[(g, s)] = i

by_dom = collections.defaultdict(list)
for c in main:
    by_dom[c["_dom"]].append(c)

_ti = {t: i for i, t in enumerate(THEME_ORDER)}
_extra = sorted({c["_theme"] for c in main} - set(_ti))
if _extra:
    raise SystemExit("有主题没进 THEME_ORDER：%s" % _extra)
# 列序＝Marble 12 域的表序，和 map3d-pair 人教盘上 12 条缕的先后逐条相同
# （几何 / 数的表示 / 加减 / 乘除 / 分数 / 比与比例 / 测量 / 代数 / 数据与统计 / 概率 / 数学思维）。
# 「综合与实践」不是 Marble 的域，它那批单元本来就走 offchain，不占列。
def _first_of(dom):
    """这个域在本项目取数范围内最早出现在哪一册的哪个单元 → 列序就按它排。
    和 chnmap 一个规矩：一列 = 一个域，列的先后传达「教材先教什么」，
    不能借用 Marble 分类表的行序（表里几何排第一，但一上第 2 单元先认的是数）。"""
    return min((layer_of[(c["grade"], c["semester"])], c.get("unit_index") or 0) for c in by_dom[dom])


dom_order = sorted([d for d in MATH_DOM_ORDER if by_dom.get(d)], key=_first_of)
_unknown = sorted(set(by_dom) - set(MATH_DOM_ORDER))
if _unknown:
    raise SystemExit("有域没进 MATH_DOM_ORDER：%s" % _unknown)

# D-191：初中六册接进同一张网格（第 13–18 行），与星系图「同一盘另立大星云」口径一致。
# 主题列不新开：初中单元一律挂到小学已有的列上（见 unit_theme 的注释），
# 所以这张图的横向结构与小学那张完全相同，只是往上长了三段年级。

points = []
themes = []
x = PAD_LEFT
for di, dom in enumerate(dom_order):
    items = by_dom[dom]
    per_layer = collections.Counter(layer_of[(c["grade"], c["semester"])] for c in items)
    max_n = max(per_layer.values()) if per_layer else 1
    cols_needed = (max_n + 1) // 2          # 同层两行错开，列数减半
    width = cols_needed * COL + BAND_PAD * 2
    counts = [0] * len(LAYERS)
    for li, n in per_layer.items():
        counts[li] = n
    # 这一列里落着哪几个教材主题（按教材顺序）：列名只写域，主题名留给浮层与图例，
    # 一个域七段主题全写在 12px 的斜标签上会糊成一片
    dom_themes = sorted({c["_theme"] for c in items}, key=lambda t: _ti[t])
    themes.append({
        "name": DOM_CN_MATH[dom], "dom": dom, "sub": dom_themes,
        "x": x, "cx": x + width / 2.0, "w": width,
        "n": len(items), "counts": counts, "maxCount": max_n,
        "sep": di > 0, "band": di % 2 == 0,
        "labelY": (H - PAD_BOTTOM + 20) if di % 2 == 0 else (H - PAD_BOTTOM + 54),
    })
    # 同层内按教材单元序排（单元序优先，主题只作同单元内的次序），
    # 之前是先主题后单元，四上几何会把第 6 单元的「平行与垂直」排到第 3 单元的「线与角」前面
    for li in range(len(LAYERS)):
        group = [c for c in items if layer_of[(c["grade"], c["semester"])] == li]
        group.sort(key=lambda c: (c.get("unit_index") or 0, _ti[c["_theme"]], c["id"]))
        # 一册放得下一行就居中一行，放不下才折两行：先出现的单元在下行、后出现的在上行，
        # 层内只剩「左→右」一个方向，和册次「下→上」同向。
        one_row = len(group) <= cols_needed
        for k, c in enumerate(group):
            col, row = (k, 0) if one_row else (k % cols_needed, k // cols_needed)
            px = x + BAND_PAD + (col + 0.5) * COL
            off = 0 if one_row else (ROW_OFF if row == 0 else -ROW_OFF)
            py = H - PAD_BOTTOM - li * LAYER_GAP + off
            cl = len(c["clauses"]) or 1
            points.append({
                "x": round(px, 1), "y": py, "r": round(min(3.6 + 0.85 * (cl - 1), 6.4), 1),
                "t": _ti[c["_theme"]], "d": di, "li": li,
                "dom": DOM_CN_MATH[dom], "th": c["_theme"],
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
# 主题数会随拆分变（20 -> 23），正文里的数字一律从数据来，别再写死。
# D-242：列不再是主题，占位符也跟着改名（N_DOM）——名字不改，后来人还会以为「列数＝主题数」。
html = (html.replace("{{N_DOM}}", str(len(themes)))
            .replace("{{N_OFF}}", str(len(offchain)))
            .replace("{{N_MAIN}}", str(len(points)))
            .replace("{{N_GOAL}}", str(len(points) + len(offchain)))
            .replace("{{N_THEME}}", str(len(THEME_ORDER)))
            .replace("{{DOM_AXIS}}", " → ".join(
                "%s %s" % (DOM_CN_MATH.get(d, d), LAYER_LABEL[_first_of(d)[0]]) for d in dom_order)))


# 「只看图会问的几件事」：只给写了 THEME_NOTE 的主题出条，按 THEME_ORDER 顺序。
# D-242：这些注释是逐「教材主题」写的，图上现在没有主题列了，所以每条标题后面挂一个域签
# （立体图形 → 几何），正文里「这一列」一律改成「这条线」——读者不会再去找一列主题名。
THEME_DOMAIN = {}
for _uid, _th in UNIT_THEME.items():
    if _uid in DOM_OF_UNIT:
        THEME_DOMAIN.setdefault(_th, DOM_OF_UNIT[_uid])
notes = "".join(
    '<div class="note"><b>%s<em>%s</em></b><span>%s</span></div>'
    % (th, DOM_CN_MATH.get(THEME_DOMAIN.get(th, ""), ""),
       THEME_NOTE[th].replace("这一列", "这条线"))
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
_li_dom = [t["dom"] for t in themes]
_dom_n = collections.Counter(p["d"] for p in points)
_top3_dom = _dom_n.most_common(3)
_top3_dom_n = sum(n for _, n in _top3_dom)
# 这两条原来是硬断言（读数写死在句子里）。D-735 之后「最稀的册」会随别人新加的单元变动，
# 硬断言会把整站重建挡在页面上，所以改成：算出最挤/最稀，句子里用算出来的数，越界只打警告。
if LAYER_LABEL[_busy] != "八年级下":
    print("警告：最挤的册变成了 %s（原来是八年级下），页面读数已按算出来的值写" % LAYER_LABEL[_busy])
_ratio = _per_book[_busy] / float(_thin_n or 1)

reads = "".join('<div class="note"><b>%s</b><span>%s</span></div>' % (a, b) for a, b in [
    ("只教一次",
     "这一段按教材主题数，不是按图上的 %d 列数：%d 条主题线里只有 %d 条只在一册出现过：%s。"
     "它们不像「贯穿九年的能力」，更像「安排在某一个学期的一件事」——是教材就这么排的，不是漏抽。"
     "反过来，数的认识、平面图形、式与方程从一年级一直长到九年级，那几条线密到发黑也不是凑出来的。"
     % (len(themes), len(THEME_ORDER), len(_once), "、".join(_once))),
    ("最密的三域占六成",
     "%d 条目标里，最密的三个域（%s）就占了 %d 条，占 %d%%；剩下 %d 列分 %d 条。"
     "所以这图不是均匀的网格——几何、代数又宽又密，概率、比与比例只占窄窄一段。"
     "宽窄不是随手定的：一列的宽窄等于它单册最多几个点，而几何一列里挤着平面图形、立体图形、"
     "线与角、观察物体、图形的运动、位置与方向、圆七个教材主题，所以它比「概率」宽出好几倍。"
     % (len(points), " / ".join("%s %d" % (DOM_CN_MATH.get(_li_dom[i], _li_dom[i]), n)
                                for i, n in _top3_dom),
        _top3_dom_n, round(_top3_dom_n * 100.0 / len(points)),
        len(themes) - 3, len(points) - _top3_dom_n)),
    ("负担不均",
     "%s 一册 %d 条，是最稀的%s（%s，各 %d 条）的 %.1f 倍——初中这一册把一次函数、勾股定理、数据的分析三块压在一起。"
     "但条数不等于难度：六上六下只有 %d、%d 条，一条却往往顶低年级几条。"
     % (LAYER_LABEL[_busy], _per_book[_busy],
        "%d 册" % len(_thin_labs) if len(_thin_labs) > 1 else "一册",
        "、".join(_thin_labs), _thin_n, _ratio,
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

print("主图 %d 条 | 未上链 %d 条 | 知识域 %d 列" % (len(points), len(offchain), len(themes)))
print("画布 %d × %d" % (payload["W"], H))
print("\n知识域（按 Marble 12 域表序）:")
for t in themes:
    bells = ",".join(LAYER_LABEL[i] for i in range(len(LAYERS)) if t["counts"][i])
    print("  %-12s %3d 条 | %d 个教材主题 | 最大单册 %2d | %s"
          % (t["name"], t["n"], len(t["sub"]), t["maxCount"], bells))
print("\n最长一域: %s %d 条" % (longest["name"], longest["n"]))
print("\n未上链 %d 条（活动/复习）:" % len(offchain))
for c in offchain[:6]:
    print("   ", LAYER_LABEL[layer_of[(c["grade"], c["semester"])]], c["unit_name"], "|", c["text"][:40])
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
if "{{" in html:
    print("!! 残留模板占位")

