# -*- coding: utf-8 -*-
"""初中历史册页 + 册架（人教 2024 统编版）。

颗粒：单元 → 课 → 课内小标题（子目），单元带教材扉页「单元要求」原文。
数据只读 `data/derived/hist/<book>/outline.json`。

两种源，必须在页上分开说，不能装作一样：
- 上册三册（七上 / 八上 / 九上）PDF 带文本层 → 按字号分层，做到**子目**；
- 下册三册（七下 / 八下 / 九下）是扫描件（无文本层）→ 目录页 + 扉页 OCR，
  只做到**课**，子目不抽（框高差 3–5px，噪声比信号大）。`meta.source_type == "scan"` 据此切文案。

输出
- output/web/hist/<book>/index.html   每册一页
- output/web/hist/index.html          六册册架

用法
    python scripts/build_hist_web.py
"""

from __future__ import annotations

import re
import json
from pathlib import Path

# 知识扩展卡（D-301）：四科共用一份装载器，数据在 data/knowledge/<book>/extra_cards.json
from extra_cards_loader import attach as attach_extra_cards

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "hist"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "hist"

BOOKS = [
    ("hist-g7a", "中国历史 七年级上册", "史前时期 → 夏商周 → 秦汉 → 三国两晋南北朝"),
    ("hist-g7b", "中国历史 七年级下册", "隋唐 → 辽宋夏金元 → 明清（至鸦片战争前）"),
    ("hist-g8a", "中国历史 八年级上册", "鸦片战争 → 洋务与甲午 → 辛亥革命 → 新民主主义革命 → 抗战 → 解放战争"),
    ("hist-g8b", "中国历史 八年级下册", "新中国成立 → 社会主义建设道路探索 → 改革开放 → 新时代"),
    ("hist-g9a", "世界历史 九年级上册", "古代文明 → 中古世界 → 资本主义制度的确立 → 工业革命 → 马克思主义诞生"),
    ("hist-g9b", "世界历史 九年级下册", "资本主义制度扩展 → 两次工业革命 → 一战 → 二战 → 战后世界"),
]

FOOT_TEXT = """  页码均为教材印刷页（PDF 页码 = 印刷页 + 4）。每单元开头那段是教材扉页「单元要求」原文，按句号切分；
  子目是把教材课内 13pt 楷体小标题抽出来的，属于<b>教材自己列的小标题</b>，不是我们另写的目标。
  活动课（每册最后一课）单独用暖色角标标出，它没有子目，只有活动步骤。"""

FOOT_SCAN = """  页码均为教材印刷页（PDF 页码 = 印刷页 + 5）。本册源是<b>扫描版 PDF</b>，没有文本层，
  单元 / 课 / 页码取自教材目录页 OCR，单元名与「单元要求」取自单元扉页 OCR。
  <b>子目（课内小标题）没有抽</b>：扫描件里子目与正文的框高只差 3–5px，噪声比信号大，
  硬抽会把地图标注、栏目名当小标题 —— 所以这一册只到「课」这一层。
  OCR 断字处只逐条校了语义已经不通的少数几处，其余原样保留，不猜。"""

FOOT_SCAN_NOGOAL = """<br>另外，本册教材的单元扉页没有印「单元要求」那一段（与七下 / 八下不同），
  所以这里没有单元要求可列 —— 不是漏抽。"""


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def tidy_title(t: str) -> str:
    """「活动课我国传统节日…」→「活动课 我国传统节日…」：OCR 把课名前的空格吃掉了。"""
    return re.sub(r"^活动课(?![：: 　])", "活动课 ", t)


