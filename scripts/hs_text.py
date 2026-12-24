# -*- coding: utf-8 -*-
"""高中教材 PDF 的文本解码与行重组。

为什么要这一层
    人教社的电子版把数学斜体字母映到 CJK 区：A 读成「犃」、x 读成「狓」、a 读成「犪」，
    全角数字读成「１２」。直接 get_text() 出来是「犃＝｛狓｜狓＜１０｝」，没法用。

怎么解
    这些字符用方正 PKUE1（Identity-H 编码），**glyph id 就等于 ASCII + 1**：
    实测 犃 gid 66（=A）、犅 67（=B）、犪 98（=a）、狓 121（=x），连号且等差。
    所以 E-B* / E-H* 字体里 chr(gid-1) 就是真字符；其余字符按 NFKC 把全角归一半角
    （１→1、＋→+、＝=、｜=|、｛={）。另外 16 个落在私用区的符号按上下文查表（GLYPH）。

行重组
    一行 = 基线相近（±3pt）的 span 按 x 排；每个 span 与「行内主字号、主基线」比，
    字号 < 0.78 倍且基线上移 = 上标、下移 = 下标，输出时包成 <sup>/<sub>，
    这样 x² 不会变成「x2」。plain 版把标记去掉，给检索与校对用。

注意（已知缺陷，见 D-321）
    部分符号是矢量图形、根本不在文本层（例如某处 A⊆B 的 ⊆）。文本层看不到它，
    只能靠「相邻两字间距异常宽」标记出来人工补，这个标记在 hs_layout 里做。
"""

from __future__ import annotations

import unicodedata

MATH_FONT = ("E-B", "E-H")    # 方正数学字体（斜体 E-BX9、正体 E-BZ9，另有 E-H 一套）

# 少数符号落在私用区 / CJK 区，glyph id 与真字符没有算术关系，只能查表。
# 每条都是按上下文认的（「A【?】B」→⊆、「用符号“【?】”表示」→∀ …），样本见 D-321。
GLYPH = {
    ("E-B", 394): "-",        # 图号里那个短横：图1.2-1
    ("O9-", 5019): "√",       # 槡：根号
    ("O9-", 6740): "⊆",       # A⊆B
    ("O9-", 6741): "⊇",       # B⊇A
    ("O9-", 6753): "∀",       # 全称量词
    ("O9-", 6790): "∃",       # 存在量词
    ("O9-", 6763): "⇔",       # p⇔q 充要条件
    ("O9-", 6766): "⇒",       # p⇒q 推出
    ("O9-", 6796): "∉",       # x∉A 不属于
    ("O9-", 6864): "∅",       # 空集
    ("O9-", 6873): "⊊",       # 真包含于
    ("O9-", 6874): "⊋",       # 真包含
    ("O9-", 7031): "∁",       # 补集 ∁UA
    # 方程组的大括号是六段拼起来的（上中下 × 左右），统一成一个花括号
    ("O9-", 5869): "{", ("O9-", 5870): "{", ("O9-", 5871): "{",
    ("O9-", 5875): "}", ("O9-", 5876): "}", ("O9-", 5877): "}",
}


def decode_char(font: str, uni: int, gid: int) -> str:
    hit = GLYPH.get((font[:3], gid))
    if hit:
        return hit
    if font.startswith(MATH_FONT) and 33 <= gid <= 126:
        return chr(gid - 1)
    return chr(uni)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return s.replace("\u200b", "").replace("\ufeff", "")


class Line:
    """一行：text 是带 <sup>/<sub> 的 HTML 片段，plain 是纯文本。"""
    __slots__ = ("text", "plain", "size", "y", "x0", "x1")

    def __init__(self, text, plain, size, y, x0, x1):
        self.text, self.plain, self.size = text, plain, size
        self.y, self.x0, self.x1 = y, x0, x1

    def __repr__(self):
        return f"<Line {self.size:.1f} y={self.y:.0f} {self.plain[:36]!r}>"


def side_boxes(page) -> list[tuple[float, float, float, float]]:
    """侧注 = 页面上的白底小框。教材把旁注排进一个白填充的圆角框里，
    外圈常带一层彩色底。判据：fill 接近纯白、宽 90–220、高 35–200。
    （彩色描边框是栏目标签「观察」「思考」，不是侧注，不要收。）"""
    out = []
    for dr in page.get_drawings():
        f = dr.get("fill")
        if not f or min(f) < 0.97:
            continue
        r = dr["rect"]
        if 90 < r.width < 220 and 35 < r.height < 200 and r.x0 > 300:
            out.append((r.x0, r.y0, r.x1, r.y1))
    return out


def page_lines(page, side_boxes_: list | None = None):
    """把一页拆成行，返回 (正文行, 侧注行)。

    两件事必须下沉到**字符级**（都实测于必修一 p14/p15）：
    1. 教材把公式字母和运算符各放在独立 span 里，span 的 bbox 又常横跨整行，
       按 span 排序会把「A⊆B」拼成「AB⊆⊇」。只能把每个字摊平按 x 排。
    2. 「请你举出几个…」这类旁注在白底小框里，它的 x 与正文右段重叠，
       按 x 分带会切掉正文右半句（p14 会丢「你能发现下面两个集合之间的关系吗」），
       所以只能按框判归属，不能按 x 判。
    """
    chars = []
    for sp in page.get_texttrace():
        font = sp["font"]
        size = sp["size"]
        for c in sp["chars"]:
            t = norm(decode_char(font, c[0], c[1]))
            if not t:
                continue
            chars.append({"t": t, "x0": c[3][0], "x1": c[3][2],
                          "base": c[2][1], "size": size})
    if not chars:
        return [], []

    boxes = side_boxes(page) if side_boxes_ is None else side_boxes_

    def in_box(c):
        return any(b[0] - 2 <= c["x0"] and c["x1"] <= b[2] + 2
                   and b[1] - 2 <= c["base"] <= b[3] + 2 for b in boxes)

    def build(items):
        if not items:
            return []
        items.sort(key=lambda c: (c["base"], c["x0"]))
        groups: list[list[dict]] = []
        for c in items:
            # 容差 5pt：既吸收上标（基线差 4–6pt），又不并相邻正文行（行距 20pt）
            if groups and abs(c["base"] - groups[-1][-1]["base"]) <= 5.0:
                groups[-1].append(c)
            else:
                groups.append([c])
        out = []
        for grp in groups:
            grp.sort(key=lambda c: c["x0"])
            main = max(c["size"] for c in grp)
            big = [c for c in grp if c["size"] >= main * 0.9]
            main_base = max(big, key=lambda c: c["size"])["base"]
            html, plain = "", ""
            for c in grp:
                small = c["size"] < main * 0.78
                if small and c["base"] < main_base - 1.2:
                    html += f"<sup>{c['t']}</sup>"
                elif small and c["base"] > main_base + 1.2:
                    html += f"<sub>{c['t']}</sub>"
                else:
                    html += c["t"]
                plain += c["t"]
            out.append(Line(html, plain, main,
                            max(c["base"] for c in grp),
                            min(c["x0"] for c in grp), max(c["x1"] for c in grp)))
        return out

    body = [c for c in chars if not in_box(c)]
    side = [c for c in chars if in_box(c)]
    return build(body), build(side)


def page_text(page) -> str:
    return "\n".join(ln.plain for ln in page_lines(page))
