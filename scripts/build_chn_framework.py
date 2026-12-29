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


# ---------------- 初中教材目标拆条（P1-B 第二批，D-719） ----------------
# 七上（2024 统编版）的课后栏目是「预习 / 思考·探究·积累 / 读读写写」，单元末还有
# 「阅读综合实践 / 写作 / 专题学习活动 / 整本书阅读 / 课外古诗词诵读」，第五单元是活动·探究
# （任务一/二/三）。逐栏从 pages_text.json 的版面行里切题，一篇课文能切出 5–8 条，比
# outline.json 里「一条栏目一个锚点」细。口径 A：只进 n_refined，不动 grid.n。
JUN_SPLIT_BOOKS = ("chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b")
_SEC = ("预习", "思考·探究·积累", "思考探究", "积累拓展", "读读写写",
        "阅读综合实践", "写作", "专题学习活动", "整本书阅读", "名著导读",
        "课外古诗词诵读", "活动·探究", "任务一", "任务二", "任务三",
        "综合性学习", "口语交际")
_SPAN = {"预习": 0, "思考·探究·积累": 1, "思考探究": 1, "积累拓展": 1, "读读写写": 0,
         "阅读综合实践": 2, "写作": 2, "专题学习活动": 3, "整本书阅读": 3,
         "名著导读": 3, "课外古诗词诵读": 1, "活动·探究": 2,
         "任务一": 2, "任务二": 2, "任务三": 2, "综合性学习": 3, "口语交际": 2}
_ITEM_NO = re.compile(r"^([一二三四五六七八九十])[\s　]*")
_BAD_NO = ("是", "并", "般", "些", "切", "律", "致", "则", "来", "旦", "向", "直", "定",
           "共", "起", "方", "块", "幕", "种", "条", "季")
_SPLIT_MAX = 130
_GAP = 0.06
_REP4 = re.compile(r"4{2,}")
# 切出来的条目里，段落被版面切断（从书名中间 / 从句子中间起头）的那些，按「页 + 前 6 字」拉黑
# 栏目 → id 里的短码（同一页可能有两个栏目，如「思考·探究·积累」与「读读写写」）
_JSEC = {"预习": "pre", "思考·探究·积累": "con", "思考探究": "con", "积累拓展": "ext",
         "读读写写": "rw", "阅读综合实践": "pra", "写作": "wri", "专题学习活动": "top",
         "整本书阅读": "book", "名著导读": "guide", "课外古诗词诵读": "poem",
         "活动·探究": "act", "任务一": "t1", "任务二": "t2", "任务三": "t3",
         "综合性学习": "comp", "口语交际": "oral"}
# 切出来的条目里，段落被版面切断（从书名中间 / 从句子中间起头）的那些，按（册, 页, 前 6 字）拉黑
_SPLIT_BAD = (("chn-g7a", "P68", "季》一文"), ("chn-g7a", "P95", "条路。思想"),
              ("chn-g7a", "P151", "幕的发生"), ("chn-g7a", "P98", "种值得提倡"),
              ("chn-g7a", "P155", "一月四日风"), ("chn-g7a", "P126", "任务二亲近动物"))


_TASK_COLS = ("任务一", "任务二", "任务三", "活动·探究")
# 句号后紧跟这些栏目名，说明版面把栏目标题行吃进了上一条（正文里不会出现「……。读读写写…」）
_SEC_HARD = ("读读写写", "思考·探究·积累", "思考探究", "积累拓展", "阅读综合实践",
             "专题学习活动", "综合性学习", "整本书阅读", "名著导读")


def _sec_of(r):
    """页面行是不是栏目名。·九下起「思考探究 / 积累拓展」，八上、九上、九下的活动·探究单元
    把栏目写成「任务一新闻阅读」这种合并行（7–8 字），所以任务类栏目用前缀认；
    任务类只认左边距（x≤0.22），因为表格表头里也有「任务三」（g9b p96 x0.57）。"""
    n = _jn(r["t"])
    x = r.get("x") if r.get("x") is not None else 0.0
    if n in _SEC:
        if n in _TASK_COLS and x > 0.22:
            return None
        return n
    if x <= 0.22:
        for s in _TASK_COLS:
            if n.startswith(s) and 3 <= len(n) <= 12:
                return s
    return None


