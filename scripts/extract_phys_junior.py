# -*- coding: utf-8 -*-
"""初中物理（人教 2022 课标修订）内容层抽取。

为什么不直接跑 `extract_math_junior.py`：两处版面事实不同，硬跑会静默抽错。
1. **节号不是小数，是「第N节」**。数学是「13.1」，物理是「第1节 长度和时间的测量」，
   `^(\d{1,2})\.(\d{1,2})` 一节都认不出，整本书会退化成「只有章、没有节」。
2. **知识颗粒不在例题上**。数学靠「例1/例2」定位知识点；物理 2022 版正文基本不出编号例题，
   真正的知识点是节内的**小标题**（「长度的单位」「长度的测量」「误差」），字号 14，正文 12。
   所以这一版抽小标题，不抽例题。

其余（目录页定位、页码偏移、行聚类、正文落盘、units/meta 结构）全部复用，
产物与数学同构，`build_math_knowledge.py` 那套「单元目标 + 点」可以直接接。

输出
- data/derived/phy/<book>/outline.json
- data/derived/phy/<book>/sections/<sid>.json   每节正文 + 小标题 + 板块计数
- data/derived/phy/<book>/units.json、units/<uid>.json、meta.json

用法
    python scripts/extract_phys_junior.py phy-g8a phy-g8b phy-g9c
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_math import (  # noqa: E402
    cluster_rows,
    detect_offset,
    find_toc_page,
    join_row,
    read_manifest,
    spans_of,
)
from extract_math_junior import CN, norm  # noqa: E402  章号中文数字、全角转半角

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "phy"

# 2022 版物理的栏目（书前「致同学」里逐条列过）。它们不是知识点，是活动板块：
# 「问题」引入、「实验/演示」动手与观察、「想想做做/想想议议」活动、「科学世界 / STS」拓展、
# 「练习与应用」本节练习、「复习与提高」全章复习、「跨学科实践」独立成节（第5节）。
BLOCKS = ("问题", "实验", "演示", "想想做做", "想想议议", "科学世界",
          "科学·技术·社会·环境", "拓展实验", "练习与应用", "复习与提高")
PRACTICE_LABELS = ("练习与应用", "复习与提高")
# 字体即语义：2022 版人教物理把「节内小标题」统一成 14pt 方正兰亭中黑 + 主题蓝 3677bc，
# 而「问题/实验/想想做做/小资料」这类栏目是 12pt 方正兰亭大黑 + 同一个蓝。
# 只按字号筛会把两者混在一起，还会把正文里放大到 14pt 的公式、折行残句吃进来。
SUBHEAD_FONT = "FZLTZHJW"
BLOCK_FONT = "FZLTDHJW"
ACCENT = 0x3677BC
# 栏目名、章末板块、侧栏标题——不是知识点
NOT_SUBHEAD = {"小资料", "例题", "章后小结", "知识梳理", "体会、感悟", "方法点拨",
               "项目小结", "章小结示例", "索引", "后记"} 
CHAPTER_RE = re.compile(r"^第([一二三四五六七八九十]{1,3})章")
SECTION_RE = re.compile(r"^第(\d{1,2})节")


def rows_sized(doc, pno: int):
    """一行文本 + 该行最大字号。小标题靠字号分，跟正文用同一套行聚类。"""
    out = []
    for row in cluster_rows(spans_of(doc[pno]), tol=16):
        txt = join_row(row).strip()
        if txt:
            out.append((txt, max((s[3] for s in row), default=0)))
    return out


def typed_lines(doc, pno: int):
    """行级 (文本, 字号, 字体, 颜色, 行首x)。字体是这一版区分小标题与栏目的唯一可靠信号，
    行聚类会把左栏正文和右栏小标题并成一行，所以这里回到 span 级、按行取属性。"""
    out = []
    for block in doc[pno].get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            txt = "".join(s["text"] for s in spans).strip()
            if "仅供个人学习使用" in txt:
                continue
            first = spans[0]
            out.append({"text": txt, "size": max(s["size"] for s in spans),
                        "font": max((s["font"] for s in spans), key=lambda f: len(f)),
                        "color": first["color"], "x": first["bbox"][0]})
    return out


def body_size_of(doc, start: int, end: int) -> float:
    """正文主字号：按字数投票（物理正文 12，小标题 14，节标题 21）。"""
    c = collections.Counter()
    for p in range(start, end + 1):
        for ln in typed_lines(doc, p):
            c[round(ln["size"], 1)] += len(ln["text"])
    return c.most_common(1)[0][0] if c else 12.0


def parse_toc(doc):
    """返回 (章列表, 前置页, 后置页, 目录页, 偏移)。

    物理目录一行是「第1节 长度和时间的测量 ………………… 11」，点引线是一串「…」，
    长名字会折成两行（「跨学科实践：制作隔音」/「房间模型 …… 53」），所以：
    先把名字里的点引线剥掉，再处理折行拼接；冒号要放行（「跨学科实践：…」本身带冒号）。
    """
    pno = find_toc_page(doc)
    if pno is None:
        raise SystemExit("找不到目录页")
    offset = detect_offset(doc)

    rows, pending, last_page = [], "", 0
    for page_no in range(pno, min(pno + 5, doc.page_count)):
        got = []
        for row in cluster_rows(spans_of(doc[page_no]), tol=16):
            texts = [t for _, t, _, _ in row]
            if len(texts) < 2:
                continue
            # 页号码那一格：先剥掉行尾跑到版心外的单字杂字（八上「第4节 密度的应用 …… 152 汉」），
            # 再要求最右一格是纯数字。不能取「行内任一数字」——「第」「1」「节」是三个 span，
            # 拿任一数字会把节号当页码。
            j = len(texts) - 1
            while j > 0 and len(norm(texts[j])) <= 1 and not norm(texts[j]).isdigit():
                j -= 1
            if not re.fullmatch(r"\d{1,3}", norm(texts[j])):
                cand = norm("".join(texts[:j + 1])).strip("…·")
                # 长条目会折成两三行（九全「第二十二章 能源与可持续 / 发展 / …… 188」），
                # 逐行往后攒，不能覆盖前一行。
                if cand and "目录" not in cand and len(pending + cand) <= 30:
                    pending += cand
                else:
                    pending = ""
                continue
            name = norm(pending + "".join(texts[:j])).strip("…·")
            pending = ""
            if not name or len(name) > 30 or re.search(r"[。？！，；]", name):
                continue
            got.append({"name": name, "page": int(norm(texts[j]))})
        # 目录页码单调递增；一旦读到比上一条还小的页码，说明已经翻到正文了。
        kept = [g for g in got if g["page"] >= last_page]
        if page_no > pno and not kept:
            break
        if kept:
            last_page = kept[-1]["page"]
        rows += kept

    chapters, front, back, cur = [], [], [], None
    for r in rows:
        name, page = r["name"], r["page"]
        m_ch = CHAPTER_RE.match(name)
        m_sec = SECTION_RE.match(name)
        if m_ch:
            cur = {"no": CN.get(m_ch.group(1)), "name": name[len(m_ch.group(0)):],
                   "page": page, "kind": "chapter", "sections": []}
            chapters.append(cur)
            continue
        if m_sec and cur is not None:
            cur["sections"].append({
                "ch": cur["no"], "sec": int(m_sec.group(1)),
                "no": "第%s节" % m_sec.group(1),
                "name": name[len(m_sec.group(0)):],
                "page": page,
                "kind": "project" if name[len(m_sec.group(0)):].startswith("跨学科实践") else "section"})
            continue
        if cur is None:
            front.append({"name": name, "page": page, "kind": "preface"})
        else:
            back.append({"name": name, "page": page, "kind": "appendix"})
    return chapters, front, back, pno, offset


def is_subhead(ln: dict, body: float) -> bool:
    txt = ln["text"]
    if ln["color"] != ACCENT:
        return False
    # 知识点用「方正兰亭中黑」；「问题/实验/想想做做/小资料」这类栏目用「方正兰亭大黑」。
    # 两者同色同字号档，靠字族分开。
    if not ln["font"].upper().startswith(SUBHEAD_FONT):
        return False
    if ln["size"] < 11.5:
        return False
    if not (2 <= len(txt) <= 20):
        return False
    if re.match(r"^(第\d+节|第[一二三四五六七八九十]+章|图|表|例)", norm(txt)):
        return False
    if re.search(r"[。？！，；：、…=]", txt):
        return False
    key = norm(txt).strip("：:")
    if key in NOT_SUBHEAD or key in BLOCKS:
        return False
    if key.startswith("章小结") or key.startswith("项目小结"):
        return False
    return bool(re.search(r"[\u4e00-\u9fa5]", txt))


def scan_section(doc, pdf_start: int, pdf_end: int, section_title: str = "") -> dict:
    subheads, practices, examples, blocks = [], [], [], collections.Counter()
    chars = 0
    body = body_size_of(doc, pdf_start, pdf_end)
    for p in range(pdf_start, pdf_end + 1):
        for ln in typed_lines(doc, p):
            chars += len(ln["text"])
            key = norm(ln["text"]).strip("：:")
            if key in BLOCKS:
                blocks[key] += 1
                if key in PRACTICE_LABELS:
                    practices.append({"label": key, "page": p, "text": ln["text"][:40]})
                continue
            if key == "例题":
                examples.append({"no": len(examples) + 1, "page": p})
                continue
            if is_subhead(ln, body):
                name = re.sub(r"^[^\u4e00-\u9fa5A-Za-z]+", "", ln["text"]).strip()
                name = re.sub(r"^(科学世界|科学·技术·社会·环境|STS)\s*", "", name).strip()
                # 节内首行常把节标题再用 14pt 蓝字排一遍，这不是知识点
                if norm(name) == norm(section_title):
                    continue
                if name and (not subheads or subheads[-1]["name"] != name):
                    subheads.append({"name": name, "page": p})
    return {"subheads": subheads, "practices": practices, "examples": examples,
            "blocks": dict(blocks), "chars": chars, "body_size": body}


def main(book_id: str) -> None:
    meta = read_manifest(book_id)
    doc = pymupdf.open(ROOT / meta["rel_path"])
    chapters, front, back, toc_page, offset = parse_toc(doc)

    out_dir = DERIVED / book_id
    (out_dir / "sections").mkdir(parents=True, exist_ok=True)

    flat = [(ch, s) for ch in chapters for s in ch["sections"]]
    pages_all = doc.page_count
    stats = {"chapters": len(chapters), "sections": 0, "subheads": 0,
             "examples": 0, "practices": 0, "chars": 0, "no_subhead_sections": []}

    for i, (ch, s) in enumerate(flat):
        pdf_start = min(s["page"] + offset, pages_all - 1)
        nxt = flat[i + 1][1]["page"] if i + 1 < len(flat) else None
        pdf_end = (min(nxt + offset, pages_all - 1) - 1) if nxt else pages_all - 1
        # 最后一节不能吃到书末的「索引」——那里是索词表，不是正文
        if nxt is None and back:
            pdf_end = min(pdf_end, back[0]["page"] + offset - 1)
        if pdf_end < pdf_start:
            pdf_end = pdf_start
        sc = scan_section(doc, pdf_start, pdf_end, s["name"])
        # 有的节整节就是一个探究（八上「凸透镜成像的规律」只有问题/实验/想想议议三个栏目，
        # 没有小标题），这时节的标题本身就是唯一的知识颗粒，拿它兜底并标记来源。
        if not sc["subheads"]:
            sc["subheads"] = [{"name": s["name"], "page": s["page"] + offset, "from": "title"}]
        # 跨学科实践的小标题是按 y 扫出来的（项目提出/项目分析/项目实施的版面顺序与阅读顺序不一致），
        # 一律按页序排，页内按出现顺序。
        sc["subheads"].sort(key=lambda h: h["page"])
        sid = "%s-c%02d-s%d" % (book_id, s["ch"], s["sec"])
        s.update({"sid": sid, "pdf_start": pdf_start, "pdf_end": pdf_end,
                  "printed_end": pdf_end - offset, "span_clamped": False,
                  "subheads": sc["subheads"], "practices": sc["practices"],
                  "examples": sc["examples"], "blocks": sc["blocks"],
                  "stats": {"subheads": len(sc["subheads"]),
                            "examples": len(sc["examples"]),
                            "practices": len(sc["practices"]),
                            "pages": pdf_end - pdf_start + 1, "chars": sc["chars"]}})
        text = "\n".join("\n".join(join_row(r).strip() for r in cluster_rows(spans_of(doc[p]), tol=16))
                         for p in range(pdf_start, pdf_end + 1))
        json.dump({"sid": sid, "chapter": ch["name"], "name": s["name"],
                   "printed_start": s["page"], "printed_end": s["printed_end"],
                   "subheads": sc["subheads"], "blocks": sc["blocks"], "text": text},
                  open(out_dir / "sections" / (sid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        stats["sections"] += 1
        stats["subheads"] += len(sc["subheads"])
        stats["examples"] += len(sc["examples"])
        stats["practices"] += len(sc["practices"])
        stats["chars"] += sc["chars"]
        if not sc["subheads"]:
            stats["no_subhead_sections"].append(sid)

    json.dump({"book_id": book_id, "title": meta["title"], "edition": meta.get("edition", ""),
               "toc_page": toc_page, "offset": offset, "front": front, "back": back,
               "chapters": chapters, "stats": stats},
              open(out_dir / "outline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    emit_primary_schema(book_id, meta, chapters, offset, doc, out_dir)

    print("%s 目录 p%d 偏移+%d · 章 %d · 节 %d · 小标题 %d · 例题 %d · 练习板块 %d · 正文 %d 字"
          % (book_id, toc_page, offset, stats["chapters"], stats["sections"],
             stats["subheads"], stats["examples"], stats["practices"], stats["chars"]))
    if stats["no_subhead_sections"]:
        print("  无小标题的节（需人看）：", ", ".join(stats["no_subhead_sections"]))


def emit_primary_schema(book_id, meta, chapters, offset, doc, out_dir: Path):
    """摊成 units.json / units/<uid>.json / meta.json，键名与数学同构（unit = 章）。

    与数学的差别只有一处：知识点字段是 `subheads`（节内小标题），没有 examples。
    `examples` 仍然给空数组，免得下游 `detail["examples"]` 取不到而炸。
    """
    units = []
    for i, ch in enumerate(chapters, 1):
        uid = "%s-u%d" % (book_id, i)
        examples, practices, subheads = [], [], []
        for s in ch["sections"]:
            for e in s.get("examples", []):
                examples.append({"label": "", "no": len(examples) + 1,
                                 "page": e["page"] - offset, "pdf_page": e["page"],
                                 "section": s["sid"]})
            for p in s["practices"]:
                practices.append({"label": p["label"], "block": "practice",
                                  "page": p["page"] - offset, "pdf_page": p["page"],
                                  "text": p["text"], "section": s["sid"]})
            for h in s["subheads"]:
                rec = {"name": h["name"], "page": h["page"] - offset,
                       "pdf_page": h["page"], "section": s["sid"]}
                if h.get("from"):
                    rec["from"] = h["from"]
                subheads.append(rec)
        printed_end = max((s["printed_end"] for s in ch["sections"]), default=ch["page"])
        detail = {
            "unit_id": uid, "book_id": book_id, "index": i, "no_cn": None, "no": ch["no"],
            "kind": "chapter", "name": ch["name"],
            "pages": {"printed_start": ch["page"], "printed_end": printed_end,
                      "pdf_start": min(s["pdf_start"] for s in ch["sections"]),
                      "pdf_end": max(s["pdf_end"] for s in ch["sections"])},
            "examples": examples, "practices": practices, "subheads": subheads,
            "sections": [{"no": s["no"], "title": s["name"], "page": s["page"],
                          "sid": s["sid"]} for s in ch["sections"]],
            "appendix": [],
            "stats": {"examples": len(examples), "practices": len(practices),
                      "subheads": len(subheads), "sections": len(ch["sections"]),
                      "chars": sum(s["stats"]["chars"] for s in ch["sections"]),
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
    g = meta.get("grade")
    try:
        g = int(g)
    except (TypeError, ValueError):
        pass
    json.dump({"canonical_id": book_id, "subject": "phy", "grade": g,
               "semester": meta.get("semester"), "title": meta["title"],
               "edition": meta.get("edition", ""), "source_pdf": meta["rel_path"],
               "page_count": doc.page_count, "page_offset": offset,
               "extractor": "extract_phys_junior.py"},
              open(out_dir / "meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    for arg in sys.argv[1:] or ["phy-g8a"]:
        main(arg)

