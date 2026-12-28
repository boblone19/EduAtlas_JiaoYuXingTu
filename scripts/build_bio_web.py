# -*- coding: utf-8 -*-
"""生物册页（样例接入，**已退役**）：单元 → 章 → 节导航。

**这个脚本 2026-12-28 起退役，不要再跑**（D-693）：生物四册整科迁进节页体系
（`scripts/gen_bio_jr_pages.py` → `scripts/section_page.py` + `scripts/build_sci_jr_web.py`，
产物 `output/web/jr/bio/<book>/`），旧的整册壳 `output/web/bio/<book>/index.html` 已 `git rm`。
保留它只为说明当年「新增一科」的接入成本：模板、构建脚本、三处汇总、build_all 一步。

**这一科最初只有样例数据**（`scripts/make_sample_bio_index.py` 生成，页面上标明「样例」），
放进来是为了验证「新增一科」的接入成本：模板、构建脚本、三处汇总、build_all 一步。
raw_material 里放入生物 PDF、写出真实抽取器之后，只要它产出同结构的
`data/derived/bio/<book>/knowledge_index.json`，这个脚本一行不用改。

输出（均已退役）
- output/web/bio/<book>/index.html
- output/web/bio/index.html          册架

用法
    python scripts/build_bio_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

# 知识扩展卡（D-301）：四科共用一份装载器，数据在 data/knowledge/<book>/extra_cards.json
from extra_cards_loader import attach as attach_extra_cards

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "bio"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "bio"

BOOKS = [
    ("bio-g7a", "七年级上册", "生物和生物圈 · 生物体的结构层次（样例：第三单元「生物圈中的绿色植物」尚未录入）"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    idx_path = DERIVED / book / "knowledge_index.json"
    if not idx_path.exists():
        print(f"{book}: 跳过（还没有 data/derived/bio/{book}/knowledge_index.json）")
        return None
    index = read_json(idx_path)
    index["stats"]["extras"] = attach_extra_cards(book, index["units"])
    tpl = (TPL / "bio.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{EXTRA_JS}}", (TPL / "extra_cards.js").read_text(encoding="utf-8"))
            .replace("{{PAGE_TITLE}}", f"生物 {name}")
            .replace("{{BOOK_TITLE}}", f"生物 <em>{name}</em>")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2024 课标修订　·　<b>样例数据</b>（页码为占位）")
            .replace("{{HOME_LABEL}}", "生物 · 全部册")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"生物 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 课标修订　·　<b>样例数据</b>（页码为占位）")
            .replace("{{HOME_HREF}}", "../../index.html#books-bio")
            .replace("{{DATA_JSON}}", json.dumps(index, ensure_ascii=False).replace("</", "<\\/")))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return index["stats"]






# 学科书架页 output/web/bio/index.html 已于 2026-12-28 退役（D-649，与数学 D-547、语文 D-610、英语 D-644 同法）：
# 册入口统一走首页 index.html#books-bio 页签，中间那层学科册架页不再生成。
# 原先的 SHELF / CARD 模板与 build_shelf() 已删除，不要写回来——它会把旧书架页重新写到 output/web/bio/index.html。
def main() -> None:
    for book, name, brief in BOOKS:
        st = build_book(book, name, brief)
        if st:
            print(f"{book}: 单元 {st['units']} · 章 {st['chapters']} · 节 {st['sections']} · "
                  f"小标题 {st['subheads']} · 目标 {st['goals']} → output/web/bio/{book}/index.html")


if __name__ == "__main__":
    main()
