# -*- coding: utf-8 -*-
"""语言分类体系页构建器（L-001 骨架 + 英语 K–12 阶梯，D-834 / D-835）

读 scripts/lang_taxonomy.py（唯一事实源），写：
  output/web/lang-taxonomy.html   一个文件、零 JS、两视图（七域体系 / 英语 K–12 阶梯）
  docs/lang-taxonomy-map.md       英语阶梯 → 节点 → 中文实现 的反推对照表
纸色 / 白卡 / 细线直接内联 web/templates/tokens.css，与站内其他页同一张纸。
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

import lang_taxonomy as LT

esc = lambda s: escape(s or "", quote=True)


def kind_badge(kind):
    return '<span class="kb kb-%s">%s</span>' % (kind, esc(LT.KINDS[kind][0]))


def node_html(c):
    return ('<div class="node" id="n-%s">'
            '<div class="nh"><b>%s</b><i>%s</i>%s</div>'
            '<p class="zh"><em>中文</em>%s</p>'
            '<p class="en"><em>English</em>%s</p>'
            '</div>' % (esc(c["id"]), esc(c["n"]), esc(c["ne"]), kind_badge(c["kind"]),
                        esc(c["zh"]), esc(c["en"])))


def sub_html(s):
    n = len(s["concepts"])
    if n:
        body = ('<h3>%s<i>%s</i><span class="cnum">%d 条</span></h3>'
                '%s<div class="nodes">%s</div>'
                % (esc(s["cn"]), esc(s["en"]), n,
                   ('<p class="sb">%s</p>' % esc(s["blurb"])) if s.get("blurb") else "",
                   "".join(node_html(c) for c in s["concepts"])))
        return '<div class="card" id="s-%s">%s</div>' % (esc(s["id"]), body)
    return ('<div class="card empty" id="s-%s"><h3>%s<i>%s</i><span class="cnum">骨架占位</span></h3>'
            '<p class="ph">本子域只落名字，双语实现待铺。</p></div>'
            % (esc(s["id"]), esc(s["cn"]), esc(s["en"])))


def domain_html(i, d):
    nodes = sum(len(s["concepts"]) for s in d["subs"])
    filled = sum(1 for s in d["subs"] if s["concepts"])
    meta = "子域 %d · 概念节点 %d" % (len(d["subs"]), nodes)
    if not filled:
        meta += " · 骨架占位"
    head = ('<div class="bhead"><span class="bno">%02d / 07</span><h2>%s</h2><i>%s</i>'
            '<p>%s</p><div class="bmeta">%s</div></div>'
            % (i, esc(d["cn"]), esc(d["en"]), esc(d["blurb"]), esc(meta)))
    return ('<section class="blk" id="d-%s">%s<div class="bwrap">%s</div></section>'
            % (esc(d["id"]), head, "".join(sub_html(s) for s in d["subs"])))


def ladder_html():
    """第二视图：英语母语 K–12 阶梯，每条挂到树上节点名（不链到隐藏视图，只列节点名）。"""
    idx = LT.node_index()
    out = []
    for st in LT.PATH_EN_US["stages"]:
        out.append('<div class="stg"><div class="stgh"><span class="bno">%s</span><h2>%s</h2>'
                   '<i>%s</i><p class="stgr">%s</p><p>%s</p></div><div class="stgb">'
                   % (esc(st["range"]), esc(st["cn"]), esc(st["en"]), esc(st["range"]), esc(st["blurb"])))
        for g in st["grades"]:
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
                       % (esc(g["g"]), esc(g["age"]), len(g["items"]), "".join(rows)))
        out.append("</div></div>")
    return "".join(out)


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
    body:has(#v-path:checked) .view[data-v="path"]{display:block}
  }

  .legend{list-style:none;padding:0;margin:0 0 18px;display:flex;flex-wrap:wrap;
    align-items:center;gap:6px 22px;font-size:12.2px;color:#6a6a72}
  .legend li{display:flex;align-items:center;gap:7px}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;flex:none}
  .dot.fill{background:var(--brand)}
  .dot.ept{background:transparent;border:1.5px solid #b9bcc6}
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
  .card .ph{margin:5px 0 0;font-size:12px;color:var(--muted)}
  .nodes{margin:9px 0 0}
  .node{padding:9px 0 10px;border-top:1px solid var(--line-soft);scroll-margin-top:14px}
  .node:first-child{border-top:none}
  .node:last-child{padding-bottom:1px}
  .node:target{background:#fffbe9;margin:0 -8px;padding-left:8px;padding-right:8px;border-radius:3px}
  .nh{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 9px}
  .nh b{font-size:13.6px;font-weight:600;color:var(--ink)}
  .nh i{font-style:normal;font-size:11.8px;color:var(--muted)}
  .nh .kb{margin-left:auto}
  .node p{margin:4px 0 0;font-size:12.8px;line-height:1.74;color:#3a3a42}
  .node p em{font-style:normal;font-size:10.6px;border-radius:3px;padding:0 5px;
    margin-right:7px;white-space:nowrap;border:1px solid transparent}
  .node p.zh em{color:var(--brand-deep);background:var(--brand-soft);border-color:var(--brand-line)}
  .node p.en em{color:#1e4f8a;background:#eaf2fb;border-color:#c9dcf2}

  /* 第二视图：英语 K–12 阶梯 */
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
    .top .right,.toc,.tlinks{display:none}
    .bhead,.stgh{position:static}
    .card,.gcard{box-shadow:none;break-inside:avoid}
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
    legend = ('<ul class="legend">'
              '<li><span class="dot fill"></span>子域：已铺双语实现</li>'
              '<li><span class="dot ept"></span>子域：骨架占位（只落名字）</li>'
              '<li>两语实现关系：</li>'
              + "".join('<li>%s%s</li>' % (kind_badge(k), esc(txt)) for k, txt in leg)
              + '</ul>')
    lede = ('<p class="lede">语文与 English 共用这棵<b>主干</b>：<b>七域</b>从「声音」排到「交际」，'
            '域里分子域，子域里是概念节点；每个节点下不建两棵树，只写<b>两行实现</b>——'
            '<b>中文</b>行与 <b>English</b> 行，右上角标出两语的关系（相通 / 手段不同 / 仅英语有形态 / 仅汉语有形态）。'
            '本页两个视图：<b>七域体系</b>（已有 %d 条双语节点，其中语法与句法按英语 K–12 阶梯逐条反推回填）'
            '与 <b>英语 K–12 阶梯</b>（英语母语 · 美国 CCSS 语法线按年级排的 %d 条，每条挂到树上节点）。'
            '年级与年龄只属于「路径」，不写进树。</p>' % (c["nodes"], c["items"]))
    blocks = "".join(domain_html(i + 1, d) for i, d in enumerate(LT.DOMAINS))
    foot = ('<footer>L-001 骨架 · 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 英语阶梯 %d 条。'
            '体例：主干共用；节点名（中文＋English）一行；中文实现、English 实现各一行；缺形态写替代手段。'
            '树与路径分开：本页不写年龄与教材出处。<br>'
            '数据层 <code>scripts/lang_taxonomy.py</code>，构建 <code>scripts/build_lang_taxonomy_page.py</code>'
            '（同时生成 <code>docs/lang-taxonomy-map.md</code> 反推对照表）。</footer>'
            % (c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["items"]))
    tree_view = ('<div class="view" data-v="tree">\n%s\n%s\n\n%s\n</div>'
                 % (legend, nav, blocks))
    path_view = ('<div class="view" data-v="path">\n<p class="lede">这一份是<b>路径</b>，不是另一棵树：'
                 '英语母语（美国）按 CCSS 语法线从幼儿园排到高中，共 %d 条，每条后面挂它落在七域树上的节点名。'
                 '拿它可以反推汉语对应——汉语这边无形态的（复数、时态、格、级）标「仅英语有形态」并写明替代手段，'
                 '两边都教的（病句、标点、修辞）标「相通」或「手段不同」。</p>\n%s\n</div>'
                 % (c["items"], ladder_html()))
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>语言分类体系 · L-001（七域共用 · 双语实现 · 英语 K–12 阶梯）</title>\n<style>\n%s\n%s\n</style>\n</head>\n<body>\n'
            '<div class="wrap">\n\n<div class="top">\n  <p class="kicker">语言 · 分类体系 · L-001</p>\n'
            '  <div class="right"><div class="tlinks">'
            '<input type="radio" name="v" id="v-tree" checked><label for="v-tree">七域体系</label>'
            '<input type="radio" name="v" id="v-path"><label for="v-path">英语 K–12 阶梯</label>'
            '</div><a class="back" href="index.html">← 回首页</a></div>\n</div>\n\n'
            '<h1>语言分类体系：七域共用主干，每个概念写「中文 / English」两行实现</h1>\n'
            '%s\n%s\n%s\n\n%s\n</div>\n</body>\n</html>\n'
            % (tokens, CSS, lede, tree_view, path_view, foot))


def write_map_doc():
    """反推对照表：英语阶梯条目 → 挂接节点 → 关系 → 中文实现。由数据自动生成，避免与页面走样。"""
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


if __name__ == "__main__":
    LT.check()
    html = build_page()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write(html)
    n = write_map_doc()
    c = LT.counts()
    print("写出 %s（%d 字节）· 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 英语阶梯 %d 条"
          % (OUT, len(html.encode("utf-8")), c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["items"]))
    print("写出 %s（%d 行）" % (MAP_MD, n))
