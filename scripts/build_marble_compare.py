# -*- coding: utf-8 -*-
"""第一层对照：Marble 数学 taxonomy 与本项目小学数学，按「领域」对齐。

产出 docs/marble-compare.md。

口径三条（改这三条结论会翻）：
1. 每个教材主题只挂一个 Marble domain，挂法按 Marble 的切法（小数并进 Fractions、
   运算律进 Mathematical Thinking），不按教材的切法。
2. Marble 侧取 ageRange 完全落在 5-13 岁的条目——我方 1-6 年级是 6-12 岁，
   前后各放宽 1 岁，因为 Marble 的年龄是近似区间不是年级。
3. 我方只算进图的 191 条（concept + skill，去掉「综合实践」里的 2 条），
   activity / review 不入。
"""
import json
import collections
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from unit_theme import UNIT_THEME  # noqa: E402

MARBLE = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
CFG = os.path.join(ROOT, "data", "derived", "marble_map.json")
CONCEPTS = os.path.join(ROOT, "data", "derived", "concepts.json")
OUT = os.path.join(ROOT, "docs", "marble-compare.md")

# Marble 的 12 个数学 domain 中文名。图与表里英文后面都跟这个——
# 读的人不必先在脑子里翻译一层，才能对上教材里的「测量」「分数」「统计」。
DOMAIN_CN = {
    "Measurement": "测量",
    "Fractions": "分数",
    "Geometry": "几何",
    "Multiplication & Division": "乘除",
    "Mathematical Thinking": "数学思维",
    "Number Representation & Place Value": "数的表示与位值",
    "Data & Statistics": "数据与统计",
    "Addition & Subtraction": "加减",
    "Algebra": "代数",
    "Ratio & Proportion": "比与比例",
    "Counting & Cardinality": "数数与基数",
    "Probability": "概率",
}

if not os.path.exists(MARBLE):
    raise SystemExit(
        "缺 Marble 数据。先跑：\n"
        "  curl.exe -sS -L -o data/cache/marble/topics.json "
        "https://raw.githubusercontent.com/withmarbleapp/os-taxonomy/main/data/topics.json")

cfg = json.load(open(CFG, encoding="utf-8"))
themes = cfg["themes"]
mt = json.load(open(MARBLE, encoding="utf-8"))
mall = [x for x in mt["topics"] if x["subject"] == cfg["taxonomy"]["subject"]]
# 小学段：整段年龄落在 5-13 岁
mpri = [x for x in mall if x["ageRangeStart"] >= 5 and x["ageRangeEnd"] <= 13]

# ---- 我方 ----
# 这一层是「同样六年」的同尺对照：Marble 侧只取 5–13 岁，我方就必须只取小学 12 册。
# 初中六册并进 concepts.json 以后，这里若不卡 grade ≤ 6，条数会从 216 直接涨到 434，
# 而标题还写着「同样六年」——那是最容易骗到自己的一个数。
data = json.load(open(CONCEPTS, encoding="utf-8"))
main = [c for c in data["concepts"]
        if c["subject"] == "math"
        and c["type"] in ("concept", "skill")
        # D-735：高中 214 条正式进 concepts.json 了（grade 10–12，unit_id 形如 math-a-g1a:ch1）。
        # 这里必须卡「1 ≤ grade ≤ 6」而不是 grade <= 6：grade 缺省的行若被当成 0 混进来，
        # 「同样六年」这个数就假了。
        and 1 <= (c.get("grade") or 0) <= 6
        # 主题表里还没登记的单元（新加册/单元）不进这张对照，等它自己那一笔把主题登记进来。
        and UNIT_THEME.get(c["unit_id"]) not in (None, "综合实践")]
by_theme = collections.Counter(UNIT_THEME[c["unit_id"]] for c in main)

# ---- 补录层：活动单元里被整块记成 activity 的知识点 ----
SUPP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
sup_all = json.load(open(SUPP, encoding="utf-8"))["concepts"] if os.path.exists(SUPP) else []
sup, sup_drop = [], []
for c in sup_all:
    if (c.get("grade") or 0) > 6:
        continue
    (sup_drop if UNIT_THEME.get(c["unit_id"]) in (None, "综合实践") else sup).append(c)
