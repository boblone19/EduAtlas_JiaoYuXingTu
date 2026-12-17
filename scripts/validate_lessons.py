"""对抽取产物做结构与质量检查，输出可复现的 QC 报告。

检查项
------
1. 必填字段是否齐全、lesson_id 是否唯一；
2. 页码覆盖率：印刷页是否被课文区间完整覆盖，有无空洞或重叠；
3. 块类型分布，识别异常（例如正文课却没有正文块）；
4. 拼音覆盖率：正文汉字中带注音的比例（按课统计）；
5. 抽取告警汇总。

用法：python scripts/validate_lessons.py chn-g1a
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DERIVED = ROOT / "data" / "derived" / "chn"
DOCS = ROOT / "docs"

REQUIRED = ["lesson_id", "unit", "no", "title", "type", "source_pages", "pdf_pages", "blocks"]


def is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def main() -> None:
    book = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    base = DERIVED / book
    meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    lessons = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((base / "lessons").glob("*.json"))]

    problems: list[str] = []
    ids = [l["lesson_id"] for l in lessons]
    if len(ids) != len(set(ids)):
        dup = [k for k, v in Counter(ids).items() if v > 1]
        problems.append(f"lesson_id 重复：{dup}")
    for l in lessons:
        miss = [k for k in REQUIRED if k not in l]
        if miss:
            problems.append(f"{l.get('lesson_id')} 缺字段 {miss}")

    # 页码覆盖
    pages: list[tuple[int, int, str]] = []
    for l in lessons:
        s, e = l["source_pages"]["printed_start"], l["source_pages"]["printed_end"]
        pages.append((s, e, l["lesson_id"]))
    pages.sort()
    gaps = []
    for i in range(1, len(pages)):
        if pages[i][0] > pages[i - 1][1] + 1:
            gaps.append(f"{pages[i-1][1]+1}–{pages[i][0]-1}")
        if pages[i][0] <= pages[i - 1][1]:
            problems.append(f"页码重叠：{pages[i-1][2]} 与 {pages[i][2]}")
    last_end = max(e for _, e, _ in pages)

    # 块统计
    kinds: Counter = Counter()
    no_body = []
    py_cover = []
    vocab_tot = vocab_hit = 0
    for l in lessons:
        ks = Counter(b["kind"] for b in l["blocks"])
        kinds.update(ks)
        if l["type"] in ("reading", "literacy") and ks.get("body", 0) + ks.get("display", 0) == 0:
            no_body.append(f"{l['lesson_id']}（{l['title']}）")
        tot = hit = 0
        for b in l["blocks"]:
            is_vocab = b["kind"] == "vocab"
            for c in b.get("char_pinyin", []):
                if not is_cjk(c["ch"]):
                    continue
                if is_vocab:
                    vocab_tot += 1
                    vocab_hit += 1 if c["pinyin"] else 0
                else:
                    tot += 1
                    hit += 1 if c["pinyin"] else 0
        if tot:
            py_cover.append((l["lesson_id"], l["title"], hit / tot, tot))
    py_cover.sort(key=lambda x: x[2])
    overall = (sum(p[2] * p[3] for p in py_cover) / sum(p[3] for p in py_cover)) if py_cover else 0
    vocab_rate = (vocab_hit / vocab_tot) if vocab_tot else 0.0

    warn = [(l["lesson_id"], w) for l in lessons for w in l["warnings"]]

    lines = [
        f"# 抽取质检报告 · {book}",
        "",
        "> 由 `scripts/validate_lessons.py` 生成，请勿手改。",
        "",
        f"- 课目：**{len(lessons)}** 条",
        f"- 印刷页覆盖：第 2–{last_end} 页",
        f"- 页码空洞：{'、'.join(gaps) if gaps else '无'}",
        f"- 结构问题：{len(problems)} 项",
        f"- 正文拼音覆盖率：**{overall:.1%}**（汉字 {sum(p[3] for p in py_cover)} 个）",
        f"- 会认字条拼音覆盖率：**{vocab_rate:.1%}**（汉字 {vocab_tot} 个）",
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
    if problems:
        lines += ["", "## 结构问题", "", *[f"- {x}" for x in problems]]
    if warn:
        lines += ["", "## 抽取告警", "", *[f"- `{lid}`：{w}" for lid, w in warn]]

    out = DOCS / f"qc-{book}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"{book}: 课目 {len(lessons)}，页码 2–{last_end}，空洞 {len(gaps)}，"
          f"拼音覆盖 {overall:.1%}，告警 {len(warn)}，结构问题 {len(problems)}")
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
