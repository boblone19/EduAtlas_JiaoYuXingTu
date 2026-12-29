# -*- coding: utf-8 -*-
"""把三科教材里的“能力型目标”抽成 concepts.json —— 对齐 Marble micro-topic 的那一层

数据源（全部是教材原文抽出来的，不重写）：
- 数学  units[].goals[]      id + type + text + from（细到课时与印刷页）
- 英语  units[].objectives[] 纯能力短语 + 单元页
- 语文  units{}.items[]      单元扉页 ◎ 引导语（阅读要素 + 习作要素）

口径：
- 只搬原文。name 取首子句/整句，text 保留原文，clauses 存切分子句供后续拆条。
- type：数学沿用教材标的 concept/skill/activity/review；英语标 function（语言功能）。
- printed_page 解析不到就留 null，不猜。
- 同一句原文在多册重复出现时不删，标 repeat_of（教材的螺旋重复本身是材料）。
- age 按中国入学年龄 6 周岁、每年级占两岁推出区间。
- assessment_prompt 未写的留 null，不编造。
"""
import json, glob, os, re, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
OUT_JSON = os.path.join(ROOT, "data", "derived", "concepts.json")
OUT_CSV = os.path.join(ROOT, "data", "derived", "concepts.csv")

# 初中三册按同一「入学 6 周岁、每年级一岁」的口径往外推：12–13 / 13–14 / 14–15。
# 不加这一段，七年级概念的 age_start/age_end 会是 None，桥里 mid_unbridged（age_end≥12）就对不上。
AGE = {1: (6, 7), 2: (7, 8), 3: (8, 9), 4: (9, 10), 5: (10, 11), 6: (11, 12),
       7: (12, 13), 8: (13, 14), 9: (14, 15),
       # 高中三册段（D-730）：高一 15–16、高二 16–17、高三 17–18，同一「入学 6 周岁」口径往外推。
       # 这三档现在只在 math-a-* 的知识层里用到，接进对照是高中线单独一轮的事。
       10: (15, 16), 11: (16, 17), 12: (17, 18)}
PAGE_PATS = (r"[（(]\s*p\.?\s*(\d+)", r"p\.?\s*(\d+)", r"第\s*(\d+)\s*页", r"P(\d+)")
SEM_CN = {"a": "上", "b": "下"}
GR_CN = "一二三四五六七八九"          # 册次写法统一成「三年级上」，不用「3上」


def lab(g, sem):
    return "%s年级%s" % (GR_CN[(g or 1) - 1], SEM_CN.get(sem, ""))


def find_page(s):
    if not s:
        return None
    for pat in PAGE_PATS:
        m = re.search(pat, s)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                return None
    return None


def split_clauses(t):
    parts = re.split(r"[，,；;。！？]", t or "")
    return [p.strip() for p in parts if p.strip()]


def book_grade_sem(bid, prefix):
    m = re.match(re.escape(prefix) + r"g(\d)([ab])", bid or "")
    if not m:
        return None, None
    return int(m.group(1)), m.group(2)


def base(c, subject, name, text, typ, bid, grade, sem, page, source, origin, unit_id, unit_name, unit_index):
    a0, a1 = AGE.get(grade, (None, None))
    return {
        "id": c,
        "subject": subject,
        "name": name,
        "text": text,
        "clauses": split_clauses(text),
        "type": typ,
        "book_id": bid,
        "grade": grade,
        "semester": sem,
        "unit_id": unit_id,
        "unit_index": unit_index,
        "unit_name": unit_name,
        "age_start": a0,
        "age_end": a1,
        "printed_page": page,
        "source": source,
        "origin_id": origin,
        "repeat_of": None,
        "assessment_prompt": None,
    }