def build_book(book: str, name: str, brief: str) -> dict | None:
    src = DERIVED / book / "outline.json"
    if not src.exists():
        print(f"{book}: 跳过（还没跑抽取器）")
        return None
    data = read_json(src)
    meta_p = DERIVED / book / "meta.json"
    meta = read_json(meta_p) if meta_p.exists() else {}
    scan = meta.get("source_type") == "scan"

    for u in data["units"]:
        u["name"] = tidy_title(u["name"])
        for les in u["lessons"]:
            les["title"] = tidy_title(les["title"])

    # 单元的页区间：下一单元扉页前一页；最后一单元到本单元最后一课的印刷末页。
    # 抽取器只记单元的起始页，这里按相邻页推一次（纯版面区间，不含任何内容判断）。
    us = data["units"]
    for i, u in enumerate(us):
        if u.get("printed_end"):
            continue
        if i + 1 < len(us) and us[i + 1].get("page"):
            u["printed_end"] = us[i + 1]["page"] - 1
        else:
            last = (u.get("lessons") or [{}])[-1]
            u["printed_end"] = last.get("printed_end") or last.get("page") or u.get("page")

    if not scan:
        foot = FOOT_TEXT
    else:
        foot = FOOT_SCAN
        if not any(u.get("goals") for u in data["units"]):
            foot += FOOT_SCAN_NOGOAL

    # 单元 id：outline 里没有 unit_id，按「册-单元号」补一个，让知识扩展卡能按同一个键挂
    for u in us:
        u.setdefault("unit_id", f"{book}-u{u.get('no')}")
    extras_n = attach_extra_cards(book, us)
    data.setdefault("stats", {})["extras"] = extras_n

    # 模板只认 outline 的字段；_src 只影响页面文案，不写回产物
    payload = dict(data, _src=meta.get("source_type", "text"))

    tpl = (TPL / "hist.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{EXTRA_JS}}", (TPL / "extra_cards.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE_TEXT}}", f"历史 {name}")
            .replace("{{BOOK_TITLE}}", f"历史 <em>{name}</em>")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2024 统编版")
            .replace("{{HOME_LABEL}}", "历史")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", name)
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 统编版")
            .replace("{{HOME_HREF}}", "../index.html")
            .replace("{{FOOT}}", foot))
    html = html.replace("{{DATA_JSON}}",
                        json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    st = dict(data["stats"])
    st["scan"] = scan
    return st


SHELF = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>历史 · 初中六册单元导航</title>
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
  .tag{{font-size:11.5px;color:#0f766e;background:#ecfdf5;border:1px solid #b6ead9;
        border-radius:6px;padding:0 6px}}
  footer{{max-width:960px;margin:0 auto;padding:0 16px 60px;color:var(--muted);font-size:13px}}
  .note{{margin-top:22px;background:var(--brand-soft);border:1px solid var(--brand-line);
         border-radius:12px;padding:14px 18px;font-size:13.5px;color:var(--brand-deep)}}
  .note b{{color:var(--brand-deep)}}
</style>
</head>
<body class="subj-hist">
<header>
  <h1>历史 <em>初中六册</em></h1>
  <p>人教 2024 统编版 · 中国历史七上 / 七下 / 八上 / 八下 · 世界历史九上 / 九下</p>
</header>
<main>
  <div class="grid">
{cards}
  </div>
  <div class="note">六册都从教材 PDF 抽：单元、课、印刷页码；上册三册带文本层，还抽到课内 13pt 楷体小标题（教材自己列的子目）
  与书末大事年表。历史不写「知识点」也不写「目标」—— 教材的颗粒就是<b>课 → 子目</b>，
  再往上拆（谁先谁后、哪条最重要）是教研判断，不是课本里有的东西。
  <br><b>下册三册（七下 / 八下 / 九下）源是扫描件</b>，没有文本层，改用目录页 OCR 定结构，
  只做到<b>课</b>，子目不抽：扫描件里子目与正文框高只差 3–5px，硬抽会把地图标注当小标题。
  页上已注明，不拿猜的东西充数。</div>
</main>
<footer><a href="../index.html">← 全站首页</a></footer>
</body>
</html>
"""

CARD = """    <a class="card" href="./{book}/index.html">
      <h2>{name}</h2>
      <p>{brief}</p>
      <div class="nums"><span><b>{units}</b>单元</span><span><b>{lessons}</b>课</span>
      {extra}</div>
    </a>"""


def build_shelf(rows: list[tuple[str, str, str, dict]]) -> None:
    cards = []
    for b, n, br, s in rows:
        extra = ('<span class="tag">扫描版 · 只到课</span>' if s.get("scan")
                 else f"<span><b>{s.get('subs', 0)}</b>子目</span>")
        cards.append(CARD.format(book=b, name=n, brief=esc(br), units=s.get("units", 0),
                                 lessons=s.get("lessons", 0), extra=extra))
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
            tail = "扫描版（子目未抽）" if st.get("scan") else f"子目 {st.get('subs', 0)}"
            print(f"{book}: 单元 {st['units']} · 课 {st['lessons']} · {tail}"
                  f" → output/web/hist/{book}/index.html")
    build_shelf(rows)
    print(f"册架 → output/web/hist/index.html（{len(rows)} 册）")


if __name__ == "__main__":
    main()
