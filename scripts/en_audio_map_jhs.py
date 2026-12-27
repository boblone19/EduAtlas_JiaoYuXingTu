# -*- coding: utf-8 -*-
"""初中英语（人教 2024 新版）配套音频 → data/derived/en/<book>/audio_map.json。

素材：raw_material/junior-high-school/english/audio_人教版（614 个 mp3、1.53 GB）。
命名有三套并存（`义务教育教科书 英语 七年级 上册`、`义务教育教科书•英语 七年级上册`、
`[人教版] …`），同一条音轨还带 `(2)` 副本，所以先解析成「册 + 单元 + 板块 + 题号」四元组
再按四元组归并，同组取一个代表文件（优先不带 (2)，其次体积大的）。

落盘口径（与小学 en_audio_map/en_audio_build 同构）：
- `sections["1.1"]` = Section A 那一课时的音轨 + Pronunciation（Pronunciation 页在 A 节范围里）；
  `sections["1.2"]` = Section B；Starter 记 `S1.1` / `S1.2`。
- `units["u1"]` = 整单元录音（scope=unit）+ 单词表（scope=vocab），只上单元页。
- label 取短：`A 1b`、`B 1c`、`语音 1`、`Unit 1`、`Unit 1 单词`——节页那排分段按钮一行要放得下。

用法：python scripts/en_audio_map_jhs.py            # 只出报告
      python scripts/en_audio_map_jhs.py --write    # 写 audio_map.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "raw_material" / "junior-high-school" / "english" / "audio_人教版"
DER = ROOT / "data" / "derived" / "en"

BOOK_MAP = {"七上": "en-g7a", "七下": "en-g7b", "八上": "en-g8a",
            "八下": "en-g8b", "九上": "en-g9a"}
BOOKS = list(BOOK_MAP.values())

PAT_BOOK = re.compile(r"(七|八|九)年级\s*(上册|下册)")
PAT_UNIT = re.compile(r"^(Starter Unit|Unit)\s*(\d+)(?:\s+(Pronunciation|Section A|Section B)"
                      r",\s*(\d+[a-z]?))?$")
PAT_VOCAB = re.compile(r"Vocabulary in Each Unit[ _](Starter Unit|Unit)\s*(\d+)")


def parse(name: str):
    """→ (book, unit_key, unit_no, kind, block, item, dup, size) 或 None。

    kind: unit（整单元录音）/ vocab（单词表）/ sec（板块音轨）
    """
    if not name.lower().endswith(".mp3"):
        return None
    stem = name[:-4]
    if " - " not in stem:
        return None
    head, tail = stem.rsplit(" - ", 1)
    m = PAT_BOOK.search(head)
    if not m:
        return None
    book = BOOK_MAP[f"{m.group(1)}{'上' if m.group(2).startswith('上') else '下'}"]
    tail = tail.strip()
    dup = bool(re.search(r"\(\d+\)$", tail))
    tail = re.sub(r"\s*\(\d+\)$", "", tail).strip()
    tail = re.sub(r"^\d{2}\s+", "", tail).strip()
    uk = lambda pre, n: ("s" if pre == "Starter Unit" else "u") + n  # noqa: E731
    m = PAT_VOCAB.search(tail)
    if m:
        return (book, uk(m.group(1), str(int(m.group(2)))), int(m.group(2)), "vocab", None, None, dup)
    m = PAT_UNIT.match(tail)
    if not m:
        return None
    pre, no, block, item = m.group(1), int(m.group(2)), m.group(3), m.group(4)
    key = uk(pre, str(no))
    if not block:
        return (book, key, no, "unit", None, None, dup)
    return (book, key, no, "sec", block, item, dup)


def item_rank(item: str):
    m = re.match(r"(\d+)([a-z]?)", item or "")
    return (int(m.group(1)), m.group(2)) if m else (99, "")


def build():
    rows, bad = [], []
    for p in sorted(SRC.glob("*.mp3")):
        r = parse(p.name)
        if not r:
            bad.append(p.name)
            continue
        rows.append(r + (p.stat().st_size, p.name))

    # 归并：(book, unit_key, kind, block, item) → 代表文件
    groups: dict[tuple, dict] = {}
    for book, key, no, kind, block, item, dup, size, name in rows:
        g = (book, key, kind, block, item)
        cur = groups.get(g)
        score = (0 if dup else 1, size)
        if cur is None or score > cur["score"]:
            groups[g] = {"score": score, "name": name, "book": book, "unit": key,
                         "no": no, "kind": kind, "block": block, "item": item}
    return groups, bad, len(rows)


LABEL_BLOCK = {"Pronunciation": "语音", "Section A": "A", "Section B": "B"}


def emit(groups):
    maps = {b: {"book_id": b,
                "source_root": "junior-high-school/english",
                "source": "audio_人教版",
                "grade": "", "style_cover": "人教 2024 新版",
                "sections": {}, "units": {}, "unmapped": []} for b in BOOKS}

    for g in groups.values():
        book, unit, no, kind = g["book"], g["unit"], g["no"], g["kind"]
        amap = maps[book]
        if kind == "sec":
            sec_no = (f"S{no}.1" if g["block"] != "Section B" else f"S{no}.2") if unit[0] == "s" \
                else (f"{no}.1" if g["block"] != "Section B" else f"{no}.2")
            short = "p" if g["block"] == "Pronunciation" else ("a" if g["block"] == "Section A" else "b")
            fn = f"{book}-{unit}-{short}-{g['item']}.m4a"
            label = f"{LABEL_BLOCK[g['block']]} {g['item']}"
            amap["sections"].setdefault(sec_no, []).append({
                "label": label, "file": f"audio/{fn}", "src": g["name"],
                # 排序：Section A / B 的题号音轨在前，Pronunciation（语音 1/2）排在课时末尾——
                # 教材里语音页就在 Section A 的最后一页，听力题不会先听到语音。
                "scope": "sec", "ord": (1 if short == "p" else 0, item_rank(g["item"])),
                "dur": None, "_g": g,
            })
        elif kind == "unit":
            label = f"Starter Unit {no}" if unit[0] == "s" else f"Unit {no}"
            fn = f"{book}-{unit}-unit.m4a"
            amap["units"].setdefault(unit, []).insert(0, {
                "label": label, "file": f"audio/{fn}", "src": g["name"],
                "scope": "unit", "ord": (0, (0, "")), "dur": None, "_g": g,
            })
        else:  # vocab
            label = f"Starter Unit {no} 单词" if unit[0] == "s" else f"Unit {no} 单词"
            fn = f"{book}-{unit}-vocab.m4a"
            amap["units"].setdefault(unit, []).append({
                "label": label, "file": f"audio/{fn}", "src": g["name"],
                "scope": "vocab", "ord": (1, (0, "")), "dur": None, "_g": g,
            })

    for b, amap in maps.items():
        for coll in ("sections", "units"):
            for k in list(amap[coll]):
                rs = sorted(amap[coll][k], key=lambda r: r["ord"])
                for r in rs:
                    del r["ord"]
                    del r["_g"]
                amap[coll][k] = rs
    return maps


def main(argv):
    write = "--write" in argv
    groups, bad, n_raw = build()
    maps = emit(groups)

    print(f"扫描 {n_raw} 个 mp3，解析成功 {n_raw - len(bad)}，未解析 {len(bad)}")
    for name in bad[:12]:
        print("  ?", name)
    for b in BOOKS:
        amap = maps[b]
        n_sec = sum(len(v) for v in amap["sections"].values())
        n_unit = sum(len(v) for v in amap["units"].values())
        units = sorted(set(list(amap["units"]) + [k.split(".")[0].replace("S", "s")
                                                  for k in amap["sections"]]))
        print(f"{b}: sections {len(amap['sections'])} 课时 / {n_sec} 条音轨，"
              f"units {len(amap['units'])} 组 / {n_unit} 条（整单元+单词表），单元 {units}")
        miss = [u for u in amap["units"] if not u.startswith("s") and
                not any(k.startswith(u[1:] + ".")
                        for k in amap["sections"] if not k.startswith("S"))]
        if miss:
            print("   无板块音轨的单元:", miss)

    if write:
        for b, amap in maps.items():
            p = DER / b / "audio_map.json"
            p.write_text(json.dumps(amap, ensure_ascii=False, indent=1) + "\n",
                         encoding="utf-8", newline="\n")
        print("已写 5 份 audio_map.json")
    else:
        print("（未写盘，加 --write）")


if __name__ == "__main__":
    main(sys.argv)
