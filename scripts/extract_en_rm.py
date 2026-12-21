# -*- coding: utf-8 -*-
"""抽取人教社小学英语（精通系列 + PEP 系列）的单元层结构。

只取「能原文验证」的字段：
  - 目录页上的 Unit N / 单元名 / 起始印刷页（页码版式不一致处留空，不猜）
  - 单元扉页上的单元导语句（"Do ... and you will ..." 之类）
输出 data/derived/en-rm/<book>/units.json

注意：人教社这两套不是同一系列——三上~六上是「精通」，五下/六下是「PEP（三年级起点）」。
series 字段按版权页标记识别，不靠猜。

用法：python scripts/extract_en_rm.py [en-rm-g3a ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material" / "elementary-school" / "english"
OUT = ROOT / "data" / "derived" / "en-rm"

PUBLISHER = "人教版"

# 兼容旧调用：册次 -> 年级册次文案（discover() 会从文件名重新解析，不依赖这张表）
BOOKS = {
    "en-rm-g3a": "三年级上册", "en-rm-g3b": "三年级下册",
    "en-rm-g4a": "四年级上册", "en-rm-g4b": "四年级下册",
    "en-rm-g5a": "五年级上册", "en-rm-g5b": "五年级下册",
    "en-rm-g6a": "六年级上册", "en-rm-g6b": "六年级下册",
}

PURE_NUM = re.compile(r"^\d{1,3}$")
UNIT_HEAD = re.compile(r"^Unit\s*(\d{1,2})\b\s*(.*)$")
VOLUME_RE = re.compile(r"([三四五六])年级\s*([上下])册")
SERIES_CN = {"三": 3, "四": 4, "五": 5, "六": 6}


def discover() -> list[dict]:
    """扫 raw_material 里的「人教版 …英语…X年级Y册」，自动分配 book_id。

    PEP 册必须靠文件名区分，否则会和精通同册次撞 book_id：
      精通：人教版_义务教育教科书·英语_三年级上册.pdf        -> en-rm-g3a
      PEP ：人教版PEP_义务教育教科书·英语（三年级起点）_三年级下册.pdf -> en-pep-g3b
    """
    found: list[dict] = []
    for p in sorted(RAW.glob("*人教版*英语*.pdf")):
        m = VOLUME_RE.search(p.stem)
        if not m:
            continue
        g, sem = SERIES_CN[m.group(1)], ("a" if m.group(2) == "上" else "b")
        is_pep = "PEP" in p.name or "三年级起点" in p.name
        prefix = "en-pep" if is_pep else "en-rm"
        found.append({
            "book": f"{prefix}-g{g}{sem}",
            "volume": f"{m.group(1)}年级{m.group(2)}册",
            "path": p,
            "hint": "PEP" if is_pep else "精通",
        })
    ids = [f["book"] for f in found]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise SystemExit(f"book_id 撞号（同册次有两本不同系列，文件名需带 PEP 标记）: {sorted(dup)}")
    return found


def detect_series(doc) -> str:
    """版权页上的系列标记：精通 / PEP / 空。"""
    for i in range(min(6, doc.page_count)):
        t = doc[i].get_text()
        if "精通" in t:
            return "精通"
        if "PEP" in t:
            return "PEP"
    return ""


def find_contents(doc) -> int | None:
    """目录页 = 前 20 页里 'Unit' 条目最多的那一页。"""
    best, best_n = None, 0
    for i in range(min(20, doc.page_count)):
        lines = [x.strip() for x in doc[i].get_text().splitlines() if x.strip()]
        n = sum(1 for x in lines if UNIT_HEAD.match(x))
        if n > best_n:
            best, best_n = i, n
    return best if best_n >= 3 else None


def parse_units(doc, page_no: int) -> list[dict]:
    """目录页取 Unit N + 名字；页码只在「Unit N / 名字 / 页码」三行式时采信。"""
    lines = [x.strip() for x in doc[page_no].get_text().splitlines() if x.strip()]
    units: dict[int, dict] = {}
    for idx, line in enumerate(lines):
        m = UNIT_HEAD.match(line)
        if not m:
            continue
        no = int(m.group(1))
        rest = m.group(2).strip()
        start = None
        if rest:
            mn = re.search(r"\s(\d{1,3})$", rest)
            name = rest[:mn.start()].strip() if mn else rest
            if mn:
                start = int(mn.group(1))
        else:
            name = ""
            nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
            if nxt and not PURE_NUM.match(nxt) and not nxt.upper().startswith("CONTENTS"):
                name = nxt
                after = lines[idx + 2] if idx + 2 < len(lines) else ""
                if PURE_NUM.match(after):
                    start = int(after)
        if no not in units and name:
            units[no] = {"no": no, "name": name, "printed_start": start}
    return [units[k] for k in sorted(units)]


def _sentences(lines: list[str]) -> list[str]:
    """把扉页换行拼回句子：纯 ASCII 行连段，再按句末标点切。"""
    buf, chunks = [], []
    for x in lines:
        if re.search(r"[A-Za-z]", x) and not re.search(r"[\u4e00-\u9fff]", x):
            buf.append(x)
        elif buf:
            chunks.append(" ".join(buf))
            buf = []
    if buf:
        chunks.append(" ".join(buf))
    text = " ".join(chunks)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def unit_goal(doc, no: int, name: str) -> tuple[str, int]:
    """在单元扉页取导语。返回 (goal, pdf_page)。导语 = 最长陈述句，去掉 Unit/单元名 标签。

    跳过目录页（含 ≥3 个 Unit 条目标题）与附录页；PEP 册扉页常只印 "Unit One" 而无单元名，
    这类册导语留空，不猜。
    """
    for i in range(doc.page_count):
        raw = doc[i].get_text()
        lines = [x.strip() for x in raw.splitlines() if x.strip()]
        heads = sum(1 for x in lines if UNIT_HEAD.match(x))
        if heads >= 3 or "CONTENTS" in raw:
            continue
        if not any(UNIT_HEAD.match(x) and int(UNIT_HEAD.match(x).group(1)) == no
                   for x in lines):
            continue
        if name not in raw:
            continue
        cands = []
        for s in _sentences(lines):
            s = re.sub(r"Unit\s*\d{1,2}\s*", "", s)
            s = re.sub(rf"^{re.escape(name)}\s*", "", s).strip()
            if "?" in s or s.startswith(("Questions", "Lesson", "Appendix", "Recycle")):
                continue
            if len(re.findall(r"[A-Za-z’']+", s)) >= 4 and len(s) <= 120:
                cands.append(s)
        return (max(cands, key=len) if cands else ""), i + 1
    return "", 0


def extract(book: str, path: Path, volume: str, hint: str) -> tuple[dict, list[dict]]:
    with pymupdf.open(path) as doc:
        cp = find_contents(doc)
        if cp is None:
            raise SystemExit(f"{book}: 找不到目录页")
        units = parse_units(doc, cp)
        series = detect_series(doc)
        out = []
        for k, u in enumerate(units):
            nxt = units[k + 1]["printed_start"] if k + 1 < len(units) else None
            end = (nxt - 1) if (nxt and u["printed_start"]) else None
            # PEP 册扉页版式不同（只有 "Unit One"、无单元名），导语一律留空，不猜
            goal, pdf_page = ("", 0) if series == "PEP" else unit_goal(doc, u["no"], u["name"])
            out.append({
                "unit_id": f"{book}-u{u['no']}",
                "no": u["no"],
                "name": u["name"],
                "pages": {"printed_start": u["printed_start"], "printed_end": end},
                "goal": goal,
                "pdf_opener": pdf_page,
            })
        meta = {
            "book_id": book,
            "subject": "english",
            "publisher": PUBLISHER,
            "series": series or hint,
            "series_hint": hint,
            "volume": volume,
            "title": path.stem,
            "source_pdf": path.relative_to(ROOT).as_posix(),
            "pdf_pages": doc.page_count,
            "units": len(out),
        }
    d = OUT / book
    d.mkdir(parents=True, exist_ok=True)
    (d / "units.json").write_text(
        json.dumps({"book_id": book, "units": out}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    (d / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return meta, out


def main() -> None:
    books = discover()
    want = set(sys.argv[1:])
    if want:
        books = [b for b in books if b["book"] in want]
    if not books:
        raise SystemExit("没有可抽的人教版册（检查 raw_material/elementary-school/english 下文件名）")
    for b in books:
        meta, units = extract(b["book"], b["path"], b["volume"], b["hint"])
        print(f"\n{meta['book_id']}  [{meta['series'] or '?'}]  {meta['pdf_pages']}p  "
              f"{len(units)} 单元  · {meta['title']}")
        for u in units:
            pg = u["pages"]["printed_start"]
            print(f"  U{u['no']:<2} {u['name'][:26]:28s} p{pg if pg else '?':<4} {u['goal'][:52]}")


if __name__ == "__main__":
    main()
