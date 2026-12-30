# -*- coding: utf-8 -*-
"""②G9＋③ 段：Marble 9–12 年级（14–18 岁，含大学预科）169 条 ↔ 我方高中数学（人教A版五册 113 节 214 条）。

为什么要单独做一张表：Marble 的 ②G9＋③ 段和 3–15 岁那 514 条不是同一个池子——
它按年级排出这些条目（D-759 大学预科细条目并入前是 104 条），我方的五册是 2019 课标教材，两边颗粒度、深浅都不同，
所以不并进 514 条那张覆盖率表，也不参与 1.22 那类换算率，只单列一带来比。

判定沿用四个状态，但「学前有」换成「G7–G9 已编」：
  has     我方五册教材有对应节（可一条对多条节）
  form    教材里有这个内容，但概念层是空的 —— 这是我方自己的洞
  junior  G7–G9 已编（Marble 9 年级这一带里，我们放在七–九年级做了，五册不复编）
  none    教材不列

判定来源两种，逐条可核：
  ① 判域点名：data/derived/marble_map_hs.json 每节的 why 里点到哪条 Marble 主题，
     就把那条主题记成 has，并回填领走它的节；
  ② 人工对位：判域没点到的 48 条（判域是「每节挑一条最像的」得出的，天然有漏），
     按教材实况人工补判，写在本文件的 MANUAL 里。

产物：data/derived/marble_coverage_hs.json（唯一权威表）
"""
import collections
import io
import json
import os

import math_taxonomy as MT  # noqa: E402
import marble_name_zh as MZ  # noqa: E402  D-772 补记五：英文条目名下补中文

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

TOPICS = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")
MAPHS = os.path.join(ROOT, "data", "derived", "marble_map_hs.json")
# 课标条目 ↔ 我方节的直接对位账本（scripts/author_cn_hs_sections.py 产出，D-742）
SECS_LEDGER = os.path.join(ROOT, "data", "derived", "cn_hs_sections.json")
# 选修 A–E 类：课标条目（scripts/extract_curriculum_std_hs_elective.py 产出，D-747）
ELECTIVE = os.path.join(ROOT, "data", "derived", "curriculum_std_hs_elective.json")
# 表 C 那批「课标没要求」逐条对到选修单元的账本（scripts/author_cn_hs_elective_map.py）
ELECT_MAP = os.path.join(ROOT, "data", "derived", "cn_hs_elective_map.json")
OUT = os.path.join(ROOT, "data", "derived", "marble_coverage_hs.json")
COVHS = OUT

STATE_CN = {"has": "有", "form": "形有", "junior": "G7–G9 已编", "none": "无"}
STATE_ORDER = ("has", "form", "junior", "none")
DOMAIN_CN = {
    "Algebra": "代数",
    "Geometry": "几何",
    "Probability": "概率论",
    "Number Representation & Place Value": "数的表示与位值",
    "Data & Statistics": "数据与统计",
    "Mathematical Thinking": "数学思维",
}

# 人工对位：只写判域没点到的条目。值 = (状态, 最接近的节 key 列表)
MANUAL = {
    "Operations with Rational and Irrational Numbers": ("has", ["g1a:4.1"]),
    "Reasoning with Quantities and Units": ("junior", []),
    "Complex Solutions of Polynomial Equations": ("form", ["g1b:7.1", "g1b:7.2"]),
    "Arithmetic of Polynomials": ("junior", []),
    "Zeros, Factors and the Remainder Theorem": ("none", []),
    "Polynomial Identities": ("junior", []),
    "Rational Expressions and Their Operations": ("junior", []),
    "Solving Quadratic Equations": ("has", ["g1a:2.3"]),
    "Radical and Simple Rational Equations": ("junior", []),
    "Solving Linear Systems Algebraically": ("junior", []),
    "Linear and Quadratic Systems": ("junior", []),
    "Matrices and Linear Systems": ("none", []),
    "Rearranging Formulas": ("junior", []),
    "Reading the Structure of Expressions": ("form", ["g1a:5.5"]),
    "Equivalent Forms of Expressions": ("has", ["g1a:5.5", "g1a:2.1"]),
    "Comparing Functions in Different Representations": ("has", ["g1a:3.1"]),
    "Graphing Linear and Quadratic Functions": ("has", ["g1a:2.3"]),
    "Graphing Rational Functions": ("none", []),
    "Graphing Exponential and Logarithmic Functions": ("has", ["g1a:4.2", "g1a:4.4"]),
    "Interpreting Parameters of Exponential Functions": ("has", ["g1a:4.2", "g1a:4.5"]),
    "Combining and Composing Functions": ("form", ["g1a:3.2", "g2b:5.2.3"]),
    "Transformations of Function Graphs": ("has", ["g1a:5.6", "g1a:5.4"]),
    "Inverse Functions": ("form", ["g1a:4.2", "g1a:4.4"]),
    "Exponential Growth Compared with Polynomial Growth": ("has", ["g1a:4.5", "g1a:3.3"]),
    "Matrices and Their Operations": ("none", []),
    "Inverse Trigonometric Functions and Equations": ("none", []),
    "Limits and How to Estimate Them": ("none", []),
    "Continuity and the Intermediate Value Theorem": ("none", []),
    "Antiderivatives and Indefinite Integrals": ("none", []),
    "Accumulation and the Definite Integral": ("none", []),
    "The Fundamental Theorem of Calculus": ("none", []),
    "Areas and Volumes by Integration": ("none", []),
    "Average Value and Net Change": ("form", ["g2b:5.1.1"]),
    "Slope Fields and Separable Equations": ("none", []),
    "Exponential and Logistic Growth Models": ("form", ["g2b:5.3.1", "g2b:5.3.2"]),
    "Infinite Series and Convergence Tests": ("none", []),
    "Power Series and Taylor Polynomials": ("none", []),
    "Determinants and Linear Transformations": ("none", []),
    "Rigid Motions and Congruence": ("junior", []),
    "Formal Constructions and Inscribed Polygons": ("junior", []),
    "Similarity Transformations and the AA Criterion": ("junior", []),
    "Using Similarity Criteria": ("junior", []),
    "Circle Angle Relationships": ("junior", []),
    "Modelling with Geometry and Density": ("form", ["g1b:8.3"]),
    "Parametric Equations and Curves": ("none", []),
    "Polar Coordinates and Polar Curves": ("none", []),
    "Vector-Valued Functions and Motion in the Plane": ("form", ["g1b:6.4"]),
    "Expected Payoff and Fair Decisions": ("has", ["g2c:7.3.1"]),
    # ===== 大学预科细条目（D-759）：人教A版五册逐条判域 =====
    # 导数族在选必二第五章，空间向量族在选必一第一章，计数族在选必三第六章；
    # 定积分、级数、极坐标/参数方程、矩阵、二阶导与中值定理在 2019 版五册里不列，
    # 判 none 不硬凑；教材出现记号但没有对应节的判 form。
    "Evaluating Limits by Algebra": ("form", ["g2b:5.1.2"]),
    "Infinite Limits and Limits at Infinity": ("none", []),
    "Continuity on a Closed Interval and the Extreme Value Theorem": ("form", ["g2b:5.3.2"]),
    "Derivative Notation and Differentiability": ("has", ["g2b:5.1.2"]),
    "Tangent Lines and Linear Approximation": ("has", ["g2b:5.1.2"]),
    "Reading a Derivative from a Graph": ("has", ["g2b:5.1.2", "g2b:5.3.1"]),
    "Product and Quotient Rules": ("has", ["g2b:5.2.2"]),
    "The Chain Rule for Composite Functions": ("has", ["g2b:5.2.3"]),
    "Implicit Differentiation": ("none", []),
    "Higher-Order Derivatives and What They Report": ("none", []),
    "Derivatives of Inverse Functions": ("none", []),
    "Related Rates": ("form", ["g2b:5.1.1"]),
    "Straight-Line Motion: Position, Velocity and Acceleration": ("form", ["g2b:5.1.1"]),
    "Interpreting Rates in Context with Units": ("form", ["g2b:5.1.1"]),
    "The Mean Value Theorem and Its Consequences": ("none", []),
    "Candidates Test and Absolute Extrema": ("has", ["g2b:5.3.2"]),
    "Concavity, Inflection Points and Curve Sketching": ("none", []),
    "Standard Antiderivatives and the Reversed Power Rule": ("none", []),
    "Fixing the Constant from an Initial Condition": ("none", []),
    "Riemann Sums and Sigma Notation": ("none", []),
    "Properties of the Definite Integral": ("none", []),
    "The Accumulation Function and Net Change": ("none", []),
    "Differentiating an Accumulation Function": ("none", []),
    "Evaluating Definite Integrals from Antiderivatives": ("none", []),
    "Slope Fields and Solution Curves": ("none", []),
    "Solving Separable Differential Equations": ("none", []),
    "Exponential Growth and Decay Models": ("has", ["g1a:4.5"]),
    "The Logistic Differential Equation": ("none", []),
    "Solving the Logistic Equation": ("none", []),
    "Area Between Curves": ("none", []),
    "Volumes by Discs and Washers": ("none", []),
    "Volumes with Known Cross-Sections": ("form", ["g1b:8.3"]),
    "Net Change from a Rate": ("none", []),
    "Average Value of a Function": ("none", []),
    "Slopes and Second Derivatives of Parametric Curves": ("none", []),
    "Arc Length and Speed of Parametric Curves": ("none", []),
    "Slopes of Polar Curves": ("none", []),
    "Area and Arc Length in Polar Coordinates": ("none", []),
    "Integrating Vector-Valued Functions": ("none", []),
    "Geometric and p-Series": ("form", ["g2b:4.3.2"]),
    "Comparison, Ratio and Integral Tests": ("none", []),
    "Alternating Series and Error Bounds": ("none", []),
    "Taylor and Maclaurin Polynomials": ("none", []),
    "Radius and Interval of Convergence": ("none", []),
    "The Lagrange Error Bound": ("none", []),
    "Polynomial End Behaviour and Zeros": ("form", ["g1a:3.2"]),
    "Solving Polynomial and Rational Inequalities with Sign Charts": ("form", ["g1a:2.3"]),
    "Comparing Linear, Exponential and Logarithmic Growth": ("form", ["g1a:4.5"]),
    "Logarithm Laws and Solving Exponential Equations": ("has", ["g1a:4.3", "g1a:4.4"]),
    "Exponential Modelling: Compound Interest and Half-Life": ("has", ["g1a:4.5"]),
    "Sinusoidal Functions and Periodic Modelling": ("has", ["g1a:5.6"]),
    "Solving Trigonometric Equations": ("form", ["g1a:5.4"]),
    "Vector Addition, Subtraction and Scalar Multiplication": ("has", ["g1b:6.2"]),
    "Vectors in Applications: Bearings, Forces and Resultants": ("has", ["g1b:6.4"]),
    "Eliminating the Parameter": ("none", []),
    "Matrix Operations and Inverses": ("none", []),
    "Solving Linear Systems with Matrices": ("none", []),
    "Counting Principles, Permutations and Combinations": ("has", ["g2c:6.1"]),
    "The Binomial Theorem and Its Proof": ("has", ["g2c:6.3.1"]),
    "Strong Induction and Induction on Inequalities": ("has", ["g2b:4.4"]),
    "The Dot Product in Geometry and Work": ("has", ["g2a:1.1.2"]),
    "Lines in Space: Vector Equations": ("has", ["g2a:1.4.1"]),
    "Planes in Space: Normal Form and Distance": ("has", ["g2a:1.4.1"]),
    "Intersections and Angles between Lines and Planes": ("has", ["g2a:1.4.2"]),
    "Cross Product, Areas and Volumes": ("none", []),
}


