"""把 24 册压成一份轻索引，生成「搜一搜」静态页 output/web/search.html。

索引只收能搜的东西，不收全文：
- 语文每课：课题、生字（带注音）、课文里的词语/短语（截断）、单元名
- 数学每单元：单元名、课时名、例题题干（截断）、单元目标（截断）

用法
    python scripts/build_search.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates"
CHN = ROOT / "data" / "derived" / "chn"
MATH = ROOT / "data" / "derived" / "math"
EN = ROOT / "data" / "derived" / "en"
OUT = ROOT / "output" / "web"

BOOKS = ["g1a", "g1b", "g2a", "g2b", "g3a", "g3b", "g4a", "g4b", "g5a", "g5b", "g6a", "g6b",
         # 初中六册（人教七上–九下）：索引结构与小学一致（units_detail），直接进同一份索引
         "g7a", "g7b", "g8a", "g8b", "g9a", "g9b"]
# 英语只收已打通版式的 6 册；五下、六下没有内容层（见 D-051）
EN_BOOKS = ["g3a", "g3b", "g4a", "g4b", "g5a", "g5b", "g6a", "g6b"]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


def chn_rows(book: str) -> list[dict]:
    base = CHN / book
    index = read_json(base / "knowledge_index.json")
    unit_of = {}
    for u in index["units"]:
        for lid in u.get("lessons", []):
            unit_of[lid] = u.get("name") or ""

    rows = []
    for item in index["lessons"]:
        lid = item["lesson_id"]
        kpath = base / "knowledge" / f"{lid}.json"
        knowledge = read_json(kpath) if kpath.exists() else {"points": []}

        chars = []
        for p in knowledge.get("points", []):
            if p.get("type") in ("read_char", "write_char") and p.get("label"):
                chars.append(p["label"] + (p.get("pinyin") or ""))

        words = []
        cpath = base / "lessons" / f"{lid}.json"
        if cpath.exists():
            content = read_json(cpath)
            for b in content.get("blocks", []):
                if b.get("kind") != "vocab":
                    continue
                t = clip(b.get("text"), 24)
                if t and t not in words:
                    words.append(t)
                if len(words) >= 6:
                    break

        rows.append({
            "b": book,
            "t": item["title"],
            "u": unit_of.get(lid, ""),
            "l": lid,
            "p": [item["pages"]["printed_start"], item["pages"]["printed_end"]],
            "k": " ".join(chars[:40]),
            "w": " / ".join(words),
        })
    return rows


def math_rows(book: str) -> list[dict]:
    index = read_json(MATH / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        sections = [p["label"] for p in u.get("points", []) if p.get("type") == "section"]
        examples = [p.get("text") or p.get("label", "") for p in u.get("points", [])
                    if p.get("type") == "example"]
        goals = [g["text"] for g in u.get("goals", [])]
        rows.append({
            "b": book,
            "n": (u.get("no_cn") + "、" if u.get("no_cn") else "") + u["name"],
            "u": u["unit_id"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "s": " ".join(clip(s, 18) for s in sections[:6]),
            "e": " ".join(clip(e, 26) for e in examples[:6]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
        })
    return rows


def en_rows(book: str) -> list[dict]:
    """英语：一行一个单元。句子和词表压进两个字段，搜「mooncake」和搜「How are you」都落在同一个单元上。"""
    base = EN / f"en-{book}"
    index = read_json(base / "units.json")
    rows = []
    for u in index["units"]:
        d = read_json(base / "units" / f"{u['unit_id']}.json")
        words = " · ".join(f"{w['w']} {w['zh']}" for w in d["words"] if w.get("zh"))
        sents = " ".join(s["t"] for s in d["sentences"])
        rows.append({
            "b": f"en-{book}",
            "n": f"Unit {u['no']} {u['name']}",
            "u": u["unit_id"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "th": clip(d.get("theme") or "", 40),
            "w": clip(words, 300),
            "s": clip(sents, 640),
        })
    return rows


def main() -> None:
    chn, math, en = [], [], []
    for b in BOOKS:
        # 初中只有数学，`chn-g7a` 这类目录不存在
        if (CHN / f"chn-{b}" / "knowledge_index.json").exists():
            chn += chn_rows(f"chn-{b}")
        math += math_rows(f"math-{b}")
    for b in EN_BOOKS:
        en += en_rows(b)

    payload = json.dumps({"chn": chn, "math": math, "en": en},
                         ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (TPL / "search.html").read_text(encoding="utf-8")
    html = (html.replace("{{CSS}}", (TPL / "style.css").read_text(encoding="utf-8"))
                .replace("{{INDEX_JSON}}", payload))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "search.html").write_text(html, encoding="utf-8")

    size = (OUT / "search.html").stat().st_size / 1024
    print(f"-> output/web/search.html  {size:.0f} KB")
    print(f"索引：语文 {len(chn)} 课 · 数学 {len(math)} 单元 · 英语 {len(en)} 单元 · 数据 {len(payload) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
