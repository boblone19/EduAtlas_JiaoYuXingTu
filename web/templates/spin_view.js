/* 转一转（可能性）：视图代码。由 build_math_web.py 拼在 vendor/spinner.js 后面，
 * 只有挂了 data/knowledge/<book>/unit_spin.json 的册才注入这一整段。
 * 依赖：器材的 spinner()、页面里的 el() / DATA（都在同一个全局作用域）。 */

/* 转一转：可能性。指针不动、盘面转；每转一次记一笔，转得多了就看得见「份数多的颜色出得多」。
   两组盘面：7 等份里红占 3 份（不公平）、4 等份各 1 份（公平）。
   器材是 interactive-teaching 的 spinner（web/vendor/spinner.js，只给带 spin 数据的单元注入）；
   盘面配置来自 data/knowledge/<book>/unit_spin.json，是本项目按教材思路配的，不是教材原图。 */
var SPIN_SETS = {
  uneven: {label:'7 等份 · 红 3 份',
           sectors:[{color:'红'},{color:'绿'},{color:'黄'},{color:'红'},{color:'黄'},{color:'红'},{color:'绿'}]},
  even:   {label:'4 等份 · 各 1 份',
           sectors:[{color:'红'},{color:'绿'},{color:'黄'},{color:'蓝'}]}
};
var SPIN_HEX = {'红':'#E5483A', '绿':'#3E9F52', '黄':'#F6D33C', '蓝':'#3B95DB'};

