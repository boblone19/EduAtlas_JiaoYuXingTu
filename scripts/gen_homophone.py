# -*- coding: utf-8 -*-
"""生成「同音字选字」题：词语表里的词，挖掉一个字，从同音字里挑回来。

数据全来自教材本身，不引外部字表：
- 词：书末「词语表」按课分组（每格一个词，`vocab_words`）
- 音：书末「识字表/写字表」的注音（`vocab_table_pinyin` / `write_table_pinyin`），教材自己标的
- 同音：拼音字符串完全一致才算同音（声母、韵母、声调都要一样），不做「近音」

歧义过滤：如果换个同音字还能拼成本册词表里的另一个词（「那里」↔「哪里」），这题就有两个答案，丢掉。

用法：python scripts/gen_homophone.py [book|--all]
输出：data/derived/chn/<book>/homophone.json = {lesson_id: [{w, i, py, a, o}]}
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chn"
BOOKS = [
    "chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b", "chn-g3a", "chn-g3b",
    "chn-g4a", "chn-g4b", "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b",
]
PY_KEYS = ("write_table_pinyin", "vocab_table_pinyin",
           "garden_write_pinyin", "garden_vocab_pinyin")
MIN_OPTIONS = 2          # 答案 + 至少 1 个干扰；两选一也出，只是零干扰（孤字）不出
MAX_FOE = 3              # 干扰最多 3 个（选项最多 4 个）


def dict_pinyin(ch: str) -> str:
    """教材没给这个字的注音时才用字典音（多音字按最常用读音）。"""
    from pypinyin import Style, pinyin

    r = pinyin(ch, style=Style.TONE, heteronym=False)
    return r[0][0] if r and r[0] else ""


def load_book(book: str) -> list[dict]:
    d = DERIVED / book / "lessons"
    if not d.exists():
        return []
    out = []
    for p in sorted(d.glob("*.json")):
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def char_pinyin(lessons: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    """字 → 带声调的拼音。以书末字表为准，字表没有才用正文里的注音。

    返回 (音表, 来源表)；来源 "t" = 教材自己标的音，"d" = 教材没标、用字典补的。
    """
    table: dict[str, str] = {}
    body: dict[str, str] = {}
    for les in lessons:
        for key in PY_KEYS:
            for ch, py in (les.get(key) or {}).items():
                if py and len(ch) == 1:
                    table.setdefault(ch, py)
        for b in les.get("blocks") or []:
            for cell in b.get("char_pinyin") or []:
                ch, py = cell.get("ch", ""), cell.get("pinyin", "")
                if len(ch) == 1 and py:
                    body.setdefault(ch, py)
    src: dict[str, str] = {}
    out = dict(body)
    for ch in body:
        src[ch] = "t"
    for ch, py in table.items():
        out[ch] = py
        src[ch] = "t"
    return out, src


def all_words(books: list[str]) -> set[str]:
    """全书词表（判「换个字还成词」的歧义用，跨册一起看）。"""
    w: set[str] = set()
    for b in books:
        for les in load_book(b):
            w.update(les.get("vocab_words") or [])
    return w


def table_chars(books: list[str]) -> dict[str, str]:
    """全书字表（识字表 + 写字表）的字 → 音。

    只收书末字表的字：这些是教材明确要求认识/会写的。课文正文的注音里有古诗生僻字
    （鹖、孑、鳜、汝……），拿它们当干扰项，孩子根本不认识，「选错」也学不到东西。
    """
    out: dict[str, str] = {}
    for b in books:
        for les in load_book(b):
            for key in PY_KEYS:
                for ch, py in (les.get(key) or {}).items():
                    if py and len(ch) == 1:
                        out.setdefault(ch, py)
    return out


def build(book: str, bookset: set[str], pool: dict[str, str], rng: random.Random) -> dict:
    lessons = load_book(book)
    if not lessons:
        return {}
    pyc, src = char_pinyin(lessons)

    # 同音池：全书字表的字按拼音分组。干扰项必须是教材要求认的字，
    # 拿正文里古诗的生僻字（鹖、孑、鳜）当干扰，选错了也学不到东西。
    groups: dict[str, set[str]] = defaultdict(set)
    for ch, py in pool.items():
        groups[py].add(ch)
    for ch, py in pyc.items():
        if src.get(ch) == "t":
            groups[py].add(ch)

    out: dict[str, list] = {}
    for les in lessons:
        words = les.get("vocab_words") or []
        if not words:
            continue
        items = []
        for w in words:
            if not (2 <= len(w) <= 4):
                continue
            # 词里每个字都要有音（教材优先、缺的用字典补），否则这道题读不出来
            for ch in w:
                if ch not in pyc:
                    pyc[ch] = dict_pinyin(ch)
                    src[ch] = "d"
                    if pyc[ch]:
                        groups[pyc[ch]].add(ch)
            hit = None
            for i, c in enumerate(w):
                py = pyc.get(c)
                if not py:
                    continue
                # 「暖洋洋」「密密麻麻」这类词里有重复字：挖掉一个还剩一个，
                # 填对了看着也像没填，直接跳过
                if w.count(c) > 1:
                    continue
                others = sorted(x for x in groups[py] if x != c)
                if not others:
                    continue
                # 换成这个字还成词（本册/全书词表里有）→ 这题有两个答案，不要
                clean = [x for x in others if (w[:i] + x + w[i + 1:]) not in bookset]
                if not clean:
                    continue
                hit = (i, c, py, clean)
                break
            if not hit:
                continue
            i, c, py, clean = hit
            rng.shuffle(clean)
            items.append({
                "w": w, "i": i, "py": py, "a": c,
                "o": sorted(clean[:MAX_FOE] + [c]),
                "s": src.get(c, "d"),
            })
        if items:
            out[les["lesson_id"]] = items
    return out


def main(argv: list[str]) -> None:
    targets = BOOKS if (not argv or argv[0] in ("--all", "all")) else [argv[0]]
    bookset = all_words(BOOKS)
    pool = table_chars(BOOKS)
    total = 0
    for book in targets:
        data = build(book, bookset, pool, random.Random(20261217))
        p = DERIVED / book / "homophone.json"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        n = sum(len(v) for v in data.values())
        total += n
        print(f"{book}: {len(data)} 课 / {n} 题 -> {p.relative_to(ROOT)}")
    print(f"合计 {total} 题")


if __name__ == "__main__":
    main(sys.argv[1:])
