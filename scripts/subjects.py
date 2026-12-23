# -*- coding: utf-8 -*-
"""科目注册表（data/subjects.json）的唯一读入口。

D-270：加一科、加一册时，只改 data/subjects.json 一处；首页册数 / 科目数 /
「小学 N 册（语文·数学·英语）」这类文案、搜一搜的分组与配色、按册看的分组，
全部由本模块派生，不再各脚本各写一份。

口径
- 册数 n_books：注册表 cards 里出现的册去重计数（= 有册页的册）。
- 科目数 n_subj：subjects 的条数（有 registration 就算一科）。
- 学段分组：card.stage = primary / junior。

用法
    from subjects import load, n_books, n_subj, stage_line, search_specs, browse_specs
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG_PATH = ROOT / "data" / "subjects.json"

_cache: dict | None = None


def load() -> dict:
    global _cache
    if _cache is None:
        _cache = json.loads(REG_PATH.read_text(encoding="utf-8"))
    return _cache


def subjects() -> list[dict]:
    return load()["subjects"]


def book_names() -> dict[str, str]:
    return load()["book_names"]


def subject(sid: str) -> dict:
    for s in subjects():
        if s["id"] == sid:
            return s
    raise KeyError(f"注册表里没有科目 {sid}（data/subjects.json）")


def cards(stage: str | None = None) -> list[dict]:
    """首页卡片（每张一个 href + 一组册）。stage 过滤 primary / junior。"""
    out = []
    for s in subjects():
        for c in s["cards"]:
            if stage and c["stage"] != stage:
                continue
            out.append({**c, "subject": s["id"], "subject_name": s["name"]})
    return out


def card(key: str) -> dict:
    for c in cards():
        if c["key"] == key:
            return c
    raise KeyError(f"注册表里没有卡片 {key}（data/subjects.json 的 cards[].key）")


def all_books() -> list[str]:
    """注册表登记的全部册（按 subjects 顺序，去重）。"""
    seen, out = set(), []
    for c in cards():
        for b in c["books"]:
            if b not in seen:
                seen.add(b)
                out.append(b)
    return out


def n_books() -> int:
    return len(all_books())


def n_subj() -> int:
    return len(subjects())


def stage_books(stage: str) -> list[str]:
    """某学段的册（去重）：同一册不会同时出现在小学与初中。"""
    seen, out = set(), []
    for c in cards(stage):
        for b in c["books"]:
            if b not in seen:
                seen.add(b)
                out.append(b)
    return out


def stage_line(stage: str) -> str:
    """「小学 32 册（语文 · 数学 · 英语）」这种文案，册数与科目名都现算。"""
    books = stage_books(stage)
    names = []
    for c in cards(stage):
        if c["subject_name"] not in names:
            names.append(c["subject_name"])
    label = {"primary": "小学", "junior": "初中"}.get(stage, stage)
    return f"{label} {len(books)} 册（{' · '.join(names)}）"


def stage_counts(stage: str) -> list[tuple[str, int]]:
    """首页「· 数学 6 · 物理 3 …」那串：按科目给出该学段册数。"""
    out = []
    for s in subjects():
        n = len([c for c in s["cards"] if c["stage"] == stage])
        books = {b for c in s["cards"] if c["stage"] == stage for b in c["books"]}
        if books:
            out.append((s["name"], len(books)))
    return out


def search_specs() -> list[dict]:
    """搜一搜的每个 kind（按 order 排），带 subject 名与册名单。"""
    out = []
    for s in subjects():
        for q in s.get("search", []):
            out.append({**q, "subject": s["id"], "subject_name": s["name"]})
    out.sort(key=lambda q: q.get("order", 999))
    return out


def browse_specs() -> list[dict]:
    """按册看的分组（按 order 排）。"""
    out = []
    for s in subjects():
        for g in s.get("browse", []):
            out.append({**g, "subject": s["id"], "subject_name": s["name"]})
    out.sort(key=lambda g: g.get("order", 999))
    return out


def render_href(tpl: str, row: dict) -> str:
    """把 "bio/{b}/index.html#u{u}" 里的 {字段} 换成行里的值。"""
    out = tpl
    for k, v in row.items():
        if isinstance(v, (str, int)):
            out = out.replace("{" + k + "}", str(v))
    return out


def main() -> None:
    print(f"科目 {n_subj()} · 册 {n_books()}")
    print("  " + stage_line("primary"))
    print("  " + stage_line("junior"))
    print("  " + " · ".join(f"{n} {c}" for n, c in stage_counts("junior")))
    print("搜索 kind：" + " · ".join(f"{q['kind']}({q['label']})" for q in search_specs()))
    print("按册看：" + " · ".join(f"{g['label']}[{len(g['books'])}]" for g in browse_specs()))


if __name__ == "__main__":
    main()
