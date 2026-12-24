# -*- coding: utf-8 -*-
"""星系群：人教版星系 与 Marble 星系 同屏并列 —— **对外唯一入口**

D-152：两个单盘（map3d.html / map3d-marble.html）已退到 `output/web/_legacy/`，
原地址只留跳转壳；本页不再提供"进入明细 →"跳页出口，明细就地展开。

做四件事：
  1. 两朵盘并排，同一套投影、同一套相机
  2. 两套标尺各自标清（左=册次，右=起始年龄），并写明"两个轴不同义"
  3. "孤星"着色：我方独有 43 条（金）+ 他们独有 211 条（青虚环，默认很淡，悬停才亮）
  4. **星团与引力就地展开**：飞进一朵盘后，点星团就散成小太阳系（点按星型分圈），
     点一颗星只画它直接的上下游（实线=解锁 / 虚线=先会）；Marble 侧另有跨科目星桥虚线与星卡。
     点标尺刻度 = 只看这一册，并把"逐点页码清单"摊进右卡（单页原来独占的读法已搬进来）。

数据源（D-150 起不再读两个单页 HTML 的内联 payload，直接 import 构建脚本取数据）：
  scripts/build_galaxy.py         → build_payload()：551 点 / 224 单元 / 12 册 / 628 先修边
                                    + 12 条旋臂（过程能力×册）+ 16 条递进星桥（主题链）
  scripts/build_marble_galaxy.py  → build_payload()：841 点 / 153 星团 / 年龄 3–13 / 内部边 + 跨科索
  data/derived/marble_coverage.json  state 三态（has/form/none），用来判"他们独有"
产物：output/web/map3d-pair.html
"""
import json, io, os, math, collections, sys, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_galaxy, build_marble_galaxy          # D-150：直接取数据，不再读两个单页的内联 payload
import marble_scopes as MS                        # D-239：英语的域与分类规则跟 marble.html 共用一份
COV = os.path.join(ROOT, "data/derived/marble_coverage.json")
GUIDE = os.path.join(ROOT, "data/derived/pre6_guide.json")
CONC = os.path.join(ROOT, "data/derived/pre6_concepts.json")
TPL = os.path.join(ROOT, "web/templates/map3d_pair.html")
OUT = os.path.join(ROOT, "output/web/map3d-pair.html")

R0 = 96.0                                  # 内圈留一段真空给银心
OUTER = 596.0                              # 两盘都撑到同一个外径（环距由册付数自适应算出来）
# D-205：Marble 盘按 3–15 岁铺 13 环。它的条目起点最晚只到 13 岁，
# 但有 110 条（数学 34 / 英语 30 …）的 ageRangeEnd 到 14–15 岁；原来只铺 11 环（3–13），
# 延伸段在盘上完全看不见，跟人教版那根拉到 15 岁的轴摆一起就像"海外版缺了两年"。
# 现在 14、15 两环照年龄刻度画出来但不落星（ghost），只表示"内容还有延伸"。
# D-321：接入高中扩展层（D-320）后右盘撑到 18 岁 —— 3–18 岁共 16 环。
# 环距跟着环数走；螺旋的 dθ/dr 不再从环距推，改为锁死 D-205 时的空间螺距
# （pitch 是"两盘同一种旋法"的那个量，动了它整盘人教也会跟着拧）。
MB_A0, MB_A1 = 3, 18
DR_MB = (OUTER - R0) / (MB_A1 - MB_A0)      # Marble 盘 16 圈（3–18 岁），两盘外径相同
# 与 Marble 同一条螺旋斜率：D-205 时是每岁外旋 0.072 rad、环距 (596-96)/12。
# 环数变了但螺距保持不变，所以这里按 13 环的旧环距写死，不从 DR_MB 反推。
TW_R = 0.072 / ((596.0 - 96.0) / 12.0)
DEP = 7.0

# 零前置点的分类（start 起点 / activity 活动课 / gap 待补边）：闸门算好写在 clean 图里，
# 语文、英语的点在这份脚本里从各自的网格重建，得按 id 补回这个字段（否则卡片只会说"属起点"）。
_EP = {}
_ep_path = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
if os.path.exists(_ep_path):
    _EP = json.load(open(_ep_path, encoding="utf-8")).get("entry", {})


def h(n):
    x = math.sin(n * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def reserve_bids(src, unit=None):
    """预留多归属出口：优先透传源数据 bids[]，其次单个 bid，最后回退到所属单元 bid。

    当前 V2 只把字段放进 payload，前端不画多归属连线/双星；空数组表示暂无可靠多归属数据。
    """
    if isinstance(src, dict):
        raw = src.get("bids")
        if isinstance(raw, list):
            vals = []
            for x in raw:
                if x is None:
                    continue
                s = str(x).strip()
                if s and s not in vals:
                    vals.append(s)
            if vals:
                return vals
        if src.get("bid") not in (None, ""):
            return [str(src["bid"])]
    if isinstance(unit, dict) and unit.get("bid") not in (None, ""):
        return [str(unit["bid"])]
    return []


MATH_MULTI_ATTR = os.path.join(ROOT, "data", "derived", "math_multi_attribution.json")


def load_approved_multi_attribution(path, known_meta=None, subject=None):
    """读取人工 approved 多归属分组；candidate/rejected 只计数，不进入静态 payload。

    known_meta: {point_id: {"subject": ..., "book_id": ..., "unit_id": ...}}。
    返回 attributions: {point_id: [book_id/unit_id, ...]}，由 apply_approved_bids 合并。
    """
    stats = {
        "path": path,
        "subject": subject,
        "approved_groups": 0,
        "approved_members": 0,
        "affected_points": 0,
        "candidate_groups": 0,
        "rejected_groups": 0,
        "attributions": {},
    }
    if not os.path.exists(path):
        return stats

    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("groups"), list):
        raise ValueError("多归属映射文件格式错误：%s" % path)
    if subject and data.get("subject") not in (None, subject):
        raise ValueError("多归属映射科目不匹配：%s != %s" % (data.get("subject"), subject))

    known_meta = known_meta or {}
    seen_points = set()
    for group in data["groups"]:
        if not isinstance(group, dict):
            raise ValueError("多归属分组必须是对象：%r" % (group,))
        status = str(group.get("status", "")).strip()
        if status == "candidate":
            stats["candidate_groups"] += 1
            continue
        if status == "rejected":
            stats["rejected_groups"] += 1
            continue
        if status != "approved":
            raise ValueError("多归属分组状态非法：%r" % status)

        gid = str(group.get("group_id") or "<missing-group-id>")
        members = group.get("members")
        if not isinstance(members, list) or not members:
            raise ValueError("%s: approved 分组缺少 members" % gid)

        primary_ids = []
        member_ids = []
        refs = []
        for member in members:
            if not isinstance(member, dict):
                raise ValueError("%s: member 必须是对象" % gid)
            pid = str(member.get("point_id") or "").strip()
            if not pid:
                raise ValueError("%s: member 缺少 point_id" % gid)
            if pid in member_ids:
                raise ValueError("%s: member point_id 重复：%s" % (gid, pid))
            member_ids.append(pid)

            if member.get("role") == "primary":
                primary_ids.append(pid)
            if "manual_review" not in (member.get("evidence") or []):
                raise ValueError("%s: %s 缺少 manual_review 证据" % (gid, pid))

            meta = known_meta.get(pid)
            if known_meta and not meta:
                raise ValueError("%s: 未知星点 %s" % (gid, pid))
            if meta:
                if subject and meta.get("subject") != subject:
                    raise ValueError("%s: %s 科目不是 %s" % (gid, pid, subject))
                if member.get("book_id") != meta.get("book_id"):
                    raise ValueError("%s: %s book_id 不一致：%s != %s" %
                                     (gid, pid, member.get("book_id"), meta.get("book_id")))
                if member.get("unit_id") != meta.get("unit_id"):
                    raise ValueError("%s: %s unit_id 不一致：%s != %s" %
                                     (gid, pid, member.get("unit_id"), meta.get("unit_id")))

            for key in ("book_id", "unit_id"):
                value = str(member.get(key) or "").strip()
                if value and value not in refs:
                    refs.append(value)

        if len(primary_ids) != 1:
            raise ValueError("%s: 必须恰好一个 primary，当前 %d" % (gid, len(primary_ids)))
        primary_id = str(group.get("primary_point_id") or "").strip()
        if primary_id not in member_ids or primary_id != primary_ids[0]:
            raise ValueError("%s: primary_point_id 与 member.role=primary 不一致" % gid)

        for pid in member_ids:
            if pid in seen_points:
                raise ValueError("%s: 星点 %s 已属于另一个 approved 分组" % (gid, pid))
            seen_points.add(pid)
            stats["attributions"][pid] = list(refs)

        stats["approved_groups"] += 1
        stats["approved_members"] += len(members)

    stats["affected_points"] = len(stats["attributions"])
    return stats


