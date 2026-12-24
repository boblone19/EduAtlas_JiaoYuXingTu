/* 单元图谱块（D-329）：三科共用一份渲染，模板里只留一个调用点。
   调用：UnitGraph.block(g, {dir:'..', go:'../map3d-pair.html'}) —— g 是 unit_graph_block.json 里
   这一团那段（build_unit_graph_block.py 从 clean 图现算），页面一个数字都不重算。
   每条「先会 / 解锁」带 bid（目标册）与 prm（目标页面单元参数，就是那一页 ?u= 的值）时做成链接，
   点过去直接落在那一团，不用在册里翻。三科原来各抄一份同样的 DOM 代码，抄三份迟早会漂。 */
(function () {
  if (window.UnitGraph) return;

  function el(t, c, x) {
    var e = document.createElement(t);
    if (c) e.className = c;
    if (x != null) e.textContent = x;
    return e;
  }

  function href(dir, x) {
    return dir + "/" + x.bid + "/index.html?u=" + encodeURIComponent(x.prm);
  }

  function item(dir, x) {
    var cls = "ug-i" + (x.w >= 2 ? " hard" : "");
    var it, linked = x.bid && x.prm;
    if (linked) {
      it = el("a", cls + " ug-link");
      it.href = href(dir, x);
      it.title = "去「" + x.bk + " · " + (x.un || x.uid) + "」那一页";
    } else {
      it = el("div", cls);
    }
    var t = el("div", "ug-t");
    t.appendChild(el("span", "ug-b", x.bk));
    t.appendChild(el("span", "ug-u", x.un || x.uid));
    t.appendChild(el("span", "ug-w", x.w >= 2 ? "硬" : "软"));
    if (x.n > 1) t.appendChild(el("span", "ug-c", x.n + " 条"));
    it.appendChild(t);
    if (x.why) it.appendChild(el("div", "ug-why", x.why));
    return it;
  }

  function row(dir, k, list, empty) {
    var r = el("div", "ug-r");
    r.appendChild(el("span", "ug-k", k));
    var w = el("div", "ug-l");
    if (list && list.length) list.forEach(function (x) { w.appendChild(item(dir, x)); });
    else w.appendChild(el("div", "ug-empty", empty));
    r.appendChild(w);
    return r;
  }

  function block(g, opt) {
    if (!g) return null;
    opt = opt || {};
    var dir = opt.dir || "..";
    var box = el("div", "ug");
    var head = el("div", "ug-h");
    head.appendChild(el("b", null, "这一团在知识图谱里"));
    var bits = [g.n + " 个知识点"];
    if (g.inUnit) bits.push("团内 " + g.inUnit + " 条先修边");
    if (g.cp && g.cp.length) bits.push("先会 " + g.cp.length + " 团");
    if (g.co && g.co.length) bits.push("解锁 " + g.co.length + " 团");
    head.appendChild(el("span", "ug-n", bits.join(" · ")));
    var go = el("a", "ug-go", "在星系图里看");
    go.href = opt.go || (dir + "/map3d-pair.html");
    head.appendChild(go);
    box.appendChild(head);

    box.appendChild(row(dir, "先会", g.cp, "它本身就是一条线的起点：这一团没有上游门槛。"));
    box.appendChild(row(dir, "解锁", g.co, "这一团是收口：往后没有单元直接靠它站住。"));

    /* 只在图上的点：教材没有单独课时，册页上找不到它们——写清名字，读者才知道图里那几个是什么 */
    if (g.supNames && g.supNames.length) {
      var det = el("details", "ug-sup");
      det.appendChild(el("summary", null, "另有 " + g.supNames.length + " 个点只在图上（教材没有单独课时）"));
      g.supNames.forEach(function (n) { det.appendChild(el("div", "ug-sup-i", n)); });
      box.appendChild(det);
    }
    return box;
  }

  window.UnitGraph = {block: block, href: href};
})();
