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
data = json.load(open(CONCEPTS, encoding="utf-8"))
main = [c for c in data["concepts"]
        if c["subject"] == "math"
        and c["type"] in ("concept", "skill")
        and UNIT_THEME[c["unit_id"]] != "综合实践"]
by_theme = collections.Counter(UNIT_THEME[c["unit_id"]] for c in main)

# ---- 映射并计数 ----
missing = sorted(set(by_theme) - set(themes))
if missing:
    raise SystemExit("有主题没在 marble_map.json 里挂 domain：%s" % missing)
our = collections.Counter()
for t, n in by_theme.items():
    our[themes[t]["domain"]] += n
mar = collections.Counter(x["domain"] for x in mpri)

RATE = len(mpri) / float(len(main))          # 整体粒度换算率
rows = []
for d in sorted(set(list(mar) + list(our)), key=lambda k: -mar.get(k, 0)):
    m, o = mar.get(d, 0), our.get(d, 0)
    want = o * RATE                            # 按整体粒度折算「该有多少条」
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
    gap = (m - o * RATE) if (o and m) else (m or -o)
    rows.append({"domain": d, "mar": m, "our": o, "want": want,
                 "gap": gap, "dev": dev,
                 "ratio": (m / o if o else None), "verdict": verdict})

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

L = []
A = L.append

A("# Marble 数学 taxonomy × 本项目小学数学：第一层对照")
A("")
A("> 数据：Marble `os-taxonomy` v1 的 `data/topics.json`（数学 514 条）+ 本项目 "
  "`data/derived/concepts.json`。")
A("> 生成脚本 `scripts/build_marble_compare.py`，映射表 `data/derived/marble_map.json`。"
  "改映射不用改脚本。")
A("")
A("## 结论（一句话）")
A("")
A("扣掉整体粒度差（它比我细 2.36 倍）之后：**几何、分数、乘除这三块教材切得比 Marble 更细；"
  "数学思维、统计、代数、概率这四块明显更粗；测量看着粗，主要是时间、钱、质量被编成了活动页、"
  "没进图**。")
A("")
A("## 0. 先看口径，否则表会读错")
A("")
A("| | 条数 | 说明 |")
A("|---|---:|---|")
A("| Marble 数学（全部） | %d | 12 个 domain，年龄 3–15 岁 |" % len(mall))
A("| Marble 数学（小学段） | %d | ageRange 整段落在 5–13 岁，与本项目 6–12 岁对齐 |" % len(mpri))
A("| 本项目小学数学 | %d | 进图的 concept + skill；activity / review 不入 |" % len(main))
A("| 整体粒度换算率 | **%.2f** | Marble 一条 ≈ 本项目 %.2f 条 |" % (RATE, 1 / RATE))
A("")
A("三条口径选择（改任何一条，下面的结论会翻，见第 4 节）：")
A("① 每个教材主题只挂一个 Marble domain，挂法按 **Marble 的切法**（小数并进 Fractions、"
  "运算律进 Mathematical Thinking），不按教材的切法；")
A("② Marble 侧取 5–13 岁整段落入的条目，前后各放宽 1 岁，因为它的 ageRange 是近似区间；")
A("③ 我方只算进图的 %d 条，「综合实践」里的 2 条与 activity / review 不入。" % len(main))
A("")
A("## 1. 领域密度矩阵")
A("")
A("「折算」= 我方条数 × %.2f，即**如果按 Marble 的粒度切，这个领域该有多少条**。"
  "缺口为正 = 它在这里比我们细（我们缺），为负 = 我们比它细。" % RATE)
A("")
A("| Marble domain | Marble（小学段） | 本项目 | 折算 | 缺口 | 判定 |")
A("|---|---:|---:|---:|---:|---|")
for r in rows:
    A("| %s | %d | %d | %.0f | %+.0f | %s |"
      % (r["domain"], r["mar"], r["our"], r["want"], r["gap"], r["verdict"]))
A("")
A("按缺口排序（只看两边都有的）：")
A("")
both = [r for r in rows if r["mar"] and r["our"]]
for r in sorted(both, key=lambda r: -r["gap"]):
    if abs(r["gap"]) < 3:
        continue
    tag = "我们缺" if r["gap"] > 0 else "我们细"
    A("- **%s %+.0f**（%d vs %d，%s）"
      % (r["domain"], r["gap"], r["mar"], r["our"], tag))
