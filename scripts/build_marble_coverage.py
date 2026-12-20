# -*- coding: utf-8 -*-
"""第二层：以 Marble 的 concept 为基准，逐条判我方覆盖（三态）。

读 data/derived/marble_coverage.json（唯一权威判定表）→
  docs/marble-coverage.md         报告
  output/web/marble-cover.html    页面

三态：has 我方有对应 / form 教材有形概念层缺 / none 教材不编或不教。
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from unit_theme import UNIT_THEME  # noqa: E402

MARBLE = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
DEPS = os.path.join(ROOT, "data", "cache", "marble", "dependencies.json")
COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
SUPP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
CFG = os.path.join(ROOT, "data", "derived", "marble_map.json")
OUT_MD = os.path.join(ROOT, "docs", "marble-coverage.md")
OUT_HTML = os.path.join(ROOT, "output", "web", "marble-cover.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")

cov = json.load(open(COV, encoding="utf-8"))
themes = json.load(open(CFG, encoding="utf-8"))["themes"]
mt = {x["id"]: x for x in json.load(open(MARBLE, encoding="utf-8"))["topics"]
      if x["subject"] == "Mathematics"}
mine = {}
for c in json.load(open(CONCEPTS, encoding="utf-8"))["concepts"]:
    if c["subject"] == "math":
        mine[c["id"]] = c
for c in json.load(open(SUPP, encoding="utf-8"))["concepts"]:
    mine[c["id"]] = c

DOMAIN = cov["domain"]
items = cov["items"]
STATE_CN = {"has": "有", "form": "形有", "none": "无"}


def short_ours(i):
    """我方概念的短称呼：册次 + 名字前 14 字。"""
    c = mine[i]
    nm = c["name"] if len(c["name"]) <= 14 else c["name"][:14] + "…"
    return "%s「%s」" % (c["book_id"].split("-")[-1], nm)

# ---- 校验：任何一条对不上就停下，不静默 ----
bad = []
for it in items:
    if it["id"] not in mt:
        bad.append("Marble 里没有这个 id：%s" % it["id"])
    if it["state"] not in STATE_CN:
        bad.append("state 非法：%s（%s）" % (it["state"], it["name"]))
    if it["state"] == "has" and not it["ours"]:
        bad.append("判「有」但没指我方 id：%s" % it["name"])
    for o in it["ours"]:
        if o not in mine:
            bad.append("我方没有这个 id：%s（%s）" % (o, it["name"]))
extra = sorted(set(x["id"] for x in mt.values() if x["domain"] == DOMAIN)
               - set(it["id"] for it in items))
if extra:
    bad.append("该 domain 有 %d 条没判：%s" % (len(extra), "、".join(extra[:5])))
if bad:
    raise SystemExit("判定表有问题：\n  " + "\n  ".join(bad))

# ---- 统计 ----
n = len(items)
cnt = {s: sum(1 for x in items if x["state"] == s) for s in STATE_CN}
pre = [x for x in items if x.get("pre6")]
pre_cnt = {s: sum(1 for x in pre if x["state"] == s) for s in STATE_CN}
ours_in_domain = sum(1 for c in mine.values() if mine and c["subject"] == "math"
                     and themes.get(UNIT_THEME.get(c["unit_id"], ""), {}).get("domain") == DOMAIN)
cover = (cnt["has"] + cnt["form"]) / float(n)
concept = cnt["has"] / float(n)

# ---- 前置断层 ----
edges = json.load(open(DEPS, encoding="utf-8"))["dependencies"]
ids = set(x["id"] for x in items)
st = {x["id"]: x["state"] for x in items}
nm = {x["id"]: x["name"] for x in items}
hard_in = [e for e in edges
           if e["strength"] == "hard" and e["topicId"] in ids and e["prerequisiteId"] in ids]
breaks, halfs = [], []
for e in hard_in:
    b, a = st[e["topicId"]], st[e["prerequisiteId"]]
    if b == "has" and a == "none":
        breaks.append(e)
    elif b == "has" and a == "form":
        halfs.append(e)

L = []
A = L.append
A("# Marble 测量 %d 条 × 我方：概念覆盖（第二层试点）" % n)
A("")
A("> 基准面：Marble `data/topics.json` 里 Mathematics × Measurement 的**全部 %d 条**，不按年龄切。"
  "判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；"
  "生成脚本 `scripts/build_marble_coverage.py`。" % n)
A("")
A("## 结论（一句话）")
A("")
A("教材讲到 %d 条（%d 有 + %d 形有），占 **%.0f%%**；真正被抽成概念的只有 %d 条，**概念化率 %.0f%%**。"
  "缺口主要不是教材没教，而是 **%d 条「形有」**——教材有内容、我们的概念层是空的。"
  % (cnt["has"] + cnt["form"], cnt["has"], cnt["form"], cover * 100,
     cnt["has"], concept * 100, cnt["form"]))
A("")
A("## 1. 三态口径")
A("")
A("| 态 | 含义 | 谁的问题 | 本域 |")
A("|---|---|---|---:|")
A("| **有** | 我方有对应概念（可 1:N，一条 Marble 对我方多条） | — | %d |" % cnt["has"])
A("| **形有** | 教材里有这个内容，但概念层是空的（活动页、开篇、单元目标里） | **我们自己的抽取缺口** | %d |" % cnt["form"])
A("| **无** | 教材不编，或不教 | 教材缺口（要判该不该有） | %d |" % cnt["none"])
A("")
A("- **教材覆盖度** = （有 + 形有）/ %d = **%.0f%%**" % (n, cover * 100))
A("- **概念化率** = 有 / %d = **%.0f%%** ← 我们自己把教材内容变成概念的比例" % (n, concept * 100))
A("")
A("两个数必须分开看：只报前者会掩盖我们的空洞，只报后者会抹掉教材的真实缺口。")
A("")
if pre:
    A("6 岁前（ageRangeStart ≤ 4）那 %d 条单独记：有 %d、形有 %d、无 %d。"
      "这批不因为「中国 6 岁才入学」被排除在外——年龄不是完整性维度。"
      % (len(pre), pre_cnt["has"], pre_cnt["form"], pre_cnt["none"]))
    A("")

A("## 2. 形有：%d 条，我们自己漏掉的" % cnt["form"])
A("")
A("这些是本轮最该动手的：教材里明明有，抽取时没成概念。按「能不能马上补」排序：")
A("")
fixable = [x for x in items if x["state"] == "form"]
for x in fixable:
    o = ("→ " + "、".join(short_ours(i) for i in x["ours"])) if x["ours"] else ""
    A("- **%s**（%d–%d 岁）%s  %s" % (x["name"], x["age"][0], x["age"][1], o, x["note"]))
A("")

A("## 3. 无：%d 条，教材不编或不教" % cnt["none"])
A("")
A("要分开两类看——**该补的缺口**和**不必补的差异**：")
A("")
for x in [y for y in items if y["state"] == "none"]:
    A("- **%s**（%d–%d 岁）%s" % (x["name"], x["age"][0], x["age"][1], x["note"]))
A("")

A("## 4. 前置断层：教了结论，没教前提")
A("")
A("Marble 的硬前置边里，两端都落在这个 domain 的有 **%d 条**。其中：" % len(hard_in))
A("")
A("- **%d 条真断层**：终点我方「有」，起点我方「无」——链子断在前一环。" % len(breaks))
A("- **%d 条半断层**：终点「有」，起点「形有」——前提在教材里，但没抽成概念。" % len(halfs))
A("")
if breaks:
    A("真断层逐条（按 Marble 的 centrality 不重要，按链条读）：")
    A("")
    for e in sorted(breaks, key=lambda e: nm[e["prerequisiteId"]]):
        A("- 缺 **%s** → 却教了 **%s**" % (nm[e["prerequisiteId"]], nm[e["topicId"]]))
    A("")
if halfs:
    A("半断层（补上「形有」就自动消失的）：")
    A("")
    for e in sorted(halfs, key=lambda e: nm[e["prerequisiteId"]]):
        A("- **%s**（形有）→ **%s**（有）" % (nm[e["prerequisiteId"]], nm[e["topicId"]]))
    A("")

A("## 5. 下一步")
A("")
A("1. 把第 2 节里能补的「形有」补成概念（像 D-115 那样按原页补，写进 `concepts_supplement.json`），"
  "补完重跑本脚本，看概念化率涨到多少。")
A("2. 另外 11 个 domain 按同一口径推进：每域一张判定表，逐域接进 `marble_coverage.json`。")
A("3. 全 12 域判完，才谈「Marble 是基准，我方完整度是多少」——现在这个数只对测量成立。")
A("")

open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("写出 %s（%d 行）" % (OUT_MD, len(L)))
print("%s %d 条：有 %d / 形有 %d / 无 %d；覆盖 %.0f%%，概念化 %.0f%%"
      % (DOMAIN, n, cnt["has"], cnt["form"], cnt["none"], cover * 100, concept * 100))
print("硬前置边 %d 条：真断层 %d / 半断层 %d" % (len(hard_in), len(breaks), len(halfs)))


# ============ 页面 ============
def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def age_txt(x):
    a = "%d–%d 岁" % (x["age"][0], x["age"][1])
    return a + ("　·　6 岁前" if x.get("pre6") else "")


def rows_html(xs):
    out = []
    for x in xs:
        ours = "、".join(short_ours(i) for i in x["ours"]) if x["ours"] else "—"
        out.append(
            '<tr class="s-%s"><td class="nm">%s<span class="age">%s</span></td>'
            '<td class="ours">%s</td><td class="why">%s</td></tr>'
            % (x["state"], esc(x["name"]), age_txt(x), esc(ours), esc(x["note"])))
    return "\n".join(out)


def bar():
    out = []
    x = 0.0
    seg = [(cnt["has"], "has"), (cnt["form"], "form"), (cnt["none"], "none")]
    for v, cls in seg:
        w = v / float(n) * 100
        out.append('<span class="seg %s" style="width:%.2f%%"><b>%d</b></span>' % (cls, w, v))
        x += w
    return "".join(out)


brk_html = "".join(
    '<li>缺 <b>%s</b> → 却教了 <b>%s</b></li>' % (esc(nm[e["prerequisiteId"]]), esc(nm[e["topicId"]]))
    for e in sorted(breaks, key=lambda e: nm[e["prerequisiteId"]]))
half_html = "".join(
    '<li><b>%s</b>（形有）→ <b>%s</b>（有）</li>' % (esc(nm[e["prerequisiteId"]]), esc(nm[e["topicId"]]))
    for e in sorted(halfs, key=lambda e: nm[e["prerequisiteId"]]))

tokens_css = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble 测量 × 我方：概念覆盖</title>
<style>
__TOKENS__
  *{box-sizing:border-box}
  body{background:var(--paper)}
  .wrap{max-width:1080px;margin:0 auto;padding:34px 20px 70px}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
  h1{margin:0 0 12px;font-size:29px;line-height:1.32;letter-spacing:-.01em}
  .lede{margin:0 0 18px;max-width:66ch;font-size:15px;color:#57534c}
  .lede b{color:#3f3b35}
  .rule{margin:0 0 24px;padding-left:13px;border-left:2px solid var(--brand);
        font-size:13px;line-height:1.85;color:#6d675b;max-width:68ch}
  .rule b{color:#3f3b35;font-weight:600}
  .kpi{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 14px;padding:0;list-style:none}
  .kpi li{padding:7px 13px;border:1px solid var(--brand-line);border-radius:999px;
          background:var(--card);font-size:13px;color:#3f3b35}
  .kpi b{font-weight:650;color:#1e63b0}
  .bar{display:flex;height:22px;margin:0 0 6px;border-radius:4px;overflow:hidden}
  .bar .seg{display:flex;align-items:center;justify-content:center;font-size:11px;color:#fff}
  .bar .seg b{font-weight:600}
  .bar .has{background:#1e63b0}
  .bar .form{background:#d08a2c}
  .bar .none{background:#c9c0b2;color:#4a453d}
  .scale{display:flex;justify-content:space-between;font-size:11.5px;color:#8a8275;margin:0 0 30px}
  h2{font-size:17px;margin:34px 0 8px;letter-spacing:-.01em}
  h2 .n{color:#8a8275;font-weight:400;font-size:14px;margin-left:6px}
  .sub{margin:0 0 12px;font-size:13px;color:#6d675b;max-width:72ch}
  table{width:100%;border-collapse:collapse;font-size:12.8px;background:var(--card);
        border:1px solid var(--line);border-radius:6px;overflow:hidden}
  th{text-align:left;font-weight:600;font-size:11.5px;letter-spacing:.04em;color:#8a8275;
     padding:8px 10px;border-bottom:1px solid var(--line);background:#fdf8f0}
  td{padding:9px 10px;border-bottom:1px solid rgba(0,0,0,.05);vertical-align:top;line-height:1.6}
  tr:last-child td{border-bottom:none}
  td.nm{width:30%;font-weight:600;color:#2e2a26}
  td.nm .age{display:block;font-weight:400;font-size:11.5px;color:#8a8275;margin-top:2px}
  td.ours{width:26%;color:#154a86}
  td.why{color:#5f5a51}
  tr.s-form td.nm{box-shadow:inset 3px 0 0 #d08a2c}
  tr.s-none td.nm{box-shadow:inset 3px 0 0 #c9c0b2}
  tr.s-has td.nm{box-shadow:inset 3px 0 0 #1e63b0}
  .breaks{margin:0 0 8px;padding-left:18px;font-size:13px;line-height:1.9;color:#5f5a51}
  .breaks b{color:#8a4d12}
  .card{margin:0 0 30px;padding:16px 18px 8px;border:1px solid var(--line);border-radius:var(--radius-sm);
        background:var(--card)}
  .card p{margin:0 0 8px;font-size:13px;line-height:1.8;color:#5f5a51}
  .card .k{font-size:12px;letter-spacing:.06em;color:var(--muted);margin:0 0 8px}
  footer{margin-top:36px;padding-top:16px;border-top:1px solid var(--line);
         font-size:12px;line-height:1.8;color:#8a8275}
  footer a{color:var(--brand)}
</style>
</head>
<body class="subj-math">
<div class="wrap">
  <p class="kicker">对照 · 小学数学 × Marble taxonomy · 第二层</p>
  <h1>Marble 的测量 67 条，教材讲了 __COVER__%，我们把它变成概念的只有 __CONCEPT__%</h1>
  <p class="lede">这一层不看年龄——年龄只说明「什么时候教」，概念才说明「教没教」。
  基准是 Marble 在这个领域里的<b>全部 __N__ 条</b>，一条不切；然后逐条问我方：有没有？</p>
  <p class="rule">判定只有三种，中间态最重要：<b>有</b>＝我方有对应概念（可一条对多条）；
  <b>形有</b>＝教材里有这个内容，但概念层是空的（活动页、开篇、单元目标里）——
  <b>这是我们自己的洞，不是教材的</b>；<b>无</b>＝教材不编或不教。</p>
  <ul class="kpi">
    <li>基准 <b>__N__</b> 条</li>
    <li>有 <b>__HAS__</b></li>
    <li>形有 <b>__FORM__</b></li>
    <li>无 <b>__NONE__</b></li>
    <li>教材覆盖度 <b>__COVER__%</b></li>
    <li>概念化率 <b>__CONCEPT__%</b></li>
  </ul>
  <div class="bar">__BAR__</div>
  <div class="scale"><span>0</span><span>有 __HAS__ · 形有 __FORM__ · 无 __NONE__</span><span>__N__</span></div>

  <h2>形有<span class="n">__FORM__ 条 · 教材有、概念层空</span></h2>
  <p class="sub">这些是最该动手的一批：内容就在教材里，漏在我们自己的抽取上。</p>
  <table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>差在哪</th></tr></thead>
  <tbody>__FORMROWS__</tbody></table>

  <h2>无<span class="n">__NONE__ 条 · 教材不编或不教</span></h2>
  <p class="sub">要分两类看：<b>该补的缺口</b>（容量比较、周长、点图）和<b>不必补的差异</b>（罗马数字钟面、英制单位、守恒）。</p>
  <table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>为什么不在这里</th></tr></thead>
  <tbody>__NONEROWS__</tbody></table>

  <h2>有<span class="n">__HAS__ 条 · 已经对上的</span></h2>
  <table><thead><tr><th>Marble 的一条</th><th>我方概念</th><th>说明</th></tr></thead>
  <tbody>__HASROWS__</tbody></table>

  <h2>前置断层<span class="n">教了结论，没教前提</span></h2>
  <div class="card">
    <p class="k">Marble 的硬前置边里，两端都落在这个领域的有 __HARDEDGE__ 条</p>
    <p>这是年龄轴给不了的度量：它不问「谁先教」，只问「缺了哪一环」。
    不过 Marble 的边是按它自己的教学逻辑画的，一条断层说明「这一环我们没写下来」，
    不等于「孩子一定不会」——别把它读成硬约束。</p>
    <p><b>真断层 __NBREAK__ 条</b>（终点我有、起点我无）：</p>
    <ul class="breaks">__BREAKS__</ul>
    <p><b>半断层 __NHALF__ 条</b>（终点我有、起点只是形有，补录后自动消失）：</p>
    <ul class="breaks">__HALFS__</ul>
  </div>

  <footer>
    基准：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1
    Mathematics × __DOMAIN__ 全部 __N__ 条（含 6 岁前的 __NPRE__ 条）。
    判定表 <code>data/derived/marble_coverage.json</code>（唯一权威源，逐条可核），
    生成脚本 <code>scripts/build_marble_coverage.py</code>。
    这是第二层的<b>试点：只有测量一个领域</b>，另外 11 个领域按同一口径待判。
  </footer>
</div>
</body>
</html>
"""

repl = {
    "__TOKENS__": tokens_css, "__DOMAIN__": DOMAIN, "__N__": str(n),
    "__NPRE__": str(len(pre)), "__HAS__": str(cnt["has"]), "__FORM__": str(cnt["form"]),
    "__NONE__": str(cnt["none"]), "__COVER__": "%.0f" % (cover * 100),
    "__CONCEPT__": "%.0f" % (concept * 100), "__BAR__": bar(),
    "__FORMROWS__": rows_html([x for x in items if x["state"] == "form"]),
    "__NONEROWS__": rows_html([x for x in items if x["state"] == "none"]),
    "__HASROWS__": rows_html([x for x in items if x["state"] == "has"]),
    "__HARDEDGE__": str(len(hard_in)), "__NBREAK__": str(len(breaks)),
    "__NHALF__": str(len(halfs)),
    "__BREAKS__": brk_html or "<li>（无）</li>",
    "__HALFS__": half_html or "<li>（无）</li>",
}
html = TPL
for k, v in repl.items():
    html = html.replace(k, v)

open(OUT_HTML, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）" % (OUT_HTML, len(html.encode("utf-8"))))

