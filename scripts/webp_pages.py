"""把一册的整页还原图（PNG）转成 WebP，给站点瘦身。

整页还原图是「教材原页整页渲染 + 量化 PNG」，全站语文 2290 张曾是 540MB。
转 WebP 后约为原来的 1/3（照片/插图页），纯文字线稿页则是「无损 WebP 省 25%」——
两种情况都靠同一个办法吃下来：每张图上同时算一次 lossy(q=86) 和 lossless，
取体积更小的那个。所以本脚本对任何一类页图都至少不会变大。

为什么用「同名 .webp + 渲染器优先取 webp」而不是改数据层里的路径：
`data/sections/<book>.json` 里写的是 `.png`，那是**原始产物名**（可以随时从 PDF 重出）；
页面要换格式是展示层的事，由 `section_page._img()` 在渲染时判一次
（同目录有 `.webp` 就用它），所以转一半、老数据、没转的册都能同时成立。

目录形态两种都认：
- 扁平 `<stage>/<subj>/<book>/img/*.png`（新口径，img 下直接就是图）
- 嵌套 `<stage>/<subj>/<book>/img/<book>/*.png`（旧口径，仍兼容）

用法：
    python scripts/webp_pages.py chn-g1a                 # 转换，PNG 先留着（对比用）
    python scripts/webp_pages.py chn-g1a --drop-png      # 转换并删掉 PNG（真瘦身）
    python scripts/webp_pages.py chn-g1a --force         # 不设阈值：只要 PNG 在就转成 webp
    python scripts/webp_pages.py chn-g1a --force --drop-png   # 全量淘汰 PNG（小学语文口径）
    python scripts/webp_pages.py chn-g1a --q 88          # 调 lossy 质量
    python scripts/webp_pages.py chn-g1a --method 6      # 更慢更小（默认 4）
    python scripts/webp_pages.py chn-g1a --report        # 只看现状，不写文件

PNG 删了也能恢复：`gen_chn_pages.py <book>` / `gen_jr_pages.py <book>` / `gen_g4_pages.py` 等
页图生成器会按同一套裁切参数重出（口径见 docs/migrate-legacy-book.md）。

method：libwebp 的编码档位，0 最快、6 最慢。6 在几册（如 chn-g8b）上出现过
「几十分钟转不动一张」的情况，日常批量用 4；要极限压体积再单独对某册上 6。
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "output" / "web"


def _stage_subj(book: str):
    """math-g3a -> ('prim','math')；math-g7a -> ('jr','math')；chn-g3a -> ('prim','chn')。"""
    if "-g" not in book:
        return None, None
    head, _, grade = book.partition("-g")
    digits = ""
    for ch in grade:
        if ch.isdigit():
            digits += ch
        else:
            break
    if not digits:
        return None, None
    stage = "prim" if int(digits) <= 6 else "jr"
    subj = {"math": "math", "chn": "chn", "en": "en", "en-rm": "en"}.get(head)
    return stage, subj


def page_dirs(book: str) -> list[Path]:
    """一册的页图目录，支持三种形态（prim / jr 两处都找）：

    1. 学科级共享 `<stage>/<subj>/img`（小学数 12 册共用，如 prim/math/img）；
    2. 册内扁平 `<stage>/<subj>/<book>/img`（img 下直接是图）；
    3. 旧嵌套 `<stage>/<subj>/<book>/img/<book>`（册 img 根无图时回落）。
    学科级目录不区分册，命中后整目录作为转换范围（转换按文件幂等）。
    """
    out = []
    for stage in ("prim", "jr"):
        base = WEB / stage
        if not base.exists():
            continue
        for subj in base.iterdir():
            img = subj / book / "img"
            if not img.is_dir():
                continue
            if any(img.glob("*.png")) or any(img.glob("*.webp")):
                if img not in out:
                    out.append(img)
            elif (img / book).is_dir() and (img / book) not in out:
                out.append(img / book)
    want_stage, want_subj = _stage_subj(book)
    if want_stage and want_subj:
        shared = WEB / want_stage / want_subj / "img"
        if shared.is_dir() and (any(shared.glob("*.png")) or any(shared.glob("*.webp"))):
            if shared not in out:
                out.append(shared)
    return out


def encode(p: Path, q: int, method: int) -> bytes:
    """一张 PNG → WebP 字节：lossy 与 lossless 各算一次，取小的。"""
    with Image.open(p) as im:
        rgb = im.convert("RGB") if im.mode != "RGB" else im
        b1 = io.BytesIO()
        rgb.save(b1, "WEBP", quality=q, method=method)
        b2 = io.BytesIO()
        rgb.save(b2, "WEBP", lossless=True, quality=100, method=method)
    d1, d2 = b1.getvalue(), b2.getvalue()
    return d1 if len(d1) <= len(d2) else d2


def convert(book: str, q: int, drop_png: bool, report: bool, method: int = 4,
            force: bool = False) -> None:
    dirs = page_dirs(book)
    if not dirs:
        sys.exit(f"没找到 {book} 的页图目录（output/web/prim|jr/<科目>/{book}/img/）")
    tot_png = tot_webp = 0
    n_conv = n_keep = n_skip = n_err = 0
    for d in dirs:
        pngs = sorted(d.glob("*.png"))
        print(f"{d.relative_to(ROOT)}：{len(pngs)} 张 PNG", flush=True)
        for i, p in enumerate(pngs, 1):
            size_p = p.stat().st_size
            tot_png += size_p
            if report:
                continue
            wp = p.with_suffix(".webp")
            old = wp.stat().st_size if wp.exists() else None
            try:
                if force and old is not None and old <= size_p * 0.6:
                    # 已有 webp 明显更小（照片页），不必重算，直接按旧 webp 处理
                    n_keep += 1
                    tot_webp += old
                    if drop_png:
                        p.unlink()
                    continue
                data = encode(p, q, method)
            except Exception as e:  # 单张坏图不该拖死整册
                n_err += 1
                print(f"  ! {p.name}: {e}", flush=True)
                continue
            if not force and len(data) >= size_p * 0.85:
                # 默认口径：WebP 不够小就留着 PNG（force 时忽略这条，一律采用）
                n_skip += 1
                tot_webp += size_p
                continue
            if old is not None and old <= len(data):
                n_keep += 1
                tot_webp += old
            else:
                wp.write_bytes(data)
                n_conv += 1
                tot_webp += len(data)
            if drop_png:
                p.unlink()
            if i % 20 == 0:
                print(f"  … {i}/{len(pngs)}", flush=True)
    if report:
        n_webp = sum(p.stat().st_size for d in dirs for p in d.glob("*.webp"))
        n_png_left = sum(p.stat().st_size for d in dirs for p in d.glob("*.png"))
        print(f"现状：PNG {tot_png / 1048576:.1f} MB，WebP {n_webp / 1048576:.1f} MB，"
              f"PNG 仍在盘上 {n_png_left / 1048576:.1f} MB")
        return
    left = sum(p.stat().st_size for d in dirs for p in d.glob("*.png"))
    print(f"写入 {n_conv} 张、沿用旧 webp {n_keep} 张"
          + (f"、跳过 {n_skip} 张（WebP 不够小）" if n_skip else "")
          + (f"、出错 {n_err} 张" if n_err else ""))
    print(f"原 PNG {tot_png / 1048576:.1f} MB → 采用后合计 {tot_webp / 1048576:.1f} MB"
          f"（{tot_webp / max(tot_png, 1) * 100:.0f}%）"
          + ("；PNG 已全删" if drop_png else f"；PNG 仍在盘上 {left / 1048576:.1f} MB"))
    if not drop_png:
        print("页面已优先取 .webp；确认清晰度没问题再带 --drop-png 跑一遍删掉 PNG。")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--q", type=int, default=86, help="WebP lossy 质量（默认 86）")
    ap.add_argument("--method", type=int, default=4, help="libwebp 编码档位 0–6（默认 4，6 最慢）")
    ap.add_argument("--force", action="store_true",
                    help="不设阈值：有 PNG 就出 webp（lossy/lossless 取小），配合 --drop-png 可全量淘汰 PNG")
    ap.add_argument("--drop-png", action="store_true", help="转换后删掉 PNG")
    ap.add_argument("--report", action="store_true", help="只报告现状")
    a = ap.parse_args()
    convert(a.book, a.q, a.drop_png, a.report, a.method, a.force)


if __name__ == "__main__":
    main()
