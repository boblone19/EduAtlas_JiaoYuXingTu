# -*- coding: utf-8 -*-
"""数学结构总图：只读 math_taxonomy.BLOCKS / POSITIONS，画成一张带内容的分类树。

产物 output/web/math-taxonomy.html —— 单文件、零 JS、零外链，双击即开。
它和 marble.html 的分工：这一页只回答「数学怎么分、每一格管什么、怎么做、哪一格先留着」；
条数、判定、覆盖全在 marble.html 与三份报告里。所以这里**不读** topics.json /
concepts.json / marble_map.json，只读名字、英文名、分类描述、教学落点、概念表与结构位定义。
"""
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import math_taxonomy as MT                                       # noqa: E402

OUT = os.path.join(ROOT, "output", "web", "math-taxonomy.html")
TOKENS = os.path.join(ROOT, "web", "templates", "tokens.css")

errs = MT.check()
if errs:
    raise SystemExit("分类树有洞，先修 tree 再出页：\n  " + "\n  ".join(errs))

BLOCKS = MT.BLOCKS
POSITIONS = MT.POSITIONS
GATES = MT.GATES
N_BRANCH = sum(len(b.get("branches") or []) for b in BLOCKS)
N_SUB = sum(1 for _b, _br, _s in MT.iter_subs())
N_POS = len(MT.collect_positions())


def esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


BANDS = {"all": None, "pri": (3, 11), "jr": (12, 14), "hs": (15, 18)}   # D-780：小学版含幼儿园三年（3–5 岁）
BAND = "all"   # 当前渲染的视图；生成脚本是单进程顺序跑，用模块级变量最省事


def row_lo(m):
    """一行概念的建议掌握年龄下界（「10–11」→ 10）；没有 age 返回 None。"""
    if not isinstance(m, dict):
        return None
    age = (m.get("age") or "").strip()
    if not age:
        return None
    return int(age.split("–")[0])


def row_vis(m):
    rng = BANDS[BAND]
    if rng is None:
        return True
    lo = row_lo(m)
    return lo is not None and rng[0] <= lo <= rng[1]


def visible_rows(s):
    """本视图下这个子分支的概念行：按「建议掌握」的年龄下界判档——和年级换算是同一条规则。"""
    rows = s.get("concepts") or []
    if BAND == "all":
        return rows
    return [r for r in rows if len(r) > 3 and row_vis(r[3])]


def _sub_vis(s):
    return BAND == "all" or bool(visible_rows(s))


_CN_NUM = "一二三四五六七八九"


def cover_vis(txt):
    """教学落点小牌也按册判档：一二…九 是义务教育册、必修/选必/高中数学 是高中册。认不出就不隐藏。"""
    rng = BANDS[BAND]
    if rng is None:
        return True
    s = (txt or "").strip()
    is_hs = s.startswith(("高中", "必修", "选必"))
    if BAND == "hs":
        # 高中版只留高中册：一…九 的册一律不进（那是义务教育那一带的落点）
        if s[:1] in _CN_NUM:
            return False
        return True
    # 高中册名（必修一…四、选必一…三、「高中数学 …」）一律不进小学/初中版
    if is_hs:
        return False
    if s[:1] in _CN_NUM:
        gr = _CN_NUM.index(s[:1]) + 1
        return rng[0] <= gr + 5 <= rng[1]
    return True

_VIEW_PREFIX = {"all": "", "pri": "p-", "jr": "j-", "hs": "h-"}


def slug(prefix, i):
    """视图内锚点。四份视图同处一个文件，所以分册视图的 id 带前缀（p-s3 / j-b2 / h-br1）。"""
    return "%s%s%d" % (_VIEW_PREFIX[BAND], prefix, i)


def pos_cells(names):
    h = ['<div class="posx">']
    for n in names:
        d = POSITIONS[n]
        g = (GATES.get(n) or "").strip()
        gate = ('<p class="pg"><b>点亮门槛</b>%s</p>' % esc(g)) if g else ""
        h.append('<div class="px"><h5>%s<i>%s</i></h5><p class="pd">%s</p>'
                 '<p class="pe"><b>我方最近的入口</b>%s</p>%s</div>'
                 % (esc(n), esc(d.get("en", "")), esc(d.get("desc", "")), esc(d.get("entry", "")), gate))
    h.append("</div>")
    return "".join(h)


def covers_list(items):
    if not items:
        return ""
    return ('<div class="covers"><span class="lbl">本学段落点</span><ul>%s</ul></div>'
            % "".join("<li>%s</li>" % esc(x) for x in items))


def steps(text):
    """做法列：按「；」分步，一副（一条动作）一 li；行内顿号仍是同一动作里的并列。"""
    parts = [p.strip() for p in (text or "").split("；") if p.strip()]
    if len(parts) <= 1:
        return esc(text or "")
    return ('<ol class="st">%s</ol>'
            % "".join("<li>%s</li>" % esc(p) for p in parts))


_TOPIC_STD = None
_TOPIC_STD_HS = None
_TOPIC_STD_DOM = None
# 我方补的「推荐书」：概念名 → 书 · 章。属编辑推荐，不是它侧数据，故不进数据层；
# 三套目录（AoPS 代数入门／中级代数／几何入门／预微积分／计数与概率、Stewart 微积分、
# TPS 统计）已核过章名，见 DECISIONS D-785。
_BOOK = {'复数': 'AoPS 预微积分 ch.6 复数', '一元二次方程': 'AoPS 代数入门 ch.13 二次方程（下）', '指数、对数与指对函数': 'AoPS 中级代数 ch.13 指数与对数', '等差数列与等比数列': 'AoPS 中级代数 数列与级数', '数量积与夹角': 'AoPS 预微积分 ch.9 平面向量（点积）', '空间向量的坐标与法向量': 'AoPS 预微积分 ch.12 三维中的直线与平面', '矩阵与线性方程组': 'AoPS 预微积分 ch.10 二维矩阵', '行列式与线性变换': 'AoPS 预微积分 ch.10 行列式', '圆的性质': 'AoPS 几何入门 ch.11 圆', '正弦定理与余弦定理': 'AoPS 几何入门 ch.18 正弦与余弦定理', '空间几何体与度量': 'AoPS 几何入门 ch.14–15 立体与曲面', '空间位置关系与平行垂直判定': 'AoPS 预微积分 ch.12 直线与平面', '用向量算空间角与距离': 'AoPS 预微积分 ch.12 叉积', '直线与圆的位置关系': 'AoPS 几何入门 ch.17 解析几何', '圆锥曲线的几何性质': 'AoPS 中级代数 ch.5 圆锥曲线', '导数的几何意义': 'Stewart 微积分 ch.2 导数与变化率', '定积分与累积': 'Stewart 微积分 ch.5 积分', '斜率场': 'Stewart 微积分 ch.9 方向场', '可分离变量方程': 'Stewart 微积分 ch.9 分离变量法', '初值问题': 'Stewart 微积分 ch.9 微分方程建模', '分类加法与分步乘法计数原理': 'AoPS 计数与概率 加法与乘法原理', '二项式定理': 'AoPS 计数与概率 ch.5 二项式定理', '事件的关系和运算': 'TPS 统计 ch.5 概率规则', '条件概率与全概率': 'TPS 统计 ch.5 条件概率', '随机变量与分布列': 'TPS 统计 ch.6 随机变量与分布', '二项分布、超几何分布与正态分布': 'TPS 统计 ch.6＋ch.2 正态', '频率分布与百分位数': 'TPS 统计 ch.1 分布与数字描述', '相关关系与一元线性回归': 'TPS 统计 ch.3 散点与最小二乘', '列联表与独立性检验': 'TPS 统计 ch.12 卡方与关系推断', '不等式': 'AoPS 代数入门 ch.9 不等式入门', '不等式性质与基本不等式': 'AoPS 代数入门 ch.15 更多不等式', '反比例函数图象': 'AoPS 中级代数 ch.5 双曲线'}

_CODE_ABBR = (("ccss-math:", "US CCSS "),
              ("uk-nc-2013:", "UK NC "),
              ("acara-v9:", "AU ACARA "),
              ("the-ontario-curriculum-mathematics-2020:", "CA ON "),
              ("ncert-fs-2025:", "IN NCERT "),
              ("ncert-elementary-learning-outcomes-2017:", "IN NCERT "),
              ("cbse-ctai-2026:", "IN CBSE "),
              ("ap-calculus-bc:", "AP Calc BC "),
              ("ap-calculus-ab:", "AP Calc AB "),
              ("ap-precalculus:", "AP Precalc "),
              ("ib-math-aa-hl:", "IB AA HL "),
              ("uk-a-level-maths:", "UK A-level "))


