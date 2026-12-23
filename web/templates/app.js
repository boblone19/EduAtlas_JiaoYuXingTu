/* 语文学习乐园 · 活动层（纯网页，数据全部内联，双击即可用，无需服务器） */
(function () {
  "use strict";

  var D = window.__DATA__ || {};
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

  /* ============================ 左栏：课目录 ============================ */
  function renderStats() {
    var stats = D.stats || {};
    var box = $("#stats");
    if (!box) return;
    [
      [stats.lessons, "课目"],
      [stats.points, "知识点"],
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
     点单元头开合。一册 12 个单元全摊开要滑三屏，收起来一屏就能看完这册有哪几个单元。 */
  function renderSide(curId) {
    var host = $("#units");
    if (!host) return;
    host.innerHTML = "";
    /* 总表放在最上面：左栏一屏只有十几行，顺着单元翻要滑三屏才看得到第 8 讲，
       家长想知道「这册一共几讲」时得有一行能点。 */
    if (D.addl && D.addl.index) {
      var idx = el("button", "lbtn addl aidx" + (curId === "addl-index" ? " on" : ""));
      idx.dataset.id = "addl-index";
      idx.appendChild(el("span", "no", "总表"));
      idx.appendChild(document.createTextNode("课外专项 " + D.addl.count + " 讲"));
      idx.appendChild(el("span", "meta", "非教材 · 一次看全这册装在哪儿"));
      idx.onclick = function () { goLesson("addl-index"); };
      host.appendChild(idx);
    }
    D.units.forEach(function (u) {
      var lessons = u.lessons.map(function (id) { return D.index[id]; }).filter(Boolean);
      if (!lessons.length) return;
      var addl = u.addl || [];
      var hasCur = lessons.some(function (l) { return l.lesson_id === curId; })
                || addl.some(function (a) { return a.id === curId; });
      var grp = el("div", "ugrp" + (hasCur ? " open" : ""));

      var head = el("button", "uhead");
      head.type = "button";
      head.setAttribute("aria-expanded", hasCur ? "true" : "false");
      head.appendChild(el("span", "utitle", (u.name || u.unit_id)));
      head.appendChild(el("span", "ucount", lessons.length + " 课"));
      head.appendChild(el("i", "cv"));
      head.onclick = function () {
        var on = grp.classList.toggle("open");
        head.setAttribute("aria-expanded", on ? "true" : "false");
        /* 组头在左栏底部时，展开出来的课会掉到视口外——把这一组滚到左栏顶部，
           课就落在可见段里（只滚左栏自己，不带动整页） */
        if (on && grp.parentNode && grp.parentNode.scrollTo) {
          var nav = grp.parentNode;
          var top = grp.getBoundingClientRect().top - nav.getBoundingClientRect().top + nav.scrollTop;
          nav.scrollTo({ top: top - 2, behavior: "smooth" });
        }
      };
      grp.appendChild(head);

      var body = el("div", "ubody");
      lessons.forEach(function (l, i) {
        var b = el("button", "lbtn" + (l.lesson_id === curId ? " on" : ""));
        b.dataset.id = l.lesson_id;
        b.appendChild(el("span", "no", String(i + 1)));
        b.appendChild(document.createTextNode(l.title));
        b.appendChild(el("span", "meta", (TYPE_LABEL[l.type] || l.type) + " · 知识点 " + l.points));
        b.onclick = function () { goLesson(l.lesson_id); };
        body.appendChild(b);
      });
      addl.forEach(function (a) {
        var b = el("button", "lbtn addl" + (a.id === curId ? " on" : ""));
        b.dataset.id = a.id;
        b.appendChild(el("span", "no", "讲" + a.no));
        b.appendChild(document.createTextNode(a.title));
        b.appendChild(el("span", "meta", "课外专项 · " + (a.series || (a.band === "阅" ? "阅读方法" : "基础知识"))));
        b.onclick = function () { goLesson(a.id); };
        body.appendChild(b);
      });
      grp.appendChild(body);
      host.appendChild(grp);
    });
    if (D.addl && D.addl.count) {
      var note = el("div", "side-note",
        "绿色「讲N」是课外专项 " + D.addl.count + " 讲（不是教材）：挂在各单元末尾，不混进「N 课」的计数；" +
        "拼音三个单元没有成段课文，不挂。");
      host.appendChild(note);
    }
  }

  function goLesson(id, tab) {
    if (!D.lessons[id]) return;
    curLesson = id;
    if (tab) curTab = tab;
    Array.prototype.forEach.call(document.querySelectorAll(".lbtn"), function (b) {
      b.classList.toggle("on", b.dataset.id === id);
    });
    /* 换课就把别的单元收回去，只开这一课所在的组：左栏不会越点越长，
       目标课也一定在可见的那一段里（它自己被藏起来时 scrollIntoView 是哑的）。 */
    Array.prototype.forEach.call(document.querySelectorAll(".ugrp"), function (g) {
      g.classList.remove("open");
      var h = g.querySelector(".uhead");
      if (h) h.setAttribute("aria-expanded", "false");
    });
    renderLesson();
    showTab(curTab);
    var on = document.querySelector(".lbtn.on");
    if (on) {
      var grp = on.closest ? on.closest(".ugrp") : null;
      if (grp) {
        grp.classList.add("open");
        var h = grp.querySelector(".uhead");
        if (h) h.setAttribute("aria-expanded", "true");
      }
      if (on.scrollIntoView) on.scrollIntoView({ block: "nearest" });
    }
    // 换了课但视口还停在上一课的中段，人会以为没反应——把右栏顶回来
    var st = document.querySelector(".lesson-stage");
    if (st) {
      var r = st.getBoundingClientRect();
      if (r.top < 0) window.scrollTo(0, window.scrollY + r.top - 12);
    }
    var url = location.pathname + "?l=" + encodeURIComponent(id) + "&tab=" + curTab;
    try { history.replaceState(null, "", url); } catch (e) { /* file:// 下可能被拒，忽略 */ }
  }

  /* ============================ 课目页 ============================ */
  function currentLessonId() {
    var m = /[?&]l=([^&]+)/.exec(location.search);
    return m ? decodeURIComponent(m[1]) : (D.lessonOrder || [])[0];
  }
  function currentTab() {
    var m = /[?&]tab=([^&]+)/.exec(location.search);
    var t = m ? m[1] : "explore";
    return ["explore", "map", "game", "homo"].indexOf(t) >= 0 ? t : "explore";
  }
  var curLesson = "", curTab = "explore";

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
    if (pack.addl) { renderAddl(pack.addl); return; }
    setTabs("book");
    var content = pack.content, knowledge = pack.knowledge;
    var summary = D.index[id] || {};

    $("#l-title").textContent = content.title;
    var bits = [content.unit,
                "印刷页 " + content.source_pages.printed_start + "–" + content.source_pages.printed_end];
    if (summary.points) bits.push(summary.points + " 个知识点");
    if (summary.extras) bits.push("扩展 " + summary.extras);
    $("#l-sub").textContent = bits.join(" · ");
    document.title = content.title + " · " + D.bookName;

    ["game", "map", "explore", "homo"].forEach(function (t) {
      var p = $("#panel-" + t);
      if (p) p.innerHTML = "";
    });

    var unit = (D.units || []).filter(function (u) { return u.unit_id === knowledge.unit_id; })[0];
    var goals = unit ? unit.goals : [];
    renderLines(unit);

    renderGame($("#panel-game"), content, knowledge);
    renderMap($("#panel-map"), content, knowledge, goals);
    renderExplore($("#panel-explore"), content, knowledge, goals, pack.extras || []);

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
  }

  function showTab(tab) {
    if (["explore", "map", "game", "homo"].indexOf(tab) < 0) tab = "explore";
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
        "可以先点「想一想」看这节课的脑图，或在左边换一节有生字的课。"));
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
      var toMap = el("button", "big-btn ghost", "去想一想");
      toMap.addEventListener("click", function () {
        document.querySelector('.tabs button[data-tab="map"]').click();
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

  /* ---------------- 想一想：知识树 ----------------
     原来是手绘 SVG（buildSvg）：画布 828px 写死、长句截成「…」要点击才看得全，
     手机上还把整页撑到 828 宽（scrollWidth 实测），左栏跟着被挤出屏幕。
     改成和数学同一套缩进列表：文字能折行、能选中、能 Ctrl+F，宽度跟着容器走。
     「会认字 / 会写字」几十个短词不做缩进（会拉成一条长蛇），排成能换行的胶囊行。 */
  function renderMap(panel, content, knowledge, goals) {
    var branches = [];

    if (goals && goals.length) {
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
          children: rest.map(function (g) { return { full: g.text }; })
        });
      }
    }

    var bodies = content.blocks.filter(function (b) { return b.kind === "body"; });
    if (bodies.length) {
      branches.push({
        label: "课文", color: "var(--grape)",
        children: bodies.map(function (b, i) {
          return {
            full: b.text,
            sub: b.pinyin || "",
            note: bodies.length > 1 ? "第 " + (i + 1) + " 段" : "课文"
          };
        })
      });
    }
    var displays = content.blocks.filter(function (b) { return b.kind === "display"; });
    if (!bodies.length && displays.length) {
      branches.push({
        label: "课文", color: "var(--grape)",
        children: displays.map(function (b) { return { full: b.text }; })
      });
    }

    var reads = knowledge.points.filter(function (p) { return p.type === "read_char"; });
    if (reads.length) {
      branches.push({
        label: "会认字", color: "var(--grass)", strip: true,
        children: reads.map(function (p) { return { ch: p.label, pinyin: p.pinyin || "" }; })
      });
    }
    var writes = knowledge.points.filter(function (p) { return p.type === "write_char"; });
    if (writes.length) {
      branches.push({
        label: "会写字", color: "var(--sky)", strip: true,
        children: writes.map(function (p) { return { ch: p.label, pinyin: p.pinyin || "" }; })
      });
    }
    var py = knowledge.points.filter(function (p) { return p.type === "pinyin_letter"; });
    if (py.length) {
      branches.push({
        label: "拼音", color: "var(--sun)",
        children: py.map(function (p) {
          return {
            full: p.label,
            sub: p.tones && p.tones.length ? "四声：" + p.tones.join(" ") : "本课字母"
          };
        })
      });
    }
    var skills = knowledge.points.filter(function (p) { return p.type === "skill" || p.type === "text"; });
    if (skills.length) {
      branches.push({
        label: "我能做到", color: "var(--berry)",
        children: skills.map(function (p) {
          return {
            full: p.label + (p.from && !sameText(p.from, p.label) ? "：" + p.from : ""),
            sub: p.chars ? "全文 " + p.chars + " 字" : ""
          };
        })
      });
    }
    var culture = knowledge.points.filter(function (p) { return p.type === "culture"; });
    if (culture.length) {
      branches.push({
        label: "小知识", color: "var(--olive)",
        children: culture.map(function (p) {
          return { full: p.label + (p.from && !sameText(p.from, p.label) ? "：" + p.from : "") };
        })
      });
    }

    if (!branches.length) {
      panel.appendChild(el("p", "empty", "这节课还没有可展示的知识点。"));
      return;
    }

    panel.appendChild(buildTree(content.title, branches));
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
          /* 叶子上带 id 的可以点（现在只有专项「按能力线」那棵树用），点了开那一讲 */
          if (c.id) {
            leaf.className = "bub leaf go";
            leaf.title = "打开这一讲";
            leaf.onclick = function () { goLesson(c.id); };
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

  /* ---------------- 课外专项（影子课，非教材） ---------------- */
  /* 三种页签形态，一眼要能分清自己在哪：book=教材课、addl=某一讲、index=册级总表。
     专项留「讲一讲 / 想一想（方法树）/ 练一练（配了题库时）」，总表只留「总表」；
     辨一辨 在这两处都没有意义，藏掉。 */
  function setTabs(mode, hasQuiz, hasMap) {
    var isAddl = mode === "addl", isIndex = mode === "index";
    var exp = document.querySelector('#l-tabs button[data-tab="explore"]');
    if (exp) exp.textContent = isIndex ? "总表" : (isAddl ? "讲一讲" : "学一学");
    var game = document.querySelector('#l-tabs button[data-tab="game"]');
    if (game) {
      game.textContent = isAddl ? "练一练" : "玩一玩";
      game.hidden = isIndex || (isAddl && !hasQuiz);
    }
    var map = document.querySelector('#l-tabs button[data-tab="map"]');
    if (map) map.hidden = isIndex || (isAddl && hasMap === false);
    if (isAddl || isIndex) {
      var h = document.querySelector('#l-tabs button[data-tab="homo"]');
      if (h) h.hidden = true;
    }
  }

  function addlOrigin(t) {
    var o = t.origin || {}, bits = [];
    var pp = o.pdf_pages || [];
    if (o.doc && pp.length) bits.push(o.doc + " p" + (pp.length > 1 ? pp[0] + "–" + pp[pp.length - 1] : pp[0]));
    if (o.manual_pages) bits.push("通关手册 " + o.manual_pages.length + " 页");
    return bits.join(" · ");
  }

  /* 册级总表：一页把「这册有几讲、分别挂在哪、每讲几题」摊平。
     左栏只能顺着单元一个个撞见，拼音三个单元还都是空的，家长看不到全貌；
     这一页是只读的入口，每行点进去还是那一讲的「讲一讲 / 练一练」。 */
  function renderAddlIndex() {
    curTab = "explore";
    setTabs("index");
    var meta = D.addl || {}, ix = meta.index || {}, groups = ix.groups || [];
    $("#l-title").textContent = "课外专项 · 总表";
    $("#l-sub").textContent = [
      "非教材 · 本册 " + meta.count + " 讲",
      "判分题 " + (ix.quiz || 0) + " 道",
      "挂在 " + groups.length + " 个单元"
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
      "这一册的专项是跟课文并排的一条训练线，不是教材内容：一讲挂在一个单元的末尾，"
      + "讲方法 → 当场判分 → 做错的进错题本。左栏绿色「讲N」和这里指的是同一批页面。"));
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
          var bits = [t.line, t.band === "阅" ? "阅读方法" : "基础知识"];
          if (t.anchor) bits.push("用得上《" + t.anchor + "》" + (t.page ? " p" + t.page : ""));
          mid.appendChild(el("em", null, bits.join(" · ")));
          row.appendChild(mid);
          row.appendChild(el("span", "cnt", "讲义题 " + t.drills + " · 判分 " + t.quiz));
          row.onclick = function () { goLesson(t.id); };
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
    }

    /* 按能力线：一册摊成 N 条枝，叶是讲，点叶子直接进那一讲的「讲一讲」。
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
        "这一册 " + topics.length + " 讲按能力线摊平：枝是一条线，叶是一讲，点叶子直接打开那一讲。"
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

  function renderAddl(t) {
    var hasQuiz = (t.quiz || []).length > 0;
    var hasMap = (t.points || []).length > 0;
    curTab = curTab === "game" && hasQuiz ? "game" : (curTab === "map" && hasMap ? "map" : "explore");
    setTabs("addl", hasQuiz, hasMap);
    $("#l-title").textContent = t.title;
    var sub = ["课外专项 · 第 " + t.no + " 讲", t.series || (t.band === "阅" ? "阅读方法" : "基础知识")];
    var u = (D.units || []).filter(function (x) { return x.unit_id === t.unit; })[0];
    if (u) sub.push("挂在 " + (u.name || u.unit_id));
    $("#l-sub").textContent = sub.join(" · ");
    document.title = t.title + " · " + D.bookName;

    ["game", "map", "explore", "homo"].forEach(function (k) {
      var p = $("#panel-" + k);
      if (p) p.innerHTML = "";
    });
    var lines = $("#l-lines");
    if (lines) { lines.hidden = true; lines.innerHTML = ""; }

    var panel = $("#panel-explore");

    var banner = el("div", "addl-banner");
    banner.appendChild(el("b", null, "课外专项"));
    banner.appendChild(el("span", null,
      "不是教材内容：方法整理自本册专项讲义（" + addlOrigin(t) + "），练习题与答案是本项目另编的。"
      + ((t.quiz || []).length ? "「练一练」会当场判对错，做错自动进错题本。" : "")));
    panel.appendChild(banner);
    if (D.addl && D.addl.index) {
      var back = el("a", "addl-back", "← 课外专项总表 · 这册 " + D.addl.count + " 讲都挂在哪");
      back.href = "index.html?l=addl-index";
      back.onclick = function (e) { e.preventDefault(); goLesson("addl-index"); };
      panel.appendChild(back);
    }
    if (t.why) panel.appendChild(el("div", "addl-why", "为什么挂在这个单元：" + t.why));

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
        var cta = el("div", "addl-cta");
        cta.appendChild(document.createTextNode("只看答案记不住？"));
        var go = el("button", "ansbtn", "去「练一练」判分（" + t.quiz.length + " 题）");
        go.onclick = function () { showTab("game"); };
        cta.appendChild(go);
        panel.appendChild(cta);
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

    if (D.addl && D.addl.note) panel.appendChild(el("div", "empty", D.addl.note));
    if ((t.quiz || []).length) renderAddlQuiz(t);
    if (hasMap) renderAddlMap(t);
  }

  /* 想一想（专项）：把一讲摊成一棵树，画法直接用教材课那棵（buildTree + .tree）。
     根＝这一讲，枝＝每条方法（另有「词语库」「容易错」两枝），叶＝步骤与例句。
     「讲一讲」是一页读下来，「想一想」是一屏看完全貌——复习时先看枝，想不起来再回去读。 */
  function renderAddlMap(t) {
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

    var panel = $("#panel-map");
    if (!panel) return;
    if (!branches.length) {
      panel.appendChild(el("p", "empty", "这一讲还没有能摊开的方法。"));
      return;
    }
    panel.appendChild(el("div", "addl-mapnote",
      "和教材课的「想一想」是同一棵树：根是这一讲，枝是每条方法，叶是步骤和例句。"
      + "先看枝，想不起来再回「讲一讲」读细节。"));
    panel.appendChild(buildTree(t.title, branches));
  }

  /* 练一练：一题一屏、点选项立刻判、做错进错题本（科目 chn，ref 是讲号）。
     一年级不安排打字，全部做成点选；对错都当场解释，答对自动进下一题，答错留在原地看理由。 */
  function renderAddlQuiz(t) {
    var host = $("#panel-game");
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
          : (right >= pool.length - 1 ? "只差一点，做错的那道已经进错题本。" : "做错的都进错题本了，回「讲一讲」把方法再看一遍再来。")));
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
  function renderExplore(panel, content, knowledge, goals, extras) {
    var els = (goals || []).filter(function (g) { return g.type === "element"; });
    var rest = (goals || []).filter(function (g) { return g.type !== "element"; });
    if (els.length) {
      panel.appendChild(sectionTitle("教材要求这一单元做到", els.length + " 条 · 单元扉页原文"));
      var box = el("div", "goal-els");
      els.forEach(function (g) {
        var row = el("div", "goal-el");
        row.appendChild(el("span", "t", g.text));
        if (g.page) row.appendChild(el("span", "p", "p" + g.page));
        box.appendChild(row);
      });
      panel.appendChild(box);
    }
    if (rest.length) {
      panel.appendChild(sectionTitle("这一单元的编排", rest.length + " 条 · 按教材目录推的"));
      var ol = el("ol", "goal-list");
      rest.forEach(function (g) { ol.appendChild(el("li", null, g.text)); });
      panel.appendChild(ol);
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

    var prompts = content.blocks.filter(function (b) { return b.kind === "prompt"; });
    var words = content.blocks.filter(function (b) {
      return b.kind === "vocab" && (b.items || []).some(function (i) { return i.length > 1; });
    });
    if (prompts.length || words.length) {
      panel.appendChild(sectionTitle("课文练习", "教材原文"));
      prompts.forEach(function (b) {
        panel.appendChild(el("div", "ask-line", "· " + b.text));
      });
      words.forEach(function (b) {
        panel.appendChild(el("div", "ask-line",
          "· 读一读词语：" + (b.items || []).join("　") + (b.pinyin ? "（" + b.pinyin + "）" : "")));
      });
    }

    panel.appendChild(sectionTitle("知识扩展", extras.length ? extras.length + " 张卡片 · 逐张标注来源" : "本课暂无"));
    if (!extras.length) {
      panel.appendChild(el("div", "empty",
        "这一课的扩展卡还没写。现在只有生字多、同音字扎堆的课配了「同音字·本册」卡，" +
        "其余可以先用「玩一玩」和「想一想」。"));
    } else {
      var grid = el("div", "ex-grid");
      extras.forEach(function (c) {
        var box = el("div", "ex");
        box.appendChild(el("span", "tag", c.tag));
        box.appendChild(el("h4", null, c.title));
        box.appendChild(el("p", null, c.body));
        box.appendChild(el("div", "ask", "问一问：" + c.ask));
        grid.appendChild(box);
      });
      panel.appendChild(grid);
      panel.appendChild(el("div", "empty",
        "卡片来源见卡片内说明：「同音字·本册」卡是从这本书的书末字表聚类出来的，不是课外内容；" +
        "标了教材以外的，是补的背景知识，已按小学生能懂的说法写。"));
    }
  }

  function sectionTitle(text, sub) {
    var h = el("div", "section-title");
    h.appendChild(el("span", null, text));
    if (sub) h.appendChild(el("em", null, sub));
    return h;
  }

  /* ============================ 启动 ============================ */
  document.addEventListener("DOMContentLoaded", function () {
    if (document.body.dataset.page !== "book") return;
    mountWrongBook();
    curLesson = currentLessonId();
    curTab = currentTab();
    renderStats();
    renderSide(curLesson);
    Array.prototype.forEach.call(document.querySelectorAll("#l-tabs button"), function (b) {
      b.onclick = function () { showTab(b.dataset.tab); };
    });
    goLesson(curLesson, curTab);
  });
})();
