# -*- coding: utf-8 -*-
"""给「教材把分数印成竖排分号、抽不出算式」的单元，按本单元教过的题型生成口算题。

为什么不硬抽：分数线是排版画的，转文本后 `3/8` 变成「38」，和整数分不开；
而且教材这些题的答案本来就不印。所以这里不冒充原题——

    q 是程序按题型出的题，a 是程序算的，o 是程序造的干扰项（都带 gen 标记）。

题型清单来自各单元实际课时（见 docs/DECISIONS.md D-049）：
    g5b-u7 分数的加法和减法 —— 同分母加减 / 异分母加减 / 1 减分数
    g6a-u2 分数乘法         —— 分数×整数 / 分数×分数
    g6a-u3 分数除法         —— 分数÷整数 / 整数÷分数 / 分数÷分数
    g6a-u7 百分数           —— 百分数↔小数 / 分数→百分数 / 求一个数的百分之几
    g6b-u2 百分数（二）      —— 折扣 / 成数 / 打折后的现价

两条硬规矩：
  1. 题面里的分数必须是既约的（不出 `2/6 × 3` 这种要孩子先约分的写法）；
  2. 答案规模受控（分子分母 ≤ 24），口算题不能算成 `56/81`。
答案一律化成最简形式：真分数写 `5/8`，整数写 `3`，小数写 `0.75`，百分数写 `60%`。
输出 data/derived/math/<book>/drills_gen.json
"""
from __future__ import annotations

import json
import random
from fractions import Fraction
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "math"
SEED = 20261218
MAXPARTS = 24          # 结果的分子、分母都不超过它


# ---------- 输出格式 ----------

def fs(fr) -> str:
    """Fraction → 页面上的写法：整数给整数，其余给最简分数。"""
    fr = Fraction(fr)
    return str(fr.numerator) if fr.denominator == 1 else f"{fr.numerator}/{fr.denominator}"


def dec(fr) -> str:
    """有限小数就写小数（0.75），除不尽退回分数。"""
    fr = Fraction(fr)
    d = fr.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d != 1:
        return fs(fr)
    return f"{float(fr):.6f}".rstrip("0").rstrip(".")


def small(fr) -> bool:
    fr = Fraction(fr)
    return fr.numerator <= MAXPARTS and fr.denominator <= MAXPARTS


def proper(a: int, b: int) -> bool:
    return b > 1 and 0 < a < b and gcd(a, b) == 1


def value(s: str) -> Fraction | str:
    """把选项换算成可比较的数：`3/6` 和 `1/2` 是同一个数，不能同时出现在选项里。"""
    t = str(s).strip()
    try:
        if t.endswith("%"):
            return Fraction(t[:-1]) / 100
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return t


def pick(ans: str, cands, n: int = 3) -> list[str] | None:
    out, seen = [], {value(ans)}
    for c in cands:
        if not c:
            continue
        v = value(c)
        if c == ans or v in seen:
            continue
        seen.add(v)
        out.append(c)
        if len(out) >= n:
            break
    return out if len(out) == n else None


class Sheet:
    """一个单元的题纸：去重、补齐三个干扰项、凑够道数。"""

    def __init__(self, want: int):
        self.want = want
        self.items, self.seen = [], set()

    def try_add(self, q: str, ans: str, cands) -> bool:
        if len(self.items) >= self.want or q in self.seen:
            return False
        o = pick(ans, cands)
        if not o:
            return False
        self.seen.add(q)
        self.items.append({"q": q, "a": ans, "o": o})
        return True

    def full(self) -> bool:
        return len(self.items) >= self.want


# ---------- 五下 u7 分数的加法和减法 ----------

def gen_g5b_u7(rng: random.Random) -> list[dict]:
    s = Sheet(16)
    guard = 0

    # 1) 同分母加（和仍是真分数）
    while len(s.items) < 4 and guard < 400:
        guard += 1
        d = rng.choice([5, 7, 9, 11, 13])
        a = rng.randint(1, d - 2)
        b = rng.randint(1, d - 1 - a)
        r = Fraction(a + b, d)
        s.try_add(f"{a}/{d} + {b}/{d}", fs(r),
                  [f"{a + b}/{d + d}",                       # 分母相加
                   fs(Fraction(a + b - 1, d)), fs(Fraction(a + b + 1, d))])

    # 2) 同分母减
    while len(s.items) < 8 and guard < 800:
        guard += 1
        d = rng.choice([6, 8, 9, 10, 12])
        a = rng.randint(3, d - 1)
        b = rng.randint(1, a - 2)
        r = Fraction(a - b, d)
        s.try_add(f"{a}/{d} - {b}/{d}", fs(r),
                  [f"{a - b}/{d * 2}",                       # 分母也被减了（经典错）
                   f"{a - b}/{d + 1}",
                   fs(Fraction(a - b + 1, d)), fs(Fraction(a - b - 1, d)) if a - b > 1 else None])

    # 3) 异分母加（一个分母是另一个的倍数，通分后是整十整百的小分母）
    while len(s.items) < 12 and guard < 1400:
        guard += 1
        small_d = rng.choice([2, 3, 4, 5])
        big_d = small_d * rng.choice([2, 3])
        b = rng.randint(1, big_d - 1)
        if gcd(b, big_d) != 1:
            continue
        r = Fraction(1, small_d) + Fraction(b, big_d)
        if r >= 1:
            continue
        s.try_add(f"1/{small_d} + {b}/{big_d}", fs(r),
                  [f"{1 + b}/{small_d + big_d}",             # 分母相加（经典错）
                   fs(r + Fraction(1, big_d)), fs(r - Fraction(1, big_d)) if r > Fraction(1, big_d) else None])

    # 4) 1 减分数
    while len(s.items) < 16 and guard < 2000:
        guard += 1
        d = rng.choice([5, 6, 7, 8, 9, 11, 12])
        a = rng.randint(2, d - 1)
        r = 1 - Fraction(a, d)
        s.try_add(f"1 - {a}/{d}", fs(r),
                  [f"{a - 1}/{d}",                           # 只减了分子
                   f"1/{d + a}", fs(r + Fraction(1, d))])
    return s.items


