# -*- coding: utf-8 -*-
"""生物（样例）册索引生成器 —— 只为验证「新增一科」的接入链路，不是抽取器。

**这份数据是样例**：单元 / 章 / 节的层级照人教版《生物学》七年级上册的教材目录手写，
页码是占位连号，知识点小标题取各节的标准提法，**没有**回查 PDF 逐个定位。
页面上必须标「样例」，等 raw_material 里放入生物 PDF、写出真的 extract_bio*.py 之后再替换。

正式接入时这个脚本不需要：那时数据由 `scripts/extract_bio_junior.py`（或对应抽取器）
产出同结构的 `knowledge_index.json`。

输出
    data/derived/bio/bio-g7a/meta.json
    data/derived/bio/bio-g7a/knowledge_index.json

用法
    python scripts/make_sample_bio_index.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "derived" / "bio" / "bio-g7a"

BOOK_ID = "bio-g7a"

META = {
    "canonical_id": BOOK_ID,
    "subject": "bio",
    "grade": 7,
    "semester": "a",
    "title": "人教版_义务教育教科书·生物学_七年级上册",
    "publisher": "人民教育出版社",
    "edition": "2024课标修订",
    "source_pdf": None,
    "page_count": None,
    "page_offset": None,
    "extractor": None,
    "note": "样例接入：层级照教材目录手写，页码为占位连号，未回查 PDF。待生物 PDF 入库后由真实抽取器替换。",
}

# (单元名, [(章名, [(节名, [小标题...], [目标...]), ...]), ...])
BOOK = [
    ("生物和生物圈", [
        ("认识生物", [
            ("生物的特征", ["需要营养", "能进行呼吸", "能排出废物", "能对外界刺激作出反应",
                            "能生长和繁殖", "有遗传和变异的特性", "由细胞构成"],
             [("concept", "能说出生物的共同特征，并能据此判断一个物体是不是生物。", "第1节"),
              ("skill", "会观察并记录一种生物的生命现象，写出一条支持「它是生物」的证据。", "第1节")]),
            ("调查周边环境中的生物", ["调查的步骤", "调查时的注意事项", "校园生物调查记录"],
             [("skill", "会按「明确目的 → 制订方案 → 实地调查 → 整理记录」做一次周边生物调查。", "第2节")]),
        ]),
        ("了解生物圈", [
            ("生物与环境的关系", ["非生物因素对生物的影响", "生物因素对生物的影响",
                                  "生物对环境的适应和影响", "对照实验的设计"],
             [("concept", "能说出光、温度、水等非生物因素怎样影响生物的分布与生活。", "第1节"),
              ("skill", "会设计一个单变量对照实验（如光对鼠妇分布的影响），并说明为什么要设重复组。", "第1节")]),
            ("生物与环境组成生态系统", ["生态系统的组成", "食物链和食物网", "生态系统的自动调节能力"],
             [("concept", "能说出生产者、消费者、分解者在生态系统中的角色，会写一条完整的食物链。", "第2节"),
              ("concept", "能解释生态系统的自动调节能力是有限的，说出一个被破坏后难以恢复的例子。", "第2节")]),
            ("生物圈是最大的生态系统", ["生物圈的范围", "多种多样的生态系统", "生物圈是一个统一的整体"],
             [("concept", "能说出生物圈的范围（大气圈的底部、水圈的大部、岩石圈的表面）。", "第3节")]),
        ]),
    ]),
    ("生物体的结构层次", [
        ("细胞是生命活动的基本单位", [
            ("练习使用显微镜", ["显微镜的构造", "对光", "观察", "成像特点与放大倍数"],
             [("skill", "会规范使用显微镜：取镜安放 → 对光 → 放置玻片 → 调焦观察，说出每一步看什么。", "第1节"),
              ("concept", "能说出显微镜成的是倒像，放大倍数 = 目镜 × 物镜。", "第1节")]),
            ("植物细胞", ["玻片标本的类型", "制作洋葱鳞片叶内表皮细胞临时装片", "植物细胞的基本结构"],
             [("skill", "会制作并观察洋葱鳞片叶内表皮细胞临时装片，能指出细胞壁、细胞膜、细胞质、细胞核、液泡。", "第2节")]),
            ("动物细胞", ["制作人的口腔上皮细胞临时装片", "动物细胞的基本结构", "动植物细胞结构的异同"],
             [("concept", "能说出动物细胞与植物细胞在结构上的相同点和不同点（细胞壁、液泡、叶绿体）。", "第3节")]),
            ("细胞的生活", ["细胞的生活需要物质和能量", "细胞核是控制中心", "细胞分裂与分化"],
             [("concept", "能说出细胞膜控制物质进出、线粒体与叶绿体是能量转换器、细胞核是控制中心。", "第4节")]),
        ]),
    ]),
]

PAGES_PER_SECTION = 4
START_PAGE = 2


def main() -> None:
    units = []
    page = START_PAGE
    tot = {"units": 0, "chapters": 0, "sections": 0, "subheads": 0, "goals": 0, "practices": 0}
    for ui, (uname, chapters) in enumerate(BOOK, start=1):
        u_start = page
        points, goals = [], []
        u_stats = {"chapter": 0, "section": 0, "subhead": 0, "goal": 0}
        for ci, (cname, sections) in enumerate(chapters, start=1):
            c_start = page
            points.append({"id": f"km:{BOOK_ID}-u{ui}:chapter:{ci}", "type": "chapter",
                           "label": f"第{ci}章 {cname}", "title": cname, "chapter": ci,
                           "page": c_start, "evidence": "sample"})
            u_stats["chapter"] += 1
            for si, (sname, subs, sgoals) in enumerate(sections, start=1):
                s_page = page
                sec_id = ci * 100 + si        # 章内节号：1-1 → 101
                base = len(goals)
                gids = [f"pg:{BOOK_ID}:u{ui}:g{base + k + 1}" for k in range(len(sgoals))]
                points.append({"id": f"km:{BOOK_ID}-u{ui}:sec:{sec_id}", "type": "section",
                               "label": f"第{ci}章第{si}节 {sname}", "title": sname,
                               "chapter": ci, "sec": sec_id, "page": s_page,
                               "evidence": "sample", "goals": gids})
                u_stats["section"] += 1
                for hi, h in enumerate(subs, start=1):
                    points.append({"id": f"km:{BOOK_ID}-u{ui}:sh:{sec_id}:{hi}", "type": "subhead",
                                   "label": h, "chapter": ci, "sec": sec_id, "page": s_page,
                                   "evidence": "sample"})
                    u_stats["subhead"] += 1
                for k, (kind, text, where) in enumerate(sgoals, start=1):
                    goals.append({"id": gids[k - 1], "type": kind, "secs": [sec_id],
                                  "text": text, "from": f"{where}（p{s_page}）"})
                page += PAGES_PER_SECTION
                # 练习板块：每节 1 处（样例）
                points.append({"id": f"km:{BOOK_ID}-u{ui}:pr:{sec_id}", "type": "practice",
                               "label": "练习", "chapter": ci, "sec": sec_id, "page": page - 1,
                               "evidence": "sample"})
                u_stats.setdefault("practice", 0)
                u_stats["practice"] += 1
            page += 1
        u_end = page - 1
        u_stats["goal"] = len(goals)
        units.append({
            "unit_id": f"{BOOK_ID}-u{ui}", "index": ui, "no": ui, "kind": "unit", "name": uname,
            "pages": {"printed_start": u_start, "printed_end": u_end},
            "goals": goals, "stats": u_stats, "points": points,
            "chapters": len(chapters),
        })
        tot["units"] += 1
        tot["chapters"] += len(chapters)
        tot["sections"] += u_stats["section"]
        tot["subheads"] += u_stats["subhead"]
        tot["goals"] += len(goals)
        tot["practices"] += u_stats.get("practice", 0)

    index = {
        "book_id": BOOK_ID, "version": "sample-1", "subject": "bio",
        "title": META["title"], "grade": 7, "semester": "a",
        "page_count": None, "note": META["note"],
        "units": units, "stats": tot,
        # 与物理/化学同构：units_detail 带 points / goals / pages，搜一搜直接读它
        "units_detail": units,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "meta.json").write_text(json.dumps(META, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "knowledge_index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{BOOK_ID}: 单元 {tot['units']} · 章 {tot['chapters']} · 节 {tot['sections']} · "
          f"小标题 {tot['subheads']} · 目标 {tot['goals']} → data/derived/bio/{BOOK_ID}/")


if __name__ == "__main__":
    main()
