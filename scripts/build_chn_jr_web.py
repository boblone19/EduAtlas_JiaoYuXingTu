"""初中语文：出「一单元一页」的单元页 + 册桥（与节页同一套壳、同一套左栏）。

为什么不走 `build_chn_web.py`：那套是「拿小学老册页 HTML，往它的注入孔里塞节页左栏」，
而初中老页（`build_chn_j_web.py` 产出）是另一份模板，没有 `id="units"` / `lessonOrder`
这些孔，硬改等于重写老页。初中这一层干脆从数据直接生成：

- `uN.html`：单元导语（outline 的 intro）+ 本节清单（号、标题、作者/子篇、页码、可点）
- `<book>-unit.html`：全册总览（每单元一张卡，链到 uN.html）

两者都用 `section_page.py` 的 `shell()` 与 `toc_for()`，所以左栏、顶栏、纸色、字号层级
与节页逐字一致；节页顶栏的「单元页 ↗」走 `section_page.unit_href()`，它优先认
`<book>/<uid>.html`，这里生成的就是那个文件名，不用改渲染器。

用法：python scripts/build_chn_jr_web.py chn-g7a [chn-g7b ...]
"""

from __future__ import annotations

import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import section_page as sp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"

CARD_CSS = """
<style>
.uv-intro{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;margin:0 0 18px;color:var(--ink);font-size:15px;line-height:1.85}
.uv-intro p{margin:0}
.uv-list{list-style:none;margin:0;padding:0}
.uv-list li{margin:0 0 8px}
.uv-list a{display:flex;align-items:baseline;gap:10px;text-decoration:none;
  background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;
  color:var(--ink)}
.uv-list a:hover{border-color:var(--blue);box-shadow:var(--shadow,0 2px 10px rgba(0,0,0,.06))}
.uv-list .n{font-variant-numeric:tabular-nums;color:var(--blue);font-weight:700;min-width:2.6em}
.uv-list .t{font-weight:600}
.uv-list .a{color:var(--sub);font-size:13px}
.uv-list .p{margin-left:auto;color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums}
.uv-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.uv-card{display:block;text-decoration:none;background:var(--card);border:1px solid var(--line);
  border-radius:12px;padding:16px 18px;color:var(--ink)}
.uv-card:hover{border-color:var(--blue)}
.uv-card b{display:block;font-size:16px;margin-bottom:6px;color:var(--blue)}
.uv-card .d{color:var(--sub);font-size:13.5px;line-height:1.7;margin-bottom:8px}
.uv-card .m{color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums}
/* 内容拓展（练习纸）入口：与节页 addl_group 同一套靛青 #2e4b6b + 纸灰 #dbe1e6，
   不跟数学那边的金色单讲卡混。打印册桥/单元页时这块不出（纸件用不到入口）。 */
.uv-addl{margin:26px 0 8px;padding:2px 0 2px 16px;border-left:3px solid #2e4b6b}
.uv-addl h2{margin:0 0 10px;color:#2e4b6b}
.uv-addl .uv-list .n{min-width:3.5em;color:#2e4b6b}
.uv-addl-top{display:flex;align-items:center;gap:8px 16px;flex-wrap:wrap;text-decoration:none;
  background:#f6f8fa;border:1px solid #dbe1e6;border-radius:10px;padding:12px 16px;
  margin:0 0 12px;color:var(--ink)}
.uv-addl-top:hover{border-color:#2e4b6b}
.uv-addl-top b{font-size:16px;color:#2e4b6b}
.uv-addl-top span{color:var(--sub);font-size:13.5px;line-height:1.7}
.uv-addl-top i{margin-left:auto;font-style:normal;font-size:13px;font-weight:600;color:#2e4b6b}
.uv-addl-note{margin:8px 0 0;color:var(--sub);font-size:12.5px;line-height:1.8}
@media (max-width:760px){.uv-addl-top i{margin-left:0}}
/* 能力点块与练习纸块同一版式，只把左边框换成正文字蓝：两张卡上下挨着时能一眼分开 */
.uv-skl{border-left-color:var(--blue)}
@media print{.uv-addl{display:none}}
</style>
"""


def esc(s) -> str:
    return sp.e(str(s or ""))


def pages_txt(a, b) -> str:
    return f"教材 p{a}" + (f"–{b}" if b and b != a else "")


