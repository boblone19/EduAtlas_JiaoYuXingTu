# -*- coding: utf-8 -*-
"""初中语文册页：六册单元导航（阅读型，不带练习器）。

和物理 / 化学册页同一套骨架（`phy.html` / `chem.html`），语义按语文改：
一册 = 6 个单元，每单元 = 扉页引导语 + 课文（教读 / 自读*）+ 写作 / 阅读综合实践 /
专题学习活动 / 整本书阅读 / 课外古诗词诵读；「活动·探究」单元里先是任务一/二/三，课文排在任务一里。

数据只读 `data/derived/chn-j/<book>/outline.json`（extract_chn_junior.py 产出），
不另建知识层：初中语文的颗粒就是「篇目 + 活动」，硬写「这一单元要会」反而注水。

输出
- output/web/chn-j/<book>/index.html
- output/web/chn-j/index.html          六册册架

用法
    python scripts/build_chn_j_web.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chn-j"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "chn-j"

BOOKS = [
    ("chn-j7a", "七年级上册", "第一单元　四季 · 至爱亲情 · 学习生活 · 人生之舟 · 动物与人 · 想象之翼"),
    ("chn-j7b", "七年级下册", "第一单元　杰出人物 · 家国情怀 · 凡人小事 · 中华美德 · 哲理之思 · 科幻探险"),
    ("chn-j8a", "八年级上册", "第一单元　新闻 · 传记 · 山水 · 散文 · 说明文 · 先秦诗文"),
    ("chn-j8b", "八年级下册", "第一单元　民俗 · 科学 · 古文 · 演讲 · 游记 · 诸子诗文"),
    ("chn-j9a", "九年级上册", "第一单元　诗歌 · 议论 · 古文 · 小说 · 议论 · 明清小说（源缺）"),
    ("chn-j9b", "九年级下册", "第一单元　诗歌 · 小说 · 文言 · 文艺论文 · 戏剧 · 古诗文"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    src = DERIVED / book / "outline.json"
    if not src.exists():
        print(f"{book}: 跳过（还没跑 extract_chn_junior.py）")
        return None
    data = read_json(src)
    tpl = (TPL / "chn_j.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"语文 <em>{name}</em>")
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
<title>语文 · 初中六册单元导航</title>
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
  .flag{{display:inline-block;font-size:11px;color:#9a3412;background:#fff7ed;border:1px solid #fed7aa;
         border-radius:6px;padding:0 6px;margin-left:6px;vertical-align:2px}}
  footer{{max-width:960px;margin:0 auto;padding:0 16px 60px;color:var(--muted);font-size:13px}}
  .note{{margin-top:22px;background:var(--brand-soft);border:1px solid var(--brand-line);
         border-radius:12px;padding:14px 18px;font-size:13.5px;color:var(--brand-deep)}}
</style>
</head>
<body class="subj-chn">
<header>
  <h1>语文 <em>初中六册</em></h1>
  <p>人教 2024 统编版 · 七上 / 七下 / 八上 / 八下 / 九上 / 九下</p>
</header>
<main>
  <div class="grid">
{cards}
  </div>
  <div class="note">初中语文没有统一的生字表，也没有拼音注音 —— 和小学语文不是同一种颗粒，
  所以这六册只摆<b>结构</b>：单元 → 课文（教读 / 自读*）→ 写作 / 阅读综合实践 / 专题学习活动 /
  整本书阅读 / 课外古诗词诵读；「活动·探究」单元里课文排在任务一之下。
  每单元开头那段散文是教材扉页引导语原文，页码一律是印刷页。</div>
</main>
<footer><a href="../index.html">← 全站首页</a></footer>
</body>
</html>
"""

CARD = """    <a class="card" href="./{book}/index.html">
      <h2>{name}{flag}</h2>
      <p>{brief}</p>
      <div class="nums"><span><b>{units}</b>单元</span><span><b>{lessons}</b>篇课文</span>
      <span><b>{self_read}</b>篇自读</span><span><b>{items}</b>条目</span></div>
    </a>"""


def build_shelf(rows: list[tuple[str, str, str, dict]]) -> None:
    cards = []
    for b, n, br, s in rows:
        flag = '<span class="flag">第六单元源缺</span>' if b == "chn-j9a" else ""
        cards.append(CARD.format(book=b, name=n, brief=esc(br), flag=flag,
                                 units=s.get("units", 0), lessons=s.get("lessons", 0),
                                 self_read=s.get("self_read", 0), items=s.get("items", 0)))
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
            print(f"{book}: 单元 {st['units']} · 课文 {st['lessons']}（自读 {st['self_read']}）"
                  f" · 条目 {st['items']} → output/web/chn-j/{book}/index.html")
    build_shelf(rows)
    print(f"册架 → output/web/chn-j/index.html（{len(rows)} 册）")


if __name__ == "__main__":
    main()
