# -*- coding: utf-8 -*-
"""把 18 册数学的单元名抽出来，按关键词初判 Marble 域，列出未判清单。"""
import json, os, glob, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "data", "sections", "math-*.json"))
               if not p.endswith(".crops.json")
               and os.path.exists(os.path.join(ROOT, "data", "derived", "math", os.path.basename(p)[:-5], "units.json")))

RULES = [
    ("SKIP", r"总复习|复习与关联|整理和复习|^复习$"),
    ("Probability", r"可能性|概率|随机|抽样分布"),
    ("Data & Statistics", r"统计|数据|平均数|中位数|众数|条形|折线|扇形|频数|回归|方差|相关|分类与整理"),
    ("Ratio & Proportion", r"比|比例|百分数|折扣|利率|税率|增长率|成数"),
    ("Fractions", r"分数|小数|倒数|约分|通分"),
    ("Addition & Subtraction", r"加法|减法|加减"),
    ("Multiplication & Division", r"乘法|除法|乘除|乘一位数|乘两位数|乘数|因数|倍数|运算定律|运算律|四则运算|混合运算|口算|笔算|简便运算"),
    ("Number Representation & Place Value", r"数的认识|数的顺序|数一数|比大小|近似数|大数|亿有多大|负数|正负|有理数|实数|数轴|绝对值|整数|计数|万以内|亿以内|认识数|数的读写|数的组成|十进制|11～20"),
    ("Algebra", r"方程|等式|字母表示|式与方程|代数|不等式|集合|函数|数列|导数|积分|复数|指数|对数|三角|向量|矩阵|推理|整式|因式分解|分式|二次根式|根式|一元|二元|不等式组"),
    ("Measurement", r"长度|质量|时间|容量|货币|人民币|面积|体积|容积|周长|单位|测量|吨|千克|克|米|厘米|毫米|千米|公顷|平方|立方|角|度|钟|日历|年月日"),
    ("Geometry", r"图形|几何|三角形|四边形|平行|垂直|圆|长方体|正方体|圆柱|圆锥|相似|全等|勾股|对称|平移|旋转|视图|观察|位置|方向|坐标|解析|立体|棱|锥|球|射线|直线|线段|梯形|菱形|多边形的面积|长方形|正方形|运动现象|相交线"),
    ("Mathematical Thinking", r"数学广角|搭配|推理|优化|找规律|策略|思考|综合与实践|数学游戏|探索|有趣|神奇|营养午餐|通知最快"),
]


def judge(name):
    """返回 (主域, 全部命中域)。主域＝规则表里先命中的那个；一章跨域时 domains 记全。"""
    hits = [dom for dom, pat in RULES if re.search(pat, name)]
    if not hits:
        return None, []
    return hits[0], hits


def sec_count(book, unit_name):
    """该单元下的节数与节号（节数据在 data/sections/<book>.json；chapter 名包含单元名即算命中）。"""
    p = os.path.join(ROOT, "data", "sections", book + ".json")
    if not os.path.exists(p) or not unit_name:
        return 0, []
    s = json.load(open(p, encoding="utf-8"))
    secs = s.get("sections") or []
    hit = [x for x in secs if unit_name in (x.get("chapter") or "")]
    return len(hit), [x.get("no") for x in hit]


def main():
    rows = []
    for b in BOOKS:
        p = os.path.join(ROOT, "data", "derived", "math", b, "units.json")
        u = json.load(open(p, encoding="utf-8"))
        grade = int(re.search(r"g(\d+)", b).group(1))
        sem = "b" if re.search(r"g\d+b", b) else "a"
        for x in u.get("units") or []:
            if x.get("kind") not in (None, "unit", "chapter"):
                continue
            n, nos = sec_count(b, x.get("name"))
            dom, hits = judge(x.get("name") or "")
            rows.append({"book": b, "grade": grade, "sem": sem, "unit_id": x.get("unit_id"),
                         "name": x.get("name"), "page": x.get("page"),
                         "domain": dom, "domains": hits,
                         "n_sec": n, "sec_nos": nos})
    print("单元总数", len(rows))
    print("已判", sum(1 for r in rows if r["domain"] and r["domain"] != "SKIP"),
          "总复习", sum(1 for r in rows if r["domain"] == "SKIP"),
          "未判", sum(1 for r in rows if not r["domain"]))
    print("\n未判清单：")
    for r in rows:
        if not r["domain"]:
            print("  %-10s %s" % (r["book"], r["name"]))
    print("\n域分布：")
    for k, v in collections.Counter(r["domain"] for r in rows).most_common():
        print("  %-6s %s" % (k, v))
    json.dump(rows, open(os.path.join(ROOT, "data", "derived", "math", "unit_domain_raw.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
