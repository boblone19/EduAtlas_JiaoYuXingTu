# -*- coding: utf-8 -*-
"""数学体系 × 年龄带 网格（D-748）：把两套覆盖数据摊成「12 域 × 7 年龄带」矩阵。

口径（写进 docs/renjiao-math-diagnosis.md 第一节）：
  它侧 it       Marble 主题数，按 ageRangeStart 落带；it_pass 为跨带经过数
  我方 me_sec   人教节数：小学/初中＝各章节数（judge_math_units.py 按章名判域，一章归一主域），
                高中＝113 节判域表节数；年龄口径 grade+5
  我方 me_hit   被 Marble 主题点到的节（去重），用来区分「铺了但没被它点到」

产出 data/derived/math/sys_grid.json
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, *p)

BANDS = [(3, 5, "3–5"), (6, 7, "6–7"), (8, 9, "8–9"), (10, 11, "10–11"),
         (12, 13, "12–13"), (14, 15, "14–15"), (16, 18, "16–18")]
HS_GRADE = {"g1a": 10, "g1b": 10, "g2a": 11, "g2b": 11, "g2c": 12}


def band_of(age):
    for i, (a, b, _) in enumerate(BANDS):
        if a <= age <= b:
            return i
    return None


def bands_span(s, e):
    return [i for i, (a, b, _) in enumerate(BANDS) if e >= a and s <= b]


def main():
    k9 = json.load(open(D("data", "derived", "marble_coverage.json"), encoding="utf-8"))
    hs = json.load(open(D("data", "derived", "marble_coverage_hs.json"), encoding="utf-8"))
    cj = json.load(open(D("data", "derived", "concepts.json"), encoding="utf-8"))
    sup = json.load(open(D("data", "derived", "concepts_supplement.json"), encoding="utf-8"))
    units = json.load(open(D("data", "derived", "math", "unit_domain_raw.json"), encoding="utf-8"))

    cmeta = {c["id"]: c for c in cj["concepts"] if c.get("subject") == "math"}
    for c in sup["concepts"]:
        if c.get("subject") == "math":
            c.setdefault("age_start", (c.get("grade") or 0) + 5)
            cmeta[c["id"]] = c

    cn = {}
    for dm in k9["domains"]:
        cn[dm["domain"]] = dm["cn"]
    for dm in hs["domains"]:
        cn.setdefault(dm["name"], dm["cn"])
    domains = [dm["domain"] for dm in k9["domains"]]

    cells = {(d, i): {"it": 0, "it_pass": 0, "states": collections.Counter(),
                      "me_sec": 0, "me_units": 0, "me_hit": set()}
             for d in domains for i in range(len(BANDS))}

    # ── 我方节池：小学 1–6、初中 7–9（章级判域）
    for u in units:
        dom = u.get("domain")
        if not dom or dom == "SKIP" or dom not in domains:
            continue
        i = band_of(u["grade"] + 5)
        if i is None:
            continue
        c = cells[(dom, i)]
        c["me_sec"] += u["n_sec"]
        c["me_units"] += 1

    # ── 我方节池：高中 113 节（判域表 book → grade 约定）
    hs_by = collections.defaultdict(set)
    for it in hs["rows"]:
        for sec in it.get("sections") or []:
            g = HS_GRADE.get(str(sec.get("key", "")).split(":")[0])
            if not g:
                continue
            hs_by[(it["domain"], band_of(g + 5))].add(sec["key"])
    for (dom, i), keys in hs_by.items():
        cells[(dom, i)]["me_sec"] += len(keys)
        cells[(dom, i)]["me_hit"] |= keys

    # ── 它侧主题 + 被点到节
    for dm in k9["domains"]:
        d = dm["domain"]
        for it in dm["items"]:
            s, e = it["age"][0], it["age"][1]
            i0 = band_of(s)
            if i0 is None:
                continue
            cells[(d, i0)]["it"] += 1
            cells[(d, i0)]["states"][it.get("state") or "?"] += 1
            for j in bands_span(s, e):
                cells[(d, j)]["it_pass"] += 1
            for oid in it.get("ours") or []:
                m = cmeta.get(oid)
                if not m:
                    continue
                b = band_of(m.get("age_start") or ((m.get("grade") or 0) + 5))
                if b is not None:
                    cells[(d, b)]["me_hit"].add(oid.rsplit("-g", 1)[0])

    for it in hs["rows"]:
        d = it["domain"]
        s, e = it["age"][0], it["age"][1]
        i0 = band_of(s)
        if i0 is None:
            continue
        cells[(d, i0)]["it"] += 1
        cells[(d, i0)]["states"][it.get("state") or "?"] += 1
        for j in bands_span(s, e):
            cells[(d, j)]["it_pass"] += 1

    # ── 输出
    out, gaps = [], []
    for d in domains:
        row = {"domain": d, "cn": cn.get(d, d), "cells": []}
        for i, (a, b, lab) in enumerate(BANDS):
            c = cells[(d, i)]
            row["cells"].append({"band": lab, "age": [a, b],
                                 "it": c["it"], "it_pass": c["it_pass"],
                                 "states": dict(c["states"]),
                                 "me_sec": c["me_sec"], "me_units": c["me_units"],
                                 "me_hit": len(c["me_hit"])})
            if c["it_pass"] == 0 and c["me_sec"] == 0:
                gaps.append({"domain": d, "cn": cn.get(d, d), "band": lab, "kind": "both-empty"})
            elif c["it_pass"] >= 3 and c["me_sec"] == 0:
                gaps.append({"domain": d, "cn": cn.get(d, d), "band": lab, "kind": "it-only",
                             "it": c["it_pass"]})
            elif c["me_sec"] >= 3 and c["it_pass"] == 0:
                gaps.append({"domain": d, "cn": cn.get(d, d), "band": lab, "kind": "me-only",
                             "me": c["me_sec"]})
        out.append(row)

    doc = {"version": 1,
           "note": "12 域 × 7 年龄带；it=它主题起始数，it_pass=跨带经过，me_sec=我方节数（章级判域），me_hit=被它点到的节",
           "bands": [{"label": lab, "age": [a, b]} for a, b, lab in BANDS],
           "cells": out, "gaps": gaps}
    p = D("data", "derived", "math", "sys_grid.json")
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    labs = [lab for _, _, lab in BANDS]
    print("域".ljust(28) + "".join(l.rjust(9) for l in labs))
    for row in out:
        line = (row["cn"] + "/" + row["domain"][:6]).ljust(28)
        for c in row["cells"]:
            line += ("%d/%d" % (c["it_pass"], c["me_sec"])).rjust(9)
        print(line)
    print("\n空格 %d：" % len(gaps))
    for g in gaps:
        print("  %-11s %-6s %s" % (g["kind"], g["band"], g["cn"]))
    print("\n写出", p)


if __name__ == "__main__":
    main()
