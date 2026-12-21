# -*- coding: utf-8 -*-
"""补充教材抽取：按「显式页区间」抽指定章，不做目录解析。

为什么另开一个脚本：初中数学的主力抽取器 `extract_math_junior.py` 靠 `parse_toc` 认目录，
而湘教版的目录是三栏排版、章名被拆成「概 率」这种带空格的两行、页码单独成行，
直接套用会得到一堆半截名字。补充册只抽一两章，用人工核对过的印刷页区间反而更稳、
更好审。版面识别（行聚类、例题正则、练习正则、字数统计）全部复用初中版，不重写。

输入：`data/specs/math-supp/<book_id>.json`
    {
      "book_id": "math-g9b-hn",
      "title_suffix": "（节选·第4章 概率）",
      "offset": 7,                      # 印刷页 + offset = PDF 物理页(0 基)
      "note": "……",
      "chapters": [
        {"no": 4, "name": "概率", "page": 119,
         "sections": [{"no": "4.1", "name": "随机事件与可能性", "start": 119, "end": 123}]}
      ]
    }

输出与初中版完全同构：`data/derived/math/<book_id>/` 下的 outline.json、units.json、
units/<uid>.json、sections/<sid>.json、meta.json，外加 `supp.json` 记录节选范围。

用法
    python scripts/extract_math_supp.py math-g9b-hn
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_math_junior import (  # noqa: E402
    DERIVED,
    emit_primary_schema,
    page_rows,
    read_manifest,
    scan_section,
)

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "data" / "specs" / "math-supp"


def main(book_id: str) -> None:
    spec = json.load(open(SPECS / (book_id + ".json"), encoding="utf-8"))
    meta = read_manifest(book_id)
    doc = pymupdf.open(ROOT / meta["rel_path"])
    offset = spec["offset"]
    pages_all = doc.page_count

    out_dir = DERIVED / book_id
    (out_dir / "sections").mkdir(parents=True, exist_ok=True)

    chapters, stats = [], {"chapters": 0, "sections": 0, "examples": 0,
                           "practices": 0, "chars": 0, "no_example_sections": []}
    for ch in spec["chapters"]:
        ch_out = {"no": ch["no"], "name": ch["name"], "page": ch["page"],
                  "kind": "chapter", "sections": []}
        for s in ch["sections"]:
            pdf_start = min(s["start"] + offset, pages_all - 1)
            pdf_end = min(s["end"] + offset, pages_all - 1)
            sc = scan_section(doc, pdf_start, pdf_end, 0, loose_example=True)
            no = s.get("no")
            # 板块（现代技术应用/数学文化这类）没有节号，按「<book>-x<印刷起始页>」编号，
            # 与人教版旁栏板块的 sid 规则一致（见 extract_math_junior.main）。
            if no:
                ch_no, sec_no = no.split(".")
                sid = "%s-c%s-s%s" % (book_id, int(ch_no), int(sec_no))
                kind = "section"
            else:
                ch_no = sec_no = None
                sid = "%s-x%d" % (book_id, s["start"])
                kind = "activity"
            sec = {"ch": int(ch_no) if ch_no else None,
                   "sec": int(sec_no) if sec_no else None,
                   "no": no, "name": s["name"],
                   "page": s["start"], "kind": kind, "sid": sid,
                   "pdf_start": pdf_start, "pdf_end": pdf_end,
                   "printed_end": pdf_end - offset, "span_clamped": False,
                   "examples": sc["examples"], "practices": sc["practices"],
                   "stats": {"examples": len(sc["examples"]),
                             "practices": len(sc["practices"]),
                             "pages": pdf_end - pdf_start + 1, "chars": sc["chars"]}}
            ch_out["sections"].append(sec)
            text = "\n".join("\n".join(page_rows(doc, p))
                             for p in range(pdf_start, pdf_end + 1))
            json.dump({"sid": sid, "chapter": ch["name"], "name": s["name"],
                       "printed_start": s["start"], "printed_end": sec["printed_end"],
                       "text": text},
                      open(out_dir / "sections" / (sid + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            stats["sections"] += 1
            stats["examples"] += len(sc["examples"])
            stats["practices"] += len(sc["practices"])
            stats["chars"] += sc["chars"]
            if not sc["examples"]:
                stats["no_example_sections"].append(sid)
        chapters.append(ch_out)
        stats["chapters"] += 1

    json.dump({"book_id": book_id, "title": meta["title"] + spec.get("title_suffix", ""),
               "edition": meta.get("edition", ""), "toc_page": None, "offset": offset,
               "partial": True, "spec": spec.get("note", ""),
               "chapters": chapters, "stats": stats},
              open(out_dir / "outline.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"partial": True, "chapters": [c["no"] for c in spec["chapters"]],
               "note": spec.get("note", ""), "extractor": "extract_math_supp.py"},
              open(out_dir / "supp.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    emit_primary_schema(book_id, meta, chapters, offset, doc, out_dir)
    # emit 会把 title 写成 manifest 原名，这里补回「节选」字样，并标出这是补充册
    mp = out_dir / "meta.json"
    md = json.load(open(mp, encoding="utf-8"))
    md["title"] = meta["title"] + spec.get("title_suffix", "")
    md["partial"] = True
    md["extractor"] = "extract_math_supp.py"
    json.dump(md, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("%s 偏移+%d · 章 %d · 节 %d · 例 %d · 练习 %d · 正文 %d 字"
          % (book_id, offset, stats["chapters"], stats["sections"], stats["examples"],
             stats["practices"], stats["chars"]))
    if stats["no_example_sections"]:
        print("  无例题的节（需人看）：", ", ".join(stats["no_example_sections"]))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        main(arg)
