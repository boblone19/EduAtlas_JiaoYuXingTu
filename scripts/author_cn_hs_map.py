# -*- coding: utf-8 -*-
"""高中数学课标（2017 年版 2020 年修订）× Marble 高中扩展层：双向对照的权威账本。

输入
  data/derived/curriculum_std_hs.json   课标「内容要求」条目（extract_curriculum_std_hs.py）
  data/marble_hs/topics_hs.json         扩展层 77 条 mtx_ 主题（scripts/author_marble_hs.py）
输出
  data/derived/cn_hs_map.json           双向对照（主题侧 + 课标侧 + 统计）
  docs/cn-hs-map.md                     人读版

口径（先读，再看数）：
  1. 对照单位是「课标内容要求条目」与「Marble 主题」，不是教材页码、不是课时。
     课标是底线要求，Marble 是知识点的最小可测颗粒，两者本来不是同一层东西，
     所以状态机只判「有没有对应要求」，不判「谁教得深」。
  2. rel 五值：
       same    两边有明确对应，深度相当
       cn_more 课标要求更细或更深（一条主题对多条课标条目，或多出表示/运算要求）
       mtx_more Marble 比课标宽（课标只在一个侧面提到）
       part    只有部分重叠，另一半在课标里没有对应
       none    Marble 有、课标没有（登记 kind 说明为什么没有）
  3. 反向（课标有、Marble 无）由账本自动求差，不手写：没被任何主题认领的课标条目
     即 cn_only。这样才能保证正反两向是同一份账本算出来的。
  4. Marble 侧的 none 要分类，不能都写成「课标没有」：
       pre_secondary 初中（义务教育）已覆盖，高中课标不再列
       structural    课程体系不同（矩阵、线性规划这类，中国课标不设或已删）
       not_in_std    课标确实没这条要求，Marble 多出来
  5. 只做数学、只做必修 + 选择性必修（共同基础与选考范围）。选修 A–E 未逐条抽，
     所以本表不能说「Marble 有、中国没有」，只能说「必修/选必没有」。
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC_CN = os.path.join(ROOT, "data", "derived", "curriculum_std_hs.json")
SRC_MB = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")
OUT_JSON = os.path.join(ROOT, "data", "derived", "cn_hs_map.json")
OUT_MD = os.path.join(ROOT, "docs", "cn-hs-map.md")
PREFIX = "cn-hs:"

# (mtx_id, [课标条目短码], rel, kind|"", 备注)
LEDGER = [
    # ── 数与式 ────────────────────────────────────────────────
    ("mtx_n_rat_exp", ["M二-U2-02"], "same", "",
     "有理数指数幂扩到实数指数幂、指数幂运算性质"),
    ("mtx_n_irr_ops", [], "none", "pre_secondary",
     "无理数与有理数的运算性质属义务教育，高中课标不再列"),
    ("mtx_n_quantity", [], "none", "not_in_std",
     "课标没有「量与单位推理」条目，单位与量纲散在建模与物理"),
    ("mtx_n_complex_arith", ["M三-U2-02", "M三-U2-03"], "same", "",
     "复数代数表示、相等、四则运算"),
    ("mtx_n_complex_plane", ["M三-U2-02", "M三-U2-04"], "part", "",
     "课标有复数的几何意义与三角表示，但没有单独的「模与复平面距离」要求"),
    ("mtx_n_complex_roots", [], "none", "not_in_std",
     "课标没有复系数方程求根（代数基本定理）"),
    # ── 代数 ─────────────────────────────────────────────────
    ("mtx_a_poly_arith", ["X三-U1-03"], "part", "",
     "多项式四则属初中；课标高中只在二项式定理处出现多项式展开"),
    ("mtx_a_poly_zeros", ["M一-U4-01", "M二-U4-01"], "part", "",
     "课标有零点与方程根的关系、零点存在定理，没有因式定理与余数定理"),
    ("mtx_a_poly_identity", [], "none", "not_in_std",
     "课标没有「多项式恒等式」条目，恒等变形只散在三角恒等变换里"),
    ("mtx_a_rational_expr", [], "none", "pre_secondary",
     "分式运算与化简属义务教育"),
    ("mtx_a_quad_solve", ["M一-U4-01"], "part", "",
     "解法属初中；课标高中只从函数观点回顾一元二次方程"),
    ("mtx_a_radical_eq", [], "none", "not_in_std",
     "根式方程、简单分式方程课标未列"),
    ("mtx_a_reason_steps", [], "none", "not_in_std",
     "课标没有「把解方程每一步说成推理」这样的元要求"),
    ("mtx_a_ineq_two_var", [], "none", "structural",
     "二元不等式与线性规划：2003 版大纲有，2017 版课标已删"),
    ("mtx_a_graph_solve", ["M一-U4-01", "M二-U4-01"], "same", "",
     "图象法看方程解、二分法求近似解"),
    ("mtx_a_systems_linear", ["X二-U2-05"], "part", "",
     "解方程组只在求两直线交点处出现；方程组解法本身属初中"),
    ("mtx_a_systems_nonlinear", [], "none", "not_in_std",
     "一次与二次混合方程组课标未列"),
    ("mtx_a_systems_matrix", [], "none", "structural",
     "矩阵与矩阵解法：中国高中课标不设（旧大纲有矩阵与变换）"),
    ("mtx_a_create_eq", ["M五-U-01", "M二-U4-03"], "part", "",
     "课标在建模活动与函数模型里要求从情境建式，没有单列「列方程」条目"),
    ("mtx_a_rearrange", [], "none", "not_in_std",
     "公式变形课标未单列，散在具体公式推导中"),
    ("mtx_a_structure", [], "none", "not_in_std",
     "「读表达式的结构」课标未单列"),
    ("mtx_a_equiv_forms", ["M二-U3-07"], "part", "",
     "等价形式课标只在三角恒等变换里成体系要求"),
    ("mtx_a_quad_vertex", ["M一-U4-01"], "part", "",
     "顶点式属初中；高中用二次函数图象讨论零点与不等式解集"),
    ("mtx_a_series", ["X一-U1-05", "X一-U1-06"], "same", "",
     "等比数列通项与前 n 项和"),
    ("mtx_fn_def", ["M二-U1-01"], "same", "",
     "集合语言与对应关系刻画函数"),
    ("mtx_fn_features", ["M二-U1-01", "M二-U1-04", "X一-U2-01"], "same", "",
     "定义域、单调性与最值、平均变化率"),
    ("mtx_fn_compare", ["M二-U4-04"], "part", "",
     "课标只要求比较对数/一次/指数函数的增长速度，没有跨表示形式的系统比较"),
    ("mtx_fn_graph_lin_quad", ["M一-U4-03", "M二-U1-04"], "part", "",
     "一次与二次函数图象属初中；高中借图象讨论性质与不等式"),
    ("mtx_fn_graph_poly_piece", ["M二-U1-03"], "part", "",
     "课标有分段函数；一般多项式函数图象不作要求"),
    ("mtx_fn_graph_rational", [], "none", "not_in_std",
     "有理函数图象课标未列"),
    ("mtx_fn_graph_exp_log", ["M二-U2-04", "M二-U2-06"], "same", "",
     "指数函数、对数函数的图象与单调性"),
    ("mtx_fn_exp_params", ["M二-U2-03", "M二-U2-04"], "part", "",
     "课标要求理解指数函数概念与图象，未要求解读参数 a 的意义"),
    ("mtx_fn_sequences", ["X一-U1-04", "X一-U1-08"], "same", "",
     "等差数列与一次函数、等比数列与指数函数的对应"),
    ("mtx_fn_compose", [], "none", "not_in_std",
     "复合函数只在导数处出现（限于 f(ax+b)），不作独立概念"),
    ("mtx_fn_transform", ["M二-U3-04"], "part", "",
     "图象变换课标只在 y=Asin(ωx+φ) 上讲参数 A、ω、φ 的影响"),
    ("mtx_fn_inverse", ["M二-U2-07"], "part", "",
     "课标只要求知道指对函数互为反函数，没有反函数的一般概念"),
    ("mtx_fn_exp_growth", ["M二-U4-03", "M二-U4-04"], "same", "",
     "指数增长模型与增长速度比较"),
    ("mtx_fn_linear_rate", ["X一-U2-01"], "part", "",
     "常变化率属初中；课标在导数处讲平均变化率到瞬时变化率"),
    ("mtx_fn_exp_vs_poly", ["M二-U4-04"], "same", "",
     "对数增长、直线上升、指数爆炸的比较"),
    ("mtx_fn_log", ["M二-U2-05", "M二-U2-07"], "same", "",
     "对数概念与运算性质、对数函数与指数函数互为反函数"),
    # ── 几何 ─────────────────────────────────────────────────
    ("mtx_g_defs", ["M三-U3-04"], "part", "",
     "课标抽象空间点线面的定义；平面几何的精确定义属初中"),
    ("mtx_g_rigid", [], "none", "pre_secondary",
     "平移、旋转、轴对称与全等属义务教育"),
    ("mtx_g_proof_congruence", ["M三-U3-07"], "part", "",
     "课标要求证明空间位置关系的简单命题；平面全等证明属初中"),
    ("mtx_g_constructions", [], "none", "pre_secondary",
     "尺规作图属义务教育（2022 版课标有尺规作图要求）"),
    ("mtx_g_similarity", [], "none", "pre_secondary",
     "相似变换与 AA 判定属义务教育"),
    ("mtx_g_similar_apply", [], "none", "pre_secondary",
     "相似判定应用属义务教育"),
    ("mtx_g_trig_ratios", ["M二-U3-02"], "part", "",
     "课标直接用单位圆定义三角函数，不以直角三角形边比为先导"),
    ("mtx_g_right_tri", ["M三-U1-15", "M三-U1-16"], "cn_more", "",
     "课标从直角三角形走到任意三角形的正弦定理、余弦定理"),
    ("mtx_g_laws", ["M三-U1-15", "M三-U1-16"], "same", "",
     "正弦定理、余弦定理及其应用"),
    ("mtx_g_circle_angles", [], "none", "pre_secondary",
     "圆周角、圆心角关系属义务教育「圆的性质」"),
    ("mtx_g_circle_tangent", [], "none", "pre_secondary",
     "切线、内切外接圆属义务教育"),
    ("mtx_g_arc_sector", [], "none", "pre_secondary",
     "弧长与扇形面积属义务教育；课标高中只要求弧度制"),
    ("mtx_g_circle_eq", ["X二-U2-07", "X二-U2-08", "X二-U2-09"], "same", "",
     "圆的标准方程与一般方程、直线与圆的位置关系"),
    ("mtx_g_parabola_eq", ["X二-U2-10", "X二-U2-12", "X二-U2-14"], "same", "",
     "抛物线的定义、标准方程与简单几何性质"),
    ("mtx_g_conics", ["X二-U2-11", "X二-U2-12", "X二-U2-13"], "same", "",
     "椭圆、抛物线、双曲线的定义与简单几何性质"),
    ("mtx_g_coord_proof", ["X二-U2-13"], "part", "",
     "课标以「数形结合」为要求，未单列坐标证明与线段分割"),
    ("mtx_g_volume_reason", ["M三-U3-02"], "same", "",
     "柱锥台球的表面积与体积公式"),
    ("mtx_g_cross_section", [], "none", "not_in_std",
     "截面与旋转体课标未列（只有直观认识柱锥台球）"),
    ("mtx_g_geo_model", ["M五-U-01"], "part", "",
     "几何与密度建模课标只在建模活动中体现，无专门条目"),
    ("mtx_g_vectors", ["M三-U1-01", "M三-U1-03", "M三-U1-06",
                       "M三-U1-09", "M三-U1-10"], "cn_more", "",
     "课标把平面向量做成完整单元：概念、线性运算、数量积、基本定理与坐标表示"),
    ("mtx_g_matrices", [], "none", "structural",
     "矩阵及其运算：中国高中课标不设"),
    ("mtx_trig_unit_circle", ["M二-U3-01", "M二-U3-02"], "same", "",
     "弧度制与单位圆定义三角函数"),
    ("mtx_trig_model", ["M二-U3-04", "M二-U3-09"], "same", "",
     "y=Asin(ωx+φ) 的参数意义与周期现象建模"),
    ("mtx_trig_inverse", [], "none", "not_in_std",
     "反三角函数不在必修与选择性必修"),
    ("mtx_trig_identity", ["M二-U3-05", "M二-U3-06", "M二-U3-07", "M二-U3-08"],
     "cn_more", "",
     "课标要求从两角差余弦公式推出一整套和差、二倍角公式并会做恒等变换"),
    # ── 数据与统计 ───────────────────────────────────────────
    ("mtx_d_dist", ["M四-U2-07", "M四-U2-08", "M四-U2-09", "M四-U2-10"],
     "cn_more", "",
     "课标多出百分位数，并把集中趋势、离散程度、取值规律分开要求"),
    ("mtx_d_two_way", ["X三-U3-05", "X三-U3-06"], "same", "",
     "2×2 列联表与独立性检验"),
    ("mtx_d_scatter", ["X三-U3-01", "X三-U3-02"], "same", "",
     "样本相关系数及其比较"),
    ("mtx_d_linear_model", ["X三-U3-03", "X三-U3-04"], "same", "",
     "一元线性回归模型、最小二乘与预测"),
    ("mtx_d_inference", ["M四-U2-01", "M四-U2-02"], "part", "",
     "课标有获取数据的基本途径与总体样本概念，没有「统计推断过程」的整体表述"),
    ("mtx_d_experiment", ["M四-U2-03", "M四-U2-04", "M四-U2-05"], "part", "",
     "课标有简单随机抽样、分层抽样与抽样方法选择，没有随机化比较实验"),
    # ── 概率 ─────────────────────────────────────────────────
    ("mtx_p_events", ["M四-U1-01"], "same", "",
     "样本点、有限样本空间、随机事件与样本点的关系"),
    ("mtx_p_conditional", ["M四-U1-05", "X三-U2-01", "X三-U2-02"], "same", "",
     "事件独立性、条件概率及其与独立性的关系"),
    ("mtx_p_rules", ["M四-U1-03", "X三-U2-03", "X三-U2-04"], "cn_more", "",
     "课标多出全概率公式与贝叶斯公式"),
    ("mtx_p_perm_comb", ["X三-U1-01", "X三-U1-02"], "same", "",
     "两个基本计数原理、排列与组合"),
    ("mtx_p_random_var", ["X三-U2-05", "X三-U2-06", "X三-U2-07"], "cn_more", "",
     "课标多出超几何分布，并要求分布列的数字特征"),
    ("mtx_p_decision", [], "none", "not_in_std",
     "期望收益与公平决策课标未列"),

    # ── 第二批补进来的 12 条（D-335）：原本是「课标有、Marble 全库无」 ──
    ("mtx_sq_arith", ["X一-U1-01", "X一-U1-02", "X一-U1-03", "X一-U1-04"], "same", "",
     "等差数列的概念、通项、前 n 项和，以及与一次函数的对应"),
    ("mtx_sq_induction", ["X一-U1-09"], "same", "",
     "数学归纳法的原理与用它证明数列中的简单命题"),
    ("mtx_cal_deriv_def", ["X一-U2-01", "X一-U2-02", "X一-U2-03"], "same", "",
     "平均变化率到瞬时变化率、导数概念与几何意义、极限思想"),
    ("mtx_cal_deriv_rules", ["X一-U2-04", "X一-U2-05", "X一-U2-06"], "same", "",
     "按定义求导数、基本初等函数公式与四则/复合求导、导数公式表"),
    ("mtx_cal_deriv_apply", ["X一-U2-07", "X一-U2-08"], "same", "",
     "导数判断单调性、求极值与闭区间最值"),
    ("mtx_v2_basis", ["M三-U1-09", "M三-U1-10", "M三-U1-11", "M三-U1-12", "M三-U1-13"],
     "same", "",
     "平面向量基本定理、正交分解与坐标表示、用坐标算加减数乘与数量积"),
    ("mtx_v2_dot", ["M三-U1-06", "M三-U1-07", "M三-U1-08"], "same", "",
     "数量积的概念与计算、投影与投影向量、用数量积判垂直"),
    ("mtx_v3_coords", ["X二-U1-01", "X二-U1-02"], "same", "",
     "空间直角坐标系与空间两点间距离公式"),
    ("mtx_v3_ops", ["X二-U1-03", "X二-U1-04", "X二-U1-05", "X二-U1-06",
                    "X二-U1-07", "X二-U1-08"], "same", "",
     "空间向量的概念与运算、基本定理与坐标表示、数量积与投影"),
    ("mtx_v3_app", ["X二-U1-09", "X二-U1-10", "X二-U1-11", "X二-U1-12"], "same", "",
     "方向向量与法向量、用向量表述夹角与平行垂直、证判定定理、求距离"),
    ("mtx_g_line_eq", ["X二-U2-01", "X二-U2-02", "X二-U2-03", "X二-U2-04",
                       "X二-U2-05", "X二-U2-06"], "same", "",
     "直线位置的几何要素、斜率、方程形式、交点、两点与点到直线距离"),
    ("mtx_p_normal", ["X三-U2-08", "X三-U2-09"], "same", "",
     "正态分布的特征、均值与方差的含义"),

    # ── 第三批（D-339）：预科内容，中国高中课标未列条目，一律 none/not_in_std ──
    # 这批是本项目按 AP Calculus AB/BC 与 AP Precalculus 新写的，不做中国侧对照。
    ("mtx_cal_limit_intro", [], "none", "not_in_std", "极限内容，中国课标未列条目"),
    ("mtx_cal_continuity", [], "none", "not_in_std", "连续性与介值定理，中国课标未列条目"),
    ("mtx_cal_antideriv", [], "none", "not_in_std", "原函数与不定积分，中国课标未列条目"),
    ("mtx_cal_integral_accum", [], "none", "not_in_std", "定积分与累积，中国课标未列条目"),
    ("mtx_cal_ftc", [], "none", "not_in_std", "微积分基本定理，中国课标未列条目"),
    ("mtx_cal_int_apply", [], "none", "not_in_std", "积分求面积体积，中国课标未列条目"),
    ("mtx_cal_int_avg", [], "none", "not_in_std", "平均值与净变化，中国课标未列条目"),
    ("mtx_cal_diffeq", [], "none", "not_in_std", "微分方程与斜率场，中国课标未列条目"),
    ("mtx_cal_logistic", [], "none", "not_in_std", "logistic 模型，中国课标未列条目"),
    ("mtx_calc_param", [], "none", "not_in_std", "参数方程，中国课标未列条目"),
    ("mtx_calc_polar", [], "none", "not_in_std", "极坐标，中国课标未列条目"),
    ("mtx_calc_vec_motion", [], "none", "not_in_std", "向量值函数与平面运动，中国课标未列条目"),
    ("mtx_ser_converge", [], "none", "not_in_std", "无穷级数收敛判别，中国课标未列条目"),
    ("mtx_ser_power", [], "none", "not_in_std", "幂级数与泰勒展开，中国课标未列条目"),
    ("mtx_calc_matrix_det", [], "none", "not_in_std", "行列式与线性变换，中国课标未列条目"),
]

REL_CN = {"same": "对应", "cn_more": "课标更细", "mtx_more": "Marble 更宽",
          "part": "部分重叠", "none": "课标没有"}
KIND_CN = {"pre_secondary": "初中已覆盖", "structural": "体系不同",
           "not_in_std": "课标未收", "": ""}


def main():
    cn = json.load(io.open(SRC_CN, encoding="utf-8"))
    mb = json.load(io.open(SRC_MB, encoding="utf-8"))
    cn_items = {it["code"]: it for it in cn["items"]}
    mb_topics = {t["id"]: t for t in mb["topics"]}

    topics, seen = [], set()
    for mid, codes, rel, kind, note in LEDGER:
        if mid in seen:
            print("账本重复：%s" % mid)
            return 2
        seen.add(mid)
        if mid not in mb_topics:
            print("未知主题：%s" % mid)
            return 2
        miss = [c for c in codes if c not in cn_items]
        if miss:
            print("未知课标条目：%s -> %s" % (mid, miss))
            return 2
        if rel != "none" and not codes:
            print("rel=%s 却没有课标条目：%s" % (rel, mid))
            return 2
        if rel == "none" and codes:
            print("rel=none 却挂了课标条目：%s" % mid)
            return 2
        t = mb_topics[mid]
        topics.append({
            "id": mid,
            "name": t["name"],
            "domain": t["domain"],
            "grade": "G%d" % (int(t["ageRangeStart"]) - 5),
            "age": [t["ageRangeStart"], t["ageRangeEnd"]],
            "rel": rel,
            "kind": kind,
            "note": note,
            "cn": [{"code": c, "id": PREFIX + c, "unit": cn_items[c]["unitName"],
                    "sub": cn_items[c]["sub"], "text": cn_items[c]["text"]} for c in codes],
        })
    lacking = sorted(set(mb_topics) - seen)
    if lacking:
        print("账本漏了主题：%s" % lacking)
        return 2

    used = {}
    for t in topics:
        for c in t["cn"]:
            used.setdefault(c["code"], []).append(t["id"])
    cn_side = []
    for it in cn["items"]:
        cn_side.append({"code": it["code"], "id": it["id"], "course": it["course"],
                        "theme": it["themeName"], "unit": it["unitName"],
                        "sub": it["sub"], "text": it["text"],
                        "pdfPage": it["pdfPage"],
                        "mtx": used.get(it["code"], []),
                        "state": "covered" if it["code"] in used else "cn_only"})

    def tally(key, rows, field):
        agg = {}
        for r in rows:
            agg[r[field]] = agg.get(r[field], 0) + 1
        return dict(sorted(agg.items(), key=lambda kv: -kv[1]))

    stats = {
        "mtx": {"total": len(topics), "withCn": sum(1 for t in topics if t["cn"]),
                "withoutCn": sum(1 for t in topics if not t["cn"]),
                "byRel": tally("rel", topics, "rel"),
                "withoutByKind": tally("kind", [t for t in topics if not t["cn"]], "kind")},
        "cn": {"total": len(cn_side),
               "covered": sum(1 for c in cn_side if c["state"] == "covered"),
               "cnOnly": sum(1 for c in cn_side if c["state"] == "cn_only"),
               "byCourse": tally("course", cn_side, "course"),
               "coveredByCourse": tally("course",
                                        [c for c in cn_side if c["state"] == "covered"],
                                        "course")},
    }

    out = {"version": 1,
           "source": {"marble": "data/marble_hs/topics_hs.json",
                      "cn": "data/derived/curriculum_std_hs.json",
                      "cnEdition": cn["source"]["edition"],
                      "cnPublisher": cn["source"]["publisher"]},
           "note": "逐条对照见 topics[].cn[]；反向缺口由 topics 反推，不手写。"
                   "对照单位是课标内容要求条目，不是教材页码。",
           "stats": stats,
           "topics": topics,
           "cnItems": cn_side}
    with io.open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")

    write_md(out, cn)
    print("主题 %d（有对应 %d / 无对应 %d）· 课标条目 %d（被认领 %d / 课标独有 %d）"
          % (stats["mtx"]["total"], stats["mtx"]["withCn"], stats["mtx"]["withoutCn"],
             stats["cn"]["total"], stats["cn"]["covered"], stats["cn"]["cnOnly"]))
    print("  主题侧：%s" % stats["mtx"]["byRel"])
    print("  课标侧：%s · %s" % (stats["cn"]["byCourse"],
                                {"covered": stats["cn"]["covered"],
                                 "cn_only": stats["cn"]["cnOnly"]}))
    print("  → %s\n  → %s" % (OUT_JSON, OUT_MD))
    return 0


def write_md(out, cn):
    st = out["stats"]
    L = []
    A = L.append
    A("# 高中数学课标 × Marble 高中扩展层：双向对照")
    A("")
    A("数据源：**《普通高中数学课程标准（2017 年版 2020 年修订）》**"
      "（%s，%s）之「内容要求」；Marble 侧为本站自建的高中扩展层"
      "（`data/marble_hs/`，77 条 `mtx_` 主题，见 `docs/marble-hs.md`）。" %
      (out["source"]["cnIssuer"] if "cnIssuer" in out["source"] else "中华人民共和国教育部制定",
       out["source"]["cnPublisher"]))
    A("")
    A("一句话：**两边都有的 %d 条，Marble 有而课标必修/选必没有的 %d 条，"
      "课标有而 Marble 完全没有的 %d 条。**" %
      (st["mtx"]["withCn"], st["mtx"]["withoutCn"], st["cn"]["cnOnly"]))
    A("")
    A("## 1. 口径（先看这段再看数）")
    A("")
    A("- 对照单位是**课标「内容要求」条目 ↔ Marble 主题**，不是教材页码、不是课时。"
      "课标是底线要求，Marble 是可测评的最小知识点颗粒，两者不是同一层东西，"
      "所以状态机只判「有没有对应要求」，不判「谁教得深」。")
    A("- 课标侧只抽**必修 + 选择性必修**（共同基础与选考范围）："
      "%d 条，来自 20 个单元、9 个主题。选修 A–E（微积分、空间向量与代数、"
      "社会调查等）**未逐条抽**，只登记了类目，所以本表只能说「必修/选必没有」，"
      "不能说「中国没有」。" % st["cn"]["total"])
    A("- Marble 侧的「没有」必须分类，不能都写成「课标没要求」：")
    A("  - **初中已覆盖**：义务教育课标里有，高中课标不再列（如相似、圆的性质、尺规作图）；")
    A("  - **体系不同**：中国课标不设或已删（如矩阵、矩阵解法）；")
    A("  - **课标未收**：课标确实没这条要求，Marble 多出来（如反三角函数、有理函数图象）。")
    A("- 课本抽字有公式残缺：课标里带公式的条目（共 %d 条）在 JSON 里 `hasFormula=true`，"
      "原文字形被打散（如「槡犪犫」=√ab），引用时以 PDF 原件为准。" %
      sum(1 for i in cn["items"] if i["hasFormula"]))
    A("")
    A("## 2. 总账")
    A("")
    A("| 方向 | 条数 | 明细 |")
    A("| --- | --- | --- |")
    rel = st["mtx"]["byRel"]
    A("| Marble 主题（共 %d） | 有课标对应 **%d** | %s |" %
      (st["mtx"]["total"], st["mtx"]["withCn"],
       " · ".join("%s %d" % (REL_CN.get(k, k), v) for k, v in rel.items() if k != "none")))
    kinds = st["mtx"]["withoutByKind"]
    A("| Marble 主题 | 课标没有 **%d** | %s |" %
      (st["mtx"]["withoutCn"],
       " · ".join("%s %d" % (KIND_CN.get(k, k), v) for k, v in kinds.items())))
    A("| 课标条目（共 %d） | 被 Marble 认领 **%d** | 必修 %d / 选择性必修 %d（必修共 %d、选必共 %d） |" %
      (st["cn"]["total"], st["cn"]["covered"],
       st["cn"]["coveredByCourse"].get("必修", 0),
       st["cn"]["coveredByCourse"].get("选择性必修", 0),
       st["cn"]["byCourse"].get("必修", 0), st["cn"]["byCourse"].get("选择性必修", 0)))
    A("| 课标条目 | Marble 完全没有 **%d** | 见第 4 节 |" % st["cn"]["cnOnly"])
    A("")

    A("## 3. Marble 有、课标必修/选必没有（%d 条）" % st["mtx"]["withoutCn"])
    A("")
    for kind, title in (("structural", "3.1 体系不同（最值得注意）"),
                        ("pre_secondary", "3.2 初中已覆盖"),
                        ("not_in_std", "3.3 课标未收")):
        rows = [t for t in out["topics"] if not t["cn"] and t["kind"] == kind]
        if not rows:
            continue
        A("### %s · %d 条" % (title, len(rows)))
        A("")
        A("| Marble 主题 | 域 | 年级 | 说明 |")
        A("| --- | --- | --- | --- |")
        for t in rows:
            A("| %s (`%s`) | %s | %s | %s |" %
              (t["name"], t["id"].replace("mtx_", ""), t["domain"], t["grade"], t["note"]))
        A("")

    A("## 4. 课标有、Marble 完全没有（%d 条）" % st["cn"]["cnOnly"])
    A("")
    A("按课标单元归拢。这些是扩展层下一轮的候选缺口——不是「Marble 弱」，"
      "而是 Marble 上游整个高中段本来就没写（见 `docs/marble-hs.md` §1）。")
    A("")
    A("**「课标独有」指高中扩展层没有，不等于 Marble 全库没有。** 按英文关键词扫过 "
      "base（`data/cache/marble/topics.json`，1,810 条）：")
    A("")
    A("- base 里**有**的：抽样与样本（`Populations, samples and fair sampling` 11–13 岁）、"
      "数列的规律生成（`Generating Sequences` 11–14 岁）——所以「抽样」「数列」的入门不算空白；")
    A("- base 里**搜不到**的：`derivative` / `vector` / `matrix` / `arithmetic sequence` / "
      "`geometric sequence` / `set notation` / `universal set` 各 0 命中。"
      "即**导数、平面与空间向量、矩阵、等差与等比数列、集合语言**在 Marble 全库都没有，"
      "这些是中国高中课标有、Marble 全库无的真缺口。")
    A("")
    order, bucket = [], {}
    for c in out["cnItems"]:
        if c["state"] != "cn_only":
            continue
        key = (c["course"], c["unit"])
        if key not in bucket:
            bucket[key] = []
            order.append(key)
    for key in order:
        rows = [c for c in out["cnItems"] if c["state"] == "cn_only"
                and (c["course"], c["unit"]) == key]
        A("### %s · %s（%d 条）" % (key[0], key[1] or "数学建模活动（主题级，无单元）", len(rows)))
        A("")
        for c in rows:
            A("- `%s` %s" % (c["code"], c["text"]))
        A("")

    A("## 5. 两边都有（%d 条）" % st["mtx"]["withCn"])
    A("")
    A("| Marble 主题 | 年级 | 关系 | 课标条目 | 备注 |")
    A("| --- | --- | --- | --- | --- |")
    for t in out["topics"]:
        if not t["cn"]:
            continue
        codes = "、".join("`%s`" % c["code"] for c in t["cn"])
        A("| %s | %s | %s | %s | %s |" %
          (t["name"], t["grade"], REL_CN[t["rel"]], codes, t["note"]))
    A("")
    A("## 6. 怎么跑")
    A("")
    A("```")
    A("python scripts/extract_curriculum_std_hs.py   # 课标 PDF → data/derived/curriculum_std_hs.json")
    A("python scripts/author_cn_hs_map.py            # 账本 → data/derived/cn_hs_map.json + 本文")
    A("python scripts/validate_cn_hs_map.py          # 闸门")
    A("```")
    A("")
    A("三步**不进** `build_all.py`：第一步要读 `raw_material/` 下的课标 PDF，"
      "那是版权材料、不在仓库里（只提交了 `raw_material/README.md`），"
      "公开克隆后链条会在这一步断掉。产物 `data/derived/curriculum_std_hs.json` "
      "与 `cn_hs_map.json` 已入库，下游只读它们。")
    A("")
    A("## 7. 没有做的事")
    A("")
    A("- **没有抽选修 A–E 的条目**（微积分、空间向量与代数、应用统计、模型、"
      "逻辑推理初步、社会调查与数据分析、美与数学等），只登记了类目名。"
      "补这一块会把「课标独有」从 %d 条推高，但那是另一套口径，混进来会失真。"
      % st["cn"]["cnOnly"])
    A("- **没有做教材层对照**：`raw_material/senior-high-school/` 里 39 册教材 PDF 还没抽成册页，"
      "所以本表不含人教 A 版必修/选必第一册第几页这类信息。")
    A("- **没有出静态页**：目前只有数据与本文。要和 `marble-curriculum.html` 那样上站，"
      "得先定口径（页面读 77 还是读 157，是否展示公式残缺条目）。")
    A("")
    with io.open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
