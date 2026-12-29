# -*- coding: utf-8 -*-
"""给语文节页挂「能力点」组卡（skill_group）：读 chn_skill_framework.json 的初中拆条，
按条目的 anchor 页 / 课名找回它所属的那一节，把该节的条目聚成一张卡写进
data/sections/<book>.json 对应节的 blocks 末尾（幂等：先清掉本册旧卡再写）。

为什么不改 build_chn_framework.py 直接写 sections：框架脚本只产「能力点清单」，
它与「节」的对应关系是版面页号推出来的，放在这里做一层，框架与节页两边都能单独重跑。

跑法
    python scripts/gen_chn_skill_cards.py chn-g7a
    python scripts/gen_chn_skill_cards.py --all      # JUN_SPLIT 六册

小学 171 条（goal_split）的 anchor 是「单元目标」，没有页码，本轮不挂（下一轮按单元名匹配）。
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "data" / "derived" / "chn" / "chn_skill_framework.json"
SEC = ROOT / "data" / "sections"
BOOKS = ("chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b")
PR = re.compile(r"第\s*(\d+)\s*(?:[–\-—~]\s*(\d+))?\s*页")
CUT = 36


def norm(s: str) -> str:
    s = re.sub(r"[\s\u3000]", "", s or "")
    s = s.replace("《", "").replace("》", "").replace("〈", "").replace("〉", "")
    return s.strip("·—－-…；。，")


def page_range(meta: str):
    m = PR.search(meta or "")
    if not m:
        return None
    a = int(m.group(1))
    return (a, int(m.group(2) or a))


def pick_sec(items: list, secs: list):
    """课名优先、页范围兜底：返回 {sec_no: [条目]} 归属。

    owner 是拆条时记的课名（单元末栏目会记成「阅读综合实践」「写作」这类），
    节标题也照教材写；两处都不中时才按 anchor 页落在哪一节。
    """
    by_title = {}
    for s in secs:
        t = norm(s["title"])
        if t:
            by_title.setdefault(t, []).append(s)
    rng = [(s, page_range(s["meta"])) for s in secs]

    def add(s, it):
        by_sec.setdefault(s["no"], []).append(it)

    by_sec: dict[str, list] = {}
    for it in items:
        ow = norm(it.get("owner") or "")
        kind = it.get("owner_kind") or "ke"
        pg = (it.get("anchor") or {}).get("page") or 0
        # 课文级条目：课名就是节标题（等值优先，书名号/空号已归一）
        if kind == "ke":
            hit = by_title.get(ow)
            if not hit and ow:
                # 节标题带副题（《世说新语》二则）或课文分两节时，用互相包含兜底
                hit = [s for s in secs
                       if ow and (ow in norm(s["title"]) or norm(s["title"]) in ow)]
            if len(hit or []) == 1:
                add(hit[0], it)
                continue
        # 单元末栏目（写作 / 阅读综合实践 / 专题学习活动）名是泛名，不能按标题包含匹配
        # —— 七上「热爱写作，学会观察」是唯一带「写作」二字的节，按包含匹配会把六个单元
        # 的写作条目全堆到第一单元。这类一律按 anchor 页找节。
        cand = [s for s, r in rng if r and r[0] <= pg <= r[1]]
        if len(cand) == 1:
            add(cand[0], it)
            continue
        # 页号空或跨页共用：先在该单元（chapter 与 unit_name 同名）里找同栏目节，
        # 再退到「起始页最接近且不晚于该页」的那一节
        ul = norm(it.get("unit_name") or "")
        same = [s for s, r in rng if r and norm(s["chapter"]) == ul and r[0] <= pg <= r[1] + 1]
        if len(same) == 1:
            add(same[0], it)
            continue
        cand2 = [s for s, r in rng if r and r[0] <= pg]
        if cand2:
            add(max(cand2, key=lambda x: page_range(x["meta"])[0]), it)
    return by_sec


def row(it: dict) -> dict:
    t = re.sub(r"\s+", " ", it.get("text") or "").strip()
    return {
        "col": it.get("col") or "",
        "dom": it.get("domain_cn") or "",
        "type": {"PROCEDURAL": "程序性", "CONCEPTUAL": "概念性", "LANGUAGE": "语言性",
                 "REPRESENTATIONAL": "表征性", "META": "元认知"}.get(it.get("type"), ""),
        "text": (t[:CUT] + "…") if len(t) > CUT else t,
        "page": (it.get("anchor") or {}).get("page") or 0,
        "id": it.get("id"),
    }


def build(book: str, fw: dict | None = None) -> None:
    fw = fw or json.loads(FW.read_text(encoding="utf-8"))
    sp = SEC / f"{book}.json"
    if not sp.exists():
        print(f"{book}: 没有 data/sections/{book}.json，跳过")
        return
    d = json.loads(sp.read_text(encoding="utf-8"))
    secs = d["sections"]
    items = [r for r in fw.get("refined") or []
             if r.get("book_id") == book and r.get("origin") == "junior_split"]
    by_sec = pick_sec(items, secs)
    placed = sum(len(v) for v in by_sec.values())

    n_old = 0
    for s in secs:
        keep = []
        for b in s.get("blocks") or []:
            if b.get("kind") == "skill_group":
                n_old += 1
                continue
            keep.append(b)
        s["blocks"] = keep
        rows = by_sec.get(s["no"])
        if rows:
            rows = sorted(rows, key=lambda x: ((x.get("anchor") or {}).get("page") or 0, x.get("id") or ""))
            s["blocks"].append({
                "kind": "skill_group",
                "book": book,
                "src": "../../../prim/chn/skills.html?b=%s&owner=%s" % (
                    book, urllib.parse.quote((rows[0].get("owner") or "").strip())),
                "owner": (rows[0].get("owner") or "").strip(),
                "count": len(rows),
                "rows": [row(r) for r in rows],
            })
    # 写盘一律 LF：Windows 的 text 模式会把这整份 JSON 翻成 CRLF，diff 里看不出真改动
    sp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n",
                  encoding="utf-8", newline="\n")
    print("%s: 挂 %d 条到 %d 节（清旧卡 %d，条目 %d）"
          % (book, placed, len(by_sec), n_old, len(items)))
    miss = [r for r in items if r.get("id") not in {x.get("id") for v in by_sec.values() for x in v}]
    if miss:
        print("   !! 落不到节 %d 条：" % len(miss))
        for r in miss[:6]:
            print("      %s 页%s %s | %s" % (r["id"], (r.get("anchor") or {}).get("page"),
                                             r.get("owner"), (r.get("text") or "")[:18]))


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--all":
        fw = json.loads(FW.read_text(encoding="utf-8"))
        for b in BOOKS:
            build(b, fw)
        return
    if not arg:
        print(__doc__)
        return
    build(arg)


if __name__ == "__main__":
    main()
