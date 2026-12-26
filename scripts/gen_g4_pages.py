# -*- coding: utf-8 -*-
"""四/五/六年级：整页还原模式（每节按教材原页整页贴出 + 图注页码）。

为什么不用「重排正文 + 局部裁图」：四上起正文里竖式、数位表、量角器刻度都是矢量化排版，
16pt 数字行、表格线、气泡各自成块，重排会把竖式拆成「3 4 3 / × / 2 3」这样一串碎片。
这一档统一改成「一页一图」，保住竖式与表格的原样；节标题与分节仍按教材标题切。

用法：
    python scripts/gen_g4_pages.py math-g4a
    python scripts/gen_g4_pages.py math-g4b
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_g4_sections as g4   # 复用标题识别、页范围、编号逻辑

ROOT = HERE.parent
CN, RAW, DER, SEC_DIR, IMG_ROOT = g4.CN, g4.RAW, g4.DER, g4.SEC_DIR, g4.IMG_ROOT
epm = g4.epm
esc = g4.esc

# 正文区（去掉页眉装订线与页底水印）
BOX = (44, 34, 486, 690)


def page_image(page, img_dir: Path, name: str):
    pix = page.get_pixmap(clip=fitz.Rect(*BOX), matrix=fitz.Matrix(2.6, 2.6))
    f = img_dir / name
    pix.save(f)
    from PIL import Image
    im = Image.open(f).convert("RGB")
    im.quantize(256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(f, optimize=True)


def sections_of_unit(doc, u, off):
    """返回 [(title, [(printed, page_obj)])]；练习页不计入。"""
    start, end = u.get("pdf_page"), u.get("pdf_end")
    out, cur, skip = [], None, False
    for pno in range(start, end + 1):
        page = doc[pno - 1]
        printed = pno - off
        if "目录" in page.get_text("text"):
            continue
        titles = [t for t in g4.section_of_lines(epm.page_lines(page))[0]]
        # 大字号算式（竖式、运算式）不是标题：标题至少含 3 个汉字
        titles = [l for l in titles if len(epm.re.findall(r"[\u4e00-\u9fff]", l[5])) >= 3]
        for l in titles:
            t = epm.re.sub(r"\s+", "", l[5])
            t = epm.re.sub(r"^\d+\.\s*", "", t)
            if t in ("目录", "后记") or t in set("一二三四五六七八九十"):
                continue
            if epm.RE_PRACTICE.match(t):
                skip = True
                continue
            skip = False
            cur = {"title": t, "pages": []}
            out.append(cur)
        if cur is None:
            cur = {"title": u["name"], "pages": []}
            out.append(cur)
        if skip:
            continue
        if not cur["pages"] or cur["pages"][-1][0] != printed:
            cur["pages"].append((printed, page))
    return [(s["title"], s["pages"]) for s in out if s["pages"]]


def build_book(book: str):
    pdf = next(RAW.glob(f"*{CN[book[5:]]}*.pdf"), None)
    if pdf is None:
        raise SystemExit(f"缺 PDF：{book}")
    doc = fitz.open(pdf)
    units = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))["units"]
    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.png"):
        f.unlink()

    off = units[0]["pdf_page"] - units[0]["page"]   # 印刷页 = pdf页 - off
    sections, toc = [], []
    ci = 0
    for u in units:
        if not u.get("pdf_page") or not u.get("pdf_end"):
            continue
        secs = sections_of_unit(doc, u, off)
        # 单元扉页（只有 1 页、标题就是单元名）不单独成节
        secs = [s for s in secs if not (s[0] == u["name"] and len(s[1]) == 1)]
        # 只占 1 页的小标题并进上一节（整理和复习/小讲堂/自我评价/数学广角除外）
        keep_alone = ("整理和复习", "整理复习", "小讲堂", "自我评价", "数学广角")
        merged = []
        for title, pages in secs:
            if (merged and len(pages) == 1
                    and not any(k in title for k in keep_alone)):
                merged[-1] = (merged[-1][0], merged[-1][1] + pages)
            else:
                merged.append((title, pages))
        secs = merged
        if not secs:
            continue
        ci += 1
        chapter = (f"第{u['no_cn']}单元 " if u.get("no") else "") + u["name"]
        items = []
        for k, (title, pages) in enumerate(secs, 1):
            no = f"{ci}.{k}"
            blocks = []
            for i, (printed, page) in enumerate(pages, 1):
                name = f"{book}-{no.replace('.', '-')}-{i}.png"
                page_image(page, img_dir, name)
                blocks.append({"kind": "fig", "src": f"img/{book}/{name}", "w": 100,
                               "alt": f"教材第 {printed} 页",
                               "cap": f"教材第 {printed} 页"})
            sections.append({"no": no, "title": title, "chapter": chapter,
                             "meta": f"{CN[book[5:]]} · {u['name']} · 教材 第 {pages[0][0]}–{pages[-1][0]} 页",
                             "footer": f"{chapter}（教材第 {pages[0][0]}–{pages[-1][0]} 页）",
                             "blocks": blocks})
            items.append({"no": no, "title": title,
                          "href": f"{book}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(items)} 节", "items": items})

    out = {
        "book_id": book,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "小学数学",
        "book_label": "人教版 · " + CN[book[5:]],
        "out_dir": f"output/web/prim/math/{book}",
        "footer": f"内容取自人教版数学{CN[book[5:]]}，按教材原页整页还原（保留竖式与表格原样）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    npg = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 节 / {npg} 页图")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["math-g4a"]:
        build_book(b)
