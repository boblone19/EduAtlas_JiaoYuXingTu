# -*- coding: utf-8 -*-
"""L2 语义补边的候选池：给 A5 疑似漏连的数学点，配出教材序在它前面的邻居。

输出 data/derived/l2_candidates.json
  {version, note, stats{targets, buckets}, targets:[{id, name, book, pos,
      text, prev:[{id, name, pos, text}]}]}
只出候选，不出边——连不连、算 hard 还是 soft，由人/models 判，判完写 l2_edges.json。

跑法：python scripts/build_l2_candidates.py
"""
import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CON = os.path.join(ROOT, "data", "derived", "concepts.json")
SUP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
CLEAN = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
STR = os.path.join(ROOT, "data", "derived", "struct_edges.json")
OUT = os.path.join(ROOT, "data", "derived", "l2_candidates.json")

SEM = {"a": 0, "b": 1, "c": 2}
NEIGH = 6          # 每个目标配前 6 个邻居
BUCKETS = [(30, "≥30"), (20, "20-29"), (10, "10-19"), (5, "5-9"), (3, "3-4")]

meta = {}
for p in (CON, SUP):
    for c in json.load(open(p, encoding="utf-8"))["concepts"]:
        meta[c["id"]] = c

clean = json.load(open(CLEAN, encoding="utf-8"))["edges"]

# 判"漏连"用可达性，不用直接入度：A4 剔掉捷径后，深在链条里的点常常没有直接 hard 入边，
# 但它有 hard 祖先，并不缺前置。只有「一条 hard 祖先都没有」的点才是真的孤岛。
pred = collections.defaultdict(set)
for e in clean:
    if e["w"] == "hard":
        pred[e["b"]].add(e["a"])

anc_cache = {}


def hard_ancestors(i):
    if i in anc_cache:
        return anc_cache[i]
    seen, st = set(), [i]
    while st:
        v = st.pop()
        for p in pred.get(v, ()):
            if p not in seen:
                seen.add(p)
                st.append(p)
    anc_cache[i] = seen
    return seen


def okey(c):
    # D-735：高中册 grade 可能缺省，排序按 10 年级兜底，别让候选池在排序上崩。
    return (((c.get("grade") or 10) - 1) * 2 + SEM.get(c.get("semester"), 0),
            c.get("unit_index") or 99,
            c["printed_page"] if c.get("printed_page") is not None else 9999)


inbook = collections.defaultdict(list)
for i, c in meta.items():
    if c.get("book_id"):
        inbook[c["book_id"]].append(i)
pos = {}
seq = collections.defaultdict(list)
for bid, ids in inbook.items():
    ids.sort(key=lambda i: okey(meta[i]))
    seq[bid] = ids
    for p, i in enumerate(ids):
        pos[i] = p


def brief(i, n=60):
    c = meta[i]
    t = (c.get("text") or "").replace("\n", " ").strip()
    return {"id": i, "name": c.get("name"), "pos": pos[i],
            "page": c.get("printed_page"), "unit": c.get("unit_index"),
            "text": t[:n]}


targets = []
for i, c in meta.items():
    if c.get("type") not in ("concept", "skill") or c.get("subject") != "math":
        continue
    if hard_ancestors(i) or c.get("book_id") not in seq:   # 有 hard 祖先就不算孤岛
        continue
    p = pos.get(i, 0)
    if p < 3:
        continue
    bid = c["book_id"]
    prev = [brief(x) for x in seq[bid][max(0, p - NEIGH):p]]
    t = dict(brief(i))
    t["grade"] = c.get("grade")
    t["semester"] = c.get("semester")
    t["book"] = bid
    t["prev"] = prev
    t["orphan"] = True
    targets.append(t)

targets.sort(key=lambda t: (-t["pos"], t["book"], t["pos"]))
bucket = collections.Counter()
for t in targets:
    for lo, lab in BUCKETS:
        if t["pos"] >= lo:
            bucket[lab] += 1
            break

payload = {
    "version": 1,
    "note": "L2 候选池：数学里 hard 入边为零、但册内前面还有 ≥3 个点的点。每个点附同册前 6 个邻居，"
            "供判「缺哪条先会」。本文件只出候选不出边；判完写 data/derived/l2_edges.json。",
    "stats": {"targets": len(targets), "buckets": dict(bucket), "neighboursPerTarget": NEIGH},
    "targets": targets,
}
json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("候选池 %d 点 → %s" % (len(targets), OUT))
print("按册内位次分档：%s" % dict(bucket))
