# -*- coding: utf-8 -*-
"""抽查 2025 修订版某几页的 OCR 结果（按**书页**给，不是 PDF 索引）。

用法：python scripts\\kb2025_probe.py 57 63 --dpi=300
用于核对 `build_curriculum_std_2025.py` 的切分：某条到底有没有、被切到哪去了，打出来看最快。
书页 → PDF 索引 的偏移见 `kb_ocr_pages_2025.py` 的 OFFSET（2025 版为 2）。
"""
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDF = os.path.join(ROOT, "data", "cache", "kb2025", "raw", "kb2025.pdf")
TMP = os.path.join(ROOT, "data", "cache", "kb2025", "probe")
OFFSET = 2

pages, dpi = [], 300
for a in sys.argv[1:]:
    if a.startswith("--dpi"):
        dpi = int(a.split("=")[1])
    else:
        pages.append(int(a))


def main():
    import pymupdf
    from rapidocr_onnxruntime import RapidOCR

    os.makedirs(TMP, exist_ok=True)
    doc = pymupdf.open(PDF)
    print("总页数", doc.page_count)
    eng = RapidOCR()
    for bp in pages or [1, 2]:
        png = os.path.join(TMP, "p%d_%d.png" % (bp, dpi))
        doc[bp + OFFSET].get_pixmap(dpi=dpi).save(png)
        res, _ = eng(png)
        rows = sorted([[int(min(p[1] for p in box)), int(min(p[0] for p in box)), txt.strip()]
                       for box, txt, sc in res or []])
        print("\n===== 书页 %d @ %d dpi：%d 行 =====" % (bp, dpi, len(rows)))
        for y, x, t in rows:
            print("%5d %5d  %s" % (y, x, t))


if __name__ == "__main__":
    main()
