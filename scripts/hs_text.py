# -*- coding: utf-8 -*-
"""高中教材 PDF 的文本解码与行重组。

为什么要这一层
    人教社的电子版把数学斜体字母映到 CJK 区：A 读成「犃」、x 读成「狓」、a 读成「犪」，
    全角数字读成「１２」。直接 get_text() 出来是「犃＝｛狓｜狓＜１０｝」，没法用。

怎么解
    这些字符用方正 PKUE1（Identity-H 编码），**glyph id 就等于 ASCII + 1**：
    实测 犃 gid 66（=A）、犅 67（=B）、犪 98（=a）、狓 121（=x），连号且等差。
    所以 E-B* / E-H* 字体里 chr(gid-1) 就是真字符；其余字符按 NFKC 把全角归一半角
    （１→1、＋→+、＝=、｜=|、｛={）。另有十几个落在私用区的符号按上下文查表（GLYPH）。

行重组
    一行 = 基线相近（±5pt）的字符按 x 排；每字与「行内主字号、主基线」比，
    字号 < 0.78 倍且基线上移 = 上标、下移 = 下标，输出包成 <sup>/<sub>，
    这样 x² 不会变成「x2」。排序必须下沉到**字符级**：教材把公式字母与运算符放在
    独立 span 里，而 span 的 bbox 常横跨整行，按 span 排序会把「A⊆B」拼成「AB⊆⊇」。

分式
    上下叠排的分数在文本层被拉平成两段（分子在上、分母在下，中间一条横线是矢量图元，
    未必在 drawings 里）。判据用几何：**两个短串、x 区间重叠、基线相差 7–16pt**，
    实测 p11 的 q/p 一次命中。识别出来后合成一个伪字符 `<frac>`，按 x 插回它所在的
    正文行（正文在那里本来就留了一段空隙）。

侧注
    旁注排在白底小框里，x 与正文右段重叠（p14 正文一直写到 x≈537），所以不能按 x
    分带，只能按框判归属。
"""

from __future__ import annotations

import unicodedata

MATH_FONT = ("E-B", "E-H")    # 方正数学字体（斜体 E-BX9、正体 E-BZ9，另有 E-H 一套）
SKIP_FONT = ("FzBookMaker",)  # 书版生成的装饰字（花边/图标），不是正文

# 少数符号落在私用区 / CJK 区，glyph id 与真字符没有算术关系，只能查表。
# 每条都是按上下文认的（「A【?】B」→⊆、「用符号“【?】”表示」→∀ …），样本见 D-329。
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
    # 节号的点：E-* 字体 gid 393，unicode 落在私用区 U+E010，不补就丢点（「1.2」变「12」）
    if font.startswith("E-") and gid == 393:
        return "."
    if font.startswith(MATH_FONT) and 33 <= gid <= 126:
        return chr(gid - 1)
    return chr(uni)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return s.replace("\u200b", "").replace("\ufeff", "")


class Line:
    """一行：text 含 <sup>/<sub>/<frac>，plain 是纯文本。"""
    __slots__ = ("text", "plain", "size", "y", "x0", "x1", "chars")

    def __init__(self, text, plain, size, y, x0, x1, chars=None):
        self.text, self.plain, self.size = text, plain, size
        self.y, self.x0, self.x1 = y, x0, x1
        self.chars = chars or []

    def __repr__(self):
        return f"<Line {self.size:.1f} y={self.y:.0f} {self.plain[:36]!r}>"


def _render(grp: list[dict]) -> tuple[str, str]:
    """一组（按 x 排好的）字符 → (html, plain)。grp 里可以混入带 frac 的伪字符。"""
    main = max(c["size"] for c in grp)
    big = [c for c in grp if c["size"] >= main * 0.9]
    main_base = max(big, key=lambda c: c["size"])["base"]
    html = plain = ""
    for c in grp:
        if c.get("frac"):
            html += c["frac"]
            plain += c.get("fplain", "∕")
            continue
        small = c["size"] < main * 0.78
        if small and c["base"] < main_base - 1.2:
            html += f"<sup>{c['t']}</sup>"
        elif small and c["base"] > main_base + 1.2:
            html += f"<sub>{c['t']}</sub>"
        else:
            html += c["t"]
        plain += c["t"]
    return html, plain