def std_short(name, hs=False, domain=""):
    """海外那一行能不能「去查」：按主题名回查 Marble 主题表，取它对齐的课标代码。

    只出代码（US CCSS 3.OA.C.7 / AP Calc AB U2 这种，可拿去找标准原文），不出 evidence、
    不出条数——本页仍是分类体系本身，不是两边对照。`hs=True` 查高中扩展那份
    （data/marble_hs/topics_hs.json，带 CCSS 高中代码与 AP／IB／A-level 锚点）。
    """
    global _TOPIC_STD, _TOPIC_STD_HS, _TOPIC_STD_DOM
    if hs:
        if _TOPIC_STD_HS is None:
            _TOPIC_STD_HS = {}
            p = os.path.join(ROOT, "data", "marble_hs", "topics_hs.json")
            if os.path.exists(p):
                d = json.load(open(p, encoding="utf-8"))
                for t in (d.get("topics") or d):
                    n = (t.get("name") or "").strip().lower()
                    if t.get("subject") == "Mathematics" and n and t.get("standards"):
                        _TOPIC_STD_HS.setdefault(n, t["standards"])
        codes = _TOPIC_STD_HS.get((name or "").strip().lower())
    else:
        codes = None
    if hs and not codes:
        return ""
    if _TOPIC_STD is None:
        _TOPIC_STD = {}
        _TOPIC_STD_DOM = {}
        p = os.path.join(ROOT, "data", "cache", "marble", "topics.json")
        if os.path.exists(p):
            for t in (json.load(open(p, encoding="utf-8")).get("topics") or []):
                n = (t.get("name") or "").strip().lower()
                dm = (t.get("domain") or "").strip().lower()
                if t.get("subject") == "Mathematics" and n and t.get("standards"):
                    _TOPIC_STD.setdefault(n, t["standards"])
                    _TOPIC_STD_DOM.setdefault((n, dm), t["standards"])
    if not hs:
        codes = None
        if domain:
            codes = _TOPIC_STD_DOM.get(((name or "").strip().lower(),
                                        (domain or "").strip().lower()))
        if codes is None:
            codes = _TOPIC_STD.get((name or "").strip().lower())
    if not codes:
        return ""
    out = []
    for pref, ab in _CODE_ABBR:
        for c in codes:
            if c.startswith(pref):
                out.append(ab + c.split(":", 1)[1])
                break
        if len(out) >= 2:
            break
    return (" ／ ".join(out)) if out else ""


def src_short(src):
    """人教出处压成「册 节（p页） 等 N 处」：整段节名塞进 190px 的列会折四五行，只留定位三件套。"""
    segs = [x.strip() for x in (src or "").split("／") if x.strip()]
    if not segs:
        return ""
    mm = re.match(r"(.+?)\s*(\d+(?:\.\d+)?)\s*(?:[^（]*)?（([^（）]+)）", segs[0])
    first = ("%s %s（%s）" % (mm.group(1).strip(), mm.group(2), mm.group(3))) if mm else segs[0]
    return first + (" 等%d处" % len(segs) if len(segs) > 1 else "")


def books_cell(m, cn=""):
    """第 5 列「教材」：中国版人教册·节·页 + 海外版 Marble 主题与对齐课标代码 + 选修口径。

    中国版只留「册 节（p页）」；海外版给域·主题名与代码，没挂主题的行写「海外 —」——列里不印
    「未挂」，43 行同样的空话只是噪声。
    """
    if not isinstance(m, dict):
        return ""
    h = []
    src = (m.get("src") or "").strip()
    h.append('<span class="bk bk-cn">中国 %s</span>' % (esc(src_short(src)) if src else "—"))
    mr = m.get("mr") or {}
    n = (mr.get("n") or "").strip()
    hsn = (m.get("mr_hs") or "").strip()
    if n:
        codes = std_short(n, domain=(mr.get("dm") or ""))
        h.append('<span class="bk bk-ov"%s>海外 %s · %s</span>'
                 % ((' title="对齐课标 %s"' % esc(codes)) if codes else "",
                    esc(mr.get("d", "")), esc(n)))
    elif hsn:
        codes = std_short(hsn, hs=True)
        h.append('<span class="bk bk-ov bk-hsov"%s>海外 高中扩展 · %s</span>'
                 % ((' title="对齐课标 %s"' % esc(codes)) if codes else "", esc(hsn)))
    else:
        h.append('<span class="bk bk-ov bk-na">海外 无对应</span>')
    bk = _BOOK.get(cn)
    if bk:
        h.append('<span class="bk bk-tb">书 %s</span>' % esc(bk))
    el = (m.get("el") or "").strip()
    if el:
        h.append('<span class="bk bk-el">选修 %s</span>' % esc(el))
    return "".join(h)


def concept_meta(m):
    """行下小字：教材出处 + 选修口径 + 海外主题（中国版查人教册页，海外版查 Marble 主题与课标代码）。

    D-755 曾整段不渲染 Marble；D-772 只请回「域 · 主题名 + 对齐课标代码」三样，
    用于「看见概念去查对应教材」，evidence 与覆盖率仍然一个都不出。
    """
    if not isinstance(m, dict):
        return ""
    bits = []
    if (m.get("src") or "").strip():
        bits.append('<span class="csrc">出处 %s</span>' % esc(m["src"]))
    el = (m.get("el") or "").strip()
    if el:
        bits.append('<span class="cel">选修 %s</span>' % esc(el))
    mr = m.get("mr") or {}
    if (mr.get("n") or "").strip():
        codes = std_short(mr["n"])
        bits.append('<span class="cmr">海外 Marble %s · %s%s</span>'
                    % (esc(mr.get("d", "")), esc(mr["n"].strip()),
                       (' <i>（%s）</i>' % esc(codes)) if codes else ""))
    if not bits:
        return ""
    return "".join(bits)


def age_cell(m):
    """第 4 列：建议掌握是三层——年龄（事实）+ 中国年级 + 北美 Grade（同一编号的两种叫法）。
    age 缺就不出字（不伪造）；教材外的手填值年龄带「（估）」，年级前带「≈」。"""
    if not isinstance(m, dict):
        return ""
    age = (m.get("age") or "").strip()
    if not age:
        return ""
    est = (m.get("age_src") or "").strip() == "est"
    cn, g, _lo = MT.age_grade(age)
    return ('<span class="agv">%s 岁%s</span><span class="gg">%s%s · %s</span>'
            % (esc(age), "（估）" if est else "", "≈ " if est else "", esc(cn), g))


def concept_table(rows, theorems=None):
    if not rows:
        return ""
    h = ['<div class="tbl"><table class="cx">',
         '<caption>概念 · 归属 · 做法 · 建议掌握 · 教材（中国 / 海外）</caption>',
         '<thead><tr><th>概念</th><th>归属</th><th>做法</th><th>建议掌握</th>'
         '<th>教材</th></tr></thead><tbody>']
    for r in rows:
        h.append('<tr class="cxr"><td class="c1">%s</td><td class="c2">%s</td>'
                 '<td class="c3">%s</td><td class="c4">%s</td><td class="c5">%s</td></tr>'
                 % (esc(r[0]), esc(r[1]), steps(r[2]),
                    age_cell(r[3] if len(r) > 3 else None),
                    books_cell(r[3] if len(r) > 3 else None, r[0])))
    th = [t for t in (theorems or []) if isinstance(t, dict) and cover_vis(t.get("src", ""))]
    if th:
        items = "".join('<span class="cthrow"><b>%s</b> —— %s<i>（%s）</i></span>'
                        % (esc(t.get("n", "")), esc(t.get("say", "")), esc(t.get("src", "")))
                        for t in th)
        h.append('<tr class="cth"><td colspan="5"><span class="cthx">这格能算出什么 %s</span></td></tr>'
                 % items)
    h.append("</tbody></table></div>")
    return "".join(h)


def sub_body(s):
    h = ['<p class="sb">%s</p>' % esc(s.get("brief", ""))]
    if s.get("desc"):
        h.append('<p class="sd">%s</p>' % esc(s["desc"]))
    h.append(covers_list([c for c in (s.get("covers") or []) if cover_vis(c)]))
    h.append(concept_table(visible_rows(s), s.get("theorems")))
    return "".join(h)


def sub_card(s, i):
    # 本视图里这格一行都不剩就不出卡（否则留一个空表头）；锚点编号照常递增，跨版本对齐
    if not _sub_vis(s):
        return ""
    return ('<div class="card subc" id="%s">'
            '<span class="lvl">子分支</span>'
            '<h4><span class="dot fill"></span>%s<i>%s</i></h4>%s</div>'
            % (slug("s", i), esc(s["cn"]), esc(s.get("en", "")), sub_body(s)))


