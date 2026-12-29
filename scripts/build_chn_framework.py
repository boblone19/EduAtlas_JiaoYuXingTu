# -*- coding: utf-8 -*-
"""语文能力点骨架：data/derived/chn/chn_skill_framework.json（P0，D-704）

口径五条：

1. **域不新造。** 直接复用 marble_scopes.CHN_CN 的 9 个域（就是 Marble English 那 9 个），
   判域也直接调它的 cls_goal / cls_item——与 marble.html「语文」块、map3d-pair 人教盘、
   chnmap 同一把尺子。一条规则只留一份，这里不抄第二份。
2. **条目先照搬既有。** 小学 12 册的单元目标 goals（436 条）、初中 6 册的单元条目
   items（250 条），一句不新写。P0 只做「排进骨架」，不做「重写内容」。
3. **两种源头粒度不同，必须标出来。** goal 是目标句（能判「做到了吗」）；item 是栏目
   锚点（一课一条，不是能力点）。所以 item 的 type 一律 null + type_src="pending"，
   等 P1 拆成 2–4 条能力点时再定——此处不假装有精度。
4. **type 只用 Marble 的 5 分型。** 小学按 kp_taxonomy 的 7 类机械映射，skill 类再按
   元认知词表分 META；一律标 type_src="auto"，P1 人工复核后改 "manual"。
5. **年级/年龄轴不新造。** 直接读 data/derived/grade_age.json。

闸门：域表与 CHN_CN 键集合相等；总数等于两个源头之和；逐域条数与 marble_scopes.chn
的 our 逐格相等；每个单元至少 1 条；grade 全部有值。任一条不过就 SystemExit。
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import marble_scopes as MS  # noqa: E402  域表与判域规则只从这里取

OUT = os.path.join(ROOT, "data", "derived", "chn", "chn_skill_framework.json")
# 作者条目判定表（D-705）：只判两个空域，一条讲义 = 一个能力点
MAP_PATH = os.path.join(ROOT, "data", "derived", "chn", "chn_addl_map.json")
AUTHOR_DOMAINS = ("Grammar & Punctuation", "Spelling & Word Study")
# 教材目标拆条（P1-B）：一句两动作，只落这两个域
SPLIT_DOMAINS = ("Reading Comprehension", "Phonics & Word Reading")

# ---- Marble 的 5 个 type（中文名与定义照它的 type 语义，不新造第 6 个） -------------
TYPES = {
    "PROCEDURAL": {"cn": "程序性", "desc": "会做：能实际完成一个动作（朗读、默读、书写、拼读、复述）"},
    "CONCEPTUAL": {"cn": "概念性", "desc": "懂意：理解一个概念或关系（比喻、中心句、文言实词、文化常识）"},
    "LANGUAGE": {"cn": "语言性", "desc": "识符号：字、音、词形这类语言单位本身的知识"},
    "META": {"cn": "元认知", "desc": "会调控：预测、自查、概括、比较、批注这类对自己读写的管理"},
    "REPRESENTATIONAL": {"cn": "表征性", "desc": "会呈现：用图表、思维导图、版面等形式承载内容（语文少用，保留）"},
}

# kp_taxonomy 的 7 类 -> Marble 5 型（skill 类另按词表细分，见 meta_of_skill）
TYPE_OF_KP = {
    "read_char": "LANGUAGE",
    "pinyin_letter": "PROCEDURAL",
    "pinyin_syllable": "PROCEDURAL",
    "write_char": "PROCEDURAL",
    "text": "PROCEDURAL",
    "culture": "CONCEPTUAL",
    "skill": "PROCEDURAL",
}

META_WORDS = ("梳理", "体会", "感受", "概括", "预测", "比较", "发现", "想象",
              "质疑", "批注", "策略", "方法", "思考", "整理", "回顾", "反思")

# 九个域各一句「可判」句式模板——P1 用它生成每条的具体 assessmentPrompt（此处只立句式）
PROMPT_TPL = {
    "阅读理解": "读完这一段，{name}能用自己的话说出_______吗？",
    "语法与标点": "在自己写的一句话里，{name}能把_______用对吗？",
    "写作": "{name}能独立写出_______，并自己读一遍改掉一处吗？",
    "字词认读": "合上书，{name}还能认出／读出_______吗？",
    "口语交际": "在真实对话里，{name}能_______，并且听清对方说了什么吗？",
    "词语积累": "在说或写的时候，{name}会主动用上_______吗？",
    "字形与词语": "听写_______时，{name}能写对字形、不混同音字吗？",
    "语文思维": "遇到新课文，{name}会自己先_______（而不是等老师讲）吗？",
    "书写": "写_______时，{name}笔顺对、字在格内、不涂改吗？",
}

DEG = json.load(open(os.path.join(ROOT, "data", "derived", "grade_age.json"), encoding="utf-8"))
BOOKS = list(MS.PRI_BOOKS) + list(MS.JUN_BOOKS)

# 初中 outline 的单元号是中文（一…六），id 里一律用阿拉伯数字：中文数字当键会在排序、
# URL、搜一搜过滤里出错（g9a 的「六」就因此和别的册不同构）。
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def unit_no(v):
    if isinstance(v, int):
        return v
    s = str(v or "").strip()
    if s.isdigit():
        return int(s)
    return CN_NUM.get(s, 0)



def book_axis():
    """book_id -> {grade, sem, stage, age, label}，按 grade_age 的 books[li] 取，不另算。"""
    assert len(DEG["books"]) == len(BOOKS), "grade_age.books 与 18 册表长度不一致"
    ax = {}
    for li, b in enumerate(BOOKS):
        row = DEG["books"][li]
        ax[b] = {"grade": row["grade"], "sem": b[-1], "stage": row["stage"],
                 "age": row["age"], "label": row["label"]}
    return ax


def meta_of_skill(text):
    """skill 类拆分：带元认知词的判 META，其余 PROCEDURAL。规则只此一处。"""
    return "META" if any(w in (text or "") for w in META_WORDS) else "PROCEDURAL"


def junior_text(it):
    """初中条目的可读串：课文带作者，栏目带名字。"""
    k = it.get("kind") or ""
    t = it.get("title") or ""
    a = it.get("author") or ""
    n = it.get("name") or ""
    if k == "ke" and t:
        return "《%s》%s" % (t, a) if a else "《%s》" % t
    if n:
        return "%s：%s" % (k, n) if k else n
    return k


def clean_title(t):
    """讲义标题去序号与「通关手册 / 随堂笔记 / pdf」这类文件尾巴，只留能力点本名。"""
    s = (t or "").strip()
    s = re.sub(r"^\s*\d+\s*[.．、]\s*", "", s)
    for w in ("通关手册", "随堂笔记"):
        s = s.replace("（%s）" % w, "").replace("(%s)" % w, "").replace(w, "")
    s = re.sub(r"(?i)\.?\s*(pdf|docx|df)\s*$", "", s)
    s = re.sub(r"[\s:：、]+$", "", s)
    return s.strip()


def addl_desc(tp):
    """讲义第 1 页的「1. … 2. …」就是这一讲的目标句，取前两条当 description。"""
    txt = ""
    for f in tp.get("files") or []:
        for pg in f.get("pages") or []:
            if pg.get("pdf_page") == 1 and pg.get("text"):
                txt = pg["text"]
                break
        if txt:
            break
    got = []
    for line in txt.splitlines():
        m = re.match(r"^\s*[0-9１-９]{1,2}\s*[.．、]\s*(.+)$", line)
        if m:
            v = m.group(1).strip()
            if 4 <= len(v) <= 70:
                got.append(v)
        if len(got) >= 2:
            break
    return "；".join(got)


def goal_split(text):
    """小学单元目标里「学习《…》，正确、流利地朗读，读准生字新词」= 两个动作两个域。
    拆成 [(能力点, 域, type, 全部篇目串)]：朗读归阅读理解，读准生字新词归字词认读。
    篇目超过 3 篇缩成「《A》《B》《C》等 N 篇」，全串另存 titles 供页面 title 显示。
    """
    ts = re.findall(r"《[^》]+》", text)
    if not ts or "正确、流利地朗读" not in text:
        return []
    titles = "".join(ts)
    short = titles if len(ts) <= 3 else "".join(ts[:3]) + "等 %d 篇" % len(ts)
    out = [("正确、流利地朗读" + short, "Reading Comprehension", "PROCEDURAL", titles)]
    if "读准生字新词" in text:
        out.append(("读准" + short + "里的生字新词",
                    "Phonics & Word Reading", "LANGUAGE", titles))
    return out


def main():
    ax = book_axis()
    units = {}
    per = {}
    by_src = {"goal": 0, "item": 0}
    by_type = {}
    n_pending = 0
    skipped = []

    for b in MS.PRI_BOOKS:
        ki = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                        "knowledge_index.json"), encoding="utf-8"))
        for u in ki["units"]:
            uid = "%s-%s" % (b, u["unit_id"])
            if not (u.get("goals") or []):
                nm = u.get("name") or ""
                skipped.append({"uid": uid, "book_id": b, "name": nm,
                                "reason": "附录（非教学单元）" if nm == "附录"
                                          else "空占位单元（数据层无 goals/lessons）"})
                continue
            entries = []
            for g in u.get("goals") or []:
                t = g.get("type") or ""
                ty = meta_of_skill(g.get("text")) if t == "skill" else TYPE_OF_KP.get(t, "PROCEDURAL")
                d = MS.cls_goal(g)
                entries.append({"id": g["id"], "text": g.get("text") or "",
                                "domain": d, "domain_cn": MS.CHN_CN[d],
                                "type": ty, "type_src": "auto", "kp_type": t,
                                "anchor": {"kind": "unit_goal"}})
                per[d] = per.get(d, 0) + 1
                by_src["goal"] += 1
                by_type[ty] = by_type.get(ty, 0) + 1
            units[uid] = {"book_id": b, "grade": ax[b]["grade"], "sem": ax[b]["sem"],
                          "stage": ax[b]["stage"], "age": ax[b]["age"], "label": ax[b]["label"],
                          "name": u.get("name") or "", "no": u.get("unit_id") or "",
                          "src": "goal", "entries": entries}

    for b in MS.JUN_BOOKS:
        o = json.load(open(os.path.join(ROOT, "data", "derived", "chn", b,
                                        "outline.json"), encoding="utf-8"))
        for u in o["units"]:
            no = unit_no(u.get("no"))
            uid = "%s-u%d" % (b, no)
            if no == 0:
                skipped.append({"uid": "%s-u?" % b, "book_id": b, "name": u.get("name") or "",
                                "reason": "单元号无法解析（no=%r）" % (u.get("no"),)})
                continue
            if not (u.get("items") or []):
                skipped.append({"uid": uid, "book_id": b, "name": u.get("name") or "",
                                "reason": "章节数据层无条目（源缺，九上第六单元见 D-692）"})
                continue
            entries = []
            for k, it in enumerate(u.get("items") or [], 1):
                d = MS.cls_item(it)
                entries.append({"id": "ui.%s.u%d.i%d" % (b, no, k),
                                "text": junior_text(it),
                                "domain": d, "domain_cn": MS.CHN_CN[d],
                                "type": None, "type_src": "pending", "kp_type": it.get("kind"),
                                "anchor": {"kind": it.get("kind") or "", "no": it.get("no"),
                                           "page": it.get("page")}})
                per[d] = per.get(d, 0) + 1
                by_src["item"] += 1
                n_pending += 1
            units[uid] = {"book_id": b, "grade": ax[b]["grade"], "sem": ax[b]["sem"],
                          "stage": ax[b]["stage"], "age": ax[b]["age"], "label": ax[b]["label"],
                          "name": u.get("name") or "", "no": no,
                          "src": "item", "entries": entries}

    # ---- 作者条目（D-705）：语法与标点 / 字形与词语两个空域，判定表在 chn_addl_map.json ----
    amap = json.load(open(MAP_PATH, encoding="utf-8"))
    authored = []
    by_type_a = {}
    n_no_desc = 0
    for it in amap["items"]:
        b, no = it["book"], it["no"]
        sp_p = os.path.join(ROOT, "data", "derived", "chn", b, "addl", "source_text.json")
        if not os.path.exists(sp_p):
            raise SystemExit("作者条目找不到讲义文本层：%s" % b)
        sp = json.load(open(sp_p, encoding="utf-8"))
        tp = next((t for t in (sp.get("topics") or []) if t.get("no") == no), None)
        if tp is None:
            raise SystemExit("作者条目找不到讲次：%s #%s" % (b, no))
        d = it["domain"]
        if d not in MS.CHN_CN:
            raise SystemExit("作者条目域不在 9 域内：%s（%s #%s）" % (d, b, no))
        ev = {}
        for f in tp.get("files") or []:
            ev = {"doc": f.get("doc") or "", "file": f.get("file") or "", "pdf_page": 1}
            break
        desc = addl_desc(tp)
        if not desc:
            n_no_desc += 1
        authored.append({
            "id": "au.%s.%s.%d" % (b, "GRAM" if d == "Grammar & Punctuation" else "WORD", no),
            "book_id": b, "grade": ax[b]["grade"], "age": ax[b]["age"],
            "domain": d, "domain_cn": MS.CHN_CN[d],
            "type": it["type"], "type_src": "manual",
            "src": "author", "origin": "addl",
            "text": clean_title(tp.get("title")),
            "desc": desc,
            "desc_src": "auto" if desc else "none",
            "evidence": ev,
            "anchor": {"kind": "addl", "no": no},
        })
        by_src["author"] = by_src.get("author", 0) + 1
        by_type_a[it["type"]] = by_type_a.get(it["type"], 0) + 1
    n_authored = len(authored)
    per_a = {}
    for a in authored:
        per_a[a["domain"]] = per_a.get(a["domain"], 0) + 1

    # 挂在 pending_addl 的：讲义文本层还没入库，本轮不依赖未提交内容。等 chn-g5a/g5b/g6a/g6b 的
    # addl/source_text.json 提交后，把这 13 条从 pending_addl 整段挪进 items，脚本与产物会自动补上。
    pend = amap.get("pending_addl") or []
    per_p = {}
    for it in pend:
        per_p[it["domain"]] = per_p.get(it["domain"], 0) + 1

    # ---- 教材目标拆条（P1-B 第一批，D-716）：小学「学习《…》，正确、流利地朗读，读准生字新词」
    # 一句里两个动作、两个域。口径 A（用户拍板）：拆出的条目单独计 n_refined，原条目留在
    # n_entries 里不动——所以 grid.n 与 marble_scopes 的 our 仍逐格相等，marble.html /
    # chnmap / map3d-pair 三处数字一个不变；拆条是「同一句读得更细」，不是「教材多了条目」。
    refined = []
    refined_no_titles = []
    for uid, u in units.items():
        for e in u["entries"]:
            parts = goal_split(e["text"])
            if not parts:
                # 有「朗读」却拆不出：目标句里的书名是空的（源数据缺篇目），记下来不静默丢
                if "正确、流利地朗读" in e["text"]:
                    refined_no_titles.append({"id": e["id"], "unit": uid,
                                              "book_id": u["book_id"], "text": e["text"]})
                continue
            for k, (txt, dom, ty, titles) in enumerate(parts, 1):
                refined.append({
                    "id": "ur.%s.%d" % (e["id"].replace("ug.", "", 1), k),
                    "from": e["id"],
                    "book_id": u["book_id"], "grade": u["grade"], "age": u["age"],
                    "unit": uid, "unit_label": u["label"], "unit_name": u["name"],
                    "domain": dom, "domain_cn": MS.CHN_CN[dom],
                    "type": ty, "type_src": "manual",
                    "src": "split", "origin": "goal_split",
                    "text": txt, "titles": titles,
                    "anchor": {"kind": "unit_goal"},
                })
    n_refined = len(refined)
    per_r = {}
    by_type_r = {}
    for r in refined:
        per_r[r["domain"]] = per_r.get(r["domain"], 0) + 1
        by_type_r[r["type"]] = by_type_r.get(r["type"], 0) + 1

    # ---- 域的 grid：一域一列，列里排它出现过的单元（与 marble.html 同域名字） ----
    grid = {}
    for d, cn in MS.CHN_CN.items():
        us = [uid for uid, u in units.items() if any(e["domain"] == d for e in u["entries"])]
        grid[cn] = {"domain": d, "n": per.get(d, 0), "n_author": per_a.get(d, 0),
                    "n_refined": per_r.get(d, 0),
                    "n_units": len(us),
                    "units": sorted(us, key=lambda x: (BOOKS.index(x.split("-u")[0]),
                                                       unit_no(x.split("-u")[1])))}

    n_entries = by_src["goal"] + by_src["item"]
    doc = {
        "meta": {
            "generated_by": "scripts/build_chn_framework.py",
            "version": 3,
            "note": "语文能力点骨架（P0）+ 作者条目（P1-A）。域复用 marble_scopes 的 9 域与判域规则；教材条目照搬小学单元目标"
                    "（goal，可判）与初中单元条目（item，栏目锚点）。item 的 type 尚未定，标 pending，"
                    "等拆条时补；小学 type 为 auto 初判，待人工复核。作者条目（author）只补语法与标点、字形与词语两个空域，"
                    "来源是课外专项讲义（非教材），每条带讲义 PDF 页，可复核；它们单独计数（n_author），不并入 n_entries，"
                    "以免把「我们补的条目」读成「教材本来就有的条目」。"
                    "教材目标拆条（split，P1-B 第一批）把小学「学习《…》，正确、流利地朗读，读准生字新词」一句拆成"
                    "「朗读」与「读准生字新词」两个动作，单独计数（n_refined），原条目仍留在 n_entries，"
                    "所以 grid.n 与三处页面数字不变——拆条是同一句读得更细，不是教材多了条目。",
            "source": "data/derived/chn/<book>/knowledge_index.json（小学 12 册 goals）"
                      " + outline.json（初中 6 册 items）+ addl/source_text.json（作者条目，判定表 chn_addl_map.json）；"
                      "域表与判域规则来自 scripts/marble_scopes.py",
            "n_books": len(BOOKS), "n_units": len(units), "n_entries": n_entries,
            "n_authored": n_authored, "n_author_no_desc": n_no_desc,
            "n_refined": n_refined, "n_refined_from": len({r["from"] for r in refined}),
            "n_refined_no_titles": len(refined_no_titles),
            "refined_no_titles": refined_no_titles,
            "n_authored_pending": len(pend),
            "n_units_skipped": len(skipped),
            "by_src": by_src, "by_domain": {MS.CHN_CN[k]: v for k, v in per.items()},
            "by_domain_author": {MS.CHN_CN[k]: v for k, v in per_a.items()},
            "by_domain_refined": {MS.CHN_CN[k]: v for k, v in per_r.items()},
            "by_type_refined": by_type_r,
            "by_domain_author_pending": {MS.CHN_CN[k]: v for k, v in per_p.items()},
            "author_pending_why": amap.get("pending_why") or "",
            "by_type": by_type, "by_type_author": by_type_a, "type_pending": n_pending,
            "domain_src": "Marble English 9 domains（同 marble.html 语文块、chnmap、map3d-pair）",
        },
        "domains": dict(MS.CHN_CN),
        "types": TYPES,
        "prompt_tpl": PROMPT_TPL,
        "skipped": skipped,
        "authored": authored,
        "refined": refined,
        "units": units,
        "grid": grid,
    }

    # ---------------------------- 闸门 ----------------------------
    errs = []
    if set(doc["domains"]) != set(MS.CHN_CN):
        errs.append("域表与 CHN_CN 不一致")
    if set(PROMPT_TPL) != set(MS.CHN_CN.values()):
        errs.append("prompt_tpl 缺域或多域：%s" % (set(PROMPT_TPL) ^ set(MS.CHN_CN.values())))
    if sum(g["n"] for g in grid.values()) != n_entries:
        errs.append("grid 合计 %d != 条目总数 %d" % (sum(g["n"] for g in grid.values()), n_entries))
    ref = {r["cn"]: r["our"] for r in MS.chn["rows"]}
    for cn, g in grid.items():
        if ref.get(cn) != g["n"]:
            errs.append("域「%s」条数 %d 与 marble_scopes 的 our %s 不等" % (cn, g["n"], ref.get(cn)))
    for uid, u in units.items():
        if not u["entries"]:
            errs.append("单元 %s 没有条目" % uid)
        if not u["grade"]:
            errs.append("单元 %s 缺 grade" % uid)
        for e in u["entries"]:
            if not e["id"] or not e["text"] or e["domain"] not in MS.CHN_CN:
                errs.append("条目字段不全：%s" % e.get("id"))
    for s in skipped:
        if not s["reason"]:
            errs.append("跳过单元 %s 没写 reason" % s["uid"])
    if n_authored != len(amap["items"]):
        errs.append("作者条目 %d != 判定表 %d" % (n_authored, len(amap["items"])))
    if sum(g["n_author"] for g in grid.values()) != n_authored:
        errs.append("grid 的 n_author 合计与作者条目数不等")
    seen_a = {(a["book_id"], a["anchor"]["no"]) for a in authored}
    for it in pend:
        if (it.get("book"), it.get("no")) in seen_a:
            errs.append("pending_addl 与 items 重复：%s #%s" % (it.get("book"), it.get("no")))
        if it.get("domain") not in AUTHOR_DOMAINS or it.get("type") not in TYPES:
            errs.append("pending_addl 域或 type 非法：%s #%s" % (it.get("book"), it.get("no")))
    if pend and not (amap.get("pending_why") or "").strip():
        errs.append("有 pending_addl 却没写 pending_why")
    for a in authored:
        if not a["text"]:
            errs.append("作者条目标题清洗后为空：%s" % a["id"])
        if not a["evidence"].get("file"):
            errs.append("作者条目缺讲义文件名：%s" % a["id"])
        if a["domain"] not in AUTHOR_DOMAINS:
            errs.append("作者条目越界到非本轮域：%s %s" % (a["id"], a["domain"]))
        if a["type"] not in TYPES:
            errs.append("作者条目 type 非法：%s" % a["id"])
    ids_all = {e["id"] for u in units.values() for e in u["entries"]}
    for r in refined:
        if r["from"] not in ids_all:
            errs.append("拆条 from 指向不存在的条目：%s" % r["id"])
        if not r["text"] or r["domain"] not in MS.CHN_CN or r["type"] not in TYPES:
            errs.append("拆条字段不全：%s" % r["id"])
        if r["domain"] not in SPLIT_DOMAINS:
            errs.append("拆条越界到非本轮域：%s %s" % (r["id"], r["domain"]))
    if len({r["id"] for r in refined}) != n_refined:
        errs.append("拆条 id 有重复")
    if sum(g["n_refined"] for g in grid.values()) != n_refined:
        errs.append("grid 的 n_refined 合计 %d != 拆条数 %d"
                    % (sum(g["n_refined"] for g in grid.values()), n_refined))
    if errs:
        for e in errs[:20]:
            print("  ✗", e)
        raise SystemExit("闸门不过：%d 条" % len(errs))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("写出 %s（%.1f KB）" % (OUT.replace(ROOT + os.sep, ""), os.path.getsize(OUT) / 1024.0))
    print("册 %d / 单元 %d / 条目 %d（goal %d · item %d）" %
          (len(BOOKS), len(units), n_entries, by_src["goal"], by_src["item"]))
    print("作者条目 %d（%s）；无目标句 %d 条" %
          (n_authored, json.dumps({MS.CHN_CN[k]: v for k, v in per_a.items()}, ensure_ascii=False), n_no_desc))
    print("type：%s；作者 %s；pending %d" % (dict(sorted(by_type.items())),
                                            dict(sorted(by_type_a.items())), n_pending))
    print("拆条 %d 条（来自 %d 条目标句）：%s；type %s"
          % (n_refined, len({r["from"] for r in refined}),
             json.dumps({MS.CHN_CN[k]: v for k, v in per_r.items()}, ensure_ascii=False),
             dict(sorted(by_type_r.items()))))
    if refined_no_titles:
        print("有朗读目标但拆不出（源数据书名空）%d 条：%s"
              % (len(refined_no_titles),
                 "、".join("%s(%s)" % (x["unit"], x["text"][:14]) for x in refined_no_titles)))
    for cn, g in grid.items():
        print("  %-6s %3d 条 / %2d 个单元 / 作者 %d" % (cn, g["n"], g["n_units"], g["n_author"]))
    print("跳过 %d 个无目标单元：%s" %
          (len(skipped), "、".join("%s(%s)" % (s["uid"], s["reason"][:6]) for s in skipped)))


if __name__ == "__main__":
    main()
