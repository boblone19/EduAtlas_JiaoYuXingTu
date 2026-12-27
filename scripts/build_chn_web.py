# -*- coding: utf-8 -*-
"""语文：把「一册一页」的老册页改造成节页体系的两个出口。

  · <book>/<book>-unit.html   册桥：册架/首页进来的书级入口（等同数学的 <book>-unit.html）
  · <book>/uN.html            一单元一页：打开就停在那个单元的第一课

改造只做三件事，不动老页的数据与渲染逻辑（5 个扩展页签原样保留）：
  1. 左栏 <nav class="units" id="units"> 换成节页体系那份静态目录（组=单元，项=课，链接直达节页）；
     同时注入 window.__SIDE_STATIC=1，让老页的 SideNav 不再画第二套目录（源码里加了守卫）。
  2. 注入 window.__DEF_L=<本单元第一课>，让 currentLessonId() 在该单元开屏落位（不靠 ?u= / ?l=）。
  3. 页内切课链接 index.html?l= 改指 <book>-unit.html?l=（老 index.html 删掉后不落空）。

用法：
    python scripts/build_chn_web.py chn-g1a
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates"
SRC = ROOT / "output" / "web" / "chn"           # 老册页在这里（改造完即可删 index.html）
# 新出口与节页同目录：小学 prim/chn/<book>/，初中 jr/chn/<book>/（与数学同一套分段口径）
OUT_WEB = ROOT / "output" / "web" / "prim" / "chn"
OUT_WEB_JR = ROOT / "output" / "web" / "jr" / "chn"


def out_dir_of(book: str) -> Path:
    return (OUT_WEB_JR if book.split("-g")[1][0] in "789" else OUT_WEB) / book
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"

_SIDE_HOLE = ('  function renderSide(curId) {\n    var host = $("#units");')
_SIDE_PATCH = ('  function renderSide(curId) {\n'
               '    if (window.__SIDE_STATIC) return;   /* 节页体系：左栏由构建器静态给出 */\n'
               '    var host = $("#units");')
_DEF_OLD = "    return m ? decodeURIComponent(m[1]) : (D.lessonOrder || [])[0];"
_DEF_NEW = ("    return m ? decodeURIComponent(m[1]) : "
            "(window.__DEF_L || (D.lessonOrder || [])[0]);")

UNIT_TOC_SKIN = """<style>
/* 单元页/册桥对齐节页壳层：纸色、版心、白卡、左栏宽度、字体层级都取节页那一套取值，
   从节页点回单元页时底色、卡片、左栏位置都不跳。色号与节页同一组（--blue #0b63b6）。 */