def void_box(names, label, tag):
    if not names or BAND != "all":
        return ""
    return ('<div class="voidbox"><span class="lbl">结构位 %d · %s</span>'
            '<p class="vb">%s</p>%s</div>'
            % (len(names), esc(label), esc(tag), pos_cells(names)))


def branch_card(br, i, sub_i):
    all_subs = br.get("subs") or []
    vis = [s for s in all_subs if _sub_vis(s)]
    if BAND != "all" and not vis:
        return "", sub_i + len(all_subs)
    h = ['<div class="card br" id="%s">' % slug("br", i),
         '<span class="lvl">分支</span>',
         '<h3>%s<i>%s</i></h3>' % (esc(br["cn"]), esc(br.get("en", "")))]
    if br.get("brief"):
        h.append('<p class="cb">%s</p>' % esc(br["brief"]))
    if br.get("desc"):
        h.append('<p class="cd">%s</p>' % esc(br["desc"]))
    if vis:
        h.append('<div class="subs">')
        for k, s in enumerate(all_subs):
            h.append(sub_card(s, sub_i + k))
        h.append("</div>")
    h.append(void_box(br.get("empty") or [],
                      "本学段没有内容，位置先留着",
                      "它不是一个缺口，是学段还没到；每条给一句定义和离我们最近的入口，"
                      "将来开高中册、大学先修册就往里填。"))
    h.append("</div>")
    # 编号按**全集**推进（跳过的也占号），这样同一行在三份页面里的锚点编号一致
    return "".join(h), sub_i + len(all_subs)


def block_section(b, i, br_i, sub_i):
    all_brs = b.get("branches") or []
    all_subs = b.get("subs") or []
    branches = [br for br in all_brs if BAND == "all" or [s for s in (br.get("subs") or []) if _sub_vis(s)]]
    subs = [s for s in all_subs if _sub_vis(s)]
    empty = b.get("empty") or []
    total_sub = len(all_subs) + sum(len(x.get("subs") or []) for x in all_brs)
    if BAND != "all" and not branches and not subs:
        return "", br_i + len(all_brs), sub_i + total_sub

    n_sub = len(subs) + sum(len([s for s in (br.get("subs") or []) if _sub_vis(s)]) for br in branches)
    n_row = sum(len(visible_rows(s)) for s in subs) + sum(
        len(visible_rows(s)) for br in branches for s in (br.get("subs") or []))
    n_p = (len(empty) + sum(len(br.get("empty") or []) for br in branches)) if BAND == "all" else 0

    tail = []
    if len(branches):
        tail.append("%d 分支" % len(branches))
    if n_sub:
        tail.append("%d 子分支" % n_sub)
    if n_p:
        tail.append("%d 结构位" % n_p)
    if BAND != "all":
        tail.append("%d 行" % n_row)

    h = ['<section class="blk" id="%s">' % slug("b", i),
         '<div class="bhead"><span class="bno">%s</span><h2>%s</h2><i>%s</i>'
         % (esc(b.get("no", "")), esc(b["cn"]), esc(b.get("en", "")))]
    if b.get("brief"):
        h.append('<p class="bb">%s</p>' % esc(b["brief"]))
    if b.get("desc"):
        h.append('<p class="bd">%s</p>' % esc(b["desc"]))
    h.append('<span class="bmeta">%s</span></div>' % " · ".join(tail))
    h.append('<div class="bwrap">')
    j_sub = sub_i
    for br in all_brs:
        html, j_sub = branch_card(br, br_i, j_sub)
        if html:
            h.append(html)
        br_i += 1
    for k, s in enumerate(all_subs):
        h.append(sub_card(s, j_sub))
        j_sub += 1
    h.append(void_box(empty, "本学段没有内容，位置先留着",
                      "理由同上：先占位、给定义、标最近的入口。"))
    h.append("</div></section>")
    return "".join(h), br_i, sub_i + total_sub


def toc():
    h = ['<nav class="toc">']
    br_i = 1
    sub_i = 1  # 与 main() 一致：sub_card 的编号从 s1 起，toc 的锚点必须对齐同一个起点
    for i, b in enumerate(BLOCKS, 1):
        all_brs = b.get("branches") or []
        all_subs = b.get("subs") or []
        sub_n = len([s for s in all_subs if _sub_vis(s)]) + sum(
            len([s for s in (br.get("subs") or []) if _sub_vis(s)]) for br in all_brs)
        pos_n = (len(b.get("empty") or []) + sum(len(x.get("empty") or []) for x in all_brs)
                 if BAND == "all" else 0)
        rows_n = sum(len(visible_rows(s)) for s in all_subs) + sum(
            len(visible_rows(s)) for br in all_brs for s in (br.get("subs") or []))
        if BAND != "all" and sub_n == 0:
            sub_i += len(all_subs) + sum(len(br.get("subs") or []) for br in all_brs)
            br_i += len(all_brs)
            continue
        h.append('<div class="tgrp">')
        h.append('<div class="trow"><a class="tno" href="#%s"><span>%s</span>%s</a>'
                 '<span class="tm">%d 子分支 · %d 结构位</span></div>'
                 % (slug("b", i), esc(b.get("no", "")), esc(b["cn"]), sub_n, pos_n) if False else
                 '<div class="trow"><a class="tno" href="#%s"><span>%s</span>%s</a>'
                 '<span class="tm">%s</span></div>'
                 % (slug("b", i), esc(b.get("no", "")), esc(b["cn"]),
                    ("%d 子分支 · %d 结构位" % (sub_n, pos_n)) if BAND == "all"
                    else ("%d 子分支 · %d 行" % (sub_n, rows_n))))
        h.append('<ul class="tlines">')

        def line(head, pairs):
            return ('<li>%s%s</li>'
                    % (head, "".join('<a class="tsb" href="#%s">%s</a>'
                                     % (slug("s", j), esc(s["cn"])) for j, s in pairs)))

        for br in all_brs:
            all_bs = br.get("subs") or []
            pairs = [(sub_i + k, s) for k, s in enumerate(all_bs) if _sub_vis(s)]
            if pairs:
                h.append(line('<span class="tbn"><em></em>%s</span>' % esc(br["cn"]), pairs))
            sub_i += len(all_bs)
            br_i += 1
        pairs = [(sub_i + k, s) for k, s in enumerate(all_subs) if _sub_vis(s)]
        if pairs:
            h.append(line('<span class="tbn tbnq"><em></em>子分支</span>', pairs))
        sub_i += len(all_subs)
        h.append("</ul></div>")
    h.append("</nav>")
    return "".join(h)


