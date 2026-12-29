# -*- coding: utf-8 -*-
"""历史概念地图：6 册 34 单元按 8 个时段重排，矩阵版。

D-232 新增。历史与物理 / 化学不同：它<b>没有</b>可用的「主题线」——
教材单元名本身就是「时期 + 一句主题」（「秦汉时期：统一多民族封建国家的建立和巩固」），
若再切一层主题（政治 / 经济 / 文化），同一单元会同时落三格，图和目录就打架了。

所以这里横轴用<b>时段</b>：图回答的问题不是「哪条主题线贯穿三年」，
而是「六册各覆盖哪一段、中外同期为什么不在同一册」。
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
OUT = os.path.join(ROOT, "output", "web", "histmap.html")

BOOKS = [("hist-g7a", "七年级上册"), ("hist-g7b", "七年级下册"),
         ("hist-g8a", "八年级上册"), ("hist-g8b", "八年级下册"),
         ("hist-g9a", "九年级上册"), ("hist-g9b", "九年级下册")]

PERIODS = [
    ("pre", "史前与先秦", "旧石器—战国"),
    ("early", "秦汉至南北朝", "前 221—589"),
    ("mid", "隋唐至明清", "581—1840"),
    ("mod_cn", "近代中国", "1840—1949"),
    ("prc", "中华人民共和国", "1949—"),
    ("w_anc", "世界古代与中古", "前 3500—1500"),
    ("w_mod", "世界近代", "1500—1917"),
    ("w_con", "世界现代", "1917—"),
]

UNIT_PERIOD = {
    "hist-g7a:1": "pre", "hist-g7a:2": "pre",
    "hist-g7a:3": "early", "hist-g7a:4": "early",
    "hist-g7b:1": "mid", "hist-g7b:2": "mid", "hist-g7b:3": "mid",
    "hist-g8a:1": "mod_cn", "hist-g8a:2": "mod_cn", "hist-g8a:3": "mod_cn",
    "hist-g8a:4": "mod_cn", "hist-g8a:5": "mod_cn", "hist-g8a:6": "mod_cn",
    "hist-g8a:7": "mod_cn",
    "hist-g8b:1": "prc", "hist-g8b:2": "prc", "hist-g8b:3": "prc",
    "hist-g8b:4": "prc", "hist-g8b:5": "prc", "hist-g8b:6": "prc",
    "hist-g8b:7": "prc",
    "hist-g9a:1": "w_anc", "hist-g9a:2": "w_anc", "hist-g9a:3": "w_anc",
    "hist-g9a:4": "w_anc",
    "hist-g9a:5": "w_mod", "hist-g9a:6": "w_mod", "hist-g9a:7": "w_mod",
    "hist-g9b:1": "w_mod", "hist-g9b:2": "w_mod",
    "hist-g9b:3": "w_con", "hist-g9b:4": "w_con", "hist-g9b:5": "w_con",
    "hist-g9b:6": "w_con",
}


def collect():
    units = []
    for book, bname in BOOKS:
        ol = json.load(open(os.path.join(ROOT, "data", "derived", "hist", book,
                                         "outline.json"), encoding="utf-8"))
        for u in ol["units"]:
            key = "%s:%s" % (book, u["no"])
            p = UNIT_PERIOD.get(key)
            if not p:
                raise SystemExit("单元没挂时段：%s（%s）" % (key, u["name"]))
            units.append({"book": book, "book_name": bname, "no": u["no"],
                          "name": u["name"], "period": p,
                          "lessons": len(u.get("lessons") or []),
                          "llist": u.get("lessons") or []})
    if len(units) != len(UNIT_PERIOD):
        raise SystemExit("单元数 %d ≠ 时段表 %d" % (len(units), len(UNIT_PERIOD)))
    return units


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def short(name, n=13):
    """单元名里的「时期：」前缀在列头已经说过了，格里只留冒号后的那半句。"""
    if "：" in name and len(name) > n:
        return name.split("：", 1)[1]
    return name


KIND_COLOR = {"lesson": "#1e63b0", "activity": "#c98a2b"}


def dot_payload(units):
    """点阵：纵轴 = 6 册，横轴 = 8 个时段，一个点 = 一节课（D-235）。

    历史的点不用大小编码：一节课就是一个点，半径恒定。颜色只分正课与活动课。
    """
    bi = {b: i for i, (b, _) in enumerate(BOOKS)}
    pi = {p: i for i, (p, _, _) in enumerate(PERIODS)}
    cells = collections.defaultdict(list)
    for u in units:
        for l in u["llist"]:
            kind = l.get("kind") or "lesson"
            lt = l.get("title") or ""
            subs = " · ".join(l.get("subs") or [])
            pg = l.get("page")
            end = l.get("printed_end")
            span = ("教材 p%s" % pg) if pg else ""
            if pg and end and end != pg:
                span = "教材 p%s–%s" % (pg, end)
            mark = "（活动课）" if (kind == "activity" and "活动课" not in lt) else ""
            cells[(bi[u["book"]], pi[u["period"]])].append({
                "r": 4.2,
                "c": KIND_COLOR.get(kind, "#9a9aa2"),
                "tip": {"head": "%s · 第%s单元 %s" % (u["book_name"], u["no"], esc(short(u["name"], 99))),
                        "title": "第%s课%s %s" % (l.get("no"), mark, esc(lt)),
                        "body": esc(subs),
                        "foot": span},
            })
    return gridmap.build([b[1] for b in BOOKS], [n for _, n, _ in PERIODS], cells,
                         layer_gap=112, pad_bottom=140)


def matrix(units):
    by = collections.defaultdict(list)
    for u in units:
        by[(u["book"], u["period"])].append(u)
    pl = collections.Counter()
    bl = collections.Counter()
    for u in units:
        pl[u["period"]] += u["lessons"]
        bl[u["book"]] += u["lessons"]
    head = "".join('<th>%s<span>%s</span></th>' % (esc(n), esc(sub)) for _, n, sub in PERIODS)
    body = []
    for book, bname in BOOKS:
        cells = []
        for pid, _, _ in PERIODS:
            got = by.get((book, pid), [])
            if not got:
                cells.append('<td class="empty"></td>')
                continue
            inner = "".join('<span class="ch"><b>第%s单元</b> %s<i>%d</i></span>'
                            % (u["no"], esc(short(u["name"])), u["lessons"]) for u in got)
            cells.append('<td class="has%s">%s</td>' % (" hot" if len(got) > 1 else "", inner))
        body.append('<tr><th class="row">%s<span>%d 单元 · %d 课</span></th>%s</tr>'
                    % (esc(bname), sum(1 for u in units if u["book"] == book),
                       bl[book], "".join(cells)))
    foot = "".join('<td>%d</td>' % pl[p] for p, _, _ in PERIODS)
    return ('<table class="mx"><thead><tr><th class="corner">时段 →<br>册 ↓</th>%s</tr></thead>'
            '<tbody>%s</tbody><tfoot><tr><th class="row">合计（课）</th>%s</tr></tfoot></table>'
            % (head, "".join(body), foot))


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    units = collect()
    n_lesson = sum(u["lessons"] for u in units)
    pl = collections.Counter()
    for u in units:
        pl[u["period"]] += u["lessons"]
    tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""
    cn = sum(pl[p] for p, _, _ in PERIODS[:5])
    wd = sum(pl[p] for p, _, _ in PERIODS[5:])

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>概念地图 · 历史：6 册 34 单元按 8 个时段重排是什么形状</title>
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
  table.mx{border-collapse:separate;border-spacing:6px;table-layout:fixed;width:1242px}
  table.mx th{width:132px;font-weight:600;font-size:12.5px;color:#1b1b1f;text-align:left;vertical-align:top}
  table.mx thead th{padding:6px 8px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);border-radius:8px}
  table.mx thead th span{display:block;margin-top:4px;font-weight:400;font-size:11px;color:#9a9aa2;line-height:1.5}
  table.mx th.corner{width:120px;background:transparent;border:none;color:#9a9aa2;font-size:11.5px;padding-top:10px}
  table.mx th.row{width:120px;padding:8px;background:#f4f5f7;border:1px solid var(--line,#e4e5e9);border-radius:8px}
  table.mx th.row span{display:block;margin-top:3px;font-weight:400;font-size:11px;color:#9a9aa2}
  table.mx td{width:132px;padding:9px;border:1px solid var(--line,#e4e5e9);border-radius:8px;
              background:#f4f5f7;font-size:12.5px;vertical-align:top;line-height:1.5}
  table.mx td.empty{background:repeating-linear-gradient(45deg,#f4f5f7 0 4px,#f4f5f7 4px 8px);
                    border-color:#eceef2}
  table.mx td.has{border-color:#cfd9e6;background:#f7fbff}
  table.mx td.has.hot{background:#eef5fe;border-color:#a9c6e8}
  .ch{display:block;padding:2px 0;color:#1b1b1f}
  .ch b{font-weight:600;color:var(--brand,#1e63b0);font-size:10.5px;letter-spacing:.02em}
  .ch i{float:right;font-style:normal;font-size:11px;color:#9a9aa2}
  table.mx tfoot th.row{text-align:right;padding-right:10px}
  table.mx tfoot td{text-align:right;font-weight:650;color:var(--brand,#1e63b0);font-size:12.5px}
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
<body class="subj-hist">
<div class="wrap">
  <p class="topline">概念地图 · 历史 · 人教版 2024 版 · 6 册 / 34 单元 / %(n_lesson)d 课</p>
  <p class="kicker">概念地图 · 历史</p>
  <p class="nav"><a href="mathematics.html">数学</a> · <a href="chnmap.html">语文</a> · <a href="enmap.html">英语</a> · <a href="phymap.html">物理</a> · <a href="chemmap.html">化学</a> · <a href="map3d-pair.html">教育星图</a> · <a href="index.html">← 全部科目</a></p>
  <h1>6 册 34 单元按 8 个时段重排：中国史占 %(cn)d 课，世界史占 %(wd)d 课</h1>
  <p class="lede">
    历史这张图<b>不按主题线摊</b>，因为教材的单元名本身就是「时期 + 一句主题」
    （「秦汉时期：统一多民族封建国家的建立和巩固」），再切一层政治／经济／文化，
    同一单元会同时落进三格。所以横轴换成<b>时段</b>：这张图回答的不是「哪条线贯穿三年」，
    而是「六册各覆盖哪一段、中外同期为什么不在同一册」。
  </p>
  <p class="scope">
    口径三条：<b>①</b> 时段轴是我们自己切的 8 段（前 5 段中国史、后 3 段世界史），
    切法写在 <code>scripts/build_histmap.py</code> 的 <code>PERIODS</code>，
    <b>每单元必须挂且只挂一段</b>，漏一个脚本直接停；
    <b>②</b> 格里的数字是<b>课数</b>（不是单元目标、不是子目）——历史教材的教学颗粒是课；
    <b>③</b> 单元名与课数取自 <code>data/derived/hist/&lt;册&gt;/outline.json</code>，
    下册三册是扫描件（子目未抽），课数是齐的。
  </p>
  <ul class="stats">
    <li><b>6</b> 册</li>
    <li><b>34</b> 单元</li>
    <li><b>%(n_lesson)d</b> 课</li>
    <li><b>8</b> 个时段</li>
    <li>中国史 <b>%(cn)d</b> 课 · 世界史 <b>%(wd)d</b> 课</li>
  </ul>
%(dotmap)s
  <h2 class="sec">汇总视图：把点收成格子</h2>
  <p class="cap">
    上面那张点阵一节课一个点，%(n_lesson)d 个点摊在 6 册 × 8 个时段里；
    形状能看，但数不清。这一节把同一批点收成格子：行是册、列是时段，
    格里的数字是「这一册 × 这一时段」有多少课，格内还列出单元名。
  </p>
  <div class="mxwrap">
%(matrix)s
  </div>
  <div class="notes">
    <p class="noteshead">这张图看不出来的几件事</p>
    <div class="note"><b>中外同期不在同一册</b><span>八上是 1840 年以后的中国，九上是 1500 年以后的世界。
      同一年代的两件事被排在两个学年：中国近代史先走完（八上八下），世界史再从头讲（九上九下）。
      所以「近代中国」与「世界近代」两列在图上上下错开一整年，不是遗漏。</span></div>
    <div class="note"><b>世界现代压在一册里</b><span>1917 年以后（一战、二战、冷战、当代）全在九下，
      共 %(wcon)d 课。这是六册里单册跨度最大的一段：一百多年、四个阶段，都挤在最后一学期。</span></div>
    <div class="note"><b>「隋唐至明清」一格最厚</b><span>%(mid)d 课压在 3 个单元里（隋唐、辽宋夏金元、明清至鸦片战争前）。
      这一段是中国古代史的主干，也是教材里单元时长最长的一段（明清那个单元一直写到 1840 年）。</span></div>
    <div class="note"><b>空格的意思</b><span>斜纹格是「这一册不讲这一段」。34 单元全部挂上了时段，
      脚本对过条数（<code>34 == len(UNIT_PERIOD)</code>），少一个就报错。</span></div>
  </div>
  <footer>
    数据：<code>data/derived/hist/hist-g7a…g9b/outline.json</code>（单元 → 课 → 子目；下册三册子目未抽）。
    生成脚本 <code>scripts/build_histmap.py</code>，由 <code>build_all.py</code> 每轮重建。
    时段轴是自定义分层，换一套切法这张图的形状会变——形状不是结论，口径才是。
  </footer>
</div>
</body>
</html>
""" % dict(tokens=tokens, n_lesson=n_lesson, cn=cn, wd=wd,
           gridcss=gridmap.CSS,
           dotmap=gridmap.block(
               dot_payload(units),
               aria="人教历史 6 册 134 课按册次与时段排布的点阵图",
               hint="图比较宽，左右滑动可以看全部 8 个时段。",
               legend_html=(
                   '<span><i style="background:#1e63b0"></i>正课（lesson）</span>'
                   '<span><i style="background:#c98a2b"></i>活动课（activity）：6 节</span>'
                   '<span>一个点 = 一节课，悬停读课名与子目，点一下钉住</span>')),
           matrix=matrix(units), wcon=pl["w_con"], mid=pl["mid"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 字节）" % (OUT, len(html.encode("utf-8"))))
    print("  34 单元 %d 课 · 中国史 %d / 世界史 %d" % (n_lesson, cn, wd))


if __name__ == "__main__":
    main()
