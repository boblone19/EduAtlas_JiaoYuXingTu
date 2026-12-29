# -*- coding: utf-8 -*-
"""物理概念地图：3 册 22 章 × 10 条主题线，矩阵版。

D-232 新增。数学那张（mathematics.html）是 18 册的 SVG 散点，因为册多、点密；
物理只有 3 册、22 章，散点会空得难受，所以这里用矩阵：行 = 册，列 = 主题，格 = 章。

主题轴是我们自己切的（不是课标的一级主题），切法写死在 THEME 里，
「有章没穿主题」直接报错，不让它悄悄落进「其他」。
"""
import json
import os
import sys
import collections
import io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gridmap

TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")
OUT = os.path.join(ROOT, "output", "web", "phymap.html")

BOOKS = [("phy-g8a", "八年级上册"), ("phy-g8b", "八年级下册"), ("phy-g9c", "九年级全一册")]

THEMES = [
    ("motion", "运动与测量", "长度、时间、误差、机械运动、速度"),
    ("soundlight", "声与光", "声现象、光现象、透镜"),
    ("heat", "热与物态", "物态变化、内能与内能的利用"),
    ("density", "质量与密度", "天平、密度测量与应用"),
    ("force", "力与运动", "力、弹力、重力、摩擦、牛顿第一定律"),
    ("pressure", "压强与浮力", "固体压强、液体压强、大气压、浮力"),
    ("work", "功与机械能", "功、功率、动能势能、杠杆与滑轮"),
    ("electro", "电学", "电路、电压电阻、欧姆定律、电功率、家庭电路"),
    ("magneto", "电与磁", "磁场、电生磁、磁生电、电动机与发电机"),
    ("info", "信息与能源", "电磁波、能源与可持续发展"),
]

# 22 章逐章挂主题，缺一条就停
UNIT_THEME = {
    1: "motion",      # 机械运动
    2: "soundlight",  # 声现象
    3: "heat",        # 物态变化
    4: "soundlight",  # 光现象
    5: "soundlight",  # 透镜及其应用
    6: "density",     # 质量与密度
    7: "force",       # 力
    8: "force",       # 运动和力
    9: "pressure",    # 压强
    10: "pressure",   # 浮力
    11: "work",       # 功和机械能
    12: "work",       # 简单机械
    13: "heat",       # 内能
    14: "heat",       # 内能的利用
    15: "electro",    # 电流和电路
    16: "electro",    # 电压 电阻
    17: "electro",    # 欧姆定律
    18: "electro",    # 电功率
    19: "electro",    # 生活用电
    20: "magneto",    # 电与磁
    21: "info",       # 电磁波及其应用
    22: "info",       # 能源与可持续发展
}

# D-233：第二套轴——课标（2022 版）的一级主题，原文照抄，不改造。
# 五个一级主题里只有前三个是「内容主题」，能落到章上；
# 「实验探究」「跨学科实践」是渗透性主题（4.x 必做实验、5.x 跨学科实践），
# 按章切不进去，硬塞会让同一章同时属于两个主题、合计重复，所以单列说明、不进矩阵。
GB_THEMES = [
    ("matter", "物质",
     "1.1 物质的形态和变化 · 1.2 物质的属性 · 1.3 物质的结构和物质世界的尺度"),
    ("motion", "运动和相互作用",
     "2.1 多种多样的运动形式 · 2.2 机械运动和力 · 2.3 声和光 · 2.4 电和磁"),
    ("energy", "能量",
     "3.1 能量、能量的转化和转移 · 3.2 机械能 · 3.3 内能 · 3.4 电磁能 · "
     "3.5 能量守恒 · 3.6 能源与可持续发展"),
]

