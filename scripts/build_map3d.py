# -*- coding: utf-8 -*-
"""生成 output/web/_legacy/map3d-cone.html —— 三科 507 条概念的可旋转 3D 星图（V 形锥体版）

【已退场，只留档】D-144 起主图是星系版（`build_galaxy.py`）；D-152 起对外唯一入口是
`build_pair.py` → `map3d-pair.html`；D-153 把这份锥体也挪进 `_legacy/`，原地址留跳转壳。
这个锥体版保留生成能力，方便对照；`mathematics.html` / `chnmap.html` / `enmap.html` 里的
「教育星图」已经指向星系群，不要再把这个文件的产物写回任何在用地址。

与 mathematics.html 的区别：那张是网格（能读出空格），这张是立体团（能看出形状）。
- 高度 = 册次（12 层）
- 角度 = 主题/功能分组，组内均匀展开（同一主题占一段弧）
- 半径 = 固定壳 + 微抖动
- 点 = 三科着色，球体由离屏精灵绘制
- 边 = 同组相邻册次的连线（不是编出来的依赖，是教材里的顺序）
"""
import json, os, math, hashlib, collections, re

from unit_theme import UNIT_THEME

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
SRC = os.path.join(ROOT, "data", "derived", "concepts.json")
TPL = os.path.join(ROOT, "web", "templates", "map3d_cone.html")
OUT = os.path.join(ROOT, "output", "web", "_legacy", "map3d-cone.html")

LAYERS = [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (3, "a"), (3, "b"),
          (4, "a"), (4, "b"), (5, "a"), (5, "b"), (6, "a"), (6, "b")]
CN = "一二三四五六"
LABEL = ["%s年级%s" % (CN[g - 1], "上" if s == "a" else "下") for g, s in LAYERS]
LIDX = {k: i for i, k in enumerate(LAYERS)}

EN_VERB = {
    "greet": "打招呼", "ask": "提问", "talk": "谈论", "tell": "讲述",
    "name": "指认", "describe": "描述", "make": "制作", "read": "读",
    "say": "说", "introduce": "介绍", "count": "数", "share": "分享",
    "write": "写", "spell": "写", "listen": "听", "practise": "练习",
    "compare": "比较", "use": "使用", "discuss": "讨论", "have": "句型",
    "be": "句型", "understand": "理解", "show": "演示",
}


def h32(s):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest()[:8], 16)


def theme_of(c):
    subj = c["subject"]
    if subj == "chn":
        return "语文·阅读" if c["type"] == "reading" else (
            "语文·习作" if c["type"] == "writing" else "语文·其他")
    if subj == "en":
        words = re.findall(r"[A-Za-z']+", c["text"] or "")
        first = words[0].lower() if words else ""
        return "英语·" + EN_VERB.get(first, "其他")
    if c.get("sup"):
        return UNIT_THEME.get(c["unit_id"]) or NAME2THEME.get(c.get("unit_name")) or "数学·综合实践"
    return "数学·" + UNIT_THEME[c["unit_id"]]


data = json.load(open(SRC, encoding="utf-8"))
# 星系图/网格图仍按小学 12 册（一年级上–六年级下）渲染：LAYERS/LIDX/主题列都只登记了这 12 册，
# 七年级概念已进 concepts.json（264 条里的 39 条），要上图必须先重排星环（册次=起始年龄 6–15）与主题列。
# 这里显式过滤，不做静默截断：过滤掉的是「还上图不了」的部分，不是「不存在」的部分。
cs = [c for c in data["concepts"]
      if c["grade"] and c["grade"] <= 6 and c["semester"] in ("a", "b")]

NAME2THEME = {}
for c in cs:
    if c["subject"] == "math" and c.get("unit_name"):
        NAME2THEME.setdefault(c["unit_name"], UNIT_THEME.get(c["unit_id"], "数学·综合实践"))

# 补录（concepts_supplement.json）也进图：它们同样是教材原话，带着印刷页，
# 而且第一层的先修边很多要经过它们（分与合、乘除互逆这类），不放进来会断一截
SUP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
for c in json.load(open(SUP, encoding="utf-8"))["concepts"]:
    if c["subject"] != "math":
        continue
    c = dict(c)
    c["text"] = c.get("source") or c["name"]
    c["unit_index"] = c.get("unit_index") or 0
    c["printed_page"] = c.get("printed_page")
    c["sup"] = True
    cs.append(c)

groups = collections.OrderedDict()
for c in cs:
    groups.setdefault(theme_of(c), []).append(c)

