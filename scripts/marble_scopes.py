# -*- coding: utf-8 -*-
"""Marble 对照的四块 scope：数学 / 科学 / 历史 / 语文。

D-232 改动（原 D-227 的四块是「数学·小学 / 数学·初中 / 科学 / 历史」）：

  math  数学（人教 18 册，小学 + 初中合成一块）      Marble Mathematics 全量 514 条
  sci   科学（人教物理 3 册 + 化学 2 册）            Marble Science 560 条
  hist  历史（人教 6 册 34 单元 134 课）             Marble History 122 条
  chn   语文（人教 18 册）                          Marble English 327 条

为什么数学不再切小学 / 初中：同一套 taxonomy、同一个科目，切成两块只是换年龄带，
同一个领域能在两块里得出相反结论（几何在小学块「它细」，在初中块「我细」）——
那不是两个结论，是一个结论被尺子切成了两段。合成一块，Marble 侧取全量 514 条，
我方取 18 册全部条数，只看「按它的粒度切，每一块谁更细」。

为什么语文能对 Marble 的 English：两者都是母语课程，切的是同一种东西
（认字 / 词语 / 阅读 / 写作 / 口语 / 语法标点 / 书写 / 思维）。中文没有 phonics，
但有拼音与识字，落在它 Phonics & Word Reading 那一格；中文没有拼写测验，
字形辨误并进识字与书写，于是它 Spelling & Word Study 那一格我们空着——
空着是结论，不是漏数。

口径不混：每一块自己的 Marble 侧分母、自己的「我方」分母、自己的换算率。
判定阈值仍然是同一条（相对整体粒度偏离 ±8% / ±25%），四块可比。
"""
import json
import os
import re
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_marble_compare as M  # noqa: E402  数学那块直接用它的数据与主题表

SUPP = os.path.join(ROOT, "data", "derived", "concepts_supplement.json")
SCI_MAP = os.path.join(ROOT, "data", "derived", "marble_sci_map.json")
PHY_BOOKS = ("phy-g8a", "phy-g8b", "phy-g9c")
CHEM_BOOKS = ("chem-g9a", "chem-g9b")

SCI_CN = {
    "Organisms & Life Processes": "生物与生命过程",
    "Matter & Materials": "物质与材料",
    "Scientific Inquiry": "科学探究",
    "Ecosystems & Habitats": "生态系统与栖息地",
    "Forces & Motion": "力与运动",
    "Energy": "能量",
    "Volcanoes & Earthquakes": "火山与地震",
    "Weather & Climate": "天气与气候",
    "Dinosaurs & Paleontology": "恐龙与古生物",
    "Animals of the World": "世界动物",
    "Ocean Life": "海洋生命",
    "Space Exploration": "太空探索",
    "Waves, Light & Sound": "波·光·声",
    "Polar Regions": "极地",
    "Rainforests": "雨林",
    "The Human Body": "人体",
    "Insects & Minibeasts": "昆虫与小型动物",
    "Earth's Systems": "地球系统",
    "Space Systems & Earth's History": "天体系统与地球历史",
    "Design & Technology": "设计与技术",
}
HIST_CN = {
    "Antiquity": "上古（古埃及+希腊罗马）",
    "Ancient Greece & Rome": "古希腊与古罗马",
    "Ancient Egypt": "古埃及",
    "Medieval Times": "中古",
    "Modern History": "近现代",
    "Historical Thinking": "历史思维",
    "Family & Community History": "家庭与社区史",
    "Early Societies": "早期社会",
}
CHN_CN = {
    "Reading Comprehension": "阅读理解",
    "Grammar & Punctuation": "语法与标点",
    "Writing Composition": "写作",
    "Phonics & Word Reading": "字词认读",
    "Speaking & Listening": "口语交际",
    "Vocabulary": "词语积累",
    "Spelling & Word Study": "字形与词语",
    "English Thinking": "语文思维",
    "Handwriting & Transcription": "书写",
}


def judge(m, o, rate):
    """同一条判定：先按比例折算该有多少条，再看偏离百分比。"""
    want = o * rate
    gap = (m - want) if (o and m) else (m or -o)
    if o == 0:
        verdict = "只有它有"
    elif m == 0:
        verdict = "只有我有"
    else:
        dev = (m - want) / want
        if dev >= 0.25:
            verdict = "它细得多"
        elif dev >= 0.08:
            verdict = "它略细"
        elif dev > -0.08:
            verdict = "相当"
        elif dev > -0.25:
            verdict = "我略细"
        else:
            verdict = "我细得多"
    return {"want": want, "gap": gap, "verdict": verdict,
            "dev": ((m - want) / want) if (o and m) else None,
            "ratio": (m / o if o else None)}


