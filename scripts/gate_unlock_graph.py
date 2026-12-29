# -*- coding: utf-8 -*-
"""先修图确定性闸门：只跑算得准的规则，需要人判的单列清单。

输入  data/derived/unlock_edges.json      现有 504 条（Marble 迁来）
      data/derived/struct_edges.json      结构边（教材序，只用来判倒挂与"缺前置"）
输出  data/derived/unlock_edges_clean.json 应用了自动规则后的图（上游一字不改，可撤）
      docs/unlock-graph-audit.md          报告，数字由脚本现算

规则分三档：
  A1 环路        硬失败：有环直接退出 1，这张图不能当地图用
  A2 跨册倒挂    先修册次晚于目标 → 错误，自动剔（clean 图不含）  A3 册内倒挂    同册内先修排在后面 → 不剔，只标 review:"reverse"（教材编书取舍 / 语义边判错，要人看）
  A4 传递约简    带强度：替代路径上每条边都不弱于本条才剔，hard 不会被 soft 路径削掉
  A5 疑似漏连    concept/skill 零前置、册内前面还有 ≥3 个点 → 交 L2 生成那一轮
  A6 过载        出入度 top，只作信息，不当门槛
  A7 reason 缺失 迁移边全无 reason，clean 图照实写，等 L2 补
  A8 双向边     同两点两向都有边=2-环：人判层(l2)优先，剔反向 marble 边；同源冲突硬停

跑法：python scripts/gate_unlock_graph.py
"""
import collections
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

UNL = os.path.join(ROOT, "data", "derived", "unlock_edges.json")
STR = os.path.join(ROOT, "data", "derived", "struct_edges.json")
CON = os.path.join(ROOT, "data", "derived", "concepts.json")
SUP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
# 化学点层（D-336）：80 条单元目标搬成点，只给化学的边提供 id→册/单元/页 的落点。
CHEM = os.path.join(ROOT, "data", "derived", "concepts_chem.json")
# 物理点层（D-337）：119 条章目标搬成点，只给物理的边提供 id→册/单元/页 的落点。
PHY = os.path.join(ROOT, "data", "derived", "concepts_phy.json")
SUBJ = os.path.join(ROOT, "data", "subjects.json")
OUT = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
DOC = os.path.join(ROOT, "docs", "unlock-graph-audit.md")

W = {"soft": 1, "hard": 2}
SEM = {"a": 0, "b": 1, "c": 2}

unl = json.load(open(UNL, encoding="utf-8"))
E0 = [dict(e) for e in unl["edges"]]
E = [dict(e) for e in E0]
strc = json.load(open(STR, encoding="utf-8"))["edges"]
book_cn = json.load(open(SUBJ, encoding="utf-8"))["book_names"]

meta = {}
for p in (CON, SUP, CHEM, PHY):
    if os.path.exists(p):
        for c in json.load(open(p, encoding="utf-8"))["concepts"]:
            meta[c["id"]] = c


def okey(c):
    """册次 + 单元 + 页：教材序的完整键（跨册比较只看前两段）。

    D-735：高中册（math-a-*）的 grade 字段可能缺省，排序键里按 10 年级（高一起）兜底，
    否则整条闸门会在排序上崩掉——闸门崩了，后面的页面全停在旧数上。
    """
    g = c.get("grade") or 10
    return ((g - 1) * 2 + SEM.get(c.get("semester"), 0),
            c.get("unit_index") or 99,
            c["printed_page"] if c.get("printed_page") is not None else 9999)


def name(i, n=22):
    s = (meta.get(i, {}).get("name") or i).strip().rstrip("。！？；，、")
    return s if len(s) <= n else s[:n] + "…"


def where(i):
    c = meta.get(i, {})
    p = c.get("printed_page")
    return "%s p%s" % (book_cn.get(c.get("book_id"), c.get("book_id") or "?"),
                       p if p is not None else "—")


# ---- 人工判定（可选）：data/derived/unlock_edge_review.json ----
# 判定文件是唯一来源：keep 留、drop 删、reverse 反向重建。缺文件就跑纯自动那套。
REV = os.path.join(ROOT, "data", "derived", "unlock_edge_review.json")
verdicts = {}
rev_stat = {"keep": 0, "drop": 0, "reverse": 0}
if os.path.exists(REV):
    for v in json.load(open(REV, encoding="utf-8"))["verdicts"]:
        verdicts[(v["a"], v["b"])] = v
        rev_stat[v["verdict"]] += 1

E_judged = []
seen_pair = {(e["a"], e["b"]) for e in E}
for e in E:
    v = verdicts.get((e["a"], e["b"]))
    if not v:
        E_judged.append(e)
        continue
    if v["verdict"] == "drop":
        continue
    if v["verdict"] == "reverse":
        na, nb = e["b"], e["a"]
        if (na, nb) in seen_pair:      # 反向边本来就存在，不重复建
            continue
        seen_pair.add((na, nb))
        E_judged.append({"a": na, "b": nb, "w": v.get("w") or e["w"],
                         "dup": e.get("dup", 1)})
        continue
    ke = dict(e)
    if v.get("w"):
        ke["w"] = v["w"]
    E_judged.append(ke)
E = E_judged

# ---- L2 语义补边（可选）：data/derived/l2_edges.json ----
# 这是人/模型新连的边，带 reason，跟迁移边一起排进同一张图，A1~A4 一视同仁。
L2P = os.path.join(ROOT, "data", "derived", "l2_edges.json")
l2_add = l2_dup = l2_hard = l2_total = 0
pre_l2_in = {e["b"] for e in E}
if os.path.exists(L2P):
    have = {(e["a"], e["b"]) for e in E}
    _l2 = json.load(open(L2P, encoding="utf-8"))["edges"]
    l2_total = len(_l2)
    for e in _l2:
        k = (e["a"], e["b"])
        if k in have:
            l2_dup += 1
            continue
        have.add(k)
        E.append({"a": e["a"], "b": e["b"], "w": e["w"], "dup": 1,
                  "src": e.get("src", "l2"), "reason": e["reason"]})
        l2_add += 1
        if e["w"] == "hard":
            l2_hard += 1

