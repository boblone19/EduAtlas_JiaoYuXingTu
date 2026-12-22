# -*- coding: utf-8 -*-
"""化学概念地图：2 册 11 单元 × 8 条主题线，矩阵版。

D-232 新增，与 build_phymap.py 同一套画法：行 = 册，列 = 主题，格 = 单元。
化学只有 2 册、11 单元，行少格大，所以每格把单元名与目标条数都写全。

主题轴是我们自己切的（课标只有「科学探究／身边的化学物质／物质构成的奥秘／
物质的化学变化／化学与社会发展」五个一级主题），切法写死在 THEME，
「有单元没穿主题」直接报错。
"""
import json
import os
import sys
import collections
import io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gridmap  # noqa: E402  D-235：与数学同构的点阵渲染器

TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "chemmap.html")

BOOKS = [("chem-g9a", "九年级上册"), ("chem-g9b", "九年级下册")]

THEMES = [
    ("intro", "化学入门与实验", "仪器、基本操作、蜡烛与气体性质"),
    ("gas", "气体与碳", "空气与氧气、碳和碳的氧化物"),
    ("micro", "微观构成", "分子原子离子、元素、化学式"),
    ("water", "水与溶液", "水的组成与净化、溶解度、溶质质量分数"),
    ("calc", "化学计算", "质量守恒、化学方程式配平与计算"),
    ("metal", "金属与材料", "金属活动性、冶炼、金属资源"),
    ("acid", "酸碱盐", "常见酸碱、中和反应、盐与复分解"),
    ("society", "能源与社会", "燃料与能源、化学与生活"),
]

UNIT_THEME = {
    1: "intro",    # 走进化学世界
    2: "gas",      # 空气和氧气
    3: "micro",    # 物质构成的奥秘
    4: "water",    # 自然界的水
    5: "calc",     # 化学反应的定量关系
    6: "gas",      # 碳和碳的氧化物
    7: "society",  # 能源的合理利用与开发
    8: "metal",    # 金属和金属材料
    9: "water",    # 溶液
    10: "acid",    # 常见的酸、碱、盐
    11: "society",  # 化学与社会
}

# D-233：第二套轴——课标（2022 版）的五个学习主题，原文照抄。
# 注意版本：教材是 2024 新版，对的是 2022 版课标；2011 版的一级主题叫法不同
# （科学探究／身边的化学物质／物质构成的奥秘／物质的化学变化／化学与社会发展），
# 内容大体对应，这里一律用 2022 版的名字和分组。
GB5 = [
    ("inquiry", "科学探究与化学实验",
     "1.1 化学科学本质 · 1.2 实验探究 · 1.3 实验探究的思路与方法 · 1.4 科学探究的态度 · 1.5 学生必做实验"),
    ("prop", "物质的性质与应用",
     "2.1 物质的多样性 · 2.2 常见的物质（空气氧气二氧化碳／水和溶液／金属与金属矿物／常见的酸碱盐）· "
     "2.3 认识物质性质的思路与方法 · 2.4 广泛应用与化学品的合理使用"),
    ("struct", "物质的组成与结构",
     "3.1 物质的组成 · 3.2 元素、分子、原子与物质（元素／分子、原子／物质组成的表示）· "
     "3.3 认识物质的组成与结构的思路与方法 · 3.4 研究组成与结构的意义"),
    ("change", "物质的化学变化",
     "4.1 物质的变化与转化 · 4.2 化学反应及质量守恒定律（化学变化的特征及基本类型／定量关系与质量守恒）· "
     "4.3 认识化学反应的思路与方法 · 4.4 化学反应的应用价值及合理调控"),
    ("society", "化学与社会·跨学科实践",
     "5.1 化学与可持续发展 · 5.2 化学与资源、能源、材料、环境、健康 · "
     "5.3 化学、技术、工程融合解决跨学科问题的思路与方法 · 5.4 应对未来不确定性挑战"),
]

