/* 知识扩展卡渲染器（D-301）：给「一册一页 + 单元锚点」的科目共用。
   物理 / 化学 / 历史 / 生物（以及将来的初中语文）右栏没有可切换的面板，
   所以卡不做页签，做成每个单元末尾一个默认收起的块，左栏单元组头挂一枚紫签。

   用法（各模板里）：
     var b = ExtraCards.block(unit);  if (b) article.appendChild(b);
     items.push({ t:'head', ..., tag: ExtraCards.navTag(unit) });
   没有 extras 的单元：block() 返回 null、navTag() 返回 null——页面照旧，不出现「0 张」。 */
window.ExtraCards = (function () {
  "use strict";

  function has(u) { return !!(u && u.extras && u.extras.length); }

  function el(t, c, txt) {
    var n = document.createElement(t);
    if (c) n.className = c;
    if (txt != null) n.textContent = txt;
    return n;
  }

  /* 左栏组头的小签文案：1 张就只写「知识扩展」，多张才带数字 */
  function navTag(u) {
    if (!has(u)) return null;
    var n = u.extras.length;
    return [{ text: n > 1 ? "知识扩展 " + n : "知识扩展", cls: "tag-ext",
              title: "这一单元有 " + n + " 张知识扩展卡（选修 · 非课本内容）" }];
  }

  function block(u) {
    if (!has(u)) return null;
    var d = document.createElement("details");
    d.className = "unit-ext";

    var sm = document.createElement("summary");
    sm.appendChild(document.createTextNode("知识扩展"));
    sm.appendChild(el("em", null,
      "选修 · 非课本内容　" + u.extras.length + " 张 · 不计课数 / 不进检索 / 不判分"));
    d.appendChild(sm);

    var g = el("div", "ex-grid");
    u.extras.forEach(function (c) {
      var box = el("div", "ex");
      box.appendChild(el("span", "tag", c.tag || "知识扩展"));
      if (c.star) {
        var s = el("div", "star-chip ex-star",
          "★★★★★".slice(0, c.star) + "☆☆☆☆☆".slice(0, 5 - c.star));
        s.title = c.star + " 星（1 星最好懂，5 星最难）";
        box.appendChild(s);
      }
      box.appendChild(el("h4", null, c.title));
      box.appendChild(el("p", null, c.body));
      if (c.ask) box.appendChild(el("div", "ask", "问一问：" + c.ask));
      g.appendChild(box);
    });
    d.appendChild(g);
    return d;
  }

  return { has: has, navTag: navTag, block: block };
})();
