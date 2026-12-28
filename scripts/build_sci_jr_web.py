"""初中理科（化学 / 物理 / 生物）与历史：出「一单元一页」的单元页 + 册桥。

与 `build_chn_jr_web.py` 同一套壳：

- `uN.html`：本单元目标（knowledge_index 的 goals，逐条）+ 本节清单（号、标题、页码、可点）
  （历史写「本单元 N 课」：整册连续课号，教材单位是课）
- `<book>-unit.html`：全册总览（每单元一张卡，链到 uN.html）

两者都用 `section_page.py` 的 `shell()` / `toc_for()`，左栏、顶栏、纸色、字号层级与节页一致；
节页顶栏「单元页 ↗」走 `section_page.unit_href()`，认的就是 `<uid>.html`，不用改渲染器。

与语文版的差别只有两处：
- 单元导语不读 outline.intro（理科派生数据里没有），改用单元目标 goals 第一条起的逐条清单；
- 没有内容拓展（addl-print）那一块，理科本轮不做练习纸。

用法：python scripts/build_sci_jr_web.py chem-g9a [chem-g9b phy-g8a hist-g7a ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import section_page as sp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DER = ROOT / "data" / "derived"
SEC = ROOT / "data" / "sections"

CARD_CSS = """
<style>
.uv-intro{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;margin:0 0 18px;color:var(--ink);font-size:15px;line-height:1.85}
.uv-intro p{margin:0}
.uv-goals{list-style:none;margin:0 0 18px;padding:0}
.uv-goals li{margin:0 0 8px;background:var(--card);border:1px solid var(--line);
  border-left:3px solid var(--blue);border-radius:10px;padding:10px 14px;
  color:var(--ink);font-size:14.5px;line-height:1.8}
.uv-goals .src{display:block;margin-top:4px;color:var(--sub);font-size:12.5px}
.uv-list{list-style:none;margin:0;padding:0}
.uv-list li{margin:0 0 8px}
.uv-list a{display:flex;align-items:baseline;gap:10px;text-decoration:none;
  background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;
  color:var(--ink)}
.uv-list a:hover{border-color:var(--blue);box-shadow:var(--shadow,0 2px 10px rgba(0,0,0,.06))}
.uv-list .n{font-variant-numeric:tabular-nums;color:var(--blue);font-weight:700;min-width:2.6em}
.uv-list .t{font-weight:600}
.uv-list .p{margin-left:auto;color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums}
.uv-list .uv-ch{margin:16px 0 0;color:var(--sub);font-size:13px;font-weight:700;
  letter-spacing:.02em}
.uv-list .uv-ch+.uv-ch{margin-top:8px}
.uv-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.uv-card{display:block;text-decoration:none;background:var(--card);border:1px solid var(--line);
  border-radius:12px;padding:16px 18px;color:var(--ink)}
