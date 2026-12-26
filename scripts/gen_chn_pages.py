# -*- coding: utf-8 -*-
"""语文：整页还原生成器（一课 = 连续若干张教材原页整页图 + 图注页码）。

口径与数学四上起完全一致：
  · 一节（语文是一课/一个园地）= 连续若干张「教材原页整页图」，一页一个 fig，图注「教材第 N 页」；
  · 正文区去掉页眉（单元名）、页脚（印刷页码）与底边水印「仅供个人学习使用…」；
  · 内容层只写「书上印了什么」，标题/分课来自 data/derived/chn/<book>/toc.json（抽取器给的课表），
    不在本文件里重抽标题——语文低年级标题是大字手写体、文本层不稳。

一上版式（人教 2024 版，页 521.6×737pt）：
  页眉「第X单元·识字」y≈19–36（左边距 19）；
  页脚印刷页码 y≈684–698（左右交替）；
  水印「仅供个人学习使用，未经授权不得另做他用」y≈715–733。
  故正文区 BOX=(26, 40, 496, 680)；pdf 页 = 印刷页 + 5（印刷 2 页 = pdf 7 页）。

用法：
    python scripts/gen_chn_pages.py chn-g1a
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW_PRIM = ROOT / "raw_material/elementary-school/chinese"
RAW_JR = ROOT / "raw_material/junior-high-school/chinese"
DER = ROOT / "data/derived/chn"
SEC_DIR = ROOT / "data/sections"
IMG_ROOT = ROOT / "output/web/prim/chn"
IMG_ROOT_JR = ROOT / "output/web/jr/chn"

BOX = (26, 40, 496, 680)

# 教材单元号（中文）→ 阿拉伯；节号前缀跟教材单元号走，不跟「第几个单元」的序号
NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
       "七": 7, "八": 8, "九": 9, "十": 10}

# 人教 2024 版小学语文 12 册版式一致（页 521.6×737pt，页 = 印刷页 + 5），
# 偏移由 data/derived/chn/<book>/lessons/*.json 的 pdf_pages 与 printed_start 实测一致（12 册全为 5）。
BOOKS = {
    "chn-g1a": {"cn": "一年级上册", "pdf": "人教版_义务教育教科书·语文_一年级上册.pdf", "off": 5},
    "chn-g1b": {"cn": "一年级下册", "pdf": "人教版_义务教育教科书·语文_一年级下册.pdf", "off": 5},
    "chn-g2a": {"cn": "二年级上册", "pdf": "人教版_义务教育教科书·语文_二年级上册.pdf", "off": 5},
    "chn-g2b": {"cn": "二年级下册", "pdf": "人教版_义务教育教科书·语文_二年级下册.pdf", "off": 5},
    "chn-g3a": {"cn": "三年级上册", "pdf": "人教版_义务教育教科书·语文_三年级上册.pdf", "off": 5},
    "chn-g3b": {"cn": "三年级下册", "pdf": "人教版_义务教育教科书·语文_三年级下册.pdf", "off": 5},
    "chn-g4a": {"cn": "四年级上册", "pdf": "人教版_义务教育教科书·语文_四年级上册.pdf", "off": 5},
    "chn-g4b": {"cn": "四年级下册", "pdf": "人教版_义务教育教科书·语文_四年级下册.pdf", "off": 5},
    "chn-g5a": {"cn": "五年级上册", "pdf": "人教版_义务教育教科书·语文_五年级上册.pdf", "off": 5},
    "chn-g5b": {"cn": "五年级下册", "pdf": "人教版_义务教育教科书·语文_五年级下册.pdf", "off": 5},
    "chn-g6a": {"cn": "六年级上册", "pdf": "人教版_义务教育教科书·语文_六年级上册.pdf", "off": 5},
    "chn-g6b": {"cn": "六年级下册", "pdf": "人教版_义务教育教科书·语文_六年级下册.pdf", "off": 5},
    "chn-g7a": {"cn": "七年级上册", "pdf": "人教版_义务教育教科书·语文_七年级上册.pdf", "off": 7},
    "chn-g7b": {"cn": "七年级下册", "pdf": "人教版_义务教育教科书·语文_七年级下册.pdf", "off": 7},
    "chn-g8a": {"cn": "八年级上册", "pdf": "人教版_义务教育教科书·语文_八年级上册.pdf", "off": 7},
    "chn-g8b": {"cn": "八年级下册", "pdf": "人教版_义务教育教科书·语文_八年级下册.pdf", "off": 7},
    "chn-g9a": {"cn": "九年级上册", "pdf": "人教版_义务教育教科书·语文_九年级上册.pdf", "off": 7},
    "chn-g9b": {"cn": "九年级下册", "pdf": "人教版_义务教育教科书·语文_九年级下册.pdf", "off": 7},
}


def page_image(page, img_dir: Path, name: str):
    pix = page.get_pixmap(clip=fitz.Rect(*BOX), matrix=fitz.Matrix(2.6, 2.6))
    f = img_dir / name
    pix.save(f)
    from PIL import Image
    im = Image.open(f).convert("RGB")
    im.quantize(256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(f, optimize=True)


def unit_prefix(name: str, gi: int) -> str:
    """组名 → 节号前缀：第一单元·识字 → 1；入学教育 → 0；附录·字表与表 → 9。"""
    if name.startswith("第"):
        for i, ch in enumerate(name):
            if ch == "单":
                break
            if ch in NUM:
                return str(NUM[ch])
    if "入学" in name:
        return "0"
    # 六下的「古诗词诵读」是书末诵读层，toc 里排在最前且原始页码抽成 1（与第一单元 1.1 撞号），
    # 归到附录前缀 9，避免两节共用一个节号。
    if "古诗词" in name:
        return "9"
    if "附录" in name:
        return "9"
    return str(gi)


def build_book(book: str):
    conf = BOOKS[book]
    jr = book.split("-g")[1][0] in "789"
    raw = RAW_JR if jr else RAW_PRIM
    pdf = raw / conf["pdf"]
    if not pdf.exists():
        raise SystemExit(f"缺 PDF：{pdf}")
    doc = fitz.open(pdf)
    toc = json.loads((DER / book / "toc.json").read_text(encoding="utf-8"))
    off = conf["off"]

    # 页图口径：`<stage>/chn/<book>/img/*.png` —— img 下直接就是图，不再套一层册名目录。
    img_dir = (IMG_ROOT_JR if jr else IMG_ROOT) / book / "img"
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.png"):
        f.unlink()

    sections, toc_html = [], []
    for gi, g in enumerate(toc, 1):
        pre = unit_prefix(g["name"], gi)
        chapter = g["name"]
        items, counters = [], {"n": 0, "r": 0, "b": 0}
        for les in g["lessons"]:
            part = les.get("id_part") or ""
            if part.startswith("r"):
                counters["r"] += 1
                no = f"{pre}.r" if counters["r"] == 1 else f"{pre}.r{counters['r']}"
            elif part.startswith("b"):
                counters["b"] += 1
                no = f"{pre}.b" if counters["b"] == 1 else f"{pre}.b{counters['b']}"
            else:
                counters["n"] += 1
                no = f"{pre}.{counters['n']}"

            a, b = les["page"], les.get("page_end") or les["page"]
            blocks = []
            for i, printed in enumerate(range(a, b + 1), 1):
                page = doc[printed + off - 1]
                fn = f"{book}-{no.replace('.', '-')}-{i}.png"
                page_image(page, img_dir, fn)
                blocks.append({"kind": "fig", "src": f"img/{fn}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            sections.append({
                "no": no, "title": les["title"], "chapter": chapter,
                "meta": f"{conf['cn']} · {chapter} · 教材 第 {a}–{b} 页",
                "footer": f"{chapter}（教材第 {a}–{b} 页）",
                "blocks": blocks,
            })
            items.append({"no": no, "title": les["title"],
                          "href": f"{book}-{no.replace('.', '-')}.html"})
        if items:
            toc_html.append({"ch": chapter, "em": f"{len(items)} 课", "items": items})

    out = {
        "book_id": book,
        "subject_stage": "chn.jhs" if jr else "chn.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "初中语文" if jr else "小学语文",
        "book_label": "人教版 · " + conf["cn"],
        "out_dir": f"output/web/{'jr' if jr else 'prim'}/chn/{book}",
        "footer": f"内容取自人教版语文{conf['cn']}，按教材原页整页还原（拼音、田字格、插图原样）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "toc": toc_html,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")

    # 单元页码范围（语文索引里没有这一格，按课表补上；闸门与单元页都要用）
    ki_path = DER / book / "knowledge_index.json"
    ki = json.loads(ki_path.read_text(encoding="utf-8"))
    rng = {}
    for g in toc:
        pgs = [(l["page"], l.get("page_end") or l["page"]) for l in g["lessons"]]
        rng[g["name"]] = [min(p[0] for p in pgs), max(p[1] for p in pgs)]
    for u in ki["units"]:
        if u.get("name") in rng:
            u["pages"] = {"printed_start": rng[u["name"]][0], "printed_end": rng[u["name"]][1]}
    ki_path.write_text(json.dumps(ki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    npg = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc_html)} 单元 / {len(sections)} 课 / {npg} 页图")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["chn-g1a"]:
        build_book(b)
