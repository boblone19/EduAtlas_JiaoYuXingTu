/* ==========================================================================
   左栏公共导航 sideNav（D-258）
   --------------------------------------------------------------------------
   所有科目册页共用一套左栏：单元/章分组成「一行一个组头 + 组内若干条」，
   默认收拢，当前这一条所在的组自动展开，点组头开合，换条目时其余组自动收回。

   两种用法都走这里，只是 onPick 不同：
     · 切内容（语文 / 数学 / 英语）：onPick 换右栏
     · 滚锚点（物理 / 化学 / 历史）：条目给 href="#u3"，浏览器自己滚

   渲染规格：
     SideNav.render(nav, {
       mode: 'switch' | 'anchor',
       current: '当前条目的 id',
       items: [
         {t:'head', label:'第一单元·识字', count:'6 课'},        // 组头，开一组
         {t:'item', id:'chn-g1a-u2-l1', no:'1', label:'天地人', meta:'识字 · 知识点 12', href:'#u1'},
         {t:'note', text:'绿色「讲N」是课外专项……'}               // 组尾小字
       ],
       onPick: function(id){ ... }
     })
     · 第一条出现在任何 head 之前的条目会进一个「无组头」的组：一直展开、不画三角。
     · 想换当前项：SideNav.setCurrent(id)
   ========================================================================== */
