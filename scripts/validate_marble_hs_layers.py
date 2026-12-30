# -*- coding: utf-8 -*-
"""D-779：扩展层五件套交叉自洽校验（只读，不改数据）。

validate_marble_hs.py 管的是 topics/dependencies 的四闸门；本脚本管新补的四份
（alignments / clusters / teaching-research / manifest）与 topics 的对应关系。
"""
import hashlib
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HS = os.path.join(ROOT, "data", "marble_hs")

BAND = {14: "G9", 15: "G10", 16: "G11", 17: "G12"}
fails = []


def load(p):
    return json.load(io.open(os.path.join(HS, p), encoding="utf-8"))


def sha256(p):
    h = hashlib.sha256()
    with io.open(os.path.join(HS, p), "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def gate(ok, msg):
    print(("  OK   " if ok else "  FAIL ") + msg)
    if not ok:
        fails.append(msg)


tp = load("topics_hs.json")
topics = tp["topics"]
by_id = {t["id"]: t for t in topics}
print("=== alignments")
al = load("curriculum_alignments_hs.json")
rows = al["alignments"]
glob = [r for r in rows if r["scope"] == "global"]
jur = [r for r in rows if r["scope"] == "jurisdiction"]
gate(len(glob) == len(topics), "global 行 %d = 主题 %d" % (len(glob), len(topics)))
gate(len({r["topicId"] for r in glob}) == len(topics), "每主题恰一条 global 行")
gate(al["alignmentCount"] == len(rows), "alignmentCount 与行数一致 %d" % len(rows))
bad = [r for r in jur if r["topicId"] not in by_id]
gate(not bad, "jurisdiction 行 topicId 全在 topics 里")
miss = []
for tid, t in by_id.items():
    got = {s for r in jur if r["topicId"] == tid for s in r["standards"]}
    if got != set(t["standards"]):
        miss.append(tid)
gate(not miss, "每主题 jurisdiction 行 standards 并集 = 自身 standards（不一致 %d 条）" % len(miss))
gate(all("country" in r for r in jur), "jurisdiction 行都有 country")
gate(all(r["ageRangeStart"] == by_id[r["topicId"]]["ageRangeStart"] for r in rows),
     "全部行的年龄与主题一致")

print("=== clusters")
cl = load("clusters_hs.json")
cs = cl["clusters"]
gate(cl["clusterCount"] == len(cs), "clusterCount 与条数一致 %d" % len(cs))
want = {(t["domain"], t["ageRangeStart"]) for t in topics}
gate({(c["domain"], c["ageRangeStart"]) for c in cs} == want, "域×年龄段组合与 topics 完全对齐")
gate(sum(c["topicCount"] for c in cs) == len(topics),
     "topicCount 合计 %d = 主题 %d" % (sum(c["topicCount"] for c in cs), len(topics)))
gate(all(c["gradeBand"] == BAND[c["ageRangeStart"]] for c in cs), "gradeBand 与年龄段对应")
gate(all(len(c["summary"]) >= 40 for c in cs), "摘要长度 >= 40 字")

print("=== teaching research")
tr = load("teaching_research_hs.json")
recs = tr["records"]
gate(len(recs) == len(topics) == tr["coverage"]["topicCount"], "记录 %d = 主题 %d" % (len(recs), len(topics)))
gate(len({r["topicId"] for r in recs}) == len(recs), "topicId 无重复")
gate(all(r["topicId"] in by_id for r in recs), "topicId 全在 topics 里")
gate(tr["topicFileSha256"] == sha256("topics_hs.json"), "topicFileSha256 = topics_hs.json 实际 sha256")
bad_src = [r["topicId"] for r in recs
           if {i for a in r["learn"]["activities"] for i in a["sourceIds"]} - {s["id"] for s in r["sources"]}]
gate(not bad_src, "activities.sourceIds 都在 sources 里（越界 %d）" % len(bad_src))
gate(all(len(r["learn"]["activities"]) == len(by_id[r["topicId"]]["evidence"][:2]) for r in recs),
     "activities 条数 = 该主题 evidence 条数（前 2 条）")
gate(all(r["sources"] and all(s["name"] and s["claim"] for s in r["sources"]) for r in recs),
     "每条记录 sources 非空且 name/claim 齐")
gate(all(r["pedagogy"]["practices"] and r["pedagogy"]["representations"]
         and r["pedagogy"]["misconceptions"] for r in recs), "pedagogy 三组语料齐")

print("=== manifest")
man = load("manifest_hs.json")
gate(man["counts"]["topics"] == len(topics), "manifest topics %d" % man["counts"]["topics"])
gate(man["counts"]["clusters"] == len(cs), "manifest clusters %d" % man["counts"]["clusters"])
gate(man["counts"]["curriculumAlignments"] == len(rows), "manifest alignments %d" % man["counts"]["curriculumAlignments"])
gate(man["counts"]["teachingResearch"] == len(recs), "manifest teachingResearch %d" % man["counts"]["teachingResearch"])
dep = load("dependencies_hs.json")["dependencies"]
gate(man["counts"]["dependencies"] == len(dep), "manifest dependencies %d" % man["counts"]["dependencies"])
gate(man["base"]["sha256"] == tp["base"]["sha256"], "manifest base.sha256 = topics.base.sha256（上游指纹未串）")
stale = [k for k, v in man["files"].items() if v["sha256"] != sha256(k)]
gate(not stale, "files 里 7 份 sha256 与磁盘一致（过期 %s）" % (stale or "无"))
gate(man["teachingResearch"]["coverage"]["withResearch"] == len(recs), "manifest 研究覆盖 = 记录数")

print("\n五件套：%s" % ("OK" if not fails else "FAIL %d 项" % len(fails)))
raise SystemExit(1 if fails else 0)