def _finish(rows):
    rows.sort(key=lambda r: (-r["mar"], r["domain"]))
    return rows


# ---------------- 数学（人教 18 册 × Marble Mathematics 全量） ----------------
#: D-724：Marble 原表只有 12 个平级 domain、人教只有 23 个主题，缺的是上面两级。
#: 块 / 分支 / 子分支这层由 math_taxonomy.py 按数学学科体系补；子分支里若有多个域，
#: 再展开成「一个域一行、各自两条」——「算术 · 加减 43 / 14」这样的子集行才带得出条数。


def _math_tree(mar, our_theme, sup_theme, rate):
    """按 math_taxonomy.BLOCKS 排绘制序列：块带 → 分支带 → 子分支（域行 / 补位行）→ 结构位小字。

    三层各管一件事：块带与分支带只做小计、不画条（父级 = 孩子相加，画条会跟子行混读）；
    子分支带是多域的那些（算术 6 格、欧几里得几何 2 格），下挂域行；
    域行是唯一有双条与判定的层，补位行（数论 / 解析几何）只有我方条数。
    四道闸门：12 个域各挂一次、23 个主题各挂一次、子分支袋里每个主题的域要在袋内、
    每一层小计等于孩子之和。
    """
    import math_taxonomy as MT

    bad = MT.check()
    if bad:
        raise SystemExit("分类树自检不过（细则：python scripts/math_taxonomy.py）："
                         + "；".join(bad))
    tdom = {k: v["domain"] for k, v in
            json.load(open(M.CFG, encoding="utf-8"))["themes"].items()}
    marbles, themes = MT.collect_marbles(), MT.collect_themes()
    dup_m = [d for d, n in collections.Counter(marbles).items() if n > 1]
    dup_t = [d for d, n in collections.Counter(themes).items() if n > 1]
    if dup_m:
        raise SystemExit("Marble 域被挂进了两个子分支：%s" % "、".join(dup_m))
    if dup_t:
        raise SystemExit("人教主题被挂进了两个子分支：%s" % "、".join(dup_t))
    lost_m = [d for d in mar if d not in marbles]
    lost_t = [t for t in our_theme if t not in themes]
    if lost_m:
        raise SystemExit("Marble 域没挂进分类树：%s" % "、".join(lost_m))
    if lost_t:
        raise SystemExit("人教主题没挂进分类树：%s" % "、".join(lost_t))

    leaves = []

    def cnt(t):
        return our_theme.get(t, 0) + sup_theme.get(t, 0), sup_theme.get(t, 0)

    def mk(cn, en, doms, tlist, fill=False, ind=False, dom=""):
        m = sum(mar.get(d, 0) for d in doms)
        o = sum(cnt(t)[0] for t in tlist)
        sp = sum(cnt(t)[1] for t in tlist)
        kids = [{"cn": t, "n": cnt(t)[0], "sup": cnt(t)[1]} for t in tlist if cnt(t)[0]]
        kids.sort(key=lambda k: -k["n"])
        r = {"kind": "leaf", "cn": cn, "en": en, "zh": True, "mar": m, "our": o,
             "sup": sp, "themes": kids, "fill": fill, "ind": ind, "dom": dom}
        r.update(judge(m, o, rate))
        leaves.append(r)
        return r

    def sub_rows(s):
        """一个子分支 → 行：单域 / 补位直接一行；多域给一条带 + 每个域一行。"""
        doms, tlist = s.get("marble", []), s.get("themes", [])
        if len(doms) <= 1:
            return [mk(s["cn"], s["en"], doms, tlist, bool(s.get("fill")),
                       dom=doms[0] if doms else "")]
        out_bad = [t for t in tlist if tdom.get(t) not in doms]
        if out_bad:
            raise SystemExit("子分支「%s」里有主题的域不在袋内：%s" % (s["cn"], "、".join(out_bad)))
        kids = [mk(M.DOMAIN_CN.get(d, d), d, [d], [t for t in tlist if tdom.get(t) == d],
                   ind=True) for d in doms]
        band = {"kind": "mid", "cn": s["cn"], "en": s["en"], "n": len(doms),
                "mar": sum(mar.get(d, 0) for d in doms),
                "our": sum(cnt(t)[0] for t in tlist)}
        if band["mar"] != sum(k["mar"] for k in kids) or band["our"] != sum(k["our"] for k in kids):
            raise SystemExit("子分支带与域行合计不等：%s" % s["cn"])
        return [band] + kids

    def total(items):
        m = o = 0
        for it in items:
            if it[0] == "rows":
                for r in it[1]:
                    if r.get("kind") in (None, "leaf"):   # 带行只做小计，别重复计入
                        m += r["mar"]
                        o += r["our"]
            elif it[0] == "br":
                a, c = total(it[2])
                m += a
                o += c
        return m, o

    tree, blocks = [], []
    for b in MT.BLOCKS:
        items = [("rows", sub_rows(s)) for s in b.get("subs", [])]
        for br in b.get("branches", []):
            if br.get("subs"):
                items.append(("br", br, [("rows", sub_rows(s)) for s in br["subs"]]))
            else:
                items.append(("grey", "本学段不涉及：%s（%s）"
                              % (br["cn"], " · ".join(br.get("empty") or []))))
        seq = []
        for it in items:
            if it[0] == "rows":
                seq.extend(it[1])
            elif it[0] == "grey":
                seq.append({"kind": "grey", "text": it[1]})
            else:
                br, inner = it[1], it[2]
                a, c = total(inner)
                seq.append({"kind": "sub", "cn": br["cn"], "en": br["en"],
                            "n": len(inner), "mar": a, "our": c})
                for x in inner:
                    seq.extend(x[1])
        if b.get("empty"):
            seq.append({"kind": "grey",
                        "text": "本学段不涉及：" + " · ".join(b["empty"])})
        bm = sum(r["mar"] for r in seq if r.get("kind") in (None, "leaf"))
        bo = sum(r["our"] for r in seq if r.get("kind") in (None, "leaf"))
        blocks.append({"no": b["no"], "cn": b["cn"], "en": b["en"], "mar": bm, "our": bo})
        tree.append({"kind": "block", "cn": "%s、%s" % (b["no"], b["cn"]), "en": b["en"],
                     "mar": bm, "our": bo})
        tree.extend(seq)

    if sum(b["mar"] for b in blocks) != len(M.mall):
        raise SystemExit("块小计与 Marble 总数不等：%d vs %d"
                         % (sum(b["mar"] for b in blocks), len(M.mall)))
    if sum(b["our"] for b in blocks) != sum(our_theme.values()) + sum(sup_theme.values()):
        raise SystemExit("块小计与我方总数不等：%d vs %d"
                         % (sum(b["our"] for b in blocks),
                            sum(our_theme.values()) + sum(sup_theme.values())))
    return tree, leaves, blocks


