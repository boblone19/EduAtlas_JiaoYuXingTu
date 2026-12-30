# -*- coding: utf-8 -*-
"""把 data/derived/math/<book>/pages_text.json 的透明文本层幂等注入已落盘节页。

为什么是后处理而不是直接 section_page 重建：小学数学节页在渲染后还经 iv_drawer_batch 注入了
互动课件抽屉紧凑条等后处理，直接重建会冲掉这些改动。本脚本只在现有 HTML 的教材 <figure> 上补
<span class="tl"> 与 TL_CSS，片段由 section_page.text_layer() 生成（与语文页完全同款），
不改动其它 DOM、不碰互动抽屉。

默认 dry-run，加 --apply 才写盘；重复运行幂等（已含 has-tl 的 figure 跳过，CSS 按 id 去重）。

用法：
  python scripts/math_tl_inject.py --book math-g1a --only 2.1
  python scripts/math_tl_inject.py --book math-g1a --only 2.1 --apply
"""
import argparse
import json
import re
import sys
from html import escape as html_esc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import section_page as sp  # noqa: E402

FIG_RE = re.compile(r"<figure\b[^>]*>.*?</figure>", re.S | re.I)
ALT_RE = re.compile(r'<img\b[^>]*?\balt="([^"]*)"', re.I)
SRC_RE = re.compile(r'<img\b[^>]*?\bsrc="([^"]*)"', re.I)
HEAD_RE = re.compile(r"</head>", re.I)
BODY_RE = re.compile(r"</body>", re.I)
CSS_ID = 'id="math-tl-css"'
JS_ID = 'id="math-tl-copy"'

# 每个字是独立的绝对定位 <i>，原生 selection.toString() 会在字间插换行（复制成竖排）。
# 在 copy 事件里按文档序把选中的 .tl i 文本拼成连续字符串；若选区混进了图外真实文本则不接管。
COPY_JS = r"""
(function () {
  function tlEl(node) {
    var el = node && (node.nodeType === 1 ? node : node.parentElement);
    return el && el.closest ? el.closest('.tl') : null;
  }
  function hasOutsideText(range) {
    var root = range.commonAncestorContainer;
    var scope = root.nodeType === 1 ? root : root.parentElement;
    if (!scope || !scope.ownerDocument) return false;
    var walker = scope.ownerDocument.createTreeWalker(scope, NodeFilter.SHOW_TEXT, null);
    var n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !n.nodeValue.trim()) continue;
      if (!range.intersectsNode(n)) continue;
      var p = n.parentElement;
      if (!p || !p.closest('.tl')) return true;
    }
    return false;
  }
  document.addEventListener('copy', function (e) {
    var sel = window.getSelection();
    if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return;
    var range = sel.getRangeAt(0);
    if (!tlEl(range.startContainer) && !tlEl(range.endContainer)) return;
    if (hasOutsideText(range)) return; // 混合选择（图上字 + 图注/卡片）：交回浏览器原生复制
    var out = [];
    var all = document.querySelectorAll('.tl i');
    for (var k = 0; k < all.length; k++) {
      var i = all[k];
      if (range.intersectsNode(i)) {
        var t = i.textContent || '';
        if (t) out.push(t);
      }
    }
    if (!out.length) return;
    e.preventDefault();
    e.clipboardData.setData('text/plain', out.join(''));
  }, true);
})();
"""

# 数学区域裁图（g3）的 img 常按内联百分比 / 固有像素缩小且在 figure 内 inline 居中，
# 并不占满全宽 figure。共用 TL_CSS 为消除 descender 空隙把 img 强制成 block，会把居中的
# 小图推到左边，且 .tl{inset:0} 按全宽 figure 定位会横向拉伸。这里：
# 1) 恢复注入前的 inline 布局（同特异性、后定义胜出），版面零位移；
# 2) 几何由 GEOM_JS 在运行时把 .tl 盒对齐到 img 的实际渲染矩形（见下）。
MATH_TL_CSS = """
/* 数学文本层：恢复教材图注入前的 inline 布局，让 figure 的 text-align:center 继续居中 */
figure.has-tl img{display:inline}
"""

# 运行时几何同步：把每个 .tl 精确贴到其 img 的渲染盒（相对 figure padding box）。
# 对整页占满图结果与 inset:0 相同；对 g3 缩小/居中/figrow/浮动区域图都自适应，
# 响应式缩放、lazy 加载、字体加载后经 ResizeObserver/load/resize 重算。
GEOM_JS = r"""
(function () {
  function align(fig) {
    var img = fig.querySelector('img'), tl = fig.querySelector('.tl');
    if (!img || !tl) return;
    var fr = fig.getBoundingClientRect(), ir = img.getBoundingClientRect();
    if (ir.width < 2 || ir.height < 2) return;
    var cs = window.getComputedStyle(fig);
    var bx = fr.left + parseFloat(cs.borderLeftWidth || '0');
    var by = fr.top + parseFloat(cs.borderTopWidth || '0');
    tl.style.left = (ir.left - bx) + 'px';
    tl.style.top = (ir.top - by) + 'px';
    tl.style.width = ir.width + 'px';
    tl.style.height = ir.height + 'px';
    tl.style.right = 'auto';
    tl.style.bottom = 'auto';
  }
  var scheduled = false;
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(function () {
      scheduled = false;
      document.querySelectorAll('figure.has-tl').forEach(align);
    });
  }
  function setup() {
    var figs = document.querySelectorAll('figure.has-tl');
    figs.forEach(function (fig) {
      align(fig);
      var img = fig.querySelector('img');
      if (img) {
        img.addEventListener('load', schedule);
        if (window.ResizeObserver) {
          var ro = new ResizeObserver(schedule);
          ro.observe(fig);
          ro.observe(img);
        }
      }
    });
    window.addEventListener('resize', schedule);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
  }
  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', setup);
  else setup();
})();
"""


