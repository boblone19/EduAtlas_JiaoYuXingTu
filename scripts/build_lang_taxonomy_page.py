# -*- coding: utf-8 -*-
"""语言分类体系页构建器（L-001 骨架，D-834）

读 scripts/lang_taxonomy.py（唯一事实源），写 output/web/lang_taxonomy.html。
一个文件、零 JS；纸色 / 白卡 / 细线直接内联 web/templates/tokens.css，与站内其他页同一张纸。
"""
import os
import sys
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "lang-taxonomy.html")

import lang_taxonomy as LT

esc = lambda s: escape(s or "", quote=True)


def kind_badge(kind):
    label = LT.KINDS[kind][0]
    return '<span class="kb kb-%s">%s</span>' % (kind, esc(label))


def node_html(c):
    return ('<div class="node">'
            '<div class="nh"><b>%s</b><i>%s</i>%s</div>'
            '<p class="zh"><em>中文</em>%s</p>'
            '<p class="en"><em>English</em>%s</p>'
            '</div>' % (esc(c["n"]), esc(c["ne"]), kind_badge(c["kind"]),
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


CSS = """
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:var(--paper);color:var(--ink);
    font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;
    font-size:14.5px;line-height:1.68;-webkit-font-smoothing:antialiased}
  a{color:var(--brand);text-decoration:none}
  a:hover{text-decoration:underline}
  .wrap{max-width:1180px;margin:0 auto;padding:30px 20px 64px}
  .top{display:flex;justify-content:space-between;align-items:baseline;gap:16px;
    padding-bottom:10px;border-bottom:1px solid var(--line);margin-bottom:26px}
  .top .kicker{margin:0;font-size:11.5px;letter-spacing:.16em;color:var(--brand)}
  .top .back{font-size:12.5px;color:var(--muted);white-space:nowrap}
  h1{margin:0 0 10px;font-size:25px;line-height:1.38;letter-spacing:.005em}
  .lede{margin:0 0 14px;max-width:92ch;font-size:13.6px;color:#5f5f67}
  .lede b{color:var(--ink);font-weight:600}

  .legend{list-style:none;padding:0;margin:0 0 16px;display:flex;flex-wrap:wrap;
    align-items:center;gap:6px 20px;font-size:12.2px;color:#6a6a72}
  .legend li{display:flex;align-items:center;gap:6px}
  .kb{display:inline-block;font-size:10.8px;line-height:1.55;padding:0 7px;
    border-radius:999px;border:1px solid transparent;white-space:nowrap}
  .kb-same{color:#1f5d52;background:#e8f2f0;border-color:#c3ddd7}
  .kb-diff{color:#8a4d12;background:#fcf2e4;border-color:#edd2ae}
  .kb-only_en{color:#1e4f8a;background:#eaf2fb;border-color:#c9dcf2}
  .kb-only_cn{color:#6b2f8a;background:#f4ecfb;border-color:#dfc9f2}

  .domnav{list-style:none;display:flex;flex-wrap:wrap;gap:7px 8px;padding:0;margin:0 0 22px;font-size:12.5px}
  .domnav a{display:inline-block;border:1px solid var(--line);border-radius:999px;
    padding:1px 11px;background:var(--card);color:#4a4a52}
  .domnav a:hover{border-color:var(--brand);color:var(--brand);text-decoration:none}
  .domnav a b{font-weight:400;color:var(--muted);font-size:11px;margin-left:4px}

  .blk{display:grid;grid-template-columns:200px 1fr;gap:20px;padding:24px 0 10px;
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
    padding:13px 16px 14px;box-shadow:var(--shadow);scroll-margin-top:14px}
  .card.empty{background:transparent;box-shadow:none;border-style:dashed;padding:10px 16px 11px}
  .card h3{margin:0;font-size:15.5px;line-height:1.4;display:flex;flex-wrap:wrap;
    align-items:baseline;gap:4px 9px}
  .card h3 i{font-style:normal;font-weight:400;font-size:12px;color:var(--muted)}
  .card h3 .cnum{margin-left:auto;font-weight:400;font-size:11.5px;color:var(--muted);white-space:nowrap}
  .card .sb{margin:3px 0 0;font-size:12px;color:#6a6a72;font-family:var(--kai)}
  .card .ph{margin:5px 0 0;font-size:12px;color:var(--muted)}
  .nodes{margin:9px 0 0}
  .node{padding:9px 0 10px;border-top:1px solid var(--line-soft)}
  .node:last-child{padding-bottom:1px}
  .nh{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 9px}
  .nh b{font-size:13.6px;font-weight:600;color:var(--ink)}
  .nh i{font-style:normal;font-size:11.8px;color:var(--muted)}
  .nh .kb{margin-left:auto}
  .node p{margin:4px 0 0;font-size:12.8px;line-height:1.74;color:#3a3a42}
  .node p em{font-style:normal;font-size:10.6px;border-radius:3px;padding:0 5px;
    margin-right:7px;white-space:nowrap;border:1px solid transparent}
  .node p.zh em{color:var(--brand-deep);background:var(--brand-soft);border-color:var(--brand-line)}
  .node p.en em{color:#1e4f8a;background:#eaf2fb;border-color:#c9dcf2}

  footer{margin-top:34px;padding-top:12px;border-top:1px solid var(--line-soft);
    font-size:11.5px;color:var(--muted);line-height:1.8}
  @media(max-width:820px){
    .blk{grid-template-columns:1fr}
    .bhead{position:static}
  }
  @media print{
    html,body{background:#fff}
    .top .back,.domnav{display:none}
    .bhead{position:static}
    .card{box-shadow:none;break-inside:avoid}
  }
"""


def build_page():
    LT.check(verbose=False)
    c = LT.counts()
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
    nav = "".join('<li><a href="#d-%s">%s<b>%d</b></a></li>'
                  % (esc(d["id"]), esc(d["cn"]), sum(len(s["concepts"]) for s in d["subs"]))
                  for d in LT.DOMAINS)
    leg = (("same", "两语都有，做法相近"), ("diff", "两语都有，做法不同"),
           ("only_en", "英语有形态、汉语无（中文行写了替代手段）"),
           ("only_cn", "汉语有形态、英语无（English 行写了替代手段）"))
    legend = ('<ul class="legend"><li>两语实现关系：</li>'
              + "".join('<li>%s%s</li>' % (kind_badge(k), esc(txt)) for k, txt in leg)
              + '</ul>')
    lede = ('<p class="lede">语文和 English 共用这一棵主干：<b>七域从「声音」一路排到「交际」</b>，'
            '域里分子域，子域里是概念节点。每个概念节点下不分成两棵树，而是写<b>两行实现</b>——'
            '<b>中文</b>一行为汉语里的做法，<b>English</b> 一行为英语里的做法；'
            '一方没有这种形态时，右上角标出并用「替代手段」说明它是靠什么表达的'
            '（例如复数：English 有 -s／-es 屈折，汉语无屈折，用「们」、数量词与语境）。'
            '本页是 <b>L-001 骨架 + 两片双语样例</b>：'
            '「语音与书写 → 书写与正字法」与「语法与句法 → 数与指称」已铺满（共 %d 条节点），'
            '其余五个域与 %d 个子域只落名字，等样例验收后再按域铺。</p>'
            % (c["nodes"], c["subs"] - c["filled_subs"]))
    blocks = "".join(domain_html(i + 1, d) for i, d in enumerate(LT.DOMAINS))
    foot = ('<footer>L-001 骨架试点 · 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d。'
            '体例：主干共用；节点名（中文＋English）一行；中文实现、English 实现各一行；'
            '缺形态写替代手段。<br>树与路径分开：年龄、年级、教材出处按身份另存，不写进这棵树。'
            '数据层 <code>scripts/lang_taxonomy.py</code>，本页由 <code>scripts/build_lang_taxonomy_page.py</code> 生成。</footer>'
            % (c["domains"], c["subs"], c["filled_subs"], c["nodes"]))
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>语言分类体系 · L-001 骨架（七域共用 · 双语实现）</title>\n<style>\n%s\n%s\n</style>\n</head>\n<body>\n'
            '<div class="wrap">\n\n<div class="top">\n  <p class="kicker">语言 · 分类体系 · L-001</p>\n'
            '  <a class="back" href="index.html">← 回首页</a>\n</div>\n\n'
            '<h1>语言分类体系：七域共用主干，每个概念写「中文 / English」两行实现</h1>\n'
            '%s\n%s\n<ul class="domnav">%s</ul>\n\n%s\n\n%s\n</div>\n</body>\n</html>\n'
            % (tokens, CSS, lede, legend, nav, blocks, foot))


if __name__ == "__main__":
    LT.check()
    html = build_page()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8", newline="\n").write(html)
    c = LT.counts()
    print("写出 %s（%d 字节）· 域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d"
          % (OUT, len(html.encode("utf-8")), c["domains"], c["subs"], c["filled_subs"], c["nodes"]))
