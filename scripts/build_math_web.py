"""把数学知识点层打成可直接双击打开的网页。

产物
- output/web/math/index.html                      数学书架（12 册，做过的能点进去）
- output/web/math/<book>/index.html               单册单元导航（数据内联，离线可用）

用法
    python scripts/build_math_web.py [book_id ...]
"""

from __future__ import annotations

import json
import sys
from html import escape as _esc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "math"
KNOW = ROOT / "data" / "knowledge"
TPL = ROOT / "web" / "templates"
VENDOR = ROOT / "web" / "vendor"
OUT = ROOT / "output" / "web" / "math"
CHAINS = ROOT / "data" / "derived" / "chains.json"
# 单元图谱块（D-327）：clean 图按单元聚合的一份，跟 map3d-pair 的星团引力同一份事实。
# 由 build_unit_graph_block.py 现算；缺文件就整块不注入（页面照旧，不编数据）。
GRAPH = ROOT / "data" / "derived" / "unit_graph_block.json"
_GRAPH_ALL = json.loads(GRAPH.read_text(encoding="utf-8")).get("units", {}) if GRAPH.exists() else {}
# 链条是按册切好的：每册只注入自己那几百字节，不让全表进每一页
_CHAINS_ALL = json.loads(CHAINS.read_text(encoding="utf-8")) if CHAINS.exists() else {}
CHAINS_DATA = _CHAINS_ALL.get("by_book", {})
# 域全表也是按册裁：只带这一册单元出现过的那几个域（几何 31 条只进几何相关的册）
DOMAINS_DATA = _CHAINS_ALL.get("domains", {})

BOOK_NAME = {
    "math-g1a": "一年级上册", "math-g1b": "一年级下册",
    "math-g2a": "二年级上册", "math-g2b": "二年级下册",
    "math-g3a": "三年级上册", "math-g3b": "三年级下册",
    "math-g4a": "四年级上册", "math-g4b": "四年级下册",
    "math-g5a": "五年级上册", "math-g5b": "五年级下册",
    "math-g6a": "六年级上册", "math-g6b": "六年级下册",
    # 初中六册（人教七上–九下）。八下第 6 单元「数据的分析」按湘教版补，已并入 g8b；
    # 九下的「概率」在湘教里独立成章，单独一册页（math-g9b-hn），卡片上写明借自哪本。
    "math-g7a": "七年级上册", "math-g7b": "七年级下册",
    "math-g8a": "八年级上册", "math-g8b": "八年级下册",
    "math-g9a": "九年级上册", "math-g9b": "九年级下册",
}

# 借册单页：只有借来的那一章，不占小学 12 册 / 初中 6 册的册号。
# 八下的「数据的分析」已经并进 g8b 那一页（免得同一章出现两次），所以这里只留九下的「概率」。
HN_BOOKS = ["math-g9b-hn"]
HN_NAME = {"math-g9b-hn": "九年级下册 · 侧面展开图 / 概率（湘教版）"}
for _b, _n in HN_NAME.items():
    BOOK_NAME.setdefault(_b, _n)
del _b, _n
BOOKS = [b for b in BOOK_NAME if "-hn" not in b]

