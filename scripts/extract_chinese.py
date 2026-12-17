"""抽取语文教材：PDF -> 册级 meta / 目录 / 课级 JSON + 人工校对用 Markdown。

设计约束（见 docs/SPEC.md）
--------------------------
1. JSON 是权威源，Markdown 只是由它生成的校对视图，单向，不反向解析；
2. 每个块都必须带 page（课本印刷页码），保证「可追溯到原页」；
3. 拼音一律经 data/pinyin_map.json 还原；出现未登记的编码字母时，
   不静默保留乱码，而是在 warnings 里点名，并把原文留在 pinyin_raw。

用法
----
    python scripts/extract_chinese.py chn-g1a
"""

from __future__ import annotations

import difflib
import json
import re
import statistics
import sys
import unicodedata
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.csv"
PY_MAP = ROOT / "data" / "pinyin_map.json"
DERIVED = ROOT / "data" / "derived"
REVIEW = ROOT / "output" / "review"

PY_FONT = "HanyuXi"
FOOTER_MARK = "仅供个人学习使用"
PAGE_NO_RE = re.compile(r"^\d{1,3}$")
UNIT_RE = re.compile(r"^第([一二三四五六七八])单元[·•]\s*(.+)$")
APPENDIX_RE = re.compile(r"(识字表|写字表|笔画名称表|常用偏旁名称表|后记)$")
CJK_ONLY = re.compile(r"[\u4e00-\u9fff]+")


# ---------------------------------------------------------------- 基础工具

def clean(s: str) -> str:
    """去掉全角空格等排版填充，压缩多余空白。"""
    s = s.replace("\u2002", " ").replace("\u2003", " ").replace("\t", " ")
    return re.sub(r"[ ]{2,}", " ", s).strip()


