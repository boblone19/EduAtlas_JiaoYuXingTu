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
    specs = REG.search_specs()
    payload, sizes = {}, []
    for q in specs:
        builder = globals().get(q["builder"])
        if builder is None:
            raise SystemExit(f"注册表里的 builder={q['builder']} 在 build_search.py 里不存在"
                             f"（科目 {q['subject']} / kind {q['kind']}）")
        folder = DERIVED / q["data_dir"]
        rows = []
        for b in q["books"]:
            probe = folder / b / q["probe"]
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
    (OUT / "search.html").write_text(html, encoding="utf-8")

    size = (OUT / "search.html").stat().st_size / 1024
    print(f"-> output/web/search.html  {size:.0f} KB")
    print("索引：" + " · ".join(f"{label} {n}" for label, n in sizes)
          + f" · 数据 {len(index_json) / 1024:.0f} KB"
          + f"（{ui['n_books']} 册 · {len(specs)} 个分组）")


if __name__ == "__main__":
    main()