if sup_drop:
    # 「整理和复习」「综合实践」这类单元本来跨主题，挂一条主题会把整块算到某一个方向去，
    # 所以不参与主题级对照；但条数要说出来，不能让读者以为补录只有 sup 这么多。
    print("  补录里 %d 条落在不挂主题的单元（%s），不进主题级对照"
          % (len(sup_drop), "、".join(sorted({c.get("unit_name") or c["unit_id"] for c in sup_drop}))))

# ---- 映射并计数 ----
missing = sorted((set(by_theme) | {UNIT_THEME[c["unit_id"]] for c in sup}) - set(themes))
if missing:
    raise SystemExit("有主题没在 marble_map.json 里挂 domain：%s" % missing)
import math_taxonomy as MT                                  # noqa: E402

# 树里有两枝是「它没有对口域」的补位子分支（数论、解析几何）：人教主题在 marble_map 里
# 仍按 Marble 的切法挂着（因数与倍数→乘除、位置与方向→几何），但树上已挪进补位枝。
# 不摘出来的话，这里的乘除会比 marble.html 多 3 条、几何多 6 条，两份报告就对不上。
_T2S, _T2D = MT.theme_sub(), MT.theme_domain()
rehomed = {t: _T2S[t] for t in themes if MT.sub_of(_T2D[t]) != _T2S[t]}

our_orig = collections.Counter()
for t, n in by_theme.items():
    if t not in rehomed:
        our_orig[themes[t]["domain"]] += n
our_sup = collections.Counter()
for c in sup:
    t = UNIT_THEME[c["unit_id"]]
    if t not in rehomed:
        our_sup[themes[t]["domain"]] += 1
fill_orig, fill_sup = collections.Counter(), collections.Counter()
for t, n in by_theme.items():
    if t in rehomed:
        fill_orig[rehomed[t]] += n
for c in sup:
    t = UNIT_THEME[c["unit_id"]]
    if t in rehomed:
        fill_sup[rehomed[t]] += 1
our = collections.Counter()
for d in set(our_orig) | set(our_sup):
    our[d] = our_orig.get(d, 0) + our_sup.get(d, 0)
mar = collections.Counter(x["domain"] for x in mpri)

N_OUR_ORIG, N_OUR_SUP = len(main), len(sup)
RATE = len(mpri) / float(N_OUR_ORIG + N_OUR_SUP)   # 补录后才是完整口径
def verd(m, o, rate=RATE):
    """判定：用「相对整体粒度」的偏离，不用原始倍数。阈值 ±8% / ±25%，与 marble.html 同一条。"""
    want = o * rate                            # 按整体粒度折算「该有多少条」
    gap = m - want
    # 判定必须用「相对整体粒度」的偏离，不能用原始倍数：
    # Fractions 59:34 = 1.74，看着像「它更细」，但整体它是我 2.36 倍，
    # 相对而言分数这一块反而是教材切得更细。混用两种读法会让表自相矛盾。
    dev = (gap / want) if want else None
    if o == 0:
        verdict = "只有它有"
    elif m == 0:
        verdict = "只有我有"
    elif dev >= 0.25:
        verdict = "它细得多"
    elif dev >= 0.08:
        verdict = "它略细"
    elif dev > -0.08:
        verdict = "相当"
    elif dev > -0.25:
        verdict = "我略细"
    else:
        verdict = "我细得多"
    gap = (m - o * rate) if (o and m) else (m or -o)
    return {"want": want, "gap": gap, "dev": dev, "verdict": verdict,
            "ratio": (m / o if o else None)}


rows, by_dom = [], {}
for d in sorted(set(list(mar) + list(our)), key=lambda k: -mar.get(k, 0)):
    r = {"domain": d, "cn": DOMAIN_CN.get(d, ""), "mar": mar.get(d, 0),
         "our": our.get(d, 0), "orig": our_orig.get(d, 0), "sup": our_sup.get(d, 0)}
    r.update(verd(r["mar"], r["our"]))
    rows.append(r)
    by_dom[d] = r

def dn(d):
    """英文 domain 名 + 中文——表里第一次出现时不让人猜。"""
    return "%s（%s）" % (d, DOMAIN_CN.get(d, "?"))


# 该 domain 里中心度最高的 3 条，给例子
def top3(d):
    xs = [x for x in mpri if x["domain"] == d]
    xs.sort(key=lambda x: -(x.get("centrality") or 0))
    return [x["name"] for x in xs[:3]]

