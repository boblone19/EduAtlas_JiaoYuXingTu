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

# 必修第一册的两章。节号的第一段就是章号，页面顶部/左栏/节页 meta 都从这里取章名，
# 不再每处手写「第一章 集合与常用逻辑用语」。
CHAPTERS = {
    "1": "第一章 集合与常用逻辑用语",
    "2": "第二章 一元二次函数、方程和不等式",
}

SECTIONS = [
    ("1.1", 9, 13, "集合的概念"),
    ("1.2", 14, 16, "集合间的基本关系"),
    ("1.3", 17, 23, "集合的基本运算"),
    ("1.4", 24, 32, "充分条件与必要条件"),
    ("1.5", 33, 39, "全称量词与存在量词"),
    ("2.1", 44, 50, "等式性质与不等式性质"),
    ("2.2", 51, 56, "基本不等式"),
    ("2.3", 57, 62, "二次函数与一元二次方程、不等式"),
]
SKIP = set()             # 1.2 已进管线（原人工定稿页在 D-346 之前）

# 章末的「小结 + 复习参考题」不属于任何一节，单独一页（章卡和左栏里挂在章内所有节之后）。
# 范围按书内页给：(章号, 起始书内页, 结束书内页, 标题)。
SUMMARIES = [
    ("1", 40, 42, "小结 · 复习参考题"),
    ("2", 63, 65, "小结 · 复习参考题"),
]

# 1.5 的最后一句「…使我们」原本跨到下一页首行，抽取范围多给一页再按引导语截断。
# 第一章小结单独成页（SUMMARIES）之后不需要了：1.5 到书内页 39 就完整收尾，
# 再往后给一页会把「一、本章知识结构」「二、回顾与思考」整段吃进 1.5 页尾。
EXTRA = {}
STOP_TEXT = {}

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
        elif k == "h3":
            out.append(f'<p class="grp">{txt}</p>')
        elif k == "h2":
            out.append(h2_html(b))
        elif k == "figure":
            # silent：只裁图、不排版（表 2.3-1 里那三张小抛物线由表自己引文件名）
            if b.get("silent"):
                fig_html(b)
            else:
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
    """文本层抽不平的地方按教材原页整形。逐处对着原页核过，只改已知这几处，
    不要拿正则去猜别处。

    1.2：p16 第 4 题的方程组是竖排（一对大括号套两行式子）、而且是绕排的，文本层
    抽出来只剩「{{2x-y=1}{（x，y）{}」这种碎片，行序也是乱的。第 4 题按教材原句重写
    （方程组用竖排标），第 5 题从碎片尾巴里取回题面。

    2.1：行内分式与竖排不等式组。README 里那三条都是同一类：分子里混着正文
    （「a>a2+b>b」）、大括号两行被拆开还重复了括号（「{{f≥2.5%，{p≥2.3%.」）、
    分式被展平成连写（「求证ac>bc」）。2.1 一章这种排法最密，逐块按原页重写。
    """
    if sec == "2.1":
        return _reshape_21(blocks)
    if sec == "2.2":
        blocks = _reshape_22(blocks)
        # 同一段里剩下的两处小错，直接换字
        _fix_text(blocks, "即x2=1", "即 x<sup>2</sup>=1")
        _fix_text(blocks, "=128=9", "=" + _frac("18", "2") + "=9")
        # 练习 2（2）：教材是 ≤，文本层把「≤」的横线丢了，抽成 <
        _fix_text(blocks, '<√(xy)', '≤√(xy)')
        return blocks
    if sec == "2.3":
        return _reshape_23(blocks)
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


def _frac(n, d):
    return ('<span class="frac"><span class="fn">%s</span><span class="fd">%s</span></span>'
            % (n, d))


def _sys(rows, tail=""):
    return ('<span class="sys"><span class="br">{</span><span class="ln">%s</span></span>%s'
            % ("".join("<span>%s</span>" % r for r in rows), tail))


