"""高中站插图 WebP 转换（习题/照片类，按 D-522 口径：不追求矢量，只提性能）。

用法：
    python scripts/hs_webp.py            # 转预设清单
    python scripts/hs_webp.py s81-p4     # 转指定图（不带扩展名）

照片类走 quality=80，线稿/示意类走 quality=92 且 preserve 细线。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

IMG = Path(__file__).resolve().parent.parent / "output" / "web" / "hs" / "img"

# 照片/渲染图（C 类）：lossy 80
PHOTOS = ["s81-1", "s81-p1", "s81-p2", "s81-p3", "s81-14"]
# 线稿/多子图（保留清晰度）：lossy 92
LINEWORK = ["s81-x2", "s81-x3", "s81-x7"]


def conv(name: str, quality: int) -> None:
    src = IMG / (name + ".png")
    if not src.exists():
        print("skip(missing) %s" % name)
        return
    dst = IMG / (name + ".webp")
    im = Image.open(src)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA")
    im.save(dst, "WEBP", quality=quality, method=6)
    a, b = src.stat().st_size, dst.stat().st_size
    print("%-10s q=%d %7.1f KB -> %6.1f KB  (-%.0f%%)"
          % (name, quality, a / 1024.0, b / 1024.0, (1 - b / a) * 100))


def main() -> None:
    args = sys.argv[1:]
    if args:
        for n in args:
            conv(n, 92)
        return
    for n in PHOTOS:
        conv(n, 80)
    for n in LINEWORK:
        conv(n, 92)


if __name__ == "__main__":
    main()
