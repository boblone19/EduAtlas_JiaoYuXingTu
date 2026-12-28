"""把全部册压成一份轻索引，生成「搜一搜」静态页 output/web/search.html。

D-270：**科目清单不再写在这个文件里**。收哪些科、每科哪些册、行粒度、
链接模板、分组配色与顺序，全部来自 data/subjects.json（经 scripts/subjects.py 读）。
这个文件只留「怎么从一册数据里抽出一行」——每个 kind 一个 `*_rows(book)` 函数，
函数名由注册表里的 `builder` 字段指定。

用法
    python scripts/build_search.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import subjects as REG  # noqa: E402

TPL = ROOT / "web" / "templates"
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "output" / "web"

# 路径仍按科目录取（初中语文并进 chn/ 是历史事实，由注册表的 data_dir 说明）
CHN = DERIVED / "chn"
MATH = DERIVED / "math"
EN = DERIVED / "en"
PHY = DERIVED / "phy"
CHEM = DERIVED / "chem"
BIO = DERIVED / "bio"
CHN_J = CHN
HIST = DERIVED / "hist"
# 高中语文（人教 2019）没有 derived/chn/<book>/，数据只有 data/hs/chinese/<book>.json 一份
HS_CHN = ROOT / "data" / "hs" / "chinese"
# 高中语文单元号在数据里是汉字（一…八），课码与页文件名用阿拉伯数字
UNIT_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8}


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


_PUNCT = re.compile(r"[\s·、，。：:；;！!？?…\-—_（）()\[\]【】「」『』\"'“”‘’.,]")


def _norm(s: str) -> str:
    """标题归一化：抹掉空白与中文标点（「a o e」↔「aoe」，「快乐读书吧：读书真快乐」↔「快乐读书吧读书真快乐」）。"""
    return _PUNCT.sub("", s or "")


def chn_suffix(book: str, index: dict) -> tuple[dict, list]:
    """`lesson_id` → 节页文件名后缀（`1-1` / `1-r` / `9-3`）。

    语文进节页体系后，`knowledge_index` 的 `lesson_id` 仍是内部 id（`chn-g1a-u2-l1`），
    而节页文件名用的是教材课号（`chn-g1a-1-1.html`）。两者的桥是
    `data/derived/chn/<book>/section_links.json`：`units[uid].sections[]` 同源，
    各带 `no` / `href` / `title`。同一单元内先按「标题归一化后相等」配，不行再按
    「课号尾段」配（`l3` → `3`、`r2` → `r2`、`b1` → `b`）——两册的顺序并不总是一致
    （一上 u2 的「园地」排在「读书吧」前，七上 u5 的「园地」排在课文前），
    所以不按位置。都配不上的行退回册级入口，不做半对半错的链接。
    """
    p = CHN / book / "section_links.json"
    if not p.exists():
        return {}, ["缺 section_links.json"]
    data = read_json(p)
    by_uid: dict = {}
    for uid, u in (data.get("units") or {}).items():
        for s in u.get("sections") or []:
            href = s.get("href") or ""
            if not href.startswith(book + "-") or not href.endswith(".html"):
                continue
            by_uid.setdefault(uid, []).append(
                (s.get("no") or "", s.get("title") or "", href[len(book) + 1: -len(".html")]))

    out, miss = {}, []
    for item in index.get("lessons", []):
        lid = item["lesson_id"]
        cand = by_uid.get(item.get("unit_id") or "") or []
        want = _norm(item.get("title") or "")
        hit = next((suf for _no, title, suf in cand if _norm(title) == want), None)
        if hit is None:
            tail = lid.rsplit("-", 1)[-1]
            for probe in (tail, tail.lstrip("l"), tail.rstrip("0123456789")):
                if not probe:
                    continue
                hit = next((suf for no, _t, suf in cand if no.split(".", 1)[-1] == probe), None)
                if hit:
                    break
        if hit:
            out[lid] = hit
        else:
            miss.append(lid)
    return out, miss


def chn_rows(book: str) -> list[dict]:
    base = CHN / book
    index = read_json(base / "knowledge_index.json")
    unit_of = {}
    for u in index["units"]:
        for lid in u.get("lessons", []):
            unit_of[lid] = u.get("name") or ""
    suffix, miss = chn_suffix(book, index)
    if miss:
        print(f"  ! {book}: {len(miss)} 节在 section_links 里对不上节页，这些行链接退回册级（{miss[:3]}…）", file=sys.stderr)

    def page_of(lid: str) -> str:
        """这一节落在哪个页面文件（`chn-g1a-1-1.html`）；节页缺失就退回册单元页。"""
        suf = suffix.get(lid)
        if suf and (OUT / "prim" / "chn" / book / f"{book}-{suf}.html").exists():
            return f"{book}-{suf}"
        return f"{book}-unit"

    rows = []
    for item in index["lessons"]:
        lid = item["lesson_id"]
        kpath = base / "knowledge" / f"{lid}.json"
        knowledge = read_json(kpath) if kpath.exists() else {"points": []}

        chars = []
        for p in knowledge.get("points", []):
            if p.get("type") in ("read_char", "write_char") and p.get("label"):
                chars.append(p["label"] + (p.get("pinyin") or ""))

        words = []
        cpath = base / "lessons" / f"{lid}.json"
        if cpath.exists():
            content = read_json(cpath)
            for b in content.get("blocks", []):
                if b.get("kind") != "vocab":
                    continue
                t = clip(b.get("text"), 24)
                if t and t not in words:
                    words.append(t)
                if len(words) >= 6:
                    break

        rows.append({
            "b": book,
            "t": item["title"],
            "u": unit_of.get(lid, ""),
            "l": lid,
            # h：落点页面文件名（`chn-g1a-1-1.html`；节对不上时退回 `chn-g1a-unit.html`）。
            # 搜索结果直接指节页——旧壳 chn/<book>/index.html 已随 D-609/D-610 退役
            "h": page_of(lid),
            "p": [item["pages"]["printed_start"], item["pages"]["printed_end"]],
            "k": " ".join(chars[:40]),
            "w": " / ".join(words),
        })
    return rows


def math_rows(book: str) -> list[dict]:
    """数学：一行一个单元，落点是册目录下的单元页 `<册>-u<n>.html`。

    `u` 直接放**完整单元 id**（`math-g1a-u1`），模板 `{seg}/math/{b}/{u}.html` 拼出来就是
    `prim/math/math-g1a/math-g1a-u1.html`。`seg` 按年级给：g1–g6 在 prim、g7–g9 在 jr
    （D-650 目录分家）。2026-12-28 前模板还是 `math/{b}/index.html?u={u}&tab=list`，
    数学学科书架页 D-547 退役后 137 行落点全是 404（D-613 同类毛病，这次补上）。
    """
    seg = "prim" if book[6] in "123456" else "jr"
    index = read_json(MATH / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        sections = [p["label"] for p in u.get("points", []) if p.get("type") == "section"]
        examples = [p.get("text") or p.get("label", "") for p in u.get("points", [])
                    if p.get("type") == "example"]
        goals = [g["text"] for g in u.get("goals", [])]
        rows.append({
            "b": book,
            "seg": seg,
            "n": (u.get("no_cn") + "、" if u.get("no_cn") else "") + u["name"],
            "u": u["unit_id"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "s": " ".join(clip(s, 18) for s in sections[:6]),
            "e": " ".join(clip(e, 26) for e in examples[:6]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
        })
    return rows


def en_rows(book: str) -> list[dict]:
    """英语：一行一个单元。句子和词表压进两个字段，搜「mooncake」和搜「How are you」都落在同一个单元上。

    `book` 是完整册号（en-g3a / en-g7a）——小学初中同目录，册号本身带学段。
    """
    base = EN / book
    index = read_json(base / "units.json")
    rows = []
    for u in index["units"]:
        d = read_json(base / "units" / f"{u['unit_id']}.json")
        words = " · ".join(f"{w['w']} {w.get('zh') or w.get('cn') or ''}".strip()
                           for w in d["words"])
        sents = " ".join(s["t"] for s in (d.get("sentences") or []))
        kind = d.get("kind")
        if kind == "welcome":
            n = "Welcome Unit"
        elif kind == "starter":
            n = f"Starter {u['no']} {u['name']}"
        else:
            n = f"Unit {u['no']} {u['name']}"
        if not sents:
            # 高中册（en-b1 起）没有抽课文句子：退到板块原名 + 单元目标，
            # 搜「Listening and Speaking」或目标里的 summary / natural disasters 照样能落。
            parts = [l.get("en") or l.get("title") or "" for l in (d.get("lessons") or [])]
            parts += list(d.get("objectives") or [])
            sents = " ".join(parts)
        rows.append({
            "b": book,
            "n": n,
            "u": u["unit_id"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            # 初中没有「主题」这一层，退到单元扉页的 BIG Question —— 那是孩子真会搜的一句话；
            # 高中扉页没有 BIG Question，退到格言（quote）
            "th": clip(d.get("theme") or d.get("big_question") or d.get("quote") or "", 40),
            "w": clip(words, 300),
            "s": clip(sents, 640),
        })
    return rows


def en_rm_rows(book: str) -> list[dict]:
    """人教版小学英语（节页体系那套）：一行一个单元，点进单元页。

    数据源是 `knowledge_index.json`（单元目标 / 词表 / 句型 / 节标题）——这套册没有
    湘少那种 units.json + units/<uid>.json，所以句子层取「句型 + 节标题」：
    搜「taller」和搜「Let's talk」都能落到单元上。
    `u` 只放 unit_id 的尾段（u1 / r1 / u4），因为它要拼成单元页文件名 `<book>-u1.html`。
    """
    base = EN / book
    index = read_json(base / "knowledge_index.json")
    rows = []
    for u in index["units"]:
        vocab = " · ".join(
            (f"{w[0]} {w[1]}" if isinstance(w, (list, tuple)) and len(w) > 1 else str(w))
            for w in (u.get("vocab") or []))
        pats = " ".join(str(p) for p in (u.get("patterns") or []))
        titles = " · ".join(str(p.get("title")) for p in (u.get("points") or []) if p.get("title"))
        uid = u["unit_id"]
        short = uid[len(book) + 1:] if uid.startswith(book + "-") else uid
        no = u.get("no")
        name = ("Unit %s %s" % (no, u["name"])) if isinstance(no, int) else str(u["name"])
        rows.append({
            "b": book,
            "n": name,
            "u": short,
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "th": clip(u.get("goal") or "", 40),
            "w": clip(vocab, 300),
            "s": clip((pats + "　" + titles).strip(), 640),
        })
    return rows


def en_xs_rows(book: str) -> list[dict]:
    """湘少版小学英语（节页体系那套）：口径与人教版完全一致，一行一个单元。

    湘少这套册另有老的 `units.json`（整册页那套句子层），但既然内容入口已改指节页，
    搜索也统一走 `knowledge_index.json`：搜单元目标、词表、句型、节标题都能落到单元页。
    """
    return en_rm_rows(book)


def phy_rows(book: str) -> list[dict]:
    """物理：一行一章。可搜内容是节名 + 节内小标题（教材 14pt 蓝字），这是物理真正的知识点颗粒。

    `u` 放章的 index（不是 unit_id），因为册页用 `#u<index>` 定位；页面上章的顺序=数组顺序。
    """
    index = read_json(PHY / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        pts = u.get("points", [])
        secs = [p["title"] for p in pts if p.get("type") == "section"]
        subs = [p["label"] for p in pts if p.get("type") == "subhead"]
        goals = [g["text"] for g in u.get("goals", [])]
        examples = [p.get("text") or p.get("label", "") for p in pts if p.get("type") == "example"]
        rows.append({
            "b": book,
            "n": "第%d章 %s" % (u["no"], u["name"]),
            "u": u["index"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "s": " ".join(clip(s, 18) for s in secs[:8]),
            "k": " ".join(clip(s, 16) for s in subs[:12]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
            "e": " ".join(clip(e, 26) for e in examples[:4]),
        })
    return rows


def chem_rows(book: str) -> list[dict]:
    """化学：一行一单元。可搜内容是课题名 + 课题内「一、二、」小标题，这是化学的知识点颗粒。

    `u` 放单元的 index，因为册页用 `#u<index>` 定位。
    """
    index = read_json(CHEM / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        pts = u.get("points", [])
        secs = [p["label"] for p in pts if p.get("type") == "section"]
        subs = [p["label"] for p in pts if p.get("type") == "subhead"]
        goals = [g["text"] for g in u.get("goals", [])]
        rows.append({
            "b": book,
            "n": "%s %s" % (u.get("no_cn") or ("第%d单元" % u["no"]), u["name"]),
            "u": u["index"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "s": " ".join(clip(s, 20) for s in secs[:8]),
            "k": " ".join(clip(s, 16) for s in subs[:14]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
            "e": "",
        })
    return rows


def bio_rows(book: str) -> list[dict]:
    """生物：一行一单元。可搜内容是章名 + 节名 + 综合实践项目名 + 单元入口问题。

    生物是三层（单元 → 章 → 节），一单元 1–4 章、最多十节，配额照物理（一单元=一章）放宽一档，
    否则排在后面的节（「从种到界」这类）会被截掉搜不到。

    2026-12-28 起册入口走节页体系（D-693），落点是单元页 `jr/bio/<册>/<册>-u<n>.html`：
    `u` 用教材单元号（七上 1–2、七下 3–4、八上 4–5、八下 6），不是册内序号——
    与旧壳 `bio/<册>/index.html#u<i>` 的册内序号不同，模板已在 subjects.json 里同步改掉。
    """
    index = read_json(BIO / book / "knowledge_index.json")
    link = read_json(BIO / book / "section_links.json")
    rows = []
    for u in index["units"]:
        secs = ((link.get("units") or {}).get(u["unit_id"]) or {}).get("sections") or []
        chaps = [c["name"] for c in u.get("chapters") or []]
        # 节清单里混着综合实践项目（4.6.p1）与单元小结（4.r），项目名进 `k` 好搜，
        # 单元小结不进索引（各册都一样，纯噪声）
        lessons = [s["title"] for s in secs
                   if not s["no"].endswith(".r") and not re.search(r"\.p\d+$", s["no"])]
        projs = [s["title"] for s in secs if re.search(r"\.p\d+$", s["no"])]
        goals = [g["text"] for g in u.get("goals") or []]
        rows.append({
            "b": book,
            "n": f"第{u.get('no_cn')}单元 {u['name']}",
            "u": u["no"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            "s": " ".join(clip(x, 20) for x in chaps[:6] + lessons[:16]),
            "k": " ".join(clip(x, 18) for x in projs[:4]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
        })
    return rows


def chn_j_rows(book: str) -> list[dict]:
    """初中语文：一行一节（六册 250 节），落点直接指节页 `jr/chn/<book>/<book>-<n>-<m>.html`。

    原先是一行一单元（35 行），搜「秋天的怀念」只落到单元页，点进去还得自己找那一课；
    小学语文（按课 517 行）、高中语文（按课 70 行）都是按课，这里改成同一形状。
    节表取自 `section_links.json`（节页文件名与编号的桥，250 节与页面一一对应），
    标题之外的内容从 `outline.json` 按页区间补：
    - 同一节里 kind=ke 的课文：作者进 `s`（含小篇目作者），小篇目名进 `k`；
    - 没有课文的活动节（写作 / 整本书阅读 / 阅读综合实践 / 课外古诗词诵读）：
      落在该节页区间内的栏目名、诗题进 `k`（「新闻采访」「秋词」这类也能搜到）。
    页区间对不上时退回按标题配一次；还配不上就让 `s`/`k` 空着——不注水。
    初中语文没有生字表、没有拼音，`g` 放单元扉页引导语首句，够定位。
    """
    link = read_json(CHN_J / book / "section_links.json").get("units") or {}
    outline = read_json(CHN_J / book / "outline.json")
    intro_by, items_by, by_title = {}, {}, {}
    for u in outline["units"]:
        intro_by[u["name"]] = (u.get("intro") or "").strip()
        items_by[u["name"]] = [x for x in u.get("items") or [] if x.get("page")]
        for it in u.get("items") or []:
            key = _norm(it.get("title") or it.get("name") or "")
            if key:
                by_title.setdefault(key, it)

    rows = []
    for uid in sorted(link):
        u = link[uid]
        uname = u.get("name") or uid
        items = items_by.get(uname) or []
        for s in u.get("sections") or []:
            pages = (s.get("pages") or [0, 0])[:2]
            a, b = pages[0], (pages[1] or pages[0])
            inside = [x for x in items if a <= x["page"] <= b]
            kes = [x for x in inside if x.get("kind") == "ke"]
            if not kes:
                it = by_title.get(_norm(s.get("title") or ""))
                if it and it.get("kind") == "ke":
                    kes = [it]
            if kes:
                authors = [x.get("author") or ""
                           for k in kes for x in ([k] + list(k.get("subs") or []))]
                subs = [x["title"] for k in kes for x in (k.get("subs") or []) if x.get("title")]
                s_txt = "、".join(dict.fromkeys(x for x in authors if x))
                k_txt = " ".join(clip(x, 14) for x in dict.fromkeys(subs))
            else:
                s_txt = ""
                k_txt = " ".join(clip(x.get("name") or x.get("title") or x.get("kind") or "", 16)
                                 for x in inside)
            href = s.get("href") or ""
            if k_txt and k_txt.strip() == (s.get("title") or "").strip():
                k_txt = ""  # 活动栏目名与节标题同名时不再重复一遍
            rows.append({
                "b": book,
                "t": s.get("title") or "",
                "u": uname,
                # h：落点页面文件名（`chn-g8a-5-4`）。href 直接来自 section_links，
                # 没有节页文件的节不出这一行（不落成册级/单元级死链）
                "h": href[:-len(".html")] if href.endswith(".html") else "",
                "p": [a, b],
                "s": s_txt,
                "k": k_txt,
                "g": clip(intro_by.get(uname, ""), 40),
                "e": "",
            })
    return [r for r in rows if r["h"]]


def chn_hs_rows(book: str) -> list[dict]:
    """高中语文（人教 2019，5 册）：一行一课，落点直接指课页 `hs/chn/<book>/<课码>.html`。

    这批册没有 `data/derived/chn/<book>/`（knowledge_index / section_links 都没建），
    只有 `data/hs/chinese/<book>.json` 一份：units → lessons → pieces，带教材页码。
    课码就是 `book-单元号-课号`（与 build_chn_hs_pages.page_key 同形）；页码区间取
    「本课首页 → 下一课首页前一页」，与渲染时 lesson_range 的口径一致。
    可搜内容是课题（篇名全串）+ 作者 + 单元名，与初中语文一样没有生字表。
    """
    data = read_json(HS_CHN / f"{book}.json")
    starts = {}
    for u in data["units"]:
        for l in u.get("lessons") or []:
            ps = l.get("pieces") or []
            if ps:
                starts[(u["no"], l["no"])] = min(p["page"] for p in ps)
    order = sorted(starts.values())
    rows = []
    for u in data["units"]:
        theme = u.get("theme") or ""
        uname = "第%s单元" % u["no"] if u.get("kind") == "reading" or not theme else theme
        for l in u.get("lessons") or []:
            ps = l.get("pieces") or []
            if not ps:
                continue
            a = starts[(u["no"], l["no"])]
            end = (next((s for s in order if s > a), None) or data["page_count"] + 1) - 1
            authors = [x for x in dict.fromkeys((p.get("author") or "").strip() for p in ps) if x]
            rows.append({
                "b": book,
                "t": " · ".join(p["title"] for p in ps),
                "u": uname,
                "h": "%s-%d-%d" % (book, UNIT_NUM.get(u["no"], u["no"]), l["no"]),
                "p": [a, max(a, end)],
                "s": "、".join(authors),
                "k": "",
                "e": "",
            })
    return rows


def hist_rows(book: str) -> list[dict]:
    """初中历史：一行一单元。可搜内容是单元名 + 课名 + 课内小标题（教材 13pt 子目）+ 单元要求首句。

    历史没有生字表、没有知识点，`g` 只放教材扉页要求的第一句，够定位。
    2026-12-28 起册入口走节页体系，落点是单元页 `jr/hist/<册>/<册>-u<n>.html`，
    `u` 为此改用单元号（1…n），与理科同一形状；旧壳 `hist/<册>/index.html#u<i>` 已退役。
    """
    data = read_json(HIST / book / "outline.json")
    rows = []
    for i, u in enumerate(data["units"]):
        lessons = u.get("lessons") or []
        subs = [s for x in lessons for s in (x.get("subs") or [])]
        rows.append({
            "b": book,
            "n": u["name"],
            "u": i + 1,
            "p": [u["page"], u.get("printed_end") or u["page"]],
            "s": " ".join(clip(x["title"], 18) for x in lessons[:10]),
            "k": " ".join(clip(s, 14) for s in subs[:12]),
            "g": clip((u.get("goals") or [""])[0], 40),
            "e": "",
        })
    return rows


def audit_links(specs: list[dict], payload: dict) -> tuple[int, int, list[str]]:
    """落点自检：册目录整批退役后，注册表里的 href 模板最容易留着旧壳路径。

    教训（D-613）：`output/web/math/` 删掉之后，数学 137 行与初中英语 42 行还指着
    `<科目>/<册>/index.html?u=`，搜一搜每条命中点开都是 404，而构建过程一路正常、
    页脚数字也照样漂亮——只有真去点才看得见。这里在构建末尾把每条落点 stat 一遍，
    死链不为 0 就喊出来（不阻断构建，产物照写）。
    """
    total = bad = 0
    samples: list[str] = []
    for q in specs:
        for r in payload.get(q["kind"], []):
            for key in ("href", "href2"):
                tpl = q.get(key)
                if not tpl:
                    continue
                href = tpl
                for k, v in r.items():
                    if isinstance(v, (str, int)):
                        href = href.replace("{" + k + "}", str(v))
                total += 1
                if "{" in href or not (OUT / href.split("#")[0].split("?")[0]).exists():
                    bad += 1
                    if len(samples) < 6:
                        samples.append(f"{q['kind']} {href}")
    return total, bad, samples


def main() -> None:
    specs = REG.search_specs()
    payload, sizes = {}, []
    for q in specs:
        builder = globals().get(q["builder"])
        if builder is None:
            raise SystemExit(f"注册表里的 builder={q['builder']} 在 build_search.py 里不存在"
                             f"（科目 {q['subject']} / kind {q['kind']}）")
        # 册数据的位置：常见是 derived/<data_dir>/<册>/<probe>；`root`+`flat` 是「一册一份
        # 平铺 json」的册（高中语文在 data/hs/chinese/<册>.json，没有 derived 目录）
        folder = (ROOT / q["root"]) if q.get("root") else (DERIVED / q["data_dir"])
        rows = []
        for b in q["books"]:
            probe = ((folder / q["probe"].replace("{b}", b)) if q.get("flat")
                     else (folder / b / q["probe"]))
            if not probe.exists():
                continue
            rows += builder(b)
        payload[q["kind"]] = rows
        sizes.append((q["label"], len(rows)))

    index_json = json.dumps(payload, ensure_ascii=False,
                            separators=(",", ":")).replace("</", "<\\/")
    # 前端只认声明：kind → 标题字段 / 链接模板 / 分组色 / 字段权重，全部来自注册表
    ui = {
        # 搜的是进索引的册（search.books 并集）。注册表册数可能更大——高中数学册已登记
        # 但还没进索引，用 n_books() 会让页头写「66 册」而里面只有 61 册的内容。
        "n_books": len(REG.search_books()),
        "search": [{k: q[k] for k in ("kind", "label", "color", "href", "title", "page",
                                      "fields", "unit", "sub", "href2")
                    if k in q} for q in specs],
        "browse": [{k: g[k] for k in ("label", "color", "kind", "unitLabel", "books", "href")}
                   for g in REG.browse_specs()],
        "bookNames": REG.book_names(),
    }
    ui_json = json.dumps(ui, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    # 页脚口径说明也由注册表现算：册数按 books 长度、字段按 note，别手写数字
    foot_parts = []
    for q in specs:
        n = len(q["books"])
        foot_parts.append(f"{q.get('foot_label') or q['label']} {n} 册（{q['note']}）")
    foot = "索引来自 %d 册教材抽取结果：%s。" % (ui["n_books"], "，".join(foot_parts))

    # 已并进节页体系的册：跳转直达册桥（老 <book>/index.html 退役后不会断链）
    subj_of = {"math": "math", "chn": "chn", "en": "en", "phy": "phy",
               "chem": "chem", "bio": "bio", "hist": "hist"}
    bookhref = {}
    for subj, dirs in (("prim", None), ("jr", None)):
        base = ROOT / "output" / "web" / subj
        if not base.exists():
            continue
        for bdir in base.glob("*/*"):
            book = bdir.name
            if (bdir / f"{book}-unit.html").exists():
                bookhref[book] = f"{subj}/{bdir.parent.name}/{book}/{book}-unit.html"

    # D-265：变量与 reset 已从 style.css 挪进 tokens.css，这里必须一起注入
    html = (TPL / "search.html").read_text(encoding="utf-8")
    html = (html.replace("{{CSS}}", (TPL / "tokens.css").read_text(encoding="utf-8")
                         + "\n" + (TPL / "style.css").read_text(encoding="utf-8"))
                .replace("{{N_BOOKS}}", str(ui["n_books"]))
                .replace("{{FOOT}}", foot)
                .replace("{{SEARCH_UI}}", ui_json)
                .replace("</body>", "<script>window.__BOOKHREF="
                         + json.dumps(bookhref, ensure_ascii=False, separators=(",", ":"))
                         + ";</script></body>")
                .replace("{{INDEX_JSON}}", index_json))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "search.html").write_text(html, encoding="utf-8", newline="\n")

    size = (OUT / "search.html").stat().st_size / 1024
    print(f"-> output/web/search.html  {size:.0f} KB")
    print("索引：" + " · ".join(f"{label} {n}" for label, n in sizes)
          + f" · 数据 {len(index_json) / 1024:.0f} KB"
          + f"（{ui['n_books']} 册 · {len(specs)} 个分组）")

    total, bad, samples = audit_links(specs, payload)
    if bad:
        print(f"!! 落点自检：{total} 条链接里 {bad} 条指向不存在的页面")
        for s in samples:
            print("   ", s)
    else:
        print(f"落点自检：{total} 条链接全部命中现有页面")


if __name__ == "__main__":
    main()
