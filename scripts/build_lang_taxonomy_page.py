# -*- coding: utf-8 -*-
"""语言分类体系页构建器（L-001 骨架 + 语文课标路径 + 英语 K–12 阶梯，D-834 / D-835 / D-836 / D-838 / D-839）

读 scripts/lang_taxonomy.py（唯一事实源），写：
  output/web/lang-taxonomy.html         一个文件、零 JS、三视图（七域体系 / 语文课标路径 / 英语 K–12 阶梯）
  docs/lang-taxonomy-map.md             英语阶梯 → 节点 → 中文实现 的反推对照表
  docs/lang-taxonomy-zh-map.md          语文课标路径 → 节点 → 中文实现 的对照表
纸色 / 白卡 / 细线直接内联 web/templates/tokens.css，与站内其他页同一张纸。
节点表列与 math-taxonomy 同体例：概念 · 做法 · 中文 / English 实现 · 建议掌握 · 出处。
"""
import io
import os
import sys
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "lang-taxonomy.html")
MAP_MD = os.path.join(ROOT, "docs", "lang-taxonomy-map.md")
ZH_MAP_MD = os.path.join(ROOT, "docs", "lang-taxonomy-zh-map.md")

import lang_taxonomy as LT

esc = lambda s: escape(s or "", quote=True)


def kind_badge(kind):
    return '<span class="kb kb-%s">%s</span>' % (kind, esc(LT.KINDS[kind][0]))


def _ref_index(iter_fn):
    """node id → [(阶段, 年级/学段 dict, 条目)]，保持路径顺序。"""
    out = {}
    for st, g, it in iter_fn():
        for r in it["refs"]:
            out.setdefault(r, []).append((st, g, it))
    return out


ZH_REFS = _ref_index(LT.iter_zh_items)
EN_REFS = _ref_index(LT.iter_path_items)


def zh_study(st, g):
    """语文侧「建议掌握」第一行：小学 1–2 年级 / 初中 7–9 年级 / 高中·必修。"""
    gn = g["g"]
    if gn.endswith("年级"):
        return ("初中 " if st["id"] == "z4" else "小学 ") + gn
    return "高中·" + gn


def en_grade_span(cid):
    """英语侧 CCSS 年级跨度：取挂到该节点的阶梯年级首尾。"""
    gs = []
    for st, g, it in EN_REFS.get(cid, []):
        if g["g"] not in gs:
            gs.append(g["g"])
    if not gs:
        return ""
    return gs[0] if len(gs) == 1 else gs[0] + "–" + gs[-1]


def node_row(c):
    cid = c["id"]
    z = ZH_REFS.get(cid, [])
    st0, g0, it0 = z[0]
    title = "；".join(it["n"] for _st, _g, it in z)
    item_short = it0["n"] if len(it0["n"]) <= 24 else it0["n"][:24] + "…"
    span = en_grade_span(cid)
    us = ("美国 " + span) if span else "美国 —"
    age = g0["age"]
    return ('<tr class="cxr" id="n-%s">'
            '<td class="c1"><b>%s</b><i>%s</i>%s</td>'
            '<td class="c2">%s</td>'
            '<td class="c3"><p class="im zh"><em>中文</em>%s</p>'
            '<p class="im en"><em>English</em>%s</p></td>'
            '<td class="c4"><span class="agv">%s</span><span class="gg">%s</span>'
            '<span class="gg">%s</span></td>'
            '<td class="c5"><span class="bk bk-cn" title="%s">语文：%s</span>'
            '<span class="bk bk-tb">〈%s〉</span>'
            '<span class="bk %s">%s</span></td>'
            '</tr>'
            % (esc(cid), esc(c["n"]), esc(c["ne"]), kind_badge(c["kind"]),
               esc(c["how"]), esc(c["zh"]), esc(c["en"]),
               esc(zh_study(st0, g0)), esc(age), esc(us),
               esc(title), esc(st0["src"]), esc(item_short),
               "bk-ov" if span else "bk-na",
               esc(("英语：CCSS " + span) if span else "英语：CCSS 未列")))


