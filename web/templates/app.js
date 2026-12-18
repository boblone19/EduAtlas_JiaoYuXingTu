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
      ask: "这个字念什么？",
      makeOptions: function (it) {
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
     不堆「知识点 / 扩展」这些细节——它们在右栏标题下面还有一次。 */
  function renderSide(curId) {
    var host = $("#units");
    if (!host) return;
    host.innerHTML = "";
    D.units.forEach(function (u) {
      var lessons = u.lessons.map(function (id) { return D.index[id]; }).filter(Boolean);
      if (!lessons.length) return;
      host.appendChild(el("div", "uhead", (u.name || u.unit_id) + " · " + lessons.length + " 课"));
      lessons.forEach(function (l, i) {
        var b = el("button", "lbtn" + (l.lesson_id === curId ? " on" : ""));
        b.dataset.id = l.lesson_id;
        b.appendChild(el("span", "no", String(i + 1)));
        b.appendChild(document.createTextNode(l.title));
        b.appendChild(el("span", "meta", (TYPE_LABEL[l.type] || l.type) + " · 知识点 " + l.points));
        b.onclick = function () { goLesson(l.lesson_id); };
        host.appendChild(b);
      });
    });
  }

  function goLesson(id, tab) {
    if (!D.lessons[id]) return;
    curLesson = id;
    if (tab) curTab = tab;
    Array.prototype.forEach.call(document.querySelectorAll(".lbtn"), function (b) {
      b.classList.toggle("on", b.dataset.id === id);
    });
    renderLesson();
    showTab(curTab);
    var on = document.querySelector(".lbtn.on");
    if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest" });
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
    var t = m ? m[1] : "game";
    return ["game", "map", "explore", "homo"].indexOf(t) >= 0 ? t : "game";
  }
  var curLesson = "", curTab = "game";

  /* ============================ 右栏：当前这一课 ============================ */
  function renderLesson() {
    var id = curLesson;
    var pack = D.lessons[id];
    var host = $("#lesson");
    if (!pack) {
      host.innerHTML = '<p class="empty">没有找到这节课的数据：' + id + '</p>';
      return;
    }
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
      if (curTab === "homo") curTab = "game";
    }
  }

  function showTab(tab) {
    if (["game", "map", "explore", "homo"].indexOf(tab) < 0) tab = "game";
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

  /* ---------------- 想一想：脑图 ---------------- */
  function renderMap(panel, content, knowledge, goals) {
    var branches = [];
    var bodyIdx = 0;

    if (goals && goals.length) {
      branches.push({
        label: "学习目标", color: "#f2a03d",
        children: goals.map(function (g) {
          return { label: short(g.text, 16), detail: "<b>目标</b>：" + g.text, w: 268 };
        })
      });
    }

    var bodies = content.blocks.filter(function (b) { return b.kind === "body"; });
    if (bodies.length) {
      branches.push({
        label: "课文", color: "#9b7ede",
        children: bodies.map(function (b) {
          bodyIdx++;
          var isPara = bodies.length > 1;
          return {
            label: short(b.text, 14),
            detail: "<b>" + (isPara ? "第 " + bodyIdx + " 段" : "课文") + "</b>：" + b.text +
              (b.pinyin ? "<br><span style='color:#9b9'>" + b.pinyin + "</span>" : ""),
            w: 268
          };
        })
      });
    }
    var displays = content.blocks.filter(function (b) { return b.kind === "display"; });
    if (!bodies.length && displays.length) {
      branches.push({
        label: "课文", color: "#9b7ede",
        children: displays.map(function (b) {
          return { label: b.text, detail: "<b>课文</b>：" + b.text, w: 200 };
        })
      });
    }

    var reads = knowledge.points.filter(function (p) { return p.type === "read_char"; });
    if (reads.length) {
      branches.push({
        label: "会认字", color: "#47a889", strip: true,
        children: reads.map(function (p) {
          return { label: p.label, detail: p.label + " " + p.pinyin };
        })
      });
    }
    var writes = knowledge.points.filter(function (p) { return p.type === "write_char"; });
    if (writes.length) {
      branches.push({
        label: "会写字", color: "#5b8def", strip: true,
        children: writes.map(function (p) {
          return { label: p.label, detail: p.label + " " + p.pinyin };
        })
      });
    }
    var py = knowledge.points.filter(function (p) { return p.type === "pinyin_letter"; });
    if (py.length) {
      branches.push({
        label: "拼音", color: "#f2a03d",
        children: py.map(function (p) {
          return {
            label: p.tones && p.tones.length ? p.label + " " + p.tones.join("") : p.label,
            w: 200,
            detail: p.tones && p.tones.length
              ? "<b>" + p.label + "</b> 的四声：" + p.tones.join(" ")
              : "<b>" + p.label + "</b>（本课字母）"
          };
        })
      });
    }
    var skills = knowledge.points.filter(function (p) { return p.type === "skill" || p.type === "text"; });
    if (skills.length) {
      branches.push({
        label: "我能做到", color: "#e2707a",
        children: skills.map(function (p) {
          return {
            label: p.label, w: 220,
            detail: "<b>" + p.label + "</b>" + (p.from ? "：" + p.from : "") +
              (p.chars ? "（全文 " + p.chars + " 字）" : "")
          };
        })
      });
    }
    var culture = knowledge.points.filter(function (p) { return p.type === "culture"; });
    if (culture.length) {
      branches.push({
        label: "小知识", color: "#8a9a5b",
        children: culture.map(function (p) {
          return { label: p.label, detail: "<b>" + p.label + "</b>" + (p.from ? "：" + p.from : ""), w: 220 };
        })
      });
    }

    panel.appendChild(buildSvg(content.title, branches));
    var legend = el("div", "legend");
    legend.innerHTML = "<span><i style='background:#47a889'></i>会认字</span>" +
      "<span><i style='background:#5b8def'></i>会写字</span>" +
      "<span><i style='background:#f2a03d'></i>目标 / 拼音</span>" +
      "<span><i style='background:#9b7ede'></i>课文</span>" +
      "<span><i style='background:#e2707a'></i>方法</span>" +
      "<span>点任意节点看详情</span>";
    panel.appendChild(legend);
    var inspector = el("div", "inspector", "点一下图上的节点，这里会显示它的完整内容。");
    panel.appendChild(inspector);
    panel.__inspect = inspector;
  }

  function short(s, n) {
    s = s.replace(/\s+/g, " ").trim();
    return s.length > n ? s.slice(0, n) + "…" : s;
  }

  function buildSvg(title, branches) {
    var PAD = 24, GAP_Y = 12, X0 = 18, W_ROOT = 148, W_BRANCH = 116, W_LEAF = 262;
    var X_ROOT = X0, X_BRANCH = X0 + W_ROOT + 54, X_LEAF = X_BRANCH + W_BRANCH + 56;

    /* 「会认字 / 会写字」这类同级同质的字，画成一整条字带，而不是一棵 20 个叶子的树：
       叶子太多会把图拉成一条长蛇，字带一行就能读完，点一下还能看每个字的拼音。 */
    function stripLines(b) {
      var chars = b.children.map(function (c) { return c.label; });
      var per = chars.length > 13 ? Math.ceil(chars.length / 2) : chars.length;
      var lines = [];
      for (var i = 0; i < chars.length; i += per) lines.push(chars.slice(i, i + per).join(" "));
      return lines;
    }
    function labelW(c) { return c.w || W_LEAF; }
    function leafH(c) { return labelW(c) > 240 ? 40 : 34; }
    function branchSize(b) {
      if (b.strip) {
        var lines = stripLines(b);
        var longest = Math.max.apply(null, lines.map(function (l) { return l.split(" ").length; }));
        return { w: Math.min(400, Math.max(120, longest * 30 + 24)), h: lines.length * 36 + 12 };
      }
      return {
        w: Math.max.apply(null, b.children.map(labelW).concat([W_LEAF])),
        h: b.children.reduce(function (s, c) { return s + leafH(c) + GAP_Y; }, -GAP_Y)
      };
    }

    var sizes = branches.map(branchSize);
    var contentW = Math.max.apply(null, sizes.map(function (s) { return s.w; }).concat([W_LEAF]));
    var width = X_LEAF + contentW + PAD;
    var total = sizes.reduce(function (s, sz) { return s + Math.max(40, sz.h) + GAP_Y * 3; }, 0);
    var height = Math.max(total + PAD * 2, 240);

    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "map");
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);

    function box(x, y, w, h, fill, stroke, lines, sub, opts) {
      opts = opts || {};
      var g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      g.setAttribute("class", "node");
      var r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      r.setAttribute("x", x); r.setAttribute("y", y);
      r.setAttribute("width", w); r.setAttribute("height", h);
      r.setAttribute("rx", 12);
      r.setAttribute("fill", fill);
      r.setAttribute("stroke", stroke);
      r.setAttribute("stroke-width", "1.5");
      g.appendChild(r);
      var fs = opts.fontSize || 13.5;
      var lh = opts.lineHeight || (fs + 6);
      var startY = y + h / 2 + fs * 0.36 - (lines.length - 1) * lh / 2;
      lines.forEach(function (text, i) {
        var t = document.createElementNS("http://www.w3.org/2000/svg", "text");
        t.setAttribute("x", x + w / 2);
        t.setAttribute("y", startY + i * lh);
        t.setAttribute("text-anchor", "middle");
        t.setAttribute("font-size", fs);
        if (opts.kai) t.setAttribute("font-family", "'KaiTi', serif");
        if (opts.letterSpacing) t.setAttribute("letter-spacing", opts.letterSpacing);
        t.setAttribute("fill", "#2e2a26");
        t.textContent = text;
        g.appendChild(t);
      });
      if (sub) {
        var t2 = document.createElementNS("http://www.w3.org/2000/svg", "text");
        t2.setAttribute("x", x + w / 2);
        t2.setAttribute("y", y + h - 9);
        t2.setAttribute("text-anchor", "middle");
        t2.setAttribute("font-size", "11");
        t2.setAttribute("fill", "#7a7168");
        t2.textContent = sub;
        g.appendChild(t2);
      }
      return g;
    }
    function curve(x1, y1, x2, y2, color) {
      var mx = (x1 + x2) / 2;
      var p = document.createElementNS("http://www.w3.org/2000/svg", "path");
      p.setAttribute("d", "M" + x1 + "," + y1 + " C" + mx + "," + y1 + " " + mx + "," + y2 + " " + x2 + "," + y2);
      p.setAttribute("class", "edge");
      p.setAttribute("stroke", color);
      svg.appendChild(p);
    }

    var rootH = 62;
    var rootY = height / 2 - rootH / 2;
    var rootG = box(X_ROOT, rootY, W_ROOT, rootH, "#fff3e0", "#f2a03d", [title], "本课脑图", { fontSize: 15 });
    bindIcon(rootG, "<b>" + title + "</b> · 本课脑图");
    svg.appendChild(rootG);

    var y = PAD;
    branches.forEach(function (b, bi) {
      var sz = sizes[bi];
      var h = Math.max(40, sz.h);
      var by = y + h / 2;
      curve(X_ROOT + W_ROOT, rootY + rootH / 2, X_BRANCH, by, b.color);
      var bg = box(X_BRANCH, by - 20, W_BRANCH, 40, tint(b.color), b.color, [b.label]);
      bindIcon(bg, "<b>" + b.label + "</b>（" + b.children.length + " 项）");
      svg.appendChild(bg);

      if (b.strip) {
        var detail = "<b>" + b.label + "</b>（" + b.children.length + "）：" +
          b.children.map(function (c) { return c.detail; }).join("、");
        curve(X_BRANCH + W_BRANCH, by, X_LEAF, by, b.color);
        var sg = box(X_LEAF, y + h / 2 - sz.h / 2, sz.w, sz.h, "#ffffff", "#e8dcca", stripLines(b), null,
          { fontSize: 22, kai: true, lineHeight: 36, letterSpacing: "2" });
        bindIcon(sg, detail);
        svg.appendChild(sg);
      } else {
        var cy0 = y;
        b.children.forEach(function (c) {
          var ch = leafH(c);
          curve(X_BRANCH + W_BRANCH, by, X_LEAF, cy0 + ch / 2, b.color);
          var cg = box(X_LEAF, cy0, labelW(c), ch, "#ffffff", "#e8dcca", [c.label], c.sub || null);
          bindIcon(cg, c.detail || c.label);
          svg.appendChild(cg);
          cy0 += ch + GAP_Y;
        });
      }
      y += h + GAP_Y * 3;
    });

    function bindIcon(g, detail) {
      g.addEventListener("click", function () {
        var boxEl = svg.parentNode.parentNode.querySelector(".inspector");
        if (boxEl) boxEl.innerHTML = detail;
      });
    }

    var wrap = el("div", "map-wrap");
    wrap.appendChild(svg);
    return wrap;
  }

  function tint(hex) {
    var n = parseInt(hex.slice(1), 16);
    var r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    return "rgba(" + r + "," + g + "," + b + ",0.14)";
  }

  /* ---------------- 学一学 ---------------- */
  function renderExplore(panel, content, knowledge, goals, extras) {
    if (goals && goals.length) {
      panel.appendChild(sectionTitle("这节课要达成", goals.length + " 条目标 · 来自教材单元编排"));
      var ol = el("ol", "goal-list");
      goals.forEach(function (g) { ol.appendChild(el("li", null, g.text)); });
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
