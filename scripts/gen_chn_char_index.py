"""小学语文 12 册「字词索引」页：按字查，回链到节页。

为什么要有这一页
----------------
站里已经有两类入口，但都答不了「这个字」的问题：

- 首页语文页签 `output/web/index.html#books-chn`：按册按单元页往下走，是「今天教哪一课」的动线
  （旧册架 `output/web/chn/index.html` 已于 D-610 退役）。
- 全站搜索 `output/web/search.html`：61 册全文检索，答的是「哪本书里有这句话」。

老师真正会问的是第三种：**「霜」这个字，哪几课要求会认、哪几课要求会写、课上读什么音**。
识字表写字表是教材的硬要求，跟「课文里出现过」不是一回事，全文搜索答不了。
所以这一页只做一件事：字 → 位置（册 / 课 / 会认还是会写 / 该处读音），点课名回节页。

数据从哪来
----------
`data/derived/chn/<book>/chars.json`（每节课的会认 / 会写字符 + 读音，src=tl 为文本层配对、
src=auto 为 pypinyin 补），节标题取自 `data/sections/<book>.json` 的 `sections[].title`。
册名取同文件里的 `book_label`（形如「人教版 · 三年级上册」），不在这里硬编码册表。

两个必须说清的口径
------------------
1. **同一节课里重复的字只算一次**：教材的识字表一节课不会把同一个字列两遍，
   但 chars.json 的 ren/xie 是按顺序铺开的，这里按 (节, 字, 会认/会写) 去重。
2. **多音字按位置记音，字头只给最常见的那个**：一个字在不同课可能读不同音
   （「数」shǔ / shù），所以每个位置带自己的读音；字头那个音取出现次数最多的。
   位置读音会先拿 pypinyin 的该字读音集验一遍，串了音的不显示（见 legal_pys）。

跑法
----
    python scripts/gen_chn_char_index.py

产物只有 `output/web/chn/chars.html` 一个文件（样式取自 web/templates 的
tokens.css + style.css，内联进去，file:// 双击可用、不联网）。数据内嵌成 JSON，
所以不需要额外的 js/json 依赖；12 册全量约 3000 字，首屏只渲染 200 行，余下按需追加。
"""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from pypinyin import pinyin as _pinyin, Style as _Style

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "web" / "templates"
DERIVED = ROOT / "data" / "derived" / "chn"
SECTIONS = ROOT / "data" / "sections"
OUT = ROOT / "output" / "web" / "prim" / "chn" / "chars.html"

# 小学 12 册，按年级顺序。初中 6 册的 chars.json 是另一套结构（整册 list），不并进来。
BOOKS = [
    "chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b",
    "chn-g3a", "chn-g3b", "chn-g4a", "chn-g4b",
    "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b",
]

KIND_REN, KIND_XIE = 1, 2


