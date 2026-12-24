# -*- coding: utf-8 -*-
"""结构边（教材序）：给每个知识点接上「上一课 → 这一课 → 下一课」。

为什么不拿先修图顶替：
  D-136 结论 4 已经写死「先会 ≠ 先教」。unlock_edges.json 的 504 条是语义先修（hard/soft），
  只落在 200 个数学点上——语文英语 0 条、另有 225 个数学点一条边都没有，还有 191 条摊开边
  是 1:N 重复。结构边只表达教材编排顺序，作用是让每个点都有上下游、图不断裂，
  但**不进解锁判定**：它不能当 hard 前置用，否则每节课都会挂一串假前置。

三种边（kind）：
  seq    同一册内相邻两点：按 单元序 → 印刷页 → 原文件序 排
  book   册与册衔接：本册最后一点 → 下一册第一点（册序 = 年级 → 上/下/全 → 是否湘教补充）
  theme  跨册主题链接力：chains.json 的 23 条线，前单元最后一点 → 后单元第一点
         （同册内的主题接力会和 seq 重合，只把主题名记进 themes 字段，不另存一条边）

产物：
  data/derived/struct_edges.json   页面读
  docs/struct-edges.md             数字由本脚本算出，不手写（D-136 文档过期就是这么来的）

跑法：python scripts/build_struct_edges.py
"""
import collections
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CON = os.path.join(ROOT, "data", "derived", "concepts.json")
SUP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
CHN = os.path.join(ROOT, "data", "derived", "chains.json")
UNL = os.path.join(ROOT, "data", "derived", "unlock_edges.json")
SUBJ = os.path.join(ROOT, "data", "subjects.json")
OUT = os.path.join(ROOT, "data", "derived", "struct_edges.json")
DOC = os.path.join(ROOT, "docs", "struct-edges.md")

SEM = {"a": 0, "b": 1, "c": 2}   # c = 九年级全一册
BK = re.compile(r"^(?P<s>[a-z]+)-g(?P<g>\d)(?P<h>[abc])(?P<hn>-hn)?$")


def clip(s, n=20):
    s = (s or "").strip().rstrip("。！？；，、")
    return s if len(s) <= n else s[:n] + "…"


def page_of(c):
    p = c.get("printed_page")
    return ("p%s" % p) if p is not None else "未印页"


# ---- 读点 ----
pts = []
for p in (CON, SUP):
    pts += json.load(open(p, encoding="utf-8"))["concepts"]
book_cn = json.load(open(SUBJ, encoding="utf-8"))["book_names"]

byid = {}
for i, c in enumerate(pts):
    m = BK.match(c.get("book_id") or "")
    if not m:
        continue
    g, h = int(m.group("g")), m.group("h")
    bk = (g, SEM[h], 1 if m.group("hn") else 0)
    c["_bk"] = bk
    c["_ord"] = (c.get("unit_index") or 99,
                 c["printed_page"] if c.get("printed_page") is not None else 9999,
                 i)
    byid[c["id"]] = c

# 册序：同年级同学期里，湘教补充册排在主册之后（它不替代教材，只加内容）
books = collections.defaultdict(list)
for c in byid.values():
    books[(c["subject"], c["_bk"])].append(c)
for k in books:
    books[k].sort(key=lambda c: c["_ord"])

# ---- 三种边 ----
def key_of(c):
    return (c["subject"], c["_bk"]) + c["_ord"]


edges = {}

def add(a, b, kind, reason, theme=None):
    if a == b or a not in byid or b not in byid:
        return False
    old = edges.get((a, b))
    if old is not None:
        if theme and theme not in old.setdefault("themes", []):
            old["themes"].append(theme)
        return False
    e = {"a": a, "b": b, "kind": kind, "reason": reason}
    if theme:
        e["themes"] = [theme]
    edges[(a, b)] = e
    return True


n_seq = n_book = 0
for (subj, bk), cs in sorted(books.items()):
    for x, y in zip(cs, cs[1:]):
        n_seq += add(x["id"], y["id"], "seq",
                     "教材把《%s》排在《%s》之后（%s 第%s单元，%s）"
                     % (clip(y["name"]), clip(x["name"]),
                        book_cn.get(y["book_id"], y["book_id"]),
                        y.get("unit_index"), page_of(y)))

