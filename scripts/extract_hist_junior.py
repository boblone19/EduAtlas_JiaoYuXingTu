# -*- coding: utf-8 -*-
"""初中历史（人教 2024 统编版）结构抽取：单元 → 课 → 课内子目。

只抽结构，不抽正文、不写目标句：
· 单元扉页：《第X单元》+ 单元名（32pt）+ 教材原文的单元要求（11pt，`了解…知道…`）；
· 课：24pt 的「第N课  课名」，课内子目是 13pt 的楷体小标题；
· 「活动课」按教材原样标出来（kind=activity），不是普通课。

源目录里六册只有三册有内容，另三册是 0 字节空文件（见 docs/history-junior-extract.md）。

用法
    python scripts\\extract_hist_junior.py            # 有内容的三册
    python scripts\\extract_hist_junior.py hist-g7a    # 单册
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

BOOKS = {
    # 上册三册有文本层，走本脚本（按字号分层，能抽到子目）
    "hist-g7a": ("中国历史", "七年级", "上册", 7, "a"),
    "hist-g8a": ("中国历史", "八年级", "上册", 8, "a"),
    "hist-g9a": ("世界历史", "九年级", "上册", 9, "a"),
}
# 下册三册是扫描件（无文本层），由 extract_hist_scan.py 处理，别在这里跑：
# 这里跑会把它们的 outline.json 覆盖成空壳。
SCAN_BOOKS = ("hist-g7b", "hist-g8b", "hist-g9b")
# 三册下册一度是 0 字节空文件，现已补齐；真遇到空文件时抽取器会跳过并在 meta 里写明
EMPTY: dict[str, str] = {}

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
UNIT_HEAD = re.compile(r"^第([一二三四五六七八九十]+)单元$")
LESSON_HEAD = re.compile(r"^第\s*(\d{1,2})\s*课\s*(.+)$")
PAGE_NO = re.compile(r"^\d{1,3}$")
# 课内栏目名（11pt 黑体），不是子目
BOXES = ("相关史事", "材料研读", "想一想", "课后活动", "知识拓展", "学史方法", "单元小结",
         "活动课", "读地图", "问题思考", "课后练习", "自我测评", "材料阅读", "每课一得",
         "活动目标", "活动任务", "活动过程")
# 页眉水印 / 版面水印：13pt 也会出现，不能当子目
JUNK = ("内部资料", "请勿外传", "仅供个人学习", "未经授权")
APPENDIX = ("附录", "大事年表", "学史方法")


def clean(s: str) -> str:
    s = (s or "").replace("\u0008", "").replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()


def page_lines(page) -> list[tuple[float, str]]:
    """(字号, 文本) —— 按阅读顺序，字号取本行最大。"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            txt = clean("".join(s["text"] for s in l["spans"]))
            if not txt:
                continue
            sz = max(round(s["size"], 1) for s in l["spans"])
            out.append((sz, txt))
    return out


def find_offset(doc) -> int:
    """扉页页脚的 9pt 纯数字 = 印刷页，offset = PDF 页 − 印刷页。"""
    for i in range(0, min(12, doc.page_count)):
        lines = page_lines(doc[i])
        if not any(UNIT_HEAD.match(t) for _, t in lines):
            continue
        small = [t for sz, t in lines if sz < 10 and PAGE_NO.match(t)]
        if small:
            return i - int(small[-1])
    return 4


def unit_pages(doc) -> list[int]:
    """所有单元扉页的 PDF 页：页内有一行正好是《第X单元》。"""
    out = []
    for i in range(doc.page_count):
        if any(UNIT_HEAD.match(t) and 17 <= sz <= 29 for sz, t in page_lines(doc[i])):
            out.append(i)
    return out


