/* 倒三次（圆锥的体积）：等底等高的圆锥装满沙子，倒进圆柱，三次正好倒满。
 * 六下 p32 实验图的交互版。自写——技能里没有「圆锥体积」器材（D-046）。
 * 画法取舍：教材原图是实拍照片（沙子、容器），这里只画矢量示意图：
 * 圆锥倾斜 22° 表示「端起来倒」，沙子从口沿以一股沙流落进圆柱；
 * 沙子总量不做精确量化（沙流只是示意），精确的读数全在右侧卡片里。
 * 依赖：页面里的 el()（同一个全局作用域）。 */

function renderCone(u, box){
  var conf = u.cone || {};
  var PX = 34;                                  // 1 cm = 34 px
  var R_CM = conf.r || 2, H_CM = conf.h || 3;   // 和切拼同一组数：r = 2、h = 3
  var R = R_CM * PX, H = H_CM * PX;
  var RY = R * 0.26;                            // 口沿椭圆的短半轴
  var CY0 = 62;                                 // 口沿椭圆中心 y
  var YT = CY0 + H;                             // 圆锥顶点 y（尖朝下）
  var CNX = 118;                                // 圆锥中心 x
  var CLX = 316;                                // 圆柱中心 x
  var CLT = CY0, CLB = CY0 + H;                 // 圆柱顶／底
  var VB_W = 436, VB_H = 218;
  var TILT = 22;                                // 倾倒角（度）
  var NANIM = 1150;                             // 一次倒的时长（毫秒）

  var st = u._cone = u._cone || { n: 0, t: 1, busy: false, guess: 0 };

  var wrap = el('div', 'cone-wrap'), board = el('div', 'cone-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 ' + VB_W + ' ' + VB_H);
  svg.style.width = '100%';
  svg.style.maxWidth = VB_W + 'px';
  board.appendChild(svg);
  var side = el('div', 'cone-side');
  wrap.appendChild(board); wrap.appendChild(side); box.appendChild(wrap);

  function node(tag, attrs, cls, text, parent){
    var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for(var k in attrs) e.setAttribute(k, attrs[k]);
    if(cls) e.setAttribute('class', cls);
    if(text != null) e.textContent = text;
    (parent || svg).appendChild(e);
    return e;
  }
  function r1(v){ return Math.round(v * 10) / 10; }
  function r2(v){ return Math.round(v * 100) / 100; }
  function clamp(v, a, b){ return v < a ? a : v > b ? b : v; }
  function ease(v){ return v * v * (3 - 2 * v); }          // smoothstep

  /* ── 右侧：读数卡 / 猜一猜 / 按钮 / 算式 ── */
  var card = el('div', 'cone-card');
  var stArea = el('div', 'cone-stat'), stVol = el('div', 'cone-stat');
  var stCone = el('div', 'cone-stat');
  [['圆柱的底面积', stArea], ['圆柱的体积', stVol], ['圆锥的体积', stCone]].forEach(function(p){
    p[1].appendChild(el('span', null, p[0]));
    p[1].appendChild(el('b'));
    card.appendChild(p[1]);
  });
  var reply = el('div', 'cone-reply');
  card.appendChild(reply);

  var gCard = el('div', 'cone-card');
  var gRow = el('div', 'cone-row', '你猜：要倒几次才装满这个圆柱？');
  var gBtns = el('div', 'cone-guess');
  var guessBtns = [];
  [1, 2, 3, 4].forEach(function(v){
    var b = el('button', 'cone-gbtn', v + ' 次');
    b.onclick = function(){
      st.guess = v;
      guessBtns.forEach(function(x){ x.classList.remove('on'); });
      b.classList.add('on');
      paintGuess(); draw();
    };
    guessBtns.push(b); gBtns.appendChild(b);
  });
  gCard.appendChild(gRow); gCard.appendChild(gBtns);

  var actRow = el('div', 'cone-act');
  var btnPour = el('button', 'cone-btn primary', '倒一次');
  var btnReset = el('button', 'cone-btn ghost', '重来');
  actRow.appendChild(btnPour); actRow.appendChild(btnReset);
  gCard.appendChild(actRow);

  var calc = el('div', 'cone-card cone-calc');
  side.appendChild(card); side.appendChild(gCard); side.appendChild(calc);

  /* ── 绘图 ── */
  function tiltOf(){
    if(!st.busy) return 0;
    var t = st.t;
    if(t < 0.30) return ease(t / 0.30) * TILT;
    if(t > 0.86) return (1 - ease((t - 0.86) / 0.14)) * TILT;
    return TILT;
  }

  /* 绕顶点旋转后的坐标（口径右沿 = 沙流起点） */
  function rot(px, py, a, x, y){
    var rad = a * Math.PI / 180, c = Math.cos(rad), s = Math.sin(rad);
    return [px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c];
  }

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var a = tiltOf();
    var pt = st.busy ? st.t : 1;

    /* 圆锥里的沙子：这次倒的过程中逐渐空掉；三次倒完后一直是空的。
       关键：跟圆柱「进了多少」严格互补，总量才守恒（否则沙凭空消失或被造出来）。 */
    var fillIn = st.busy ? ease(clamp((pt - 0.40) / 0.54, 0, 1)) : 0;
    var coneFill = st.busy ? 1 - fillIn : (st.n >= 3 ? 0 : 1);

    /* 圆柱装了多满：每次 +1/3 */
    var cylFill = clamp((st.n + fillIn) / 3, 0, 1);

    /* ── 圆锥（整组随倾斜旋转，绕顶点） ── */
    var g = node('g', { transform: 'rotate(' + r1(a) + ' ' + CNX + ' ' + YT + ')' });
    var wall = 'M' + (CNX - R) + ',' + CY0
             + 'L' + CNX + ',' + YT
             + 'L' + (CNX + R) + ',' + CY0
             + 'A' + R + ',' + RY + ' 0 0 1 ' + (CNX - R) + ',' + CY0 + 'Z';

    /* 内壁：空的容器看起来是浅灰的一个锥（不是一片白纸） */
    node('path', { d: wall }, 'cone-inner', null, g);

    /* 沙：截头锥，沙面在「剩余高度」处。按体积换算高度（相似体 V ∝ h³） */
    if(coneFill > 0.005){
      var hs = H * Math.cbrt(coneFill);
      var ys = YT - hs, rs = R * hs / H, rys = RY * hs / H;
      var sd = 'M' + r1(CNX - rs) + ',' + r1(ys)
             + 'L' + r1(CNX) + ',' + r1(YT)
             + 'L' + r1(CNX + rs) + ',' + r1(ys)
             + 'A' + r1(rs) + ',' + r1(rys) + ' 0 0 1 ' + r1(CNX - rs) + ',' + r1(ys) + 'Z';
      node('path', { d: sd }, 'cone-sand', null, g);
      node('ellipse', { cx: CNX, cy: r1(ys), rx: r1(rs), ry: r1(rys) }, 'cone-sandface', null, g);
    }
    /* 侧壁（透明容器：只画轮廓，让沙子透出来）＋口沿 */
    node('path', { d: wall }, 'cone-wall', null, g);
    node('ellipse', { cx: CNX, cy: CY0, rx: R, ry: RY }, 'cone-rim', null, g);
    node('ellipse', { cx: CNX, cy: CY0, rx: R - 3.4, ry: RY - 1.5 }, 'cone-rimIn', null, g);

    /* ── 圆柱 ── */
    var cylPath = 'M' + (CLX - R) + ',' + CLT
                + 'L' + (CLX - R) + ',' + CLB
                + 'A' + R + ',' + RY + ' 0 0 0 ' + (CLX + R) + ',' + CLB
                + 'L' + (CLX + R) + ',' + CLT;
    node('path', { d: cylPath + 'Z' }, 'cone-inner');
    /* 沙（先画，容器轮廓压在上面） */
    if(cylFill > 0.004){
      var scy = CLB - H * cylFill;
      var sPath = 'M' + (CLX - R) + ',' + r1(scy)
                + 'L' + (CLX - R) + ',' + CLB
                + 'A' + R + ',' + RY + ' 0 0 0 ' + (CLX + R) + ',' + CLB
                + 'L' + (CLX + R) + ',' + r1(scy)
                + 'A' + R + ',' + RY + ' 0 0 1 ' + (CLX - R) + ',' + r1(scy) + 'Z';
      node('path', { d: sPath }, 'cone-sand');
      node('ellipse', { cx: CLX, cy: r1(scy), rx: R, ry: RY }, 'cone-sandface');
    }
    node('path', { d: cylPath }, 'cone-wall');
    node('ellipse', { cx: CLX, cy: CLT, rx: R, ry: RY }, 'cone-rim');
    node('ellipse', { cx: CLX, cy: CLT, rx: R - 3.4, ry: RY - 1.5 }, 'cone-rimIn');

    /* ── 沙流：从倾斜后的口沿右端落到圆柱水面。
       最后画——沙子从杯口落进去，要压在圆柱上面（画在下面会被内壁糊掉）。 ── */
    var streamOp = st.busy ? clamp((pt - 0.26) / 0.14, 0, 1) * clamp((0.96 - pt) / 0.12, 0, 1) : 0;
    var startP = rot(CNX, YT, a, CNX + R * 0.86, CY0 + RY * 0.30);
    var wy = CLB - H * cylFill;                    // 圆柱水面 y
    if(streamOp > 0.01){
      var sx = startP[0], sy = startP[1], ex = CLX - R * 0.30, ey = Math.max(wy, CLT + RY) + 2;
      var mx = (sx + ex) / 2 + 4, my = Math.min(sy, ey) - 12;
      node('path', {
        d: 'M' + r1(sx) + ',' + r1(sy) + 'Q' + r1(mx) + ',' + r1(my) + ' ' + r1(ex) + ',' + r1(ey),
        opacity: r1(streamOp)
      }, 'cone-stream');
      for(var k = 1; k <= 4; k++){
        var q = clamp((pt - 0.30 - k * 0.055) / 0.30, 0, 1);
        if(q <= 0 || q >= 1) continue;
        var bx = (1 - q) * (1 - q) * sx + 2 * (1 - q) * q * mx + q * q * ex;
        var by = (1 - q) * (1 - q) * sy + 2 * (1 - q) * q * my + q * q * ey;
        node('circle', { cx: r1(bx), cy: r1(by), r: 2.4, opacity: r1(streamOp) }, 'cone-drop');
      }
    }

    /* ── 标注（同一基线，读起来是「这两个一样大」） ── */
    node('text', { x: CNX, y: 200 }, 'cone-lab mid dim', '底面半径 2 cm · 高 3 cm');
    node('text', { x: CLX, y: 200 }, 'cone-lab mid dim', '底面半径 2 cm · 高 3 cm');
    node('text', { x: VB_W / 2, y: 24 }, 'cone-lab mid', '等底等高');

    paintCard(cylFill);
  }

  function paintCard(cylFill){
    var S = 3.14 * R_CM * R_CM;
    var Vc = S * H_CM;
    var n = st.n + (st.busy ? 1 : 0);
    var done = st.n >= 3 && !st.busy;      // 三次倒满之前把答案藏住，别剧透
    stArea.lastChild.textContent = r2(S) + ' cm²';
    stVol.lastChild.textContent = r2(Vc) + ' cm³';
    stCone.lastChild.textContent = done ? r2(Vc / 3) + ' cm³' : '？（倒满三次再看）';

    if(st.busy) reply.textContent = st.n === 0 ? '端起来倒——看着沙子落进圆柱。' : '正在倒第 ' + n + ' 次……';
    else if(st.n === 0) reply.textContent = '圆锥和圆柱的底一样大、高也一样。先猜一猜：要倒几次？';
    else if(st.n < 3) reply.textContent = '倒了 ' + st.n + ' 次，圆柱装了 ' + st.n + '/3。还差 ' + (3 - st.n) + ' 次。';
    else reply.textContent = '三次正好倒满：圆锥的体积是同底等高圆柱的 1/3。';

    btnPour.disabled = st.n >= 3 || st.busy;
    btnPour.textContent = st.n >= 3 ? '已经倒满' : (st.busy ? '正在倒…' : '倒一次');

    calc.innerHTML = '';
    calc.appendChild(el('div', 'cone-row', '圆锥的体积'));
    var l1 = el('div', 'cone-line');
    l1.appendChild(el('span', null, '同底等高的圆柱'));
    l1.appendChild(el('b', null, r2(S) + ' × ' + H_CM + ' = ' + r2(Vc) + ' cm³'));
    calc.appendChild(l1);
    var l2 = el('div', 'cone-line');
    l2.appendChild(el('span', null, done ? '倒三次正好满' : '倒三次正好满（还没倒完）'));
    var b2 = el('b', null, done ? r2(Vc) + ' ÷ 3 = ' + r2(Vc / 3) + ' cm³' : '？');
    if(!done) b2.style.color = '#B6C0CF';
    l2.appendChild(b2);
    calc.appendChild(l2);
    var l3 = el('div', 'cone-line');
    l3.appendChild(el('span', null, 'V圆锥 = 1/3 Sh'));
    var b3 = el('b', null, done ? '1/3 × ' + r2(S) + ' × ' + H_CM + ' = ' + r2(Vc / 3) + ' cm³' : '？');
    if(!done) b3.style.color = '#B6C0CF';
    l3.appendChild(b3);
    calc.appendChild(l3);
    calc.appendChild(el('div', 'cone-note',
      '为什么是 1/3？倒三次装满不是巧合，是「等底等高」这四个字管着：底一样大、高一样高，'
      + '圆锥才正好是圆柱的三分之一。底或高随便变一个，这个 1/3 就不能直接用。'
      + '教材 p33 例 3 的沙堆：底面直径 4 m、高 1.5 m，体积 6.28 m³，重 9.42 t，走的就是这条式子。'));
  }

  function paintGuess(){
    guessBtns.forEach(function(b, i){
      b.classList.toggle('done', !!st.guess && (i + 1) !== st.guess);
      if(!st.guess) b.classList.remove('done');
    });
    if(st.n >= 3 && st.guess){
      gRow.textContent = '你猜 ' + st.guess + ' 次，实际倒了 3 次' + (st.guess === 3 ? ' —— 猜对了。' : '。');
    } else if(st.guess){
      gRow.textContent = '你猜 ' + st.guess + ' 次 —— 现在倒倒看。';
    } else {
      gRow.textContent = '你猜：要倒几次才装满这个圆柱？';
    }
  }

  /* ── 动画 ── */
  var raf = 0, t0 = 0;
  function tick(ts){
    if(!t0) t0 = ts;
    var v = (ts - t0) / NANIM;
    if(v >= 1){
      st.busy = false; st.t = 1; st.n += 1; t0 = 0;
      draw(); paintGuess();
      return;
    }
    st.t = v; draw(); raf = requestAnimationFrame(tick);
  }
  btnPour.onclick = function(){
    if(st.busy || st.n >= 3) return;
    st.busy = true; st.t = 0; t0 = 0;
    draw(); raf = requestAnimationFrame(tick);
  };
  btnReset.onclick = function(){
    if(raf) cancelAnimationFrame(raf);
    raf = 0; t0 = 0;
    st.n = 0; st.t = 1; st.busy = false; st.guess = 0;
    guessBtns.forEach(function(b){ b.classList.remove('on', 'done'); });
    paintGuess(); draw();
  };

  paintGuess(); draw();

  box.appendChild(el('div', 'cone-tip',
    '教材 p' + (conf.page || 32) + '：准备等底、等高的圆柱和圆锥形容器，用倒沙子（或倒水）的方法试一试——'
    + '圆锥装满后倒进圆柱，三次正好倒满，所以 V圆锥 = 1/3 V圆柱 = 1/3 Sh。'
    + '这里取底面半径 2 cm、高 3 cm（和「切拼」同一个圆柱），沙子只是示意，精确读数看右边的卡片。'));
}
