# -*- coding: utf-8 -*-
"""生物册页（样例接入）：单元 → 章 → 节导航。

**这一科目前只有样例数据**（`scripts/make_sample_bio_index.py` 生成，页面上标明「样例」），
放进来是为了验证「新增一科」的接入成本：模板、构建脚本、三处汇总、build_all 一步。
raw_material 里放入生物 PDF、写出真实抽取器之后，只要它产出同结构的
`data/derived/bio/<book>/knowledge_index.json`，这个脚本一行不用改。

输出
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
            .replace("{{HOME_LABEL}}", "生物")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"生物 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 课标修订　·　<b>样例数据</b>（页码为占位）")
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
<title>生物 · 册架</title>
<style>
__TOKENS__
  body{font-size:16px;line-height:1.75}
  header{padding:36px 20px 6px;max-width:960px;margin:0 auto}
  header h1{margin:0 0 6px;font-size:30px}
  header h1 em{font-style:normal;color:var(--brand)}
  header p{margin:0;color:var(--muted);font-size:14px}
  main{max-width:960px;margin:0 auto;padding:22px 16px 60px}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}
  a.card{display:block;background:var(--card);border:1.5px solid var(--line);border-radius:16px;
         padding:20px 22px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow)}
  a.card:hover{border-color:var(--brand-line);background:var(--brand-soft)}
  a.card h2{margin:0 0 4px;font-size:19px;color:var(--brand)}
  a.card p{margin:0 0 12px;font-size:13.5px;color:var(--muted)}
  .nums{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}
  .nums b{font-size:16px;color:var(--ink);margin-right:2px}
  footer{max-width:960px;margin:0 auto;padding:0 16px 60px;color:var(--muted);font-size:13px}
  .note{margin-top:22px;background:var(--brand-soft);border:1px solid var(--brand-line);
        border-radius:12px;padding:14px 18px;font-size:13.5px;color:var(--brand-deep)}
</style>
</head>
<body class="subj-bio">
<header>
  <h1>生物 <em>初中</em></h1>
  <p>人教 2024 课标修订 · 目前只有七年级上册，且为<b>样例结构</b></p>
</header>
<main>
  <div class="grid">
__CARDS__
  </div>
  <div class="note">这一科是按 docs/new-subject-checklist.md 接入的第一科：模板抄自物理（薄页），
  左栏沿用 tokens.css + sidenav.js，页头与统计条与其它科完全同一套。
  数据仍是样例——层级照教材目录手写、页码为占位，raw_material 里放入生物 PDF 后由真实抽取器替换。</div>
</main>
<footer><a href="../index.html">← 全站首页</a></footer>
</body>
</html>
"""

CARD = """    <a class="card" href="./{book}/index.html">
      <h2>{name}</h2>
      <p>{brief}</p>
      <div class="nums"><span><b>{units}</b>单元</span><span><b>{chapters}</b>章</span>
      <span><b>{sections}</b>节</span><span><b>{subheads}</b>知识点</span><span><b>{goals}</b>条目标</span></div>
    </a>"""


def build_shelf(rows: list[tuple[str, str, str, dict]]) -> None:
    cards = [CARD.format(book=b, name=n, brief=esc(br), units=s.get("units", 0),
                         chapters=s.get("chapters", 0), sections=s.get("sections", 0),
                         subheads=s.get("subheads", 0), goals=s.get("goals", 0))
             for b, n, br, s in rows]
    html = (SHELF.replace("__TOKENS__", (TPL / "tokens.css").read_text(encoding="utf-8"))
                 .replace("__CARDS__", "\n".join(cards)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    rows = []
    for book, name, brief in BOOKS:
        st = build_book(book, name, brief)
        if st:
            rows.append((book, name, brief, st))
            print(f"{book}: 单元 {st['units']} · 章 {st['chapters']} · 节 {st['sections']} · "
                  f"小标题 {st['subheads']} · 目标 {st['goals']} → output/web/bio/{book}/index.html")
    build_shelf(rows)
    print(f"册架 → output/web/bio/index.html（{len(rows)} 册）")


if __name__ == "__main__":
    main()