:root{--paper:#f6f6f8;--paper-2:#fbfbfc;--card:#fff;--ink:#1b1b1f;--muted:#7a7a82;
--sub:#6a6a72;--mute:#9a9aa2;--blue:#0b63b6;--brand:#0b63b6;--brand-soft:#eef4fb;
--line:#e3e3e8;--line-soft:#f0f0f3;--dim:#a0a0a8;--radius:3px;
--shadow:0 1px 2px rgba(27,27,31,.06)}
html,body{background-image:none;background:#f6f6f8}
body{font-family:"Songti SC","Source Han Serif SC",SimSun,serif}
.book-head .in{max-width:1240px;margin:0 auto;padding:12px 28px;display:flex;
  align-items:baseline;flex-wrap:nowrap;gap:14px}
.book-head .right{display:none}
.book-head .bh-side{margin-left:auto}
/* 老册页顶栏那个「错题 N 道」气泡在节页上没有；单元页/册桥留它会让两页之间跳一下，
   功能入口在「玩一玩 / 内容拓展」里本来就到得了，这里直接收掉 */
.wb-slot{display:none}
main.layout{max-width:1240px;margin:0 auto;padding:18px 28px 90px;
  grid-template-columns:212px minmax(0,1fr);gap:44px;align-items:start}
.layout .toc{position:sticky;top:16px;padding-top:0;display:block;flex-wrap:nowrap;gap:0;
  font-family:"Microsoft YaHei",sans-serif;width:auto}
/* 左栏：与节页那份 .toc 同一外观——组头是灰字小标、课是行，不要白卡描边 */
.layout .toc .grp,.layout .toc details,.layout .toc summary,
.layout .toc .grp>summary{background:transparent;border:0;border-radius:0;box-shadow:none}
.layout .toc summary{padding:0}
/* 老册页遗留的左栏排版要整条压掉，否则组头会变成「◎ 粗蓝大标 + 课数折行」，
   与节页的单行灰字小标不是一回事（节页取值见 section_page.css 的 .toc .ch）。
   .grp 的 font/color/◎ 前缀、.ch 的 width:100% 折行、.ch-mark 的点形状都在此复位。 */
.layout .toc .grp{display:block;clear:none;margin:0 0 10px;text-indent:0;
  font-family:"Microsoft YaHei",sans-serif;font-size:12px;font-weight:400;color:inherit}
.layout .toc .grp::before{content:none;display:none;margin:0}
.layout .toc .grp>summary{display:flex;align-items:baseline;justify-content:space-between;
  gap:8px;list-style:none;cursor:pointer}
.layout .toc .grp>summary::-webkit-details-marker{display:none}
.layout .toc .ch{display:flex;flex-direction:row;width:auto;align-items:baseline;
  justify-content:space-between;gap:8px;min-width:0;padding:0;border:0;background:transparent;
  border-radius:0;font-size:12px;font-weight:400;color:var(--mute);letter-spacing:.06em;
  margin:0 0 10px;line-height:1.45}
.layout .toc .ch.cur{color:var(--ink)}
.layout .toc .ch-label{flex:1 1 auto;min-width:0}
.layout .toc .ch em{font-style:normal;color:#c3c3cb;flex:0 0 auto;white-space:nowrap;
  font-size:inherit;line-height:inherit}
.layout .toc .ch-mark{flex:0 0 auto;width:10px;color:#c3c3cb;font-size:12px;line-height:1.45}
.layout .toc .ch-mark::before{content:"\u25B8";display:inline-block;
  transition:transform .16s ease}
.layout .toc .grp[open] .ch-mark::before{transform:rotate(90deg)}
.layout .toc .ubody{display:none}
.layout .toc .grp[open] .ubody{display:block}
.layout .toc a{display:block;font-size:14px;color:#4a4a52;padding:7px 10px 7px 12px;
  border-radius:6px;border-left:2px solid transparent;line-height:1.5;text-decoration:none}
.layout .toc a:hover{background:#eeeef2;color:var(--ink)}
.layout .toc a.on{background:#fff;color:var(--blue);border-left-color:var(--blue);
  font-weight:600;box-shadow:0 1px 3px rgba(0,0,0,.05)}
.layout .toc a .n{color:#a9a9b3;font-family:"Times New Roman",serif;margin-right:7px;
  font-size:13px}
.layout .toc a.on .n{color:var(--blue)}
/* 正文卡与节页 article 同宽同内边距 */
.lesson-stage{background:var(--card);border:1px solid var(--line);border-radius:3px;
  box-shadow:var(--shadow);padding:38px 46px 44px;margin:0;max-width:900px;min-height:0}
#l-title{font-family:"Microsoft YaHei",sans-serif;color:var(--blue);font-size:27px;
  font-weight:600;margin:0 0 6px}
/* 课号与标题同色同号：节页的「6.3 荷叶圆圆」是整行蓝，单元页老样式把课号单独做灰，
   两边来回点时标题会忽然变两截颜色 */
#l-title span,#l-title em{color:inherit;font-weight:inherit;font-size:inherit;
  font-family:inherit}
#l-sub{font-family:"Microsoft YaHei",sans-serif;color:#a0a0a8;font-size:12.5px}
.tabs button{font-family:"Microsoft YaHei",sans-serif}
</style>"""


def esc(s) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def sections_toc(book: str, cur_uid: str) -> str:
    """节页那一份左栏：组 = 单元，项 = 课（href 就是节页文件名）。"""
    data = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))
    s2u = json.loads((DER / book / "section_links.json").read_text(encoding="utf-8"))["section_to_unit"]
    out = []
    for g in data["toc"]:
        em = f'<em>\u3000{esc(g["em"])}</em>' if g.get("em") else ""
        cur = any(s2u.get(it.get("no")) == cur_uid for it in g["items"])
        head = (f'<summary class="{"ch cur" if cur else "ch"}"><span class="ch-mark" aria-hidden="true"></span>'
                f'<span class="ch-label">{esc(g["ch"])}</span>{em}</summary>')
        links = "".join(f'<a href="{esc(it["href"])}"><span class="n">{esc(it["no"])}</span>'
                        f'{esc(it["title"])}</a>' for it in g["items"])
        op = " open" if cur else ""
        out.append(f'<details class="grp{op}"{op}>{head}<div class="ubody">{links}</div></details>')
    return '<nav class="toc" id="units">' + "".join(out) + "</nav>"


def lesson_ids(book: str) -> dict:
    """{(unit_id, 课序): lesson_id} —— 同一单元内按顺序对齐；附录不是课时，KI 里没有那几课。"""
    ki = json.loads((DER / book / "knowledge_index.json").read_text(encoding="utf-8"))
    toc = json.loads((DER / book / "toc.json").read_text(encoding="utf-8"))
    ki_by_unit = {}
    for l in ki["lessons"]:
        ki_by_unit.setdefault(l["unit_id"], []).append(l["lesson_id"])
    out = {}
    for gi, g in enumerate(toc, 1):
        ids = ki_by_unit.get(f"u{gi}") or []
        for k in range(1, len(g["lessons"]) + 1):
            if k <= len(ids):
                out[(f"u{gi}", k)] = ids[k - 1]
    return out


def build_book(book: str) -> None:
    old_p = SRC / book / "index.html"
    if not old_p.exists():
        raise SystemExit(f"老册页不在：{old_p}")
    html = old_p.read_text(encoding="utf-8")
    for hole in (_SIDE_HOLE, _DEF_OLD):
        if hole not in html:
            raise SystemExit(f"注入孔没找到（老页已变）：{hole[:40]}")
    h = html.replace(_SIDE_HOLE, _SIDE_PATCH).replace(_DEF_OLD, _DEF_NEW)
    # 页内切课指向册桥（index.html 稍后退役）
    h = h.replace("index.html?", f"{book}-unit.html?")
    # 位置从 chn/<book>/ 搬到 prim/chn/<book>/：多一层，回册架要三段
    # 面包屑指新首页的语文页签（`#books-chn` 由首页 JS 认，直接把页签翻到语文），
    # 不再指 `chn/index.html` 那套旧册架——它待退役，且旧路径的段数也不对。
    h = h.replace('href="../index.html"', 'href="../../../index.html#books-chn"')

    data = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))
    # 「一年级上册」这一小截：数据里的版别标签去掉版别头即是
    short = str(data.get("book_label") or "").split("·")[-1].strip()
    ids = lesson_ids(book)
    # 课号（1.1 这一列）：节页 h1 都带号，单元页标题也要带，否则两页标题口径不一
    no_of = {}
    for gi, g in enumerate(data["toc"], 1):
        for k, it in enumerate(g["items"], 1):
            lid = ids.get((f"u{gi}", k))
            if lid:
                no_of[lid] = it["no"]
    out_dir = out_dir_of(book)
    out_dir.mkdir(parents=True, exist_ok=True)
    toc_css = (TPL / "section_toc.css").read_text(encoding="utf-8")

    def make(fname: str, cur_uid: str, def_lesson: str) -> Path:
        body = h
        # 面包屑与节页同口径：品牌（小学语文）/ 版别·册（人教版 · 一年级上册）/ 当前单元
        cur_name = next((g["ch"] for gi, g in enumerate(data["toc"], 1)
                         if f"u{gi}" == cur_uid), "本册导航")
        # 品牌名：老页是「语文」，节页是「小学语文」——只换文字不动 href（href 已在上一步重写过）
        body = re.sub(r'(<b class="home"><a href="[^"]*">)语文(</a></b>)',
                      lambda m: m.group(1) + esc(data.get("home_label") or "小学语文") + m.group(2),
                      body, count=1)
        body = body.replace('<span class="book">' + esc(short) + '</span>',
                            f'<span class="book">{esc(data.get("book_label") or BOOK_SHORT[book])}</span>')
        body = body.replace('<span class="cur">语文 ' + esc(short) + '</span>',
                            f'<span class="cur">{esc(cur_name)}</span>')
        body = body.replace('<nav class="units" id="units"></nav>', sections_toc(book, cur_uid))
        no = no_of.get(def_lesson, "")
        num_css = (f"<style>#l-title::before{{content:\"{no} \";color:var(--blue);}}#l-title>span{{}}</style>"
                   if no else "")
        inject = ("<style>" + toc_css + "</style>" + UNIT_TOC_SKIN + num_css
                  + "<script>window.__SIDE_STATIC=1;"
                  + f'window.__DEF_L={json.dumps(def_lesson)};</script>')
        body = body.replace("</head>", inject + "</head>", 1)
        p = out_dir / fname
        p.write_text(body, encoding="utf-8")
        return p

    # 册桥：首单元第一课
    first = ""
    for g in data["toc"]:
        if g["items"]:
            first = ids.get(("u1", 1), "")
            break
    make(f"{book}-unit.html", "", first)

    # 一单元一页
    made = []
    for gi, g in enumerate(data["toc"], 1):
        uid = f"u{gi}"
        def_l = ids.get((uid, 1), first)
        made.append(make(f"{uid}.html", uid, def_l))
    print(f"{book}: 册桥 1 + 单元页 {len(made)}")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["chn-g1a"]:
        build_book(b)