# ---------------------------------------------------------------- 六个零条目域
# Marble 上游这 6 个域本身就是**早期闭域**（D-735 实测：计数止 9 岁、数学思维止 12 岁、
# 测量/分数/乘除/加减止 13 岁、比与比例止 14 岁），②G9＋③ 段一条都没有。这不是数据缺口——
# 它们的高中形态被 12 域里的其他域以别的名义收下了，逐域点名到具体条目，不新造重复概念。
# (域, 中文, 上游止于几岁, 收下它的条目 id, 对应 CCSS 高中码族, 一句话)
CROSS_DOMAINS = [
    ("Measurement", "测量", 13,
     ["mtx_g_volume_reason", "mtx_g_cross_section", "mtx_g_geo_model"],
     "HSG-GMD.A.1–3 / HSG-GMD.B.4 / HSG-MG.A.1–3",
     "面积与体积的公式推理、截面与旋转体、几何建模与密度"),
    ("Ratio & Proportion", "比与比例", 14,
     ["mtx_g_trig_ratios", "mtx_g_similarity", "mtx_g_similar_apply", "mtx_trig_model", "mtx_trig_identity"],
     "HSG-SRT.A–C（13 码）/ HSF-TF.A–B",
     "相似判定与三角比（比值的另一种写法）、周期现象的建模"),
    ("Fractions", "分数", 13,
     ["mtx_a_rational_expr", "mtx_a_radical_eq"],
     "HSA-APR.1 / HSA-APR.6 / HSA-APR.7",
     "分式（有理式）的化简与四则运算、多项式长除法、分式方程的增根判别"),
    ("Multiplication & Division", "乘除", 13,
     ["mtx_g_matrices", "mtx_a_systems_matrix", "mtx_n_complex_arith", "mtx_g_vectors"],
     "HSN-VM.6–12 / HSN-CN.1–3",
     "矩阵与向量的乘法、复数的乘除、矩阵解线性方程组"),
    ("Addition & Subtraction", "加减", 13,
     ["mtx_a_poly_arith", "mtx_a_rational_expr", "mtx_a_poly_identity"],
     "HSA-APR.1 / HSA-APR.4",
     "多项式与分式的加减、同类项合并、恒等式的展开与因式分解"),
    ("Counting & Cardinality", "计数", 9,
     ["mtx_p_perm_comb", "mtx_p_rules", "mtx_p_events", "mtx_p_random_var"],
     "HSS-CP.1–9 / HSS-MD.1–5",
     "加法与乘法原理、排列与组合、样本空间与随机变量"),
]


# ---------------------------------------------------------------- 169 条落在哪个子分支（D-763）
# 有条目的 104 条不用这张表：直接按它已经对上的我方节，查 math_taxonomy 的 hs_sections 归位。
# 下面 65 条是我方没对应节的（判 none 52 + G7–G9 已编 13），只能显式点名，一条一行、可逐条核。
# 分配口径：微分方程 / 线性代数 / 微积分 / 解析几何 / 组合数学 按条目名的概念族；
# 其余落到该 Marble 域默认的子分支（MT.sub_of：Algebra→初等代数、Geometry|Measurement→几何、
# 算术那六个域→算术、Probability→概率论、Data & Statistics→数理统计）。
HS_SUB = {    "mtx_cal_integral_accum": "微积分",  # Accumulation and the Definite Integral
    "mtx_ser_alternating": "微积分",  # Alternating Series and Error Bounds
    "mtx_cal_antideriv": "微积分",  # Antiderivatives and Indefinite Integrals
    "mtx_cal_area_between": "微积分",  # Area Between Curves
    "mtx_cal_int_apply": "微积分",  # Areas and Volumes by Integration
    "mtx_a_poly_arith": "初等代数",  # Arithmetic of Polynomials
    "mtx_cal_average_value": "微积分",  # Average Value of a Function
    "mtx_ser_tests": "微积分",  # Comparison, Ratio and Integral Tests
    "mtx_cal_concavity": "微积分",  # Concavity, Inflection Points and Curve Sketching
    "mtx_cal_continuity": "微积分",  # Continuity and the Intermediate Value Theorem
    "mtx_cal_inverse_fn_deriv": "微积分",  # Derivatives of Inverse Functions
    "mtx_calc_matrix_det": "线性代数",  # Determinants and Linear Transformations
    "mtx_cal_ftc_part1": "微积分",  # Differentiating an Accumulation Function
    "mtx_cal_ftc_eval": "微积分",  # Evaluating Definite Integrals from Antiderivatives
    "mtx_cal_initial_condition": "微分方程",  # Fixing the Constant from an Initial Condition
    "mtx_fn_graph_rational": "初等代数",  # Graphing Rational Functions
    "mtx_cal_higher_deriv": "微积分",  # Higher-Order Derivatives and What They Report
    "mtx_cal_implicit": "微积分",  # Implicit Differentiation
    "mtx_cal_limit_infinite": "微积分",  # Infinite Limits and Limits at Infinity
    "mtx_ser_converge": "微积分",  # Infinite Series and Convergence Tests
    "mtx_cal_limit_intro": "微积分",  # Limits and How to Estimate Them
    "mtx_a_systems_nonlinear": "初等代数",  # Linear and Quadratic Systems
    "mtx_a_systems_matrix": "线性代数",  # Matrices and Linear Systems
    "mtx_g_matrices": "线性代数",  # Matrices and Their Operations
    "mtx_pre_matrix_ops": "线性代数",  # Matrix Operations and Inverses
    "mtx_cal_net_change": "微积分",  # Net Change from a Rate
    "mtx_a_poly_identity": "初等代数",  # Polynomial Identities
    "mtx_ser_power": "微积分",  # Power Series and Taylor Polynomials
    "mtx_cal_integral_props": "微积分",  # Properties of the Definite Integral
    "mtx_a_radical_eq": "初等代数",  # Radical and Simple Rational Equations
    "mtx_ser_radius": "微积分",  # Radius and Interval of Convergence
    "mtx_a_rational_expr": "初等代数",  # Rational Expressions and Their Operations
    "mtx_a_rearrange": "初等代数",  # Rearranging Formulas
    "mtx_cal_riemann_sums": "微积分",  # Riemann Sums and Sigma Notation
    "mtx_cal_diffeq": "微分方程",  # Slope Fields and Separable Equations
    "mtx_cal_slope_fields": "微分方程",  # Slope Fields and Solution Curves
    "mtx_a_systems_linear": "初等代数",  # Solving Linear Systems Algebraically
    "mtx_pre_matrix_systems": "线性代数",  # Solving Linear Systems with Matrices
    "mtx_cal_separable": "微分方程",  # Solving Separable Differential Equations
    "mtx_cal_logistic_solve": "微分方程",  # Solving the Logistic Equation
    "mtx_cal_antideriv_basic": "微积分",  # Standard Antiderivatives and the Reversed Power Rule
    "mtx_ser_taylor_poly": "微积分",  # Taylor and Maclaurin Polynomials
    "mtx_cal_accum_function": "微积分",  # The Accumulation Function and Net Change
    "mtx_cal_ftc": "微积分",  # The Fundamental Theorem of Calculus
    "mtx_ser_error": "微积分",  # The Lagrange Error Bound
    "mtx_cal_logistic_eq": "微分方程",  # The Logistic Differential Equation
    "mtx_cal_mvt": "微积分",  # The Mean Value Theorem and Its Consequences
    "mtx_cal_volume_disc": "微积分",  # Volumes by Discs and Washers
    "mtx_a_poly_zeros": "初等代数",  # Zeros, Factors and the Remainder Theorem
    "mtx_calc_param_arclen": "解析几何",  # Arc Length and Speed of Parametric Curves
    "mtx_calc_polar_area": "解析几何",  # Area and Arc Length in Polar Coordinates
    "mtx_g_circle_angles": "几何",  # Circle Angle Relationships
    "mtx_ib_cross_area": "线性代数",  # Cross Product, Areas and Volumes
    "mtx_pre_param_eliminate": "解析几何",  # Eliminating the Parameter
    "mtx_g_constructions": "几何",  # Formal Constructions and Inscribed Polygons
    "mtx_calc_vec_integrate": "微积分",  # Integrating Vector-Valued Functions
    "mtx_trig_inverse": "几何",  # Inverse Trigonometric Functions and Equations
    "mtx_calc_param": "解析几何",  # Parametric Equations and Curves
    "mtx_calc_polar": "解析几何",  # Polar Coordinates and Polar Curves
    "mtx_g_rigid": "几何",  # Rigid Motions and Congruence
    "mtx_g_similarity": "几何",  # Similarity Transformations and the AA Criterion
    "mtx_calc_param_deriv": "微积分",  # Slopes and Second Derivatives of Parametric Curves
    "mtx_calc_polar_deriv": "解析几何",  # Slopes of Polar Curves
    "mtx_g_similar_apply": "几何",  # Using Similarity Criteria
    "mtx_n_quantity": "算术",  # Reasoning with Quantities and Units
    # 复数 3 条不另改判：taxonomy 把必修二 7.x 那几节归在算术（数系扩展），按节说话    # 基与坐标算线性代数的概念族（原来靠 Geometry 默认落到思维，不对）
    "mtx_v2_basis": "线性代数",  # Bases and Coordinates for Plane Vectors
}


