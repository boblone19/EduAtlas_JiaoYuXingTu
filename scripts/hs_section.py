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
        # 「习题」下的三档小标题还等着落哪一档（见 feed 里的说明）
        self.edge = []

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
            # 「习题 x.y」是蓝丝带上的 26pt 标题，走的是这条分支（不是 classify），
            # 三档小标题的桩要在这里就挂上，等 extract 按位置落词。
            if plain.startswith("习题"):
                self.edge = ["复习巩固", "综合运用", "拓广探索"]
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
        if kind == "exercise":
            # 「习题 x.y」下面按三档分块；「练习」没有分档，清空
            self.edge = ["复习巩固", "综合运用", "拓广探索"] if plain.startswith("习题") else []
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
                    # 教材把「性质1」「定理1」这类逐条排的结论各自起段，上一行常以「；」收尾，
                    # 按「没收句就续行」会七条并成一段。行首带条号的一律另起。
                    and not re.match(r"^(?:性质|定理|推论|定义|公式)\s*\d", plain)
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


def _fig_bounds(page, box, sub=False):
    """图可裁的上下边界：本页横向与图区重叠的字符里，取上方最近字符的下沿、
    下方最近字符的上沿。图内的标签落在 box 之内，不参与。

    例外（只有 sub=True，即这张图是由并排两块合并来的时候）：紧贴图下沿（12pt 内）、
    落在图宽之内、宽 <40pt 的小字算图的一部分——教材并排的两张小图下面标「（1）」「（2）」，
    只按「下方最近字符上沿」裁会把这两行切掉，图上就剩两个没标号的框。
    普通单图不这么放，因为图下紧贴的往往是正文公式的残片（1.3 p23 那张就带进来过一个「∩」）。
    图号（「图 1.3-1」）两种情况下都不算：它由 _cap_line 单独认。
    """
    top, bot = box.y0 - 6, box.y1 + 6
    for sp in page.get_texttrace():
        font = sp["font"]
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
                if (sub and sp["size"] < 22 and r[1] - box.y1 < 12
                        and box.x0 - 4 <= r[0] and r[2] <= box.x1 + 4
                        and r[2] - r[0] < 40
                        and norm(decode_char(font, c[0], c[1])) != "图"):
                    bot = max(bot, r[3] + 2)
    return min(top, box.y0), max(bot, box.y1)


def _merge_figs(figs):
    """同一行上并排放着的两块矢量簇，是教材里一张图的两个小图（例如 1.3 练习第 3 题那张
    「（1）（2）」并排的 Venn 图）。中间只留几 pt 到几十 pt 的缝，缝里没有字。合并成一块，
    中间那道空白和两个小图下面的（1）（2）标注才能一起裁进去；不合并就是两张各缺一半的图。

    判据只要三条：上下沿对齐（4pt 内）、x 上首尾相接且缝 < 40pt。并排但各带图号的图，
    缝通常更宽（要留两行图号的位置），真遇到再收紧。

    返回 (图列表, 合并出来的那些图)。合并出来的图要额外把图下的「（1）」「（2）」
    当自身的一部分裁进去，普通单图不能这么干（图下紧贴的往往是正文残片）。
    """
    out, subs = [], []
    for f in figs:
        prev = out[-1] if out else None
        hit, as_sub = False, False
        if prev is not None:
            if (abs(prev.y0 - f.y0) < 4 and abs(prev.y1 - f.y1) < 4
                    and 0 <= f.x0 - prev.x1 < 40):
                hit, as_sub = True, True          # 左右并排（含各自的（1）（2）标号）
            elif (prev.height < 60 and f.height < 60
                  and abs(prev.x0 - f.x0) < 4 and abs(prev.x1 - f.x1) < 4
                  and 0 <= f.y0 - prev.y1 < 40):
                hit = True                        # 上下叠放的两条数轴（图 2.1-5 那种对比图）
        if hit:
            out[-1] = _union(prev, f)
            subs[-1] = subs[-1] or as_sub
        else:
            out.append(f)
            subs.append(False)
    return out, subs


