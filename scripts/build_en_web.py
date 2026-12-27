# -*- coding: utf-8 -*-
"""把英语单册数据打包成一个双击就能打开的网页（数据内联，离线可用）。

产出 output/web/en/<book>/index.html
数据源      data/derived/en/<book>/{meta.json, units.json, units/*.json}
共用模块    web/templates/wrongbook.js（与语文数学共用同一个错题本）
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "en"
SECT = ROOT / "data" / "sections"
KNOW = ROOT / "data" / "knowledge" / "en"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "en"
# 单元图谱块（D-328）：clean 图按单元聚合，与 map3d-pair 星团卡同一份事实；缺文件就不注入。
GRAPH = ROOT / "data" / "derived" / "unit_graph_block.json"
GRAPH_ALL = (json.loads(GRAPH.read_text(encoding="utf-8")).get("units", {})
             if GRAPH.exists() else {})

PREFIX = {
    "en-g3a": "三年级上册", "en-g3b": "三年级下册",
    "en-g4a": "四年级上册", "en-g4b": "四年级下册",
    "en-g5a": "五年级上册", "en-g5b": "五年级下册",
    "en-g6a": "六年级上册", "en-g6b": "六年级下册",
    # 初中（人教 2024 新版，无九下）
    "en-g7a": "七年级上册", "en-g7b": "七年级下册",
    "en-g8a": "八年级上册", "en-g8b": "八年级下册",
    "en-g9a": "九年级上册",
}

# 初中五册与小学同一套页面，差别只在：单元扉页有 BIG Question 和 Look and share、
# 课文分 Section A/B、书末词表多音标词性（见 docs/english-junior-extract.md）。
JUNIOR = ["en-g7a", "en-g7b", "en-g8a", "en-g8b", "en-g9a"]

# 五下、六下没有单元目标页，书末 Word List 只有英文没有中文。
# 认词和填空都以中文释义为锚，这两册出不了题；改给它们做「排序」——只要英文句子（见 D-054）。
UNSUPPORTED: set[str] = set()

# 高中（人教 2019 版）：必修 3 册 + 选择性必修 4 册，必修第一、二、三册已落页（第一册含 Welcome Unit）。
# 册页落在 hs/en/<book>/，与初中同构；差别在切法——一单元五课时（不是 Section A/B 两课时），
# 必修版式有 Discovering Useful Structures，选必版式换成 Learning About Language + Using Language。
HS = {"en-b1": ("必修", "第一册"), "en-b2": ("必修", "第二册"), "en-b3": ("必修", "第三册")}

ALL_BOOKS = [
    ("en-g3a", "三年级", "上册"), ("en-g3b", "三年级", "下册"),
    ("en-g4a", "四年级", "上册"), ("en-g4b", "四年级", "下册"),
    ("en-g5a", "五年级", "上册"), ("en-g5b", "五年级", "下册"),
    ("en-g6a", "六年级", "上册"), ("en-g6b", "六年级", "下册"),
    ("en-g7a", "七年级", "上册"), ("en-g7b", "七年级", "下册"),
    ("en-g8a", "八年级", "上册"), ("en-g8b", "八年级", "下册"),
    ("en-g9a", "九年级", "上册"),
    # 高中（人教 2019 版，必修一～三已落页；其余册登记进 HS 后再往这里加）
    ("en-b1", "必修", "第一册"),
    ("en-b2", "必修", "第二册"),
    ("en-b3", "必修", "第三册"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


# ---- 句子填空 ---------------------------------------------------------------
# 只挖词表里的单词（不含短语），句子被挖词后给中文意思，语义就锁死了：
# 「I'd like a ______ .（三明治）」只有 sandwich 一个答案。
# 不给中文的话「I like ___ days.」填 sunny / rainy / windy 都通，孩子选对了反而判错。
TOKEN = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
FUNC = set("""the a an is am are it its this that these those my your his her our their
and or to of for in on at with like not no yes do does be i you he she we they them""".split())


def norm_forms(w: str) -> set[str]:
    w = w.lower().strip().strip(".,!?;:\"'’“”")
    out = {w}
    if w.endswith("ies") and len(w) > 4:
        out.add(w[:-3] + "y")
    if w.endswith("es") and len(w) > 3:
        out.add(w[:-2])
    if w.endswith("s") and len(w) > 2:
        out.add(w[:-1])
    if w.endswith("ing") and len(w) > 5:          # borrowing → borrow
        out.add(w[:-3])
        out.add(w[:-3] + "e")
    if w.endswith("ed") and len(w) > 4:           # used → use
        out.add(w[:-2])
        out.add(w[:-1])
    return out


def make_cloze(unit: dict, pool: list[dict], limit: int = 10) -> list[dict]:
    forms: dict[str, dict] = {}
    words = [w for w in unit["words"] if w.get("zh")]
    for w in words:
        head = w["w"].strip()
        if not head or " " in head:          # 短语（pencil case / how many）不挖
            continue
        for f in norm_forms(head):
            forms.setdefault(f, w)

    out, used = [], set()
    for s in unit["sentences"]:
        if len(out) >= limit:
            break
        if re.search(r"[\u3000\t]| {2,}", s["t"]):   # 表格填空抽出来的句子，挖空后只剩一串空白
            continue
        for m in TOKEN.finditer(s["t"]):
            tok = m.group(0)
            if tok.lower() in FUNC:
                continue
            hit = None
            for f in norm_forms(tok):
                if f in forms and f not in FUNC:
                    hit = forms[f]
                    break
            if not hit or hit["w"].lower() in used:
                continue
            # 干扰项：先本单元、再全册（中文已经锁死答案，跨单元不会变成多解），首字母不同优先。
            # 必须排除句子里已经出现的词 —— 否则「We have ______, maths and PE.」的选项里
            # 摆着 maths 和 PE，孩子会以为该挑「没出现过的那个」，等于误导。
            present = {t.lower() for t in TOKEN.findall(s["t"])}
            cand = [w for w in words + pool if w.get("zh") and w["w"].lower() != hit["w"].lower()
                    and w["zh"] != hit["zh"] and w["w"].lower() not in FUNC
                    and not (norm_forms(w["w"]) & present)]
            seen, others = set(), []
            for w in cand:
                if w["w"][:1].lower() != hit["w"][:1].lower() and w["w"].lower() not in seen:
                    seen.add(w["w"].lower())
                    others.append(w["w"])
                if len(others) >= 3:
                    break
            for w in cand:
                if len(others) >= 3:
                    break
                if w["w"].lower() not in seen:
                    seen.add(w["w"].lower())
                    others.append(w["w"])
            if len(others) < 3:
                continue
            out.append({
                "q": s["t"][:m.start()] + "______" + s["t"][m.end():],
                "a": hit["w"],
                "zh": hit["zh"],
                "o": others[:3],
                "p": s["p"],
            })
            used.add(hit["w"].lower())
            break                              # 一句只出一题
    return out


# ---- 句子排序 ---------------------------------------------------------------
# 把一句拆成词块让孩子拼回去。这条题型**不需要中文**，所以没有中文词表的五下、六下也能用。
# 词数限 4–12：少于 4 块是「Yes, I am.」这种，没排的价值；多于 12 块孩子扛不住。
# 4 块留着，是因为低年级的 `Is this your pen?` 正好考疑问句语序——短，但正是难点。
def make_order(unit: dict, limit: int = 14) -> list[dict]:
    out = []
    for s in unit["sentences"]:
        t = s["t"].strip()
        if re.search(r"[\u3000\t]| {2,}", t):        # 表格排版抽出来的，词块会带一串空白
            continue
        if "..." in t:
            continue
        w = t.split(" ")
        if not (4 <= len(w) <= 12):
            continue
        if t.count('"') % 2:                          # 引号不配对，切开后看着像缺了半句
            continue
        out.append({"a": t, "w": w, "p": s["p"]})
        if len(out) >= limit:
            break
    return out


def build(book: str) -> None:
    src = DERIVED / book
    meta = read_json(src / "meta.json")
    units = read_json(src / "units.json")["units"]
    st = meta.get("stats") or {}            # 初中五册的统计在 stats 里，小学八册在顶层
    n_sent = st.get("sentences", meta.get("sentences", 0))
    n_words = st.get("words", meta.get("words", 0))

    full = []
    n_cloze = n_order = 0
    data = [read_json(src / "units" / f"{u['unit_id']}.json") for u in units]
    # 知识扩展卡（D-291）：和语文同一份契约 data/knowledge/<book>/extra_cards.json，
    # 没有这个文件的册就是 0 张，页面不出页签、左栏不挂签
    extra_p = KNOW / book / "extra_cards.json"
    extras_doc = read_json(extra_p) if extra_p.exists() else {}
    extras_by_unit = (extras_doc or {}).get("units") or (extras_doc or {}).get("lessons") or {}
    # 零前置四类身份（D-304 / D-307）：册页每条目标旁边挂一枚小签。
    # 点 id 就是 c:<unit_id>-o<目标序号>（build_concepts 的 collect_en 定的），这里直接对上。
    ep_map = {}
    clean_p = ROOT / "data" / "derived" / "unlock_edges_clean.json"
    if clean_p.exists():
        ep_map = (read_json(clean_p) or {}).get("entry") or {}
    pool: list[dict] = []
    for d in data:
        # 小学词条写 zh，初中写 cn（另带音标和词性）；页面只认 zh，这里抹平
        for w in d["words"]:
            w["zh"] = w.get("zh") or w.get("cn") or ""
        pool += [w for w in d["words"] if w.get("zh")]
    for d in data:
        # 句子归 Section A / B：section_pages 给的是 Section B 起始的印刷页
        bp = (d.get("section_pages") or {}).get("b")
        if bp:
            for s in d["sentences"]:
                s["s"] = "B" if s["p"] >= bp else "A"
        cz = make_cloze(d, pool)
        od = make_order(d)
        n_cloze += len(cz)
        n_order += len(od)
        full.append({
            "unit_id": d["unit_id"], "no": d["no"], "name": d["name"],
            "kind": d.get("kind", "unit"), "theme": d.get("theme", ""),
            "pages": d["pages"], "objectives": d.get("objectives", []),
            "oep": [ep_map.get("c:%s-o%d" % (d["unit_id"], i + 1))
                    for i, _ in enumerate(d.get("objectives", []))],
            "big_question": d.get("big_question", ""), "look": d.get("look", []),
            "sentences": d["sentences"], "words": d["words"], "cloze": cz, "order": od,
            "extras": extras_by_unit.get(d["unit_id"], []),
        })

    payload = {
        "book_id": book,
        "title": meta["title"],
        "units": full,
        "stats": {"sentences": n_sent, "words": n_words},
    }

    stage = PREFIX.get(book, "")
    # 单元图谱块（D-328）：键就是 unit_id（英语 concept 有 unit_id，跟数学同一个口径）
    _uids = [u["unit_id"] for u in full]
    graph_json = json.dumps({u: GRAPH_ALL[u] for u in _uids if u in GRAPH_ALL},
                            ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    has_words = bool(n_words)
    junior = book in JUNIOR
    if junior:
        sub = ("按单元看课文句子和词表：单元扉页有 BIG Question 和本单元目标，课文分 Section A / B；"
               "练一练分「认词」「填空」「排序」三种。")
        footer = ("句子和词表都从教材 PDF 的文本层抽出来的（人教 2024 新版）：句子按书上顺序排、"
                  "标印刷页码；词表取书末 Vocabulary，带音标和词性。八下、九上的词表是 A–Z 排序、"
                  "没有单元小标题，词条靠每条结尾的页码归单元。"
                  "句子是按页抽的，跨栏的地方可能夹进少量练习残句，认词和填空以中文释义为准，不受影响。"
                  "错题本存在本机浏览器里，不上传；排序题不进错题本（它是拼的不是选的）。")
    elif has_words:
        sub = ("按单元看课文句子和词表；练一练分「认词」「填空」「排序」三种——"
               "认词是看中文挑英文，填空是从课文句子里挖掉一个词，排序是把打乱的词块拼回原句。")
        footer = ("句子和词表都从教材 PDF 的文本层抽出来的（英语这套是矢量排的，不用识图）："
                  "句子按书上顺序排、标印刷页码；词表取书末 Vocabulary，按单元分组。"
                  "角色名在书上与图排在一起，没有硬配成对话，免得编出一份假的。"
                  "错题本存在本机浏览器里，不上传；排序题不进错题本（它是拼的不是选的）。")
    else:
        sub = ("按单元看课文句子；练一练只有「排序」——这册书末词表只有按字母排的英文，"
               "没有中文释义，认词和填空都出不了题，排序只要英文句子，所以能用。")
        footer = ("这册的书末 Word List 只有英文没有中文，所以没有词卡、也没有认词和填空。"
                  "句子按坐标聚类切的（多栏并排 + 对话框拆行，文本层顺序不是阅读序，见 D-054），"
                  "可能夹杂四五句练习指令，和另外几册一样。错题本存在本机浏览器里，不上传。")
    html = (TPL / "en.html").read_text(encoding="utf-8")
    html = html.replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
    # 知识扩展卡样式与语文、数学共用一份（templates/extra_cards.css，D-291）
    html = html.replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
    # 单元图谱块样式三科共用（templates/unit_graph.css，D-328）
    html = html.replace("{{UG_CSS}}", (TPL / "unit_graph.css").read_text(encoding="utf-8"))
    # 单元图谱块渲染三科共用一份（templates/unit_graph.js，D-329）
    html = html.replace("{{UG_JS}}", (TPL / "unit_graph.js").read_text(encoding="utf-8"))
    html = html.replace("{{GRAPH_JSON}}", graph_json)
    html = html.replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
    html = html.replace("{{TITLE}}", f"英语 {stage} · 课本学习页")
    html = html.replace("{{H1}}", f"英语 <em>{stage}</em>")
    html = html.replace("{{SUB}}", sub)
    html = html.replace("{{HOME_LABEL}}", "英语")
    html = html.replace("{{BOOK_LABEL}}", stage)
    html = html.replace("{{CURRENT_LABEL}}", f"英语 {stage}")
    html = html.replace("{{RIGHT_LABEL}}", sub)
    html = html.replace("{{HOME_HREF}}", "../index.html")
    html = html.replace("{{FOOTER}}", footer)
    html = html.replace("{{WRONGBOOK}}", (TPL / "wrongbook.js").read_text(encoding="utf-8"))
    html = html.replace("{{DATA}}", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    size = (out / "index.html").stat().st_size / 1024
    print(f"{book}: {len(full)} 单元 · {n_sent} 句 · {n_words} 词 · "
          f"{n_cloze} 道填空 · {n_order} 句可排 → {size:.0f} KB")


def build_prep() -> None:
    """1–2 年级家长指南：这一页不是教材内容，是「今天放什么、说什么」的安排表。

    内容写在 web/templates/prep.html 里（纯静态、不用数据），这里只把 tokens.css 灌进去，
    保证它和英语 8 册用同一套纸色底子和同一个科目主色。
    """
    tokens = (TPL / "tokens.css").read_text(encoding="utf-8")
    html = (TPL / "prep.html").read_text(encoding="utf-8").replace("{{TOKENS}}", tokens)
    # 面包屑里的册数随书架现算（原写死「英语 8 册」，湘少并入后是 21 册）
    html = html.replace("{{N_BOOKS}}", str(shelf_count()))
    out = OUT / "prep.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"1–2 年级家长指南 → {out}  {(out.stat().st_size / 1024):.0f} KB")


def bridge_books(prefix: str) -> list[dict]:
    """已并入节页体系的册（`en-rm-*` 人教、`en-g*` 湘少）：卡片直连各册册桥。

    判据是「派生数据 + 册桥文件都在」，所以两套书共用同一支，不写死名单；
    节页体系那一套页面由 section_page.py / build_en_sections_web.py 生成，这里只做入口。
    """
    out = []
    for p in sorted(DERIVED.iterdir()):
        b = p.name
        if not b.startswith(prefix):
            continue
        sl, ki = p / "section_links.json", p / "knowledge_index.json"
        bridge = OUT.parent / "prim" / "en" / b / (b + "-unit.html")
        if not (sl.exists() and ki.exists() and bridge.exists()):
            continue
        d, s = read_json(ki), read_json(sl)
        units = list(s["units"].values())
        crops = p / "page_crops.json"
        out.append({
            "book": b,
            "volume": d.get("volume") or b,
            "edition": d.get("edition") or "",
            "units": len(units),
            "sections": sum(len(u["sections"]) for u in units),
            "pages": len(read_json(crops)["pages"]) if crops.exists() else 0,
            "href": "../prim/en/%s/%s-unit.html" % (b, b),
        })
    # 册序按册 id 尾段（g3a…g6b），精通与 PEP 混排也稳定，不另写一张表
    out.sort(key=lambda x: x["book"][-3:])
    return out


def bridge_cards(books: list[dict]) -> str:
    out = []
    for x in books:
        out.append(
            f'<a class="bcard" href="{x["href"]}"><h3>英语 {x["volume"]}</h3>'
            f'<div class="rows"><span><b>{x["units"]}</b> 单元</span>'
            f'<span><b>{x["sections"]}</b> 节</span>'
            f'<span><b>{x["pages"]}</b> 张原页</span></div>'
            f'<div class="tag">{x["edition"]} · 节页 · 单元页 · 册桥</div></a>')
    return chr(10).join(out)


def shelf_count() -> int:
    """书架页头的册数：湘少/人教走册桥的 16 册 + 初中整册页 5 册 + 其余有派生的册。

    书架页与预备页面包屑共用这一处，别在两处各写一套口径。
    """
    xs, rm = bridge_books("en-g"), bridge_books("en-rm-")
    xs_ids = {x["book"] for x in xs}
    rest = [b for b in ALL_BOOKS if b[0] not in JUNIOR and b[0] not in xs_ids]
    return len(xs) + len(rm) + len(JUNIOR) + len(rest)


def build_shelf() -> None:
    """英语书架：小学 8 册 + 初中 5 册两段。做完的册能点进去，没做的册子照实写「素材已有，还没做」。"""
    done = {}
    for bid, g, t in ALL_BOOKS:
        m = DERIVED / bid / "meta.json"
        if not m.exists():
            continue
        d = read_json(m)
        st = d.get("stats") or d
        done[bid] = {"units": st.get("units", 0), "sentences": st.get("sentences", 0),
                     "words": st.get("words", 0)}

    def cards_for(books) -> str:
        out = []
        for bid, g, t in books:
            name = f"{g}{t}"
            shelf = SECT / f"{bid}.json"
            # 高中（人教 2019 版）：册页在 hs/en/<book>/，一单元五课时，落点是册桥。
            if bid in HS and shelf.exists():
                d = read_json(shelf)
                secs = d.get("sections") or []
                n_img = (sum(1 for s in secs for b in (s.get("blocks") or [])
                             if b.get("kind") == "fig") + len(d.get("openers") or []))
                out.append(
                    f'<a class="bcard" href="../hs/en/{bid}/{bid}-unit.html"><h3>英语 {name}</h3>'
                    f'<div class="rows"><span><b>{len(d.get("toc") or [])}</b> 单元</span>'
                    f'<span><b>{len(secs)}</b> 课时</span>'
                    f'<span><b>{n_img}</b> 张教材原页</span></div>'
                    f'<div class="tag">'
                    f'{"Welcome Unit · " if any((s.get("no") or "").startswith("W") for s in secs) else ""}'
                    f'一单元五课时 · 格言与单元目标 · 整页还原</div></a>')
                continue
            # 初中 5 册已进节页体系（data/sections/<book>.json）：卡面改成课时口径，
            # 链接直接落到册桥 ../jr/en/<book>/<book>-unit.html，不再进旧整册页。
            if bid in JUNIOR and shelf.exists():
                d = read_json(shelf)
                secs = d.get("sections") or []
                n_img = (sum(1 for s in secs for b in (s.get("blocks") or [])
                             if b.get("kind") == "fig") + len(d.get("openers") or []))
                out.append(
                    f'<a class="bcard" href="../jr/en/{bid}/{bid}-unit.html"><h3>英语 {name}</h3>'
                    f'<div class="rows"><span><b>{len(d.get("toc") or [])}</b> 单元</span>'
                    f'<span><b>{len(secs)}</b> 课时</span>'
                    f'<span><b>{n_img}</b> 张教材原页</span></div>'
                    f'<div class="tag">BIG question · Section A / B · 单元目标与词表 · 整页还原</div></a>')
                continue
            if bid in done:
                d = done[bid]
                wordbit = (f'<span><b>{d["words"]}</b> 个词</span>' if d["words"]
                           else '<span>书末无中文词表</span>')
                tagline = ('课文 · 单词 · 认词 / 填空 / 排序' if d["words"]
                           else '课文 · 排序')
                if bid in JUNIOR:
                    tagline = 'BIG Question · 单元目标 · Section A/B · ' + tagline
                out.append(
                    f'<a class="bcard" href="{bid}/index.html"><h3>英语 {name}</h3>'
                    f'<div class="rows"><span><b>{d["units"]}</b> 单元</span>'
                    f'<span><b>{d["sentences"]}</b> 句话</span>{wordbit}</div>'
                    f'<div class="tag">{tagline}</div></a>')
            elif bid in UNSUPPORTED:
                out.append(
                    f'<div class="bcard off"><h3>英语 {name}</h3>'
                    f'<div class="rows"><span>版式不同，暂未支持</span></div>'
                    f'<div class="tag">这册没有单元目标页，书末也只有字母序 Word List（没中文），'
                    f'抽不出可练的词</div></div>')
            else:
                out.append(
                    f'<div class="bcard off"><h3>英语 {name}</h3>'
                    f'<div class="rows"><span>素材已有，还没做</span></div>'
                    f'<div class="tag">抽取脚本按册参数化，一册能跑通就能批量</div></div>')
        return chr(10).join(out)

    pri = [b for b in ALL_BOOKS if b[0] not in JUNIOR and b[0] not in HS]
    jhs = [b for b in ALL_BOOKS if b[0] in JUNIOR]
    hss = [b for b in ALL_BOOKS if b[0] in HS]
    xs = bridge_books("en-g")          # 湘少版 8 册（en-g3a…en-g6b）
    rm = bridge_books("en-rm-")        # 人教版 8 册（精通 6 + PEP 五下/六下）
    xs_ids = {x["book"] for x in xs}
    pri_rest = [b for b in pri if b[0] not in xs_ids]
    tokens = (TPL / "tokens.css").read_text(encoding="utf-8")
    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>英语 · 课本学习页</title>
<style>
{tokens}
  *{{box-sizing:border-box}}
  body{{font-size:15px;line-height:1.65}}
  header{{padding:32px 16px 4px}}
  .wrap{{max-width:1000px;margin:0 auto}}
  header h1{{margin:0 0 6px;font-size:30px}}
  header h1 em{{font-style:normal;color:var(--brand)}}
  header p{{margin:0;color:var(--muted);font-size:14px;line-height:1.7}}
  main{{max-width:1000px;margin:22px auto 48px;padding:0 16px}}
  .sec{{margin:26px 0 10px;font-size:15px;color:var(--muted);letter-spacing:2px}}
  .sec b{{color:#c2410c;font-size:17px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:20px}}
  .bcard{{display:block;background:var(--card);border:1.5px solid var(--line);border-radius:var(--radius);
         padding:18px 20px;text-decoration:none;color:inherit;box-shadow:var(--shadow)}}
  .bcard:hover{{border-color:var(--brand-line);box-shadow:0 4px 14px rgba(46,42,38,.12)}}
  .bcard h3{{margin:0 0 8px;font-size:18px}}
  .rows{{display:flex;gap:12px;color:var(--muted);font-size:13px;flex-wrap:wrap}}
  .rows b{{color:var(--brand);font-size:17px;margin-right:2px}}
  .tag{{margin-top:8px;font-size:12px;color:var(--muted)}}
  .off{{opacity:.62}}
  .off:hover{{border-color:var(--line);box-shadow:none}}
  footer{{max-width:1000px;margin:0 auto;padding:0 16px 40px;color:var(--muted);font-size:12px;line-height:1.9}}
  .entry{{display:inline-block;margin-top:12px;padding:8px 16px;border-radius:999px;
          background:var(--card);border:1.5px solid var(--brand-line);color:var(--brand);
          text-decoration:none;font-size:13.5px;box-shadow:var(--shadow)}}
  .entry:hover{{border-color:var(--brand)}}
  .crumb{{max-width:1000px;margin:0 auto;padding:18px 16px 0;font-size:13px;color:var(--muted)}}
  .crumb a{{color:var(--brand);text-decoration:none}}
  .crumb a:hover{{text-decoration:underline}}
</style></head>
<body class="subj-en">
<div class="crumb"><a href="../index.html">← 全部科目</a> · 英语</div>
<header><div class="wrap">
  <h1>英语 <em>{shelf_count()} 册</em></h1>
  <p>小学、初中、高中都走同一套<b>节页体系</b>：一单元一页、一课一节一页，左栏切换单元，点卡片进册桥。
     <b>湘少版</b> 8 册与<b>人教版</b>（精通 6 册 + PEP 五下、六下）8 册，共 16 册；初中人教 2024 新版 5 册（无九年级下册）。<br>
     高中人教 2019 版已落<b>必修第一、二、三册</b>（第一册另含 Welcome Unit）：一单元五课时，按教材板块切。双击就开，不联网。</p>
  <a class="entry" href="prep.html">1–2 年级还没有课文：每天 20 分钟怎么起步 →</a>
</div></header>
<main>
  <div class="sec" id="xs">小学 · 湘少版 · <b>{len(xs)}</b> 册 <span>· 三上–六下 · 节页体系</span></div>
  <div class="grid">
{bridge_cards(xs)}
  </div>

  <div class="sec" id="rm">小学 · 人教版 · <b>{len(rm)}</b> 册 <span>· 三上–六下（精通 6 册 + PEP 五下/六下）· 节页体系</span></div>
  <div class="grid">
{bridge_cards(rm)}
  </div>

  <div class="sec" id="jhs">初中 · <b>{len(jhs)}</b> 册 <span>· 七上–九上（人教 2024 新版）</span></div>
  <div class="grid">
{cards_for(jhs)}
  </div>

  <div class="sec" id="hs">高中 · <b>{len(hss)}</b> 册 <span>· 必修（人教 2019 版）· 一单元五课时</span></div>
  <div class="grid">
{cards_for(hss)}
  </div>
</main>
<footer>英语这套 PDF 有文本层（矢量排版），句子和词表都是从文字里抽的，不是识图。
小学两套 16 册、初中 5 册与高中必修一～三都已切成节页：湘少一页一节（三上–六下 520 节），人教小学按课时切（8 册 287 节），
初中一单元两课时（Section A / B，五册 84 课时），高中一单元五课时（必修一～三共 16 单元 77 课时，第一册含 Welcome Unit）。
湘少 8 册与初中 5 册的旧整册页都在 2026-12-27 退役了，书架上只剩节页体系入口；初中 5 册另带配套音频，高中这套没有音频素材。
初中 5 册的扉页有 BIG Question、单元目标（In this unit, you will）和 Look and share，课文分 Section A / B；
高中必修的扉页是格言 + In this unit, you will + Questions，另外多了 Project 与 Video Time 两个板块。</footer>
</body></html>
"""
    out = OUT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"英语书架 → {out}  {(out.stat().st_size / 1024):.0f} KB · 已完成 {len(done)} 册")


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "--prep":      # 只重建书架和预备页，不动已落页的册
        build_prep()
        build_shelf()
        return
    books = args or sorted(p.name for p in DERIVED.iterdir()
                           if p.is_dir() and not p.name.startswith("_"))   # _renjiao/_new_edition 是预览目录，不是册
    for b in books:
        # 初中 5 册的整册页（output/web/en/<book>/index.html）已于 2026-12-27 退役（D-606）：
        # 这 5 册改由 gen_jr_en_pages.py + section_page.py + build_en_sections_web.py 出节页族，
        # 这里再生成就会把旧壳写回来，所以直接跳过。
        if b in JUNIOR and (SECT / f"{b}.json").exists():
            print(f"跳过 {b}：已进节页体系（jr/en/{b}/），旧整册页已退役")
            continue
        # 高中册同理：册页在 hs/en/<book>/，这里若按旧逻辑跑一遍会在 output/web/en/<book>/ 写回旧壳。
        if b in HS and (SECT / f"{b}.json").exists():
            print(f"跳过 {b}：已进节页体系（hs/en/{b}/），不出旧整册页")
            continue
        build(b)
    build_shelf()
    build_prep()


if __name__ == "__main__":
    main()
