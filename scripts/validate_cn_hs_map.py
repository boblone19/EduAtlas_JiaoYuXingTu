# -*- coding: utf-8 -*-
"""双向对照的确定性闸门。

查的是「账本自洽」，不是「判得对不对」——判得对不对只能人读，这里只保证：
  1. 账本覆盖 77 条 mtx 主题，不多不少、不重复；
  2. 账本引用的课标条目都真实存在，rel=none 与挂条目互斥；
  3. rel / kind 取值合法，kind 只在 rel=none 时出现；
  4. cnItems 覆盖课标全部条目，反向索引与 topics 侧完全互逆（同一份账本算两次）；
  5. 统计数字与明细自洽，课标条数与抽取产物一致。
任一条不成立即非零退出。
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAP = os.path.join(ROOT, "data", "derived", "cn_hs_map.json")
CN = os.path.join(ROOT, "data", "derived", "curriculum_std_hs.json")
MB = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")

RELS = {"same", "cn_more", "mtx_more", "part", "none"}
KINDS = {"pre_secondary", "structural", "not_in_std"}


def main():
    m = json.load(io.open(MAP, encoding="utf-8"))
    cn = json.load(io.open(CN, encoding="utf-8"))
    mb = json.load(io.open(MB, encoding="utf-8"))
    errs, warns = [], []

    mb_ids = [t["id"] for t in mb["topics"]]
    cn_codes = [i["code"] for i in cn["items"]]
    topics = m["topics"]
    items = m["cnItems"]

    # 1 主题覆盖
    got = [t["id"] for t in topics]
    if len(got) != len(set(got)):
        errs.append("topics 有重复 id")
    if set(got) != set(mb_ids):
        errs.append("topics 与 topics_hs.json 不一致：多 %s 少 %s" %
                    (sorted(set(got) - set(mb_ids)), sorted(set(mb_ids) - set(got))))

    # 2/3 引用与枚举
    for t in topics:
        if t["rel"] not in RELS:
            errs.append("%s rel 非法：%s" % (t["id"], t["rel"]))
        if t["rel"] == "none":
            if t["cn"]:
                errs.append("%s rel=none 却挂了课标条目" % t["id"])
            if t["kind"] not in KINDS:
                errs.append("%s rel=none 但 kind 非法：%r" % (t["id"], t["kind"]))
        else:
            if not t["cn"]:
                errs.append("%s rel=%s 却没有课标条目" % (t["id"], t["rel"]))
            if t["kind"]:
                errs.append("%s rel=%s 不该有 kind" % (t["id"], t["rel"]))
        for c in t["cn"]:
            if c["code"] not in cn_codes:
                errs.append("%s 引用不存在的课标条目 %s" % (t["id"], c["code"]))
            if not c["text"].strip():
                errs.append("%s 引用的 %s 文本为空" % (t["id"], c["code"]))
        if not t["note"].strip():
            errs.append("%s 没有备注" % t["id"])

    # 4 反向互逆
    rev = {}
    for t in topics:
        for c in t["cn"]:
            rev.setdefault(c["code"], []).append(t["id"])
    if [c["code"] for c in items] != cn_codes:
        errs.append("cnItems 与 curriculum_std_hs.json 的条目集合或顺序不一致")
    for c in items:
        if sorted(c["mtx"]) != sorted(rev.get(c["code"], [])):
            errs.append("%s 反向索引不自洽：%s vs %s" %
                        (c["code"], c["mtx"], rev.get(c["code"], [])))
        want = "covered" if c["mtx"] else "cn_only"
        if c["state"] != want:
            errs.append("%s state=%s 应为 %s" % (c["code"], c["state"], want))

    # 5 统计自洽
    st = m["stats"]
    if st["mtx"]["total"] != len(topics):
        errs.append("mtx.total 与明细不符")
    if st["mtx"]["withCn"] != sum(1 for t in topics if t["cn"]):
        errs.append("mtx.withCn 与明细不符")
    if st["mtx"]["withoutCn"] != sum(1 for t in topics if not t["cn"]):
        errs.append("mtx.withoutCn 与明细不符")
    if st["cn"]["total"] != len(items):
        errs.append("cn.total 与明细不符")
    if st["cn"]["covered"] != sum(1 for c in items if c["state"] == "covered"):
        errs.append("cn.covered 与明细不符")
    if st["cn"]["cnOnly"] != sum(1 for c in items if c["state"] == "cn_only"):
        errs.append("cn.cnOnly 与明细不符")
    if st["cn"]["total"] != cn["counts"]["items"]:
        errs.append("课标条数 %d 与抽取产物 %d 不一致" %
                    (st["cn"]["total"], cn["counts"]["items"]))
    if st["cn"]["byCourse"] != cn["counts"]["byCourse"]:
        errs.append("分课程条数与抽取产物不一致：%s vs %s" %
                    (st["cn"]["byCourse"], cn["counts"]["byCourse"]))

    # 提醒项（不算错，但要人看一眼）
    base_path = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
    if os.path.exists(base_path):
        base = json.load(io.open(base_path, encoding="utf-8"))["topics"]
        names = [x["name"].lower() for x in base]
        probe = ("derivative", "vector", "matrix", "arithmetic sequence",
                 "geometric sequence", "set notation", "universal set")
        found = {k: sum(1 for n in names if k in n) for k in probe}
        if any(found.values()):
            warns.append("base 里出现了本文声称「全库无」的关键词 %s"
                         "——docs/cn-hs-map.md §4 的注解要重算" % found)
    for c in items:
        if len(c["mtx"]) > 3:
            warns.append("%s 被 %d 条主题同时认领" % (c["code"], len(c["mtx"])))
    empty_units = [c["code"] for c in items if not c["unit"].strip()]
    if empty_units:
        warns.append("无单元名的课标条目 %d 条（数学建模）：%s" % (len(empty_units), empty_units))

    if errs:
        print("gates: FAIL")
        for e in errs:
            print("  ✗ %s" % e)
        return 1
    print("gates: OK  主题 %d / 课标 %d · 覆盖 %d · 课标独有 %d · 主题独有 %d"
          % (len(topics), len(items), st["cn"]["covered"], st["cn"]["cnOnly"],
             st["mtx"]["withoutCn"]))
    for w in warns:
        print("  · %s" % w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
