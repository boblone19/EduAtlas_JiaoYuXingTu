# -*- coding: utf-8 -*-
"""初中化学（人教 2024 版，九上 / 九下）内容层抽取。

为什么不复用 `extract_phys_junior.py`：三处版面事实不同，改常量改不过来。
1. **层级是「单元 → 课题」，不是「章 → 第N节」**。TOC 里是「第一单元  走进化学世界」「课题 1 物质的变化和性质」，
   所以单元当 unit、课题当 section（另有「实验活动 N」「跨学科实践活动 N」也建成节，标 kind）。
2. **页脚是单元名，不是页码**。`detect_offset()` 靠页脚数字投票，化学页脚排的是「第一单元　走进化学世界」，
   投票全落空、退回默认 4，而九上实际偏移是 6 → 整本错两页。这里改成按「单元扉页」定位：
   找一行 21pt 的「第X单元」+ 一行 24pt 的单元名，用 `pdf页 - 目录印刷页` 定偏移，多单元投票。
3. **小标题是「一、……」式的 12pt 蓝紫字，和正文同字号**。正文是 `FZSSK`（宋）12pt，小标题是
   `FZLTZHK`（方正兰亭中黑）12pt + 紫蓝 `#525f9d`，靠**字族 + 颜色 + 中文序号前缀**认，不能靠字号。
   同一个紫蓝色还用在栏目名上（练习与应用 / 想一想 / 提示 / 科学史话 / 学完本课题你知道了什么），
   那些是 10.5pt 且不带「一、」，两边都能分开。

输出与数学/物理同构（unit = 单元，点类型见 `emit_primary_schema`）。

用法
    python scripts/extract_chem_junior.py chem-g9a chem-g9b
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
    find_toc_page,
    join_row,
    read_manifest,
    spans_of,
)
from extract_math_junior import CN, norm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chem"

# 2024 版化学的栏目名（正文里用 10.5pt 蓝紫字排的侧栏标题，不是知识点）
BLOCKS = ("练习与应用", "学完本课题你知道了什么", "思考与讨论", "探究", "实验", "实验现象",
          "科学史话", "科学·技术·社会", "资料卡片", "方法导引", "注意", "提示", "想一想",
          "跨学科实践活动", "整理与提升", "复习与提高", "化学·技术·社会")
PRACTICE_LABELS = ("练习与应用", "复习与提高")
# 字族即语义：小标题 = 方正兰亭中黑（FZLTZH*）12pt + 紫蓝 525f9d + 「一、」序号
SUBHEAD_FONT = "FZLTZH"
ACCENT = 0x525F9D
NOT_SUBHEAD = {"目录", "附录", "元素周期表", "后记", "封面"}
UNIT_RE = re.compile(r"^第([一二三四五六七八九十]{1,3})单元")
KE_TI_RE = re.compile(r"^课题\s*(\d{1,2})")
SHIYAN_RE = re.compile(r"^实验活动\s*(\d{1,2})")
XIANGMU_RE = re.compile(r"^跨学科实践活动\s*(\d{1,2})")
REVIEW_RE = re.compile(r"^(整理与提升|复习与提高)")


def typed_lines(doc, pno: int):
    """行级 (文本, 字号, 字体, 颜色)。行聚类会把左右栏并成一行，认小标题要回到 span 级。"""
    out = []
    for block in doc[pno].get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            txt = "".join(s["text"] for s in spans).strip()
            if "仅供个人学习使用" in txt:
                continue
            out.append({"text": txt, "size": max(s["size"] for s in spans),
                        "font": max((s["font"] for s in spans), key=len),
                        "color": spans[0]["color"], "x": spans[0]["bbox"][0]})
    return out


def parse_toc(doc):
    """返回 (单元列表, 前置条目, 后置条目, 目录页, 顺序条目表)。

    TOC 一行是若干 span：「课题 | 1 | 物质的变化和性质 | 8」，单元名有时并成一格
    「第一单元  走进化学世界 | 7」。长条目折行（「跨学科实践活动 | 1 | 微型空气质量“检测站”」+「的组装与使用 | 54」），
    所以页码读不到时把这一段攒进 pending，等下一行带页码再接上。
    """
    pno = find_toc_page(doc)
    if pno is None:
        raise SystemExit("找不到目录页")

    entries, pending, last_page = [], "", 0
    for page_no in range(pno, min(pno + 4, doc.page_count)):
        got = []
        for row in cluster_rows(spans_of(doc[page_no]), tol=16):
            texts = [t for _, t, _, _ in row]
            if len(texts) < 2:
                continue
            j = len(texts) - 1
            while j > 0 and len(norm(texts[j])) <= 1 and not norm(texts[j]).isdigit():
                j -= 1
            if not re.fullmatch(r"\d{1,3}", norm(texts[j])):
                cand = norm("".join(texts[:j + 1]))
                cand = re.sub(r"[\s\u2000-\u200b]+", "", cand)
                if cand and "目录" not in cand and len(pending + cand) <= 40:
                    pending += cand
                else:
                    pending = ""
                continue
            name = re.sub(r"[\s\u2000-\u200b]+", "", norm(pending + "".join(texts[:j])))
            pending = ""
            if not name or len(name) > 40:
                continue
            got.append({"name": name, "page": int(norm(texts[j]))})
        kept = [g for g in got if g["page"] >= last_page]
        if page_no > pno and not kept:
            break
        if kept:
            last_page = kept[-1]["page"]
        entries += kept

    units, front, back = [], [], []
    cur = None
    for e in entries:
        name, page = e["name"], e["page"]
        m_u = UNIT_RE.match(name)
        if m_u:
            cur = {"no": CN.get(m_u.group(1)), "no_cn": "第%s单元" % m_u.group(1),
                   "name": name[len(m_u.group(0)):], "page": page,
                   "kind": "chapter", "sections": []}
            units.append(cur)
            e["kind"] = "unit"
            continue
        m_k = KE_TI_RE.match(name)
        m_s = SHIYAN_RE.match(name)
        m_p = XIANGMU_RE.match(name)
        if cur is not None and (m_k or m_s or m_p):
            if m_k:
                no, label, kind = int(m_k.group(1)), "课题%d" % int(m_k.group(1)), "section"
                title = name[m_k.end():]
            elif m_s:
                no, label, kind = int(m_s.group(1)), "实验活动%d" % int(m_s.group(1)), "experiment"
                title = name[m_s.end():]
            else:
                no, label, kind = int(m_p.group(1)), "跨学科实践活动%d" % int(m_p.group(1)), "project"
                title = name[m_p.end():]
            cur["sections"].append({"ch": cur["no"], "no": label, "src_no": no,
                                    "name": title, "page": page, "kind": kind})
            e["kind"] = kind
            continue
        if cur is not None and REVIEW_RE.match(name):
            e["kind"] = "review"
            continue
        if cur is None:
            front.append({"name": name, "page": page, "kind": "preface"})
            e["kind"] = "preface"
        else:
            back.append({"name": name, "page": page, "kind": "appendix"})
            e["kind"] = "appendix"

    # 节内的 sec 序号：按单元内出现顺序（课题1/2/3、实验活动5、跨学科实践6 混排也不会撞号）
    for u in units:
        for i, s in enumerate(u["sections"], 1):
            s["sec"] = i
    return units, front, back, pno, entries


def detect_offset(doc, units) -> int:
    """印刷页 = pdf 索引 - offset。化学页脚是单元名，只能靠「单元扉页」定位。

    扉页上有 21pt 的「第X单元」和 24pt 的单元名，取两者的同页页码投票；票数相同取最小偏移。
    """
    votes: collections.Counter = collections.Counter()
    for u in units:
        want = re.sub(r"\s+", "", u["name"])
        for p in range(2, min(doc.page_count, 40)):
            got_unit, got_name = False, False
            for ln in typed_lines(doc, p):
                t = re.sub(r"\s+", "", ln["text"])
                if ln["size"] >= 20 and UNIT_RE.match(t) and t.startswith(u["no_cn"]):
                    got_unit = True
                if ln["size"] >= 22 and t == want:
                    got_name = True
            if got_unit and got_name:
                votes[p - u["page"]] += 1
                break
    return votes.most_common(1)[0][0] if votes else 4


def body_size_of(doc, start: int, end: int) -> float:
    c = collections.Counter()
    for p in range(start, end + 1):
        for ln in typed_lines(doc, p):
            c[round(ln["size"], 1)] += len(ln["text"])
    return c.most_common(1)[0][0] if c else 12.0


NUM_PREFIX = re.compile(r"^[一二三四五六七八九十]{1,2}\s*[、．.]\s*")


def is_subhead(ln: dict, body: float) -> bool:
    """小标题 = 方正兰亭中黑 + 紫蓝 + 中文序号开头 + 与正文同字号档。"""
    txt = ln["text"]
    if ln["color"] != ACCENT:
        return False
    if not ln["font"].upper().startswith(SUBHEAD_FONT):
        return False
    if not (body - 1.5 <= ln["size"] <= body + 2.5):
        return False
    if not NUM_PREFIX.match(txt):
        return False
    if not (3 <= len(txt) <= 26):
        return False
    if re.search(r"[。？！；…]$", txt):
        return False
    key = norm(txt).strip("：:")
    return key not in NOT_SUBHEAD and key not in BLOCKS


def scan_entry(doc, pdf_start: int, pdf_end: int, title: str) -> dict:
    subheads, practices, blocks = [], [], collections.Counter()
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
            if is_subhead(ln, body):
                name = NUM_PREFIX.sub("", ln["text"]).strip()
                # 这里**不**按「等于节名就丢」过滤：化学的课题名经常就是第一个小标题
                # （课题「元素」下面是「一、元素」，课题「溶解度」下面是「二、溶解度」），
                # 丢了会把整个课题只剩兜底一条。物理那种「节名重复排一遍」不带序号，本来就进不来。
                if name and (not subheads or subheads[-1]["name"] != name):
                    subheads.append({"name": name, "page": p})
    return {"subheads": subheads, "practices": practices, "blocks": dict(blocks),
            "chars": chars, "body_size": body}


def main(book_id: str) -> None:
    meta = read_manifest(book_id)
    doc = pymupdf.open(ROOT / meta["rel_path"])
    units, front, back, toc_page, entries = parse_toc(doc)
    offset = detect_offset(doc, units)
    pages_all = doc.page_count

    out_dir = DERIVED / book_id
    (out_dir / "sections").mkdir(parents=True, exist_ok=True)

    # 所有目录条目按顺序摊平：任一节的结束页 = 下一个条目（课题 / 实验活动 / 整理与提升 / 下一单元…）
    order = [e for e in entries if e["kind"] in ("unit", "section", "experiment", "project",
                                                 "review", "appendix")]
    stats = {"chapters": len(units), "sections": 0, "subheads": 0, "practices": 0,
             "chars": 0, "no_subhead_sections": [], "offset_mismatch": []}

    for u in units:
        for s in u["sections"]:
            idx = next(i for i, e in enumerate(order)
                       if e["kind"] in ("section", "experiment", "project")
                       and e["page"] == s["page"] and e["name"].endswith(s["name"]))
            nxt = order[idx + 1]["page"] if idx + 1 < len(order) else None
            pdf_start = min(s["page"] + offset, pages_all - 1)
            pdf_end = (min(nxt + offset, pages_all - 1) - 1) if nxt else pages_all - 1
            if pdf_end < pdf_start:
                pdf_end = pdf_start
            # 扉页核对：首页应有本节的标号（「课题1」「实验活动3」）或节名。
            # 三种节的标号字号不一样（课题 18pt、实验活动 12pt、跨学科实践 12pt+14pt 标题），只按文本比。
            head_ok = False
            for ln in typed_lines(doc, pdf_start):
                t = re.sub(r"\s+", "", ln["text"])
                if t == re.sub(r"\s+", "", s["no"]) or t == re.sub(r"\s+", "", s["name"]):
                    head_ok = True
                    break
            if not head_ok:
                stats["offset_mismatch"].append("%s p%d" % (s["no"], s["page"]))

            sc = scan_entry(doc, pdf_start, pdf_end, s["name"])
            if not sc["subheads"]:
                sc["subheads"] = [{"name": s["name"], "page": s["page"] + offset, "from": "title"}]
            sc["subheads"].sort(key=lambda h: h["page"])
            sid = "%s-c%02d-s%d" % (book_id, s["ch"], s["sec"])
            s.update({"sid": sid, "pdf_start": pdf_start, "pdf_end": pdf_end,
                      "printed_end": pdf_end - offset, "subheads": sc["subheads"],
                      "practices": sc["practices"], "examples": [], "blocks": sc["blocks"],
                      "stats": {"subheads": len(sc["subheads"]), "practices": len(sc["practices"]),
                                "pages": pdf_end - pdf_start + 1, "chars": sc["chars"]}})
            text = "\n".join("\n".join(join_row(r).strip() for r in cluster_rows(spans_of(doc[p]), tol=16))
                             for p in range(pdf_start, pdf_end + 1))
            json.dump({"sid": sid, "chapter": u["no_cn"] + " " + u["name"], "name": s["name"],
                       "label": s["no"], "kind": s["kind"],
                       "printed_start": s["page"], "printed_end": s["printed_end"],
                       "subheads": sc["subheads"], "blocks": sc["blocks"], "text": text},
                      open(out_dir / "sections" / (sid + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            stats["sections"] += 1
            stats["subheads"] += len(sc["subheads"])
            stats["practices"] += len(sc["practices"])
            stats["chars"] += sc["chars"]

    json.dump({"book_id": book_id, "title": meta["title"], "edition": meta.get("edition", ""),
               "toc_page": toc_page, "offset": offset, "front": front, "back": back,
               "chapters": units, "stats": stats},
              open(out_dir / "outline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    emit_primary_schema(book_id, meta, units, offset, doc, out_dir)

    print("%s 目录 p%d 偏移+%d · 单元 %d · 节 %d · 小标题 %d · 练习板块 %d · 正文 %d 字"
          % (book_id, toc_page, offset, stats["chapters"], stats["sections"],
             stats["subheads"], stats["practices"], stats["chars"]))
    if stats["no_subhead_sections"]:
        print("  无小标题的节（需人看）：", ", ".join(stats["no_subhead_sections"]))
    if stats["offset_mismatch"]:
        print("  !! 扉页核对失败（偏移可能错）：", ", ".join(stats["offset_mismatch"]))


def emit_primary_schema(book_id, meta, units, offset, doc, out_dir: Path):
    """摊成 units.json / units/<uid>.json / meta.json，键名与数学、物理同构（unit = 单元）。"""
    out = []
    for i, u in enumerate(units, 1):
        uid = "%s-u%d" % (book_id, i)
        subheads, practices = [], []
        for s in u["sections"]:
            for p in s.get("practices", []):
                practices.append({"label": p["label"], "block": "practice",
                                  "page": p["page"] - offset, "pdf_page": p["page"],
                                  "text": p["text"], "section": s["sid"]})
            for h in s["subheads"]:
                rec = {"name": h["name"], "page": h["page"] - offset, "pdf_page": h["page"],
                       "section": s["sid"], "sec": s["sec"], "sec_label": s["no"],
                       "sec_kind": s["kind"]}
                if h.get("from"):
                    rec["from"] = h["from"]
                subheads.append(rec)
        printed_end = max((s["printed_end"] for s in u["sections"]), default=u["page"])
        detail = {
            "unit_id": uid, "book_id": book_id, "index": i, "no_cn": u["no_cn"],
            "no": u["no"], "kind": "chapter", "name": u["name"],
            "pages": {"printed_start": u["page"], "printed_end": printed_end,
                      "pdf_start": min(s["pdf_start"] for s in u["sections"]),
                      "pdf_end": max(s["pdf_end"] for s in u["sections"])},
            "examples": [], "practices": practices, "subheads": subheads,
            "sections": [{"no": s["no"], "title": s["name"], "page": s["page"],
                          "sid": s["sid"], "sec": s["sec"], "kind": s["kind"]}
                         for s in u["sections"]],
            "appendix": [],
            "stats": {"examples": 0, "practices": len(practices),
                      "subheads": len(subheads), "sections": len(u["sections"]),
                      "chars": sum(s["stats"]["chars"] for s in u["sections"]),
                      "pages": printed_end - u["page"] + 1},
        }
        (out_dir / "units").mkdir(parents=True, exist_ok=True)
        json.dump(detail, open(out_dir / "units" / (uid + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        out.append({"no_cn": u["no_cn"], "no": u["no"], "name": u["name"], "page": u["page"],
                    "pdf_page": detail["pages"]["pdf_start"], "kind": "chapter",
                    "pdf_end": detail["pages"]["pdf_end"], "printed_end": printed_end,
                    "unit_id": uid, "index": i, "stats": detail["stats"]})

    json.dump({"book_id": book_id, "units": out},
              open(out_dir / "units.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    g = meta.get("grade")
    try:
        g = int(g)
    except (TypeError, ValueError):
        pass
    json.dump({"canonical_id": book_id, "subject": "chem", "grade": g,
               "semester": meta.get("semester"), "title": meta["title"],
               "edition": meta.get("edition", ""), "source_pdf": meta["rel_path"],
               "page_count": doc.page_count, "page_offset": offset,
               "extractor": "extract_chem_junior.py"},
              open(out_dir / "meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    for arg in sys.argv[1:] or ["chem-g9a"]:
        main(arg)