def sub_html(s):
    n = len(s["concepts"])
    if not n:
        return ('<div class="card empty" id="s-%s"><h3>%s<i>%s</i><span class="cnum">骨架占位</span></h3>'
                '<p class="ph">本子域只落名字，双语实现待铺。</p></div>'
                % (esc(s["id"]), esc(s["cn"]), esc(s["en"])))
    rows = "".join(node_row(c) for c in s["concepts"])
    body = ('<h3>%s<i>%s</i><span class="cnum">%d 条</span></h3>'
            '%s<div class="tbl"><table class="cx">'
            '<caption>概念 · 做法 · 中文 / English 实现 · 建议掌握 · 出处</caption>'
            '<thead><tr><th>概念</th><th>做法</th><th>中文 / English 实现</th>'
            '<th>建议掌握</th><th>出处</th></tr></thead><tbody>%s</tbody></table></div>'
            % (esc(s["cn"]), esc(s["en"]), n,
               ('<p class="sb">%s</p>' % esc(s["blurb"])) if s.get("blurb") else "",
               rows))
    return '<div class="card" id="s-%s">%s</div>' % (esc(s["id"]), body)


def domain_html(i, d):
    nodes = sum(len(s["concepts"]) for s in d["subs"])
    meta = "子域 %d · 概念节点 %d" % (len(d["subs"]), nodes)
    head = ('<div class="bhead"><span class="bno">%02d / 07</span><h2>%s</h2><i>%s</i>'
            '<p>%s</p><div class="bmeta">%s</div></div>'
            % (i, esc(d["cn"]), esc(d["en"]), esc(d["blurb"]), esc(meta)))
    return ('<section class="blk" id="d-%s">%s<div class="bwrap">%s</div></section>'
            % (esc(d["id"]), head, "".join(sub_html(s) for s in d["subs"])))


def path_html(path, use_band=False):
    """路径视图：阶段（左粘性头）→ 学段/年级卡 → 有序条目（每条挂节点名）。
    use_band=True 时给每个阶段带 data-band，供英语视图按小学（含学前）/ 初中 / 高中切换。"""
    idx = LT.node_index()
    out = []
    for st in path["stages"]:
        battr = (' data-band="%s"' % esc(st.get("band", ""))) if use_band else ""
        out.append('<div class="stg"%s><div class="stgh"><span class="bno">%s</span><h2>%s</h2>'
                   '<i>%s</i><p class="stgr">%s</p><p>%s</p></div><div class="stgb">'
                   % (battr, esc(st["range"]), esc(st["cn"]), esc(st["en"]),
                      esc(st.get("tag") or st["range"]), esc(st["blurb"])))
        for g in st["grades"]:
            glabel = "学前 K" if g["g"] == "K" else g["g"]
            rows = []
            for it in g["items"]:
                refs = []
                for r in it["refs"]:
                    _d, _s, c = idx[r]
                    refs.append('<span class="ref">%s</span>' % esc(c["n"]))
                rows.append('<li><b>%s</b><i>%s</i><span class="refs">→ %s</span></li>'
                            % (esc(it["n"]), esc(it["en"]), " ".join(refs)))
            out.append('<div class="gcard"><h3>%s <span class="gage">%s</span><span class="cnum">%d 条</span></h3>'
                       '<ol class="gitems">%s</ol></div>'
                       % (esc(glabel), esc(g["age"]), len(g["items"]), "".join(rows)))
        out.append("</div></div>")
    return "".join(out)


def band_stats():
    """每个学段带的条数与挂到的节点数（按 PATH_EN_US 现算，不写死）。"""
    out = []
    for key, label, rng, age in LT.EN_BANDS:
        items = [it for st, g, it in LT.iter_path_items() if st.get("band") == key]
        nodes = set(r for it in items for r in it["refs"])
        out.append({"key": key, "label": label, "range": rng, "age": age,
                    "items": len(items), "nodes": len(nodes)})
    return out


