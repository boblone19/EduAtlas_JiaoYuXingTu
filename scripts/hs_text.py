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

import re
import unicodedata

MATH_FONT = ("E-B", "E-H")    # 方正数学字体（斜体 E-BX9、正体 E-BZ9，另有 E-H 一套）
SKIP_FONT = ("FzBookMaker",)  # 书版生成的装饰字（花边/图标），不是正文
# 纯括号：分式上下层的括号多是外面再包一层的包装（（(a+b)/2）²），不是分量本身
_PAREN = ("（", "）", "(", ")", "［", "］", "[", "]", "｛", "｝", "{", "}")
# 标点不能当分子/分母：教材的填空下划线、答案横线也是短细横线，线下的「；」「，」
# 一旦被当成分母，整页就会冒出「1/；」这种假分式（1.1、1.2 各有几处）。
_PUNCT = set("，。；：、？！,.;:?!“”\"'·…—-")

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
    ("O9-", 6728): "*",       # 正整数集记作 N*（上标的星号，ToUnicode 落在私用区）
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
    # 带圈序号（①②③…）：F-BZ9 字体 gid 9312 起连续就是 ①起连续，ToUnicode 给的是裸数字，
    # 不按区间还原就印成「命题123」「1若四边形…」。①..⑳ 共 20 个，gid 9312–9331。
    if font.startswith("F-BZ9") and 9312 <= gid <= 9331:
        return chr(0x2460 + gid - 9312)
    # 上标脚注圈号（❶❷）：F-BZ9 小字号，ToUnicode 假映射成 '?'（gid 253）。
    # 正文真问号的 gid 恒为 63，故按 gid 区分，直接丢弃——页面不放脚注。
    if uni == 0x3F and gid != 63:
        return ""
    return chr(uni)


# NFKC 会把中文全角标点也按兼容分解折成半角（，→, （→( ），但教材原文本来就分得清：
# 中文句子用全角标点、数学式用半角。整串 NFKC 会把这层区分一起抹掉，所以标点原样留下，
# 只对数字/拉丁/运算符这些真正需要归一的全角字符做兼容分解。
_KEEP_PUNCT = ("\uff0c\uff1b\uff1a\uff1f\uff01\uff08\uff09\uff3b\uff3d\uff5b\uff5d\uff02\uff07\uff0e\uff5e"
               # 带圈序号 ①..⑳ 也不能折：NFKC 会把它们分解成裸数字「1」，正文里的
               # 「命题①②③」就成了「命题123」，和第几条根本分不出来。
               + "".join(chr(c) for c in range(0x2460, 0x2474)))


def norm(s: str) -> str:
    s = "".join(c if c in _KEEP_PUNCT else unicodedata.normalize("NFKC", c) for c in s)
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
    # 根号「√」按字面排要盖住内容，字号天生比正文大（实测 34 vs 24.7），
    # 让它参与定主字号的话，同一行的上标会被判成下标。定主字号时把它排除。
    cand = [c["size"] for c in grp if c.get("t") != "√"] or [c["size"] for c in grp]
    main = max(cand)
    big = [c for c in grp if c["size"] >= main * 0.9]
    main_base = max(big, key=lambda c: c["size"])["base"]
    html = plain = ""
    for c in grp:
        if c.get("frac") or c.get("raw"):
            html += c.get("frac") or c["raw"]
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
    if any("frac" in c or "raw" in c for c in grp):   # 已是分式/已包好的根号，不再配对
        return False
    w = max(c["x1"] for c in grp) - min(c["x0"] for c in grp)
    if w > 64:
        return False
    return not any("\u4e00" <= c.get("t", "") <= "\u9fff" for c in grp)


