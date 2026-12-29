# -*- coding: utf-8 -*-
"""人教 A 版高中数学（5 册 113 节 214 条目标）→ Marble 上游 6 个域的判域表。

为什么按「节」判而不按「章」判：
  · 必修一第四章一章跨两域——4.1（n 次方根、分数指数幂）对得上 Marble 的
    Number Representation & Place Value（Rational Exponents and Radicals），
    4.2 起的指数函数/对数函数/零点与二分法属 Algebra；
  · 选必三三章正好三域——计数原理与随机变量都对 Probability（Permutation and
    Combinations、Random Variables and Expected Value 都在 Probability 名下），
    成对数据对 Data & Statistics；
  · 选必二第四章里 4.4 数学归纳法对 Mathematical Thinking（Marble 高中该域只有
    Mathematical Induction 一条），前五节属 Algebra。
域只能取 Marble 上游这 6 个（高中 104 条复用上游 12 域里的 6 个），不新造域：
新造域就没有对照对象，换算率也没法算。

输出：data/derived/marble_map_hs.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived"

ALG = "Algebra"
GEO = "Geometry"
PRO = "Probability"
NUM = "Number Representation & Place Value"
STA = "Data & Statistics"
MTH = "Mathematical Thinking"

BOOKS = ["math-a-g1a", "math-a-g1b", "math-a-g2a", "math-a-g2b", "math-a-g2c"]

# 节号 → (域, 一句依据)。依据写的是「Marble 那边哪条主题把它放在这个域」。
RULES = {
    # 必修一
    "1.1": (MTH, "集合：上游无对应主题，属数学的语言与推理（Marble 该域高中仅数学归纳法）"),
    "1.2": (MTH, "子集与包含关系：同上，集合语言"),
    "1.3": (MTH, "交并补运算：同上，集合语言"),
    "1.4": (MTH, "充分条件与必要条件：逻辑推理，对 Solving Equations as Reasoning 的推理侧"),
    "1.5": (MTH, "全称量词与存在量词：逻辑，同上"),
    "2.1": (ALG, "不等式性质：对 Inequalities in Two Variables / Solving Equations as Reasoning"),
    "2.2": (ALG, "基本不等式：代数变形与最值，属 Algebra"),
    "2.3": (ALG, "一元二次不等式：对 Quadratic Functions in Vertex Form、Zeros 与因式定理"),
    "3.1": (ALG, "函数概念与表示：对 Function Definition and Notation"),
    "3.2": (ALG, "函数性质（单调/最值/奇偶）：对 Key Features, Domain and Average Rate of Change"),
    "3.3": (ALG, "幂函数：对 Polynomial and Piecewise Function Graphs"),
    "3.4": (ALG, "函数模型应用：对 Creating Equations from Context"),
    "4.1": (NUM, "n 次方根与分数指数幂：对 Rational Exponents and Radicals（Marble 在 Number 域）"),
    "4.2": (ALG, "指数函数：对 Exponential Growth and Decay Models"),
    "4.3": (ALG, "对数运算：对 Logarithms as Inverses of Exponentials"),
    "4.4": (ALG, "对数函数：对 Graphing Exponential and Logarithmic Functions"),
    "4.5": (ALG, "函数的应用与二分法：对 Solving Equations Graphically"),
    "5.1": (GEO, "任意角与弧度制：对 Radians and the Unit Circle / Arc Length and Sector Area（Marble 在 Geometry）"),
    "5.2": (GEO, "三角函数定义：对 Defining Trigonometric Ratios"),
    "5.3": (GEO, "诱导公式：三角恒等变形，Marble 的 Trigonometric Identities 在 Geometry"),
    "5.4": (GEO, "三角图象与性质：对 Modelling Periodic Phenomena"),
    "5.5": (GEO, "三角恒等变换：对 Trigonometric Identities"),
    "5.6": (GEO, "y=Asin(ωx+φ)：对 Modelling Periodic Phenomena 的参数"),
    "5.7": (GEO, "三角函数应用：同上，周期现象建模"),
    # 必修二
    "6.1": (GEO, "平面向量概念：对 Vectors: Representation and Operations"),
    "6.2": (GEO, "向量运算与数量积：对 The Dot Product, Projection and Angle"),
    "6.3": (GEO, "基本定理与坐标表示：对 Bases and Coordinates for Plane Vectors"),
    "6.4": (GEO, "向量应用与正余弦定理：对 Laws of Sines and Cosines / Solving Right Triangles"),
    "7.1": (NUM, "复数概念与复平面：对 The Complex Plane and Modulus（Number 域）"),
    "7.2": (NUM, "复数四则运算：对 Arithmetic with Complex Numbers"),
    "7.3": (NUM, "复数三角表示：复数运算的极坐标写法，仍归 Number（Marble 的 Polar Coordinates 是曲线，不是复数）"),
    "8.1": (GEO, "基本立体图形：对 Cross-Sections and Solids of Revolution 一类空间图形"),
    "8.2": (GEO, "直观图（斜二测）：空间图形的表示"),
    "8.3": (GEO, "表面积与体积：对 Reasoning about Area and Volume Formulas"),
    "8.4": (GEO, "点线面位置关系：对 Precise Geometric Definitions"),
    "8.5": (GEO, "平行关系：对 Proving Theorems about Lines, Angles and Triangles"),
    "8.6.1": (GEO, "线线垂直与异面直线所成角：同上"),
    "8.6.2": (GEO, "线面垂直、线面角与点面距：同上"),
    "8.6.3": (GEO, "二面角与面面垂直：同上"),
    "9.1.1": (STA, "简单随机抽样：对 Statistics as a Process of Inference 的抽样环节"),
    "9.1.2": (STA, "分层随机抽样：同上"),
    "9.1.3": (STA, "获取数据的途径：同上，数据来源"),
    "9.2.1a": (STA, "频率分布直方图：对 Distributions, Centre, Spread and Standard Deviation"),
    "9.2.1b": (STA, "统计图的选择：同上"),
    "9.2.2": (STA, "百分位数：对 Distributions… 的分位数"),
    "9.2.3": (STA, "集中趋势：同上，centre"),
    "9.2.4": (STA, "离散程度：同上，spread 与标准差"),
    "10.1.1": (PRO, "样本空间与随机事件：对 Events as Subsets of a Sample Space"),
    "10.1.2": (PRO, "事件的关系和运算：对 The Addition and Multiplication Rules 的集合侧"),
    "10.1.3": (PRO, "古典概型：概率的度量"),
    "10.1.4": (PRO, "概率的基本性质：对 The Addition and Multiplication Rules"),
    "10.2": (PRO, "事件的独立性：对 Conditional Probability and Independence"),
    "10.3": (PRO, "频率与概率：用频率估计概率"),
    # 选必一
    "1.1.1": (GEO, "空间向量及线性运算：对 Space Vectors / Vectors in Space"),
    "1.1.2": (GEO, "空间向量数量积：对 The Dot Product…"),
    "1.2": (GEO, "空间向量基本定理：对 Bases and Coordinates for Plane Vectors 的空间版"),
    "1.3.1": (GEO, "空间直角坐标系：对 Coordinates in Space"),
    "1.3.2": (GEO, "空间向量坐标运算：同上"),
    "1.4.1": (GEO, "用向量证位置关系：对 Space Vectors Applied to Solids"),
    "1.4.2": (GEO, "用向量求距离与夹角：同上"),
    "2.1.1": (GEO, "倾斜角与斜率：对 Lines and Their Equations"),
    "2.1.2": (GEO, "平行与垂直的判定：同上"),
    "2.2.1": (GEO, "点斜式与斜截式：同上"),
    "2.2.2": (GEO, "两点式：同上"),
    "2.2.3": (GEO, "一般式：同上"),
    "2.3.1": (GEO, "两直线交点：对 Coordinate Proof and Segment Partitioning"),
    "2.3.2": (GEO, "两点间距离：同上"),
    "2.3.3": (GEO, "点到直线距离：同上"),
    "2.3.4": (GEO, "平行线间距离：同上"),
    "2.4.1": (GEO, "圆的标准方程：对 The Equation of a Circle"),
    "2.4.2": (GEO, "圆的一般方程：同上"),
    "2.5.1": (GEO, "直线与圆的位置关系：对 Inscribed, Circumscribed and Tangent Circles"),
    "2.5.2": (GEO, "圆与圆的位置关系：同上"),
    "3.1.1": (GEO, "椭圆定义与标准方程：对 A Parabola as a Locus 的轨迹视角、Ellipses and Hyperbolas"),
    "3.1.2": (GEO, "椭圆的几何性质：对 Ellipses and Hyperbolas"),
    "3.2.1": (GEO, "双曲线标准方程：同上"),
    "3.2.2": (GEO, "双曲线的几何性质与渐近线：同上"),
    "3.3.1": (GEO, "抛物线定义与方程：对 A Parabola as a Locus"),
    "3.3.2": (GEO, "抛物线的几何性质：同上"),
    # 选必二
    "4.1": (ALG, "数列概念与通项：对 Sequences as Functions"),
    "4.2.1": (ALG, "等差数列概念：对 Arithmetic Sequences"),
    "4.2.2": (ALG, "等差数列前 n 项和：同上"),
    "4.3.1": (ALG, "等比数列概念：对 Summing Geometric Series 的数列侧"),
    "4.3.2": (ALG, "等比数列前 n 项和：对 Summing Geometric Series"),
    "4.4": (MTH, "数学归纳法：对 Mathematical Induction（Marble 高中该域唯一一条）"),
    "5.1.1": (ALG, "变化率问题：对 Constant Rate of Change 与 The Derivative as an Instantaneous Rate"),
    "5.1.2": (ALG, "导数概念与几何意义：对 The Derivative as an Instantaneous Rate"),
    "5.2.1": (ALG, "基本初等函数导数：对 Differentiation Rules"),
    "5.2.2": (ALG, "导数四则运算：同上"),
    "5.2.3": (ALG, "复合函数求导：同上"),
    "5.3.1": (ALG, "用导数研究单调性：对 Derivatives and the Shape of a Graph"),
    "5.3.2": (ALG, "极值与最值：同上"),
    # 选必三
    "6.1": (PRO, "两个计数原理：对 Permutations and Combinations（Marble 在 Probability 域）"),
    "6.2.1": (PRO, "排列：同上"),
    "6.2.2": (PRO, "排列数：同上"),
    "6.2.3": (PRO, "组合：同上"),
    "6.2.4": (PRO, "组合数：同上"),
    "6.3.1": (PRO, "二项式定理：计数工具，Marble 无独立主题，挂 Probability 的计数"),
    "6.3.2": (PRO, "二项式系数性质：同上"),
    "7.1": (PRO, "条件概率：对 Conditional Probability and Independence"),
    "7.1.2": (PRO, "全概率公式：同上，先验/后验"),
    "7.2": (PRO, "离散型随机变量与分布列：对 Random Variables and Expected Value"),
    "7.3.1": (PRO, "均值：同上，expected value"),
    "7.3.2": (PRO, "方差：同上，variances"),
    "7.4.1": (PRO, "二项分布：随机变量的分布族"),
    "7.4.2": (PRO, "超几何分布：同上"),
    "7.5": (PRO, "正态分布：对 The Normal Distribution"),
    "8.1.1": (STA, "相关关系与散点图：对 Scatter Plots and Fitting Functions"),
    "8.1.2": (STA, "样本相关系数：对 Interpreting Linear Models"),
    "8.2.1": (STA, "一元线性回归模型：同上"),
    "8.2.2": (STA, "最小二乘估计与残差：对 Scatter Plots and Fitting Functions"),
    "8.3.1": (STA, "分类变量与列联表：对 Two-Way Frequency Tables"),
    "8.3.2": (STA, "独立性检验：对 Estimating from Samples and Comparing Treatments"),
}


# 五册的节号有同名（必修一 4.1 与选必二 4.1；必修二 6.1/7.1/7.2 与选必三同名），
# 上面那张表是「节号 → 域」的平表，后写的会盖掉先写的，所以同名节必须在册内指定。
# 以后再加册/改节号，先跑一遍，脚本会打印每册判到的节数，同名节数对不上就是这里漏了。
OVERRIDE = {
    "math-a-g1a": {"4.1": (NUM, "n 次方根与分数指数幂：对 Rational Exponents and Radicals（Number 域）")},
    "math-a-g1b": {"6.1": (GEO, "平面向量概念：对 Vectors: Representation and Operations"),
                   "7.1": (NUM, "复数概念与复平面：对 The Complex Plane and Modulus（Number 域）"),
                   "7.2": (NUM, "复数四则运算：对 Arithmetic with Complex Numbers")},
}


def rule_for(book: str, no: str):
    ov = OVERRIDE.get(book, {}).get(no)
    if ov:
        return ov
    return RULES.get(no, (None, "未判"))


def main() -> None:
    books = {}
    total = {"sections": 0, "goals": 0}
    bydom = {}
    unknown = []
    for b in BOOKS:
        idx = json.loads((DER / "math" / b / "knowledge_index.json").read_text(encoding="utf-8"))
        out = {"title": idx["title"], "units": []}
        for u in idx["units"]:
            secs = []
            for p in u["points"][1:]:
                no = p["label"].split(" ")[0].rstrip("*")  # 7.3* 是选学节，判域与 7.3 同口径
                dom, why = rule_for(b, no)
                if dom is None:
                    unknown.append(no)
                secs.append({"key": "%s:%s" % (b.replace("math-a-", ""), no),
                             "no": no, "title": p.get("title", ""), "page": p["page"],
                             "domain": dom, "why": why,
                             "goals": len(p.get("goals") or [])})
                total["sections"] += 1
                total["goals"] += len(p.get("goals") or [])
                if dom:
                    d = bydom.setdefault(dom, {"sections": 0, "goals": 0})
                    d["sections"] += 1
                    d["goals"] += len(p.get("goals") or [])
            out["units"].append({"unit_id": u["unit_id"], "name": u["name"],
                                 "goals": len(u["goals"]), "sections": secs})
        books[b] = out

    doc = {
        "stage": "hs",
        "source": "人教 A 版 2019 五册 · 节页 h1/节页目标（data/derived/math/*/knowledge_index.json）",
        "domains": [ALG, GEO, PRO, NUM, STA, MTH],
        "rule": "按节判域：一章跨域时必须拆节（必修一 4.1 与 4.2 起、选必二 4.1–4.3.2 与 4.4）",
        "books": books,
        "stats": {"books": len(BOOKS), **total,
                  "by_domain": {k: v for k, v in sorted(bydom.items(), key=lambda kv: -kv[1]["sections"])}},
    }
    (DER / "marble_map_hs.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8", newline="\n")
    print("marble_map_hs：%d 册 %d 节 %d 条目标" % (len(BOOKS), total["sections"], total["goals"]))
    for k, v in doc["stats"]["by_domain"].items():
        print("   %-34s 节 %3d · 条 %3d" % (k, v["sections"], v["goals"]))
    if unknown:
        raise SystemExit("! 有节没判：%s" % ", ".join(unknown))


if __name__ == "__main__":
    main()
