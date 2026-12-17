/* 旋转（M4.10）：方格纸上把一个三角形绕 O 点转，看得见「O 不动、离 O 的距离不变、方向转了四分之一圈」。
 *
 * 这件是手写的，不是从技能里抽的：技能的 rotateFigure 要连带拖进 500 多行 geo 工具
 * （名称避让、直角坐标系、刻度、角弧标注），而五上第四单元只需要「方格纸 + 绕点转 + 对应点」。
 * 手写 200 行更贴教材，也不给页面带用不上的东西（D-039）。
 *
 * 由 build_math_web.py 注入，只有挂了 data/knowledge/<book>/unit_rot.json 的册才有这一段。
 * 依赖页面里的 el()（同一个全局作用域）。 */

var ROT_SHAPE = [[0, 0], [3, 0], [0, -2]];          // 相对 O 的三个顶点（格）；A 就是 O，照教材「三角尺绕点 O 转」
var ROT_NAMES = ["A", "B", "C"];
var ROT_NS = "http://www.w3.org/2000/svg";

/* 屏幕上顺时针为正：屏幕 y 向下、图纸 y 向上，所以这里用 (x,y) → (y,−x) 的约定 */
function rotTurn(p, deg) {
  var a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  return [p[0] * c + p[1] * s, -p[0] * s + p[1] * c];
}

function rotNum(v) {
  return Math.abs(v - Math.round(v)) < 1e-9 ? String(Math.round(v)) : v.toFixed(1);
}

