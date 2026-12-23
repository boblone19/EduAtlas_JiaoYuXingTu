# -*- coding: utf-8 -*-
"""知识扩展卡（选修 · 非课本内容）的装载器——四科共用一份（D-301）。

物理 / 化学 / 历史 / 生物、以及将来的初中语文，都是「一册一页 + 单元锚点」：
右栏没有可切换的面板，所以卡不做页签，做成单元末尾一个默认收起的块
（templates/extra_cards.js 的 ExtraCards.block），左栏单元行挂一枚紫签。

数据只认一处：data/knowledge/<book>/extra_cards.json
  { "book_id": ..., "note": ..., "units": { "<unit_id>": [ {id,tag,title,body,ask,star}, ... ] } }
语文的老文件把 units 写成 lessons，这里两个键都认。
没有这个文件的册 = 0 张：页面不出块、左栏不挂签、也不写「0 张」。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(book: str) -> dict:
    """返回 {unit_id: [cards]}；没写这一册就是空字典。"""
    p = ROOT / "data" / "knowledge" / book / "extra_cards.json"
    if not p.exists():
        return {}
    doc = json.loads(p.read_text(encoding="utf-8"))
    return doc.get("units") or doc.get("lessons") or {}


def attach(book: str, units: list[dict], key: str = "unit_id") -> int:
    """把卡挂到 units 每一项的 extras 上，返回总张数。

    units 里必须真有对应的单元 id，写错了直接报错——免得页面上出现点了没反应的签。
    """
    by_unit = load(book)
    if not by_unit:
        return 0
    known = {u.get(key) for u in units}
    missing = [k for k in by_unit if k not in known]
    if missing:
        raise SystemExit(f"{book}: extra_cards.json 里的 {missing} 在这一册查不到单元")
    n = 0
    for u in units:
        cards = by_unit.get(u.get(key)) or []
        if cards:
            u["extras"] = cards
            n += len(cards)
    return n
