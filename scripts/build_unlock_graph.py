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

ROOT = r"D:\Bob\Documents\Github\elementary-school"
COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
DEP = os.path.join(ROOT, "data", "cache", "marble", "dependencies.json")
OUT = os.path.join(ROOT, "data", "derived", "unlock_edges.json")
RANK = {"hard": 2, "soft": 1}

cov = json.load(open(COV, encoding="utf-8"))
deps = json.load(open(DEP, encoding="utf-8"))["dependencies"]

m2o = {}
for d in cov["domains"]:
    for x in d["items"]:
        if x["state"] == "has" and x["ours"]:
            m2o[x["id"]] = list(x["ours"])

# ---- 迁边 ----
best = {}
for e in deps:
    t, p = e["topicId"], e["prerequisiteId"]
    if t not in m2o or p not in m2o:
        continue
    w = RANK.get(e.get("strength") or "soft", 1)
    for a in m2o[p]:
        for b in m2o[t]:
            if a == b:
                continue
            k = (a, b)
            if k not in best or w > best[k]:
                best[k] = w

# ---- 去环：拓扑排序，剔掉回边 ----
graph = collections.defaultdict(list)
for (a, b), w in best.items():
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
cs = json.load(open(os.path.join(ROOT, "data", "derived", "concepts.json"), encoding="utf-8"))["concepts"]
sup = json.load(open(os.path.join(ROOT, "data", "derived", "concepts_supplement.json"), encoding="utf-8"))["concepts"]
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
backward = [{"a": a, "b": b, "w": "hard" if w == 2 else "soft", "back": back(a, b)}
            for (a, b), w in list(best.items()) if back(a, b) < 0]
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
    cand = None
    cyc_edges = []
    for comp in cycles:
        s = set(comp)
        for (a, b), w in best.items():
            if a in s and b in s:
                cyc_edges.append(((a, b), w))
    if not cyc_edges:
        break
    (a, b), w = max(cyc_edges, key=lambda t: (back(t[0][0], t[0][1]), -t[1]))
    del best[(a, b)]
    conflicts.append({"a": a, "b": b, "w": "hard" if w == 2 else "soft",
                      "back": back(a, b)})
    graph = collections.defaultdict(list)
    for (x, y), w2 in best.items():
        graph[x].append((y, w2))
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

edges = [{"a": a, "b": b, "w": "hard" if w == 2 else "soft"}
         for (a, b), w in sorted(best.items())]

payload = {
    "version": 1,
    "note": "边由 Marble dependencies.json 迁来：只迁两端都判为 has 的条目（D-136）。w=hard 为「必须先会」，soft 为「通常会先会」。已剔环 %d 条。" % dropped,
    "stats": {
        "marbleTopicsUsed": len(m2o),
        "ourNodes": len({o for v in m2o.values() for o in v}),
        "edges": len(edges),
        "hard": sum(1 for e in edges if e["w"] == "hard"),
        "soft": sum(1 for e in edges if e["w"] == "soft"),
        "inGraph": len(nodes),
        "cyclesDropped": dropped,
        "backwardDropped": len(backward),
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
print("剔掉：方向与教材相反 %d 条；成环 %d 条" % (len(backward), dropped))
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
