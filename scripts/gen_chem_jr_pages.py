# -*- coding: utf-8 -*-
"""初中化学：整页还原模式（一节 = 连续若干张教材原页整页图）。

口径与初中数学（`gen_jr_pages.py`）同一套：正文区裁掉页眉/页脚/水印，整页成图，
一页一个 `fig`，图注写「教材第 N 页」；不重排正文——化学式、方程式、实验装置图原样保留。

与数学不同的三处（标定结果，2026-12-28，D-675）：
  · 节号：教材是「单元 → 课题」，课题走 `X.N`；「实验活动」「跨学科实践活动」不占节号，
    按 `X.r` / `X.r2` 收在所属单元末尾（与初中数学综合与实践同口径）。
  · 单元扉页（单元第一页，整幅蓝底设计页）并进本单元第一节，所以第一节的页码范围从
    单元扉页起算（与数学 1.1 收章扉页一致）。
  · 裁切窗 `BOX=(0, 36, 521.6, 673)`：本册页眉是手写体「人民教育出版社」（y≈4–25）、
    页脚「页码 + 单元名」在 y≈679–691、y≈715–733 是「仅供个人学习使用」水印，
    所以正文取 36–673，左右不裁（彩页/实验照片会出血到页边，裁左右会切图）。
    2.4 倍渲染 + WebP q82（实测 ≈100KB/页，照片页 150KB 上下）。
  · 印刷页 → PDF 页偏移 `off=7`（七册实测众数一致：页脚页码 = PDF 页 − 7）。

节边界不手写：一节起点取 `knowledge_index.json` 的 `points[type=section].page`，
终点取下一节起点 − 1，本单元末节收到 `units.json` 的 `printed_end`。
所以接一册只要在 `BOOKS` 里加一条（cn / pdf / off），PLAN 自动出。

用法：python scripts/gen_chem_jr_pages.py chem-g9a [chem-g9b ...]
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
RAW = ROOT / "raw_material" / "junior-high-school" / "chemistry"
DER = ROOT / "data" / "derived" / "chem"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "jr" / "chem"

BOX = (0, 36, 521.6, 673)
ZOOM = 2.4
QUALITY = 82

BOOKS = {
    "chem-g9a": {"cn": "九年级上册", "pdf": "人教版_义务教育教科书·化学_九年级上册.pdf", "off": 7},
    "chem-g9b": {"cn": "九年级下册", "pdf": "人教版_义务教育教科书·化学_九年级下册.pdf", "off": 7},
}

# 书末附录（仪器表 183–184 / 相对原子质量表 185 / 名词索引 186）本轮**不入节页**：
# 桥与闸门只认 knowledge_index 里的单元，附录要成组得先在 units.json / knowledge_index 里
# 添一个 appendix 单元（否则 gen_section_links 报 unmatched、闸门直接红）。
# 留到化学九下收官时连「后记/致谢」一起补，口径写进 D-679。真要做时在这里填
# {book: [(标题, 起页, 止页), …]} 即可，下面的 emit() 已经支持。
APPENDIX: dict[str, list[tuple[str, int, int]]] = {}

# 栏目名：课题走节号 X.N，其余（实验活动 / 跨学科实践活动）走 X.r / X.r2
SEC_RE = re.compile(r"^课题\s*(\d+)\s*")
ACT_RE = re.compile(r"^(实验活动|跨学科实践活动)\s*(\d+)\s*")
PAGE_NO_RE = re.compile(r"^\s*(\d{1,3})\b")
UNIT_CN_RE = re.compile(r"^第([一二三四五六七八九十百]+)单元")

_CN = {c: i for i, c in enumerate("一二三四五六七八九", 1)}


def unit_no(uu: dict) -> int:
    """教材单元号：取 `第X单元` 的中文数字（化学九下从第八单元起，index 却是 1）。

    节号首段必须跟教材单元号走（与初中数学同口径），否则九下的 8.1 会写成 1.1、
    与九上的 1.1 撞号。取不到中文号才退回 units.json 的 index。
    """
    m = UNIT_CN_RE.match((uu.get("no_cn") or "").strip())
    if not m:
        return uu["index"]
    s = m.group(1)
    if s == "十":
        return 10
    if "十" in s:
        tens, _, ones = s.partition("十")
        return (_CN.get(tens, 1) if tens else 1) * 10 + _CN.get(ones, 0)
    return _CN.get(s, uu["index"])


def page_image(page, img_dir: Path, name: str):
    pix = page.get_pixmap(clip=fitz.Rect(*BOX), matrix=fitz.Matrix(ZOOM, ZOOM))
    f = img_dir / name
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.save(f, "WEBP", quality=QUALITY, method=6)


def plan_of(book: str) -> list[dict]:
    """从派生数据推本册的节表：单元 → [节(no/title/page_start/page_end)]。"""
    ki = json.loads((DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    uj = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))
    by_uid = {u["unit_id"]: u for u in uj["units"]}
    order = [by_uid[ku["unit_id"]] for ku in ki["units"]]
    order.sort(key=lambda u: u["page"])
    out = []
    for ku in ki["units"]:
        uu = by_uid[ku["unit_id"]]
        nxt = next((u for u in order if u["page"] > uu["page"]), None)
        # 单元末「复习与提高」这几页不在任何课题里，按初中数学口径并进本单元末节：
        # 末节终点放到下一单元扉页前一页（末单元用 printed_end）
        unit_end = (nxt["page"] - 1) if nxt else uu["printed_end"]
        secs = [p for p in ku["points"] if p.get("type") == "section"]
        secs.sort(key=lambda p: (p["page"], p.get("sec", 0)))
        uni = unit_no(uu)
        rows, n_k = [], 0
        for i, s in enumerate(secs):
            start = s["page"] if i else uu["page"]           # 第一节从单元扉页起算
            end = secs[i + 1]["page"] - 1 if i + 1 < len(secs) else max(unit_end, uu["printed_end"])
            label = s["label"].strip()
            m = SEC_RE.match(label)
            if m:
                n_k += 1
                no = f"{uni}.{n_k}"
                title = SEC_RE.sub("", label).strip()
            else:
                a = sum(1 for r in rows if r["act"])
                no = f"{uni}.r" if a == 0 else f"{uni}.r{a + 1}"
                title = label
            rows.append({"no": no, "title": title, "act": not m, "a": start, "b": end})
        out.append({"unit": uu, "sections": rows})
    return out


def sync_unit_end(book: str) -> list[str]:
    """把「复习与提高」那几页并进单元末节后，单元页码范围要跟着改，否则
    check_section_links 第 4 条会报「节页码超出单元范围」。
    改的是 units.json 与 knowledge_index.json 的 printed_end（数据层，事实性修正），
    以后跑 build_chem_knowledge 重建索引也一致。
    """
    grps = plan_of(book)
    ended = {}
    for grp in grps:
        uu = grp["unit"]
        last = max(s["b"] for s in grp["sections"])
        if last > (uu.get("printed_end") or 0):
            ended[uu["unit_id"]] = last
    if not ended:
        return []
    uj_path = DER / book / "units.json"
    ki_path = DER / book / "knowledge_index.json"
    uj = json.loads(uj_path.read_text(encoding="utf-8"))
    for u in uj["units"]:
        if u["unit_id"] in ended:
            u["printed_end"] = ended[u["unit_id"]]
    uj_path.write_text(json.dumps(uj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ki = json.loads(ki_path.read_text(encoding="utf-8"))
    for u in ki["units"]:
        if u["unit_id"] in ended:
            u["pages"]["printed_end"] = ended[u["unit_id"]]
    # 缩进跟两个上游生成器对齐（units.json 是 1 空格、knowledge_index.json 是 2 空格），
    # 不然一次回写就把整份派生数据重新缩进，diff 变成几千行噪音。
    ki_path.write_text(json.dumps(ki, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return [f"{k} → p{ended[k]}" for k in ended]


def build_book(book: str):
    conf = BOOKS[book]
    cn, off = conf["cn"], conf["off"]
    synced = sync_unit_end(book)
    if synced:
        print(f"{book}: 单元末页下延（复习与提高并进末节）{'，'.join(synced)}")
    doc = fitz.open(RAW / conf["pdf"])
    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.webp"):
        f.unlink()

    sections, toc, warn = [], [], []
    covered = set()

    def emit(no, title, chapter, a, b, unit_name):
        blocks = []
        for i, printed in enumerate(range(a, b + 1), 1):
            idx = printed + off - 1
            if idx < 0 or idx >= doc.page_count:
                warn.append(f"{no} 印刷页 {printed} 越界（PDF {doc.page_count} 页）")
                break
            page = doc[idx]
            covered.add(printed)
            fn = f"{book}-{no.replace('.', '-')}-{i}.webp"
            page_image(page, img_dir, fn)
            blocks.append({"kind": "fig", "src": f"img/{book}/{fn}", "w": 100,
                           "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
        sections.append({
            "no": no, "title": title, "chapter": chapter,
            "meta": f"{cn} · {unit_name} · 教材 第 {a}–{b} 页",
            "footer": f"{chapter}（教材第 {a}–{b} 页）",
            "blocks": blocks,
        })
        return {"no": no, "title": title, "href": f"{book}-{no.replace('.', '-')}.html"}

    max_unit = 0
    for grp in plan_of(book):
        uu = grp["unit"]
        max_unit = max(max_unit, unit_no(uu))
        chapter = f"{uu['no_cn']} {uu['name']}"
        rows = [emit(it["no"], it["title"], chapter, it["a"], it["b"], uu["name"])
                for it in grp["sections"]]
        toc.append({"ch": chapter, "em": f"{len(rows)} 节", "items": rows})

    # 附录（仪器表 / 相对原子质量表 / 名词索引）：正文反复引用，按语文「附录 9.x」口径单独成组
    app = APPENDIX.get(book) or []
    if app:
        rows = [emit(f"{max_unit + 1}.{k}", t, "附录", a, b, "书末附录")
                for k, (t, a, b) in enumerate(app, 1)]
        toc.append({"ch": "附录", "em": f"{len(rows)} 节", "items": rows})

    # 覆盖自检：单元扉页到附录末之间的印刷页不该有整页漏掉（漏了就报，别静默丢内容）
    all_pages = sorted(covered)
    if all_pages:
        missing = [p for p in range(min(all_pages), max(all_pages) + 1) if p not in covered]
        if missing:
            warn.append(f"未覆盖印刷页 {missing[:12]}（共 {len(missing)} 页）")

    out = {
        "book_id": book,
        "subject_stage": "chem.jhs",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "初中化学",
        "book_label": f"人教版 · {cn}",
        "out_dir": f"output/web/jr/chem/{book}",
        "footer": f"内容取自人教版化学{cn}，按教材原页整页还原（化学式、方程式、实验装置图与原页一致）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "ext_css": True,
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    n_pages = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc)} 单元 / {len(sections)} 节 / {n_pages} 页图")
    for unit_toc in toc:
        for it in unit_toc["items"]:
            print(f"   {it['no']:<5} {it['title'][:28]:<30} {it['href']}")
    if warn:
        print("!! 待核对：")
        for w in warn:
            print("   ", w)


if __name__ == "__main__":
    for b in sys.argv[1:] or ["chem-g9a"]:
        build_book(b)