def _n_edges():
    deps = json.load(open(os.path.join(M.os.path.dirname(M.MARBLE), "dependencies.json"),
                          encoding="utf-8"))["dependencies"]
    ids = {x["id"] for x in M.mall}
    return sum(1 for e in deps if e["topicId"] in ids)


def build_math():
    data = json.load(open(M.CONCEPTS, encoding="utf-8"))

    def ok(c):
        return (c["subject"] == "math" and c["type"] in ("concept", "skill")
                and M.UNIT_THEME.get(c["unit_id"]) not in (None, "综合实践"))

    main = [c for c in data["concepts"] if ok(c)]
    sup = [c for c in json.load(open(SUPP, encoding="utf-8"))["concepts"] if ok(c)]
    # 湘教补充册（-hn）不属于「人教版数学」，单列出来，不进对照分母
    main = [c for c in main if not c["book_id"].endswith("-hn")]
    sup = [c for c in sup if not c["book_id"].endswith("-hn")]

    mar = collections.Counter(x["domain"] for x in M.mall)
    our_theme = collections.Counter(M.UNIT_THEME[c["unit_id"]] for c in main)
    sup_theme = collections.Counter(M.UNIT_THEME[c["unit_id"]] for c in sup)
    rate = len(M.mall) / float(len(main) + len(sup))
    tree, leaves, blocks = _math_tree(mar, our_theme, sup_theme, rate)
    # 域级 rows：树渲染不用它，但说明文字要按域取数（加减多少条、分数多少条）。
    # 从树里的域行取，条数与图上完全一致（含「因数与倍数→数论」这类归位后的口径）。
    rows = []
    for r in leaves:
        d = r["en"] if r["en"] in M.DOMAIN_CN else r.get("dom")
        if not d:
            continue
        rows.append({"domain": d, "cn": M.DOMAIN_CN.get(d, ""), "mar": r["mar"],
                     "our": r["our"], "orig": r["our"] - r["sup"], "sup": r["sup"],
                     "verdict": r["verdict"], "gap": r["gap"], "dev": r["dev"],
                     "ratio": r["ratio"], "want": r["want"]})
    rows.sort(key=lambda x: (-x["mar"], x["domain"]))
    return dict(
        id="math", kind="math", title="数学（人教 18 册 ＋ 高中 5 册）",
        band="它 3–15 岁 ＋ 14–18 岁 · 我 6–15 岁 ＋ 15–18 岁",
        tree=tree, leaves=leaves, blocks=blocks, rows=rows,
        n_mar=len(M.mall), n_our=len(main) + len(sup),
        n_orig=len(main), n_sup=len(sup), rate=rate,
        n_all=len(M.mall), n_edges=_n_edges(),
        n_books=len({c["book_id"] for c in main}),
        n_units=len({c["unit_id"] for c in main}),
        n_pri_books=len({c["book_id"] for c in main if (c.get("grade") or 0) <= 6}),
        n_jun_books=len({c["book_id"] for c in main if (c.get("grade") or 0) >= 7}),
        n_pri=sum(1 for c in main + sup if (c.get("grade") or 0) <= 6),
        n_jun=sum(1 for c in main + sup if (c.get("grade") or 0) >= 7),
    )


