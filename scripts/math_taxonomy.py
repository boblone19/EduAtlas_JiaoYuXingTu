# -*- coding: utf-8 -*-
"""数学分类树（D-724）：三大块 → 分支 → 子分支。

Marble 原表（topics.json）只有 12 个平级 domain，人教只有 23 个主题，缺的是上面两级。
这一层由本项目按数学学科体系补：块（基础与逻辑 / 纯数学 / 应用与交叉）→ 分支（代数学 /
几何学与拓扑学 / 分析学 / 离散数学 …）→ 子分支（算术 / 数论 / 初等代数 / 欧几里得几何 /
解析几何 / 概率论 / 数理统计 / 数学思维与推理 …）。

子分支是「有内容」的那一层：挂 Marble 域（它那侧条数由此来）与人教主题（我这侧条数由此来）。
本学段（K-12，人教 18 册）没有内容的分支只写名字、进 `empty`，页面上压成一行结构位小字，
不占行、不出条数——它证明这棵树是完整的，而不是「只画有数的部分」。

三条口径：
  ① 12 个 Marble 域一个不删、一个不重复，全部落在某个子分支下；
  ② 23 个人教主题一个不删，全部落在某个子分支下；
  ③ `empty` 里的分支不参与任何合计。
"""

# 子分支：cn 中文名 / en 英文名 / marble 挂的 Marble 域 / themes 挂的人教主题 / note 页面上的一句话
# fill=True 表示「它没有对口域，这一格是补的」
BLOCKS = [
    {
        "no": "一",
        "cn": "数学基础与逻辑",
        "en": "Foundations & Logic",
        "subs": [
            {"cn": "数学思维与推理", "en": "Mathematical Reasoning",
             "marble": ["Mathematical Thinking"],
             "themes": ["运算与数量关系"],
             "note": "它这一格是过程性的（写过程、选策略、找规律）；我们这 23 条里 21 条是"
                     "运算律、四则混合运算与数量关系——严格说属算术，见下方补位说明。"},
        ],
        "empty": ["数理逻辑", "集合论", "范畴论"],
    },
    {
        "no": "二",
        "cn": "纯数学",
        "en": "Pure Mathematics",
        "branches": [
            {"cn": "代数学", "en": "Algebra",
             "subs": [
                 {"cn": "算术", "en": "Arithmetic",
                  "marble": ["Counting & Cardinality", "Number Representation & Place Value",
                             "Addition & Subtraction", "Multiplication & Division",
                             "Fractions", "Ratio & Proportion"],
                  "themes": ["数的认识", "加减法", "乘除法", "分数", "小数", "比和比例", "百分数"],
                  "note": "按你的口径，分数、小数、比与比例都并进算术：算术 = 数、四则、分数小数、比。"},
                 {"cn": "数论", "en": "Number Theory", "fill": True,
                  "marble": [], "themes": ["因数与倍数"],
                  "note": "教材「因数与倍数」（质数合数、公因数公倍数）在它那侧没有单列的域，"
                          "它的相近条目散在乘除 49 条里（factors / multiples / squares and cubes）。"},
                 {"cn": "初等代数", "en": "Elementary Algebra",
                  "marble": ["Algebra"], "themes": ["式与方程"],
                  "note": "它 31 条集中在 11–16 岁；教材从七上整式、一元一次方程贯到九上二次函数。"},
             ],
             "empty": ["线性代数", "抽象代数"]},
            {"cn": "几何学与拓扑学", "en": "Geometry & Topology",
             "subs": [
                 {"cn": "欧几里得几何", "en": "Euclidean Geometry",
                  "marble": ["Geometry", "Measurement"],
                  "themes": ["平面图形", "立体图形", "线与角", "观察物体", "图形的运动", "圆",
                             "常见的量", "周长", "面积", "体积与容积"],
                  "note": "测量并入欧几里得几何的度量部分（周长、面积、体积、单位换算）。"},
                 {"cn": "解析几何", "en": "Analytic Geometry", "fill": True,
                  "marble": [], "themes": ["位置与方向"],
                  "note": "教材「位置与方向」（数对、方向与距离、平面直角坐标系）是坐标思想，"
                          "属解析几何的入口；它那侧没有单列的域，相近条目在几何 74 条里。"},
             ],
             "empty": ["微分几何", "代数几何", "拓扑学"]},
            {"cn": "分析学", "en": "Analysis",
             "subs": [],
             "empty": ["微积分", "实分析与复分析", "微分方程", "泛函分析", "调和分析"]},
            {"cn": "离散数学", "en": "Discrete Mathematics",
             "subs": [],
             "empty": ["组合数学", "图论"]},
        ],
    },
    {
        "no": "三",
        "cn": "应用数学与交叉学科",
        "en": "Applied & Interdisciplinary",
        "subs": [
            {"cn": "概率论", "en": "Probability Theory",
             "marble": ["Probability"], "themes": ["可能性"],
             "note": "教材只有「可能性」一小块（2 条），它 14 条。"},
            {"cn": "数理统计", "en": "Mathematical Statistics",
             "marble": ["Data & Statistics"], "themes": ["统计"],
             "note": "它把数据与统计合成一格；教材的统计是逐册铺的（条形图、折线图、平均数、扇形图）。"},
        ],
        "empty": ["运筹学与最优化", "计算数学与数值分析", "博弈论",
                  "信息论与密码学", "金融数学与精算学"],
    },
]


def iter_subs():
    """遍历所有子分支（有内容的那些）。"""
    for b in BLOCKS:
        for s in b.get("subs", []):
            yield b, None, s
        for br in b.get("branches", []):
            for s in br.get("subs", []):
                yield b, br, s


def collect_marbles():
    out = []
    for _, _, s in iter_subs():
        out.extend(s.get("marble", []))
    return out


def collect_themes():
    out = []
    for _, _, s in iter_subs():
        out.extend(s.get("themes", []))
    return out