# ---------- 六上 u2 分数乘法 ----------

def gen_g6a_u2(rng: random.Random) -> list[dict]:
    s = Sheet(16)
    guard = 0

    # 1) 分数 × 整数：结果要么整数，要么真分数（不出带分数）
    while len(s.items) < 8 and guard < 900:
        guard += 1
        b = rng.choice([3, 4, 5, 6, 7, 8, 9])
        a = rng.randint(1, b - 1)
        if not proper(a, b):
            continue
        k = rng.randint(2, 9)
        r = Fraction(a * k, b)
        if not (r.denominator == 1 or r < 1) or not small(r):
            continue
        if r == 1:
            continue                                        # 「乘以自己的分母」白送分，跳过
        # 结果是整数时，干扰也给整数——`19/3` 这种假分数小学生一眼就排除，白送分
        if r.denominator == 1:
            n = int(r)
            cands = [str(n + 1), str(n - 1) if n > 1 else None, str(n + 2), fs(Fraction(a, b * k))]
        else:
            cands = [fs(Fraction(a * k + 1, b)), fs(Fraction(a, b * k)), fs(Fraction(a + k, b))]
        s.try_add(f"{a}/{b} × {k}", fs(r), cands)

    # 2) 分数 × 分数：两个因数都既约，积不过大
    while len(s.items) < 16 and guard < 1800:
        guard += 1
        b = rng.choice([3, 4, 5, 6, 8, 9])
        d = rng.choice([3, 4, 5, 6, 8, 9])
        a = rng.randint(1, b - 1)
        c = rng.randint(1, d - 1)
        if not proper(a, b) or not proper(c, d):
            continue
        r = Fraction(a, b) * Fraction(c, d)
        if not (r.denominator == 1 or r < 1) or not small(r):
            continue
        s.try_add(f"{a}/{b} × {c}/{d}", fs(r),
                  [fs(Fraction(a * c + 1, b * d)),            # 分子错一
                   fs(Fraction(a + c, b + d)),               # 分子加分子、分母加分母
                   fs(Fraction(a, b * d))])
    return s.items


# ---------- 六上 u3 分数除法 ----------

def gen_g6a_u3(rng: random.Random) -> list[dict]:
    s = Sheet(16)
    guard = 0

    # 1) 分数 ÷ 整数
    while len(s.items) < 6 and guard < 800:
        guard += 1
        b = rng.choice([3, 4, 5, 6, 7, 8, 9])
        a = rng.randint(1, b - 1)
        if not proper(a, b):
            continue
        k = rng.randint(2, 6)
        r = Fraction(a, b * k)
        if not small(r):
            continue
        s.try_add(f"{a}/{b} ÷ {k}", fs(r),
                  [fs(Fraction(a * k, b)),                   # 该除却乘了
                   fs(Fraction(a, b + k)), fs(r + Fraction(1, b * k))])

    # 2) 整数 ÷ 分数
    while len(s.items) < 11 and guard < 1400:
        guard += 1
        b = rng.choice([2, 3, 4, 5, 6])
        a = rng.randint(1, b - 1)
        if not proper(a, b):
            continue
        k = rng.randint(2, 8)
        r = Fraction(k * b, a)
        if not (r.denominator == 1 or r < 1) or not small(r):
            continue
        s.try_add(f"{k} ÷ {a}/{b}", fs(r),
                  [fs(Fraction(a, b * k)),                   # 该乘却除了
                   dec(r + 1), dec(r - 1)])

    # 3) 分数 ÷ 分数
    while len(s.items) < 16 and guard < 2600:
        guard += 1
        b = rng.choice([3, 4, 5, 6, 8])
        d = rng.choice([2, 3, 4, 5, 6])
        a = rng.randint(1, b - 1)
        c = rng.randint(1, d - 1)
        if not proper(a, b) or not proper(c, d):
            continue
        r = Fraction(a * d, b * c)
        if not (r.denominator == 1 or r < 1) or not small(r):
            continue
        wrong = Fraction(a * c, b * d)                        # 直接相乘（没取倒数）
        s.try_add(f"{a}/{b} ÷ {c}/{d}", fs(r),
                  [fs(wrong), fs(Fraction(b * c, a * d)), fs(Fraction(a + c, b + d))])
    return s.items


