/* boxNet：长方体展开图器材（只抽了这一个器材，随页面内联）
 *
 * 来源：interactive-teaching 技能 references/assets 下的
 *   components.js 的 svgEl / instruments/math.js 的 boxArea、NET_*、boxNetModel、boxNet
 * 只在内联了它的页面里用（当前仅数学五下「长方体和正方体」单元）。
 * 技能里的 art.js（833 KB 材质库）、canvas.js、其余器材都不需要，这里没有带。
 * 不依赖 vendor/ 下的第三方库（d3 / p5 / three 均未用到），不用附第三方许可。
 * 生成：python scripts/vendor_boxnet.py（不要手改本文件）
 */

function svgEl(parent, tag, attrs, cls, text) {
  var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (var a in attrs) e.setAttribute(a, attrs[a]);
  if (cls) e.setAttribute('class', cls);
  if (text != null) e.textContent = text;
  parent.appendChild(e);
  return e;
}

function boxArea(a, b) { return Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1])); }

// 图上公式：字母斜体，数字、运算符正体（Times），汉字照常；^2 上标（L4 字号），- 换成 −。cls 默认 'bd-label'。
function svgMath(parent, x, y, src, cls, attrs) {
  var a = { x: x, y: y };
  for (var k in attrs) a[k] = attrs[k];
  var t = svgEl(parent, 'text', a, cls || 'bd-label'), s = String(src), i = 0, up = false;
  function put(text, c, dy) {
    var e = svgEl(t, 'tspan', dy ? { dy: dy } : {}, c, text);
    return e;
  }
  while (i < s.length) {
    var c = s[i], m = TEX_FUNCS.exec(s.slice(i)), dy = up ? 12 : 0;
    if (c === '^') {
      var j = s[i + 1] === '{' ? s.indexOf('}', i) : i + 1, sup = s[i + 1] === '{' ? s.slice(i + 2, j) : s[i + 1];
      put(sup.replace(/-/g, '−'), 'bd-math', -12 + (up ? 12 : 0)).style.fontSize = 'var(--size-l4)';   // 上标用 L4，不小于全班可读的下限
      up = true; i = j + 1; continue;
    }
    up = false;
    if (m && !/[A-Za-z]/.test(s[i + m[1].length] || '')) { put(m[1], 'bd-math', dy); i += m[1].length; continue; }
    if (/[A-Za-z]/.test(c)) put(c, 'bd-var', dy);
    else if (/[一-鿿]/.test(c)) { var r = /^[一-鿿]+/.exec(s.slice(i))[0]; put(r, null, dy); i += r.length; continue; }
    else put(c === '-' ? '−' : c, 'bd-math', dy);
    i++;
  }
  return t;
}

var NET_FACES = ['下', '上', '前', '后', '左', '右'];
var NET_EDGES = ['下前', '下后', '下左', '下右', '上前', '上后', '上左', '上右', '前左', '前右', '后左', '后右'];

function boxNetModel(cut) {
  var cs = {}, root = {};
  (cut || []).forEach(function (e) { cs[e] = true; });
  NET_FACES.forEach(function (f) { root[f] = f; });
  function find(f) { return root[f] === f ? f : (root[f] = find(root[f])); }
  var kept = NET_EDGES.filter(function (e) { return !cs[e]; });
  kept.forEach(function (e) { root[find(e[0])] = find(e[1]); });
  var pieces = NET_FACES.filter(function (f) { return find(f) === f; }).length, ok = pieces === 1 && kept.length === 5;
  var reason = ok ? '' : pieces > 1 ? '散成 ' + pieces + ' 片' : '没剪开的棱有 ' + kept.length + ' 条，多于 5 条，展不平';
  var parent = {}, order = [], queue = ['下'], seen = { '下': true };
  while (queue.length) {
    var f = queue.shift();
    kept.forEach(function (e) {
      var g = e[0] === f ? e[1] : e[1] === f ? e[0] : null;
      if (g && !seen[g]) { seen[g] = true; parent[g] = [f, e]; order.push(g); queue.push(g); }
    });
  }
  return { cut: NET_EDGES.length - kept.length, uncut: kept.length, pieces: pieces, ok: ok, reason: reason, parent: parent, order: order };
}