def _load(p):
    return json.load(io.open(p, encoding="utf-8"))


_NOKB = None


def nokb_codes():
    """「三套课标都没有」的 6 条：必修、选必、选修 A–E 都判无（账本 verdict=no，D-747 表 D）。
    逐条表里给这几条挂一个灰色标记，好把「课标没这条要求」和「课标根本没这块内容」分开。"""
    global _NOKB
    if _NOKB is None:
        em = _load(ELECT_MAP) if os.path.exists(ELECT_MAP) else {}
        _NOKB = set(e["code"] for e in (em.get("entries") or []) if e.get("verdict") == "no")
    return _NOKB


def build():
    topics = [t for t in _load(TOPICS)["topics"] if t.get("subject") == "Mathematics"]
    mp = _load(MAPHS)
    secs = {}
    mine = {}
    for bid, b in mp["books"].items():
        for u in b["units"]:
            for s in u["sections"]:
                secs[s["key"]] = {"key": s["key"], "title": s["title"],
                                  "book": b.get("title") or bid, "no": s["no"],
                                  "goals": s.get("goals") or 0}
                d = mine.setdefault(s["domain"], {"sections": 0, "goals": 0})
                d["sections"] += 1
                d["goals"] += s.get("goals") or 0
    names = [t["name"] for t in topics]
    # 判域点名：从 marble_map_hs 里读 why
    by_why = {}
    for bid, b in mp["books"].items():
        for u in b["units"]:
            for s in u["sections"]:
                why = s.get("why") or ""
                for n in names:
                    if n.lower() in why.lower():
                        by_why.setdefault(n, []).append(s["key"])
    rows = []
    for t in topics:
        n = t["name"]
        if n in by_why:
            state, keys, basis = "has", by_why[n], "判域点名"
        elif n in MANUAL:
            state, keys = MANUAL[n]
            basis = "人工对位"
        else:
            state, keys, basis = "none", [], "未判"
        rows.append({
            "code": t["id"], "name": n, "domain": t["domain"],
            # track：带 ccss-math 高中码的算「教材带」（人教A版五册该管），
            # 只挂大学预科大纲锚的算「大学预科带」（五册本就不编，判 none 是超纲不是漏编，D-759）。
            "track": "hs" if any(x.startswith("ccss-math:") for x in t["standards"]) else "pre",
            "domain_cn": DOMAIN_CN.get(t["domain"], t["domain"]),
            "type": t.get("type"), "centrality": t.get("centrality"),
            "age": [t.get("ageRangeStart"), t.get("ageRangeEnd")],
            "state": state, "basis": basis,
            "sections": [secs[k] for k in keys if k in secs],
            "keys": keys,
        })
    # 子分支归属：先按我方节（权威），再按显式表，最后按域默认；三者都空就是数据出问题
    sec2sub = {}
    for _b, _br, _s in MT.iter_subs():
        for _k in (_s.get("hs_sections") or []):
            sec2sub.setdefault(_k, _s["cn"])
    for r in rows:
        cands = [sec2sub[k] for k in r["keys"] if k in sec2sub]
        if len(set(cands)) > 1:
            # 一条条目常挂好几个我方节，跨了子分支就按「显式表优先、否则多数票」定，
            # 不能让首个 key 说了算（如「基与坐标」挂集合+两处向量）
            sub = HS_SUB.get(r["code"]) or max(dict.fromkeys(cands), key=cands.count)
        else:
            sub = cands[0] if cands else None
        r["sub"] = sub or HS_SUB.get(r["code"]) or MT.sub_of(r["domain"])
    bad = [r["code"] for r in rows if not r["sub"]]
    if bad:
        raise SystemExit("这些条目没有子分支：%s" % ", ".join(bad))
    rows.sort(key=lambda r: (list(DOMAIN_CN).index(r["domain"])
                             if r["domain"] in DOMAIN_CN else 99,
                             STATE_ORDER.index(r["state"]), r["name"]))
    doms = []
    for dname, dcn in DOMAIN_CN.items():
        rs = [r for r in rows if r["domain"] == dname]
        if not rs:
            continue
        c = {s: sum(1 for r in rs if r["state"] == s) for s in STATE_ORDER}
        doms.append({"name": dname, "cn": dcn, "total": len(rs), "counts": c,
                     "rows": rs,
                     "mine_sections": mine.get(dname, {}).get("sections", 0),
                     "mine_goals": mine.get(dname, {}).get("goals", 0)})
    tot = {s: sum(1 for r in rows if r["state"] == s) for s in STATE_ORDER}
    # 六个零条目域的跨域去向：点名到具体条目，域分布现算，不手填数字
    _by_id = {t["id"]: t for t in topics}
    cross = []
    for dname, dcn, end, ids, codes, why in CROSS_DOMAINS:
        items = [(_by_id[i]["name"], DOMAIN_CN.get(_by_id[i]["domain"], _by_id[i]["domain"]))
                 for i in ids if i in _by_id]
        hosts = collections.Counter(h for _n, h in items)
        cross.append({"domain": dname, "cn": dcn, "upstream_end": end,
                      "n": len(items), "items": [n for n, _h in items],
                      "hosts": [{"cn": h, "n": k} for h, k in hosts.most_common()],
                      "codes": codes, "why": why})
    return {
        "version": 1,
        "note": "Marble 9–12 年级（14–18 岁，含大学预科）%d 条 ↔ 我方人教A版五册；" % len(rows) +
                "四态 has/form/junior/none；不并进 514 条那张表、不参与换算率。",
        "band": {"label": "②G9＋③ 段（G9–G12 ＋ 大学预科）", "age": [14, 18], "total": len(rows),
                 "hs": sum(1 for r in rows if r["track"] == "hs"),
                 "pre": sum(1 for r in rows if r["track"] == "pre")},
        "totals": tot,
        "mine": {"sections": sum(v["sections"] for v in mine.values()),
                 "goals": sum(v["goals"] for v in mine.values())},
        "domains": doms,
        "crossdomains": {
            "note": "Marble 上游这 6 个域本身就是早期闭域（计数止 9 岁、测量/分数/乘除/加减止 13 岁、"
                    "比与比例止 14 岁），②G9＋③ 段 0 条；它们的高中形态被 12 域里别的域以别的名义收下，"
                    "逐域点名到具体条目（D-762），不新造重复概念。",
            "rows": cross},
        "rows": rows,
    }


def write_json(data=None):
    data = data or build()
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return data


