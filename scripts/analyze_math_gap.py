# -*- coding: utf-8 -*-
"""诊断原料：按「它要求的年龄」对比「人教实际讲的年龄」，找超前 / 滞后 / 弱覆盖 / 缺口。"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, *p)
HS_GRADE = {"g1a": 10, "g1b": 10, "g2a": 11, "g2b": 11, "g2c": 12}


def main():
    k9 = json.load(open(D("data", "derived", "marble_coverage.json"), encoding="utf-8"))
    hs = json.load(open(D("data", "derived", "marble_coverage_hs.json"), encoding="utf-8"))
    cj = json.load(open(D("data", "derived", "concepts.json"), encoding="utf-8"))
    sup = json.load(open(D("data", "derived", "concepts_supplement.json"), encoding="utf-8"))

    cmeta = {c["id"]: c for c in cj["concepts"] if c.get("subject") == "math"}
    for c in sup["concepts"]:
        if c.get("subject") == "math":
            c.setdefault("age_start", (c.get("grade") or 0) + 5)
            cmeta[c["id"]] = c

    rows = []

    def add(dom, cn, name, age, state, ours, note, src):
        first = None
        if src == "k9":
            ages = [cmeta[o]["age_start"] for o in ours if o in cmeta and cmeta[o].get("age_start")]
            first = min(ages) if ages else None
        else:
            gs = [HS_GRADE.get(str(o).split(":")[0]) for o in ours]
            gs = [g for g in gs if g]
            first = min(gs) + 5 if gs else None
        mid = (age[0] + age[1]) / 2.0
        rows.append({"dom": dom, "cn": cn, "name": name, "age": age, "mid": mid,
                     "state": state, "n_ours": len(ours), "first": first,
                     "diff": (first - mid) if first else None,
                     "note": (note or "")[:80], "src": src})

    for dm in k9["domains"]:
        for it in dm["items"]:
            add(dm["domain"], dm["cn"], it["name"], it["age"], it.get("state"),
                it.get("ours") or [], it.get("note"), "k9")
    for it in hs["rows"]:
        add(it["domain"], it["domain_cn"], it["name"], it["age"], it.get("state"),
            it.get("keys") or [], "", "hs")

    # 1) 缺口（none）按域 × 年龄
    none = [r for r in rows if r["state"] == "none"]
    print("=== none 缺口 %d 条 ===" % len(none))
    for k, v in collections.Counter(r["cn"] for r in none).most_common():
        print("  %-8s %d" % (k, v))
    print("\n缺口清单（按年龄）：")
    for r in sorted(none, key=lambda x: (x["age"][0], x["cn"])):
        print("  %2d-%-2d %-8s %s" % (r["age"][0], r["age"][1], r["cn"], r["name"]))
        if r["note"]:
            print("        ", r["note"])

    # 2) 超前 / 滞后
    d = [r for r in rows if r["diff"] is not None and r["state"] in ("has", "form", "junior")]
    print("\n=== 时序对比 %d 条（diff=我方首次年龄 - 它年龄中位；负=超前，正=滞后）===" % len(d))
    for k, v in collections.OrderedDict(sorted(collections.Counter(r["cn"] for r in d).items())).items():
        pass
    bydom = collections.defaultdict(list)
    for r in d:
        bydom[r["cn"]].append(r["diff"])
    for cn, ds in sorted(bydom.items(), key=lambda kv: -len(kv[1])):
        avg = sum(ds) / len(ds)
        early = sum(1 for x in ds if x <= -2)
        late = sum(1 for x in ds if x >= 2)
        print("  %-8s n=%3d 平均%+.1f 超前≥2年%2d 滞后≥2年%2d" % (cn, len(ds), avg, early, late))
    print("\n超前最多（≥3 年）：")
    for r in sorted([x for x in d if x["diff"] <= -3], key=lambda x: x["diff"])[:18]:
        print("  %+.1f 年  %-8s %-42s 它%2d-%2d / 我们%d" % (r["diff"], r["cn"], r["name"][:42], r["age"][0], r["age"][1], r["first"]))
    print("\n滞后最多（≥3 年）：")
    for r in sorted([x for x in d if x["diff"] >= 3], key=lambda x: -x["diff"])[:18]:
        print("  %+.1f 年  %-8s %-42s 它%2d-%2d / 我们%d" % (r["diff"], r["cn"], r["name"][:42], r["age"][0], r["age"][1], r["first"]))

    # 3) 弱覆盖：有落点但只挂 1 个概念
    weak = [r for r in rows if r["n_ours"] == 1 and r["state"] in ("has", "form")]
    print("\n=== 只挂 1 个概念就判 has/form 的 %d 条（单点悬挂）===" % len(weak))
    for k, v in collections.Counter(r["cn"] for r in weak).most_common():
        print("  %-8s %d" % (k, v))

    json.dump(rows, open(D("data", "derived", "math", "gap_rows.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