def _jn(s):
    return re.sub(r"\s+", "", s)


def _jline(ln):
    """行文本：行内的短 note run 是版心旁的作者名/注号，丢掉。"""
    txt = [r for r in ln["runs"] if r.get("k") != "note"]
    if not txt:
        txt = ln["runs"]
    out = "".join(r["t"] for r in txt)
    if not out.strip():
        out = "".join(r["t"] for r in ln["runs"])
    out = _REP4.sub("", out)
    # 表格/流程图单元抽出来的「A→B→C」行不进条目（g9b p26 小说情节表的格子在文字层里是箭头串）
    return "" if "→" in out else out


def _jpages(book_dir):
    """按印刷页整理版面行，顺手截掉页底脚注。"""
    d = json.load(open(os.path.join(book_dir, "pages_text.json"), encoding="utf-8"))
    out = {}
    for p in d["pages"].values():
        rows = []
        for i, ln in enumerate(p["lines"]):
            t = _jline(ln)
            if not t.strip() or re.match(r"^(.)\1{2,}$", _jn(t)):
                continue
            if "〔" in t or "〕" in t:
                continue
            rows.append({"pr": p["printed"], "i": i, "y": ln["y"], "x": ln["x"],
                         "note": any(r.get("k") == "note" for r in ln["runs"]),
                         "t": t.strip()})
        cut = len(rows)
        j = len(rows) - 1
        while j >= 0 and rows[j]["note"] and rows[j]["x"] <= 0.15 and rows[j]["y"] > 0.62:
            cut = j
            j -= 1
        out[p["printed"]] = rows[:cut]
    return out


def _jtrim(t):
    if len(t) <= _SPLIT_MAX:
        return t
    head = t[:_SPLIT_MAX]
    k = max(head.rfind("。"), head.rfind("？"), head.rfind("！"), head.rfind("；"))
    return head[:k + 1] if k > 40 else head + "…"


def _jclean(t):
    """落库前的收尾：①句号后紧跟栏目名（版面把「读读写写」这类标题行吃进上一条）就截到那个句号；
    ②剔版面旁注（句号后跟 1–3 字的作者名，如「……体会。老　舍」）；
    ③半句被版面切断的补「…」，让读者知道这不是完整句、要按教材页回核（页面口径第 ⑥ 条）。"""
    m0 = re.search(r"[。；][\s\u3000]*(?:" + "|".join(_SEC_HARD) + ")", t)
    if m0:
        t = t[:m0.start() + 1]
    m = re.search(r"[。？！；][\s\u3000]*([\u4e00-\u9fa5][\s\u3000]*){1,3}$", t)
    if m and len(re.sub(r"[\s\u3000]", "", m.group(0)[1:])) <= 3:
        t = t[:m.start() + 1]
    t = t.strip()
    if len(t) >= 20 and not re.search(r"[。？！…”）】]$", t):
        t += "…"
    return t


def _jparas(rows):
    ps, cur = [], []
    for r in rows:
        if cur and (r["pr"] != cur[-1]["pr"] or r["y"] - cur[-1]["y"] > _GAP
                    or _jn(r["t"]).startswith("◎")):
            ps.append(cur)
            cur = []
        cur.append(r)
    if cur:
        ps.append(cur)
    return ps


def _jpre(rows):
    out = []
    for p in _jparas(rows):
        if not _jn(p[0]["t"]).startswith("◎"):
            continue
        txt = re.sub(r"\s{2,}", " ", "".join(r["t"] for r in p)).replace("　", " ").strip().lstrip("◎")
        if len(txt) >= 8:
            out.append(("", _jtrim(txt)))
    return out


def _jno(rows):
    items, cur = [], None
    for r in rows:
        if r["x"] > 0.20:
            continue
        n = _jn(r["t"])
        mm = _ITEM_NO.match(n)
        hit = bool(mm) and r["x"] <= 0.12 and len(n) > 5 and n[mm.end():mm.end() + 1] not in _BAD_NO
        if n.startswith(("活动一", "活动二", "活动三", "任务1", "任务2", "任务3",
                         "任务一", "任务二", "任务三")):
            hit = True
        if hit:
            if cur:
                items.append(cur)
            cur = [n[mm.end():] if mm else n]
        elif cur is not None:
            cur.append(r["t"])
    if cur:
        items.append(cur)
    return [("", _jtrim(re.sub(r"\s{2,}", " ", "".join(c)).strip())) for c in items
            if len("".join(c)) >= 6]