# 11 个单元逐单元挂课标学习主题（单元级主归属，一个单元只穿一个），依据写在行尾。
GB_UNIT = {
    1: "inquiry",   # 走进化学世界 → 1.2 实验探究、1.2.2 基本实验技能
    2: "prop",      # 空气和氧气 → 2.2.1 空气、氧气、二氧化碳
    3: "struct",    # 物质构成的奥秘 → 第 3 主题（分子原子离子、元素、化学式）
    4: "prop",      # 自然界的水 → 2.2.2 水和溶液（含「认识水的组成」）
    5: "change",    # 化学反应的定量关系 → 4.2 化学反应及质量守恒定律
    6: "prop",      # 碳和碳的氧化物 → 2.2.1
    7: "society",   # 能源的合理利用与开发 → 5.1 化学与可持续发展（燃料、能源）
    8: "prop",      # 金属和金属材料 → 2.2.3 金属与金属矿物
    9: "prop",      # 溶液 → 2.2.2 水和溶液
    10: "prop",     # 常见的酸、碱、盐 → 2.2.4 常见的酸、碱、盐
    11: "society",  # 化学与社会 → 第 5 主题
}


def collect():
    rows = []
    for book, bname in BOOKS:
        idx = json.load(open(os.path.join(ROOT, "data", "derived", "chem", book,
                                          "knowledge_index.json"), encoding="utf-8"))
        for u in idx["units_detail"]:
            t = UNIT_THEME.get(u["no"])
            if not t:
                raise SystemExit("单元没穿主题：%s 第 %s 单元 %s" % (book, u["no"], u["name"]))
            g = GB_UNIT.get(u["no"])
            if not g:
                raise SystemExit("单元没穿课标主题：%s 第 %s 单元 %s" % (book, u["no"], u["name"]))
            rows.append({"book": book, "book_name": bname, "no": u["no"],
                         "name": u["name"], "theme": t, "gb": g,
                         "goals": len(u.get("goals") or []),
                         "glist": u.get("goals") or []})
    if len(rows) != len(UNIT_THEME):
        raise SystemExit("单元数 %d ≠ 主题表 %d" % (len(rows), len(UNIT_THEME)))
    if len(GB_UNIT) != len(UNIT_THEME):
        raise SystemExit("课标主题表 %d 条 ≠ 单元数 %d" % (len(GB_UNIT), len(UNIT_THEME)))
    return rows


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TY_COLOR = {"concept": "#1e63b0", "skill": "#e08b3c"}
TY_CN = {"concept": "概念", "skill": "技能"}


def dot_payload(units):
    """点阵：纵轴 = 2 册，横轴 = 8 条主题线，一个点 = 一条单元目标原文（D-235）。"""
    bi = {b: i for i, (b, _) in enumerate(BOOKS)}
    ti = {t: i for i, (t, _, _) in enumerate(THEMES)}
    cells = collections.defaultdict(list)
    for u in units:
        for g in u["glist"]:
            text = g.get("text") or ""
            cells[(bi[u["book"]], ti[u["theme"]])].append({
                "r": 3.6 if len(text) < 34 else (4.5 if len(text) < 58 else 5.3),
                "c": TY_COLOR.get(g.get("type"), "#8a8275"),
                "tip": {"head": "%s · 第%d单元 %s" % (u["book_name"], u["no"], esc(u["name"])),
                        "title": esc(text),
                        "body": "",
                        "foot": "%s · %s" % (esc(g.get("from") or ""),
                                             TY_CN.get(g.get("type"), g.get("type") or ""))},
            })
    return gridmap.build([b[1] for b in BOOKS], [n for _, n, _ in THEMES], cells,
                         layer_gap=170, pad_bottom=132)


def matrix(units, themes=None, field="theme", cls=""):
    themes = themes if themes is not None else THEMES
    by = collections.defaultdict(list)
    for u in units:
        by[(u["book"], u[field])].append(u)
    tg = collections.Counter()
    bg = collections.Counter()
    for u in units:
        tg[u[field]] += u["goals"]
        bg[u["book"]] += u["goals"]
    head = "".join('<th>%s<span>%s</span></th>' % (esc(n), esc(sub)) for _, n, sub in themes)
    body = []
    for book, bname in BOOKS:
        cells = []
        for tid, _, _ in themes:
            got = by.get((book, tid), [])
            if not got:
                cells.append('<td class="empty"></td>')
                continue
            inner = "".join('<span class="ch"><b>第%d单元</b> %s<i>%d</i></span>'
                            % (u["no"], esc(u["name"]), u["goals"]) for u in got)
            cells.append('<td class="has%s">%s</td>' % (" hot" if len(got) > 1 else "", inner))
        body.append('<tr><th class="row">%s<span>%d 单元 · %d 条目标</span></th>%s</tr>'
                    % (esc(bname), sum(1 for u in units if u["book"] == book),
                       bg[book], "".join(cells)))
    foot = "".join('<td>%d</td>' % tg[t] for t, _, _ in themes)
    return ('<table class="mx%s"><thead><tr><th class="corner">主题 →<br>册 ↓</th>%s</tr></thead>'
            '<tbody>%s</tbody><tfoot><tr><th class="row">合计</th>%s</tr></tfoot></table>'
            % ((" " + cls) if cls else "", head, "".join(body), foot))


