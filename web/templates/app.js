/* 语文学习乐园 · 活动层（纯网页，数据全部内联，双击即可用，无需服务器） */
(function () {
  "use strict";

  var D = window.__DATA__ || {};
  /* 单元图谱块（D-328）：跟 map3d-pair 星团卡里的「先会 / 解锁」同一份数据
     （data/derived/unit_graph_block.json，由 build_unit_graph_block.py 从 clean 图现算）。 */
  var UGRAPH = (function () {
    var s = document.getElementById('ugraph');
    try { return s ? JSON.parse(s.textContent) : {}; } catch (e) { return {}; }
  })();
  var TYPE_LABEL = {
    read_char: "会认字",
    write_char: "会写字",
    pinyin_letter: "拼音字母",
    pinyin_syllable: "音节拼读",
    text: "朗读",
    skill: "方法",
    culture: "文化",
    orientation: "入学教育",
    literacy: "识字",
    pinyin: "汉语拼音",
    reading: "阅读",
    appendix: "附录"
  };
  var TYPE_COLOR = {
    read_char: "#47a889",
    write_char: "#5b8def",
    pinyin_letter: "#f2a03d",
    pinyin_syllable: "#f2a03d",
    text: "#9b7ede",
    skill: "#e2707a",
    culture: "#8a9a5b"
  };
  var TONE_TABLE = { a: "āáǎà", o: "ōóǒò", e: "ēéěè", i: "īíǐì", u: "ūúǔù", ü: "ǖǘǚǜ" };
  var TONE_NAME = ["一声", "二声", "三声", "四声"];

  function $(sel, root) { return (root || document).querySelector(sel); }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /* 难度星标：★ 实心＝难度，☆ 空心＝没到那儿。知识扩展卡（D-273）与内容拓展讲（D-274）
     共用这一套画法，不各写一份，免得两处星星数法不一样。 */
  function starChip(n, cls) {
    var s = el("span", "star-chip" + (cls ? " " + cls : ""),
      new Array(n + 1).join("★") + new Array(6 - n).join("☆"));
    s.title = "难度自评 " + n + " / 5（1 星最好懂）";
    return s;
  }
  function deTone(s) {
    var map = {};
    Object.keys(TONE_TABLE).forEach(function (base) {
      Array.from(TONE_TABLE[base]).forEach(function (v, i) { map[v] = [base, i]; });
    });
    return map[s] || null;
  }
  /* 同一音节的其他三个声调，用于「辨调」干扰项 */
  function otherTones(py) {
    for (var i = 0; i < py.length; i++) {
      var hit = deTone(py.charAt(i));
      if (hit) {
        var base = hit[0], idx = hit[1];
        return Array.from(TONE_TABLE[base])
          .filter(function (_, k) { return k !== idx; })
          .map(function (v) { return py.slice(0, i) + v + py.slice(i + 1); });
      }
    }
    return [];
  }

  /* ============================ 错题本 ============================ */
  var _pyPool = null;
  var _paintBadge = null;

  function pinyinPool() {
    if (_pyPool) return _pyPool;
    var set = {};
    Object.keys(D.lessons || {}).forEach(function (k) {
      (((D.lessons[k] || {}).knowledge || {}).points || []).forEach(function (p) {
        if (p.pinyin) set[p.pinyin] = 1;
      });
    });
    _pyPool = Object.keys(set);
    return _pyPool;
  }

  /* 重练时的四个选项：同音节的另三个声调为主，不够再从整册读音里取 */
  function makeCharOptions(item) {
    var opts = otherTones(item.answer);
    if (opts.length < 3) {
      shuffle(pinyinPool()).some(function (py) {
        if (py !== item.answer && opts.indexOf(py) < 0) opts.push(py);
        return opts.length >= 3;
      });
    }
    return shuffle([item.answer].concat(opts.slice(0, 3)));
  }

  function openWrongBook() {
    if (!window.WrongBook) return;
    WrongBook.openPanel({
      subject: "chn",
      book: D.bookId,
      title: "错题本 · " + (D.bookName || ""),
      ask: function (it) { return it.kind === "课外专项" ? "这道题选哪个？" : "这个字念什么？"; },
      makeOptions: function (it) {
        // 课外专项的题面是句子，造不出干扰项，重练时用当初存下来的那几个
        if (it.opts && it.opts.length) {
          var o = [String(it.answer)];
          it.opts.forEach(function (x) { if (o.indexOf(x) < 0) o.push(x); });
          if (o.length > 1) return shuffle(o);
        }
        return it.kind === "同音字" ? makeHomoOptions(it) : makeCharOptions(it);
      },
      bigSubject: true,
      jumpHref: function (r) {
        /* 专项的 ref 是讲号（addl-g1b-13），讲现在长在宿主课的「拓展」里，要换算一下 */
        var f = /^addl-/.test(r.ref || "") ? findAddl(r.ref) : null;
        if (f) return "index.html?l=" + encodeURIComponent(f.host) + "&tab=addl";
        return "index.html?l=" + encodeURIComponent(r.ref) + "&tab=game";
      }
    });
  }

  function mountWrongBook() {
    var slot = document.getElementById("wb-slot");
    if (!slot || !window.WrongBook) return;
    _paintBadge = WrongBook.badge(slot, {
      subject: "chn", book: D.bookId, onClick: openWrongBook
    }).paint;
  }

  function noteWrong(q, mine, content) {
    if (!window.WrongBook) return;
    WrongBook.add({
      subject: "chn", book: D.bookId, ref: content.lesson_id || "",
      kind: q.kind, prompt: q.prompt, answer: q.answer, mine: mine,
      page: (content.source_pages || {}).printed_start || null
    });
    if (_paintBadge) _paintBadge();
  }

  /* 错题本重练：同音字题得拿回当初那几个同音字，才能还原「真的要分清楚」的选择。
     按题面回查本册的题目；查不到（跨册的旧错题）就只留答案和你当时选的那个。 */
  function makeHomoOptions(it) {
    var lessons = D.lessons || {};
    for (var k in lessons) {
      var arr = lessons[k].homo || [];
      for (var j = 0; j < arr.length; j++) {
        var h = arr[j];
        var p = h.w.slice(0, h.i) + "□" + h.w.slice(h.i + 1) + "（" + h.py + "）";
        if (p === it.prompt) return h.o.slice();
      }
    }
    return [it.answer, it.mine];
  }

  /* ============================ 左栏：课时目录 ============================ */
  function renderStats() {
    var stats = D.stats || {};
    var box = $("#stats");
    if (!box) return;
    /* D-275：术语统一「课时」；知识点是内部颗粒，不对外展示（页头 / 左栏 / 课头
       三处一起撤掉，免得一处有一处没有） */
    [
      [stats.lessons, "课时"],
      [stats.read_char_unique, "会认字"],
      [stats.write_char_unique, "会写字"]
    ].forEach(function (pair) {
      var s = el("div", "stat");
      s.appendChild(el("b", null, pair[0]));
      s.appendChild(el("i", null, pair[1]));
      box.appendChild(s);
    });
  }

  /* 左栏按单元分组列课。一册 43–49 课要能一屏扫完，所以每行只放课名 + 一行小字，
     不堆「知识点 / 扩展」这些细节——它们在右栏标题下面还有一次。
     课外专项（非教材）跟着主单元排在同一段末尾，挂「课外」小标，不混进「N 课」的计数。
     单元默认收拢，只露「单元名 · N 课」一行；当前这一课所在的单元自动展开，
     点单元头开合。一册 12 个单元全摊开要滑三屏，收起来一屏就能看完这册有哪几个单元。
     D-258：展开/收拢这套行为搬进了 sidenav.js（六科共用一份），这里只负责备料。 */
  function renderSide(curId) {
    var host = $("#units");
    if (!host) return;
    var items = [];
    /* 总表放在最上面：左栏一屏只有十几行，顺着单元翻要滑三屏才看得到第 8 讲，
       家长想知道「这册一共几讲」时得有一行能点。 */
    if (D.addl && D.addl.index) {
      items.push({
        t: "item", id: "addl-index", no: "总表",
        label: "课外专项 " + D.addl.count + " 讲",
        meta: "非教材 · 一次看全这册装在哪儿",
        cls: "addl aidx"
      });
    }
    D.units.forEach(function (u) {
      var lessons = u.lessons.map(function (id) { return D.index[id]; }).filter(Boolean);
      if (!lessons.length) return;
      /* D-284：组头带上单元 id——点单元名进「整个单元」那一页（想一想按单元看） */
      items.push({ t: "head", id: u.unit_id, label: (u.name || u.unit_id), count: lessons.length + " 课时" });
      lessons.forEach(function (l, i) {
        var s = D.index[l.lesson_id] || {};
        /* D-265 / D-274：专项不占左栏一行，只在宿主课后面挂小签；
           D-285：知识扩展也独立成页签了，同样挂一个小签（另一个色），
           扫一遍目录就知道这册哪几课还配了卡。两个都有就并排两个签。 */
        var tags = [];
        /* 左栏的签数直接数页签那份数据（D.lessons[…].extras），不另取索引里的汇总数——
           两处各算一次迟早会不一样，右栏写「知识扩展 9」、左栏写 8 的事故不要再犯 */
        var nExt = ((D.lessons[l.lesson_id] || {}).extras || []).length;
        if (s.addl) tags.push({ text: "内容拓展" + (s.addl > 1 ? " " + s.addl : ""), cls: "tag-addl" });
        if (nExt) tags.push({ text: "知识扩展" + (nExt > 1 ? " " + nExt : ""), cls: "tag-ext" });
        items.push({
          t: "item", id: l.lesson_id, no: String(i + 1), label: l.title,
          meta: TYPE_LABEL[l.type] || l.type,
          tag: tags,
          cls: (s.addl ? "has-addl " : "") + (nExt ? "has-ext" : "")
        });
      });
    });
    SideNav.render(host, {
      mode: "switch",
      current: curId,
      items: items,
      note: "点单元名（比如「第一单元·识字」）看整个单元的知识树，点右侧课时数只开合目录。"
        + ((D.addl && D.addl.count)
          ? "带绿色「内容拓展」小签的课，右栏多一个「内容拓展」页签：那是课外专项 " + D.addl.count + " 讲，"
            + "不是教材内容，挂在这一课讲得上的那处（课后题 / 园地 / 习作），不混进「N 课」的计数。"
          : ""),
      onPick: function (id) { goLesson(id); },
      onHead: function (uid) { goUnit(uid); }
    });
  }

  function goLesson(id, tab) {
    if (!D.lessons[id]) return;
    curLesson = id;
    curUnit = "";
    document.body.classList.remove("unit-mode");
    if (tab) curTab = tab;
    /* 换课就把别的单元收回去，只开这一课所在的组：左栏不会越点越长，
       目标课也一定在可见的那一段里（它自己被藏起来时 scrollIntoView 是哑的）。
       D-258：这组动作交给 sidenav.js，六科同一份实现。 */
    if (window.SideNav) SideNav.setCurrent(id, { scroll: true });
    renderLesson();
    showTab(curTab);
    // 换了课但视口还停在上一课的中段，人会以为没反应——把右栏顶回来
    var st = document.querySelector(".lesson-stage");
    if (st) {
      var r = st.getBoundingClientRect();
      if (r.top < 0) window.scrollTo(0, window.scrollY + r.top - 12);
    }
    var url = location.pathname + "?l=" + encodeURIComponent(id) + "&tab=" + curTab;
    try { history.replaceState(null, "", url); } catch (e) { /* file:// 下可能被拒，忽略 */ }
  }

  /* ============================ 单元页（D-284） ============================ */
  /* 用户口径：「想一想」是按单元来的——把本单元所有课时的知识结构并成一棵树，
     点左栏的单元名就看整单元；课时页不再单独放一份。 */
  function unitOf(uid) {
    return (D.units || []).filter(function (u) { return u.unit_id === uid; })[0] || null;
  }

  function goUnit(uid) {
    var u = unitOf(uid);
    if (!u) return;
    curUnit = uid;
    curLesson = "";
    if (window.SideNav) SideNav.setCurrent(uid, { scroll: false });
    renderUnit(u);
    document.body.classList.add("unit-mode");
    Array.prototype.forEach.call(document.querySelectorAll("#lesson .panel"), function (p) {
      p.classList.toggle("on", p.dataset.panel === "map");
    });
    var st = document.querySelector(".lesson-stage");
    if (st) {
      var r = st.getBoundingClientRect();
      if (r.top < 0) window.scrollTo(0, window.scrollY + r.top - 12);
    }
    var url = location.pathname + "?u=" + encodeURIComponent(uid);
    try { history.replaceState(null, "", url); } catch (e) { /* file:// 下可能被拒，忽略 */ }
  }

  /* 一个单元里各课的知识点并起来：会认 / 会写 / 拼音按「字（音）」去重，
     其余的按课时留（同一句「朗读课文」在六课里都出现，合并反而看不出是哪一课要做的）。 */
  function uniqPoints(packs, type) {
    var out = [], seen = {};
    packs.forEach(function (p) {
      ((p.knowledge || {}).points || []).forEach(function (pt) {
        if (pt.type !== type) return;
        var key = type === "pinyin_letter" ? (pt.label + "|" + ((pt.tones || []).join(""))) : pt.label;
        if (seen[key]) {
          if (!seen[key].pinyin && pt.pinyin) seen[key].pinyin = pt.pinyin;
          return;
        }
        seen[key] = { label: pt.label, pinyin: pt.pinyin || "", tones: pt.tones || [] };
        out.push(seen[key]);
      });
    });
    return out;
  }

  function renderUnit(u) {
    var packs = (u.lessons || []).map(function (id) { return D.lessons[id]; }).filter(Boolean);
    var pages = packs.map(function (p) { return (p.content || {}).source_pages; }).filter(Boolean);
    var p0 = 0, p1 = 0;
    if (pages.length) {
      p0 = Math.min.apply(null, pages.map(function (x) { return x.printed_start; }));
      p1 = Math.max.apply(null, pages.map(function (x) { return x.printed_end; }));
    }
    $("#l-title").textContent = u.name || u.unit_id;
    var bits = [packs.length + " 课时 · 印刷页 " + p0 + "–" + p1];
    $("#l-sub").textContent = bits.join(" · ");
    document.title = (u.name || u.unit_id) + " · " + D.bookName;
    renderLines(u);

    ["game", "map", "explore", "homo", "addl"].forEach(function (t) {
      var p = $("#panel-" + t);
      if (p) p.innerHTML = "";
    });
    renderUnitMap($("#panel-map"), u, packs);
  }

  function renderUnitMap(panel, u, packs) {
    var branches = [];

    /* 单元级的原文（单元编排 / 教材要求）：这几条一单元共用，课时页不再重复，
       放在这里正好——进单元先看「这一单元要做什么」。 */
    var goals = u.goals || [];
    var els = goals.filter(function (g) { return g.type === "element"; });
    var rest = goals.filter(function (g) { return g.type !== "element"; });
    if (els.length) {
      branches.push({
        label: "教材要求", color: "var(--sun)",
        children: els.map(function (g) {
          return { full: g.text, note: g.page ? "单元扉页 p" + g.page : "单元扉页" };
        })
      });
    }
    if (rest.length) {
      branches.push({
        label: "单元编排", color: "var(--olive)",
        children: rest.map(function (g) {
          return { full: g.text, note: g.page ? "p" + g.page : "" };
        })
      });
    }

    var reads = uniqPoints(packs, "read_char");
    if (reads.length) {
      branches.push({
        label: "会认字", color: "var(--grass)", strip: true,
        children: reads.map(function (p) { return { ch: p.label, pinyin: p.pinyin }; })
      });
    }
    var writes = uniqPoints(packs, "write_char");
    if (writes.length) {
      branches.push({
        label: "会写字", color: "var(--sky)", strip: true,
        children: writes.map(function (p) { return { ch: p.label, pinyin: p.pinyin }; })
      });
    }
    var py = uniqPoints(packs, "pinyin_letter");
    if (py.length) {
      branches.push({
        label: "拼音", color: "var(--sun)",
        children: py.map(function (p) {
          return { full: p.label, sub: p.tones.length ? "四声：" + p.tones.join(" ") : "本单元字母" };
        })
      });
    }

    /* 按课时留的两类：每条前面挂课时号，读得出「这是第几课要做的」 */
    function byLesson(type, label, color, subOf) {
      var kids = [];
      packs.forEach(function (p) {
        var order = u.lessons.indexOf((p.content || {}).lesson_id);
        var title = (p.content || {}).title || "";
        ((p.knowledge || {}).points || []).forEach(function (pt) {
          if (pt.type !== type) return;
          /* 抽取时有些 culture 点就是把课文名抄了一遍，叶子上已经有「1. 我是中国人」，
             再来一行「我是中国人」纯属复读（入学教育那几课全是这样） */
          if (!pt.from && title && sameText(pt.label, title)) return;
          kids.push({
            full: pt.label + (pt.from && !sameText(pt.from, pt.label) ? "：" + pt.from : ""),
            note: (order + 1) + ". " + title,
            sub: subOf ? subOf(pt) : ""
          });
        });
      });
      if (kids.length) branches.push({ label: label, color: color, children: kids });
    }
    byLesson("text", "我能做到", "var(--berry)", function (pt) {
      return pt.chars ? "全文 " + pt.chars + " 字" : "";
    });
    byLesson("skill", "学方法", "var(--berry)");
    byLesson("culture", "小知识", "var(--olive)");

    /* 课时清单：树里也留一条入口，点课名直接进那一课（左栏收着的时候不用先展开） */
    if (packs.length) {
      branches.push({
        label: "本单元课时", color: "var(--muted)",
        children: u.lessons.map(function (id, i) {
          var l = D.index[id] || {};
          return { full: (i + 1) + " " + (l.title || id), sub: TYPE_LABEL[l.type] || "", go: id };
        })
      });
    }

    if (!branches.length) {
      panel.appendChild(el("p", "empty", "这个单元还没有可展示的内容。"));
      return;
    }
    panel.appendChild(buildTree(u.name || u.unit_id, branches));
    /* 教材单元扉页常印一句「认识 28 个生字，会写 18 个字」，那是只算课文的；
       这里按课时条目合计（语文园地这类栏目也算），两个数本来就会差几个。
       差着就必须说出来，否则同一页上两个数字打架。 */
    var claimR = 0, claimW = 0;
    rest.concat(els).forEach(function (g) {
      var s = g.text || "";
      var mr = /认识[^0-9]{0,6}(\d+)\s*个/.exec(s), mw = /会写[^0-9]{0,6}(\d+)\s*个/.exec(s);
      if (mr && !claimR) claimR = +mr[1];
      if (mw && !claimW) claimW = +mw[1];
    });
    var gaps = [];
    if (claimR && reads.length && claimR !== reads.length) gaps.push("会认 " + reads.length + " 字（扉页写 " + claimR + " 个）");
    if (claimW && writes.length && claimW !== writes.length) gaps.push("会写 " + writes.length + " 字（扉页写 " + claimW + " 个）");
    var tail = "这棵树把本单元 " + packs.length + " 个课时并成一棵：会认字 / 会写字 / 拼音按字合计（同一课内重复的只算一次），" +
      "「我能做到 / 学方法 / 小知识」按课时留，每条前面写着是第几课。" +
      "想看某一课要读的原文，点「本单元课时」里的课名。";
    if (gaps.length) {
      tail += "数字口径不同：这里是按课时条目合计（含语文园地这类栏目）——" + gaps.join("、") +
        "；扉页那句只算课文，所以会比这里少几个。";
    }
    panel.appendChild(el("div", "empty", tail));

    /* 这一团在图上的位置（D-328）：最后放，先让读者看完本单元，再告诉他前后是谁。
       数据来自 unit_graph_block.json，页面不重算；没有就整块不出现。 */
    var gb = graphBlock(u);
    if (gb) panel.appendChild(gb);
  }

  /* 单元图谱块：先会 / 解锁 两行，每条给「哪一册 · 哪个单元」+ 硬软 + 一句因果；
     补点（教材没有单独课时的）收进折叠行，只报名字。 */
  function graphBlock(u) {
    var g = UGRAPH[u.unit_id];
    if (!g) return null;
    var box = el("div", "ug");
    var head = el("div", "ug-h");
    head.appendChild(el("b", null, "这一团在知识图谱里"));
    var bits = [g.n + " 个知识点"];
    if (g.inUnit) bits.push("团内 " + g.inUnit + " 条先修边");
    if (g.cp.length) bits.push("先会 " + g.cp.length + " 团");
    if (g.co.length) bits.push("解锁 " + g.co.length + " 团");
    head.appendChild(el("span", "ug-n", bits.join(" · ")));
    var go = el("a", "ug-go", "在星系图里看");
    go.href = "../../map3d-pair.html";
    head.appendChild(go);
    box.appendChild(head);

    function item(x) {
      var it = el("div", "ug-i" + (x.w >= 2 ? " hard" : ""));
      var t = el("div", "ug-t");
      t.appendChild(el("span", "ug-b", x.bk));
      t.appendChild(el("span", "ug-u", x.un || x.uid));
      t.appendChild(el("span", "ug-w", x.w >= 2 ? "硬" : "软"));
      if (x.n > 1) t.appendChild(el("span", "ug-c", x.n + " 条"));
      it.appendChild(t);
      if (x.why) it.appendChild(el("div", "ug-why", x.why));
      return it;
    }
    function row(k, list, empty) {
      var r = el("div", "ug-r");
      r.appendChild(el("span", "ug-k", k));
      var w = el("div", "ug-l");
      if (list.length) list.forEach(function (x) { w.appendChild(item(x)); });
      else w.appendChild(el("div", "ug-empty", empty));
      r.appendChild(w);
      return r;
    }
    box.appendChild(row("先会", g.cp, "它本身就是一条线的起点：这一团没有上游门槛。"));
    box.appendChild(row("解锁", g.co, "这一团是收口：往后没有单元直接靠它站住。"));
    if (g.supNames && g.supNames.length) {
      var det = el("details", "ug-sup");
      det.appendChild(el("summary", null, "另有 " + g.supNames.length + " 个点只在图上（教材没有单独课时）"));
      g.supNames.forEach(function (n) { det.appendChild(el("div", "ug-sup-i", n)); });
      box.appendChild(det);
    }
    return box;
  }

  /* ============================ 课时页 ============================ */
  function currentLessonId() {
    var m = /[?&]l=([^&]+)/.exec(location.search);
    return m ? decodeURIComponent(m[1]) : (D.lessonOrder || [])[0];
  }
  function currentTab() {
    var m = /[?&]tab=([^&]+)/.exec(location.search);
    var t = m ? m[1] : "explore";
    return ["explore", "map", "game", "homo", "ex", "addl"].indexOf(t) >= 0 ? t : "explore";
  }
  /* D-284：「?u=单元」是单元页（整单元想一想），「?l=课时」是课时页 */
  function currentUnitId() {
    var m = /[?&]u=([^&]+)/.exec(location.search);
    return m ? decodeURIComponent(m[1]) : "";
  }
  var curLesson = "", curTab = "explore", curUnit = "";
  /* 从总表 / 错题本 / 旧链接跳进来时，先记下要定位的那一讲，等宿主课渲染完再滚过去 */
  var pendingAddl = "";

  /* ============================ 右栏：当前这一课 ============================ */
  /* 单元能力线：这一单元的语文要素落在哪条线上、是全六年第几次、前后在哪一册 */
  function renderLines(unit) {
    var box = $("#l-lines");
    if (!box) return;
    var recs = (unit && unit.lines) || [];
    box.innerHTML = "";
    if (!recs.length) { box.hidden = true; return; }
    box.hidden = false;

    function chip(o) {
      var a = document.createElement("a");
      a.className = "clgo";
      a.href = o.l ? "../" + o.bid + "/index.html?l=" + encodeURIComponent(o.l)
                   : "../" + o.bid + "/index.html";
      a.textContent = o.b + o.u;
      a.title = (o.n || "") + (o.p ? "（印刷页 " + o.p + "）" : "");
      return a;
    }

    recs.forEach(function (r) {
      var row = el("div", "clrow");
      row.appendChild(el("span", "clname", r.line));
      row.appendChild(el("span", "clpos", "第 " + r.pos + "/" + r.total + " 次"));
      [["上次", r.prev], ["下次", r.next]].forEach(function (pair) {
        row.appendChild(el("span", "clk", pair[0]));
        if (!pair[1] || !pair[1].length) {
          row.appendChild(el("em", "clend", pair[0] === "上次" ? "第一次" : "最后一次"));
          return;
        }
        pair[1].slice(0, 2).forEach(function (o, i) {
          if (i) row.appendChild(el("span", "clsep", "、"));
          row.appendChild(chip(o));
        });
      });
      box.appendChild(row);
    });
  }

  function renderLesson() {
    var id = curLesson;
    var pack = D.lessons[id];
    var host = $("#lesson");
    if (!pack) {
      host.innerHTML = '<p class="empty">没有找到这节课的数据：' + id + '</p>';
      return;
    }
    if (pack.addlIndex) { renderAddlIndex(); return; }
    document.body.classList.remove("unit-mode");
    setTabs("book");
    var content = pack.content, knowledge = pack.knowledge;

    $("#l-title").textContent = content.title;
    var bits = [content.unit,
                "印刷页 " + content.source_pages.printed_start + "–" + content.source_pages.printed_end];
    /* D-285：这里原来还写「知识卡 N」。卡数已经写在「知识扩展 N」那个页签上，
       同一个数不在课头再说一遍；「知识卡」这个叫法也一并撤掉，全站只叫「知识扩展」。 */
    $("#l-sub").textContent = bits.join(" · ");
    document.title = content.title + " · " + D.bookName;

    ["game", "map", "explore", "homo", "addl", "ex"].forEach(function (t) {
      var p = $("#panel-" + t);
      if (p) p.innerHTML = "";
    });

    var unit = (D.units || []).filter(function (u) { return u.unit_id === knowledge.unit_id; })[0];
    var goals = unit ? unit.goals : [];
    renderLines(unit);

    renderGame($("#panel-game"), content, knowledge);
    /* D-284：课时页不再放「想一想」——那棵树按单元来（点左栏单元名看整单元） */
    renderExplore($("#panel-explore"), content, knowledge, goals);

    /* D-285：知识扩展从学一学的末段独立成页签，和「内容拓展」一个待遇——
       左栏那一课也挂小签，扫目录就知道哪几课还配了卡。 */
    var extras = pack.extras || [];
    var exTab = document.querySelector('#l-tabs button[data-tab="ex"]');
    if (exTab) {
      exTab.hidden = !extras.length;
      exTab.textContent = extras.length > 1 ? "知识扩展 " + extras.length : "知识扩展";
      if (!extras.length && curTab === "ex") curTab = "explore";
    }
    if (extras.length) renderExtras($("#panel-ex"), extras);

    // 「辨一辨」只有词语表里配得出同音字的课才有；没题的课直接把页签藏掉
    var homoTab = document.querySelector('#l-tabs button[data-tab="homo"]');
    var homos = pack.homo || [];
    if (homos.length && homoTab) {
      homoTab.hidden = false;
      renderHomo($("#panel-homo"), content, homos);
    } else if (homoTab) {
      homoTab.hidden = true;
      if (curTab === "homo") curTab = "explore";
    }

    /* 内容拓展（D-265 / D-274）：专项挂在这一课的「内容拓展」页签里。没有配专项的课，页签直接藏掉。
       一页挂几讲就写几个数（《棉花姑娘》挂 2 讲），点进来先看到两条，不点开也能扫。 */
    var attach = pack.addlAttach || [];
    var addlTab = document.querySelector('#l-tabs button[data-tab="addl"]');
    if (addlTab) {
      addlTab.hidden = !attach.length;
      addlTab.textContent = attach.length > 1 ? "内容拓展 " + attach.length : "内容拓展";
      if (!attach.length && curTab === "addl") curTab = "explore";
    }
    if (attach.length) renderAttach($("#panel-addl"), attach, content);
  }

  function showTab(tab) {
    var tabs = ["explore", "map", "game", "homo", "ex", "addl"];
    if (tabs.indexOf(tab) < 0) tab = "explore";
    // 页签被藏起来时（这一课没同音字 / 没专项）不许停在那个态上
    var btn = document.querySelector('#l-tabs button[data-tab="' + tab + '"]');
    if (btn && btn.hidden) tab = "explore";
    curTab = tab;
    Array.prototype.forEach.call(document.querySelectorAll("#l-tabs button"), function (b) {
      b.classList.toggle("on", b.dataset.tab === tab);
    });
    Array.prototype.forEach.call(document.querySelectorAll("#lesson .panel"), function (p) {
      p.classList.toggle("on", p.dataset.panel === tab);
    });
    var url = location.pathname + "?l=" + encodeURIComponent(curLesson) + "&tab=" + tab;
    try { history.replaceState(null, "", url); } catch (e) { /* file:// 下可能被拒，忽略 */ }
  }

  /* ---------------- 玩一玩：认字辨调 ---------------- */
  function buildQuestions(content, knowledge) {
    var chars = [], seen = {};
    knowledge.points.forEach(function (p) {
      if (p.type !== "read_char" && p.type !== "write_char") return;
      if (!p.pinyin || seen[p.label]) return;
      seen[p.label] = 1;
      chars.push({ ch: p.label, py: p.pinyin, ref: p.pinyin_source === "dict" });
    });
    var taught = chars.filter(function (c) { return !c.ref; });
    var pool = shuffle(taught).concat(shuffle(chars.filter(function (c) { return c.ref; })));

    var qs = pool.slice(0, Math.min(8, pool.length)).map(function (c) {
      var distract = otherTones(c.py);
      var others = shuffle(pool.filter(function (o) { return o.py !== c.py; }));
      for (var i = 0; i < others.length && distract.length < 3; i++) {
        if (distract.indexOf(others[i].py) < 0) distract.push(others[i].py);
      }
      var options = shuffle([c.py].concat(distract.slice(0, 3)));
      return { kind: "char", prompt: c.ch, ask: "这个字念什么？", answer: c.py, options: options, ref: c.ref };
    });

    if (!qs.length) {
      knowledge.points.forEach(function (p) {
        if (p.type !== "pinyin_letter" || !p.tones || p.tones.length !== 4) return;
        var idx = Math.floor(Math.random() * 4);
        qs.push({
          kind: "tone",
          prompt: p.label,
          ask: "哪个是「" + p.label + "」的" + TONE_NAME[idx] + "？",
          answer: p.tones[idx],
          options: shuffle(p.tones.slice()),
          ref: false
        });
      });
      qs = shuffle(qs).slice(0, 8);
    }
    return qs;
  }

  function renderGame(panel, content, knowledge) {
    var qs = buildQuestions(content, knowledge);
    if (!qs.length) {
      panel.appendChild(el("div", "empty",
        "这节课只有拼音字母，字母认读需要听声音，M2 暂不做语音题。" +
        "可以先点左边这一课的单元名，看整个单元的知识树，或在左边换一节有生字的课。"));
      return;
    }

    var bar = el("div", "game-bar");
    var counter = el("span");
    var prog = el("div", "progress");
    var fill = el("i");
    prog.appendChild(fill);
    var score = el("span");
    var streak = el("span");
    bar.appendChild(counter); bar.appendChild(prog); bar.appendChild(score); bar.appendChild(streak);
    panel.appendChild(bar);

    var stage = el("div", "stage");
    panel.appendChild(stage);

    var state = { i: 0, ok: 0, streak: 0, best: 0, wrong: [] };

    function paintBar() {
      counter.innerHTML = "第 <b>" + Math.min(state.i + 1, qs.length) + "</b> / " + qs.length + " 题";
      fill.style.width = (state.i / qs.length * 100) + "%";
      score.innerHTML = "答对 <b>" + state.ok + "</b>";
      streak.innerHTML = state.streak > 1 ? "连对 <b>" + state.streak + "</b> 🔥" : "";
    }

    function next() {
      if (state.i >= qs.length) return finish();
      var q = qs[state.i];
      paintBar();
      stage.innerHTML = "";
      stage.appendChild(el("div", "ask", q.ask));
      stage.appendChild(el("div", "subject" + (q.kind === "tone" ? " py" : ""), q.prompt));
      stage.appendChild(el("div", "hint", q.ref ? "这个字的注音来自字典（教材未标注），供参考" : ""));

      var opts = el("div", "options");
      var locked = false;
      q.options.forEach(function (o) {
        var b = el("button", "opt", o);
        b.addEventListener("click", function () {
          if (locked) return;
          locked = true;
          var right = o === q.answer;
          b.classList.add(right ? "right" : "wrong");
          Array.prototype.forEach.call(opts.children, function (x) {
            x.disabled = true;
            if (x.textContent === q.answer) x.classList.add("right");
            else if (x !== b) x.classList.add("dim");
          });
          if (right) {
            state.ok++; state.streak++;
            state.best = Math.max(state.best, state.streak);
          } else {
            state.streak = 0;
            state.wrong.push({ q: q.prompt, answer: q.answer, mine: o });
            noteWrong(q, o, content);
          }
          paintBar();
          setTimeout(function () { state.i++; next(); }, right ? 620 : 1100);
        });
        opts.appendChild(b);
      });
      stage.appendChild(opts);
    }

    function finish() {
      var rate = state.ok / qs.length;
      var stars = rate >= 0.9 ? 3 : rate >= 0.7 ? 2 : 1;
      fill.style.width = "100%";
      stage.innerHTML = "";
      var box = el("div", "result");
      box.appendChild(el("div", "stars", "★".repeat(stars) + "☆".repeat(3 - stars)));
      box.appendChild(el("h2", null, stars === 3 ? "太棒了！" : stars === 2 ? "不错，再练一遍" : "慢慢来，多读几遍"));
      box.appendChild(el("p", null, "答对 " + state.ok + " / " + qs.length + " 题 · 最高连对 " + state.best));

      if (state.wrong.length) {
        var recap = el("div", "recap");
        recap.appendChild(el("div", null, "看一看这几题："));
        state.wrong.forEach(function (w) {
          var row = el("div");
          row.innerHTML = "<b>" + w.q + "</b><span class='ok'>" + w.answer + "</span>" +
            " <span>（你选了 " + w.mine + "）</span>";
          recap.appendChild(row);
        });
        box.appendChild(recap);
      }

      var again = el("button", "big-btn", "再来一次");
      again.addEventListener("click", function () {
        state = { i: 0, ok: 0, streak: 0, best: 0, wrong: [] };
        qs = buildQuestions(content, knowledge);
        next();
      });
      box.appendChild(again);
      /* D-284：课时页没有「想一想」页签了，这颗按钮改成进它所属的单元页 */
      var toMap = el("button", "big-btn ghost", "看本单元知识树");
      toMap.addEventListener("click", function () {
        goUnit((D.index[content.lesson_id] || {}).unit_id || knowledge.unit_id);
      });
      box.appendChild(toMap);
      stage.appendChild(box);
    }

    next();
  }

  /* ---------------- 辨一辨：同音字选字 ----------------
     词来自书末词语表、音来自书末字表（scripts/gen_homophone.py）：读完整个词、
     认准那个音，再从几个「读音一样、写法不一样」的字里挑一个。 */
  function renderHomo(panel, content, items) {
    if (!items || !items.length) {
      panel.appendChild(el("div", "empty",
        "这节课的词语表里没有能配上同音字的词。可以点「玩一玩」练认字辨调。"));
      return;
    }

    var bar = el("div", "game-bar");
    var counter = el("span");
    var prog = el("div", "progress");
    var fill = el("i");
    prog.appendChild(fill);
    var score = el("span");
    bar.appendChild(counter); bar.appendChild(prog); bar.appendChild(score);
    panel.appendChild(bar);

    var stage = el("div", "stage");
    panel.appendChild(stage);
    var ask = el("div", "homo-ask",
      "这个词里少了一个字。方框上标着它的读音，该写哪一个？");
    panel.insertBefore(ask, stage);

    var state = { i: 0, ok: 0, qs: [] };

    function pick() {
      var pool = shuffle(items.slice());
      return pool.slice(0, Math.min(8, pool.length));
    }

    function paintBar() {
      counter.innerHTML = "第 <b>" + Math.min(state.i + 1, state.qs.length) + "</b> / " + state.qs.length + " 题";
      fill.style.width = (state.i / state.qs.length * 100) + "%";
      score.innerHTML = "答对 <b>" + state.ok + "</b>";
    }

    function next() {
      if (state.i >= state.qs.length) return finish();
      var q = state.qs[state.i];
      paintBar();
      stage.innerHTML = "";

      /* 词条：一个字一个字排，缺的那个位置是一个虚线框，框上方标拼音 */
      var word = el("div", "homo-word");
      for (var k = 0; k < q.w.length; k++) {
        if (k === q.i) {
          var box = el("span", "homo-box");
          box.appendChild(el("em", null, q.py));
          box.appendChild(el("i", null, ""));
          word.appendChild(box);
        } else {
          word.appendChild(el("span", null, q.w[k]));
        }
      }
      stage.appendChild(word);
      var tip = el("div", "homo-tip", "读一读，把这个字填进方框");
      stage.appendChild(tip);

      var boxEl = word.querySelector(".homo-box i");
      var opts = el("div", "options homo-opts");
      var locked = false;
      shuffle(q.o.slice()).forEach(function (o) {
        var b = el("button", "opt", o);
        b.addEventListener("click", function () {
          if (locked) return;
          locked = true;
          var right = o === q.a;
          b.classList.add(right ? "right" : "wrong");
          Array.prototype.forEach.call(opts.children, function (x) {
            x.disabled = true;
            if (x.textContent === q.a) x.classList.add("right");
            else if (x !== b) x.classList.add("dim");
          });
          boxEl.textContent = q.a;
          box.classList.add(right ? "right" : "wrong");
          tip.textContent = "整词是「" + q.w + "」";
          if (right) {
            state.ok++;
          } else {
            noteWrong({
              kind: "同音字",
              prompt: q.w.slice(0, q.i) + "□" + q.w.slice(q.i + 1) + "（" + q.py + "）",
              answer: q.a
            }, o, content);
          }
          paintBar();
          setTimeout(function () { state.i++; next(); }, right ? 620 : 1200);
        });
        opts.appendChild(b);
      });
      stage.appendChild(opts);
    }

    function finish() {
      var rate = state.ok / state.qs.length;
      var stars = rate >= 0.9 ? 3 : rate >= 0.7 ? 2 : 1;
      fill.style.width = "100%";
      ask.hidden = true;
      stage.innerHTML = "";
      var box = el("div", "result");
      box.appendChild(el("div", "stars", "★".repeat(stars) + "☆".repeat(3 - stars)));
      box.appendChild(el("h2", null,
        stars === 3 ? "全对了！" : stars === 2 ? "不错，再练一遍" : "慢慢来，多读几遍"));
      box.appendChild(el("p", null, "答对 " + state.ok + " / " + state.qs.length + " 题"));
      var again = el("button", "big-btn", "再来一轮");
      again.addEventListener("click", function () {
        state = { i: 0, ok: 0, qs: [] };
        state.qs = pick();
        ask.hidden = false;
        next();
      });
      box.appendChild(again);
      stage.appendChild(box);
    }

    state.qs = pick();
    next();
  }

  /* 一棵树只有一个根（本课标题），根下是若干带色的类目，类目下才是条目。
     类目的颜色只写在 --c 上，边框和文字共用，不重复写色值。 */
  /* 抽取时有些点的 label 和 from 是同一句话（「朗读课文」vs「朗读课文。」），
     拼起来会变成「朗读课文：朗读课文。」。比之前先去掉标点和空白。 */
  function sameText(a, b) {
    function norm(s) { return String(s || "").replace(/[\s。．.；;，,、！!？?：:]/g, ""); }
    return norm(a) === norm(b);
  }

  function buildTree(title, branches) {
    var wrap = el("div", "tree");
    var root = el("ul", "map");
    var rootLi = el("li");
    rootLi.appendChild(el("span", "bub root", title));

    var level1 = el("ul");
    branches.forEach(function (b) {
      var li = el("li");
      var head = el("span", "bub br", b.label);
      head.style.setProperty("--c", b.color);
      head.appendChild(el("i", null, b.children.length + " 项"));
      li.appendChild(head);

      if (b.strip) {
        var chips = el("div", "chips");
        b.children.forEach(function (c) {
          var one = el("span", "ch");
          one.appendChild(el("b", null, c.ch));
          if (c.pinyin) one.appendChild(el("em", null, c.pinyin));
          chips.appendChild(one);
        });
        li.appendChild(chips);
      } else {
        var kids = el("ul");
        b.children.forEach(function (c) {
          var k = el("li");
          var leaf = el("span", "bub leaf");
          if (c.note) leaf.appendChild(el("small", null, c.note + " "));
          leaf.appendChild(document.createTextNode(c.full));
          if (c.sub) leaf.appendChild(el("em", null, c.sub));
          /* 叶子上带 id 的可以点（现在只有专项「按能力线」那棵树用），点了开它宿主课的「拓展」 */
          if (c.id) {
            leaf.className = "bub leaf go";
            leaf.title = "打开这一讲（在它挂的那一课里）";
            leaf.onclick = function () { goAddl(c.id); };
          }
          /* D-284：单元树里的课时叶，点课名进那一课 */
          if (c.go) {
            leaf.className = "bub leaf go";
            leaf.title = "打开这一课";
            leaf.onclick = function () { goLesson(c.go, "explore"); };
          }
          k.appendChild(leaf);
          kids.appendChild(k);
        });
        li.appendChild(kids);
      }
      level1.appendChild(li);
    });

    rootLi.appendChild(level1);
    root.appendChild(rootLi);
    wrap.appendChild(root);
    return wrap;
  }

  /* ---------------- 课外专项（非教材，挂在宿主课的「拓展」页签里） ---------------- */
  /* 两种页签形态：book=教材课（有专项时多一个「拓展」，数量写在标签上）、index=册级总表。
     D-265 之前讲是独立伪课（讲一讲 / 想一想 / 练一练），现在整讲搬进宿主课的「拓展」，
     一个页面里既有课文也有专项，专项那节自带「练一练」与「方法树」，不再另开页。 */
  function setTabs(mode, hasQuiz, hasMap) {
    var isIndex = mode === "index";
    var exp = document.querySelector('#l-tabs button[data-tab="explore"]');
    if (exp) exp.textContent = isIndex ? "总表" : "学一学";
    var game = document.querySelector('#l-tabs button[data-tab="game"]');
    if (game) {
      game.textContent = "玩一玩";
      game.hidden = isIndex;
    }
    var map = document.querySelector('#l-tabs button[data-tab="map"]');
    /* D-284：想一想按单元来，课时页没有这个页签（点左栏单元名看整单元） */
    if (map) map.hidden = true;
    if (isIndex) {
      ["homo", "addl", "ex"].forEach(function (k) {
        var b = document.querySelector('#l-tabs button[data-tab="' + k + '"]');
        if (b) b.hidden = true;
      });
    }
  }

  function addlOrigin(t) {
    var o = t.origin || {}, bits = [];
    var pp = o.pdf_pages || [];
    if (o.doc && pp.length) bits.push(o.doc + " p" + (pp.length > 1 ? pp[0] + "–" + pp[pp.length - 1] : pp[0]));
    if (o.manual_pages) bits.push("通关手册 " + o.manual_pages.length + " 页");
    return bits.join(" · ");
  }

  /* 内容拓展的 A4 练习纸文件名（build_addl_print.py 生成，一册一份）。
     拼出来而不是写死成静态链接：linkcheck 会把 JS 里的静态 href 值当链接查，
     而只有配了内容拓展的册才有这个文件。 */
  var PRINT_PAGE = "addl-print" + ".html";

  /* 册级总表：一页把「这册有几讲、分别挂在哪一课、每讲几题」摊平。
     左栏已经不再有「讲N」行（D-265），家长想看全貌只能靠这一页；
     每行点进去是那一讲的宿主课 + 它的「拓展」页签，并滚到那一节。 */
  function renderAddlIndex() {
    curTab = "explore";
    setTabs("index");
    var meta = D.addl || {}, ix = meta.index || {}, groups = ix.groups || [];
    /* 教材里没有对应单元的那些讲单独成组（unit_id 为 __none__），不占「挂在 N 个单元」里的 N */
    var unitGroups = groups.filter(function (g) { return g.unit_id !== "__none__"; });
    var freeGroups = groups.filter(function (g) { return g.unit_id === "__none__"; });
    var freeN = 0;
    freeGroups.forEach(function (g) { freeN += g.topics.length; });
    $("#l-title").textContent = "课外专项 · 总表";
    $("#l-sub").textContent = [
      "非教材 · 本册 " + meta.count + " 讲",
      "判分题 " + (ix.quiz || 0) + " 道",
      "挂在 " + unitGroups.length + " 个单元" + (freeN ? " · 另有 " + freeN + " 讲教材里没有对应单元" : "")
    ].join(" · ");
    document.title = "课外专项总表 · " + D.bookName;

    ["game", "map", "explore", "homo"].forEach(function (k) {
      var p = $("#panel-" + k);
      if (p) p.innerHTML = "";
    });
    var lines = $("#l-lines");
    if (lines) { lines.hidden = true; lines.innerHTML = ""; }

    var panel = $("#panel-explore");
    var banner = el("div", "addl-banner");
    banner.appendChild(el("b", null, "课外专项总表"));
    banner.appendChild(el("span", null,
      "这一册的专项不是教材内容，也不单独成课：每一讲都挂在教材里点得到它的那一课（课后题 / 园地 / 习作），"
      + "右栏那一课多一个「内容拓展」页签，讲方法 → 当场判分 → 做错的进错题本。这里把 " + (meta.count || 0) + " 讲一次看全。"
      + (freeN ? "教材里确实没有对应单元的 " + freeN + " 讲单列在最后一组，点开就在这页读。" : "")));
    var pBook = el("a", "addl-print-lnk", "打印整册练习纸 · A4（每讲一页题 + 一页答案）→");
    pBook.href = PRINT_PAGE;
    pBook.target = "_blank";
    pBook.rel = "noopener";
    banner.appendChild(pBook);
    panel.appendChild(banner);

    /* 两种看法：按单元（挂点在左栏长什么样）／按能力线（这一册每条线各练了几讲）。
       讲的数据全在 groups 里，按线看不用让 build 再算一份，JS 现摊即可。 */
    var topics = [];
    groups.forEach(function (g) {
      g.topics.forEach(function (t) { topics.push({ t: t, unit: g.name }); });
    });
    var view = /[?&]view=line\b/.test(location.search) ? "line" : "unit";
    var seg = el("div", "aidx-seg");
    [["unit", "按单元"], ["line", "按能力线"]].forEach(function (p) {
      var b = el("button", view === p[0] ? "on" : "", p[1]);
      b.onclick = function () {
        if (view === p[0]) return;
        view = p[0];
        Array.prototype.forEach.call(seg.children, function (x) { x.classList.toggle("on", x === b); });
        keepView(view);
        drawBody();
      };
      seg.appendChild(b);
    });
    panel.appendChild(seg);
    var body = el("div", "aidx-body");
    panel.appendChild(body);

    function keepView(v) {
      try {
        history.replaceState(null, "", location.pathname + "?l=addl-index" + (v === "line" ? "&view=line" : ""));
      } catch (e) { /* file:// 下可能被拒，忽略 */ }
    }

    function drawBody() {
      body.innerHTML = "";
      if (view === "line") drawByLine(); else drawByUnit();
    }

    function drawByUnit() {
      /* 胶囊只在「按单元」这一版出现：按能力线那版整页就是这六条，再来一排重复 */
      if ((ix.lines || []).length) {
        body.appendChild(sectionTitle(ix.lines.length + " 条能力线", "按讲义讲序归的类，和教材的「语文要素」不是一套编号；切到「按能力线」看每条线各练几讲"));
        var lbox = el("div", "aidx-lines");
        ix.lines.forEach(function (ln) {
          var n = 0;
          groups.forEach(function (g) {
            g.topics.forEach(function (t) { if (t.line === ln) n++; });
          });
          var chip = el("span", "aidx-line");
          chip.appendChild(el("b", null, ln));
          chip.appendChild(el("i", null, n + " 讲"));
          lbox.appendChild(chip);
        });
        body.appendChild(lbox);
      }

      groups.forEach(function (g) {
        var head = el("div", "aidx-uhead");
        head.appendChild(el("span", "n", g.name));
        head.appendChild(el("em", null, g.topics.length + " 讲"));
        body.appendChild(head);
        var list = el("div", "aidx-list");
        g.topics.forEach(function (t) {
          var row = el("button", "aidx-row");
          row.appendChild(el("span", "no", "讲" + t.no));
          var mid = el("span", "mid");
          mid.appendChild(el("b", null, t.title));
          var bits = [t.line, addlBandTxt(t.band)];
          if (t.anchor) bits.push("挂《" + t.anchor + "》" + (t.page ? " p" + t.page : "") + " 的「内容拓展」");
          mid.appendChild(el("em", null, bits.join(" · ")));
          row.appendChild(mid);
          if (t.star) row.appendChild(starChip(t.star));
          row.appendChild(el("span", "cnt", "讲义题 " + t.drills + " · 判分 " + t.quiz));
          row.onclick = function () {
            /* 教材里没有对应单元的讲没有宿主课（host 为空），全文就渲染在这一页最后那一组里：
               点行是「滚到它」而不是「换课」，否则 renderLesson 会把总表再画一遍。 */
            if (!t.host) { showFree(t.id); } else { goAddl(t.id); }
          };
          list.appendChild(row);
        });
        body.appendChild(list);
      });

      /* 没挂的单元一次说清，省得家长在左栏找不到时以为漏了 */
      var hung = {};
      groups.forEach(function (g) { hung[g.unit_id] = 1; });
      var blanks = (D.units || []).filter(function (u) {
        if (hung[u.unit_id]) return false;
        if (!u.name || String(u.name).indexOf("附录") === 0) return false;
        return (u.lessons || []).length > 0;
      });
      if (blanks.length) {
        body.appendChild(sectionTitle("没挂专项的单元", blanks.length + " 个 · 说清为什么"));
        var box = el("div", "aidx-blank");
        blanks.forEach(function (u) {
          var row = el("div", "brow");
          row.appendChild(el("b", null, u.name || u.unit_id));
          row.appendChild(el("span", null,
            (meta.empty_units || {})[u.unit_id]
            || "这一单元以识字、写字和习惯养成为主，讲义里没有非它不可的锚点，不硬挂。"));
          box.appendChild(row);
        });
        body.appendChild(box);
      }

      /* 教材里没有对应单元的讲：全文直接排在这一页，不硬挂某一课（也没有那一课的右栏位置）。
         点上面那一组的行就滚到这里，读法、判分、错题本、打印和挂了单元的一样。 */
      freeGroups.forEach(function (g) {
        var fh = el("div", "aidx-uhead");
        fh.appendChild(el("span", "n", g.name));
        fh.appendChild(el("em", null, g.topics.length + " 讲"));
        body.appendChild(fh);
        body.appendChild(el("p", "empty",
          "这几讲在这一册教材里找不到「非它不可」的锚点——课后题、课文原句、园地练习里都没有它的落点，"
          + "所以不硬挂某一课。全文就排在这里，读法、判分、错题本和挂了单元的讲一样。"));
        g.topics.forEach(function (t) {
          var f = findAddl(t.id);
          if (f) body.appendChild(addlSection(f.topic));
        });
      });
    }

    function showFree(id) {
      var box = document.getElementById("addl-" + id);
      if (!box) return;
      var top = box.getBoundingClientRect().top + window.scrollY - 14;
      window.scrollTo(0, top);
      box.classList.add("flash");
      setTimeout(function () { box.classList.remove("flash"); }, 1600);
    }

    /* 按能力线：一册摊成 N 条枝，叶是讲，点叶子进它挂的那一课的「拓展」。
       同一讲只出现在主挂的那条线上，所以各枝加起来正好是本册讲数。 */
    function drawByLine() {
      var colors = ["var(--sun)", "var(--olive)", "var(--grape)", "var(--grass)", "var(--sky)", "var(--berry)"];
      var branches = [];
      (ix.lines || []).forEach(function (ln, i) {
        var ts = topics.filter(function (x) { return x.t.line === ln; })
          .sort(function (a, b) { return a.t.no - b.t.no; });
        if (!ts.length) return;
        branches.push({
          label: ln, color: colors[i % colors.length],
          children: ts.map(function (x) {
            return {
              full: "讲" + x.t.no + " " + x.t.title,
              sub: "讲义 " + x.t.drills + " · 判分 " + x.t.quiz,
              note: String(x.unit || "").replace(/·.*$/, ""),
              id: x.t.id
            };
          })
        });
      });
      body.appendChild(el("div", "addl-mapnote",
        "这一册 " + topics.length + " 讲按能力线摊平：枝是一条线，叶是一讲，点叶子打开它挂的那一课的「内容拓展」并定位到这一讲。"
        + "同一讲只出现在它主挂的那条线上，其余用到的地方写在那一讲的「教材里用得上它」里。"));
      if (!branches.length) {
        body.appendChild(el("p", "empty", "这一册还没有能力线。"));
        return;
      }
      body.appendChild(buildTree("本册专项 " + topics.length + " 讲", branches));
    }

    drawBody();
    if (meta.note) panel.appendChild(el("div", "empty", meta.note));
  }

  /* 内容拓展页签里的一节（一讲）。整讲内容都在这里，不再另开一页：
     头是讲名、出处与难度星，下面是「为什么挂在这一课 → 要做到 → 方法 → 词语库 → 易错 → 讲义上的题 → 锚点」，
     末尾两个按钮把「练一练」和「方法树」就地展开，不切页签、不换页。 */
  /* 板块名：基 / 阅 / 作 三科一套说法，不按二元猜 */
  function addlBandTxt(b) {
    return b === "阅" ? "阅读方法" : (b === "作" ? "习作" : "基础知识");
  }

  function addlSection(t) {
    var sec = el("section", "addl-sec");
    sec.id = "addl-" + t.id;
    var head = el("div", "addl-sechead");
    head.appendChild(el("span", "idx", "讲" + t.no));
    head.appendChild(el("b", null, t.title));
    head.appendChild(el("em", null,
      [t.line, addlBandTxt(t.band), addlOrigin(t)]
        .filter(Boolean).join(" · ")));
    /* D-274：讲也有难度星，和知识扩展卡同一套（★实心＝难度，☆空心） */
    if (t.star) head.appendChild(starChip(t.star));
    sec.appendChild(head);
    if (t.why) sec.appendChild(el("div", "addl-why", (t.unit ? "为什么挂在这一课：" : "为什么没挂单元：") + t.why));
    var panel = sec;

    if ((t.goals || []).length) {
      panel.appendChild(sectionTitle("这一讲要做到", t.goals.length + " 条"));
      var ol = el("ol", "goal-list");
      t.goals.forEach(function (g) { ol.appendChild(el("li", null, g)); });
      panel.appendChild(ol);
    }

    if ((t.points || []).length) {
      panel.appendChild(sectionTitle("方法", t.points.length + " 条 · 讲的是「怎么做」"));
      t.points.forEach(function (p) {
        var box = el("div", "addl-point");
        box.appendChild(el("h4", null, p.name));
        if (p.text) box.appendChild(el("p", null, p.text));
        if ((p.steps || []).length) {
          var ul = el("ul", "addl-steps");
          p.steps.forEach(function (s) { ul.appendChild(el("li", null, s)); });
          box.appendChild(ul);
        }
        (p.examples || []).forEach(function (x) {
          box.appendChild(el("div", "addl-eg", "例：" + x));
        });
        panel.appendChild(box);
      });
    }

    if ((t.bank || []).length) {
      panel.appendChild(sectionTitle("词语库", "可以直接拿去造句"));
      t.bank.forEach(function (b) {
        var box = el("div", "addl-bank");
        box.appendChild(el("div", "bn", b.name));
        var ul = el("ul", "addl-steps");
        b.items.forEach(function (s) { ul.appendChild(el("li", null, s)); });
        box.appendChild(ul);
        panel.appendChild(box);
      });
    }

    if (t.trap) {
      panel.appendChild(sectionTitle("容易错的地方", "这一讲最常扣分的一处"));
      panel.appendChild(el("div", "addl-trap", t.trap));
    }

    /* 打印：这一讲的题与答案排成 A4 练习纸（题一页、答案一页）。只印本项目自编的题，
       讲义原卷与逐题解析不印（D-298）。同一讲的开头，家长要纸就在这里拿。
       文件名字符串拼出来而不是直接写整串：linkcheck 会把 JS 里的静态 href 值当链接查，
       而只有配了内容拓展的册才有这个文件。 */
    var pr = el("a", "addl-print-lnk", "打印这一讲 · A4 练习纸（题一页 / 答案一页）→");
    pr.href = PRINT_PAGE + "#" + t.id;
    pr.target = "_blank";
    pr.rel = "noopener";
    panel.appendChild(pr);

    if ((t.drills || []).length) {
      panel.appendChild(sectionTitle("讲义上的题", t.drills.length + " 题 · 答案另编，点开再看"));
      t.drills.forEach(function (d, i) {
        var box = el("div", "addl-drill");
        box.appendChild(el("div", "q", (i + 1) + ". " + d.q));
        if ((d.lines || []).length) {
          var ps = el("div", "addl-passage");
          d.lines.forEach(function (ln) { ps.appendChild(el("p", null, ln)); });
          box.appendChild(ps);
        }
        var ans = el("div", "addl-ans");
        ans.hidden = true;
        ans.appendChild(el("b", null, "答：" + d.a));
        if (d.why) ans.appendChild(el("span", null, "为什么：" + d.why));
        var btn = el("button", "ansbtn", "看答案");
        btn.onclick = function () {
          ans.hidden = !ans.hidden;
          btn.textContent = ans.hidden ? "看答案" : "收起";
        };
        box.appendChild(btn);
        box.appendChild(ans);
        panel.appendChild(box);
      });
      if ((t.quiz || []).length) {
        panel.appendChild(el("div", "addl-cta", "下面就能练：点这一节末尾的「练一练」，做错的直接进错题本。"));
      }
    }

    if ((t.anchor || []).length) {
      panel.appendChild(sectionTitle("教材里用得上它", t.anchor.length + " 处 · 点课名直接跳过去"));
      var box = el("div", "addl-anchor");
      t.anchor.forEach(function (a) {
        var row = el("div", "arow");
        var link = el("a", "clgo", a.title);
        link.href = "index.html?l=" + encodeURIComponent(a.lesson) + "&tab=explore";
        link.title = a.lesson;
        row.appendChild(link);
        row.appendChild(el("span", "p", "p" + a.page));
        row.appendChild(el("span", "w", a.why));
        box.appendChild(row);
      });
      panel.appendChild(box);
    }

    /* 就地练：默认收起，点一下在这一节下面展开，不切页签、不换页 */
    var hasQuiz = (t.quiz || []).length > 0;
    var hasMap = (t.points || []).length > 0;
    if (!hasQuiz && !hasMap) return sec;
    var ops = el("div", "addl-ops");
    var stage = el("div", "addl-stage");
    stage.hidden = true;
    sec.appendChild(ops);
    sec.appendChild(stage);

    function open(kind, btn) {
      var reopen = btn.classList.contains("on");
      Array.prototype.forEach.call(ops.children, function (b) { b.classList.remove("on"); });
      stage.innerHTML = "";
      stage.hidden = reopen;
      if (reopen) return;
      btn.classList.add("on");
      if (kind === "quiz") renderAddlQuiz(t, stage); else renderAddlMap(t, stage);
    }

    if (hasQuiz) {
      var bq = el("button", "ansbtn", "练一练 · " + t.quiz.length + " 题");
      bq.onclick = function () { open("quiz", bq); };
      ops.appendChild(bq);
    }
    if (hasMap) {
      var bm = el("button", "ansbtn ghost", "想一想 · 方法树");
      bm.onclick = function () { open("map", bm); };
      ops.appendChild(bm);
    }
    return sec;
  }

  /* 这一课的「拓展」：一页挂几讲就几节，节与节之间用一条细线隔开。
     头部说明一次就够（每一节里不再重复「不是教材」那句话）。 */
  function renderAttach(panel, list, content) {
    if (!panel) return;
    var total = list.reduce(function (n, t) { return n + (t.quiz || []).length; }, 0);
    var banner = el("div", "addl-banner");
    banner.appendChild(el("b", null, "内容拓展 · 课外专项（选修 · 非课本内容）"));
    banner.appendChild(el("span", null,
      "不是教材内容：《" + (content && content.title || "这一课") + "》挂 " + list.length + " 讲，"
      + "方法整理自本册专项讲义，练习题与答案本项目另编，原卷与解析没有搬进来。"
      + (total ? "每一节末尾「练一练 " + total + " 题」当场判对错，做错自动进错题本。" : "")
      + "讲名右边的星数是难度自评：1 星最好懂，5 星最难。"));
    var pAll = el("a", "addl-print-lnk", "打印整册练习纸 · A4（" + (D.addl.count || 0) + " 讲，每讲一页题 + 一页答案）→");
    pAll.href = PRINT_PAGE;
    pAll.target = "_blank";
    pAll.rel = "noopener";
    banner.appendChild(pAll);
    panel.appendChild(banner);
    if (D.addl && D.addl.index) {
      var back = el("a", "addl-back", "← 课外专项总表 · 这册 " + D.addl.count + " 讲都挂在哪一课");
      back.href = "index.html?l=addl-index";
      back.onclick = function (e) { e.preventDefault(); goLesson("addl-index"); };
      panel.appendChild(back);
    }
    list.forEach(function (t) { panel.appendChild(addlSection(t)); });
    if (D.addl && D.addl.note) panel.appendChild(el("div", "empty", D.addl.note));

    /* 从总表 / 错题本 / 旧链接进来时定位到那一节：滚过去并闪一下，省得人自己找。
       用瞬时滚动而不是 smooth：跨页跳进来时本来就是「直接落到位」，无头浏览器截图也稳。 */
    if (pendingAddl) {
      var target = document.getElementById("addl-" + pendingAddl);
      pendingAddl = "";
      if (target) {
        setTimeout(function () {
          var top = target.getBoundingClientRect().top + window.scrollY - 14;
          window.scrollTo(0, top);
          target.classList.add("flash");
          setTimeout(function () { target.classList.remove("flash"); }, 1600);
        }, 60);
      }
    }
  }

  /* 一讲现在的地址是「宿主课 + tab=addl」：总表、错题本、旧链接都从这里换算 */
  function findAddl(id) {
    var ids = Object.keys(D.lessons || {});
    for (var i = 0; i < ids.length; i++) {
      var list = D.lessons[ids[i]].addlAttach || [];
      for (var j = 0; j < list.length; j++) {
        if (list[j].id === id) return { host: ids[i], topic: list[j] };
      }
    }
    return null;
  }

  function goAddl(id) {
    var f = findAddl(id);
    if (!f) return;
    pendingAddl = id;
    goLesson(f.host, "addl");
  }

  /* 想一想（专项）：把一讲摊成一棵树，画法直接用教材课那棵（buildTree + .tree）。
     根＝这一讲，枝＝每条方法（另有「词语库」「容易错」两枝），叶＝步骤与例句。
     正文是一页读下来，这棵树是一屏看完全貌——复习时先看枝，想不起来再回去读。 */
  function renderAddlMap(t, host) {
    var colors = ["var(--sun)", "var(--olive)", "var(--grape)", "var(--grass)", "var(--sky)", "var(--berry)"];
    var branches = [], ci = 0;
    function nextColor() { return colors[ci++ % colors.length]; }

    if ((t.goals || []).length) {
      branches.push({
        label: "这一讲要做到", color: nextColor(),
        children: t.goals.map(function (g) { return { full: g }; })
      });
    }

    (t.points || []).forEach(function (p) {
      var kids = [];
      (p.steps || []).forEach(function (s) { kids.push({ full: s }); });
      if (!kids.length && p.text) kids.push({ full: p.text });
      (p.examples || []).forEach(function (x) { kids.push({ full: x, note: "例" }); });
      branches.push({ label: p.name, color: nextColor(), children: kids });
    });

    if ((t.bank || []).length) {
      var bankKids = [];
      var manyBank = (t.bank || []).length > 1;   // 只有一条时不必每条都重复同一个标签
      t.bank.forEach(function (b) {
        // 词语库动辄十几条，一条一个叶会把树撑成一长串；按 5 条一叶并成一排，读着还是清单
        for (var i = 0; i < b.items.length; i += 5) {
          bankKids.push({ full: b.items.slice(i, i + 5).join("、"), note: manyBank ? b.name : "" });
        }
      });
      branches.push({ label: "词语库", color: nextColor(), children: bankKids });
    }

    if (t.trap) {
      branches.push({
        label: "容易错的地方", color: nextColor(),
        children: [{ full: t.trap }]
      });
    }

    var panel = host || $("#panel-map");
    if (!panel) return;
    if (!branches.length) {
      panel.appendChild(el("p", "empty", "这一讲还没有能摊开的方法。"));
      return;
    }
    panel.appendChild(el("div", "addl-mapnote",
      "和教材课的「想一想」是同一棵树：根是这一讲，枝是每条方法，叶是步骤和例句。"
      + "先看枝，想不起来再往上翻方法读细节。"));
    panel.appendChild(buildTree(t.title, branches));
  }

  /* 练一练：一题一屏、点选项立刻判、做错进错题本（科目 chn，ref 是讲号）。
     一年级不安排打字，全部做成点选；对错都当场解释，答对自动进下一题，答错留在原地看理由。
     mount 不传就落在教材课的「玩一玩」面板上（旧形态），传了就在拓展那一节里就地做题。 */
  function renderAddlQuiz(t, mount) {
    var host = mount || $("#panel-game");
    if (!host) return;
    host.innerHTML = "";
    var pool = shuffle((t.quiz || []).slice());
    var i = 0, right = 0;

    function record(q, mine) {
      if (!window.WrongBook) return;
      WrongBook.add({
        subject: "chn", book: D.bookId, ref: t.id, kind: "课外专项",
        prompt: t.title + "：" + q.q, answer: q.opts[q.a], mine: mine, page: null,
        opts: q.opts.filter(function (o) { return o !== q.opts[q.a]; })
      });
      if (_paintBadge) _paintBadge();
    }

    function step() {
      host.innerHTML = "";
      if (i >= pool.length) {
        var done = el("div", "aq-done");
        done.appendChild(el("div", "big", "答对 " + right + " / " + pool.length));
        done.appendChild(el("div", "sub", right === pool.length
          ? "全对，这一讲可以过了。"
          : (right >= pool.length - 1 ? "只差一点，做错的那道已经进错题本。" : "做错的都进错题本了，回上面的方法再看一遍再来。")));
        var acts = el("div", "aq-acts");
        var again = el("button", "ansbtn", "再练一遍");
        again.onclick = function () { i = 0; right = 0; pool = shuffle((t.quiz || []).slice()); step(); };
        acts.appendChild(again);
        var wb = el("button", "ansbtn ghost", "看错题本");
        wb.onclick = openWrongBook;
        acts.appendChild(wb);
        done.appendChild(acts);
        host.appendChild(done);
        return;
      }

      var q = pool[i];
      host.appendChild(el("div", "aq-bar", "第 " + (i + 1) + " / " + pool.length + " 题 · 答对 " + right));
      host.appendChild(el("div", "aq-q", q.q));
      if ((q.lines || []).length) {
        var ps = el("div", "addl-passage");
        q.lines.forEach(function (ln) { ps.appendChild(el("p", null, ln)); });
        host.appendChild(ps);
      }

      var box = el("div", "aq-opts");
      var locked = false;
      shuffle(q.opts.map(function (o, k) { return { t: o, ok: k === q.a }; })).forEach(function (o) {
        var b = el("button", "aq-opt", o.t);
        b.dataset.ok = o.ok ? "1" : "0";
        b.onclick = function () {
          if (locked) return;
          locked = true;
          Array.prototype.forEach.call(box.children, function (x) {
            x.disabled = true;
            if (x.dataset.ok === "1") x.classList.add("ok");
          });
          if (o.ok) right++;
          else { b.classList.add("bad"); record(q, o.t); }
          host.appendChild(el("div", "aq-why", (o.ok ? "对了。" : "不对。") + (q.why || "")));
          i++;
          if (o.ok) setTimeout(step, 780);
          else {
            var nx = el("button", "aq-next", "下一题");
            nx.onclick = step;
            host.appendChild(nx);
          }
        };
        box.appendChild(b);
      });
      host.appendChild(box);
    }
    step();
  }

  /* ---------------- 学一学 ---------------- */
  function renderExplore(panel, content, knowledge, goals) {
    var els = (goals || []).filter(function (g) { return g.type === "element"; });

    /* D-278：课文与练习是这一课的首屏内容，排在单元卡和生字表之前；
       单元编排从学一学撤出（落点等第二步的单元视图）。 */
    var prompts = content.blocks.filter(function (b) { return b.kind === "prompt"; });
    var words = content.blocks.filter(function (b) {
      return b.kind === "vocab" && (b.items || []).some(function (i) { return i.length > 1; });
    });
    /* D-276：教材里「猜一猜，连一连」这类练习，指令和它要连的字被抽成两块
       （prompt + 紧随其后的 body）。之前只印指令，页面就只剩一句空话。
       只在三种指令上把紧随的短字表接回同一行（连一连 / 猜一猜 / 比一比，句末收尾），
       且要求 body 是 2–12 个纯汉字、与指令同页——这样「读一读。小白兔①」
       （课文标题）、「提问。我爱阅读」（栏目标题）这类不会被带进来。 */
    var DRILL_TAIL = /(连一连|猜一猜|比一比)[。.！!？?]?$/;
    var charTable = function (t) { return /^[\u4e00-\u9fa5]{2,12}$/.test(t || ""); };
    var mergedBodies = [];
    var promptLines = prompts.map(function (b) {
      var i = content.blocks.indexOf(b), nx = i >= 0 ? content.blocks[i + 1] : null;
      var line = "· " + b.text;
      if (nx && nx.kind === "body" && nx.page === b.page &&
          DRILL_TAIL.test((b.text || "").trim()) && charTable((nx.text || "").trim())) {
        line += "　" + (nx.text || "").trim().split("").join("　");
        mergedBodies.push(nx);
      }
      return line;
    });

    /* D-277：课文正文（body / display 块）是教材原文，归这一段，按段铺开；
       之前它只出现在「想一想」的脑图分支里，想看课文点一个页签、想看练习点另一个，
       两边都不完整。已经并进练习行的那个 body（D-276）不再重复成段；
       识字课没有整篇课文，这里只有字表与练习，所以段内小标题按需出现，不留空小节。 */
    var bodies = content.blocks.filter(function (b) {
      return b.kind === "body" && mergedBodies.indexOf(b) < 0;
    });
    var displays = content.blocks.filter(function (b) { return b.kind === "display"; });
    var paras = bodies.length ? bodies : displays;

    if (paras.length || prompts.length || words.length) {
      /* D-281：这一段不再套卡片（卡片是 D-279 那一轮加的），改成和「会认字」完全
         同一副样子——一个 sectionTitle + 素排内容；标题按用户口径叫「课文原文」。
         D-280：识字课的 body 是「天地人 / 你我他」这种识字词串，副标里说明，
         不假装是「N 段课文」。 */
      var slim = content.type === "literacy";
      if (paras.length) {
        panel.appendChild(sectionTitle("课文原文", slim ? "识字词串" : paras.length + " 段"));
        /* 按页分组但不印页码（D-278）：语文园地这类条目里，同一课号下混着
           好几个栏目（识字加油站 / 字词句运用 / 日积月累 / 和大人一起读），平铺会读成
           一篇长课文；换页处只画一条淡分隔线，阅读课文同页多段则照常连排。 */
        var lastPage = null;
        paras.forEach(function (b, i) {
          if (i > 0 && b.page && b.page !== lastPage) {
            panel.appendChild(el("div", "para-sep"));
          }
          lastPage = b.page;
          /* 教材把课文标题也抽成一段（「说话①」，① 是教材的脚注号），放进正文像第一句话。
             首段如果短、又以圈码收尾，就当标题排，圈码只表示脚注，不参与正文。 */
          var t = b.text || "";
          if (!slim && i === 0 && t.length <= 10 && /[①②③④⑤]$/.test(t)) {
            panel.appendChild(el("div", "para-title", t.replace(/[①②③④⑤]$/, "")));
          } else {
            panel.appendChild(el("p", "para", t));
          }
        });
      }
      if (promptLines.length || words.length) {
        panel.appendChild(sectionTitle("练习", "教材原文"));
        promptLines.forEach(function (line) {
          panel.appendChild(el("div", "list-line", line));
        });
        words.forEach(function (b) {
          panel.appendChild(el("div", "list-line",
            "· 读一读词语：" + (b.items || []).join("　") + (b.pinyin ? "（" + b.pinyin + "）" : "")));
        });
      }
    }
    if (els.length) {
      /* 单元级的「教材要求」一单元里每课都一样，摊在每课顶上会把本课生字挤到首屏之外。
         收成一张默认折叠的单元卡：单元第一课展开（那里是「进单元」的自然位置），其余课只留一行，
         点一下就展开——信息一条没删，重复的只是那一行（D-274）。
         D-278：卡片里的「单元编排」列表撤出学一学（用户要求），落点等第二步的单元视图；
         这一步只留教材要求，summary 也不再报「编排 N 条」。 */
      var unit = (D.units || []).filter(function (u) { return u.unit_id === knowledge.unit_id; })[0];
      var isFirst = !!(unit && (unit.lessons || [])[0] === content.lesson_id);
      var brief = el("details", "unit-brief");
      if (isFirst) brief.open = true;
      var sum = el("summary");
      sum.appendChild(el("b", null, content.unit || "这一单元"));
      sum.appendChild(el("span", "ub-sub",
        "单元要求 " + els.length + " 条（整个单元共用，本课不再重复占地方）"));
      brief.appendChild(sum);
      brief.appendChild(el("div", "ub-h", "教材要求这一单元做到 · 单元扉页原文"));
      var box = el("div", "goal-els");
      els.forEach(function (g) {
        var row = el("div", "goal-el");
        row.appendChild(el("span", "t", g.text));
        if (g.page) row.appendChild(el("span", "p", "p" + g.page));
        box.appendChild(row);
      });
      brief.appendChild(box);
      panel.appendChild(brief);
    }

    var groups = [
      ["read_char", "会认字"],
      ["write_char", "会写字"],
      ["pinyin_letter", "拼音字母"]
    ];
    groups.forEach(function (pair) {
      var pts = knowledge.points.filter(function (p) { return p.type === pair[0]; });
      if (!pts.length) return;
      panel.appendChild(sectionTitle(pair[1], pts.length + " 个"));
      var grid = el("div", "kp-grid");
      pts.forEach(function (p) {
        var box = el("div", "kp");
        box.appendChild(el("div", "ch", p.label));
        if (p.tones && p.tones.length) {
          box.appendChild(el("div", "py", p.tones.join(" ")));
        } else if (p.pinyin) {
          box.appendChild(el("div", "py" + (p.pinyin_source === "dict" ? " ref" : ""), p.pinyin));
        }
        grid.appendChild(box);
      });
      panel.appendChild(grid);
      if (pair[0] === "read_char") {
        panel.appendChild(el("div", "empty",
          "带 ? 的注音来自字典：教材这一课的生字条没有印拼音，或用的是变调注音。", ""));
      }
    });

    /* D-285：知识扩展原来是学一学的最后一段，现在拆成同级页签（和「内容拓展」一个待遇）。
       学一学只管教材原文 + 生字；选修卡在页签里看，左栏那一课末尾也有小签指路。 */
  }

  /* 知识扩展页签：本课的选修卡（含自动生成的「同音字·本册」） */
  function renderExtras(panel, extras) {
    /* 非课本内容的统一标注（D-271）：凡是教材以外的知识，一律写明「选修 · 非课本内容」，
       并交代三条口径——不计课数、不进检索、不判分。页签「内容拓展」里的专项用的是同一个标签。 */
    panel.appendChild(sectionTitle("知识扩展",
      extras.length ? extras.length + " 张 · 不计课数 / 不进检索 / 不判分" : "本课暂无",
      "（选修 · 非课本内容）"));
    if (!extras.length) {
      panel.appendChild(el("div", "empty", "这一课没有扩展卡。"));
      return;
    }
    var grid = el("div", "ex-grid");
    extras.forEach(function (c) {
      var box = el("div", "ex");
      box.appendChild(el("span", "tag", c.tag));
      /* 星级＝这张卡的自评难度（1–5，1 星最好懂）。只有手写的选修卡带 star，
         自动生成的「同音字·本册」卡是课本内容，不显示星标（D-273）。 */
      if (c.star) box.appendChild(starChip(c.star, "ex-star"));
      box.appendChild(el("h4", null, c.title));
      box.appendChild(el("p", null, c.body));
      box.appendChild(el("div", "ask", "问一问：" + c.ask));
      grid.appendChild(box);
    });
    panel.appendChild(grid);
    panel.appendChild(el("div", "empty",
      "这一节都是选修：不是教材原文，按小学生能懂的说法写，来路写在卡片正文里；" +
      "「同音字·本册」卡例外，那是从书末字表聚类出来的课本内容。" +
      "卡片右上角的星数是自评难度：1 星最好懂，5 星最难。"));
  }

  function sectionTitle(text, sub, off) {
    var h = el("div", "section-title");
    h.appendChild(el("span", null, text));
    /* 非课本内容的统一标签（D-271）单独一个 span：窄屏时整块换行，不会在词语中间断开 */
    if (off) h.appendChild(el("span", "off", off));
    if (sub) h.appendChild(el("em", null, sub));
    return h;
  }

  /* ============================ 启动 ============================ */
  document.addEventListener("DOMContentLoaded", function () {
    if (document.body.dataset.page !== "book") return;
    mountWrongBook();
    curLesson = currentLessonId();
    curTab = currentTab();
    /* D-265：专项曾经是独立伪课，旧链接 ?l=addl-g1b-13 一律换算到「宿主课 + tab=addl」，
       外部收藏与旧截图里的地址不断 */
    if (/^addl-/.test(curLesson) && curLesson !== "addl-index") {
      var fold = findAddl(curLesson);
      if (fold) { pendingAddl = curLesson; curLesson = fold.host; curTab = "addl"; }
    }
    renderStats();
    /* D-284：?u= 进来就是单元页（整单元的知识树），左栏高亮那一组的组头 */
    var uid = currentUnitId();
    if (uid && unitOf(uid)) {
      renderSide(uid);
      Array.prototype.forEach.call(document.querySelectorAll("#l-tabs button"), function (b) {
        b.onclick = function () { showTab(b.dataset.tab); };
      });
      goUnit(uid);
      return;
    }
    renderSide(curLesson);
    Array.prototype.forEach.call(document.querySelectorAll("#l-tabs button"), function (b) {
      b.onclick = function () { showTab(b.dataset.tab); };
    });
    goLesson(curLesson, curTab);
  });
})();