def _union(a, b):
    """显式并集。Rect 的 `|` 只要有一方零面积就原样返回，不能用来合并图簇。"""
    return fitz.Rect(min(a.x0, b.x0), min(a.y0, b.y0),
                     max(a.x1, b.x1), max(a.y1, b.y1))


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
    # 以「图」字定位图注行：图区上沿附近常有一条刻度负号（15.9pt），
    # 按「最靠上的小字」取会把图注读成「-」。
    cand = [c for c in cs if c[2] == "图"]
    if not cand:
        return None, None
    y0 = min(c[0] for c in cand)
    row = sorted((c for c in cs if abs(c[0] - y0) < 6), key=lambda c: c[1])
    txt = unicodedata.normalize("NFKC", "".join(c[2] for c in row)).strip()
    if "图" not in txt or len(txt) < 3:
        return None, None
    txt = re.sub(r"^图\s*", "图 ", txt)     # 教材是「图 1.3-1」，字与号之间留一个空隙
    bbox = [round(min(c[3][0] for c in row) - 2, 1), round(min(c[3][1] for c in row) - 2, 1),
            round(max(c[3][2] for c in row) + 2, 1), round(max(c[3][3] for c in row) + 2, 1)]
    return txt, bbox


def _fig_masks(page, box, pad=6.0, sub=False):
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
            # 紧贴图下沿的小字是图的一部分（并排子图下的「（1）」「（2）」），别涂白
            if (sub and box.y1 <= r[1] < box.y1 + 12 and sp["size"] < 22
                    and box.x0 - 4 <= r[0] and r[2] <= box.x1 + 4
                    and r[2] - r[0] < 40
                    and norm(decode_char(sp["font"], c[0], c[1])) != "图"):
                continue
            out.append([round(r[0], 1), round(r[1], 1), round(r[2], 1), round(r[3], 1)])
    return out


def _practice_bands(page):
    """「练习」栏目那条蓝底渐层标签。

    教材的「练习」不是文字标题，是一块深蓝到浅蓝的渐层色块（3–5 个小矩形首尾相接，同高
    约 17pt），右边接一串虚线。色块里的「练习」两字是 14pt 白字，字体 FZLTHJW 的 ToUnicode
    是空的，读出来是乱码，所以文字层拿不到——按色块认位置，栏目标题按教材原文写「练习」。

    判据三条一起卡，避免把插图里的渐层填充块认成标题：块数 ≥3、同一 y、x 首尾相接、
    整条从版心左界（x0 < 110）起、总宽 150–280。返回 [(x0, y0, x1, y1)]。
    """
    cols = []
    for dr in page.get_drawings():
        f = dr.get("fill")
        r = dr["rect"]
        if not f or not (15 <= r.height <= 19) or r.width < 25:
            continue
        if not (f[0] + 0.02 < f[1] < f[2] and f[2] > 0.6):    # 蓝系：r < g < b
            continue
        cols.append(r)
    cols.sort(key=lambda r: (round(r.y0), r.x0))
    out = []
    i = 0
    while i < len(cols):
        group = [cols[i]]
        for r in cols[i + 1:]:
            a = group[-1]
            if abs(r.y0 - a.y0) > 1.5:
                break
            if r.x0 - a.x1 > 2 or r.x0 < a.x0:      # 必须首尾相接、向右推进
                break
            group.append(r)
        if len(group) >= 3:
            x0 = min(r.x0 for r in group)
            x1 = max(r.x1 for r in group)
            y0 = min(r.y0 for r in group)
            y1 = max(r.y1 for r in group)
            if x0 < 110 and 150 <= x1 - x0 <= 280:
                out.append((round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))
        i += len(group)
    return out


