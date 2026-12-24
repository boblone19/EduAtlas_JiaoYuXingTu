# -*- coding: utf-8 -*-
"""按「节」抽取高中数学：一行一行判块类型，输出可直接喂给页面的 JSON。

块类型
    h1   节标题（字号 ≥ 34）
    h2   小标题 / 习题名（字号 26–34）
    para 正文段
    box  栏目框（观察 / 思考 / 探究），inner 里是框内的小块，结构与 blocks 相同
    example  以「例N」开头
    solution 以「解:」「证明:」开头
    exercise 以「练习N.N」「习题N.N」开头
    item 以「1.」「(1)」开头的分项
    note 侧注（白框旁注）

栏目框怎么认
    教材把这些框画成**整宽彩底矩形**（宽 470、高 55–330），标签靠配色区分：
    蓝 (0.83,0.89,0.96) = 观察、黄 (0.94,0.88,0.79) = 思考、青 (0.84,0.89,0.88) = 探究。
    实测 1.1–1.5 共 12 个框，配色与标签一一对应，没有例外；标签字本身是 GBK 子集字体、
    gid 无算术关系，所以不走识字，走配色。

段落合并
    上一块是 para 且结尾不是句末标点 → 直接接上（教材换行不断句）；
    行首比上一行缩进 ≥ 14pt 视为首行缩进，另起一段。
"""

from __future__ import annotations

import json
import re
import sys

import pymupdf as fitz

from hs_text import page_lines

END_PUNCT = ("。", ".", "?", "!", "）", ")", "」", "”", "．")
NOISE = ("仅供个人学习使用", "未经授权")

# 栏目框配色 → 标签
BOX_TAG = {
    (0.83, 0.89, 0.96): "观察",
    (0.94, 0.88, 0.79): "思考",
    (0.84, 0.89, 0.88): "探究",
}


def page_boxes(page) -> list[tuple[str, float, float]]:
    out = []
    for dr in page.get_drawings():
        f = dr.get("fill")
        r = dr["rect"]
        if not f or len(f) < 3:
            continue
        if r.width <= 400 or not (55 < r.height < 330):
            continue
        tag = BOX_TAG.get(tuple(round(v, 2) for v in f))
        if tag:
            out.append((tag, r.y0, r.y1))
    return out


def is_noise(t: str) -> bool:
    t = t.strip()
    if not t:
        return True
    if any(n in t for n in NOISE):
        return True
    if re.search(r"第[一二三四五六七八九十]+章", t) and len(t) < 40:
        return True
    if re.fullmatch(r"图\s*\d+(\.\d+)*[-－]\d+", t):      # 图注单独成行时剔除
        return True
    if re.fullmatch(r"\d{1,3}", t):
        return True
    if re.fullmatch(r"[\W_]{1,4}", t):
        return True
    return False


SHORT_TITLE_BAD = re.compile(r"[，。、；：？！（）()\[\]{}.,;:?!=<>“”\"'…—\-]")


def classify(t: str) -> str:
    t = t.lstrip()
    if re.match(r"^例\s*\d+", t):
        return "example"
    if re.match(r"^(解|证明|证)\s*[:：]", t):
        return "solution"
    if re.match(r"^(练习|习题)\s*[\d.]+", t):
        return "exercise"
    if re.match(r"^\d+\s*[.、]\s*", t):
        return "item"
    if re.match(r"^\(\d+\)", t):
        return "item"
    return "para"


