/* 拼一拼（圆的面积）：把圆等分成 n 份，剪开拼成近似长方形。六上 p60–61。
 * 自写，不抽技能里的 circleAngles —— 那是初中圆心角/圆周角的图，背后整套 geo 标注工具（见 D-041）。
 * 依赖：页面里的 el()（同一个全局作用域）。 */

var CIRC_STEPS = [4, 8, 16, 32, 64];

function circPt(cx, cy, r, deg){
  var a = deg * Math.PI / 180;
  return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
}

// 扇形路径：尖在 (cx, cy)，弧从 a0 到 a1（度，按屏幕顺时针增大）
function circSector(cx, cy, r, a0, a1){
  var p0 = circPt(cx, cy, r, a0), p1 = circPt(cx, cy, r, a1);
  var big = (a1 - a0) > 180 ? 1 : 0;
  function f(v){ return Math.round(v * 10) / 10; }
  return 'M' + f(cx) + ',' + f(cy) + 'L' + f(p0[0]) + ',' + f(p0[1])
    + 'A' + f(r) + ',' + f(r) + ' 0 ' + big + ' 1 ' + f(p1[0]) + ',' + f(p1[1]) + 'Z';
}

/* 把 n 份扇形拼成近似长方形：
 * 上排 m = n/2 份尖朝下（尖在 y = y0 + r，弧贴在 y = y0），
 * 下排 m 份尖朝上（尖在 y = y0，弧贴在 y = y0 + r），横向错开 s/2 插进上排的缝里。
 * 于是总宽 ≈ m·s = πr，总高 = r，面积正好还是那个圆。 */
