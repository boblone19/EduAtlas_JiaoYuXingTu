# -*- coding: utf-8 -*-
"""数学结构总图：只读 math_taxonomy.BLOCKS，画成一张纯分类的横向树（无条数、无对照）。

产物 output/web/math-taxonomy.html —— 单文件、零 JS、零外链，双击即开。
它和 marble.html 的分工：这一页只回答「数学怎么分、哪一格先留着」；
条数、判定、覆盖全在 marble.html 与三份报告里。所以这里**不读** topics.json /
concepts.json / marble_map.json，只读名字、英文名、一句分类描述。
"""
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import math_taxonomy as MT                                       # noqa: E402

OUT = os.path.join(ROOT, "output", "web", "math-taxonomy.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")

errs = MT.check()
if errs:
    raise SystemExit("分类树有洞，先修 tree 再出页：\n  " + "\n  ".join(errs))

BLOCKS = MT.BLOCKS
N_BRANCH = sum(len(b.get("branches") or []) for b in BLOCKS)
N_SUB = sum(1 for _b, _br, _s in MT.iter_subs())
N_POS = (sum(len(b.get("empty") or []) for b in BLOCKS)
         + sum(len(br.get("empty") or []) for b in BLOCKS for br in b.get("branches", [])))


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pos_list(items, cls=""):
    return ('<ul class="pos %s">%s</ul>'
            % (cls, "".join("<li>%s</li>" % esc(x) for x in items)))


def branch_card(br):
    subs = br.get("subs") or []
    h = ['<div class="card br">',
         '<span class="lvl">分支</span>',
         '<h3>%s<i>%s</i></h3>' % (esc(br["cn"]), esc(br.get("en", "")))]
    if br.get("brief"):
        h.append('<p class="cb">%s</p>' % esc(br["brief"]))
    if subs:
        h.append('<div class="subs">')
        for s in subs:
            h.append('<div class="sub"><h4><span class="dot fill"></span>%s<i>%s</i></h4>'
                     % (esc(s["cn"]), esc(s.get("en", ""))))
            if s.get("brief"):
                h.append('<p>%s</p>' % esc(s["brief"]))
            h.append("</div>")
        h.append("</div>")
    if br.get("empty"):
        h.append('<div class="stack"><span class="lbl">结构位 %d</span>%s</div>'
                 % (len(br["empty"]), pos_list(br["empty"])))
    h.append("</div>")
    return "".join(h)


def sub_card(s):
    h = ['<div class="card br solo">',
         '<span class="lvl">子分支</span>',
         '<h3>%s<i>%s</i></h3>' % (esc(s["cn"]), esc(s.get("en", "")))]
    if s.get("brief"):
        h.append('<p class="cb">%s</p>' % esc(s["brief"]))
    h.append("</div>")
    return "".join(h)


def block_section(b):
    subs, branches, empty = b.get("subs") or [], b.get("branches") or [], b.get("empty") or []
    n_s = len(subs) + sum(len(br.get("subs") or []) for br in branches)
    n_p = len(empty) + sum(len(br.get("empty") or []) for br in branches)
    tail = []
    if n_s:
        tail.append("%d 子分支" % n_s)
    if n_p:
        tail.append("%d 结构位" % n_p)

    h = ['<section class="blk">',
         '<div class="bhead"><span class="bno">%s</span><h2>%s</h2><i>%s</i>'
         % (esc(b.get("no", "")), esc(b["cn"]), esc(b.get("en", "")))]
    if b.get("brief"):
        h.append('<p class="bb">%s</p>' % esc(b["brief"]))
    h.append('<span class="bmeta">%s</span></div>' % " · ".join(tail))
    h.append('<div class="bwrap">')
    for br in branches:
        h.append(branch_card(br))
    for s in subs:
        h.append(sub_card(s))
    if empty:
        h.append('<div class="card void"><span class="lvl">结构位</span>'
                 '<h3>%d 个分支先留着<i>本学段没有内容，不占条数</i></h3>'
                 '<div class="stack">%s</div></div>' % (len(empty), pos_list(empty)))
    h.append("</div></section>")
    return "".join(h)