def apply_approved_bids(attributions, point_id, base_bids):
    """把 approved 分组的册/单元引用合并进构建期主归属；保持字符串 ID 契约。"""
    extra = attributions.get(point_id) or []
    out = []
    for value in list(base_bids or []) + list(extra):
        s = str(value).strip()
        if s and s not in out:
            out.append(s)
    return out


# ============ 人教版侧：星云扇区 → 册次半径 → 单元 ============
# D-190：初中数学曾在这一盘里另立一条大星云（"就好比一个新的学科"）。数据层的 subject 一直是 math，
# 图上的扇区是靠 build_galaxy 派生的 nb（学科+学段）切的。
# D-241：那套分法被撤回——同一个知识域被切成两条半截缕（小学几何在内圈 a≈0.1、初中几何在外圈
# 另一个角 a≈1.2），半径方向上接不起来。现在只有一个 math 扇区，12 个域各一条贯穿 18 册的缕，
# 学段只由半径表达（内 12 环小学、外 6 环初中）。
NEB_ORDER = ["math", "chn", "en", "phy", "chem"]
NEB_NAME = {"math": "数学", "chn": "语文", "en": "英语", "phy": "物理", "chem": "化学"}

# ---- 数学の「知识域」= Marble 的 domain，映射复用第一层对照那份 marble_map.json ----
# 教材 23 个主题 → 11 个域（人为指定的映射，不靠关键词猜）。分缕用它，两盘的"一缕"才同义。
_MAP = os.path.join(ROOT, "data", "derived", "marble_map.json")
_THEME_DOM = json.load(open(_MAP, encoding="utf-8"))["themes"]
from unit_theme import UNIT_THEME  # noqa: E402

DOM_OF_UNIT = {}
for _uid, _th in UNIT_THEME.items():
    if _th in _THEME_DOM:
        DOM_OF_UNIT[_uid] = _THEME_DOM[_th]["domain"]
DOM_FALLBACK = "综合与实践"
DOM_CN = {
    "Geometry": "几何", "Measurement": "测量", "Fractions": "分数·小数·百分数",
    "Multiplication & Division": "乘除", "Addition & Subtraction": "加减",
    "Number Representation & Place Value": "数的表示与位值",
    "Mathematical Thinking": "数学思维", "Data & Statistics": "数据与统计",
    "Algebra": "代数", "Ratio & Proportion": "比与比例", "Probability": "概率",
    "Counting & Cardinality": "数数与基数", "综合与实践": "综合与实践",
}


# ============ 语文（D-236）：格 = (册 × 域)，与 Marble English 的 (域 × 年龄) 同构 ============
# 原来语文一个单元一个星团，盘上是"一整条均匀的带子"；Marble 那边一个星团是"某域在某段年龄的
# 条目数"。两边不同构，读者没法逐缕对照。改成 (册 × 域) 之后，一条缕 = 一个域，沿半径长大。
# 域不另写一套规则，直接复用 marble.html 对照④的 cls_goal / cls_item ——
# 这样"图上一缕的条数"与"对照页那一格的条数"是同一个数（合计 685）。
CHN_DOM_CN = {
    "Reading Comprehension": "阅读理解",
    "Vocabulary": "词汇",
    "Writing Composition": "写作",
    "Phonics & Word Reading": "识读·拼音识字",
    "Speaking & Listening": "口语交际",
    "English Thinking": "思维·综合性学习",
    "Handwriting & Transcription": "书写",
    "Grammar & Punctuation": "语法·标点",
    "Spelling & Word Study": "拼写·词形",
}
DOM_CN.update(CHN_DOM_CN)          # 与数学 12 域不重名，直接并进同一张中文名表
# D-240：物理 / 化学的"缕"就是 Marble 的科学域，中文名直接借 SCI_CN——
# 这样盘上一缕的名字与 marble.html「科学」面板那一行的中文副名逐字相同
DOM_CN.update(MS.SCI_CN)

# D-241：缕的固定顺序。原来缕序是「这缕最早出现在哪一册 → 同册点数多者在前」，
# 数学两段合并后这套排法会按小学的册次把 12 缕排一遍、初中段又按点数排一遍，
# 同一域在两条扇区角度不同。现在改成一次性按域表排：数学用 Marble 12 域的表序
# （几何 / 数的表示 / 加减 / 乘除 / 分数 / 比与比例 / 测量 / 代数 / 数据统计 / 概率 / 数学思维），
# 「综合与实践」不是 Marble 的域、是教材里挂不上域的跨主题单元，固定放最后。
MATH_DOM_ORDER = [
    "Geometry", "Number Representation & Place Value", "Addition & Subtraction",
    "Multiplication & Division", "Fractions", "Ratio & Proportion", "Measurement",
    "Algebra", "Data & Statistics", "Probability", "Mathematical Thinking",
    "Counting & Cardinality", DOM_FALLBACK,
]
DOM_RANK = {d: i for i, d in enumerate(MATH_DOM_ORDER)}
# 语文 / 英语共用 Marble English 那 9 个域（"一词两译"只是中文名不同），按它自己的表序
DOM_RANK.update({d: 100 + i for i, d in enumerate(MS.CHN_CN)})
DOM_RANK.update({d: 200 + i for i, d in enumerate(MS.SCI_CN)})


def dom_rank(d):
    return DOM_RANK.get(d, 999)


# ============ 英语（D-238）：格 = (册 × 域)，域直接用 Marble English 那 9 个 ============
# 改之前英语一个单元一个星团，整条扇区是"一整条带子"——用户看到的"只有一条"就是这个。
# 域与分类规则不在这里另写一套：`cls_en` 与 `EN_DOM_CN` 都放在 marble_scopes.py，
# 与 marble.html 的「对照 ⑤ · 英语」共用同一份规则（D-239），免得盘上一缕、对照页一格各说各话。
# 代价先说清：人教英语是外语课，Marble 的 English 是母语课。它的拼读 / 书写 / 拼写三维
# 在外语课里本来就薄（拼读只有三年级那 6 条"Read letters"，书写与拼写几乎没有）——
# 那是课程性质，不是没抽到。
EN_DOM_CN = MS.EN_DOM_CN
# 语法术语表：一条目标里出现这些词，就是教材写在"语法栏"的那一条（每单元通常只有 1 条）。
# 不用 \buse\b 判——"use computers properly / use English expressions"是交际，不是语法。
# 规则本体在 marble_scopes.cls_en（与 marble.html 英语面板共用），这里只留一个别名。
cls_en = MS.cls_en


def dom_label(dom, nb):
    """同一个域在语文和英语里的中文名不同（它的"思维"在语文是综合性学习、在英语是育人探究）。"""
    if nb == "en":
        return EN_DOM_CN.get(dom, dom)
    return DOM_CN.get(dom, dom)


def dom_of(u):
    """一个单元（星团）属于哪个域：数学查教材主题表，语文/英语/物理/化学自带 dm。"""
    if u.get("s") == "chn":
        return u.get("dm") or "Reading Comprehension"
    if u.get("s") == "en":
        return u.get("dm") or "Speaking & Listening"
    if u.get("s") in ("phy", "chem"):
        return u.get("dm") or "Scientific Inquiry"
    return DOM_OF_UNIT.get(u.get("uid"), DOM_FALLBACK)