function renderCirc(u, box){
  var conf = u.circ || {};
  var STEPS = conf.steps || CIRC_STEPS;
  var st = u._circ = u._circ || { i: Math.max(0, STEPS.indexOf(conf.step || 8)) };
  if(st.i >= STEPS.length) st.i = STEPS.length - 1;

  var R = 100;                         // 1 cm = 10 px，教材那个例子半径 10 cm
  var CM = conf.cm || 10;
  var PIV = 3.14;                      // 教材用 3.14，读数一栏里统一用它，两条路的数才对得上
  var VB_W = 600, VB_H = 386;
  var OX = 150, OY = 118;              // 圆
  var X0 = 100, Y0 = 262;              // 拼图左上角（虚线框）
  var PI = Math.PI;

  var wrap = el('div','circ-wrap'), board = el('div','circ-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox', '0 0 ' + VB_W + ' ' + VB_H);
  svg.setAttribute('width', VB_W);
  svg.setAttribute('height', VB_H);
  svg.style.width = '100%';
  svg.style.maxWidth = VB_W + 'px';
  board.appendChild(svg);
  var side = el('div','circ-side');
  wrap.appendChild(board); wrap.appendChild(side);
  box.appendChild(wrap);

  function node(tag, attrs, cls, text){
    var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for(var k in attrs) e.setAttribute(k, attrs[k]);
    if(cls) e.setAttribute('class', cls);
    if(text != null) e.textContent = text;
    svg.appendChild(e);
    return e;
  }

  // 读数卡
  var card = el('div','circ-card');
  var sN = el('div','circ-stat'), sAng = el('div','circ-stat');
  [['等分份数', sN], ['每份圆心角', sAng]].forEach(function(p){
    p[1].appendChild(el('span', null, p[0]));
    p[1].appendChild(el('b'));
    card.appendChild(p[1]);
  });
  var reply = el('div','circ-reply');
  card.appendChild(reply);

  var ctrl = el('div','circ-card');
  var row = el('div','circ-row');
  row.appendChild(document.createTextNode('把圆剪成 '));
  var bN = el('b');
  row.appendChild(bN);
  row.appendChild(document.createTextNode(' 份'));
  var range = el('input','circ-range');
  range.type = 'range';
  range.min = 0; range.max = STEPS.length - 1; range.step = 1;
  var ticks = el('div','circ-ticks'), tickEls = [];
  STEPS.forEach(function(v, i){
    var t = el('span', i === st.i ? 'on' : null, v);
    t.onclick = function(){ st.i = i; range.value = i; draw(); };
    tickEls.push(t);
    ticks.appendChild(t);
  });
  ctrl.appendChild(row); ctrl.appendChild(range); ctrl.appendChild(ticks);

  var calc = el('div','circ-card circ-calc');
  side.appendChild(card); side.appendChild(ctrl); side.appendChild(calc);

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var n = STEPS[st.i], m = n / 2, d = 360 / n, s = 2 * PI * R / n;
    tickEls.forEach(function(t, i){ t.className = i === st.i ? 'on' : ''; });

    // ── 圆：n 份，上半 n/2 份蓝（去拼上排），下半 n/2 份橙（去拼下排）
    node('circle', { cx: OX, cy: OY, r: R }, 'circ-ring');
    for(var i = 0; i < n; i++){
      var a0 = -180 + i * d, a1 = a0 + d;      // 从左边 -180° 顺时针：前 m 份正好是上半圆
      node('path', { d: circSector(OX, OY, R, a0, a1) }, i < m ? 'circ-src' : 'circ-src alt');
    }
    node('circle', { cx: OX, cy: OY, r: 3.4 }, 'circ-dot');
    node('text', { x: OX - 5, y: OY + 20 }, 'circ-lab', 'O');
    node('text', { x: OX, y: OY - R - 10 }, 'circ-lab mid', 'n = ' + n + ' 份');

    // ── 拼图：虚线框先画，扇形压在上面（右端要多留 s/2，下排错开半格）
    var BOXW = m * s + s / 2;
    node('rect', { x: X0, y: Y0, width: BOXW, height: R }, 'circ-box');
    for(var k = 0; k < m; k++){
      var cUp = X0 + k * s + s / 2;                        // 上排：尖朝下
      node('path', { d: circSector(cUp, Y0 + R, R, -90 - d / 2, -90 + d / 2) }, 'circ-fit');
    }
    for(var j = 0; j < m; j++){
      var cDn = X0 + j * s + s;                            // 下排：尖朝上，错开 s/2
      node('path', { d: circSector(cDn, Y0, R, 90 - d / 2, 90 + d / 2) }, 'circ-fit alt');
    }
    node('text', { x: X0 + BOXW / 2, y: Y0 - 12 }, 'circ-lab mid', '长 ≈ πr = ' + round(PIV * CM, 2) + ' cm');
    node('text', { x: X0 + BOXW + 12, y: Y0 + R / 2 + 5 }, 'circ-lab', '宽 = r');

    // ── 读数
    sN.lastChild.textContent = n + ' 份';
    sAng.lastChild.textContent = round(d, 1) + '°';
    bN.textContent = String(n);
    var wav = 1 - Math.sin(d * PI / 360) / (d * PI / 360);   // 边缘还差多少（弦 vs 弧）
    var words = n <= 4 ? '份数太少，边缘的尖很明显，离长方形还远。'
      : n <= 8 ? '能看出 8 个尖，但已经像长方形了。'
      : n <= 16 ? '尖变密了，长边几乎直了。'
      : n <= 32 ? '看着就是长方形了——教材说「越来越接近」。'
      : '几乎看不出锯齿。再分下去也只是更平。';
    reply.textContent = words;

    calc.innerHTML = '';
    calc.appendChild(el('div','circ-row', '拼成的长方形'));
    var l1 = el('div','circ-line');
    l1.appendChild(el('span', null, '长 ' + round(PIV * CM, 2) + ' × 宽 ' + CM));
    l1.appendChild(el('b', null, round(PIV * CM * CM, 1) + ' cm²'));
    calc.appendChild(l1);
    var l2 = el('div','circ-line');
    l2.appendChild(el('span', null, 'πr² = 3.14 × ' + CM + '²'));
    l2.appendChild(el('b', null, round(PIV * CM * CM, 1) + ' cm²'));
    calc.appendChild(l2);
    calc.appendChild(el('div','circ-note',
      '两条路算出同一个数。教材 p60 用小方格数出来约 310 cm²，比 314 少一点——方格不够细。'
      + '份数越多，这条边越直。' + (n >= 32 ? '（边缘偏差约 ' + (wav * 100).toFixed(2) + '%）' : '')));
  }

  function round(v, k){ var p = Math.pow(10, k); return Math.round(v * p) / p; }

  range.oninput = function(){ st.i = Number(range.value); draw(); };
  draw();

  box.appendChild(el('div','circ-tip',
    '教材 p' + (conf.page || 61) + '：把圆等分成若干份，剪开后拼一拼——上半圆的份拼上排（蓝），下半圆的份拼下排（橙），'
    + '份数越多，拼出的图形越接近长方形，于是「长 × 宽」就是「πr × r」。'
    + '拼成的图形比圆矮一半，是因为它的高正好只有半径 r——面积没变，只是形状变了。'
    + '这里取 r = ' + CM + ' cm，也就是教材 p60 那个圆。'));
}