# 22 章逐章挂课标一级主题，一条不落；归属依据写在每行注释里，可对着课标逐条核。
GB_UNIT = {
    1: "motion",   # 机械运动 → 2.1 多种多样的运动形式 / 2.2 机械运动和力
    2: "motion",   # 声现象 → 2.3 声和光
    3: "matter",   # 物态变化 → 1.1 物质的形态和变化
    4: "motion",   # 光现象 → 2.3 声和光
    5: "motion",   # 透镜及其应用 → 2.3 声和光
    6: "matter",   # 质量与密度 → 1.2 物质的属性
    7: "motion",   # 力 → 2.2 机械运动和力
    8: "motion",   # 运动和力 → 2.2 机械运动和力
    9: "motion",   # 压强 → 2.2 机械运动和力
    10: "motion",  # 浮力 → 2.2 机械运动和力
    11: "energy",  # 功和机械能 → 3.1 转化与转移 / 3.2 机械能
    12: "energy",  # 简单机械 → 3.2 机械能（3.2.2 功与功率、3.2.3 机械效率、3.2.4 人类使用的机械）
    13: "energy",  # 内能 → 3.3 内能
    14: "energy",  # 内能的利用 → 3.3 内能（热机）
    15: "energy",  # 电流和电路 → 3.4 电磁能
    16: "energy",  # 电压 电阻 → 3.4 电磁能
    17: "energy",  # 欧姆定律 → 3.4 电磁能
    18: "energy",  # 电功率 → 3.4 电磁能
    19: "energy",  # 生活用电 → 3.4 电磁能（3.4.7 家庭电路）
    20: "motion",  # 电与磁 → 2.4 电和磁
    21: "motion",  # 电磁波及其应用 → 2.4.6 知道电磁波（属「2.4 电和磁」，不在能量主题里）
    22: "energy",  # 能源与可持续发展 → 3.6 能源与可持续发展
}


def load(book):
    return json.load(open(os.path.join(ROOT, "data", "derived", "phy", book,
                                       "knowledge_index.json"), encoding="utf-8"))


def collect():
    chapters = []
    for book, bname in BOOKS:
        idx = load(book)
        for u in idx["units_detail"]:
            t = UNIT_THEME.get(u["no"])
            if not t:
                raise SystemExit("章没穿主题：%s 第 %s 章 %s" % (book, u["no"], u["name"]))
            g = GB_UNIT.get(u["no"])
            if not g:
                raise SystemExit("章没穿课标主题：%s 第 %s 章 %s" % (book, u["no"], u["name"]))
            chapters.append({"book": book, "book_name": bname, "no": u["no"],
                             "name": u["name"], "theme": t, "gb": g,
                             "glist": u.get("goals") or [],
                             "goals": len(u.get("goals") or [])})
    if len(chapters) != len(UNIT_THEME):
        raise SystemExit("章数 %d ≠ 主题表 %d" % (len(chapters), len(UNIT_THEME)))
    if len(GB_UNIT) != len(UNIT_THEME):
        raise SystemExit("课标主题表 %d 条 ≠ 章数 %d" % (len(GB_UNIT), len(UNIT_THEME)))
    return chapters


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TY_COLOR = {"concept": "#1e63b0", "skill": "#c98a2b"}
TY_CN = {"concept": "概念", "skill": "技能"}


def dot_payload(chapters):
    """点阵：纵轴 = 3 册，横轴 = 10 条主题，一个点 = 一条单元目标原文（D-235）。"""
    bi = {b: i for i, (b, _) in enumerate(BOOKS)}
    ti = {t: i for i, (t, _, _) in enumerate(THEMES)}
    cells = collections.defaultdict(list)
    for c in chapters:
        for g in c["glist"]:
            text = g.get("text") or ""
            cells[(bi[c["book"]], ti[c["theme"]])].append({
                "r": 3.6 if len(text) < 34 else (4.5 if len(text) < 58 else 5.3),
                "c": TY_COLOR.get(g.get("type"), "#9a9aa2"),
                "tip": {"head": "%s · 第%d章 %s" % (c["book_name"], c["no"], esc(c["name"])),
                        "title": esc(text),
                        "body": "",
                        "foot": "%s · %s" % (esc(g.get("from") or ""),
                                             TY_CN.get(g.get("type"), g.get("type") or ""))},
            })
    return gridmap.build([b[1] for b in BOOKS], [n for _, n, _ in THEMES], cells,
                         layer_gap=110, pad_bottom=132)