CSS = """
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:var(--paper);color:var(--ink);
    font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;
    font-size:14.5px;line-height:1.68;-webkit-font-smoothing:antialiased}
  a{color:var(--brand);text-decoration:none}
  a:hover{text-decoration:underline}
  .wrap{max-width:1440px;margin:0 auto;padding:30px 20px 64px}
  .top{display:flex;justify-content:space-between;align-items:baseline;gap:16px;
    padding-bottom:10px;border-bottom:1px solid var(--line);margin-bottom:26px}
  .top .kicker{margin:0;font-size:11.5px;letter-spacing:.16em;color:var(--brand)}
  .top .right{display:flex;align-items:baseline;gap:16px;font-size:12.5px;color:var(--muted)}
  .tlinks{display:flex;align-items:baseline;gap:6px 14px;font-size:12.5px;color:var(--muted)}
  .tlinks input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
  .tlinks label{cursor:pointer;color:var(--muted);white-space:nowrap}
  .tlinks input:checked + label{color:var(--brand);font-weight:600}
  .tlinks input:focus-visible + label{outline:2px solid var(--brand);outline-offset:2px}
  .top .back{font-size:12.5px;color:var(--muted);white-space:nowrap}
  h1{margin:0 0 10px;font-size:26px;line-height:1.36;letter-spacing:.005em}
  .lede{margin:0 0 16px;max-width:92ch;font-size:13.6px;color:#5f5f67}
  .lede b{color:var(--ink);font-weight:600}

  /* 白卡目录：与 math-taxonomy 同一套（.toc/.tgrp/.trow/.tno/.tlines/.tsb） */
  .toc{display:flex;flex-direction:column;gap:0;margin:0 0 18px;padding:12px 16px 13px;
    border:1px solid var(--line);border-radius:var(--radius);background:var(--card)}
  .tgrp{padding:9px 0 7px;border-top:1px dashed var(--line-soft)}
  .tgrp:first-child{border-top:none;padding-top:2px}
  .trow{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
  .tno{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;
    color:var(--ink);min-width:186px}
  .tno span{display:inline-flex;align-items:center;justify-content:center;
    width:20px;height:20px;border:1px solid var(--line);border-radius:999px;
    font-size:11px;color:var(--muted);font-weight:400}
  .tno a{color:var(--ink);text-decoration:none}
  .tno a:hover{color:var(--brand)}
  .tlines{list-style:none;display:flex;flex-direction:column;gap:4px;margin:5px 0 0 28px;padding:0}
  .tlines li{display:flex;flex-wrap:wrap;align-items:center;gap:4px 7px}
  .tbnq{font-size:10.8px;color:#a2a2aa;letter-spacing:.06em;min-width:44px}
  .tsb{font-size:10.5px;color:#63636b;border:1px solid var(--line-soft);border-radius:4px;
    padding:0 6px;background:#fbfbfc}
  .tsb:hover{border-color:var(--brand);color:var(--brand);text-decoration:none}
  .tsb.e{border-style:dashed;color:#9a9aa2;background:transparent}
  .tmeta{margin-left:auto;font-size:11.2px;color:var(--muted);white-space:nowrap}

  .view{display:block}
  @supports selector(body:has(*)){
    .view{display:none}
    body:has(#v-tree:checked) .view[data-v="tree"],
    body:has(#v-zh:checked) .view[data-v="zh"],
    body:has(#v-path:checked) .view[data-v="path"]{display:block}
  }

  /* 英语阶梯按学段分带（D-839，同 math-taxonomy 的 小学 / 初中 / 高中） */
  .bandlinks{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;
    font-size:12.5px;color:var(--muted);margin:0 0 8px}
  .bandlinks input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
  .bandlinks label{cursor:pointer;color:var(--muted);white-space:nowrap}
  .bandlinks input:checked + label{color:var(--brand);font-weight:600}
  .bandlinks input:focus-visible + label{outline:2px solid var(--brand);outline-offset:2px}
  .bn{display:none}
  .bn[data-band="all"]{display:block}
  @supports selector(body:has(*)){
    body:has(#b-pri:checked) .bn[data-band="all"],
    body:has(#b-jr:checked) .bn[data-band="all"],
    body:has(#b-hs:checked) .bn[data-band="all"]{display:none}
    body:has(#b-pri:checked) .bn[data-band="pri"],
    body:has(#b-jr:checked) .bn[data-band="jr"],
    body:has(#b-hs:checked) .bn[data-band="hs"]{display:block}
    body:has(#b-pri:checked) .view[data-v="path"] .stg:not([data-band="pri"]),
    body:has(#b-jr:checked) .view[data-v="path"] .stg:not([data-band="jr"]),
    body:has(#b-hs:checked) .view[data-v="path"] .stg:not([data-band="hs"]){display:none}
  }

  .legend{list-style:none;padding:0;margin:0 0 18px;display:flex;flex-wrap:wrap;
    align-items:center;gap:6px 22px;font-size:12.2px;color:#6a6a72}
  .legend li{display:flex;align-items:center;gap:7px}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;flex:none}
  .dot.fill{background:var(--brand)}
  .kb{display:inline-block;font-size:10.8px;line-height:1.55;padding:0 7px;
    border-radius:999px;border:1px solid transparent;white-space:nowrap}
  .kb-same{color:#1f5d52;background:#e8f2f0;border-color:#c3ddd7}
  .kb-diff{color:#8a4d12;background:#fcf2e4;border-color:#edd2ae}
  .kb-only_en{color:#1e4f8a;background:#eaf2fb;border-color:#c9dcf2}
  .kb-only_cn{color:#6b2f8a;background:#f4ecfb;border-color:#dfc9f2}

  .blk{display:grid;grid-template-columns:212px 1fr;gap:20px;padding:26px 0 10px;
    border-top:1px solid var(--line-soft);scroll-margin-top:14px}
  .blk:first-of-type{border-top:none}
  .bhead{position:sticky;top:10px;align-self:start}
  .bno{display:inline-block;font-size:11px;letter-spacing:.1em;color:var(--muted);
    border:1px solid var(--line);border-radius:999px;padding:1px 9px;margin-bottom:8px}
  .bhead h2{margin:0 0 2px;font-size:19px;line-height:1.3}
  .bhead i{display:block;font-style:normal;font-size:11.5px;color:var(--muted);
    letter-spacing:.03em;margin-bottom:8px}
  .bhead p{margin:0 0 7px;font-size:12.2px;color:#65656d;font-family:var(--kai);line-height:1.7}
  .bmeta{font-size:11.5px;color:var(--muted)}
  .bwrap{display:flex;flex-direction:column;gap:13px}

  .card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
    padding:14px 17px 15px;box-shadow:var(--shadow);scroll-margin-top:14px}
  .card.empty{background:transparent;box-shadow:none;border-style:dashed;padding:10px 16px 11px}
  .card h3{margin:0;font-size:15.5px;line-height:1.4;display:flex;flex-wrap:wrap;
    align-items:baseline;gap:4px 9px}
  .card h3 i{font-style:normal;font-weight:400;font-size:12px;color:var(--muted)}
  .card h3 .cnum{margin-left:auto;font-weight:400;font-size:11.5px;color:var(--muted);white-space:nowrap}
  .card .sb{margin:3px 0 0;font-size:12px;color:#6a6a72;font-family:var(--kai)}

  /* 节点表：与 math-taxonomy 的 .cx 概念表同体例（5 列） */
  .tbl{margin-top:9px;overflow-x:auto}
  .cx{width:100%;border-collapse:collapse;font-size:12px;line-height:1.62}
  .cx caption{caption-side:top;text-align:left;font-size:10.6px;letter-spacing:.06em;
    color:#9a9aa2;padding:0 0 4px}
  .cx th{text-align:left;font-weight:600;font-size:11px;letter-spacing:.05em;color:#6a6a72;
    padding:5px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
  .cx td{vertical-align:top;padding:7px 8px;border-bottom:1px solid var(--line-soft)}
  .cx tr:last-child td{border-bottom:none}
  .cx td.c1{width:13%;font-weight:600;color:var(--ink)}
  .cx td.c1 b{display:block;font-size:12.8px;font-weight:600}
  .cx td.c1 i{display:block;font-style:normal;font-weight:400;font-size:11px;color:var(--muted)}
  .cx td.c1 .kb{margin-top:4px}
  .cx td.c2{width:16%;color:#4a4a52;font-size:11.8px}
  .cx td.c3{width:38%}
  .cx td.c4{width:12%;color:#5f5f67}
  .cx td.c4 .agv{display:block}
  .cx td.c4 .gg{display:block;font-size:10.5px;color:#9a9aa2;letter-spacing:.01em}
  .cx td.c5{width:21%;font-size:10.6px;line-height:1.66;color:#5f5f67}
  .cx td.c5 .bk{display:block}
  .cx td.c5 .bk-cn{color:#4b6b52}
  .cx td.c5 .bk-tb{color:#8a8a92}
  .cx td.c5 .bk-ov{color:#7a6248}
  .cx td.c5 .bk-na{color:#a0a0a8}
  .cx tr:target td{background:#fffbe9}
  .im{margin:0 0 4px;font-size:12.2px;line-height:1.72;color:#3a3a42}
  .im:last-child{margin-bottom:0}
  .im em{font-style:normal;font-size:10.4px;border-radius:3px;padding:0 5px;
    margin-right:6px;white-space:nowrap;border:1px solid transparent}
  .im.zh em{color:var(--brand-deep);background:var(--brand-soft);border-color:var(--brand-line)}
  .im.en em{color:#1e4f8a;background:#eaf2fb;border-color:#c9dcf2}

  /* 路径视图（语文课标 / 英语 K–12 阶梯共用） */
  .stg{display:grid;grid-template-columns:212px 1fr;gap:20px;padding:26px 0 10px;
    border-top:1px solid var(--line-soft)}
  .stg:first-of-type{border-top:none}
  .stgh{position:sticky;top:10px;align-self:start}
  .stgh h2{margin:0 0 2px;font-size:18px;line-height:1.35}
  .stgh i{display:block;font-style:normal;font-size:11.5px;color:var(--muted);margin-bottom:6px}
  .stgh .stgr{font-size:12.2px;color:var(--brand);font-weight:600;margin:0 0 5px}
  .stgh p:last-child{margin:0;font-size:12.2px;color:#65656d;font-family:var(--kai);line-height:1.7}
  .stgb{display:flex;flex-direction:column;gap:12px}
  .gcard{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
    padding:11px 16px 12px;box-shadow:var(--shadow)}
  .gcard h3{margin:0 0 2px;font-size:14.5px;line-height:1.45;display:flex;flex-wrap:wrap;
    align-items:baseline;gap:4px 9px}
  .gcard .gage{font-weight:400;font-size:11.8px;color:var(--muted)}
  .gcard .cnum{margin-left:auto;font-weight:400;font-size:11.5px;color:var(--muted)}
  .gitems{margin:6px 0 0;padding-left:20px}
  .gitems li{margin:4px 0;font-size:12.8px;line-height:1.7;color:#2f2f36}
  .gitems li b{font-weight:600}
  .gitems li i{font-style:normal;color:var(--muted);font-size:11.8px;margin-left:7px}
  .gitems .refs{display:inline-flex;flex-wrap:wrap;gap:3px 5px;margin-left:7px;align-items:center;
    font-size:11.5px;color:#6a6a72}
  .gitems .ref{border:1px solid var(--line-soft);border-radius:4px;padding:0 6px;background:#fbfbfc;white-space:nowrap}

  footer{margin-top:34px;padding-top:12px;border-top:1px solid var(--line-soft);
    font-size:11.5px;color:var(--muted);line-height:1.8}
  @media(max-width:820px){
    .blk,.stg{grid-template-columns:1fr}
    .bhead,.stgh{position:static}
  }
  @media print{
    html,body{background:#fff}
    .top .right,.toc,.tlinks,.bandlinks{display:none}
    .bhead,.stgh{position:static}
    .card,.gcard{box-shadow:none;break-inside:avoid}
    .tbl{overflow:visible}
    .cx{font-size:10.4px}
    .cx tr{break-inside:avoid}
    .view[data-v="path"] .stg{display:grid!important}
    .bn{display:none!important}
    .bn[data-band="all"]{display:block!important}
  }
"""