# 我方该 domain 的条目，按册次列
def our_books(d):
    ts = [t for t in by_theme if themes[t]["domain"] == d]
    books = sorted({c["book_id"] for c in main if UNIT_THEME[c["unit_id"]] in ts})
    return ts, books


# 补录进某个 domain 的条目，按单元分组
def sup_by_unit(d):
    out = collections.OrderedDict()
    for c in sup:
        if themes[UNIT_THEME[c["unit_id"]]]["domain"] != d:
            continue
        out.setdefault(c["unit_id"], []).append(c)
    return out

L = []
A = L.append

A("# Marble 数学 taxonomy × 本项目小学数学：第一层对照")
A("")
A("> 数据：Marble `os-taxonomy` v1 的 `data/topics.json`（数学 514 条）+ 本项目 "
  "`data/derived/concepts.json`（%d 条）与其补录层 `data/derived/concepts_supplement.json`（%d 条）。"
  % (N_OUR_ORIG, N_OUR_SUP))
A("> 生成脚本 `scripts/build_marble_compare.py`，映射表 `data/derived/marble_map.json`。"
  "改映射不用改脚本。")
A("")
A("## 结论（一句话）")
A("")
A("扣掉整体粒度差（它比我细 %.2f 倍）之后：**数学思维、统计、代数、概率这四块明显比我们细；"
  "比例、几何、测量、分数这几块是我们比它细**。补录活动页之前，测量那一行显示「缺 9」，"
  "补录后翻成「更细 32」——那个缺口从头到尾就是口径挡出来的，不是教材没教。" % RATE)
A("")
A("## 0. 先看口径，否则表会读错")
A("")
A("| | 条数 | 说明 |")
A("|---|---:|---|")
A("| Marble 数学（全部） | %d | 12 个 domain，年龄 3–15 岁 |" % len(mall))
A("| Marble 数学（小学段） | %d | ageRange 整段落在 5–13 岁，与本项目 6–12 岁对齐 |" % len(mpri))
A("| 本项目（进图） | %d | concept + skill；「综合实践」里的 2 条与 activity / review 不入 |" % N_OUR_ORIG)
A("| 本项目（补录） | %d | 活动单元里被整块记成 activity 的知识点，按原页补回（见第 3 节） |" % N_OUR_SUP)
A("| 本项目（合计） | **%d** | 本表用它做分母 |" % (N_OUR_ORIG + N_OUR_SUP))
A("| 整体粒度换算率 | **%.2f** | Marble 一条 ≈ 本项目 %.2f 条（补录前是 %.2f） |"
  % (RATE, 1 / RATE, len(mpri) / float(N_OUR_ORIG)))
A("")
A("三条口径选择（改任何一条，下面的结论会翻，见第 4 节）：")
A("① 每个教材主题只挂一个 Marble domain，挂法按 **Marble 的切法**（小数并进 Fractions、"
  "运算律进 Mathematical Thinking），不按教材的切法；")
A("② Marble 侧取 5–13 岁整段落入的条目，前后各放宽 1 岁，因为它的 ageRange 是近似区间；")
A("③ 我方用 **%d 条 = 进图 %d + 补录 %d**；补录条目同样是「一个板块一条」的教材目标粒度，"
  "没有按 Marble 的 micro-topic 拆细。" % (N_OUR_ORIG + N_OUR_SUP, N_OUR_ORIG, N_OUR_SUP))
A("")
A("## 1. 领域密度矩阵（按三层分类）")
A("")
A("「折算」= 合计条数 × %.2f，即**如果按 Marble 的粒度切，这个领域该有多少条**。"
  "缺口为正 = 它在这里比我们细（我们缺），为负 = 我们比它细。" % RATE)
A("")
A("表按 <code>docs/math-taxonomy.md</code> 那棵树排：块（一 / 二 / 三）→ 分支（代数学、"
  "几何学与拓扑学、分析学、离散数学）→ 子分支（算术、数论、初等代数、欧几里得几何、解析几何、"
  "概率论、数理统计、数学思维与推理）→ 域行。**带行只做小计，判定以域行为准**；带行的判定是"
  "把成员域加总后套同一条阈值，用来看整枝的粗细。两枝补位子分支（数论、解析几何）它那侧没有"
  "对口域、只有我方条数：教材「因数与倍数」「位置与方向」两条主题（本表小学切片里 %d 条 / %d 条）"
  "已从乘除、几何里摘出来。" % (fill_orig["数论"] + fill_sup["数论"],
                                fill_orig["解析几何"] + fill_sup["解析几何"]))
