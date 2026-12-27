# -*- coding: utf-8 -*-
"""初中英语（人教 2024 新版）：整页还原模式 + 一单元两节（Section A / Section B）。

切法（标定结果，2026-12-27，D-595）：
  · 每个 Unit 8 页或 10 页：扉页 1 页 → 单元页「单元原页」；Section A 4 页 → 第 1 节；
    Section B 3–5 页（末页含 Project 与 Reflecting）→ 第 2 节。教材没有节号，节号用 U.1 / U.2。
  · Starter Unit 6 页、没有独立扉页（p 第 1 页就是 Section A 首图）：A 3 页、B 3 页（末页含 Project）。
    节号沿用 S1.1 / S1.2 这类写法，左栏按 Starter Unit 分组建下来。
  · 书本 PDF 前置页数：五册实测 off=9（页脚「单元名 + 印刷页码」众数一致，data/derived 里
    meta.page_offset=8 是错的，差一页——用它会整体错位一页，别信）。
  · 版式：与小学英语同一口径「整页还原」——不裁页脚，页码与样张角标留在图内，2.4 倍渲染 + WebP q82；
    图片放学科册目录下的扁平 img/（不套册名层），跨册文件名带书上前缀不会撞。
用法：python scripts/gen_jr_en_pages.py en-g7a [en-g7b ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "raw_material" / "junior-high-school" / "english"
DER = ROOT / "data" / "derived" / "en"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "jr" / "en"

BOOKS = {
    "en-g7a": {"cn": "七年级上册", "pdf": "人教版_义务教育教科书·英语_七年级上册.pdf",
               "off": 9, "edition": "人教版"},
    "en-g7b": {"cn": "七年级下册", "pdf": "人教版_义务教育教科书·英语_七年级下册.pdf",
               "off": 9, "edition": "人教版"},
    "en-g8a": {"cn": "八年级上册", "pdf": "人教版_义务教育教科书·英语_八年级上册.pdf",
               "off": 9, "edition": "人教版"},
    "en-g8b": {"cn": "八年级下册", "pdf": "人教版_义务教育教科书·英语_八年级下册.pdf",
               "off": 9, "edition": "人教版"},
    "en-g9a": {"cn": "九年级上册", "pdf": "人教版_义务教育教科书·英语_九年级上册.pdf",
               "off": 9, "edition": "人教版"},
}

ZOOM = 2.2    # 2.4 倍出图约 116 KB/页，五册 57 MB；降到 2.2 倍 + q80 约 40 MB，纸面字迹看不出差别
QUALITY = 80


def clean(s: str) -> str:
    """抽取时 `We're`/`Let's` 常被切成 `We' re`：撇号后那个空格是断词留下的，抹掉。
    撇号本身也统一成 ASCII `'`——教材排版用的是 ’（U+2019），在中文正文字体下字形偏宽，
    看起来像多空了一格。"""
    return re.sub(r"'(?=\s)[ \t]+", "'", str(s or "").replace("\u2019", "'"))


def clean_q(s: str) -> str:
    """BIG question / Look and share 的问句只留问句本身。

    派生数据是从 PDF 文字块抓的，句末常粘着页脚单元名与页码（`...your school? My School 35`）
    甚至版权水印（`仅供个人学习使用，未经授权不得另做他用`）；到第一个问号为止，水印整段切掉。
    """
    t = clean(s).split("仅供个人学习")[0].strip()
    m = re.search(r"[?？]", t)
    return t[:m.end()] if m else t


def page_webp(doc, printed: int, off: int, out: Path) -> None:
    page = doc[printed + off - 1]
    pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM))
    tmp = out.with_suffix(".png")
    pix.save(tmp)
    Image.open(tmp).convert("RGB").save(out, "WEBP", quality=QUALITY, method=6)
    tmp.unlink()


def unit_label(u: dict) -> str:
    if u["kind"] == "starter":
        return f"Starter Unit {u['no']} {clean(u['name'])}"
    return f"Unit {u['no']} {clean(u['name'])}"


def unit_key(u: dict) -> str:
    return f"s{u['no']}" if u["kind"] == "starter" else f"u{u['no']}"


def build_book(book: str) -> None:
    conf = BOOKS[book]
    cn, off = conf["cn"], conf["off"]
    udir = DER / book / "units"
    units = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(udir.glob("*.json"))]
    units.sort(key=lambda u: (0 if u["kind"] == "starter" else 1, u["no"]))

    doc = fitz.open(RAW / conf["pdf"])
    img_dir = IMG_ROOT / book / "img"
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.webp"):
        f.unlink()

    sections, toc = [], []
    openers = []
    links, ki_units = {}, []
    for u in units:
        key = unit_key(u)
        ps, pe = u["pages"]["printed_start"], u["pages"]["printed_end"]
        a = (u.get("section_pages") or {}).get("a")
        b = (u.get("section_pages") or {}).get("b")
        if u["kind"] == "starter" or not b:
            spans = [("1", "Section A", ps, ps + 2), ("2", "Section B", ps + 3, pe)]
            opener_page = None
        else:
            spans = [("1", "Section A", a, b - 1), ("2", "Section B", b, pe)]
            opener_page = ps
        chapter = unit_label(u)
        rows, sec_links = [], []
        for suffix, title, p0, p1 in spans:
            no = f"{u['no']}.{suffix}" if u["kind"] == "unit" else f"S{u['no']}.{suffix}"
            blocks = []
            for i, printed in enumerate(range(p0, p1 + 1), 1):
                fn = f"{book}-{key}-{suffix}-{i}.webp"
                page_webp(doc, printed, off, img_dir / fn)
                blocks.append({"kind": "fig", "src": f"img/{fn}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            rng = f"第 {p0} 页" if p0 == p1 else f"第 {p0}–{p1} 页"
            sections.append({
                "no": no, "title": title, "chapter": chapter,
                "meta": f"{cn} · {chapter} · 教材 {rng}",
                "footer": f"{title}（{rng}）· {chapter}（教材第 {ps}–{pe} 页）",
                "blocks": blocks,
            })
            rows.append({"no": no, "title": title,
                         "href": f"{book}-{no.replace('.', '-')}.html"})
            sec_links.append({"no": no, "title": title, "pages": [p0, p1],
                              "href": f"{book}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(rows)} 课时", "items": rows})
        links[u["unit_id"]] = {"unit_id": u["unit_id"], "name": clean(u["name"]),
                               "no_cn": None,
                               "pages": {"printed_start": ps, "printed_end": pe},
                               "sections": sec_links}
        obj = [clean(o).rstrip(".") for o in (u.get("objectives") or [])]
        big = clean_q(u.get("big_question") or "")
        goal = (f"BIG question：{big}" if big else "")
        if obj:
            goal = (goal + "　" if goal else "") + "In this unit you will " + " / ".join(obj) + "."
        qs = []
        for x in [u.get("big_question")] + list(u.get("look") or []):
            q = clean_q(x or "")
            if q and q not in qs:
                qs.append(q)
        ki_units.append({
            "unit_id": u["unit_id"],
            "no": u["no"] if u["kind"] == "unit" else f"S{u['no']}",
            "name": clean(u["name"]),
            "lead": big,
            "goal": goal,
            "pages": {"printed_start": ps, "printed_end": pe},
            "questions": qs,
            "vocab": [[clean(w["w"]), clean(w.get("cn", ""))] for w in (u.get("words") or [])],
            "patterns": [],
        })
        if opener_page:
            fn = f"{book}-{key}-0.webp"
            page_webp(doc, opener_page, off, img_dir / fn)
            openers.append({"unit_id": u["unit_id"], "src": f"img/{fn}",
                            "printed": opener_page, "alt": f"教材第 {opener_page} 页"})
    doc.close()

    out = {
        "book_id": book,
        "subject_stage": "en.jhs",
        "patch": "prim_section.css",
        "home_href": "../../../index.html#books-en",
        "home_label": "初中英语",
        "book_label": f"{conf['edition']} · {cn}",
        "out_dir": f"output/web/jr/en/{book}",
        "footer": f"内容取自{conf['edition']}英语{cn}，按教材原页整页还原（右下角页码与样张角标保留在图内）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "unit_opener": 0,
        "openers": openers,
        # 单元页/册桥不是「课时」，右上打印按钮的文案跟着换（小学册没这个字段，仍是「打印本课时」）
        "print_labels": {"unit": "打印本单元", "book": "打印本册"},
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8", newline="\n")
    # 单元页与册桥（scripts/build_en_sections_web.py）要的两份派生数据，与节页同源一次写出
    der = DER / book
    der.mkdir(parents=True, exist_ok=True)
    (der / "section_links.json").write_text(json.dumps({
        "book_id": book,
        "source": f"data/derived/en/{book}/units/*.json（由 scripts/gen_jr_en_pages.py 派生）",
        "units": links,
        "unmatched": [],
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (der / "knowledge_index.json").write_text(json.dumps({
        "book_id": book, "subject": "en", "publisher": "人民教育出版社",
        "edition": conf["edition"], "series": "义务教育教科书（人教版 2024 新版）",
        "volume": cn, "title": f"英语 {cn}", "source_pdf": conf["pdf"],
        "printed_offset": off,
        "note": "单元目标取教材 In this unit you will 原句；Questions 取 BIG question 与 Look and share 三问；"
                "词表取 units/*.json 的 words。",
        "units": ki_units,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    n_fig = sum(1 for s in sections for b in s["blocks"] if b.get("kind") == "fig")
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 课时 / {n_fig} 页图 / {len(openers)} 扉页")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["en-g7a"]:
        build_book(b)