# ---- Marble 迁移边复核（D-311）：data/derived/marble_edge_review.json ----
# 229 条 src=marble 的边没有 reason，且语义跨度存疑（例：加减含义→平均分 hard）。
# 复核文件逐条给 keep / drop（可带 strength 改判 + 一句 reason）。没判的照旧留在图上、进 A7。
MRP = os.path.join(ROOT, "data", "derived", "marble_edge_review.json")
mr_keep = mr_drop = mr_retune = mr_open = 0
if os.path.exists(MRP):
    _mr = json.load(open(MRP, encoding="utf-8"))
    _mrv = {(v["a"], v["b"]): v for v in _mr.get("items") or []}
    E2 = []
    for e in E:
        v = _mrv.get((e["a"], e["b"]))
        if not v:
            E2.append(e)
            continue
        if v["verdict"] == "drop":
            mr_drop += 1
            continue
        ne = dict(e)
        if v.get("reason"):
            ne["reason"] = v["reason"]
        if v.get("strength") and v["strength"] != e["w"]:
            ne["w"] = v["strength"]
            mr_retune += 1
        ne["src"] = "marble+人判"
        E2.append(ne)
        mr_keep += 1
    E = E2

# 说明：stats 里的 marbleOpen 只数「src=marble 且没有 reason」的边——带 reason 的 marble 边
# 早在 unlock_edge_review / marble_edge_review 里人判过，标签留在 marble 不影响它已被复核的事实，
# 所以不在这里改写 src（改标签会把「谁判的」这条溯源抹掉）。


unknown = [e for e in E if e["a"] not in meta or e["b"] not in meta]
if unknown:
    print("A0 端点不存在：%d 条，停（id 写错 / 点不在 concepts 里）" % len(unknown))
    for e in unknown[:6]:
        print("   ", e["a"], "→", e["b"])
    sys.exit(1)

# ---- A8 双向边（同两点两边都有边，必然成 2-环）----
# 判据：一条是 marble 迁移边、另一条是人判层（l2 / marble-rev）时，保留人判那条；
# 两条同源（都 marble 或都 l2）说明数据/人判自相矛盾，硬停交人。
# 人判层优先的依据：l2 是按教材序逐册判出来的，marble 迁移边的方向在这些同学段点上常反。
dirs = {}
for e in E:
    dirs.setdefault((e["a"], e["b"]), []).append(e)
HUMAN = {"l2", "marble-rev"}
a8, a8_fail, drop_a8 = [], [], set()
for (a, b), es in dirs.items():
    if a >= b:
        continue
    other = dirs.get((b, a))
    if not other:
        continue
    ab, ba = es[0], other[0]
    if ab.get("src") in HUMAN and ba.get("src", "marble") == "marble":
        drop_a8.add((b, a))
        a8.append((ab, ba))
    elif ba.get("src") in HUMAN and ab.get("src", "marble") == "marble":
        drop_a8.add((a, b))
        a8.append((ba, ab))
    else:
        a8_fail.append((ab, ba))
if a8_fail:
    print("A8 双向边：同源冲突 %d 对，停" % len(a8_fail))
    for x, y in a8_fail[:6]:
        print("   ", x["a"], "↔", y["a"])
    sys.exit(1)
if drop_a8:
    E = [e for e in E if (e["a"], e["b"]) not in drop_a8]
print("A8 双向边：按人判方向保留 %d 对，剔掉反向迁移边 %d 条" % (len(a8), len(drop_a8)))

# ---- A1 环路 ----
succ = collections.defaultdict(dict)   # a -> {b: w}
for e in E:
    succ[e["a"]][e["b"]] = e["w"]
nodes_all = set(succ) | {b for bs in succ.values() for b in bs}
indeg = {v: 0 for v in nodes_all}
for a, bs in succ.items():
    for b in bs:
        indeg[b] += 1
q = [v for v, d in indeg.items() if d == 0]
seen = 0
ind = dict(indeg)
while q:
    v = q.pop()
    seen += 1
    for b in succ.get(v, ()):
        ind[b] -= 1
        if ind[b] == 0:
            q.append(b)
cycle = seen != len(nodes_all)
print("A1 环路：%s（拓扑走完 %d/%d）" % ("有环，停" if cycle else "无环",
                                    seen, len(nodes_all)))
if cycle:
    sys.exit(1)

# ---- 册内位次（倒挂分档与"缺前置"都用它）----
pos = {}
inbook = collections.defaultdict(list)
for i, c in meta.items():
    if c.get("book_id"):
        inbook[c["book_id"]].append(i)
for bid, ids in inbook.items():
    ids.sort(key=lambda i: okey(meta[i]))
    for p, i in enumerate(ids):
        pos[i] = p

# ---- A2 / A3 倒挂 ----
a2, a3, a3_unknown, a3_xbook = [], [], [], []
for e in E:
    a, b = e["a"], e["b"]
    if (a, b) in verdicts:      # 人判过的边不再进倒挂清单
        continue
    ca, cb = meta.get(a), meta.get(b)
    if not ca or not cb or ca.get("grade") is None:
        continue
    ka, kb = okey(ca), okey(cb)
    # 同一册次但不同册（人教册 vs 湘教补充册）：单元编号与印刷页各算各的，先后不可比。
    # 这种边不判倒挂，只计数（语义对错仍要人扫，见 D-295「跨册语义荒谬」）。
    if ca.get("book_id") != cb.get("book_id") and kb[0] == ka[0]:
        a3_xbook.append(e)
        continue
    # ka/kb 是先修/目标的教材序键：先修排在目标后面才是倒挂
    if kb[0] < ka[0]:
        a2.append(e)
    elif kb[0] == ka[0]:
        same_unit = ca.get("unit_index") == cb.get("unit_index")
        if same_unit and (ca.get("printed_page") is None or cb.get("printed_page") is None):
            a3_unknown.append(e)      # 同单元、有一端没有印刷页 → 先后判不出来，不冤判
        elif kb[1:] < ka[1:]:
            a3.append(e)
