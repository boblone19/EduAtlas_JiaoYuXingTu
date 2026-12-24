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
import unicodedata

import pymupdf as fitz

from hs_text import (decode_char, norm, page_figures, page_lines, page_tables,
                     side_boxes)

END_PUNCT = ("。", ".", "?", "!", "）", ")", "」", "”", "．", "？", "！")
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
        # 栏目框的底色块有两种：单行框窄一点（宽 ~470、高 35 上下），多行框高得多。
        # 原来卡「宽 ≤400 且高 >55」，把 1.2 的单行「思考」框（470×38）整块滤掉了。
        same_color_tag = BOX_TAG.get(tuple(round(v, 2) for v in f))
        if not same_color_tag:
            continue
        spans_page = r.x0 < 90 and r.x1 > 495      # 贴着版心左右边，是横贯整栏的框
        if not (r.width <= 400 or spans_page):
            continue
        if not (30 < r.height < 340):
            continue
        out.append((same_color_tag, r.y0, r.y1))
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
    if re.match(r"^[(（]\d+[)）]", t):
        return "item"
    return "para"


class Feeder:
    """把行灌进某个块列表，负责分类与段落合并。prev 跟着走，跨行连续。"""

    def __init__(self):
        self.prev = None
        self.last_y = None
        self.last_page = None
        # 正文左边界：每页/每个栏目框各自从 0 起算。D-346：缩进要跟**左边界**比，
        # 不能跟上一段首行比——相邻两段都缩进 2em 时两者差 0，永远判不出新段。
        self.left = None
        # 当前 prev 属于哪个块列表（正文 / 某个框的 inner）。换了区域就不接续。
        self.owner = None

    def restart(self):
        """换区域（进框 / 出框 / 换页）时断掉段落节奏，left 重新量。"""
        self.prev = None
        self.left = None
        self.owner = None

    def feed(self, ln, out, page_no):
        plain = ln.plain.strip()
        prev_y, prev_page = self.last_y, self.last_page
        if ln.size >= 20:                 # 编号碎片是 14pt 小字，不参与行距参照
            self.last_y, self.last_page = ln.y, page_no
        gap = (ln.y - prev_y) if (prev_y is not None and prev_page == page_no) else 0.0
        if is_noise(plain):
            return
        if ln.size < 8:                   # 教材里藏着的极小装饰字（p21 的「书书书」只有 2.2pt）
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
        prev_txt = self.prev["text"] if self.prev else ""
        # 上一行是否以标点收尾（句末/逗号/冒号/右括号都算）。没有标点结尾 = 句子还没说完，
        # 这一行必然是它的续行。
        prev_punct = bool(prev_txt) and prev_txt[-1] in END_PUNCT + ("，", "、", "：", ":", "；", "”", "）", ")", "】", "」", "…")
        prev_end = prev_txt.endswith(END_PUNCT) and not prev_txt.endswith((",", "，", "、", ":"))
        # 行首「（4）」八成是选项，但上一行还没收句时它只是被折行拆开的续行
        # （「…进行限定；语句」+「（4）在（2）的基础上…」），当成选项会把句子切断。
        if kind == "item" and self.prev and not prev_punct:
            kind = "para"
        # 缩进只在「上一行已经收句」时才算新段的证据。教材把行内公式（p⇒q、∀x∈M）排成
        # 居中独立行，行首缩进比正文新段首行还大；上一行又以「，」「…」收尾时，这一行必然是
        # 同段续行，缩进多少都不该另起一段。
        # D-346：缩进量量的是「离正文左边界多远」，不是「离上一段首行多远」。左边界用
        # 自适应的最小值（续行一定贴左边界，段首缩 2em），换区域时由 restart() 归零。
        if ln.x0:
            self.left = ln.x0 if self.left is None else min(self.left, ln.x0)
        indented = self.left is not None and (ln.x0 - self.left) >= 12
        same_area = self.owner == id(out)
        # 「解：」「例N：」这类块也常被行内公式折行（「…那么」+「A=｛0,…｝．」），一样要接续
        can_join = (kind == "para"
                    and self.prev and same_area and self.prev["kind"] in
                    ("para", "item", "solution", "example", "exercise")
                    and len(prev_txt) > 8                   # 短标题不接续下一行
                    # 上一行已经收句时：缩进算新段证据；选项（item）后面一律开新段，
                    # 否则「（3）…．」会把下面的「分析：」并进选项里。
                    and not (prev_end and (indented or self.prev["kind"] == "item")))
        if can_join:
            self.prev["text"] += ln.text
            return

        self.prev = {"kind": kind, "text": ln.text, "x0": round(ln.x0, 1),
                     "y": round(ln.y, 1), "page": page_no}
        self.owner = id(out)
        out.append(self.prev)


