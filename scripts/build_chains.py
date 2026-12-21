# -*- coding: utf-8 -*-
"""生成 data/derived/chains.json —— 23 个主题在 18 册（小学 12 + 初中 6）里的前后链条。

册页面靠它回答一个问题：「这一单元，以前在哪册出现过，以后还会在哪册出现」。
只做数学：语文的单元要素很少字面重复、英语没有跨册依赖，硬连就是编。
活动页与复习页（综合实践）不进链条，与 mathematics.html 口径一致。

初中为什么能进来：`LAYERS` 已扩到 18 项（一上=0 … 九下=17），
`layer_of("math-g7a") == 12`，所以「前/后」只要比 layer 就能跨学段接上——
六下「扇形统计图」的下一段就是七下「数据的收集与整理」，中间不用写特例。
"""
import json, os, collections

from unit_theme import UNIT_THEME, THEME_ORDER, book_of, layer_of, label_of

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
SRC = os.path.join(ROOT, "data", "derived", "concepts.json")
OUT = os.path.join(ROOT, "data", "derived", "chains.json")

LIMIT = 4          # 前 / 后各最多列几条，多了页面读不动

data = json.load(open(SRC, encoding="utf-8"))
# 18 册全收：layer 是 LAYERS 的下标（一年级上=0 … 九年级下=17），初中六册已是 12–17。
# 借湘教版的两章（math-g8b-hn / math-g9b-hn）也在 concepts 里，同样进链——
# 它们是「数据的分析」「概率」在本套教材里的那一段，不接上反而断链。
cs = [c for c in data["concepts"] if c["subject"] == "math"]

units = {}
for c in cs:
    tid = c["unit_id"]
    th = UNIT_THEME[tid]
    if th == "综合实践":
        continue
    bid = book_of(tid)
    u = units.get(tid)
    if u is None:
        u = units[tid] = {
            "uid": tid, "book": bid, "label": label_of(bid), "layer": layer_of(bid),
            "unit": tid.rsplit("-", 1)[1], "theme": th,
            "idx": c["unit_index"] or 0, "page": c["printed_page"], "name": c["unit_name"],
        }
    if c["printed_page"] and (not u["page"] or c["printed_page"] < u["page"]):
        u["page"] = c["printed_page"]

by_theme = collections.defaultdict(list)
for u in units.values():
    by_theme[u["theme"]].append(u)
for arr in by_theme.values():
    arr.sort(key=lambda u: (u["layer"], u["idx"]))


def pack(u):
    return {"b": u["label"], "bid": u["book"], "u": u["uid"], "p": u["page"], "n": u["name"]}


def sim(a, b):
    """单元名的二元字重叠数。用来把「观察物体（二）」排到「三角形」前面——
    主题只到 20 个粒度，同一个主题里可能混着两条不相干的线。"""
    A = {a[i:i + 2] for i in range(len(a) - 1)}
    B = {b[i:i + 2] for i in range(len(b) - 1)}
    return len(A & B)


by_book = collections.defaultdict(dict)
themes_out = []
for th in THEME_ORDER:
    arr = by_theme.get(th, [])
    if not arr:
        continue
    themes_out.append({
        "name": th, "n": len(arr),
        "books": sorted({u["book"] for u in arr}, key=layer_of),
        "items": [pack(u) for u in arr],
    })
    for i, u in enumerate(arr):
        prev_all = [x for x in arr[:i] if x["layer"] < u["layer"]]
        next_all = [x for x in arr[i + 1:] if x["layer"] > u["layer"]]
        # 先按册次（近的在前），同一册里再按名字相近。主题已经拆到 23 个粒度，
        # 靠相似度掩盖混线的需要没有了；顺序就该是教材顺序，否则「后面还会」
        # 会写成「五年级下 … 五年级上 …」，读者以为排错了。
        prev_all.sort(key=lambda x: (-x["layer"], -sim(x["name"], u["name"])))
        next_all.sort(key=lambda x: (x["layer"], -sim(x["name"], u["name"])))
        sib = [x for x in arr if x["book"] == u["book"] and x["uid"] != u["uid"]]
        by_book[u["book"]][u["uid"]] = {
            "theme": th, "pos": i + 1, "total": len(arr), "page": u["page"],
            "prev": [pack(x) for x in prev_all[:LIMIT]],
            "next": [pack(x) for x in next_all[:LIMIT]],
            "sib": [pack(x) for x in sib],
        }

payload = {
    "themes": themes_out,
    "by_book": {k: by_book[k] for k in sorted(by_book)},
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)

print("主题 %d 个 / 单元 %d 个 / 覆盖 %d 册" % (
    len(themes_out), len(units), len(by_book)))
for t in themes_out:
    print("  %-10s %2d 单元  %d 册" % (t["name"], t["n"], len(t["books"])))
print("\n每册链条:")
for bid in sorted(by_book, key=layer_of):
    rows = by_book[bid]
    withprev = sum(1 for r in rows.values() if r["prev"])
    withnext = sum(1 for r in rows.values() if r["next"])
    print("  %s  %d 单元 / 有前 %d / 有后 %d" % (label_of(bid), len(rows), withprev, withnext))
print("\n写出 %s (%d 字节)" % (OUT, os.path.getsize(OUT)))

