# -*- coding: utf-8 -*-
"""高中数学（人教 A 版 5 册）的知识点层：从已建节页反推章/节清单，再挂手写单元目标。

为什么单独一支脚本：小学 / 初中走 `extract_math.py → data/derived/math/<book>/units.json →
build_math_knowledge.py`，那条链要吃抽出来的正文块；高中数学的正文块只抽过必修一第一章
（`data/derived/hs/math_a_g1a_ch1.json`），其余章节是节页里已经排好的 HTML。与其为 5 册
重跑一遍抽取，不如直接从节页的 `<h1 class="sec">` 与 `.sec-meta` 读「节号 / 节名 / 章名 /
教材页码」——这几个字段是建页时写死的，和教材目录一一对应，反推不会漂。

输入
- output/web/hs/math/math-a-<code>/*.html        节页（章名、节名、印刷页都在里面）
- data/knowledge/math-a-<code>/unit_goals.json    手写单元目标（按章编号 u1/u2/…，每条带 from 依据）

输出
- data/derived/math/math-a-<code>/knowledge_index.json   与 build_math_knowledge.py 同构，
  build_concepts.collect_math() 直接吃这一份。

用法
    python scripts/build_math_hs_knowledge.py            # 五册全跑
    python scripts/build_math_hs_knowledge.py math-a-g1a # 单册
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "output" / "web" / "hs" / "math"
DERIVED = ROOT / "data" / "derived" / "math"
KNOWLEDGE = ROOT / "data" / "knowledge"

# 册 → (年级, 学期, 册名)。年龄按「入学 6 周岁、每年级一岁」同一口径往外推：
# 高一 15–16、高二 16–17、高三 17–18。
BOOKS = {
    "math-a-g1a": (10, "a", "必修第一册"),
    "math-a-g1b": (10, "b", "必修第二册"),
    "math-a-g2a": (11, "a", "选择性必修第一册"),
    "math-a-g2b": (11, "b", "选择性必修第二册"),
    "math-a-g2c": (12, "a", "选择性必修第三册"),
}
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

H1 = re.compile(r'<h1 class="sec"><span class="num">([^<]+)</span>([^<]+)</h1>')
META = re.compile(r'<div class="sec-meta">(.*?)</div>', re.S)
PGS = re.compile(r"第\s*(\d+)\s*[–—-]\s*(\d+)\s*页")
SECNO = re.compile(r"^\s*(\d+(?:\.\d+)*[a-z]?)")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sec_key(no: str):
    """「1.1」→ (1,1)；「10.1.2」→ (10,1,2)；「9.2.1a」→ (9,2,1,'a')。"""
    out = []
    for part in no.split("."):
        m = re.match(r"(\d+)([a-z]?)", part.strip())
        if not m:
            return (999,)
        out.append(int(m.group(1)))
        if m.group(2):
            out.append(m.group(2))
    return tuple(out)


def scan_book(book: str):
    pages = sorted(PAGES.joinpath(book).glob("*.html"))
    secs, order = [], []
    for p in pages:
        name = p.stem                      # math-a-g1a-1-1
        if name.endswith("-sum"):
            continue
        h = read(p)
        m1, m2 = H1.search(h), META.search(h)
        if not (m1 and m2):
            raise SystemExit("节页缺 h1/sec-meta：%s" % p)
        no, title = m1.group(1).strip(), m1.group(2).strip()
        opt = "选学" if "选学" in m2.group(1) else ""
        meta = re.sub(r"<[^>]+>", " ", m2.group(1))
        meta = re.sub(r"\s+", " ", meta).strip()
        chap = meta.split("·")[1].strip() if "·" in meta else meta
        pg = PGS.search(meta)
        if not pg:
            raise SystemExit("节页缺印刷页：%s（%s）" % (p, meta))
        secs.append({
            "file": name, "no": no, "title": title, "chapter": chap, "opt": opt,
            "page_start": int(pg.group(1)), "page_end": int(pg.group(2)),
        })
        if chap not in order:
            order.append(chap)
    secs.sort(key=lambda s: sec_key(s["no"]))
    # 章序按节号（6.1 → 6）排，不按文件名字典序：g1b 的文件名 `-10-` 会排在 `-6-` 前面，
    # 曾经把「第十章 概率」当成了 u1。
    order.sort(key=lambda c: min(sec_key(s["no"]) for s in secs if s["chapter"] == c))
    return secs, order


def build(book: str) -> None:
    grade, semester, book_cn = BOOKS[book]
    secs, order = scan_book(book)
    goals_doc = {}
    gp = KNOWLEDGE / book / "unit_goals.json"
    if gp.exists():
        goals_doc = json.loads(gp.read_text(encoding="utf-8"))

    units, detail = [], []
    for idx, chap in enumerate(order, 1):
        own = [s for s in secs if s["chapter"] == chap]
        if not own:
            continue
        uid = "%s:ch%d" % (book, idx)
        goals = (goals_doc.get("units", {}).get("u%d" % idx) or {}).get("goals", [])
        points = [{"id": "km:%s:topic" % uid, "type": "topic", "label": chap,
                   "page": own[0]["page_start"], "evidence": "toc"}]
        for s in own:
            points.append({"id": "km:%s:sec:%s" % (uid, s["no"]), "type": "section",
                           "label": "%s %s" % (s["no"], s["title"]), "title": s["title"],
                           "page": s["page_start"], "evidence": "section",
                           "file": s["file"] + ".html", "opt": s["opt"]})
        if goals:
            gids = [g["id"] for g in goals]
            # 章级 topic 点持有全章目标（汇总用）；节级点只认 from 开头那个节号，
            # 「2.1 正文（p44）」→ 挂 2.1，「9.2.1a 正文」→ 挂 9.2.1a。节号可以有三段、
            # 也可以带 a/b 后缀（9.2.1a）或 * 号（7.3*），所以不能只抓「\d+\.\d+」。
            points[0]["goals"] = gids
            bysec = {}
            for g in goals:
                m = SECNO.match(g.get("from") or "")
                if m:
                    bysec.setdefault(m.group(1), []).append(g["id"])
            for p in points[1:]:
                m = SECNO.match(p["label"])
                p["goals"] = bysec.get(m.group(1), []) if m else []
            lost = [g["id"] for g in goals if not SECNO.match(g.get("from") or "")]
            if lost:
                print("  ! 目标 from 里没有节号，只挂在章级：%s" % ", ".join(lost))
            for p in points[1:]:
                m = SECNO.match(p["label"])
                if m and m.group(1) in bysec and not p["goals"]:
                    print("  ! 节 %s 有目标但没挂上" % p["label"])
        units.append({
            "unit_id": uid, "index": idx, "no_cn": chap.split(" ")[0],
            "kind": "unit", "name": chap, "sections": len(own),
            "pages": {"printed_start": own[0]["page_start"], "printed_end": own[-1]["page_end"]},
            "goals": goals, "points": points,
            "stats": {"topic": 1, "section": len(own)},
        })
        detail.append({"unit_id": uid, "sections": [
            {"no": s["no"], "title": s["title"], "page": s["page_start"],
             "file": s["file"] + ".html"} for s in own]})

    index = {
        "book_id": book, "version": 1, "subject": "math", "title": book_cn,
        "grade": grade, "semester": semester,
        "page_count": sum(u["sections"] for u in units) + len(units),
        "stage": "hs",
        "units": units, "units_detail": detail,
        "stats": {
            "units": len(units), "numbered_units": len(units),
            "sections": sum(u["sections"] for u in units),
            "goals": sum(len(u["goals"]) for u in units),
        },
    }
    write_json(DERIVED / book / "knowledge_index.json", index)
    s = index["stats"]
    print("%s %s：章 %d · 节 %d · 目标 %d%s" % (
        book, book_cn, s["units"], s["sections"], s["goals"],
        "" if s["goals"] else "（还没写 unit_goals.json）"))


def main() -> None:
    args = sys.argv[1:]
    books = args if args else list(BOOKS)
    for b in books:
        build(b)


if __name__ == "__main__":
    main()
