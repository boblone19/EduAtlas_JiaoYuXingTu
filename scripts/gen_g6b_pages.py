# -*- coding: utf-8 -*-
"""六年级下册：整页还原模式（一节 = 连续若干张教材原页整页图）。

六下版式：正文 13pt，单元扉页标题 30pt、课时标题 16pt（首行靠左、y≈50–220）；
无页眉，页脚是 y≈692–712 的印刷页码，最底 y≈715–733 是「仅供个人学习…」水印，
所以正文区收成 (46, 24, 484, 686)。

课时切分用显式 PLAN（以每课收尾的「练习X」为界）。综合与实践（生活与百分数 / 自行车里的数学）
不占单元号，沿用五下口径挂在上一单元号下用 r 收尾（2.r / 4.r）；
「数学广角—鸽巢问题」是教材第五单元（原 knowledge_index 把它并进了「自行车里的数学」，
已拆成 u8，印刷页 67–70）。

印刷页 = pdf 页 − 5。
用法：python scripts/gen_g6b_pages.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g5_pages as G5

BOOK = "math-g6b"
PDF = G5.RAW / "人教版_义务教育教科书·数学_六年级下册.pdf"
OFF = 5
CN = G5.CN["g6b"]

G5.BOX = (46, 24, 484, 686)

PLAN = [
    ("负数", 1, [("负数的认识", 2, 7)]),
    ("百分数（二）", 2, [
        ("折扣", 8, 8),
        ("成数", 9, 9),
        ("税率", 10, 10),
        ("利率", 11, 11),
        ("解决问题", 12, 14),
    ]),
    ("生活与百分数", None, [("生活与百分数", 15, 15)]),
    ("圆柱与圆锥", 3, [
        ("圆柱的认识", 16, 19),
        ("圆柱的表面积", 20, 23),
        ("圆柱的体积", 24, 29),
        ("圆锥的认识", 30, 31),
        ("圆锥的体积", 32, 35),
        ("整理和复习", 36, 37),
    ]),
    ("比例", 4, [
        ("比例的意义", 38, 38),
        ("比例的基本性质", 39, 39),
        ("解比例", 40, 42),
        ("正比例", 43, 44),
        ("反比例", 45, 50),
        ("比例尺", 51, 56),
        ("图形的放大与缩小", 57, 58),
        ("用比例解决问题", 59, 62),
        ("整理和复习", 63, 64),
    ]),
    ("自行车里的数学", None, [("自行车里的数学", 65, 66)]),
    ("数学广角—鸽巢问题", 5, [("数学广角—鸽巢问题", 67, 70)]),
    ("整理和复习", 6, [
        ("数与代数", 71, 84),
        ("图形与几何", 85, 94),
        ("统计与概率", 95, 98),
        ("数学思考", 99, 103),
        ("综合与实践", 104, 117),
    ]),
]

NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}


def main():
    doc = fitz.open(PDF)
    img_dir = G5.IMG_ROOT / BOOK / "img" / BOOK
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.png"):
        f.unlink()

    sections, toc = [], []
    cur = "1"
    for name, uno, items in PLAN:
        if uno:
            cur = str(uno)
            chapter = f"第{NUM[uno]}单元 {name}"
            prefix = cur
        else:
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
