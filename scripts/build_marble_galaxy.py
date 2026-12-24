# -*- coding: utf-8 -*-
"""Marble 星系 · 数学星云 / 英语星云（原型）

数据源（只读，不改）：
  data/cache/marble/topics.json        Marble os-taxonomy v1，1810 条主题
  data/cache/marble/dependencies.json  3796 条先修边（topicId 依赖 prerequisiteId）

口径（与 map3d.html「人教版星系」并列，不是同一张图）：
  星系 = 一套课程体系 + 它自己的时间轴
    · 人教版：半径 = 册次 一年级上–六年级上（12 圈）
    · Marble ：半径 = 起始年龄 3–13 岁（11 圈）
  星云 = 科目     数学 514 / 英语 327（其余 10 科 969 条不画，避免稀释）
  旋臂 = 科目内的方向归并（下面 ARMS，是本脚本的分组，不是 Marble 给的分组）
  星团 = 域 × 起始年龄 一格（数学 88 / 英语 65）
  恒星 = CONCEPTUAL  行星 = PROCEDURAL  小行星 = REPRESENTATIONAL
  星云气 = META  彗星 = LANGUAGE
  引力 = 科目内部先修边（数学 1177 / 英语 625），默认不画，点开才亮
  星桥 = 跨科目边（数学 84 条），画成出云的虚线，带 Marble 原文 reason

产物：output/web/_legacy/map3d-marble.html（自包含，payload 内联）
D-152：单盘已退到 `_legacy/`，对外的唯一入口是 `map3d-pair.html`；
原 `output/web/map3d-marble.html` 的跳转壳已收进 `_legacy/_redirects/`（D-154），原地址不再存在。
"""
import json, io, os, collections, sys
from _redirect import STUB_DIR, write_stub

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOPICS = os.path.join(ROOT, "data/cache/marble/topics.json")
DEPS = os.path.join(ROOT, "data/cache/marble/dependencies.json")
# D-320/D-341 的高中扩展层（Grade 9-12，多科目，清单见 scripts/marble_hs_subjects.py）。
# 默认不并入：单盘 _legacy 仍只画上游，只有 build_pair（双星系）传 with_hs=True。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marble_hs_subjects import SUBJECTS  # noqa: E402
HS_DIR = os.path.join(ROOT, "data/marble_hs")
TPL = os.path.join(ROOT, "web/templates/map3d_marble.html")
OUT = os.path.join(ROOT, "output/web/_legacy/map3d-marble.html")

# 点亮哪几片星云。Marble 没有中文科，语文这一列没有对照物。
# D-227：加了 Science / History —— 海外版不只数学英语，科学 560 条是它条目最多的一科。
LIT = [
    ("Mathematics", "math", "数学", "Mathematics", "#6fd6e8"),
    ("English",     "en",   "英语", "English",     "#a89cf2"),
    ("Science",     "sci",  "科学", "Science",     "#7ed6a0"),
    ("History",     "hist", "历史", "History",     "#f0b06e"),
    # D-346：地理原先一直不在盘上（base 34 条 + 扩展 19 条整科不可见），
    # 高中学段补齐后没有理由再让它缺席；颜色取玫瑰，和其余四科分开。
    ("Geography",   "geo",  "地理", "Geography",   "#e0a3c8"),
    # D-352：计算原先整科不在盘上（base 52 条 + 扩展 43 条都不可见），高中段补齐后可算一科。
    ("Computing", "cs", "计算", "Computing", "#8fb8ff"),
]

