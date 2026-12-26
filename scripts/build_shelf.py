"""生成两层入口页：

- output/web/chn/index.html   语文书架（12 册）
- output/web/index.html       科目门户（语文 / 数学 / 英语）

单文件、双击即用；点卡片进某册的 index.html（同目录相对链接，不需要服务器）。
数据全部来自各册 knowledge_index.json 的 stats，不手写数字。

用法
    python scripts/build_shelf.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_chemmap  # noqa: E402  概念地图三张的主题数/时段数，首页直接引它们的常量
import build_histmap  # noqa: E402
import build_phymap  # noqa: E402
import subjects as REG  # noqa: E402  D-270：科目 / 册清单的唯一来源
DERIVED = ROOT / "data" / "derived" / "chn"
MATH_DERIVED = ROOT / "data" / "derived" / "math"
OUT = ROOT / "output" / "web"
CHN_OUT = OUT / "chn"
TPL = ROOT / "web" / "templates"

BOOK_NAME = {
    "chn-g1a": ("一年级", "上册"), "chn-g1b": ("一年级", "下册"),
    "chn-g2a": ("二年级", "上册"), "chn-g2b": ("二年级", "下册"),
    "chn-g3a": ("三年级", "上册"), "chn-g3b": ("三年级", "下册"),
    "chn-g4a": ("四年级", "上册"), "chn-g4b": ("四年级", "下册"),
    "chn-g5a": ("五年级", "上册"), "chn-g5b": ("五年级", "下册"),
    "chn-g6a": ("六年级", "上册"), "chn-g6b": ("六年级", "下册"),
}
BOOKS = list(BOOK_NAME)

MATH_BOOK_NAME = {
    "math-g1a": ("一年级", "上册"), "math-g1b": ("一年级", "下册"),
    "math-g2a": ("二年级", "上册"), "math-g2b": ("二年级", "下册"),
    "math-g3a": ("三年级", "上册"), "math-g3b": ("三年级", "下册"),
    "math-g4a": ("四年级", "上册"), "math-g4b": ("四年级", "下册"),
    "math-g5a": ("五年级", "上册"), "math-g5b": ("五年级", "下册"),
    "math-g6a": ("六年级", "上册"), "math-g6b": ("六年级", "下册"),
}

EN_BOOK_NAME = {
    "en-g3a": ("三年级", "上册"), "en-g3b": ("三年级", "下册"),
    "en-g4a": ("四年级", "上册"), "en-g4b": ("四年级", "下册"),
    "en-g5a": ("五年级", "上册"), "en-g5b": ("五年级", "下册"),
    "en-g6a": ("六年级", "上册"), "en-g6b": ("六年级", "下册"),
}

# 初中英语五册（人教 2024 新版，**没有九年级下册**）：册页由 build_en_web.py 生成，
# 和小学八册同一套版面（认词 / 填空 / 排序），多出的是扉页 BIG Question 和 Section A/B。
EN_JUNIOR = {
    "en-g7a": ("七年级", "上册"), "en-g7b": ("七年级", "下册"),
    "en-g8a": ("八年级", "上册"), "en-g8b": ("八年级", "下册"),
    "en-g9a": ("九年级", "上册"),
}

EXTRA_CSS = """
/* 首页按学段分组：小学 / 初中 / 跨科目，各一段书架 */
.section-title .stg-n { font: inherit; color: #c2410c; font-weight: 700; }
.shelf { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; margin-top: 8px; }
.shape { display: grid; grid-template-columns: repeat(auto-fit, minmax(238px, 1fr)); gap: 14px; margin: 10px 0 12px; }
.shape-col { padding: 18px 20px; background: #fff; border: 1px solid var(--line); border-radius: var(--radius); }
.shape-col h3 { margin: 0 0 10px; font-size: 15px; }
.shape-col h3 a { color: inherit; }
.shape-col h3 em { font-style: normal; font-weight: 400; font-size: 12px; color: #8a8275; margin-left: 8px; }
.shape-col ul { margin: 0; padding-left: 17px; font-size: 13px; line-height: 1.85; color: #4a453d; }
.shape-col li { margin-bottom: 5px; }
.shape-col li b { color: #2f2b26; }
.shape-note { margin: 0 0 26px; font-size: 12.8px; line-height: 1.85; color: #6d675b; }
.book {
  display: block; padding: 20px 22px; background: #fff; border: 1px solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow); transition: transform .12s ease, box-shadow .12s ease;
}
.book:hover { transform: translateY(-3px); box-shadow: 0 6px 18px rgba(46,42,38,.12); }
.book h2 { margin: 0 0 4px; font-size: 22px; letter-spacing: .5px; }
.book h2 em { font-style: normal; color: var(--sun); }
.book .meta { color: var(--muted); font-size: 13px; margin-bottom: 14px; }
.book .nums { display: flex; gap: 18px; font-size: 13px; color: var(--muted); }
.book .nums b { display: block; font-size: 20px; color: var(--ink); font-weight: 700; }
.book .flag { display: inline-block; margin-top: 12px; font-size: 12px; color: #a8763a;
  background: #fdf3e4; border: 1px solid #f0dcc0; border-radius: 999px; padding: 3px 10px; }
.section-title { margin: 34px 0 10px; font-size: 16px; color: var(--muted); letter-spacing: 2px; }
/* D-228：语文一个父目录装 18 册，小学段和初中段底下各一句「颗粒不同」的说明 */
.note-box { margin: 26px 0 40px; padding: 16px 20px; font-size: 13px; line-height: 1.9;
  color: #6d675b; background: var(--paper-2); border: 1px solid var(--line); border-radius: var(--radius); }
.note-box code { font-size: 12.5px; background: #fff; border: 1px solid var(--line);
  border-radius: 5px; padding: 1px 6px; }
.wb-tag { font-size: 11.5px; color: var(--muted); background: var(--paper-2); border: 1px solid var(--line);
  border-radius: 999px; padding: 1px 8px; white-space: nowrap; }
.hero .wb-slot { margin-top: 14px }
/* D-216：今天练 / 搜一搜 从「横贯全宽的大卡」改成标题行上的两个文字链。
   两张全宽卡把上面四张科目卡压成了普通项，而这两个入口本来只是一句话的事。 */
.section-title .quick { letter-spacing: 0; font-size: 13.5px; }
.quick a { color: #b4691f; text-decoration: none; border-bottom: 1px solid rgba(180,105,31,.35);
  padding-bottom: 1px; }
.quick a:hover { border-bottom-color: #b4691f; }
.section-title .wk { margin-left: 10px; font-size: 12px; color: #8a8275; letter-spacing: 0; }
.section-title .wk.on { color: #a8763a; }
p.more { margin: 26px 0 0; font-size: 12.8px; line-height: 2; color: #6d675b; }
p.more a { color: #b4691f; text-decoration: none; border-bottom: 1px solid rgba(180,105,31,.3); }
p.more a:hover { border-bottom-color: #b4691f; }

/* —— 首页「按年级看」（D-342）——
   小学初中一册=一个年级，册卡竖排也找得到；高中是模块册（必修第一册 / 选择性必修
   第二册），五科的「必修第一册」是同一年在学的，竖排会被拆到五个角上。所以补一层
   年级横切：一行一个年级，一列一个科目，格子里是册的短标签（上/下、必1/选2）。
   短标签只是索引，全名在 title 和册页标题里。 */
.viewbar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 26px 0 4px;
  padding: 9px 14px; background: #fff; border: 1px solid var(--line); border-radius: 999px; font-size: 13.5px; }
.viewbar .vb-btn { background: none; border: 0; font: inherit; color: var(--muted); cursor: pointer;
  padding: 4px 13px; border-radius: 999px; }
.viewbar .vb-btn:hover { color: var(--ink); }
.viewbar .vb-btn.on { background: var(--ink); color: #fff; }
.viewbar .vb-links { margin-left: auto; display: flex; gap: 14px; font-size: 13px; }
.viewbar .vb-links a { color: #b4691f; border-bottom: 1px solid rgba(180,105,31,.3); }
.band { margin: 24px 0 0; }
.band-h { display: flex; align-items: baseline; gap: 12px; margin: 0 0 8px; flex-wrap: wrap; }
.band-h h2 { font-size: 15px; margin: 0; letter-spacing: 2px; color: var(--muted); font-weight: 600; }
.band-h span { font-size: 12.5px; color: #a08b6c; }
table.terms { width: 100%; border-collapse: separate; border-spacing: 0; background: #fff;
  border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; font-size: 13.5px; }
table.terms th, table.terms td { padding: 9px 12px; text-align: left; vertical-align: middle;
  border-bottom: 1px solid #f4ebdc; white-space: nowrap; }
table.terms thead th { background: var(--paper-2); font-size: 12.5px; color: #6d675b; font-weight: 600; }
table.terms tbody tr:last-child th, table.terms tbody tr:last-child td { border-bottom: 0; }
table.terms th.g { width: 92px; font-weight: 700; color: #4a453d; background: #fdfaf3; }
table.terms .gcol { width: 92px; }
/* 列宽按内容走（auto），不按屏宽均分：高中只有数学一列时，
   均分会把那一列拉到 1100px 宽，几个短标签孤零零挂在左边。 */
table.terms td.na { color: #ded3bf; }
/* 只有一两列的表（现在的高中）不铺满：铺满会让一个 chip 孤零零挂在一千多像素的格子里 */
.band.tight table.terms { width: auto; min-width: 560px; }
table.terms .dot { display: inline-block; width: 7px; height: 7px; border-radius: 2px;
  margin-right: 6px; vertical-align: 1px; }
.chip { display: inline-block; margin: 2px 6px 2px 0; padding: 2px 10px; border-radius: 7px; min-width: 44px;
  text-align: center; background: #fff; border: 1px solid var(--line); border-left-width: 3px;
  font-size: 12.5px; color: #3a352e; }
.chip:hover { border-color: #c9b995; background: #fffdf7; }
.s-chn { --sc: #b45309; } .s-math { --sc: #1f4f8b; } .s-en { --sc: #0f766e; }
.s-phy { --sc: #7c3aed; } .s-chem { --sc: #be123c; } .s-bio { --sc: #15803d; }
.s-hist { --sc: #a16207; } .s-other { --sc: #8a8275; }
.chip { border-left-color: var(--sc, #c9b995); }
.dot { background: var(--sc, #c9b995); }
.band-note { margin: 8px 0 0; font-size: 12.5px; line-height: 1.9; color: #8a8275; }
.band-note b { color: #8a5a1f; font-weight: 600; }
@media (max-width: 700px) {
  table.terms th, table.terms td { padding: 8px 8px; }
  table.terms th.g { width: 62px; }
  .chip { min-width: 38px; padding: 2px 7px; }
}
"""

# 能动手的器材清单只在 build_math_web.py 维护一份（那才是器材的家），门户这里只借个数。
from build_math_web import math_instruments  # noqa: E402  （同目录脚本，导入无副作用）
from unit_theme import UNIT_THEME, THEME_ORDER, book_of  # noqa: E402  （主题归属的唯一来源）


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def card(book: str) -> str:
    idx = read_json(DERIVED / book / "knowledge_index.json")
    st = idx["stats"]
    grade, term = BOOK_NAME[book]
    flag = ""
    if st["read_char_unique"] < 10:
        flag = '<div class="flag">教材本册没有识字表，会认字为 0 是事实</div>'
    # 「辨一辨」只有书末带词语表的册次才有题，卡片据实写，不写「即将上线」
    hp = DERIVED / book / "homophone.json"
    n_homo = sum(len(v) for v in read_json(hp).values()) if hp.exists() else 0
    forms = "四形态：学一学 · 想一想 · 玩一玩 · 辨一辨" if n_homo else \
            "三形态：学一学 · 想一想 · 玩一玩"
    homo_line = f'<div class="flag">辨一辨 {n_homo} 道同音字题</div>' if n_homo else ""
    # 已并进节页体系的册（语文一上起）：册卡直达册桥，老 <book>/index.html 退役
    bridge = OUT / "prim" / "chn" / book / f"{book}-unit.html"
    href = f"../prim/chn/{book}/{book}-unit.html" if bridge.exists() else f"{book}/index.html"
    return f"""      <a class="book" href="{href}">
        <h2>{grade}<em>{term}</em></h2>
        <div class="meta">{forms}</div>
        <div class="nums">
          <span><b>{st['lessons']}</b>课时</span>
          <span><b>{st['read_char_unique']}</b>会认字</span>
          <span><b>{st['write_char_unique']}</b>会写字</span>
        </div>{homo_line}{flag}
      </a>"""


def chn_chars() -> dict:
    """12 册的会认字 / 会写字去重总数（同一个字在多册出现只算一次）。

    卡片上写的是「学完这 12 册认识多少字」，不是 12 册的点位相加，
    所以这里按 label 去重，不读 stats 里的逐册 unique 再相加。
    """
    r, w = set(), set()
    for p in sorted((ROOT / "data" / "derived" / "chn").glob("*/knowledge/*.json")):
        for pt in read_json(p)["points"]:
            if pt["type"] == "read_char":
                r.add(pt["label"])
            elif pt["type"] == "write_char":
                w.add(pt["label"])
    return {"read": len(r), "write": len(w)}


def math_stats(pattern: str = "math-g*") -> dict:
    """数学的「知识点」= 单元 + 课时 + 例题 + 练习板块（四类点之和）。

    pattern 用来分学段：门户上「小学数学 12 册」那张卡必须只算小学六册
    （传 "math-g[1-6]*"），否则初中六册的数会混进 12 册的卡，卡上写 12 册、
    数字却是 18 册的。全部册的合计另算一次，给顶上「知识点」总计数。
    """
    total = {"units": 0, "examples": 0, "sections": 0, "practices": 0, "goals": 0, "drills": 0}
    for p in sorted(MATH_DERIVED.glob(f"{pattern}/knowledge_index.json")):
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    total["drills"] = sum(sum(len(v["items"]) for v in read_json(p)["units"].values())
                          for p in sorted(MATH_DERIVED.glob("*/drills.json")))
    # 分数 / 百分数单元的口算不在 drills.json 里（教材印的是竖排分数线），按题型另外生成
    total["drills"] += sum(sum(len(v["items"]) for v in read_json(p)["units"].values())
                           for p in sorted(MATH_DERIVED.glob("*/drills_gen.json")))
    total["points"] = total["units"] + total["examples"] + total["sections"] + total["practices"]
    return total


def en_stats(junior: bool = False) -> dict:
    """英语：做完的册才算数。小学 8 册、初中 5 册分开算，首页两张卡各写各的。"""
    total = {"books": 0, "units": 0, "sentences": 0, "words": 0}
    for p in sorted((ROOT / "data" / "derived" / "en").glob("*/meta.json")):
        if (p.parent.name in EN_JUNIOR) != junior:
            continue
        m = read_json(p)
        st = m.get("stats") or m           # 初中五册的统计在 stats 里，小学八册在顶层
        total["books"] += 1
        for k in ("units", "sentences", "words"):
            total[k] += st.get(k, 0)
    return total


# 初中数学六册：跟小学那 12 册同一套口径（单元 / 目标 / 例题），
# 但门户上只放一张「初中数学 6 册」卡——六张册卡在 math/index.html?seg=jhs 里。
JHS_BOOKS = {"math-g7a": "七年级上", "math-g7b": "七年级下",
             "math-g8a": "八年级上", "math-g8b": "八年级下",
             "math-g9a": "九年级上", "math-g9b": "九年级下"}


def jhs_stats() -> dict:
    total = {"units": 0, "goals": 0, "examples": 0}
    for b in JHS_BOOKS:
        st = read_json(MATH_DERIVED / b / "knowledge_index.json")["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


def chem_stats() -> dict:
    """初中化学两册（九上 / 九下）。册页由 build_chem_web.py 生成。"""
    total = {"units": 0, "sections": 0, "subheads": 0, "goals": 0, "practices": 0,
             "experiments": 0, "projects": 0}
    for b in ("chem-g9a", "chem-g9b"):
        p = ROOT / "data" / "derived" / "chem" / b / "knowledge_index.json"
        if not p.exists():
            return {}
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


CHN_J_BOOKS = ("chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b")
CHN_J_NAME = {"chn-g7a": "七年级上册", "chn-g7b": "七年级下册",
              "chn-g8a": "八年级上册", "chn-g8b": "八年级下册",
              "chn-g9a": "九年级上册", "chn-g9b": "九年级下册"}


def chn_j_stats() -> dict:
    """初中语文六册（七上–九下）。只读 outline.json，颗粒是「篇目 + 活动」。

    D-228：目录并进 data/derived/chn/ 了，册号也换成 chn-g7a 这种（跟数学一样），
    但读的仍是 outline.json —— 同目录、不同格式，见 docs/chinese-junior-extract.md。
    """
    total = {"units": 0, "lessons": 0, "self_read": 0, "items": 0}
    for b in CHN_J_BOOKS:
        p = DERIVED / b / "outline.json"
        if not p.exists():
            return {}
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


def card_j(book: str) -> str:
    """初中语文的册卡：数字口径是「单元 / 课时 / 篇自读 / 条目」，没有生字表。"""
    st = read_json(DERIVED / book / "outline.json")["stats"]
    flag = '<div class="flag">第六单元源缺（PDF 串页成九下内容）</div>' if book == "chn-g9a" else ""
    # 已并进节页体系的册（语文一上起）：册卡直达册桥，老 <book>/index.html 退役
    # 初中语文落在 jr/chn/<book>/，与初中数学同一套分段
    bridge = OUT / "jr" / "chn" / book / f"{book}-unit.html"
    href = f"../jr/chn/{book}/{book}-unit.html" if bridge.exists() else f"{book}/index.html"
    return f"""      <a class="book" href="{href}">
        <h2>{CHN_J_NAME[book]}</h2>
        <div class="meta">一单元一页：引导语 · 课文（教读 / 自读*）· 写作 · 整本书阅读</div>
        <div class="nums">
          <span><b>{st['units']}</b>单元</span>
          <span><b>{st['lessons']}</b>课时</span>
          <span><b>{st['self_read']}</b>篇自读</span>
          <span><b>{st['items']}</b>条目</span>
        </div>{flag}
      </a>"""


HIST_BOOKS = ("hist-g7a", "hist-g7b", "hist-g8a", "hist-g8b", "hist-g9a", "hist-g9b")


def hist_stats() -> dict:
    """初中历史六册。册页由 build_hist_web.py 生成。

    上册三册带文本层（到子目），下册三册是扫描件（只到课，subs 为 0）。
    口径不去重、不估算：直接把六册 outline.json 的 stats 相加。
    """
    total = {"units": 0, "lessons": 0, "subs": 0, "appendix": 0}
    for b in HIST_BOOKS:
        p = ROOT / "data" / "derived" / "hist" / b / "outline.json"
        if not p.exists():
            return {}
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


def phy_stats() -> dict:
    """初中物理三册（八上 / 八下 / 九全一册）。册页由 build_phy_web.py 生成。"""
    total = {"units": 0, "sections": 0, "subheads": 0, "goals": 0, "practices": 0}
    for b in ("phy-g8a", "phy-g8b", "phy-g9c"):
        p = ROOT / "data" / "derived" / "phy" / b / "knowledge_index.json"
        if not p.exists():
            return {}
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


BIO_BOOKS = ("bio-g7a",)


def bio_stats() -> dict:
    """初中生物（目前 1 册样例）。册页由 build_bio_web.py 生成。"""
    total = {"units": 0, "chapters": 0, "sections": 0, "subheads": 0, "goals": 0}
    for b in BIO_BOOKS:
        p = ROOT / "data" / "derived" / "bio" / b / "knowledge_index.json"
        if not p.exists():
            return {}
        st = read_json(p)["stats"]
        for k in total:
            total[k] += st.get(k, 0)
    return total


SUB_CLS = {"语文": "s-chn", "数学": "s-math", "英语": "s-en", "物理": "s-phy",
           "化学": "s-chem", "生物": "s-bio", "历史": "s-hist"}
# 高中预期接入的科目（线框里那五科）。只是用来提示「还差哪几科没进注册表」，
# 表里的列和行仍然只按注册表现算——接入一科就自动多一列，这句提示自己消失。
HS_EXPECT = ("语文", "数学", "英语", "物理", "化学")
BANDS = (
    ("primary", "小学", "一册就是半年，一行就是一个年级"),
    ("junior", "初中", "生物七上起、物理八上起、化学九上起"),
    ("senior", "高中", "模块册按多数学校进度摆：同一年在学的几本并在一行，短标签是「必1 / 选2」"),
)


def book_href(book: str) -> str:
    """册 → 册页地址。高中还没做册页，先落到学科页（那一页写明哪册已拆到节）。"""
    if book.startswith("math-a-"):
        return "hs/index.html"
    if book.startswith("chn-a-"):          # 高中语文五册合一张索引页，没有单册页
        return "hs/chn-index.html"
    # 数学册：已并进节页体系的（桥文件 + 节页体系那份单元页都在）走 prim/math/<book>-unit.html，
    # 老的 math/<book>/index.html 对该册退役，这里不再指过去（否则删掉就断链）
    # 初中册（七上–九下）同口径但在 jr/math/<book>/，与小学分家。
    if book.startswith("math-g"):
        seg = "jr" if book.split("-g")[1][0] in "789" else "prim"
        if ((MATH_DERIVED / book / "section_links.json").exists()
                and (OUT / seg / "math" / book / ("%s-unit.html" % book)).exists()):
            return "%s/math/%s/%s-unit.html" % (seg, book, book)
    for pre in ("chn", "math", "en", "phy", "chem", "bio", "hist"):
        if book.startswith(pre + "-"):
            # 语文册已并进节页体系的（语文一上起）：走 prim/chn/<book>/<book>-unit.html，
            # 老 chn/<book>/index.html 对该册退役，不再指过去（否则删掉就断链）
            if pre == "chn":
                seg = "jr" if book.split("-g")[1][0] in "789" else "prim"
                if (DERIVED / book / "section_links.json").exists() and \
                        (OUT / seg / "chn" / book / f"{book}-unit.html").exists():
                    return f"{seg}/chn/{book}/{book}-unit.html"
            return "%s/%s/index.html" % (pre, book)
    return ""


def grade_view() -> str:
    """首页「按年级看」：三个学段各一张表，行=年级，列=科目，格子里是册的短标签。"""
    out = []
    for stage, title, note in BANDS:
        subs, rows = REG.grade_rows(stage)
        if not subs or not rows:
            continue
        head = "".join('<th><i class="dot %s"></i>%s</th>'
                       % (SUB_CLS.get(s, "s-other"), s) for s in subs)
        body = []
        for g in sorted(rows):
            cells = []
            for s in subs:
                items = [x for x in rows[g] if x["subject"] == s]
                if not items:
                    cells.append('<td class="na">·</td>')
                    continue
                inner = "".join(
                    '<a class="chip %s" href="%s" title="%s">%s</a>'
                    % (SUB_CLS.get(s, "s-other"), book_href(x["book"]), x["name"], x["tag"])
                    for x in items)
                cells.append("<td>%s</td>" % inner)
            body.append('<tr><th class="g">%s</th>%s</tr>'
                        % (REG.GRADE_LABEL.get(g, "%d 年级" % g) if stage == "senior"
                           else "%s年级" % "一二三四五六七八九"[g - 1], "".join(cells)))
        band_note = ""
        if stage == "senior":
            missing = [s for s in HS_EXPECT if s not in subs]
            if missing:
                band_note = ('<p class="band-note">高中目前接了<b>%s</b>；%s 的高中册还没进注册表，'
                             '接入后这张表会自动补列。</p>'
                             % (" · ".join(subs), " / ".join(missing)))
        out.append("""<section class="band%s">
  <div class="band-h"><h2>%s</h2><span>%s</span></div>
  <table class="terms"><thead><tr><th class="g">年级</th>%s</tr></thead>
  <tbody>%s</tbody></table>%s
</section>""" % (" tight" if len(subs) <= 2 else "", title, note, head, "".join(body), band_note))
    return "\n".join(out)


def main() -> None:
    cards = "\n".join(card(b) for b in BOOKS)
    total_points = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["points"] for b in BOOKS)
    total_lessons = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["lessons"] for b in BOOKS)
    # 小学语文的单元数：一册 8 个左右的「识字/课文/语文园地」单元，从册索引里数，不手写
    chn_units = sum(len(read_json(DERIVED / b / "knowledge_index.json")["units"]) for b in BOOKS)
    # D-265：tokens 里的变量与 reset 已经从 style.css 挪走，首页也要先注入 tokens，
    # 否则 --paper/--ink 这些变量全空（首页自己那段 :root 只剩 --font）。
    css = ((TPL / "tokens.css").read_text(encoding="utf-8")
           + (TPL / "style.css").read_text(encoding="utf-8") + EXTRA_CSS)
    ms = math_stats()                      # 18 册合计（顶上的知识点总数要用）
    msp = math_stats("math-g[1-6]*")        # 小学 12 册口径（小学数学那张卡）
    es = en_stats()
    esj = en_stats(True)
    cc = chn_chars()
    tools = math_instruments()
    jhs = jhs_stats()
    ps = phy_stats()
    cs = chem_stats()
    cj = chn_j_stats()
    hs = hist_stats()
    bs = bio_stats()
    # 海外课程 · Grade 9–12：条目数与边数一律从 data/marble_hs 的账本数，不手写（D-361）
    import build_marble_hs_web as _HSW
    _hs_rows = []
    for _c in _HSW.SUBJECTS:
        _label = _HSW.LABEL[_c["topics"]][0]
        _t = read_json(ROOT / "data" / "marble_hs" / _c["topics"])["topics"]
        _d = read_json(ROOT / "data" / "marble_hs" / _c["deps"])["dependencies"]
        _hs_rows.append((_label, len(_t), len(_d)))
    hs_n_subj = len(_hs_rows)
    hs_n_topic = sum(r[1] for r in _hs_rows)
    hs_nums = "".join("<span><b>%d</b>%s</span>" % (r[1], r[0]) for r in _hs_rows)
    # 册数 / 科目数一律现算：加一科、加几册之后，页头和「搜一搜 N 册」会自己跟上
    # D-270：算式不再写在这里，data/subjects.json 是唯一来源
    # 卡片上「12 册」这类数字也从注册表取，加册不用回来改文案
    ncard = lambda key: len(REG.card(key)["books"])  # noqa: E731
    n_books = REG.n_books()
    n_subj = REG.n_subj()
    # 「搜一搜 N 册」数的是进索引的册（search.books 并集）。注册表里可能已经有
    # 还没进索引的册（高中数学），拿 n_books 去写这句会给出搜不到的数。
    search_n = len(REG.search_books())
    grade_html = grade_view()
    senior_quick = " · ".join(f"{name} {n}" for name, n in REG.stage_counts("senior"))
    # 高中数学已经拆到节的页数按磁盘上真实的节页数（build_hs_pages 的产物），不手写
    hs_sections = len(list((OUT / "hs").glob("math-a-g1a-*.html")))
    hs_open = 1 if hs_sections else 0       # 已拆到节的册数（目前只有必修第一册）
    # 高中语文：课页按磁盘上的真实产物数（build_chn_hs_pages.py --all），册数与课数不手写
    chn_hs_pages = sorted((OUT / "hs").glob("chn-a-*-*-*.html"))
    chn_hs_lessons = len(chn_hs_pages)
    chn_hs_books = len({p.name.split("-")[2] for p in chn_hs_pages})
    # 初中段标题下那串「语文 6 · 数学 6 · …」，册数与科目都从注册表数出来
    junior_quick = " · ".join(f"{name} {n}" for name, n in REG.stage_counts("junior"))
    # 搜一搜索引收的是 18 册（借册单页 hn 不进索引），单元数是 len(units) 之和，
    # 不等于 math_stats 的 stats.units（那份含 hn 两页，138）。
    search_units = sum(len(read_json(MATH_DERIVED / b / "knowledge_index.json")["units"])
                       for b in list(MATH_BOOK_NAME) + list(JHS_BOOKS))
    # D-228：语文一个父目录装 18 册。小学 12 张册卡仍用 card()（课目 / 生字 / 知识点），
    # 初中 6 张用 card_j()（单元 / 课篇 / 自读 / 条目）——颗粒不同，卡片上的数字也不能抄同一组。
    cards_j = "\n".join(card_j(b) for b in CHN_J_BOOKS)

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>语文 · 学习乐园（小学 12 册 + 初中 6 册）</title>
<style>
{css}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>语文 <span>学习乐园</span></h1>
      <p>一年级到六年级 12 册教材全部按单元接到课时；七到九年级 6 册只做<b>单元结构</b>（人教 2024 统编版）。<br>
         小学每一课按「学一学」（教材要求）、「想一想」（课文知识树）、「玩一玩」（认字辨调）走，有词语表的册还多一个「辨一辨」；初中一单元一页：扉页引导语 + 课文 + 写作 / 整本书阅读。双击打开就能用，不用联网。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{len(BOOKS) + len(CHN_J_BOOKS)}</b><span>册</span></div>
      <div class="stat"><b>{chn_units + cj.get('units', 0)}</b><span>单元</span></div>
      <div class="stat"><b>{total_lessons + cj.get('lessons', 0)}</b><span>课时</span></div>
    </div>
  </div>
  <div class="section-title"><a href="../index.html">← 全部科目</a> · <a href="../search.html">搜一搜 全部 {search_n} 册</a></div>
  <div class="section-title" id="pri">小学 · 1–6 年级 · <b class="stg-n">{len(BOOKS)}</b> 册
    <span class="quick">· <a href="chars.html">字词索引 · 按字查课文</a> · 学一学 / 想一想 / 玩一玩 · 每课都能点</span>
  </div>
  <div class="shelf">
{cards}
  </div>
  <div class="section-title" id="jhs">初中 · 7–9 年级 · <b class="stg-n">{len(CHN_J_BOOKS)}</b> 册
    <span class="quick">· 一单元一页：引导语 · 课文 · 写作 · 整本书阅读</span>
  </div>
  <div class="shelf">
{cards_j}
  </div>
  <div class="note-box">
    初中六册没有统一生字表、没有拼音注音，颗粒是「篇目 + 活动」，所以只摆<b>结构</b>，
    不另写「这一单元要会」；小学十二册仍是「课时 + 生字表」。同一科的两种颗粒，
    但目录和地址是同一套：<code>chn/chn-g7a</code> 和 <code>chn/chn-g1a</code> 并排。
  </div>
</div>
</body>
</html>
"""
    CHN_OUT.mkdir(parents=True, exist_ok=True)
    (CHN_OUT / "index.html").write_text(html, encoding="utf-8")
    print(f"-> output/web/chn/index.html  {(CHN_OUT / 'index.html').stat().st_size / 1024:.0f} KB")
    print(f"12 册：{total_lessons} 课时")

    portal = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>课本学习工具（小学 · 初中 · 高中）</title>
<style>
{css}
/* 首页是卡片墙：宽屏上原来卡在 900px，四张科目卡挤在中间、两边空一大片；
   列数跟着屏宽走，所以放宽到 1400px（只有首页这样，搜索页仍用 1020） */
.wrap {{ max-width: 1400px; }}
.book .flag.on {{ color: #b4691f; font-weight: 600; }}
.shelf {{ grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); }}
.book .nums span {{ text-align: left; }}
/* 手机上让 hero 竖排：不然统计胶囊会被右侧「错题本」挤成 2+1 */
@media (max-width: 620px) {{
  .hero {{ display: block; }}
  .stats {{ margin-top: 14px; }}
  .stat {{ flex: 1 1 calc(33.333% - 7px); min-width: 0; }}
}}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>课本 <span>学习工具</span></h1>
      <p>把课本变成能点的东西：认字辨调、单元脑图、知识扩展。<br>
         默认<b>按年级看</b>：一年一行，同一年的书摆在一格里；高中是模块册（必修 / 选择性必修），
         同一年在学的几本并在一行。<br>
         按学段分开摆：{REG.stage_line('primary')}、
         {REG.stage_line('junior')}、{REG.stage_line('senior')}。全部是本地网页，双击就能打开，不联网、不用装东西。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{n_subj}</b><span>科目</span></div>
      <div class="stat"><b>{n_books}</b><span>册</span></div>
    </div>
    <div id="wb-slot" class="wb-slot"></div>
  </div>
  <div class="viewbar">
    <button class="vb-btn on" data-v="grade" type="button">按年级看</button>
    <button class="vb-btn" data-v="subj" type="button">按科目看</button>
    <span class="vb-links"><a href="today.html">今天练 10 道</a><a href="search.html">搜一搜 {search_n} 册</a></span>
  </div>
  <div id="view-grade">
  {grade_html}
  </div>
  <div id="view-subj" style="display:none">
  <div class="section-title">小学 · <b class="stg-n">{len(REG.stage_books('primary'))}</b> 册
    <span class="quick">· <a href="today.html">今天练 10 道</a> · <a href="search.html">搜一搜 {search_n} 册</a></span>
    <span class="wk" id="wk-flag"></span>
  </div>
  <div class="shelf">
    <a class="book" href="chn/index.html">
      <h2>小学语文 <em>{ncard('chn-pri')} 册</em></h2>
      <div class="meta">一册一页：学一学 · 想一想 · 玩一玩</div>
      <div class="nums">
        <span><b>{chn_units}</b>单元</span>
        <span><b>{total_lessons}</b>课时</span>
        <span><b>{cc['read']}</b>会认字</span>
        <span><b>{cc['write']}</b>会写字</span>
      </div>
      <div class="flag">{ncard('chn-pri')} 册全部打通；三种形态逐课都能用，有词语表的册还多一个辨一辨</div>
    </a>
    <a class="book" href="math/index.html?seg=prim">
      <h2>小学数学 <em>{ncard('math-pri')} 册</em></h2>
      <div class="meta">一册一页：单元目标 · 课时 · 例题 · 练习板块 · 单元脑图 · 口算</div>
      <div class="nums">
        <span><b>{msp['units']}</b>单元</span>
        <span><b>{msp['examples']}</b>例题</span>
        <span><b>{msp['goals']}</b>条目标</span>
        <span><b>{msp['drills']}</b>道口算</span>
      </div>
      <div class="flag">{ncard('math-pri')} 册单元目标全部写完，每单元都能玩「想一想」和「算一算」，其中 {len(tools)} 处还能动手</div>
    </a>
    <a class="book" href="en/index.html">
      <h2>小学英语 <em>{ncard('en-pri')} 册</em></h2>
      <div class="meta">一册一页：课文句子 · 单元词表 · 练一练（五下、六下无中文词表）</div>
      <div class="nums">
        <span><b>{es['units']}</b>单元</span>
        <span><b>{es['sentences']}</b>句话</span>
        <span><b>{es['words']}</b>个词</span>
      </div>
      <div class="flag">{es['books']} 册全通；另有一页「1–2 年级怎么起步」，给家长排每天听什么、说什么</div>
    </a>
  </div>

  <div class="section-title">初中 · <b class="stg-n">{len(REG.stage_books('junior'))}</b> 册
    <span class="quick">· {junior_quick}</span>
  </div>
  <div class="shelf">
    <a class="book" href="chn/index.html#jhs">
      <h2>初中语文 <em>{ncard('chn-jhs')} 册</em></h2>
      <div class="meta">七上–九下（人教 2024 统编版）：一单元一页，单元引导语 · 课文（教读 / 自读）· 写作 · 整本书阅读 · 古诗词诵读</div>
      <div class="nums">
        <span><b>{cj.get('units', 0)}</b>单元</span>
        <span><b>{cj.get('lessons', 0)}</b>课时</span>
        <span><b>{cj.get('self_read', 0)}</b>篇自读</span>
        <span><b>{cj.get('items', 0)}</b>条目</span>
      </div>
      <div class="flag">初中语文没有统一生字表、没有拼音注音，颗粒就是「篇目 + 活动」，所以这六册只摆结构，不另写「这一单元要会」；「活动·探究」单元里课文排在任务一之下。九上第六单元源 PDF 串页成九下内容，先留空</div>
    </a>
    <a class="book" href="en/index.html#jhs">
      <h2>初中英语 <em>{ncard('en-jhs')} 册</em></h2>
      <div class="meta">七上–九上（人教 2024 新版，这套没有九年级下册）：一单元一页，BIG Question · 单元目标 · Section A/B 课文 · 带音标的词表 · 练一练</div>
      <div class="nums">
        <span><b>{esj['units']}</b>单元</span>
        <span><b>{esj['sentences']}</b>句话</span>
        <span><b>{esj['words']}</b>个词</span>
      </div>
      <div class="flag">五册和小学八册同一套版面；八下、九上的书末词表是 A–Z 排序、没有单元小标题，词条靠每条结尾的页码归单元</div>
    </a>
    <a class="book" href="math/index.html?seg=jhs">
      <h2>初中数学 <em>{ncard('math-jhs')} 册</em></h2>
      <div class="meta">七上–九下 · 同一套页签（单元目标 · 课时 · 例题 · 单元脑图）</div>
      <div class="nums">
        <span><b>{jhs['units']}</b>单元</span>
        <span><b>{jhs['examples']}</b>例题</span>
        <span><b>{jhs['goals']}</b>条目标</span>
        <span><b>{ncard('math-pri') + ncard('math-jhs')}</b>册同一根线</span>
      </div>
      <div class="flag">八上「十字相乘与分组分解」、八下「数据的分析」、九下「侧面展开图」「概率」借湘教版补位；点进去只看初中六册，册卡就在那一页</div>
    </a>
    <a class="book" href="phy/index.html">
      <h2>初中物理 <em>{ncard('phy-jhs')} 册</em></h2>
      <div class="meta">八上 · 八下 · 九全一册（人教物理没有九上九下之分）：一单元一页，目标 · 课时 · 课内知识点 · 练习页</div>
      <div class="nums">
        <span><b>{ps.get('units', 0)}</b>单元</span>
        <span><b>{ps.get('sections', 0)}</b>课时</span>
        <span><b>{ps.get('subheads', 0)}</b>知识点</span>
        <span><b>{ps.get('goals', 0)}</b>条目标</span>
      </div>
      <div class="flag">物理的知识点不是例题，是课内小标题（三册只有 14 条例题）；「跨学科实践」在教材里就是正式的一节课，页上单独标出来。物理的知识点按「课内小标题」算，和数学「单元知识点」不是同一把尺，没并在上面那个总数里</div>
    </a>
    <a class="book" href="chem/index.html">
      <h2>初中化学 <em>{ncard('chem-jhs')} 册</em></h2>
      <div class="meta">九上 · 九下（人教 2024 版，初中化学只有九年级两册）：一单元一页，目标 · 课题 · 课题内小标题 · 练习页</div>
      <div class="nums">
        <span><b>{cs.get('units', 0)}</b>单元</span>
        <span><b>{cs.get('sections', 0)}</b>课题</span>
        <span><b>{cs.get('subheads', 0)}</b>知识点</span>
        <span><b>{cs.get('goals', 0)}</b>条目标</span>
      </div>
      <div class="flag">知识点颗粒是课题里的「一、二、」小标题（教材 12pt 蓝紫字），比物理更碎一档；教材里 {cs.get('experiments', 0)} 个「实验活动」和 {cs.get('projects', 0)} 个「跨学科实践活动」各算独立一节，页上带暖色角标。化学知识点同样没并进顶部总数</div>
    </a>
    <a class="book" href="bio/index.html">
      <h2>初中生物 <em>{ncard('bio-jhs')} 册</em></h2>
      <div class="meta">七上（人教 2024 课标修订）：一单元一页，单元目标 · 章 · 节 · 节内小标题</div>
      <div class="nums">
        <span><b>{bs.get('units', 0)}</b>单元</span>
        <span><b>{bs.get('chapters', 0)}</b>章</span>
        <span><b>{bs.get('sections', 0)}</b>节</span>
        <span><b>{bs.get('subheads', 0)}</b>知识点</span>
      </div>
      <div class="flag"><b>这一科是样例</b>：按 docs/new-subject-checklist.md 接入，模板与左栏复用物理那套壳；层级照教材目录手写、页码为占位，raw_material 放入生物 PDF 后换成真实抽取结果</div>
    </a>
    <a class="book" href="hist/index.html">
      <h2>初中历史 <em>{ncard('hist-jhs')} 册</em></h2>
      <div class="meta">中国历史七上 / 七下 / 八上 / 八下 · 世界历史九上 / 九下（人教 2024 统编版）：一单元一页，单元要求原文 · 课 · 课内小标题 · 书末大事年表</div>
      <div class="nums">
        <span><b>{hs.get('units', 0)}</b>单元</span>
        <span><b>{hs.get('lessons', 0)}</b>课</span>
        <span><b>{hs.get('subs', 0)}</b>子目</span>
      </div>
      <div class="flag">教材的颗粒就是「课 → 子目」，所以历史不写知识点、不写目标。上册三册带文本层，做到子目；下册三册（七下 / 八下 / 九下）源是扫描件，改用目录页 OCR 定结构，<b>只到课</b>——扫描件里子目与正文框高只差 3–5px，硬抽会把地图标注当小标题，所以那两个数字（{hs.get('subs', 0)} 子目）只来自上册三册</div>
    </a>
  </div>

  <div class="section-title">高中 · <b class="stg-n">{len(REG.stage_books('senior'))}</b> 册
    <span class="quick">· {senior_quick}</span>
  </div>
  <div class="shelf">
    <a class="book" href="hs/index.html">
      <h2>高中数学 <em>{ncard('math-hs')} 册</em></h2>
      <div class="meta">人教 A 版必修 + 选择性必修：必修第一册已经拆到节，一节一页，正文按教材原页重排（三线表、分式、插图都还原）</div>
      <div class="nums">
        <span><b>{hs_open}</b>册拆到节</span>
        <span><b>{hs_sections}</b>节</span>
      </div>
      <div class="flag">其余四册的 PDF 还没进管线；公式以 Unicode 数学符号直接排版，不引 KaTeX</div>
    </a>
    <a class="book" href="hs/chn-index.html">
      <h2>高中语文 <em>{ncard('chn-hs')} 册</em></h2>
      <div class="meta">人教版必修上/下 + 选择性必修上/中/下：一课一页，篇名、作者、正文、页底注释、学习提示都在，诗行逐行、散文按缩进并段</div>
      <div class="nums">
        <span><b>{chn_hs_books}</b>册</span>
        <span><b>{chn_hs_lessons}</b>课</span>
      </div>
      <div class="flag">70 课里 69 课注释与上标记精确对平，必修下 五-10 有 1 条标记缺注（已入台账、页脚标「待校」）；插图与手迹未收录</div>
    </a>
  </div>
  </div><!-- /#view-subj -->
  <div class="section-title">跨科目 <span class="quick">· 看知识怎么排、谁先谁后</span></div>
  <div class="shelf">
    <a class="book" href="mathematics.html" style="grid-column: 1 / -1">
      <h2>概念地图 <em>六科排开</em></h2>
      <div class="meta">数学按 __N_THEME__ 个主题、语文按 __N_CHN_LINE__ 条能力线、英语按 __N_EN_DOM__ 个域、__N_EN_PILE__ 根话题桩、物理按 __N_PHY_THEME__ 条主题线、化学按 __N_CHEM_THEME__ 条主题线、历史按 __N_HIST_PERIOD__ 个时段，各自把册次竖着排开；语文另有一张按「概念 · 识字 · 方法」分类的（在语文那张的页头）；三科 __N_ALL__ 条还有一张能转的立体星图</div>
      <div class="nums">
        <span><b>__N_MATH__</b>条数学</span>
        <span><b>__N_CHN__</b>条语文</span>
        <span><b>__N_EN_ITEM__</b>条英语条目</span>
        <span><b>22</b>章物理</span>
        <span><b>11</b>单元化学</span>
        <span><b>__N_HIST_UNIT__</b>单元历史</span>
        <span><b>__N_ALL__</b>条星图</span>
      </div>
      <div class="flag">看的是「什么先学、什么后学」——不是课程标准，也不是标准答案</div>
    </a>
  </div>

  <div class="section-title">海外课程 · Grade 9–12
    <span class="quick">· Marble 上游只编到初中；这一段按同一口径自己接的</span>
  </div>
  <div class="shelf">
    <a class="book" href="marble-hs.html" style="grid-column: 1 / -1">
      <h2>海外课程 · Grade 9–12 <em>{hs_n_subj} 科</em></h2>
      <div class="meta">学段、域、先修边沿用 Marble 的写法，锚点换成公开预科大纲的单元编号（CCSS 数学高中带 / C3 社会科 9–12 / AP 理化生与 AP CSA·CSP）。一科一节，每条主题一张卡：一句话是什么、几岁、先修是谁、认领哪条课标单元。</div>
      <div class="nums">
        <span><b>{hs_n_topic}</b>条主题</span>
        {hs_nums}
      </div>
      <div class="flag">同一批点也在双星系右盘的 14–18 岁环上；这边是能读的文字版</div>
    </a>
  </div>

  <div class="section-title">六张图：横轴不同，纵轴相同</div>
  <div class="shape">
    <div class="shape-col">
      <h3><a href="mathematics.html">数学</a> <em>__N_THEME__ 列</em></h3>
      <ul>
        <li>横轴是<b>主题</b>，按教材里第一次出现的顺序排：数的认识 → 立体图形 → 加减法 → … → 比和比例。</li>
        <li>（先看小学 12 册）__M_UNITS__ 个知识单元，其中 <b>__M_ONCE__ 条主题只在一册出现过</b>（周长、比和比例、因数与倍数都是）。</li>
        <li>初中六册（七上–九下）接在同一根横轴下面：18 册共 <b>136 个单元</b>、仍是 23 条主题，图上用虚线标了小学/初中的学段分界。</li>
        <li>__M_BUSY__ 条最挤，__M_THIN__ 条最稀——<b>条数不等于难度</b>，六年级一条常顶低年级几条。</li>
      </ul>
    </div>
    <div class="shape-col">
      <h3><a href="chnmap.html">语文</a> <em>5 列 19 线</em></h3>
      <ul>
        <li>横轴和数学一样<b>一列 = 一个 Marble 域</b>（5 个域有落点）：列里一根竖桩是一条线，共 19 条——3 条先决（拼音 / 识字 / 写字）+ 16 条读写线。</li>
        <li>识字、写字两条线铺到 <b>五年级下（__C_LIT__ 册）</b>；六年级上、六年级下 的单元目标里不再写识字数。</li>
        <li>16 条读写线里，<b>「留心观察」到 四年级上 就结束</b>——教材的「观察」只有三个单元。</li>
      </ul>
    </div>
    <div class="shape-col">
      <h3><a href="enmap.html">英语</a> <em>__N_EN_DOM__ 个域 __N_EN_PILE__ 根桩</em></h3>
      <ul>
        <li>横轴和数学、语文一样<b>一列 = 一个 Marble 域</b>（9 个域里 __N_EN_DOM__ 个有落点）；列里一根竖桩是一个话题，共 __N_EN_PILE__ 根；点不是单元，是<b>一条「能做什么」</b>（教材目标表的一行，或课文里的一句功能句），共 __N_EN_ITEM__ 条。</li>
        <li>这些条目全是「能做什么」（课本写的就是单元目标句）——所以<b>口语交际一列占 __E_SPK_PCT__%</b>，不是分类分歪了，是教材把目标写成了说话。</li>
        <li>五下、六下 两册的单元目标<b>还没抽</b>：那两行有册名、没有点。图上照实留空，不拿 0 顶。</li>
      </ul>
    </div>
    <div class="shape-col">
      <h3><a href="phymap.html">物理</a> <em>__N_PHY_THEME__ 条主题线</em></h3>
      <ul>
        <li>横轴是<b>主题线</b>（我们切的，不是课标的三条大字）：运动与测量、声与光、热与物态 … 电学、电与磁、信息与能源。</li>
        <li><b>电学一格最粗</b>：九全一册 5 章压在一列，26 条目标占全科 22%。</li>
        <li>热学被册次切开了：物态变化在八上、内能在九全，<b>中间隔一整年</b>——同一列上下两格不相邻就是这条线断过。</li>
      </ul>
    </div>
    <div class="shape-col">
      <h3><a href="chemmap.html">化学</a> <em>__N_CHEM_THEME__ 条主题线</em></h3>
      <ul>
        <li>只有 2 册 11 单元，横轴 __N_CHEM_THEME__ 条主题线：气体与碳、水与溶液、能源与社会都是<b>上下一对</b>。</li>
        <li><b>酸碱盐只在最末</b>（第 10 单元），前面 9 个单元都是它的前置。</li>
        <li>化学计算单列一列，因为教材把它编成一整个单元，不是散在各章的技巧。</li>
      </ul>
    </div>
    <div class="shape-col">
      <h3><a href="histmap.html">历史</a> <em>__N_HIST_PERIOD__ 个时段</em></h3>
      <ul>
        <li>历史<b>没有主题线可用</b>（单元名本身就是「时期 + 一句主题」），所以横轴换成时段：前 5 段中国史、后 3 段世界史。</li>
        <li><b>中外同期不在同一册</b>：八上是 1840 年以后的中国，九上才回头讲 1500 年以后的世界。</li>
        <li>1917 年以后全压在九下（16 课），是六册里单册跨度最大的一段。</li>
      </ul>
    </div>
  </div>
  <p class="shape-note">六张的<b>纵轴都是册次</b>（一年级上 在最下面、往上年级递增；<b>数学到九年级下、物理到九年级全一册、化学到九年级下册、历史到九年级下册</b>，语文、英语只到六年级下），所以能并排看；<b>横轴各是各的</b>——数学是主题、语文是能力线、英语是域（域里按话题分桩、话题再按用途分六组）、物理与化学是主题线、历史是时段。所以同一根竖线在六张图上不是一个意思。</p>
  <p class="more">另外三页，不是书架，是看「同一片知识怎么排」用的：
    <a href="map3d-pair.html">双星系 · 人教版 × 海外版</a> ·
    <a href="marble.html">Marble 覆盖条</a> ·
    <a href="marble-cover.html">Marble × 我方：概念覆盖</a>
  </p>

</div>
<!--WB_JS-->
<!--WB_INIT-->
<!--WK_JS-->
<!--VIEW_JS-->
</body>
</html>
"""
    wb_js = (TPL / "wrongbook.js").read_text(encoding="utf-8")
    book_map = {
        "chn": {k: g + t for k, (g, t) in BOOK_NAME.items()},
        "math": {k: g + t for k, (g, t) in MATH_BOOK_NAME.items()},
        "en": {**{k: g + t for k, (g, t) in EN_BOOK_NAME.items()},
               **{k: g + t for k, (g, t) in EN_JUNIOR.items()}},
    }
    wb_init = """<script>
(function () {
  var BOOKS = __BOOKS__, SUBJ = { chn: '语文', math: '数学', en: '英语' };
  function bookName(s, b) { return (SUBJ[s] || s) + ' · ' + ((BOOKS[s] || {})[b] || b); }
  function jumpHref(r) {
    if (r.subject === 'math')
      return 'math/' + r.book + '/index.html?u=' + encodeURIComponent(r.ref || '') + '&tab=drill';
    if (r.subject === 'en')
      return 'en/' + r.book + '/index.html?u=' + encodeURIComponent(r.ref || '') + '&tab=quiz';
    return 'chn/' + r.book + '/index.html?l=' + encodeURIComponent(r.ref || '') + '&tab=game';
  }
  function open() {
    WrongBook.openAll({ bookName: bookName, jumpHref: jumpHref, onChange: paint });
  }
  function paint() {
    var slot = document.getElementById('wb-slot');
    if (!slot) return;
    var n = WrongBook.count({});
    slot.innerHTML = '';
    var b = document.createElement('button');
    b.className = 'wb-badge' + (n ? ' on' : '');
    b.textContent = '错题本 ' + n + ' 道';
    b.onclick = open;
    slot.appendChild(b);
  }
  paint();
  window.__wbPaint = paint;      // 给自测脚本用：塞完假数据可以重画徽标
})();
</script>""".replace("__BOOKS__", json.dumps(book_map, ensure_ascii=False))
    wk_js = """<script>
(function () {
  var KEY = 'es.today.hist.v1';
  var el = document.getElementById('wk-flag');
  if (!el) return;
  function dayKey(d) {
    var m = d.getMonth() + 1, x = d.getDate();
    return d.getFullYear() + '-' + (m < 10 ? '0' : '') + m + '-' + (x < 10 ? '0' : '') + x;
  }
  var all;
  try { all = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { return; }
  if (!Array.isArray(all)) return;
  var rounds = 0, n = 0, ok = 0, i, j, d, k, r;
  for (i = 0; i < 7; i++) {
    d = new Date(); d.setDate(d.getDate() - i);
    k = dayKey(d);
    for (j = 0; j < all.length; j++) {
      r = all[j];
      if (r && r.d === k) { rounds++; n += r.n || 0; ok += r.ok || 0; }
    }
  }
  if (!rounds) return;   // 没练过就不改这句话——门户上摆一个「0」只会让人泄气
  el.textContent = '这一周 ' + rounds + ' 次 · ' + n + ' 道 · 答对 ' + ok + ' 道（'
    + (n ? Math.round(ok / n * 100) : 0) + '%）';
  el.className = 'wk on';
})();
</script>"""
    view_js = """<script>
(function () {
  var btns = document.querySelectorAll('.vb-btn');
  var vg = document.getElementById('view-grade');
  var vs = document.getElementById('view-subj');
  if (!btns.length || !vg || !vs) return;
  function show(v) {
    vg.style.display = v === 'grade' ? '' : 'none';
    vs.style.display = v === 'subj' ? '' : 'none';
    for (var i = 0; i < btns.length; i++)
      btns[i].classList.toggle('on', btns[i].getAttribute('data-v') === v);
    try { localStorage.setItem('es.home.view', v); } catch (e) {}
  }
  for (var i = 0; i < btns.length; i++)
    btns[i].onclick = function () { show(this.getAttribute('data-v')); };
  // 默认是「按年级看」（HTML 里就是它可见）；只有上次主动切到按科目时才跟回来
  var last = null;
  try { last = localStorage.getItem('es.home.view'); } catch (e) {}
  if (last === 'subj') show('subj');
})();
</script>"""
    portal = (portal.replace("<!--WB_JS-->", "<script>\n" + wb_js + "\n</script>")
                    .replace("<!--WB_INIT-->", wb_init)
                    .replace("<!--WK_JS-->", wk_js)
                    .replace("<!--VIEW_JS-->", view_js))
    # 三张概念地图上的数字都从数据来（主题数、话题数会随拆分/归并变，写死就会错）
    _base = ROOT / "data" / "derived"
    _c = read_json(_base / "concepts.json")["concepts"]
    _en_themes, _en_units, _en_per = set(), 0, {}
    for _b in sorted((_base / "en").iterdir()):
        _f = _b / "themes.json"
        if _f.exists():
            _t = read_json(_f)["units"]
            _en_units += len(_t)
            _en_per[_b.name] = len(_t)
            _en_themes |= {v for v in _t.values() if v}
    # 数学要和 mathematics.html 上的「191 条上链」对齐：只算知识与技能，且不含「综合实践」那 34 条活动页
    _n_math = sum(1 for c in _c
                  if c["subject"] == "math" and c["type"] in ("concept", "skill")
                  and UNIT_THEME.get(c["unit_id"]) != "综合实践")
    _chn_lines = read_json(_base / "chn_lines.json")
    _n_chn = sum(l["n"] for l in _chn_lines["lines"])
    # 主题数要和 mathematics.html 上的一致：进图的那批，不含「综合实践」
    _n_theme = len({UNIT_THEME[c["unit_id"]] for c in _c
                    if c["subject"] == "math" and c["type"] in ("concept", "skill")}
                   & set(THEME_ORDER))
    # 英语那张是「域 → 话题桩 → 条目」三层，桩数是 域×话题 的组合数，不能拿「话题数」去顶
    import marble_scopes as _MS
    _en_meta, _en_theme_of = {}, {}
    for _bn in ("en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g5b", "en-g6a", "en-g6b"):
        for _u in read_json(_base / "en" / _bn / "units.json")["units"]:
            _en_meta["%s-u%d" % (_bn, _u["no"])] = _u
        for _k, _v in read_json(_base / "en" / _bn / "themes.json")["units"].items():
            _en_theme_of["%s-u%s" % (_bn, _k)] = _v
    _en_items = [c for c in _c if c["subject"] in ("en", "eng") and c["unit_id"] in _en_meta]
    _en_doms = {}
    for _c2 in _en_items:
        _en_doms.setdefault(_MS.cls_en(_c2), set()).add(
            _en_theme_of.get(_c2["unit_id"]) or _en_meta[_c2["unit_id"]]["name"])
    _n_en_pile = sum(len(v) for v in _en_doms.values())
    _n_en_spk = round(100.0 * sum(1 for _c2 in _en_items if _MS.cls_en(_c2) == _MS.SPEAK) / len(_en_items))
    # 英语那张页内写着「186 条 / 96 根」，这里不再手搓 +2/+1——直接调 build_enmap 现算，
    # 页内口径一变首页跟着变，两边不会再差数（五下六下补录进来后就差不起了）
    import build_enmap as _BEM
    _en_p, _en_ctx = _BEM.build("xs")
    _n_en_item = _en_p["stats"]["items"]
    _n_en_pile = _en_p["stats"]["piles"]
    _n_en_dom = _en_p["stats"]["ndom"]
    _n_en_spk = round(100.0 * len(_en_ctx["by_dom"].get(_MS.SPEAK, [])) / _n_en_item)
    portal = (portal.replace("__N_MATH__", str(_n_math))
                    .replace("__N_CHN__", str(_n_chn))
                    .replace("__N_CHN_LINE__", str(len(_chn_lines["lines"])))
                    .replace("__N_THEME__", str(_n_theme))
                    .replace("__N_EN__", str(_en_units))
                    .replace("__N_EN_THEME__", str(len(_en_themes)))
                    .replace("__N_EN_ITEM__", str(_n_en_item))
                    .replace("__N_EN_DOM__", str(_n_en_dom))
                    .replace("__N_EN_PILE__", str(_n_en_pile))
                    .replace("__E_SPK_PCT__", str(_n_en_spk))
                    .replace("__N_PHY_THEME__", str(len(build_phymap.THEMES)))
                    .replace("__N_CHEM_THEME__", str(len(build_chemmap.THEMES)))
                    .replace("__N_HIST_PERIOD__", str(len(build_histmap.PERIODS)))
                    .replace("__N_HIST_UNIT__", str(len(build_histmap.UNIT_PERIOD)))
                    .replace("__N_ALL__", str(len(_c))))

    # ---------- 首页「三张图，横轴不同，纵轴相同」 ----------
    # 数字全现算：图上改了这里跟着变。三条 assert 只守最容易悄悄变的那几个。
    import collections as _col
    # 只数小学 12 册：UNIT_THEME 里已登记七年级单元，但首页三句讲的是小学这张图。
    _pb = {"math-g%da" % _g for _g in range(1, 7)} | {"math-g%db" % _g for _g in range(1, 7)}
    _ut = {_u: _t for _u, _t in UNIT_THEME.items() if book_of(_u) in _pb}
    _mu = _col.Counter(t for t in _ut.values() if t != "综合实践")
    _mb = _col.defaultdict(set)
    for _u, _t in _ut.items():
        if _t != "综合实践":
            _mb[_t].add(book_of(_u))
    _m_once = sum(1 for _t in _mb if len(_mb[_t]) == 1)
    _m_units = sum(_mu.values())
    _mper = _col.Counter((c["grade"], c["semester"]) for c in _c
                         if c["subject"] == "math" and c["type"] in ("concept", "skill")
                         and (c["grade"] or 0) <= 6
                         and UNIT_THEME.get(c["unit_id"]) != "综合实践")
    _m_busy, _m_busy_n = _mper.most_common(1)[0]
    _m_thin_n = min(_mper.values())
    _sem = {"a": "上", "b": "下"}
    _m_thin_labs = ["%s年级%s" % ("一二三四五六"[g - 1], _sem.get(s, s)) for (g, s), n in sorted(_mper.items())
                    if n == _m_thin_n]
    _lit_books = sum(1 for _b in BOOKS
                     if any(g["type"] == "read_char"
                            for _u in read_json(DERIVED / _b / "knowledge_index.json")["units"]
                            for g in (_u.get("goals") or [])))
    _en_std = _col.Counter(_en_per.values()).most_common(1)[0][0]
    assert _m_units == 78 and _m_once == 8, "数学的形状变了，首页那三句要重写"
    assert _m_busy == (4, "b") and _m_busy_n == 24, "四年级下 不再是最挤的一册"
    assert _m_thin_labs == ["一年级上", "二年级上", "二年级下"], "最稀的三册变了"
    assert _lit_books == 10, "识字列不再覆盖 10 册"

    portal = (portal.replace("__M_UNITS__", str(_m_units))
                    .replace("__M_ONCE__", str(_m_once))
                    .replace("__M_BUSY__", "%s年级%s %d" % ("一二三四五六"[_m_busy[0] - 1], _sem[_m_busy[1]], _m_busy_n))
                    .replace("__M_THIN__", "%s 各 %d" % ("、".join(_m_thin_labs), _m_thin_n))
                    .replace("__C_LIT__", str(_lit_books))
                    .replace("__E_STD__", str(_en_std)))
    (OUT / "index.html").write_text(portal, encoding="utf-8")
    print(f"-> output/web/index.html（科目门户）  {(OUT / 'index.html').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()

