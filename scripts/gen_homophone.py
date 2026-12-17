# -*- coding: utf-8 -*-
"""生成「同音字选字」题：一个词里挖掉一个字，从同音字里挑回来。

数据全来自教材本身，不引外部字表：
- 词：书末「词语表」按课分组（每格一个词，`vocab_words`）
      一、二年级没有词语表 → 换成「本册正文里的相邻双字，且这个词在全 12 册词表里出现过」
      （课文正文切出来的「天安」「么办」「来做」这类片段，词表里没有，自然被挡掉）
- 音：书末「识字表/写字表」的注音（`vocab_table_pinyin` / `write_table_pinyin`），教材自己标的
- 同音：拼音字符串完全一致才算同音（声母、韵母、声调都要一样），不做「近音」

歧义过滤：如果换个同音字还能拼成本册词表里的另一个词（「那里」↔「哪里」），这题就有两个答案，丢掉。

挂靠：有词语表的册，题挂在这一课；一二年级换成「挖的那个字是本课的生字」才挂过来，
所以题跟着教材进度走，不会在学「人」的那课考「创」。

用法：python scripts/gen_homophone.py [book|--all]
输出：data/derived/chn/<book>/homophone.json = {lesson_id: [{w, i, py, a, o, s}]}
"""
from __future__ import annotations

import json
import random
import re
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
SEG = re.compile(r"[\u4e00-\u9fff]+")   # 正文按连续汉字切段，避免跨标点撮合出假词
APPENDIX = re.compile(r"-a\d+$")         # 书末附录（识字表/写字表整页）不是课文，不出题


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


def lesson_char_set(les: dict) -> set[str]:
    """这一课书末字表里的字（识字表 + 写字表 + 园地）。"""
    s: set[str] = set()
    for key in PY_KEYS:
        s.update((les.get(key) or {}).keys())
    return s


def all_body_pairs(books: list[str]) -> set[str]:
    """全书正文里出现过的相邻双字（含「天安」这种三字词切出来的片段）。

    只给一二年级用：那两册没有词语表，判「换个字还成词」没有依据，
    退一步认「全书正文里出现过这个双字」。`他们` 挖「他」时，干扰项「她」要挡掉——
    「她们」在别的册里出现过 31 次，靠这条能兜住。
    """
    out: set[str] = set()
    for b in books:
        for les in load_book(b):
            for blk in les.get("blocks") or []:
                if blk.get("kind") != "body":
                    continue
                for seg in SEG.findall(blk.get("text", "")):
                    for i in range(len(seg) - 1):
                        out.add(seg[i:i + 2])
    return out