for subj in sorted({c["subject"] for c in byid.values()}):
    seq_b = sorted([bk for (s, bk) in books if s == subj])
    for b1, b2 in zip(seq_b, seq_b[1:]):
        a = books[(subj, b1)][-1]
        b = books[(subj, b2)][0]
        n_book += add(a["id"], b["id"], "book",
                      "《%s》是%s的最后一点，《%s》是%s的第一点"
                      % (clip(a["name"]), book_cn.get(a["book_id"], a["book_id"]),
                         clip(b["name"]), book_cn.get(b["book_id"], b["book_id"])))

unit_pts = collections.defaultdict(list)
for c in byid.values():
    if c.get("unit_id"):
        unit_pts[c["unit_id"]].append(c)
for k in unit_pts:
    unit_pts[k].sort(key=lambda c: c["_ord"])

n_theme_new = n_theme_merged = n_theme_skip = 0
for th in json.load(open(CHN, encoding="utf-8"))["themes"]:
    items = [it for it in th["items"] if unit_pts.get(it["u"])]
    for it1, it2 in zip(items, items[1:]):
        a = unit_pts[it1["u"]][-1]
        b = unit_pts[it2["u"]][0]
        # 湘教补充册与人教主册同学期并存，chains 按单元号混排时前后会互相插队：
        # 教材序是我们唯一的口径（D-136 结论 4），链序与它相反就不连，不反向硬掰。
        if key_of(a) >= key_of(b):
            n_theme_skip += 1
            continue
        r = "主题链「%s」：%s（%s）→ %s（%s）" % (
            th["name"], it1["n"], it1["b"], it2["n"], it2["b"])
        if add(a["id"], b["id"], "theme", r, theme=th["name"]):
            n_theme_new += 1
        else:
            n_theme_merged += 1

# ---- 硬校验：方向单调、无环、不跨科 ----
bad_dir = [e for (a, b), e in edges.items() if key_of(byid[a]) >= key_of(byid[b])]
cross = [e for (a, b), e in edges.items() if byid[a]["subject"] != byid[b]["subject"]]
if bad_dir or cross:
    print("方向/科目校验失败：倒序 %d、跨科 %d" % (len(bad_dir), len(cross)))
    for e in (bad_dir + cross)[:5]:
        print("  ", e["a"], "→", e["b"])
    sys.exit(1)

succ = collections.defaultdict(set)
for (a, b) in edges:
    succ[a].add(b)
indeg = {v: 0 for v in byid}
for a, bs in succ.items():
    for b in bs:
        indeg[b] += 1
q = [v for v, d in indeg.items() if d == 0]
seen = []
while q:
    v = q.pop()
    seen.append(v)
    for b in succ.get(v, ()):
        indeg[b] -= 1
        if indeg[b] == 0:
            q.append(b)
if len(seen) != len(byid):
    print("有环：拓扑只走完 %d/%d 个点" % (len(seen), len(byid)))
    sys.exit(1)

# ---- 闭包（页面要「直接 / 全量」两个数，口径与 unlock_edges 一致）----
pred = collections.defaultdict(set)
for a, bs in succ.items():
    for b in bs:
        pred[b].add(a)


def closure(v, g):
    seen, stack = set(), list(g.get(v, ()))
    while stack:
        u = stack.pop()
        if u in seen:
            continue
        seen.add(u)
        stack.extend(g.get(u, ()))
    return seen


cover = collections.defaultdict(set)
for (a, b) in edges:
    cover[a].add(a); cover[b].add(b)
isolated = [c["id"] for c in byid.values() if c["id"] not in cover]

nodes = {}
for v in byid:
    nodes[v] = {"pre": len(pred.get(v, ())), "post": len(succ.get(v, ())),
                "preAll": len(closure(v, pred)), "postAll": len(closure(v, succ)),
                "kind": byid[v].get("type"), "book": byid[v].get("book_id")}

