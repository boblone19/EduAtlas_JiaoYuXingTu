# -*- coding: utf-8 -*-
"""D-779：把 Marble 高中扩展层（169 条 / 14–18 岁）补齐成上游同构的五件套。

上游 data/ 有五份文件（README 与 curriculum-alignment-contract.md）：
  topics.json                 → 我们已有 data/marble_hs/topics_hs.json
  dependencies.json           → 我们已有 data/marble_hs/dependencies_hs.json
  curriculum-standards.json   → 我们已有 standards_precollege(.science).json（2026-12-30 补 3 份）
  curriculum-alignments.json  → 本脚本生成 curriculum_alignments_hs.json（schemaVersion 2）
  clusters.json               → 本脚本生成 clusters_hs.json（域 × 年龄段的中文家长向摘要）
  teaching-research.json      → 本脚本生成 teaching_research_hs.json（169 条教法记录）
  manifest.json               → 本脚本生成 manifest_hs.json（计数 + 逐文件 sha256）

口径：内容为本项目自写，不冒充上游数据，也不虚构文献。teaching_research 的
insight 直接取该主题自带的 evidence 原文，其余字段按域语料 + 主题注入派生；
sources 只列可核锚点（人教节、大纲单元码），verified 一律 false。
"""
import hashlib
import io
import json
import os
import sys
from html import escape as _esc  # noqa: F401  （保持与其它构建脚本风格一致）

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import marble_name_zh as MZ  # noqa: E402

HS = os.path.join(ROOT, "data", "marble_hs")
TOPICS = os.path.join(HS, "topics_hs.json")
COVER = os.path.join(ROOT, "data", "derived", "marble_coverage_hs.json")

OUT_ALIGN = os.path.join(HS, "curriculum_alignments_hs.json")
OUT_CLUST = os.path.join(HS, "clusters_hs.json")
OUT_RESEARCH = os.path.join(HS, "teaching_research_hs.json")
OUT_MANIFEST = os.path.join(HS, "manifest_hs.json")

GRADE_BAND = {14: "G9", 15: "G10", 16: "G11", 17: "G12"}

# slug → (scope 用的 country, region, 人读的课标名)
ALIGN_META = {
    "ccss-math": ("US", None, "CCSS 数学（高中段）"),
    "ap-calculus-ab": ("US", "AP", "AP Calculus AB"),
    "ap-calculus-bc": ("US", "AP", "AP Calculus BC"),
    "ap-precalculus": ("US", "AP", "AP Precalculus"),
    "ap-statistics": ("US", "AP", "AP Statistics（Fall 2026 CED）"),
    "ib-math-aa-hl": ("International", "IB", "IB Math AA HL"),
    "uk-a-level-maths": ("GB", "A-Level", "UK A-Level Mathematics（DfE）"),
    "on-math-g12": ("CA", "Ontario", "Ontario G12 数学"),
}

