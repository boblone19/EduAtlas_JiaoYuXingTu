# -*- coding: utf-8 -*-
"""课标「内容要求」↔ Marble 数学条目：走「课标—教材概念—Marble」这条桥，四象限出表。

为什么不用字面相似度：课标是抽象句（「探索加法和减法的算理与算法，会整数加减法」），
教材概念是颗粒点（「会算 100 以内的两位数加一位数」），字面相似度给不出可解释的结果——
试过 bigram 余弦/覆盖率，206 条里 150 条配不上，剩下的也常配到「乘法口诀」这种错点。

所以改成**术语对照**：两边都抽同一套数学术语（万以内/数位/算理/加减法/面积……），
按命中术语打可解释的分，并把命中的词写进结果里，人工一眼能复核。
路径：课标条目（术语）→ 教材概念（术语）→ Marble 条目（`marble_coverage.json` 的 `ours`）。

产物：data/derived/marble_curriculum_map.json、docs/marble-curriculum-map.md、
      output/web/marble-curriculum.html
"""
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IN_KB = os.path.join(ROOT, "data", "derived", "curriculum_std.json")
IN_COV = os.path.join(ROOT, "data", "derived", "marble_coverage.json")
IN_CON = os.path.join(ROOT, "data", "derived", "concepts.json")
IN_SUP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
IN_ACT = os.path.join(ROOT, "data", "derived", "curriculum_std_activities.json")
OUT_JSON = os.path.join(ROOT, "data", "derived", "marble_curriculum_map.json")
OUT_MD = os.path.join(ROOT, "docs", "marble-curriculum-map.md")
OUT_HTML = os.path.join(ROOT, "output", "web", "marble-curriculum.html")

