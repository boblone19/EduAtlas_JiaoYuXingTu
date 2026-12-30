# -*- coding: utf-8 -*-
"""D-779：给 169 条扩展主题追加 14–18 岁真锚点（只加不删）。

规则全部按「主题名 + 域」判，判据写在 RULES 里，跑完打印逐条清单再落盘。
前提：data/marble_hs/standards_precollege.json 已补 ap-statistics / uk-a-level-maths /
on-math-g12 三份池，且 marble_hs_subjects.py 的 Mathematics extras 已登记这三个 slug。
"""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")

SERIES = re.compile(r"(Series|Tests|Taylor|Maclaurin)")
INTEG = re.compile(r"(Integral|Antiderivative|Accumulation|Riemann|Area Between Curves|Volumes by|Integrating)")
DERIV = re.compile(r"(Derivative|Differentiat|Tangent Lines|Linear Approximation|Related Rates|Implicit|Mean Value Theorem|Concavity)")
EXPLOG = re.compile(r"(Exponential|Logarithm|Compound Interest|Half-Life)")
VEC = re.compile(r"(Vector|Dot Product|Cross Product)")
LIMIT = re.compile(r"(Limit|Continuity)")

RULES = [
    ("ap-statistics:U2/prob-random-var", lambda t: t["domain"] == "Probability"),
    ("ap-statistics:U1/one-var-data", lambda t: t["name"] in (
        "Distributions, Centre, Spread and Standard Deviation", "Two-Way Frequency Tables")),
    ("ap-statistics:U5/regression", lambda t: t["name"] in (
        "Scatter Plots and Fitting Functions", "Interpreting Linear Models")),
    ("ap-statistics:U3/infer-prop", lambda t: t["name"] == "Statistics as a Process of Inference"),
    ("ap-statistics:U4/infer-means", lambda t: t["name"] == "Estimating from Samples and Comparing Treatments"),
    # 级数只挂 OT4；积分只挂 OT8（级数判别法不挂积分，含 Integrating 的向量积分改挂 OT8）
    ("uk-a-level-maths:OT4/sequences-series", lambda t: bool(SERIES.search(t["name"]))),
    ("uk-a-level-maths:OT8/integration",
     lambda t: bool(INTEG.search(t["name"])) and not SERIES.search(t["name"])),
    ("uk-a-level-maths:OT7/differentiation",
     lambda t: bool(DERIV.search(t["name"]))),
    ("uk-a-level-maths:OT6/exp-log", lambda t: bool(EXPLOG.search(t["name"]))),
    ("uk-a-level-maths:OT10/vectors",
     lambda t: bool(VEC.search(t["name"])) and "Integrating" not in t["name"]),
    ("on-math-g12:MCV4U/calculus",
     lambda t: bool(DERIV.search(t["name"]) or LIMIT.search(t["name"]) or INTEG.search(t["name"]))),
    ("on-math-g12:MCV4U/vectors", lambda t: bool(VEC.search(t["name"])) and "Integrating" not in t["name"]),
    ("on-math-g12:MHF4U/exp-log", lambda t: bool(EXPLOG.search(t["name"]))),
]


def plan(topics):
    out = {}
    for t in topics:
        add = []
        for key, pred in RULES:
            if pred(t) and key not in t["standards"] and key not in add:
                add.append(key)
        if add:
            out[t["name"]] = add
    return out


def main(write=False):
    d = json.load(io.open(P, encoding="utf-8"))
    p = plan(d["topics"])
    n = sum(len(v) for v in p.values())
    print("追加主题 %d 条 · 追加锚点 %d 处" % (len(p), n))
    for k in sorted(p):
        print("  %-64s +%s" % (k[:64], " ".join(x.split(":", 1)[0] + ":" + x.split("/")[0].split(":")[-1]
                                               for x in p[k])))
    if not write:
        print("\n（dry run，未写盘；加 --write 落盘）")
        return
    for t in d["topics"]:
        for key in p.get(t["name"], []):
            if key not in t["standards"]:
                t["standards"].append(key)
    io.open(P, "w", encoding="utf-8", newline="").write(
        json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print("已写 %s" % P)


if __name__ == "__main__":
    import sys
    main(write="--write" in sys.argv)