def read_unit_head(doc, page_i: int, offset: int) -> dict:
    lines = page_lines(doc[page_i])
    no_cn, name_parts, goals = "", [], []
    seen_head = False
    for sz, t in lines:
        if not seen_head:
            if UNIT_HEAD.match(t) and 17 <= sz <= 29:
                no_cn = t
                seen_head = True
            continue
        if 30 <= sz <= 34:                       # 单元名 32pt，可能折两行
            name_parts.append(t)
            continue
        if name_parts and 10.6 <= sz <= 11.5:      # 单元要求（教材原文 11pt，逐行收，含被折短的末行）
            if t and not t.startswith(("单元要求", "时间", "事件")) and not t.isdigit():
                goals.append(t)
    no = CN_NUM.get(UNIT_HEAD.match(no_cn).group(1), 0) if no_cn else 0
    # 单元要求在版面上按行折，拼回整段再按句号切 —— 逐行当一条会把句子切两半
    raw = "".join(goals)
    sents = [s.strip() for s in re.split(r"(?<=。)", raw) if len(s.strip()) >= 6]
    return {"no": no, "no_cn": no_cn, "name": clean("".join(name_parts)), "goals": sents}


SUBS_PAT = re.compile(r"^[①-⑳]")          # 脚注序号开头的行是正文碎片


def lessons_in(doc, start: int, end: int, offset: int) -> list[dict]:
    """区间内的课（24pt 第N课）与课内子目（13pt 楷体小标题）。

    跨页陷阱：教材把课首标题印在首页版心中间，标题**上方**还有两三行本课开头正文，
    那里的 13pt 小标题属于新课、不属于上一课。所以每页先把课首行定位出来，
    课首行之前的 13pt 行归本页新课，之后的归该课。
    """
    out = []
    for i in range(start, end):
        lines = page_lines(doc[i])
        cur = out[-1] if out else None
        # 本页课首行
        head_idx, new_lesson = -1, None
        for idx, (sz, t) in enumerate(lines):
            m = LESSON_HEAD.match(t)
            if m and 22 <= sz <= 26:
                no = int(m.group(1))
                title = clean(m.group(2))
                for j in range(idx + 1, min(idx + 3, len(lines))):
                    sz2, t2 = lines[j]
                    if 22 <= sz2 <= 26 and not LESSON_HEAD.match(t2):
                        title = clean(title + (" " if title.endswith("活动课") else "") + t2)
                    else:
                        break
                if cur and cur["no"] == no and cur["title"] == title:
                    continue
                new_lesson = {"no": no, "title": title,
                              "kind": "activity" if title.startswith("活动课") else "lesson",
                              "page": i - offset, "printed_end": i - offset, "subs": []}
                head_idx = idx
                break
        for idx, (sz, t) in enumerate(lines):
            if new_lesson is not None and idx == head_idx:
                out.append(new_lesson)
                cur = new_lesson
                new_lesson = None
                continue
            if new_lesson is not None and 0 <= head_idx and idx < head_idx:
                # 课首标题上方的正文行属于本页新课（教材把标题印在版心中间）
                out.append(new_lesson)
                cur = new_lesson
                new_lesson = None
            if cur is None:
                continue
            if not (12.4 <= sz <= 13.6) or not (2 <= len(t) <= 24):
                continue
            if any(t.startswith(b) for b in BOXES) or any(k in t for k in JUNK):
                continue
            if SUBS_PAT.match(t):
                continue
            if re.match(r"^[（(【\[]", t) and len(t) <= 6:   # 图注残片「（清）」
                continue
            if " " in t and len(t.replace(" ", "")) <= 3:   # 地图标注「西 汉」「东 晋」
                continue
            if " " in t:                                     # 「西 汉」被拆成字距更宽时仍是 2 字
                if len(t.replace(" ", "")) <= 4:
                    continue
            if t not in cur["subs"]:
                cur["subs"].append(t)
        if cur is not None:
            cur["printed_end"] = max(cur["printed_end"], i - offset)
    return out