window.SideNav = (function () {
  "use strict";

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  /* 小签（D-265 / D-285 / D-300）：课时行、单元行、组头都用这一处生成。
     it.tag 可以是字符串，也可以是 {text, cls, title}，或它们的数组（「内容拓展 2」+「知识扩展 1」并排）。 */
  function tagSpans(it) {
    var out = [];
    if (!it || !it.tag) return out;
    var tags = Array.isArray(it.tag) ? it.tag : [it.tag];
    tags.forEach(function (t) {
      var one = (t && t.text != null) ? t : { text: t };
      if (one.text == null || one.text === "") return;
      var sp = el("span", "tag" + (one.cls ? " " + one.cls : ""), one.text);
      if (one.title) sp.title = one.title;
      out.push(sp);
    });
    return out;
  }

  var state = { host: null, groups: [] };

  function openNode(g) {
    if (!g.wrap) return;
    g.wrap.classList.add("open");
    if (g.btn) g.btn.setAttribute("aria-expanded", "true");
  }
  function closeNode(g) {
    if (!g.wrap) return;
    g.wrap.classList.remove("open");
    if (g.btn) g.btn.setAttribute("aria-expanded", "false");
  }
  /* 展开后把这一组滚到左栏顶部：组头贴在底部时，铺出来的条目会全掉在视口外 */
  function scrollToGroup(g) {
    var nav = state.host;
    if (!g.wrap || !nav || !nav.scrollTo) return;
    var top = g.wrap.getBoundingClientRect().top - nav.getBoundingClientRect().top + nav.scrollTop;
    nav.scrollTo({ top: top - 2, behavior: "smooth" });
  }

  function render(host, spec) {
    if (!host) return;
    spec = spec || {};
    var items = spec.items || [];
    host.innerHTML = "";
    state.host = host;
    state.groups = [];

    /* 先按 head 切段。head 之前的条目落进无头组，保证顺序不乱。 */
    var raw = [], cur = null;
    items.forEach(function (it) {
      if (it.t === "head") {
        cur = { head: it, items: [] };
        raw.push(cur);
      } else {
        if (!cur) { cur = { head: null, items: [] }; raw.push(cur); }
        cur.items.push(it);
      }
    });

    raw.forEach(function (g) {
      var wrap = el("div", "ugrp" + (g.head ? "" : " nohead"));
      if (g.head) {
        var b = el("button", "uhead");
        b.type = "button";
        b.appendChild(el("span", "utitle", g.head.label));
        if (g.head.count) b.appendChild(el("span", "ucount", g.head.count));
        /* 组头也能挂小签（D-300）：物理、化学、历史、生物、初中语文这类「一册一页 + 单元锚点」的科目，
           知识扩展是单元级的，签就挂在单元组头上。 */
        tagSpans(g.head).forEach(function (sp) { b.appendChild(sp); });
        /* 组里没有条目（例如数学「实践 · 数学游戏」这种纯活动单元）就不画三角：
           画了能点、点开是空的，人只会以为页面坏了。整行此时只做一件事——进单元页。 */
        if (g.items.length) b.appendChild(el("i", "cv"));
        b.setAttribute("aria-expanded", "false");
        /* D-284：组头能带 id 时，整行分两个动作——点单元名进「整个单元」那一页，
           点右侧「N 课时 / 三角」只开合这一组。没带 id 的科目照旧整行开合，
           所以数学 / 英语这批页面不受影响。 */
        if (g.head.id && spec.onHead) {
          b.classList.add("has-page");
          /* 不要用 title：那会把按钮的可访问名整条替换成提示语，读屏读不到单元名 */
          b.setAttribute("aria-label", g.head.label + (g.head.count ? "，" + g.head.count : "") + "；点单元名看整个单元");
        }
        b.onclick = function (ev) {
          var t = ev.target;
          /* 空组：没有可展开的东西，整行就是「进整个单元」 */
          if (!g.items.length) {
            if (g.head.id && spec.onHead) spec.onHead(g.head.id);
            return;
          }
          var onToggle = t && t.closest && t.closest(".ucount, .cv");
          if (g.head.id && spec.onHead && !onToggle) { spec.onHead(g.head.id); return; }
          if (wrap.classList.contains("open")) { closeNode(g); return; }
          openNode(g);
          scrollToGroup(g);
        };
        wrap.appendChild(b);
        g.btn = b;
      }
      var body = el("div", "ubody");
      g.items.forEach(function (it) {
        if (it.t === "note") {
          body.appendChild(el("div", "side-note", it.text));
          return;
        }
        var n;
        if (it.href) {
          n = el("a", "lbtn");
          n.href = it.href;
        } else {
          n = el("button", "lbtn");
          n.type = "button";
        }
        n.dataset.id = it.id;
        if (it.cls) n.className += " " + it.cls;
        if (it.no != null) n.appendChild(el("span", "no", String(it.no)));
        n.appendChild(document.createTextNode(it.label));
        /* 可选小签（语文：宿主课后面的「内容拓展 N」「知识扩展 N」，可并排两个） */
        tagSpans(it).forEach(function (sp) { n.appendChild(sp); });
        if (it.meta) n.appendChild(el("span", "meta", it.meta));
        if (spec.onPick) {
          n.addEventListener("click", function () {
            /* 点哪一条哪一条就是当前：高亮不必各科自己再写一遍 */
            setCurrent(it.id);
            spec.onPick(it.id, n, it);
          });
        }
        body.appendChild(n);
      });
      wrap.appendChild(body);
      host.appendChild(wrap);
      g.wrap = wrap;
      g.body = body;
      state.groups.push(g);
    });

    /* 整栏的说明条放在所有组之外：跟着组收拢就会被藏起来，而它讲的是整栏的读法 */
    if (spec.note) host.appendChild(el("div", "side-note", spec.note));

    setCurrent(spec.current);
  }

  /* 高亮 + 只留当前组展开。target 可以是 id，也可以是条目 DOM（语文切课时会拿到按钮）
     组头也能当当前项（D-284：语文点单元名进单元页，此时组头高亮、组内条目都不亮） */
  function setCurrent(id, opts) {
    opts = opts || {};
    if (id == null) return;
    var target = null, g, headHit = null;
    for (var i = 0; i < state.groups.length; i++) {
      g = state.groups[i];
      if (g.btn) g.btn.classList.remove("on");
      Array.prototype.forEach.call(g.body.querySelectorAll(".lbtn"), function (b) {
        var on = b.dataset.id === String(id);
        b.classList.toggle("on", on);
        if (on) target = b;
      });
      if (g.head && g.head.id && String(g.head.id) === String(id)) headHit = g;
      closeNode(g);
    }
    if (headHit) {
      headHit.btn.classList.add("on");
      openNode(headHit);
      if (opts.scroll && headHit.btn.scrollIntoView) headHit.btn.scrollIntoView({ block: "nearest" });
      return;
    }
    if (!target) return;
    var grp = target.parentNode.parentNode;
    for (var j = 0; j < state.groups.length; j++) {
      if (state.groups[j].wrap === grp) { openNode(state.groups[j]); break; }
    }
    if (opts.scroll && target.scrollIntoView) target.scrollIntoView({ block: "nearest" });
  }

  return { render: render, setCurrent: setCurrent };
})();