# ---------------------------------------------------------------- 渲染
CSS = """
<style>
.hsb{margin:26px 0 0}
.hsb .lead{margin:0 0 12px;font-size:12.8px;line-height:1.85;color:#5c5c64}
.hsb .lead b{color:#8a5a12}
.hsb table{width:100%;border-collapse:collapse;font-size:12.4px;line-height:1.55}
.hsb th,.hsb td{border-bottom:1px solid #e6e7eb;padding:7px 8px;text-align:left;vertical-align:top}
.hsb th{font-weight:600;color:#6a6f78;font-size:11.6px;background:#f7f8fa;white-space:nowrap}
.hsb td.ct,.hsb th.ct{text-align:center;white-space:nowrap}
.hsb td.num{font-variant-numeric:tabular-nums}
.hsb h3{margin:22px 0 8px;font-size:13.5px;color:#2f3138;font-weight:600}
.hsb h3 span{font-weight:400;color:#8f939c;font-size:11.8px;margin-left:8px}
.hsb .st{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;white-space:nowrap}
.hsb .st-has{background:#e8f0fa;color:#1e63b0}
.hsb .st-form{background:#fbf1e2;color:#b0741f}
.hsb .st-junior{background:#e7f3ee;color:#2f7d5f}
.hsb .st-none{background:#f2f3f5;color:#8a8d96}
/* 「课标三套都没有」灰标：虚线、无底色，跟四态色块区分开，不与状态混淆 */
.hsb .nokb{display:inline-block;margin-left:5px;padding:0 5px;border:1px dashed #c6cad2;
  border-radius:3px;font-size:10.4px;line-height:1.5;color:#8d8f97;vertical-align:1px;
  white-space:nowrap;cursor:help}
.hsb .secs{color:#3c4657}
.hsb a.secs{color:inherit;text-decoration:none;border-bottom:1px solid #dfe3ea}
.hsb a.secs:hover{color:#1e63b0;border-bottom-color:#1e63b0}
.hsb .secs i{color:#8f939c;font-style:normal;font-size:11.4px;padding-left:6px;white-space:nowrap}
.hsb .basis{color:#9a9aa2;font-size:11.2px;white-space:nowrap}
/* D-772 补记五：Marble 条目英文名下面那行中文译名 */
.hsb td.nm i.zh{display:block;font-style:normal;font-weight:400;font-size:11.8px;
                color:#55555e;margin-top:2px;line-height:1.45}
.hsb .sum td.tot{font-weight:600}
/* 跨域表的点名条目：条目名是英文长串，必须允许折行，不能 nowrap 顶出表格 */
.hsb .basis.items{white-space:normal;font-size:11px;line-height:1.6}
</style>
"""


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("%", "&#37;"))


def _age(a):
    if not a or a[0] is None:
        return "—"
    return "%s–%s" % (a[0], a[1] if a[1] is not None else a[0])


def _secs_cell(r):
    if not r["sections"]:
        return "—"
    # 覆盖率页这一带也点得进节页（D-744），与课标对位页同一套 sec_item()
    return "<br>".join(sec_item(s) for s in r["sections"])