def build_chn_grid(shift=0):
    """把语文 18 册的目标摊成 (册, 域) 的格子，返回 (units, pts)。

    D-343：小学除「单元目标」外，另摊一层「单元知识点」（concepts 里的科目 chn，128 条，
    id 就是 clean 图的 c:chn-<册>-u<单元>-i<序>）。册页与 clean 图说的是知识点的先修，
    图页此前只有目标，两者的编号只是偶尔同号，于是有 7 条边在图外接不上。目标与知识点的
    正文零重复（已比过），两层并存不会出现两颗同文的星。
    初中没有知识点层（concepts 里 chn 只有小学），条目正文取 title（此前取 name 取到空，
    249 个点的名字是空的），id 也改成按单元号 + 条目号，不再撞成 :None。
    """
    import marble_scopes as MS
    cell_i, cells, pts = {}, [], []

    def add(li, book, dom, text, page, pid):
        k = (li, dom)
        if k not in cell_i:
            cell_i[k] = len(cells)
            cells.append({"s": "chn", "li": li, "nb": "chn", "br": 0,
                          "name": "%s · %s" % (build_galaxy.LABEL[li - shift], CHN_DOM_CN.get(dom, dom)),
                          "uid": "", "zh": "", "bid": book, "n": 0, "ex": 0, "pr": 0,
                          "dm": dom})
        ci = cell_i[k]
        cells[ci]["n"] += 1
        pts.append({"u": ci, "s": "chn", "nb": "chn", "br": 0, "k": 0,
                    "n": text, "p": page, "i": pid, "zh": "", "cl": [],
                    "ep": _EP.get(pid)})

    def dom_of_concept(c):
        return MS.THINK if (c.get("type") or "") == "other" else MS.cls_goal(c)

    _CTS = {}
    for c in json.load(open(os.path.join(ROOT, "data", "derived", "concepts.json"),
                            encoding="utf-8"))["concepts"]:
        if c.get("subject") == "chn" and (c.get("id") or "").startswith("c:chn-g"):
            _CTS.setdefault(c["book_id"], []).append(c)

    for b in list(MS.PRI_BOOKS) + list(MS.JUN_BOOKS):
        m = re.match(r"^chn-g(\d)([ab])$", b)
        li = build_galaxy.LIDX[(int(m.group(1)), m.group(2))] + shift
        if b in MS.PRI_BOOKS:
            j = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                            "knowledge_index.json"), encoding="utf-8"))
            for u in j["units"]:
                for g in u.get("goals") or []:
                    add(li, b, MS.cls_goal(g), g.get("text") or "", None, g.get("id"))
            for c in _CTS.get(b) or []:
                add(li, b, dom_of_concept(c), c.get("name") or c.get("text") or "",
                    c.get("printed_page"), c["id"])
        else:
            j = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                            "outline.json"), encoding="utf-8"))
            for u in j["units"]:
                for i0, it in enumerate(u.get("items") or []):
                    nm = it.get("name") or it.get("title") or it.get("kind") or ""
                    add(li, b, MS.cls_item(it), nm, it.get("page"),
                        "chn:%s:u%s:i%d" % (b, u.get("no"), i0 + 1))
    return cells, pts


def build_en_grid(shift=0):
    """把英语 308 条单元目标摊成 (册, 域) 的格子，返回 (units, pts)。
    点是原来的 function 目标（id 不变），只是把"属于哪个单元"换成"属于哪个域"，
    所以引力边（按 id 重映射）一条都不用动。"""
    cs = json.load(open(os.path.join(ROOT, "data", "derived", "concepts.json"),
                        encoding="utf-8"))["concepts"]
    try:
        gloss = json.load(open(os.path.join(ROOT, "data", "derived", "en_gloss.json"),
                               encoding="utf-8"))["pts"]
    except Exception:
        gloss = {}
    cell_i, cells, pts = {}, [], []
    for c in cs:
        if c.get("subject") != "en" or not c.get("grade") or c.get("semester") not in ("a", "b"):
            continue
        li = build_galaxy.LIDX[(c["grade"], c["semester"])] + shift
        dom = cls_en(c)
        k = (li, dom)
        if k not in cell_i:
            cell_i[k] = len(cells)
            cells.append({"s": "en", "li": li, "nb": "en", "br": 0,
                          "name": "%s · %s" % (build_galaxy.LABEL[li - shift], EN_DOM_CN.get(dom, dom)),
                          "uid": "", "zh": "", "bid": c["book_id"], "n": 0, "ex": 0, "pr": 0,
                          "dm": dom})
        ci = cell_i[k]
        cells[ci]["n"] += 1
        nm = c.get("name") or ""
        pts.append({"u": ci, "s": "en", "nb": "en", "br": 0, "k": 0,
                    "n": nm, "p": c.get("printed_page"), "i": c["id"],
                    "ep": _EP.get(c["id"]),
                    "zh": gloss.get(c["id"], ""),
                    "cl": [x for x in (c.get("clauses") or []) if x and x != nm][:4]})
    return cells, pts


# ============ 物理 / 化学（D-240）：格 = (册, 单元)，缕 = Marble 的科学域 ============
# 为什么不像语文英语那样切成 (册, 域)：语文 18 册 × 9 域是几千条目标，切域才看得出"一条一缕"；
# 物理只有 22 个单元、化学 11 个，一个单元本来就该是一个星团（点进去看得到"这一章讲什么"），
# 排法与数学一致。缕仍按域聚，所以盘上还是一条一条的星缕，不是一整条带子。
# 域不另写一套规则：直接查 marble_sci_map.json —— marble.html「科学」面板用的同一张挂靠表，
# 盘上每缕的条数与对照页那一格逐条相等（物理 119 / 化学 80）。
SCI_MAP = os.path.join(ROOT, "data/derived/marble_sci_map.json")


def build_sci_grid(tag, books, shift=0):
    """把一科（物理 / 化学）的单元摊成星团，返回 (units, pts)。"""
    dom_of_no = json.load(open(SCI_MAP, encoding="utf-8"))["units"]
    cells, pts, ci = [], [], {}
    for b in books:
        j = json.load(open(os.path.join(ROOT, "data", "derived", tag, b,
                                        "knowledge_index.json"), encoding="utf-8"))
        g, sem = int(j["grade"]), j["semester"]
        if sem in ("a", "b"):
            li = build_galaxy.LIDX[(g, sem)] + shift
            bkl = build_galaxy.LABEL[build_galaxy.LIDX[(g, sem)]]
        else:
            # 物理九年级是"全一册"（semester == "c"）：骑在九上 / 九下之间，半径给 16.5。
            # 不劈成两半分给上下册——那等于把一个单元编成两个，和"不补假点"的口径冲突。
            li = build_galaxy.LIDX[(g, "a")] + 0.5 + shift
            bkl = "%s年级全" % build_galaxy.CN[g - 1]
        for u in j["units_detail"]:
            key = "%s:%d" % (tag, u["no"])
            dom = dom_of_no.get(key)
            if not dom:
                raise SystemExit("单元没挂 Marble domain：%s（%s %s）" % (key, b, u["name"]))
            goals = u.get("goals") or []
            ci[u["unit_id"]] = len(cells)
            cells.append({"s": tag, "li": li, "nb": tag, "br": 0,
                          "name": u["name"], "uid": u["unit_id"], "zh": "", "bid": b,
                          "bkl": bkl, "n": len(goals), "ex": 0, "pr": 0, "dm": dom})
            for gg in goals:
                pts.append({"u": ci[u["unit_id"]], "s": tag, "nb": tag, "br": 0,
                            "k": 0 if gg.get("type") == "concept" else 1,
                            "n": gg.get("text") or "", "p": None, "i": gg.get("id"),
                            "zh": "", "cl": []})
    return cells, pts


