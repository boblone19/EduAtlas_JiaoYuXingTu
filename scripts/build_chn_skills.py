# -*- coding: utf-8 -*-
"""语文能力点页（课外专项）—— 把 chn_skill_framework.json 的 authored 渲染成静态页
   `output/web/prim/chn/skills.html`。

   这一页只放「我们补的」条目（src=author，D-705/D-706），不放教材 686 条；
   教材口径仍在 marble.html「语文」块（D-232/D-704）。分开放，是为了让读者一眼看出
   「教材本来有多少」与「我们补了多少」，而不是把它们混成一锅。

   数据来源只有两个文件，不抄第二份文案：
     · data/derived/chn/chn_skill_framework.json  的 authored[]（60 条，带讲义出处与页码）
     · data/derived/grade_age.json                的 books[]（册名：一年级上…六年级下）
   判定表（哪一讲挂哪个域）在 data/derived/chn/chn_addl_map.json，改那边即可，本脚本不认域。

   写盘一律 newline="\\n"（与全站 CSS/HTML 口径一致）。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FW = os.path.join(ROOT, "data", "derived", "chn", "chn_skill_framework.json")
GA = os.path.join(ROOT, "data", "derived", "grade_age.json")
OUT = os.path.join(ROOT, "output", "web", "prim", "chn", "skills.html")

# 只排小学 12 册；初中/高中没有 addl 讲义文本层，不硬凑
PRI = ["chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b", "chn-g3a", "chn-g3b",
       "chn-g4a", "chn-g4b", "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b"]
# 初中已拆条的册（D-719 七上，D-720 余 5 册）：一册一段，段内按单元分块
JUN_SPLIT = ["chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b"]
ALLB = PRI + JUN_SPLIT
DOM_ORDER = ["Grammar & Punctuation", "Spelling & Word Study"]


def esc(s):
    return (str(s if s is not None else "")
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


CSS = """
/* 语文能力点页 · 只写本页独有的清单版式；颜色全部取 _base.css 的变量，不另写色号 */
.sk-wrap{max-width:1000px;margin:0 auto;padding:0 20px 70px}
.sk-top{border-bottom:1px solid var(--line);background:#fff}
.sk-top .in{max-width:1000px;margin:0 auto;padding:13px 20px;display:flex;justify-content:space-between;
  align-items:center;gap:14px;font-size:13.5px;color:var(--sub)}
.sk-top b{color:var(--ink);font-size:14px}
.sk-top a{color:var(--blue);text-decoration:none}
.sk-head{background:#fff;border:1px solid var(--line);border-radius:3px;padding:34px 42px 30px;margin-top:26px}
.sk-head h1{margin:0 0 6px;font-size:27px;line-height:1.45;letter-spacing:.01em}
.sk-head .kick{font-size:12.5px;color:var(--sub);letter-spacing:.06em;margin-bottom:10px}
.sk-head .lede{margin:10px 0 0;font-size:15.5px;line-height:1.95;color:#3a3a40}
.sk-chips{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 0}
.sk-chip{font-size:12.5px;padding:5px 12px;border-radius:999px;background:#f2f2f5;color:#4a4a52;border:1px solid #e6e6ec}
.sk-chip b{color:var(--ink)}
.sk-chip.warm{background:var(--warm-soft);border-color:var(--warm-tag);color:var(--warm-ink)}
.sk-chip.sum{background:var(--sum-soft);border-color:var(--sum-tag);color:var(--sum-ink)}
.sk-scope{margin:20px 0 0;padding:16px 20px;background:var(--tip-soft);border:1px solid var(--tip-line);
  border-radius:4px;font-size:14px;line-height:1.9;color:#2f3d4a}
.sk-scope b{color:var(--blue)}
.sk-filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:22px 0 0;font-size:13px}
.sk-filters .lb{color:var(--sub);margin-right:2px}
.sk-btn{font:inherit;font-size:13px;padding:6px 13px;border-radius:999px;border:1px solid #dedee6;
  background:#fff;color:#4a4a52;cursor:pointer}
.sk-btn:hover{border-color:#b9d3e6;color:var(--blue)}
.sk-btn.on{background:var(--blue);border-color:var(--blue);color:#fff}
.sk-sec{margin:30px 0 0}
.sk-sec>h2{font-size:19px;margin:0 0 4px;display:flex;align-items:baseline;gap:10px}
.sk-sec>h2 .n{font-size:13px;color:var(--sub);font-weight:400}
.sk-sec>p.note{margin:0 0 14px;font-size:13.5px;color:var(--sub);line-height:1.85}
.sk-book{margin:20px 0 0}
.sk-book>h3{margin:0 0 9px;font-size:15px;color:var(--ink);display:flex;align-items:baseline;gap:9px}
.sk-book>h3 .cnt{font-size:12.5px;color:var(--sub);font-weight:400}
.sk-item{display:grid;grid-template-columns:118px 1fr 128px;gap:14px;align-items:start;
  padding:11px 15px;border:1px solid var(--line);border-radius:3px;background:#fff;margin-bottom:7px}
.sk-item .lk{font-size:12.5px;color:var(--sub);line-height:1.7;padding-top:1px}
.sk-item .lk b{display:block;color:var(--ink);font-weight:600;font-size:12.5px;line-height:1.55}
.sk-item .bd .t{font-size:15px;line-height:1.6;color:var(--ink)}
.sk-item .bd .d{margin-top:3px;font-size:13px;line-height:1.8;color:#585860}
.sk-item .bd .d em{font-style:normal;color:var(--mute)}
.sk-item .rt{text-align:right;font-size:12px;color:var(--sub);line-height:1.7}
.sk-tag{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11.5px;border:1px solid}
.sk-tag.p{background:var(--blue-soft);border-color:var(--blue-tag);color:#0b4a86}
.sk-tag.c{background:var(--green-soft);border-color:var(--green-tag);color:var(--green-ink)}
.sk-tag.l{background:#f2f2f5;border-color:#e0e0e8;color:#4a4a52}
.sk-item.off{display:none}
/* 从节页「能力点 · 本课 N 条」跳进来时的聚焦条：说清现在只看哪一课，并给一键回全量 */
.sk-focus{display:flex;align-items:center;gap:10px;margin:0 0 16px;padding:10px 14px;
  border:1px solid #dbe1e6;border-left:3px solid #2e4b6b;border-radius:4px;background:#f4f7fa;
  font-family:"Microsoft YaHei",sans-serif;font-size:13.5px;color:#2b3a48;line-height:1.6}
.sk-focus b{font-weight:600}
.sk-focus .n{color:#46667d}
.sk-focus button{margin-left:auto;flex:none;font-family:"Microsoft YaHei",sans-serif;font-size:13px;
  font-weight:600;color:#2e4b6b;background:#fff;border:1px solid #cfd9e2;border-radius:3px;
  padding:4px 10px;cursor:pointer}
.sk-focus button:hover{border-color:#2e4b6b}
.sk-focus[hidden]{display:none}
.sk-book.off{display:none}
.sk-sec.off{display:none}
/* 初中六册一册一段、默认只展开七上：1116 条一屏读不完，先看册名与条数，要读再点开 */
.sk-body{margin:8px 0 0}
.sk-body>summary{cursor:pointer;list-style:none;font-size:13px;color:var(--blue);
  padding:3px 0 8px;user-select:none}
.sk-body>summary::-webkit-details-marker{display:none}
.sk-body>summary::before{content:"▸ ";font-size:11px}
.sk-body[open]>summary::before{content:"▾ "}
.sk-foot{margin:34px 0 0;padding:18px 22px;background:#fff;border:1px solid var(--line);border-radius:3px;
  font-size:13px;line-height:1.95;color:#55555e}
.sk-foot b{color:var(--ink)}
@media (max-width:760px){
  .sk-item{grid-template-columns:1fr;}
  .sk-item .rt{text-align:left}
  .sk-head{padding:24px 20px}
}
@media print{
  .sk-filters{display:none}
  .sk-top{display:none}
  .sk-body>summary{display:none}
  .sk-focus{display:none}
}
"""

JS = """
(function(){
  var btns = document.querySelectorAll('.sk-btn[data-k]');
  // 从节页「能力点 · 本课 N 条」跳进来时带 ?b=<册>&owner=<课/栏目>：只显示这一处，
  // 并在筛选区上方给一条聚焦说明（说清现在只看了哪一课，一键回全量）。
  var qp = typeof URLSearchParams === 'function' ? new URLSearchParams(location.search) : null;
  var st = {book:(qp && qp.get('b')) || 'all', dom:'all', type:'all',
            owner:(qp && qp.get('owner')) || 'all'};
  var focus = document.getElementById('skFocus');
  function apply(){
    var items = document.querySelectorAll('.sk-item');
    for (var i=0;i<items.length;i++){
      var it = items[i];
      var ok = (st.book==='all' || it.getAttribute('data-book')===st.book)
            && (st.dom==='all'  || it.getAttribute('data-dom')===st.dom)
            && (st.type==='all' || it.getAttribute('data-type')===st.type)
            && (st.owner==='all'|| it.getAttribute('data-owner')===st.owner);
      it.className = 'sk-item' + (ok?'':' off');
    }
    // 册标题与域块：块内一条都不显示就整块收起来
    var books = document.querySelectorAll('.sk-book');
    for (var j=0;j<books.length;j++){
      var shown = books[j].querySelectorAll('.sk-item:not(.off)').length;
      books[j].className = 'sk-book' + (shown?'':' off');
    }
    var secs = document.querySelectorAll('.sk-sec');
    for (var k=0;k<secs.length;k++){
      var s = secs[k];
      var any = s.querySelectorAll('.sk-item:not(.off)').length;
      s.className = 'sk-sec' + (any?'':' off');
    }
    // 折起的册：只要在筛就在该册范围内全部打开，筛回「全部」时恢复默认（只开 data-default 那册）
    setFolds(st.book!=='all' || st.dom!=='all' || st.type!=='all' || st.owner!=='all');
    if (focus){
      if (st.owner==='all'){ focus.hidden = true; }
      else {
        focus.hidden = false;
        document.getElementById('skFocusT').textContent = st.owner;
        document.getElementById('skFocusN').textContent =
          document.querySelectorAll('.sk-item:not(.off)').length + ' 条';
      }
    }
  }
  var folds = document.querySelectorAll('.sk-body');
  function setFolds(openAll){
    for (var f=0;f<folds.length;f++){
      folds[f].open = openAll || folds[f].getAttribute('data-default')==='1';
    }
  }
  // 打印时全部展开（summary 在打印样式里也藏掉），读完再恢复
  var keep = [];
  window.addEventListener('beforeprint', function(){
    keep = [];
    for (var f=0;f<folds.length;f++){ keep.push(folds[f].open); folds[f].open = true; }
  });
  window.addEventListener('afterprint', function(){
    for (var f=0;f<folds.length && f<keep.length;f++){ folds[f].open = keep[f]; }
  });
  for (var i=0;i<btns.length;i++){
    btns[i].addEventListener('click', function(){
      var k = this.getAttribute('data-k'), v = this.getAttribute('data-v');
      st[k] = v;
      // 手动点册/域/类型就退出「本课聚焦」，否则条目被 owner 卡住看起来像筛选失效
      if (k === 'book') st.owner = 'all';
      var same = document.querySelectorAll('.sk-btn[data-k="'+k+'"]');
      for (var n=0;n<same.length;n++) same[n].className = 'sk-btn' + (same[n]===this?' on':'');
      apply();
    });
  }
  function markBook(v){
    var bs = document.querySelectorAll('.sk-btn[data-k="book"]');
    for (var i=0;i<bs.length;i++){
      bs[i].className = 'sk-btn' + (bs[i].getAttribute('data-v')===v?' on':'');
    }
  }
  if (st.book !== 'all') markBook(st.book);
  apply();
  if (st.owner !== 'all'){
    // 落点直接给到这一课的第一条，不然跳过来还停在页首的册按钮区
    var first = document.querySelector('.sk-item:not(.off)');
    if (first) first.scrollIntoView({block:'center'});
  }
  var allBtn = document.getElementById('skFocusAll');
  if (allBtn) allBtn.addEventListener('click', function(){
    st.book = 'all'; st.owner = 'all';
    markBook('all');
    apply();
    window.scrollTo({top:0});
  });
})();
"""


def load():
    fw = json.load(open(FW, encoding="utf-8"))
    ga = {b["label"]: b for b in json.load(open(GA, encoding="utf-8"))["books"]}
    # label 反查：grade_age 里 label 是「一年级上」，册 id 是 chn-g1a → 按 li 对齐
    ga_books = json.load(open(GA, encoding="utf-8"))["books"]
    labels = {}
    for i, b in enumerate(ga_books):
        if i < len(ALLB):
            labels[ALLB[i]] = b["label"]
    return fw, labels


def main():
    fw, labels = load()
    authored = [a for a in fw["authored"] if a["book_id"] in PRI]
    types_cn = {k: (v.get("cn") or v.get("label") or k) if isinstance(v, dict) else k
                for k, v in (fw.get("types") or {}).items()}
    # types 里若是字符串定义，直接用兜底中文
    fallback = {"PROCEDURAL": "程序性", "CONCEPTUAL": "概念性", "LANGUAGE": "语言性",
                "META": "元认知", "REPRESENTATIONAL": "表征性"}
    tcn = lambda t: types_cn.get(t) or fallback.get(t, t)

    per_dom = {}
    per_book = {}
    for a in authored:
        per_dom[a["domain"]] = per_dom.get(a["domain"], 0) + 1
        per_book[a["book_id"]] = per_book.get(a["book_id"], 0) + 1
    n = len(authored)
    pending = (fw.get("meta") or {}).get("n_authored_pending") or 0

    # ---- 教材目标拆条（P1-B 第一批，D-716）：同一页里另起两段，来源与口径都跟作者条目分开 ----
    refined = [r for r in (fw.get("refined") or [])
               if r["book_id"] in PRI and r.get("origin") == "goal_split"]
    junior = [r for r in (fw.get("refined") or []) if r.get("origin") == "junior_split"]
    per_rd = {}
    for r in refined:
        per_rd[r["domain"]] = per_rd.get(r["domain"], 0) + 1
        per_book[r["book_id"]] = per_book.get(r["book_id"], 0) + 1
    n_ref = len(refined)
    for r in junior:
        per_book[r["book_id"]] = per_book.get(r["book_id"], 0) + 1
    n_jun = len(junior)
    n_total = n + n_ref + n_jun
    no_titles = (fw.get("meta") or {}).get("refined_no_titles") or []
    n_books = len([b for b in ALLB if per_book.get(b)])
    n_jun_units = len({r["unit"] for r in junior})

    # ---- 筛选条 ----
    f_book = ['<button type="button" class="sk-btn on" data-k="book" data-v="all">全部册</button>']
    for b in ALLB:
        if not per_book.get(b):
            continue
        f_book.append('<button type="button" class="sk-btn" data-k="book" data-v="%s">%s<em style="font-style:normal;'
                      'color:inherit;opacity:.62"> %d</em></button>' % (b, esc(labels[b]), per_book[b]))
    f_dom = ['<button type="button" class="sk-btn on" data-k="dom" data-v="all">全部</button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Grammar &amp; Punctuation">语法与标点</button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Spelling &amp; Word Study">字形与词语</button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Reading Comprehension">阅读理解<em style="font-style:normal;opacity:.62"> 拆条</em></button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Phonics &amp; Word Reading">字词认读<em style="font-style:normal;opacity:.62"> 拆条</em></button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Writing Composition">写作</button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Speaking &amp; Listening">口语交际</button>',
             '<button type="button" class="sk-btn" data-k="dom" data-v="Vocabulary">词语积累</button>']
    f_type = ['<button type="button" class="sk-btn on" data-k="type" data-v="all">全部</button>',
              '<button type="button" class="sk-btn" data-k="type" data-v="CONCEPTUAL">概念性</button>',
              '<button type="button" class="sk-btn" data-k="type" data-v="PROCEDURAL">程序性</button>',
              '<button type="button" class="sk-btn" data-k="type" data-v="LANGUAGE">语言性</button>',
              '<button type="button" class="sk-btn" data-k="type" data-v="REPRESENTATIONAL">表征性</button>',
              '<button type="button" class="sk-btn" data-k="type" data-v="META">元认知</button>']

    # ---- 条目列表：域 → 册 → 讲次 ----
    secs = []
    for dom in DOM_ORDER:
        rows = [a for a in authored if a["domain"] == dom]
        if not rows:
            continue
        dom_cn = rows[0]["domain_cn"]
        note = ("标点、句式、病句、修辞、关联词这些「语文园地 · 词句段运用」里的东西。"
                if dom == "Grammar & Punctuation" else
                "形近字、同音字、查字法、量词与词语的用法——教材把它们并进识字与写字，这里单独列成条目。")
        books_html = []
        for b in PRI:
            items = [a for a in rows if a["book_id"] == b]
            if not items:
                continue
            lis = []
            for a in sorted(items, key=lambda x: x["anchor"]["no"]):
                d = esc(a.get("desc") or "").replace("；", "<br>")
                if not d:
                    d = '<em>（讲义第 1 页无编号目标句，待补）</em>'
                tag = ('p' if a["type"] == "PROCEDURAL" else "c")
                ev = a.get("evidence") or {}
                fname = esc(ev.get("file") or "")   # 全名只进 title，右栏放短标签，长文件名会挤成三行
                src = esc(ev.get("doc") or "讲义")
                lis.append(
                    '<div class="sk-item" data-book="%s" data-dom="%s" data-type="%s">'
                    '<div class="lk"><b>第 %d 讲</b>p%d</div>'
                    '<div class="bd"><div class="t">%s</div><div class="d">%s</div></div>'
                    '<div class="rt" title="%s"><span class="sk-tag %s">%s</span><br>%s</div>'
                    '</div>' % (b, dom, a["type"], a["anchor"]["no"], ev.get("pdf_page") or 1,
                                esc(a["text"]), d, fname, tag, esc(tcn(a["type"])), src))
            books_html.append('<div class="sk-book"><h3>%s<span class="cnt">%d 条</span></h3>%s</div>'
                              % (esc(labels[b]), len(items), "".join(lis)))
        secs.append('<div class="sk-sec" data-dom="%s"><h2>%s<span class="n">%d 条</span></h2>'
                    '<p class="note">%s</p>%s</div>' % (dom, dom_cn, len(rows), note, "".join(books_html)))

    # ---- 拆条两段：来源是教材单元目标本身（不是讲义），左栏放单元名、右栏标「教材目标」 ----
    for dom in ("Reading Comprehension", "Phonics & Word Reading"):
        rows = [r for r in refined if r["domain"] == dom]
        if not rows:
            continue
        dom_cn = rows[0]["domain_cn"]
        note = ("教材单元目标那句「学习《…》，正确、流利地朗读，读准生字新词」里有两个动作，"
                "这一半是「朗读」，归阅读理解。篇目超过 3 篇的缩成「等 N 篇」，书名全串挂在悬停里。"
                if dom == "Reading Comprehension" else
                "同一句里的另一半「读准生字新词」——教材把朗读和读准写在一句话里，整句原来只算一条"
                "阅读目标；拆出来它才对得上「字词认读」这个域。")
        books_html = []
        for b in PRI:
            items = [r for r in rows if r["book_id"] == b]
            if not items:
                continue
            lis = []
            for r in sorted(items, key=lambda x: (x["unit"], x["id"])):
                tag = "p" if r["type"] == "PROCEDURAL" else "l"
                lis.append(
                    '<div class="sk-item" data-book="%s" data-dom="%s" data-type="%s">'
                    '<div class="lk"><b>%s</b>%s</div>'
                    '<div class="bd"><div class="t">%s</div></div>'
                    '<div class="rt" title="%s"><span class="sk-tag %s">%s</span><br>教材目标</div>'
                    '</div>' % (b, dom, r["type"], esc(r.get("unit_name") or ""), esc(labels[b]),
                                esc(r["text"]), esc(r.get("titles") or ""), tag, esc(tcn(r["type"]))))
            books_html.append('<div class="sk-book"><h3>%s<span class="cnt">%d 条</span></h3>%s</div>'
                              % (esc(labels[b]), len(items), "".join(lis)))
        secs.append('<div class="sk-sec" data-dom="%s"><h2>%s<span class="n">%d 条 · 教材拆条</span></h2>'
                    '<p class="note">%s</p>%s</div>' % (dom, dom_cn, len(rows), note, "".join(books_html)))


    # ---- 初中拆条（D-719 七上 / D-720 余 5 册）：一册一段，段内按单元分块；一篇课文能切出 5–8 条 ----
    for bj in JUN_SPLIT:
        rows_b = [r for r in junior if r["book_id"] == bj]
        if not rows_b:
            continue
        units_html = []
        for u in sorted({r["unit"] for r in rows_b}):
            rows_u = [r for r in rows_b if r["unit"] == u]
            lis, seen = [], []
            for r in rows_u:
                if r["owner"] not in seen:
                    seen.append(r["owner"])
            for ow in seen:
                for r in sorted([x for x in rows_u if x["owner"] == ow],
                                key=lambda x: x["id"]):
                    tag = {"PROCEDURAL": "p", "CONCEPTUAL": "c", "LANGUAGE": "l",
                           "META": "m", "REPRESENTATIONAL": "r"}.get(r["type"], "c")
                    lis.append(
                        '<div class="sk-item" data-book="%(b)s" data-dom="%(d)s" data-type="%(t)s" ''data-owner="%(ow)s">'
                        '<div class="lk" title="%(ow)s"><b>%(own)s</b>%(col)s</div>'
                        '<div class="bd"><div class="t">%(txt)s</div></div>'
                        '<div class="rt" title="教材第 %(pg)d 页"><span class="sk-tag %(tg)s">%(tc)s</span>'
                        '<br>%(dc)s</div></div>'
                        % {"b": r["book_id"], "d": r["domain"], "t": r["type"],
                           "ow": esc(r["owner"]), "own": esc(r["owner"]),
                           "col": esc(r["col"]), "txt": esc(r["text"]),
                           "pg": r["anchor"].get("page") or 0, "tg": tag,
                           "tc": esc(tcn(r["type"])), "dc": esc(r["domain_cn"])})
            units_html.append('<div class="sk-book"><h3>%s<span class="cnt">%d 条 · %d 课 / 栏目</span></h3>%s</div>'
                              % (esc(rows_u[0]["unit_name"]), len(rows_u), len(seen), "".join(lis)))
        n_cols = len({(r["anchor"].get("page"), r["col"]) for r in rows_b})
        first = (bj == JUN_SPLIT[0])
        # 首册写全套说明；其余册同一套口径，只留一句，免得五段同样的长注释把屏占满
        if first:
            note = ('%s（2024 统编版）的课后栏目逐题切开：<b>预习</b>按 ◎ 分条，'
                    '<b>思考·探究·积累</b>（九年级起分「思考探究 / 积累拓展」两栏）按一、二、三……分条，'
                    '<b>读读写写</b>是一栏一条（词表在 PDF 里是楷体图、没有文字层，整栏落「字形与词语」，'
                    '知识卡标题写进文本），单元末的<b>阅读综合实践 / 写作 / 专题学习活动 / 综合性学习</b>'
                    '按活动分条；活动·探究单元按任务一 / 二 / 三分条。合起来 %d 条，跨 %d 个单元、%d 处栏目，'
                    '与同一册「一条栏目一个锚点」的读法互为粗细两种。整本书阅读、名著导读、课外古诗词诵读'
                    '三栏是导读与诗词原文，不产条目。'
                    % (esc(labels[bj]), len(rows_b), len({r["unit"] for r in rows_b}), n_cols))
        else:
            note = ('%s同一套口径（预习按 ◎ 分条、思考·探究·积累与「思考探究 / 积累拓展」按序分条、'
                    '读读写写一栏一条、单元末活动按活动分条、活动·探究单元按任务分条）：合起来 %d 条，'
                    '跨 %d 个单元、%d 处栏目；导读与诗词原文三栏不产条目。'
                    % (esc(labels[bj]), len(rows_b), len({r["unit"] for r in rows_b}), n_cols))
        secs.append('<div class="sk-sec" data-book="%s"><h2>教材拆条 · %s'
                    '<span class="n">%d 条 · 教材拆条</span></h2>'
                    '<p class="note">%s</p>'
                    '<details class="sk-body"%s><summary>展开本册 %d 条</summary>%s</details></div>'
                    % (bj, esc(labels[bj]), len(rows_b), note,
                       (' open data-default="1"' if first else ''), len(rows_b),
                       "".join(units_html)))

    body = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>语文能力点 · 教材拆条 + 课外专项 · 小学 12 册 + 初中 6 册</title>
<link rel="stylesheet" href="_base.css">
<style>%(css)s</style>
</head>
<body>
<div class="sk-top"><div class="in"><b>语文 · 能力点</b>
<span><a href="../../index.html#books-chn">← 返回首页 · 语文册表</a> ｜ <a href="chars.html">字词索引</a></span></div></div>
<div class="sk-wrap">
<div class="sk-head">
<div class="kick">对照 ④ 的补短板与拆条 · D-705 / D-706 / D-716 / D-719 / D-720</div>
<h1>语文能力点</h1>
<p class="lede">这一页四类条目，来源不同、分开排：<b>教材拆条</b> %(n_ref)d 条，是小学单元目标那句
「学习《…》，正确、流利地朗读，读准生字新词」拆成朗读、读准两个动作；<b>初中拆条</b> %(n_jun)d 条，
是初中六册的课后栏目（预习 / 思考·探究·积累 / 读读写写 / 阅读综合实践 / 写作 …）逐题切开，一册一段；
<b>课外专项</b> %(n_auth)d 条，是课外专项讲义的一讲一个能力点，只补教材不单列条目的<b>语法与标点</b>、
<b>字形与词语</b>。教材口径的 686 条仍在
<a href="../../../marble.html" style="color:var(--blue)">对照页的语文块</a>，几样分开记，不混成一锅。</p>
<div class="sk-chips">
<span class="sk-chip">共 <b>%(n_total)d</b> 条</span>
<span class="sk-chip">教材拆条 <b>%(n_ref)d</b></span>
<span class="sk-chip">初中拆条 <b>%(n_jun)d</b></span>
<span class="sk-chip warm">语法与标点 <b>%(n_g)d</b></span>
<span class="sk-chip sum">字形与词语 <b>%(n_s)d</b></span>
<span class="sk-chip">覆盖 <b>%(n_books)d</b> 册</span>
</div>
<div class="sk-scope"><b>口径六条</b>：<b>①</b> 教材这两处不单列条目——语法散在「语文园地 · 词句段运用」，
字形融进识字与写字表，所以教材口径只有 2 条 / 0 条，不是没教。<b>②</b> 课外专项补的是<b>条目</b>，不是课时：
一讲配一条，讲次号就是出处。<b>③</b> 标题是讲义原题的清洗版，目标句取自讲义第 1 页的「1. … 2. …」，
机械抽取、未逐条润色；抽不到的标「待补」。<b>④</b> 每条都带讲义文件名与页号，可回原 PDF 核对。
<b>⑤</b> 拆条只把教材把原句读细，不新增教材没有的要求；原句仍按 686 条口径计，所以拆条单独列、不并入教材数。
<b>⑥</b> 初中拆条的文本是版面行机械抽取，个别条目（提示语被版面切成两段、注释栏混进正文）还带毛刺，
按「教材第 N 页」可回原页核对；半句被版面切断的已在末尾标「…」。</div>
<div class="sk-focus" id="skFocus" hidden>
<b>正在看：<span id="skFocusT"></span></b><span class="n">（<span id="skFocusN"></span> · 只显示这一处）</span>
<button type="button" id="skFocusAll">看全部 %(n_total)d 条</button></div>
<div class="sk-filters"><span class="lb">册</span>%(f_book)s</div>
<div class="sk-filters"><span class="lb">域</span>%(f_dom)s <span class="lb" style="margin-left:14px">类型</span>%(f_type)s</div>
%(secs)s
<div class="sk-foot"><b>还缺的</b>：五上、五下、六上、六下四册的讲义文本层还没入库，那四册共 13 条（语法 8 / 字形 5）
本轮未列入，等文本层提交后重跑本页即自动补上。%(no_titles)s<br>
<b>数据</b>：<code>data/derived/chn/chn_skill_framework.json</code> 的 <code>authored</code>（%(n_auth)d 条，带讲义出处）
与 <code>refined</code>（%(n_ref)d 条来自小学单元目标 + %(n_jun)d 条来自初中六册课后栏目）＋ <code>data/derived/grade_age.json</code>（册名）；
判定表 <code>data/derived/chn/chn_addl_map.json</code>。生成脚本 <code>scripts/build_chn_skills.py</code>。
教材 686 条的域对照见 <a href="../../../marble.html" style="color:var(--blue)">marble.html 语文块</a>。</div>
</div>
<script>%(js)s</script>
</body>
</html>
""" % {
        "css": CSS, "js": JS,
        "n_total": n_total, "n_auth": n, "n_ref": n_ref, "n_jun": n_jun, "n_books": n_books,
        "n_g": per_dom.get("Grammar & Punctuation", 0),
        "n_s": per_dom.get("Spelling & Word Study", 0),
        "f_book": "".join(f_book), "f_dom": "".join(f_dom), "f_type": "".join(f_type),
        "secs": "".join(secs),
        "no_titles": ("另 %d 条（%s）目标句里的书名在源数据里是空的，拆不出篇目，先挂着。"
                      % (len(no_titles), "、".join(x["unit"] for x in no_titles))) if no_titles else "",
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)

    # ---------------------------- 闸门 ----------------------------
    errs = []
    if n != len([a for a in fw["authored"]]):
        errs.append("条目数与 framework 的 authored 不等：%d" % n)
    n_exp = len([d for d in DOM_ORDER if per_dom.get(d)]) + \
            len([d for d in ("Reading Comprehension", "Phonics & Word Reading") if per_rd.get(d)]) + \
            len([b for b in JUN_SPLIT if any(r["book_id"] == b for r in junior)])
    if len(secs) != n_exp:
        errs.append("域块数不对：%d" % len(secs))
    if n_ref + n_jun != len(fw.get("refined") or []):
        errs.append("拆条数 %d+%d 与 framework 的 refined %d 不等"
                    % (n_ref, n_jun, len(fw.get("refined") or [])))
    for r in refined:
        if not r.get("text"):
            errs.append("拆条空文本：%s" % r.get("id"))
        if r["book_id"] not in labels:
            errs.append("拆条册没有册名：%s" % r["book_id"])
        if not r.get("from"):
            errs.append("拆条缺 from：%s" % r.get("id"))
    for a in authored:
        if not a.get("text"):
            errs.append("空标题：%s" % a["id"])
        if a["book_id"] not in labels:
            errs.append("册不在小学 12 册里：%s" % a["book_id"])
    if "<script src" in body or "http://" in body or "https://" in body:
        errs.append("出现外链")
    if errs:
        for e in errs[:10]:
            print("  ✗", e)
        raise SystemExit("闸门不过：%d 条" % len(errs))

    print("写出 %s（%.1f KB）" % (OUT.replace(ROOT + os.sep, ""), os.path.getsize(OUT) / 1024.0))
    print("  条目 %d（语法 %d / 字形 %d）+ 小学拆条 %d + 初中拆条 %d · 覆盖 %d 册 · 待补 %d 条" %
          (n, per_dom.get("Grammar & Punctuation", 0), per_dom.get("Spelling & Word Study", 0),
           n_ref, n_jun, n_books, pending))


if __name__ == "__main__":
    main()
