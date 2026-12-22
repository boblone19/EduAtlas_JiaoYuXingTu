# -*- coding: utf-8 -*-
"""初中历史册页 + 册架（人教 2024 统编版）。

颗粒：单元 → 课 → 课内小标题（子目），单元带教材扉页「单元要求」原文。
数据只读 `data/derived/hist/<book>/outline.json`（extract_hist_junior.py 产出）。

源状况（必须写在页上，不能装作六册都有）：仓库里 six 册 PDF 中
`中国历史七年级下册`、`中国历史八年级下册`、`世界历史九年级下册` 三个文件是 0 字节，
所以先做七上 / 八上 / 九上三册，册架上另外三册挂「源缺」而不是空白卡。

输出
- output/web/hist/<book>/index.html   每册一页
- output/web/hist/index.html          三册册架（+ 三册源缺说明）

用法
    python scripts/build_hist_web.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "hist"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "hist"

BOOKS = [
    ("hist-g7a", "中国历史 七年级上册", "史前时期 → 夏商周 → 秦汉 → 三国两晋南北朝"),
    ("hist-g8a", "中国历史 八年级上册", "鸦片战争 → 洋务与甲午 → 辛亥革命 → 新民主主义革命 → 抗战 → 解放战争"),
    ("hist-g9a", "世界历史 九年级上册", "古代文明 → 中古世界 → 资本主义制度的确立 → 工业革命 → 马克思主义诞生"),
]
EMPTY = [
    ("中国历史 七年级下册", "源 PDF 为 0 字节（仓库里的文件是空的，无备份）"),
    ("中国历史 八年级下册", "源 PDF 为 0 字节（仓库里的文件是空的，无备份）"),
    ("世界历史 九年级下册", "源 PDF 为 0 字节（仓库里的文件是空的，无备份）"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    src = DERIVED / book / "outline.json"
    if not src.exists():
        print(f"{book}: 跳过（还没跑 extract_hist_junior.py）")
        return None
    data = read_json(src)
    tpl = (TPL / "hist.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"历史 <em>{name}</em>")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2024 统编版"))
    html = html.replace("{{DATA_JSON}}",
                        json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return data["stats"]


SHELF = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>历史 · 初中三册单元导航</title>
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
  .card.off{{background:var(--paper-2);border-style:dashed;box-shadow:none;opacity:.85}}
  .card.off h2{{color:var(--muted)}}
  .nums{{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}}
  .nums b{{font-size:16px;color:var(--ink);margin-right:2px}}
  footer{{max-width:960px;margin:0 auto;padding:0 16px 60px;color:var(--muted);font-size:13px}}
  .note{{margin-top:22px;background:var(--brand-soft);border:1px solid var(--brand-line);
         border-radius:12px;padding:14px 18px;font-size:13.5px;color:var(--brand-deep)}}
  .note b{{color:var(--brand-deep)}}
</style>
</head>
<body class="subj-hist">
<header>
  <h1>历史 <em>初中三册</em></h1>
  <p>人教 2024 统编版 · 中国历史七上 / 八上 · 世界历史九上（另三册源 PDF 为 0 字节）</p>
</header>
<main>
  <div class="grid">
{cards}
  </div>
  <div class="note">三册从教材 PDF 直接抽：单元、课、课内 13pt 楷体小标题（教材自己列的子目）、单元扉页的
  「单元要求」原文、书末大事年表，都带印刷页码。历史不写「知识点」也不写「目标」——
  教材的颗粒就是<b>课 → 子目</b>，再往上拆（谁先谁后、哪条最重要）是教研判断，不是课本里有的东西。
  <br><b>另三册（中国历史七下 / 八下、世界历史九下）暂时做不了</b>：仓库 raw_material 里这三个 PDF
  是 0 字节空文件，全库也没找到备份。有源就按同一支脚本补，不动版面。</div>
</main>
<footer><a href="../index.html">← 全站首页</a></footer>
</body>
</html>
"""

CARD = """    <a class="card" href="./{book}/index.html">
      <h2>{name}</h2>
      <p>{brief}</p>
      <div class="nums"><span><b>{units}</b>单元</span><span><b>{lessons}</b>课</span>
      <span><b>{subs}</b>子目</span></div>
    </a>"""

CARD_OFF = """    <div class="card off">
      <h2>{name}</h2>
      <p>{why}</p>
      <div class="nums"><span>源缺 · 未做</span></div>
    </div>"""


def build_shelf(rows: list[tuple[str, str, str, dict]]) -> None:
    cards = [CARD.format(book=b, name=n, brief=esc(br), units=s.get("units", 0),
                         lessons=s.get("lessons", 0), subs=s.get("subs", 0))
             for b, n, br, s in rows]
    cards += [CARD_OFF.format(name=n, why=esc(w)) for n, w in EMPTY]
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
            print(f"{book}: 单元 {st['units']} · 课 {st['lessons']} · 子目 {st['subs']}"
                  f" → output/web/hist/{book}/index.html")
    build_shelf(rows)
    print(f"册架 → output/web/hist/index.html（{len(rows)} 册已做 + {len(EMPTY)} 册源缺）")


if __name__ == "__main__":
    main()
