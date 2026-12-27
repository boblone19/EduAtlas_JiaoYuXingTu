# -*- coding: utf-8 -*-
"""高中英语（人教版 2019 新版）：整页还原模式 + 一单元五课时。

切法（2026-12-28 标定，必修一实测）：
  · 每单元 12 页：扉页 1 页（UNIT n + 主题名 + 格言 + In this unit you will + Look and discuss）
    → 单元页「单元原页」；其余 11 页按教材板块切五课时，两套版式（必修 / 选择性必修）各成一套板块名。
  · 必修版式（必修一/二/三）：听与说 2 → 读与思 2 → 语法与听说 2 → 读与写 2 → 评价·项目·视频 3。
  · 选必版式（选择性必修一~四）：读与思 2 → 语言学习 2 → 听与说 2 → 读与写 2 → 评价·项目·视频 3。
  · 必修一另有 Welcome Unit（10 页，p7–16），单独一单元、两课时。
  · 页脚 offset：必修一实测 printed = pdf − 6（off=7，page_webp 用 printed + off − 1 取页）。
  · 版式与初中英语同一口径「整页还原」：不裁页脚，页码与样张角标留在图内，2.2 倍渲染 + WebP q80。
  · 高中英语**无配套音频素材**（raw_material 下 0 个音频文件），一律不出音频块。

用法：python scripts/gen_hs_en_pages.py en-b1 [--units 1]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "raw_material" / "senior-high-school" / "english"
DER = ROOT / "data" / "derived" / "en"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "hs" / "en"

BOOKS = {
    "en-b1": {"cn": "必修 第一册", "pdf": "人教版_普通高中教科书·英语必修 第一册.pdf", "off": 7},
    "en-b2": {"cn": "必修 第二册", "pdf": "人教版_普通高中教科书·英语必修 第二册.pdf", "off": 7},
    "en-b3": {"cn": "必修 第三册", "pdf": "人教版_普通高中教科书·英语必修 第三册.pdf", "off": 7},
    "en-s1": {"cn": "选择性必修 第一册", "pdf": "人教版_普通高中教科书·英语选择性必修 第一册.pdf", "off": 7},
    "en-s2": {"cn": "选择性必修 第二册", "pdf": "人教版_普通高中教科书·英语选择性必修 第二册.pdf", "off": 7},
    "en-s3": {"cn": "选择性必修 第三册", "pdf": "人教版_普通高中教科书·英语选择性必修 第三册.pdf", "off": 7},
    "en-s4": {"cn": "选择性必修 第四册", "pdf": "人教版_普通高中教科书·英语选择性必修 第四册.pdf", "off": 7},
}

ZOOM = 2.2
QUALITY = 80


def clean(s: str) -> str:
    return re.sub(r"'(?=\s)[ \t]+", "'", str(s or "").replace("\u2019", "'"))


def page_webp(doc, printed: int, off: int, out: Path) -> None:
    page = doc[printed + off - 1]
    pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM))
    tmp = out.with_suffix(".png")
    pix.save(tmp)
    Image.open(tmp).convert("RGB").save(out, "WEBP", quality=QUALITY, method=6)
    tmp.unlink()


def unit_label(u: dict) -> str:
    if u.get("kind") == "welcome":
        return "Welcome Unit"
    return f"Unit {u['no']} {clean(u['name'])}"


def unit_key(u: dict) -> str:
    return "wu" if u.get("kind") == "welcome" else f"u{u['no']}"


def build_book(book: str, only_units: set[str] | None = None) -> None:
    conf = BOOKS[book]
    cn, off = conf["cn"], conf["off"]
    udir = DER / book / "units"
    units = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(udir.glob("*.json"))]
    units.sort(key=lambda u: (0 if u.get("kind") == "welcome" else 1, u.get("no") or 0))
    if only_units:
        units = [u for u in units if unit_key(u) in only_units or str(u.get("no")) in only_units]

    doc = fitz.open(RAW / conf["pdf"])
    img_dir = IMG_ROOT / book / "img"
    img_dir.mkdir(parents=True, exist_ok=True)

    sections, toc, openers = [], [], []
    links, ki_units = {}, []
    for u in units:
        key = unit_key(u)
        ps, pe = u["pages"]["printed_start"], u["pages"]["printed_end"]
        chapter = unit_label(u)
        rows, sec_links = [], []
        for idx, les in enumerate(u["lessons"], 1):
            p0, p1 = les["pages"]
            no = f"{u['no']}.{idx}" if u.get("kind") != "welcome" else f"W{idx}"
            blocks = []
            for i, printed in enumerate(range(p0, p1 + 1), 1):
                fn = f"{book}-{key}-{idx}-{i}.webp"
                page_webp(doc, printed, off, img_dir / fn)
                blocks.append({"kind": "fig", "src": f"img/{fn}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            rng = f"第 {p0} 页" if p0 == p1 else f"第 {p0}–{p1} 页"
            sections.append({
                "no": no, "title": les["title"], "chapter": chapter,
                "meta": f"{cn} · {chapter} · 教材 {rng}（{les['en']}）",
                "footer": f"{les['title']}（{rng}）· {chapter}（教材第 {ps}–{pe} 页）",
                "blocks": blocks,
            })
            rows.append({"no": no, "title": les["title"],
                         "href": f"{book}-{no.replace('.', '-')}.html"})
            sec_links.append({"no": no, "title": les["title"], "pages": [p0, p1],
                              "href": f"{book}-{no.replace('.', '-')}.html"})
        toc.append({"ch": chapter, "em": f"{len(rows)} 课时", "items": rows})
        links[u["unit_id"]] = {"unit_id": u["unit_id"], "name": clean(u["name"]),
                               "no_cn": None,
                               "pages": {"printed_start": ps, "printed_end": pe},
                               "sections": sec_links}
        obj = [clean(o).rstrip(".") for o in (u.get("objectives") or [])]
        quote = clean(u.get("quote") or "")
        goal = f"“{quote}”" if quote else ""
        if obj:
            goal = (goal + "　" if goal else "") + "In this unit, you will " + " / ".join(obj) + "."
        qs = [clean(q) for q in (u.get("questions") or []) if q]
        ki_units.append({
            "unit_id": u["unit_id"],
            "no": "W" if u.get("kind") == "welcome" else u["no"],
            "name": clean(u["name"]),
            "lead": quote,
            "goal": goal,
            # 高中册多两个字段：单元页把「扉页格言」与「In this unit, you will」分开渲染，
            # 长句拼成一段在 justify 下会被拉成方块（U4 格言 + 4 条目标最长）
            "quote": quote,
            "objectives": obj,
            "pages": {"printed_start": ps, "printed_end": pe},
            "questions": qs,
            "vocab": [[clean(w["w"]), clean(w.get("cn", ""))] for w in (u.get("words") or [])],
            "patterns": list(u.get("patterns") or []),
        })
        fn = f"{book}-{key}-0.webp"
        if not (img_dir / fn).exists():
            page_webp(doc, ps, off, img_dir / fn)
        openers.append({"unit_id": u["unit_id"], "src": f"img/{fn}",
                        "printed": ps, "alt": f"教材第 {ps} 页"})
    doc.close()

    out = {
        "book_id": book,
        "subject_stage": "en.hs",
        "patch": "prim_section.css",
        "home_href": "../../../index.html#books-en",
        "home_label": "高中英语",
        "book_label": f"人教版 · {cn}",
        "out_dir": f"output/web/hs/en/{book}",
        "footer": f"内容取自人教版普通高中教科书英语{cn}，按教材原页整页还原"
                  f"（右下角页码与样张角标保留在图内）；本页由 scripts/section_page.py "
                  f"依据 data/sections/{book}.json 渲染。",
        "unit_opener": 0,
        "openers": openers,
        "print_labels": {"unit": "打印本单元", "book": "打印本册"},
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    sec_p = SEC_DIR / f"{book}.json"
    # 只做部分单元时不要覆盖整册内容层：合并已有 sections/toc
    if only_units and sec_p.exists():
        old = json.loads(sec_p.read_text(encoding="utf-8"))
        old_sec = {s["no"]: s for s in old.get("sections", [])}
        for s in sections:
            old_sec[s["no"]] = s
        old_toc = {g["ch"]: g for g in old.get("toc", [])}
        for g in toc:
            old_toc[g["ch"]] = g
        order = [unit_label(u) for u in sorted(
            [json.loads(p.read_text(encoding="utf-8"))
             for p in sorted(udir.glob("*.json"))],
            key=lambda u: (0 if u.get("kind") == "welcome" else 1, u.get("no") or 0))]
        out["sections"] = [old_sec[k] for k in
                           [s["no"] for s in old.get("sections", [])] if k in old_sec]
        for s in sections:
            if s["no"] not in {x["no"] for x in out["sections"]}:
                out["sections"].append(s)
        out["sections"].sort(key=lambda s: (0 if s["no"].startswith("W") else 1, s["no"]))
        out["toc"] = [old_toc[ch] for ch in order if ch in old_toc]
        old_open = {o["unit_id"]: o for o in old.get("openers") or []}
        for o in openers:
            old_open[o["unit_id"]] = o
        out["openers"] = [old_open[k["unit_id"]] for k in ki_units if k["unit_id"] in old_open]
    sec_p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8", newline="\n")

    der = DER / book
    der.mkdir(parents=True, exist_ok=True)
    link_p = der / "section_links.json"
    ki_p = der / "knowledge_index.json"
    if only_units and link_p.exists():
        old = json.loads(link_p.read_text(encoding="utf-8"))
        old["units"].update(links)
        (link_p).write_text(json.dumps(old, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8", newline="\n")
        oldk = json.loads(ki_p.read_text(encoding="utf-8")) if ki_p.exists() else {"units": []}
        by_id = {x["unit_id"]: x for x in oldk.get("units", [])}
        for k in ki_units:
            by_id[k["unit_id"]] = k
        oldk["units"] = [by_id[k["unit_id"]] for k in ki_units if k["unit_id"] in by_id] \
            + [v for k, v in by_id.items() if k not in {x["unit_id"] for x in ki_units}]
        ki_p.write_text(json.dumps(oldk, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8", newline="\n")
    else:
        link_p.write_text(json.dumps({
            "book_id": book,
            "source": f"data/derived/en/{book}/units/*.json（由 scripts/gen_hs_en_pages.py 派生）",
            "units": links,
            "unmatched": [],
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        ki_p.write_text(json.dumps({
            "book_id": book, "subject": "en", "publisher": "人民教育出版社",
            "edition": "人教版", "series": "普通高中教科书（2019 新版）",
            "volume": cn, "title": f"英语 {cn}", "source_pdf": conf["pdf"],
            "printed_offset": off,
            "note": "单元目标取教材扉页 In this unit, you will 原句；Questions 取 Look and discuss；"
                    "格言取扉页引文；词表取书末 Vocabulary 附录按单元号归组。",
            "units": ki_units,
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    n_fig = sum(1 for s in sections for b in s["blocks"] if b.get("kind") == "fig")
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 课时 / {n_fig} 页图 / {len(openers)} 扉页")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("books", nargs="*", default=["en-b1"])
    ap.add_argument("--units", default="", help="只做这些单元，逗号分隔（u1,u2 或 1,2）")
    a = ap.parse_args()
    only = {x.strip() for x in a.units.split(",") if x.strip()} or None
    for b in a.books or ["en-b1"]:
        build_book(b, only)


if __name__ == "__main__":
    main()
