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

    mapping, conflicts = {}, []
    for raw, counter in sorted(votes.items()):
        top, n = counter.most_common(1)[0]
        total = sum(counter.values())
        mapping[raw] = top
        if n / total < 0.9:
            conflicts.append({"code": raw, "top": top, "ratio": round(n / total, 3),
                              "dist": dict(counter.most_common(4))})
        print(f"  {raw} -> {top}   {n}/{total} ({n / total:.1%})")

    # 解码校验：把原始拼音还原，看是否落在该字所有读音里
    right = wrong = 0
    samples = []
    for ch, raw in all_pairs:
        decoded = "".join(mapping.get(c, c) for c in raw)
        readings = {p[0] for p in pinyin(ch, style=Style.TONE, heteronym=True, errors="ignore")}
        if decoded in readings:
            right += 1
        else:
            wrong += 1
            if len(samples) < 12:
                samples.append({"char": ch, "raw": raw, "decoded": decoded,
                                "readings": sorted(readings)[:4]})
    acc = right / (right + wrong) if right + wrong else 0

    payload = {
        "mapping": mapping,
        "stats": {
            **stats,
            "books": len(books),
            "decode_right": right,
            "decode_wrong": wrong,
            "decode_accuracy": round(acc, 4),
        },
        "conflicts": conflicts,
        "votes": {k: dict(v.most_common(6)) for k, v in sorted(votes.items())},
        "missamples": samples,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n配对 {stats['pairs']} 组，可对齐 {stats['aligned']} 组")
    print(f"映射 {len(mapping)} 个字母，低置信冲突 {len(conflicts)} 个")
    print(f"整串还原正确率 {acc:.2%}（{right}/{right + wrong}）")
    for s in samples:
        print(f"  未命中样例: {s['char']} {s['raw']} -> {s['decoded']}，实际读音 {s['readings']}")
    print(f"\n-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
