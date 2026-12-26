# -*- coding: utf-8 -*-
"""页面内联互动控件（D-501 的 B 类产路：内联 SVG + 原生 JS，默认态与教材原图一致，
每节最多一张，@media print 冻结控件）。

目前有 13.3.2 习题第 8 题的拱桥水位（拖动水位，给出水面宽度）与 13.2.2 图 3.2-9 的
双曲线渐近线（沿右支拖动 M，看 x_M 变大时 d 变小但不为 0）。
"""

S332 = 22.5          # 每米对应的 SVG 单位
CX332, CY332 = 70.0, 12.0


def _dbl(x1, y1, x2, y2, w=0.9):
    """尺寸线：两端带实心小三角的双箭头。"""
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    h, p = 3.4, 1.9
    out = ['<path d="M%.1f %.1f L%.1f %.1f" stroke="#111" stroke-width="%.1f"/>'
           % (x1, y1, x2, y2, w)]
    for (px, py, sgn) in ((x2, y2, 1), (x1, y1, -1)):
        bx, by = px - sgn * h * math.cos(a), py - sgn * h * math.sin(a)
        ox, oy = p * -math.sin(a), p * math.cos(a)
        out.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="#111"/>'
                   % (px, py, bx + ox, by + oy, bx - ox, by - oy))
    return "".join(out)


def _arc332():
    pts = []
    for i in range(41):
        x = -62.0 + 124.0 * i / 40.0
        pts.append("L%.1f %.1f" % (CX332 + x, CY332 + x * x / (2.0 * S332)))
    return " ".join(pts)