a2.sort(key=lambda e: (W[e["w"]], e["a"], e["b"]))
a3.sort(key=lambda e: (W[e["w"]], e["a"], e["b"]))
drop_a2 = {(e["a"], e["b"]) for e in a2}
rev_a3 = {(e["a"], e["b"]) for e in a3}


def gap(e):
    """倒挂在册内拉开多远（先修位次 − 目标位次，越倒越靠前）。"""
    return pos.get(e["a"], 0) - pos.get(e["b"], 0)


a3_near = [e for e in a3 if gap(e) <= 3]
a3_far = [e for e in a3 if gap(e) > 3]

# ---- A4 传递约简（带强度，剔完再回验；起点用剔掉 A2 之后的图）----
adj = collections.defaultdict(dict)
for e in E:
    if (e["a"], e["b"]) not in drop_a2:
        adj[e["a"]][e["b"]] = e["w"]


def has_path(u, v, minw, skip=None):
    """在 adj 里找 u→v 的路，路径上每条边强度都 ≥ minw。"""
    stack, seen_ = [u], {u}
    while stack:
        x = stack.pop()
        for y, w in adj.get(x, {}).items():
            if skip and (x, y) == skip:
                continue
            if W[w] < minw or y in seen_:
                continue
            if y == v:
                return True
            seen_.add(y)
            stack.append(y)
    return False


removed = []
for e in sorted(E, key=lambda e: (W[e["w"]], e["a"], e["b"])):
    a, b, w = e["a"], e["b"], e["w"]
    if b not in adj.get(a, {}):
        continue                      # 已被删（A2 之前不动 adj，这里只删约简候选）
    if has_path(a, b, W[w], skip=(a, b)):
        del adj[a][b]
        removed.append(e)

# 回验：删完之后每条被删边必须仍有一条不弱于自己的替代路径，否则加回来
restored = 0
changed = True
while changed:
    changed = False
    for e in list(removed):
        if not has_path(e["a"], e["b"], W[e["w"]]):
            adj.setdefault(e["a"], {})[e["b"]] = e["w"]
            removed.remove(e)
            restored += 1
            changed = True

# ---- clean 图 ----
reason_of = {}
for (a, b), v in verdicts.items():
    if v["verdict"] == "reverse":
        reason_of[(b, a)] = v["reason"]
    elif v["verdict"] == "keep":
        reason_of[(a, b)] = v["reason"]

drop_t = {(e["a"], e["b"]) for e in removed}
rev_pairs = {(b, a) for (a, b), v in verdicts.items() if v["verdict"] == "reverse"}
clean = []
for e in E:
    k = (e["a"], e["b"])
    if k in drop_a2 or k in drop_t:
        continue
    ce = {"a": e["a"], "b": e["b"], "w": e["w"], "dup": e.get("dup", 1),
          "src": e.get("src", "marble")}
    if e.get("reason"):
        ce["reason"] = e["reason"]
    if k in rev_pairs:
        ce["src"] = "marble-rev"     # 人判过方向、按教材序反过来的边
    if k in rev_a3:
        ce["review"] = "reverse"
    if k in reason_of:
        ce["reason"] = reason_of[k]
    clean.append(ce)
clean.sort(key=lambda e: (e["a"], e["b"]))

# 课型团：定位是「一课的活动 / 一次回顾」，跨团没有出边本来就对，不该每次都进断头清单。
# 判据是单元名，宁可写死一串词，也不按「点数少」「没有例题」这类会漂的信号去猜。
COURSEWARE_KEYS = ("数学广角", "综合实践", "数学游戏", "数学连环画", "校园小导游", "数字编码",
                   "密铺", "通知", "找次品", "体育中的数学", "水是生命", "生活与百分数",
                   "自行车", "探索图形", "身体上的尺子", "欢乐购物街", "曹冲称象",
                   "营养午餐", "亿有多大", "寻找宝藏", "复习", "总复习", "整理和复习",
                   "数量间的")


def is_courseware_unit(nm):
    nm = nm or ""
    return any(k in nm for k in COURSEWARE_KEYS)


# 断头的第三种 native：团本身是要素线 / 话题线的终点（语文习作要素、英语句型话题常见）。
# 判据写在 data/derived/unit_native.json，每条一句 why；要改判就删条目、去 l2_edges 补桥。
UNP = os.path.join(ROOT, "data", "derived", "unit_native.json")
UNIT_NATIVE = set()
if os.path.exists(UNP):
    for x in json.load(open(UNP, encoding="utf-8"))["units"]:
        UNIT_NATIVE.add((x["book_id"], x["unit_index"]))


# ---- A5 疑似漏连 ----
# 分两种：**零入边**（连 soft 都没有）才是真漏连；只有 soft 入边的点已经接在图上了，
# 只是没有硬门槛（页面照样会说「先学建议」），单独报个数量，不进清单。
hin = collections.Counter()
sin_deg = collections.Counter()
for e in clean:
    if e["w"] == "hard":
        hin[e["b"]] += 1
    else:
        sin_deg[e["b"]] += 1
miss = []
soft_only = []
# 人判过的零前置点（entry_overrides 里登记为 start / peer / hold）不再当「疑似漏连」报，
# 否则这条清单永远收不干净：判过的东西下一跑又原样回来。
OVP0 = os.path.join(ROOT, "data", "derived", "entry_overrides.json")
OV_JUDGED = set()
if os.path.exists(OVP0):
    OV_JUDGED = {o["id"] for o in json.load(open(OVP0, encoding="utf-8"))["overrides"]}
for i, c in meta.items():
    if c.get("type") not in ("concept", "skill") or c.get("subject") != "math":
        continue
    if is_courseware_unit(c.get("unit_name")):
        continue          # 数学广角 / 综合实践 的点本来就没有前置线
    if i in OV_JUDGED:
        continue          # 人判为真起点 / 并列实例 / 抽取待修，已出清单
    if hin[i] or not pos.get(i):
        continue
    earlier_n = pos[i]
    if earlier_n < 3:
        continue
    if sin_deg[i]:
        soft_only.append((earlier_n, i))
        continue
    miss.append((earlier_n, i))
