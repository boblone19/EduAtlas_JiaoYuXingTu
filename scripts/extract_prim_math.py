# -*- coding: utf-8 -*-
"""小学数学 12 册 → 节页（一课时一页）的抽取器。

取的是「教材上印了什么」，不是「知识库怎么说」：正文按字号还原成 HTML，凡不是正文的东西
（插图、竖式、气泡、公式、表格）一律按区域裁图插回原位 —— 小学课本里分数和竖式是堆叠排版，
文字层抽出来是 `1/21/2` 这种错位行，裁图才不走形。

三条口径（都是校准出来的，不是拍的）
    ① 正文字号按册自动认：统计全册各字号的字数，占字数最多的那一档就是正文（一年级 16pt、
       三年级 14pt 都不一样，所以不能写死）。标题档 = 正文 × 1.15 以上。
    ② 课时按「练习X」切：人教版的每一课时都以它自己的练习收尾，`练习一 … 练习N` 是全册连续
       编号，标题字号又明显大于正文，是最稳的切分锚点。一个单元里没有练习的（如三上第一单元
       观察物体）就是 1 课时。
    ③ 只裁「不是正文」的区域：位图、矢量图、小字（气泡/图注/单位说明）。同一页里相距 14pt
       以内的并成一块再裁，避免把一句话裁成一条图片带。

页码：页脚纯数字是印刷页，逐页读；读不到就按该册「pdf 页 - 偏移」补。

用法
    python scripts/extract_prim_math.py                 # 12 册全跑
    python scripts/extract_prim_math.py math-g3a        # 只跑一册
    python scripts/extract_prim_math.py --report        # 只打印各册切分统计
"""

from __future__ import annotations

import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material/elementary-school/mathematics"
DER = ROOT / "data/derived/math"
SEC_DIR = ROOT / "data/sections"
IMG_ROOT = ROOT / "output/web/prim/math"

BOOKS = ["math-g1a", "math-g1b", "math-g2a", "math-g2b", "math-g3a", "math-g3b",
         "math-g4a", "math-g4b", "math-g5a", "math-g5b", "math-g6a", "math-g6b"]

LABELS = {b: b[5:] for b in BOOKS}
CN = {"g1a": "一年级上册", "g1b": "一年级下册", "g2a": "二年级上册", "g2b": "二年级下册",
      "g3a": "三年级上册", "g3b": "三年级下册", "g4a": "四年级上册", "g4b": "四年级下册",
      "g5a": "五年级上册", "g5b": "五年级下册", "g6a": "六年级上册", "g6b": "六年级下册"}

CN_NUM = "一二三四五六七八九十"
RE_FOLIO = re.compile(r"^\d{1,3}$")
RE_PRACTICE = re.compile(rf"^练习[{CN_NUM}]{{1,3}}$")
RE_REVIEW = re.compile(r"^(整理和复习|总复习|本册总复习)$")
RE_QNO = re.compile(r"^\d{1,2}$")
FOOTER_RATIO = 0.90


def esc(s):
    return html.escape(s, quote=False)


def page_lines(page):
    H = page.rect.height
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if not t:
                continue
            x0, y0, x1, y1 = l["bbox"]
            if y0 > H * FOOTER_RATIO:
                continue
            if "仅供个人学习" in t or "未经授权" in t:
                continue
            sz = round(max(s["size"] for s in l["spans"]), 1)
            out.append((x0, y0, x1, y1, sz, re.sub(r"[ \u3000]+", " ", t)))
    out.sort(key=lambda r: (round(r[1], 1), r[0]))
    return out


def body_size_of(doc, pages):
    """全册占字数最多的字号 = 正文。"""
    c = Counter()
    for pno in pages:
        for x0, y0, x1, y1, sz, t in page_lines(doc[pno - 1]):
            if 9.5 <= sz <= 20:
                c[sz] += len(t)
    return c.most_common(1)[0][0] if c else 14.0


def folio_of(page, fallback):
    H = page.rect.height
    hits = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t and RE_FOLIO.match(t) and l["bbox"][1] > H * FOOTER_RATIO:
                hits.append(int(t))
    return hits[0] if len(hits) == 1 else fallback


