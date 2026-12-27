# -*- coding: utf-8 -*-
"""体检：英语各册的配套音频是否真的落在 output/web 里（只报数，不转码）。

为什么要这一步：音频不进 git（.gitignore 挡 `output/web/{prim,jr,hs}/en/*/audio/`，
理由见 README「本地构建」），所以刚 clone 下来的工作区里页面能打开、翻开也有图，
但一条音轨都没有。发布或交付打包前先跑本脚本，缺了就跑重建：

  python scripts/check_en_audio.py              # 逐册报数，有缺失退出码 1
  python scripts/check_en_audio.py --quiet      # 只报汇总与要重建的册

重建命令（按学段，脚本会直接打印出来）：
  小学  python scripts/en_audio_map.py          && python scripts/en_audio_build.py
  初中  python scripts/en_audio_map_jhs.py --write && python scripts/en_audio_build.py en-g7a …
  高中  素材缺（raw_material/senior-high-school/english 只有 PDF），暂无可重建项

没有 audio_map.json 的册 = 该册本身没有配套素材（小学四册下册 + 高中七册），
不算失败，单独列出，避免和「该有却没落盘」混为一谈。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "en"
STAGES = [("prim", ROOT / "output" / "web" / "prim" / "en"),
          ("jr", ROOT / "output" / "web" / "jr" / "en"),
          ("hs", ROOT / "output" / "web" / "hs" / "en")]


def book_dir(book: str) -> Path | None:
    for _, base in STAGES:
        d = base / book
        if d.is_dir():
            return d
    return None


def stage_of(book: str) -> str:
    for name, base in STAGES:
        if (base / book).is_dir():
            return name
    return "?"


def main() -> int:
    quiet = "--quiet" in sys.argv[1:]
    books = sorted(p.name for p in DERIVED.iterdir()
                   if p.is_dir() and not p.name.startswith("_"))

    rows, no_map, missing = [], [], []
    total_files = total_have = 0
    for b in books:
        am = DERIVED / b / "audio_map.json"
        if not am.exists():
            no_map.append(b)
            continue
        j = json.loads(am.read_text(encoding="utf-8"))
        entries = [x for sec in (j.get("sections") or {}).values() for x in sec]
        entries += [x for us in (j.get("units") or {}).values() for x in us]
        files = []
        for e in entries:                      # 同一音轨可能被多处引用，按 file 去重
            f = e.get("file")
            if f and f not in files:
                files.append(f)
        d = book_dir(b)
        have = 0
        for f in files:
            p = (d / f) if d else None
            if p is not None and p.is_file() and p.stat().st_size > 0:
                have += 1
        total_files += len(files)
        total_have += have
        rows.append((b, stage_of(b), len(entries), len(files), have))
        if have < len(files):
            missing.append(b)

    if not quiet:
        print("%-12s %-4s %6s %6s %6s" % ("册", "段", "音轨", "文件", "已落盘"))
        for b, st, n, fn, hv in rows:
            flag = "" if hv == fn else "  ← 缺 %d" % (fn - hv)
            print("%-12s %-4s %6d %6d %6d%s" % (b, st, n, fn, hv, flag))

    print()
    print("有声册 %d 册，去重音轨文件 %d 个，已落盘 %d 个" % (len(rows), total_files, total_have))
    if no_map:
        print("无配套素材 %d 册（不算缺失）：%s" % (len(no_map), " ".join(no_map)))
    if missing:
        print("缺音频 %d 册：%s" % (len(missing), " ".join(missing)))
        prim = [b for b in missing if stage_of(b) == "prim"]
        jr = [b for b in missing if stage_of(b) == "jr"]
        if prim:
            print("  小学重建：python scripts/en_audio_map.py && python scripts/en_audio_build.py")
        if jr:
            print("  初中重建：python scripts/en_audio_map_jhs.py --write && "
                  "python scripts/en_audio_build.py " + " ".join(jr))
        return 1
    print("全部落盘：无需重建")
    return 0


if __name__ == "__main__":
    sys.exit(main())