def read_appendix(doc, start: int, offset: int) -> list[dict]:
    """最后一个单元之后的附录条目（大事年表、学史方法）。只留名字和页码。

    教材的附录标题不是统一字号：七上「中国古代史大事年表（上）」12pt、学史方法正文 11pt，
    所以按文字认、不按字号认。
    """
    out = []
    for i in range(start, doc.page_count):
        for sz, t in page_lines(doc[i]):
            if not (11 <= sz <= 22) or len(t) > 34:
                continue
            if not (t.startswith(APPENDIX) or "大事年表" in t):
                continue
            if len(t) < 4:
                continue
            if not any(x["name"] == t for x in out):
                out.append({"name": t, "page": i - offset})
    return out


def build_book(book: str) -> dict | None:
    name, grade, term, gnum, _t = BOOKS[book]
    cands = sorted(RAW.glob(f"*{name}*{grade}{'上' if term == '上册' else '下'}册.pdf"))
    if not cands:
        print(f"{book}: 缺源 PDF")
        return None
    pdf = cands[0]
    if pdf.stat().st_size == 0:
        print(f"{book}: {pdf.name} 是 0 字节空文件，跳过")
        return None
    doc = pymupdf.open(pdf)
    offset = find_offset(doc)
    heads = unit_pages(doc)
    if not heads:
        print(f"{book}: 没找到单元扉页")
        return None

    units, total_lessons, total_subs = [], 0, 0
    for k, hp in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else doc.page_count
        u = read_unit_head(doc, hp, offset)
        u["page"] = hp - offset
        u["printed_end"] = end - 1 - offset
        u["lessons"] = lessons_in(doc, hp + 1, end, offset)
        # 课的结束页：下一课起始页 - 1（区间末尾的课到单元尾）
        for j, les in enumerate(u["lessons"]):
            les["printed_end"] = (u["lessons"][j + 1]["page"] - 1
                                  if j + 1 < len(u["lessons"]) else u["printed_end"])
        total_lessons += len(u["lessons"])
        total_subs += sum(len(x["subs"]) for x in u["lessons"])
        units.append(u)

    appendix = read_appendix(doc, heads[-1], offset)
    outline = {
        "book_id": book,
        "title": f"义务教育教科书·{name} {grade}{term}",
        "units": units,
        "appendix": appendix,
        "stats": {"units": len(units), "lessons": total_lessons, "subs": total_subs,
                  "appendix": len(appendix)},
    }
    meta = {
        "book_id": book, "subject": "history", "title": outline["title"],
        "grade": gnum, "semester": "a" if term == "上册" else "b",
        "page_count": doc.page_count, "page_offset": offset,
        "source": pdf.name, "edition": "人教 2024 统编版",
        "stats": {"units": len(units), "lessons": total_lessons, "subs": total_subs},
    }
    d = OUT / book
    d.mkdir(parents=True, exist_ok=True)
    (d / "outline.json").write_text(json.dumps(outline, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
    print(f"{book} {name}{grade}{term}: 单元 {len(units)} · 课 {total_lessons} · "
          f"子目 {total_subs} · 附录 {len(appendix)} · 偏移 +{offset}")
    for u in units:
        print(f"  {u['no_cn']} {u['name']}  p{u['page']}-{u['printed_end']} · "
              f"课 {len(u['lessons'])} · 要求 {len(u['goals'])}")
        for les in u["lessons"]:
            flag = "（活动课）" if les["kind"] == "activity" else ""
            print(f"    第{les['no']}课 {les['title']}{flag} p{les['page']}-{les['printed_end']}"
                  f" · 子目 {len(les['subs'])} {les['subs'][:3]}")
    return outline


def main() -> None:
    args = sys.argv[1:]
    books = args or list(BOOKS)
    for b in books:
        build_book(b)
    if not args and EMPTY:
        print("\n这些册的源文件为空，未抽：")
        for k, v in EMPTY.items():
            print(f"  {k} {v}")


if __name__ == "__main__":
    main()