def build_cn():
    d = build_galaxy.build_payload()
    # D-241：数学两段并回一段（视图层）。数据层 subject 一直是 math，这里只把 nb 里的
    # 学段标记抹掉；小学 / 初中两个数留在 stats 里，口径行还要报。
    _mpri, _mjhs = d["stats"].get("mathPri", 0), d["stats"].get("mathJhs", 0)
    for u in d["units"]:
        if u["nb"] == "math-jhs":
            u["nb"] = "math"
    for p in d["pts"]:
        if p["nb"] == "math-jhs":
            p["nb"] = "math"
    d["stats"]["mathPri"], d["stats"]["mathJhs"] = _mpri, _mjhs
    # D-198：学前（3–5 岁）不再留空。把《3—6岁儿童学习与发展指南》抽出的 12 条概念，
    # 挂在**最里面三环**（学前 3 岁 / 4 岁 / 5 岁），人教版这根轴就成了 3–15 岁连续的。
    # 做法是整根轴往后挪 3 格（units 的 li +3），而不是在轴外另起一个小盘：
    # 时间轴只有一根，学前在最里、九下在最外，读者顺着半径读下来就是"长大"。
    # D-209：这三环原来叫「学前 3 岁 / 4 岁 / 5 岁」，是按**年龄**命名，而下面 18 环是按**册次**
    # 命名（一年级上…九年级下）—— 一根标尺上两套命名，读起来像两段拼起来的。改成幼儿园的
    # 小/中/大班（幼小／幼中／幼大），整根轴就统一成"在哪个班/哪一册"。
    # D-214：用户要求去掉"班"字，写成"幼儿园 小 / 中 / 大"（和「年级 上」一样带空格）
    PRE = [("幼儿园 小", "3–4"), ("幼儿园 中", "4–5"), ("幼儿园 大", "5–6")]
    SH = len(PRE)
    for u in d["units"]:
        u["li"] += SH
    d["books"] = [{"label": l, "age": a, "pre": 1} for l, a in PRE] + d["books"]
    # 册次写法：「一年级上」→「一年级 上」，学期和年级拆成两个词，标尺上下 18 格左右对齐成一列
    for b in d["books"]:
        b["label"] = re.sub(r"^(.+?级)([上下])$", r"\1 \2", b["label"])
    # 旋臂（12 条过程能力）的 per 是以"册次序号"为键的，跟着挪
    for b in d["bridges"]:
        b["per"] = {str(int(k) + SH): v for k, v in b["per"].items()}
    d["preBooks"] = SH

    # D-236：语文从「(册, 单元)」换成「(册, 域)」。替换前先把学前引力边翻成 id 对——
    # 那些边是按 d["pts"] 的下标写的，语文点一换，下标就全错位了。
    # D-238：英语同样换成「(册, 域)」，一起替换；英语的种子边也是按下标写的，同样靠 id 对翻。
    _uchn, _pchn = build_chn_grid(SH)
    _uen, _pen = build_en_grid(SH)
    # D-240：物理 / 化学。格按单元，缕按 Marble 科学域（见 build_sci_grid）
    _uchy, _pphy = build_sci_grid("phy", MS.PHY_BOOKS, SH)
    _uchm, _pchm = build_sci_grid("chem", MS.CHEM_BOOKS, SH)
    _pre_ids = [[d["pts"][e[0]].get("i"), d["pts"][e[1]].get("i"), e[2]] for e in d["pre"]]
    _U, _old2new = [], {}
    for i, u in enumerate(d["units"]):
        if u["nb"] in ("chn", "en"):
            continue
        _old2new[i] = len(_U)
        _U.append(u)
    _base = len(_U)
    _U.extend(_uchn)
    _base_en = len(_U)
    _U.extend(_uen)
    _base_phy = len(_U)
    _U.extend(_uchy)
    _base_chm = len(_U)
    _U.extend(_uchm)
    _P = []
    for p in d["pts"]:
        if p["nb"] in ("chn", "en"):
            continue
        q = dict(p)
        q["u"] = _old2new[p["u"]]
        _P.append(q)
    for p in _pchn:
        q = dict(p)
        q["u"] = _base + q["u"]
        _P.append(q)
    for p in _pen:
        q = dict(p)
        q["u"] = _base_en + q["u"]
        _P.append(q)
    for p in _pphy:
        q = dict(p)
        q["u"] = _base_phy + q["u"]
        _P.append(q)
    for p in _pchm:
        q = dict(p)
        q["u"] = _base_chm + q["u"]
        _P.append(q)
    d["units"], d["pts"] = _U, _P
    d["stats"] = dict(d["stats"])
    d["stats"]["chn"] = len(_pchn)
    d["stats"]["en"] = len(_pen)
    d["stats"]["phy"] = len(_pphy)
    d["stats"]["chem"] = len(_pchm)
    d["stats"]["pts"] = len(_P)
    d["stats"]["units"] = len(_U)

    U, P = d["units"], d["pts"]
    # P6b：approved 多归属映射只在构建期读取；candidate/rejected 不进入 payload。
    known_meta = {}
    for p in P:
        if p.get("i"):
            _u = U[p["u"]]
            known_meta[p["i"]] = {
                "subject": p.get("s"),
                "book_id": _u.get("bid"),
                "unit_id": _u.get("uid", ""),
            }
    multi_stats = load_approved_multi_attribution(MATH_MULTI_ATTR, known_meta, "math")
    # P6c：只有存在 approved 归属时才把册/单元标签表放进 payload，避免无数据时扩大静态产物。
    multi_stats["bid_labels"] = {}
    multi_stats["unit_labels"] = {}
    if multi_stats["affected_points"]:
        for u in U:
            if multi_stats.get("subject") and u.get("s") != multi_stats["subject"]:
                continue
            bid = u.get("bid")
            if bid:
                try:
                    book_label = d["books"][int(u.get("li"))]["label"]
                except (TypeError, ValueError, IndexError):
                    book_label = bid
                multi_stats["bid_labels"].setdefault(bid, book_label)
            uid = u.get("uid")
            if uid:
                multi_stats["unit_labels"].setdefault(uid, u.get("zh") or u.get("name") or uid)
    NB = NEB_ORDER
    nbook = len(d["books"])                       # 18 册 + 学前 3 环 = 21
    dr = (OUTER - R0) / (nbook - 1)               # 环距随册数自适应，与模板 g.dr 同一公式
    jit = dr * 0.09                               # 抖动按环距缩放，18 环时不至于骑到隔壁环上

    GAP = 0.085
    cnt = {k: sum(1 for p in P if p["nb"] == k) for k in NB}
    wsum = sum(math.sqrt(v) for v in cnt.values()) or 1
    # 扇区角宽按 sqrt(星点数)：小学 225 / 初中 197 几乎等量，四等分会把语英挤成细条
    sweep = math.pi * 2 - GAP * len(NB)
    sec, acc = {}, 0.0
    for k, key in enumerate(NB):
        span = sweep * math.sqrt(cnt[key]) / wsum
        sec[key] = (acc + GAP * k + GAP * 0.5, span)
        acc += span

    order = sorted(range(len(U)), key=lambda i: (U[i]["li"], U[i]["bid"] + U[i]["name"]))
    cells, u2c, bands = [], {}, []
    for k, key in enumerate(NB):
        a0s, span = sec[key]
        lst = [i for i in order if U[i]["nb"] == key]
        if not lst:
            continue
        # ---- 数学两朵云：先按知识域切"缕"，缕内再按册次往外走 ----
        # 为什么要分：Marble 盘每个 domain 一条竖向星缕（它的 cell=(域,起始年龄)），
        # 我方原来只有 (册, 单元) 一个维度，整条扇区被单元均匀铺满，看上去就是一整条带子。
        # 域取 marble_map.json 的映射（教材 23 个主题 → Marble 11 个 domain），
        # 这样两盘的"一缕"指同一件事，不是各切各的。
        dgroups = None
        # D-240：物理 / 化学也按域分缕——它们的缕就是 Marble 科学那 4 / 3 个域
        if U[lst[0]]["s"] in ("math", "chn", "en", "phy", "chem"):
            buckets = collections.OrderedDict()
            for i in lst:
                buckets.setdefault(dom_of(U[i]), []).append(i)
            # D-241：缕序固定按域表排（数学 12 域 + 综合与实践垫底），不再按「最早册 + 点数」——
            # 只有这样小学段与初中段的同一个域才落在同一条角上，一条缕才真的是「一个域长大」
            dgroups = sorted(buckets.items(), key=lambda kv: (dom_rank(kv[0]), kv[0]))
            wsum_d = sum(math.sqrt(sum(max(U[i]["n"], 0.06) for i in v)) for _, v in dgroups) or 1
            d_spans, cur_d = [], a0s
            for dom, v in dgroups:
                dw = span * math.sqrt(sum(max(U[i]["n"], 0.06) for i in v)) / wsum_d
                lis_v = [U[i]["li"] for i in v]
                d_spans.append((dom, v, cur_d, max(dw * 0.94, 0.004),
                                min(lis_v), max(lis_v)))
                cur_d += dw
        else:
            lis_v = [U[i]["li"] for i in lst]
            d_spans = [(None, lst, a0s, span, min(lis_v), max(lis_v))]

        for dom, dlst, d0, dw, li0, li1 in d_spans:
            # 无论文、英语还是数学的缕，都只占分配宽度的 46%：剩下的一半是缕间空档。
            # 不这样的话 11 个域首尾相接还是一整条带子；Marble 那边看着是"一缕一缕"，
            # 靠的正是缕与缕之间那段暗。
            BAND = 0.46
            band = dw * BAND
            # 权重用星点数：259 个单元里有 121 个是活动页/复习页（0 个知识点），
            # 一视同仁给 1 会把整条扇区吃掉一半，真正的知识缕被压成细缝
            tt = sum(max(U[i]["n"], 0.06) for i in dlst) or 1
            cur = d0 + (dw - band) / 2
            for i in dlst:
                w = band * max(U[i]["n"], 0.06) / tt
                u = U[i]
                r_nom = R0 + u["li"] * dr
                # 大星云随半径外旋，斜率与 Marble 一致；角度用标称半径，不被星点抖动带偏。
                a = cur + w * 0.94 / 2 + TW_R * (r_nom - R0)
                r = r_nom + (h(i * 3.3) - 0.5) * jit
                u2c[i] = len(cells)               # 单元序号 ≠ 星团序号：星团是按 (册, 名) 排的
                cells.append({
                    "x": math.cos(a) * r, "y": (h(i * 7.7) - 0.5) * DEP, "z": math.sin(a) * r,
                    "r": r, "a": a, "li": u["li"], "w": k, "br": u.get("br", 0),
                    # 团半径上限：原来 62*2.35=146px，外圈一册里十几个团叠在一起就把旋臂糊成亮条
                    # （D-199 实测：p99 94、局部亮点 320，Marble 是 78 / 912）。收到 70px 和 Marble 对齐
                    "fr": min(max(max(w * r, 8) * 0.62, 16), 29.8) * 2.35,
                    "nm": u.get("zh") or u["name"], "nmEn": u["name"] if u.get("zh") else "",
                    # D-240：物理九年级"全一册"的 li 是 16.5（骑两环），不能拿它去索引 books，
                    # 所以 cell 自带册标签（bkl）时优先用它
                    "bk": u.get("bkl") or d["books"][int(u["li"])]["label"], "n": u["n"], "pt": [],
                    "dm": dom_label(dom, key) if dom else "",
                })
                cur += w
            # 臂雾带：只记几何，画不画是前端的事。角度比星缕本身宽 22%（雾要往外洇），
            # 半径只覆盖这一缕真的有的册次——不按整盘铺满，否则 11 条雾会糊成一整片
            if dom:
                pad = dw * 0.22
                bands.append({"w": k, "dm": dom_label(dom, key),
                              "a0": round(d0 + (dw - band) / 2 - pad, 4),
                              "a1": round(d0 + (dw + band) / 2 + pad, 4),
                              "l0": li0, "l1": li1})
    # ---- 学前 12 条《指南》概念（D-198）：最里面三环，落在小学数学那条扇区里 ----
    # 不是另起一排"学前点"，而是给小学数学这条云从 3 岁起就有的头：
    # 环＝年龄段（3~4 / 4~5 / 5~6），角＝小学数学扇区内一段，环内按罩住的条目多少排。
    pre_cells = []
    _conc = json.load(io.open(CONC, encoding="utf-8"))["concepts"] if os.path.exists(CONC) else []
    _a0m, _spanm = sec["math"]
    _by_ring = collections.OrderedDict()
    for c in _conc:
        ring = max(0, min(SH - 1, int(c["age"][0]) - 3))
        _by_ring.setdefault(ring, []).append(c)
    for ring, lst in sorted(_by_ring.items()):
        lst.sort(key=lambda c: (-len(c["marbles"]), c["name"]))
        band = _spanm * 0.80
        w = band / max(len(lst), 1)
        cur = _a0m + _spanm * 0.10
        for j, c in enumerate(lst):
            r = R0 + ring * dr
            a = cur + w * 0.5 + TW_R * (r - R0)
            pre_cells.append(({
                "x": round(math.cos(a) * r, 2), "y": 0.0, "z": round(math.sin(a) * r, 2),
                "r": r, "a": a, "li": ring, "w": 0, "br": 0,
                # 学前团刻意做小：内圈半径只有 96–146，团大了会糊成一圈亮环，
                # 也会和同角度的"一年级上"星团骑到一起（第一版给 15，实测整片看不见，改 30）
                "fr": 30.0,
                "nm": c["name"], "nmEn": "", "n": len(c["marbles"]), "pt": [],
                "bk": d["books"][ring]["label"], "dm": "", "pre": 1,
            }, c))
    cells.extend(c0 for c0, _ in pre_cells)

    # 单元 → 点（保持主图那套"按星型分圈"的散布）
    cell_pts = [[] for _ in cells]
    for pi, p in enumerate(P):
        cell_pts[u2c[p["u"]]].append(pi)
    pts = []
    for ci, c in enumerate(cells):
        arr = cell_pts[ci]
        n = len(arr)
        if not n:
            continue
        R = max(c["fr"] * 0.72, 7)
        byk = [[], [], []]
        for pi in arr:
            byk[P[pi]["k"]].append(pi)
        for kk, a2 in enumerate(byk):
            for j, pi in enumerate(a2):
                ang = h(pi) * 6.28 if len(a2) == 1 else (j / len(a2)) * 6.283 + h(pi * 1.7) * 0.5
                rr = R * (0.34 + 0.66 * math.sqrt((j + 0.6) / len(a2))) * (0.72 + 0.42 * h(pi * 2.9))
                _u = P[pi].get("u")
                _unit = U[_u] if isinstance(_u, int) and 0 <= _u < len(U) else None
                _bids = reserve_bids(P[pi], _unit)
                _bids = apply_approved_bids(multi_stats["attributions"], P[pi].get("i"), _bids)
                pts.append({"c": ci, "ox": math.cos(ang) * rr, "oz": math.sin(ang) * rr,
                    "oy": (h(pi * 5.1) - 0.5) * 4, "n": P[pi]["n"],
                    "zh": P[pi].get("zh", ""),
                    "k": P[pi]["k"], "w": NB.index(P[pi]["nb"]), "br": P[pi].get("br", 0),
                    "f": 0, "cov": 0, "id": P[pi].get("i"), "s": P[pi]["s"],
                    "p": P[pi].get("p"), "u": c["nm"], "bk": c["bk"],
                    "ep": P[pi].get("ep"),
                    "bids": _bids})
    # 学前概念各落一颗恒星（k=0 概念）：团里只有它一颗，飞进去看到的就是"这一条概念"
    _cbase = len(cells) - len(pre_cells)
    for j, (c0, c) in enumerate(pre_cells):
        pts.append({
            "c": _cbase + j, "ox": 0.0, "oz": 0.0, "oy": 0.0,
            "n": "%d 条指南" % len(c["marbles"]),
            "zh": c["name"], "k": 0, "w": 0, "br": 0, "f": 0,
            "id": "pre6-" + c["key"], "s": "pre6", "p": None, "cov": 0,
            "u": c["name"], "bk": c0["bk"], "bids": [],
            "quote": c.get("quote", ""), "target": c.get("target", ""),
        })

    # 引力：主图的 pre 是按主图 pts 下标写的，这里按 id 重新映射到 pair 的下标
    # （D-236：id 对已在替换语文点之前翻好，见 _pre_ids）
    ix = {p["id"]: i for i, p in enumerate(pts) if p.get("id")}
    edges, miss = [], 0
    for ida, idb, hh in _pre_ids:
        ia, ib = ix.get(ida), ix.get(idb)
        if ia is None or ib is None:
            miss += 1
            continue
        edges.append([ia, ib, hh])

    # ---- D-342：图卡的引力必须与册页同源 ----
    # 上面这条路只覆盖「主图 pre 里能按 id 翻回来」的边，实测只有数学 + 英语（865 条）：
    #   ① 语文点在这张图上换了 id（小学语文是 ug.chn-<册>.u<单元>.<序>），主图的 c:chn-... 一条都对不上；
    #   ② 物理 / 化学根本不在主图里（build_sci_grid 才把它们摊进来），45 条边连机会都没有。
    # 册页上的「先会 / 解锁」早就按 clean 图算，图页却是另一套数字——同一个事实两个入口。
    # 所以这里把 clean 图（闸门洗过、与册页同一份）按 id 再并一遍，缺的补上，重复的不加。
    _CLN = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
    _RX_CHN = re.compile(r"^c:(chn-g\d[ab])-u(\d+)-i(\d+)$")

    def _pid(x):
        """先按原 id 认；认不出再走语文别名（目标层与知识点层同号的历史遗留）。"""
        if x in ix:
            return x
        m = _RX_CHN.match(x or "")
        return "ug.%s.u%s.%s" % (m.group(1), m.group(2), m.group(3)) if m else x

    _have = {(ia, ib) for ia, ib, _ in edges}
    cln_added = cln_dup = cln_miss = 0
    if os.path.exists(_CLN):
        for e in json.load(open(_CLN, encoding="utf-8"))["edges"]:
            ia, ib = ix.get(_pid(e["a"])), ix.get(_pid(e["b"]))
            if ia is None or ib is None:
                cln_miss += 1
                continue
            if (ia, ib) in _have:
                cln_dup += 1
                continue
            _have.add((ia, ib))
            edges.append([ia, ib, 1 if e["w"] == "hard" else 0])
            cln_added += 1
    print("引力：主图 %d 条（按 id 回接 %d 失败）· clean 图补 %d 条（重复 %d / 端点不在图上 %d）"
          % (len(edges) - cln_added, miss, cln_added, cln_dup, cln_miss))

    # ---- 单元 → 单元 的引力（D-309）----
    # 点边是点对点的，星团卡片却要回答「这一团先会哪个团、解锁哪个团」。
    # 这里把跨团点边聚合到 cells 的 cp（先会）/ co（解锁）上：同一对团只记一行，
    # 强度取最强（hard 盖 soft），并留一条代表边，卡片可以点进去看那一对点。
    for c in cells:
        c.setdefault("cp", [])
        c.setdefault("co", [])
    _agg = {}
    for ia, ib, hh in edges:
        ca, cb = pts[ia]["c"], pts[ib]["c"]
        if ca == cb or ca >= len(cells) or cb >= len(cells):
            continue
        # 一条点边只产生一个方向：上游团 ca → 下游团 cb。
        # 早先这里写了双向循环，cp 与 co 于是互为镜像、每团看着都"有两个团先会又解锁同样两个团"，是错的。
        key = (ca, cb)
        cur = _agg.get(key)
        if cur is None:
            _agg[key] = {"c": cb, "n": 1, "w": hh, "pa": ia, "pb": ib}
        else:
            cur["n"] += 1
            if hh > cur["w"]:                      # 强度取最强
                cur["w"] = hh
                cur["pa"], cur["pb"] = ia, ib
    for (ci, di), v in _agg.items():
        v["w"] = int(v["w"])
        cells[ci]["co"].append(dict(v))                # 我 → 下游（解锁）：c = 下游团
        cells[di]["cp"].append(dict(v, c=ci))          # 上游 → 我（先会）：c = 上游团
    for c in cells:
        c["cp"].sort(key=lambda x: (-x["w"], -x["n"]))
        c["co"].sort(key=lambda x: (-x["w"], -x["n"]))

    # ---- 旋臂：12 条过程能力 × 册（原"星桥"）。数据只到"册"，所以画"穿过哪几环、多粗"，
    #      并且**只落在小学数学扇区里**——这 12 条能力是从小学 12 册数学 PDF 逐页数句式得到的，
    #      初中六册没做过这套句式统计，所以旋臂不外推到 12 环以外（不外推 = 不编）
    a0m, spanm = sec["math"]
    lo, hi = a0m + spanm * 0.07, a0m + spanm * 0.93
    arms = []
    bl = d["bridges"]
    for j, b in enumerate(bl):
        per = {int(k): v for k, v in b["per"].items()}
        lis = sorted(per)
        if not lis:
            continue
        base = lo + (hi - lo) * (j + 0.5) / len(bl)
        tw = (h(j * 3.7) - 0.5) * 0.022          # 轻微旋进/旋出，12 条别排成梳子
        p3 = []
        for li in range(lis[0], lis[-1] + 1):
            a2 = min(max(base + tw * (li - lis[0]), a0m + spanm * 0.04), a0m + spanm * 0.96)
            r = R0 + li * dr
            p3.append([round(math.cos(a2) * r, 1),
                       round((h(j * 9.1 + li) - 0.5) * DEP * 0.5, 1),
                       round(math.sin(a2) * r, 1), per.get(li, 0), li])
        arms.append({"k": b["k"], "name": b["name"], "n": max(per.values()),
                     "tot": b.get("total", 0), "p": p3})

    # ---- 递进星桥：主题链（原"星轨"）→ pair 的星团序列，按册次排 ----
    helix = []
    for ch in d["chains"]:
        cis = sorted({u2c[u] for u in ch["us"] if u in u2c},
                     key=lambda i: (cells[i]["li"], cells[i]["a"]))
        if len(cis) >= 2:
            helix.append({"name": ch["name"], "c": cis})

    # 大星云的扇区几何：臂雾、星云筛选、面包屑都要用它
    secs = [{"w": k, "a0": round(sec[s][0], 4), "a1": round(sec[s][0] + sec[s][1], 4)}
            for k, s in enumerate(NB) if cnt[s]]

    return d, cells, pts, edges, miss, arms, helix, secs, bands, multi_stats


