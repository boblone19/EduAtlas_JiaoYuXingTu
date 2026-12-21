# -*- coding: utf-8 -*-
"""初中数学（人教 2024 版）内容层抽取 —— 七上 pilot。

为什么不能直接复用 `extract_math.py`：那版是照小学版面写的，两处硬伤在初中会全废。
1. **目录层级不同**。小学目录是「一 观察物体 1」，序号是单个汉字，`toc_row` 认得出；
   初中目录是「第一章 有理数」＋「１．１ 正数和负数」两层，全角数字、章与节各一级。
   跑小学版的结果是 33 条全挤成 kind=practice、no=None，章和节平铺成一张表。
2. **例题编号不同**。小学例题号画在徽章图形里（要按 drawing 数），初中是排版文本「例1」。
   小学版对七上抽到的例题标记是 **0 个**。

所以这一版只做初中的版面事实：
- 章 → 节 两级目录（含「阅读与思考」「数学活动」「小结」「综合与实践」这些板块）
- 每节的印刷页区间、例题（例N）、练习/习题、正文字数
- 每节正文落成独立 txt，供后续写概念条时逐句核原文

输出
- data/derived/math/<book>/outline.json
- data/derived/math/<book>/sections/<sid>.json

用法
    python scripts/extract_math_junior.py math-g7a
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_math import (  # noqa: E402  复用小学版的版面工具，避免两份重复实现
    cluster_rows,
    detect_offset,
    find_toc_page,
    join_row,
    read_manifest,
    spans_of,
)

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "math"

_CN_D = "〇一二三四五六七八九"


def _cn2int(t):
    """二十一 → 21。章号在 2024 版里是全书连续的（八下已到第二十四），
    字典写法每加一册都得补，改成分解算法。"""
    if "十" not in t:
        return _CN_D.index(t) if t in _CN_D else None
    head, _, tail = t.partition("十")
    tens = _CN_D.index(head) if head else 1
    ones = _CN_D.index(tail) if tail else 0
    return tens * 10 + ones


CN = {t: _cn2int(t) for t in (
    "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九",
    "二十", "二十一", "二十二", "二十三", "二十四", "二十五", "二十六",
    "二十七", "二十八", "二十九", "三十")}
FW = str.maketrans("０１２３４５６７８９．", "0123456789.")
# 目录里除了「章」「节」，还混着这些板块。它们不是课时，写概念时要区别对待：
# 「数学活动」「综合与实践」有内容可抽；「阅读与思考」「图说数学史」「小结」只是旁栏。
APPENDIX = ("阅读与思考", "图说数学史", "数学活动", "综合与实践", "探究与发现", "小结", "复习题")
# 几何章（第 6 章）的例题不编号，就一个「例」字，例如「例 图６．１１７是一个…」。
# 只认「例１」「例 2」这种会把整章例题判成 0，所以编号可选，但排除「例如」「例题」。
EXAMPLE_RE = re.compile(r"^例\s*(\d{1,2})(?!\d)")
UNNUMBERED_RE = re.compile(r"^例\s+\S")
PRACTICE_RE = re.compile(r"^(练习|习题|复习题|做一做|思考|探究|归纳|讨论)")


def norm(s: str) -> str:
    return re.sub(r"[\s\u2000-\u200b]+", "", s.translate(FW))


def parse_toc(doc) -> tuple[list[dict], int, int]:
    """返回 (章节列表, 目录页, 偏移)。章为一级，节挂在章的 sections 下。"""
    pno = find_toc_page(doc)
    if pno is None:
        raise SystemExit("找不到目录页")
    offset = detect_offset(doc)
    rows = []
    pending = ""
    for page_no in (pno, pno + 1, pno + 2):
        if page_no >= doc.page_count:
            break
        got = []
        for row in cluster_rows(spans_of(doc[page_no]), tol=16):
            texts = [t for _, t, _, _ in row]
            if len(texts) < 2:
                continue
            # 不能限 spans 数：「６．２直线、射线、线段 １６２」会被顿号切成 7 段，
            # 限 len<=4 时整条被丢掉，结果第 6 章只剩 6.1 和 6.3（漏 6.2 直线射线线段）。
            # 页码是文本层里的全角数字（「１」「２４」），必须先 norm 再判数字，
            # 否则「第一章 有理数 １」整行被当成续行，整章丢掉（实测第一版就这么丢了第一章）。
            page_txt = norm(texts[-1])
            if not re.fullmatch(r"\d{1,3}", page_txt):
                # 目录里长名字会折行，前半行没有页码（「综合与实践 设计学校田径运动会」），
                # 攒起来和下一行拼成一条，否则只会剩「比赛场地」这种半截名字。
                # 但页眉「目 录」也会走这条路，攒进去会把紧邻的「第一章 有理数」污染成
                # 「目录第一章有理数」而不匹配章标题 —— 实测第一版整章因此消失。
                cand = norm("".join(texts))
                pending = cand if (len(cand) <= 16 and "目录" not in cand) else ""
                continue
            name = norm(pending + "".join(texts[:-1]))
            pending = ""
            if not name or len(name) > 26 or re.search(r"[。？！，；：]", name):
                continue
            got.append({"name": name, "page": int(page_txt)})
        if page_no != pno and len(got) < 2:
            break
        rows += got

    chapters, cur = [], None
    for r in rows:
        name, page = r["name"], r["page"]
        m_ch = re.match(r"^第([一二三四五六七八九十]{1,3})章", name)
        m_sec = re.match(r"^(\d{1,2})\.(\d{1,2})", name)
        if m_ch:
            rest = re.sub(r"^第.{1,3}章", "", name)
            cur = {"no": CN.get(m_ch.group(1)), "name": rest, "page": page,
                   "kind": "chapter", "sections": []}
            chapters.append(cur)
            # 旧版九下的目录一行里塞十几条，行聚类会把「第二十六章 反比例函数」和紧随的
            # 「２６．１ 反比例函数」并成一行，章名里就嵌了一节——首跑时每章的第一节
            # 整节丢失（26.1/27.1/28.1/29.1）。这里按第一个「数字.数字」把章名劈开。
            m2 = re.search(r"(\d{1,2})\.(\d{1,2})", rest)
            if m2 and m2.start() > 0:
                cur["name"] = rest[:m2.start()]
                cur["sections"].append({"ch": int(m2.group(1)), "sec": int(m2.group(2)),
                                        "no": m2.group(0),
                                        "name": rest[m2.start() + len(m2.group(0)):],
                                        "page": page, "kind": "section"})
            continue
        if m_sec and cur is not None:
            cur["sections"].append({"ch": int(m_sec.group(1)), "sec": int(m_sec.group(2)),
                                    "no": name[:len(m_sec.group(0))],
                                    "name": name[len(m_sec.group(0)):],
                                    "page": page, "kind": "section"})
            continue
        if name.startswith(APPENDIX) or (cur is not None and name in APPENDIX):
            kind = "activity" if name.startswith(("数学活动", "综合与实践")) else "appendix"
            cur and cur["sections"].append({"ch": None, "sec": None, "no": None,
                                            "name": name, "page": page, "kind": kind})
    return chapters, pno, offset


def page_rows(doc, pno: int):
    return [join_row(r).strip() for r in cluster_rows(spans_of(doc[pno]))]


def scan_section(doc, pdf_start: int, pdf_end: int, body_size: float,
                 loose_example: bool = False) -> dict:
    """一节之内的例题与练习题标记。只认行首出现的「例N」「练习」这类词。"""
    examples, practices, chars = [], [], 0
    for pno in range(pdf_start, pdf_end + 1):
        for text in page_rows(doc, pno):
            if not text:
                continue
            chars += len(text)
            # 湘教版把「例」画成徽章图形（也在文本层里），于是行首成了「例例1」，
            # `^例\s*\d` 匹配不上，那条例题就整天丢了（实测湘教版九下 4.1 这样丢的）。
            if text.startswith("例例"):
                text = text[1:]
            # 「例１」用 norm 后匹配（编号是全角）；几何章的「例 如图…」靠原串里的空格认，
            # 因为 norm 会把「例 如」和「例如」压成一样，只剩原串能分辨。
            m = EXAMPLE_RE.match(norm(text))
            if m:
                examples.append({"label": m.group(1), "page": pno, "text": text[:90]})
                continue
            # 湘教版的无编号例题写成「例某工厂生产了…」，例后既没空格也没编号；
            # UNNUMBERED_RE 要求「例 + 空白」，这里补一条「例 + 非空白非数字」。
            m = UNNUMBERED_RE.match(text)
            # 湘教版的无编号例题写成「例某工厂生产了…」，例后既没空格也没编号。
            # 但人教版正文折行后也会出现「例函数关系…」（「反比例函数」被折断），
            # 所以这条只在补充册里开（loose_example=True），默认关。
            if not m and loose_example:
                m = re.match(r"^例[^\s\d如]", text)
            if m:
                examples.append({"label": None, "page": pno, "text": text[:90]})
                continue
            m2 = PRACTICE_RE.match(text)
            if m2 and len(text) <= 24:
                practices.append({"label": m2.group(1), "page": pno, "text": text[:40]})
    return {"examples": examples, "practices": practices, "chars": chars}


def main(book_id: str):
    meta = read_manifest(book_id)
    pdf = ROOT / meta["rel_path"]
    doc = pymupdf.open(pdf)
    chapters, toc_page, offset = parse_toc(doc)

    out_dir = DERIVED / book_id
    (out_dir / "sections").mkdir(parents=True, exist_ok=True)

    # 章 → 节 的页区间：用「下一节（或下一章的节）起始页 - 1」推，最后一节到书末
    flat = []
    for ch in chapters:
        for s in ch["sections"]:
            flat.append((ch, s))
    pages_all = doc.page_count
    stats = {"chapters": len(chapters), "sections": 0, "examples": 0,
             "practices": 0, "chars": 0, "no_example_sections": []}
    for i, (ch, s) in enumerate(flat):
        pdf_start = min(s["page"] + offset, pages_all - 1)
        nxt = flat[i + 1][1]["page"] if i + 1 < len(flat) else None
        pdf_end = (min(nxt + offset, pages_all - 1) - 1) if nxt else pages_all - 1
        if pdf_end < pdf_start:
            pdf_end = pdf_start
        # 「小结」是最后一章最后一节时没有下一节可夹，会一路吃到书末附录（实测 184→195，
        # 12 页里大半是附录）。旁栏板块统一限 6 页，并在数据里标 span_clamped 让人知道这是估的。
        clamped = False
        if s["kind"] in ("appendix", "activity") and pdf_end - pdf_start > 5:
            pdf_end = pdf_start + 5
            clamped = True
        sc = scan_section(doc, pdf_start, pdf_end, 0)
        # sid：只在「节」上有意义（章/板块没有 sec 号）
        sid = ("%s-c%s-s%s" % (book_id, s["ch"], s["sec"]) if s["sec"]
               else "%s-x%d" % (book_id, s["page"]))
        s.update({"sid": sid, "pdf_start": pdf_start, "pdf_end": pdf_end,
                  "printed_end": pdf_end - offset, "span_clamped": clamped,
                  "examples": sc["examples"], "practices": sc["practices"],
                  "stats": {"examples": len(sc["examples"]), "practices": len(sc["practices"]),
                            "pages": pdf_end - pdf_start + 1, "chars": sc["chars"]}})
        text = "\n".join("\n".join(page_rows(doc, p)) for p in range(pdf_start, pdf_end + 1))
        json.dump({"sid": sid, "chapter": ch["name"], "name": s["name"],
                   "printed_start": s["page"], "printed_end": s["printed_end"], "text": text},
                  open(out_dir / "sections" / (sid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        stats["sections"] += 1
        stats["examples"] += len(sc["examples"])
        stats["practices"] += len(sc["practices"])
        stats["chars"] += sc["chars"]
        if s["kind"] == "section" and not sc["examples"]:
            stats["no_example_sections"].append(sid)

    json.dump({"book_id": book_id, "title": meta["title"], "edition": meta.get("edition", ""),
               "toc_page": toc_page, "offset": offset, "chapters": chapters, "stats": stats},
              open(out_dir / "outline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    emit_primary_schema(book_id, meta, chapters, offset, doc, out_dir)

    print("%s 目录 p%d 偏移+%d · 章 %d · 节 %d · 例 %d · 练习 %d · 正文 %d 字"
          % (book_id, toc_page, offset, stats["chapters"], stats["sections"],
             stats["examples"], stats["practices"], stats["chars"]))
    if stats["no_example_sections"]:
        print("  无例题的节（需人看）：", ", ".join(stats["no_example_sections"]))


def emit_primary_schema(book_id, meta, chapters, offset, doc, out_dir: Path):
    """把「章 → 节」摊成小学那套 units.json / units/<uid>.json / meta.json。

    为什么非要兼容小学 schema：`build_math_knowledge.py` 与 `build_concepts.py` 都按
    「unit 有 unit_id/index/no_cn/kind/name/pages，例题有 label/printed/page/pdf_page/text」
    取数，初中若另开一套结构，概念层和桥就得再写一遍。这里只做结构适配，不加任何新语义：
    - unit = 章（教材的一级编号单位），sections = 章里的小节
    - examples 来自各小节扫描，printed 一律 True（例题号确实印在页上，几何章只是不编号）
    - practices 目前为空：初中「练习」标题在文本层里不存在（是装饰图形），抽不到就不编
    """
    units, index_units = [], []
    for i, ch in enumerate(chapters, 1):
        uid = "%s-u%d" % (book_id, i)
        sections = [s for s in ch["sections"] if s["kind"] == "section"]
        others = [s for s in ch["sections"] if s["kind"] != "section"]
        examples, practices = [], []
        for s in ch["sections"]:
            for e in s["examples"]:
                examples.append({"label": e["label"] if e["label"] else "",
                                 "printed": True, "page": e["page"] - offset,
                                 "pdf_page": e["page"], "text": e["text"],
                                 "section": s["sid"]})
            for p in s["practices"]:
                practices.append({"label": p["label"], "block": "practice",
                                  "page": p["page"] - offset, "pdf_page": p["page"],
                                  "text": p["text"]})
        printed_end = max((s["printed_end"] for s in ch["sections"]), default=ch["page"])
        chars = sum(s["stats"]["chars"] if "stats" in s else 0 for s in ch["sections"])
        detail = {
            "unit_id": uid, "book_id": book_id, "index": i, "no_cn": None, "no": ch["no"],
            "kind": "chapter", "name": ch["name"],
            "pages": {"printed_start": ch["page"], "printed_end": printed_end,
                      "pdf_start": min(s["pdf_start"] for s in ch["sections"]),
                      "pdf_end": max(s["pdf_end"] for s in ch["sections"])},
            "examples": examples, "practices": practices,
            "sections": [{"no": s["no"], "title": s["name"], "page": s["page"],
                          "sid": s["sid"]} for s in sections],
            "appendix": [{"name": s["name"], "page": s["page"], "kind": s["kind"],
                          "sid": s["sid"]} for s in others],
            "stats": {"examples": len(examples), "practices": len(practices),
                      "sections": len(sections), "chars": chars,
                      "pages": printed_end - ch["page"] + 1},
        }
        (out_dir / "units").mkdir(parents=True, exist_ok=True)
        json.dump(detail, open(out_dir / "units" / (uid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        units.append({"no_cn": None, "no": ch["no"], "name": ch["name"], "page": ch["page"],
                      "pdf_page": detail["pages"]["pdf_start"], "kind": "chapter",
                      "pdf_end": detail["pages"]["pdf_end"], "printed_end": printed_end,
                      "unit_id": uid, "index": i, "stats": detail["stats"]})

    json.dump({"book_id": book_id, "units": units},
              open(out_dir / "units.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # manifest 里 grade 是字符串 "7"，小学那套 meta.json 是 int 7。不转的话
    # build_concepts 排序时 grade 会 str 与 int 混比（实测 TypeError: '<' not supported）。
    g = meta.get("grade")
    try:
        g = int(g)
    except (TypeError, ValueError):
        pass
    meta_out = {"canonical_id": book_id, "subject": "math", "grade": g,
                "semester": meta.get("semester"), "title": meta["title"],
                "edition": meta.get("edition", ""), "source_pdf": meta["rel_path"],
                "page_count": doc.page_count, "page_offset": offset,
                "extractor": "extract_math_junior.py"}
    json.dump(meta_out, open(out_dir / "meta.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    for arg in sys.argv[1:] or ["math-g7a"]:
        main(arg)