A("")
A("## 2. 三类清单")
A("")
A("### 2.1 只有它有")
A("")
only_them = [r for r in rows if r["our"] == 0]
if not only_them:
    A("（无——12 个 domain 在本项目都有对应主题）")
for r in only_them:
    A("- **%s** %d 条。例：%s" % (r["domain"], r["mar"], "、".join(top3(r["domain"]))))
A("")
A("Counting & Cardinality 判成「只有它有」是口径造成的：我们的数数、比多少写在"
  "「数的认识」的单元目标里（1上 20 以内、1下 100 以内），没有单列成一个主题；"
  "Marble 把「数到 100」「两组比多少」拆成了 12 条独立想法。")
A("")
A("### 2.2 只有我有")
A("")
only_our = [r for r in rows if r["mar"] == 0]
if not only_our:
    A("（无。但「只有我有」在领域层看不出来——教材特有的东西散在主题里，见 2.3 的反向项）")
for r in only_our:
    A("- **%s** %d 条" % (r["domain"], r["our"]))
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
      % (r["domain"], r["mar"], r["our"], r["ratio"], r["dev"] * 100,
         "；".join(top3(r["domain"])), "、".join(ts), len(books)))
A("")
A("## 3. 活动页盲区（这张表最容易读错的地方）")
A("")
A("教材把下面这几样编成了**活动单元**，抽取时按 activity 处理，没进概念图——"
  "所以它们在本项目这一列是 0 条，在 Marble 那边是几十条：")
A("")
A("| 内容 | 教材里的位置 | Marble 落在 | 为什么是 0 |")
A("|---|---|---|---|")
for b in cfg["blind_spots"]:
    d = "Measurement" if "时间" in b["what"] or "质量" in b["what"] or "人民币" in b["what"] else "Geometry"
    A("| %s | %s | %s | %s |"
      % (b["what"], "、".join(b["evidence"]), d, b["why"]))
A("")
A("**结论**：Measurement 那个 +%.0f 的缺口里，有相当一部分是这道口径挡出来的，"
  "不是教材没教。时间、钱、质量若补成概念，这个缺口会从正翻负。"
  % [r for r in rows if r["domain"] == "Measurement"][0]["gap"])
A("")
A("## 4. 口径敏感项：三处会翻结论的选择")
A("")
_fr = [r for r in rows if r["domain"] == "Fractions"][0]
A("1. **小数归 Fractions**（本表最大的一个选择）。Marble 把小数并进分数家族"
  "（decimal 命中 Fractions 14 条）。本表按它的切法算，Fractions 是 34 vs %d，"
  "判「我细得多」。**若按教材口径让小数独立成一线，Fractions 立刻变成 19 vs %d，"
  "判「它细得多」——同一个领域，结论 180 度反转。**"
  % (_fr["mar"], _fr["mar"]))
A("2. **运算与数量关系归 Mathematical Thinking**。教材这一列讲的是运算规则，"
  "Marble 把 order of operations、结合律交换律放进 Mathematical Thinking。"
  "若判它不属于这个 domain，Mathematical Thinking 会变成 48 vs 0——「只有它有」。")
A("3. **活动页不计入**。见第 3 节。时间、钱、质量三样进来后，Measurement 与 "
  "Data & Statistics 的缺口会被吃掉大半。")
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
A("1. 把第 3 节那 4 处活动页补成概念（时间、钱、质量、路线），重跑本脚本——"
  "看 Measurement 的缺口还剩多少。**这一步做完，第一层的结论才算定稿。**")
A("2. 对齐年龄轴：Marble 的 ageRange 换成中国册次（6–7 岁 = 1上），"
  "做「同一册次两边各有多少条」的对照，看教得早还是晚。")
A("3. 只对第 1 节缺口最大的三个 domain（Mathematical Thinking、Data & Statistics、Algebra）"
  "做逐条抽样比对，20–30 对，标定换算率。")
A("")

# build_marble_html.py 会 import 本模块拿 rows，那次不该重写 md
if __name__ == "__main__":
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("写出 %s（%d 行）" % (OUT, len(L)))
    print("Marble 小学段 %d | 本项目 %d | 换算率 %.2f" % (len(mpri), len(main), RATE))
    for r in rows:
        print("  %-38s %3d / %3d  折算 %5.0f  缺口 %+5.0f  %s"
              % (r["domain"], r["mar"], r["our"], r["want"], r["gap"], r["verdict"]))
