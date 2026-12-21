# -*- coding: utf-8 -*-
"""第二层：以 Marble 的 concept 为基准，逐条判我方覆盖（四态），逐域推进。

读 data/derived/marble_coverage.json（唯一权威判定表，多域）→
  docs/marble-coverage.md         报告
  output/web/marble-cover.html    页面（按域切换）

四态：has 我方有对应 / form 教材有形概念层缺 / guide 教材不编但《3—6岁指南》有目标 / none 两边都不列。
guide 只对 6 岁前条目成立（指南只覆盖 3–6 岁），且只从 none 里升上来：
教材已经编了的（has/form）就按教材算，不能因为有学前目标就把我们自己的概念层洞抹掉。
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MARBLE = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
DEPS = os.path.join(ROOT, "data", "cache", "marble", "dependencies.json")
COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
GUIDE = os.path.join(ROOT, "data", "derived", "pre6_guide.json")
# 《3—6岁指南》里被撞上的目标句，已经收成「概念」（短名 + 原文 + 罩住的条目）。
# 有了它，覆盖率页第二列（我方最接近的概念）在学前段就不再是「—」。
CONC = os.path.join(ROOT, "data", "derived", "pre6_concepts.json")
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
SUPP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
OUT_MD = os.path.join(ROOT, "docs", "marble-coverage.md")
OUT_HTML = os.path.join(ROOT, "output", "web", "marble-cover.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")

DOMAIN_CN = {
    "Measurement": "测量", "Fractions": "分数 · 小数 · 百分数", "Geometry": "几何",
    "Multiplication & Division": "乘除", "Mathematical Thinking": "数学思维",
    "Number Representation & Place Value": "数的表示与位值",
    "Data & Statistics": "数据与统计", "Addition & Subtraction": "加减",
    "Algebra": "代数", "Ratio & Proportion": "比与比例",
    "Counting & Cardinality": "数数与基数", "Probability": "概率",
}
STATE_CN = {"has": "有", "form": "形有", "guide": "学前有", "none": "无"}
STATE_ORDER = ("has", "form", "guide", "none")

cov = json.load(open(COV, encoding="utf-8"))
gd = json.load(open(GUIDE, encoding="utf-8"))
gmap = {r["id"]: r for r in gd["items"]}
gtg = gd["targets"]
gc = json.load(open(CONC, encoding="utf-8"))
gconc = {}                       # marble 条目 id -> 它落到的《指南》概念
for _c in gc["concepts"]:
    for _m in _c["marbles"]:
        gconc[_m["id"]] = _c
GTG_SHORT = {"G1": "目标1", "G2": "目标2", "G3": "目标3"}
gdom = {}
for _d in cov["domains"]:
    for _it in _d["items"]:
        gdom[_it["id"]] = _d.get("cn") or DOMAIN_CN.get(_d["domain"], _d["domain"])
mt = {x["id"]: x for x in json.load(open(MARBLE, encoding="utf-8"))["topics"]
      if x["subject"] == "Mathematics"}
mine = {}
for c in json.load(open(CONCEPTS, encoding="utf-8"))["concepts"]:
    if c["subject"] == "math":
        mine[c["id"]] = c
for c in json.load(open(SUPP, encoding="utf-8"))["concepts"]:
    mine[c["id"]] = c
edges_all = json.load(open(DEPS, encoding="utf-8"))["dependencies"]

# 我方基数与判定表实际引用：页面上必须写清楚「比的池子是多大」，否则百分比没有分母。
# 初中六册并进来以后，这个分母从「小学 12 册」变成「一至九年级」，不写就等于藏了半张牌。
ours_used = {o for d in cov["domains"] for it in d["items"] for o in (it.get("ours") or [])}
N_MINE = len(mine)
N_MINE_P = sum(1 for c in mine.values() if (c.get("grade") or 99) <= 6)
N_MINE_J = N_MINE - N_MINE_P
N_CON = sum(1 for c in mine.values() if not c["id"].startswith("c:sup"))
N_CON_P = sum(1 for c in mine.values()
              if not c["id"].startswith("c:sup") and (c.get("grade") or 99) <= 6)
N_CON_J = N_CON - N_CON_P
N_SUP = N_MINE - N_CON
N_USED = len(ours_used)
N_USED_P = sum(1 for i in ours_used
               if ((mine.get(i) or {}).get("grade") or 99) <= 6)
N_USED_J = N_USED - N_USED_P

all_n = {}
for x in mt.values():
    all_n[x["domain"]] = all_n.get(x["domain"], 0) + 1


def short_ours(i):
    c = mine[i]
    nm = c["name"] if len(c["name"]) <= 14 else c["name"][:14] + "…"
    return "%s「%s」" % (c["book_id"].split("-")[-1], nm)


bad = []
res = []
for dm in cov["domains"]:
    D, items = dm["domain"], dm["items"]
    for it in items:
        if it["id"] not in mt:
            bad.append("Marble 里没有这个 id：%s" % it["id"])
        if it["state"] not in ("has", "form", "none"):
            bad.append("state 非法：%s（%s）" % (it["state"], it["name"]))
        if it["state"] == "has" and not it["ours"]:
            bad.append("判「有」但没指我方 id：%s" % it["name"])
        for o in it["ours"]:
            if o not in mine:
                bad.append("我方没有这个 id：%s（%s）" % (o, it["name"]))
        # 四态：只有「教材没有、但学前指南有目标」的 6 岁前条目才升成 guide
        it["st0"] = it["state"]
        g = gmap.get(it["id"])
        if g and g["verdict"] in ("strong", "part"):
            if not (it.get("pre6") or it["age"][0] <= 5):
                bad.append("指南只覆盖 3–6 岁，这条不该进学前对照：%s（%d–%d 岁）"
                           % (it["name"], it["age"][0], it["age"][1]))
            if it["state"] == "none":
                it["state"] = "guide"
    extra = sorted(set(x["id"] for x in mt.values() if x["domain"] == D)
                   - set(it["id"] for it in items))
    if extra:
        bad.append("%s 有 %d 条没判：%s" % (D, len(extra), "、".join(extra[:5])))

    n = len(items)
    cnt = {s: sum(1 for x in items if x["state"] == s) for s in STATE_CN}
    cover = (cnt["has"] + cnt["form"]) / float(n)
    concept = cnt["has"] / float(n)
    ids = set(x["id"] for x in items)
    st = {x["id"]: x["state"] for x in items}
    nm = {x["id"]: x["name"] for x in items}
    hard_in = [e for e in edges_all
               if e["strength"] == "hard" and e["topicId"] in ids and e["prerequisiteId"] in ids]
    breaks = [e for e in hard_in
              if st[e["topicId"]] == "has" and st[e["prerequisiteId"]] == "none"]
    halfs = [e for e in hard_in
             if st[e["topicId"]] == "has" and st[e["prerequisiteId"]] == "form"]
    pre = [x for x in items if x.get("pre6")]
    pri = [x for x in items if x["age"][1] <= 13]
    pcnt = {s: sum(1 for x in pri if x["state"] == s) for s in STATE_CN}
    pcover = (pcnt["has"] + pcnt["form"]) / float(len(pri)) if pri else 0
    pconcept = pcnt["has"] / float(len(pri)) if pri else 0
    res.append({"domain": D, "cn": dm.get("cn") or DOMAIN_CN.get(D, D), "items": items,
                "n": n, "cnt": cnt, "cover": cover, "concept": concept,
                "hard": hard_in, "breaks": breaks, "halfs": halfs, "pre": pre, "nm": nm,
                "pn": len(pri), "pcnt": pcnt, "pcover": pcover, "pconcept": pconcept,
                "alo": min(x["age"][0] for x in items),      # 本域最早出现几岁
                "ahi": max(x["age"][1] for x in items),      # 本域最深到几岁
                "used": len({o for x in items for o in x["ours"]})})
if bad:
    raise SystemExit("判定表有问题：\n  " + "\n  ".join(bad))

# 顺序按「这个域从几岁开始」排，起始年龄小的在前——跟教材从内圈往外读、跟孩子真实进度一致。
# 同龄先看跨度（收得早的在前），再按条数多的在前，最后中文名兜底。
# 之前是照 marble_coverage.json 里域的先后画（那是判定时随手排的），读起来没有任何线索。
res.sort(key=lambda r: (r["alo"], r["ahi"], -r["n"], r["cn"]))

judged = {r["domain"] for r in res}
todo = [(d, all_n.get(d, 0)) for d in DOMAIN_CN if d not in judged]
todo.sort(key=lambda x: -x[1])

# ============ md ============
L = []
A = L.append
A("# Marble 数学 × 我方：概念覆盖（第二层，逐域）")
A("")
A("> 基准面：Marble `data/topics.json` 里 Mathematics 某 domain 的**全部条目**，不按年龄切。"
  "判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；"
  "生成脚本 `scripts/build_marble_coverage.py`。")
A("")
A("## 总览")
A("")
A("域按**起始年龄**排（小的在前），同龄按跨度、再按条数。这个顺序不是 Marble 给的，是这里定的："
  "它读起来等于「孩子几岁会撞上这一块」。")
A("")
A("| 域 | 年龄 | 基准条数 | 其中小学段 | 有 | 形有 | 学前有 | 无 | 全量覆盖 | 全量概念化 | 小学段覆盖 |")
A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in res:
    A("| %s | %d–%d 岁 | %d | %d | %d | %d | %d | %d | %.0f%% | %.0f%% | %.0f%% |"
      % (r["cn"], r["alo"], r["ahi"], r["n"], r["pn"], r["cnt"]["has"], r["cnt"]["form"],
         r["cnt"]["guide"], r["cnt"]["none"], r["cover"] * 100, r["concept"] * 100, r["pcover"] * 100))
A("")
A("四态：**有**＝我方有概念；**形有**＝教材有内容、概念层空（我们自己的洞）；"
  "**学前有**＝教材不编，但《3—6岁儿童学习与发展指南》数学认知里有这条目标（不是缺口）；"
  "**无**＝教材和指南都不列。`学前有`只可能出现在 6 岁前的条目上——指南只覆盖 3–6 岁。")
A("")
A("比的是什么池子（这句比百分比重要）：我方基数 **%d 条**＝教材概念 %d"
  "（一至六年级 %d · 七至九年级 %d）+ 活动页补录 %d；判定表实际引用到 **%d 条**（小学 %d · 初中 %d）。"
  "剩下 %d 条没被引用不是漏判——本层是从 Marble 的条目出发问「我方有没有」，"
  "Marble 没有对应提问的概念，天然不会出现在这张表里。"
  % (N_MINE, N_CON, N_CON_P, N_CON_J, N_SUP, N_USED, N_USED_P, N_USED_J, N_MINE - N_USED))
A("")
A("「小学段」＝年龄上界 ≤13 的条目。这一列留着的唯一用途是跟第一层同尺"
  "（第一层只比小学 12 册那六年）。本层的判定表已经含初中六册——"
  "几何、代数、数据与统计、概率、比与比例这几个深到 14–15 岁的域，"
  "全量口径是拿人教版一至九年级整条线在比，不是「初中不在范围」式的免责。")
A("")
if todo:
    A("待判 %d 个域：%s。" % (len(todo), "、".join("%s %d 条" % (DOMAIN_CN[d], n) for d, n in todo)))
    A("")
    A("这里的条数是**该域全部条目**（含 11–13 岁段），所以比第一层「小学段」的数字大；"
      "多出来的是初中段条目，判定时同样一条不切——切了就等于预设「我们不需要」。")
    A("")

GV = {"strong": "强", "part": "部分", "none": "无"}
_g = [x for x in gd["items"] if x["verdict"] != "none"]
A("## 6 岁前：25 条对《3—6岁儿童学习与发展指南》")
A("")
A("教材从 1 年级（6 岁）开始编，Marble 有一批条目从 3–5 岁就起。判它们「缺失」之前，"
  "得先问一句中国这套课程在这个年龄有没有目标——答案是教育部 2012 年那份指南，"
  "数学认知列在科学领域下，三条目标。")
A("")
A("**结果：%d 条指南有目标（强 %d / 部分 %d），%d 条两边都不列。**"
  "有目标的那批不是缺口，是「入学前就该有、教材默认孩子带着进来」。"
  % (len(_g), sum(1 for x in _g if x["verdict"] == "strong"),
     sum(1 for x in _g if x["verdict"] == "part"),
     sum(1 for x in gd["items"] if x["verdict"] == "none")))
A("")
A("| Marble 条目 | 年龄 | 领域 | 教材 | 指南目标 · 年龄档 | 指南原文 | 判定 |")
A("|---|---|---|---|---|---|---|")
_st0 = {x["id"]: x.get("st0", x["state"]) for r in res for x in r["items"]}
for x in sorted(gd["items"], key=lambda x: (x["age"][0], x["name"])):
    if x["verdict"] == "none":
        A("| %s | %d–%d 岁 | %s | %s | — | — | 无 |"
          % (x["name"], x["age"][0], x["age"][1], gdom.get(x["id"], "—"),
             STATE_CN[_st0.get(x["id"], "none")]))
    else:
        A("| %s | %d–%d 岁 | %s | %s | %s · %s | 「%s」 | %s |"
          % (x["name"], x["age"][0], x["age"][1], gdom.get(x["id"], "—"),
             STATE_CN[_st0.get(x["id"], "none")],
             gtg[x["target"]]["name"].split(" ")[0], x["band"], x["quote"], GV[x["verdict"]]))
A("")
A("逐条判定的理由、以及「部分」为什么只算部分，见 `docs/pre6-guide-mapping.md`"
  "（由 `scripts/build_pre6_guide.py` 从同一份 `pre6_guide.json` 生成，两边不会漂）。")
A("")

for r in res:
    n, cnt = r["n"], r["cnt"]
    A("---")
    A("")
    A("## %s（%d–%d 岁）：%d 条，教材讲了 %.0f%%，概念化 %.0f%%"
      % (r["cn"], r["alo"], r["ahi"], n, r["cover"] * 100, r["concept"] * 100))
    A("")
    A("四态：**有** %d / **形有** %d / **学前有** %d / **无** %d。"
      "教材覆盖度 =（有+形有）/ %d = %.0f%%；概念化率 = 有 / %d = %.0f%%。"
      % (cnt["has"], cnt["form"], cnt["guide"], cnt["none"], n, r["cover"] * 100, n, r["concept"] * 100))
    A("")
    if r["pn"] != n:
        A("只看小学段（年龄上界 ≤13）的 %d 条：有 %d / 形有 %d / 学前有 %d / 无 %d，"
          "覆盖 **%.0f%%**、概念化 **%.0f%%**；另外 %d 条落在 14–15 岁（初中），本就不在小学教材范围。"
          % (r["pn"], r["pcnt"]["has"], r["pcnt"]["form"], r["pcnt"]["guide"], r["pcnt"]["none"],
             r["pcover"] * 100, r["pconcept"] * 100, n - r["pn"]))
        A("")
    if r["pre"]:
        pc = {s: sum(1 for x in r["pre"] if x["state"] == s) for s in STATE_CN}
        A("6 岁前那 %d 条单独记：有 %d、形有 %d、学前有 %d、无 %d。"
          "这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。"
          % (len(r["pre"]), pc["has"], pc["form"], pc["guide"], pc["none"]))
        A("")
    A("### 形有 %d 条" % cnt["form"])
    A("")
    for x in [y for y in r["items"] if y["state"] == "form"]:
        o = ("→ " + "、".join(short_ours(i) for i in x["ours"])) if x["ours"] else ""
        A("- **%s**（%d–%d 岁）%s  %s" % (x["name"], x["age"][0], x["age"][1], o, x["note"]))
    A("")
    if cnt["guide"]:
        A("### 学前有 %d 条" % cnt["guide"])
        A("")
        A("教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，"
          "也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。")
        A("")
        for x in [y for y in r["items"] if y["state"] == "guide"]:
            A("- **%s**（%d–%d 岁）%s" % (x["name"], x["age"][0], x["age"][1], x["note"]))
        A("")
    A("### 无 %d 条" % cnt["none"])
    A("")
    for x in [y for y in r["items"] if y["state"] == "none"]:
        A("- **%s**（%d–%d 岁）%s" % (x["name"], x["age"][0], x["age"][1], x["note"]))
    A("")
    A("### 前置断层")
    A("")
    A("两端都落在本域的硬前置边 %d 条：真断层 %d、半断层 %d。"
      % (len(r["hard"]), len(r["breaks"]), len(r["halfs"])))
    A("")
    for e in sorted(r["breaks"], key=lambda e: e["prerequisiteId"]):
        A("- 缺 **%s** → 却教了 **%s**" % (r["nm"][e["prerequisiteId"]], r["nm"][e["topicId"]]))
    for e in sorted(r["halfs"], key=lambda e: e["prerequisiteId"]):
        A("- **%s**（形有）→ **%s**（有）" % (r["nm"][e["prerequisiteId"]], r["nm"][e["topicId"]]))
    A("")

open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
print("写出 %s（%d 行）" % (OUT_MD, len(L)))
for r in res:
    print("%-22s %d 条：有 %d / 形有 %d / 学前有 %d / 无 %d；覆盖 %.0f%%，概念化 %.0f%%；断层 真%d/半%d"
          % (r["domain"], r["n"], r["cnt"]["has"], r["cnt"]["form"], r["cnt"]["guide"],
             r["cnt"]["none"], r["cover"] * 100, r["concept"] * 100,
             len(r["breaks"]), len(r["halfs"])))
print("待判 %d 域：%s" % (len(todo), "、".join(d for d, _ in todo)))


# ============ html ============
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def age_txt(x):
    a, b = x["age"][0], x["age"][1]
    rng = ("%d 岁" % a) if a == b else ("%d–%d 岁" % (a, b))
    return rng + ("　·　6 岁前" if x.get("pre6") else "")


def conc_cell(c):
    """我方这一列对学前条目怎么写：教材没有，但《指南》有目标句——那就是我们这边最接近的概念。
    写成「学前·目标2｜量的属性：大小·多少·高矮·长短（3~4岁）」，不带原文（原文进第三列）。"""
    return ('<i class="pt">学前·%s</i>%s<span class="age">%s</span>'
            % (GTG_SHORT.get(c["target"], c["target"]), esc(c["name"]), esc(c["band"])))


def note_html(x):
    """第三列：教材那边的情形 + （有概念时）《指南》原文。
    判定表里的 note 是「教材情形｜【学前指南】…原文…」这种拼法，这里把后半换成干净的原文引用，
    免得同一个概念在第二列、第三列各说一遍还说法不同。"""
    n = x["note"]
    i = n.find("｜【")
    if i < 0:
        return esc(n)
    head = esc(n[:i])
    c = gconc.get(x["id"])
    if c and c.get("quote"):
        return head + ('<span class="gq">《指南》原文：「%s」</span>' % esc(c["quote"]))
    return head + esc(n[i + 1:])


def rows_html(xs):
    out = []
    for x in xs:
        c = gconc.get(x["id"])
        if x["ours"]:
            ours = "、".join(esc(short_ours(i)) for i in x["ours"])
        elif c:
            ours = conc_cell(c)
        else:
            ours = "—"
        out.append(
            '<tr class="s-%s"><td class="nm">%s<span class="age">%s</span></td>'
            '<td class="ours">%s</td><td class="why">%s</td></tr>'
            % (x["state"], esc(x["name"]), age_txt(x), ours, note_html(x)))
    return "\n".join(out)


def barhtml(r):
    out = []
    for s in STATE_ORDER:
        if not r["cnt"][s]:
            continue
        w = r["cnt"][s] / float(r["n"]) * 100
        out.append('<span class="seg %s" style="width:%.2f%%"><b>%d</b></span>' % (s, w, r["cnt"][s]))
    return "".join(out)


def section(r, first):
    brk = "".join('<li>缺 <b>%s</b> → 却教了 <b>%s</b></li>'
                  % (esc(next((x["name"] for x in r["items"] if x["id"] == e["prerequisiteId"]), e["prerequisiteId"])),
                     esc(next((x["name"] for x in r["items"] if x["id"] == e["topicId"]), e["topicId"])))
                  for e in sorted(r["breaks"], key=lambda e: e["prerequisiteId"])) or "<li>（无）</li>"
    half = "".join('<li><b>%s</b>（形有）→ <b>%s</b>（有）</li>'
                   % (esc(next((x["name"] for x in r["items"] if x["id"] == e["prerequisiteId"]), e["prerequisiteId"])),
                      esc(next((x["name"] for x in r["items"] if x["id"] == e["topicId"]), e["topicId"])))
                   for e in sorted(r["halfs"], key=lambda e: e["prerequisiteId"])) or "<li>（无）</li>"
    h = ['<section id="d-%s" class="dom"%s>' % (r["domain"].replace(" ", "-").replace("&", ""), "" if first else " hidden")]
    h.append('<h2>%s<span class="n">%d–%d 岁 · %d 条 · 教材覆盖 %.0f%% · 概念化 %.0f%%</span></h2>'
             % (r["cn"], r["alo"], r["ahi"], r["n"], r["cover"] * 100, r["concept"] * 100))
    h.append('<div class="bar">%s</div>' % barhtml(r))
    h.append('<div class="scale"><span>0</span><span>有 %d · 形有 %d · 学前有 %d · 无 %d</span><span>%d</span></div>'
             % (r["cnt"]["has"], r["cnt"]["form"], r["cnt"]["guide"], r["cnt"]["none"], r["n"]))
    h.append('<h3>形有<span class="n">%d 条 · 教材有、概念层空</span></h3>' % r["cnt"]["form"])
    h.append('<p class="sub">最该动手的一批：内容就在教材里，漏在我们自己的抽取上。</p>')
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>差在哪</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "form"]))
    if r["cnt"]["guide"]:
        h.append('<h3>学前有<span class="n">%d 条 · 教材不编、《3—6岁指南》有目标</span></h3>' % r["cnt"]["guide"])
        h.append('<p class="sub">这批不算缺口：入学前就该有，教材默认孩子带着它进来。'
                 '不补成「教材概念」，但要记得它是这一块的起点。</p>')
        h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>教材不编，指南怎么说</th></tr></thead><tbody>%s</tbody></table>'
                 % rows_html([x for x in r["items"] if x["state"] == "guide"]))
    h.append('<h3>无<span class="n">%d 条 · 教材不编、指南也没有</span></h3>' % r["cnt"]["none"])
    h.append('<p class="sub">两套都不列：一半是结构差异（Marble 把成人建模拆到 5 岁），一半是该补的缺口。</p>')
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方最接近的概念</th><th>为什么不在这里</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "none"]))
    h.append('<h3>有<span class="n">%d 条 · 已经对上的</span></h3>' % r["cnt"]["has"])
    h.append('<table><thead><tr><th>Marble 的一条</th><th>我方概念</th><th>说明</th></tr></thead><tbody>%s</tbody></table>'
             % rows_html([x for x in r["items"] if x["state"] == "has"]))
    h.append('<h3>前置断层<span class="n">教了结论，没教前提</span></h3>')
    h.append('<div class="card"><p class="k">两端都落在本域的硬前置边 %d 条</p>' % len(r["hard"]))
    h.append('<p>它不问「谁先教」，只问「缺了哪一环」。一条断层只说明「这一环我们没写下来」，'
             '不等于孩子一定不会，更不等于教材漏教。</p>')
    h.append('<p><b>真断层 %d 条</b>（终点我有、起点我无）：</p><ul class="breaks">%s</ul>' % (len(r["breaks"]), brk))
    h.append('<p><b>半断层 %d 条</b>（终点我有、起点只是形有）：</p><ul class="breaks">%s</ul>' % (len(r["halfs"]), half))
    h.append('</div></section>')
    return "\n".join(h)


tabs = "".join('<button class="tab%s" data-t="d-%s">%s<i>%d–%d 岁</i><span>%d</span></button>'
               % (" on" if i == 0 else "", r["domain"].replace(" ", "-").replace("&", ""),
                  r["cn"], r["alo"], r["ahi"], r["n"])
               for i, r in enumerate(res))
tabs += ('<button class="tab" data-t="d-pre6">6 岁前 ×《指南》概念<i>3–6 岁</i><span>%d</span></button>'
         % len(gc["concepts"]))


def guide_section():
    """这一页不再是「25 条谁强谁弱」的判定表，而是 12 条《指南》概念本身：
    每条写清目标、年龄段、原文，以及它罩住了哪几条 Marble 条目。
    判定（强/部分）只作为每条 Marble 条目后面的小标签，不再是这张表的主轴——
    主轴换成了「概念」，因为补不补、补什么，要看的是概念。"""
    cs = gc["concepts"]
    n_items = sum(len(c["marbles"]) for c in cs)
    h = ['<section id="d-pre6" class="dom" hidden>']
    h.append('<h2>6 岁前：Marble 的 %d 条，落到《3—6岁儿童学习与发展指南》的 %d 条概念<span class="n">'
             '教材不编 · 指南有目标 · 两边都无 %d 条</span></h2>'
             % (gc["coverage"]["items_in"], len(cs), gc["coverage"]["items_in"] - n_items))
    h.append('<p class="sub">人教版从一年级（6 岁）起编，Marble 有一批条目 3–5 岁就起，'
             '所以覆盖率页上它们曾显示成「无」。但「缺不缺」不能只拿小学教材对——'
             '中国这套课程在学前也有官方目标：教育部《3—6岁儿童学习与发展指南》(2012) 科学领域'
             '「数学认知」三条目标，按 3~4 / 4~5 / 5~6 岁给了典型表现。</p>')
    h.append('<p class="sub">把撞上的 %d 条 Marble 条目逐条对上去，去重后是 <b>%d 条概念</b>：'
             '这些就是各域「我方最接近的概念」列里 6 岁前那些小节的内容来源，'
             '它们是「入学前就该有、教材默认孩子带着进来」的起点，不是教材缺口。'
             '剩下 <b>%d 条两边都不列</b>——指南的数学认知只到「10 以内加减 + 简单记录表」，'
             '跳数、估算、乘法阵列、事件时间排序本就不在学前目标里。</p>'
             % (gc["coverage"]["items_in"], len(cs), gc["coverage"]["items_in"] - n_items))
    h.append('<table class="gt gtp"><thead><tr><th>《指南》概念</th><th>目标 · 年龄</th>'
             '<th>原文</th><th>罩住的 Marble 条目</th></tr></thead><tbody>')
    VTAG = {"strong": "强", "part": "部分"}
    for c in cs:
        ms = "".join('<li>%s<i class="v %s">%s</i></li>'
                     % (esc(m["name"]), m["verdict"], VTAG.get(m["verdict"], m["verdict"]))
                     for m in sorted(c["marbles"], key=lambda m: m["name"]))
        h.append('<tr class="s-guide"><td class="nm">%s<span class="age">%s</span></td>'
                 '<td class="ct">%s<br>%s</td><td class="why">「%s」</td>'
                 '<td class="why"><ul class="ml">%s</ul></td></tr>'
                 % (esc(c["name"]), esc(c["kind"] == "advice" and "教育建议" or "典型表现"),
                    GTG_SHORT.get(c["target"], c["target"]), esc(c["band"]),
                    esc(c["quote"] or "（只在教育建议里出现，没有单独一句）"), ms))
    h.append('</tbody></table>')
    h.append('<p class="sub">逐条判定理由见 <code>docs/pre6-guide-mapping.md</code>；'
             '概念层同源于 <code>data/derived/pre6_concepts.json</code>'
             '（由 <code>scripts/build_pre6_concepts.py</code> 从 <code>pre6_guide.json</code> 归并）。</p>')
    h.append('</section>')
    return "\n".join(h)


secs = "\n".join(section(r, i == 0) for i, r in enumerate(res)) + "\n" + guide_section()
over = "".join('<tr><td>%s</td><td class="ct">%d–%d 岁</td><td class="ct">%d</td><td class="ct">%d</td><td>%s</td><td class="ct">%.0f%%</td><td class="ct">%.0f%%</td><td class="ct">%.0f%%</td></tr>'
               % (r["cn"], r["alo"], r["ahi"], r["n"], r["pn"], "已判", r["cover"] * 100, r["concept"] * 100, r["pcover"] * 100) for r in res)
over += "".join('<tr class="todo"><td>%s</td><td class="ct">—</td><td class="ct">%d</td><td class="ct">—</td><td>待判</td><td class="ct">—</td><td class="ct">—</td><td class="ct">—</td></tr>'
                % (DOMAIN_CN[d], n) for d, n in todo)

r0 = res[0]
if len(res) <= 3:
    h1 = "、".join("%s %d 条成概念 %.0f%%" % (r["cn"], r["n"], r["concept"] * 100) for r in res)
else:
    lo = min(res, key=lambda r: r["concept"])
    hi = max(res, key=lambda r: r["concept"])
    h1 = ("%d 个领域全部判完，概念化从 %.0f%%（%s）到 %.0f%%（%s）"
          % (len(res), lo["concept"] * 100, lo["cn"], hi["concept"] * 100, hi["cn"])
          + ("，还有 %d 个待判" % len(todo) if todo else "——没有待判的领域了"))

tokens_css = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble × 我方：概念覆盖</title>
<style>
__TOKENS__
  *{box-sizing:border-box}
  body{background:var(--paper)}
  .wrap{max-width:1080px;margin:0 auto;padding:34px 20px 70px}
  .kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
  h1{margin:0 0 12px;font-size:28px;line-height:1.34;letter-spacing:-.01em}
  .lede{margin:0 0 18px;max-width:66ch;font-size:15px;color:#57534c}
  .lede b{color:#3f3b35}
  .rule{margin:0 0 22px;padding-left:13px;border-left:2px solid var(--brand);
        font-size:13px;line-height:1.85;color:#6d675b;max-width:68ch}
  .rule b{color:#3f3b35;font-weight:600}
  h2{font-size:18px;margin:26px 0 10px;letter-spacing:-.01em}
  h3{font-size:15px;margin:28px 0 6px}
  h2 .n,h3 .n{color:#8a8275;font-weight:400;font-size:12.5px;margin-left:8px}
  .sub{margin:0 0 10px;font-size:13px;color:#6d675b;max-width:72ch}
  .bar{display:flex;height:20px;margin:10px 0 6px;border-radius:4px;overflow:hidden}
  .bar .seg{display:flex;align-items:center;justify-content:center;font-size:11px;color:#fff}
  .bar .has{background:#1e63b0}.bar .form{background:#d08a2c}.bar .guide{background:#2f7d5f}
  .bar .none{background:#c9c0b2;color:#4a453d}
  .scale{display:flex;justify-content:space-between;font-size:11.5px;color:#8a8275;margin:0 0 8px}
  table{width:100%;border-collapse:collapse;font-size:12.6px;background:var(--card);
        border:1px solid var(--line);border-radius:6px;overflow:hidden}
  th{text-align:left;font-weight:600;font-size:11.3px;letter-spacing:.04em;color:#8a8275;
     padding:8px 10px;border-bottom:1px solid var(--line);background:#fdf8f0}
  td{padding:8px 10px;border-bottom:1px solid rgba(0,0,0,.05);vertical-align:top;line-height:1.6}
  tr:last-child td{border-bottom:none}
  td.nm{width:31%;font-weight:600;color:#2e2a26}
  td.nm .age{display:block;font-weight:400;font-size:11.3px;color:#8a8275;margin-top:2px}
  td.ours{width:25%;color:#154a86}
  /* 学前段：教材没有、但《指南》有目标句——第二列给概念，不是「—」 */
  td.ours i.pt{font-style:normal;font-size:11px;line-height:1;padding:3px 6px;border-radius:999px;
    background:#e9f2ea;color:#2f7d5f;margin-right:6px;white-space:nowrap;vertical-align:1px}
  td.ours .age{display:block;font-size:11.3px;color:#8a8275;margin-top:3px}
  td.why .gq{display:block;margin-top:5px;color:#3f6b58;font-size:12.4px}
  td.why ul.ml{margin:0;padding-left:16px}
  td.why ul.ml li{margin:2px 0}
  td.why i.v{font-style:normal;font-size:10.5px;padding:1px 5px;border-radius:999px;margin-left:5px}
  td.why i.v.strong{background:#e4efe7;color:#2f7d5f}
  td.why i.v.part{background:#faeedd;color:#a2701f}
  td.why{color:#5f5a51}
  td.ct{text-align:right;font-variant-numeric:tabular-nums;color:#57534c}
  tr.s-form td.nm{box-shadow:inset 3px 0 0 #d08a2c}
  tr.s-none td.nm{box-shadow:inset 3px 0 0 #c9c0b2}
  tr.s-guide td.nm{box-shadow:inset 3px 0 0 #2f7d5f}
  table.gt{table-layout:fixed}
  table.gt th:first-child,table.gt td:first-child{width:30%}
  table.gt th:nth-child(2),table.gt td:nth-child(2){width:10%;white-space:nowrap}
  table.gt th:nth-child(3),table.gt td:nth-child(3){width:auto}
  table.gt th:nth-child(4),table.gt td:nth-child(4){width:64px;text-align:center;white-space:nowrap;color:#57534c}
  /* 概念索引这张表第四列放的是条目清单，不能挤成 64px */
  table.gtp th:nth-child(1),table.gtp td:nth-child(1){width:24%}
  table.gtp th:nth-child(2),table.gtp td:nth-child(2){width:11%}
  table.gtp th:nth-child(3),table.gtp td:nth-child(3){width:34%}
  table.gtp th:nth-child(4),table.gtp td:nth-child(4){width:31%;text-align:left;white-space:normal}
  tr.s-has td.nm{box-shadow:inset 3px 0 0 #1e63b0}
  tr.todo td{color:#a39b8c;background:#fdfaf4}
  .tabs{display:flex;gap:8px;flex-wrap:wrap;margin:26px 0 0;padding:0 0 0;border-bottom:1px solid var(--line)}
  .tab{appearance:none;border:none;background:none;cursor:pointer;padding:9px 13px;font:inherit;
       font-size:13.5px;color:#7a7364;border-bottom:2px solid transparent;margin-bottom:-1px}
  .tab span{margin-left:7px;font-size:11.5px;color:#a39b8c;font-variant-numeric:tabular-nums}
  .tab i{margin-left:7px;font-style:normal;font-size:11px;color:#a39b8c;font-variant-numeric:tabular-nums}
  .tab.on i{color:#5b8fc9}
  .tab.on{color:#1e63b0;border-bottom-color:#1e63b0;font-weight:600}
  .dom{padding-top:6px}
  .breaks{margin:0 0 10px;padding-left:18px;font-size:12.8px;line-height:1.9;color:#5f5a51}
  .breaks b{color:#8a4d12}
  .card{margin:0 0 26px;padding:15px 18px 6px;border:1px solid var(--line);border-radius:var(--radius-sm);
        background:var(--card)}
  .card p{margin:0 0 8px;font-size:12.8px;line-height:1.8;color:#5f5a51}
  .card .k{font-size:11.8px;letter-spacing:.06em;color:var(--muted);margin:0 0 8px}
  footer{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);
         font-size:12px;line-height:1.8;color:#8a8275}
  footer a{color:var(--brand)}
</style>
</head>
<body class="subj-math">
<div class="wrap">
  <p class="kicker">对照 · 人教版数学（一–九年级）× Marble taxonomy · 第二层</p>
  <h1>以 Marble 的概念为基准，不按年龄：__H1__</h1>
  <p class="lede">年龄只说明「什么时候教」，概念才说明「教没教」。基准是 Marble 每个领域里的
  <b>全部条目</b>，一条不切；然后逐条问我方：有没有？</p>
  <p class="rule">判定四种，中间两态最重要：<b>有</b>＝我方有对应概念（可一条对多条）；
  <b>形有</b>＝教材里有这个内容，但概念层是空的（活动页、开篇、练习里）——
  <b>这是我们自己的洞，不是教材的</b>；<b>学前有</b>＝教材不编、但《3—6岁儿童学习与发展指南》
  数学认知里有这条目标——<b>不是缺口</b>；<b>无</b>＝教材和指南都不列。</p>

  <h2>12 个领域走到哪<span class="n">已判 __JD__ 个 · 待判 __TD__ 个</span></h2>
  <table><thead><tr><th>领域</th><th class="ct">年龄</th><th class="ct">基准条数</th><th class="ct">其中小学段</th><th>状态</th><th class="ct">全量覆盖</th><th class="ct">全量概念化</th><th class="ct">小学段覆盖</th></tr></thead>
  <tbody>__OVER__</tbody></table>
  <p class="sub">领域按<b>起始年龄</b>排（小的在前，同龄按跨度、再按条数）——这个顺序是本页定的，
  读起来等于「孩子几岁会撞上这一块」，不是 Marble 的域清单顺序。</p>
  <p class="sub">比的是什么池子：我方基数 <b>__OURS__ 条</b>＝教材概念 __CON__（一至六年级 __CONP__ ·
  七至九年级 __CONJ__）+ 活动页补录 __SUP__；判定表实际引用到 <b>__USED__ 条</b>
  （小学 __USEDP__ · 初中 __USEDJ__）。
  剩 __UNUSED__ 条没被引用不是漏判——这层是从 Marble 的条目出发问「我方有没有」，
  Marble 没有对应提问的概念天然不在这张表上。</p>
  <p class="sub">「小学段」＝年龄上界 ≤13 的条目，这一列只跟第一层同尺用（第一层只比小学六年）。
  本层判定表已含初中六册，所以几何、代数、数据与统计、概率、比与比例这几个深到 14–15 岁的域，
  全量口径是拿一至九年级整条线在比，不再有「初中本就不在范围」的免责。</p>

  <nav class="tabs">__TABS__</nav>
__SECS__

  <footer>
    基准：Marble <a href="https://github.com/withmarbleapp/os-taxonomy">os-taxonomy</a> v1，
    Mathematics 各 domain 全部条目（含 6 岁前）。判定表 <code>data/derived/marble_coverage.json</code>
    （唯一权威源，逐条可核），生成脚本 <code>scripts/build_marble_coverage.py</code>。
    另有 __TD__ 个领域待判，全判完才谈「我方完整度是多少」。
  </footer>
</div>
<script>
document.querySelectorAll('.tab').forEach(function (b) {
  b.addEventListener('click', function () {
    document.querySelectorAll('.tab').forEach(function (x) { x.classList.remove('on'); });
    document.querySelectorAll('.dom').forEach(function (s) { s.hidden = true; });
    b.classList.add('on');
    document.getElementById(b.dataset.t).hidden = false;
  });
});
(function () {
  var h = location.hash.slice(1);
  if (!h) return;
  document.querySelectorAll('.tab').forEach(function (x) { x.classList.toggle('on', x.dataset.t === h); });
  document.querySelectorAll('.dom').forEach(function (s) { s.hidden = (s.id !== h); });
})();
</script>
</body>
</html>
"""

repl = {"__TOKENS__": tokens_css, "__H1__": h1, "__OVER__": over, "__TABS__": tabs,
        "__SECS__": secs, "__JD__": str(len(res)), "__TD__": str(len(todo)),
        "__OURS__": str(N_MINE), "__OURSP__": str(N_MINE_P), "__OURSJ__": str(N_MINE_J),
        "__CON__": str(N_CON), "__CONP__": str(N_CON_P), "__CONJ__": str(N_CON_J),
        "__SUP__": str(N_SUP),
        "__USED__": str(N_USED), "__USEDP__": str(N_USED_P), "__USEDJ__": str(N_USED_J),
        "__UNUSED__": str(N_MINE - N_USED)}
html = TPL
for k, v in repl.items():
    html = html.replace(k, v)
open(OUT_HTML, "w", encoding="utf-8").write(html)
print("写出 %s（%d 字节）" % (OUT_HTML, len(html.encode("utf-8"))))