def render_tl(pg: dict) -> str:
    """与 section_page.text_layer 同构，但直接吃一个 page rec。

    用于按 <img src> 文件名命中的 figs（g4a 的 alt 页码与实际页错位、g3 区域图无页码 alt），
    这样不必信任 alt 里的「第 N 页」。
    """
    out = []
    for ln in pg.get("lines", []):
        for r in ln.get("runs", []):
            if r.get("k") == "folio" or not r["t"].strip():
                continue
            txt, bad = r["t"], ""
            if r.get("k") == "pinyin" and r.get("p"):
                txt = r["p"]
                if r.get("ps") == "bad":
                    bad = ' data-bad="1"'
            fs = round(r.get("sw", r["s"] * 0.735) * 100, 2)
            out.append(
                f'<i data-k="{r["k"]}"{bad} data-w="{r["w"] * 100:.2f}" '
                f'style="left:{r["x"] * 100:.2f}%;top:{r["y"] * 100:.2f}%;'
                f'width:{r["w"] * 100:.2f}%;height:{r["h"] * 100:.2f}%;'
                f'font-size:{fs}cqw"><b>{html_esc(txt)}</b></i>'
            )
    if not out:
        return ""
    return '<span class="tl" aria-hidden="true">' + "".join(out) + "</span>"


def inject_file(path: Path, pages: dict, figs: dict, apply: bool) -> tuple[int, int, int, bool]:
    html = path.read_text(encoding="utf-8")
    sp._TL["pages"] = pages  # 回退路径 text_layer() 读这个全局
    n_fig = n_hit = n_skip = 0

    def repl(m: re.Match) -> str:
        nonlocal n_fig, n_hit, n_skip
        fig = m.group(0)
        n_fig += 1
        open_tag = fig[: fig.index(">") + 1]
        if "has-tl" in open_tag:
            n_skip += 1
            return fig
        # 优先按图片文件名命中 figs（坐标来自实际裁图页，不受 alt 页码错误影响）；
        # 命中不到再回退 alt「第 N 页」→ pages（前 4 册与页码正确的册走这条）。
        sm = SRC_RE.search(fig)
        stem = Path(sm.group(1)).stem if sm else ""
        tl = render_tl(figs[stem]) if stem and stem in figs else ""
        if not tl:
            am = ALT_RE.search(fig)
            if am:
                tl = sp.text_layer(am.group(1))
        if not tl:
            n_skip += 1
            return fig
        if re.search(r'class="[^"]*"', open_tag):
            new_open = re.sub(
                r'class="([^"]*)"',
                lambda mm: 'class="has-tl ' + mm.group(1) + '"',
                open_tag, count=1,
            )
        else:
            new_open = open_tag[:-1] + ' class="has-tl">'
        inner = fig[len(open_tag): -len("</figure>")]
        n_hit += 1
        return new_open + inner + tl + "</figure>"

    html2 = FIG_RE.sub(repl, html)
    has_tl = n_hit > 0 or "has-tl" in html
    if has_tl:
        if CSS_ID not in html2:
            style = ('<style id="math-tl-css">\n' + sp.TL_CSS + "\n"
                     + MATH_TL_CSS + "\n</style>\n")
            html2 = HEAD_RE.sub(style + "</head>", html2, count=1)
        if JS_ID not in html2:
            script = ('<script id="math-tl-copy">\n' + COPY_JS + "\n"
                      + GEOM_JS + "\n</script>\n")
            html2 = BODY_RE.sub(script + "</body>", html2, count=1)

    changed = html2 != html
    if apply and changed:
        path.write_bytes(html2.encode("utf-8"))
    return n_fig, n_hit, n_skip, changed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="math-g1a")
    ap.add_argument("--only", default=None, help="节号，如 2.1；默认处理本册全部节页")
    ap.add_argument("--apply", action="store_true", help="真正写盘（默认只 dry-run）")
    args = ap.parse_args()

    book = json.loads((ROOT / "data/sections" / f"{args.book}.json").read_text(encoding="utf-8"))
    out_dir = ROOT / book.get("out_dir", f"output/web/prim/math/{args.book}")
    tl_p = ROOT / "data/derived/math" / args.book / "pages_text.json"
    tl_data = json.loads(tl_p.read_text(encoding="utf-8"))
    pages = tl_data.get("pages", {})
    figs = tl_data.get("figs", {})

    if args.only:
        files = [out_dir / f"{args.book}-{args.only.replace('.', '-')}.html"]
    else:
        files = sorted(out_dir.glob(f"{args.book}-*.html"))

    for f in files:
        if not f.exists():
            print("缺失文件：", f)
            continue
        nf, nh, ns, changed = inject_file(f, pages, figs, args.apply)
        mode = "APPLY" if args.apply and changed else ("would-change" if changed else "unchanged")
        print(f"  {f.name}: figure={nf} 注入={nh} 跳过={ns} [{mode}]")


if __name__ == "__main__":
    main()