function renderSpin(u, box){
  var sp = u.spin || {};
  var st = u._spin = u._spin || {mode: sp.default || 'uneven'};
  if(!SPIN_SETS[st.mode]) st.mode = 'uneven';
  if(!st.counts){ st.counts = {}; st.total = 0; st.last = null; }   // 切页签回来不丢账

  var wrap = el('div','net-wrap'), board = el('div','spin-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 520 470');      // 有 viewBox 才能窄屏等比缩，不被裁
  svg.setAttribute('width', 520); svg.setAttribute('height', 470);
  svg.style.width = '100%'; svg.style.maxWidth = '520px';
  board.appendChild(svg);
  var side = el('div','net-side');
  wrap.appendChild(board); wrap.appendChild(side); box.appendChild(wrap);

  var hitCard = el('div','net-card');
  var hit = el('div','spin-hit');
  hitCard.appendChild(el('div','net-row', '这一转'));
  hitCard.appendChild(hit);

  var statCard = el('div','net-card');

  var ctrl = el('div','net-card');
  var setRow = el('div','spin-sets');
  var setBtns = {};
  Object.keys(SPIN_SETS).forEach(function(k){
    var b = el('button','spin-set', SPIN_SETS[k].label);
    b.onclick = function(){ setMode(k); };
    setBtns[k] = b; setRow.appendChild(b);
  });
  var btns = el('div','net-btns');
  var bOne = el('button','net-btn primary','转一次');
  var bMany = el('button','net-btn','连着转 30 次');
  var bClr = el('button','net-btn','清空');
  btns.appendChild(bOne); btns.appendChild(bMany); btns.appendChild(bClr);
  ctrl.appendChild(setRow); ctrl.appendChild(btns);

  side.appendChild(hitCard); side.appendChild(statCard); side.appendChild(ctrl);

  function per(){                                            // 每个颜色在这个盘面上占几份
    var m = {}, secs = SPIN_SETS[st.mode].sectors;
    secs.forEach(function(s){ m[s.color] = (m[s.color]||0) + 1; });
    return {m:m, tot:secs.length};
  }
  function homeAngle(){ return -180 / per().tot; }            // 让指针正对第一份中间

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    return spinner(svg, 260, 232, {sectors: SPIN_SETS[st.mode].sectors, radius: 192, angle: st.angle});
  }

  function paintHit(){
    hit.innerHTML = '';
    if(st.last == null){
      hit.appendChild(el('span', null, '还没转，点「转一次」。'));
      return;
    }
    var d = el('span','dot'); d.style.background = SPIN_HEX[st.last] || '#888';
    hit.appendChild(document.createTextNode('指针停在 '));
    hit.appendChild(d);
    hit.appendChild(el('b', null, st.last));
  }

  function paintStat(){
    statCard.innerHTML = '';
    var P = per(), n = st.total;
    Object.keys(P.m).forEach(function(c){
      var k = st.counts[c] || 0;
      var line = el('div','spin-line');
      var top = el('div','top');
      var left = el('span');
      var d = el('span','dot'); d.style.background = SPIN_HEX[c] || '#888';
      left.appendChild(d); left.appendChild(document.createTextNode(c));
      top.appendChild(left);
      top.appendChild(el('b', null, k + ' 次' + (n ? ' · ' + Math.round(k / n * 100) + '%' : '')));
      line.appendChild(top);
      var bar = el('div','spin-bar'), fill = el('i');
      fill.style.width = (n ? k / n * 100 : 0) + '%';
      fill.style.background = SPIN_HEX[c] || '#888';
      bar.appendChild(fill); line.appendChild(bar);
      line.appendChild(el('div','theo',
        '盘面上占 ' + P.m[c] + '/' + P.tot + ' ≈ ' + Math.round(P.m[c] / P.tot * 100) + '%'));
      statCard.appendChild(line);
    });
    statCard.appendChild(el('div','net-row', '一共转了 ' + n + ' 次'));
  }

  function paintSets(){
    Object.keys(setBtns).forEach(function(k){
      setBtns[k].className = 'spin-set' + (st.mode === k ? ' on' : '');
    });
  }

  function record(r){
    var c = r.color || r.label;
    if(c){ st.counts[c] = (st.counts[c] || 0) + 1; st.total++; st.last = c; }
    paintHit(); paintStat();
  }

  function setMode(k){
    if(st.mode === k) return;
    st.mode = k; st.counts = {}; st.total = 0; st.last = null; st.angle = homeAngle();
    paintSets(); paintHit(); paintStat(); draw();
  }

  var busy = false;
  bOne.onclick = function(){
    if(busy) return;
    busy = true; bOne.disabled = true; bMany.disabled = true;
    var from = st.angle, turns = 3 + Math.floor(Math.random() * 3);
    var to = from + turns * 360 + Math.random() * 360;       // 停在哪一格由这一段随机决定
    var t0 = null, DUR = 950, done = false, timeout = false;
    function settle(r){
      if(done) return;
      done = true; busy = false; bOne.disabled = false; bMany.disabled = false;
      record(r);
    }
    function step(now){
      if(done) return;
      if(t0 === null) t0 = now;
      var k = Math.min(1, (now - t0) / DUR), e = 1 - Math.pow(1 - k, 3);   // 缓出
      st.angle = from + (to - from) * e;
      var r = draw();
      if(k < 1 && !timeout) requestAnimationFrame(step); else settle(r);
    }
    requestAnimationFrame(step);
    setTimeout(function(){                                   // rAF 被节流时兜底
      if(done) return;
      timeout = true; st.angle = to; settle(draw());
    }, DUR + 150);
  };

  bMany.onclick = function(){
    if(busy) return;
    for(var i = 0; i < 30; i++){
      st.angle += 720 + Math.random() * 360;
      var r = draw();
      var c = r.color || r.label;
      if(c){ st.counts[c] = (st.counts[c] || 0) + 1; st.total++; st.last = c; }
    }
    paintHit(); paintStat();
  };

  bClr.onclick = function(){
    st.counts = {}; st.total = 0; st.last = null;
    paintHit(); paintStat(); draw();
  };

  st.angle = homeAngle();
  paintSets(); paintHit(); paintStat(); draw();
  box.appendChild(el('div','net-tip',
    '教材 p' + (sp.page || '?') + ' 练习十九第 1 题：转动指针，停在哪种颜色上的可能性大？盘面是本项目按教材思路配的，不是教材印的那张图：'
    + '先猜一猜「哪种颜色最容易转到」，再连着转 30 次，看次数跟你猜的一样不一样。'
    + '7 等份那个盘，红占 3 份，本来就不公平；4 等份各 1 份，才公平。'));
}
