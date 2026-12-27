# -*- coding: utf-8 -*-
"""高中英语（人教版 2019）：从 PDF 抽单元元数据 → data/derived/en/<book>/units/*.json。

每单元扉页固定含：`UNIT n 主题名`（全大写）+ 格言与作者（—X）+ `In this unit, you will` 1–4 条
+ `Look and discuss` 1–3 问。Welcome Unit 的顺序不同（格言排在问题之后），解析按「谁在谁前」自适应。

切法（与 gen_hs_en_pages.py 一致）：
  · required（必修一/二/三）：扉页 ps → 单元页；1.1 ps+1..+2 / 1.2 +3..+4 / 1.3 +5..+6 /
    1.4 +7..+8 / 1.5 +9..+11。
  · selective（选择性必修一~四）：1.1 +1..+2 / 1.2 +3..+4 / 1.3 +5..+6 / 1.4 +7..+8 / 1.5 +9..+11。
  · Welcome Unit（仅必修一，10 页）：W1 +1..+4 / W2 +5..+9。

词表：书末 Vocabulary 附录，按词条右列的单元号 (1)…(5) / (w) 归组。

用法：python scripts/extract_hs_en_units.py en-b1 [en-b2 ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "raw_material" / "senior-high-school" / "english"
DER = ROOT / "data" / "derived" / "en"

BOOKS = {
    "en-b1": {"cn": "必修 第一册", "pdf": "人教版_普通高中教科书·英语必修 第一册.pdf",
              "layout": "required", "welcome": True},
    "en-b2": {"cn": "必修 第二册", "pdf": "人教版_普通高中教科书·英语必修 第二册.pdf",
              "layout": "required", "welcome": False},
    "en-b3": {"cn": "必修 第三册", "pdf": "人教版_普通高中教科书·英语必修 第三册.pdf",
              "layout": "required", "welcome": False},
    "en-s1": {"cn": "选择性必修 第一册", "pdf": "人教版_普通高中教科书·英语选择性必修 第一册.pdf",
              "layout": "selective", "welcome": False},
    "en-s2": {"cn": "选择性必修 第二册", "pdf": "人教版_普通高中教科书·英语选择性必修 第二册.pdf",
              "layout": "selective", "welcome": False},
    "en-s3": {"cn": "选择性必修 第三册", "pdf": "人教版_普通高中教科书·英语选择性必修 第三册.pdf",
              "layout": "selective", "welcome": False},
    "en-s4": {"cn": "选择性必修 第四册", "pdf": "人教版_普通高中教科书·英语选择性必修 第四册.pdf",
              "layout": "selective", "welcome": False},
}

LESSON_TITLES = {
    "required": [
        ("听与说", "Listening and Speaking"),
        ("读与思", "Reading and Thinking"),
        ("语法与听说", "Discovering Useful Structures · Listening and Talking"),
        ("读与写", "Reading for Writing"),
        ("评价·项目·视频", "Assessing Your Progress · Project · Video Time"),
    ],
    "selective": [
        ("读与思", "Reading and Thinking"),
        ("语言学习", "Learning About Language"),
        ("听与说", "Using Language（Listening and Speaking）"),
        ("读与写", "Using Language（Reading and Writing）"),
        ("评价·项目·视频", "Assessing Your Progress · Project · Video Time"),
    ],
}

SMALL = {"and", "or", "of", "the", "a", "an", "in", "on", "at", "to", "for", "with", "around",
         "from", "by", "vs"}

# 主题名里按缩写原样保留的三字母全大写词（不在这张表里的一律走首字母大写：
# 选必三 U1 `ART`、选必四 U3 `SEA EXPLORATION`、选必二 U5 `FIRST AID` 都是普通词被印成全大写）
ABBR = {"USA", "UK", "UN", "PE", "IT", "TV", "AI", "VR", "AR", "DIY", "DNA", "CEO", "NBA"}


def smart_title(s: str) -> str:
    """主题名大小写归一。缩写只保留白名单里的，不能「三字母全大写就保留」——
    选必三 U1 是 `ART`、选必四 U3 是 `SEA EXPLORATION`、选必二 U5 是 `FIRST AID`，
    一律按缩写处理就会出成 ART / SEA Exploration / First AID。"""
    ws = [w for w in re.split(r"\s+", s.strip()) if w]
    out = []
    for i, w in enumerate(ws):
        lw = w.lower().strip(".,")
        if lw in SMALL and i:
            out.append(w.lower())                # and / around / the 一律小写
        elif lw in SMALL:
            # 开头的 the / a 不做缩写保留（"THE INTERNET" 要成 "The Internet"）
            out.append(w[:1].upper() + w[1:].lower())
        elif w.isupper() and len(w) <= 3 and w in ABBR:
            out.append(w)                        # USA / UK 这类缩写保留
        else:
            out.append(w[:1].upper() + w[1:].lower())
    return " ".join(out)


def lines_of(doc, i):
    return [l.strip() for l in doc[i].get_text("text").splitlines() if l.strip()]


def collect(items, first_re, stop_caps=False):
    """把「1  xxx」编号行与缩进续行合并成完整条目（尾部只去多余标点，问号保留）。

    纯数字行（页脚页码）与版权水印不是正文，不能接到上一条末尾——U3/U4 的问句
    原来就是被 "35"／"47" 黏上去，`endswith("?")` 判不过，整条被当成非问句丢掉。
    `stop_caps`：问句块用。上一问已收尾（以 ? 结束）而当前行首字母大写时收工——
    U4 的问句后面紧跟着扉页格言（"Live to Tell: …"），不拦就会把格言黏进第 2 问。
    """
    out = []
    for t in items:
        if re.match(first_re, t):
            out.append(re.sub(r"^\d+\s*", "", t).strip())
        elif re.match(r"^\d+$", t) or "仅供个人学习" in t or re.match(r"^UNIT\s*\d", t):
            continue
        elif re.match(r"^[A-Z0-9\s&'’\-—.,:]{4,}$", t):
            continue            # 扉页大字主题（TEENAGE / LIFE / NATURAL DISASTERS）不是正文
        elif out and not t.startswith("—"):
            if stop_caps and out[-1].rstrip().endswith(("?", "？")) and re.match(r"^[A-Z]", t) \
                    and not re.match(r"^[A-Z]{2,}\b", t):
                break
            out[-1] = (out[-1] + " " + t).strip()
    return [re.sub(r"\s+", " ", x).strip() for x in out if x.strip()]


def parse_opening(doc, i, no_hint: int | None = None):
    """扉页：格言 / In this unit, you will / Look and discuss / 单元名。

    必修一扉页规整（`UNIT 1 TEENAGE LIFE` 一行在顶），必修二/三与选必版的排版各不一样：
      · 必修二 U1：格言在最上，主题拆成 `CULTURAL` / `HERITAGE` 两行，`UNIT 1` 压在最下；
      · 必修二 U3：`3` / `UNIT` / `THE` / `INTERNET`，`UNIT` 后面不带数字；
      · 必修二 U4：`UNIT` 后是混合大小写两行 `History and` / `traditions`；
      · 必修二 U5：`MUSIC` 在页首，`5` / `UNIT` 在页脚附近；
      · 必修三 U1：`FESTIVALS AND CELEBRATIONS UNIT 1` 主题与编号同一行。
    所以不锁首行：先找含 `UNIT` 的行拿编号，编号缺失时用 `no_hint`（扉页印刷页推得），
    再按「UNIT 后 → UNIT 前 → 全页首个大写大字行」三级兜底拼主题名。
    """
    ls = lines_of(doc, i)

    def is_caps(t: str) -> bool:
        """扉页大字主题行：全大写、有字母、不是页码/水印。"""
        return (len(t) > 3 and bool(re.search(r"[A-Za-z]", t))
                and bool(re.match(r"^[A-Z0-9\s&'’\-—.,:]+$", t)))

    def is_titleish(t: str) -> bool:
        """混合大小写的主题行（`History and` / `traditions`）：短、首字母大写、无句末标点。"""
        return (0 < len(t) <= 30 and bool(re.match(r"^[A-Z]", t))
                and not re.search(r"[.?!;:,]\s*$", t) and not t.startswith("—"))

    skip_head = {"UNIT", "WELCOME", "CONTENTS"}

    def rows_of() -> list[tuple[str, float, float]]:
        out = []
        for b in doc[i].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"]).strip()
                if t:
                    out.append((t, max(s["size"] for s in l["spans"]), l["bbox"][1]))
        return out

    def theme_by_size(rows) -> str:
        """扉页主题按**字号**取：主题是整页最大的字（51–58 pt），格言 14 pt、页脚 running head 9 pt。

        必修三 U2–U5 的页脚印着一行 `MORALS AND VIRTUES UNIT 2`（9 pt、y≈805），
        U4/U5 主题下面紧跟扉言（`Mystery creates wonder and`），按行序抓会把页脚或格言黏进名字；
        按字号取 + 排掉 y>770 的页脚，两处都干净。
        """
        cands = []
        for t, s, y in rows:
            if s < 26 or y >= 770 or "仅供个人学习" in t or re.match(r"^\d+$", t):
                continue
            # 大字行里编号与主题连排（必修二 U2 首行 `UNIT 2 WILDLIFE`，115.8 pt）：
            # 剥掉 `UNIT n` 前缀只留主题，整行丢掉会把这一单元的名字弄成 "Unit 2 Wildlife"
            u = re.match(r"^UNIT\s*[1-9]?\b\s*(.*)$", t, re.I)
            if u:
                t = u.group(1).strip()
                if not t:
                    continue
            if t.upper() in skip_head:
                continue
            cands.append((t, s, y))
        if not cands:
            return ""
        top = max(s for _, s, _ in cands)
        # 主题会折成好几行、而且各行字号并不一致（必修二 U2：`WILDLIFE` 115.8 pt、
        # `PROTECTION` 58 pt），所以只按「≥30 pt 的候选 + 纵向相邻」合并，不按相对字号筛
        grp = sorted((y, t) for t, s, y in cands if s >= 30)
        out, last_y = [], None
        for y, t in grp:
            if last_y is not None and y - last_y > 80:
                break
            out.append(t)
            last_y = y
        return " ".join(out)

    i_unit, no, rest, prefix = -1, None, "", ""
    # 书眉（页眉 running head）：选必二/三每页顶上印着 12 pt 的一行
    # `UNIT 1\u2003PEOPLE OF ACHIEVEMENT`（y≈20），而行序靠前，被当成扉页标题时
    # 五个单元会全取到编号 1、JSON 互相同名覆盖。判据：y<30 且字号 <20 的行不是扉页标题。
    rows = rows_of()
    aligned = len(rows) == len(ls) and all(r[0] == l for r, l in zip(rows, ls))

    def is_running_head(k: int) -> bool:
        if not aligned:
            return False
        t, s, y = rows[k]
        return y < 30 and s < 20

    for k, t in enumerate(ls):
        if is_running_head(k):
            continue
        m = re.match(r"^(?:(.*?)\s+)?UNIT\s*([1-9])?\b\s*(.*)$", t)
        if m and (m.group(2) or t.strip() == "UNIT" or m.group(1)):
            prefix = (m.group(1) or "").strip()
            no = int(m.group(2)) if m.group(2) else None
            rest = (m.group(3) or "").strip()
            i_unit = k
            break

    def grab(start: int, step: int) -> list[str]:
        got, k = [], start
        while 0 <= k < len(ls) and len(got) < 3:
            t = ls[k]
            low = t.lower()
            if re.match(r"^\d+$", t) or "仅供个人学习" in t:
                k += step
                continue
            # 编号行另起（必修三 U2–U5 扉页：`UNIT` 一行、编号一行，主题行下面又印一行
            # `UNIT 2`）：`UNIT 2` 也是全大写大字行，不排掉会粘成 "Morals and Virtues Unit 2"
            if re.match(r"^UNIT\s*[1-9]?\s*$", t, re.I):
                k += step
                continue
            if t.strip().upper() in skip_head or "in this unit" in low \
                    or low.startswith("look and discuss"):
                break
            if is_caps(t) or is_titleish(t):
                got.append(t)
                k += step
                continue
            # 主题会折行且第二行可能全小写（必修二 U4 的 `History and` / `traditions`）
            if got and len(t) <= 20 and re.match(r"^[a-z][a-z'’\-]*$", t):
                got.append(t)
                k += step
                continue
            break
        return got

    if i_unit >= 0:
        if no is None:
            no = no_hint if no_hint is not None else 0
        name_raw = theme_by_size(rows_of())   # 字号法优先（必修三页脚 running head / 扉言会捣乱）
        if not name_raw:
            if rest and len(rest.split()) >= 2:
                name_raw = rest                      # 主题名与编号同一行且已完整（必修一 / 选必版）
            elif rest:
                parts = [rest] + grab(i_unit + 1, 1)  # `UNIT 2 WILDLIFE` + `PROTECTION`
                name_raw = " ".join(parts)
            else:
                after = grab(i_unit + 1, 1)           # `UNIT` 后另起（必修二 U3/U4）
                if after:
                    name_raw = " ".join(after)
                else:
                    before = grab(i_unit - 1, -1)     # 主题在编号上方（必修二 U1）
                    name_raw = " ".join(reversed(before))
        if not name_raw:
            pool = [t for t in ls if is_caps(t) and t.strip().upper() not in skip_head]
            name_raw = pool[0] if pool else ""
    elif "WELCOME" in ls[0].upper():
        no, name_raw = 0, "Welcome"
    else:
        return None

    def idx(pred, start=0):
        for k in range(start, len(ls)):
            if pred(ls[k]):
                return k
        return -1

    i_in = idx(lambda t: "In this unit, you will" in t)
    i_look = idx(lambda t: t.lower().startswith("look and discuss"))
    i_au = idx(lambda t: t.startswith("—") or t.startswith("－"))
    # 引文回扫：全大写行（扉页大字主题）、含问号（上一段 Look and discuss 残行）、
    # 编号行、head 行都算边界——不排掉会把 "TRAVELLING / AROUND" 或 "think of?" 粘进格言。
    quote = ""
    if i_au > 0:
        j = i_au - 1
        buf = []
        while j >= 0 and ls[j] and len(buf) < 4:
            t = ls[j]
            if (re.match(r"^(UNIT|WELCOME|\d+$)", t) or re.match(r"^\d+\s", t)
                    or "In this unit" in t or t.lower().startswith("look and discuss")
                    or "?" in t or "？" in t
                    or (len(t) > 3 and re.match(r"^[A-Z0-9\s&'’\-—.,:]+$", t))):
                break
            if re.search(r"[A-Za-z]", t):
                buf.insert(0, t)
            j -= 1
        quote = re.sub(r"\s+", " ", " ".join(buf)).strip()
        au = ls[i_au].lstrip("—－ ").strip()
        # 作者名会折行（"—United Nations International Strategy / for Disaster Reduction (2016)"），
        # 下一行以 小写字母或括号 开头就并进来
        k = i_au + 1
        extra = []
        while k < len(ls) and len(extra) < 2 and re.match(r"^[a-z(]", ls[k]):
            extra.append(ls[k])
            k += 1
        if extra:
            au = au + " " + " ".join(extra)
        quote = (quote + " — " + au).strip(" —")
    # 目标：In this unit 之后到 Look and discuss / 作者行 / 页码
    objs, qs = [], []
    if i_in >= 0:
        end = len(ls)
        for k in (i_look, i_au):
            if k > i_in:
                end = min(end, k)
        objs = collect(ls[i_in + 1: end], r"^\d+\s")
    if i_look >= 0:
        end = len(ls)
        if i_au > i_look:
            end = i_au
        qs = collect(ls[i_look + 1: end], r"^\d+\s", stop_caps=True)
    qs = [q for q in qs if q.rstrip(" .").endswith(("?", "？"))]
    return {"no": no, "name": smart_title(name_raw), "quote": quote,
            "objectives": objs, "questions": qs}


def parse_vocab(doc):
    """书末 Vocabulary：右列 (1)…(5)/(w) 归组。返回 {unit_key: [(w, cn)]}"""
    POS_RE = re.compile(
        r"\b(?:n|vt|vi|adj|adv|prep|conj|pron|num|abbr|art|det|int|aux)\.(?:\s*&\s*(?:vt|vi|n|adj|adv)\.)*")
    TAIL = re.compile(r"\((\d|w)\)\s*$")
    CJK = re.compile(r"[\u4e00-\u9fff]")

    # 词表页：含音标 `xxxx /` 且含汉字，且集中出现在册末
    vs = []
    for i in range(doc.page_count):
        t = doc[i].get_text("text")
        if "Vocabulary" in t[:60] or "Appendices" in t[:60]:
            if "/" in t and CJK.search(t):
                vs.append(i)
    if not vs:
        return {}
    lo, hi = min(vs), max(vs) + 1

    # 词头里残留的音标碎片：教材词表是「词条 + 音标 + 词性 + 释义」一行，
    # 音标若用普通 ASCII 字体（不是私有区那套 IPA 字体）就会漏下来，成 `technique e i k`、
    # `koala k U A:l`、`benefit I I` 这样。只从**词头尾部**收碎片：
    #   连续的单字母（或含冒号的音标串），且至少两个，才认定是音标残留——
    #   `Sputnik 1` / `Voyager 1` 的编号、`prefer … to …` 的省略号、`p.m.` 这类都不动。
    # 中间插入的碎片（`a flock fl k of`）与单点残渣（`case ke s`）走下面这张显式修补表。
    HEAD_FIX = {
        "a flock fl k of": "a flock of",
        "case ke s": "case",
        "Birmingham ; NAmE r": "Birmingham",
        "troll ; NAmE": "troll",
        "in this sense (in … sense)": "in this sense (in … sense)",
    }

    def scrub_head(head: str) -> str:
        toks = [t for t in head.split() if t]
        n = len(toks)
        cut = n
        while cut > 0:
            t = toks[cut - 1]
            if (len(t) == 1 and t.isalpha()) or re.fullmatch(r"[A-Za-z]{1,3}:[A-Za-z]*", t) \
                    or t == "NAmE":
                cut -= 1
            else:
                break
        dropped = toks[cut:]
        if len(dropped) >= 2 or any(":" in d for d in dropped) or any(d == "NAmE" for d in dropped):
            toks = toks[:cut]
        return " ".join(toks) if toks else head

    def tidy(head, cn):
        head = re.sub(r"\(NAmE[^)]*\)", "", head).strip()
        head = re.sub(r"\s+", " ", head).strip(" ,;")
        head = head.replace("...", "…").replace("\u3000", " ")
        head = HEAD_FIX.get(head, head)
        head = scrub_head(head)
        return head, cn

    rows, cur = [], None
    for i in range(lo, hi):
        for b in doc[i].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"]).strip()
                x0 = round(l["bbox"][0], 1)
                if not t:
                    continue
                if TAIL.search(t):
                    m = TAIL.search(t)
                    unit, body = m.group(1), t[: m.start()].strip()
                    if cur is not None:
                        if body:
                            cur["t"] += " " + body
                        rows.append((cur["t"], unit))
                        cur = None
                    elif body:
                        rows.append((body, unit))
                    continue
                if x0 < 74:
                    if cur is not None:
                        rows.append((cur["t"], None))
                    if len(t) <= 2 and t.isalpha():
                        cur = None
                        continue
                    cur = {"t": t}
                elif cur is not None:
                    cur["t"] += " " + t
    if cur is not None:
        rows.append((cur["t"], None))

    buckets = {}
    for text, unit in rows:
        # 音标字形：必修一用真斜杠裹着（`/ˈkjʊəriəs/`），必修二/是的用 IPA 字体、
        # 字符码在私用区（`download \uf02f\uf025…`，0xF000+ASCII），连斜杠都是 \uf02f。
        # 先按私用区整段切掉，再走原来的 /…/ 规则；不切就会把乱码粘进词头与中文释义。
        t = re.sub(r"[\ue000-\uf8ff]+", " ", text)
        t = re.sub(r"/[^/]*/", "", t)
        m = POS_RE.search(t)
        head = (t[: m.start()] if m else t).strip(" ,;")
        rest = t[m.start():] if m else ""
        cs = CJK.search(rest)
        cn = ""
        if cs:
            s0 = cs.start()
            # 有些释义以括注开头（"n. （尤指西大西洋的）飓风"），从汉字起切会丢掉左括号
            if s0 > 0 and rest[s0 - 1] in "（(":
                s0 -= 1
            cn = re.split(r"\b(?:n|vt|vi|adj|adv|prep)\.", rest[s0:])[0]
            cn = re.sub(r"\s+", "", cn).strip("；;，, ")
        hm = CJK.search(head)                     # 短语词头里粘了中文
        if hm:
            cn = (head[hm.start():] + ("；" if cn else "") + cn).strip("；， ")
            head = head[: hm.start()]
        head, cn = tidy(head.lstrip("△").strip(), cn)
        # 词条里带中引号（必修三 `the Naadam Festival“那达慕”大会`、`Soyuz 11“联盟 11 号”`）：
        # PDF 把左引号留在词头尾部、右引号留在释义里，拼起来就成了 `the Wenhai Scholarship “` /
        # `文海”奖学金`。这里把左引号从词头摘掉、在释义前面补回去，成 `“文海”奖学金`。
        if head.endswith(("“", "＂", '"')):
            head = head[:-1].rstrip(" ,;")
            if cn:
                cn = "“" + cn if "”" in cn else "“" + cn + "”"
        cn = re.sub(r"(?<=[\u4e00-\u9fff\d”）：])\s+(?=[\u4e00-\u9fff“（])", "", cn)
        if not re.search(r"[A-Za-z]", head):
            continue
        buckets.setdefault(unit or "?", []).append({"w": head, "ipa": "", "pos": "", "cn": cn})
    return buckets


def build(book: str) -> None:
    conf = BOOKS[book]
    doc = fitz.open(RAW / conf["pdf"])
    vb = parse_vocab(doc)

    units = []
    # 扉页：必修一 p7 = Welcome（印刷 1）；其余 p7 = Unit 1（印刷 1）
    printed_grid = [1]
    if conf["welcome"]:
        printed_grid = [1, 11, 23, 35, 47, 59]
    else:
        printed_grid = [1 + 12 * k for k in range(5)]
    off = 7  # 实测：printed + off - 1 = pdf index

    for ps_i, ps in enumerate(printed_grid):
        # 扉页 `UNIT` 行可能不带编号（必修二 U3/U4/U5），用印刷页位置补：第 1+12k 页就是第 k+1 单元
        hint = (0 if ps_i == 0 else ps_i) if conf["welcome"] else ps_i + 1
        meta = parse_opening(doc, ps + off - 1, no_hint=hint)
        if not meta:
            print(f"!! printed {ps} 扉页解析失败")
            continue
        if not meta.get("name"):
            print(f"!! printed {ps} 主题名为空")
            continue
        no = meta["no"]
        is_welcome = no == 0
        if is_welcome:
            pe = 10
            lessons = [("W1", "听与说 · 读与思", "Listening and Speaking · Reading and Thinking", 2, 5),
                       ("W2", "语法 · 听说 · 读写 · 词表",
                        "Discovering Useful Structures · Listening and Talking · Reading for Writing · "
                        "Building Up Your Vocabulary", 6, 10)]
            uk, wkey = "wu", "w"
        else:
            pe = ps + 11
            L = LESSON_TITLES[conf["layout"]]
            spans = [(ps + 1, ps + 2), (ps + 3, ps + 4), (ps + 5, ps + 6),
                     (ps + 7, ps + 8), (ps + 9, ps + 11)]
            lessons = [(f"{no}.{i+1}", t[0], t[1], a, b)
                       for i, (t, (a, b)) in enumerate(zip(L, spans))]
            uk, wkey = f"u{no}", str(no)
        words = vb.get(wkey) or []
        unit = {
            "unit_id": f"{book}-{uk}",
            "no": 0 if is_welcome else no,
            "kind": "welcome" if is_welcome else "unit",
            "name": meta["name"] if not is_welcome else "Welcome",
            "quote": meta["quote"],
            "objectives": meta["objectives"],
            "questions": meta["questions"],
            "pages": {"printed_start": ps if not is_welcome else 1, "printed_end": pe},
            "lessons": [{"no": a, "title": b, "en": c, "pages": [d, e]} for a, b, c, d, e in lessons],
            "words": words,
        }
        units.append(unit)
        print(f'{unit["unit_id"]:<12} {unit["name"]:<24} p{unit["pages"]["printed_start"]}–{pe} '
              f'目标{len(unit["objectives"])} 问{len(unit["questions"])} 词{len(words)}')

    out = DER / book / "units"
    out.mkdir(parents=True, exist_ok=True)
    for u in units:
        (out / f'{u["unit_id"]}.json').write_text(
            json.dumps(u, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    meta = {
        "book_id": book, "title": f"普通高中教科书·英语 {conf['cn']}",
        "series": "普通高中教科书（2019 新版）", "volume": conf["cn"],
        "page_count": doc.page_count, "page_offset": off, "source": conf["pdf"],
        "edition": "人教版", "layout": conf["layout"], "src_fix": [],
        "stats": {"units": len(units), "words": sum(len(u["words"]) for u in units)},
    }
    (DER / book / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8", newline="\n")
    doc.close()
    print(f"{book}: {len(units)} 单元 → data/derived/en/{book}/units/")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["en-b1"]:
        build(b)