def build_page():
    LT.check(verbose=False)
    c = LT.counts()
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
    nav_rows = []
    for i, d in enumerate(LT.DOMAINS):
        chips = "".join('<a class="tsb%s" href="#s-%s">%s</a>'
                        % ("" if s["concepts"] else " e", esc(s["id"]), esc(s["cn"]))
                        for s in d["subs"])
        nodes = sum(len(s["concepts"]) for s in d["subs"])
        nav_rows.append('<div class="tgrp"><div class="trow">'
                        '<div class="tno"><span>%02d</span><a href="#d-%s">%s</a></div>'
                        '<span class="tmeta">%d 条节点</span>'
                        '</div><ul class="tlines"><li><span class="tbnq">子域</span>%s</li></ul>'
                        '</div>' % (i + 1, esc(d["id"]), esc(d["cn"]), nodes, chips))
    nav = '<nav class="toc" aria-label="七域目录">%s</nav>' % "".join(nav_rows)
    leg = (("same", "两语都有，做法相近"), ("diff", "两语都有，做法不同"),
           ("only_en", "英语有形态、汉语无（中文行写了替代手段）"),
           ("only_cn", "汉语有形态、英语无（English 行写了替代手段）"))
    legend = (('<ul class="legend">'
               '<li><span class="dot fill"></span>子域：已铺双语实现（%d / %d）</li>'
               '<li>两语实现关系：</li>' % (c["filled_subs"], c["subs"]))
              + "".join('<li>%s%s</li>' % (kind_badge(k), esc(txt)) for k, txt in leg)
              + '</ul>')
    lede = ('<p class="lede">语文与 English 共用这棵<b>主干</b>：<b>七域</b>从「声音」排到「交际」，'
            '域里分子域，子域里是概念节点；每个节点下不建两棵树，只写<b>两行实现</b>——'
            '<b>中文</b>行与 <b>English</b> 行，右上角标出两语的关系（相通 / 手段不同 / 仅英语有形态 / 仅汉语有形态）。'
            '本页三个视图：<b>七域体系</b>（%d 条双语节点，%d 个子域全部铺满）、'
            '<b>语文课标路径</b>（义教课标 2022 四学段 + 高中课标三类课程，%d 条）与 '
            '<b>英语 K–12 阶梯</b>（美国 CCSS 语法线，%d 条，可按小学（含学前 K）／初中／高中切换）。'
            '每条节点的<b>「建议掌握」「出处」</b>两列由两条路径自动汇总（不手写）：语文取最早出现的学段/任务群，'
            '英语取挂到的 CCSS 年级，未挂到的写「未列」；年级与年龄仍只属于「路径」，不进树的层级。</p>'
            % (c["nodes"], c["filled_subs"], c["zitems"], c["items"]))
    blocks = "".join(domain_html(i + 1, d) for i, d in enumerate(LT.DOMAINS))
    foot = ('<footer>L-001 · 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 语文课标路径 %d 条 / 英语阶梯 %d 条。'
            '体例：主干共用；节点表五列（概念 · 做法 · 中文 / English 实现 · 建议掌握 · 出处），与 math-taxonomy 概念表同体例。'
            '出处只到课标学段 / 学习任务群名与 CCSS 年级，不标教材页码。<br>'
            '数据层 <code>scripts/lang_taxonomy.py</code>，构建 <code>scripts/build_lang_taxonomy_page.py</code>'
            '（同时生成 <code>docs/lang-taxonomy-map.md</code> 与 <code>docs/lang-taxonomy-zh-map.md</code>）。</footer>'
            % (c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["zitems"], c["items"]))
    tree_view = ('<div class="view" data-v="tree">\n%s\n%s\n\n%s\n</div>'
                 % (legend, nav, blocks))
    zh_view = ('<div class="view" data-v="zh">\n<p class="lede">这一份是<b>语文自己的路径</b>（不是另一棵树）：'
               '义务教育语文课程标准（2022 年版）四个学段要求，加普通高中语文课程标准（2017 年版 2020 年修订）'
               '的 18 个学习任务群（必修 7 / 选择性必修 9 / 选修 9），共 %d 条；每条后面挂它落在七域树上的节点名。'
               '七域体系里每条节点的「建议掌握」与「出处」就是从这条路径和英语阶梯汇总出来的。</p>\n%s\n</div>'
               % (c["zitems"], path_html(LT.PATH_ZH_CN)))
    bs = band_stats()
    bandlinks = ('<div class="bandlinks" role="group" aria-label="英语阶梯按学段看">'
                 '<span>按学段看：</span>'
                 '<input type="radio" name="b" id="b-all" checked><label for="b-all">全览（%d 条）</label>'
                 % c["items"])
    bandlinks += "".join('<input type="radio" name="b" id="b-%s"><label for="b-%s">%s（%d 条）</label>'
                         % (b["key"], b["key"], esc(b["label"]), b["items"]) for b in bs)
    bandlinks += '</div>'
    all_note = ('<p class="lede bn" data-band="all">这一份是<b>英语路径</b>，不是另一棵树：'
                '英语母语（美国）按 CCSS 语法线从学前 K 排到高中，共 %d 条，每条后面挂它落在七域树上的节点名。'
                '上面可按中国学段切着看：<b>小学（含学前 K）</b>／<b>初中</b>／<b>高中</b>（与数学页同学段口径）。'
                '拿它可以反推汉语对应——汉语这边无形态的（复数、时态、格、级）标「仅英语有形态」并写明替代手段，'
                '两边都教的（病句、标点、修辞）标「相通」或「手段不同」。</p>' % c["items"])
    band_notes = []
    for b in bs:
        band_notes.append('<p class="lede bn" data-band="%s">这一份只留<b>%s（%s，%s）</b>的英语阶梯——共 '
                          '<b>%d 条</b>、挂 <b>%d 个节点</b>；按年级从低到高排开，每条后面挂它落在七域树上的节点名。'
                          '</p>' % (b["key"], esc(b["label"]), esc(b["range"]), esc(b["age"]),
                                    b["items"], b["nodes"]))
    path_view = ('<div class="view" data-v="path">\n%s\n%s\n%s\n%s\n</div>'
                 % (bandlinks, all_note, "".join(band_notes), path_html(LT.PATH_EN_US, use_band=True)))
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>语言分类体系 · L-001（七域共用 · 双语实现 · 语文课标 + 英语 K–12 双路径）</title>\n<style>\n%s\n%s\n</style>\n</head>\n<body>\n'
            '<div class="wrap">\n\n<div class="top">\n  <p class="kicker">语言 · 分类体系 · L-001</p>\n'
            '  <div class="right"><div class="tlinks">'
            '<input type="radio" name="v" id="v-tree" checked><label for="v-tree">七域体系</label>'
            '<input type="radio" name="v" id="v-zh"><label for="v-zh">语文课标路径</label>'
            '<input type="radio" name="v" id="v-path"><label for="v-path">英语 K–12 阶梯</label>'
            '</div><a class="back" href="index.html">← 回首页</a></div>\n</div>\n\n'
            '<h1>语言分类体系：七域共用主干，每个概念写「中文 / English」两行实现</h1>\n'
            '%s\n%s\n%s\n%s\n\n%s\n</div>\n</body>\n</html>\n'
            % (tokens, CSS, lede, tree_view, zh_view, path_view, foot))