A("")
A("| 层 | 域 / 子分支 | 它（小学段） | 进图 | 补录 | 合计 | 折算 | 缺口 | 判定 |")
A("|---|---|---:|---:|---:|---:|---:|---:|---|")

_gs = MT.groups()
_buf, _rbuf = [], []
for _g in _gs:                       # 第一遍：给每个带记下它名下的子分支
    if _g["kind"] == "block":
        _buf, _rbuf = [], []
        _g["subs"] = _buf
    elif _g["kind"] == "branch":
        _rbuf = []
        _g["subs"] = _rbuf
    else:
        _buf.append(_g)
        _rbuf.append(_g)
        _g["subs"] = [_g]


def _band(label, level, subs):
    rs = [by_dom[d] for s in subs for d in s["domains"] if d in by_dom]
    m = sum(r["mar"] for r in rs)
    e = sum(r["orig"] for r in rs)
    u = sum(r["sup"] for r in rs)
    o = sum(r["our"] for r in rs) + sum(fill_orig[s["cn"]] + fill_sup[s["cn"]] for s in subs)
    v = verd(m, o)
    A("| **%s** | **%s** | **%d** | **%d** | **%d** | **%d** | %s | %+.0f | %s |"
      % (level, label, m, e, u, o, "—" if not m else "%.0f" % v["want"],
         v["gap"], v["verdict"]))


for _g in _gs:
    if _g["kind"] == "block":
        _band("%s、%s" % (_g["no"], _g["cn"]), "块", _g["subs"])
    elif _g["kind"] == "branch":
        _band(_g["cn"], "分支", _g["subs"])
    else:
        n = len(_g["domains"])
        _band(_g["cn"] + ("（%d 个域）" % n if n else ""), "子分支", [_g])
        for d in _g["domains"]:
            if d in by_dom:
                r = by_dom[d]
                A("| 域 | %s | %d | %d | %d | %d | %s | %+.0f | %s |"
                  % (dn(d), r["mar"], r["orig"], r["sup"], r["our"],
                     "—" if not r["mar"] else "%.0f" % r["want"],
                     r["gap"], r["verdict"]))
A("")
A("没有出生的分支不出行：一、数学基础与逻辑的 数理逻辑 / 集合论 / 范畴论，二、纯数学下的"
  " 分析学（微积分、实分析与复分析、微分方程、泛函分析、调和分析）与 离散数学（组合数学、"
  "图论），代数学下的 线性代数 / 抽象代数，几何学下的 微分几何 / 代数几何 / 拓扑学，"
  "三、应用与交叉的 运筹学与最优化 / 计算数学 / 博弈论 / 信息论与密码学 / 金融数学，"
  "共 20 个结构位——K-12 教材与 Marble 数学两侧都空（Marble 数学只到 15 岁，"
  "`data/marble_hs/` 的高中与预科扩展里没有数学）。它们在 <code>marble.html</code> 里压成"
  "一行小字，证明这棵树是完整的，而不是「只画有数的部分」。")
A("")
A("按缺口排序（只看两边都有的）：")
A("")
both = [r for r in rows if r["mar"] and r["our"]]
for r in sorted(both, key=lambda r: -r["gap"]):
    if abs(r["gap"]) < 3:
        continue
    tag = "我们缺" if r["gap"] > 0 else "我们细"
    A("- **%s %+.0f**（%d vs %d，%s）"
      % (dn(r["domain"]), r["gap"], r["mar"], r["our"], tag))
A("")
A("## 2. 三类清单")
A("")
A("### 2.1 只有它有")
A("")
only_them = [r for r in rows if r["our"] == 0]
if not only_them:
    A("（无——12 个 domain 在本项目都有对应主题）")
for r in only_them:
    A("- **%s** %d 条。例：%s" % (dn(r["domain"]), r["mar"], "、".join(top3(r["domain"]))))
A("")
A("Counting & Cardinality 判成「只有它有」是口径造成的：我们的数数、比多少写在"
  "「数的认识」的单元目标里（一年级上 20 以内、一年级下 100 以内），没有单列成一个主题；"
  "Marble 把「数到 100」「两组比多少」拆成了 12 条独立想法。")
