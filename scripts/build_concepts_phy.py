# -*- coding: utf-8 -*-
"""物理知识点层（D-337 第一步）：把 phy 三册的 119 条单元目标抬成概念点，字段对齐 concepts.json。

做法与化学那一层一样，只是规模大一点：一条 goal = 一个点，id 原样用（pg:phy-g8a:u1:g1），
名字用 goal 原文，页取 goal 的 `from` 里第一个印刷页码（没有就退回单元起始页）。
不重抽、不合并、不拆细——物理的 micro-topic 级重拆是后面的事。

产物：data/derived/concepts_phy.json
"""
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "derived", "concepts_phy.json")
PG = re.compile(r"p(\d+)")


def page_of(goal, unit):
    m = PG.search(goal.get("from") or "")
    if m:
        return int(m.group(1))
    p = unit.get("pages") or {}
    return p.get("printed_start")


def main():
    pts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "derived", "phy", "*",
                                             "knowledge_index.json"))):
        book = os.path.basename(os.path.dirname(path))
        j = json.load(io.open(path, encoding="utf-8"))
        for u in j.get("units_detail") or []:
            for g in u.get("goals") or []:
                if not g.get("id") or not (g.get("text") or "").strip():
                    continue
                pts.append({
                    "id": g["id"],
                    "subject": "phy",
                    "name": g["text"].strip(),
                    "book_id": u.get("book_id") or book,
                    "grade": j["grade"],
                    "semester": j["semester"],
                    "unit_id": u["unit_id"],
                    "unit_index": u.get("index"),
                    "unit_name": u.get("name") or "",
                    "printed_page": page_of(g, u),
                    "type": g.get("type") or "concept",
                    "source": "phy-goal",
                })
    payload = {
        "version": 1,
        "note": "物理知识点层：由 scripts/build_concepts_phy.py 从 phy 各册 knowledge_index 的 "
                "units_detail[].goals 搬运（一条目标 = 一个点，id 原样），不重抽、不拆细。"
                "字段与 concepts.json 对齐，好让 clean 图与册页共用一套口径。",
        "stats": {"concepts": len(pts), "books": len({p["book_id"] for p in pts})},
        "concepts": pts,
    }
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(
        json.dumps(payload, ensure_ascii=False, indent=1))
    print("物理知识点层：%d 点 · %d 册 → %s"
          % (len(pts), payload["stats"]["books"], os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    sys.exit(main())