def side_boxes(page) -> list[tuple[float, float, float, float]]:
    """侧注 = 页面上的白底小框。教材把旁注排进一个白填充的圆角框里，外圈常带彩色底。
    判据：fill 接近纯白、宽 90–220、高 35–200、x0 > 300。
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


def _is_short(grp: list[dict]) -> bool:
    """像分子/分母的短串：不超过 5 个字、宽不超过 64pt、没有中文。"""
    if not grp or len(grp) > 5:
        return False
    w = max(c["x1"] for c in grp) - min(c["x0"] for c in grp)
    if w > 64:
        return False
    return not any("\u4e00" <= c["t"] <= "\u9fff" for c in grp)


def _fracs(groups: list[list[dict]]):
    """找出上下配对的分子/分母，返回 [(上组, 下组, 中心x)]。"""
    out = []
    used = set()
    for i, up in enumerate(groups):
        if i in used or not _is_short(up):
            continue
        uy = max(c["base"] for c in up)
        ux0, ux1 = min(c["x0"] for c in up), max(c["x1"] for c in up)
        for j, dn in enumerate(groups):
            if j <= i or j in used or not _is_short(dn):
                continue
            dy = min(c["base"] for c in dn) - uy
            if not (6.0 <= dy <= 17.0):
                continue
            dx0, dx1 = min(c["x0"] for c in dn), max(c["x1"] for c in dn)
            ov = min(ux1, dx1) - max(ux0, dx0)
            if ov <= 0 or ov < 0.5 * min(ux1 - ux0, dx1 - dx0):
                continue
            if abs((ux0 + ux1) - (dx0 + dx1)) / 2 > 10:      # 中心要对齐
                continue
            used.update((i, j))
            out.append((up, dn, (ux0 + ux1 + dx0 + dx1) / 4))
            break
    return out


def page_lines(page, side_boxes_: list | None = None):
    """把一页拆成行，返回 (正文行, 侧注行)。"""
    chars = []
    for sp in page.get_texttrace():
        font = sp["font"]
        if font.startswith(SKIP_FONT):
            continue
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

    def group(items):
        if not items:
            return []
        items = sorted(items, key=lambda c: (c["base"], c["x0"]))
        gs: list[list[dict]] = []
        for c in items:
            if gs and abs(c["base"] - gs[-1][-1]["base"]) <= 5.0:
                gs[-1].append(c)
            else:
                gs.append([c])
        return gs

    def build(gs):
        if not gs:
            return []
        fracs = _fracs(gs)
        killed = set()
        pseudo = []
        for up, dn, cx in fracs:
            nu, _ = _render(sorted(up, key=lambda c: c["x0"]))
            de, _ = _render(sorted(dn, key=lambda c: c["x0"]))
            html = f'<span class="frac"><span class="fn">{nu}</span><span class="fd">{de}</span></span>'
            pseudo.append({"frac": html, "fplain": f"{''.join(c['t'] for c in up)}/{''.join(c['t'] for c in dn)}",
                           "x0": cx, "x1": cx, "base": (max(c["base"] for c in up) + min(c["base"] for c in dn)) / 2,
                           "size": max(c["size"] for c in up)})
            killed.add(id(up))
            killed.add(id(dn))

        # 把伪字符挂到「基线最接近它」的那一行；找不到就自己成行
        for ps in pseudo:
            host, best = None, 1e9
            for g in gs:
                if id(g) in killed:
                    continue
                mid = (min(c["base"] for c in g) + max(c["base"] for c in g)) / 2
                d = abs(mid - ps["base"])
                if d < best and d < 16:
                    host, best = g, d
            if host is not None:
                host.append(ps)
            else:
                gs.append([ps])

        out = []
        for g in gs:
            if id(g) in killed or not g:
                continue
            g.sort(key=lambda c: c["x0"])
            html, plain = _render(g)
            out.append(Line(html, plain, max(c["size"] for c in g),
                            max(c["base"] for c in g),
                            min(c["x0"] for c in g), max(c["x1"] for c in g),
                            [c for c in g if "t" in c]))
        return out

    if side_boxes_ is None and not boxes:
        body = [c for c in chars]
        side = []
    else:
        body = [c for c in chars if not in_box(c)]
        side = [c for c in chars if in_box(c)]
    return build(group(body)), build(group(side))


def page_text(page) -> str:
    body, side = page_lines(page)
    return "\n".join(ln.plain for ln in body)
