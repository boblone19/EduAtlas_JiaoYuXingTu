# -*- coding: utf-8 -*-
"""从教材正文里找「完整的四则算式」当口算题。

判据（重要）：只收 a op b = c 这种三段都印全了的算式，并当场用 Python 算一遍核对 c。
算出来和印的对不上就不收——那说明是版面串行或 OCR 噪声。所以题池里的每一道题，
算式来自教材某一页，答案是我们自己算的（教材没印答案的地方一律不编）。

输出 data/derived/math/<book>/drills.json
    {book_id, note, units: {unit_id: {name, page_start, items: [{q, a, page}]}}}
"""
from __future__ import annotations

import json
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "math"
BOOKS = ["math-g1a", "math-g1b", "math-g2a", "math-g2b", "math-g3a", "math-g3b",
         "math-g4a", "math-g4b", "math-g5a", "math-g5b", "math-g6a", "math-g6b"]

# 前后不能紧挨数字或小数点，避免把 12 拆成 1 和 2；操作数允许小数（教材五上起有小数口算）
NUM = r"\d{1,3}(?:\.\d{1,2})?"
ANS = r"\d{1,5}(?:\.\d{1,2})?"
EQ = re.compile(rf"(?<![\d.])({NUM})\s*([+\-×÷])\s*({NUM})\s*=\s*({ANS})(?![\d.])")


def compute(a: str, op: str, b: str) -> Fraction | None:
    fa, fb = Fraction(a), Fraction(b)
    if op == "+":
        return fa + fb
    if op == "-":
        return fa - fb if fa >= fb else None      # 小学不给负数结果
    if op == "×":
        return fa * fb
    if op == "÷":
        return fa / fb if fb else None
    return None


def show(fr: Fraction) -> str:
    """把精确结果写成页面上的答案：整数就写整数，有限小数就写小数。"""
    if fr.denominator == 1:
        return str(fr.numerator)
    d = Decimal(fr.numerator) / Decimal(fr.denominator)
    return format(d.normalize(), "f")


def scan(book: str) -> dict:
    base = DERIVED / book
    units = json.loads((base / "units.json").read_text(encoding="utf-8"))["units"]
    out = {}
    for u in units:
        txt_path = base / "units" / f"{u['unit_id']}.txt"
        if not txt_path.exists():
            continue
        text = txt_path.read_text(encoding="utf-8")
        page = None
        items, seen = [], set()
        for line in text.splitlines():
            m = re.match(r"〔p(\d+)〕", line.strip())
            if m:
                page = int(m.group(1))
                continue
            for mm in EQ.finditer(line):
                a, op, b, c = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
                ans = compute(a, op, b)
                # 算出来和印的对不上就不收：那是版面串行、噪声，或者印的是近似值
                if ans is None or ans != Fraction(c):
                    continue
                q = f"{a} {op} {b}"
                if q in seen:
                    continue
                seen.add(q)
                items.append({"q": q, "a": show(ans), "page": page})
        if items:
            out[u["unit_id"]] = {
                "name": (u["no_cn"] + "、" if u["no_cn"] else "") + u["name"],
                "items": items,
            }
    return out


def main() -> None:
    total = 0
    for b in BOOKS:
        units = scan(b)
        n = sum(len(v["items"]) for v in units.values())
        total += n
        (DERIVED / b / "drills.json").write_text(
            json.dumps({
                "book_id": b,
                "note": "题面算式来自教材正文（page 为印刷页码），答案由程序按算式计算，非教材印刷答案。",
                "units": units,
            }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{b}: {len(units)} 个单元有题 · {n} 道")
    print("合计", total)


if __name__ == "__main__":
    main()