def tip(txt):
    """悬停解读的公共出口（D-768）：样式与脚本在下面的模板里，这里只挂属性。"""
    return ' data-tip="%s"' % (txt or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


VD_TIP = {
    "both": "both ＝ 课标有要求、也能落到 Marble 条目（术语命中 + 人工判定）。这一格是「两边都有」。",
    "kb_only": "kb_only ＝ 课标有这条要求、教材概念层也命中，但没落到任何 Marble 条目——"
               "可能是 Marble 切法不同，也可能是我们抽概念时漏了，逐条看命中词。",
    "kb_unmatched": "kb_unmatched ＝ 课标这条要求和教材概念层配不上（TERMS 里的词一个都没命中）——"
                    "多为课标写的是过程/素养、教材编成活动，不是没有内容。",
}
ST_TIP = {
    "has": "state=has ＝ Marble 这一条在教材里确实编了（topics.json 的 state 字段）。",
    "form": "state=form ＝ 只到「形式 / 初步体验」层：Marble 把它记成有，但没到正式内容的程度。",
    "none": "state=none ＝ Marble 有这条、教材没有编。",
}
QD_TIP = {
    "both": "both（{n}）＝ 课标有要求、教材也编了。这是「两边都齐」的那一堆。",
    "covered_no_kb": "covered_no_kb（{n}）＝ 课标没要求、教材却编了——本土编排或超前，不补也不删，标出来备查。",
    "marble_only": "marble_only（{n}）＝ 课标没要求、教材也没有——Marble 自己多切出来的，按本文口径一律不补。",
    "mid_unbridged": "mid_unbridged（{n}）＝ ②G9＋③ 段里两边都有、中间那截没接通——缺的是桥，不是内容。",
    "need": "need（{n}）＝ 课标有依据、但教材层没落到 state=has——必补候选，逐条人工判过。",
}


def _qd_tip(q, n):
    return QD_TIP.get(q, "").replace("{n}", str(n))



# 术语表：canonical → 变体。写作时以「课标会怎么说」为准，变体收教材的口语说法。
TERMS = {
    "数数": ["数数", "数一数", "会数"],
    "数的认识": ["认识", "各数", "数的意义"],
    "数位": ["数位", "个位", "十位", "百位", "千位", "万位", "亿位", "计数单位"],
    "十进制": ["十进制", "满十进一", "进位制"],
    "算盘": ["算盘"],
    "符号": ["符号", "＝", "＞", "＜"],
    "大小比较": ["比大小", "比较大小", "的大小", "大小关系"],
    "加减法": ["加法", "减法", "加减法", "加减"],
    "乘除法": ["乘法", "除法", "乘除", "乘除法"],
    "口诀": ["口诀"],
    "余数": ["余数", "有余数"],
    "倍数": ["倍", "几倍"],
    "算理算法": ["算理", "算法"],
    "竖式": ["竖式", "笔算"],
    "口算": ["口算"],
    "估算": ["估算", "估计", "估测", "估一估"],
    "近似数": ["近似数", "近似"],
    "运算顺序": ["运算顺序", "先算", "小括号", "混合运算"],
    "运算律": ["运算律", "运算定律"],
    "分数": ["分数", "几分之几", "几分之一", "分数单位"],
    "小数": ["小数"],
    "百分数": ["百分数", "百分比", "百分率"],
    "比与比例": ["比", "比例", "比例尺", "正比例", "反比例", "按比分配"],
    "方程": ["方程", "解方程", "等式"],
    "字母表示数": ["字母表示", "用字母", "代数式"],
    "负数": ["负数"],
    "数轴": ["数轴"],
    "因数倍数": ["因数", "倍数", "公因数", "公倍数", "质数", "合数"],
    "四则关系": ["各部分之间的关系", "逆运算", "互逆"],
    "图形认识": ["图形", "形状"],
    "立体图形": ["长方体", "正方体", "圆柱", "圆锥", "球"],
    "展开图": ["展开图", "展开"],
    "线": ["线段", "射线", "直线", "垂线", "平行线", "垂直线段"],
    "角": ["角", "锐角", "直角", "钝角", "平角", "周角", "量角", "角度"],
    "三角形": ["三角形"],
    "四边形": ["四边形", "平行四边形", "梯形", "长方形", "正方形"],
    "圆": ["圆", "半径", "直径", "圆心", "扇形", "圆周率"],
    "周长": ["周长"],
    "面积": ["面积", "平方厘米", "平方分米", "平方米", "公顷", "平方千米"],
    "体积": ["体积", "容积", "立方厘米", "立方分米", "立方米", "毫升", "升（", "升和毫升"],
    "表面积": ["表面积"],
    "长度单位": ["厘米", "分米", "毫米", "千米", "长度单位", "米尺"],
    "质量单位": ["质量", "千克", "克和千克", "质量单位", "称一称", "称象"],
    "时间": ["年月日", "年、月、日", "24时", "经过时间", "时间单位", "时、分、秒", "小时", "分钟"],
    "人民币": ["人民币", "购物", "货币", "面额", "元、角、分"],
    "方向位置": ["方向", "位置", "东南西北", "数对", "行列"],
    "平移旋转": ["平移", "旋转", "轴对称", "对称轴"],
    "观察物体": ["观察", "从不同位置", "三视图", "看到的形状"],
    "统计图": ["统计图", "统计图表", "条形", "折线", "扇形统计图"],
    "统计量": ["平均数", "中位数", "众数"],
    "四则运算": ["四则运算", "四则"],
    "数据收集": ["收集数据", "调查", "记录", "整理数据", "分类"],
    "可能性": ["可能性", "概率", "随机"],
    "规律": ["规律", "模式", "探索规律"],
    "分类": ["分类", "标准"],
    "搭配": ["搭配", "排列", "组合"],
    "编码": ["编码", "身份证", "邮政编码"],
    "应用意识": ["实际问题", "解决问题", "应用"],
    "模型": ["模型", "数量关系"],
    "单位换算": ["换算", "单位之间", "度量衡"],
    "计算器": ["计算器"],
    # ---- 初中（七年级起）词面 ----
    # 小学词表里「负数」只有一条、其余初中词汇全缺，实测未补前 53 条第四学段课标条目
    # 配不上任何教材概念（kb_unmatched），其中「乘方」「科学记数法」「绝对值」这类
    # 七上明明编了。只补小学没有的词，不复用「直线」「角」等已有 canonical，避免重复计分。
    "有理数": ["有理数", "正有理数", "负有理数"],
    "相反数": ["相反数"],
    "绝对值": ["绝对值"],
    "乘方": ["乘方", "幂", "底数", "指数"],
    "科学记数法": ["科学记数法", "科学计数法"],
    "四舍五入": ["四舍五入", "精确到", "精确度"],
    "代数式的值": ["代数式的值", "求代数式的值", "列代数式"],
    "整式": ["整式", "单项式", "多项式", "系数", "次数"],
    "同类项": ["同类项", "合并同类项"],
    "解方程步骤": ["移项", "去括号", "去分母", "合并同类项"],
    "一元一次方程": ["一元一次方程", "方程的解", "解一元一次方程"],
    "棱柱棱锥": ["棱柱", "棱锥", "三视图", "从不同方向看"],
    "两点确定一条直线": ["两点确定一条直线", "两点之间线段最短", "线段中点"],
    "角平分线与余补角": ["角平分线", "余角", "补角", "对顶角", "度分秒", "度、分、秒"],
    "尺规作图": ["尺规作图", "尺规"],
}
# 长词权重更高：命中「平行四边形」比命中「图形」有信息量。
# 权重按**实际命中的那个词面**算，不按 canonical 算——「统计图表」比「统计图」更有信息量。
WEIGHT = lambda t: 1.0 + 0.5 * (len(t) >= 3) + 0.5 * (len(t) >= 4) + 0.4 * (len(t) >= 6)
BAND_GRADE = {"第一学段": (1, 2), "第二学段": (3, 4), "第三学段": (5, 6), "第四学段": (7, 9)}
SPLIT_CLAUSE = re.compile(r"[；。！？]")


# 「四则运算」在课标里是 加法/减法/乘法/除法 的统称；教材不会写成「四则运算的意义」，
# 而是「理解加法和减法的含义」。所以命中统称时，把它旗下的分项也点亮，否则第一学段配不上。
IMPLY = {"四则运算": ["加减法", "乘除法", "四则关系"]}

# 测量类 need 的人工判读。判定口径：need 只是「课标有依据、教材层没落到 state=has」的候选池，
# 落到「要不要真的补课」必须过人眼。patch 取值：补课 / 补概念条 / 不补。
# 依据都回原文核过，页号写在理由里。
MARBLE_MANUAL = {
    "Measuring length": ("不补",
        "课标 cs-031 只要求「认识米、厘米，能估测并测量」；多出来的「三物排序／借第三物间接比较」"
        "教材二上 u5「厘米和米」+ u6「身体上的尺子」已编，活动层 ca-005「身体上的尺子」（课标 p43）正是它的出处。"
        "Marble 把它切在 6–8 岁，是切片口径差，不是内容差。"),
    "Calculating with measurements": ("不补",
        "拆开看：长度换算有 cs-035；质量有活动层 ca-008「曹冲称象」（课标 p47，教材三上 u4 已编克/千克/吨）；"
        "容积只出现在初中内容要求（p32「了解体积（或容积）的意义……能进行单位之间的换算」）与初中学业要求（p34 提到升、毫升），"
        "小学段课标没有 → 教材五下 u3 编容积属教材自选。唯一可补的是一句话规则「同类量才能加减」，见补丁卡文档的「附」。"),
    "Comparing and ordering measurements": ("补概念条",
        "课标 cs-031 的「能估测一些物体的长度，并进行测量」要的就是比较与排序；教材在二上 u5 有估测，"
        "但「排序／传递性比较」没成条。补一条概念，不插课。"),
    "Comparing mass and capacity indirectly": ("补课",
        "课标 cs-015 只说「选择合适的单位进行简单估算」，没要求质量与容量的间接比较；教材有长度的间接比较"
        "（身体尺、拄步），没有质量的（天平两边放未知物与已知物）和容量的（倒水比较）。这是真缺 1 个活动，拆解见补丁卡文档的卡 A。"),
    "Estimating, comparing and calculating measures and money": ("不补",
        "money 部分活动层 ca-002「欢乐购物街」（课标 p43）有，教材一下 u7 已编人民币；"
        "measures 部分的估测教材三上 u4 补录 s5「会用已知质量的物品当标准去估测」已覆盖。"),
    "Solving problems with measurement conversions": ("补课",
        "课标 cs-035「能进行简单的单位换算」+ ca-010「度量衡的故事」都有；教材的换算是「给单位让你换」，"
        "缺「混单位多步题里自己判断要不要先统一」的决策动作。真补课，拆解见补丁卡文档的卡 B。"),
}


# 单字词面必须排除：`分` 会命中「分米」、`米` 会命中「厘米」、`角` 会命中「三角形」，
# 结果 cs-035（长度/面积单位换算）凭空命中了「人民币」「时间」，把无关 Marble 条目
# 拉进 both。只让 ≥2 字的词面参与匹配；单字只保留在表里做人工阅读线索。
MIN_TERM_LEN = 2


def hits(text):
    """返回 {canonical 术语: 实际命中的词面}。同义变体归一到 canonical，词面留着算权重。"""
    t = (text or "").replace(" ", "")
    out = {}
    for canon, vars_ in TERMS.items():
        for v in vars_:
            if len(v) < MIN_TERM_LEN:
                continue
            if v in t:
                out[canon] = v
                break
    for canon, subs in IMPLY.items():
        if canon in out:
            for s in subs:
                out.setdefault(s, out[canon])
    return out


def main():
    # D-738：课标数据只有义务教育（小学＋初中 205 条），没有普通高中课标这一层，
    # 所以高中段只能做「教材 ↔ Marble」直连，单列一节放到页尾与文末，口径写在区块里。
    import marble_hs_view as hsv
    HS = hsv.build()
    # 高中课标层：157 条内容要求 + 人写的课标↔Marble 账本（cn_hs_map）。D-739 起高中段
    # 不再走「教材直连」，改回「课标 → Marble → 我方节」三列。
    CNMAP = json.load(open(os.path.join(ROOT, "data", "derived", "cn_hs_map.json"),
                           encoding="utf-8"))
    kb = json.load(open(IN_KB, encoding="utf-8"))["items"]
    # 综合与实践的主题活动是课标里另一层（没有编号条目）。质量单位、货币单位、时间单位、
    # 身体尺这些「常见的量」只在这里有出处，四领域的 205 条一条都没提。并进来一起配对。
    if os.path.exists(IN_ACT):
        kb = kb + json.load(open(IN_ACT, encoding="utf-8"))["items"]
    cov = json.load(open(IN_COV, encoding="utf-8"))
    # 桥的这一端必须同时读主表和补录层：补录层（concepts_supplement.json）也是教材原话，
    # 而且 `marble_coverage.json` 的 ours 里就引用了 c:sup-* 的 id。只读主表会让这些引用悬空，
    # 也会把「教材六下复习带到过的等式性质」误判成教材没编。
    con = []
    _seen = set()
    for path in (IN_CON, IN_SUP):
        if not os.path.exists(path):
            continue
        for c in json.load(open(path, encoding="utf-8"))["concepts"]:
            if c.get("subject") != "math" or c["id"] in _seen:
                continue
            _seen.add(c["id"])
            con.append(c)

    import math_taxonomy as MT                                 # noqa: E402
    _gs = MT.groups()
    cn2key = {d["cn"]: d["domain"] for d in cov["domains"]}
    sub_of = {d["domain"]: MT.sub_of(d["domain"]) for d in cov["domains"]}
    # 带名下有哪些域（英文 key）：块 / 分支 / 子分支，顺着树卷一次
    _buf, _rbuf = [], []
    for _g in _gs:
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
    # 中文域名 → 树上的子分支名（mrows 里存的是中文域名）
    SUB_CN = {cn: (sub_of.get(k) or "未归位") for cn, k in cn2key.items()}

    mitems, c2m = {}, defaultdict(set)
    for d in cov["domains"]:
        for it in d["items"]:
            it["domain_cn"] = d["cn"]
            mitems[it["id"]] = it
            for cid in it["ours"]:
                c2m[cid].add(it["id"])

    cterms = {}
    for c in con:
        cterms[c["id"]] = hits((c["name"] or "") + "｜" + (c.get("text") or "") + "｜" + (c.get("unit_name") or ""))

    rows = []
    for x in kb:
        kt = hits(x["text"])
        g0, g1 = BAND_GRADE.get(x["band"], (0, 0))
        if x["part"] == "初中" and not any(
                c.get("grade") and g0 <= c["grade"] <= g1 for c in con):
            # 初中条目在教材概念层有对应册（七年级起）时照常打分；一册都没建时才标 out_of_scope，
            # 免得把「八下九上还没建」误读成「教材没编」。
            rows.append({"id": x["id"], "part": x["part"], "domain": x["domain"], "band": x["band"],
                         "topic": x["topic"], "subtopic": x.get("subtopic"), "page": x["page"],
                         "text": x["text"], "verdict": "out_of_scope", "terms": sorted(kt),
                         "concepts": [], "marble": []})
            continue
        scored = []
        for c in con:
            if not (c.get("grade") and g0 <= c["grade"] <= g1):
                continue
            ct = cterms[c["id"]]
            shared = set(kt) & set(ct)
            if not shared:
                continue
            # 同一 canonical 两边词面可能不同（课标「统计图表」/教材「统计图」），取更长的那个算权重
            s = sum(WEIGHT(max(kt[t], ct[t], key=len)) for t in shared)
            if c.get("grade") and g0 <= c["grade"] <= g1:
                s += 0.6                     # 学段对得上，加一点
            scored.append((round(s, 2), c["id"], sorted(shared)))
        scored.sort(reverse=True)
        strong = [x for x in scored if x[0] >= 1.5][:4]
        ms = []
        # 按 id 排序：c2m 的值是 set，直接迭代的顺序随进程哈希变化，
        # 会让 marble_curriculum_map.json 每次重跑都整份抖动（diff 里 514 行全变）。
        for s, cid, sh in strong:
            for mid in sorted(c2m.get(cid, ())):
                if mid not in ms:
                    ms.append(mid)
        if strong and ms:
            verdict = "both"        # 课标要、教材有概念、且落到 Marble
        elif strong:
            verdict = "kb_only"     # 课标要、教材有概念，但没落到 Marble
        else:
            verdict = "kb_unmatched"
        cmap = {c["id"]: c for c in con}
        rows.append({"id": x["id"], "part": x["part"], "domain": x["domain"], "band": x["band"],
                     "topic": x["topic"], "subtopic": x.get("subtopic"), "page": x["page"],
                     "text": x["text"], "verdict": verdict, "terms": sorted(kt),
                     "concepts": [{"id": cid, "score": s, "terms": sh,
                                   "name": cmap[cid]["name"], "grade": cmap[cid].get("grade")}
                                  for s, cid, sh in strong],
                     "marble": [{"id": mid, "name": mitems[mid]["name"],
                                 "domain": mitems[mid]["domain_cn"],
                                 "state": mitems[mid]["state"]} for mid in ms]})

    m_kb = defaultdict(list)
    for r in rows:
        for m in r["marble"]:
            m_kb[m["id"]].append(r["id"])
    mrows = []
    for mid, it in mitems.items():
        sup = m_kb.get(mid, [])
        # need 只由「内容要求」的编号条目（cs-*）触发。综合与实践的主题活动（ca-*）是宽口径载体，
        # 一句话能盖住好几个知识点，拿它发 need 会把判定搅浑（实测：并入后 need 从 1 涨到 5）。
        # 活动层只用来证明「课标里有这事的依据」，单独列成 activity_supported 供人工判。
        sup_main = [x for x in sup if not x.startswith("ca-")]
        if sup_main:
            quad = "both" if it["state"] == "has" else "need"
        elif sup:
            quad = "both" if it["state"] == "has" else "activity_supported"
        elif it["state"] == "has":
            quad = "covered_no_kb"
        elif (it.get("age") or [0, 0])[1] >= 12:
            quad = "mid_unbridged"      # 落在初中段：教材概念层还没建，不算结构差
        else:
            quad = "marble_only"
        mrows.append({"id": mid, "name": it["name"], "domain": it["domain_cn"],
                      "age": it.get("age"), "pre6": it.get("pre6", False),
                      "state": it["state"], "quad": quad, "kb": sup,
                      # borrowed = 这条判定靠的是**别的教材**（如湘教版补概率）。
                      # 单独记一列，是为了让「中国侧到底有没有这块内容」和
                      # 「人教这一版有没有这块内容」能分开看，不能混成一个数。
                      "borrowed": it.get("borrowed")})
    order = {"need": 0, "activity_supported": 1, "both": 2, "marble_only": 3, "mid_unbridged": 4, "covered_no_kb": 5}
    mrows.sort(key=lambda r: (order[r["quad"]], r["domain"], r["name"]))

    vcnt, qcnt = Counter(r["verdict"] for r in rows), Counter(r["quad"] for r in mrows)
    data = {"version": 1,
            "note": "课标↔Marble 经教材概念桥接：两边用同一张术语表打分（命中词写进结果，可逐条复核）。"
                    "『Marble 无』的严格含义是「教材概念层没落到 Marble 条目」，不等于 Marble 真没有。",
            "stats": {"kb": len(rows), "kbVerdict": dict(vcnt),
                      "marble": len(mrows), "marbleQuad": dict(qcnt),
                      "marbleBorrowed": sum(1 for r in mrows if r.get("borrowed"))},
            "kb2marble": rows, "marble2kb": mrows}
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(data, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------- md ----------
    L = ["# 课标「内容要求」↔ Marble 数学条目", "",
         "> 桥：课标条目 —术语命中→ 教材概念（`concepts.json`）—人工判定 `ours`→ Marble 条目。",
         "> 术语表见 `scripts/build_marble_curriculum_map.py` 的 `TERMS`；判定带命中词，可逐条复核。",
         "> **注意**：「Marble 无」的严格含义是「教材概念层没落到 Marble 条目」，不等于 Marble 真没有。", "",
         "## 这张表回答什么问题", "",
         "**Marble 有一条、人教版教材没编，中国课标要不要？** 四种组合，只有一种该补：", "",
         "- 课标要 + 教材没落实 → **need，必补**（有课标依据，教材缺）；",
         "- 课标要 + 教材有 → both，两边都有，不用动；",
         "- 课标不要 + 教材没有 → marble_only，Marble 自己多切的结构，**不补**（补了是超纲）；",
         "- 课标不要 + 教材编了 → covered_no_kb，教材自选内容，不冲突。", "",
         "### 按 Marble 领域看（只看小学段；初中段教材概念层没建，单列不判）", "",
         "按 `docs/math-taxonomy.md` 的树排：块 → 分支 → 子分支 → 域。"
         "**加粗行是小计**，判定的单位仍是域。", "",
         "| 域 / 子分支 | need 必补 | both | 教材自选 | Marble 独有 | 初中段待接 |",
         "| --- | --- | --- | --- | --- | --- |"]
    def _cnt(rows_):
        g = lambda q: sum(1 for r in rows_ if r["quad"] == q)
        return [g("need"), g("both"), g("covered_no_kb"), g("marble_only"), g("mid_unbridged")]

    def _band_line(label, rs):
        n = _cnt(rs)
        L.append("| **%s** | **%d** | **%d** | **%d** | **%d** | **%d** |" % tuple([label] + n))

    # 表按 docs/math-taxonomy.md 的树排：块 → 分支 → 子分支 → 域。带行只做小计。
    for _g in _gs:
        if _g["kind"] == "block":
            keys = {d for s2 in _g["subs"] for d in s2["domains"]}
            rs = [r for r in mrows if cn2key.get(r["domain"]) in keys]
            if rs:
                _band_line("%s、%s" % (_g["no"], _g["cn"]), rs)
        elif _g["kind"] == "branch":
            keys = {d for s2 in _g["subs"] for d in s2["domains"]}
            rs = [r for r in mrows if cn2key.get(r["domain"]) in keys]
            if rs:
                _band_line("　" + _g["cn"], rs)
        else:
            keys = set(_g["domains"])
            rs = [r for r in mrows if cn2key.get(r["domain"]) in keys]
            if rs:
                _band_line("　　" + _g["cn"], rs)
            _k2cn = {v: k for k, v in cn2key.items()}
            for cn in [_k2cn[k] for k in _g["domains"] if k in _k2cn]:
                drs = [r for r in mrows if r["domain"] == cn]
                if drs:
                    n = _cnt(drs)
                    L.append("| %s | %d | %d | %d | %d | %d |" % tuple([cn] + n))
    g = lambda q: sum(1 for r in mrows if r["quad"] == q)
    L += ["| **合计** | **%d** | **%d** | **%d** | **%d** | **%d** |"
          % (g("need"), g("both"), g("covered_no_kb"), g("marble_only"), g("mid_unbridged")), "",
          "## 一览", "",
         "| 课标条目 | 条数 | 含义 |", "| --- | --- | --- |",
         "| both | %d | 课标要、教材有概念、且落到 Marble |" % vcnt.get("both", 0),
         "| kb_only | %d | 课标要、教材有概念，但没落到 Marble（Marble 结构差候选） |" % vcnt.get("kb_only", 0),
         "| kb_unmatched | %d | 术语层面配不上教材概念（教材没编 or 说法不同，需人核） |" % vcnt.get("kb_unmatched", 0),
         "| out_of_scope | %d | 初中条目：教材概念层只到小学六年级，这条桥在初中段是断的，不判 |" % vcnt.get("out_of_scope", 0),
         "",
         "| Marble 条目 | 条数 | 含义 |", "| --- | --- | --- |",
         "| need | %d | 有课标支撑，但教材层没落实（state≠has）＝必补候选 |" % qcnt.get("need", 0),
         "| both | %d | 有课标支撑，教材也有（state=has） |" % qcnt.get("both", 0),
         "| marble_only | %d | 无课标支撑，教材层也没有＝Marble 多切出来的结构差（小学段） |" % qcnt.get("marble_only", 0),
         "| mid_unbridged | %d | 年龄上端 ≥12：落在初中段，教材概念层没建，不算结构差 |" % qcnt.get("mid_unbridged", 0),
         "| covered_no_kb | %d | 无课标支撑，但教材有＝教材自选 |" % qcnt.get("covered_no_kb", 0),
         "",
         "## Marble 必补候选（need：有课标支撑、教材层没落实）", ""]
    for r in [x for x in mrows if x["quad"] == "need"]:
        age = "%s–%s 岁" % tuple(r["age"]) if r["age"] else "—"
        mm = MARBLE_MANUAL.get(r["name"])
        tag = ("　→ **%s**" % mm[0]) if mm else "　→ 待人工判读"
        L.append("- **%s**（%s，%s，state=%s）%s" % (r["name"], r["domain"], age, r["state"], tag))
        L.append("  - 课标：%s" % "；".join(r["kb"]))
        if mm:
            L.append("  - 判读：%s" % mm[1])
    if any(x["quad"] == "need" for x in mrows):
        L += ["",
              "`need` 是候选池，不是结论：`need` 只说明「课标有依据、教材层没落到 state=has」，"
              "**不等于教材没编**（有的是 Marble 年龄切片差，有的是我方概念抽取漏）。逐条判读见上面每条的"
              "「判读」，真补课的两条写了补什么动作、插在哪册哪单元、达标标准与不补边界的拆解见 "
              "`docs/need-measurement-patches.md`。"]
    L.append("")

    L += ["## 课标条目逐条对位", "",
          "| 课标 | 部分·领域·学段 | 命中教材概念（分｜命中词） | Marble | 判定 |",
          "| --- | --- | --- | --- | --- |"]
    for r in rows:
        cs = "；".join("%s（%.1f｜%s）" % (c["name"][:14], c["score"], "、".join(c["terms"][:3]))
                      for c in r["concepts"][:2]) or "—"
        ms = "；".join("%s·%s" % (m["domain"], m["name"]) for m in r["marble"][:2]) or "—"
        L.append("| %s %s | %s·%s·%s | %s | %s | %s |"
                 % (r["id"], r["text"][:24].replace("|", "／"), r["part"], r["domain"], r["band"], cs, ms, r["verdict"]))
    L.append("")

    un = [r for r in rows if r["verdict"] == "kb_unmatched"]
    L += ["## 课标条目：术语层配不上教材概念（%d 条，需人核）" % len(un), "",
          "| 课标 | 部分·领域·学段 | 命中的术语 |", "| --- | --- | --- |"]
    for r in un:
        L.append("| %s %s | %s·%s·%s | %s |" % (r["id"], r["text"][:32].replace("|", "／"),
                                               r["part"], r["domain"], r["band"], "、".join(r["terms"]) or "无"))
    L.append("")
    # 人工判读：这几条逐条看过，结论写死在这里，重跑不会丢。按「页 + 文本前缀」认，
    # 不用 id（id 会因抽条数变化而后移）。
    MANUAL = [
        (19, "探索用数或符号表达简单情境中的变化规律",
         "**不补内容，是 Marble 的结构缺口**：Marble 把「排列规律」切在学前段——"
         "`Patterns & Sequences`（3–7 岁）、`Finding the repeating unit`（4–7 岁，state=none）；"
         "我方二年级下「用有余数的除法解决装盒、按规律排列」是同一血脉，但年龄落在 7–8。"
         "把这条挂过去会把一条学前条目抬成 need，所以不挂；结论是教材已编、Marble 段位错位、我方不补。"),
        (21, "会运用数描述生活情境中事物的特征",
         "**素养表述，不是内容点**：这句在描述「数感、推理意识」的养成，没有可教的具体内容。"
         "不计缺口。"),
        (24, "根据具体情境理解等式的基本性质",
         "**kb_only，不是教材没编**：教材六下「整理和复习」明确复习「等式的性质」"
         "（`concepts_supplement.json` c:sup-math-g6b-u7-s1，p80），正课单元（五上「用字母表示数和数量关系」）"
         "没抽成概念条。Marble 侧最接近的是加减域 `What the equals sign means`（已挂一年级概念），"
         "代数域没有独立条目。结论：补我方五上的概念条即可，不补课程内容。"),
    ]
    L += ["## 人工判读（已逐条核过）", ""]
    hitm = set()
    for r in rows:
        for pg, pref, note in MANUAL:
            if r["page"] == pg and r["text"].lstrip("（()）0123456789").startswith(pref[:10]):
                L.append("- **%s**（p.%d）%s" % (r["id"], pg, note))
                hitm.add((pg, pref))
    if not hitm:
        L.append("- （本轮没有命中任何人工判读条目，检查 MANUAL 的页码/前缀是否过期）")
    L.append("")

    L += ["## 怎么读「Marble 独有 %d 条」" % qcnt.get("marble_only", 0), "",
          "这批是「Marble 有一条、中国课标没要求、教材也没编」——**按本文口径一律不补**，"
          "补了就是超纲。但两类要分开看：", "",
          "- **数学思维域（Mathematical Thinking）** 里多数是元认知条目（自我检查、尝试不同策略、"
          "解释自己的思路），课标把这类写在「核心素养」而不是「内容要求」，所以落进 marble_only 是口径差，"
          "不代表该补内容；它们更适合进 `marble-cover.html` 的素养对照，不进知识点清单。",
          "- **其余域的 marble_only** 多为 Marble 把一条拆得比课标细（如测量域把「量长度」拆成估测、"
          "选单位、换算三类）。这类不补内容，但可以借它的切分粒度检查我方概念的颗粒度是否过粗。", ""]
    L.append(hsv.md_section_curric(CNMAP, HS))
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")

    # ---------- html ----------
    tokens = ""
    tk = os.path.join(ROOT, "web", "templates", "tokens.css")
    if os.path.exists(tk):
        tokens = open(tk, encoding="utf-8").read()

    def esc(s):
        return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    trs = []
    for r in rows:
        cs = "；".join("<b>%s</b>（%.1f｜%s）" % (esc(c["name"][:16]), c["score"], esc("、".join(c["terms"][:3])))
                      for c in r["concepts"][:2]) or "—"
        ms = "；".join("%s·%s" % (esc(m["domain"]), esc(m["name"])) for m in r["marble"][:3]) or "—"
        trs.append('<tr class="v-%s" data-v="%s" data-d="%s" data-p="%s"><td class="id">%s</td>'
                   '<td class="tx">%s</td><td class="cs">%s</td><td class="mb">%s</td>'
                   '<td class="vd"%s>%s</td></tr>'
                   % (r["verdict"], r["verdict"], esc(r["domain"]), r["part"], r["id"],
                      esc(r["text"]), cs, ms, tip(VD_TIP.get(r["verdict"], "")), r["verdict"]))
    mtrs = []
    for r in mrows:
        age = "%s–%s" % tuple(r["age"]) if r["age"] else "—"
        mtrs.append('<tr class="q-%s"><td class="dn">%s</td><td class="nm">%s</td><td class="ag"%s>%s</td>'
                    '<td class="st"%s>%s</td><td class="kb">%s</td><td class="qd"%s>%s</td></tr>'
                    % (r["quad"], esc(r["domain"]) +
                       '<i style="display:block;font-size:10.5px;color:#b3b3bb">%s</i>'
                       % esc(SUB_CN.get(r["domain"], "")), esc(r["name"]),
                       tip("年龄 %s 是 Marble 这条目自己的起点–终点（岁）；②G9＋③ 带里的条目多数落在 14–18 岁。"
                           % age) if age != "—" else "", age,
                       tip(ST_TIP.get(r["state"], "")), r["state"],
                       esc("、".join(r["kb"][:4])) or "—",
                       tip(_qd_tip(r["quad"], qcnt.get(r["quad"], 0))), r["quad"]))

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>课标内容要求 ↔ Marble 数学条目</title>
<style>
__TOKENS__
*{box-sizing:border-box}
body{background:var(--paper)}
.wrap{max-width:1240px;margin:0 auto;padding:32px 20px 70px}
.kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
h1{margin:0 0 10px;font-size:25px;line-height:1.34}
.lede{margin:0 0 14px;max-width:78ch;font-size:14px;color:#5f5f67}
.rule{margin:0 0 20px;padding-left:13px;border-left:2px solid var(--brand);font-size:12.6px;line-height:1.85;color:#6a6a72;max-width:82ch}
h2{font-size:16px;margin:28px 0 10px}
table{width:100%;border-collapse:collapse;font-size:12.4px;background:var(--card);border:1px solid var(--line);border-radius:6px;overflow:hidden}
th{text-align:left;font-weight:600;font-size:11.3px;color:#9a9aa2;padding:8px 10px;border-bottom:1px solid var(--line);background:#f4f5f7}
td{padding:7px 10px;border-bottom:1px solid rgba(0,0,0,.05);vertical-align:top;line-height:1.6}
.id{width:64px;color:#c9ccd4;font-size:11.3px}
.cs{width:27%;color:#4a5c4a}
.mb{width:23%;color:#2f4858}
.vd{width:96px;font-size:11.5px}
.v-both .vd{color:#1f7a45}.v-kb_only .vd{color:#8a5a12}.v-kb_unmatched .vd{color:#a03a3a}
.q-need td{background:#f4f5f7}.q-both td{background:#f4fbf6}
.st{width:52px}.ag{width:76px;color:#9a9aa2}.dn{width:110px;color:#8a5a12}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.chip{appearance:none;border:1px solid var(--line);background:var(--card);cursor:pointer;border-radius:999px;padding:5px 13px;font:inherit;font-size:12.5px;color:#6a6a72}
.chip.on{background:var(--brand);border-color:var(--brand);color:#fff;font-weight:600}
.hide{display:none}
.stats li[data-tip],[data-tip]{cursor:help}
[data-tip]:hover{text-decoration:underline dotted rgba(11,99,182,.45);text-underline-offset:3px}
.bdg{cursor:help}
.tip{position:fixed;z-index:99;max-width:310px;padding:9px 11px;border-radius:6px;
  background:#1b1b1f;color:#f6f6f8;font:400 12px/1.75 "Microsoft YaHei",sans-serif;
  white-space:pre-line;box-shadow:0 6px 22px rgba(0,0,0,.22);pointer-events:none}
</style></head><body class="subj-math"><div class="wrap">
<p class="kicker">基准 · 中国课标（义务教育 205 条 ＋ 高中数学 157 条） × 海外 Marble</p>
<h1>课标内容要求 <span style="color:#c9ccd4">↔</span> Marble 数学条目</h1>
<p class="lede">课标要什么、Marble 切到哪、教材编没编——三边对齐才知道「该不该补」。这张表里
课标 %d 条逐个给出命中教材概念（含命中词，可复核）、能落到哪些 Marble 条目，以及判定
（<b>判定、state、胶囊、年龄都能悬停</b>，气泡里给口径）。
<b>②G9＋③ 段（G9–G12 ＋ 大学预科）在页尾单独一节</b>：课标 157 条（必修＋选择性必修）→ Marble 104 条 → 我方 113 节。这一段就是<b>③ G10–G12 / AP 全段 ＋ ② G7–G9 里 G9 起点那部分</b>（合起来 14–18 岁），三段口径与 <a href="marble-cover.html">覆盖页</a>一致。</p>
<p class="rule">桥只有一条：课标条目 —术语→ 教材概念 —人工判定→ Marble 条目。
所以「Marble 无」的意思是<b>教材概念层没落到 Marble 条目</b>，不等于 Marble 真没有；
Marble 那边 state=has 才算教材真的编了。</p>

<h2>课标条目（%d）</h2>
<div class="chips" id="f">
  <button class="chip on" data-v="" data-tip="不过滤：220 条课标条目全部列出。">全部</button>
  <button class="chip" data-v="both" data-tip="只看 both：课标有要求、也能落到 Marble 条目——两边都有的那一批。">both 有对应</button>
  <button class="chip" data-v="kb_only" data-tip="只看 kb_only：课标有这条要求、教材概念层也命中，但没落到任何 Marble 条目——Marble 结构差候选。">kb_only 未落到 Marble</button>
  <button class="chip" data-v="kb_unmatched" data-tip="只看 kb_unmatched：课标这条要求连教材概念层都没命中——多为课标写过程/素养、教材编成活动，不是没有内容。">kb_unmatched 配不上</button>
</div>
<table><thead><tr><th>编号</th><th>课标内容要求（原文）</th><th data-tip="术语命中：课标这条要求里的关键词命中了教材概念层的哪些概念——括号里是匹配分（该概念的术语命中数）与命中的词，可逐条复核；一个都没命中就没有这一格。">命中教材概念（分｜命中词）</th><th data-tip="这条课标能落到哪些 Marble 条目（域·条目名），最多列 3 条；「—」＝没落到任何 Marble 条目。">落到 Marble</th><th data-tip="判定三档：both / kb_only / kb_unmatched，悬停任意一格看这一档的口径。">判定</th></tr></thead>
<tbody>__TRS__</tbody></table>

<h2>Marble 条目（514，按判定排序）</h2>
<p class="lede" style="margin-bottom:10px">need＝有课标支撑但教材层没落实（<b>必补候选</b>）；both＝有课标也有教材；
marble_only＝课标没要求、教材也没有（Marble 多切出来的）；covered_no_kb＝课标没要求但教材有。</p>
<table><thead><tr><th>领域</th><th>Marble 条目</th><th data-tip="Marble 条目自己的年龄区间（岁），来自 Marble 原表 topics.json；「—」＝原表没写年龄。">年龄</th><th data-tip="state 是 Marble 侧的三个档：has＝教材确实编了、form＝只到形式/初步体验、none＝Marble 有而教材没有。">state</th><th data-tip="这条 Marble 条目被哪些课标条目当成依据（课标编号，最多 4 条，按术语命中算）；「—」＝没有课标条目指向它。">课标依据</th><th data-tip="判定按有无课标支撑 × 教材 state 分成 both / need / marble_only / covered_no_kb / mid_unbridged，悬停任意一格看这一档的口径。">判定</th></tr></thead>
<tbody>__MTRS__</tbody></table>

__HS__
<p class="rule" style="margin-top:20px">数据：`data/derived/marble_curriculum_map.json`。术语表与阈值在
`scripts/build_marble_curriculum_map.py`。判定是<b>证据型</b>：命中词写在格子里，不同意就照词改。</p>
</div>
<script>
document.querySelectorAll('#f .chip').forEach(function(b){
  b.addEventListener('click',function(){
    document.querySelectorAll('#f .chip').forEach(function(x){x.classList.toggle('on',x===b)});
    var v=b.dataset.v;
    document.querySelectorAll('tbody tr').forEach(function(tr){
      if(!tr.dataset.v) return;
      tr.classList.toggle('hide', !!v && tr.dataset.v!==v);
    });
  });
});

/* 悬停解读（D-768）：把数字背后的算式与含义挂在 [data-tip] / svg g.bdg 上，
   与 marble-cover.html 同一套：气泡跟鼠标走，右侧不够翻左侧、下方不够翻上方，滚动即收。 */
(function(){
  var tip=document.createElement('div');
  tip.className='tip';
  tip.style.display='none';
  document.body.appendChild(tip);
  function host(el){
    while(el&&el!==document.body){
      if(el.getAttribute&&el.getAttribute('data-tip')) return el;
      el=el.parentNode;
    }
    return null;
  }
  function show(el,x,y){
    tip.textContent=el.getAttribute('data-tip');
    tip.style.display='block';
    var r=tip.getBoundingClientRect(),w=window.innerWidth,h=window.innerHeight;
    var left=x+16,top=y+18;
    if(left+r.width>w-8) left=Math.max(8,x-16-r.width);
    if(top+r.height>h-8) top=Math.max(8,y-18-r.height);
    tip.style.left=left+'px';tip.style.top=top+'px';
  }
  function hide(){tip.style.display='none';}
  document.addEventListener('mousemove',function(e){
    var el=host(e.target);
    if(el) show(el,e.clientX,e.clientY); else hide();
  });
  document.addEventListener('mouseleave',hide);
  window.addEventListener('scroll',hide,true);
  document.addEventListener('focusin',function(e){
    var el=host(e.target);
    if(el){var b=el.getBoundingClientRect();show(el,b.left,b.bottom+6);}
  });
  document.addEventListener('focusout',hide);
})();
</script></body></html>
"""
    html = (html.replace("__TOKENS__", tokens).replace("__TRS__", "".join(trs))
            .replace("__MTRS__", "".join(mtrs))
            .replace("__HS__", hsv.section_curric(CNMAP, HS))
            .replace("%d 条逐个给出", "%d 条逐个给出" % len(rows))
            .replace("课标条目（%d）", "课标条目（%d）" % len(rows)))
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    open(OUT_HTML, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 字节）" % (OUT_HTML, len(html.encode("utf-8"))))
    print("课标判定：", dict(vcnt))
    print("Marble 判定：", dict(qcnt))


if __name__ == "__main__":
    main()