# ---- 与现有语义边对照（结构边是「先教」，语义边是「先会」）----
unl = json.load(open(UNL, encoding="utf-8"))["edges"]
same = rev = far = 0
rev_list = []
for e in unl:
    a, b = e["a"], e["b"]
    if (a, b) in edges:
        same += 1
    elif (b, a) in edges:
        rev += 1
        rev_list.append((a, b, book_cn.get(byid[b]["book_id"], ""), byid[b].get("printed_page")))
    else:
        far += 1   # 两端不同册且不相邻，结构链上看不见，属正常

kinds = collections.Counter(e["kind"] for e in edges.values())
subj_pts = collections.Counter(c["subject"] for c in byid.values())
subj_cov = collections.Counter(byid[i]["subject"] for i in cover)
subj_iso = collections.Counter(c["subject"] for c in byid.values() if c["id"] not in cover)

with_theme = sum(1 for e in edges.values() if e.get("themes"))

payload = {
    "version": 1,
    "note": ("结构边=教材编排序（先教），与 unlock_edges.json 的语义先修（先会）分开存，"
             "不进解锁判定（D-136 结论 4）。a=教材序在前，b=在后。"
             "kind: seq=同册相邻 / book=册间衔接 / theme=跨册主题接力。"),
    "stats": {
        "points": len(byid), "edges": len(edges),
        "byKind": dict(kinds), "bySubject": dict(subj_pts),
        "covered": len(cover), "isolated": len(isolated),
        "withTheme": with_theme,
        "themeNew": n_theme_new, "themeMergedIntoSeq": n_theme_merged,
        "themeSkipped": n_theme_skip,
        "vsSemantic": {"same": same, "reverse": rev, "notNeighbour": far},
    },
    "edges": [edges[k] for k in sorted(edges)],
    "nodes": nodes,
}
json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=None)

# ---- 文档：数字现算，避免手写过期 ----
def chain_ex(subj, n=6):
    sk = sorted([bk for (s, bk) in books if s == subj])
    cs = books[(subj, sk[0])][:n]
    return " → ".join("%s（%s）" % (clip(c["name"], 14), page_of(c)) for c in cs)


rows = []
for s in sorted(subj_pts):
    rows.append("| %s | %d | %d | %d | %.0f%% | %d |"
                % (s, subj_pts[s], subj_cov.get(s, 0),
                   subj_pts[s] - subj_cov.get(s, 0),
                   100 * subj_cov.get(s, 0) / max(1, subj_pts[s]),
                   subj_iso.get(s, 0)))

theme_rows = []
for th in json.load(open(CHN, encoding="utf-8"))["themes"]:
    theme_rows.append("| %s | %d | %s |" % (th["name"], th["n"], " → ".join(
        it["b"] for it in th["items"][:6]) + ("…" if th["n"] > 6 else "")))