function boxNet(parent, x, y, opts) {
  var sz = opts.size || [4, 3, 2], l = sz[0] / 2, w = sz[1] / 2, h = sz[2], u = opts.unit || 80, reach = 0;
  var M = boxNetModel(opts.cut), cut = {};
  (opts.cut || []).forEach(function (e) { cut[e] = true; });
  // 面的静止位置：中心和两条半轴（x 向右、y 向后、z 向上，下面在 z = 0）
  var F = {
    '下': [[0, 0, 0], [l, 0, 0], [0, w, 0]], '上': [[0, 0, h], [l, 0, 0], [0, w, 0]],
    '前': [[0, -w, h / 2], [l, 0, 0], [0, 0, h / 2]], '后': [[0, w, h / 2], [l, 0, 0], [0, 0, h / 2]],
    '左': [[-l, 0, h / 2], [0, w, 0], [0, 0, h / 2]], '右': [[l, 0, h / 2], [0, w, 0], [0, 0, h / 2]],
  };
  var add = function (a, b, s) { return [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s]; };
  var sub = function (a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; };
  var dot = function (a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; };
  var cross3 = function (a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; };
  var rest = {};
  NET_FACES.forEach(function (f) { var c = F[f][0], a = F[f][1], b = F[f][2]; rest[f] = [add(add(c, a, -1), b, -1), add(add(c, a, 1), b, -1), add(add(c, a, 1), b, 1), add(add(c, a, -1), b, 1)]; });
  function rot(q, p, d, th) {   // 绕过 p、方向 d（单位向量）的轴转 th（罗德里格斯公式）
    var v = sub(q, p), c = Math.cos(th), s = Math.sin(th), k = dot(d, v) * (1 - c), cr = cross3(d, v);
    return [p[0] + v[0] * c + cr[0] * s + d[0] * k, p[1] + v[1] * c + cr[1] * s + d[1] * k, p[2] + v[2] * c + cr[2] * s + d[2] * k];
  }
  function same(g, a) { return rest[g].some(function (b) { return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) < 1e-9; }); }   // 面 g 有顶点 a
  function hinge(f, g) { return rest[f].filter(function (a) { return same(g, a); }); }   // 两面的公共棱：两个公共顶点
  // 每个面的展开转角：绕和父面的公共棱，朝远离父面的方向转
  var axis = {};
  M.order.forEach(function (f) {
    var g = M.parent[f][0], e = hinge(f, g), d = sub(e[1], e[0]), n = Math.hypot(d[0], d[1], d[2]);
    d = [d[0] / n, d[1] / n, d[2] / n];
    var mid = add(e[0], d, n / 2), cg = F[g][0];
    var sign = dot(sub(rot(F[f][0], e[0], d, Math.PI / 2), mid), sub(cg, mid)) < 0 ? 1 : -1;
    axis[f] = [e[0], d, sign];
  });
  // sequential 的先后：子面先于父面；连着别的面少的先展开（单独一片的侧面先放平，带着盖子的面最后），同样多时离下面远的先
  var size = {}, depth = {};
  M.order.forEach(function (f) { depth[f] = (depth[M.parent[f][0]] || 0) + 1; });
  M.order.forEach(function (f) { for (var g = f; g !== '下'; g = M.parent[g][0]) size[g] = (size[g] || 0) + 1; });
  var seq = M.order.slice().sort(function (a, b) { return size[a] - size[b] || depth[b] - depth[a] || M.order.indexOf(a) - M.order.indexOf(b); });
  function progress(f) {
    if (!M.ok) return 0;
    var t = Math.max(0, Math.min(1, opts.t || 0));
    return opts.sequential ? Math.max(0, Math.min(1, t * 5 - seq.indexOf(f))) : t;
  }
  function place(f, q, full) {   // 静止位置的点 q 随面 f 及其祖先一起转
    for (var g = f; M.parent[g]; g = M.parent[g][0]) { var a = axis[g]; q = rot(q, a[0], a[1], a[2] * Math.PI / 2 * (full ? 1 : progress(g))); }
    return q;
  }
  // opts.radius（像素）：按完全展开时离下面中心最远的顶点定 unit，展开和旋转时大小不变、不出这个半径
  NET_FACES.forEach(function (f) { rest[f].forEach(function (q) { var p = place(f, q, true); reach = Math.max(reach, Math.hypot(p[0], p[1], p[2])); }); });
  if (opts.radius) u = opts.radius / reach;
  var yaw = opts.yaw == null ? -0.8 : opts.yaw, pitch = opts.pitch == null ? 1.0 : opts.pitch;
  function view(q) {   // 绕竖轴转 yaw，再前倾 pitch；返回 [屏幕 x, 屏幕 y, 深度（越大越远）]
    var cx = q[0] * Math.cos(yaw) - q[1] * Math.sin(yaw), cy = q[0] * Math.sin(yaw) + q[1] * Math.cos(yaw);
    var dy = cy * Math.cos(pitch) - q[2] * Math.sin(pitch), dz = cy * Math.sin(pitch) + q[2] * Math.cos(pitch);
    return [x + cx * u, y - dz * u, dy];
  }
  var V = {};
  NET_FACES.forEach(function (f) { V[f] = rest[f].map(function (q) { return view(place(f, q)); }); });
  // 某点是否被别的面挡住：屏幕上落在面内，且面在该处更近
  function hidden(p, own) {
    return NET_FACES.some(function (f) {
      if (own.indexOf(f) >= 0) return false;
      var P = V[f], n = cross3(sub(P[1], P[0]), sub(P[3], P[0]));
      if (Math.abs(n[2]) < 1e-6) return false;   // 侧对视线的面不挡
      var inside = true;
      for (var i = 0; i < 4 && inside; i++) {
        var a = P[i], b = P[(i + 1) % 4], c = ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / (Math.hypot(b[0] - a[0], b[1] - a[1]) || 1);
        if (c * (n[2] > 0 ? 1 : -1) < 1) inside = false;   // 离面边不到 1 像素不算在面内，棱贴着面边时不算挡住
      }
      if (!inside) return false;
      var depth = P[0][2] - (n[0] * (p[0] - P[0][0]) + n[1] * (p[1] - P[0][1])) / n[2];
      return depth < p[2] - 1e-3;
    });
  }
  // 面：远的先画
  var fill = svgEl(parent, 'g', {}), lines = svgEl(parent, 'g', {}), hits = svgEl(parent, 'g', {}), labels = svgEl(parent, 'g', {});
  // 明暗：面的法线（翻到朝观察者一侧）和左前上方来的光的夹角
  var eye = [-Math.sin(yaw) * Math.cos(pitch), -Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)], light = [-0.35, -0.55, 0.76];
  function shade(f) {
    var P = rest[f].map(function (q) { return place(f, q); }), n = cross3(sub(P[1], P[0]), sub(P[3], P[0])), k = Math.hypot(n[0], n[1], n[2]) || 1;
    if (dot(n, eye) < 0) k = -k;
    var lit = dot(n, light) / k;
    return lit >= 0.65 ? ' bd-rcm-face-up' : lit >= 0.3 ? '' : ' bd-rcm-face-side';
  }
  NET_FACES.slice().sort(function (a, b) { return mean(V[b]) - mean(V[a]); }).forEach(function (f) {
    svgEl(fill, 'path', { d: 'M' + V[f].map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join('L') + 'Z', style: 'stroke: none', 'data-face': f }, opts.focus === f ? 'bd-fill-observe' : 'bd-fill-subject' + shade(f));
  });
  function mean(P) { return (P[0][2] + P[1][2] + P[2][2] + P[3][2]) / 4; }
  // 棱：每个面四条边；没剪开的公共棱只画一次。逐段判断看得见（实线）还是被挡（虚线）
  var edges = {}, done = {};
  NET_FACES.forEach(function (f) {
    for (var i = 0; i < 4; i++) {
      var a = rest[f][i], b = rest[f][(i + 1) % 4], g = NET_FACES.filter(function (o) { return o !== f && same(o, a) && same(o, b); })[0];
      var id = NET_EDGES.filter(function (e) { return e.indexOf(f) >= 0 && e.indexOf(g) >= 0; })[0], isCut = !!cut[id];
      if (!isCut && done[id]) continue;
      done[id] = true;
      var pa = V[f][i], pb = V[f][(i + 1) % 4], own = isCut ? [f] : [f, g], N = 24, runs = [];
      for (var k = 0; k < N; k++) {
        var s = (k + 0.5) / N, q = [pa[0] + (pb[0] - pa[0]) * s, pa[1] + (pb[1] - pa[1]) * s, pa[2] + (pb[2] - pa[2]) * s], hd = hidden(q, own);
        if (!runs.length || runs[runs.length - 1].hd !== hd) runs.push({ hd: hd, s0: k / N, s1: (k + 1) / N }); else runs[runs.length - 1].s1 = (k + 1) / N;
      }
      runs.forEach(function (r) {
        var p0 = [pa[0] + (pb[0] - pa[0]) * r.s0, pa[1] + (pb[1] - pa[1]) * r.s0], p1 = [pa[0] + (pb[0] - pa[0]) * r.s1, pa[1] + (pb[1] - pa[1]) * r.s1];
        svgEl(lines, 'line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1] }, isCut ? (r.hd ? 'bd-aux bd-observe bd-dash' : 'bd-main bd-observe') : (r.hd ? 'bd-ink bd-thin bd-dash' : 'bd-ink'));
      });
      svgEl(hits, 'line', { x1: pa[0], y1: pa[1], x2: pb[0], y2: pb[1], 'data-edge': id, style: 'stroke: transparent; stroke-width: 40px; cursor: pointer' });
      if (!edges[id]) edges[id] = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2];
    }
  });
  // 面名：写在面中心的投影处。中心被别的面挡住，或四周（沿两条半轴各 0.3）有两点以上被挡住就不写，面名不会落在挡在前面的面上
  var faces = {};
  NET_FACES.forEach(function (f) {
    var c = view(place(f, F[f][0])), a = F[f][1], b = F[f][2], vis = function (k) { return !hidden(view(place(f, add(add(F[f][0], a, k[0]), b, k[1]))), [f]); };
    faces[f] = [c[0], c[1]];
    var seen = vis([0, 0]) && [[0.3, 0], [-0.3, 0], [0, 0.3], [0, -0.3]].filter(vis).length >= 3;
    if (opts.names !== false && seen) svgEl(labels, 'text', { x: c[0], y: c[1] + 11, 'text-anchor': 'middle' }, 'bd-label', f + '面');
  });
  // 展平后各面是否重叠：完全展开时所有面落在 z = 0 上，比较矩形
  var overlap = false;
  if (M.ok) {
    var flat = NET_FACES.map(function (f) {
      var P = rest[f].map(function (q) { return place(f, q, true); });
      return [Math.min.apply(null, P.map(function (q) { return q[0]; })), Math.min.apply(null, P.map(function (q) { return q[1]; })), Math.max.apply(null, P.map(function (q) { return q[0]; })), Math.max.apply(null, P.map(function (q) { return q[1]; }))];
    });
    for (var i = 0; i < 6; i++) for (var j = i + 1; j < 6; j++) if (boxArea(flat[i], flat[j]) > 1e-6) overlap = true;
  }
  return { ok: M.ok && !overlap, pieces: M.pieces, cut: M.cut, uncut: M.uncut, reason: overlap ? '展开后有面重叠' : M.reason, overlap: overlap, order: opts.sequential ? seq : M.order, faces: faces, edges: edges };
}
