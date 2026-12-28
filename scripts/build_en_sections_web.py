# -*- coding: utf-8 -*-
"""小学英语：出「一单元一页」的单元页 + 册桥（与节页同一套壳、同一套左栏）。

沿用 `build_chn_jr_web.py` 的做法：不从老册页里抠注入孔，直接读数据生成，
`shell()` / `toc_for()` / `css_for()` 全部复用 `section_page.py`，所以左栏、顶栏、纸色、
字号层级与节页逐字一致；节页顶栏的「单元页 ↗」走 `section_page.unit_href()`，它优先认
`<book>/<uid>.html`，正好命中这里产出的文件名，渲染器一行没改。

英语单元页比语文多三块（都在 knowledge_index.json 里，不在页面里手写）：
- 单元主题句 `goal`（教材扉页那句格言）
- `questions`（情境页的 Big Questions）
- `vocab` / `patterns`（词表与句型，来自 Self-check 与教材词表）

用法：python scripts/build_en_sections_web.py en-rm-g3a
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import section_page as sp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DER = ROOT / "data" / "derived" / "en"
SEC = ROOT / "data" / "sections"

CARD_CSS = """
<style>
.uv-intro{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;margin:0 0 18px;color:var(--ink);font-size:15px;line-height:1.85;
  /* 中文正文默认两端对齐，英文长句（高中单元目标一长串）在 justify 下字距会被拉开成方块，
     这里的导语一律左对齐；正文卡整体是宋体栈，英文导语改雅黑栈，避免宋体拉丁字形挤在一起 */
  text-align:left;font-family:"Microsoft YaHei","Segoe UI",sans-serif}
