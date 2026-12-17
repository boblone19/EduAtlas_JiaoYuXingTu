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
        page: rec.page || null, n: 1, ts: now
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
      var bar = document.createElement("div");
      bar.className = "wb-bar";
      bar.textContent = "第 " + (i + 1) + " / " + pool.length + " 题　·　答对 " + right;
      host.appendChild(bar);

      var q = document.createElement("div");
      q.className = "wb-q" + (opts.bigSubject ? " big" : "");
      q.textContent = it.prompt;
      host.appendChild(q);

      var ask = document.createElement("div");
      ask.className = "wb-ask";
      ask.textContent = opts.ask || "";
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
          else add({ subject: it.subject, book: it.book, ref: it.ref, kind: it.kind, prompt: it.prompt, answer: it.answer, mine: o, page: it.page });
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
  function openPanel(cfg) {
    // cfg: {subject, book, ref?, title, ask, makeOptions, jumpHref(item), bigSubject}
    var items = list({ subject: cfg.subject, book: cfg.book });
    var mask = document.createElement("div");
    mask.className = "wb-mask";

    var box = document.createElement("div");
    box.className = "wb-box";

    var head = document.createElement("div");
    head.className = "wb-head";
    var h = document.createElement("h3");
    h.textContent = cfg.title;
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
    add: add, list: list, count: count, clear: clear,
    openPanel: openPanel, badge: badgeHost, replay: replay, available: available
  };
})();
