# -*- coding: utf-8 -*-
"""高中语文教材 PDF 的版面重建：页 → 块（篇名 / 作者 / 正文段 / 诗句 / 注释 / 学习提示）。

与数学那套（hs_text / hs_layout）分开，因为难点不同：
  · 数学的难在「公式、竖式、三线表」，语文的难在「注释配对」与「长文跨页」；
  · 语文文字层干净（宋体：12pt 正文、9pt 注释、21pt 篇名），不需要字形解码，但
    PDF 的行在注释标记处会被切开，所以这里按「行簇（row）」重组，不按 PDF 的行。

四条判据（都是量出来的，不看语义猜）
1. 页脚带 y > 780：印刷页码 + 「语文 必修上/下册」+「仅供个人学习使用」，丢掉。
2. 行簇：同一页内 y0 相差 < 4pt 的 span 合成一行；标记（RopeSequenceNumber，7pt）
   按 x 落位，换算成行内字符位置。
3. 注释区：本页第一条「9pt 且以标记开头」的行簇以下全是注释，按两栏读（左 x<300）。
4. 诗与文：一篇里「窄行（宽度 < 420pt）」占比 > 55% 且窄行左缘一致 → 诗，逐行保留；
   否则散文，行首缩进（x0 ≥ 左缘 +16pt）才算新段，其余并入上一行。
"""

from __future__ import annotations

import re
import statistics

import pymupdf as fitz

FOOT_Y = 788.0
NOTE_SIZE = (8.0, 11.0)
BODY_SIZE = (11.0, 13.5)
TITLE_SIZE = 19.0
MARK_MAX = 4
COL_SPLIT = 300.0
ROW_TOL = 6.0           # 同一行的 span 基线可能差 5pt（PDF 分段排版造成），放到 6
NARROW = 420.0          # 版心宽约 460–480pt，窄于此算「没写满」
VERSE_RATIO = 0.55


def open_book(pdf: str):
    return fitz.open(pdf)


def is_mark(span) -> bool:
    """正文上标记（7pt）。注释条目的标签是同一套字体但 9pt，不能算标记。

    标记只留「页内出现次序」，真号按篇内顺序重编（见 renumber）。

    字形判据不能只收 ASCII：教材的注释编号超过 26 条后，字体回退会吐出假名/希腊字母
    （《登泰山记》第 30 条是「ホ〔圜〕」，第 27–29 条是 @7/@8/@9）。只要求「不含汉字」，
    就能把这些回退字形也算回标记，否则正文少数一处、页底多出一条，对账永远差 1。
    """
    t = span["text"].strip()
    if span["size"] >= 8 or not 0 < len(t) <= MARK_MAX:
        return False
    if span["size"] < 4.5:
        # 教材里还有 3pt 的 KentenGeneric 圈点强调记号（必修下 p83「正是他」后面那枚 '3'），
        # 它也是「小字号 + 不含汉字」，不设下限就在一篇里凭空多出 1 条标记，对账永远差 1。
        return False
    if any("\u4e00" <= ch <= "\u9fff" for ch in t):
        return False
    if any(ch in "，。、；：？！“”‘’（）()《》〔〕\u3000 " for ch in t):
        return False
    return True


def page_offset(doc) -> int:
    """印刷页码 → PDF 索引的偏移（页码在页脚带，文字层里排在正文之前）。"""
    diffs = []
    for i in range(10, min(60, doc.page_count)):
        for blk in doc[i].get_text("dict")["blocks"]:
            if blk["type"] != 0:
                continue
            for ln in blk["lines"]:
                for sp in ln["spans"]:
                    s = sp["text"].strip()
                    if sp["bbox"][3] > FOOT_Y and re.fullmatch(r"\d{1,3}", s):
                        diffs.append(i + 1 - int(s))
    return int(statistics.mode(diffs)) if diffs else 0


def _cluster(spans, tol, col_key=False) -> list[dict]:
    """把 span 按基线归成行簇。col_key=True 时左右两栏不合并（注释区用）。

    用 origin（基线）而不是 bbox 顶边：同一视觉行里有的 span 顶边会高 5–6pt，按顶边归簇会拆成两行。
    """
    rows: list[dict] = []
    for sp in spans:
        col = (0 if sp["x0"] < COL_SPLIT else 1) if col_key and sp["size"] <= 9.5 else -1
        placed = False
        for r in reversed(rows[-4:]):
            if abs(sp["base"] - r["base"]) > tol:
                continue
            if col >= 0 and r["col"] >= 0 and col != r["col"]:
                continue
            r["spans"].append(sp)
            r["base"] = min(r["base"], sp["base"])
            r["col"] = col if col >= 0 else r["col"]
            placed = True
            break
        if not placed:
            rows.append({"spans": [sp], "base": sp["base"], "col": col})
    return rows


