# -*- coding: utf-8 -*-
"""小学数学教材图「不可见文本层」生成器（样板：math-g1a）。

数学 PDF 自带文字层，但小学节页主体是按 data/sections/<book>.crops.json 裁切的教材整页图
（竖式、气泡、情境文字都烧在位图里）。本脚本按 crops.json 记录的最终裁切矩形，把 PDF 字符级
bbox 归一化到图片坐标，产出与 scripts/gen_chn_textlayer.py 同 schema 的
data/derived/math/<book>/pages_text.json，供 section_page.text_layer() 在图上叠透明可选文字：
视觉不变，但可拖选、复制、Ctrl+F、被读屏读取，打印时透明。

只做坐标映射，不做阅读顺序重建：分数/竖式在 PDF 文字层里是错位碎片（如 1/21/2），逐字定位保证
「所见位置即可选中」，但复制出来的字符顺序可能乱（已知边界，不与公式结构化混做）。

用法：
  python scripts/gen_math_textlayer.py --book math-g1a --only 2.1 --report
  python scripts/gen_math_textlayer.py --book math-g1a --only 2.1
"""
import argparse
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
MATH_PDF_DIR = ROOT / "raw_material/elementary-school/mathematics"
DERIVED = ROOT / "data/derived/math"

# book_id 末段（g1a…g6b）→ 教材册名，用于定位 PDF。后续册适配时在此补映射。
GRADE_NAME = {
    "g1a": "一年级上册", "g1b": "一年级下册",
    "g2a": "二年级上册", "g2b": "二年级下册",
    "g3a": "三年级上册", "g3b": "三年级下册",
    "g4a": "四年级上册", "g4b": "四年级下册",
    "g5a": "五年级上册", "g5b": "五年级下册",
    "g6a": "六年级上册", "g6b": "六年级下册",
}

# 页眉/页脚/水印：即便落在裁切窗内也整 span 丢弃（正常它们在窗外，中心过滤已挡一层）。
BAD_SPAN = ("仅供个人学习", "未经授权", "人民教育出版社")


def pdf_for(book: str) -> Path:
    tag = book.split("-")[-1]
    grade = GRADE_NAME.get(tag)
    if not grade:
        raise SystemExit(f"未配置 {book} 的册名映射，请在 GRADE_NAME 补 {tag}")
    hits = list(MATH_PDF_DIR.glob(f"*{grade}.pdf"))
    if not hits:
        raise SystemExit(f"找不到 {grade} PDF：{MATH_PDF_DIR}")
    return hits[0]