CSS = """
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:var(--paper);color:var(--ink);
    font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;
    font-size:14.5px;line-height:1.68;-webkit-font-smoothing:antialiased}
  a{color:var(--brand);text-decoration:none}
  a:hover{text-decoration:underline}
  .wrap{max-width:1240px;margin:0 auto;padding:30px 22px 64px}
  .top{display:flex;justify-content:space-between;align-items:baseline;gap:16px;
    padding-bottom:10px;border-bottom:1px solid var(--line);margin-bottom:26px}
  .top .kicker{margin:0;font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;
    color:var(--brand)}
  .top .back{font-size:12.5px;color:var(--muted);white-space:nowrap}
  h1{margin:0 0 10px;font-size:26px;line-height:1.36;letter-spacing:.005em}
  .lede{margin:0 0 14px;max-width:88ch;font-size:13.6px;color:#5f5f67}
  .lede b{color:var(--ink);font-weight:600}
  .legend{list-style:none;padding:0;margin:0 0 26px;display:flex;flex-wrap:wrap;gap:6px 22px;
    font-size:12.2px;color:#6a6a72}
  .legend li{display:flex;align-items:center;gap:7px}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;flex:none}
  .dot.fill{background:var(--brand)}
  .dot.ept{background:transparent;border:1.5px solid #b9bcc6}

  .blk{display:grid;grid-template-columns:206px 1fr;gap:26px;padding:22px 0 6px;
    border-top:1px solid var(--line-soft)}
  .blk:first-of-type{border-top:none}
  .bhead .bno{display:inline-block;font-size:11.5px;letter-spacing:.1em;color:var(--muted);
    border:1px solid var(--line);border-radius:999px;padding:1px 9px;margin-bottom:8px}
  .bhead h2{margin:0 0 2px;font-size:19px;line-height:1.3}
  .bhead i{display:block;font-style:normal;font-size:11.5px;color:var(--muted);
    letter-spacing:.03em;margin-bottom:8px}
  .bhead p.bb{margin:0 0 8px;font-size:12.4px;color:#65656d;
    font-family:var(--kai);line-height:1.72}
  .bmeta{font-size:11.5px;color:var(--muted)}

  .bwrap{position:relative;padding-left:24px;display:flex;flex-direction:column;gap:13px}
  .bwrap:before{content:"";position:absolute;left:7px;top:10px;bottom:10px;
    border-left:1px solid var(--line)}

  .card{position:relative;background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:14px 17px 15px;box-shadow:var(--shadow)}
  .card:before{content:"";position:absolute;left:-17px;top:25px;width:17px;
    border-top:1px solid var(--line)}
  .card:after{content:"";position:absolute;left:-22px;top:21px;width:7px;height:7px;
    border-radius:50%;background:var(--brand);box-shadow:0 0 0 2px var(--paper)}
  .card.void:after{background:var(--paper);border:1.5px solid #b9bcc6}
  .card h3{margin:0 0 4px;font-size:15px;line-height:1.4}
  .card h3 i{font-style:normal;font-weight:400;font-size:11.2px;color:var(--muted);
    margin-left:8px;letter-spacing:.02em}
  .card .lvl{display:inline-block;font-size:10.4px;letter-spacing:.1em;color:var(--muted);
    text-transform:uppercase;margin-bottom:5px}
  .card p.cb{margin:0 0 11px;font-size:12.2px;color:#6a6a72;
    font-family:var(--kai);line-height:1.7}

  .subs{display:grid;grid-template-columns:repeat(auto-fit,minmax(212px,1fr));
    gap:12px 20px;margin:2px 0 0}
  .sub{padding-left:12px;border-left:1px dashed var(--line)}
  .sub h4{margin:0 0 2px;font-size:13.4px;font-weight:600;display:flex;
    align-items:center;gap:7px;line-height:1.5}
  .sub h4 i{font-style:normal;font-weight:400;font-size:10.6px;color:var(--muted)}
  .sub p{margin:0;font-size:11.9px;color:#6a6a72;font-family:var(--kai);line-height:1.66}

  .stack{margin-top:10px;padding-top:9px;border-top:1px dashed var(--line-soft)}
  .lbl{display:block;font-size:10.6px;letter-spacing:.08em;color:var(--muted);
    margin-bottom:5px;text-transform:uppercase}
  .pos{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:5px}
  .pos li{font-size:11.4px;color:#7b7b84;border:1px dashed #d9dbe2;
    border-radius:999px;padding:1px 8px;background:#fbfbfc}
  .card.void h3{color:#6a6a72}

  footer{margin-top:34px;padding-top:14px;border-top:1px solid var(--line);
    font-size:11.6px;color:var(--muted);max-width:92ch}
  footer code{font-size:11px}
  @media print{
    body{background:#fff}
    .top .back{display:none}
    .card{box-shadow:none;break-inside:avoid}
    .blk{break-inside:avoid}
  }
  @media (max-width:780px){
    .blk{grid-template-columns:1fr;gap:14px}
    .bwrap{padding-left:16px}
    .card{flex:1 1 100%;min-width:0}
  }
"""

tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>数学结构总图 · 3 块 / %d 分支 / %d 子分支</title>
<style>
%s
%s
</style>
</head>
<body>
<div class="wrap">

<div class="top">
  <p class="kicker">数学 · 结构总图</p>
  <a class="back" href="marble.html">← 回对照页（看条数与判定）</a>
</div>

<h1>数学分成 3 个块、%d 个分支、%d 个子分支</h1>
<p class="lede">这一页只画结构：<b>谁在谁下面、哪一格先留着</b>。没有一个条数、没有一个判定——
那些在 <a href="marble.html">对照页</a> 与三份报告里。分类口径与扩展办法见
<code>docs/math-taxonomy.md</code>，改这棵树要先过 <code>python scripts/math_taxonomy.py</code> 的自检。
%s</p>
<ul class="legend">
  <li><span class="dot fill"></span>子分支：本学段有内容，实际挂数据的是这一层</li>
  <li><span class="dot ept"></span>结构位：位置先留着，本学段没有内容（不占条数）</li>
</ul>

%s

<footer>
  三块是数学的三大部门：<b>基础与逻辑</b>研究数学自身的规则、<b>纯数学</b>研究结构与空间、
  <b>应用与交叉</b>把数学用在不确定、数据、最优、计算、信息与风险上。
  分支从属关系按学科惯例排，子分支是能挂教学内容的那一层；虚线胶囊是本学段还没开的分支，
  位置留着，将来开高中册、大学先修册就往里填，不用改结构。
  这一页由 <code>scripts/build_math_taxonomy_page.py</code> 从 <code>scripts/math_taxonomy.py</code>
  的 <code>BLOCKS</code> 直接生成——只读名字与一句分类描述，不读任何条数。
</footer>
</div>
</body>
</html>
"""

body = "\n".join(block_section(b) for b in BLOCKS)
html = HTML % (N_BRANCH, N_SUB, tokens, CSS, N_BRANCH, N_SUB,
               "现在树上有 <b>%d 个子分支</b>、<b>%d 个结构位</b>。" % (N_SUB, N_POS), body)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）· 块 %d / 分支 %d / 子分支 %d / 结构位 %d"
      % (OUT, len(html.encode("utf-8")), len(BLOCKS), N_BRANCH, N_SUB, N_POS))