math = build_math()


# ---------------- 科学（人教物理 + 化学） ----------------
def build_sci():
    cfg = json.load(open(SCI_MAP, encoding="utf-8"))
    per = collections.Counter()      # domain -> goals
    units_of = collections.defaultdict(list)
    n_units = 0
    books = []
    goals_by_tag = collections.Counter()
    for tag, books_ in (("phy", PHY_BOOKS), ("chem", CHEM_BOOKS)):
        for b in books_:
            idx = json.load(open(os.path.join(
                ROOT, "data", "derived", tag, b, "knowledge_index.json"), encoding="utf-8"))
            books.append(b)
            for u in idx["units_detail"]:
                key = "%s:%d" % (tag, u["no"])
                d = cfg["units"].get(key)
                if not d:
                    raise SystemExit("单元没挂 Marble domain：%s（%s %s）" % (key, b, u["name"]))
                g = len(u.get("goals") or [])
                per[d] += g
                goals_by_tag[tag] += g
                units_of[d].append("%s" % u["name"])
                n_units += 1
    mt = json.load(open(M.MARBLE, encoding="utf-8"))["topics"]
    sci = [x for x in mt if x["subject"] == "Science"]
    mar = collections.Counter(x["domain"] for x in sci)
    rate = len(sci) / float(sum(per.values()))
    rows = []
    for d in sorted(set(list(mar) + list(per))):
        m, o = mar.get(d, 0), per.get(d, 0)
        row = {"domain": d, "cn": SCI_CN.get(d, ""), "mar": m, "our": o,
               "orig": o, "sup": 0, "units": units_of.get(d, [])}
        row.update(judge(m, o, rate))
        rows.append(row)
    return {"id": "sci", "kind": "sci", "title": "科学（物理 + 化学）", "band": "5–13 岁",
            "rows": _finish(rows), "n_mar": len(sci), "n_our": sum(per.values()),
            "n_orig": sum(per.values()), "n_sup": 0, "rate": rate,
            "n_units": n_units, "n_books": len(books),
            "n_dom_mar": len(mar), "n_dom_our": len(per),
            "n_phy_goals": goals_by_tag["phy"], "n_chem_goals": goals_by_tag["chem"]}


sci = build_sci()


# ---------------- 历史（人教 6 册 × Marble History） ----------------
# 尺子换成「时代」：把 Marble 的「古埃及」+「古希腊罗马」并成一格「上古」，其余 5 域沿用它的原域。
# 这样人教 34 个单元一个不漏——秦汉—明清不再是「落不进」的灰桶，而是按内部时序摊开：
# 夏商周/秦汉 → 上古（与古埃及、罗马同期），魏晋—清 → 中古（与欧洲中世纪同期）。
# 但并完必须承认：只有「上古」「中古」两格是同内容同期，另外四格名字一样、装的东西不一样。
ANTIQ = "Antiquity"
HIST_MERGE = {"Ancient Egypt": ANTIQ, "Ancient Greece & Rome": ANTIQ}
HIST_UNITS = {
    # 七年级上：史前到南北朝
    "hist-g7a:1": "Early Societies",          # 史前时期：原始社会与中华文明的起源
    "hist-g7a:2": ANTIQ,                      # 夏商周时期（与古埃及同期）
    "hist-g7a:3": ANTIQ,                      # 秦汉时期（与罗马同期）
    "hist-g7a:4": "Medieval Times",           # 三国两晋南北朝
    # 七年级下：隋唐到明清
    "hist-g7b:1": "Medieval Times",           # 隋唐
    "hist-g7b:2": "Medieval Times",           # 辽宋夏金元
    "hist-g7b:3": "Medieval Times",           # 明清（至鸦片战争前）—— 帝制后期，按「中古 5–19 世纪」宽口径
    # 八年级上：中国近现代（前 7 单元）
    "hist-g8a:1": "Modern History", "hist-g8a:2": "Modern History",
    "hist-g8a:3": "Modern History", "hist-g8a:4": "Modern History",
    "hist-g8a:5": "Modern History", "hist-g8a:6": "Modern History",
    "hist-g8a:7": "Modern History",
    # 八年级下：中华人民共和国史
    "hist-g8b:1": "Modern History", "hist-g8b:2": "Modern History",
    "hist-g8b:3": "Modern History", "hist-g8b:4": "Modern History",
    "hist-g8b:5": "Modern History", "hist-g8b:6": "Modern History",
    "hist-g8b:7": "Modern History",
    # 九年级上：世界古代—近代
    "hist-g9a:1": ANTIQ,                      # 文明的产生和古代亚非文明
    "hist-g9a:2": ANTIQ,                      # 古代欧洲文明（古典希腊罗马，与它的古希腊罗马同段）
    "hist-g9a:3": "Medieval Times",           # 封建时代的欧洲
    "hist-g9a:4": "Medieval Times",           # 中古时期的亚洲、非洲和美洲
    "hist-g9a:5": "Modern History", "hist-g9a:6": "Modern History",
    "hist-g9a:7": "Modern History",
    # 九年级下：世界现代
    "hist-g9b:1": "Modern History", "hist-g9b:2": "Modern History",
    "hist-g9b:3": "Modern History", "hist-g9b:4": "Modern History",
    "hist-g9b:5": "Modern History", "hist-g9b:6": "Modern History",
}
# 图的固定顺序按时代排，不按条数排
HIST_ORDER = ("Early Societies", ANTIQ, "Medieval Times", "Modern History",
              "Historical Thinking", "Family & Community History")
