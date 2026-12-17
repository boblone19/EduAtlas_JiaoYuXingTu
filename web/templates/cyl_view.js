/* 卷一卷（圆柱的侧面展开）：把缠在圆柱上的一圈纸沿高剪开、摊平成长方形。
 * 六下 p18 例 2 的原图。自写——技能里没有圆柱侧面展开（D-043）。
 * 依赖：页面里的 el()（同一个全局作用域）。 */

function renderCyl(u, box){
  var conf = u.cyl || {};
  var PX = 44;                          // 1 cm = 44 px
  var R_CM = conf.r || 1;               // 底面半径 1 cm（直径 2 cm，对齐教材 p19 练习三里的 2、6.28）
  var H_CM = conf.h || 3;
  var R = R_CM * PX, H = H_CM * PX;
  var PI = Math.PI;
  var CX = 46 + R, TOP = 64;            // 圆柱中心 x、顶面 y
  var CIR = 2 * PI * R;                 // 圆圈一圈的长度（像素）
  var FX = CX + R + 34;                 // 摊平后长方形的左边
  var RY = R * 0.30;                    // 顶面椭圆的短半轴
  var VB_W = Math.ceil(FX + CIR + 104), VB_H = Math.ceil(TOP + H + 54);
  var N = 36, seg = 2 * PI * R / N;

  var st = u._cyl = u._cyl || { p: 0 };

  var wrap = el('div', 'cyl-wrap'), board = el('div', 'cyl-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 ' + VB_W + ' ' + VB_H);
  svg.setAttribute('width', VB_W);
  svg.setAttribute('height', VB_H);
  svg.style.width = '100%';
  svg.style.maxWidth = VB_W + 'px';
  board.appendChild(svg);

  var side = el('div', 'cyl-side');
  wrap.appendChild(board);
  wrap.appendChild(side);
  box.appendChild(wrap);

  function node(tag, attrs, cls, text){
    var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for(var k in attrs) e.setAttribute(k, attrs[k]);
    if(cls) e.setAttribute('class', cls);
    if(text != null) e.textContent = text;
    svg.appendChild(e);
    return e;
  }
  function r1(v){ return Math.round(v * 10) / 10; }
  function r2(v){ return Math.round(v * 100) / 100; }

  /* ── 左侧读数卡 ── */
  var card = el('div', 'cyl-card');
  var sC = el('div', 'cyl-stat'), sS = el('div', 'cyl-stat');
  [['底面周长', sC], ['侧面积', sS]].forEach(function(pair){
    pair[1].appendChild(el('span', null, pair[0]));
    pair[1].appendChild(el('b'));
    card.appendChild(pair[1]);
  });
  var reply = el('div', 'cyl-reply');
  card.appendChild(reply);

  /* ── 滑块 ── */
  var ctrl = el('div', 'cyl-card');
  var row = el('div', 'cyl-row');
  row.appendChild(document.createTextNode('这张纸：'));
  var bState = el('b');
  row.appendChild(bState);
  var range = el('input', 'cyl-range');
  range.type = 'range'; range.min = 0; range.max = 100; range.step = 1;
  range.value = String(Math.round(st.p * 100));
  var ticks = el('div', 'cyl-ticks');
  [['卷在圆柱上', 0], ['剪开了', 34], ['摊平了', 100]].forEach(function(t){
    var s = el('span', null, t[0]);
    s.onclick = function(){ st.p = t[1] / 100; range.value = String(t[1]); draw(); };
    ticks.appendChild(s);
  });
  ctrl.appendChild(row); ctrl.appendChild(range); ctrl.appendChild(ticks);

  /* ── 算式卡 ── */
  var calc = el('div', 'cyl-card cyl-calc');
  side.appendChild(card); side.appendChild(ctrl); side.appendChild(calc);

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var p = st.p, CY = TOP + H;

    /* 圆柱本体：侧面 + 顶面 + 底面 */
    node('path', {
      d: 'M' + (CX - R) + ',' + TOP + 'L' + (CX - R) + ',' + CY
        + 'A' + R + ',' + RY + ' 0 0 0 ' + (CX + R) + ',' + CY
        + 'L' + (CX + R) + ',' + TOP + 'Z'
    }, 'cyl-body');

    /* 纸：36 条竖带，从「绕圆柱一圈」连续插值到「平铺的长方形」。
       卷着的时候，绕到后面的那半圈本来被圆柱挡住，所以等它离开圆柱再显形。 */
    for(var i = 0; i < N; i++){
      var u0 = -PI * R + i * seg, u1 = u0 + seg, um = (u0 + u1) / 2;
      var back = Math.cos(um / R) < 0;
      var op = back ? Math.min(1, Math.max(0, (p - 0.18) / 0.22)) : 1;
      if(op <= 0.01) continue;
      var xa = (1 - p) * (CX + R * Math.sin(u0 / R)) + p * (FX + u0 + PI * R);
      var xb = (1 - p) * (CX + R * Math.sin(u1 / R)) + p * (FX + u1 + PI * R);
      if(xb < xa){ var tmp = xa; xa = xb; xb = tmp; }
      node('rect', { x: r1(xa), y: TOP, width: Math.max(0.5, r1(xb - xa)), height: H, opacity: r1(op) }, 'cyl-paper');
    }

    /* 顶面椭圆压在纸带上面（纸带贴着侧面） */
    node('ellipse', { cx: CX, cy: TOP, rx: R, ry: RY }, 'cyl-top');
    /* 卷着的时候给纸补几道极淡的竖纹，看得出它是「绕了一圈的纸」而不是涂色的筒 */
    if(p < 0.25){
      for(var q = 1; q < N; q += 2){
        var uq = -PI * R + q * seg;
        if(Math.cos(uq / R) <= 0) continue;
        var xq = CX + R * Math.sin(uq / R);
        node('line', { x1: r1(xq), y1: TOP + 2, x2: r1(xq), y2: CY - 2 }, 'cyl-rib');
      }
    }
    /* 底面：后半段虚线、前半段实线 */
    node('path', { d: 'M' + (CX - R) + ',' + CY + 'Q' + CX + ',' + (CY - 2 * RY) + ' ' + (CX + R) + ',' + CY }, 'cyl-back');
    node('path', { d: 'M' + (CX - R) + ',' + CY + 'Q' + CX + ',' + (CY + 2 * RY) + ' ' + (CX + R) + ',' + CY }, 'cyl-front');

    /* 标注：左边是圆柱的高，底面标半径；右边摊平后是长方形的长、宽 */
    node('line', { x1: CX, y1: CY, x2: CX + R * 0.72, y2: CY + RY * 0.9 }, 'cyl-mark');
    node('text', { x: CX + 4, y: CY + RY + 22 }, 'cyl-lab mid', 'r = ' + R_CM + ' cm');
    node('line', { x1: CX - R - 12, y1: TOP, x2: CX - R - 12, y2: CY }, 'cyl-mark');
    node('text', { x: CX - R - 18, y: TOP + H / 2, transform: 'rotate(-90 ' + (CX - R - 18) + ' ' + (TOP + H / 2) + ')' }, 'cyl-lab mid', '高 ' + H_CM + ' cm');

    if(p > 0.55){
      node('rect', { x: FX, y: TOP, width: r1(CIR), height: H }, 'cyl-paperEdge');
      node('text', { x: FX + CIR / 2, y: TOP - 16 }, 'cyl-lab mid',
        '长 = ' + r2(3.14 * 2 * R_CM) + ' cm（绕着圆柱一圈）');
      node('text', { x: FX + CIR + 14, y: TOP + H / 2 + 5 }, 'cyl-lab',
        '宽 = ' + H_CM + ' cm');
      node('text', { x: FX + CIR / 2, y: CY + 30 }, 'cyl-lab mid dim', '长方形：长 × 宽 = 侧面积');
    }

    /* ── 读数 ── */
    var C = 3.14 * 2 * R_CM, S = C * H_CM;
    sC.lastChild.textContent = r2(C) + ' cm';
    sS.lastChild.textContent = r2(S) + ' cm²';
    bState.textContent = p < 0.02 ? '一圈，卷在圆柱上' : p > 0.98 ? '摊平了，是长方形' : '正在展开 ' + Math.round(p * 100) + '%';
    reply.textContent = p < 0.02
      ? '这张纸正好绕圆柱一圈。它有多长？绕一圈就是底面周长。'
      : p > 0.98
        ? '摊平以后看得清楚：长就是刚才绕的那一圈，宽就是圆柱的高。'
        : '慢慢拉——纸没变大小，只是从弯的变直的。';

    calc.innerHTML = '';
    calc.appendChild(el('div', 'cyl-row', '圆柱的侧面积'));
    var l1 = el('div', 'cyl-line');
    l1.appendChild(el('span', null, '底面周长 × 高'));
    l1.appendChild(el('b', null, r2(C) + ' × ' + H_CM + ' = ' + r2(S) + ' cm²'));
    calc.appendChild(l1);
    var l2 = el('div', 'cyl-line');
    l2.appendChild(el('span', null, '2πr × h'));
    l2.appendChild(el('b', null, '2 × 3.14 × ' + R_CM + ' × ' + H_CM + ' = ' + r2(S) + ' cm²'));
    calc.appendChild(l2);
    calc.appendChild(el('div', 'cyl-note',
      '两条路是同一件事：把侧面摊平以后，长方形的长就是底面周长，宽就是高。'
      + '圆柱有上下两个圆面，算「表面积」时别忘了再加上 2 × πr²；这里只算侧面积。'));
  }

  range.oninput = function(){ st.p = Number(range.value) / 100; draw(); };
  draw();

  box.appendChild(el('div', 'cyl-tip',
    '教材 p' + (conf.page || 18) + '：把罐头盒的商标纸沿高剪开、再展开——长方形的长等于圆柱底面的周长，宽等于圆柱的高。'
    + '这里取底面直径 2 cm（就是教材 p19 练习三那组数），高 3 cm；拖滑块把纸卷回去、再摊平。'
    + '关键就一句：卷着的曲面摊平以后是一条长方形，所以侧面积 = 底面周长 × 高。'));
}