# 科目内的方向归并：本脚本的分组，用来给一片星云分旋臂（Marble 自己只有平铺的域）
ARMS = {
    "Mathematics": [
        ("数感与运算", ["Counting & Cardinality", "Number Representation & Place Value",
                        "Addition & Subtraction", "Multiplication & Division"]),
        ("分数与比例", ["Fractions", "Ratio & Proportion"]),
        ("空间与测量", ["Geometry", "Measurement"]),
        ("思维与数据", ["Mathematical Thinking", "Algebra", "Data & Statistics", "Probability"]),
    ],
    "English": [
        ("读与拼", ["Phonics & Word Reading", "Vocabulary", "Spelling & Word Study",
                    "Handwriting & Transcription", "Reading Comprehension"]),
        ("说与写", ["Speaking & Listening", "Grammar & Punctuation",
                    "Writing Composition", "English Thinking"]),
    ],
    "Computing": [
        ("编程与算法", ["Algorithms & Programming", "Designing Digital Solutions"]),
        ("数据与系统", ["Data Representation", "Digital Systems"]),
        ("智能与安全", ["Artificial Intelligence", "Privacy & Security"]),
        ("数字协作", ["Digital Tools & Collaboration"]),
    ],
    "Science": [
        ("生命世界", ["Organisms & Life Processes", "The Human Body", "Animals of the World",
                      "Insects & Minibeasts", "Ocean Life"]),
        ("生态与地理", ["Ecosystems & Habitats", "Rainforests", "Polar Regions"]),
        ("物质与能量", ["Matter & Materials", "Forces & Motion", "Energy",
                        "Waves, Light & Sound"]),
        ("地球与宇宙", ["Volcanoes & Earthquakes", "Weather & Climate", "Earth's Systems",
                        "Space Systems & Earth's History", "Space Exploration",
                        "Dinosaurs & Paleontology"]),
        ("探究与设计", ["Scientific Inquiry", "Design & Technology"]),
        # D-347：物理/化学/生物的高中扩展层带进两个上游没有的科学域（Marble 的科学域是小学口径）
        ("电磁与近代", ["Electricity & Magnetism", "Atomic & Nuclear Physics"]),
        # D-348：化学的高中扩展层带进一个上游没有的域（反应/动力学/平衡/酸碱/电化学）
        ("化学反应与平衡", ["Chemical Reactions"]),
    ],
    "History": [
        ("古代文明", ["Ancient Egypt", "Ancient Greece & Rome", "Early Societies"]),
        ("中世与近现代", ["Medieval Times", "Modern History"]),
        ("方法与家史", ["Historical Thinking", "Family & Community History"]),
    ],
    "Geography": [
        ("地图与空间", ["Maps & Spatial Skills"]),
        ("地方与环境", ["Places & Environments"]),
    ],
}

DOMCN = {
    "Counting & Cardinality": "数数与基数",
    "Number Representation & Place Value": "数的表示与位值",
    "Addition & Subtraction": "加减",
    "Multiplication & Division": "乘除",
    "Fractions": "分数与小数",
    "Ratio & Proportion": "比与比例",
    "Geometry": "几何",
    "Measurement": "测量",
    "Mathematical Thinking": "数学思维",
    "Algebra": "代数",
    "Data & Statistics": "数据与统计",
    "Probability": "概率",
    "Phonics & Word Reading": "拼读与认词",
    "Vocabulary": "词汇",
    "Spelling & Word Study": "拼写与词形",
    "Handwriting & Transcription": "书写与抄写",
    "Reading Comprehension": "阅读理解",
    "Speaking & Listening": "听说",
    "Grammar & Punctuation": "语法与标点",
    "Writing Composition": "写作",
    "English Thinking": "英语思维",
    "Organisms & Life Processes": "生物与生命过程",
    "The Human Body": "人体",
    "Animals of the World": "世界动物",
    "Insects & Minibeasts": "昆虫与小型动物",
    "Ocean Life": "海洋生命",
    "Ecosystems & Habitats": "生态系统与栖息地",
    "Rainforests": "雨林",
    "Polar Regions": "极地",
    "Matter & Materials": "物质与材料",
    "Forces & Motion": "力与运动",
    "Energy": "能量",
    "Waves, Light & Sound": "波·光·声",
    "Volcanoes & Earthquakes": "火山与地震",
    "Weather & Climate": "天气与气候",
    "Earth's Systems": "地球系统",
    "Space Systems & Earth's History": "天体系统与地球历史",
    "Space Exploration": "太空探索",
    "Dinosaurs & Paleontology": "恐龙与古生物",
    "Scientific Inquiry": "科学探究",
    "Design & Technology": "设计与技术",
    "Ancient Egypt": "古埃及",
    "Ancient Greece & Rome": "古希腊与古罗马",
    "Early Societies": "早期社会",
    "Medieval Times": "中世纪",
    "Modern History": "近现代史",
    "Historical Thinking": "历史思维",
    "Family & Community History": "家庭与社区史",
    "Electricity & Magnetism": "电与磁",
    "Chemical Reactions": "化学反应与平衡",
    "Algorithms & Programming": "算法与编程",
    "Data Representation": "数据表示",
    "Digital Systems": "数字系统",
    "Privacy & Security": "隐私与安全",
    "Designing Digital Solutions": "数字方案设计",
    "Digital Tools & Collaboration": "数字工具与协作",
    "Artificial Intelligence": "人工智能",
    "Atomic & Nuclear Physics": "原子与原子核",
    "Maps & Spatial Skills": "地图与空间技能",
    "Places & Environments": "地方与环境",
}

