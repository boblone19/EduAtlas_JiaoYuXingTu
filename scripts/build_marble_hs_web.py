# -*- coding: utf-8 -*-
"""海外课程 · G9–G12 ＋ 大学预科 索引页（D-361；学段写法见 D-763 补记十）。

扩展层的 452 条主题在此之前只有两个出口：`map3d-pair.html` 右盘的点和 docs/ 里的
维护文档。没有 WebGL 的环境里星盘是一片黑，读者在站点上读不到任何一条主题。
这一页把 data/marble_hs/ 的账本按科目摊成可读的卡片列表，并回链到星盘。

事实来源只有三份：科目注册表（scripts/marble_hs_subjects.py）、各科账本
（data/marble_hs/topics_hs_*.json / dependencies_hs_*.json）、合并层
（data/derived/marble_hs_merge.json，只用来核对条数，不另算一套）。
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from marble_hs_subjects import SUBJECTS  # noqa: E402
import marble_name_zh as MZ  # noqa: E402  D-772 补记五：英文条目名下补中文

HS = ROOT / "data" / "marble_hs"
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "output" / "web"
TPL = ROOT / "web" / "templates"

# 账本文件名 → (中文科名, 锚点说明)
LABEL = {
    "topics_hs.json": ("数学", "CCSS 数学 G9–G12 带 + AP 微积分 AB/BC · AP Precalculus · IB AA HL"),
    "topics_hs_english.json": ("英语", "CCSS ELA 9-10 / 11-12 两带"),
    "topics_hs_history.json": ("历史", "C3 社会科框架 9-12 带（D1 探究 + D2.His）"),
    "topics_hs_geography.json": ("地理", "C3 社会科框架 9-12 带（D2.Geo）"),
    "topics_hs_physics.json": ("物理", "AP Physics 1（U1-U8）+ AP Physics 2（U9-U15）"),
    "topics_hs_chemistry.json": ("化学", "AP Chemistry（U1-U9）"),
    "topics_hs_biology.json": ("生物", "AP Biology（U1-U8）"),
    "topics_hs_computing.json": ("计算", "AP CSA（U1-U10）+ AP CSP（U1-U5）"),
}
# 与星盘一致的科目色（build_marble_galaxy.LIT）
COLOR = {"数学": "#6fd6e8", "英语": "#a89cf2", "历史": "#f0b06e", "地理": "#e0a3c8",
         "物理": "#7ed6a0", "化学": "#7ed6a0", "生物": "#7ed6a0", "计算": "#8fb8ff"}
DOMCN = {
    "Chemical Reactions": "化学反应", "Electricity & Magnetism": "电与磁",
    "Atomic & Nuclear Physics": "原子与原子核", "Algorithms & Programming": "算法与编程",
    "Data Representation": "数据表示", "Digital Systems": "数字系统",
    "Privacy & Security": "隐私与安全", "Designing Digital Solutions": "数字方案设计",
    "Digital Tools & Collaboration": "数字工具与协作", "Artificial Intelligence": "人工智能",
    "Matter & Materials": "物质与材料", "Organisms & Life Processes": "生命与生命过程",
    "Ecosystems & Habitats": "生态与栖息地", "The Human Body": "人体",
    "Forces & Motion": "力与运动", "Energy": "能量", "Waves, Light & Sound": "波·光·声",
    "Scientific Inquiry": "科学探究", "Design & Technology": "设计与技术",
    "Number Representation & Place Value": "数的表示与位值", "Algebra": "代数",
    "Geometry": "几何", "Probability": "概率", "Data & Statistics": "数据与统计",
    "Mathematical Thinking": "数学思维", "Reading Comprehension": "阅读理解",
    "Writing Composition": "写作", "Grammar & Punctuation": "语法与标点",
    "Vocabulary": "词汇", "Speaking & Listening": "听说", "English Thinking": "英语思维",
    "Historical Thinking": "历史思维", "Modern History": "现代史", "Medieval Times": "中世纪",
    "Ancient Egypt": "古埃及", "Ancient Greece & Rome": "古希腊罗马",
    "Family & Community History": "家庭与社区史", "Places & Environments": "地方与环境",
    "Maps & Spatial Skills": "地图与空间技能",
}

EXTRA_CSS = """
.hsbar { position: sticky; top: 0; z-index: 9; display: flex; gap: 8px; flex-wrap: wrap;
  padding: 10px 0; margin: 4px 0 6px; background: color-mix(in srgb, var(--paper) 92%, transparent);
  backdrop-filter: blur(6px); border-bottom: 1px solid var(--line); }
