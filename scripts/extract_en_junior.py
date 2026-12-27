# -*- coding: utf-8 -*-
"""初中英语（人教 2024 新版，七上 / 七下 / 八上 / 八下 / 九上 5 册）内容层抽取。

和小学英语（`extract_english.py`，湘少版 PEP 起点）不是一套版面，所以另起一个脚本，
但**输出 schema 与小学一致**（`units.json` + `units/<unit_id>.json`），册页构建器可以直接复用：

- 小学：`Objectives & Tasks of Unit N` 定位单元，句子按行筛，单词从书末 Vocabulary 抽（英文行 + 中文行交替）。
- 初中（2024 新版）：
  · **单元扉页靠字号认**——扉页上有一个 45pt 以上的大数字（单元号），旁边 `STARTER UNIT`（13.9pt DIN-Bold）
    或 `UNIT`（18pt DIN-BoldAlternate）区分过渡单元和正式单元；单元名是 44pt 那一行。
  · 扉页给三样东西：`BIG Question`（大问题，14pt 两行）、`In this unit, you will`（4 条目标）、
    `Look and share`（3 个看图问题）。过渡单元没有这三块，只有 Section A 页上的一个大问题（20pt）。
  · **单词**在书末 `Vocabulary in Each Unit`，按 `Starter Unit N` / `Unit N` 分块，每条以 `p.页码` 收尾，
    格式是「单词 /音标/ 词性 中文 p.页」，比小学那版更规整（音标、词性都在）。
  · **句子**只能按页筛（文本流行序不等于阅读序：角色名、活动编号、栏目标签、页码混在正文里）。
    这里按页拼接后按句末标点切句，只收「像句子的那一类」，并把题干祈使句排掉——
    初中题干密度远高于小学，不排的话一单元会收进三四十条 "Listen and ..."。

输出
- data/derived/en/<book>/meta.json
- data/derived/en/<book>/units.json           单元索引（含 big_question / goals / look / stats）
- data/derived/en/<book>/units/<unit_id>.json 单元素材（sentences / words）

用法
    python scripts/extract_en_junior.py            # 5 册
    python scripts/extract_en_junior.py en-g7a     # 单册
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "junior-high-school" / "english"
DERIVED = ROOT / "data" / "derived" / "en"

# 册次 → 年级册次。九下源里没有（2024 新版初中英语只出到九上），所以只有 5 册。
BOOKS = {
    "en-g7a": "七年级上册",
    "en-g7b": "七年级下册",
    "en-g8a": "八年级上册",
    "en-g8b": "八年级下册",
    "en-g9a": "九年级上册",
}

CJK = re.compile(r"[\u4e00-\u9fff]")
ACT_CODE = re.compile(r"^\d[a-z]$")                 # 1a / 2b / *3c
PAGE_NO = re.compile(r"^\d{1,3}$")
TAIL_NOISE = ("仅供个人学习使用", "未经授权")
# 题干祈使句：初中教材每页都有，进句子清单会把课文淹掉
INSTR_VERBS = (
    "listen", "read", "look", "tick", "match", "number", "circle", "complete", "make", "work",
    "discuss", "role-play", "role play", "talk", "write", "choose", "fill", "answer", "guess",
    "think", "pair", "group", "draw", "say", "practise", "practice", "review", "repeat", "share",
    "present", "find", "underline", "put", "label", "use", "study", "note", "compare", "describe",
    "introduce", "greet", "spell", "count", "act", "ask", "tell", "add", "change", "check", "plan",
    "prepare", "record", "report", "search", "select", "sort", "take", "try", "watch", "design",
    "notice", "pronounce", "pay",
    "then", "now", "again", "listen again",
)
SECTION_LABELS = {"section", "unit", "starter unit", "big", "question", "contents", "a", "b",
                  "reading plus", "grammar focus", "pronunciation", "project", "vocabulary"}
# 填空档案句：主语后直接跟数字 / 介词 / 领属词，中间缺 be 动词
BLANK_GAP = re.compile(
    r"\b(I|He|She|It|We|They|You|This|That|These|Those)\s+"
    r"(?:also\s+|now\s+|only\s+|just\s+)?"
    r"(\d+\b|from|in|at|on|a\b|an\b|the\b|my|your|his|her|our|their)")
# "My favourite animal the panda." / "Sally and I good friends."：主语开头、没有谓语的档案填空句
PROFILE_HEAD = re.compile(r"^(I|He|She|It|We|They|You|My|His|Her|Their|Our|Your|This|That|These|Those)\b"
                          r"|\b\w+\s+and\s+I\b")
FINITE = re.compile(
    r"\b(is|am|are|was|were|be|been|being|has|have|had|do|does|did|can|could|will|would|shall|should|"
    r"may|might|must|there|it’s|i’m|we’re|they’re|he’s|she’s|that’s|what’s|who’s|here’s|"
    r"don’t|doesn’t|didn’t|isn’t|aren’t|can’t|won’t|let’s|thanks)\b", re.IGNORECASE)
VERB_TAIL = re.compile(r"\b\w{4,}(ed|ing)\b", re.IGNORECASE)
# 常用动词表：只用来**救回**句子（判断「这句有谓语」），漏几个只会多丢填空题，不会放进假句
COMMON_VERBS = {
    "like", "love", "live", "play", "go", "get", "have", "make", "take", "see", "want", "need",
    "know", "think", "say", "tell", "come", "find", "give", "work", "help", "show", "start", "keep",
    "look", "wear", "watch", "study", "read", "write", "listen", "speak", "learn", "eat", "drink",
    "buy", "sell", "bring", "send", "spend", "meet", "visit", "build", "grow", "run", "walk", "sit",
    "stand", "sleep", "wake", "change", "choose", "use", "finish", "enjoy", "prefer", "remember",
    "forget", "hope", "wish", "agree", "decide", "try", "begin", "stop", "stay", "turn", "wait",
    "carry", "clean", "cook", "dance", "draw", "drive", "fly", "jump", "laugh", "move", "paint",
    "pick", "practise", "practice", "push", "ride", "sing", "swim", "teach", "throw", "touch",
    "travel", "understand", "feel", "call", "cost", "cut", "fall", "follow", "hear", "hold", "join",
    "leave", "lose", "mean", "pay", "put", "reach", "return", "rise", "share", "smile", "sound",
    "talk", "thank", "visit", "worry", "climb", "cook", "count", "cross", "fill", "fix", "happen",
    "hurt", "invite", "kick", "knock", "lend", "lie", "lift", "mix", "notice", "offer", "open",
    "pass", "plan", "plant", "pull", "rest", "ring", "save", "seem", "serve", "shake", "shout",
    "shut", "sign", "smell", "spell", "spread", "steal", "stick", "succeed", "suggest", "suppose",
    "taste", "tidy", "trade", "train", "travel", "treat", "trust", "wonder",
}


def has_verb(s: str) -> bool:
    if FINITE.search(s) or VERB_TAIL.search(s):
        return True
    for tok in re.findall(r"[A-Za-z][A-Za-z'’\-]*", s):
        t = tok.lower().strip("'’-")
        if t in COMMON_VERBS or (t.endswith("s") and t[:-1] in COMMON_VERBS):
            return True
    return False


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


# 本轮抽取中修过的源文本层缺字（写进 meta.json，别让它变成看不见的改动）
SRC_FIX: list[str] = []


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def clean(s: str) -> str:
    s = s.replace("\u00a0", " ").replace("\u200b", "")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def page_spans(page) -> list[tuple[float, str, str]]:
    """(字号, 字体, 文本)，按 PDF 文本流顺序。"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = clean(s["text"])
                if t:
                    out.append((round(s["size"], 1), s["font"], t))
    return out