def _reshape_21(blocks):
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        t = b.get("text") or ""
        if "对于（2），由题意，得" in t:
            out.append({"kind": "raw", "html": '<p>对于（2），由题意，得 ' + _sys(
                ["f≥2.5%，", "p≥2.3%．"]) + '</p>'})
            i += 1
            continue
        if t.startswith("3.已知a>b，证明"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">3. 已知 a&gt;b，证明 a&gt;' + _frac("a+b", "2")
                + '&gt;b．</p>')})
            i += 1
            continue
        if "我们来证明性质2" in t:
            out.append({"kind": "raw", "html": (
                '<p>我们来证明性质 2：由两个实数大小关系的基本事实知</p>'
                '<p class="eq">' + _sys(["a&gt;b⇒a-b&gt;0", "b&gt;c⇒b-c&gt;0"],
                                       "⇒（a-b）+（b-c）&gt;0，") + '</p>'
                '<p class="eq">⇒a-c&gt;0⇒a&gt;c．</p>')})
            i += 1
            continue
        if t.startswith("例2 已知a>b>0，c<0，求证"):
            out.append({"kind": "raw", "html": (
                '<div class="example"><p><span class="no">例 2</span>'
                '<span class="stem">已知 a&gt;b&gt;0，c&lt;0，求证 ' + _frac("c", "a")
                + ' &gt; ' + _frac("c", "b") + '．</span></p>'
                '<p>分析：要证明 ' + _frac("c", "a") + ' &gt; ' + _frac("c", "b")
                + '，因为 c&lt;0，所以可以先证明 ' + _frac("1", "a") + ' &lt; ' + _frac("1", "b")
                + '．利用已知 a&gt;b&gt;0 和性质 4，即可证明．</p>'
                '<p class="sol"><span class="lead">证明：</span>因为 a&gt;b&gt;0，所以 ab&gt;0，'
                + _frac("1", "ab") + '&gt;0．</p>'
                '<p class="sol">于是 a·' + _frac("1", "ab") + '&gt;b·' + _frac("1", "ab")
                + '，即 ' + _frac("1", "b") + '&gt;' + _frac("1", "a") + '．</p>'
                '<p class="sol">由 c&lt;0，得 ' + _frac("c", "a") + '&gt;' + _frac("c", "b")
                + '．</p></div>')})
            j = i + 1                       # 后面四块正文已经被这段替换掉
            while j < len(blocks) and j <= i + 4 and blocks[j]["kind"] in ("para", "solution"):
                j += 1
            i = j
            continue
        if t.startswith("将图2.1-3中的"):
            # 根号在教材里是「√ + 一条盖住 a²+b² 的横线」，文本层只拿到 √ 一个字符，
            # 排出来会读成 √a² 再加 b²。这里按原页写成 √(a²+b²)。
            out.append({"kind": "raw", "html": (
                '<p>将图2.1-3中的“风车”抽象成图2.1-4．在正方形ABCD中有4个全等的直角三角形．'
                '设直角三角形的两条直角边的长为a，b（a≠b），那么正方形的边长为'
                '√(a<sup>2</sup>+b<sup>2</sup>)．这样，4个直角三角形的面积和为2ab，'
                '正方形的面积为a<sup>2</sup>+b<sup>2</sup>．由于正方形ABCD的面积大于4个直角'
                '三角形的面积和，我们就得到了一个不等式a<sup>2</sup>+b<sup>2</sup>&gt;2ab．</p>')})
            i += 1
            continue
        if "在一个面积小于350" in t:
            # 绕排：题面被图切成两截，图注「（第 1（3）题）」也跟着粘进了题面。
            txt = t.replace("（第1（3）题）", "")
            j = i + 1
            while j < len(blocks) and blocks[j]["kind"] == "para":
                txt += blocks[j].get("text") or ""
                j += 1
                if txt.rstrip("　 ").endswith("．"):
                    break
            nb = dict(b)
            nb["text"], nb["kind"] = txt, "item"
            out.append(nb)
            i = j
            continue
        if t.strip() == "解：因为":
            # 例 1 的推导在教材上是六行竖式（因为／三行等号／所以／结论），
            # 文本层每个视觉行一块，直接排会变成六个独立段落。
            out.append({"kind": "raw", "html": (
                '<p class="sol"><span class="lead">解：</span>因为</p>'
                '<p class="eq">（x+2）（x+3）−（x+1）（x+4）</p>'
                '<p class="eq">=（x<sup>2</sup>+5x+6）−（x<sup>2</sup>+5x+4）</p>'
                '<p class="eq">=2&gt;0，</p>'
                '<p>所以（x+2）（x+3）&gt;（x+1）（x+4）．</p>')})
            i += 1
            while i < len(blocks) and blocks[i]["kind"] == "para":
                if "（x+1）（x+4）．" in (blocks[i].get("text") or ""):
                    i += 1
                    break
                i += 1
            continue
        if t.startswith("设提价后每本杂志的定价为"):
            # (8 − (x−2.5)/0.1 × 0.2)x 是三层括号里套分式，文本层只剩
            # 「8-x0-.21.5×0.2」，分式分子分母被拆到两侧。按原页重写。
            ex = '（8−' + _frac("x−2.5", "0.1") + '×0.2）x'
            out.append({"kind": "raw", "html": (
                '<p>设提价后每本杂志的定价为 x 元，则销售总收入为 ' + ex + ' 万元．'
                '于是，不等关系“销售总收入不低于 20 万元”可以用不等式表示为</p>'
                '<p class="eq">' + ex + ' ≥ 20．　①</p>'
                '<p>求出不等式①的解集，就能知道满足条件的杂志的定价范围．</p>')})
            i += 1
            continue
        if t.startswith("（1）如果a>b，c<d，那么a-c"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">（1）如果 a&gt;b，c&lt;d，那么 a-c <span class="fill"></span>'
                ' b-d；</p>')})
            i += 1
            continue
        if t.startswith("7.已知a>b>0，c<d<0"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">7. 已知 a&gt;b&gt;0，c&lt;d&lt;0，e&lt;0，求证 '
                + _frac("e", "a-c") + ' &gt; ' + _frac("e", "b-d") + '．</p>')})
            i += 1
            continue
        if t.startswith("8.下列命题为真命题的是"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">8. 下列命题为真命题的是（　　）．</p>'
                '<p class="sub">（A）若 a&gt;b&gt;0，则 ac<sup>2</sup>&gt;bc<sup>2</sup>'
                '　　　　（B）若 a&gt;b&gt;0，则 a<sup>2</sup>&gt;b<sup>2</sup></p>'
                '<p class="sub">（C）若 a&lt;b&lt;0，则 a<sup>2</sup>&lt;ab&lt;b<sup>2</sup>'
                '　　　　（D）若 a&lt;b&lt;0，则 ' + _frac("1", "a") + ' &lt; '
                + _frac("1", "b") + '</p>')})
            i += 1
            nxt = blocks[i].get("text") if i < len(blocks) else ""
            if nxt and "（A）" in nxt:          # 四个选项那一块已经被上面重写
                k = nxt.find("9.证明")
                i += 1
                if k >= 0:                      # 第 9 题粘在（D）尾巴上，拆出来
                    out.append({"kind": "raw", "html": '<p class="sub">'
                                + nxt[k:].replace("9.证明", "9. 证明", 1) + '</p>'})
            continue
        out.append(b)
        i += 1
    return out