# 按组大小降序取，再按科目轮转排布——否则数学 20 个组挤在一起，画面是三大色块
order = sorted(groups.keys(), key=lambda g: (-len(groups[g]), g))
pools = collections.OrderedDict()
for g in order:
    pools.setdefault(g.split("·")[0], []).append(g)
order = []
while any(pools.values()):
    for k in list(pools.keys()):
        if pools[k]:
            order.append(pools[k].pop(0))

total = len(cs)

points = []
TH, R, Y = [], [], []          # 松弛时用极坐标算，最后再转回 x/z
step = 0.0
for g in order:
    items = groups[g]
    span = 2 * math.pi * len(items) / total
    items.sort(key=lambda c: (LIDX[(c["grade"], c["semester"])], c["unit_index"] or 0, c["id"]))
    for i, c in enumerate(items):
        theta = step + span * (i + 0.5) / len(items)
        li = LIDX[(c["grade"], c["semester"])]
        h = h32(c["id"])
        # 一个 (组, 层) 的小簇里，点在角度上只差一个槽位（2π/551≈0.0114 弧度），
        # 低册次环半径只有 80 出头 —— 两点实际相距不到 1 个单位。
        # 只靠半径抖动分不开：环的正前/正后方，半径方向几乎不投影，几颗球会叠成一颗。
        # 所以每层给 ±11 的高度抖动（高度永远投影得出来），再交给下面的最小间距松弛。
        y = (li - 5.5) * 48.0 + (((h >> 9) % 1000) / 1000.0 - 0.5) * 22.0
        # V 形：低册次收成一尖，高册次铺开（Marble 也是这个形状）
        t = li / 11.0
        rr = 96 + 214 * (t ** 0.85)
        # 半径也不落在单一壳上，往内填 26%，正面看才有"团"的体积感
        r = rr * (0.74 + 0.26 * ((h % 100) / 100.0))
        TH.append(theta); R.append(r); Y.append(y)
        points.append({
            "id": c["id"],
            "x": r * math.cos(theta), "z": r * math.sin(theta), "y": y,
            "g": g, "li": li, "s": c["subject"],
            "n": c["name"], "t": c["text"], "u": c["unit_name"] or "",
            "b": LABEL[li], "p": c["printed_page"], "ty": c["type"],
        })
    step += span

# 最小间距松弛：让点自己保持距离，而不是靠调参碰运气。
# 同一层内两两相斥，直到没有一对小于 MIN_SEP 或迭代用完。
# 三个方向不等权：高度最便宜（层内还有 22 的空档，动了也读得出册次），
# 半径次之（±8%，V 形轮廓不变），角度最贵（它决定点属于哪个主题的哪一段弧，动了会串组）。
MIN_SEP = 11.0
Y_BAND = 11.0
BY = Y[:]
BR = R[:]
band = collections.defaultdict(list)
for i, p in enumerate(points):
    band[p["li"]].append(i)
for ids in band.values():
    ids.sort(key=lambda i: TH[i] % (2 * math.pi))
moves = 0
for it in range(28):
    before = moves
    for ids in band.values():
        m = len(ids)
        for a in range(m):
            ia = ids[a]
            for b in range(a + 1, min(m, a + 16)):
                ib = ids[b]
                dt = (TH[ib] - TH[ia] + math.pi) % (2 * math.pi) - math.pi
                rm = 0.5 * (R[ia] + R[ib])
                tan, dr, dy = dt * rm, R[ib] - R[ia], Y[ib] - Y[ia]
                d = math.sqrt(tan * tan + dr * dr + dy * dy)
                if d >= MIN_SEP or d < 1e-6:
                    continue
                push = (MIN_SEP - d) * 0.5
                ut, ur, uy = tan / d, dr / d, dy / d
                # 谁已经在"墙"上，就把推力让给还动的方向
                wt, wr, wy = 0.35, 0.35, 1.3
                if abs(Y[ia] - BY[ia]) >= Y_BAND - 1e-6 and uy < 0: wy = 0
                if abs(Y[ib] - BY[ib]) >= Y_BAND - 1e-6 and uy > 0: wy = 0
                tot = abs(ut) * wt + abs(ur) * wr + abs(uy) * wy
                if tot < 1e-6:
                    continue
                k = push / tot
                dth = ut * wt * k / rm
                TH[ia] -= dth; TH[ib] += dth
                dR = ur * wr * k
                R[ia] = min(BR[ia] * 1.08, max(BR[ia] * 0.92, R[ia] - dR))
                R[ib] = min(BR[ib] * 1.08, max(BR[ib] * 0.92, R[ib] + dR))
                dY = uy * wy * k
                Y[ia] = min(BY[ia] + Y_BAND, max(BY[ia] - Y_BAND, Y[ia] - dY))
                Y[ib] = min(BY[ib] + Y_BAND, max(BY[ib] - Y_BAND, Y[ib] + dY))
                moves += 1
    if moves == before:
        break