def find_units(doc) -> list[dict]:
    """按扉页大字认单元。返回 [{no, kind, name, page}]（page 是 PDF 页索引）。

    扉页特征（人教 2024 新版）：单元号是一个 45pt 以上的大数字（正式单元 71pt、过渡单元 50pt），
    `STARTER UNIT`（13.9pt）与 `UNIT`（18pt）是两块不同的标签，单元名是 38–48pt 那几行（可能折两行）。
    """
    units = []
    for i in range(doc.page_count):
        spans = page_spans(doc[i])
        big = [(sz, t) for sz, _, t in spans if sz >= 45 and PAGE_NO.match(t)]
        if not big:
            continue
        no = int(big[0][1])
        labels = {t.upper() for _, _, t in spans}
        kind = "starter" if any(s.startswith("STARTER") for s in labels) else "unit"
        # 单元名：连续 38–48pt 的行拼起来（"My Favourite" + "Subject"），遇到小字就停
        parts = []
        for sz, _, t in spans:
            if 38 <= sz <= 48 and t.upper() not in ("UNIT", "STARTER UNIT", "STARTER", "BIG"):
                parts.append(t)
            elif parts:
                break
        name = clean(" ".join(parts))
        units.append({"no": no, "kind": kind, "name": name, "page": i})
    return units