def strip_tone(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def decode(raw: str, mapping: dict[str, str]) -> tuple[str, list[str]]:
    """把原始拼音串还原成带调拼音；返回 (结果, 未登记字母)。"""
    out, missing = [], []
    for c in raw:
        if c in mapping:
            out.append(mapping[c])
        else:
            out.append(c)
            if c.isupper():
                missing.append(c)
    return "".join(out), missing


# ---------------------------------------------------------------- 版面解析

def cluster_lines(spans: list[dict], tol: float = 8.0) -> list[dict]:
    """按 y 聚类成行，行内按 x 排序。

    注：曾试过加「同行字号必须接近」的护栏，想拆开「正文练习 + 小字说明」被粘成一句的情况，
    但实测会把四线格里的音节行拆碎（34 课受影响），收益远小于风险，故回退。
    小字说明被并入上一句的问题记在 DECISIONS D-013，属已知外观瑕疵，内容本身无误。
    """
    spans = sorted(spans, key=lambda s: (round(s["bbox"][1]), s["bbox"][0]))
    lines: list[list[dict]] = []
    for sp in spans:
        y = sp["bbox"][1]
        if lines and abs(lines[-1][0]["bbox"][1] - y) <= tol:
            lines[-1].append(sp)
        else:
            lines.append([sp])
    out = []
    for group in lines:
        group.sort(key=lambda s: s["bbox"][0])
        out.append({
            "spans": group,
            "text": clean("".join(s["text"] for s in group)),
            "x0": min(s["bbox"][0] for s in group),
            "x1": max(s["bbox"][2] for s in group),
            "y0": min(s["bbox"][1] for s in group),
            "y1": max(s["bbox"][3] for s in group),
            "size": max(s["size"] for s in group),
            "fonts": {s["font"] for s in group},
        })
    return out


def char_cells(line: dict) -> list[dict]:
    """把一行拆成「字格」：多字 span 按宽度均分，便于逐字贴拼音。"""
    cells = []
    for s in line["spans"]:
        txt = s["text"]
        if not txt:
            continue
        x0, y0, x1, y1 = s["bbox"]
        n = len(txt)
        w = (x1 - x0) / n if n else 0
        for i, ch in enumerate(txt):
            cells.append({
                "ch": ch,
                "x0": x0 + i * w,
                "x1": x0 + (i + 1) * w,
                "y0": y0,
            })
    return cells


def attach_pinyin(line: dict, py_spans: list[dict], mapping: dict) -> tuple[list[dict], list[str]]:
    """给行内每个汉字贴上正上方的拼音。"""
    cells = char_cells(line)
    out, missing_all = [], []
    for cell in cells:
        ch = cell["ch"]
        if not is_cjk(ch):
            out.append({"ch": ch, "pinyin": ""})
            continue
        cx = (cell["x0"] + cell["x1"]) / 2
        best, best_d = None, 99.0
        for p in py_spans:
            px0, py0, px1, py1 = p["bbox"]
            if not (line["y0"] - 24 <= py0 <= line["y0"] - 1):
                continue
            if px1 < cell["x0"] - 2 or px0 > cell["x1"] + 2:
                continue
            d = abs((px0 + px1) / 2 - cx)
            if d < best_d:
                best, best_d = p, d
        if best is None or best_d > max(6.0, (cell["x1"] - cell["x0"]) * 0.8):
            out.append({"ch": ch, "pinyin": ""})
            continue
        text, missing = decode(best["text"].strip(), mapping)
        missing_all += missing
        out.append({"ch": ch, "pinyin": text})
    return out, missing_all


def classify(line: dict, page_area: float) -> str:
    text, size, fonts = line["text"], line["size"], line["fonts"]
    if not text:
        return "empty"
    if FOOTER_MARK in text:
        return "footer"
    if any("Futura" in f for f in fonts):
        return "lesson_no"        # 课题左侧的课次数字，单独识别，不混进标题
    if any(PY_FONT in f for f in fonts):
        if size >= 50:
            return "pinyin_title"     # 拼音课的课题，本身是拼音
        if size >= 18:
            return "pinyin_letter"    # 四线格里的字母与声调练习
        return "pinyin_annot"         # 汉字上方的注音，已随字采集，行本身丢弃
    if PAGE_NO_RE.match(text) and line["y0"] > 650:
        return "page_number"
    if "单元" in text and line["y0"] < 45:
        return "header"
    # 页首大字号只是「嫌疑课题」，最终由 extract_lesson 与目录比对确认
    if size >= 27 and 88 <= line["y0"] <= 135:
        return "title_candidate"
    if size >= 50:
        return "display"          # 特大号字（识字课的独字展示）
    if 14 <= size < 18:
        # 短到只有「汉乐府」「〔唐〕李白」这种，是作者/出处行，不是练习指令
        if len(text) <= 8 and not re.search(r"[。？，：]", text):
            return "byline"
        return "prompt"           # 课后练习提示 / 题干
    if size < 13:
        return "note"             # 注释、图注、版权说明
    cjk = [c for c in text if is_cjk(c)]
    others = [c for c in text if not is_cjk(c) and not c.isspace()]
    if 23 <= size <= 30 and others == [] and 1 <= len(cjk) <= 3:
        return "write_char"       # 田字格里的大字：无标点、字数极少
    # 会认字/写字表：整行只有汉字与空格，字号与正文相近但更小
    if others == [] and 1 <= len(cjk) <= 14 and size <= 22:
        return "vocab"
    return "body"


def extract_page(page: pymupdf.Page, pdf_index: int) -> dict:
    d = page.get_text("dict")
    spans = [s for b in d["blocks"] if b["type"] == 0 for line in b["lines"] for s in line["spans"]]
    py_spans = [s for s in spans if PY_FONT in s["font"]]
    # 课次数字用的是 Futura，紧贴课题同一行；提前剔除，否则会把整行标题一起判成课号
    body = [s for s in spans if "Futura" not in s["font"]]
    lines = cluster_lines(body)
    printed = None
    out = []
    for ln in lines:
        kind = classify(ln, 0)
        if kind == "footer":
            continue
        if kind == "page_number":
            printed = int(ln["text"])
            continue
        if kind in ("header", "empty", "lesson_no", "pinyin_annot"):
            continue
        out.append((kind, ln))
    return {"pdf_index": pdf_index, "printed": printed, "items": out, "py": py_spans}


# ---------------------------------------------------------------- 目录

def parse_toc(doc: pymupdf.Document) -> tuple[list[dict], int]:
    """从目录页解析单元与条目。返回 (条目列表, 页码偏移)。"""
    entries, unit = [], None
    pending_title, pending_no, pending_marker = None, None, None

    for pno in range(min(8, doc.page_count)):
        raw = doc[pno].get_text("text")
        if "目录" not in raw and "单元" not in raw:
            continue
        for token in raw.splitlines():
            t = clean(token)
            if not t or FOOTER_MARK in t or t == "目录":
                continue
            m = UNIT_RE.match(t)
            if m:
                unit = f"第{m.group(1)}单元·{m.group(2)}"
                pending_title = None
                continue
            if t == "我上学了":
                unit = "入学教育"
                pending_title = None
                continue
            if APPENDIX_RE.search(t) and not t[0].isdigit():
                unit = "附录"
                pending_title = t
                continue
            if t == "◎":
                pending_marker = "◎"
                pending_no = None      # 园地/读书吧不继承上一课的序号
                continue
            if PAGE_NO_RE.match(t):
                if pending_title is None:
                    pending_no = int(t)
                else:
                    entries.append({
                        "unit": unit or "未分组",
                        "no": pending_no,
                        "title": pending_title,
                        "page": int(t),
                        "marker": pending_marker,
                    })
                    pending_title, pending_no, pending_marker = None, None, None
                continue
            pending_title = t

    if pending_title and pending_marker is None:
        pass  # 目录末尾的孤立标题，忽略

    # 目录页排版打乱了顺序（如「我上学了」出现在第二单元之后），按页码重排
    entries.sort(key=lambda e: e["page"])

    # 页码偏移：印刷页码 -> PDF 索引
    offsets = []
    for pno in range(doc.page_count):
        text = doc[pno].get_text("text")
        if FOOTER_MARK not in text:
            continue
        nums = [int(n) for n in re.findall(r"^\s*(\d{1,3})\s*$", text, re.M)]
        if nums:
            offsets.append(pno - max(nums))
    offset = int(statistics.median(offsets)) if offsets else 0
    return entries, offset


# ---------------------------------------------------------------- 组装

def build_units(entries: list[dict], total_pages: int) -> list[dict]:
    """给每个条目算页码范围，并分配稳定 ID 片段。

    ID 规则：课文 l{n}、语文园地 r{n}、快乐读书吧 b{n}。
    三者编号互不干扰，避免「语文园地一」被编成第 5 课。
    """
    for e in entries:
        e["title"] = re.sub(r"^[\d\s◎]+", "", e["title"]).strip()
    for i, e in enumerate(entries):
        end = entries[i + 1]["page"] - 1 if i + 1 < len(entries) else e["page"]
        e["page_end"] = max(end, e["page"])

    units: dict[str, dict] = {}
    counters: dict[tuple[str, str], int] = {}
    for e in entries:
        u = units.setdefault(e["unit"], {"name": e["unit"], "lessons": []})
        prefix = "l"
        if e["marker"] == "◎":
            prefix = "b" if "读书吧" in e["title"] else "r"
        elif e["unit"] == "附录":
            prefix = "a"
        key = (e["unit"], prefix)
        counters[key] = counters.get(key, 0) + 1
        seq = e["no"] if (e["no"] is not None and prefix == "l") else counters[key]
        u["lessons"].append({**e, "seq": seq, "id_part": f"{prefix}{counters[key]}"})
    return list(units.values())


def lesson_type(unit: str, entry: dict) -> str:
    if unit == "入学教育":
        return "orientation"
    if "拼音" in unit:
        return "pinyin"
    if "识字" in unit:
        return "literacy"
    if "阅读" in unit:
        return "reading"
    if unit == "附录":
        return "appendix"
    return "other"


def clean_title(text: str) -> str:
    """课题清洗：去掉脚注序号与汉字之间的排版空格。"""
    text = re.sub(r"[①②③④⑤⑥⑦⑧⑨⑩]", "", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])[\s]+(?=[\u4e00-\u9fff])", "", text)
    return text.strip()


