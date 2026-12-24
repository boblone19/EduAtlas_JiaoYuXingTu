"""高中语文先修边：册内 L2 语义边（人判表）+ L1 结构边（教材序），并跑 4 条确定性闸门。

- L2 表写在 RULES 里，一条一句 reason，讲「为什么必须先会前者」；只连直接边。
- L1 结构边按（单元序, 课序）相邻连，另把单元末阅读点接到本单元写作点；不进解锁判定。
- 闸门：端点存在 / 环 / 双向边 / 阶段倒挂 / 传递约简 / 入度出度。
用法：python scripts\build_chn_hs_edges.py [--dry]
产出：data/derived/chn_hs_edges.json（L2）、data/derived/chn_hs_struct.json（L1）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = os.path.join(ROOT, "data", "derived", "chn_hs_topics.json")
OUT = os.path.join(ROOT, "data", "derived", "chn_hs_edges.json")
OUT_S = os.path.join(ROOT, "data", "derived", "chn_hs_struct.json")

P = "c:chn-a-g1a-"
# (先修, 后继, 强度, 理由) —— 册内 L2，人工判
RULES = [
    (P + "u1-l1-r1", P + "u1-l2-r1", "soft",
     "先能在《沁园春·长沙》里指认意象、说出炼字的妙处，读四首新诗时才能把意象与节奏当作可比较的东西。"),
    (P + "u1-l2-r1", P + "u3-l8-r1", "soft",
     "先分清自由诗的意象组合与句式长短，再读乐府、律诗时手上才有可对照的尺子。"),
    (P + "u1-l1-r1", P + "u3-l7-r1", "soft",
     "先会读一首词的四言节奏与用典，才能在《短歌行》里听出四言的质朴刚健。"),
    (P + "u3-l7-r1", P + "u3-l8-r1", "soft",
     "知道四言与五言在节奏上的差别，才谈得上体会律诗「每联对仗、句法谨严」的严整。"),
    (P + "u3-l8-r1", P + "u3-l9-r1", "hard",
     "不先读懂《登高》这类律诗的意境与对仗，就没有可比照的标准去分辨词的豪放与婉约。"),
    (P + "u2-l6-r1", P + "u3-l7-r1", "soft",
     "先读出《芣苢》重章叠唱的复沓效果，才容易听出《短歌行》四言的反复咏叹。"),
    (P + "u1-l3-r1", P + "u2-l4-r1", "soft",
     "先会从小说的细节里读出人物，才能看出通讯用典型事件与细节写真人。"),
    (P + "u2-l4-r1", P + "u2-l5-r1", "hard",
     "不先分清通讯里的事实与人物品质，就无法在新闻评论里把「事实」与「观点」分开来看。"),
    (P + "u2-l5-r1", P + "u6-l12-r1", "hard",
     "先能挑出文中的事实与观点，才拆得开《拿来主义》的「破」与「立」。"),
    (P + "u6-l12-r1", P + "u6-l11-r1", "soft",
     "先画出破立结合的脉络，再评《反对党八股》的语言风格与针对性才有落点。"),
    (P + "u6-l10-r1", P + "u7-l16-r1", "hard",
     "不先借注释与背景读通《劝学》《师说》的文言议论，读《赤壁赋》的文言写景说理会被字词拦住。"),
    (P + "u7-l14-r1", P + "u7-l15-r1", "soft",
     "先能在《故都的秋》里看出景如何带出情绪，才能读出《我与地坛》景物背后的生死思考。"),
    (P + "u7-l14-r1", P + "u7-l16-r1", "soft",
     "现代散文的景情关系读顺了，读《赤壁赋》景、情、理三层融合时更容易分层。"),
    (P + "u1-l1-r1", P + "u1-w1", "hard",
     "不先会指认意象、说出炼字的妙处，写诗时选不出一个能承载情感的核心意象。"),
    (P + "u1-l2-r1", P + "u1-w1", "soft",
     "读过自由诗对句式长短的处理，写诗时才知道节奏也是表情的手段。"),
    (P + "u2-l4-r1", P + "u2-w1", "hard",
     "不先看清通讯如何用典型事件与细节立人，写人作文只能堆形容词。"),
    (P + "u3-l9-r1", P + "u3-w1", "hard",
     "不先能说出《声声慢》叠字怎样一层层加深愁绪，写文学短评就没有可分析的切口。"),
    (P + "u1-w1", P + "u3-w1", "soft",
     "先写过诗、知道创作的难处，评诗时才不至于只说空话。"),
    (P + "u2-l5-r1", P + "u6-w1", "hard",
     "不先分清事实与观点，议论文的「针对性」会滑成喊口号。"),
    (P + "u6-l12-r1", P + "u6-w1", "hard",
     "不会拆破立结构，就组织不出「先驳后立」的针对性议论。"),
    (P + "u7-l14-r1", P + "u7-w1", "hard",
     "不先看出《故都的秋》里景与情的对应，写情景交融只能是景情两张皮。"),
    (P + "u7-l16-r1", P + "u7-w1", "soft",
     "读过《赤壁赋》景、情、理融合的写法，写散文时多一个可借的范式。"),
    (P + "u1-l2-r1", P + "u2-l6-r1", "soft",
     "先听过自由诗里感叹词回环、句子长短造成的复沓，才听得出《芣苢》重章叠唱的复沓。"),
    (P + "u6-l12-r1", P + "u6-l13-r1", "soft",
     "先练过「找观点、找支撑」这一路梳理，读结构自由的随笔才不至于读成流水账。"),
    (P + "u1-l1-r1", P + "u7-l14-r1", "soft",
     "先会指认词句的妙处，才品得出《故都的秋》短句停顿、《荷塘月色》叠词的诗意。"),
]

# 人判为起点：零入度是事实，不是漏连。理由逐条写，闸门据此排除。
ENTRY = {
    P + "u6-l10-r1": "初中文言已读过《论语》《狼》等短篇，本课是高中文言议论线的册内起点，先修在图外。",
}


def load_topics():
    return json.load(open(TOP, encoding="utf-8"))["topics"]


def struct_edges(topics):
    """同册内按（单元, 课）相邻连；单元末阅读点接本单元写作点。"""
    by_book = {}
    for t in topics:
        by_book.setdefault(t["book_id"], []).append(t)
    out = []
    for book, ts in by_book.items():
        ts = sorted(ts, key=lambda t: (t["unit_no"], t["lesson_no"]))
        reads = [t for t in ts if t["lesson_no"] > 0]
        for a, b in zip(reads, reads[1:]):
            out.append({"a": a["id"], "b": b["id"], "src": "struct"})
        for u in {t["unit_no"] for t in ts}:
            w = [t for t in ts if t["unit_no"] == u and t["lesson_no"] == 0]
            if not w:
                continue
            last = [t for t in reads if t["unit_no"] == u]
            if last:
                out.append({"a": last[-1]["id"], "b": w[0]["id"], "src": "struct"})
    return out


def gate(topics, edges):
    ids = {t["id"]: t for t in topics}
    stage = {t["id"]: t.get("grade", 0) for t in topics}
    bad = []
    # 1 端点
    for e in edges:
        for k in ("a", "b"):
            if e[k] not in ids:
                bad.append("端点不存在 %s → %s" % (e["a"], e["b"]))
                break
    edges = [e for e in edges if e["a"] in ids and e["b"] in ids]
    # 2 自环/双向
    pairs = {(e["a"], e["b"]) for e in edges}
    for e in edges:
        if e["a"] == e["b"]:
            bad.append("自环 " + e["a"])
        if (e["b"], e["a"]) in pairs:
            bad.append("双向边 %s ↔ %s" % (e["a"], e["b"]))
    # 3 阶段倒挂
    for e in edges:
        if e["strength"] == "hard" and stage[e["a"]] > stage[e["b"]]:
            bad.append("阶段倒挂 %s(g%d) → %s(g%d)" % (e["a"], stage[e["a"]], e["b"], stage[e["b"]]))
    # 4 环（DFS 三色）
    g = {}
    for e in edges:
        g.setdefault(e["a"], []).append(e["b"])
    color = {}

    def dfs(u, trail):
        color[u] = 1
        for v in g.get(u, []):
            if color.get(v, 0) == 1:
                bad.append("环 " + " → ".join(trail + [v]))
            elif color.get(v, 0) == 0:
                dfs(v, trail + [v])
        color[u] = 2

    for u in list(g):
        if color.get(u, 0) == 0:
            dfs(u, [u])
    # 5 传递约简（只查 hard 直接边）
    hard = [e for e in edges if e["strength"] == "hard"]
    hg = {}
    for e in hard:
        hg.setdefault(e["a"], []).append(e["b"])

    def reach(u, skip=None):
        seen, stack = set(), [u]
        while stack:
            x = stack.pop()
            for y in hg.get(x, []):
                if y == skip or y in seen:
                    continue
                seen.add(y)
                stack.append(y)
        return seen

    for e in hard:
        if e["b"] in reach(e["a"], e["b"]):
            bad.append("传递约简：%s → %s 存在更长的 hard 路径" % (e["a"], e["b"]))
    # 6 度
    indeg = {i: 0 for i in ids}
    outdeg = {i: 0 for i in ids}
    for e in edges:
        outdeg[e["a"]] += 1
        indeg[e["b"]] += 1
    for i, d in indeg.items():
        if d == 0 and ids[i]["lesson_no"] > 0 and ids[i]["unit_no"] > 1 and i not in ENTRY:
            bad.append("零入度且非册首 %s（%s）" % (i, ids[i]["title"]))
    for i, d in outdeg.items():
        if d > 8:
            bad.append("出度过载 %d %s" % (d, i))
    return bad, edges


def main():
    dry = "--dry" in sys.argv[1:]
    topics = load_topics()
    l2 = [{"a": a, "b": b, "strength": w, "reason": r, "src": "l2"} for a, b, w, r in RULES]
    s = struct_edges(topics)
    bad, l2 = gate(topics, l2)
    print("L2 %d 条（hard %d / soft %d）· L1 %d 条" % (
        len(l2), sum(1 for e in l2 if e["strength"] == "hard"),
        sum(1 for e in l2 if e["strength"] == "soft"), len(s)))
    print("闸门：%d 条问题" % len(bad))
    for x in bad[:20]:
        print("  x " + x)
    if dry:
        return
    json.dump({
        "version": 1,
        "note": ("高中语文 L2 先修边（人判，册内）。理由写「为什么必须先会前者」，只连直接边；"
                 "跨册边等各册点齐了再按能力线连。L1 结构边见 chn_hs_struct.json，不进解锁判定。"),
        "stats": {"count": len(l2),
                  "hard": sum(1 for e in l2 if e["strength"] == "hard"),
                  "soft": sum(1 for e in l2 if e["strength"] == "soft")},
        "edges": l2,
    }, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"version": 1,
               "note": "高中语文 L1 结构边：教材印刷顺序（同册相邻课）+ 单元末阅读点接本单元写作点。不进解锁判定。",
               "edges": s}, open(OUT_S, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写出 → %s / %s" % (OUT, OUT_S))


if __name__ == "__main__":
    main()
