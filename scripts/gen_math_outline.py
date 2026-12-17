"""把数学 12 册的内容层导成一张可核对的目录总表（docs/math-units.md）。

数字全部来自 data/derived/math/**/units/*.json，不在这里手写任何一条，
所以改抽取器后重跑一次脚本，表就自动跟上。
"""
from __future__ import annotations

import json

ROOT = __file__.rsplit("\\scripts\\", 1)[0]
DERIVED = ROOT + "\\data\\derived\\math"
OUT = ROOT + "\\docs\\math-units.md"
BOOKS = [(f"math-g{g}{s}", f"{g}年级{'上' if s == 'a' else '下'}册")
         for g in range(1, 7) for s in ("a", "b")]
KIND = {"unit": "", "practice": "综合实践", "review": "复习"}


def main() -> None:
    total_u = total_ex = 0
    head = ["# 数学 12 册内容层总表", "",
            "数字由 `scripts/gen_math_outline.py` 从 `data/derived/math/` 直接生成，",
            "不做人工修订；页码是教材印刷页码，PDF 索引 = 印刷页 + 4。", ""]
    lines: list[str] = []
    for book, label in BOOKS:
        units = json.load(open(f"{DERIVED}\\{book}\\units.json", encoding="utf-8"))["units"]
        rows, ex_sum = [], 0
        for u in units:
            d = json.load(open(f"{DERIVED}\\{book}\\units\\{u['unit_id']}.json", encoding="utf-8"))
            ex_sum += d["stats"]["examples"]
            no = u["no_cn"] or "—"
            rows.append(f"| {u['index']} | {no} | {u['name']} | {u['page']}–{u['printed_end']} | "
                        f"{d['stats']['examples']} | {d['stats']['practices']} | "
                        f"{KIND.get(u['kind'], '')} |")
        total_u += len(units)
        total_ex += ex_sum
        lines += [f"## {label}（`{book}`）", "",
                  f"单元 {len(units)} 个 · 例题 {ex_sum} 个", "",
                  "| # | 序号 | 单元 | 印刷页 | 例题 | 做一做/练习 | 类别 |",
                  "| --- | --- | --- | --- | --- | --- | --- |", *rows, ""]
    lines.insert(0, f"合计 **{len(BOOKS)} 册 / {total_u} 单元 / {total_ex} 例题**。")
    lines.insert(1, "")
    open(OUT, "w", encoding="utf-8").write("\n".join(head + lines))
    print(f"写出 {OUT}：{total_u} 单元 / {total_ex} 例题")


if __name__ == "__main__":
    main()