def fig_regions(page, small_lines, body_rects):
    """图的种子只取位图与矢量图；小字要么并进图，要么当小字排，不单独成图。

    只拿小字当种子会把「厚度不到1厘米……」这种一句气泡裁成一条图片带，页面上就成了
    一堆碎图片条。改成：先由图元定位，再把挨着图（20pt 内或落在图框里）的小字并进去。
    """
    H, W = page.rect.height, page.rect.width
    seeds = []
    for d in page.get_drawings():
        r = fitz.Rect(d["rect"])
        if r.width >= 4 and r.height >= 4:
            seeds.append(r)
    for info in page.get_image_info():
        seeds.append(fitz.Rect(info["bbox"]))
    if not seeds:
        return [], small_lines
    pad = fitz.Rect(-14, -14, 14, 14)
    changed = True
    while changed:
        changed = False
        out = []
        for r in seeds:
            for k, o in enumerate(out):
                if (o + pad).intersects(r) or (r + pad).intersects(o):
                    out[k] = o | r
                    changed = True
                    break
            else:
                out.append(r)
        seeds = out
    # 小字归属：落在图框内或离框 20pt 内
    near = fitz.Rect(-20, -20, 20, 20)
    used, loose = set(), []
    for i, (x0, y0, x1, y1, sz, t) in enumerate(small_lines):
        r = fitz.Rect(x0, y0, x1, y1)
        hit = None
        for k, s in enumerate(seeds):
            if s.intersects(r) or (s + near).intersects(r):
                hit = k
                break
        if hit is None:
            loose.append((x0, y0, x1, y1, sz, t))
        else:
            used.add(i)
            seeds[hit] = seeds[hit] | r
    keep = []
    for r in seeds:
        r = fitz.Rect(max(0, r.x0 - 2), max(0, r.y0 - 2), min(W, r.x1 + 2), min(H, r.y1 + 2))
        if r.width < 44 or r.height < 16:
            continue
        if r.height > H * 0.9:
            continue
        inter = sum((r & br).get_area() for br in body_rects)
        if inter > r.get_area() * 0.35:
            continue
        keep.append(r)
    keep.sort(key=lambda r: (r.y0, r.x0))
    return keep, loose


def parse_page(page, printed, img_dir: Path, stem: str, body: float):
    hi, lo = body * 1.15, body * 0.95
    lines = page_lines(page)
    # 练习/整理和复习：只认字，不认字号（低年级这几行可能跟正文同号）
    heads, rest = [], []
    for l in lines:
        t = l[5]
        if (RE_PRACTICE.match(t) or RE_REVIEW.match(t)) and l[0] < 320:
            heads.append(l)
        else:
            rest.append(l)
    heads += [l for l in rest if l[4] >= hi and l[0] <= 320]
    heads_ids = {id(l) for l in heads}
    bodyl = [l for l in rest if lo <= l[4] < hi]
    small = [l for l in rest if l[4] < lo or (l[4] >= hi and l[0] > 320)]

    items = [(l[1], "head", l[5]) for l in heads]

    # 正文分段
    bodyl.sort(key=lambda r: (r[1], r[0]))
    paras, cur = [], None
    for x0, y0, x1, y1, sz, t in bodyl:
        if cur and abs(x0 - cur["x0"]) < 30 and 0 < y0 - cur["y1"] < sz * 1.9:
            cur["text"] += t
            cur["y1"] = y1
        else:
            if cur:
                paras.append(cur)
            cur = {"x0": x0, "y0": y0, "y1": y1, "text": t}
    if cur:
        paras.append(cur)

    # 题号（贴着左边缘的小数字）挂到它下面最近的一段
    qmap = {}
    for x0, y0, x1, y1, sz, t in small:
        if RE_QNO.match(t) and x0 < 90:
            cands = [p for p in paras if -6 <= p["y0"] - y0 <= 30]
            if cands:
                p = min(cands, key=lambda p: p["y0"])
                qmap.setdefault(id(p), t)

    for p in paras:
        q = qmap.get(id(p))
        text = esc(p["text"])
        items.append((p["y0"], "para", f'<span class="qno">{q}</span>{text}' if q else text))

    body_rects = [fitz.Rect(x0, y0, x1, y1) for x0, y0, x1, y1, sz, t in bodyl]
    regions_, loose = fig_regions(page, small, body_rects)
    for i, r in enumerate(regions_, 1):
        name = f"{stem}-{printed}-{i}.png"
        page.get_pixmap(clip=r, matrix=fitz.Matrix(3, 3)).save(img_dir / name)
        items.append((r.y0, "fig", {"src": f"img/{name}", "w": 92, "alt": ""}))
    # 没挨着任何图的小字（气泡、说明句）照小字排，不裁成图片带
    for x0, y0, x1, y1, sz, t in loose:
        if RE_QNO.match(t) or len(t) < 2:
            continue
        items.append((y0, "side", esc(t)))

    items.sort(key=lambda it: it[0])
    return [(k, p) for _, k, p in items]


