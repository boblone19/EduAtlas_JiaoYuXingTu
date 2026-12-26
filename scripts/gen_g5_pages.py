# -*- coding: utf-8 -*-
"""五年级上册：整页还原模式（一节 = 连续若干张教材原页整页图）。

五上版式：正文 12pt，课时标题 16pt（首行、靠左 x≈90–114、y 50–340），
页眉是手写体「人民教育出版社」、页脚是「印刷页码 + 单元名」与「仅供个人学习…」水印，
所以正文区上界抬到 46、下界收到 675，把三样都切掉。

用法：python scripts/gen_g5_pages.py math-g5a
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g4_pages as G   # 复用 page_image / esc / 路径常量

ROOT = HERE.parent
CN = G.CN
RAW, DER, SEC_DIR, IMG_ROOT = G.RAW, G.DER, G.SEC_DIR, G.IMG_ROOT

BOX = (40, 46, 486, 675)
SKIP_TITLE = re.compile(r"^(练习[一二三四五六七八九十百\d]+|仅供个人学习)")
CJK = re.compile(r"[\u4e00-\u9fff]")


def page_titles(page):
    """一页上的课时标题（16pt、靠左、上半页、汉字≥3）。"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if not t:
                continue
            sz = max(s["size"] for s in l["spans"])
            if not (15.5 <= sz <= 17.5):
                continue
            x0, y0 = l["bbox"][0], l["bbox"][1]
            if x0 > 200 or not (45 <= y0 <= 400):
                continue
            if len(CJK.findall(t)) < 2 or t.endswith("。"):
                continue
            if SKIP_TITLE.match(t):
                continue
            if len(t) > 20:
                continue
            out.append((y0, x0, t))
    out.sort()
    return [t for _, _, t in out]


def page_image(page, img_dir: Path, name: str):
    pix = page.get_pixmap(clip=fitz.Rect(*BOX), matrix=fitz.Matrix(2.6, 2.6))
    f = img_dir / name
    pix.save(f)
    from PIL import Image
    im = Image.open(f).convert("RGB")
    im.quantize(256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(f, optimize=True)


def build_book(book: str):
    pdf = next(RAW.glob(f"*数学_{CN[book[5:]]}.pdf"), None) or next(RAW.glob(f"*{CN[book[5:]]}*.pdf"), None)
    if pdf is None:
        raise SystemExit(f"缺 PDF：{book}")
    doc = fitz.open(pdf)
    units = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))["units"]
    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.png"):
        f.unlink()

    off = units[0]["pdf_page"] - units[0]["page"]
    sections, toc, ci = [], [], 0
    for u in units:
        if not u.get("pdf_page") or not u.get("pdf_end"):
            continue
        cur = None
        secs = []
        for pno in range(u["pdf_page"], u["pdf_end"] + 1):
            page = doc[pno - 1]
            ts = page_titles(page)
            if ts:
                cur = {"title": ts[0], "pages": []}
                secs.append(cur)
            if cur is None:
                cur = {"title": u["name"], "pages": []}
                secs.append(cur)
            cur["pages"].append((pno - off, page))
        # 单页小标题并入上一节（整理和复习/自我评价/数学广角 等除外）
        keep = ("整理和复习", "整理复习", "自我评价", "数学广角", "应用提升", "设计图案", "探秘", "格点", "密铺")
        merged = []
        for s in secs:
            if merged and len(s["pages"]) == 1 and not any(k in s["title"] for k in keep):
                merged[-1]["pages"] += s["pages"]
            else:
                merged.append(s)
        secs = [s for s in merged if not (s["title"] == u["name"] and len(s["pages"]) == 1)]
        # 单元扉页（≤2 页、标题就是单元名）：并进下一节，不单独占一节；
        # 整单元没有课时标题时（如五单元、七单元页面标题是矢量轮廓），保留单元名成节
        if len(secs) > 1 and secs[0]["title"] == u["name"] and len(secs[0]["pages"]) <= 2:
            secs[1]["pages"] = secs[0]["pages"] + secs[1]["pages"]
            secs = secs[1:]
        if not secs:
            continue
        ci += 1
        chapter = (f"第{u['no_cn']}单元 " if u.get("no") else "") + u["name"]
        items = []
        for k, s in enumerate(secs, 1):
            no = f"{ci}.{k}"
            blocks = []
            for i, (printed, page) in enumerate(s["pages"], 1):
                name = f"{book}-{no.replace('.', '-')}-{i}.png"
                page_image(page, img_dir, name)
                blocks.append({"kind": "fig", "src": f"img/{book}/{name}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            a, b = s["pages"][0][0], s["pages"][-1][0]
            sections.append({
                "no": no, "title": s["title"], "chapter": chapter,
                "meta": f"{CN[book[5:]]} · {u['name']} · 教材 第 {a}–{b} 页",
                "footer": f"{chapter}（教材第 {a}–{b} 页）",
                "blocks": blocks,
            })
            items.append({"no": no, "title": s["title"], "href": f"{book}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(items)} 节", "items": items})

    out = {
        "book_id": book,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "小学数学",
        "book_label": "人教版 · " + CN[book[5:]],
        "out_dir": f"output/web/prim/math/{book}",
        "footer": f"内容取自人教版数学{CN[book[5:]]}，按教材原页整页还原（保留竖式、表格与图例原样）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 节 / "
          f"{sum(len(s['blocks']) for s in sections)} 页图")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["math-g5a"]:
        build_book(b)
