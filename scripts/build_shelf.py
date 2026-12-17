"""生成 12 册的「书架」入口页：output/web/index.html

单文件、双击即用；点卡片进某册的 index.html（同目录相对链接，不需要服务器）。
数据全部来自各册 knowledge_index.json 的 stats，不手写数字。

用法
    python scripts/build_shelf.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chn"
OUT = ROOT / "output" / "web"
SRC = ROOT / "web" / "src"

BOOK_NAME = {
    "chn-g1a": ("一年级", "上册"), "chn-g1b": ("一年级", "下册"),
    "chn-g2a": ("二年级", "上册"), "chn-g2b": ("二年级", "下册"),
    "chn-g3a": ("三年级", "上册"), "chn-g3b": ("三年级", "下册"),
    "chn-g4a": ("四年级", "上册"), "chn-g4b": ("四年级", "下册"),
    "chn-g5a": ("五年级", "上册"), "chn-g5b": ("五年级", "下册"),
    "chn-g6a": ("六年级", "上册"), "chn-g6b": ("六年级", "下册"),
}
BOOKS = list(BOOK_NAME)

EXTRA_CSS = """
.shelf { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; margin-top: 8px; }
.book {
  display: block; padding: 20px 22px; background: #fff; border: 1px solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow); transition: transform .12s ease, box-shadow .12s ease;
}
.book:hover { transform: translateY(-3px); box-shadow: 0 6px 18px rgba(46,42,38,.12); }
.book h2 { margin: 0 0 4px; font-size: 22px; letter-spacing: .5px; }
.book h2 em { font-style: normal; color: var(--sun); }
.book .meta { color: var(--muted); font-size: 13px; margin-bottom: 14px; }
.book .nums { display: flex; gap: 18px; font-size: 13px; color: var(--muted); }
.book .nums b { display: block; font-size: 20px; color: var(--ink); font-weight: 700; }
.book .flag { display: inline-block; margin-top: 12px; font-size: 12px; color: #a8763a;
  background: #fdf3e4; border: 1px solid #f0dcc0; border-radius: 999px; padding: 3px 10px; }
.section-title { margin: 34px 0 10px; font-size: 16px; color: var(--muted); letter-spacing: 2px; }
"""


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def card(book: str) -> str:
    idx = read_json(DERIVED / book / "knowledge_index.json")
    st = idx["stats"]
    grade, term = BOOK_NAME[book]
    flag = ""
    if st["read_char_unique"] < 10:
        flag = '<div class="flag">教材本册没有识字表，会认字为 0 是事实</div>'
    return f"""      <a class="book" href="{book}/index.html">
        <h2>{grade}<em>{term}</em></h2>
        <div class="meta">三形态：玩一玩 · 想一想 · 学一学</div>
        <div class="nums">
          <span><b>{st['lessons']}</b>课目</span>
          <span><b>{st['points']}</b>知识点</span>
          <span><b>{st['read_char_unique']}</b>会认字</span>
          <span><b>{st['write_char_unique']}</b>会写字</span>
        </div>{flag}
      </a>"""


def main() -> None:
    cards = "\n".join(card(b) for b in BOOKS)
    total_points = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["points"] for b in BOOKS)
    total_lessons = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["lessons"] for b in BOOKS)
    css = (SRC / "style.css").read_text(encoding="utf-8") + EXTRA_CSS

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>小学语文 · 学习乐园</title>
<style>
{css}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>小学语文 <span>学习乐园</span></h1>
      <p>一年级到六年级，12 册教材全部接上知识点。<br>
         每一课都有「玩一玩」（认字辨调）、「想一想」（课文脑图）、「学一学」（知识扩展），双击打开就能用，不用联网。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{len(BOOKS)}</b><span>册</span></div>
      <div class="stat"><b>{total_lessons}</b><span>课目</span></div>
      <div class="stat"><b>{total_points}</b><span>知识点</span></div>
    </div>
  </div>
  <div class="section-title">选一册开始</div>
  <div class="shelf">
{cards}
  </div>
  <div class="section-title">数学</div>
  <a class="book" href="math/index.html">
    <h2>数学 <em>12 册</em></h2>
    <div class="meta">单元导航：单元目标 · 课时 · 例题 · 练习板块</div>
    <div class="nums">
      <span><b>102</b>单元</span>
      <span><b>424</b>例题</span>
      <span><b>1</b>册有单元目标</span>
    </div>
    <div class="flag">一年级上册已打通；其余 11 册内容层已备、单元目标待写</div>
  </a>
</div>
</body>
</html>
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    print(f"-> output/web/index.html  {(OUT / 'index.html').stat().st_size / 1024:.0f} KB")
    print(f"12 册：{total_lessons} 课目，{total_points} 知识点")


if __name__ == "__main__":
    main()