# 能动手的器材：key 与 unit_<key>.json 对应，名字与页面上的页签名一致。
# 门户和册卡片都用这一份，新增器材只改这里。
INSTRUMENTS = [
    ("rot", "旋转"), ("spin", "转一转"), ("net", "摆一摆"),
    ("circ", "拼一拼"), ("cyl", "卷一卷"), ("cut", "切拼"),
    ("cone", "倒三次"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def math_instruments() -> list[dict]:
    """扫 data/knowledge/math-*/unit_<key>.json，得到「哪一册的哪个单元有哪件器材」。

    数学书架页的「能动手的地方」直接用它生成链接，不手写清单——加一件器材、改一个页码，页面自己跟上。
    """
    out = []
    for book_dir in sorted(KNOW.glob("math-*")):
        book = book_dir.name
        idx_p = DERIVED / book / "knowledge_index.json"
        if not idx_p.exists():
            continue
        by_uid = {u["unit_id"]: u for u in read_json(idx_p)["units_detail"]}
        for key, name in INSTRUMENTS:
            conf_p = book_dir / f"unit_{key}.json"
            if not conf_p.exists():
                continue
            for uid, conf in read_json(conf_p).items():
                if uid.startswith("_") or uid not in by_uid:
                    continue
                out.append({
                    "book": book, "unit": uid, "key": key, "name": name,
                    "unit_name": by_uid[uid]["name"],
                    "page": conf.get("page"),
                    "note": conf.get("note", ""),
                })
    return out


def apply_net(book: str, index: dict) -> int:
    """把手写的 unit_net.json 挂到对应单元上（只有挂了 net 的单元才出现「摆一摆」页签）。

    顺带挂上整册共用的 net_atlas.json（正方体 11 种展开图形状，见 scripts/gen_net_atlas.py）：
    它不属于某个单元，所以放在 index 顶层，页面上接在「摆一摆」下面。
    """
    n = _apply_instrument(book, index, "unit_net.json", "net")
    atlas = KNOW / book / "net_atlas.json"
    if n and atlas.exists():
        data = read_json(atlas)
        data.pop("_说明", None)
        index["net_atlas"] = data
    return n


def apply_spin(book: str, index: dict) -> int:
    """把手写的 unit_spin.json 挂到对应单元上（只有挂了 spin 的单元才出现「转一转」页签）。"""
    return _apply_instrument(book, index, "unit_spin.json", "spin")


def apply_rot(book: str, index: dict) -> int:
    """把手写的 unit_rot.json 挂到对应单元上（只有挂了 rot 的单元才出现「旋转」页签）。"""
    return _apply_instrument(book, index, "unit_rot.json", "rot")


def apply_circ(book: str, index: dict) -> int:
    """把手写的 unit_circ.json 挂到对应单元上（只有挂了 circ 的单元才出现「拼一拼」页签）。"""
    return _apply_instrument(book, index, "unit_circ.json", "circ")


def apply_cyl(book: str, index: dict) -> int:
    """把手写的 unit_cyl.json 挂到对应单元上（只有挂了 cyl 的单元才出现「卷一卷」页签）。"""
    return _apply_instrument(book, index, "unit_cyl.json", "cyl")


def apply_cut(book: str, index: dict) -> int:
    """把手写的 unit_cut.json 挂到对应单元上（只有挂了 cut 的单元才出现「切拼」页签）。"""
    return _apply_instrument(book, index, "unit_cut.json", "cut")


def apply_cone(book: str, index: dict) -> int:
    """把手写的 unit_cone.json 挂到对应单元上（只有挂了 cone 的单元才出现「倒三次」页签）。"""
    return _apply_instrument(book, index, "unit_cone.json", "cone")


def _apply_instrument(book: str, index: dict, filename: str, key: str) -> int:
    path = KNOW / book / filename
    if not path.exists():
        return 0
    data = read_json(path)
    by_uid = {u["unit_id"]: u for u in index["units_detail"]}
    n = 0
    for uid, conf in data.items():
        if uid.startswith("_") or uid not in by_uid:
            continue
        by_uid[uid][key] = conf
        n += 1
    return n


def apply_extras(book: str, index: dict) -> int:
    """知识扩展（选修 · 非课本内容）：把 data/knowledge/<book>/extra_cards.json 挂到单元上（D-291）。

    和语文本册的 extra_cards.json 是同一份契约（units 键下 unit_id → 卡数组；
    老文件写成 lessons 也认）。数学没有课时页，所以卡挂单元、在单元页签里看，不按课时拆。
    没写这一册就是 0 张：页面不出页签、左栏不挂签。
    """
    path = KNOW / book / "extra_cards.json"
    if not path.exists():
        index["stats"]["extras"] = 0
        return 0
    doc = read_json(path)
    by_unit = doc.get("units") or doc.get("lessons") or {}
    n = 0
    for u in index["units_detail"]:
        cards = by_unit.get(u["unit_id"]) or []
        if cards:
            u["extras"] = cards
            n += len(cards)
    index["stats"]["extras"] = n
    return n


def apply_addl(book: str, index: dict) -> int:
    """内容拓展（选修 · 非课本内容）：把 data/knowledge/<book>/addl_lessons.json 注进页面。

    数学页面是「一单元一页」，没有课时页可以挂讲，所以不能照抄语文「挂宿主课 + 页签」那套。
    这里只往 index 里塞一份 `addl`：册级一页（?u=addl-index）按板块摊开全部讲，
    单元页只按 `addl.by_unit` 出一行入口链接——讲的内容只存一份，不复制到每个单元。
    讲里写的 unit 必须真存在，写错了直接报错，免得页面上出现点了没反应的「挂在哪」。
    """
    path = KNOW / book / "addl_lessons.json"
    if not path.exists():
        return 0
    data = read_json(path)
    topics = sorted(data.get("topics") or [], key=lambda t: t.get("no") or 0)
    by_uid = {u["unit_id"]: u for u in index["units_detail"]}
    for t in topics:
        uid = t.get("unit")
        if uid and uid not in by_uid:
            raise SystemExit(f"{book}: 讲 {t.get('id')} 挂的单元 {uid} 不存在")
        t["unit_name"] = by_uid[uid]["name"] if uid else ""
    by_unit: dict[str, list] = {}
    for t in topics:
        if t.get("unit"):
            by_unit.setdefault(t["unit"], []).append({"id": t["id"], "no": t["no"], "title": t["title"], "star": t.get("star")})
    index["addl"] = {
        "count": len(topics),
        "source": data.get("source") or {},
        "bands": data.get("bands") or [],
        "topics": topics,
        "by_unit": by_unit,
        "note": data.get("_说明") or "",
    }
    # 二期 B：节页 kind=addl 卡片的 topic↔section 映射闸门。
    # 映射权威在 data/sections/<book>.json 的 addl 块位置（块所在节即挂载节）；
    # 这里反向校验 topic 存在、src hash 一致、节在 section_links 中且与 topic.unit 不冲突。
    sec_p = ROOT / "data" / "sections" / f"{book}.json"
    if sec_p.exists():
        sec_doc = json.loads(sec_p.read_text(encoding="utf-8"))
        s2u: dict = {}
        link_p = DERIVED / book / "section_links.json"
        if link_p.exists():
            s2u = (json.loads(link_p.read_text(encoding="utf-8")) or {}).get("section_to_unit") or {}
        topic_by_id = {t["id"]: t for t in topics}
        for sec in sec_doc.get("sections") or []:
            for blk in sec.get("blocks") or []:
                if blk.get("kind") != "addl":
                    continue
                no = sec.get("no")
                tid = blk.get("topic") or ""
                if tid not in topic_by_id:
                    raise SystemExit(f"{book}: 节 {no} 的 addl 块 topic {tid!r} 不在 addl_lessons.json")
                src = blk.get("src") or ""
                if not src.startswith("addl-print.html#") or src.split("#", 1)[1] != tid:
                    raise SystemExit(f"{book}: 节 {no} addl 块 src {src!r} 必须是 addl-print.html#{tid}")
                if s2u:
                    uid = s2u.get(no)
                    if not uid:
                        raise SystemExit(f"{book}: addl 块所在节 {no} 不在 section_links.section_to_unit")
                    want_unit = topic_by_id[tid].get("unit")
                    if want_unit and want_unit != uid:
                        raise SystemExit(
                            f"{book}: 讲 {tid} 数据 unit={want_unit}，但挂载节 {no} 属于 {uid}，映射不一致")
    return len(topics)


def apply_sections(book: str, index: dict) -> int:
    """教材正文（新课）：把 data/derived/math/<book>/section_links.json 挂到单元上。

    桥由 scripts/gen_section_links.py 从「knowledge_index（语义层）+ data/sections（正文层）」
    派生，两边不改结构、只靠这张桥相连。没有桥的册（节页还没做）就不出这一块，页面照旧。
    """
    path = DERIVED / book / "section_links.json"
    index.setdefault("sections", {})
    if not path.exists():
        return 0
    link = read_json(path)
    n = 0
    for uid, u in (link.get("units") or {}).items():
        secs = u.get("sections") or []
        if not secs:
            continue
        # 桥里的 rel 是按老册页位置写的带前缀路径；节页、单元页、总览桥都在
        # output/web/prim/math/<book>/ 同目录，这里只取文件名，避免相对路径解析成双 prim 死链。
        index["sections"][uid] = [
            {"no": s["no"], "title": s["title"], "rel": Path(s["rel"]).name, "pages": s.get("pages")}
            for s in secs
        ]
        n += len(secs)
    return n


UNIT_SKIN = """<style>
/* 册级导航页搬进节页体系（output/web/prim/math/<book>/）后的皮肤。
   唯一视觉基准：math-g3a-5-2.html（section_page.css + section_toc.css + prim_section.css）。
   本块在 math.html 内联样式、extra_cards.css、unit_graph.css 之后注入，同特异性后置生效。
   原则：壳层 / 排印 / 令牌 / UI 控件字体与节页一致；面板内独有 widget（来龙去脉、知识图谱、
   测验、拓展）保留结构与语义色，只收敛圆角、边框、阴影、主色与字体分工，不改交互。 */
:root{
  --paper:#f6f6f8; --paper-2:#fbfbfc; --card:#fff; --ink:#1b1b1f;
  --muted:#6a6a72; --sub:#6a6a72; --mute:#9a9aa2; --blue:#0b63b6;
  --line:#e3e3e8; --line-soft:#f0f0f3;
  --radius:3px; --radius-sm:8px;
  --shadow:0 1px 2px rgba(27,27,31,.06);
}
/* tokens.css 的 .subj-math 品牌蓝偏深（#1e63b0），用 body.subj-math 提特异性统一到节页 #0b63b6 */
body.subj-math{
  --brand:#0b63b6; --brand-soft:#eaf4fb; --brand-line:#bfe0f4; --brand-deep:#0a4f92;
}
html,body{background-image:none}
/* 排印对齐 prim_section.css：小学节页正文宋体 17.5px / 2.05；UI 控件另用雅黑（见下） */
body{
  font-family:"Songti SC","Source Han Serif SC",SimSun,serif;
  font-size:17.5px; line-height:2.05; color:#1b1b1f; background-color:#f6f6f8;
}
/* 页头单行对齐课时页 .topbar：baseline、不换行、同 padding；去掉老模板的 wrap 与居中 */
.book-head .in{max-width:1240px;margin:0 auto;padding:12px 28px;display:flex;
  align-items:baseline;flex-wrap:nowrap;gap:14px}
.book-head .right{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.book-head .bh-side{flex:0 0 auto}
.wb-badge{padding:3px 12px;font-size:12.5px}
main{max-width:1240px;margin:0 auto;padding:0 28px 90px}
/* 标题层级对齐 h1.sec / .sec-meta：雅黑 27/600 蓝、行高 1.4；副信息 12.5 #a0a0a8。
   .sub 只取 #panel 直接子级（h2 下那一行），避免误伤答题完成态 .aq-done .sub。 */
#panel h2{font-family:"Microsoft YaHei",sans-serif;color:var(--blue);font-size:27px;
  font-weight:600;line-height:1.4;margin:0 0 6px}
#panel h3{font-family:"Microsoft YaHei",sans-serif;font-size:16px;font-weight:600;
  line-height:1.45;color:#1b1b1f;letter-spacing:.01em}
#panel h4{font-family:"Microsoft YaHei",sans-serif}
#panel > .sub{font-family:"Microsoft YaHei",sans-serif;color:#a0a0a8;font-size:12.5px;line-height:2.05}
.panel{background:var(--card);border:1px solid var(--line);border-radius:3px;
  padding:44px 58px 56px;margin:34px 0 0;max-width:900px}
footer{max-width:1240px;margin:0 auto;padding:0 28px 46px;
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif}

/* —— 面板内 UI 控件统一雅黑 + 紧凑行高（节页分工：标题/标签/按钮/编号/元信息用雅黑，
   题干、描述、说明等正文保持宋体继承）—— */
#panel button,#panel summary,#panel .tab,#panel .tabs,
#panel .chain-t,#panel .chain-k,#panel .chain-n,#panel .chain-dom,#panel .chain-dom-h b,
#panel .chain-i,#panel .chain-b,#panel .chain-more,#panel .chain-dom-det>summary,
#panel .ug-h b,#panel .ug-go,#panel .ug-k,#panel .ug-u,#panel .ug-w,#panel .ug-b,#panel .ug-n,
#panel .bub,#panel .no-sec,#panel .src-line,
#panel .addl-band b,#panel .addl-band span,#panel .addl-sec .sechead b,#panel .addl-sec .sechead em,
#panel .addl-sec .idx,#panel .addl-sec h4,#panel .addl-chain,#panel .addl-print-lnk,
#panel .unit-sec .us-h,#panel .unit-sec li .no,#panel .unit-sec li .pg,
#panel .unit-addl,#panel .unit-addl a,
#panel .ex .h,#panel .ex .tag,#panel .ex h4,#panel .star-chip,
#panel .lex-h,#panel .chip,#panel .ins-h,#panel .ins-go,#panel .ex-go,#panel .sec-go,
#panel .chip-go,#panel .ansbtn,#panel .aq-next,#panel .aq-bar,#panel .aq-opt,
#panel .quiz .bar,#panel .quiz .opt,#panel .aq-done .sub,#panel .net-btn,#panel .uhead{
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;line-height:1.6;
}

/* —— 内盒容器收敛到节页语言：细边、8px 微圆、白/极浅底、去重阴影（主白卡仍是 3px）—— */
#panel .chain,#panel .ug,#panel .addl-sec,#panel .unit-sec,#panel .lex,#panel .ex,
#panel .addl-drill,#panel .unit-addl,#panel .ins-bar,#panel .addl-banner,
#panel .net-card,#panel .net-board{border-radius:8px;box-shadow:none}
#panel .chain,#panel .ug{background:#fafbfc}
#panel .ex,#panel .lex,#panel .unit-sec,#panel .addl-drill{background:#fff}
#panel .addl-sec .why,#panel .addl-ans,#panel .aq-why{background:#f7f8fa}
#panel .bub{border-radius:8px}
#panel .bub.root{background:#0b63b6;background-image:none;border-color:#0b63b6;
  box-shadow:0 1px 2px rgba(27,27,31,.14)}
#panel .quiz .opt,#panel .aq-opt{border-radius:8px}

/* —— 内容拓展（addl）与节页金色 addl 卡同一套金：单元行入口、总表序号、横幅 —— */
#panel .unit-addl{border:1px dashed #e3c489;background:#fdf8ee}
#panel .unit-addl a{color:#8a5a12}
#panel .unit-addl a:hover{color:#a9741a}
#panel .addl-sec .idx{background:#c98a2b}
#panel .addl-banner{border-color:#e3c489;border-left-color:#c98a2b;background:#fdf8ee}
#panel .addl-banner b{color:#8a5a12}
/* addl 总表 20 讲锚点导航纳入金色 addl 体系（href 精确限定，不影响其他 .chip 的语义绿/蓝）。
   边框是 JS 内联样式，需 !important 才能压过。 */
#panel a.chip[href^="#addl-"]{background:#fdf8ee;color:#8a5a12;border-color:#e3c489 !important}
#panel a.chip[href^="#addl-"]:hover{background:#f6e8cb}

/* 窄屏对齐节页 section_page.css 的 1080px 兜底：左栏转横向换行胶囊、白卡收内边距。
   金色 .toc-addl 入口卡排除在普通胶囊化之外，保持整行金卡。 */
@media (max-width:1080px){
  .layout{grid-template-columns:1fr;gap:0}
  .layout .toc{position:static;padding:22px 0 0;display:flex;flex-wrap:wrap;gap:6px}
  .layout .toc .ch{width:100%}
  .layout .toc a:not(.toc-addl){border-left:none;border:1px solid var(--line);
    padding:5px 10px;font-size:13px}
  .layout .toc .toc-addl{width:100%}
  .panel{padding:30px 24px 40px;margin-top:18px;overflow-x:hidden}
}
</style>"""

# 一单元一页专用：左栏换节页那一套（宽度与 .wrap 对齐 212 + 44，sticky 让开页头）
UNIT_TOC_SKIN = """<style>
/* 左栏栅格与节页 .wrap 一致：212px 目录 + 1fr，gap 44。
   sticky top 与节页 .toc 同为 64px（56px 顶栏 + 8px 间隙），避免滚动时钻到吸顶页头下；
   padding-top:34px 让左栏首行与右栏白卡 margin-top:34px 顶边齐平。 */
.layout{grid-template-columns:212px minmax(0,1fr);gap:44px}
.layout .toc{position:sticky;top:64px;padding-top:34px}
</style>"""


def unit_names(book: str) -> dict:
    """{uid: 节页左栏那一行的组名}（如 math-g3a-u5 → 第五单元 多位数乘一位数）。

    老索引里的 no_cn 是教材印刷号（「四、」），节页左栏用的是顺序号（「第五单元」），
    同屏会撞出两个编号。单元页把正文标题对齐成左栏那一句，一处口径。
    """
    p = ROOT / "data" / "sections" / f"{book}.json"
    link_p = DERIVED / book / "section_links.json"
    if not (p.exists() and link_p.exists()):
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    s2u = json.loads(link_p.read_text(encoding="utf-8")).get("section_to_unit") or {}
    out = {}
    for g in data.get("toc") or []:
        for it in g["items"]:
            uid = s2u.get(it.get("no"))
            if uid and uid not in out:
                out[uid] = g["ch"]
                break
    return out


def section_labels(book: str) -> dict:
    """顶栏面包屑两段标签：品牌（home_label）、版别·年级（book_label）。

    节页注册表 data/sections/<book>.json 里现成的就取它；没有（初中册、借册）
    退回学科名 + 册名，保证顶栏不出现裸占位符。
    """
    p = ROOT / "data" / "sections" / f"{book}.json"
    if p.exists():
        d = json.loads(p.read_text(encoding="utf-8"))
        return {"home": d.get("home_label") or "数学", "book": d.get("book_label") or BOOK_NAME[book]}
    return {"home": "数学", "book": BOOK_NAME.get(book, book)}


def sections_toc(book: str, cur_uid: str) -> str:
    """节页左栏那一份（.toc）：组头 + 各节，当前单元组头加深。

    数据取 data/sections/<book>.json 的 toc，链接就是节页文件名，
    所以单元页左栏与节页左栏是同一份目录、同一个点击结果（点节 → 打开那一节的页）。
    """
    p = ROOT / "data" / "sections" / f"{book}.json"
    link_p = DERIVED / book / "section_links.json"
    if not (p.exists() and link_p.exists()):
        return ""
    data = json.loads(p.read_text(encoding="utf-8"))
    s2u = json.loads(link_p.read_text(encoding="utf-8")).get("section_to_unit") or {}
    # 互动课件入口：注册表 sections[].blocks 里 kind=interactive 的节，
    # 在册页/单元页左栏该节条目旁加一个直达课件的小标记（节页左栏不走这里）。
    widgets = {}
    for sec in data.get("sections") or []:
        for b in sec.get("blocks") or []:
            if b.get("kind") == "interactive" and b.get("src"):
                # 同节可有多个入口（如同一课件的不同场景），目录胶囊取第一个作为主入口
                widgets.setdefault(sec.get("no"), b)
    out = []
    for g in data.get("toc") or []:
        em = f'<em>\u3000{_esc(g["em"])}</em>' if g.get("em") else ""
        cur = any(s2u.get(it.get("no")) == cur_uid for it in g["items"])
        head_cls = "ch cur" if cur else "ch"
        uid = next((s2u.get(it.get("no")) for it in g["items"] if s2u.get(it.get("no"))), "")
        # 组名即单元页入口：点单元名跳到独立单元页 <uid>.html；箭头仍负责展开/收起课时列表
        label = _esc(g["ch"])
        label_html = (f'<a href="{_esc(uid)}.html">{label}</a>' if uid
                      else f'<span class="ch-label">{label}</span>')
        head = (f'<summary class="{head_cls}"><span class="ch-mark" aria-hidden="true"></span>'
                f'{label_html}{em}</summary>')
        links = []
        for it in g["items"]:
            label = f'<span class="n">{_esc(it["no"])}</span>{_esc(it["title"])}'
            href = _esc(it.get("href") or "#")
            w = widgets.get(it.get("no"))
            if w:
                links.append(
                    '<span class="toc-row">'
                    f'<a href="{href}">{label}</a>'
                    f'<a class="toc-widget" href="{_esc(w["src"])}" target="_blank" rel="noopener" '
                    f'title="打开互动课件：{_esc(it["title"])}">互动</a></span>')
            else:
                links.append(f'<a href="{href}">{label}</a>')
        out.append(f'<details class="grp{" open" if cur else ""}"{" open" if cur else ""}>'
                   f'{head}<div class="ubody">{"".join(links)}</div></details>')
    # 二期 B：有 addl_lessons.json 的册，在静态左栏顶部放「内容拓展总表」入口。
    # 单元页/总览页与 <book>-unit.html 同目录，用裸文件名 + 深链（?u=addl-index）。
    addl_entry = ""
    addl_p = KNOW / book / "addl_lessons.json"
    if addl_p.exists():
        try:
            n_addl = len((json.loads(addl_p.read_text(encoding="utf-8")) or {}).get("topics") or [])
        except (OSError, ValueError):
            n_addl = 0
        if n_addl:
            addl_entry = (
                f'<a class="toc-addl" href="{book}-unit.html?u=addl-index" '
                f'title="内容拓展总表（{n_addl} 讲：随堂笔记 · 练习 · 答案）">'
                '<span class="ta-ico" aria-hidden="true">'
                '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
                'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>'
                '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg></span>'
                f'<span class="ta-txt"><b>内容拓展 · {n_addl} 讲</b>'
                '<em>随堂笔记 · 练习 · 答案</em></span>'
                '<span class="ta-arrow" aria-hidden="true">↗</span></a>'
            )
    return '<nav class="toc" id="units">' + addl_entry + "".join(out) + "</nav>"


PRIM = ROOT / "output" / "web" / "prim"
# 节页体系按「学科 / 册」分目录：output/web/prim/math/<book>/，节页、单元页、册桥同册聚拢
PRIM_SUB = PRIM / "math"
# 初中册与小学同级分家：output/web/jr/math/<book>/（相对深度与 prim/math/<book>/ 一样，
# 单元页里 ../../ 与 ../../../ 的改写不用分叉）。七上–九下都走这里。
JR_SUB = ROOT / "output" / "web" / "jr" / "math"


def is_junior(book: str) -> bool:
    return book.startswith(("math-g7", "math-g8", "math-g9"))


def book_dir(book: str) -> Path:
    return (JR_SUB if is_junior(book) else PRIM_SUB) / book


def prim_book(book: str) -> Path:
    return book_dir(book)


def is_merged(book: str) -> bool:
    """这一册是否已经并进节页体系：桥文件在，说明节页已做、两套内容已对上。

    融合的册以 <book>-unit.html 为唯一入口，math/<book>/index.html 退役；
    没融合的册照旧（桥由 scripts/gen_section_links.py 派生，不手写）。
    """
    return (DERIVED / book / "section_links.json").exists()


def unit_uids(book: str) -> list[str]:
    """桥文件里这一册的单元 id（顺序即页面顺序）；没融合的册返回空。"""
    p = DERIVED / book / "section_links.json"
    if not p.exists():
        return []
    return list((json.loads(p.read_text(encoding="utf-8")).get("units") or {}).keys())


def merged_map() -> dict:
    """已经并进节页体系、且有单页单元配置的册：{book_id: true}。
    单元页里画「这条线」时用它决定点进单页还是回老册页。"""
    return {b: True for b in BOOKS if is_merged(b) and unit_uids(b)
            and (prim_book(b) / f"{b}-unit.html").exists()}


def unit_html(book: str, html: str, with_toc: bool = False) -> str:
    """把册级导航页改造成 prim/ 下的版本：自引用换成本地文件 + 补皮肤与两个注入。

    with_toc=True 时额外带上节页左栏那份 CSS 与宽度覆盖——只给「一单元一页」用；
    整册总览页仍是老式左栏（带折叠与页码），不要按 212px 压窄。
    """
    name = f"{book}-unit.html"
    # 新位置在 output/web/<stage>/math/<book>/（stage=prim|jr，均为 web 下三级目录）：
    # 册架、全站首页的相对前缀按新深度重算；内容拓展打印页 addl-print.html 已与单元页同目录
    # （build_addl_print.py 按学段落盘），模板里的裸文件名直接可用，不再回退旧 output/web/math/。
    h = (html.replace("index.html?", name + "?")
              .replace('href="index.html"', f'href="{name}"')
              # 原页在 output/web/math/<book>/ 下，页头「← 数学 12 册」指向 ../index.html（册架）；
              # 新位置 web/<stage>/math/<book>/ 上三级才到 output/web/，册架是 ../../../math/index.html
              .replace('href="../index.html"', 'href="../../../math/index.html"')
              # 「全站首页」原是 ../../index.html（math/<book>/ → output/web/），新位置深一级，改 ../../../index.html
              .replace('href="../../index.html"', 'href="../../../index.html"'))
    inject = ("<script>window.__UNIT_BASE=\"../../../math/\";window.__MERGED="
              + json.dumps(merged_map(), ensure_ascii=False) + ";</script>")
    skin = ""
    if with_toc:
        toc_css = (TPL / "section_toc.css").read_text(encoding="utf-8")
        skin = "<style>" + toc_css + "</style>" + UNIT_TOC_SKIN
    return h.replace("</head>", skin + UNIT_SKIN + inject + "</head>")


def apply_unit_names(book: str, h: str) -> str:
    """正文标题对齐左栏：老索引的「四、」/裸章名换成节页左栏那一句（「第五单元 …」/「第二十五章 …」）。

    单元页与册桥都要过一遍，否则同一册里点左侧组头（单元页）和点进册子（桥页）看到两个标题。
    """
    names = unit_names(book)
    if not names:
        return h
    fix = ("(function(){var N=" + json.dumps(names, ensure_ascii=False) + ";"
           "Object.keys(N).forEach(function(k){"
           "[DATA.units, DATA.units_detail].forEach(function(L){"
           "(L||[]).forEach(function(u){ if(u.unit_id===k){ u.name=N[k]; u.no_cn=''; u.kind=''; } });"
           "});});})();")
    return h.replace("renderStats();", fix + "renderStats();", 1)


def build_unit_page(book: str, html: str) -> Path:
    """整册总览桥 `<book>-unit.html`：册架/全站首页进来的书级入口。

    与一单元一页同一份皮肤与左栏：左栏换成节页体系那份静态折叠目录（未到单元全折叠、
    组头纯文字不可点、课时直达节页），老版 SideNav 的页内自由切换一并关掉。面板仍按
    默认单元（或 ?u= 深链）渲染；不做访问态持久化。
    """
    base = unit_html(book, html, with_toc=True)
    anchor = "var pick = want.get('u');"
    nav_old = '<nav class="units" id="units"></nav>'
    if anchor in base and nav_old in base:
        toc = sections_toc(book, "")
        if toc:
            base = base.replace(nav_old, toc)
            # 左栏已静态给出：老 SideNav 换成空壳（render 不画第二套目录），保留 renderNav
            # 只取默认单元 id 供面板首屏渲染；?u= 深链仍由脚本原有逻辑落到对应单元。
            base = base.replace(
                "var first = renderNav();",
                'window.SideNav = {setCurrent:function(){},render:function(){}}; var first = renderNav();')
    p = prim_book(book) / f"{book}-unit.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    out = apply_unit_names(book, base.replace("@@CUR@@", "本册导航"))
    p.write_text(out, encoding="utf-8")
    return p


def build_unit_pages(book: str, html: str) -> list[Path]:
    """一单元一页：<stage>/math/<book>/<uid>.html（小学 prim、初中 jr，如 math-g3a-u1.html）。

    和节页同级同目录、和册总览同一套样式，区别只在于**打开就停在那个单元**（不靠 ?u= 参数，
    双击文件、复制地址都停得住）。节页顶栏与左栏组头就指向这里，老册页因此可以整页淘汰。
    """
    base = unit_html(book, html, with_toc=True)
    anchor = "var pick = want.get('u');"
    nav_old = '<nav class="units" id="units"></nav>'
    if anchor not in base or nav_old not in base:
        return []
    out = []
    for uid in unit_uids(book):
        h = base.replace(anchor, f'var pick = "{uid}";')
        # 左栏由节页体系静态给（.toc，与节页同一份目录）；老页的 SideNav 目录不再渲染，
        # 否则会往同一个 #units 里画第二套（带折叠箭头、页码的老样子）
        toc = sections_toc(book, uid)
        if toc:
            h = h.replace(nav_old, toc)
            # 左栏已由节页体系静态给出：把老页的 SideNav 换成空壳——不能置 null，
            # 初始化脚本里 else 分支会无条件调 SideNav.setCurrent(pick)，null 会抛错把整页打断
            h = h.replace("var first = renderNav();",
                          'window.SideNav = {setCurrent:function(){},render:function(){}}; '
                          f'var first = "{uid}";')
            # 正文标题对齐左栏：老索引的「四、」换成节页那句「第五单元 …」，同屏不留两个编号
            h = h.replace("@@CUR@@", unit_names(book).get(uid) or "本册导航")
            h = apply_unit_names(book, h)
        p = prim_book(book) / f"{uid}.html"
        p.write_text(h, encoding="utf-8")
        out.append(p)
    return out


def build_book(book: str) -> dict | None:
    idx_path = DERIVED / book / "knowledge_index.json"
    if not idx_path.exists():
        return None
    index = read_json(idx_path)
    drills_path = DERIVED / book / "drills.json"
    if drills_path.exists():
        index["drills"] = read_json(drills_path)["units"]
    else:
        index["drills"] = {}

    # 分数 / 百分数单元：教材把分数印成竖排分数线，抽不出算式，改按题型生成（gen=True）
    gen_path = DERIVED / book / "drills_gen.json"
    if gen_path.exists():
        for uid, gu in read_json(gen_path)["units"].items():
            slot = index["drills"].get(uid)
            if slot is None:
                slot = index["drills"][uid] = {"name": gu["name"], "items": []}
            slot["items"] = gu["items"] + slot["items"]
            slot["gen"] = len(gu["items"])
            slot["note"] = "本单元的算式在书上是竖排分数线，抽不成文字；带「生成」标记的题按本单元教过的题型出，答案由程序算出。"
    index["stats"]["drills"] = sum(len(v["items"]) for v in index["drills"].values())
    # 内容拓展（D-279）：只有写了 addl_lessons.json 的册才有这一页，其余册页面照旧
    index["stats"]["addl"] = apply_addl(book, index)
    # 知识扩展（D-291）：只有写了 extra_cards.json 的册才有单元页签，其余册照旧
    index["stats"]["extras"] = apply_extras(book, index)
    # 教材正文（新课）：只有做了节页、且生成了桥文件的册才出这一块
    index["stats"]["sections"] = apply_sections(book, index)
    # 小学单元页右栏不再重复「教材正文」节入口卡（左栏目录已直达各课时）；初中保留这张卡
    index["sec_card"] = is_junior(book)

    # 器材：只有挂了数据的册才内联对应器材（boxNet 11 KB / spinner 4 KB），其余册这几处留空
    has_net = apply_net(book, index) > 0
    # 器材 + 视图代码一起才完整：视图依赖 boxNet()，所以两段拼在一个 script 里
    js_net = ((VENDOR / "boxnet.js").read_text(encoding="utf-8") + "\n"
              + (TPL / "net_view.js").read_text(encoding="utf-8")) if has_net else ""
    css_net = ((VENDOR / "boxnet.css").read_text(encoding="utf-8") + "\n"
               + (TPL / "net_view.css").read_text(encoding="utf-8")) if has_net else ""
    has_spin = apply_spin(book, index) > 0
    # 器材 + 视图代码一起才完整：视图依赖 spinner()，所以两段拼在一个 script 里
    js_spin = ((VENDOR / "spinner.js").read_text(encoding="utf-8") + "\n"
               + (TPL / "spin_view.js").read_text(encoding="utf-8")) if has_spin else ""
    css_spin = ((VENDOR / "spinner.css").read_text(encoding="utf-8") + "\n"
                + (TPL / "spin_view.css").read_text(encoding="utf-8")) if has_spin else ""
    has_rot = apply_rot(book, index) > 0
    js_rot = (TPL / "rot_view.js").read_text(encoding="utf-8") if has_rot else ""
    css_rot = (TPL / "rot_view.css").read_text(encoding="utf-8") if has_rot else ""
    has_circ = apply_circ(book, index) > 0
    js_circ = (TPL / "circ_view.js").read_text(encoding="utf-8") if has_circ else ""
    css_circ = (TPL / "circ_view.css").read_text(encoding="utf-8") if has_circ else ""
    has_cyl = apply_cyl(book, index) > 0
    js_cyl = (TPL / "cyl_view.js").read_text(encoding="utf-8") if has_cyl else ""
    css_cyl = (TPL / "cyl_view.css").read_text(encoding="utf-8") if has_cyl else ""
    has_cut = apply_cut(book, index) > 0
    js_cut = (TPL / "cut_view.js").read_text(encoding="utf-8") if has_cut else ""
    css_cut = (TPL / "cut_view.css").read_text(encoding="utf-8") if has_cut else ""
    has_cone = apply_cone(book, index) > 0
    js_cone = (TPL / "cone_view.js").read_text(encoding="utf-8") if has_cone else ""
    css_cone = (TPL / "cone_view.css").read_text(encoding="utf-8") if has_cone else ""

    tpl = (TPL / "math.html").read_text(encoding="utf-8")
    chain_book = CHAINS_DATA.get(book, {})
    data_json = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")
    chains_json = json.dumps(chain_book, ensure_ascii=False).replace("</", "<\\/")
    # 只带本册用得到的域：一册里没有几何单元，就不必把这 31 条装进页面
    _doms = sorted({r.get("domain") for r in chain_book.values() if r.get("domain")})
    domains_json = json.dumps({d: DOMAINS_DATA[d] for d in _doms if d in DOMAINS_DATA},
                              ensure_ascii=False).replace("</", "<\\/")
    common = (TPL / "wrongbook.js").read_text(encoding="utf-8")
    # 只注入本册这些单元的图谱块（一册十几个单元，几百字节一个）
    _uids = [u["unit_id"] for u in index.get("units_detail") or []]
    graph_json = json.dumps({u: _GRAPH_ALL[u] for u in _uids if u in _GRAPH_ALL},
                            ensure_ascii=False).replace("</", "<\\/")
    _lbl = section_labels(book)
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{UG_CSS}}", (TPL / "unit_graph.css").read_text(encoding="utf-8"))
            .replace("{{UG_JS}}", (TPL / "unit_graph.js").read_text(encoding="utf-8"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"数学 <em>{BOOK_NAME[book]}</em>")
            # 浏览器标签栏只认纯文本，带 <em> 会把标签名露成一行源码
            .replace("{{BOOK_TITLE_TEXT}}", f"数学 {BOOK_NAME[book]}")
            .replace("{{HOME_LABEL}}", _lbl["home"])
            .replace("{{BOOK_LABEL}}", _lbl["book"])
            .replace("{{HOME_HREF}}", "../index.html")
            .replace("{{CURRENT_LABEL}}", "@@CUR@@")
            .replace("{{RIGHT_LABEL}}", "单元导航：先看「要学什么」，再看教材拆成哪几个课时、哪几道例题。")
            .replace("{{JS_COMMON}}", common)
            .replace("{{JS_NET}}", js_net)
            .replace("{{CSS_NET}}", css_net)
            .replace("{{JS_SPIN}}", js_spin)
            .replace("{{CSS_SPIN}}", css_spin)
            .replace("{{JS_ROT}}", js_rot)
            .replace("{{CSS_ROT}}", css_rot)
            .replace("{{JS_CIRC}}", js_circ)
            .replace("{{CSS_CIRC}}", css_circ)
            .replace("{{JS_CYL}}", js_cyl)
            .replace("{{CSS_CYL}}", css_cyl)
            .replace("{{JS_CUT}}", js_cut)
            .replace("{{CSS_CUT}}", css_cut)
            .replace("{{JS_CONE}}", js_cone)
            .replace("{{CSS_CONE}}", css_cone)
            .replace("{{DATA_JSON}}", data_json)
            .replace("{{CHAINS_JSON}}", chains_json)
            .replace("{{DOMAINS_JSON}}", domains_json)
            .replace("{{GRAPH_JSON}}", graph_json))
    out_dir = OUT / book
    out_dir.mkdir(parents=True, exist_ok=True)
    # 同步出一份进节页体系：节页的「本单元」条指向这一份，删掉 math/<book>/index.html 也不断链
    build_unit_page(book, html)
    # 一单元一页：节页顶栏/左栏组头直接指向它，点「第X单元 …」= 打开那一页
    build_unit_pages(book, html)
    # 已经并进节页体系的册（桥文件在 + 单元页在）不再写 math/<book>/index.html：
    # 内容全在同目录的 <book>-unit.html 里，重建也不会把删掉的老页复活。
    if not (is_merged(book) and (prim_book(book) / f"{book}-unit.html").exists()):
        (out_dir / "index.html").write_text(html, encoding="utf-8")

    has = {"net": has_net, "spin": has_spin, "rot": has_rot, "circ": has_circ,
           "cyl": has_cyl, "cut": has_cut, "cone": has_cone}
    tools = [name for key, name in INSTRUMENTS if has[key]]
    index["stats"]["instruments"] = len(tools)
    index["stats"]["tools"] = tools
    return index["stats"]


SEGJS = r"""<script>
/* ?seg=prim|jhs|all：只换「看哪一段」，不生成三份 HTML。
   首页「小学数学 12 册」进 ?seg=prim、「初中数学 6 册」进 ?seg=jhs，
   直接打 math/ 的老书签没有参数，就是全部 18 册，跟以前一样。 */
(function () {
  var q = (new URLSearchParams(location.search).get("seg") || "all").toLowerCase();
  if (q !== "prim" && q !== "jhs") q = "all";
  var T = {
    prim: ["数学", "12 册", "现在是小学一至六年级这 12 册；初中六册另有一张卡，切换看上面。", "数学 12 册 · 单元导航"],
    jhs:  ["初中数学", "6 册", "现在是初中七至九年级这 6 册（人教七上–九下）；小学 12 册切换看上面。", "初中数学 6 册 · 单元导航"],
    all:  ["数学", "18 册", "小学 12 册 + 初中 6 册（人教七上–九下），中间隔开排，别把「六下」和「七上」读成一条线。", "数学 18 册 · 单元导航"]
  }[q];
  Array.prototype.forEach.call(document.querySelectorAll("[data-seg]"), function (el) {
    if (q !== "all" && el.getAttribute("data-seg") !== q) el.style.display = "none";
  });
  document.getElementById("h1t").textContent = T[0];
  document.getElementById("h1n").textContent = T[1];
  document.getElementById("segline").textContent = T[2];
  document.title = T[3];
  Array.prototype.forEach.call(document.querySelectorAll(".seglinks a[data-s]"), function (a) {
    if (a.getAttribute("data-s") === q) a.className = "on";
  });
})();
</script>"""


def seg_of(book: str) -> str:
    """学段：一年级上–六年级下 = prim，七上–九下 = jhs。math/index.html?seg= 用它筛。"""
    return "prim" if book.split("-g")[1][0] in "123456" else "jhs"


def book_href(book: str, base: str = "") -> str:
    """册架里一本书点进去的地址：融合过的册走节页体系那份单元页，其余仍是老册页。"""
    if is_merged(book) and (prim_book(book) / f"{book}-unit.html").exists():
        seg = "jr" if is_junior(book) else "prim"
        return f"../{seg}/math/{book}/{book}-unit.html"
    return f"{base}{book}/index.html"


def build_shelf(rows: list[tuple[str, dict | None]]) -> None:
    tokens = (TPL / "tokens.css").read_text(encoding="utf-8")
    instruments = math_instruments()
    tool_cards = "\n".join(
        f'''    <a class="card tcard" href="{book_href(t['book'])}?u={t['unit']}&tab={t['key']}">
      <div class="g">{t['name']}</div>
      <div class="n">{BOOK_NAME[t['book']]} · {t['unit_name']}</div>
      <div class="n">教材第 {t['page']} 页</div>
      <div class="note">{t['note']}</div>
    </a>''' for t in instruments)
    cards = []
    for book, stats in rows:
        name = BOOK_NAME[book]
        if stats:
            tools = stats.get("tools") or []
            tag = (f'<span class="tag tool">能动手 {len(tools)} 件</span>' if tools
                   else '<span class="tag ok">可浏览</span>')
            tool_line = (f'\n      <div class="n tool">{" · ".join(tools)}</div>' if tools else '')
            # 内容拓展（D-279）：只有做了讲的册才有这一行，没做的册不写「0 讲」
            addl_n = stats.get("addl") or 0
            addl_line = (f'\n      <div class="n tool">另有内容拓展 {addl_n} 讲（选修 · 非课本内容）</div>'
                         if addl_n else '')
            # 初中六册没有口算题（教材正文不出算式），写「0 道口算」只是噪音
            drill_note = f' · {stats["drills"]} 道口算' if stats.get("drills") else ''
            # 借湘教的那几章：八下「数据的分析」已并进 g8b；八上只有 1.3 后两页旁栏，只入知识层不单列页；
            # 九下的「侧面展开图」「概率」两块单独一页
            hn = ""
            if book == "math-g8a":
                hn = '\n      <div class="n hn">另：湘教版 1.3 后的「十字相乘法与分组分解法」已并入知识层（两页旁栏，不单列页）</div>'
            if book == "math-g9b":
                hn = '\n      <div class="n hn">另：3.2「直棱柱、圆锥的侧面展开图」与「概率」借湘教版，单列一页（见本页末尾）</div>'
            cards.append(f'''    <a class="card" data-seg="{seg_of(book)}" href="{book_href(book)}">
      <div class="g">{name}</div>
      <div class="n">{stats["units"]} 单元 · {stats["sections"]} 课时</div>
      <div class="n">{stats["examples"]} 例题 · {stats["goals"]} 条目标{drill_note}</div>{tool_line}{addl_line}{hn}
      {tag}
    </a>''')
        else:
            cards.append(f'''    <div class="card off" data-seg="{seg_of(book)}">
      <div class="g">{name}</div>
      <div class="n">内容层已备</div>
      <div class="n">知识点层待做</div>
      <span class="tag">未做</span>
    </div>''')
    # 小学 12 册 / 初中 6 册分开排：混在一格里，家长分不清「六下」和「七上」是不是同一条线
    prim = [c for (b, _), c in zip(rows, cards) if b.split("-g")[1][0] in "123456"]
    jhs = [c for (b, _), c in zip(rows, cards) if b.split("-g")[1][0] in "789"]
    tot_goals = sum((s or {}).get("goals", 0) for _, s in rows)
    tot_units = sum((s or {}).get("units", 0) for _, s in rows)
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>数学 18 册 · 单元导航</title>
<style>
{tokens}
  *{{box-sizing:border-box}}
  body{{font-size:16px;line-height:1.7}}
  header{{padding:34px 20px 4px}}
  header h1{{margin:0 0 6px;font-size:30px;font-weight:700;letter-spacing:.5px}}
  header h1 em{{font-style:normal;color:var(--brand)}}
  header p{{margin:0;color:var(--muted);font-size:14px;line-height:1.7}}
  header .links{{margin-top:10px;font-size:13px;color:var(--muted)}}
  header .links a{{color:var(--brand)}}
  main{{max-width:960px;margin:0 auto;padding:22px 16px 60px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:20px}}
  .card{{display:block;background:var(--card);border:1.5px solid var(--line);border-radius:var(--radius);
        padding:18px 20px;text-decoration:none;color:inherit;position:relative;box-shadow:var(--shadow)}}
  .card:hover{{border-color:var(--brand-line);box-shadow:0 4px 14px rgba(46,42,38,.12)}}
  .card.off{{opacity:.62}}
  .card .g{{font-size:18px;font-weight:600;margin-bottom:6px}}
  .card .n{{color:var(--muted);font-size:13px;line-height:1.7}}
  .tag{{position:absolute;top:14px;right:14px;font-size:11px;color:var(--muted);background:var(--paper-2);
        border-radius:999px;padding:2px 9px}}
  .tag.ok{{color:var(--ok);background:var(--ok-bg)}}
  .tag.tool{{color:var(--brand-deep);background:var(--brand-soft)}}
  .card .n.tool{{color:var(--brand);font-weight:600}}
  .booknote{{margin:18px 0 0;font-size:13px;line-height:1.8;color:var(--muted)}}
  .booknote a{{color:var(--brand)}}
  .tools{{margin-top:40px}}
  .tools h2{{font-size:20px;font-weight:600;margin:0 0 6px}}
  .tools h2 b{{color:var(--brand)}}
  .tools .lede{{margin:0 0 16px;color:var(--muted);font-size:13px}}
  .tcard{{border-color:var(--brand-line)}}
  .tcard:hover{{border-color:var(--brand);box-shadow:0 4px 14px rgba(30,99,176,.16)}}
  .tcard .g{{color:var(--brand)}}
  .tcard .note{{color:var(--muted);font-size:12px;line-height:1.55;margin-top:6px}}
  .card .n.hn{{margin-top:6px;color:var(--brand-deep);font-size:12px}}
  .card .n.hn a{{color:var(--brand)}}
  .sep{{grid-column:1/-1;margin:16px 0 -4px;font-size:13px;letter-spacing:2px;color:var(--muted);
       border-bottom:1px solid var(--line);padding-bottom:6px}}
  .seglinks a.on{{color:#fff;background:var(--brand);border-radius:999px;padding:1px 9px;text-decoration:none}}
  footer{{max-width:960px;margin:0 auto;padding:0 16px 40px;color:var(--muted);font-size:12px;line-height:1.9}}
</style>
</head>
<body class="subj-math">
<header>
  <h1><span id="h1t">数学</span> <em id="h1n">18 册</em></h1>
  <p>点一册进去：左栏选单元，右栏可以切「想一想」（单元脑图）、「细目」（课时、例题、练习板块）、「算一算」（口算）。
     <span data-seg="prim">另有 {len(instruments)} 处还能动手——剪开、转盘、旋转、拼圆、卷纸，都挂在对应单元的页签上，见下面的「能动手的地方」。</span>
     <span id="segline">小学 12 册 + 初中 6 册（人教七上–九下），中间隔开排，别把「六下」和「七上」读成一条线。</span></p>
  <div class="links seglinks"><a href="../index.html">← 全部科目</a> ·
     <a href="index.html?seg=prim" data-s="prim">小学 12 册</a> ·
     <a href="index.html?seg=jhs" data-s="jhs">初中 6 册</a> ·
     <a href="index.html?seg=all" data-s="all">全部 18 册</a>
     · <a href="../chn/index.html">小学语文 12 册</a>
     · <a href="../search.html">搜一搜</a>
     <span data-seg="prim">· <a href="#tools">↓ 跳到能动手的地方</a></span></div>
</header>
<main>
  <div class="grid">
  <div class="sep" data-seg="prim">小学 · 一至六年级（12 册）</div>
{chr(10).join(prim)}
  <div class="sep" data-seg="jhs">初中 · 七至九年级（6 册）</div>
{chr(10).join(jhs)}
  </div>
  <p class="booknote" data-seg="jhs">九下的 3.2「直棱柱、圆锥的侧面展开图」与「概率」在湘教版里独立成节/成章，单列一页：<a href="../jr/math/math-g9b-hn/math-g9b-hn-unit.html">打开「侧面展开图 / 概率」→</a>
     （这一页不进 18 册的册号与统计，只补人教缺的那两块。）</p>
  <div class="tools" id="tools" data-seg="prim">
    <h2>能动手的地方 <b>{len(instruments)}</b> 处</h2>
    <p class="lede">不是看动画，是能拖着玩的：点开就落在那一册、那个单元的页签上，旁边写着教材页码，可以翻书对着看。</p>
    <div class="grid">
{tool_cards}
    </div>
  </div>
</main>
<footer>18 册的单元、课时、例题、练习板块都来自教材抽取，页码是教材印刷页码，可逐条翻书核对。单元目标 18 册 {tot_goals} 条（小学 12 册 225 条 + 初中 6 册 {tot_goals - 225} 条），共 {tot_units} 个单元，都写了依据（哪个课时标题、哪道例题）。八下第 6 单元「数据的分析」按湘教版补；八上「十字相乘法与分组分解法」借湘教版 1.3 后两页旁栏，只入知识层；九下的「侧面展开图」「概率」借湘教版，独立成章、单列一页。口算题分两种：教材正文里印全的算式直接收（标页码，可翻书对上）；分数和百分数单元的算式是竖排分数线、抽不成文字，按本单元教过的题型用程序生成（标「生成」）。两种题的答案都由程序算，不是教材印刷的答案。</footer>
{SEGJS}
</body>
</html>
'''
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    only = sys.argv[1:]
    if only and only[0] != "--all":
        for b in only:
            s = build_book(b)
            print(f"{b}: {'ok ' + str(s) if s else '跳过（无知识点层）'}")
        return
    rows = []
    for b in BOOKS:
        s = build_book(b)
        rows.append((b, s))
        if s:
            print(f"{b}: 单元 {s['units']} · 课时 {s['sections']} · 例题 {s['examples']} · 目标 {s['goals']}")
    # 借册单页（湘教概率）：不进 rows（不进 18 册的册号与统计），只出页面
    for b in HN_BOOKS:
        s = build_book(b)
        if s:
            print(f"{b}: 借册页 · 单元 {s['units']} · 目标 {s['goals']}")
    build_shelf(rows)
    print(f"写出 {OUT / 'index.html'}")


if __name__ == "__main__":
    main()