class Feeder:
    """把行灌进某个块列表，负责分类与段落合并。prev 跟着走，跨行连续。"""

    def __init__(self):
        self.prev = None
        self.last_y = None
        self.last_page = None

    def feed(self, ln, out, page_no):
        plain = ln.plain.strip()
        prev_y, prev_page = self.last_y, self.last_page
        if ln.size >= 20:                 # 编号碎片是 14pt 小字，不参与行距参照
            self.last_y, self.last_page = ln.y, page_no
        gap = (ln.y - prev_y) if (prev_y is not None and prev_page == page_no) else 0.0
        if is_noise(plain):
            return
        if ln.size >= 34:
            out.append({"kind": "h1", "text": re.sub(r"^[\d.\s]+", "", plain).strip() or plain,
                        "page": page_no})
            self.prev = None
            return
        if ln.size >= 26:
            # 小节标题的文字层常落在 FzBookMaker 标题字（gid 无算术关系、ToUnicode 假映射），
            # 只能拿到编号。这里同时记下 bbox，页面渲染时按 bbox 裁成小图补上标题词。
            out.append({"kind": "h2", "text": plain, "page": page_no,
                        "bbox": [round(ln.x0, 1), round(ln.y - ln.size, 1),
                                 round(ln.x1 + 150, 1), round(ln.y + ln.size * 0.35, 1)],
                        "size": round(ln.size, 1)})
            self.prev = None
            return
        # 只有标题词、没有编号的小节标题（如「并集」「交集」「补集」）：教材用 23.5 黑体、
        # 独占一行、不带标点，而且上方留白比正文行距明显大。三条一起卡，才不误伤正文短行。
        if (ln.size >= 23 and len(plain) <= 6 and not SHORT_TITLE_BAD.search(plain)
                and gap > ln.size * 1.35
                and not plain[0].isdigit() and not plain.startswith(("(", "（"))):
            out.append({"kind": "h2", "text": plain, "page": page_no,
                        "bbox": [round(ln.x0, 1), round(ln.y - ln.size, 1),
                                 round(ln.x1 + 30, 1), round(ln.y + ln.size * 0.35, 1)],
                        "size": round(ln.size, 1), "plain_title": True})
            self.prev = None
            return

        kind = classify(plain)
        indented = self.prev is not None and ln.x0 - self.prev.get("x0", ln.x0) >= 14
        can_join = (kind == "para" and self.prev and self.prev["kind"] in ("para", "item")
                    and len(self.prev["text"]) > 8          # 短标题不接续下一行
                    and not indented
                    and (not self.prev["text"].endswith(END_PUNCT)
                         or self.prev["text"].endswith((",", "，", "、", ":"))))
        if can_join:
            self.prev["text"] += ln.text
            return

        self.prev = {"kind": kind, "text": ln.text, "x0": round(ln.x0, 1), "page": page_no}
        out.append(self.prev)


def extract(pdf: str, a: int, b: int) -> dict:
    doc = fitz.open(pdf)
    blocks: list[dict] = []
    notes: list[dict] = []
    feeder = Feeder()

    for pno in range(a - 1, b):
        page = doc[pno]
        body, side = page_lines(page)
        boxes = page_boxes(page)
        cur = None
        for ln in body:
            tag = None
            for t, y0, y1 in boxes:
                if y0 - 3 <= ln.y <= y1 + 3:
                    tag = t
                    break
            if tag:
                if cur is None or cur["tag"] != tag:
                    cur = {"kind": "box", "tag": tag, "page": pno + 1, "inner": []}
                    blocks.append(cur)
                    feeder.prev = None        # 框内另起段落节奏
                feeder.feed(ln, cur["inner"], pno + 1)
            else:
                cur = None
                feeder.feed(ln, blocks, pno + 1)

        for ln in side:
            t = ln.plain.strip()
            if is_noise(t):
                continue
            notes.append({"kind": "note", "text": t.strip("　 "), "page": pno + 1})

    # 侧注按页合并成条，插回它所在页第一块之后
    merged: list[dict] = []
    for n in notes:
        if merged and merged[-1]["page"] == n["page"]:
            merged[-1]["text"] += n["text"]
        else:
            merged.append(dict(n))
    for n in merged:
        idx = next((i + 1 for i, x in enumerate(blocks) if x["page"] >= n["page"]), len(blocks))
        blocks.insert(idx, n)

    return {"pdf": pdf.rsplit("\\", 1)[-1], "pages": [a, b], "blocks": blocks}


if __name__ == "__main__":
    res = extract(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    print(json.dumps(res, ensure_ascii=False, indent=1))