.uv-card:hover{border-color:var(--blue)}
.uv-card b{display:block;font-size:16px;margin-bottom:6px;color:var(--blue)}
.uv-card .d{color:var(--sub);font-size:13.5px;line-height:1.7;margin-bottom:8px}
.uv-card .m{color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums}
</style>
"""


def esc(s) -> str:
    return sp.e(str(s or ""))


def pages_txt(a, b) -> str:
    return f"教材 p{a}" + (f"–{b}" if b and b != a else "")


def build(book_id: str) -> None:
    subj = book_id.split("-")[0]
    # 教材单位：历史整册连续课号，写「课」；理科章下是「节」
    WORD = "课" if subj == "hist" else "节"
    # 生物是三层（单元 → 章 → 节）：单元页的清单要按章分段，项目/单元小结在标题前标出来
    BIO = subj == "bio"
    book = json.loads((SEC / f"{book_id}.json").read_text(encoding="utf-8"))
    link = json.loads((DER / subj / book_id / "section_links.json").read_text(encoding="utf-8"))
    ki = json.loads((DER / subj / book_id / "knowledge_index.json").read_text(encoding="utf-8"))
    ki_units = {u["unit_id"]: u for u in ki.get("units", [])}

    patch = book.get("patch") or "prim_section.css"
    # 节页那套把通用壳落成同目录 _base.css 再 link（section_page.build 写盘）；
    # 单元页/册桥只加自己的一段 CARD_CSS（带 <style>），别把 css_for() 的裸 CSS 塞进 @@CSS@@。
    css = ('<link rel="stylesheet" href="../_base.css">'
           f'<style>{sp.css_for(patch)}</style>' + CARD_CSS)
    out_dir = ROOT / book["out_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    units = link.get("units") or {}
    # 单元顺序按 knowledge_index 的教材顺序，别按字符串排（u10 会排到 u1 前头）
    order = [u["unit_id"] for u in ki.get("units", []) if u["unit_id"] in units]
    stats_secs = len(book["sections"])
    stats_pages = sum(1 for s in book["sections"] for b in s.get("blocks") or []
                      if b.get("kind") == "fig")

    # 生物：节号前两段（4.6）就是章；章名只能从节页 footer「单元 · 第X章 … · 标题」里取，
    # section_links 不带章这一层。
    ch_of: dict[str, str] = {}
    if BIO:
        for s in book["sections"]:
            parts = (s.get("footer") or "").split(" · ")
            if len(parts) >= 2:
                ch_of[s["no"]] = parts[1]
    n_sec = (lambda ss: sum(1 for s in ss
                            if not re.search(r"\.(?:r|p\d+)$", s["no"]))) if BIO else len

    for uid in order:
        u = units[uid]
        rows = []
        last_ch = None
        for s in u["sections"]:
            extra = pages_txt(*s["pages"]) if s.get("pages") else ""
            title = s["title"]
            if BIO:
                key = s["no"].rsplit(".", 1)[0]
                ch = ch_of.get(s["no"]) or ""
                if ch and key != last_ch:
                    rows.append(f'<li class="uv-ch">{esc(ch)}</li>')
                    last_ch = key
                if re.search(r"\.p\d+$", s["no"]):
                    title = f"综合实践项目 · {title}"
            rows.append(
                f'<li><a href="{s["href"]}"><span class="n">{esc(s["no"])}</span>'
                f'<span class="t">{esc(title)}</span>'
                f'<span class="p">{esc(extra)}</span></a></li>')
        goals = (ki_units.get(uid) or {}).get("goals") or []
        g_items = "".join(
            f'<li>{esc(g.get("text"))}<span class="src">'
            f'{esc(g.get("from") or "")}</span></li>' for g in goals if g.get("text"))
        body = ''
        if g_items:
            body += f'<h2>本单元要求 · {len(goals)} 条</h2><ol class="uv-goals">{g_items}</ol>'
        if BIO:
            # 章数只数带章前缀的条目：单元小结（4.r）没有章，算进来每单元都会多一章
            n_ch = len({s["no"].rsplit(".", 1)[0] for s in u["sections"]
                        if not s["no"].endswith(".r")})
            head = f'本单元 {n_ch} 章 · {n_sec(u["sections"])} 节'
        else:
            head = f'本单元 {len(rows)} {WORD}'
        body += (f'<h2>{head}</h2><ol class="uv-list">{"".join(rows)}</ol>')
        body += (f'<p class="sec-meta">全册共 {len(order)} 单元 · {stats_secs} {WORD} · '
                 f'{stats_pages} 页整页图 · <a href="{book_id}-unit.html">回全册总览</a></p>')
        fname = f"{uid}.html"
        page = sp.shell(
            home_href=book.get("home_href", "#"), home_label=book["home_label"],
            book_label=book["book_label"], chapter_label=u["name"],
            sec_label=u["name"], sec_no="", sec_title=u["name"],
            meta=f'{book["book_label"]} · {pages_txt(u["pages"]["printed_start"], u["pages"]["printed_end"])}',
            toc=sp.toc_for(book, fname), body=body,
            footer=book.get("footer", ""), nav="", chapter_href="",
        ).replace("@@CSS@@", css)
        (out_dir / fname).write_text(page, encoding="utf-8")

    # 册桥：全册总览
    cards = []
    for uid in order:
        u = units[uid]
        goals = (ki_units.get(uid) or {}).get("goals") or []
        lead = (goals[0].get("text") or "") if goals else ""
        lead = (lead[:78] + "…") if len(lead) > 78 else lead
        if BIO:
            m_txt = (f'{len({s["no"].rsplit(".", 1)[0] for s in u["sections"] if not s["no"].endswith(".r")})} 章 · '
                     f'{n_sec(u["sections"])} 节')
        else:
            m_txt = f'{len(u["sections"])} {WORD}'
        cards.append(
            f'<a class="uv-card" href="{uid}.html"><b>{esc(u["name"])}</b>'
            f'<div class="d">{esc(lead) or "—"}</div>'
            f'<div class="m">{esc(m_txt)} · '
            f'{esc(pages_txt(u["pages"]["printed_start"], u["pages"]["printed_end"]))}</div></a>')
    if BIO:
        intro_cnt = f'{len(order)} 个单元 · {sum(len(units[i]["sections"]) for i in order)} 条'
    else:
        intro_cnt = f'{len(order)} 个单元 · {stats_secs} {WORD}'
    body = (f'<div class="uv-intro"><p>{esc(book["book_label"])}：{intro_cnt} · '
            f'{stats_pages} 页整页还原。点单元进单元页，再点{WORD}名看教材原页。</p></div>'
            f'<div class="uv-grid">{"".join(cards)}</div>')
    fname = f"{book_id}-unit.html"
    page = sp.shell(
        home_href=book.get("home_href", "#"), home_label=book["home_label"],
        book_label=book["book_label"], chapter_label="全册总览",
        sec_label="全册总览", sec_no="", sec_title="全册总览",
        meta=f'{book["book_label"]} · {len(order)} 单元 · {stats_secs} {WORD}',
        toc=sp.toc_for(book, fname), body=body,
        footer=book.get("footer", ""), nav="", chapter_href="",
    ).replace("@@CSS@@", css)
    (out_dir / fname).write_text(page, encoding="utf-8")

    print(f"{book_id}: 单元页 {len(order)} 张 + 册桥 1 张 → {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    for b in sys.argv[1:]:
        build(b)
