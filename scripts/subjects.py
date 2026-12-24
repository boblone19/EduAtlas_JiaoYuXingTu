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
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG_PATH = ROOT / "data" / "subjects.json"

STAGES = ("primary", "junior", "senior")
STAGE_LABEL = {"primary": "小学", "junior": "初中", "senior": "高中"}
GRADE_LABEL = {1: "高一", 2: "高二", 3: "高三"}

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
    return f"{STAGE_LABEL.get(stage, stage)} {len(books)} 册（{' · '.join(names)}）"


_GRADE_RE = re.compile(r"-g(\d)([abc])$")
TERM_LABEL = {"a": "上", "b": "下", "c": "全"}


def term_of(book: str) -> dict | None:
    """册 → 年级归属。小学初中从册 id 解析（-g1a），高中的模块册读 terms。

    返回 {"grade": 1..3, "tag": "上/下/全" 或 "必1/选2"}；解析不出来就 None，
    调用方不要把 None 当成 0 或「一年级」显示。
    """
    reg = load()
    hs = (reg.get("terms") or {}).get("books") or {}
    if book in hs:
        t = hs[book]
        return {"grade": int(t["grade"]), "tag": t.get("tag") or "", "module": t.get("module") or ""}
    m = _GRADE_RE.search(book)
    if not m:
        return None
    return {"grade": int(m.group(1)), "tag": TERM_LABEL.get(m.group(2), ""), "module": ""}


def grade_rows(stage: str) -> tuple[list[str], dict[int, list[dict]]]:
    """首页「按年级看」的一张表：返回 (科目名顺序, {年级: [册条目]})。

    条目 = {subject, tag, book, name}。册按注册表里的顺序放，不另外排序——
    注册表里「必修一 / 必修二」的先后就是教材的先后。
    """
    subs: list[str] = []
    rows: dict[int, list[dict]] = {}
    for c in cards(stage):
        subj = c["subject_name"]
        if subj not in subs:
            subs.append(subj)
        for b in c["books"]:
            t = term_of(b)
            if t is None:
                continue
            rows.setdefault(t["grade"], []).append(
                {"subject": subj, "tag": t["tag"], "book": b,
                 "name": book_names().get(b, b)})
    return subs, rows


def search_books() -> list[str]:
    """真正进搜索索引的册（各科 search.books 的并集）。

    注册表里的册数可能比这个大——比如高中数学册已经登记、册页也有了，
    但还没进搜一搜索引。页面上「搜一搜 N 册」要用这个数，不能用 n_books()。
    """
    seen, out = set(), []
    for q in search_specs():
        for b in q.get("books", []):
            if b not in seen:
                seen.add(b)
                out.append(b)
    return out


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
