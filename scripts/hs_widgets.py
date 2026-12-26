# -*- coding: utf-8 -*-
"""页面内联互动控件（D-501 的 B 类产路：内联 SVG + 原生 JS，默认态与教材原图一致，
每节最多一张，@media print 冻结控件）。

目前只有 13.3.2 习题第 8 题的拱桥水位：拖动水位，实时给出水面宽度。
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
