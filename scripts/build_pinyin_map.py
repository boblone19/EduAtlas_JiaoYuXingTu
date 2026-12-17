"""推导并校验语文教材拼音子集字体的字母映射表。

背景
----
语文册的注音用子集字体 HanyuXi-JZ，字形是对的，但文本层里存的是字形编码：
    tiān -> 'tiQn'、shù -> 'shM'、gāo -> 'gQo'
字体 cmap 是恒等映射（ASCII->ASCII），元数据里读不出真值。

做法
----
不靠猜测，用证据反推：按坐标把「汉字」与它正上方的「拼音」配对，
再用 pypinyin 求出该字的真实拼音，逐位对齐后投票。
配对数够多时，正确映射会压倒多音字带来的噪声。

产出 data/pinyin_map.json：
    {"mapping": {"Q": "ā", ...}, "stats": {...}, "votes": {...}}

用法：python scripts/build_pinyin_map.py
"""

from __future__ import annotations

import collections
import csv
import json
import unicodedata
from pathlib import Path

import pymupdf
from pypinyin import Style, pinyin

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.csv"
OUT = ROOT / "data" / "pinyin_map.json"

# 只接受「字与拼音正上下对齐」的配对，容差取字号的 1.2 倍
Y_TOLERANCE = 22

# 证据二：教材四线格的声调表。
# 一年级上册 p21「a o e」与 p23「i u ü」的四线格按「一声/二声/三声/四声」四列排布，
# 文本层的编码与之逐格对应（已渲染页面核对字形）：
#     a: Q W A S    o: T Y G H    e: E R D F
#     i: U I J K    u: O P L M    ü: N B V C
# 汉字注音只覆盖到部分字母（jü 按省写规则作 ju，ü 很少出现），
# 靠投票补不全，四线格这张表正好补齐。
GRID_TABLE = {
    "a": "QWAS",
    "o": "TYGH",
    "e": "ERDF",
    "i": "UIJK",
    "u": "OPLM",
    "ü": "NBVC",
}
TONE_MARKS = ["\u0304", "\u0301", "\u030c", "\u0300"]  # 一 二 三 四声


def grid_mapping() -> dict[str, str]:
    out = {}
    for vowel, codes in GRID_TABLE.items():
        for mark, code in zip(TONE_MARKS, codes):
            base = "u\u0308" if vowel == "ü" else vowel
            out[code] = unicodedata.normalize("NFC", base + mark)
    return out