A("")
A("### 2.2 只有我有")
A("")
only_our = [r for r in rows if r["mar"] == 0]
if not only_our and not fill_orig:
    A("（无。但「只有我有」在领域层看不出来——教材特有的东西散在主题里，见 2.3 的反向项）")
elif not only_our:
    A("域行里没有「只有我有」的一行（每个 Marble 域我们都有对应主题）；"
      "真正的单边项在两枝补位子分支上——")
    A("")
for r in only_our:
    A("- **%s** %d 条" % (dn(r["domain"]), r["our"]))
for _s, _n in sorted(fill_orig.items(), key=lambda kv: -kv[1]):
    A("- **%s** %d 条（补位子分支：它那侧没有对口域，报名列在%s里）"
      % (_s, _n + fill_sup.get(_s, 0),
         "、".join(dn(_T2D[t]) for t in rehomed if rehomed[t] == _s)))
A("")
A("### 2.3 两边都有，但相对整体粒度偏离 ≥ 25%")
A("")
A("「倍数」是原始条数比；「偏离」是扣掉整体粒度差（%.2f 倍）之后还剩多少。" % RATE)
A("")
A("| domain | 它 / 我 | 倍数 | 偏离 | 它那一侧最核心的三条 | 我这一侧的主题 |")
A("|---|---:|---:|---:|---|---|")
for r in sorted(both, key=lambda r: -abs(r["dev"])):
    if abs(r["dev"]) < 0.25:
        continue
    ts, books = our_books(r["domain"])
    A("| %s | %d / %d | %.1f× | %+.0f%% | %s | %s（%d 册） |"
      % (dn(r["domain"]), r["mar"], r["our"], r["ratio"], r["dev"] * 100,
         "；".join(top3(r["domain"])), "、".join(ts), len(books)))
A("")
A("## 3. 补录层：活动页里的知识点，与被它挡住的测量")
A("")
A("教材把下面这几样编成了**活动单元**（整块活动页、无编号例题），抽取时整个单元记成一条"
  " activity，于是里面的知识点一条都没进概念图。补录层按单元原页把它们补回来，"
  "**粒度与 `concepts.json` 一致：一个板块一条**，不按 Marble 的 micro-topic 拆细。"
  "原页页码已逐条核对过，写进每条的 `source`。")
A("")
A("| 内容 | 教材里的位置 | 落进 | 补录 | 为什么当初是 0 |")
A("|---|---|---|---:|---|")
for b in cfg["blind_spots"]:
    A("| %s | %s | %s | %d | %s |"
      % (b["what"], "、".join(b["units"]), b["domain"], b["supplemented"], b["why"]))
A("")
A("补录后这一块的账（测量是全部补录的去处）：")
A("")
_m = [r for r in rows if r["domain"] == "Measurement"][0]
_RATE_BEFORE = len(mpri) / float(N_OUR_ORIG)
_gap_before = _m["mar"] - _m["orig"] * _RATE_BEFORE
A("- 测量：进图 %d + 补录 %d = **%d 条**；按 %.2f 折算 %d 条，对 Marble 的 %d 条，"
  "缺口 **%+.0f**。补录前是 **%+.0f**（口径 %.2f、%d 条）。同一个领域、同一批 Marble 条目，"
  "差别全在「活动页里的知识点算不算数」。**从「缺」翻成「更细」。**"
  % (_m["orig"], _m["sup"], _m["our"], RATE, _m["want"], _m["mar"], _m["gap"],
     _gap_before, _RATE_BEFORE, _m["orig"]))
A("")
A("补录了什么（按单元）：")
A("")
for uid, items in sup_by_unit("Measurement").items():
    A("- **%s**（%s，%d 条）：" % (items[0]["unit_name"], uid, len(items)))
    for c in items:
        A("  - %s　`p%s`" % (c["name"], c["printed_page"]))
A("")
if cfg.get("not_supplemented"):
    A("这次没补的：")
    A("")
    for b in cfg["not_supplemented"]:
        A("- %s（%s）——%s" % (b["what"], "、".join(b["units"]), b["why"]))
    A("")