def build_page(page, crop: dict, pdf_no=None):
    """一张教材裁图 → 一页 textlayer。坐标全部相对 crop.rect（即最终出图的 PDF 裁切框）。

    g3 区域裁图可能只有 pdf（g3a name 清单）或只有 page（g3b，pdf 由 page+5 推），
    故 pdf/page 都允许缺失，仅用于记录元数据。
    """
    kx0, ky0, kx1, ky1 = crop["rect"]
    kw, kh = kx1 - kx0, ky1 - ky0
    seen: set[tuple] = set()
    chars: list[dict] = []
    dropped_spans = 0
    dup = 0

    data = page.get_text("rawdict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                # 注意：rawdict 的 span 没有聚合 text 字段，只有 chars，需自行拼接。
                chars0 = span.get("chars", [])
                stext = "".join(c.get("c", "") for c in chars0)
                if not stext.strip():
                    continue
                if any(w in stext for w in BAD_SPAN):
                    dropped_spans += 1
                    continue
                # 几何包含统一放到字符级按「字符中心」判定：区域裁图（g3）常只取一页的一小块，
                # 一个 span 会横跨区域边界，按 span 中心整段丢弃会误删区内的字；而整页裁图时
                # 字符级判定同样能挡住窗外的页眉/页脚/水印。不能用 bbox 严格包含——Khmer 等
                # 数字字体的 bbox 上下溢出，会误删图内大字。
                size = float(span.get("size", 12))
                for ch in chars0:
                    c = ch.get("c", "")
                    if not c or c.isspace():
                        continue
                    x0, y0, x1, y1 = ch["bbox"]
                    ccx, ccy = (x0 + x1) / 2, (y0 + y1) / 2
                    if not (kx0 - 1 <= ccx <= kx1 + 1 and ky0 - 2 <= ccy <= ky1 + 2):
                        continue
                    key = (round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1), c)
                    if key in seen:
                        # 部分 PDF 有完全重叠的隐藏重复文字层（如 p14 标题出现两次），去重。
                        dup += 1
                        continue
                    seen.add(key)
                    chars.append({
                        "t": c,
                        "x": (x0 - kx0) / kw,
                        "y": (y0 - ky0) / kh,
                        "w": max(0.004, (x1 - x0) / kw),
                        "h": max(0.004, (y1 - y0) / kh),
                        "s": round(size, 2),
                        # sw = 字号相对框宽：消费端用 font-size: sw*100 cqw，与图片同缩放。
                        "sw": round(size / kw, 5),
                        "k": "text",
                        "f": "sans",
                        "_cy": (y0 + y1) / 2,
                        "_cx": (x0 + x1) / 2,
                    })

    # 按视觉行聚类（仅用于组织 lines；section_page.text_layer 会平铺所有 runs 绝对定位）。
    chars.sort(key=lambda r: (r["_cy"], r["_cx"]))
    rows: list[dict] = []
    for r in chars:
        hit = None
        for row in rows:
            if abs(r["_cy"] - row["cy"]) <= max(3.0, 0.55 * r["s"]):
                hit = row
                break
        if hit is None:
            rows.append({"cy": r["_cy"], "n": 1, "runs": [r]})
        else:
            hit["runs"].append(r)
            hit["cy"] = (hit["cy"] * hit["n"] + r["_cy"]) / (hit["n"] + 1)
            hit["n"] += 1

    out_lines = []
    for row in rows:
        runs = sorted(row["runs"], key=lambda r: r["_cx"])
        xs = [r["x"] for r in runs]
        ys = [r["y"] for r in runs]
        xe = [r["x"] + r["w"] for r in runs]
        ye = [r["y"] + r["h"] for r in runs]
        for r in runs:
            r.pop("_cy", None)
            r.pop("_cx", None)
        out_lines.append({
            "x": min(xs), "y": min(ys),
            "w": max(xe) - min(xs), "h": max(ye) - min(ys),
            "runs": runs,
        })

    page_rec = {"pdf": pdf_no if pdf_no is not None else crop.get("pdf"),
                "printed": crop.get("page"), "lines": out_lines}
    return page_rec, len(chars), dropped_spans, dup


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="math-g1a")
    ap.add_argument("--only", default=None, help="只处理某一节（如 2.1）；默认全部 crops")
    ap.add_argument("--report", action="store_true", help="只打印统计，不写 JSON")
    args = ap.parse_args()

    crops_p = ROOT / "data/sections" / f"{args.book}.crops.json"
    crops = json.loads(crops_p.read_text(encoding="utf-8"))
    if args.only:
        crops = [c for c in crops if c.get("section") == args.only]
    if not crops:
        raise SystemExit(f"crops 中没有匹配 {args.only!r} 的记录：{crops_p}")

    pdf = pdf_for(args.book)
    doc = pymupdf.open(pdf)
    pages: dict[str, dict] = {}
    figs: dict[str, dict] = {}
    # 同一印刷页被多张区域图共享时（g3 区域裁图），pages 按页码会互相覆盖；
    # 这类册只走 figs（按图片文件名）。先统计每页 crop 数。
    page_count: dict = {}
    for c in crops:
        if c.get("page") is not None:
            page_count[c["page"]] = page_count.get(c["page"], 0) + 1
    tot_chars = tot_drop = tot_dup = 0
    for crop in crops:
        pdf_no = crop.get("pdf")
        if not pdf_no and crop.get("page") is not None:
            pdf_no = crop["page"] + 5  # 全套 PDF 印刷页→PDF 页偏移 +5（g3b 旧 crops 无 pdf）
        page = doc[pdf_no - 1]
        rec, n, drop, dup = build_page(page, crop, pdf_no)
        if crop.get("page") is not None and page_count[crop["page"]] == 1:
            pages[str(crop["page"])] = rec
        # g1-g2/g3b 用 out（文件名），g3a 区域清单用 name（可不带扩展名）。
        out_name = crop.get("out") or crop.get("name")
        if out_name:
            figs[Path(out_name).stem] = rec
        tot_chars += n
        tot_drop += drop
        tot_dup += dup
        pg = crop.get("page", "-")
        print(f"  p{str(pg):>3} pdf{pdf_no:>3} "
              f"lines={len(rec['lines']):3d} chars={n:4d} dropSpan={drop} dup={dup}"
              + (f" fig={Path(out_name).stem}" if out_name else ""))
    print(f"合计 {len(crops)} 图，字符 {tot_chars}，丢弃 span {tot_drop}，去重 {tot_dup}；"
          f"pages={len(pages)} figs={len(figs)}")

    if args.report:
        return

    out_p = DERIVED / args.book / "pages_text.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "book": args.book,
        "pages": {},
        "figs": {},
        "pdf": str(pdf.relative_to(ROOT)).replace("\\", "/"),
        "off": 5,
        "box": [0, 28, 522, 696],
        "source": f"data/sections/{args.book}.crops.json",
    }
    if out_p.exists():
        old = json.loads(out_p.read_text(encoding="utf-8"))
        data["pages"] = old.get("pages", {})
        data["figs"] = old.get("figs", {})
    data["pages"].update(pages)
    data["figs"].update(figs)
    with open(out_p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("写出", out_p.relative_to(ROOT), "pages=", len(data["pages"]), "figs=", len(data["figs"]))


if __name__ == "__main__":
    main()