# ============ Marble 侧：科目扇区 → 归并的旋臂 → 域×年龄星团 ============
def build_mb():
    # D-321：把高中扩展层并进来（mtx_ 条目与 mt_ 同 schema、同 12 域）
    d = build_marble_galaxy.build_payload(with_hs=True)
    C, P = d["cells"], d["pts"]
    GAP, AGAP, TW = 0.17, 0.085, 0.072
    nsub = len(d["subj"])
    # D-227：四科以后扇区按条目数分，不按科目数均分。
    # 科学 560 条、历史 122 条，均分会让历史那片空着、科学那片挤成一团——
    # 扇区宽度本身就是「这一科有多少东西」的一个读数，不该抹平。
    tot = sum(s["n"] for s in d["subj"]) or 1
    sweep = math.pi * 2 - GAP * nsub
    secs, cur0 = [], 0.0
    for s in d["subj"]:
        span = sweep * s["n"] / float(tot)
        secs.append((cur0, span))
        cur0 += span + GAP
    arms = []
    for si in range(nsub):
        base, span = secs[si]
        mp = {}
        for c in C:
            if c["s"] != si:
                continue
            e = mp.setdefault(c["ar"], {"ar": c["ar"], "name": c["am"], "n": 0})
            e["n"] += c["n"]
        lst = sorted(mp.values(), key=lambda x: x["ar"])
        tt = sum(x["n"] for x in lst) or 1
        usable = span - AGAP * (len(lst) - 1)
        cur = base
        for a in lst:
            w = usable * a["n"] / tt
            a.update(si=si, a0=cur, a1=cur + w * 0.96, mid=cur + w * 0.48)
            arms.append(a)
            cur += w + AGAP
    dom = {}
    for c in C:
        key = (c["s"], c["d"])
        if key not in dom:
            arm = next(a for a in arms if a["si"] == c["s"] and a["ar"] == c["ar"])
            w = (arm["a1"] - arm["a0"]) / max(c["dn"], 1)
            a0 = arm["a0"] + w * c["dr"]
            dom[key] = (a0 + w * 0.45, w * 0.9)
    cells = []
    for i, c in enumerate(C):
        mid, dw = dom[(c["s"], c["d"])]
        li = c["ag"] - 3
        a = mid + li * TW
        r = R0 + li * DR_MB + (h(i * 3.3) - 0.5) * 7
        cells.append({"x": math.cos(a) * r, "y": (h(i * 7.7) - 0.5) * DEP, "z": math.sin(a) * r,
                      "r": r, "a": a, "li": li, "w": c["s"],
                      "fr": min(max(dw * r * 0.52, 9), 26) * 1.65,
                      "nm": c["dc"] + " · " + str(c["ag"]) + " 岁", "bk": str(c["ag"]) + " 岁",
                      "n": c["n"], "pt": [], "ag": c["ag"]})
    # 臂雾带（与人教版同一套结构）：Marble 的一"缕"就是 (科目, domain)，
    # 角度取该 domain 分到的扇区、半径只铺它真有的年龄圈。
    # 人教版那边按"教材主题→domain"切缕，两边逐条可对：同一个 domain 在两盘里都是同一条雾。
    bands = []
    for key, (mid, dw) in dom.items():
        s_, d_ = key
        grp = [c for c in C if c["s"] == s_ and c["d"] == d_]
        if not grp:
            continue
        pad = dw * 0.22
        ages = [c["ag"] for c in grp]
        bands.append({"w": s_, "dm": grp[0]["dc"],
                      "a0": round(mid - dw / 2 - pad, 4), "a1": round(mid + dw / 2 + pad, 4),
                      "l0": min(ages) - 3, "l1": max(ages) - 3})

    # 点的偏心（沿用 Marble 页那套按类型分圈）
    by = [[] for _ in cells]
    for pi, p in enumerate(P):
        by[p["c"]].append(pi)
    pts = []
    for ci, arr in enumerate(by):
        if not arr:
            continue
        cc = cells[ci]
        R = max(cc["fr"] * 0.62, 5)
        byt = [[] for _ in range(5)]
        for pi in arr:
            byt[P[pi]["t"]].append(pi)
        for tt2, a2 in enumerate(byt):
            for j, pi in enumerate(a2):
                ang = h(pi) * 6.28 if len(a2) == 1 else (j / len(a2)) * 6.283 + h(pi * 1.7) * 0.5
                rr = R * (0.32 + 0.68 * math.sqrt((j + 0.7) / len(a2))) * (0.75 + 0.4 * h(pi * 2.9))
                pts.append({"c": ci, "ox": math.cos(ang) * rr, "oz": math.sin(ang) * rr,
                            "oy": (h(pi * 5.1) - 0.5) * 4, "n": P[pi]["n"],
                            "k": 0 if P[pi]["t"] == 0 else 1, "w": P[pi]["s"],
                            "cv": P[pi]["cv"], "f": 0, "cov": 0, "id": P[pi]["id"], "s": None,
                            "t": P[pi]["t"], "a1": P[pi]["a1"], "a2": P[pi]["a2"],
                            "u": cc["nm"], "bk": cc["bk"], "bids": reserve_bids(P[pi])})
                # D-321：扩展层来的点单独带一个 hs=1，卡片与提示要写清"自建、非上游"
                if str(P[pi]["id"]).startswith("mtx_"):
                    pts[-1]["hs"] = 1
    # 引力：内部先修边（md 上是 [先会, 解锁, 硬/软]），另加跨科目星桥
    pid = {p["id"]: i for i, p in enumerate(pts)}
    mid = [p["id"] for p in d["pts"]]
    edges = []
    for e in d["edges"]:
        ia, ib = pid.get(mid[e[0]]), pid.get(mid[e[1]])
        if ia is None or ib is None:
            continue
        edges.append([ia, ib, e[2]])
    xedges = []
    for x in d["xedges"]:
        i = pid.get(mid[x["a"]])
        if i is None:
            continue
        xedges.append({"a": i, "dir": x["dir"], "s": x["s"], "n": x["n"], "r": x["r"]})
    secs = []
    for si in range(nsub):
        aa = [a for a in arms if a["si"] == si]
        secs.append({"w": si, "a0": round(min(a["a0"] for a in aa), 4),
                     "a1": round(max(a["a1"] for a in aa), 4)})
    return d, cells, pts, edges, xedges, secs, bands


