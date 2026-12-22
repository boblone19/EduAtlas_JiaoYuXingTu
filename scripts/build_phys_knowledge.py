# -*- coding: utf-8 -*-
"""物理知识点层：把内容层（章/节/小标题）+ 手写章目标，拼成「这一章学什么」。

与 `build_math_knowledge.py` 的差别只有一处：物理的知识颗粒是**节内小标题**，
不是例题（三册合计 14 条例题）。所以点类型多一个 `subhead`，例题反而可能为 0。

输入
- data/derived/phy/<book>/units/<unit_id>.json   内容层（extract_phys_junior.py）
- data/knowledge/<book>/unit_goals.json           章目标（手写，每条带 from 页码依据）

输出
- data/derived/phy/<book>/knowledge/<unit_id>.json
- data/derived/phy/<book>/knowledge_index.json

点类型
- topic    章名（教材目录里的章名）
- section  节（第N节）
- subhead  节内小标题（真正的知识点颗粒）
- practice 练习与应用 / 复习与提高 板块
- example  例题（只有计算类小节有，多数章为 0）

用法
    python scripts/build_phys_knowledge.py phy-g8a phy-g8b phy-g9c
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "phy"
KNOWLEDGE = ROOT / "data" / "knowledge"


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sec_no(section: dict) -> int:
    """「第3节」→ 3。写目标时用它把目标挂到节上。"""
    m = re.search(r"(\d+)", section.get("no", ""))
    return int(m.group(1)) if m else 0


def build_unit(book: str, unit: dict, detail: dict, goals: list[dict]) -> dict:
    uid = unit["unit_id"]
    points: list[dict] = [{
        "id": f"km:{uid}:topic", "type": "topic", "label": unit["name"],
        "page": unit["page"], "evidence": "toc",
    }]

    # 目标按 secs 挂到具体节上；没写 secs 的目标挂全章
    by_sec: dict[int, list[str]] = {}
    for g in goals:
        for s in g.get("secs") or []:
            by_sec.setdefault(int(s), []).append(g["id"])
    all_ids = [g["id"] for g in goals]

    for s in detail.get("sections", []):
        n = sec_no(s)
        gids = by_sec.get(n, []) or all_ids
        points.append({
            "id": f"km:{uid}:sec:{n}", "type": "section",
            "label": f"{s['no']} {s['title']}", "title": s["title"],
            "sec": n, "page": s["page"], "evidence": "section", "goals": gids,
        })
        subs = [h for h in detail.get("subheads", [])
                if h.get("section") == s.get("sid") and not h.get("from")]
        for i, h in enumerate(subs, 1):
            points.append({
                "id": f"km:{uid}:sh:{n}:{i}", "type": "subhead",
                "label": h["name"], "sec": n, "page": h["page"],
                "evidence": "subhead", "goals": gids,
            })
        for pr in [p for p in detail.get("practices", []) if p.get("section") == s.get("sid")]:
            points.append({
                "id": f"km:{uid}:pr:{n}:{len(points)}", "type": "practice",
                "label": pr["label"], "sec": n, "page": pr["page"],
                "evidence": "practice", "goals": gids,
            })
        for e in [e for e in detail.get("examples", []) if e.get("section") == s.get("sid")]:
            points.append({
                "id": f"km:{uid}:ex:{n}:{e.get('no', 0)}", "type": "example",
                "label": "例", "sec": n, "page": e["page"],
                "evidence": "example", "goals": gids,
            })

    return {
        "unit_id": uid, "book_id": book, "index": unit["index"],
        "kind": unit["kind"], "name": unit["name"], "no": unit.get("no"),
        "pages": {"printed_start": unit["page"], "printed_end": unit["printed_end"]},
        "goals": goals, "points": points,
        "stats": dict(sorted(Counter(p["type"] for p in points).items())),
    }


def run(book: str) -> None:
    base = DERIVED / book
    units = read_json(base / "units.json")["units"]
    meta = read_json(base / "meta.json")
    offset = meta.get("page_offset", 0)   # 只用于 page_count，内容层里的页已换算成印刷页

    gp = KNOWLEDGE / book / "unit_goals.json"
    goals_doc = read_json(gp) if gp.exists() else {"units": {}}

    out_dir = base / "knowledge"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*.json"):
        stale.unlink()

    docs, index_units = [], []
    for u in units:
        detail = read_json(base / "units" / f"{u['unit_id']}.json")
        goals = (goals_doc["units"].get(f"u{u['index']}") or {}).get("goals", [])
        doc = build_unit(book, u, detail, goals)
        write_json(out_dir / f"{u['unit_id']}.json", doc)
        docs.append(doc)
        index_units.append({
            "unit_id": u["unit_id"], "index": u["index"], "no": u.get("no"),
            "kind": u["kind"], "name": u["name"], "pages": doc["pages"],
            "goals": goals, "stats": doc["stats"], "points": doc["points"],
        })

    index = {
        "book_id": book, "version": 1, "subject": "phy",
        "title": meta["title"], "grade": meta["grade"], "semester": meta["semester"],
        "page_count": meta["page_count"] - offset,
        "units": index_units,
        "stats": {
            "units": len(index_units),
            "sections": sum(u["stats"].get("section", 0) for u in index_units),
            "subheads": sum(u["stats"].get("subhead", 0) for u in index_units),
            "examples": sum(u["stats"].get("example", 0) for u in index_units),
            "practices": sum(u["stats"].get("practice", 0) for u in index_units),
            "goals": sum(len(u["goals"]) for u in index_units),
        },
        "units_detail": docs,
    }
    write_json(base / "knowledge_index.json", index)
    s = index["stats"]
    print(f"{book}: 章 {s['units']} · 节 {s['sections']} · 小标题 {s['subheads']} · "
          f"例题 {s['examples']} · 练习 {s['practices']} · 目标 {s['goals']}")


def main() -> None:
    args = sys.argv[1:] or ["phy-g8a"]
    for b in args:
        if not (DERIVED / b / "units.json").exists():
            print(f"{b}: 跳过（还没跑 extract_phys_junior.py）")
            continue
        run(b)


if __name__ == "__main__":
    main()