def skl_map(book_id: str):
    """单元 → [(课/栏目, {栏目: 条数})]：读 chn_skill_framework.json 的初中拆条，按 unit_label 分组。

    与 gen_chn_skill_cards.py 读的是同一份 refined（origin=junior_split），单元页与节页组卡
    因此永远对得上：单元页给「哪几课、各几条」，节页给「这一课是哪几条」。
    """
    fp = DER / "chn_skill_framework.json"
    if not fp.exists():
        return {}
    fw = json.loads(fp.read_text(encoding="utf-8"))
    rows = [r for r in fw.get("refined") or []
            if r.get("book_id") == book_id and r.get("origin") == "junior_split"]
    out = {}
    # 按教材页序排：id 是字符串（p14 < p2），不按页号排会把「雨的四季」排到「春」前面
    for r in sorted(rows, key=lambda x: ((x.get("anchor") or {}).get("page") or 0,
                                         x.get("id") or "")):
        d = out.setdefault(r.get("unit_name") or "", {})
        c = d.setdefault(r.get("owner") or "", {})
        col = r.get("col") or ""
        c[col] = c.get(col, 0) + 1
    return {u: list(d.items()) for u, d in out.items()}


def addl_map(book_id: str, book: dict, units: dict):
    """讲 → 单元：读 data/knowledge/<book>/addl_lessons.json，把每一讲按首锚页落到节，再按节归单元。

    判据直接借 gen_addl_cards 的 sec_rows / sec_of_topic（与节页组卡、练习纸讲目录同一把尺），
    这里不另写一套，免得单元页列出的讲与节页组卡对不上。
    返回 (按单元的讲列表 {uid: [topic]}, 讲→节号 {topic_id: sec_no}, 全部讲 或 [])。
    """
    kp = ROOT / "data" / "knowledge" / book_id / "addl_lessons.json"
    if not kp.exists():
        return {}, {}, []
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_addl_cards as gc  # noqa: E402

    addl = json.loads(kp.read_text(encoding="utf-8"))
    topics = sorted(addl.get("topics") or [], key=lambda x: x["no"])
    rows = gc.sec_rows(book)
    sec2uid = {}
    for uid, u in units.items():
        for s in u["sections"]:
            sec2uid[s["no"]] = uid
    by_uid, t_sec = {}, {}
    for t in topics:
        no = gc.sec_of_topic(t, rows)
        t_sec[t["id"]] = no
        uid = sec2uid.get(no)
        if uid:
            by_uid.setdefault(uid, []).append(t)
    return by_uid, t_sec, topics


def addl_rows(book_id: str, tps: list, tail_fn=None) -> str:
    """一组讲排成 .uv-list 行：第N讲 · 标题 · 右侧落点（节号或单元）。"""
    import gen_addl_cards as gc  # noqa: E402
    out = []
    for t in tps:
        right = esc(tail_fn(t)) if tail_fn else ""
        out.append(
            f'<li><a href="addl-print.html#{esc(t["id"])}">'
            f'<span class="n">第{gc.num_cn(int(t["no"]))}讲</span>'
            f'<span class="t">{esc(t["title"])}</span>'
            f'<span class="p">{right or "练习纸 ↗"}</span></a></li>')
    return '<ol class="uv-list">' + "".join(out) + "</ol>"