def _reshape_22(blocks):
    """2.2 基本不等式（书内页 51–56）的定点整形。

    这一节的排版坑集中在两处推导上：教材把公式编号「（1）」「①②③④⑤」排成
    行末右对齐的小字，文本层按阅读顺序接在句子里（「…可得√ab≤(a+b)/2，（1）当且
    仅当…」），一接就把两句话挤进一段；「要证／只要证」的五步是五个居中式，
    也被并成一段。逐处按原页重写，不做正则猜测。
    """
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        t = b.get("text") or ""
        # p51 上：引导句 + 居中公式 + 右对齐编号（1）+ 续句
        if t.startswith("特别地，如果a>0，b>0") and "（1）当且仅当" in t:
            out.append({"kind": "raw", "html": (
                '<p>特别地，如果 a&gt;0，b&gt;0，我们用 √a，√b 分别代替上式中的 a，b，可得</p>'
                '<p class="eq">√(ab)≤' + _frac("a+b", "2")
                + '<span class="tag">（1）</span></p>'
                '<p>当且仅当 a=b 时，等号成立．</p>')})
            i += 1
            continue
        # p51 下：分析过程五步，一步一个居中式
        if t.strip() == "要证" and i + 1 < len(blocks):
            out.append({"kind": "raw", "html": (
                '<p>要证</p>'
                '<p class="eq">√(ab)≤' + _frac("a+b", "2") + '，①</p>'
                '<p class="eq">只要证 2√(ab)≤a+b．②</p>'
                '<p class="eq">要证②，只要证 2√(ab)-a-b≤0．③</p>'
                '<p class="eq">要证③，只要证 -(√a-√b)<sup>2</sup>≤0．④</p>'
                '<p class="eq">要证④，只要证 (√a-√b)<sup>2</sup>≥0．⑤</p>'
                '<p>显然，⑤成立，当且仅当 a=b 时，⑤中的等号成立．</p>')})
            j = i + 1                       # 紧接着那块是上面重写掉的正文
            if j < len(blocks) and "①" in (blocks[j].get("text") or ""):
                j += 1
            i = j
            continue
        # 例 3 的推导被拆成「由」+ 下一块公式：教材里「由」和公式同段，接回去
        if t.strip() == "由" and i + 1 < len(blocks):
            nxt = blocks[i + 1].get("text") or ""
            if '<span class="frac">' in nxt:
                out.append({"kind": "raw", "html": "<p>由 " + nxt + "</p>"})
                i += 2
                continue
        # p53 练习 3：x²+1/x 的分式没配上，AQ 出来是 x²+x1₂
        if t.startswith("3.当x取什么值时"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">3. 当 x 取什么值时，x<sup>2</sup>+' + _frac("1", "x")
                + ' 取得最小值？最小值是多少？</p>')})
            i += 1
            continue
        # p55 习题 1（1）：分母 x-1 的减号被吞，分式展平成 x+1/x1-
        if "求x+" in t.replace(" ", "") and t.rstrip().endswith("-"):
            out.append({"kind": "raw", "html": (
                '<p class="sub">1.（1）已知 x&gt;1，求 x+' + _frac("1", "x-1")
                + ' 的最小值；</p>')})
            i += 1
            continue
        # p55 习题 1（2）：根号盖住 x（10-x），文本层只剩 √x
        if "求√x（10-x）" in t:
            out.append({"kind": "raw", "html": (
                '<p class="sub">（2）求 √(x(10-x)) 的最大值．</p>')})
            i += 1
            continue
        out.append(b)
        i += 1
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


