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
    return len(topics)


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
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{EXTRA_CSS}}", (TPL / "extra_cards.css").read_text(encoding="utf-8"))
            .replace("{{UG_CSS}}", (TPL / "unit_graph.css").read_text(encoding="utf-8"))
            .replace("{{UG_JS}}", (TPL / "unit_graph.js").read_text(encoding="utf-8"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"数学 <em>{BOOK_NAME[book]}</em>")
            # 浏览器标签栏只认纯文本，带 <em> 会把标签名露成一行源码
            .replace("{{BOOK_TITLE_TEXT}}", f"数学 {BOOK_NAME[book]}")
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


def build_shelf(rows: list[tuple[str, dict | None]]) -> None:
    tokens = (TPL / "tokens.css").read_text(encoding="utf-8")
    instruments = math_instruments()
    tool_cards = "\n".join(
        f'''    <a class="card tcard" href="{t['book']}/index.html?u={t['unit']}&tab={t['key']}">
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
            cards.append(f'''    <a class="card" data-seg="{seg_of(book)}" href="{book}/index.html">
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
  <p class="booknote" data-seg="jhs">九下的 3.2「直棱柱、圆锥的侧面展开图」与「概率」在湘教版里独立成节/成章，单列一页：<a href="math-g9b-hn/index.html">打开「侧面展开图 / 概率」→</a>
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

