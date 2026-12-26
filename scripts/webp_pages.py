"""把一册的整页还原图（PNG）转成 WebP，给站点瘦身。

整页还原图是「教材原页整页渲染 + 量化 PNG」，全站语文 2290 张已经 540MB，
一册 109 张 26MB（单张中位 218KB、最大 1MB）。转 WebP q=86 后约为原来的 1/3，
字体边缘仍然清楚（页面上按版心宽显示，只有原图的 60% 左右，本来就有缩小余量）。

为什么用「同名 .webp + 渲染器优先取 webp」而不是改数据层里的路径：
`data/sections/<book>.json` 里写的是 `.png`，那是**原始产物名**（可以随时从 PDF 重出）；
页面要换格式是展示层的事，由 `section_page._img()` 在渲染时判一次
（同目录有 `.webp` 就用它），所以转一半、老数据、没转的册都能同时成立。

用法：
    python scripts/webp_pages.py chn-g1a                 # 转换，PNG 先留着（对比用）
    python scripts/webp_pages.py chn-g1a --drop-png      # 转换并删掉 PNG（真瘦身）
    python scripts/webp_pages.py chn-g1a --q 88          # 调质量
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


def page_dirs(book: str) -> list[Path]:
    """一册的页图目录：`<stage>/<subj>/<book>/img/<book>`，prim / jr 两处都找。"""
    out = []
    for stage in ("prim", "jr"):
        base = WEB / stage
        if not base.exists():
            continue
        for subj in base.iterdir():
            d = subj / book / "img" / book
            if d.is_dir():
                out.append(d)
    return out


def convert(book: str, q: int, drop_png: bool, report: bool, method: int = 4) -> None:
    dirs = page_dirs(book)
    if not dirs:
        sys.exit(f"没找到 {book} 的页图目录（应该在 output/web/prim|jr/<科目>/{book}/img/<book>/）")
    tot_png = tot_webp = 0
    n_conv = n_skip = n_err = 0
    for d in dirs:
        pngs = sorted(d.glob("*.png"))
        print(f"{d.relative_to(ROOT)}：{len(pngs)} 张", flush=True)
        for i, p in enumerate(pngs, 1):
            tot_png += p.stat().st_size
            if report:
                continue
            try:
                with Image.open(p) as im:
                    im = im.convert("RGB") if im.mode != "RGB" else im
                    buf = io.BytesIO()
                    im.save(buf, "WEBP", quality=q, method=method)
            except Exception as e:  # 单张坏图不该拖死整册
                n_err += 1
                print(f"  ! {p.name}: {e}", flush=True)
                continue
            data = buf.getvalue()
            wp = p.with_suffix(".webp")
            # 只有真省下空间才采用（个别纯色图 WebP 可能更大，那种留着 PNG）
            if len(data) >= p.stat().st_size * 0.85:
                n_skip += 1
                tot_webp += p.stat().st_size
                continue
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
    print(f"转换 {n_conv} 张、跳过 {n_skip} 张（WebP 不够小）"
          + (f"、出错 {n_err} 张" if n_err else ""))
    print(f"原 PNG {tot_png / 1048576:.1f} MB → 采用后合计 {tot_webp / 1048576:.1f} MB"
          f"（{tot_webp / max(tot_png, 1) * 100:.0f}%）" + ("；PNG 已删" if drop_png else f"；PNG 仍在盘上 {left / 1048576:.1f} MB"))
    if not drop_png:
        print("页面已优先取 .webp；确认清晰度没问题再带 --drop-png 跑一遍删掉 PNG。")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--q", type=int, default=86, help="WebP 质量（默认 86）")
    ap.add_argument("--method", type=int, default=4, help="libwebp 编码档位 0–6（默认 4，6 最慢）")
    ap.add_argument("--drop-png", action="store_true", help="转换后删掉 PNG")
    ap.add_argument("--report", action="store_true", help="只报告现状")
    a = ap.parse_args()
    convert(a.book, a.q, a.drop_png, a.report, a.method)


if __name__ == "__main__":
    main()