# ---------------------------------------------------------------- clusters 语料
# 21 个 (域, 起点年龄) 组合各一段中文家长向摘要；内容按该组合实际主题写。
CLUSTERS = {
    ("Algebra", 14): "孩子进入高中代数主干：多项式成为可运算的对象（含余数定理与因式判定），解一元二次方程与二元不等式，"
                     "用函数记号描述变量关系，并能从情境列式、把公式变形。这一段的关键是「式」与「图」互相翻译——"
                     "看到一次式想到直线，看到二次式想到顶点与开口。",
    ("Algebra", 15): "函数的家族扩到指数与对数，数列第一次被当作定义在自然数上的函数；表达式开始在不同形式之间来回变形（恒等式、分式、根式）。"
                     "同时引入极限的直观：用表格与图像估计、用代数化简求值、看无穷远处怎么走——这是后面微积分的入口。",
    ("Algebra", 16): "这一年是微积分的门槛：导数被定义为瞬时变化率，求导法则（幂、积、商、链、隐函数）逐一建立，"
                     "并用切线做线性近似；反向开始出现原函数与定积分，黎曼和被写成求和记号。"
                     "另一条线是线性代数入门：矩阵、行列式与线性方程组，以及把它们当作变换来读。",
    ("Algebra", 17): "第二年微积分：从导数读图象形状（单调、极值、凹凸、拐点），中值定理与最值定理把结论坐实，"
                     "再由微积分基本定理把导数与积分接成一条线；面积、体积、平均值、净变化都成为积分问题。"
                     "最后一段是级数：几何级数与 p 级数、比较/比值/积分判别、交错级数误差界、泰勒展开与收敛半径。",
    ("Geometry", 14): "几何先回到定义与变换：哪些性质是定义性的、哪些是推出来的；刚体变换解释全等，"
                      "相似变换与 AA 判定解释相似。这一段的目标是把「看起来一样」换成「可以证明一样」。",
    ("Geometry", 15): "从证明走向度量：直线、角、三角形与圆的定理要能自己写证明；三角比被定义为直角三角形边比并用于解三角形。"
                      "同时引入向量——先用有向线段理解加减与数乘，再用基底与坐标把它算出来，点积给出投影与夹角。",
    ("Geometry", 16): "二维与三维同时展开：正弦余弦定理、圆内接外切、弧长扇形面积、圆的方程；"
                      "空间中加入坐标系、空间向量、直线与平面的向量方程；曲线开始用参数与极坐标描述。"
                      "三角从「算边角」升级为函数：正弦型函数、周期现象建模、反三角与三角方程。",
    ("Geometry", 17): "圆锥曲线与三角恒等式收束代数与几何；向量值函数把「运动」写进几何——位置、速度、加速度，"
                      "参数曲线与极坐标曲线能求斜率、弧长与面积；三维里用叉积算面积与体积、用法向量写平面并求距离与夹角。",
    ("Probability", 14): "概率从「数结果」开始：把一次试验的所有结果写成一个样本空间，事件就是其中的子集，"
                         "概率就是子集占的比例。这一段不急着套公式，先把「结果是否写全」变成习惯。",
    ("Probability", 15): "在样本空间之上加两条规则：条件概率与独立、加法与乘法法则；同时学计数——"
                         "树形图、乘法原理、排列与组合，用来算「结果有多少个」。规则与计数的分工要清楚：一个管比例，一个管个数。",
    ("Probability", 16): "把随机变量当作「给每个结果赋一个数」，期望就是按概率加权的平均值；"
                         "排列组合在这一年用于把复杂事件拆成可数的情形，而不是继续堆公式。",
    ("Probability", 17): "进入应用与模型：用期望判断收益与「公平」，用正态分布描述大量随机量的集中与离散。"
                          "这一段开始要求说清假设——模型成立的前提不写出来，结论就没有边界。",
    ("Data & Statistics", 14): "先学会描述一批数据：中心（均值/中位数）、离散（极差/标准差）、分布形状，"
                               "以及两个分类变量怎么用双向频数表交叉看。数字之前先看图。",
    ("Data & Statistics", 15): "从描述走向关系：散点图、趋势与拟合，线性模型怎么读斜率与截距、怎么判断拟合是否合适。"
                               "重点是「解释」而不是「算系数」——斜率在这句话里是什么意思。",
    ("Data & Statistics", 16): "统计被当成一条推断链：总体与样本、抽样变异、用样本统计量估计总体参数。"
                               "这一年要把「这个结论能推到谁」说清楚，范围比精度更重要。",
    ("Data & Statistics", 17): "比较与判断：由样本估计并比较两种处理的效果，理解「差异可能来自抽样波动」。"
                               "这一段要求把不确定性写进结论，而不是只报一个差值。",
    ("Mathematical Thinking", 16): "数学归纳法第一次正式登场：先证基础情形，再写清归纳假设与归纳步。"
                                  "强归纳与不等式归纳是同一方法的变体——区别只在「假设到哪一步」。",
    ("Number Representation & Place Value", 14): "数系在这里扩张：有理指数与根式让「幂」不再只对整数成立，"
                                                 "有理数与无理数的运算规则要能分清哪些性质仍然保留。",
    ("Number Representation & Place Value", 15): "量的推理：单位怎么选、换算为什么成立、结果该保留几位。"
                                                 "这一段练的是「带单位的数」而不是纯数字。",
    ("Number Representation & Place Value", 16): "复数进入数系：加减乘除、复平面与模，几何意义与代数运算同时建立。"
                                                 "这一段要让学生接受「平方为负」不是错误而是扩张——一旦接受，前面的运算律基本照旧。",
    ("Number Representation & Place Value", 17): "多项式方程的复数解把「有几个解」与「能不能解出来」分开："
                                                 "代数基本定理保证存在，求根则要看结构与工具。",
}

