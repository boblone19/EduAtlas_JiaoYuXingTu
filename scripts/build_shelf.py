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

EXTRA_CSS = """
.shelf { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; margin-top: 8px; }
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
.wb-tag { font-size: 11.5px; color: var(--muted); background: var(--paper-2); border: 1px solid var(--line);
  border-radius: 999px; padding: 1px 8px; white-space: nowrap; }
.hero .wb-slot { margin-top: 14px; }
"""

# 能动手的器材清单只在 build_math_web.py 维护一份（那才是器材的家），门户这里只借个数。
from build_math_web import math_instruments  # noqa: E402  （同目录脚本，导入无副作用）
from unit_theme import UNIT_THEME, THEME_ORDER  # noqa: E402  （主题归属的唯一来源）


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
    return f"""      <a class="book" href="{book}/index.html">
        <h2>{grade}<em>{term}</em></h2>
        <div class="meta">{forms}</div>
        <div class="nums">
          <span><b>{st['lessons']}</b>课目</span>
          <span><b>{st['points']}</b>知识点</span>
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


def math_stats() -> dict:
    """数学的「知识点」= 单元 + 课时 + 例题 + 练习板块（四类点之和）。"""
    total = {"units": 0, "examples": 0, "sections": 0, "practices": 0, "goals": 0, "drills": 0}
    for p in sorted(MATH_DERIVED.glob("*/knowledge_index.json")):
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


def en_stats() -> dict:
    """英语：做完的册才算数（现在只有三上），没做的册在英语书架上照实写着。"""
    total = {"books": 0, "units": 0, "sentences": 0, "words": 0}
    for p in sorted((ROOT / "data" / "derived" / "en").glob("*/meta.json")):
        m = read_json(p)
        total["books"] += 1
        total["units"] += m.get("units", 0)
        total["sentences"] += m.get("sentences", 0)
        total["words"] += m.get("words", 0)
    return total


def main() -> None:
    cards = "\n".join(card(b) for b in BOOKS)
    total_points = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["points"] for b in BOOKS)
    total_lessons = sum(read_json(DERIVED / b / "knowledge_index.json")["stats"]["lessons"] for b in BOOKS)
    css = (TPL / "style.css").read_text(encoding="utf-8") + EXTRA_CSS
    ms = math_stats()
    es = en_stats()
    cc = chn_chars()
    tools = math_instruments()

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>小学语文 · 学习乐园</title>
<style>
{css}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>小学语文 <span>学习乐园</span></h1>
      <p>一年级到六年级，12 册教材全部接上知识点。<br>
         每一课都按「学一学」（教材要求与知识点）、「想一想」（课文知识树）、「玩一玩」（认字辨调）的顺序走；每册还多一个「辨一辨」（同音字选字）。双击打开就能用，不用联网。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{len(BOOKS)}</b><span>册</span></div>
      <div class="stat"><b>{total_lessons}</b><span>课目</span></div>
      <div class="stat"><b>{total_points}</b><span>知识点</span></div>
    </div>
  </div>
  <div class="section-title"><a href="../index.html">← 全部科目</a> · <a href="../search.html">搜一搜 32 册</a></div>
  <div class="section-title">选一册开始</div>
  <div class="shelf">
{cards}
  </div>
</div>
</body>
</html>
"""
    CHN_OUT.mkdir(parents=True, exist_ok=True)
    (CHN_OUT / "index.html").write_text(html, encoding="utf-8")
    print(f"-> output/web/chn/index.html  {(CHN_OUT / 'index.html').stat().st_size / 1024:.0f} KB")
    print(f"12 册：{total_lessons} 课目，{total_points} 知识点")

    portal = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>小学课本学习工具</title>