def _rows_to_lines(rows) -> list[dict]:
    out = []
    for r in rows:
        ss = sorted(r["spans"], key=lambda s: s["x0"])
        text, marks, size = "", [], 0.0
        prev_x1, prev_size = None, 0.0
        for s in ss:
            if s["mark"]:
                # 化学式/单位里的上标（C15H22O5 的 15、22；10-7 的 -7）也满足「小字号 + 字母数字」，
                # 会被当成注释标记，一篇里能多出三五条。判据：纯数字上标且前一个字是 ASCII
                # 字母数字时，它是公式的一部分，按普通字接回正文（角标位置丢掉，可接受）。
                if s["t"].isdigit() and text and re.fullmatch(r"[A-Za-z0-9]", text[-1]):
                    text += s["t"]
                    prev_x1, prev_size = s["x1"], s["size"]
                    continue
                # 标记压在缺字上时（「木直中绳，煣⑥以为轮」），空档出现在字与标记之间
                if prev_x1 is not None and s["x0"] - prev_x1 > 0.55 * max(prev_size, 10):
                    if not text.endswith("□"):
                        text += "□"
                marks.append(len(text))
                # 标记本身也占位，算空档时要从它右边量起，否则每枚上标后都会误判缺字
                prev_x1 = s["x1"] if prev_x1 is None else max(prev_x1, s["x1"])
                continue
            # 缺字兜底：文字层里没有字形的字符（如《劝学》的「煣」）会在行内留出空档，
            # 空档宽度超过半个字就补一个 □，别把两句直接粘在一起。
            if prev_x1 is not None and s["size"] >= 10:
                gap = s["x0"] - prev_x1
                if gap > 0.55 * max(prev_size, s["size"], 10):
                    text += "□"
            text += s["t"]
            size = max(size, s["size"])
            prev_x1, prev_size = s["x1"], s["size"]
        text = re.sub(r"[\u2002\u2003\u3000 \u00a0]+", "", text)
        if not text and not marks:
            continue
        body = [s for s in ss if not s["mark"]]
        out.append({"text": text, "marks": marks, "size": round(size, 1),
                    "lbl": any(s["lbl"] for s in ss),
                    "x0": min(s["x0"] for s in body) if body else ss[0]["x0"],
                    "x1": max(s["x1"] for s in body) if body else ss[0]["x1"],
                    "y0": min(s["y0"] for s in ss), "base": r["base"]})
    out.sort(key=lambda l: (round(l["base"], 1), l["x0"]))
    return out


def rows_of(page, pno=None) -> list[dict]:
    """一页拆成行簇：正文行（含 21pt 篇名 / 12pt 正文 / 7pt 标记）与注释行（9pt）分开归簇。

    分开的原因：注释是两栏排的，同一 y 上左右两栏各有一条，归成一行会把两条注释串起来。
    """
    spans = []
    for blk in page.get_text("dict")["blocks"]:
        if blk["type"] != 0:
            continue
        for ln in blk["lines"]:
            for sp in ln["spans"]:
                t = sp["text"]
                # PDF 里偶有 0x07 之类的控制符（「e\x07〔廿四桥…」），会把注释条目标签
                # 判坏、两条并成一条，先清掉
                t = "".join(ch for ch in t if ord(ch) >= 32)
                if not t.strip() or sp["bbox"][1] > FOOT_Y:
                    continue
                spans.append({"t": t, "size": round(sp["size"], 1),
                              "lbl": sp["font"].startswith("RopeSequenceNumber")
                              and 8.5 <= sp["size"] <= 9.6,
                              "x0": sp["bbox"][0], "x1": sp["bbox"][2],
                              "y0": sp["bbox"][1], "y1": sp["bbox"][3],
                              "base": sp["origin"][1],
                              "mark": is_mark(sp), "f": sp["font"]})
    body = [s for s in spans if s["size"] > 9.5 or s["mark"]]
    note = [s for s in spans if s["size"] <= 9.5 and not s["mark"]]
    for lst in (body, note):
        lst.sort(key=lambda s: (s["base"], s["x0"]))
    lines = _rows_to_lines(_cluster(body, ROW_TOL)) + \
        _rows_to_lines(_cluster(note, ROW_TOL, col_key=True))
    lines.sort(key=lambda l: (round(l["base"], 1), l["x0"]))
    for l in lines:
        l["page"] = pno
    return lines