# ---------------------------------------------------------------- 教法语料（按域）
PED = {
    "Algebra": {
        "practices": ["先在同一坐标系里画两条同类函数的图象，再谈参数改了什么",
                      "把「式」与「图」当作同一个对象的两面：每个结论两边各说一次",
                      "解方程之前先预判解的个数与大致位置，再动笔"],
        "representations": ["符号式、表格与图象三件并置", "把式子读成一句自然语言，再读回去"],
        "misconceptions": ["把「化简」当成「改变值」", "把导数当成平均变化率，不区分瞬时与平均"],
    },
    "Geometry": {
        "practices": ["每个定义先画反例，再画正例",
                      "证明拆成「已知—要证—用到哪条定理」三栏写",
                      "先量后算：用测量估一个数，再用公式校验"],
        "representations": ["动态作图（拖动）与静态图并置", "向量式与坐标式互译"],
        "misconceptions": ["把「看起来相等」当作已经证明", "把相似与全等混用"],
    },
    "Probability": {
        "practices": ["先做小规模模拟或实验，再谈理论概率",
                      "把样本空间写全再算比例",
                      "复杂事件先枚举（树形图、双向表），再套法则"],
        "representations": ["树形图与双向频数表", "实验频率与理论概率对照"],
        "misconceptions": ["把小样本频率当作概率", "把「互斥」与「独立」当成一回事"],
    },
    "Data & Statistics": {
        "practices": ["先问「这些数据怎么来的」，再算统计量",
                      "图形先于数字：先画分布，再报中心与离散",
                      "结论必须带范围：能推到谁、不能推到谁"],
        "representations": ["点图 / 箱线图 / 直方图并列", "回归线与残差图并置"],
        "misconceptions": ["用相关当因果", "把标准差当作「平均误差」"],
    },
    "Number Representation & Place Value": {
        "practices": ["先确定数系边界（是否允许无理数、复数），再动运算",
                      "把运算律与数系扩张放在一起讲：哪些性质保住了，哪些没了",
                      "用近似值反查精确结果是否离谱"],
        "representations": ["数轴与复平面", "精确式与近似值并列"],
        "misconceptions": ["把 √(a+b) 拆成 √a+√b", "忽略复数乘法要取共轭"],
    },
    "Mathematical Thinking": {
        "practices": ["先看小情形，再写一般命题",
                      "把归纳假设明确写出来，再往下推一步",
                      "反例优先：先试着推翻，再试着证明"],
        "representations": ["小情形表格 → 一般式", "命题的逆否与反例列表"],
        "misconceptions": ["把验证若干项当作证明", "归纳步里偷用了要证的结论"],
    },
}

TYPE_LEAD = {
    "PROCEDURAL": "这是一条程序性主题：重点不是记住步骤，而是说清每一步为什么成立、在哪一步最容易出错。",
    "CONCEPTUAL": "这是一条概念性主题：重点是让定义立得住——能举正例、举反例、说清它与相邻概念的区别。",
    "REPRESENTATIONAL": "这是一条表征类主题：重点是在符号、图形、语言之间来回翻译，翻译不丢意思。",
    "META": "这是一条元认知主题：重点是把「怎么想」说出来，而不只是把答案写对。",
    "LANGUAGE": "这是一条语言类主题：重点是术语的精确使用——同一个词在这门学科里有固定所指。",
}


def load(p):
    return json.load(io.open(p, encoding="utf-8"))


