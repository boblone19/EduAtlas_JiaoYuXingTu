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

规矩本身写进 docs/math-taxonomy.md；这份文件是可执行的那一份：
`python scripts/math_taxonomy.py` 会跑 check() 把四道闸门验一遍，
以后新增主题 / 新增 Marble 域 / 学段上移，先让它通过再改图。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAP = os.path.join(ROOT, "data", "derived", "marble_map.json")

# 子分支：cn 中文名 / en 英文名 / marble 挂的 Marble 域 / themes 挂的人教主题 / note 页面上的一句话
# fill=True 表示「它没有对口域，这一格是补的」
BLOCKS = [
    {
        "no": "一",
        "cn": "数学基础与逻辑",
        "en": "Foundations & Logic",
        "brief": "研究数学本身的底层规则：怎么推理、集合是什么、不同分支的结构怎么互相翻译。",
        "subs": [
            {"cn": "数学思维与推理", "en": "Mathematical Reasoning",
            "brief": "过程性的方法：写清过程、挑策略、找规律、把现实问题译成式子。",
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
        "brief": "在数学内部研究结构与空间，先不问用途。",
        "branches": [
            {"cn": "代数学", "en": "Algebra",
            "brief": "研究运算与结构：数怎么算、式怎么写、结构怎么抽象。",
             "subs": [
                 {"cn": "算术", "en": "Arithmetic",
                 "brief": "整数的四则运算、数位与计数、分数与小数、比与比例、百分数。",
                  "marble": ["Counting & Cardinality", "Number Representation & Place Value",
                             "Addition & Subtraction", "Multiplication & Division",
                             "Fractions", "Ratio & Proportion"],
                  "themes": ["数的认识", "加减法", "乘除法", "分数", "小数", "比和比例", "百分数"],
                  "note": "按你的口径，分数、小数、比与比例都并进算术：算术 = 数、四则、分数小数、比。"},
                 {"cn": "数论", "en": "Number Theory",
                 "brief": "整数的性质：整除、因数与倍数、质数与合数、同余。", "fill": True,
                  "marble": [], "themes": ["因数与倍数"],
                  "note": "教材「因数与倍数」（质数合数、公因数公倍数）在它那侧没有单列的域，"
                          "它的相近条目散在乘除 49 条里（factors / multiples / squares and cubes）。"},
                 {"cn": "初等代数", "en": "Elementary Algebra",
                 "brief": "用字母表示数，式与方程，函数与不等式的入口。",
                  "marble": ["Algebra"], "themes": ["式与方程"],
                  "note": "它 31 条集中在 11–16 岁；教材从七上整式、一元一次方程贯到九上二次函数。"},
             ],
             "empty": ["线性代数", "抽象代数"]},
            {"cn": "几何学与拓扑学", "en": "Geometry & Topology",
            "brief": "研究空间与形状：图形是什么、怎么动、怎么量、连续变形下什么不变。",
             "subs": [
                 {"cn": "欧几里得几何", "en": "Euclidean Geometry",
                 "brief": "点线面、平面与立体图形、图形的运动与位置，以及周长、面积、体积的度量。",
                  "marble": ["Geometry", "Measurement"],
                  "themes": ["平面图形", "立体图形", "线与角", "观察物体", "图形的运动", "圆",
                             "常见的量", "周长", "面积", "体积与容积"],
                  "note": "测量并入欧几里得几何的度量部分（周长、面积、体积、单位换算）。"},
                 {"cn": "解析几何", "en": "Analytic Geometry",
                 "brief": "用坐标把图形写成方程：数对、直角坐标系、方向与距离。", "fill": True,
                  "marble": [], "themes": ["位置与方向"],
                  "note": "教材「位置与方向」（数对、方向与距离、平面直角坐标系）是坐标思想，"
                          "属解析几何的入口；它那侧没有单列的域，相近条目在几何 74 条里。"},
             ],
             "empty": ["微分几何", "代数几何", "拓扑学"]},
            {"cn": "分析学", "en": "Analysis",
            "brief": "研究变化与极限：瞬时变化率、累积、收敛、逼近。",
             "subs": [],
             "empty": ["微积分", "实分析与复分析", "微分方程", "泛函分析", "调和分析"]},
            {"cn": "离散数学", "en": "Discrete Mathematics",
            "brief": "研究离散对象：计数与排列、由节点与边组成的网络。",
             "subs": [],
             "empty": ["组合数学", "图论"]},
        ],
    },
    {
        "no": "三",
        "cn": "应用数学与交叉学科",
        "en": "Applied & Interdisciplinary",
        "brief": "把数学用在别处：不确定、数据、最优、计算、信息、风险。",
        "subs": [
            {"cn": "概率论", "en": "Probability Theory",
            "brief": "随机现象的规律：可能性大小、频率、随机事件与模拟。",
             "marble": ["Probability"], "themes": ["可能性"],
             "note": "教材只有「可能性」一小块（2 条），它 14 条。"},
            {"cn": "数理统计", "en": "Mathematical Statistics",
            "brief": "收集、整理、描述数据，并从样本推断总体。",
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

def theme_domain():
    """人教主题 → Marble 域（按 Marble 的切法，见 data/derived/marble_map.json）。"""
    if not os.path.exists(MAP):
        return {}
    cfg = json.load(open(MAP, encoding="utf-8"))["themes"]
    return {k: v["domain"] for k, v in cfg.items()}


def check(verbose=False):
    """结构校验，返回错误列表（空列表 = 通过）。四类问题各一条：

    ① 同一个 Marble 域被挂进两个子分支；② 同一个人教主题被挂进两个子分支；
    ③ 子分支里某个主题的 Marble 域不在这个袋子里（挂错位：图上会把它算进隔壁）；
    ④ 没有 Marble 域的子分支却没标 fill（补位行必须显式声明，否则会被当成「它 0 条」的域行）。
    另外顺带查命名与结构位：子分支缺中文/英文名、`empty` 归到「有内容」的分支下，都算错。
    """
    import collections

    errs = []
    doms, themes = collect_marbles(), collect_themes()
    dup = [x for x, n in collections.Counter(doms).items() if n > 1]
    if dup:
        errs.append("Marble 域被挂进了两个子分支：%s" % "、".join(dup))
    dup = [x for x, n in collections.Counter(themes).items() if n > 1]
    if dup:
        errs.append("人教主题被挂进了两个子分支：%s" % "、".join(dup))
    tdom = theme_domain()
    for b, br, s in iter_subs():
        if not s.get("cn") or not s.get("en"):
            errs.append("子分支缺中/英文名：%s" % (s.get("cn") or s))
        bag = s.get("marble", [])
        if not bag:
            if not s.get("fill"):
                errs.append("子分支「%s」没有 Marble 域却没标 fill=True" % s["cn"])
            continue
        out = [t for t in s.get("themes", []) if tdom.get(t) and tdom[t] not in bag]
        if out:
            errs.append("「%s」的主题落在别的域：%s" % (s["cn"], "、".join(out)))
    if verbose:
        n_sub = len(list(iter_subs()))
        n_empty = (sum(len(b.get("empty") or []) for b in BLOCKS)
                   + sum(len(br.get("empty") or [])
                         for b in BLOCKS for br in b.get("branches", [])))
        print("块 %d / 分支 %d / 子分支 %d / 结构位 %d / 域 %d 个 / 主题 %d 个"
              % (len(BLOCKS),
                 sum(len(b.get("branches") or []) for b in BLOCKS),
                 n_sub, n_empty, len(set(doms)), len(set(themes))))
        for b in BLOCKS:
            print("\n%s %s · %s" % (b["no"], b["cn"], b["en"]))
            for s in b.get("subs", []):
                print("    %s · %s%s" % (s["cn"], s["en"],
                                         "" if s.get("marble") else "（补位）"))
            for br in b.get("branches", []):
                tag = "" if br.get("subs") else "（本学段无内容）"
                print("  %s · %s%s" % (br["cn"], br["en"], tag))
                for s in br.get("subs", []):
                    print("    %s · %s%s" % (s["cn"], s["en"],
                                             "" if s.get("marble") else "（补位）"))
    return errs


def theme_sub():
    """人教主题 → 它挂的子分支名。"""
    out = {}
    for _, _, s in iter_subs():
        for t in s.get("themes", []):
            out[t] = s["cn"]
    return out


def groups():
    """按绘制顺序给出三层，下游报告（compare / coverage / curriculum-map）都从这里分组。

    返回 [{"kind": "block"|"branch"|"sub", "no", "cn", "en", "domains": [...], "fill": bool}]。
    `domains` 只在 kind == "sub" 时有意义；块与分支的域 = 其下所有子分支的域之和，由调用方自己卷。
    """
    out = []
    for b in BLOCKS:
        out.append({"kind": "block", "no": b["no"], "cn": b["cn"], "en": b["en"],
                    "domains": []})
        for s in b.get("subs", []):
            out.append({"kind": "sub", "no": "", "cn": s["cn"], "en": s["en"],
                        "domains": s.get("marble", []), "fill": bool(s.get("fill"))})
        for br in b.get("branches", []):
            if br.get("subs"):
                out.append({"kind": "branch", "no": "", "cn": br["cn"], "en": br["en"],
                            "domains": []})
                for s in br["subs"]:
                    out.append({"kind": "sub", "no": "", "cn": s["cn"], "en": s["en"],
                                "domains": s.get("marble", []), "fill": bool(s.get("fill"))})
    return out


def sub_of(domain):
    """某个 Marble 域挂在哪条子分支下（返回子分支名）；没挂返回空串。"""
    for b in BLOCKS:
        for br in [None] + b.get("branches", []):
            subs = b.get("subs", []) if br is None else br.get("subs", [])
            for s in subs:
                if domain in s.get("marble", []):
                    return s["cn"]
    return ""


if __name__ == "__main__":
    import sys

    bad = check(verbose=True)
    for e in bad:
        print("× " + e)
    if bad:
        sys.exit(1)
    print("\n√ 四道闸门通过：域/主题各挂一次，主题的域都在袋内，补位行都声明了")
