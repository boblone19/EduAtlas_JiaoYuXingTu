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
            .replace("{{HOME_LABEL}}", "化学")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"化学 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 版")
            .replace("{{HOME_HREF}}", "../index.html")
            .replace("{{DATA_JSON}}", json.dumps(index, ensure_ascii=False).replace("</", "<\\/")))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return index["stats"]


SHELF = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>化学 · 两册单元导航</title>
<style>
{tokens}
  *{{box-sizing:border-box}}
  body{{font-size:16px;line-height:1.75}}
  header{{padding:36px 20px 6px;max-width:960px;margin:0 auto}}
  header h1{{margin:0 0 6px;font-size:30px}}
  header h1 em{{font-style:normal;color:var(--brand)}}
  header p{{margin:0;color:var(--muted);font-size:14px}}
  main{{max-width:960px;margin:0 auto;padding:22px 16px 60px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}}
  a.card{{display:block;background:var(--card);border:1.5px solid var(--line);border-radius:16px;
          padding:20px 22px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow)}}
  a.card:hover{{border-color:var(--brand-line);background:var(--brand-soft)}}
  a.card h2{{margin:0 0 4px;font-size:19px;color:var(--brand)}}
  a.card p{{margin:0 0 12px;font-size:13.5px;color:var(--muted)}}
  .nums{{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}}
  .nums b{{font-size:16px;color:var(--ink);margin-right:2px}}
  footer{{max-width:960px;margin:0 auto;padding:0 16px 60px;color:var(--muted);font-size:13px}}
  .note{{margin-top:22px;background:var(--brand-soft);border:1px solid var(--brand-line);
         border-radius:12px;padding:14px 18px;font-size:13.5px;color:var(--brand-deep)}}
</style>
</head>
<body class="subj-chem">
<header>
  <h1>化学 <em>初中两册</em></h1>
  <p>人教 2024 版 · 九上 / 九下（初中化学只有九年级两册）</p>
</header>
<main>
  <div class="grid">
{cards}
  </div>
  <div class="note">两册从教材 PDF 直接抽：单元、课题、课题里的「一、二、」小标题、练习板块都带印刷页码。
  化学的知识点颗粒是<b>课题内小标题</b>（教材 12pt 蓝紫字），比物理的节内小标题更碎一档；
  「实验活动 N」「跨学科实践活动 N」在教材里各是一个独立条目，页上单独编号、单独标色，
  目标一律按「会做」写。</div>
</main>
<footer><a href="../index.html">← 全站首页</a></footer>
</body>
</html>
"""

CARD = """    <a class="card" href="./{book}/index.html">
      <h2>{name}</h2>
      <p>{brief}</p>
      <div class="nums"><span><b>{units}</b>单元</span><span><b>{sections}</b>课题</span>
      <span><b>{subheads}</b>知识点</span><span><b>{goals}</b>条目标</span></div>
    </a>"""


def build_shelf(rows: list[tuple[str, str, str, dict]]) -> None:
    cards = [CARD.format(book=b, name=n, brief=esc(br), units=s.get("units", 0),
                         sections=s.get("sections", 0), subheads=s.get("subheads", 0),
                         goals=s.get("goals", 0))
             for b, n, br, s in rows]
    html = SHELF.format(tokens=(TPL / "tokens.css").read_text(encoding="utf-8"),
                        cards="\n".join(cards))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    rows = []
    for book, name, brief in BOOKS:
        st = build_book(book, name, brief)
        if st:
            rows.append((book, name, brief, st))
            print(f"{book}: 单元 {st['units']} · 课题 {st['sections']} · 小标题 {st['subheads']} · "
                  f"目标 {st['goals']} → output/web/chem/{book}/index.html")
    build_shelf(rows)
    print(f"册架 → output/web/chem/index.html（{len(rows)} 册）")


if __name__ == "__main__":
    main()