CSS = """
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:var(--paper);color:var(--ink);
    font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;
    font-size:14.5px;line-height:1.68;-webkit-font-smoothing:antialiased}
  a{color:var(--brand);text-decoration:none}
  a:hover{text-decoration:underline}
  .wrap{max-width:1440px;margin:0 auto;padding:30px 20px 64px}
  .top{display:flex;justify-content:space-between;align-items:baseline;gap:16px;
    padding-bottom:10px;border-bottom:1px solid var(--line);margin-bottom:26px}
  .top .kicker{margin:0;font-size:11.5px;letter-spacing:.16em;text-transform:uppercase;
    color:var(--brand)}
  .top .back{font-size:12.5px;color:var(--muted);white-space:nowrap}
  .tlinks{display:flex;align-items:baseline;gap:6px 14px;font-size:12.5px;color:var(--muted)}
  .tlinks .cur{color:var(--brand);font-weight:600;text-decoration:none;pointer-events:none}
  h1{margin:0 0 10px;font-size:26px;line-height:1.36;letter-spacing:.005em}
  .lede{margin:0 0 16px;max-width:92ch;font-size:13.6px;color:#5f5f67}
  .lede b{color:var(--ink);font-weight:600}

  .toc{display:flex;flex-direction:column;gap:0;margin:0 0 18px;padding:12px 16px 13px;
    border:1px solid var(--line);border-radius:var(--radius);background:var(--card)}
  .tgrp{padding:9px 0 7px;border-top:1px dashed var(--line-soft)}
  .tgrp:first-child{border-top:none;padding-top:2px}
  .trow{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
  .tno{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;
    color:var(--ink);min-width:186px}
  .tno span{display:inline-flex;align-items:center;justify-content:center;
    width:20px;height:20px;border:1px solid var(--line);border-radius:999px;
    font-size:11px;color:var(--muted);font-weight:400}
  /* 组内一行一个分支：分支名当行首组头（实心小点 + 淡字），子分支才做成方牌。
     圆药丸不再用来装分支——形状不同，不看标签也能分出层级；虚线仍只表示结构位 */
  .tlines{list-style:none;display:flex;flex-direction:column;gap:4px;margin:5px 0 0;
    padding:0 0 0 28px}
  .tlines li{display:flex;flex-wrap:wrap;align-items:center;gap:4px 7px}
  .tbn{display:inline-flex;align-items:center;gap:6px;min-width:104px;
    font-size:11.5px;color:#6a6a72}
  .tbn em{display:inline-block;width:5px;height:5px;border-radius:50%;background:#b9b9c2;flex:none}
  /* 块一、块三没有分支层，那一行的行首就写「子分支」，位置与分支行对齐 */
  .tbnq{color:#a2a2aa;font-size:10.8px;letter-spacing:.06em}
  .tbnq em{display:none}
  .tsb{font-size:10.5px;color:#63636b;border:1px solid var(--line-soft);border-radius:4px;
    padding:0 6px;background:#fbfbfc}
  .tsb:hover{border-color:var(--brand);color:var(--brand);text-decoration:none}
  .tm{margin-left:20px;font-size:11.2px;color:var(--muted);white-space:nowrap}

  .legend{list-style:none;padding:0;margin:0 0 26px;display:flex;flex-wrap:wrap;gap:6px 22px;
    font-size:12.2px;color:#6a6a72}
  .legend li{display:flex;align-items:center;gap:7px}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;flex:none}
  .dot.fill{background:var(--brand)}
  .dot.ept{background:transparent;border:1.5px solid #b9bcc6}

  .blk{display:grid;grid-template-columns:212px 1fr;gap:20px;padding:26px 0 10px;
    border-top:1px solid var(--line-soft);scroll-margin-top:14px}
  .blk:first-of-type{border-top:none}
  .bhead{position:sticky;top:10px;align-self:start}
  .bhead .bno{display:inline-block;font-size:11.5px;letter-spacing:.1em;color:var(--muted);
    border:1px solid var(--line);border-radius:999px;padding:1px 9px;margin-bottom:8px}
  .bhead h2{margin:0 0 2px;font-size:19px;line-height:1.3}
  .bhead i{display:block;font-style:normal;font-size:11.5px;color:var(--muted);
    letter-spacing:.03em;margin-bottom:8px}
  .bhead p{margin:0 0 7px;font-size:12.2px;color:#65656d;font-family:var(--kai);line-height:1.7}
  .bhead p.bb{color:#4a4a52}
  .bmeta{font-size:11.5px;color:var(--muted)}

  .bwrap{position:relative;padding-left:18px;display:flex;flex-direction:column;gap:13px}
  .bwrap:before{content:"";position:absolute;left:5px;top:10px;bottom:10px;
    border-left:1px solid var(--line)}

  .card{position:relative;background:var(--card);border:1px solid var(--line);
    border-radius:var(--radius);padding:14px 17px 15px;box-shadow:var(--shadow);
    scroll-margin-top:14px}
  .card:before{content:"";position:absolute;left:-13px;top:25px;width:13px;
    border-top:1px solid var(--line)}
  .card:after{content:"";position:absolute;left:-22px;top:21px;width:7px;height:7px;
    border-radius:50%;background:var(--brand);box-shadow:0 0 0 2px var(--paper)}
  .card h3{margin:0 0 4px;font-size:15px;line-height:1.4}
  .card h3 i{font-style:normal;font-weight:400;font-size:11.2px;color:var(--muted);
    margin-left:8px;letter-spacing:.02em}
  .card .lvl{display:inline-block;font-size:10.4px;letter-spacing:.1em;color:var(--muted);
    text-transform:uppercase;margin-bottom:5px}
  .card p.cb{margin:0 0 6px;font-size:12.2px;color:#4a4a52;font-family:var(--kai);line-height:1.72}
  .card p.cd{margin:0;font-size:12.1px;color:#6a6a72;font-family:var(--kai);line-height:1.74}

  .subs{display:flex;flex-direction:column;gap:12px;margin-top:12px;
    padding-top:11px;border-top:1px dashed var(--line-soft)}
  .subc{box-shadow:none;padding:11px 13px 12px;background:#fdfdfe;border-color:var(--line-soft)}
  .subc:before,.subc:after{display:none}
  .subc h4{margin:0 0 4px;font-size:13.8px;font-weight:600;display:flex;
    align-items:center;gap:7px;line-height:1.5}
  .subc h4 i{font-style:normal;font-weight:400;font-size:10.6px;color:var(--muted)}
  .subc p.sb{margin:0 0 5px;font-size:12.2px;color:#4a4a52;font-family:var(--kai);line-height:1.72}
  .subc p.sd{margin:0;font-size:11.9px;color:#6a6a72;font-family:var(--kai);line-height:1.74}

  .covers{margin:7px 0 0;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 6px}
  .covers .lbl{margin:0 4px 0 0;display:inline}
  .covers ul{list-style:none;display:flex;flex-wrap:wrap;gap:4px 6px;margin:0;padding:0}
  .covers li{font-size:11.2px;color:#6a6a72;background:#f3f3f6;border-radius:4px;padding:1px 7px}
  .lbl{display:inline-block;font-size:10.6px;letter-spacing:.08em;color:var(--muted);
    text-transform:uppercase}

  .tbl{margin-top:9px;overflow-x:auto}
  .cx{width:100%;border-collapse:collapse;font-size:12px;line-height:1.62}
  .cx caption{caption-side:top;text-align:left;font-size:10.6px;letter-spacing:.06em;
    color:var(--muted);padding:0 0 5px}
  .cx caption span{display:block;letter-spacing:0;text-transform:none;
    font-size:10.6px;color:#8b8b93;margin-top:2px}
  .cx th{text-align:left;font-weight:600;font-size:11px;letter-spacing:.05em;color:#6a6a72;
    padding:3px 8px;border-bottom:1px solid var(--line);background:#fafafb}
  .cx td{vertical-align:top;padding:5px 8px;border-bottom:1px solid var(--line-soft)}
  .cx tr:last-child td{border-bottom:none}
  .cx td.c1{width:13%;font-weight:600;color:var(--ink)}
  .cx td.c2{width:18%;color:#5f5f67;white-space:nowrap}
  .cx td.c3{width:41%;color:#4a4a52}
  .cx td.c4{width:10%;color:#5f5f67;white-space:nowrap}
  .cx td.c5{width:18%;font-size:10.6px;line-height:1.62;color:#5f5f67}
  .cx td.c5 .bk{display:block}
  .cx td.c5 .bk-cn{color:#6f6f77}
  .cx td.c5 .bk-ov{color:#7a6248}
  .cx td.c5 .bk-hsov{color:#476176}
  .cx td.c5 .bk-na{color:#a0a0a8}
  .cx td.c5 .bk-tb{color:#8a8a92}
  .cx td.c5 .bk-el{color:#4b6b52}
  .cx td.c5 i{font-style:normal;color:#94949c}
  .cx td.c4 .agv{display:block}
  .cx td.c4 .gg{display:block;font-size:10.5px;color:#9a9aa2;letter-spacing:.01em}
  .cx tr.cxr.hasmeta td{border-bottom:none}
  .cx tr.cxm td{padding:0 8px 7px;border-bottom:1px solid var(--line-soft);background:#fcfcfd}
  .cx tr.cxm:last-child td{border-bottom:none}
  .cx tr.cth td{padding:7px 8px 8px;border-top:1px dashed var(--line);background:#fafafb}
  .cthx{display:block;font-size:10.7px;line-height:1.7;color:#8a8a92}
  .cthx .cthrow{display:block;color:#61616a}
  .cthx b{font-weight:600;color:#47474f}
  .cthx i{font-style:normal;color:#8a8a92}
  .cmeta{display:block;font-size:10.7px;line-height:1.7;color:#8a8a92}
  .cmeta span{display:block}
  .cmeta .csrc{color:#6f6f77}
  .cmeta .cel{color:#4b6b52}
  .cmeta .cmr{color:#7a6248}
  .cmeta i{font-style:normal;color:#8a8a92}
  .st{margin:0;padding:0;list-style:none}
  .st li{position:relative;padding-left:13px;text-indent:0}
  .st li+li{margin-top:3px}
  .st li::before{content:"›";position:absolute;left:1px;top:-1px;color:#8b8b95;
    font-size:13px;line-height:inherit}
  .st li::marker{content:""}

  .voidbox{margin-top:12px;padding-top:10px;border-top:1px dashed var(--line-soft)}
  .voidbox .lbl{display:block;margin-bottom:3px}
  .voidbox p.vb{margin:0 0 9px;font-size:11.5px;color:#7b7b84;line-height:1.7}
  .posx{display:grid;grid-template-columns:repeat(auto-fit,minmax(292px,1fr));gap:9px 18px}
  .px{padding:9px 11px;border:1px dashed #d9dbe2;border-radius:8px;background:#fbfbfc}
  .px h5{margin:0 0 3px;font-size:12.6px;font-weight:600;line-height:1.5}
  .px h5 i{font-style:normal;font-weight:400;font-size:10.2px;color:var(--muted);margin-left:7px}
  .px p.pd{margin:0 0 5px;font-size:11.5px;color:#5f5f67;line-height:1.68}
  .px p.pe{margin:0 0 4px;font-size:11.3px;color:#7b7b84;line-height:1.66}
  .px p.pe b{color:var(--brand);font-weight:600;margin-right:5px}
  .px p.pg{margin:0;font-size:11.2px;color:#6b6b74;line-height:1.66;
    border-top:1px dashed #e2e3e9;padding-top:4px}
  .px p.pg b{color:#8a6a3a;font-weight:600;margin-right:5px}

  .notes{margin-top:34px;padding:16px 18px;border:1px solid var(--line);
    border-radius:var(--radius);background:var(--card)}
  .notes h2{margin:0 0 8px;font-size:16px}
  .notes p{margin:0 0 7px;font-size:12.3px;color:#5f5f67;line-height:1.76}
  .notes p:last-child{margin-bottom:0}
  .notes b{color:var(--ink);font-weight:600}

  footer{margin-top:18px;padding-top:14px;border-top:1px solid var(--line);
    font-size:11.6px;color:var(--muted);max-width:96ch}
  footer code{font-size:11px}
  @media print{
    html,body{background:#fff}
    .wrap{background:#fff}
    .top .back,.toc{display:none}
    .blk{display:block}
    .bhead{position:static;margin-bottom:12px}
    .bwrap{padding-left:0}
    .bwrap:before{display:none}
    .card:before,.card:after,.subc:before,.subc:after{display:none}
    .card,.subc{box-shadow:none}
    .cx{font-size:10.4px}
    .cx thead{display:table-header-group}
    .cx tr{break-inside:avoid}
    .cx tr.cxm{break-before:avoid;background:#fff}
.cx tr.cth{break-before:avoid;background:#fff}
.cthx{font-size:9.6px;line-height:1.55;color:#6f6f77}
    .cx td.c5{font-size:9.4px;line-height:1.5}
    .px{break-inside:avoid}
    .notes,footer{break-inside:avoid}
    .wrap{padding-bottom:0}
  }
  @media (max-width:820px){
    .cx td.c2{white-space:normal}
    .blk{grid-template-columns:1fr;gap:14px}
    .bhead{position:static}
    .bwrap{padding-left:16px}
    .card{flex:1 1 100%;min-width:0}
    .tno{min-width:0}
    .tm{margin-left:0}
    .posx{grid-template-columns:1fr}
    .cx{min-width:640px}
  }
"""

