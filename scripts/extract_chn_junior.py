# -*- coding: utf-8 -*-
"""初中语文（人教 2024 统编版，七上–九下 6 册）内容层抽取。

和小学语文（`extract_chinese.py`）不是一件事：初中没有统一的生字表、没有拼音注音，
一册的结构是「单元 → 阅读（教读 / 自读*）→ 阅读综合实践 → 写作 → 专题学习活动 /
整本书阅读 / 课外古诗词诵读」，另有「活动·探究」单元（任务一/二/三，任务里再分课文）。
所以这里只抽**结构**：单元、单元扉页引导语、每单元的篇目与活动、印刷页码、是否自读。

三处版面事实
1. **目录是「标题行 + 页码行」竖排**，不是点引导线：`1\\t 春/ 朱自清` 下一行才是页码 `2`。
2. **单元名与单元页码在目录里是两处**：单元名排在整版顶部，页码是前面那条之后的「孤儿数字」。
   不猜目录，改为**正文定位**：同页有「第X单元」+「阅　读」/「活动·探究」的那页是单元扉页，
   扉页的印刷页 − 1 才是单元起始页（引导语那一页），`offset = pdf索引 − 印刷页`。
3. **引导语页没有标题**，整页散文，抽出来当「这一单元要做什么」。

输出（与小学语文同一个父目录，格式不同：小学是 knowledge_index.json，这里只有 outline）
- data/derived/chn/<book>/outline.json   单元 + 条目 + 引导语
- data/derived/chn/<book>/meta.json

用法
    python scripts/extract_chn_junior.py            # 6 册
    python scripts/extract_chn_junior.py chn-g7a
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "raw_material" / "junior-high-school" / "chinese"
OUT = ROOT / "data" / "derived" / "chn"

BOOKS = {
    "chn-g7a": ("七年级上册", 7, "a"),
    "chn-g7b": ("七年级下册", 7, "b"),
    "chn-g8a": ("八年级上册", 8, "a"),
    "chn-g8b": ("八年级下册", 8, "b"),
    "chn-g9a": ("九年级上册", 9, "a"),
    "chn-g9b": ("九年级下册", 9, "b"),
}

UNIT_RE = re.compile(r"^第([一二三四五六七八九十]{1,2})单元$")
KE_RE = re.compile(r"^(\d{1,2})\s*([*＊])?\s+(.+)$")
PAGE_RE = re.compile(r"^\d{1,3}$")
LABELS = ("阅读", "阅读综合实践", "写作", "专题学习活动", "整本书阅读", "课外古诗词诵读",
          "活动·探究", "任务一", "任务二", "任务三", "名著导读", "综合性学习", "口语交际")
READ_LABELS = ("阅读",)
LABELS_BY_LEN = tuple(sorted(LABELS, key=len, reverse=True))
STRICT_LABELS = ("阅读", "写作")      # 只认整行相等：「阅读与思考」不是「阅读」分区
FOOTER = "仅供个人学习使用"

# 源文件已知缺陷：九上 PDF 第六单元的页面是九下第六单元（曹刿论战…）的内容，串页了。
# 这一单元先留空并写明原因，等换到正确 PDF 再补。
SRC_DROP = {"chn-g9a": ("第六单元",)}
SRC_NOTES = {"chn-g9a": {"第六单元":
                        "源 PDF 这一单元的页面实为九年级下册《曹刿论战》等文言篇目（与九下第六单元重复），"
                        "疑文件串页。九上第六单元本应是《智取生辰纲》《范进中举》等小说单元，"
                        "本册文件里整段缺失，故这里先留空，换源后再补。"}}


def flat(s: str) -> str:
    return re.sub(r"[\s\u2000-\u200b\u3000]+", "", s)


def tokens(page) -> list[str]:
    out = []
    for line in page.get_text().splitlines():
        # 有的册（九上）每行末尾带 U+0008 退格符，会毁掉 UNIT_RE / 前缀判断
        raw = re.sub(r"[\x00-\x08\x0b-\x1f]", "", line).strip()
        if not raw or FOOTER in raw:
            continue
        # 有的行把页码用 tab 粘在标题末尾：`…/ 夏浩然　 樊云芳\t10`
        m = re.match(r"^(.*?)\t(\d{1,3})$", raw)
        if m:
            head = m.group(1).strip().replace("\t", " ")
            if head:
                out.append(head)
            out.append(m.group(2))
            continue
        out.append(raw.replace("\t", " "))
    return out


def parse_toc(doc) -> tuple[list[dict], int]:
    """目录 token 流 → 条目列表（课 / 活动），以及目录占了几页。"""
    entries: list[dict] = []
    pending_label: str | None = None
    pending: list[str] = []
    last_read = False          # 上一个分区是不是「阅读」——课文只在阅读区里按课号认
    cur: dict | None = None    # 最近一条，用来挂「课内小篇目」

    toc_pages = 0
    for pno in range(0, min(10, doc.page_count)):
        tks = tokens(doc[pno])
        if not any(flat(t) == "目录" for t in tks):
            if toc_pages:
                break
            continue
        toc_pages += 1
        for s in tks:
            f = flat(s)
            if not f or f == "目录" or re.fullmatch(r"[IVX]{1,4}", f):
                continue
            if UNIT_RE.match(f) or f.startswith("注："):
                continue

            lab = next((x for x in LABELS_BY_LEN
                        if f == x or (f.startswith(x) and x not in STRICT_LABELS)), None)
            if lab:
                rest = f[len(lab):].strip()
                pending_label, pending = lab, ([rest] if rest else [])
                # 「任务一/二/三」和「活动·探究」里也会排课文，视同阅读区
                last_read = lab in READ_LABELS or lab.startswith("任务") or lab == "活动·探究"
                if lab != "阅读":
                    cur = None
                continue

            if PAGE_RE.match(f):
                page = int(f)
                if pending_label in READ_LABELS and not pending:
                    pending_label = None          # 「阅读」后面直接是课文，没有独立标题
                elif pending_label:
                    # 有些分区没有独立标题（阅读综合实践 / 课外古诗词诵读），标题行就是标签本身
                    e = {"kind": pending_label, "name": " ".join(pending).strip(), "page": page}
                    entries.append(e)
                    cur = e
                    pending_label, pending = None, []
                elif cur is not None and "page" not in cur:
                    cur["page"] = page
                continue

            m = KE_RE.match(s.strip())
            in_task = (pending_label or "").startswith("任务") or pending_label == "活动·探究" \
                or (pending_label is None and cur is not None
                    and (str(cur.get("kind", "")).startswith("任务")
                         or cur.get("kind") == "活动·探究"))
            if m and (last_read or in_task):
                no, star, rest = int(m.group(1)), m.group(2), m.group(3).strip()
                title, _, author = rest.partition("/")
                cur = {"kind": "ke", "no": no, "title": title.strip(),
                       "author": author.strip(), "self_read": bool(star), "subs": []}
                entries.append(cur)
                pending_label, pending = None, []
                continue

            if pending_label:
                pending.append(s.strip())
            elif cur is not None:
                raw = s.strip()
                # 第二作者常另起一行、且排在页码之前：并进作者，不当小篇目
                if (cur.get("kind") == "ke" and cur.get("author") and "page" not in cur
                        and not cur.get("subs") and "/" not in raw):
                    cur["author"] = (cur["author"] + "　" + raw).strip()
                    continue
                t, _, a = raw.partition("/")
                cur.setdefault("subs", []).append({"title": t.strip(), "author": a.strip()})
    return dedupe_lessons(entries), toc_pages


def dedupe_lessons(entries: list[dict]) -> list[dict]:
    """同一课号只留一条。

    部分册（如七下）的 PDF 文本层叠了两版目录：先一条 `1\\t 邓稼先/ 杨振宁`（页=单元起始），
    再一条 `阅读 / 1　邓稼先/ 杨振宁`（页=正文真页）。正文页与后一条一致，故同一课号**后者为准**，
    位置沿用第一次出现的位置，保证顺序不乱。
    """
    slot: dict[int, int] = {}
    out: list[dict] = []
    for e in entries:
        if e["kind"] == "ke":
            no = e["no"]
            if no in slot:
                out[slot[no]] = e
                continue
            slot[no] = len(out)
        out.append(e)
    for e in out:
        subs = [x for x in e.get("subs", []) if not UNIT_RE.match(x["title"])]
        # 目录里标题换行后被当成小篇目：`——一句爱的赞颂` 这类副题并回正题
        keep = []
        for x in subs:
            if not x["author"] and x["title"].startswith("——"):
                e["title"] = e["title"] + " " + x["title"]
            else:
                keep.append(x)
        if "subs" in e:
            e["subs"] = keep
    return out


def unit_pages(doc) -> list[tuple[str, int, int]]:
    """正文里找单元扉页：同页有「第X单元」+「阅　读」/「活动·探究」，右上/左上数字即印刷页。"""
    found = []
    for i, page in enumerate(doc):
        tks = tokens(page)
        if len(tks) < 2:
            continue
        name = next((flat(t) for t in tks if UNIT_RE.match(flat(t))), None)
        if not name:
            continue
        joined = "".join(flat(t) for t in tks)
        is_reader = flat(tks[1]) == "阅读" if len(tks) > 1 else False
        if not (is_reader or "活动·探究" in joined or re.search(r"任务[一二三]", joined)):
            continue
        printed = next((int(flat(t)) for t in tks[:3] if PAGE_RE.match(flat(t))), None)
        if printed:
            found.append((name, printed, i))
    seen, out = set(), []
    for name, printed, idx in found:
        if name in seen:
            continue
        seen.add(name)
        out.append((name, printed, idx))
    return out


def page_text(doc, idx: int) -> str:
    """取某一 pdf 页的正文（去掉页码 / 单元名 / 「阅读」这类页头），截 600 字。"""
    if not (0 <= idx < doc.page_count):
        return ""
    body = []
    for t in tokens(doc[idx]):
        f = flat(t)
        if PAGE_RE.match(f) or UNIT_RE.match(f) or f in ("阅读", "活动·探究"):
            continue
        if len(f) < 4:
            continue
        body.append(f)
    text = "".join(body)
    # 「活动·探究」单元的引导语页会把单元名和「活动·探究」排在第一行
    text = re.sub(r"^第[一二三四五六七八九十]{1,2}单元", "", text)
    text = re.sub(r"^活动·探究", "", text)
    return text[:600]


def intro_of(doc, idx: int) -> str:
    """单元扉页前一页：去掉页码/单元名/「阅读」后的整页散文，就是引导语。"""
    best = ""
    for p in (idx - 1, idx - 2):
        if p < 0:
            continue
        body = []
        for t in tokens(doc[p]):
            f = flat(t)
            if PAGE_RE.match(f) or UNIT_RE.match(f) or f in ("阅读", "活动·探究"):
                continue
            if len(f) < 4:
                continue
            body.append(f)
        text = "".join(body)
        if len(text) > len(best):
            best = text
    return best[:600]


def main(targets: list[str]) -> None:
    for bid in targets:
        name, grade, sem = BOOKS[bid]
        pdf = next(iter(sorted(PDF_DIR.glob(f"*语文_{name}.pdf"))))
        doc = pymupdf.open(pdf)
        entries, toc_pages = parse_toc(doc)
        raw = unit_pages(doc)
        if not raw:
            print(f"{bid}: 没找到单元扉页，跳过")
            continue
        offset = raw[0][2] + 1 - raw[0][1]

        units = []
        for i, (uname, printed, idx) in enumerate(raw):
            start = printed - 1                     # 扉页前一页是单元起始（引导语）
            end = raw[i + 1][1] - 2 if i + 1 < len(raw) else 10 ** 6
            # 引导语就是「单元起始页」那一页（按印刷页定位，别靠「扉页前一页」猜：
            # 每个阅读页的页头都印着「第X单元 阅读」，扉页检测落在第一课那页，前两页不一定是引导语）
            intro = page_text(doc, start + offset - 1) or intro_of(doc, idx)
            units.append({"name": uname, "no": uname[1:-2], "page": start,
                          "printed_end": None if i + 1 == len(raw) else end,
                          "intro": intro, "items": []})

        for e in entries:
            page = e.get("page")
            if not page:
                continue
            host = next((u for u in units
                         if u["page"] <= page <= (u["printed_end"] or 10 ** 6)), None)
            if host is None:
                continue
            # 「活动·探究」那一页就是单元扉页，不是单元里的独立条目
            if e["kind"] == "活动·探究" and page == host["page"]:
                continue
            host["items"].append(e)

        for u in units:
            u["items"].sort(key=lambda x: x.get("page") or 0)
            u["stats"] = {
                "items": len(u["items"]),
                "lessons": sum(1 for x in u["items"] if x["kind"] == "ke"),
                "self_read": sum(1 for x in u["items"] if x["kind"] == "ke" and x.get("self_read")),
                "tasks": sum(1 for x in u["items"] if x["kind"].startswith("任务")),
            }

        # 源文件串页的单元：宁可不摆，也不把别册的篇目挂进来
        for uname in SRC_DROP.get(bid, ()):
            for u in units:
                if u["name"] == uname:
                    u["items"] = []
                    u["intro"] = ""
                    u["stats"] = {"items": 0, "lessons": 0, "self_read": 0, "tasks": 0}
                    u["pending"] = True
                    u["note"] = SRC_NOTES[bid][uname]

        d = OUT / bid
        d.mkdir(parents=True, exist_ok=True)
        payload = {
            "book_id": bid, "title": f"义务教育教科书·语文 {name}",
            "grade": grade, "semester": sem, "page_count": doc.page_count,
            "page_offset": offset, "toc_pages": toc_pages, "units": units,
            "stats": {
                "units": len(units),
                "lessons": sum(u["stats"]["lessons"] for u in units),
                "self_read": sum(u["stats"]["self_read"] for u in units),
                "items": sum(u["stats"]["items"] for u in units),
            },
        }
        (d / "outline.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
        (d / "meta.json").write_text(json.dumps(
            {"book_id": bid, "title": payload["title"], "grade": grade, "semester": sem,
             "source_pdf": str(pdf.relative_to(ROOT)).replace("\\", "/"),
             "page_count": doc.page_count, "page_offset": offset,
             "extractor": "extract_chn_junior.py"},
            ensure_ascii=False, indent=1), encoding="utf-8")

        s = payload["stats"]
        print(f"{bid} {name}: 偏移+{offset} · 单元 {s['units']} · 课文 {s['lessons']}"
              f"（自读 {s['self_read']}）· 条目 {s['items']}")
        for u in units:
            print(f"   {u['name']} p{u['page']}"
                  + (f"–{u['printed_end']}" if u["printed_end"] else "")
                  + f"  课{u['stats']['lessons']} 任务{u['stats']['tasks']} 条目{u['stats']['items']}")
            for x in u["items"]:
                tag = "课" if x["kind"] == "ke" else x["kind"]
                nm = x.get("title") or x.get("name") or ""
                au = (" / " + x["author"]) if x.get("author") else ""
                star = "*" if x.get("self_read") else ""
                subs = "  ⊃" + "、".join(s2["title"] for s2 in x.get("subs") or []) if x.get("subs") else ""
                print(f"      {tag}{x.get('no', '')}{star} {nm}{au}  p{x.get('page')}{subs}")
        doc.close()


if __name__ == "__main__":
    main(sys.argv[1:] or list(BOOKS))