def dumps(p, obj):
    io.open(p, "w", encoding="utf-8", newline="").write(
        json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def sha256(p):
    h = hashlib.sha256()
    with io.open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- 1 alignments
def build_alignments(topics):
    """schemaVersion 2：每条主题一行 global（ageOnly），再按辖区拆 jurisdiction 行。

    上游契约：jurisdiction 行 = 同一批标准在某个辖区的年龄段视图；global 行 = 核心年龄段，
    不带标准。flat 的 topics[].standards 仍保留为兼容字段（契约原话）。
    """
    rows = []
    for t in sorted(topics, key=lambda x: x["id"]):
        base = {"topicId": t["id"], "ageRangeStart": t["ageRangeStart"], "ageRangeEnd": t["ageRangeEnd"]}
        rows.append(dict(base, scope="global", standards=[], ageOnly=True))
        by_slug = {}
        for s in t["standards"]:
            slug, code = s.split(":", 1)
            by_slug.setdefault(slug, []).append(s)
        for slug in sorted(by_slug):
            country, region, _name = ALIGN_META[slug]
            r = dict(base, scope="jurisdiction", country=country, standards=sorted(by_slug[slug]))
            if region:
                r["region"] = region
            rows.append(r)
    return {"schemaVersion": 2, "version": "hs-v1",
            "note": "对应上游 data/curriculum-alignments.json（v2 scoped contexts）。"
                    "global 行是主题的核心年龄段（无标准）；jurisdiction 行按锚点所属辖区拆开，"
                    "年龄段用该主题自身的 ageRange（14–18 岁一段），不用辖区学段换算——"
                    "上游契约里 ageRangeStart/End 是 curated core age range，与辖区学段解耦。",
            "alignmentCount": len(rows), "alignments": rows}


# ---------------------------------------------------------------- 2 clusters
def build_clusters(topics):
    out = []
    keys = sorted({(t["domain"], t["ageRangeStart"]) for t in topics},
                  key=lambda k: (k[0], k[1]))
    for dom, age in keys:
        txt = CLUSTERS.get((dom, age))
        if not txt:
            raise KeyError("clusters_hs.json 缺 %s × %d 岁的摘要" % (dom, age))
        n = sum(1 for t in topics if t["domain"] == dom and t["ageRangeStart"] == age)
        out.append({"subject": "Mathematics", "domain": dom, "ageRangeStart": age,
                    "gradeBand": GRADE_BAND[age], "topicCount": n, "summary": txt})
    return {"version": "hs-v1",
            "note": "对应上游 data/clusters.json（每 (subject, domain, ageRangeStart) 一段家长向摘要）。"
                    "上游摘要为英文、覆盖 3–15 岁；本文件是 14–18 岁这一段的中文自写，"
                    "按该组合实际主题写，不翻译上游。",
            "clusterCount": len(out), "clusters": out}


# ---------------------------------------------------------------- 3 teaching research
def build_research(topics, cover_by_code):
    recs = []
    for t in sorted(topics, key=lambda x: x["id"]):
        dom = t["domain"]
        ped = PED.get(dom, PED["Algebra"])
        zh = MZ.zh(t["name"]) or t["name"]
        row = cover_by_code.get(t["id"]) or {}
        secs = row.get("sections") or []
        srcs = []
        if secs:
            s = secs[0]
            srcs.append({"id": "s1", "claim": "这一条在本项目教材里落在这个节",
                         "name": "人教A版 %s %s %s" % (s.get("book", ""), s.get("no", ""), s.get("title", "")),
                         "url": None, "verified": False})
        slug = t["standards"][0].split(":", 1)[0]
        srcs.append({"id": "s%d" % (len(srcs) + 1),
                     "claim": "这一条挂在该大纲的这个单元上",
                     "name": "%s · %s" % (ALIGN_META[slug][2], t["standards"][0].split(":", 1)[1]),
                     "url": None, "verified": False})
        acts = []
        for i, ev in enumerate(t["evidence"][:2]):
            acts.append({
                "action": "布置一个只用到「%s」的任务，先让学生独立做，再要求口头解释每一步的根据。" % zh,
                "insight": ev,
                "feedback": "若只对答案不讲根据，追问「你怎么知道这一步可以这样走」；"
                            "若讲得出根据但算错，回到第一个出错的步骤重来一次。",
                "rationale": "把「会做」拆成「能说清为什么这样做」，这正是这条主题的掌握标志。",
                "sourceIds": ["s1"] if len(srcs) == 1 else [srcs[0]["id"]],
            })
        recs.append({
            "topicId": t["id"],
            "pedagogy": {"summary": "%s %s" % (zh, TYPE_LEAD[t["type"]]),
                         "practices": list(ped["practices"]),
                         "representations": list(ped["representations"]),
                         "misconceptions": list(ped["misconceptions"])},
            "learn": {"schemaVersion": 2,
                      "summary": "先让学生用自己的一句话说出「%s」在解决什么问题，再进入符号操作；"
                                 "每个结论都要回到图象或表格上核对一次。" % zh,
                      "activities": acts,
                      "constraints": ["一次只处理一个变量或一个参数的变化",
                                      "不引入本主题锚点之外的新工具"],
                      "reviewNotes": "教法骨架按域与类型共享，活动与诊断由该主题两条 evidence 落；未经课堂验证。"},
            "assess": {"task": "不给例题，直接给出一个需要「%s」的新问题，要求写出过程与依据。" % zh,
                       "levels": ["能做完并说清依据", "能做完但说不清依据", "做不完，或第一步就选错工具"],
                       "errors": list(ped["misconceptions"]),
                       "nextMoves": ["回到 representations 里换一种表征再讲一次",
                                     "用一个小反例让学生自己发现规则边界"]},
            "sources": srcs,
            "confidence": "medium",
            "authorship": {"attribution": "EduAtlas 自写（模板派生，未经外部核验）"},
        })
    return {"schemaVersion": 2, "version": "hs-v1",
            "topicFileSha256": sha256(TOPICS),
            "coverage": {"topicCount": len(topics), "withResearch": len(recs),
                         "withoutResearch": len(topics) - len({r["topicId"] for r in recs}),
                         "bySubject": {"Mathematics": len(recs)}, "missingTopicIds": []},
            "note": "对应上游 data/teaching-research.json（records[] 按 topicId 挂教法）。"
                    "本文件为 169 条自写记录：insight 直接取各主题自带 evidence 原文，"
                    "practices/representations/misconceptions 按域共用，sources 只列可核锚点"
                    "（人教节 / 大纲单元码），verified 一律 false；不是文献综述，也未经课堂验证。",
            "records": recs}


# ---------------------------------------------------------------- 4 manifest
def build_manifest(align, clust, research):
    files = {}
    for name in ("topics_hs.json", "dependencies_hs.json", "standards_precollege.json",
                 "standards_precollege_science.json", "curriculum_alignments_hs.json",
                 "clusters_hs.json", "teaching_research_hs.json"):
        p = os.path.join(HS, name)
        files[name] = {"bytes": os.path.getsize(p), "sha256": sha256(p)}
    base = load(TOPICS)["base"]
    topics = load(TOPICS)["topics"]
    deps = load(os.path.join(HS, "dependencies_hs.json"))["dependencies"]
    by_dom, by_band, by_type = {}, {}, {}
    for t in topics:
        by_dom[t["domain"]] = by_dom.get(t["domain"], 0) + 1
        b = GRADE_BAND[t["ageRangeStart"]]
        by_band[b] = by_band.get(b, 0) + 1
        by_type[t["type"]] = by_type.get(t["type"], 0) + 1
    anchors = {}
    for t in topics:
        for s in t["standards"]:
            slug = s.split(":", 1)[0]
            anchors[slug] = anchors.get(slug, 0) + 1
    return {
        "dataset": "Marble Skill Taxonomy — HS extension (EduAtlas)",
        "taxonomyVersion": "hs-v1",
        "base": {"repo": base["repo"], "file": base["file"], "sha256": base["sha256"],
                 "topicCount": base["topicCount"], "edgeCount": base["edgeCount"]},
        "counts": {"topics": len(topics), "dependencies": len(deps),
                   "clusters": clust["clusterCount"], "curriculumAlignments": align["alignmentCount"],
                   "teachingResearch": len(research["records"]),
                   "topicsByDomain": dict(sorted(by_dom.items(), key=lambda x: -x[1])),
                   "topicsByType": by_type, "topicsByGradeBand": by_band,
                   "anchorLinksByCurriculum": dict(sorted(anchors.items(), key=lambda x: -x[1]))},
        "coverageAges": {"start": min(t["ageRangeStart"] for t in topics),
                         "end": max(t["ageRangeEnd"] for t in topics),
                         "bands": "G9 14–15 / G10 15–16 / G11 16–17 / G12 17–18"},
        "files": files,
        "teachingResearch": {
            "schemaVersion": 2,
            "topicFileSha256": sha256(TOPICS),
            "coverage": {"topicCount": len(topics),
                         "withResearch": len({r["topicId"] for r in research["records"]}),
                         "withoutResearch": len(topics) - len({r["topicId"] for r in research["records"]})}},
        "note": "对应上游 data/manifest.json（计数 + 逐文件 sha256）。"
                "上游那一份只统计基础层（1810 条 / 3–15 岁）；本文件只统计扩展层，"
                "两份并存，互不覆盖。files 的 sha256 每次重建都会变，是「这一版」的指纹。",
    }


def main():
    topics = load(TOPICS)["topics"]
    cover = load(COVER)
    cover_by_code = {r["code"]: r for r in cover["rows"]}
    align = build_alignments(topics)
    clust = build_clusters(topics)
    research = build_research(topics, cover_by_code)
    dumps(OUT_ALIGN, align)
    dumps(OUT_CLUST, clust)
    dumps(OUT_RESEARCH, research)
    man = build_manifest(align, clust, research)
    dumps(OUT_MANIFEST, man)
    print("alignments %d 行（global %d）" % (
        align["alignmentCount"], sum(1 for a in align["alignments"] if a["scope"] == "global")))
    print("clusters   %d 条（%d 个 域×年龄段 组合）" % (clust["clusterCount"], len(clust["clusters"])))
    print("research   %d 条记录" % len(research["records"]))
    print("manifest   counts=%s" % json.dumps(man["counts"]["topicsByGradeBand"], ensure_ascii=False))
    print("写出四份：curriculum_alignments_hs / clusters_hs / teaching_research_hs / manifest_hs")


if __name__ == "__main__":
    main()