# ---------- 六上 u7 百分数 ----------

def gen_g6a_u7(rng: random.Random) -> list[dict]:
    s = Sheet(18)

    # 1) 百分数 → 小数
    for p in [75, 40, 8, 60, 125, 30]:
        s.try_add(f"{p}% 化成小数", dec(Fraction(p, 100)),
                  [f"{p}", f"{p / 10:g}", f"{p / 1000:g}"])

    # 2) 小数 → 百分数（干扰只给百分数，别把题面抄回来当选项）
    for v in [0.6, 0.08, 0.45, 1.2]:
        f = Fraction(v)
        s.try_add(f"{v} 化成百分数", f"{dec(f * 100)}%",
                  [f"{dec(f * 10)}%", f"{dec(f * 1000)}%", f"{dec(f * 100 + 5)}%"])

    # 3) 分数 → 百分数（教材要求的常见对应）
    for n, d in [(1, 2), (1, 4), (3, 4), (1, 5), (2, 5), (3, 5), (1, 10), (7, 10)]:
        f = Fraction(n, d)
        s.try_add(f"{n}/{d} 化成百分数", f"{int(f * 100)}%",
                  [f"{int(f * 10)}%", f"{int(f * 1000)}%", f"{int(Fraction(d - n, d) * 100)}%"])

    # 4) 求一个数的百分之几（干扰全是数字，不掺分数）
    for base, p in [(80, 25), (60, 50), (400, 5), (150, 20), (40, 75)]:
        r = Fraction(base * p, 100)
        s.try_add(f"{base} 的 {p}%", dec(r),
                  [dec(r * 10), dec(r / 10), dec(base - r)])
    return s.items


# ---------- 六下 u2 百分数（二）----------

DISCOUNT = {"八折": 80, "八五折": 85, "九折": 90, "七五折": 75, "六折": 60, "九五折": 95}
CHENG = {"三成": 30, "五成": 50, "八成": 80, "二成五": 25, "六成": 60}


def gen_g6b_u2(rng: random.Random) -> list[dict]:
    s = Sheet(16)

    for name, p in DISCOUNT.items():
        s.try_add(f"打{name}，就是按原价的百分之几出售？", f"{p}%",
                  [f"{p / 10:g}%", f"{100 - p}%", f"{p + 5}%"])

    for name, p in CHENG.items():
        s.try_add(f"{name}写成百分数是多少？", f"{p}%",
                  [f"{p / 10:g}%", f"{100 - p}%", f"{p + 5}%"])

    for price, name, p in [(200, "八折", 80), (500, "九折", 90), (80, "七五折", 75), (1200, "六折", 60)]:
        r = Fraction(price * p, 100)
        s.try_add(f"原价 {price} 元，打{name}，现价多少元？", dec(r),
                  [dec(price - r), dec(r + 10), dec(price)])     # 省下的钱 / 加十 / 没打折
    return s.items


GENS = {
    "math-g5b-u7": gen_g5b_u7,
    "math-g6a-u2": gen_g6a_u2,
    "math-g6a-u3": gen_g6a_u3,
    "math-g6a-u7": gen_g6a_u7,
    "math-g6b-u2": gen_g6b_u2,
}


def unit_name(book: str, uid: str) -> str:
    units = json.loads((DERIVED / book / "units.json").read_text(encoding="utf-8"))["units"]
    for u in units:
        if u["unit_id"] == uid:
            return (u["no_cn"] + "、" if u["no_cn"] else "") + u["name"]
    return uid


def main() -> None:
    rng = random.Random(SEED)
    by_book: dict[str, dict] = {}
    for uid, fn in GENS.items():
        book = "-".join(uid.split("-")[:2])          # math-g5b
        items = fn(rng)
        for it in items:
            it["gen"] = True
        by_book.setdefault(book, {})[uid] = {"name": unit_name(book, uid), "items": items}
        print(f"{uid}: {len(items)} 道")

    for book, units in by_book.items():
        path = DERIVED / book / "drills_gen.json"
        path.write_text(json.dumps({
            "book_id": book,
            "note": "本单元教材把分数印成竖排分数线（转文本后与整数分不开），答案也不印；"
                    "这些题由程序按本单元教过的题型生成，答案由程序算出，不是教材原题。",
            "units": units,
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        n = sum(len(v["items"]) for v in units.values())
        print(f"  → {book}: {len(units)} 个单元 · {n} 道 · {path.name}")


if __name__ == "__main__":
    main()
