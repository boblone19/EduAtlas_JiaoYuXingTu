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

ROOT = Path(__file__).resolve().parent.parent
IMG = Path(__file__).resolve().parent.parent / "output" / "web" / "hs" / "img"

# 图跟着册走：每册 <book>/img/。写盘前按图名找它现属的那一册（回迁后一张图只在一册里），
# 五册都没有就退回 hs/img 并提示人工移入——不按图名猜册号，猜错会把图写进别的册。
MATH = ROOT / "output" / "web" / "hs" / "math"
BOOK_IMG = [MATH / b / "img" for b in
            ("math-a-g1a", "math-a-g1b", "math-a-g2a", "math-a-g2b", "math-a-g2c")]


def dst_of(name):
    """返回这张图应当写入的路径：落在它现属那册的 img/ 下。"""
    for d in BOOK_IMG:
        if (d / name).exists():
            return d / name
    print("! %s 不在任何册的 img/ 里，先落 hs/img，请人工移入对应册" % name)
    return IMG / name


# 照片/渲染图（C 类）：lossy 80
PHOTOS = ["s81-1", "s81-p1", "s81-p2", "s81-p3", "s81-14"]
# 线稿/多子图（保留清晰度）：lossy 92
LINEWORK = ["s81-x2", "s81-x3", "s81-x7"]


def conv(name: str, quality: int) -> None:
    src = dst_of(name + ".png")
    if not src.exists():
        print("skip(missing) %s" % name)
        return
    dst = src.with_suffix(".webp")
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