def _fig_bounds(page, box):
    """图可裁的上下边界：本页横向与图区重叠的字符里，取上方最近字符的下沿、
    下方最近字符的上沿。图内的标签落在 box 之内，不参与。"""
    top, bot = box.y0 - 6, box.y1 + 6
    for sp in page.get_texttrace():
        for c in sp["chars"]:
            r = c[3]
            if r[2] < box.x0 - 2 or r[0] > box.x1 + 2:
                continue
            if r[3] <= box.y0 - 1:
                if r[3] + 1 > top:
                    top = r[3] + 1
            elif r[1] >= box.y1 + 1:
                if r[1] - 1 < bot:
                    bot = r[1] - 1
    # 图注（「图 1.2-1 …」）在 1.2 里是**有 bbox 但 unicode 全空**的文本行（字体映射缺失），
    # 不是矢量描边，也不在图的簇里——它由 extract 单独收成 "imgline"，这里不并。
    return min(top, box.y0), max(bot, box.y1)


def _cap_line(page, box):
    """图正下方那行图号（「图 1.3-1」）。它是 14.4pt 小字，page_lines 当噪声丢掉了，
    但字符本身在文本层读得出。按「小字号 + 横着在图宽之内 + 纵向在图下沿 60pt 内 +
    带『图』字」认，取最靠上的一行拼成文字，返回 (文本, bbox)。"""
    cs = []
    for sp in page.get_texttrace():
        if not (11 < sp["size"] < 23):
            continue
        for c in sp["chars"]:
            t = norm(decode_char(sp["font"], c[0], c[1]))
            if not t or not t.strip():
                continue
            r = c[3]
            if not (box.y1 - 3 <= r[1] <= box.y1 + 60):
                continue
            if not (box.x0 - 10 <= (r[0] + r[2]) / 2 <= box.x1 + 10):
                continue
            cs.append((r[1], r[0], t, r))
    if not cs:
        return None, None
    y0 = min(c[0] for c in cs)
    row = sorted((c for c in cs if c[0] - y0 < 6), key=lambda c: c[1])
    txt = unicodedata.normalize("NFKC", "".join(c[2] for c in row)).strip()
    if "图" not in txt or len(txt) < 3:
        return None, None
    txt = re.sub(r"^图\s*", "图 ", txt)     # 教材是「图 1.3-1」，字与号之间留一个空隙
    bbox = [round(min(c[3][0] for c in row) - 2, 1), round(min(c[3][1] for c in row) - 2, 1),
            round(max(c[3][2] for c in row) + 2, 1), round(max(c[3][3] for c in row) + 2, 1)]
    return txt, bbox


