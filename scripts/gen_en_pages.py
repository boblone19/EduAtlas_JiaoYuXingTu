# -*- coding: utf-8 -*-
"""英语（人教·精通版）整页还原图：PDF 印刷页 → PNG 页图。

为什么英语也走「整页还原」而不是重排正文：这套教材正文是「情境漫画 + 气泡台词」，
文字层抽出来是交错的（同一页多个气泡的句子前后穿插），且一页上有几十个矢量图元，
重排必然把「谁在跟谁说话」丢掉。所以一节 = 一页教材原图 + 该页台词/词句的文本稿。

页码口径（逐册标定，已实测）：
    en-rm-g3a  印刷页 = PDF 页 − 5（pdf7 = 第 2 页，pdf 8 = 第 3 页 …）
裁切窗：页脚 y≥699 是「页码 + 仅供个人学习使用…」水印，正文区到 ~690，
        所以 BOX 底收到 692；左右留 14pt（正文栏从 x≈16 起）。

用法：
    python scripts/gen_en_pages.py en-rm-g3a            # 出 BOOKS 里登记的页范围
    python scripts/gen_en_pages.py en-rm-g3a 4 5        # 只出教材第 4–5 页
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
SEC = ROOT / "data/sections"
OUT = ROOT / "output/web"

# 一册一条：pdf / 印刷页偏移 / 裁切窗(pt) / 默认页范围（印刷页，含两端）
BOOKS = {
    "en-rm-g3a": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_三年级上册.pdf",
        "off": 5,                     # 印刷页 = PDF 页 − off
        "box": (14, 2, 508, 692),     # 去掉页脚页码与水印
        "pages": (2, 81),             # 全册正文：p2 单元扉页 → p81 Revision 2 末页（p82–86 歌谣附页、p87+ 词表不出图）
        "dpi_scale": 2.0,
    },
    "en-rm-g3b": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_三年级下册.pdf",
        "off": 5,                     # 与三上同版式：pdf7 = 第 2 页
        "box": (14, 2, 508, 692),
        "pages": (2, 81),             # 全册正文：p2 单元扉页 → p81 Revision 2 末页（p82+ 歌谣/词表不出图）
        "dpi_scale": 2.0,
    },
    "en-rm-g4a": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_四年级上册.pdf",
        "off": 5,                     # 与三上/三下同版式：pdf7 = 第 2 页
        "box": (14, 2, 508, 692),     # 页脚水印实测 y 699–733，同一切法
        "pages": (2, 81),             # p2 单元扉页 → p81 Revision 2 末页（p82+ 歌谣/词表不出图）
        "dpi_scale": 2.0,
    },
    "en-rm-g4b": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_四年级下册.pdf",
        "off": 5,                     # 与三上/三下/四上同版式：pdf7 = 第 2 页
        "box": (14, 2, 508, 692),     # 全册无水印（实测无「仅供个人学习使用」文本块），切窗只去页脚页码
        "pages": (2, 81),             # p2 单元扉页 → p81 Revision 2 末页（p82+ 歌谣附页不出图）
        "dpi_scale": 2.0,
    },
    "en-rm-g5a": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_五年级上册.pdf",
        "off": 5,                     # 与前四册同版式：pdf7 = 第 2 页
        "box": (14, 2, 508, 692),     # 页码在 y 699–716、水印在 y 715–733，正文底到 ~689，收到 692 正好
        "pages": (2, 81),             # p2 单元扉页 → p81 Revision 2 末页（p82+ 三个附录不出图）
        "dpi_scale": 2.0,
    },
    "en-rm-g6a": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_六年级上册.pdf",
        "off": 5,                     # 与五上同版式：pdf7 = 第 2 页
        # 这册不能沿用 692：第 44 页 autumn / winter 两个词排到 y≈700.7，收到 692 会把 winter 切掉；
        # 收到 702 既完整保住那两行，也仍在水印（y 715–733）与页码字形（699.4 起，实际墨迹更低）之上，
        # 实测 p44 底部既无页码残影也无裁字。
        "box": (14, 2, 508, 702),
        "pages": (2, 81),             # p2 单元扉页 → p81 Revision 2 末页（p82+ 四个附录不出图）
        "dpi_scale": 2.0,
    },
    # 五下 / 六下是 PEP 2014 旧版（不是精通 2024–25 修订），版式不同：单元内是 Part A/B/C，
    # 没有 Lesson / Questions / Fun time；页码也比精通低一截（页码块 y 677–697，正文最底 689.8，
    # 二者同一行，所以这册无论如何都切不掉页码），故裁窗下沿取 706（页码墨迹止于 696.7、
    # 水印块从 715 起，上下各留 9pt），页码保留在图内。
    "en-rm-g5b": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_五年级下册.pdf",
        "off": 5,                     # pdf7 = 第 2 页（与精通同偏移，但页内版式不同）
        "box": (14, 2, 508, 706),
        "pages": (2, 69),             # p2 单元扉页 → p69 Recycle 2 末页（p70–80 歌谣/词表/附录不出图）
        "dpi_scale": 2.0,
    },
    # 六下同为 PEP 2014 旧版：页脚位置与五下一模一样（页码块 677.1–696.7、水印 715–733），
    # 实测正文最底是 p19 的 694.4，故裁窗照抄五下的 (14, 2, 508, 706)，页码同样保留在图内。
    "en-rm-g6b": {
        "pdf": "raw_material/elementary-school/english/人教版_义务教育教科书·英语_六年级下册.pdf",
        "off": 5,                     # pdf7 = 第 2 页
        "box": (14, 2, 508, 706),
        "pages": (2, 51),             # p2 单元扉页 → p51 Recycle 故事页；p52+ 歌谣/词表/附录三故事不出图
        "dpi_scale": 2.0,
    },
    # ── 湘少版（湖南少年儿童出版社，2024 年 7 月第 1 版）──────────────────────
    # 版式与人教完全不同：正文页 533×754pt（比人教宽 11pt），印刷页 = PDF 页 − 7，
    # 一单元 5 页装 A–I 九个活动（A+B / C+D / E+F / G / H+I，高年级段改 G+H / I）。
    # 裁窗取 (0, 2, 533, 726)：全幅出血图不留左右白边；页码在 x 483–491、y 703.9–721.4
    # （右下角绿叶形），**正文最底 p49 的 rat 排到 708.5**，比页码顶还低，所以这册和 PEP 一样
    # 切不掉页码 —— 下沿取 726 把页码连同样张一起留在图内，再往下 726–754 只剩零星装饰。
    "en-g3a": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_三年级上册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 65),             # p1 Unit 1 首页 → p65 Assessment III 末页；p66+ 词表/字母/课堂用语等附录不出图
        "dpi_scale": 2.0,
    },
    # 三下与三上同版式（正文页 533×754、页码块 y 703.9–721.4、off 7），实测 89 页里
    # 88 页正文同尺寸、首页是 1080×754 封面，故裁窗沿用 (0, 2, 533, 726)。
    # 正文止页同为 p65（10 单元 p1–p60 + 三个 Review 各 5 页 p16–20 / p36–40 / p61–65），
    # p66–p72 是按单元的词表（Word List），p73 之后是字母表与空白页，都不出图。
    "en-g3b": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_三年级下册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 65),
        "dpi_scale": 2.0,
    },
    # 四上：版式与三上/三下同尺寸（89 页、正文 533×754、文字最底 720.9、off 7），裁窗沿用
    # (0, 2, 533, 726)。单元内部活动字母换成 A–I 九个（A 首页；B+C、D+E、F+G、H+I 各一页），
    # 仍是「一页一节」。正文止页 p67：p1–p60 = 10 单元，p16–20 / p36–40 / p61–65 = 三个 Review，
    # p66–p67 是这册新增的 Let's Read More（Stories from Around the World 两篇短文），
    # p68 起才是按单元的词表与附录，不出图。
    "en-g4a": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_四年级上册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 67),
        "dpi_scale": 2.0,
    },
    # 四下：与四上完全同构（89 页、正文 533×754、off 7、文字最底 720.9 除 p48 的 724.9），
    # 裁窗沿用 (0, 2, 533, 726)：下沿 726 刚好容下 p48 的 724.9，仍切在页码装饰带之内。
    # 正文止页同为 p67：p1–p60 = 10 单元（A 首页 / B+C / D+E / F+G 同页 / H+I），
    # p16–20 / p36–40 / p61–65 = 三个 Review，p66–p67 是 Let's Read More 的两篇
    # （p66 David and the Big, Bad Man、p67 Golden Monkeys），p68 起是词表与附录，不出图。
    "en-g4b": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_四年级下册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 67),
        "dpi_scale": 2.0,
    },
    # 五上：结构与四上/四下同构（89 页、off 7、每单元 5 页），但本册只有 A–H 八个活动（没有 I Let's Have Fun），
    # 且每单元第 5 页栏序是「H 在前、G 在后」，故 5 节切法 = A / B+C / D+E / F / H+G；
    # 文字最底 p1–p67 全是 720.9（p69 起附录才到 721.4，已出图范围外），裁窗沿用 (0, 2, 533, 726)，下沿余量 5.1。
    # 正文止页同为 p67：p1–p60 = 10 单元，p16–20 / p36–40 / p61–65 = 三个 Review，
    # p66–p67 是 Let's Read More 两篇（p66 The Story of Nian、p67 A Big Fire），p68 起是单元词表与附录。
    "en-g5a": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_五年级上册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 67),
        "dpi_scale": 2.0,
    },
    # 五下：**结构与前面五册都不同**——12 个单元（不是 10），每单元 **4 页**（不是 5），
    # 一页一块、栏目改用全名：p1 Let's Listen and Say / p2 Let's Learn + Let's Practise /
    # p3 Let's Read / p4 Let's Write + Let's Have Fun；四个 Review 也各 4 页（p13–16 / p29–32 /
    # p45–48 / p61–64），p65–p66 是 Let's Read More 两篇，正文止 p66，p67 起是词表与附录（89 页）。
    # 文字最底 724.1（疑为页框线，p1–p82 全页一致），裁窗沿用 (0, 2, 533, 726)，下沿余量 1.9。
    "en-g5b": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_五年级下册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 66),
        "dpi_scale": 2.0,
    },
    # 六上：回到 **10 个单元 × 5 页**（与五上同构），但栏目换了三个名字——
    # p1 `A Look, Listen and Say`（不是 Let's Listen and Say）、p2 `B Listen and Learn` + `C Let's Practise`、
    # p3 `D Let's Read`、p4 `E Let's Write` + `F Let's Learn to Learn`、p5 `G Let's Chant` + `H Read and Think`；
    # 三个 Review 各 **5 页**（p16–20 / p36–40 / p61–65），p66–p67 是 Let's Read More 两篇，
    # 正文止 p67，p68 起是单元词表 + 附录（89 页）。文字最底 720.9/721.4，裁窗 (0, 2, 533, 726)，余 5.1。
    "en-g6a": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_六年级上册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 726),
        "pages": (1, 67),
        "dpi_scale": 2.0,
    },
    # 六下：结构回到「一单元 4 页」（与五下同类，但只有 **9 个单元**）：p1 `Let's Listen and Say` /
    # p2 `Let's Learn` + `Let's Practise` / p3 `Let's Read` / p4 `Let's Write` + `Let's Have Fun`；
    # 三个 Review 也各 4 页（p13–16 / p29–32 / p45–48），p49–p56 是 Let's Read More 的**四个故事、每个两页**
    # （p49–50 The Flute Player、p51–52 I Want to Be a Spaceman!、p53–54 Write It on a Stone、
    # p55–56 I'll Miss You!），正文止 p56；p57–p69 是练习附录、p70 起是词表，都不出图（89 页）。
    # **正文最底 734.1**（p1–p69 全同，p70 起附录才 726.0）——这一册比前七册低 13pt，
    # 726 会切掉正文下沿，裁窗必须放到 (0, 2, 533, 742)，下沿余 7.9、仍切在页脚装饰带之内。
    "en-g6b": {
        "pdf": "raw_material/elementary-school/english/湘少版_义务教育教科书·英语_六年级下册.pdf",
        "off": 7,                     # pdf8 = 第 1 页
        "box": (0, 2, 533, 742),
        "pages": (1, 56),
        "dpi_scale": 2.0,
    },
}


def render(book_id: str, first: int | None = None, last: int | None = None) -> None:
    cfg = BOOKS[book_id]
    doc = pymupdf.open(ROOT / cfg["pdf"])
    a, b = cfg["pages"]
    if first is not None:
        a, b = first, (last if last is not None else first)
    out_dir = OUT / "prim" / "en" / book_id / "img" / book_id
    out_dir.mkdir(parents=True, exist_ok=True)

    m = pymupdf.Matrix(cfg["dpi_scale"], cfg["dpi_scale"])
    clip = pymupdf.Rect(*cfg["box"])
    made = []
    for p in range(a, b + 1):
        idx = p + cfg["off"] - 1        # 印刷页 → PDF 索引（0-based）
        if not (0 <= idx < doc.page_count):
            print(f"  跳过 p{p}：PDF 只有 {doc.page_count} 页")
            continue
        pix = doc[idx].get_pixmap(matrix=m, clip=clip)
        dst = out_dir / f"p{p:03d}.png"
        pix.save(dst)
        made.append({"page": p, "pdf": idx + 1, "file": dst.name,
                     "w": pix.width, "h": pix.height})
    rec = {"book_id": book_id, "box": list(cfg["box"]), "off": cfg["off"],
           "scale": cfg["dpi_scale"], "pages": made}
    der = ROOT / "data" / "derived" / "en" / book_id
    der.mkdir(parents=True, exist_ok=True)
    (der / "page_crops.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    kb = sum((out_dir / x["file"]).stat().st_size for x in made) / 1024
    print(f"{book_id}: {len(made)} 张页图（p{a}–p{b}）→ {out_dir.relative_to(ROOT)}  "
          f"{made[0]['w']}×{made[0]['h']}  {kb:.0f} KB")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    bid = args[0]
    if len(args) >= 2:
        render(bid, int(args[1]), int(args[2]) if len(args) > 2 else None)
    else:
        render(bid)