def summary_table(d):
    h = ['<table class="sum"><thead><tr><th>域</th><th class="ct">它（条）</th>'
         '<th class="ct">我（节）</th><th class="ct">我（条）</th>']
    for s in STATE_ORDER:
        h.append('<th class="ct">%s</th>' % STATE_CN[s])
    h.append('</tr></thead><tbody>')
    for dom in d["domains"]:
        c = dom["counts"]
        h.append('<tr><td>%s <i style="color:#8f939c;font-style:normal;font-size:11.4px">%s</i></td>'
                 '<td class="ct num">%d</td><td class="ct num">%d</td><td class="ct num">%d</td>'
                 % (_esc(dom["cn"]), _esc(dom["name"]), dom["total"],
                    dom["mine_sections"], dom["mine_goals"]))
        for s in STATE_ORDER:
            h.append('<td class="ct num">%d</td>' % c[s])
        h.append('</tr>')
    t = d["totals"]
    h.append('<tr class="tot"><td class="tot">合计</td><td class="ct num">%d</td>'
             '<td class="ct num">%d</td><td class="ct num">%d</td>'
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"]))
    for s in STATE_ORDER:
        h.append('<td class="ct num">%d</td>' % t[s])
    h.append('</tr></tbody></table>')
    return "".join(h)


def rows_table(rows):
    h = ['<table><thead><tr><th>Marble 条目</th><th class="ct">年龄</th>'
         '<th class="ct">判定</th><th>我方最近的节</th><th class="ct">来源</th>'
         '</tr></thead><tbody>']
    nokb = nokb_codes()
    for r in rows:
        mark = (' <span class="nokb" title="必修、选必、选修 A–E 都没有这条要求——'
                '不是「教材没编」，是「课标就没写」">课标全无</span>'
                if r["code"] in nokb else "")
        h.append('<tr><td class="nm">%s%s%s</td><td class="ct num">%s</td>'
                 '<td class="ct"><span class="st st-%s">%s</span></td>'
                 '<td>%s</td><td class="basis">%s</td></tr>'
                 % (_esc(r["name"]), mark, MZ.zh_line(r["name"]), _age(r["age"]),
                    r["state"], STATE_CN[r["state"]], _secs_cell(r), _esc(r["basis"])))
    h.append('</tbody></table>')
    return "".join(h)


def cross_table(d):
    """六个零条目域：②G9＋③ 段 0 条，但内容收在别的域——逐域点名，不新造重复条目（D-762）。"""
    cd = d.get("crossdomains") or {}
    rows = cd.get("rows") or []
    if not rows:
        return ""
    h = ['<h3>六个零条目域：②G9＋③ 段 0 条，内容收在别的域<span>跨域点名，不新造概念</span></h3>']
    h.append('<p class="lead">%s</p>' % _esc(cd["note"]))
    h.append('<table><thead><tr><th>域</th><th class="ct">上游止于</th><th class="ct">高中形态</th><th class="ct">收在</th><th>是什么<span class="basis">（课标码 / 点名条目）</span></th></tr></thead><tbody>')
    for r in rows:
        hosts = " · ".join("%s %d" % (x["cn"], x["n"]) for x in r["hosts"])
        h.append('<tr><td><b>%s</b><br><span class="basis">%s</span></td><td class="ct num">%d 岁</td><td class="ct num">%d 条</td><td class="ct">%s</td><td>%s<br><span class="basis">%s</span><br><span class="basis items">%s</span></td></tr>'
                 % (_esc(r["cn"]), _esc(r["domain"]), r["upstream_end"], r["n"],
                    _esc(hosts), _esc(r["why"]), _esc(r["codes"]),
                    _esc("、".join(r["items"]))))
    h.append('</tbody></table>')
    return "".join(h)


def css():
    """页面级注入一次：这些子分支区块散在覆盖页各节里，样式不能靠 section() 顺带吐出来。"""
    return CSS


def section_sub(d, sub, rows):
    """一个子分支里的 ②G9＋③ 段：不再单独成 tab，直接挂在该子分支节内（D-763）。"""
    if not rows:
        return ""
    c = {k: sum(1 for r in rows if r["state"] == k) for k in STATE_ORDER}
    pre = sum(1 for r in rows if r["track"] == "pre")
    h = ['<div class="hsb"><h3>②G9＋③ 段<span>%d 条 · 有 %d／形有 %d／G7–G9 已编 %d／无 %d</span></h3>' % (len(rows), c["has"], c["form"], c["junior"], c["none"])]
    h.append('<p class="lead">这 %d 条按<b>我方节</b>归到「%s」：%d 条直接对应五册里的节、%d 条对的是G7–G9 已编节，其余按概念族点名（明细在 <code>marble_hs_view.py</code> 的 HS_SUB）。其中 %d 条挂的是大学预科大纲锚（AP 微积分 AB/BC、IB 数学 AA HL 这类单元码），人教A版五册本就不编到那一层；这一撮里判「无」的按<b>超纲</b>算，不是漏编。</p>' % (len(rows), _esc(sub), sum(1 for r in rows if r["sections"]), c["junior"], pre))
    h.append(rows_table(rows))
    h.append('</div>')
    return "".join(h)


def section(d, mode="tab", lead=None):
    """mode=tab：给 marble-cover.html 用的隐藏区块（配 tab 按钮）；mode=direct：给课标对位页用的常显区块。"""
    hidden = ' hidden' if mode == "tab" else ''
    h = ['<section id="hs" class="hsb dom"%s>' % hidden, CSS]
    h.append('<h2>②G9＋③ 段<span class="n">它 %d 条 · 我 %d 节 %d 条</span></h2>'
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"]))
    if lead:
        h.append('<p class="lead">%s</p>' % lead)
    else:
        h.append('<p class="lead">这一带拿 Marble 的 <b>%d 条</b>（14–18 岁，G9–G12 ＋ 大学预科）逐条问我方'
                 '<b>人教A版五册</b>（人教A版 2019，113 节 214 条）。它<b>不并进上面的 514 条</b>——'
                 '两带年龄、颗粒度都不同，也不参与 1.22 那类换算率，只单列。</p>' % d["band"]["total"])
    h.append('<p class="lead">这 %d 条里 <b>%d 条只挂大学预科大纲锚</b>（AP 微积分 AB/BC、AP Precalculus、IB 数学 AA HL 的单元码，'
             'D-759 起按单元拆成细条目）；人教A版五册<b>本来就不编</b>这块——定积分、无穷级数、极坐标与参数方程、'
             '矩阵、二阶导与中值定理都在 2019 版五册之外。所以这部分判「无」是<b>超纲</b>，不是漏编。</p>'
             % (d["band"]["total"], d["band"]["pre"]))
    h.append('<p class="lead">判定四态同上面的口径，只把「学前有」换成 <b>G7–G9 已编</b>：'
             'Marble 的 9 年级在我们是初三，那部分内容七–九年级已经编过，五册不复编——'
             '这不算缺口，但也不算五册教材的活，所以单列一态，不混进「有」里去凑覆盖率。</p>')
    h.append(summary_table(d))
    h.append(cross_table(d))
    h.append('<p class="lead">逐条：<b>有</b>＝我方五册教材有对应节；<b>形有</b>＝教材里有、概念层空；'
             '「来源」列写这条的判定怎么来的——<b>判域点名</b>是 <code>marble_map_hs.json</code> 里'
             '某节的 why 点了它的名，<b>人工对位</b>是判域没点到、按教材实况补判的。'
             '课标那一层（高中课标 157 条 → Marble → 我方节）在 '
             '<a href="marble-curriculum.html">marble-curriculum.html</a> 页尾。</p>')
    h.append('<p class="lead">条目名后带 <span class="nokb">课标全无</span> 的 %d 条，是课标三套都没写过的：'
             '必修、选必之外又逐条对过选修 A–E 的 151 条，仍无一单元认领（账本 '
             '<code>cn_hs_elective_map.json</code> verdict=no，明细见课标页表 D）。'
             '所以这 %d 条的「无」不是「教材没编」，是「课标根本没这块要求」——'
             '补编要另起选修或校本，不在必修/选必的活里。</p>'
             % (len(nokb_codes()), len(nokb_codes())))
    for dom in d["domains"]:
        c = dom["counts"]
        h.append('<h3>%s<span>它 %d · 我 %d 节 %d 条 · 有 %d／形有 %d／G7–G9 已编 %d／无 %d</span></h3>'
                 % (_esc(dom["cn"]), dom["total"], dom["mine_sections"], dom["mine_goals"],
                    c["has"], c["form"], c["junior"], c["none"]))
        h.append(rows_table(dom["rows"]))
    h.append('</section>')
    return "".join(h)


def tab_button(d):
    return ('<button class="tab" data-t="hs">②G9＋③ 段'
            '<i>14–18 岁</i><span>%d</span></button>' % d["band"]["total"])


REL_CN = {"same": "对得上", "part": "部分", "cn_more": "课标更细",
          "mtx_more": "Marble 更宽", "none": "无"}
KIND_CN = {"not_in_std": "课标没这条要求", "pre_secondary": "义务教育已覆盖",
           "structural": "课程体系不同"}


def secs_cell(row):
    """账本一行 → 「我方节」单元格。落空时写原因类别，不留空「—」。"""
    if row is None:
        return "—"
    if not row["sections"]:
        why = (row.get("reason") or "").strip()
        if len(why) > 26:
            why = why[:26] + "…"
        return '<span class="st st-none">%s</span><br><i class="pg">%s</i>' % (
            _esc(EMPTY_KIND_CN.get(row.get("empty", ""), "无对应节")), _esc(why))
    out = []
    for s in row["sections"]:
        out.append(sec_item(s))
    if row.get("basis") == "单元对位":
        out.append('<i class="pg">按课标单元结构对位</i>')
    return "<br>".join(out)


EMPTY_KIND_CN = {"activity": "教材以活动呈现", "reading": "教材作阅读材料",
                 "none": "教材不单列"}

# ── 节 → 节页链接（D-744） ───────────────────────────────────────────────
# 页里凡出现「我方节」，都点得进去。路径不靠猜：按册目录里实际存在的文件名反推，
# 章号在选必三册沿用全书连续编号（选必一 11–13、选必二 14–15、选必三 16–18），
# 偏移量按 min(文件章号) − min(节章号) 现算，算不出或不存在的节就不给链接（宁缺不 404）。
MATH_WEB = os.path.join(ROOT, "output", "web", "hs", "math")
_SEC_LINK = None


def sec_links():
    global _SEC_LINK
    if _SEC_LINK is not None:
        return _SEC_LINK
    idx = {}
    for bid, b in _load(MAPHS)["books"].items():
        d = os.path.join(MATH_WEB, bid)
        if not os.path.isdir(d):
            continue
        chs = []
        for f in os.listdir(d):
            if not f.endswith(".html") or f.endswith("-sum.html"):
                continue
            part = f[len(bid) + 1:-5].split("-")[0]
            if part.isdigit():
                chs.append(int(part))
        mine = [int(s["no"].split(".")[0]) for u in b["units"] for s in u["sections"]]
        if not chs or not mine:
            continue
        off = min(chs) - min(mine)
        for u in b["units"]:
            for s in u["sections"]:
                parts = s["no"].split(".")
                stem = "%s-%d-%s.html" % (bid, int(parts[0]) + off, "-".join(parts[1:]))
                if os.path.exists(os.path.join(d, stem)):
                    idx[s["key"]] = "hs/math/%s/%s" % (bid, stem)
    _SEC_LINK = idx
    return idx


def sec_item(s):
    """一个我方节 → 带链接的名字 + 册·节号；没有对应页就退成纯文字。"""
    tail = "%s <i>%s %s</i>" % (_esc(s["title"]), _esc(s.get("book") or ""), _esc(s["no"]))
    href = sec_links().get(s.get("key") or "")
    if href:
        return '<a class="secs" href="%s">%s</a>' % (_esc(href), tail)
    return '<span class="secs">%s</span>' % tail


def section_curric(cnmap, d):
    """课标对位页的 ②G9＋③ 段：课标条目（157）→ 我方节 → Marble 主题。

    课标↔Marble 用 `data/derived/cn_hs_map.json`（人写账本，rel 五值）；
    课标↔教材用 `data/derived/cn_hs_sections.json`（`scripts/author_cn_hs_sections.py`，
    单元结构对位 + 逐条收窄 + 落空写明原因）。两跳都是直接对位，不再合成。
    """
    mp = _load(MAPHS)
    led = _load(SECS_LEDGER) if os.path.exists(SECS_LEDGER) else {"items": [], "stats": {}}
    lsecs = {x["code"]: x for x in led["items"]}
    lst = led.get("stats") or {}
    # 主题名 → 节（仅作表 A 的旁证，不再当「我方节」的取数口径）
    tnames = [t["name"] for t in _load(TOPICS)["topics"] if t.get("subject") == "Mathematics"]
    by_name = {}
    for bid, b in mp["books"].items():
        for u in b["units"]:
            for s in u["sections"]:
                why = (s.get("why") or "").lower()
                for n in tnames:
                    if n.lower() in why:
                        by_name.setdefault(n, []).append(
                            {"title": s["title"], "no": s["no"], "key": s["key"],
                             "book": b.get("title") or bid})
    st = cnmap["stats"]
    cn_items = cnmap["cnItems"]
    topics = {t["id"]: t for t in cnmap["topics"]}
    cov = {r["code"]: r for r in d["rows"]}
    el = _load(ELECTIVE) if os.path.exists(ELECTIVE) else None
    emap = _load(ELECT_MAP) if os.path.exists(ELECT_MAP) else None
    h = ['<section id="hs" class="hsb dom">', CSS, """
<style>
.hsb .grp td{background:#f4f5f7;font-weight:600;color:#3c4657;font-size:12px}
.hsb .rel{display:inline-block;padding:0 6px;border-radius:8px;background:#eef1f5;color:#5b6472;
          font-size:10.8px;margin-left:6px;white-space:nowrap}
.hsb .rel-same{background:#e8f0fa;color:#1e63b0}
.hsb .rel-part{background:#fbf1e2;color:#b0741f}
.hsb .rel-cn_more{background:#e7f3ee;color:#2f7d5f}
.hsb .tx{color:#3c4657}
.hsb .pg{color:#b3b3bb;font-size:11px;white-space:nowrap}
.hsb table.tA{table-layout:fixed}
.hsb table.tA th:nth-child(1),.hsb table.tA td:nth-child(1){width:88px;white-space:nowrap}
.hsb table.tA th:nth-child(3),.hsb table.tA td:nth-child(3){width:26%}
.hsb table.tA th:nth-child(4),.hsb table.tA td:nth-child(4){width:25%}
.hsb table.tA th:nth-child(5),.hsb table.tA td:nth-child(5){width:56px}
.hsb table.tB{table-layout:fixed}
.hsb table.tB th:nth-child(1),.hsb table.tB td:nth-child(1){width:96px;white-space:nowrap;font-size:11.2px}
.hsb table.tB th:nth-child(2),.hsb table.tB td:nth-child(2){width:112px}
.hsb table.tB th:nth-child(4),.hsb table.tB td:nth-child(4){width:24%}
.hsb table.tB th:nth-child(5),.hsb table.tB td:nth-child(5){width:56px}

.hsb table.tB .basis,.hsb table.tA .basis{word-break:keep-all}
.hsb table.tC{table-layout:fixed}
.hsb table.tC th:nth-child(1),.hsb table.tC td:nth-child(1){width:116px}
.hsb table.tC th:nth-child(2),.hsb table.tC td:nth-child(2){width:24%}
.hsb table.tC th:nth-child(3),.hsb table.tC td:nth-child(3){width:66px}
.hsb table.tC th:nth-child(4),.hsb table.tC td:nth-child(4){width:24%}
.hsb table.tC th:nth-child(6),.hsb table.tC td:nth-child(6){width:70px}

.hsb table.tD{table-layout:fixed}
.hsb table.tD th:nth-child(1),.hsb table.tD td:nth-child(1){width:22%}
.hsb table.tD th:nth-child(2),.hsb table.tD td:nth-child(2){width:74px;white-space:nowrap}
.hsb table.tD th:nth-child(4),.hsb table.tD td:nth-child(4){width:118px;white-space:nowrap}
/* 主题列也用了 .basis，而 .hsb .basis 是 nowrap（给中文编号用）：表 D 必须解锁才能折行 */
.hsb table.tD .basis{white-space:normal;word-break:normal;overflow-wrap:anywhere}
.hsb .eld{color:#5b6472;font-size:11.4px;line-height:1.7;margin-top:3px}
.hsb .vd{display:inline-block;padding:1px 8px;border-radius:9px;font-size:11px;white-space:nowrap}
.hsb .vd-yes{background:#e7f3ee;color:#2f7d5f}
.hsb .vd-part{background:#fbf1e2;color:#b0741f}
.hsb .vd-no{background:#f0f0f3;color:#75757f}
.hsb table.tE{table-layout:fixed}
.hsb table.tE th:nth-child(1),.hsb table.tE td:nth-child(1){width:60px}
.hsb table.tE th:nth-child(3),.hsb table.tE td:nth-child(3),
.hsb table.tE th:nth-child(4),.hsb table.tE td:nth-child(4),
.hsb table.tE th:nth-child(5),.hsb table.tE td:nth-child(5),
.hsb table.tE th:nth-child(6),.hsb table.tE td:nth-child(6){width:64px}
.hsb table.tE td.cr{color:#4b6b52;cursor:help}
.hsb details.el{margin:6px 0 0}
.hsb details.el summary{cursor:pointer;color:#1e63b0;font-size:12.4px;line-height:1.9}
.hsb details.el ul{margin:4px 0 2px 20px;padding:0}
.hsb details.el li{font-size:11.8px;color:#3c4657;line-height:1.85}

</style>"""]
    h.append('<h2>②G9＋③ 段 · 课标 %d 条 ＋ 选修 A–E %d 条 → Marble %d 条 → 我方 %d 节 %d 条 '
             '<span class="n">课标层已补</span></h2>'
             % (st["cn"]["total"], (el or {}).get("counts", {}).get("items", 0),
                st["mtx"]["total"], d["mine"]["sections"], d["mine"]["goals"]))
    h.append('<p class="lead">课标这一层现在有了：《普通高中数学课程标准（2017年版2020年修订）》'
             '的<b>内容要求 %d 条</b>（必修 %d · 选择性必修 %d），由 '
             '<code>scripts/extract_curriculum_std_hs.py</code> 逐条抽出；'
             '课标 ↔ Marble 这一跳是人写的账本 <code>data/derived/cn_hs_map.json</code>'
             '（rel：对得上 %d · 部分 %d · 课标更细 %d；课标没认领 %d）。'
             '选修 A–E 类另有 %d 条（微积分、空间向量与代数、概率统计、模型、社会调查、'
             '音乐美术体育里的数学），已单抽成表 D、表 E——所以表 A–C 只能说「必修/选必」有没有，'
             '要说「中国没有」得先把选修翻完。原文照抄不改：课标 PDF 里的公式与字母经抽取后是字符残形'
             '（如 犪、犿、犽），每条都给了课标页码，回 PDF 一核即知。</p>'
             % (st["cn"]["total"], st["cn"]["byCourse"]["必修"], st["cn"]["byCourse"]["选择性必修"],
                st["mtx"]["byRel"]["same"], st["mtx"]["byRel"]["part"],
                st["mtx"]["byRel"]["cn_more"], st["cn"]["cnOnly"],
                (el or {}).get("counts", {}).get("items", 0)))
    h.append('<p class="lead"><b>「我方节」现在是直接对位</b>：课标条目 ↔ 节 的账本 '
             '<code>data/derived/cn_hs_sections.json</code>（<code>scripts/author_cn_hs_sections.py</code>）'
             '把 %d 条内容要求逐条落到教材的节：先按课标单元做结构对位（%d 条），单元内再逐条收窄到节号'
             '（%d 条），%d 条落空并写明原因（建模活动 %d、阅读写作 %d）。%d 节里被课标条目认领 '
             '<b>%d 节</b>；一条课标要求落多节、一节被多条要求共同领走都允许。</p>'
             % (lst.get("items", 0),
                (lst.get("byBasis") or {}).get("单元对位", 0),
                (lst.get("byBasis") or {}).get("逐条", 0),
                lst.get("empty", 0),
                (lst.get("emptyByKind") or {}).get("activity", 0),
                (lst.get("emptyByKind") or {}).get("reading", 0),
                lst.get("sectionsTotal", 0), lst.get("sectionsInLedger", 0)))

    # 表 A：被 Marble 认领的课标条目（按课程 / 主题 分组）；44 条 cn_only 进表 B，不在这里留空行
    h.append('<h3>表 A · 课标条目 %d 条中被 Marble 认领的 %d 条<span>逐条给原文、我方节、它落到哪个 Marble 主题</span></h3>'
             % (st["cn"]["total"], st["cn"]["covered"]))
    h.append('<table class="tA"><thead><tr><th>编号</th><th>课标内容要求（原文）</th>'
             '<th>我方节（课标↔节 账本）</th><th>Marble 主题</th>'
             '<th class="ct">课标页</th></tr></thead><tbody>')
    cur_grp = None
    for it in cn_items:
        if not it.get("mtx"):
            continue
        grp = "%s · %s" % (it["course"], it["theme"])
        if grp != cur_grp:
            cur_grp = grp
            n_in = sum(1 for x in cn_items if x.get("mtx")
                       and "%s · %s" % (x["course"], x["theme"]) == grp)
            h.append('<tr class="grp"><td colspan="5">%s（%d 条）</td></tr>'
                     % (_esc(grp), n_in))
        mts = []
        for m in it.get("mtx") or []:
            tid = m if isinstance(m, str) else m.get("id")
            t = topics.get(tid) or {}
            rel = (m.get("rel") if isinstance(m, dict) else t.get("rel")) or "same"
            nm = t.get("name") or tid
            mts.append('%s<span class="rel rel-%s">%s</span>'
                       % (_esc(nm), rel, REL_CN.get(rel, rel)))
        h.append('<tr><td class="basis">%s</td><td class="tx">%s</td><td>%s</td><td>%s</td>'
                 '<td class="ct pg">p.%s</td></tr>'
                 % (_esc(it["code"]), _esc(it["text"]),
                    secs_cell(lsecs.get(it["code"])), "<br>".join(mts) or "—",
                    it.get("pdfPage") or "—"))
    h.append('</tbody></table>')

    # 表 B：课标有、Marble 账本没认领
    cn_only = [x for x in cn_items if not x.get("mtx")]
    h.append('<h3>表 B · 课标有、Marble 没认领 %d 条<span>不是教材漏，是 Marble 的颗粒止步于此</span></h3>'
             % len(cn_only))
    h.append('<p class="lead">这批不进「缺口」：课标有要求，Marble 那一侧没有对应主题。'
             '多数是过程性表述（「通过实例体会…」）、课标独有单元，或建模/阅读类。'
             '「我方节」一列照给——有没有落进教材的节，正是 Marble 与课标的差别所在：'
             'Marble 断在这里，不等于教材没编。</p>')
    h.append('<table class="tB"><thead><tr><th>编号</th><th>单元</th><th>课标内容要求（原文）</th>'
             '<th>我方节</th><th class="ct">课标页</th></tr></thead><tbody>')
    for it in cn_only:
        h.append('<tr><td class="basis">%s</td><td>%s</td><td class="tx">%s</td><td>%s</td>'
                 '<td class="ct pg">p.%s</td></tr>'
                 % (_esc(it["code"]), _esc(it["unit"]), _esc(it["text"]),
                    secs_cell(lsecs.get(it["code"])), it.get("pdfPage") or "—"))
    h.append('</tbody></table>')

    # 表 C：Marble 有、课标没有
    none_t = [t for t in cnmap["topics"] if t.get("rel") == "none"]
    h.append('<h3>表 C · Marble 有、课标没要求 %d 条<span>按原因分三类，不是一律「该补」</span></h3>'
             % len(none_t))
    h.append('<p class="lead">义务教育已覆盖（%d）＝七–九年级讲过、课标不再列；课程体系不同（%d）＝'
             '矩阵、线性规划这类中国课标不设；课标没这条要求（%d）＝Marble 多切出来的。'
             '三类都<b>按课标口径不补</b>，但第三类可以借它的颗粒度回头看我方概念的粗细。'
             '「我方节」一列也照给：这 %d 条里有 %d 条在判域表里被具体的节点名领走——'
             '课标不要求、教材却编了，那才是这张表真正想露出来的东西。'
             '第三类里还有一批「课标没这条要求」其实只是「必修没这条要求」，'
             '选修 A–E 里有的逐条写在下一张表 D。</p>'
             % (st["mtx"]["withoutByKind"].get("pre_secondary", 0),
                st["mtx"]["withoutByKind"].get("structural", 0),
                st["mtx"]["withoutByKind"].get("not_in_std", 0),
                len(none_t),
                sum(1 for t in none_t if (cov.get(t["id"]) or {}).get("sections"))))
    em_by_code = {e["code"]: e for e in (emap or {}).get("entries", [])}
    h.append('<table class="tC"><thead><tr><th>域</th><th>Marble 主题</th><th class="ct">年龄</th>'
             '<th>原因</th><th>我方节</th><th class="ct">我方判定</th></tr></thead><tbody>')
    for t in none_t:
        r = cov.get(t["id"]) or {}
        secs = r.get("sections") or []
        if secs:
            cell = "<br>".join(sec_item(s) for s in secs)
        elif r.get("state") == "junior":
            cell = '<i class="pg">G7–G9 已编，五册不复编</i>'
        else:
            cell = '<i class="pg">判域表里没有节领它</i>'
        why = KIND_CN.get(t.get("kind", ""), t.get("kind") or "—")
        e = em_by_code.get(t["id"])
        if e and e["units"]:
            why += ('<div class="eld">选修%s：%s</div>'
                    % (emap["verdictCn"][e["verdict"]].replace("选修", ""),
                       "、".join("%s·%s" % (u["cls"], _esc(u["name"])) for u in e["units"])))
        h.append('<tr><td>%s</td><td>%s</td><td class="ct num">%s</td><td>%s</td><td>%s</td>'
                 '<td class="ct"><span class="st st-%s">%s</span></td></tr>'
                 % (_esc(DOMAIN_CN.get(t["domain"], t["domain"])), _esc(t["name"]),
                    _age(t.get("age")), why,
                    cell, r.get("state", "none"), STATE_CN.get(r.get("state", "none"), "无")))
    h.append('</tbody></table>')

    # 表 D：表 C 里「判域表也没有节领」的那批，逐条对到选修 A–E
    if emap:
        es = emap["stats"]
        vd = es["byVerdict"]
        h.append('<h3>表 D · 表 C 里没节领的 %d 条，去选修 A–E 里对一遍'
                 '<span>选修有 %d · 只讲一部分 %d · 选修也没有 %d</span></h3>'
                 % (es["total"], vd["yes"], vd["part"], vd["no"]))
        h.append('<p class="lead">表 C 的「原因」写「课标没这条要求」，那句话只对<b>必修、选择性必修</b>成立。'
                 '选修 A 类（供数理方向）就是微积分、空间向量与代数、概率与统计三个专题——'
                 '极限、连续、定积分、牛顿-莱布尼茨公式（微积分基本定理）、矩阵与行列式都在里面。'
                 '所以这一批要分三种说法：<b>选修有</b>（课标三套都要，只是不在必修）、'
                 '<b>选修只讲一部分</b>（例如有牛顿-莱布尼茨公式，却没有「原函数与不定积分」这个单元）、'
                 '<b>选修也没有</b>——只有这一种才真能说「课标没这条要求」。'
                 '账本 <code>data/derived/cn_hs_elective_map.json</code>，逐条写了对位理由；'
                 '选修原文见下面的表 E。</p>')
        h.append('<table class="tD"><thead><tr><th>Marble 主题</th><th class="ct">域</th>'
                 '<th>选修依据（类 · 专题 · 单元 · 条数）</th><th class="ct">选修判定</th>'
                 '</tr></thead><tbody>')
        for e in emap["entries"]:
            if e["units"]:
                cell = "<br>".join("%s类·%s·%s（%d 条）"
                                   % (u["cls"], _esc(u["topic"]), _esc(u["name"]), u["items"])
                                   for u in e["units"])
                cell += '<div class="eld">%s</div>' % _esc(e["why"])
            else:
                cell = '<div class="eld">%s</div>' % _esc(e["why"])
            h.append('<tr><td class="basis">%s</td><td class="ct">%s</td><td class="tx">%s</td>'
                     '<td class="ct"><span class="vd vd-%s">%s</span></td></tr>'
                     % (_esc(e["name"]), _esc(e["domain_cn"]), cell, e["verdict"],
                        emap["verdictCn"][e["verdict"]]))
        h.append('</tbody></table>')

    # 表 E：选修 A–E 全貌（类 → 专题 → 单元 → 条）
    if el:
        c = el["counts"]
        h.append('<h3>表 E · 选修 A–E 类 %d 条<span>%d 个专题 · %d 个单元 · E 类只有课程清单</span></h3>'
                 % (c["items"], c["topics"], c["units"]))
        h.append('<p class="lead">选修的排法与必修不同：没有【内容要求】【教学提示】【学业要求】三段，'
                 '直接是 <b>类 → 专题 → 单元（１．） → 条目（（１））</b>，所以单抽一份 '
                 '<code>data/derived/curriculum_std_hs_elective.json</code>'
                 '（<code>scripts/extract_curriculum_std_hs_elective.py</code>），不并进上面那 %d 条。'
                 'Marble 的 ②G9＋③ 段（G9–G12 ＋ 大学预科）没有对手，所以这批<b>不进覆盖率换算</b>，'
                 '只在这里立着：给表 D 当依据，给概念表回看「大学先修这一段课标怎么写」。'
                 'E 类是学校自选课程，课标只给课程名录，没有内容要求条目。'
                 '<b>学分列取自课标原话</b>（每「类」说明句里写着）：A 类三个专题 2.5／2／1.5，'
                 'B 类四个专题 2／1／2／1，C、D 类每专题同值，E 类不给学分。学分只说明这门课多重，'
                 '不参与条数或覆盖率计算。</p>'
                 % st["cn"]["total"])
        h.append('<table class="tE"><thead><tr><th class="ct">类</th><th>它给谁（课标原话）</th>'
                 '<th class="ct">学分</th><th class="ct">专题</th><th class="ct">单元</th>'
                 '<th class="ct">条</th></tr></thead><tbody>')
        for cl in el["classes"]:
            note = (cl.get("note") or "").strip()
            # 课标原话常常一句跨行被切断，只取第一个逗号前那一截，读起来是完整的
            note = note.split("，")[0].rstrip("、")
            cr = cl.get("credit")
            h.append('<tr><td class="ct"><b>%s 类</b></td>'
                     '<td class="tx" title="%s">%s</td>'
                     '<td class="ct num cr"%s>%s</td>'
                     '<td class="ct num">%d</td><td class="ct num">%d</td><td class="ct num">%d</td></tr>'
                     % (cl["letter"],
                        _esc(cl.get("creditNote") or ""), _esc(note[:64]) or "—",
                        ' title="%s"' % _esc(cl.get("creditNote") or ""),
                        ("%g" % cr) if cr else "—",
                        len(cl["topics"]), cl["units"], cl["items"]))
        h.append('</tbody></table>')

        h.append('<p class="lead">各专题的单元清单（点开看类里的分工）：</p>')
        for cl in el["classes"]:
            if not cl["topics"]:
                h.append('<details class="el"><summary>%s 类 · 只有课程清单（无内容要求条目）'
                         '· 课标不给学分</summary>'
                         '<ul>%s</ul></details>'
                         % (cl["letter"],
                            "".join("<li>%s</li>" % _esc(s) for s in el.get("catalogE") or [])))
                continue
            us = [x for x in el["units"] if x["cls"] == cl["letter"]]
            lis = []
            for t in cl["topics"]:
                names = [u for u in us if u["topic"] == t["name"]]
                lis.append("<li><b>%s</b>（%d 单元 / %d 条%s）：%s</li>"
                           % (_esc(t["name"]), t["units"], t["items"],
                              (" / %g 学分" % t["credit"]) if t.get("credit") else "",
                              "、".join("%s（%d）" % (_esc(u["name"]),
                                                      len([i for i in el["items"]
                                                           if i["cls"] == cl["letter"]
                                                           and i["topic"] == t["name"]
                                                           and i["unit"] == u["no"]]))
                                       for u in names)))
            h.append('<details class="el"><summary>%s 类 · %s%d 专题 / %d 单元 / %d 条</summary>'
                     '<ul>%s</ul></details>'
                     % (cl["letter"],
                        ("%g 学分 · " % cl["credit"]) if cl.get("credit") else "",
                        len(cl["topics"]), cl["units"], cl["items"], "".join(lis)))
    h.append('<p class="lead">逐条覆盖判定（谁领走哪条、我方 113 节归 6 个域）在 '
             '<a href="marble-cover.html#hs">marble-cover.html</a> 的「②G9＋③」一带；'
             '本节只做课标这一层。表里每个「我方节」都点得进节页，没对应页的退成纯文字。</p></section>')
    keys = [s["key"] for b in _load(MAPHS)["books"].values()
            for u in b["units"] for s in u["sections"]]
    idx = sec_links()
    miss = [k for k in keys if k not in idx]
    print("节页链接：%d/%d%s" % (len(keys) - len(miss), len(keys),
                            "" if not miss else "，缺 " + ", ".join(miss[:8])))
    return "".join(h)


def md_section_curric(cnmap, d):
    st = cnmap["stats"]
    none_t = [t for t in cnmap["topics"] if t.get("rel") == "none"]
    cov = {r["code"]: r for r in _load(COVHS)["rows"]}
    el = _load(ELECTIVE) if os.path.exists(ELECTIVE) else None
    emap = _load(ELECT_MAP) if os.path.exists(ELECT_MAP) else None
    L = ["", "## ②G9＋③ 段：课标 %d 条（必修 ＋ 选择性必修）" % st["cn"]["total"], "",
         "课标层：`data/derived/curriculum_std_hs.json`（《普通高中数学课程标准（2017年版2020年修订）》，"
         "`scripts/extract_curriculum_std_hs.py` 抽取）。课标 ↔ Marble：`data/derived/cn_hs_map.json`"
         "（人写账本，rel 五值）。", "",
         "| 读数 | 数 |", "| --- | ---: |",
         "| 课标内容要求（必修 / 选择性必修） | %d（%d / %d） |"
         % (st["cn"]["total"], st["cn"]["byCourse"]["必修"], st["cn"]["byCourse"]["选择性必修"]),
         "| 课标条目被 Marble 认领 | %d |" % st["cn"]["covered"],
         "| 课标条目 Marble 没认领（cn_only） | %d |" % st["cn"]["cnOnly"],
         "| Marble ②G9＋③ 段主题 | %d |" % st["mtx"]["total"],
         "| 其中课标认领（对得上 / 部分 / 课标更细） | %d（%d / %d / %d） |"
         % (st["mtx"]["withCn"], st["mtx"]["byRel"]["same"], st["mtx"]["byRel"]["part"],
            st["mtx"]["byRel"]["cn_more"]),
         "| 其中课标没要求（义务教育已覆盖 / 体系不同 / 课标没这条） | %d（%d / %d / %d） |"
         % (st["mtx"]["withoutCn"], st["mtx"]["withoutByKind"].get("pre_secondary", 0),
            st["mtx"]["withoutByKind"].get("structural", 0),
            st["mtx"]["withoutByKind"].get("not_in_std", 0)), "",
         "**「我方节」是直接对位**：账本 `data/derived/cn_hs_sections.json`"
         "（`scripts/author_cn_hs_sections.py`）把 %d 条内容要求逐条落到教材的节——"
         "按课标单元结构对位 %d 条、单元内逐条收窄 %d 条、落空 %d 条（建模活动 %d、阅读写作 %d，"
         "原因逐条写在账本里）；113 节全部被认领。",
         "",
         "表 C（Marble 有、课标没要求 %d 条）也给「我方节」：%d 条在判域表里被具体节点名领走"
         "（有 %d / 形有 %d），其余写「G7–G9 已编，五册不复编」或「判域表里没有节领它」——"
         "课标不要求、教材却编了，这一列才是这张表的用处。"
         % (len(none_t), sum(1 for t in none_t if (cov.get(t["id"]) or {}).get("sections")),
            sum(1 for t in none_t if (cov.get(t["id"]) or {}).get("state") == "has"),
            sum(1 for t in none_t if (cov.get(t["id"]) or {}).get("state") == "form")),
         "",
         "三张表的「我方节」都是链接：113 节在 `output/web/hs/math/<册>/` 都有页，"
         "路径按册目录实际文件名反推（选必三册章号沿用全书连续编号 11–18，偏移量现算），"
         "找不到页就退成纯文字，不给 404。覆盖率页「②G9＋③ 段」的逐条节列走同一套。", ""]
    led = _load(SECS_LEDGER) if os.path.exists(SECS_LEDGER) else {"stats": {}}
    ls = led.get("stats") or {}
    L = [x % (ls.get("items", 0), (ls.get("byBasis") or {}).get("单元对位", 0),
              (ls.get("byBasis") or {}).get("逐条", 0), ls.get("empty", 0),
              (ls.get("emptyByKind") or {}).get("activity", 0),
              (ls.get("emptyByKind") or {}).get("reading", 0))
         if x.count("%d") == 6 else x for x in L]
    if emap and el:
        ec, ev = emap["stats"], emap["stats"]["byVerdict"]
        add = [
            "表 D（表 C 里判域表也没节领的 %d 条，逐条对到选修 A–E）：**选修有 %d 条**"
            "（课标三套都要求，只是不在必修）、**选修只讲一部分 %d 条**、"
            "**选修也没有 %d 条**——只有这 %d 条才真能说「课标没这条要求」。"
            "账本 `data/derived/cn_hs_elective_map.json`（`scripts/author_cn_hs_elective_map.py`），"
            "逐条写了为什么这么判。" % (ec["total"], ev["yes"], ev["part"], ev["no"], ev["no"]),
            "",
            "表 E（选修 A–E 全貌）：**%d 条 / %d 单元 / %d 专题**，单抽 "
            "`data/derived/curriculum_std_hs_elective.json`"
            "（`scripts/extract_curriculum_std_hs_elective.py`）。结构是 类→专题→单元→条目，"
            "没有【内容要求】/【教学提示】/【学业要求】三段；E 类是学校自选课程，课标只给课程名录、"
            "没有内容要求条目。这批**不进覆盖率换算**——Marble 的 ②G9＋③ 段（G9–G12 ＋ 大学预科）没有对手。"
            % (el["counts"]["items"], el["counts"]["units"], el["counts"]["topics"]),
            "学分（取课标原话，写在 elective JSON 的 classes[].credit / topics[].credit）："
            "A 类 6（2.5／2／1.5）· B 类 6（2／1／2／1）· C 类 6（每专题 2）· D 类 4（每专题 1）· "
            "E 类不给学分。学分只说明课程分量，不参与条数与覆盖率。",
            "",
        ]
        for i, s in enumerate(L):
            if s.startswith("三张表的「我方节」"):
                L[i:i] = add
                break
        else:
            L.extend(add)
    return "\n".join(L)


def md_section(d):
    t = d["totals"]
    L = []
    L.append("\n## ②G9＋③ 段 · G9–G12 ＋ 大学预科（Marble %d 条）\n" % d["band"]["total"])
    L.append("Marble 的 ②G9＋③ 段（14–18 岁，G9–G12 ＋ 大学预科）单列一带，不与上面 514 条合并，"
             "也不参与 1.22 那类换算率。四态里「学前有」换成 **G7–G9 已编**"
             "（Marble 9 年级＝我方初三，七–九年级已编、五册不复编）。\n")
    L.append("| 域 | 它（条） | 我（节） | 我（条） | 有 | 形有 | G7–G9 已编 | 无 |")
    L.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for dom in d["domains"]:
        c = dom["counts"]
        L.append("| %s（%s） | %d | %d | %d | %d | %d | %d | %d |"
                 % (dom["cn"], dom["name"], dom["total"], dom["mine_sections"],
                    dom["mine_goals"], c["has"], c["form"], c["junior"], c["none"]))
    L.append("| **合计** | %d | %d | %d | %d | %d | %d | %d |"
             % (d["band"]["total"], d["mine"]["sections"], d["mine"]["goals"],
                t["has"], t["form"], t["junior"], t["none"]))
    cd = d.get("crossdomains") or {}
    if cd.get("rows"):
        L.append("\n### 六个零条目域：②G9＋③ 段 0 条，内容收在别的域（D-762）\n")
        L.append(cd["note"] + "\n")
        L.append("| 域 | 上游止于 | 高中形态 | 收在 | 课标码族 | 点名条目 |")
        L.append("| --- | ---: | ---: | --- | --- | --- |")
        for r in cd["rows"]:
            L.append("| %s（%s） | %d 岁 | %d 条 | %s | %s | %s |"
                     % (r["cn"], r["domain"], r["upstream_end"], r["n"],
                        " · ".join("%s %d" % (x["cn"], x["n"]) for x in r["hosts"]),
                        r["codes"], "、".join(r["items"])))
        L.append("")
    by_sub = []
    for r in d["rows"]:
        for x in by_sub:
            if x["cn"] == r["sub"]:
                x["rows"].append(r)
                break
        else:
            by_sub.append({"cn": r["sub"], "rows": [r]})
    order = [x["cn"] for x in by_sub]
    if by_sub:
        L.append("\n### 按子分支：这 %d 条落在哪（D-763）\n" % len(d["rows"]))
        L.append("有条目的按我方节归位（math_taxonomy 的 hs_sections），没有节的按概念族显式点名；"
                 "数论那格 Marble 侧本来就没有条目。\n")
        L.append("| 子分支 | 条数 | 有 | 形有 | G7–G9 已编 | 无 | 只挂大学预科锚 |")
        L.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for x in sorted(by_sub, key=lambda x: -len(x["rows"])):
            c2 = {k: sum(1 for r in x["rows"] if r["state"] == k) for k in STATE_ORDER}
            L.append("| %s | %d | %d | %d | %d | %d | %d |"
                     % (x["cn"], len(x["rows"]), c2["has"], c2["form"], c2["junior"], c2["none"],
                        sum(1 for r in x["rows"] if r["track"] == "pre")))
        L.append("")
    nk = nokb_codes()
    L.append("\n「课标全无」灰标 %d 条：必修、选必之外逐条对过选修 A–E 的 151 条，仍无单元认领"
             "（账本 `data/derived/cn_hs_elective_map.json` verdict=no）。这几条的「无」是"
             "**课标都没这块要求**，不是教材漏编。\n" % len(nk))
    L.append("\n判定来源：**判域点名**（`marble_map_hs.json` 某节 why 点到它）与 "
             "**人工对位**（判域未点到、按教材实况补判）。逐条判定表 "
             "`data/derived/marble_coverage_hs.json`，生成脚本 `scripts/marble_hs_view.py`。\n")
    return "\n".join(L)


if __name__ == "__main__":
    d = write_json()
    print("②G9＋③ 段 %d 条 → %s" % (len(d["rows"]), OUT))
    print("四态：", d["totals"])
    for dom in d["domains"]:
        print("  %-28s 它 %2d | 我 %2d 节 %3d 条 | 有 %2d 形有 %2d 初中 %2d 无 %2d"
              % (dom["cn"], dom["total"], dom["mine_sections"], dom["mine_goals"],
                 dom["counts"]["has"], dom["counts"]["form"],
                 dom["counts"]["junior"], dom["counts"]["none"]))
