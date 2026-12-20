# -*- coding: utf-8 -*-
"""语文 12 册单元目标分三桶：概念 / 识字 / 方法

被 build_chnmap.py（概念地图·语文的第二视图）和 build_chnskills.py（独立页）共用。
一份口径，两处渲染 —— 免得两边的数字对不上。

    概念 ← text, culture                                    （读什么、知道什么）
    识字 ← read_char, write_char, pinyin_letter, pinyin_syllable
    方法 ← skill                                            （口语交际、写话习作、朗读辨析）
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"

BOOKS = [("chn-g1a", "一上"), ("chn-g1b", "一下"), ("chn-g2a", "二上"), ("chn-g2b", "二下"),
         ("chn-g3a", "三上"), ("chn-g3b", "三下"), ("chn-g4a", "四上"), ("chn-g4b", "四下"),
         ("chn-g5a", "五上"), ("chn-g5b", "五下"), ("chn-g6a", "六上"), ("chn-g6b", "六下")]
CON = {"text", "culture"}
LIT = {"read_char", "write_char", "pinyin_letter", "pinyin_syllable"}


def book_stat(book: str) -> dict:
    d = json.loads((DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    goals = [g for u in d["units"] for g in (u.get("goals") or [])]
    t = collections.Counter(g["type"] for g in goals)
    oral = sum(1 for g in goals if g["type"] == "skill" and g["text"].startswith("口语交际《"))
    compose = sum(1 for g in goals if g["type"] == "skill"
                  and (g["text"].startswith("写话《") or g["text"].startswith("习作《")))
    return {
        "id": book,
        "label": dict(BOOKS)[book],
        "href": "chn/%s/index.html" % book,
        "con": sum(t[k] for k in CON),
        "lit": sum(t[k] for k in LIT),
        "method": t["skill"],
        "total": len(goals),
        "pinyin": t["pinyin_letter"] + t["pinyin_syllable"],
        "write": t["write_char"],
        "oral": oral,
        "compose": compose,
    }


def build_payload() -> dict:
    books = [book_stat(b) for b, _ in BOOKS]
    first_with_opener = next((i for i, b in enumerate(books) if b["id"] >= "chn-g3a"), 0)
    for i, b in enumerate(books):
        b["split"] = (i == first_with_opener)      # 三上那列左侧画一条虚线

    # 三条读数必须从数据里长出来，不能手写死数字
    g1 = books[0]
    assert g1["lit"] > g1["con"], "一上的识字不再高于概念，第一条读数要重写"
    assert not [b for b in books[1:] if b["lit"] > b["con"]], "有别的册识字也压过概念，第一条读数要重写"
    g2b = next(b for b in books if b["id"] == "chn-g2b")
    g3a = next(b for b in books if b["id"] == "chn-g3a")
    assert g3a["method"] > g2b["method"], "二下到三上的方法类没有变多，第二条读数要重写"
    g6 = [b for b in books if b["id"].startswith("chn-g6")]
    assert all(b["lit"] == 0 for b in g6), "六上六下还有识字目标，第三条读数要重写"

    reads = [
        "一上是 12 册里唯一「识字压过概念」的一册：识字 <b>%d</b> 条（拼音 %d、写字 %d），概念只有 <b>%d</b> 条。"
        "这一册几乎全在搭工具——认字、写字、把声母韵母读准，还没开始读整篇的东西。"
        % (g1["lit"], g1["pinyin"], g1["write"], g1["con"]),
        "二下到三上，方法类从 <b>%d</b> 条跳到 <b>%d</b> 条。三上这 %d 条里，<b>%d</b> 条是习作、<b>%d</b> 条是口语交际"
        "——教材从这一册起在单元扉页上直接写要求（「体会习作的乐趣」），而一二年级的说法只散在园地和正文页里。"
        % (g2b["method"], g3a["method"], g3a["method"], g3a["compose"], g3a["oral"]),
        "六上、六下识字目标是 <b>0</b> 条：教材不再单列「会认多少字、会写多少字」，最后两册只剩阅读和习作。"
        "所以米色那一段不是消失了，是教材认为工具那一层已经交完货了。",
    ]
    return {"books": books, "maxTotal": max(b["total"] for b in books), "reads": reads}


if __name__ == "__main__":
    p = build_payload()
    print("12 册 · 目标 %d 条 | 概念 %d / 识字 %d / 方法 %d | 柱高上限 %d"
          % (sum(b["total"] for b in p["books"]), sum(b["con"] for b in p["books"]),
             sum(b["lit"] for b in p["books"]), sum(b["method"] for b in p["books"]), p["maxTotal"]))