miss.sort(key=lambda t: -t[0])
soft_only.sort(key=lambda t: -t[0])

# ---- A6 过载 ----
outd = collections.Counter(e["a"] for e in clean)
ind_ = collections.Counter(e["b"] for e in clean)
top_out = outd.most_common(8)
top_in = ind_.most_common(8)

# ---- A7 reason ----
no_reason = sum(1 for e in clean if not e.get("reason"))


# ---- 回验：剔掉的边不许改变「谁能解锁谁」（全强度 / 仅 hard 各算一遍闭包）----
def closure(edges, hard_only=False):
    g = collections.defaultdict(set)
    ns = set()
    for e in edges:
        if hard_only and e["w"] != "hard":
            continue
        g[e["a"]].add(e["b"])
        ns.add(e["a"])
        ns.add(e["b"])
    pairs = set()
    for s in ns:
        st, seen = [s], {s}
        while st:
            u = st.pop()
            for v in g.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    st.append(v)
        pairs |= {(s, v) for v in seen if v != s}
    return pairs


base = [e for e in E if (e["a"], e["b"]) not in drop_a2]
reach_old = closure(base)
reach_new = closure(clean)
hard_old = closure(base, hard_only=True)
hard_new = closure(clean, hard_only=True)
lost_all = reach_old - reach_new
lost_hard = hard_old - hard_new
print("回验闭包：全强度 %d→%d 对，hard %d→%d 对，丢失 全 %d / hard %d"
      % (len(reach_old), len(reach_new), len(hard_old), len(hard_new),
         len(lost_all), len(lost_hard)))
if lost_all or lost_hard:
    print("clean 图丢了可达关系，停：%s" % sorted(list(lost_all | lost_hard))[:5])
    sys.exit(1)

# ---- A9 单元（星团）级断层：跨单元的边有没有 ----
# 星团卡片要回答「这一团先会哪个团 / 解锁哪个团」，这取决于跨单元的点边。
# 一个单元跨团入 0 出 0 = 孤岛；出 0 = 断头（后面那课不靠它开门）。这不是错误，是要人看一眼的清单。
UG = {}
UNM = {}
for i, c in meta.items():
    if c.get("book_id") and c.get("unit_index") is not None:
        UG[i] = (c.get("book_id"), c.get("unit_index"), c.get("subject"))
        UNM[i] = c.get("unit_name") or ""

uin, uout, uall = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
uinE = collections.Counter()          # 团内边（写在团里的点之间的边）
for i, g in UG.items():
    uall[g].add(i)
for e in clean:
    ga, gb = UG.get(e["a"]), UG.get(e["b"])
    if not ga or not gb:
        continue
    if ga == gb:
        uinE[ga] += 1
        continue
    uout[ga].add(gb)
    uin[gb].add(ga)
u_isl = [g for g in uall if not uin.get(g) and not uout.get(g)]
u_dead = [g for g in uall if uin.get(g) and not uout.get(g)]
# 孤岛的两种解释（native / suspect）要等 entry 算完再分，见下面「零前置分类」之后的 A9 小结。
LASTU = {}
for g, ids in uall.items():
    if g[1] is not None:
        LASTU[g[0]] = max(LASTU.get(g[0], 0), g[1])

# ---- clean 图的 pre/post ----
cs = {e["a"] for e in clean} | {e["b"] for e in clean}
csucc = collections.defaultdict(set)
cpred = collections.defaultdict(set)
for e in clean:
    csucc[e["a"]].add(e["b"])
    cpred[e["b"]].add(e["a"])


def cl(v, g):
    s, st = set(), list(g.get(v, ()))
    while st:
        u = st.pop()
        if u in s:
            continue
        s.add(u)
        st.extend(g.get(u, ()))
    return s


cnodes = {v: {"pre": len(cpred.get(v, ())), "post": len(csucc.get(v, ())),
              "preAll": len(cl(v, cpred)), "postAll": len(cl(v, csucc))}
          for v in cs}

# ---- 零前置点的分类：页面不许把「起点」和「漏连」都写成「没有先修」----
# start    本学段起点：这一条是本单元的第一条可教点，它要的先修在图外（更早学段 / 生活经验）
# activity 活动·综合课：本身就是把已学的用起来，天然不挂先修
# gap      待补：同单元/同册前面已有可挂的点，这条却没连上 → 下一批 L2 的活
ACT_KW = ("活动", "实践", "游戏", "故事", "回顾", "整理", "复习", "综合", "项目", "数学好玩")
first_in_unit = {}
for i, c in meta.items():
    if not c.get("book_id") or c.get("unit_index") is None:
        continue
    k = (c["book_id"], c["unit_index"])
    cur = first_in_unit.get(k)
    if cur is None or okey(c) < okey(meta[cur]):
        first_in_unit[k] = i
entry = {}
for i, c in meta.items():
    if cnodes.get(i, {}).get("preAll", 0) != 0:
        continue
    nm = c.get("name") or ""
    if any(k in nm for k in ACT_KW):
        entry[i] = "activity"
    elif first_in_unit.get((c.get("book_id"), c.get("unit_index"))) == i:
        entry[i] = "start"
    else:
        entry[i] = "gap"
# 人判修正：启发式判不出"单元第三条却是某条新线的第一段"（字母表、数数、感叹句首现），
# 也判不出"原文抽取坏了、不该连"。覆盖写在 entry_overrides.json，只改类别、不动图。
OVP = os.path.join(ROOT, "data", "derived", "entry_overrides.json")
ov_miss = 0
if os.path.exists(OVP):
    for o in json.load(open(OVP, encoding="utf-8"))["overrides"]:
        if o["id"] in entry:
            entry[o["id"]] = o["kind"]
        else:
            ov_miss += 1            # 覆盖写在有先修的点上（不该发生），只报数不硬停
ENTRY_CNT = collections.Counter(entry.values())
ENTRY_SUBJ = collections.defaultdict(collections.Counter)
for i, k in entry.items():
    ENTRY_SUBJ[meta[i].get("subject")][k] += 1

