# -*- coding: utf-8 -*-
"""把《义务教育数学课程标准（2022年版）》扫描页 OCR 成带坐标的文本行。

源文件是扫描件（189 页全是图，没有文本层），`raw_material/义务教育数学课程标准_2022 年版.pdf.crdownload`
只是浏览器没收尾的扩展名，文件本身完整。这里只做「页 → 行（含 x0/y0）」，
段落与条目的切分交给 `build_curriculum_std.py`——OCR 不猜结构，切分单独一层，改口径不用重跑 OCR。

产物：
  data/cache/kb/pages/p{idx}.png    渲染页（200 dpi，够小又够清）
  data/cache/kb/ocr/p{idx}.json     [{x0,y0,x1,y1,txt,score}, ...] 按 y 排序
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
_RM = os.path.join(ROOT, "raw_material")
PDF = next(os.path.join(_RM, f) for f in sorted(os.listdir(_RM))
           if f.startswith("义务教育数学课程标准_2022"))
PAGES = os.path.join(ROOT, "data", "cache", "kb", "pages")
OCRD = os.path.join(ROOT, "data", "cache", "kb", "ocr")
DPI = 200

# 书页 = PDF 索引 - 6（书 p.34 落在 PDF 第 40 页，已核）。
# 学段目标 11–15 / 小学课程内容 17–52 / 初中课程内容 53–79，全部走一遍。
RANGES = [(11, 15), (17, 79)]


def idx_of(book_page):
    return book_page + 6


def main():
    import pymupdf
    from rapidocr_onnxruntime import RapidOCR

    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(OCRD, exist_ok=True)
    doc = pymupdf.open(PDF)
    eng = RapidOCR()
    todo = []
    for a, b in RANGES:
        for bp in range(a, b + 1):
            todo.append(bp)
    print("待处理 %d 页（书页 %s）" % (len(todo), ", ".join(str(x) for x in todo[:3]) + " …"))
    for n, bp in enumerate(todo, 1):
        idx = idx_of(bp)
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
