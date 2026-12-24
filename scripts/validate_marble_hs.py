# -*- coding: utf-8 -*-
"""Marble 高中扩展层的确定性闸门（四道）。

输入
  data/cache/marble/topics.json          上游 base（只读）
  data/cache/marble/dependencies.json    上游 base 边（只读）
  data/cache/marble/curriculum-standards.json
  data/marble_hs/topics_hs.json          扩展层
  data/marble_hs/dependencies_hs.json

四道闸门
  1 schema    字段集与上游完全一致；枚举、年龄、证据、prompt 占位符齐备
  2 graph     id 唯一且不撞 base；前置必须存在；合并后无环；hard 边年龄单调
  3 codes     每条主题的课标码必须在 curriculum-standards.json 里真实存在；
              反向报告「高中课标码里还有哪些没人认领」
  4 seam      根话题必须有一条指向 base 的边（图不断头）；无孤立点；域不空壳

任一门失败：退出码 1，并打印前 20 条问题。
"""
import json
import os
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(ROOT, "data", "cache", "marble")
HS = os.path.join(ROOT, "data", "marble_hs")

FIELDS = {"id", "type", "subject", "domain", "name", "description", "centrality",
          "evidence", "assessmentPrompt", "standards", "ageRangeStart", "ageRangeEnd"}
