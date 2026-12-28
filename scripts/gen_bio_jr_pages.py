# -*- coding: utf-8 -*-
"""初中生物学：整页还原（一节 = 连续若干张教材原页整页图）。

口径与化学/物理/历史一致（D-679 / D-681 / D-685），生物多一层、也多两处特例：

1. 结构是**三层**：单元 → 章 → 节。章没有自己的扉页（章名印在它第一节的页眉下），
   所以章只是一个分组；单元有「扉页 + 导语」两页（七上第一单元、八下第一单元还在扉页
   之前多一张不编号的问题页）。
2. **章号在单元内重排**（七上 单元1 是第一章…第三章，单元2 又从第一章开始），而节号在
   章内从第一节重排 —— 单用「章.节」在两单元之间必定撞号。所以节号写成三段
   `<单元>.<章>.<节>`（如 `1.2.3`），文件名 `<book>-1-2-3.html`，三段都唯一。
   综合实践项目 `1.3.p1`、单元小结 `1.r`。标题栏 num 用节名前的教材号写不进 h1 时
   （项目、单元小结）另给 num（`综合实践项目` / `单元小结`）。
3. 每个单元末都有「单元小结 + 复习与提高/实践应用」栏目（2–5 页），它是教材正文的一部分、
   有页码、但没有节号 —— 单列一条 `1.r` 整页还原，不互动（习题口径 D-505）。
   书末的「附录 常见食物成分表」（七下）、「学习还将继续」（八下 结语）、「关注生物科学
   技术的发展」、后记、封底一律不入册（同化学附录口径）。

标定（2026-12-28 实测）：
- 四册同为 521.6×737，页脚「页码 + 单元名/章名」y≈683–695，水印 y≈715–733。
  取 `BOX = (0, 36, W, 682)`：单元扉页/导语页的白字最低到 676（673 会切），页码从 683 起。
- 印刷页 → PDF 页：七上 `off=9`、七下/八上/八下 `off=5`（找页脚写「1」的那页实测）。
- 出图：2.4 倍 + WebP q82（1252 宽，同理化）。
- 正文末页（逐页目检）：七上 135、七下 134、八上 121、八下 95。

用法：python scripts/gen_bio_jr_pages.py bio-g7a [bio-g7b …]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "raw_material" / "junior-high-school" / "biology"
DER = ROOT / "data" / "derived" / "bio"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "jr" / "bio"

TOP, BOTTOM = 36 / 737, 682 / 737

BOOKS = {
    "bio-g7a": {"cn": "七年级上册", "grade": "七年级", "semester": "上册", "off": 9, "end": 135,
                "pdf": "（根据2022年版课程标准修订）义务教育教科书·生物学七年级上册.pdf",
                "toc": [6, 7]},
    "bio-g7b": {"cn": "七年级下册", "grade": "七年级", "semester": "下册", "off": 5, "end": 134,
                "pdf": "（根据2022年版课程标准修订）义务教育教科书·生物学七年级下册.pdf",
                "toc": [3]},
    "bio-g8a": {"cn": "八年级上册", "grade": "八年级", "semester": "上册", "off": 5, "end": 121,
                "pdf": "（根据2022年版课程标准修订）义务教育教科书·生物学八年级上册.pdf",
                "toc": [3]},
    "bio-g8b": {"cn": "八年级下册", "grade": "八年级", "semester": "下册", "off": 5, "end": 95,
                "pdf": "（根据2022年版课程标准修订）义务教育教科书·生物学八年级下册.pdf",
                "toc": [3]},
}

CN = "一二三四五六七八九十"
RE_UNIT = re.compile(rf"^第([{CN}]+)单元\s*(.+?)\s*[.．·]{{2,}}\s*(\d+)$")
RE_CH = re.compile(rf"^第([{CN}]+)章\s*(.+?)\s*[.．·]{{2,}}\s*(\d+)$")
RE_SEC = re.compile(rf"^第([{CN}]+)节\s*(.+?)\s*[.．·]{{2,}}\s*(\d+)$")
RE_PROJ = re.compile(r"^综合实践项目\s*(.+?)\s*[.．·]{2,}\s*(\d+)$")
RE_REVIEW = re.compile(r"单元小结|复习与提高|实践应用")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u3000", " ").replace("\u2003", " ")).strip()


def cnum(s: str) -> int:
    """中文序号 → 数字（一…十以内够用；教材的单元号跨册连续一…六，章号六/七也在十以内）。"""
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN.index(s[1]) + 1
    return CN.index(s) + 1


def page_no(page) -> int | None:
    """页脚那串数字（印刷页码）。"""
    for w in page.get_text("words"):
        if 675 < w[1] < 705 and w[4].strip().isdigit():
            return int(w[4])
    return None


def parse_toc(doc, idxs: list[int]) -> list[tuple]:
    items = []
    for i in idxs:
        for line in doc[i].get_text("text").splitlines():
            line = norm(line)
            if not line:
                continue
            m = RE_UNIT.match(line)
            if m:
                items.append(("unit", m.group(1), m.group(2), int(m.group(3))))
                continue
            m = RE_CH.match(line)
            if m:
                items.append(("ch", m.group(1), m.group(2), int(m.group(3))))
                continue
            m = RE_SEC.match(line)
            if m:
                items.append(("sec", m.group(1), m.group(2), int(m.group(3))))
                continue
            m = RE_PROJ.match(line)
            if m:
                items.append(("proj", "", m.group(1), int(m.group(2))))
    return items


def build_outline(book: str, doc) -> dict:
    """按目录 + 页面结构排出 outline：单元（含扉页/导语/末页）→ 章 → 节/项目/单元小结。

    `page` 一律是**教材印刷页码**；七上、八下第一单元扉页前那张不编号的问题页记为 0。
    """
    conf = BOOKS[book]
    off = conf["off"]
    items = parse_toc(doc, conf["toc"])
    units: list[dict] = []
    cur_u = cur_c = None
    for kind, no, name, pg in items:
        if kind == "unit":
            cur_u = {"no": cnum(no), "no_cn": no, "name": name, "page": pg,
                     "chapters": []}
            units.append(cur_u)
            cur_c = None
            continue
        if cur_u is None:
            raise SystemExit(f"{book}: 目录第一项不是单元：{kind} {name}")
        if kind == "ch":
            cur_c = {"no": cnum(no), "no_cn": no, "name": name,
                     "page": pg, "sections": [], "projects": []}
            cur_u["chapters"].append(cur_c)
            continue
        if cur_c is None:
            raise SystemExit(f"{book}: 章前面的条目：{kind} {name}")
        if kind == "sec":
            cur_c["sections"].append({"no": cnum(no), "no_cn": no, "title": name,
                                      "page": pg, "kind": "lesson"})
        else:
            cur_c["projects"].append({"no": len(cur_c["projects"]) + 1, "title": name,
                                      "page": pg, "kind": "project"})

    # 七下第五章「人体内废物的排出」目录里只印了章、没印节（节的标题与章同名，正文 p124
    # 仍是「通过本节学习」），这里补一节出来，否则整章会并进上一章的最后一节。
    for u in units:
        for c in u["chapters"]:
            if not c["sections"]:
                c["sections"].append({"no": 1, "no_cn": "一", "title": c["name"],
                                      "page": c["page"], "kind": "lesson",
                                      "synth": True})

    # 单元扉页前的不编号问题页：扉页那页之前一页没有页码，就算本单元的开篇（七上、八下
    # 第一单元；七下、八上的第一单元也有同样一张）。那一页上是一串「• 为什么说机器人不是
    # 生物？」式的探究问题，正是教材给本单元摆的入口问题，逐条收进 goals 供单元页用。
    for i, u in enumerate(units):
        first = u["page"] + off - 1               # 扉页的 pdf 下标
        prev = doc[first - 1]
        no_pn = page_no(prev) is None
        u["pre"] = 1 if no_pn else 0
        u["goals"] = []
        if no_pn:
            for line in prev.get_text("text").splitlines():
                if not line.strip().startswith("•"):
                    continue
                s = norm(line).lstrip("•·▪ ").strip()
                if len(s) > 4:
                    u["goals"].append(s)
        u["printed_end"] = (units[i + 1]["page"] - 1) if i + 1 < len(units) else conf["end"]

    # 单元小结：本单元里第一张写着「单元小结 / 复习与提高 / 实践应用」的页
    for u in units:
        a = u["page"] + off - 1
        b = u["printed_end"] + off - 1
        u["review_page"] = None
        for i in range(max(a, b - 8), b + 1):
            if i < 0 or i >= doc.page_count:
                break
            if RE_REVIEW.search(norm(doc[i].get_text("text"))[:200]):
                u["review_page"] = i - off + 1
                break
    return {"book_id": book, "title": f"生物学{conf['cn']}", "units": units}


def plan_of(book: str, outline: dict) -> list[dict]:
    """每单元 → 章 → 条目（节/项目/单元小结），条目带印刷页起止。"""
    groups = []
    for u in outline["units"]:
        flat = []
        for c in u["chapters"]:
            for s in c["sections"]:
                flat.append({"kind": "lesson", "chapter": c, "item": s,
                             "no": f"{u['no']}.{c['no']}.{s['no']}",
                             "num": f"第{c['no_cn']}章第{s['no_cn']}节", "title": s["title"],
                             "page": s["page"]})
            for p in c["projects"]:
                flat.append({"kind": "project", "chapter": c, "item": p,
                             "no": f"{u['no']}.{c['no']}.p{p['no']}",
                             "num": "综合实践项目", "title": p["title"], "page": p["page"]})
        flat.sort(key=lambda x: x["page"])
        if u.get("review_page"):
            flat.append({"kind": "review", "chapter": None, "item": {},
                         "no": f"{u['no']}.r", "num": "单元小结",
                         "title": "复习与提高", "page": u["review_page"]})
        # 首条从单元扉页（或更早的问题页）起算，末条收到单元末
        start = u["page"] - (u.get("pre") or 0)
        end = u["printed_end"]
        for k, r in enumerate(flat):
            r["a"] = start if k == 0 else r["page"]
            r["b"] = (flat[k + 1]["page"] - 1) if k + 1 < len(flat) else end
        groups.append({"unit": u, "items": flat, "end": end})
    return groups


def write_ki(book: str, groups: list[dict], outline: dict):
    units = []
    for g in groups:
        u = g["unit"]
        units.append({
            "unit_id": f"{book}-u{u['no']}", "index": u["no"], "no": u["no"],
            "no_cn": u["no_cn"], "kind": "unit", "name": u["name"],
            "pages": {"printed_start": u["page"], "printed_end": g["end"]},
            "chapters": [{"no": c["no"], "no_cn": c["no_cn"], "name": c["name"],
                          "sections": len(c["sections"]), "projects": len(c["projects"])}
                         for c in u["chapters"]],
            "goals": [{"id": f"oh:{book}:u{u['no']}:g{i}", "text": t, "from": "单元导语"}
                      for i, t in enumerate(u.get("goals") or [], 1)],
            "stats": {"sections": sum(1 for r in g["items"] if r["kind"] == "lesson"),
                      "items": len(g["items"])},
        })
    out = {"book_id": book, "version": 1, "subject": "bio",
           "title": outline["title"], "grade": BOOKS[book]["grade"],
           "semester": BOOKS[book]["semester"],
           "page_count": BOOKS[book]["end"],
           "units": units,
           "stats": {"units": len(units),
                     "sections": sum(1 for g in groups for r in g["items"] if r["kind"] == "lesson"),
                     "items": sum(len(g["items"]) for g in groups)}}
    (DER / book / "knowledge_index.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def page_image(page, img_dir: Path, name: str):
    r = page.rect
    clip = fitz.Rect(0, r.height * TOP, r.width, r.height * BOTTOM)
    pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(2.4, 2.4))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.save(img_dir / name, "WEBP", quality=82, method=6)


def build_book(book: str):
    conf = BOOKS[book]
    doc = fitz.open(RAW / conf["pdf"])
    DER.mkdir(parents=True, exist_ok=True)
    (DER / book).mkdir(parents=True, exist_ok=True)

    o_path = DER / book / "outline.json"
    if o_path.exists():
        outline = json.loads(o_path.read_text(encoding="utf-8"))
    else:
        outline = build_outline(book, doc)
        o_path.write_text(json.dumps(outline, ensure_ascii=False, indent=1) + "\n",
                          encoding="utf-8")
    groups = plan_of(book, outline)
    write_ki(book, groups, outline)

    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.webp"):
        f.unlink()

    label = f"生物学{conf['cn']}"
    sections, toc, warn = [], [], []
    for g in groups:
        u = g["unit"]
        unit_name = f"第{u['no_cn']}单元 {u['name']}"
        by_ch: dict[int, list] = {}
        items = []
        for r in g["items"]:
            blocks = []
            for i, printed in enumerate(range(r["a"], r["b"] + 1), 1):
                idx = printed + conf["off"] - 1
                if idx < 0 or idx >= doc.page_count:
                    warn.append(f"{r['no']} 印刷页 {printed} 越界")
                    break
                fn = f"{book}-{r['no'].replace('.', '-')}-{i}.webp"
                page_image(doc[idx], img_dir, fn)
                cap = f"教材第 {printed} 页" if printed > 0 else "单元扉页（不编号）"
                blocks.append({"kind": "fig", "src": f"img/{book}/{fn}", "w": 100,
                               "alt": cap, "cap": cap})
            ch = r["chapter"]
            sub = f"第{ch['no_cn']}章 {ch['name']}" if ch else "单元小结"
            sections.append({
                "no": r["no"], "num": r["num"], "title": r["title"], "chapter": unit_name,
                "meta": f"人教版 · {label} · {unit_name} · {sub} · 教材 第 {max(r['a'], 1)}–{r['b']} 页",
                "footer": f"{unit_name} · {sub} · {r['title']}（教材第 {max(r['a'], 1)}–{r['b']} 页）",
                "blocks": blocks,
            })
            items.append({"no": r["no"], "title": r["title"],
                          "href": f"{book}-{r['no'].replace('.', '-')}.html"})
            if ch:
                by_ch.setdefault(ch["no"], []).append(items[-1])
        # 左栏：本单元一张卡；卡里按章分段，每段标题在第一条前面写出来
        toc.append({"ch": unit_name,
                    "em": f"{len(u['chapters'])} 章 · "
                          f"{sum(1 for r in g['items'] if r['kind'] == 'lesson')} 节",
                    "items": items})

    name = f"生物学{conf['cn']}"
    out = {
        "book_id": book,
        "subject_stage": "bio.jhs",
        "patch": "prim_section.css",
        "home_href": "../../../index.html#books-bio",
        "home_label": "初中生物",
        "book_label": f"人教版 · {name}",
        "out_dir": f"output/web/jr/bio/{book}",
        "footer": f"内容取自人教版《{name}》（2022 年版课程标准修订），按教材原页整页还原"
                  f"（实验图、显微镜照片、图表与原页一致）；本页由 scripts/section_page.py "
                  f"依据 data/sections/{book}.json 渲染。",
        "ext_css": True,
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    n_pages = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 条 / {n_pages} 页图")
    for g in groups:
        u = g["unit"]
        print(f"   {u['no_cn']}单元 {u['name'][:16]:<18} p{u['page']}–{g['end']}  "
              + " ".join(f"{r['no']}(p{r['a']}–{r['b']})" for r in g["items"]))
    if warn:
        print("!! 待核对：", *warn[:8], sep="\n   ")
    doc.close()


if __name__ == "__main__":
    for b in sys.argv[1:] or ["bio-g7a"]:
        build_book(b)
