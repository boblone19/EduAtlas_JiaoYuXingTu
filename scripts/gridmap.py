# -*- coding: utf-8 -*-
"""四科共用的点阵图（D-235）：纵轴 = 册，横轴 = 主题，一个点 = 最细的一条目标。

数学那张（`mathematics.html`）原来自带一套 SVG + tooltip，写死在模板里。
物理 / 化学 / 历史当初图省事做成了 HTML 表格——格子里只有一个条数，
读者点不到那一条是什么。这里把那套 SVG 抽出来，四科共用：
同样的元件、同样的悬停、同样的读法，只是层数和列数各自不同。

用法：
    from gridmap import build, block, CSS
    payload = build(layer_labels, theme_names, cells, ...)
    html = ... + block(payload, aria="...", legend_html="...")

cells[(层号, 列号)] = [点, ...]，点在 Python 端就要带上 tip 字段：
    {"r": 半径, "c": 颜色, "tip": {"head": 册·单元, "title": 原文, "body": 补充, "foot": 出处}}
"""
import json

CSS = """
  .chart{position:relative;margin:0 0 8px;padding:8px 0 0;overflow-x:auto;overflow-y:hidden}
  .chart svg{display:block;width:auto;height:auto;max-width:none}
  .chart .tip{position:absolute;z-index:5;max-width:320px;padding:10px 13px;border-radius:10px;
              background:#fffdf8;border:1px solid #d9d2c4;box-shadow:0 8px 22px rgba(60,50,30,.16);
              font-size:12.5px;line-height:1.55;color:#33302b;pointer-events:none;opacity:0;
              transition:opacity .12s}
  .chart .tip.on{opacity:1}
  .chart .tip .t{display:block;margin-bottom:4px;font-size:11px;letter-spacing:.06em;color:#8a8275}
  .chart .tip .q{display:block;margin-top:6px;color:#4a4640}
  .chart .tip .m{display:block;margin-top:6px;font-size:11px;color:#8a8275}
  .legend{display:flex;flex-wrap:wrap;gap:16px;margin:12px 0 30px;font-size:12.5px;color:#57534c}
  .legend i{display:inline-block;width:9px;height:9px;margin-right:6px;border-radius:50%;vertical-align:1px}
  .scrollhint{display:none;margin:4px 0 12px;font-size:12px;color:#8a8275}
  .chains{display:grid;gap:1px;background:#e2dbcd;border:1px solid #e2dbcd;border-radius:10px;overflow:hidden}
  .chain{display:grid;grid-template-columns:132px 58px 1fr;gap:14px;align-items:center;
         padding:9px 14px;background:#fffdf8;font-size:13px}
  .chain .nm{font-weight:600}
  .chain .ct{color:#8a8275;font-size:12px}
  .dots{display:grid;gap:3px;justify-content:start}
  .dots span{height:9px;border-radius:2px;background:#ece6d9}
  .dots span.on{background:var(--brand,#1e63b0)}
  .dots span.hi{background:#e08b3c}
  @media (max-width:820px){.scrollhint{display:block}}
"""

JS = """
<script>
const DATA = __DATA__;
(function(){
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.getElementById("map");
  const chart = document.getElementById("chart");
  const tip = document.getElementById("tip");
  if (!svg || !chart || !tip) return;

  function el(tag, attrs){
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  const gGrid = el("g", {}), gLabels = el("g", {}), gDots = el("g", {});
  svg.append(gGrid, gLabels, gDots);

  DATA.themes.forEach(function(T){
    if (T.band){
      gGrid.appendChild(el("rect", {
        x: T.x, y: DATA.padTop - 24, width: T.w,
        height: DATA.H - DATA.padBottom - DATA.padTop + 32, fill: "#f8f3e7"
      }));
    }
  });

  if (DATA.stageY){
    gGrid.appendChild(el("line", {
      x1: DATA.padLeft - 10, y1: DATA.stageY, x2: DATA.W - DATA.padRight, y2: DATA.stageY,
      stroke: "#c9bda6", "stroke-width": 1, "stroke-dasharray": "6 6"
    }));
  }

  DATA.layers.forEach(function(L){
    gGrid.appendChild(el("line", {
      x1: DATA.padLeft - 6, y1: L.y, x2: DATA.W - DATA.padRight, y2: L.y,
      stroke: "#e6dfd1", "stroke-width": 1, "stroke-dasharray": "2 5"
    }));
    const t = el("text", {
      x: DATA.padLeft - 16, y: L.y + (DATA.layerFont || 15) * .36, "text-anchor": "end",
      "font-size": DATA.layerFont || 15, fill: "#6f6858"
    });
    t.textContent = L.label;
    gLabels.appendChild(t);
  });

  DATA.themes.forEach(function(T){
    if (T.sep){
      gGrid.appendChild(el("line", {
        x1: T.x, y1: DATA.padTop - 12, x2: T.x, y2: DATA.H - DATA.padBottom + 6,
        stroke: "#eee7d9", "stroke-width": 1
      }));
    }
    const ly = DATA.H - DATA.padBottom + 40;
    const t = el("text", {
      x: T.cx, y: ly, "text-anchor": "middle", "font-size": 12.5, fill: "#6f6858",
      transform: "rotate(-40 " + T.cx + " " + ly + ")"
    });
    t.textContent = T.name;
    gLabels.appendChild(t);
  });

  DATA.points.forEach(function(p){
    const c = el("circle", {
      cx: p.x, cy: p.y, r: p.r, fill: p.c || "#1e63b0",
      stroke: "#fffdf8", "stroke-width": 1.6, style: "cursor:pointer"
    });
    c.addEventListener("mouseenter", function(ev){ showTip(p, ev); });
    c.addEventListener("mousemove", function(ev){ moveTip(ev); });
    c.addEventListener("mouseleave", hideTip);
    c.addEventListener("click", function(ev){ showTip(p, ev); });
    gDots.appendChild(c);
  });

  function showTip(p, ev){
    const T = p.tip || {};
    tip.innerHTML = '<span class="t">' + (T.head || "") + '</span>'
      + '<b>' + (T.title || "") + '</b>'
      + (T.body ? '<span class="q">' + T.body + '</span>' : '')
      + (T.foot ? '<span class="m">' + T.foot + '</span>' : '');
    tip.classList.add("on");
    moveTip(ev);
  }
  function moveTip(ev){
    const box = chart.getBoundingClientRect();
    let x = ev.clientX - box.left + 14;
    let y = ev.clientY - box.top + 14;
    if (x + 330 > box.width) x = ev.clientX - box.left - 330;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  function hideTip(){ tip.classList.remove("on"); }

  const ch = document.getElementById("chains");
  if (ch && DATA.themes){
    const NL = DATA.layers.length;
    DATA.themes.forEach(function(T){
      const row = document.createElement("div");
      row.className = "chain";
      const dots = [];
      for (let i = 0; i < NL; i++){
        let cls = "off";
        if (T.counts[i] > 0) cls = (T.counts[i] === T.maxCount) ? "hi" : "on";
        dots.push('<span class="' + cls + '"></span>');
      }
      row.innerHTML = '<span class="nm">' + T.name + '</span>'
        + '<span class="ct">' + T.n + ' 条</span>'
        + '<span class="dots" style="grid-template-columns:repeat(' + NL + ',18px)">'
        + dots.join("") + '</span>';
      ch.appendChild(row);
    });
  }
})();
</script>
"""