def _jkilo(rows):
    t = None
    for r in rows:
        n = _jn(r["t"])
        if 2 <= len(n) <= 10 and 0.28 <= r["x"] <= 0.62 and 0.05 < r["y"] < 0.45 and not n.isdigit():
            t = n
    return t


def junior_cols(book_dir):
    """按栏目切题：返回 [{col, page, owner_no, owner_title, unit_no, items:[(no, text)]}]"""
    pages = _jpages(book_dir)
    o = json.load(open(os.path.join(book_dir, "outline.json"), encoding="utf-8"))
    seq = []
    for u in o["units"]:
        for it in u["items"]:
            seq.append({"unit": unit_no(u.get("no")), "kind": it.get("kind"),
                        "no": it.get("no"), "title": it.get("title") or "", "page": it["page"]})
    seq.append({"unit": 0, "kind": "end", "no": None, "title": "", "page": 10 ** 6})
    for a, b in zip(seq, seq[1:]):
        a["end"] = b["page"] - 1

    def owner(pr):
        for it in seq[:-1]:
            if it["page"] <= pr <= it["end"]:
                return it
        return seq[-1]

    anc = []
    for pr in sorted(pages):
        for r in pages[pr]:
            s = _sec_of(r)
            if s:
                anc.append((pr, r["i"], s))
    out = []
    for pr, idx, name in anc:
        rows = [r for r in pages[pr] if r["i"] > idx]
        for extra in range(1, _SPAN.get(name, 1) + 1):
            pg = pr + extra
            if pg not in pages:
                break
            blk = []
            for r in pages[pg]:
                if _sec_of(r):
                    break
                blk.append(r)
            rows += blk
        if name == "预习":
            items = _jpre(rows)
        elif name == "读读写写":
            kt = _jkilo(rows)
            items = [("", "读读写写：" + (kt if kt else "本课词语认读与书写"))]
        else:
            items = _jno(rows)
        ow = owner(pr)
        out.append({"col": name, "page": pr, "owner_no": ow["no"],
                    "owner_title": ow["title"], "owner_kind": ow["kind"],
                    "unit_no": ow["unit"], "items": items})
    return out


_SPLIT_WORDS = (
    ("Representational", ("填表", "表格", "结构图", "示意图", "思维导图", "名片", "剧本",
                          "壁报", "海报", "图表", "提纲")),
    ("Write", ("写一篇", "写一段", "仿写", "续写", "改写", "作文", "习作", "练笔",
               "撰写", "拟写", "扩写", "缩写")),
    ("Gram", ("比喻", "拟人", "排比", "对偶", "夸张", "修辞", "标点", "词类", "名词",
              "动词", "代词", "量词", "介词", "句式", "病句", "词性", "意义和用法")),
    ("Vocab", ("解释下列加点的词", "加点的词的意思", "成语", "词义", "多义词", "同义词",
               "下列词语", "词语的意思")),
)
_SPLIT_PROC = ("朗读", "诵读", "默读", "背诵", "分角色", "复述")
_SPLIT_SPEAK = ("讲述", "讲给", "交流", "讨论", "分享", "表演", "自我介绍", "汇报",
                "发言", "访问", "采访", "辩论", "朗诵会")
_SPLIT_META = ("反思", "联系自己的生活", "结合自己的生活", "体会自己", "回顾自己")


