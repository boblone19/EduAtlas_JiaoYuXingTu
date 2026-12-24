"""高中语文 5 册微知识点：教材依据 + 人工点表。

粒度（不重拆）：一课一条阅读能力点；一单元一条写作点。
- 依据：站内已生成页的「学习提示」浅底框、单元学习任务页的写作指导（页脚写明来源）。
- 人工表：data/hs/chinese/chn_hs_point_specs.json（title/type/evidence/quote 人工写）。
- 本脚本只做三件确定性的事：拼 id 与位置字段、把 quote 回页面里校一遍、无 spec 的课降级并标 auto。

用法：python scripts\build_chn_hs_topics.py [--book chn-a-g1a] [--dry]
产出：data/derived/chn_hs_topics.json
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "output", "web", "hs")
DATA = os.path.join(ROOT, "data", "hs", "chinese")
SPEC_P = os.path.join(DATA, "chn_hs_point_specs.json")
OUT = os.path.join(ROOT, "data", "derived", "chn_hs_topics.json")

BOOKS = ["chn-a-g1a", "chn-a-g1b", "chn-a-x1", "chn-a-x2", "chn-a-x3"]
LABEL = {
    "chn-a-g1a": "必修上册", "chn-a-g1b": "必修下册", "chn-a-x1": "选择性必修上册",
    "chn-a-x2": "选择性必修中册", "chn-a-x3": "选择性必修下册",
}
GRADE = {"chn-a-g1a": 10, "chn-a-g1b": 11, "chn-a-x1": 12, "chn-a-x2": 12, "chn-a-x3": 12}
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}

VERBS = ["注意", "品味", "体会", "感受", "分析", "把握", "梳理", "比较", "归纳",
         "揣摩", "诵读", "朗读", "背诵", "理解", "探究", "评析", "欣赏", "想象",
         "联想", "思考", "质疑", "辨析", "积累", "改写", "仿写", "领会", "鉴赏", "品读"]
ACT = ["指出", "说出", "找出", "标出", "说明", "拆出", "背出", "背诵", "列出", "比较",
       "写出", "改写", "归纳", "概括", "画出", "划出", "提炼", "举出", "区分", "评价", "质疑", "复述",
       "朗读", "摘出", "仿照", "结合", "删去", "交出", "选出", "整理", "判断", "标注",
       "列举", "改出", "引用", "理出", "分析", "标出悬念"]
TYPES = {"conceptual", "procedural", "representational", "language", "meta"}


def strip_tags(s):
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
    s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "\n", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return s


def page_text(key):
    p = os.path.join(PAGES, key + ".html")
    if not os.path.exists(p):
        return ""
    return re.sub(r"\s+", " ", strip_tags(open(p, encoding="utf-8").read()))


def hint_of(key):
    p = os.path.join(PAGES, key + ".html")
    if not os.path.exists(p):
        return ""
    h = open(p, encoding="utf-8").read()
    m = re.search(r'<div class="tipbox">(.*?)</div>', h, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).replace("学习提示", "").strip()


def sentences(t):
    t = re.sub(r"[“”‘’]", "", t)
    return [x.strip() for x in re.split(r"[。！？；]", t) if len(x.strip()) >= 10]


def pick_clause(t):
    cand = [(len([v for v in VERBS if v in s]), s) for s in sentences(t)]
    cand = [c for c in cand if c[0]]
    if not cand:
        return None
    cand.sort(key=lambda x: (-x[0], len(x[1])))
    return cand[0][1]


def norm(s):
    return re.sub(r"[“”‘’「」『』，。、；：！？（）\s]", "", s)


def check_quote(quote, page):
    return bool(quote) and norm(quote)[:14] in norm(page)


def build_book(book, spec):
    meta = json.load(open(os.path.join(DATA, book + ".json"), encoding="utf-8"))
    sp = spec.get("books", {}).get(book, {})
    topics, warns = [], []
    for u in meta["units"]:
        no = CN.get(u["no"])
        if no is None:
            continue
        if u["kind"] == "reading":
            for ls in u["lessons"]:
                key = "%s-%d-%d" % (book, no, ls["no"])
                sid = "u%d-l%d-r1" % (no, ls["no"])
                s = sp.get(sid)
                hint = hint_of(key)
                piece = ls["pieces"][0]["title"]
                if s:
                    ok = check_quote(s.get("quote"), hint + " " + page_text(key))
                    if not ok:
                        warns.append("%s 的 quote 未在页面命中：%s" % (sid, s.get("quote", "")[:30]))
                    topics.append(make(key, sid, s["title"], s["type"], s["evidence"],
                                       s.get("quote", ""), book, meta, u, ls, piece, False))
                else:
                    cl = pick_clause(hint)
                    if not cl:
                        warns.append("%s 无学习提示，跳过" % key)
                        continue
                    topics.append(make(key, sid,
                                       "读「%s」：%s" % (piece, cl[:16]),
                                       "conceptual", ["能说出这一课最重要的一处写法，并举原文为证"],
                                       cl, book, meta, u, ls, piece, True))
        if u["kind"] == "reading":
            sid = "u%d-w1" % no
            s = sp.get(sid)
            if not s:
                continue
            key = "%s-u%d-task" % (book, no)
            ok = check_quote(s.get("quote"), page_text(key))
            if not ok:
                warns.append("%s 的 quote 未在任务页命中：%s" % (sid, s.get("quote", "")[:30]))
            topics.append({
                "id": "c:%s-u%d-w1" % (book, no),
                "subject": "chn", "book_id": book, "grade": GRADE[book],
                "unit_no": no, "lesson_no": 0, "lesson_title": "单元学习任务",
                "title": s["title"], "type": s["type"],
                "evidence": s["evidence"], "quote": s.get("quote", ""),
                "pieces": [], "printed_page": u.get("page"),
                "source": "%s 第%s单元 单元学习任务（写作指导）" % (LABEL[book], u["no"]),
                "sourceRefs": [key], "auto": False,
            })
    return topics, warns


def make(key, sid, title, typ, ev, quote, book, meta, u, ls, piece, auto):
    return {
        "id": "c:%s-%s" % (book, sid.replace("-l", "-l")),
        "subject": "chn", "book_id": book, "grade": GRADE[book],
        "unit_no": CN[u["no"]], "lesson_no": ls["no"], "lesson_title": ls["title"],
        "title": title, "type": typ, "evidence": ev, "quote": quote,
        "pieces": [p["title"] for p in ls["pieces"]],
        "printed_page": ls["pieces"][0]["page"],
        "source": "%s 第%s单元 第%d课「%s」学习提示" % (LABEL[book], u["no"], ls["no"], ls["title"]),
        "sourceRefs": [key], "auto": auto,
    }


def gate(topics):
    bad = []
    ids = set()
    for t in topics:
        if t["id"] in ids:
            bad.append("id 重复 " + t["id"])
        ids.add(t["id"])
        if t["type"] not in TYPES:
            bad.append("type 非法 %s %s" % (t["id"], t["type"]))
        if not t["title"] or len(t["title"]) < 4:
            bad.append("title 过短 " + t["id"])
        if not (2 <= len(t["evidence"]) <= 3):
            bad.append("evidence 条数 %d %s" % (len(t["evidence"]), t["id"]))
        for e in t["evidence"]:
            if not ("能" in e and any(w in e for w in ACT)):
                bad.append("evidence 缺动作动词 %s：%s" % (t["id"], e[:24]))
    return bad


def main():
    args = sys.argv[1:]
    books = BOOKS
    if "--book" in args:
        books = [args[args.index("--book") + 1]]
    dry = "--dry" in args
    spec = json.load(open(SPEC_P, encoding="utf-8")) if os.path.exists(SPEC_P) else {"books": {}}
    prev = {}
    if os.path.exists(OUT):
        try:
            for t in json.load(open(OUT, encoding="utf-8"))["topics"]:
                prev[t["id"]] = t
        except Exception:
            prev = {}
    fresh, all_warns = {}, []
    for b in books:
        ts, ws = build_book(b, spec)
        fresh[b] = ts
        all_warns.extend(ws)
        print("[%s] %d 点（人工 %d / 自动 %d）" % (b, len(ts),
              sum(1 for t in ts if not t["auto"]), sum(1 for t in ts if t["auto"])))
        if dry:
            for t in ts:
                print("  %-24s %-15s %s" % (t["id"], t["type"], t["title"]))
                for e in t["evidence"]:
                    print("      -", e)
    all_topics = []
    for b in BOOKS:
        if b in fresh:
            all_topics.extend(fresh[b])
        else:
            all_topics.extend([t for t in prev.values() if t["book_id"] == b])
    for w in all_warns:
        print("  ! " + w)
    bad = gate(all_topics)
    print("闸门：%d 条问题" % len(bad))
    for x in bad[:20]:
        print("  x " + x)
    if dry:
        return
    payload = {
        "version": 1,
        "note": ("高中语文微知识点：一课一条阅读能力点（依据教材「学习提示」），一单元一条写作点"
                 "（依据单元学习任务的写作指导）。title/evidence 出自 data/hs/chinese/chn_hs_point_specs.json，"
                 "本文件由 scripts/build_chn_hs_topics.py 生成，勿手改。"),
        "books": sorted({t["book_id"] for t in all_topics}),
        "topics": all_topics,
        "stats": {"count": len(all_topics),
                  "auto": sum(1 for t in all_topics if t["auto"]),
                  "by_book": {b: sum(1 for t in all_topics if t["book_id"] == b) for b in sorted({t["book_id"] for t in all_topics})},
                  "by_type": {k: sum(1 for t in all_topics if t["type"] == k)
                              for k in sorted({t["type"] for t in all_topics})}},
    }
    json.dump(payload, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写出 %d 点 → %s" % (len(all_topics), OUT))
    print(json.dumps(payload["stats"], ensure_ascii=False))


if __name__ == "__main__":
    main()
