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
sys.path.insert(0, str(Path(__file__).resolve().parent))
from section_page import addl_map_of, group_legacy  # noqa: E402  签的讲数与节页同一份来源

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates"
SRC = ROOT / "output" / "web" / "chn"           # 老册页在这里（已随 D-547 系列退役删除，见 refresh()）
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
--shadow:0 1px 2px rgba(27,27,31,.06);
/* 「内容拓展」这一对名字的绿：与节页 section_page.css 的 :root 同值。
   单元页只注入 section_toc.css，不注入节页那份大 CSS，不在这里补一遍小签就是透明的 */
--green-soft:#e8f2f0;--green-tag:#c3ddd7;--green-ink:#1f5d52}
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
/* 行尾「拓展 N」小签：section_toc.css 那份规则与本文件上面这排 `.layout .toc a`
   特异性相同，会被后出现的 padding / border-left 复位吃掉；这里补一条更具体的，
   让单元页与节页的签长得一模一样（尺寸、绿、圆角都取同一组取值）。 */
.layout .toc .toc-row>a.toc-adn{display:inline-flex;flex:0 0 auto;align-items:center;gap:3px;
  margin:3px 2px 3px auto;padding:0 7px;font-size:11.5px;font-weight:600;line-height:1.75;
  color:var(--green-ink);background:var(--green-soft);border:1px solid var(--green-tag);
  border-radius:999px;white-space:nowrap}
.layout .toc .toc-row>a.toc-adn:hover{background:var(--green-ink);border-color:var(--green-ink);
  color:#fff}
.layout .toc .toc-row>a.toc-adn b{font-family:"Times New Roman",serif;font-size:12.5px}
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
/* 右栏页签分两类：学一学 / 想一想 / 玩一玩 / 辨一辨 是教材本体，保持灰底那套不动；
   「内容拓展」（课外专项练习，D-265/D-274）换成绿、「知识扩展」（课本知识卡，D-273）
   换成紫——与左栏行尾小签同一对颜色，一眼看出这两枚不是教材内容、是课后选修。
   选中时整枚反色，仍看得出属于同一类。 */
#l-tabs button[data-tab="addl"]{color:var(--green-ink);background:var(--green-soft);
  box-shadow:inset 0 0 0 1px var(--green-tag)}
#l-tabs button[data-tab="addl"]:hover{background:var(--green-tag)}
#l-tabs button[data-tab="addl"].on{background:var(--green-ink);color:#fff;box-shadow:none}
#l-tabs button[data-tab="ex"]{color:#6d55a8;background:#efe9fb;
  box-shadow:inset 0 0 0 1px #ddd0f2}
#l-tabs button[data-tab="ex"]:hover{background:#e3d8f7}
#l-tabs button[data-tab="ex"].on{background:#6d55a8;color:#fff;box-shadow:none}
/* 窄屏：上面 main.layout 的 212px 双列写在注入块里、位置最靠后，会把老册页原本的
   单列媒体查询压掉——520px 宽时会撑出约 146px 横向滚动，行尾签也被挤出视口。
   这里按节页的窄屏口径补回来：左栏并到正文上方、目录横排折行，当前单元自动展开。 */
