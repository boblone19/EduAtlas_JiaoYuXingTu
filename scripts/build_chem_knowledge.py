# -*- coding: utf-8 -*-
"""化学知识点层：把内容层（单元 / 课题 / 小标题）+ 手写单元目标，拼成「这一单元学什么」。

与 `build_phys_knowledge.py` 的差别：
- 节的序号用内容层给的 `sec`（单元内第几个条目），**不能**从「课题1」「实验活动5」里抠数字——
  化学的课题号和实验活动号各自编，抠数字会撞号（课题1 与 实验活动1）。
- 节有三种 kind：section（课题）/ experiment（实验活动）/ project（跨学科实践活动），
  页面上要分开显示，所以点里带 `sec_kind`。
- 化学没有编号例题（extract 也不抽），example 点恒为 0。

点类型
- topic    单元名
- section  课题 / 实验活动 / 跨学科实践活动
- subhead  课题内的「一、二、」小标题（真正的知识点颗粒）
- practice 练习与应用 板块

用法
    python scripts/build_chem_knowledge.py chem-g9a chem-g9b
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chem"
KNOWLEDGE = ROOT / "data" / "knowledge"


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_unit(book: str, unit: dict, detail: dict, goals: list[dict]) -> dict:
    uid = unit["unit_id"]
    points: list[dict] = [{
        "id": f"km:{uid}:topic", "type": "topic", "label": unit["name"],
        "page": unit["page"], "evidence": "toc",
    }]

    by_sec: dict[int, list[str]] = {}
    for g in goals:
        for s in g.get("secs") or []:
            by_sec.setdefault(int(s), []).append(g["id"])
    all_ids = [g["id"] for g in goals]

    for s in detail.get("sections", []):
        n = int(s.get("sec") or 0)
        gids = by_sec.get(n, []) or all_ids
        points.append({
            "id": f"km:{uid}:sec:{n}", "type": "section",
            "label": f"{s['no']} {s['title']}", "title": s["title"],
            "sec": n, "sec_kind": s.get("kind", "section"),
            "page": s["page"], "evidence": "section", "goals": gids,
        })
        # 兜底点（from: title，整节就一个知识点）不在 subhead 里重复出，节名已经是一条点
        subs = [h for h in detail.get("subheads", [])
                if h.get("section") == s.get("sid") and not h.get("from")]
        for i, h in enumerate(subs, 1):
            points.append({
                "id": f"km:{uid}:sh:{n}:{i}", "type": "subhead",
                "label": h["name"], "sec": n, "sec_kind": s.get("kind", "section"),
                "page": h["page"], "evidence": "subhead", "goals": gids,
            })
        for pr in [p for p in detail.get("practices", []) if p.get("section") == s.get("sid")]:
            points.append({
                "id": f"km:{uid}:pr:{n}:{len(points)}", "type": "practice",
                "label": pr["label"], "sec": n, "sec_kind": s.get("kind", "section"),
                "page": pr["page"], "evidence": "practice", "goals": gids,
            })

    return {
        "unit_id": uid, "book_id": book, "index": unit["index"],
        "kind": unit["kind"], "name": unit["name"], "no": unit.get("no"),
        "no_cn": unit.get("no_cn"),
        "pages": {"printed_start": unit["page"], "printed_end": unit["printed_end"]},
        "goals": goals, "points": points,
        "stats": dict(sorted(Counter(p["type"] for p in points).items())),
    }


def run(book: str) -> None:
    base = DERIVED / book
    units = read_json(base / "units.json")["units"]
    meta = read_json(base / "meta.json")
    offset = meta.get("page_offset", 0)   # 内容层里的页已换算成印刷页，这里只用来还原总页数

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
            "no_cn": u.get("no_cn"), "kind": u["kind"], "name": u["name"],
            "pages": doc["pages"], "goals": goals, "stats": doc["stats"],
            "points": doc["points"],
        })

    index = {
        "book_id": book, "version": 1, "subject": "chem",
        "title": meta["title"], "grade": meta["grade"], "semester": meta["semester"],
        "page_count": meta["page_count"] - offset,
        "units": index_units,
        "stats": {
            "units": len(index_units),
            "sections": sum(u["stats"].get("section", 0) for u in index_units),
            "subheads": sum(u["stats"].get("subhead", 0) for u in index_units),
            "experiments": sum(1 for u in index_units for p in u["points"]
                               if p.get("sec_kind") == "experiment"),
            "projects": sum(1 for u in index_units for p in u["points"]
                            if p.get("sec_kind") == "project"),
            "practices": sum(u["stats"].get("practice", 0) for u in index_units),
            "goals": sum(len(u["goals"]) for u in index_units),
        },
        "units_detail": docs,
    }
    write_json(base / "knowledge_index.json", index)
    s = index["stats"]
    print(f"{book}: 单元 {s['units']} · 节 {s['sections']} · 小标题 {s['subheads']} · "
          f"练习 {s['practices']} · 目标 {s['goals']}")


def main() -> None:
    args = sys.argv[1:] or ["chem-g9a"]
    for b in args:
        if not (DERIVED / b / "units.json").exists():
            print(f"{b}: 跳过（还没跑 extract_chem_junior.py）")
            continue
        run(b)


if __name__ == "__main__":
    main()
