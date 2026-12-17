/* spinner：转盘器材（只抽了这一个器材，随页面内联）
 *
 * 来源：interactive-teaching 技能 references/assets 下的
 *   components.js 的 svgEl / instruments/geometry.js 的 GEO_RAD、geoAt、geoMod、geoPath、GEO_SPIN、spinner
 * 只在内联了它的页面里用（当前仅数学五上「可能性」单元）。
 * 技能的 geometry.js 里其余 700 多行（圆、圆锥、旋转、树状图）与 art.js 材质库都没带。
 * 不依赖第三方库（d3 / p5 / three 均未用到），不用附第三方许可。
 * 生成：python scripts/vendor_spinner.py（不要手改本文件）
 */

function svgEl(parent, tag, attrs, cls, text) {
  var e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (var a in attrs) e.setAttribute(a, attrs[a]);
  if (cls) e.setAttribute('class', cls);
  if (text != null) e.textContent = text;
  parent.appendChild(e);
  return e;
}

var GEO_RAD = Math.PI / 180;

function geoAt(c, r, deg) { return [c[0] + r * Math.cos(deg * GEO_RAD), c[1] - r * Math.sin(deg * GEO_RAD)]; }

function geoMod(a) { return ((a % 360) + 360) % 360; }

function geoPath(pts, close) { return 'M' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') + (close ? 'Z' : ''); }

/* ---------- 概率 ---------- */
var GEO_SPIN = { '红': 'nm-spin-red', '黄': 'nm-spin-yellow', '绿': 'nm-spin-green', '蓝': 'nm-spin-blue' };

function spinner(parent, x, y, opts) {
  opts = opts || {};
  var R = opts.radius || 220, sec = opts.sectors || ['红', '绿', '黄', '红', '黄', '红', '绿'].map(function (c) { return { color: c }; });
  var total = 0, O = [x, y];
  sec.forEach(function (s) { total += s.share == null ? 1 : s.share; });
  total = total || 1;
  var rot = opts.angle == null ? -((sec[0] && sec[0].share != null ? sec[0].share : 1) / total * 180) : opts.angle;
  var hl = opts.highlight, on = sec.map(function (s, i) {
    if (hl == null) return false;
    if (Array.isArray(hl)) return hl.indexOf(i) >= 0;
    return s.color === hl || s.label === hl;
  });
  var acc = 0, idx = 0, p = 0, pointer = geoMod(-rot), lab = [];
  sec.forEach(function (s, i) {
    var w = (s.share == null ? 1 : s.share) / total * 360, d0 = 90 - rot - acc / total * 360, d1 = d0 - w;   // 顺时针排：方向递减
    var cls = GEO_SPIN[s.color] || ('bd-fill-' + (s.color || 'cat-' + (i % 6 + 1)));
    var A0 = geoAt(O, R, d0), A1 = geoAt(O, R, d1);
    var d = w > 359.5 ? 'M' + (x - R) + ',' + y + 'a' + R + ',' + R + ' 0 1 0 ' + 2 * R + ',0a' + R + ',' + R + ' 0 1 0 ' + -2 * R + ',0Z'
      : 'M' + x + ',' + y + 'L' + A0[0].toFixed(1) + ',' + A0[1].toFixed(1) + 'A' + R + ',' + R + ' 0 ' + (w > 180 ? 1 : 0) + ' 1 ' + A1[0].toFixed(1) + ',' + A1[1].toFixed(1) + 'Z';
    if (w > 1e-9) svgEl(parent, 'path', { d: d, style: 'stroke: var(--ink); stroke-width: 2px; stroke-linejoin: round' }, cls + (hl != null && !on[i] ? ' nm-spin-off' : ''));   // 有高亮时其余扇形变淡
    var from = acc / total * 360, to = (acc + (s.share == null ? 1 : s.share)) / total * 360;
    if (pointer >= from - 1e-6 && pointer < to - 1e-6) idx = i;   // 交线上取顺时针一侧
    if (on[i]) p += (s.share == null ? 1 : s.share) / total;
    lab.push([geoAt(O, R * 0.64, (d0 + d1) / 2), s.label != null ? s.label : s.color || '', w, on[i], d0, w]);
    acc += s.share == null ? 1 : s.share;
  });
  svgEl(parent, 'circle', { cx: x, cy: y, r: R }, 'bd-ink');
  if (opts.labels !== false) lab.forEach(function (q) {   // 扇形里的字避开指针：挪到扇形里指针的一侧
    if (!q[1] || q[2] * GEO_RAD * R * 0.64 <= 40) return;
    var mid = q[4] - q[5] / 2, pos = q[0];
    [0, 0.3, -0.3, 0.38, -0.38].concat(q[5] > 359 ? [0.5] : []).some(function (f) {
      pos = geoAt(O, R * 0.64, mid + q[5] * f);
      return !(Math.abs(pos[0] - x) < 48 && pos[1] < y + 20);
    });
    svgEl(parent, 'text', { x: pos[0].toFixed(1), y: (pos[1] + 11).toFixed(1), 'text-anchor': 'middle' }, 'bd-label nm-flat', q[1]);
  });
  // 指针：细长箭头，墨色、白边；中心轴钉
  var tip = [x, y - R * 0.8], wd = Math.max(8, R * 0.05);
  svgEl(parent, 'path', { d: geoPath([tip, [x + wd * 1.6, y - R * 0.8 + wd * 4], [x + wd * 0.45, y - R * 0.8 + wd * 3.4], [x + wd * 0.45, y], [x - wd * 0.45, y], [x - wd * 0.45, y - R * 0.8 + wd * 3.4], [x - wd * 1.6, y - R * 0.8 + wd * 4]], true) }, 'nm-needle');
  svgEl(parent, 'circle', { cx: x, cy: y, r: wd * 1.3 }, 'nm-hub');
  var s = sec[idx] || {};
  return { center: O, tip: tip, index: idx, label: s.label != null ? s.label : s.color || '', color: s.color || '', p: p };
}