def build(book_id: str) -> None:
    book = json.loads((SEC / f"{book_id}.json").read_text(encoding="utf-8"))
    link = json.loads((DER / book_id / "section_links.json").read_text(encoding="utf-8"))
    outline_p = DER / book_id / "outline.json"
    outline = json.loads(outline_p.read_text(encoding="utf-8")) if outline_p.exists() else {"units": []}

    # 单元导语：按单元名取（toc 生成时可能剔掉空单元，按名匹配不会错位）
    intro_by_name = {}
    items_by_name = {}
    for u in outline.get("units", []):
        intro_by_name[u["name"]] = (u.get("intro") or "").strip()
        items_by_name[u["name"]] = [x for x in u.get("items") or [] if x.get("page")]

    patch = book.get("patch") or "prim_section.css"
    # 节页那套把通用壳落成同目录 _base.css 再 link（section_page.build 里写盘），左栏目录与
    # 单元页共用同一个文件才不会跳；这里给单元页/册桥加自己的 CARD_CSS 一段（自带 <style>）。
    # 别再把 css_for() 的裸 CSS 直接塞进 @@CSS@@：模板里 @@CSS@@ 紧贴 </head>，裸 CSS 会被
    # 浏览器当正文印出来（整页单元页变成一屏样式源码）。
    css = ('<link rel="stylesheet" href="../_base.css">'
           f'<style>{sp.css_for(patch)}</style>' + CARD_CSS)
    out_dir = ROOT / book["out_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    units = link.get("units") or {}
    order = sorted(units)  # u1, u2, … 字符串序对 u 单数字够用
    # 内容拓展（练习纸）：讲 → 节 → 单元。没有 addl_lessons.json 的册整块不出现，
    # 页面与从前逐字一致（小学 12 册不走这个脚本，不受影响）。
    addl_by_uid, addl_sec, addl_all = addl_map(book_id, book, units)
    # 左栏行尾「拓展 N」小签：与节页同一份（section_page.addl_map_of），
    # 单元页/册桥的左栏因此能和节页对齐，不各算一次
    amap = sp.addl_map_of(book)

    skl_by_uid = skl_map(book_id)
    stats_secs = len(book["sections"])
    # 只数图块：D-663 起 blocks 末尾还挂 addl_group 组卡，按 len(blocks) 数会把讲点当成整页图
    # （七上曾因此从 153 页涨到 163 页）。
    stats_pages = sum(1 for s in book["sections"] for b in s.get("blocks") or []
                      if b.get("kind") == "fig")

    for uid in order:
        u = units[uid]
        fname = f"{uid}.html"
        intro = intro_by_name.get(u["name"], "")
        rows = []
        for s in u["sections"]:
            it = {"no": s["no"], "title": s["title"]}
            extra = ""
            if s.get("pages"):
                extra = pages_txt(*s["pages"])
            rows.append(
                f'<li><a href="{s["href"]}"><span class="n">{esc(it["no"])}</span>'
                f'<span class="t">{esc(it["title"])}</span>'
                f'<span class="p">{esc(extra)}</span></a></li>')
        body = f'<div class="uv-intro"><p>{esc(intro) if intro else "（本单元导语待补）"}</p></div>'
        body += f'<h2>本单元 {len(rows)} 节</h2><ol class="uv-list">{"".join(rows)}</ol>'
        tps = sorted(addl_by_uid.get(uid) or [], key=lambda x: x["no"])
        if tps:
            lands = "、".join(addl_sec.get(t["id"]) or "—" for t in tps)
            body += (f'<div class="uv-addl"><h2>本单元练习纸 · {len(tps)} 讲</h2>'
                     + addl_rows(book_id, tps)
                     + f'<p class="uv-addl-note">这 {len(tps)} 讲落在 {esc(lands)}；'
                       f'<a href="addl-print.html">整册练习纸</a>按讲目次排，'
                       f'每讲 6 道写一写 + 4 道选一选，附答案与理由。</p></div>')
        skl = skl_by_uid.get(u["name"]) or []
        if skl:
            n_s = sum(sum(c.values()) for _, c in skl)
            lis = []
            for ow, cols in skl:
                href = (f'../../../prim/chn/skills.html?b={book_id}'
                        f'&owner={urllib.parse.quote(ow)}')
                txt = (" · ".join(f"{k} {v}" for k, v in cols.items())
                       if len(cols) > 1 else next(iter(cols or {"—": 0})))
                lis.append(f'<li><a href="{href}"><span class="n">{esc(ow)}</span>'
                           f'<span class="t">{esc(txt)}</span>'
                           f'<span class="p">{sum(cols.values())} 条</span></a></li>')
            body += (f'<div class="uv-addl uv-skl"><h2>本单元能力点 · {n_s} 条</h2>'
                     f'<ul class="uv-list">{"".join(lis)}</ul>'
                     f'<p class="uv-addl-note">这一单元各课课后栏目拆出的能力点，跨 {len(skl)} 课 / 栏目；'
                     f'点课名到能力点页只看这一课，节页正文末尾也有本课那一张卡。</p></div>')
        body += (f'<p class="sec-meta">全册共 {len(order)} 单元 · {stats_secs} 节 · '
                 f'{stats_pages} 页整页图 · <a href="{book_id}-unit.html">回全册总览</a></p>')
        page = sp.shell(
            home_href=book.get("home_href", "#"), home_label=book["home_label"],
            book_label=book["book_label"], chapter_label=u["name"],
            sec_label=u["name"], sec_no="", sec_title=u["name"],
            meta=f'{book["book_label"]} · {pages_txt(u["pages"]["printed_start"], u["pages"]["printed_end"])}',
            toc=sp.toc_for(book, fname, amap), body=body,
            footer=book.get("footer", ""), nav="", chapter_href="",
        ).replace("@@CSS@@", css)
        (out_dir / fname).write_text(page, encoding="utf-8", newline="\n")

    # 册桥：全册总览
    cards = []
    for uid in order:
        u = units[uid]
        intro = intro_by_name.get(u["name"], "")
        lead = (intro[:78] + "…") if len(intro) > 78 else intro
        cards.append(
            f'<a class="uv-card" href="{uid}.html"><b>{esc(u["name"])}</b>'
            f'<div class="d">{esc(lead) or "—"}</div>'
            f'<div class="m">{len(u["sections"])} 节 · '
            f'{esc(pages_txt(u["pages"]["printed_start"], u["pages"]["printed_end"]))}</div></a>')
    body = (f'<div class="uv-intro"><p>{esc(book["book_label"])}：{len(order)} 个单元 · '
            f'{stats_secs} 节 · {stats_pages} 页整页还原。点单元进单元页，再点节名看教材原页。</p></div>'
            f'<div class="uv-grid">{"".join(cards)}</div>')
    if addl_all:
        n_q = sum(len(t.get("drills") or []) + len(t.get("quiz") or []) for t in addl_all)
        n_sec = len({v for v in addl_sec.values() if v})
        uid2name = {uid: units[uid]["name"] for uid in order}
        t_uid = {t["id"]: u for u, tps in addl_by_uid.items() for t in tps}

        def _land(t):
            return f'{uid2name.get(t_uid.get(t["id"]), "")} · 落 {addl_sec.get(t["id"]) or "—"}'

        body += (f'<div class="uv-addl"><h2>内容拓展 · 整册练习纸</h2>'
                 f'<a class="uv-addl-top" href="addl-print.html">'
                 f'<b>{len(addl_all)} 讲 · {n_q} 题</b>'
                 f'<span>每讲 6 道写一写 + 4 道选一选，附答案与理由；A4 双面打印可装订，'
                 f'按讲 / 按课两套目录</span><i>打开练习纸 ↗</i></a>'
                 + addl_rows(book_id, addl_all, tail_fn=_land)
                 + f'<p class="uv-addl-note">{len(addl_all)} 讲落在 {n_sec} 节；'
                   f'节页正文末尾也有同一张组卡，读到那一课就能点进来。</p></div>')
    if skl_by_uid:
        n_all = sum(sum(c.values()) for v in skl_by_uid.values() for _, c in v)
        n_own = sum(len(v) for v in skl_by_uid.values())
        body += (f'<div class="uv-addl uv-skl"><h2>能力点 · 整册 {n_all} 条</h2>'
                 f'<a class="uv-addl-top" href="../../../prim/chn/skills.html?b={book_id}">'
                 f'<b>{n_all} 条 · {n_own} 课 / 栏目</b>'
                 f'<span>课后栏目逐题拆开：预习 / 思考·探究·积累 / 读读写写 / 阅读综合实践 / '
                 f'写作 / 专题学习活动</span><i>打开能力点页 ↗</i></a>'
                 f'<p class="uv-addl-note">单元页里按单元列本单元条目，节页正文末尾有本课那一张卡。</p></div>')
    fname = f"{book_id}-unit.html"
    page = sp.shell(
        home_href=book.get("home_href", "#"), home_label=book["home_label"],
        book_label=book["book_label"], chapter_label="全册总览",
        sec_label="全册总览", sec_no="", sec_title="全册总览",
        meta=f'{book["book_label"]} · {len(order)} 单元 · {stats_secs} 节',
        toc=sp.toc_for(book, fname, amap), body=body,
        footer=book.get("footer", ""), nav="", chapter_href="",
    ).replace("@@CSS@@", css)
    (out_dir / fname).write_text(page, encoding="utf-8", newline="\n")

    print(f"{book_id}: 单元页 {len(order)} 张 + 册桥 1 张 → {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    for b in sys.argv[1:]:
        build(b)

