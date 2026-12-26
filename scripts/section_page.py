# -*- coding: utf-8 -*-
"""教材节页通用渲染器：把 data/sections/<book>.json 的块列表渲染成一节一页的教材页。

用法
    python scripts/section_page.py math-g3a          # 出该册已写好的全部节
    python scripts/section_page.py math-g3a 3.1      # 只出一节

分层（这是整套模板的核心，改动前先读 docs/section-page-template.md）
    内容层  data/sections/<book>.json   只写「书上印了什么」：段落、栏目、例题、图、页码。
                                        不含任何类名、色号、字号。
    页面层  本文件                      块 → 骨架；只认语义件（段落/栏目/例题/图），不认学科。
    样式层  web/templates/section_page.css（通用壳）+ <学科>_section.css（学科补丁）
    接入新学科 = 选一个 patch + 定栏目标签名，内容层与渲染器都不用动。
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "web/templates"
SHELL = "section_page.css"

# 学科 → 补丁层。补丁层只写"本科教材跟别科不一样"的那几条，色号不许写在补丁里。
PATCHES = {
    "math.prim": "prim_section.css",     # 小学数学
    "math.jhs": "prim_section.css",      # 初中数学（课本规格与小学同档，沿用）
    "math.hs": "hs_section.css",         # 高中数学（现有 45 节页的基准外观）
    "chn.prim": "prim_section.css",      # 小学语文（整页还原，与小学数学同档）
    "chn.jhs": "prim_section.css",       # 初中语文（同上）
    "chn.hs": "chn_hs_section.css",      # 高中语文（待拆成补丁层，见文档"未完成"）
}


def subj_seg(book: dict) -> str:
    """subject_stage（math.prim / chn.jhs）→ 落盘分段 prim|jr。"""
    return "jr" if book.get("subject_stage", "").endswith(".jhs") else "prim"


def subj_name(book: dict) -> str:
    """subject_stage → 学科目录名（math / chn / en / …）。"""
    return (book.get("subject_stage") or "math.prim").split(".")[0]


def derived_dir(book: dict) -> Path:
    """派生数据目录：data/derived/<学科>/<册>。学科、学段都不写死。"""
    return ROOT / "data" / "derived" / subj_name(book) / book["book_id"]


def css_for(patch: str) -> str:
    """通用壳 + 左栏目录 + 学科补丁。顺序不可颠倒：壳定 tokens 与通用件，补丁只做覆盖。
    左栏（section_toc.css）单独一份：单元页 prim/<uid>.html 也注入同一份，两处左栏不会跳。"""
    return "\n".join((TPL / p).read_text(encoding="utf-8")
                     for p in (SHELL, "section_toc.css", patch))


def e(s: str) -> str:
    return html.escape(s or "", quote=False)


# ── 语义件 ──────────────────────────────────────────────────────────────────
def p_(d):        return f'<p>{d["html"]}</p>'
def sub(d):       return f'<p class="sub">{d["html"]}</p>'
def h2(d):        return f'<h2 class="sub"><span class="num">{e(d["num"])}</span>{e(d["text"])}</h2>'
def sg(d):        return f'<p class="side">{d["html"]}</p>'


def box(d):
    return f'<div class="box {d["box"]}"><div class="tag">{e(d["tag"])}</div>\n{d["html"]}\n</div>'


def concl(d):     return f'<div class="concl">{d["text"]}</div>'


def example(d):
    return (f'<div class="example"><p><span class="no">{e(d["no"])}</span>'
            f'<span class="stem">{d["stem"]}</span></p></div>')


def hint(d):      return f'<p class="hint">{d["html"]}</p>'
def sol(d):       return f'<p class="sol">{d["html"]}</p>'


def fig(d):
    """插图。width 三选一，按优先级：wpt（教材原宽，pt）> w（宽度档 70/80/86/92/98）> 不设（满栏）。

    wpt 是给「按原书比例还原」用的：教材正文栏宽 420pt（人教版小学 522pt 页、左右各留 50pt 边），
    所以 380pt 的整栏插图就是 90%。这样插图大小跟着教材走，不必每张去挑宽度档。

    语文册另有「文本层」：整页图是像素，文字检索不到；`_TL` 里有这一页时在图上面叠一层
    透明可选的文字（见 `text_layer`），视觉不变，选中、Ctrl+F、读屏都能拿到原文字。
    """
    if d.get("wpt"):
        style = f' style="width:{max(18, min(100, round(d["wpt"] / 4.2)))}%"'
        cls = "fig"
    else:
        style = ""
        cls = "fig w%d" % d["w"] if d.get("w") else "fig"
    if d.get("card"):
        cls += " card"
    tl = text_layer(d.get("alt", ""))
    if tl:
        cls += " has-tl"
        cap = f"\n<p class=\"figcap\">{d['cap']}</p>" if d.get("cap") else ""
        return (f'<figure class="{cls}"><img src="{d["src"]}" alt="{e(d.get("alt", ""))}"{style}>'
                f'{tl}</figure>{cap}')
    cap = f'\n<p class="figcap">{d["cap"]}</p>' if d.get("cap") else ""
    return (f'<figure class="{cls}"><img src="{d["src"]}" alt="{e(d.get("alt", ""))}"{style}>'
            f'</figure>{cap}')


def figrow(d):
    cells = "".join(f'<figure><img src="{s}" alt=""></figure>' for s in d["srcs"])
    sub_ = ""
    if d.get("caps"):
        sub_ = '<p class="subrow">' + "".join(f"<span>{c}</span>" for c in d["caps"]) + "</p>"
    return f'<div class="figrow">{cells}</div>{sub_}'


def note(d):
    return f'<aside class="note"><b>{e(d["b"])}</b>{d["html"]}</aside>'


# ── 文本层（语文整页图的「PDF 式」可选文字） ────────────────────────────────
# 数据来自 scripts/gen_chn_textlayer.py：按页给出每段文字的相对位置（相对教材正文裁切框）。
# 这里只负责把它铺成绝对定位的透明文字，视觉上完全不挡图。
_TL = {"pages": {}, "on": False}

TL_CSS = """
/* ===== 文本层：整页图上叠一层透明可选文字 =====
   位置与字号都是相对页宽高的比例（字号用 cqh，容器就是这层本身），
   所以图片随版心缩放时文字跟着缩放，不需要 JS 重算。 */