tokens = open(TOKENS, encoding="utf-8").read() if os.path.exists(TOKENS) else ""

LEGEND_POS = ('<li><span class="dot ept"></span>结构位：位置先留着，本学段没有内容</li>')
NOTES_POS = ('<p><b>实心圆与虚线框的区别只有一件事：本学段有没有内容。</b>结构位那 16 格不是待办缺口，'
             '是学段还没到：每条都给了一句定义和「我方最近的入口」，将来开高中册、大学先修册，'
             '它们从虚线框升成实心子分支，这一页的结构不用改。</p>')

TPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<style>
%s
%s
</style>
</head>
<body>
<div class="wrap">

<div class="top">
  <p class="kicker">数学 · 分类体系</p>
  %s
</div>

<h1>%s</h1>
%s%s

<ul class="legend">
  <li><span class="dot fill"></span>子分支：本学段有内容，实际挂概念表的是这一层</li>
  %s
  <li>灰色小牌：本学段的教学落点（册·单元），只写位置</li>
</ul>

%s

<div class="notes">
<h2>三个块怎么咬合，第三列怎么读</h2>
<p><b>一 → 二 → 三 是一条从「规则」到「结构」再到「用途」的路。</b>第一块给语言（怎么推理、集合是什么、
结构怎么互相翻译），第二块用这套语言在数学内部盖楼（代数、几何与拓扑、分析、离散），
第三块把楼搬到别的领域去用（不确定、数据、最优、计算、信息、风险）。所以同一个概念会在块之间挪窝：
「含未知数的比例式」在算术里是内项积等于外项积的算法，到了初等代数就只是「解方程」的一个特例——
这就是概念表<b>归属列</b>要写「算术过渡到代数」的原因。</p>
<p><b>归属列写的是位置，不是难度。</b>「算术核心」「代数入口」「几何·度量」「统计·推断」「结构位·本学段不设」
都用同一套记号：<b>管辖的子分支 + 在这一支里的角色</b>。「偏应用」表示它在数学上属这一支、但出场是为了解决
别的问题；「过渡」「入口」「接口」表示它站在两格之间，是缝不是块。</p>
<p><b>「教材」列的中国版是人教册·节·页，海外版分两层看：</b>义务教育段那一行是「域 · 主题名」，
15 岁以后改标「高中扩展」，后面挂的是 US CCSS 高中代码或 AP／IB／A-level 锚点，鼠标停在字上
看代码。两层都没有对应的行写「海外 无对应」——那几格是它真没切，不是我方漏了。</p>
<p><b>「书」那一行是我方按通用教材补的推荐，不是它侧数据：</b>一行给一本书的一个章——
代数入门／中级代数／几何入门／预微积分／计数与概率（AoPS 系列）、微积分（Stewart）、
统计（TPS）。中国版人教页、海外版主题与课标、推荐书三样各是各的；凑不到章就不写，
不拿书名充数。</p>
<p><b>做法列是可执行的动作，不是教学法建议。</b>一行只写「拿到这类题先做什么、再做什么」，
比如分数写通分约分与四则、比例式写设未知数再用内项积解——照着做能算出结果，且每一步都能说清依据。</p>
<p><b>表里的行序按册序排，不按「难度打分」。</b>先出现的册先读，同册内再按依赖排：先度量后证明、
先特例后一般、先核心后应用。所以算术表从一年级的数数、位值、20 以内加减起，再表内乘除、运算律，
一路排到分数、小数、百分数、比，最后一行「含未知数的比例式」停在代数的门口；几何表收在勾股、圆、
相似上。家长按「孩子在几年级」就能找到那一行。</p>
<p><b>「建议掌握」写的是「什么时候系统学完」，年龄与年级是同一件事的两种叫法。</b>年龄按册序换算
（小学 n 年级 → 5+n 到 6+n 岁），年级序号就是年龄下界减 5；中国一年级与北美 G1 都是 6 岁入学，
所以五年级＝G5、高一＝G10、高二＝G11，两套编号只差叫法。刻度从 3 岁铺到 18 岁：3–5 岁是中国
幼儿园小班／中班／大班，北美叫 PreK3／PreK4／K（K 是上小学前那一年）。幼儿园三行没有教材，
落点按《3–6 岁儿童学习与发展指南》的数学认知目标定档，所以年龄标「（估）」、年级前带「≈」；
从一年级那三行起是教材落点，不标估。</p>
%s
</div>

<footer>
  三块是数学的三大部门：<b>基础与逻辑</b>研究数学自身的规则、<b>纯数学</b>研究结构与空间、
  <b>应用与交叉</b>把数学用在不确定、数据、最优、计算、信息与风险上。
  分支从属关系按学科惯例排，子分支是能挂教学内容的那一层；虚线框是本学段还没开的分支，
  位置留着，将来往里填。
  这一页由 <code>scripts/build_math_taxonomy_page.py</code> 从 <code>scripts/math_taxonomy.py</code>
  的 <code>BLOCKS</code> 与 <code>POSITIONS</code> 直接生成——只读这一棵树本身：
  名字、描述、落点、概念表与结构位定义。改树先跑 <code>python scripts/math_taxonomy.py</code>，闸门过了再出页。
