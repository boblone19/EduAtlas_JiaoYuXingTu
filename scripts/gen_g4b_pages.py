# -*- coding: utf-8 -*-
"""四年级下册：整页还原模式（课时切分按人教 2024 版实际课时表显式给出）。

四下正文里「1 / 2 / 3」小节号与竖式大字都是 18–19.8pt，自动标题识别会把
「940×[128-（154-31）]」当成课时标题，故不走自动识别，改用下方 PLAN。

用法：python scripts/gen_g4b_pages.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g4_pages as G

BOOK = "math-g4b"
PDF = G.RAW / "人教版_义务教育教科书·数学_四年级下册.pdf"
OFF = 5                      # 印刷页 = pdf 页 − 5

# (单元名, 单元号, [(节标题, 起始 pdf 页, 结束 pdf 页)])
PLAN = [
    ("四则运算", 1, [
        ("加、减法的意义和各部分间的关系", 7, 9),
        ("乘、除法的意义和各部分间的关系", 10, 13),
        ("括号", 14, 15),
        ("解决问题", 16, 17),
    ]),
    ("观察物体（二）", 2, [("观察物体（二）", 18, 21)]),
    ("运算律", 3, [
        ("加法运算律", 22, 28),
        ("乘法运算律", 29, 33),
        ("简便计算", 34, 36),
    ]),
    ("小数的意义和性质", 4, [
        ("小数的意义和读写法", 37, 42),
        ("小数的性质和大小比较", 43, 50),
        ("小数与单位换算", 51, 54),
        ("小数的近似数", 55, 58),
        ("整理和复习", 59, 61),
    ]),
    ("三角形", 5, [
        ("三角形的特性", 62, 65),
        ("三角形的分类", 66, 69),
        ("三角形的内角和", 70, 73),
    ]),
    ("小数的加法和减法", 6, [
        ("小数加减法", 74, 77),
        ("小数加减混合运算", 78, 82),
        ("整数运算律推广到小数", 83, 83),
    ]),
    ("图形的运动（二）", 7, [
        ("轴对称", 84, 87),
        ("平移", 88, 91),
    ]),
    ("平均数与条形统计图", 8, [
        ("平均数", 92, 95),
        ("复式条形统计图", 96, 101),
    ]),
    ("营养午餐", None, [("营养午餐", 102, 103)]),
    ("数学广角—鸡兔同笼", None, [("数学广角—鸡兔同笼", 104, 107)]),
    ("总复习", None, [
        ("总复习", 108, 115),
        ("学习表现", 116, 121),
    ]),
]


def main():
    doc = fitz.open(PDF)
    img_dir = G.IMG_ROOT / BOOK / "img" / BOOK
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.png"):
        f.unlink()

    cn = G.CN["g4b"]
    sections, toc, ci = [], [], 0
    for name, uno, items in PLAN:
        ci += 1
        chapter = (f"第{G.CN['g4b']}" if False else "")
        chapter = (f"第{{}}单元 ".format({1: "一", 2: "二", 3: "三", 4: "四", 5: "五",
                                          6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}[uno])
                   if uno else "") + name
        rows = []
        for k, (title, a, b) in enumerate(items, 1):
            no = f"{ci}.{k}"
            blocks = []
            for i, pno in enumerate(range(a, b + 1), 1):
                fn = f"{BOOK}-{no.replace('.', '-')}-{i}.png"
                G.page_image(doc[pno - 1], img_dir, fn)
                blocks.append({"kind": "fig", "src": f"img/{BOOK}/{fn}", "w": 100,
                               "alt": f"教材第 {pno - OFF} 页",
                               "cap": f"教材第 {pno - OFF} 页"})
            sections.append({
                "no": no, "title": title, "chapter": chapter,
                "meta": f"{cn} · {name} · 教材 第 {a - OFF}–{b - OFF} 页",
                "footer": f"{chapter}（教材第 {a - OFF}–{b - OFF} 页）",
                "blocks": blocks,
            })
            rows.append({"no": no, "title": title,
                         "href": f"{BOOK}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(rows)} 节", "items": rows})

    out = {
        "book_id": BOOK,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "小学数学",
        "book_label": "人教版 · " + cn,
        "out_dir": f"output/web/prim/math/{BOOK}",
        "footer": f"内容取自人教版数学{cn}，按教材原页整页还原（保留竖式与表格原样）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{BOOK}.json 渲染。",
        "toc": toc,
        "sections": sections,
    }
    G.SEC_DIR.mkdir(parents=True, exist_ok=True)
    (G.SEC_DIR / f"{BOOK}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{BOOK}: {len(toc)} 单元 / {len(sections)} 节 / "
          f"{sum(len(s['blocks']) for s in sections)} 页图")


if __name__ == "__main__":
    main()
