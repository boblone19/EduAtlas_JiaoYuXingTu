# -*- coding: utf-8 -*-
"""把我方概念接到 Marble 的先修边上 —— data/derived/unlock_edges.json

口径（D-136）：
1. 只用判定表里 state=="has" 的 Marble 条目（我方确实教了的），起点终点都在其中才迁边。
2. 一条 Marble 边若两端都是 1:N 映射，展开成 n×m 条我方边；同一对只留最强的（hard > soft）。
3. 边只表达"先修"，不表达教材顺序——教材顺序另有一套（build_map3d 里画成淡线）。
4. 逐点算两个数：直接前置/直接解锁，以及传递闭包后的全部前置/全部解锁（Marble 的 "unlocks N" 就是后者）。
5. 有环就把环上的 soft 边剔掉，并在 note 里记数——DAG 是这张图能当地图用的前提。
"""
import json, os, collections, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
DEP = os.path.join(ROOT, "data", "cache", "marble", "dependencies.json")
OUT = os.path.join(ROOT, "data", "derived", "unlock_edges.json")
RANK = {"hard": 2, "soft": 1}

cov = json.load(open(COV, encoding="utf-8"))
deps = json.load(open(DEP, encoding="utf-8"))["dependencies"]

# D-190：初中概念也进图了（18 册），所以这里不再过滤学段——
# 一张先修图如果只收小学，跨学段的边（分数→分式、正比例→一次函数）会被静默丢掉。
_PRIMARY = set()
_STAGE = {}        # 概念 id -> 0 小学 / 1 初中；跨学段边要按这个收紧
for _p in (os.path.join(ROOT, "data", "derived", "concepts.json"),
           os.path.join(ROOT, "data", "derived", "concepts_supplement.json")):
    if os.path.exists(_p):
        for _c in json.load(open(_p, encoding="utf-8"))["concepts"]:
            if (_c.get("grade") or 0) <= 9:
                _PRIMARY.add(_c["id"])
                _STAGE[_c["id"]] = 0 if (_c.get("grade") or 0) <= 6 else 1

m2o = {}
for d in cov["domains"]:
    for x in d["items"]:
        if x["state"] == "has" and x["ours"]:
            keep = [o for o in x["ours"] if o in _PRIMARY]
            if keep:
                m2o[x["id"]] = keep

# ---- 迁边 ----
# dup = 这一条边是那条 Marble 边展开出来的第几条（1 = 一对一，2 以上 = 1:N 摊开）。
# 页面按 dup 调透明度：摊得越开越淡，否则一个概念对四个 Marble 条目会把密度虚放四倍。
best = {}          # (a,b) -> (w, src_key, dup)
src_count = {}     # src_key -> 展开条数
both_many = set()  # 两端都是 1:N 的 Marble 边：n×m 摊开会造出大量"看似相关"的假先修
cross_many = set()  # 跨学段但两端不都唯一的边：整条不摊
for e in deps:
    t, p = e["topicId"], e["prerequisiteId"]
    if t not in m2o or p not in m2o:
        continue
    # D-190：两端映射都不唯一的边直接不摊。1:N × 1:M 会得到 n×m 条，其中大多数毫无关系
    # （实测「知道什么是平均分 → 会画数轴」「乘法口诀求商 → 说无理数意义」这种）。
    # 至少一端一对一，才说明这条 Marble 依赖在本方有明确落点，才值得迁。
    if len(m2o[p]) > 1 and len(m2o[t]) > 1:
        both_many.add(p + "|" + t)
        continue
    w = RANK.get(e.get("strength") or "soft", 1)
    key = p + "|" + t
    pairs = [(a, b) for a in m2o[p] for b in m2o[t] if a != b]
    if not pairs:
        continue
    # D-190：跨学段的边只留两端都一对一的。跨学段本身是很强的断言（"四年级这个点解锁九年级那个点"），
    # 一旦某端是 1:N，展开就会给出「平均分 → 会画数轴」「乘法口诀求商 → 说无理数意义」这种假先修。
    # 同学段内保留 1:N（教材内部本来就稠，摊开还看得懂），跨学段收紧到一对一。
    if any(_STAGE.get(a) != _STAGE.get(b) for a, b in pairs) and (len(m2o[p]) > 1 or len(m2o[t]) > 1):
        cross_many.add(key)
        pairs = [(a, b) for a, b in pairs if _STAGE.get(a) == _STAGE.get(b)]
        if not pairs:
            continue
    src_count[key] = len(pairs)
    for a, b in pairs:
        k = (a, b)
        old = best.get(k)
        # 同一条我方边若有多条来源，优先硬边，其次取展开条数少的（更贴近一对一）
        if old is None or (w, -len(pairs)) > (old[0], -old[2]):
            best[k] = (w, key, len(pairs))

# ---- 去环：拓扑排序，剔掉回边 ----
graph = collections.defaultdict(list)
for (a, b), (w, _, _) in best.items():
    graph[a].append((b, w))