LABEL_CHARS = ("a-z@#\\d" "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚"
               "㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿")
# 注释条目标签：字母（a…z）与顺序号字体（@5、#0）之外，自读课还用带圈数码（①②…）；
# 必修下册起词条改用「﹝…〕」半边括号，不能只认「〔」
NOTE_LABEL = re.compile(r"^[%s]{1,4}\s*(?=(?:[〔﹝〖］]|节?选自|摘选自|据|见|《))"
                        % LABEL_CHARS)


def split_zones(rows) -> tuple[list, list]:
    """注释区从页面正文之下起算：第一条「9pt + 标签 + 〔」的行。

    只看字号会被图注（9pt 的「毛泽东手书《沁园春·长沙》」）骗到，所以还要求它
    落在正文最后一行下方。早前按固定 y（base > 420）判，琵琶行那种正文只排到
    半页、右栏注释从 y≈377 起页就整条漏掉（第 63 页丢掉 o 条）。
    """
    maxb = max((l["base"] for l in rows if l["size"] >= 11.5), default=0.0)
    for i, l in enumerate(rows):
        if 0 < l["size"] <= 9.5 and l["base"] > maxb - 2 and \
                (l.get("lbl") or NOTE_LABEL.match(l["text"])):
            return rows[:i], rows[i:]
    return rows, []


SPLIT_ITEM = re.compile(r"(?<=[。；！？、》〕])(?=[a-z@#\d]{1,2}(?:〔|选自|《))")
# 同一行里后一条紧贴前一条、中间没有句末标点时也要拆（《风景谈》p49「…茎皮纤维长而坚c〔带住〕」）：
# 判据是「汉字后紧跟一个小写字母/数字 + 〔」，中文正文里不会出现这种组合。
SPLIT_TIGHT = re.compile(r"(?<=[\u4e00-\u9fff])(?=[a-z@#\d]{1,2}〔)")


def group_notes(note_rows, col_split=COL_SPLIT) -> list[str]:
    """注释两栏（左栏 x<300、右栏 x>=300，各自从上到下）；条目按「字母/数字标签 + 〔」判起点。"""
    cols = {"L": [], "R": []}
    for l in note_rows:
        cols["L" if l["x0"] < col_split else "R"].append(l)
    items = []
    for key in ("L", "R"):
        for l in cols[key]:
            # 一行里可能挤着两条（「…《秋声赋》。e〔廿四桥…」）、甚至后一条紧贴前一条
            # （「…茎皮纤维长而坚c〔带住〕」），所以先按两种判据切碎，再逐段归并。
            frags = []
            for f in SPLIT_ITEM.split(l["text"]):
                frags += SPLIT_TIGHT.split(f)
            for i, f in enumerate(frags):
                if NOTE_LABEL.match(f) or (i == 0 and l.get("lbl")):
                    items.append(f)
                elif items:
                    items[-1] += f
                else:
                    items.append(f)
    return [re.sub(r"\s+", "", s) for s in items]


def _join_rows(rows) -> dict:
    text, marks, off = "", [], 0
    for r in rows:
        marks += [m + off for m in r["marks"]]
        text += r["text"]
        off += len(r["text"])
    return {"text": text, "marks": marks}


def _merge_orphans(rows) -> list[dict]:
    """把「只有标记、没有字」的行簇并到邻近的正文行。

    典型：篇名右上角的出处脚注「①」被 PDF 单独画成一行（基线比篇名高），
    留成孤立行会让「标记数 = 注释数」对不上，也会丢号。
    """
    out: list[dict] = []
    pending: list[dict] = []
    for r in rows:
        if not r["text"] and r["marks"]:
            pending.append(r)
            continue
        if pending and r["text"]:
            pos = len(r["text"])
            r = dict(r)
            r["marks"] = sorted(r["marks"] + [pos] * len(pending))
            pending = []
        out.append(r)
    if pending:
        out += pending
    return out


