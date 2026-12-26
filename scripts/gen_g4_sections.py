# -*- coding: utf-8 -*-
"""人教版 2024 版小学数学（四年级起）→ 节页，节页风格与三上/三下一致。

与 extract_prim_math.py 的差别（都是四年级这版的排版决定的）：
  · 课时标题是 **18pt、靠左（x≤340）、落在页面上半部**；24pt/30pt/42pt 是单元名和单元号，要跳过。
  · 一课时以「练习X」收尾，练习页不进节页（与三上口径一致）；「整理和复习」自成一节。
  · 单元首页（大单元名 + 数字）是扉页，不产内容，等第一个课时标题才开始。
  · 裁图只认图元聚簇，最小 50×20pt，一页最多 8 块，避免把竖式拆成碎片。

用法：
    python scripts/gen_g4_sections.py math-g4a
    python scripts/gen_g4_sections.py math-g4b
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pymupdf as fitz

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("epm", HERE / "extract_prim_math.py")
epm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(epm)

ROOT = HERE.parent
CN = epm.CN
RAW, DER, SEC_DIR, IMG_ROOT = epm.RAW, epm.DER, epm.SEC_DIR, epm.IMG_ROOT
esc = epm.esc

TITLE_LO, TITLE_HI = 17.5, 22.5
BODY_LO, BODY_HI = 13.0, 15.5
TITLE_MAXLEN = 20          # 超过这个字数的 18–22pt 是强调句，不是课时标题


def is_title(l):
    x0, y0, x1, y1, sz, t = l
    if not (TITLE_LO <= sz <= TITLE_HI):
        return False
    if x0 > 340 or y0 > 300:
        return False
    if "仅供个人学习" in t or "未经授权" in t:
        return False
    return len(t) <= TITLE_MAXLEN and not t.endswith("。")


def section_of_lines(lines):
    """把一页的行分成 标题 / 正文 / 小字。"""
    titles, body, small = [], [], []
    for l in lines:
        if is_title(l):
            titles.append(l)
        elif BODY_LO <= l[4] <= BODY_HI:
            body.append(l)
        elif l[4] <= TITLE_HI:
            small.append(l)
    return titles, body, small


def paras_of(body):
    body = sorted(body, key=lambda r: (r[1], r[0]))
    paras, cur = [], None
    for x0, y0, x1, y1, sz, t in body:
        if cur and abs(x0 - cur["x0"]) < 30 and 0 < y0 - cur["y1"] < sz * 1.9:
            cur["text"] += t
            cur["y1"] = y1
        else:
            if cur:
                paras.append(cur)
            cur = {"x0": x0, "y0": y0, "y1": y1, "text": t}
    if cur:
        paras.append(cur)
    return paras


def merge_overlaps(regions, pad=10):
    out = []
    for r in sorted(regions, key=lambda r: (r.y0, r.x0)):
        for k, o in enumerate(out):
            if (o + fitz.Rect(-pad, -pad, pad, pad)).intersects(r):
                out[k] = o | r
                break
        else:
            out.append(r)
    return out


def parse_page(page, small, body):
    """返回 [(y, kind, payload)]，fig 的 payload 是 rect（稍后统一裁）。"""
    titles, bodyl, small2 = section_of_lines(epm.page_lines(page))
    small = small2 if small is None else small + small2
    items = [(l[1], "title", l[5]) for l in titles]
    paras = paras_of(bodyl)

    # 题号：左边缘的小数字，挂到下方最近的段落
    qmap = {}
    for x0, y0, x1, y1, sz, t in small:
        if epm.RE_QNO.match(t) and x0 < 90:
            cands = [p for p in paras if -6 <= p["y0"] - y0 <= 30]
            if cands:
                p = min(cands, key=lambda p: p["y0"])
                qmap.setdefault(id(p), t)
    for p in paras:
        q = qmap.get(id(p))
        text = esc(p["text"])
        items.append((p["y0"], "para",
                      f'<span class="qno">{q}</span>{text}' if q else text))

    body_rects = [fitz.Rect(x0, y0, x1, y1) for x0, y0, x1, y1, sz, t in bodyl]
    # 竖式/算式：16pt 左右的数字行、单独成列的符号，都当图的种子（否则会被拆成一条条数字）
    nums = [(x0, y0, x1, y1, sz, t) for x0, y0, x1, y1, sz, t in small
            if 15.5 < sz <= 17.6]
    regions_, loose = epm.fig_regions(page, [l for l in small if l not in nums], body_rects)
    if nums:
        extra = fitz.Rect(min(n[0] for n in nums) - 6, min(n[1] for n in nums) - 6,
                          max(n[2] for n in nums) + 6, max(n[3] for n in nums) + 6)
        regions_.append(extra)
    regions_ = [r for r in regions_ if r.width >= 50 and r.height >= 20]
    # 去掉页面装饰条：极扁的长条（页眉线）、出版社字样所在的窄条
    regions_ = [r for r in regions_ if not (r.height < 26 and r.width > 260)]
    if len(regions_) > 8:
        regions_ = sorted(sorted(regions_, key=lambda r: r.get_area(), reverse=True)[:8],
                          key=lambda r: (r.y0, r.x0))
    regions_ = merge_overlaps(regions_)
    for r in regions_:
        items.append((r.y0, "fig", r))
    for x0, y0, x1, y1, sz, t in loose:
        if epm.RE_QNO.match(t) or len(t) < 2:
            continue
        items.append((y0, "side", esc(t)))
    items.sort(key=lambda it: it[0])
    return [(k, p) for _, k, p in items]


def build_book(book: str) -> dict:
    pdf = next(RAW.glob(f"*{CN[book[5:]]}*.pdf"), None)
    if pdf is None:
        raise SystemExit(f"缺 PDF：{book}")
    doc = fitz.open(pdf)
    units = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))["units"]
    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for old in img_dir.glob("*.png"):
        old.unlink()

    sections, toc = [], []
    off = units[0]["pdf_page"] - 1 if units and units[0].get("pdf_page") else 4
    for ui, u in enumerate(units, 1):
        start, end = u.get("pdf_page"), u.get("pdf_end")
        if not start or not end:
            continue
        ukey = ui
        chapter = (f"第{u['no_cn']}单元 " if u.get("no") else "") + u["name"]
        cur, skip, group = None, False, []

        def open_sec(title, printed):
            s = {"title": title, "printed": [printed, printed], "items": []}
            group.append(s)
            return s

        for pno in range(start, end + 1):
            page = doc[pno - 1]
            printed = pno - off
            if "目录" in page.get_text("text"):
                continue                      # 目录页不是教学内容
            for kind, payload in parse_page(page, None, None):
                if kind == "title":
                    t = re.sub(r"\s+", "", payload)
                    t = re.sub(r"^\d+\.\s*", "", t)
                    if t in ("目录", "后记") or t in set("一二三四五六七八九十"):
                        continue
                    payload = t
                    if epm.RE_PRACTICE.match(payload):   # 练习页整段跳过
                        skip = True
                        continue
                    skip = False
                    if epm.RE_REVIEW.match(payload):
                        cur = open_sec(payload, printed)
                    elif cur is None or cur["items"]:
                        cur = open_sec(payload, printed)
                    else:
                        cur["title"] = payload
                    continue
                if skip or cur is None:
                    continue
                cur["items"].append((kind, payload, printed))
                cur["printed"][1] = printed

        group = [s for s in group if s["items"]]
        if not group:                     # 单元里没有可认的课时标题（综合实践/实践单元）
            cur = None
            skip = False
            for pno in range(start, end + 1):
                page = doc[pno - 1]
                printed = pno - off
                if "目录" in page.get_text("text"):
                    continue
                for kind, payload in parse_page(page, None, None):
                    if kind == "title":
                        if epm.RE_PRACTICE.match(payload):
                            skip = True
                            continue
                        skip = False
                        continue
                    if skip or cur is None:
                        if skip:
                            continue
                        cur = open_sec(u["name"], printed)
                    cur["items"].append((kind, payload, printed))
                    cur["printed"][1] = printed
            group = [s for s in group if s["items"]]
        if not group:
            continue
        for s in group:                   # 编号稍后按「产出的单元顺序」重排
            blocks, n = [], 0
            s["unit_idx"] = ukey
            for kind, payload, printed in s["items"]:
                if kind == "para":
                    blocks.append({"kind": "p", "html": payload})
                elif kind == "side":
                    blocks.append({"kind": "side", "html": payload})
                else:
                    n += 1
                    blocks.append({"kind": "fig", "_rect": list(payload), "_page": printed,
                                   "src": None, "w": 92, "alt": ""})
            sections.append({"no": None, "title": s["title"], "chapter": chapter,
                             "meta": f"{CN[book[5:]]} · {u['name']} · 教材 第 {s['printed'][0]}–{s['printed'][1]} 页",
                             "blocks": blocks})
            toc.append((chapter, {"title": s["title"]}))

    # 编号：按实际产出的单元顺序 c.1、c.2…，并给图命名
    chapters, gi = [], {}
    for chapter, _ in toc:
        if chapter not in gi:
            gi[chapter] = len(chapters) + 1
            chapters.append(chapter)
    counters = {}
    for s, (chapter, _) in zip(sections, toc):
        c = gi[chapter]
        counters[c] = counters.get(c, 0) + 1
        s["no"] = f"{c}.{counters[c]}"
        n = 0
        for b in s["blocks"]:
            if b["kind"] == "fig":
                n += 1
                b["src"] = f"img/{book}/{book}-{s['no'].replace('.', '-')}-{n}.png"
    toc = [(chapter, {"no": s["no"], "title": s["title"],
                      "href": f"{book}-{s['no'].replace('.', '-')}.html"})
           for s, (chapter, _) in zip(sections, toc)]

    # 裁图（按记录里的印刷页找页）
    for s in sections:
        for b in s["blocks"]:
            if b["kind"] != "fig":
                continue
            printed = b.pop("_page")
            r = fitz.Rect(*b.pop("_rect"))
            page = find_page(doc, printed)
            page.get_pixmap(clip=r, matrix=fitz.Matrix(3.2, 3.2)).save(
                img_dir / Path(b["src"]).name)

    # TOC 分组
    tocs, seen = [], {}
    for chapter, item in toc:
        if chapter not in seen:
            seen[chapter] = {"ch": chapter, "em": "", "items": []}
            tocs.append(seen[chapter])
        seen[chapter]["items"].append(item)
    for g in tocs:
        g["em"] = f"{len(g['items'])} 节"

    out = {
        "book_id": book,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "小学数学",
        "book_label": "人教版 · " + CN[book[5:]],
        "out_dir": f"output/web/prim/math/{book}",
        "footer": f"内容取自人教版数学{CN[book[5:]]}（教材正文按原页重排，插图按原页裁切）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "toc": tocs,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    nfig = sum(1 for s in sections for b in s["blocks"] if b["kind"] == "fig")
    print(f"{book}: {len(tocs)} 单元 / {len(sections)} 节 / {nfig} 图")
    return out


_FOLIO = {}


def find_page(doc, printed):
    """按印刷页反查 page 对象（用页脚数字建立映射，找不到就按偏移猜）。"""
    if "map" not in _FOLIO:
        m = {}
        for i in range(doc.page_count):
            f = epm.folio_of(doc[i], None)
            if f:
                m.setdefault(f, i)
        _FOLIO["map"] = m
    idx = _FOLIO["map"].get(printed)
    if idx is None:
        idx = printed + 3
    return doc[min(max(idx, 0), doc.page_count - 1)]


if __name__ == "__main__":
    for b in sys.argv[1:] or ["math-g4a"]:
        build_book(b)