def build(book: str, bookset: set[str], pool: dict[str, str], rng: random.Random,
          extra_forms: set[str] | None = None) -> dict:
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

    def ensure_py(ch: str) -> str:
        """词里的字都要有音（教材优先、缺的用字典补），否则这道题读不出来。"""
        if ch not in pyc:
            pyc[ch] = dict_pinyin(ch)
            src[ch] = "d"
            if pyc[ch]:
                groups[pyc[ch]].add(ch)
        return pyc.get(ch) or ""

    def hit_at(w: str, i: int):
        """词 w 挖掉第 i 个字能不能出题：能就返回 (i, 字, 音, 干净干扰项)。"""
        # 整个词的字都要有音：词的另一个字虽然不挖，它也会进同音池当干扰项
        for ch in w:
            ensure_py(ch)
        c = w[i]
        py = pyc.get(c) or ""
        if not py:
            return None
        # 「暖洋洋」「密密麻麻」这类词里有重复字：挖掉一个还剩一个，
        # 填对了看着也像没填，直接跳过
        if w.count(c) > 1:
            return None
        # 「他们」不能挖「他」：他/她/它 三个字同音同调，光看「□们 tā」判不出该写哪个，
        # 只有回到课文那一句才知道。这类题不是在考同音字，是在考上下文，跳过。
        if i == 0 and w[1:] in ("们",):
            return None
        others = sorted(x for x in groups[py] if x != c)
        if not others:
            return None
        # 换成这个字还成词（词表 / 一二年级放宽到全书正文出现过的双字）→ 有两个答案，不要
        clean = [x for x in others if (w[:i] + x + w[i + 1:]) not in forms]
        if not clean:
            return None
        return (i, c, py, clean)

    # 候选：{挂到哪一课: [(词, 挖第几个字)]}；位置 -1 表示「到出题时再找第一个能出的位置」
    cand: dict[str, list[tuple[str, int]]] = defaultdict(list)
    no_vocab = not any(les.get("vocab_words") for les in lessons)
    # 判歧义用的「形式集」：词表；一二年级没有词表，放宽到全书正文出现过的双字
    # （注意词源判断仍用 bookset，不能跟着放宽，否则「天安」「么办」这类片段全进来了）
    forms = (bookset | extra_forms) if (no_vocab and extra_forms) else bookset
    if not no_vocab:
        # 三~六年级：词语表按课分组，题就挂在这一课；一个词只出一题
        for les in lessons:
            for w in les.get("vocab_words") or []:
                if 2 <= len(w) <= 4:
                    cand[les["lesson_id"]].append((w, -1))
    else:
        # 一、二年级没有词语表：词从**本课正文**的相邻双字里取，只认全书词表里有的。
        # 题挂在这一课（词就出现在这儿），只要求挖的那个字是本册生字——
        # 反过来的挂法会错位：拼音课的字表里有「花」，于是《梅花》的题挂到「g k h」那课去了。
        all_chars = set()
        for les in lessons:
            all_chars |= lesson_char_set(les)
        seen: set[tuple[str, int]] = set()
        for les in lessons:
            if APPENDIX.search(les["lesson_id"]):
                continue        # 书末字表页里字是罗列的，相邻两字不是词
            for blk in les.get("blocks") or []:
                if blk.get("kind") != "body":
                    continue
                for seg in SEG.findall(blk.get("text", "")):
                    for k in range(len(seg) - 1):
                        w = seg[k:k + 2]
                        if w not in bookset:
                            continue
                        for i in range(2):
                            if (w, i) in seen or w[i] not in all_chars:
                                continue
                            cand[les["lesson_id"]].append((w, i))
                            seen.add((w, i))

    out: dict[str, list] = {}
    used_words: set[str] = set()      # 一二年级：一个词只出一题，同一课同一个答案字最多 2 题
    for les in lessons:
        lid = les["lesson_id"]
        items = []
        per_char: dict[str, int] = defaultdict(int)
        for w, i in cand.get(lid, []):
            if no_vocab and w in used_words:
                continue
            hit = None
            if i < 0:
                for k in range(len(w)):
                    hit = hit_at(w, k)
                    if hit:
                        break
            else:
                hit = hit_at(w, i)
            if not hit:
                continue
            i, c, py, clean = hit
            if no_vocab and per_char[c] >= 2:
                continue
            per_char[c] += 1
            used_words.add(w)
            rng.shuffle(clean)
            items.append({
                "w": w, "i": i, "py": py, "a": c,
                "o": sorted(clean[:MAX_FOE] + [c]),
                "s": src.get(c, "d"),
            })
        if items:
            out[lid] = items
    return out


def main(argv: list[str]) -> None:
    targets = BOOKS if (not argv or argv[0] in ("--all", "all")) else [argv[0]]
    bookset = all_words(BOOKS)
    pool = table_chars(BOOKS)
    extra = all_body_pairs(BOOKS)
    total = 0
    for book in targets:
        data = build(book, bookset, pool, random.Random(20261217), extra)
        p = DERIVED / book / "homophone.json"
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        n = sum(len(v) for v in data.values())
        total += n
        print(f"{book}: {len(data)} 课 / {n} 题 -> {p.relative_to(ROOT)}")
    print(f"合计 {total} 题")


if __name__ == "__main__":
    main(sys.argv[1:])