.hsbar a { font-size: 13px; padding: 5px 11px; border: 1px solid var(--line); border-radius: 999px;
  color: var(--ink); text-decoration: none; background: #fff; }
.hsbar a i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
.subj { margin: 30px 0 8px; }
.subj-h { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.subj-h h2 { font-size: 21px; margin: 0; }
.subj-h .dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
.subj-meta { font-size: 13px; color: var(--muted); margin: 6px 0 2px; line-height: 1.7; }
.tgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; margin: 12px 0 4px; align-items: start; }
.tcard { border: 1px solid var(--line); border-radius: 12px; background: #fff; padding: 12px 14px; }
/* 教法展开后这张卡横跨整行：386px 窄栏里中文每行只剩 26 字，读起来碎 */
.tcard:has(details.tr[open]) { grid-column: 1 / -1; }
.tcard:target { outline: 2px solid #c9a05a; outline-offset: 2px; background: #f4f5f7; }
.tcard h3 { font-size: 14.5px; margin: 0 0 5px; line-height: 1.45; }
.tcard .tag { font-size: 11.5px; color: var(--muted); letter-spacing: .3px; }
.tcard p { font-size: 12.8px; color: #4b463f; line-height: 1.72; margin: 7px 0 8px; }
.tcard .pre { font-size: 12px; color: var(--muted); line-height: 1.7; }
.tcard .pre b { color: #5f5f67; font-weight: 600; }
.codes { margin-top: 7px; display: flex; gap: 5px; flex-wrap: wrap; }
.codes span { font: 11px/1.5 ui-monospace, Consolas, monospace; padding: 1px 6px; border-radius: 5px;
  background: #f4f5f7; color: #5f5f67; }
.lede { font-size: 13.5px; color: var(--muted); line-height: 1.85; margin: 10px 0 0; }
.lede a { color: #8a5a2b; }

/* —— D-780：簇摘要 / 教法 / 课标对位账本 —— */
.clu { margin: 16px 0 6px; }
.clu > h3 { font-size: 15px; margin: 0 0 4px; }
.clu > p { font-size: 13px; color: var(--muted); line-height: 1.8; margin: 0 0 10px; }
.clugrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 10px; }
.clucard { border: 1px solid var(--line); border-radius: 12px; background: #fff; padding: 11px 14px 12px; }
.clucard h4 { font-size: 14px; margin: 0 0 3px; }
.clucard h4 span { font-size: 11.5px; color: var(--muted); font-weight: 400; margin-left: 6px; }
.clucard dl { margin: 6px 0 0; }
.clucard dt { font-size: 12px; color: #8a5a2b; letter-spacing: .2px; margin-top: 7px; }
.clucard dt:first-of-type { margin-top: 0; }
.clucard dd { font-size: 12.6px; line-height: 1.78; color: #47423b; margin: 2px 0 0; }
details.tr { margin-top: 8px; border-top: 1px dashed var(--line); padding-top: 7px; }
details.tr > summary { cursor: pointer; font-size: 12.2px; color: #8a5a2b; list-style: none; }
details.tr > summary::-webkit-details-marker { display: none; }
details.tr > summary::before { content: "▸ "; }
details.tr[open] > summary::before { content: "▾ "; }
details.tr .trb { margin-top: 7px; font-size: 12.4px; line-height: 1.76; color: #4b463f; }
details.tr .trb p { margin: 0 0 6px; }
details.tr .trb b { color: #5f5f67; font-weight: 600; }
details.tr .trb ul { margin: 2px 0 6px; padding-left: 18px; }
details.tr .trb li { margin: 1px 0; }
details.tr .src { font-size: 11.5px; color: var(--muted); margin-top: 6px; line-height: 1.7; }
.algn { width: 100%; border-collapse: collapse; font-size: 12.4px; margin: 10px 0 4px; }
.algn th, .algn td { border-bottom: 1px solid var(--line); padding: 6px 8px; vertical-align: top; text-align: left; }
.algn th { font-size: 11.8px; color: var(--muted); font-weight: 600; background: #fafafa; }
.algn td.t { font-size: 12.4px; line-height: 1.6; }
.algn td.t i { display: block; font-style: normal; font-size: 11.6px; color: var(--muted); }
.algn .cg { display: inline-flex; gap: 4px; align-items: baseline; margin: 0 10px 3px 0; }
.algn .cg em { font-style: normal; font-size: 11px; color: #8a5a2b; }
.algn .cg code { font: 11px/1.5 ui-monospace, Consolas, monospace; background: #f4f5f7; color: #5f5f67;
  padding: 1px 5px; border-radius: 5px; }
.tcard h3 i.zh { display: block; font-style: normal; font-weight: 400; font-size: 12.6px;
  color: var(--muted); margin-top: 3px; }
details.ledger { margin: 16px 0 4px; border: 1px solid var(--line); border-radius: 12px;
  background: #fff; padding: 11px 14px; }
details.ledger > summary { cursor: pointer; font-size: 13.5px; color: #8a5a2b; list-style: none; }
details.ledger > summary::-webkit-details-marker { display: none; }
details.ledger > summary::before { content: "▸ "; }
details.ledger[open] > summary::before { content: "▾ "; }
"""


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


# —— D-780：数学段的 14–18 岁资料层（clusters / teaching-research / alignments）
CUR_N = {
    "ccss-math": "CCSS 数学", "ap-calculus-ab": "AP 微积分 AB", "ap-calculus-bc": "AP 微积分 BC",
    "ap-precalculus": "AP Precalculus", "ap-statistics": "AP 统计", "ib-math-aa-hl": "IB 数学 AA HL",
    "uk-a-level-maths": "英国 A-Level 数学", "on-math-g12": "安大略 G12 数学",
}


def clu_block(clusters):
    """21 条簇摘要按域成卡，卡内按起点年龄排。"""
    by_dom = {}
    for c in clusters:
        by_dom.setdefault(c["domain"], []).append(c)
    order = sorted(by_dom, key=lambda d: -sum(x["topicCount"] for x in by_dom[d]))
    cards = []
    for dom in order:
        rows = sorted(by_dom[dom], key=lambda x: x["ageRangeStart"])
        n = sum(x["topicCount"] for x in rows)
        dts = []
        for c in rows:
            dts.append("<dt>%d–%d 岁 · %s · %d 条</dt><dd>%s</dd>"
                       % (c["ageRangeStart"], c["ageRangeStart"] + 1, c["gradeBand"],
                          c["topicCount"], c["summary"]))
        cards.append('<div class="clucard"><h4>%s<span>%d 条 / %d 个年龄段</span></h4><dl>%s</dl></div>'
                     % (DOMCN.get(dom, dom), n, len(rows), "".join(dts)))
    return """<div class="clu">
  <h3>按域看这六年：每个年龄段孩子要过哪道坎</h3>
  <p>下面 21 段是 Marble 的簇（cluster）写法——一个「域 × 起点年龄」一段，讲清这一段在学什么、
     难在哪。上游只编到 15 岁，14–18 岁这 21 段是本项目按同一条口径自写的，不是译文。</p>
  <div class="clugrid">%s</div>
</div>""" % "\n".join(cards)


def tr_details(rec):
    """一条主题的教法折叠块。insight 用该主题自带 evidence 原文，其余为中文教学动作。"""
    p, l, a = rec["pedagogy"], rec["learn"], rec["assess"]
    acts = l.get("activities") or []
    body = ['<p class="trs">%s</p>' % p["summary"],
            "<p><b>做法</b></p><ul>%s</ul>" % "".join("<li>%s</li>" % x for x in p["practices"]),
            "<p><b>表征</b>：%s</p>" % "；".join(p["representations"]),
            "<p><b>常见误区</b>：%s</p>" % "；".join(p["misconceptions"])]
    if acts:
        a0 = acts[0]
        body.append("<p><b>一个任务</b>：%s<br><b>看什么</b>（Marble 原文）：%s</p>"
                    % (a0["action"], a0["insight"]))
        body.append("<p><b>学生这样说就对口</b>：%s</p>" % a0["feedback"])
    if a:
        body.append("<p><b>诊断</b>：%s<br><b>分档</b>：%s</p>"
                    % (a["task"], " ／ ".join(a["levels"])))
    src = "、".join(s["name"] for s in rec["sources"])
    body.append('<p class="src">可核锚点：%s（均未做外部核验）</p>' % src)
    return '<details class="tr"><summary>怎么教 · 怎么判断会了</summary><div class="trb">%s</div></details>' \
           % "".join(body)


def align_table(jur_rows, topics):
    """主题 × 课标单元对位表：一行一条主题，格内按课标分组列单元码。"""
    by_t = {}
    for r in jur_rows:
        slug = r["standards"][0].split(":", 1)[0]
        by_t.setdefault(r["topicId"], {}).setdefault(slug, [])
        for s in r["standards"]:
            by_t[r["topicId"]][slug].append(s.split(":", 1)[1])
    rows = []
    for t in sorted(topics, key=lambda x: (x["ageRangeStart"], x["domain"], x["name"])):
        got = by_t.get(t["id"], {})
        cells = []
        # 课标分组固定顺序（CCSS → AP 微积分 → 预科 → 统计 → IB → 英国 → 安大略），不按条数抖
        order = {s: i for i, s in enumerate(CUR_N)}
        for slug in sorted(got, key=lambda s: order.get(s, 99)):
            codes = "".join("<code>%s</code>" % c for c in sorted(got[slug]))
            cells.append('<span class="cg"><em>%s</em>%s</span>' % (CUR_N.get(slug, slug), codes))
        zh = MZ.zh(t["name"])
        rows.append('<tr><td class="t">%s%s</td><td>%d–%d</td><td>%s</td></tr>'
                    % (t["name"], ("<i>%s</i>" % zh) if zh else "",
                       t["ageRangeStart"], t["ageRangeEnd"], "".join(cells)))
    return """<table class="algn">
  <thead><tr><th style="width:34%%">主题</th><th style="width:8%%">年龄</th><th>认领的课标单元（%d 条主题 / %d 个课标）</th></tr></thead>
  <tbody>%s</tbody>
</table>""" % (len(topics), len(CUR_N), "\n".join(rows))


def main():
    base_all = read(ROOT / "data" / "cache" / "marble" / "topics.json")["topics"]
    base = {t["id"]: t["name"] for t in base_all}
    # 3–14 岁那段（本页不含）：数学条目数与域数，用来把「本页只讲 14–18 岁」说清楚
    mb = [t for t in base_all if t["subject"] == "Mathematics"]
    mb_lo = min(t["ageRangeStart"] for t in mb)
    mb_hi = max(t["ageRangeEnd"] for t in mb)
    mb_dom = len({t["domain"] for t in mb})
    other_n = len(base_all) - len(mb)
    merge = read(DERIVED / "marble_hs_merge.json")
    ext_by_subject = merge.get("extBySubject") or {}
    total_assert = 0

    # 14–18 岁资料层（目前只有数学这一段备齐，见 D-779）
    CLU = read(HS / "clusters_hs.json")
    TR = read(HS / "teaching_research_hs.json")
    AL = read(HS / "curriculum_alignments_hs.json")
    tr_by_topic = {r["topicId"]: r for r in TR["records"]}
    jur_rows = [r for r in AL["alignments"] if r["scope"] == "jurisdiction"]

    nav, secs = [], []
    printed = {}
    for cfg in SUBJECTS:
        label, anchor_note = LABEL[cfg["topics"]]
        tp = read(HS / cfg["topics"])
        dp = read(HS / cfg["deps"])
        topics, deps = tp["topics"], dp["dependencies"]
        by_id = {t["id"]: t for t in topics}
        pre, soft = {}, {}
        for e in deps:
            tgt, pid = e["topicId"], e["prerequisiteId"]
            # 前置名取 prerequisiteId 的名字（旧版误用 topicId，导致「先修」写成主题自己）
            nm = by_id[pid]["name"] if pid in by_id else base.get(pid.replace("mtx_", "mt_"), "上游条目")
            (pre if e["strength"] == "hard" else soft).setdefault(tgt, []).append(nm)
        # 锚点用科目短名（math/en/hist/…），不拿 mtx_ 前缀当 id
        sec_slug = cfg["prefix"].replace("mtx_", "").strip("_") or "math"
        codes = {}
        for t in topics:
            for s in t.get("standards") or []:
                cslug, code = s.split(":", 1)
                codes.setdefault(cslug, set()).add(code)
        grades = {}
        for t in topics:
            grades[t["ageRangeStart"]] = grades.get(t["ageRangeStart"], 0) + 1
        hard = sum(1 for e in deps if e["strength"] == "hard")
        seam = sum(1 for e in deps if e["prerequisiteId"].startswith("mt_"))

        nav.append('<a href="#%s"><i style="background:%s"></i>%s <b>%d</b></a>'
                   % (sec_slug, COLOR.get(label, "#999"), label, len(topics)))
        meta = ("%d 主题 · %d 条先修边（hard %d / soft %d）· 接缝 %d 条 · 起点年龄 %s · 锚点 %s"
                % (len(topics), len(deps), hard, len(deps) - hard, seam,
                   " ".join("%d 岁 %d 条" % (g, grades[g]) for g in sorted(grades)),
                   "、".join("%s %d/%d" % (s, len(c), len(c)) for s, c in sorted(codes.items()))))
        cards = []
        is_math = cfg["topics"] == "topics_hs.json"
        for t in sorted(topics, key=lambda x: (x["ageRangeStart"], x["domain"], x["name"])):
            dom = DOMCN.get(t["domain"], t["domain"])
            # 同名去重：上游有同名不同 id 的条目，直接拼会出「先修：X、X」
            plist = list(dict.fromkeys(pre.get(t["id"], [])))
            slist = list(dict.fromkeys(soft.get(t["id"], [])))
            preline = ""
            if plist or slist:
                bits = []
                if plist:
                    bits.append("先修：" + "、".join(plist))
                if slist:
                    bits.append("相关：" + "、".join(slist))
                preline = '<div class="pre"><b>%s</b></div>' % "；".join(bits)
            cts = "".join("<span>%s</span>" % s.split(":", 1)[1].split("/")[-1].replace("-", " ")
                          for s in (t.get("standards") or []))
            zh = MZ.zh(t["name"]) if is_math else None
            named = t["name"] + (('<i class="zh">%s</i>' % zh) if zh else "")
            trd = tr_details(tr_by_topic[t["id"]]) if (is_math and t["id"] in tr_by_topic) else ""
            cards.append("""<div class="tcard" id="%s">
  <h3>%s</h3>
  <div class="tag">%s · %d–%d 岁</div>
  <p>%s</p>%s
  <div class="codes">%s</div>%s
</div>""" % (t["id"], named, dom, t["ageRangeStart"], t["ageRangeEnd"],
             t["description"], preline, cts, trd))
        extra_top = clu_block(CLU["clusters"]) if is_math else ""
        extra_bottom = ""
        if is_math:
            extra_bottom = ('<details class="ledger"><summary>课标对位账本 · %d 条主题认领的 %d 个课标的单元码'
                            '</summary>%s</details>'
                            % (len(topics), len(CUR_N), align_table(jur_rows, topics)))
        secs.append("""<section class="subj" id="%s">
  <div class="subj-h"><span class="dot" style="background:%s"></span><h2>%s</h2>
    <span class="tag">%s · ②G9＋③</span></div>
  <div class="subj-meta">%s<br>锚点来源：%s</div>
%s
  <div class="tgrid">%s</div>
%s
</section>""" % (sec_slug, COLOR.get(label, "#999"), label,
                 cfg["title"].replace(" Grade 9-12", ""), meta, anchor_note,
                 extra_top, "\n".join(cards), extra_bottom))
        printed.setdefault(cfg["subject"], 0)
        printed[cfg["subject"]] += len(topics)
        total_assert += len(topics)

    # 与合并层核对：同一事实只允许有一套数（多算一套就会在这里炸）
    for subj, n in printed.items():
        assert ext_by_subject.get(subj) == n, (
            "科目 %s 的条数与合并层不一致：页面 %d / 合并 %s" % (subj, n, ext_by_subject.get(subj)))
    assert total_assert == sum(ext_by_subject.values()), "扩展层总条数与合并层不一致"

    css = ((TPL / "tokens.css").read_text(encoding="utf-8")
           + (TPL / "style.css").read_text(encoding="utf-8") + EXTRA_CSS)
    html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>海外课程 · ②G9＋③（G9–G12 ＋ 大学预科，自建扩展层）</title>
<style>
%s
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>海外课程 <span>②G9＋③ · G9–G12 ＋ 大学预科</span></h1>
      <p>Marble 上游只编到 13–14 岁：科学止于 14 岁、计算止于 13 岁，G9–G12 ＋ 大学预科这一段一条锚点都没有。
         按 6＋3＋3 三段口径，这一页就是 <b>②G9＋③</b>（② G7–G9 里 G9 那一年 ＋ ③ G10–G12 / AP 整段，14–18 岁）。这一层是我们按同一条数据口径自己接上去的 —— 学段、域、先修边都沿用 Marble 的写法，
         锚点换成公开预科大纲的单元编号。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>%d</b><span>科</span></div>
      <div class="stat"><b>%d</b><span>主题</span></div>
      <div class="stat"><b>3–18</b><span>岁</span></div>
    </div>
  </div>
  <p class="lede">这一页是给读者看的文本版；同一批点也在 <a href="map3d-pair.html">双星系</a> 右盘的 14–18 岁环上。
     每张卡下面的小标签是它认领的课标单元（数学/英语/史地是原课标码，理化生与计算是 AP 的单元条目）。
     数学那一段多了三样：按域的 <b>年龄段簇摘要</b>、每张卡里可以展开的 <b>教法与诊断</b>、
     以及章节末尾的 <b>课标对位账本</b>——这三份是 2026-12-30 按上游同构补出来的数据层，只在数学备齐。</p>
  <p class="lede"><b>本页只摊 14–18 岁这一段</b>（②G9＋③）。前面那段（数学 %d–%d 岁）不在这一页：
     Marble 数学的 %d 条、%d 个域，条目与覆盖判定在 <a href="marble-cover.html">覆盖账本</a>，
     课标对位在 <a href="marble-curriculum.html">课标对位表</a>，总览在 <a href="marble.html">五块对照</a>；
     其余学科的 %d 条（3–14 岁）本站目前还没有逐条摊开的文本版。</p>
  <nav class="hsbar">%s</nav>
%s
  <p class="lede" style="margin-top:26px">数据层 ODbL-1.0、文字层 CC-BY-SA-4.0。AP 单元编号属公开大纲事实，
     条目短名由本项目自写，不复制 College Board 原文。详见 NOTICE 与 docs/marble-hs-*.md。</p>
  <div class="section-title"><a href="index.html">← 全部科目</a> · <a href="map3d-pair.html">双星系</a>
    · <a href="marble-cover.html">覆盖账本（PreK–AP）</a> · <a href="marble-curriculum.html">课标对位表</a></div>
</div>
</body>
</html>
""" % (css, len(SUBJECTS), total_assert, mb_lo, mb_hi, len(mb), mb_dom, other_n,
       "".join(nav), "\n".join(secs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "marble-hs.html").write_text(html, encoding="utf-8")
    print("-> output/web/marble-hs.html  %d 科 / %d 主题  %.0f KB"
          % (len(SUBJECTS), total_assert, (OUT / "marble-hs.html").stat().st_size / 1024))


if __name__ == "__main__":
    main()