def strip_tone(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


def is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def collect_pairs(pdf: Path, stats: collections.Counter):
    """返回 [(汉字, 原始拼音串)]，只保留能唯一配对且长度一致的样本。"""
    pairs = []
    with pymupdf.open(pdf) as doc:
        for page in doc:
            spans = [s for b in page.get_text("dict")["blocks"] if b["type"] == 0
                     for line in b["lines"] for s in line["spans"]]
            pinyins = [s for s in spans if "HanyuXi" in s["font"]]
            chars = [s for s in spans if "HanyuXi" not in s["font"] and s["size"] >= 15]
            for p in pinyins:
                raw = p["text"].strip()
                if not raw or not raw.isascii() or not raw.isalpha():
                    continue
                stats["pinyin_spans"] += 1
                px0, ptop, px1, pbot = p["bbox"]
                hits = []
                for c in chars:
                    t = c["text"].strip()
                    if len(t) != 1 or not is_cjk(t):
                        continue
                    cx0, ctop, cx1 = c["bbox"][0], c["bbox"][1], c["bbox"][2]
                    if 0 <= ctop - pbot <= Y_TOLERANCE and cx0 < px1 and px0 < cx1:
                        hits.append((abs((cx0 + cx1) / 2 - (px0 + px1) / 2), t))
                if len(hits) != 1:
                    stats["ambiguous"] += 1
                    continue
                pairs.append((hits[0][1], raw))
    return pairs


def main() -> None:
    books = [r for r in csv.DictReader(MANIFEST.open(encoding="utf-8-sig"))
             if r["subject"] == "chn"]
    stats = collections.Counter()
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    all_pairs: list[tuple[str, str]] = []

    for r in books:
        pdf = ROOT / r["rel_path"]
        if not pdf.exists():
            continue
        pairs = collect_pairs(pdf, stats)
        stats["pairs"] += len(pairs)
        all_pairs += pairs
        for ch, raw in pairs:
            true = pinyin(ch, style=Style.TONE, errors="ignore")[0][0]
            if len(true) != len(raw):
                continue
            base = strip_tone(true)
            if len(base) != len(raw):
                continue
            ok = all(rr == bb or (rr.isupper() and tt != bb)
                     for rr, tt, bb in zip(raw, true, base))
            if not ok:
                continue
            stats["aligned"] += 1
            for rr, tt, bb in zip(raw, true, base):
                if rr != bb:
                    votes[rr][tt] += 1

    # 合并：四线格给全 24 个编码，投票结果用于交叉验证
    grid = grid_mapping()
    mapping, conflicts, agree = {}, [], 0
    for code, uni in sorted(grid.items()):
        mapping[code] = uni
        if code in votes:
            top, n = votes[code].most_common(1)[0]
            total = sum(votes[code].values())
            if top == uni:
                agree += 1
            else:
                conflicts.append({"code": code, "from_grid": uni, "from_votes": top,
                                  "ratio": round(n / total, 3)})
    extra = set(votes) - set(grid)
    for code in extra:
        top, n = votes[code].most_common(1)[0]
        conflicts.append({"code": code, "from_grid": None, "from_votes": top,
                          "ratio": round(n / sum(votes[code].values()), 3)})

    for code in sorted(mapping):
        vote = votes.get(code)
        detail = f"投票 {vote.most_common(1)[0][1]}/{sum(vote.values())}" if vote else "仅四线格"
        print(f"  {code} -> {mapping[code]}   ({detail})")

    # 解码校验。注意：教材按变调注音（"一片片" 的「一」标 yí），
    # 而 pypinyin 默认给本调 yī，所以「声调不一致」不等于解码错，需分开统计。
    exact = tone_diff = bad = 0
    samples = []
    for ch, raw in all_pairs:
        decoded = "".join(mapping.get(c, c) for c in raw)
        readings = {p[0] for p in pinyin(ch, style=Style.TONE, heteronym=True, errors="ignore")}
        if decoded in readings:
            exact += 1
        elif strip_tone(decoded) in {strip_tone(r) for r in readings}:
            tone_diff += 1
        else:
            bad += 1
            if len(samples) < 10:
                samples.append({"char": ch, "raw": raw, "decoded": decoded,
                                "readings": sorted(readings)[:4]})
    total_pairs = exact + tone_diff + bad
    acc = exact / total_pairs if total_pairs else 0

    payload = {
        "mapping": mapping,
        "sources": {
            "grid": "教材四线格声调表（一年级上册 p21 a o e / p23 i u ü），已渲染核对字形",
            "votes": "12 册汉字注音与 pypinyin 反向对齐投票",
            "grid_vote_agree": agree,
        },
        "stats": {
            **stats,
            "books": len(books),
            "decode_exact": exact,
            "decode_tone_diff": tone_diff,
            "decode_bad": bad,
            "decode_accuracy": round(acc, 4),
        },
        "conflicts": conflicts,
        "votes": {k: dict(v.most_common(6)) for k, v in sorted(votes.items())},
        "missamples": samples,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n配对 {stats['pairs']} 组，可对齐 {stats['aligned']} 组")
    print(f"映射 {len(mapping)} 个字母，与四线格冲突 {len(conflicts)} 处")
    print(f"逐字还原：完全一致 {exact}，声调不一致（变调/多音字）{tone_diff}，字母不符 {bad}")
    print(f"完全一致率 {acc:.2%}")
    for s in samples:
        print(f"  未命中样例: {s['char']} {s['raw']} -> {s['decoded']}，实际读音 {s['readings']}")
    print(f"\n-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
