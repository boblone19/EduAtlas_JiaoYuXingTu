# -*- coding: utf-8 -*-
"""五年级下册：整页还原模式（一节 = 连续若干张教材原页整页图）。

五下版式与五上同：正文 12–13pt，课时标题多为 18pt 但**大部分是矢量轮廓**（文本层取不到），
只有「长方体 / 正方体 / 体积和体积单位 / 分数的意义 / 约分 / 通分」等少数几个能抽到，
所以课时切分不用自动识别，改用教材课时表（以每课收尾的「练习X」为界）显式给出 PLAN。

印刷页 = pdf 页 − 5。
用法：python scripts/gen_g5b_pages.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g5_pages as G5

BOOK = "math-g5b"
PDF = G5.RAW / "人教版_义务教育教科书·数学_五年级下册.pdf"
OFF = 5
CN = G5.CN["g5b"]

# 2026-12-27 核 PDF 订正课时边界（原人工 PLAN 整体错位一页）：6.1=P89–92（P92 为练习二十三尾）、6.2=P93–96（P96 为练习二十四尾）、6.3=P97–101（练习二十五 P100–101）。现存 output/web/prim/math/img/math-g5b-6-*.webp 是旧 PLAN 的出图序号产物，物理文件名不随节归属重命名（如 math-g5b-6-2-1=P92 归 6.1、math-g5b-6-3-1=P96 归 6.2）；勿仅凭本 PLAN 重跑全量出图，以免覆盖或重命名已入库图片与 JSON。
PLAN = [
    ("观察物体（三）", 1, [("观察物体（三）", 2, 4)]),
    ("因数和倍数", 2, [
        ("因数和倍数", 5, 7),
        ("2、5、3 的倍数", 8, 11),
        ("质数和合数", 12, 17),
    ]),
    ("长方体和正方体", 3, [
        ("长方体和正方体的认识", 18, 21),
        ("长方体和正方体的表面积", 22, 25),
        ("体积和体积单位", 26, 32),
        ("体积单位间的进率", 33, 36),
        ("容积和容积单位", 37, 40),
        ("整理和复习", 41, 43),
    ]),
    ("探索图形", None, [("探索图形", 44, 44)]),
    ("分数的意义和性质", 4, [
        ("分数的产生和意义", 45, 48),
        ("分数与除法", 49, 51),
        ("真分数和假分数", 52, 55),
        ("分数的基本性质", 56, 58),
        ("最大公因数", 59, 63),
        ("约分", 64, 66),
        ("最小公倍数", 67, 71),
        ("通分", 72, 75),
        ("分数和小数的互化", 76, 79),
        ("整理和复习", 80, 82),
    ]),
    ("图形的运动（三）", 5, [
        ("旋转", 83, 85),
        ("图形的欣赏与设计", 86, 88),
    ]),
    ("分数的加法和减法", 6, [
        ("同分母分数加、减法", 89, 92),
        ("异分母分数加、减法", 93, 96),
        ("分数加减混合运算", 97, 101),
    ]),
    ("怎样通知最快", None, [("怎样通知最快", 102, 103)]),
    ("折线统计图", 7, [
        ("单式折线统计图", 104, 106),
        ("复式折线统计图", 107, 109),
        ("整理和复习", 110, 111),
    ]),
    ("数学广角——找次品", 8, [("数学广角——找次品", 112, 114)]),
    ("总复习", 9, [("总复习", 115, 123)]),
]

NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}


def main():
    doc = fitz.open(PDF)
    img_dir = G5.IMG_ROOT / "img"
    img_dir.mkdir(parents=True, exist_ok=True)

    sections, toc = [], []
    cur = "1"
    for name, uno, items in PLAN:
        if uno:
            cur = str(uno)
            chapter = f"第{NUM[uno]}单元 {name}"
            prefix = cur
        else:
            # 综合与实践（探索图形 / 怎样通知最快）不占单元号：挂在上一个单元号下用 r 收尾
            chapter = name
            prefix = cur + ".r"
        rows = []
        for k, (title, a, b) in enumerate(items, 1):
            no = prefix if not uno else f"{prefix}.{k}"
            blocks = []
            for i, printed in enumerate(range(a, b + 1), 1):
                fn = f"{BOOK}-{no.replace('.', '-')}-{i}.png"
                G5.page_image(doc[printed + OFF - 1], img_dir, fn)
                blocks.append({"kind": "fig", "src": f"img/{BOOK}/{fn}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            sections.append({
                "no": no, "title": title, "chapter": chapter,
                "meta": f"{CN} · {name} · 教材 第 {a}–{b} 页",
                "footer": f"{chapter}（教材第 {a}–{b} 页）",
                "blocks": blocks,
            })
            rows.append({"no": no, "title": title, "href": f"{BOOK}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(rows)} 节", "items": rows})

    out = {
        "book_id": BOOK,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "小学数学",
        "book_label": "人教版 · " + CN,
        "out_dir": f"output/web/prim/math/{BOOK}",
        "footer": f"内容取自人教版数学{CN}，按教材原页整页还原（保留竖式、表格与图例原样）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{BOOK}.json 渲染。",
        "toc": toc,
        "sections": sections,
    }
    G5.SEC_DIR.mkdir(parents=True, exist_ok=True)
    (G5.SEC_DIR / f"{BOOK}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                             encoding="utf-8")
    print(f"{BOOK}: {len(toc)} 单元 / {len(sections)} 节 / "
          f"{sum(len(s['blocks']) for s in sections)} 页图")


if __name__ == "__main__":
    main()
