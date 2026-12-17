"""给每册生成「同音字辨析」知识扩展卡（data/knowledge/<book>/extra_cards.json）。

为什么用同音字：一副卡片要能站得住脚，最好只依赖教材自己给的注音。
本册书末字表里，同一个音节（含声调）下如果出现两个以上不同的字，
孩子最容易写错、家长最容易讲不清——这类卡不是编出来的知识点，是本册字表的聚类结果。

不覆盖手写卡：`chn-g1a` 已有 3 节示范卡（拼音小史、字源、节气），脚本只往没有卡的课里追加，
同一课里已存在 tag 以「同音字」开头的卡也不再重复生成。

用法
    python scripts/gen_extra_cards.py chn-g2a
    python scripts/gen_extra_cards.py --all
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_knowledge as bk  # noqa: E402  复用注音与字段口径

DERIVED = ROOT / "data" / "derived" / "chn"
KNOW = ROOT / "data" / "knowledge"
BOOKS = [
    "chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b", "chn-g3a", "chn-g3b",
    "chn-g4a", "chn-g4b", "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b",
]
MAX_LINES = 4


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def chars_with_pinyin(lesson: dict) -> dict[str, str]:
    """本课会认字 + 会写字 + 园地字 → {字: 注音}，优先教材注音，缺了用字典兜底。"""
    out: dict[str, str] = {}
    taught = bk.table_pinyin(lesson)
    for field in ("vocab_table", "write_table", "garden_vocab", "garden_write"):
        for ch in lesson.get(field) or []:
            if len(ch) != 1 or not bk.CJK.match(ch):
                continue
            out[ch] = taught.get(ch) or bk.dict_pinyin(ch)
    return out


def build_book(book: str) -> dict:
    lessons = [read_json(p) for p in sorted((DERIVED / book / "lessons").glob("*.json"))]
    lessons = [l for l in lessons if l["type"] != "appendix"]

    per_lesson: dict[str, dict[str, str]] = {}
    by_pinyin: dict[str, list[tuple[str, str, str]]] = defaultdict(list)   # 音 → [(字, 课名, lid)]
    for l in lessons:
        cs = chars_with_pinyin(l)
        per_lesson[l["lesson_id"]] = cs
        for ch, py in cs.items():
            by_pinyin[py].append((ch, l["title"], l["lesson_id"]))

    cards: dict[str, list[dict]] = {}
    for l in lessons:
        lid, cs = l["lesson_id"], per_lesson[l["lesson_id"]]
        lines: list[str] = []
        for ch, py in cs.items():
            mates = [(c, t, i) for c, t, i in by_pinyin[py] if c != ch and i != lid]
            if not mates:
                continue
            seen, names = set(), []
            for c, t, _ in mates:
                if c in seen:
                    continue
                seen.add(c)
                names.append(f"{c}（《{t}》）")
            lines.append(f"· {ch} {py}：本册同音 {'、'.join(names[:3])}")
        if len(lines) < 2:
            continue
        cards[lid] = [{
            "id": f"ex.{lid}.homo",
            "tag": "同音字·本册",
            "title": "读音一样，写字不一样",
            "body": "下面这些字在本册里读音完全相同，字形和意思却不同，抄写和听写时最容易张冠李戴：\n"
                    + "\n".join(lines[:MAX_LINES])
                    + "\n（来源：本册书末字表的注音聚类，不是课外补充。）",
            "ask": "每个字各写一个词，写完读给爸爸妈妈听，说说它们为什么不一样。",
            "source": "textbook",
        }]
    return cards


def main() -> None:
    args = sys.argv[1:]
    books = BOOKS if (not args or args[0] == "--all") else args
    for book in books:
        auto = build_book(book)
        path = KNOW / book / "extra_cards.json"
        doc = read_json(path) if path.exists() else {
            "book_id": book,
            "note": "知识扩展卡：课本之外或有出处的内容，逐张标注来源。",
            "lessons": {},
        }
        doc["book_id"] = book
        added = 0
        for lid, cards in auto.items():
            have = doc["lessons"].setdefault(lid, [])
            if any(c.get("tag", "").startswith("同音字") for c in have):
                continue
            have.extend(cards)
            added += 1
        doc["lessons"] = {k: v for k, v in doc["lessons"].items() if v}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        total = sum(len(v) for v in doc["lessons"].values())
        print(f"{book}: 新增同音字卡 {added} 课，累计 {total} 张卡 / {len(doc['lessons'])} 课")


if __name__ == "__main__":
    main()
