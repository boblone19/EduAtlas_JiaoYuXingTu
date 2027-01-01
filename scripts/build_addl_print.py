#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内容拓展 · 练习纸（A4）构建器 —— 每册一份 addl-print.html。

读 data/knowledge/<book>/addl_lessons.json（手写数据），把每讲的 drills / quiz 排成
「一页题 + 一页答案」的 A4 练习纸，前面加封面与目录。页面双击即用、浏览器 Ctrl+P 出纸。

口径（与 SPEC §5.22 同一套）：
- 只印本项目自编的题干、答案与理由，不搬讲义原卷与逐题解析；
- 内容拓展不计课时、不进检索、不进首页计数，所以这一页也不进 side-nav 与 search 索引；
- 讲序、讲名、星级、挂点全部照 addl_lessons.json，不在这里另起一套排序。

跑法：
    python scripts/build_addl_print.py chn-g1a
    python scripts/build_addl_print.py --all      # 所有配了内容拓展的册
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "web" / "templates"
GRADE_CN = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九"}
NUM_CN = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
          "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十"]
PR = re.compile(r"第\s*(\d+)\s*(?:[–\-—~]\s*(\d+))?\s*页")


def sec_rows(book: str):
    """语文：把每节的教材页区间列出来（no, title, 起页, 止页, 「第 A–B 页」），供「讲落哪一节」用。"""
    p = ROOT / "data" / "sections" / f"{book}.json"
    if not p.exists():
        return []
    d = json.loads(read(p))
    rows = []
    for s in d.get("sections") or []:
        m = PR.search(s.get("meta") or "")
        if not m:
            continue
        a = int(m.group(1))
        e = int(m.group(2) or m.group(1))
        pages = f"第 {a} 页" if a == e else f"第 {a}–{e} 页"
        rows.append((s.get("no"), s.get("title") or "", a, e, pages))
    return rows


def sec_of(t: dict, rows):
    """讲的首个 anchor 页码落在哪一节；同页多节时用课文名消歧，仍不唯一就当没落点。

    与 D-640 给节页挂组卡用的是同一条判据（scripts/add_addl_cards 那版），
    这里只为目录「按课看」多算一份，不改节页数据。
    """
    anc = [x for x in (t.get("anchor") or []) if x.get("page")]
    if not anc or not rows:
        return None
    pg = anc[0]["page"]
    cand = [r for r in rows if r[2] <= pg <= r[3]]
    if len(cand) > 1:
        base = str(anc[0].get("title") or "").split("·")[0]
        c2 = [r for r in cand
              if r[1] == base or base.startswith(r[1]) or r[1] in str(anc[0].get("title"))]
        cand = c2 or cand
    return cand[0] if len(cand) == 1 else None


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def book_short(book: str) -> str:
    meta_p = ROOT / "data" / "derived" / book.split("-")[0] / book / "meta.json"
    if not meta_p.exists():
        return book
    meta = json.loads(read(meta_p))
    subj = {"chn": "语文", "math": "数学", "en": "英语"}.get(meta.get("subject", ""), "")
    grade = GRADE_CN.get(meta.get("grade", 0), "")
    sem = {"a": "上册", "b": "下册"}.get(meta.get("semester", ""), "")
    title = " ".join(x for x in (subj, f"{grade}年级{sem}") if x)
    return title or book


def point_name(p) -> str:
    if isinstance(p, str):
        return p
    for k in ("name", "t", "title", "label"):
        if p.get(k):
            return str(p[k])
    return ""


def unit_cn(unit) -> str:
    """u6 / chn-g1a-u6 / 6 → 「六」。"""
    if not unit:
        return ""
    s = str(unit)
    digits = "".join(ch for ch in s.split("-")[-1] if ch.isdigit())
    if not digits:
        return ""
    return NUM_CN[int(digits)] if 0 <= int(digits) < len(NUM_CN) else ""


def anchor_note(t: dict) -> str:
    """语文讲挂在哪一课：「《小青蛙》p6」。数学没有 anchor，返回空串。"""
    for a in t.get("anchor") or []:
        title = str(a.get("title") or "").strip()
        if title:
            page = a.get("page")
            return f"《{title}》" + (f"p{page}" if page else "")
    return ""


def norm_point(p) -> dict:
    """方法页用：{name, text, steps[], examples[], fig}。语文低年级是 text 一段，中高年级是 steps 三条。

    fig 是讲级 `figs` 里的图 id（D-828）：图必须看才做得成的题配一张静态内联 SVG，
    只引用、不复制——同一张图在方法页 / 题页只存一份。
    """
    if isinstance(p, str):
        return {"name": "", "text": p, "steps": [], "examples": [], "fig": ""}
    return {
        "name": point_name(p),
        "text": str(p.get("text") or ""),
        "steps": [str(s) for s in (p.get("steps") or [])],
        "examples": [str(s) for s in (p.get("examples") or [])],
        "fig": str(p.get("fig") or ""),
    }


