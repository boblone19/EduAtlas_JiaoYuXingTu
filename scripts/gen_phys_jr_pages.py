# -*- coding: utf-8 -*-
"""初中物理：整页还原（一节 = 连续若干张教材原页整页图）。

与化学（`gen_chem_jr_pages.py`）同一套口径，差别只在物理的教材结构是「章 → 第N节」：

- 节号 `章.节`，章号**取教材章号**，不取 `units.json` 的 index：八下从第七章起、九全从第十三章起，
  而 units.json 的 index 每册都从 1 数，直接用会写成 1.1 与八上撞号。章号从章扉页文字
  「第X章 …」解析（八上/八下/九全三册逐页实测能取到），取不到才退回 index。
- 章末没有单独的「复习与提高」页，但 `units.json` 的 `printed_end` 比实际内容多一页
  （等于下一章扉页页号）——末节终点一律收到「下一章扉页 − 1」，末章收到 `pdf_end − off`。
- 章扉页（整幅 bleed 蓝底页）并进本章第一节（与化学单元扉页同口径）。
- 跨学科实践在物理里是正式编号节（如「第5节 跨学科实践：制作隔音房间模型」），照 `X.5` 出。

标定（2026-12-28 实测，三册同版面 521.575×737）：
页眉是手写体「人民教育出版社」占 y≈4–23；页脚「页码 + 物理 八年级上册」在 y≈680–692；
「仅供个人学习使用」水印在 y≈715–733。所以 `BOX=(0,36,521.575,673)`，上下让开、左右不裁
（章扉页和实验照片会 bleed 到页边，裁左右就是切图）。2.4 倍 + WebP q82。
印刷页 → PDF 页：八上 `off=7`、八下 `off=5`、九全 `off=7`（页脚页码实测）。

用法：python scripts/gen_phys_jr_pages.py phy-g8a [phy-g8b phy-g9c]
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
RAW = ROOT / "raw_material" / "junior-high-school" / "physics"
DER = ROOT / "data" / "derived" / "phy"
SEC_DIR = ROOT / "data" / "sections"
IMG_ROOT = ROOT / "output" / "web" / "jr" / "phy"

BOX = (0, 36, 521.575, 673)
ZOOM = 2.4
QUALITY = 82

BOOKS = {
    "phy-g8a": {"cn": "八年级上册", "pdf": "人教版_义务教育教科书·物理_八年级上册.pdf", "off": 7},
    "phy-g8b": {"cn": "八年级下册", "pdf": "人教版_义务教育教科书·物理_八年级下册.pdf", "off": 5},
    "phy-g9c": {"cn": "九年级全一册", "pdf": "人教版_义务教育教科书·物理_九年级全一册.pdf", "off": 7},
}

SEC_RE = re.compile(r"^第\s*\d+\s*节\s*")
CH_RE = re.compile(r"第([一二三四五六七八九十]+)章")
_CN = {c: i for i, c in enumerate("一二三四五六七八九", 1)}


def cn2int(s: str) -> int | None:
    if s == "十":
        return 10
    if "十" in s:
        tens, _, ones = s.partition("十")
        return (_CN.get(tens, 1) if tens else 1) * 10 + _CN.get(ones, 0)
    return _CN.get(s)


def int2cn(n: int) -> str:
    if n <= 10:
        return "十" if n == 10 else "一二三四五六七八九"[n - 1]
    if n < 20:
        return "十" + "一二三四五六七八九"[n - 11]
    tens, ones = divmod(n, 10)
    return "一二三四五六七八九"[tens - 1] + "十" + ("一二三四五六七八九"[ones - 1] if ones else "")


def chapter_no(page, fallback: int) -> int:
    """章扉页文字里取「第X章」；取不到退回 index。"""
    m = CH_RE.search(page.get_text("text")[:120].replace("\u2003", " "))
    if not m:
        return fallback
    v = cn2int(m.group(1))
    return v or fallback


ENTRY_RE = re.compile(r"^(第\s*\d+\s*节|第[一二三四五六七八九十]+\s*章)\s*(.*?)[\s…·.．]*(\d+)\s*$")
DOTS_RE = re.compile(r"[…·.．]{2,}")


def toc_map(doc):
    """从书前「目录」页取官方的章名/节标题。

    派生数据里的节标题是 OCR 拼出来的，复合标题会丢空格（「热量比热容」「电能电功」
    「磁现象磁场」「电磁铁电磁继电器」，第十六章也叫「电压电阻」），跟教材目录对不上；
    目录页是原文文本层，直接照抄最稳。目录条目会折行（「第5节 跨学科实践：制作隔音 /
    房间模型 …… 53」），所以按「攒到出现页码为止」合并。
    """
    start = None
    for i in range(min(14, doc.page_count)):
        t = doc[i].get_text("text")
        # 目录页的判据：满页引导点（……）。不能用「目录」二字——八下/九全的目录标题
        # 排在页脚，正文第一行就是「第七章 力……」，按首行找会漏。
        if t.count("…") >= 8 or t.replace("\u2003", " ").strip().startswith("目录"):
            start = i
            break
    chapters, sections = {}, {}
    if start is None:
        return chapters, sections
    buf, cur_ch = "", None

    def flush(text):
        m = ENTRY_RE.match(text)
        if not m:
            return
        head, title, _pg = m.groups()
        title = re.sub(r"\s+", " ", DOTS_RE.sub(" ", title)).strip()
        # 目录末条会连着「索引 …… 159」这类不带「第X节」的条目，攒进同一条时中段会
        # 留下上一个页码（「密度的应用 152索引」），统一把尾部「页码 + 尾巴」切掉
        title = re.sub(r"\s*\d{1,3}\s*\S*$", "", title).strip()
        if "章" in head:
            nonlocal cur_ch
            cur_ch = cn2int(re.sub(r"[^\u4e00-\u9fa5]", "", head)[:-1].replace("第", ""))
            if cur_ch:
                chapters[cur_ch] = title
        elif cur_ch:
            n = int(re.sub(r"[^\d]", "", head))
            sections[(cur_ch, n)] = title

    for i in range(start, min(start + 4, doc.page_count)):
        page_text = doc[i].get_text("text").replace("\u2003", " ")
        if page_text.count("…") < 4:     # 目录翻完之后紧跟正文，正文页不要读
            continue
        for line in page_text.splitlines():
            line = line.strip()
            if not line or line == "目录" or line.endswith("仅供个人学习使用，未经授权不得另做他用"):
                continue
            if re.match(r"^第\s*(\d+\s*节|[一二三四五六七八九十]+\s*章)", line):
                if buf:
                    flush(buf)      # 上一段没攒出页码，也先按它收一次
                buf = line
            elif buf:
                buf += line
                if ENTRY_RE.match(buf):
                    flush(buf)
                    buf = ""
        if buf:
            flush(buf)
            buf = ""
    return chapters, sections


def page_image(page, img_dir: Path, name: str):
    pix = page.get_pixmap(clip=fitz.Rect(*BOX), matrix=fitz.Matrix(ZOOM, ZOOM))
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    im.save(img_dir / name, "WEBP", quality=QUALITY, method=6)


BACK_MATTER_RE = re.compile(r"^(索引|后\s*记|附\s*录|编\s*后)")


def last_content_page(doc, off: int, printed: int) -> int:
    """本册正文最后一页（印刷页码）。

    `pdf_end` 与目录给的终止页都可能差一页（八上 u6 的 `pdf_end` 停在 157，但 158 还有
    第六章的章末习题；八下/九全的「复习与提高」也都排在 `pdf_end` 之外），所以从候选页
    往后走，直到撞上书末「索引 / 后记 / 附录」或版权页为止——章末习题与「复习与提高」
    属于正文，要进末节（与化学同口径）。
    """
    cur = max(printed, 0)
    while True:
        nxt = cur + 1
        idx = nxt + off - 1
        if idx >= doc.page_count:
            return cur
        head = doc[idx].get_text("text").replace("\u2003", " ").strip()[:60]
        if BACK_MATTER_RE.match(head) or "绿色印刷产品" in head:
            return cur
        cur = nxt


def plan_of(book: str, doc) -> list[dict]:
    conf = BOOKS[book]
    off = conf["off"]
    ki = json.loads((DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    uj = json.loads((DER / book / "units.json").read_text(encoding="utf-8"))
    by_uid = {u["unit_id"]: u for u in uj["units"]}
    order = [by_uid[ku["unit_id"]] for ku in ki["units"]]
    order.sort(key=lambda u: u["page"])
    out = []
    for ku in ki["units"]:
        uu = by_uid[ku["unit_id"]]
        nxt = next((u for u in order if u["page"] > uu["page"]), None)
        # 末节终点：下一章扉页前一页；末章要走到「索引/后记」前那一页（章末复习与习题算正文）
        unit_end = (nxt["page"] - 1) if nxt else last_content_page(doc, off, uu["pdf_end"] - off)
        secs = [p for p in ku["points"] if p.get("type") == "section"]
        secs.sort(key=lambda p: (p["page"], p.get("sec", 0)))
        ch = chapter_no(doc[uu["page"] + off - 1], uu["index"])
        rows = []
        for i, s in enumerate(secs):
            start = s["page"] if i else uu["page"]        # 第一节从章扉页起算
            end = secs[i + 1]["page"] - 1 if i + 1 < len(secs) else unit_end
            rows.append({"no": f"{ch}.{s['sec']}", "title": SEC_RE.sub("", s["label"].strip()),
                         "sec": s["sec"], "a": start, "b": end})
        out.append({"unit": uu, "ch": ch, "sections": rows})
    return out


def sync_unit_end(book: str) -> list[str]:
    """把 `printed_end` 改成本章真正的末一页。

    物理派生数据里 `printed_end` 记的是「下一章扉页」那一页（八上 u1 写 31，而 31 是
    第二章扉页，第一章内容到 30），单元页/册桥标题会多印一页；末章反过来又少一页
    （八下/九全的「复习与提高」排在 `pdf_end` 之外）。按节表最后一张图的实际页码双向校正，
    units.json 与 knowledge_index.json 两处一起改（事实性修正，以后重跑 build_phy_knowledge 也一致）。
    """
    doc = fitz.open(RAW / BOOKS[book]["pdf"])
    groups = plan_of(book, doc)
    doc.close()
    want = {}
    for g in groups:
        last = max(it["b"] for it in g["sections"])
        cur = g["unit"].get("printed_end")
        if cur != last:
            want[g["unit"]["unit_id"]] = last
    if not want:
        return []
    uj_path = DER / book / "units.json"
    ki_path = DER / book / "knowledge_index.json"
    uj = json.loads(uj_path.read_text(encoding="utf-8"))
    for u in uj["units"]:
        if u["unit_id"] in want:
            u["printed_end"] = want[u["unit_id"]]
    uj_path.write_text(json.dumps(uj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    ki = json.loads(ki_path.read_text(encoding="utf-8"))
    for u in ki["units"]:
        if u["unit_id"] in want:
            u["pages"]["printed_end"] = want[u["unit_id"]]
    ki_path.write_text(json.dumps(ki, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return [f"{k} → p{v}" for k, v in want.items()]


def build_book(book: str):
    conf = BOOKS[book]
    cn, off = conf["cn"], conf["off"]
    synced = sync_unit_end(book)
    if synced:
        print(f"{book}: 单元末页收回（printed_end 记的是下一章扉页）{'，'.join(synced)}")
    doc = fitz.open(RAW / conf["pdf"])
    chapters, official = toc_map(doc)
    if not official:
        print(f"{book}: !! 目录页没取到官方节标题，标题沿用派生数据（需人工核对）")
    img_dir = IMG_ROOT / book / "img" / book
    img_dir.mkdir(parents=True, exist_ok=True)
    for f in img_dir.glob("*.webp"):
        f.unlink()

    sections, toc, warn, covered = [], [], [], set()

    def emit(no, title, chapter, a, b, unit_name):
        blocks = []
        for i, printed in enumerate(range(a, b + 1), 1):
            idx = printed + off - 1
            if idx < 0 or idx >= doc.page_count:
                warn.append(f"{no} 印刷页 {printed} 越界（PDF {doc.page_count} 页）")
                break
            covered.add(printed)
            fn = f"{book}-{no.replace('.', '-')}-{i}.webp"
            page_image(doc[idx], img_dir, fn)
            blocks.append({"kind": "fig", "src": f"img/{book}/{fn}", "w": 100,
                           "alt": f"教材第 {printed} 页", "cap": f"教材第 {printed} 页"})
        sections.append({
            "no": no, "title": title, "chapter": chapter,
            "meta": f"{cn} · {unit_name} · 教材 第 {a}–{b} 页",
            "footer": f"{chapter}（教材第 {a}–{b} 页）",
            "blocks": blocks,
        })
        return {"no": no, "title": title, "href": f"{book}-{no.replace('.', '-')}.html"}

    for grp in plan_of(book, doc):
        uu = grp["unit"]
        # 章名/节标题以书前目录为准（派生数据里的复合标题丢了空格），取不到退回 units.json
        chapter = f"第{int2cn(grp['ch'])}章 {chapters.get(grp['ch']) or uu['name']}"
        rows = [emit(it["no"], official.get((grp["ch"], it["sec"]), it["title"]),
                     chapter, it["a"], it["b"], uu["name"])
                for it in grp["sections"]]
        toc.append({"ch": chapter, "em": f"{len(rows)} 节", "items": rows})

    all_pages = sorted(covered)
    if all_pages:
        missing = [p for p in range(min(all_pages), max(all_pages) + 1) if p not in covered]
        if missing:
            warn.append(f"未覆盖印刷页 {missing[:12]}（共 {len(missing)} 页）")

    out = {
        "book_id": book,
        "subject_stage": "phy.jhs",
        "patch": "prim_section.css",
        "home_href": "#",
        "home_label": "初中物理",
        "book_label": f"人教版 · {cn}",
        "out_dir": f"output/web/jr/phy/{book}",
        "footer": f"内容取自人教版物理{cn}，按教材原页整页还原（公式、实验装置、图表与原页一致）；"
                  f"本页由 scripts/section_page.py 依据 data/sections/{book}.json 渲染。",
        "ext_css": True,
        "toc": toc,
        "sections": sections,
    }
    SEC_DIR.mkdir(parents=True, exist_ok=True)
    (SEC_DIR / f"{book}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    n_pages = sum(len(s["blocks"]) for s in sections)
    print(f"{book}: {len(toc)} 章 / {len(sections)} 节 / {n_pages} 页图")
    for t in toc:
        for it in t["items"]:
            print(f"   {it['no']:<6} {it['title'][:26]:<28} {it['href']}")
    if warn:
        print("!! 待核对：")
        for w in warn:
            print("   ", w)


if __name__ == "__main__":
    for b in sys.argv[1:] or ["phy-g8a"]:
        build_book(b)