def w332i() -> str:
    """13.3.2 习题第 8 题：抛物线形拱桥，拱顶离水面 2 m、水面宽 4 m，可拖动水位。"""
    arc = _arc332()
    tun = "M8 %.1f %s L132 116 L8 116 Z" % (CY332 + 62 * 62 / (2 * S332), arc)
    y0 = CY332 + 2 * S332                     # 默认水面（深 2 m）
    dim2 = _dbl(CX332, CY332 + 2, CX332, y0 - 2)
    dim4 = _dbl(CX332 - 45 + 3, 108, CX332 + 45 - 3, 108)
    wave_y = y0 + 10
    waves = " ".join("M%d %.1f h8" % (x, wave_y + (x // 22) * 2 - 4)
                     for x in range(6, 136, 22))
    return (
        '<div class="w332i">'
        '<svg viewBox="0 0 140 120" style="width:100%;height:auto;display:block" '
        'role="img" aria-label="抛物线形拱桥：拱顶离水面 2 米，水面宽 4 米">'
        '<defs>'
        '<pattern id="w332-brick" width="16" height="8" patternUnits="userSpaceOnUse">'
        '<rect width="16" height="8" fill="#e3d6b8"/>'
        '<path d="M0 0H16M0 8H16M0 0V8M8 0V8" stroke="#cdbb98" stroke-width=".7" fill="none"/>'
        '</pattern>'
        '<clipPath id="w332-tun"><path d="' + tun + '"/></clipPath>'
        '</defs>'
        '<rect width="140" height="116" fill="url(#w332-brick)"/>'
        '<path d="' + tun + '" fill="#ffffff"/>'
        '<g clip-path="url(#w332-tun)">'
        '<rect id="w332-water" x="0" y="%.1f" width="140" height="60" fill="#bfe3f5"/>'
        '<path id="w332-wave" d="%s" fill="none" stroke="#8fd0e8" stroke-width="1.1"/>'
        '</g>'
        '<path d="M8 %.1f %s" fill="none" stroke="#111" stroke-width="2"/>'
        '<g id="w332-dim2">' % (y0, waves, CY332 + 62 * 62 / (2 * S332), arc)
        + dim2 +
        '</g><g id="w332-dim4">' + dim4 + '</g>'
        '<circle cx="%.1f" cy="%.1f" r="1.8" fill="#111"/>' % (CX332, CY332)
        + '<text x="%.1f" y="%.1f" font-size="13" fill="#111" text-anchor="middle" '
          'font-family="Times New Roman,serif">O</text>' % (CX332 + 9, CY332 + 13)
        + '<text id="w332-t2" x="%.1f" y="%.1f" font-size="13" fill="#111" '
          'text-anchor="middle" font-family="Times New Roman,serif">2</text>'
          % (CX332 + 8, (CY332 + y0) / 2 + 4)
        + '<text id="w332-t4" x="%.1f" y="%.1f" font-size="13" fill="#111" '
          'text-anchor="middle" font-family="Times New Roman,serif">4</text>'
          % (CX332, 105)
        + '</svg>'
        '<div style="margin:.35em 0 0;font-size:.86em;color:#333;line-height:1.5">'
        '<span id="w332-info">水深 2.0 m，水面宽 4.0 m</span>'
        '<input id="w332-rng" type="range" min="1.2" max="3.8" step="0.05" value="2" '
        'aria-label="水位" style="display:block;width:100%;margin:.3em 0 0;accent-color:#1a6f6a">'
        '<span style="font-size:.92em;color:#777">拖动滑块改变水位，看水面宽度怎么变</span>'
        '</div></div>')


W332I_JS = r"""
(function () {
  var box = document.querySelector('.w332i');
  if (!box) return;
  var S = 22.5, CY = 12, CX = 70,
      water = box.querySelector('#w332-water'),
      wave = box.querySelector('#w332-wave'),
      dim4 = box.querySelector('#w332-dim4'),
      dim2 = box.querySelector('#w332-dim2'),
      t4 = box.querySelector('#w332-t4'),
      t2 = box.querySelector('#w332-t2'),
      rng = box.querySelector('#w332-rng'),
      info = box.querySelector('#w332-info');
  function hw(dy) { return Math.sqrt(2 * S * dy); }
  function dbl(x1, x2, y) {
    var h = 3.4, p = 1.9;
    return '<path d="M' + x1 + ' ' + y + ' L' + x2 + ' ' + y + '" stroke="#111" stroke-width="0.9"/>' +
      '<path d="M' + x2 + ' ' + y + ' L' + (x2 - h) + ' ' + (y - p) + ' L' + (x2 - h) + ' ' +
      (y + p) + ' Z" fill="#111"/>' +
      '<path d="M' + x1 + ' ' + y + ' L' + (x1 + h) + ' ' + (y - p) + ' L' + (x1 + h) + ' ' +
      (y + p) + ' Z" fill="#111"/>';
  }
  function draw(deep) {
    var dy = deep * S, y = CY + dy, half = hw(dy), w = 2 * half / S;
    water.setAttribute('y', y.toFixed(1));
    water.setAttribute('height', (116 - y).toFixed(1));
    var d = [];
    for (var x0 = 6; x0 < 136; x0 += 22) {
      d.push('M' + x0 + ' ' + (y + 9 + (x0 % 44 === 6 ? 0 : 3)) + ' h9');
    }
    wave.setAttribute('d', d.join(' '));
    dim4.innerHTML = dbl(CX - half + 3, CX + half - 3, 108);
    t2.setAttribute('y', (CY + dy / 2 + 4).toFixed(1));
    info.textContent = '水深 ' + deep.toFixed(1) + ' m，水面宽 ' + w.toFixed(1) + ' m';
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value)); });
  draw(2);
})();
"""

W332I_PRINT_CSS = "@media print{.w332i input{display:none!important}}"

# ---------------------------------------------------------------- 13.2.2 图 3.2-9

S322 = 24.0            # 每个单位对应的 SVG 单位
CX322, CY322 = 160.0, 110.0
A322, B322 = 3.0, 2.0  # 双曲线 x²/9 − y²/4 = 1


def _hyp322(sign):
    """双曲线一支（sign=+1 右支、−1 左支）：x = 1.5·√(y²+4)，y 从 −3.9 到 3.9。"""
    pts = []
    for i in range(61):
        y = -3.9 + 7.8 * i / 60.0
        x = sign * 1.5 * (y * y + 4) ** 0.5
        pts.append("%s%.1f %.1f" % ("M" if i == 0 else "L", CX322 + S322 * x,
                                    CY322 - S322 * y))
    return " ".join(pts)


def _mt322(base, sub, x, y, fs=13):
    if sub:
        return ('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,'
                'serif" font-style="italic" font-size="%d" fill="#111">%s'
                '<tspan dy="4" font-size="%d">%s</tspan></text>'
                % (x, y, fs, base, int(fs * 0.72), sub))
    return ('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,serif" '
            'font-style="italic" font-size="%d" fill="#111">%s</text>' % (x, y, fs, base))


def w322c() -> str:
    """13.2.2 图 3.2-9：双曲线与渐近线。拖动 M 沿右支右上走，看 x_M 变大、d 变小但不为 0。"""
    xm, ym = 4.8, (2.0 / 3.0) * (4.8 ** 2 - 9) ** 0.5          # 默认 M
    t = (2 * xm - 3 * ym) / 13.0
    qx, qy = xm - 2 * t, ym + 3 * t
    mx, my = CX322 + S322 * xm, CY322 - S322 * ym
    Qx, Qy = CX322 + S322 * qx, CY322 - S322 * qy
    midx, midy = (mx + Qx) / 2.0, (my + Qy) / 2.0
    ux, uy = (mx - Qx), (my - Qy)
    n = (ux * ux + uy * uy) ** 0.5 or 1.0
    ux, uy = ux / n, uy / n
    vx, vy = 3 / 13 ** 0.5, -2 / 13 ** 0.5                      # 渐近线方向（屏幕）
    P0 = (Qx + ux * 5.5, Qy + uy * 5.5)
    P1 = (P0[0] + vx * 5.5, P0[1] + vy * 5.5)
    P2 = (Qx + vx * 5.5, Qy + vy * 5.5)
    d = (2 * xm - 3 * ym) / 13 ** 0.5

    s = ['<div class="w322c">',
         '<svg viewBox="0 0 320 220" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="双曲线 x²/9 − y²/4 = 1 与渐近线，M 在右支上，d 为 M 到渐近线的距离">']
    # 坐标轴
    s.append('<path d="M22 110 H302 M302 110 l-7 -3.2 v6.4 Z" fill="#111" stroke="#111" '
             'stroke-width="1.4"/>')
    s.append('<path d="M160 200 V16 M160 16 l-3.2 -7 h6.4 Z" fill="#111" stroke="#111" '
             'stroke-width="1.4"/>')
    s.append(_mt322("x", "", 296, 126))
    s.append(_mt322("y", "", 172, 26))
    # 渐近线
    s.append('<path d="M%.1f %.1f L%.1f %.1f M%.1f %.1f L%.1f %.1f" stroke="#111" '
             'stroke-width="1.7" fill="none"/>'
             % (CX322 - S322 * 6.55, CY322 + S322 * 4.37, CX322 + S322 * 6.55,
                CY322 - S322 * 4.37, CX322 - S322 * 6.55, CY322 - S322 * 4.37,
                CX322 + S322 * 6.55, CY322 + S322 * 4.37))
    # 虚线矩形
    s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#111" '
             'stroke-width="1.3" stroke-dasharray="7 5"/>'
             % (CX322 - S322 * 3, CY322 - S322 * 2, S322 * 6, S322 * 4))
    # 双曲线
    s.append('<path d="%s" fill="none" stroke="#1aa3e0" stroke-width="2.2"/>' % _hyp322(1))
    s.append('<path d="%s" fill="none" stroke="#1aa3e0" stroke-width="2.2"/>' % _hyp322(-1))
    # 顶点、虚轴端点、焦点
    for x, y in ((CX322 - 72, 110), (CX322 + 72, 110), (CX322, 62), (CX322, 158),
                 (CX322 - 86.5, 110), (CX322 + 86.5, 110)):
        s.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#111"/>' % (x, y))
    s.append(_mt322("A", "1", CX322 - 66, 92))
    s.append(_mt322("A", "2", CX322 + 66, 92))
    s.append(_mt322("B", "2", CX322 + 14, 56))
    s.append(_mt322("B", "1", CX322 + 14, 174))
    s.append(_mt322("F", "1", CX322 - 88, 132))
    s.append(_mt322("F", "2", CX322 + 88, 132))
    s.append(_mt322("O", "", CX322 + 11, 126))
    # M、Q、d（这些由脚本改写）
    s.append('<line id="w322c-qs" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e5007d" '
             'stroke-width="1.9"/>' % (Qx, Qy, mx, my))
    s.append('<path id="w322c-rt" d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" '
             'stroke="#e5007d" stroke-width="1.1"/>' % (P0[0], P0[1], P1[0], P1[1], P2[0], P2[1]))
    s.append('<circle id="w322c-q" cx="%.1f" cy="%.1f" r="2.4" fill="#e5007d"/>' % (Qx, Qy))
    s.append(_mt322("Q", "", Qx - 9, Qy - 4))
    s.append('<circle id="w322c-m" cx="%.1f" cy="%.1f" r="3.4" fill="#e5007d" stroke="#fff" '
             'stroke-width="1.2"/>' % (mx, my))
    s.append('<text id="w322c-mlab" x="%.1f" y="%.1f" font-family="Times New Roman,serif" '
             'font-style="italic" font-size="13" fill="#111">M</text>' % (mx + 8, my + 12))
    s.append('<text id="w322c-dlab" x="%.1f" y="%.1f" font-family="Times New Roman,serif" '
             'font-style="italic" font-size="13" fill="#e5007d">d</text>'
             % (midx + 10, midy - 6))
    s.append('</svg>')
    s.append('<div class="w322c-in" style="margin:.3em 0 0;font-size:.85em;color:#333;'
             'line-height:1.5"><span id="w322c-out">x<sub>M</sub> = %.2f，d = %.2f</span>'
             '<input id="w322c-rng" type="range" min="0" max="100" step="1" value="52" '
             'aria-label="点 M 在双曲线右支上的位置" '
             'style="display:block;width:100%%;margin:.25em 0 0;accent-color:#c2185b">'
             '<span style="font-size:.92em;color:#777">拖动滑块＝沿曲线拖动 M</span></div>'
             '</div>' % (xm, d))
    return "".join(s)


W322C_JS = r"""
(function () {
  var box = document.querySelector('.w322c');
  if (!box) return;
  var S = 24, CX = 160, CY = 110,
      m = box.querySelector('#w322c-m'), mlab = box.querySelector('#w322c-mlab'),
      q = box.querySelector('#w322c-q'), qs = box.querySelector('#w322c-qs'),
      rt = box.querySelector('#w322c-rt'), dlab = box.querySelector('#w322c-dlab'),
      rng = box.querySelector('#w322c-rng'), out = box.querySelector('#w322c-out');
  var SQ13 = Math.sqrt(13);
  function draw(v) {
    var x = 3.12 + (v / 100) * 3.23,                 // 3.12 .. 6.35
        y = (2 / 3) * Math.sqrt(x * x - 9),
        t = (2 * x - 3 * y) / 13,
        qx = x - 2 * t, qy = y + 3 * t,
        d = (2 * x - 3 * y) / SQ13,
        mx = CX + S * x, my = CY - S * y,
        Qx = CX + S * qx, Qy = CY - S * qy;
    m.setAttribute('cx', mx.toFixed(1)); m.setAttribute('cy', my.toFixed(1));
    mlab.setAttribute('x', (mx + 8).toFixed(1)); mlab.setAttribute('y', (my + 12).toFixed(1));
    q.setAttribute('cx', Qx.toFixed(1)); q.setAttribute('cy', Qy.toFixed(1));
    qs.setAttribute('x2', mx.toFixed(1)); qs.setAttribute('y2', my.toFixed(1));
    qs.setAttribute('x1', Qx.toFixed(1)); qs.setAttribute('y1', Qy.toFixed(1));
    var ux = mx - Qx, uy = my - Qy, n = Math.sqrt(ux * ux + uy * uy) || 1;
    ux /= n; uy /= n;
    var vx = 3 / SQ13, vy = -2 / SQ13,
        p0x = Qx + ux * 5.5, p0y = Qy + uy * 5.5,
        p1x = p0x + vx * 5.5, p1y = p0y + vy * 5.5,
        p2x = Qx + vx * 5.5, p2y = Qy + vy * 5.5;
    rt.setAttribute('d', 'M' + p0x.toFixed(1) + ' ' + p0y.toFixed(1) + ' L' +
      p1x.toFixed(1) + ' ' + p1y.toFixed(1) + ' L' + p2x.toFixed(1) + ' ' + p2y.toFixed(1));
    dlab.setAttribute('x', ((mx + Qx) / 2 + 10).toFixed(1));
    dlab.setAttribute('y', ((my + Qy) / 2 - 6).toFixed(1));
    out.innerHTML = 'x<sub>M</sub> = ' + x.toFixed(2) + '，d = ' + d.toFixed(2);
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value)); });
  draw(parseFloat(rng.value));
})();
"""

W322C_PRINT_CSS = "@media print{.w322c input{display:none!important}}"