# ---- A9 小结：孤岛分 native / suspect，断头分 native / suspect ----
# native 孤岛 = 本团每个点都是「线起点 / 活动课 / 并列实例」，跨团没有边本来就对；
# 或者团内已经自成一条链（i1→i2），跨团无边只是说明它不是别团的门。
# suspect 孤岛 = 团里既没有团内边、也没有跨团边，且至少一条不是线起点 → 该查。
def _is_native_island(g):
    return (all(entry.get(i) in ("start", "activity", "peer") for i in uall[g])
            or uinE.get(g, 0) > 0)


u_isl_native = [g for g in u_isl if _is_native_island(g)]
u_isl_sus = [g for g in u_isl if g not in u_isl_native]
u_dead_native = [g for g in u_dead if g[1] == LASTU.get(g[0]) or is_courseware_unit(UNM.get(next(iter(uall[g]))))
                 or (max(meta[i].get("grade") or 0 for i in uall[g]) >= 9)
                 or (g[0], g[1]) in UNIT_NATIVE]
u_dead_sus = [g for g in u_dead if g not in u_dead_native]
print("A9 单元断层：单元 %d（跨团入 %d / 出 %d）· 孤岛 %d（native %d / suspect %d）· "
      "断头 %d（native %d / suspect %d）"
      % (len(uall), sum(1 for g in uall if uin.get(g)), sum(1 for g in uall if uout.get(g)),
         len(u_isl), len(u_isl_native), len(u_isl_sus),
         len(u_dead), len(u_dead_native), len(u_dead_sus)))

bh = collections.Counter(e["w"] for e in clean)
payload = {
    "version": 1,
    "note": ("由 unlock_edges.json 过确定性闸门得到：跨册倒挂已剔（A2）、传递约简已剔（A4），"
             "册内倒挂保留但标 review:\"reverse\"（A3，待人判）。上游未改，可随时回到原图。"
             "src=marble 表示这批边仍来自 Marble 迁移，尚无 reason。"),
    "stats": {
        "before": len(E), "after": len(clean), "hard": bh.get("hard", 0),
        "soft": bh.get("soft", 0), "nodes": len(cs),
        "droppedCrossBook": len(a2), "droppedTransitive": len(removed),
        "restoredByVerify": restored, "flaggedReverse": len(a3),
        "missingReason": no_reason, "suspectMissed": len(miss), "softOnlyMissed": len(soft_only),
        "marbleKeep": mr_keep, "marbleDrop": mr_drop, "marbleRetune": mr_retune,
        # 图上还挂着、且**还没有 reason** 的 marble 边（带 reason 的已在人判批次里过了一遍）
        "marbleOpen": sum(1 for e in clean if (e.get("src") or "") == "marble" and not e.get("reason")),
        "judgedKeep": rev_stat["keep"], "judgedDrop": rev_stat["drop"],
        "judgedReverse": rev_stat["reverse"], "revisedSrc": len(rev_pairs),
        "l2Added": l2_add, "l2SkippedDup": l2_dup, "l2Hard": l2_hard,
        "reachBefore": len(reach_old), "reachAfter": len(reach_new),
        "hardReachBefore": len(hard_old), "hardReachAfter": len(hard_new),
        "lostReach": len(lost_all), "lostHardReach": len(lost_hard),
        "flaggedReverseNear": len(a3_near), "flaggedReverseFar": len(a3_far),
        "flaggedReverseKept": sum(1 for e in clean if e.get("review")),
        "unitIslands": len(u_isl), "unitDeadEnds": len(u_dead), "units": len(uall),
        "unitIslandsNative": len(u_isl_native), "unitIslandsSuspect": len(u_isl_sus),
        "unitDeadNative": len(u_dead_native), "unitDeadSuspect": len(u_dead_sus),
    },
    "edges": clean,
    "nodes": cnodes,
    "entry": entry,
}
json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=None)