# 只有这两格算倍率：同内容、同期。其余四格写清各讲什么，不给倍数。
HIST_CMP = (ANTIQ, "Medieval Times")
# 「它讲什么」——据 data/cache/marble/topics.json 的 122 条条目名归纳，不是按域名猜
HIST_WHAT = {
    "Early Societies": "加拿大 First Nations / Inuit 社区生活、早期社群领袖",
    ANTIQ: "古埃及 30 条（尼罗河、法老、金字塔、象形文字）+ 古希腊罗马 31 条（城邦、军团、神话、民主）",
    "Medieval Times": "英国中世纪：城堡、骑士、1066、大宪章、黑死病、印刷术与文艺复兴",
    "Modern History": "澳洲 1788 英国殖民、1901 联邦与宪法、移民；加拿大新法兰西、1780–1850 社区、Métis",
    "Historical Thinking": "读史料、判因果、时序与变迁",
    "Family & Community History": "口述史、家史、社区变迁",
}
# 「我们讲什么」——单元数与课数对齐上面的挂法
HIST_OURS = {
    "Early Societies": "史前时期 1 单元 3 课（元谋人、北京人、仰韶与龙山）",
    ANTIQ: "夏商周 5 + 秦汉 7 + 古代亚非 4 + 古代欧洲 2 = 4 单元 18 课",
    "Medieval Times": "魏晋南北朝 6 + 隋唐 7 + 辽宋金元 7 + 明清 8 + 封建欧洲 3 + 中古亚非美 3 = 6 单元 34 课",
    "Modern History": "中国近现代 22+24 课（八上 7 单元 + 八下 7 单元）+ 世界近现代 33 课（九上 5–7、九下 1–6）= 23 单元 79 课",
    "Historical Thinking": "无独立单元（散在各单元「材料研读」「问题思考」栏目里）",
    "Family & Community History": "无",
}
HIST_BOOKS = ("hist-g7a", "hist-g7b", "hist-g8a", "hist-g8b", "hist-g9a", "hist-g9b")
NO_DOM = "（它的域里没有这一格）"


