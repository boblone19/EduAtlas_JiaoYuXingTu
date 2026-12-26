# -*- coding: utf-8 -*-
"""补齐三上 3.1/3.2 早期手工裁的 10 张图（crops.json 里没有记录）。

这些图在做 3.1 时是单独裁的，后来图片目录重建只剩 crops.json 里的记录，
本脚本按印刷页 + rect 重新出图，并把记录补进 math-g3a.crops.json。
"""
import json
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "raw_material/elementary-school/mathematics/人教版_义务教育教科书·数学_三年级上册.pdf"
IMG = ROOT / "output/web/prim/math/math-g3a/img/math-g3a"
CROPS = ROOT / "data/sections/math-g3a.crops.json"
ZOOM = 3.2
OFFSET = 5

# name, 印刷页, rect, 说明
EXTRA = [
    ("p20-circles", 20, (83, 220, 459, 325), "3.1 用直尺量数学书的长、宽、厚（三处圆形放大）"),
    ("p20-ruler", 20, (62, 448, 460, 512), "3.1 放大镜示意：直尺上 1 厘米里 10 个 1 毫米"),
    ("p21-id", 21, (283, 40, 412, 98), "3.1 身份证大约厚 1 毫米"),
    ("p21-cut", 21, (78, 205, 442, 270), "3.1 做一做 1：回形针与钉子压在直尺上"),
    ("p21-line", 21, (163, 316, 438, 356), "3.1 做一做 2：三条待测线段"),
    ("p21-dm", 21, (115, 471, 432, 526), "3.1 直尺上指出 10 厘米，1 分米 = 10 厘米"),
    ("p21-hand", 21, (205, 566, 465, 688), "3.1 用手势表示 1 分米的长度"),
    ("p22-m", 22, (72, 95, 468, 128), "3.1 1 米长的尺带：1 米 = 10 分米"),
    ("p22-ex1", 22, (82, 172, 452, 302), "3.1 硬币厚 3 厘米 / 桌高 70 厘米"),
    ("p22-cut", 22, (80, 460, 448, 512), "3.1 做一做 1：橡皮与铅笔放在直尺上"),
]


def main():
    doc = pymupdf.open(PDF)
    IMG.mkdir(parents=True, exist_ok=True)
    crops = json.loads(CROPS.read_text(encoding="utf-8"))
    have = {c["name"] for c in crops}
    for name, printed, (x0, y0, x1, y1), note in EXTRA:
        pg = doc[printed + OFFSET - 1]
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM),
                            clip=pymupdf.Rect(x0, y0, x1, y1))
        f = IMG / f"{name}.png"
        pix.save(f)
        im = Image.open(f).convert("RGB")
        im.quantize(256, method=Image.MEDIANCUT,
                    dither=Image.FLOYDSTEINBERG).save(f, optimize=True)
        if name not in have:
            crops.append({"name": name, "pdf": printed + OFFSET,
                          "rect": [x0, y0, x1, y1], "note": note})
        print(f"{name} {pix.width}x{pix.height}")
    CROPS.write_text(json.dumps(crops, ensure_ascii=False, indent=1), encoding="utf-8")
    print("补录", len(EXTRA), "条 →", CROPS.relative_to(ROOT))


if __name__ == "__main__":
    main()
