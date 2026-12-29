# -*- coding: utf-8 -*-
"""把「表 C 里 Marble 有、课标没要求、判域表里也没有节领它」的那 16 条，逐条对到选修 A–E 类。

为什么要这份账本：
  表 C 那 16 条的「原因」只写了「课标没这条要求」。但课标有必修、选择性必修，还有选修 A–E
  （微积分、空间向量与代数、矩阵、概率统计、模型、社会调查、音乐美术体育里的数学）。
  极限、定积分、微积分基本定理这些正是选修 A 类「微积分」专题的内容——不先查选修就说
  「课标没有」，是把一个口径问题说成了事实问题。这份账本就是先把选修翻一遍再下结论。

三值（与 cn_hs_map 的 rel 分开，含义是「选修里有没有这条」）：
  yes  = 选修某单元的某条要求就是它，或几乎就是它
  part = 选修只讲到它的一部分（例如讲了牛顿-莱布尼茨公式，但没有「原函数/不定积分」这个单元）
  no   = 必修、选择性必修、选修 A–E 全都没有这条要求

写法：逐条人写，单元码必须是 curriculum_std_hs_elective.json 里真有的单元，脚本会校验。
输出 data/derived/cn_hs_elective_map.json。改这里之前先读 elective 数据，别凭印象填单元名。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELECT = os.path.join(ROOT, "data", "derived", "curriculum_std_hs_elective.json")
CNMAP = os.path.join(ROOT, "data", "derived", "cn_hs_map.json")
COV = os.path.join(ROOT, "data", "derived", "marble_coverage_hs.json")
OUT = os.path.join(ROOT, "data", "derived", "cn_hs_elective_map.json")

VERDICT_CN = {"yes": "选修有", "part": "选修只讲一部分", "no": "选修也没有"}

# topic id -> (verdict, [单元码], 说明)
EDICT = {
    "mtx_cal_limit_intro": ("yes", ["E-A1-U1", "E-A1-U2", "E-B1-U1"],
                            "选修 A 类微积分开篇就是数列极限与函数极限（含 ε-N、ε-δ 定义、四则运算、两个重要极限）；B 类「极限」只要求了解符号与单调有界。"),
    "mtx_cal_continuity": ("yes", ["E-A1-U3", "E-B1-U1"],
                           "选修 A 类「连续函数」：理解定义，了解闭区间上连续函数的有界性、介值性及其应用（二分法）；B 类在「极限」单元里也要求了解闭区间连续函数性质。"),
    "mtx_cal_antideriv": ("part", ["E-A1-U4", "E-A1-U5"],
                          "选修没有单列「原函数与不定积分」单元，只在「导数与微分」「定积分」里由牛顿-莱布尼茨公式反向用到原函数。"),
    "mtx_cal_integral_accum": ("yes", ["E-A1-U5", "E-B1-U3"],
                               "选修 A 类「定积分」：由等分区间求曲边梯形面积的极限过程理解定积分及其几何、物理意义；B 类同。"),
    "mtx_cal_ftc": ("yes", ["E-A1-U5", "E-B1-U3"],
                    "牛顿-莱布尼茨公式就是课标里的微积分基本定理：A 类要求理解并掌握，B 类要求借单调性与拉格朗日中值定理推导。"),
    "mtx_cal_int_apply": ("yes", ["E-A1-U5", "E-B1-U3"],
                          "选修 A 类要求用定积分求封闭图形面积，求球、圆锥、圆台与某些棱锥棱台的体积，并解决作功、重心问题；B 类同（并提祖暅原理）。"),
    "mtx_calc_param": ("yes", ["E-B4-U5"],
                       "Ｂ类「模型」专题的「参变数模型」单元：平面（弹道）、空间（螺旋曲线）的参变数模型与参变数范围，正是参数方程与曲线。"),
    "mtx_a_systems_matrix": ("yes", ["E-A2-U2", "E-A2-U3", "E-B2-U2", "E-B2-U3"],
                             "矩阵与线性方程组：选修 A 类「三阶矩阵与行列式」「三元一次方程组」（高斯消元、齐次与非齐次解的结构、克拉默法则），B 类同题但要求浅一档。"),
    "mtx_g_matrices": ("yes", ["E-A2-U2", "E-B2-U2"],
                       "矩阵的三种基本运算及性质是选修 A 类「三阶矩阵与行列式」的第一条要求，B 类也要求掌握。"),
    "mtx_calc_matrix_det": ("yes", ["E-A2-U2", "E-A2-U5", "E-B2-U2"],
                            "行列式的定义与计算在选修 A 类「三阶矩阵与行列式」；矩阵表示各种变换（含等距变换的矩阵表示）在「等距变换」。"),
    "mtx_fn_graph_rational": ("no", [],
                              "有理函数作图：必修、选必、选修 A–E 都没有这条要求，选修只到「二元函数」「参变数模型」这类。"),
    "mtx_trig_inverse": ("no", [],
                         "反三角函数与反三角方程：三套课程都没有；必修只讲三角函数本身，选修概率统计里的 t 分布等也不涉及反三角。"),
    "mtx_cal_diffeq": ("no", [],
                       "斜率场与可分离变量微分方程：选修 A/B 类微积分到定积分、二元函数为止，没有微分方程单元。"),
    "mtx_calc_polar": ("no", [],
                       "极坐标与极坐标曲线：课标三套都没有极坐标；选修里最接近的是「参变数模型」。"),
    "mtx_ser_converge": ("no", [],
                         "级数与收敛判别：选修只讲数列极限（含单调有界、两个重要极限），没有级数及其收敛判别。"),
    "mtx_ser_power": ("no", [],
                      "幂级数与泰勒多项式：课标三套都没有；选修 A 类最高到二阶导数与拉格朗日中值定理。"),
}


def _load(p):
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    el = _load(ELECT)
    cn = _load(CNMAP)
    cov = _load(COV)

    units = {}
    for u in el["units"]:
        tno = None
        for c in el["classes"]:
            for t in c["topics"]:
                if c["letter"] == u["cls"] and t["name"] == u["topic"]:
                    tno = t["no"]
        code = "E-%s%d-U%s" % (u["cls"], tno, u["no"])
        units[code] = {"code": code, "cls": u["cls"], "topic": u["topic"],
                       "topicNo": tno, "no": u["no"], "name": u["name"],
                       "pdfPage": u["pdfPage"],
                       "items": len([i for i in el["items"] if i["cls"] == u["cls"]
                                     and i["topic"] == u["topic"] and i["unit"] == u["no"]])}
    topics = {t["id"]: t for t in cn["topics"]}
    rows = {r["code"]: r for r in cov["rows"]}

    # 目标集合：表 C 中 rel=none、判域表也没有节、且 state=none 的那批
    targets = [t["id"] for t in cn["topics"] if t.get("rel") == "none"
               and not (rows.get(t["id"]) or {}).get("sections")
               and (rows.get(t["id"]) or {}).get("state") == "none"]

    missing = [k for k in targets if k not in EDICT]
    extra = [k for k in EDICT if k not in targets]
    if missing or extra:
        print("账本与目标集合不齐：缺 %s 多 %s" % (missing, extra))
        return 1
    badunit = [c for k, (v, us, _) in EDICT.items() for c in us if c not in units]
    if badunit:
        print("单元码不存在：", badunit)
        return 1
    inv = [k for k, (v, us, w) in EDICT.items() if (v in ("yes", "part")) != bool(us)]
    if inv:
        print("verdict 与单元列表不一致：", inv)
        return 1

    entries = []
    for tid in targets:
        v, us, why = EDICT[tid]
        t = topics[tid]
        entries.append({
            "code": tid,
            "name": t["name"],
            "domain": t["domain"],
            "domain_cn": (rows.get(tid) or {}).get("domain_cn") or t["domain"],
            "verdict": v,
            "units": [units[c] for c in us],
            "why": why,
        })

    stats = {
        "total": len(entries),
        "byVerdict": {k: sum(1 for e in entries if e["verdict"] == k) for k in ("yes", "part", "no")},
    }
    out = {
        "version": 1,
        "note": "表 C 中「Marble 有、课标没要求、判域表也没有节领它」的 %d 条，逐条对到选修 A–E 类。"
                "verdict：yes 选修有 / part 选修只讲一部分 / no 选修也没有——"
                "只有 no 才是「课标（含选修）确实没有这条要求」。"
                % len(entries),
        "electiveFrom": os.path.relpath(ELECT, ROOT).replace("\\", "/"),
        "verdictCn": VERDICT_CN,
        "stats": stats,
        "entries": entries,
    }
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("选修对位 %d 条 → %s" % (len(entries), OUT))
    print("判定：", stats["byVerdict"])
    for e in entries:
        print("  %-34s %-3s %s" % (e["name"][:34], e["verdict"],
                                   "、".join("%s·%s" % (u["cls"], u["name"]) for u in e["units"]) or "—"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