A("**结论**：测量那一行补录前写「缺 9」，补录后写「更细 %d」。同一个领域、同一份数据，"
  "差别全在「活动页里的知识点算不算数」。**第一层到这里定稿：测量不再是待办项。**"
  % round(-_m["gap"]))
A("")
A("## 4. 口径敏感项：四处会翻结论的选择")
A("")
_fr = [r for r in rows if r["domain"] == "Fractions"][0]
A("1. **小数归 Fractions**（本表最大的一个选择）。Marble 把小数并进分数家族"
  "（decimal 命中 Fractions 14 条）。本表按它的切法算，Fractions 是 %d vs %d（它 / 我），"
  "判「%s」。**若按教材口径让小数独立成一线，Fractions 立刻变成 %d vs 19，"
  "判「它细得多」——同一个领域，结论 180 度反转。**"
  % (_fr["mar"], _fr["our"], _fr["verdict"], _fr["mar"]))
A("2. **运算与数量关系归 Mathematical Thinking（数学思维）**。教材这一列讲的是运算规则，"
  "Marble 把 order of operations、结合律交换律放进数学思维。"
  "若判它不属于这个 domain，数学思维会变成 48 vs 0——「只有它有」。")
A("3. **活动页补不补**。见第 3 节。补录前测量「缺 9」，补录后「更细 %d」，"
  "同时整体换算率从 %.2f 降到 %.2f（分母多了 %d 条），其余各行也跟着小幅移动。"
  % (round(-_m["gap"]), len(mpri) / float(N_OUR_ORIG), RATE, N_OUR_SUP))
A("4. **补录的粒度**。本表按「一个板块一条」（22 条）。若按 Marble 的 micro-topic 拆，"
  "时间一块就能拆出二三十条，测量会一路「更细」到失真；"
  "反过来若只补到单元级（4 条），测量仍会显示「缺」。**22 条是照着课时目标定的。**")
A("")
A("## 5. 结构差异（数字之外，两条）")
A("")
A("- **Marble 是图，我们是线**。它 %d 条数学条目之间有 %s 条前置边（hard/soft + 一句理由），"
  "同一个概念可以跨年龄反复出现；本项目一条概念绑一册教材的一条目标，没有前置边，"
  "先后关系只能从册次读。" % (len(mall), "{:,}".format(
      sum(1 for e in json.load(open(os.path.join(
          os.path.dirname(MARBLE), "dependencies.json"), encoding="utf-8"))
          ["dependencies"] if e["topicId"] in {x["id"] for x in mall}))))
A("- **它按「可教的一个想法」命名，我们按教材原句命名**。它的 `What Is a Half?`、"
  "`A Ten Is Ten Ones` 是一条能被单独教、单独测的想法；我们的"
  "「在教材开篇的数学游戏里做数数、观察、比较」是单元目标的切句。"
  "这也是两边条数差 2.4 倍的主因之一。")
A("")
A("## 6. 下一步（第二层）")
A("")
A("1. ~~把活动页补成概念~~（已完成，22 条，见第 3 节）。剩「寻找宝藏」的路线描述没补，"
  "它属几何，不影响测量。")
A("2. 对齐年龄轴：Marble 的 ageRange 换成中国册次（6–7 岁 = 一年级上），"
  "做「同一册次两边各有多少条」的对照，看教得早还是晚。"
  "（D-227 做了第一步，D-232 收回成一块：小学 + 初中合成「人教 18 册 × Marble 数学全量」，"
  "见 <code>marble.html</code> 第 ① 块与 <code>scripts/marble_scopes.py</code>。）")
A("3. 只对第 1 节缺口最大的三个 domain（数学思维、数据与统计、代数）"
  "做逐条抽样比对，20–30 对，标定换算率。")
A("")

# build_marble_html.py 会 import 本模块拿 rows，那次不该重写 md
if __name__ == "__main__":
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("写出 %s（%d 行）" % (OUT, len(L)))
    print("Marble 小学段 %d | 本项目 %d（进图 %d + 补录 %d）| 换算率 %.2f"
          % (len(mpri), N_OUR_ORIG + N_OUR_SUP, N_OUR_ORIG, N_OUR_SUP, RATE))
    for r in rows:
        print("  %-38s %3d / %3d  折算 %5.0f  缺口 %+5.0f  %s"
              % (r["domain"], r["mar"], r["our"], r["want"], r["gap"], r["verdict"]))