def matrix(chapters, themes=None, field="theme", cls=""):
    themes = themes if themes is not None else THEMES
    by = collections.defaultdict(list)
    for c in chapters:
        by[(c["book"], c[field])].append(c)
    tg = collections.Counter()
    bg = collections.Counter()
    for c in chapters:
        tg[c[field]] += c["goals"]
        bg[c["book"]] += c["goals"]
    head = "".join('<th>%s<span>%s</span></th>' % (esc(n), esc(sub)) for _, n, sub in themes)
    rows = []
    for book, bname in BOOKS:
        cells = []
        for tid, _, _ in themes:
            got = by.get((book, tid), [])
            if not got:
                cells.append('<td class="empty"></td>')
                continue
            inner = "".join(
                '<span class="ch"><b>第%d章</b> %s<i>%d</i></span>'
                % (c["no"], esc(c["name"]), c["goals"]) for c in got)
            cells.append('<td class="has%s">%s</td>'
                         % (" hot" if len(got) > 1 else "", inner))
        rows.append('<tr><th class="row">%s<span>%d 章 · %d 条目标</span></th>%s</tr>'
                    % (esc(bname), sum(1 for c in chapters if c["book"] == book),
                       bg[book], "".join(cells)))
    foot = "".join('<td%s>%d</td>' % (' class="dead"' if tg[t] == 0 else "", tg[t])
                   for t, _, _ in themes)
    return ('<table class="mx%s"><thead><tr><th class="corner">主题 →<br>册 ↓</th>%s</tr></thead>'
            '<tbody>%s</tbody><tfoot><tr><th class="row">合计</th>%s</tr></tfoot></table>'
            % ((" " + cls) if cls else "", "".join(head), "".join(rows), foot))


