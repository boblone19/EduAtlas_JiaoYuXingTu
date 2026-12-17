"""数学内容层：把一册数学教材抽成「单元 → 例题 / 做一做 / 练习」的课级 JSON。

数学和语文不是一回事：没有生字表、没有拼音、课文就是例题。
所以这一版只做**能从版面上证实**的东西——单元目录（序号/名称/起止页）、
每个单元的例题编号与所在印刷页、练习段，以及例题题干的首句摘录。
不生成算式答案、不生成「知识点讲解」，那些要么教材没印，要么需要人写。

输出
- data/derived/math/<book>/meta.json
- data/derived/math/<book>/units.json      单元目录（含例题列表）
- data/derived/math/<book>/units/<uid>.json 单单元（例题 + 练习 + 页码）

用法
    python scripts/extract_math.py math-g3a
    python scripts/extract_math.py --all
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifest.csv"
DERIVED = ROOT / "data" / "derived" / "math"

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
PRACTICE_RE = re.compile(r"^(做一做|试一试|练一练|练习\s*[一二三四五六七八九十\d]+|整理和复习|复习与关联)")
FOOTER_RE = re.compile(r"仅供个人学习使用|未经授权|人民教育出版社")


def read_manifest(book_id: str) -> dict:
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8-sig")))
    return next(r for r in rows if r["canonical_id"] == book_id)


def spans_of(page) -> list[tuple[float, float, str, float]]:
    """页内文本 span：(行中心 y, 左 x, 文本, 字号)。

    教材里有大量**重描**：同一个字在同一坐标被画两遍（课时标题、加粗的算式符号都这样）。
    不去重就会拼出「1.1.11～～ 55的认识的认识」「12÷÷2=6」这种鬼话，所以按坐标+文本去重。
    """
    out = []
    seen: set[tuple[int, int, str]] = set()
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                t = span["text"].strip()
                if not t or FOOTER_RE.search(t):
                    continue
                x0, y0, x1, y1 = span["bbox"]
                key = (round(x0), round((y0 + y1) / 2), t)
                if key in seen:
                    continue
                seen.add(key)
                out.append(((y0 + y1) / 2, x0, t, span["size"]))
    return out


def cluster_rows(spans, tol: float = 12.0) -> list[list[tuple[float, str, float, float]]]:
    """按 y 把 span 聚成视觉行，行内按 x 排序；每项保留 (x, text, y, size)。"""
    rows: list[list] = []
    for y, x, t, size in sorted(spans, key=lambda s: (s[0], s[1])):
        if rows and abs(y - rows[-1][0]) <= tol:
            rows[-1][1].append((x, t, y, size))
            rows[-1][2].append(y)
            rows[-1][0] = sum(rows[-1][2]) / len(rows[-1][2])
        else:
            rows.append([y, [(x, t, y, size)], [y]])
    return [sorted(r[1]) for r in rows]


def find_toc_page(doc) -> int | None:
    ws = re.compile(r"[\s\u2000-\u200b]")
    for pno in range(min(14, doc.page_count)):
        if "目录" in ws.sub("", doc[pno].get_text()):
            return pno
    return None


def toc_row(line: list[tuple[float, str, float, float]]) -> dict | None:
    """判断一行是否是目录条目：形如「一 | 观察物体 | 1」，也接受「曹冲称象的故事 | 31」。

    拒绝正文行的办法：名字里出现句号/问号/逗号这类句子标点，或者名字过长。
    注意「毫米、分米和千米」「认识图形（一）」是合法单元名，顿号和括号必须放行。
    """
    texts = [t for _, t, _, _ in line]
    if len(texts) < 2 or len(texts) > 4:
        return None
    if not re.fullmatch(r"\d{1,3}", texts[-1]):
        return None
    seq = None
    name_parts = []
    for t in texts[:-1]:
        if re.fullmatch(r"[一二三四五六七八九十]{1,2}", t) and seq is None and len(texts) >= 3:
            seq = CN_NUM.get(t)
            continue
        name_parts.append(t)
    name = re.sub(r"[\s\u2000-\u200b]+", "", "".join(name_parts))
    if not name or len(name) > 16 or re.search(r"[。？！，；：]", name):
        return None
    if name.endswith(("吗", "呢")):
        return None
    # 旧版目录用阿拉伯数字序号（四上「2 观察物体（二）」），会粘在名字前面
    m = re.match(r"^(\d{1,2})(?=[\u4e00-\u9fa5])", name)
    if m and seq is None:
        seq = int(m.group(1))
        name = name[m.end():]
    return {"no_cn": None if seq is None else next((k for k, v in CN_NUM.items() if v == seq), None),
            "no": seq, "name": name, "page": int(texts[-1])}


def parse_toc(doc, pno: int, offset: int) -> list[dict]:
    """目录行形如「一 | 观察物体 | 1」；综合实践单元没有序号，只有名称和页码。

    目录可能跨两页（如四下）。第二页只在「确实像目录」时才读——正文页里也有「数字｜短句」的行，
    放开读会把课文当成单元（这条曾把三上解析成 10 个单元）。
    """
    units: list[dict] = []
    for page_no in (pno, pno + 1):
        if page_no >= doc.page_count:
            break
        page_rows = [toc_row(r) for r in cluster_rows(spans_of(doc[page_no]), tol=16)]
        found = [u for u in page_rows if u]
        if page_no != pno and len(found) < 2:
            break                       # 第二页不像目录就不读
        units += found
    seen, out = set(), []
    for u in sorted(units, key=lambda u: u["page"]):
        key = (u["name"], u["page"])
        if key in seen:
            continue
        seen.add(key)
        u["pdf_page"] = min(u["page"] + offset, doc.page_count - 1)
        # 单元类别：教材目录里混着三种东西，后续知识点层要区别对待
        u["kind"] = ("review" if "复习" in u["name"]
                     else "practice" if u["no"] is None else "unit")
        out.append(u)
    return out


def detect_offset(doc) -> int:
    """印刷页码 = pdf 索引 - offset。用页脚数字投票。"""
    votes: dict[int, int] = {}
    for pno in range(4, min(doc.page_count, 30)):
        page = doc[pno]
        for span in spans_of(page):
            y, x, t, size = span
            if y > page.rect.height * 0.93 and re.fullmatch(r"\d{1,3}", t):
                off = pno - int(t)
                votes[off] = votes.get(off, 0) + 1
    return max(votes, key=votes.get) if votes else 4


def example_badges(page) -> list[tuple[float, float]]:
    """例题号外面的那圈「徽章」：一~二年级是空心圆（27px 描边），五~六年级是实心圆点（37px 填充）。

    练习题号旁边那个 14px 的小方点是题号符号，不算徽章——20px 的下限正好把它排除。
    """
    out = []
    for dr in page.get_drawings():
        r = dr["rect"]
        if r.x0 < 140 and 20 <= r.width <= 42 and 20 <= r.height <= 42 and abs(r.width - r.height) <= 8:
            out.append((r.x0, r.x1, r.y0, r.y1))
    return out


def badge_index(badges, x: float, y: float) -> int | None:
    for i, (x0, x1, y0, y1) in enumerate(badges):
        if x0 - 2 <= x <= x1 + 2 and y0 - 2 <= y <= y1 + 2:
            return i
    return None


def unit_span_blocks(doc, start_pdf: int, end_pdf: int, body: float) -> list[dict]:
    """单元区间内的「课时标题 / 例题 / 做一做 / 练习」标记，按页序。

    例题号只认**文本**号（落在徽章图形里的 1–2 位数字）。一~二年级的例题号被画成曲线、
    抽不出文本，只能靠「徽章」数量数——但一~二年级的插图里到处是 20–42px 的圆（气球、苹果、钟面），
    按图形数会把每页数出十几个假例题（试过：一上 423 个）。所以宁可少收，也不虚报。
    """
    items: list[dict] = []
    last_ex = 0
    for pno in range(start_pdf, end_pdf + 1):
        page = doc[pno]
        h = page.rect.height
        badges = example_badges(page)
        rows = cluster_rows(spans_of(page))
        for j, row in enumerate(rows):
            joined = join_row(row)
            stripped = joined.strip()

            # 课时标题：「2. 1~5的加、减法」这种，字号明显大于正文，且以「数字.」开头
            if (len(row) and row[0][3] >= body * 1.15
                    and re.match(r"^\d{1,2}\s*[.．、]\s*[0-9\u4e00-\u9fff～~]", stripped)
                    and len(stripped) <= 24):
                m2 = re.match(r"^(\d{1,2})\s*[.．、]\s*(.+)$", stripped)
                title = re.sub(r"\s*([～~])\s*", r"\1", m2.group(2).strip())
                items.append({"kind": "section", "label": m2.group(1).strip(),
                              "text": title, "page": pno})
                continue

            m = PRACTICE_RE.match(stripped)
            if m:
                label = m.group(1).replace(" ", "")
                items.append({"kind": "practice",
                              "block": "review" if "复习" in label else
                                       "exercise" if label.startswith("练习") or label == "练一练" else "try",
                              "label": label, "page": pno, "text": stripped[:60]})
                continue

            # 例题号：数字落在徽章图形里（练习题号只是紧挨着色点，不会落进去）。
            # 再加一道序号门：例题号必须接着上一个往下数（或在课时开头重新从 1 起），
            # 这样统计图里「65」这类写在圆圈里的数字就不会被当成例题（见 D-026）。
            for i, (x, t, y, size) in enumerate(row):
                if not re.fullmatch(r"\d{1,2}", t):
                    continue
                if badge_index(badges, x + size * 0.5, y) is not None:
                    n = int(t)
                    if h * 0.06 < y < h * 0.93 and 1 <= n <= 25 and (n == last_ex + 1 or n == 1):
                        last_ex = n
                        stem = join_row(row[i + 1:]) if i + 1 < len(row) else ""
                        if not stem and j + 1 < len(rows):
                            stem = join_row(rows[j + 1])
                        items.append({"kind": "example", "label": t, "printed": True,
                                      "page": pno, "text": stem[:90]})
                break
    return items


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "--all":
        books = [f"math-g{g}{s}" for g in range(1, 7) for s in ("a", "b")]
    else:
        books = args

    for book in books:
        try:
            run_book(book)
        except Exception as exc:
            print(f"{book}: 失败 {type(exc).__name__}: {exc}")


def join_row(row, gap: float = 6.0) -> str:
    """把一行 span 拼回文本：字间紧邻的直接接上，明显隔开（表格单元格、栏目）补一个空格。

    数学版面里算式、表格单元格挨得近，硬拼会得到「218的因数有哪些」这种把例题号粘进题干的结果。
    """
    out, prev_x1 = [], None
    for x, t, _, size in row:
        if prev_x1 is not None and x - prev_x1 > gap:
            out.append(" ")
        out.append(t)
        prev_x1 = x + size * len(t) * 0.5      # 汉字半个字号一列，粗略估右边界
    return "".join(out).strip()


def run_book(book: str) -> None:
    row = read_manifest(book)
    pdf = ROOT / row["rel_path"]
    out = DERIVED / book
    (out / "units").mkdir(parents=True, exist_ok=True)
    for stale in out.glob("units/*.json"):
        stale.unlink()

    doc = pymupdf.open(pdf)
    toc_pno = find_toc_page(doc)
    if toc_pno is None:
        raise SystemExit("找不到目录页")
    offset = detect_offset(doc)
    units = parse_toc(doc, toc_pno, offset)
    if not units:
        raise SystemExit("目录解析为空")

    # 单元区间：本单元起始页 → 下一单元起始页 - 1
    for i, u in enumerate(units):
        end = (units[i + 1]["pdf_page"] - 1) if i + 1 < len(units) else doc.page_count - 1
        u["pdf_end"] = max(end, u["pdf_page"])
        u["printed_end"] = u["pdf_end"] - offset

    # 正文基准字号：全册出现最多的字号
    sizes: dict[float, int] = {}
    for pno in range(units[0]["pdf_page"], doc.page_count):
        for _, _, t, size in spans_of(doc[pno]):
            if len(t) >= 4:
                sizes[round(size, 1)] = sizes.get(round(size, 1), 0) + 1
    body = max(sizes, key=sizes.get) if sizes else 14.0

    total_ex = 0
    total_chars = 0
    for i, u in enumerate(units):
        uid = f"{book}-u{i + 1}"
        marks = unit_span_blocks(doc, u["pdf_page"], u["pdf_end"], body)
        examples = [{"label": m["label"], "printed": m["printed"], "page": m["page"] - offset,
                     "pdf_page": m["page"], "text": m.get("text", "")}
                    for m in marks if m["kind"] == "example"]
        practices = [{"label": m["label"], "block": m["block"], "page": m["page"] - offset,
                      "pdf_page": m["page"], "text": m.get("text", "")}
                     for m in marks if m["kind"] == "practice"]
        sections = [{"no": m["label"], "title": m["text"], "page": m["page"] - offset}
                    for m in marks if m["kind"] == "section"]
        total_ex += len(examples)

        # 原文按「印刷页」分段落盘，供知识点层回查（页码锚点保留）
        lines = []
        for pno in range(u["pdf_page"], u["pdf_end"] + 1):
            lines.append(f"〔p{pno - offset}〕")
            for line_row in cluster_rows(spans_of(doc[pno])):
                text = join_row(line_row)
                if text:
                    lines.append(text)
        text = "\n".join(lines)
        (out / "units" / f"{uid}.txt").write_text(text, encoding="utf-8")
        char_count = len(text.replace(" ", "").replace("\n", ""))
        total_chars += char_count

        unit = {
            "unit_id": uid,
            "book_id": book,
            "index": i + 1,
            "no_cn": u["no_cn"],
            "no": u["no"],
            "kind": u["kind"],
            "name": u["name"],
            "pages": {"printed_start": u["page"], "printed_end": u["printed_end"],
                      "pdf_start": u["pdf_page"], "pdf_end": u["pdf_end"]},
            "examples": examples,
            "practices": practices,
            "sections": sections,
            "stats": {"examples": len(examples), "practices": len(practices),
                      "sections": len(sections),
                      "pages": u["printed_end"] - u["page"] + 1, "chars": char_count},
        }
        (out / "units" / f"{uid}.json").write_text(
            json.dumps(unit, ensure_ascii=False, indent=2), encoding="utf-8")
        u["unit_id"] = uid
        u["index"] = i + 1
        u["stats"] = unit["stats"]

    meta = {
        "canonical_id": book, "subject": row["subject"], "grade": int(row["grade"]),
        "semester": row["semester"], "title": row["title"], "edition": row["edition"],
        "source_pdf": row["rel_path"], "source_sha256": row["sha256"],
        "page_count": int(row["pages"]), "page_offset": offset, "body_size": body,
        "extractor": "extract_math.py@0.2",
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "units.json").write_text(json.dumps(
        {"book_id": book, "units": units}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{book}: 目录页 pdf{pno_label(toc_pno)} · 偏移 {offset:+d} · 正文字号 {body} · "
          f"单元 {len(units)} · 例题标记 {total_ex} · 正文 {total_chars} 字")


def pno_label(pno: int) -> str:
    return str(pno)


if __name__ == "__main__":
    main()