# ---------------- 数学 ----------------
def collect_math():
    out = []
    # 高中 5 册（math-a-*）的知识层由 build_math_hs_knowledge.py 产出，最小字段里带 stage="hs"。
    # 2026-12-29（D-730）：先单独建好、默认不进总表，等判域与结构树都落定。
    # 2026-12-29（D-735）：已落定，正式接入——闸拆掉，高中 214 条与 K-9 一起进总表，
    # 一次重建全部下游。要临时退回只看 K-9：$env:MATH_HS=0。
    k9_only = os.environ.get("MATH_HS") == "0"   # 临时只看 K-9 时设 0
    for book in sorted(glob.glob(os.path.join(ROOT, "data", "derived", "math", "math-*"))):
        idx = os.path.join(book, "knowledge_index.json")
        if not os.path.exists(idx):
            continue
        d = json.load(open(idx, encoding="utf-8"))
        if d.get("stage") == "hs" and k9_only:
            continue
        bid, grade, sem = d.get("book_id"), d.get("grade"), d.get("semester")
        for u in d.get("units", []) or []:
            for g in u.get("goals", []) or []:
                txt = (g.get("text") or "").strip()
                if not txt:
                    continue
                gid = g.get("id") or ""
                src = g.get("from") or ""
                cl = split_clauses(txt)
                out.append(base(
                    "c:" + (gid or "%s-u%s" % (bid, u.get("index"))).replace(":", "-"),
                    "math", cl[0] if cl else txt, txt, g.get("type"),
                    bid, grade, sem, find_page(src), src, gid,
                    u.get("unit_id"), u.get("name"), u.get("index")))
    return out


# ---------------- 英语 ----------------
def collect_en():
    out = []
    for book in sorted(glob.glob(os.path.join(ROOT, "data", "derived", "en", "en-*"))):
        up = os.path.join(book, "units.json")
        if not os.path.exists(up):
            continue
        d = json.load(open(up, encoding="utf-8"))
        bid = d.get("book_id")
        grade, sem = book_grade_sem(bid, "en-")
        for u in d.get("units", []) or []:
            uid = u.get("unit_id")
            pgs = u.get("pages") or {}
            ps, pe = pgs.get("printed_start"), pgs.get("printed_end")
            label = "%s 第%s单元「%s」" % (lab(grade, sem), u.get("no"), u.get("name") or "")
            src = "%s p%s–%s" % (label, ps, pe) if ps else label
            for i, o in enumerate(u.get("objectives") or [], 1):
                o = (o or "").strip()
                if not o:
                    continue
                rec = base("c:%s-o%d" % (uid, i), "en", o, o, "function",
                           bid, grade, sem, ps, src, "%s:o%d" % (uid, i),
                           uid, u.get("name"), u.get("no"))
                rec["corpus"] = {"sentences": u.get("n_sentences"), "words": u.get("n_words")}
                out.append(rec)
    # 抽取闸：湘少版单元页是左右两栏，按行读会把右栏串进左栏（en-g6a 第 6 单元曾抽出
    # 「What can rooms.」这种半句）。凡带中文引号却不成对的，就是串栏了，直接停，不写进概念表。
    bad = [r for r in out if (r["text"].count("“") != r["text"].count("”"))]
    if bad:
        for r in bad:
            print("抽取损坏（引号不成对）:", r["id"], r["text"])
        raise SystemExit("build_concepts: 英语目标条文引号不成对，先修抽取，不要往下建图")
    return out