lines = [
    "# 结构边：把教材的「上一课 → 这一课 → 下一课」接起来",
    "",
    "> 数据：`data/derived/struct_edges.json`　脚本：`scripts/build_struct_edges.py`　本文件由脚本生成，数字不要手改",
    "> 语义先修在另一张表：`data/derived/unlock_edges.json`（504 条，只覆盖 200 个数学点）",
    "",
    "## 一、它是什么，不是什么",
    "",
    "**是**：教材编排顺序。`seq` 同册相邻、`book` 册间衔接、`theme` 跨册主题接力，"
    "让 %d 个点每个都有上下游，图不再断裂。" % len(byid),
    "",
    "**不是**：先修。D-136 结论 4 已经写明「先会 ≠ 先教」——结构边描述的是教材把谁排在谁前面，"
    "不是学习者必须先掌握谁。所以：",
    "",
    "- 结构边 **不进解锁判定**（关闭条件只认 `unlock_edges.json` 的 hard 前置）",
    "- 结构边的 `kind` 只能是 `seq / book / theme`，永远不写 `hard / soft`",
    "- 一条边只存一处：同册内的主题接力与 `seq` 重合时，只把主题名记进 `themes` 字段（本次合并 %d 条）"
    % n_theme_merged,
    "",
    "## 二、本次结果",
    "",
    "| 指标 | 数 |",
    "|---|---:|",
    "| 点（concepts + 补录） | %d |" % len(byid),
    "| 边 | **%d**（seq %d / book %d / theme %d） |"
    % (len(edges), kinds.get("seq", 0), kinds.get("book", 0), kinds.get("theme", 0)),
    "| 有边的点 | %d（%.0f%%） |" % (len(cover), 100 * len(cover) / len(byid)),
    "| 孤点 | %d |" % len(isolated),
    "| 带主题标记的边 | %d |" % with_theme,
    "",
    "| 科目 | 点 | 有边 | 孤点 | 覆盖率 | 无边的点 |",
    "|---|---:|---:|---:|---:|---:|",
] + rows + [
    "",
    "## 三、口径",
    "",
    "- 点序：册序（年级 → 上/下/全 → 是否湘教补充）→ 单元序 → 印刷页 → 原文件序。"
    "没印页的 %d 个点排在单元末。" % sum(1 for c in byid.values() if c.get("printed_page") is None),
    "- 册间衔接每科只连一条：本册最后一点 → 下一册第一点，不跨科目、不跳册。",
    "- 主题链来自 `chains.json` 的 23 条线（%d 个单元条目）；链上某单元没有点时跳过该段；"
    "湘教补充册混排导致链序与教材序相反时，不连（本次跳过 %d 条）。"
    % (sum(len(t["items"]) for t in json.load(open(CHN, encoding="utf-8"))["themes"]), n_theme_skip),
    "- 构建时硬校验三条：方向必须单调（教材序在前）、不许跨科目、整图无环（拓扑走完 %d/%d）。"
    % (len(seen), len(byid)),
    "",
    "## 四、和现有 504 条语义边对照",
    "",
    "| 关系 | 条 | 含义 |",
    "|---|---:|---|",
    "| 同向 | %d | 语义说「要先会 A」，教材也把 A 排在前面——两条看法一致 |" % same,
    "| 反向 | %d | 语义说要先会 A，但教材把 A 排在 **后面**：教材倒挂清单，该降 soft 或人审 |" % rev,
    "| 不同册不相邻 | %d | 结构链上一跳看不到，属正常（跨册的远距离依赖） |" % far,
    "",
]

if rev_list:
    lines += ["反向的逐条（前 8 条）：", ""]
    for a, b, bk, pageno in rev_list[:8]:
        lines.append("- 《%s》 ← 语义上是《%s》的先修，但教材把后者排在 %s %s"
                     % (clip(byid[a]["name"], 16), clip(byid[b]["name"], 16), bk,
                        ("p%s" % pageno) if pageno is not None else "未印页"))
    lines.append("")

lines += [
    "## 五、示例",
    "",
    "- 数学一上开头：%s" % chain_ex("math"),
    "- 英语三上开头：%s" % chain_ex("en"),
    "- 语文三上开头：%s" % chain_ex("chn"),
    "",
    "## 六、还没接线",
    "",
    "1. 页面（`map3d-pair.html` / 册页左栏）还没读这张表——接线时结构边要单独一种线型"
    "（细、灰、带方向），且**不参与**「先会这些 / 能解锁这些」的计算。",
    "2. 结构边不进 `unlock_edges.json`，两张表各存各的；要看「同一对点在两张表里的说法」用本文件第四节。",
    "3. 物理 / 化学 / 历史 / 生物还没有点进 `concepts.json`，这张表里没有它们；"
    "那四科要先走一次「拆点 + 进统一 id 空间」。",
    "",
]
open(DOC, "w", encoding="utf-8").write("\n".join(lines))

print("点 %d  边 %d（seq %d / book %d / theme %d）  有边 %d  孤点 %d"
      % (len(byid), len(edges), kinds.get("seq", 0), kinds.get("book", 0),
         kinds.get("theme", 0), len(cover), len(isolated)))
print("语义边对照：同向 %d  反向 %d  不同册 %d" % (same, rev, far))
print("产物：data/derived/struct_edges.json + docs/struct-edges.md")

