# -*- coding: utf-8 -*-
"""六年级上册：整页还原模式（一节 = 连续若干张教材原页整页图）。

六上版式与五上/五下同源：正文 10.5–12pt，课时标题 16pt（形如「1. 圆和扇形的认识」），
无页眉，页脚在 y≈693–706（偶数页「印刷页码 + 单元名」，奇数页只有页码），
最底 y≈715–733 是「仅供个人学习…」水印，所以正文区收成 (46, 26, 484, 688)。

课时切分仍用显式 PLAN（标题带「1.」前缀但同为十六点，混在算式里不稳），范围以每课收尾的
「练习X」为界；综合与实践（生活中的负数 / 体育中的数学 / 水是生命之源）不占单元号，
沿用五下口径挂在上一单元号下用 r 收尾（3.r / 4.r / 5.r）。

印刷页 = pdf 页 − 5。
用法：python scripts/gen_g6a_pages.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g5_pages as G5

BOOK = "math-g6a"
PDF = G5.RAW / "人教版_义务教育教科书·数学_六年级上册.pdf"
OFF = 5
CN = G5.CN["g6a"]

G5.BOX = (46, 26, 484, 688)

PLAN = [
    ("确定位置", 1, [
        ("用有序数对确定位置", 1, 4),
        ("用方向和距离确定位置", 5, 9),
        ("整理和复习", 10, 15),
    ]),
    ("分数乘法", 2, [
        ("分数乘整数", 16, 16),
        ("一个数乘分数", 17, 20),
        ("分数、小数混合运算及运算律", 21, 24),
        ("解决问题", 25, 29),
        ("整理和复习", 30, 31),
    ]),
    ("分数除法", 3, [
        ("倒数的认识", 32, 32),
        ("分数除法", 33, 37),
        ("分数混合运算", 38, 40),
        ("整理和复习", 41, 43),
    ]),
    ("生活中的负数", None, [("生活中的负数", 44, 47)]),
    ("圆", 4, [
        ("圆和扇形的认识", 48, 54),
        ("圆的周长", 55, 59),
        ("圆的面积", 60, 69),
        ("利用圆设计图案", 70, 70),
        ("整理和复习", 71, 73),
    ]),
    ("体育中的数学", None, [("体育中的数学", 74, 78)]),
    ("百分数", 5, [
        ("百分数的意义", 79, 84),
        ("百分数的应用", 85, 97),
        ("整理和复习", 98, 100),
    ]),
    ("水是生命之源", None, [("水是生命之源", 101, 105)]),
    ("复习与关联", 6, [
        ("整理复习", 106, 110),
        ("练习十九", 111, 115),
        ("数学广角：鸽巢问题", 116, 117),
        ("自我评价", 118, 121),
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