# ---- 报告 ----
L = [
    "# 先修图审计：确定性闸门跑完的报告",
    "",
    "> 数据：`data/derived/unlock_edges_clean.json`　脚本：`scripts/gate_unlock_graph.py`　"
    "本文件由脚本生成，数字不要手改",
    "> 上游：`data/derived/unlock_edges.json`（%d 条，未改动）；教材序：`data/derived/struct_edges.json`"
    % len(unl["edges"]),
    "",
    "## 零、人工判定（%d 条 review 边已判完）" % (rev_stat["keep"] + rev_stat["drop"] + rev_stat["reverse"]),
    "",
    "判定写在 `data/derived/unlock_edge_review.json`：**keep 留、drop 删、reverse 按教材序反向重建**（附一句因果理由）。"
    "本次 **留 %d / 删 %d / 反向 %d**；反向重建的边 `src` 记作 `marble-rev`，`reason` 一并写进图。"
    "判定只改 JSON、不改代码，重跑闸门会自动套用。"
    % (rev_stat["keep"], rev_stat["drop"], rev_stat["reverse"]),
    "",
    "判据只有一条，但很硬：**人教版本身是一本可以从头学到尾的书**。"
    "所以「先修点在教材里排得比目标还后、还标成 hard」几乎一定是机器判错——照它这么做，教材自己就没法上课了。"
    "于是这批判定集中在两件事：把方向连反的边按教材序翻过来（reverse），把两课并列却被连成前置的边删掉（drop）；"
    "只有确实存在「教材后置」的少数几条才留，并在 reason 里写明。",
    "",
    "### L2 语义补边（第一批：数学七上 %d 条）" % l2_add,
    "",
    "`data/derived/l2_edges.json`：人判新连的边，全部带一句原因（%d 条 hard / %d 条 soft）。"
    "第一批只做数学七年级上册整册——这一册 %d 个点里，补边前只有 %d 个查得到先修边，等于大半没接线。"
    "判法是成单元地看：把这一单元的点按教材序排成链，只连「不先学就做不了后一课」的地方，同课并列不连。"
    "并进图后 A1~A4 一视同仁（这跑 A4 共剔 %d 条），闭包自检仍是零丢失。"
    % (l2_hard, l2_add - l2_hard,
       sum(1 for i in meta if meta[i].get("book_id") == "math-g7a"),
       sum(1 for i in meta if meta[i].get("book_id") == "math-g7a" and i in pre_l2_in),
       len(removed)),
    "",
    "举例：**数轴 → 有理数加法**（加法是「在数轴上先定向再走一段」，不先会数轴就解释不了加负数为什么往左走）；"
    "**移项合并 → 去括号去分母**（去分母之后仍要移项合并，前面没会就接不下去）。",
    "",
    "## 一、结果",
    "",
    "| 规则 | 条 | 动作 |",
    "|---|---:|---|",
    "| A1 环路 | 0 | 无环（拓扑走完 %d/%d），图可以当地图用 |" % (seen, len(nodes_all)),
    "| A2 跨册倒挂 | %d | **自动剔**：先修册次晚于目标 |" % len(a2),
    "| A3 册内倒挂 | %d | 保留但标 `review:\"reverse\"`（近距离 %d / 远距离 %d），要人判；"
    "另有 %d 条同单元缺页、判不出先后，未冤判 |"
    % (len(a3), len(a3_near), len(a3_far), len(a3_unknown)),
    "| A3 跨册不判 | %d | 同学期不同册（人教 / 湘教），单元与印刷页各算各的，先后不可比 → 不判倒挂 |"
    % len(a3_xbook),
    "| A4 传递约简 | %d | **自动剔**：替代路径不弱于本条（回验补回 %d 条） |" % (len(removed), restored),
    "| A5 疑似漏连 | %d | 清单交 L2，不动图；另 %d 个点只接了 soft 边（图上有先学建议、没有硬门槛），只报数 |"
    % (len(miss), len(soft_only)),
    "| A8 双向边 | %d | **自动剔**：同两点两向都有边（2-环），保留人判方向（l2），剔反向迁移边 |"
    % len(a8),
    "| 零前置分类 | 起点 %d · 活动课 %d · 并列 %d · 待补 %d · 抽取待修 %d | 页面按这五类分别写文案"
    "（`entry` 字段随图下发，人判修正在 `entry_overrides.json`） |"
    % (ENTRY_CNT.get("start", 0), ENTRY_CNT.get("activity", 0), ENTRY_CNT.get("peer", 0),
       ENTRY_CNT.get("gap", 0), ENTRY_CNT.get("hold", 0)),
    "| A7 无 reason 的边 | %d | 照实保留（迁移时丢了），等 L2 补 |" % no_reason,
    "",
    "| 图 | 边 | hard | soft | 点 |",
    "|---|---:|---:|---:|---:|",
    "| 上游（Marble 迁移） | %d | %d | %d | %d |"
    % (len(E0), sum(1 for e in E0 if e["w"] == "hard"), sum(1 for e in E0 if e["w"] == "soft"),
       len({e["a"] for e in E0} | {e["b"] for e in E0})),
    "| 人工判定后 | %d | %d | %d | %d |"
    % (len(E), sum(1 for e in E if e["w"] == "hard"), sum(1 for e in E if e["w"] == "soft"),
       len({e["a"] for e in E} | {e["b"] for e in E})),
    "| clean（页面读这份） | **%d** | %d | %d | %d |" % (len(clean), bh.get("hard", 0), bh.get("soft", 0), len(cs)),
    "",
    "**可达性零丢失（脚本自检，不过就 exit 1）：** 全强度可达对 %d→%d，仅 hard 可达对 %d→%d，"
    "丢失全 %d / hard %d。剔掉的 %d 条里没有一条在承担「解锁」职责。"
    % (len(reach_old), len(reach_new), len(hard_old), len(hard_new),
       len(lost_all), len(lost_hard), len(removed)),
    "",
    "## 二、传递约简剔掉的边（前 15）",
    "",
    "剔掉 %d 条：一对一 %d 条、1:N 摊开的 %d 条（占 %.0f%%）。"
    "摊开边正是密度虚高的来源——同一条 Marble 依赖摊成好几条我方边时，其中一部分就成了别的边的捷径（D-137 那个「像蜘蛛网」的病根）。"
    % (len(removed), sum(1 for e in removed if e.get("dup", 1) == 1),
       sum(1 for e in removed if e.get("dup", 1) > 1),
       100 * sum(1 for e in removed if e.get("dup", 1) > 1) / max(1, len(removed))),
    "下面几条一眼可判：让《知道 2、5、3 的倍数的特征》先学《理解加、减法的含义》本身就说不通——"
    "删掉这类胡连，(连通性)一点没伤，图反而更可信。",
    "",
]
for e in removed[:15]:
    L.append("- 《%s》 ← 《%s》（%s，dup %s）"
             % (name(e["b"], 18), name(e["a"], 18), e["w"], e.get("dup", 1)))
L += [
    "",
    "## 三、册内倒挂（本跑 %d 条）" % len(a3),
    "",
    "语义说「要先会 A」，教材却把 A 排在目标之后。**没有自动剔**：教材编书取舍与语义边判错都要人看一眼，"
    "判完的写进 `unlock_edge_review.json`。按「册内拉开多远」分两档更省力：**近距离（≤3 个点）**多半是同一课里并列的两个目标、"
    "先后由编者定；**远距离（≥4 个点）**基本是边判错（比如把六年级的「百分数意义」当成三年级「分数乘整数」的先修），优先删。",
    "",
]
if a3_xbook:
    L += ["同册次但不同出版册的边（人教册 ↔ 湘教补充册）不进入倒挂判定，本跑 **%d 条**："
          "两套书的单元编号和印刷页各算各的，按页码比先后没有意义，这类边只能靠人扫语义（见 D-295）。"
          % len(a3_xbook), ""]
    for e in sorted(a3_xbook, key=lambda e: (W[e["w"]], e["a"], e["b"]))[:20]:
        L.append("- [%s] 《%s》（%s） → 《%s》（%s）"
                 % (e["w"], name(e["a"], 16), where(e["a"]), name(e["b"], 16), where(e["b"])))
    L.append("")
if not a3:
    L += ["这一跑没有新的倒挂边——上一轮 59 条已经全部人判完，A3 清单是空的。", ""]
