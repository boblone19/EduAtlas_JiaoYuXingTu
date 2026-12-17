"""数学内容层质检：单元覆盖、页区间连续性、正文密度、例题序列。

语文侧的质检是逐册出 md（docs/qc-chn-<book>.md）。数学先做一张总表，因为单元数少、
一眼能看完；发现问题再下钻到单册。
"""
from __future__ import annotations

import json
import sys

ROOT = __file__.rsplit("\\scripts\\", 1)[0]
DERIVED = ROOT + "\\data\\derived\\math"
BOOKS = [f"math-g{g}{s}" for g in range(1, 7) for s in ("a", "b")]


def load(book: str) -> tuple[dict, list[dict]]:
    meta = json.load(open(f"{DERIVED}\\{book}\\meta.json", encoding="utf-8"))
    units = json.load(open(f"{DERIVED}\\{book}\\units.json", encoding="utf-8"))["units"]
    # units.json 只有目录级字段，例题/正文统计在每课自己的文件里
    for u in units:
        detail = json.load(open(f"{DERIVED}\\{book}\\units\\{u['unit_id']}.json", encoding="utf-8"))
        u["examples"], u["practices"] = detail["examples"], detail["practices"]
        u["stats"] = detail["stats"]
    return meta, units


def check(book: str) -> dict:
    meta, units = load(book)
    offset, pages = meta["page_offset"], meta["page_count"]
    issues: list[str] = []

    # 1. 页区间必须首尾相接，且不超过册末
    for i, u in enumerate(units):
        if i and u["page"] != units[i - 1]["printed_end"] + 1:
            issues.append(f"页区间断裂：{units[i-1]['name']}(→p{units[i-1]['printed_end']}) "
                          f"与 {u['name']}(p{u['page']}) 不相接")
        if u["printed_end"] > pages - offset:
            issues.append(f"页区间越界：{u['name']} 到 p{u['printed_end']}，全册只到 "
                          f"p{pages - offset}")

    # 2. 正文密度：和本册中位数比，低于 45% 才算可疑（低年级图多、字少是正常版面）
    dens = sorted(u["stats"]["chars"] / max(u["stats"]["pages"], 1) for u in units)
    median = dens[len(dens) // 2] if dens else 0
    for u in units:
        per_page = u["stats"]["chars"] / max(u["stats"]["pages"], 1)
        if u["stats"]["pages"] >= 4 and median and per_page < median * 0.45:
            issues.append(f"正文偏稀：{u['name']} 每页 {per_page:.0f} 字（本册中位 {median:.0f}）")

    # 3. 例题序列：中间断号说明有徽章没认出来
    for u in units:
        labels = [int(e["label"]) for e in u["examples"]]
        for prev, cur in zip(labels, labels[1:]):
            if cur != prev + 1 and cur != 1:
                issues.append(f"例题断号：{u['name']} {prev}→{cur}")
                break

    # 4. 教学单元却一个例题都没有（复习单元、综合实践单元不编号，跳过）
    for u in units:
        if u.get("kind") != "unit":
            continue
        if u["stats"]["pages"] >= 6 and u["stats"]["examples"] == 0:
            issues.append(f"无例题：{u['name']}（{u['stats']['pages']} 页）")

    return {"book": book, "units": len(units), "pages": pages - offset,
            "examples": sum(u["stats"]["examples"] for u in units),
            "chars": sum(u["stats"]["chars"] for u in units), "issues": issues}


def main() -> None:
    only = sys.argv[1:]
    rows = [check(b) for b in (only or BOOKS)]
    total_u = sum(r["units"] for r in rows)
    total_ex = sum(r["examples"] for r in rows)
    total_ch = sum(r["chars"] for r in rows)

    print(f"{'册':<11}{'单元':>4}{'页':>5}{'例题':>5}{'正文字数':>8}  问题")
    for r in rows:
        print(f"{r['book']:<9}{r['units']:>6}{r['pages']:>6}{r['examples']:>6}"
              f"{r['chars']:>10}  {len(r['issues'])}")
    print(f"\n合计：{len(rows)} 册 / {total_u} 单元 / {total_ex} 例题 / {total_ch} 字")

    bad = [(r["book"], i) for r in rows for i in r["issues"]]
    if bad:
        print("\n问题清单：")
        for book, issue in bad:
            print(f"  [{book}] {issue}")
    else:
        print("\n无问题。")


if __name__ == "__main__":
    main()
