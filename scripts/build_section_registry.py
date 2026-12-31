# -*- coding: utf-8 -*-
"""生成「节页」全站进度表 data/section_pages.json。

为什么要有这张表：节页这套页面（一课一页）要铺到全站 66 册，得有一份「哪册、哪个学科、
用哪层补丁、一共多少节、已经落下几页」的账。账只能由脚本从既有数据算出来，不许手写
（同 D-233：册清单只在 data/subjects.json 写一份）。

数据来源
    册清单与学段      data/subjects.json 的 subjects[].cards[].books
    每册节数          data/derived/<subject>/<book>/units.json 的 units[].stats.sections 求和
    已落页数          output/web/**/<book>-*.html（文件名 book-sec.html）
补丁归口
    学科 + 学段 → 补丁层。见 docs/section-page-template.md「补丁归口表」。

用法
    python scripts/build_section_registry.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WEB = ROOT / "output/web"

# 学科 + 学段 → 补丁层（通用壳永远是 section_page.css，这里只记补丁那层）
PATCHES = {
    ("math", "primary"): ("math.prim", "prim_section.css", "patch"),
    ("math", "junior"):  ("math.jhs",  "prim_section.css", "patch"),
    ("math", "senior"):  ("math.hs",   "hs_section.css",   "patch"),
    ("chn", "senior"):   ("chn.hs",    "chn_hs_section.css", "full"),  # 待拆成补丁层
    ("en", "primary"):   ("en.prim",   "prim_section.css",  "patch"),  # 小学英语（人教·精通）
}


def sections_of(book: str, subject: str) -> int | None:
    """课时数：取该册 units.json 里各单元的 stats.sections 之和。

    有的册没有拆课时（该字段为 0），这时返回 None —— 不许拿单元数糊弄成课时数。

    英语（en-rm-*）这套册没有 units.json 的 stats.sections，节数是节页体系算出来的，
    记在 section_links.json 的 units{}.sections 里，所以加一条 fallback：
    先认 units.json，认不出来再看 section_links.json，两边都没有才返回 None。
    """
    f = DATA / "derived" / subject / book / "units.json"
    if f.exists():
        units = json.loads(f.read_text(encoding="utf-8")).get("units", [])
        total = sum((u.get("stats") or {}).get("sections", 0) or 0 for u in units)
        if total:
            return total
    sl = DATA / "derived" / subject / book / "section_links.json"
    if sl.exists():
        units = json.loads(sl.read_text(encoding="utf-8")).get("units") or {}
        total = sum(len(u.get("sections") or []) for u in units.values())
        if total:
            return total
    return None


def pages_built(book: str) -> list[str]:
    # 节号里有大写字母的册要算进来（英语复习节是 R-1 / R1-1），只认小写会漏页、把册判成「进行中」
    pat = re.compile(rf"^{re.escape(book)}-[0-9A-Za-z-]+\.html$")
    out = []
    for p in WEB.rglob("*.html"):
        if pat.match(p.name):
            out.append(str(p.relative_to(WEB)).replace("\\", "/"))
    return sorted(out)


def main():
    subjects = json.loads((DATA / "subjects.json").read_text(encoding="utf-8"))
    books = []
    seen = set()
    for sub in subjects["subjects"]:
        for card in sub.get("cards", []):
            for book in card.get("books", []):
                if book in seen:
                    continue
                seen.add(book)
                key = (sub["id"], card["stage"])
                patch = PATCHES.get(key)
                n = sections_of(book, sub["id"])
                built = pages_built(book)
                if not built:
                    status = "待接"
                elif n and len(built) >= n:
                    status = "已落页"
                else:
                    status = "进行中"
                books.append({
                    "book": book,
                    "subject": sub["id"],
                    "subject_name": sub["name"],
                    "stage": card["stage"],
                    "card": card["key"],
                    "label": card["label"],
                    "patch": patch[0] if patch else None,
                    "patch_css": patch[1] if patch else None,
                    "patch_kind": patch[2] if patch else None,
                    "sections": n,
                    "pages_built": len(built),
                    "status": status,
                })

    out = {
        "version": 1,
        "note": "节页全站进度表：由 scripts/build_section_registry.py 从 data/subjects.json + "
                "data/derived/*/units.json + output/web 实际产物算出，不要手改。"
                "改口径请改脚本，再重跑。",
        "shell": "web/templates/section_page.css",
        "patches": {v[0]: {"css": v[1], "kind": v[2]} for v in PATCHES.values()},
        "totals": {
            "books": len(books),
            "books_with_work": sum(1 for b in books if b["pages_built"]),
            "sections_known": sum(b["sections"] or 0 for b in books),
            "pages_built": sum(b["pages_built"] for b in books),
        },
        "books": books,
    }
    path = DATA / "section_pages.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    t = out["totals"]
    print(f"{path.relative_to(ROOT)}  册 {t['books']} / 有产物 {t['books_with_work']} "
          f"/ 已知课时 {t['sections_known']} / 已落页 {t['pages_built']}")
    for b in books:
        if b["pages_built"] or b["patch"]:
            print(f"  {b['book']:<12} {b['label']:<8} 课时={b['sections']!s:<5} "
                  f"已落={b['pages_built']:<4} {b['status']:<4} {b['patch_css'] or '-'}")


if __name__ == "__main__":
    main()
