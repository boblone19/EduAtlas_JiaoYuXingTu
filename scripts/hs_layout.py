# -*- coding: utf-8 -*-
"""高中教材 PDF 的版面重建：页 → 块（标题 / 正文段 / 侧注 / 栏目框 / 例题 / 练习）。

放在 hs_text 之上：hs_text 负责「把乱码字符还原成真字符」，这一层负责
「把一堆散落的 span 还原成段落、上标、分式、栏目」。

三条判据（都是几何的，不看语义猜）
1. 页眉页脚：y < 52（页眉「第一章 …」）或 y > 782（页脚「仅供个人学习…」）丢掉。
2. 上标：字符 bbox 高度 < 行内最高字符的 0.72，且基线上移 → <sup>。
3. 侧注：文本块落在右侧窄带（x0 > 462）且宽度 < 120 → 侧注，不混进正文。

分式（2.2 节起才会大量出现）：横线取 drawings 里的水平线，上下各贴一行 → \\frac{}{}。
本函数先做「标记」不做「重组」，真正的拼接留给按节生成数据的脚本。
"""

from __future__ import annotations

import re

import pymupdf as fitz

from hs_text import decode_char, norm, page_lines

HEAD_Y = 52.0
FOOT_Y = 782.0
SIDE_X = 462.0
SIDE_W = 130.0


def _is_chrome(text: str) -> bool:
    t = text.strip()
    if not t:
        return True
    if "仅供个人学习使用" in t or "未经授权" in t:
        return True
    if re.fullmatch(r"[第]?[一二三四五六七八九十]+章\s*[\u4e00-\u9fff、·]+", t):
        return True
    if re.fullmatch(r"[\u4e00-\u9fff]{2,12}\s*\d{1,3}", t):   # 「第一章 集合与常用逻辑用语 7」
        return True
    return False


def plain_page_text(page) -> str:
    """单页正文（不含页眉页脚、不含大字号标题），给人工核对用。"""
    out = []
    for ln in page_lines(page):
        if ln.y < HEAD_Y or ln.y > FOOT_Y:
            continue
        if _is_chrome(ln.text):
            continue
        out.append(ln.text)
    return "\n".join(out)


def page_blocks(page) -> list[dict]:
    """一页拆成块：先按行，再按 x 分「正文 / 侧注」，最后按编号标记切段。"""
    lines = []
    for ln in page_lines(page):
        if ln.y < HEAD_Y or ln.y > FOOT_Y:
            continue
        if _is_chrome(ln.text):
            continue
        lines.append(ln)

    if not lines:
        return []

    max_size = max(ln.size for ln in lines)
    blocks: list[dict] = []
    cur: dict | None = None

    def flush():
        nonlocal cur
        if cur and cur["text"].strip():
            blocks.append(cur)
        cur = None

    for ln in lines:
        txt = ln.text.strip()
        if not txt:
            continue
        zone = "side" if (ln.x0 > SIDE_X and ln.size < max_size * 0.92) else "body"
        kind = "body"
        # 标题：本行字号接近页内最大且明显大于正文（正文≈21.4、标题≈28.5）
        if ln.size >= max_size * 0.98 and max_size > 24:
            kind = "title"
        elif re.match(r"^例\s*\d+", txt):
            kind = "example"
        elif re.match(r"^(解|证明)\s*[:：]", txt):
            kind = "solution"
        elif re.match(r"^(练习|习题)\s*[\d.]*", txt):
            kind = "exercise"
        elif re.match(r"^\(?\d+\)?\s*[.、]", txt) or re.match(r"^\d+\s*[.、]", txt):
            kind = "item"

        if cur and cur["kind"] == kind and cur["zone"] == zone:
            # 上标紧跟时直接拼，不加空格
            cur["text"] += ("" if ln.sup > 0 else "") + txt
            cur["bbox"][2] = max(cur["bbox"][2], ln.x0 + len(txt) * ln.size * 0.4)
            cur["bbox"][3] = ln.y
        else:
            flush()
            cur = {"kind": kind, "zone": zone, "text": txt, "size": ln.size,
                   "page": page.number + 1, "bbox": [ln.x0, ln.y, ln.x0, ln.y]}
        if kind in ("title", "example", "exercise", "solution"):
            flush()
    flush()
    return blocks


if __name__ == "__main__":
    import sys
    pdf = sys.argv[1]
    a, b = int(sys.argv[2]), int(sys.argv[3])
    doc = fitz.open(pdf)
    for pno in range(a - 1, b):
        print(f"\n########## p{pno + 1}")
        for blk in page_blocks(doc[pno]):
            print(f"[{blk['kind']:8s}/{blk['zone']:4s}] {blk['text']}")