def build(book: str) -> None:
    src = ROOT / "data" / "knowledge" / book / "addl_lessons.json"
    if not src.exists():
        print(f"{book}: 没有 addl_lessons.json，跳过")
        return
    addl = json.loads(read(src))
    short = book_short(book)
    subject = book.split("-")[0]
    rows = sec_rows(book) if subject == "chn" else []

    topics = []
    for t in sorted(addl["topics"], key=lambda x: x["no"]):
        sec = sec_of(t, rows) if rows else None
        org = t.get("origin") or {}
        topics.append({
            "id": t["id"],
            "no": t["no"],
            "title": t["title"],
            "star": t.get("star", 3),
            "band": t.get("band") or "",
            # 来源标注：旧教材补强（band=补）的讲用 origin.doc + printed_page 标「版式仿 某册 pN」
            "src_doc": org.get("doc") or "",
            "src_page": org.get("printed_page"),
            "unit_cn": unit_cn(t.get("unit")),
            "anchor_note": anchor_note(t),
            # 目录「按课看」用：这一讲挂在哪一节（语文才有；教材无对应页时为 null）
            "sec_no": sec[0] if sec else None,
            "sec_title": sec[1] if sec else None,
            "sec_pages": sec[4] if sec else None,
            "points": [point_name(p) for p in t.get("points", []) if point_name(p)],
            # 随堂笔记页（方法页）用的完整内容：目标、方法、易错、接续、讲义页
            "notes": [norm_point(p) for p in t.get("points", [])],
            "goals": [str(g) for g in (t.get("goals") or [])],
            "trap": str(t.get("trap") or ""),
            "pre": str(t.get("pre") or ""),
            "later": str(t.get("later") or ""),
            "printed": (t.get("origin") or {}).get("printed_page"),
            "drills": [{"q": d["q"], "a": d["a"], "why": d.get("why", ""), "lines": d.get("lines", []),
                        "fig": str(d.get("fig") or "")}
                       for d in t.get("drills", [])],
            "quiz": [{"q": q["q"], "opts": q.get("opts", []), "a": q.get("a", 0),
                      "why": q.get("why", ""), "lines": q.get("lines", []),
                      "fig": str(q.get("fig") or "")}
                     for q in t.get("quiz", [])],
            # 图形题的静态图（D-828）：讲级一张表 {图 id: 内联 SVG}，点/题用 fig 引用
            "figs": t.get("figs") or {},
        })

    payload = {
        "book_id": book,
        "subject": book.split("-")[0],
        "book_short": short,
        "source": {"name": addl.get("source", {}).get("name", "讲义")},
        "topics": topics,
    }

    css = read(TPL / "addl-print.css")
    # 语文皮肤（配色回到节页那套 + 目录「按课看」）：共享 CSS 之后追加，数学不读这份
    if subject == "chn":
        css += "\n" + read(TPL / "addl-print-chn.css")
    # 数学皮肤（D-831：冷纸 + 数学蓝 + 雅黑标题，与首页/节页同一张纸）：语文不读这份
    elif subject == "math":
        css += "\n" + read(TPL / "addl-print-math.css")
    html = (read(TPL / "addl_print.html")
            .replace("{{TITLE}}", f"{short} · 内容拓展 练习纸")
            .replace("{{BOOK_SHORT}}", short)
            .replace("{{N}}", str(len(topics)))
            .replace("{{CSS}}", css)
            .replace("{{DATA}}", json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))

    # 进了节页体系的学科按学段归位：小学 output/web/prim/<subject>/<book>/、
    # 初中 output/web/jr/<subject>/<book>/（与 build_math_web.book_dir 同口径）。
    # 数学 D-547 之前、语文这次（D-609）——单元页/课文页里的「打印整册」「打印这一讲」
    # 用的都是同目录裸名 addl-print.html，产物留在旧 output/web/<subject>/<book>/ 就是死链。
    if subject in ("math", "chn"):
        stage = "jr" if book.startswith((f"{subject}-g7", f"{subject}-g8", f"{subject}-g9")) else "prim"
        out = ROOT / "output" / "web" / stage / subject / book / "addl-print.html"
    else:
        out = ROOT / "output" / "web" / subject / book / "addl-print.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")
    qn = sum(len(t["drills"]) + len(t["quiz"]) for t in topics)
    print(f"{book}: 练习纸 {len(topics)} 讲 · {qn} 题 → {out.relative_to(ROOT)}  {out.stat().st_size // 1024} KB")


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--all":
        books = sorted(p.parent.name for p in (ROOT / "data" / "knowledge").glob("*/addl_lessons.json"))
        for b in books:
            build(b)
        return
    if not arg:
        print(__doc__)
        return
    build(arg)


if __name__ == "__main__":
    main()
