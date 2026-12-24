# -*- coding: utf-8 -*-
"""化学知识点层（D-336 第一步）：把 chem 的 80 条单元目标抬成概念点，字段对齐 concepts.json。

为什么要有这一层：clean 图的点只来自 concepts.json + concepts_supplement.json（语数英 881 点），
化学的 80 条目标（goals）虽然早就在 knowledge_index 里、并且 map3d-pair 已经当成星点在画，
但它们从来没进过图的 meta，所以一条边都连不上、册页也答不出「先会 / 解锁」。

做法就是搬运，不重新解释：一条 goal = 一个点，id 原样用（pg:chem-g9a:u1:g1），名字用 goal 原文，
页取 goal 的 `from` 里第一个印刷页码（没有就退回单元起始页）。不改写、不合并、不拆细。

产物：data/derived/concepts_chem.json
"""
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "derived", "concepts_chem.json")
PG = re.compile(r"p(\d+)")


def page_of(goal, unit):
    m = PG.search(goal.get("from") or "")
    if m:
        return int(m.group(1))
    p = unit.get("pages") or {}
    return p.get("printed_start")


def main():
    pts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "derived", "chem", "*",
                                             "knowledge_index.json"))):
        book = os.path.basename(os.path.dirname(path))
        j = json.load(io.open(path, encoding="utf-8"))
        for u in j.get("units_detail") or []:
            for g in u.get("goals") or []:
                if not g.get("id") or not (g.get("text") or "").strip():
                    continue
                pts.append({
                    "id": g["id"],
                    "subject": "chem",
                    "name": g["text"].strip(),
                    "book_id": u.get("book_id") or book,
                    "grade": j["grade"],
                    "semester": j["semester"],
                    "unit_id": u["unit_id"],
                    "unit_index": u.get("index"),
                    "unit_name": u.get("name") or "",
                    "printed_page": page_of(g, u),
                    "type": g.get("type") or "concept",
                    "source": "chem-goal",
                })
    payload = {
        "version": 1,
        "note": "化学知识点层：由 scripts/build_concepts_chem.py 从 chem 各册 knowledge_index 的 "
                "units_detail[].goals 搬运（一条目标 = 一个点，id 原样），不重抽、不拆细。"
                "字段与 concepts.json 对齐，好让 clean 图与册页共用一套口径。",
        "stats": {"concepts": len(pts), "books": len({p["book_id"] for p in pts})},
        "concepts": pts,
    }
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    print("化学知识点层：%d 点 · %d 册 → %s"
          % (len(pts), payload["stats"]["books"], os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    sys.exit(main())
