# -*- coding: utf-8 -*-
"""化学册页：两册单元导航（阅读型，不带练习器）。

和物理册页同骨架（`phy.html` 那一套），差别在语义：化学是「单元 → 课题」，
一册只有 4–7 个单元，所以左栏目录写「第一单元　走进化学世界」，右栏按课题展开，
实验活动 / 跨学科实践活动带暖色角标。

数据只读 `data/derived/chem/<book>/knowledge_index.json`（build_chem_knowledge.py 产出）。

输出
- output/web/chem/<book>/index.html
- output/web/chem/index.html          两册册架

用法
    python scripts/build_chem_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

# 知识扩展卡（D-301）：四科共用一份装载器，数据在 data/knowledge/<book>/extra_cards.json
from extra_cards_loader import attach as attach_extra_cards

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chem"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "chem"
# 单元图谱块（D-336）：跟数学/语文/英语同一份聚合，只注入本册这些单元
GRAPH = ROOT / "data" / "derived" / "unit_graph_block.json"

BOOKS = [
    ("chem-g9a", "九年级上册",
     "走进化学世界 · 空气和氧气 · 物质构成的奥秘 · 自然界的水 · 化学反应的定量关系 · 碳和碳的氧化物 · 能源的合理利用与开发"),
    ("chem-g9b", "九年级下册",
     "金属和金属材料 · 溶液 · 常见的酸、碱、盐 · 化学与社会"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    idx_path = DERIVED / book / "knowledge_index.json"
    if not idx_path.exists():
        print(f"{book}: 跳过（还没跑 build_chem_knowledge.py）")
        return None
    index = read_json(idx_path)
    index["stats"]["extras"] = attach_extra_cards(book, index["units"])
    # 只注入本册这些单元的图谱块（键就是 unit_id，跟链接里 ?u= 用的是同一个）
    graph_all = read_json(GRAPH)["units"] if GRAPH.exists() else {}
    _uids = [u["unit_id"] for u in index.get("units_detail") or []]
    graph_json = json.dumps({u: graph_all[u] for u in _uids if u in graph_all},
                            ensure_ascii=False).replace("</", "<\\/")
    tpl = (TPL / "chem.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{UG_CSS}}", (TPL / "unit_graph.css").read_text(encoding="utf-8"))
            .replace("{{UG_JS}}", (TPL / "unit_graph.js").read_text(encoding="utf-8"))
            .replace("{{GRAPH_JSON}}", graph_json)
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{EXTRA_JS}}", (TPL / "extra_cards.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"化学 <em>{name}</em>")
            # 标签栏只认纯文本，带 <em> 会把标签名露成一行源码
            .replace("{{BOOK_TITLE_TEXT}}", f"化学 {name}")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2024 版")
            .replace("{{HOME_LABEL}}", "化学 · 全部册")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"化学 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 版")
            .replace("{{HOME_HREF}}", "../../index.html#books-chem")
            .replace("{{DATA_JSON}}", json.dumps(index, ensure_ascii=False).replace("</", "<\\/")))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return index["stats"]






# 学科书架页 output/web/chem/index.html 已于 2026-12-28 退役（D-649，与数学 D-547、语文 D-610、英语 D-644 同法）：
# 册入口统一走首页 index.html#books-chem 页签，中间那层学科册架页不再生成。
# 原先的 SHELF / CARD 模板与 build_shelf() 已删除，不要写回来——它会把旧书架页重新写到 output/web/chem/index.html。
def main() -> None:
    for book, name, brief in BOOKS:
        st = build_book(book, name, brief)
        if st:
            print(f"{book}: 单元 {st['units']} · 课题 {st['sections']} · 小标题 {st['subheads']} · "
                  f"目标 {st['goals']} → output/web/chem/{book}/index.html")


if __name__ == "__main__":
    main()
