/* 摆一摆（长方体展开图）：视图代码。由 build_math_web.py 拼在 vendor/boxnet.js 后面，
 * 只有挂了 data/knowledge/<book>/unit_net.json 的册才注入这一整段。
 * 依赖：器材的 boxNet / boxNetModel / NET_EDGES、页面里的 el() / DATA（同一个全局作用域）。 */

/* 摆一摆：长方体展开图。点一条棱剪开（再点接上），剪够 7 条、6 个面还连成一片才展得平。
   器材是 interactive-teaching 的 boxNet（web/vendor/boxnet.js，只给带 net 数据的单元注入）；
   尺寸和页码来自 data/knowledge/<book>/unit_net.json，默认对齐教材那张展开图。 */
function renderNet(u, box){
  var net = u.net, SZ = net.size || [5, 4, 3];
  var st = u._net = u._net || {cut: [], t: 0};      // 切页签回来不丢进度

  var wrap = el('div','net-wrap'), board = el('div','net-board');
  var svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox', '0 0 520 470');   // 有 viewBox 才能窄屏等比缩，不被裁
  svg.setAttribute('width', 520);
  svg.setAttribute('height', 470);
  svg.style.width = '100%';
  svg.style.maxWidth = '520px';
  board.appendChild(svg);
  var side = el('div','net-side');
  wrap.appendChild(board); wrap.appendChild(side);
  box.appendChild(wrap);

  var card = el('div','net-card');
  var sCut = el('div','net-stat'), sKeep = el('div','net-stat'), sPiece = el('div','net-stat');
  [['已剪开的棱', sCut], ['还连着的棱', sKeep], ['连成几片', sPiece]].forEach(function(p){
    p[1].appendChild(el('span', null, p[0]));
    p[1].appendChild(el('b'));
    card.appendChild(p[1]);
  });
  var msg = el('div','net-msg warn');
  card.appendChild(msg);

  var ctrl = el('div','net-card');
  var row = el('div','net-row', '展开进度 ');
  var pct = el('b', null, '0%');
  row.appendChild(pct);
  var range = el('input','net-range');
  range.type = 'range'; range.min = 0; range.max = 100; range.value = 0;
  var btns = el('div','net-btns');
  var bOpen = el('button','net-btn primary','展开');
  var bReset = el('button','net-btn','重置');
  var bAns = el('button','net-btn','看标准剪法');
  btns.appendChild(bOpen); btns.appendChild(bReset); btns.appendChild(bAns);
  ctrl.appendChild(row); ctrl.appendChild(range); ctrl.appendChild(btns);

  var faceCard = el('div','net-card net-faces');
  side.appendChild(card); side.appendChild(ctrl); side.appendChild(faceCard);

  var EDGES = NET_EDGES.map(function(e){ return e[0] + e[1]; });
  var GOOD = (function(){                            // 792 种「剪 7 条」里挑第一种能展成一片的
    for(var m = 0; m < 4096; m++){
      var n = 0, cut = [];
      for(var i = 0; i < 12; i++) if(m & (1 << i)){ n++; cut.push(EDGES[i]); }
      if(n !== 7) continue;
      if(boxNetModel(cut).ok) return cut;
    }
    return [];
  })();

  var AREA = [['上',SZ[0],SZ[1]], ['下',SZ[0],SZ[1]], ['前',SZ[0],SZ[2]],
              ['后',SZ[0],SZ[2]], ['左',SZ[1],SZ[2]], ['右',SZ[1],SZ[2]]];
  var SUM = 2 * (SZ[0]*SZ[1] + SZ[0]*SZ[2] + SZ[1]*SZ[2]);

  function draw(){
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    var r = boxNet(svg, 260, 205, {size: SZ, unit: net.unit || 23, cut: st.cut, t: st.t, names: true});
    paint(r);
    return r;
  }

  function paint(r){
    sCut.lastChild.textContent = st.cut.length + ' 条';
    sKeep.lastChild.textContent = r.uncut + ' 条';
    sPiece.lastChild.textContent = r.pieces + ' 片';
    msg.className = 'net-msg';
    if(!st.cut.length){
      msg.className += ' warn';
      msg.textContent = '还没动剪刀。点一条棱试试——12 条里要剪开 7 条。';
    } else if(r.ok){
      msg.className += ' ok';
      msg.textContent = '剪对了：6 个面还连成一片，可以展平。';
    } else if(r.pieces > 1){
      msg.className += ' bad';
      msg.textContent = '散成 ' + r.pieces + ' 片了，盒子会有面掉下来。接上几条棱再试。';
    } else {
      msg.className += ' warn';
      msg.textContent = '还连着 ' + r.uncut + ' 条棱，多于 5 条，展不平。再剪开 ' + (r.uncut - 5) + ' 条。';
    }
    range.value = Math.round(st.t * 100);
    pct.textContent = Math.round(st.t * 100) + '%';
    bOpen.disabled = !r.ok;
    faceCard.innerHTML = '';
    if(st.t > 0.02){
      AREA.forEach(function(a){
        faceCard.appendChild(el('div', null, a[0] + '面 · ' + a[1] + ' × ' + a[2] + ' = ' + a[1]*a[2]));
      });
      var s = el('div','sum');
      s.appendChild(document.createTextNode('6 个面加起来 '));
      s.appendChild(el('b', null, String(SUM)));
      s.appendChild(document.createTextNode(' 平方单位'));
      faceCard.appendChild(s);
    } else {
      faceCard.appendChild(el('div','net-tip','展开后这里会列出 6 个面的面积，并加起来。'));
    }
  }

  function toggleEdge(name){
    var i = st.cut.indexOf(name);
    if(i >= 0) st.cut.splice(i, 1); else st.cut.push(name);
    if(!boxNetModel(st.cut).ok && st.t > 0) st.t = 0;
    draw();
  }

  svg.addEventListener('click', function(e){
    var n = e.target;
    while(n && n !== svg){
      if(n.getAttribute && n.getAttribute('data-edge')){ toggleEdge(n.getAttribute('data-edge')); return; }
      n = n.parentNode;
    }
  });

  range.oninput = function(){
    if(!boxNetModel(st.cut).ok){ range.value = Math.round(st.t * 100); return; }
    st.t = Number(range.value) / 100;
    draw();
  };

  bOpen.onclick = function(){
    if(!boxNetModel(st.cut).ok) return;
    var from = st.t, t0 = null, DUR = 420, stop = false;
    function step(now){
      if(stop) return;                               // 兜底已推到 1，晚到的帧不许改回去
      if(t0 === null) t0 = now;
      var k = Math.max(0, Math.min(1, (now - t0) / DUR));
      st.t = from + (1 - from) * k;
      draw();
      if(k < 1 && !stop) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
    setTimeout(function(){ stop = true; if(st.t < 1){ st.t = 1; draw(); } }, DUR + 120);
  };

  bReset.onclick = function(){ st.cut = []; st.t = 0; draw(); };
  bAns.onclick = function(){ st.cut = GOOD.slice(); st.t = 0; draw(); };

  draw();
  box.appendChild(el('div','net-tip',
    '教材 p' + (net.page || '?') + '：一个长方体纸盒展开后是什么形状？剪法就是这种。点棱剪开、再点接上；'
    + '灰虚线是背后看不见的棱，橙线是剪开的。想不出来时再点「看标准剪法」。'));

  renderAtlas(box);
}

/* 教材五下 p43 练习十第 2 题：正方体能展开成多少种不同的形状？
 * 数据来自 data/knowledge/<book>/net_atlas.json —— scripts/gen_net_atlas.py 把 792 种「剪 7 条」
 * 全枚举一遍，能展平的按格子坐标做 8 种旋转翻转 + 平移归一化去重，得到形状。 */
function renderAtlas(box){
  var ATL = (typeof DATA !== 'undefined' && DATA.net_atlas) || null;
  if(!ATL || !ATL.shapes || !ATL.shapes.length) return;
  var KIND = {'1-4-1':'一四一型', '2-3-1':'二三一型', '3-3':'三三型', '2-2-2':'阶梯型'};

  var card = el('div','net-card atl-card');
  var head = el('div','atl-head');
  var row = el('div','net-row');
  row.appendChild(el('b', null, '教材 p' + (ATL.page || '?') + ' 练习十第 2 题：'));
  row.appendChild(document.createTextNode('正方体能展开成多少种不同的形状？'));
  var btn = el('button','net-btn primary','看这 ' + ATL.shapes.length + ' 种');
  head.appendChild(row); head.appendChild(btn);
  card.appendChild(head);

  var grid = el('div','atl-grid');
  grid.style.display = 'none';
  ATL.shapes.forEach(function(sp, i){
    var item = el('div','atl-item');
    var fig = el('div','atl-fig');
    fig.appendChild(atlasSvg(sp));
    item.appendChild(fig);
    item.appendChild(el('div','atl-no', (i + 1) + ' / ' + ATL.shapes.length));
    item.appendChild(el('div','atl-kind', KIND[sp.kind] || sp.kind));
    grid.appendChild(item);
  });
  card.appendChild(grid);

  var note = el('div','atl-note');
  var tally = {};
  ATL.shapes.forEach(function(sp){ tally[sp.kind] = (tally[sp.kind] || 0) + 1; });
  var parts = ['1-4-1','2-3-1','3-3','2-2-2'].filter(function(k){ return tally[k]; })
    .map(function(k){ return (KIND[k] || k) + ' ' + tally[k] + ' 种'; });
  note.appendChild(document.createTextNode('按形状分：' + parts.join('、') + '。' + (ATL.labels_note || '')));
  if(ATL.enum && ATL.enum.cut_total){
    note.appendChild(el('br'));
    note.appendChild(document.createTextNode('怎么数出来的：12 条棱里选 7 条剪开，一共 ' + ATL.enum.cut_total
      + ' 种剪法；其中 ' + ATL.enum.cut_ok + ' 种能剪成一片；把转一转、翻个面能重合的算同一种，就剩 '
      + ATL.shapes.length + ' 种。'));
  }
  note.appendChild(el('br'));
  note.appendChild(el('span','warn','「' + ATL.shapes.length + ' 种」是算出来的数学结论，不是教材答案'));
  note.appendChild(document.createTextNode('——教材只问不答，让孩子自己剪纸盒去凑。'
    + '想看「这么剪到底对不对」，回到上面那台能剪的盒子试一遍。'));
  card.appendChild(note);

  btn.onclick = function(){
    var open = grid.style.display !== 'none';
    grid.style.display = open ? 'none' : 'grid';
    btn.textContent = open ? '看这 ' + ATL.shapes.length + ' 种' : '收起来';
    btn.className = open ? 'net-btn primary' : 'net-btn';
  };
  box.appendChild(card);
}

function atlasSvg(sp){
  var NS = 'http://www.w3.org/2000/svg', S = 22, P = 3;
  var w = sp.w * S + P * 2, h = sp.h * S + P * 2;
  var s = document.createElementNS(NS, 'svg');
  s.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
  s.setAttribute('width', w);
  s.setAttribute('height', h);

  // 每格四条边：两条相邻格共用的那条是折痕（画细一点），只属于一个格的是外形（画粗）
  var outer = {}, inner = {}, pending = {};
  function addEdge(a, b, c, d){
    var k = [a, b, c, d].join(','), rk = [c, d, a, b].join(',');
    if(pending[rk]){ delete pending[rk]; inner[k] = [a, b, c, d]; return; }
    pending[k] = true;
    outer[k] = [a, b, c, d];
  }
  sp.cells.forEach(function(c){
    var i = c[0], j = c[1];
    addEdge(i, j, i + 1, j);
    addEdge(i + 1, j, i + 1, j + 1);
    addEdge(i, j + 1, i + 1, j + 1);
    addEdge(i, j, i, j + 1);
    var r = document.createElementNS(NS, 'rect');
    r.setAttribute('x', P + i * S);
    r.setAttribute('y', P + j * S);
    r.setAttribute('width', S);
    r.setAttribute('height', S);
    r.setAttribute('class', 'atl-cell');
    s.appendChild(r);
  });
  function line(cls, list){
    Object.keys(list).forEach(function(k){
      var e = list[k], l = document.createElementNS(NS, 'line');
      l.setAttribute('x1', P + e[0] * S);
      l.setAttribute('y1', P + e[1] * S);
      l.setAttribute('x2', P + e[2] * S);
      l.setAttribute('y2', P + e[3] * S);
      l.setAttribute('class', cls);
      s.appendChild(l);
    });
  }
  line('atl-fold', inner);
  line('atl-outline', outer);
  return s;
}