def _frac_lines(page) -> list[tuple[float, float, float]]:
    """分式的分数线：短、细、水平的描边。

    2.2 起分式的分子分母比正文小一号（21.4 vs 24.7），基线间距 22pt，超过原来 21 的上界；
    但「22 与正文行距 28 只差 6」直接放宽并不安全。教材每一条分数线都画了描边
    （实测 width≈0.33，宽 5–70pt），拿它做锚点：只有当横线真的压在分子分母之间、
    并且 x 覆盖两者时才放宽。
    """
    out = []
    for dr in page.get_drawings():
        w = dr.get("width") or 0
        if w > 1.4:                       # 表格线、栏框虚线都比这个粗
            continue
        for it in dr["items"]:
            if it[0] == "l":
                a, b = it[1], it[2]
                # 上限 45：分式的分数线很短（实测 9–30pt），长横线是答案栏/分栏线
                if abs(a.y - b.y) < 0.9 and 4 < abs(b.x - a.x) < 45:
                    out.append((min(a.x, b.x), max(a.x, b.x), (a.y + b.y) / 2))
            elif it[0] == "re":
                r = it[1]
                if r.height < 1.6 and 4 < r.width < 45:
                    out.append((r.x0, r.x1, (r.y0 + r.y1) / 2))
    # 同一条横线常被拆成几段（每个字符一段，字体不同就断开），先按 y 相接合并：
    # 根号横线尤其明显，不合并的话「√ab」的横线只盖得住 a。
    out.sort(key=lambda t: (round(t[2], 1), t[0]))
    merged = []
    for x0, x1, y in out:
        if merged and abs(merged[-1][2] - y) < 1.2 and x0 - merged[-1][1] < 2.5:
            m = merged[-1]
            merged[-1] = (m[0], max(m[1], x1), round((m[2] + y) / 2, 2))
        else:
            merged.append((x0, x1, y))
    return merged


def _fracs(groups: list[list[dict]], hlines: list | None = None):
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
            # 分式的分子/分母比正文略小一号，基线间距实测 17–21pt（a>(a+b)/2>b 这种行内分式），
            # 死卡 17 会让它们退回成「a2+b」这种串。正文行距在 28pt 以上，21 不会跨行误配。
            lim = 21.0
            if hlines:
                dx0_, dx1_ = min(c["x0"] for c in dn), max(c["x1"] for c in dn)
                span0, span1 = min(ux0, dx0_), max(ux1, dx1_)
                for hx0, hx1, hy in hlines:
                    if hy <= uy + 1 or hy >= min(c["base"] for c in dn) - 1:
                        continue
                    if hx0 - 4 <= span0 and span1 <= hx1 + 4:
                        lim = 26.0        # 有分数线压着，才敢放宽两行之间的距离
                        break
            if not (6.0 <= dy <= lim):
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