function renderRot(u, box) {
  var conf = u.rot || {};
  var st = u._rot = u._rot || { angle: 0 };
  var N = conf.half || 4;                       // 半边长（格）：−N…N

  var wrap = el("div", "rot-wrap"), board = el("div", "rot-board");
  var svg = document.createElementNS(ROT_NS, "svg");
  svg.setAttribute("viewBox", "0 0 520 520");
  svg.setAttribute("width", 520);
  svg.setAttribute("height", 520);
  svg.style.width = "100%";
  svg.style.maxWidth = "520px";
  board.appendChild(svg);
  var side = el("div", "net-side");
  wrap.appendChild(board);
  wrap.appendChild(side);
  box.appendChild(wrap);

  var C = 260, CELL = C / (N + 0.6);
  function X(g) { return C + g * CELL; }
  function Y(g) { return C - g * CELL; }

  /* ---- 右侧：这一转 / 点去哪了 / 控制 ---- */
  var headCard = el("div", "net-card");
  var degLine = el("div", "rot-deg");
  headCard.appendChild(el("div", "net-row", "这一转"));
  headCard.appendChild(degLine);

  var mapCard = el("div", "net-card rot-map");

  var ctrl = el("div", "net-card");
  var row = el("div", "net-row", "转过的角度 ");
  var pct = el("b", null, "0°");
  row.appendChild(pct);
  var range = el("input", "net-range");
  range.type = "range"; range.min = 0; range.max = 360; range.step = 1; range.value = 0;
  var btns = el("div", "net-btns");
  var b90 = el("button", "net-btn primary", "转 90°");
  var b180 = el("button", "net-btn", "转 180°");
  var bReset = el("button", "net-btn", "复位");
  [b90, b180, bReset].forEach(function (b) { btns.appendChild(b); });
  ctrl.appendChild(row); ctrl.appendChild(range); ctrl.appendChild(btns);

  side.appendChild(headCard); side.appendChild(mapCard); side.appendChild(ctrl);

  /* ---- 画 ---- */
  function node(tag, attrs, cls) {
    var e = document.createElementNS(ROT_NS, tag);
    for (var k in attrs) if (attrs.hasOwnProperty(k)) e.setAttribute(k, attrs[k]);
    if (cls) e.setAttribute("class", cls);
    return e;
  }
  function line(a, b, cls) {
    svg.appendChild(node("line", { x1: a[0].toFixed(1), y1: a[1].toFixed(1), x2: b[0].toFixed(1), y2: b[1].toFixed(1) }, cls));
  }
  function poly(points, cls, close) {
    var d = "M" + points.map(function (q) { return q[0].toFixed(1) + "," + q[1].toFixed(1); }).join("L") + (close === false ? "" : "Z");
    svg.appendChild(node("path", { d: d }, cls));
  }
  function text(p, s, cls) {
    var t = node("text", { x: p[0].toFixed(1), y: (p[1] + 5).toFixed(1), "text-anchor": "middle" }, cls || "bd-label");
    t.textContent = s;
    svg.appendChild(t);
  }

  function draw() {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var th = st.angle;

    // 方格
    for (var g = -N; g <= N; g++) {
      line([X(g), Y(-N)], [X(g), Y(N)], "rot-grid");
      line([X(-N), Y(g)], [X(N), Y(g)], "rot-grid");
    }
    // 两条过 O 的轴，画粗一点，孩子好数格子
    line([X(-N), Y(0)], [X(N), Y(0)], "rot-axis");
    line([X(0), Y(-N)], [X(0), Y(N)], "rot-axis");

    var O = [C, C];
    var orig = ROT_SHAPE.map(function (p) { return [X(p[0]), Y(p[1])]; });
    var img = ROT_SHAPE.map(function (p) { return rotTurn(p, th); }).map(function (p) { return [X(p[0]), Y(p[1])]; });
    var moved = Math.abs(th) >= 0.5;

    if (moved) poly(img, "rot-fill-img");
    poly(orig, "rot-fill-src");
    poly(orig, "rot-edge-src");
    if (moved) poly(img, "rot-edge-img");

    // 对应点与中心的连线 + 角弧（弧挂在离 O 最远的那个顶点上）
    if (moved) {
      orig.forEach(function (p, i) {
        if (i === 0) return;                     // A 就是 O，连线长度为 0
        line(O, p, "rot-link");
        line(O, img[i], "rot-link on");
      });
      var mi = 1;
      ROT_SHAPE.forEach(function (p, i) { if (Math.hypot(p[0], p[1]) > Math.hypot(ROT_SHAPE[mi][0], ROT_SHAPE[mi][1])) mi = i; });
      var P = orig[mi], r = Math.min(64, Math.hypot(P[0] - C, P[1] - C) * 0.5);
      if (r > 20 && Math.abs(th) <= 200) {       // 转过 200° 的弧画出来是一大圈，反而挡住图形
        var a0 = Math.atan2(C - P[1], P[0] - C), a1 = a0 - th * Math.PI / 180;
        var large = Math.abs(th) > 180 ? 1 : 0, sweep = th > 0 ? 0 : 1;
        var s0 = [C + r * Math.cos(a0), C - r * Math.sin(a0)];
        var s1 = [C + r * Math.cos(a1), C - r * Math.sin(a1)];
        svg.appendChild(node("path", {
          d: "M" + s0[0].toFixed(1) + "," + s0[1].toFixed(1) +
             "A" + r.toFixed(1) + "," + r.toFixed(1) + " 0 " + large + " " + sweep + " " + s1[0].toFixed(1) + "," + s1[1].toFixed(1)
        }, "rot-arc"));
      }
    }

    // 顶点标签：从 O 的方向往外推一点，避免压住图形；A 就是 O，不另标
    ROT_SHAPE.forEach(function (p, i) {
      if (i === 0) return;
      var q = rotTurn(p, th), L = Math.hypot(p[0], p[1]) || 1;
      text([X(p[0] * (1 + 0.34 / L)), Y(p[1] * (1 + 0.34 / L))], ROT_NAMES[i]);
      if (moved) text([X(q[0] * (1 + 0.38 / L)), Y(q[1] * (1 + 0.38 / L))], ROT_NAMES[i] + "′", "bd-label rot-lab-img");
    });

    // O 和它的标签（放在左上，别压住 A 那一片）
    svg.appendChild(node("circle", { cx: C, cy: C, r: 5 }, "rot-o"));
    text([C - 16, C - 14], "O");

    paint(th);
  }

  var BEAT = { 90: "正好四分之一圈", 180: "正好半圈", 270: "正好四分之三圈", 360: "整一圈，回到原地" };

  function paint(th) {
    degLine.textContent = "";
    var r = Math.round(th);
    degLine.appendChild(el("b", null, r + "°"));
    degLine.appendChild(el("span", null, r === 0 ? "（还没转）" : (BEAT[r] || "　滑块可以停在任意角度")));

    mapCard.innerHTML = "";
    mapCard.appendChild(el("div", "net-row", "顶点转到哪去了（坐标以 O 为原点，一格算 1）"));
    ROT_SHAPE.forEach(function (p, i) {
      var q = rotTurn(p, th);
      var line2 = el("div", "rot-line");
      line2.appendChild(el("span", null, ROT_NAMES[i] + (i === 0 ? "（就是 O）" : "") +
        "(" + rotNum(p[0]) + ", " + rotNum(p[1]) + ")"));
      line2.appendChild(el("i", null, "→"));
      line2.appendChild(el("b", null, ROT_NAMES[i] + "′(" + rotNum(q[0]) + ", " + rotNum(q[1]) + ")"));
      mapCard.appendChild(line2);
    });
    var far = ROT_SHAPE[1] || ROT_SHAPE[0];
    var d0 = Math.hypot(far[0], far[1]);
    mapCard.appendChild(el("div", "rot-note",
      "O" + ROT_NAMES[1] + " 一直是 " + rotNum(d0) + " 格：转多少度都不变，只是方向变了。这就是判断「转对了没有」的办法——" +
      "看每个点到 O 的距离是不是没变。"));
    range.value = Math.round(th);
    pct.textContent = Math.round(th) + "°";
  }

  var busy = false;
  function turnTo(target) {
    if (busy) return;
    busy = true;
    var from = st.angle, t0 = null, DUR = 460, done = false;
    function settle() {
      if (done) return;
      done = true; busy = false; draw();
    }
    function step(now) {
      if (done) return;
      if (t0 === null) t0 = now;
      var k = Math.min(1, (now - t0) / DUR), e = 1 - Math.pow(1 - k, 3);
      st.angle = from + (target - from) * e;
      draw();
      if (k < 1 && !done) requestAnimationFrame(step); else settle();
    }
    requestAnimationFrame(step);
    setTimeout(function () {                     // rAF 被节流时兜底
      if (done) return;
      done = true; busy = false; st.angle = target; draw();
    }, DUR + 140);
  }

  range.oninput = function () { st.angle = Number(range.value); draw(); };
  b90.onclick = function () { turnTo(st.angle + 90 > 360 ? 360 : st.angle + 90); };
  b180.onclick = function () { turnTo(st.angle + 180 > 360 ? 360 : st.angle + 180); };
  bReset.onclick = function () { turnTo(0); };

  draw();
  box.appendChild(el("div", "net-tip",
    "教材 p" + (conf.page || "?") + "：把三角尺在方格纸上按顺时针转 90°，位置怎么变？绕 O 点转，O 不动，每个点离 O 的距离不变。" +
    "先让孩子用手指比一比 A 会转到哪，再点「转 90°」对答案。这里不判对错——没有唯一答案，只有「转对没转对」。"));
}
