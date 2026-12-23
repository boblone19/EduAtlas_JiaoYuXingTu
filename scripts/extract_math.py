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

    课时标题有两种版式（D-308）：
      · 带编号「2. 1～5的加、减法」，21pt，比正文（16pt）大 1.3 倍——老规则；
      · **不带编号**，只印「9加几」「8、7、6加几」，18pt，只比正文大 1.125 倍。
    一上的「20以内的进位加法」「11～20的认识」整单元都用后一种，老规则（要求「数字.」开头）
    一条都收不到，页面上就成了「单元有课时数、左栏却没有课时」。
    补法：一个单元里**一条带编号的课时都没有**时，才按「页首 12 字以内的短标题」再扫一遍；
    有编号课时的单元不扫，免得把课时内部的小标题（「比大小」「第几」「分与合」）抬成与课时并列。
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
                title = clean_title(m2.group(2).strip())
                # 汉字少于 2 个的不是课时标题（「4. 5m」是图注/页脚残留）
                if len(re.findall(r"[\u4e00-\u9fff]", title)) >= 2:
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

    if not any(it["kind"] == "section" for it in items):
        items.extend(untitled_sections(doc, start_pdf, end_pdf, body))
    return items


# 这些字开头的是练习/复习板块，不是课时标题
TITLE_BAN = ("练一练", "做一做", "试一试", "整理和复习", "整理复习", "练习", "复习与关联",
             # 版面小栏目，5–6 年级册里和课时标题一样大，靠字号分不开，只能点名挡掉
             "复习巩固", "综合运用", "拓展提升", "成长小档案", "阅读理解", "分析解答", "回顾反思",
             "本单元结束了", "你想说些什么", "自己的表现", "附页", "讨论交流", "确定问题",
             "分析问题", "收集信息", "解决问题", "活动目标", "活动过程", "交流展示",
             "数与运算", "数量关系", "统计与概率", "数学思考", "综合与实践", "数与代数",
             "图形与几何", "数与代数")


def clean_title(s: str) -> str:
    """标题规范化：去掉「1～ 5」这类排版空格，折叠重描造成的整段重复（「认识小数认识小数」）。"""
    s = re.sub(r"\s*([～~])\s*", r"\1", s)
    s = re.sub(r"(?<=[\u4e00-\u9fff0-9～、])\s+(?=[\u4e00-\u9fff0-9～])", "", s)
    n = len(s)
    if n >= 4 and n % 2 == 0 and s[: n // 2] == s[n // 2:]:
        s = s[: n // 2]
    return s


def big_prefix(row) -> str:
    """行首与第一个字块同字号的一段。

    课时标题常和题干印在同一行（「十几减8、7、6　一共有 12个风车。」），
    整行读下来又长又串味；按字号切出前缀，才是标题本身。
    """
    if not row:
        return ""
    base = row[0][3]
    out = []
    for (_x, t, _y, size) in row:
        if abs(size - base) > 0.6:
            break
        out.append(t)
    return "".join(out)


def untitled_sections(doc, start_pdf: int, end_pdf: int, body: float) -> list[dict]:
    """没有「N.」编号的课时标题（D-308）：页首、字号略大于正文、12 字以内、以汉字为主。

    门槛写得紧是故意的——宁可这一册少收几个课时，也不要把插图里的大号数字
    （一上有「47 6 3 5 1」这种 18.7pt 的练习排版）当成课时标题。
    """
    out: list[dict] = []
    # 只对一~四年级启用：五~六年级册的版面里，「复习巩固」「成长小档案」这类小栏目
    # 与课时标题同为 14pt（正文 12pt），字号和位置都分不开，一开就会把整页栏目名
    # 收成课时。而那几册的课时本来都带「1.」编号，走的是 pass1，这里不需要兜底。
    if body < 14:
        return out
    seen: set[str] = set()
    for pno in range(start_pdf, end_pdf + 1):
        page = doc[pno]
        h = page.rect.height
        for row in cluster_rows(spans_of(page)):
            if not row:
                continue
            y, size = row[0][0], row[0][3]
            if size < body * 1.03 or size > body * 1.30:
                continue
            if y > h * 0.15:                      # 课时标题印在页顶，不是页中
                continue
            text = clean_title(big_prefix(row).strip())
            if not (2 <= len(text) <= 12):
                continue
            if text.startswith(TITLE_BAN):
                continue
            if any(c in text for c in "…=＝"):
                continue
            if len(re.findall(r"[\u4e00-\u9fff]", text)) < 2:
                continue
            if re.search(r"\d\s+\d", text):        # 「47 6 3 5 1」这类排版数字
                continue
            if text in seen:
                continue
            seen.add(text)
            out.append({"kind": "section", "label": None, "text": text,
                        "page": pno, "order": y})
    for k, it in enumerate(out, 1):
        it["label"] = str(k)
    return out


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