def cross_table(chapters):
    """课标主题 × 我方主题线的对齐表：谁被合并、谁被拆开，看一张就够。"""
    ours = {t: n for t, n, _ in THEMES}
    m = collections.Counter()
    for c in chapters:
        m[(c["gb"], c["theme"])] += c["goals"]
    rows = []
    for gid, gname, _ in GB_THEMES:
        parts = sorted([(ours[t], v) for (g, t), v in m.items() if g == gid],
                       key=lambda x: -x[1])
        chips = "".join('<span class="chip">%s<b>%d</b></span>' % (esc(n), v) for n, v in parts)
        nch = sum(1 for c in chapters if c["gb"] == gid)
        rows.append('<tr><th class="row">%s<span>%d 章 · %d 条</span></th><td>%s</td></tr>'
                    % (esc(gname), nch, sum(v for _, v in parts), chips))
    return ('<table class="cx"><thead><tr><th class="corner">课标一级主题</th>'
            '<th>我方 10 条主题线落在它下面的（后面是条数）</th></tr></thead><tbody>%s</tbody></table>'
            % "".join(rows))


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    chapters = collect()
    total = sum(c["goals"] for c in chapters)
    tg = collections.Counter()
    for c in chapters:
        tg[c["theme"]] += c["goals"]
    top = tg.most_common(3)
    name_of = {t: n for t, n, _ in THEMES}
    gb = collections.Counter()
    for c in chapters:
        gb[c["gb"]] += c["goals"]
    gbname = {t: n for t, n, _ in GB_THEMES}
    gb_top = gb.most_common()
    big = [gbname[t] for t, _ in gb_top[:2]]
    top1_tid, top1_n = top[0]
    verdict = (
        "两种切法指向同一件事：<b>「%s」与「%s」是两大块</b>，物质只在前半年出现 2 章。"
        "自定义轴最粗的一条「%s」%d 条，整条落在课标「%s」里面——"
        "所以「%s」最重不是我们切出来的，是教材这么编的。"
        "交叉表里有一条线出现两次（热与物态、信息与能源都被拆到两处）："
        "那不是重复计数，是这条线本身跨了两个课标主题，条数按章各记各的，两行的合计加起来还是全科 %d 条。"
        "但<b>「最厚的那一格」是切法给的</b>：自定义轴能说「电学 %d 条、占全科 %.0f%%」，"
        "课标轴只能说到「能量这一块」，因为课标把机械能、内能、电磁能、能源合成了同一格，"
        "分辨率掉了一个量级。要「对标课标」就看第二张，要「看清内部结构」还用第一张——两把尺子量的不是同一件事。"
    ) % (big[0], big[1],
         name_of[top1_tid], top1_n,
         gbname[next(c["gb"] for c in chapters if c["theme"] == top1_tid)],
         name_of[top1_tid], total,
         tg["electro"], 100.0 * tg["electro"] / total)
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>概念地图 · 物理：3 册 22 章按 10 条主题线排开是什么形状</title>
<style>
%(tokens)s
  *{box-sizing:border-box}
  body{margin:0;background:var(--paper,#f4f5f7);color:var(--ink,#22201c);
       font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
       line-height:1.6;-webkit-font-smoothing:antialiased}
  .wrap{max-width:1240px;margin:0 auto;padding:38px 20px 72px}
  .topline{margin:0 0 14px;font-size:12.5px;letter-spacing:.06em;color:var(--muted,#9a9aa2)}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand,#1e63b0);text-transform:uppercase}
  h1{margin:0 0 10px;font-size:30px;line-height:1.28;letter-spacing:-.01em}
  .lede{margin:0 0 22px;max-width:64ch;font-size:15px;color:#5f5f67}
  .scope{margin:0 0 24px;max-width:64ch;padding-left:13px;border-left:2px solid var(--brand,#1e63b0);
         font-size:13.5px;line-height:1.8;color:#6a6a72}
  .scope b{color:#1b1b1f;font-weight:600}
  .nav{margin:0 0 12px;font-size:12.5px;color:#9a9aa2}
  .nav a{color:var(--brand,#1e63b0);text-decoration:none;border-bottom:1px solid rgba(30,99,176,.22)}
  .stats{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px;padding:0;list-style:none}
  .stats li{padding:7px 13px;border:1px solid var(--brand-line,#cfd9e6);border-radius:999px;
            background:#f4f5f7;font-size:13px;color:#1b1b1f}
  .stats b{color:var(--brand,#1e63b0);font-weight:650}
  .mxwrap{overflow-x:auto;margin:0 0 10px}
  table.mx{border-collapse:separate;border-spacing:6px;table-layout:fixed;width:1512px}
  table.mx th{width:132px;font-weight:600;font-size:12.5px;color:#1b1b1f;text-align:left;vertical-align:top}
  table.mx thead th{width:132px;padding:6px 8px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);
                    border-radius:8px}
  table.mx thead th span{display:block;margin-top:4px;font-weight:400;font-size:11px;color:#9a9aa2;line-height:1.5}
  table.mx th.corner{width:132px;background:transparent;border:none;color:#9a9aa2;font-size:11.5px;padding-top:10px}
  table.mx th.row{width:132px;padding:8px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);border-radius:8px}
  table.mx th.row span{display:block;margin-top:3px;font-weight:400;font-size:11px;color:#9a9aa2}
  table.mx td{width:132px;padding:8px;border:1px solid var(--line,#e4e5e9);border-radius:8px;
              background:#f4f5f7;font-size:12.5px;vertical-align:top}
  table.mx td.empty{background:repeating-linear-gradient(45deg,#f4f5f7 0 4px,#f4f5f7 4px 8px);
                    border-color:#eceef2}
  table.mx td.has{border-color:#cfd9e6;background:#f7fbff}
  table.mx td.has.hot{background:#eef5fe;border-color:#a9c6e8}
  .ch{display:block;padding:2px 0;line-height:1.45;color:#1b1b1f}
  .ch b{font-weight:600;color:var(--brand,#1e63b0);font-size:11px;letter-spacing:.02em}
  .ch i{float:right;font-style:normal;font-size:11px;color:#9a9aa2}
  table.mx tfoot th.row{text-align:right;padding-right:10px}
  table.mx tfoot td{text-align:right;font-weight:650;color:var(--brand,#1e63b0);background:#f4f5f7;
                    font-size:12.5px}
  /* 课标轴那张表：列少、每列要装下 4–8 章，所以列宽单独放大（D-233） */
  table.mx.gb{width:%(gbw)dpx}
  table.mx.gb th.corner,table.mx.gb th.row{width:132px}
  table.mx.gb thead th,table.mx.gb td{width:%(gbcell)dpx}
  h2.sec{margin:42px 0 8px;font-size:21px;letter-spacing:-.01em}
  .cap{margin:0 0 16px;max-width:66ch;font-size:13.5px;line-height:1.75;color:#5f5f67}
  .cap b{color:#1b1b1f;font-weight:600}
  table.cx{border-collapse:separate;border-spacing:6px;max-width:1100px}
  table.cx th,table.cx td{text-align:left;vertical-align:top;font-size:12.5px}
  table.cx thead th{padding:6px 9px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);
                    border-radius:8px;color:#1b1b1f;font-weight:600;width:auto}
  table.cx th.corner{width:auto;background:transparent;border:none;color:#9a9aa2;font-size:11.5px}
  table.cx th.row{width:196px;padding:9px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);
                  border-radius:8px;color:#1b1b1f;font-weight:600}
  table.cx th.row span{display:block;margin-top:3px;font-weight:400;font-size:11px;color:#9a9aa2}
  table.cx td{padding:9px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);border-radius:8px}
  .chip{display:inline-block;margin:2px 6px 2px 0;padding:3px 9px;border-radius:999px;
        background:#f2f6fc;border:1px solid #dbe6f3;color:#1b1b1f;font-size:12px;white-space:nowrap}
  .chip b{margin-left:6px;color:var(--brand,#1e63b0);font-variant-numeric:tabular-nums}
  .notes{margin:26px 0 0;padding:16px 18px 10px;border:1px solid var(--line,#e4e5e9);
         border-radius:10px;background:#f4f5f7}
  .noteshead{margin:0 0 8px;font-size:12px;letter-spacing:.06em;color:var(--muted,#9a9aa2)}
  .note{display:grid;grid-template-columns:150px 1fr;gap:14px;padding:8px 0;font-size:13px;
        line-height:1.7;border-top:1px solid rgba(0,0,0,.055)}
  .note:first-of-type{border-top:none}
  .note b{font-weight:600;color:var(--brand,#1e63b0)}
  .note span{color:#5c5c64}
  footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line,#e4e5e9);
         font-size:12px;line-height:1.8;color:#9a9aa2}
  @media (max-width:820px){.note{grid-template-columns:1fr;gap:2px}}
%(gridcss)s
</style>
</head>
<body class="subj-phy">
<div class="wrap">
  <p class="topline">概念地图 · 物理 · 人教版 2024 版 · 3 册 / 22 章 / %(total)d 条单元目标</p>
  <p class="kicker">概念地图 · 物理</p>
  <p class="nav"><a href="mathematics.html">数学</a> · <a href="chnmap.html">语文</a> · <a href="enmap.html">英语</a> · <a href="chemmap.html">化学</a> · <a href="histmap.html">历史</a> · <a href="map3d-pair.html">教育星图</a> · <a href="index.html">← 全部科目</a></p>
  <h1>3 册 22 章，按 10 条主题线排开：电学一格最重，占掉 %(elec)d 条</h1>
  <p class="lede">
    这张图只做一件事：把 22 章按<b>主题</b>而不是按册的顺序摊开，看哪条线是贯穿三年的大线、
    哪条线只在一册里出现一次。行是册，列是主题，格子里是章——格子里出现两三个章，
    就是「同一主题在不同章反复开」；一个格子空着，是「这一册不讲这条线」。
  </p>
  <p class="scope">
    口径四条：<b>①</b> 本页有两套主题轴——自定义 10 条（第一张表）与课标（2022 版）的一级主题（第二张表），
    切法分别写在 <code>scripts/build_phymap.py</code> 的 <code>THEME</code> 与 <code>GB_UNIT</code>，
    <b>每章在两套轴里都必须穿且只穿一条</b>，漏一条脚本直接停；<b>②</b> 每章挂哪个课标主题、依据课标哪一条，
    写在 <code>GB_UNIT</code> 的行尾注释里，可对着课标原文逐条核；<b>③</b> 格里的数字是这一章的<b>单元目标条数</b>，
    不是课时、不是知识点；<b>④</b> 章节顺序与页码一律取自
    <code>data/derived/phy/&lt;册&gt;/knowledge_index.json</code>，本页不另存一份。
  </p>
  <ul class="stats">
    <li><b>3</b> 册</li>
    <li><b>22</b> 章</li>
    <li><b>%(total)d</b> 条单元目标</li>
    <li><b>10</b> 条主题线</li>
    <li><b>3</b> 个课标内容主题</li>
    <li>最粗一线 <b>%(top1n)s %(top1c)d</b> 条</li>
  </ul>
%(dotmap)s
  <h2 class="sec">汇总视图：把点收成格子</h2>
  <p class="cap">
    上面那张点阵把每一条目标都摆了出来，形状能看，但数不清。这一节把同一批点收成格子：
    行是册、列是主题，格里的数字是「这一册 × 这一主题」有多少条目标。
    第一张是<b>自定义 10 条轴</b>，第二张换成课标的一级主题，两张回答的不是同一个问题。
  </p>
  <div class="mxwrap">
%(matrix)s
  </div>
  <h2 class="sec">换个切法：课标（2022 版）的三个内容主题</h2>
  <p class="cap">
    同一批 22 章、同一批单元目标，只换轴：行还是册，列换成课标原文的三个内容主题
    （「物质」「运动和相互作用」「能量」）。课标的另外两个一级主题——「实验探究」「跨学科实践」——
    是<b>渗透在每一章里的要求</b>（4.1/4.2 学生必做实验、5.1–5.3 跨学科实践），不是内容块，切不到章上；
    硬塞会让同一章同时记进两个主题、合计重复，所以它们不进这张表。
  </p>
  <div class="mxwrap">
%(gbmatrix)s
  </div>
  <h2 class="sec">两种切法对在哪、差在哪</h2>
  <p class="cap">
    把自定义的 10 条按课标主题归堆：一个课标主题吞掉几条自定义线，一眼能看出「哪几列本来就是同一件事」。
  </p>
  <div class="mxwrap">
%(cross)s
  </div>
  <p class="cap">%(verdict)s</p>
  <div class="notes">
    <p class="noteshead">这张图看不出来的几件事</p>
    <div class="note"><b>电学为什么最粗</b><span>九全一册有 5 章压在电学一格（电流和电路、电压电阻、欧姆定律、电功率、生活用电），
      合计 %(elec)d 条目标，占全科 %(elecpct).0f%%。不是教材偏科——初中物理的电学要一路走到「算」，
      前面每一章都是在为欧姆定律和电功率铺路。</span></div>
    <div class="note"><b>声与光合成一列</b><span>三章（声现象、光现象、透镜及其应用）在教材里是分开的三章，这里合成一列，
      因为它们同属「波」这一层，而初中只讲现象不讲波长频率。若要分开看，把 <code>THEME</code>
      里 <code>soundlight</code> 拆成两条即可，格子和合计会自动重算。</span></div>
    <div class="note"><b>热学被册次切开了</b><span>物态变化在八上、内能与内能的利用在九全，中间隔了一整年。
      同一列里上下两个格子不相邻，就是这条线在教材里确实断过——这是教材编排，不是我们漏抽。</span></div>
    <div class="note"><b>空格的意思</b><span>斜纹格是「这一册不讲这条线」，不是「没抽到」。22 章全部有主题、
      全部有条目，脚本跑的时候对过条数（<code>22 == len(UNIT_THEME)</code>），少一章就报错。</span></div>
  </div>
  <footer>
    数据：<code>data/derived/phy/phy-g8a|g8b|g9c/knowledge_index.json</code>（章 → 节 → 单元目标）。
    生成脚本 <code>scripts/build_phymap.py</code>，由 <code>build_all.py</code> 每轮重建。
    主题轴是自定义分层，换一套切法这张图的形状会变——形状不是结论，口径才是。
  </footer>
</div>
</body>
</html>
""" % dict(tokens=tokens, total=total, matrix=matrix(chapters),
           gridcss=gridmap.CSS,
           dotmap=gridmap.block(
               dot_payload(chapters),
               aria="人教物理 3 册 119 条单元目标按册次与主题排布的点阵图",
               hint="图比较宽，左右滑动可以看全部 10 个主题。",
               legend_html=(
                   '<span><i style="background:#1e63b0"></i>概念（concept）：知道 / 认识 / 理解</span>'
                   '<span><i style="background:#c98a2b"></i>技能（skill）：会做 / 会算</span>'
                   '<span><i style="background:#f4f5f7;border:1px solid #e2e4ea"></i>'
                   '一个点 = 一条单元目标原文，悬停可读，点一下钉住</span>')),
           gbmatrix=matrix(chapters, GB_THEMES, "gb", "gb"), cross=cross_table(chapters),
           gbw=132 + 344 * len(GB_THEMES), gbcell=344, verdict=verdict,
           elec=tg["electro"], elecpct=100.0 * tg["electro"] / total,
           top1n=name_of[top[0][0]], top1c=top[0][1])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 字节）" % (OUT, len(html.encode("utf-8"))))
    print("  22 章 %d 条目标 · 最粗 %s %d 条 · 电学占 %.0f%%"
          % (total, name_of[top[0][0]], top[0][1], 100.0 * tg["electro"] / total))


if __name__ == "__main__":
    main()
