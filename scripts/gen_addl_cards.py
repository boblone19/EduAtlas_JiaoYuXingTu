# -*- coding: utf-8 -*-
"""给语文节页挂「内容拓展」组卡（addl_group）：读 data/knowledge/<book>/addl_lessons.json，
按每讲第一个 anchor 的教材页找到所属节，把该册的讲按节聚合成一个 addl_group 块写进
data/sections/<book>.json 对应节的 blocks 末尾（幂等：先清掉本册旧卡再写）。

跑法
    python scripts/gen_addl_cards.py chn-g7a
    python scripts/gen_addl_cards.py --all      # data/knowledge/*/addl_lessons.json 里有的都跑
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PR = re.compile(r"第\s*(\d+)\s*(?:[–\-—~]\s*(\d+))?\s*页")
NUM_CN = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
          "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十"]
_DIG = "零一二三四五六七八九"


def num_cn(n: int) -> str:
    """1–99 的讲号用汉字（第二十一讲），超过两位退回阿拉伯数字。"""
    if 0 <= n < len(NUM_CN):
        return NUM_CN[n]
    if n < 100:
        t, u = divmod(n, 10)
        return _DIG[t] + "十" + (_DIG[u] if u else "")
    return str(n)


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def sec_rows(d: dict):
    rows = []
    for s in d.get("sections") or []:
        m = PR.search(s.get("meta") or "")
        if not m:
            continue
        a = int(m.group(1))
        b = int(m.group(2) or m.group(1))
        rows.append((s.get("no"), s.get("title") or "", a, b))
    return rows


def sec_of_topic(t: dict, rows):
    """讲的首个 anchor 页码落在哪一节；同页多节用课文名消歧（与 build_addl_print 同判据）。"""
    anc = [x for x in (t.get("anchor") or []) if x.get("page")]
    if not anc or not rows:
        return None
    pg = anc[0]["page"]
    cand = [r for r in rows if r[2] <= pg <= r[3]]
    if len(cand) > 1:
        base = str(anc[0].get("title") or "").split("·")[0]
        c2 = [r for r in cand
              if r[1] == base or base.startswith(r[1]) or r[1] in str(anc[0].get("title"))]
        cand = c2 or cand
    return cand[0][0] if len(cand) == 1 else None


def src_label(t: dict) -> str:
    """旧教材补强的组卡小签：补 · 第十二讲 · 90年代第01册 p8（源册与页取自 origin）。"""
    org = t.get("origin") or {}
    s = "补 · 第%s讲" % num_cn(int(t["no"]))
    if org.get("doc"):
        s += " · " + str(org["doc"])
        if org.get("printed_page") is not None:
            s += " p%s" % org["printed_page"]
    return s


def card(book: str, topics: list) -> dict:
    items = []
    for t in sorted(topics, key=lambda x: x["no"]):
        g = (t.get("goals") or [""])[0]
        items.append({
            "id": t["id"],
            # 旧教材补强（band=补）的讲在组卡里标「补」，并写明旧教材来源册与页，与随堂笔记来源分开
            "label": src_label(t) if t.get("band") == "补" else ("第%s讲" % num_cn(int(t["no"]))),
            "title": t["title"],
            "src": "addl-print.html#" + t["id"],
            "desc": g,
        })
    return {
        "kind": "addl_group",
        "src": "addl-print.html",
        # D-640 的文案口径：多讲节写讲数，单讲节退为「本课练习纸」，避免「这一课有 1 讲」
        "title": ("内容拓展 · 这一课有 %d 讲练习纸" % len(items)) if len(items) > 1 else "内容拓展 · 本课练习纸",
        "cta": "整册练习纸",
        "topics": items,
        "topic_ids": [i["id"] for i in items],
    }


def build(book: str) -> None:
    kp = ROOT / "data" / "knowledge" / book / "addl_lessons.json"
    sp = ROOT / "data" / "sections" / f"{book}.json"
    if not kp.exists():
        print(f"{book}: 没有 addl_lessons.json，跳过")
        return
    addl = load(kp)
    d = load(sp)
    rows = sec_rows(d)
    by_sec: dict[str, list] = {}
    missed = []
    for t in addl["topics"]:
        no = sec_of_topic(t, rows)
        if not no:
            missed.append((t["no"], t["title"], [a.get("page") for a in t.get("anchor") or []]))
            continue
        by_sec.setdefault(no, []).append(t)

    mine = {t["id"] for t in addl["topics"]}
    n_old = 0
    for s in d["sections"]:
        blks = s.get("blocks") or []
        keep = []
        for b in blks:
            if b.get("kind") == "addl_group" and set(b.get("topic_ids") or []) & mine:
                n_old += 1
                continue
            keep.append(b)
        s["blocks"] = keep
        tps = by_sec.get(s.get("no"))
        if tps:
            s["blocks"].append(card(book, tps))

    sp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{book}: 挂 {sum(len(v) for v in by_sec.values())} 讲到 {len(by_sec)} 节"
          f"（清旧卡 {n_old}）")
    for no, tps in sorted(by_sec.items()):
        print("   %-4s %s" % (no, "；".join("%d.%s" % (t["no"], t["title"][:14]) for t in tps)))
    for no, title, pages in missed:
        print("   !! 落不到节: %d %s anchor页=%s" % (no, title[:20], pages))


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--all":
        for p in sorted((ROOT / "data" / "knowledge").glob("*/addl_lessons.json")):
            if p.parent.name.split("-")[0] == "chn":
                build(p.parent.name)
        return
    if not arg:
        print(__doc__)
        return
    build(arg)


if __name__ == "__main__":
    main()
