# -*- coding: utf-8 -*-
"""初中历史：整页还原（一课 = 连续若干张教材原页整页图）。

与化学 / 物理同一套口径（见 D-679、D-681），历史的结构差异有三条：

1. 历史是「单元 → 第N课」，课号在**全册连续**（第 1 课…第 24 课），不像理科「单元.节」。
   所以节号直接写课号 `16`，文件名 `<book>-16.html`，标题栏另给 `num: 第16课`；
   `gen_section_links.py` 的 sort_key 已支持不带点的节号。
2. 单元扉页（整幅底色设计页，印单元名 + 目标）与紧随其后的导语页并入**本单元第一课**，
   与化学/物理把章扉页并进第一节同口径。
3. 课末没有「复习与提高」这类占位页，课与课首尾相接；单元末就是下一单元扉页前一页。
   派生数据 `outline.json` 里扫描三册的单元 `printed_end` 是 null、每单元最后一课的
   `printed_end` 又等于它的起始页（OCR 没读到末页），矢量三册的活动课则把「学史方法 +
   附录」整段吃进了课范围——这里按页面结构统算一遍并回写 outline（事实性修正）。

书末不收：三册都以「活动课」收尾，其后是「学史方法」栏目（g7b/g8a/g9a 各 2–3 页）、
「附录 大事年表」、「后记」「致谢」「版权页」，一律不入册（同化学附录口径，见 D-682）。

标定（2026-12-28 实测）：
- 矢量三册（g7a/g8a/g9a）521.6×737，页眉手写体「人民教育出版社」y≈4–25，页脚「页码 +
  单元名」y≈688–700，水印 y≈715–733；扫描三册（g7b/g8b/g9b）为同一版面的 917×1296 扫描图。
  取 `BOX = (0, 36, W, 684)`（按 737 高换算成比例），上下让开页眉页脚，左右不裁（彩页 bleed）。
- 印刷页 → PDF 页：矢量三册 `off=5`、扫描三册 `off=6`（页脚页码实测）。
- 出图：矢量三册 2.4 倍 + q82（1252 宽，同化学/物理）；扫描三册原生 917 宽 × 1.2 倍
  = 1101 宽 + q78（≈97 KB/页，不再放大会发糊）。

用法：python scripts/gen_hist_jr_pages.py hist-g7a [hist-g7b …]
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
RAW = ROOT / "raw_material" / "junior-high-school" / "history"
DER = ROOT / "data" / "derived" / "hist"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "jr" / "hist"

# 版面：按 737 高的印刷版面坐标写死，扫描册按比例换算。
# 下沿取 684 而不是理科的 673：历史单元扉页/导语页的彩色带一直压到 682，页脚「页码 +
# 单元名」从 688 起，684 正好夹在两者之间——带子不切、页码不带（673 会把扉页上白字的
# 单元目标最后一行切掉，实测 g7a 第 2 页）。
TOP, BOTTOM = 36 / 737, 684 / 737

BOOKS = {
    "hist-g7a": {"cn": "七年级上册", "pdf": "人教版_义务教育教科书·中国历史七年级上册.pdf",
                 "off": 5, "zoom": 2.4, "q": 82, "scan": False},
    "hist-g7b": {"cn": "七年级下册", "pdf": "人教版_义务教育教科书·中国历史七年级下册.pdf",
                 "off": 6, "zoom": 1.2, "q": 78, "scan": True, "end": 129},
    "hist-g8a": {"cn": "八年级上册", "pdf": "人教版_义务教育教科书·中国历史八年级上册.pdf",
                 "off": 5, "zoom": 2.4, "q": 82, "scan": False},
    "hist-g8b": {"cn": "八年级下册", "pdf": "人教版_义务教育教科书·中国历史八年级下册.pdf",
                 "off": 6, "zoom": 1.2, "q": 78, "scan": True, "end": 142},
    "hist-g9a": {"cn": "九年级上册", "pdf": "人教版_义务教育教科书·世界历史九年级上册.pdf",
                 "off": 5, "zoom": 2.4, "q": 82, "scan": False},
    "hist-g9b": {"cn": "九年级下册", "pdf": "人教版_义务教育教科书·世界历史九年级下册.pdf",
                 "off": 6, "zoom": 1.2, "q": 78, "scan": True, "end": 108},
}

BACK_MATTER = re.compile(r"^(学\s*史\s*方\s*法|附\s*录|后\s*记)")


def last_content_page(doc, off: int) -> int | None:
    """矢量册：正文最后一页 = 「学史方法」/「附录」前一页。

    扫描册没有文本层，取 BOOKS[...]["end"]（那是逐页目检出来的，见模块说明）。
    """
    for printed in range(90, doc.page_count - off + 1):
        idx = printed + off - 1
        if idx >= doc.page_count:
            break
        head = doc[idx].get_text("text").replace("\u2003", " ").strip()[:20]
        if BACK_MATTER.match(head):
            return printed - 1
    return None


def plan_of(book: str, doc) -> list[dict]:
    """按 outline 排出每课的实际印刷页范围（扉页并入首课、末课收到单元末）。"""
    conf = BOOKS[book]
    off = conf["off"]
    outline = json.loads((DER / book / "outline.json").read_text(encoding="utf-8"))
    end = conf.get("end") or last_content_page(doc, off)
    if not end:
        raise SystemExit(f"{book}: 找不到正文末页，需在 BOOKS 里写死 end")
    units = sorted(outline["units"], key=lambda u: u["page"])
    out = []
    for i, u in enumerate(units):
        nxt = units[i + 1] if i + 1 < len(units) else None
        u_end = (nxt["page"] - 1) if nxt else end
        lessons = sorted(u["lessons"], key=lambda x: x["page"])
        rows = []
        for k, L in enumerate(lessons):
            a = u["page"] if k == 0 else L["page"]     # 首课从单元扉页起算
            b = lessons[k + 1]["page"] - 1 if k + 1 < len(lessons) else u_end
            rows.append({"no": str(L["no"]), "num": f"第{L['no']}课", "title": L["title"],
                         "kind": L.get("kind") or "lesson", "a": a, "b": b})
        out.append({"unit": u, "end": u_end, "lessons": rows})
    return out


def sync_outline(book: str, groups: list[dict]) -> list[str]:
    """把 outline 里的单元末页 / 课末页改成本册实际值（扫描册多为 null 或等于起始页）。"""
    path = DER / book / "outline.json"
    outline = json.loads(path.read_text(encoding="utf-8"))
    changed = []
    by_no = {u["no"]: g for g in groups for u in [g["unit"]]}
    for u in outline["units"]:
        g = by_no[u["no"]]
        if u.get("printed_end") != g["end"]:
            changed.append(f"单元{u['no']}末页 {u.get('printed_end')}→{g['end']}")
            u["printed_end"] = g["end"]
        page_of = {str(x["no"]): x["b"] for x in g["lessons"]}
        for L in u["lessons"]:
            if L.get("printed_end") != page_of[str(L["no"])]:
                changed.append(f"第{L['no']}课 {L.get('printed_end')}→{page_of[str(L['no'])]}")
                L["printed_end"] = page_of[str(L["no"])]
    if changed:
        path.write_text(json.dumps(outline, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return changed


def write_ki(book: str, groups: list[dict], meta: dict):
    """knowledge_index.json：单元名 / 页码范围 / 单元要求（单元页与闸门要用）。

    历史派生层原先只有 outline，没有这份索引；这里由 outline 派生，口径与理科一致：
    一条要求 = 一段 text + 出处（历史只能写「单元导语」，扫描册 g9b 没有印要求条目）。
    """
    units, n_goals = [], 0
    for g in groups:
        u = g["unit"]
        goals = [{"id": f"oh:{book}:u{u['no']}:g{i}", "text": t, "from": "单元导语"}
                 for i, t in enumerate(u.get("goals") or [], 1)]
        n_goals += len(goals)
        units.append({
            "unit_id": f"{book}-u{u['no']}", "index": u["no"], "no": u["no"],
            "no_cn": u.get("no_cn"), "kind": "unit", "name": u["name"],
            "pages": {"printed_start": u["page"], "printed_end": g["end"]},
            "goals": goals,
            "stats": {"lessons": len(g["lessons"])},
        })
    out = {
        "book_id": book, "version": 1, "subject": "hist", "title": meta["title"],
        "grade": meta["grade"], "semester": meta["semester"], "page_count": meta["page_count"],
        "units": units,
        "stats": {"units": len(units), "lessons": sum(len(g["lessons"]) for g in groups),
                  "goals": n_goals},
    }
    (DER / book / "knowledge_index.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def page_image(page, img_dir: Path, name: str, zoom: float, q: int):
    r = page.rect
    clip = fitz.Rect(0, r.height * TOP, r.width, r.height * BOTTOM)
    pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(zoom, zoom))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.save(img_dir / name, "WEBP", quality=q, method=6)


def build_book(book: str):
    conf = BOOKS[book]
    meta = json.loads((DER / book / "meta.json").read_text(encoding="utf-8"))
    doc = fitz.open(RAW / conf["pdf"])
    groups = plan_of(book, doc)
    synced = sync_outline(book, groups)
    if synced:
        print(f"{book}: outline 校正 {len(synced)} 处（{synced[0]} … {synced[-1]}）")
    write_ki(book, groups, meta)

    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.webp"):
        f.unlink()

    name = meta["title"].replace("义务教育教科书·", "").replace(" ", "")
    cn = conf["cn"]
    sections, toc, warn = [], [], []

    for g in groups:
        u = g["unit"]
        chapter = f"{u.get('no_cn') or ('第%d单元' % u['no'])} {u['name']}"
        rows = []
        for L in g["lessons"]:
            blocks = []
            for i, printed in enumerate(range(L["a"], L["b"] + 1), 1):
                idx = printed + conf["off"] - 1
                if idx < 0 or idx >= doc.page_count:
                    warn.append(f"{L['num']} 印刷页 {printed} 越界")
                    break
                fn = f"{book}-{L['no']}-{i}.webp"
                page_image(doc[idx], img_dir, fn, conf["zoom"], conf["q"])
                blocks.append({"kind": "fig", "src": f"img/{book}/{fn}", "w": 100,
                               "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
            sections.append({
                "no": L["no"], "num": L["num"], "title": L["title"], "chapter": chapter,
                "meta": f"{name} · {chapter} · 教材 第 {L['a']}–{L['b']} 页",
                "footer": f"{L['num']} {L['title']}（教材第 {L['a']}–{L['b']} 页）",
                "blocks": blocks,
            })
            rows.append({"no": L["no"], "title": L["title"],
                         "href": f"{book}-{L['no']}.html"})
        toc.append({"ch": chapter, "em": f"{len(rows)} 课", "items": rows})

    out = {
        "book_id": book,
        "subject_stage": "hist.jhs",
        "patch": "prim_section.css",
        "home_href": "../../../index.html#books-hist",
        "home_label": "初中历史",
        "book_label": f"人教版 · {name}",
        "out_dir": f"output/web/jr/hist/{book}",
        "footer": f"内容取自人教版《{name}》，按教材原页整页还原（地图、文物图、时间轴与原页一致）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "ext_css": True,
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    n_pages = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 课 / {n_pages} 页图")
    for t in toc:
        print(f"   {t['ch'][:24]:<26} {t['em']:<5} "
              f"{t['items'][0]['no']}–{t['items'][-1]['no']}")
    if warn:
        print("!! 待核对：", *warn[:8], sep="\n   ")
    doc.close()


if __name__ == "__main__":
    for b in sys.argv[1:] or ["hist-g7a"]:
        build_book(b)
