# -*- coding: utf-8 -*-
"""Marble 高中扩展层的确定性闸门（四道，多科目）。

输入
  data/cache/marble/topics.json                    上游 base（只读）
  data/cache/marble/dependencies.json              上游 base 边（只读）
  data/cache/marble/curriculum-standards.json      21 套课标
  data/marble_hs/topics_hs*.json                   扩展层（每科一对文件）
  data/marble_hs/dependencies_hs*.json

四道闸门（逐科目跑）
  1 schema    字段集与上游完全一致；枚举、年龄、证据、prompt 占位符齐备
  2 graph     id 唯一且不撞 base（跨科目也不撞）；前置必须存在；hard 边年龄单调
  3 codes     每条主题的课标码必须真实存在，且必须落在本科目声明的锚点课标里；
              反向报告「本学段锚点码里还有哪些没人认领」
  4 seam      根话题必须有一条指向 base 的边；无孤立点；每条都能走回 base

全局再跑一次：合并 base + 全部扩展层做环检测。
任一门失败：退出码 1，并打印前 20 条问题。

科目只在 SUBJECTS 里登记一次（D-341）。新增科目 = 加一条登记 + 一对数据文件。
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

# ---------------------------------------------------------------- 科目注册表
# 科目只在 scripts/marble_hs_subjects.py 登记一次（D-341）。
sys.path.insert(0, HERE)
from marble_hs_subjects import SUBJECTS  # noqa: E402


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    base = load(os.path.join(CACHE, "topics.json"))["topics"]
    base_deps = load(os.path.join(CACHE, "dependencies.json"))["dependencies"]
    standards = load(os.path.join(CACHE, "curriculum-standards.json"))["curricula"]

    code_pool = collections.defaultdict(set)      # curriculum slug -> codes
    for c in standards:
        for tp in c["topics"]:
            code_pool[c["slug"]].add(tp["code"])

    # 预科锚点（D-338）：Marble 上游 21 套课标止于高中毕业线，数学的导数/空间向量/
    # 点积/数学归纳法只能在预科大纲里找锚。理科与计算机的池另立一份（D-347）：
    # Marble 的科学课标止于初中、计算课标止于 KS3 / 6 年级。
    pre_codes = {}
    for fn in ("standards_precollege.json", "standards_precollege_science.json"):
        p = os.path.join(ROOT, "data", "marble_hs", fn)
        if not os.path.exists(p):
            continue
        for c in load(p)["curricula"]:
            pre_codes[c["slug"]] = {tp["code"] for tp in c["topics"]}
            code_pool[c["slug"]] = {tp["code"] for tp in c["topics"]}

    # 中国高中课标条目池保留，但扩展层不再挂它（claimed 应为 0）
    cn_path = os.path.join(ROOT, "data", "derived", "curriculum_std_hs.json")
    cn_codes = set()
    if os.path.exists(cn_path):
        cn_codes = {i["code"] for i in load(cn_path)["items"]}
        code_pool["cn-hs"] = cn_codes

    bid = {t["id"]: t for t in base}
    errs = []
    all_ext = {}          # id -> (subject, topic)
    all_ext_deps = []
    blocks = []

    for cfg in SUBJECTS:
        tp_path = os.path.join(HS, cfg["topics"])
        dp_path = os.path.join(HS, cfg["deps"])
        if not os.path.exists(tp_path):
            continue
        hs = load(tp_path)
        hsd = load(dp_path)
        topics = hs["topics"]
        deps = hsd["dependencies"]

        def err(gate, msg, _s=cfg["subject"]):
            errs.append("[%s/%s] %s" % (_s, gate, msg))

        tid = {}
        for t in topics:
            if t["id"] in tid or t["id"] in bid or t["id"] in all_ext:
                err("graph", "duplicate extension id %s" % t["id"])
            tid[t["id"]] = t
            all_ext[t["id"]] = t
        allt = {}
        allt.update(bid)
        allt.update(tid)

        # ---- 1 schema ----
        for t in topics:
            k = set(t.keys())
            if k != FIELDS:
                err("schema", "%s field diff: missing %s extra %s" % (t["id"], FIELDS - k, k - FIELDS))
                continue
            if not t["id"].startswith(cfg["prefix"]):
                err("schema", "%s id should carry the %s prefix" % (t["id"], cfg["prefix"]))
            if t["type"] not in TYPES:
                err("schema", "%s bad type %s" % (t["id"], t["type"]))
            if t["subject"] != cfg["subject"]:
                err("schema", "%s subject is %s (expected %s)" % (t["id"], t["subject"], cfg["subject"]))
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

        # ---- 2 graph ----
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
        all_ext_deps.extend(deps)

        # ---- 3 codes ----
        anchor_sets = {}
        for slug, pred in cfg["anchors"]:
            anchor_sets[slug] = {tp["code"] for c in standards if c["slug"] == slug
                                 for tp in c["topics"] if pred(tp)}
        allowed = set(anchor_sets) | set(cfg["extras"])
        claimed = collections.defaultdict(set)
        for t in topics:
            for s in t["standards"]:
                if ":" not in s:
                    err("codes", "%s malformed standard key %s" % (t["id"], s))
                    continue
                slug, code = s.split(":", 1)
                if code not in code_pool.get(slug, set()):
                    err("codes", "%s references unknown code %s" % (t["id"], s))
                    continue
                if slug == "cn-hs" and cfg["allow_cn"]:
                    claimed["cn-hs"].add(code)
                    continue
                if slug not in allowed:
                    err("codes", "%s references a curriculum outside this subject: %s" % (t["id"], slug))
                    continue
                if slug in anchor_sets and code not in anchor_sets[slug]:
                    err("codes", "%s references a code outside the high-school band: %s" % (t["id"], s))
                    continue
                claimed[slug].add(code)

        # ---- 4 seam ----
        has_base = set()
        ext_in, ext_out = collections.Counter(), collections.Counter()
        for e in deps:
            ext_in[e["topicId"]] += 1
            ext_out[e["prerequisiteId"]] += 1
            if e["prerequisiteId"] in bid:
                has_base.add(e["topicId"])
        for k in tid:
            if ext_in[k] == 0 and k not in has_base:
                err("seam", "root topic has no edge back to base: %s" % k)
            if ext_in[k] == 0 and ext_out[k] == 0:
                err("seam", "isolated topic: %s" % k)
        rev = collections.defaultdict(list)
        for e in deps:
            rev[e["topicId"]].append(e["prerequisiteId"])
        reach = set()
        for k in tid:
            stack, seen_k, ok = [k], set(), False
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

        blocks.append((cfg, topics, deps, tid, claimed, anchor_sets, has_base, reach,
                       collections.Counter(t["domain"] for t in topics)))

    # ---- 全局：合并环检测 ----
    every = {}
    every.update(bid)
    every.update(all_ext)
    order = list(every.keys())
    adj = collections.defaultdict(list)
    indeg = collections.Counter({k: 0 for k in order})
    for e in list(base_deps) + all_ext_deps:
        u, v = e["prerequisiteId"], e["topicId"]
        if u in every:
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
        errs.append("[global/graph] merged graph has a cycle through %d nodes, e.g. %s"
                    % (len(cyc), cyc[:5]))

    # ---- 汇总输出 ----
    for (cfg, topics, deps, tid, claimed, anchor_sets, has_base, reach, doms) in blocks:
        band = collections.Counter()
        for t in topics:
            for g, (lo, hi) in AGES.items():
                if t["ageRangeStart"] == lo and t["ageRangeEnd"] == hi:
                    band[g] += 1
        hard = sum(1 for e in deps if e["strength"] == "hard")
        leaves = [k for k in tid if sum(1 for e in deps if e["prerequisiteId"] == k) == 0]
        print("=== Marble HS extension · %s" % cfg["title"])
        print("topics        %d" % len(topics))
        print("edges         %d  (hard %d / soft %d)" % (len(deps), hard, len(deps) - hard))
        print("seam to base  %d topics carry at least one mt_ edge" % len(has_base))
        print("reachable     %d / %d topics can walk back to base" % (len(reach), len(tid)))
        print("leaves        %d (unlock nothing, allowed)" % len(leaves))
        print("by grade      " + "  ".join("%s=%d" % (g, band[g]) for g in ("G9", "G10", "G11", "G12")))
        print("by domain     " + " · ".join("%s %d" % (d, n) for d, n in doms.most_common()))
        for slug in sorted(anchor_sets):
            # code_families：社会科这类总框架里，本科目只对某几个族负责，
            # 报告「还缺多少」时要按族收窄，否则会把别科该管的码算成本科缺口。
            fams = cfg.get("code_families")
            scope = anchor_sets[slug]
            if fams:
                scope = {c for c in scope if c.startswith(tuple(fams))}
            got = len(claimed[slug] & scope)
            print("%-14s codes claimed %d / %d%s" % (
                slug + ":", got, len(scope),
                ("  (family %s)" % "·".join(fams)) if fams else ""))
            un = sorted(scope - claimed[slug])
            if un:
                print("  unclaimed: %s" % ", ".join(un[:40]))
        for slug in cfg["extras"]:
            print("precollege %-14s %d / %d" % (slug + ":", len(claimed[slug]), len(pre_codes.get(slug, ()))))
        if cfg["allow_cn"]:
            print("cn-hs codes claimed  %d / %d" % (len(claimed["cn-hs"]), len(cn_codes)))
        anchored = sum(1 for t in topics
                       if any(s.split(":", 1)[0] != "cn-hs" for s in t["standards"]))
        print("topics with a non-cn anchor %d / %d" % (anchored, len(topics)))
        print("")

    print("base untouched: %d topics / %d edges" % (len(base), len(base_deps)))
    print("merged: %d topics / %d edges" % (len(bid) + len(all_ext), len(base_deps) + len(all_ext_deps)))
    print("gates: %s" % ("OK" if not errs else "FAIL"))
    if errs:
        for e in errs[:20]:
            print("  " + e)
        print("  (%d problems)" % len(errs))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