TYPES = ["CONCEPTUAL", "PROCEDURAL", "REPRESENTATIONAL", "META", "LANGUAGE"]


def build_payload(with_hs=False):
    """组装 payload 并返回（不落盘）——build_pair.py 直接 import 它拿数据。

    with_hs=True 时把 D-320 的高中扩展层（data/marble_hs/）并进来：
    mtx_ 条目的 subject 也是 Mathematics、domain 只在既有 12 域内，所以
    星团 / 旋臂 / 配色都不用新增分支；接缝边（mtx_ → mt_）自动变成盘内引力边。
    """
    topics = json.load(io.open(TOPICS, encoding="utf-8"))["topics"]
    deps = json.load(io.open(DEPS, encoding="utf-8"))["dependencies"]
    n_base = len(topics)
    if with_hs:
        for cfg in SUBJECTS:
            p = os.path.join(HS_DIR, cfg["topics"])
            if not os.path.exists(p):
                continue
            topics = topics + json.load(io.open(p, encoding="utf-8"))["topics"]
            deps = deps + json.load(io.open(os.path.join(HS_DIR, cfg["deps"]), encoding="utf-8"))["dependencies"]
    byid = {t["id"]: t for t in topics}

    subj_out = []
    lit_ids = {}
    for en, key, cn, full, color in LIT:
        ts = [t for t in topics if t.get("subject") == en]
        rgb = [int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)]
        subj_out.append({"k": key, "cn": cn, "en": full, "c": color, "rgb": rgb, "n": len(ts)})
        for t in ts:
            lit_ids[t["id"]] = key

    # 星团 = 域 × 起始年龄
    cell_ix = {}
    cells = []
    pts = []
    for si, (en, key, cn, full, color) in enumerate(LIT):
        ts = [t for t in topics if t.get("subject") == en]
        # 域 → (arm, 臂内序)；ARMS 里没列到的域兜底塞进最后一臂，避免丢点
        dom_rank = {}
        for ai, (aname, doms) in enumerate(ARMS[en]):
            for di, d in enumerate(doms):
                dom_rank[d] = (ai, di, aname, len(doms))
        missing = sorted({t["domain"] for t in ts} - set(dom_rank))
        if missing:
            print("  警告：%s 有 %d 个域没进 ARMS：%s" % (en, len(missing), missing))
            last = ARMS[en][-1]
            for d in missing:
                dom_rank[d] = (len(ARMS[en]) - 1, len(last[1]), last[0], len(last[1]) + len(missing))
        # 按域序 + 年龄排，稳定输出
        ts.sort(key=lambda t: (dom_rank[t["domain"]][:2], t["ageRangeStart"] or 0, t["name"]))
        for t in ts:
            ag = int(t.get("ageRangeStart") or 3)
            ag2 = int(t.get("ageRangeEnd") or ag)
            dom = t["domain"]
            ai, di, aname, ndom = dom_rank[dom]
            k = (si, dom, ag)
            if k not in cell_ix:
                cell_ix[k] = len(cells)
                cells.append({"s": si, "d": dom, "dc": DOMCN.get(dom, dom),
                              "ar": ai, "am": aname, "dr": di, "dn": ndom,
                              "ag": ag, "n": 0})
            ci = cell_ix[k]
            cells[ci]["n"] += 1
            ti = TYPES.index(t["type"]) if t["type"] in TYPES else 1
            pts.append({
                "s": si, "c": ci, "n": t["name"],
                "t": ti,
                "cv": round(float(t.get("centrality") or 0), 3),
                "a1": ag, "a2": ag2,
                "ev": len(t.get("evidence") or []),
                "id": t["id"],
            })
    ix = {p["id"]: i for i, p in enumerate(pts)}

    edges = []
    xedges = []
    for d in deps:
        a, b = d["topicId"], d["prerequisiteId"]
        hard = 1 if d.get("strength") == "hard" else 0
        ia, ib = ix.get(a), ix.get(b)
        if ia is not None and ib is not None:
            edges.append([ib, ia, hard])          # [先会, 解锁, 硬/软]
        elif ia is not None:
            o = byid[b]
            xedges.append({"a": ia, "dir": "pre", "s": o["subject"], "n": o["name"], "r": d.get("reason") or ""})
        elif ib is not None:
            o = byid[a]
            xedges.append({"a": ib, "dir": "post", "s": o["subject"], "n": o["name"], "r": d.get("reason") or ""})

    # 类型统计（页头图例用）
    tcount = [[0] * 5 for _ in LIT]
    for p in pts:
        tcount[p["s"]][p["t"]] += 1

    payload = {
        "meta": {
            "galaxy": "Marble",
            "src": ("withmarble.com · os-taxonomy v1"
                    + (" + EduAtlas 高中扩展层 Grade 9-12" if len(topics) > n_base else "")),
            "license": "ODbL-1.0 / CC-BY-SA-4.0",
            "allSubjects": 12, "allTopics": len(topics), "allEdges": len(deps),
        },
        "subj": subj_out,
        "cells": cells,
        "pts": pts,
        "edges": edges,
        "xedges": xedges,
        "tcount": tcount,
    }
    # 上游基线单独记一份，别让"接缝之后的总数"覆盖掉"上游有多少"。
    # 只在并入扩展层时写，这样默认路径的 payload 与 D-320 之前逐字节相同（_legacy 存档页不动）。
    if len(topics) > n_base:
        payload["meta"].update({
            "baseTopics": n_base, "hsTopics": len(topics) - n_base,
            "hsEdges": sum(1 for d in deps if str(d.get("topicId", "")).startswith("mtx_")),
        })

    return payload


def main():
    payload = build_payload()
    cells, pts, edges, xedges = payload["cells"], payload["pts"], payload["edges"], payload["xedges"]
    subj_out, tcount = payload["subj"], payload["tcount"]

    tpl = io.open(TPL, encoding="utf-8").read()
    html = tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(html)
    write_stub(os.path.join(ROOT, STUB_DIR, "map3d-marble.html"), "../../map3d-pair.html",
               "Marble 单盘已并入教育星图（星系群 · 星系~中国人教版 × 星系~海外版）",
               label="map3d-pair.html")

    print("点亮 %d 点 / %d 星团 | 引力边 %d | 跨科索 %d"
          % (len(pts), len(cells), len(edges), len(xedges)))
    for i, s in enumerate(subj_out):
        print("  %-4s %d 点  %d 星团  类型 %s"
              % (s["cn"], s["n"], sum(1 for c in cells if c["s"] == i),
                 "/".join("%s%d" % (TYPES[j][:4].lower(), tcount[i][j]) for j in range(5))))
    print("写出 %s (%d 字节)" % (OUT, len(html.encode("utf-8"))))
    print("旧地址映射表 → _legacy/_redirects/（原地址已 404，只留档）")


if __name__ == "__main__":
    main()
