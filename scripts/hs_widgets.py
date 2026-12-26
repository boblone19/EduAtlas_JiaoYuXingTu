# -*- coding: utf-8 -*-
"""页面内联互动控件（D-501 的 B 类产路：内联 SVG + 原生 JS，默认态与教材原图一致，
每节最多一张，@media print 冻结控件）。

目前有 13.3.2 习题第 8 题的拱桥水位（拖动水位，给出水面宽度）、13.2.2 图 3.2-9 的
双曲线渐近线（沿右支拖动 M，看 x_M 变大时 d 变小但不为 0）、13.3.1 图 3.3-1
的抛物线定义（沿准线拖动 H，M 随之运动并画出抛物线）、15.1.1 图 5.1-1 的割线
趋近切线（拖动 P 沿抛物线趋近 P₀，看割线斜率收向切线斜率），以及 4.2 图 4.2-6
指数函数族、4.4 图 4.4-4 对数函数族（保留教材原图的整族曲线做默认态，滑块扫
底数 a 高亮当前一条），5.6 例 1 的 y=Asin(ωx+φ) 参数实验台（默认态等同
图 5.6-7，勾「显示五点」即图 5.6-8，一条组件覆盖两图），以及 8.6.2 图 8.6-8 的
旗杆与影子（斜二测斜视图里拖太阳方位让影子在地面上转，B 处的空间直角标记跟着
转，说明 AB⊥BC 是空间关系而不是图上量出来的角）。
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

# ---------------------------------------------------------------- 13.3.1 图 3.3-1

S331_LX = 50.0                        # 准线 l：x = 50
S331_FX, S331_FY = 150.0, 110.0       # 定点 F
S331_VX, S331_VY = 100.0, 110.0       # 抛物线顶点（F 到 l 的中点）
S331_P4 = 200.0                       # 4p = 2·|F 到 l| = 200
S331_H0Y = 48.0                       # 默认 H 的 y（取教材原图中 H 的位置）
S331_UNIT = 26.0                      # 1 个长度单位对应的 SVG 单位
S331_Y0, S331_Y1 = 20.0, 168.0        # 滑块映射的 H 的 y 范围
S331_MS = 80.0                        # m 的半长


def _par331(y0=6.0, y1=184.0, n=44):
    """抛物线 (y−110)² = 200(x−100)，屏幕坐标逐点取。"""
    pts = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        x = S331_VX + (y - S331_VY) ** 2 / S331_P4
        pts.append("%s%.1f %.1f" % ("M" if i == 0 else "L", x, y))
    return " ".join(pts)


def _ext331(ex, ey, ux, uy, sgn, L):
    """从 E 沿 sgn·u 出发，返回到画布边界（x∈[2,202], y∈[2,188]）为止的长度，上限 L。

    直接给固定半长时，H 拖到两端会把 m 推到画布外被 viewBox 硬裁，端点像被切断；
    按边界缩短后线自然收在画框内。
    """
    ax, ay = ux * sgn, uy * sgn
    tx = (202 - ex) / ax if ax > 0 else (2 - ex) / ax if ax < 0 else 1e9
    ty = (188 - ey) / ay if ay > 0 else (2 - ey) / ay if ay < 0 else 1e9
    return max(min(L, abs(tx), abs(ty)), 10.0)


def _m331(hy):
    """给定 H 的 y（H 在准线上），返回 H、M、E 与 m 的两端点。

    M 是线段 FH 的垂直平分线 m 与 MH（MH⊥l，即水平）的交点，于是恒有
    |MF| = |MH| = M 到准线的距离，M 落在抛物线上。
    """
    import math
    hx = S331_LX
    mx = S331_VX + (hy - S331_VY) ** 2 / S331_P4
    ex, ey = (hx + S331_FX) / 2.0, (hy + S331_FY) / 2.0
    dx, dy = S331_FX - hx, S331_FY - hy
    n = math.hypot(dx, dy) or 1.0
    ux, uy = -dy / n, dx / n
    L1 = _ext331(ex, ey, ux, uy, 1, S331_MS)
    L2 = _ext331(ex, ey, ux, uy, -1, S331_MS)
    return (hx, hy), (mx, hy), (ex, ey), (ex - ux * L2, ey - uy * L2,
                                          ex + ux * L1, ey + uy * L1)


def w331h() -> str:
    """13.3.1 图 3.3-1：拖动准线上的点 H，M（FH 垂直平分线与 MH 的交点）随之运动并画出抛物线。"""
    (hx, hy), (mx, my), (ex, ey), (m1x, m1y, m2x, m2y) = _m331(S331_H0Y)
    val = (S331_H0Y - S331_Y0) / (S331_Y1 - S331_Y0) * 100.0
    d = (mx - S331_LX) / S331_UNIT
    # M 的标签沿 FH 方向（m 的法向）外移，H 拖到两端时也不会贴到画布边或压住 m
    import math as _math
    _dx, _dy = S331_FX - S331_LX, S331_FY - S331_H0Y
    _n = _math.hypot(_dx, _dy) or 1.0
    _ux, _uy = -_dy / _n, _dx / _n
    mxl, myl = mx + 13 * _uy, my - 13 * _ux
    s = ['<div class="w331h">',
         '<svg viewBox="0 0 204 190" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="抛物线定义：H 在定直线 l 上，M 是线段 FH 的垂直平分线 m '
         '与 MH 的交点，拖动 H 时 M 的轨迹是一条抛物线">']
    # 准线 l 与抛物线轨迹
    s.append('<line x1="%.1f" y1="4" x2="%.1f" y2="186" stroke="#111" stroke-width="2"/>'
             % (S331_LX, S331_LX))
    s.append(_mt322("l", "", S331_LX - 13, 40))
    s.append('<path d="%s" fill="none" stroke="#e5007d" stroke-width="1.8" '
             'stroke-dasharray="3 4"/>' % _par331())
    # FH、m、MH
    s.append('<line id="w331h-fh" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#9a9a9a" '
             'stroke-width="1.6"/>' % (hx, hy, S331_FX, S331_FY))
    s.append('<line id="w331h-m" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1aa3e0" '
             'stroke-width="1.9"/>' % (m1x, m1y, m2x, m2y))
    s.append('<line id="w331h-mh" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e07b00" '
             'stroke-width="1.9"/>' % (hx, hy, mx, my))
    # H 处的直角（MH⊥l）
    s.append('<path id="w331h-rt" d="M%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" '
             'stroke="#e07b00" stroke-width="1.1"/>'
             % (hx, hy - 6, hx + 6, hy - 6, hx + 6, hy))
    # 点与标签
    s.append('<circle id="w331h-e" cx="%.1f" cy="%.1f" r="2.6" fill="#111"/>' % (ex, ey))
    s.append('<circle id="w331h-h" cx="%.1f" cy="%.1f" r="3.2" fill="#111"/>' % (hx, hy))
    s.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="#111"/>' % (S331_FX, S331_FY))
    s.append('<circle id="w331h-mm" cx="%.1f" cy="%.1f" r="3.4" fill="#e5007d" stroke="#fff" '
             'stroke-width="1.1"/>' % (mx, my))
    s.append('<text id="w331h-hlab" x="%.1f" y="%.1f" text-anchor="middle" '
             'font-family="Times New Roman,serif" font-style="italic" font-size="14" '
             'fill="#111">H</text>' % (S331_LX - 11, hy + 5))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,serif" '
             'font-style="italic" font-size="14" fill="#111">F</text>'
             % (S331_FX + 10, S331_FY + 6))
    s.append('<text id="w331h-mlab" x="%.1f" y="%.1f" text-anchor="middle" '
             'font-family="Times New Roman,serif" font-style="italic" font-size="14" '
             'fill="#111">M</text>' % (mxl, myl))
    s.append('<text id="w331h-elab" x="%.1f" y="%.1f" text-anchor="middle" '
             'font-family="Times New Roman,serif" font-style="italic" font-size="14" '
             'fill="#111">E</text>' % (ex - 13, ey - 2))
    s.append('<text id="w331h-lmlab" x="%.1f" y="%.1f" text-anchor="middle" '
             'font-family="Times New Roman,serif" font-size="13" fill="#1aa3e0">m</text>'
             % (m1x + 12, m1y + 10))
    s.append('</svg>')
    s.append('<div class="w331h-in" style="margin:.3em 0 0;font-size:.85em;color:#333;'
             'line-height:1.5"><span id="w331h-out">|<i>MF</i>| = |<i>MH</i>| = %.2f</span>'
             '<input id="w331h-rng" type="range" min="0" max="100" step="1" value="%d" '
             'aria-label="点 H 在准线上的位置" '
             'style="display:block;width:100%%;margin:.25em 0 0;accent-color:#c2185b">'
             '<span style="font-size:.92em;color:#777">拖动滑块＝沿直线 <i>l</i> 拖动点 <i>H'
             '</i>，看点 <i>M</i> 画出什么</span></div></div>' % (d, round(val)))
    return "".join(s)


W331H_JS = r"""
(function () {
  var box = document.querySelector('.w331h');
  if (!box) return;
  var LX = 50, FX = 150, FY = 110, VX = 100, P4 = 200, UNIT = 26, L = 80,
      fh = box.querySelector('#w331h-fh'), lm = box.querySelector('#w331h-m'),
      mh = box.querySelector('#w331h-mh'), rt = box.querySelector('#w331h-rt'),
      pH = box.querySelector('#w331h-h'), lH = box.querySelector('#w331h-hlab'),
      pM = box.querySelector('#w331h-mm'), lM = box.querySelector('#w331h-mlab'),
      pE = box.querySelector('#w331h-e'), lE = box.querySelector('#w331h-elab'),
      lml = box.querySelector('#w331h-lmlab'),
      rng = box.querySelector('#w331h-rng'), out = box.querySelector('#w331h-out');
  function at(el, k, v) { el.setAttribute(k, v.toFixed(1)); }
  function ext(ex, ey, ux, uy, sgn, L) {
    var ax = ux * sgn, ay = uy * sgn,
        tx = ax > 0 ? (202 - ex) / ax : ax < 0 ? (2 - ex) / ax : 1e9,
        ty = ay > 0 ? (188 - ey) / ay : ay < 0 ? (2 - ey) / ay : 1e9;
    return Math.max(Math.min(L, Math.abs(tx), Math.abs(ty)), 10);
  }
  function draw(v) {
    var hy = 20 + 1.48 * v,
        mx = VX + (hy - FY) * (hy - FY) / P4,
        ex = (LX + FX) / 2, ey = (hy + FY) / 2,
        dx = FX - LX, dy = FY - hy, n = Math.sqrt(dx * dx + dy * dy) || 1,
        ux = -dy / n, uy = dx / n,
        L1 = ext(ex, ey, ux, uy, 1, L), L2 = ext(ex, ey, ux, uy, -1, L);
    at(fh, 'y1', hy); at(fh, 'y2', FY);
    at(lm, 'x1', ex - ux * L2); at(lm, 'y1', ey - uy * L2);
    at(lm, 'x2', ex + ux * L1); at(lm, 'y2', ey + uy * L1);
    at(lml, 'x', ex - ux * L2 + 12); at(lml, 'y', ey - uy * L2 + 10);
    at(mh, 'y1', hy); at(mh, 'y2', hy); at(mh, 'x2', mx);
    rt.setAttribute('d', 'M' + LX + ' ' + (hy - 6).toFixed(1) + ' L' + (LX + 6) + ' ' +
      (hy - 6).toFixed(1) + ' L' + (LX + 6) + ' ' + hy.toFixed(1));
    at(pH, 'cy', hy); at(lH, 'y', hy + 5);
    at(pM, 'cx', mx); at(pM, 'cy', hy);
    at(lM, 'x', mx + 13 * uy); at(lM, 'y', hy - 13 * ux);
    at(pE, 'cx', ex); at(pE, 'cy', ey); at(lE, 'x', ex - 13); at(lE, 'y', ey - 2);
    out.innerHTML = '|<i>MF</i>| = |<i>MH</i>| = ' + ((mx - LX) / UNIT).toFixed(2);
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value)); });
  draw(parseFloat(rng.value));
})();
"""

W331H_PRINT_CSS = "@media print{.w331h input{display:none!important}}"

# ---------------------------------------------------------------- 15.1.1 图 5.1-1

S511_X0, S511_Y0 = 50.0, 280.0        # 原点在画布中的位置
S511_S = 60.0                         # 每个单位对应的 SVG 单位
S511_XMIN, S511_XMAX = -0.72, 2.15    # 抛物线的绘制范围


def _p511(x, y):
    """数学坐标 → 屏幕坐标。"""
    return S511_X0 + S511_S * x, S511_Y0 - S511_S * y


def _par511(x0=S511_XMIN, x1=S511_XMAX, n=58):
    pts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        px, py = _p511(x, x * x)
        pts.append("%s%.1f %.1f" % ("M" if i == 0 else "L", px, py))
    return " ".join(pts)


def _seg511(px, py, dx, dy, t0, t1):
    """从 (px,py) 沿 (dx,dy) 方向（已归一）取 t∈[t0,t1] 的一段。"""
    return (px + dx * t0, py + dy * t0, px + dx * t1, py + dy * t1)


def _sec511(x):
    """返回割线 P0P 在画布内的一段（两端点屏幕坐标）。"""
    import math
    x0, y0 = _p511(1.0, 1.0)
    x1, y1 = _p511(x, x * x)
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1.0
    return _seg511(x0, y0, dx / n, dy / n, -34.0, 168.0)


def w511a() -> str:
    """15.1.1 图 5.1-1：P 沿抛物线 y=x² 趋近 P₀(1,1)，割线 P₀P 的斜率趋近切线斜率 2。"""
    x = 2.0
    sx1, sy1, sx2, sy2 = _sec511(x)
    px, py = _p511(x, x * x)
    p0x, p0y = _p511(1.0, 1.0)
    tk0 = _p511(0.55, 2 * 0.55 - 1)
    tk1 = _p511(2.16, 2 * 2.16 - 1)
    k = x + 1
    v = (2.10 - x) / 1.08 * 100.0
    s = ['<div class="w511a">',
         '<svg viewBox="0 0 200 310" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="抛物线 y=x² 上点 P 沿曲线趋近 P₀(1,1)，割线 P₀P 的斜率'
         '趋近切线 P₀T 的斜率 2">']
    # 坐标轴
    s.append('<path d="M6 %.1f H190 M190 %.1f l-3.4 -7 v14 Z" fill="#111" stroke="#111" '
             'stroke-width="1.3"/>' % (S511_Y0, S511_Y0))
    s.append('<path d="M%.1f 300 V10 M%.1f 10 l-3.4 7 h6.8 Z" fill="#111" stroke="#111" '
             'stroke-width="1.3"/>' % (S511_X0, S511_X0))
    s.append(_mt322("x", "", 184, S511_Y0 - 9))
    s.append(_mt322("y", "", S511_X0 + 12, 18))
    s.append(_mt322("O", "", S511_X0 - 11, S511_Y0 + 13))
    # 刻度
    for xv in (1, 2):
        cx, cy = _p511(xv, 0)
        s.append('<path d="M%.1f %.1f v5" stroke="#111" stroke-width="1.1"/>' % (cx, cy))
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,'
                 'serif" font-size="12" fill="#111">%d</text>' % (cx, cy + 17, xv))
    for yv in (1, 2, 3, 4):
        cx, cy = _p511(0, yv)
        s.append('<path d="M%.1f %.1f h-5" stroke="#111" stroke-width="1.1"/>' % (cx, cy))
        s.append('<text x="%.1f" y="%.1f" text-anchor="end" font-family="Times New Roman,'
                 'serif" font-size="12" fill="#111">%d</text>' % (cx - 8, cy + 4, yv))
    # 抛物线
    s.append('<path d="%s" fill="none" stroke="#111" stroke-width="1.9"/>' % _par511())
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,serif" '
             'font-size="13" fill="#111">y = x²</text>' % _p511(1.25, 3.6))
    # 切线 P₀T
    s.append('<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="#1aa3e0" '
             'stroke-width="1.9"/>' % (tk0[0], tk0[1], tk1[0], tk1[1]))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,serif" '
             'font-style="italic" font-size="14" fill="#1aa3e0">T</text>'
             % (tk1[0] + 8, tk1[1] + 4))
    # 割线 P₀P
    s.append('<line id="w511a-sec" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e5007d" '
             'stroke-width="1.9"/>' % (sx1, sy1, sx2, sy2))
    # 点
    s.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="#1aa3e0" stroke="#fff" '
             'stroke-width="1.1"/>' % (p0x, p0y))
    s.append('<circle id="w511a-p" cx="%.1f" cy="%.1f" r="3.6" fill="#e5007d" stroke="#fff" '
             'stroke-width="1.1"/>' % (px, py))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,serif" '
             'font-style="italic" font-size="14" fill="#111">P<tspan dy="4" font-size="10">0'
             '</tspan></text>' % (p0x - 16, p0y + 6))
    s.append('<text id="w511a-plab" x="%.1f" y="%.1f" text-anchor="middle" '
             'font-family="Times New Roman,serif" font-style="italic" font-size="14" '
             'fill="#111">P</text>' % (px + 12, py - 4))
    s.append('</svg>')
    s.append('<div class="w511a-in" style="margin:.3em 0 0;font-size:.85em;color:#333;'
             'line-height:1.5"><span id="w511a-out"><i>x</i> = %.2f，割线 '
             '<i>k</i> = %.2f（切线 <i>k</i><sub>0</sub> = 2.00）</span>'
             '<input id="w511a-rng" type="range" min="0" max="100" step="1" value="%d" '
             'aria-label="点 P 在抛物线上的位置" '
             'style="display:block;width:100%%;margin:.25em 0 0;accent-color:#c2185b">'
             '<span style="font-size:.92em;color:#777">向右拖＝让 <i>P</i> 沿抛物线趋近 '
             '<i>P</i><sub>0</sub>，看割线怎么变成切线</span></div></div>'
             % (x, k, round(v)))
    return "".join(s)


W511A_JS = r"""
(function () {
  var box = document.querySelector('.w511a');
  if (!box) return;
  var X0 = 50, Y0 = 280, S = 60,
      sec = box.querySelector('#w511a-sec'),
      pP = box.querySelector('#w511a-p'), lP = box.querySelector('#w511a-plab'),
      rng = box.querySelector('#w511a-rng'), out = box.querySelector('#w511a-out');
  function at(el, k, v) { el.setAttribute(k, v.toFixed(1)); }
  function draw(v) {
    var x = 1.02 + (100 - v) / 100 * 1.08,
        x0 = X0 + S, y0 = Y0 - S,
        x1 = X0 + S * x, y1 = Y0 - S * x * x,
        dx = x1 - x0, dy = y1 - y0, n = Math.sqrt(dx * dx + dy * dy) || 1;
    dx /= n; dy /= n;
    at(sec, 'x1', x0 - dx * 34); at(sec, 'y1', y0 - dy * 34);
    at(sec, 'x2', x0 + dx * 168); at(sec, 'y2', y0 + dy * 168);
    at(pP, 'cx', x1); at(pP, 'cy', y1);
    at(lP, 'x', x1 + 12); at(lP, 'y', y1 - 4);
    out.innerHTML = '<i>x</i> = ' + x.toFixed(2) + '，割线 <i>k</i> = ' +
      (x + 1).toFixed(2) + '（切线 <i>k</i><sub>0</sub> = 2.00）';
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value)); });
  draw(parseFloat(rng.value));
})();
"""

W511A_PRINT_CSS = "@media print{.w511a input{display:none!important}}"

# ---------------------------------------------------------------- 4.2 图 4.2-6 / 4.4 图 4.4-4
# 两处都是「选若干个底数 a 画同一族图象，看位置、公共点和变化趋势」，教材原图只是把
# 六个（五个）底数的曲线叠在一张图上。互动版保留原族的全部曲线做默认态，再加一个
# 扫 a 的滑块把「当前这条」高亮出来。

F42_OX, F42_OY = 110.0, 210.0     # 指数族：原点、1 单位对应的 x / y 长度
F42_SX, F42_SY = 38.0, 24.0
F42_X0, F42_X1 = -2.6, 3.9
F42_YMAX = 8.4

F44_OX, F44_OY = 70.0, 120.0      # 对数族
F44_SX, F44_SY = 42.0, 34.0
F44_X0, F44_X1 = 0.05, 5.4
F44_YMAX = 2.7

F42_A = (2.0, 3.0, 4.0, 0.5, 1.0 / 3, 0.25)
F44_A = (2.0, 3.0, 4.0, 0.25, 1.0 / 3)


def _exp_path(a, ox, oy, sx, sy, x0, x1, ymax, n=140):
    """y = a^x 的一段折线；y 超过 ymax 即停。"""
    pts, started = [], False
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = a ** x
        if y > ymax:
            if started:
                break
            continue
        pts.append("%s%.1f %.1f" % ("M" if not started else "L", ox + sx * x, oy - sy * y))
        started = True
    return " ".join(pts)


def _log_path(a, ox, oy, sx, sy, x0, x1, ymax, n=140):
    """y = log_a x 的一段折线；对数刻度采样，靠近 0 处不至于太疏。"""
    import math
    pts, started = [], False
    for i in range(n + 1):
        x = x0 * (x1 / x0) ** (i / float(n))
        y = math.log(x) / math.log(a)
        if abs(y) > ymax:
            if started:
                break
            continue
        pts.append("%s%.1f %.1f" % ("M" if not started else "L", ox + sx * x, oy - sy * y))
        started = True
    return " ".join(pts)


def _axes42():
    """指数族的坐标轴与刻度。"""
    s = ['<path d="M20 %.1f H292 M292 %.1f l-3.4 -7 v14 Z" fill="#111" stroke="#111" '
         'stroke-width="1.3"/>' % (F42_OY, F42_OY)]
    s.append('<path d="M%.1f 224 V10 M%.1f 10 l-3.4 7 h6.8 Z" fill="#111" stroke="#111" '
             'stroke-width="1.3"/>' % (F42_OX, F42_OX))
    s.append(_mt322("x", "", 285, F42_OY - 9))
    s.append(_mt322("y", "", F42_OX + 13, 20))
    s.append(_mt322("O", "", F42_OX - 11, F42_OY + 14))
    for xv in (-2, -1, 1, 2, 3):
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,'
                 'serif" font-size="11" fill="#111">%d</text>'
                 % (F42_OX + F42_SX * xv, F42_OY + 15, xv))
    for yv in (1, 2, 3, 4, 5, 6, 8):
        s.append('<text x="%.1f" y="%.1f" text-anchor="end" font-family="Times New Roman,'
                 'serif" font-size="11" fill="#111">%d</text>'
                 % (F42_OX - 7, F42_OY - F42_SY * yv + 4, yv))
    return "".join(s)


def _axes44():
    s = ['<path d="M20 %.1f H293 M293 %.1f l-3.4 -7 v14 Z" fill="#111" stroke="#111" '
         'stroke-width="1.3"/>' % (F44_OY, F44_OY)]
    s.append('<path d="M%.1f 228 V12 M%.1f 12 l-3.4 7 h6.8 Z" fill="#111" stroke="#111" '
             'stroke-width="1.3"/>' % (F44_OX, F44_OX))
    s.append(_mt322("x", "", 284, F44_OY - 12))
    s.append(_mt322("y", "", F44_OX + 13, 22))
    s.append(_mt322("O", "", F44_OX - 12, F44_OY + 14))
    for xv in (1, 2, 3, 4, 5):
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,'
                 'serif" font-size="11" fill="#111">%d</text>'
                 % (F44_OX + F44_SX * xv, F44_OY + 15, xv))
    for yv in (-2, -1, 1, 2):
        s.append('<text x="%.1f" y="%.1f" text-anchor="end" font-family="Times New Roman,'
                 'serif" font-size="11" fill="#111">%d</text>'
                 % (F44_OX - 7, F44_OY - F44_SY * yv + 4, yv))
    return "".join(s)


def w4fa() -> str:
    """4.2 图 4.2-6：指数函数族。默认六条（a=2,3,4,½,⅓,¼），滑块扫 a 高亮当前一条。"""
    s = ['<div class="w4fa">',
         '<svg viewBox="0 0 300 230" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="底数不同的指数函数图象：a 大于 1 时上升、a 在 0 与 1 之间时'
         '下降，都过点 (0,1)">']
    s.append(_axes42())
    # 参考族（教材原图的六条）
    for a in F42_A:
        col = "#1a8fd0" if a > 1 else "#e5007d"
        s.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.5" opacity=".42"/>'
                 % (_exp_path(a, F42_OX, F42_OY, F42_SX, F42_SY, F42_X0, F42_X1, F42_YMAX), col))
    # 公共点 (0,1)：只画点，坐标写在读数里，图上再标会压在曲线上
    s.append('<circle cx="%.1f" cy="%.1f" r="2.8" fill="#111"/>'
             % (F42_OX, F42_OY - F42_SY))
    # 当前曲线（这族曲线把画布占满，图上不挂浮动公式标签，公式写进下方读数行）
    s.append('<path id="w4fa-cur" d="%s" fill="none" stroke="#c2185b" stroke-width="2.6"/>'
             % _exp_path(2.0, F42_OX, F42_OY, F42_SX, F42_SY, F42_X0, F42_X1, F42_YMAX))
    s.append('</svg>')
    v = 200                                   # 滑块直接以 a×100 为刻度：25 → 400
    s.append('<div class="w4fa-in" style="margin:.3em 0 0;font-size:.85em;color:#333;'
             'line-height:1.5"><span id="w4fa-out"><i>a</i> = 2.00：'
             '<b style="color:#c2185b">y = 2<sup>x</sup></b> 过点 (0，1)，'
             '<i>a</i>&gt;1 时上升</span>'
             '<input id="w4fa-rng" type="range" min="25" max="400" step="1" value="%d" '
             'aria-label="底数 a" '
             'style="display:block;width:100%%;margin:.25em 0 0;accent-color:#c2185b">'
             '<span style="font-size:.92em;color:#777">拖动滑块改变 <i>a</i>（0.25–4）</span>'
             '</div></div>' % round(v))
    return "".join(s)


W4FA_JS = r"""
(function () {
  var box = document.querySelector('.w4fa');
  if (!box) return;
  var OX = 110, OY = 210, SX = 38, SY = 24, X0 = -2.6, X1 = 3.9, YMAX = 8.4,
      cur = box.querySelector('#w4fa-cur'),
      rng = box.querySelector('#w4fa-rng'), out = box.querySelector('#w4fa-out');
  function path(a) {
    var d = [], started = false, i, x, y;
    for (i = 0; i <= 140; i++) {
      x = X0 + (X1 - X0) * i / 140;
      y = Math.pow(a, x);
      if (y > YMAX) { if (started) break; continue; }
      d.push((started ? 'L' : 'M') + (OX + SX * x).toFixed(1) + ' ' + (OY - SY * y).toFixed(1));
      started = true;
    }
    return d.join(' ');
  }
  function fnText(a) {
    var t = Math.abs(a - Math.round(a)) < 0.02 ? String(Math.round(a)) : a.toFixed(2);
    return 'y = ' + t + '<sup>x</sup>';
  }
  function draw(a) {
    cur.setAttribute('d', path(a));
    out.innerHTML = '<i>a</i> = ' + a.toFixed(2) + '：' +
      '<b style="color:#c2185b">' + fnText(a) + '</b>' +
      (Math.abs(a - 1) < 1e-9
        ? ' 是常数函数，不是指数函数'
        : ' 过点 (0，1)，' + (a > 1 ? '<i>a</i>&gt;1 时上升' : '<i>a</i>&lt;1 时下降'));
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value) / 100); });
  draw(parseFloat(rng.value) / 100);
})();
"""

W4FA_PRINT_CSS = "@media print{.w4fa input{display:none!important}}"


def w4fb() -> str:
    """4.4 图 4.4-4：对数函数族。默认五条，滑块扫 a 高亮当前一条（a≠1）。"""
    s = ['<div class="w4fb">',
         '<svg viewBox="0 0 300 240" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="底数不同的对数函数图象：a 大于 1 时上升、a 在 0 与 1 之间时'
         '下降，都过点 (1,0)">']
    s.append(_axes44())
    for a in F44_A:
        col = "#1a8fd0" if a > 1 else "#e5007d"
        s.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.5" opacity=".42"/>'
                 % (_log_path(a, F44_OX, F44_OY, F44_SX, F44_SY, F44_X0, F44_X1, F44_YMAX), col))
    s.append('<circle cx="%.1f" cy="%.1f" r="2.8" fill="#111"/>' % (F44_OX + F44_SX, F44_OY))
    s.append('<path id="w4fb-cur" d="%s" fill="none" stroke="#c2185b" stroke-width="2.6"/>'
             % _log_path(2.0, F44_OX, F44_OY, F44_SX, F44_SY, F44_X0, F44_X1, F44_YMAX))
    s.append('</svg>')
    v = 75                                   # 对数族用 2 的幂刻度：v=75 → a=2
    s.append('<div class="w4fb-in" style="margin:.3em 0 0;font-size:.85em;color:#333;'
             'line-height:1.5"><span id="w4fb-out"><i>a</i> = 2.00：'
             '<b style="color:#c2185b">y = log<sub>2</sub> <i>x</i></b> 过点 (1，0)，'
             '<i>a</i>&gt;1 时上升</span>'
             '<input id="w4fb-rng" type="range" min="0" max="100" step="1" value="%d" '
             'aria-label="底数 a" '
             'style="display:block;width:100%%;margin:.25em 0 0;accent-color:#c2185b">'
             '<span style="font-size:.92em;color:#777">拖动滑块改变 <i>a</i>'
             '（0.25–4，<i>a</i>≠1）</span></div></div>' % round(v))
    return "".join(s)


W4FB_JS = r"""
(function () {
  var box = document.querySelector('.w4fb');
  if (!box) return;
  var OX = 70, OY = 120, SX = 42, SY = 34, X0 = 0.05, X1 = 5.4, YMAX = 2.7,
      cur = box.querySelector('#w4fb-cur'),
      rng = box.querySelector('#w4fb-rng'), out = box.querySelector('#w4fb-out');
  function mapA(v) {
    return 0.25 * Math.pow(2, v / 25);        // v=0→0.25, 25→0.5, 50→1, 75→2, 100→4
  }
  function path(a) {
    var d = [], started = false, i, x, y, la = Math.log(a);
    if (Math.abs(la) < 1e-9) return '';
    for (i = 0; i <= 140; i++) {
      x = X0 * Math.pow(X1 / X0, i / 140);
      y = Math.log(x) / la;
      if (Math.abs(y) > YMAX) { if (started) break; continue; }
      d.push((started ? 'L' : 'M') + (OX + SX * x).toFixed(1) + ' ' + (OY - SY * y).toFixed(1));
      started = true;
    }
    return d.join(' ');
  }
  function draw(v) {
    var a = mapA(v), t;
    cur.setAttribute('d', path(a));
    if (Math.abs(a - 1) < 1e-9) {
      out.innerHTML = '<i>a</i> = 1 不是有效的对数底数（<i>y</i> = log<sub>1</sub><i>x</i> '
        + '无定义），滑动越过它看两侧';
      return;
    }
    t = Math.abs(a - Math.round(a)) < 0.02 ? String(Math.round(a)) : a.toFixed(2);
    out.innerHTML = '<i>a</i> = ' + a.toFixed(2) + '：'
      + '<b style="color:#c2185b">y = log<sub>' + t + '</sub> <i>x</i></b>'
      + ' 过点 (1，0)，' + (a > 1 ? '<i>a</i>&gt;1 时上升' : '<i>a</i>&lt;1 时下降');
  }
  rng.addEventListener('input', function () { draw(parseFloat(rng.value)); });
  draw(parseFloat(rng.value));
})();
"""

W4FB_PRINT_CSS = "@media print{.w4fb input{display:none!important}}"


# ---------------------------------------------------------------- 5.6 图 5.6-7 / 5.6-8
# 例 1「画出函数 y=2sin(3x−π/6) 的简图」配两张图：5.6-7 是变换结果（实线 2sin(3x−π/6)
# 与虚线 sin x 对照），5.6-8 是同一个函数用五点法标出的五个关键点。两图讲同一件事，
# 合成一个组件：默认态＝5.6-7（无五点、有整数刻度），打开「五点」＝5.6-8。

S56_OX, S56_OY = 60.0, 115.0
S56_SX, S56_SY = 73.0, 38.0
S56_X0, S56_X1 = -0.5, 6.6

S56_W = [(1, 3), (1, 2), (1, 1), (3, 2), (2, 1), (3, 1), (4, 1)]   # ω 的离散档位
S56_WN = (1, 1, 1, 3, 2, 3, 4)
S56_WD = (3, 2, 1, 2, 1, 1, 1)
S56_W_DEF = 5                                                      # → ω = 3


def _s56_axes():
    s = ['<path d="M20 %.1f H578 M578 %.1f l-4 -8 v16 Z" fill="#111" stroke="#111" '
         'stroke-width="1.4"/>' % (S56_OY, S56_OY)]
    s.append('<path d="M%.1f 216 V16 M%.1f 16 l-4 8 h8 Z" fill="#111" stroke="#111" '
             'stroke-width="1.4"/>' % (S56_OX, S56_OX))
    s.append('<g stroke="#fff" stroke-width="2.8" paint-order="stroke">')
    s.append(_mt322("x", "", 566, S56_OY - 13))
    s.append(_mt322("y", "", S56_OX + 15, 28))
    s.append(_mt322("O", "", S56_OX - 15, S56_OY + 20))
    s.append('<g id="w56-ticks">')
    for xv in range(1, 7):
        px = S56_OX + S56_SX * xv
        s.append('<text x="%.1f" y="%.1f" text-anchor="middle" font-family="Times New Roman,'
                 'serif" font-size="12" fill="#111">%d</text>' % (px, S56_OY + 18, xv))
    s.append('</g>')
    for yv in (-2, -1, 1, 2):
        s.append('<text x="%.1f" y="%.1f" text-anchor="end" font-family="Times New Roman,'
                 'serif" font-size="12" fill="#111">%d</text>'
                 % (S56_OX - 11, S56_OY - S56_SY * yv + 4, yv))
    s.append('</g>')
    return "".join(s)


def _s56_sin():
    import math as _m
    pts = []
    n = 260
    for i in range(n + 1):
        x = S56_X0 + (S56_X1 - S56_X0) * i / n
        pts.append("%s%.1f %.1f" % ("M" if i == 0 else "L",
                                    S56_OX + S56_SX * x, S56_OY - S56_SY * _m.sin(x)))
    return " ".join(pts)


def w56a() -> str:
    """5.6 例 1：y=Asin(ωx+φ) 参数实验台（A/ω/φ 三滑块 + 五点开关）。"""
    s = ['<div class="w56a">',
         '<svg viewBox="0 0 600 230" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="例 1 的函数 y 等于 2 倍 sin(3x 减六分之π) 与 y 等于 sin x 的'
         '图象对照，可改 A、ω、φ 并显示五点">']
    s.append(_s56_axes())
    s.append('<path d="%s" fill="none" stroke="#1aa3e0" stroke-width="1.5" '
             'stroke-dasharray="6 4"/>' % _s56_sin())
    s.append('<path id="w56-cur" d="" fill="none" stroke="#e5007d" stroke-width="2.4"/>')
    s.append('<g id="w56-five" style="display:none">')
    for i in range(5):
        s.append('<circle id="w56-p%d" cx="0" cy="0" r="3.4" fill="#e5007d"/>' % i)
    s.append('</g>')
    s.append('<g id="w56-fx" style="display:none">')
    for i in range(5):
        s.append('<text id="w56-t%d" x="0" y="0" text-anchor="middle" '
                 'font-family="Times New Roman,serif" font-size="11" fill="#111" '
                 'stroke="#fff" stroke-width="2.6" paint-order="stroke">.</text>' % i)
    s.append('</g>')
    s.append('</svg>')

    s.append('<div class="w56-in" style="margin:.35em 0 0;font-size:.85em;color:#333;'
             'line-height:1.6">')
    s.append('<span id="w56-fn" style="color:#e5007d;font-family:\'Times New Roman\',serif;'
             'font-size:1.15em"></span>')
    s.append('<br><span id="w56-out"></span>')
    s.append('<label style="display:block;margin:.3em 0 0">'
             '<input id="w56-five-on" type="checkbox"> 显示五点</label>')
    rows = [("A", "w56-ra", 40, 320, 5, 200),
            ("ω", "w56-rw", 0, len(S56_W) - 1, 1, S56_W_DEF),
            ("φ", "w56-rp", 0, 24, 1, 10)]
    for name, rid, lo, hi, step, val in rows:
        s.append('<label style="display:block;margin:.2em 0 0">'
                 '<span style="display:inline-block;width:1.6em"><i>%s</i></span>'
                 '<input id="%s" type="range" min="%d" max="%d" step="%d" value="%d" '
                 'style="width:calc(100%% - 2.2em);vertical-align:middle;accent-color:#e5007d">'
                 '</label>' % (name, rid, lo, hi, step, val))
    s.append('</div></div>')
    return "".join(s)


W56A_JS = r"""
(function () {
  var box = document.querySelector('.w56a');
  if (!box) return;
  var OX = 60, OY = 115, SX = 73, SY = 38, X0 = -0.5, X1 = 6.6,
      WN = [1, 1, 1, 3, 2, 3, 4], WD = [3, 2, 1, 2, 1, 1, 1],
      cur = box.querySelector('#w56-cur'),
      fn = box.querySelector('#w56-fn'), out = box.querySelector('#w56-out'),
      ra = box.querySelector('#w56-ra'), rw = box.querySelector('#w56-rw'),
      rp = box.querySelector('#w56-rp'), five = box.querySelector('#w56-five-on'),
      gDot = box.querySelector('#w56-five'), gFx = box.querySelector('#w56-fx'),
      ticks = box.querySelector('#w56-ticks');

  function gcd(a, b) { return b ? gcd(b, a % b) : a; }
  function fr(n, d) {                      // 分数（只用于 π 的倍数）
    if (n === 0) return '0';
    var s = n < 0 ? '−' : '';
    n = Math.abs(n);
    var g = gcd(n, d); n /= g; d /= g;
    if (d === 1) return s + (n === 1 ? 'π' : n + 'π');
    return s + (n === 1 ? 'π' : n + 'π') + '/' + d;
  }

  function draw() {
    var A = parseFloat(ra.value) / 100,
        wi = parseInt(rw.value, 10),
        wn = WN[wi], wd = WD[wi], w = wn / wd,
        pv = parseInt(rp.value, 10) - 12,
        phi = pv * Math.PI / 12;

    // 曲线
    var d = [], n = 420, i, x, y;
    for (i = 0; i <= n; i++) {
      x = X0 + (X1 - X0) * i / n;
      y = A * Math.sin(w * x + phi);
      d.push((i ? 'L' : 'M') + (OX + SX * x).toFixed(1) + ' ' + (OY - SY * y).toFixed(1));
    }
    cur.setAttribute('d', d.join(' '));

    // 五点：ωx+φ = kπ/2
    var xs = [], ys = [], k;
    for (k = 0; k < 5; k++) {
      xs.push((k * Math.PI / 2 - phi) / w);
      ys.push(A * Math.sin(k * Math.PI / 2));
    }
    for (k = 0; k < 5; k++) {
      var c = box.querySelector('#w56-p' + k);
      c.setAttribute('cx', (OX + SX * xs[k]).toFixed(1));
      c.setAttribute('cy', (OY - SY * ys[k]).toFixed(1));
      // x/π = (6k − pv)/(12·ω) → 分子 (6k−pv)·wd，分母 12·wn
      var t = box.querySelector('#w56-t' + k);
      t.setAttribute('x', (OX + SX * xs[k]).toFixed(1));
      t.setAttribute('y', (OY + 18).toFixed(1));
      t.textContent = fr((6 * k - pv) * wd, 12 * wn);
    }

    // 读数
    var wTxt = wd === 1 ? String(wn) : wn + '/' + wd;
    var tTxt = fr(2 * wd, wn);
    var aTxt = A.toFixed(1).replace(/\.0$/, '');
    fn.innerHTML = 'y = ' + (A === 1 ? '' : aTxt) +
      'sin(' + (w === 1 ? '' : wTxt) + 'x' +
      (phi === 0 ? '' : (phi > 0 ? ' + ' : ' − ') + fr(Math.abs(pv), 12)) + ')';
    out.innerHTML = '<i>A</i> = ' + A.toFixed(1) + '，<i>ω</i> = ' + wTxt +
      '，<i>φ</i> = ' + fr(pv, 12) + '，<i>T</i> = ' + tTxt +
      '，值域［−' + A.toFixed(1) + '，' + A.toFixed(1) + '］；虚线为 <i>y</i> = sin&#8201;<i>x</i>';

    var on = five.checked;
    gDot.style.display = on ? '' : 'none';
    gFx.style.display = on ? '' : 'none';
    ticks.style.display = on ? 'none' : '';
  }
  [ra, rw, rp].forEach(function (r) { r.addEventListener('input', draw); });
  five.addEventListener('change', draw);
  draw();
})();
"""

W56A_PRINT_CSS = "@media print{.w56a input{display:none!important}}"


# ------------------------------------------------------------------ 8.2.2 图 8.2-13
S8213 = [(1896, 11.80), (1912, 10.60), (1921, 10.40), (1930, 10.30),
         (1936, 10.20), (1956, 10.10), (1960, 10.00), (1968, 9.95)]
F82_OX, F82_XS = 66.0, 6.0225      # 横轴：1890 年落在 x=66，每 10 年 60.225 px
F82_OY, F82_YS = 300.0, 93.84      # 纵轴：9.5 s 落在 y=300，每 0.5 s 46.92 px
F82_K = -0.02033743                # 课本方程①的斜率
F82_B = 49.76913031                # 课本方程①的截距
F82_XC, F82_YC = 1934.875, 10.418745  # 拖动时的旋转中心＝课本①在 x̄ 处的值


def _f82_px(x):
    return F82_OX + (x - 1890) * F82_XS


def _f82_py(y):
    return F82_OY - (y - 9.5) * F82_YS


def w8213() -> str:
    """8.2.2 图 8.2-13：百米纪录散点 + 可拖的经验回归直线，勾选可看残差。"""
    s = ['<div class="w8213">',
         '<svg viewBox="0 0 640 376" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="男子 100 米世界纪录随年份的散点图与经验回归直线，'
         '可拖动斜率与上下位置，观察残差平方和的变化">']
    s.append('<defs><clipPath id="w8213-clip"><rect x="66" y="56" width="530" '
             'height="244"/></clipPath></defs>')
    s.append('<rect width="640" height="376" fill="#fff"/>')
    s.append('<rect x="66" y="56" width="530" height="244" fill="#d8eaf8"/>')
    s.append('<g stroke="#94a3ad" stroke-width="1">')
    for i in range(6):
        yy = _f82_py(9.5 + i * 0.5)
        s.append('<line x1="66" y1="%.1f" x2="596" y2="%.1f"/>' % (yy, yy))
    s.append('</g>')
    s.append('<g stroke="#1a1a1a" stroke-width="1.6" fill="none">'
             '<line x1="66" y1="300" x2="66" y2="44"/>'
             '<line x1="48" y1="300" x2="612" y2="300"/>'
             '<path d="M66 52 l-5 10 h10 z" fill="#1a1a1a" stroke="none"/>'
             '<path d="M604 300 l10 -5 v10 z" fill="#1a1a1a" stroke="none"/></g>')
    s.append('<g font-family="SimSun,\u5b8b\u4f53,serif" font-size="19" fill="#1a1a1a">')
    for i in range(6):
        yv = 9.5 + i * 0.5
        s.append('<text x="56" y="%.1f" text-anchor="end">%.1f</text>'
                 % (_f82_py(yv) + 6.5, yv))
    for xv in range(1890, 1980, 10):
        s.append('<text x="%.1f" y="326" text-anchor="middle">%d</text>'
                 % (_f82_px(xv), xv))
    s.append('<text x="66" y="36" font-size="21">\u7eaa\u5f55/s</text>')
    s.append('<text x="596.0" y="354.0" text-anchor="end" font-size="20" '
             'stroke="#fff" stroke-width="3.5" paint-order="stroke">\u5e74\u4efd</text>')
    s.append('</g>')
    # 残差竖线（默认隐藏）
    s.append('<g id="w8213-res" stroke="#5b6670" stroke-width="1.2" '
             'stroke-dasharray="3 2.5" style="display:none" clip-path="url(#w8213-clip)">')
    for i in range(len(S8213)):
        s.append('<line id="w8213-r%d" x1="0" y1="0" x2="0" y2="0"/>' % i)
    s.append('</g>')
    # 散点
    s.append('<g fill="#1a1a1a">')
    for xv, yv in S8213:
        s.append('<circle cx="%.1f" cy="%.1f" r="3.6"/>'
                 % (_f82_px(xv), _f82_py(yv)))
    s.append('</g>')
    # 回归直线
    s.append('<line id="w8213-line" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
             'stroke="#e5007d" stroke-width="2.0" clip-path="url(#w8213-clip)"/>'
             % (_f82_px(1890), _f82_py(F82_K * 1890 + F82_B),
                _f82_px(1978), _f82_py(F82_K * 1978 + F82_B)))
    s.append('</svg>')

    s.append('<div class="w8213-in" style="margin:.35em 0 0;font-size:.85em;color:#333;'
             'line-height:1.65">')
    s.append('<span id="w8213-out"></span>')
    s.append('<label style="display:block;margin:.3em 0 0">'
             '<input id="w8213-reson" type="checkbox"> \u663e\u793a\u6b8b\u5dee</label>')
    s.append('<label style="display:block;margin:.2em 0 0">'
             '<span style="display:inline-block;width:3.4em">\u659c\u7387</span>'
             '<input id="w8213-rk" type="range" min="-30" max="30" step="1" value="0" '
             'style="width:calc(100% - 4em);vertical-align:middle;accent-color:#e5007d">'
             '</label>')
    s.append('<label style="display:block;margin:.2em 0 0">'
             '<span style="display:inline-block;width:3.4em">\u4e0a\u4e0b\u79fb</span>'
             '<input id="w8213-rb" type="range" min="-60" max="60" step="1" value="0" '
             'style="width:calc(100% - 4em);vertical-align:middle;accent-color:#e5007d">'
             '</label>')
    s.append('<button id="w8213-rs" type="button" style="margin:.35em 0 0;padding:.12em .8em;'
             'font:inherit;color:#c2185b;background:#fff;border:1px solid #e5a8bf;'
             'border-radius:4px;cursor:pointer">\u56de\u5230\u8bfe\u672c\u2460</button>')
    s.append('</div></div>')
    return "".join(s)


W8213_JS = r"""
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  var P = [[1896, 11.80], [1912, 10.60], [1921, 10.40], [1930, 10.30],
           [1936, 10.20], [1956, 10.10], [1960, 10.00], [1968, 9.95]];
  var K = -0.02033743, B = 49.76913031, XC = 1934.875, YC = 10.418745;
  var OX = 66, XS = 6.0225, OY = 300, YS = 93.84;
  function X(x) { return OX + (x - 1890) * XS; }
  function Y(y) { return OY - (y - 9.5) * YS; }

  Array.prototype.forEach.call(document.querySelectorAll('.w8213'), function (box) {
    var line = box.querySelector('#w8213-line'),
        rk = box.querySelector('#w8213-rk'), rb = box.querySelector('#w8213-rb'),
        out = box.querySelector('#w8213-out'), res = box.querySelector('#w8213-res'),
        ron = box.querySelector('#w8213-reson'), bt = box.querySelector('#w8213-rs');

    function draw() {
      var k = K + parseFloat(rk.value) * 0.0001,
          dy = parseFloat(rb.value) * 0.005,
          i, p, yh, ss = 0, ln;
      // 线绕 (XC, YC) 转，默认 k=K、dy=0 时正好是课本①
      function f(x) { return YC + dy + k * (x - XC); }
      line.setAttribute('x1', X(1890).toFixed(1));
      line.setAttribute('y1', Y(f(1890)).toFixed(1));
      line.setAttribute('x2', X(1978).toFixed(1));
      line.setAttribute('y2', Y(f(1978)).toFixed(1));
      for (i = 0; i < P.length; i++) {
        p = P[i];
        yh = f(p[0]);
        ss += (p[1] - yh) * (p[1] - yh);
        ln = box.querySelector('#w8213-r' + i);
        ln.setAttribute('x1', X(p[0]).toFixed(1));
        ln.setAttribute('y1', Y(p[1]).toFixed(1));
        ln.setAttribute('x2', X(p[0]).toFixed(1));
        ln.setAttribute('y2', Y(yh).toFixed(1));
      }
      out.innerHTML = '直线 <i>ŷ</i> = ' + k.toFixed(5) + '<i>t</i> ' +
        (YC + dy - k * XC >= 0 ? '+ ' : '\u2212 ') +
        Math.abs(YC + dy - k * XC).toFixed(4) +
        '，<b style="color:#c2185b">\u03a3(<i>y</i> \u2212 <i>\u0177</i>)\u00b2 = ' +
        ss.toFixed(3) + '</b>';
      res.style.display = ron.checked ? '' : 'none';
    }
    [rk, rb].forEach(function (r) { r.addEventListener('input', draw); });
    ron.addEventListener('change', draw);
    bt.addEventListener('click', function () { rk.value = 0; rb.value = 0; draw(); });
    draw();
  });
})();
"""

W8213_PRINT_CSS = ("@media print{.w8213 input,.w8213 button{display:none!important}"
                   ".w8213 #w8213-res{display:none!important}}")


# ------------------------------------------------------------- 8.6.2 图 8.6-8 旗杆影子
# 斜二测投影：屏幕 x = OX + (X + 0.45Y)·S，屏幕 y = OY − (Z + 0.32Y)·S
F86_OX, F86_OY, F86_S = 203.0, 190.0, 62.0
F86_KX, F86_KY = 0.45, 0.32        # 地面 Y 方向在屏幕上的倾斜系数
F86_H, F86_L = 2.2, 1.6            # 旗杆高、影长（米）
F86_GX = (-1.8, 2.2)               # 地面 X 范围
F86_GY = (-1.8, 1.8)               # 地面 Y 范围


def _f86_p(x, y, z):
    return (F86_OX + (x + F86_KX * y) * F86_S,
            F86_OY - (z + F86_KY * y) * F86_S)


def w86a() -> str:
    """8.6.2 图 8.6-8：旗杆与影子，拖太阳方位让影子在地面上转，直角标记跟着转。"""
    s = ['<div class="w86a">',
         '<svg viewBox="0 0 430 260" style="width:100%;height:auto;display:block" '
         'role="img" aria-label="直立于地面的旗杆 AB 与它在地面上的影子 BC，'
         '可改变太阳方位让影子在原地面内转动，B 处的空间直角标记始终存在">']
    # 地面平行四边形
    gx0, gx1 = F86_GX
    gy0, gy1 = F86_GY
    quad = [_f86_p(gx0, gy0, 0), _f86_p(gx1, gy0, 0),
            _f86_p(gx1, gy1, 0), _f86_p(gx0, gy1, 0)]
    s.append('<defs><clipPath id="w86-clip"><polygon points="%s"/></clipPath></defs>'
             % " ".join("%.1f,%.1f" % p for p in quad))
    s.append('<polygon points="%s" fill="#eef5fa" stroke="#3a4750" stroke-width="1.4"/>'
             % " ".join("%.1f,%.1f" % p for p in quad))
    # 地面淡影（不同时刻，裁在地面内）
    s.append('<g stroke="#b8c4cc" stroke-width="1.2" clip-path="url(#w86-clip)">')
    import math as _m
    for i in range(8):
        th = i * 45.0
        c = _f86_p(F86_L * _m.cos(_m.radians(th)),
                   F86_L * _m.sin(_m.radians(th)), 0)
        s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                 % (F86_OX, F86_OY, c[0], c[1]))
    s.append('</g>')
    # 当前影子
    s.append('<line id="w86-cb" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
             'stroke="#1a6f6a" stroke-width="2.1"/>' % (F86_OX, F86_OY, F86_OX + 100, F86_OY))
    # 旗杆
    ax, ay = _f86_p(0, 0, F86_H)
    s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e5007d" '
             'stroke-width="2.4"/>' % (F86_OX, F86_OY, ax, ay))
    # B 处的空间直角标记（由 AB 与 BC 张成）
    s.append('<polyline id="w86-rt" points="" fill="none" stroke="#c2185b" stroke-width="1.4"/>')
    # 端点与标签
    s.append('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#e5007d"/>' % (F86_OX, F86_OY))
    s.append('<g font-family="Times New Roman,serif" font-size="17" font-style="italic" '
             'fill="#111" stroke="#fff" stroke-width="2.6" paint-order="stroke">')
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle">A</text>' % (ax, ay - 8))
    s.append('<text x="%.1f" y="%.1f" text-anchor="middle">B</text>'
             % (F86_OX + 2, F86_OY + 20))
    s.append('<text id="w86-cl" x="0" y="0" text-anchor="middle">C</text>')
    s.append('</g>')
    s.append('</svg>')

    s.append('<div class="w86a-in" style="margin:.35em 0 0;font-size:.85em;color:#333;'
             'line-height:1.65">')
    s.append('<div id="w86-out" style="text-align:center"></div>')
    s.append('<label style="display:flex;align-items:center;gap:.5em;margin:.2em 0 0">'
             '<span style="flex:0 0 auto">\u592a\u9633\u65b9\u4f4d</span>'
             '<input id="w86-r" type="range" min="0" max="360" step="5" value="20" '
             'style="flex:1;min-width:0;vertical-align:middle;accent-color:#1a6f6a">'
             '</label>')
    s.append('<p style="margin:.3em 0 0;color:#5b6670;font-size:.94em;line-height:1.6">'
             '\u659c\u89c6\u56fe\u91cc\u8fd9\u4e24\u6761\u7ebf\u770b\u4e0a\u53bb\u4e0d\u4e00'
             '\u5b9a\u6210\u76f4\u89d2 \u2014\u2014 \u8fd9\u8bf4\u660e\u201c\u5782\u76f4\u201d'
             '\u662f\u7a7a\u95f4\u4e2d\u7684\u5173\u7cfb\uff1bB \u5904\u7684\u5c0f\u6846\u662f'
             '\u7531 AB \u4e0e BC \u5f20\u6210\u7684\u76f4\u89d2\u6807\u8bb0\u3002</p>')
    s.append('</div></div>')
    return "".join(s)


W86A_JS = r"""
(function () {
  var OX = 203, OY = 190, S = 62, KX = 0.45, KY = 0.32, H = 2.2, L = 1.6, RT = 0.36;
  Array.prototype.forEach.call(document.querySelectorAll('.w86a'), function (box) {
    var cb = box.querySelector('#w86-cb'), rt = box.querySelector('#w86-rt'),
        cl = box.querySelector('#w86-cl'), out = box.querySelector('#w86-out'),
        rg = box.querySelector('#w86-r');
    function P(x, y, z) { return [OX + (x + KX * y) * S, OY - (z + KY * y) * S]; }
    function draw() {
      var th = parseFloat(rg.value) * Math.PI / 180,
          ux = Math.cos(th), uy = Math.sin(th),
          c = P(L * ux, L * uy, 0),
          // 直角标记：B → 沿 AB 上行 RT → 再沿 BC 平移 RT → 回到 B 沿 BC 的 RT 处
          p1 = P(0, 0, RT),
          p2 = P(RT * ux, RT * uy, RT),
          p3 = P(RT * ux, RT * uy, 0);
      cb.setAttribute('x2', c[0].toFixed(1));
      cb.setAttribute('y2', c[1].toFixed(1));
      rt.setAttribute('points', [[OX, OY], p1, p2, p3].map(function (q) {
        return q[0].toFixed(1) + ',' + q[1].toFixed(1);
      }).join(' '));
      cl.setAttribute('x', (c[0] + 12 * ux).toFixed(1));
      cl.setAttribute('y', (c[1] + 14 * uy + 4).toFixed(1));
      out.innerHTML = '<i>\u03b8</i> = ' + rg.value +
        '\u00b0\uff1a\u5f71\u5b50\u5728\u5730\u9762\u5185\u7ed5 B \u8f6c\uff0c' +
        'AB \u4e0e BC \u59cb\u7ec8\u5782\u76f4\uff08\u7a7a\u95f4\u4e2d 90\u00b0\uff09';
    }
    rg.addEventListener('input', draw);
    draw();
  });
})();
"""

W86A_PRINT_CSS = "@media print{.w86a input{display:none!important}}"