def cls_split(t):
    """一条拆条文本 → (域, type)。顺序即优先级：先看靠版面和活动形式的词，再看语文知识词。"""
    for key, words in _SPLIT_WORDS:
        if any(w in t for w in words):
            if key == "Representational":
                return MS.READ, "REPRESENTATIONAL"
            if key == "Write":
                return MS.WRITE, "CONCEPTUAL"
            if key == "Gram":
                return MS.GRAM, "LANGUAGE"
            if key == "Vocab":
                return MS.VOCAB, "LANGUAGE"
    if any(w in t for w in _SPLIT_PROC):
        return MS.READ, "PROCEDURAL"
    if any(w in t for w in _SPLIT_SPEAK):
        return MS.SPEAK, "LANGUAGE"
    if any(w in t for w in _SPLIT_META):
        return MS.READ, "META"
    return MS.READ, "CONCEPTUAL"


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
    # ---- 初中拆条（P1-B 第二批，D-719）：七上 66 处栏目切出逐题条目 ----
    junior = []
    junior_cols_n = 0
    junior_empty = []
    for b in JUN_SPLIT_BOOKS:
        bd = os.path.join(ROOT, "data", "derived", "chn", b)
        for blk in junior_cols(bd):
            junior_cols_n += 1
            uid = "%s-u%d" % (b, blk["unit_no"])
            u = units.get(uid)
            if u is None:
                junior_empty.append({"book": b, "page": blk["page"], "col": blk["col"],
                                     "why": "单元 %s 不在 units 里" % uid})
                continue
            # 整本书阅读 / 名著导读 / 课外古诗词诵读：栏目页是导读与诗词原文，没有可拆的目标句
            if blk["col"] in ("整本书阅读", "名著导读", "课外古诗词诵读"):
                junior_empty.append({"book": b, "page": blk["page"], "col": blk["col"],
                                     "why": "导读/诗词原文栏，不含可拆的目标句"})
                continue
            if not blk["items"]:
                junior_empty.append({"book": b, "page": blk["page"], "col": blk["col"],
                                     "why": "栏目页无可切文本"})
                continue
            # 找这条栏目挂在哪一册条目上：同一单元内 anchor.page 最大的那条（≤ 栏目页）
            cand = [e for e in u["entries"]
                    if (e.get("anchor") or {}).get("page") is not None
                    and e["anchor"]["page"] <= blk["page"]]
            src = max(cand, key=lambda e: e["anchor"]["page"])["id"] if cand else u["entries"][0]["id"]
            for k, (no, txt) in enumerate(blk["items"], 1):
                if not txt or len(txt) < 6:
                    continue
                if (b, "P%d" % blk["page"], txt[:6]) in _SPLIT_BAD:
                    junior_empty.append({"book": b, "page": blk["page"], "col": blk["col"],
                                         "why": "版面切断的坏条（%s）" % txt[:12]})
                    continue
                # 读读写写栏本身就是「认读并书写本课词语」的要求，词表在 PDF 里是楷体图（无文字层），
                # 所以整栏固定落「字形与词语」，知识卡标题（比喻/名词/词义和语境……）写进文本里
                dom, ty = ((MS.SPELL, "LANGUAGE") if blk["col"] == "读读写写"
                           else cls_split(txt))
                junior.append({
                    "id": "uj.%s.p%d.%s%d" % (b, blk["page"], _JSEC.get(blk["col"], "x"), k),
                    "from": src,
                    "book_id": b, "grade": u["grade"], "age": u["age"],
                    "unit": uid, "unit_label": u["label"], "unit_name": u["name"],
                    "owner": blk["owner_title"] or blk["owner_kind"],
                    "owner_kind": blk["owner_kind"], "col": blk["col"],
                    "no": no,
                    "domain": dom, "domain_cn": MS.CHN_CN[dom],
                    "type": ty, "type_src": "manual",
                    "src": "split", "origin": "junior_split",
                    "text": _jclean(txt),
                    "anchor": {"kind": "page", "page": blk["page"], "col": blk["col"]},
                })
    refined.extend(junior)
    n_junior = len(junior)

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
            "n_refined_pri": n_refined - n_junior, "n_refined_junior": n_junior,
            "n_junior_cols": junior_cols_n, "junior_dropped": junior_empty,
            "junior_books": list(JUN_SPLIT_BOOKS),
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
        if r.get("origin") == "goal_split" and r["domain"] not in SPLIT_DOMAINS:
            errs.append("小学拆条越界到非本轮域：%s %s" % (r["id"], r["domain"]))
        if r.get("origin") == "junior_split":
            if r["domain"] not in MS.CHN_CN or r["type"] not in TYPES:
                errs.append("初中拆条域或型非法：%s" % r["id"])
            if r["col"] not in _SEC:
                errs.append("初中拆条栏目名不在白名单：%s %s" % (r["id"], r["col"]))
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
