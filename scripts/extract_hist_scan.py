# -*- coding: utf-8 -*-
"""初中历史下册三册（七下 / 八下 / 九下）：源是**扫描版 PDF**，用 OCR 抽结构。

为什么单独一支脚本：上册三册 PDF 带文本层，`extract_hist_junior.py` 靠**字号**分层
（24pt 课题 / 13pt 子目 / 11pt 单元要求）。下册三册每页只有一张整页图、没有文本层
（`get_text()` 返回空串），字号信息根本不存在，那套规则一条也用不上。

于是换一个**结构权威**：教材目录页。扫描件里目录排版规整（「第X单元 + 单元名」「第N课 + 课名 + 页码」），
OCR 对短标题识别质量好。所以：

- 单元 / 课 / 页码 ← 目录页
- 单元名、单元要求 ← 单元扉页（按 offset 定位）
- **子目不做**：扫描件里子目与正文的 OCR 框高只差 3–5px（13pt vs 12pt），噪声比信号大，
  硬抽会混进地图标注和栏目名。页面上写明「本册源为扫描版，子目未抽」，不猜。

产物 schema 与上册一致（`outline.json` + `meta.json`），`meta.source_type = "scan"`、`subs` 为空数组，
页面层（build_hist_web.py）据此显示不同脚注。

用法
    python scripts/extract_hist_scan.py            # 三册全跑（OCR 结果缓存在 data/cache/ocr/）
    python scripts/extract_hist_scan.py hist-g7b   # 单册
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "junior-high-school" / "history"
OUT = ROOT / "data" / "derived" / "hist"
CACHE = ROOT / "data" / "cache" / "ocr"

DPI = 300
# 册号 → (文件名关键字, 书名, 年级, 册次, 数字年级, 学期)
BOOKS = {
    "hist-g7b": ("*中国历史*七年级下册", "中国历史", "七年级", "下册", 7, "b"),
    "hist-g8b": ("*中国历史*八年级下册", "中国历史", "八年级", "下册", 8, "b"),
    "hist-g9b": ("*世界历史*九年级下册", "世界历史", "九年级", "下册", 9, "b"),
}

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8,
          "九": 9, "十": 10, "十一": 11, "十二": 12}
UNIT_RE = re.compile(r"^第\s*([一二三四五六七八九十]+)\s*单元$")
LESSON_RE = re.compile(r"^第\s*(\d{1,2})\s*课\s*(.*)$")
NUM_RE = re.compile(r"(\d{1,3})")
# 目录里页码列可能被装饰线粘上「：31」「·37」「..9」
PAGE_CLEAN = re.compile(r"[^\d]")
GOAL_HEAD = ("了解", "知道", "认识", "理解", "感悟", "感受", "体会", "通过", "初步", "能够",
             "简述", "列举", "说明", "分析", "比较", "探讨", "树立")

_engine = None


def ocr(page, tag: str) -> list[tuple[float, float, float, str]]:
    """把一页渲染成图再 OCR，返回 [(x0, y0, 行高, 文本), ...]；结果按页缓存在 data/cache/ocr/。

    缓存键带 dpi —— 换分辨率就得重跑，不能拿旧结果充数。
    """
    global _engine
    CACHE.mkdir(parents=True, exist_ok=True)
    # doc.name 是 PDF 的完整路径：直接拿来做文件名会把缓存写到源 PDF 旁边（踩过），只取主干名
    stem = Path(tag).stem
    f = CACHE / f"{stem}_{page.number}_{DPI}.json"
    if f.exists():
        raw = json.loads(f.read_text(encoding="utf-8"))
        return [(r[0], r[1], r[2], r[3]) for r in raw]
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _engine = RapidOCR()
    png = CACHE / f"{stem}_{page.number}_{DPI}.png"
    page.get_pixmap(dpi=DPI).save(png)
    res, _ = _engine(str(png))
    rows = []
    for item in (res or []):
        box, txt = item[0], item[1]
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        rows.append((min(xs), min(ys), max(ys) - min(ys), txt.strip()))
    rows.sort(key=lambda r: (r[1], r[0]))
    f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    png.unlink(missing_ok=True)
    return rows


def group_lines(rows, tol: float = 45.0) -> list[list[tuple[float, float, float, str]]]:
    """按 y 把框并成「行」：同一条基线上下 45px 内的框算一行（300dpi 下约为半个行高）。"""
    lines: list[list] = []
    for r in rows:
        if lines and abs(r[1] - lines[-1][0][1]) <= tol:
            lines[-1].append(r)
        else:
            lines.append([r])
    return [sorted(line, key=lambda r: r[0]) for line in lines]


def page_no(txt: str) -> int | None:
    """目录里的页码：「：31」「·37」「..9」「13」都当 31 / 37 / 9 / 13。"""
    m = NUM_RE.search(PAGE_CLEAN.sub("", txt))
    if not m:
        return None
    v = int(m.group(1))
    return v if 1 <= v <= 300 else None


def find_toc(doc) -> list[int]:
    """定位目录页：从「目录」标题页开始，连续取「含 ≥2 个第N课行」的页，遇到非目录页就停。

    不能见「第N课」就收 —— 正文页的课标题也长这样，会把正文当目录（第一轮就吃过这个亏）。
    """
    pages: list[int] = []
    started = False
    for i in range(0, min(10, doc.page_count)):
        rows = ocr(doc[i], doc.name)
        txts = [t for *_, t in rows]
        if any("目录" in t for t in txts):
            started = True
        n_lessons = sum(1 for t in txts if LESSON_RE.match(t.replace(" ", "")))
        if started and n_lessons >= 2:
            pages.append(i)
        elif started and pages and n_lessons < 2:
            break
    return pages


def find_front(doc, start: int, offset: int) -> int:
    """从 start 起往后几页找单元扉页。

    两种版式都要认：
    - 「第一单元」连成一行（八下、七下）；
    - 「第1」与「单元」被 OCR 拆成两个框，或「单元」单独一行（九下第一单元），
      这时靠「页上有『单元』二字 + 有大字行 + 没有课首大字」判定。
    """
    for i in range(max(0, start), min(start + 5, doc.page_count)):
        rows = ocr(doc[i], doc.name)
        if any(UNIT_RE.match(t.replace(" ", "")) and h >= 100 for _, _, h, t in rows):
            return i
        txts = [t for *_, t in rows]
        big = any(h >= 180 for _, _, h, _ in rows)
        is_lesson_head = any(LESSON_RE.match(t.replace(" ", "")) and h >= 180 for _, _, h, t in rows)
        if big and not is_lesson_head and any("单元" in t for t in txts):
            return i
    return -1


def parse_toc(doc, pages: list[int]) -> list[dict]:
    """目录 → 单元 / 课 / 页码。

    一行的构成（左右镜像都见过）：`第X单元` 在左列；`第N课` 在左列、课名在同一行的右一列、
    页码在最右列。课名右侧偶有省略号，页码列可能被装饰线粘住。
    """
    units: list[dict] = []
    cur = None
    x0_unit = 0.0
    for pi in pages:
        for line in group_lines(ocr(doc[pi], doc.name)):
            x0 = line[0][0]
            joined = "".join(t for *_, t in line).replace(" ", "")
            # 单元头
            m = UNIT_RE.match(joined)
            if m:
                x0_unit = x0
                cur = {"no": CN_NUM.get(m.group(1), 0), "no_cn": f"第{m.group(1)}单元",
                       "name": "", "lessons": [], "page": None}
                units.append(cur)
                continue
            # 课头
            m2 = LESSON_RE.match(joined)
            if m2 and cur is not None:
                rest = [t for r in line for t in [r[3]]][1:]  # 去掉课号本身
                title, pg = "", None
                for r in line:
                    t = r[3]
                    if LESSON_RE.match(t.replace(" ", "")):
                        tail = LESSON_RE.match(t.replace(" ", "")).group(2)
                        if tail:
                            title += tail
                        continue
                    if r[0] > x0 + 900 and page_no(t) is not None:
                        pg = page_no(t)
                        continue
                    title += t
                title = re.sub(r"[·.…：:！!]+$", "", title.replace(" ", ""))
                title = re.sub(r"[！!]", "", title)
                cur["lessons"].append({"no": int(m2.group(1)), "title": title,
                                       "kind": "activity" if "活动课" in title else "lesson",
                                       "page": pg, "subs": []})
                continue
            # 单元名（紧跟单元头、与单元头同列、不是课行；可能折两行）
            if cur is not None and not cur["lessons"] and joined and len(joined) >= 2:
                if line[0][0] > x0_unit + 120:      # 右列是页码 / 装饰，不是单元名
                    continue
                if re.search(r"\d{2,}$", joined):
                    continue
                cur["name"] += joined
    for u in units:
        u["name"] = re.sub(r"[·.…]+$", "", u["name"])
        if u["lessons"]:
            u["page"] = u["lessons"][0]["page"] - 1 if u["lessons"][0]["page"] else None
    return units


def find_offset(doc, units: list[dict]) -> int:
    """求「PDF 页 − 印刷页」：拿目录里第一个有页码的课，去正文里找到它的课标题页。

    上册三册是 +4，下册扫描件各不相同，所以实测不写死。
    """
    target = next((l for u in units for l in u["lessons"] if l["page"] and l["kind"] == "lesson"), None)
    if not target:
        return 0
    pat = re.compile(rf"第\s*{target['no']}\s*课")
    for i in range(6, min(40, doc.page_count)):
        rows = ocr(doc[i], doc.name)
        big = [r for r in rows if r[2] >= 100 and pat.match(r[3].replace(" ", ""))]
        if big:
            return i - target["page"]
    return 0


def _join_parts(parts: list[tuple[float, float, str]]) -> str:
    """把 OCR 拆开的单元名拼回一句。

    单元名是两行大字，每行还可能被切成「行首窄框 + 余下宽框」两块（八下第一单元：
    「中华」+「华人民共和国成立和」/「社会」+「主义制度建立」）。所以先按 y 归行
    （同一基线 60px 内算一行），行内按 x 拼，行间自上而下拼。
    同行拼接处 OCR 常把交界字读两遍，去掉叠字。
    """
    if not parts:
        return ""
    parts = sorted(parts, key=lambda p: (p[1], p[0]))
    lines: list[list[tuple[float, float, str]]] = []
    for p in parts:
        if lines and abs(p[1] - lines[-1][0][1]) <= 60:
            lines[-1].append(p)
        else:
            lines.append([p])
    out = ""
    for line in lines:
        for *_, txt in sorted(line, key=lambda p: p[0]):
            if out and txt and out[-1] == txt[0]:
                txt = txt[1:]
            out += txt
    return out


# 页眉 / 页脚水印：人民教育出版社、人民龙育出版社、人民新育出所社、人民新育版饭社…
# 「人民」后面不能是「共和国 / 公社」—— 「中华人民共和国成立和社会主义制度建立」
# 这种正当单元名里也有「人民…社」，用泛正则会把名字啃掉一半（踩过）。
WATERMARK = re.compile(r"人民(?!共和国|公社)[\u4e00-\u9fa5]{0,6}版?社")


def _clean_name(s: str) -> str:
    """去掉页眉 / 页脚水印，以及「第X单元」的残读。

    水印在各册、甚至同册不同页都长得不一样，所以按「人民…版社/社」的骨架删，不逐条列。
    「第X单元」在扫描件里常被拆成「单元」「第单元」「兰单元」混进名字开头，一并剥掉。
    """
    s = re.sub(r"^[第\d一二三四五六七八九十百兰]*(单元)", "", s)       # 开头的「单元」残段
    s = WATERMARK.sub("", s)
    s = re.sub(r"[\u4e00-\u9fa5]{0,4}出版社", "", s)
    return s.strip(" ·（）()，,、")


def read_front(doc, idx: int) -> tuple[str, list[str]]:
    """单元扉页：返回 (单元名(可能为空), 单元要求句)。

    版面（300dpi）：页眉水印一行；「第X单元」大字；单元名大字（可能折两行，
    也可能被 OCR 一行切成两框）；单元要求 11pt 小字，以「了解 / 知道 / 认识…」开头，
    折行后接续行不带句首标记 —— 所以先整段拼回，再按句号切。
    """
    if idx < 0 or idx >= doc.page_count:
        return "", []
    rows = ocr(doc[idx], doc.name)
    name_parts: list[tuple[float, float, str]] = []
    buf, paras = None, []
    for r in rows:
        x0, y0, h, t = r
        tt = t.replace(" ", "")
        if not tt or WATERMARK.match(tt) or "出版社" in tt or "教育部" in tt:   # 水印
            continue
        if UNIT_RE.match(tt):          # 「第一单元」本身不参与单元名
            buf = None
            continue
        if "单元" in tt and h >= 150:  # 「第X单元」被读成「单元」「第单元」「兰单元」
            buf = None
            continue
        if h >= 130 and len(tt) >= 2:  # 单元名大字
            name_parts.append((x0, y0, tt))
            buf = None
            continue
        if 70 <= h <= 115 and len(tt) >= 8 and tt[:2] in GOAL_HEAD:   # 要求段落开口
            # 开口行也要 h>=70：扉页下方的年份时间轴里有「通过《共同纲领》」这种
            # 以「通过」开头的小字（h 约 63），不挡就会当成一条要求
            if buf:
                paras.append(buf)
            buf = tt
        elif buf and 70 <= h <= 115 and len(tt) >= 2:
            # 续行：要求段落的第二行常常很短（「特点。」四个字），不能按长度丢；
            # 扉页下方时间轴的小字（h 59–69）靠高度挡在外面，不然全被拼进要求句
            buf += tt
    if buf:
        paras.append(buf)

    goals: list[str] = []
    for p in paras:
        for seg in re.split(r"[。！？]", p):
            seg = seg.strip(" ，,、；;")
            if len(seg) >= 6 and seg[-1:] not in "：:":
                goals.append(seg)

    name = _clean_name(_join_parts(name_parts))
    return (name if 4 <= len(name) <= 40 else ""), goals


# OCR 漏字逐条校（不写通用猜测规则）：只收「漏一两个字、语义已经不通」的少数几处，
# 改后文字取自同页目录 / 扉页的上下文或同版教材通行课名。表外一律不动，宁可留着不猜。
UNIT_FIX = {
    ("hist-g7b", 3): "明清时期（至鸦片战争前）：统一多民族封建国家的巩固与发展",
    ("hist-g8b", 5): "在新形势下坚持和发展中国特色社会主义",
    ("hist-g9b", 3): "第一次世界大战和战后初期的世界",
}
LESSON_FIX = {
    ("hist-g7b", 2): "唐朝建立与“贞观之治”",
    ("hist-g8b", 18): "擘画中国梦宏伟蓝图",
    ("hist-g8b", 20): "坚决维护国家安全和推进祖国统一",
}


def apply_fixes(book: str, units: list[dict]) -> list[tuple[str, str, str]]:
    log: list[tuple[str, str, str]] = []
    for u in units:
        k = (book, u["no"])
        if k in UNIT_FIX and u["name"] != UNIT_FIX[k]:
            log.append((f"{u['no_cn']}", u["name"], UNIT_FIX[k]))
            u["name"] = UNIT_FIX[k]
        for les in u["lessons"]:
            k2 = (book, les["no"])
            if k2 in LESSON_FIX and les["title"] != LESSON_FIX[k2]:
                log.append((f"第{les['no']}课", les["title"], LESSON_FIX[k2]))
                les["title"] = LESSON_FIX[k2]
    return log


def fill_pages(doc, units: list[dict], offset: int, toc: list[int]) -> None:
    """目录里漏读的页码（每册 1–2 处）去正文里补：往后找 8 页，看哪页印着「第N课」大字。

    只补页码，不补课名 —— 课名取目录，正文标题页可能被折行读残。
    """
    after_toc = (toc[-1] if toc else -1)
    for u in units:
        for li, les in enumerate(u["lessons"]):
            if les["page"]:
                continue
            if li > 0 and u["lessons"][li - 1]["page"]:
                start = u["lessons"][li - 1]["page"] + offset + 1
            elif u.get("front_page") is not None:
                start = u["front_page"] + offset + 1
            elif after_toc >= 0:
                start = after_toc + 1
            else:
                continue
            pat = re.compile(rf"第\s*{les['no']}\s*课")
            for i in range(start, min(start + 8, doc.page_count)):
                rows = ocr(doc[i], doc.name)
                if any(pat.match(t.replace(" ", "")) and h >= 100 for _, _, h, t in rows):
                    les["page"] = i - offset
                    break


def build_book(book: str) -> dict | None:
    key, title, grade, term, gnum, sem = BOOKS[book]
    files = sorted(RAW.glob(key + ".pdf"))
    if not files:
        print(f"{book}: 没找到源 PDF（{key}.pdf）")
        return None
    doc = pymupdf.open(files[0])
    if doc.page_count == 0:
        print(f"{book}: 源 PDF 是空文件，跳过")
        return None
    toc = find_toc(doc)
    if not toc:
        print(f"{book}: 没识别到目录页")
        return None
    units = parse_toc(doc, toc)
    offset = find_offset(doc, units)

    # 扉页：不在目录页码上推算，直接按页面特征找（有「第X单元」大字的那一页）。
    # 第一单元从目录末页往后找；其余单元从「本单元第一课首页 - 3 页」起找。
    total_subs = 0
    for i, u in enumerate(units):
        if i == 0:
            start = (toc[-1] + 1) if toc else -1
        else:
            p = u["lessons"][0]["page"] if u["lessons"] else None
            start = (p + offset - 3) if p else -1
        idx = find_front(doc, start, offset) if start >= 0 else -1
        name, goals = read_front(doc, idx) if idx >= 0 else ("", [])
        if name:
            # 扉页上的单元名是教材正式名，比目录 OCR 可靠（目录会把水印、装饰线粘进来）
            u["name"] = name
        u["goals"] = goals
        u["front_page"] = (idx - offset) if idx >= 0 else None
        for les in u["lessons"]:
            total_subs += len(les["subs"])

    # 目录漏读的页码去正文补；补完再算 printed_end（否则区间会空一段）
    fill_pages(doc, units, offset, toc)
    for u in units:
        if u.get("front_page"):
            u["page"] = u["front_page"]
        elif u["page"] is None and u["lessons"] and u["lessons"][0]["page"]:
            u["page"] = u["lessons"][0]["page"] - 1
        # 目录名里也会粘水印；中文之间的半角冒号是 OCR 习惯，不是教材写法
        u["name"] = _clean_name(u["name"])
        u["name"] = re.sub(r"(?<=[\u4e00-\u9fa5]):(?=[\u4e00-\u9fa5])", "：", u["name"])
        # printed_end：下一课 page - 1；最后一课 == 本课 page（不猜它的结束页）
        for j, les in enumerate(u["lessons"]):
            nxt = u["lessons"][j + 1]["page"] if j + 1 < len(u["lessons"]) else None
            les["printed_end"] = (nxt - 1) if (nxt and les["page"]) else les["page"]

    outline = {
        "book_id": book,
        "title": f"{title}{grade}{term}",
        "units": units,
        "appendix": [],
        "stats": {"units": len(units),
                  "lessons": sum(len(u["lessons"]) for u in units),
                  "subs": total_subs, "appendix": 0},
    }
    fixes = apply_fixes(book, units)
    for where, old, new in fixes:
        print(f"  · 校字 {where}：{old} → {new}")
    meta = {
        "book_id": book, "subject": "history", "title": f"义务教育教科书·{title} {grade}{term}",
        "grade": gnum, "semester": sem, "page_count": doc.page_count,
        "page_offset": offset, "source": files[0].name,
        "edition": "人教 2024 统编版", "source_type": "scan",
        "note": "源为扫描版 PDF（无文本层）：单元 / 课 / 页码取自目录页 OCR，单元要求取自扉页 OCR；"
                "子目未抽（扫描件里子目与正文框高只差 3–5px，按版式抽会混进地图标注与栏目名）",
        "stats": outline["stats"],
    }
    d = OUT / book
    d.mkdir(parents=True, exist_ok=True)
    (d / "outline.json").write_text(json.dumps(outline, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{book} {title}{grade}{term}: 单元 {len(units)} · 课 {outline['stats']['lessons']}"
          f" · 目录页 {toc} · 偏移 +{offset}")
    for u in units:
        miss = [l["no"] for l in u["lessons"] if not l["page"]]
        print(f"  {u['no_cn']} {u['name'][:26]} p{u['page']} · 课 {len(u['lessons'])}"
              f" · 要求 {len(u.get('goals', []))}" + (f" · 缺页码 {miss}" if miss else ""))
        for les in u["lessons"]:
            print(f"    第{les['no']}课 {les['title']} p{les['page']}")
    return outline


def main() -> None:
    args = sys.argv[1:]
    for b in (args or list(BOOKS)):
        build_book(b)


if __name__ == "__main__":
    main()