def group_body(body_rows, title_size: float = None, sub_heads: bool = False,
               body_min: float = None, force_prose: bool = False) -> list[dict]:
    """正文成块：篇名 / 作者行 / 诗句 / 散文段。一篇之内按「诗 or 文」统一判定。

    sub_heads=True 时把 14pt 小节标题（「一记录家乡的人和物」这类）也收进块树，
    活动单元没有「学习提示」框，这些 14pt 行不进 tail、要当页内小标题排。
    body_min：正文字号下限。活动单元的「学习资源」是课外材料，正文排 10.5pt。
    """
    body_rows = _merge_orphans(body_rows)
    bmin = BODY_SIZE[0] if body_min is None else body_min
    # 诵读单元的篇名是 18pt（不是课文页的 21pt），调用方可传更低的阈值；
    # 只在「找篇名」这一步放宽，正文/作者行的 12pt 判据不动。
    ts = TITLE_SIZE if title_size is None else title_size
    titles = [i for i, l in enumerate(body_rows)
              if l["size"] >= ts and not re.fullmatch(r"[\d\s]+", l["text"])]
    if not titles:
        return []
    blocks: list[dict] = []
    for k, ti in enumerate(titles):
        end = titles[k + 1] if k + 1 < len(titles) else len(body_rows)
        part = [l for l in body_rows[ti:end]
                if bmin <= l["size"] <= BODY_SIZE[1] or l["size"] >= ts
                or (sub_heads and 13.5 < l["size"] < 16) or l["marks"]]
        title = body_rows[ti]
        blocks.append({"t": "title", "text": title["text"], "marks": title["marks"],
                       "y": title["y0"], "page": title.get("page")})
        part = part[1:]
        if not part:
            continue
        # 作者行：紧贴篇名、短、居中
        if (part[0]["x1"] - part[0]["x0"]) < 160 and part[0]["x0"] > 120 \
                and part[0]["y0"] - title["y0"] < 80:
            blocks[-1]["by"] = part[0]["text"]
            blocks[-1]["by_marks"] = part[0]["marks"]
            part = part[1:]
        if not part:
            continue
        # 诗/文判定与段首缩进都必须按「页」算：跨页的 x0 基准不一样
        # （如《师说》第三页正文被版画挤到右栏、整块 x0 右移 220pt），
        # 拿全篇中位数当左缘会把段首缩进吃平，整篇粘成一段。
        _emit_body(blocks, part, sub_heads=sub_heads, force_prose=force_prose)
    return blocks


