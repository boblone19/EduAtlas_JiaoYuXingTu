# -*- coding: utf-8 -*-
"""按 data/sections/<book>.crops.json 重出插画（用于图片目录丢失/搬家时）。

用法：python scripts/recrop_from_crops.py math-g3a [math-g3b ...]
crops.json 里已有 page（印刷页码）、rect（pt）、out（文件名），
直接以 DPI_ZOOM 重渲染并量化，不再做几何推断。
"""
import json
import sys
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDFS = {
    "math-g1a": "人教版_义务教育教科书·数学_一年级上册.pdf",
    "math-g1b": "人教版_义务教育教科书·数学_一年级下册.pdf",
    "math-g2a": "人教版_义务教育教科书·数学_二年级上册.pdf",
    "math-g2b": "人教版_义务教育教科书·数学_二年级下册.pdf",
    "math-g3a": "人教版_义务教育教科书·数学_三年级上册.pdf",
    "math-g3b": "人教版_义务教育教科书·数学_三年级下册.pdf",
}
OFFSET = {"math-g1a": 5, "math-g1b": 5, "math-g2a": 5, "math-g2b": 5,
          "math-g3a": 5, "math-g3b": 5}
ZOOM = 3.2


def run(book_id: str):
    crops_p = ROOT / "data/sections" / f"{book_id}.crops.json"
    if not crops_p.exists():
        raise SystemExit(f"缺 {crops_p}")
    pdf = ROOT / "raw_material/elementary-school/mathematics" / PDFS[book_id]
    out_dir = ROOT / "output/web/prim/math" / book_id / "img" / book_id
    out_dir.mkdir(parents=True, exist_ok=True)
    crops = json.loads(crops_p.read_text(encoding="utf-8"))
    doc = pymupdf.open(pdf)
    for c in crops:
        if "page" in c:
            pdf_page, rect, name, out = (c["page"] + OFFSET[book_id] - 1,
                                         c["rect"], c["out"], c["out"])
        else:                       # 三上一类：name + pdf(1-based) + rect
            pdf_page, rect, name = c["pdf"] - 1, c["rect"], c["name"]
            out = name if name.endswith(".png") else name + ".png"
        pg = doc[pdf_page]
        r = pymupdf.Rect(*rect)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM), clip=r)
        f = out_dir / out
        pix.save(f)
        im = Image.open(f).convert("RGB")
        im.quantize(256, method=Image.MEDIANCUT,
                    dither=Image.FLOYDSTEINBERG).save(f, optimize=True)
    print(book_id, "重出图", len(crops), "张 →", out_dir.relative_to(ROOT))


if __name__ == "__main__":
    for b in sys.argv[1:]:
        run(b)