def build_hist():
    mt = json.load(open(M.MARBLE, encoding="utf-8"))["topics"]
    hist = [x for x in mt if x["subject"] == "History"]
    # 古埃及 + 古希腊罗马并成一格「上古」，其余 5 域沿用原域
    mar = collections.Counter(HIST_MERGE.get(x["domain"], x["domain"]) for x in hist)
    per = collections.Counter()        # 时代 -> 课数
    units_of = collections.defaultdict(list)
    n_units = n_lessons = 0
    for b in HIST_BOOKS:
        ol = json.load(open(os.path.join(ROOT, "data", "derived", "hist", b, "outline.json"),
                            encoding="utf-8"))
        for u in ol["units"]:
            key = "%s:%s" % (b, u["no"])
            if key not in HIST_UNITS:
                raise SystemExit("历史单元没挂域：%s（%s）" % (key, u["name"]))
            d = HIST_UNITS[key]
            n = len(u.get("lessons") or [])
            per[d] += n
            n_units += 1
            n_lessons += n
            units_of[d].append(u["name"])
    rate = len(hist) / float(n_lessons)
    rows = []
    for d in HIST_ORDER:
        m, o = mar.get(d, 0), per.get(d, 0)
        row = {"domain": d, "cn": HIST_CN.get(d, ""), "mar": m, "our": o,
               "orig": o, "sup": 0, "units": units_of.get(d, []),
               "what": HIST_WHAT.get(d, ""), "ours": HIST_OURS.get(d, ""),
               "src": ("Ancient Egypt + Ancient Greece & Rome" if d == ANTIQ else ""),
               "cmp": d in HIST_CMP}
        if row["cmp"]:
            row.update(judge(m, o, rate))
        else:
            # 名字一样、装的东西不一样：条数照列，但不折算倍率
            row.update({"want": None, "gap": 0, "dev": None, "ratio": None,
                        "verdict": ("只有它有" if o == 0 else "同名异实")})
        rows.append(row)
    ages = [(x["ageRangeStart"], x["ageRangeEnd"]) for x in hist]
    return {"id": "hist", "kind": "hist", "title": "历史（人教 6 册）",
            "band": "%d–%d 岁" % (min(a for a, _ in ages), max(b for _, b in ages)),
            "rows": rows, "n_mar": len(hist), "n_our": n_lessons,
            "n_orig": n_lessons, "n_sup": 0, "rate": rate,
            "n_units": n_units, "n_books": len(HIST_BOOKS), "n_lessons": n_lessons,
            "n_dom_mar": len([d for d in HIST_ORDER if mar.get(d)]),
            "n_dom_our": len([d for d in HIST_ORDER if per.get(d)]),
            "n_cmp": len(HIST_CMP), "n_unmapped": 0, "n_unmapped_units": 0}


hist = build_hist()


# ---------------- 语文（人教 18 册 × Marble English） ----------------
PRON = "Phonics & Word Reading"
HAND = "Handwriting & Transcription"
SPELL = "Spelling & Word Study"
VOCAB = "Vocabulary"
READ = "Reading Comprehension"
WRITE = "Writing Composition"
GRAM = "Grammar & Punctuation"
SPEAK = "Speaking & Listening"
THINK = "English Thinking"

PRI_BOOKS = ("chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b", "chn-g3a", "chn-g3b",
             "chn-g4a", "chn-g4b", "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b")
JUN_BOOKS = ("chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b")


def cls_goal(g):
    """小学：一条单元目标 → 一个域。顺序即优先级，靠教材栏目词，不靠语义猜。"""
    t = g.get("type") or ""
    s = g.get("text") or ""
    if t in ("pinyin_letter", "pinyin_syllable"):
        return PRON
    if t == "write_char":
        return HAND
    if t == "read_char":
        return PRON
    if any(k in s for k in ("口语交际", "口语表达", "讲述", "复述", "交流", "倾听",
                            "说话", "演讲", "商量", "请教的语气")):
        return SPEAK
    if any(k in s for k in ("习作", "写话", "写作", "写一篇", "仿写", "续写", "日记",
                            "书信", "练笔", "写一段")):
        return WRITE
    if any(k in s for k in ("标点", "句号", "问号", "感叹号", "句式", "病句", "修辞",
                            "句段", "词语运用", "词句段", "引号", "冒号")):
        return GRAM
    # D-706：READ 提到 VOCAB 之前。原先「词」先判，把小学模板句「学习《…》，正确、流利地
    # 朗读，读准生字新词」85 条全吞进「词语积累」（占该域 162 条的 52%）——主体动作是朗读，
    # 「读准生字新词」只是其中的状语词组。复核实测：只有这 85 条换域，没有别的目标被误伤。
    if any(k in s for k in ("阅读", "朗读", "默读", "课文", "理解", "概括", "体会",
                            "感受", "赏析", "整本书", "快乐读书吧", "名著", "古诗",
                            "文言", "背诵")):
        return READ
    if any(k in s for k in ("词", "成语", "积累", "日积月累", "字词", "多音字")):
        return VOCAB
    return THINK if t == "culture" else READ


def cls_item(it):
    """初中：一条单元条目（课文 / 写作 / 综合实践 …）→ 一个域。"""
    k = it.get("kind") or ""
    if k in ("写作",):
        return WRITE
    if k in ("口语交际",):
        return SPEAK
    if k in ("综合性学习", "专题学习活动", "任务一", "任务二", "任务三"):
        return THINK
    if k in ("识字",):
        return PRON
    if k in ("写字",):
        return HAND
    # 课文 / 阅读综合实践 / 名著导读 / 整本书阅读 / 课外古诗词诵读
    return READ


