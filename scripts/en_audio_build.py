# -*- coding: utf-8 -*-
"""按 audio_map.json 把配套音频转码落进 output/web/prim/en/<book>/audio/。

编码按**目标文件后缀**决定，换格式只改 en_audio_map.py 的 EXT，本脚本不用动：
- `.m4a`（现役，2026-12-27 起）：AAC 32 kbps 单声道 44.1 kHz，全平台原生可播（含 Safari/iPad），
  体积约为 64k MP3 的 55%（12 册 325.9 MB → 约 181 MB）。教材录音本身就是语音，单声道不吃亏。
- `.opus`：libopus 32 kbps 单声道 48 kHz VBR，比 m4a 再省一成（约 144 MB），但 Ogg 容器
  Safari 不支持，只在明确只面向 Chrome/Edge 时用。
- `.mp3`：旧口径 64 kbps（语音 22.05k 单声道 / 歌曲 44.1k 立体声），保留作回滚。
- 幂等：目标文件已存在且非空就跳过，`--force` 才重转；转完把时长回填进
  audio_map.json（只在 dur 变化时写盘，JSON 仍是 indent=1 + LF）。
- 音频不进 git（.gitignore 里挡 output/web/prim/en/*/audio/），本脚本随时可重跑重建。

用法：
  python scripts/en_audio_build.py en-rm-g3a            # 一册
  python scripts/en_audio_build.py                      # 12 册
  python scripts/en_audio_build.py en-rm-g3a --force    # 重转
  python scripts/en_audio_build.py en-rm-g3a --dry      # 只报不写
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# 小学 12 册的音频素材在 raw_material/elementary-school/english 下，映射表里 source 只写子目录名；
# 初中英语（en-g7a…en-g9a）的素材在 junior-high-school/english 下，映射表另带 source_root。
RAW_ELEM = ROOT / "raw_material" / "elementary-school" / "english"
RAW_ALL = ROOT / "raw_material"
DERIVED = ROOT / "data" / "derived" / "en"
SECT = ROOT / "data" / "sections"

SONG = re.compile(r"song|doggie|do-re-mi|itsy|happy song|window|spider", re.I)
DUR = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
BITRATE = "32k"


def ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def transcode(src: Path, dst: Path, song: bool) -> float | None:
    """按目标后缀选编码器，转码并返回时长（秒）。"""
    ext = dst.suffix.lower()
    if ext == ".m4a":
        # +faststart：索引前置，本地/网络打开都能立刻拖进度
        enc = ["-c:a", "aac", "-b:a", BITRATE, "-ac", "1", "-ar", "44100",
               "-movflags", "+faststart", "-map_metadata", "-1"]
    elif ext == ".opus":
        enc = ["-c:a", "libopus", "-b:a", BITRATE, "-vbr", "on", "-ac", "1",
               "-ar", "48000", "-application", "audio"]
    else:
        enc = ["-ac", "2" if song else "1",
               "-ar", "44100" if song else "22050",
               "-b:a", "64k",
               "-map_metadata", "-1", "-id3v2_version", "0"]
    cmd = [ffmpeg_exe(), "-hide_banner", "-y", "-i", str(src)] + enc + [str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = DUR.search(r.stderr or "")
    if r.returncode != 0 or not dst.exists():
        raise SystemExit(f"转码失败：{src.name}\n{(r.stderr or '')[-800:]}")
    if not m:
        return None
    h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return round(h * 3600 + mi * 60 + s, 1)


def probe_dur(path: Path) -> float | None:
    """只读时长（重跑映射表后 dur 会清空，靠它补回，不重转）。"""
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = DUR.search(r.stderr or "")
    if not m:
        return None
    return round(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)), 1)


def run(book_id: str, force=False, dry=False) -> dict:
    mp = DERIVED / book_id / "audio_map.json"
    if not mp.exists():
        print(f"{book_id}: 缺 audio_map.json，先跑 scripts/en_audio_map.py")
        return {}
    book = json.loads((SECT / f"{book_id}.json").read_text(encoding="utf-8"))
    out_dir = ROOT / book.get("out_dir", f"output/web/prim/en/{book_id}")
    adir = out_dir / "audio"
    amap = json.loads(mp.read_text(encoding="utf-8"))
    src_dir = ((RAW_ALL / amap["source_root"] / amap["source"]) if amap.get("source_root")
               else (RAW_ELEM / amap["source"]))

    made = skipped = 0
    total = 0
    changed = False
    for group in ("sections", "units"):
        for rows in amap.get(group, {}).values():
            for row in rows:
                src = src_dir / row["src"]
                dst = adir / Path(row["file"]).name
                if not src.exists():
                    raise SystemExit(f"素材缺失：{src}")
                if dst.exists() and dst.stat().st_size > 0 and not force:
                    skipped += 1
                    if not row.get("dur") and not dry:
                        d = probe_dur(dst)
                        if d and row.get("dur") != d:
                            row["dur"] = d
                            changed = True
                elif dry:
                    print(f"  [dry] {dst.name}  ← {row['src'][:60]}")
                    made += 1
                    continue
                else:
                    adir.mkdir(parents=True, exist_ok=True)
                    dur = transcode(src, dst, bool(SONG.search(row["label"])))
                    if dur and row.get("dur") != dur:
                        row["dur"] = dur
                        changed = True
                    made += 1
                total += dst.stat().st_size if dst.exists() else 0

    if changed and not dry:
        mp.write_text(json.dumps(amap, ensure_ascii=False, indent=1) + "\n",
                      encoding="utf-8", newline="\n")
    n = sum(len(v) for g in ("sections", "units") for v in amap.get(g, {}).values())
    if not dry:
        size = sum(p.stat().st_size for p in adir.glob("*")
                   if p.is_file() and p.suffix.lower() in (".mp3", ".m4a", ".opus")) if adir.exists() else 0
        print(f"{book_id}: {n} 条（新转 {made} / 已有 {skipped}），"
              f"audio/ 合计 {size / 1048576:.1f} MB")
    return amap


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    force = "--force" in argv
    dry = "--dry" in argv
    books = args or [p.parent.name for p in sorted(DERIVED.glob("*/audio_map.json"))]
    for b in books:
        run(b, force=force, dry=dry)


if __name__ == "__main__":
    main(sys.argv)