def tarjan(g):
    idx, low, on, st, out, n = {}, {}, set(), [], [], [0]

    def go(v):
        idx[v] = low[v] = n[0]
        n[0] += 1
        st.append(v)
        on.add(v)
        for w, _ in g.get(v, ()):
            if w not in idx:
                go(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            comp = []
            while True:
                u = st.pop()
                on.discard(u)
                comp.append(u)
                if u == v:
                    break
            if len(comp) > 1:
                out.append(comp)

    for v in list(g):
        if v not in idx:
            go(v)
    return out


# 册次序：用来判断一条边是不是"教材往回过"（低册次依赖高册次 = 迁移产物，不是真先修）
# D-190 起包含初中 18 册：`(grade-1)*2 + 上下` 对七–九年级自然成立（12…17），初中的边才判得出方向。
cs = [c for c in json.load(open(os.path.join(ROOT, "data", "derived", "concepts.json"), encoding="utf-8"))["concepts"]
      if (c.get("grade") or 0) <= 9]
sup = [c for c in json.load(open(os.path.join(ROOT, "data", "derived", "concepts_supplement.json"), encoding="utf-8"))["concepts"]
       if (c.get("grade") or 0) <= 9]
ORDER = {}
for c in cs + sup:
    if c.get("subject") == "math":
        ORDER[c["id"]] = (c["grade"] - 1) * 2 + (0 if c["semester"] == "a" else 1)


def back(a, b):
    """边 a→b 在教材序上倒退多少册（负数=倒退，也就是 b 比 a 还早）。"""
    if a not in ORDER or b not in ORDER:
        return 0
    return ORDER[b] - ORDER[a]


# 先剔方向与教材冲突的：Marble 说 b 先修 a，但教材里 b 在更晚的册次 —— 迁移产物，不当先修
backward = [{"a": a, "b": b, "w": "hard" if v[0] == 2 else "soft", "back": back(a, b)}
            for (a, b), v in list(best.items()) if back(a, b) < 0]
for e in backward:
    del best[(e["a"], e["b"])]

conflicts = []
guard = 0
while True:
    guard += 1
    cycles = tarjan(graph)
    if not cycles:
        break
    # 每次只剔一条：环里"倒退最多"的那条；同分先剔 soft。剔完重建图再找。
    cyc_edges = []
    for comp in cycles:
        s = set(comp)
        for (a, b), v in best.items():
            if a in s and b in s:
                cyc_edges.append(((a, b), v))
    if not cyc_edges:
        break
    (a, b), v = max(cyc_edges, key=lambda t: (back(t[0][0], t[0][1]), -t[1][0]))
    del best[(a, b)]
    conflicts.append({"a": a, "b": b, "w": "hard" if v[0] == 2 else "soft",
                      "back": back(a, b)})
    graph = collections.defaultdict(list)
    for (x, y), v2 in best.items():
        graph[x].append((y, v2[0]))
    if guard > 400:
        break
dropped = len(conflicts)

# ---- 传递闭包 ----
succ = collections.defaultdict(set)
for (a, b) in best:
    succ[a].add(b)
pred = collections.defaultdict(set)
for (a, b) in succ.items():
    for b2 in b:
        pred[b2].add(a)

memo_s, memo_p = {}, {}


def closure(v, g, memo):
    if v in memo:
        return memo[v]
    memo[v] = set()
    seen = set()
    stack = list(g.get(v, ()))
    while stack:
        u = stack.pop()
        if u in seen:
            continue
        seen.add(u)
        stack.extend(g.get(u, ()))
    memo[v] = seen
    return seen


nodes = {}
for v in set(list(succ) + [b for s in succ.values() for b in s]):
    nodes[v] = {
        "pre": len(pred.get(v, ())),
        "post": len(succ.get(v, ())),
        "preAll": len(closure(v, pred, memo_p)),
        "postAll": len(closure(v, succ, memo_s)),
    }

edges = [{"a": a, "b": b, "w": "hard" if v[0] == 2 else "soft", "dup": v[2]}
         for (a, b), v in sorted(best.items())]

payload = {
    "version": 1,
    "note": "边由 Marble dependencies.json 迁来：只迁两端都判为 has 的条目（D-136）。w=hard 为「必须先会」，soft 为「通常会先会」。dup=同一条 Marble 边摊成了几条我方边，1 为一对一。已剔方向冲突 %d 条、成环 %d 条。" % (len(backward), dropped),
    "stats": {
        "marbleTopicsUsed": len(m2o),
        "ourNodes": len({o for v in m2o.values() for o in v}),
        "edges": len(edges),
        "hard": sum(1 for e in edges if e["w"] == "hard"),
        "soft": sum(1 for e in edges if e["w"] == "soft"),
        "direct": sum(1 for e in edges if e["dup"] == 1),
        "expanded": sum(1 for e in edges if e["dup"] > 1),
        "inGraph": len(nodes),
        "cyclesDropped": dropped,
        "backwardDropped": len(backward),
        "bothSidedDropped": len(both_many),
        "roots": sum(1 for v in nodes.values() if v["pre"] == 0),
        "leaves": sum(1 for v in nodes.values() if v["post"] == 0),
    },
    "edges": edges,
    "nodes": nodes,
}

json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

s = payload["stats"]
print("Marble 条目 %d → 我方点 %d；边 %d（hard %d / soft %d）" % (
    s["marbleTopicsUsed"], s["ourNodes"], s["edges"], s["hard"], s["soft"]))
print("其中一对一 %d 条，1:N 摊开 %d 条" % (s["direct"], s["expanded"]))
print("剔掉：方向与教材相反 %d 条；成环 %d 条；两端都不唯一（n×m 假边）%d 条"
      % (len(backward), dropped, len(both_many)))
print("入图 %d 点：无前置 %d、无后继 %d" % (s["inGraph"], s["roots"], s["leaves"]))

top = sorted(nodes.items(), key=lambda kv: -kv[1]["postAll"])[:8]
names = {}
for d in cov["domains"]:
    for x in d["items"]:
        for o in x["ours"]:
            names[o] = x["name"]
print("\n解锁最多的 8 点：")
for k, v in top:
    print("  %-34s 直接 %2d / 全量 %3d   ← %s" % (k, v["post"], v["postAll"], names.get(k, "")))
print("\n写出 %s（%d 字节）" % (OUT, os.path.getsize(OUT)))