def _emit_body(blocks: list, part: list, sub_heads: bool = False,
               force_prose: bool = False) -> None:
    """逐页判定「诗 or 文」，散文段落跨页续写（不因翻页断段）。

    sub_heads=True（活动单元）时，14pt 小节标题单独成 `h3` 块，不做诗/文判定。
    force_prose=True（活动单元）时一律按散文排：逻辑单元里 ①②③ 举例是「每行一句、
    左对齐缩进」，行末普遍收短、右缘参差，会被「右缘齐不齐」判成诗而整段居中。
    """
    prose: list[dict] = []

    def flush():
        if prose:
            b = _join_rows(prose)
            b["t"] = "p"
            # 块起始页与行首 y：插图要按「教材上的位置」落位（表格所在页的版块没有文字，
            # 只能靠页号 + 纵向位置定位）
            b["page"] = prose[0].get("page")
            b["y"] = prose[0].get("y0")
            blocks.append(b)
            prose.clear()

    pages = {}
    for r in part:
        pages.setdefault(r.get("page"), []).append(r)
    for pno, rows in pages.items():
        mx1 = max(l["x1"] for l in rows)
        mw = max(l["x1"] - l["x0"] for l in rows) or 1
        if sub_heads:
            # 活动单元：14pt 行是「一…/二…/三…」小节标题，其余是正文。
            # 必须按行序交替处理——先把全页 h3 收完再统一排正文，会把小节正文
            # 全推到本页最后一个 h3 后面（g1b「二善用多媒介」就是这么丢的）。
            rest = [r for r in rows
                    if not (13.5 < r["size"] < 16 and len(r["text"].strip()) <= 30
                            and not re.fullmatch(r"[\d\s]+", r["text"]))]
            # 这一页仍是「诗 or 文」一整块：用全页（含 h3）判，保持版面判断一致
            flush_right = sum(1 for l in rows if l["x1"] >= mx1 - 0.12 * mw) / len(rows)
            verse = (not force_prose) and flush_right < 0.6 and len(rest) >= 4 and \
                statistics.pstdev([l["x0"] for l in rest]) < 8
            for r in rows:
                if r not in rest:
                    flush()
                    blocks.append({"t": "h3", "text": r["text"].strip(), "marks": r["marks"],
                                   "page": r.get("page"), "y": r.get("y0")})
                    continue
                if verse:
                    blocks.append({"t": "verse", "text": r["text"], "marks": r["marks"]})
                    continue
                prev = prose[-1] if prose else None
                new_par = prev is not None and prev.get("page") == r.get("page") and (
                    r["x0"] - prev["x0"] >= 14
                    or mx1 - prev["x1"] > 1.4 * max(prev["size"], 10))
                if new_par:
                    flush()
                prose.append(r)
            flush()
            continue
        # 诗/文判定用「右边是否对齐」：散文整行拉齐右缘（x1 几乎相等，末行除外），
        # 诗行（含词，词也是逐行排的）每行都在句中收住，右缘参差。
        # 早前按「窄行占比」判会把《劝学》末页（整页只有 372pt 宽）误判成诗。
        mx1 = max(l["x1"] for l in rows)
        mw = max(l["x1"] - l["x0"] for l in rows) or 1
        flush_right = sum(1 for l in rows if l["x1"] >= mx1 - 0.12 * mw) / len(rows)
        left = statistics.mode([round(l["x0"]) for l in rows]) if rows else 0
        # 段首缩进要跟「本页出现最多的左缘」比，不能用中位数：《青蒿素》首页正文 291pt、
        # 引文 156pt，中位数落到 156，整页每一行都被判成段首。
        verse = (not force_prose) and flush_right < 0.6 and len(rows) >= 4 and \
            statistics.pstdev([l["x0"] for l in rows]) < 8
        if verse:
            flush()
            for l in rows:
                blocks.append({"t": "verse", "text": l["text"], "marks": l["marks"],
                               "page": l.get("page"), "y": l.get("y0")})
            continue
        for l in rows:
            prev = prose[-1] if prose else None
            # 断段只在本页内判：跨页时左缘/右缘基准都变了，一律视为续段。
            # 判据一：这一行比上一行右缩两个字（段首缩进）；判据二：上一行没顶到右缘
            # （中文不断词，行末收短就是上一段写完）。不用「本页统一左缘」，是因为
            # 图文绕排页里正文左缘、引文左缘会并存（《青蒿素》首页 291/156 混排）。
            new_par = prev is not None and prev.get("page") == l.get("page") and (
                l["x0"] - prev["x0"] >= 14
                or mx1 - prev["x1"] > 1.4 * max(prev["size"], 10))
            if new_par:
                flush()
            prose.append(l)
    flush()


def _drop_in_rects(rows, pno, skip_rects):
    """丢掉落在指定矩形里的行：表格 / 结构图那一块交给裁图，文字不再进正文。

    按「行中心」判定，避免把紧贴表格的正文行边角带走。`skip_rects` 是
    [(doc 页索引, (x0,y0,x1,y1)), ...]，与 `crop_png` 的矩形同源。
    """
    if not skip_rects:
        return rows
    keep = []
    for r in rows:
        cx = (r["x0"] + r["x1"]) / 2
        cy = (r["y0"] + r["base"]) / 2
        if any(page == pno and x0 <= cx <= x1 and y0 <= cy <= y1
               for page, (x0, y0, x1, y1) in skip_rects):
            continue
        keep.append(r)
    return keep


def extract_lesson(doc, pages, tag="", title_size=None, skip_rects=None) -> dict:
    """把一课（若干页）抽成块树；按篇切分后逐篇对账「标记数 = 注释数」。
    """
    body, notes = [], []
    for pno in pages:
        bl, no = split_zones(_drop_in_rects(rows_of(doc[pno - 1], pno), pno, skip_rects))
        body += bl
        notes += no
    blocks = group_body(body, title_size=title_size)
    lesson = {"blocks": blocks, "notes": group_notes(notes), "tag": tag}
    return lesson


def split_pieces(lesson) -> list[dict]:
    """一课可能含多篇（劝学 + 师说 同属第 10 课）：按篇名切开，注释按篇内顺序分配。"""
    blocks = lesson["blocks"]
    idx = [i for i, b in enumerate(blocks) if b["t"] == "title"]
    pieces = []
    for k, i in enumerate(idx):
        end = idx[k + 1] if k + 1 < len(idx) else len(blocks)
        pieces.append({"blocks": blocks[i:end]})
    return pieces