def _fig_masks(page, box, pad=6.0):
    """要涂白的字符：贴着图区的「大字号文字」，但**完全落在图区之内**的不涂。

    图内标注（顶点字母、数轴刻度、A∪B 这类）都是 9.9pt 且整个字形框在簇里；
    切进来的邻行正文（24.7pt）、图注（14.4pt）、下方小标题都跨在图的边界上，
    所以用「字号 + 是否完全在图内」两条就能分开，比按行/按框涂稳。
    """
    sizes = sorted(sp["size"] for sp in page.get_texttrace() for _ in sp["chars"])
    med = sizes[len(sizes) // 2] if sizes else 0.0
    out = []
    for sp in page.get_texttrace():
        for c in sp["chars"]:
            r = c[3]
            if r[2] < box.x0 - pad or r[0] > box.x1 + pad:
                continue
            if r[3] < box.y0 - pad or r[1] > box.y1 + pad:
                continue
            # 图自己的标注：字在图的纵向范围内、并且字号明显小于正文（刻度 15.9、顶点 9.9、
            # A∪B 14.4 都在这档；正文 24.7 一律算外来，哪怕它压在图的边界上）
            in_y = box.y0 - 1 <= r[1] <= box.y1
            smallish = med and sp["size"] < med * 0.7
            if in_y and smallish and r[0] >= box.x0 - 14 and r[2] <= box.x1 + 14:
                continue
            out.append([round(r[0], 1), round(r[1], 1), round(r[2], 1), round(r[3], 1)])
    return out


def _figure_block(page, box, page_no, mask=()):
    top, bot = _fig_bounds(page, box)
    b = {"kind": "figure", "page": page_no, "y": round(box.y0, 1),
         "bbox": [round(box.x0, 1), round(box.y0, 1), round(box.x1, 1), round(box.y1, 1)],
         "top": round(top, 1), "bot": round(bot, 1), "mask": list(mask)}
    capt, cap = _cap_line(page, box)
    if cap:
        b["cap"] = cap
        b["capt"] = capt
        b["bot"] = min(b["bot"], cap[1] - 0.5)     # 图号别裁进图里，它单独成行
    return b


def _push_fig(blocks, page, box, page_no):
    """收一张图；图下若有认得出的图号（_cap_bbox），紧跟着放一块 imgline。"""
    fb = _figure_block(page, box, page_no, _fig_masks(page, box))
    blocks.append(fb)
    cap = fb.get("cap")
    if cap:
        blocks.append({"kind": "figcap", "page": page_no, "y": cap[1], "bbox": cap,
                       "text": fb.get("capt") or ""})
        fb["mask"] = [m for m in fb.get("mask", [])
                      if not (m[1] >= cap[1] - 2 and m[3] <= cap[3] + 2)]
    return fb


def extract(pdf: str, a: int, b: int) -> dict:
    doc = fitz.open(pdf)
    blocks: list[dict] = []
    notes: list[dict] = []
    feeder = Feeder()

    for pno in range(a - 1, b):
        page = doc[pno]
        body, side = page_lines(page)
        boxes = page_boxes(page)
        figs = page_figures(page, boxes, side_boxes(page))
        tables = page_tables(page)
        feeder.left = None        # 左边界是页内量；prev 留着，跨页续句还要靠它
        # 先把本页正文的最左 x0 量出来当边界：跨页第一行常常是新段首行（缩进 2em），
        # 若等它自己充当边界，缩进就恒为 0，这一页的第一段会被并进上一页最后一段。
        _xs = [l.x0 for l in body if l.size >= 18 and l.x0]
        feeder.left = min(_xs) if _xs else None
        tbl = None
        cur = None
        fi = 0
        prev_bot = 0.0
        for ln in body:
            # 表格：三线表区块里的文字按行收进去，别再按段落流排（教材是单列表 + 表题）
            hit = next((t for t in tables if t[1] - 2 <= ln.y <= t[3] + 2), None)
            if hit:
                if tbl is None:
                    tbl = {"kind": "table", "page": pno + 1, "y": round(hit[1], 1),
                           "x0": hit[0], "x1": hit[2], "head": [], "rows": []}
                    blocks.append(tbl)
                    feeder.prev = None
                (tbl["head"] if ln.y < hit[4] - 1 else tbl["rows"]).append(ln.text.strip())
                continue
            tbl = None
            # 图在正文流里的位置：它的下沿越过这一行，就先把图放进来（图在教材里占一段版面）
            while fi < len(figs) and figs[fi].y1 <= ln.y - 1:
                _push_fig(blocks, page, figs[fi], pno + 1)
                fi += 1
            # 图号已由 figure 认领的那一行（读不出字），正文这边跳过，别重复收一遍。
            # 注意只跳空行：图号的字形框和邻行正文常常上下压着，按 y 一刀切会把正文整行吃掉。
            if (not ln.plain.strip()
                    and any(b.get("cap") and b["cap"][1] - 4 <= ln.y <= b["cap"][3] + 4
                            for b in blocks if b["kind"] == "figure")):
                continue
            # 「整行字符都在、unicode 全是空白」的行：页面上明明印着字，抽出来却是空串。
            # 这类行是图的编号，收成 imgline 块，渲染时按教材的编号规矩把号重打出来。
            if (not ln.plain.strip() and ln.x1 - ln.x0 > 25 and 12 < ln.size < 24):
                bb = [round(ln.x0 - 2, 1), round(ln.y - ln.size * 0.98, 1),
                      round(ln.x1 + 2, 1), round(ln.y + ln.size * 0.36, 1)]
                blocks.append({"kind": "imgline", "page": pno + 1, "y": round(ln.y, 1),
                               "bbox": bb, "size": round(ln.size, 1)})
                feeder.prev = None
                continue
            tag = None
            for t, y0, y1 in boxes:
                if y0 - 3 <= ln.y <= y1 + 3:
                    tag = t
                    break
            if tag:
                if cur is None or cur["tag"] != tag:
                    cur = {"kind": "box", "tag": tag, "page": pno + 1, "y": round(ln.y, 1),
                           "inner": []}
                    blocks.append(cur)
                    feeder.restart()      # 框内另起段落节奏，左边界也重新量
                feeder.feed(ln, cur["inner"], pno + 1)
            else:
                if cur is not None:
                    feeder.restart()      # 刚从框里回到正文：框内最后的行不属于这段
                cur = None
                feeder.feed(ln, blocks, pno + 1)
            prev_bot = ln.y + ln.size * 1.15

        while fi < len(figs):          # 页尾剩余的图
            _push_fig(blocks, page, figs[fi], pno + 1)
            fi += 1

        sbx = side_boxes(page)
        for ln in side:
            t = ln.plain.strip()
            if is_noise(t):
                continue
            # 同一张旁注框里的行并成一条；不同框（同页两条旁注）分开。框是白底小矩形，
            # 直接按行的 y 落进哪个框来分组，比按行距猜稳。
            bidx = next((i for i, b in enumerate(sbx) if b[1] - 2 <= ln.y <= b[3] + 2), -1)
            if notes and notes[-1]["page"] == pno + 1 and notes[-1]["box"] == bidx:
                notes[-1]["text"] += t.strip("　 ")
            else:
                notes.append({"kind": "note", "text": t.strip("　 "), "page": pno + 1,
                              "y": round(ln.y, 1), "box": bidx})

    # 侧注按 y 落位：教材的旁注贴在它旁边的段落右侧，插到「第一个 y 比它更靠下」的块之前
    # （= 紧跟它所注释的那一段）。
    for n in notes:
        n.pop("box", None)
        idx = len(blocks)
        for i, x in enumerate(blocks):
            if x["page"] < n["page"]:
                continue
            if x["page"] > n["page"]:
                idx = i
                break
            y = x.get("y")
            if y is None or y > n["y"]:
                idx = i
                break
        blocks.insert(idx, n)

    return {"pdf": pdf.rsplit("\\", 1)[-1], "pages": [a, b], "blocks": blocks}


if __name__ == "__main__":
    res = extract(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    print(json.dumps(res, ensure_ascii=False, indent=1))