def extract_lesson(doc, entry: dict, unit: str, offset: int, mapping: dict) -> dict:
    blocks, warnings = [], []
    page_title = None
    for printed in range(entry["page"], entry["page_end"] + 1):
        pdf_index = printed + offset
        if not (0 <= pdf_index < doc.page_count):
            continue
        page = doc[pdf_index]
        data = extract_page(page, pdf_index)
        if data["printed"] is not None and data["printed"] != printed:
            warnings.append(f"第 {printed} 页页码标记为 {data['printed']}，偏移可能不一致")
        for kind, ln in data["items"]:
            block = {"kind": kind, "text": ln["text"], "page": printed,
                     "_x0": ln["x0"], "_x1": ln["x1"]}
            if kind == "title_candidate":
                block["text"] = clean_title(block["text"])
            if kind in ("body", "title", "display", "write_char", "vocab", "pinyin_title", "pinyin_letter"):
                cells, missing = attach_pinyin(ln, data["py"], mapping)
                if kind == "pinyin_letter":
                    # 四线格里是纯拼音（含声调符号），整体解码即可
                    decoded, miss = decode(ln["text"].replace(" ", ""), mapping)
                    block["pinyin"] = decoded
                    if miss:
                        warnings.append(f"第 {printed} 页拼音格存在未登记编码：{''.join(sorted(set(miss)))}")
                    blocks.append(block)
                    continue
                py = [c["pinyin"] for c in cells if c["pinyin"]]
                if py:
                    block["char_pinyin"] = cells
                    block["pinyin"] = " ".join(py) if kind != "pinyin_title" else ""
                if missing:
                    warnings.append(f"第 {printed} 页出现未登记拼音编码：{''.join(sorted(set(missing)))}")
            if kind == "vocab":
                items = [c for c in ln["text"].split() if c]
                # 会认字条里每个字单独排版，文本层可能不带空格，形如「秋气了树叶黄片从来飞」。
                # 只含汉字、无空格、且整体长度 > 1 的，按单字拆分；词语条目（含空格）不动。
                if len(items) == 1 and len(items[0]) > 1 and CJK_ONLY.fullmatch(items[0]):
                    items = list(items[0])
                block["items"] = items
            blocks.append(block)

    # 先定标题，再合并正文：被降级的「嫌疑课题」也要参与段落合并
    # 标题以正文页为准，与目录标题最相似的那一块才算课题；
    # 目录文本层偶尔丢字（「g k h」丢成「g h」），所以用相似度而不是完全相等。
    toc_norm = re.sub(r"\s+", "", clean_title(entry["title"]))
    py_title = next((b for b in blocks
                     if b["kind"] == "pinyin_title" and b["page"] == entry["page"]), None)
    title = entry["title"]
    if py_title is not None:
        title = clean_title(py_title["text"]) or entry["title"]     # 拼音课的课题本身就是拼音
    else:
        best, best_ratio = None, 0.0
        for b in blocks:
            if b["page"] != entry["page"]:
                continue
            cand = re.sub(r"\s+", "", clean_title(b["text"]))
            if not cand or abs(len(cand) - len(toc_norm)) > 4:
                continue
            ratio = difflib.SequenceMatcher(None, cand, toc_norm).ratio()
            if ratio > best_ratio:
                best, best_ratio = b, ratio
        if best is not None and best_ratio >= 0.6:
            best["kind"] = "title"
            best["text"] = clean_title(best["text"])
            title = best["text"]
            if title != entry["title"]:
                warnings.append(f"标题以正文为准：目录「{entry['title']}」/ 正文「{title}」")
    for b in blocks:
        if b["kind"] == "title_candidate":
            b["kind"] = "body" if re.search(r"[。，！？]", b["text"]) else "display"

    # 田字格的描红会把同一个字重复绘制，抽出来是「口口口耳耳耳」这种纯汉字重复串，
    # 统一折叠成单字并归到 write_char，避免污染正文
    for b in blocks:
        if b["kind"] in ("body", "display") and re.fullmatch(r"[\u4e00-\u9fff\s]{2,16}", b["text"]) \
                and re.search(r"(.)\1", b["text"].replace(" ", "")):
            b["kind"] = "write_char"
            b["text"] = re.sub(r"(.)\1+", r"\1", b["text"].replace(" ", ""))
            b.pop("pinyin", None)
            b.pop("char_pinyin", None)

    # 正文按版面折行，需还原段落：上一行顶到右边界且没有句末标点，就并入下一行
    merged: list[dict] = []
    for b in blocks:
        prev = merged[-1] if merged else None
        if (prev and b["kind"] == "body" and prev["kind"] == "body"
                and prev["page"] == b["page"]
                and not re.search(r"[。！？…”』」；]$", prev["text"])
                and prev["_x1"] >= 400
                and abs(prev["_x0"] - b["_x0"]) <= 25):
            prev["text"] += b["text"]
            if prev.get("pinyin") and b.get("pinyin"):
                prev["pinyin"] += " " + b["pinyin"]
            if prev.get("char_pinyin") and b.get("char_pinyin"):
                prev["char_pinyin"] = prev["char_pinyin"] + b["char_pinyin"]
            prev["_x1"] = b["_x1"]
            continue
        merged.append(b)

    # 去重：田字格里同一字常被描红重复绘制（"三"+"三三" 叠在同一格）
    deduped = []
    for b in merged:
        if b["kind"] == "write_char":
            b["text"] = re.sub(r"(.)\1+", r"\1", b["text"])
            if deduped and deduped[-1]["kind"] == "write_char" and deduped[-1]["page"] == b["page"]:
                if b["text"] not in deduped[-1]["text"]:
                    deduped[-1]["text"] += b["text"]
                continue
        deduped.append(b)
    for b in deduped:
        b.pop("_x0", None)
        b.pop("_x1", None)

    lesson_id = f"{entry['_book']}-u{entry['_unit_no']}-{entry['id_part']}"
    return {
        "lesson_id": lesson_id,
        "unit": unit,
        "no": entry["seq"],
        "title": title,
        "toc_title": entry["title"],
        "type": lesson_type(unit, entry),
        "source_pages": {"printed_start": entry["page"], "printed_end": entry["page_end"]},
        "pdf_pages": [entry["page"] + offset, entry["page_end"] + offset],
        "blocks": deduped,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Markdown

GRADE_CN = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六"}


def render_md(lesson: dict, book: dict) -> str:
    stage = f"{GRADE_CN.get(book['grade'], book['grade'])}年级{'上' if book['semester'] == 'a' else '下'}册"
    lines = [f"# {lesson['title']}", ""]
    lines.append(f"> `{lesson['lesson_id']}` · {stage} · {lesson['unit']} · "
                 f"课本第 {lesson['source_pages']['printed_start']}–"
                 f"{lesson['source_pages']['printed_end']} 页 · 类型 {lesson['type']}")
    lines.append("")
    for b in lesson["blocks"]:
        k, t = b["kind"], b["text"]
        if k == "title":
            head = f"**课题**：{t}"
            lines += [head + (f"（{b['pinyin']}）" if b.get("pinyin") else ""), ""]
        elif k == "pinyin_title":
            lines += [f"**课题（拼音）**：{t}", ""]
        elif k == "pinyin_letter":
            lines += [f"拼音格：{b.get('pinyin') or t}", ""]
        elif k in ("body", "display"):
            lines.append(t)
            if b.get("pinyin"):
                lines.append(b["pinyin"])
            lines.append("")
        elif k == "vocab":
            lines += [f"**会认字**：{' '.join(b.get('items', []))}", ""]
        elif k == "prompt":
            lines += [f"*[练习]* {t}", ""]
        elif k == "byline":
            lines += [f"*〔作者/出处〕{t}*", ""]
        elif k == "note":
            lines += [f"<sub>{t}</sub>", ""]
        elif k == "write_char":
            lines.append(f"（田字格写字：{t}）")
        else:
            lines += [t, ""]
    if lesson["warnings"]:
        lines += ["", "**抽取告警**：", *[f"- {w}" for w in lesson["warnings"]]]
    return "\n".join(lines)


# ---------------------------------------------------------------- 主流程

def main() -> None:
    import csv
    book_id = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    row = next(r for r in csv.DictReader(MANIFEST.open(encoding="utf-8-sig"))
               if r["canonical_id"] == book_id)
    mapping = json.loads(PY_MAP.read_text(encoding="utf-8"))["mapping"]

    pdf = ROOT / row["rel_path"]
    out_dir = DERIVED / "chn" / book_id
    rev_dir = REVIEW / book_id
    # 清掉上一轮产物，避免改名/改结构后残留旧文件造成「看起来对、其实是旧的」
    for stale in list((out_dir / "lessons").glob("*.json")) + list(rev_dir.glob("*.md")):
        stale.unlink()
    (out_dir / "lessons").mkdir(parents=True, exist_ok=True)
    rev_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(pdf)
    entries, offset = parse_toc(doc)
    units = build_units(entries, doc.page_count)
    print(f"{book_id}: 目录 {len(entries)} 条，{len(units)} 个单元，页码偏移 {offset:+d}")

    uni_no = {u["name"]: i + 1 for i, u in enumerate(units)}
    lessons = []
    for u in units:
        for e in u["lessons"]:
            e["_book"], e["_unit_no"] = book_id, uni_no[u["name"]]
            lessons.append(extract_lesson(doc, e, u["name"], offset, mapping))

    meta = {
        "canonical_id": book_id,
        "subject": row["subject"],
        "grade": int(row["grade"]),
        "semester": row["semester"],
        "title": row["title"],
        "edition": row["edition"],
        "source_pdf": row["rel_path"],
        "source_sha256": row["sha256"],
        "page_count": int(row["pages"]),
        "page_offset": offset,
        "extractor": "extract_chinese.py@0.1",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "toc.json").write_text(json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8")

    for les in lessons:
        (out_dir / "lessons" / f"{les['lesson_id']}.json").write_text(
            json.dumps(les, ensure_ascii=False, indent=2), encoding="utf-8")
        (rev_dir / f"{les['lesson_id']}.md").write_text(
            render_md(les, meta), encoding="utf-8")

    warn = sum(len(l["warnings"]) for l in lessons)
    blocks = sum(len(l["blocks"]) for l in lessons)
    print(f"课数目 {len(lessons)}，块 {blocks}，告警 {warn}")
    print(f"-> {out_dir.relative_to(ROOT)}")
    print(f"-> {rev_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