def renumber(piece: dict, notes: list[str]) -> dict:
    """篇内重编号：正文标记按出现次序（从左到右、从上到下）取号，注释条目同序。"""
    n = 0
    for b in piece["blocks"]:
        text = b["text"]
        pos_list = sorted(b["marks"])          # 先按升序定号，再按降序替换
        booked = [(pos, n + k + 1) for k, pos in enumerate(pos_list)]
        n += len(pos_list)
        for pos, num in sorted(booked, reverse=True):
            text = text[:pos] + "<SUP%d>" % num + text[pos:]
        b["text"] = text
        if b.get("by_marks"):
            by = b["by"]
            booked = [(pos, n + k + 1) for k, pos in enumerate(sorted(b["by_marks"]))]
            n += len(booked)
            for pos, num in sorted(booked, reverse=True):
                by = by[:pos] + "<SUP%d>" % num + by[pos:]
            b["by"] = by
    piece["notes"] = [re.sub(r"^\S{1,%d}(?=〔|选自|《)" % MARK_MAX, "<NOTE%d>" % (i + 1), t)
                      for i, t in enumerate(notes)]
    piece["n_marks"] = n
    return piece


TAIL_HEADS = ("学习提示", "单元学习任务", "单元研习任务")


def _slice_tail(body_rows) -> tuple[list, list]:
    """把「学习提示」「单元学习任务」及其后的行切出去：它们不属于课文正文。"""
    for i, l in enumerate(body_rows):
        if any(l["text"].startswith(h) for h in TAIL_HEADS):
            return body_rows[:i], body_rows[i:]
    return body_rows, []


def tail_segments(tail_rows) -> list[dict]:
    """把尾巴按 14pt 小标题切成段：学习提示属本课，单元学习任务属本单元。

    以前整段只认第一个标题，后面「单元学习任务」的 14pt 标题被当成普通行丢掉，
    它的正文就混进了「学习提示」的框里——单元任务既没独立页，也读不出是任务。
    """
    segs: list[dict] = []
    for r in tail_rows:
        head = next((h for h in TAIL_HEADS if r["text"].startswith(h)), None)
        if head and r["size"] >= 12.5:
            segs.append({"title": head, "rows": []})
            continue
        if segs:
            segs[-1]["rows"].append(r)
    for s in segs:
        s["text"] = _tail_text(s["rows"])
    return segs


def _tail_text(tail_rows) -> str:
    """学习提示/单元学习任务正文：丢掉大标题行，12pt 行按缩进并段。

    单元末尾除了「单元学习任务」，还常夹一个 14pt 的小标题（「学写小小说」这类写作专题）。
    早前只收 12pt，短文标题被当普通行丢掉，它的 11pt 正文就黏到上一条任务后面。
    这里把 14pt 短行标成 \\x01标题\\x01 单独一段，交给页面层排成小标题。
    """
    rows = [l for l in tail_rows
            if BODY_SIZE[0] <= l["size"] <= BODY_SIZE[1] or 13.5 < l["size"] < 16]
    if not rows:
        return ""
    body = [r for r in rows if r["size"] <= BODY_SIZE[1]]
    left = min((r["x0"] for r in body), default=0.0)
    paras, cur = [], []
    for r in rows:
        if 13.5 < r["size"] < 16:
            if cur:
                paras.append("".join(x["text"] for x in cur))
                cur = []
            paras.append("\x01%s\x01" % r["text"].strip())
            continue
        if r["x0"] >= left + 16 and cur:
            paras.append("".join(x["text"] for x in cur))
            cur = []
        cur.append(r)
    if cur:
        paras.append("".join(x["text"] for x in cur))
    return "\n".join(p.strip() for p in paras if p.strip())