def plain(py: str) -> str:
    """拼音去声调，用于排序和「输入 shuang 也能查到霜」。"""
    s = unicodedata.normalize("NFD", py or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.lower().replace("ü", "v").replace("u:", "v")


def clean_py(py: str) -> str:
    """数据里有 `běn‘` 这种带杂符号的读音，去掉非字母声调字符。"""
    out = []
    for ch in py or "":
        if ch.isalpha() or ch in "āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüńňǹ":
            out.append(ch)
    return "".join(out)


def legal_pys(c: str) -> set[str]:
    """这个字所有合法读音（去调形式）。用来挡数据源里的「词音错位」。

    chars.json 的读音是「词音逐字拆给字卡」得来的，会串音：二下的词「小马」，
    xiǎo 会被分到「马」身上。全 12 册 5615 个点位里有 87 个是这样（1.5%）。
    这类音拿 pypinyin 的该字读音集一验就露馅，页面直接不显示——
    宁可这一处不标音，也不印一个错的音去误导人。
    """
    try:
        return {plain(x) for x in _pinyin(c, style=_Style.TONE, heteronym=True)[0]}
    except Exception:
        return set()


def default_py(c: str) -> str:
    """没有可信读音时的兜底：pypinyin 给这个字最常用的那个音（带声调）。"""
    try:
        return _pinyin(c, style=_Style.TONE)[0][0]
    except Exception:
        return ""


def short_label(book_label: str) -> str:
    """「人教版 · 三年级上册」→「三上」。位置 chip 上用，省地方。"""
    lab = book_label.split("·")[-1].strip()
    grade = lab[0] if lab else "?"
    term = "上" if "上" in lab else ("下" if "下" in lab else "")
    return grade + term


def build_data() -> dict:
    books: list[dict] = []
    secs: list[dict] = []
    # char -> {py_counter, pos: [[sec_idx, kind, py], ...]}
    acc: dict[str, dict] = {}
    seen: set[tuple[int, str, int]] = set()

    for bk in BOOKS:
        sp = SECTIONS / f"{bk}.json"
        cp = DERIVED / bk / "chars.json"
        if not (sp.exists() and cp.exists()):
            print(f"跳过 {bk}：缺 {sp.name if not sp.exists() else cp.name}")
            continue
        sj = json.loads(sp.read_text(encoding="utf-8"))
        cj = json.loads(cp.read_text(encoding="utf-8"))
        label = sj.get("book_label") or bk
        bi = len(books)
        books.append({
            "id": bk,
            "label": label,
            "short": short_label(label),
            "grade": label.split("·")[-1].strip(),
        })

        title = {s["no"]: s.get("title", "") for s in sj.get("sections", [])}
        order = [s["no"] for s in sj.get("sections", [])]

        for no in order:
            rec = cj.get("sections", {}).get(no)
            if not isinstance(rec, dict):
                continue
            href = f"{bk}/{bk}-{no.replace('.', '-')}.html"
            si = len(secs)
            secs.append({"b": bi, "no": no, "t": title.get(no, ""), "h": href})
            for kind, key in ((KIND_REN, "ren"), (KIND_XIE, "xie")):
                for it in rec.get(key) or []:
                    c = (it.get("c") or "").strip()
                    if not c or len(c) != 1:
                        continue
                    if (si, c, kind) in seen:
                        continue
                    seen.add((si, c, kind))
                    py = clean_py(it.get("p") or "")
                    slot = acc.setdefault(c, {"py": {}, "pos": [], "legal": legal_pys(c)})
                    if py and plain(py) not in slot["legal"]:
                        py = ""          # 词音错位（「小马」的 xiǎo 分到「马」），不显示错音
                    slot["pos"].append([si, kind, py])
                    if py:
                        slot["py"][py] = slot["py"].get(py, 0) + 1

    chars = []
    for c, slot in acc.items():
        # 字头读音取出现次数最多的可信读音；并列取字典序，保证每次生成稳定
        if slot["py"]:
            head = max(slot["py"].items(), key=lambda kv: (kv[1], kv[0]))[0]
        else:
            head = default_py(c)
        chars.append({"c": c, "p": head, "a": plain(head), "pos": slot["pos"]})
    chars.sort(key=lambda r: (r["a"], r["c"]))

    n_ren = sum(1 for r in chars for p in r["pos"] if p[1] == KIND_REN)
    n_xie = sum(1 for r in chars for p in r["pos"] if p[1] == KIND_XIE)
    return {
        "books": books,
        "secs": secs,
        "chars": chars,
        "stat": {"chars": len(chars), "ren": n_ren, "xie": n_xie, "secs": len(secs)},
    }


PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>字词索引 · 小学语文 12 册</title>
<style>
__CSS__
</style>
</head>
<body>
<div class="topbar"><div class="in">
  <b><a href="../../index.html#books-chn">小学语文</a></b>
  <span>人教版 · 1–6 年级 · 12 册</span>
  <span style="color:#c9c9d0">/</span><span>字词索引</span>
  <div class="right">__NCHAR__ 字 · __NSEC__ 节 ·
    <a href="../../search.html">搜一搜</a> · <a href="../../index.html">全部科目</a></div>
</div></div>

<div class="ix">
<article>
  <h1 class="sec">字词索引</h1>
  <div class="sec-meta">小学语文 12 册 · __NCHAR__ 个字 · 会认 __NREN__ 点 · 会写 __NXIE__ 点 · __NSEC__ 节有字表</div>
  <p class="ix-lede">查一个字：在哪几册、哪几课出现，要求会认还是会写，那一课读什么音。
     数据取自每册教材的识字表 / 写字表，不是全文检索；点课名直接跳到那一课的节页。</p>

  <div class="tools">
    <input id="q" type="search" autocomplete="off" placeholder="输入汉字或拼音：霜 / shuang / sh">
    <div class="seg" id="kind">
      <button data-k="0" class="on">全部</button>
      <button data-k="1">只会认</button>
      <button data-k="2">只会写</button>
    </div>
    <div class="seg" id="view">
      <button data-v="char" class="on">按字查</button>
      <button data-v="lesson">按课看</button>
    </div>
  </div>
  <div class="ix-hint" id="meta"></div>

  <div id="list" class="zlist"></div>
  <div class="ix-more" id="more" hidden><button id="morebtn">显示更多</button></div>

  <div id="lessons" class="lessons" hidden></div>

  <div class="ix-note">
    <b>三个口径</b>：① 一节课里重复出现的同一个字只算一次，因为教材的识字表不重复列字；
    ② 字头拼音取这个字在 12 册里出现最多的读音，多音字每个位置各记各的音
    （「数」在有的课是 shǔ、有的课是 shù）；位置上的音先验过该字的读音集，
    串了音的那一处就不标音，宁可空着也不印错的音，实际教学仍以该课词音为准；
    ③ 六年级上下册没有识字表（教材只列写字表），那两册「会认」为 0 是事实，不是漏抓。
  </div>
</article>
</div>

<script>
const D = __DATA__;
const KIND = {1: '认', 2: '写'};

/* 节号 → 「1.1」这种，直接显示；课名可能为空（复习课），那就只显示节号 */
function secLabel(s) { return s.t ? (s.no + ' ' + s.t) : s.no; }

/* ---------------- 按字查 ---------------- */
const PAGE_SIZE = 200;
let state = { q: '', kind: 0, shown: PAGE_SIZE, view: 'char' };

function rowsFor(ch) {
  return ch.pos.map(([si, kind, py]) => {
    const s = D.secs[si], b = D.books[s.b];
    const p = py && py !== ch.p ? '<i class="py">' + py + '</i>' : '';
    return '<a class="pos" href="' + s.h + '" title="' + b.label + ' · ' + secLabel(s) + '">' +
      '<span class="bk">' + b.short + '</span>' +
      '<span class="no">' + s.no + '</span>' +
      '<span class="nm">' + (s.t || '（复习）') + '</span>' + p +
      '<span class="pk pk' + kind + '">' + KIND[kind] + '</span></a>';
  }).join('');
}

function rowHtml(ch) {
  return '<div class="zrow" data-c="' + ch.c + '">' +
    '<div class="zh"><span class="zc">' + ch.c + '</span><span class="zp">' + ch.p + '</span></div>' +
    '<div class="zpos">' + rowsFor(ch) + '</div></div>';
}

const HAN = /[\\u4e00-\\u9fa5]/;

function match(ch, q, kind) {
  if (kind && !ch.pos.some(p => p[1] === kind)) return false;
  if (!q) return true;
  if (HAN.test(q)) return ch.c === q || ch.c.indexOf(q) === 0;
  return ch.a.indexOf(q) >= 0;
}

function renderChars() {
  const q = state.q.trim();
  const needle = HAN.test(q) ? q : q.toLowerCase();
  let hit = D.chars.filter(ch => match(ch, needle, state.kind));
  const total = hit.length;
  const slice = hit.slice(0, state.shown);
  document.getElementById('list').innerHTML = slice.map(rowHtml).join('') ||
    '<p class="ix-empty">没有这个字。换个写法，或只输入拼音首字母试试。</p>';
  document.getElementById('meta').textContent = q
    ? '「' + q + '」命中 ' + total + ' 个字' + (total > slice.length ? '，已显示前 ' + slice.length + ' 个' : '')
    : '共 ' + total + ' 个字，按拼音排序' + (total > slice.length ? '，已显示前 ' + slice.length + ' 个' : '');
  const more = document.getElementById('more');
  more.hidden = total <= slice.length;
  document.getElementById('morebtn').textContent = '显示更多（' + slice.length + ' / ' + total + '）';
}

/* ---------------- 按课看 ---------------- */
let lessonsBuilt = false;

function buildLessons() {
  if (lessonsBuilt) return;
  const bySec = new Map();
  for (const ch of D.chars) {
    for (const [si, kind] of ch.pos) {
      if (!bySec.has(si)) bySec.set(si, []);
      bySec.get(si).push({ c: ch.c, p: ch.p, k: kind });
    }
  }
  const byBook = new Map();
  for (const [si, items] of bySec) {
    const b = D.secs[si].b;
    if (!byBook.has(b)) byBook.set(b, []);
    byBook.get(b).push([si, items]);
  }
  let html = '';
  D.books.forEach((b, bi) => {
    /* 节序就按 D.secs 的原始下标排：它就是 data/sections 里的教材顺序（含 4.r / 4.r2） */
    const secs = (byBook.get(bi) || []).sort((x, y) => x[0] - y[0]);
    const nRen = secs.reduce((a, s) => a + s[1].filter(i => i.k === 1).length, 0);
    const nXie = secs.reduce((a, s) => a + s[1].filter(i => i.k === 2).length, 0);
    html += '<details class="bk"><summary><b>' + b.grade + '</b>' +
      '<em>' + secs.length + ' 课 · 会认 ' + nRen + ' · 会写 ' + nXie + '</em></summary><div class="lwrap">';
    for (const [si, items] of secs) {
      const s = D.secs[si];
      const ren = items.filter(i => i.k === 1), xie = items.filter(i => i.k === 2);
      const chips = arr => arr.map(i => '<button class="chip" data-c="' + i.c + '">' + i.c + '</button>').join('');
      html += '<div class="lrow"><div class="lh"><a href="' + s.h + '">' + secLabel(s) + '</a></div>' +
        (ren.length ? '<div class="lg"><span class="tag k1">会认 ' + ren.length + '</span>' + chips(ren) + '</div>' : '') +
        (xie.length ? '<div class="lg"><span class="tag k2">会写 ' + xie.length + '</span>' + chips(xie) + '</div>' : '') +
        '</div>';
    }
    html += '</div></details>';
  });
  document.getElementById('lessons').innerHTML = html;
  lessonsBuilt = true;
}

/* ---------------- 交互 ---------------- */
function setView(v) {
  state.view = v;
  document.getElementById('view').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  document.getElementById('list').hidden = v !== 'char';
  document.getElementById('lessons').hidden = v !== 'lesson';
  document.getElementById('more').hidden = true;
  document.getElementById('meta').hidden = v !== 'char';
  if (v === 'lesson') buildLessons();
  else renderChars();
}

document.getElementById('q').addEventListener('input', e => {
  state.q = e.target.value; state.shown = PAGE_SIZE;
  if (state.view !== 'char') setView('char'); else renderChars();
});
document.getElementById('kind').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  state.kind = Number(b.dataset.k); state.shown = PAGE_SIZE;
  document.getElementById('kind').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
  renderChars();
});
document.getElementById('view').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  setView(b.dataset.v);
});
document.getElementById('morebtn').addEventListener('click', () => {
  state.shown += PAGE_SIZE * 2; renderChars();
});
/* 按课里点一个字 → 回到按字查，并把这个字查出来 */
document.getElementById('lessons').addEventListener('click', e => {
  const c = e.target.closest('.chip'); if (!c) return;
  document.getElementById('q').value = c.dataset.c;
  state.q = c.dataset.c; state.shown = PAGE_SIZE;
  setView('char');
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

renderChars();
</script>
</body>
</html>
"""

EXTRA_CSS = """
/* 字词索引：顶栏 + 工具条 + 字条列表 + 按课视图。
   色号一律取节页那套（section_page.css 的 --paper/--card/--line/--blue/--warm-*），
   不引入新颜色；字体按节页的分工：数据与按钮 YaHei、汉字本体跟着 body 的宋体。 */
.ix { max-width: 1040px; margin: 0 auto; padding: 0 28px 90px; }
.ix article { padding: 40px 52px 44px; }
.ix-lede { font-family: "Microsoft YaHei", sans-serif; font-size: 13.5px; line-height: 1.85;
  color: var(--sub); margin: 14px 0 0; max-width: 720px; }

.tools { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 26px 0 10px; }
#q { flex: 1 1 280px; min-width: 220px; padding: 9px 13px; font: 15px/1.4 "Microsoft YaHei", sans-serif;
  color: var(--ink); background: #fff; border: 1px solid var(--line); border-radius: 3px; outline: none; }
#q:focus { border-color: var(--blue-tag); box-shadow: 0 0 0 3px var(--blue-soft); }
.seg { display: flex; background: #fff; border: 1px solid var(--line); border-radius: 3px; overflow: hidden; }
.seg button { border: 0; background: transparent; padding: 9px 14px; cursor: pointer;
  font: 13px "Microsoft YaHei", sans-serif; color: var(--sub); }
.seg button + button { border-left: 1px solid var(--line); }
.seg button.on { background: var(--blue); color: #fff; }
.ix-hint { margin: 2px 0 16px; font: 12.5px "Microsoft YaHei", sans-serif; color: var(--mute); }

.zlist { display: flex; flex-direction: column; gap: 6px; }
.zrow { display: grid; grid-template-columns: 82px 1fr; gap: 16px; align-items: start;
  background: var(--paper); border: 1px solid var(--line); border-radius: 3px; padding: 9px 14px; }
.zrow:hover { border-color: var(--blue-tag); background: var(--blue-soft); }
.zh { display: flex; flex-direction: column; align-items: center; line-height: 1.1; }
.zc { font-size: 27px; font-weight: 600; color: var(--ink); letter-spacing: 0; }
.zp { margin-top: 2px; font: 11.5px ui-monospace, Consolas, monospace; color: var(--sub); }
.zpos { display: flex; flex-wrap: wrap; gap: 5px; }
.pos { display: inline-flex; align-items: baseline; gap: 5px; padding: 3px 8px; text-decoration: none;
  background: #fff; border: 1px solid var(--line); border-radius: 3px;
  font: 13px/1.6 "Microsoft YaHei", sans-serif; color: var(--ink); }
.pos:hover { border-color: var(--blue-tag); background: var(--blue-soft); }
.pos .bk { font-size: 11px; color: #fff; background: var(--blue); border-radius: 2px; padding: 0 5px; }
.pos .no { font: 12px ui-monospace, Consolas, monospace; color: var(--mute); }
.pos .nm { color: var(--ink); }
.pos .py { font-style: normal; font: 11.5px ui-monospace, Consolas, monospace; color: var(--mute); }
.pk { font-size: 11px; border-radius: 2px; padding: 0 5px; font-family: "Microsoft YaHei", sans-serif; }
.pk1 { color: var(--blue); background: var(--blue-soft); border: 1px solid var(--blue-tag); }
.pk2 { color: var(--warm-ink); background: var(--warm-soft); border: 1px solid var(--warm-tag); }

.ix-more { margin: 20px 0 0; text-align: center; }
.ix-more button { padding: 8px 20px; cursor: pointer; font: 13px "Microsoft YaHei", sans-serif;
  color: var(--blue); background: #fff; border: 1px solid var(--blue-tag); border-radius: 3px; }
.ix-more button:hover { background: var(--blue-soft); }
.ix-empty { padding: 26px 0; text-align: center; font: 14px "Microsoft YaHei", sans-serif; color: var(--mute); }

.lessons { display: flex; flex-direction: column; gap: 8px; }
.lessons .bk { background: #fff; border: 1px solid var(--line); border-radius: 3px; padding: 0 16px; }
.lessons .bk > summary { padding: 12px 0; cursor: pointer; list-style: none;
  font: 15px "Microsoft YaHei", sans-serif; color: var(--ink); }
.lessons .bk > summary::-webkit-details-marker { display: none; }
/* 去掉原生 marker 后自己补一个折叠指示，否则册行看不出能点 */
.lessons .bk > summary::before { content: "▸"; margin-right: 8px; font-size: 12px; color: var(--mute); }
.lessons .bk[open] > summary::before { content: "▾"; }
.lessons .bk > summary b { font-size: 15.5px; font-weight: 600; }
.lessons .bk > summary em { font-style: normal; margin-left: 10px;
  font: 12.5px "Microsoft YaHei", sans-serif; color: var(--mute); }
.lessons .bk[open] > summary { border-bottom: 1px solid var(--line); margin-bottom: 4px; }
.lwrap { padding: 4px 0 12px; }
.lrow { display: grid; grid-template-columns: 220px 1fr; gap: 8px 16px; padding: 8px 0;
  border-bottom: 1px dashed var(--line); }
.lrow:last-child { border-bottom: 0; }
.lh a { color: var(--blue); text-decoration: none; font: 13.5px/1.6 "Microsoft YaHei", sans-serif; }
.lh a:hover { border-bottom: 1px solid var(--blue-tag); }
.lg { grid-column: 2; display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
.tag { font-size: 11px; border-radius: 2px; padding: 1px 6px; margin-right: 4px;
  font-family: "Microsoft YaHei", sans-serif; }
.tag.k1 { color: var(--blue); background: var(--blue-soft); border: 1px solid var(--blue-tag); }
.tag.k2 { color: var(--warm-ink); background: var(--warm-soft); border: 1px solid var(--warm-tag); }
.chip { font-family: inherit; font-size: 16.5px; line-height: 1.5; min-width: 28px; padding: 0 3px;
  cursor: pointer; color: var(--ink); background: #fff; border: 1px solid var(--line); border-radius: 3px; }
.chip:hover { border-color: var(--blue-tag); background: var(--blue-soft); color: var(--blue); }

.ix-note { margin: 28px 0 0; padding: 14px 18px; font-size: 13px; line-height: 1.9; color: #3b4a56;
  background: var(--tip-soft); border: 1px solid var(--tip-line); border-radius: 3px; }

@media print { .tools, .ix-more, .topbar .right, .ix-hint { display: none; } }
@media (max-width: 720px) {
  .ix { padding: 0 12px 60px; }
  .ix article { padding: 24px 18px 30px; }
  .zrow { grid-template-columns: 58px 1fr; gap: 10px; }
  .zc { font-size: 22px; }
  .lrow { grid-template-columns: 1fr; }
  .lg { grid-column: 1; }
}
"""


def verify(data: dict) -> list[str]:
    """闸门：每个位置 chip 指向的节页必须真的在磁盘上。

    这一页的价值全在「点课名能到那一课」，链接错了就是死链；而 href 是按
    `<book>/<book>-<no 里 . 换 ->.html` 拼的，节号写成 4.r2 这种也要对。
    所以生成完逐条解析回文件系统验一遍，缺一个就非零退出。
    """
    base = OUT.parent
    bad = []
    for s in data["secs"]:
        if not (base / s["h"]).resolve().exists():
            b = data["books"][s["b"]]
            bad.append(f'{b["grade"]} {s["no"]} {s["t"]} → {s["h"]}')
    return bad


def main() -> int:
    data = build_data()
    css = (TPL / "section_page.css").read_text(encoding="utf-8") + \
          (TPL / "prim_section.css").read_text(encoding="utf-8") + EXTRA_CSS
    st = data["stat"]
    html = PAGE.replace("__CSS__", css)
    html = html.replace("__NCHAR__", str(st["chars"]))
    html = html.replace("__NREN__", str(st["ren"]))
    html = html.replace("__NXIE__", str(st["xie"]))
    html = html.replace("__NSEC__", str(st["secs"]))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = html.replace("__DATA__", payload)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"字词索引 → {OUT.relative_to(ROOT)}  "
          f"{st['chars']} 字 / 会认 {st['ren']} 点 / 会写 {st['xie']} 点 / {st['secs']} 节  "
          f"{OUT.stat().st_size / 1024:.0f} KB")

    bad = verify(data)
    if bad:
        print(f"闸门未过：{len(bad)} 处节页不存在")
        for line in bad[:12]:
            print("  ", line)
        return 1
    untitled = [s for s in data["secs"] if not s["t"]]
    print(f"闸门：{st['secs']} 条链接全部命中节页" +
          (f"；{len(untitled)} 节没有标题（复习课之类，位置里显示「复习」）" if untitled else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
