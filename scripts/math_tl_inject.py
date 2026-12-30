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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import section_page as sp  # noqa: E402

FIG_RE = re.compile(r"<figure\b[^>]*>.*?</figure>", re.S | re.I)
ALT_RE = re.compile(r'<img\b[^>]*?\balt="([^"]*)"', re.I)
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


def inject_file(path: Path, pages: dict, apply: bool) -> tuple[int, int, int, bool]:
    html = path.read_text(encoding="utf-8")
    sp._TL["pages"] = pages  # text_layer() 读这个全局
    n_fig = n_hit = n_skip = 0

    def repl(m: re.Match) -> str:
        nonlocal n_fig, n_hit, n_skip
        fig = m.group(0)
        n_fig += 1
        open_tag = fig[: fig.index(">") + 1]
        if "has-tl" in open_tag:
            n_skip += 1
            return fig
        am = ALT_RE.search(fig)
        if not am:
            n_skip += 1
            return fig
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
            style = '<style id="math-tl-css">\n' + sp.TL_CSS + "\n</style>\n"
            html2 = HEAD_RE.sub(style + "</head>", html2, count=1)
        if JS_ID not in html2:
            script = '<script id="math-tl-copy">\n' + COPY_JS + "\n</script>\n"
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
    pages = json.loads(tl_p.read_text(encoding="utf-8")).get("pages", {})

    if args.only:
        files = [out_dir / f"{args.book}-{args.only.replace('.', '-')}.html"]
    else:
        files = sorted(out_dir.glob(f"{args.book}-*.html"))

    for f in files:
        if not f.exists():
            print("缺失文件：", f)
            continue
        nf, nh, ns, changed = inject_file(f, pages, args.apply)
        mode = "APPLY" if args.apply and changed else ("would-change" if changed else "unchanged")
        print(f"  {f.name}: figure={nf} 注入={nh} 跳过={ns} [{mode}]")


if __name__ == "__main__":
    main()