def extract_pieces(doc, pages, tag="", title_size=None, act_mode=False,
                   skip_rects=None) -> list[dict]:
    """把一课（若干页）抽成「篇」列表，并把每页注释按篇的顺序分给各篇。

    一页里出现两篇时（如 85 页下半起《师说》），页底注释先属前一篇、后属后一篇，
    所以按「篇内标记数」从注释流水里顺序切，总量必须相等（不等就打出来）。

    act_mode=True：活动单元（家乡文化生活这类）。没有「学习提示」框，14pt 小节标题
    要留在正文里当小标题，因此不切 tail，并把 14pt 行收成 h3 块。
    """
    body, flat_notes = [], []
    for pno in pages:
        bl, no = split_zones(_drop_in_rects(rows_of(doc[pno - 1], pno), pno, skip_rects))
        body += bl
        # 注释必须逐页分组：两栏是按页分的，跨页混在一起会把左栏拼成一坨
        flat_notes += group_notes(no)
    if act_mode:
        tail = []
    else:
        body, tail = _slice_tail(body)
    blocks = group_body(body, title_size=title_size, sub_heads=act_mode,
                        body_min=(10.4 if act_mode else None), force_prose=act_mode)
    idx = [i for i, b in enumerate(blocks) if b["t"] == "title"]
    pieces = []
    for k, i in enumerate(idx):
        end = idx[k + 1] if k + 1 < len(idx) else len(blocks)
        pc = {"blocks": blocks[i:end]}
        n = sum(len(b["marks"]) for b in pc["blocks"]) + \
            sum(len(b.get("by_marks") or []) for b in pc["blocks"])
        pc["n_expect"] = n
        pieces.append(pc)
    need = sum(p["n_expect"] for p in pieces)
    if act_mode:
        # 活动单元的「①②③」是列举序号，被 is_mark 当成上标记也算不丢内容（文字仍在），
        # 但这里没有页底注释可比，不做对账、也不重新编号（编号会把 ① 换成 <SUP1>）。
        off = 0
        for pc in pieces:
            pc["notes_raw"] = []
            pc["notes"] = []
            pc["n_marks"] = 0
            pc["need"] = 0
        return pieces
    if need != len(flat_notes):
        print(f"  ! 对账不平（{tag}）：正文标记 {need} / 注释 {len(flat_notes)}")
    off = 0
    for pc in pieces:
        pc["notes_raw"] = flat_notes[off:off + pc["n_expect"]]
        off += pc["n_expect"]
        renumber(pc, pc["notes_raw"])
    if pieces:
        segs = tail_segments(tail)
        tip = next((s for s in segs if s["title"] == "学习提示"), None)
        task = next((s for s in segs if s["title"] != "学习提示"), None)
        pieces[-1]["tail"] = tip["text"] if tip else ""
        pieces[-1]["tail_title"] = tip["title"] if tip else ""
        pieces[-1]["unit_task"] = ({"title": task["title"], "text": task["text"]} if task else None)
        # 注释比标记多出来的（多为没有上标记的出处注、图注），按篇切片时切不进去，
        # 会剩在流水尾巴上。把剩余量带出去，页脚与差额台账要据此点名，别让它悄悄消失。
        pieces[-1]["note_residue"] = len(flat_notes) - need
        pieces[-1]["notes_total"] = len(flat_notes)
    return pieces


def crop_png(pdf, page, rect, dst, scale=3, pad=4):
    """把一个版块按矩形裁成 PNG：灰底表格、方框+箭头的结构图都走这里。

    教材里「附一：访谈记录表」这类表是灰底填充 + 画线，没有任何文本交界，
    抽取层只看见一堆散落的格子文字，行序全乱；结构图（论证链）稍好，但箭头方向会丢。
    与数学页 `fig_html` / `_crop` 同一口径：3 倍渲染、按非白像素再收一圈、
    页面按「原宽 pt × 1.62」写显示宽度（不写就按像素 1:1 显示成三倍大）。

    `page` 与 `extract_pieces` 一致，是 doc 里的 1-based 索引（调用方传 印刷页 + offset）。
    """
    import io
    from pathlib import Path

    from PIL import Image

    doc = open_book(pdf) if isinstance(pdf, str) else pdf
    pm = doc[page - 1].get_pixmap(clip=fitz.Rect(*rect), matrix=fitz.Matrix(scale, scale))
    im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
    # 阈值定 250：表格灰底 (~242) 要留住，纯白页边才收
    mask = im.convert("L").point(lambda v: 0 if v > 250 else 255)
    bb = mask.getbbox()
    if bb:
        im = im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad),
                      min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)))
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return im.width, im.height


CIRCLED = ("①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚"
           "㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿")


def sup_html(n: int) -> str:
    ch = CIRCLED[n - 1] if 1 <= n <= len(CIRCLED) else "(%d)" % n
    return '<sup class="fm">%s</sup>' % ch
