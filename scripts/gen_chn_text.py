# -*- coding: utf-8 -*-
"""把语文整页扫描图的文本层重建为**可读正文块**（`data/derived/chn/<book>/text_blocks.json`）。

背景
    语文节页原先整节就是几张扫描图，站内搜不到一个字、不能复制、手机上看要放大。
    `pages_text.json`（`scripts/gen_chn_textlayer.py` 出的）里其实有每页的文字、字号、坐标，
    只是过去只用来在图上叠一层「透明可选文字」。这里把它提升成真正的正文。

用法
    python scripts/gen_chn_text.py chn-g1a              # 出全册
    python scripts/gen_chn_text.py chn-g1a 1.2          # 只出一节
    python scripts/gen_chn_text.py chn-g1a --dump 1.2   # 打印这一节重建结果，不写文件

产物
    {"book": "chn-g1a", "sections": {"1.2": {"no","pages","blocks":[...],"stat":{}}}}
    block 五种：
        big  教材正文的大字（识字课那一排「天地人」，字高 ≥ 0.09 页高）
        p    段落（连续正文行合并，段间按首行缩进断开）
        poem 诗行/儿歌（组内每行都短、各行 x 对齐）
        note 图注与脚注（(图)傅抱石 绘、① 本文是民间歌谣…）
        cap  栏目名（「和大人一起读」这类页眉栏目）

    每个块用 `segs` 表达带拼音的正文：[[文本, 拼音或 null], ...] 依次拼接即正文 `t`。
    拼音是逐字对齐好的（教材原注音，还原后），渲染直接做 <ruby>。

判据从哪来（都是实测，别凭猜）
    · 拼音行在汉字行上方 0.010–0.040 页高，x 起点接近 → 认作同一行的注音。
    · 拼音 run 的 `p` 字段是还原好的音节（`ps=ok`），`t` 是 PDF 私有编码（`hR` 这种），不能用。
    · 页眉「2 金木水火土」= y<0.16 且以数字开头且很短；**不能**用 y<0.05 一刀切——
      跨页续文会从 y=0.02 开始（《小白兔和小灰兔》那一页），一刀切会把正文切掉。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAN = re.compile(r"[\u4e00-\u9fff]")
PUNCT = re.compile(r"[，。！？、；：“”‘’（）《》…—·\s]")
PAGE_NO = re.compile(r"第\s*(\d+)\s*页")
# PDF 文本层用各种空格做版面对齐（半角、不换行、en space…），都不是正文；
# 只留全角空格 U+3000——生字行「天　地　人」靠它分隔。
FILL = re.compile(r"[\u0020\u00a0\u2002\u2003\u2009\u200a]")

BIG_H = 0.09          # 字高 ≥ 此值 → 教材大字（识字课那一排）
PY_DY = (0.008, 0.045)   # 拼音行到汉字行的垂直距离
HEAD_Y = 0.16         # 页眉行只在页面顶部 16% 内
FOOT_Y = 0.94         # 页脚页码（右下角「51」、左下角「50」）在底部 6% 内

# PDF 里有一部分拼音是图形或丢失的（一上 1.3《口耳目》整页 pinyin run 为 0），
# 补音范围按册分两档：
#   FULL_PY_BOOKS 一二年级：全文注音课本，每个字都要有；缺一个就没法读。
#   MARK_PY_BOOKS 只在个别册「文本层拼音基本齐、只差生字」时用，补本课生字即可。
# 三到六年级教材本来就只给难字注音，不补。
# 二下原先是 MARK 档，结果 7185 个汉字只有 1736 个带音（24%），整册读不下去——
# 人教二下同样是全文注音课本，归 FULL 档。
FULL_PY_BOOKS = {"chn-g1a", "chn-g1b", "chn-g2b"}
MARK_PY_BOOKS = {"chn-g2a"}


# ── 页 → 行 ────────────────────────────────────────────────────────────────
def line_chars(ln):
    """一行 → [(字符, 中心 x)]；run 内多字符时按宽度均分，保证标点/连写字也能定位。

    run 按 x 排序再展开：PDF 里标点常被单独放在一个后置的 run 里（`啊！` 的 `！` 可能排在
    `啊` 前面），不排序会读成「！啊秋天来了」。
    """
    out = []
    for r in sorted(ln["runs"], key=lambda r: r.get("x", 0.0)):
        if r.get("k") == "pinyin":
            continue
        t = FILL.sub("", r.get("t") or "")   # 空格填充不是正文
        if not t:
            continue
        x0, w, n = r.get("x", 0.0), r.get("w", 0.0), len(t)
        for i, ch in enumerate(t):
            out.append((ch, x0 + w * (i + 0.5) / n))
    return out


def py_cells(ln):
    out = []
    for r in ln["runs"]:
        if r.get("k") != "pinyin":
            continue
        py = (r.get("p") or "").strip()
        if py:
            out.append((py, r.get("x", 0.0) + r.get("w", 0.0) / 2))
    return out


def line_h(ln):
    hs = [r.get("h", 0.0) for r in ln["runs"] if r.get("k") != "pinyin"]
    hs = [h for h in hs if h]
    return sorted(hs)[len(hs) // 2] if hs else 0.0


def line_text(ln):
    return "".join(r.get("t") or "" for r in ln["runs"] if r.get("k") != "pinyin")


def is_py_line(ln):
    return bool(ln["runs"]) and all(r.get("k") == "pinyin" for r in ln["runs"])


def align(hans, pys, skip=0.008, far=0.06):
    """单调对齐汉字与音节：`hans`/`pys` 都是 [(值, 中心x)]，返回 {汉字下标: 拼音}。

    教材里最常见是一字一音，个数相等直接配；个数不等（连写字、多字 run、脚注里的
    「儿」这类）走 DP，允许两边跳过，代价是跳过一个 0.008 页宽、配错一个 = 水平距离。
    配不上就不标——宁缺不错。
    """
    n, m = len(hans), len(pys)
    if not n or not m:
        return {}
    INF = float("inf")
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n + 1):
        row = dp[i]
        for j in range(m + 1):
            cur = row[j]
            if cur == INF:
                continue
            if i < n and j < m:
                c = abs(hans[i][1] - pys[j][1])
                if c < far and cur + c < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = cur + c
            if i < n and cur + skip < dp[i + 1][j]:
                dp[i + 1][j] = cur + skip
            if j < m and cur + skip < dp[i][j + 1]:
                dp[i][j + 1] = cur + skip
    out, i, j = {}, n, m
    while i > 0 and j > 0:
        if dp[i][j] == dp[i - 1][j - 1] + abs(hans[i - 1][1] - pys[j - 1][1]) \
                and abs(hans[i - 1][1] - pys[j - 1][1]) < far:
            out[i - 1] = pys[j - 1][0]
            i, j = i - 1, j - 1
        elif dp[i][j] == dp[i - 1][j] + skip:
            i -= 1
        else:
            j -= 1
    return out


def build_line(ln):
    """一行 → {t, segs, h, x, y, kind}，拼音已逐字贴上。"""
    chars = line_chars(ln)
    han_idx = [k for k, (ch, _) in enumerate(chars) if HAN.match(ch)]
    pys = py_cells(ln)
    mapping = align([chars[k] for k in han_idx], pys) if pys else {}
    # 汉字下标 → 拼音
    py_of = {han_idx[k]: p for k, p in mapping.items()}
    segs, buf = [], ""
    for k, (ch, _) in enumerate(chars):
        py = py_of.get(k)
        if py:
            if buf:
                segs.append([buf, None])
                buf = ""
            segs.append([ch, py])
        else:
            buf += ch
    if buf:
        segs.append([buf, None])
    t = "".join(s for s, _ in segs)
    return {"t": t, "segs": segs, "h": line_h(ln), "x": ln.get("x", 0.0),
            "y": ln.get("y", 0.0), "kind": "body"}


# ── 行 → 块 ────────────────────────────────────────────────────────────────
def _author_below(lines, i, y):
    """这行下面紧挨着一行「[唐]王维」吗？

    只服务一处：页顶那行短诗题（三上《夏日绝句》、《雪梅》就排在新一页的 y=0.017），
    它本来和页眉「阅读」「50」同形，被「y<0.02 的短行」那条当带子删掉，
    于是古诗只剩著者行和诗行、题名全丢。判定要求「下面 0.10 个页高内有著者行」，
    页眉「阅读」下面接的是课文标题、页码下面接的是正文，都过不了。
    """
    for j in range(i + 1, len(lines)):
        ln = lines[j]
        dy = ln.get("y", 0) - y
        if dy > 0.10:
            return False
        t = line_text(ln).strip()
        if t and is_author_row(t):
            return True
    return False


def split_note_columns(lines):
    """双栏注释在同一 y 上被并成一行 → 按「跨行复现的栏边界」拆回左右两栏。

    四上 4.2 那一页的注释排成两栏，文本层同一个 y 把左右两栏的 run 收进一行，读出来是
    「① 本文选自《山海经·北山经》，题目为 ③〔少女〕小女儿。」；三下 2.1、四下 6.1、
    六上 2.1 同样。D-097 让 note 按条目接串之后，接的仍是这种左右交错的行，越接越乱。

    判据不能只看「行内有多大的空白」——2 字宽左右的空白在词表、表格行、图里的竖排小字
    都有（上一版就是按 2.2 字宽硬拆，把表格和竖排图注拆成一片碎字，整条撤销）。
    这里的依据是**栏边界会跨行复现，而且右栏总是从一个圈号或〔〕词条起头**：
    右栏每行起点 x 恒定（四上 4.2 是 0.561，六上 2.1 是 0.498），左栏的行起点却行行不同。
    所以先只认「宽空白之后紧接一个圈号/〔」的位置，出现在 ≥3 行上才算栏边界；
    认到边界之后，再把这一页所有 note 行在「空白 + 落在边界右侧」处拆开——右栏中途
    换行的行（「树到四川宜宾这一段。」）不是圈号起头，也要一起拆，否则它还粘在左栏末尾。
    """
    notes = [ln for ln in (lines or [])
             if ln.get("runs") and {r.get("k") for r in ln["runs"]} == {"note"}
             and len(ln["runs"]) >= 2]
    if not notes:
        return lines
    cw = max(((r.get("s") or 0.0) for ln in notes for r in ln["runs"]), default=0.0) * 1.25
    if cw <= 0:
        return lines
    seen = {}
    for ln in notes:
        rs = sorted(ln["runs"], key=lambda r: r.get("x", 0.0))
        for a, b in zip(rs, rs[1:]):
            if (b.get("x", 0.0) - (a.get("x", 0.0) + a.get("w", 0.0))) >= 1.6 * cw:
                if not re.match(r"^[①②③④⑤⑥⑦⑧⑨⑩〔【]", (b.get("t") or "").strip()):
                    continue          # 只有「圈号/〔〕起头的新词条」才是栏的起头
                key = round(b.get("x", 0.0), 3)
                seen[key] = seen.get(key, 0) + 1
    bounds = sorted(x for x, n in seen.items() if n >= 3)
    if not bounds:
        return lines
    notes_id = {id(ln) for ln in notes}
    out, part_id, nsplit = [], set(), 0
    for ln in lines:
        if id(ln) not in notes_id:
            out.append(ln)
            continue
        rs = sorted(ln["runs"], key=lambda r: r.get("x", 0.0))
        parts, cur = [], [rs[0]]
        for a, b in zip(rs, rs[1:]):
            gap = b.get("x", 0.0) - (a.get("x", 0.0) + a.get("w", 0.0))
            # 确认了这一页有栏边界之后就按**位置**拆：右栏行首落在边界右侧，左栏文字从不越过
            # 边界（边界正是这么认出来的）。原来只要求 gap ≥1.6 字宽，四下 6.1
            # 「…囊，用口袋③〔通〕通晓，明白。」左栏写满到边界跟前、只剩 1.3 字宽，就漏拆。
            starts_right = any(b.get("x", 0.0) >= bx - 0.02
                               and (a.get("x", 0.0) + a.get("w", 0.0)) <= bx + 0.03
                               for bx in bounds)
            # 圈号自己是个窄 run，右栏的〔〕词条起点会比它再靠右一点：绝不能把圈号跟它的
            # 词条拆开（拆开就成了没编号的一串「〔折枝〕压弯树枝。」）。
            lone_no = re.fullmatch(r"[①②③④⑤⑥⑦⑧⑨⑩]", (a.get("t") or "").strip())
            if (not lone_no) and (gap >= 1.6 * cw or starts_right) \
                    and "".join(r.get("t") or "" for r in cur).strip():
                parts.append(cur)
                cur = [b]
            else:
                cur.append(b)
        parts.append(cur)
        if len(parts) > 1:
            nsplit += 1
        for p in parts:
            d = dict(ln)
            d["runs"] = p
            d["x"] = min(r.get("x", 0.0) for r in p)
            d["w"] = max(r.get("x", 0.0) + r.get("w", 0.0) for r in p) - d["x"]
            hh = [r.get("h", 0.0) for r in p if r.get("h")]
            if hh:
                d["h"] = sorted(hh)[len(hh) // 2]
            for k in ("_txt", "_py", "_bubble"):
                d.pop(k, None)
            # 拆开后两栏还是「同一 y 左一截、右一截」的行行交错，按 y 排完接串会在两栏之间
            # 来回跳、永远接不上。这里只记下「第几栏」，由 page_lines 排完 y 之后再按栏重排。
            d["_col"] = sum(1 for bx in bounds if d["x"] >= bx - 0.02)
            d["_splitnc"] = True
            out.append(d)
            part_id.add(id(d))
    # 只拆出一两行说明不是「两栏注释」，是碰巧有个圈号落在宽空白后面（图注、表格都这样）
    if nsplit < 3:
        return lines
    # 这一页的注释都是两栏排的：没被拆过的 note 行（单栏的图注、「注释」栏名）也要记下栏号，
    # 否则它们夹在中间，把「连续一段注释」断成两截，栏序重排就排不整齐。
    for ln in out:
        if id(ln) in part_id or id(ln) not in notes_id:
            continue
        ln["_col"] = sum(1 for bx in bounds if ln.get("x", 0.0) >= bx - 0.02)
        ln["_splitnc"] = True
    return out


def _page_cols(pg):
    """整页是不是双栏排版（附录识字表/写字表、园地里的表格与词表）：是则返回中缝 x。

    判据只看「同一基线上有明显的跨栏空隙」：正文行的字距最大也就 0.02 上下，
    栏与栏之间会空出 0.10 以上。空隙位置还得在各行之间对得上（方差 <0.04），
    且这样的行要占全页一半以上 —— 免得把个别用全角空格撑开的行（「……　　　……」）
    当成栏，把一句话劈成两段。
    """
    rows = pg["lines"]
    if len(rows) < 8:
        return None
    gaps = []
    for ln in rows:
        rs = sorted(ln["runs"], key=lambda r: r["x"])
        best, pos = 0.0, None
        for a, b in zip(rs, rs[1:]):
            g = b["x"] - (a["x"] + a.get("w", 0))
            if g > best:
                best, pos = g, (a["x"] + a.get("w", 0) + b["x"]) / 2
        if best >= 0.10 and pos is not None:
            gaps.append(pos)
    if len(gaps) < 8 or len(gaps) < len(rows) * 0.5:
        return None
    ps = sorted(gaps)
    cut = ps[len(ps) // 2]
    # 少数行的空隙位置会飘（一上 p108 里「汉语拼音｜语文园地六」那行的小字基线差 0.003，
    # 中缝算出来偏左 0.07），只要求七成的行对得上，其余各行交给 _split_cols 按 0.08 现切
    close = [p for p in ps if abs(p - cut) <= 0.06]
    if len(close) < len(ps) * 0.7:
        return None
    return cut


def _split_cols(rows, cut):
    """行内按跨栏空隙切成左右两段，各自成为一行，并打 _pc（0 左栏 / 1 右栏）。"""
    out = []
    # 页级中线在字表页上会算偏（一上 p108 被「汉语拼音｜语文园地六」那行拉左 0.05），
    # 按中线切会把左栏末字和右栏首字粘成一串（「六七八十8中五风立正」）。
    # 所以再量一个「右栏第一格」的位置：各行落在中线右边的第一个汉字 run 的 x，
    # 取出现次数最多的那个（注音层那串拉丁乱码的起点也在这附近，不能取中位数）。
    starts = []
    for ln in rows:
        rs = sorted(ln["runs"], key=lambda r: r["x"])
        if not rs or rs[-1]["x"] <= cut + 0.05:
            continue                        # 整行都在左栏
        cand = [r["x"] for r in rs
                if r["x"] >= cut - 0.02 and not re.fullmatch(r"[A-Za-z]+", r["t"])]
        if cand:
            starts.append(cand[0])
    tmpl = None
    if starts:
        bins = {}
        for x in starts:
            bins.setdefault(round(x, 2), []).append(x)
        key, grp = max(bins.items(), key=lambda kv: (len(kv[1]), -abs(kv[0] - cut)))
        if len(grp) >= 3:
            tmpl = sum(grp) / len(grp)
    for ln in rows:
        rs = sorted(ln["runs"], key=lambda r: r["x"])
        if not rs:
            continue
        segs, cur = [], [rs[0]]
        for a, b in zip(rs, rs[1:]):
            gap_l, gap_r = a["x"] + a.get("w", 0), b["x"]
            # 中缝正好落在这一对 run 的空当里，也切：一上写字表「…十」与右栏「8 中五风立正」
            # 之间只有 0.07 的缝，净空当那道 0.08 的闸认不出来，整行就横跨两栏读成一串。
            at_cut = gap_l < cut < gap_r and (gap_r - gap_l) >= 0.01
            # 字表页每栏的字是照格子摆的：到了右栏第一格（上下各行对得齐）就该换段，
            # 哪怕那个字紧贴着左栏末字、中间一丝缝都没有。
            on_tmpl = (tmpl is not None and b["x"] >= cut - 0.02
                       and abs(b["x"] - tmpl) <= 0.008)
            if gap_r - gap_l >= 0.08 or at_cut or on_tmpl:
                segs.append(cur)
                cur = [b]
            else:
                cur.append(b)
        segs.append(cur)
        for sg in segs:
            n = dict(ln)
            n["runs"] = sg
            n["x"] = min(r["x"] for r in sg)
            n["w"] = max(r["x"] + r.get("w", 0) for r in sg) - n["x"]
            n["y"] = min(r.get("y", ln.get("y", 0.0)) for r in sg)
            n["_pc"] = 0 if (n["x"] + n["w"] / 2) < cut else 1
            out.append(n)
    return out


_COLS = {"on": False}          # 只有附录字表页（识字表/写字表/偏旁表/笔画表）才切栏

# ── 初中语文（人教 2024，七上–九下）的版面：正文主栏 + 页边旁批 + 页脚双栏注释 ──────────
# 六册正文页同一套版式：正文主栏 x ∈ [0.03, 0.65]，页边旁批从 x≈0.72 起——
# 「他们的神情沉稳而安静。」与旁批「"沉稳而安静"，」在 PDF 里是**同一行的两组 run**，
# 按行读就变成「紧贴在他们身体一"沉稳而安静"，侧的腰鼓」；页脚注释是双栏（缝在 0.49），
# 左栏 a 注释、右栏 b/c 注释，按行读同样连成一句（「…《你我》等。b〔朗润〕明亮滋润。」）。
# 所以在行切分之前，先按 run 的 x 把这三栏分开。
JR_BOOKS = {"chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b"}
JR_GAP = 0.05         # 行内 run 间隙：正常字距 0.024–0.028，正文与旁批之间是 0.09 以上
JR_NOTE_S = 0.016     # 页脚注释字号（正文 0.0187–0.019，注释 0.0141）
JR_NOTE_Y = 0.84      # 页脚注释区起点
JR_NOTE_MID = 0.47    # 页脚注释左右两栏的缝（左栏 0.04–0.49、右栏 0.52–0.94）
JR_ANCHOR_S = 0.013   # 旁批定位字母（a–f 单个小写字母）的字号
JR_AUTHOR_Y = 0.16    # 著者行只在页首这一带（标题下面）
JR_AUTHOR_W = 0.14    # 著者行的宽度上限（居中两三个字）
JR_CLIFF_TOL = 0.05   # 同一页各行的栏缝要落在一条线上，容差
_JR = {"on": False, "light": False}


def jr_is_poem(sec):
    """这一节是诗词课吗 —— 诗词课不走「正文栏 / 旁批 / 页脚注释」三栏，走古诗骨架。

    初中诗词课把两首以上的诗并排两栏排（诗题、诗句、注释各占一栏），三栏剥离会把诗句
    和注释搅成「实主义诗歌的代表诗人…老翁时从洛阳回华州…b〔投〕投宿。」这种碎片。
    判据用标题里的「首」（诗二首、唐诗五首、词四首）与「诵读」（课外古诗词诵读）；
    「诗歌朗诵」「短文二篇」「散文二篇」不含这两个词，不会误进。
    """
    t = sec.get("title") or ""
    return "首" in t or "诵读" in t


def jr_line(ln, runs):
    """同一行只留其中一部分 run → 新行（x/w 按留下的 run 重算）。"""
    out = dict(ln)
    out["runs"] = list(runs)
    out["x"] = min(r.get("x", 0.0) for r in runs)
    out["w"] = max(r.get("x", 0.0) + r.get("w", 0.0) for r in runs) - out["x"]
    return out


def jr_strip(pg_no, pg):
    """初中正文页 → (只剩正文的页, [旁批块, 页脚注释块…])。

    旁批与页脚注释不参与正文合段（它们在教材里是页边批注、页脚注释），单独出 note 块，
    由页面按小字旁批排；正文合段只在正文栏内做，段落才连得通。

    栏缝**每页重新测**，不能写死一条线：g8b p17 的正文在左（到 x=0.65）、旁批在右（0.72 起），
    g8b p18/p19 反过来，旁批是左边那条窄栏（0.04–0.26）、正文在右（0.35 起）。写死 0.66 会把
    后一种页的正文当成旁批切掉一半，读成「好一个安塞腰／好一个安塞腰鼓！鼓！」。
    测法：行内 run 间隙 ≥ JR_GAP 就算一个栏缝候选，同一页有 2 行以上的候选落在同一条线上
    （容差 JR_CLIFF_TOL）才认这条线；认不出就整页当单栏，一行不动。
    """
    foot, rows, cliffs = [], [], []
    for ln in pg.get("lines") or []:
        runs = [r for r in (ln.get("runs") or []) if (r.get("t") or "").strip()]
        # 页脚页码（「44」这种小号纯数字）混在注释行尾，读成「…那步田地。44」
        runs = [r for r in runs
                if not (re.fullmatch(r"\d{1,4}", r.get("t") or "")
                        and (r.get("s") or 1.0) <= JR_ANCHOR_S)]
        if not runs:
            continue
        txt = "".join(r.get("t") or "" for r in runs).strip()
        s = max((r.get("s") or 0.0) for r in runs)
        y = ln.get("y", 0.0)
        if _JR.get("light"):
            # 诗词课的注释就贴在诗句右边的页边（不是页脚），字号比诗句小一档：逐 run 拆出来，
            # 否则读成「观沧海a2018年版）。这是曹操诗《步出」。
            small = [r for r in runs if (r.get("s") or 0.0) <= JR_NOTE_S]
            if small:
                for r in small:
                    foot.append((0, y, r.get("x", 0.0), r.get("t") or ""))
                runs = [r for r in runs if (r.get("s") or 0.0) > JR_NOTE_S]
                if not runs:
                    continue
                txt = "".join(r.get("t") or "" for r in runs).strip()
                s = max((r.get("s") or 0.0) for r in runs)
        # 旁批定位字母（a–f 单个小写、字号 0.011）是「这条旁批管哪一句」的锚点；
        # 「444444444」这类是 PDF 的排版残留 —— 都不是正文
        if re.fullmatch(r"[a-z]{1,3}", txt) and s <= JR_ANCHOR_S:
            continue
        if re.fullmatch(r"[0-9]{3,}", txt):
            continue
        if s <= JR_NOTE_S:
            # 小字行在初中正文页里就是注释 —— 页脚双栏（《春》的 ① ② ③）和页边注释
            # （《从百草园到三味书屋》把整课的词语注释排在正文右栏）用的是同一档字号，
            # 只认页脚那一带会把右栏几十条注释留在正文里，读成「…似乎确凿只有一些野草；
            # a〔确凿〕确实。」
            for r in runs:
                rx = r.get("x", 0.0)
                foot.append((0 if rx < JR_NOTE_MID else 1, y, rx, r.get("t") or ""))
            continue
        rs = sorted(runs, key=lambda r: r.get("x", 0.0))
        if txt.startswith("——"):
            # 课首副标题（「——瞻仰首都人民英雄纪念碑」）：整行留左栏，不参加栏缝切分。
            # 它居中排、末字会越过页内那条正文/旁批的缝（p117 的缝在 0.685，副标题排到 0.717），
            # 一切就把「碑」切进旁批，读成「碑联系“巍峨”“雄伟”…」
            rows.append((dict(ln, _nosplit=True), rs, None))
            continue
        cut = None
        for a, b0 in zip(rs, rs[1:]):
            gap = b0.get("x", 0.0) - (a.get("x", 0.0) + a.get("w", 0.0))
            if gap >= JR_GAP:
                cut = ((a.get("x", 0.0) + a.get("w", 0.0)) + b0.get("x", 0.0)) / 2
                break
        rows.append((ln, rs, cut))
        if cut is not None:
            cliffs.append(cut)
    # 页首著者行：「1 春」标题下面居中的「朱自清」，短、居中、纯汉字。标题行字号更大
    # （0.033 对 0.019），用它和「纯汉字」把「1 春」「诗二首」排除。
    author_txt, author_ln, author_y = None, None, 0.0
    for ln, rs, _c in ([] if _JR.get("light") else sorted(rows, key=lambda t: t[0].get("y", 0.0))):
        if ln.get("y", 1.0) > JR_AUTHOR_Y:
            continue
        t0 = "".join(r.get("t") or "" for r in rs).strip()
        s0 = max((r.get("s") or 0.0) for r in rs)
        if (2 <= len(HAN.findall(t0)) <= 6
                and not re.sub(r"[\u4e00-\u9fff·]", "", t0)
                and 0.36 <= ln.get("x", 0.0) <= 0.60
                and ln.get("w", 1.0) <= JR_AUTHOR_W
                and 0.016 <= s0 <= 0.021):
            author_txt, author_ln, author_y = t0, ln, ln.get("y", 0.0)
            break
    if author_txt:
        # 著者画像/照片下面的图注（「朱自清」「史铁生」）和正文排在同一行：把行首这一段摘掉，
        # 否则读成「…再现场景，朱自清感受大自然的蓬勃生机」「…丰富情感的语史铁生句」。
        cleaned = []
        for ln, rs, c in rows:
            if ln is not author_ln and len(rs) > 1:
                head, ok = [], False
                for r in rs:
                    if not author_txt.startswith("".join(x.get("t") or "" for x in head) + (r.get("t") or "")):
                        break
                    head.append(r)
                    if "".join(x.get("t") or "" for x in head).strip() == author_txt:
                        ok = True
                        break
                if ok and len(head) < len(rs):
                    gap = rs[len(head)].get("x", 0.0) - (head[-1].get("x", 0.0) + head[-1].get("w", 0.0))
                    if gap >= 0.02:
                        rs = rs[len(head):]
            if rs:
                cleaned.append((ln, rs, c))
        rows = cleaned
    bound = None
    if cliffs and not _JR.get("light"):
        # 个别行会多出一个别的空隙（破折号、居中引文），所以不要求所有候选一致，
        # 只找「最密的一簇」：落在 0.05 窗口里候选最多的那一组，至少 2 行才认。
        cs = sorted(cliffs)
        best = []
        for c in cs:
            grp = [x for x in cs if c <= x <= c + JR_CLIFF_TOL]
            if len(grp) > len(best):
                best = grp
        if len(best) >= 2:
            mid = best[len(best) // 2]
            if 0.22 <= mid <= 0.86:
                bound = mid
    main = []
    marg = []
    if bound is None:
        main = [dict(ln, runs=rs) for ln, rs, _c in rows]
    else:
        sides = {False: [], True: []}
        for ln, rs, _c in rows:
            if ln.get("_nosplit"):
                # 课首副标题整行不切，按整体中心归到一侧（不能一律归左：八上 1.4 的旁批
                # 在本页左侧、正文在右侧，副标题中心偏右，硬归左会掉进旁批里）
                lo = min(r.get("x", 0.0) for r in rs)
                hi = max(r.get("x", 0.0) + r.get("w", 0.0) for r in rs)
                sides[(lo + hi) / 2.0 > bound].append((ln, rs))
                continue
            left = [r for r in rs if (r.get("x", 0.0) + r.get("w", 0.0) / 2) <= bound]
            right = [r for r in rs if (r.get("x", 0.0) + r.get("w", 0.0) / 2) > bound]
            for side, part in ((False, left), (True, right)):
                if part:
                    sides[side].append((ln, part))
        char = {k: sum(len("".join(r.get("t") or "" for r in part).strip())
                       for _l, part in v) for k, v in sides.items()}
        if (min(char[False], char[True]) / max(char[False], char[True], 1) >= 0.45):
            # 两栏字数相当 → 是双栏正文（《从百草园到三味书屋》整篇两栏排），不是「正文 + 旁批」。
            # 这时两栏都要留，且按阅读顺序「左栏整列 → 右栏整列」排，否则两句交错读成
            # 「课文，看看小时候的他玩些什么，学什么。」这种把两栏各读半句的残句。
            main = ([jr_line(ln, part) for ln, part in
                     sorted(sides[False], key=lambda t: t[0].get("y", 0.0))]
                    + [jr_line(ln, part) for ln, part in
                       sorted(sides[True], key=lambda t: t[0].get("y", 0.0))])
        else:
            # 字数多的那栏是正文，字数少的是旁批
            main_side = True if char[True] > char[False] else False
            main = [jr_line(ln, part) for ln, part in sides[main_side]]
            marg = [(ln.get("y", 0.0), min(r.get("x", 0.0) for r in part),
                     "".join(r.get("t") or "" for r in part))
                    for ln, part in sides[not main_side]]
    main = [ln for ln in main if (ln.get("runs") or [])]
    out = []
    if author_txt:
        out.append({"kind": "author", "t": author_txt, "segs": [[author_txt, None]],
                    "page": pg_no, "y": round(author_y, 3)})
    for items in (marg, ):
        items = [it for it in items if it[2].strip()]
        if not items:
            continue
        items.sort(key=lambda t: (t[0], t[1]))
        txt = "".join(t for _y, _x, t in items).strip()
        if txt:
            out.append({"kind": "note", "t": txt, "segs": [[txt, None]],
                        "page": pg_no, "y": round(items[0][0], 3), "cl": "marg"})
    if foot:
        parts = []
        for side in (0, 1):
            items = [it for it in foot if it[0] == side and it[3].strip()]
            if not items:
                continue
            items.sort(key=lambda t: (t[1], t[2]))
            parts.append("".join(t for _s, _y, _x, t in items))
        txt = "".join(parts).strip()
        if txt:
            allf = sorted(foot, key=lambda t: (t[1], t[2]))
            out.append({"kind": "note", "t": txt, "segs": [[txt, None]],
                        "page": pg_no, "y": round(allf[0][1], 3), "cl": "foot"})
    return dict(pg, lines=main), out



def page_lines(pg):
    """一页 → 分类后的行列表（去掉页眉、把拼音行并进它下面那行）。"""
    cut = _page_cols(pg) if _COLS["on"] else None
    if cut is None:
        lines = sorted(split_note_columns(pg["lines"]), key=lambda l: l.get("y", 0.0))
    else:
        # 双栏页：切成两栏后「先左栏整列、再右栏整列」，否则「2一二三上5云雨虫山水」
        # 这种左右栏同基线的一行会被连读成「…上5云雨虫山水」，课号全错位。
        lines = sorted(split_note_columns(_split_cols(pg["lines"], cut)),
                       key=lambda l: (l.get("_pc", 0), l.get("_col", 0), l.get("y", 0.0)))
    # 双栏注释拆开后按「先左栏整列、再右栏整列」重排（栏内保持 y 序），接串才接得成一栏
    i = 0
    while i < len(lines):
        if not lines[i].get("_splitnc"):
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].get("_splitnc"):
            j += 1
        lines[i:j] = sorted(lines[i:j], key=lambda l: (l.get("_col", 0), l.get("y", 0.0)))
        i = j
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if is_py_line(ln):
            # 拼音行本身不产出行：它只服务下一行；找不到宿主就丢掉（页眉角标下的孤立拼音）
            if i + 1 < len(lines):
                nxt = lines[i + 1]
                if not is_py_line(nxt) and PY_DY[0] <= nxt.get("y", 0) - ln.get("y", 0) <= PY_DY[1] \
                        and abs(nxt.get("x", 0) - ln.get("x", 0)) < 0.06:
                    py = py_cells(ln)
                    nxt = dict(nxt)
                    nxt["runs"] = list(nxt["runs"])
                    nxt["_py"] = py          # 交给 build_line 用
                    lines[i + 1] = nxt
                    i += 1
                    continue
            i += 1
            continue
        txt = line_text(ln).strip()
        if not txt:
            i += 1
            continue
        y, x = ln.get("y", 0.0), ln.get("x", 0.0)
        ks = {r.get("k") for r in ln["runs"]}
        # 古诗词诵读那 10 页的页顶写「2 送元二使安西」：编号是页眉，后面的题名是诗题。
        # 整行按页眉删掉，这一首就只剩著者行和诗行，题名没有着落。
        m_no = re.match(r"^[0-9０-９]+[\s\u2002\u2003]+([\u4e00-\u9fff·•・]{2,12})$", txt)
        if m_no and y < HEAD_Y and _author_below(lines, i, y):
            ln = dict(ln)
            rs = [r for r in ln["runs"]
                  if not re.fullmatch(r"[0-9０-９\s\u2002\u2003]*", r.get("t") or "")]
            if rs:
                ln["runs"] = rs
                ln["x"] = min(r["x"] for r in rs)
                ln["w"] = max(r["x"] + r.get("w", 0) for r in rs) - ln["x"]
                txt = line_text(ln).strip()
        # 页眉：顶部、纯数字/字母开头且很短（「2 金木水火土」「1 天地人」）；角标「①」单独一行
        # 字表页例外：那里顶上的「11 小桥流柳14 冰自行车」是课号 + 生字，正好也短到 14 字，
        # 按页眉删就把第 11、14 两课的字整行丢掉了。
        if not _COLS["on"] and y < HEAD_Y and re.match(r"^[0-9０-９a-zA-Z]+", txt) and len(txt) <= 14:
            i += 1
            continue
        # 页眉的「阅读」/「阅读11」和页脚页码「50」「51」：它们不跟正文同基线，
        # 却被跨页续文拼进段落，读出来是「50木桥前，没腿深的水里……」。只有真正跑出
        # 版心外的（y<0.02 / y>0.96）短行才算带子——三上标题下那行「老屋总也倒」
        # 也在 y=0.075 的左栏小字里，按 0.16 的页眉带筛就把课文引子删掉了。
        if (y < 0.02 or y > 0.96) and len(txt) <= 6 and not re.search(r"[，。！？；：、“”‘’…—（）]", txt) \
                and not _author_below(lines, i, y):
            i += 1
            continue
        if set(txt) <= set("①②③④⑤⑥⑦⑧⑨⑩ "):
            i += 1
            continue
        # 纯标点行：五下「书法欣赏」那页印了一整行「。，。，。，」当笔画范字，
        # 没有汉字，留下来会被 join_pages 拼到下一段开头，读成「。，。，4制定…」。
        if re.fullmatch(r"[，。！？；：、…—·（）“”‘’《》\s]+", txt):
            i += 1
            continue
        if ks == {"note"} and len(txt) <= 3 and txt.strip() in "①②③④⑤⑥⑦⑧⑨⑩":
            i += 1
            continue
        i += 1
        ln = dict(ln)
        ln["_txt"] = txt
        ln.setdefault("_py", None)
        out.append(ln)
    # 旁批：贴在左右页边的眉批小字（三上「预测」单元整课都是）。它字号比正文小一档、
    # 行宽窄、贴着栏边。不标出来的话，它会被当成段落的下一行并进正文——
    # 「…一个小小的声音在它门」+「祥，它应该会答」+「暴风雨，我找不到…」。
    #
    # 判定按「段」而不是按「行」：同一句旁批折成三行时，行宽与行首 x 都随行内容浮动，
    # 逐行判就会出现「第一行算眉批、后两行算脚注」——二下 3.2 的「结合第一自然段，我」
    # 留在正文里当灰字，「知道了“孤单”的意思。」（下一行，只是宽了 0.017）却跑去了节末，
    # 一句话被劈在页面两头。所以先把贴边的候选小字按 x 区间重叠接成段，再对整段定性，
    # 整段一起 keep 或一起不 keep。
    sizes = [r["s"] for ln in out for r in ln["runs"] if r.get("k") == "text" and r.get("s")]
    ms = 0.0
    if sizes:
        sizes.sort()
        ms = sizes[len(sizes) // 2]

    def _small(ln):
        s = max((r.get("s") or 0) for r in ln["runs"]) or 0.0
        x, w, y = ln.get("x", 1.0), ln.get("w", 1.0), ln.get("y", 0.0)
        # 题目行（「读一读。」「连一连。」）本来就短、字号也小，左页边放宽 y 下限后
        # 一上 4.4 那条任务行被吞成旁批了。只在放宽的那一小段窗口里排除题目行，
        # 别的行判据一概不动（放开整条判据会把题目行从旁批里整体捞出来，
        # 顺带把「朗读课文。背诵课文。」和下面的「读一读，记一记。」并成一块）。
        if x <= 0.13 and 0.02 <= y < 0.04 and TASK.match(ln.get("_txt", "").strip()):
            return False
        # y 放到 0.97：贴栏边的眉批常一直排到页面下沿（二下 3.2 的「…我还能说几个」
        # 第三行在 y=0.96）。真正的页脚页码在 textlayer 已按「贴边 + ≤6 字 + 无标点」丢掉，
        # 这里还有段级「首行 y ≤ 0.92」把纯页脚挡在外面。
        # 字号只做「比正文小一档」的粗筛（0.9×median）：三上的旁批是 0.85、二下的是 0.58，
        # 收紧到 0.72 会把三上整单元的旁批挤回正文。宁滥勿缺——真眉批漏了会并进正文句子，
        # 多收一条只是多一段小灰字。
        # y 的下限对左页边放宽到 0.02：五下 5.3 那句旁批从页顶 0.026 就开始排
        # （「容容的动作、/神态和她忍不住/告诉“我”的话，/突显了她的可爱。」），
        # 卡在 0.04 会让它四行各自成块、还全被当成脚注挪到节末。
        if x <= 0.13 and 0.02 <= y <= 0.97:
            return bool(ms) and s <= ms * 0.9 and w <= 0.30
        return (bool(ms) and s <= ms * 0.9 and w <= 0.30 and 0.04 <= y <= 0.97
                # 左栏仍卡在 0.13：正文左对齐的短句（二下 3.2「读一读，记一记。」x=0.084）
                # 就贴在这儿，放宽到 0.22 会把习题第三小题从 task 块里揪出来当眉批。
                and (x <= 0.13 or x >= 0.60))

    def _footnote(ln):
        # 页脚的「本文作者××，选作课文时有改动」也是小字贴边，但它是脚注（该去节末），
        # 不是眉批。按开头认，比按 y 认稳（三上末尾那条眉批爬到 y=0.89 了）。
        return bool(re.match(r"^本文(作者|是自编|选自|节选|改编)", ln.get("_txt", "")))

    for ln in out:
        ln["_bubble"] = False
    groups, cur = [], None
    for ln in sorted([ln for ln in out if _small(ln)],
                     key=lambda l: (l.get("x", 0) + l.get("w", 0) / 2 >= 0.5, l.get("y", 0))):
        if cur:
            prev = cur[-1]
            h = max(prev.get("h") or 0.02, ln.get("h") or 0.02) or 0.03
            overlap = (min(prev.get("x", 0) + prev.get("w", 0), ln.get("x", 0) + ln.get("w", 0))
                       - max(prev.get("x", 0), ln.get("x", 0)))
            if overlap > 0.005 and 0.8 <= (ln.get("y", 0) - prev.get("y", 0)) / h <= 4.0:
                cur.append(ln)
                continue
        cur = [ln]
        groups.append(cur)
    for g in groups:
        if _footnote(g[0]):
            continue
        floor = 0.02 if g[0].get("x", 1.0) <= 0.13 else 0.05
        if not floor <= g[0].get("y", 0) <= 0.92:
            continue
        # 古诗词诵读单元的「注释」栏也长这样（贴右页边、小字、窄列），但它该去节末注区，
        # 不是眉批。按标号认：一段里带两个以上圈码或「〔」就是注释。
        txt = "".join(ln.get("_txt", "") for ln in g)
        if len(re.findall(r"[①②③④⑤⑥⑦⑧⑨⑩]", txt)) >= 2 or txt.count("〔") >= 2:
            continue
        if sum(ln.get("w", 0) for ln in g) / len(g) <= 0.30:
            for ln in g:
                ln["_bubble"] = True
    return out


def line_obj(ln):
    """分类过的行 → 带拼音的正文行对象。"""
    chars = line_chars(ln)
    gaps = word_gaps(ln)
    plain = "".join(ch for ch, _ in chars)
    # run 末尾挂着全角空白的词表行（二上园地四「白色／雪白／米白／奶白」那种一个 U+2003
    # 当词间隔的排法）：净空当量出来往往只有一两处，`word_gaps` 的 1.2 字宽闸只认出一半，
    # 剩下的词仍旧粘在一起。`spaced_seps` 自带「整行纯汉字 + ≥2 处间隔 + 至少三条且都
    # 不超过 5 字」几道闸，认出来的比 `word_gaps` 全，才换用它。
    seps = [(k, 1.0) for k in spaced_seps(ln, re.sub(r"\s", "", plain))]
    if len(seps) > len(gaps):
        gaps = seps
    cols = ln.get("_cols") or []
    if cols:
        # 按列摆开的词表（`col_seps`）：词距在几何上根本没有净空当，只能按列心换算成
        # 字符位置。run 顺序即 chars 顺序，累加 run 文本长度就得到列心落在第几个字。
        idxs, n = [], 0
        for r in sorted(ln["runs"], key=lambda x: x.get("x", 0.0)):
            if r.get("k") == "pinyin":
                continue
            if n and any(abs(r.get("x", 0.0) - c) < 0.012 for c in cols[1:]):
                idxs.append(n)
            # 累加的是 chars 的长度：`\u2002\u2003` 这类填充会被 FILL 剥掉、不进 chars，
            # 按 run 原文长度累加会让列心位置整体后移（第一版就是这么错开的）
            n += len(FILL.sub("", r.get("t") or ""))
        if len(idxs) >= len(cols) - 1:
            # 行里本来就印着全角空格的（二上这页第 2、3 行），列心上会再撞一次：
            # 前一个字符已经是空白就跳过，别排出两个连着的全角空格
            idxs = [k for k in idxs if 0 < k <= len(chars) and not chars[k - 1][0].isspace()]
            # 和已有的间隔取并集，不覆盖——旧的那些是 `spaced_seps` 认出来的，可能比列心全
            gaps = sorted(set([k for k, _ in gaps]) | set(idxs))
            gaps = [(k, 1.0) for k in gaps]
    items = []
    if gaps:
        # 按间隔把这一行切成几段，量每段几个字：段段单字是「生字条」（逐字等距排），
        # 段段两三字才是词表。这个量要在插入全角空格之前算。
        start = 0
        for idx, _ in gaps:
            items.append(idx - start)
            start = idx
        items.append(len(plain) - start)
    if gaps and is_glyphish(re.sub(r"\s", "", plain)):
        # 词表/成语表：把词条之间的宽空白写成全角空格，一块里几条词就分得开
        # （「摇头晃脑　披头散发　张牙舞爪　提心吊胆」）。正文不动：它的宽空白是版面对齐，
        # tidy_section 里也会把非生字行的全角空格清掉。
        for idx, _ in sorted(gaps, reverse=True):
            if 0 < idx <= len(chars):
                chars.insert(idx, ("\u3000", chars[min(idx, len(chars) - 1)][1]))
    han_idx = [k for k, (ch, _) in enumerate(chars) if HAN.match(ch)]
    pys = ln.get("_py") or []
    mapping = align([chars[k] for k in han_idx], pys) if pys else {}
    py_of = {han_idx[k]: p for k, p in mapping.items()}
    segs, buf = [], ""
    for k, (ch, _) in enumerate(chars):
        py = py_of.get(k)
        if py:
            if buf:
                segs.append([buf, None])
                buf = ""
            segs.append([ch, py])
        else:
            buf += ch
    if buf:
        segs.append([buf, None])
    t = "".join(s for s, _ in segs)
    ks = {r.get("k") for r in ln["runs"]}
    bubble = bool(ln.get("_bubble"))
    kind = "note" if (ks == {"note"} or bubble) else "body"
    h = line_h(ln)
    if kind == "body" and h >= BIG_H:
        kind = "big"
    obj = {"t": t, "segs": segs, "h": h, "x": ln.get("x", 0.0), "w": ln.get("w", 0.0),
           "y": ln.get("y", 0.0), "kind": kind}
    if "_col" in ln:                 # 双栏注释拆出来的行：第几栏，供 group_rows 重排
        obj["_col"] = ln["_col"]
    if "_pc" in ln:                  # 整页切栏后这一行属左栏(0)/右栏(1)，见 _split_cols
        obj["_pc"] = ln["_pc"]
    if ln.get("_trow") is not None:  # 表格里的一行：单元格文字，见 table_marks
        obj["_trow"] = ln["_trow"]
        obj["_tid"] = ln.get("_tid")
        obj["_tcols"] = ln.get("_tcols")
    if ln.get("_tdrop"):             # 这一排已并进上一行的表格行
        obj["_tdrop"] = True
    if bubble:
        obj["keep"] = True     # 旁批留在原位，不跟脚注一起挪节末
    if gaps:
        obj["spread"] = len(gaps)     # 行内词条间隔数，见 word_gaps()
        obj["spread_items"] = items   # 每段几个字：段段单字是生字条，两三字才是词条
    return obj


NOTE_START = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩]")

# 园地栏目名（与 section_page._TX_LABELS 同一份口径）。这类词在文本层就是 4 个互不相同的
# 汉字、没有标点，正好落在「生字表」那条判据里；不放进来就会被当生字条排成 34px 大字，
# 教材的栏目骨架反而被放大得比正文还抢眼。判成 note 后由 section_page 排成栏目名样式。
YARD_LABELS = frozenset("""
识字加油站 字词句运用 词句段运用 日积月累 书写提示 我的发现 展示台 交流平台
初试身手 习作例文 口语交际 快乐读书吧 阅读链接 资料袋 拓展活动 和大人一起读
语文园地 综合性学习 古诗词诵读 识字表 写字表 习作
""".split())

SENT_PUNCT = re.compile(r"[，。！？；：、…—（）“”‘’《》]")

# 只剩符号的行：并行清单项的「◇」「◎」、分栏留下的控制符。这类行接成一串只会得到
# 「◇◇◇◇」，所以 note 接串要绕开它们。
SYMBOL_ONLY = re.compile(r"^[◇◎●○※\s\u0007\u2002\u2003\u2009]+$")


def _symbol_only(t: str) -> bool:
    return bool(SYMBOL_ONLY.match(t or ""))


def _plain(t: str) -> str:
    return re.sub(r"\s", "", t or "")


def is_glyphish(t: str) -> bool:
    """整行只有汉字、没有标点、4 字以上 —— 教材把本课生字横排一遍就是这样。

    比的是「一行像不像字表」，不是句子：句子总有标点或虚词连着。
    判出来要**先断开**，否则它会被并进下面那道题（「……耀肢整按照故事的发展顺序，说说……」）。
    """
    s = re.sub(r"\s", "", t)
    han = HAN.findall(s)
    if len(han) < 4 or len(han) != len(s):
        return False
    # 田字格示范「了了了子子子」也是整行纯汉字，但那是同一个字连排三遍，
    # 不是字表。这里先挡掉，否则它绕过 is_drill 直接变成生字行。
    return not re.search(r"(.)\1\1", s)


def word_gaps(ln):
    """这一行里「词与词之间」的宽空白 → [(空前的字数, 空白宽度/字宽)]。

    教材排词表、成语表时用两三个半角空格把词条隔开（三上园地一
    「摇头晃脑　披头散发　张牙舞爪　提心吊胆」一行里就有三处约 1.5 字宽的空白），
    PDF 文本层把它们落成一串空白 run。正文句子整行是连续排的，不会有这种空隙，
    所以「行内有 1.2–3.5 字宽的空白」是「这行是并列的几个词条」的硬证据。

    **行内还有一道 ≥3.5 字宽的空白时返回空**：那不是词表，是多栏表格/课表被按 y
    合成了一行（一上园地三的课程表、p109 的笔画名称表、p110 的偏旁表），
    拆栏是另一件事，这里一律不碰，保持它们原来的样子。
    """
    rs = [r for r in sorted(ln["runs"], key=lambda r: r.get("x", 0.0)) if r.get("k") != "pinyin"]
    ws = []
    for r in rs:
        t = FILL.sub("", r.get("t") or "")
        if t:
            ws.extend([r.get("w", 0.0) / len(t)] * len(t))
    if not ws:
        return []
    ws.sort()
    cw = ws[len(ws) // 2]
    if not cw:
        return []
    gaps, prev, n = [], None, 0
    for r in rs:
        t = FILL.sub("", r.get("t") or "")
        if not t:
            continue
        if prev is not None:
            gaps.append(((r.get("x", 0.0) - (prev.get("x", 0.0) + prev.get("w", 0.0))) / cw, n))
        n += len(t)
        prev = r
    if any(g > 3.5 for g, _ in gaps):
        return []
    return [(k, round(g, 2)) for g, k in gaps if 1.2 <= g <= 3.5]


SPC_CH = "\u0020\u00a0\u2002\u2003\u2009\u200a"


def run_seps(ln):
    """行内「词与词之间」的空白，按 **run 边界** 认 → [(空前的字数, 空白/字宽)]。

    和 `word_gaps` 分工不同：那个量 run 之间的**净空当**，够 1.2 字宽才算词间隔。
    可教材排词表常用一个全角空白（约 1.0 字宽），而且这个空白常常就挂在前一个 run 的
    末尾（「从前\\u2003」+「喜鹊」），两个 run 紧贴、净空当是 0，按宽度永远量不出来——
    二上园地四的「白色／雪白／米白／奶白」就是这么滚成一句的。这里改认「前一个 run 的
    文本以空白结尾」：那是印出来的词间隔本身，不是版面对齐留下的填充。

    只在 run 边界上断，绝不切 run 内部：词表里也有词被 PDF 拆进两个 run
    （「从」+「前喜鹊」），按空白断不会切到词中间，也就不会切出「从前　喜　鹊」。

    行内还有一道 >3.5 字宽的空白时返回空：那是多栏表格/课表（一上 9.3 笔画名称表、
    9.4 偏旁表）被按 y 合成了一行，拆栏是 `table_marks` 的事，这里不碰。
    """
    rs = [r for r in sorted(ln.get("runs") or [], key=lambda r: r.get("x", 0.0))
          if r.get("k") != "pinyin"]
    ws = []
    for r in rs:
        t = r.get("t") or ""
        # 字宽只拿「末尾不是空白」的 run 估：run 的 w 含尾随空白，拿它除字数会把
        # 「从前\u2003」算成 3 个字宽，后面所有间隔跟着缩水。
        if t and t[-1] not in SPC_CH:
            ws.extend([r.get("w", 0.0) / len(t)] * len(t))
    if not ws:
        return []
    ws.sort()
    cw = ws[len(ws) // 2]
    if not cw:
        return []
    out, n, prev = [], 0, None
    for r in rs:
        t = FILL.sub("", r.get("t") or "")
        if not t:
            continue
        if prev is not None:
            pt = prev.get("t") or ""
            gap = (r.get("x", 0.0) - (prev.get("x", 0.0) + prev.get("w", 0.0))) / cw
            if gap > 3.5:
                return []
            if (pt and pt[-1] in SPC_CH) or gap >= 0.95:
                out.append((n, round(max(gap, 0.0), 2)))
        n += len(t)
        prev = r
    return out


def spaced_seps(ln, plain):
    """这一行该在哪儿落全角空格 → 下标列表（词表用）。

    只在「整行纯汉字、≥4 字」（`is_glyphish`：教材把并列词条横排就是这个样子）时启用，
    再加两条闸，宁可放过不要错切：
      · ≥2 处间隔——一处多半是生字条/田字格之间的间隙，不是词表；
      · 分出来的条目里至少两条是两字以上——否则那是生字条「天　地　人」的节律。
    """
    if not is_glyphish(plain):
        return []
    seps = run_seps(ln)
    if len(seps) < 2:
        return []
    idxs = [k for k, _ in seps]
    items, start = [], 0
    for k in idxs:
        items.append(plain[start:k])
        start = k
    items.append(plain[start:])
    items = [s for s in items if s]
    if len(items) < 3:
        return []
    # 条目长度要像词，不能像句子：一行里出现 6 字以上的条目，多半是「词表 + 本课生字条」
    # 被并进了同一行（二下园地三「…合唱团」后面跟着「识组文」这种），切开只会把
    # 生字条尾巴拖进词表，整页更乱。这类一律放过，留原样。
    if max(len(s) for s in items) > 5:
        return []
    if sum(1 for s in items if len(s) >= 2) < max(2, int(0.8 * len(items))):
        return []
    return idxs


def col_seps(lines):
    """「按列摆开的词表」：文本层没给词间隔，靠列心对齐补上全角空格。

    二上园地三「识字加油站」那九宫格就是这种：三行三列
    「弹钢琴 练舞蹈 唱京戏／画图画 捏泥人 下围棋／荡秋千 滚铁环 滑滑梯」，
    可词与词之间在文本层里**没有空白 run、也没有净空当**（前一个 run 的 w 直接把
    那格空白吃进去了，`琴` 的 w 是 `钢` 的两倍），于是读成「弹钢琴练舞蹈唱京戏」，
    第三行还因为只有一处 　 而被当成生字条接了下一行。这里不看空白，看**列心**：
    同一个词表里，每行的第 1/2/3 个词都起在同一条竖线上。

    门槛（宁可漏，不能把正文按列劈开）：
      · 连续 ≥3 行、字号一致（同一词表字号固定）、行首 x 相同；
      · 每行至少 2 个 run，且**每行都在同样 ≥3 个列心上各有一个 run**；
      · 列心聚类（<0.02 并作一条）里出现 ≥3 次的才算列，列间距 ≥1.2 字宽；
      · 组内任一行已经拆出 ≥3 格（那是 `table_marks` 的活）就整组放过；
      · 行内像句子（有标点）也放过。
    """
    rows = [ln for ln in lines if ln.get("runs")]
    # 只有「一行好几个 run」的行才可能是一列一个词；单 run 的小字（旁批、图注）不算，
    # 也不许它们把上面三行词表的连续性打断（二上 p35 右栏那两行气泡字就夹在中间）。
    cand = [ln for ln in rows if len(ln["runs"]) >= 2
            and not TABLE_PUNCT.search("".join(r.get("t") or "" for r in ln["runs"]))]
    if len(cand) < 3:
        return lines

    def size_of(ln):
        ss = [r.get("s") or 0.0 for r in ln["runs"] if r.get("s")]
        return round(sum(ss) / len(ss), 4) if ss else 0.0

    def txt(ln):
        return "".join(r.get("t") or "" for r in ln["runs"])

    groups, cur = [], []
    for ln in sorted(cand, key=lambda x: x.get("y", 0.0)):
        if cur:
            p = cur[-1]
            h = p.get("h") or (p["runs"][0].get("h") or 0.03)
            if (abs(size_of(ln) - size_of(p)) <= 1e-4
                    and abs((ln["runs"][0].get("x", 0.0)) - (p["runs"][0].get("x", 0.0))) <= 0.012
                    and ln.get("y", 0.0) - p.get("y", 0.0) <= 2.2 * max(h, 0.02)):
                cur.append(ln)
                continue
        if len(cur) >= 3:
            groups.append(cur)
        cur = [ln]
    if len(cur) >= 3:
        groups.append(cur)

    out = []
    patched = {}
    for g in groups:
        if any(len(_table_cells(ln)) >= 3 for ln in g):
            continue
        if any(TABLE_PUNCT.search(txt(ln)) for ln in g):
            continue
        if any(len(ln["runs"]) < 2 for ln in g):
            continue
        # 同一张词表每格等宽，行字数一样；行字数不齐的多半是「偏旁＋例字」那种多栏表，
        # 该走 `table_marks` 或人工补，这里一律放过
        if len({len(re.sub(r"\s", "", txt(ln))) for ln in g}) > 1:
            continue
        xs, ss, steps = [], [], []
        for ln in g:
            prev = None
            for r in ln["runs"]:
                x = r.get("x", 0.0)
                if not any(abs(x - c) < 0.02 for c in xs):
                    xs.append(x)
                if r.get("s"):
                    ss.append(r["s"])
                if prev is not None and 0.01 < x - prev < 0.08:
                    steps.append(x - prev)
                prev = x
        # 一个字的步进不能拿字号 `s` 折算（同一个 s 在不同册是 1.6/2.1 倍的关系），
        # 用组内相邻 run 起点的中位步进最稳
        steps.sort()
        charw = steps[len(steps) // 2] if steps else ((sum(ss) / len(ss) * 1.25) if ss else 0.024)
        cw = charw * 1.25
        # 列心不能靠「几行都在这个 x 上有 run」来认：词内逐字也各占一条竖线
        # （二下「华夏儿女」四个字四个 run 在四行里全对得上，按 x 认会切成
        # 「华夏儿／女／炎黄子孙」）。认列的凭证只有一个——**这里真有一个词距**：
        # 每一行在这个 x 上，紧挨着的左边那个 run 要么本身是空白 run，
        # 要么 w 比它自己的字数宽了半个字以上（词距被前一个 run 的包围盒吃进去了，
        # 二上 p35 的 `琴` w 是 `钢` 的两倍就是这么来的）。
        def ends_at(ln, c):
            for r in ln["runs"]:
                if abs(r.get("x", 0.0) + (r.get("w") or 0.0) - c) > 0.012:
                    continue
                t = FILL.sub("", r.get("t") or "")
                if not t.strip():
                    return True       # 印刷的空白 run
                if (r.get("w") or 0.0) >= (len(t) + 0.45) * charw:
                    return True       # 尾随空白被吃进包围盒
            return False

        first = min(r.get("x", 0.0) for ln in g for r in ln["runs"])
        cols = [first]
        for c in sorted(xs):
            if c - cols[-1] < 3.0 * cw:
                continue
            if not all(any(abs(r.get("x", 0.0) - c) < 0.012 for r in ln["runs"]) for ln in g):
                continue
            if not all(ends_at(ln, c) for ln in g):
                continue
            cols.append(c)
        if len(cols) < 3:
            continue
        if any(not all(any(abs(r.get("x", 0.0) - c) < 0.012 for r in ln["runs"]) for c in cols)
               for ln in g):
            continue
        for ln in g:
            # 不能在这里塞一个假 run：`_split_cells` 按「run 间净空当」拆格，而这里
            # 前一个词的最后一个 run 的 w 已经把词距吃进去了（`琴` 的 w 是 `钢` 的两倍），
            # 插进去的空格落回同一个格子，`run_seps` 照样看不见。所以只把列心记在行上，
            # 由 `line_obj` 翻译成字符位置上的词间隔（和 `word_gaps` 同一套走法）。
            patched[id(ln)] = cols
    for ln in lines:
        if id(ln) in patched:
            one = dict(ln)
            one["_cols"] = patched[id(ln)]
            out.append(one)
        else:
            out.append(ln)
    return out


def pull_side_notes(rows):
    """右栏是注释栏的页：把那一栏整体挪到本页末尾，并让它进节末的注区。

    三上 2.1《古诗三首》的版式是「左栏诗、右栏注释」：右栏从 y=0.18 一直排到 0.34，
    和左栏诗行同一个 y 段，按 y 排序读出来就是「望洞庭 / 注释 / 庭庭 / [唐]刘禹锡 /
    湖光秋月… / 里喻指洞庭湖中的君山。」——诗题与著者行被注释劈开，注释又插在诗中间。
    教材上这一栏就在页面右下方，读者本来就顺着「诗读完再看注」的次序。

    起点要有个**锚**：右栏里有一行就是栏名「注释」（x ≥ 0.5）。没有这个锚的页不动——
    右页边的眉批（三上预测单元那种）也是「右边一栏、小字」，但它要贴着它批的那一段，
    不能一起挪走。认到锚之后，把该栏 y 从锚往下、x ≥ 0.5 的 note 行全部挪到页末，
    并把 `keep` 清掉（它们是注释不是眉批），交给 `tidy_section` 统一收到节末注区。
    另要求左边确实有一整栏正文（≥3 行、右边界 ≤0.52），通栏正文页不进来。
    """
    anchor = [r for r in rows
              if r.get("kind") == "note" and r.get("x", 0.0) >= 0.5
              and re.sub(r"\s", "", r["t"]) in ("注释", "注解", "注")]
    if not anchor:
        return rows
    y0 = min(r.get("y", 0.0) for r in anchor)
    col = [r for r in rows
           if r.get("kind") == "note" and r.get("x", 0.0) >= 0.5
           and r.get("y", 0.0) >= y0 - 0.02 and r["t"].strip()]
    left = [r for r in rows if r.get("kind") in ("body", "big", "verse")
            and r.get("x", 0.0) <= 0.45
            and r.get("x", 0.0) + r.get("w", 0.0) <= 0.52]
    if len(col) < 2 or len(left) < 3:
        return rows
    ids = {id(r) for r in col}
    rest = [r for r in rows if id(r) not in ids]
    out = []
    for r in sorted(col, key=lambda r: r.get("y", 0.0)):
        r = dict(r)
        r.pop("keep", None)          # 是注释，不是眉批：让 tidy_section 收到节末
        out.append(r)
    return rest + out


def is_glyph_row(rows, i):
    """这一行是不是教材把本课生字横排一遍的「生字条」。

    只在 is_glyphish 之上再加三条，都来自「生字条不长在句子里」这个事实：

    1. **园地栏目名不算**（`YARD_LABELS`）。「识字加油站」「日积月累」也是 4 字纯汉字、
       字字不同，会被当成生字表放大成 34px；它其实是栏目名，该按小灰字 + 竖条排。
    2. **行内带词间隔 → 一定是并列的词条**（`word_gaps`）。三上园地一那两行成语
       「摇头晃脑　披头散发　张牙舞爪　提心吊胆」，行内三处 1.5 字宽空白，本来就不是
       一句话；但下面紧接的「怎样朗读能更好地表达句子的意思？」带标点，按第 3 条会被
       判成「这句问话的上半截」，八条成语就这么并进了题干，读成
       「说说你的发现。摇头晃脑披头散发……怎样朗读……」。
    3. **紧跟一句带标点的话、且左对齐同一栏 → 不是生字条，是那句话的上半截。**
       文本层把「乌鸦看见旁边有许多小石」折在上一行、「子，想出办法来了。」折在下一行，
       上行恰好 11 个互不相同的汉字，就被放大成生字行，句子从中间断开。
       判据用「下一行有标点」而不是「下一行是不是汉字」：词表、田字格示范排在一起时
       下一行也没有标点（「星期一星期二…」/「语文语文数学…」），那两类不该动。
       一年级那几页是短行排版（「乌鸦看见旁」/「边有许多小石」/「子，想出办法」/「来了。」），
       标点可能落在第三行，所以往下看两行，逐行都要接着（行距、左边界一致）。
    """
    r = rows[i]
    plain = re.sub(r"\s", "", r["t"])
    if not is_glyphish(plain):
        return False
    if plain in YARD_LABELS:
        return False
    if r.get("spread"):
        # 行内带词间隔：并列的几个词条，本来就不是一句连着的话（见第 2 条）。
        return True
    prev = r
    k, steps = i + 1, 0
    # 只沿同一层的正文行往下看，跳过挂在页边的旁批（`keep`，按段聚成一串的那种）。
    # 旁批常与正文行几乎同 y（五下《我的朋友容容》0.606 vs 0.609），一步踩到旁批上，
    # 真正的下一行就过不了行距判据，句子被当成生字条。只跳旁批、不跳所有 note：
    # 古诗的「[宋] 叶绍翁」这类小字著者行也是 note，跳过它就会一路怼到诗行上去。
    while k < len(rows) and steps < 2:
        nxt = rows[k]
        k += 1
        if nxt.get("keep"):
            continue
        h = max(prev["h"], nxt["h"]) or 0.03
        dy = (nxt["y"] - prev["y"]) / h
        # 下一行只会往左退（段首缩进那行 x 偏右，续行回到栏左），不会更靠右；
        # 用「x ≤ 本行 x」而不是「x 相差很小」，否则「乌鸦看见旁」（x=0.182，
        # 是缩进的段首）与它下面 0.079 起的续行会被当成两处不同的东西。
        if not (0.9 <= dy <= 2.1 and nxt["x"] <= r["x"] + 0.02):
            break
        # 下面这行要是以栏目/清单符号开头（「◇课文说被青苔包裹的……」），那它跟本行
        # 是两件并列的东西，不是这半句话的后半截，到此为止。
        if nxt["t"].lstrip()[:1] in "◇◎●○※":
            break
        if SENT_PUNCT.search(nxt["t"]):
            return False
        prev = nxt
        steps += 1
    return True


# ── 古诗页骨架：诗题 / 著者行 / 诗行 ──────────────────────────────────────
# 「[唐]王维」这类小字著者行是古诗页唯一稳的骨架标记：诗题在它上一行、诗行在它下面。
# 没有这个标记，三件事同时出错：诗题那 2–7 个互不相同的汉字落进「生字条」判据被放大成
# 34px（「望天门山」「饮湖上初晴后雨」）；两三个字的诗题（「鹿柴」「咏鹅」）因为
# 「三字以内碎片」被整块删掉；著者行自己又会被并进首句，读成「[唐]王维空山不见人」。
DYNASTY = frozenset("先秦 秦 汉 魏 晋 隋 唐 五代 宋 元 明 清 近代 现代 当代".split())
AUTHOR = re.compile(r"^[\[〔【]\s*([\u4e00-\u9fff]{1,3})\s*[\]〕】]\s*([\u4e00-\u9fff]{2,4})$")
VERSE_PUNCT = re.compile(r"[，。？！；、]")
TITLE_EXTRA = "·•・"
# 诗题里的括注与注释序号：「四时田园杂兴（其二十五）」「观书有感（其二）」「雪梅①」。
# 这些都不算「诗题里混进了别的字」，先剥掉再数汉字。
TITLE_NOTE = re.compile(r"（[^（）]{1,8}）|\([^()]{1,8}\)|[①②③④⑤⑥⑦⑧⑨⑩]")
# 课后题符号（◇读一读、◎口语交际）和词表里的全角空格：诗行/诗题里都不该出现
MARK_LINE = re.compile(r"[◇◎★☆◆■□●○\u3000]")


def is_author_row(t: str) -> bool:
    m = AUTHOR.match(_plain(t))
    return bool(m and m.group(1) in DYNASTY)


def work_title(t: str):
    """这行是不是诗题：2–12 个汉字（允许「·」和「（其一）」这类括注），别的一概不认。"""
    plain = TITLE_NOTE.sub("", _plain(t))
    n_han = len(HAN.findall(plain))
    if not 2 <= n_han <= 12:
        return None
    if re.sub(r"[\u4e00-\u9fff%s]" % TITLE_EXTRA, "", plain):
        return None
    return plain


def poem_marks(rows):
    """给古诗页的行标角色：诗题 work、著者行 author、诗行 verse。

    只认「[朝代]姓名」这种行，其余页一行都不动。候选行按 **y 排序**取，不按 PDF 行序：
    文本层里注释栏的行常插在诗题与著者行之间（p84 的「鹿柴」后面紧跟「注释」和
    「①〔鹿柴〕…」，著者行排在第 7 行），按行序往上找只会撞到注释栏。
    诗题认「同栏、紧挨上面、2–12 个纯汉字」；诗行认「同栏、行距 0.9–2.2 倍、带标点或
    5 字以上」，认到第一行不合规就停——宁可少收一行诗，也不把下一首诗的诗题并进来。
    """
    for i, r in enumerate(rows):
        if r.get("keep") or r["kind"] not in ("body", "big") or not is_author_row(r["t"]):
            continue
        # 旁批（keep）也要在候选里：词的小序折行常被标成旁批（六下《浣溪沙》
        # 「溪水西流。」x=0.089、小字、贴左边），不收进来诗就被它截成两截。
        band = [p for p in rows
                if p is not r and abs(p["x"] - r["x"]) <= 0.22
                and HAN.search(_plain(p["t"]))]
        work = None
        above = sorted([p for p in band if p["y"] < r["y"] - 0.002], key=lambda p: -p["y"])
        if above:
            p = above[0]
            h = max(p["h"], r["h"]) or 0.03
            if (p["kind"] in ("body", "big") and 0.6 <= (r["y"] - p["y"]) / h <= 2.6
                    and work_title(p["t"])):
                work = p
        verse, prev, skips = [], r, 0
        for n in sorted([p for p in band if p["y"] > r["y"] + 0.002], key=lambda p: p["y"]):
            if len(verse) >= 12:
                break
            if n["kind"] != "body":
                # 词的小序常比正文小一档排（六下《浣溪沙》「游蕲水清泉寺，寺临兰溪，」
                # 折下来的「溪水西流。」就是小字），当注释跳过，别把词掐成两截。
                if (n["kind"] == "note" and skips < 2
                        and not NOTE_START.match(n["t"].strip())):
                    # 折下来的那一截（六下「溪水西流。」）就是上一句诗的后半截：
                    # 上一行还停在逗号上、这行小字又占着「下一行」的位置，就接回去。
                    if verse and re.search(r"[，：；、]$", verse[-1]["t"].rstrip()):
                        verse[-1]["segs"] = list(verse[-1]["segs"]) + [[s2, p2] for s2, p2 in n["segs"]]
                        verse[-1]["t"] += n["t"]
                    skips += 1
                    prev = n          # 它占着「下一行」的位置，行距要从它往下算
                    continue
                break
            h = max(prev["h"], n["h"]) or 0.03
            if not 0.9 <= (n["y"] - prev["y"]) / h <= 2.2:
                break
            plain = _plain(n["t"])
            n_han = len(HAN.findall(plain))
            if n_han < 3:
                break
            if not (VERSE_PUNCT.search(plain) or n_han >= 5):
                break
            verse.append(n)
            prev = n
            skips = 0
        if len(verse) < 3:                   # 两行「带标点的短句」在文言短句里到处都是
            continue
        if work is not None:
            work["_role"] = "work"
        r["_role"] = "author"
        for v in verse:
            v["_role"] = "verse"
    _poem_without_author(rows)
    return rows


def _poem_without_author(rows):
    """没有著者行的诗/词：「一排短行 + 上面一行诗题」也要认出骨架。

    六下 1.3《迢迢牵牛星》没有著者行（无名氏），四下 1.r「日积月累」里的《卜算子·咏梅》
    著者「毛泽东」也没有朝代方括号，两首都拿不到 `[朝代]姓名` 这个锚，结果诗题被排成
    34px 生字条大字（`迢牵牛星`）、词牌被排成普通正文段（`卜算子·咏梅`）。
    教材上这类页很好认：**诗行是一个窄栏、一行一句、行行以标点收尾**，和通栏正文
    （行宽 0.8 上下、句子跨行）在几何上分得开。
    判据（只在没有锚的页上补，已标过 role 的行不碰）：
      · 连续 ≥4 行 body、都以「，。！？；」收尾、汉字 4–14、行首 x 差 ≤0.05、行宽 ≤0.56；
        节与节之间空一行是常态，行距放宽到 3.6 倍但只许跨 2 次（《卜算子·咏梅》上下阕）；
      · 上面最近的一行 body/big 是 2–12 个纯汉字（无标点）＝诗题，中心与诗行中心差 ≤0.18，
        字号不小于诗行字号；
      · 诗题与首诗行之间若夹着一行 ≤4 个汉字、字号更小、居中的行，就当著者行
        （「毛泽东」就是这么认回来的）；
      · 反过来，认到的诗题只有 2–4 个汉字（「汉乐府」「叶圣陶」「冯亦同」这种纯人名／
        机构名）而它上面还有一行合格的题名，就把上面那行当诗题、这行降著者行
        （《七律·长征》《江南》《长歌行》《瀑布》《和平宣言（节选）》）。
    """
    used = set()
    for i, r in enumerate(rows):
        if i in used or r.get("_role") or r.get("keep") or r.get("kind") != "body":
            continue
        if not VERSE_PUNCT.search(_plain(r["t"])) or not re.search(r"[，。！？；]$", r["t"].strip()):
            continue
        verse, prev, blanks = [r], r, 0
        for j in range(i + 1, len(rows)):
            if j in used:
                break
            n = rows[j]
            if n.get("_role") or n.get("keep") or n.get("kind") != "body":
                break
            h = max(prev.get("h") or 0.03, n.get("h") or 0.03)
            gap = (n["y"] - prev["y"]) / h
            if 2.4 < gap <= 4.6 and blanks < 3:      # 阕间空行（词分上下阕、歌词分段）
                blanks += 1
            elif not 0.9 <= gap <= 2.4:
                break
            if abs(n["x"] - r["x"]) > 0.05 or n.get("w", 0) > 0.66:
                break
            plain = _plain(n["t"])
            if "\u3000" in n["t"] or MARK_LINE.search(n["t"]):
                break
            if not (4 <= len(HAN.findall(plain)) <= 18):
                break
            if not re.search(r"[，。！？；]$", n["t"].strip()):
                break
            verse.append(n)
            prev = n
        if len(verse) < 4 or len(verse) > 16:
            continue
        mid = (r["x"] + r.get("w", 0) / 2)

        def _up(k, allow_author=True):
            """往上走：允许先跨过 1–2 行「≤4 汉字、字号更小、居中」的小字（著者行）。"""
            author, skipped = None, 0
            while k >= 0 and skipped < 2:
                c = rows[k]
                # 著者行常被标成旁批（`keep`：小字、贴边），`keep` 也要认
                if (allow_author and c.get("kind") == "note" and not c.get("_role")
                        and 2 <= len(HAN.findall(_plain(c["t"]))) <= 4
                        and abs((c["x"] + c.get("w", 0) / 2) - mid) <= 0.18
                        and (c.get("s") or 0) < (r.get("s") or 1)):
                    author = c
                    k -= 1
                    skipped += 1
                    continue
                return c, author
            return None, author

        head, author = _up(i - 1)
        if head is None or head.get("keep") or head.get("_role") or head.get("kind") not in ("body", "big"):
            continue
        if abs((head["x"] + head.get("w", 0) / 2) - mid) > 0.18:
            continue
        if (head.get("s") or 0) and (r.get("s") or 0) and head["s"] < r["s"] * 0.95:
            continue
        if not work_title(head["t"]) or "\u3000" in head["t"] or MARK_LINE.search(head["t"]):
            continue
        if head.get("runs") and len(_split_cells(head)) >= 3:
            continue                          # 一行三格以上是词表（「跳高 跑步 踢足球」），不是诗题
        head_i = rows.index(head)
        # 页顶那一行如果和诗行左边缘齐平，它就是从上一页续下来的诗行，不是诗题
        # （一下《快乐的节日》第二页顶「它们都说世界上」）；页顶居中的题名照旧认。
        if head_i == 0 and abs(head["x"] - r["x"]) <= 0.01:
            continue
        # 诗题与诗行左齐、中间还空着一整句 → 那行不是这首诗的题（一下《操场上》页顶的
        # 识字加油站「跳高 跑步 踢足球」）。题名居中的（六下《迢迢牵牛星》，题与首句之间
        # 隔着注释栏）不受这条限制。
        _hv = author if author is not None else r
        _hh = max(head.get("h") or 0.03, _hv.get("h") or 0.03)
        if abs(head["x"] - r["x"]) <= 0.05 and (_hv["y"] - head["y"]) / _hh > 2.4:
            continue
        if author is not None and (r["y"] - author["y"]) / max(author.get("h") or 0.03, r.get("h") or 0.03) > 2.4:
            continue
        # 上面紧挨着的一行本身就是诗行（同栏、以标点收尾）→ 这是诗中间的两行，不是新的一首
        # （《快乐的节日》「它们都说世界上」、《大堰河——我的保姆》「但我深深地知道」）
        if head_i > 0:
            pv = rows[head_i - 1]
            if (not pv.get("_role")
                    and (abs(pv.get("x", 0) - head["x"]) <= 0.05 or abs(pv.get("x", 0) - r["x"]) <= 0.05)
                    and re.search(r"[，。！？；]$", pv["t"].strip())):
                continue
        # 「诗题」只有 2–4 字且是纯人名 → 真正的是它上面那行（诗题本身常被排成 glyph）
        if author is None and 2 <= len(HAN.findall(_plain(head["t"]))) <= 4:
            up, _ = _up(head_i - 1, allow_author=False)
            if (up is not None and not up.get("keep") and not up.get("_role")
                    and up.get("kind") in ("body", "big", "glyph")
                    and abs((up["x"] + up.get("w", 0) / 2) - mid) <= 0.18
                    and work_title(up["t"]) and not MARK_LINE.search(_plain(up["t"]))
                    and len(HAN.findall(_plain(up["t"]))) >= 2):
                if len(HAN.findall(_plain(head["t"]))) == 2:
                    head["_role"] = "work"   # 两字是这首的小标题（《童年的水墨画》「溪边」）
                    head = up
                    author = None
                else:
                    author, head = head, up
        head["_role"] = "work"
        if author is not None:
            author.pop("keep", None)     # 认成著者行就不该再按旁批排
            author["_role"] = "author"
        for v in verse:
            v["_role"] = "verse"
        used.update(range(i, i + len(verse)))


def _split_cells(ln):
    """一行按 run 之间的空白拆格（≥1.2 字宽断开）：不设「至少 3 格」的门槛。

    `_table_cells` 是「这行像不像一排格子」的判据，2 格的行走不到那里；但**表格区域里
    2 格的行**照样要按列归位——一上 9.3 笔画名称表的「撇｜横折折」两格行就是被老写法
    退回「整行一格」，才拼出「撇横折折」这种看着像 run 粘连的假格子。
    """
    rs = sorted(ln["runs"], key=lambda r: r.get("x", 0.0))
    if not rs:
        return []
    ss = [r.get("s") or 0.0 for r in rs if r.get("s")]
    cw = (sum(ss) / len(ss) * 1.25) if ss else 0.024
    groups = [[rs[0]]]
    for a, b in zip(rs, rs[1:]):
        if b.get("x", 0.0) - (a.get("x", 0.0) + a.get("w", 0.0)) >= 1.2 * cw:
            groups.append([b])
        else:
            groups[-1].append(b)
    out = []
    for c in groups:
        out.append([round(min(r.get("x", 0.0) for r in c), 3),
                    "".join(r.get("t") or "" for r in c).strip()])
    return out


def _table_cells(ln):
    """一行里的几个单元格：run 之间空白 ≥1.2 字宽就断开（表格列距最窄的约 1.5 字宽）。"""
    if len(ln["runs"]) < 3:
        return []
    c = _split_cells(ln)
    return c if len(c) >= 3 else []


TABLE_PUNCT = re.compile(r"[，。！？（）()]")


def _row_cells(ln):
    """一行拆成 [(起点 x, 文字)]，不要求 ≥3 格（表格区域里 2 格的行也要按列归位）。"""
    c = _split_cells(ln)
    if c:
        return c
    t = "".join(r.get("t") or "" for r in ln.get("runs") or []).strip()
    return [[round(ln.get("x", 0.0), 3), t]] if t else []


def _col_cluster(xs, gap=0.05, least=2):
    """一维等距聚类：相距 <gap 的并作一列；只留出现 ≥least 次的列。"""
    cl = []
    for x in sorted(xs):
        if cl and x - cl[-1][-1] < gap:
            cl[-1].append(x)
        else:
            cl.append([x])
    return [sum(c) / len(c) for c in cl if len(c) >= least]


def table_marks(rows):
    """把整块表格（笔画名称表、常用偏旁名称表、课程表）收成 table 块（行×列）。

    这些版面文本层是按行给出的：每行是一排单元格。病在并段——一行「一　横　一　斜钩」
    被当成一句正文，几十行再并成一段，整张表就横向滚成一长串。这里在并段之前认出来，
    交给 `table` 块单独排。

    判据（都要成立）：①页面上有 ≥3 行、每行 ≥3 个单元格（列距 ≥1.2 字宽）；②把这些
    单元格起点聚类能聚出 ≥3 列，每列至少重复 2 次（表格的列竖直对齐，正文的换行对不齐）；
    ③首列到末列铺开 ≥0.35。认出来后按「列」重新切整个区域：同一 y 上的行（课表的节次列与
    课程行、两张并排的半张表）并成同一排，同一列里的 run 按 x 序接起来。宁可漏，不能把
    正文段落拆成表。
    """
    if not rows:
        return rows

    def h_of(r):
        return (r.get("h") or max((x.get("h") or 0.0 for x in r["runs"]), default=0.0)
                or 0.03)

    def t_of(r):
        return r.get("t") or "".join(x.get("t") or "" for x in r["runs"])

    hits = [(i, r) for i, r in enumerate(rows) if len(_table_cells(r)) >= 3]
    if len(hits) < 3:
        return rows
    # 候选行按 y 分组；两组之间夹着正文长句就分成两张表
    groups, cur = [], []
    for i, r in hits:
        if cur:
            pi, pr = cur[-1]
            gap = r["y"] - pr["y"]
            if gap <= 4.0 * max(h_of(r), h_of(pr)):
                cur.append((i, r))
                continue
        if len(cur) >= 3:
            groups.append(cur)
        cur = [(i, r)]
    if len(cur) >= 3:
        groups.append(cur)

    tid = 0
    for g in groups:
        r0, r1 = g[0][1], g[-1][1]
        hs = sorted(h_of(r) for _i, r in g)
        h0 = hs[len(hs) // 2]
        y0, y1 = r0["y"] - 0.3 * h0, r1["y"] + 2.2 * h0
        region = [r for r in rows if y0 <= r["y"] <= y1]
        # 列要按「单元格起点」聚类，不能按 run 起点：正文/表头常是逐字 run，
        # 字距 0.03 会把整张表串成一两列。
        cols = _col_cluster([x for r in region for x, _t in _row_cells(r)])
        if len(cols) < 3 or cols[-1] - cols[0] < 0.35:
            continue
        # 同一 y 上并排的行（课表节次列、右半张表）并成一排
        bands, band = [], []
        for r in sorted(region, key=lambda r: r["y"]):
            # 表格边上竖排的「上」「午」这类旁注不进格子（会被粘成「第五节下」），
            # 也不留在外面——它会插在表的中间把一张表劈成几块。
            if r.get("_bubble") and len(_row_cells(r)) < 2:
                r["_tdrop"] = True
                continue
            if band and r["y"] - band[0]["y"] <= 0.6 * h0:
                band.append(r)
            else:
                if band:
                    bands.append(band)
                band = [r]
        if band:
            bands.append(band)
        grids, filled, off, tot = [], 0, 0, 0
        for band in bands:
            grid = [""] * len(cols)
            for r in band:
                for x, t in _row_cells(r):
                    idx, best = 0, 9.9
                    for k, cx in enumerate(cols):
                        if abs(x - cx) < best:
                            idx, best = k, abs(x - cx)
                    if best > 0.03:
                        off += 1
                    tot += 1
                    grid[idx] += t
            grids.append(grid)
            filled += len([c for c in grid if c])
        # 表格是「铺满的格子」：要么每列都在多数排上有字（列撑得住），要么格子几乎不留空。
        # 「连一连」那种几个字散在大片空白上、列位逐排错开的，两条都不占。
        support = [sum(1 for g in grids if g[k]) for k in range(len(cols))]
        dense = filled >= 0.85 * len(bands) * len(cols)
        full = len(bands) >= 5 and min(support) >= 0.6 * len(bands)
        if len(bands) < 3 or not (dense or full):
            continue
        # 格子对不齐（十个里有半个以上不在列心上）就不是表格的排版
        if tot and off > 0.1 * tot:
            continue
        # 格子是「词条、词组的断片」，不是句子：带句读或括号的一定是正文/填空题
        cells = [c for g in grids for c in g if c]
        lens = [len(HAN.findall(c)) for c in cells]
        lens.sort()
        if not lens or lens[len(lens) // 2] > 8 or lens[-1] > 20:
            continue
        if any(TABLE_PUNCT.search(c) for c in cells):
            continue
        tid += 1
        for band, grid in zip(bands, grids):
            for k, r in enumerate(band):
                if k == 0:
                    r["_trow"] = grid
                    r["_tcols"] = len(cols)
                    r["_tid"] = tid
                else:
                    r["_tdrop"] = True     # 这一排已经并进上一行的表格行
    return rows


def table_blocks(rows):
    """附录字表页（识字表、写字表）：版面一行一项，不并段。

    「2 一二三上 / 3 口耳目手 / 4 日火田禾」是三个课各自的字，行距和缩进跟正文一模一样，
    走并段判据必然把它们粘成一条；反过来「语文园地一」这个小标签印在「六 七 八 十」
    左边同一基线上（y 只差千分之几），又必须并成同一行。所以这里按栏分组后逐行成块，
    只把「同栏、同 y、在上一条的右边」的两行合成一行（标签 + 它右边那行字）。
    """
    kept = []
    for r in rows:
        if not r["t"].strip():
            continue
        if any("\t" in s for s, _ in r["segs"]):
            # 课本行号后面的制表符：数据层统一成空格，跟识字表那边一样
            r = dict(r)
            r["segs"] = [[s.replace("\t", " "), p] for s, p in r["segs"]]
            r["t"] = r["t"].replace("\t", " ")
        kept.append(r)
    kept.sort(key=lambda r: (r.get("_pc", 0), round(r["y"], 3), r["x"]))
    # 同一栏里基线只差几个千分之一的行算同一行（「语文园地六」贴「工厂门卫」左边，
    # 基线差 0.000），先按 y 聚成行组、再在组内按 x 排，标签才排到字前面。
    lines = []
    for r in kept:
        if lines and (r.get("_pc", 0) == lines[-1][0].get("_pc", 0)
                      and abs(r["y"] - lines[-1][0]["y"]) <= 0.012):
            lines[-1].append(r)
        else:
            lines.append([r])
    out = []
    for grp in lines:
        grp.sort(key=lambda r: r["x"])
        nrs, has_han = [], False
        for j, r in enumerate(grp):
            nr = dict(r)
            nr["segs"] = [[s.lstrip(), p] for s, p in r["segs"] if s.strip()]
            if j:                              # 标签在左、字在右，中间隔一个全角空格
                nr["segs"].insert(0, ["\u3000", None])
                nr["t"] = "\u3000" + r["t"].strip()
            else:
                nr["t"] = r["t"].strip()
            if r["kind"] != "note":
                has_han = True
            nrs.append(nr)
        for nr in nrs:
            if not nr["segs"]:
                nr["segs"] = [[nr["t"], None]]
        out.append((grp[0]["y"], grp[0]["x"],
                    {"kind": "terms" if has_han else "note", "rows": nrs}))
    return [b for _, _, b in out]


def group_rows(rows):
    """把同一页的行分成块：big 行各自成块；正文行按行距与首行缩进并段。

    旁批（_bubble）不跟正文一起并段，也不能插进正文段落中间：它先按左/右栏各自
    接成一串，再和正文块按 (y, x) 排回阅读顺序。不这么分的话，旁批会隔着正文行
    被拆成「图中的老屋」「看上去那么慈」「祥，它应该会答」「应吧！」四块，正文
    还被切在它们中间。
    """
    if _COLS["on"]:                   # 字表页（识字表/写字表）：一行一项，另有专用排版
        return table_blocks(rows)
    blocks = []                       # [(y, x, block)]
    poem_marks(rows)
    kept = [r for r in rows if r.get("keep")]
    for left in (True, False):
        seq = sorted([r for r in kept if (r["x"] < 0.5) == left], key=lambda r: r["y"])
        cur = None
        for r in seq:
            if cur is not None:
                prev = cur["rows"][-1]
                h = max(prev["h"], r["h"]) or 0.03
                # 眉批常居中对齐，折行的行首行尾都不齐，靠「水平投影重叠」认下一行
                # （「…是怎么来」+「的。」）；拿 x 差比会把它们拆成两块。
                overlap = (min(prev["x"] + prev.get("w", 0), r["x"] + r.get("w", 0))
                           - max(prev["x"], r["x"]))
                if overlap > 0.005 and 0.8 <= (r["y"] - prev["y"]) / h <= 4.0:
                    cur["rows"].append(r)
                    continue
            cur = {"kind": "note", "rows": [r], "keep": True}
            blocks.append((r["y"], r["x"], cur))

    cur = None
    note_cur = None
    verse_cur = None

    def flush():
        nonlocal cur
        if cur:
            blocks.append((cur["rows"][0]["y"], cur["rows"][0]["x"], cur))
            cur = None

    def flush_verse():
        # 诗行只在「下一块不是诗」时才收尾：注释栏的行与诗行 y 交错着排，
        # 见到注释就收尾会把一首诗切成七八块。
        nonlocal verse_cur
        if verse_cur:
            blocks.append((verse_cur["rows"][0]["y"], verse_cur["rows"][0]["x"], verse_cur))
            verse_cur = None

    table_cur = None

    for i, r in enumerate(rows):
        if r.get("_tdrop"):               # 这一排已经并进上一行的表格行
            continue
        if r.get("_trow") is not None:
            flush()
            flush_verse()
            note_cur = None
            if table_cur is None or table_cur.get("_tid") != r.get("_tid"):
                table_cur = {"kind": "table", "rows": [], "_tid": r.get("_tid"),
                             "cols": r.get("_tcols"), "_y": r["y"], "_x": r["x"]}
                blocks.append((r["y"], r["x"], table_cur))
            table_cur["rows"].append(r["_trow"])
            continue
        table_cur = None
        if r.get("keep"):                 # 旁批（含表格里的竖排「上」「午」）留在原位
            continue
        role = r.get("_role")
        if role == "verse":
            flush()
            if verse_cur is None:
                verse_cur = {"kind": "poem", "rows": [r]}
            else:
                verse_cur["rows"].append(r)
            continue
        if role in ("work", "author"):
            flush()
            flush_verse()
            blocks.append((r["y"], r["x"], {"kind": role, "rows": [r]}))
            continue
        if r["kind"] == "body":
            flush_verse()
        # 栏目名先改口：它长得像生字表，但该走 note（section_page 会排成栏目名样式）。
        if re.sub(r"\s", "", r["t"]) in YARD_LABELS:
            r["kind"] = "note"
        if r["kind"] != "body":
            flush()
            # 注释栏、页脚注释这类 note 行没被标成旁批（`_bubble`），原先是一行一块，
            # 折行的注释就读成「①〔项羽〕秦朝末年的起义」/「军领袖。」两块。同栏、
            # 行距正常、又不是另起一个圈号，就接成一条。中间隔着正文行（古诗页的
            # 注释栏与诗行并排）也要接，所以不看正文块的 flush。
            # 只接 note→note。大字行（识字课那排「天地人」）各有各的块，
            # 接起来会被 finish_block 只取第一行，白白丢掉「你我他」。
            if note_cur is not None and r["kind"] == "note" and note_cur["kind"] == "note":
                prev = note_cur["rows"][-1]
                h = max(prev["h"], r["h"]) or 0.03
                overlap = (min(prev["x"] + prev.get("w", 0), r["x"] + r.get("w", 0))
                           - max(prev["x"], r["x"]))
                if (overlap > 0.005 and 0.8 <= (r["y"] - prev["y"]) / h <= 4.0
                        and not NOTE_START.match(r["t"].strip())
                        # 「◇」「◎」开头是并列清单的另一项，不是上一项的后半截。
                        and not re.match(r"^[◇◎●○※]", r["t"].strip())
                        # 只剩一个「◇」「◎」的清单项符号行别接：几何上确实竖着排，
                        # 接起来就成一串「◇◇◇◇」。栏目名（「识字加油站」）同理，
                        # 它得单独站一行，不能和下面的说明并成一条。
                        and not _symbol_only(r["t"]) and not _symbol_only(prev["t"])
                        and _plain(r["t"]) not in YARD_LABELS
                        and _plain(prev["t"]) not in YARD_LABELS):
                    note_cur["rows"].append(r)
                    continue
            note_cur = {"kind": r["kind"], "rows": [r]}
            blocks.append((r["y"], r["x"], note_cur))
            continue
        # 脚注（「①本文选自……，有改动。」）在页脚常和正文末行挨得很近，
        # 会被行距判据并进正文段落，读起来像课文里插了一句话。见到圈号就断开。
        if NOTE_START.match(r["t"].strip()):
            flush()
            # 这里也要接管 note_cur：不接管的话，下一条注释的折行（「交界处。」）会接到
            # 上一条的末尾去（六上 2.1 的 ②〔逶迤〕后面跟着 ③ 的尾巴）。
            note_cur = {"kind": "note", "rows": [r]}
            blocks.append((r["y"], r["x"], note_cur))
            continue
        if is_glyph_row(rows, i):
            flush()
            blocks.append((r["y"], r["x"], {"kind": "glyph", "rows": [r]}))
            continue
        if is_glyphish(r["t"]):
            # 长得像生字表但其实在句子中间（见 is_glyph_row）：按正文并段，
            # 还要留个记号，别让 finish_block 里那条块级判据又把它改回生字行。
            r["_noglyph"] = True
        if cur is None:
            cur = {"kind": "body", "rows": [r]}
            continue
        prev = cur["rows"][-1]
        h = max(prev["h"], r["h"]) or 0.03
        dy = r["y"] - prev["y"]
        base_x = min(x["x"] for x in cur["rows"])
        indented = (r["x"] - base_x) > 1.5 * h
        # 跨页续段：上一行停在半句上（没有句末标点）、又排到近满幅（通栏 ≥0.65），
        # 这一行从下一页的左边界（不缩进，也就是不往右退）接上来，就是同一段的下一截。
        # 二上 4.3 的「…周围的」/「景物一片朦胧，就像童话中的仙境。」就是这样被拆成两块、
        # 后半截还被当成居中诗排的。奇偶页版心左右边距不同（0.079 / 0.035），
        # 所以按「续行不比上一行更靠右」判、不按 x 相等判。
        if (dy < -0.05 and prev.get("w", 0) >= 0.65 and r.get("w", 0) >= 0.5
                and r["x"] <= prev["x"] + 0.02
                and not re.search(r"[。！？；：……”』」）)]$", prev["t"].rstrip())):
            cur["rows"].append(r)
            continue
        if 1.0 <= dy / h <= 2.4 and not indented:
            cur["rows"].append(r)
        else:
            flush()
            cur = {"kind": "body", "rows": [r]}
    flush()
    flush_verse()
    # 字表页切过栏的，块按「先左栏整列、再右栏整列」排，否则 5–8 课会跑到 2–4 课前面；
    # 别的页 _pc 一刀切都是 0，等于还是按 (y, x) 排，一个字节的先后都不变。
    if _COLS["on"]:
        blocks.sort(key=lambda p: (p[2]["rows"][0].get("_pc", 0), round(p[0], 3), p[1]))
    else:
        blocks.sort(key=lambda p: (round(p[0], 3), p[1]))
    out = [b for _, _, b in blocks]

    # 双栏注释拆开后，两栏的行 y 相同，按 (y, x) 排出来仍是「左截、右截、左截、右截」。
    # 注释最后统一挪到节末注区，那里只按块的先后念，所以把每段连续的这类块按
    # 「先左栏整列、再右栏整列」重排（栏内保持 y 序），读起来才是 ①②③… 一栏到底。
    def _colof(b):
        if b.get("kind") == "table":      # 表格块的行是单元格列表，没有 _col
            return None
        cols = {r.get("_col") for r in b["rows"]}
        return cols.pop() if len(cols) == 1 else None

    i = 0
    while i < len(out):
        if _colof(out[i]) is None:
            i += 1
            continue
        j = i
        while j < len(out) and _colof(out[j]) is not None:
            j += 1
        out[i:j] = sorted(out[i:j], key=lambda b: (_colof(b), b["rows"][0]["y"]))
        i = j
    return out


TASK = re.compile(r"^(朗读课文|背诵课文|认识田字格|读一读|说一说|写一写|连一连|看图|和大人一起读|"
                  r"口语交际|语文园地|快乐读书吧|读读|演一演|想一想)")


def is_drill(t: str) -> bool:
    """田字格示范那类「口口口耳耳耳」：连续三连同字出现两次以上，不是课文。

    不用「不同字数 / 总字数」判：练习页常把示范字和提示语印在同一行
    （「了了了子子子大大大人人人借助拼音朗读课文。」），比例判据会漏。
    """
    s = PUNCT.sub("", t)
    return len(re.findall(r"(.)\1\1", s)) >= 2


def finish_block(b):
    if b.get("kind") == "table":
        # 表格块的行是「一排单元格」，不是行对象：不能走下面的 segs 拼接
        rows = [list(r) for r in b["rows"]]
        return {"kind": "table", "rows": rows, "cols": b.get("cols"),
                "_y": b.get("_y"), "_x": b.get("_x"),
                "t": "\n".join("".join(c for c in r if c) for r in rows)}
    rows = b["rows"]
    segs = []
    for r in rows:
        segs.extend(r["segs"])
    kind = b["kind"]
    if kind == "note":
        # 页眉页脚的页码（「3」、左右跨页并出来的「33」）在印字层也是 note，会排成一串
        # 小灰字吊在节末。注释行不可能是纯数字，直接扔掉。
        if re.fullmatch(r"\d{1,3}", re.sub(r"\s", "", "".join(r["t"] for r in rows))):
            return None
    if kind in ("work", "author"):
        # 诗题与著者行：两行都短、都不该被生字条判据接管（见 poem_marks）
        return {"kind": kind, "segs": rows[0]["segs"], "t": rows[0]["t"]}
    if kind == "body":
        if TASK.match(rows[0]["t"].strip()):
            return {"kind": "task", "segs": segs, "t": "".join(s for s, _ in segs)}
        if is_drill("".join(r["t"] for r in rows)):
            return None
        # 光秃秃的三字以内碎片（「竖中线」「一」）：田字格标注、散落图注，不是课文。
        # 带注音的短块要留——《秋天》里「啊！秋天来了！」只有 7 字但那是正文。
        # **纯汉字的**才删：汉语拼音单元那几页整页就是 a o e，删了就成空节。
        plain = re.sub(r"\s", "", "".join(r["t"] for r in rows))
        only_han = all(HAN.match(c) or PUNCT.match(c) for c in plain)
        if len(plain) <= 3 and only_han and not any(p for r in rows for _, p in r["segs"] if p):
            if _JR.get("light") and not PUNCT.findall(plain):
                # 诗词课的题名就三两个字（「观沧海」「卖炭翁」），不是田字格碎片；
                # 带标点的三字是正文短句（「故事。」），不能算题名
                return {"kind": "work", "segs": segs, "t": plain}
            return None
        # 生字行：一连串互不相同、中间无标点的字（「秋气了树叶黄片从来飞」）——
        # 那是教材把本课生字横排一遍，不是句子，按大字格子排比按正文排读着清楚。
        han = "".join(HAN.findall(plain))
        # `_noglyph`：group_rows 已经认出「这行是句子前半截」（下一行还接着一句带标点
        # 的话），别再在这里按「4–14 字、字字不同」把它翻回生字行。
        if (4 <= len(han) <= 14 and len(set(han)) == len(han) and not PUNCT.findall(plain.replace(" ", ""))
                and not rows[0].get("_noglyph")):
            return {"kind": "glyph", "segs": segs, "t": "".join(s for s, _ in segs),
                    "spread": rows[0].get("spread") or 0,
                    "spread_items": rows[0].get("spread_items") or []}
        is_short = all(len(PUNCT.sub("", r["t"])) <= 12 for r in rows)
        xs = [r["x"] for r in rows]
        aligned = (max(xs) - min(xs)) < 0.02
        # 「◇」「◎」开头的是课后题/口语交际的并列清单，不是诗（二上 3.r「◎按照顺序说。」）。
        # MARK_LINE 把全角空格也算在内（行内词间隔＝词表），所以先去掉行尾空格再判，
        # 别让「我学奶奶剪窗花。　」这种行尾空档把一首儿歌挡在诗外。
        if (len(rows) >= 2 and is_short and aligned
                and not any(MARK_LINE.search(r["t"].strip()) for r in rows)):
            kind = "poem"
    if kind == "poem":
        lines, widths = [], []
        base_x = min(r["x"] for r in rows)
        # 折行只在**诗行**（poem_marks 认出来的古诗）里接：现代诗、分行排的说明文字
        # 本来就是一行一句（六上《有的人》「有的人」单独一行），接起来会把结构接坏。
        verse_rows = any(r.get("_role") == "verse" for r in rows)
        for r in rows:
            segs_r = [[s, p] for s, p in r["segs"]]
            # 教材把长句折行时，上半截落在没有标点的那一行末尾（四下《清平乐·村居》
            # 「醉里吴音相媚好，白发谁家翁」/「媪？大儿锄豆溪东……」）。折行的后半截
            # 不能当新的一句诗排，否则诗里凭空多出一行半句话。
            # 三条同时成立才算折行：上一行还停在半句上、上一行已经排到近满幅（≥0.30，
            # 约七个字）、这一行又退回到本块的左边界。
            if (verse_rows and lines and widths[-1] >= 0.30 and r["x"] <= base_x + 0.03
                    and not re.search(r"[，。！？；：、]$", "".join(s for s, _ in lines[-1]).rstrip())):
                lines[-1].extend(segs_r)
                widths[-1] = max(widths[-1], r.get("w") or 0)
            else:
                lines.append(segs_r)
                widths.append(r.get("w") or 0)
        return {"kind": "poem", "lines": lines,
                "t": "\n".join("".join(s for s, _ in ln) for ln in lines)}
    if kind == "big":
        return {"kind": "big", "segs": rows[0]["segs"], "t": rows[0]["t"]}
    d = {"kind": kind, "segs": segs, "t": "".join(s for s, _ in segs).strip()}
    if kind == "glyph" and rows[0].get("spread"):
        d["spread"] = rows[0]["spread"]
        d["spread_items"] = rows[0].get("spread_items") or []
    if rows[0].get("keep"):
        d["keep"] = True
    return d


def glyph_block(rows, ren_order):
    """散落大字页（「耳」「口」「目」「手」「足」各贴一处，y 一路往下）→ 一行本课生字。

    这页的字本来贴在插图对应部位上，按 y 读出来顺序是乱的（耳口目手足 → 耳口目手足），
    所以顺序取教材识字表：chars.json 的会认字先出，其余按原顺序补在后面。
    """
    cells = []
    for r in rows:
        for s, p in r["segs"]:
            if s.strip():
                cells.append((s.strip(), p))
    idx = {c: i for i, c in enumerate(ren_order)}
    cells.sort(key=lambda cp: idx.get(cp[0], 999))
    return {"kind": "glyph", "segs": [[c, p] for c, p in cells], "t": "".join(c for c, _ in cells)}


# ── 节 ─────────────────────────────────────────────────────────────────────
def section_pages(sec):
    nums = []
    for b in sec.get("blocks") or []:
        if b.get("kind") != "fig":
            continue
        m = PAGE_NO.search(b.get("alt") or "")
        if m:
            n = int(m.group(1))
            if n not in nums:
                nums.append(n)
    return nums


def split_chars(segs):
    """一段多字文本拆成单字 seg（生字行要逐字排版才好注音）。"""
    out = []
    for s, p in segs:
        if len(s) <= 1:
            out.append([s, p])
        else:
            out.extend([ch, p if p else None] for ch in s)
    return out


def _strip_segs(segs):
    """一串 seg 去掉首尾空白（含全角空格）；返回 (新串, 是否有改动)。"""
    if not segs:
        return segs, False
    out = [[s, p] for s, p in segs]
    while out and not (out[0][0] or "").strip():
        out.pop(0)
    while out and not (out[-1][0] or "").strip():
        out.pop()
    if out:
        out[0][0] = out[0][0].lstrip()
        out[-1][0] = out[-1][0].rstrip()
    return out, out != [[s, p] for s, p in segs]


def _rstrip_blocks(blocks):
    """去掉块首块尾的空白（含全角空格）。

    行尾的空档在 PDF 行对象里就是一段 `\u3000`：生字条去重后剩下的碎字
    （二上园地三「弹钢琴捏泥围滚铁环滑梯图　」）尾巴上就吊着一个，
    排成 16px 词表时看不见、却把这一行整体往左挤。
    """
    for b in blocks:
        if b.get("t"):
            b["t"] = b["t"].strip()
        if b.get("segs"):
            segs, _ = _strip_segs(b["segs"])
            b["segs"] = segs
        if b.get("lines"):
            b["lines"] = [_strip_segs(ln)[0] for ln in b["lines"]]
    return blocks


def _yard_terms(blocks, sec):
    """园地/读书吧页里的「生字行」多半是词表、成语表、课程表，不是本课生字。

    文本层认「整行纯汉字、无标点、≥4 字」-> 生字行，判据本身没错，但园地页这么排会把
    课程表（「道德与法治语文体育健康科学音乐写字美术综合实践活动班会」）和成语表
    （「志存高远精忠报国大义凛然…」）放大成 34px 大字，一页撑四五行，教材上这是小字词表。

    所以只在园地页（节号末段带 r/b）做一次归类，课文页一律不动——课文页里 cov 高的才是
    生字条，cov 低的多是课文标题，标题放大并不难看，一刀切会把标题也压成小字：
      · 与本节标题互含 → 保留生字行（它就是这一页的大标题）
      · ≤8 字 → note（「梳理与交流」「阅读材料」「你读过吗」这类栏目小标题）
      · 更长 → terms（词表、成语表、课程表，16px 居中换行）
    """
    if not re.search(r"[rb]\d*$", (sec.get("no") or "").strip()):
        return blocks
    title = re.sub(r"[\s·・（）()：:，,]", "", sec.get("title") or "")
    out = []
    for b in blocks:
        if b.get("kind") != "glyph":
            out.append(b)
            continue
        t = re.sub(r"\s", "", b.get("t") or "")
        if title and (t == title or title.startswith(t) or t.startswith(title)):
            out.append(b)
            continue
        nb = dict(b)
        nb["kind"] = "note" if len(t) <= 8 else "terms"
        out.append(nb)
    return out


def is_glyph_sheet(b, marks):
    """这一条生字行的字是不是全在本课生字表里 → 它是教材的生字条/写字表，不是词表。

    这是 `word_list_items` 的兜底：教材把本课生字横排时，字与字之间有时也留宽一点的
    间隔（二上 p4「登唐依尽欲穷层瀑布炉紫烟遥照」就有一处），光看间隔会把生字条
    当成词表。生字条的定义在这里很干脆——**整行的字就是本课要认/要写的字**。
    """
    han = set(HAN.findall(b.get("t") or ""))
    if not han:
        return False
    return han <= set(marks)


def word_list_items(b, min_items=2):
    """一条生字行如果是「词表」（行内有词间隔、分出的词条大多两字以上）→ 词条列表。

    返回 None 表示它不是词表：行内没有间隔（真生字条是逐字等距排的），
    或者分出来的段段是单字（生字条那种「天　地　人」式分隔），
    或者同一条目出现两次（多栏表格被按 y 合成了行，比如课程表）。

    `min_items` 用来分开两种用法：认词表（2 条就够，「披着碧绿的衣裳　鼓着大大的眼睛」）
    和决定要不要把相邻两条生字行接起来（要 3 条以上才不接——写字表上「两　两　条　条」
    这种四字两段的格子行必须照旧接进本课生字条）。
    """
    items = [s for s in (b.get("t") or "").split("\u3000") if s.strip()]
    if len(items) < min_items:
        return None
    if not b.get("spread") or sum(1 for s in items if len(s) >= 2) < 2:
        return None
    if any(len(s) >= 2 and items.count(s) > 1 for s in set(items)):
        return None
    return items


def _spread_terms(blocks, marks=frozenset()):
    """词表行 → terms（教材上那是 16px 小字词表，不是 34px 生字条）。

    和 `_yard_terms` 分工不同：那个按「节是不是园地」整页归类，这个只看行本身——
    课文页课后「读一读，记一记」下面的词串（「树根　树干　树枝　树梢」
    「光彩夺目的图画　旷亮无比的天空」）也有词间隔，同样该按小字词表排，
    不能因为它们长在课文页就放大成 34px。

    门槛见 `word_list_items`：两个以上间隔，或整行 8 字以上且分成两个长词条；
    再加一条 `is_glyph_sheet` 兜底：整行字全在本课生字表里的，那是生字条，照旧放大。
    """
    out = []
    for b in blocks:
        if b.get("kind") != "glyph" or is_glyph_sheet(b, marks):
            out.append(b)
            continue
        items = word_list_items(b)
        n = len(re.sub(r"\s", "", b.get("t") or ""))
        if items and (b.get("spread", 0) >= 2 or n >= 8):
            nb = dict(b)
            nb["kind"] = "terms"
            out.append(nb)
        elif b.get("spread"):
            # 既不是生字条、也不够当词表（多栏表格被合成一行，如 p109 笔画名称表）：
            # 保持改判据之前的样子，把行内的全角空格收回，别在 34px 大字里夹空档。
            nb = dict(b)
            nb["segs"] = [[s.replace("\u3000", ""), p] for s, p in b.get("segs") or []]
            nb["t"] = (b.get("t") or "").replace("\u3000", "")
            out.append(nb)
        else:
            out.append(b)
    return out


def tidy_page(bs):
    """同一页上的排版收尾：多个大字行并成一个生字行，重复的生字行删掉。

    一上《天地人》就这样：教材印了「天地人」「你我他」两行大字，下面再横排一遍
    「天 地 人 你 我 他」。三行并列在网页上显得啰嗦，合成一行六个大字正好。
    """
    bigs = [b for b in bs if b["kind"] == "big"]
    if not bigs:
        return bs
    # 比的是**字符集合**，不是整串：big 的 segs 常是「天地人」一整串
    big_set = {c for b in bigs for s, _ in b.get("segs") or [] for c in s if c.strip()}
    out = [b for b in bs if b["kind"] != "glyph"
           or not set(HAN.findall(b["t"])) <= big_set]
    if len(bigs) > 1:
        rows = []
        for b in bigs:
            rows.extend(split_chars([(s, p) for s, p in b.get("segs") or [] if s.strip()]))
        merged = {"kind": "glyph", "page": bigs[0].get("page"), "segs": rows,
                  "t": "".join(s for s, _ in rows)}
        at = next(i for i, b in enumerate(out) if b["kind"] == "big")
        out = [b for b in out if b["kind"] != "big"]
        out.insert(at, merged)
    return out


_PY = {}

# pypinyin 的词库认不出的课文词组。一年级课本是全文注音，逐字取音会把多音字读错
# （「行如风」的「行」默认 háng），所以把课上真出现过的词组补进它自己的词库。
PHRASES = {
    "行如风": [["xíng"], ["rú"], ["fēng"]],
    "卧如弓": [["wò"], ["rú"], ["gōng"]],
    "站如松": [["zhàn"], ["rú"], ["sōng"]],
    "坐如钟": [["zuò"], ["rú"], ["zhōng"]],
    # 「一会儿」不给词条的话 pypinyin 输出 huìr + er，儿化音被拆成两半
    "一会儿": [["yí"], ["huì"], ["er"]],
    # 「抱着」不给词条会读成 bào zháo——「着」当动态助词时是 zhe
    "抱着": [["bào"], ["zhe"]],
    "教他": [["jiāo"], ["tā"]],
    "教的": [["jiāo"], ["de"]],
}


def _load_phrases():
    try:
        from pypinyin import load_phrases_dict
        load_phrases_dict(PHRASES)
    except Exception:
        pass


def sent_pinyin(text: str):
    """整句一次过 pypinyin：走分词，比逐字准。返回与 text 等长的音节表。

    `errors=lambda x: list(x)` 保证非汉字字符也逐字占位，下标才能对上。
    """
    if not _PY.get("_loaded"):
        _load_phrases()
        _PY["_loaded"] = True
    try:
        from pypinyin import pinyin, Style
        out = pinyin(text, style=Style.TONE, heteronym=False,
                     errors=lambda x: list(x))
        flat = [x[0] for x in out]
        if len(flat) == len(text):
            return flat
    except Exception:
        pass
    return [ch for ch in text]


def py_of_char(ch: str) -> str:
    """单字本音（pypinyin）。识字表要的是这个字怎么读，不做「一/不」变调。"""
    if ch in _PY:
        return _PY[ch]
    v = sent_pinyin(ch)[0] if HAN.match(ch) else ""
    _PY[ch] = v
    return v


def flatten(segs):
    """segs → 逐字表 [(字, 拼音|null)]。一个 seg 只有一个拼音，归给它的首字。"""
    cells = []
    for s, p in segs:
        for i, ch in enumerate(s):
            cells.append([ch, p if i == 0 else None])
    return cells


def fix_particles(cells, filled):
    """修结构助词「地」「得」。

    pypinyin 把单字「地」默认读 dì、「得」默认读 dé，于是「高兴地说」成了 gāo xìng dì shuō、
    「写得舒服」成了 xiě dé shū fú。教材原页有拼音时用的是对的音，只有**补出来的**那个字会错，
    所以这里只动 `filled` 里那几个位置，PDF 原有的音一概不碰。

    判据用前后字表，不用词性：教材里「地」作实义就是「土地/地上/地方/草地/园地」这一小撮，
    「得」作实义就是「得到/得意/心得」，其余都是轻声助词。
    """
    DI_DÌ_PREV = set("土大草雪田空陆园遍场基球震产当区块落阵天高平洼荒沙坡山湿旱盆场耕荒")
    DI_DÌ_NEXT = set("里上下面方点图下毯质球势震段区头板处主层表窖界带角形基")
    DE_DÉ_NEXT = set("到意知救出分胜奖益过不了以宠逞")
    DE_DĚI_PREV = set("我你他她它咱您俺都也还就才正")

    for i in sorted(filled):
        ch = cells[i][0]
        if ch not in "地得":
            continue
        prev = cells[i - 1][0] if i else ""
        nxt = cells[i + 1][0] if i + 1 < len(cells) else ""
        if ch == "地":
            if prev in DI_DÌ_PREV or nxt in DI_DÌ_NEXT:
                cells[i][1] = "dì"
            elif HAN.match(prev or "一"):
                cells[i][1] = "de"
        else:
            if prev == "心" and nxt == "体":
                cells[i][1] = "dé"
            elif nxt in DE_DÉ_NEXT:
                cells[i][1] = "dé"
            elif prev in DE_DĚI_PREV:
                cells[i][1] = "děi"
            elif HAN.match(prev or "一"):
                cells[i][1] = "de"


def fill_pinyin(segs, stat, mode="mark", marks=frozenset(), fix=True):
    """补注音。

    mode="all"  全文注音课本：缺音的字全补（教材该页本来就每字有拼音）。
    mode="mark" 其余年级：只补本课生字（课文只给难字注音，全篇补反而不像原书）。

    fix=False 用于生字表/词语行（无标点的纯字串）：那里的「地」「得」是单字本音
    （地 dì、得 dé），不是结构助词，不能按前后字去猜轻声。
    """
    cells = flatten(segs)
    if not cells:
        return segs
    text = "".join(c[0] for c in cells)
    # 生字表/词语行按单字本音注，不走整句分词：「玩得急」「跳绳当…」这种生字串
    # 被分词器读成 wán de / tiào shéng dāng，全错。
    auto = sent_pinyin(text) if fix else [py_of_char(c) for c in text]
    filled = set()
    for i, c in enumerate(cells):
        if c[1] or not HAN.match(c[0]):
            continue
        if mode != "all" and c[0] not in marks:
            continue
        v = auto[i] if i < len(auto) else ""
        if v and v != c[0]:
            c[1] = v
            filled.add(i)
            stat["filled"] = stat.get("filled", 0) + 1
    if filled and fix:
        fix_particles(cells, filled)
    out, buf = [], ""
    for ch, p in cells:
        if p:
            if buf:
                out.append([buf, None])
                buf = ""
            out.append([ch, p])
        else:
            buf += ch
    if buf:
        out.append([buf, None])
    return out


def fill_rec(rec, stat, mode="mark", marks=frozenset()):
    for b in rec["blocks"]:
        # 生字表/词语行（kind=glyph 且整行没有标点）是单字串，不做助词猜测：
        # 一上识字表「明阳地场」里的「地」被当成助词读成 de，就是这条漏掉的。
        pure_glyph = b["kind"] == "glyph" and not re.search(r"[，。！？；：、“”‘’…—（）]", b.get("t", ""))
        if b["kind"] == "poem":
            b["lines"] = [fill_pinyin(ln, stat, mode, marks, not pure_glyph) for ln in b["lines"]]
        elif b.get("segs"):
            b["segs"] = fill_pinyin(b["segs"], stat, mode, marks, not pure_glyph)


def tidy_sec(blocks, marks=frozenset()):
    """整节收尾：生字行互相包含时，用字多的那行顶替字少的那行的位置。

    一上《口耳目手足》第 11 页印五个大字、第 12 页生字行又把这五个字连同「站坐」
    排一遍。两行并列是同一批字排两遍；但位置要留在第 11 页那一行上，
    否则整节的顺序会变成「儿歌 → 生字」，和教材翻页顺序相反。
    """
    gl = [i for i, b in enumerate(blocks) if b["kind"] == "glyph"]
    chars = {i: set(HAN.findall(blocks[i]["t"])) for i in gl}
    drop, repl = set(), {}
    for i in gl:
        for j in gl:
            if i == j or j in drop or not chars[i]:
                continue
            # 只顶替「同一批字排了两遍」：字集真包含、且多出来的没几个字。
            # 一下《春夏秋冬》的词卡「夏雨秋霜」也是被「春风吹 夏雨落 秋霜降 冬雪飘」
            # 真包含的，可那是四个词和四句短语，顶替过来就成了「春风／整串／冬雪」。
            if chars[i] < chars[j] and len(chars[j]) - len(chars[i]) <= 4:
                repl[i], _ = j, drop.add(j)
                break
    out = [blocks[repl[i]] if i in repl else b
           for i, b in enumerate(blocks) if i not in drop]
    # 生字行在教材里常排成两三行（一栏满了换行），中间没有别的内容，接成一串；
    # 会认表和写字表会重复出现同一个字，按首次出现去重。
    merged = []
    for b in out:
        # 同一页上挨着的两条生字行是同一张表排不下换的行；跨页的就不是了
        # （一下《春夏秋冬》第 2 页的「春风吹 夏雨落……」会被并进第 3 页的识字表）。
        # **词表行一律不接**（D-103 之后仍会出事）：三上园地一那两行成语各是一串整齐
        # 词条，接起来读成「…提心吊胆面红耳赤…」一句；更糟的是紧跟词表的本课生字条，
        # 去重时会把词表里已有的字当成重复吃掉，尾巴留一串碎字
        # （二下 3.r「…津酸溜辣乎喷辣辣　乎乎」、五上 7.r「…湘粤蜀沪滇赣闽陕窑皖」）。
        # 原先那条 `is_glyph_sheet` 分支会把「生字条 + 词表」强行并上，现在去掉：
        # 生字条与生字条本来就都不是词表，走下面那条判断照样接得上。
        if (merged and b["kind"] == "glyph" and merged[-1]["kind"] == "glyph"
                and b.get("page") == merged[-1].get("page")
                and not word_list_items(b, 3) and not word_list_items(merged[-1], 3)):
            seen = {s for s, _ in merged[-1]["segs"]}
            add = [[s, p] for s, p in b["segs"] if s not in seen]
            merged[-1]["segs"] += add
            merged[-1]["t"] += "".join(s for s, _ in add)
        else:
            merged.append(b)
    return merged


def fix_quotes(segs):
    """PDF 文本层把中文引号抽成 ASCII 直引号，按出现顺序还原成「“」「”」。"""
    n, out = 0, []
    for s, p in segs:
        if '"' not in s:
            out.append([s, p])
            continue
        buf = ""
        for ch in s:
            buf += ("“" if n % 2 == 0 else "”") if ch == '"' else ch
            n += ch == '"'
        out.append([buf, p])
    return out


SENT_END = re.compile(r"[。！？…：；」”』】]$")


def join_pages(blocks):
    """跨页续文接回去：上一页末句没写完（「……隆隆的雷」）、下一页接着「声；他的左眼……」，
    两段在网页上会变成「雷」/「声；……」两个段落，句子被劈成两半。"""
    out, notes = [], []
    for b in blocks:
        if b["kind"] == "note" and not b.get("keep"):
            notes.append(b)
            continue
        if (out and out[-1]["kind"] == "body" and b["kind"] == "body"
                and not SENT_END.search(out[-1]["t"].rstrip())
                    # 课首副标题（「——瞻仰首都人民英雄纪念碑」「——纪念白求恩」这类）不带句末
                # 标点，按「上一段没结束就接」会被并进正文首句、读成「——瞻仰首都人民英雄
                # 纪念碑人民英雄纪念碑落成了。」。它在版面上与正文隔着一整行，破折号起首
                # 就是唯一特征，这里只掐这一种，别的不动
                and not (out[-1].get("t") or "").lstrip().startswith("——")
                and not (b.get("t") or "").lstrip().startswith("——")):
            out[-1]["t"] += b["t"]
            out[-1]["segs"] = (out[-1].get("segs") or []) + (b.get("segs") or [])
        else:
            out.append(b)
    return out + notes


def keep_seps(b):
    """这一块里的全角空格是**词条分隔**，不是版面填充 → 别在 tidy 里清掉。

    园地词表常被排成小字行（`note`）：二上园地四的「白色　雪白　米白　奶白」四行、
    三下园地七的八条成语。这些行不是生字行（`glyph` 才保留全角空格），按老规矩
    一律清空格，四条词就粘成「白色雪白米白奶白」一句；所以这里按「行本身是不是
    一串等长词条」放行：≥3 条、都不过 5 字、八成以上是两字以上。
    """
    if b.get("keep_fw"):
        return True  # 整块自己定的词条分隔（笔画名称表：一行的四条可能都是单字）
    if b.get("kind") not in ("note", "terms"):
        return False
    t = b.get("t") or ""
    if "\u3000" not in t:
        return False
    items = [s for s in t.split("\u3000") if s]
    if len(items) < 3:
        return False
    if max(len(s) for s in items) > 5:
        return False
    return sum(1 for s in items if len(s) >= 2) >= max(2, int(0.8 * len(items)))


def tidy_notes(blocks):
    """注区收尾：去掉栏名「注释」、剥掉粘在注号前的「注释」、清掉注里的制表符与空括号。

    ① 三上 2.1 这种「右栏注释」页每首诗前面印一个小字「注释」，收进节末注区后就成了
       「注释 / ①〔洞〕… / 注释 / ①〔寒山〕…」，一栏名重复两遍；栏名本身没有信息量
       （注区就在那儿摆着），紧跟注号时直接去掉。
    ② 三下 4.1、四下 1.r 这类页把栏名和第一条注排在同一行：`注释①	〔清明〕我国传统…`，
       读出来前面就多了两个字。剥掉前缀后若只剩栏名，整块丢掉。
    ③ 注里夹着排版的制表符（`①	〔萧萧〕`）；注音被 `fill_pinyin` 抽走后可能留下空括号
       （「也叫蛐（）蛐」），一并清掉。
    """
    out = []
    for i, b in enumerate(blocks):
        if b.get("kind") != "note" or b.get("keep"):
            out.append(b)
            continue
        t = b.get("t") or ""
        t = t.replace("\t", "").replace("\u3000", "").strip()
        if re.match(r"^注\s*释(?=[①②③④⑤⑥⑦⑧⑨⑩])", t):
            t = re.sub(r"^注\s*释", "", t)
        t = re.sub(r"[（(]\s*[）)]", "", t)
        if t in ("注释", "注解") or not t:
            nxt = blocks[i + 1] if i + 1 < len(blocks) else None
            if (nxt and nxt.get("kind") == "note"
                    and NOTE_START.match((nxt.get("t") or "").strip())):
                continue           # 栏名后面紧跟注号：栏名多余
            if not t:
                continue
        if t != b.get("t"):
            b = dict(b)
            b["t"] = t
            b["segs"] = [[t, None]]
        out.append(b)
    return out


def _serial_space(b):
    """字表条目「3爸妈」补成「3 爸妈」：教材里有的行带制表符、有的直接贴字，排在一起一高一矮。"""
    m = re.match(r"^(\d{1,2})(?=[\u4e00-\u9fff])", b.get("t") or "")
    if not m or not b.get("segs"):
        return b
    k = m.end()
    b = dict(b)
    b["t"] = b["t"][:k] + " " + b["t"][k:]
    sg0 = b["segs"][0]
    if sg0[0][:k] == b["t"][:k].rstrip() and sg0[0][:k + 1] != b["t"][:k + 1]:
        b["segs"] = [[sg0[0][:k] + " " + sg0[0][k:]] + list(sg0[1:])] + list(b["segs"][1:])
    return b


def split_serial(b, min_marks=2):
    """识字表、写字表：一页排成两三列，按 y 合行就把几列串成一条了。

    一上 9.1 里读到的是「1\t天地人你我他2\t一二三四五上下3\t口耳目手足站坐…」，
    顺序是横着跳的。这里按「课号 + 制表符」这个锚点拆回逐课一条，字和拼音一个都不丢；
    拆出来的块如果原本被认成生字行（glyph），一律降成 terms——附录字表是 16px 小字，
    不是 34px 课内生字条。
    """
    segs = b.get("segs") or []
    if b.get("kind") not in ("body", "glyph", "terms"):
        return [b]
    text = "".join(s for s, _ in segs)
    # 制表符不一定在（有的页数字后面直接跟字），所以锚点认「数字 + 制表符/汉字」。
    # 字表页还要认「数字 + 空格」：一上 p106 顶部两栏「10 白菜西瓜果13 蓝云草原」的
    # 制表符早被连成空格了，只认制表符就一个锚点都找不到，13/14 两课永远并在前一课后面。
    # 别的页维持原判据——正文里「2026 年」「3 个人」这种散数字不能拿来切段。
    pat = (r"(?<![0-9])\d{1,2}(?=[\t ]*[\u4e00-\u9fff])" if _COLS["on"]
           else r"(?<![0-9])\d{1,2}(?=[\t\u4e00-\u9fff])")
    marks = [m.start() for m in re.finditer(pat, text)]
    # 紧跟在「年/月/日」后面的数字是日期不是课号（五上 6.3 落款「2022 年 6 月 1 日于问天阁」）。
    # 只有锚点本身如此才剔掉：一上写字表第 4 课「日火田禾」以「日」起头是字，不是日期。
    marks = [i for i in marks if text[i - 1:i] not in ("年", "月", "日")]
    if len(marks) < min_marks:
        return [b]
    bounds = ([0] if marks[0] > 0 else []) + marks + [len(text)]
    # 只认字表那种形状：每段都是「课号 + 十来个汉字」，没有标点、没有字母。
    # 正文里「3 个人」「2026 年」这种散数字不满足，不会被拆。
    for pt in (text[a:z] for a, z in zip(bounds, bounds[1:])):
        bare = re.sub(r"^\d{1,2}[\t ]*", "", pt)
        if re.search(r"[，。！？；：、（）《》“”]", bare) or re.search(r"[A-Za-z]", bare):
            return [b]
        if len(HAN.findall(bare)) > 22:
            return [b]
    spans, pos = [], 0
    for s, _ in segs:
        spans.append((pos, pos + len(s))); pos += len(s)
    out = []
    for a, z in zip(bounds, bounds[1:]):
        sub = []
        for (s0, s1), sg in zip(spans, segs):
            if s1 <= a or s0 >= z:
                continue
            lo, hi = max(a, s0), min(z, s1)
            sub.append([sg[0][lo - s0:hi - s0]] + list(sg[1:]))
        sub = [[x[0].replace("\t", " ")] + list(x[1:]) for x in sub]
        t = "".join(x[0] for x in sub)
        if not t.strip():
            continue
        nb = dict(b); nb["segs"] = sub; nb["t"] = t
        if nb.get("kind") == "glyph":
            nb["kind"] = "terms"
            nb.pop("spread", None)
        out.append(_serial_space(nb))
    # 识字表是两列并排，按 y 合行后同一行里是「左列课号…右列课号…」，读起来跳号
    # （5、8、6、9、7）。同一行内课号不会重复，按课号排一下就是教材顺序。
    if len(out) > 1 and all(re.match(r"^\d{1,2}", x["t"]) for x in out):
        nums = [int(re.match(r"^(\d{1,2})", x["t"]).group(1)) for x in out]
        if len(set(nums)) == len(nums) and nums != sorted(nums):
            out.sort(key=lambda x: int(re.match(r"^(\d{1,2})", x["t"]).group(1)))
    return out or [b]


def order_serial_nums(blocks):
    """识字表、写字表：一页两栏交错摆，跨块的课号还是跳着读（3、4、5、8、6、9、7）。

    split_serial 只在一条块内部排课号；一上 9.1 的 p105 下半是左栏 3/5/6/7、右栏
    4/8/9，拆完仍按 y 交错。这里按页扫：连续的「课号块」算一段，以非课号块
    （「语文园地X」「识字」「阅读」这些小标签）分段，段内课号不重复就按课号排一遍。
    课号有重复说明这一段混了两个栏目（识字表 1–4 与拼音单元 3–9 都在一页上），
    分不清就一律不动。
    """
    def num(b):
        m = re.match(r"^(\d{1,2})[ \u3000]?(?=[\u4e00-\u9fff])", b.get("t") or "")
        return int(m.group(1)) if m else None

    out = list(blocks)

    def flush(idxs):
        if len(idxs) < 2:
            return
        nums = [num(out[k]) for k in idxs]
        if len(set(nums)) != len(nums) or nums == sorted(nums):
            return
        picked = sorted((out[k] for k in idxs), key=num)
        for k, b in zip(idxs, picked):
            out[k] = b

    i = 0
    while i < len(out):
        page, seg = out[i].get("page"), []
        j = i
        while j < len(out) and out[j].get("page") == page:
            if num(out[j]) is None:
                flush(seg)
                seg = []
            else:
                seg.append(j)
            j += 1
        flush(seg)
        i = j
    return out


def tidy_section(blocks, marks=frozenset()):
    blocks = tidy_sec(join_pages(blocks), marks)
    # 附录字表页（识字表、写字表）串列的块在这里拆开，后面几步都按拆好的逐课条目走
    blocks = [x for b in blocks for x in split_serial(b)]
    if _COLS["on"]:
        # 两栏交错的那几页：先把「3爸妈」补成「3 爸妈」，跨块课号再排一遍
        blocks = [_serial_space(b) for b in blocks]
        blocks = order_serial_nums(blocks)
    for b in blocks:
        if b["kind"] != "glyph":
            if b["kind"] == "poem":
                b["lines"] = [fix_quotes(ln) for ln in b["lines"]]
            elif b.get("segs"):
                b["segs"] = fix_quotes(b["segs"])
        # 全角空格只剩生字行有用（「天　地　人」靠它分词），正文/儿歌/课后题里的都是版面填充
        if b["kind"] != "glyph":
            if keep_seps(b):
                continue
            if b["kind"] == "poem":
                b["lines"] = [[[s.replace("\u3000", ""), p] for s, p in ln] for ln in b["lines"]]
            elif b.get("segs"):
                b["segs"] = [[s.replace("\u3000", ""), p] for s, p in b["segs"]]
            if b.get("t"):
                b["t"] = b["t"].replace("\u3000", "")
    # 生字行最后过一遍：一个字只留一次（会认表和写字表常把同一个字排两遍，
    # 而且 PDF 抽出来的字常带尾随空格，得先 strip 才认得出是同一个字）
    # 词表不能这么收：「迎上去　穿衣裳　甩手」那一行里「上」「去」是词的一部分，
    # 收重字会把「追上去」削成「追」。判「是不是生字条」用字表（is_glyph_sheet），
    # 不靠有没有间隔——二上 p4 的生字条里也夹着一处宽间隔。
    for b in blocks:
        if b["kind"] != "glyph":
            continue
        if is_glyph_sheet(b, marks):
            # 生字条的间隔是排版留白，不是词条分隔：先清掉再收重字
            b["segs"] = [[s.replace("\u3000", ""), p] for s, p in b.get("segs") or []]
            b["t"] = (b.get("t") or "").replace("\u3000", "")
        elif b.get("spread"):
            continue
        seen, segs = set(), []
        for s, p in b.get("segs") or []:
            one = s.strip()
            if not one:
                # 整段就是全角空格的 seg：词表（terms）靠它把词条分开，别当空 seg 丢掉
                if s and not s.strip("\u3000"):
                    segs.append([s, None])
                continue
            # 一个 seg 可能是「斧缓浊丈」一整串，得拆到字才比得出重复
            for ch in one:
                if ch in seen:
                    continue
                seen.add(ch)
                segs.append([ch, p if len(one) == 1 else None])
        b["segs"] = segs
        b["t"] = "".join(s for s, _ in segs)
    # 脚注和图注在教材页脚，位置常被夹在两句正文之间（跨页时尤其明显）。
    # 统一挪到节末，正文才读得连贯。旁批（keep）例外：它的意思就长在它贴的那一段旁边。
    notes = [b for b in blocks if b["kind"] == "note" and not b.get("keep")]
    return tidy_notes([b for b in blocks if b["kind"] != "note" or b.get("keep")] + notes)


STROKE_VOCAB = set("横竖撇点捺提折钩弯斜卧")
STROKE_NAMES = set("""
横 竖 撇 点 捺 提 横折 横撇 横钩 竖折 竖弯 竖提 竖钩 撇折 撇点 弯钩
斜钩 卧钩 横折折 横折弯 横折提 横折钩 横斜钩 竖折折 竖折撇 竖弯钩
横折折折 横折折撇 横折弯钩 横撇弯钩 竖折折钩 横折折折钩
""".split())


def stroke_names_table(pg):
    """笔画名称表（一上 9.3）→ 六列表；笔画形状列是画的，例字多是红字。

    这一页的「名称」格是宽字距排的 1–5 个字：5 字的「横折折折钩」几乎撑满整格，末字
    「钩」的起点离「例字」列只有 0.03，按列位归位必然把它划到例字格去。名称一共就这
    32 个，所以改成「先拼行内文字，再用名称表从左贪婪切最长」——「弯钩横折折折钩」切
    成「弯钩」+「横折折折钩」，剩下的才归例字（一上 9.3 只有第一行的「一」）。
    """
    want = ["笔画", "名称", "例字", "笔画", "名称", "例字"]
    lns = [ln for ln in page_lines(pg) if ln.get("runs")]
    if len(lns) < 9:
        return None
    head_i = None
    for i, ln in enumerate(lns):
        if [re.sub(r"\s", "", t) for _x, t in _row_cells(ln)] == want:
            head_i = i
            break
    if head_i is None:
        return None
    cols = [x for x, _t in _row_cells(lns[head_i])]
    mid = (cols[2] + cols[3]) / 2          # 左右两张表之间的空白
    rows = [want]
    for ln in lns[head_i + 1:]:
        segs = {"l": [], "r": []}
        inside = False
        for r in ln.get("runs") or []:
            t = re.sub(r"\s", "", r.get("t") or "")
            if not t:
                continue
            x = r.get("x", 0.0)
            if x < cols[0] - 0.02 or x > cols[-1] + 0.08:
                inside = False     # 页码、页脚这类落在表外的行不属于这张表
                break
            inside = True
            # 只用列位中点甩掉字形列（形状是画的，偶尔带文字层也不进表）
            if next((j for j in range(5) if x < (cols[j] + cols[j + 1]) / 2), 5) in (0, 3):
                continue
            segs["l" if x < mid else "r"].append((x, t))
        if not inside:
            continue
        row = [""] * 6
        for side, ki, ke in (("l", 1, 2), ("r", 4, 5)):
            s = "".join(t for _x, t in sorted(segs[side]))
            if not s:
                continue
            nm = next((s[:L] for L in range(min(5, len(s)), 0, -1) if s[:L] in STROKE_NAMES), "")
            row[ki], row[ke] = nm, s[len(nm):]
        if sum(1 for c in row if c) >= 2:
            rows.append(row)
    if len(rows) < 9:
        return None
    return rows


def appendix_table(pg, glyph_head):
    """附录名称表（笔画名称表 / 常用偏旁名称表）→ 六列表；字形列是画的，留空。

    「笔画名称表」（一上 9.3）和「常用偏旁名称表」（一上 9.4、一下 9.3）是同一个版面：
    左一张、右一张，各三列「字形｜名称｜例字」，表头一行六格。字形列在 PDF 里是画笔画的
    形状，文本层没有字；例字多数也印成红字，只有零星几个黑字（一上 9.3 第一行的「一」）。
    所以别让通用 table_marks 去认：它按「每列至少出现两次」筛列，会把只有表头有字的字形列
    筛掉，再把表头「偏 旁｜名 称」并成一格「偏 旁名 称」，剩下的名称又按 4 条一行排成散块。

    这里按表头六格定列位，正文逐 run 落到「名称／例字」四格里。判据卡死：
      · 表头必须正好六格 = glyph_head／名称／例字 ×2；
      · 表头以下 ≥8 行、每行至少落两格（图形格的空行不算）；
      · 字形列里出现字一律不收（画出来的字形偶尔带文字层，一上「亠」就是这样）。
    """
    want = [glyph_head, "名称", "例字", glyph_head, "名称", "例字"]
    lns = [ln for ln in page_lines(pg) if ln.get("runs")]
    if len(lns) < 9:
        return None
    head_i = None
    for i, ln in enumerate(lns):
        if [re.sub(r"\s", "", t) for _x, t in _row_cells(ln)] == want:
            head_i = i
            break
    if head_i is None:
        return None
    cols = [x for x, _t in _row_cells(lns[head_i])]
    rows = [want]
    for ln in lns[head_i + 1:]:
        # 逐 run 归位，不先切格：「名称」格里常是一个宽字距的整串（一下「两点水」w=0.166，
        # 右边缘直接压到「例字」列上），按格缝切会把它和例字黏成一格「两点水凉减」。
        # 归位用「本列起点到下一下列起点前」，不能按最近列取——名称格是宽字距，
        # 「立刀旁」三个 run 从 0.182 排到 0.274，离列位差到 0.05。
        grid = [""] * 6
        ok = False
        for r in ln.get("runs") or []:
            t = re.sub(r"\s", "", r.get("t") or "")
            if not t:
                continue
            x = r.get("x", 0.0)
            if x < cols[0] - 0.02 or x > cols[-1] + 0.08:
                ok = False        # 页码、页脚这类落在表外的行不属于这张表
                break
            # 列位分界取相邻列中点：名称格是宽字距左对齐，5 字的「横折折折钩」起点比表头
            # 「名 称」还靠左 0.02 以上，按「列位 + 容差」归位会把首字丢进字形列。
            k = next((j for j in range(5) if x < (cols[j] + cols[j + 1]) / 2), 5)
            if k in (0, 3):
                continue          # 字形列是画的；偶尔带出文字层（一下「亠」）也不进表
            grid[k] += t
            ok = True
        if ok and sum(1 for c in grid if c) >= 2:
            rows.append(grid)
    if len(rows) < 9 or not any(r[3] for r in rows):
        return None
    return rows


def build_section(sec, pages, ren_order=(), marks=(), mode=""):
    # 切栏只在附录字表页开：这几页是「课号+字串」的并列栏目，不切就会把左右栏连着读。
    # 正课页虽然也可能排出双栏（二下 1.1 的古诗、二上 2.3 的儿歌），但那是有意的对读排版，
    # 切开会把一行诗劈成两块，所以那里一律不切。
    # 偏旁名称表、笔画名称表虽然也是多列，但它们是规矩的三四列表格，靠 table_marks 成表更准；
    # 切栏会把表头切成「笔画／名称／例字」三条，反而丢了表格结构。
    _COLS["on"] = bool(re.search(r"识字表|写字表", sec.get("title") or ""))
    blocks, used = [], []
    for n in section_pages(sec):
        pg = pages.get(str(n))
        if not pg:
            continue
        used.append(n)
        jr_notes = []
        if _JR["on"]:
            # 初中：先把正文主栏切出来，旁批与页脚注释单独成块（见 jr_strip）
            pg, jr_notes = jr_strip(n, pg)
        # 附录两种名称表先认：都是六列表，字形列是画的，通用判据认不出来（见 appendix_table）。
        app = stroke_names_table(pg) or appendix_table(pg, "偏旁")
        if app:
            blocks.append({"kind": "table", "rows": app, "cols": 6,
                           "t": "\n".join("\u3000".join(c for c in row if c) for row in app),
                           "keep_fw": True, "page": n, "y": 0.12})
            continue
        rows = [line_obj(ln) for ln in table_marks(col_seps(page_lines(pg)))]
        rows = pull_side_notes(rows)
        rows = [r for r in rows if r["t"].strip()]
        body = [r for r in rows if r["kind"] == "body"]
        if len(body) >= 3 and all(len(r["t"].strip()) == 1 for r in body):
            blk = dict(glyph_block(body, ren_order), page=n)
            blk["y"] = round(min(r["y"] for r in body), 3)
            blocks.append(blk)
            continue
        page_blocks = []
        for b in group_rows(rows):
            blk = finish_block(b)
            if blk:
                blk["page"] = n
                # y 留着是为了把 PDF 里单独抠出来的插图插回正文对应位置
                blk["y"] = round(b.get("_y") if b.get("_y") is not None
                                 else b["rows"][0]["y"], 3)
                page_blocks.append(blk)
        page_blocks = tidy_page(page_blocks)
        # 「短行、左端齐」只是诗的**必要条件**，还得分清两类假诗：
        # ① 整块没有一行以标点收尾——那是横排的词语/生字行（拼音单元的「爸爸/妈妈」、
        #    写字表「田田/四四/白白」、附录识字表「1 天地人你我他」），排成居中诗读不懂；
        #    带课本行号（\t）的按正文排，其余按小字词表排、行间用全角空格分开。
        # ② 页顶（y<0.07）只有两三行、首行还停在半个词上——上一页正文续下来的那半句
        #    （二上 4.3「景物一片朦胧，就像童话中」/「的仙境。」），并回上一段正文。
        for i, b in enumerate(page_blocks):
            if b.get("kind") != "poem":
                continue
            lines = b.get("lines") or []
            if not lines:
                continue
            ends = [bool(re.search(r"[，。！？；：、…？！”』」）)]$",
                                "".join(s for s, _ in ln).rstrip())) for ln in lines]
            if _JR["on"] and sum(ends) * 2 <= len(ends):
                # 初中正文是单栏折行：一段散文折成七行，行尾大多停在句中（《春》
                # 「…树上仿佛已经满是／桃儿、杏儿、梨儿。花下／成千成百的蜜蜂嗡嗡地闹…」），
                # 按「短行、左端齐」会被当成诗。诗句很少有一半以上行停在句中，用它区分。
                b["kind"] = "body"
                b["t"] = "".join("".join(s for s, _ in ln) for ln in lines)
                b["segs"] = [seg for ln in lines for seg in ln]
                b.pop("lines", None)
                continue
            if not lines:
                continue
            cont = (i == 0 and (b.get("y") or 0) < 0.07 and len(lines) <= 3 and not ends[0])
            if not any(ends) or cont:
                b["kind"] = "body"
                sep = ""
                if not any(ends) and not any("\t" in "".join(s for s, _ in ln) for ln in lines):
                    b["kind"], sep = "terms", "\u3000"
                b["t"] = sep.join("".join(s for s, _ in ln).strip() for ln in lines)
                b["segs"] = [seg for j, ln in enumerate(lines) for seg in
                             ([["\u3000", None]] if (sep and j) else []) + ln]
                b.pop("lines", None)
        blocks.extend([b for b in (jr_notes or []) if b.get("kind") == "author"])
        blocks.extend(page_blocks)
        if jr_notes:
            # 旁批与页脚注释按 y 落回原位：它们不进正文合段与诗判据，但要占住自己的位置
            blocks.extend([b for b in jr_notes if b.get("kind") != "author"])
    blocks = tidy_section(blocks, marks)
    # 附录字表页（识字表、写字表、偏旁名称表、笔画名称表）整页都是小字表，
    # 页里的「生字行」不是课内生字条，别按 34px 大字铺开
    if re.search(r"(识字表|写字表|偏旁名称表|笔画名称表)", sec.get("title") or ""):
        for b in blocks:
            if b.get("kind") == "glyph":
                b["kind"] = "terms"
                b.pop("spread", None)
    blocks = _yard_terms(blocks, sec)
    blocks = _spread_terms(blocks, marks)
    blocks = _rstrip_blocks(blocks)
    if _JR["on"]:
        blocks = _join_lead_punct(blocks)
        blocks = _split_exercises(blocks)
    if _JR["on"] and _JR.get("light"):
        blocks = _poem_headings(blocks)
    chars = sum(len(re.sub(r"\s", "", b["t"])) for b in blocks)
    han = sum(len(HAN.findall(b["t"])) for b in blocks)
    stat = {"chars": chars, "han": han, "filled": 0}
    if mode:
        fill_rec({"blocks": blocks}, stat, mode, frozenset(marks or ()))
    py = sum(1 for b in blocks for s in _all_segs(b) if s[1])
    stat["pinyin"] = py
    return {"no": sec["no"], "pages": used, "blocks": blocks, "stat": stat}


EXER_HEADS = ("思考·探究·积累", "积累拓展", "读读写写", "思考探究")
EXER_SPLIT = re.compile(r"(?<=[。？！])(?=[一二三四五六七八九十][^\s，。、；：！？])")


def _split_exercises(blocks):
    """初中课后题「思考·探究·积累 一…二…三…」并成一大段 → 栏目名单独一行、每题一段。

    教材里这四五道题是分条排的，文本层把栏目名和题号一起接了进来，读成一整块
    「…思考·探究·积累一在作者笔下…二课文读起来…三作者把春天比作…」。
    """
    out = []
    for b in blocks:
        t = b.get("t") or ""
        head = next((h for h in EXER_HEADS if t.startswith(h)), None)
        if b.get("kind") != "body" or not head:
            out.append(b)
            continue
        parts = [p.strip() for p in EXER_SPLIT.split(t[len(head):]) if p.strip()]
        if len(parts) < 2:
            out.append(b)
            continue
        out.append({"kind": "note", "t": head, "segs": [[head, None]], "label": True})
        for p in parts:
            out.append({"kind": "body", "t": p, "segs": [[p, None]]})
    return out


LEAD_PUNCT = "，。、；：！？…）】》」』”’"


def _poem_headings(blocks):
    """诗词课的题名：被生字条判据接管的那几行（「次北固山下」「闻王昌龄左迁龙标遥有此寄」）
    改回题名块，页面按诗题排而不是排成 34px 的生字条。生字条自己带 spread 标记，题名没有。
    """
    out = []
    for b in blocks:
        if (b.get("kind") == "glyph" and not b.get("spread")
                and 2 <= len(HAN.findall(b.get("t") or "")) <= 12
                and not any(s[1] for s in b.get("segs") or [])):
            b = dict(b, kind="work")
            b.pop("spread_items", None)
        if (b.get("kind") == "body" and 2 <= len(HAN.findall(b.get("t") or "")) <= 8
                and not re.sub(r"[\u4e00-\u9fff·]", "", b.get("t") or "")):
            # 词牌加题目这种带「·」的题名（「天净沙·秋思」）没被生字条判据接管，
            # 混在正文里；整块只有汉字和间隔号、又很短，就是题名
            b = dict(b, kind="work")
        if (b.get("kind") == "work" and out and out[-1].get("kind") == "work"
                and 2 <= len(HAN.findall(b.get("t") or "")) <= 4):
            # 诗题下面紧挨着的两三个字是著者行（「观沧海」下的「曹操」、「次北固山下」下的「王湾」）
            b = dict(b, kind="author")
        if b.get("kind") == "body" and out and out[-1].get("kind") == "author":
            # 著者行后面紧跟的短句串是诗（《天净沙·秋思》《闻王昌龄…》整首排成一行的样子），
            # 按句号逗号加接过行，排成诗行
            parts = [p for p in re.split(r"(?<=[。；，])", b.get("t") or "") if p.strip()]
            if 3 <= len(parts) <= 12 and all(len(HAN.findall(p)) <= 9 for p in parts):
                b = {"kind": "poem", "lines": [[[p, None]] for p in parts],
                     "t": "\n".join(parts)}
        out.append(b)
    return out


def _join_lead_punct(blocks):
    """以标点开头的正文块并回上一个正文块。

    初中正文页里有「图片把一行逼断」的情形（《从百草园到三味书屋》的正文绕作者像排），
    栏缝判据把这一行切成两段，后半段就成了「，可用猜读法或暂时跳过去，留待读」这种
    以逗号开头的孤块，check_chn_text 会判「上一行被切断」。
    """
    out = []
    for b in blocks:
        t = (b.get("t") or "").lstrip()
        if b.get("kind") == "body" and t[:1] in LEAD_PUNCT:
            for i in range(len(out) - 1, -1, -1):
                p = out[i]
                if p.get("kind") == "body" and p.get("segs"):
                    p["segs"] = list(p["segs"]) + list(b.get("segs") or [])
                    p["t"] = "".join(s for s, _ in p["segs"])
                    break
            else:
                out.append(b)
            continue
        out.append(b)
    return out


def _all_segs(b):
    if b["kind"] == "poem":
        out = []
        for ln in b["lines"]:
            out.extend(ln)
        return out
    return b.get("segs") or []


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    book = argv[1]
    only = None
    dump = False
    for a in argv[2:]:
        if a == "--dump":
            dump = True
        elif a == "--report":
            dump = True
        else:
            only = a
    sec_p = ROOT / "data" / "sections" / f"{book}.json"
    pt_p = ROOT / "data" / "derived" / "chn" / book / "pages_text.json"
    for p in (sec_p, pt_p):
        if not p.exists():
            raise SystemExit(f"缺文件：{p}")
    data = json.loads(sec_p.read_text(encoding="utf-8"))
    pages = json.loads(pt_p.read_text(encoding="utf-8"))["pages"]
    chars_p = ROOT / "data" / "derived" / "chn" / book / "chars.json"
    chars = json.loads(chars_p.read_text(encoding="utf-8")) if chars_p.exists() else {}
    out = {"book": book, "sections": {}}
    mode = ("all" if book in FULL_PY_BOOKS
            else "mark" if book in MARK_PY_BOOKS else "")
    _JR["on"] = book in JR_BOOKS      # 初中六册：正文主栏 + 旁批 + 页脚注释三栏分开读
    _JR["light"] = False
    for sec in data["sections"]:
        if only and sec["no"] != only:
            continue
        if book in JR_BOOKS:
            # 诗词课：诗行短、诗题与注释挤在页边，行内空隙判据会把诗切碎，所以不做左右栏切分；
            # 但页脚注释与旁批坐标字母照样要剥，否则注释直接插进诗句。
            _JR["on"] = True
            _JR["light"] = jr_is_poem(sec)
        rec0 = (chars.get("sections") or {}).get(sec["no"]) or {}
        # 初中语文的 chars.json 是不同的形状：该节直接就是字表数组（无会认/会写之分），
        # 字也是自动注音（src=auto）而不是教材原注音。所以：整条当「会认」用于图上描边与字卡，
        # 但不给正文注音——初中教材本来不注音，硬加 ruby 是伪造版面。
        if isinstance(rec0, list):
            ren = [r.get("c") for r in rec0 if isinstance(r, dict) and r.get("c")]
            xie = []
        else:
            ren = [r.get("c") for r in (rec0.get("ren") or []) if r.get("c")]
            xie = [r.get("c") for r in (rec0.get("xie") or []) if r.get("c")]
        rec = build_section(sec, pages, ren, marks=set(ren) | set(xie), mode=mode)
        out["sections"][sec["no"]] = rec
        if dump:
            st = rec["stat"]
            print(f"\n===== {sec['no']} {sec['title']}  页{rec['pages']} "
                  f"字{st['chars']} 汉字{st['han']} 注音{st['pinyin']}")
            for b in rec["blocks"]:
                if b["kind"] == "poem":
                    body = " / ".join("".join(s for s, _ in ln) for ln in b["lines"])
                else:
                    body = b["t"]
                pys = [s[1] for s in _all_segs(b) if s[1]]
                tail = f"   〔注音 {len(pys)}〕" if pys else ""
                print(f"  [{b['kind']:5}] {body}{tail}")
    if dump and only:
        return
    dst = ROOT / "data" / "derived" / "chn" / book / "text_blocks.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tot = sum(v["stat"]["chars"] for v in out["sections"].values())
    py = sum(v["stat"]["pinyin"] for v in out["sections"].values())
    print(f"{book}: {len(out['sections'])} 节，正文 {tot} 字，带注音 {py} 字 → "
          f"{dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv)