def page_lines(page, side_boxes_: list | None = None, cap_zones: list | None = None):
    """把一页拆成行，返回 (正文行, 侧注行)。

    cap_zones 是「图注带」（每张图正下方 0–45pt 的长条）。落在这里的「图 x.y-n」是图注本身，
    由 figure 重打号，这里删掉；落在别处的是正文引用（「图 2.1-3 是在北京召开的第 24 届…」
    「将图 2.1-3 中的『风车』抽象成图 2.1-4」），删了整句就没主语了。
    """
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
                          "base": c[2][1], "size": size, "f": font})
    if not chars:
        return [], []

    # 否定箭头：教材在「⇒」上叠印一个全角「／」(U+FF0F) 来表示 ⇏。
    # 两者 x 几乎重合、基线差 2–3pt，按「叠印」判，不能按 x 相邻判（同一行 base 相近的字很多）。
    drop = []
    for i, c in enumerate(chars):
        if c["t"] not in ("/", "\uff0f"):
            continue
        for j, n in enumerate(chars):
            if i == j or n["t"] not in ("⇒", "⇔"):
                continue
            if abs(n["base"] - c["base"]) > 6 or abs(n["x0"] - c["x0"]) > 4:
                continue
            n["t"] = "⇏" if n["t"] == "⇒" else "⇎"
            drop.append(i)
            break
    for i in reversed(drop):
        chars.pop(i)

    boxes = side_boxes(page) if side_boxes_ is None else side_boxes_

    if cap_zones:
        kill = set()
        for i, c in enumerate(chars):
            if c["t"] != "图":
                continue
            if not any(z[0] - 8 <= c["x0"] <= z[2] + 8 and z[1] - 5 <= c["base"] <= z[3] + 5
                       for z in cap_zones):
                continue
            j, digits = i + 1, 0
            while j < len(chars) and chars[j]["t"] in "0123456789.-－":
                digits += 1
                j += 1
            if digits >= 3:                     # 「1.3-1」这种号型；「图 3」不算
                kill.update(range(i, j))
        if kill:
            chars = [c for i, c in enumerate(chars) if i not in kill]

    _sz = sorted(c["size"] for c in chars)
    med = _sz[len(_sz) // 2] if _sz else 0.0        # 本页正文字号（中位），用来判「半号字」
    frac_lines = _frac_lines(page)                  # 分数线：给 _fracs 当锚点

    # 分数线锚定的分式：先在字符层配对，再分行。
    # 2.2 起分子分母与正文同号（24.7pt），分子基线只比正文高 6pt，先分行就会被并进正文行，
    # 之后按「组」配对永远配不上（组里含中文，_is_short 直接否掉）。
    # 判据：分子落在横线上方 0.8–22pt 的最近一层、分母落在下方同样距离的最近一层，
    # x 中心被横线左右各放 10pt 圈住，且两层都不含中文。
    if frac_lines:
        taken, stack = set(), []
        for hx0, hx1, hy in frac_lines:
            # 根号的横线也是短细横线，位置在「√」正上方。它一旦被当成分数线，
            # 「用 √a，√b 分别代替」就会被拼成「√a / √ab」这种假分式。
            if any(c.get("t") == "√" and abs(c["x1"] - hx0) < 9 and 2 <= c["base"] - hy <= 28
                   for c in chars):
                continue
            layers = []
            for sign in (1, -1):                    # 1 = 分子（base 在横线上方）
                # x 必须被分数线本身圈住（只放 4pt）：2.2 的横线离正文基线只有 4pt，
                # 放 10pt 会把同一行的「，」「叫」收进来，分母层反而先命中正文。
                # 括号单独占一层时（（(a+b)/2）² 的外层括号）是包装不是分量，选层时先摘掉。
                band = [c for c in chars if id(c) not in taken
                        and hx0 - 4 <= (c["x0"] + c["x1"]) / 2 <= hx1 + 4
                        and c.get("t") not in _PAREN
                        and c.get("t", "") not in _PUNCT
                        and 0.8 <= (hy - c["base"]) * sign <= 22]
                if not band:
                    layers.append([])
                    continue
                best = min(abs(c["base"] - hy) for c in band)
                layer = [c for c in band if abs(c["base"] - hy) <= best + 1.0]
                # 贴着这一层的上/下标要跟着走：1/x² 的分母是「x + 右上角的 2」，
                # 只按最近一层取，x² 里的 2 会被落下一层、分母只剩一个孤零零的 2。
                lb = max(c["base"] for c in layer)
                smin = min(c["size"] for c in layer)
                ids = {id(c) for c in layer}
                for c in chars:
                    if id(c) in taken or id(c) in ids or c.get("t") in _PAREN:
                        continue
                    if abs(c["base"] - lb) > 9:
                        continue
                    # 只带「比这一层字更小」的字（真上标），否则同一行的「，」「叫」
                    # 只要贴着就会并进来，分子变成含中文，整条分式被否掉。
                    if c["size"] >= smin * 0.9:
                        continue
                    if any(abs(c["x0"] - o["x1"]) < 3 or abs(o["x0"] - c["x1"]) < 3 for o in layer):
                        layer.append(c)
                layers.append(layer)
            up, dn = layers
            if not up or not dn:
                continue
            if any("\u4e00" <= c.get("t", "") <= "\u9fff" for c in up + dn):
                continue
            # 分子分母是同一个分式的两半，字号必然相近；横线上下的上标/正文行不会。
            su = max(c["size"] for c in up)
            sd = max(c["size"] for c in dn)
            if not (0.75 <= su / max(sd, 0.1) <= 1.35):
                continue
            # 分数线要和分子/分母同量级。填空下划线与答案横线往往比字长得多。
            wu = max(c["x1"] for c in up) - min(c["x0"] for c in up)
            wd = max(c["x1"] for c in dn) - min(c["x0"] for c in dn)
            wl = hx1 - hx0
            if wl < 0.7 * max(wu, wd) or wl > 2.2 * max(wu, wd) + 6:
                continue
            # 分子分母要压在线的正中间：填空题的「0」和后面的「01」都偏向线的两侧。
            uc = (min(c["x0"] for c in up) + max(c["x1"] for c in up)) / 2
            dc = (min(c["x0"] for c in dn) + max(c["x1"] for c in dn)) / 2
            if abs((uc + dc) / 2 - (hx0 + hx1) / 2) > 6:
                continue
            span0 = min(c["x0"] for c in up + dn)
            span1 = max(c["x1"] for c in up + dn)
            if span0 < hx0 - 12 or span1 > hx1 + 12:      # 收进来的比分数线宽太多，不是它
                continue
            nu, _ = _render(sorted(up, key=lambda c: c["x0"]))
            de, _ = _render(sorted(dn, key=lambda c: c["x0"]))
            if not nu or not de:
                continue
            stack.append({"frac": f'<span class="frac"><span class="fn">{nu}</span>'
                                  f'<span class="fd">{de}</span></span>',
                          "fplain": "%s/%s" % ("".join(c.get("t", "") for c in up),
                                               "".join(c.get("t", "") for c in dn)),
                          "x0": hx0, "x1": hx1, "base": hy,
                          "size": max([c["size"] for c in up + dn] or [med or 24.0])})
            taken.update(id(c) for c in up + dn)
        if stack:
            chars = [c for c in chars if id(c) not in taken] + stack

        # 根号覆盖：教材的根号是「√ 字符 + 一条压在内容上方的横线」，文本层只有 √。
        # 不把横线覆盖的字收进来，「√ab」会读成 √a 再乘 b（2.2 满页都是这种）。
        taken2, roots = set(), []
        for r in [c for c in chars if c.get("t") == "√"]:
            best = None
            for hx0, hx1, hy in frac_lines:
                d = r["base"] - hy
                if not (1.0 <= d <= r["size"] * 0.95):
                    continue
                # 横线左端允许比 √ 的框左沿再往右 12pt（半个字宽）：
                # 教材根号的横线是从 √ 的顶部斜挑之后才起笔的，天然比字框短一截。
                if not (hx0 - 12 <= r["x0"] and hx1 >= r["x1"] - 2):
                    continue
                if best is None or d < best[0]:
                    best = (d, hx0, hx1)
            if not best:
                continue
            _, hx0, hx1 = best
            cov = [c for c in chars if id(c) != id(r) and id(c) not in taken2
                   and c.get("t") != "√"
                   # 左界取 √ 自身的左沿：教材里被根号盖住的字与 √ 是重叠排的
                   # （√ 255.7–267.6、a 260.8–272.7），从横线左端起算会把 a 漏掉。
                   and r["x0"] - 1 <= c["x0"] and c["x1"] <= hx1 + 4
                   and abs(c["base"] - r["base"]) <= 8]
            if not cov:
                continue
            body, body_plain = _render(sorted(cov, key=lambda c: c["x0"]))
            if not body.strip():
                continue
            html = "√" + body if (len(cov) == 1 and len(body_plain) == 1) else "√(" + body + ")"
            roots.append({"raw": html, "fplain": "√(" + body_plain + ")",
                          "x0": r["x0"], "x1": max(hx1, r["x1"]), "base": r["base"],
                          "size": max(c["size"] for c in cov)})
            taken2.add(id(r))
            taken2.update(id(c) for c in cov)
        if roots:
            chars = [c for c in chars if id(c) not in taken2] + roots

    def in_box(c):
        return any(b[0] - 2 <= c["x0"] and c["x1"] <= b[2] + 2
                   and b[1] - 2 <= c["base"] <= b[3] + 2 for b in boxes)

    def group(items):
        if not items:
            return []
        items = sorted(items, key=lambda c: (c["base"], c["x0"]))
        gs: list[list[dict]] = []
        for c in items:
            # 容差跟字号走：上标 a² 的 2 是 14.4pt、基线比正文高 5.1pt，死卡 5.0 会让它
            # 自己成一行，再被「整行半号字＝插图标注」的规则整行丢掉，公式就成了 a+b>2ab。
            tol = max(5.0, 0.32 * c["size"])
            if gs and abs(c["base"] - gs[-1][-1]["base"]) <= tol:
                gs[-1].append(c)
            else:
                gs.append([c])
        return gs

    def build(gs):
        if not gs:
            return []
        fracs = _fracs(gs, frac_lines)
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
            gmax = max(c["size"] for c in g)
            # 插图里的标注（数轴刻度 −1 0 1 2 3 x、角度、尺寸数字）整行只有正文字号的一半，
            # 且不含中文，会和正文粘成「−10123x下列关系式成立吗?」。整行判为插图标注丢掉。
            if med and gmax < med * 0.7 and not any(
                    "\u4e00" <= c.get("t", "") <= "\u9fff" for c in g):
                continue
            # 插图里的顶点/边标签（A、B、C、D、l、O…）由绘图软件用三分之一字号单独排，
            # 会挂到正文行尾（「…垂直,A」）。真上下标（x²、a₁）字号在 0.6 倍以上，不会被误伤。
            # 分式/根号伪字符没有 t，不参与这两条剔除。
            g = [c for c in g
                 if "frac" in c or "raw" in c
                 or not (c["size"] < gmax * 0.5 and len(c.get("t", "")) == 1
                         and not c["t"].isdigit())]
            # 图中的尺寸数字（1、2、3、4…）同样是插图标注：统一用带「+」前缀的子集斜体排出，
            # 正文上标不会走这种字体，故按字体 + 字号双条件剔除。
            g = [c for c in g
                 if "frac" in c or "raw" in c
                 or not ("+" in c.get("f", "") and c["size"] < gmax * 0.6 and len(c.get("t", "")) <= 2)]
            if not g:
                continue
            html, plain = _render(g)
            # 行的字号取「次大」：一行里最大的那个常是根号的 34pt，拿它当行字号会把
            # 一整行行内公式（「x+1/x≥2√x·1/x=2」）误判成节标题（h1 的判据是 ≥34）。
            ss = sorted(c["size"] for c in g)
            lsize = ss[-2] if len(ss) >= 2 else ss[-1]
            bases = [c["base"] for c in g if c.get("t") != "√"] or [c["base"] for c in g]
            out.append(Line(html, plain, lsize,
                            max(bases),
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


def page_tables(page) -> list:
    """本页的表格：三条及以上、左右端一致的横线围出来的区块。

    教材的表格是「三线表」画法——一条表头分隔线、一条表底线，加上外框上下边，全是不带
    填充的单段横线（`get_drawings()` 里 height<2 的那批）。两条横线的是栏目框（观察/思考），
    三条的才是表。返回 [(x0, y0, x1, y1, 表头分隔线 y)]。
    """
    hs = []
    for dr in page.get_drawings():
        r = dr["rect"]
        if dr.get("fill") is None and r.height < 2 and 100 < r.width < 560:
            hs.append(r)
    hs.sort(key=lambda r: r.y0)
    out = []
    i = 0
    while i < len(hs):
        group = [hs[i]]
        for r in hs[i + 1:]:
            a = group[-1]
            if (abs(r.x0 - a.x0) <= 3 and abs(r.x1 - a.x1) <= 3
                    and r.y0 - a.y0 < 250):
                group.append(r)
        if len(group) >= 3:
            out.append((round(group[0].x0, 1), round(group[0].y0, 1),
                        round(group[-1].x1, 1), round(group[-1].y0, 1),
                        round(group[1].y0, 1)))
        i += len(group)
    return out


def page_figures(page, box_y=(), side_rects=()) -> list:
    """找出这一页上的插图区域。

    教材的图是矢量描的：`get_drawings()` 里 fill=None 的描边，加上数轴那种「一条长横线
    + 一行刻度字」的组合。栏目框、旁注框也有描边，但它们已被 page_boxes / side_boxes 认出，
    传入排除即可。

    一个反复踩过的坑：图里的刻度/顶点/尺寸是**文字**（9.9pt），必须算进图区；但这些小字
    在正文里到处都是（公式上标），一旦让它们自己成簇，簇就会被撑到正文范围，再被「图里有
    正文汉字」误杀一大片。所以小字只做「撑框」，而且只能并入身边的描边簇，不新建簇。
    """
    import pymupdf as fitz

    # 栏目框的三种底色，fill 聚类时要排除（它们由 page_boxes 单独认）
    BOX_FILL = {(0.83, 0.89, 0.96), (0.94, 0.88, 0.79), (0.84, 0.89, 0.88),
                (0.7, 0.83, 0.8)}

    edges, lines, fills = [], [], []
    for dr in page.get_drawings():
        r = dr["rect"]
        f = dr.get("fill")
        if f is not None:
            # 图里也有填充：2.1 探究框内那张「赵爽弦图」会标是上百条渐变色带拼出来的，
            # 一根描边都没有，只靠 fill=None 永远找不到它。这里收集填充块，后面单独聚一簇。
            if len(f) < 3 or min(f) >= 0.97:       # 白底内衬（旁注框）
                continue
            if tuple(round(v, 2) for v in f) in BOX_FILL:
                continue
            if r.width < 1.5 and r.height < 1.5:
                continue
            fills.append(fitz.Rect(r))
            continue
        if r.height < 8 and 100 < r.width <= 560:
            if r.width > 300:                      # 页眉线、表格通栏线，横贯整栏，不是插图
                continue
            lines.append(fitz.Rect(r))             # 数轴主轴、流程图连线
            continue
        if r.width >= 300 or r.height >= 300:      # 表格框线、通栏分隔线
            continue
        if r.width < 4 and r.height < 4:           # 端点、圆点
            continue
        edges.append(fitz.Rect(r))

    sizes = sorted(sp["size"] for sp in page.get_texttrace() for _ in sp["chars"])
    med = sizes[len(sizes) // 2] if sizes else 0.0
    # 「图 x.y-n」图注和插图里的刻度字同样是小字，撑框时会连图号一起并进图区：
    # 裁图上多印一行图号，_cap_line 反而在图下沿找不到它（图号已经在图内）。先扫出图注框避开。
    capboxes = []
    tu = [(c[2][1], fitz.Rect(c[3]))
          for sp in page.get_texttrace() for c in sp["chars"]
          if norm(decode_char(sp["font"], c[0], c[1])) == "图"]
    if tu:
        nums = [(sp, c) for sp in page.get_texttrace() for c in sp["chars"]
                if norm(decode_char(sp["font"], c[0], c[1])) in "0123456789.-－"]
        for y0, r0 in tu:
            r = fitz.Rect(r0)
            got = 0
            for sp, c in nums:
                if abs(c[2][1] - y0) < 5 and 0 <= c[3][0] - r0.x1 < 60:
                    r.x0 = min(r.x0, c[3][0])
                    r.x1 = max(r.x1, c[3][2])
                    r.y0 = min(r.y0, c[3][1])
                    r.y1 = max(r.y1, c[3][3])
                    got += 1
            if got >= 3:
                capboxes.append(r)
    small = []
    if med:
        for sp in page.get_texttrace():
            if sp["size"] >= med * 0.6:
                continue
            for c in sp["chars"]:
                t = norm(decode_char(sp["font"], c[0], c[1]))
                if len(t) == 1 and "\u4e00" <= t <= "\u9fff":
                    continue
                cr = fitz.Rect(c[3][0], c[3][1] - sp["size"] * 0.8,
                               c[3][2], c[3][1] + sp["size"] * 0.25)
                if any(cb.x0 - 2 <= cr.x0 and cr.x1 <= cb.x1 + 2
                       and cb.y0 - 2 <= cr.y0 and cr.y1 <= cb.y1 + 2 for cb in capboxes):
                    continue
                small.append(cr)
    if not edges and not lines and not fills:
        return []

    def near(a, b, pad=12):
        # 不能直接用 Rect.intersects：数轴主轴、分数线的 rect 高度为 0，
        # PyMuPDF 判退化矩形时两侧比较都用 >=，零高的框永远不会与任何东西相交，
        # 结果就是「一条横线 + 一根竖线」永远并不到一起，数轴图整块被当成 0 高度的碎线丢掉。
        return (a.x0 - pad < b.x1 and b.x0 < a.x1 + pad
                and a.y0 - pad < b.y1 and b.y0 < a.y1 + pad)

    def grow(dst, r):
        # 不能用 `dst | r`（Rect 并集）也不能用 include_rect：PyMuPDF 把面积 0 的框算作
        # invalid，并集里只要有一方是零面积（一条横线、一段竖线），返回值就原封不动，
        # 图簇永远长不大。数轴、不等式组的括号都是这种退化描边，必须显式取 min/max。
        dst.x0 = min(dst.x0, r.x0)
        dst.y0 = min(dst.y0, r.y0)
        dst.x1 = max(dst.x1, r.x1)
        dst.y1 = max(dst.y1, r.y1)

    clusters, has_line = [], []
    for r in edges + lines:
        is_line = r.height < 8
        for k, c in enumerate(clusters):
            if near(c, r):
                grow(c, r)
                has_line[k] = has_line[k] or is_line
                break
        else:
            clusters.append(fitz.Rect(r))
            has_line.append(is_line)
    changed = True
    while changed:                                 # 单遍聚类会漏「先分后连」的簇，收敛一遍
        changed = False
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                if near(clusters[i], clusters[j]):
                    grow(clusters[i], clusters[j])
                    has_line[i] = has_line[i] or has_line[j]
                    clusters.pop(j)
                    has_line.pop(j)
                    changed = True
                    break
            if changed:
                break

    for r in small:                                # 小字只撑框，不新建簇
        for k in range(len(clusters)):
            if near(clusters[k], r, 14):
                grow(clusters[k], r)
                break

    # 填充块聚成「实心插图」：会标那种百来条渐变带，块与块首尾相接，按 3pt 容差连起来。
    # 太小/太散的填充（页眉绿叶、角标、练习色条）凑不出 60×40 的块，正好被尺寸卡掉。
    fclusters = []                                 # [[rect, 块数], ...]
    for r in fills:
        for fc in fclusters:
            if near(fc[0], r, 3):
                grow(fc[0], r)
                fc[1] += 1
                break
        else:
            fclusters.append([fitz.Rect(r), 1])
    for fc, n in fclusters:
        if n < 3 or fc.width < 60 or fc.height < 40:
            continue
        if fc.width > 300:                         # 横贯整栏的底色/色带，不是插图
            continue
        if fc.y0 < 30 or fc.y1 > 800:              # 页眉装饰、页脚水印
            continue
        for k in range(len(clusters)):             # 与描边簇重叠的（Venn 图的填充面）并进去
            c = clusters[k]
            if not (fc.x1 < c.x0 or c.x1 < fc.x0 or fc.y1 < c.y0 or c.y1 < fc.y0):
                grow(c, fc)
                break
        else:
            clusters.append(fc)
            has_line.append(False)

    # 位图插图（实拍照片）：p57 那张花卉照片在 PDF 里是 5 条 203×23 的带子上下接着排，
    # 逐条当图会裁出 5 根细条，所以先按「左右对齐 + 上下相接」合并成一张，再按尺寸过滤，
    # 页眉页脚的小图标也就一起挡掉了。矢量插图不在这里，走上面的描边/填充簇。
    rasters = []
    for im in page.get_image_info():
        r = fitz.Rect(im["bbox"])
        if r.width < 40 or r.height < 5:
            continue
        if r.y0 < 30 or r.y1 > 800:
            continue
        rasters.append(r)
    rasters.sort(key=lambda r: (round(r.x0, 1), r.y0))
    rmerged = []
    for r in rasters:
        m = rmerged[-1] if rmerged else None
        if m is not None and abs(m.x0 - r.x0) < 2 and abs(m.x1 - r.x1) < 2 \
                and -1 <= r.y0 - m.y1 <= 2:
            rmerged[-1] = fitz.Rect(m.x0, m.y0, max(m.x1, r.x1), max(m.y1, r.y1))
        else:
            rmerged.append(fitz.Rect(r))
    for r in rmerged:
        if r.width < 60 or r.height < 40:
            continue
        clusters.append(r)
        has_line.append(True)                      # 照片自带边框，按带描边处理（宽松那支）

    out = []
    for k, c in enumerate(clusters):
        if has_line[k]:
            # 带描边的簇里最容易混进「数轴那种一条长横线」的假图：扁且不宽的一律丢。
            # 但不能只看宽——2.2 探究框里那张圆（430.5,114.9,524.5,209.4，94×94）也被
            # 并进了一条零高横线，只按「宽≥100」卡会把整张圆丢掉。
            if c.height < 40 and (c.width < 100 or c.height < 10):
                continue
        elif c.width < 50 or c.height < 30:
            continue
        if any(y0 - 4 <= c.y0 and c.y1 <= y1 + 4
               for _, y0, y1 in box_y):
            # 栏目框里的装饰小块不算图；但框里真印着一张图（2.1 探究框内的会标）要留下，
            # 靠尺寸分：整幅插图不会只有几十 pt。
            if c.width < 60 or c.height < 40:
                continue
        if any(c.intersects(fitz.Rect(b)) for b in side_rects):
            continue
        out.append(c)
    out.sort(key=lambda r: (r.y0, r.x0))
    return out