@media (max-width:1080px){
  main.layout{grid-template-columns:1fr;gap:0;padding:12px 16px 70px}
  .layout .toc{position:static;top:auto;display:flex;flex-wrap:wrap;gap:4px 6px;padding:0 0 6px}
  .layout .toc .grp{margin:0 0 4px;flex:0 0 100%}
  .layout .toc .grp>.ubody{flex:0 0 100%}
}
</style>"""


def head_inject(toc_css: str, def_lesson: str, no: str, lno: dict) -> str:
    """</head> 前那段注入：左栏 CSS + 单元页皮肤 + 开屏课 + 课号表。

    课号（标题前那个「5.1」）原来写死成开屏课那一个：从别处带 ?l= 切进来时，
    左栏跳到那一课、标题却还挂着 0.1（「0.1 秋天」）。这里把课号表交给页面，
    进来后按 ?l= 重设 --lno；没有 ?l= 就还落开屏课那一个。
    """
    num_css = (f'<style>#l-title::before{{content:var(--lno,"{no} ");color:var(--blue)}}'
               f'#l-title>span{{}}</style>') if no else ""
    js = ("<script>window.__SIDE_STATIC=1;"
          f"window.__DEF_L={json.dumps(def_lesson)};"
          f"window.__LNO={json.dumps(lno, ensure_ascii=False)};</script>"
          + '<script>(function(){var M=window.__LNO||{},d=window.__DEF_L||"";'
            'function ap(){var m=/[?&]l=([^&]*)/.exec(location.search);'
            'var no=M[m?decodeURIComponent(m[1]):d]||"";'
            'try{document.documentElement.style.setProperty("--lno",'
            'no?\'"\'+no+\' "\':"none")}catch(e){}}'
            'ap();document.addEventListener("DOMContentLoaded",ap);})();</script>')
    return "<style>" + toc_css + "</style>" + UNIT_TOC_SKIN + num_css + js


def esc(s) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def sections_toc(book: str, cur_uid: str, addl: dict | None = None) -> str:
    """节页那一份左栏：组 = 单元，项 = 课（href 就是节页文件名）。

    有内容拓展练习纸的课在行尾挂「拓展 N」小签（点开直接看那一课），组头再报该单元
    合计——签的讲数取自 section_page.addl_map_of()，与节页左栏同一份，不各算一次。
    """
    data = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))
    addl = addl if addl is not None else addl_map_of(data)
    s2u = json.loads((DER / book / "section_links.json").read_text(encoding="utf-8"))["section_to_unit"]
    out = []
    for g in data["toc"]:
        em = f'<em>\u3000{esc(g["em"])}</em>' if g.get("em") else ""
        cur = any(s2u.get(it.get("no")) == cur_uid for it in g["items"])
        adn = sum((addl.get(it.get("no") or "") or {}).get("n", 0) for it in g["items"])
        adt = (f'<i class="ch-ad" title="这一单元共 {adn} 讲内容拓展练习纸">拓展 {adn}</i>'
               if adn else "")
        head = (f'<summary class="{"ch cur" if cur else "ch"}"><span class="ch-mark" aria-hidden="true"></span>'
                f'<span class="ch-label">{esc(g["ch"])}</span>{adt}{em}</summary>')
        links = ""
        for it in group_legacy(g["items"]):
            row = (f'<a href="{esc(it["href"])}"><span class="n">{esc(it["no"])}</span>'
                   f'{esc(it["title"])}</a>')
            ad = addl.get(it.get("no") or "")
            if ad:
                # 签是可点的第二枚链接：直接开那一课的练习纸（?v=sec 进「按课」那套目录）
                base = (ad["src"] or "addl-print.html").split("#")[0]
                frag = ad.get("frag") or ""
                ahref = base + "?v=sec" + (("#" + frag) if frag else "")
                row = (f'<div class="toc-row">{row}'
                       f'<a class="toc-adn" href="{esc(ahref)}" target="_blank" rel="noopener"'
                       f' title="这一课挂 {ad["n"]} 讲内容拓展练习纸，点开直接看那一课">'
                       f'拓展<b>{ad["n"]}</b></a></div>')
            kids = it.get("legacy_children") or []
            if kids:
                sub = "".join(
                    f'<a href="{esc(kd["href"])}"><span class="n">{esc(kd["no"])}</span>'
                    f'{esc(kd["title"])}</a>' for kd in kids)
                row = (f'<div class="toc-item has-leg">{row}'
                       f'<details class="leg"><summary class="leg-tog"'
                       f' title="旧版对照（参考），点开或收起"></summary>'
                       f'<div class="leg-sub">{sub}</div></details></div>')
            links += row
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
    addl = addl_map_of(data)   # 左栏行尾「拓展 N」小签：与节页同一份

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
        body = body.replace('<nav class="units" id="units"></nav>', sections_toc(book, cur_uid, addl))
        no = no_of.get(def_lesson, "")
        inject = head_inject(toc_css, def_lesson, no, no_of)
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


NAV_RE = re.compile(r'<nav class="toc" id="units">.*?</nav>', re.S)
# 注入块从 section_toc.css 那段注释起，到 </head> 为止（块里现在有两个 <script>，
# 不能再用「到第一个 </script>」当结束点，否则会截掉后半个块）
INJ_RE = re.compile(r'<style>/\* 左栏目录.*?(?=</head>)', re.S)
FOOT_OLD = "带「拓展」页签的课"
FOOT_NEW = "带绿色「内容拓展」页签（左栏同名小签）的课"


def refresh(book: str) -> None:
    """老册页已退役（output/web/chn 已删），unit 页改不动源头，就地重刷三块静态件。

      · 左栏 <nav class="toc"> 整块重出：签与节页同一份 addl_map_of()，讲数永远同数；
      · </head> 前那段注入（section_toc.css + UNIT_TOC_SKIN + 开屏课）重出；
      · 页脚那句「带『拓展』页签」改成与新签一致的说法（绿页签 / 左栏同名小签）。

    开屏课（window.__DEF_L）原样保留：目录里哪个组 open、哪个组 cur 仍按它算，
    册桥页不开任何组、单元页 uN 开第 N 组。
    """
    data = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))
    addl = addl_map_of(data)
    ids = lesson_ids(book)
    no_of = {}
    for gi, g in enumerate(data["toc"], 1):
        for k, it in enumerate(g["items"], 1):
            lid = ids.get((f"u{gi}", k))
            if lid:
                no_of[lid] = it["no"]
    toc_css = (TPL / "section_toc.css").read_text(encoding="utf-8")
    out_dir = out_dir_of(book)
    pages = sorted(p for p in out_dir.glob("*.html")
                   if p.name == f"{book}-unit.html" or re.fullmatch(r"u\d+\.html", p.name))
    if not pages:
        raise SystemExit(f"没有 unit/册桥页可刷：{out_dir}")
    n = 0
    for p in pages:
        body = p.read_text(encoding="utf-8")
        if not INJ_RE.search(body) or not NAV_RE.search(body):
            raise SystemExit(f"注入孔/目录块没找到（页已变）：{p.name}")
        m = re.search(r'window\.__DEF_L="([^"]*)"', body)
        def_l = m.group(1) if m else ""
        cur_uid = "" if p.name == f"{book}-unit.html" else p.stem
        inject = head_inject(toc_css, def_l, no_of.get(def_l, ""), no_of)
        new = NAV_RE.sub(lambda _: sections_toc(book, cur_uid, addl), body, count=1)
        new = INJ_RE.sub(lambda _: inject, new, count=1)
        new = new.replace(FOOT_OLD, FOOT_NEW)
        if new == body:      # 幂等：已经是这一版（重跑不该算错）
            n += 1
            continue
        p.write_text(new, encoding="utf-8", newline="\n")
        n += 1
    print(f"{book}: 刷 {n} 页（册桥 1 + 单元页 {n - 1}）")


if __name__ == "__main__":
    args = sys.argv[1:]
    do_ref = "--refresh" in args
    run = (refresh if do_ref else build_book)
    for b in [a for a in args if not a.startswith("--")] or ["chn-g1a"]:
        run(b)