def main():
    dcn, ccn, pcn, ecn, miss_cn, arms, helix, secs_cn, bands_cn, multi_cn = build_cn()
    dmb, cmb, pmb, emb, xmb, secs_mb, bands_mb = build_mb()

    # ---- 孤星判定 ----
    cov = json.load(io.open(COV, encoding="utf-8"))
    rows = [it for D in cov["domains"] for it in D["items"]]
    # 学前有（strong/part）且教材「无」的 Marble id：教材不编、中国学前指南有目标，不算缺口。
    # 教材「形有」的那 16 条不进来——它们在教材里有内容，只是我们没抽成概念，
    # 那仍然是我们自己的洞，标成"学前有"会把洞藏起来。
    gd = json.load(io.open(GUIDE, encoding="utf-8"))
    _st = {r["id"]: r.get("state") for r in rows}
    gmap = {r["id"]: r for r in gd["items"]
            if r["verdict"] in ("strong", "part") and _st.get(r["id"]) == "none"}
    has_ids, un_ids, all_rows = set(), set(), set()
    for r in rows:
        all_rows.add(r["id"])
        if r.get("state") == "has":
            has_ids.add(r["id"])
            for o in r.get("ours") or []:
                un_ids.add(o)
    # 我方：数学点里没有 Marble 对应的（活动/复习页不算"独有知识"，只标概念与技能）
    own_only = 0
    for p in pcn:
        if p["s"] != "math":
            continue
        if p["id"] in un_ids:
            continue
        p["cov"] = 1 if p["k"] in (0, 1) else 0   # 1=教材独有；f 是运行时展开因子，不能复用
        own_only += p["cov"]
    # 他们：只在判定表里有的（= 数学 514）；form 有形无概念 / none 不编不教
    # 英语 327 条没有对照表，不参与"独有"判定，否则会把整片英语星云错标成孤星
    # f=3 = 学前有：教材不编，但《3—6岁指南》数学认知有目标 —— 不算"他们独有"的缺口，
    # 单独一种环，免得读者把这 4 条当成我们漏了的东西（口径同 marble-cover 第四态）
    their_only = pre_only = 0
    for p in pmb:
        if p["id"] in all_rows and p["id"] not in has_ids:
            if p["id"] in gmap:
                p["cov"] = 3
                pre_only += 1
            else:
                p["cov"] = 2
                their_only += 1

    # 两朵盘的口径行要同构：都写"各科多少条"，不写"3 科"这种只有一边成立的话
    st = dcn["stats"]
    # D-190：数学分小学/初中报数，借湘教的单列——这样"人教版自己编了多少"和"中国侧有没有这块"
    # 是两个数，不混成一个
    _cnconc = json.load(io.open(CONC, encoding="utf-8"))["concepts"] if os.path.exists(CONC) else []
    # 英语的"域数"按真的出了几缕数，不按 EN_DOM_CN 有几项数（有几项根本是 0 条）
    # 口径：数 units（带 bid/dm），不数 cells —— cells 是渲染层对象，没有 bid 字段，
    # 早先从 cells 数出来恒为 0（页面上"英语 308（0 域）"就是这么来的）
    def _dom_count(prefix):
        return len({u.get("dm") for u in dcn["units"]
                    if (u.get("bid") or "").startswith(prefix) and u.get("dm")})

    _en_doms = _dom_count("en-")
    # D-240：语文原来这里硬写 9 域，实际只出了 8 缕（拼写·词形 0 条，不出缕）——
    # 一并改实算，与英语 / 物理 / 化学同一把尺子
    _chn_doms = _dom_count("chn-")
    # D-240：物理 / 化学同法
    _phy_doms = _dom_count("phy-")
    _chm_doms = _dom_count("chem-")
    cn_sub = ("幼儿园 %d 条《指南》%d 环（小/中/大） · 数学 %d（小学 %d + 初中 %d，借湘教 %d，%d 域）"
              "· 语文 %d（%d 域）· 英语 %d（%d 域）· 物理 %d（%d 域）· 化学 %d（%d 域）· %d 册" % (
                  len(_cnconc), dcn.get("preBooks", 0),
                  st["mathPri"] + st["mathJhs"], st["mathPri"], st["mathJhs"], st["borrowed"],
                  len({b["dm"] for b in bands_cn if b["w"] == 0 and b["dm"]}),
                  st["chn"], _chn_doms,
                  st["en"], _en_doms,
                  st.get("phy", 0), _phy_doms, st.get("chem", 0), _chm_doms,
                  len(dcn["books"]) - dcn.get("preBooks", 0)))
    mb_sub = (" + ".join("%s %d" % (s["cn"], s["n"]) for s in dmb["subj"])
              + " · 外部对照")

    # D-321：右盘现在是 3–18 岁 16 环。起点年龄到 17 岁（扩展层 G12），18 岁只有上界，
    # 所以最后一环照刻度画虚线、不落星 —— 环数从 2 环降到 1 环。
    _starts = {int(p["a1"]) for p in pmb if p.get("a1") is not None}
    _ring_n = MB_A1 - MB_A0 + 1
    _star_rings = len([a for a in range(MB_A0, MB_A1 + 1) if a in _starts])
    _ghost = _ring_n - _star_rings
    mb_axis = ("星环 = 起点年龄 %d–%d 岁（%d 环有星）· %s = 上界"
               % (MB_A0, MB_A1, _star_rings,
                  "最外一环虚线" if _ghost == 1 else "外 %d 环虚线" % _ghost))
    _hs = [p for p in pmb if str(p["id"]).startswith("mtx_")]
    # 扩展层的归属不写进 sub 行：这一行在 1440 宽下已经顶到两盘中间，再长就压字。
    # 归属交给图例的「高中扩展层 77 条（自建 · 非上游）」+ 暖色刻度 + 星点卡片。
    # 人教版这根轴上"册次"和"起始年龄"是一一对应的（见 data/derived/grade_age.json），
    # 所以轴名把两件事一起写出来——右盘只有年龄，两盘才读得成同一把尺
    cn_ages = [b["age"] for b in dcn["books"] if b.get("age")]
    cn_axis = ("星环 = 起始年龄（%s–%s 岁）· 幼儿园 %d 环 + 18 册"
               % (cn_ages[0].split("–")[0], cn_ages[-1].split("–")[-1], dcn.get("preBooks", 0))
               ) if cn_ages else "星环 = 册次（18 环）"

    # 每盘自己的引力清点：缺口要写成 0，而不是让读者在图上找不到就当没有
    def grav_of(edges, npts, xedges):
        deg, strong = set(), 0
        for a, b, h in edges:
            deg.add(a); deg.add(b)
            strong += 1 if h else 0
        return {"n": len(edges), "strong": strong, "weak": len(edges) - strong,
                "x": len(xedges), "pts": len(deg), "tot": npts}

    gal = [
        # 盘名去掉"小学"：这一盘现在装的是人教版小学 12 册 + 初中 6 册，体系还是"人教版"，
        # 学段交给大星云表达（D-190）。名字里留"小学"就成了名实不符
        {"k": "cn", "title": "星系·人教版", "sub": cn_sub,
         "axis": cn_axis, "side": -1, "enter": "_legacy/map3d.html",
         "kinds": ["恒星 · 概念", "行星 · 技能", "小行星 · 知识点"],
         # 小学数学与初中数学同属冷色，但初中那条往紫里偏一档：
         # 纯靠深浅分，星点是叠加发光的，深蓝会被读成"点更淡"，反而像数据更少
         # 色相与另外三张星图（map3d.html / dna / cone）保持一致：只压亮度，不改颜色。
         # 一开始试过把 #7fb2ff 换成 #6ea3ea，观感是够了，但四张图里这一张的语文橙、英语青
         # 就和别处不是一个色号——同一套科目不该有两种颜色。
         # D-240：物理 / 化学各一色。选色避开已有四色（蓝 / 紫 / 橙 / 青绿）与
         # Marble 盘的科目色，物理取琥珀、化学取砖红——两张都是暗底上的暖色，
         # 与"初中段"那圈放在一起时按色相就能分开，不必靠明度
         # D-241：数学合成一条扇区，所以只剩 5 色。原来那抹紫（初中数学）随合并退场：
         # 学段现在由半径表达（内圈小学、外圈初中），不用两种颜色分两朵云。
         "palette": [{"c": "#7fb2ff", "rgb": [127, 178, 255]},
                     {"c": "#ffa15c", "rgb": [255, 161, 92]},
                     {"c": "#45c8a8", "rgb": [69, 200, 168]},
                     {"c": "#ffd166", "rgb": [255, 209, 102]},
                     {"c": "#e2605c", "rgb": [226, 96, 92]}],
         # 亮度：人教版星点密（752 颗常有七八颗叠在一小片），"lighter" 叠加后整条旋臂会糊亮；
         # Marble 841 颗散得开、颜色也浅。0.58 与 coreK 0.50 是两盘并排后按截图亮度的实测值
         # （取盘面区域的平均亮度与 99 分位对齐，不是凭眼睛调）。
         "gain": 0.68,
         # 星点中心那团白：只压白芯，不压周围，暗处不会跟着变黑
         # D-199：0.56 是为了配合原来的大团雾，雾收小之后白芯可以放回来，
         # 否则整盘"没有亮点"（p99.9 137，Marble 175）。0.90 是朝 Marble 靠的第一步
         "coreK": 0.90,
         # 团雾底噪：0.42 → 0.28（模板 drawFog 的 CF），两边各有各的值
         "cellFog": 0.28,
         # 21 环抽稀成 7 条线（模板 drawRings 的 step）：抽的是线，刻度与点击仍是 21 环
         "ringStep": 3,
         # 大星云臂雾按半径外旋；数值与 Marble 星团的 dθ/dr 相同（见 TW_R）
         "twist": TW_R,
"ruler": [b["label"] for b in dcn["books"]], "cells": ccn, "pts": pcn,
         "edges": ecn, "arms": arms, "helix": helix, "sec": secs_cn, "bands": bands_cn,
         "grav": grav_of(ecn, len(pcn),
                         [(a, b, h) for a, b, h in ecn if pcn[a]["w"] != pcn[b]["w"]]),
         "age": [b.get("age", "") for b in dcn["books"]],
         "pre": dcn.get("preBooks", 0),
         "subj": [{"w": k, "name": NEB_NAME[s]} for k, s in enumerate(NEB_ORDER)],
         **({"bidLabels": multi_cn["bid_labels"], "uidLabels": multi_cn["unit_labels"]}
            if multi_cn["affected_points"] else {})},
        {"k": "mb", "title": "星系·海外版", "sub": mb_sub,
         "axis": mb_axis, "side": 1, "enter": "_legacy/map3d-marble.html",
         # D-321：3–18 岁 16 环，起点止于 17 岁，18 岁那一环只标上界（虚线画，不落星、不可点）
         "ghost": _ghost,
         # 类型词统一：同一颗"行星"在两盘上必须同一个词（人教版那盘一直是「技能」）。
         # Marble 的 PROCEDURAL 直译成「程序」在中文课标语境里读不通（程序 = 计算机程序），
         # 教育学正名是「程序性知识」，但图例是短标签，取「技能」；正名只在文档里写。
         "kinds": ["恒星 · 概念", "行星 · 技能", "小行星 · 表征",
                   "星云气 · META", "小行星 · 语言"],
         # D-227：调色板按科目表生成，不手写。原来这里硬写两个颜色，
         # 加进科学 / 历史以后 palette[2]/[3] 是 undefined，drawStars 里
         # g.palette[p.w].rgb 直接抛错、被 frame 的 try/catch 吞掉，
         # 而 save() 之后漏掉的 "lighter" 留在上下文里 → 每帧叠加，整盘白成一片。
         "palette": [{"c": s["c"], "rgb": s["rgb"]} for s in dmb["subj"]],
         # 加了臂雾带之后整体会亮一点，回压 5% 保持原来的观感
         "gain": 1.0,
         # 雾的单独系数：Marble 的点稀，同样的雾在它那盘上会盖过星点
         "fogK": 0.50,
         "ruler": [str(a) + " 岁" for a in range(MB_A0, MB_A1 + 1)], "cells": cmb, "pts": pmb,
         # D-321：14–18 岁这几环的刻度用暖色（模板按 hsRings 上色），提示"这一段不是上游编的"
         "hsRings": [a - MB_A0 for a in range(min([p["a1"] for p in _hs] or [MB_A1]), MB_A1 + 1)] if _hs else [],
         "edges": emb, "xedges": xmb, "sec": secs_mb, "bands": bands_mb,
         "grav": grav_of(emb, len(pmb), xmb),
         "subj": [{"w": i, "name": s["cn"]} for i, s in enumerate(dmb["subj"])]},
    ]
    out = {
        "meta": {
            "cn": {"pts": len(pcn), "cells": len(ccn), "math": sum(1 for p in pcn if p["s"] == "math"),
                   # D-241：数学只有一条扇区（w 都是 0），小学 / 初中改按半径切：
                   # li 3–14 = 一年级上…六年级下，15–20 = 七年级上…九年级下（物理九全 19.5）
                   "mathPri": sum(1 for p in pcn if p["s"] == "math" and ccn[p["c"]]["li"] <= 14),
                   "mathJhs": sum(1 for p in pcn if p["s"] == "math" and ccn[p["c"]]["li"] >= 15),
                   "phy": sum(1 for p in pcn if p["s"] == "phy"),
                   "chem": sum(1 for p in pcn if p["s"] == "chem"),
                   "borrowed": sum(1 for p in pcn if p.get("br")),
                   "cross": sum(1 for a, b, h in ecn if pcn[a]["w"] != pcn[b]["w"]),
                   "common": sum(1 for p in pcn if p["s"] == "math" and p["id"] in un_ids),
                   "ownOnly": own_only},
            "mb": {"pts": len(pmb), "cells": len(cmb),
                   # D-321：其中多少点来自自建高中扩展层（不是 Marble 上游）
                   "hs": sum(1 for p in pmb if p.get("hs")),
                   "common": sum(1 for p in pmb if p["id"] in has_ids),
                   "theirOnly": their_only, "preOnly": pre_only},
        },
        "gal": gal,
    }
    # has 的行数（303）与"有对应的星点数"（195）不是一个口径：1 个我方点常对多条 Marble 概念
    out["meta"]["mb"]["hasRows"] = sum(1 for r in rows if r.get("state") == "has")

    tpl = io.open(TPL, encoding="utf-8").read()
    html = tpl.replace("/*__DATA__*/null", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    io.open(OUT, "w", encoding="utf-8").write(html)

    m = out["meta"]
    print("人教版 %d 点 / %d 单元（小学数学 %d · 初中数学 %d · 借湘教 %d：共同 %d · 独有 %d）"
          % (m["cn"]["pts"], m["cn"]["cells"], m["cn"]["mathPri"], m["cn"]["mathJhs"],
             m["cn"]["borrowed"], m["cn"]["common"], m["cn"]["ownOnly"]))
    print("  多归属 approved %d 组 / %d 成员 / %d 星点；跳过 candidate %d、rejected %d"
          % (multi_cn["approved_groups"], multi_cn["approved_members"],
             multi_cn["affected_points"], multi_cn["candidate_groups"],
             multi_cn["rejected_groups"]))
    print("  引力 %d 条（落空 %d，其中跨星云 %d 条）| 旋臂 %d · 递进星桥 %d"
          % (len(ecn), miss_cn, m["cn"]["cross"], len(arms), len(helix)))
    print("Marble %d 点 / %d 星团（数学 514：共同 %d 条 has · 独有 %d · 学前有 %d）| 引力 %d 条 · 跨科索 %d 条"
          % (m["mb"]["pts"], m["mb"]["cells"], m["mb"]["common"], m["mb"]["theirOnly"],
             m["mb"]["preOnly"], len(emb), len(xmb)))
    print("写出 %s (%d 字节)" % (OUT, len(html.encode("utf-8"))))


if __name__ == "__main__":
    main()

