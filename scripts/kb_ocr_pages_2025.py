# -*- coding: utf-8 -*-
"""把《义务教育数学课程标准 日常修订版（2022年版2025年修订）》扫描页 OCR 成带坐标的文本行。

与 `kb_ocr_pages.py`（2022 版）同一套口径，只换源文件、页码与产物目录，方便两版逐条对齐：
  · 2025 版 PDF 186 页；书页 = PDF 索引 - 2（已核：PDF 第 16 页页脚「14」、第 17 页页脚「15」）
  · 2022 版 PDF 189 页；书页 = PDF 索引 - 6
产物：
  data/cache/kb2025/pages/p{书页}.png
  data/cache/kb2025/ocr/p{书页}.json
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDF = os.path.join(ROOT, "data", "cache", "kb2025", "raw", "kb2025.pdf")
BASE = os.path.join(ROOT, "data", "cache", "kb2025")
PAGES = os.path.join(BASE, "pages")
OCRD = os.path.join(BASE, "ocr")
DPI = 300   # 2022 版用 200 dpi。2025 版实测：200 dpi 会漏整行（书页 33），300 dpi 基本可用；400 dpi 反而把相邻行并成一条、主题切不开，故停在 300
OFFSET = 2
# 目录（2025 版第 1–2 页原件已核）：四、课程内容 16；小学 17（数与代数 17 / 图形与几何 27 /
# 统计与概率 36 / 综合与实践 42）；初中 53（53 / 62 / 73 / 76）；学业质量 80。
RANGES = [(17, 78)]


def main():
    import pymupdf
    from rapidocr_onnxruntime import RapidOCR

    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(OCRD, exist_ok=True)
    doc = pymupdf.open(PDF)
    eng = RapidOCR()
    todo = [bp for a, b in RANGES for bp in range(a, b + 1)]
    print("待处理 %d 页（书页 %d–%d）" % (len(todo), todo[0], todo[-1]))
    for n, bp in enumerate(todo, 1):
        idx = bp + OFFSET
        png = os.path.join(PAGES, "p%d.png" % bp)
        out = os.path.join(OCRD, "p%d.json" % bp)
        if not os.path.exists(png):
            doc[idx].get_pixmap(dpi=DPI).save(png)
        if os.path.exists(out):
            continue
        res, _ = eng(png)
        rows = []
        for box, txt, sc in res or []:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            rows.append({"x0": round(min(xs), 1), "y0": round(min(ys), 1),
                         "x1": round(max(xs), 1), "y1": round(max(ys), 1),
                         "txt": txt.strip(), "score": round(float(sc), 3)})
        rows.sort(key=lambda r: r["y0"])
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"book_page": bp, "pdf_index": idx, "lines": rows}, f, ensure_ascii=False)
        avg = sum(r["score"] for r in rows) / len(rows) if rows else 0
        print("[%d/%d] 书页 %d：%d 行，均分 %.2f" % (n, len(todo), bp, len(rows), avg))


if __name__ == "__main__":
    main()