.uv-intro p{text-align:left}
.uv-intro p{margin:0 0 6px}
/* 无音频册在册桥页给一句说明：没材料就不出卡，但老师打开时要能看出「不是坏了」 */
.uv-none{margin:6px 0 0;color:#7b7f87;font-size:14px}
.uv-goal{font-size:16.5px;color:var(--blue);font-weight:600}
/* 高中册：扉页格言（斜体灰）+ 单元目标列表（黑体正文档），不再把两者拼成一段蓝字 */
.uv-quote{margin:0 0 10px;color:var(--sub);font-size:14.5px;font-style:italic;line-height:1.75;
  font-family:"Times New Roman",Georgia,serif;text-indent:0}
.uv-obj-h{margin:0 0 4px;color:var(--ink);font-size:14px;font-weight:600;text-indent:0}
.uv-obj{list-style:none;margin:0 0 8px;padding:0}
.uv-obj li{padding:2px 0 2px 16px;position:relative;color:var(--ink);font-size:14.5px;line-height:1.7}
.uv-obj li::before{content:"·";position:absolute;left:4px;color:var(--blue)}
.uv-list{list-style:none;margin:0;padding:0}
.uv-list li{margin:0 0 8px}
/* 三格网格而不是 flex：PEP 的节标题很长（「Read and write · Robin likes them all!（含 Let's check
   & wrap it up）」）而页码那格必须永远完整。flex 下标题的 max-content 会把三等分撑宽、
   页码被顶出卡片右边框（只露出一半「教材 p14」）；grid 的 minmax(0,1fr) 让标题列先收缩换行。 */
.uv-list a{display:grid;grid-template-columns:auto minmax(0,1fr) auto;column-gap:10px;
  align-items:baseline;text-decoration:none;
  background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;
  color:var(--ink)}
.uv-list a:hover{border-color:var(--blue);box-shadow:var(--shadow,0 2px 10px rgba(0,0,0,.06))}
.uv-list .n{font-variant-numeric:tabular-nums;color:var(--blue);font-weight:700;min-width:2.6em}
.uv-list .t{font-weight:600;min-width:0}
.uv-list .p{color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums;
  justify-self:end;white-space:nowrap;text-align:right}
.uv-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.uv-card{display:block;text-decoration:none;background:var(--card);border:1px solid var(--line);
  border-radius:12px;padding:16px 18px;color:var(--ink)}
a.uv-card:hover{border-color:var(--blue)}
.uv-card b{display:block;font-size:16px;margin-bottom:6px;color:var(--blue)}
.uv-card .d{color:var(--sub);font-size:13.5px;line-height:1.7;margin-bottom:8px}
.uv-card .m{color:var(--sub);font-size:12.5px;font-variant-numeric:tabular-nums}
.uv-card.dim{opacity:.62}
.uv-card .todo{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:999px;
  background:var(--paper);border:1px solid var(--line);color:var(--sub);font-size:11.5px}
.uv-vocab{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 0}
.uv-vocab span{background:var(--paper);border:1px solid var(--line);border-radius:999px;
  padding:3px 10px;font-size:13.5px;color:var(--ink)}
.uv-vocab i{color:var(--sub);font-style:normal;margin-left:5px}
.uv-pat{list-style:none;margin:6px 0 0;padding:0}
.uv-pat li{padding:4px 0 4px 14px;border-left:2px solid var(--line);margin:0 0 6px;
  color:var(--ink);font-size:14.5px}
/* 本单元能力点（D-676）：折叠块，默认收起——它服务备课，不该打断读课文的动线。
   数据来自 data/derived/en/<book>/skill_refs.json，页面不手写。 */
.uv-skill{margin:22px 0 0;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.uv-skill>summary{cursor:pointer;padding:11px 16px;display:flex;gap:10px;align-items:baseline;
  flex-wrap:wrap;list-style:none;outline-offset:-2px}
.uv-skill>summary::-webkit-details-marker{display:none}
.uv-skill>summary::before{content:"";flex:0 0 auto;align-self:center;width:0;height:0;border-left:5px solid var(--blue);border-top:4px solid transparent;border-bottom:4px solid transparent}.uv-skill[open]>summary::before{border-left:0;border-top:5px solid var(--blue);border-right:4px solid transparent}
.uv-skill .k{font-weight:700;color:var(--ink);font-size:15px}
.uv-skill .v{color:var(--blue);font-size:13.5px}
.uv-skill .n{color:var(--sub);font-size:12.5px;margin-left:auto;font-variant-numeric:tabular-nums}
.uv-skill-in{padding:2px 16px 14px;border-top:1px solid var(--line)}
.uv-skill-note{margin:12px 0 0;color:var(--sub);font-size:12.5px;line-height:1.75}
.uv-skill-in h3{margin:16px 0 6px;font-size:13px;color:var(--sub);font-weight:600;
  letter-spacing:.02em}
.uv-skill-in h3 span{font-weight:400;color:var(--sub);margin-left:6px;font-size:12px}
.uv-skill-obj{list-style:none;margin:0;padding:0}
.uv-skill-obj li{padding:3px 0 3px 14px;position:relative;font-size:14px;line-height:1.7;
  color:var(--ink)}
.uv-skill-obj li::before{content:"·";position:absolute;left:2px;color:var(--blue)}
/* 初中自建能力点：一域一枚小签 + can-do 原句（英文，雅黑栈避免宋体拉丁挤字） */
.uv-skill-own{list-style:none;margin:0;padding:0}
.uv-skill-own li{padding:4px 0;font-size:14px;line-height:1.75;color:var(--ink);
  font-family:"Microsoft YaHei","Segoe UI",sans-serif;text-align:left}
.uv-skill-own .dm{display:inline-block;margin-right:8px;padding:1px 7px;border-radius:999px;
  background:var(--paper);border:1px solid var(--line);color:var(--sub);font-size:11.5px;
  font-family:"Microsoft YaHei","Segoe UI",sans-serif;white-space:nowrap}
/* 复合目标（一条里两个动作，如「读…并写观点」）的副域：虚线签，跟主域区分开 */
.uv-skill-own .dm.alt{background:transparent;border-style:dashed;margin-left:-4px}
.uv-skill-ref{list-style:none;margin:0;padding:0;counter-reset:uvr}
.uv-skill-ref li{padding:8px 0 8px 26px;position:relative;border-top:1px dashed var(--line)}
.uv-skill-ref li:first-child{border-top:0;padding-top:4px}
.uv-skill-ref li::before{counter-increment:uvr;content:counter(uvr);position:absolute;left:0;
  top:8px;width:17px;height:17px;border-radius:50%;background:var(--paper);
  border:1px solid var(--line);color:var(--sub);font-size:11px;line-height:16px;text-align:center}
.uv-skill-ref b{font-family:"Times New Roman",Georgia,serif;font-size:14.5px;color:var(--ink);
  font-weight:600}
.uv-skill-ref .ag{color:var(--sub);font-size:12px;margin-left:8px;
  font-variant-numeric:tabular-nums}
.uv-skill-ref em{display:block;margin-top:3px;color:var(--sub);font-size:12.5px;
  font-style:normal;line-height:1.65}
</style>
"""


def card_css_body() -> str:
    """CARD_CSS 自带一对 <style>…</style>，外链文件要纯 CSS，剥掉那对标签。

    内联那条（未标 ext_css 的学科）仍照原样用带标签的一整段；标了 ext_css 的册
    写 _card.css 用剥壳版，两处内容必须一致，否则单元页与外链版渲染会分叉。
    """
    s = CARD_CSS.strip()
    if s.startswith("<style>"):
        s = s[len("<style>"):]
    if s.endswith("</style>"):
        s = s[:-len("</style>")]
    return s.strip()


def esc(s) -> str:
    return sp.e(str(s or ""))


def pages_txt(a, b) -> str:
    return f"教材 p{a}" + (f"–{b}" if b and b != a else "")


def page_src(out_dir, book_id: str, p: int) -> str:
    """页图引用：有同名 `.webp` 就用 `.webp`，没有才落 `.png`。

    节页那一支（`section_page.py`）早就是这么切的，单元页这支原来写死 `.png`，
    结果湘少删 PNG 后单元页靠 `.png` 断过一次（单元扉页那两张），人教册也因此一直
    留着 598 张 PNG（421MB）。这里跟节页同口径，删 PNG 才安全。
    """
    d = out_dir / "img"
    if (d / f"p{p:03d}.webp").exists():
        return f"img/p{p:03d}.webp"
    return f"img/p{p:03d}.png"


_MARBLE = {"desc": {}}


def marble_desc() -> dict:
    """Marble 条目 id → 英文原描述，只取了拿来在图上一句话说明「这条讲什么」。"""
    if not _MARBLE["desc"]:
        p = ROOT / "data" / "derived" / "marble_en_index.json"
        if p.exists():
            for t in json.loads(p.read_text(encoding="utf-8"))["topics"]:
                _MARBLE["desc"][t["id"]] = (t.get("description") or "").strip()
    return _MARBLE["desc"]


def _clip(s: str, n: int = 200) -> str:
    """截英文描述：优先在句号处收尾，其次退到整词，别把单词切成两半。"""
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= n:
        return s
    cut = s[:n]
    if "." in cut[40:]:
        return cut[:cut.rindex(".") + 1]
    i = cut.rfind(" ")
    return (cut[:i] if i > 40 else cut).rstrip(",;:") + "…"


def skill_block(book_id: str, uid: str) -> str:
    """本单元能力点：单元目标层 + 同域同学段的 Marble 参考条目（D-676）。

    措辞上必须把两件事分清：目标层是「本单元要做什么」；Marble 那几条只是
    同域、同学段的**备课参照**，不是「属于本单元」的对应项——逐单元自动锚定
    已被 D-673 证伪（词面重叠全是话题词），页面上不能把它写成映射。
    """
    p = DER / book_id / "skill_refs.json"
    if not p.exists():
        return ""
    sr = (json.loads(p.read_text(encoding="utf-8")).get("units") or {}).get(uid)
    if not sr:
        return ""
    objs = [str(o) for o in (sr.get("objectives") or []) if str(o).strip()]
    own = sr.get("own_skills") or []
    refs = sr.get("refs") or []
    # 高中 7 册（en-b1…en-s4）：能力点就是教材单元页 printed 原文，措辞按学段分流
    is_hs = book_id.startswith(("en-b", "en-s"))
    if not objs and not refs and not own:
        return ""
    # 有自建能力点时，摘要的域要取这几条实际的域（去重），不能沿用 skill_refs 里
    # 概念层计票的前二——否则摘要写「口语·语法」而下面列着「写作」，自相矛盾。
    if own:
        doms = []
        for s_ in own:
            for c_ in (s_.get("domain_cn"), s_.get("alt_cn")):
                if c_ and c_ not in doms:
                    doms.append(c_)
    else:
        doms = list(sr.get("domains_cn") or [])
    sum_v = " · ".join(doms) if doms else "未定域（复习单元）"
    if own:
        sum_n = f"自建 {len(own)} 条"
    else:
        sum_n = f"Marble 参考 {len(refs)} 条" if refs else "无同域参考条目"
    out = ['<details class="uv-skill"><summary>'
           f'<span class="k">本单元能力点</span><span class="v">{esc(sum_v)}</span>'
           f'<span class="n">{esc(sum_n)}</span></summary><div class="uv-skill-in">']
    if own:
        # 初中 5 册（D-686）与高中 7 册（D-687）都走这一段：Marble 在这两段只有高阶条目，
        # 本单元能力点用我们自己那几条，Marble 降为对标。
        li = "".join(f'<li><span class="dm">{esc(s.get("domain_cn"))}</span>'
                     + (f'<span class="dm alt">+{esc(s.get("alt_cn"))}</span>'
                        if s.get("alt_cn") else "")
                     + f'{esc(s.get("text"))}</li>' for s in own)
        if is_hs:
            out.append('<h3>本单元目标<span>人教 2019 版单元页原文（In this unit, you will…）</span></h3>'
                       f'<ol class="uv-skill-own">{li}</ol>')
        else:
            out.append('<h3>本单元四条目标<span>人教 2024 新版单元页的四类目标，按 can-do 句整理</span></h3>'
                       f'<ol class="uv-skill-own">{li}</ol>')
    elif objs:
        o_src = sr.get("objectives_source")
        tip = ("按教材板块整理" if o_src == "derived" else "教材单元页原文"
               if o_src == "printed" else "")
        out.append("<h3>本单元目标" + (f"<span>{tip}</span>" if tip else "") + "</h3>"
                   '<ul class="uv-skill-obj">'
                   + "".join(f"<li>{esc(o)}</li>" for o in objs) + "</ul>")
    if refs:
        # 初中段：39 单元里 22 个会对到完全相同的三条高阶条目（学段池就那么大），
        # 逐单元全列等于复制粘贴，所以只留首域那一条，其余指到对照页。
        if own:
            refs = refs[:1]
        d = marble_desc()
        li = []
        for r in refs:
            ag = str(r.get("age") or "").replace("-", "–")
            desc = _clip(d.get(r.get("id"), ""))
            li.append(f'<li><b>{esc(r.get("name"))}</b>'
                      + (f'<span class="ag">{esc(ag)} 岁</span>' if ag else "")
                      + (f"<em>{esc(desc)}</em>" if desc else "") + "</li>")
        if own:
            tip = ("高中段只有 CCSS ELA 9–12 的高阶条目，这里只列本单元主域那一条"
                   if is_hs else "初中学段只有高阶条目，这里只列本单元主域那一条")
            out.append(f"<h3>可对标的更高阶目标<span>Marble English · {tip}</span></h3>"
                       f'<ol class="uv-skill-ref">{"".join(li)}</ol>')
        else:
            out.append("<h3>同域同学段的参考条目<span>Marble English</span></h3>"
                       f'<ol class="uv-skill-ref">{"".join(li)}</ol>')
    if own:
        note = ('上面那几条是本单元的教学目标原文（人教 2019 版单元页 In this unit, you will…）'
                '；Marble 在 9–12 段只有 CCSS ELA 的高阶条目（文学分析、论证评估、修辞效果），'
                '借不到同级粒度，所以只列作更长远的对标，不是本单元该教的内容。'
                '该学段条目就那几条，多数单元会对到同样一条，'
                '全量条目见 <a href="../../../marble.html">英语与 Marble 对照页</a>。') if is_hs else (
               '上面那几条是本项目自建的能力点（来自教材单元页的四类目标）；Marble 在初中学段'
               '只有辩论、剧本、修辞这类高阶条目，借不到同级粒度，所以只列作更长远的对标，'
               '不是本单元该教的内容。该学段条目就那几条，多数单元会对到同样一条，'
               '全量条目见 <a href="../../../marble.html">英语与 Marble 对照页</a>。')
    else:
        note = ('能力域按本单元目标层判定；下面这些条目是同域、同学段的备课参照，'
                '不等于「本单元要教这几条」。条目原文见对照页。')
    out.append(f'<p class="uv-skill-note">{note}</p></div></details>')
    return "".join(out)


def unit_chapter(book: dict, u: dict) -> str:
    """这一单元在左栏里的组名（`toc[].ch`）。

    单元页要按组名去展开 `<details>`，而组名是「Unit 1 Greetings」这种带序号的全称，
    不是 knowledge_index 里的裸名 `Greetings`；从 toc 里按节号反查，别自己拼。
    """
    nos = {s["no"] for s in u["sections"]}
    for g in book.get("toc", []):
        if any(it.get("no") in nos for it in g.get("items", [])):
            return g["ch"]
    return u["name"]


def unit_audio_rows(amap, uid_key: str, a: int, b: int, secs=None) -> list:
    """本单元该摆的音频：整单元录音 + 单词表 + 落在本单元页范围内的附录
    （Let's Know More / Assessment / Songs / Vocabulary …）。

    节页只认「整单元录音」与本节板块；单词表与附录在这里一次性列全，
    否则这些录音转了却没有入口。

    本单元各课时的板块音轨（`sections` 里按节号索引的那些）也一并列进来：
    八下与九上源素材没有整单元录音，不列的话这一块只剩「单词表」一条，
    单元级的音频入口等于空的（D-616）。
    """
    if not amap:
        return []
    rows = []
    order = {"unit": 0, "sec": 1, "vocab": 2, "apx": 3}
    seq = {str(s.get("no")): i for i, s in enumerate(secs or [])}

    def add(r):
        if r and r.get("file") and all(x["file"] != r["file"] for x in rows):
            rows.append(dict(r))

    for r in (amap.get("units") or {}).get(uid_key) or []:
        add(r)
    for s in secs or []:
        for r in (amap.get("sections") or {}).get(str(s.get("no"))) or []:
            add(dict(r, scope="sec", group=s.get("no")))
    for key, v in (amap.get("units") or {}).items():
        if re.match(r"^u\d+$", key):
            continue
        for r in v:
            pg = r.get("page")
            if isinstance(pg, int) and a - 1 <= pg <= b + 1:
                add(r)
    rows.sort(key=lambda r: (order.get(r.get("scope") or "", 9),
                             seq.get(str(r.get("group")), 0),
                             r.get("page") is None, r.get("page") or 0))
    return rows


def build(book_id: str) -> None:
    book = json.loads((SEC / f"{book_id}.json").read_text(encoding="utf-8"))
    link = json.loads((DER / book_id / "section_links.json").read_text(encoding="utf-8"))
    ki = json.loads((DER / book_id / "knowledge_index.json").read_text(encoding="utf-8"))
    ki_units = {u["unit_id"]: u for u in ki.get("units", [])}

    out_dir = ROOT / book["out_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    # 单元页这条拼法不能照搬节页：css_for 只是纯 CSS（没有 <style> 包裹），
    # CARD_CSS 自带独立的一对 <style>…</style>。所以基础样式要自己包一层，
    # 音频样式塞进这一层里；不包的话整段 CSS 会落在 head 里当正文显示。
    # 内容层标了 ext_css 的册与节页走同一条路：基础样式写成同目录 ../_base.css，
    # 页面只引一次（小学 16 册、初中 5 册、高中 7 册各共用一份，浏览器还能跨页缓存）。
    patch_css = sp.css_for(book.get("patch") or "prim_section.css")
    amap = sp.load_audio_map(book_id)
    audio_txt = sp.audio_css() if amap else ""
    # 与节页同一口径（D-662）：音频样式与单元卡样式都写成同目录外链，
    # 有声册才引 _audio.css（无声册省 6.8KB），_card.css 单元页与册桥共引一份。
    if book.get("ext_css"):
        # 三份外链 CSS 一律按 LF 写盘（newline="\n"），与节页那条路同一口径
        (out_dir.parent / "_base.css").write_text(patch_css, encoding="utf-8", newline="\n")
        css = '<link rel="stylesheet" href="../_base.css">'
        if audio_txt:
            (out_dir.parent / "_audio.css").write_text(audio_txt, encoding="utf-8", newline="\n")
            css += '<link rel="stylesheet" href="../_audio.css">'
        (out_dir.parent / "_card.css").write_text(card_css_body(), encoding="utf-8", newline="\n")
        css += '<link rel="stylesheet" href="../_card.css">'
    else:
        extra = "\n" + audio_txt if amap else ""
        css = "<style>" + patch_css + extra + "</style>"
        css += CARD_CSS

    units = link.get("units") or {}
    # 顺序永远取 knowledge_index 的教材顺序：按 unit_id 字母排会把 r1/r2 顶到最前
    # （"en-rm-g3a-r1" < "en-rm-g3a-u1"），册桥与单元页就都不是书上的顺序了。
    order = [k["unit_id"] for k in ki.get("units", []) if k["unit_id"] in units]
    order += [uid for uid in sorted(units) if uid not in order]
    n_pages = sum(1 for x in book["sections"] for b in x["blocks"] if b.get("kind") == "fig")
    # 全书原页数按 knowledge_index 的单元页码范围算，不能用 n_pages：
    # n_pages 只数 section 里引用的 fig，单元页「单元原页」那几张不算在内
    # （PEP 五下每单元扉页 2 张，n_pages=56 而实有 68 张，写出来就对不上）。
    book_pages = 0
    for k in ki.get("units", []):
        pg = k.get("pages") or {}
        a, b = pg.get("printed_start"), pg.get("printed_end")
        if isinstance(a, int) and isinstance(b, int) and b >= a:
            book_pages += b - a + 1

    for uid in order:
        u = units[uid]
        k = ki_units.get(uid, {})
        # 复习单元（no="R1"）不是「Unit R1」，标题只用单元名；初中英语的 Starter Unit
        # 记作 no="S1"，标题要还原成「Starter Unit 1 Hello!」。
        no = str(k.get("no") or "")
        if no.startswith("S") and no[1:].isdigit():
            ulabel = f'Starter Unit {no[1:]} {u["name"]}'
        elif no.isdigit():
            ulabel = f'Unit {no} {u["name"]}'
        else:
            ulabel = u["name"]
        fname = f"{uid}.html"
        rows = []
        for s in u["sections"]:
            extra = pages_txt(*s["pages"]) if s.get("pages") else ""
            rows.append(
                f'<li><a href="{s["href"]}"><span class="n">{esc(s["no"])}</span>'
                f'<span class="t">{esc(s["title"])}</span>'
                f'<span class="p">{esc(extra)}</span></a></li>')

        # 高中册：格言与「In this unit, you will」分开摆（一段长英文在 justify 下会被拉成方块）；
        # 小学/初中册的 knowledge_index 没有 quote 字段，仍走原来那句 goal。
        head = []
        if k.get("quote") and k.get("objectives"):
            head.append(f'<p class="uv-quote">{esc(k["quote"])}</p>')
            objs = "".join(f"<li>{esc(o)}</li>" for o in k["objectives"])
            head.append(f'<p class="uv-obj-h">In this unit, you will</p><ul class="uv-obj">{objs}</ul>')
        elif k.get("goal"):
            head.append(f'<p class="uv-goal">{esc(k.get("goal", ""))}</p>')
        qs = k.get("questions") or []
        if qs:
            head.append("<p><b>Questions</b>　" + "　".join(esc(q) for q in qs) + "</p>")
        body = '<div class="uv-intro">' + "".join(head) + "</div>"
        if k.get("patterns"):
            pats = "".join(f"<li>{esc(p)}</li>" for p in k["patterns"])
            body += f'<h2>本单元句型</h2><ul class="uv-pat">{pats}</ul>'
        if k.get("vocab"):
            chips = "".join(f"<span>{esc(w)}<i>{esc(z)}</i></span>" for w, z in k["vocab"])
            # id="words" 是搜一搜里「短词落到单词页签」的落点（subjects.json 的 href2 带 #words）
            body += (f'<h2 id="words">本单元词表</h2><div class="uv-vocab">{chips}</div>')
        body += (f'<h2>本单元 {len(rows)} 课时</h2><ol class="uv-list">{"".join(rows)}</ol>')
        # 单元扉页与 Questions 情境页不属于任何一节：放在导览之后，图不丢、又不挡第一屏。
        # 人教（精通/PEP）每单元开头有 1–2 页扉页，取单元范围头两张；湘少没有单独扉页
        # （单元第 1 页本身就是 1.1 那一节），册数据里写 unit_opener=0 就整块不出。
        # 初中英语（人教 2024 新版）的页图是整页还原、文件名带册与单元前缀，不是 `p019.webp`，
        # 扉页就从册数据自带的那张取（book["openers"]，由 scripts/gen_jr_en_pages.py 生成）；
        # 小学那几册没有这个字段，仍按「单元头两张 pNNN」的老口径找。
        op_map = {o["unit_id"]: o for o in (book.get("openers") or [])}
        if uid in op_map:
            o = op_map[uid]
            figs = sp.fig({"src": o["src"], "w": 100, "alt": o["alt"], "cap": o["alt"]})
            body += f'<h2>单元原页</h2><div class="uv-openers">{figs}</div>'
        else:
            a = u["pages"]["printed_start"]
            n_op = int(book.get("unit_opener", 2))
            opener = [p for p in range(a, a + n_op)
                      if (out_dir / "img" / f"p{p:03d}.webp").exists()
                      or (out_dir / "img" / f"p{p:03d}.png").exists()]
            if opener:
                figs = "".join(sp.fig({"src": page_src(out_dir, book_id, p), "w": 100,
                                       "alt": f"教材第 {p} 页", "cap": f"教材第 {p} 页"}) for p in opener)
                body += f'<h2>单元原页</h2><div class="uv-openers">{figs}</div>'
        # 本单元音频：整单元录音 + 单词表 + 本单元页范围内的附录（节页不重复摆单词表/附录）
        # 映射里的 unit key：普通单元 `u1`，Starter 是 `s1`（audio_map.json 由 en_audio_map_jhs.py 写）
        if no.startswith("S"):
            au_key = "s" + no[1:]
        elif no.isdigit():
            au_key = "u" + no
        else:
            au_key = ""
        au_rows = unit_audio_rows(amap, au_key, u["pages"]["printed_start"],
                                  u["pages"]["printed_end"], u["sections"])
        if au_rows:
            has_unit = any(r.get("scope") == "unit" for r in au_rows)
            has_sec = any(r.get("scope") == "sec" for r in au_rows)
            if has_unit and has_sec:
                hint = "整单元一条录音，也可点板块单独听"
            elif has_unit:
                hint = "整单元一条录音，含本单元各课时内容"
            elif has_sec:
                hint = "本单元未随书提供整单元录音，点板块听（单词表在最后）"
            else:
                hint = "整单元录音与附录（单词表 / Let's Know More / Assessment / Songs），点一条播放"
            body += '<h2>本单元音频</h2>' + sp.audio_html(au_rows, lead="", hint=hint)
        sb = skill_block(book_id, uid)
        if sb:
            body += sb
        body += (f'<p class="sec-meta">全册 {len(ki.get("units", []))} 单元 · '
                 f'{len(book["sections"])} 课时已落页 · {n_pages} 张页图 · '
                 f'<a href="{book_id}-unit.html">回全册总览</a></p>')

        page = sp.shell(
            home_href=book.get("home_href", "#"), home_label=book["home_label"],
            book_label=book["book_label"], chapter_label=u["name"],
            sec_label=u["name"], sec_no="", sec_title=ulabel,
            meta=f'{book["book_label"]} · {pages_txt(u["pages"]["printed_start"], u["pages"]["printed_end"])}',
            toc=sp.toc_for(book, fname), body=body,
            footer=book.get("footer", ""), nav="",
            chapter_href="", audio_js=bool(au_rows),
        ).replace("@@CSS@@", css)
        # 单元页不在左栏的「当前节」里，shell 不会展开这一组；这里把本单元的组头展开，
        # 免得进单元页时左栏只剩一个折叠的组（与语文单元页同样的展开口径）。
        cl = f'<span class="ch-label">{esc(unit_chapter(book, u))}</span>'
        page = page.replace(f'<details class="grp"><summary class="ch"><span class="ch-mark" aria-hidden="true"></span>{cl}',
                            f'<details class="grp" open><summary class="ch"><span class="ch-mark" aria-hidden="true"></span>{cl}')
        # 右上打印按钮在壳里写死「打印本课时」，这一页不是课时
        pl = (book.get("print_labels") or {}).get("unit")
        if pl:
            page = page.replace("打印本课时", pl)
        (out_dir / fname).write_text(sp.img_attrs(page, out_dir), encoding="utf-8")

    cards = []
    for k in ki.get("units", []):
        uid = k["unit_id"]
        u = units.get(uid)
        no = str(k.get("no") or "")
        # 册桥卡片标题：复习单元同样不拼「Unit R1」。
        title = (f'Unit {esc(no)} {esc(k["name"])}' if no.isdigit()
                 else f'Starter Unit {esc(no[1:])} {esc(k["name"])}' if no.startswith("S")
                 else esc(k["name"]))
        # 卡片那行小字只放一句：用 lead（BIG question 原句），别拿整段 goal 硬切 78 字，
        # 切出来会停在半句话上（「…you will introduces yours」）。
        lead = k.get("lead") or (k.get("goal") or "")[:78]
        m = (f'{len(u["sections"])} 课时 · {pages_txt(k["pages"]["printed_start"], k["pages"]["printed_end"])}'
             if u else f'{pages_txt(k["pages"]["printed_start"], k["pages"]["printed_end"])}'
                      f'<span class="todo">课时页待补</span>')
        inner = (f'<b>{title}</b>'
                 f'<div class="d">{esc(lead) or "—"}</div>'
                 f'<div class="m">{m}</div>')
        cards.append(f'<a class="uv-card" href="{uid}.html">{inner}</a>' if u
                     else f'<div class="uv-card dim">{inner}</div>')

    # 本册没有 audio_map（人教 PEP 五下/六下、湘少五下/六下：出版社未随书提供音轨）：
    # 节页与单元页一律不出音频卡、不留空位，只在这一页说一句，免得住打开时以为坏了。
    au_note = ("" if amap else
               '<p class="uv-none">本册暂无配套音频：出版社未随书提供音轨，课时页与单元页不设音频条。</p>')
    body = (f'<div class="uv-intro"><p>{esc(book["book_label"])}：{len(ki.get("units", []))} 个单元，'
            f'本册已落 {len(book["sections"])} 课时、{book_pages or n_pages} 张教材原页。'
            f'点单元进单元页看单元目标、词表与课时清单，再点课时名看教材原页。</p>{au_note}</div>'
            f'<div class="uv-grid">{"".join(cards)}</div>')
    fname = f"{book_id}-unit.html"
    page = sp.shell(
        home_href=book.get("home_href", "#"), home_label=book["home_label"],
        book_label=book["book_label"], chapter_label="全册总览",
        sec_label="全册总览", sec_no="", sec_title="全册总览",
        meta=f'{book["book_label"]} · {len(ki.get("units", []))} 单元 · {len(book["sections"])} 课时',
        toc=sp.toc_for(book, fname), body=body,
        footer=book.get("footer", ""), nav="", chapter_href="",
    ).replace("@@CSS@@", css)
    pl = (book.get("print_labels") or {}).get("book")
    if pl:
        page = page.replace("打印本课时", pl)
    (out_dir / fname).write_text(sp.img_attrs(page, out_dir), encoding="utf-8")

    print(f"{book_id}: 单元页 {len(order)} 张 + 册桥 1 张 → {out_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    for b in sys.argv[1:]:
        build(b)
