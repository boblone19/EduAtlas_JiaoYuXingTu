# -*- coding: utf-8 -*-
"""Marble 对照的四个 scope：数学·小学 / 数学·初中 / 科学 / 历史。

D-227：这张图原来只有「数学 × 小学六年」一层，标题写着「同样六年」。
现在拆成四块，各用各的尺子，页面上分栏摆：

  math_pri  数学 · 小学（1–6 年级 / 6–12 岁）  Marble 5–13 岁
  math_jun  数学 · 初中（7–9 年级 / 12–15 岁） Marble 11–16 岁
  sci       科学（人教物理 3 册 + 化学 2 册）  Marble Science 5–13 岁
  hist      历史（我方暂无册，只有它有）        Marble History 5–13 岁

口径不混：每一块自己的 Marble 侧年龄带、自己的「我方」分母、自己的换算率。
判定阈值仍然是同一条（相对整体粒度偏离 ±8% / ±25%），四块可比。
"""
import json
import os
import sys
import collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_marble_compare as M  # noqa: E402  数学·小学那一层直接用它的结果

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
    "Ancient Greece & Rome": "古希腊与古罗马",
    "Ancient Egypt": "古埃及",
    "Medieval Times": "中世纪",
    "Modern History": "近现代史",
    "Historical Thinking": "历史思维",
    "Family & Community History": "家庭与社区史",
    "Early Societies": "早期社会",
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


def _finish(rows, unit_note=None):
    rows.sort(key=lambda r: (-r["mar"], r["domain"]))
    return rows


# ---------------- 数学 · 小学（沿用第一层） ----------------
def _n_edges():
    deps = json.load(open(os.path.join(M.os.path.dirname(M.MARBLE), "dependencies.json"),
                          encoding="utf-8"))["dependencies"]
    ids = {x["id"] for x in M.mall}
    return sum(1 for e in deps if e["topicId"] in ids)


math_pri = {
    "id": "math-pri", "kind": "math",
    "title": "数学 · 小学（1–6 年级）",
    "rows": M.rows,
    "n_mar": len(M.mpri), "n_our": M.N_OUR_ORIG + M.N_OUR_SUP,
    "n_orig": M.N_OUR_ORIG, "n_sup": M.N_OUR_SUP,
    "rate": M.RATE, "n_all": len(M.mall), "n_edges": _n_edges(),
    "band": "5–13 岁",
}


# ---------------- 数学 · 初中（D-227 新增） ----------------
def build_math_jun():
    data = json.load(open(M.CONCEPTS, encoding="utf-8"))
    main = [c for c in data["concepts"]
            if c["subject"] == "math" and c["type"] in ("concept", "skill")
            and (c.get("grade") or 0) >= 7 and M.UNIT_THEME[c["unit_id"]] != "综合实践"]
    sup_all = json.load(open(os.path.join(
        ROOT, "data", "derived", "concepts_supplement.json"), encoding="utf-8"))["concepts"]
    sup = [c for c in sup_all if (c.get("grade") or 0) >= 7
           and M.UNIT_THEME.get(c["unit_id"]) not in (None, "综合实践")]
    mar = collections.Counter(
        x["domain"] for x in M.mall
        if x["ageRangeStart"] >= 11 and x["ageRangeEnd"] <= 16)
    our = collections.Counter()
    for c in main:
        our[M.themes[M.UNIT_THEME[c["unit_id"]]]["domain"]] += 1
    for c in sup:
        our[M.themes[M.UNIT_THEME[c["unit_id"]]]["domain"]] += 1
    rate = sum(mar.values()) / float(len(main) + len(sup))
    rows = []
    for d in sorted(set(list(mar) + list(our))):
        m, o = mar.get(d, 0), our.get(d, 0)
        row = {"domain": d, "cn": M.DOMAIN_CN.get(d, ""), "mar": m, "our": o,
               "orig": sum(1 for c in main
                           if M.themes[M.UNIT_THEME[c["unit_id"]]]["domain"] == d),
               "sup": sum(1 for c in sup
                          if M.themes[M.UNIT_THEME[c["unit_id"]]]["domain"] == d)}
        row.update(judge(m, o, rate))
        rows.append(row)
    return _finish(rows), {"n_mar": sum(mar.values()),
                           "n_our": len(main) + len(sup),
                           "n_orig": len(main), "n_sup": len(sup), "rate": rate,
                           "n_units": len({c["unit_id"] for c in main
                                           if not c["book_id"].endswith("-hn")}),
                           "n_books": len({c["book_id"] for c in main
                                           if not c["book_id"].endswith("-hn")}),
                           # 湘教补充册：只补人教缺的单元，性质是「中国侧有」——
                           # 算进 200 条里，但册数/条数必须单独说出来，不能混成「9 册」
                           "n_hn_books": len({c["book_id"] for c in main
                                              if c["book_id"].endswith("-hn")}),
                           "n_hn": sum(1 for c in main if c["book_id"].endswith("-hn"))}


_mj_rows, _mj = build_math_jun()
math_jun = dict(id="math-jun", kind="math", title="数学 · 初中（7–9 年级）",
                band="11–16 岁", **_mj, rows=_mj_rows)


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


# ---------------- 历史（我方暂无册） ----------------
def build_hist():
    mt = json.load(open(M.MARBLE, encoding="utf-8"))["topics"]
    hist = [x for x in mt if x["subject"] == "History"]
    mar = collections.Counter(x["domain"] for x in hist)
    rows = []
    for d in sorted(mar, key=lambda k: -mar[k]):
        row = {"domain": d, "cn": HIST_CN.get(d, ""), "mar": mar[d], "our": 0,
               "orig": 0, "sup": 0, "units": [], "want": 0, "gap": mar[d],
               "dev": None, "ratio": None, "verdict": "只有它有"}
        rows.append(row)
    ages = [(x["ageRangeStart"], x["ageRangeEnd"]) for x in hist]
    return {"id": "hist", "kind": "hist", "title": "历史（海外版有，我方无册）",
            "band": "%d–%d 岁" % (min(a for a, _ in ages), max(b for _, b in ages)),
            "rows": rows, "n_mar": len(hist), "n_our": 0, "n_orig": 0, "n_sup": 0,
            "rate": None, "n_units": 0, "n_books": 0,
            "n_dom_mar": len(mar), "n_dom_our": 0}


hist = build_hist()

SCOPES = [math_pri, math_jun, sci, hist]
BY_ID = {s["id"]: s for s in SCOPES}

if __name__ == "__main__":
    for s in SCOPES:
        print("## %-24s Marble %3d / 我 %3d  换算率 %s"
              % (s["title"], s["n_mar"], s["n_our"],
                 ("%.2f" % s["rate"]) if s["rate"] else "—"))
        for r in s["rows"]:
            print("   %-40s %3d / %3d  %s" % (r["domain"], r["mar"], r["our"], r["verdict"]))
