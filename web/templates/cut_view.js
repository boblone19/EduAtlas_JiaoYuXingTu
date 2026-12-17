/* 切拼（圆柱的体积）：把圆柱的底面分成许多相等的扇形，切开、一正一倒错开拼起来，
 * 得到一个近似长方体——底面积没变、高没变，所以 V = Sh = πr²h。六下 p24 原图。
 * 自写：技能里没有圆柱切拼（D-045）。依赖页面里的 el()（同一个全局作用域）。 */

function renderCut(u, box){
  var conf = u.cut || {};
  var R = conf.r || 2, H = conf.h || 3;
  var st = u._cut = u._cut || { n: 8, t: 0 };
  var NS = [4, 8, 16, 32];
  var SPLIT = 0.25;                      // t 的前 1/4 段只「切开」，不动位置

  var S = 34, VB_W = 400, VB_H = 268, OX = VB_W / 2, OY = 170;
  var DX = 0.12, DY = 0.55;              // 斜二测：y 轴几乎竖直向上，顶面才是平躺的椭圆（跟着教材的视角）

  var wrap = el('div', 'cut-wrap'), board = el('div', 'cut-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 ' + VB_W + ' ' + VB_H);
  svg.setAttribute('width', VB_W);
  svg.setAttribute('height', VB_H);
  svg.style.width = '100%';
  svg.style.height = 'auto';
  board.appendChild(svg);

  var side = el('div', 'cut-side');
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
  function proj(x, y, z){
    return [OX + (x + DX * y) * S, OY - (z + DY * y) * S];
  }
  function d1(v){ return Math.round(v * 10) / 10; }
  function r2(v){ return Math.round(v * 100) / 100; }
  function ease(v){ return v * v * (3 - 2 * v); }
  function clamp(v, a, b){ return v < a ? a : v > b ? b : v; }
  function polyD(pts){
    return 'M' + pts.map(function(q){ return d1(q[0]) + ',' + d1(q[1]); }).join('L') + 'Z';
  }
  /* 二维凸包（单调链）：侧面就是一串竖着的母线的投影，正好是上下两个椭圆的凸包。 */
  function hullOf(pts){
    var p = pts.slice().sort(function(a, b){ return a[0] - b[0] || a[1] - b[1]; });
    var cr = function(o, a, b){
      return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    };
    var lo = [], up = [], i;
    for(i = 0; i < p.length; i++){
      while(lo.length > 1 && cr(lo[lo.length - 2], lo[lo.length - 1], p[i]) <= 0) lo.pop();
      lo.push(p[i]);
    }
    for(i = p.length - 1; i >= 0; i--){
      while(up.length > 1 && cr(up[up.length - 2], up[up.length - 1], p[i]) <= 0) up.pop();
      up.push(p[i]);
    }
    lo.pop(); up.pop();
    return lo.concat(up);
  }

  /* ── 右侧读数 ── */
  var card = el('div', 'cut-card');
  var sS = el('div', 'cut-stat'), sH = el('div', 'cut-stat'), sV = el('div', 'cut-stat');
  [['圆柱的底面积', sS], ['圆柱的高', sH], ['圆柱的体积', sV]].forEach(function(pair){
    pair[1].appendChild(el('span', null, pair[0]));
    pair[1].appendChild(el('b'));
    card.appendChild(pair[1]);
  });
  var reply = el('div', 'cut-reply');
  card.appendChild(reply);

  /* ── 控件：切几份 + 拼合进度 ── */
  var ctrl = el('div', 'cut-card');
  ctrl.appendChild(el('div', 'cut-row', '底面分成几份：'));
  var segs = el('div', 'cut-segs');
  var segBtns = {};
  NS.forEach(function(nn){
    var b = el('button', 'cut-seg', String(nn) + ' 份');
    b.onclick = function(){ st.n = nn; st.t = 0; range.value = '0'; draw(); };
    segBtns[nn] = b;
    segs.appendChild(b);
  });
  ctrl.appendChild(segs);
  var row = el('div', 'cut-row cut-row2');
  row.appendChild(document.createTextNode('切开、拼起来：'));
  var bState = el('b');
  row.appendChild(bState);
  var range = el('input', 'cut-range');
  range.type = 'range'; range.min = 0; range.max = 100; range.step = 1;
  range.value = String(Math.round(st.t * 100));
  var ticks = el('div', 'cut-ticks');
  [['整个圆柱', 0], ['切开了', 25], ['拼长方体', 100]].forEach(function(tk){
    var s = el('span', null, tk[0]);
    s.onclick = function(){ st.t = tk[1] / 100; range.value = String(tk[1]); draw(); };
    ticks.appendChild(s);
  });
  ctrl.appendChild(row); ctrl.appendChild(range); ctrl.appendChild(ticks);

  /* ── 算式卡 ── */
  var calc = el('div', 'cut-card cut-calc');
  side.appendChild(card); side.appendChild(ctrl); side.appendChild(calc);

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var n = st.n, t = st.t, th = 2 * Math.PI / n, half = th / 2;
    var m = n <= 8 ? 4 : (n <= 16 ? 3 : 2);          // 弧面分几段画（份数多了省笔）
    var gap = 2 * R * Math.sin(half);                 // 相邻扇形的尖距（弦长，不是弧长）
    var N2 = n / 2;
    var wTot = N2 * gap;                              // 拼出来的总长，份数越多越接近 πr
    var mt = ease(clamp((t - SPLIT) / (1 - SPLIT), 0, 1));
    var radOp = clamp(t * 5, 0, 1);                   // 切开的面：一开始隐形，切开了才显出来

    var faces = [];

    /* 还没开始移动的时候，别用 8 块去拼一个圆柱——斜投影下每块的弦会互相戳出轮廓，
       看着像长毛。这一段直接画整体圆柱：侧面取上下两椭圆的凸包，再在顶面画 8 条半径当切缝。 */
    if(t < SPLIT){
      var MM = 72, topS = [], botS = [];
      for(var q = 0; q < MM; q++){
        var aq = 2 * Math.PI * q / MM;
        var xq = Math.cos(aq) * R, yq = Math.sin(aq) * R;
        topS.push(proj(xq, yq, H));
        botS.push(proj(xq, yq, 0));
      }
      node('path', { d: polyD(hullOf(topS.concat(botS))) }, 'cut-arc');
      node('path', { d: polyD(topS) }, 'cut-top');
      for(var ks = 0; ks < n; ks++){
        var ak = ks * th, cxk = Math.cos(ak) * R, cyk = Math.sin(ak) * R;
        var pb = proj(0, 0, H), pe = proj(cxk, cyk, H);
        node('line', { x1: d1(pb[0]), y1: d1(pb[1]), x2: d1(pe[0]), y2: d1(pe[1]),
          opacity: d1(0.45 + 0.55 * radOp) }, 'cut-seam');
        if(Math.sin(ak) < 0.001){                       // 只有朝前的那些棱能看见
          var pf = proj(cxk, cyk, 0);
          node('line', { x1: d1(pe[0]), y1: d1(pe[1]), x2: d1(pf[0]), y2: d1(pf[1]),
            opacity: d1(radOp) }, 'cut-seam');
        }
      }
    }

    if(t >= SPLIT) for(var k = 0; k < n; k++){
      var c0 = (k + 0.5) * th;                        // 圆柱态：这一块的中心角
      var even = (k % 2 === 0);
      var c1 = even ? Math.PI / 2 : -Math.PI / 2;     // 偶数块弧朝后（尖在 y=0），奇数块掉个个儿（尖在 y=R）
      var dA = c1 - c0;
      while(dA > Math.PI) dA -= 2 * Math.PI;          // 取最近的转向，别绕一大圈
      while(dA < -Math.PI) dA += 2 * Math.PI;
      /* 一块接一块地出发（序号错峰 0.22）：同时动会挤成一团斜插的卡片，
         错开之后像流水线，能看清「先走的先落位」。 */
      var lag = 0.22 * (n > 1 ? k / (n - 1) : 0);
      var mk = ease(clamp((mt - lag) / (1 - lag), 0, 1));
      var rot = c0 + dA * mk;
      /* 拼法跟「化圆为方」一样：正放的扇形并排，倒放的那些尖朝后、正好填进正放的齿缝里，
         所以两排的 x 从同一个式子来，只是倒放那排整体挪到 y = R。 */
      var jj = Math.floor(k / 2);
      var tx = (jj * gap - (N2 - 1) * gap / 2) * mk;
      var ty = (even ? 0 : R) * mk;

      var pt = function(la, rad, z){
        var a = rot + la;
        return [Math.cos(a) * rad + tx, Math.sin(a) * rad + ty, z];
      };

      var top = [pt(0, 0, H)], bot = [pt(0, 0, 0)];
      for(var i = 0; i <= m; i++){
        var la = -half + th * i / m;
        top.push(pt(la, R, H));
        bot.push(pt(la, R, 0));
      }
      faces.push({ p: top, c: 'cut-top' });
      faces.push({ p: bot, c: 'cut-bot' });
      if(radOp > 0.02){
        faces.push({ p: [pt(0, 0, 0), pt(-half, R, 0), pt(-half, R, H), pt(0, 0, H)], c: 'cut-rad', o: radOp });
        faces.push({ p: [pt(0, 0, 0), pt(half, R, 0), pt(half, R, H), pt(0, 0, H)], c: 'cut-rad', o: radOp });
      }
      /* 弧面整块画成一条 path（底弧 + 右竖 + 顶弧走回来 + 左竖），
         否则每条小竖段都描一次边，圆柱侧面会变成一堆细竖线。 */
      var arc = [];
      for(var j = 0; j < m; j++){
        arc.push(pt(-half + th * j / m, R, 0));
      }
      arc.push(pt(half, R, 0), pt(half, R, H));
      for(var j2 = m - 1; j2 >= 0; j2--){
        arc.push(pt(-half + th * j2 / m, R, H));
      }
      faces.push({ p: arc, c: 'cut-arc' });
    }

    /* 斜二测没有真正的隐面消除，按每个面中心的世界 y 从远到近画一遍就够：
       y 越大越远，先画远处的，近处的自然压在它上面。
       再给高度一点权重（-0.35z）：同样远的地方，顶面要压在它下面那圈竖切面之上，
       否则上表面会被自己的切面盖成一片黄。 */
    faces.forEach(function(f){
      var sy = 0, sz = 0;
      f.p.forEach(function(q){ sy += q[1]; sz += q[2]; });
      f.d = sy / f.p.length - 0.35 * sz / f.p.length;
    });
    faces.sort(function(a, b){ return b.d - a.d; });
    faces.forEach(function(f){
      var d = f.p.map(function(q){
        var s = proj(q[0], q[1], q[2]);
        return d1(s[0]) + ',' + d1(s[1]);
      }).join('L');
      var attrs = { d: 'M' + d + 'Z' };
      if(f.o != null) attrs.opacity = d1(f.o);
      node('path', attrs, f.c);
    });

    /* 拼得差不多了，标出长方体的长、宽、高 */
    if(mt > 0.72){
      var op = d1(clamp((mt - 0.72) / 0.2, 0, 1));
      node('text', { x: OX, y: OY + 80, opacity: op }, 'cut-lab mid',
        '长 = ' + r2(n * R * Math.sin(Math.PI / n)) + ' cm · 份数越多，越接近 ' + r2(3.14 * R) + '（πr）');
    }

    /* ── 读数 ── */
    var S0 = 3.14 * R * R, V = S0 * H;
    sS.lastChild.textContent = r2(S0) + ' cm²';
    sH.lastChild.textContent = H + ' cm';
    sV.lastChild.textContent = r2(V) + ' cm³';
    bState.textContent = t < 0.02 ? '还是整个圆柱'
      : t < SPLIT + 0.02 ? '切成了 ' + n + ' 块'
      : t > 0.97 ? '拼成了长方体'
      : '正在拼 ' + Math.round(mt * 100) + '%';
    NS.forEach(function(nn){ segBtns[nn].className = 'cut-seg' + (nn === n ? ' on' : ''); });

    reply.textContent = t < 0.02
      ? '先把底面分成 ' + n + ' 个相等的扇形。圆柱还完整的时候，看不出它和长方体有什么关系。'
      : t < SPLIT + 0.02
        ? '切开了：' + n + ' 块一样高的扇形柱，' + (n % 2 ? '' : '一半正着、一半倒过来，') + '等着拼。'
        : t > 0.97
          ? '拼好了：一正一倒错开，弧面凑成上下两条边，切面挨着切面——是个近似长方体。'
          : '块数越多，拼出来的形状越接近长方体；但不管多少块，它占的地方一点没变。';

    calc.innerHTML = '';
    calc.appendChild(el('div', 'cut-row', '圆柱的体积'));
    var l1 = el('div', 'cut-line');
    l1.appendChild(el('span', null, '底面积 × 高'));
    l1.appendChild(el('b', null, r2(S0) + ' × ' + H + ' = ' + r2(V) + ' cm³'));
    calc.appendChild(l1);
    var l2 = el('div', 'cut-line');
    l2.appendChild(el('span', null, 'πr²h'));
    l2.appendChild(el('b', null, '3.14 × ' + R + '² × ' + H + ' = ' + r2(V) + ' cm³'));
    calc.appendChild(l2);
    var l3 = el('div', 'cut-line');
    l3.appendChild(el('span', null, '拼成的长方体的体积'));
    l3.appendChild(el('b', null, r2(n * R * Math.sin(Math.PI / n)) + ' × ' + R + ' × ' + H
      + ' = ' + r2(n * R * Math.sin(Math.PI / n) * R * H) + ' cm³'));
    calc.appendChild(l3);
    calc.appendChild(el('div', 'cut-note',
      '长方体的长是半个底面周长（πr ≈ ' + r2(3.14 * R) + '），宽是半径 r，高和圆柱一样——'
      + '所以长 × 宽 × 高 = πr × r × h = πr²h，就是 Sh。'
      + '份数少的时候长只有 ' + r2(n * R * Math.sin(Math.PI / n)) + '，拼出来的体积小一点点；'
      + '份数越多越接近 ' + r2(V) + '。切开和拼拢都没有改变它占多大地方。'));
  }

  range.oninput = function(){ st.t = Number(range.value) / 100; draw(); };
  draw();

  box.appendChild(el('div', 'cut-tip',
    '教材 p' + (conf.page || 24) + '：联想到圆的面积公式的推导，把圆柱的底面分成许多相等的扇形，'
    + '把圆柱切开、再拼起来，得到一个近似的长方体；「分成的扇形越多，拼成的立体图形就越接近长方体」。'
    + '这里取底面半径 ' + R + ' cm、高 ' + H + ' cm。'
    + '关键就一句：拼前拼后底面积和高都没变，所以圆柱的体积也是底面积 × 高。'));
}