figure.has-tl{position:relative}
/* 图必须是块级：inline 图底部会留 descender 空隙，figure 就比图本身高，
   文本层按百分比定位会整体被拉伸一点点，越往下偏得越多（一行字对不上就是这样来的）。 */
figure.has-tl img{display:block}
figure.has-tl .tl{position:absolute;inset:0;container-type:size;pointer-events:none;
  z-index:2;overflow:hidden}
/* 每个字一段：按 PDF 的 bbox 定宽高，flex 垂直居中把「基线偏差」抵掉。
   只按 top + line-height:1 摆的话，字会比原图偏上半个字（ascent 不参与布局）。 */
figure.has-tl .tl i{position:absolute;display:flex;align-items:center;justify-content:flex-start;
  font-style:normal;line-height:1;white-space:nowrap;overflow:visible;
  color:transparent;background:transparent;pointer-events:auto;
  font-family:"Songti SC","Source Han Serif SC",SimSun,serif;
  -webkit-user-select:text;user-select:text}
figure.has-tl .tl i[data-k="pinyin"]{font-family:"Microsoft YaHei",sans-serif}
/* 内层 b 是「自然宽度」的度量对象：系统字体比教材拼音字体宽一点，
   chūn 会横着压到后面的 fēng 上，看着像多了一个字母。脚本按 data-w 把它压回原宽。 */
figure.has-tl .tl i>b{font-weight:inherit;font-style:normal;display:inline-block;
  transform-origin:0 50%;white-space:nowrap}
body.tl-show figure.has-tl .tl i{color:#0b63b6;background:rgba(11,99,182,.10);
  outline:1px dashed rgba(11,99,182,.45);outline-offset:1px}
