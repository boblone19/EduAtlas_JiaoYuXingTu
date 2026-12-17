"""对抽取产物做结构与质量检查，输出可复现的 QC 报告。

检查项
------
1. 必填字段是否齐全、lesson_id 是否唯一；
2. 页码覆盖率：印刷页是否被课文区间完整覆盖，有无空洞或重叠；
3. 块类型分布，识别异常（例如正文课却没有正文块）；
4. 拼音覆盖率：正文汉字中带注音的比例；会认字条带注音的比例；
5. 生字量：会认字 / 会写字去重数，并区分来源（课后生字条 vs 书末附录表）；
6. 抽取告警汇总（含目录修补）。

用法
----
    python scripts/validate_lessons.py chn-g1a    # 单册
    python scripts/validate_lessons.py --all      # 全部册 + 汇总表
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DERIVED = ROOT / "data" / "derived" / "chn"
DOCS = ROOT / "docs"

REQUIRED = ["lesson_id", "unit", "no", "seq", "title", "type", "source_pages", "pdf_pages", "blocks"]
CJK = re.compile(r"[\u4e00-\u9fff]")
NO_VOCAB_TYPES = ("appendix", "orientation")     # 这两类不计入生字统计


def is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def lesson_chars(les: dict) -> tuple[set, set, str]:
    """一课的会认字 / 会写字，优先用书末附录表（更权威）。

    语文园地「识字加油站」的字在 garden_vocab / garden_write 里，也算本册生字
    （教材的「共280个生字」就包含它们），但不属于课文生字。
    """
    read, write = set(), set()
    if les.get("garden_no") is not None:
        read = set(les.get("garden_vocab") or [])
        write = set(les.get("garden_write") or [])
        return read, write, "garden/garden"
    if les.get("vocab_table"):
        read = set(les["vocab_table"])
        src_r = "table"
    else:
        src_r = "blocks"
    for b in les["blocks"]:
        if b["kind"] == "vocab" and src_r == "blocks":
            items = b.get("items") or b["text"].split()
            if len(items) == 1 and CJK.fullmatch(items[0] or ""):
                items = list(items[0])
            read |= {c for c in items if len(c) == 1 and is_cjk(c)}
        elif b["kind"] == "write_char":
            write |= {c for c in b["text"] if is_cjk(c)}
    if les.get("write_table"):
        write = set(les["write_table"])
        src_w = "table"
    else:
        src_w = "blocks"
    if les.get("id_prefix") != "l" and not les.get("vocab_table") and not les.get("write_table"):
        read, write = set(), set()      # 入学教育/快乐读书吧里的展示字不算生字
    return read, write, f"{src_r}/{src_w}"


def run_book(book: str) -> dict:
    base = DERIVED / book
    meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    lessons = [json.loads(p.read_text(encoding="utf-8"))
               for p in sorted((base / "lessons").glob("*.json"))]

    problems: list[str] = []
    ids = [l["lesson_id"] for l in lessons]
    if len(ids) != len(set(ids)):
        problems.append(f"lesson_id 重复：{[k for k, v in Counter(ids).items() if v > 1]}")
    for l in lessons:
        miss = [k for k in REQUIRED if k not in l]
        if miss:
            problems.append(f"{l.get('lesson_id')} 缺字段 {miss}")

    pages = sorted((l["source_pages"]["printed_start"], l["source_pages"]["printed_end"], l["lesson_id"])
                   for l in lessons)
    gaps = []
    for i in range(1, len(pages)):
        if pages[i][0] > pages[i - 1][1] + 1:
            gaps.append(f"{pages[i-1][1]+1}–{pages[i][0]-1}")
        if pages[i][0] <= pages[i - 1][1]:
            problems.append(f"页码重叠：{pages[i-1][2]} 与 {pages[i][2]}")
    last_end = max(e for _, e, _ in pages)

    kinds: Counter = Counter()
    no_body, no_vocab = [], []
    py_cover, vocab_py = [], [0, 0]
    read_all, write_all = set(), set()
    srcs: Counter = Counter()
    for l in lessons:
        ks = Counter(b["kind"] for b in l["blocks"])
        kinds.update(ks)
        if l["type"] in ("reading", "literacy") and ks.get("body", 0) + ks.get("display", 0) == 0:
            no_body.append(f"{l['lesson_id']}（{l['title']}）")
        if l["type"] in ("reading", "literacy"):
            r, w, src = lesson_chars(l)
            if not r and not w:
                no_vocab.append(f"{l['lesson_id']}（{l['title']}）")
        tot = hit = 0
        for b in l["blocks"]:
            is_vocab = b["kind"] == "vocab"
            for c in b.get("char_pinyin", []):
                if not is_cjk(c["ch"]):
                    continue
                if is_vocab:
                    vocab_py[0] += 1
                    vocab_py[1] += 1 if c["pinyin"] else 0
                else:
                    tot += 1
                    hit += 1 if c["pinyin"] else 0
        if tot:
            py_cover.append((l["lesson_id"], l["title"], hit / tot, tot))
        if l["type"] not in NO_VOCAB_TYPES:
            r, w, src = lesson_chars(l)
            read_all |= r
            write_all |= w
            srcs[src] += 1
    py_cover.sort(key=lambda x: x[2])
    overall = (sum(p[2] * p[3] for p in py_cover) / sum(p[3] for p in py_cover)) if py_cover else 0
    vocab_rate = (vocab_py[1] / vocab_py[0]) if vocab_py[0] else 0.0
    warn = [(l["lesson_id"], w) for l in lessons for w in l["warnings"]]
    types = Counter(l["type"] for l in lessons)

    lines = [
        f"# 抽取质检报告 · {book}",
        "",
        "> 由 `scripts/validate_lessons.py` 生成，请勿手改。",
        "",
        f"- 课目：**{len(lessons)}** 条（{ '、'.join(f'{k} {v}' for k, v in types.most_common()) }）",
        f"- 印刷页覆盖：第 2–{last_end} 页",
        f"- 页码空洞：{'、'.join(gaps) if gaps else '无'}",
        f"- 结构问题：{len(problems)} 项",
        f"- 正文拼音覆盖率：**{overall:.1%}**（汉字 {sum(p[3] for p in py_cover)} 个）",
        f"- 会认字条拼音覆盖率：**{vocab_rate:.1%}**（汉字 {vocab_py[0]} 个）",
        f"- 会认字（去重）：**{len(read_all)}** 个 · 会写字（去重）：**{len(write_all)}** 个",
        f"- 生字来源：{'、'.join(f'{k} {v}' for k, v in srcs.most_common())}",
        f"- 抽取告警：{len(warn)} 条",
        "",
        "## 块类型分布",
        "",
        "| 类型 | 数量 |",
        "| --- | ---: |",
        *[f"| {k} | {v} |" for k, v in kinds.most_common()],
        "",
        "## 拼音覆盖率最低的 8 课",
        "",
        "| 课目 | 课次 | 覆盖率 | 字数 |",
        "| --- | --- | ---: | ---: |",
    ]
    for lid, title, ratio, tot in py_cover[:8]:
        lines.append(f"| `{lid}` | {title} | {ratio:.0%} | {tot} |")
    if no_body:
        lines += ["", "## 缺正文块的课目", "", *[f"- {x}" for x in no_body]]
    if no_vocab:
        lines += ["", "## 既无会认字也无会写字的课目", "", *[f"- {x}" for x in no_vocab[:20]],
                  *(["", f"（共 {len(no_vocab)} 课，此处只列前 20）"] if len(no_vocab) > 20 else [])]
    if problems:
        lines += ["", "## 结构问题", "", *[f"- {x}" for x in problems]]
    if warn:
        lines += ["", "## 抽取告警", "", *[f"- `{lid}`：{w}" for lid, w in warn[:40]],
                  *(["", f"（共 {len(warn)} 条，此处只列前 40）"] if len(warn) > 40 else [])]

    (DOCS / f"qc-{book}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "book": book, "lessons": len(lessons), "types": dict(types),
        "pages": f"2–{last_end}", "gaps": len(gaps), "problems": len(problems),
        "read": len(read_all), "write": len(write_all), "py": overall,
        "vocab_py": vocab_rate, "warn": len(warn),
        "no_body": len(no_body), "no_vocab": len(no_vocab), "blocks": sum(kinds.values()),
    }


def main() -> None:
    args = sys.argv[1:]
    books = sorted(p.name for p in DERIVED.iterdir() if p.is_dir()) if "--all" in args else [args[0] if args else "chn-g1a"]
    rows = [run_book(b) for b in books]
    for r in rows:
        print(f"{r['book']}: 课目 {r['lessons']}，页 {r['pages']}，空洞 {r['gaps']}，"
              f"会认字 {r['read']}，会写字 {r['write']}，拼音 {r['py']:.1%}，"
              f"告警 {r['warn']}，结构问题 {r['problems']}")
    if len(rows) > 1:
        lines = [
            "# 语文 12 册抽取质检汇总",
            "",
            "> 由 `scripts/validate_lessons.py --all` 生成，请勿手改。",
            "",
            "| 册 | 课目 | 印刷页 | 块 | 会认字 | 会写字 | 正文拼音 | 生字条拼音 | 空洞 | 告警 | 结构问题 | 缺正文 | 无生字 |",
            "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for r in rows:
            lines.append(
                f"| `{r['book']}` | {r['lessons']} | {r['pages']} | {r['blocks']} | {r['read']} | {r['write']} | "
                f"{r['py']:.1%} | {r['vocab_py']:.0%} | {r['gaps']} | {r['warn']} | {r['problems']} | "
                f"{r['no_body']} | {r['no_vocab']} |")
        lines += ["", "逐册细节见 `docs/qc-chn-g1a.md` 等同目录下的报告。"]
        (DOCS / "qc-chn-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("-> docs/qc-chn-summary.md")


if __name__ == "__main__":
    main()
