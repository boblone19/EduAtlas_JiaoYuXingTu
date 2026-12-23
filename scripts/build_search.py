"""把语数英 38 册 + 物理 3 册压成一份轻索引，生成「搜一搜」静态页 output/web/search.html。

索引只收能搜的东西，不收全文：
- 语文每课：课题、生字（带注音）、课文里的词语/短语（截断）、单元名
- 数学每单元：单元名、课时名、例题题干（截断）、单元目标（截断）
- 英语每单元：单元名、主题、词表、句子（截断）
- 物理每章：章名、节名、节内小标题、章目标、例题（截断）

用法
    python scripts/build_search.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates"
CHN = ROOT / "data" / "derived" / "chn"
MATH = ROOT / "data" / "derived" / "math"
EN = ROOT / "data" / "derived" / "en"
PHY = ROOT / "data" / "derived" / "phy"
CHEM = ROOT / "data" / "derived" / "chem"
BIO = ROOT / "data" / "derived" / "bio"
# D-228：初中语文已并进 chn/（册号 chn-g7a…chn-g9b），读的仍是 outline.json
CHN_J = CHN
OUT = ROOT / "output" / "web"

BOOKS = ["g1a", "g1b", "g2a", "g2b", "g3a", "g3b", "g4a", "g4b", "g5a", "g5b", "g6a", "g6b",
         # 初中数学六册（人教七上–九下）：索引结构与小学一致（units_detail），直接进同一份索引
         "g7a", "g7b", "g8a", "g8b", "g9a", "g9b"]
# 英语只收已打通版式的 6 册；五下、六下没有内容层（见 D-051）
EN_BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b",
            "en-g6a", "en-g6b"]
# 初中英语五册（人教 2024 新版，无九下）：同一份索引结构，多出 BIG Question 可搜
EN_JUNIOR = ["en-g7a", "en-g7b", "en-g8a", "en-g8b", "en-g9a"]
# 物理三册（人教八上 / 八下 / 九全）：行粒度是「章」，可搜内容是节名 + 节内小标题
PHY_BOOKS = ["phy-g8a", "phy-g8b", "phy-g9c"]
# 化学两册（九上 / 九下）：行粒度是「单元」，可搜内容是课题名 + 课题内小标题
CHEM_BOOKS = ["chem-g9a", "chem-g9b"]
BIO_BOOKS = ["bio-g7a"]
# 初中语文六册：行粒度是「单元」，可搜内容是课文名 + 作者 + 活动名（初中语文没有生字表）
CHN_J_BOOKS = ["chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b"]
# 初中历史（D-230）：行粒度是「单元」，可搜内容是课名 + 课内小标题；另三册源 PDF 为 0 字节，不进来
HIST = ROOT / "data" / "derived" / "hist"
HIST_BOOKS = ["hist-g7a", "hist-g7b", "hist-g8a", "hist-g8b", "hist-g9a", "hist-g9b"]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


def chn_rows(book: str) -> list[dict]:
    base = CHN / book
    index = read_json(base / "knowledge_index.json")
    unit_of = {}
    for u in index["units"]:
        for lid in u.get("lessons", []):
            unit_of[lid] = u.get("name") or ""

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
            "p": [item["pages"]["printed_start"], item["pages"]["printed_end"]],
            "k": " ".join(chars[:40]),
            "w": " / ".join(words),
        })
    return rows


def math_rows(book: str) -> list[dict]:
    index = read_json(MATH / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        sections = [p["label"] for p in u.get("points", []) if p.get("type") == "section"]
        examples = [p.get("text") or p.get("label", "") for p in u.get("points", [])
                    if p.get("type") == "example"]
        goals = [g["text"] for g in u.get("goals", [])]
        rows.append({
            "b": book,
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
        sents = " ".join(s["t"] for s in d["sentences"])
        label = "Starter" if d.get("kind") == "starter" else "Unit"
        rows.append({
            "b": book,
            "n": f"{label} {u['no']} {u['name']}",
            "u": u["unit_id"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            # 初中没有「主题」这一层，退到单元扉页的 BIG Question —— 那是孩子真会搜的一句话
            "th": clip(d.get("theme") or d.get("big_question") or "", 40),
            "w": clip(words, 300),
            "s": clip(sents, 640),
        })
    return rows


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
    """生物：一行一单元。可搜内容是章名 + 节名 + 节内小标题，颗粒与物理同构。

    `u` 放单元的 index，因为册页用 `#u<index>` 定位。
    """
    index = read_json(BIO / book / "knowledge_index.json")
    rows = []
    for u in index["units_detail"]:
        pts = u.get("points", [])
        secs = [p["title"] for p in pts if p.get("type") == "section"]
        subs = [p["label"] for p in pts if p.get("type") == "subhead"]
        chaps = [p["title"] for p in pts if p.get("type") == "chapter"]
        goals = [g["text"] for g in u.get("goals", [])]
        rows.append({
            "b": book,
            "n": "第%d单元 %s" % (u["no"], u["name"]),
            "u": u["index"],
            "p": [u["pages"]["printed_start"], u["pages"]["printed_end"]],
            # 生物一单元跨 1–2 章、最多四五节，配额要比物理（一单元=一章）宽一档，
            # 否则「食物链和食物网」这类排在后面的小标题会被截在 14 条之外，搜不到
            "s": " ".join(clip(s, 20) for s in chaps[:6] + secs[:16]),
            "k": " ".join(clip(s, 16) for s in subs[:24]),
            "g": " ".join(clip(g, 26) for g in goals[:4]),
        })
    return rows


def chn_j_rows(book: str) -> list[dict]:
    """初中语文：一行一单元。可搜内容是课文名 + 作者 + 课文里的小篇目 + 活动名（写作 / 整本书阅读…）。

    初中语文没有生字表、没有拼音，`g` 放单元扉页引导语的前两句，够定位、不注水。
    """
    data = read_json(CHN_J / book / "outline.json")
    rows = []
    for i, u in enumerate(data["units"]):
        items = u.get("items") or []
        lessons = [x for x in items if x["kind"] == "ke"]
        acts = [x for x in items if x["kind"] != "ke"]
        subs = [s["title"] for x in lessons for s in (x.get("subs") or [])]
        rows.append({
            "b": book,
            "n": u["name"],
            "u": i,
            "p": [u["page"], u.get("printed_end") or u["page"]],
            "s": " ".join(clip(x["title"], 18) for x in lessons[:9]),
            "k": " ".join(clip(s, 14) for s in subs[:10]),
            "g": " ".join([clip(x["name"] or x["kind"], 20) for x in acts[:4]]
                          + ([clip(u["intro"], 40)] if u.get("intro") else [])),
            "e": "",
        })
    return rows


def hist_rows(book: str) -> list[dict]:
    """初中历史：一行一单元。可搜内容是单元名 + 课名 + 课内小标题（教材 13pt 子目）+ 单元要求首句。

    历史没有生字表、没有知识点，`g` 只放教材扉页要求的第一句，够定位。
    """
    data = read_json(HIST / book / "outline.json")
    rows = []
    for i, u in enumerate(data["units"]):
        lessons = u.get("lessons") or []
        subs = [s for x in lessons for s in (x.get("subs") or [])]
        rows.append({
            "b": book,
            "n": u["name"],
            "u": i,
            "p": [u["page"], u.get("printed_end") or u["page"]],
            "s": " ".join(clip(x["title"], 18) for x in lessons[:10]),
            "k": " ".join(clip(s, 14) for s in subs[:12]),
            "g": clip((u.get("goals") or [""])[0], 40),
            "e": "",
        })
    return rows


def main() -> None:
    chn, math, en, phy, chem, bio, chnj, hist = [], [], [], [], [], [], [], []
    for b in BOOKS:
        # 初中语文目录也在 chn/ 下（chn-g7a…），但没有 knowledge_index.json，
        # 靠这个存在性判断挑出「小学那 12 册」，初中六册走下面的 chn_j_rows
        if (CHN / f"chn-{b}" / "knowledge_index.json").exists():
            chn += chn_rows(f"chn-{b}")
        math += math_rows(f"math-{b}")
    for b in EN_BOOKS + EN_JUNIOR:
        if (EN / b / "units.json").exists():
            en += en_rows(b)
    for b in PHY_BOOKS:
        if (PHY / b / "knowledge_index.json").exists():
            phy += phy_rows(b)
    for b in CHEM_BOOKS:
        if (CHEM / b / "knowledge_index.json").exists():
            chem += chem_rows(b)
    for b in BIO_BOOKS:
        if (BIO / b / "knowledge_index.json").exists():
            bio += bio_rows(b)
    for b in CHN_J_BOOKS:
        if (CHN_J / b / "outline.json").exists():
            chnj += chn_j_rows(b)
    for b in HIST_BOOKS:
        if (HIST / b / "outline.json").exists():
            hist += hist_rows(b)

    payload = json.dumps({"chn": chn, "math": math, "en": en, "phy": phy, "chem": chem,
                          "bio": bio, "chnj": chnj, "hist": hist},
                         ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # D-265：变量与 reset 已从 style.css 挪进 tokens.css，这里必须一起注入
    html = (TPL / "search.html").read_text(encoding="utf-8")
    html = (html.replace("{{CSS}}", (TPL / "tokens.css").read_text(encoding="utf-8")
                         + "\n" + (TPL / "style.css").read_text(encoding="utf-8"))
                .replace("{{INDEX_JSON}}", payload))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "search.html").write_text(html, encoding="utf-8")

    size = (OUT / "search.html").stat().st_size / 1024
    print(f"-> output/web/search.html  {size:.0f} KB")
    print(f"索引：小学语文 {len(chn)} 课 · 数学 {len(math)} 单元 · 英语 {len(en)} 单元 · "
          f"物理 {len(phy)} 章 · 化学 {len(chem)} 单元 · 生物 {len(bio)} 单元（样例）· "
          f"初中语文 {len(chnj)} 单元 · 历史 {len(hist)} 单元 · 数据 {len(payload) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