# ---------------- 语文 ----------------
def collect_chn():
    out = []
    for book in sorted(glob.glob(os.path.join(ROOT, "data", "derived", "chn", "chn-*"))):
        # 初中六册（chn-g7a…chn-g9b）也在这个目录里，但只有 outline.json、没有 unit_elements.json，
        # 下一行的存在性判断就把它们跳过了（D-228）
        p = os.path.join(book, "unit_elements.json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        bid = d.get("book_id")
        grade, sem = book_grade_sem(bid, "chn-")
        units = d.get("units") or {}
        if not isinstance(units, dict):
            continue
        for ui, (uname, u) in enumerate(units.items(), 1):
            if not isinstance(u, dict):
                continue
            pg = u.get("printed_page")
            # 单元扉页两条固定分工：第 1 条阅读要素，第 2 条习作要素
            for i, it in enumerate(u.get("items") or [], 1):
                it = (it or "").strip()
                if not it:
                    continue
                kind = "reading" if i == 1 else ("writing" if i == 2 else "other")
                rec = base("c:%s-u%d-i%d" % (bid, ui, i), "chn", it, it, kind,
                           bid, grade, sem, pg,
                           "%s %s 单元扉页（p%s）" % (lab(grade, sem), uname, pg),
                           "%s:%s:%d" % (bid, uname, i), None, uname, ui)
                out.append(rec)
    return out


concepts = collect_math() + collect_en() + collect_chn()

# ---- 同一句原文的重复出现：首次为原，其后标 repeat_of ----
seen = {}
for c in sorted(concepts, key=lambda x: (x["subject"], x["grade"] or 0,
                                         0 if x["semester"] == "a" else 1,
                                         x["unit_index"] or 0, x["id"])):
    key = (c["subject"], re.sub(r"\s+", "", c["text"]))
    if key in seen:
        c["repeat_of"] = seen[key]
    else:
        seen[key] = c["id"]

reps = [c for c in concepts if c["repeat_of"]]

# ---- 示范 assessment_prompt（人工写，只给样板）----
DEMO = {
    "mg:math-g1a:u2:g1": "摆 5 个积木，TA 能一边点一边数到 5，数完说出一共有 5 个吗？",
    "mg:math-g1a:u2:g2": "盘子里 3 颗糖，再放 2 颗，TA 能不重数、直接说 5 颗吗？",
    "mg:math-g1a:u2:g3": "2 块饼干都吃完了，问 TA 还剩几块，TA 会说 0，而不是「没有了」吗？",
    "chn-g3a:u3:i1": "给 TA 一段没读完的故事，TA 能说出「我猜后面会……」，并讲出为什么这么猜吗？",
    "en-g3a-u1-o1": "早上见到 TA，你说 Hello，TA 会看着你回一句 Hello，而不是低头走开吗？",
}
for c in concepts:
    if c["origin_id"] in DEMO:
        c["assessment_prompt"] = DEMO[c["origin_id"]]

# ---- 统计 ----
by_subj = collections.Counter(c["subject"] for c in concepts)
by_type = collections.Counter((c["subject"], c["type"]) for c in concepts)
by_grade = collections.defaultdict(collections.Counter)
n_page = collections.Counter()
for c in concepts:
    by_grade[c["subject"]][c["grade"]] += 1
    if c["printed_page"]:
        n_page[c["subject"]] += 1

ids = [c["id"] for c in concepts]
dups = [k for k, v in collections.Counter(ids).items() if v > 1]

print("总条数: %d   按科目: %s" % (len(concepts), dict(by_subj)))
print("id 重复: %d %s" % (len(dups), dups[:5]))
print("重复出现（repeat_of）: %d 条" % len(reps))
for c in reps[:8]:
    print("   %-22s 重复于 %s" % (c["id"], c["repeat_of"]))
for s in by_subj:
    print("\n[%s] %d 条 | 有页码 %d (%.0f%%) | type %s" % (
        s, by_subj[s], n_page[s], 100.0 * n_page[s] / by_subj[s],
        {t: n for (ss, t), n in by_type.items() if ss == s}))
    # 高中册的 grade 可能缺省（None），排序时把 None 排到最后，别让 print 崩在交付前
    print("     年级:", dict(sorted(by_grade[s].items(),
                                  key=lambda kv: (kv[0] is None, kv[0] or 0))))

payload = {
    "version": 1,
    "generated_at": datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    "subjects": {s: by_subj[s] for s in by_subj},
    "note": "教材能力型目标原文（micro-topic 层）。name 取首子句或整句，text 为原文，clauses 为切分子句。"
            "repeat_of 标同一句原文在多册重复出现，不删。assessment_prompt 人工撰写，未写为 null。",
    "stats": {
        "count": len(concepts),
        "by_subject": dict(by_subj),
        "by_type": {"%s:%s" % k: v for k, v in by_type.items()},
        "by_grade": {s: {str(k): v for k, v in
                           sorted(by_grade[s].items(), key=lambda kv: (kv[0] is None, kv[0] or 0))}
                           for s in by_subj},
        "with_page": dict(n_page),
        "repeats": len(reps),
    },
    "concepts": concepts,
}
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)

with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
    f.write("id,科目,册,单元,页码,类型,名称,原文,重复于,检验提问\n")
    for c in concepts:
        row = [c["id"], c["subject"], c["book_id"], c["unit_name"] or "", c["printed_page"] or "",
               c["type"] or "", c["name"], c["text"], c["repeat_of"] or "", c["assessment_prompt"] or ""]
        cells = []
        for v in row:
            s = str(v).replace('"', '""')
            cells.append('"%s"' % s if ("," in s or '"' in s or "\n" in s) else s)
        f.write(",".join(cells) + "\n")

print("\n写出 %s (%d 字节)" % (OUT_JSON, os.path.getsize(OUT_JSON)))
print("写出 %s (%d 字节)" % (OUT_CSV, os.path.getsize(OUT_CSV)))