else:
    L += ["### 远距离：判错嫌疑，优先删（%d 条）" % len(a3_far), ""]
    for e in a3_far:
        L.append("- [%s] 《%s》（%s，倒 %d 位） ← 被当成《%s》（%s）的先修"
                 % (e["w"], name(e["a"], 18), where(e["a"]), gap(e),
                    name(e["b"], 18), where(e["b"])))
    L += ["", "### 近距离：多半是并列（%d 条）" % len(a3_near), ""]
    for e in a3_near:
        L.append("- [%s] 《%s》（%s，倒 %d 位） ← 被当成《%s》（%s）的先修"
                 % (e["w"], name(e["a"], 18), where(e["a"]), gap(e),
                    name(e["b"], 18), where(e["b"])))
if a3:
    L += ["", "> clean 图里带 `review:\"reverse\"` 的共 %d 条（%d 条已被 A4 当捷径剔掉）。"
          % (sum(1 for e in clean if e.get("review")), len(a3) - sum(1 for e in clean if e.get("review")))]
L += ["", "## 四、疑似漏连（%d 条，交 L2）" % len(miss), "",
      "这不是 %d 个错误，是 **L2 的目标池**：这些点零硬前置（连 soft 入边也没有），但同册前面还有 ≥3 个点，"
      "大概率缺一条「必须先会」的边（也有人为的真起点）。按「册内前面有几个点」降序：" % len(miss), ""]
for n_earlier, i in miss[:20]:
    c = meta[i]
    L.append("- 《%s》（%s，册内前面 %d 点）"
             % (name(i, 20), where(i), n_earlier))
if len(miss) > 20:
    L += ["", "…其余 %d 条见 json 的 stats.suspectMissed。" % (len(miss) - 20)]
L += ["", "## 五、过载点（只作信息，不当门槛）", "", "| 出度最高 | 数 | 入度最高 | 数 |", "|---|---:|---|---:|"]
for k in range(8):
    (a1, c1), (b1, c2) = top_out[k], top_in[k]
    L.append("| 《%s》 | %d | 《%s》 | %d |" % (name(a1, 14), c1, name(b1, 14), c2))
L += [
    "",
    "出度高的是地基（认识 1～5 这类），入度高的是汇流（圆柱表面积这类）——两者都是结构正确，"
    "不是「粒度拆得太粗」。真正的粒度信号是 `text` 里并列了几个动作短语（全库只有 2 条）。",
    "",
    "## 六、单元（星团）断层（A9）",
    "",
    "星团卡片回答「这一团先会哪个团、解锁哪个团」，靠的是**跨单元的点边**。"
    "全部 %d 个单元里：有跨团入边的 %d 个、有跨团出边的 %d 个。"
    "**孤岛 %d 个：native %d（团里每条都是线起点 / 活动课 / 并列实例，或团内已自成一条链）、"
    "suspect %d（团内团外都没边，要人判）**；**断头 %d 个：native %d（册末单元 / 初三册（下游在高中）/"
    "课型团（数学广角·综合实践·复习））、册中 suspect %d**。"
    % (len(uall), sum(1 for g in uall if uin.get(g)), sum(1 for g in uall if uout.get(g)),
       len(u_isl), len(u_isl_native), len(u_isl_sus), len(u_dead), len(u_dead_native), len(u_dead_sus)),
    "",
    "native 不是错，是课型：活动课、整理复习课、某条要素线的唯一实例，跨团本来没有先后。"
    "suspect 才是清单：它至少有一条点本该挂在前面某一团。",
    "",
    "### 孤岛 · suspect（%d）" % len(u_isl_sus),
    "",
]
for g in sorted(u_isl_sus, key=lambda g: (str(g[2]), g[0], g[1]))[:40]:
    sample = sorted(uall[g], key=lambda i: okey(meta[i]))
    L.append("- %s · %s · 第 %s 单元 · %d 点（例：《%s》）"
             % (g[2], g[0], g[1], len(uall[g]), name(sample[0], 22)))
L += ["", "### 孤岛 · native（%d，不是问题）" % len(u_isl_native), ""]
for g in sorted(u_isl_native, key=lambda g: (str(g[2]), g[0], g[1]))[:15]:
    sample = sorted(uall[g], key=lambda i: okey(meta[i]))
    L.append("- %s · %s · 第 %s 单元 · %d 点（例：《%s》）"
             % (g[2], g[0], g[1], len(uall[g]), name(sample[0], 20)))
if len(u_isl_native) > 15:
    L += ["", "…其余 %d 个同口径。" % (len(u_isl_native) - 15)]
L += ["", "### 断头 · suspect（册中间，%d，信息项不是缺陷）" % len(u_dead_sus), ""]
for g in sorted(u_dead_sus, key=lambda g: (str(g[2]), g[0], g[1]))[:25]:
    sample = sorted(uall[g], key=lambda i: okey(meta[i]))
    L.append("- %s · %s · 第 %s 单元 · 入 %d 团 · %d 点（例：《%s》）"
             % (g[2], g[0], g[1], len(uin[g]), len(uall[g]), name(sample[-1], 22)))
if len(u_dead_sus) > 25:
    L += ["", "…其余 %d 个同口径。" % (len(u_dead_sus) - 25)]
L += [
    "",
    "断头先别当缺陷：语文的「习作要素」、英语的「话题单元」常常各自成线，下一团的门是别的线给的，"
    "这一团不往外交边不亏。只有当你确认「后面某一团必须靠这一团才听得懂」时，才回头补一条。",
    "",
    "## 七、还没做",
    "",
    "1. **A3 已清空**：上一轮 59 条册内倒挂已全部人判完（见第零节），这一跑 A3 = %d 条。"
    "以后新连的边若再倒挂，还会照旧进这份清单。" % len(a3),
    "2. **L2 语义边**：A5 的 %d 个疑似漏连是它的第一批 target；它还要给剩下的 %d 条边补 reason"
    "（已有 %d 条带 reason，来自人判的 keep/reverse），页面现在只能说谁先谁后、说不出为什么。"
    % (len(miss), no_reason, len(clean) - no_reason),
    "3. **页面已切到 clean 图**（map3d / 星系两个构建脚本改读 `unlock_edges_clean.json`），"
    "`build_unlock_graph.py` 仍写 `unlock_edges.json` 作为迁移存档、不再被页面读。",
    "",
]
open(DOC, "w", encoding="utf-8").write("\n".join(L))