.tl-btn{margin-right:10px;font-size:12.5px;padding:3px 9px;border:1px solid var(--line);
  border-radius:999px;background:#fff;color:var(--sub);cursor:pointer}
.tl-btn[aria-pressed="true"]{border-color:#bfd8ef;background:#eef4fb;color:var(--blue)}
@media print{body.tl-show figure.has-tl .tl i{color:transparent;background:transparent;outline:0}}
"""


def text_layer(alt: str) -> str:
    """一张整页图对应一个文本层；没数据就返回空串（图片照旧）。

    粒度是**一个字/一个词一段**（PDF 就这么给的），每段的宽度用「到下一个字的距离」
    （gen_chn_textlayer 算好的含字距占位），所以逐字摆也压得住整行；页面上的 fit()
    只处理系统字体比框宽的那点差量。
    """
    pages = _TL["pages"]
    if not pages or not alt:
        return ""
    m = re.search(r"第\s*(\d+)\s*页", alt)
    if not m:
        return ""
    pg = pages.get(m.group(1))
    if not pg:
        return ""
    out = []
    for ln in pg["lines"]:
        for r in ln["runs"]:
            # 页码（folio）不渲染：它在裁切框底边上，印刷页号由图注给出
            if r["k"] in ("folio",) or not r["t"].strip():
                continue
            # 拼音在 PDF 里是乱码式大写（hé→hR），文本层要放还原后的音节，
            # 否则选中/检索出来是 hR 这种东西；还原失败的挂 data-bad 便于排查。
            txt, bad = r["t"], ""
            if r["k"] == "pinyin" and r.get("p"):
                txt = r["p"]
                if r.get("ps") == "bad":
                    bad = ' data-bad="1"'
            # 字号用 cqw（相对容器**宽**）：汉字宽度就约等于字号，而框宽也是按页宽算的，
            # 两边同口径才不会一个按高、一个按宽，导致整行被横向压扁。旧版用 cqh，
            # 在 521.6×737 的语文书上字号比框大 36%，fit() 只好把每个字压到 0.73 宽。
            fs = round(r.get("sw", r["s"] * 0.735) * 100, 2)
            out.append(f'<i data-k="{r["k"]}"{bad} data-w="{r["w"] * 100:.2f}" '
                       f'style="left:{r["x"] * 100:.2f}%;top:{r["y"] * 100:.2f}%;'
                       f'width:{r["w"] * 100:.2f}%;height:{r["h"] * 100:.2f}%;'
                       f'font-size:{fs}cqw"><b>{e(txt)}</b></i>')
    if not out:
        return ""
    return '<span class="tl" aria-hidden="true">' + "".join(out) + "</span>"


def load_textlayer(book_id: str) -> dict:
    """读 data/derived/chn/<book>/pages_text.json；数学等科目没有这份文件就不启用。"""
    p = ROOT / "data" / "derived" / "chn" / book_id / "pages_text.json"
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return data.get("pages", {})


def raw(d):       return d["html"]


RENDER = {
    "p": p_, "sub": sub, "h2": h2, "side": sg, "box": box, "concl": concl,
    "example": example, "hint": hint, "sol": sol, "fig": fig, "figrow": figrow,
    "note": note, "raw": raw,
}


def render_blocks(blocks) -> str:
    out = []
    for b in blocks:
        fn = RENDER.get(b["kind"])
        if fn is None:
            raise SystemExit(f"未知块类型 {b['kind']!r}，可用：{sorted(RENDER)}")
        out.append(fn(b))
    return "\n".join(out)


# ── 本单元导航（与册页互链）────────────────────────────────────────────────
def unit_href(book: dict, sec: dict, out_dir: Path) -> str:
    """这一节所属「单元页」的链接；没有桥、或单元页不存在时返回空串。

    单元页 = 原来册级导航页的单元视图（单元目标、知识图谱、跨册链条、知识扩展、内容拓展…），
    现在也出一份在节页体系里（prim/<book>-unit.html），与节页同目录，点过去不掉出这套页面。
    """
    book_id = book["book_id"]
    link_p = derived_dir(book) / "section_links.json"
    if not link_p.exists():
        return ""
    link = json.loads(link_p.read_text(encoding="utf-8"))
    uid = (link.get("section_to_unit") or {}).get(sec["no"])
    if not uid:
        return ""
    # 册内页与节页同目录：output/web/prim|jr/math/<book>/（节页、单元页、册桥同册聚拢）
    book_dir = out_dir
    # 一单元一页优先（<book>/<uid>.html，与节页同目录同皮肤）：点单元名 = 打开那一页
    if (book_dir / f"{uid}.html").exists():
        return f"{uid}.html"
    if (book_dir / f"{book_id}-unit.html").exists():
        return f"{book_id}-unit.html?u={uid}"
    idx_p = ROOT / "output" / "web" / subj_seg(book) / subj_name(book) / book_id / "index.html"
    if not idx_p.exists():
        return ""
    return os.path.relpath(idx_p, out_dir).replace("\\", "/") + "?u=" + uid


def unit_nav(book: dict, sec: dict, out_dir: Path) -> str:
    """节页脚上的「本单元」条：回单元页看单元目标/知识点，或在同单元各节之间横跳。

    数据来自 data/derived/math/<book>/section_links.json —— 那张桥由
    scripts/gen_section_links.py 从「单元索引 + 节页数据」派生，两边互不加字段。
    没有桥的册（高中数学节页、节页还没做的册）返回空串，页面与以前完全一致。
    """
    book_id = book["book_id"]
    link_p = derived_dir(book) / "section_links.json"
    if not link_p.exists():
        return ""
    link = json.loads(link_p.read_text(encoding="utf-8"))
    uid = (link.get("section_to_unit") or {}).get(sec["no"])
    u = (link.get("units") or {}).get(uid or "")
    href_book = unit_href(book, sec, out_dir)
    if not u or not href_book:
        return ""
    cur = f'{book_id}-{sec["no"].replace(".", "-")}.html'
    lis = []
    for s in u["sections"]:
        on = ' class="on"' if s["href"] == cur else ""
        pg = ""
        if s.get("pages"):
            a, b = s["pages"]
            pg = f'<em>教材 p{a}' + (f'–{b}' if b != a else "") + "</em>"
        lis.append(f'<li><a href="{s["href"]}"{on}><span class="n">{e(s["no"])}</span>'
                   f'{e(s["title"])}{pg}</a></li>')
    no_cn = ""   # 教材印刷的单元号（六 / 七）与节页的「第八单元」不是一套编号，导航条里不显示，免得同屏两个编号
    if len(u["sections"]) == 1:
        # 只有一个节的单元（如一上「观察物体」）：只留回单元页那一条，不摆一个只有自己的清单
        return f"""
<div class="unit-nav">
  <div class="un-h"><b>本单元 · {e(u["name"])}</b><span>教材里这一单元只有这 1 节</span>
    <a class="un-go" href="{href_book}">单元页：目标 / 知识点 / 跨册来龙去脉 →</a></div>
</div>"""
    return f"""
<div class="unit-nav">
  <div class="un-h"><b>本单元 · {e(u["name"])}</b>
    <span>{no_cn + " · " if no_cn else ""}共 {len(u["sections"])} 节</span>
    <a class="un-go" href="{href_book}">单元页：目标 / 知识点 / 跨册来龙去脉 →</a></div>
  <ol>{''.join(lis)}</ol>
</div>"""


# ── 骨架 ────────────────────────────────────────────────────────────────────
def shell(*, home_href, home_label, book_label, chapter_label, sec_label, sec_no,
          sec_title, meta, toc, body, footer="", nav="", chapter_href="") -> str:
    toc_html = []
    for g in toc:
        em = f'<em>　{e(g["em"])}</em>' if g.get("em") else ""
        # 当前所在的这一章：组头也做成到单元页的入口（其余章组头保持纯文字，免得处处可点）
        cur = bool(chapter_href) and any(it.get("on") for it in g["items"])
        if cur:
            head = (f'<summary class="ch"><span class="ch-mark" aria-hidden="true"></span>'
                    f'<a href="{chapter_href}"'
                    f' title="看本单元的单元目标、知识图谱、跨册来龙去脉">{e(g["ch"])} ↗</a>{em}</summary>')
        else:
            head = (f'<summary class="ch"><span class="ch-mark" aria-hidden="true"></span>'
                    f'<span class="ch-label">{e(g["ch"])}</span>{em}</summary>')
        links = []
        for it in g["items"]:
            cls = ' class="on"' if it.get("on") else ""
            href = it.get("href", "#")
            links.append(f'<a href="{href}"{cls}><span class="n">{e(it["no"])}</span>{e(it["title"])}</a>')
        toc_html.append(f'<details class="grp{" open" if cur else ""}"{" open" if cur else ""}>'
                        f'{head}<div class="ubody">{"".join(links)}</div></details>')
    # 顶栏章节名：能点就点，右边挂一个小「单元页」标记，一眼看出点进去不是本节内容
    ch_html = (f'<a class="unit-link" href="{chapter_href}"'
               f' title="看本单元的单元目标、知识图谱、跨册来龙去脉">{e(chapter_label)}'
               f'<span class="ul-i">单元页 ↗</span></a>' if chapter_href else e(chapter_label))
    tl_btn = ('<button class="tl-btn" type="button" aria-pressed="false" '
              'title="把这一页的文字描出来，核对文本层与图片是否对齐">显示文字</button>'
              if _TL["pages"] else "")
    tl_js = """<script>
(function(){var b=document.querySelector(".tl-btn");if(!b)return;
function set(v){document.body.classList.toggle("tl-show",v);b.setAttribute("aria-pressed",v?"true":"false");
b.textContent=v?"隐藏文字":"显示文字";try{localStorage.setItem("edu_tl",v?"1":"0")}catch(e){}}
var on=false;try{on=localStorage.getItem("edu_tl")==="1"}catch(e){}
if(location.search.indexOf("tl=1")>=0||location.hash==="#tl")on=true;
set(on);b.onclick=function(){set(!document.body.classList.contains("tl-show"))};
/* 把过宽的文字压回 PDF 的框：系统字体比教材字体宽，不收一下会互相压字。
   框宽本身已经是「到下一个字的距离」（含字距），所以这里只管压缩，不再拉字距。 */
function fit(){document.querySelectorAll(".tl i").forEach(function(el){
  var t=el.firstElementChild;if(!t)return;
  t.style.transform="";
  var target=el.clientWidth,nat=t.getBoundingClientRect().width;
  if(nat>target+0.5&&nat>0){t.style.transform="scaleX("+(target/nat).toFixed(4)+")";}
});}
fit();
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(fit);}
window.addEventListener("resize",function(){fit();});
})();
</script>""" if _TL["pages"] else ""
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(sec_no)} {e(sec_title)} · {e(book_label)} · EduAtlas</title>
<style>@@CSS@@</style></head><body>
<div class="topbar"><div class="in"><b><a href="{home_href}">{e(home_label)}</a></b><span>{e(book_label)}</span>
<span style="color:#c9c9d0">/</span><span>{ch_html}</span>
<div class="right">{tl_btn}<button class="print-btn" type="button" onclick="window.print()">打印本课时</button>{e(sec_label)}</div></div></div>
<div class="wrap">
<nav class="toc">{''.join(toc_html)}</nav>
<article>
<h1 class="sec"><span class="num">{e(sec_no)}</span>{e(sec_title)}</h1>
<div class="sec-meta">{e(meta)}</div>

{body}
{nav}
</article>
</div>
{f'<div class="page-note">{footer}</div>' if footer else ''}
{tl_js}
</body></html>
"""


def toc_for(book: dict, fname: str) -> list:
    """左栏高亮跟着「正在渲染的这一页」走，不靠人工在 JSON 里写 on。

    内容层只写目录结构；哪一项是当前页由渲染器按文件名判断，避免每加一节就要
    回头去改上一节的 on 标记（漏改就会出现两个高亮或没有高亮）。
    """
    out = []
    for g in book["toc"]:
        items = [{**it, "on": it.get("href") == fname} for it in g["items"]]
        out.append({**g, "items": items})
    return out


def build(book: dict, only: str | None = None) -> list[Path]:
    patch = book.get("patch") or PATCHES[book["subject_stage"]]
    css = css_for(patch)
    pages = load_textlayer(book["book_id"])
    _TL["pages"] = pages
    if pages:
        css = css + TL_CSS
    out_dir = ROOT / book.get("out_dir", f"output/web/prim/math/{book['book_id']}")
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for sec in book["sections"]:
        if only and sec["no"] != only:
            continue
        fname = f'{book["book_id"]}-{sec["no"].replace(".", "-")}.html'
        num = "◆" if sec["no"].endswith(".r") else sec["no"]  # 汇总页不占课时号，与左栏一致
        page = shell(
            home_href=book.get("home_href", "#"),
            home_label=book["home_label"],
            book_label=book["book_label"],
            chapter_label=sec["chapter"],
            sec_label=f'{num} {sec["title"]}',
            sec_no=num, sec_title=sec["title"],
            meta=sec["meta"], toc=toc_for(book, fname), body=render_blocks(sec["blocks"]),
            footer=sec.get("footer", book.get("footer", "")),
            nav=unit_nav(book, sec, out_dir),
            chapter_href=unit_href(book, sec, out_dir),
        ).replace("@@CSS@@", css)
        path = out_dir / fname
        path.write_text(page, encoding="utf-8")
        written.append(path)
    return written


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    book_id, only = argv[1], (argv[2] if len(argv) > 2 else None)
    # 手写稿优先（人工校对过的那几节），没有才用抽取器出的 .auto.json
    cand = [ROOT / "data/sections" / f"{book_id}.json",
            ROOT / "data/sections" / f"{book_id}.auto.json"]
    src = next((p for p in cand if p.exists()), None)
    if src is None:
        raise SystemExit(f"缺内容层：data/sections/{book_id}.json")
    book = json.loads(src.read_text(encoding="utf-8"))
    for path in build(book, only):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv)
