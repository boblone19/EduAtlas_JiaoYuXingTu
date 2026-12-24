# -*- coding: utf-8 -*-
"""从高中语文教材 PDF 的目录页生成「册 → 单元 → 课 → 篇」结构，写到 data/hs/chinese/<code>.json。

目录页几何规整：条目文字左对齐在 x≈184–202，印刷页码在右端（大多在 x≈530 的独立 span，
个别单元标题把页码并在同一串里）。所以按「行簇 + 右端数字」读，不猜字符串边界。

单元三类（+一种附加）：
  reading   阅读单元（第 N 课；自读篇带 *）
  activity  活动单元（如「家乡文化生活」：三项学习活动）
  whole     整本书阅读单元（如《乡土中国》）
  recital   册末「古诗词诵读」：无序号的篇目清单
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material/senior-high-school/chinese"
OUT = ROOT / "data/hs/chinese"

BOOKS = [
    ("chn-a-g1a", "必修 上册", "人教版_普通高中教科书·语文必修 上册.pdf", 1),
    ("chn-a-g1b", "必修 下册", "人教版_普通高中教科书·语文必修 下册.pdf", 2),
    ("chn-a-x1", "选择性必修 上册", "人教版_普通高中教科书·语文选择性必修 上册.pdf", 3),
    ("chn-a-x2", "选择性必修 中册", "人教版_普通高中教科书·语文选择性必修 中册.pdf", 4),
    ("chn-a-x3", "选择性必修 下册", "人教版_普通高中教科书·语文选择性必修 下册.pdf", 5),
]

UNIT_RE = re.compile(r"^第([一二三四五六七八])单元")
TAIL_NUM = re.compile(r"\s(\d{1,3})$")
HEAD_NUM = re.compile(r"^(\d{1,2})\s")
SKIP = re.compile(r"单元学习任务|学习活动|学习提示|^目\s*录$")


def rows(page) -> list[dict]:
    """目录页行簇：{text（页码已剥掉）, page（印刷页码）, size}。"""
    spans = []
    for blk in page.get_text("dict")["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for sp in ln["spans"]:
                if not sp["text"].strip():
                    continue
                spans.append({"t": sp["text"], "x0": sp["bbox"][0],
                              "base": sp["origin"][1], "size": round(sp["size"], 1)})
    spans.sort(key=lambda s: (s["base"], s["x0"]))
    out: list[dict] = []
    for sp in spans:
        if sp["base"] > 770 and "目录" not in sp["t"]:
            continue
        if out and abs(sp["base"] - out[-1]["base"]) < 3:
            out[-1]["spans"].append(sp)
        else:
            out.append({"spans": [sp], "base": sp["base"]})
    for r in out:
        ss = sorted(r["spans"], key=lambda s: s["x0"])
        num = [s for s in ss if s["x0"] > 500 and re.fullmatch(r"\d{1,3}", s["t"].strip())]
        text = re.sub(r"\s+", " ", "".join(s["t"] for s in ss if s["x0"] <= 500)).strip()
        page = int(num[-1]["t"]) if num else None
        m = TAIL_NUM.search(text)
        if page is None and m:
            page = int(m.group(1))
        if num or m:
            text = re.sub(r"\s*\d{1,3}$", "", text).strip()
        r["page"] = page
        r["text"] = text
        r["size"] = max(s["size"] for s in ss)
    return out


def toc_pages(doc) -> list[int]:
    """目录页：从「目录」所在页起，到出现 21pt 单元开篇标题为止。"""
    pages = []
    started = False
    for i in range(2, 16):
        rs = rows(doc[i])
        if not started:
            if any("目录" in r["text"] for r in rs):
                started = True
                pages.append(i + 1)
            continue
        if any(r["size"] >= 18 for r in rs):
            break
        pages.append(i + 1)
    return pages


def parse_book(doc) -> dict:
    units: list[dict] = []
    cur_unit = None
    cur_lesson = None
    all_rows = []
    for pno in toc_pages(doc):
        all_rows += [(pno, r) for r in rows(doc[pno - 1])]

    skip = set()
    for i, (pno, r) in enumerate(all_rows):
        if i in skip:
            continue
        t = r["text"]
        if not t or SKIP.search(t):
            continue
        m = UNIT_RE.match(t)
        if m:
            theme = t[m.end():].strip()
            kind = "reading"
            if theme.startswith("整本书阅读"):
                kind, theme = "whole", theme.replace("整本书阅读", "").strip()
            elif theme:
                kind = "activity"
            page = r["page"]
            # 两行式单元头：主题（或「整本书阅读」下的书名）排在下一行，页码也在那一行
            if i + 1 < len(all_rows):
                nxt = all_rows[i + 1][1]
                if nxt["page"] and len(nxt["text"]) <= 24 and not HEAD_NUM.match(nxt["text"]) \
                        and not UNIT_RE.match(nxt["text"]) and not SKIP.search(nxt["text"]):
                    if not theme or theme.isdigit():
                        theme = nxt["text"]
                    page = page or nxt["page"]
                    if kind == "reading" and nxt["text"].startswith("整本书阅读"):
                        kind = "whole"
            # 有主题名的单元就是活动单元（家乡文化生活 / 词语积累与词语解释 / 逻辑的力量…）
            if kind == "reading" and theme:
                kind = "activity"
            cur_unit = {"no": m.group(1), "kind": kind, "theme": theme,
                        "lessons": [], "items": [], "page": page}
            units.append(cur_unit)
            cur_lesson = None
            continue
        if t.startswith("古诗词诵读"):
            cur_unit = {"no": "诵", "kind": "recital", "theme": "古诗词诵读",
                        "lessons": [], "items": [], "page": r["page"]}
            units.append(cur_unit)
            cur_lesson = None
            continue
        if cur_unit is None:
            continue
        if cur_unit["kind"] in ("activity", "whole"):
            if r["page"]:
                cur_unit["items"].append({"title": t, "page": r["page"]})
            continue
        if cur_unit["kind"] == "recital":
            if r["page"]:
                title, _, author = t.partition("/")
                cur_unit["items"].append({"title": title.strip(),
                                          "author": author.strip(), "page": r["page"],
                                          "self": t.lstrip().startswith("*")})
            continue
        num = HEAD_NUM.match(t)
        if num and (r["page"] or (i + 1 < len(all_rows) and all_rows[i + 1][1]["page"]
                                  and all_rows[i + 1][1]["text"].startswith("——"))):
            rest = t[num.end():].strip()
            star = rest.startswith("*")
            rest = rest.lstrip("*").strip()
            title, _, author = rest.partition("/")
            page = r["page"]
            # 长标题折行：书名号外的副标题排下一行（「——记首届国家最高科技奖…/沈英甲 32」）
            if i + 1 < len(all_rows):
                nxt = all_rows[i + 1][1]
                if nxt["text"].startswith("——") and nxt["page"]:
                    sub, _, sub_auth = nxt["text"].partition("/")
                    title = (title + sub).strip()
                    author = author or sub_auth.strip()
                    page = page or nxt["page"]
                    skip.add(i + 1)
            cur_lesson = {"no": int(num.group(1)), "title": title.strip(),
                          "author": author.strip(),
                          "pieces": [{"seq": 1, "title": title.strip(),
                                      "author": author.strip(),
                                      "page": page, "self": star}]}
            cur_unit["lessons"].append(cur_lesson)
            continue
        if cur_lesson is None or not r["page"]:
            continue
        # 目录里「单元学习任务 / 单元研习任务」也带页码，但它不是篇目：
        # 当成第二篇会把任务标题挂到最后一课的标题串上（「天文学上的旷世之争 · 单元研习任务」），
        # 课页又拿它当篇名渲染。任务正文另有 chn_layout 的 tail 切分负责。
        if t.startswith(("单元学习任务", "单元研习任务")):
            continue
        star = t.lstrip().startswith("*")
        body = t.lstrip().lstrip("*").strip()
        title, _, author = body.partition("/")
        cur_lesson["pieces"].append({"seq": len(cur_lesson["pieces"]) + 1,
                                     "title": title.strip(), "author": author.strip(),
                                     "page": r["page"], "self": star})
    return {"units": units}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for code, label, fname, grade in BOOKS:
        doc = fitz.open(RAW / fname)
        data = {"code": code, "label": label, "grade": grade,
                "pdf": f"raw_material/senior-high-school/chinese/{fname}",
                "page_count": doc.page_count, **parse_book(doc)}
        units = data["units"]
        lessons = sum(len(u["lessons"]) for u in units if u["kind"] == "reading")
        pieces = sum(len(l["pieces"]) for u in units if u["kind"] == "reading"
                     for l in u["lessons"])
        data["counts"] = {"units": len(units), "lessons": lessons, "pieces": pieces,
                          "notes": "pieces 只统计阅读单元；活动/整本书/诵读见 items"}
        (OUT / f"{code}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{code:8s} {label:10s} 单元 {len(units):2d} · 阅读课 {lessons:2d} · 篇 {pieces:3d}"
              f" | PDF {doc.page_count} 页")
        for u in units:
            print(f"   第{u['no']}单元[{u['kind'][:4]}] p{u['page']} "
                  f"课 {len(u['lessons'])} / 篇 {sum(len(l['pieces']) for l in u['lessons'])}"
                  f" / 其他 {len(u['items'])}   {u['theme']}")


if __name__ == "__main__":
    main()