</footer>
</div>
</body>
</html>
"""


def view_counts(band):
    """本视图下可见的分支 / 子分支 / 结构位 / 概念行数（计数按视图重算，不许说 9 却只显示 3）。"""
    global BAND
    old, BAND = BAND, band
    n_sub = n_row = n_pos = 0
    n_br = 0
    for b in BLOCKS:
        for br in (b.get("branches") or []):
            vis = [s for s in (br.get("subs") or []) if _sub_vis(s)]
            if vis:
                n_br += 1
                n_sub += len(vis)
                n_row += sum(len(visible_rows(s)) for s in vis)
        for s in (b.get("subs") or []):
            if _sub_vis(s):
                n_sub += 1
                n_row += len(visible_rows(s))
        if BAND == "all":
            n_pos += len(b.get("empty") or []) + sum(len(x.get("empty") or []) for x in (b.get("branches") or []))
    BAND = old
    return n_br, n_sub, n_pos, n_row


def page_text(band, n_br, n_sub, n_pos, n_row):
    """四个文案位（标题 / 大标 / 导语 / 顶部链接）按视图出，避免小学版页首还在说「16 个结构位」。"""
    if band == "all":
        title = "数学分类体系 · 3 块 / %d 分支 / %d 子分支 / %d 结构位" % (n_br, n_sub, n_pos)
        h1 = "数学分成 3 个块、%d 个分支、%d 个子分支，还留着 %d 个结构位" % (n_br, n_sub, n_pos)
        lede = ('<p class="lede">这一页只回答一件事：<b>数学怎么分成块、分支、子分支</b>，每一格<b>管什么</b>、'
                '里面那些概念<b>怎么做</b>、哪一格<b>先留着</b>。这里只谈分类体系本身，不谈两边多少。'
                '分类口径、扩展办法与自检见 <code>docs/math-taxonomy.md</code> 与 '
                '<code>scripts/math_taxonomy.py</code>。现在树上有 <b>%d 个子分支</b>、<b>%d 个结构位</b>；'
                '下面按块排，块内先分支、后子分支。</p>' % (n_sub, n_pos))
    elif band == "pri":
        title = "数学分类体系 · 小学版（学前～六年级，3–12 岁）"
        h1 = "小学生这一路：%d 行，落在 %d 个子分支里" % (n_row, n_sub)
        lede = ('<p class="lede">这一份只留<b>建议掌握落在小学（学前～六年级，3–12 岁）</b>的行——共 '
                '<b>%d 行</b>、<b>%d 个子分支</b>。判档只看「建议掌握」那一列的年龄下界，'
                '和年级换算是同一条规则，所以标着「五年级 · G5」的行一定在这里。'
                '初中以后的内容不在这份里，切到页首的「全景」看。'
                '结构位（高中及以后才开的位置）不在这份里，所以没有虚线框。</p>' % (n_row, n_sub))
    elif band == "jr":
        title = "数学分类体系 · 初中版（七～九年级，入学 12–14 岁）"
        h1 = "初中生这一路：%d 行，落在 %d 个子分支里" % (n_row, n_sub)
        lede = ('<p class="lede">这一份只留<b>建议掌握落在初中（七～九年级，12–15 岁）</b>的行——共 '
                '<b>%d 行</b>、<b>%d 个子分支</b>。判档只看「建议掌握」那一列的年龄下界（12–14 岁，'
                '也就是七、八、九年级的起点）；小学的行与高中的行都不在这份里，'
                '切到页首的「全景」看。结构位不在这份里，所以没有虚线框。</p>'
                % (n_row, n_sub))
    else:
        title = "数学分类体系 · 高中版（必修＋选择性必修，15–18 岁）"
        h1 = "高中生这一路：%d 行，落在 %d 个子分支里" % (n_row, n_sub)
        lede = ('<p class="lede">这一份只留<b>建议掌握落在高中（15–18 岁）</b>的行——共 '
                '<b>%d 行</b>、<b>%d 个子分支</b>。判档只看「建议掌握」那一列的年龄下界（15–18 岁，'
                '包含高一到高三的起点）；小学与初中的行都不在这份里，'
                '切到页首的「全景」看。卡里的落点小牌只留<b>必修 / 选择性必修</b>册，'
                '一…九 的义务教育册不出现；结构位（高中以后才开的位置）不在这份里，所以没有虚线框。</p>'
                % (n_row, n_sub))
    if band != "all":
        gone = [b["cn"] for b in BLOCKS
                if not any(_sub_vis(s) for s in (b.get("subs") or []))
                and not any(_sub_vis(s) for br in (b.get("branches") or []) for s in (br.get("subs") or []))]
        if gone:
            lede = lede[:-4] + ('整块「%s」在本学段没有落点，所以这份只剩 %d 块。</p>'
                                % ("」与「".join(gone), len(BLOCKS) - len(gone)))
    links = []
    for key, label, href in (("all", "全景", "math-taxonomy.html"),
                             ("pri", "小学版", "math-taxonomy-pri.html"),
                             ("jr", "初中版", "math-taxonomy-jr.html"),
                             ("hs", "高中版", "math-taxonomy-hs.html")):
        cls = "back cur" if key == band else "back"
        links.append('<a class="%s" href="%s">%s</a>' % (cls, href, label))
    links.append('<a class="back" href="marble.html">← 回数学总览</a>')
    top = '<div class="tlinks">%s</div>' % "".join(links)
    return title, h1, lede, top


def render(band):
    global BAND
    BAND = band
    n_br, n_sub, n_pos, n_row = view_counts(band)
    BAND = band
    title, h1, lede, top = page_text(band, n_br, n_sub, n_pos, n_row)
    body_parts, br_i, sub_i = [], 1, 1
    for i, b in enumerate(BLOCKS, 1):
        html, br_i, sub_i = block_section(b, i, br_i, sub_i)
        if html:
            body_parts.append(html)
    body = "\n".join(body_parts)
    return TPL % (title, tokens, CSS, top, h1, lede, toc(), body,
                  LEGEND_POS if band == "all" else "", NOTES_POS if band == "all" else "")


def switcher():
    """页首视图开关：单选按钮 + label，零 JS；靠 :has() 切 .view 显隐。"""
    h = ['<div class="tlinks">']
    for key, label in (("all", "全景"), ("tree", "成长图"), ("pri", "小学版"), ("jr", "初中版"), ("hs", "高中版")):
        h.append('<input type="radio" name="v" id="v-%s"%s><label class="back" for="v-%s">%s</label>'
                 % (key, " checked" if key == "all" else "", key, label))
    h.append('<a class="back" href="marble.html">← 回数学总览</a>')
    h.append("</div>")
    return "".join(h)


# ── 第五视图「成长图」（D-806）：横轴是树的层级，纵轴是年龄 ──────────────────────
# 只读 BLOCKS 已有的名字与每行 age，不新增数据字段。布局完全确定（无随机、无 JS），
# 同一份数据每次出同一张图，便于截图比对与打印。
_TREE_COL = ("#8a6a3b", "#2f5f8f", "#3c7a6b")   # 块一 / 块二 / 块三：连线与节点同色系
_TREE_W = 690
_TREE_LH = 24
_TREE_GAP = 16
_TREE_X = {"blk": 128, "br": 254, "sub": 370, "dot": 462, "lf": 472}
_TREE_WD = {"blk": 112, "br": 104, "sub": 78}
_TREE_H = {"blk": 26, "br": 24, "sub": 22}


def _relax(items, gap):
    """同列节点按高度排序后错开（均值会让 15–16 岁那几个挨成叠字）；只往下推，顺序不动。"""
    items.sort(key=lambda d: d["cy"])
    for k in range(1, len(items)):
        if items[k]["cy"] < items[k - 1]["cy"] + gap:
            items[k]["cy"] = items[k - 1]["cy"] + gap


def _tree_model():
    """把 101 行摊平成一棵树：块 → 分支 → 子分支 → 概念，每行只带 age。"""
    blocks, branches, subs, leaves = [], [], [], []
    for bi, b in enumerate(BLOCKS):
        blk = {"cn": b["cn"], "bi": bi, "branches": []}
        blocks.append(blk)
        brs = b.get("branches") or []
        seq = [(bri, br) for bri, br in enumerate(brs)] if brs else []
        for bri, br in seq:
            brd = {"cn": br["cn"], "bi": bi, "bri": bri, "subs": []}
            branches.append(brd)
            blk["branches"].append(brd)
            for si, s in enumerate(br.get("subs") or []):
                sd = {"cn": s["cn"], "bi": bi, "bri": bri, "si": si, "leaves": []}
                subs.append(sd)
                brd["subs"].append(sd)
                for idx, r in enumerate(s.get("concepts") or []):
                    m = r[3] if len(r) > 3 else {}
                    lo = row_lo(m)
                    if lo is None:
                        continue
                    lf = {"cn": r[0], "bi": bi, "bri": bri, "si": si, "lo": lo, "age": (m.get("age") or "").strip(),
                          "est": (m.get("age_src") or "") == "est", "idx": idx, "sub": sd}
                    leaves.append(lf)
                    sd["leaves"].append(lf)
    return blocks, branches, subs, leaves


def tree_svg(lo_range=None):
    """画一张成长图 SVG。lo_range=(lo, hi) 时只留年龄下界落在这段的叶（D-826 分龄切换）。"""
    blocks, branches, subs, leaves = _tree_model()
    if lo_range:
        lo0, lo1 = lo_range
        leaves = [lf for lf in leaves if lo0 <= lf["lo"] <= lo1]
        for sd in subs:
            sd["leaves"] = [l for l in sd["leaves"] if lo0 <= l["lo"] <= lo1]
        subs = [sd for sd in subs if sd["leaves"]]
        for bd in branches:
            bd["subs"] = [sd for sd in bd["subs"] if sd["leaves"]]
        branches = [bd for bd in branches if bd["subs"]]
        for blk in blocks:
            blk["branches"] = [bd for bd in blk["branches"] if bd["subs"]]
        blocks = [blk for blk in blocks if blk["branches"]]
    # 纵轴：按年龄下界分带，带内按 块 → 分支 → 子分支 → 原行序 排
    by_age = {}
    for lf in leaves:
        by_age.setdefault(lf["lo"], []).append(lf)
    bands, y = [], 46.0
    for lo in sorted(by_age):
        items = sorted(by_age[lo], key=lambda x: (x["bi"], x["bri"], x["si"], x["idx"]))
        y0 = y
        for lf in items:
            lf["cy"] = y + _TREE_LH / 2.0
            y += _TREE_LH
        bands.append({"lo": lo, "y0": y0, "y1": y, "age": items[0]["age"], "est": items[0]["est"]})
        y += _TREE_GAP
    H = int(y + 14)
    # 父节点摆在子节点的中位高度上，再按列错开（不重叠）
    for sd in subs:
        sd["cy"] = sum(l["cy"] for l in sd["leaves"]) / len(sd["leaves"])
    _relax(subs, _TREE_H["sub"] + 4)
    for bd in branches:
        bd["cy"] = sum(s["cy"] for s in bd["subs"]) / len(bd["subs"])
    _relax(branches, _TREE_H["br"] + 5)
    for blk in blocks:
        blk["cy"] = sum(b["cy"] for b in blk["branches"]) / len(blk["branches"])
    _relax(blocks, _TREE_H["blk"] + 6)

    s = []
    a = s.append
    a('<svg class="tg" viewBox="0 0 %d %d" role="img" aria-label="按年龄排开的数学概念树">' % (_TREE_W, H))
    # 年龄带底纹 + 左标尺
    for k, bd in enumerate(bands):
        if k % 2 == 0:
            a('<rect x="0" y="%.1f" width="%d" height="%.1f" fill="#f4f5f8"/>' % (bd["y0"] - 4, _TREE_W, bd["y1"] - bd["y0"] + 4))
        cn, gen, _lo = MT.age_grade(bd["age"])
        ym = (bd["y0"] + bd["y1"]) / 2.0
        a('<text x="110" y="%.1f" text-anchor="end" font-size="11.5" font-weight="600" fill="#1b1b1f">%s 岁%s</text>'
          % (ym - 5, esc(bd["age"]), "（估）" if bd["est"] else ""))
        a('<text x="110" y="%.1f" text-anchor="end" font-size="9.6" fill="#8a8a92">%s%s · %s</text>'
          % (ym + 8, "≈ " if bd["est"] else "", esc(cn), esc(gen)))
    a('<line x1="118" y1="42" x2="118" y2="%d" stroke="#d9dbe2" stroke-width="1"/>' % (H - 10))
    # 表头
    for txt, x in (("年龄", 110), ("块", _TREE_X["blk"]), ("分支", _TREE_X["br"]),
                   ("子分支", _TREE_X["sub"]), ("概念（%d 条）" % len(leaves), _TREE_X["lf"])):
        a('<text x="%d" y="28" font-size="10.4" letter-spacing=".06em" fill="#8a8a92"%s>%s</text>'
          % (x, ' text-anchor="end"' if x == 110 else "", txt))
    a('<line x1="0" y1="38" x2="%d" y2="38" stroke="#e4e5e9" stroke-width="1"/>' % _TREE_W)
    # 连线：块 → 分支 → 子分支 → 概念（贝塞尔，画在节点底下）
    def edge(x1, y1, x2, y2, col, op):
        mx = (x1 + x2) / 2.0
        a('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="1.1" stroke-opacity="%s"/>'
          % (x1, y1, mx, y1, mx, y2, x2, y2, col, op))
    for blk in blocks:
        c = _TREE_COL[blk["bi"] % 3]
        for bd in blk["branches"]:
            edge(_TREE_X["blk"] + _TREE_WD["blk"], blk["cy"], _TREE_X["br"], bd["cy"], c, ".55")
            for sd in bd["subs"]:
                edge(_TREE_X["br"] + _TREE_WD["br"], bd["cy"], _TREE_X["sub"], sd["cy"], c, ".42")
                for lf in sd["leaves"]:
                    edge(_TREE_X["sub"] + _TREE_WD["sub"], sd["cy"], _TREE_X["dot"] - 5, lf["cy"], c, ".28")
    # 节点：块 / 分支（淡底描边）/ 子分支（白底描边）
    for blk in blocks:
        c = _TREE_COL[blk["bi"] % 3]
        a('<g class="tn"><rect x="%d" y="%.1f" width="%d" height="%d" rx="6" fill="%s"/>'
          '<text x="%d" y="%.1f" text-anchor="middle" font-size="11.2" font-weight="600" fill="#fff">%s</text></g>'
          % (_TREE_X["blk"], blk["cy"] - _TREE_H["blk"] / 2.0, _TREE_WD["blk"], _TREE_H["blk"], c,
             _TREE_X["blk"] + _TREE_WD["blk"] / 2, blk["cy"] + 4.0, esc(blk["cn"])))
    for bd in branches:
        c = _TREE_COL[bd["bi"] % 3]
        a('<g class="tn"><rect x="%d" y="%.1f" width="%d" height="%d" rx="5" fill="%s" fill-opacity=".16" stroke="%s" stroke-opacity=".55"/>'
          '<text x="%d" y="%.1f" text-anchor="middle" font-size="11" fill="#1b1b1f">%s</text></g>'
          % (_TREE_X["br"], bd["cy"] - _TREE_H["br"] / 2.0, _TREE_WD["br"], _TREE_H["br"], c, c,
             _TREE_X["br"] + _TREE_WD["br"] / 2, bd["cy"] + 3.9, esc(bd["cn"])))
    for sd in subs:
        c = _TREE_COL[sd["bi"] % 3]
        a('<g class="tn"><rect x="%d" y="%.1f" width="%d" height="%d" rx="5" fill="#fff" stroke="%s" stroke-opacity=".45"/>'
          '<text x="%d" y="%.1f" text-anchor="middle" font-size="10.8" fill="#3a3a42">%s</text></g>'
          % (_TREE_X["sub"], sd["cy"] - _TREE_H["sub"] / 2.0, _TREE_WD["sub"], _TREE_H["sub"], c,
             _TREE_X["sub"] + _TREE_WD["sub"] / 2, sd["cy"] + 3.8, esc(sd["cn"])))
    # 叶：圆点 + 概念名（悬停加下划线；打印保持黑字）
    for lf in leaves:
        c = _TREE_COL[lf["bi"] % 3]
        a('<g class="lf"><title>%s · %s · %s 岁</title><circle cx="%d" cy="%.1f" r="2.8" fill="%s"/>'
          '<text x="%d" y="%.1f" font-size="12" fill="#2a2a30">%s</text></g>'
          % (esc(lf["cn"]), esc(lf["sub"]["cn"]), esc(lf["age"]), _TREE_X["dot"], lf["cy"], c,
             _TREE_X["lf"], lf["cy"] + 4.2, esc(lf["cn"])))
    a("</svg>")
    return "".join(s), len(leaves)


# D-826：成长图分龄切换（纯 CSS radio）。键与 BANDS 同口径：all 全龄 / pri 3–11 / jr 12–14 / hs 15–18
_TREE_SPLIT = (("all", "全龄 3–18 岁", None), ("pri", "小学 3–11 岁", (3, 11)),
               ("jr", "初中 12–14 岁", (12, 14)), ("hs", "高中 15–18 岁", (15, 18)))


def tree_view_body():
    """第五视图正文：内联 SVG 树。纵轴 = 建议掌握年龄（3→18），同一条水平带 = 同一档年龄。
    顶上一排「全龄 / 小学 / 初中 / 高中」子切换，四张树按同一生成器筛叶重画，默认全龄。"""
    panes, meta = [], {}
    for key, label, rg in _TREE_SPLIT:
        svg, n = tree_svg(rg)
        meta[key] = n
        panes.append('<div class="tgp" data-t="%s">\n<div class="tgwrap">%s</div>\n</div>' % (key, svg))
    h1 = "成长图：每个概念按「建议掌握」的年龄从上往下排开（全龄 %d 条，可按小学 / 初中 / 高中分龄看）" % meta["all"]
    sw = ['<div class="tsw" role="tablist" aria-label="成长图年龄段">']
    for key, label, _rg in _TREE_SPLIT:
        sw.append('<input type="radio" name="t" id="t-%s"%s><label for="t-%s">%s <i>%d</i></label>'
                  % (key, " checked" if key == "all" else "", key, label, meta[key]))
    sw.append("</div>")
    lede = ('<p class="lede">同一张表换一种看法：<b>最左是年龄标尺（3→18 岁），同一个水平带就是同一档年龄</b>；'
            '往右一层层分叉——<b>块 → 分支 → 子分支 → 概念</b>，跟全景版的层级完全一样，只是把概念摆到了它建议掌握的年龄那一行。'
            '所以横向看一条带，是「这一档年龄该懂的全部」；纵向看一列，是一条子分支从几点点长起来的轨迹'
            '（比如算术：3 岁点数 → 6 岁凑十 → 8 岁小数 → 11 岁百分数）。'
            '颜色只区分三个块；幼儿园三行按《3–6 岁儿童学习与发展指南》定档，标「（估）」。'
            '鼠标停在概念上有悬停提示（概念 · 子分支 · 年龄）。'
            '<b>只想看某一段，点下面那排年龄：小学（3–11 岁）/ 初中（12–14 岁）/ 高中（15–18 岁），'
            '只留这一段的概念和牵着它们的块与分支。</b></p>')
    return "%s\n%s\n%s\n%s" % (h1, lede, "".join(sw), "\n".join(panes))


VIEW_CSS = """
  .tlinks input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
  .tlinks label{cursor:pointer}
  .tlinks input:checked + label{color:var(--brand);font-weight:600}
  .view{display:block}
  @supports selector(body:has(*)){
    .view{display:none}
    body:has(#v-all:checked) .view[data-v="all"],
    body:has(#v-tree:checked) .view[data-v="tree"],
    body:has(#v-pri:checked) .view[data-v="pri"],
    body:has(#v-jr:checked) .view[data-v="jr"],
    body:has(#v-hs:checked) .view[data-v="hs"]{display:block}
  }
  .tgwrap{max-width:960px;margin:6px 0 22px;padding:6px 0;background:var(--card);
    border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
  .tsw{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 14px}
  .tsw input{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none}
  .tsw label{cursor:pointer;font-size:12.5px;color:var(--muted);background:var(--card);
    border:1px solid var(--line);border-radius:999px;padding:2px 11px;white-space:nowrap}
  .tsw label i{font-style:normal;font-size:11px;opacity:.75;margin-left:2px}
  .tsw input:checked + label{color:var(--brand);border-color:var(--brand);font-weight:600}
  .tsw input:focus-visible + label{outline:2px solid var(--brand);outline-offset:1px}
  .tgp{display:block}
  @supports selector(body:has(*)){
    .tgp{display:none}
    body:has(#t-all:checked) .tgp[data-t="all"],
    body:has(#t-pri:checked) .tgp[data-t="pri"],
    body:has(#t-jr:checked) .tgp[data-t="jr"],
    body:has(#t-hs:checked) .tgp[data-t="hs"]{display:block}
  }
  .tgp .tgwrap{margin-top:0}
  @media print{.tsw{display:none}}
  .tg{display:block;width:100%;height:auto;font-family:inherit}
  .tg .lf text{fill:#2a2a30}
  .tg .lf:hover text{fill:#000;font-weight:600}
  .tg .tn text{pointer-events:none}"""


def split_parts(html):
    """从 render(band) 出的整页里剥出「顶栏之后、footer 之前」的正文，以及它自己的 footer。"""
    inner = html.split('<div class="wrap">', 1)[1].rsplit("</div>\n</body>", 1)[0]
    body = "<h1>" + inner.split("</div>\n\n<h1>", 1)[1]
    body, foot = body.rsplit("<footer>", 1)
    return body.strip(), ("<footer>" + foot).strip()


def build_page():
    views, title, css, footer = [], None, None, None
    for band in ("all", "pri", "jr", "hs"):
        html = render(band)
        if band == "all":
            title = html.split("<title>", 1)[1].split("</title>", 1)[0]
            css = html.split("<style>", 1)[1].split("</style>", 1)[0]
        body, foot = split_parts(html)
        if band == "all":
            footer = foot
        views.append('<div class="view" data-v="%s">\n%s\n</div>' % (band, body))
    views.append('<div class="view" data-v="tree">\n%s\n</div>' % tree_view_body())
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            "<title>%s</title>\n<style>\n%s%s\n</style>\n</head>\n<body>\n"
            '<div class="wrap">\n\n<div class="top">\n  <p class="kicker">数学 · 分类体系</p>\n  %s\n</div>\n\n'
            "%s\n\n%s\n</div>\n</body>\n</html>\n"
            % (title, css, VIEW_CSS, switcher(), "\n\n".join(views), footer))


os.makedirs(os.path.dirname(OUT), exist_ok=True)
html = build_page()
open(OUT, "w", encoding="utf-8", newline="\n").write(html)
counts = {b: view_counts(b) for b in ("all", "pri", "jr", "hs")}
print("写出 %s（%d 字节）· 一个文件五个视图" % (OUT, len(html.encode("utf-8"))))
for b in ("all", "pri", "jr", "hs"):
    print("  %-3s 概念行 %d / 子分支 %d / 分支 %d / 结构位 %d"
          % (b, counts[b][3], counts[b][1], counts[b][0], counts[b][2]))

total = sum(counts[b][3] for b in ("pri", "jr", "hs"))
if total != counts["all"][3]:
    raise SystemExit("视图行数异常：小学 %d + 初中 %d + 高中 %d = %d，全景 %d"
                     % (counts["pri"][3], counts["jr"][3], counts["hs"][3], total, counts["all"][3]))
print("小学 %d + 初中 %d + 高中 %d = 全景 %d"
      % (counts["pri"][3], counts["jr"][3], counts["hs"][3], counts["all"][3]))

# 成长图分龄（D-826）：四张树的叶数必须与四张表同口径（全龄 101、小学 38、初中 17、高中 46）
tree_n = {k: len(re.findall(r'class="lf"', tree_svg(rg)[0])) for k, _l, rg in _TREE_SPLIT}
print("成长图叶数：" + " / ".join("%s %d" % (k, tree_n[k]) for k in ("all", "pri", "jr", "hs")))
for k in ("pri", "jr", "hs"):
    if tree_n[k] != counts[k][3]:
        raise SystemExit("成长图 %s 叶数 %d 与表格行数 %d 不一致" % (k, tree_n[k], counts[k][3]))
if tree_n["pri"] + tree_n["jr"] + tree_n["hs"] != tree_n["all"]:
    raise SystemExit("成长图三段之和不等于全龄：%s" % tree_n)

# 四份视图挤在一个文件里，锚点必须全局唯一、且每个 href 都能落到一个 id 上
ids = re.findall(r'id="([A-Za-z0-9\-]+)"', html)
dup = sorted({x for x in ids if ids.count(x) > 1})
if dup:
    raise SystemExit("id 重复：%s" % dup[:10])
hrefs = set(re.findall(r'href="#([A-Za-z0-9\-]+)"', html))
miss = sorted(hrefs - set(ids))
if miss:
    raise SystemExit("锚点落空：%s" % miss[:10])
print("锚点自检：id 唯一 %d 个，页内 href %d 个全部落点" % (len(ids), len(hrefs)))

# 推荐书表只挂在渲染层，key 是概念名：概念改名而表不改会静默少一行，这里直接炸
names = set()
for _b, _br, _s in MT.iter_subs():
    for _r in _s.get("concepts") or []:
        names.add(_r[0])
miss_book = sorted(k for k in _BOOK if k not in names)
if miss_book:
    raise SystemExit("推荐书表里有数据层不存在的概念名：%s" % miss_book[:10])
_dup = {}
for _t in (json.load(open(os.path.join(ROOT, "data", "cache", "marble", "topics.json"),
                          encoding="utf-8")).get("topics") or []):
    if _t.get("subject") == "Mathematics" and (_t.get("name") or "").strip():
        _k = _t["name"].strip().lower()
        _dup[_k] = _dup.get(_k, 0) + 1
_nodm = []
for _b, _br, _s in MT.iter_subs():
    for _r in _s.get("concepts") or []:
        _m = _r[3] if len(_r) > 3 else None
        _mr = (_m or {}).get("mr") or {}
        if _mr and _dup.get((_mr.get("n") or "").strip().lower(), 0) > 1 and not _mr.get("dm"):
            _nodm.append(_r[0])
if _nodm:
    raise SystemExit("这些行挂了跨域重名的主题却没写 dm：%s" % _nodm[:8])
print("推荐书：%d 行挂了「书」，未挂的 %d 行不写书名"
      % (len(_BOOK), counts["all"][3] - len(_BOOK)))
