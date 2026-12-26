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
    """两页：语文书架（output/web/chn/index.html）、首页指南（output/web/index.html）。"""
    cards = "\n".join(card(b) for b in BOOKS)
    total_lessons = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["lessons"] for b in BOOKS)
    # 小学语文的单元数：一册 8 个左右的「识字/课文/语文园地」单元，从册索引里数，不手写
    chn_units = sum(len(read_json(DERIVED / b / "knowledge_index.json")["units"]) for b in BOOKS)
    # D-265：tokens 里的变量与 reset 已经从 style.css 挪走，书架页也要先注入 tokens，
    # 否则 --paper/--ink 这些变量全空（页面自己那段 :root 只剩 --font）。
    css = ((TPL / "tokens.css").read_text(encoding="utf-8")
           + (TPL / "style.css").read_text(encoding="utf-8") + EXTRA_CSS)
    cj = chn_j_stats()
    # 「搜一搜 N 册」数的是进索引的册（search.books 并集）。注册表里可能已经有
    # 还没进索引的册（高中数学），拿 n_books 去写这句会给出搜不到的数。
    search_n = len(REG.search_books())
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

    # —— 首页指南（output/web/index.html）——
    # 版式换成节页体系那一套（左栏目录 + 白纸正文卡）；册数、单元、课时、字数这些数字
    # 全在 home_guide 里现算，这里只把「册 → 册页地址」的规则和学年表递过去，
    # 免得同一套口径在两处各写一遍。
    import home_guide
    portal = home_guide.render(grade_html=grade_view(), book_href=book_href)
    (OUT / "index.html").write_text(portal, encoding="utf-8")
    print(f"-> output/web/index.html（首页指南）  {(OUT / 'index.html').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