# ---- 门面文档 docs/unlock-graph.md：同一份数字，脚本生成，只讲「这张图怎么读、去哪查」----
# 明细（逐条边、倒挂清单、过载点）在 unlock-graph-audit.md；旧版 Marble 迁移口径归档在
# unlock-graph-marble.md，那里的 628/195 是当时那一步的数字，不是现状。
_STRUCT = os.path.join(ROOT, "data", "derived", "struct_edges.json")
_struct = 0
if os.path.exists(_STRUCT):
    _struct = len(json.load(open(_STRUCT, encoding="utf-8")).get("edges") or [])
M = [
    "# 先修 / 解锁图：点与点之间的边是怎么来的",
    "",
    "> 数据：`data/derived/unlock_edges_clean.json`　脚本：`scripts/gate_unlock_graph.py`　"
    "页面：`output/web/map3d.html`（单盘）、`output/web/map3d-pair.html`（双星系）",
    "> 本文件由闸门脚本生成，**数字不要手改**；逐条清单见 `docs/unlock-graph-audit.md` 与 `docs/struct-edges.md`",
    "",
    "## 一、两层边，别混着看",
    "",
    "| 层 | 是什么 | 怎么来 | 进不进解锁判定 |",
    "|---|---|---|---|",
    "| L1 结构边 | 教材自己的先后：同册相邻、册间衔接、跨册同主题接力 | 纯代码（`scripts/build_struct_edges.py`），按印刷页序 | **不进**。它保证每个点都有前后邻居，但不等于是「必须先会」 |",
    "| L2 语义先修边 | 「不先会 A，就做不了 B」 | 人判，hard / soft + 一句因果 reason | **进**。解锁判定只看这一层 |",
    "",
    "L1 现有 %d 条（覆盖全部 %d 个点）；L2 与迁移边合成 clean 图 %d 条。"
    % (_struct, len(meta), len(clean)),
    "",
    "## 二、这张图现在长什么样",
    "",
    "| 边 | hard | soft | 点 | 可达对（全强度 / 仅 hard） |",
    "|---|---:|---:|---:|---|",
    "| **%d** | %d | %d | %d | %s / %s |"
    % (len(clean), bh.get("hard", 0), bh.get("soft", 0), len(cs),
       format(len(reach_new), ","), format(len(hard_new), ",")),
    "",
    "其中 L2 人判补边：`data/derived/l2_edges.json` 共 %d 条，并入图 %d 条"
    "（与迁移边重复跳过 %d 条）；其余来自 Marble 迁移与人工判定"
    "（`unlock_edge_review.json`：留 %d / 删 %d / 反向 %d）。"
    % (l2_total, l2_add, l2_dup, rev_stat["keep"], rev_stat["drop"], rev_stat["reverse"]),
    "",
    "## 三、怎么读一条边",
    "",
    "`edges[]` 里每条是 `{a, b, w, src, reason?}`：**`a` 是先修、`b` 是依赖方**（`b` 解锁需要 `a`）。"
    "`w=hard`「不先会就做不了」，`w=soft`「先会能省力但不是前提」。"
    "Marble 原表的 `topicId` / `prerequisiteId` 方向与这里相反，迁移时已翻过来。",
    "",
    "判边只留**直接边**：若 A→B→C 成立，就不连 A→C；同一主题里可以互换顺序的两条，不连。",
    "",
    "## 四、零前置的点分五类（页面文案照这个写）",
    "",
    "| kind | 数 | 意思 |",
    "|---|---:|---|",
    "| start | %d | 本学段起点：这条线在教材里的第一站，它要的先修在图外（更早学段 / 生活经验） |"
    % ENTRY_CNT.get("start", 0),
    "| activity | %d | 活动 · 综合课：本身是把已学的用起来，天然不挂先修 |"
    % ENTRY_CNT.get("activity", 0),
    "| peer | %d | 并列实例：同一句型 / 同一练习的几个说法，先后可换，故意不连边 |"
    % ENTRY_CNT.get("peer", 0),
    "| gap | %d | 待补：同单元前面已有可挂的点却没连上 → 下一批 L2 的活 |"
    % ENTRY_CNT.get("gap", 0),
    "| hold | %d | 抽取待修：这一条原文串坏了，先不判前后 |"
    % ENTRY_CNT.get("hold", 0),
    "",
    "启发式只能判 start / activity / gap 三种，peer 与 hold、以及「某条新线的第一段」写在 "
    "`data/derived/entry_overrides.json`，只改类别不改图。",
    "",
    "## 五、去哪查",
    "",
    "- 逐条边、倒挂清单、过载点、疑似漏连：`docs/unlock-graph-audit.md`（闸门每次重写）",
    "- 结构边（教材序）明细：`docs/struct-edges.md`",
    "- 为什么这么定：`docs/DECISIONS.md` 的 D-291 / D-292 / D-304 / D-305 / D-306 / D-307",
    "- 迁移第一批的历史口径与当时数字（628 / 195，已过时）：`docs/unlock-graph-marble.md`",
    "",
]
open(os.path.join(ROOT, "docs", "unlock-graph.md"), "w", encoding="utf-8").write("\n".join(M))

print("A2 跨册倒挂剔除 %d；A3 册内倒挂 %d（留标记）、跨册不判 %d；A4 传递约简剔 %d（回验补回 %d）"
      % (len(a2), len(a3), len(a3_xbook), len(removed), restored))
print("判定后 %d 条 → clean %d 条（hard %d / soft %d），点 %d；疑似漏连 %d；无 reason %d"
      % (len(E), len(clean), bh.get("hard", 0), bh.get("soft", 0), len(cs), len(miss), no_reason))
print("产物：data/derived/unlock_edges_clean.json + docs/unlock-graph-audit.md")