TPL = ('<div class="chart" id="chart">'
       '<svg id="map" width="__W__" height="__H__" viewBox="0 0 __W__ __H__" role="img" '
       'aria-label="__ARIA__"></svg>'
       '<div class="tip" id="tip"></div></div>')


def build(layer_labels, theme_names, cells, *,
          col=20, row_off=10, band_pad=11, layer_gap=70, layer_font=15,
          pad_top=54, pad_bottom=152, pad_left=104, pad_right=26,
          stage_at=None, rotate_labels=True, width_min=0):
    """把点阵排进画布，返回 payload。

    layer_labels : 纵轴标签（册），从下往上
    theme_names  : 横轴标签（主题），从左往右
    cells        : {(层号, 列号): [点, ...]}；点需带 r / c / tip
    stage_at     : 学段分界画在第几层与第几层之间（None 不画）
    """
    n_layer = len(layer_labels)
    h = pad_top + (n_layer - 1) * layer_gap + pad_bottom

    counts = {}
    for (li, ti), pts in cells.items():
        counts[(ti, li)] = len(pts)
    max_n = [max([counts.get((ti, li), 0) for li in range(n_layer)] or [0])
             for ti in range(len(theme_names))]

    themes = []
    points = []
    x = pad_left
    for ti, name in enumerate(theme_names):
        cols = max(1, (max_n[ti] + 1) // 2)
        w = cols * col + band_pad * 2
        cnt = [counts.get((ti, li), 0) for li in range(n_layer)]
        themes.append({"name": name, "x": x, "cx": x + w / 2.0, "w": w,
                       "n": sum(cnt), "counts": cnt, "maxCount": max_n[ti],
                       "sep": ti > 0, "band": ti % 2 == 0})
        for li in range(n_layer):
            pts = cells.get((li, ti), [])
            for k, p in enumerate(pts):
                q = dict(p)
                q["x"] = round(x + band_pad + (k // 2 + 0.5) * col, 1)
                q["y"] = round(h - pad_bottom - li * layer_gap + (row_off if k % 2 else -row_off), 1)
                q["t"] = ti
                q["li"] = li
                points.append(q)
        x += w

    w_total = max(x + pad_right, width_min)
    payload = {
        "W": round(w_total), "H": h,
        "padTop": pad_top, "padBottom": pad_bottom,
        "padLeft": pad_left, "padRight": pad_right,
        "layerFont": layer_font,
        "layers": [{"label": lab, "y": h - pad_bottom - li * layer_gap}
                   for li, lab in enumerate(layer_labels)],
        "themes": themes,
        "points": points,
        "stageY": (h - pad_bottom - (stage_at - 0.5) * layer_gap) if stage_at else None,
        "stageLabel": "",
        "rotateLabels": bool(rotate_labels),
    }
    return payload


def block(payload, aria, hint="", legend_html="", with_rows=True):
    """返回 HTML 片段：图 + （提示）+（图例）+（主题清单）+ 脚本。"""
    out = [TPL.replace("__W__", str(payload["W"]))
                 .replace("__H__", str(payload["H"]))
                 .replace("__ARIA__", aria)]
    if hint:
        out.append('<p class="scrollhint">%s</p>' % hint)
    if legend_html:
        out.append('<div class="legend">%s</div>' % legend_html)
    if with_rows:
        out.append('<div class="chains" id="chains"></div>')
    out.append(JS.replace("__DATA__", json.dumps(payload, ensure_ascii=False)))
    return "\n".join(out)