def _toc_html(cur):
    """左栏：按章列节，章内节之后挂这一章的小结页（有才挂，不手写「待补」）。
    cur 是当前页的键：节页用「2.3」，小结页用「2.sum」。"""
    toc = []
    for c in CHAPTERS:
        secs_c = [s for s in SECTIONS if s[0].split(".")[0] == c]
        toc.append('<div class="ch">%s<em>　%d 节</em></div>' % (CHAPTERS[c], len(secs_c)))
        for s, _, _, t in secs_c:
            cls = ' class="on"' if s == cur else ""
            toc.append('<a href="math-a-g1a-%s.html"%s><span class="n">%s</span>%s</a>'
                       % (s.replace(".", "-"), cls, s, t))
        for sc, _, _, st in SUMMARIES:
            if sc != c:
                continue
            cls = ' class="on"' if cur == sc + ".sum" else ""
            toc.append('<a href="math-a-g1a-%s-sum.html"%s><span class="n">◆</span>%s</a>'
                       % (c, cls, st))
    return "\n".join(toc)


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
    ch = sec.split(".")[0]
    chname = CHAPTERS[ch]
    toc = _toc_html(sec)
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(sec)s %(title)s · 高中数学 人教A版 必修第一册</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中数学</a></b><span>人教 A 版 · 必修第一册</span>
<span style="color:#c9c9d0">/</span><span>%(chname)s</span>
<div class="right">%(sec)s %(title)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec"><span class="num">%(sec)s</span>%(title)s</h1>
<div class="sec-meta">必修第一册 · %(chname)s · 教材 第 %(a)d–%(b)d 页</div>
%(body)s
<footer class="pilot">内容由教材 PDF 文本层自动抽取（字符级重排 + 上下叠排分式还原 + 三线表还原 + 栏目框按配色识别），
公式以 Unicode 数学符号直接排版，插图按矢量描边裁切后嵌回原位，小节标题词按原页裁图补字。</footer>
</article></div></body></html>""" % dict(sec=sec, title=title, css=CSS, toc="\n".join(toc),
                                     chname=chname, a=a, b=b, body="\n".join(parts))
    dst = OUT / ("math-a-g1a-%s.html" % sec.replace(".", "-"))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    return dst


def _figside(b, cap, fit=False):
    """教材右栏绕排的图：图和图注一起浮动，后面正文绕在左边。
    必须排在题干**之前**——float 元素落在题干后面就只会掉到题下方，绕排失效。
    fit=True 时浮动块按图的实宽收窄（八边形那种比 34% 窄得多的图），
    否则定宽 34% 会在图和正文之间留一大条空白。"""
    cls = "figside fit" if fit else "figside"
    return '<div class="%s">%s<p class="figcap">%s</p></div>' % (cls, fig_html(b), cap)


def _table_c8():
    """复习参考题第 8 题的对照表：两层表头（「相等关系」占首列、「不等关系」跨后两列）
    + 一行示例 + 一整块空白留填写。page_tables 只认单列表，抽出来是一格一串字，
    而这张表的列边界恰恰是题意的一部分，所以按原页重做，末行留空让学生填。"""
    return (
        '<table class="ntab c8">'
        '<thead>'
        '<tr><th>相等关系</th><th colspan="2">不等关系</th></tr>'
        '<tr><th>相等关系的命题</th><th>不等关系的命题</th><th>判断正误</th></tr>'
        '</thead><tbody>'
        '<tr><td>（1）若 x=y，则 x<sup>3</sup>=y<sup>3</sup></td>'
        '<td>（1）若 x&gt;y，则 x<sup>3</sup>&gt;y<sup>3</sup></td>'
        '<td>正确</td></tr>'
        '<tr><td class="blank">&nbsp;</td><td class="blank">&nbsp;</td>'
        '<td class="blank">&nbsp;</td></tr>'
        '</tbody></table>'
    )


def _q2():
    """第 2 题「用不等号填空」：三小问的分式在抽取里被还原坏了——分母 c−a 的减号丢失
    （读成 ca）、填空横线整条没了。按原页重写，横线用 span.fill.fill5 补回。"""
    return (
        '<p class="sub">（1）若 a&gt;b，且 %s&gt;%s，则 ab%s0；</p>'
        '<p class="sub">（2）若 c&gt;a&gt;b&gt;0，则 %s%s%s；</p>'
        '<p class="sub">（3）若 a&gt;b&gt;c&gt;0，则 %s%s%s．</p>'
    ) % (
        _frac("1", "a"), _frac("1", "b"),
        '<span class="fill fill5"></span>',
        _frac("a", "c−a"), '<span class="fill fill5"></span>', _frac("b", "c−b"),
        _frac("a", "b"), '<span class="fill fill5"></span>', _frac("a+c", "b+c"),
    )


def _q4():
    """第 4 题四小问：教材排两列，抽取时是靠中间五六个空格分列的，HTML 会把空格折叠，
    四问挤成一行读不出（2）的题号。按两列重排。"""
    return (
        '<p class="sub"><span class="qcol">（1）14−4x<sup>2</sup>≥x；</span>'
        '<span class="qcol">（2）x<sup>2</sup>−14x+45≤0；</span></p>'
        '<p class="sub"><span class="qcol">（3）x<sup>2</sup>+6x+10&gt;0；</span>'
        '<span class="qcol">（4）x（x+2）&gt;x（3−x）+1．</span></p>'
    )


def _reshape_sum(ch, blocks):
    """章末「小结 + 复习参考题」页的整形。两章的题面形态差得远，按章分派。"""
    return _sum1(blocks) if ch == "1" else _sum2(blocks)


def _q1_1():
    """第一章复习参考题第 1 题：教材把 (1)(2) 并排成一行、(3) 单起一行。"""
    return ('<p class="sub"><span class="qcol">（1）A=｛x|x<sup>2</sup>=9｝；</span>'
            '<span class="qcol">（2）B=｛x∈N|1≤x≤2｝；</span></p>')


def _q4_1():
    """第一章复习参考题第 4 题：四问各留一条长横线，教材上约 8em。
    抽取出来是「的       ；」，fillify 只会补 2.4em 的短横线，四问读不出要填多长。"""
    f = '<span class="fill fill8"></span>'
    return (
        '<p class="sub">（1）三角形两边上的高相等是这个三角形为等腰三角形的%s；</p>'
        '<p class="sub">（2）x∈A 是 x∈A∪B 的%s；</p>'
        '<p class="sub">（3）x∈A 是 x∈A∩B 的%s；</p>'
        '<p class="sub">（4）x，y 为无理数是 x+y 为无理数的%s．</p>'
    ) % (f, f, f, f)


def _q12_1():
    """第一章复习参考题第 12（1）题：教材竖排五个等式 + 省略号，抽取挤成了一行。"""
    rows = ["1=1<sup>2</sup>", "1+3=2<sup>2</sup>", "1+3+5=3<sup>2</sup>",
            "1+3+5+7=4<sup>2</sup>", "1+3+5+7+9=5<sup>2</sup>", "……"]
    body = "，<br>".join(rows)
    # inline-block 让块内各行左端对齐到「1=1²」那个 1 上，而不是对齐到「（1）」
    return '<p class="sub q12">（1）<span class="q12b">%s</span></p>' % body


def _sum1(blocks):
    """第一章「小结 + 复习参考题 1」（书内页 40–42）。

    与第二章同一套页面分工，但题面形态完全不同：
    ① 知识结构框图占满整幅、右边一列竖框一直压到 y≈310，而「二、回顾与思考」标题的
       顶边就在 294 一带——收紧下沿会切断竖框，所以改成整幅裁 + 把标题那一条涂白；
    ② 第 4 题四问是长横线填空、第 12（1）题是竖排等式，抽取都还原不了，按原页手写；
    ③ 第 11 题被版心切成两块（后半句成了独立一段）、第 12 题末尾混进了图注。
    """
    figs, kept = {}, []
    for b in blocks:
        if b["kind"] == "figure" and b["page"] != 40:   # 40 的知识结构框图留在正文流里
            figs[b["page"]] = b
            continue
        kept.append(b)

    out, review_started, pend11 = [], False, None
    for b in kept:
        k = b["kind"]
        t = b.get("text") or ""

        if k == "figure" and b["page"] == 40:
            b = dict(b)
            # 「二、回顾与思考」标题压在结构图右下方的空白里，涂白比收下沿安全：
            # 右边那列竖框「全称量词命题和存在量词命题的否定」一直排到 310。
            b["mask"] = list(b.get("mask") or []) + [(90, 294, 280, 320)]
            out.append({"kind": "h2", "text": "一、本章知识结构"})
            out.append(b)
            continue

        if k == "para":
            if t.startswith("......"):       # 省略号已经并进第 12（1）的竖排里
                continue
            if pend11 is not None:           # 第 11 题被版心切断的后半句
                pend11["text"] += t
                out.append(pend11)
                pend11 = None
                continue
            if not review_started:
                review_started = True
                out.append({"kind": "h2", "text": "二、回顾与思考"})
            out.append(b)
            continue

        if k == "h2" and t.startswith("复习参考题"):
            out.append({"kind": "raw", "html": '<h1 class="sec mid">复习参考题 1</h1>'})
            out.append({"kind": "h3", "text": "复习巩固"})
            continue

        if k == "item" and t.startswith("（1）A="):
            out.append({"kind": "raw", "html": _q1_1()})
            continue

        if k == "item" and t.startswith("4.请用"):
            out.append(b)
            out.append({"kind": "raw", "html": _q4_1()})
            continue
        if k == "item" and t.startswith(("（1）三角形两边上的高", "（2）x∈A是x∈A∪B",
                                         "（3）x∈A是x∈A∩B", "（4）x，y为无理数")):
            continue

        if k == "item" and t.startswith("8.已知集合A"):
            out.append({"kind": "h3", "text": "综合运用"})
            out.append(b)
            continue

        if k == "item" and t.startswith("11.学校举办运动会"):
            out.append({"kind": "h3", "text": "拓广探索"})
            pend11 = dict(b)
            continue

        if k == "item" and t.startswith("12.根据下述事实"):
            out.append(b)
            # 图注「（第 12（2）题）」被并进了第 12（1）那一块，图本身排在数列右侧
            out.append({"kind": "raw", "html": _figside(figs.pop(42), "（第 12（2）题）", fit=True)})
            continue
        if k == "item" and t.startswith("（1）1=1"):
            out.append({"kind": "raw", "html": _q12_1()})
            continue
        if k == "item" and t.startswith("（2）如图，在△ABC中"):
            out.append({"kind": "raw", "html": '<div style="clear:both"></div>'})
            out.append(b)
            continue

        out.append(b)

    return out


def _sum2(blocks):
    """第二章「小结 + 复习参考题 2」（书内页 63–65）。

    这一页和节页有三处结构性差别，都得在这一层处理：
    ① 四个小标题里只有「复习参考题 2」取得到字（其余是标题字，字框在、字不在），
       所以标题只能靠相邻块定位：知识结构框图之后接「一、本章知识结构」、正文第一段
       之前接「二、回顾与思考」；
    ② 第 1、9 题的配图在教材里是右栏绕排，抽出来却排在题干之后，得先摘出来、
       挪到题干**之前**（float 元素落在题干后面就只会掉下去）；
    ③ 第 2 题的分式和填空横线、第 4 题的两列小问、第 8 题的对照表都是抽取还原不了的，
       按原页手写（口径同表 2.3-1：逐格对原页抄，不猜内容）。
    """
    figs, kept = {}, []
    for b in blocks:
        if b["kind"] == "figure" and b["page"] != 63:   # 63 的知识结构框图留在正文流里
            figs[b["page"]] = b
            continue
        kept.append(b)

    out, review_started, pend10 = [], False, None
    for b in kept:
        k = b["kind"]
        t = b.get("text") or ""

        # 知识结构框图：默认下沿会连「二、回顾与思考」这个标题一起裁进图里，收到 306。
        if k == "figure" and b["page"] == 63:
            b = dict(b)
            b["bot"] = 306.0
            out.append({"kind": "h2", "text": "一、本章知识结构"})
            out.append(b)
            continue

        if k == "para":
            if pend10 is not None:              # 第 10 题被图注打断的后半截并回来
                pend10["text"] += t
                out.append(pend10)
                pend10 = None
                continue
            if not review_started:
                review_started = True
                out.append({"kind": "h2", "text": "二、回顾与思考"})
            # 这一段在版面上跨了四行，抽取按缩进断成了两段；续句以「指引我们发现」开头，
            # 前半句停在「运算中的不变性就是性质」的引号上，拼回去才是教材那一整段。
            if t.startswith("指引我们发现") and out and out[-1]["kind"] == "para":
                out[-1]["text"] += t
                continue
            out.append(b)
            continue

        # 「复习参考题 2」是本章第二个一级标题，不是小节标题；三档小标题的第一档紧跟其后。
        if k == "h2" and t.startswith("复习参考题"):
            out.append({"kind": "raw", "html": '<h1 class="sec mid">复习参考题 2</h1>'})
            out.append({"kind": "h3", "text": "复习巩固"})
            continue

        if k == "item" and t.startswith("1.某夏令营"):
            out.append({"kind": "raw", "html": _figside(figs.pop(64), "（第 1 题）")})
            b = dict(b)
            b["text"] = t.replace("（第1题）", "")
            out.append(b)
            out.append({"kind": "raw", "html": '<div style="clear:both"></div>'})
            continue

        if k == "item" and t.startswith("2.用不等号"):
            out.append(b)
            out.append({"kind": "raw", "html": _q2()})
            continue
        if k == "item" and t.startswith(("（1）若a>b，且", "（2）若c>a>b>0", "（3）若a>b>c>0")):
            continue

        if k == "item" and t.startswith("（1）14-4x"):
            out.append({"kind": "raw", "html": _q4()})
            continue
        if k == "item" and t.startswith("（3）x<sup>2</sup>+6x+10"):
            continue

        if k == "item" and t.startswith("5.若a"):
            out.append({"kind": "h3", "text": "综合运用"})
            out.append(b)
            continue

        if k == "item" and t.startswith("8.相等关系"):
            out.append(b)
            continue
        if k == "table" and b["page"] == 65:
            out.append({"kind": "raw", "html": _table_c8()})
            continue

        if k == "item" and t.startswith("9.如图"):
            out.append({"kind": "h3", "text": "拓广探索"})
            out.append({"kind": "raw", "html": _figside(figs.pop(65), "（第 9 题）", fit=True)})
            out.append(b)
            continue

        if k == "item" and t.startswith("10.购买同一种物品"):
            out.append({"kind": "raw", "html": '<div style="clear:both"></div>'})
            b = dict(b)
            b["text"] = t.replace("（第9题）", "")
            pend10 = b
            continue

        out.append(b)

    return out


def build_sum(ch, a, b, title):
    """章末页：同一套壳、同一副 CSS，一级标题换成「小结」，第二个一级标题是复习参考题。"""
    parts = []
    blocks = _reshape_sum(ch, extract(str(PDF), a, b)["blocks"])
    render(blocks, parts)
    chname = CHAPTERS[ch]
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(chname)s %(title)s · 高中数学 人教A版 必修第一册</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中数学</a></b><span>人教 A 版 · 必修第一册</span>
<span style="color:#c9c9d0">/</span><span>%(chname)s</span>
<div class="right">%(title)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec">小结</h1>
<div class="sec-meta">必修第一册 · %(chname)s · 教材 第 %(a)d–%(b)d 页</div>
%(body)s
<footer class="pilot">内容由教材 PDF 文本层自动抽取（字符级重排 + 上下叠排分式还原 + 三线表还原 + 栏目框按配色识别），
公式以 Unicode 数学符号直接排版，插图按矢量描边裁切后嵌回原位，小节标题词按原页裁图补字。</footer>
</article></div></body></html>""" % dict(title=title, css=CSS, toc=_toc_html(ch + ".sum"),
                                     chname=chname, a=a, b=b, body="\n".join(parts))
    dst = OUT / ("math-a-g1a-%s-sum.html" % ch)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    return dst


