"""初中语文（七上–九下）：把 outline.json 翻译成节页体系要的 toc.json + knowledge_index.json。

初中源数据是 `extract_chn_junior.py` 抽的 `outline.json`（单元 → 条目），
小学是 `extract_chinese.py` 抽的 `lessons/*.json` + `knowledge_index.json`。
节页这条链路（gen_chn_pages → gen_section_links → build_chn_web → check_section_links）
只认小学那一套，所以这一层只做格式翻译，不改任何正文内容：

- 条目 → 节：`ke` 走 `X.N`（课文按单元内顺序编号），其余（任务一/二/三、阅读综合实践、
  写作、整本书阅读、专题学习活动、课外古诗词诵读、综合性学习、名著导读、口语交际）
  走 `X.r`、`X.r2`…，与小学「语文园地固定 X.r」同一个口径。
- 节的范围：本条目页 → 下一条目页 - 1；单元末条到 `printed_end`，缺的用下一单元扉页 - 1，
  再缺就用全册页数兜底。
- 单元页码范围以节汇总为准（gen_chn_pages.py 会回写一遍，这里先给一份自洽的）。

用法：python scripts/gen_chn_junior_toc.py chn-g7a [chn-g7b ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DER = ROOT / "data" / "derived" / "chn"

# 条目 kind → 知识点类型（只影响索引里的 by_type 统计与检索分组，不影响页面）
TYPE_OF = [
    ("课外古诗词", "poem"),
    ("整本书阅读", "book"),
    ("名著导读", "book"),
    ("写作", "writing"),
    ("口语交际", "oral"),
    ("综合性学习", "activity"),
    ("专题学习活动", "activity"),
    ("阅读综合实践", "practice"),
]


def type_of(kind: str) -> str:
    if kind == "ke":
        return "reading"
    for key, val in TYPE_OF:
        if key in kind:
            return val
    return "practice"


def clean(s: str) -> str:
    s = re.sub(r"[\r\n]+", "", s or "")
    s = re.sub(r"\s{2,}", "　", s).strip("　 ")
    return s


def item_title(it: dict) -> str:
    if it.get("kind") == "ke":
        t = clean(it.get("title") or "")
        # 「一着惊海天 ——目击…」这种跨行标题，把破折号前的空格收掉
        return re.sub(r"\s*——\s*", "——", t)
    t = clean(it.get("name") or it.get("kind") or "")
    # 「《朝花夕拾》　精读、略读」这种一段里两个小标题，中间的空档收成一个间隔号
    return t.replace("　", "·")


def build(book: str) -> None:
    base = DER / book
    outline = json.loads((base / "outline.json").read_text(encoding="utf-8"))
    # outline.page_count 是 PDF 页数，末条兜底要用**印刷页**上限，否则会越过 PDF 末页
    total_pages = int(outline.get("page_count") or 0) - int(outline.get("page_offset") or 0)
    units = [u for u in outline["units"] if u.get("items")]

    toc, ki_units, ki_lessons = [], [], []
    for ui, u in enumerate(units, 1):
        uid = f"u{ui}"
        name = u["name"]
        items = [x for x in u["items"] if x.get("page")]
        # 单元末条的结束页：优先 printed_end，其次下一单元扉页 - 1，最后全册页数
        nxt_page = None
        for w in outline["units"]:
            if w is u:
                continue
            if w.get("page") and w["page"] > u["page"]:
                nxt_page = w["page"] if nxt_page is None else min(nxt_page, w["page"])
        tail = u.get("printed_end") or ((nxt_page - 1) if nxt_page else total_pages)

        lessons, n_ke, n_other, lids = [], 0, 0, []
        for i, it in enumerate(items):
            end = (items[i + 1]["page"] - 1) if i + 1 < len(items) else tail
            end = max(int(end), int(it["page"]))
            if it.get("kind") == "ke":
                n_ke += 1
                part = f"l{n_ke}"
            else:
                n_other += 1
                part = "r" if n_other == 1 else f"r{n_other}"
            title = item_title(it)
            lessons.append({
                "kind": "lesson" if it.get("kind") == "ke" else "extra",
                "no": it.get("no"),
                "title": title,
                "page": int(it["page"]),
                "page_end": int(end),
                "marker": None,
                "label": None,
                "skim": bool(it.get("self_read")),
                "unit": name,
                "seq": i + 1,
                "id_part": part,
                "_book": book,
                "_unit_no": ui,
            })
            lid = f"{book}-{uid}-{part}"
            lids.append(lid)
            ki_lessons.append({
                "lesson_id": lid,
                "unit_id": uid,
                "unit": name,
                "title": title,
                "type": type_of(it.get("kind") or ""),
                "pages": {"printed_start": int(it["page"]), "printed_end": int(end)},
                "stats": {},
                "points": 0,
                "goals": [],
                "extras": 0,
            })
        if not lessons:
            continue

        toc.append({"name": name, "lessons": lessons})
        pgs = [(l["page"], l["page_end"]) for l in lessons]
        ki_units.append({
            "unit_id": uid,
            "name": name,
            "goals": [],
            "lessons": lids,
            "pages": {"printed_start": min(p[0] for p in pgs), "printed_end": max(p[1] for p in pgs)},
        })

    by_type: dict[str, int] = {}
    for l in ki_lessons:
        by_type[l["type"]] = by_type.get(l["type"], 0) + 1
    index = {
        "book_id": book,
        "version": 1,
        "taxonomy_version": 1,
        "subjects": [],
        "units": ki_units,
        "lessons": ki_lessons,
        "stats": {
            "lessons": len(ki_lessons),
            "by_type": by_type,
            "points": 0,
            "with_extras": 0,
        },
    }

    (base / "toc.json").write_text(json.dumps(toc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (base / "knowledge_index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    npg = sum(l["page_end"] - l["page"] + 1 for g in toc for l in g["lessons"])
    print(f"{book}: {len(toc)} 单元 / {len(ki_lessons)} 节 / {npg} 页")
    for g in toc:
        print(f"  {g['name']}: " + "、".join(f"{l['id_part']} {l['title'][:12]}" for l in g["lessons"]))


if __name__ == "__main__":
    for b in sys.argv[1:]:
        build(b)