def _figure_block(page, box, page_no, mask=(), sub=False):
    top, bot = _fig_bounds(page, box, sub)
    b = {"kind": "figure", "page": page_no, "y": round(box.y0, 1),
         "bbox": [round(box.x0, 1), round(box.y0, 1), round(box.x1, 1), round(box.y1, 1)],
         "top": round(top, 1), "bot": round(bot, 1), "mask": list(mask)}
    if sub:
        b["sub"] = True       # 由并排两小块合并来的图：图下的（1）（2）已在裁图里
    capt, cap = _cap_line(page, box)
    if cap:
        b["cap"] = cap
        b["capt"] = capt
        b["bot"] = min(b["bot"], cap[1] - 0.5)     # 图号别裁进图里，它单独成行
    return b


def _push_fig(blocks, page, box, page_no, sub=False):
    """收一张图；图下若有认得出的图号（_cap_line），紧跟着放一块 figcap。"""
    fb = _figure_block(page, box, page_no, _fig_masks(page, box, sub=sub), sub)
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
        boxes = page_boxes(page)
        figs, subs = _merge_figs(page_figures(page, boxes, side_boxes(page)))
        # 图注带：每张图正下方那一窄条。page_lines 用它区分「图注」和「正文里的图号引用」。
        zones = [(f.x0 - 10, f.y1 - 6, f.x1 + 10, f.y1 + 45) for f in figs]
        body, side = page_lines(page, None, zones)
        # 习题里的三档小标题（复习巩固／综合运用／拓广探索）用方正黑体 FZHTJW 12pt 排，
        # 这套字的 ToUnicode 是坏的：PyMuPDF 取出来是「ܭ˸ ڍ」，decode_char 认不出就整行丢，
        # 页面上的三档全靠这几行，丢了习题就成了一大片没有分档的题。
        # 字取不回来，但字**框**还在，所以按基线位置给它们插桩；词按人教 A 版「习题」
        # 的固定体例（复习巩固→综合运用→拓广探索）顺序落，不猜字形。
        edges = sorted(sp["chars"][0][2][1] for sp in page.get_texttrace()
                       if sp["font"].startswith("FZHTJW") and 11 <= sp["size"] <= 13.5
                       and len(sp["chars"]) == 4)
        tables = page_tables(page)
        pbands = _practice_bands(page)
        feeder.left = None        # 左边界是页内量；prev 留着，跨页续句还要靠它
        # 先把本页正文的最左 x0 量出来当边界：跨页第一行常常是新段首行（缩进 2em），
        # 若等它自己充当边界，缩进就恒为 0，这一页的第一段会被并进上一页最后一段。
        _xs = [l.x0 for l in body if l.size >= 18 and l.x0]
        feeder.left = min(_xs) if _xs else None
        tbl = None
        cur = None
        fi = 0
        prev_bot = 0.0
        prev_y = 0.0
        pend = []                 # 挂起等落位的右栏绕排图，见循环里的说明
        for ln in body:
            # 挂起的绕排图：等正文走到它「所属那一块」的收尾再落位。
            # 收尾有两条：① 这一行已经在图的下沿之下（块走完了）；② 这一行是新块的开头
            # （例题、题号、练习/习题标题、小节标题）——上一块到此结束。
            if pend:
                f0 = pend[0][0]
                nb = classify(ln.plain)
                if ln.y > f0.y1 + 4 or (ln.y > f0.y0 + 4 and
                                        (nb in ("example", "item", "exercise") or ln.size >= 26)):
                    for f0, sb in pend:
                        _push_fig(blocks, page, f0, pno + 1, sb)
                    pend.clear()
                    feeder.prev = None
            # 图在正文流里的位置：它的下沿越过这一行，就先把图放进来（图在教材里占一段版面）。
            # 这一步要排在小标题、表格、练习标签之前：p60 页首那张流程图（图 2.3-5）压着
            # 「练习」二字，先判标题就会把图甩到标题下面去。
            while fi < len(figs) and figs[fi].y1 <= ln.y - 1:
                # 框里印着的图（2.1 探究框内的会标）要放进框的 inner，不能甩到框外
                f0 = figs[fi]
                # 右栏绕排图：图挤在版心右侧，且上沿落在上一行的高度范围里——这说明它和
                # 上一行是并排的，不是上下排。按「下沿越过哪一行」插会正好插进题干中间
                # （p47 练习第 1（3）题那张绿地仓库图、p59 例 1／例 2 的抛物线图都是这样），
                # 先挂起，等这一块收尾再落位（见上面的 pend 冲刷）。
                # 上界不能只写「比上一行行底高」：p58 页首那张图 2.3-1（y0=61）比它下面的
                # 表格标题（y≈230）高得多，也会被当成绕排挂到整页末尾去。
                if cur is None and f0.x0 > 360 and prev_y - 26 <= f0.y0 <= prev_bot:
                    pend.append((f0, subs[fi]))
                    fi += 1
                    continue
                tgt = blocks
                if cur is not None and any(t == cur["tag"] and y0 - 4 <= f0.y0 and f0.y1 <= y1 + 4
                                           for t, y0, y1 in boxes):
                    tgt = cur["inner"]
                _push_fig(tgt, page, f0, pno + 1, subs[fi])
                fi += 1
            # 三档小标题的桩：越过它的第一行出现时先把它插进去（同「练习」标签的落位法）
            while edges and edges[0] <= ln.y - 1:
                ey = edges.pop(0)
                if feeder.edge:
                    blocks.append({"kind": "h3", "text": feeder.edge.pop(0),
                                   "page": pno + 1, "y": round(ey, 1)})
                    feeder.prev = None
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
            # 「练习」标签排在它下面那批题的上方，按 y 落位，越过它的第一行时先输出标题
            while pbands and pbands[0][1] <= ln.y - 1:
                _, by0, _, _ = pbands.pop(0)
                blocks.append({"kind": "h2", "text": "练习", "tag": "practice",
                               "page": pno + 1, "y": round(by0, 1)})
                feeder.prev = None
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
            prev_y = ln.y

        while fi < len(figs):          # 页尾剩余的图
            _push_fig(blocks, page, figs[fi], pno + 1, subs[fi])
            fi += 1

        for f0, sb in pend:            # 页尾还没等到块边界的绕排图，落在本页末尾
            _push_fig(blocks, page, f0, pno + 1, sb)
        pend.clear()

        for _, by0, _, _ in pbands:    # 页尾剩余的「练习」标签（标签下没有正文时就落在页末）
            blocks.append({"kind": "h2", "text": "练习", "tag": "practice",
                           "page": pno + 1, "y": round(by0, 1)})

        while edges:                   # 页尾剩余的三档标题桩
            ey = edges.pop(0)
            if feeder.edge:
                blocks.append({"kind": "h3", "text": feeder.edge.pop(0),
                               "page": pno + 1, "y": round(ey, 1)})
                feeder.prev = None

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

    blocks = _drop_sub_labels(blocks)
    return {"pdf": pdf.rsplit("\\", 1)[-1], "pages": [a, b], "blocks": blocks}


def _drop_sub_labels(blocks):
    """并排子图合并成一张之后，图下那行「（1）（2）」不要了。

    这两个标号已经裁进图里（_fig_bounds 的 sub 例外就是为它开的），抽正文时它又作为一行
    短文字跟上来，页面上就成了同一句话出现两次。只认紧贴图下沿、整行只有标号的那种，
    后面「（第3题）」这种真正文不动。
    """
    out = []
    for b in blocks:
        prev = out[-1] if out else None
        t = (b.get("text") or "").strip()
        if (prev is not None and prev.get("kind") == "figure" and prev.get("sub")
                and b.get("kind") in ("item", "para")
                and re.fullmatch(r"(?:[（(]\d+[）)])+", t)
                and b.get("page") == prev.get("page")
                and b.get("y", 0) - prev.get("bot", 0) < 30):
            continue
        out.append(b)
    return out


if __name__ == "__main__":
    res = extract(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    print(json.dumps(res, ensure_ascii=False, indent=1))