# 高中数学的册次（人教 A 版必修 + 选择性必修，共 5 册）。学科页按这个顺序列，
# 只有必修第一册已经拆到节；其余四册等 PDF 进场后再补，页面不写「0 节」这种字样。
HS_BOOKS = [    ("math-a-g1a", "必修 第一册", "集合与常用逻辑用语 · 一元二次函数、方程和不等式"),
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
.cch{font-size:13px;color:var(--sub);margin:14px 0 9px;letter-spacing:.02em}
.cch:first-child{margin-top:0}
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
            for c in CHAPTERS:
                secs_c = [s for s in SECTIONS if s[0].split(".")[0] == c]
                if not secs_c:
                    continue
                grp = []
                for sec, a, b, t in secs_c:
                    fn = "math-a-g1a-%s.html" % sec.replace(".", "-")
                    if (OUT / fn).exists():
                        n_built += 1
                        grp.append('<a href="%s"><span class="n">%s</span>%s</a>' % (fn, sec, t))
                    else:
                        grp.append('<span class="off"><span class="n">%s</span>%s</span>' % (sec, t))
                for sc, _, _, st in SUMMARIES:      # 章末小结挂在章内所有节之后
                    if sc != c:
                        continue
                    fn2 = "math-a-g1a-%s-sum.html" % c
                    if (OUT / fn2).exists():
                        grp.append('<a href="%s"><span class="n">◆</span>%s</a>' % (fn2, st))
                cells.append('<div class="cch">%s</div><div class="secs">%s</div>'
                             % (CHAPTERS[c], "".join(grp)))
        if n_built:
            built_books += 1
            # 外层不能用 .secs：那是个 grid，章名和整章卡片会被当成两个格子并排摆，
            # 每章的节反而竖着排成一列。章内各章用普通块，网格只在内层 .secs 上。
            blocks.append('<section class="bk"><h2>%s</h2><div class="bm">%s<i>·</i>%d 节</div>'
                          '<div class="chs">%s</div></section>'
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


def _table_23(imgs):
    """表 2.3-1：四列对应关系表，第一行是三张抛物线小图。

    这张表 page_tables 吃不下：它是「四列 × 四行、首行首列都带底纹、格里有插图」的结构，
    而 page_tables 只认单列表，抽出来是一个字一格。表里的三张图也被 page_figures 当成
    正文插图各插了一遍。所以整表按原页重做，图用管线自己裁出来的那三张（imgs 已按 x 排好：
    Δ>0 在左、Δ<0 在右）。格里的字逐格对原页抄，负号放在分式前面（教材排法）。
    """
    neg = "−"
    b2a = neg + _frac("b", "2a")
    a0, a1, a2 = imgs
    return (
        '<table class="ntab mtx">'
        '<caption>表 2.3-1　二次函数与一元二次方程、不等式的解的对应关系</caption>'
        '<thead><tr><th>项目</th><th>Δ&gt;0</th><th>Δ=0</th><th>Δ&lt;0</th></tr></thead>'
        '<tbody>'
        '<tr><th>y=ax<sup>2</sup>+bx+c<br>（a&gt;0）的图象</th>'
        '<td><img src="%s" alt="Δ&gt;0 时的图象"></td>'
        '<td><img src="%s" alt="Δ=0 时的图象"></td>'
        '<td><img src="%s" alt="Δ&lt;0 时的图象"></td></tr>'
        % (a0, a1, a2) +
        '<tr><th>ax<sup>2</sup>+bx+c=0（a&gt;0）<br>的根</th>'
        '<td>有两个不相等的实数根<br>x<sub>1</sub>，x<sub>2</sub>'
        '（x<sub>1</sub>&lt;x<sub>2</sub>）</td>'
        '<td>有两个相等的实数根<br>x<sub>1</sub>=x<sub>2</sub>=' + b2a + '</td>'
        '<td>没有实数根</td></tr>'
        '<tr><th>ax<sup>2</sup>+bx+c&gt;0（a&gt;0）<br>的解集</th>'
        '<td>｛x|x&lt;x<sub>1</sub>，或 x&gt;x<sub>2</sub>｝</td>'
        '<td>｛x|x≠' + b2a + '｝</td>'
        '<td>R</td></tr>'
        '<tr><th>ax<sup>2</sup>+bx+c&lt;0（a&gt;0）<br>的解集</th>'
        '<td>｛x|x<sub>1</sub>&lt;x&lt;x<sub>2</sub>｝</td>'
        '<td>∅</td><td>∅</td></tr>'
        '</tbody></table>')


def _eq(html):
    return {"kind": "raw", "html": '<p class="eq">%s</p>' % html}


def _reshape_23(blocks):
    """2.3 整形：表 2.3-1、例 4／例 5 的居中公式、根号覆盖面、第 2 题小图与图注。

    这一节文本层抽出来最碎的三处：① 表 2.3-1 整表结构（见 _table_23）；② 例 5 的
    刹车距离公式，行内两个分式互相串了行，抽成「s=2〔1/v〕0+1180v²」；③ 例题里的
    「移项整理，得」与紧跟的居中公式被当成了两个普通段落。
    """
    out, i = [], 0
    n = len(blocks)
    hold = None                    # 竖直上抛那条旁注，等第 4 题之后再落位
    while i < n:
        b = blocks[i]
        k = b.get("kind")
        t = b.get("text") or ""

        # p61 那两张抛物线（图 2.3-6／2.3-7）的标签「y=x<sup>2</sup>−110x+3 000」里，
        # 减号和千分位分隔后的首位数字被 mask 当成「切进来的正文」涂白了，图里读成
        # 「y=x<sup>2</sup> 110x+3 000」。这两张是纯矢量图，框里没有正文，整块不涂。
        if k == "figure" and b.get("page") == 61:
            b = dict(b, mask=[])
            out.append(b)
            i += 1
            continue

        # 表 2.3-1：表题一行正文 + 被拆碎的 table + 三张表内小图，整段换成一张真表。
        # 三张小图仍要过一遍 fig_html：那条路顺手把裁图落到 img/ 下，表里直接用它的文件名。
        if k == "para" and t.startswith("表2.3-1"):
            trio, quiet = [], []
            j = i + 1
            while j < n and blocks[j].get("kind") in ("table", "figure", "figcap"):
                bb = blocks[j]
                if bb.get("kind") == "figure":
                    b0 = bb["bbox"]
                    trio.append("img/fig-p%d-%d-%d.png"
                                % (bb["page"], int(b0[0]), int(b0[1])))
                    quiet.append(dict(bb, silent=True))
                j += 1
            trio.sort(key=lambda s: int(s.rsplit("-", 2)[-2]))     # Δ>0 → Δ=0 → Δ<0
            out.append({"kind": "raw", "html": _table_23(trio)})
            out.extend(quiet)
            i = j
            continue

        # 例 3：图、右栏旁注、图注的先后是「图 → 注 → 旁注」，教材里旁注浮在图右侧
        if k == "figure" and i + 2 < n and blocks[i + 1].get("kind") == "note" \
                and blocks[i + 2].get("kind") == "figcap":
            out.append(b)
            out.append(dict(blocks[i + 2]))
            out.append(dict(blocks[i + 1]))
            i += 3
            continue

        # 例 4：「移项整理，得」后面那条式子在教材里是居中的独立行
        if k == "para" and t.strip() == "x<sup>2</sup>-110x+3000<0．":
            out.append(_eq(t.strip()))
            i += 1
            continue

        # 例 5 的题干：刹车距离公式被抽成了「s=2〔1/v〕0+1180v²」，公式单独起一行
        if k == "example" and t.startswith("例5") and "刹车距离" in t:
            head = t.split("：s=")[0] + "："
            out.append({"kind": "example", "text": head, "page": b.get("page"),
                        "y": b.get("y")})
            out.append(_eq("s=" + _frac("1", "20") + "v" + "+"
                           + _frac("1", "180") + "v<sup>2</sup>．"))
            i += 1
            continue
        if k == "para" and t.strip().startswith("2<span class=\"frac\""):
            out.append(_eq(_frac("1", "20") + "v" + "+" + _frac("1", "180")
                           + "v<sup>2</sup>&gt;39.5．"))
            i += 1
            continue
        if k == "para" and t.strip() == "v<sup>2</sup>+9v-7110>0．":
            out.append(_eq(t.strip()))
            i += 1
            continue
        # 两个根：教材是并排两个分式，分子里含根号
        if k == "para" and t.strip().startswith("对于方程v<sup>2</sup>+9v-7110=0"):
            out.append({"kind": "para", "text": "对于方程 v<sup>2</sup>+9v-7110=0，Δ>0，"
                                                "方程有两个实数根", "page": b.get("page"),
                        "y": b.get("y")})
            out.append(_eq("v<sub>1</sub>=" + _frac("−9−√(28521)", "2")
                           + "，v<sub>2</sub>=" + _frac("−9+√(28521)", "2") + "．"))
            i += 1
            continue

        # 第 2 题的示意图在教材里靠右、与题目并排，图注「（第 2 题）」被并进了第 3 题那一行。
        # 图 + 图注一起做成右侧浮动块，后面的第 3 题像教材那样绕在它左边。
        if k == "item" and t.startswith("3.某网店") and "（第2题）" in t:
            # 图文件由这个 silent 块顺手裁出来，排版位置交给下面那段 raw
            out.append({"kind": "figure", "page": 62, "y": 59.9,
                        "bbox": [457.9, 59.9, 536.8, 119.2], "top": 59.9, "bot": 119.2,
                        "mask": [], "silent": True})
            out.append({"kind": "raw", "html": (
                '<div class="figside"><figure class="fig">'
                '<img src="img/fig-p62-457-59.png" alt="第 2 题示意图"></figure>'
                '<p class="figcap">（第 2 题）</p></div>'
                '<p class="item">3.某网店销售一批新款削笔器，每个削笔器的最低售价为 15 元．'
                '若按最低售价销售，每天能卖出 30 个；若一个削笔器的售价每提高 1 元，'
                '日销售量将减少 2 个．为了使这批削笔器每天获得 400 元以上的销售收入，'
                '应怎样制定这批削笔器的销售价格？</p>')})
            i += 1
            # 后面两段是这道题被拆开的后半截，已经并进上面那段
            while i < n and ("每天能卖出30个" in (blocks[i].get("text") or "")
                             or "为了使这批削笔器" in (blocks[i].get("text") or "")):
                i += 1
            continue

        # 竖直上抛那条旁注是第 4 题的提示，教材浮在「综合运用」右侧，别停在第 3 题后面
        if k == "note" and t.startswith("若不计空气阻力"):
            hold = b
            i += 1
            continue
        if hold is not None and k == "item" and t.startswith("5.已知集合A"):
            out.append(hold)
            hold = None

        # 第 6 题的图注在文本层里被当成了一行正文
        if k == "para" and t.strip() == "（第6题）":
            out.append({"kind": "figcap", "page": b.get("page"), "y": b.get("y"),
                        "text": "（第 6 题）"})
            i += 1
            continue

        out.append(b)
        i += 1

    if hold is not None:           # 万一没遇到第 5 题，别把它丢了
        out.append(hold)
    blocks = out

    # 文本层多出来的几个强调上标（原文那里没有上标，是强调色的碎片）
    _fix_text(blocks, "于<sup>-</sup>是", "于是")
    _fix_text(blocks, "x<sup>2</sup>-<sup>-</sup>12x", "x<sup>2</sup>-12x")
    _fix_text(blocks, "函数图象<sup>-</sup>得到", "函数图象得到")
    _fix_text(blocks, "结合<sub>-</sub>图象", "结合图象")
    _fix_text(blocks, "｝．<sup>-</sup>", "｝．")
    _fix_text(blocks, "｛x|50<x<60｝，<sup>-</sup>", "｛x|50<x<60｝，")
    _fix_text(blocks, "习题2.3", "习题 2.3")
    _fix_text(blocks, "第2.1节的“问题2”", "第 2.1 节的“问题 2”")
    # 教材里 x₁／x₂／v₁／v₂／v₀ 都是下标，文本层抽出来是平排的 x1／v0
    sub_var = re.compile(r"(?<![A-Za-z0-9])([xv])([012])(?![0-9])")
    for b in blocks:
        if b.get("text"):
            b["text"] = sub_var.sub(r"\1<sub>\2</sub>", b["text"])
        if b.get("inner"):
            for c in b["inner"]:
                if c.get("text"):
                    c["text"] = sub_var.sub(r"\1<sub>\2</sub>", c["text"])
    # 旁注里那条竖直上抛公式：教材是 h=v₀t−½gt²
    _fix_text(blocks, "h=v<sub>0</sub>t-1/2gt2",
              "h=v<sub>0</sub>t−" + _frac("1", "2") + "gt<sup>2</sup>")
    _fix_text(blocks, "m/s2", "m/s<sup>2</sup>")
    # 例 1 的「有两个不相等的实数根」被分式识别咬走了一段，抽成 3/2 这种假分式
    _fix_text(blocks, '所以它有两<span class="frac"><span class="fn">3</span>'
                      '<span class="fd">2</span></span>个实数根．解得x1=2，x2=3．',
              "所以它有两个不相等的实数根．解得 x<sub>1</sub>=2，x<sub>2</sub>=3．")
    # 根号覆盖面只吃到第一个字（被盖的内容里有上标，基线差超出容差），这几处按原页补全
    _fix_text(blocks, "√x<sup>2</sup>+x-12", "√(x<sup>2</sup>+x-12)")
    _fix_text(blocks, "√x<sup>2</sup>-4x+9", "√(x<sup>2</sup>-4x+9)")
    _fix_text(blocks, "√-2x<sup>2</sup>+12x-18", "√(-2x<sup>2</sup>+12x-18)")
    return blocks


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
    for c, a, b, t in SUMMARIES:
        if only and only != c + ".sum":
            continue
        print(c + ".sum", "->", build_sum(c, a, b, t).name)
    if not only:
        print("index ->", index_page().name)