for i, p in enumerate(points):
    p["x"] = R[i] * math.cos(TH[i])
    p["z"] = R[i] * math.sin(TH[i])
    p["y"] = Y[i]

# 边有两种，来源不同，不能混：seq = 教材顺序（同主题相邻册次），pre = Marble 先修（迁来的）
by_g = collections.defaultdict(list)
for i, p in enumerate(points):
    by_g[p["g"]].append((i, p))
links = []
for g, arr in by_g.items():
    per = collections.defaultdict(list)
    for i, p in arr:
        per[p["li"]].append((i, p))
    idxs = sorted(per.keys())
    for i in range(len(idxs) - 1):
        cur = sorted(per[idxs[i]], key=lambda t: math.atan2(t[1]["z"], t[1]["x"]))
        nxt = sorted(per[idxs[i + 1]], key=lambda t: math.atan2(t[1]["z"], t[1]["x"]))
        for ai, a in cur:
            ta = math.atan2(a["z"], a["x"])
            bj, b = min(nxt, key=lambda t: min(abs(math.atan2(t[1]["z"], t[1]["x"]) - ta),
                                               2 * math.pi - abs(math.atan2(t[1]["z"], t[1]["x"]) - ta)))
            tb = math.atan2(b["z"], b["x"])
            gap = abs(tb - ta)
            gap = min(gap, 2 * math.pi - gap)
            ra = math.hypot(a["x"], a["z"])
            rb = math.hypot(b["x"], b["z"])
            # 按实际弧长判（V 形下底圈半径小，光看角度会误杀）
            if gap * min(ra, rb) > 58:
                continue
            # 数学的顺序线由先修线接管，画两套只会糊
            if a["s"] == "math" or b["s"] == "math":
                continue
            links.append([ai, bj])

# 先修边：Marble dependencies 迁到我校概念上（build_unlock_graph.py），再过闸门洗一遍（gate_unlock_graph.py）
UNL = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
unlock = json.load(open(UNL, encoding="utf-8"))
IX = {p["id"]: i for i, p in enumerate(points)}
pre = []
miss = 0
for e in unlock["edges"]:
    a, b = IX.get(e["a"]), IX.get(e["b"])
    if a is None or b is None:
        miss += 1
        continue
    pre.append([a, b, 1 if e["w"] == "hard" else 0, e.get("dup", 1)])
CNT = [[0, 0, 0, 0] for _ in points]
for p in points:
    n = unlock["nodes"].get(p["id"])
    if n:
        CNT[IX[p["id"]]] = [n["pre"], n["post"], n["preAll"], n["postAll"]]
    # 零前置点的分类：start 起点 / activity 活动课 / gap 疑似未接线（页面据此写文案）
    p["ep"] = unlock.get("entry", {}).get(p["id"])
    del p["id"]

subj_count = collections.Counter(c["subject"] for c in cs)
payload = {
    "points": points,
    "links": links,
    "pre": pre,
    "cnt": CNT,
    "groups": [{"name": g, "n": len(groups[g])} for g in order],
    "stats": {
        "total": len(cs),
        "links": len(links),
        "pre": len(pre),
        "preHard": sum(1 for e in pre if e[2]),
        "preDirect": sum(1 for e in pre if e[3] == 1),
        "preMiss": miss,
        "groups": len(order),
        "math": subj_count.get("math", 0),
        "chn": subj_count.get("chn", 0),
        "en": subj_count.get("en", 0),
        "sup": sum(1 for c in cs if c.get("sup")),
    },
}

tpl = open(TPL, encoding="utf-8").read()
html = tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
# 旧地址映射表存档：锥体本来就没入口，但历史上被直接贴过链接（D-154 起壳不在根上）
from _redirect import STUB_DIR, write_stub
write_stub(os.path.join(ROOT, STUB_DIR, "map3d-cone.html"), "../../map3d-pair.html",
           "V 形锥体版已退场，正跳教育星图", label="map3d-pair.html")

print("点 %d | 顺序边 %d | 先修边 %d（hard %d，落空 %d）| 组 %d | 数学 %d / 语文 %d / 英语 %d" % (
    len(points), len(links), len(pre), payload["stats"]["preHard"], miss, len(order),
    payload["stats"]["math"], payload["stats"]["chn"], payload["stats"]["en"]))
print("\n分组（按大小）:")
for g in order:
    print("  %-16s %3d 条" % (g, len(groups[g])))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))