<style>
{css}
.wrap {{ max-width: 900px; }}
.book .flag.on {{ color: #b4691f; font-weight: 600; }}
.shelf {{ grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }}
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
      <h1>小学课本 <span>学习工具</span></h1>
      <p>把课本变成能点的东西：认字辨调、单元脑图、知识扩展。<br>
         全部是本地网页，双击就能打开，不联网、不用装东西。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>3</b><span>科目</span></div>
      <div class="stat"><b>{len(BOOKS) + len(MATH_BOOK_NAME) + len(EN_BOOK_NAME)}</b><span>册</span></div>
      <div class="stat"><b>{total_points + ms['points']}</b><span>知识点</span></div>
    </div>
    <div id="wb-slot" class="wb-slot"></div>
  </div>
  <div class="section-title">选一个科目</div>
  <div class="shelf">
    <a class="book" href="chn/index.html">
      <h2>语文 <em>12 册</em></h2>
      <div class="meta">一册一页：学一学 · 想一想 · 玩一玩</div>
      <div class="nums">
        <span><b>{cc['read']}</b>会认字</span>
        <span><b>{cc['write']}</b>会写字</span>
        <span><b>{total_lessons}</b>课目</span>
        <span><b>{total_points}</b>知识点</span>
      </div>
      <div class="flag">12 册全部打通；三种形态逐课都能用，有词语表的册还多一个辨一辨</div>
    </a>
    <a class="book" href="math/index.html">
      <h2>数学 <em>12 册</em></h2>
      <div class="meta">一册一页：单元目标 · 课时 · 例题 · 练习板块 · 单元脑图 · 口算</div>
      <div class="nums">
        <span><b>{ms['units']}</b>单元</span>
        <span><b>{ms['examples']}</b>例题</span>
        <span><b>{ms['goals']}</b>条目标</span>
        <span><b>{ms['drills']}</b>道口算</span>
      </div>
      <div class="flag">12 册单元目标全部写完，每单元都能玩「想一想」和「算一算」，其中 {len(tools)} 处还能动手</div>
    </a>
    <a class="book" href="en/index.html">
      <h2>英语 <em>8 册</em></h2>
      <div class="meta">一册一页：课文句子 · 单元词表 · 练一练（五下、六下无中文词表）</div>
      <div class="nums">
        <span><b>{es['books']}</b>册已做</span>
        <span><b>{es['units']}</b>单元</span>
        <span><b>{es['sentences']}</b>句话</span>
        <span><b>{es['words']}</b>个词</span>
      </div>
      <div class="flag">{es['books']} 册全通；另有一页「1–2 年级怎么起步」，给家长排每天听什么、说什么</div>
    </a>
    <a class="book" href="today.html" style="grid-column: 1 / -1">
      <h2>今天练 <em>10 道</em></h2>
      <div class="meta">语文 · 数学 · 英语混着出，一轮 10 道；答错的进错题本，下一轮先考错过的</div>
      <div class="nums">
        <span><b>1</b>屏做完</span>
        <span><b>3</b>科混合</span>
        <span><b>0</b>上传</span>
      </div>
      <div class="flag" id="wk-flag">不知道今天从哪开始的时候，点这里</div>
    </a>
    <a class="book" href="search.html" style="grid-column: 1 / -1">
      <h2>搜一搜 <em>32 册一起找</em></h2>
      <div class="meta">生字 · 词语 · 课题 · 单元 · 例题 · 单元目标，一个框找全</div>
      <div class="nums">
        <span><b>{total_lessons}</b>课</span>
        <span><b>{ms['units']}</b>单元</span>
        <span>找到就点进去</span>
      </div>
      <div class="flag">不用一册册点开翻了</div>
    </a>
    <a class="book" href="map.html" style="grid-column: 1 / -1">
      <h2>概念地图 <em>三科排开</em></h2>
      <div class="meta">数学按 __N_THEME__ 个主题、语文按 __N_CHN_LINE__ 条能力线、英语按 __N_EN_THEME__ 个话题，各自把册次竖着排开；语文另有一张按「概念 · 识字 · 方法」分类的（在语文那张的页头）；三科 __N_ALL__ 条还有一张能转的立体星图</div>
      <div class="nums">
        <span><b>__N_MATH__</b>条数学</span>
        <span><b>__N_CHN__</b>条语文</span>
        <span><b>__N_EN__</b>个英语单元</span>
        <span><b>__N_ALL__</b>条星图</span>
      </div>
      <div class="flag">看的是「什么先学、什么后学」——不是课程标准，也不是标准答案</div>
    </a>
  </div>
</div>
<!--WB_JS-->
<!--WB_INIT-->
<!--WK_JS-->
</body>
</html>
"""
    wb_js = (TPL / "wrongbook.js").read_text(encoding="utf-8")
    book_map = {
        "chn": {k: g + t for k, (g, t) in BOOK_NAME.items()},
        "math": {k: g + t for k, (g, t) in MATH_BOOK_NAME.items()},
        "en": {k: g + t for k, (g, t) in EN_BOOK_NAME.items()},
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
  el.className = 'flag on';
})();
</script>"""
    portal = (portal.replace("<!--WB_JS-->", "<script>\n" + wb_js + "\n</script>")
                    .replace("<!--WB_INIT-->", wb_init)
                    .replace("<!--WK_JS-->", wk_js))
    # 三张概念地图上的数字都从数据来（主题数、话题数会随拆分/归并变，写死就会错）
    _base = ROOT / "data" / "derived"
    _c = read_json(_base / "concepts.json")["concepts"]
    _en_themes, _en_units = set(), 0
    for _b in sorted((_base / "en").iterdir()):
        _f = _b / "themes.json"
        if _f.exists():
            _t = read_json(_f)["units"]
            _en_units += len(_t)
            _en_themes |= {v for v in _t.values() if v}
    # 数学要和 map.html 上的「191 条上链」对齐：只算知识与技能，且不含「综合实践」那 34 条活动页
    _n_math = sum(1 for c in _c
                  if c["subject"] == "math" and c["type"] in ("concept", "skill")
                  and UNIT_THEME.get(c["unit_id"]) != "综合实践")
    _chn_lines = read_json(_base / "chn_lines.json")
    _n_chn = sum(l["n"] for l in _chn_lines["lines"])
    # 主题数要和 map.html 上的一致：进图的那批，不含「综合实践」
    _n_theme = len({UNIT_THEME[c["unit_id"]] for c in _c
                    if c["subject"] == "math" and c["type"] in ("concept", "skill")}
                   & set(THEME_ORDER))
    portal = (portal.replace("__N_MATH__", str(_n_math))
                    .replace("__N_CHN__", str(_n_chn))
                    .replace("__N_CHN_LINE__", str(len(_chn_lines["lines"])))
                    .replace("__N_THEME__", str(_n_theme))
                    .replace("__N_EN__", str(_en_units))
                    .replace("__N_EN_THEME__", str(len(_en_themes)))
                    .replace("__N_ALL__", str(len(_c))))
    (OUT / "index.html").write_text(portal, encoding="utf-8")
    print(f"-> output/web/index.html（科目门户）  {(OUT / 'index.html').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()

