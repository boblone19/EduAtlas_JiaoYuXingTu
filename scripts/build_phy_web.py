# -*- coding: utf-8 -*-
"""物理册页：三册章节导航（阅读型，不带练习器）。

数学册页那套 `math.html` 是给做题用的（错题本、计时练、器材），
物理第一次上线只要「这一章学什么、知识点在哪一页」，所以另写一个薄模板：
左栏章目录、右栏章详情（目标 → 节 → 节内小标题 → 练习/例题页）。

数据只读 `data/derived/phy/<book>/knowledge_index.json`（build_phys_knowledge.py 产出）。

输出
- output/web/phy/<book>/index.html
- output/web/phy/index.html          三册册架

用法
    python scripts/build_phy_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

# 知识扩展卡（D-301）：四科共用一份装载器，数据在 data/knowledge/<book>/extra_cards.json
from extra_cards_loader import attach as attach_extra_cards

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "phy"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "phy"
# 单元图谱块（D-327 / D-337）：三科共用一份聚合，物理页只注入本册那些单元
GRAPH = ROOT / "data" / "derived" / "unit_graph_block.json"

BOOKS = [
    ("phy-g8a", "八年级上册", "机械运动 · 声现象 · 物态变化 · 光现象 · 透镜 · 质量与密度"),
    ("phy-g8b", "八年级下册", "力 · 运动和力 · 压强 · 浮力 · 功和机械能 · 简单机械"),
    ("phy-g9c", "九年级全一册", "内能 · 电流和电路 · 电压电阻 · 欧姆定律 · 电功率 · 电与磁 · 电磁波 · 能源"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    idx_path = DERIVED / book / "knowledge_index.json"
    if not idx_path.exists():
        print(f"{book}: 跳过（还没跑 build_phys_knowledge.py）")
        return None
    index = read_json(idx_path)
    index["stats"]["extras"] = attach_extra_cards(book, index["units"])
    # 本册每章对应一段图谱块（键就是 unit_id，与数学/英语/化学一致）
    blocks = read_json(GRAPH)["units"] if GRAPH.exists() else {}
    graph = {u["unit_id"]: blocks[u["unit_id"]] for u in index["units_detail"]
             if u.get("unit_id") and u["unit_id"] in blocks}
    tpl = (TPL / "phy.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{UG_CSS}}", (TPL / "unit_graph.css").read_text(encoding="utf-8"))
            .replace("{{UG_JS}}", (TPL / "unit_graph.js").read_text(encoding="utf-8"))
            .replace("{{GRAPH_JSON}}", json.dumps(graph, ensure_ascii=False).replace("</", "<\\/"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{EXTRA_JS}}", (TPL / "extra_cards.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"物理 <em>{name}</em>")
            # 标签栏只认纯文本，带 <em> 会把标签名露成一行源码
            .replace("{{BOOK_TITLE_TEXT}}", f"物理 {name}")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2022 课标修订")
            .replace("{{HOME_LABEL}}", "物理 · 全部册")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"物理 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2022 课标修订")
            .replace("{{HOME_HREF}}", "../../index.html#books-phy")
            .replace("{{DATA_JSON}}", json.dumps(index, ensure_ascii=False).replace("</", "<\\/")))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return index["stats"]






# 学科书架页 output/web/phy/index.html 已于 2026-12-28 退役（D-649，与数学 D-547、语文 D-610、英语 D-644 同法）：
# 册入口统一走首页 index.html#books-phy 页签，中间那层学科册架页不再生成。
# 原先的 SHELF / CARD 模板与 build_shelf() 已删除，不要写回来——它会把旧书架页重新写到 output/web/phy/index.html。
def main() -> None:
    for book, name, brief in BOOKS:
        st = build_book(book, name, brief)
        if st:
            print(f"{book}: 章 {st['units']} · 节 {st['sections']} · 小标题 {st['subheads']} · "
                  f"目标 {st['goals']} → output/web/phy/{book}/index.html")


if __name__ == "__main__":
    main()