def build_book(book: str, write=True) -> dict:
    pdf = next(RAW.glob(f"*{CN[book[5:]]}*.pdf"), None)
    if pdf is None:
        raise SystemExit(f"缺 PDF：{book}")
    doc = fitz.open(pdf)
    units = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))["units"]
    spans = [(u["pdf_page"], u["pdf_end"]) for u in units if u.get("pdf_page") and u.get("pdf_end")]
    body = body_size_of(doc, [p for a, b in spans for p in range(a, b + 1)])
    img_dir = IMG_ROOT / book / "img"
    img_dir.mkdir(parents=True, exist_ok=True)

    sections, toc = [], []
    for u in units:
        start, end = u.get("pdf_page"), u.get("pdf_end")
        if not start or not end:
            continue
        ukey = u["no"] if u.get("no") else u.get("index", 1)
        group = {"ch": (f"第{u['no_cn']}单元 " if u.get("no") else "") + u["name"],
                 "em": "", "items": []}
        cur = None
        for pno in range(start, end + 1):
            page = doc[pno - 1]
            printed = folio_of(page, pno)
            for kind, payload in parse_page(page, printed, img_dir, book, body):
                if kind == "head":
                    if RE_PRACTICE.match(payload) or RE_REVIEW.match(payload):
                        if cur is None:
                            cur = {"title": u["name"], "unit": u, "blocks": [],
                                   "printed": [printed, printed], "done": False}
                            group["items"].append(cur)
                        cur["blocks"].append({"kind": "raw",
                                              "html": f'<h2 class="practice">{esc(payload)}</h2>'})
                        cur["done"] = True          # 练习是这个课时的收尾
                        continue
                    if cur is None:                 # 课时标题：本节第一行大字
                        cur = {"title": payload, "unit": u, "blocks": [],
                               "printed": [printed, printed], "done": False}
                        group["items"].append(cur)
                    elif cur["done"]:               # 上一课时已收尾 -> 这是下一课时
                        cur = {"title": payload, "unit": u, "blocks": [],
                               "printed": [printed, printed], "done": False}
                        group["items"].append(cur)
                    elif not cur["blocks"]:         # 本节开头就是标题
                        cur["title"] = payload
                    else:                           # 节内小标题
                        cur["blocks"].append({"kind": "raw",
                                              "html": f'<h2 class="sub">{esc(payload)}</h2>'})
                    continue
                if cur is None:      # 单元导览页 / 没有课时标题的单元
                    cur = {"title": u["name"], "unit": u, "blocks": [],
                           "printed": [printed, printed], "done": False}
                    group["items"].append(cur)
                if kind == "para":
                    cur["blocks"].append({"kind": "p", "html": payload})
                elif kind == "fig":
                    cur["blocks"].append({"kind": "fig", **payload})
                cur["printed"][1] = printed
        if cur and cur["blocks"]:
            pass
        sections.extend(group["items"])

        # 编号：一节就是 unit.1，多节按出现顺序 unit.1…unit.n
        multi = len(group["items"]) > 1
        for i, it in enumerate(group["items"], 1):
            it["no"] = f"{ukey}.{i}" if multi else f"{ukey}.1"
            it["href"] = f"{book}-{it['no'].replace('.', '-')}.html"
        group["items"] = [{"no": it["no"], "title": it["title"], "href": it["href"]}
                          for it in group["items"]]
        group["em"] = f"{len(group['items'])} 节"
        if group["items"]:
            toc.append(group)

    uniq, seen = [], set()
    for s in sections:
        if s["no"] in seen:
            continue
        seen.add(s["no"])
        uniq.append(s)
    sections = uniq

    out = {
        "book_id": book,
        "subject_stage": "math.prim",
        "patch": "prim_section.css",
        "home_href": f"math/{book}/index.html",
        "home_label": "小学数学",
        "book_label": "人教版 · " + CN[book[5:]],
        "out_dir": f"output/web/prim/math/{book}",
        "footer": f"内容取自人教版数学{CN[book[5:]]}，正文按教材原页还原、插图按原页裁切；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "toc": toc,
        "sections": [
            {"no": s["no"], "title": s["title"],
             "chapter": (f"第{s['unit']['no_cn']}单元 " if s["unit"].get("no") else "") + s["unit"]["name"],
             "meta": f"{CN[book[5:]]} · {s['unit']['name']} · 教材 第 {s['printed'][0]}–{s['printed'][1]} 页",
             "blocks": s["blocks"]}
            for s in sections
        ],
    }
    nfig = sum(1 for s in out["sections"] for b in s["blocks"] if b["kind"] == "fig")
    if write:
        SEC_DIR.mkdir(parents=True, exist_ok=True)
        (SEC_DIR / f"{book}.auto.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8")
    print(f"{book}: 正文 {body}pt / {len(toc)} 单元 / {len(out['sections'])} 节 / {nfig} 图 "
          f"（{nfig/max(1,len(out['sections'])):.1f} 图每节）")
    return out


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    if "--report" in argv:
        for b in args or BOOKS:
            build_book(b, write=False)
        return
    for b in args or BOOKS:
        build_book(b)


if __name__ == "__main__":
    main(sys.argv)
