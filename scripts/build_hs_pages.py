# -*- coding: utf-8 -*-
"""高中数学节页生成器：把 hs_section 抽出来的块列表渲染成教材页。

用法
    python scripts/build_hs_pages.py          # 出 1.1 / 1.3 / 1.4 / 1.5
    python scripts/build_hs_pages.py 1.4      # 只重出一节

输出 output/web/hs/math-a-g1a-<n>.html。1.2 有人工定稿的带图版本，这里跳过不覆盖。

排版口径沿用 1.2 定稿页：正文宋体 17px/1.95、首行缩进 2em；栏目框整宽彩底 + 左上凸出标签
（观察蓝 / 思考黄 / 探究青）；例题题干楷体；习题按题号素排不套卡片；旁注浮右侧浅黄小卡。
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from hs_section import extract

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "raw_material/senior-high-school/mathematics" / "人教版_普通高中教科书·数学（A版）必修 第一册.pdf"
OUT = ROOT / "output/web/hs"
CSS = (ROOT / "web/templates/hs_section.css").read_text(encoding="utf-8")

SECTIONS = [
    ("1.1", 9, 13, "集合的概念"),
    ("1.2", 14, 16, "集合间的基本关系"),
    ("1.3", 17, 23, "集合的基本运算"),
    ("1.4", 24, 32, "充分条件与必要条件"),
    ("1.5", 33, 40, "全称量词与存在量词"),
]
SKIP = set()             # 1.2 已进管线（原人工定稿页在 D-346 之前）

# 1.5 的最后一句「…使我们」在节末页断行，续句在下一页首行；抽取范围多给一页，
# 但只收到「请你带着下面的问题」之前的续句，后面的全章复习引导语不属于本节。
EXTRA = {"1.5": (33, 41)}
STOP_TEXT = {"1.5": "请你带着下面的问题"}

BOX_CLS = {"观察": "observe", "思考": "think", "探究": "explore"}

EXAMPLE_RE = re.compile(r"^(例\s*\d+)\s*(.*)$", re.S)
SOL_RE = re.compile(r"^(解|证明|证)\s*[:：]\s*(.*)$", re.S)

KEEP = re.compile(r"(</?(?:sup|sub)>|<span class=\"(?:frac|fn|fd)\">|</?span>)")

NUMBER_ONLY = re.compile(r"^\d+(\.\d+)+$")
# 填空位：内容 + 2 个以上空格 + 内容；并列小题之间「；    （2）」那种大空档后面是「（」，
# 不算填空（空格是贪婪的，直接写 (?!（) 会回溯到少一个空格而误判，所以先吃掉空格再判）
FILL_RE = re.compile(r"(?<=\S) {2,}(?=\s*[^（\s])")
_DOC = None


def doc():
    global _DOC
    if _DOC is None:
        import pymupdf as fitz
        _DOC = fitz.open(str(PDF))
    return _DOC


def h2_html(b) -> str:
    """小节标题：编号在文字层，标题词是方正书版标题字（不可解码），按 bbox 裁成小图补上。"""
    txt = b["text"]
    if NUMBER_ONLY.match(txt) and b.get("bbox"):
        import pymupdf as fitz
        pm = doc()[b["page"] - 1].get_pixmap(clip=fitz.Rect(*b["bbox"]), matrix=fitz.Matrix(3, 3))
        name = "h2-p%d-%s.png" % (b["page"], txt.replace(".", "_"))
        dst = OUT / "img" / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        pm.save(str(dst))
        return ('<h2 class="sub"><img class="h2img" src="img/%s" alt="%s"></h2>'
                % (name, html.escape(txt)))
    return '<h2 class="%s">%s</h2>' % (
        "sub practice" if b.get("tag") == "practice" else "sub", esc(txt))


_EN_WORDS = set("""
sufficient necessary condition conditions quantifier universal existential complement
complementary union intersection element elements subset subsets set sets proper empty equal
belonging belong and the of is in to only all at least
""".split())

def _cut_en(w: str) -> str:
    """把一个粘连的英文长词按词表切开（sufficientcondition → sufficient condition）。

    教材 PDF 里没有空格字符，所有英文括注抽出来都是粘连的。只在「整串能被词表完整切分
    且切出 ≥2 段」时才动手，切不动就原样返回——宁可留着粘连，也不能把数学量名切坏。
    """
    n = len(w)
    dp: list = [None] * (n + 1)
    dp[0] = []
    for i in range(n):
        if dp[i] is None:
            continue
        for j in range(i + 2, min(n, i + 13) + 1):
            if w[i:j].lower() in _EN_WORDS and dp[j] is None:
                dp[j] = dp[i] + [w[i:j]]
    parts = dp[n]
    if not parts or len(parts) < 2:
        return None
    return " ".join(parts)


def en_fix(s: str) -> str:
    """对 HTML 串里每一段纯文本做英文词切分（标签内部不动）。"""
    def one(m):
        w = m.group(0)
        got = _cut_en(w)
        if got:
            return got
        # 词表切不动时退一步：驼峰边界（GeorgCantor）几乎不可能是同一个英文单词内部
        return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", w)

    out = []
    for p in KEEP.split(s):
        if KEEP.fullmatch(p or "") or not p:
            out.append(p or "")
            continue
        out.append(re.sub(r"[A-Za-z]{6,}", one, p))
    return "".join(out)


def esc(s: str) -> str:
    """只保留我们自己插的 <sup>/<sub>/<span class=frac>，其余字符转义。"""
    out = []
    for p in KEEP.split(s):
        if KEEP.fullmatch(p or ""):
            out.append(p)
        else:
            out.append(html.escape(p or "", quote=False))
    return "".join(out)


def fillify(s: str) -> str:
    """教材的填空位在 PDF 里就是一段空档（没有下划线描边），抽出来是两三个空格。
    还原成一条横线，位置按「两侧都紧贴内容」判；「（1）…（2）…」这种并列小题之间
    的大空档后面紧跟「（」，不算填空。"""
    return FILL_RE.sub('<span class="fill"></span>', s)


def render(blocks, out, in_box=False):
    for b in blocks:
        k = b["kind"]
        txt = fillify(en_fix(esc(b.get("text", ""))))
        if k == "box":
            cls = BOX_CLS.get(b["tag"], "think")
            out.append(f'<div class="box {cls}"><div class="tag">{b["tag"]}</div>')
            render(b.get("inner", []), out, True)
            out.append("</div>")
        elif k == "para":
            out.append(f"<p>{txt}</p>")
        elif k == "item":
            out.append(f'<p class="sub">{txt}</p>')
        elif k == "example":
            m = EXAMPLE_RE.match(b["text"])
            if m:
                out.append('<div class="example"><p><span class="no">%s</span>'
                           '<span class="stem">%s</span></p></div>'
                           % (m.group(1), esc(m.group(2))))
            else:
                out.append(f'<div class="example"><p>{txt}</p></div>')
        elif k == "solution":
            m = SOL_RE.match(b["text"])
            if m:
                out.append('<p class="sol"><span class="lead">%s：</span>%s</p>'
                           % (m.group(1), esc(m.group(2))))
            else:
                out.append(f'<p class="sol">{txt}</p>')
        elif k == "note":
            out.append(f'<aside class="note"><b>想一想</b>{txt}</aside>')
        elif k == "h2":
            out.append(h2_html(b))
        elif k == "figure":
            out.append(fig_html(b))
        elif k == "figcap":
            out.append(f'<p class="figcap">{txt}</p>')
        elif k == "imgline":
            out.append(imgline_html(b))
        elif k == "table":
            out.append(table_html(b))
        elif k == "exercise":
            out.append(f'<div class="drill"><h2>{txt}</h2></div>')
        elif k == "raw":
            out.append(b["html"])


def table_html(b) -> str:
    """教材的三线表：表题 + 单列若干行。表题按教材做浅蓝底居中，其余细线。"""
    head = "".join(b.get("head") or []).strip()
    rows = b.get("rows") or []
    out = ['<table class="ntab">']
    if head:
        out.append("<caption>%s</caption>" % esc(head))
    for r in rows:
        out.append("<tr><td>%s</td></tr>" % r)
    out.append("</table>")
    return "".join(out)


def fig_html(b) -> str:
    """插图：按矢量簇的 bbox 渲染，再按像素裁掉白边，让图紧贴版面。"""
    import io

    import pymupdf as fitz
    from PIL import Image

    x0, y0, x1, y1 = b["bbox"]
    # 纵向边界由抽取阶段算好（图与上下正文行之间），横向才留余量。图上下的标签（顶点字母、
    # 数轴刻度）常常落在描边外几个点，用固定余量要么切标签、要么切进邻行正文。
    r = fitz.Rect(x0 - 4, b.get("top", y0 - 1), x1 + 4, b.get("bot", y1 + 1))
    pm = doc()[b["page"] - 1].get_pixmap(clip=r, matrix=fitz.Matrix(3, 3))
    im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
    if b.get("mask"):                       # 把切进来的邻行正文/框涂白
        from PIL import ImageDraw

        dr = ImageDraw.Draw(im)
        for mx0, my0, mx1, my1 in b["mask"]:
            px0 = max(0, int((mx0 - r.x0) * 3) - 2)
            py0 = max(0, int((my0 - r.y0) * 3) - 2)
            px1 = min(im.width, int((mx1 - r.x0) * 3) + 2)
            py1 = min(im.height, int((my1 - r.y0) * 3) + 2)
            if px1 > px0 and py1 > py0:
                dr.rectangle([px0, py0, px1, py1], fill=(255, 255, 255))
    mask = im.convert("L").point(lambda v: 0 if v > 246 else 255)
    bb = mask.getbbox()
    if bb:
        # 下边只留 2px：图下面就是正文，补 8px 会把下一行的字头带进来
        bb = (max(0, bb[0] - 8), max(0, bb[1] - 6),
              min(im.width, bb[2] + 8), min(im.height, bb[3] + 2))
        im = im.crop(bb)
    name = "fig-p%d-%d-%d.png" % (b["page"], int(x0), int(y0))
    dst = OUT / "img" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return '<figure class="fig"><img src="img/%s" alt="教材插图"></figure>' % name


def imgline_html(b) -> str:
    """一行「有字形、无 unicode」的字（1.2 的图注「图 1.2-1 …」）。

    这行字印在教材上，但 PDF 文本层里它的 unicode 全是空白，抽取拿不到内容，重打也只能
    打出一串空格。所以按它自己的 bbox 从原页裁一条小图，居中贴回同一位置——版面上和别的
    正文一样是一行字，不是插画，所以限定高度、不套 figure。
    """
    import io

    import pymupdf as fitz
    from PIL import Image

    x0, y0, x1, y1 = b["bbox"]
    r = fitz.Rect(x0, y0, x1, y1)
    pm = doc()[b["page"] - 1].get_pixmap(clip=r, matrix=fitz.Matrix(3, 3))
    im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
    name = "cap-p%d-%d.png" % (b["page"], int(x0))
    dst = OUT / "img" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return '<p class="figcap"><img src="img/%s" alt="图注"></p>' % name


# 教材里有几处「图号」在 PDF 里连字形都没有（不是空白字形，是整串缺失），文本层抽出来
# 只剩「可以用表示．」这种断口，读不成句。逐处对着原页版面核过之后登记在这里补字——
# 补的是教材上确实印着的字，不是猜内容。新发现一处就加一行，不要动抽取逻辑去凑。
TEXT_FIX = {
    "1.2": [("可以用表示", "可以用图 1.2-1 表示")],
}


def _fix_text(blocks, old, new):
    for b in blocks:
        if old in (b.get("text") or ""):
            b["text"] = b["text"].replace(old, new)
        if b.get("inner"):
            _fix_text(b["inner"], old, new)


def _reshape(sec, blocks):
    """p16 第 4 题的方程组在教材里是竖排（一对大括号套两行式子）、而且是绕排的，文本层
    抽出来只剩「{{2x-y=1}{（x，y）{}」这种碎片，行序也是乱的。逐字对着原页核过之后在这里
    整形：第 4 题按教材原句重写（方程组用竖排标），第 5 题从碎片尾巴里取回题面。
    只此一处，新遇到同类问题另起条目，不要拿正则去猜别处。"""
    if sec != "1.2":
        return blocks
    out = []
    for b in blocks:
        t = b.get("text") or ""
        if "4.在平面直角坐标系中" in t:
            out.append({"kind": "raw", "html": (
                '<p>4. 在平面直角坐标系中，集合 C＝{(x，y)|y＝x} 表示直线 y＝x，'
                '从这个角度看，集合 D＝{(x，y)|<span class="sys"><span class="br">{</span>'
                '<span class="ln"><span>2x－y＝1</span><span>x＋4y＝5</span></span>}'
                ' 表示什么？集合 C，D 之间有什么关系？</p>')})
            continue
        if "{{x+4y=5}" in t and "5.（1）" in t:
            b = dict(b)
            b["text"] = "5.（1）" + t.split("5.（1）", 1)[1]
            b["kind"] = "item"
            out.append(b)
            continue
        out.append(b)
    return out


def _cap_text(sec, blocks):
    """图号抽不出字的图，按教材的编号规矩把号重打出来：图 <节号>-<本节第几张图>。
    序号按版面上的 y 排，不按块在数组里的先后——图块有时是页尾补插的，数组顺序会和
    版面顺序对不上（1.3 就因此错位过一号）。这是教材自己的编法，不是猜内容；原字形在图
    注那个字号下裁出来只有 8px 宽，糊成一团，重打反而清楚。

    另外把「并排子图自己的（1）（2）」这类图注整块撤掉：图是由两小块合并来的，那两个
    标号已经印在裁图里，页面再打一行就是同一句话出现两次。"""
    figs = sorted((b["page"], b["y"]) for b in blocks if b["kind"] == "figure")
    drop = set()
    for i, b in enumerate(blocks):
        if b["kind"] == "imgline":
            n = sum(1 for f in figs if f < (b["page"], b["y"]))
            b["text"] = "图 %s-%d" % (sec, max(n, 1))
            b["kind"] = "figcap"
        elif b["kind"] == "figcap":
            if re.fullmatch(r"\s*(?:[（(]\d+[）)])+\s*", b.get("text") or ""):
                prev = blocks[i - 1] if i else None
                if prev is not None and prev["kind"] == "figure" and prev.get("sub"):
                    drop.add(i)
    return [b for i, b in enumerate(blocks) if i not in drop]


def build(sec, a, b, title):
    parts = []
    a2, b2 = EXTRA.get(sec, (a, b))
    blocks = extract(str(PDF), a2, b2)["blocks"]
    blocks = _cap_text(sec, blocks)
    blocks = _reshape(sec, blocks)
    for old, new in TEXT_FIX.get(sec, ()):
        _fix_text(blocks, old, new)
    stop = STOP_TEXT.get(sec)
    if stop:
        kept = []
        for x in blocks:
            tx = x.get("text") or ""
            if stop in tx:
                head = tx.split(stop)[0].rstrip()
                if head:
                    x2 = dict(x)
                    x2["text"] = head
                    kept.append(x2)
                break
            kept.append(x)
        blocks = kept
    render(blocks, parts)
    toc = []
    for s, _, _, t in SECTIONS:
        cls = ' class="on"' if s == sec else ""
        toc.append('<a href="math-a-g1a-%s.html"%s><span class="n">%s</span>%s</a>'
                   % (s.replace(".", "-"), cls, s, t))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(sec)s %(title)s · 高中数学 人教A版 必修第一册</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中数学</a></b><span>人教 A 版 · 必修第一册</span>
<span style="color:#c9c9d0">/</span><span>第一章 集合与常用逻辑用语</span>
<div class="right">%(sec)s %(title)s</div></div></div>
<div class="wrap">
<nav class="toc"><div class="ch">第一章 集合与常用逻辑用语<em>　5 节</em></div>
%(toc)s</nav>
<article>
<h1 class="sec"><span class="num">%(sec)s</span>%(title)s</h1>
<div class="sec-meta">必修第一册 · 第一章 · 教材 第 %(a)d–%(b)d 页</div>
%(body)s
<footer class="pilot">内容由教材 PDF 文本层自动抽取（字符级重排 + 上下叠排分式还原 + 三线表还原 + 栏目框按配色识别），
公式以 Unicode 数学符号直接排版，插图按矢量描边裁切后嵌回原位，小节标题词按原页裁图补字。</footer>
</article></div></body></html>""" % dict(sec=sec, title=title, css=CSS, toc="\n".join(toc),
                                     a=a, b=b, body="\n".join(parts))
    dst = OUT / ("math-a-g1a-%s.html" % sec.replace(".", "-"))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    return dst


# 高中数学的册次（人教 A 版必修 + 选择性必修，共 5 册）。学科页按这个顺序列，
# 只有必修第一册已经拆到节；其余四册等 PDF 进场后再补，页面不写「0 节」这种字样。
HS_BOOKS = [
    ("math-a-g1a", "必修 第一册", "第一章 集合与常用逻辑用语"),
    ("math-a-g1b", "必修 第二册", ""),
    ("math-a-x1", "选择性必修 第一册", ""),
    ("math-a-x2", "选择性必修 第二册", ""),
    ("math-a-x3", "选择性必修 第三册", ""),
]

INDEX_CSS = """
:root{--ink:#1b1b1f;--sub:#6a6a72;--line:#e3e3e8;--blue:#0b63b6}
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{background:#f6f6f8;color:var(--ink);font-family:"Microsoft YaHei",sans-serif;
-webkit-font-smoothing:antialiased}
a{text-decoration:none;color:inherit}
.topbar{background:#fff;border-bottom:1px solid var(--line)}
.topbar .in{max-width:1240px;margin:0 auto;padding:12px 28px;display:flex;align-items:baseline;gap:14px}
.topbar b{font-size:15px;font-weight:600}
.topbar span{font-size:13px;color:var(--sub)}
.topbar .right{margin-left:auto;font-size:12.5px;color:#9a9aa2}
.topbar .right a{color:var(--blue)}
.hero{max-width:1240px;margin:0 auto;padding:38px 28px 0}
.hero h1{font-size:28px;margin:0 0 8px;font-weight:600;color:var(--blue)}
.hero h1 em{font-style:normal;font-size:15px;color:var(--sub);font-weight:400;margin-left:10px}
.hero p{margin:0;color:var(--sub);font-size:13.5px;line-height:1.9;max-width:74ch}
.main{max-width:1240px;margin:0 auto;padding:24px 28px 90px}
.bk{background:#fff;border:1px solid var(--line);border-radius:3px;padding:24px 30px 26px;margin-bottom:16px}
.bk h2{font-size:19px;margin:0 0 4px;font-weight:600}
.bk .bm{font-size:12.5px;color:#a0a0a8;margin-bottom:16px}
.bk .bm i{font-style:normal;color:#c3c3cb;margin:0 6px}
.secs{display:grid;grid-template-columns:repeat(auto-fill,minmax(196px,1fr));gap:10px}
.secs a,.secs .off{display:flex;gap:10px;align-items:baseline;padding:11px 14px;border:1px solid var(--line);
border-radius:4px;font-size:14.5px;background:#fcfcfd;color:#2b2b33}
.secs a:hover{border-color:var(--blue);color:var(--blue);background:#fff}
.secs .off{color:#b6b6be;background:#fafafb}
.secs .n{font-family:"Times New Roman",serif;color:#a9a9b3;font-size:13px}
.todo{font-size:13px;color:#8a8a92;line-height:1.95;margin:0}
"""


def index_page():
    """学科页 output/web/hs/index.html：一节一张卡，指向已生成的节页。

    哪节能点、哪册已拆页都按磁盘上的文件现算，不手写「已完成」。
    还没开始的册合成一张卡，不各占一块——四五张大空卡把页面拉得很长，
    而它们能说的只有一句「PDF 还没进管线」。
    """
    built_books, pending, blocks = 0, [], []
    for bid, bname, chname in HS_BOOKS:
        cells, n_built = [], 0
        if bid == "math-a-g1a":
            for sec, a, b, t in SECTIONS:
                fn = "math-a-g1a-%s.html" % sec.replace(".", "-")
                if (OUT / fn).exists():
                    n_built += 1
                    cells.append('<a href="%s"><span class="n">%s</span>%s</a>' % (fn, sec, t))
                else:
                    cells.append('<span class="off"><span class="n">%s</span>%s</span>' % (sec, t))
        if n_built:
            built_books += 1
            blocks.append('<section class="bk"><h2>%s</h2><div class="bm">%s<i>·</i>%d 节</div>'
                          '<div class="secs">%s</div></section>'
                          % (bname, chname or "已拆到节", n_built, "".join(cells)))
        else:
            pending.append(bname)
    if pending:
        blocks.append('<section class="bk"><h2>还没开始的册</h2><div class="bm">%d 册</div>'
                      '<p class="todo">%s<br>这几册的 PDF 还没进抽取管线。接进来之后，'
                      '这一页会自动多出一张卡。</p></section>'
                      % (len(pending), " / ".join(pending)))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>高中数学 人教A版 · 必修与选择性必修</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b>高中数学</b><span>人教 A 版</span>
<span style="color:#c9c9d0">/</span><span>%(nb)d 册 · 已拆到节 %(nb_built)d 册</span>
<div class="right"><a href="../index.html">← 全站</a></div></div></div>
<div class="hero"><h1>高中数学<em>人教 A 版 · 必修 + 选择性必修</em></h1>
<p>按教材册次排。必修第一册已经拆到节，一节一页，正文按教材原页重排；
其余四册的 PDF 还没进管线。册次与年级的对应关系见首页「按年级看」。</p></div>
<div class="main">%(blocks)s</div></body></html>""" % dict(
        css=INDEX_CSS, nb=len(HS_BOOKS), nb_built=built_books, blocks="\n".join(blocks))
    dst = OUT / "index.html"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    return dst


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if not only:
        # 全量重建时先清掉上一轮的裁图：整节推行线、图块坐标会变，旧图不会有人删，
        # 目录里就会攒下一堆没人引用的 fig-pXX-xxx.png（合并图之后尤其明显）。
        for f in (OUT / "img").glob("*.png"):
            f.unlink()
    for s, a, b, t in SECTIONS:
        if s in SKIP or (only and s != only):
            continue
        print(s, "->", build(s, a, b, t).name)
    if not only:
        print("index ->", index_page().name)