def write_map_doc():
    """英语阶梯反推对照表：英语阶梯条目 → 挂接节点 → 关系 → 中文实现。由数据自动生成。"""
    idx = LT.node_index()
    rows = ["# 英语 K–12 阶梯 → 汉语对应反推表", "",
            "> 由 `scripts/build_lang_taxonomy_page.py` 从 `scripts/lang_taxonomy.py` 的 `PATH_EN_US` 自动生成（D-835）。",
            "> 左边是英语母语（美国 CCSS 语法线）的年级阶梯；中间是它挂到的七域树节点；右边是该节点的关系与中文实现。", ""]
    for st in LT.PATH_EN_US["stages"]:
        rows.append("## %s（%s）" % (st["cn"], st["range"]))
        rows.append("")
        rows.append("| 年级 | 英语阶梯条目 | 挂接节点 | 关系 | 中文实现 |")
        rows.append("| --- | --- | --- | --- | --- |")
        for g in st["grades"]:
            for it in g["items"]:
                seen, cells, refs, kinds = set(), [], [], []
                for r in it["refs"]:
                    if r in seen:
                        continue
                    seen.add(r)
                    _d, _s, c = idx[r]
                    refs.append("**%s**（%s）" % (c["n"], c["ne"]))
                    kinds.append(LT.KINDS[c["kind"]][0])
                    cells.append("%s：%s" % (c["n"], c["zh"]))
                rows.append("| %s（%s） | %s<br>%s | %s | %s | %s |" % (
                    g["g"], g["age"], it["n"].replace("|", "\\|"), it["en"],
                    "<br>".join(refs), "<br>".join(kinds), "<br>".join(cells)))
        rows.append("")
    rows.append("## 未被英语阶梯挂到的节点（汉语特有，或需由汉语自己的源另补）")
    rows.append("")
    rows.append("| 节点 | 所在域 / 子域 | 关系 | 中文实现 |")
    rows.append("| --- | --- | --- | --- |")
    ref_ids = set(r for _st, _g, it in LT.iter_path_items() for r in it["refs"])
    for d, s, c in LT.iter_nodes():
        if c["id"] not in ref_ids:
            rows.append("| %s（%s） | %s / %s | %s | %s |" % (
                c["n"], c["ne"], d["cn"], s["cn"], LT.KINDS[c["kind"]][0], c["zh"].replace("|", "\\|")))
    rows.append("")
    os.makedirs(os.path.dirname(MAP_MD), exist_ok=True)
    io.open(MAP_MD, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
    return len(rows)


def write_zh_map_doc():
    """语文课标路径对照表：学段/课程 → 课标条目 → 挂接节点 → 关系 → 中文实现。由数据自动生成。"""
    idx = LT.node_index()
    rows = ["# 语文课标路径 → 七域节点对照表", "",
            "> 由 `scripts/build_lang_taxonomy_page.py` 从 `scripts/lang_taxonomy.py` 的 `PATH_ZH_CN` 自动生成（D-838）。",
            "> 来源：义务教育语文课程标准（2022 年版）学段要求；普通高中语文课程标准（2017 年版 2020 年修订）学习任务群。",
            "> 左边是学段/课程与课标条目；中间是它挂到的七域树节点；右边是该节点的关系与中文实现（English 实现见页面）。", ""]
    for st in LT.PATH_ZH_CN["stages"]:
        rows.append("## %s（%s）" % (st["cn"], st["range"]))
        rows.append("")
        rows.append("| 学段 / 课程 | 课标条目 | 挂接节点 | 关系 | 中文实现 |")
        rows.append("| --- | --- | --- | --- | --- |")
        for g in st["grades"]:
            for it in g["items"]:
                seen, cells, refs, kinds = set(), [], [], []
                for r in it["refs"]:
                    if r in seen:
                        continue
                    seen.add(r)
                    _d, _s, c = idx[r]
                    refs.append("**%s**（%s）" % (c["n"], c["ne"]))
                    kinds.append(LT.KINDS[c["kind"]][0])
                    cells.append("%s：%s" % (c["n"], c["zh"]))
                rows.append("| %s（%s） | %s<br>%s | %s | %s | %s |" % (
                    g["g"], g["age"], it["n"].replace("|", "\\|"), it["en"],
                    "<br>".join(refs), "<br>".join(kinds), "<br>".join(cells)))
        rows.append("")
    rows.append("## 未被语文课标路径挂到的节点")
    rows.append("")
    zref = set(r for _st, _g, it in LT.iter_zh_items() for r in it["refs"])
    miss = [c for _d, _s, c in LT.iter_nodes() if c["id"] not in zref]
    if not miss:
        rows.append("无（%d 条节点全部被语文课标路径挂到）。" % LT.counts()["nodes"])
    else:
        rows.append("| 节点 | 所在域 / 子域 | 关系 | 中文实现 |")
        rows.append("| --- | --- | --- | --- |")
        for d, s, c in LT.iter_nodes():
            if c["id"] not in zref:
                rows.append("| %s（%s） | %s / %s | %s | %s |" % (
                    c["n"], c["ne"], d["cn"], s["cn"], LT.KINDS[c["kind"]][0], c["zh"].replace("|", "\\|")))
    rows.append("")
    os.makedirs(os.path.dirname(ZH_MAP_MD), exist_ok=True)
    io.open(ZH_MAP_MD, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
    return len(rows)


if __name__ == "__main__":
    LT.check()
    html = build_page()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write(html)
    n = write_map_doc()
    nz = write_zh_map_doc()
    c = LT.counts()
    print("写出 %s（%d 字节）· 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 语文路径 %d 条 / 英语阶梯 %d 条"
          % (OUT, len(html.encode("utf-8")), c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["zitems"], c["items"]))
    print("写出 %s（%d 行）" % (MAP_MD, n))
    print("写出 %s（%d 行）" % (ZH_MAP_MD, nz))