def cross_table(units):
    ours = {t: n for t, n, _ in THEMES}
    m = collections.Counter()
    for u in units:
        m[(u["gb"], u["theme"])] += u["goals"]
    rows = []
    for gid, gname, _ in GB5:
        parts = sorted([(ours[t], v) for (g, t), v in m.items() if g == gid],
                       key=lambda x: -x[1])
        chips = "".join('<span class="chip">%s<b>%d</b></span>' % (esc(n), v) for n, v in parts)
        nu = sum(1 for u in units if u["gb"] == gid)
        rows.append('<tr><th class="row">%s<span>%d 单元 · %d 条</span></th><td>%s</td></tr>'
                    % (esc(gname), nu, sum(v for _, v in parts), chips))
    return ('<table class="cx"><thead><tr><th class="corner">课标学习主题</th>'
            '<th>我方 8 条主题线落在它下面的（后面是条数）</th></tr></thead><tbody>%s</tbody></table>'
            % "".join(rows))


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    units = collect()
    total = sum(u["goals"] for u in units)
    tg = collections.Counter()
    for u in units:
        tg[u["theme"]] += u["goals"]
    top = tg.most_common(2)
    name_of = {t: n for t, n, _ in THEMES}
    gb = collections.Counter()
    m = collections.Counter()
    for u in units:
        gb[u["gb"]] += u["goals"]
        m[(u["gb"], u["theme"])] += u["goals"]
    gbname = {t: n for t, n, _ in GB5}
    gb_top = gb.most_common()
    prop = sorted([(name_of[t], v) for (g, t), v in m.items() if g == "prop"], key=lambda x: -x[1])
    verdict = (
        "课标轴把 8 条线压成 5 格：<b>「物质的性质与应用」一格吞掉 %d 条自定义线</b>（%s），"
        "合计 %d 条，是五格最厚的一格。自定义轴最厚的「%s」%d 条就落在它里面——"
        "所以「%s」最厚在课标轴上退成「常见的物质最厚」，颗粒度掉了一档。"
        "更要紧的是<b>「酸碱盐最后收口」这个结论在课标轴里看不见了</b>："
        "课标把空气、水、金属、酸碱盐一起放进「常见的物质」，它按「认识物质的思路」分组，不按教学顺序。"
        "反过来，「化学计算」被并进了「物质的化学变化」——质量守恒和方程式的定量关系本来就是变化主题里的一条。"
        "两种切法没有谁更对：讲教学顺序（哪块最后收口）用第一张，对标课标（这块在课标里叫什么）用第二张。"
    ) % (len(prop), "、".join(n for n, _ in prop), gb["prop"],
         name_of[top[0][0]], top[0][1], name_of[top[0][0]])
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>概念地图 · 化学：2 册 11 单元按 8 条主题线排开是什么形状</title>
<style>
%(tokens)s
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper,#f6f2e9);color:var(--ink,#22201c);
       font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
       line-height:1.6;-webkit-font-smoothing:antialiased}
  .wrap{max-width:1180px;margin:0 auto;padding:38px 20px 72px}
  .topline{margin:0 0 14px;font-size:12.5px;letter-spacing:.06em;color:var(--muted,#8a8275)}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand,#1e63b0);text-transform:uppercase}
  h1{margin:0 0 10px;font-size:30px;line-height:1.28;letter-spacing:-.01em}
  .lede{margin:0 0 22px;max-width:62ch;font-size:15px;color:#57534c}
  .scope{margin:0 0 24px;max-width:62ch;padding-left:13px;border-left:2px solid var(--brand,#1e63b0);
         font-size:13.5px;line-height:1.8;color:#6d675b}
  .scope b{color:#3f3b35;font-weight:600}
  .nav{margin:0 0 12px;font-size:12.5px;color:#8a8275}
  .nav a{color:var(--brand,#1e63b0);text-decoration:none;border-bottom:1px solid rgba(30,99,176,.22)}
  .stats{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px;padding:0;list-style:none}
  .stats li{padding:7px 13px;border:1px solid var(--brand-line,#cfd9e6);border-radius:999px;
            background:#fffdf8;font-size:13px;color:#3f3b35}
  .stats b{color:var(--brand,#1e63b0);font-weight:650}
  .mxwrap{overflow-x:auto;margin:0 0 10px}
  table.mx{border-collapse:separate;border-spacing:6px;table-layout:fixed;width:1242px}
  table.mx th{width:132px;font-weight:600;font-size:12.5px;color:#3f3b35;text-align:left;vertical-align:top}
  table.mx thead th{padding:6px 8px;background:#fffdf8;border:1px solid var(--line,#ecdfca);border-radius:8px}
  table.mx thead th span{display:block;margin-top:4px;font-weight:400;font-size:11px;color:#8a8275;line-height:1.5}
  table.mx th.corner{width:120px;background:transparent;border:none;color:#8a8275;font-size:11.5px;padding-top:10px}
  table.mx th.row{width:120px;padding:8px;background:#fffdf8;border:1px solid var(--line,#ecdfca);border-radius:8px}
  table.mx th.row span{display:block;margin-top:3px;font-weight:400;font-size:11px;color:#8a8275}
  table.mx td{width:132px;padding:9px;border:1px solid var(--line,#ecdfca);border-radius:8px;
              background:#fffdf8;font-size:12.5px;vertical-align:top;line-height:1.5}
  table.mx td.empty{background:repeating-linear-gradient(45deg,#fbf7ef 0 4px,#f6f1e6 4px 8px);
                    border-color:#f0e8d8}
  table.mx td.has{border-color:#cfd9e6;background:#f7fbff}
  table.mx td.has.hot{background:#eef5fe;border-color:#a9c6e8}
  .ch{display:block;padding:2px 0;color:#2e2a26}
  .ch b{font-weight:600;color:var(--brand,#1e63b0);font-size:11px;letter-spacing:.02em}
  .ch i{float:right;font-style:normal;font-size:11px;color:#8a8275}
  table.mx tfoot th.row{text-align:right;padding-right:10px}
  table.mx tfoot td{text-align:right;font-weight:650;color:var(--brand,#1e63b0);font-size:12.5px}
  /* 课标轴那张表：5 列，列宽放大（D-233） */
  table.mx.gb{width:%(gbw)dpx}
  table.mx.gb th.corner,table.mx.gb th.row{width:120px}
  table.mx.gb thead th,table.mx.gb td{width:%(gbcell)dpx}
  h2.sec{margin:42px 0 8px;font-size:21px;letter-spacing:-.01em}
  .cap{margin:0 0 16px;max-width:62ch;font-size:13.5px;line-height:1.75;color:#57534c}
  .cap b{color:#3f3b35;font-weight:600}
  table.cx{border-collapse:separate;border-spacing:6px;max-width:1000px}
  table.cx th,table.cx td{text-align:left;vertical-align:top;font-size:12.5px}
  table.cx thead th{padding:6px 9px;background:#fffdf8;border:1px solid var(--line,#ecdfca);
                    border-radius:8px;color:#3f3b35;font-weight:600;width:auto}
  table.cx th.corner{width:auto;background:transparent;border:none;color:#8a8275;font-size:11.5px}
  table.cx th.row{width:196px;padding:9px;background:#fffdf8;border:1px solid var(--line,#ecdfca);
                  border-radius:8px;color:#2e2a26;font-weight:600}
  table.cx th.row span{display:block;margin-top:3px;font-weight:400;font-size:11px;color:#8a8275}
  table.cx td{padding:9px;background:#fffdf8;border:1px solid var(--line,#ecdfca);border-radius:8px}
  .chip{display:inline-block;margin:2px 6px 2px 0;padding:3px 9px;border-radius:999px;
        background:#f2f6fc;border:1px solid #dbe6f3;color:#2e2a26;font-size:12px;white-space:nowrap}
  .chip b{margin-left:6px;color:var(--brand,#1e63b0);font-variant-numeric:tabular-nums}
  .notes{margin:26px 0 0;padding:16px 18px 10px;border:1px solid var(--line,#ecdfca);
         border-radius:10px;background:#fffdf8}
  .noteshead{margin:0 0 8px;font-size:12px;letter-spacing:.06em;color:var(--muted,#8a8275)}
  .note{display:grid;grid-template-columns:150px 1fr;gap:14px;padding:8px 0;font-size:13px;
        line-height:1.7;border-top:1px solid rgba(0,0,0,.055)}
  .note:first-of-type{border-top:none}
  .note b{font-weight:600;color:var(--brand,#1e63b0)}
  .note span{color:#5f5a51}
  footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line,#ecdfca);
         font-size:12px;line-height:1.8;color:#8a8275}
  @media (max-width:820px){.note{grid-template-columns:1fr;gap:2px}}
%(gridcss)s
</style>
</head>
<body class="subj-chem">
<div class="wrap">
  <p class="topline">概念地图 · 化学 · 人教版 2024 版 · 2 册 / 11 单元 / %(total)d 条单元目标</p>
  <p class="kicker">概念地图 · 化学</p>
  <p class="nav"><a href="mathematics.html">数学</a> · <a href="chnmap.html">语文</a> · <a href="enmap.html">英语</a> · <a href="phymap.html">物理</a> · <a href="histmap.html">历史</a> · <a href="map3d-pair.html">教育星图</a> · <a href="index.html">← 全部科目</a></p>
  <h1>2 册 11 单元摊成 8 条主题线：水与溶液一格最厚</h1>
  <p class="lede">
    化学只有两册，按册读是一条直线：上册从「走进化学世界」走到「碳和碳的氧化物」，
    下册从金属走到化学与社会。按主题摊开才看得出来：<b>同一主题在两册里各开一次</b>
    （气体与碳、水与溶液、能源与社会都是上下一对），而<b>酸碱盐只在下册出现</b>——
    它是整个初中化学最后收口的一块。
  </p>
  <p class="scope">
    口径四条：<b>①</b> 本页有两套主题轴——自定义 8 条（第一张表）与课标（2022 版）的五个学习主题（第二张表）。
    课标这里用的是 <b>2022 版</b>（教材是 2024 新版，对的正是 2022 课标）：科学探究与化学实验／物质的性质与应用／
    物质的组成与结构／物质的化学变化／化学与社会·跨学科实践；<b>2011 版</b>的同五条叫法不同
    （科学探究／身边的化学物质／物质构成的奥秘／物质的化学变化／化学与社会发展），内容大体对应，只换了分组和名字。
    切法分别写在 <code>scripts/build_chemmap.py</code> 的 <code>THEME</code> 与 <code>GB_UNIT</code>，
    <b>每单元在两套轴里都必须穿且只穿一条</b>，漏一条脚本直接停；<b>②</b> 每单元挂哪个课标主题、依据哪一条，
    写在 <code>GB_UNIT</code> 行尾注释里，可对着课标逐条核；<b>③</b> 格里的数字是该单元的<b>单元目标条数</b>，
    不是课时、不是化学方程式条数；<b>④</b> 单元顺序取自 <code>data/derived/chem/&lt;册&gt;/knowledge_index.json</code>。
  </p>
  <ul class="stats">
    <li><b>2</b> 册</li>
    <li><b>11</b> 单元</li>
    <li><b>%(total)d</b> 条单元目标</li>
    <li><b>8</b> 条主题线</li>
    <li>最厚一格 <b>%(t1n)s %(t1c)d</b> 条</li>
  </ul>
%(dotmap)s
  <h2 class="sec">汇总视图：把点收成格子</h2>
  <p class="cap">
    上面那张点阵一条一条摆出全部 %(total)d 条目标，形状能看，但数不清。这一节把同一批点收成格子：
    行是册、列是主题，格里的数字是「这一册 × 这一主题」有多少条目标，格内还写出单元名。
    第一张是<b>自定义 8 条轴</b>，第二张换成课标的一级主题，两张回答的不是同一个问题。
  </p>
  <div class="mxwrap">
%(matrix)s
  </div>
  <h2 class="sec">换个切法：课标（2022 版）的五个学习主题</h2>
  <p class="cap">
    同一批 11 单元、同一批单元目标，只换轴：行还是册，列换成课标原文的五个学习主题。
    口径要先说清：<b>课标这五格是「单元级主归属」</b>——一个单元只穿一格（依据写在
    <code>GB_UNIT</code> 行尾）。「科学探究与化学实验」「化学与社会·跨学科实践」这两格只算以它为主的那几个单元，
    散在别的单元里的实验活动、社会议题并没有折算进来（折进来就得把同一单元拆到两三处，合计会重复）。
  </p>
  <div class="mxwrap">
%(gbmatrix)s
  </div>
  <h2 class="sec">两种切法对在哪、差在哪</h2>
  <p class="cap">
    把自定义的 8 条按课标主题归堆：一个课标主题吞掉几条自定义线，一眼能看出「哪几列本来就是同一件事」。
  </p>
  <div class="mxwrap">
%(cross)s
  </div>
  <p class="cap">%(verdict)s</p>
  <div class="notes">
    <p class="noteshead">这张图看不出来的几件事</p>
    <div class="note"><b>上下一对的三个主题</b><span>气体与碳（空气和氧气 → 碳和碳的氧化物）、水与溶液（自然界的水 → 溶液）、
      能源与社会（能源的合理利用 → 化学与社会）都跨了上下一册。教材这样编是为了把「物质的性质」和
      「物质的应用」隔开一学期讲，代价是同一主题中间断了半年。</span></div>
    <div class="note"><b>酸碱盐只在最末</b><span>它是 11 个单元里的第 10 个，前面所有单元都是它的前置：金属活动性、
      溶液、复分解条件。所以这一格 %(acid)d 条压着全册最多的实验（酸碱盐的性质、鉴别、除杂），
      条数不算最多，分量最重。</span></div>
    <div class="note"><b>化学计算为什么单列</b><span>「化学反应的定量关系」在教材里是一整个单元（质量守恒、方程式配平、
      依据方程式的计算），不是散在各章的技巧，所以这里给它独立一列。若并进「酸碱盐」，
      这一列会涨到 %(calc_acid)d 条，看不出它是独立一层。</span></div>
    <div class="note"><b>空格的意思</b><span>斜纹格是「这一册不讲这条线」。2 册 11 单元全部有主题、全部有条目，
      脚本对过条数（<code>11 == len(UNIT_THEME)</code>），少一个单元就报错。</span></div>
  </div>
  <footer>
    数据：<code>data/derived/chem/chem-g9a|g9b/knowledge_index.json</code>（单元 → 节 → 单元目标）。
    生成脚本 <code>scripts/build_chemmap.py</code>，由 <code>build_all.py</code> 每轮重建。
    主题轴是自定义分层，换一套切法这张图的形状会变——形状不是结论，口径才是。
  </footer>
</div>
</body>
</html>
""" % dict(tokens=tokens, total=total, matrix=matrix(units),
           gridcss=gridmap.CSS,
           dotmap=gridmap.block(
               dot_payload(units),
               aria="人教化学 2 册 80 条单元目标按册次与主题排布的点阵图",
               hint="图比较宽，左右滑动可以看全部 8 条主题线。",
               legend_html=(
                   '<span><i style="background:#1e63b0"></i>概念（concept）：说出 / 认识 / 理解</span>'
                   '<span><i style="background:#e08b3c"></i>技能（skill）：会写 / 会算 / 会做</span>'
                   '<span>一个点 = 一条单元目标原文，悬停可读，点一下钉住</span>')),
           gbmatrix=matrix(units, GB5, "gb", "gb"), cross=cross_table(units),
           gbw=120 + 224 * len(GB5), gbcell=224, verdict=verdict,
           t1n=name_of[top[0][0]], t1c=top[0][1],
           acid=tg["acid"], calc_acid=tg["acid"] + tg["calc"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 字节）" % (OUT, len(html.encode("utf-8"))))
    print("  11 单元 %d 条目标 · 最厚 %s %d 条" % (total, name_of[top[0][0]], top[0][1]))


if __name__ == "__main__":
    main()