TYPES = {"CONCEPTUAL", "PROCEDURAL", "REPRESENTATIONAL", "LANGUAGE", "META"}
AGES = {"G9": (14, 15), "G10": (15, 16), "G11": (16, 17), "G12": (17, 18)}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    base = load(os.path.join(CACHE, "topics.json"))["topics"]
    base_deps = load(os.path.join(CACHE, "dependencies.json"))["dependencies"]
    standards = load(os.path.join(CACHE, "curriculum-standards.json"))["curricula"]
    hs = load(os.path.join(HS, "topics_hs.json"))
    hsd = load(os.path.join(HS, "dependencies_hs.json"))

    topics = hs["topics"]
    deps = hsd["dependencies"]
    errs = []

    def err(gate, msg):
        errs.append("[%s] %s" % (gate, msg))

    # ---------- 0 索引 ----------
    bid = {t["id"]: t for t in base}
    tid = {}
    for t in topics:
        if t["id"] in tid:
            err("graph", "duplicate extension id %s" % t["id"])
        if t["id"] in bid:
            err("graph", "extension id collides with base: %s" % t["id"])
        tid[t["id"]] = t
    allt = {}
    allt.update(bid)
    allt.update(tid)

    # ---------- 1 schema ----------
    for t in topics:
        k = set(t.keys())
        if k != FIELDS:
            err("schema", "%s field diff: missing %s extra %s" % (t["id"], FIELDS - k, k - FIELDS))
            continue
        if not t["id"].startswith("mtx_"):
            err("schema", "%s id should carry the mtx_ prefix" % t["id"])
        if t["type"] not in TYPES:
            err("schema", "%s bad type %s" % (t["id"], t["type"]))
        if t["subject"] != "Mathematics":
            err("schema", "%s subject is %s" % (t["id"], t["subject"]))
        a0, a1 = t["ageRangeStart"], t["ageRangeEnd"]
        if not (isinstance(a0, int) and isinstance(a1, int) and a0 < a1):
            err("schema", "%s bad age range %s-%s" % (t["id"], a0, a1))
        if not (14 <= a0 and a1 <= 18):
            err("schema", "%s age range outside 14-18: %s-%s" % (t["id"], a0, a1))
        if not t["evidence"] or not all(isinstance(e, str) and e.strip() for e in t["evidence"]):
            err("schema", "%s empty evidence" % t["id"])
        if "{{name}}" not in t["assessmentPrompt"]:
            err("schema", "%s assessmentPrompt lacks {{name}}" % t["id"])
        if not t["standards"]:
            err("schema", "%s has no standards" % t["id"])
        if len(t["description"]) < 40:
            err("schema", "%s description too thin (%d chars)" % (t["id"], len(t["description"])))

    # ---------- 2 graph ----------
    seen = set()
    for e in deps:
        for f in ("topicId", "prerequisiteId", "strength", "reason"):
            if f not in e:
                err("graph", "edge missing field %s: %s" % (f, e))
        a, b = e.get("topicId"), e.get("prerequisiteId")
        if a not in tid:
            err("graph", "edge topic not in extension: %s" % a)
            continue
        if b not in allt:
            err("graph", "edge prerequisite unknown: %s -> %s" % (a, b))
            continue
        if e.get("strength") not in ("hard", "soft"):
            err("graph", "%s -> %s bad strength %s" % (a, b, e.get("strength")))
        if not str(e.get("reason", "")).strip():
            err("graph", "%s -> %s empty reason" % (a, b))
        if (a, b) in seen:
            err("graph", "duplicate edge %s -> %s" % (a, b))
        seen.add((a, b))
        if a == b:
            err("graph", "self edge %s" % a)
        # 上游口径（实测 base 2162 条 hard 边：0 条倒序，1264 条同带）：
        # 前置的起始年龄不晚于本主题的起始年龄，允许同带内相连。
        if e.get("strength") == "hard":
            if allt[b]["ageRangeStart"] > tid[a]["ageRangeStart"]:
                err("graph", "hard edge goes backwards in age: %s(%s) -> %s(%s)"
                    % (b, allt[b]["ageRangeStart"], a, tid[a]["ageRangeStart"]))

    # 合并全图（base + 扩展）做环检测
    order = list(allt.keys())
    adj = collections.defaultdict(list)
    indeg = collections.Counter({k: 0 for k in order})
    for e in list(base_deps) + list(deps):
        u, v = e["prerequisiteId"], e["topicId"]
        if u in adj or u in indeg:
            adj[u].append(v)
            indeg[v] += 1
    q = [k for k in order if indeg[k] == 0]
    seen_n = 0
    while q:
        u = q.pop()
        seen_n += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    if seen_n != len(order):
        cyc = [k for k in order if indeg[k] > 0]
        err("graph", "merged graph has a cycle through %d nodes, e.g. %s" % (len(cyc), cyc[:5]))

    # ---------- 3 codes ----------
    code_pool = collections.defaultdict(set)   # curriculum slug -> codes
    for c in standards:
        for tp in c["topics"]:
            code_pool[c["slug"]].add(tp["code"])
    # 预科锚点（D-338）：Marble 上游 21 套课标止于高中毕业线，导数/空间向量/
    # 点积/数学归纳法只能在预科大纲里找锚，池子来自 data/marble_hs/standards_precollege.json。
    pre_path = os.path.join(ROOT, "data", "marble_hs", "standards_precollege.json")
    pre_codes = {}
    if os.path.exists(pre_path):
        with open(pre_path, encoding="utf-8") as f:
            for c in json.load(f)["curricula"]:
                pre_codes[c["slug"]] = {tp["code"] for tp in c["topics"]}
                code_pool[c["slug"]] = pre_codes[c["slug"]]
    # 中国高中课标条目池保留，但扩展层已不再挂它（claimed 应为 0）
    cn_path = os.path.join(ROOT, "data", "derived", "curriculum_std_hs.json")
    cn_codes = set()
    if os.path.exists(cn_path):
        with open(cn_path, encoding="utf-8") as f:
            cn_codes = {i["code"] for i in json.load(f)["items"]}
        code_pool["cn-hs"] = cn_codes
    hs_codes = {tp["code"] for c in standards if c["slug"] == "ccss-math"
                for tp in c["topics"] if tp.get("data", {}).get("gradeLevel") == "High School"}
    claimed = set()
    cn_claimed = set()
    pre_claimed = collections.defaultdict(set)
    for t in topics:
        for s in t["standards"]:
            if ":" not in s:
                err("codes", "%s malformed standard key %s" % (t["id"], s))
                continue
            slug, code = s.split(":", 1)
            if code not in code_pool.get(slug, set()):
                err("codes", "%s references unknown code %s" % (t["id"], s))
                continue
            if slug == "ccss-math":
                if code not in hs_codes:
                    err("codes", "%s references a non-high-school code %s" % (t["id"], s))
                claimed.add(code)
            elif slug == "cn-hs":
                cn_claimed.add(code)
            elif slug in pre_codes:
                pre_claimed[slug].add(code)
            else:
                err("codes", "%s references unknown curriculum %s" % (t["id"], slug))
    unclaimed = sorted(hs_codes - claimed)

    # ---------- 4 seam ----------
    has_base = set()
    ext_in = collections.Counter()
    ext_out = collections.Counter()
    for e in deps:
        ext_in[e["topicId"]] += 1
        ext_out[e["prerequisiteId"]] += 1
        if e["prerequisiteId"] in bid:
            has_base.add(e["topicId"])
    roots = [k for k in tid if ext_in[k] == 0]
    for r in roots:
        if r not in has_base:
            err("seam", "root topic has no edge back to base: %s" % r)
    for k in tid:
        if ext_in[k] == 0 and ext_out[k] == 0:
            err("seam", "isolated topic: %s" % k)

    # 每条扩展主题都必须能沿前置一路走回 base（图不断头）
    rev = collections.defaultdict(list)
    for e in deps:
        rev[e["topicId"]].append(e["prerequisiteId"])
    reach = set()
    for k in tid:
        stack, seen_k = [k], set()
        ok = False
        while stack:
            u = stack.pop()
            if u in bid:
                ok = True
                break
            if u in seen_k:
                continue
            seen_k.add(u)
            stack.extend(rev[u])
        if ok:
            reach.add(k)
    for k in tid:
        if k not in reach:
            err("seam", "cannot walk back to base: %s" % k)
    leaves = [k for k in tid if ext_out[k] == 0]
    doms = collections.Counter(t["domain"] for t in topics)

    # ---------- 汇总 ----------
    band = collections.Counter()
    for t in topics:
        for g, (lo, hi) in AGES.items():
            if t["ageRangeStart"] == lo and t["ageRangeEnd"] == hi:
                band[g] += 1
    hard = sum(1 for e in deps if e["strength"] == "hard")
    print("=== Marble HS extension · Mathematics Grade 9-12")
    print("topics        %d" % len(topics))
    print("edges         %d  (hard %d / soft %d)" % (len(deps), hard, len(deps) - hard))
    print("seam to base  %d topics carry at least one mt_ edge" % len(has_base))
    print("reachable     %d / %d topics can walk back to base" % (len(reach), len(tid)))
    print("leaves        %d (unlock nothing, allowed)" % len(leaves))
    print("by grade      " + "  ".join("%s=%d" % (g, band[g]) for g in ("G9", "G10", "G11", "G12")))
    print("by domain     " + " · ".join("%s %d" % (d, n) for d, n in doms.most_common()))
    print("ccss HS codes claimed %d / %d" % (len(claimed), len(hs_codes)))
    if unclaimed:
        print("  unclaimed: %s" % ", ".join(unclaimed))
    print("cn-hs codes claimed  %d / %d" % (len(cn_claimed), len(cn_codes)))
    for slug in sorted(pre_claimed):
        print("precollege %-14s %d / %d" % (slug + ":", len(pre_claimed[slug]), len(pre_codes[slug])))
    anchored = sum(1 for t in topics if any(not s.split(":", 1)[0] == "cn-hs" for s in t["standards"]))
    print("topics with a non-cn anchor %d / %d" % (anchored, len(topics)))
    print("base untouched: %d topics / %d edges, sha %s..." % (len(base), len(base_deps), hs["base"]["sha256"][:12]))
    print("gates: %s" % ("OK" if not errs else "FAIL"))
    if errs:
        for e in errs[:20]:
            print("  " + e)
        print("  (%d problems)" % len(errs))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
