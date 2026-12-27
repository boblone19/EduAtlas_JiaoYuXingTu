# -*- coding: utf-8 -*-
"""按裁图清单从教材 PDF 上切插图：清单在 data/sections/<book>.crops.json。

清单只写「哪一页、切哪块（pt 坐标）」，坐标由人对着版式定，脚本不猜。
这样图与页面内容可复核：改图只改清单里的四个数，重跑即可，不必碰 HTML。

用法
    python scripts/prim_crop.py math-g3a              # 切该册清单里的全部图
    python scripts/prim_crop.py math-g3a p25-road     # 只切一张

清单格式
    [{"name": "p25-road", "pdf": 25, "rect": [80, 133, 301, 252], "note": "运动场跑道"}]
    name 会变成 output/web/prim/math/<book>/img/<name>.png（图随册存放，册内文件名唯一即可）；
    节页在 <book>/ 目录下，内容层按 img/<name>.png 引用（JSON 记 .png，渲染切同名 .webp）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material/elementary-school/mathematics"
SEC = ROOT / "data/sections"
# 图随册：output/web/prim/math/<book>/img/（节页位于 <book>/，引用 img/）
IMG_ROOT = ROOT / "output/web/prim/math"

CN = {
    "g1a": "一年级上册", "g1b": "一年级下册", "g2a": "二年级上册", "g2b": "二年级下册",
    "g3a": "三年级上册", "g3b": "三年级下册", "g4a": "四年级上册", "g4b": "四年级下册",
    "g5a": "五年级上册", "g5b": "五年级下册", "g6a": "六年级上册", "g6b": "六年级下册",
}
ZOOM = 3  # 与既有节页一致：3 倍，1pt ≈ 3px


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    book = argv[1]
    only = argv[2] if len(argv) > 2 else None
    spec_path = SEC / f"{book}.crops.json"
    if not spec_path.exists():
        raise SystemExit(f"缺裁图清单：{spec_path}")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    pdf = next(RAW.glob(f"*{CN[book[5:]]}*.pdf"), None)
    if pdf is None:
        raise SystemExit(f"缺 PDF：{book}")
    doc = fitz.open(pdf)
    out = IMG_ROOT / book / "img"
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for c in spec:
        if only and c["name"] != only:
            continue
        pno = c["pdf"]
        if not 1 <= pno <= doc.page_count:
            raise SystemExit(f"{c['name']}: PDF 页 {pno} 越界（共 {doc.page_count} 页）")
        page = doc[pno - 1]
        x0, y0, x1, y1 = c["rect"]
        clip = fitz.Rect(x0, y0, x1, y1) & page.rect
        if clip.is_empty:
            raise SystemExit(f"{c['name']}: 裁图框在页外 {c['rect']}")
        pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(ZOOM, ZOOM))
        path = out / f"{c['name']}.png"
        pix.save(path)
        n += 1
        print(f'{c["name"]:<14} p{pno:<3} {pix.width}x{pix.height}  {c.get("note", "")}')
    print(f"共 {n} 张 → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv)
