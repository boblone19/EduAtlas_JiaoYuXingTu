"""数学知识点层：把单元内容层 + 单元目标，拼成孩子能看的「这一单元学什么」。

输入
- data/derived/math/<book>/units/<unit_id>.json   内容层（权威）
- data/knowledge/math-g1a/unit_goals.json          单元目标（手写，每条带 from 依据）

输出
- data/derived/math/<book>/knowledge/<unit_id>.json
- data/derived/math/<book>/knowledge_index.json    全册汇总，活动层直接读这个

知识点分四类，全部能回查页码：
- topic    单元主题（就是教材目录里的单元名）
- section  课时（教材用「2. 1～5的加、减法」这种标题分课时；不是每册都印）
- example  例题（例题号 + 题干首句 + 页码）
- practice 做一做 / 试一试 / 练习N（教材安排的练习板块）

用法
    python scripts/build_math_knowledge.py math-g1a
    python scripts/build_math_knowledge.py --all
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "math"
KNOWLEDGE = ROOT / "data" / "knowledge"
BOOKS = [f"math-g{g}{s}" for g in range(1, 7) for s in ("a", "b")]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_unit(book: str, unit: dict, detail: dict, goals: list[dict]) -> dict:
    uid = unit["unit_id"]
    points: list[dict] = []

    points.append({
        "id": f"km:{uid}:topic", "type": "topic", "label": unit["name"],
        "page": unit["page"], "evidence": "toc",
    })
    for s in detail.get("sections", []):
        points.append({
            "id": f"km:{uid}:sec:{s['no']}", "type": "section",
            "label": f"{s['no']}. {s['title']}", "title": s["title"],
            "page": s["page"], "evidence": "section",
        })
    for e in detail["examples"]:
        if not e.get("printed"):
            continue
        # 题干末尾偶尔把页脚页码粘进来（「5-3= 2 5」），页码不带进孩子看的文本
        text = re.sub(r"\s+" + str(e["page"]) + r"\s*$", "", e.get("text", "")).strip()
        # 算式后面还挂着一两个孤立数字（页面上插图里的数），不是算式的一部分，一起剥掉
        tail = re.match(r"(.*=\s*\d+)\s+\d{1,2}$", text)
        if tail:
            text = tail.group(1)
        points.append({
            "id": f"km:{uid}:ex:{e['label']}", "type": "example",
            "label": f"例{e['label']}", "text": text, "page": e["page"],
            "evidence": "example",
        })
    for i, p in enumerate(detail["practices"], 1):
        points.append({
            "id": f"km:{uid}:pr:{i}", "type": "practice", "label": p["label"],
            "block": p["block"], "page": p["page"], "evidence": "practice",
        })

    goal_ids = [g["id"] for g in goals]
    for p in points:
        if goal_ids:
            p["goals"] = goal_ids

    return {
        "unit_id": uid,
        "book_id": book,
        "index": unit["index"],
        "no_cn": unit["no_cn"],
        "kind": unit["kind"],
        "name": unit["name"],
        "pages": {
            "printed_start": unit["page"], "printed_end": unit["printed_end"],
        },
        "goals": goals,
        "points": points,
        "stats": dict(sorted(Counter(p["type"] for p in points).items())),
    }


def run(book: str) -> None:
    base = DERIVED / book
    units = read_json(base / "units.json")["units"]
    meta = read_json(base / "meta.json")

    goals_doc = {"units": {}}
    gp = KNOWLEDGE / book / "unit_goals.json"
    if gp.exists():
        goals_doc = read_json(gp)

    out_dir = base / "knowledge"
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
            "unit_id": u["unit_id"], "index": u["index"], "no_cn": u["no_cn"],
            "kind": u["kind"], "name": u["name"],
            "pages": doc["pages"], "goals": goals, "stats": doc["stats"],
            "points": doc["points"],
        })

    index = {
        "book_id": book, "version": 1, "subject": "math",
        "title": meta["title"], "grade": meta["grade"], "semester": meta["semester"],
        "page_count": meta["page_count"] - meta["page_offset"],
        "units": index_units,
        "stats": {
            "units": len(index_units),
            "numbered_units": sum(1 for u in index_units if u["kind"] == "unit"),
            "examples": sum(u["stats"].get("example", 0) for u in index_units),
            "sections": sum(u["stats"].get("section", 0) for u in index_units),
            "practices": sum(u["stats"].get("practice", 0) for u in index_units),
            "goals": sum(len(u["goals"]) for u in index_units),
        },
        "units_detail": [dict(d, points=d["points"]) for d in docs],
    }
    write_json(base / "knowledge_index.json", index)
    s = index["stats"]
    print(f"{book}: 单元 {s['units']}（编号 {s['numbered_units']}）· 课时 {s['sections']} · "
          f"例题 {s['examples']} · 练习板块 {s['practices']} · 目标 {s['goals']}")


def main() -> None:
    args = sys.argv[1:]
    books = BOOKS if not args or args[0] == "--all" else args
    for b in books:
        if not (DERIVED / b / "units.json").exists():
            print(f"{b}: 跳过（还没跑 extract_math.py）")
            continue
        run(b)


if __name__ == "__main__":
    main()