def tidy(s: str) -> str:
    """收拾 PDF 文本流留下的空格：`( be ) .` → `(be).`"""
    s = re.sub(r"\(\s*", "(", s)
    s = re.sub(r"\s*\)", ")", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = clean(s)
    # 扉页页脚（单元名）会被粘到 Look and share 最后一条：`…? Same or Different? Same or Different?`
    s = re.sub(r"(.{4,}?[.?])\s*\1+$", r"\1", s)
    return s


def divider_facts(doc, page_i: int) -> dict:
    """扉页上的三块：BIG Question / In this unit, you will / Look and share。"""
    spans = page_spans(doc[page_i])
    texts = [t for _, _, t in spans]
    big_q, goals, look = "", [], []

    # BIG Question：BIG / Question 之后、In this unit 之前的那几行 14pt
    if any(t.upper() == "BIG" for t in texts):
        buf = []
        started = False
        for sz, _, t in spans:
            if t.upper() == "BIG":
                started = True
                continue
            if started:
                if t.upper().startswith("IN THIS UNIT"):
                    break
                if t.upper() == "QUESTION":
                    continue
                buf.append(t)
        big_q = clean(" ".join(buf))

    def numbered_between(start_kw: str, stop_kw: str | None) -> list[str]:
        """把两块小标题之间的编号条目拼出来。

        两种排版都在库里：七上是「1. introduce yourself and others.」同一行；
        八上是「1.」独占一行、内容在下一行。所以先把区间内的 span 连成一串，
        再按 `N.` 切，两种排版就归一了。
        """
        started, parts = False, []
        for sz, _, t in spans:
            low = t.lower()
            if low.startswith(start_kw):
                started = True
                continue
            if not started:
                continue
            if stop_kw and low.startswith(stop_kw):
                break
            if PAGE_NO.match(t) or CJK.search(t):
                continue
            parts.append(t)
        blob = clean(" ".join(parts))
        items = [clean(x) for x in re.split(r"(?:(?<=^)|(?<=\s))\d\s*\.\s*", blob) if clean(x)]
        return items

    goals = numbered_between("in this unit", "look and share")
    look = numbered_between("look and share", None)
    return {"big_question": tidy(big_q), "goals": [tidy(g) for g in goals],
            "look": [tidy(q) for q in look]}


def section_question(doc, first_page: int) -> str:
    """过渡单元没有 BIG Question，Section A 页顶上有一个 20pt 的大问题。"""
    for i in range(first_page, min(first_page + 3, doc.page_count)):
        for sz, font, t in page_spans(doc[i]):
            if 19.5 <= sz <= 20.5 and not PAGE_NO.match(t) and t.endswith("?") and not CJK.search(t):
                return t
    return ""


def is_sentence(s: str) -> bool:
    if CJK.search(s):
        return False
    if len(s) < 12 or len(s) > 260:
        return False
    words = re.findall(r"[A-Za-z][A-Za-z'’\-]*", s)
    if len(words) < 3:
        return False
    if not re.search(r"[.!?]['\"”’]?$", s):
        return False
    # 英文句子首字母大写；小写开头是分栏/折行切出来的半句
    if not (s[0].isupper() or s[0] in "\"'‘“"):
        return False
    if s.lower().split()[0].strip(".,") in INSTR_VERBS:
        return False
    # 斜杠：选项（UK/the US）、年龄区间（12/13）、音标表都用斜杠，课文句子里基本不出现
    if "/" in s:
        return False
    # 填空模板「I'm … Nice to meet you.」「He ___ in Class 1.」不是句子，是句型框
    if "…" in s or "___" in s:
        return False
    # 邮箱 / 邮件头（Section B 的 email 体裁）
    if "@" in s or re.search(r"\b(To|From|Send|Subject)\s*:", s):
        return False
    # 竖排栏目标签 "S E C T I O N"：连续单字母
    if len(re.findall(r"\b[A-Za-z]\b", s)) >= 4:
        return False
    # 音标行 / 拼读表：国际音标符号 + 字母碎片
    if re.search(r"[ˈˌəɪʊæɑɔɜθðʃʒŋː]", s):
        return False
    # 填空页的档案句：「I 13 years old.」「Her favourite food Mapo tofu.」缺系动词，
    # 是教材让学生填 is/am/are 的空位，不是抽取掉了词
    if BLANK_GAP.search(s):
        return False
    # 同上：主语开头、七个词以内、一个谓语都没有 —— 只可能是填空剩的骨架
    if PROFILE_HEAD.search(s) and len(words) <= 7 and not has_verb(s):
        return False
    # 语法填空练习「It made me (decide) to try skiing.」：括号里的原形是答案，不是句子
    if re.search(r"\([a-z][a-z ’']{0,14}\)", s):
        return False
    # 跨栏把表格两列拼成一句：「Conversation 1: … Conversation 2: …」
    if s.count("Conversation") >= 2:
        return False
    # 同一个短语连着出现两遍（表格「Same or Different? Same or Different?」、页脚被重复）
    if re.search(r"([A-Za-z][A-Za-z' ’]{6,40}?)\s+\1", s):
        return False
    # 句末悬空：以冠词 / 介词 / 连词收尾，是挖空或切行断掉的残句
    if re.search(r"\b(a|an|the|and|or|to|of|in|on|at|for|with|by|from)\.$", s):
        return False
    # 编号残留：「… at the music festival 1.」
    if re.search(r"\s\d\.$", s):
        return False
    return True


def split_sentences(text: str) -> list[str]:
    """按句末标点切；引号里的句末不切。"""
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in ".!?" and len(buf.strip()) > 0:
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return out


def page_sentences(page) -> list[str]:
    keep = []
    for sz, _, t in page_spans(page):
        if PAGE_NO.match(t) or ACT_CODE.match(t) or CJK.search(t):
            continue
        if t.lower().strip(" :") in SECTION_LABELS:
            continue
        if any(n in t for n in TAIL_NOISE):
            continue
        keep.append(t)
    text = clean(" ".join(keep))
    out = []
    for s in split_sentences(text):
        s = re.sub(r"\s+([.!?,;:])", r"\1", s).strip()
        if is_sentence(s):
            out.append(s)
    return out


def read_vocab(doc) -> list[dict]:
    """书末词汇表 → 全部词条（每条带印刷页 `p`），由调用方按页码归单元。

    三册排版不一样，但都能落到同一把尺子上：
    · 七上 / 七下 / 八上是 **按单元分块**（`Starter Unit N` / `Unit N` 小标题），每条结尾是 `p.页码`；
    · 八下 / 九上是 **A–Z 排**，没有单元小标题，只剩每条结尾的 `p.页码`。
    所以这里不做分块，只把词表区间里所有「以 p.页码 收尾」的块抽出来，页码就是归单元的唯一依据。
    区间：第一处「标题 Vocabulary + ≥8 个 p.N」的页 → 「Irregular Verbs」或「Vocabulary A–Z」页之前。
    """
    start = None
    for i in range(doc.page_count):
        t = doc[i].get_text("text")
        # 阈值取 20 条 p.N：目录页也印着 "Vocabulary" 和一串 p.页码，但只有十来条；
        # 真正的词表页一页就是四五十条。
        if "Vocabulary" in t and len(re.findall(r"p\.\s*\d+", t)) >= 20:
            start = i
            break
    if start is None:
        return []
    end = doc.page_count
    for i in range(start + 1, doc.page_count):
        t = doc[i].get_text("text")
        if "Irregular Verbs" in t or "Vocabulary A–Z" in t or "Vocabulary A-Z" in t:
            end = i
            break

    words, buf = [], ""
    for i in range(start, end):
        for line in doc[i].get_text("text").splitlines():
            t = clean(line)
            if not t or "Vocabulary" in t or re.match(r"^(Starter Unit|Unit)\s*\d+$", t):
                continue          # 标题行与小标题行不是词条
            buf += t
            if re.search(r"p\.\s*\d+\s*$", buf):
                w = _parse_word(buf)
                if w and w["cn"]:      # 没有中文释义的块是残留（标题、页脚），不是词条
                    words.append(w)
                buf = ""
    return words


POS = re.compile(r"(?<![A-Za-z])(n|v|vt|vi|adj|adv|pron|interj|prep|conj|num|art|modal v|aux v|phr|abbr)\.?(?![A-Za-z])",
                 re.IGNORECASE)
COPYRIGHT = re.compile(r"仅供|版权|ISBN|定价|出版社|举报|盗版|个人学习")
# 词头允许：英文字母、撇号、连字符、点、空格、逗号分号、省略号、问号叹号
WORD_HEAD = re.compile(r"[A-Za-z][A-Za-z'’.\- ,;…?!]*")


def fix_head(h: str) -> str:
    """词头里的括注、变体、残留音标都剥掉，主形留下。

    书上词表长这样：`goose (pl. geese /ɡiːs/)`、`centre (= center)`、
    `a lot of / lots of`、`as … as …`。剥掉才是能对孩子提问的那个词。
    """
    if h.count("/") % 2 == 1:                  # 落单的斜杠是「A / B 两种写法」，只留 A
        h = h.split("/")[0]
    h = re.sub(r"/[^/]{1,40}/", " ", h)        # 成对斜杠是音标
    h = re.sub(r"\([^)]*\)?|（[^）]*）?", " ", h)   # 括注（含跨行未闭合的）
    h = re.sub(r"=.*$", " ", h)                # 变体 (= center)
    h = re.sub(r"\b(sb|sth)([’']s)?\b", " ", h)   # sb / sth / sb’s 是占位符，不是词
    h = re.sub(r"\s*…+$", "", h)
    h = re.sub(r"\s{2,}", " ", h)
    # 同一条目里的省略号与标点：教材排的是单字符 `…`，抽取有时给三个点；
    # `Congratulations !` 这种在叹号前多一个空格的也一并收掉，保证 2365 条口径一致。
    h = h.replace("...", "…")
    h = re.sub(r"\s+([?!])", r"\1", h)
    return clean(h).strip(" ,，.。：:;；/-")


def _parse_word(chunk: str) -> dict | None:
    """`unit /ˈjuːnɪt/ n. 单元 p.1` → {w, ipa, pos, cn, p}"""
    m = re.search(r"p\.\s*(\d+)\s*$", chunk)
    printed = int(m.group(1)) if m else None
    body = re.sub(r"p\.\s*\d+\s*$", "", chunk).strip()
    if not body:
        return None
    ipa = ""
    mi = re.search(r"/([^/]{1,40})/", body)
    if mi:
        ipa = mi.group(1).strip()
        body = (body[: mi.start()] + " " + body[mi.end():]).strip()
    cjk_at = CJK.search(body)
    if cjk_at:
        head, cn = body[: cjk_at.start()], body[cjk_at.start():]
    else:
        head, cn = body, ""
    pos = ""
    # 一个词条可能印着两个词性（`alone adj. /əˈləʊn/ adv. 独自`）：第一个留下，后面的剥掉
    for _ in range(3):
        # 从位置 1 起找：`\b(n|v|art|num|…)` 在词首也成立，`need` 的首字母 n、真词 `art`
        # 都会在位置 0 被当成词性去掉（need→eed、art 整条消失）。词性是印在词头之后的。
        mp = POS.search(head, 1)
        if not mp:
            break
        if not pos:
            pos = mp.group(0).strip()
        head = (head[: mp.start()] + " " + head[mp.end():]).strip()
    w = clean(head).strip(" ,，.。：:")
    w = re.sub(r"\s*&\s*", " ", w).strip()   # 文本层里音标行后面会拖一个 &
    w = fix_head(w)
    # 源文本层缺字：name 的 n 在这一册的几条里丢了（"full ame" / "last ame" / "first ame"）。
    # "ame" 不是英语单词，替换是安全的，记在 meta.json 的 src_fix 里。
    if re.search(r"\bame\b", w):
        w = re.sub(r"\bame\b", "name", w)
        SRC_FIX.append(w)
    # 同一种缺字：novel 的 n 丢成了 "ovel"（八上 p26）
    if re.fullmatch(r"ovel", w):
        w = "novel"
        SRC_FIX.append(w)
    cn = clean(cn)
    # 释义里混着的动词变位注记（`交易；协议 v. (dealt /delt/, dealt) 对付`）不是释义，去掉。
    # 不用 \b：中文紧挨着英文时 \b 不成立（「协议v.」），只要求前面不是英文字母。
    cn = clean(re.sub(r"(?<![A-Za-z])(n|v|vt|vi|adj|adv)\.?\s*\((?:[^)]*/[^)]*|[A-Za-z]+, *[A-Za-z]+)\)", " ", cn))
    if not w:
        return None
    # 页码行偶尔会被当成词条（en-g8a 里出过 `{'w': '113', 'cn': '仅供个人学习…'}`）：
    # 剥完括注还是个空壳、或者释义里出现版权页字样，就整条丢掉。
    if not WORD_HEAD.fullmatch(w):
        return None
    if cn and COPYRIGHT.search(cn):
        return None
    # 括号被切到两边时补回来：head 里丢了「（」，cn 开头剩一个孤「）」。
    if cn and "（" not in cn[:14] and re.match(r"[^（]{0,12}）", cn):
        cn = re.sub(r"^([^（]{0,12})）", r"（\1）", cn, count=1)
    return {"w": w, "ipa": ipa, "pos": pos, "cn": cn, "p": printed}


def section_split(doc, div_page: int, end: int) -> int | None:
    """Section B 的起始 PDF 页：单元里第一个印着 42.5pt 竖排 "B" 的页（"A" 页就是 Section A 起点）。
    找不到就返回 None，整单元算一组。"""
    for i in range(div_page + 1, end):
        for sz, _, t in page_spans(doc[i]):
            if 40 <= sz <= 45 and t in ("B",):
                return i
    return None


def build_book(book: str, volume: str) -> dict | None:
    cands = sorted(RAW.glob(f"*英语_{volume}.pdf"))
    if not cands:
        print(f"{book}: 缺源 PDF（{volume}）")
        return None
    pdf = cands[0]
    doc = pymupdf.open(pdf)
    SRC_FIX.clear()

    # 印刷页偏移：扉页上那个 7.9pt 的页码 = 印刷页
    offset = None
    units = find_units(doc)
    for u in units:
        spans = page_spans(doc[u["page"]])
        small = [t for sz, _, t in spans if sz < 9 and PAGE_NO.match(t)]
        if small:
            offset = u["page"] - int(small[0])
            break
    if offset is None:
        offset = 8

    # 正文结束位置：最后一个单元扉页之后，先遇到 "Reading Plus"（拓展阅读）或 "Listening Scripts"（听力原文）
    # 就是附录了。不能从第 0 页找——目录页里也印着这几个词，会把边界指到目录上。
    last_div = units[-1]["page"] if units else 0
    cap = doc.page_count
    for i in range(last_div + 1, doc.page_count):
        txt = doc[i].get_text("text")
        if "Reading Plus" in txt or "Listening Scripts" in txt:
            cap = i
            break

    vocab = read_vocab(doc)
    # 词条归单元：只认它自己标的印刷页落在哪个单元范围内（八下 / 九上的 A–Z 表没有单元小标题）
    vocab_by_unit: dict[tuple[str, int], list[dict]] = {}
    orphan = 0
    for w in vocab:
        owner = None
        for k2, v2 in enumerate(units):
            e2 = min(units[k2 + 1]["page"] if k2 + 1 < len(units) else cap, cap)
            lo, hi = v2["page"] - offset, e2 - 1 - offset
            if w["p"] is not None and lo <= w["p"] <= hi:
                owner = (v2["kind"], v2["no"])
                break
        if owner is None:
            orphan += 1
        else:
            vocab_by_unit.setdefault(owner, []).append(w)

    rows, total = [], {"sentences": 0, "words": 0}
    for k, u in enumerate(units):
        end = min(units[k + 1]["page"] if k + 1 < len(units) else cap, cap)
        facts = divider_facts(doc, u["page"])
        b_page = section_split(doc, u["page"], end)
        sents, seen = [], set()
        sec_a, sec_b = [], []
        # 扉页自己不算课文页（BIG Question / In this unit 那些话不是句子，是目录信息）
        for i in range(u["page"] + 1, end):
            for s in page_sentences(doc[i]):
                if s in seen:
                    continue
                seen.add(s)
                item = {"t": s, "p": i - offset}
                sents.append(item)
                (sec_b if b_page and i >= b_page else sec_a).append(item)
        words = vocab_by_unit.get((u["kind"], u["no"]), [])
        uid = f"{book}-{'s' if u['kind'] == 'starter' else 'u'}{u['no']}"
        big_q = facts["big_question"] or section_question(doc, u["page"])
        # 扉页地脚的单元名会被粘到 Look and share 最后一条尾巴上，去掉
        look = []
        for q in facts["look"]:
            t = re.sub(r"\s*" + re.escape(u["name"]) + r"\s*$", "", q).strip()
            look.append(t or q)
        sections = []
        if sec_a:
            sections.append({"name": "Section A", "n": len(sec_a), "sentences": sec_a})
        if sec_b:
            sections.append({"name": "Section B", "n": len(sec_b), "sentences": sec_b})
        write_json(DERIVED / book / "units" / f"{uid}.json", {
            "unit_id": uid, "no": u["no"], "kind": u["kind"], "name": u["name"],
            "big_question": big_q, "objectives": facts["goals"], "look": look,
            "pages": {"printed_start": u["page"] - offset, "printed_end": end - 1 - offset},
            "section_pages": {"a": u["page"] + 1 - offset if sec_a else None,
                              "b": b_page - offset if b_page else None},
            "sections": [{"name": s["name"], "n": s["n"]} for s in sections],
            "sentences": sents, "words": words,
        })
        rows.append({
            "unit_id": uid, "no": u["no"], "kind": u["kind"], "name": u["name"],
            "big_question": big_q, "objectives": facts["goals"],
            "pages": {"printed_start": u["page"] - offset, "printed_end": end - 1 - offset},
            "n_sentences": len(sents), "n_words": len(words),
            "n_words_cn": sum(1 for w in words if w["cn"]),
            "n_sent_a": len(sec_a), "n_sent_b": len(sec_b),
        })
        total["sentences"] += len(sents)
        total["words"] += len(words)
        print(f"  {uid:<12} {u['name'][:26]:<26} p{rows[-1]['pages']['printed_start']:>3}-"
              f"{rows[-1]['pages']['printed_end']:<3} 句 {len(sents):>3} · 词 {len(words):>3}"
              f"（带中文 {rows[-1]['n_words_cn']:>3}）· 目标 {len(facts['goals'])}")

    write_json(DERIVED / book / "units.json", {"book_id": book, "units": rows})
    write_json(DERIVED / book / "meta.json", {
        "book_id": book, "title": f"义务教育教科书·英语 {volume}", "grade": int(book[4]),
        "semester": book[5], "page_count": doc.page_count, "page_offset": offset,
        "source": pdf.name, "edition": "人教 2024 新版",
        "src_fix": sorted(set(SRC_FIX)),
        "stats": {"units": len(rows), "starter": sum(1 for r in rows if r["kind"] == "starter"),
                  **total, "words_orphan": orphan},
    })
    print(f"{book} {volume}: 单元 {len(rows)}（过渡 {sum(1 for r in rows if r['kind']=='starter')}）"
          f" · 句 {total['sentences']} · 词 {total['words']} · 偏移 +{offset}")
    return {"rows": rows, "total": total}


def main() -> None:
    only = sys.argv[1:] or list(BOOKS)
    for book in only:
        volume = BOOKS[book]
        build_book(book, volume)


if __name__ == "__main__":
    main()