def build_chn():
    per = collections.Counter()
    n_pri_goals = n_jun_items = n_units = 0
    n_pri_units = n_jun_units = 0
    for b in PRI_BOOKS:
        j = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                        "knowledge_index.json"), encoding="utf-8"))
        for u in j["units"]:
            n_units += 1
            n_pri_units += 1
            for g in u.get("goals") or []:
                per[cls_goal(g)] += 1
                n_pri_goals += 1
    for b in JUN_BOOKS:
        j = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                        "outline.json"), encoding="utf-8"))
        for u in j["units"]:
            n_units += 1
            n_jun_units += 1
            for it in u.get("items") or []:
                per[cls_item(it)] += 1
                n_jun_items += 1
    mt = json.load(open(M.MARBLE, encoding="utf-8"))["topics"]
    eng = [x for x in mt if x["subject"] == "English"]
    mar = collections.Counter(x["domain"] for x in eng)
    n_our = n_pri_goals + n_jun_items
    rate = len(eng) / float(n_our)
    rows = []
    for d in sorted(set(list(mar) + list(per)), key=lambda k: (-mar.get(k, 0), k)):
        m, o = mar.get(d, 0), per.get(d, 0)
        row = {"domain": d, "cn": CHN_CN.get(d, ""), "mar": m, "our": o,
               "orig": o, "sup": 0}
        row.update(judge(m, o, rate))
        rows.append(row)
    ages = [(x["ageRangeStart"], x["ageRangeEnd"]) for x in eng]
    return {"id": "chn", "kind": "chn", "title": "语文（人教 18 册）",
            "band": "%d–%d 岁" % (min(a for a, _ in ages), max(b for _, b in ages)),
            "rows": _finish(rows), "n_mar": len(eng), "n_our": n_our,
            "n_orig": n_our, "n_sup": 0, "rate": rate,
            "n_units": n_units, "n_books": len(PRI_BOOKS) + len(JUN_BOOKS),
            "n_pri_goals": n_pri_goals, "n_jun_items": n_jun_items,
            "n_pri_units": n_pri_units, "n_jun_units": n_jun_units,
            "n_dom_mar": len(mar), "n_dom_our": len(per)}


chn = build_chn()


# ---------------- 英语（人教 11 册 × Marble English） ----------------
# D-239：和语文共用同一把尺子（同一批 327 条 Marble English、同一组 9 个 domain），
# 但两边不是同一门课：语文是母语课，英语是外语课。所以两块各用自己的分母与换算率，
# **横向不可比**——「语文阅读比它细」与「英语口语比它粗」不能放进一句话里。
# 中文名也分开：它的「English Thinking」在语文叫「语文思维」、在英语叫「育人探究」。
EN_DOM_CN = {
    "Speaking & Listening": "口语交际",
    "Grammar & Punctuation": "语法与标点",
    "English Thinking": "育人探究",
    "Writing Composition": "写作",
    "Reading Comprehension": "阅读理解",
    "Vocabulary": "词汇",
    "Phonics & Word Reading": "字母与拼读",
    "Spelling & Word Study": "拼写",
    "Handwriting & Transcription": "书写",
}
# 英语单元目标是一句「能做什么」，域按教材动词判。语法只认术语，不认 \buse\b——
# 「use computers properly / use English expressions」是交际，不是语法。
_EN_GRAM = ("tense", "voice", "clause", "pronoun", "preposition", "conjunction",
            "superlative", "comparative", "infinitive", "imperative", "adverb",
            "quantifier", "structure", "possessive", "countable", "uncountable",
            "exclamatory", "adjective", "be going to", "frequency words",
            "identify ownership", "express dates", "express duration")


# 英语逐条迁移判定（D-663）：415 条 = base 327 + HS 88，三类 verdict 见
# scripts/build_marble_en_index.py 文件头。这块不出「缺/更细」，只出条数比与三类计数。
ENG_IDX = os.path.join(ROOT, "data", "derived", "marble_en_index.json")


def _en_scale():
    """全站英语规模：data/derived/en/<book>/section_links.json 的 units（28 册 251 单元）。"""
    books = units = 0
    d = os.path.join(ROOT, "data", "derived", "en")
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isdir(p) or name.startswith("_"):
            continue
        f = os.path.join(p, "section_links.json")
        if not os.path.exists(f):
            continue
        books += 1
        units += len(json.load(open(f, encoding="utf-8"))["units"])
    return books, units


