/* 错题本 · 语文和数学共用（纯本地，localStorage；file:// 下可用，同一台机器的所有页面共享）
   存储形状：{ "<科目>|<册>|<课或单元>|<类型>|<题面>": {subject,book,ref,kind,prompt,answer,mine,page,n,ts} }
   同一道题反复错只累加次数，不重复占位。隐私模式或存储被禁时降级成内存（本次会话有效）。 */
(function () {
  "use strict";

  var KEY = "es.wrong.v1";
  var LIMIT = 300;                 // 总量上限，超了淘汰最久没碰的
  var mem = {};                    // 降级用
  var ok = null;

  function available() {
    if (ok !== null) return ok;
    try {
      localStorage.setItem("__es_probe", "1");
      localStorage.removeItem("__es_probe");
      ok = true;
    } catch (e) { ok = false; }
    return ok;
  }

  function readAll() {
    if (!available()) return mem;
    try {
      var raw = localStorage.getItem(KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (e) { return {}; }
  }

  function writeAll(obj) {
    if (!available()) { mem = obj; return; }
    try { localStorage.setItem(KEY, JSON.stringify(obj)); } catch (e) { mem = obj; }
  }

  function keyOf(r) {
    return [r.subject, r.book, r.ref || "", r.kind || "", r.prompt].join("|");
  }

  function add(rec) {
    if (!rec || !rec.prompt) return;
    var all = readAll(), k = keyOf(rec), now = Date.now();
    if (all[k]) {
      all[k].n = (all[k].n || 1) + 1;
      all[k].ts = now;
      if (rec.mine) all[k].mine = rec.mine;
    } else {
      all[k] = {
        subject: rec.subject, book: rec.book, ref: rec.ref || "", kind: rec.kind || "",
        prompt: rec.prompt, answer: rec.answer, mine: rec.mine || "",
        page: rec.page || null, opts: rec.opts || null, n: 1, ts: now
      };
    }
    var keys = Object.keys(all);
    if (keys.length > LIMIT) {
      keys.sort(function (a, b) { return all[a].ts - all[b].ts; });
      keys.slice(0, keys.length - LIMIT).forEach(function (k2) { delete all[k2]; });
    }
    writeAll(all);
  }

  function list(filter) {
    filter = filter || {};
    var all = readAll();
    return Object.keys(all).map(function (k) { return all[k]; })
      .filter(function (r) {
        if (filter.subject && r.subject !== filter.subject) return false;
        if (filter.book && r.book !== filter.book) return false;
        if (filter.ref && r.ref !== filter.ref) return false;
        return true;
      })
      .sort(function (a, b) { return b.ts - a.ts; });
  }

  function count(filter) { return list(filter).length; }

  /* 按单条删：答对了就把这道从错题本里拿掉，错题本才会缩，不是只增 */
  function remove(rec) {
    if (!rec || !rec.prompt) return false;
    var all = readAll(), k = keyOf(rec);
    if (!all[k]) return false;
    delete all[k];
    writeAll(all);
    return true;
  }

  function clear(filter) {
    if (!filter || !Object.keys(filter).length) { writeAll({}); return; }
    var all = readAll();
    list(filter).forEach(function (r) { delete all[keyOf(r)]; });
    writeAll(all);
  }

  function relTime(ts) {
    var d = Math.floor((Date.now() - ts) / 1000);
    if (d < 60) return "刚刚";
    if (d < 3600) return Math.floor(d / 60) + " 分钟前";
    if (d < 86400) return Math.floor(d / 3600) + " 小时前";
    if (d < 86400 * 30) return Math.floor(d / 86400) + " 天前";
    var t = new Date(ts);
    return (t.getMonth() + 1) + " 月 " + t.getDate() + " 日";
  }

  /* ---------------- 四选一重练引擎（两个科目共用） ---------------- */
  function shuffle(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function replay(items, opts) {
    var host = opts.host;
    var pool = shuffle(items).slice(0, 8);
    var i = 0, right = 0;
    host.innerHTML = "";

    function step() {
      host.innerHTML = "";
      if (i >= pool.length) {
        var box = document.createElement("div");
        box.className = "wb-done";
        box.textContent = "重练结束：答对 " + right + " / " + pool.length + " 题";
        host.appendChild(box);
        var again = document.createElement("button");
        again.className = "wb-btn";
        again.textContent = "再来一遍";
        again.onclick = function () { i = 0; right = 0; pool = shuffle(items).slice(0, 8); step(); };
        host.appendChild(again);
        var back = document.createElement("button");
        back.className = "wb-btn ghost";
        back.textContent = "回到错题清单";
        back.onclick = function () { opts.onBack(); };
        host.appendChild(back);
        return;
      }
      var it = pool[i];
      var big = typeof opts.bigSubject === "function" ? opts.bigSubject(it) : opts.bigSubject;
      var bar = document.createElement("div");
      bar.className = "wb-bar";
      bar.textContent = "第 " + (i + 1) + " / " + pool.length + " 题　·　答对 " + right;
      host.appendChild(bar);

      var q = document.createElement("div");
      q.className = "wb-q" + (big ? " big" : "");
      q.textContent = it.prompt;
      host.appendChild(q);

      var ask = document.createElement("div");
      ask.className = "wb-ask";
      ask.textContent = (typeof opts.ask === "function" ? opts.ask(it) : opts.ask) || "";
      host.appendChild(ask);

      var box = document.createElement("div");
      box.className = "wb-opts";
      var locked = false;
      shuffle(opts.makeOptions(it)).forEach(function (o) {
        var b = document.createElement("button");
        b.className = "wb-opt";
        b.textContent = o;
        b.onclick = function () {
          if (locked) return;
          locked = true;
          var good = o === String(it.answer);
          b.classList.add(good ? "ok" : "bad");
          Array.prototype.forEach.call(box.children, function (x) {
            x.disabled = true;
            if (x.textContent === String(it.answer)) x.classList.add("ok");
          });
          if (good) right++;
          else add({ subject: it.subject, book: it.book, ref: it.ref, kind: it.kind, prompt: it.prompt, answer: it.answer, mine: o, page: it.page, opts: it.opts });
          i++;
          setTimeout(step, good ? 520 : 1100);
        };
        box.appendChild(b);
      });
      host.appendChild(box);
    }
    step();
  }

  /* ---------------- 面板 ---------------- */
  /* 蒙层 + 标题 + 内容区：按册面板和跨册面板共用这一层壳 */
  function makeShell(title) {
    var mask = document.createElement("div");
    mask.className = "wb-mask";
    var box = document.createElement("div");
    box.className = "wb-box";
    var head = document.createElement("div");
    head.className = "wb-head";
    var h = document.createElement("h3");
    h.textContent = title;
    head.appendChild(h);
    var x = document.createElement("button");
    x.className = "wb-x";
    x.textContent = "×";
    x.onclick = close;
    head.appendChild(x);
    box.appendChild(head);
    var body = document.createElement("div");
    body.className = "wb-body";
    box.appendChild(body);
    mask.appendChild(box);
    document.body.appendChild(mask);
    mask.addEventListener("click", function (e) { if (e.target === mask) close(); });
    document.addEventListener("keydown", onEsc);

    function onEsc(e) { if (e.key === "Escape") close(); }
    function close() {
      document.removeEventListener("keydown", onEsc);
      if (mask.parentNode) mask.parentNode.removeChild(mask);
    }
    return { body: body, close: close };
  }

  function openPanel(cfg) {
    // cfg: {subject, book, ref?, title, ask, makeOptions, jumpHref(item), bigSubject}
    var items = list({ subject: cfg.subject, book: cfg.book });
    var shell = makeShell(cfg.title);
    var body = shell.body, close = shell.close;

    function renderList() {
      items = list({ subject: cfg.subject, book: cfg.book });
      body.innerHTML = "";
      if (!items.length) {
        var empty = document.createElement("div");
        empty.className = "wb-empty";
        empty.textContent = cfg.emptyText || "这里还没有错题。做错的题会自动记到这里，下次打开还在。";
        body.appendChild(empty);
        return;
      }
      var tip = document.createElement("div");
      tip.className = "wb-tip";
      tip.textContent = "共 " + items.length + " 道（同一道题反复错只算一条，右侧是错的次数）";
      body.appendChild(tip);

      var table = document.createElement("div");
      table.className = "wb-list";
      items.forEach(function (r) {
        var row = document.createElement("div");
        row.className = "wb-row";

        var main = document.createElement("div");
        main.className = "wb-main";
        var p = document.createElement("b");
        p.textContent = r.prompt;
        main.appendChild(p);
        var ans = document.createElement("span");
        ans.className = "wb-ans";
        ans.textContent = r.answer;
        main.appendChild(ans);
        if (r.mine && r.mine !== r.answer) {
          var mine = document.createElement("span");
          mine.className = "wb-mine";
          mine.textContent = "你选过 " + r.mine;
          main.appendChild(mine);
        }
        var meta = document.createElement("span");
        meta.className = "wb-meta";
        meta.textContent = (r.page ? "教材 p" + r.page + " · " : "") + relTime(r.ts);
        main.appendChild(meta);
        row.appendChild(main);

        var right = document.createElement("div");
        right.className = "wb-right";
        var n = document.createElement("span");
        n.className = "wb-n";
        n.textContent = "×" + (r.n || 1);
        n.title = "错了 " + (r.n || 1) + " 次";
        right.appendChild(n);
        if (cfg.jumpHref) {
          var go = document.createElement("a");
          go.className = "wb-go";
          go.href = cfg.jumpHref(r);
          go.textContent = "去看看";
          right.appendChild(go);
        }
        row.appendChild(right);
        table.appendChild(row);
      });
      body.appendChild(table);

      var acts = document.createElement("div");
      acts.className = "wb-acts";
      var rp = document.createElement("button");
      rp.className = "wb-btn";
      rp.textContent = "重练这 " + Math.min(8, items.length) + " 道";
      rp.onclick = function () {
        body.innerHTML = "";
        replay(items, {
          host: body, ask: cfg.ask, makeOptions: cfg.makeOptions, bigSubject: cfg.bigSubject,
          onBack: renderList
        });
      };
      acts.appendChild(rp);

      var cl = document.createElement("button");
      cl.className = "wb-btn ghost";
      cl.textContent = "清空本册错题";
      cl.onclick = function () {
        if (window.confirm("清空这一册的全部错题（" + items.length + " 条），清空后无法恢复，确定吗？")) {
          clear({ subject: cfg.subject, book: cfg.book });
          renderList();
          if (cfg.onChange) cfg.onChange();
        }
      };
      acts.appendChild(cl);
      body.appendChild(acts);
    }

    renderList();
    return { close: close, refresh: renderList };
  }

  /* ---------------- 跨册汇总 ---------------- */
  /* 门户页没有各科题库，重练只能按答案的形状造干扰项：
     纯数字 → 加减 1、加减 10；带声调的拼音 → 同音节换声调；还不够就从别的错题答案里借。 */
  var TONE = (function () {
    var sets = [["a", "ā", "á", "ǎ", "à"], ["e", "ē", "é", "ě", "è"], ["i", "ī", "í", "ǐ", "ì"],
                ["o", "ō", "ó", "ǒ", "ò"], ["u", "ū", "ú", "ǔ", "ù"], ["ü", "ǖ", "ǘ", "ǚ", "ǜ"]], m = {};
    sets.forEach(function (s) {
      for (var i = 1; i < s.length; i++) m[s[i]] = s;
    });
    return m;
  })();

  function tonesOf(py) {
    for (var i = 0; i < py.length; i++) {
      var s = TONE[py[i]];
      if (s) {
        return [1, 2, 3, 4].map(function (k) { return py.slice(0, i) + s[k] + py.slice(i + 1); });
      }
    }
    return [];
  }

  function numOptions(ans) {
    var v = parseFloat(ans);
    if (!isFinite(v)) return [];
    var d = (String(ans).split(".")[1] || "").length, out = [];
    [v + 1, v - 1, v + 10, v - 10].forEach(function (c) {
      var s = c.toFixed(d);
      if (c > 0 && s !== ans && out.indexOf(s) < 0) out.push(s);
    });
    return out.slice(0, 3);
  }

  function defaultOptions(it) {
    var ans = String(it.answer);
    var opts = /^-?\d+(\.\d+)?$/.test(ans) ? numOptions(ans) : tonesOf(ans);
    if (opts.length < 3) {
      list({}).forEach(function (r) {
        var a = String(r.answer);
        if (a !== ans && opts.indexOf(a) < 0 && opts.length < 3) opts.push(a);
      });
    }
    return [ans].concat(opts.slice(0, 3));
  }

  function openAll(cfg) {
    cfg = cfg || {};
    var name = cfg.bookName || function (s, b) { return b; };
    var shell = makeShell(cfg.title || "错题本 · 全部册次");
    var body = shell.body;
    var items = [];

    function renderList() {
      items = list({});
      body.innerHTML = "";
      if (!items.length) {
        var empty = document.createElement("div");
        empty.className = "wb-empty";
        empty.textContent = "还没有错题。去任意一册做几道（认字辨调、算一算），做错的会自动记到这里。";
        body.appendChild(empty);
        return;
      }

      // 先按「册」数一遍，给家长一个总览
      var order = [], by = {};
      items.forEach(function (r) {
        var k = r.subject + "|" + r.book;
        if (!by[k]) { by[k] = 0; order.push(k); }
        by[k]++;
      });
      var tip = document.createElement("div");
      tip.className = "wb-tip";
      tip.textContent = "共 " + items.length + " 道，分散在 " + order.length + " 册：" +
        order.map(function (k) {
          var q = k.split("|");
          return name(q[0], q[1]) + " " + by[k] + " 道";
        }).join(" · ");
      body.appendChild(tip);

      var table = document.createElement("div");
      table.className = "wb-list";
      items.forEach(function (r) {
        var row = document.createElement("div");
        row.className = "wb-row";
        var main = document.createElement("div");
        main.className = "wb-main";
        var tag = document.createElement("span");
        tag.className = "wb-tag";
        tag.textContent = name(r.subject, r.book);
        var p = document.createElement("b");
        p.textContent = r.prompt;
        var ans = document.createElement("span");
        ans.className = "wb-ans";
        ans.textContent = r.answer;
        var meta = document.createElement("span");
        meta.className = "wb-meta";
        meta.textContent = (r.page ? "p" + r.page + " · " : "") + relTime(r.ts);
        main.appendChild(tag); main.appendChild(p); main.appendChild(ans); main.appendChild(meta);
        row.appendChild(main);

        var right = document.createElement("div");
        right.className = "wb-right";
        var n = document.createElement("span");
        n.className = "wb-n";
        n.textContent = "×" + (r.n || 1);
        right.appendChild(n);
        if (cfg.jumpHref) {
          var go = document.createElement("a");
          go.className = "wb-go";
          go.href = cfg.jumpHref(r);
          go.textContent = "去看看";
          right.appendChild(go);
        }
        row.appendChild(right);
        table.appendChild(row);
      });
      body.appendChild(table);

      var acts = document.createElement("div");
      acts.className = "wb-acts";
      var rp = document.createElement("button");
      rp.className = "wb-btn";
      rp.textContent = "混着重练 " + Math.min(8, items.length) + " 道";
      rp.onclick = function () {
        body.innerHTML = "";
        replay(items, {
          host: body,
          ask: function (x) { return x.subject === "chn" ? "这个字念什么？" : "这道题等于多少？"; },
          makeOptions: cfg.makeOptions || defaultOptions,
          bigSubject: function (x) { return x.subject === "chn"; },
          onBack: renderList
        });
      };
      acts.appendChild(rp);

      var cl = document.createElement("button");
      cl.className = "wb-btn ghost";
      cl.textContent = "清空全部错题";
      cl.onclick = function () {
        if (window.confirm("清空所有册次的错题（" + items.length + " 道），清空后无法恢复，确定吗？")) {
          clear({});
          renderList();
          if (cfg.onChange) cfg.onChange();
        }
      };
      acts.appendChild(cl);
      body.appendChild(acts);
    }

    renderList();
    return { close: shell.close, refresh: renderList };
  }

  function badgeHost(host, filter) {
    var b = document.createElement("button");
    b.className = "wb-badge";
    b.onclick = filter.onClick;
    function paint() {
      var n = count({ subject: filter.subject, book: filter.book });
      b.textContent = "错题 " + n + " 道";
      b.classList.toggle("on", n > 0);
    }
    paint();
    host.appendChild(b);
    return { paint: paint };
  }

  window.WrongBook = {
    add: add, list: list, count: count, clear: clear, remove: remove,
    openPanel: openPanel, openAll: openAll, badge: badgeHost,
    replay: replay, defaultOptions: defaultOptions, available: available
  };
})();