def cls_en(c):
    """一条英语单元目标 → Marble English 的一个域。顺序即优先级。"""
    t = (c.get("name") or "").strip().lower()
    if t.startswith("read letters") or "letters and sounds" in t or "phonic" in t:
        return PRON
    if "spell" in t:
        return SPELL
    if t.startswith("write letters") or "handwriting" in t or t.startswith("copy "):
        return HAND
    if re.search(r"\bwrite\b|\bwriting\b|book report|diary|resolution|personal profile", t):
        return WRITE
    if any(k in t for k in _EN_GRAM):
        return GRAM
    if re.search(r"\bread\b|\breading\b|literature|passage|comprehension|\bbooks\b", t):
        return READ
    # 小学大量目标是「认词、说得出这一串词」（Name school things / Count from 1 to 10），
    # 教材写在词汇栏，不是交际栏。带 explain 的是「说观点」，留在口语里。
    if re.match(r"^(name|count|add)\b", t) and "explain" not in t:
        return VOCAB
    if any(k in t for k in ("explore", "discover", "understand", "reflect", "find out",
                            "learn about", "learn how", "make predictions")):
        return THINK
    return SPEAK


def build_eng():
    cs = json.load(open(os.path.join(ROOT, "data", "derived", "concepts.json"),
                        encoding="utf-8"))["concepts"]
    per = collections.Counter()
    books, units = set(), set()
    n_pri = n_jun = 0
    for c in cs:
        if c.get("subject") != "en" or not c.get("grade") or c.get("semester") not in ("a", "b"):
            continue
        per[cls_en(c)] += 1
        books.add(c["book_id"])
        units.add((c["book_id"], c.get("unit_name")))
        if c["grade"] <= 6:
            n_pri += 1
        else:
            n_jun += 1
    # Marble 侧：base 327（3–14 岁，英国国家课程识字路线）+ HS 88（14–18 岁，CCSS ELA）。
    # 语文那块只用 base 327（母语课对 K–8），英语这块要用全 415 条——高中册正好落在 14–18 岁。
    idx = json.load(open(ENG_IDX, encoding="utf-8"))
    ts = idx["topics"]
    mar = collections.Counter(t["domain"] for t in ts)
    verd = collections.Counter(t["verdict"] for t in ts)
    dom_cn = idx["meta"]["domains"]
    vdom = collections.Counter()
    for t in ts:
        vdom[(t["domain"], t["verdict"])] += 1
    n_our = n_pri + n_jun
    n_all_books, n_all_units = _en_scale()
    rows = []
    for d in sorted(set(list(mar) + list(per)), key=lambda k: (-mar.get(k, 0), k)):
        m, o = mar.get(d, 0), per.get(d, 0)
        # 这一块不出「缺 / 更细」：条数差是登记粒度差（它一条 = 一个能力点，我一条 = 一个单元目标），
        # 出成「缺 +85」会被读成教学缺口。徽章只给两侧条数比，判定交给逐条迁移三类。
        rows.append({"domain": d, "cn": dom_cn.get(d) or EN_DOM_CN.get(d, ""), "mar": m, "our": o,
                     "orig": o, "sup": 0,
                     "gran": (m / float(o)) if o else None,
                     "t": vdom.get((d, "transferable"), 0),
                     "a": vdom.get((d, "adapt"), 0),
                     "na": vdom.get((d, "not_applicable"), 0)})
    return {"id": "eng", "kind": "eng",
            "title": "英语（28 册 · 概念层已建 %d 册）" % len(books),
            "band": "%d–%d 岁" % (min(t["age_start"] for t in ts), max(t["age_end"] for t in ts)),
            "rows": _finish(rows), "n_mar": len(ts), "n_our": n_our,
            "n_base": idx["meta"]["n_base"], "n_hs": idx["meta"]["n_hs"],
            "n_t": verd.get("transferable", 0), "n_a": verd.get("adapt", 0),
            "n_na": verd.get("not_applicable", 0),
            "n_units": len(units), "n_books": len(books),
            "n_all_units": n_all_units, "n_all_books": n_all_books,
            "n_pri": n_pri, "n_jun": n_jun,
            "n_dom_mar": len(mar), "n_dom_our": len(per),
            "rate": len(ts) / float(n_our)}


eng = build_eng()

SCOPES = [math, sci, hist, chn, eng]
BY_ID = {s["id"]: s for s in SCOPES}

if __name__ == "__main__":
    for s in SCOPES:
        print("## %-24s Marble %3d / 我 %3d  换算率 %s"
              % (s["title"], s["n_mar"], s["n_our"],
                 ("%.2f" % s["rate"]) if s["rate"] else "—"))
        for r in s["rows"]:
            tag = r.get("verdict") or ("×%.1f" % r["gran"] if r.get("gran") else "仅它有")
            print("   %-42s %3d / %3d  %s" % (r["domain"], r["mar"], r["our"], tag))
