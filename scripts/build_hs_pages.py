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
HS_PDF_DIR = ROOT / "raw_material/senior-high-school/mathematics"
PDF = HS_PDF_DIR / "人教版_普通高中教科书·数学（A版）必修 第一册.pdf"
OUT = ROOT / "output/web/hs"
# 通用壳 + 理科补丁：拆成两份后必须一起内联，且顺序不可颠倒（通用壳在前）。
# 壳层只在这里拼一次，别在别处再抄一套样式（D-419）。
CSS = "\n".join(
    (ROOT / p).read_text(encoding="utf-8")
    for p in ("web/templates/section_page.css", "web/templates/hs_section.css")
)

# ── 册注册表 ────────────────────────────────────────────────────────────────
# 一册一条。`chapters` 的键就是章号（节号第一段），页面顶部/左栏/节页 meta 都从这里取章名，
# 不再每处手写「第一章 集合与常用逻辑用语」。加一册 = 这里加一条 + 把该册的节范围填进 sections，
# 不要另起一份清单（同 D-233：科目与册清单只写一份）。
BOOKS = [
    {
        "code": "g1a",                                  # 文件名与链接里的册代号
        "label": "必修第一册",
        "path": PDF,
        "chapters": {
            "1": "第一章 集合与常用逻辑用语",
            "2": "第二章 一元二次函数、方程和不等式",
            "3": "第三章 函数的概念与性质",
            "4": "第四章 指数函数与对数函数",
            "5": "第五章 三角函数",
        },
        "sections": [
            ("1.1", 9, 13, "集合的概念"),
            ("1.2", 14, 16, "集合间的基本关系"),
            ("1.3", 17, 23, "集合的基本运算"),
            ("1.4", 24, 32, "充分条件与必要条件"),
            ("1.5", 33, 39, "全称量词与存在量词"),
            ("2.1", 44, 50, "等式性质与不等式性质"),
            ("2.2", 51, 56, "基本不等式"),
            ("2.3", 57, 62, "二次函数与一元二次方程、不等式"),
            ("3.1", 67, 81, "函数的概念及其表示"),
            ("3.2", 83, 94, "函数的基本性质"),
            ("3.3", 96, 98, "幂函数"),
            ("3.4", 100, 103, "函数的应用（一）"),
            ("4.1", 111, 117, "指数"),
            ("4.2", 118, 127, "指数函数"),
            ("4.3", 129, 134, "对数"),
            ("4.4", 137, 148, "对数函数"),
            ("4.5", 149, 163, "函数的应用（二）"),
            ("5.1", 175, 183, "任意角和弧度制"),
            ("5.2", 184, 193, "三角函数的概念"),
            ("5.3", 195, 202, "诱导公式"),
            ("5.4", 203, 221, "三角函数的图象与性质"),
        ],
        "summaries": [
            ("1", 40, 42, "小结 · 复习参考题"),
            ("2", 63, 65, "小结 · 复习参考题"),
            ("3", 106, 109, "小结 · 复习参考题"),
            ("4", 165, 168, "小结 · 复习参考题"),
        ],
    },
    {
        "code": "g1b",
        "label": "必修第二册",
        # 书内页 = 印刷页码 + 7（D-380 已核）。节范围按书内页给，不是 PDF 页序。
        "path": HS_PDF_DIR / "人教版_普通高中教科书·数学（A版）必修 第二册.pdf",
        "chapters": {
            "6": "第六章 平面向量及其应用",
            "7": "第七章 复数",
            "8": "第八章 立体几何初步",
            "9": "第九章 统计",
            "10": "第十章 概率",
        },
        "sections": [
            ("6.1", 9, 12, "平面向量的概念"),
            ("6.2", 14, 31, "平面向量的运算"),
            ("6.3", 32, 44, "平面向量基本定理及坐标表示"),
        ("6.4", 45, 61, "平面向量的应用"),
        ("7.1", 75, 81, "复数的概念"),
        ("7.2", 82, 88, "复数的四则运算"),
        ("7.3", 90, 98, "复数的三角表示"),
        ("8.1", 104, 113, "基本立体图形"),
        ("8.2", 114, 120, "立体图形的直观图"),
        ("8.3", 121, 128, "简单几何体的表面积与体积"),
        ("8.4", 131, 139, "空间点、直线、平面之间的位置关系"),
        ("8.5", 140, 152, "空间直线、平面的平行"),
        # 8.6 全节 26 页，按教材两级小节拆页（D-397）：8.6.1 / 8.6.2 / 8.6.3 各一页
        ("8.6.1", 153, 155, "直线与直线垂直"),
        ("8.6.2", 156, 162, "直线与平面垂直"),
        ("8.6.3", 162, 172, "平面与平面垂直"),
        ("9.1.1", 180, 188, "简单随机抽样"),
        ("9.1.2", 188, 192, "分层随机抽样"),
        ("9.1.3", 193, 197, "获取数据的途径"),
        # 9.2.1 全节 10 页（200–209），按「频率分布直方图」与「统计图的选择」拆两页
        ("9.2.1a", 200, 206, "频率分布直方图"),
        ("9.2.1b", 206, 209, "统计图的选择"),
        ("9.2.2", 209, 211, "总体百分位数的估计"),
        ("9.2.3", 212, 216, "总体集中趋势的估计"),
        ("9.2.4", 218, 225, "总体离散程度的估计"),
        # 第 10 章按两级小节拆页（D-411）：10.1 四小节、10.3 两小节，习题随末小节收页尾
        ("10.1.1", 235, 238, "有限样本空间与随机事件"),
        ("10.1.2", 238, 242, "事件的关系和运算"),
        ("10.1.3", 242, 248, "古典概型"),
        ("10.1.4", 248, 255, "概率的基本性质"),
        ("10.2", 256, 260, "事件的相互独立性"),
        ("10.3", 261, 268, "频率与概率"),
        ],
        "summaries": [
            ("7", 100, 102, "小结 · 复习参考题"),
        ("8", 174, 178, "小结 · 复习参考题"),
        ("9", 229, 233, "小结 · 复习参考题"),
        ("6", 64, 69, "小结 · 复习参考题"),
        ("10", 271, 275, "小结 · 复习参考题"),
        ],
    },
]
# SKIP 里放的节不参与全量重建（留给人工定稿页）。1.2 已进管线，目前为空。
SKIP = set()

# 「当前册」指针：下面的 CHAPTERS / SECTIONS / SUMMARIES 以及 doc() 读的都是这一册。
# build()/build_sum() 一进门就按节号切册，其余函数（_toc_html、_reshape_*、_crop…）照旧读全局名。
_CUR = BOOKS[0]
CHAPTERS = _CUR["chapters"]
SECTIONS = _CUR["sections"]
SUMMARIES = _CUR["summaries"]


def use_book(bk):
    """把全局指针切到某一册。"""
    global _CUR, CHAPTERS, SECTIONS, SUMMARIES
    _CUR = bk
    CHAPTERS, SECTIONS, SUMMARIES = bk["chapters"], bk["sections"], bk["summaries"]


def book_of(sec):
    """按节号第一段（章号）定位册——章号在一册里唯一，不会两册都认。"""
    ch = str(sec).split(".")[0]
    for bk in BOOKS:
        if ch in bk["chapters"]:
            return bk
    raise SystemExit("节号 %s 不属于已登记的任何一册" % sec)

# 1.5 的最后一句「…使我们」原本跨到下一页首行，抽取范围多给一页再按引导语截断。
# 第一章小结单独成页（SUMMARIES）之后不需要了：1.5 到书内页 39 就完整收尾，
# 再往后给一页会把「一、本章知识结构」「二、回顾与思考」整段吃进 1.5 页尾。
EXTRA = {}
STOP_TEXT = {}

BOX_CLS = {"观察": "observe", "思考": "think", "探究": "explore", "归纳": "sum"}

EXAMPLE_RE = re.compile(r"^(例\s*\d+)\s*(.*)$", re.S)
SOL_RE = re.compile(r"^(解|证明|证)\s*[:：]\s*(.*)$", re.S)

KEEP = re.compile(r"(</?(?:sup|sub)>|<span class=\"(?:frac|fn|fd|qno)\">|</?span>)")

NUMBER_ONLY = re.compile(r"^\d+(\.\d+)+$")
# 填空位：内容 + 2 个以上空格 + 内容；并列小题之间「；    （2）」那种大空档后面是「（」，
# 不算填空（空格是贪婪的，直接写 (?!（) 会回溯到少一个空格而误判，所以先吃掉空格再判）
FILL_RE = re.compile(r"(?<=\S) {2,}(?=\s*[^（\s])")
_DOCS = {}


def doc(pdf=None):
    """按册缓存打开的 PDF。不传就走当前册（_CUR）。"""
    import pymupdf as fitz
    p = str(pdf or _CUR["path"])
    if p not in _DOCS:
        _DOCS[p] = fitz.open(p)
    return _DOCS[p]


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
            cls = (BOX_CLS.get(b["tag"])
                   or BOX_CLS.get(str(b["tag"]).rstrip("0123456789"), "think"))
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


def fig_html(b, w=None) -> str:
    """插图：按矢量簇的 bbox 渲染，再按像素裁掉白边，让图紧贴版面。

    `w` 给出显示宽度（CSS px）。裁图是 3 倍分辨率的 PNG，不写宽度时浏览器按像素 1:1
    显示，图会变成原页的三倍大——小图（向量示意那种 60–70 pt 宽的）尤其明显。
    教材正文 10.5 pt 对应页面 17 px，所以 w = 原宽(pt) × 1.62。
    """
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
    sty = ' style="width:%dpx"' % w if w else ""
    return '<figure class="fig"><img src="img/%s" alt="教材插图"%s></figure>' % (name, sty)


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
    if sec == "3.1":
        return _reshape_31(blocks)
    if sec == "3.2":
        return _reshape_32(blocks)
    if sec == "3.3":
        return _reshape_33(blocks)
    if sec == "3.4":
        return _reshape_34(blocks)
    if sec == "6.1":
        return _reshape_61(blocks)
    if sec == "6.2":
        return _reshape_62(blocks)
    if sec == "6.3":
        return _reshape_63(blocks)
    if sec == "6.4":
        return _reshape_641(blocks) + _reshape_642(blocks) + _reshape_643(blocks) + _reshape_644(blocks) + _reshape_645(blocks) + _reshape_646(blocks)
    if sec == "7.1":
        return _reshape_71(blocks)
    if sec == "7.2":
        return _reshape_72(blocks)
    if sec == "7.3":
        return _reshape_73(blocks)
    if sec == "8.1":
        return _reshape_81(blocks)
    if sec == "8.2":
        return _reshape_82(blocks)
    if sec == "8.3":
        return _reshape_83(blocks)
    if sec == "8.4":
        return _reshape_84(blocks)
    if sec == "8.5":
        return _reshape_85(blocks)
    if sec == "8.6.1":
        return _reshape_861(blocks)
    if sec == "8.6.2":
        return _reshape_862(blocks)
    if sec == "8.6.3":
        return _reshape_863(blocks)
    if sec == "4.1":
        return _reshape_41(blocks)
    if sec == "4.2":
        return _reshape_42(blocks)
    if sec == "4.3":
        return _reshape_43(blocks)
    if sec == "4.4":
        return _reshape_44(blocks)
    if sec == "4.5":
        return _reshape_45(blocks)
    if sec == "5.1":
        return _reshape_51(blocks)
    if sec == "5.2":
        return _reshape_52(blocks)
    if sec == "5.3":
        return _reshape_53(blocks)
    if sec == "5.4":
        return _reshape_54(blocks)
    if sec == "9.1.1":
        return _reshape_911(blocks)
    if sec == "9.1.2":
        return _reshape_912(blocks)
    if sec == "9.1.3":
        return _reshape_913(blocks)
    if sec == "9.2.1a":
        return _reshape_921(blocks)
    if sec == "9.2.1b":
        return _reshape_921b(blocks)
    if sec == "9.2.2":
        return _reshape_922(blocks)
    if sec == "9.2.3":
        return _reshape_923(blocks)
    if sec == "9.2.4":
        return _reshape_924(blocks)
    if sec == "10.1.1":
        return _reshape_1011(blocks)
    if sec == "10.1.2":
        return _reshape_1012(blocks)
    if sec == "10.1.3":
        return _reshape_1013(blocks)
    if sec == "10.1.4":
        return _reshape_1014(blocks)
    if sec == "10.2":
        return _reshape_102(blocks)
    if sec == "10.3":
        return _reshape_103(blocks)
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


def _frac_sm(n, d):
    """嵌在大分式里的小分式：缩一号，免得三层叠起来把行高撑爆。"""
    return ('<span class="frac sm"><span class="fn">%s</span><span class="fd">%s</span></span>'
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
    code = _CUR["code"]
    for c in CHAPTERS:
        secs_c = [s for s in SECTIONS if s[0].split(".")[0] == c]
        # 还没拆到节的章不进左栏：必修二先上的 6.1 不该把「第七章 复数 · 0 节」
        # 这种空章带出来（同一册里逐章补齐时，左栏会跟着一格格长出来）
        if not secs_c and not any(sc == c for sc, _, _, _ in SUMMARIES):
            continue
        # 节数按两级小节数：8.6 拆成 8.6.1/8.6.2/8.6.3 三页仍算「1 节」
        nsec = len({".".join(s[0].split(".")[:2]) for s in secs_c})
        toc.append('<div class="ch">%s<em>　%d 节</em></div>' % (CHAPTERS[c], nsec))
        for s, _, _, t in secs_c:
            cls = ' class="on"' if s == cur else ""
            toc.append('<a href="math-a-%s-%s.html"%s><span class="n">%s</span>%s</a>'
                       % (code, s.replace(".", "-"), cls, s, t))
        for sc, _, _, st in SUMMARIES:
            if sc != c:
                continue
            cls = ' class="on"' if cur == sc + ".sum" else ""
            toc.append('<a href="math-a-%s-%s-sum.html"%s><span class="n">◆</span>%s</a>'
                       % (code, c, cls, st))
    return "\n".join(toc)


def build(sec, a, b, title):
    use_book(book_of(sec))
    parts = []
    a2, b2 = EXTRA.get(sec, (a, b))
    blocks = extract(str(_CUR["path"]), a2, b2)["blocks"]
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
    # 7.3* 是选学章节：编号带星号，页眉信息里补一枚「选学」小签
    secnum = sec + "*" if sec == "7.3" else sec
    meta_opt = ' <span class="opt">选学</span>' if sec == "7.3" else ""
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(sec)s %(title)s · 高中数学 人教A版 %(label)s</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中数学</a></b><span>人教 A 版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><span>%(chname)s</span>
<div class="right">%(sec)s %(title)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec"><span class="num">%(secnum)s</span>%(title)s</h1>
<div class="sec-meta">%(label)s · %(chname)s · 教材 第 %(a)d–%(b)d 页%(meta_opt)s</div>
%(body)s
<footer class="pilot">内容由教材 PDF 文本层自动抽取（字符级重排 + 上下叠排分式还原 + 三线表还原 + 栏目框按配色识别），
公式以 Unicode 数学符号直接排版，插图按矢量描边裁切后嵌回原位，小节标题词按原页裁图补字。</footer>
</article></div></body></html>""" % dict(sec=sec, title=title, css=CSS, toc=toc,
                                     chname=chname, a=a, b=b, body="\n".join(parts),
                                     secnum=secnum, meta_opt=meta_opt,
                                     label=_CUR["label"])
    dst = OUT / ("math-a-%s-%s.html" % (_CUR["code"], sec.replace(".", "-")))
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    return dst


def _figside(b, cap, fit=False, w=None):
    """教材右栏绕排的图：图和图注一起浮动，后面正文绕在左边。
    必须排在题干**之前**——float 元素落在题干后面就只会掉到题下方，绕排失效。
    fit=True 时浮动块按图的实宽收窄（八边形那种比 34% 窄得多的图），
    否则定宽 34% 会在图和正文之间留一大条空白。"""
    cls = "figside fit" if fit else "figside"
    return '<div class="%s">%s<p class="figcap">%s</p></div>' % (cls, fig_html(b, w), cap)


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


def _crop(page, rect, name, scale=3, pad=6):
    """按原页坐标裁一条小图（表格里的数轴、跨页拼起来的连图都走这里）。

    `fig_html` 裁的是「一簇矢量」并按上下正文行收边；这里要的是「按我给的矩形切一条」，
    不能复用它——表格的行线会被当成图边界。
    """
    import io

    import pymupdf as fitz
    from PIL import Image

    pm = doc()[page - 1].get_pixmap(clip=fitz.Rect(*rect), matrix=fitz.Matrix(scale, scale))
    im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
    mask = im.convert("L").point(lambda v: 0 if v > 246 else 255)
    bb = mask.getbbox()
    if bb:
        im = im.crop((max(0, bb[0] - pad), max(0, bb[1] - pad),
                      min(im.width, bb[2] + pad), min(im.height, bb[3] + pad)))
    dst = OUT / "img" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)
    return "img/" + name


def _pw(rows, lead="", tail="", k=None):
    """分段函数：lead（「y=」这种）+ 大括号 + 若干行「式子，条件」。

    括号是个字，纵向按行数 scaleY 拉高；`_sys` 那套 1.5em 的括号只够两行。
    行数少的（2～3 行）走默认系数就够；3.4 那种 2 行／5 行／8 行混在一页时，默认系数在 5 行
    上只覆盖到第 3 行半，由调用方用 k 显式给出刻度。
    """
    scale = k if k else 0.62 * len(rows) + 0.4
    return ('%s<span class="pw"><span class="br" style="transform:scaleY(%.2f)">{</span>'
            '<span class="ln">%s</span></span>%s' % (lead, scale, "<br>".join(rows), tail))


def _t311():
    """表 3.1-1 恩格尔系数：11 列，抽取只剩「年份y2012…」两串粘连字。"""
    years = "2012&nbsp;2013&nbsp;2014&nbsp;2015&nbsp;2016&nbsp;2017&nbsp;2018&nbsp;2019&nbsp;2020&nbsp;2021".split()
    vals = "32.0&nbsp;30.1&nbsp;30.0&nbsp;29.7&nbsp;29.3&nbsp;28.6&nbsp;27.7&nbsp;27.6&nbsp;29.2&nbsp;28.6".split()
    th = "".join("<td>%s</td>" % y for y in years)
    td = "".join("<td>%s</td>" % v for v in vals)
    return ('<table class="ntab mtx dense"><caption>表 3.1-1　我国城镇居民恩格尔系数变化情况</caption>'
            '<tbody><tr><th>年份 <i>y</i></th>%s</tr>'
            '<tr><th>恩格尔系数 <i>r</i>（%%）</th>%s</tr></tbody></table>' % (th, td))


def _t312():
    """表 3.1-2 有限区间：右列四条数轴按原页行线各切一条。

    行线（p71）y=657.8/680.5/703.1/725.8/748.5，数轴列 x≈276–400。
    """
    y = [657.8, 680.5, 703.1, 725.8, 748.5]
    left = ["［<i>a</i>，<i>b</i>］", "（<i>a</i>，<i>b</i>）",
            "［<i>a</i>，<i>b</i>）", "（<i>a</i>，<i>b</i>］"]
    rows = []
    for i, lab in enumerate(left):
        img = _crop(71, (276, y[i] + 1.2, 400, y[i + 1] - 1.2), "ax312-%d.png" % (i + 1))
        rows.append('<tr><td>%s</td><td><img class="axis" src="%s" alt="数轴"></td></tr>'
                    % (lab, img))
    return ('<table class="ntab mtx"><caption>表 3.1-2</caption>'
            '<thead><tr><th>区间</th><th>数轴表示</th></tr></thead><tbody>%s</tbody></table>'
            % "".join(rows))


def _t313():
    """表 3.1-3 无限区间：行线（p72）y=160.0/188.3/216.7/245.0/273.3，数轴列 x≈284–414。"""
    y = [160.0, 188.3, 216.7, 245.0, 273.3]
    left = ["［<i>a</i>，+∞）", "（<i>a</i>，+∞）",
            "（−∞，<i>b</i>］", "（−∞，<i>b</i>）"]
    rows = []
    for i, lab in enumerate(left):
        img = _crop(72, (284, y[i] + 1.2, 414, y[i + 1] - 1.2), "ax313-%d.png" % (i + 1))
        rows.append('<tr><td>%s</td><td><img class="axis" src="%s" alt="数轴"></td></tr>'
                    % (lab, img))
    return ('<table class="ntab mtx"><caption>表 3.1-3</caption>'
            '<thead><tr><th>区间</th><th>数轴表示</th></tr></thead><tbody>%s</tbody></table>'
            % "".join(rows))


def _t314():
    """表 3.1-4 三名同学的六次成绩：两层表头（姓名 / 测试序号跨六列）。"""
    head = "".join("<th>第%d次</th>" % i for i in range(1, 7))
    rows = [("王 伟", "98&nbsp;87&nbsp;91&nbsp;92&nbsp;88&nbsp;95"),
            ("张 城", "90&nbsp;76&nbsp;88&nbsp;75&nbsp;86&nbsp;80"),
            ("赵 磊", "68&nbsp;65&nbsp;73&nbsp;72&nbsp;75&nbsp;82"),
            ("班级平均分", "88.2&nbsp;78.3&nbsp;85.4&nbsp;80.3&nbsp;75.7&nbsp;82.6")]
    body = "".join('<tr><th>%s</th>%s</tr>' % (n, "".join("<td>%s</td>" % v for v in vs.split()))
                   for n, vs in rows)
    return ('<table class="ntab mtx dense"><caption>表 3.1-4</caption><thead>'
            '<tr><th rowspan="2">姓　名</th><th colspan="6">测试序号</th></tr>'
            '<tr>%s</tr></thead><tbody>%s</tbody></table>' % (head, body))


def _t315():
    """表 3.1-5 个税税率表：四列，区间一列按原页抄（含全角括号与千分位空格）。"""
    rows = [("1", "［0，36&nbsp;000］", "3", "0"),
            ("2", "（36&nbsp;000，144&nbsp;000］", "10", "2&nbsp;520"),
            ("3", "（144&nbsp;000，300&nbsp;000］", "20", "16&nbsp;920"),
            ("4", "（300&nbsp;000，420&nbsp;000］", "25", "31&nbsp;920"),
            ("5", "（420&nbsp;000，660&nbsp;000］", "30", "52&nbsp;920"),
            ("6", "（660&nbsp;000，960&nbsp;000］", "35", "85&nbsp;920"),
            ("7", "（960&nbsp;000，+∞）", "45", "181&nbsp;920")]
    body = "".join(
        '<tr><td>%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td></tr>' % r
        for r in rows)
    return ('<table class="ntab mtx"><caption>表 3.1-5</caption><thead><tr>'
            '<th>级数</th><th>全年应纳税所得额所在区间</th><th>税率（%）</th><th>速算扣除数</th>'
            '</tr></thead><tbody>' + body + '</tbody></table>')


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
    """章末「小结 + 复习参考题」页的整形。各章的题面形态差得远，按章分派。"""
    if ch == "1":
        return _sum1(blocks)
    if ch == "2":
        return _sum2(blocks)
    if ch == "7":
        return _sum7(blocks)
    if ch == "8":
        return _sum8(blocks)
    if ch == "9":
        return _sum9(blocks)
    if ch == "10":
        return _sum10(blocks)
    if ch == "6":
        return _sum6(blocks)
    if ch == "4":
        return _sum4(blocks)
    return _sum3(blocks)


def _sum4(blocks):
    """第四章「小结 + 复习参考题 4」（教材第 165–168 页）。

    与前三章同一套页面分工，这一章要手写的地方：
    ① 两个小标题（一、本章知识结构 / 二、回顾与思考）和三个分组标题
       （复习巩固／综合运用／拓广探索）文本层取不到，靠相邻块定位后手写；
    ② p165 的知识结构框图是纯矢量（D bbox 58,61,529,775 含页框与页脚），
       按图形实际范围重切，标题另行手写；
    ③ p167 第 1 题（2）（3）两幅图在文本层被拆成「①②③④」零星标签，
       按两图整体重切，图注（第 1 题）另行输出；
    ④ 第 4 题分段函数、第 6 题两个分式、第 9／10 题指数式、第 12 题分式
       抽取全部还原不了，按原页手写；
    ⑤ 第 1 题（2）的 y=（1/2）^x、第 5 题（1）的 B=｛y|y=（1/2）^x｝里的
       分式底数用竖式分式，第 1 题（3）的对数底数 1/2、1/3 落在下标里，
       按 D-423 用斜杠写，避免把行高撑爆。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def row(a, b):
        raw('<p class="sub"><span class="qcol">%s</span>'
            '<span class="qcol">%s</span></p>' % (a, b))

    def opts(cells, cls="qn4"):
        raw('<p class="sub %s">%s</p>'
            % (cls, "".join('<span class="qcol">%s</span>' % c for c in cells)))

    def eqc(h):
        raw('<p class="eq">%s</p>' % h)

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    def fig(name, cap=None, cls="fig"):
        body = '<img src="img/%s" alt="">' % name
        if cap:
            body += '<p class="figcap">%s</p>' % cap
        raw('<figure class="%s">%s</figure>' % (cls, body))

    def cfig(page, rect, name, cap=None, cls="fig", pad=0):
        """按原页矩形现场裁图再出图，重建时不必依赖 img 目录里的旧文件。"""
        src = _crop(page, rect, name, pad=pad)
        fig(src.split("/")[-1], cap, cls)

    A = "<i>a</i>"
    B = "<i>b</i>"
    C = "<i>c</i>"
    K = "<i>k</i>"
    N = "<i>N</i>"
    X = "<i>x</i>"
    Y = "<i>y</i>"
    T = "<i>t</i>"
    F = "<i>f</i>"
    G = "<i>g</i>"
    H = "<i>h</i>"
    P = "<i>P</i>"
    HALF = _frac("1", "2")
    blank = '<span class="fill"></span>'

    # ---------- 一、本章知识结构 ----------
    h2("一、本章知识结构")
    raw('<figure class="fig"><img src="%s" alt=""></figure>'
        % _crop(165, (100, 134, 472, 370), "s4a.png", pad=2))

    # ---------- 二、回顾与思考 ----------
    h2("二、回顾与思考")
    para("本章我们先将指数概念由整数指数逐步拓展到了实数指数，并给出了实数指数幂的"
         "运算法则；通过对指数增长方式的实例分析，引入指数函数的概念，并研究了它的"
         "图象和性质．从对数与指数的相互联系出发，引入对数的概念，研究了对数的运算"
         "法则；在此基础上研究了对数函数的概念、图象和性质．指数函数和对数函数是两"
         "种不同类型但联系紧密的函数模型，是刻画客观世界中“指数爆炸”“对数增长”"
         "现象的重要数学模型．利用函数零点与方程解之间的关系，我们引入了函数零点"
         "存在定理，探索了用二分法求方程近似解的思路．")
    para("二分法是求方程近似解的一般性方法．不同类型的函数具有不同的增长方式，"
         "通过比较，我们认识了对数函数、线性函数、指数函数增长速度的差异，并通过"
         "具体实例，学习了如何根据增长速度的差异，选择合适的函数类型构建数学模型、"
         "刻画现实问题变化规律的方法．")
    para("本章中，先从整数指数拓展到有理数指数，再利用有理数指数幂逼近无理数指数幂"
         "的思想认识无理数指数幂，从而将指数的概念拓展到实数指数；通过问题“在 "
         + A + "<sup>" + X + "</sup>=" + N + "（" + A + "&gt;0，且" + A + "≠1）中，"
         "已知 " + A + "，" + N + " 求 " + X + "”引入，按照“定义—表示—性质—"
         "运算（法则）—应用”的路径研究对数．这里要注意体会数学概念推广的基本思想．"
         "整体而言，对指数函数、对数函数的研究，都是按照“实际问题—函数概念—"
         "图象与性质—应用”的路径展开．这里要特别注意在对现实问题增长方式分析的"
         "基础上引入相应的函数概念，再通过对函数图象、性质的研究，把握相应函数的"
         "本质．这是建立函数模型解决实际问题的基础．")
    para("在应用函数解决实际问题时，首先应注意分析实际问题属于哪种类型的增长方式，"
         "这是选择和建立函数模型的基础；其次，要注意理解用函数构建数学模型的基本"
         "过程，体会运用模型思想发现和提出问题、分析和解决问题的数学方法．")
    para("请你带着下面的问题，复习一下全章内容吧！")
    item("1. 指数和对数的概念都有现实背景，你能举出一些实际例子吗？")
    item("2. 概述指数概念的拓展过程，你能由此说说数学概念拓展的过程与方法吗？")
    item("3. 对数概念是如何提出来的？它对发现和提出问题有什么启示？")
    item("4. 回忆指数函数、对数函数的研究过程，你能由此说说如何研究一类函数吗？"
         "例如研究的内容、过程和方法．")
    item("5. 不同函数模型刻画了现实世界不同类型问题的变化规律，你能说说指数函数和"
         "对数函数分别刻画了怎样的变化规律吗？你能举出“直线上升”“对数增长”"
         "“指数爆炸”的实际例子吗？")
    item("6. 你能举例说明函数的零点与方程解的关系吗？在什么条件下，函数在（"
         + A + "，" + B + "）内一定有零点？")
    item("7. 你能说说用二分法求方程近似解的一般步骤吗？")
    item("8. 你能结合实例说明应用函数模型解决问题的基本过程吗？")
    item("9. 函数图象是研究函数性质的重要载体，信息技术是研究函数图象与性质的"
         "有力工具，你能结合实例谈谈这方面的体会吗？")

    # ---------- 复习参考题 4 ----------
    raw('<h1 class="sec mid">复习参考题 4</h1>')
    h3("复习巩固")

    item("1. 选择题")
    item("（1）函数 " + Y + "=−2<sup>−" + X + "</sup> 与 " + Y + "=2<sup>" + X
         + "</sup> 的图象（　　）．")
    row("（A）关于 " + X + " 轴对称", "（B）关于 " + Y + " 轴对称")
    row("（C）关于原点对称", "（D）关于直线 " + Y + "=" + X + " 对称")
    item("（2）如图（1），①②③④中不属于函数 " + Y + "=2<sup>" + X + "</sup>，"
         + Y + "=6<sup>" + X + "</sup>，" + Y + "=（" + HALF + "）<sup>" + X
         + "</sup> 的一个是（　　）．")
    opts(["（A）①", "（B）②", "（C）③", "（D）④"])
    item("（3）如图（2），①②③④中不属于函数 " + Y + "=log<sub class=\"lgf\">1/2</sub>"
         + X + "，" + Y + "=log<sub class=\"lgf\">1/3</sub>" + X + "，" + Y
         + "=log<sub>2</sub>" + X + " 的一个是（　　）．")
    opts(["（A）①", "（B）②", "（C）③", "（D）④"])
    cfig(167, (140, 96, 518, 232), "s4b.png", "（第 1 题）")

    item("2. 用“＜”“＞”“＝”填空：")
    row("（1）e<sup>0.8</sup>" + blank + "0.8<sup>e</sup>；",
        "（2）2<sup>" + A + "+1</sup>" + blank + "3<sup>" + A + "</sup>（" + A
        + "&gt;2）；")
    row("（3）" + A + "<sup>0.2</sup>" + blank + A + "<sup>0.3</sup>（0&lt;" + A
        + "&lt;1）；",
        "（4）lg e" + blank + "ln 0.8；")
    row("（5）log<sub>2</sub>3" + blank + "log<sub>3</sub>2；",
        "（6）log<sub>" + A + "</sub>0.2" + blank + "log<sub>" + A
        + "</sub>0.3（" + A + "&gt;1）．")

    item("3. 借助信息技术，用二分法求：")
    item("（1）方程 2" + X + "<sup>3</sup>−4" + X + "<sup>2</sup>−3" + X
         + "+1=0 的最大的根（精确度为 0.01）；")
    item("（2）函数 " + F + "(" + X + ")=lg " + X + " 和 " + G + "(" + X + ")="
         + _frac("1", X) + " 交点的横坐标（精确度为 0.1）．")

    item("4. 已知函数 "
         + _pw([X + "<sup>2</sup>+2" + X + "−3，" + X + "≤0，",
                "−2+ln " + X + "，" + X + "&gt;0，"], lead=F + "(" + X + ")=")
         + "　求使方程 " + F + "(" + X + ")=" + K + " 的实数解个数分别为 1，2，3 时 "
         + K + " 的相应取值范围．")

    h3("综合运用")
    item("5. 选择题")
    item("（1）已知集合 <i>A</i>=｛" + Y + "|" + Y + "=log<sub>2</sub>" + X + "，"
         + X + "&gt;1｝，<i>B</i>=｛" + Y + "|" + Y + "=（" + HALF + "）<sup>" + X
         + "</sup>，" + X + "&gt;1｝，则 <i>A</i>∩<i>B</i>=（　　）．")
    opts(["（A）｛" + Y + "|0&lt;" + Y + "&lt;" + HALF + "｝",
          "（B）｛" + Y + "|0&lt;" + Y + "&lt;1｝",
          "（C）｛" + Y + "|" + HALF + "&lt;" + Y + "&lt;1｝",
          "（D）∅"], cls="qn4")
    item("（2）已知 " + F + "(" + X + ")=|lg " + X + "|，若 " + A + "=" + F
         + "(" + _frac("1", "4") + ")，" + B + "=" + F + "(" + _frac("1", "3")
         + ")，" + C + "=" + F + "(2)，则（　　）．")
    opts(["（A）" + A + "&lt;" + B + "&lt;" + C,
          "（B）" + B + "&lt;" + C + "&lt;" + A,
          "（C）" + C + "&lt;" + A + "&lt;" + B,
          "（D）" + C + "&lt;" + B + "&lt;" + A])
    item("（3）已知函数 " + F + "(" + X + ")=2<sup>" + X + "</sup>+" + X + "，"
         + G + "(" + X + ")=log<sub>2</sub>" + X + "+" + X + "，" + H + "(" + X
         + ")=" + X + "<sup>3</sup>+" + X + " 的零点分别为 " + A + "，" + B + "，"
         + C + "，则 " + A + "，" + B + "，" + C + " 的大小顺序为（　　）．")
    opts(["（A）" + A + "&gt;" + B + "&gt;" + C,
          "（B）" + B + "&gt;" + C + "&gt;" + A,
          "（C）" + C + "&gt;" + A + "&gt;" + B,
          "（D）" + B + "&gt;" + A + "&gt;" + C])

    eg = "<i>e</i><sup>" + X + "</sup>"
    item("6. 设 " + F + "(" + X + ")="
         + _frac(eg + "−<i>e</i><sup>−" + X + "</sup>", "2") + "，" + G + "(" + X
         + ")=" + _frac(eg + "+<i>e</i><sup>−" + X + "</sup>", "2") + "，求证：")
    row("（1）［" + G + "(" + X + ")］<sup>2</sup>−［" + F + "(" + X + ")］"
        "<sup>2</sup>=1；",
        "（2）" + F + "(2" + X + ")=2" + F + "(" + X + ")" + G + "(" + X + ")；")
    item("（3）" + G + "(2" + X + ")=［" + G + "(" + X + ")］<sup>2</sup>+［" + F
         + "(" + X + ")］<sup>2</sup>．")

    item("7. 指数函数 " + Y + "=（" + _frac(B, A) + "）<sup>" + X + "</sup> 的图象"
         "如图所示，求二次函数 " + Y + "=" + A + X + "<sup>2</sup>+" + B + X
         + " 图象顶点的横坐标的取值范围．")
    cfig(168, (430, 52, 531, 205), "s4c.png")

    item("8. 1986 年 4 月 26 日，切尔诺贝利核电站爆炸，核泄漏导致事故所在地被严重"
         "污染．主要的核污染物是锶 90，它每年的衰减率为 2.47%．专家估计，要完全"
         "消除这次核事故对自然环境的影响至少需要 800 年，到那时原有的锶 90 还剩"
         "百分之几？")

    item("9. 某工厂产生的废气经过滤后排放，过滤过程中废气的污染物含量 " + P
         + "（单位：mg/L）与时间 " + T + "（单位：h）间的关系为 " + P + "=" + P
         + "<sub>0</sub><i>e</i><sup>−" + K + T + "</sup>，其中 " + P
         + "<sub>0</sub>，" + K + " 是正的常数．如果在前 5 h 消除了 10% 的"
         "污染物，那么")
    item("（1）10 h 后还剩百分之几的污染物？")
    item("（2）污染物减少 50% 需要花多少时间（精确到 1 h）？")
    item("（3）画出 " + P + " 关于 " + T + " 变化的函数图象．")

    th = "<i>θ</i>"
    item("10. 把物体放在冷空气中冷却，如果物体原来的温度是 " + th
         + "<sub>1</sub> ℃，空气的温度是 " + th + "<sub>0</sub> ℃，那么 " + T
         + " min 后物体的温度 " + th + "（单位：℃）可由公式 " + th + "=" + th
         + "<sub>0</sub>+（" + th + "<sub>1</sub>−" + th + "<sub>0</sub>）<i>e</i>"
         "<sup>−" + K + T + "</sup> 求得，其中 " + K + " 是一个随着物体与空气的"
         "接触状况而定的正常数．现有 62 ℃ 的物体，放在 15 ℃ 的空气中冷却，"
         "1 min 以后物体的温度是 52 ℃．")
    item("（1）求 " + K + " 的值（精确到 0.01）；")
    item("（2）若要将物体的温度降为 42 ℃，32 ℃，求分别需要冷却的时间"
         "（精确到 0.1 min）．")

    h3("拓广探索")
    lg = "log<sub>" + A + "</sub>"
    item("11. 已知函数 " + F + "(" + X + ")=" + lg + "(" + X + "+1)，" + G + "("
         + X + ")=" + lg + "(1−" + X + ")（" + A + "&gt;0，且" + A + "≠1），")
    item("（1）求函数 " + F + "(" + X + ")+" + G + "(" + X + ") 的定义域；")
    item("（2）判断函数 " + F + "(" + X + ")+" + G + "(" + X + ") 的奇偶性，并"
         "说明理由．")

    item("12. 对于函数 " + F + "(" + X + ")=" + A + "−" + _frac("2", "2<sup>" + X
         + "</sup>+1") + "（" + A + "∈R），")
    item("（1）探索函数 " + F + "(" + X + ") 的单调性；")
    item("（2）是否存在实数 " + A + " 使函数 " + F + "(" + X + ") 为奇函数？")

    item("13. 如图，函数 " + Y + "=" + F + "(" + X + ") 的图象由曲线段 <i>OA</i> "
         "和直线段 <i>AB</i> 构成．")
    cfig(168, (396, 552, 528, 650), "s4d.png", "（第 13 题）")
    item("（1）写出函数 " + Y + "=" + F + "(" + X + ") 的一个解析式；")
    item("（2）提出一个能满足函数 " + Y + "=" + F + "(" + X + ") 图象变化规律的"
         "实际问题．")

    return out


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


def _q11_3():
    """第三章复习参考题第 11 题：两幅供求曲线并排，教材在下方标（1）（2）。"""
    a = _crop(108, (155, 590, 253, 693), "s3q11a.png", pad=2)
    c = _crop(108, (356, 590, 455, 693), "s3q11b.png", pad=2)
    return ('<div class="figrow q11">%s</div>'
            '<p class="subrow"><span>（1）</span><span>（2）</span></p>'
            '<p class="figcap">（第 11 题）</p>'
            % "".join('<figure><img src="%s" alt=""></figure>' % s for s in (a, c)))


def _tab14_3():
    """第三章复习参考题第 14 题的量表：x／y 各一行，中间夹省略号，教材刷浅蓝。

    抽取后 head 只剩「x...30404550...」、rows 只剩「y...6030150...」，五列数据全粘在一起。
    """
    cols = ["…", "30", "40", "45", "50", "…"]
    ys = ["…", "60", "30", "15", "0", "…"]
    h = ['<table class="ntab mtx t34b"><tbody>']
    h.append("<tr><th><i>x</i></th>%s</tr>" % "".join("<td>%s</td>" % v for v in cols))
    h.append("<tr><th><i>y</i></th>%s</tr>" % "".join("<td>%s</td>" % v for v in ys))
    h.append("</tbody></table>")
    return "".join(h)


def _sum3(blocks):
    """第三章「小结 + 复习参考题 3」（书内页 106–109）。

    与第一、二章同一套页面分工，坏点在这几处：
    ① 两个小标题（「一、本章知识结构」「二、回顾与思考」）和三个题目分组标题
       （复习巩固／综合运用／拓广探索）在文本层一个字都取不到，只能靠相邻块定位后手写；
    ② 两幅知识结构框图（p106 的函数概念图、p107 的「数—函数—映射」逻辑图）是纯矢量，
       抽取只给 bbox；p107 那张的 bbox 底边 217 压到了下方正文顶边 214.9，裁到 213；
    ③ 14 道复习题里，带分式的（第 1、2、3、5、8、12 题）、带分段函数的（第 6、7 题）、
       被版心切开的（第 10 题（1）后半句成了独立一段）、带图表的（第 11、13、14 题）
       抽取全部还原不了，按原页手写；
    ④ 第 11 题的两幅供求曲线在文本层排在「并画出函数图象．」（第 12 题的尾巴）之后，
       得把它们连同（1）（2）、（第 11 题）一起挪到第 12 题之前；
    ⑤ 第 13 题的图是右栏绕排，必须先于题干输出，否则图会掉到题干下方；
    ⑥ 第 14 题的量表抽取只剩两串粘连字，按原页逐格重画。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eqc(h):
        raw('<p class="eq">%s</p>' % h)

    def two(a, c):
        """教材把两小问并排成一行：左一列 + 右一列"""
        raw('<p class="sub"><span class="qcol">%s</span><span class="qcol">%s</span></p>'
            % (a, c))

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    X = "<i>x</i>"
    Y = "<i>y</i>"
    F = "<i>f</i>"
    G = "<i>g</i>"

    for i, b in enumerate(blocks):
        k = b["kind"]

        if k == "h1":
            continue

        # ---------- 一、本章知识结构 ----------
        if i == 0:
            h2("一、本章知识结构")
            raw('<figure class="fig"><img src="%s" alt=""></figure>'
                % _crop(106, (156, 143, 448, 279), "s3a.png", pad=3))
            continue

        # ---------- 二、回顾与思考 ----------
        if i == 1:
            h2("二、回顾与思考")
            para("本章我们用集合的语言与对应关系进一步描述了函数概念．与初中的函数定义"
                 "相比较，突出了函数概念的本质：两个数集之间的一种确定的对应关系；明确了"
                 "函数的三个构成要素：定义域、对应关系和值域；引入了函数符号：" + Y + "="
                 + F + "(" + X + ")．与初中基于变量关系的函数定义相比，本章基于两个实数集"
                 "之间对应关系的函数定义，抽象层次显然提高了．在今后的学习中我们会逐渐"
                 "体会到这种函数定义的必要性，例如，在这种定义下，不同的函数可以进行加、"
                 "减、乘、除等运算，从而使函数研究的内容和应用的范围得到扩展．")
            continue
        if i == 2:
            para("函数是描述变量之间依赖关系的重要数学模型．函数的表示方法主要有解析法、"
                 "图象法、列表法等．在解决问题时，面对不同的需要，选择恰当的方法表示函数"
                 "是很重要的．")
            continue
        if i == 3:
            para("研究函数的基本性质不仅是解决实际问题的需要，也是数学本身的自然要求．"
                 "例如：事物的变化趋势，用料最省、利润最大、效率最高，对称性等，这些特性"
                 "反映在函数上，就是函数的基本性质，如单调性、最大（小）值和奇偶性等．"
                 "在研究这些基本性质时，一般是先从几何直观（观察图象）入手，然后运用自然"
                 "语言描述函数的图象特征，最后抽象到用数学符号刻画相应的数量特征．研究"
                 "某个函数的性质，则要利用单调性、奇偶性等定义，通过推理、运算来实现．"
                 "这是一个渐进的过程，也是数学学习和研究中经常使用的方法．")
            continue
        if i == 4:
            # 块 4 把「逻辑图」那句和「请你带着下面的问题」串成了一块，逻辑图夹在中间
            para("本章的学习对后面研究有关函数问题具有指导作用，我们可以按照下面的"
                 "“逻辑图”获得研究内容：")
            continue
        if i == 5:
            raw('<figure class="fig"><img src="%s" alt=""></figure>'
                % _crop(107, (154, 75, 430, 213), "s3b.png", pad=3))
            para("请你带着下面的问题，复习一下全章内容吧！")
            continue
        if i == 6:
            item("1. 通过本章学习，你对函数概念有什么新的认识？")
            continue
        if i == 7:
            item("2. 你能结合具体实例，分析、比较函数的各种表示方法的特点吗？")
            continue
        if i == 8:
            item("3. 函数的性质一般包括哪些方面？为什么要研究这些性质？你能总结一下研究"
                 "函数性质的一般过程和方法吗？")
            continue

        # ---------- 复习参考题 3 ----------
        if i == 9:
            raw('<h1 class="sec mid">复习参考题 3</h1>')
            h3("复习巩固")
            continue
        if i == 10:
            item("1. 求下列函数的定义域：")
            continue
        if i == 11:
            two("（1）" + Y + "=√(<i>x</i>−2)√(<i>x</i>+5)；",
                "（2）" + Y + "=" + _frac("√<i>x</i>−4", "|<i>x</i>|−5") + "．")
            continue
        if i == 12:
            item("2. 已知函数 " + F + "(" + X + ")="
                 + _frac("1−" + X, "1+" + X) + "，求：")
            continue
        if i == 13:
            two("（1）" + F + "(<i>a</i>)+1（<i>a</i>≠−1）；",
                "（2）" + F + "(<i>a</i>+1)（<i>a</i>≠−2）．")
            continue
        if i == 14:
            item("3. 设 " + F + "(" + X + ")="
                 + _frac("1+" + X + "<sup>2</sup>", "1−" + X + "<sup>2</sup>")
                 + "，求证：")
            continue
        if i == 15:
            two("（1）" + F + "(−" + X + ")=" + F + "(" + X + ")；",
                "（2）" + F + "(" + _frac("1", X) + ")=−" + F + "(" + X
                + ")（" + X + "≠0）．")
            continue
        if i == 16:
            item("4. 已知函数 " + F + "(" + X + ")=4" + X + "<sup>2</sup>−<i>k</i>"
                 + X + "−8 在［5，20］上具有单调性，求实数 <i>k</i> 的取值范围．")
            continue
        if i == 17:
            item("5. 已知幂函数 " + Y + "=" + F + "(" + X + ") 的图象过点（2，"
                 + _frac("√2", "2") + "），试求出此函数的解析式，并画出图象，判断奇偶性、"
                 "单调性．")
            continue
        if i == 18:
            item("6. 某公司生产某种电子仪器的固定成本为 20&nbsp;000 元，每生产一台仪器需增加"
                 "投入 100 元，已知总收入 <i>R</i>（单位：元）关于月产量 " + X
                 + "（单位：台）满足函数：")
            eqc(_pw(["400" + X + "−" + _frac("1", "2") + X + "<sup>2</sup>，0≤" + X
                     + "≤400，",
                     "80&nbsp;000，" + X + "&gt;400．"], lead="<i>R</i>="))
            continue
        if i == 19:
            item("（1）将利润 <i>P</i>（单位：元）表示为月产量 " + X + " 的函数；")
            continue
        if i == 20:
            item("（2）当月产量为何值时，公司所获利润最大？最大利润为多少元？"
                 "（总收入=总成本+利润）")
            continue
        if i == 21:
            h3("综合运用")
            continue    # 第 7 题分段函数的第一个碎片，正文在块 22 重写
        if i == 23:
            continue    # 第 7 题分段函数的第二个碎片
        if i == 22:
            raw('<p class="sub">7. 已知函数 %s 求 %s(1)，%s(−3)，%s(<i>a</i>+1) 的值．</p>'
                % (_pw([X + "(" + X + "+4)，" + X + "≥0，",
                        X + "(" + X + "−4)，" + X + "&lt;0，"], lead=F + "(" + X + ")="),
                   F, F, F))
            continue
        if i == 24:
            item("8. 证明：")
            continue
        if i == 25:
            item("（1）若 " + F + "(" + X + ")=<i>a</i>" + X + "+<i>b</i>，则 " + F
                 + "(" + _frac(X + "<sub>1</sub>+" + X + "<sub>2</sub>", "2") + ")="
                 + _frac(F + "(" + X + "<sub>1</sub>)+" + F + "(" + X + "<sub>2</sub>)",
                        "2") + "；")
            continue
        if i == 26:
            continue    # （1）那条分数线的矢量
        if i == 27:
            item("（2）若 " + G + "(" + X + ")=" + X + "<sup>2</sup>+<i>a</i>" + X
                 + "+<i>b</i>，则 " + G + "("
                 + _frac(X + "<sub>1</sub>+" + X + "<sub>2</sub>", "2") + ")≤"
                 + _frac(G + "(" + X + "<sub>1</sub>)+" + G + "(" + X + "<sub>2</sub>)",
                        "2") + "．")
            continue
        if i == 28:
            item("9.（1）已知奇函数 " + F + "(" + X + ") 在［<i>a</i>，<i>b</i>］上单调"
                 "递减，那么它在［−<i>b</i>，−<i>a</i>］上单调递增还是单调递减？")
            continue
        if i == 29:
            item("（2）已知偶函数 " + G + "(" + X + ") 在［<i>a</i>，<i>b</i>］上单调"
                 "递减，那么它在［−<i>b</i>，−<i>a</i>］上单调递增还是单调递减？")
            continue
        if i == 30:
            item("10. 某地区上年度电价为 0.8 元/（kW·h），年用电量为 <i>a</i> kW·h，"
                 "本年度计划将电价下降到 0.55 元/（kW·h）至 0.75 元/（kW·h）之间，而"
                 "用户期望电价为 0.4 元/（kW·h）．经测算，下调电价后新增用电量和实际电价"
                 "与用户的期望电价的差成反比（比例系数为 <i>k</i>）．该地区的电力成本价为 "
                 "0.3 元/（kW·h）．")
            continue
        if i == 31:
            item("（1）写出本年度电价下调后电力部门的收益 " + Y + "（单位：元）关于实际"
                 "电价 " + X + "（单位：元/（kW·h））的函数解析式；（收益=实际电量×"
                 "（实际电价−成本价））")
            continue
        if i == 32:
            continue    # 块 31 被版心切开的后半句，已并进上一条
        if i == 33:
            item("（2）设 <i>k</i>=0.2<i>a</i>，当电价最低定为多少时，仍可保证电力部门的"
                 "收益比上年至少增长 20%？")
            continue

        # ---------- 拓广探索 ----------
        if i == 34:
            h3("拓广探索")
            item("11. 经济学家在研究供求关系时，一般用纵轴表示产品价格（自变量），而用"
                 "横轴来表示产品数量（因变量）．下列供求曲线，哪条表示厂商希望的供应曲线，"
                 "哪条表示客户希望的需求曲线？为什么？")
            raw(_q11_3())
            continue
        if i in (35, 36, 37, 38, 39, 40):
            continue
        if i == 41:
            item("12. 试讨论函数 " + Y + "=" + X + "−" + _frac("1", X)
                 + " 的定义域、单调性、奇偶性，并画出函数图象．")
            continue
        if i == 42:
            raw('<div class="figside"><figure class="fig"><img src="%s" alt="">'
                '</figure><p class="figcap">（第 13 题）</p></div>'
                % _crop(109, (399, 66, 512, 194), "s3q13.png", pad=2))
            item("13. 如图，△<i>OAB</i> 是边长为 2 的正三角形，记△<i>OAB</i> 位于直线 "
                 + X + "=<i>t</i>（<i>t</i>&gt;0）左侧的图形的面积为 " + F + "(<i>t</i>)．"
                 "试求函数 " + Y + "=" + F + "(<i>t</i>) 的解析式，并画出函数 " + Y + "="
                 + F + "(<i>t</i>) 的图象．")
            continue
        if i == 43:
            item("14. 某商场经营一批进价为 30 元/件的商品，在市场试销中发现，此商品的"
                 "销售单价 " + X + "（单位：元）与日销售量 " + Y + "（单位：件）之间有"
                 "如下表所示的关系．")
            continue
        if i == 44:
            raw(_tab14_3())
            continue
        if i in (45, 46, 47):
            continue    # 第 13 题的图已在块 42 处理；块 46 是量表的矢量框；（第 13 题）已作 figcap
        if i == 48:
            item("（1）根据表中提供的数据描出实数对（" + X + "，" + Y + "）的对应点，"
                 "根据画出的点猜想 " + Y + " 与 " + X + " 之间的函数关系，并写出一个函数"
                 "解析式；")
            continue
        if i == 49:
            item("（2）设经营此商品的日销售利润为 <i>P</i>（单位：元），根据上述关系，"
                 "写出 <i>P</i> 关于 " + X + " 的函数解析式，并求销售单价为多少元时，"
                 "才能获得最大日销售利润．")
            continue

        out.append(b)

    return out


def _sum7(blocks):
    """第七章「小结 + 复习参考题 7」（书内页 100–102）。

    坏法：
    ① 两个小标题（一、本章知识结构／二、回顾与思考）与三个分组标题在文本层一个字都没有，
       按原页补写；
    ② 三幅框图（p100 的知识结构、p101 的「类比·特殊化」竖链、p101 的「复数三角形式与
       平面向量、三角函数的联系」横排）是纯矢量，文本层只剩 `ܭ ᄊ` 这类乱码，只能裁图；
       p100 那幅的 bbox 下沿 250.5 已经贴到「二、回顾与思考」的顶边，按 249 收；
    ③ 块 4 把「这些联系可以用以下框图表示：」与「请你带着下面的问题，复习一下全章内容吧！」
       串成一块，中间夹着两幅图，拆开重排；
    ④ 题面里的 5/(i−2)、1/z̄、向量 OA 与 OB、2/3<m<1、z 与 z̄ 的共轭记号全部残缺，
       选择题的（Ａ）(B)(C)(D) 与下一题的题号还被粘在同一块里，全部按原页手写；
    ⑤ 块 22、31、33 只是向量箭头与栏目标志的矢量碎片，不单独画。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def sub(h):
        raw('<p class="sub" style="padding-left:2em">%s</p>' % h)

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def grp(t):
        out.append({"kind": "h3", "text": t})

    def fig(page, rect, name):
        raw('<figure class="fig"><img src="%s" alt=""></figure>'
            % _crop(page, rect, name, pad=3))

    F = _frac
    sq = _sq
    I = "<i>i</i>"
    Z = "<i>z</i>"
    Z1 = "<i>z</i><sub>1</sub>"
    Z2 = "<i>z</i><sub>2</sub>"
    ZB = '<span style="text-decoration:overline"><i>z</i></span>'
    LB = "<i>λ</i>"
    TH = "<i>θ</i>"
    fill = '<span class="fill"></span>'
    oa = _v("O", "A")
    ob = _v("O", "B")
    ba = _v("B", "A")
    oz = _v("O", "Z")
    oz1 = '<span class="vec"><i>O</i><i>Z</i></span><sub>1</sub>'

    for i, b in enumerate(blocks):
        k = b["kind"]
        if k == "h1":
            continue

        # ── 一、本章知识结构 ────────────────────────────────────────────
        if i == 0:
            h2("一、本章知识结构")
            fig(100, (116.5, 146.3, 483.1, 245.0), "s7a.png")
            continue

        # ── 二、回顾与思考 ──────────────────────────────────────────────
        if i == 1:
            h2("二、回顾与思考")
            para("本章我们通过解方程引入了复数，进而研究了复数的表示和运算，以及它们的"
                 "几何意义，将实数系扩充成复数系．")
            continue
        if i == 2:
            para("在数学史上，从古希腊丢番图时代人们求一元二次方程的解时发现复数问题开始，"
                 "到意大利数学家卡尔达诺在他 1545 年出版的《大术》中，在求解一元三次方程"
                 "过程中无法回避虚数问题，再到 18 世纪末韦塞尔给出复数的几何表示，人们才"
                 "开始接受复数，这是一个漫长而曲折的过程，其中充满着数学家的想象力、创造力，"
                 "表现了数学家不屈不挠、精益求精的精神．我们看到，人们是在解决纯粹的数学"
                 "问题的过程中发现复数的，但它现在在流体力学、信号分析等学科中得到了广泛的"
                 "应用．1843 年，英国数学家哈密顿在复数基础上构造了四元数，从而导致了物理学"
                 "中著名的麦克斯韦方程的建立，显示了人类理性思维的强大作用．")
            continue
        if i == 3:
            para("复数本质上是一对有序实数，因此复数与复平面内的点是一一对应的，与复平面内"
                 "以原点为起点的向量也是一一对应的，由复数的向量表示可以进一步得到复数的"
                 "三角形式．因此，复数的代数形式、三角形式都具有明显的几何意义．从复数的"
                 "运算看，复数代数形式的加、减运算的几何意义，就是相应平面向量的加减运算；"
                 "复数的乘、除运算的几何意义，就是平面向量的旋转、伸缩．本章强调数与形的"
                 "结合，学习时应注意把握数形结合的思想方法．")
            continue
        if i == 4:
            para("学习本章时，应注意复数与实数、有理数的联系，复数及其代数形式的加法、减法、"
                 "乘法运算与多项式及其加法、减法、乘法运算的联系，应注意复数及其代数形式的"
                 "加、减运算与平面向量及其加、减运算的联系，还应关注复数的三角表示以及复数的"
                 "乘、除运算与平面向量、三角函数的联系．这些联系可以用以下框图表示：")
            continue
        if i == 5:
            fig(101, (137.0, 87.0, 436.4, 227.0), "s7b.png")
            continue
        if i == 6:
            fig(101, (148.0, 243.1, 446.6, 279.8), "s7c.png")
            para("请你带着下面的问题，复习一下全章内容吧！")
            continue

        if i == 7:
            item("1. 收集一些从实数系扩充到复数系的数学史料，并对“整数—有理数—实数—"
                 "复数”的数系扩充过程进行整理．")
            continue
        if i == 8:
            item("2. 学习复数应联系实数，注意到复数事实上是一对有序实数，请比较实数、虚数、"
                 "纯虚数、复数之间的区别和联系，比较实数和复数的几何意义的区别．")
            continue
        if i == 9:
            item("3. 你对复数四则运算法则规定的合理性，以及复数代数形式的加、减运算与向量的"
                 "加、减运算的一致性有什么体会？")
            continue
        if i == 10:
            item("4. 什么是复数的三角形式？它与复数的几何意义之间有什么联系？复数的代数形式"
                 "与三角形式之间有什么关系？")
            continue
        if i == 11:
            item("5. 复数乘、除运算的几何意义是什么？")
            continue
        if i == 12:
            item("6. 比较复数乘、除运算的代数表示与三角表示，体会复数的三角表示给乘、除运算"
                 "带来的便利．")
            continue

        # ── 复习参考题 7 · 复习巩固 ─────────────────────────────────────
        if i == 13:
            raw('<h1 class="sec mid">复习参考题 7</h1>')
            grp("复习巩固")
            continue
        if i == 14:
            item("1. 选择题")
            continue
        if i == 15:
            sub("（1）复数 <i>a</i>+<i>bi</i> 与 <i>c</i>+<i>di</i> 的积是实数的充要条件是"
                "（　　）．")
            sub("（Ａ）<i>ad</i>+<i>bc</i>=0　　　（Ｂ）<i>ac</i>+<i>bd</i>=0　　　"
                "（Ｃ）<i>ac</i>=<i>bd</i>　　　（Ｄ）<i>ad</i>=<i>bc</i>")
            continue
        if i == 16:
            sub("（2）复数 " + F("5", I + "−2") + " 的共轭复数是（　　）．")
            sub("（Ａ）" + I + "+2　　　（Ｂ）" + I + "−2　　　（Ｃ）−2−" + I
                + "　　　（Ｄ）2−" + I)
            continue
        if i == 17:
            sub("（3）当 " + F("2", "3") + "&lt;<i>m</i>&lt;1 时，复数 <i>m</i>(3+" + I
                + ")−(2+" + I + ") 在复平面内对应的点位于（　　）．")
            sub("（Ａ）第一象限　　　（Ｂ）第二象限　　　（Ｃ）第三象限　　　（Ｄ）第四象限")
            continue
        if i == 18:
            sub("<sup>*</sup>（4）复数 sin 40°−" + I + "cos 40° 的辐角主值是（　　）．")
            sub("（Ａ）40°　　　（Ｂ）140°　　　（Ｃ）220°　　　（Ｄ）310°")
            continue
        if i == 19:
            item("2. 填空题")
            sub("（1）若复数 " + Z + " 的模为 5，虚部为 −4，则复数 " + Z + "="
                + fill + "．")
            continue
        if i == 20:
            sub("（2）已知复数 " + Z + "=1−2" + I + "，那么 " + F("1", ZB) + "="
                + fill + "．")
            continue
        if i == 21:
            sub("（3）复数 −1+" + I + " 与 3−4" + I + " 对应的向量分别为 " + oa
                + " 与 " + ob + "，则向量 " + ba + " 对应的复数为" + fill + "．")
            continue
        if i == 22:
            continue    # 向量箭头的矢量碎片
        if i == 23:
            sub("<sup>*</sup>（4）如果向量 " + oz + " 对应复数 4" + I + "，" + oz
                + " 绕点 <i>O</i> 按逆时针方向旋转 45° 后再把模变为原来的 " + sq("2")
                + " 倍得到向量 " + oz1 + "，那么与 " + oz1 + " 对应的复数是" + fill
                + "（用代数形式表示）．")
            continue
        if i == 24:
            item("3. 求证：" + Z + "·" + ZB + "=" + _m(Z) + "²="
                 + _m(ZB) + "²．")
            continue
        if i == 25:
            item("4. 已知复数 " + Z + " 与 (" + Z + "+2)²−8" + I
                 + " 都是纯虚数，求 " + Z + "．")
            continue
        if i == 26:
            item("5. 在复数集 <b>C</b> 中解下列方程：")
            continue
        if i == 27:
            sub("（1）4<i>x</i><sup>2</sup>+9=0；　　　（2）(<i>x</i>−3)(<i>x</i>−5)"
                "+2=0．")
            continue

        # ── 综合运用 ────────────────────────────────────────────────────
        if i == 28:
            grp("综合运用")
            item("6. 已知 " + Z1 + "=5+10" + I + "，" + Z2 + "=3−4" + I + "，" + F("1", Z)
                 + "=" + F("1", Z1) + "+" + F("1", Z2) + "，求 " + Z + "．")
            continue
        if i == 29:
            item("7. 已知 (1+2" + I + ")" + ZB + "=4+3" + I + "，求 " + Z + " 及 "
                 + F(Z, ZB) + "．")
            continue
        if i == 30:
            item("8.（1）求 " + I + "<sup>1</sup>，" + I + "<sup>2</sup>，" + I
                 + "<sup>3</sup>，" + I + "<sup>4</sup>，" + I + "<sup>5</sup>，" + I
                 + "<sup>6</sup>，" + I + "<sup>7</sup>，" + I + "<sup>8</sup> 的值；")
            continue
        if i == 31:
            continue    # 栏目标志的矢量碎片
        if i == 32:
            sub("（2）由（1）推测 " + I + "<sup>n</sup>（<i>n</i>∈<b>N</b><sup>*</sup>）"
                "的值有什么变化规律，并把这个规律用式子表示出来．")
            continue
        if i == 33:
            continue    # 栏目标志的矢量碎片

        # ── 拓广探索 ────────────────────────────────────────────────────
        if i == 34:
            grp("拓广探索")
            item("9. 已知复数 " + Z1 + "=<i>m</i>+(4−<i>m</i><sup>2</sup>)" + I
                 + "（<i>m</i>∈<b>R</b>），" + Z2 + "=2cos " + TH + "+(" + LB + "+3sin "
                 + TH + ")" + I + "（" + LB + "，" + TH + "∈<b>R</b>），并且 " + Z1
                 + "=" + Z2 + "，求 " + LB + " 的取值范围．")
            continue
        if i == 35:
            item("<sup>*</sup>10. 在复平面（原点为 <i>O</i>）的上半平面内有一个菱形 "
                 "<i>OABC</i>，∠<i>AOC</i>=120°，点 <i>A</i> 所对应的复数是 2+" + I
                 + "，求另外两个顶点 <i>B</i>，<i>C</i> 所对应的复数．")
            continue

        out.append(b)

    return out


def _itx(html):
    """把正文里的字母标记（A、ABCD、A′B′C′D′、O′O 这种）包成数学体斜体。

    教材里点、棱、面一律用斜体字母；PDF 抽出来是直立 ASCII，靠这一处统一补。
    只认「大写字母开头、后接大写/撇/下角标」的串，且两端不能是小写字母——(polyhedron)、
    Venn 这类英文词不会被动到。
    """
    import re

    pat = re.compile(r"(?<![A-Za-z′])([A-Z][A-Z′₀-₉0-9]{0,15})(?![A-Za-z])")
    out = []
    for part in re.split(r"(<[^>]+>)", html):
        if not part:
            continue
        if part.startswith("<"):
            out.append(part)
        else:
            out.append(pat.sub(r"<i>\1</i>", part))
    return "".join(out)


# 8.1 的英文括注在 PDF 里没有空格（solidofrotation、circulartruncatedcone…），
# en_fix 的词表切不动这些专名，逐条给对照。
_EN81 = {
    "solidofrotation": "solid of rotation",
    "frustumofapyramid": "frustum of a pyramid",
    "circularcylinder": "circular cylinder",
    "circularcone": "circular cone",
    "circulartruncatedcone": "circular truncated cone",
    "truncatedcone": "truncated cone",
}

# 图号印在不可解码字形上、整段丢字的四处，按教材原句补回
_FIX81 = {
    18: [("如中的棱柱", "如图8.1-5中的棱柱")],
    34: [("如中的棱台", "如图8.1-8中的棱台")],
    55: [("如中的奶粉罐", "如图8.1-1中的奶粉罐")],
    60: [("如中的圆锥", "如图8.1-11中的圆锥")],
    146: [("以ABCD的一边", "以□ABCD 的一边")],
}


def _n81(t):
    """正文规整：英文括注补空格、全角数字转半角、六点省略号合一个省略号、
    判断题的「（　　）」留住空位（别被 fillify 变成一个长下划线）。"""
    import re

    for a, b in _EN81.items():
        t = t.replace(a, b)
    t = t.replace("......", "……").replace(".....", "……").replace("....", "…")
    t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    t = re.sub(r"（[ \u3000]{2,}）", "（\u3000\u3000）", t)
    # 教材里的 A′B′C′D′ 抽出来常常带个空格（「F ′」），合回去
    t = re.sub(r"\s+′", "′", t)
    # 平行四边形符号在 PDF 里是不可解码字形（私用区 \ue0b4），按教材原形补回
    t = t.replace("\ue0b4", "▱")
    return t


def _reshape_81(blocks):
    """8.1 基本立体图形（书内页 104–113）：整节手写整形。

    这一节是全书图最多的一节，坏法集中在四处：

    - 图几乎都是「照片/渲染图 + 顶点标注线框图」两件一组共用一条图注（图 8.1-5/7/8/10/11/12/13/15），
      抽取把两件拆成两个 figure，有的连其中一件的 bbox 都没认出来（图 8.1-6 四个小图只认出两个）。
      统一改成「按原页整带矩形裁一张」：上下沿卡到图注/（1）（2）标签行之上，横带横跨版心，
      由 `_crop` 自己收白边，宽度按裁出来的实际像素回算——不靠 bbox 猜图在哪、也不把图放大。
    - 四处图号引用整段丢字（「如中的棱柱/棱台/奶粉罐/圆锥」），是图号印在不可解码字形上，
      按教材原句补回 8.1-5 / 8.1-8 / 8.1-1 / 8.1-11。
    - `1.棱柱`…`8.简单组合体` 八个三级标题在文本层是 item（「１．棱柱」），按二级标题排。
    - 练习/习题里的（第N题）图注与（1）（2）标签跟图一起裁进图里，不再单独排字；
      正文图（图 8.1-x）的图注仍是可选中文本，图号闸门照旧数得到。
      习题页的整块绿色虚线框也一起裁进来——裁的时候横带卡在框内，不把虚线带进图里。
    """
    import re

    from PIL import Image

    B = blocks
    out = []
    NB = "&nbsp;"

    def raw_text(i):
        t = B[i]["text"]
        for a, b in _FIX81.get(i, ()):
            t = t.replace(a, b)
        return _n81(t)

    def txt(i):
        return _itx(fillify(en_fix(esc(raw_text(i)))))

    def para(i):
        out.append("<p>%s</p>" % txt(i))

    def sub(i):
        out.append('<p class="sub">%s</p>' % txt(i))

    def note(i):
        out.append('<aside class="note"><b>想一想</b>%s</aside>' % txt(i))

    def ex(i):
        t = raw_text(i)
        m = EXAMPLE_RE.match(t)
        if m:
            out.append('<div class="example"><p><span class="no">%s</span>'
                       '<span class="stem">%s</span></p></div>'
                       % (esc(m.group(1)), _itx(fillify(en_fix(esc(m.group(2)))))))
        else:
            out.append('<div class="example"><p>%s</p></div>' % txt(i))

    def sol(i):
        t = raw_text(i)
        m = SOL_RE.match(t)
        if m:
            out.append('<p class="sol"><span class="lead">%s：</span>%s</p>'
                       % (esc(m.group(1)), _itx(fillify(en_fix(esc(m.group(2)))))))
        else:
            out.append('<p class="sol">%s</p>' % txt(i))

    def hh(t):
        out.append('<h2 class="sub">%s</h2>' % t)

    def cap(t):
        out.append('<p class="figcap">%s</p>' % t)

    def crop(page, x0, y0, x1, y1, name):
        return _crop(page, (x0, y0, x1, y1), name, pad=3)

    def wof(src, cap_px=810):
        # 裁图是 3 倍分辨率；教材正文 10.5pt → 17px，即 1.62 px/pt
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def band(page, x0, y0, x1, y1, name, cap_text=None, labels=None):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src)))
        if labels:
            out.append('<p class="figcap">%s</p>' % labels)
        if cap_text:
            cap(cap_text)

    def box(i, inner):
        tag = B[i].get("tag") or "探究"
        cls = BOX_CLS.get(tag, "think")
        out.append('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))
        out.extend(inner)
        out.append("</div>")

    def box_para(i, j=0):
        return "<p>%s</p>" % _itx(fillify(en_fix(esc(_n81(B[i]["inner"][j]["text"])))))

    def drill():
        out.append('<div class="drill"><h2>练习</h2></div>')

    # ── 正文 p104–p111 ───────────────────────────────────────────────────────
    note(0)
    para(2)
    src = crop(104, 60, 352, 545, 542, "s81-1.png")
    box(3, [box_para(3),
            '<figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.1-1"></figure>'
            % (src, wof(src))])
    cap("图 8.1-1")

    for i in (4, 5, 6):
        para(i)

    src_a = crop(105, 165, 101, 310, 213, "s81-2.png")
    src_b = crop(105, 325, 101, 430, 213, "s81-3.png")
    out.append('<div class="figrow nat">'
               '<div><figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.1-2"></figure>'
               '<p class="figcap">图 8.1-2</p></div>'
               '<div><figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.1-3"></figure>'
               '<p class="figcap">图 8.1-3</p></div></div>'
               % (src_a, wof(src_a, 380), src_b, wof(src_b, 380)))

    for i in (11, 12):
        para(i)

    hh("1. 棱柱")
    src = crop(105, 60, 497, 545, 582, "s81-4.png")
    box(14, [box_para(14),
             '<figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.1-4"></figure>'
             % (src, wof(src)),
             '<p class="figcap">图 8.1-4</p>'])

    for i in (15, 16):
        para(i)

    band(106, 60, 44, 545, 165, "s81-5.png", "图 8.1-5")
    para(18)
    para(19)

    band(106, 60, 357, 545, 428, "s81-6.png", None,
         "（1）%s（2）%s（3）%s（4）" % (NB * 5, NB * 5, NB * 5))
    cap("图 8.1-6")

    hh("2. 棱锥")
    para(24)
    para(25)
    band(106, 60, 640, 545, 733, "s81-7.png", "图 8.1-7")
    para(28)

    hh("3. 棱台")
    para(30)
    note(31)
    band(107, 60, 296, 545, 417, "s81-8.png", "图 8.1-8")
    para(34)

    ex(35)
    sol(36)
    band(107, 60, 592, 545, 693, "s81-9.png", "图 8.1-9")

    drill()
    sub(39)
    band(108, 60, 126, 545, 232, "s81-p1.png", None, "（第 1 题）")
    for i in (44, 45, 46, 47):
        sub(i)
    para(48)
    sub(49)
    sub(50)

    hh("4. 圆柱")
    para(52)
    band(108, 60, 542, 545, 661, "s81-10.png", "图 8.1-10")
    para(55)

    hh("5. 圆锥")
    para(57)
    band(109, 60, 148, 384, 269, "s81-11.png", "图 8.1-11")
    note(59)
    para(60)

    hh("6. 圆台")
    para(62)
    band(109, 60, 406, 545, 514, "s81-12.png", "图 8.1-12")
    para(65)
    box(66, [box_para(66)])

    hh("7. 球")
    para(68)
    band(110, 60, 82, 545, 182, "s81-13.png", "图 8.1-13")
    para(71)
    box(72, [box_para(72)])

    hh("8. 简单组合体")
    para(74)
    band(110, 60, 421, 545, 532, "s81-14.png", None,
         "（1）%s（2）%s（3）%s（4）" % (NB * 6, NB * 6, NB * 7))
    cap("图 8.1-14")
    para(79)
    note(80)
    ex(81)
    sol(82)
    band(111, 60, 92, 545, 231, "s81-15.png", None, "%s（1）%s（2）" % (NB * 2, NB * 10))
    cap("图 8.1-15")
    para(86)

    drill()
    sub(87)
    band(111, 60, 414, 545, 514, "s81-p2.png", None, "（第 1 题）")
    sub(92)
    band(111, 60, 562, 340, 680, "s81-p3.png", None, "（第 2 题）")
    band(111, 345, 548, 474, 652, "s81-p4.png", None, "（第 3 题）")
    sub(99)
    sub(100)

    # ── 习题 8.1 p112–p113 ─────────────────────────────────────────────────
    # 横带卡在绿色虚线框内（72–524），题注一律自己排、不裁进图里：
    # 教材这两页（1）（2）标签行和（第N题）题注行挨得极近，裁到题注就会带进下一题的文字。
    out.append('<h1 class="sec mid">习题 8.1</h1>')
    out.append('<p class="grp">复习巩固</p>')
    sub(103)
    band(112, 418, 105, 526, 196, "s81-x1.png", None, "（第 1 题）")
    sub(104)
    band(112, 78, 196, 440, 412, "s81-x2.png", None, "（第 2 题）")
    sub(115)
    band(112, 78, 454, 524, 533, "s81-x3.png", None, "（第 3 题）")
    sub(119)
    band(112, 78, 570, 290, 675, "s81-x4.png", None, "（第 4 题）")
    sub(124)
    band(112, 300, 655, 526, 764, "s81-x5.png", None, "（第 5 题）")

    out.append('<p class="grp">综合运用</p>')
    for i in (130, 131, 132, 133, 134):
        sub(i)
    sub(135)
    band(113, 78, 210, 524, 373, "s81-x7.png", None, "（第 7 题）")
    sub(142)
    band(113, 80, 437, 330, 522, "s81-x8.png", None, "（第 8 题）")
    band(113, 340, 437, 474, 522, "s81-x9.png", None, "（第 9 题）")
    para(146)

    out.append('<p class="grp">拓广探索</p>')
    for i in (148, 149, 150):
        sub(i)
    # reshape 的返回值是块列表，这里整节已排成一段 HTML，装成一个 raw 块交给 render
    return [{"kind": "raw", "html": "\n".join(out)}]


def _n82(t):
    """8.2 的文本规整：空括号占位、全角数字、六点省略号。"""
    import re

    t = t.replace("......", "……").replace(".....", "……")
    t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    t = t.replace("（）", "（\u3000\u3000）")
    t = re.sub(r"（[ \u3000]{2,}）", "（\u3000\u3000）", t)
    t = re.sub(r"\s+′", "′", t)
    t = t.replace("\ue0b4", "▱")
    # 汉字之间残留的单个 ASCII 空格是抽字留下的（「利用 这种画法」），不是排版空格
    t = re.sub(r"(?<=[\u4e00-\u9fa5]) (?=[\u4e00-\u9fa5])", "", t)
    return t


def _reshape_82(blocks):
    """8.2 立体图形的直观图（书内页 114–120）。

    这一节是「画法步骤」节：例 1–例 4 都是「例 → 画法（1）（2）（3）」的行文，
    例 2/例 4 还多一层「分析」。文本层里 `画法：`、`分析：` 与后面的编号混在同一块，
    例 1 的第（2）步更是把「（1）（2）（3）」三个图注标签和正文粘在一块，
    所以这里按块手排：标签自己排、题注自己排，图按原页整带裁（同 8.1 的做法）。

    另有两处结构性偏差：
    - 图 8.2-2 是右栏绕排的小图（文本框让位给它），用 `.figside.fit`。
    - 8.2 结尾那篇「画法几何与蒙日」是阅读材料（p119–120），按 6.x/7.x 的惯例不进节页，
      本节到习题 8.2 为止。
    """
    import re

    from PIL import Image

    B = blocks
    out = []
    NB = "&nbsp;"

    def raw(i):
        return _n82(B[i]["text"])

    def esc82(s):
        h = esc(_n82(s))
        # 竖式分式连同左边的等号、右边的点名（B′C′=½BC）在行末会被拆开，
        # 拆出来就是「B′C′=」结尾、「½」开头这种断法，按教材的排法整段钉住
        # （.nb = white-space:nowrap），换行点落到前面的「，」
        FR = (r'(<span class="frac"><span class="fn">[^<]{1,4}</span>'
              r'<span class="fd">[^<]{1,4}</span></span>)')
        h = re.sub(r'([A-Z][A-Z′]{0,3}=)' + FR + r'([A-Z]{1,3})',
                   r'<span class="nb">\1\2\3</span>', h)
        h = re.sub(FR + r'([A-Z]{1,3})', r'<span class="nb">\1\2</span>', h)
        return _itx(fillify(en_fix(h)))

    def para(i):
        out.append("<p>%s</p>" % esc82(B[i]["text"]))

    def sub(i):
        out.append('<p class="sub">%s</p>' % esc82(B[i]["text"]))

    def lead(i, word):
        """「画法：」「分析：」这类带冒号的引导句：冒号前缀加粗，后面照排。"""
        t = raw(i)
        if t.startswith(word):
            t = t[len(word):]
        out.append('<p class="sol"><span class="lead">%s</span>%s</p>' % (word, esc82(t)))

    def step(i, cut=None):
        """步骤段落；cut 给了就把块首那段图注标签切掉。"""
        t = raw(i)
        if cut:
            k = t.find(cut)
            if k > 0:
                t = t[k:]
        out.append('<p class="sub">%s</p>' % esc82(t))

    def ex(i):
        t = raw(i)
        m = EXAMPLE_RE.match(t)
        if m:
            out.append('<div class="example"><p><span class="no">%s</span>'
                       '<span class="stem">%s</span></p></div>'
                       % (esc(m.group(1)), esc82(m.group(2))))
        else:
            out.append('<div class="example"><p>%s</p></div>' % esc82(t))

    def cap(t):
        out.append('<p class="figcap">%s</p>' % t)

    def labels(s):
        cap(s)

    def note(i):
        out.append('<aside class="note"><b>想一想</b>%s</aside>' % esc82(B[i]["text"]))

    def aside(i):
        out.append('<aside class="tip">%s</aside>' % esc82(B[i]["text"]))

    def crop(page, x0, y0, x1, y1, name):
        return _crop(page, (x0, y0, x1, y1), name, pad=3)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def band(page, x0, y0, x1, y1, name, cap_text=None, lab=None):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src)))
        if lab:
            labels(lab)
        if cap_text:
            cap(cap_text)

    def side(page, x0, y0, x1, y1, name, cap_text):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                   '<p class="figcap">%s</p></div>' % (src, wof(src, 300), cap_text))

    def box(i, inner):
        cls = BOX_CLS.get(B[i].get("tag") or "观察", "observe")
        out.append('<div class="box %s"><div class="tag">%s</div>' % (cls, B[i].get("tag") or "观察"))
        out.extend(inner)
        out.append("</div>")

    def drill():
        out.append('<div class="drill"><h2>练习</h2></div>')

    # ── p114 导语 ─────────────────────────────────────────────────────────
    for i in (1, 2, 3):
        para(i)

    src1 = crop(114, 148, 456, 458, 562, "s82-1.png")
    box(4, ["<p>%s</p>" % esc82(B[4]["inner"][0]["text"]),
            '<figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.2-1"></figure>'
            % (src1, wof(src1)),
            '<p class="figcap">图 8.2-1</p>'])

    # 第 5 块与第 6 块内层是同一段的上下两半（教材在这里被蓝色说明框劈开），合回一段
    out.append("<p>%s%s</p>" % (esc82(B[5]["text"]), esc82(B[6]["inner"][0]["text"])))
    side(114, 400, 606, 540, 686, "s82-2.png", "图 8.2-2")
    para(9)

    for i in (10, 11, 12):
        sub(i)
    out.append('<p class="nj">%s</p>' % esc82(B[13]["text"]))

    band(115, 168, 246, 414, 330, "s82-3.png", "图 8.2-3")

    ex(16)
    lead(17, "画法：")
    band(115, 110, 456, 472, 566, "s82-4.png", None, "（1）%s（2）%s（3）" % (NB * 4, NB * 5))
    cap("图 8.2-4")
    step(22, "（2）在图")
    note(23)
    step(24)

    # ── p116 ──────────────────────────────────────────────────────────────
    para(25)
    band(116, 155, 118, 292, 214, "s82-5.png", "图 8.2-5")
    aside(27)

    drill()
    for i in (29, 30, 31, 32, 33, 34):
        sub(i)
    # 块 35、36 是教材同一行的两列小题（「（1）矩形；」x81、「（2）平行四边形；」另一列；
    # 「（3）正三角形；」x81、「（4）正五边形．」x217）。块 35 的列距是一串 ASCII 空格
    # （HTML 里会被折叠成一个），块 36 的列距抽字时整段丢了，统一补成 4 个全角空格。
    for i in (35, 36):
        t = re.sub(r"[ \u3000]{2,}", "\u3000" * 4, B[i]["text"])
        if "（4）" in t and "（4）" not in t[:6]:
            t = t.replace("；（4）", "；" + "\u3000" * 4 + "（4）")
        out.append('<p class="sub">%s</p>' % esc82(t))

    para(37)

    ex(38)
    lead(39, "分析：")
    lead(40, "画法：")
    band(117, 55, 56, 368, 168, "s82-6.png", "图 8.2-6")
    aside(44)
    step(41)
    step(45)
    step(46)

    ex(47)
    lead(48, "画法：")
    band(117, 188, 355, 408, 476, "s82-7.png", "图 8.2-7")
    for i in (51, 52, 53):
        step(i)
    para(54)
    src8 = crop(117, 126, 661, 218, 740, "s82-8.png")
    src9 = crop(117, 273, 661, 458, 740, "s82-9.png")
    out.append('<div class="figrow nat">'
               '<div><figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.2-8"></figure>'
               '<p class="figcap">图 8.2-8</p></div>'
               '<div><figure class="fig"><img src="%s" style="width:%dpx" alt="图 8.2-9"></figure>'
               '<p class="figcap">图 8.2-9</p></div></div>'
               % (src8, wof(src8, 300), src9, wof(src9, 460)))

    # ── p118 ──────────────────────────────────────────────────────────────
    para(59)
    ex(60)
    lead(61, "分析：")
    lead(62, "画法：")
    band(118, 168, 264, 436, 405, "s82-10.png", "图 8.2-10")

    drill()
    for i in (66, 67, 68):
        sub(i)

    # ── 习题 8.2（p118 尾 — p119 中，横带卡在绿色虚线框内）────────────────
    out.append('<h1 class="sec mid">习题 8.2</h1>')
    out.append('<p class="grp">复习巩固</p>')
    for i in (71, 72, 73, 74, 75, 76, 77, 78, 79, 80):
        sub(i)
    out.append('<p class="grp">综合运用</p>')
    for i in (82, 83):
        sub(i)
    sub(84)
    band(119, 385, 195, 517, 356, "s82-x7.png", None, "（第 7 题）")
    out.append('<p class="grp">拓广探索</p>')
    out.append('<p class="sub">%s</p>' % esc82(B[86]["text"].replace("（第7题）", "")))
    return [{"kind": "raw", "html": "\n".join(out)}]


def _n83(t):
    """8.3 的文本规整：与 8.2 同口径（全角数字、括号占位、私用区符号、汉字间空格）。"""
    import re

    t = t.replace("......", "……").replace(".....", "……")
    t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    t = t.replace("（）", "（\u3000\u3000）")
    t = re.sub(r"（[ \u3000]{2,}）", "（\u3000\u3000）", t)
    t = re.sub(r"\s+′", "′", t)
    t = t.replace("\ue0b4", "▱")
    t = re.sub(r"(?<=[\u4e00-\u9fa5]) (?=[\u4e00-\u9fa5])", "", t)
    return t


def _reshape_83(blocks):
    """8.3 简单几何体的表面积与体积（书内页 121–128）。

    这一节和 8.1/8.2 的差别全在式子上：
    - 正文里到处是行内式（S、h、a、r、l、R、V棱柱…），教材用方正的数学斜体印，
      文本层能读对，但一律要用 `<i>` 包；带根号的分式抽成「√34a²」这种连写，要还原成
      `_frac(_sq("3"), "4")` 再乘 a²。
    - 居中的展示式（`V棱柱=Sh．`、`V棱台=1/3h(S′+√(S′S)+S)，`）被抽进相邻段落里；
      例 2 那些两行的式子（第二行与上一行等号对齐）用 `.eqq` 两列栅格排，左列空着让等号对齐。
    - 8.3.1/8.3.2 两个小节标题是书版标题字，按 bbox 裁图（`_h2crop`，与必修一 3.1.1 同法）。
    - 「1.棱柱、棱锥、棱台的表面积」这类小节内的编号小标题在文本层与下一段粘成一块，
      按 `.h3num` 拆出来单排。
    页面到习题 8.3 为止；p128 末的「祖原理与柱体、锥体的体积」是阅读材料，按 6.x/7.x 惯例不进节页。
    """
    from PIL import Image

    out = []

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def eqq(rows):
        """两列栅格：右列以等号起头，跨行时等号自然对齐。"""
        cells = []
        for left, right in rows:
            cells.append("<span>%s</span><span>%s</span>" % (left, right))
        out.append('<div class="eqq">%s</div>' % "".join(cells))

    def h3num(h):
        out.append('<p class="h3num">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def note(h):
        out.append('<aside class="note">%s</aside>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def crop(page, x0, y0, x1, y1, name):
        return _crop(page, (x0, y0, x1, y1), name, pad=3)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def band(page, x0, y0, x1, y1, name, cap_text=None):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)

    def side(page, x0, y0, x1, y1, name, cap_text):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                   '<p class="figcap">%s</p></div>' % (src, wof(src), cap_text))

    def figrow(items):
        cells = []
        for page, x0, y0, x1, y1, name, cap_text in items:
            src = crop(page, x0, y0, x1, y1, name)
            cells.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                         '<p class="figcap">%s</p></figure>' % (src, wof(src, 400), cap_text))
        out.append('<div class="figrow nat">%s</div>' % "".join(cells))

    def IT(s):
        return "<i>%s</i>" % s

    # ── p121 ──────────────────────────────────────────────────────────────
    para("前面我们分别认识了基本立体图形的结构特征和平面表示，本节进一步认识简单几何体的"
         "表面积和体积．表面积是几何体表面的面积，它表示几何体表面的大小，体积是几何体所占"
         "空间的大小．")
    # 小节标题裁图：按原页矩形宽回算显示宽度（高度交给 aspect，不让 CSS 的 38px 定死）
    _t = _crop(121, (52, 250, 412, 293), "s83-h1.png", pad=2)
    out.append('<h2 class="sub"><img class="h2img" src="%s" style="width:%dpx;height:auto" '
               'alt="小节标题"></h2>' % (_t, int(round((412 - 52) * 1.62))))

    h3num("1.棱柱、棱锥、棱台的表面积")
    para("多面体的表面积就是围成多面体各个面的面积的和．棱柱、棱锥、棱台的表面积就是围成"
         "它们的各个面的面积的和．")

    example('<span class="no">例1</span> 如图8.3-1，四面体%s的各棱长均为%s，求它的表面积．'
            % (IT("P-ABC"), IT("a")))
    side(121, 420, 368, 532, 466, "s83-1.png", "图 8.3-1")
    sol('<span class="lead">分析：</span>因为四面体%s的四个面是全等的等边三角形，所以四面体'
        '的表面积等于其中任何一个面的面积的4倍．' % IT("P-ABC"))
    sol('<span class="lead">解：</span>因为△%s是正三角形，其边长为%s，所以%s<sub>△%s</sub>'
        '=%s%s<sup>2</sup>．' % (IT("PBC"), IT("a"), IT("S"), IT("PBC"),
                                 _frac(_sq("3"), "4"), IT("a")))
    para("因此，四面体%s的表面积" % IT("P-ABC"))
    eq("%s<sub>%s</sub>=4×%s%s<sup>2</sup>=%s%s<sup>2</sup>．"
       % (IT("S"), IT("P-ABC"), _frac(_sq("3"), "4"), IT("a"), _sq("3"), IT("a")))

    h3num("2.棱柱、棱锥、棱台的体积")
    para("我们以前已经学习了特殊的棱柱———正方体、长方体的体积公式，它们分别是")
    sub("%s<sub>正方体</sub>=%s<sup>3</sup>（%s是正方体的棱长），"
        % (IT("V"), IT("a"), IT("a")))
    sub("%s<sub>长方体</sub>=%s（%s，%s，%s分别是长方体的长、宽、高）．"
        % (IT("V"), IT("abc"), IT("a"), IT("b"), IT("c")))
    para("一般地，如果棱柱的底面积是%s，高是%s，那么这个棱柱的体积" % (IT("S"), IT("h")))
    eq("%s<sub>棱柱</sub>=%s%s．" % (IT("V"), IT("S"), IT("h")))
    note("棱柱的高是指两底面之间的距离，即从一底面上任意一点向另一个底面作垂线，这点与"
         "垂足（垂线与底面的交点）之间的距离．")
    para("如果一个棱柱和一个棱锥的底面积相等，高也相等，那么，棱柱的体积是棱锥的体积的3倍．"
         "因此，一般地，如果棱锥的底面面积为%s，高为%s，那么该棱锥的体积"
         % (IT("S"), IT("h")))
    eq("%s<sub>棱锥</sub>=%s%s%s．" % (IT("V"), _frac("1", "3"), IT("S"), IT("h")))
    note("棱锥的高是指从顶点向底面作垂线，顶点与垂足之间的距离．")

    # ── p122 ──────────────────────────────────────────────────────────────
    para("由于棱台是由棱锥截成的，因此可以利用两个棱锥的体积差，得到棱台的体积公式")
    eq("%s<sub>棱台</sub>=%s%s（%s′+%s+%s），"
       % (IT("V"), _frac("1", "3"), IT("h"), IT("S"),
          _sq(IT("S") + "′" + IT("S")), IT("S")))
    para("其中%s′，%s分别为棱台的上、下底面面积，%s为棱台的高．"
         % (IT("S"), IT("S"), IT("h")))

    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p class="nj" style="font-weight:700">观察棱柱、棱锥、棱台的体积公式</p>')
    out.append('<p class="eq">%s<sub>棱柱</sub>=%s%s，　%s<sub>棱锥</sub>=%s%s%s，　'
               '%s<sub>棱台</sub>=%s%s（%s′+%s+%s），'
               % (IT("V"), IT("S"), IT("h"),
                  IT("V"), _frac("1", "3"), IT("S"), IT("h"),
                  IT("V"), _frac("1", "3"), IT("h"),
                  IT("S"), _sq(IT("S") + "′" + IT("S")), IT("S")))
    out.append('<p>它们之间有什么关系？你能用棱柱、棱锥、棱台的结构特征来解释这种关系吗？</p>')
    out.append("</div>")

    example('<span class="no">例2</span> 如图8.3-2，一个漏斗的上面部分是一个长方体，下面'
            '部分是一个四棱锥，两部分的高都是0.5 m，公共面%s是边长为1 m的正方形，那么这个'
            '漏斗的容积是多少立方米（精确到0.01 m<sup>3</sup>）？（计算漏斗的容积时不考虑'
            '漏斗的厚度）' % IT("ABCD"))
    band(122, 140, 387, 468, 502, "s83-2.png", "图 8.3-2")
    sol('<span class="lead">分析：</span>漏斗由两个多面体组成，其容积就是两个多面体的体积和．')
    sol('<span class="lead">解：</span>由题意知')
    eqq([("%s<sub>%s</sub>" % (IT("V"), "长方体" + IT("ABCD-A′B′C′D′")), "=1×1×0.5"),
         ("", "=0.5（m<sup>3</sup>），")])
    eqq([("%s<sub>%s</sub>" % (IT("V"), "棱锥" + IT("P-ABCD")), "=%s×1×1×0.5" % _frac("1", "3")),
         ("", "=%s（m<sup>3</sup>）．" % _frac("1", "6"))])
    para("所以这个漏斗的容积")
    eqq([(IT("V"), "=%s+%s=%s" % (_frac("1", "2"), _frac("1", "6"), _frac("2", "3"))),
         ("", "≈0.67（m<sup>3</sup>）．")])

    # ── p123 练习 ─────────────────────────────────────────────────────────
    drill("练习")
    sub("1.正六棱台的上、下底面边长分别是2 cm和6 cm，侧棱长是5 cm，求它的表面积．")
    sub("2.如图是一个表面被涂上红色的棱长是4 cm的立方体，将其适当分割成棱长为1 cm的小立方体．")
    for t in ("（1）共得到多少个棱长是1 cm的小立方体？",
              "（2）三面是红色的小立方体有多少个？它们的表面积之和是多少？",
              "（3）两面是红色的小立方体有多少个？它们的表面积之和是多少？",
              "（4）一面是红色的小立方体有多少个？它们的表面积之和是多少？",
              "（5）六个面均没有颜色的小立方体有多少个？它们的表面积之和是多少？它们占有"
              "多少立方厘米的空间？"):
        sub(t)
    figrow([(123, 86, 250, 178, 345, "s83-x2.png", "（第 2 题）"),
            (123, 232, 238, 500, 345, "s83-x3.png", "（第 3 题）")])
    sub("3.某广场设置了一些石凳供大家休息，这些石凳是由正方体截去八个一样的四面体得到的．"
        "如果被截正方体的棱长是50 cm，那么石凳的体积是多少？")
    sub("4.求证：直三棱柱的任意两个侧面的面积和大于第三个侧面的面积．")

    # ── p123&nbsp;8.3.2 ────────────────────────────────────────────────────────
    _t = _crop(123, (52, 461, 420, 507), "s83-h2.png", pad=2)
    out.append('<h2 class="sub"><img class="h2img" src="%s" style="height:31px;width:auto" '
               'alt="小节标题"></h2>' % _t)

    h3num("1.圆柱、圆锥、圆台的表面积和体积")
    para("与多面体的表面积一样，圆柱、圆锥、圆台的表面积也是围成它的各个面的面积和．")
    para("利用圆柱、圆锥、圆台的展开图（图8.3-3），可以得到它们的表面积公式：")
    sub("%s<sub>圆柱</sub>=2π%s（%s+%s）（%s是底面半径，%s是母线长），"
        % (IT("S"), IT("r"), IT("r"), IT("l"), IT("r"), IT("l")))
    sub("%s<sub>圆锥</sub>=π%s（%s+%s）（%s是底面半径，%s是母线长），"
        % (IT("S"), IT("r"), IT("r"), IT("l"), IT("r"), IT("l")))
    sub("%s<sub>圆台</sub>=π（%s<sup>′2</sup>+%s<sup>2</sup>+%s′%s+%s%s）"
        "（%s′，%s分别是上、下底面半径，%s是母线长）．"
        % (IT("S"), IT("r"), IT("r"), IT("r"), IT("l"), IT("r"), IT("l"),
           IT("r"), IT("r"), IT("l")))
    band(123, 60, 630, 545, 762, "s83-3.png", "图 8.3-3")

    # ── p124 ──────────────────────────────────────────────────────────────
    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p>圆柱、圆锥、圆台的表面积公式之间有什么关系？你能用圆柱、圆锥、圆台的'
               '结构特征来解释这种关系吗？</p>')
    out.append("</div>")

    para("我们以前学习过圆柱、圆锥的体积公式，即")
    sub("%s<sub>圆柱</sub>=π%s<sup>2</sup>%s（%s是底面半径，%s是高），"
        % (IT("V"), IT("r"), IT("h"), IT("r"), IT("h")))
    sub("%s<sub>圆锥</sub>=%sπ%s<sup>2</sup>%s（%s是底面半径，%s是高）．"
        % (IT("V"), _frac("1", "3"), IT("r"), IT("h"), IT("r"), IT("h")))
    para("由于圆台是由圆锥截成的，因此可以利用圆锥的体积公式推导出圆台的体积公式")
    eq("%s<sub>圆台</sub>=%sπ%s（%s<sup>′2</sup>+%s′%s+%s<sup>2</sup>）"
       "（%s′，%s分别是上、下底面半径，%s是高）．"
       % (IT("V"), _frac("1", "3"), IT("h"), IT("r"), IT("r"), IT("r"), IT("r"),
          IT("r"), IT("r"), IT("h")))

    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p>圆柱、圆锥、圆台的体积公式之间有什么关系？结合棱柱、棱锥、棱台的体积'
               '公式，你能将它们统一成柱体、锥体、台体的体积公式吗？柱体、锥体、台体的体积'
               '公式之间又有怎样的关系？</p>')
    out.append("</div>")

    sub("%s<sub>柱体</sub>=%s%s（%s为底面积，%s为柱体高）；"
        % (IT("V"), IT("S"), IT("h"), IT("S"), IT("h")))
    sub("%s<sub>锥体</sub>=%s%s%s（%s为底面积，%s为锥体高）；"
        % (IT("V"), _frac("1", "3"), IT("S"), IT("h"), IT("S"), IT("h")))
    sub("%s<sub>台体</sub>=%s（%s′+%s+%s）%s（%s′，%s分别为上、下底面面积，%s为台体高）．"
        % (IT("V"), _frac("1", "3"), IT("S"), _sq(IT("S") + "′" + IT("S")),
           IT("S"), IT("h"), IT("S"), IT("S"), IT("h")))
    para("当%s′=%s时，台体变为柱体，台体的体积公式也就是柱体的体积公式；当%s′=0时，"
         "台体变为锥体，台体的体积公式也就是锥体的体积公式．"
         % (IT("S"), IT("S"), IT("S")))

    h3num("2.球的表面积和体积")
    para("设球的半径为%s，它的表面积只与半径%s有关，是以%s为自变量的函数．"
         % (IT("R"), IT("R"), IT("R")))
    para("事实上，如果球的半径为%s，那么它的表面积是" % IT("R"))
    eq("%s<sub>球</sub>=4π%s<sup>2</sup>．" % (IT("S"), IT("R")))

    # ── p125 ──────────────────────────────────────────────────────────────
    example('<span class="no">例3</span> 如图8.3-4，某种浮标由两个半球和一个圆柱黏合而成，'
            '半球的直径是0.3 m，圆柱高0.6 m．如果在浮标表面涂一层防水漆，每平方米需要'
            '0.5 kg涂料，那么给1000个这样的浮标涂防水漆需要多少涂料？（π取3.14）')
    side(125, 418, 55, 545, 174, "s83-4.png", "图 8.3-4")
    sol('<span class="lead">解：</span>一个浮标的表面积为')
    eq("2π×0.15×0.6+4π×0.15<sup>2</sup>=0.8478（m<sup>2</sup>），")
    sub("所以给1000个这样的浮标涂防水漆约需涂料")
    eq("0.8478×0.5×1000=423.9（kg）．")

    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p>在小学，我们学习了圆的面积公式，你还记得是如何求得的吗？类比这种方法，'
               '你能由球的表面积公式推导出球的体积公式吗？</p>')
    out.append("</div>")

    para("类比利用圆周长求圆面积的方法，我们可以利用球的表面积求球的体积．如图8.3-5，"
         "把球%s的表面分成%s个小网格，连接球心%s和每个小网格的顶点，整个球体就被分割成"
         "%s个“小锥体”．" % (IT("O"), IT("n"), IT("O"), IT("n")))
    band(125, 180, 386, 360, 512, "s83-5.png", "图 8.3-5")
    para("当%s越大，每个小网格越小时，每个“小锥体”的底面就越平，“小锥体”就越近似于棱锥，"
         "其高越近似于球半径%s．设%s是其中一个“小锥体”，它的体积"
         % (IT("n"), IT("R"), IT("O-ABCD")))
    eq("%s<sub>%s</sub>≈%s%s<sub>%s</sub>%s．"
       % (IT("V"), IT("O-ABCD"), _frac("1", "3"), IT("S"), IT("ABCD"), IT("R")))
    para("由于球的体积就是这%s个“小锥体”的体积之和，而这%s个“小锥体”的底面积之和就是"
         "球的表面积．因此，球的体积" % (IT("n"), IT("n")))
    eq("%s<sub>球</sub>=%s%s<sub>球</sub>%s=%s×4π%s<sup>2</sup>·%s=%sπ%s<sup>3</sup>．"
       % (IT("V"), _frac("1", "3"), IT("S"), IT("R"), _frac("1", "3"),
          IT("R"), IT("R"), _frac("4", "3"), IT("R")))
    para("由此，我们得到球的体积公式")
    eq("%s<sub>球</sub>=%sπ%s<sup>3</sup>．" % (IT("V"), _frac("4", "3"), IT("R")))

    # ── p126 ──────────────────────────────────────────────────────────────
    example('<span class="no">例4</span> 如图8.3-6，圆柱的底面直径和高都等于球的直径，'
            '求球与圆柱的体积之比．')
    side(126, 458, 55, 545, 200, "s83-6.png", "图 8.3-6")
    sol('<span class="lead">解：</span>设球的半径为%s，则圆柱的底面半径为%s，高为2%s．'
        % (IT("R"), IT("R"), IT("R")))
    sub("∵ %s<sub>球</sub>=%sπ%s<sup>3</sup>，%s<sub>圆柱</sub>=π%s<sup>2</sup>·2%s"
        "=2π%s<sup>3</sup>，"
        % (IT("V"), _frac("4", "3"), IT("R"), IT("V"), IT("R"), IT("R"), IT("R")))
    sub("∴ %s<sub>球</sub>∶%s<sub>圆柱</sub>=%sπ%s<sup>3</sup>∶2π%s<sup>3</sup>=%s．"
        % (IT("V"), IT("V"), _frac("4", "3"), IT("R"), IT("R"), _frac("2", "3")))

    para("本节我们学习了柱体、锥体、台体、球的表面积与体积的计算方法．在生产、生活中遇到的"
         "物体，往往形状比较复杂，但很多物体都可以看作由这些简单几何体组合而成的，它们的"
         "表面积与体积可以利用这些简单几何体的表面积与体积来计算．")

    drill("练习")
    sub("1.已知圆锥的表面积为%s m<sup>2</sup>，且它的侧面展开图是一个半圆，求这个圆锥的"
        "底面直径．" % IT("a"))
    sub("2.当一个球的半径满足什么条件时，其体积和表面积的数值相等？")
    sub("3.将一个棱长为6 cm的正方体铁块磨制成一个球体零件，求可能制作的最大零件的体积．")
    sub("4.一个长、宽、高分别是80 cm，60 cm，55 cm的长方体水槽中装有200000 cm<sup>3</sup>"
        "的水，现放入一个直径为50 cm的木球．如果木球的三分之二在水中，三分之一在水上，"
        "那么水是否会从水槽中溢出？")

    out.append('<h1 class="sec mid">习题 8.3</h1>')

    out.append('<p class="h3num">复习巩固</p>')
    sub("1.如图，八面体的每一个面都是正三角形，并且4个顶点%s，%s，%s，%s在同一个平面内．"
        "如果四边形%s是边长为30 cm的正方形，那么这个八面体的表面积是多少？"
        % (IT("A"), IT("B"), IT("C"), IT("D"), IT("ABCD")))
    band(126, 78, 584, 524, 722, "s83-x1x2.png")
    sub("2.如图，将一个长方体沿相邻三个面的对角线截出一个棱锥，求棱锥的体积与剩下的"
        "几何体体积的比．")
    sub("3.如图，一个直三棱柱形容器中盛有水，侧棱%s=8．若侧面%s水平放置时，水面恰好过"
        "%s，%s，%s，%s的中点．那么当底面%s水平放置时，水面高为多少？"
        % (IT("AA<sub>1</sub>"), IT("AA<sub>1</sub>B<sub>1</sub>B"), IT("AC"),
           IT("BC"), IT("A<sub>1</sub>C<sub>1</sub>"), IT("B<sub>1</sub>C<sub>1</sub>"),
           IT("ABC")))
    band(127, 78, 96, 524, 232, "s83-x3x4.png")
    sub("4.如图，圆锥%s%s的底面直径和高均是%s，过%s%s的中点%s′作平行于底面的截面，以该"
        "截面为底面挖去一个圆柱，求剩下几何体的表面积和体积．"
        % (IT("PO"), "", IT("a"), IT("PO"), "", IT("O")))
    sub("5.一个正方体的顶点都在球面上，它的棱长是%s cm，求球的体积．" % IT("a"))

    out.append('<p class="h3num">综合运用</p>')
    sub("6.如图是一个烟筒的直观图（图中数据的单位为厘米），它的下部是一个正四棱台形物体，"
        "上部是一个正四棱柱形物体（底面与四棱台形物体的上底面重合）．为防止雨水的侵蚀，"
        "同时使烟筒更美观，现要在烟筒外部粘贴瓷砖，请你计算需要多少平方厘米的瓷砖？"
        "（结果精确到1 cm<sup>2</sup>，可用计算工具）")
    band(127, 78, 420, 524, 560, "s83-x6x7.png")
    sub("7.一堆规格相同的铁制（铁的密度是%s kg/m<sup>3</sup>）六角螺母的质量为5.8 kg．"
        "如图，每一个螺母的底面是正六边形，边长为12 mm，内孔直径为10 mm，高为10 mm，"
        "这堆螺母大约有多少个？（可用计算工具，π取3.14）" % "7.9×10<sup>3</sup>")
    sub("8.分别以一个直角三角形的斜边、两条直角边所在直线为轴，其余各边旋转一周形成的"
        "曲面围成3个几何体．这3个几何体的体积之间有什么关系？")

    out.append('<p class="h3num">拓广探索</p>')
    sub("9.如下页图是一个奖杯的三视图，试根据奖杯的三视图计算它的表面积和体积．"
        "（可用计算工具，尺寸如图，单位：cm，π取3.14，结果取整数．）")
    band(128, 150, 55, 470, 347, "s83-x9.png")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_84(blocks):
    """8.4 空间点、直线、平面之间的位置关系（书内页 131–139）。

    这一节几乎没有计算式，难点全在「符号 + 版式」：
    - 文本层把 ⊂ ⊄ ∉ ⇒ 全丢了（「记作lα」「B/∈l」），所以正文一律手打，
      符号用 ⊂ ⊄ ∈ ∉ ∩ ∥ ⇒，不用文本层。
    - 基本事实 1–3、推论 1–3 是教材的蓝色粗体引导词，走 `<b class="kw">`。
    - 三种位置关系的「共面直线{相交/平行」是花括号并列排版，走 `.rel` 两列栅格。
    - 图 8.4-6 / 8.4-11 / 8.4-15 印在「思考 / 观察 / 探究」色块里，裁图带着底色，
      用 `_bgfix` 把底色换成 CSS 里对应色块的底色，避免出现一块拼贴。
    - p138 起是练习与习题 8.4，横带仍旧卡在绿色虚线框内（x 78–524）。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def h3num(h):
        out.append('<p class="h3num">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def note(h):
        out.append('<aside class="note">%s</aside>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def box(kind, tag, paras, side_fig=None):
        out.append('<div class="box %s"><div class="tag">%s</div>' % (kind, tag))
        for t in paras:
            out.append("<p>%s</p>" % t)
        out.append("</div>")
        if side_fig:
            pass

    def sidebox(kind, tag, paras):
        out.append('<div class="box %s side"><div class="tag">%s</div>' % (kind, tag))
        for t in paras:
            out.append("<p>%s</p>" % t)
        out.append("</div>")

    def crop(page, x0, y0, x1, y1, name):
        return _crop(page, (x0, y0, x1, y1), name, pad=3)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def bgfix(src, rgb):
        """把裁图里整片底色换成色块的底色（近底色像素逐点替换）。"""
        p = str(OUT / src)
        im = Image.open(p).convert("RGB")
        px = im.load()
        w, h = im.size
        import collections
        cnt = collections.Counter()
        for xx in range(w):
            for yy in (0, 1, 2, h - 1, h - 2, h - 3):
                cnt[px[xx, yy]] += 1
        for yy in range(h):
            for xx in (0, 1, 2, w - 1, w - 2, w - 3):
                cnt[px[xx, yy]] += 1
        bg = cnt.most_common(1)[0][0]
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if abs(r - bg[0]) <= 26 and abs(g - bg[1]) <= 26 and abs(b - bg[2]) <= 26:
                    px[xx, yy] = rgb
        im.save(p)
        return src

    def trimtop(src, rgb):
        """bgfix 后再把顶边整条非底色横带裁掉（PDF 色块内阴影线），
        否则色块里会留一道比底色深的横条。"""
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        y = 0
        while y < h - 2:
            n = 0
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - rgb[0]) > 12 or abs(g - rgb[1]) > 12 or abs(b - rgb[2]) > 12:
                    n += 1
            if n > w * 0.8:
                y += 1
            else:
                break
        if y:
            im.crop((0, y, w, h)).save(q)
        return src

    def band(page, x0, y0, x1, y1, name, cap_text=None, cap_px=810):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)

    def bandL(page, x0, y0, x1, y1, name, cap_text=None, cap_px=470):
        """左浮动整图：教材里图在左、旁注在右时用（如 8.4 图 8.4-10）。"""
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<div class="figL"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                   '<p class="figcap">%s</p></div>' % (src, wof(src, cap_px), cap_text or ""))

    def side(page, x0, y0, x1, y1, name, cap_text, rgb=None):
        src = crop(page, x0, y0, x1, y1, name)
        if rgb:
            bgfix(src, rgb)
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                   '<p class="figcap">%s</p></div>' % (src, wof(src, 420), cap_text))

    def h2crop(page, rect, name):
        t = _crop(page, rect, name, pad=2)
        out.append('<h2 class="sub"><img class="h2img" src="%s" style="height:31px;'
                   'width:auto" alt="小节标题"></h2>' % t)

    def kw(s):
        return '<b class="kw">%s</b>' % s

    # ── p131 ──────────────────────────────────────────────────────────────
    para("前面我们初步认识了简单几何体的组成元素，知道了顶点、棱（直线段）、平面多边形是"
         "构成棱柱、棱锥等多面体的基本元素．我们以直观感知的方式认识了这些基本元素之间的"
         "相互关系，从而得到了多面体的一些结构特征．为了进一步认识立体图形的结构特征，"
         "需要对点、直线、平面之间的位置关系进行研究．本节我们先研究平面及其基本性质，"
         "在此基础上，研究空间点、直线、平面之间的位置关系．")

    h2crop(131, (52, 302, 300, 348), "s84-h1.png")

    para("在初中，我们已经对点和直线有了一定的认识，知道它们都是由现实事物抽象得到的．"
         "生活中也有一些物体给我们以平面的直观感觉，如课桌面、黑板面、平静的水面等．"
         "几何里所说的“平面（plane）”就是从这样的一些物体中抽象出来的．类似于直线向两端"
         "无限延伸，平面是向四周无限延展的．")
    para("与画出直线的一部分来表示直线一样，我们也可以画出平面的一部分来表示平面．我们"
         "常用矩形的直观图，即平行四边形表示平面．如图8.4-1，当平面水平放置时，常把"
         "平行四边形的一边画成横向；当平面竖直放置时，常把平行四边形的一边画成竖向．")
    band(131, 176, 519, 390, 575, "s84-1.png", "图 8.4-1")
    para("我们常用希腊字母α，β，γ等表示平面，如平面α、平面β、平面γ等，并将它写在"
         "代表平面的平行四边形的一个角内；也可以用代表平面的平行四边形的四个顶点，或者"
         "相对的两个顶点的大写英文字母作为这个平面的名称．如图8.4-1中的平面α，也可以"
         "表示为平面%s、平面%s或者平面%s．" % (it("ABCD"), it("AC"), it("BD")))
    para("下面，我们来研究平面的基本性质．")
    box("think", "思考", ["我们知道，两点可以确定一条直线，那么几点可以确定一个平面？"])

    # ── p132 ──────────────────────────────────────────────────────────────
    band(132, 165, 55, 440, 180, "s84-2.png", "图 8.4-2")
    para("在日常生活中，我们常常可以看到这样的现象：自行车用一个脚架和两个车轮着地就"
         "可以“站稳”，三脚架的三脚着地就可以支撑照相机（图8.4-2）．由这些事实和类似"
         "经验，可以得到下面的基本事实：")
    side(132, 406, 275, 545, 320, "s84-3.png", "图 8.4-3")
    para("%s　过不在一条直线上的三个点，有且只有一个平面（图8.4-3）．" % kw("基本事实 1"))
    para("基本事实1给出了确定一个平面的依据．它也可以简单说成“不共线的三点确定一个"
         "平面”．不在一条直线上的三个点%s，%s，%s所确定的平面，可以记成平面%s．"
         % (it("A"), it("B"), it("C"), it("ABC")))
    para("直线上有无数个点，平面内有无数个点，直线、平面都可以看作点的集合．点%s在"
         "直线%s上，记作%s∈%s；点%s在直线%s外，记作%s∉%s；点%s在平面α内，记作"
         "%s∈α；点%s在平面α外，记作%s∉α．"
         % (it("A"), it("l"), it("A"), it("l"), it("B"), it("l"), it("B"), it("l"),
            it("A"), it("A"), it("P"), it("P")))
    box("think", "思考", ["如果直线%s与平面α有一个公共点%s，直线%s是否在平面α内？如果直线"
                          "%s与平面α有两个公共点呢？"
                          % (it("l"), it("P"), it("l"), it("l"))])
    para("在实际生活中，我们有这样的经验：如果一根直尺边缘上的任意两点在桌面上，那么直尺"
         "的整个边缘就落在了桌面上．上述经验和类似的事实可以归纳为以下基本事实：")
    side(132, 406, 610, 545, 646, "s84-4.png", "图 8.4-4")
    para("%s　如果一条直线上的两个点在一个平面内，那么这条直线在这个平面内"
         "（图8.4-4）．" % kw("基本事实 2"))
    para("利用基本事实2，可以判断直线是否在平面内．")
    para("平面内有无数条直线，平面可以看作直线的集合．如果直线%s上所有点都在平面α内，"
         "就说直线%s在平面α内，记作%s⊂α；否则，就说直线%s不在平面α内，记作%s⊄α．"
         % (it("l"), it("l"), it("l"), it("l"), it("l")))
    para("基本事实2也可以用符号表示为")
    eq("%s∈%s，%s∈%s，且%s∈α，%s∈α⇒%s⊂α．"
       % (it("A"), it("l"), it("B"), it("l"), it("A"), it("B"), it("l")))

    # ── p133 ──────────────────────────────────────────────────────────────
    note("利用信息工具，可以方便地作出这个图形，观察“直线网”的形成和编织成平面的过程，"
         "想象直线和平面的关系．")
    para("基本事实2表明，可以用直线的“直”刻画平面的“平”，用直线的“无限延伸”刻画"
         "平面的“无限延展”．如图8.4-5，由基本事实1，给定不共线三点%s，%s，%s，它们"
         "可以确定一个平面%s；连接%s，%s，%s，由基本事实2，这三条直线都在平面%s内，"
         "进而连接这三条直线上任意两点所得直线也都在平面%s内，所有这些直线可以编织成"
         "一个“直线网”，这个“直线网”可以铺满平面%s．组成这个“直线网”的直线的“直”"
         "和向各个方向无限延伸，说明了平面的“平”和“无限延展”．"
         % (it("A"), it("B"), it("C"), it("ABC"), it("AB"), it("BC"), it("CA"),
            it("ABC"), it("ABC"), it("ABC")))
    band(133, 145, 165, 290, 244, "s84-5.png", "图 8.4-5")

    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p>如图8.4-6，把三角尺的一个角立在课桌面上，三角尺所在平面与课桌面所在'
               '平面是否只相交于一点%s？为什么？</p>' % it("B"))
    _f = crop(133, 350, 300, 506, 424, "s84-6.png")
    bgfix(_f, (251, 244, 228))
    trimtop(_f, (251, 244, 228))
    out.append('<div class="figside fit"><figure class="fig">'
               '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
               '<p class="figcap">图 8.4-6</p></div>' % (_f, wof(_f, 420)))
    out.append("</div>")

    para("想象三角尺所在的无限延展的平面，用它去“穿透”课桌面．可以想象，两个平面相交于"
         "一条直线．教室里相邻的墙面在地面的墙角处有一个公共点，这两个墙面相交于过这个点"
         "的一条直线．由此我们又得到一个基本事实：")
    para("%s　如果两个不重合的平面有一个公共点，那么它们有且只有一条过该点的公共直线"
         "（图8.4-7）．" % kw("基本事实 3"))
    note("如无特殊说明，本章中的两个平面均指两个不重合的平面．")
    band(133, 145, 590, 265, 670, "s84-7.png", "图 8.4-7")
    para("基本事实3告诉我们，如果两个平面有一个公共点，那么这两个平面一定相交于过这个"
         "公共点的一条直线．两个平面相交成一条直线的事实，使我们进一步认识了平面的“平”"
         "和“无限延展”．")

    # ── p134 ──────────────────────────────────────────────────────────────
    para("平面α与β相交于直线%s，记作α∩β=%s．基本事实3可以用符号表示为"
         % (it("l"), it("l")))
    eq("%s∈α，且%s∈β⇒α∩β=%s，且%s∈%s．"
       % (it("P"), it("P"), it("l"), it("P"), it("l")))
    para("在画两个相交平面时，如果其中一个平面的一部分被另一个平面挡住，通常把被挡住的"
         "部分画成虚线或不画，这样可使画出的图形立体感更强一些（图8.4-8）．")
    band(134, 165, 135, 440, 222, "s84-8.png", "图 8.4-8")
    para("上述三个关于平面的基本事实是人们经过长期观察与实践总结出来的，是几何推理的"
         "基本依据，也是我们进一步研究立体图形的基础．")
    para("利用基本事实1和基本事实2，再结合“两点确定一条直线”，可以得到下面三个推论"
         "（图8.4-9）：")
    para("%s　经过一条直线和这条直线外一点，有且只有一个平面．" % kw("推论 1"))
    para("%s　经过两条相交直线，有且只有一个平面．" % kw("推论 2"))
    para("%s　经过两条平行直线，有且只有一个平面．" % kw("推论 3"))
    band(134, 120, 398, 485, 468, "s84-9.png")
    # 图注已随裁图取进来（教材原页小字），页面不再重排、只留一行 hidden 图注供闸门核对
    out.append('<p class="figcap" style="display:none">图 8.4-9</p>')
    sidebox("think", "思考", ["用类似的方法，你能说明推论2和推论3成立吗？"])
    para("事实上，如图8.4-9（1），设点%s是直线%s外一点，在直线%s上任取两点%s和%s，"
         "则由基本事实1，经过%s，%s，%s三点确定一个平面α．再由基本事实2，直线%s也在"
         "平面α内，因此平面α经过直线%s和点%s，即一条直线和这条直线外一点确定一个平面．"
         % (it("A"), it("a"), it("a"), it("B"), it("C"), it("A"), it("B"), it("C"),
            it("a"), it("a"), it("A")))
    para("推论1～3给我们提供了确定一个平面的另外几种方法．如图8.4-10，用两根细绳沿桌子"
         "四条腿的对角拉直，如果这两根细绳相交，说明桌子四条腿的底端在同一个平面内，否则"
         "就不在同一个平面内，其依据就是推论2．")
    note("不共线的三点，一条直线和这条直线外一点，两条相交直线，两条平行直线，都能唯一"
         "确定一个平面．这些结论在后续研究直线和平面之间平行、垂直关系时，也会经常用到．")
    bandL(134, 155, 664, 295, 735, "s84-10.png", "图 8.4-10")

    # ── p135 练习 ─────────────────────────────────────────────────────────
    drill("练习")
    sub("1.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）书桌面是平面．（\u3000\u3000\u3000）")
    sub("（2）平面α与平面β相交，它们只有有限个公共点．（\u3000\u3000\u3000）")
    sub("（3）如果两个平面有三个不共线的公共点，那么这两个平面重合．（\u3000\u3000\u3000）")
    sub("2.下列命题正确的是（\u3000\u3000）．")
    for t in ("（A）三点确定一个平面", "（B）一条直线和一个点确定一个平面",
              "（C）圆心和圆上两点可确定一个平面", "（D）梯形可确定一个平面"):
        sub(t)
    sub("3.不共面的四点可以确定几个平面？请画出图形说明你的结论．")
    sub("4.用符号表示下列语句，并画出相应的图形：")
    sub("（1）点%s在平面α内，点%s在平面α外；" % (it("A"), it("B")))
    sub("（2）直线%s既在平面α内，又在平面β内．" % it("a"))

    # ── p135&nbsp;8.4.2 ────────────────────────────────────────────────────────
    h2crop(135, (52, 372, 430, 423), "s84-h2.png")
    para("前面我们认识了空间中点、直线、平面之间的一些位置关系，如点在平面内，直线在"
         "平面内，两个平面相交，等等．空间中点、直线、平面之间还有其他位置关系吗？")
    para("长方体是我们熟悉的空间几何图形，下面我们借助长方体进一步研究空间中点、直线、"
         "平面之间的位置关系．")

    out.append('<div class="box observe"><div class="tag">观察</div>')
    out.append('<p>我们知道，长方体有8个顶点，12条棱，6个面．12条棱对应12条棱所在的'
               '直线，6个面对应6个面所在的平面．观察如图8.4-11所示的长方体%s，你能发现'
               '这些顶点、直线、平面之间的位置关系吗？</p>' % it("ABCD-A′B′C′D′"))
    out.append('<p>观察你所在的教室，你能找到上述位置关系的一些实例吗？你能再举出一些'
               '表示这些位置关系的其他实例吗？</p>')
    _f = crop(135, 402, 518, 522, 612, "s84-11.png")
    bgfix(_f, (234, 244, 251))
    trimtop(_f, (234, 244, 251))
    out.append('<div class="figside fit"><figure class="fig">'
               '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
               '<p class="figcap">图 8.4-11</p></div>' % (_f, wof(_f, 420)))
    out.append("</div>")

    para("空间中点与直线的位置关系有两种：点在直线上和点在直线外．如图8.4-11中，点%s在"
         "直线%s上，在直线%s外．空间中点与平面的位置关系也有两种：点在平面内和点在平面外．"
         "如图8.4-11中，点%s在平面%s内，在平面%s外．"
         % (it("A"), it("AB"), it("A′B′"), it("A"), it("ABCD"), it("A′B′C′D′")))

    # ── p136 ──────────────────────────────────────────────────────────────
    para("下面我们研究空间中直线、平面之间的位置关系．")
    h3num("1.空间中直线与直线的位置关系")
    para("在图8.4-11中，直线%s与%s在同一个平面%s内，它们没有公共点，它们是平行直线；"
         "直线%s与%s也在同一个平面%s内，它们只有一个公共点%s，它们是相交直线；直线%s与"
         "%s不同在任何一个平面内．"
         % (it("AB"), it("DC"), it("ABCD"), it("AB"), it("BC"), it("ABCD"), it("B"),
            it("AB"), it("CC′")))
    para("我们把不同在任何一个平面内的两条直线叫做异面直线．于是，空间两条直线的位置"
         "关系有三种：")
    out.append('<div class="rel">')
    out.append('<div class="lbl">%s</div>' % kw("共面直线"))
    out.append('<div class="rows"><p>%s：在同一平面内，有且只有一个公共点；</p>'
               '<p>%s：在同一平面内，没有公共点．</p></div>'
               % (kw("相交直线"), kw("平行直线")))
    out.append("</div>")
    out.append('<p class="rellast">%s：不同在任何一个平面内，没有公共点．</p>' % kw("异面直线"))
    para("这样，空间中两条直线平行和我们学过的平面上两条直线平行的意义是一致的，即首先"
         "这两条直线在同一平面内，其次是它们不相交．如果直线%s，%s为异面直线，为了表示"
         "它们不共面的特点，作图时，通常用一个或两个平面衬托，如图8.4-12所示．"
         % (it("a"), it("b")))
    band(136, 180, 344, 425, 412, "s84-12.png")
    out.append('<p class="figcap">图 8.4-12</p>')

    h3num("2.空间中直线与平面的位置关系")
    para("在图8.4-11中，直线%s与平面%s有无数个公共点；直线%s与平面%s只有一个公共点"
         "%s；直线%s与平面%s没有公共点．再结合生活实例，我们可以看出，直线与平面的"
         "位置关系有且只有三种："
         % (it("AB"), it("ABCD"), it("AA′"), it("ABCD"), it("A"), it("A′B′"),
            it("ABCD")))
    sub("（1）%s———有无数个公共点；" % kw("直线在平面内"))
    sub("（2）%s———有且只有一个公共点；" % kw("直线与平面相交"))
    sub("（3）%s———没有公共点．" % kw("直线与平面平行"))
    note("一般地，直线%s在平面α内，应把直线%s画在表示平面α的平行四边形内；直线%s在"
         "平面α外，应把直线%s或它的一部分画在表示平面α的平行四边形外．"
         % (it("a"), it("a"), it("a"), it("a")))
    para("当直线与平面相交或平行时，直线不在平面内，也称为直线在平面外．")
    para("图8.4-13表示了直线与平面的三种位置关系．")
    band(136, 80, 656, 370, 716, "s84-13.png", "图 8.4-13")
    para("直线%s与平面α相交于点%s，记作%s∩α=%s；直线%s与平面α平行，记作%s∥α．"
         % (it("a"), it("A"), it("a"), it("A"), it("a"), it("a")))

    # ── p137 ──────────────────────────────────────────────────────────────
    h3num("3.空间中平面与平面的位置关系")
    para("在图8.4-11中，平面%s与平面%s没有公共点；平面%s与平面%s有一条公共直线%s．"
         "再结合生活实例，我们可以看出，两个平面之间的位置关系有且只有以下两种："
         % (it("ABCD"), it("A′B′C′D′"), it("ABCD"), it("BCC′B′"), it("BC")))
    sub("（1）%s———没有公共点；" % kw("两个平面平行"))
    sub("（2）%s———有一条公共直线．" % kw("两个平面相交"))
    side(137, 413, 55, 545, 168, "s84-14.png", "图 8.4-14")
    para("画两个互相平行的平面时，要注意使表示平面的两个平行四边形的对应边平行"
         "（图8.4-14）．")
    para("平面α与平面β平行，记作α∥β．")

    out.append('<div class="box explore"><div class="tag">探究</div>')
    out.append('<p>如图8.4-15，在长方体%s中，连接%s，%s，请你再举出一些图中表示空间'
               '直线、平面之间位置关系的例子，并用符号表示这些位置关系．</p>'
               % (it("ABCD-A′B′C′D′"), it("A′B"), it("D′C")))
    out.append('<p>与其他同学交流一下你的结果．</p>')
    _f = crop(137, 392, 270, 522, 356, "s84-15.png")
    bgfix(_f, (232, 242, 240))
    trimtop(_f, (232, 242, 240))
    out.append('<div class="figside fit"><figure class="fig">'
               '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
               '<p class="figcap">图 8.4-15</p></div>' % (_f, wof(_f, 420)))
    out.append("</div>")

    example('<span class="no">例1</span> 如图8.4-16，用符号表示下列图形中直线、平面之间'
            '的位置关系．')
    band(137, 165, 420, 425, 545, "s84-16.png")
    out.append('<p class="figcap" style="display:none">图 8.4-16</p>')
    sol('<span class="lead">分析：</span>根据图形，先判断直线、平面之间的位置关系，'
        '然后用符号表示出来．')
    sol('<span class="lead">解：</span>在（1）中，α∩β=%s，%s∩α=%s，%s∩β=%s．'
        % (it("l"), it("a"), it("A"), it("a"), it("B")))
    sub("在（2）中，α∩β=%s，%s⊂α，%s⊂β，%s∩%s=%s，%s∩%s=%s，%s∩%s=%s．"
        % (it("l"), it("a"), it("b"), it("a"), it("l"), it("P"), it("b"), it("l"),
           it("P"), it("a"), it("b"), it("P")))

    example('<span class="no">例2</span> 如图8.4-17，%s∩α=%s，%s∉α，%s⊂α，%s∉%s．'
            '直线%s与%s具有怎样的位置关系？为什么？'
            % (it("AB"), it("B"), it("A"), it("a"), it("B"), it("a"), it("AB"), it("a")))
    band(137, 230, 675, 355, 757, "s84-17.png", "图 8.4-17")

    # ── p138 ──────────────────────────────────────────────────────────────
    note("例2告诉我们一种判断异面直线的方法：与一个平面相交的直线和这个平面内不经过"
         "交点的直线是异面直线．")
    sol('<span class="lead">解：</span>直线%s与%s是异面直线．理由如下．'
        % (it("AB"), it("a")))
    sub("若直线%s与直线%s不是异面直线，则它们相交或平行．设它们确定的平面为β，则"
        "%s∈β，%s⊂β．由于经过点%s与直线%s有且仅有一个平面α，因此平面α与β重合，"
        "从而%s⊂α，进而%s∈α，这与%s∉α矛盾．所以直线%s与%s是异面直线．"
        % (it("AB"), it("a"), it("B"), it("a"), it("B"), it("a"), it("AB"), it("A"),
           it("A"), it("AB"), it("a")))

    drill("练习")
    sub("1.选择题")
    sub("（1）如果两条直线%s与%s没有公共点，那么%s与%s（\u3000\u3000）．"
        % (it("a"), it("b"), it("a"), it("b")))
    sub("（A）共面\u3000\u3000\u3000\u3000（B）平行")
    sub("（C）是异面直线\u3000\u3000（D）可能平行，也可能是异面直线")
    sub("（2）设直线%s，%s分别是长方体的相邻两个面的对角线所在的直线，则%s与%s"
        "（\u3000\u3000）．" % (it("a"), it("b"), it("a"), it("b")))
    sub("（A）平行\u3000\u3000（B）相交")
    sub("（C）是异面直线\u3000\u3000（D）可能相交，也可能是异面直线")
    sub("2.如图，在长方体%s中，判定直线%s与%s，直线%s与%s，直线%s与%s，直线%s与%s"
        "的位置关系．"
        % (it("ABCD-A′B′C′D′"), it("AB"), it("AC"), it("AC"), it("A′C′"),
           it("A′B"), it("AC"), it("A′B"), it("C′D")))
    side(138, 412, 292, 545, 378, "s84-x2.png", "（第 2 题）")
    sub("3.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）若直线%s上有无数个点不在平面α内，则%s∥α．（\u3000\u3000\u3000）"
        % (it("l"), it("l")))
    sub("（2）若直线%s与平面α平行，则%s与平面α内的任意一条直线都平行．"
        "（\u3000\u3000\u3000）" % (it("l"), it("l")))
    sub("（3）如果两条平行直线中的一条与一个平面平行，那么另一条也与这个平面平行．"
        "（\u3000\u3000\u3000）")
    sub("（4）若直线%s与平面α平行，则%s与平面α内的任意一条直线都没有公共点．"
        "（\u3000\u3000\u3000）" % (it("l"), it("l")))
    sub("4.已知直线%s，%s，平面α，β，且%s⊂α，%s⊂β，α∥β．判断直线%s，%s的位置关系，"
        "并说明理由．" % (it("a"), it("b"), it("a"), it("b"), it("a"), it("b")))

    # ── p138–p139 习题 8.4 ────────────────────────────────────────────────
    out.append('<h1 class="sec mid">习题 8.4</h1>')
    out.append('<p class="h3num">复习巩固</p>')
    sub("1.画出满足下列条件的图形：")
    sub("（1）%s⊂α，%s⊂α，%s∩%s=%s，%s∩α=%s；"
        % (it("a"), it("b"), it("a"), it("b"), it("A"), it("c"), it("A")))
    sub("（2）α∩β=%s，%s⊂α，%s⊂β，%s∥%s，%s∥%s．"
        % (it("l"), it("AB"), it("CD"), it("AB"), it("l"), it("CD"), it("l")))
    sub("2.选择题")
    sub("（1）经过同一直线上的3个点的平面（\u3000\u3000）．")
    sub("（A）有且仅有1个\u3000\u3000\u3000\u3000（B）有且仅有3个")
    sub("（C）有无数个\u3000\u3000\u3000\u3000\u3000\u3000（D）不存在")
    sub("（2）若直线%s不平行于平面α，且%s⊄α，则下列结论成立的是（\u3000\u3000）．"
        % (it("a"), it("a")))
    sub("（A）α内的所有直线与%s是异面直线" % it("a"))
    sub("（B）α内不存在与%s平行的直线" % it("a"))
    sub("（C）α内存在唯一一条直线与%s平行" % it("a"))
    sub("（D）α内的所有直线与%s都相交" % it("a"))
    sub("3.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）两两相交且不共点的三条直线确定一个平面．（\u3000\u3000\u3000）")
    sub("（2）四边形可以确定一个平面．（\u3000\u3000\u3000）")
    sub("（3）若%s，%s是两条直线，α，β是两个平面，且%s⊂α，%s⊂β，则%s，%s是异面"
        "直线．（\u3000\u3000\u3000）" % (it("a"), it("b"), it("a"), it("b"),
                                          it("a"), it("b")))
    sub("4.填空题")
    sub("（1）如果%s，%s是异面直线，直线%s与%s，%s都相交，那么这三条直线中的两条所确定"
        "的平面共有<span class=\"nb\">＿＿＿个；</span>" % (it("a"), it("b"), it("c"), it("a"), it("b")))
    sub("（2）若一条直线与两个平行平面中的一个平面平行，则这条直线与另一个平面的位置"
        "关系是<span class=\"nb\">＿＿＿＿＿＿；</span>")
    sub("（3）已知两条相交直线%s，%s，且%s∥平面α，则%s与α的位置关系是<span class=\"nb\">＿＿＿＿＿＿．</span>"
        % (it("a"), it("b"), it("a"), it("b")))
    sub("5.正方体各面所在平面将空间分成几部分？")

    out.append('<p class="h3num">综合运用</p>')
    sub("6.如果一条直线与两条平行直线都相交，那么这三条直线共面吗？请说说你的理由．")
    sub("7.如图，三条直线两两平行且不共面，每两条直线确定一个平面，一共可以确定几个"
        "平面？如果三条直线相交于一点，它们最多可以确定几个平面？")
    band(139, 130, 430, 465, 512, "s84-x78.png")
    sub("8.如图，△%s在平面α外，%s∩α=%s，%s∩α=%s，%s∩α=%s，求证：%s，%s，%s三点"
        "共线．" % (it("ABC"), it("AB"), it("P"), it("BC"), it("Q"), it("AC"), it("R"),
                    it("P"), it("Q"), it("R")))

    out.append('<p class="h3num">拓广探索</p>')
    sub("9.如图是一个正方体的展开图，如果将它还原为正方体，那么在%s，%s，%s，%s这四条"
        "线段中，哪些线段所在直线是异面直线？"
        % (it("AB"), it("CD"), it("EF"), it("GH")))
    band(139, 396, 575, 525, 700, "s84-x9.png")
    sub("10.在本节，我们学习了平面，了解了它的基本特征以及一些利用点、直线、平面等组成"
        "立体图形的基本元素刻画这些特征的方法．类似地，直线有什么基本特征？如何刻画直线"
        "的这些基本特征？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_85(blocks):
    """8.5 空间直线、平面的平行（书内页 140–152）。

    这一节 13 页、19 张图，三个小节（8.5.1 直线与直线平行 / 8.5.2 直线与平面平行 /
    8.5.3 平面与平面平行），每小节都是「判定 + 性质」两段，定理走 `<p class="thm">`
    蓝字、基本事实走 `<b class="kw">`。

    - 文本层同样丢符号（⊄ ⊂ ∩ ≐ ⇒ 全无），正文与符号一律手打，用 f-string 拼字母，
      免得占位符个数和字母个数对不上。
    - 图 8.5-1 / 8.5-6 / 8.5-11 印在「观察 / 探究」色块里，走 bgfix + trimtop。
    - 图 8.5-12 / 8.5-13 与 8.5-14 / 8.5-15 是「两图并排、各带自己的图注」，走
      `.figrow.nat` 两格；带 (1)(2)(3) 标号的多图仍走 band + `.subrow`。
    - p149 的「判定 / 性质」三角转化图没有图号，按 band 排、不写图注。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def intro(h):
        out.append('<p class="intro">%s</p>' % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def thm(lbl, h):
        out.append('<p class="thm"><b class="kw">%s</b>　%s</p>' % (lbl, h))

    def h3num(h):
        out.append('<p class="h3num">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def note(h):
        out.append('<aside class="note">%s</aside>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def frac(n, d):
        return ('<span class="frac"><span class="fn">%s</span>'
                '<span class="fd">%s</span></span>' % (n, d))

    def subrow(items, wide=False):
        out.append('<p class="subrow%s">%s</p>'
                   % (" wide" if wide else "",
                      "".join("<span>%s</span>" % t for t in items)))

    def crop(page, x0, y0, x1, y1, name):
        return _crop(page, (x0, y0, x1, y1), name, pad=3)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def bgfix(src, rgb):
        p = str(OUT / src)
        im = Image.open(p).convert("RGB")
        px = im.load()
        w, h = im.size
        import collections
        cnt = collections.Counter()
        for xx in range(w):
            for yy in (0, 1, 2, h - 1, h - 2, h - 3):
                cnt[px[xx, yy]] += 1
        for yy in range(h):
            for xx in (0, 1, 2, w - 1, w - 2, w - 3):
                cnt[px[xx, yy]] += 1
        bg = cnt.most_common(1)[0][0]
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if abs(r - bg[0]) <= 26 and abs(g - bg[1]) <= 26 and abs(b - bg[2]) <= 26:
                    px[xx, yy] = rgb
        im.save(p)
        return src

    def trimtop(src, rgb):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        y = 0
        while y < h - 2:
            n = 0
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - rgb[0]) > 12 or abs(g - rgb[1]) > 12 or abs(b - rgb[2]) > 12:
                    n += 1
            if n > w * 0.8:
                y += 1
            else:
                break
        if y:
            im.crop((0, y, w, h)).save(q)
        return src

    def band(page, x0, y0, x1, y1, name, cap_text=None, cap_px=810):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def inband(page, x0, y0, x1, y1, name, rgb=None, cap_text=None, cap_px=600):
        """色块里的一条图：裁 → 底色换成 CSS 色块底色 → 裁掉顶边阴影条 → 图 + 图注。"""
        src = crop(page, x0, y0, x1, y1, name)
        if rgb:
            bgfix(src, rgb)
            trimtop(src, rgb)
        out.append('<figure class="fig in"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap" style="margin:6px 0&nbsp;14px;text-indent:0">'
                       '%s</p>' % cap_text)
        return src

    def side(page, x0, y0, x1, y1, name, cap_text, cap_px=420):
        src = crop(page, x0, y0, x1, y1, name)
        cap = '<p class="figcap">%s</p>' % cap_text if cap_text else ""
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                   % (src, wof(src, cap_px), cap))
        return src

    def pair(a, b):
        """两图并排、各带自己图注（8.5-12/13、8.5-14/15）。"""
        out.append('<div class="figrow nat">')
        for (page, x0, y0, x1, y1, name, cap) in (a, b):
            src = crop(page, x0, y0, x1, y1, name)
            out.append('<div class="fc"><figure class="fig">'
                       '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                       '<p class="figcap">%s</p></div>' % (src, wof(src, 380), cap))
        out.append('</div>')

    def h2crop(page, rect, name):
        t = _crop(page, rect, name, pad=2)
        out.append('<h2 class="sub"><img src="%s" style="height:31px;width:auto" '
                   'alt="小节标题"></h2>' % t)

    # ── p140 ──────────────────────────────────────────────────────────────
    intro("在平面几何的学习中，我们研究过两条直线的位置关系，重点研究了两条直线平行，"
          "得到了这种特殊位置关系的性质，以及判定两条直线平行的定理．类似地，空间中直线、"
          "平面间的平行关系在生产和生活中有着广泛的应用，也是我们要重点研究的内容．"
          "本节我们研究空间中直线、平面的平行关系，重点研究这些平行关系的判定和性质．")

    h2crop(140, (58, 294, 292, 336), "s85-h1.png")

    para("我们知道，在同一平面内，不相交的两条直线是平行直线，并且当两条直线都与第三条"
         "直线平行时，这两条直线互相平行．在空间中，是否也有类似的结论？")

    out.append('<div class="box observe"><div class="tag">观察</div>')
    inband(140, 406, 424, 520, 497, "s85-1.png", (234, 244, 251), "图 8.5-1", 240)
    out.append(f'<p>如图8.5-1，在长方体{it("ABCD")}-{it("A′B′C′D′")}中，'
               f'{it("DC")}∥{it("AB")}，{it("A′B′")}∥{it("AB")}．'
               f'{it("DC")}与{it("A′B′")}平行吗？</p>')
    out.append('<p>观察你所在的教室，你能找到类似的实例吗？</p>')
    out.append('</div>')

    side(140, 362, 548, 538, 701, "s85-2.png", "图 8.5-2")
    para(f"可以发现，{it('DC')}∥{it('A′B′')}．再观察我们所在的教室（图8.5-2），"
         f"黑板边所在直线{it('AA′')}和门框所在直线{it('CC′')}都平行于墙与墙的交线"
         f"{it('BB′')}，那么{it('CC′')}∥{it('AA′')}．这说明空间中的平行直线具有与"
         f"平面内的平行直线类似的性质．我们把它作为基本事实．")

    para(f"{_kw('基本事实 4')}　平行于同一条直线的两条直线平行．")
    para("基本事实4表明，空间中平行于同一条直线的所有直线都互相平行．它给出了判断空间两"
         "条直线平行的依据．基本事实4表述的性质通常叫做平行线的传递性．")

    # ── p141 ──────────────────────────────────────────────────────────────
    example(f'<span class="no">例 1</span><span class="stem">如图8.5-3，空间四边形'
            f'{it("ABCD")}中，{it("E")}，{it("F")}，{it("G")}，{it("H")}分别是边'
            f'{it("AB")}，{it("BC")}，{it("CD")}，{it("DA")}的中点．求证：四边形'
            f'{it("EFGH")}是平行四边形．</span>')
    side(141, 405, 48, 515, 150, "s85-3.png", "图 8.5-3")
    para(f"分析：要证明四边形{it('EFGH')}是平行四边形，只需证明它的一组对边平行且相等．"
         f"而{it('EH')}，{it('FG')}分别是△{it('ABD')}和△{it('CBD')}的中位线，从而它们"
         f"都与{it('BD')}平行且等于{it('BD')}的一半．应用基本事实4，即可证明"
         f"{it('EH')}≐{it('FG')}．")
    sol(f"证明：连接{it('BD')}．")
    sub(f"∵ {it('EH')}是△{it('ABD')}的中位线，")
    sub(f"∴ {it('EH')}∥{it('BD')}，且{it('EH')}={frac('1', '2')}{it('BD')}．")
    note(f"在本例中，如果再加上条件{it('AC')}={it('BD')}，那么四边形{it('EFGH')}"
         f"是什么图形？")
    sub(f"同理　{it('FG')}∥{it('BD')}，且{it('FG')}={frac('1', '2')}{it('BD')}．")
    sub(f"∴ {it('EH')}≐{it('FG')}．")
    sub(f"∴ 四边形{it('EFGH')}是平行四边形．")

    out.append('<div class="box think"><div class="tag">思考</div>')
    out.append('<p>在平面内，如果一个角的两边与另一个角的两边分别对应平行，那么这两个角'
               '相等或互补．在空间中，这一结论是否仍然成立呢？</p>')
    out.append('</div>')

    para("与平面中的情况类似，当空间中两个角的两条边分别对应平行时，这两个角有如图"
         "8.5-4所示的两种位置．")
    band(141, 106, 500, 447, 630, "s85-4.png")
    subrow(("（1）", "（2）"))
    out.append('<p class="figcap">图 8.5-4</p>')

    para(f"对于图8.5-4（1），我们可以构造两个全等三角形，使∠{it('BAC')}和"
         f"∠{it('B′A′C′')}是它们的对应角，从而证明∠{it('BAC')}=∠{it('B′A′C′')}．")
    para(f"如图8.5-5，分别在∠{it('BAC')}和∠{it('B′A′C′')}的两边上截取{it('AD')}，"
         f"{it('AE')}和{it('A′D′')}，{it('A′E′')}，使得{it('AD')}={it('A′D′')}，"
         f"{it('AE')}={it('A′E′')}．连接{it('AA′')}，{it('DD′')}，{it('EE′')}，"
         f"{it('DE')}，{it('D′E′')}．")

    # ── p142 ──────────────────────────────────────────────────────────────
    side(142, 400, 54, 540, 182, "s85-5.png", "图 8.5-5")
    sub(f"∵ {it('AD')}≐{it('A′D′')}，∴ 四边形{it("ADD′A′")}是平行四边形．")
    sub(f"∴ {it('AA′')}≐{it('DD′')}．")
    sub(f"同理可证　{it('AA′')}≐{it('EE′')}．")
    sub(f"∴ {it('DD′')}≐{it('EE′')}．")
    sub(f"∴ 四边形{it("DD′E′E")}是平行四边形．")
    sub(f"∴ {it('DE')}={it('D′E′')}．")
    sub(f"∴ △{it('ADE')}≌△{it("A′D′E′")}．")
    sub(f"∴ ∠{it('BAC')}=∠{it('B′A′C′')}．")
    para("对于图8.5-4（2）的情形，请同学们自己给出证明．")
    para("这样，我们就得到了下面的定理：")
    thm("定理", "如果空间中两个角的两条边分别对应平行，那么这两个角相等或互补．")

    drill("练习")
    sub("1.如图，把一张矩形纸片对折几次，然后打开，得到的折痕互相平行吗？为什么？")
    band(142, 140, 352, 462, 450, "s85-x12.png")
    sub(f"2.如图，在长方体{it("ABCD-A′B′C′D′")}中，与棱{it('AA′')}平行的棱共有几条？"
        f"分别是什么？")
    sub(f"3.如图，{it('AA′')}，{it('BB′')}，{it('CC′')}不共面，且{it('AA′')}≐"
        f"{it('BB′')}，{it('BB′')}≐{it('CC′')}．求证：△{it('ABC')}≌△"
        f"{it('A′B′C′')}．")
    band(142, 140, 500, 462, 651, "s85-x34.png")
    sub(f"4.如图，在四面体{it('A')}-{it('BCD')}中，{it('E')}，{it('F')}，{it('G')}分别"
        f"为{it('AB')}，{it('AC')}，{it('AD')}上的点．若{it('EF')}∥{it('BC')}，"
        f"{it('FG')}∥{it('CD')}，则△{it('EFG')}和△{it('BCD')}有什么关系？为什么？")

    h2crop(142, (58, 708, 292, 752), "s85-h2.png")

    # ── p143 ──────────────────────────────────────────────────────────────
    para("在直线与平面的位置关系中，平行是一种非常重要的关系．它不仅应用广泛，而且是"
         "学习平面与平面平行的基础．")
    para("怎样判定直线与平面平行呢？根据定义，判定直线与平面是否平行，只需判定直线与"
         "平面有没有公共点．但是，直线是无限延伸的，平面是无限延展的，如何保证直线与平面"
         "没有公共点呢？")

    out.append('<div class="box observe"><div class="tag">观察</div>')
    out.append('<p>如图8.5-6（1），门扇的两边是平行的．当门扇绕着一边转动时，另一边与墙面'
               '有公共点吗？此时门扇转动的一边与墙面平行吗？</p>')
    inband(143, 100, 224, 470, 384, "s85-6.png", (234, 244, 251), None, 640)
    subrow(("（1）", "（2）"))
    out.append('<p class="figcap" style="text-indent:0">图 8.5-6</p>')
    out.append(f'<p>如图8.5-6（2），将一块矩形硬纸板{it("ABCD")}平放在桌面上，把这块'
               f'纸板绕边{it("DC")}转动．在转动的过程中（{it("AB")}离开桌面），'
               f'{it("DC")}的对边{it("AB")}与桌面有公共点吗？边{it("AB")}与桌面平行吗？'
               f'</p>')
    out.append('</div>')

    para(f"可以发现，无论门扇转动到什么位置，因为转动的一边与固定的一边总是平行的，所以"
         f"它与墙面是平行的；硬纸板的边{it('AB')}与{it('DC')}平行，只要边{it('DC')}"
         f"紧贴着桌面，边{it('AB')}转动时就不可能与桌面有公共点，所以它与桌面平行．")
    para("一般地，我们有直线与平面平行的判定定理：")
    thm("定理", "如果平面外一条直线与此平面内的一条直线平行，那么该直线与此平面平行．")
    note("定理告诉我们，可以通过直线间的平行，得到直线与平面平行．这是处理空间位置关系的"
         "一种常用方法，即将直线与平面的平行关系（空间问题）转化为直线间的平行关系"
         "（平面问题）．")
    para("它可以用符号表示：")
    eq(f"{it('a')}⊄α，{it('b')}⊂α，且{it('a')}∥{it('b')}⇒{it('a')}∥α．")
    para("这一定理在现实生活中有许多应用．例如，安装矩形镜子时，为了使镜子的上边框与"
         "天花板平行，只需镜子的上边框与天花板和墙面的交线平行，就是应用了这个判定定理．"
         "你还能举出其他一些应用实例吗？")

    # ── p144 ──────────────────────────────────────────────────────────────
    example('<span class="no">例 2</span><span class="stem">求证：空间四边形相邻两边中点的'
            '连线平行于经过另外两边的平面．</span>')
    side(144, 420, 50, 540, 131, "s85-7.png", "图 8.5-7")
    para(f"已知：如图8.5-7，空间四边形{it('ABCD')}中，{it('E')}，{it('F')}分别是"
         f"{it('AB')}，{it('AD')}的中点．")
    para(f"求证：{it('EF')}∥平面{it('BCD')}．")
    sol(f"证明：连接{it('BD')}．")
    sub(f"∵ {it('AE')}={it('EB')}，{it('AF')}={it('FD')}，")
    sub(f"∴ {it('EF')}∥{it('BD')}．")
    note("今后要证明一条直线与一个平面平行，只要在这个平面内找出一条与此直线平行的直线"
         "就可以了．")
    sub(f"又　{it('EF')}⊄平面{it('BCD')}，{it('BD')}⊂平面{it('BCD')}，")
    sub(f"∴ {it('EF')}∥平面{it('BCD')}．")

    para("前面，我们利用平面内的直线与平面外的直线平行，得到了判定平面外的直线与此平面"
         "平行的方法，即得到了一条直线与平面平行的充分条件．反过来，如果一条直线与一个"
         "平面平行，能推出哪些结论呢？这就是要研究直线与平面平行的性质，也就是研究直线"
         "与平面平行的必要条件．")
    para(f"下面我们研究在直线{it('a')}平行于平面α的条件下，直线{it('a')}与平面α内的"
         f"直线的位置关系．")
    side(144, 398, 384, 515, 452, "s85-8.png", "图 8.5-8")
    para(f"如图8.5-8，由定义，如果直线{it('a')}∥平面α，那么{it('a')}与α无公共点，即"
         f"{it('a')}与α内的任何直线都无公共点．这样，平面α内的直线与平面α外的直线"
         f"{it('a')}只能是异面或者平行的关系．那么，在什么条件下，平面α内的直线与直线"
         f"{it('a')}平行呢？下面我们来分析一下：")
    para(f"假设{it('a')}与α内的直线{it('b')}平行，那么由基本事实的推论3，过直线"
         f"{it('a')}，{it('b')}有唯一的平面β．这样，我们可以把直线{it('b')}看作过直线"
         f"{it('a')}的平面β与平面α的交线．于是可得如下结论：过直线{it('a')}的平面β与"
         f"平面α相交于{it('b')}，则{it('a')}∥{it('b')}．")
    para("下面，我们来证明这一结论．")
    side(144, 378, 574, 540, 652, "s85-9.png", "图 8.5-9")
    para(f"如图8.5-9，已知{it('a')}∥α，{it('a')}⊂β，α∩β={it('b')}．")
    para(f"求证：{it('a')}∥{it('b')}．")
    sol(f"证明：∵ α∩β={it('b')}，")
    sub(f"∴ {it('b')}⊂α．")
    sub(f"又　{it('a')}∥α，")
    sub(f"∴ {it('a')}与{it('b')}无公共点．")
    sub(f"又　{it('a')}⊂β，{it('b')}⊂β，∴ {it('a')}∥{it('b')}．")
    para("这样，我们就得到了直线与平面平行的性质定理：")
    thm("定理", "一条直线与一个平面平行，如果过该直线的平面与此平面相交，那么该直线与"
               "交线平行．")

    # ── p145 ──────────────────────────────────────────────────────────────
    para("直线与平面平行的性质定理揭示了直线与平面平行中蕴含着直线与直线平行，这也给出了"
         "一种作平行线的方法．")
    example(f'<span class="no">例 3</span><span class="stem">如图8.5-10（1）所示的一块'
            f'木料中，棱{it("BC")}平行于面{it("A′C′")}．</span>')
    sub(f"（1）要经过面{it('A′C′')}内的一点{it('P')}和棱{it('BC')}将木料锯开，在木料"
        f"表面应该怎样画线？")
    sub(f"（2）所画的线与平面{it('AC')}是什么位置关系？")
    para(f"分析：要经过面{it('A′C′')}内的一点{it('P')}和棱{it('BC')}将木料锯开，实际上"
         f"是经过{it('BC')}及{it('BC')}外一点{it('P')}作截面，也就需要找出所作的截面与"
         f"相关平面的交线．我们可以依据直线与平面平行的性质定理、基本事实4和推论1画出"
         f"所需要的线段．")
    band(145, 135, 284, 450, 362, "s85-10.png")
    subrow(("（1）", "（2）"))
    out.append('<p class="figcap">图 8.5-10</p>')
    sol(f"解：（1）如图8.5-10（2），在平面{it('A′C′')}内，过点{it('P')}作直线"
        f"{it('EF')}，使{it('EF')}∥{it('B′C′')}，并分别交棱{it('A′B′')}，"
        f"{it('D′C′')}于点{it('E')}，{it('F')}．连接{it('BE')}，{it('CF')}，则"
        f"{it('EF')}，{it('BE')}，{it('CF')}就是应画的线．")
    sub(f"（2）因为棱{it('BC')}平行于平面{it('A′C′')}，平面{it('BC′')}与平面"
        f"{it('A′C′')}相交于{it('B′C′')}，所以{it('BC')}∥{it('B′C′')}．由（1）知，"
        f"{it('EF')}∥{it('B′C′')}，所以{it('EF')}∥{it('BC')}．而{it('BC')}在平面"
        f"{it('AC')}内，{it('EF')}在平面{it('AC')}外，所以{it('EF')}∥平面{it('AC')}．")
    para(f"显然，{it('BE')}，{it('CF')}都与平面{it('AC')}相交．")

    drill("练习")
    sub(f"1.如图，在长方体{it("ABCD-A′B′C′D′")}中，")
    sub(f"（1）与{it('AB')}平行的平面是<span class=\"nb\">＿＿＿＿；</span>")
    sub(f"（2）与{it('AA′')}平行的平面是<span class=\"nb\">＿＿＿＿；</span>")
    sub(f"（3）与{it('AD')}平行的平面是<span class=\"nb\">＿＿＿＿．</span>")
    band(145, 145, 642, 462, 767, "s85-x56.png")

    # ── p146 ──────────────────────────────────────────────────────────────
    sub(f"2.如上页图，在正方体{it("ABCD-A₁B₁C₁D₁")}中，{it('E')}为{it('DD₁')}的中"
        f"点，判断{it('BD₁')}与平面{it('AEC')}的位置关系，并说明理由．")
    sub("3.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub(f"（1）如果直线{it('a')}∥{it('b')}，那么{it('a')}平行于经过{it('b')}的任何"
        f"平面．（\u3000\u3000）")
    sub(f"（2）如果直线{it('a')}和平面α满足{it('a')}∥α，那么{it('a')}与α内的任何"
        f"直线平行．（\u3000\u3000）")
    sub(f"（3）如果直线{it('a')}，{it('b')}和平面α满足{it('a')}∥α，{it('b')}∥α，"
        f"那么{it('a')}∥{it('b')}．（\u3000\u3000）")
    side(146, 438, 126, 540, 208, "s85-x4.png", None, 300)
    sub(f"（4）如果直线{it('a')}，{it('b')}和平面α满足{it('a')}∥{it('b')}，"
        f"{it('a')}∥α，{it('b')}⊄α，那么{it('b')}∥α．（\u3000\u3000）")
    sub(f"4.如图，α∩β={it('a')}，{it('b')}⊂α，{it('c')}⊂β，{it('b')}∥{it('c')}，"
        f"求证{it('a')}∥{it('b')}∥{it('c')}．")

    h2crop(146, (58, 226, 292, 272), "s85-h3.png")

    para("我们首先讨论平面与平面平行的判定问题．")
    para("类似于研究直线与平面平行的判定，我们自然想到要把平面与平面平行的问题转化为"
         "直线与平面平行的问题．根据平面与平面平行的定义，可以发现，因为两个平行平面没有"
         "公共点，所以一个平面内的任意一条直线都与另一个平面没有公共点．也就是说，如果"
         "两个平面平行，那么一个平面内的任意一条直线都与另一个平面平行．因为这个定义给出"
         "了两个平面平行的充要条件，所以可以想到，如果一个平面内的任意一条直线都与另一个"
         "平面平行，那么这两个平面一定平行．")
    para("如何判定一个平面内的任意一条直线都平行于另一个平面呢？有没有更简便的方法？")

    out.append('<div class="box explore"><div class="tag">探究</div>')
    out.append('<p>根据基本事实的推论2，3，过两条平行直线或两条相交直线，有且只有一个'
               '平面．由此可以想到，如果一个平面内有两条平行或相交的直线都与另一个平面'
               '平行，是否就能使这两个平面平行？</p>')
    out.append(f'<p>我们可以借助以下两个实例进行观察．如图8.5-11（1），{it("a")}和'
               f'{it("b")}分别是矩形硬纸片的两条对边所在直线，它们都和桌面平行，那么'
               f'硬纸片和桌面平行吗？如图8.5-11（2），{it("c")}和{it("d")}分别是三角尺'
               f'相邻两边所在直线，它们都和桌面平行，那么三角尺和桌面平行吗？</p>')
    inband(146, 105, 620, 470, 706, "s85-11.png", (232, 242, 240), None, 640)
    subrow(("（1）", "（2）"))
    out.append('<p class="figcap" style="text-indent:0">图 8.5-11</p>')
    out.append('</div>')

    # ── p147 ──────────────────────────────────────────────────────────────
    para(f"如果一个平面内有两条平行直线与另一个平面平行，这两个平面不一定平行．我们"
         f"借助长方体模型来说明．如图8.5-12，在平面{it("A′ADD′")}内画一条与"
         f"{it('A′A')}平行的直线{it('EF')}，显然{it('A′A')}与{it('EF')}都平行于"
         f"平面{it("D′DCC′")}，但这两条平行直线所在的平面{it("A′ADD′")}与平面"
         f"{it("D′DCC′")}相交．")
    pair((147, 75, 148, 210, 230, "s85-12.png", "图 8.5-12"),
         (147, 228, 148, 362, 230, "s85-13.png", "图 8.5-13"))
    note("两条相交直线和两条平行直线都可以确定一个平面．为什么可以利用两条相交直线判定"
         "两个平面平行，而不能利用两条平行直线呢？你能从向量的角度解释吗？")
    para(f"如果一个平面内有两条相交直线与另一个平面平行，这两个平面是平行的．如图"
         f"8.5-13的长方体模型中，平面{it('ABCD')}内两条相交直线{it('AC')}，"
         f"{it('BD')}分别与平面{it("A′B′C′D′")}内两条相交直线{it('A′C′')}，"
         f"{it('B′D′')}平行．由直线与平面平行的判定定理可知，这两条相交直线"
         f"{it('AC')}，{it('BD')}都与平面{it("A′B′C′D′")}平行．此时，平面"
         f"{it('ABCD')}平行于平面{it("A′B′C′D′")}．")
    para("一般地，我们有如下平面与平面平行的判定定理（图8.5-14）：")
    thm("定理", "如果一个平面内的两条相交直线与另一个平面平行，那么这两个平面平行．")
    para("它可以用符号表示为")
    eq(f"{it('a')}⊂β，{it('b')}⊂β，{it('a')}∩{it('b')}={it('P')}，{it('a')}∥α，"
       f"{it('b')}∥α⇒β∥α．")
    pair((147, 120, 492, 255, 583, "s85-14.png", "图 8.5-14"),
         (147, 308, 474, 465, 583, "s85-15.png", "图 8.5-15"))
    para("这个定理告诉我们，可以由直线与平面平行判定平面与平面平行．如，工人师傅将水平"
         "仪在桌面上交叉放置两次，如果水平仪的气泡两次都在中央，就能判断桌面是水平的，"
         "就是应用了这个判定定理．")
    example(f'<span class="no">例 4</span><span class="stem">已知正方体'
            f'{it("ABCD-A₁B₁C₁D₁")}（图8.5-16），求证：平面{it("AB₁D₁")}∥平面'
            f'{it("BC₁D")}．</span>')
    side(147, 405, 655, 540, 770, "s85-16.png", "图 8.5-16")
    sol(f"证明：∵ {it("ABCD-A₁B₁C₁D₁")}为正方体，")

    # ── p148 ──────────────────────────────────────────────────────────────
    sub(f"∴ {it('D₁C₁')}≐{it('A₁B₁')}，{it('AB')}≐{it('A₁B₁')}．")
    sub(f"∴ {it('D₁C₁')}≐{it('AB')}．")
    sub(f"∴ 四边形{it("D₁C₁BA")}为平行四边形．")
    sub(f"∴ {it('D₁A')}∥{it('C₁B')}．")
    sub(f"又　{it('D₁A')}⊄平面{it("BC₁D")}，{it('C₁B')}⊂平面{it("BC₁D")}，∴ "
        f"{it('D₁A')}∥平面{it("BC₁D")}．")
    sub(f"同理　{it('D₁B₁')}∥平面{it("BC₁D")}．")
    sub(f"又　{it('D₁A')}∩{it('D₁B₁')}={it('D₁')}，∴ 平面{it("AB₁D₁")}∥平面"
        f"{it("BC₁D")}．")

    para("下面我们研究平面与平面平行的性质，也就是以平面与平面平行为条件，探究可以推出"
         "哪些结论．")
    para("根据已有的研究经验，我们先探究两个平行平面内的直线具有什么位置关系．")
    side(148, 415, 300, 540, 382, "s85-17.png", "图 8.5-17")
    para(f"如图8.5-17，借助长方体模型，我们看到，{it('B′D′')}所在的平面{it('A′C′')}"
         f"与平面{it('AC')}平行，所以{it('B′D′')}与平面{it('AC')}没有公共点．也就是说，"
         f"{it('B′D′')}与平面{it('AC')}内的所有直线没有公共点．因此，直线{it('B′D′')}"
         f"与平面{it('AC')}内的所有直线要么是异面直线，要么是平行直线．")
    para(f"分别位于两个平行平面内的两条直线什么时候平行呢？我们仍然依据基本事实的推论"
         f"进行分析：如果α∥β，{it('a')}⊂α，{it('b')}⊂β，且{it('a')}∥{it('b')}，"
         f"那么过{it('a')}，{it('b')}有且只有一个平面γ．这样，我们可以把直线{it('a')}，"
         f"{it('b')}看作平面γ与平面α，β的交线．于是可以猜想：两个平行平面同时与第三个"
         f"平面相交，所得的两条交线平行．")
    para("下面，我们来证明这个结论．")
    side(148, 405, 548, 540, 659, "s85-18.png", "图 8.5-18")
    para(f"如图8.5-18，平面α∥β，平面γ分别与平面α，β相交于直线{it('a')}，"
         f"{it('b')}．")
    sub(f"∵ α∩γ={it('a')}，β∩γ={it('b')}，∴ {it('a')}⊂α，{it('b')}⊂β．")
    sub("又　α∥β，")
    sub(f"∴ {it('a')}，{it('b')}没有公共点．又　{it('a')}，{it('b')}同在平面γ内，∴ "
        f"{it('a')}∥{it('b')}．")
    para("我们把这个结论作为两个平面平行的性质定理．")
    thm("定理", "两个平面平行，如果另一个平面与这两个平面相交，那么两条交线平行．")

    # ── p149 ──────────────────────────────────────────────────────────────
    para("这个定理告诉我们，可以由平面与平面平行得出直线与直线平行．")
    para("如果直线不在两个平行平面内，或者第三个平面不与这两个平面相交，以两个平面平行"
         "为条件，你还能得出哪些结论？")
    example('<span class="no">例 5</span><span class="stem">求证：夹在两个平行平面间的'
            '平行线段相等．</span>')
    side(149, 415, 130, 540, 224, "s85-19.png", "图 8.5-19")
    para(f"如图8.5-19，α∥β，{it('AB')}∥{it('CD')}，且{it('A')}∈α，{it('C')}∈α，"
         f"{it('B')}∈β，{it('D')}∈β，求证{it('AB')}={it('CD')}．")
    sol(f"证明：过平行线{it('AB')}，{it('CD')}作平面γ，与平面α和β分别相交于"
        f"{it('AC')}和{it('BD')}．")
    sub("∵ α∥β，")
    sub(f"∴ {it('BD')}∥{it('AC')}．")
    sub(f"又　{it('AB')}∥{it('CD')}，")
    sub(f"∴ 四边形{it('ABDC')}是平行四边形．")
    sub(f"∴ {it('AB')}={it('CD')}．")
    para("从本节的讨论可以看到，由直线与直线平行可以判定直线与平面平行；由直线与平面平行"
         "的性质可以得到直线与直线平行；由直线与平面平行可以判定平面与平面平行；由平面与"
         "平面平行的定义及性质可以得到直线与平面平行、直线与直线平行．这种直线、平面之间"
         "位置关系的相互转化是立体几何中的重要思想方法．")
    band(149, 88, 444, 495, 516, "s85-20.png")

    drill("练习")
    sub("1.判断下列命题是否正确．若正确，则说明理由；若错误，则举出反例．")
    sub(f"（1）已知平面α，β和直线{it('m')}，{it('n')}，若{it('m')}⊂α，{it('n')}⊂α，"
        f"{it('m')}∥β，{it('n')}∥β，则α∥β．")
    sub("（2）若一个平面α内两条不平行的直线都平行于另一平面β，则α∥β．")
    sub("（3）平行于同一条直线的两个平面平行．")
    sub("（4）平行于同一个平面的两个平面平行．")
    sub("（5）一条直线与两个平行平面中的一个相交，则必与另一个相交．")
    sub("2.平面α与平面β平行的充分条件可以是（\u3000\u3000）．")
    sub("（A）α内有无穷多条直线都与β平行")
    sub(f"（B）直线{it('a')}∥α，{it('a')}∥β，且直线{it('a')}不在α内，也不在β内")
    sub(f"（C）直线{it('a')}⊂α，直线{it('b')}⊂β，且{it('a')}∥β，{it('b')}∥α")
    sub("（D）α内的任何一条直线都与β平行")

    # ── p150 ──────────────────────────────────────────────────────────────
    sub(f"3.如图，在正方体{it("ABCD-A₁B₁C₁D₁")}中，{it('M')}，{it('N')}，{it('E')}，"
        f"{it('F')}分别是棱{it('A₁B₁')}，{it('A₁D₁')}，{it('B₁C₁')}，{it('C₁D₁')}的"
        f"中点．求证：平面{it('AMN')}∥平面{it('DBEF')}．")
    band(150, 140, 96, 465, 236, "s85-x78.png")
    sub(f"4.如图，平面α∥β，γ∩α={it('a')}，γ∩β={it('b')}，{it('c')}⊂β，"
        f"{it('c')}∥{it('b')}．判断{it('c')}与{it('a')}，{it('c')}与α的位置关系，并"
        f"说明理由．")

    out.append('<h1 class="sec mid">习题 8.5</h1>')
    h3num("复习巩固")
    sub("1.选择题")
    sub(f"（1）若直线{it('a')}不平行于平面α，则下列结论成立的是（\u3000\u3000）．")
    sub(f"（A）α内的所有直线都与{it('a')}异面　　（B）α内不存在与{it('a')}平行的直线")
    sub(f"（C）α内的直线都与{it('a')}相交　　（D）直线{it('a')}与平面α有公共点")
    sub(f"（2）如果直线{it('a')}∥平面α，{it('P')}∈α，那么过点{it('P')}且平行于直线"
        f"{it('a')}的直线（\u3000\u3000）．")
    sub("（A）只有一条，不在平面α内　　（B）有无数条，不一定在α内")
    sub("（C）只有一条，且在平面α内　　（D）有无数条，一定在α内")
    sub(f"2.已知平面α，β和直线{it('a')}，{it('b')}，{it('c')}，且{it('a')}∥"
        f"{it('b')}∥{it('c')}，{it('a')}⊂α，{it('b')}⊂β，{it('c')}⊂β，则α与β的位置"
        f"关系是<span class=\"nb\">＿＿＿＿．</span>")
    sub(f"3.如图，在长方体木块{it("ABCD-A₁B₁C₁D₁")}中，面{it('A₁C₁')}上有一点"
        f"{it('P')}，怎样过点{it('P')}画一条直线与棱{it('CD')}平行？")
    band(150, 150, 584, 462, 694, "s85-x34b.png")
    sub(f"4.如图，在长方体{it("ABCD-A′B′C′D′")}中，{it('E')}，{it('F')}分别是"
        f"{it('AB')}，{it('BC')}的中点，求证{it('EF')}∥{it('A′C′')}．")
    sub(f"5.如下页图，在四面体{it('D')}-{it('ABC')}中，{it('E')}，{it('F')}，{it('G')}"
        f"分别是{it('AB')}，{it('BC')}，{it('CD')}的中点，求证：")
    sub(f"（1）{it('BD')}∥平面{it('EFG')}；")

    # ── p151 ──────────────────────────────────────────────────────────────
    sub(f"（2）{it('AC')}∥平面{it('EFG')}．")
    band(151, 150, 78, 412, 210, "s85-x56b.png")
    sub(f"6.如图，{it('a')}，{it('b')}是异面直线，画出平面α，使{it('a')}⊂α，且"
        f"{it('b')}∥α，并说明理由．")
    sub(f"7.如图，α∩β={it('CD')}，α∩γ={it('EF')}，β∩γ={it('AB')}，{it('AB')}∥α，"
        f"求证{it('CD')}∥{it('EF')}．")
    band(151, 150, 259, 445, 412, "s85-x78b.png")
    sub(f"8.如图，直线{it('AA′')}，{it('BB′')}，{it('CC′')}相交于点{it('O')}，"
        f"{it('AO')}={it('A′O')}，{it('BO')}={it('B′O')}，{it('CO')}={it('C′O')}，"
        f"求证：平面{it('ABC')}∥平面{it("A′B′C′")}．")

    h3num("综合运用")
    sub(f"9.如图，{it('E')}，{it('E′')}分别为长方体{it("ABCD-A′B′C′D′")}的棱"
        f"{it('AD')}，{it('A′D′')}的中点，求证∠{it('BEC')}=∠{it("B′E′C′")}．")
    band(151, 150, 544, 445, 653, "s85-x910.png")
    sub(f"10.如图，{it('AB')}∥α，{it('AC')}∥{it('BD')}，{it('C')}∈α，{it('D')}∈α，"
        f"求证{it('AC')}={it('BD')}．")
    sub("11.已知平面外的两条平行直线中的一条平行于这个平面，求证：另一条也平行于这个"
        "平面．")
    sub(f"12.一木块如下页图所示，点{it('P')}在平面{it('VAC')}内，过点{it('P')}将木块"
        f"锯开，使截面平行于直线{it('VB')}和{it('AC')}，在木块表面应该怎样画线？")

    # ── p152 ──────────────────────────────────────────────────────────────
    band(152, 170, 56, 445, 205, "s85-x1213.png")
    sub(f"13.如图，α∥β∥γ，直线{it('a')}与{it('b')}分别交α，β，γ于点{it('A')}，"
        f"{it('B')}，{it('C')}和点{it('D')}，{it('E')}，{it('F')}，求证"
        f"{frac('AB', 'BC')}={frac('DE', 'EF')}．")

    h3num("拓广探索")
    side(152, 415, 288, 515, 392, "s85-x14.png", None, 300)
    sub(f"14.如图，{it('a')}，{it('b')}是异面直线，{it('a')}⊂α，{it('a')}∥β，"
        f"{it('b')}⊂β，{it('b')}∥α，求证α∥β．")
    sub(f"15.如图，透明塑料制成的长方体容器{it("ABCD-A₁B₁C₁D₁")}内灌进一些水，固定"
        f"容器底面一边{it('BC')}于地面上，再将容器倾斜．随着倾斜度的不同，有下面五个"
        f"命题：")
    sub("（1）有水的部分始终呈棱柱形；")
    sub("（2）没有水的部分始终呈棱柱形；")
    sub(f"（3）水面{it('EFGH')}所在四边形的面积为定值；")
    sub(f"（4）棱{it('A₁D₁')}始终与水面所在平面平行；")
    sub(f"（5）当容器倾斜如图（3）所示时，{it('BE')}·{it('BF')}是定值．")
    para("其中所有正确命题的序号是<span class=\"nb\">＿＿＿＿，</span>为什么？")
    band(152, 118, 484, 490, 650, "s85-x15.png")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_861(blocks):
    """8.6.1 直线与直线垂直（书内页 153–155）。

    8.6 全节 26 页（153–178），按教材自己的两级小节拆页：8.6.1 / 8.6.2 / 8.6.3
    各一页，习题 8.6 挂在 8.6.3 页尾（与 8.5 同款）。这一页是 8.6.1。

    - 文本层同样丢符号（⊥ ∥ ≐ ⇒ 全无），正文与符号一律手打，f-string 拼字母。
    - 图 8.6-1 印在「观察」蓝色块里，走 bgfix + trimtop；图 8.6-5 是 (1)(2) 双图，
      印刷标号与图形同一行坐标，裁图会切字，故两图分裁 + `.subrow` 补标号。
    - 练习 2、3 的两张图带印刷「（第 2 题）（第 3 题）」，直接裁进图里，页面不再写图注。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def intro(h):
        out.append('<p class="intro">%s</p>' % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def note(h):
        out.append('<aside class="note">%s</aside>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def subrow(items, wide=False):
        out.append('<p class="subrow%s">%s</p>'
                   % (" wide" if wide else "",
                      "".join("<span>%s</span>" % t for t in items)))

    def crop(page, x0, y0, x1, y1, name, pad=3):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def bgfix(src, rgb):
        p = str(OUT / src)
        im = Image.open(p).convert("RGB")
        px = im.load()
        w, h = im.size
        import collections
        cnt = collections.Counter()
        for xx in range(w):
            for yy in (0, 1, 2, h - 1, h - 2, h - 3):
                cnt[px[xx, yy]] += 1
        for yy in range(h):
            for xx in (0, 1, 2, w - 1, w - 2, w - 3):
                cnt[px[xx, yy]] += 1
        bg = cnt.most_common(1)[0][0]
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if abs(r - bg[0]) <= 26 and abs(g - bg[1]) <= 26 and abs(b - bg[2]) <= 26:
                    px[xx, yy] = rgb
        im.save(p)
        return src

    def trimtop(src, rgb):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        y = 0
        while y < h - 2:
            n = 0
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - rgb[0]) > 12 or abs(g - rgb[1]) > 12 or abs(b - rgb[2]) > 12:
                    n += 1
            if n > w * 0.8:
                y += 1
            else:
                break
        if y:
            im.crop((0, y, w, h)).save(q)
        return src

    def band(page, x0, y0, x1, y1, name, cap_text=None, cap_px=810):
        src = crop(page, x0, y0, x1, y1, name)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def inband(page, x0, y0, x1, y1, name, rgb=None, cap_text=None, cap_px=600):
        src = crop(page, x0, y0, x1, y1, name)
        if rgb:
            bgfix(src, rgb)
            trimtop(src, rgb)
        out.append('<figure class="fig in"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap" style="margin:6px 0&nbsp;14px;text-indent:0">'
                       '%s</p>' % cap_text)
        return src

    def side(page, x0, y0, x1, y1, name, cap_text, cap_px=420, pad=12):
        src = crop(page, x0, y0, x1, y1, name, pad)
        cap = '<p class="figcap">%s</p>' % cap_text if cap_text else ""
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                   % (src, wof(src, cap_px), cap))
        return src

    def row(items, cap=None, caps=None):
        """一行并排若干图。印刷标号裁进图里的不给 caps；标号是独立文字行的由 caps 逐图补。"""
        out.append('<div class="figrow nat">')
        for k, (page, x0, y0, x1, y1, name) in enumerate(items):
            src = crop(page, x0, y0, x1, y1, name)
            cc = ('<p class="figcap">%s</p>' % caps[k]) if caps else ""
            out.append('<div class="fc"><figure class="fig">'
                       '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                       % (src, wof(src, 320), cc))
        out.append('</div>')
        if cap:
            out.append('<p class="figcap">%s</p>' % cap)

    def h2crop(page, rect, name):
        t = _crop(page, rect, name, pad=2)
        out.append('<h2 class="sub"><img src="%s" style="height:31px;width:auto" '
                   'alt="小节标题"></h2>' % t)

    # ── p153 ──────────────────────────────────────────────────────────────
    intro("与平行关系类似，垂直也是空间直线、平面之间的一种特殊位置关系，它在研究空间图形"
          "问题中具有重要的作用．类比平行关系的研究过程，本节将研究空间直线、平面之间的"
          "垂直关系，重点研究这些垂直关系的判定和性质．")

    # 这一页的页题就是「8.6.1 直线与直线垂直」，h1 由模板给出，不再重复裁标题
    para("空间两条直线的位置关系有三种：平行直线、相交直线和异面直线．在初中我们已经研究"
         "了平行直线和相交直线．本节我们主要研究异面直线，首先研究如何刻画两条异面直线的"
         "位置关系．")

    out.append('<div class="box observe"><div class="tag">观察</div>')
    inband(153, 396, 398, 522, 510, "s86-1.png", (234, 244, 251), "图 8.6-1", 250)
    out.append(f'<p>如图8.6-1，在正方体{it("ABCD")}-{it("A′B′C′D′")}中，直线'
               f'{it("A′C′")}与直线{it("AB")}，直线{it("A′D′")}与直线{it("AB")}都是'
               f'异面直线，直线{it("A′C′")}与{it("A′D′")}相对于直线{it("AB")}的位置'
               f'相同吗？如果不同，如何表示这种差异呢？</p>')
    out.append('</div>')

    para("我们知道，平面内两条直线相交形成4个角，其中不大于90°的角称为这两条直线所成的角"
         "（或夹角），它刻画了一条直线相对于另一条直线倾斜的程度．类似地，我们也可以用"
         "“异面直线所成的角”来刻画两条异面直线的位置关系．")
    note("研究异面直线所成的角，就是通过平移把异面直线转化为相交直线．这是研究空间图形的"
         "一种基本思路，即把空间图形问题转化为平面图形问题．")
    para(f"如图8.6-2，已知两条异面直线{it('a')}，{it('b')}，经过空间任一点{it('O')}分别"
         f"作直线{it('a′')}∥{it('a')}，{it('b′')}∥{it('b')}，我们把直线{it('a′')}与"
         f"{it('b′')}所成的角叫做异面直线{it('a')}与{it('b')}所成的角（或夹角）．")
    band(153, 110, 676, 340, 759, "s86-2.png", "图 8.6-2")

    # ── p154 ──────────────────────────────────────────────────────────────
    para(f"如果两条异面直线所成的角是直角，那么我们就说这两条异面直线互相垂直．直线"
         f"{it('a')}与直线{it('b')}垂直，记作{it('a')}⊥{it('b')}．")

    out.append('<div class="box think side"><div class="tag">思考</div>'
               f'<p>直线{it("a")}，{it("b")}所成角的大小与点{it("O")}的位置有关吗？</p>'
               '</div>')

    para(f"当两条直线{it('a')}，{it('b')}相互平行时，我们规定它们所成的角为0°．所以空间"
         f"两条直线所成角α的取值范围是0°≤α≤90°．")

    example('<span class="no">例 1</span><span class="stem">如图8.6-3，已知正方体'
            + it("ABCD") + "-" + it("A′B′C′D′") + "．</span>")
    side(154, 420, 192, 538, 303, "s86-3.png", "图 8.6-3")
    sub(f"（1）哪些棱所在的直线与直线{it('AA′')}垂直？")
    sub(f"（2）求直线{it('BA′')}与{it('CC′')}所成的角的大小．")
    sub(f"（3）求直线{it('BA′')}与{it('AC')}所成的角的大小．")
    sol(f"解：（1）棱{it('AB')}，{it('BC')}，{it('CD')}，{it('DA')}，{it('A′B′')}，"
        f"{it('B′C′')}，{it('C′D′')}，{it('D′A′')}所在直线分别与直线{it('AA′')}垂直．")
    sub(f"（2）因为{it("ABCD-A′B′C′D′")}是正方体，所以{it('BB′')}∥{it('CC′')}，因此"
        f"∠{it("A′BB′")}为直线{it('BA′')}与{it('CC′')}所成的角．又因为∠{it("A′BB′")}"
        f"=45°，所以直线{it('BA′')}与{it('CC′')}所成的角等于45°．")
    side(154, 420, 366, 538, 474, "s86-4.png", "图 8.6-4")
    sub(f"（3）如图8.6-4，连接{it('A′C′')}．因为{it("ABCD-A′B′C′D′")}是正方体，所以"
        f"{it('AA′')}≐{it('CC′')}．从而四边形{it("AA′C′C")}是平行四边形，所以{it('AC')}"
        f"∥{it('A′C′')}．于是∠{it("BA′C′")}为异面直线{it('BA′')}与{it('AC')}所成的角．")
    para(f"连接{it('BC′')}，易知△{it("A′BC′")}是等边三角形，所以∠{it("BA′C′")}=60°．"
         f"从而异面直线{it('BA′')}与{it('AC')}所成的角等于60°．")

    example('<span class="no">例 2</span><span class="stem">如图8.6-5（1），在正方体'
            + it("ABCD-A₁B₁C₁D₁") + f"中，{it('O₁')}为底面{it('A₁B₁C₁D₁')}的中心．"
            f"求证{it('AO₁')}⊥{it('BD')}．</span>")
    para(f"分析：要证明{it('AO₁')}⊥{it('BD')}，应先构造直线{it('AO₁')}与{it('BD')}"
         f"所成的角，若能证明这个角是直角，即得{it('AO₁')}⊥{it('BD')}．")
    row(((154, 158, 595, 278, 716, "s86-5a.png"),
         (154, 330, 595, 448, 716, "s86-5b.png")), "图 8.6-5")

    sol(f"证明：如图8.6-5（2），连接{it('B₁D₁')}．")
    sub(f"∵　{it("ABCD-A₁B₁C₁D₁")}是正方体，")

    # ── p155 ──────────────────────────────────────────────────────────────
    sub(f"∴　{it('BB₁')}≐{it('DD₁')}．")
    sub(f"∴　四边形{it("BB₁D₁D")}是平行四边形．")
    sub(f"∴　{it('B₁D₁')}∥{it('BD')}．")
    sub(f"∴　直线{it('AO₁')}与{it('B₁D₁')}所成的角即为直线{it('AO₁')}与{it('BD')}"
        f"所成的角．")
    sub(f"连接{it('AB₁')}，{it('AD₁')}，易证{it('AB₁')}={it('AD₁')}．")
    sub(f"又　{it('O₁')}为底面{it('A₁B₁C₁D₁')}的中心，")
    sub(f"∴　{it('O₁')}为{it('B₁D₁')}的中点，")
    sub(f"∴　{it('AO₁')}⊥{it('B₁D₁')}．")
    sub(f"∴　{it('AO₁')}⊥{it('BD')}．")

    side(155, 410, 210, 532, 300, "s86-6.png", "图 8.6-6")
    para(f"从例1与例2的解答可以看到，为了简便，求异面直线{it('a')}，{it('b')}所成的角时，"
         f"点{it('O')}常取在两条异面直线中的一条上．例如取在直线{it('b')}上，然后经过点"
         f"{it('O')}作直线{it('a′')}∥{it('a')}，那么{it('a′')}与{it('b')}所成的角就是"
         f"异面直线{it('a')}与{it('b')}所成的角（图8.6-6）．")

    drill("练习")
    sub("1.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）如果两条平行直线中的一条与已知直线垂直，那么另一条也与已知直线垂直．"
        "（\u3000\u3000）")
    sub("（2）垂直于同一条直线的两条直线平行．（\u3000\u3000）")
    sub(f"2.如图，在长方体{it("ABCD-A′B′C′D′")}的各条棱所在直线中，")
    sub(f"（1）与直线{it('AB')}垂直的直线有<span class=\"nb\">＿＿＿＿</span>条；")
    sub(f"（2）与直线{it('AB')}异面且垂直的直线有<span class=\"nb\">＿＿＿＿</span>条；")
    sub(f"（3）与直线{it('AB')}和{it('A′D′')}都垂直的直线有<span class=\"nb\">＿＿＿＿"
        f"</span>条；")
    sub(f"（4）与直线{it('AB')}和{it('A′D′')}都垂直且相交的直线是直线"
        f"<span class=\"nb\">＿＿＿＿</span>．")
    row(((155, 138, 542, 268, 624, "s86-x2.png"),
         (155, 322, 542, 436, 624, "s86-x3.png")),
        caps=("（第 2 题）", "（第 3 题）"))
    sub(f"3.如图，在长方体{it("ABCD-A′B′C′D′")}中，{it('AB')}={it('AD')}="
        f"2{_sq('3')}，{it('AA′')}=2，求：")
    sub(f"（1）直线{it('BC')}和{it('A′C′')}所成的角的大小；")
    sub(f"（2）直线{it('AA′')}和{it('BC′')}所成的角的大小．")
    sub(f"4.如图，在正三棱柱{it("ABC-A′B′C′")}中，{it('D')}为棱{it('AC')}的中点，"
        f"{it('AB')}={it('BB′')}=2，求证{it('BD')}⊥{it('AC′')}．")
    band(155, 426, 610, 534, 752, "s86-x4.png")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_862(blocks):
    """8.6.2 直线与平面垂直（书内页 156–162 上半页）。

    这一节跨到 p162：例 6 的推导把 p162 上半页用完，8.6.3 的标题在 p162 下半页，
    所以本页取 156–162，渲染由 _reshape 拼 raw html，p162 的 8.6.3 部分自然不进页面。

    - 判定定理的「定理」块用 p.thm；旁注先出（float:right）再出定理，视觉上才在右侧。
    - 图 8.6-8 / 8.6-10 / 8.6-16 / 8.6-17 印在 观察（蓝）/ 探究（绿）色块里，
      走 bgfix + trimtop，底色替换成 CSS 的 --blue-soft / --green-soft，与页面同色。
    - 练习 2、3 的「（第 2 题）（第 3 题）」是印刷标号，直接裁进图里，页面不再写图注。
    - 例 6 的推导全是分式套根式，统一走 p.eq + .frac/.sq，避免 justify 拉宽。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def note(h):
        out.append('<aside class="note">%s</aside>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def crop(page, x0, y0, x1, y1, name, pad=3):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def bgfix(src, rgb):
        p = str(OUT / src)
        im = Image.open(p).convert("RGB")
        px = im.load()
        w, h = im.size
        import collections
        cnt = collections.Counter()
        for xx in range(w):
            for yy in (0, 1, 2, h - 1, h - 2, h - 3):
                cnt[px[xx, yy]] += 1
        for yy in range(h):
            for xx in (0, 1, 2, w - 1, w - 2, w - 3):
                cnt[px[xx, yy]] += 1
        bg = cnt.most_common(1)[0][0]
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if abs(r - bg[0]) <= 26 and abs(g - bg[1]) <= 26 and abs(b - bg[2]) <= 26:
                    px[xx, yy] = rgb
        im.save(p)
        return src

    def trimtop(src, rgb):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        y = 0
        while y < h - 2:
            n = 0
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - rgb[0]) > 12 or abs(g - rgb[1]) > 12 or abs(b - rgb[2]) > 12:
                    n += 1
            if n > w * 0.8:
                y += 1
            else:
                break
        if y:
            im.crop((0, y, w, h)).save(q)
        return src

    def band(page, x0, y0, x1, y1, name, cap_text=None, cap_px=810, pad=18):
        src = crop(page, x0, y0, x1, y1, name, pad)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def despeck(src, rgb, lo=10, hi=45):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                d = max(abs(r - rgb[0]), abs(g - rgb[1]), abs(b - rgb[2]))
                if lo < d <= hi:
                    px[xx, yy] = rgb
        # 裁图窗口贴着透印切时会留一条 1px 的残边，直接把最外两圈刷成底色
        for yy in range(h):
            for xx in (0, 1, w - 2, w - 1):
                px[xx, yy] = rgb
        for xx in range(w):
            for yy in (0, 1, h - 2, h - 1):
                px[xx, yy] = rgb
        im.save(q)
        return src

    def inband(page, x0, y0, x1, y1, name, rgb=None, cap_text=None, cap_px=220, pad=18):
        src = crop(page, x0, y0, x1, y1, name, pad)
        if rgb:
            bgfix(src, rgb)
            trimtop(src, rgb)
            despeck(src, rgb)
        out.append('<figure class="fig in"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap" style="margin:4px 0&nbsp;8px;text-indent:0">'
                       '%s</p>' % cap_text)
        return src

    def side(page, x0, y0, x1, y1, name, cap_text, cap_px=300, pad=6):
        src = crop(page, x0, y0, x1, y1, name, pad)
        cap = '<p class="figcap">%s</p>' % cap_text if cap_text else ""
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                   % (src, wof(src, cap_px), cap))
        return src

    def row(items, caps=None):
        out.append('<div class="figrow nat">')
        for k, (page, x0, y0, x1, y1, name) in enumerate(items):
            src = crop(page, x0, y0, x1, y1, name)
            cc = ('<p class="figcap">%s</p>' % caps[k]) if caps else ""
            out.append('<div class="fc"><figure class="fig">'
                       '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                       % (src, wof(src, 300), cc))
        out.append('</div>')

    def box_open(cls, tag):
        out.append('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))

    def box_close():
        out.append("</div>")

    BLUE = (234, 244, 251)
    GREEN = (232, 242, 240)

    # ── p156 ──────────────────────────────────────────────────────────────
    side(156, 346, 54, 542, 200, "s86-7.png", "图 8.6-7", 330, 6)
    para("在日常生活中，我们对直线与平面垂直有很多感性认识．比如，旗杆与地面的位置关系"
         "（图8.6-7），教室里相邻墙面的交线与地面的位置关系等，都给我们以直线与平面垂直的"
         "形象．")

    box_open("observe", "观察")
    inband(156, 386, 246, 528, 349, "s86-8.png", BLUE, "图 8.6-8", 240)
    out.append(f'<p>如图8.6-8，在阳光下观察直立于地面的旗杆{it("AB")}及它在地面的影子'
               f'{it("BC")}．随着时间的变化，影子{it("BC")}的位置在不断地变化，旗杆所在'
               f'直线{it("AB")}与其影子{it("BC")}所在直线是否保持垂直？</p>')
    box_close()

    para(f"事实上，随着时间的变化，尽管影子{it('BC')}的位置在不断地变化，但是旗杆"
         f"{it('AB')}所在直线始终与影子{it('BC')}所在直线垂直．也就是说，旗杆{it('AB')}"
         f"所在直线与地面上任意一条过点{it('B')}的直线垂直．对于地面上不过点{it('B')}的"
         f"任意一条直线{it('B′C′')}，总能在地面上找到过点{it('B')}的一条直线与之平行，"
         f"根据异面直线垂直的定义，可知旗杆{it('AB')}所在直线与直线{it('B′C′')}也垂直．"
         f"因此，旗杆{it('AB')}所在直线与地面上任意一条直线都垂直．")

    para(f"一般地，如果直线{it('l')}与平面α内的任意一条直线都垂直，我们就说直线{it('l')}"
         f"与平面α<b class=\"kw\">互相垂直</b>，记作{it('l')}⊥α．直线{it('l')}叫做平面α"
         f"的<b class=\"kw\">垂线</b>，平面α叫做直线{it('l')}的<b class=\"kw\">垂面</b>．"
         f"直线与平面垂直时，它们唯一的公共点{it('P')}叫做<b class=\"kw\">垂足</b>．")

    side(156, 413, 525, 557, 630, "s86-9.png", "图 8.6-9", 300, 6)
    para(f"画直线与平面垂直时，通常把直线画成与表示平面的平行四边形的一边垂直，如图8.6-9"
         f"所示．")

    box_open("think", "思考")
    out.append('<p>在同一平面内，过一点有且只有一条直线与已知直线垂直．将这一结论推广到'
               '空间，过一点垂直于已知平面的直线有几条？为什么？</p>')
    box_close()

    # ── p157 ──────────────────────────────────────────────────────────────
    para("可以发现，过一点垂直于已知平面的直线有且只有一条．")
    para("过一点作垂直于已知平面的直线，则该点与垂足间的线段，叫做这个点到该平面的"
         "<b class=\"kw\">垂线段</b>，垂线段的长度叫做这个点到该平面的"
         "<b class=\"kw\">距离</b>．")
    note("在棱锥的体积公式中，棱锥的高就是棱锥的顶点到底面的距离．")

    para("下面我们来研究直线与平面垂直的判定，即探究直线与平面垂直的充分条件．")
    para("根据定义可以进行判断，但无法验证一条直线与一个平面内的所有直线都垂直．那么，"
         "有没有可行的方法？")

    box_open("explore", "探究")
    inband(157, 386, 270, 522, 366, "s86-10.png", GREEN, "图 8.6-10", 240)
    out.append(f'<p>如图8.6-10，准备一块三角形的纸片{it("ABC")}，过△{it("ABC")}的顶点'
               f'{it("A")}翻折纸片，得到折痕{it("AD")}，将翻折后的纸片竖起放置在桌面上'
               f'（{it("BD")}，{it("DC")}与桌面接触）．</p>')
    out.append(f'<p>（1）折痕{it("AD")}与桌面垂直吗？</p>')
    out.append(f'<p>（2）如何翻折才能使折痕{it("AD")}与桌面垂直？为什么？</p>')
    box_close()

    para(f"容易发现，{it('AD')}所在直线与桌面所在平面α垂直（图8.6-11）的充要条件是折痕"
         f"{it('AD')}是{it('BC')}边上的高．这时，由于翻折之后垂直关系不变，所以直线"
         f"{it('AD')}与平面α内的两条相交直线{it('BD')}，{it('DC')}都垂直．")
    band(157, 126, 473, 458, 564, "s86-11.png", "图 8.6-11", 810, 6)

    para(f"事实上，由基本事实的推论2，平面α可以看作由两条相交直线{it('BD')}，{it('DC')}"
         f"所唯一确定的，所以当直线{it('AD')}垂直于这两条相交直线时，就能保证直线"
         f"{it('AD')}与α内所有直线都垂直．")
    para("一般地，我们有如下判定直线与平面垂直的定理．")

    note("定理体现了“直线与平面垂直”和“直线与直线垂直”的互相转化．")
    out.append('<p class="thm">定理　如果一条直线与一个平面内的两条相交直线垂直，那么该'
               '直线与此平面垂直．</p>')
    para("它可以用符号表示为：")
    eq(f"{it('m')}⊂α，{it('n')}⊂α，{it('m')}∩{it('n')}={it('P')}，"
       f"{it('l')}⊥{it('m')}，{it('l')}⊥{it('n')}⇒{it('l')}⊥α．")

    # ── p158 ──────────────────────────────────────────────────────────────
    box_open("think", "思考")
    out.append('<p>两条相交直线可以确定一个平面，两条平行直线也可以确定一个平面，那么'
               '定理中的“两条相交直线”可以改为“两条平行直线”吗？你能从向量的角度解释'
               '原因吗？如果改为“无数条直线”呢？</p>')
    box_close()

    example('<span class="no">例 3</span><span class="stem">求证：如果两条平行直线中的一条'
            '直线垂直于一个平面，那么另一条直线也垂直于这个平面．</span>')
    para(f"已知：如图8.6-12，{it('a')}∥{it('b')}，{it('a')}⊥α，求证{it('b')}⊥α．")
    para(f"分析：要证明直线{it('b')}⊥α，根据直线与平面垂直的判定定理可知，只需证明直线"
         f"{it('b')}垂直于平面α内的两条相交直线即可．")
    row(((158, 158, 276, 268, 354, "s86-12.png"),
         (158, 338, 276, 466, 354, "s86-13.png")),
        caps=("图 8.6-12", "图 8.6-13"))

    sol(f"证明：如图8.6-13，在平面α内取两条相交直线{it('m')}，{it('n')}．")
    sub(f"∵　直线{it('a')}⊥α，")
    sub(f"∴　{it('a')}⊥{it('m')}，{it('a')}⊥{it('n')}．")
    note("你能用直线与平面垂直的定义证明这个结论吗？")
    sub(f"∵　{it('b')}∥{it('a')}，")
    sub(f"∴　{it('b')}⊥{it('m')}，{it('b')}⊥{it('n')}．")
    sub(f"又　{it('m')}⊂α，{it('n')}⊂α，{it('m')}，{it('n')}是两条相交直线，")
    sub(f"∴　{it('b')}⊥α．")

    para(f"如图8.6-14，一条直线{it('l')}与一个平面α相交，但不与这个平面垂直，这条直线"
         f"叫做这个平面的<b class=\"kw\">斜线</b>，斜线和平面的交点{it('A')}叫做"
         f"<b class=\"kw\">斜足</b>．过斜线上斜足以外的一点{it('P')}向平面α引垂线"
         f"{it('PO')}，过垂足{it('O')}和斜足{it('A')}的直线{it('AO')}叫做斜线在这个平面上"
         f"的<b class=\"kw\">射影</b>．平面的一条斜线和它在平面上的射影所成的角，叫做这条"
         f"直线和这个平面所成的角．")
    note(f"如果{it('AB')}是平面α内的任意一条不与直线{it('AO')}重合的直线，那么直线"
         f"{it('PA')}与直线{it('AB')}所成的角和直线{it('PA')}与这个平面所成的角的大小"
         f"关系是什么？")
    band(158, 160, 656, 292, 742, "s86-14.png", "图 8.6-14")

    # ── p159 ──────────────────────────────────────────────────────────────
    para("一条直线垂直于平面，我们说它们所成的角是90°；一条直线和平面平行，或在平面内，"
         "我们说它们所成的角是0°．直线与平面所成的角θ的取值范围是0°≤θ≤90°．")

    example('<span class="no">例 4</span><span class="stem">如图8.6-15，在正方体'
            + it("ABCD-A₁B₁C₁D₁") + f"中，求直线{it('A₁B')}和平面{it('A₁DCB₁')}"
            f"所成的角．</span>")
    para(f"分析：关键是找出直线{it('A₁B')}在平面{it('A₁DCB₁')}上的射影．")
    side(159, 413, 107, 532, 223, "s86-15.png", "图 8.6-15", 290)
    sol(f"解：连接{it('BC₁')}，{it('BC₁')}与{it('B₁C')}相交于点{it('O')}，连接"
        f"{it('A₁O')}．设正方体的棱长为{it('a')}．")
    sub(f"∵　{it('A₁B₁')}⊥{it('B₁C₁')}，{it('A₁B₁')}⊥{it('B₁B')}，"
        f"{it('B₁C₁')}∩{it('B₁B')}={it('B₁')}，∴　{it('A₁B₁')}⊥平面{it('BCC₁B₁')}．"
        f"∴　{it('A₁B₁')}⊥{it('BC₁')}．")
    sub(f"又　{it('BC₁')}⊥{it('B₁C')}，{it('A₁B₁')}∩{it('B₁C')}={it('B₁')}，"
        f"∴　{it('BC₁')}⊥平面{it('A₁DCB₁')}．")
    sub(f"∴　{it('A₁O')}为斜线{it('A₁B')}在平面{it('A₁DCB₁')}上的射影，"
        f"∠{it('BA₁O')}为{it('A₁B')}和平面{it('A₁DCB₁')}所成的角．")
    sub(f"在Rt△{it('A₁BO')}中，{it('A₁B')}={_sq('2')}{it('a')}，"
        f"{it('BO')}=" + _frac("√2", "2") + f"{it('a')}，∴　{it('BO')}="
        + _frac("1", "2") + f"{it('A₁B')}．")
    sub(f"∴　∠{it('BA₁O')}=30°．")
    sub(f"∴　直线{it('A₁B')}和平面{it('A₁DCB₁')}所成的角为30°．")

    drill("练习")
    sub("1.如果两条直线和一个平面所成的角相等，那么这两条直线一定平行吗？")
    sub(f"2.如图，四棱锥{it('S-ABCD')}的底面是正方形，{it('SD')}⊥平面{it('ABCD')}，"
        f"求证：{it('AC')}⊥平面{it('SDB')}．")
    row(((159, 136, 567, 268, 692, "s86-x2b.png"),
         (159, 318, 567, 450, 692, "s86-x3b.png")))
    sub(f"3.如图，在直四棱柱{it('A′B′C′D′-ABCD')}中，当底面四边形{it('ABCD')}满足"
        f"什么条件时，{it('A′C')}⊥{it('B′D′')}？")
    sub(f"4.过△{it('ABC')}所在平面α外一点{it('P')}，作{it('PO')}⊥α，垂足为{it('O')}，"
        f"连接{it('PA')}，{it('PB')}，{it('PC')}．")
    sub(f"（1）若{it('PA')}={it('PB')}={it('PC')}，则点{it('O')}是△{it('ABC')}的"
        f"<span class=\"nb\">＿＿＿＿</span>心．")

    # ── p160 ──────────────────────────────────────────────────────────────
    sub(f"（2）若{it('PA')}={it('PB')}={it('PC')}，∠{it('ACB')}=90°，则点{it('O')}是"
        f"{it('AB')}边的<span class=\"nb\">＿＿＿＿</span>点．")
    sub(f"（3）若{it('PA')}⊥{it('PB')}，{it('PB')}⊥{it('PC')}，{it('PC')}⊥{it('PA')}，"
        f"垂足都为{it('P')}，则点{it('O')}是△{it('ABC')}的"
        f"<span class=\"nb\">＿＿＿＿</span>心．")

    para(f"下面我们研究直线与平面垂直的性质，即探究在直线{it('a')}与平面α垂直的"
         f"条件下能推出哪些结论．")
    para(f"根据已有经验，我们可以探究直线{it('a')}与平面α内的直线的关系．但由定义，"
         f"{it('a')}与α内的所有直线都垂直．所以，可以探究{it('a')}，α与其他直线"
         f"或平面的关系．")
    para("我们知道，在平面内，垂直于同一条直线的两条直线平行．在空间中是否有类似的"
         "性质呢？")

    box_open("observe", "观察")
    out.append(f'<p>（1）如图8.6-16，在长方体{it("ABCD-A′B′C′D′")}中，棱{it("AA′")}，'
               f'{it("BB′")}，{it("CC′")}，{it("DD′")}所在直线都垂直于平面{it("ABCD")}，'
               f'它们之间具有什么位置关系？</p>')
    out.append('<div class="figrow nat">')
    inband(160, 145, 309, 279, 402, "s86-16.png", BLUE, "图 8.6-16", 210)
    inband(160, 337, 312, 458, 403, "s86-17.png", BLUE, "图 8.6-17", 200)
    out.append("</div>")
    out.append(f'<p>（2）如图8.6-17，已知直线{it("a")}，{it("b")}和平面α．如果{it("a")}⊥α，'
               f'{it("b")}⊥α，那么直线{it("a")}，{it("b")}一定平行吗？</p>')
    box_close()

    para(f"可以发现，这些直线相互平行．不失一般性，我们以（2）为例加以证明．如图8.6-18，"
         f"假设{it('b')}与{it('a')}不平行，且{it('b')}∩α={it('O')}．显然点{it('O')}不在"
         f"直线{it('a')}上，所以点{it('O')}与直线{it('a')}可确定一个平面，在该平面内过点"
         f"{it('O')}作直线{it('b′')}∥{it('a')}，则直线{it('b')}与{it('b′')}是相交于点"
         f"{it('O')}的两条不同直线，所以直线{it('b')}与{it('b′')}可确定平面β，设"
         f"α∩β={it('c')}，则{it('O')}∈{it('c')}．因为{it('a')}⊥α，{it('b')}⊥α，所以"
         f"{it('a')}⊥{it('c')}，{it('b')}⊥{it('c')}．又因为{it('b′')}∥{it('a')}，所以"
         f"{it('b′')}⊥{it('c')}．这样在平面β内，经过直线{it('c')}上同一点{it('O')}就有"
         f"两条直线{it('b')}，{it('b′')}与{it('c')}垂直，显然不可能．因此{it('b')}∥"
         f"{it('a')}．")
    side(160, 151, 614, 297, 731, "s86-18.png", "图 8.6-18", 290)
    note(f"由于无法把两条直线{it('a')}，{it('b')}归入到一个平面内，所以在定理的"
         f"证明中，无法应用平行直线的判定知识，也无法应用基本事实4．在这种情况下"
         f"我们采用了“反证法”．")

    # ── p161 ──────────────────────────────────────────────────────────────
    para("这样，我们得到了直线与平面垂直的一条性质定理：")
    out.append('<p class="thm">定理　垂直于同一个平面的两条直线平行．</p>')
    para("直线与平面垂直的性质定理告诉我们，可以由两条直线与一个平面垂直判定这两条直线"
         "互相平行．直线与平面垂直的性质定理揭示了“平行”与“垂直”之间的内在联系．")
    para(f"在{it('a')}⊥α的条件下，如果平面α外的直线{it('b')}与直线{it('a')}垂直，你能"
         f"得到什么结论？如果平面β与平面α平行，你又能得到什么结论？")
    para("你还能自己提出更多的问题，发现更多的结论吗？")

    example('<span class="no">例 5</span><span class="stem">如图8.6-19，直线'
            + it("l") + f"平行于平面α，求证：直线{it('l')}上各点到平面α的距离相等．"
            "</span>")
    side(161, 393, 212, 532, 297, "s86-19.png", "图 8.6-19", 300)
    sol(f"证明：过直线{it('l')}上任意两点{it('A')}，{it('B')}分别作平面α的垂线"
        f"{it('AA₁')}，{it('BB₁')}，垂足分别为{it('A₁')}，{it('B₁')}．")
    sub(f"∵　{it('AA₁')}⊥α，{it('BB₁')}⊥α，")
    sub(f"∴　{it('AA₁')}∥{it('BB₁')}．")
    sub(f"设直线{it('AA₁')}，{it('BB₁')}确定的平面为β，β∩α={it('A₁B₁')}．")
    sub(f"∵　{it('l')}∥α，")
    sub(f"∴　{it('l')}∥{it('A₁B₁')}．")
    sub(f"∴　四边形{it('AA₁B₁B')}是矩形．")
    sub(f"∴　{it('AA₁')}={it('BB₁')}．")
    para(f"由{it('A')}，{it('B')}是直线{it('l')}上任取的两点，可知直线{it('l')}上各点到"
         f"平面α的距离相等．")

    para("一条直线与一个平面平行时，这条直线上任意一点到这个平面的距离，叫做这条"
         "<b class=\"kw\">直线到这个平面的距离</b>．由例5我们还可以进一步得出，如果两个"
         "平面平行，那么其中一个平面内的任意一点到另一个平面的距离都相等，我们把它叫做"
         "<b class=\"kw\">这两个平行平面间的距离</b>．")
    note("在棱柱、棱台的体积公式中，它们的高就是它们的底面间的距离．")

    example('<span class="no">例 6</span><span class="stem">推导棱台的体积公式'
            + it("V") + "<sub>棱台</sub>=" + _frac("1", "3") + it("h") + "(" + it("S′")
            + "+" + _sq("S′S") + "+" + it("S") + f")，其中{it('S′')}，{it('S')}分别是"
            f"棱台的上、下底面面积，{it('h')}是高．</span>")
    side(161, 424, 620, 534, 740, "s86-20.png", "图 8.6-20", 210, 12)
    sol(f"解：如图8.6-20，延长棱台各侧棱交于点{it('P')}，得到截得棱台的棱锥．过点"
        f"{it('P')}作棱台的下底面的垂线，分别与棱台的上、下底面交于点{it('O′')}，"
        f"{it('O')}，则{it('PO')}垂直于棱台的上底面（想一想，为什么？），从而"
        f"{it('O′O')}={it('h')}．")

    # ── p162（8.6.2 的部分，到练习 4 为止）────────────────────────────────
    para(f"设截得棱台的棱锥的体积为{it('V')}，去掉的棱锥的体积为{it('V′')}、高为"
         f"{it('h′')}，则{it('PO′')}={it('h′')}．于是")
    eq(it("V′") + "=" + _frac("1", "3") + it("S′h′") + "，" + it("V") + "="
       + _frac("1", "3") + it("S") + "(" + it("h′") + "+" + it("h") + ")．")
    para("所以棱台的体积")
    eq(it("V") + "<sub>棱台</sub>=" + it("V") + "−" + it("V′") + "="
       + _frac("1", "3") + it("S") + "(" + it("h′") + "+" + it("h") + ")−"
       + _frac("1", "3") + it("S′h′") + "=" + _frac("1", "3") + "［" + it("Sh") + "+("
       + it("S") + "−" + it("S′") + ")" + it("h′") + "］．"
       + '<span class="nb">\u3000\u3000①</span>')
    para("由棱台的上、下底面平行，可以证明棱台的上、下底面相似，并且")
    eq(_frac(it("S′"), it("S")) + "=" + _frac(it("h′") + "<sup>2</sup>",
                                                 "(" + it("h′") + "+" + it("h")
                                                 + ")<sup>2</sup>") + "，")
    para("所以")
    eq(it("h′") + "=" + _frac(_sq("S′") + it("h"),
                              _sq("S") + "−" + _sq("S′")) + "，")
    para("代入①，得")
    eq(it("V") + "<sub>棱台</sub>=" + _frac("1", "3") + it("h") + "[" + it("S") + "+("
       + it("S") + "−" + it("S′") + ")" + _frac(_sq("S′"), _sq("S") + "−" + _sq("S′"))
       + "]")
    eq("=" + _frac("1", "3") + it("h") + "(" + it("S′") + "+" + _sq("S′S") + "+" + it("S")
       + ")．")

    drill("练习")
    sub(f"1.已知直线{it('a')}，{it('b')}和平面α，且{it('a')}⊥{it('b')}，{it('a')}⊥α，"
        f"则{it('b')}与α的位置关系是<span class=\"nb\">＿＿＿＿</span>．")
    sub(f"2.已知{it('A')}，{it('B')}两点在平面α的同侧，且它们与α的距离相等，求证："
        f"直线{it('AB')}∥α．")
    sub(f"3.如图，{it('EA')}和{it('DC')}都垂直于平面{it('ABC')}，且{it('EA')}="
        f"2{it('DC')}，{it('F')}是{it('EB')}的中点，求证：{it('DF')}∥平面{it('ABC')}．")
    band(162, 399, 420, 522, 572, "s86-x4b.png")
    sub(f"4.求证：垂直于同一条直线的两个平面互相平行．（提示：过这条直线作平面与这两个"
        f"平面相交，则它们的交线平行．）")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_863(blocks):
    """8.6.3 平面与平面垂直（书内页 162 下半页–168）+ 习题 8.6（169–172 上半页）。

    - 标题「8.6.3 平面与平面垂直」印在 p162 的中段，不在页首，所以按 bbox 裁图保留教材字形。
    - 8.6-22 / 8.6-25 是照片、8.6-29 是印在 探究（绿）色块里的线图：照片只裁图本体不换底色，
      色块里的线图走 bgfix + trimtop + despeck，底色换成 CSS 的 --green-soft。
    - 「图 8.6-24」「图 8.6-31」在教材里是两张小图共用一条图注，走 two()：两张图并排、共用居中图注。
    - 练习 1 的「（第 1 题）」、练习 3/4 的「（第 3 题）（第 4 题）」、习题各题的「（第 N 题）」
      都是印刷标号，裁图时把它们排除在外，页面用 CSS 图注给出。
    - 习题 8.6 的 21 题全挂在本页页尾：8.6 整节只有这一页收习题。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def example(h):
        out.append('<div class="example"><p>%s</p></div>' % h)

    def sol(h):
        out.append('<p class="sol">%s</p>' % h)

    def thm(h):
        out.append('<p class="thm">%s</p>' % h)

    def drill(name="练习"):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def h3(name):
        out.append('<p style="font-weight:700;margin:22px 0&nbsp;8px">%s</p>' % name)

    def crop(page, x0, y0, x1, y1, name, pad=3):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def bgfix(src, rgb):
        p = str(OUT / src)
        im = Image.open(p).convert("RGB")
        px = im.load()
        w, h = im.size
        import collections
        cnt = collections.Counter()
        for xx in range(w):
            for yy in (0, 1, 2, h - 1, h - 2, h - 3):
                cnt[px[xx, yy]] += 1
        for yy in range(h):
            for xx in (0, 1, 2, w - 1, w - 2, w - 3):
                cnt[px[xx, yy]] += 1
        bg = cnt.most_common(1)[0][0]
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                if abs(r - bg[0]) <= 26 and abs(g - bg[1]) <= 26 and abs(b - bg[2]) <= 26:
                    px[xx, yy] = rgb
        im.save(p)
        return src

    def trimtop(src, rgb):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        y = 0
        while y < h - 2:
            n = 0
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - rgb[0]) > 12 or abs(g - rgb[1]) > 12 or abs(b - rgb[2]) > 12:
                    n += 1
            if n > w * 0.8:
                y += 1
            else:
                break
        if y:
            im.crop((0, y, w, h)).save(q)
        return src

    def despeck(src, rgb, lo=10, hi=45):
        q = str(OUT / src)
        im = Image.open(q).convert("RGB")
        px = im.load()
        w, h = im.size
        for yy in range(h):
            for xx in range(w):
                r, g, b = px[xx, yy]
                d = max(abs(r - rgb[0]), abs(g - rgb[1]), abs(b - rgb[2]))
                if lo < d <= hi:
                    px[xx, yy] = rgb
        for yy in range(h):
            for xx in (0, 1, w - 2, w - 1):
                px[xx, yy] = rgb
        for xx in range(w):
            for yy in (0, 1, h - 2, h - 1):
                px[xx, yy] = rgb
        im.save(q)
        return src

    def band(page, x0, y0, x1, y1, name, cap_text=None, cap_px=810, pad=18):
        src = crop(page, x0, y0, x1, y1, name, pad)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def inband(page, x0, y0, x1, y1, name, rgb=None, cap_text=None, cap_px=220, pad=18):
        src = crop(page, x0, y0, x1, y1, name, pad)
        if rgb:
            bgfix(src, rgb)
            trimtop(src, rgb)
            despeck(src, rgb)
        out.append('<figure class="fig in"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap" style="margin:4px 0&nbsp;8px;text-indent:0">'
                       '%s</p>' % cap_text)
        return src

    def side(page, x0, y0, x1, y1, name, cap_text, cap_px=300, pad=6):
        src = crop(page, x0, y0, x1, y1, name, pad)
        cap = '<p class="figcap">%s</p>' % cap_text if cap_text else ""
        out.append('<div class="figside fit"><figure class="fig">'
                   '<img src="%s" style="width:%dpx" alt="教材插图"></figure>%s</div>'
                   % (src, wof(src, cap_px), cap))
        return src

    def two(items, cap_text):
        out.append('<div class="figrow nat">')
        for page, x0, y0, x1, y1, name in items:
            src = crop(page, x0, y0, x1, y1, name)
            out.append('<div class="fc"><figure class="fig">'
                       '<img src="%s" style="width:%dpx" alt="教材插图"></figure></div>'
                       % (src, wof(src, 300)))
        out.append('</div>')
        out.append('<p class="figcap">%s</p>' % cap_text)

    def pair(items, caps):
        out.append('<div class="figrow nat">')
        for k, (page, x0, y0, x1, y1, name) in enumerate(items):
            src = crop(page, x0, y0, x1, y1, name)
            out.append('<div class="fc"><figure class="fig">'
                       '<img src="%s" style="width:%dpx" alt="教材插图"></figure>'
                       '<p class="figcap">%s</p></div>'
                       % (src, wof(src, 300), caps[k]))
        out.append('</div>')

    def inright(page, x0, y0, x1, y1, name, cap_text, cap_px=230, pad=6, rgb=None):
        src = crop(page, x0, y0, x1, y1, name, pad)
        if rgb:
            bgfix(src, rgb)
            trimtop(src, rgb)
            despeck(src, rgb)
        out.append('<div style="float:right;width:%dpx;margin:2px 0&nbsp;10px 18px">'
                   '<figure class="fig in" style="margin:0"><img src="%s" '
                   'style="width:100%%" alt="教材插图"></figure>'
                   '<p class="figcap" style="margin:4px 0&nbsp;0;text-indent:0">%s</p></div>'
                   % (cap_px, src, cap_text))
        return src

    def box_open(cls, tag):
        out.append('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))

    def box_close():
        out.append("</div>")

    GREEN = (232, 242, 240)

    # ── p162 下半页：标题由页 h1 给出，正文从这里接 ──────────────────────────
    para("像研究直线与平面垂直一样，我们首先应给出平面与平面垂直的定义．那么，该如何定义呢？"
         "不妨回顾一下直线与平面垂直、直线与直线垂直的定义过程．")
    para("在定义直线与平面垂直时，我们利用了直线与直线的垂直．所以，直线与直线垂直是研究直线、"
         "平面垂直问题的基础．")
    para("在平面几何中，我们先定义了角的概念，利用角刻画两条相交直线的位置关系，进而研究直线与"
         "直线互相垂直这种特殊情况．类似地，我们需要先引进二面角的概念，用以刻画两个相交平面的"
         "位置关系，进而研究两个平面互相垂直．")

    # ── p163 ───────────────────────────────────────────────────────────────
    para(f"如图8.6-21，从一条直线出发的两个半平面所组成的图形叫做<b class=\"kw\">二面角</b>"
         f"（dihedral angle）．这条直线叫做<b class=\"kw\">二面角的棱</b>，这两个半平面叫做"
         f"<b class=\"kw\">二面角的面</b>．棱为{it('AB')}，面分别为α，β的二面角记作二面角"
         f"α-{it('AB')}-β．有时为了方便，也可在α，β内（棱以外的半平面部分）分别取点"
         f"{it('P')}，{it('Q')}，将这个二面角记作二面角{it('P')}-{it('AB')}-{it('Q')}．"
         f"如果棱记作{it('l')}，那么这个二面角记作二面角α-{it('l')}-β或二面角"
         f"{it('P')}-{it('l')}-{it('Q')}．")
    box_open("think side", "?")
    para("平面内的一条直线把平面分成两部分，这两部分通常称为<b class=\"kw\">半平面</b>．")
    box_close()
    band(163, 148, 177, 280, 253, "s863-21.png", "图 8.6-21", 240)

    box_open("think", "思考")
    out.append('<p>如图8.6-22，在日常生活中，我们常说“把门开大一些”，是指哪个角大一些？'
               '受此启发，你认为应该怎样刻画二面角的大小呢？</p>')
    inright(163, 410, 322, 518, 482, "s863-22.png", "图 8.6-22", 235)
    box_close()

    para(f"如图8.6-23，在二面角α-{it('l')}-β的棱{it('l')}上任取一点{it('O')}，以点"
         f"{it('O')}为垂足，在半平面α和β内分别作垂直于棱{it('l')}的射线{it('OA')}和"
         f"{it('OB')}，则射线{it('OA')}和{it('OB')}构成的∠{it('AOB')}叫做"
         f"<b class=\"kw\">二面角的平面角</b>．")
    box_open("think side", "?")
    para(f"∠{it('AOB')}的大小与点{it('O')}在{it('l')}上的位置有关吗？为什么？")
    box_close()
    band(163, 148, 610, 280, 684, "s863-23.png", "图 8.6-23", 240)

    para(f"二面角的大小可以用它的平面角来度量，二面角的平面角是多少度，就说这个二面角是多少度．"
         f"平面角是直角的二面角叫做<b class=\"kw\">直二面角</b>．二面角的平面角α的取值范围是"
         f"0°≤α≤180°．")

    # ── p164 ───────────────────────────────────────────────────────────────
    box_open("observe", "观察")
    out.append('<p>教室相邻的两个墙面与地面可以构成几个二面角？分别指出构成这些二面角的面、棱、'
               '平面角及其度数．</p>')
    box_close()
    para("教室里的墙面所在平面与地面所在平面相交，它们所成的二面角是直二面角，我们常说墙面"
         "直立于地面上．")
    para(f"一般地，两个平面相交，如果它们所成的二面角是直二面角，就说这两个平面"
         f"<b class=\"kw\">互相垂直</b>．平面α与β垂直，记作α⊥β．")
    para("如图8.6-24，画两个互相垂直的平面时，通常把表示平面的两个平行四边形的一组边画成垂直．")
    two(((164, 175, 280, 284, 349, "s863-24a.png"),
         (164, 321, 279, 429, 349, "s863-24b.png")), "图 8.6-24")
    para("在明确了两个平面互相垂直的定义的基础上，我们研究两个平面垂直的判定和性质．先研究平面"
         "与平面垂直的判定．")

    box_open("observe", "观察")
    out.append('<p>如图8.6-25，建筑工人在砌墙时，常用铅锤来检测所砌的墙面与地面是否垂直．'
               '如果系有铅锤的细线紧贴墙面，工人师傅就认为墙面垂直于地面，否则他就认为墙面'
               '不垂直于地面．这种方法说明了什么道理？</p>')
    inright(164, 429, 452, 528, 555, "s863-25.png", "图 8.6-25", 235)
    box_close()

    para(f"这种方法告诉我们，如果墙面经过地面的垂线，那么墙面与地面垂直．类似的结论也可以在"
         f"长方体中发现．如图8.6-26，在长方体{it('ABCD-A′B′C′D′')}中，平面"
         f"{it('ABB′A′')}经过平面{it('ABCD')}的一条垂线{it('AA′')}，此时，平面"
         f"{it('ABB′A′')}垂直于平面{it('ABCD')}．")
    side(164, 404, 599, 527, 687, "s863-26.png", "图 8.6-26")
    para("一般地，我们有下面判定两个平面互相垂直的定理：")
    thm(f"定理　如果一个平面过另一个平面的垂线，那么这两个平面垂直．")
    para("它可以用符号表示为：")
    eq(f"{it('a')}⊂α，{it('a')}⊥β⇒α⊥β．")

    # ── p165 ───────────────────────────────────────────────────────────────
    para("这个定理说明，可以由直线与平面垂直证明平面与平面垂直．")
    side(165, 401, 111, 517, 217, "s863-27.png", "图 8.6-27")
    example(f"例7　如图8.6-27所示，在正方体{it('ABCD-A′B′C′D′')}中，求证：平面"
            f"{it('A′BD')}⊥平面{it('ACC′A′')}．")
    para(f"分析：要证平面{it('A′BD')}⊥平面{it('ACC′A′')}，根据两个平面垂直的判定定理，"
         f"只需证明平面{it('A′BD')}经过平面{it('ACC′A′')}的一条垂线即可．这需要利用"
         f"{it('AC')}，{it('BD')}是正方形{it('ABCD')}的对角线．")
    sol(f"证明：∵　{it('ABCD-A′B′C′D′')}是正方体，")
    sub(f"∴　{it('AA′')}⊥平面{it('ABCD')}，")
    sub(f"∴　{it('AA′')}⊥{it('BD')}．")
    sub(f"又　{it('BD')}⊥{it('AC')}，{it('AA′')}∩{it('AC')}={it('A')}，")
    sub(f"∴　{it('BD')}⊥平面{it('ACC′A′')}．")
    sub(f"又　{it('BD')}⊂平面{it('A′BD')}，")
    sub(f"∴　平面{it('A′BD')}⊥平面{it('ACC′A′')}．")

    side(165, 398, 377, 511, 476, "s863-28.png", "图 8.6-28")
    example(f"例8　如图8.6-28，{it('AB')}是⊙{it('O')}的直径，{it('PA')}垂直于⊙{it('O')}"
            f"所在的平面，{it('C')}是圆周上不同于{it('A')}，{it('B')}的任意一点．求证：平面"
            f"{it('PAC')}⊥平面{it('PBC')}．")
    para(f"分析：要证明两个平面垂直，根据两个平面垂直的判定定理，只需证明其中一个平面内的一条"
         f"直线垂直于另一个平面．而由直线和平面垂直的判定定理，还需证明这条直线和另一个平面内"
         f"的两条相交直线垂直．在本题中，由题意可知{it('BC')}⊥{it('AC')}，{it('BC')}⊥"
         f"{it('PA')}，{it('AC')}∩{it('PA')}={it('A')}，从而{it('BC')}⊥平面{it('PAC')}，"
         f"进而平面{it('PAC')}⊥平面{it('PBC')}．")
    sol(f"证明：∵　{it('PA')}⊥平面{it('ABC')}，{it('BC')}⊂平面{it('ABC')}，")
    sub(f"∴　{it('PA')}⊥{it('BC')}．")
    sub(f"∵　点{it('C')}是圆周上不同于{it('A')}，{it('B')}的任意一点，{it('AB')}是⊙"
        f"{it('O')}的直径，")
    sub(f"∴　∠{it('BCA')}=90°，即{it('BC')}⊥{it('AC')}．")
    sub(f"又　{it('PA')}∩{it('AC')}={it('A')}，{it('PA')}⊂平面{it('PAC')}，{it('AC')}"
        f"⊂平面{it('PAC')}，")
    sub(f"∴　{it('BC')}⊥平面{it('PAC')}．")
    sub(f"又　{it('BC')}⊂平面{it('PBC')}，")
    sub(f"∴　平面{it('PAC')}⊥平面{it('PBC')}．")

    # ── p166：练习 + 性质开头 ──────────────────────────────────────────────
    drill("练习")
    side(166, 404, 88, 530, 151, "s863-x1.png", "（第 1 题）")
    sub("1.如图，检查工件的相邻两个（平）面是否垂直时，只要用曲尺的一边紧靠在工件的一个面上，"
        "另一边在工件的另一个面上转动，观察尺边和这个面是否密合就可以了．这是为什么？")
    sub(f"2.已知直线{it('a')}，{it('b')}与平面α，β，γ，能使α⊥β的充分条件是（　　）．")
    sub(f"（A）α⊥γ，β⊥γ　　（B）α∩β={it('a')}，{it('b')}⊥{it('a')}，{it('b')}⊂β")
    sub(f"（C）{it('a')}∥β，{it('a')}∥α　　（D）{it('a')}∥α，{it('a')}⊥β")
    sub(f"3.如图，{it('AB')}⊥平面{it('BCD')}，{it('BC')}⊥{it('CD')}，你能发现哪些平面"
        f"互相垂直？为什么？")
    sub(f"4.如图，在正三棱柱{it('ABC-A′B′C′')}中，{it('D')}为棱{it('AC')}的中点．"
        f"求证：平面{it('BDC′')}⊥平面{it('ACC′A′')}．")
    two(((166, 162, 240, 283, 330, "s863-x3.png"),
         (166, 340, 223, 441, 331, "s863-x4.png")), "（第 3 题）（第 4 题）")

    para("下面我们研究平面与平面垂直的性质，也就是在两个平面互相垂直的条件下，能推出哪些结论．")
    para("如果两个平面互相垂直，根据已有的研究经验，我们可以先研究其中一个平面内的直线与另一个"
         "平面具有什么位置关系．")
    box_open("explore", "探究")
    out.append(f'<p>如图8.6-29，设α⊥β，α∩β={it("a")}．则β内任意一条直线{it("b")}与'
               f'{it("a")}有什么位置关系？相应地，{it("b")}与α有什么位置关系？为什么？</p>')
    inright(166, 384, 536, 528, 633, "s863-29.png", "图 8.6-29", 235, 6, GREEN)
    box_close()

    para(f"显然，{it('b')}与{it('a')}平行或相交．当{it('b')}∥{it('a')}时，{it('b')}∥α；"
         f"当{it('b')}与{it('a')}相交时，{it('b')}与α也相交．特别地，当{it('b')}⊥{it('a')}"
         f"时，如图8.6-30，设{it('b')}与{it('a')}的交点为{it('A')}，过点{it('A')}在α内作"
         f"直线{it('c')}⊥{it('a')}，则直线{it('b')}，{it('c')}所成的角就是二面角α-{it('a')}-β"
         f"的平面角．由α⊥β知，{it('b')}⊥{it('c')}．又因为{it('b')}⊥{it('a')}，{it('a')}"
         f"和{it('c')}是α内的两条相交直线，所以{it('b')}⊥α．")

    # ── p167 ───────────────────────────────────────────────────────────────
    band(167, 218, 47, 366, 145, "s863-30.png", "图 8.6-30", 360)
    para("由此我们得到平面与平面垂直的性质定理：")
    thm("定理　两个平面垂直，如果一个平面内有一直线垂直于这两个平面的交线，那么这条直线与"
        "另一个平面垂直．")
    para("这个定理说明，由平面与平面垂直可以得到直线与平面垂直．")
    para("这个性质定理可以用于解决现实生活中的问题．例如，装修房子时，要在墙壁上画出与地面垂直"
         "的直线，只需在墙面上画出地面与墙面的交线的垂线即可．")

    box_open("explore", "探究")
    out.append(f'<p>设平面α⊥平面β，点{it("P")}在平面α内，过点{it("P")}作平面β的垂线'
               f'{it("a")}，直线{it("a")}与平面α具有什么位置关系？</p>')
    box_close()
    para("我们知道，过一点只能作一条直线与已知平面垂直．因此，如果过一点有两条直线与平面垂直，"
         "那么这两条直线重合．")
    para(f"如图8.6-31，设α∩β={it('c')}，过点{it('P')}在平面α内作直线{it('b')}⊥{it('c')}，"
         f"根据平面与平面垂直的性质定理，{it('b')}⊥β．因为过一点有且只有一条直线与平面β垂直，"
         f"所以直线{it('a')}与直线{it('b')}重合，因此{it('a')}⊂α．")
    two(((167, 160, 480, 285, 570, "s863-31a.png"),
         (167, 283, 480, 421, 570, "s863-31b.png")), "图 8.6-31")
    para("对于两个平面互相垂直的性质，我们探究了一个平面内的直线与另一个平面的特殊位置关系．"
         "如果直线不在两个平面内，或者把直线换成平面，你又能得到哪些结论？")
    para("下面的例子就是其中的一些结果．")

    side(167, 411, 641, 528, 740, "s863-32.png", "图 8.6-32")
    example(f"例9　如图8.6-32，已知平面α⊥平面β，直线{it('a')}⊥β，{it('a')}⊄α，判断"
            f"{it('a')}与α的位置关系．")
    sol(f"解：在α内作垂直于α与β交线的直线{it('b')}．")
    sub("∵　α⊥β，")
    sub(f"∴　{it('b')}⊥β．")

    # ── p168 ───────────────────────────────────────────────────────────────
    sub(f"又　{it('a')}⊥β，")
    sub(f"∴　{it('a')}∥{it('b')}．")
    sub(f"又　{it('a')}⊄α，")
    sub(f"∴　{it('a')}∥α．")
    para(f"即直线{it('a')}与平面α平行．")

    example(f"例10　如图8.6-33，已知{it('PA')}⊥平面{it('ABC')}，平面{it('PAB')}⊥平面"
            f"{it('PBC')}，求证：{it('BC')}⊥平面{it('PAB')}．")
    para(f"分析：要证明{it('BC')}⊥平面{it('PAB')}，需证明{it('BC')}垂直于平面{it('PAB')}"
         f"内的两条相交直线．由已知条件易得{it('BC')}⊥{it('PA')}．再利用平面{it('PAB')}⊥"
         f"平面{it('PBC')}，过点{it('A')}作{it('PB')}的垂线{it('AE')}，由两个平面垂直的性质"
         f"可得{it('BC')}⊥{it('AE')}．")
    pair(((168, 160, 285, 270, 391, "s863-33.png"),
          (168, 336, 285, 445, 391, "s863-34.png")), ("图 8.6-33", "图 8.6-34"))
    sol(f"证明：如图8.6-34，过点{it('A')}作{it('AE')}⊥{it('PB')}，垂足为{it('E')}．")
    sub(f"∵　平面{it('PAB')}⊥平面{it('PBC')}，平面{it('PAB')}∩平面{it('PBC')}="
        f"{it('PB')}，")
    sub(f"∴　{it('AE')}⊥平面{it('PBC')}．")
    sub(f"∵　{it('BC')}⊂平面{it('PBC')}，")
    sub(f"∴　{it('AE')}⊥{it('BC')}．")
    sub(f"∵　{it('PA')}⊥平面{it('ABC')}，{it('BC')}⊂平面{it('ABC')}，")
    sub(f"∴　{it('PA')}⊥{it('BC')}．")
    sub(f"又　{it('PA')}∩{it('AE')}={it('A')}，")
    sub(f"∴　{it('BC')}⊥平面{it('PAB')}．")

    para("从本节的讨论可以看到，由直线与直线垂直可以判定直线与平面垂直；由直线与平面垂直的定义"
         "可以得到直线与直线垂直；由直线与平面垂直可以判定平面与平面垂直；而由平面与平面垂直的"
         "性质可以得到直线与平面垂直．这进一步揭示了直线、平面之间的位置关系可以相互转化．")
    band(168, 98, 717, 508, 763, "s863-flow.png", None, 620, 12)

    # ── p169：练习 ─────────────────────────────────────────────────────────
    drill("练习")
    sub("1.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）如果平面α⊥平面β，那么平面α内所有直线都垂直于平面β．（\u3000\u3000）")
    sub("（2）如果平面α⊥平面β，那么平面α内一定存在直线平行于平面β．（\u3000\u3000）")
    sub("（3）如果平面α不垂直于平面β，那么平面α内一定不存在直线垂直于平面β．"
        "（\u3000\u3000）")
    sub(f"2.若平面α⊥平面β，且α∩β={it('l')}，则下列命题中正确的个数是（　　）．")
    sub("（1）平面α内的直线必垂直于平面β内的任意一条直线．")
    sub("（2）平面α内的已知直线必垂直于平面β内的无数条直线．")
    sub("（3）平面α内的任一条直线必垂直于平面β．")
    sub("（4）过平面α内任意一点作交线" + it("l") + "的垂线，则此垂线必垂直于平面β．")
    sub("（A）3　　（B）2　　（C）1　　（D）0")
    sub(f"3.已知α，β是两个不同的平面，{it('m')}为平面α内的一条直线，则“α⊥β”是"
        f"“{it('m')}⊥β”的（　　）．")
    sub("（A）充分不必要条件　　（B）必要不充分条件")
    sub("（C）充要条件　　（D）既不充分也不必要条件")
    sub(f"4.已知平面α，β，直线{it('a')}，且α⊥β，α∩β={it('AB')}，{it('a')}∥α，"
        f"{it('a')}⊥{it('AB')}，判断直线{it('a')}与平面β的位置关系，并说明理由．")

    # ── p169–172：习题 8.6 ────────────────────────────────────────────────
    drill("习题 8.6")
    h3("复习巩固")
    sub("1.选择题")
    sub(f"（1）若空间中四条不同的直线{it('l₁')}，{it('l₂')}，{it('l₃')}，{it('l₄')}"
        f"满足{it('l₁')}⊥{it('l₂')}，{it('l₂')}⊥{it('l₃')}，{it('l₃')}⊥{it('l₄')}，"
        f"则下面结论正确的是（　　）．")
    sub(f"（A）{it('l₁')}⊥{it('l₄')}　　（B）{it('l₁')}∥{it('l₄')}")
    sub(f"（C）{it('l₁')}，{it('l₄')}既不垂直也不平行　　（D）{it('l₁')}，{it('l₄')}"
        f"的位置关系不确定")
    sub(f"（2）设{it('l')}，{it('m')}，{it('n')}均为直线，其中{it('m')}，{it('n')}在平面α内，"
        f"则“{it('l')}⊥α”是“{it('l')}⊥{it('m')}且{it('l')}⊥{it('n')}”的（　　）．")
    sub("（A）充分不必要条件　　（B）必要不充分条件")
    sub("（C）充要条件　　（D）既不充分也不必要条件")
    sub(f"（3）直线{it('l₁')}，{it('l₂')}互相平行的一个充分条件是（　　）．")
    sub(f"（A）{it('l₁')}，{it('l₂')}都平行于同一个平面")
    sub(f"（B）{it('l₁')}，{it('l₂')}与同一个平面所成的角相等")
    sub(f"（C）{it('l₁')}，{it('l₂')}都垂直于同一个平面")
    sub(f"（D）{it('l₁')}平行于{it('l₂')}所在的平面")

    sub("2.判断下列命题是否正确，正确的在括号内画“√”，错误的画“×”．")
    sub("（1）过平面外一点，有且只有一条直线与这个平面垂直．（\u3000\u3000）")
    sub("（2）过平面外一点，有且只有一条直线与这个平面平行．（\u3000\u3000）")
    sub("（3）过直线外一点，有且只有一个平面与这条直线垂直．（\u3000\u3000）")
    sub("（4）过直线外一点，有且只有一个平面与这条直线平行．（\u3000\u3000）")
    sub("（5）过直线外一点，有且只有一条直线与这条直线平行．（\u3000\u3000）")

    sub("3.判断下列命题是否正确，正确的说明理由，错误的举例说明．")
    sub("（1）一条直线平行于一个平面，另一条直线与这个平面垂直，则这两条直线互相垂直；")
    sub(f"（2）如果平面α∥平面α₁，平面β∥平面β₁，那么平面α与平面β所成的二面角和平面"
        f"α₁与平面β₁所成的二面角相等或互补；")
    sub("（3）如果平面α⊥平面β，平面β⊥平面γ，那么平面α⊥平面γ．")

    sub(f"4.如图，在直三棱柱{it('ABC-A₁B₁C₁')}中，{it('CA')}={it('CB')}，{it('P')}为"
        f"{it('A₁B')}的中点，{it('Q')}为棱{it('C₁C')}的中点．求证：")
    sub(f"（1）{it('PQ')}⊥{it('AB')}；　　（2）{it('PQ')}⊥{it('C₁C')}；　　"
        f"（3）{it('PQ')}⊥{it('A₁B')}．")
    band(170, 430, 122, 530, 232, "s863-t4.png", "（第 4 题）", 300, 10)

    sub(f"5.如图，在三棱锥{it('P-ABC')}中，{it('CD')}⊥{it('AB')}，垂足为{it('D')}，"
        f"{it('PO')}⊥底面{it('ABC')}，垂足为{it('O')}，且{it('O')}在{it('CD')}上，"
        f"求证{it('AB')}⊥{it('PC')}．")
    band(170, 146, 324, 272, 455, "s863-t5.png", "（第 5 题）", 300, 10)

    sub(f"6.如图，在正方体{it('ABCD-A′B′C′D′')}中，平面{it('ABC′D′')}与正方体的各个面"
        f"所在的平面所成的二面角的大小分别是多少？")
    band(170, 350, 347, 466, 455, "s863-t6.png", "（第 6 题）", 300, 10)

    sub(f"7.如图，在三棱锥{it('V-ABC')}中，已知∠{it('VAB')}=∠{it('VAC')}=∠{it('ABC')}"
        f"=90°，判断平面{it('VAB')}与平面{it('VBC')}的位置关系，并说明理由．")
    band(170, 403, 511, 519, 613, "s863-t7.png", "（第 7 题）", 300, 10)

    sub("8.求证：如果共点的三条直线两两垂直，那么它们中每两条直线确定的平面也两两垂直．")
    sub("9.已知平面α，β，γ，且α⊥γ，β∥α，求证β⊥γ．")
    sub(f"10.已知平面α，β，γ，且α⊥γ，β⊥γ，α∩β={it('l')}，求证{it('l')}⊥γ．")

    h3("综合运用")
    sub(f"11.如图，在正方体{it('ABCD-A₁B₁C₁D₁')}中，点{it('P')}，{it('Q')}分别为棱"
        f"{it('AD')}，{it('CC₁')}的中点．求证{it('A₁P')}⊥{it('BQ')}．")
    band(171, 158, 58, 275, 164, "s863-t11.png", "（第 11 题）", 300, 10)

    sub(f"12.如图，{it('m')}，{it('n')}是两条相交直线，{it('l₁')}，{it('l₂')}是与"
        f"{it('m')}，{it('n')}都垂直的两条直线，且直线{it('l')}与{it('l₁')}，{it('l₂')}"
        f"都相交，求证∠1=∠2．")
    band(171, 332, 49, 436, 164, "s863-t12.png", "（第 12 题）", 300, 10)

    sub("13.求证：两条平行直线与同一个平面所成的角相等．")

    sub(f"14.如图，在棱锥{it('V-ABC')}中，{it('VO')}⊥平面{it('ABC')}，{it('O')}∈"
        f"{it('CD')}，{it('VA')}={it('VB')}，{it('AD')}={it('BD')}，你能判定{it('CD')}"
        f"⊥{it('AB')}，以及{it('AC')}={it('BC')}吗？")
    band(171, 160, 288, 284, 389, "s863-t14.png", "（第 14 题）", 300, 10)

    sub(f"15.如图，在正方形{it('SG₁G₂G₃')}中，{it('E')}，{it('F')}分别是{it('G₁G₂')}，"
        f"{it('G₂G₃')}的中点，{it('D')}是{it('EF')}的中点．若沿{it('SE')}，{it('SF')}及"
        f"{it('EF')}把这个正方形折成一个四面体，使{it('G₁')}，{it('G₂')}，{it('G₃')}三点"
        f"重合，重合后的点记为{it('G')}，则在四面体{it('S-EFG')}中，哪些棱与面互相垂直？")
    band(171, 336, 300, 434, 385, "s863-t15.png", "（第 15 题）", 300, 10)

    sub("16.求证：垂直于两个平行平面中的一个平面的直线也垂直于另一个平面．")
    sub("17.求证：三个两两垂直的平面的交线也两两垂直．")

    sub(f"18.如图，在三棱锥{it('V-ABC')}中，{it('VA')}={it('VB')}={it('AB')}="
        f"{it('AC')}={it('BC')}=2，{it('VC')}=1，作出二面角{it('V-AB-C')}的平面角，"
        f"并求出它的余弦值．")
    band(171, 418, 447, 520, 538, "s863-t18.png", "（第 18 题）", 300, 10)

    sub(f"19.如图，在直三棱柱{it('ABC-A₁B₁C₁')}中，∠{it('ABC')}=90°，{it('AA₁')}="
        f"{it('AB')}，求证{it('A₁C')}⊥{it('AB₁')}．")
    band(171, 156, 634, 265, 740, "s863-t19.png", "（第 19 题）", 300, 10)

    sub(f"20.如图，{it('AB')}是⊙{it('O')}的直径，点{it('C')}是⊙{it('O')}上的动点，过动点"
        f"{it('C')}的直线{it('VC')}垂直于⊙{it('O')}所在平面，{it('D')}，{it('E')}分别是"
        f"{it('VA')}，{it('VC')}的中点．判断直线{it('DE')}与平面{it('VBC')}的位置关系，"
        f"并说明理由．")
    band(171, 320, 634, 438, 740, "s863-t20.png", "（第 20 题）", 300, 10)

    sub(f"21.如图，在四棱锥{it('P-ABCD')}中，底面{it('ABCD')}为正方形，{it('PA')}⊥底面"
        f"{it('ABCD')}，{it('PA')}={it('AB')}，{it('E')}为线段{it('PB')}的中点，"
        f"{it('F')}为线段{it('BC')}上的动点．平面{it('AEF')}与平面{it('PBC')}是否互相垂直？"
        f"如果垂直，请证明；如果不垂直，请说明理由．")
    band(172, 400, 46, 528, 152, "s863-t21.png", "（第 21 题）", 300, 10)

    return [{"kind": "raw", "html": "\n".join(out)}]



def _reshape_103(blocks):
    """10.3「频率与概率」+ 习题 10.3（1-based 页 261–268 / 页脚 254–261）。

    - 本节含两个小节（10.3.1 频率的稳定性、10.3.2 随机模拟），仍按「一节一页」排，
      两个小节标题走 `h3num`，与练习/习题里的「复习巩固 / 综合运用」同级。
    - 表 10.3-2 是「序号 × 三组试验（n=20/100/500）× 频数/频率」的两行表头，
      表 10.3-4 是电子表格软件截图，按原图裁、用 `p.figcap` 补表号。
    - 伯努利肖像与说明文字合在一个 `aside.note` 里（图 + 图注 + 简介），
      另外两个旁注（假设检验、蒙特卡洛）都是纯文字。
    - 「频率的稳定性」是本节的核心术语，首次出现处标蓝。
    """
    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 6:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def nw(x):
        return '<span style="white-space:nowrap">%s</span>' % x

    def frac(a, b):
        return ('<span class="frac" style="font-size:17px;vertical-align:middle">'
                '<span class="fn">%s</span><span class="fd">%s</span></span>' % (a, b))

    def P(x):
        return it("P") + "(" + x + ")"

    def sub2(x, y):
        return it(x) + "<sub>" + y + "</sub>"

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def h3(name):
        out.append('<p class="h3num">%s</p>' % name)

    def fig(name, capt, cap_px=620):
        from PIL import Image
        w = min(cap_px, int(round(Image.open(str(OUT / "img" / name)).width / 3.0 * 1.62)))
        cap = '<p class="figcap">%s</p>' % capt if capt else ""
        out.append('<figure class="fig"><img src="img/%s" style="width:%dpx" '
                   'alt="教材插图"></figure>%s' % (name, w, cap))

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h, lead="解："):
        pre = '<span class="lead">%s</span>' % lead if lead else ""
        out.append('<p class="sol">%s%s</p>' % (pre, h))

    def boxm(kind, label, paras):
        out.append('<div class="box %s"><div class="tag">%s</div>%s</div>'
                   % (kind, label, "".join("<p>%s</p>" % x for x in paras)))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def note(html):
        out.append('<aside class="note">%s</aside>' % html)

    para("对于样本点等可能的试验，我们可以用古典概型公式计算有关事件的概率．但在现实中，很多试验"
         "的样本点往往不是等可能的或者是否等可能不容易判断．例如，抛掷一枚质地不均匀的骰子，或者"
         "抛掷一枚图钉，此时无法通过古典概型公式计算有关事件的概率，我们需要寻找新的求概率的方法．")

    # —— 10.3.1 频率的稳定性 ——
    h3("10.3.1　频率的稳定性")
    para("我们知道，事件的概率越大，意味着事件发生的可能性越大，在重复试验中，相应的频率一般也"
         "越大；事件的概率越小，则事件发生的可能性越小，在重复试验中，相应的频率一般也越小．在"
         "初中，我们利用频率与概率的这种关系，通过大量重复试验，用频率去估计概率．那么，在重复"
         "试验中，频率的大小是否就决定了概率的大小呢？频率与概率之间到底是一种怎样的关系呢？")
    boxm("explore", "探究", [
        "重复做同时抛掷两枚质地均匀的硬币的试验，设事件 " + it("A") + "＝“一个正面朝上，一个"
        "反面朝上”，统计 " + it("A") + " 出现的次数并计算频率，再与其概率进行比较．你发现了"
        "什么规律？",
    ])
    para("把硬币正面朝上记为 1，反面朝上记为 0，则这个试验的样本空间 Ω＝｛(1,1),(1,0),(0,1),"
         "(0,0)｝，" + it("A") + "＝｛(1,0),(0,1)｝，所以 " + P(it("A")) + "＝" + frac("1", "2")
         + "．")
    para("下面我们分步实施试验，考察随着试验次数的增加，事件 " + it("A") + " 的频率的变化情况，"
         "以及频率与概率的关系．")
    para("第一步：每人重复做 25 次试验，记录事件 " + it("A") + " 发生的次数，计算频率；")
    para("第二步：每 4 名同学为一组，相互比较试验结果；")
    para("第三步：各组统计事件 " + it("A") + " 发生的次数，计算事件 " + it("A")
         + " 发生的频率，将结果填入表 10.3-1 中．")
    out.append('<table class="ntab mtx t32"><caption>表 10.3-1</caption><thead><tr>'
               '<th>小组序号</th><th>试验总次数</th><th>事件 ' + it("A") + ' 发生的次数</th>'
               '<th>事件 ' + it("A") + ' 发生的频率</th></tr></thead><tbody>'
               '<tr><td>1</td><td>100</td><td></td><td></td></tr>'
               '<tr><td>2</td><td>100</td><td></td><td></td></tr>'
               '<tr><td>3</td><td>100</td><td></td><td></td></tr>'
               '<tr><td>…</td><td></td><td></td><td></td></tr>'
               '<tr><td>合计</td><td></td><td></td><td></td></tr></tbody></table>')

    boxm("think", "思考", [
        "比较在自己试验 25 次、小组试验 100 次和全班试验总次数的情况下，事件 " + it("A")
        + " 发生的频率．",
        "（1）各小组的试验结果一样吗？为什么会出现这种情况？",
        "（2）随着试验次数的增加，事件 " + it("A") + " 发生的频率有什么变化规律？",
    ])
    para("利用计算机模拟抛掷两枚硬币的试验，在重复试验次数为 20，100，500 时各做 5 组试验，得到"
         "事件 " + it("A") + "＝“一个正面朝上，一个反面朝上”发生的频数 " + sub2("n", "A")
         + " 和频率 " + sub2("f", it("n")) + "(" + it("A") + ")（表 10.3-2）．")
    out.append('<table class="ntab mtx t32"><caption>表 10.3-2</caption><thead>'
               '<tr><th rowspan="2">序号</th><th colspan="2">' + it("n") + '＝20</th>'
               '<th colspan="2">' + it("n") + '＝100</th><th colspan="2">' + it("n")
               + '＝500</th></tr>'
               '<tr><th>频数</th><th>频率</th><th>频数</th><th>频率</th><th>频数</th>'
               '<th>频率</th></tr></thead><tbody>'
               '<tr><td>1</td><td>12</td><td>0.6</td><td>56</td><td>0.56</td><td>261</td>'
               '<td>0.522</td></tr>'
               '<tr><td>2</td><td>9</td><td>0.45</td><td>50</td><td>0.50</td><td>241</td>'
               '<td>0.482</td></tr>'
               '<tr><td>3</td><td>13</td><td>0.65</td><td>48</td><td>0.48</td><td>250</td>'
               '<td>0.5</td></tr>'
               '<tr><td>4</td><td>7</td><td>0.35</td><td>55</td><td>0.55</td><td>258</td>'
               '<td>0.516</td></tr>'
               '<tr><td>5</td><td>12</td><td>0.6</td><td>52</td><td>0.52</td><td>253</td>'
               '<td>0.506</td></tr></tbody></table>')
    para("用折线图表示频率的波动情况（图 10.3-1）．")
    fig("s103-f1.png", "图 10.3-1", 660)
    para("我们发现：")
    para("（1）试验次数 " + it("n") + " 相同，频率 " + sub2("f", it("n")) + "(" + it("A")
         + ") 可能不同，这说明随机事件发生的频率具有随机性．")
    para("（2）从整体来看，频率在概率 0.5 附近波动．当试验次数较少时，波动幅度较大；当试验次数"
         "较多时，波动幅度较小．但试验次数多的波动幅度并不全都比次数少的小，只是波动幅度小的"
         "可能性更大．")
    para("大量试验表明，在任何确定次数的随机试验中，一个随机事件 " + it("A")
         + " 发生的频率具有随机性．一般地，随着试验次数 " + it("n") + " 的增大，频率偏离概率的"
         "幅度会缩小，即事件 " + it("A") + " 发生的频率 " + sub2("f", it("n")) + "(" + it("A")
         + ") 会逐渐稳定于事件 " + it("A") + " 发生的概率 " + P(it("A")) + "．我们称频率的这个"
         "性质为" + kw("频率的稳定性") + "．因此，我们可以用频率 " + sub2("f", it("n")) + "("
         + it("A") + ") 估计概率 " + P(it("A")) + "．")

    note('<p><img src="img/s103-bernoulli.png" style="width:82%" alt="教材插图"></p>'
         '<p class="figcap" style="font-size:13px">雅各布第一·伯努利（Jakob Bernoulli，1654—1705）</p>'
         '<p>瑞士数学家，被公认为概率理论的先驱，他给出了著名的大数定律．大数定律阐述了随着'
         '试验次数的增加，频率稳定在概率附近．</p>')

    exam("1", "新生儿性别比是每 100 名女婴对应的男婴数．通过抽样调查得知，我国 2014 年、2015 年"
              "出生的婴儿性别比分别为 115.88 和 113.51．")
    sub("（1）分别估计我国 2014 年和 2015 年男婴的出生率（新生儿中男婴的比率，精确到 0.001）；")
    sub("（2）根据估计结果，你认为“生男孩和生女孩是等可能的”这个判断可靠吗？")
    sol("根据“性别比”的定义和抽样调查结果，可以计算男婴出生的频率；由频率的稳定性，可以估计"
        "男婴的出生率．", "分析：")
    sol("（1）2014 年男婴出生的频率为")
    eq(frac("115.88", "100＋115.88") + "≈0.537，")
    para("2015 年男婴出生的频率为")
    eq(frac("113.51", "100＋113.51") + "≈0.532．")
    para("由此估计，我国 2014 年男婴出生率约为 0.537，2015 年男婴出生率约为 0.532．")
    para("（2）由于调查新生儿人数的样本非常大，根据频率的稳定性，上述对男婴出生率的估计具有"
         "较高的可信度．因此，我们有理由怀疑“生男孩和生女孩是等可能的”的结论．")
    note('<p>要得到生男孩和生女孩是否等可能的科学判断，还需要用统计学中假设检验的方法进行'
         '检验．</p>')

    exam("2", "一个游戏包含两个随机事件 " + it("A") + " 和 " + it("B") + "，规定事件 " + it("A")
              + " 发生则甲获胜，事件 " + it("B") + " 发生则乙获胜．判断游戏是否公平的标准是事件 "
              + it("A") + " 和 " + it("B") + " 发生的概率是否相等．")
    para("在游戏过程中甲发现：玩了 10 次时，双方各胜 5 次；但玩到 1&nbsp;000 次时，自己才胜 300 次，"
         "而乙却胜了 700 次．据此，甲认为游戏不公平，但乙认为游戏是公平的．你更支持谁的结论？"
         "为什么？")
    sol("当游戏玩了 10 次时，甲、乙获胜的频率都为 0.5；当游戏玩了 1&nbsp;000 次时，甲获胜的频率为 "
        "0.3，乙获胜的频率为 0.7．根据频率的稳定性，随着试验次数的增加，频率偏离概率很大的"
        "可能性会越来越小．相对 10 次游戏，1&nbsp;000 次游戏时的频率接近概率的可能性更大，因此我们"
        "更愿意相信 1&nbsp;000 次时的频率离概率更近．而游戏玩到 1&nbsp;000 次时，甲、乙获胜的频率分别是 "
        "0.3 和 0.7，存在很大差距，所以有理由认为游戏是不公平的．因此，应该支持甲对游戏公平性"
        "的判断．")

    boxm("think", "思考", [
        "气象工作者有时用概率预报天气，如某气象台预报“明天的降水概率是 90%．如果您明天要出门，"
        "最好携带雨具”，如果第二天没有下雨，我们或许会抱怨气象台预报得不准确．那么如何理解"
        "“降水概率是 90%”？又该如何评价预报的结果是否准确呢？",
    ])
    para("降水的概率是气象专家根据气象条件和经验，经分析推断得到的．对“降水的概率为 90%”比较"
         "合理的解释是：大量观察发现，在类似的气象条件下，大约有 90% 的天数要下雨．")
    para("只有根据气象预报的长期记录，才能评价预报的准确性．如果在类似气象条件下预报要下雨的"
         "那些天（天数较多）里，大约有 90% 确实下雨了，那么应该认为预报是准确的；如果真实下雨的"
         "天数所占的比例与 90% 差别较大，那么就可以认为预报不太准确．")

    drill("练习")
    para("1.判断下列说法是否正确，并说明理由：")
    sub("（1）抛掷一枚硬币正面朝上的概率为 0.5，则抛掷一枚硬币两次，一定是一次正面朝上，一次"
        "反面朝上；")
    sub("（2）抛掷一枚质地均匀的硬币 10 次，结果是 4 次正面朝上，所以事件“正面朝上”的概率"
        "为 0.4；")
    sub("（3）当试验次数很大时，随机事件发生的频率接近其概率；")
    sub("（4）在一次试验中，随机事件可能发生也可能不发生，所以事件发生和不发生的概率各"
        "是 0.5．")
    para("2.用掷两枚硬币做胜负游戏，规定：两枚硬币同时出现正面或同时出现反面算甲胜，一个正面、"
         "一个反面算乙胜．这个游戏公平吗？")
    para("3.据统计 ABO 血型具有民族和地区差异．在我国 H 省调查了 30&nbsp;488 人，四种血型的人数如下：")
    out.append('<table class="ntab mtx t32"><thead><tr><th>项目</th><th>A</th><th>B</th>'
               '<th>O</th><th>AB</th></tr></thead><tbody>'
               '<tr><th>人数</th><td>7&nbsp;704</td><td>10&nbsp;765</td><td>8&nbsp;970</td>'
               '<td>3&nbsp;049</td></tr>'
               '<tr><th>频率</th><td></td><td></td><td></td><td></td></tr></tbody></table>')
    sub("（1）计算 H 省各种血型的频率并填表（精确到 0.001）；")
    sub("（2）如果从 H 省任意调查一个人的血型，那么他是 O 型血的概率大约是多少？")
    para("4.分别举出一个生活中概率很小和很大的例子．")

    # —— 10.3.2 随机模拟 ——
    h3("10.3.2　随机模拟")
    para("用频率估计概率，需要做大量的重复试验．有没有其他方法可以替代试验呢？")
    para("我们知道，利用计算器或计算机软件可以产生随机数．实际上，我们也可以根据不同的随机试验"
         "构建相应的随机数模拟试验，这样就可以快速地进行大量重复试验了．")
    para("例如，对于抛掷一枚质地均匀的硬币的试验，我们可以让计算器或计算机产生取值于集合"
         "｛0,1｝的随机数，用 0 表示反面朝上，用 1 表示正面朝上．这样不断产生 0，1 两个随机数，"
         "相当于不断地做抛掷硬币的试验．")
    para("又如，一个袋中装有 2 个红球和 3 个白球，这些球除颜色外没有其他差别．对于从袋中摸出"
         "一个球的试验，我们可以让计算器或计算机产生取值于集合｛1,2,3,4,5｝的随机数，用 1，2 "
         "表示红球，用 3，4，5 表示白球．这样不断产生 1～5 之间的整数随机数，相当于不断地做从袋"
         "中摸球的试验．")
    para("表 10.3-3 是用电子表格软件模拟上述摸球试验的结果，其中 " + it("n") + " 为试验次数，"
         + sub2("n", "A") + " 为摸到红球的频数，" + sub2("f", it("n")) + "(" + it("A")
         + ") 为摸到红球的频率．")
    out.append('<table class="ntab mtx t32"><caption>表 10.3-3</caption><tbody>'
               '<tr><th>' + it("n") + '</th><td>10</td><td>20</td><td>50</td><td>100</td>'
               '<td>150</td><td>200</td><td>250</td><td>300</td></tr>'
               '<tr><th>' + sub2("n", "A") + '</th><td>6</td><td>7</td><td>20</td><td>45</td>'
               '<td>66</td><td>77</td><td>104</td><td>116</td></tr>'
               '<tr><th>' + sub2("f", it("n")) + "(" + it("A") + ')</th><td>0.6</td>'
               '<td>0.35</td><td>0.4</td><td>0.45</td><td>0.44</td><td>0.385</td>'
               '<td>0.416</td><td>0.39</td></tr></tbody></table>')
    para("画出频率折线图（图 10.3-2），从图中可以看出：随着试验次数的增加，摸到红球的频率稳定于"
         "概率 0.4．")
    fig("s103-f2.png", "图 10.3-2", 380)
    para("我们称利用随机模拟解决问题的方法为蒙特卡洛（Monte Carlo）方法．")
    note('<p>蒙特卡洛方法是在第二次世界大战期间兴起和发展起来的，它的奠基人是冯·诺伊曼（John '
         'von Neumann）．这种方法在应用物理、原子能、固体物理、化学、生物、生态学、社会学以及'
         '经济行为等领域中都得到了广泛的应用．</p>')

    exam("3", "从你所在班级任意选出 6 名同学，调查他们的出生月份，假设出生在一月、二月……十二月"
              "是等可能的．设事件 " + it("A") + "＝“至少有两人出生月份相同”，设计一种试验方法，"
              "模拟 20 次，估计事件 " + it("A") + " 发生的概率．")
    sol(kw("方法 1") + "　根据假设，每个人的出生月份在 12 个月中是等可能的，而且相互之间没有"
        "影响，所以观察 6 个人的出生月份可以看成可重复试验．")
    para("因此，可以构建如下有放回摸球试验进行模拟：在袋子中装入编号为 1，2，…，12 的 12 个球，"
         "这些球除编号外没有什么差别．有放回地随机从袋中摸 6 次球，得到 6 个数代表 6 个人的出生"
         "月份，这就完成了一次模拟试验．如果这 6 个数中至少有 2 个相同，表示事件 " + it("A")
         + " 发生了．重复以上模拟试验 20 次，就可以统计出事件 " + it("A") + " 发生的频率．")
    para(kw("方法 2") + "　利用电子表格软件模拟试验．在 A1，B1，C1，D1，E1，F1 单元格分别输入"
         "“＝RANDBETWEEN（1，12）”，得到 6 个数，代表 6 个人的出生月份，完成一次模拟试验．"
         "选中 A1，B1，C1，D1，E1，F1 单元格，将鼠标指向右下角的黑点，按住鼠标左键拖动到第 20 "
         "行，相当于做 20 次重复试验．统计其中有相同数的频率，得到事件 " + it("A")
         + " 的概率的估计值．")
    para("表 10.3-4 是 20 次模拟试验的结果．事件 " + it("A") + " 发生了 14 次，事件 " + it("A")
         + " 的概率估计值为 0.70，与事件 " + it("A") + " 的概率（约 0.78）相差不大．")
    fig("s103-t4.png", "表 10.3-4", 620)

    exam("4", "在一次奥运会男子羽毛球单打比赛中，运动员甲和乙进入了决赛．假设每局比赛甲获胜的"
              "概率为 0.6，乙获胜的概率为 0.4．利用计算机模拟试验，估计甲获得冠军的概率．")
    sol("奥运会羽毛球比赛规则是 3 局 2 胜制，甲获得冠军的结果可能是 2∶0 或 2∶1．显然，甲连胜 "
        "2 局或在前 2 局中赢一局输一局，并赢得第 3 局的概率，与打满 3 局，甲胜 2 局或 3 局的概率"
        "相同．每局比赛甲可能胜，也可能负，3 局比赛所有可能结果有 8 种，但是每个结果不是等可能"
        "出现的，因此不是古典概型，可以用计算机模拟比赛结果．", "分析：")
    sol("设事件 " + it("A") + "＝“甲获得冠军”，事件 " + it("B") + "＝“单局比赛甲胜”，则 "
        + P(it("B")) + "＝0.6．用计算器或计算机产生 1～5 之间的随机数，当出现随机数 1，2 或 3 "
        "时，表示一局比赛甲获胜，其概率为 0.6．由于要比赛 3 局，所以每 3 个随机数为一组．例如，"
        "产生 20 组随机数：")
    out.append('<p class="eq" style="letter-spacing:.06em">423　123　423　344　114　453　525　'
               '332　152　342<br>534　443　512　541　125　432　334　151　314　354</p>')
    para("相当于做了 20 次重复试验．其中事件 " + it("A") + " 发生了 13 次，对应的数组分别是 423，"
         "123，423，114，332，152，342，512，125，432，334，151，314，用频率估计事件 " + it("A")
         + " 的概率近似为")
    eq(frac("13", "20") + "＝0.65．")
    note('<p>用随机模拟的方法得到的是 20 次试验中事件 ' + it("A") + ' 发生的频率，它是概率的'
         '近似值．事件 ' + it("A") + ' 的概率的精确值为 0.648．</p>')

    drill("练习")
    para("1.将一枚质地均匀的硬币连续抛掷 4 次，设事件 " + it("A") + "＝“恰好两次正面朝上”，")
    sub("（1）直接计算事件 " + it("A") + " 的概率；")
    sub("（2）利用计算器或计算机模拟试验 80 次，计算事件 " + it("A") + " 发生的频率．")
    para("2.盒子中仅有 4 个白球和 5 个黑球，从中任意取出一个球．")
    sub("（1）“取出的球是黄球”是什么事件？它的概率是多少？")
    sub("（2）“取出的球是白球”是什么事件？它的概率是多少？")
    sub("（3）“取出的球是白球或黑球”是什么事件？它的概率是多少？")
    sub("（4）设计一个用计算器或计算机模拟上面取球的试验，并模拟 100 次，估计“取出的球是"
        "白球”的概率．")
    para("3.（1）掷两枚质地均匀的骰子，计算点数和为 7 的概率；")
    sub("（2）利用随机模拟的方法，试验 120 次，计算出现点数和为 7 的频率；")
    sub("（3）所得频率与概率相差大吗？为什么会有这种差异？")

    # —— 习题 10.3 ——
    drill("习题 10.3")
    h3("复习巩固")
    para("1.在一个试验中，把一种血清注射到 500 只豚鼠体内．被注射前，这些豚鼠中 150 只有圆形"
         "细胞，250 只有椭圆形细胞，100 只有不规则形状细胞；被注射后，没有一个具有圆形细胞的"
         "豚鼠被感染，50 个具有椭圆形细胞的豚鼠被感染，具有不规则形状细胞的豚鼠全部被感染．"
         "根据试验结果，估计具有下列类型的细胞的豚鼠被这种血清感染的概率：")
    sub("（1）圆形细胞；")
    sub("（2）椭圆形细胞；")
    sub("（3）不规则形状细胞．")
    para("2.用木块制作的一个四面体，四个面上分别标记 1，2，3，4．重复抛掷这个四面体 100 次，"
         "记录每个面落在桌面上的次数（如下表）．如果再抛掷一次，请估计标记 3 的面落在桌面上的"
         "概率．")
    out.append('<table class="ntab mtx t32"><tbody>'
               '<tr><th>四面体的面</th><td>1</td><td>2</td><td>3</td><td>4</td></tr>'
               '<tr><th>频数</th><td>22</td><td>18</td><td>21</td><td>39</td></tr>'
               '</tbody></table>')
    para("3.在英语中不同字母出现的频率相差很大，但同一个字母的使用频率相当稳定．有人统计了 40 "
         "多万个单词中 5 个元音字母的使用频率，结果如下表所示：")
    out.append('<table class="ntab mtx t32"><tbody>'
               '<tr><th>元音字母</th><td>A</td><td>E</td><td>I</td><td>O</td><td>U</td></tr>'
               '<tr><th>频率</th><td>7.88%</td><td>12.68%</td><td>7.07%</td><td>7.76%</td>'
               '<td>2.80%</td></tr></tbody></table>')
    sub("（1）从一本英文（小说类）书里随机选一页，统计在这一页里元音字母出现的频率；")
    sub("（2）将你统计得出的频率与上表中的频率进行比较，结果是否比较接近？你认为存在差异的"
        "原因是什么．")
    para("4.人类的四种血型与基因型的对应为：O 型的基因型为 " + it("ii") + "，A 型的基因型为 "
         + it("I") + "<sup>A</sup>" + it("i") + " 或 " + it("I") + "<sup>A</sup>" + it("I")
         + "<sup>A</sup>，B 型的基因型为 " + it("I") + "<sup>B</sup>" + it("i") + " 或 "
         + it("I") + "<sup>B</sup>" + it("I") + "<sup>B</sup>，AB 型的基因型为 " + it("I")
         + "<sup>A</sup>" + it("I") + "<sup>B</sup>．其中 " + it("I") + "<sup>A</sup> 和 "
         + it("I") + "<sup>B</sup> 是显性基因，" + it("i") + " 是隐性基因．")
    para("一对夫妻的血型一个是 A 型，一个是 B 型，请确定他们的子女的血型是 O，A，B 或 AB 型的"
         "概率，并填写下表：")
    out.append('<table class="ntab mtx t32"><thead>'
               '<tr><th rowspan="2">父母血型的基因型组合</th>'
               '<th colspan="4">子女血型的概率</th></tr>'
               '<tr><th>O</th><th>A</th><th>B</th><th>AB</th></tr></thead><tbody>'
               '<tr><td>' + it("I") + "<sup>A</sup>" + it("i") + "×" + it("I") + "<sup>B</sup>"
               + it("i") + '</td><td></td><td></td><td></td><td></td></tr>'
               '<tr><td>' + it("I") + "<sup>A</sup>" + it("i") + "×" + it("I") + "<sup>B</sup>"
               + it("I") + "<sup>B</sup>" + '</td><td></td><td></td><td></td><td></td></tr>'
               '<tr><td>' + it("I") + "<sup>A</sup>" + it("I") + "<sup>A</sup>×" + it("I")
               + "<sup>B</sup>" + it("i") + '</td><td></td><td></td><td></td><td></td></tr>'
               '<tr><td>' + it("I") + "<sup>A</sup>" + it("I") + "<sup>A</sup>×" + it("I")
               + "<sup>B</sup>" + it("I") + "<sup>B</sup>"
               + '</td><td></td><td></td><td></td><td></td></tr></tbody></table>')

    h3("综合运用")
    para("5.“用事件 " + it("A") + " 发生的频率 " + sub2("f", it("n")) + "(" + it("A")
         + ") 估计概率 " + P(it("A")) + "，重复试验次数 " + it("n")
         + " 越大，估计的就越精确”，判断这种说法是否正确，并举例说明．")
    para("6.在一个袋子中放 6 个白球，4 个红球，摇匀后随机摸球 3 次，采用放回和不放回两种方式"
         "摸球．设事件 " + it("A") + "<sub>" + it("i") + "</sub>＝“第 " + it("i")
         + " 次摸到红球”，" + it("i") + "＝1，2，3．")
    sub("（1）在两种摸球方式下分别猜想事件 " + it("A") + "<sub>1</sub>，" + it("A")
        + "<sub>2</sub>，" + it("A") + "<sub>3</sub> 发生的概率的大小关系；")
    sub("（2）重复做 10 次试验，求事件 " + it("A") + "<sub>1</sub>，" + it("A")
        + "<sub>2</sub>，" + it("A") + "<sub>3</sub> 发生的频率，并填入下表．")
    out.append('<table class="ntab mtx t32"><thead><tr><th>频率</th><th>放回摸球</th>'
               '<th>不放回摸球</th></tr></thead><tbody>'
               '<tr><td>' + sub2("f", "10") + "(" + sub2(it("A"), "1") + ')</td>'
               '<td></td><td></td></tr>'
               '<tr><td>' + sub2("f", "10") + "(" + sub2(it("A"), "2") + ')</td>'
               '<td></td><td></td></tr>'
               '<tr><td>' + sub2("f", "10") + "(" + sub2(it("A"), "3") + ')</td>'
               '<td></td><td></td></tr></tbody></table>')
    sub("（3）在两种摸球方式下，第 3 次摸到红球的频率 " + sub2("f", "10") + "(" + it("A")
        + "<sub>3</sub>) 差别大吗？在不放回摸球方式下，事件 " + it("A") + "<sub>1</sub>，"
        + it("A") + "<sub>2</sub>，" + it("A") + "<sub>3</sub> 的频率差别大吗？请说明原因．")

    html = "\n".join(out)
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(?<=</span>) +(?=<i>)", "", html)
    html = re.sub(r"(?<=</span>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"<sup>([^<]*)</sup>",
                  r'<sup style="font-size:.8em;line-height:0;vertical-align:.5em">\1</sup>', html)
    html = re.sub(r"<sub>([^<]*)</sub>",
                  r'<sub style="font-size:.72em;line-height:0;vertical-align:-.28em">\1</sub>', html)
    return [{"kind": "raw", "html": html}]


def _reshape_102(blocks):
    """10.2「事件的相互独立性」+ 习题 10.2（1-based 页 256–260 / 页脚 249–253）。

    - 两个试验（抛两枚硬币、有放回摸球）各算出 P(AB)=P(A)P(B)，再由此提炼定义；
      试验 2 的样本空间与三个事件都是长列举，靠 `nw()` 与半角样本点保持可断行。
    - 「相互独立」在首次出现处标蓝，后文简称「独立」。
    - 旁注（三个事件两两独立时 P(ABC) 不一定成立）用 `aside.note` 右绕排。
    - 例 2 的第 (4) 问给「方法 1 / 方法 2」两条解法，方法号标蓝。
    """
    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 5:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def nw(x):
        return '<span style="white-space:nowrap">%s</span>' % x

    def ovl(x):
        return '<span class="ovl" style="margin:0 .12em">%s</span>' % x

    def frac(a, b):
        return ('<span class="frac" style="font-size:17px;vertical-align:middle">'
                '<span class="fn">%s</span><span class="fd">%s</span></span>' % (a, b))

    def P(x):
        return it("P") + "(" + x + ")"

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def fig(name, capt, cap_px=300, side=False):
        from PIL import Image
        w = min(cap_px, int(round(Image.open(str(OUT / "img" / name)).width / 3.0 * 1.62)))
        cap = '<p class="figcap">%s</p>' % capt if capt else ""
        if side:
            out.append('<div class="figside"><figure class="fig"><img src="img/%s" '
                       'style="width:%dpx" alt="教材插图"></figure>%s</div>' % (name, w, cap))
        else:
            out.append('<figure class="fig"><img src="img/%s" style="width:%dpx" '
                       'alt="教材插图"></figure>%s' % (name, w, cap))

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h, lead="解："):
        pre = '<span class="lead">%s</span>' % lead if lead else ""
        out.append('<p class="sol">%s%s</p>' % (pre, h))

    def boxm(kind, label, paras):
        out.append('<div class="box %s"><div class="tag">%s</div>%s</div>'
                   % (kind, label, "".join("<p>%s</p>" % x for x in paras)))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def h3(name):
        out.append('<p class="h3num">%s</p>' % name)

    # —— 引言 ——
    para("前面我们研究过互斥事件、对立事件的概率性质，还研究过和事件的概率计算方法．对于积事件的"
         "概率，你能提出什么值得研究的问题吗？")
    para("我们知道，积事件 " + it("AB") + " 就是事件 " + it("A") + " 与事件 " + it("B")
         + " 同时发生．因此，积事件 " + it("AB") + " 发生的概率一定与事件 " + it("A") + "，"
         + it("B") + " 发生的概率有关．那么，这种关系会是怎样的呢？")
    para("下面我们来讨论一类与积事件有关的特殊问题．")

    boxm("explore", "探究", [
        "下面两个随机试验各定义了一对随机事件 " + it("A") + " 和 " + it("B")
        + "，你觉得事件 " + it("A") + " 发生与否会影响事件 " + it("B") + " 发生的概率吗？",
        "试验 1：分别抛掷两枚质地均匀的硬币，" + it("A") + "＝“第一枚硬币正面朝上”，" + it("B")
        + "＝“第二枚硬币反面朝上”．",
        "试验 2：一个袋子中装有标号分别是 1，2，3，4 的 4 个球，除标号外没有其他差异．采用有放回"
        "方式从袋中依次任意摸出两球．设 " + it("A") + "＝“第一次摸到球的标号小于 3”，" + it("B")
        + "＝“第二次摸到球的标号小于 3”．",
        "分别计算 " + P(it("A")) + "，" + P(it("B")) + "，" + P(it("A") + it("B"))
        + "，你有什么发现？",
    ])
    para("显然，对于试验 1，因为两枚硬币分别抛掷，第一枚硬币的抛掷结果与第二枚硬币的抛掷结果互相"
         "不受影响，所以事件 " + it("A") + " 发生与否不影响事件 " + it("B") + " 发生的概率．")
    para("对于试验 2，因为是有放回摸球，第一次摸球的结果与第二次摸球的结果互相不受影响，所以事件 "
         + it("A") + " 发生与否也不影响事件 " + it("B") + " 发生的概率．")

    para("在试验 1 中，用 1 表示硬币“正面朝上”，用 0 表示硬币“反面朝上”，则样本空间为")
    eq("Ω＝｛(1,1),(1,0),(0,1),(0,0)｝，")
    para("包含 4 个发生的可能性相等的样本点．而 " + it("A") + "＝｛(1,1),(1,0)｝，" + it("B")
         + "＝｛(1,0),(0,0)｝，所以 " + it("AB") + "＝｛(1,0)｝．由古典概型概率计算公式，得")
    eq(P(it("A")) + "＝" + P(it("B")) + "＝" + frac("1", "2") + "，" + P(it("AB")) + "＝"
       + frac("1", "4") + "．")
    para("于是")
    eq(P(it("AB")) + "＝" + P(it("A")) + P(it("B")) + "．")
    para("积事件 " + it("AB") + " 的概率 " + P(it("AB")) + " 恰好等于 " + P(it("A")) + " 与 "
         + P(it("B")) + " 的乘积．")

    para("在试验 2 中，样本空间 Ω＝｛(" + it("m") + "," + it("n") + ") | " + it("m") + ","
         + it("n") + "∈｛1,2,3,4｝｝，包含 16 个发生的可能性相等的样本点．而")
    eq(it("A") + "＝｛(1,1),(1,2),(1,3),(1,4),(2,1),(2,2),(2,3),(2,4)｝，")
    eq(it("B") + "＝｛(1,1),(1,2),(2,1),(2,2),(3,1),(3,2),(4,1),(4,2)｝，")
    eq(it("AB") + "＝｛(1,1),(1,2),(2,1),(2,2)｝，")
    para("所以")
    eq(P(it("A")) + "＝" + P(it("B")) + "＝" + frac("1", "2") + "，" + P(it("AB")) + "＝"
       + frac("1", "4") + "．")
    para("于是也有")
    eq(P(it("AB")) + "＝" + P(it("A")) + P(it("B")) + "．")
    para("积事件 " + it("AB") + " 的概率 " + P(it("AB")) + " 也等于 " + P(it("A")) + " 与 "
         + P(it("B")) + " 的乘积．")

    # —— 定义 ——
    para("从上述两个试验的共性中得到启发，我们引入这种事件关系的一般定义：")
    para("对任意两个事件 " + it("A") + " 与 " + it("B") + "，如果")
    eq(P(it("AB")) + "＝" + P(it("A")) + P(it("B")))
    para("成立，则称事件 " + it("A") + " 与事件 " + it("B") + " " + kw("相互独立")
         + "，简称为" + kw("独立") + "．")
    para("由两个事件相互独立的定义，容易验证必然事件 Ω、不可能事件 ∅ 都与任意事件相互独立．这是"
         "因为必然事件 Ω 总会发生，不会受任何事件是否发生的影响；同样，不可能事件 ∅ 总不会发生，"
         "也不受任何事件是否发生的影响．当然，它们也不影响其他事件是否发生．")

    # —— 旁注：三个事件两两独立不一定 P(ABC)=P(A)P(B)P(C) ——

    boxm("explore", "探究", [
        "互为对立的两个事件是非常特殊的一种事件关系．如果事件 " + it("A") + " 与事件 " + it("B")
        + " 相互独立，那么它们的对立事件是否也相互独立？以有放回摸球试验为例，分别验证 " + it("A")
        + " 与 " + ovl(it("B")) + "，" + ovl(it("A")) + " 与 " + it("B") + "，" + ovl(it("A"))
        + " 与 " + ovl(it("B")) + " 是否独立，你有什么发现？",
    ])
    out.append('<aside class="note"><p>我们知道，如果三个事件 ' + it("A") + "，" + it("B") + "，"
               + it("C") + " 两两互斥，那么概率加法公式 " + P(it("A") + "∪" + it("B") + "∪"
               + it("C")) + "＝" + P(it("A")) + "＋" + P(it("B")) + "＋" + P(it("C"))
               + ' 成立．但当三个事件 ' + it("A") + "，" + it("B") + "，" + it("C")
               + " 两两独立时，等式 " + P(it("A") + it("B") + it("C")) + "＝" + P(it("A")) + P(it("B"))
               + P(it("C")) + ' 不一定成立．</p></aside>')
    para("对于 " + it("A") + " 与 " + ovl(it("B")) + "，因为 " + it("A") + "＝" + it("A")
         + it("B") + "∪" + it("A") + ovl(it("B")) + "，而且 " + it("AB") + " 与 " + it("A")
         + ovl(it("B")) + " 互斥，所以")
    eq(P(it("A")) + "＝" + P(it("A") + it("B") + "∪" + it("A") + ovl(it("B"))) + "＝"
       + P(it("AB")) + "＋" + P(it("A") + ovl(it("B"))) + "＝" + P(it("A")) + P(it("B")) + "＋"
       + P(it("A") + ovl(it("B"))) + "，")
    para("所以")
    eq(P(it("A") + ovl(it("B"))) + "＝" + P(it("A")) + "－" + P(it("A")) + P(it("B")))
    eq("＝" + P(it("A")) + "(1－" + P(it("B")) + ")＝" + P(it("A")) + P(ovl(it("B"))) + "．")
    para("由事件的独立性定义，" + it("A") + " 与 " + ovl(it("B")) + " 相互独立．")
    para("类似地，可以证明事件 " + ovl(it("A")) + " 与 " + it("B") + "，" + ovl(it("A")) + " 与 "
         + ovl(it("B")) + " 也都相互独立．")

    # —— 例 1：不放回摸球，不独立 ——
    exam("1", "一个袋子中有标号分别为 1，2，3，4 的 4 个球，除标号外没有其他差异．采用不放回方式"
              "从中任意摸球两次．设事件 " + it("A") + "＝“第一次摸出球的标号小于 3”，事件 " + it("B")
         + "＝“第二次摸出球的标号小于 3”，那么事件 " + it("A") + " 与事件 " + it("B")
         + " 是否相互独立？")
    sol("因为样本空间 Ω＝｛(" + it("m") + "," + it("n") + ") | " + it("m") + "," + it("n")
        + "∈｛1,2,3,4｝，且 " + it("m") + "≠" + it("n") + "｝，包含 12 个发生的可能性相等的"
        "样本点．而")
    eq(it("A") + "＝｛(1,2),(1,3),(1,4),(2,1),(2,3),(2,4)｝，")
    eq(it("B") + "＝｛(1,2),(2,1),(3,1),(3,2),(4,1),(4,2)｝，")
    para("所以")
    eq(P(it("A")) + "＝" + P(it("B")) + "＝" + frac("6", "12") + "＝" + frac("1", "2") + "，"
       + P(it("AB")) + "＝" + frac("2", "12") + "＝" + frac("1", "6") + "．")
    para("此时 " + P(it("AB")) + "≠" + P(it("A")) + P(it("B")) + "．因此，事件 " + it("A")
         + " 与事件 " + it("B") + " 不独立．")

    # —— 例 2：射击 ——
    exam("2", "甲、乙两名射击运动员进行射击比赛，甲的中靶概率为 0.8，乙的中靶概率为 0.9，两人各"
              "射击一次，求下列事件的概率：")
    sub("（1）两人都中靶；")
    sub("（2）恰好有一人中靶；")
    sub("（3）两人都脱靶；")
    sub("（4）至少有一人中靶．")
    sol("设 " + it("A") + "＝“甲中靶”，" + it("B") + "＝“乙中靶”．从要求的概率可知，需要先分别"
        "求 " + it("A") + "，" + it("B") + " 的对立事件 " + ovl(it("A")) + "，" + ovl(it("B"))
        + " 的概率，并利用 " + it("A") + "，" + it("B") + "，" + ovl(it("A")) + "，"
        + ovl(it("B")) + " 构建相应的事件．", "分析：")
    sol("设 " + it("A") + "＝“甲中靶”，" + it("B") + "＝“乙中靶”，则 " + ovl(it("A"))
        + "＝“甲脱靶”，" + ovl(it("B")) + "＝“乙脱靶”．由于两个人射击的结果互不影响，所以 "
        + it("A") + " 与 " + it("B") + " 相互独立，" + it("A") + " 与 " + ovl(it("B")) + "，"
        + ovl(it("A")) + " 与 " + it("B") + "，" + ovl(it("A")) + " 与 " + ovl(it("B"))
        + " 都相互独立．")
    para("由已知可得，" + P(it("A")) + "＝0.8，" + P(it("B")) + "＝0.9，" + P(ovl(it("A")))
         + "＝0.2，" + P(ovl(it("B"))) + "＝0.1．")
    para("（1）" + it("AB") + "＝“两人都中靶”，由事件的独立性定义，得")
    eq(P(it("AB")) + "＝" + P(it("A")) + P(it("B")) + "＝0.8×0.9＝0.72．")
    para("（2）“恰好有一人中靶”＝" + it("A") + ovl(it("B")) + "∪" + ovl(it("A")) + it("B")
         + "，且 " + it("A") + ovl(it("B")) + " 与 " + ovl(it("A")) + it("B")
         + " 互斥，根据概率的加法公式和事件的独立性定义，得")
    eq(P(it("A") + ovl(it("B")) + "∪" + ovl(it("A")) + it("B")) + "＝" + P(it("A") + ovl(it("B")))
       + "＋" + P(ovl(it("A")) + it("B")) + "＝" + P(it("A")) + P(ovl(it("B"))) + "＋"
       + P(ovl(it("A"))) + P(it("B")))
    eq("＝0.8×0.1＋0.2×0.9＝0.26．")
    para("（3）事件“两人都脱靶”＝" + ovl(it("A")) + ovl(it("B")) + "，所以")
    eq(P(ovl(it("A")) + ovl(it("B"))) + "＝" + P(ovl(it("A"))) + P(ovl(it("B")))
       + "＝0.2×0.1＝0.02．")
    para("（4）" + kw("方法 1") + "：事件“至少有一人中靶”＝" + it("AB") + "∪" + it("A")
         + ovl(it("B")) + "∪" + ovl(it("A")) + it("B") + "，且 " + it("AB") + "，" + it("A")
         + ovl(it("B")) + " 与 " + ovl(it("A")) + it("B") + " 两两互斥，所以")
    eq(P(it("AB") + "∪" + it("A") + ovl(it("B")) + "∪" + ovl(it("A")) + it("B")) + "＝"
       + P(it("AB")) + "＋" + P(it("A") + ovl(it("B"))) + "＋" + P(ovl(it("A")) + it("B")))
    eq("＝" + P(it("AB")) + "＋" + P(it("A") + ovl(it("B")) + "∪" + ovl(it("A")) + it("B")))
    eq("＝0.72＋0.26＝0.98．")
    para(kw("方法 2") + "：由于事件“至少有一人中靶”的对立事件是“两人都脱靶”，根据对立事件的"
         "性质，得事件“至少有一人中靶”的概率为")
    eq("1－" + P(ovl(it("A")) + ovl(it("B"))) + "＝1－0.02＝0.98．")

    # —— 例 3：星队猜成语 ——
    exam("3", "甲、乙两人组成“星队”参加猜成语活动，每轮活动由甲、乙各猜一个成语，已知甲每轮猜"
              "对的概率为" + frac("3", "4") + "，乙每轮猜对的概率为" + frac("2", "3")
         + "．在每轮活动中，甲和乙猜对与否互不影响，各轮结果也互不影响．求“星队”在两轮活动中猜对"
           "3 个成语的概率．")
    sol("两轮活动猜对 3 个成语，相当于事件“甲猜对 1 个，乙猜对 2 个”、事件“甲猜对 2 个，乙猜对"
        "1 个”的和事件发生．", "分析：")
    sol("设 " + it("A") + "<sub>1</sub>，" + it("A") + "<sub>2</sub> 分别表示甲两轮猜对 1 个，"
        "2 个成语的事件，" + it("B") + "<sub>1</sub>，" + it("B") + "<sub>2</sub> 分别表示乙两轮"
        "猜对 1 个，2 个成语的事件．根据独立性假定，得")
    eq(P(it("A") + "<sub>1</sub>") + "＝" + frac("3", "4") + "×" + frac("1", "4") + "＋"
       + frac("1", "4") + "×" + frac("3", "4") + "＝" + frac("3", "8") + "，" + P(it("A")
       + "<sub>2</sub>") + "＝(" + frac("3", "4") + ")<sup>2</sup>＝" + frac("9", "16") + "，")
    eq(P(it("B") + "<sub>1</sub>") + "＝" + frac("2", "3") + "×" + frac("1", "3") + "＋"
       + frac("1", "3") + "×" + frac("2", "3") + "＝" + frac("4", "9") + "，" + P(it("B")
       + "<sub>2</sub>") + "＝(" + frac("2", "3") + ")<sup>2</sup>＝" + frac("4", "9") + "．")
    para("设 " + it("A") + "＝“两轮活动‘星队’猜对 3 个成语”，则 " + it("A") + "＝" + it("A")
         + "<sub>1</sub>" + it("B") + "<sub>2</sub>∪" + it("A") + "<sub>2</sub>" + it("B")
         + "<sub>1</sub>，且 " + it("A") + "<sub>1</sub>" + it("B") + "<sub>2</sub> 与 " + it("A")
         + "<sub>2</sub>" + it("B") + "<sub>1</sub> 互斥，" + it("A") + "<sub>1</sub> 与 " + it("B")
         + "<sub>2</sub>，" + it("A") + "<sub>2</sub> 与 " + it("B") + "<sub>1</sub> 分别相互"
         "独立，所以")
    eq(P(it("A")) + "＝" + P(it("A") + "<sub>1</sub>" + it("B") + "<sub>2</sub>") + "＋"
       + P(it("A") + "<sub>2</sub>" + it("B") + "<sub>1</sub>") + "＝" + P(it("A") + "<sub>1</sub>")
       + P(it("B") + "<sub>2</sub>") + "＋" + P(it("A") + "<sub>2</sub>") + P(it("B")
       + "<sub>1</sub>"))
    eq("＝" + frac("3", "8") + "×" + frac("4", "9") + "＋" + frac("9", "16") + "×" + frac("4", "9")
       + "＝" + frac("5", "12") + "．")
    para("因此，“星队”在两轮活动中猜对 3 个成语的概率是" + frac("5", "12") + "．")

    # —— 练习 ——
    drill("练习")
    para("1.分别抛掷两枚质地均匀的硬币，设事件 " + it("A") + "＝“第 1 枚正面朝上”，事件 " + it("B")
         + "＝“第 2 枚正面朝上”，事件 " + it("C") + "＝“两枚硬币朝上的面相同”，"
         + it("A") + "，" + it("B") + "，" + it("C") + " 中哪两个相互独立？")
    para("2.设样本空间 Ω＝｛" + it("a") + "," + it("b") + "," + it("c") + "," + it("d")
         + "｝含有等可能的样本点，且")
    eq(it("A") + "＝｛" + it("a") + "," + it("b") + "｝，" + it("B") + "＝｛" + it("a") + ","
       + it("c") + "｝，" + it("C") + "＝｛" + it("a") + "," + it("d") + "｝．")
    para("请验证 " + it("A") + "，" + it("B") + "，" + it("C") + " 三个事件两两独立，但 " + P(it("A")
         + it("B") + it("C")) + "≠" + P(it("A")) + P(it("B")) + P(it("C")) + "．")
    para("3.天气预报报道：元旦假期甲地的降雨概率是 0.2，乙地的降雨概率是 0.3．假定在这段时间内"
         "两地是否降雨相互之间没有影响，计算在这段时间内：")
    sub("（1）甲、乙两地都降雨的概率；")
    sub("（2）甲、乙两地都不降雨的概率；")
    sub("（3）至少一个地方降雨的概率．")
    para("4.证明必然事件 Ω 和不可能事件 ∅ 与任意事件相互独立．")

    # —— 习题 10.2 ——
    drill("习题 10.2")
    h3("复习巩固")
    para("1.掷两枚质地均匀的骰子，设 " + it("A") + "＝“第一枚出现奇数点”，" + it("B")
         + "＝“第二枚出现偶数点”，则 " + it("A") + " 与 " + it("B") + " 的关系为（　　）．")
    out.append('<p class="sub q12"><span class="qcol">（A）互斥</span>'
               '<span class="qcol">（B）互为对立</span></p>')
    out.append('<p class="sub q12"><span class="qcol">（C）相互独立</span>'
               '<span class="qcol">（D）相等</span></p>')
    para("2.假设 " + P(it("A")) + "＝0.7，" + P(it("B")) + "＝0.8，且 " + it("A") + " 与 "
         + it("B") + " 相互独立，则 " + P(it("AB")) + "＝______，" + P(it("A") + "∪" + it("B"))
         + "＝______．")
    para("3.若 " + P(it("A")) + "＞0，" + P(it("B")) + "＞0，证明：事件 " + it("A") + "，"
         + it("B") + " 相互独立与 " + it("A") + "，" + it("B") + " 互斥不能同时成立．")
    h3("综合运用")
    para("4.甲、乙两人独立地破译一份密码，已知各人能破译的概率分别是" + frac("1", "3") + "，"
         + frac("1", "4") + "，求：")
    sub("（1）两人都成功破译的概率；")
    sub("（2）密码被成功破译的概率．")
    fig("s102-p5.png", "（第 5 题）", 218, side=True)
    para("5.如图，一个正八面体，八个面分别标以数字 1 到 8，任意抛掷一次这个正八面体，观察它与地面"
         "接触的面上的数字，得到样本空间为 Ω＝｛1,2,3,4,5,6,7,8｝．构造适当的事件 " + it("A") + "，"
         + it("B") + "，" + it("C") + "，使 " + P(it("A") + it("B") + it("C")) + "＝"
         + P(it("A")) + P(it("B")) + P(it("C")) + " 成立，但不满足 " + it("A") + "，" + it("B")
         + "，" + it("C") + " 两两独立．")
    h3("拓广探索")
    para(nw("6.分析如下三个随机试验及指定的随机事件，并解答下面的问题．"))
    sub(it("E") + "<sub>1</sub>：抛掷两枚质地均匀的硬币；事件 " + it("A") + "＝“两枚都正面"
        "朝上”．")
    sub(it("E") + "<sub>2</sub>：向一个目标射击两次，每次命中目标的概率为 0.6；事件 " + it("B")
        + "＝“命中两次目标”．")
    sub(it("E") + "<sub>3</sub>：从包含 2 个红球，3 个黄球的袋子中依次不放回任意摸出两球；事件 "
        + it("C") + "＝“两次都摸到红球”．")
    sub("（1）用适当的符号表示试验的可能结果，分别写出各试验的样本空间；")
    sub("（2）指出这三个试验的共同特征和区别；")
    sub("（3）分别求 " + it("A") + "，" + it("B") + "，" + it("C") + " 的概率．")

    html = "\n".join(out)
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(?<=</span>) +(?=<i>)", "", html)
    html = re.sub(r"(?<=</span>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"<sup>([^<]*)</sup>",
                  r'<sup style="font-size:.72em;line-height:0;vertical-align:.55em">\1</sup>', html)
    html = re.sub(r"<sub>([^<]*)</sub>",
                  r'<sub style="font-size:.72em;line-height:0;vertical-align:-.28em">\1</sub>', html)
    return [{"kind": "raw", "html": html}]


def _reshape_1014(blocks):
    """10.1.4「概率的基本性质」+ 习题 10.1（1-based 页 248 下半–255 / 页脚 241–248）。

    - 六个性质是页面骨架，每个性质都用「蓝色性质号 + 条件 + 公式」的三段式；
      性质 3/4/6 前面各带一个探究框，性质 5 由古典概型的 n(A)≤n(B) 引出。
    - 例 11 的扑克牌照片右侧绕排，例 12 的树状图（图 10.1-11）居中大图。
    - 习题 10.1 按「复习巩固 / 综合运用 / 拓广探索」三段收在同一页页尾，
      其中练习第 3 题、习题第 13/17 题的统计表用 HTML 重做，第 1/15 题的插图裁原页。
    """
    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 5:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def nw(x):
        return '<span style="white-space:nowrap">%s</span>' % x

    def ovl(x):
        return '<span class="ovl" style="margin:0 .12em">%s</span>' % x

    def frac(a, b):
        return ('<span class="frac" style="font-size:17px;vertical-align:middle">'
                '<span class="fn">%s</span><span class="fd">%s</span></span>' % (a, b))

    def P(x):
        return it("P") + "(" + x + ")"

    def N(x):
        return it("n") + "(" + x + ")"

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def fig(name, capt, cap_px=620, side=False):
        from PIL import Image
        w = min(cap_px, int(round(Image.open(str(OUT / "img" / name)).width / 3.0 * 1.62)))
        cap = '<p class="figcap">%s</p>' % capt if capt else ""
        if side:
            out.append('<div class="figside"><figure class="fig"><img src="img/%s" '
                       'style="width:%dpx" alt="教材插图"></figure>%s</div>' % (name, w, cap))
        else:
            out.append('<figure class="fig"><img src="img/%s" style="width:%dpx" '
                       'alt="教材插图"></figure>%s' % (name, w, cap))

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h, lead="解："):
        pre = '<span class="lead">%s</span>' % lead if lead else ""
        out.append('<p class="sol">%s%s</p>' % (pre, h))

    def boxm(kind, label, paras):
        out.append('<div class="box %s"><div class="tag">%s</div>%s</div>'
                   % (kind, label, "".join("<p>%s</p>" % x for x in paras)))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def h3(name):
        out.append('<p class="h3num">%s</p>' % name)

    para("一般而言，给出了一个数学对象的定义，就可以从定义出发研究这个数学对象的性质．例如，在给出"
         "指数函数的定义后，我们从定义出发研究了指数函数的定义域、值域、单调性、特殊点的函数值等"
         "性质，这些性质在解决问题时可以发挥很大的作用．类似地，在给出了概率的定义后，我们来研究"
         "概率的基本性质．")
    boxm("think", "思考", ["你认为可以从哪些角度研究概率的性质？"])
    para("下面我们从定义出发研究概率的性质，例如：概率的取值范围；特殊事件的概率；事件有某些特殊"
         "关系时，它们的概率之间的关系；等等．")
    para("由概率的定义可知：")
    para("任何事件的概率都是非负的；")
    para("在每次试验中，必然事件一定发生，不可能事件一定不会发生．")
    para("一般地，概率有如下性质：")
    para(kw("性质 1") + "　对任意的事件 " + it("A") + "，都有")
    eq(P(it("A")) + "≥0．")
    para(kw("性质 2") + "　必然事件的概率为 1，不可能事件的概率为 0，即")
    eq(P("Ω") + "＝1，" + P("∅") + "＝0．")

    para("在“事件的关系和运算”中我们研究过事件之间的某些关系．具有这些关系的事件的概率之间会有"
         "什么关系呢？")
    boxm("explore", "探究", [
        "设事件 " + it("A") + " 与事件 " + it("B") + " 互斥，和事件 " + it("A") + "∪" + it("B")
        + " 的概率与事件 " + it("A") + "，" + it("B") + " 的概率之间具有怎样的关系？",
    ])
    para("我们先来看 10.1.2 节例 6．在例 6 中，事件 " + it("R") + "＝“两次都摸到红球”与事件 "
         + it("G") + "＝“两次都摸到绿球”互斥，" + it("R") + "∪" + it("G")
         + "＝“两次摸到的球颜色相同”．")
    para("因为 " + N(it("R")) + "＝2，" + N(it("G")) + "＝2，" + N(it("R") + "∪" + it("G"))
         + "＝2＋2＝4，所以")
    eq(P(it("R")) + "＝" + P(it("G")) + "＝" + frac("2", "12") + "，")
    eq(P(it("R") + "∪" + it("G")) + "＝" + frac("4", "12") + "．")
    para("因此")
    eq(P(it("R") + "∪" + it("G")) + "＝" + frac("2＋2", "12") + "＝" + P(it("R")) + "＋"
       + P(it("G")) + "．")
    para("对于古典概型，因为事件 " + it("A") + " 与事件 " + it("B") + " 互斥，即 " + it("A")
         + " 与 " + it("B") + " 不含有相同的样本点，所以 " + N(it("A") + "∪" + it("B")) + "＝"
         + N(it("A")) + "＋" + N(it("B")) + "，这等价于 " + P(it("A") + "∪" + it("B")) + "＝"
         + P(it("A")) + "＋" + P(it("B")) + "，即两个互斥事件的和事件的概率等于这两个事件的概率"
         "之和．一般地，我们有互斥事件的概率加法公式：")
    para(kw("性质 3") + "　如果事件 " + it("A") + " 与事件 " + it("B") + " 互斥，那么 "
         + P(it("A") + "∪" + it("B")) + "＝" + P(it("A")) + "＋" + P(it("B")) + "．")
    para("互斥事件的概率加法公式可以推广到多个事件的情况．如果事件 " + it("A") + "<sub>1</sub>，"
         + it("A") + "<sub>2</sub>，…，" + it("A") + "<sub>" + it("m") + "</sub> 两两互斥，那么"
         "事件 " + it("A") + "<sub>1</sub>∪" + it("A") + "<sub>2</sub>∪…∪" + it("A") + "<sub>"
         + it("m") + "</sub> 发生的概率等于这 " + it("m") + " 个事件分别发生的概率之和，即")
    eq(P(it("A") + "<sub>1</sub>∪" + it("A") + "<sub>2</sub>∪…∪" + it("A") + "<sub>" + it("m")
       + "</sub>") + "＝" + P(it("A") + "<sub>1</sub>") + "＋" + P(it("A") + "<sub>2</sub>") + "＋…＋"
       + P(it("A") + "<sub>" + it("m") + "</sub>") + "．")

    boxm("explore", "探究", [
        "设事件 " + it("A") + " 和事件 " + it("B") + " 互为对立事件，它们的概率有什么关系？",
    ])
    para("因为事件 " + it("A") + " 和事件 " + it("B") + " 互为对立事件，所以和事件 " + it("A")
         + "∪" + it("B") + " 为必然事件，即 " + P(it("A") + "∪" + it("B")) + "＝1．由性质 3，得")
    eq("1＝" + P(it("A") + "∪" + it("B")) + "＝" + P(it("A")) + "＋" + P(it("B")) + "．")
    para("由此我们得到")
    para(kw("性质 4") + "　如果事件 " + it("A") + " 与事件 " + it("B") + " 互为对立事件，那么 "
         + P(it("B")) + "＝1－" + P(it("A")) + "，" + P(it("A")) + "＝1－" + P(it("B")) + "．")

    para("在古典概型中，对于事件 " + it("A") + " 与事件 " + it("B") + "，如果 " + it("A")
         + "⊆" + it("B") + "，那么 " + N(it("A")) + "≤" + N(it("B")) + "．于是 "
         + frac(N(it("A")), N("Ω")) + "≤" + frac(N(it("B")), N("Ω")) + "，即 " + P(it("A"))
         + "≤" + P(it("B")) + "．")
    para("一般地，对于事件 " + it("A") + " 与事件 " + it("B") + "，如果 " + it("A") + "⊆"
         + it("B") + "，即事件 " + it("A") + " 发生，则事件 " + it("B") + " 一定发生，那么事件 "
         + it("A") + " 的概率不超过事件 " + it("B") + " 的概率．于是我们有概率的单调性：")
    para(kw("性质 5") + "　如果 " + it("A") + "⊆" + it("B") + "，那么 " + P(it("A")) + "≤"
         + P(it("B")) + "．")
    para("由性质 5 可得，对于任意事件 " + it("A") + "，因为 ∅⊆" + it("A") + "⊆Ω，所以 0≤"
         + P(it("A")) + "≤1．")

    boxm("think", "思考", [
        "在 10.1.2 节例 6 的摸球试验中，“两个球中有红球”＝" + it("R") + "<sub>1</sub>∪" + it("R")
        + "<sub>2</sub>，那么 " + P(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>") + " 和 "
        + P(it("R") + "<sub>1</sub>") + "＋" + P(it("R") + "<sub>2</sub>")
        + " 相等吗？如果不相等，请你说明原因，并思考如何计算 "
        + P(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>") + "．",
    ])
    para("因为 " + N("Ω") + "＝12，" + N(it("R") + "<sub>1</sub>") + "＝" + N(it("R")
         + "<sub>2</sub>") + "＝6，" + N(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>")
         + "＝10，所以 " + P(it("R") + "<sub>1</sub>") + "＝" + P(it("R") + "<sub>2</sub>") + "＝"
         + frac("6", "12") + "，" + P(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>") + "＝"
         + frac("10", "12") + "．因此 " + P(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>")
         + "≠" + P(it("R") + "<sub>1</sub>") + "＋" + P(it("R") + "<sub>2</sub>") + "．这是因为 "
         + it("R") + "<sub>1</sub>∩" + it("R") + "<sub>2</sub>＝｛(1，2)，(2，1)｝≠∅，即事件 "
         + it("R") + "<sub>1</sub>，" + it("R") + "<sub>2</sub> 不是互斥的，容易得到")
    eq(P(it("R") + "<sub>1</sub>∪" + it("R") + "<sub>2</sub>") + "＝" + P(it("R") + "<sub>1</sub>")
       + "＋" + P(it("R") + "<sub>2</sub>") + "－" + P(it("R") + "<sub>1</sub>∩" + it("R")
       + "<sub>2</sub>") + "．")
    para("一般地，我们有如下的性质：")
    para(kw("性质 6") + "　设 " + it("A") + "，" + it("B") + " 是一个随机试验中的两个事件，我们有")
    eq(P(it("A") + "∪" + it("B")) + "＝" + P(it("A")) + "＋" + P(it("B")) + "－"
       + P(it("A") + "∩" + it("B")) + "．")
    para("显然，性质 3 是性质 6 的特殊情况．")
    para("利用上述概率的性质，可以简化概率的计算．")

    fig("s1014-f11cards.png", "", 262, side=True)
    exam("11", "从一副不包括大小王牌的 52 张扑克牌中随机抽取一张，设事件 " + it("A")
         + "＝“抽到红桃”，事件 " + it("B") + "＝“抽到方块”，" + P(it("A")) + "＝" + P(it("B"))
         + "＝" + frac("1", "4") + "．那么")
    sub(nw("（1）" + it("C") + "＝“抽到红花色”，求 " + P(it("C")) + "；"))
    sub(nw("（2）" + it("D") + "＝“抽到黑花色”，求 " + P(it("D")) + "．"))
    sol("（1）因为 " + it("C") + "＝" + it("A") + "∪" + it("B") + "，且 " + it("A") + " 与 "
        + it("B") + " 不会同时发生，所以 " + it("A") + " 与 " + it("B") + " 是互斥事件．根据"
        "互斥事件的概率加法公式，得")
    eq(P(it("C")) + "＝" + P(it("A")) + "＋" + P(it("B")) + "＝" + frac("1", "4") + "＋"
       + frac("1", "4") + "＝" + frac("1", "2") + "．")
    sol("（2）因为 " + it("C") + " 与 " + it("D") + " 互斥，又因为 " + it("C") + "∪" + it("D")
        + " 是必然事件，所以 " + it("C") + " 与 " + it("D") + " 互为对立事件．因此", "")
    eq(P(it("D")) + "＝1－" + P(it("C")) + "＝1－" + frac("1", "2") + "＝" + frac("1", "2") + "．")

    exam("12", "为了推广一种新饮料，某饮料生产企业开展了有奖促销活动：将 6 罐这种饮料装一箱，"
         "每箱中都放置 2 罐能够中奖的饮料．若从一箱中随机抽出 2 罐，能中奖的概率为多少？")
    sol("“中奖”包括第一罐中奖但第二罐不中奖、第一罐不中奖但第二罐中奖、两罐都中奖三种情况．"
        "如果设 " + it("A") + "＝“中奖”，" + it("A") + "<sub>1</sub>＝“第一罐中奖”，" + it("A")
        + "<sub>2</sub>＝“第二罐中奖”，那么就可以通过事件的运算构建相应事件，并利用概率的性质"
        "解决问题．", "分析：")
    sol("设事件 " + it("A") + "＝“中奖”，事件 " + it("A") + "<sub>1</sub>＝“第一罐中奖”，事件 "
        + it("A") + "<sub>2</sub>＝“第二罐中奖”，那么事件 " + it("A") + "<sub>1</sub>" + it("A")
        + "<sub>2</sub>＝“两罐都中奖”，" + it("A") + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>"
        + "＝“第一罐中奖，第二罐不中奖”，" + ovl(it("A")) + "<sub>1</sub>" + it("A")
        + "<sub>2</sub>＝“第一罐不中奖，第二罐中奖”，且")
    eq(it("A") + "＝" + it("A") + "<sub>1</sub>" + it("A") + "<sub>2</sub>∪" + it("A")
       + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>∪" + ovl(it("A")) + "<sub>1</sub>"
       + it("A") + "<sub>2</sub>．")
    para("因为 " + it("A") + "<sub>1</sub>" + it("A") + "<sub>2</sub>，" + it("A") + "<sub>1</sub>"
         + ovl(it("A")) + "<sub>2</sub>，" + ovl(it("A")) + "<sub>1</sub>" + it("A")
         + "<sub>2</sub> 两两互斥，所以根据互斥事件的概率加法公式，可得")
    eq(P(it("A")) + "＝" + P(it("A") + "<sub>1</sub>" + it("A") + "<sub>2</sub>") + "＋"
       + P(it("A") + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>") + "＋"
       + P(ovl(it("A")) + "<sub>1</sub>" + it("A") + "<sub>2</sub>") + "．")
    para("我们借助树状图（图 10.1-11）来求相应事件的样本点数．")
    fig("s1014-f11.png", "图 10.1-11", 640)
    para("可以得到，样本空间包含的样本点个数为 " + N("Ω") + "＝6×5＝30，且每个样本点都是等可能"
         "的．因为 " + N(it("A") + "<sub>1</sub>" + it("A") + "<sub>2</sub>") + "＝2，"
         + N(it("A") + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>") + "＝8，"
         + N(ovl(it("A")) + "<sub>1</sub>" + it("A") + "<sub>2</sub>") + "＝8，所以")
    eq(P(it("A")) + "＝" + frac("2", "30") + "＋" + frac("8", "30") + "＋" + frac("8", "30") + "＝"
       + frac("18", "30") + "＝" + frac("3", "5") + "．")
    para("上述解法需要分若干种情况计算概率．注意到事件 " + it("A") + " 的对立事件是“不中奖”，即"
         "“两罐都不中奖”，由于 " + ovl(it("A")) + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>"
         + "＝“两罐都不中奖”，而 " + N(ovl(it("A")) + "<sub>1</sub>" + ovl(it("A"))
         + "<sub>2</sub>") + "＝4×3＝12，所以")
    eq(P(ovl(it("A")) + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>") + "＝" + frac("12", "30")
       + "＝" + frac("2", "5") + "．")
    para("因此")
    eq(P(it("A")) + "＝1－" + P(ovl(it("A")) + "<sub>1</sub>" + ovl(it("A")) + "<sub>2</sub>")
       + "＝1－" + frac("2", "5") + "＝" + frac("3", "5") + "．")

    drill("练习")
    para("1.已知 " + P(it("A")) + "＝0.5，" + P(it("B")) + "＝0.3．")
    sub("（1）如果 " + it("B") + "⊆" + it("A") + "，那么 " + P(it("A") + "∪" + it("B"))
        + "＝______，" + P(it("AB")) + "＝______；")
    sub("（2）如果 " + it("A") + "，" + it("B") + " 互斥，那么 " + P(it("A") + "∪" + it("B"))
        + "＝______，" + P(it("AB")) + "＝______．")
    para("2.指出下列表述中的错误：")
    sub("（1）某地区明天下雨的概率为 0.4，明天不下雨的概率为 0.5；")
    sub("（2）如果事件 " + it("A") + " 与事件 " + it("B") + " 互斥，那么一定有 " + P(it("A"))
        + "＋" + P(it("B")) + "＝1．")
    para("3.在学校运动会开幕式上，100 名学生组成一个方阵进行表演，他们按照性别（" + it("M")
         + "（男）、" + it("F") + "（女））及年级（" + it("G") + "<sub>1</sub>（高一）、" + it("G")
         + "<sub>2</sub>（高二）、" + it("G") + "<sub>3</sub>（高三））分类统计的人数如下表：")
    out.append('<table class="ntab mtx t32"><thead><tr><th>性别</th>'
               '<th>' + it("G") + '<sub>1</sub></th><th>' + it("G") + '<sub>2</sub></th>'
               '<th>' + it("G") + '<sub>3</sub></th></tr></thead><tbody>'
               '<tr><th>' + it("M") + '</th><td>18</td><td>20</td><td>14</td></tr>'
               '<tr><th>' + it("F") + '</th><td>17</td><td>24</td><td>7</td></tr>'
               '</tbody></table>')
    para("若从这 100 名学生中随机选一名学生，求下列概率：")
    eq(P(it("M")) + "＝______，" + P(it("F")) + "＝______，" + P(it("M") + "∪" + it("F"))
       + "＝______，" + P(it("MF")) + "＝______，")
    eq(P(it("G") + "<sub>1</sub>") + "＝______，" + P(it("M") + "∪" + it("G") + "<sub>2</sub>")
       + "＝______，" + P(it("F") + it("G") + "<sub>3</sub>") + "＝______．")

    drill("习题 10.1")
    h3("复习巩固")
    para("1.如图，抛掷一蓝、一黄两枚质地均匀的正四面体骰子，分别观察底面上的数字．")
    sub("（1）用表格表示试验的所有可能结果；")
    sub("（2）列举下列事件包含的样本点：")
    sub(nw(it("A") + "＝“两个数字相同”，" + it("B") + "＝“两个数字之和等于 5”，" + it("C")
         + "＝“蓝色骰子的数字为 2”．"))
    fig("s1014-p1.png", "（第 1 题）", 300)
    para("2.在某届世界杯足球赛上，" + it("a") + "，" + it("b") + "，" + it("c") + "，" + it("d")
         + " 四支球队进入了最后的比赛．在第一轮的两场比赛中，" + it("a") + " 对 " + it("b") + "，"
         + it("c") + " 对 " + it("d") + "，然后这两场比赛的胜者将进入冠亚军决赛，这两场比赛的"
         "负者比赛，决出第三名和第四名．比赛的一种最终可能结果记为 " + it("acbd")
         + "（表示 " + it("a") + " 胜 " + it("b") + "，" + it("c") + " 胜 " + it("d") + "，然后 "
         + it("a") + " 胜 " + it("c") + "，" + it("b") + " 胜 " + it("d") + "）．")
    sub("（1）写出比赛所有可能结果构成的样本空间；")
    sub("（2）设事件 " + it("A") + " 表示 " + it("a") + " 队获得冠军，写出 " + it("A")
        + " 包含的所有可能结果；")
    sub("（3）设事件 " + it("B") + " 表示 " + it("a") + " 队进入冠亚军决赛，写出 " + it("B")
        + " 包含的所有可能结果．")
    para("3.抛掷两枚质地均匀的硬币，设事件 " + it("A") + "＝“第一枚硬币正面朝上”，事件 "
         + it("B") + "＝“第二枚硬币反面朝上”．")
    sub("（1）写出样本空间，并列举 " + it("A") + " 和 " + it("B") + " 包含的样本点；")
    sub("（2）下列结论中正确的是（　　）．")
    out.append('<p class="sub q12"><span class="qcol">（A）' + it("A") + " 与 " + it("B")
               + ' 互为对立事件</span><span class="qcol">（B）' + it("A") + " 与 " + it("B")
               + ' 互斥</span></p>')
    out.append('<p class="sub q12"><span class="qcol">（C）' + it("A") + " 与 " + it("B")
               + ' 相等</span><span class="qcol">（D）' + P(it("A")) + "＝" + P(it("B"))
               + '</span></p>')
    para("4.判断下列说法是否正确．若错误，请举出反例．")
    sub("（1）互斥的事件一定是对立事件，对立事件不一定是互斥事件；")
    sub("（2）互斥的事件不一定是对立事件，对立事件一定是互斥事件；")
    sub("（3）事件 " + it("A") + " 与事件 " + it("B") + " 中至少有一个发生的概率一定比 " + it("A")
        + " 与 " + it("B") + " 中恰有一个发生的概率大；")
    sub("（4）事件 " + it("A") + " 与事件 " + it("B") + " 同时发生的概率一定比 " + it("A")
        + " 与 " + it("B") + " 中恰有一个发生的概率小．")
    para("5.生产某种产品需要两道工序，设事件 " + it("A") + "＝“第一道工序加工合格”，事件 "
         + it("B") + "＝“第二道工序加工合格”，用 " + it("A") + "，" + it("B") + "，"
         + ovl(it("A")) + "，" + ovl(it("B")) + " 表示下列事件：")
    eq(it("C") + "＝“产品合格”，" + it("D") + "＝“产品不合格”．")
    para("6.下面的三个游戏都是在袋子中装球，然后从袋子中不放回地取球．分别计算三个游戏中甲获胜的"
         "概率．你认为哪个游戏是公平的？")
    out.append('<table class="ntab mtx t33"><thead><tr><th>项目</th><th>游戏1</th>'
               '<th>游戏2</th><th>游戏3</th></tr></thead><tbody>'
               '<tr><th>袋子中球的数量和颜色</th><td>1 个红球和 1 个白球</td>'
               '<td>2 个红球和 2 个白球</td><td>3 个红球和 1 个白球</td></tr>'
               '<tr><th>取球规则</th><td>取 1 个球</td><td>依次取出 2 个球</td>'
               '<td>依次取出 2 个球</td></tr>'
               '<tr><th>获胜规则</th><td>取到红球→甲胜<br>取到白球→乙胜</td>'
               '<td>两个球同色→甲胜<br>两个球不同色→乙胜</td>'
               '<td>两个球同色→甲胜<br>两个球不同色→乙胜</td></tr>'
               '</tbody></table>')
    para("7.一个盒子中装有标号为 1，2，3，4，5 的 5 张标签，随机地选取两张标签，根据下列条件求"
         "两张标签上的数字为相邻整数的概率：")
    sub("（1）标签的选取是不放回的；")
    sub("（2）标签的选取是有放回的．")
    para("8.从长度为 1，3，5，7，9 的 5 条线段中任取 3 条，求这三条线段能构成一个三角形的概率．")

    h3("综合运用")
    para("9.一个盒子中装有 6 支圆珠笔，其中 3 支一等品，2 支二等品和 1 支三等品．若从中任取 2 支，"
         "那么下列事件的概率各是多少？")
    sub(nw("（1）" + it("A") + "＝“恰有 1 支一等品”；"))
    sub(nw("（2）" + it("B") + "＝“两支都是一等品”；"))
    sub(nw("（3）" + it("C") + "＝“没有三等品”．"))
    para("10.抛掷一红一绿两颗质地均匀的六面体骰子，记下骰子朝上面的点数．若用 " + it("x")
         + " 表示红色骰子的点数，用 " + it("y") + " 表示绿色骰子的点数，用 (" + it("x") + "，"
         + it("y") + ") 表示一次试验的结果．设 " + it("A") + "＝“两个点数之和等于 8”，" + it("B")
         + "＝“至少有一颗骰子的点数为 5”，" + it("C") + "＝“红色骰子上的点数大于 4”．")
    sub("（1）求事件 " + it("A") + "，" + it("B") + "，" + it("C") + " 的概率；")
    sub("（2）求事件 " + it("A") + "∪" + it("B") + "，" + it("A") + "∩" + it("B") + " 的概率．")
    para("11.某人有 4 把钥匙，其中 2 把能打开门．")
    sub("（1）如果先随机取一把钥匙试着开门，接着再从剩下的三把钥匙中随机选一把开门，那么第二次"
         "才能打开门的概率有多大？")
    sub("（2）如果先随机取一把钥匙试着开门，第一次试过的钥匙又混进去，再随机选一把钥匙开门，"
         "那么第二次才能打开门的概率又有多大？")
    para("12.假设有 5 个条件类似的女孩（把她们分别记为 " + it("A") + "，" + it("B") + "，"
         + it("C") + "，" + it("D") + "，" + it("E") + "）应聘秘书工作，但只有 2 个秘书职位，"
         "因此 5 个人中只有 2 人能被录用．如果 5 个人被录用的机会相等，分别计算下列事件的概率：")
    sub("（1）女孩 " + it("A") + " 得到一个职位；")
    sub("（2）女孩 " + it("A") + " 和 " + it("B") + " 各得到一个职位；")
    sub("（3）女孩 " + it("A") + " 或 " + it("B") + " 得到一个职位．")
    para("13.某射击运动员平时训练成绩的统计结果如下：")
    out.append('<table class="ntab mtx t32"><thead><tr><th>命中环数</th><th>6</th><th>7</th><th>8</th>'
               '<th>9</th><th>10</th></tr></thead><tbody><tr><th>频率</th><td>0.1</td><td>0.15</td>'
               '<td>0.25</td><td>0.3</td><td>0.2</td></tr></tbody></table>')
    para("如果这名运动员只射击一次，求下列事件的概率：")
    sub("（1）命中 10 环；")
    sub("（2）命中的环数大于 8 环；")
    sub("（3）命中的环数小于 9 环；")
    sub("（4）命中的环数不超过 5 环．")
    para("14.将一枚质地均匀的骰子连续抛掷 3 次，求下列事件的概率：")
    sub("（1）没有出现 6 点；")
    sub("（2）至少出现一次 6 点；")
    sub("（3）三个点数之和为 9．")

    h3("拓广探索")
    para("15.如图是某班级 50 名学生订阅数学、语文、英语学习资料的情况，其中 " + it("A")
         + " 表示订阅数学学习资料的学生，" + it("B") + " 表示订阅语文学习资料的学生，" + it("C")
         + " 表示订阅英语学习资料的学生．")
    sub("（1）从这个班任意选择一名学生，用自然语言描述 1，4，5，8 各区域所代表的事件；")
    sub("（2）用 " + it("A") + "，" + it("B") + "，" + it("C") + " 表示下列事件：")
    sub("① 至少订阅一种学习资料；")
    sub("② 恰好订阅一种学习资料；")
    sub("③ 没有订阅任何学习资料．")
    fig("s1014-p15.png", "（第 15 题）", 330)
    para("16.从 1～20 这 20 个整数中随机选择一个数，设事件 " + it("A") + " 表示选到的数能被 2 "
         "整除，事件 " + it("B") + " 表示选到的数能被 3 整除．求下列事件的概率：")
    sub("（1）这个数既能被 2 整除也能被 3 整除；")
    sub("（2）这个数能被 2 整除或能被 3 整除；")
    sub("（3）这个数既不能被 2 整除也不能被 3 整除．")
    para("17.某品牌计算机售后保修期为 1 年，根据大量的维修记录资料，这种品牌的计算机在使用一年内"
         "维修次数最多的是 3 次，其中维修 1 次的占 15%，维修 2 次的占 6%，维修 3 次的占 4%．")
    sub("（1）某人购买了一台这个品牌的计算机，设 " + it("A") + "<sub>" + it("k")
        + "</sub>＝“保修期内需要维修 " + it("k") + " 次”，" + it("k") + "＝0，1，2，3，请填写"
        "下表：")
    out.append('<table class="ntab mtx t32"><thead><tr><th>事件</th><th>' + it("A")
               + '<sub>0</sub></th><th>' + it("A") + '<sub>1</sub></th><th>' + it("A")
               + '<sub>2</sub></th><th>' + it("A") + '<sub>3</sub></th></tr></thead><tbody>'
               '<tr><th>概率</th><td></td><td></td><td></td><td></td></tr></tbody></table>')
    para("事件 " + it("A") + "<sub>0</sub>，" + it("A") + "<sub>1</sub>，" + it("A")
         + "<sub>2</sub>，" + it("A") + "<sub>3</sub> 是否满足两两互斥？是否满足等可能性？")
    sub("（2）求下列事件的概率：")
    sub(nw("① " + it("A") + "＝“在保修期内需要维修”；"))
    sub(nw("② " + it("B") + "＝“在保修期内不需要维修”；"))
    sub(nw("③ " + it("C") + "＝“在保修期内维修不超过 1 次”．"))

    html = "\n".join(out)
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</span>) +(?=<i>)", "", html)
    html = re.sub(r"(?<=</span>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(</i>(?:<sub>[^<]*</sub>)?)，(?=<i>)", r"\1,", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"<sup>([^<]*)</sup>",
                  r'<sup style="font-size:.72em;line-height:0;vertical-align:.55em">\1</sup>', html)
    html = re.sub(r"<sub>([^<]*)</sub>",
                  r'<sub style="font-size:.72em;line-height:0;vertical-align:-.28em">\1</sub>', html)
    return [{"kind": "raw", "html": html}]


def _reshape_1013(blocks):
    """10.1.3「古典概型」（1-based 页 242 底–248 / 页脚 235–241）。

    - 本页无插图，只有一张 6×6 的「表 10.1-2」（例 9 的两次摸球结果矩阵），按原页重做表格。
    - 页面骨架：概率的引入 → 思考（三个试验的共同特征）→ 有限性/等可能性 → 古典概型的定义
      → 思考（两个待度量的试验）→ 逐个算比值 → 一般定义 P(A)=n(A)/n(Ω) → 例 7/例 8/例 9/例 10
      → 归纳框（解题的一般思路）→ 练习 3 题。
    - 分式一律走 frac()（.frac/.fn/.fd），正文里的比值用行内分式，独立成行的用 p.eq。
    """
    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 5:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def nw(x):
        return '<span style="white-space:nowrap">%s</span>' % x.replace(" ", "&nbsp;")

    def frac(a, b):
        return ('<span class="frac" style="font-size:17px;vertical-align:middle">'
                '<span class="fn">%s</span><span class="fd">%s</span></span>' % (a, b))

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h, lead="解："):
        out.append('<p class="sol"><span class="lead">%s</span>%s</p>' % (lead, h))

    def boxm(kind, label, paras):
        out.append('<div class="box %s"><div class="tag">%s</div>%s</div>'
                   % (kind, label, "".join("<p>%s</p>" % x for x in paras)))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def note(html):
        out.append('<aside class="note">%s</aside>' % html)

    para("研究随机现象，最重要的是知道随机事件发生的可能性大小．对随机事件发生可能性大小的度量"
         "（数值）称为事件的" + kw("概率") + "（probability），事件 " + it("A") + " 的概率用 "
         + it("P") + "(" + it("A") + ") 表示．")
    para("我们知道，通过试验和观察的方法可以得到一些事件的概率估计．但这种方法耗时多，而且得到的"
         "仅是概率的近似值．能否通过建立适当的数学模型，直接计算随机事件的概率呢？")
    boxm("think", "思考", [
        "在 10.1.1 节中，我们讨论过彩票摇号试验、抛掷一枚均匀硬币的试验及掷一枚质地均匀骰子的"
        "试验，它们的共同特征有哪些？",
    ])
    para("考察这些试验的共同特征，就是要看它们的样本点及样本空间有哪些共性．可以发现，它们具有"
         "如下共同特征：")
    sub("（1）" + kw("有限性") + "：样本空间的样本点只有有限个；")
    sub("（2）" + kw("等可能性") + "：每个样本点发生的可能性相等．")
    para("我们将具有以上两个特征的试验称为" + kw("古典概型试验") + "，其数学模型称为"
         + kw("古典概率模型") + "，简称" + kw("古典概型") + "．")
    para("下面我们就来研究古典概型．")

    boxm("think", "思考", [
        "考虑下面两个随机试验，如何度量事件 " + it("A") + " 和事件 " + it("B") + " 发生的可能性大小？",
        "（1）一个班级中有 18 名男生、22 名女生．采用抽签的方式，从中随机选择一名学生，事件 "
        + nw(it("A") + "＝“抽到男生”") + "；",
        "（2）抛掷一枚质地均匀的硬币 3 次，事件 " + nw(it("B") + "＝“恰好一次正面朝上”") + "．",
    ])
    para("对于问题（1），班级中共有 40 名学生，从中选择一名学生，因为是随机选取的，所以选到每个"
         "学生的可能性都相等，这是一个古典概型．")
    para("抽到男生的可能性大小，取决于男生数在班级学生数中所占的比例大小．因此，可以用男生数与"
         "班级学生数的比值来度量．显然，这个随机试验的样本空间中有 40 个样本点，而事件 " + it("A")
         + "＝“抽到男生”包含 18 个样本点．因此，事件 " + it("A") + " 发生的可能性大小为 "
         + frac("18", "40") + "＝" + frac("9", "20") + "．")
    para("对于问题（2），我们用 1 表示硬币“正面朝上”，用 0 表示硬币“反面朝上”，则试验的样本空间")
    eq("Ω＝｛(1,1,1)，(1,1,0)，(1,0,1)，(1,0,0)，")
    eq("(0,1,1)，(0,1,0)，(0,0,1)，(0,0,0)｝，")
    para("共有 8 个样本点，且每个样本点是等可能发生的，所以这是一个古典概型．")
    para("事件 " + it("B") + " 发生的可能性大小，取决于这个事件包含的样本点在样本空间包含的样本点"
         "中所占的比例大小．因此，可以用事件包含的样本点数与样本空间包含的样本点数的比值来度量．"
         "因为 " + it("B") + "＝｛(1,0,0)，(0,1,0)，(0,0,1)｝，所以事件 " + it("B")
         + " 发生的可能性大小为 " + frac("3", "8") + "．")

    para("一般地，设试验 " + it("E") + " 是古典概型，样本空间 Ω 包含 " + it("n") + " 个样本点，"
         "事件 " + it("A") + " 包含其中的 " + it("k") + " 个样本点，则定义事件 " + it("A") + " 的概率")
    eq(it("P") + "(" + it("A") + ")＝" + frac(it("k"), it("n")) + "＝"
       + frac(it("n") + "(" + it("A") + ")", it("n") + "(Ω)") + "．")
    para("其中，" + it("n") + "(" + it("A") + ") 和 " + it("n") + "(Ω) 分别表示事件 " + it("A")
         + " 和样本空间 Ω 包含的样本点个数．")
    note("<b>①</b>法国数学家拉普拉斯（P. S. Laplace，1749—1827）在 1812 年把该式作为概率的"
         "一般定义，现在称它为概率的古典定义．")

    exam("7", "单项选择题是标准化考试中常用的题型，一般是从 " + it("A") + "，" + it("B") + "，"
         + it("C") + "，" + it("D") + " 四个选项中选择一个正确答案．如果考生掌握了考查的内容，"
         "他可以选择唯一正确的答案．假设考生有一题不会做，他随机地选择一个答案，答对的概率是多少？")
    sol("试验有选 " + it("A") + "、选 " + it("B") + "、选 " + it("C") + "、选 " + it("D")
        + " 共 4 种可能结果，试验的样本空间可以表示为 Ω＝｛" + it("A") + "，" + it("B") + "，"
        + it("C") + "，" + it("D") + "｝．考生随机选择一个答案，表明每个样本点发生的可能性相等，"
        "所以这是一个古典概型．设 " + it("M") + "＝“选中正确答案”，因为正确答案是唯一的，所以 "
        + it("n") + "(" + it("M") + ")＝1．所以，考生随机选择一个答案，答对的概率")
    eq(it("P") + "(" + it("M") + ")＝" + frac("1", "4") + "．")
    boxm("think", "思考", [
        "在标准化考试中也有多选题，多选题是从 " + it("A") + "，" + it("B") + "，" + it("C") + "，"
        + it("D") + " 四个选项中选出所有正确的答案（四个选项中至少有两个选项是正确的）．你认为"
        "单选题和多选题哪种更难选对？为什么？",
    ])

    exam("8", "抛掷两枚质地均匀的骰子（标记为Ⅰ号和Ⅱ号），观察两枚骰子分别可能出现的基本结果．")
    sub("（1）写出这个试验的样本空间，并判断这个试验是否为古典概型；")
    sub("（2）求下列事件的概率：")
    sub(nw(it("A") + "＝“两个点数之和是 5”；"))
    sub(nw(it("B") + "＝“两个点数相等”；"))
    sub(nw(it("C") + "＝“Ⅰ号骰子的点数大于Ⅱ号骰子的点数”．"))
    sol("（1）抛掷一枚骰子有 6 种等可能的结果，Ⅰ号骰子的每一个结果都可与Ⅱ号骰子的任意一个结果"
        "配对，组成掷两枚骰子试验的一个结果．用数字 " + it("m") + " 表示Ⅰ号骰子出现的点数是 "
        + it("m") + "，数字 " + it("n") + " 表示Ⅱ号骰子出现的点数是 " + it("n") + "，则数组 ("
        + it("m") + "，" + it("n") + ") 表示这个试验的一个样本点．因此该试验的样本空间")
    eq("Ω＝｛(" + it("m") + "，" + it("n") + ")｜" + it("m") + "，" + it("n")
       + "∈｛1,2,3,4,5,6｝｝，")
    para("其中共有 36 个样本点．")
    para("由于骰子的质地均匀，所以各个样本点出现的可能性相等，因此这个试验是古典概型．")
    sol("（2）因为 " + it("A") + "＝｛(1,4)，(2,3)，(3,2)，(4,1)｝，所以 " + it("n") + "("
        + it("A") + ")＝4，从而")
    eq(it("P") + "(" + it("A") + ")＝" + frac(it("n") + "(" + it("A") + ")", it("n") + "(Ω)")
       + "＝" + frac("4", "36") + "＝" + frac("1", "9") + "；")
    para("因为 " + it("B") + "＝｛(1,1)，(2,2)，(3,3)，(4,4)，(5,5)，(6,6)｝，所以 " + it("n")
         + "(" + it("B") + ")＝6，从而")
    eq(it("P") + "(" + it("B") + ")＝" + frac(it("n") + "(" + it("B") + ")", it("n") + "(Ω)")
       + "＝" + frac("6", "36") + "＝" + frac("1", "6") + "；")
    para("因为")
    eq(it("C") + "＝｛(2,1)，(3,1)，(3,2)，(4,1)，(4,2)，(4,3)，(5,1)，(5,2)，")
    eq("(5,3)，(5,4)，(6,1)，(6,2)，(6,3)，(6,4)，(6,5)｝，")
    para("所以 " + it("n") + "(" + it("C") + ")＝15，从而")
    eq(it("P") + "(" + it("C") + ")＝" + frac(it("n") + "(" + it("C") + ")", it("n") + "(Ω)")
       + "＝" + frac("15", "36") + "＝" + frac("5", "12") + "．")

    boxm("think", "思考", [
        "在例 8 中，为什么要给两枚骰子标上记号？如果不给两枚骰子标记号，会出现什么情况？你能解释"
        "其中的原因吗？",
    ])
    para("如果不给两枚骰子标记号，则不能区分所抛掷的两个点数分别属于哪枚骰子，如抛掷出的结果是 "
         "1 点和 2 点，有可能第一枚骰子的结果是 1 点，也有可能第二枚骰子的结果是 1 点．这样，(1，2) "
         "和 (2，1) 的结果将无法区别．")
    para("当不给两枚骰子标记号时，试验的样本空间 Ω₁＝｛(" + it("m") + "，" + it("n") + ")｜"
         + it("m") + "，" + it("n") + "∈｛1,2,3,4,5,6｝，且 " + it("m") + "≤" + it("n")
         + "｝，则 " + it("n") + "(Ω₁)＝21．其中，事件 " + it("A") + "＝“两个点数之和是 5”的结果变为 "
         + it("A") + "＝｛(1,4)，(2,3)｝，这时 " + it("P") + "(" + it("A") + ")＝" + frac("2", "21")
         + "．")
    boxm("think", "思考", [
        "同一个事件的概率，为什么会出现两个不同的结果呢？",
    ])
    para("可以发现，36 个结果都是等可能的；而合并为 21 个可能结果时，(1，1) 和 (1，2) 发生的"
         "可能性大小不等，这不符合古典概型特征，所以不能用古典概型公式计算概率，因此 "
         + it("P") + "(" + it("A") + ")＝" + frac("2", "21") + " 是错误的．")

    boxm("sum", "归纳", [
        "求解古典概型问题的一般思路：",
        "（1）明确试验的条件及要观察的结果，用适当的符号（字母、数字、数组等）表示试验的可能结果"
        "（借助图表可以帮助我们不重不漏地列出所有的可能结果）；",
        "（2）根据实际问题情境判断样本点的等可能性；",
        "（3）计算样本点总个数及事件 " + it("A") + " 包含的样本点个数，求出事件 " + it("A")
        + " 的概率．",
    ])

    exam("9", "袋子中有 5 个大小质地完全相同的球，其中 2 个红球、3 个黄球，从中不放回地依次随机"
         "摸出 2 个球，求下列事件的概率：")
    sub(nw(it("A") + "＝“第一次摸到红球”；"))
    sub(nw(it("B") + "＝“第二次摸到红球”；"))
    sub(nw(it("AB") + "＝“两次都摸到红球”．"))
    sol("将两个红球编号为 1，2，三个黄球编号为 3，4，5．第一次摸球时有 5 种等可能的结果，对应"
        "第一次摸球的每个可能结果，第二次摸球时都有 4 种等可能的结果．将两次摸球的结果配对，"
        "组成 20 种等可能的结果，用表 10.1-2 表示．")

    rows = []
    for i in range(1, 6):
        cells = []
        for j in range(1, 6):
            cells.append("<td>×</td>" if i == j else "<td>(%d,%d)</td>" % (i, j))
        rows.append("<tr><th>%d</th>%s</tr>" % (i, "".join(cells)))
    out.append('<table class="ntab mtx t32"><caption>表 10.1-2</caption>'
               '<thead><tr><th rowspan="2">第一次</th><th colspan="5">第二次</th></tr>'
               '<tr><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th></tr></thead><tbody>'
               + "".join(rows) + "</tbody></table>")

    sol("（1）第一次摸到红球的可能结果有 8 种（表中第 1，2 行），即")
    eq(it("A") + "＝｛(1,2)，(1,3)，(1,4)，(1,5)，")
    eq("(2,1)，(2,3)，(2,4)，(2,5)｝，")
    para("所以")
    eq(it("P") + "(" + it("A") + ")＝" + frac("8", "20") + "＝" + frac("2", "5") + "．")
    sol("（2）第二次摸到红球的可能结果也有 8 种（表中第 1，2 列），即")
    eq(it("B") + "＝｛(2,1)，(3,1)，(4,1)，(5,1)，")
    eq("(1,2)，(3,2)，(4,2)，(5,2)｝，")
    para("所以")
    eq(it("P") + "(" + it("B") + ")＝" + frac("8", "20") + "＝" + frac("2", "5") + "．")
    sol("（3）事件 " + it("AB") + " 包含 2 个可能结果，即 " + it("AB") + "＝｛(1,2)，(2,1)｝，"
        "所以")
    eq(it("P") + "(" + it("AB") + ")＝" + frac("2", "20") + "＝" + frac("1", "10") + "．")
    note("<b>?</b>如果同时摸出 2 个球，那么事件“摸出的 2 个球都是红球”的概率是多少？")

    exam("10", "从两名男生（记为 " + it("B") + "<sub>1</sub> 和 " + it("B") + "<sub>2</sub>）、"
         "两名女生（记为 " + it("G") + "<sub>1</sub> 和 " + it("G") + "<sub>2</sub>）中任意抽取两人．")
    sub("（1）分别写出有放回简单随机抽样、不放回简单随机抽样和按性别等比例分层随机抽样的样本"
         "空间；")
    sub("（2）在三种抽样方式下，分别计算抽到的两人都是男生的概率．")
    sol("设第一次抽取的人记为 " + it("x") + "<sub>1</sub>，第二次抽取的人记为 " + it("x")
        + "<sub>2</sub>，则可用数组 (" + it("x") + "<sub>1</sub>，" + it("x")
        + "<sub>2</sub>) 表示样本点．")
    para("（1）根据相应的抽样方法可知：")
    para("有放回简单随机抽样的样本空间")
    eq("Ω<sub>1</sub>＝｛(" + it("B") + "<sub>1</sub>," + it("B") + "<sub>1</sub>)，("
       + it("B") + "<sub>1</sub>," + it("B") + "<sub>2</sub>)，(" + it("B") + "<sub>1</sub>,"
       + it("G") + "<sub>1</sub>)，(" + it("B") + "<sub>1</sub>," + it("G") + "<sub>2</sub>)，("
       + it("B") + "<sub>2</sub>," + it("B") + "<sub>1</sub>)，(" + it("B") + "<sub>2</sub>,"
       + it("B") + "<sub>2</sub>)，")
    eq("(" + it("B") + "<sub>2</sub>," + it("G") + "<sub>1</sub>)，(" + it("B") + "<sub>2</sub>,"
       + it("G") + "<sub>2</sub>)，(" + it("G") + "<sub>1</sub>," + it("B") + "<sub>1</sub>)，("
       + it("G") + "<sub>1</sub>," + it("B") + "<sub>2</sub>)，(" + it("G") + "<sub>1</sub>,"
       + it("G") + "<sub>1</sub>)，(" + it("G") + "<sub>1</sub>," + it("G") + "<sub>2</sub>)，")
    eq("(" + it("G") + "<sub>2</sub>," + it("B") + "<sub>1</sub>)，(" + it("G") + "<sub>2</sub>,"
       + it("B") + "<sub>2</sub>)，(" + it("G") + "<sub>2</sub>," + it("G") + "<sub>1</sub>)，("
       + it("G") + "<sub>2</sub>," + it("G") + "<sub>2</sub>)｝，")
    para("不放回简单随机抽样的样本空间")
    eq("Ω<sub>2</sub>＝｛(" + it("B") + "<sub>1</sub>," + it("B") + "<sub>2</sub>)，("
       + it("B") + "<sub>1</sub>," + it("G") + "<sub>1</sub>)，(" + it("B") + "<sub>1</sub>,"
       + it("G") + "<sub>2</sub>)，(" + it("B") + "<sub>2</sub>," + it("B")
       + "<sub>1</sub>)，(" + it("B") + "<sub>2</sub>," + it("G") + "<sub>1</sub>)，("
       + it("B") + "<sub>2</sub>," + it("G") + "<sub>2</sub>)，")
    eq("(" + it("G") + "<sub>1</sub>," + it("B") + "<sub>1</sub>)，(" + it("G") + "<sub>1</sub>,"
       + it("B") + "<sub>2</sub>)，(" + it("G") + "<sub>1</sub>," + it("G") + "<sub>2</sub>)，("
       + it("G") + "<sub>2</sub>," + it("B") + "<sub>1</sub>)，(" + it("G") + "<sub>2</sub>,"
       + it("B") + "<sub>2</sub>)，(" + it("G") + "<sub>2</sub>," + it("G") + "<sub>1</sub>)｝，")
    para("按性别等比例分层随机抽样，先从男生中抽一人，再从女生中抽一人，其样本空间")
    eq("Ω<sub>3</sub>＝｛(" + it("B") + "<sub>1</sub>," + it("G") + "<sub>1</sub>)，("
       + it("B") + "<sub>1</sub>," + it("G") + "<sub>2</sub>)，(" + it("B") + "<sub>2</sub>,"
       + it("G") + "<sub>1</sub>)，(" + it("B") + "<sub>2</sub>," + it("G") + "<sub>2</sub>)｝．")
    para("（2）设事件 " + it("A") + "＝“抽到两名男生”，则")
    para("对于有放回简单随机抽样，")
    eq(it("A") + "＝｛(" + it("B") + "<sub>1</sub>," + it("B") + "<sub>1</sub>)，(" + it("B")
       + "<sub>1</sub>," + it("B") + "<sub>2</sub>)，(" + it("B") + "<sub>2</sub>," + it("B")
       + "<sub>1</sub>)，(" + it("B") + "<sub>2</sub>," + it("B") + "<sub>2</sub>)｝．")
    para("因为抽中样本空间 Ω<sub>1</sub> 中每一个样本点的可能性都相等，所以这是一个古典概型．"
         "因此")
    eq(it("P") + "(" + it("A") + ")＝" + frac("4", "16") + "＝" + frac("1", "4") + "．")
    para("对于不放回简单随机抽样，")
    eq(it("A") + "＝｛(" + it("B") + "<sub>1</sub>," + it("B") + "<sub>2</sub>)，(" + it("B")
       + "<sub>2</sub>," + it("B") + "<sub>1</sub>)｝．")
    para("因为抽中样本空间 Ω<sub>2</sub> 中每一个样本点的可能性都相等，所以这是一个古典概型．"
         "因此")
    eq(it("P") + "(" + it("A") + ")＝" + frac("2", "12") + "＝" + frac("1", "6") + "．")
    para("因为按性别等比例分层随机抽样，不可能抽到两名男生，所以 " + it("A") + "＝∅，因此 "
         + it("P") + "(" + it("A") + ")＝0．")

    para("例 10 表明，同一个事件 " + it("A") + "＝“抽到两名男生”发生的概率，在按性别等比例分层"
         "随机抽样时最小，在不放回简单随机抽样时次之，在有放回简单随机抽样时最大．因此，抽样方法"
         "不同，则样本空间不同，某个事件发生的概率也可能不同．")
    para("上一章我们研究过通过抽样调查估计树人中学高一学生平均身高的问题．我们知道，简单随机抽样"
         "使总体中每一个个体都有相等的机会被抽中，但因为抽样的随机性，有可能会出现全是男生的"
         "“极端”样本，这就可能高估总体的平均身高．上述计算表明，在总体的男、女生人数相同的情况"
         "下，用有放回简单随机抽样进行抽样，出现全是男生的样本的概率为 0.25；用不放回简单随机"
         "抽样进行抽样，出现全是男生的样本的概率约为 0.167，可以有效地降低出现“极端”样本的概率．"
         "特别是，在按性别等比例分层随机抽样中，全是男生的样本出现的概率为 0，真正避免了这类"
         "极端样本的出现．所以，改进抽样方法对于提高样本的代表性很重要．")

    drill("练习")
    sub("1.判断下面的解答是否正确，并说明理由．")
    sub("某运动员连续进行两次飞碟射击练习，观察命中目标的情况，用 " + it("y") + " 表示命中，用 "
         + it("n") + " 表示没有命中，那么试验的样本空间 Ω＝｛" + it("yy") + "，" + it("yn") + "，"
         + it("ny") + "，" + it("nn") + "｝，因此事件“两次射击都命中”的概率为 0.25．")
    sub("2.从一副不包括大小王的 52 张扑克牌中随机地抽一张牌，计算下列事件的概率：")
    drillrow = [
        ["（1）抽到的牌是 7；", "（2）抽到的牌不是 7；", "（3）抽到的牌是方块；"],
        ["（4）抽到 " + it("J") + " 或 " + it("Q") + " 或 " + it("K") + "；",
         "（5）抽到的牌既是红桃又是梅花；", "（6）抽到的牌比 6 大比 9 小；"],
        ["（7）抽到的牌是红花色；", "（8）抽到的牌是红花色或黑花色．"],
    ]
    for row in drillrow:
        out.append('<p class="sub q12">' + "".join(
            '<span class="qcol3">%s</span>' % x for x in row) + "</p>")
    sub("3.从 0～9 这 10 个数中随机选择一个数，求下列事件的概率：")
    out.append('<p class="sub q12"><span class="qcol">（1）这个数平方的个位数字为 1；</span>'
               '<span class="qcol">（2）这个数的四次方的个位数字为 1．</span></p>')

    html = "\n".join(out)
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(</i>(?:<sub>[^<]*</sub>)?)，(?=<i>)", r"\1,", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"<sup>([^<]*)</sup>",
                  r'<sup style="font-size:.72em;line-height:0;vertical-align:.55em">\1</sup>', html)
    html = re.sub(r"<sub>([^<]*)</sub>",
                  r'<sub style="font-size:.72em;line-height:0;vertical-align:-.28em">\1</sub>', html)
    return [{"kind": "raw", "html": html}]


def _reshape_1012(blocks):
    """10.1.2「事件的关系和运算」（1-based 页 238 底–242 / 页脚 231–235）。

    - 本页的骨架是「五个编号实例 → 一般定义 → 一张 Venn 图」重复五遍（包含、并、交、互斥、
      对立），七个图都靠在右栏绕排（.figside），所以要按「图 → 正文」的顺序插，
      让文字绕在左边；图 10.1-10（摸球结果矩阵）也一样。
    - 表 10.1-1 是 5 行 3 列的三线表，文本层抽出来是一格一串字，按原页重做。
    - 10.1.3 的标题在 242 页下半，不进本页：抽取只到练习第 2 题那一块。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 5:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def ovl(x):
        return '<span class="ovl" style="margin:0 .12em">%s</span>' % x

    def nw(x):
        return '<span style="white-space:nowrap">%s</span>' % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def wof(src, cap_px=300):
        return min(cap_px, int(round(Image.open(str(OUT / "img" / src)).width / 3.0 * 1.62)))

    def side(name, capt, cap_px=300):
        out.append('<div class="figside"><figure class="fig"><img src="img/%s" style="width:%dpx"'
                   ' alt="教材插图"></figure><p class="figcap">%s</p></div>'
                   % (name, wof(name, cap_px), capt))

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h, lead="解："):
        out.append('<p class="sol"><span class="lead">%s</span>%s</p>' % (lead, h))

    def boxm(kind, label, paras):
        out.append('<div class="box %s"><div class="tag">%s</div>%s</div>'
                   % (kind, label, "".join("<p>%s</p>" % p for p in paras)))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    para("从前面的学习中可以看到，我们在一个随机试验中可以定义很多随机事件．这些事件有的简单，"
         "有的复杂．我们希望从简单事件的概率推算出复杂事件的概率，所以需要研究事件之间的关系和运算．")
    boxm("explore", "探究", [
        "在掷骰子试验中，观察骰子朝上面的点数，可以定义许多随机事件，例如：",
        it("C") + "<sub>" + it("i") + "</sub>＝“点数为 " + it("i") + "”，" + it("i")
        + "＝1，2，3，4，5，6；",
        it("D") + "<sub>1</sub>＝“点数不大于 3”；" + it("D") + "<sub>2</sub>＝“点数大于 3”；",
        it("E") + "<sub>1</sub>＝“点数为 1 或 2”；" + it("E") + "<sub>2</sub>＝“点数为 2 或 3”；",
        it("F") + "＝“点数为偶数”；" + it("G") + "＝“点数为奇数”；",
        "……",
        "你还能写出这个试验中其他一些事件吗？请用集合的形式表示这些事件．借助集合与集合的关系和运算，"
        "你能发现这些事件之间的联系吗？",
    ])
    para("事实上，利用样本空间的子集表示事件，使我们可以利用集合的知识研究随机事件，从而为研究概率的"
         "性质与计算等提供有效而简便的方法．下面我们按照这一思路展开研究．")

    para("1．用集合的形式表示事件 " + it("C") + "<sub>1</sub>＝“点数为 1”和事件 " + it("G")
         + "＝“点数为奇数”，它们分别是 " + it("C") + "<sub>1</sub>＝｛1｝和 " + it("G")
         + "＝｛1，3，5｝．")
    side("s1012-f4.png", "图 10.1-4")
    para("显然，如果事件 " + it("C") + "<sub>1</sub> 发生，那么事件 " + it("G") + " 一定发生．"
         "事件之间的这种关系用集合的形式表示，就是｛1｝⊆｛1，3，5｝，即 " + it("C") + "<sub>1</sub>⊆"
         + it("G") + "．这时我们说事件 " + it("G") + " 包含事件 " + it("C") + "<sub>1</sub>．")
    para("一般地，若事件 " + it("A") + " 发生，则事件 " + it("B") + " 一定发生，我们就称事件 " + it("B")
         + " 包含事件 " + it("A") + "（或事件 " + it("A") + " 包含于事件 " + it("B") + "），记作 "
         + it("B") + "⊇" + it("A") + "（或 " + it("A") + "⊆" + it("B") + "）．可以用图 10.1-4 表示．")
    para("特别地，如果事件 " + it("B") + " 包含事件 " + it("A") + "，事件 " + it("A") + " 也包含事件 "
         + it("B") + "，即 " + it("B") + "⊇" + it("A") + " 且 " + it("A") + "⊇" + it("B") + "，"
         "则称事件 " + it("A") + " 与事件 " + it("B") + " " + kw("相等") + "，记作 "
         + nw(it("A") + "＝" + it("B")) + "．")

    para("2．用集合的形式表示事件 " + it("D") + "<sub>1</sub>＝“点数不大于 3”、事件 " + it("E")
         + "<sub>1</sub>＝“点数为 1 或 2”和事件 " + it("E") + "<sub>2</sub>＝“点数为 2 或 3”，"
         "它们分别是 " + it("D") + "<sub>1</sub>＝｛1，2，3｝，" + it("E") + "<sub>1</sub>＝｛1，2｝和 "
         + it("E") + "<sub>2</sub>＝｛2，3｝．")
    side("s1012-f5.png", "图 10.1-5")
    para("可以发现，事件 " + it("E") + "<sub>1</sub> 和事件 " + it("E") + "<sub>2</sub> 至少有一个发生，"
         "相当于事件 " + it("D") + "<sub>1</sub> 发生．事件之间的这种关系用集合的形式表示，就是"
         "｛1，2｝∪｛2，3｝＝｛1，2，3｝，即 " + it("E") + "<sub>1</sub>∪" + it("E")
         + "<sub>2</sub>＝" + it("D") + "<sub>1</sub>，这时我们称事件 " + it("D") + "<sub>1</sub> 为"
         "事件 " + it("E") + "<sub>1</sub> 和 " + it("E") + "<sub>2</sub> 的并事件．")
    para("一般地，事件 " + it("A") + " 与事件 " + it("B") + " 至少有一个发生，这样的一个事件中的样本点"
         "或者在事件 " + it("A") + " 中，或者在事件 " + it("B") + " 中，我们称这个事件为事件 " + it("A")
         + " 与事件 " + it("B") + " 的" + kw("并事件（或和事件）") + "，记作 "
         + nw(it("A") + "∪" + it("B") + "（或" + it("A") + "+" + it("B") + "）")
         + "．可以用图 10.1-5 中的绿色区域和"
         "黄色区域表示这个并事件．")

    para("3．事件 " + it("C") + "<sub>2</sub>＝“点数为 2”可以用集合的形式表示为 " + it("C")
         + "<sub>2</sub>＝｛2｝．可以发现，事件 " + it("E") + "<sub>1</sub>＝“点数为 1 或 2”和事件 "
         + it("E") + "<sub>2</sub>＝“点数为 2 或 3”同时发生，相当于事件 " + it("C") + "<sub>2</sub> "
         "发生．事件之间的这种关系用集合的形式表示，就是｛1，2｝∩｛2，3｝＝｛2｝，即 " + it("E")
         + "<sub>1</sub>∩" + it("E") + "<sub>2</sub>＝" + it("C") + "<sub>2</sub>．我们称事件 " + it("C")
         + "<sub>2</sub> 为事件 " + it("E") + "<sub>1</sub> 和 " + it("E") + "<sub>2</sub> 的交事件．")
    side("s1012-f6.png", "图 10.1-6")
    para("一般地，事件 " + it("A") + " 与事件 " + it("B") + " 同时发生，这样的一个事件中的样本点既在"
         "事件 " + it("A") + " 中，也在事件 " + it("B") + " 中，我们称这样的一个事件为事件 " + it("A")
         + " 与事件 " + it("B") + " 的" + kw("交事件（或积事件）") + "，记作 "
         + nw(it("A") + "∩" + it("B") + "（或" + it("AB") + "）")
         + "．可以用图 10.1-6 中的蓝色区域表示这个交事件．")

    para("4．用集合的形式表示事件 " + it("C") + "<sub>3</sub>＝“点数为 3”和事件 " + it("C")
         + "<sub>4</sub>＝“点数为 4”，它们分别是 " + it("C") + "<sub>3</sub>＝｛3｝，" + it("C")
         + "<sub>4</sub>＝｛4｝．显然，事件 " + it("C") + "<sub>3</sub> 与事件 " + it("C")
         + "<sub>4</sub> 不可能同时发生，用集合的形式表示这种关系，就是｛3｝∩｛4｝＝∅，即 " + it("C")
         + "<sub>3</sub>∩" + it("C") + "<sub>4</sub>＝∅．这时我们称事件 " + it("C") + "<sub>3</sub> 与"
         "事件 " + it("C") + "<sub>4</sub> " + kw("互斥") + "．")
    side("s1012-f7.png", "图 10.1-7")
    para("一般地，如果事件 " + it("A") + " 与事件 " + it("B") + " 不能同时发生，也就是说 " + it("A")
         + "∩" + it("B") + " 是一个不可能事件，即 " + it("A") + "∩" + it("B") + "＝∅，则称事件 "
         + it("A") + " 与事件 " + it("B") + " " + kw("互斥（或互不相容）") + "．可以用"
         "图 10.1-7 表示这两个事件互斥．")

    para("5．用集合的形式表示事件 " + it("F") + "＝“点数为偶数”、事件 " + it("G") + "＝“点数为奇数”，"
         "它们分别是 " + it("F") + "＝｛2，4，6｝，" + it("G") + "＝｛1，3，5｝．在任何一次试验中，"
         "事件 " + it("F") + " 与事件 " + it("G") + " 两者只能发生其中之一，而且也必然发生其中之一．"
         "事件之间的这种关系，用集合的形式可以表示为｛2，4，6｝∪｛1，3，5｝＝｛1，2，3，4，5，6｝，"
         "即 " + it("F") + "∪" + it("G") + "＝Ω，且｛2，4，6｝∩｛1，3，5｝＝∅，即 " + it("F")
         + "∩" + it("G") + "＝∅．此时我们称事件 " + it("F") + " 与事件 " + it("G") + " 互为"
         + kw("对立事件") + "．事件 " + it("D") + "<sub>1</sub> 与 " + it("D") + "<sub>2</sub> 也有"
         "这种关系．")
    side("s1012-f8.png", "图 10.1-8")
    para("一般地，如果事件 " + it("A") + " 和事件 " + it("B") + " 在任何一次试验中有且仅有一个发生，即 "
         + it("A") + "∪" + it("B") + "＝Ω，且 " + it("A") + "∩" + it("B") + "＝∅，那么称事件 "
         + it("A") + " 与事件 " + it("B") + " 互为" + kw("对立") + "．事件 " + it("A") + " 的对立事件"
         "记为 " + ovl(it("A")) + "，可以用图 10.1-8 表示．")

    para("综上所述，事件的关系或运算的含义，以及相应的符号表示如下（表 10.1-1）：")
    out.append(
        '<table class="ntab mtx"><caption>表 10.1-1</caption>'
        "<thead><tr><th>事件的关系或运算</th><th>含义</th><th>符号表示</th></tr></thead><tbody>"
        "<tr><th>包含</th><td>" + it("A") + " 发生导致 " + it("B") + " 发生</td><td>"
        + it("A") + "⊆" + it("B") + "</td></tr>"
        "<tr><th>并事件（和事件）</th><td>" + it("A") + " 与 " + it("B") + " 至少一个发生</td><td>"
        + it("A") + "∪" + it("B") + " 或 " + it("A") + "+" + it("B") + "</td></tr>"
        "<tr><th>交事件（积事件）</th><td>" + it("A") + " 与 " + it("B") + " 同时发生</td><td>"
        + it("A") + "∩" + it("B") + " 或 " + it("AB") + "</td></tr>"
        "<tr><th>互斥（互不相容）</th><td>" + it("A") + " 与 " + it("B") + " 不能同时发生</td><td>"
        + it("A") + "∩" + it("B") + "＝∅</td></tr>"
        "<tr><th>互为对立</th><td>" + it("A") + " 与 " + it("B") + " 有且仅有一个发生</td><td>"
        + it("A") + "∩" + it("B") + "＝∅，" + it("A") + "∪" + it("B") + "＝Ω</td></tr>"
        "</tbody></table>")
    para("类似地，我们可以定义多个事件的和事件以及积事件．例如，对于三个事件 " + it("A") + "，" + it("B")
         + "，" + it("C") + "，" + it("A") + "∪" + it("B") + "∪" + it("C") + "（或 " + it("A") + "+"
         + it("B") + "+" + it("C") + "）发生当且仅当 " + it("A") + "，" + it("B") + "，" + it("C")
         + " 中至少一个发生，" + it("A") + "∩" + it("B") + "∩" + it("C") + "（或 " + it("ABC")
         + "）发生当且仅当 " + it("A") + "，" + it("B") + "，" + it("C") + " 同时发生，等等．")

    side("s1012-f9.png", "图 10.1-9")
    exam("5", "如图 10.1-9，由甲、乙两个元件组成一个并联电路，每个元件可能正常或失效．设事件 "
         + nw(it("A") + "＝“甲元件正常”") + "，" + nw(it("B") + "＝“乙元件正常”") + "．")
    sub("（1）写出表示两个元件工作状态的样本空间；")
    sub("（2）用集合的形式表示事件 " + it("A") + "，" + it("B") + " 以及它们的对立事件；")
    sub("（3）用集合的形式表示事件 " + it("A") + "∪" + it("B") + " 和事件 " + ovl(it("A")) + "∩"
        + ovl(it("B")) + "，并说明它们的含义及关系．")
    sol("注意到试验由甲、乙两个元件的状态组成，所以可以用数组(" + it("x") + "<sub>1</sub>，" + it("x")
        + "<sub>2</sub>)表示样本点．这样，确定事件 " + it("A") + "，" + it("B") + " 所包含的样本点时，"
        "不仅要考虑甲元件的状态，还要考虑乙元件的状态．", "分析：")
    sol("（1）用 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub> 分别表示甲、乙两个元件的状态，"
        "则可以用（" + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>)表示这个并联电路的状态．"
        "以 1 表示元件正常，0 表示元件失效，则样本空间为 Ω＝｛（0，0），（0，1），（1，0），"
        "（1，1）｝．")
    para("（2）根据题意，可得")
    out.append('<p class="eq">' + it("A") + "＝｛（1，0），（1，1）｝，" + it("B") + "＝｛（0，1），"
               "（1，1）｝，</p>")
    out.append('<p class="eq">' + ovl(it("A")) + "＝｛（0，0），（0，1）｝，" + ovl(it("B"))
               + "＝｛（0，0），（1，0）｝．</p>")
    para("（3）" + it("A") + "∪" + it("B") + "＝｛（0，1），（1，0），（1，1）｝，" + it("A") + "∩"
         + it("B") + "＝｛（1，1）｝；" + it("A") + "∪" + it("B") + " 表示电路工作正常，"
         + ovl(it("A")) + "∩" + ovl(it("B")) + " 表示电路工作不正常；" + it("A") + "∪" + it("B")
         + " 和 " + ovl(it("A")) + "∩" + ovl(it("B")) + " 互为对立事件．")

    side("s1012-f10.png", "图 10.1-10")
    exam("6", "一个袋子中有大小和质地相同的 4 个球，其中有 2 个红色球（标号为 1 和 2），2 个绿色球"
         "（标号为 3 和 4），从袋中不放回地依次随机摸出 2 个球．设事件 "
         + nw(it("R") + "<sub>1</sub>＝“第一次摸到红球”") + "，"
         + nw(it("R") + "<sub>2</sub>＝“第二次摸到红球”") + "，"
         + nw(it("R") + "＝“两次都摸到红球”") + "，"
         + nw(it("G") + "＝“两次都摸到绿球”") + "，"
         + nw(it("M") + "＝“两个球颜色相同”") + "，"
         + nw(it("N") + "＝“两个球颜色不同”") + "．")
    sub("（1）用集合的形式分别写出试验的样本空间以及上述各事件；")
    sub("（2）事件 " + it("R") + " 与 " + it("R") + "<sub>1</sub>，" + it("R") + " 与 " + it("G")
        + "，" + it("M") + " 与 " + it("N") + " 之间各有什么关系？")
    sub("（3）事件 " + it("R") + " 与事件 " + it("G") + " 的并事件与事件 " + it("M") + " 有什么关系？"
        "事件 " + it("R") + "<sub>1</sub> 与事件 " + it("R") + "<sub>2</sub> 的交事件与事件 " + it("R")
        + " 有什么关系？")
    sol("（1）所有的试验结果如图 10.1-10 所示．用数组(" + it("x") + "<sub>1</sub>，" + it("x")
        + "<sub>2</sub>)表示可能的结果，" + it("x") + "<sub>1</sub> 是第一次摸到的球的标号，"
        + it("x") + "<sub>2</sub> 是第二次摸到的球的标号，则试验的样本空间")
    out.append('<p class="eq">Ω＝｛（1，2），（1，3），（1，4），（2，1），（2，3），（2，4），</p>')
    out.append('<p class="eq">（3，1），（3，2），（3，4），（4，1），（4，2），（4，3）｝．</p>')
    para("事件 " + nw(it("R") + "<sub>1</sub>＝“第一次摸到红球”") + "，即 " + it("x")
         + "<sub>1</sub>＝1 或 2，于是")
    out.append('<p class="eq">' + it("R") + "<sub>1</sub>＝｛（1，2），（1，3），（1，4），（2，1），"
               "（2，3），（2，4）｝；</p>")
    para("事件 " + nw(it("R") + "<sub>2</sub>＝“第二次摸到红球”") + "，即 " + it("x")
         + "<sub>2</sub>＝1 或 2，于是")
    out.append('<p class="eq">' + it("R") + "<sub>2</sub>＝｛（2，1），（3，1），（4，1），（1，2），"
               "（3，2），（4，2）｝．</p>")
    para("同理，有")
    out.append('<p class="eq">' + it("R") + "＝｛（1，2），（2，1）｝，</p>")
    out.append('<p class="eq">' + it("G") + "＝｛（3，4），（4，3）｝，</p>")
    out.append('<p class="eq">' + it("M") + "＝｛（1，2），（2，1），（3，4），（4，3）｝，</p>")
    out.append('<p class="eq">' + it("N") + "＝｛（1，3），（1，4），（2，3），（2，4），</p>")
    out.append('<p class="eq">（3，1），（3，2），（4，1），（4，2）｝．</p>')
    para("（2）因为 " + it("R") + "⊆" + it("R") + "<sub>1</sub>，所以事件 " + it("R")
         + "<sub>1</sub> 包含事件 " + it("R") + "；<br>"
         "因为 " + it("R") + "∩" + it("G") + "＝∅，所以事件 " + it("R") + " 与事件 " + it("G")
         + " 互斥；<br>"
         "因为 " + it("M") + "∪" + it("N") + "＝Ω，" + it("M") + "∩" + it("N") + "＝∅，所以事件 "
         + it("M") + " 与事件 " + it("N") + " 互为对立事件．")
    para("（3）因为 " + it("R") + "∪" + it("G") + "＝" + it("M") + "，所以事件 " + it("M") + " 是事件 "
         + it("R") + " 与事件 " + it("G") + " 的并事件；<br>"
         "因为 " + it("R") + "<sub>1</sub>∩" + it("R") + "<sub>2</sub>＝" + it("R") + "，所以事件 "
         + it("R") + " 是事件 " + it("R") + "<sub>1</sub> 与事件 " + it("R") + "<sub>2</sub> 的"
         "交事件．")

    drill("练习")
    sub("1.某人打靶时连续射击两次，下列事件中与事件“至少一次中靶”互为对立的是（　　）．")
    out.append('<p class="sub q12"><span class="qcol">（A）至多一次中靶</span>'
               '<span class="qcol">（B）两次都中靶</span></p>'
               '<p class="sub q12"><span class="qcol">（C）只有一次中靶</span>'
               '<span class="qcol">（D）两次都没有中靶</span></p>')
    sub("2.抛掷一颗质地均匀的骰子，有如下随机事件：")
    out.append('<p class="sub">' + it("C") + "<sub>" + it("i") + "</sub>＝“点数为 " + it("i")
               + "”，其中 " + it("i") + "＝1，2，3，4，5，6；</p>")
    out.append('<p class="sub">' + it("D") + "<sub>1</sub>＝“点数不大于 2”，" + it("D")
               + "<sub>2</sub>＝“点数大于 2”，" + it("D") + "<sub>3</sub>＝“点数大于 4”；</p>")
    out.append('<p class="sub">' + it("E") + "＝“点数为奇数”，" + it("F") + "＝“点数为偶数”．</p>")
    out.append('<p class="sub">判断下列结论是否正确．</p>')
    def qrow(*qs):
        out.append('<p class="sub q12">' + "".join(
            '<span class="qcol">%s</span>' % q for q in qs) + "</p>")

    qrow("（1）" + it("C") + "<sub>1</sub> 与 " + it("C") + "<sub>2</sub> 互斥；",
         "（2）" + it("C") + "<sub>2</sub>，" + it("C") + "<sub>3</sub> 为对立事件；")
    qrow("（3）" + it("C") + "<sub>3</sub>⊆" + it("D") + "<sub>2</sub>；",
         "（4）" + it("D") + "<sub>1</sub>⊆" + it("D") + "<sub>2</sub>；")
    qrow("（5）" + it("D") + "<sub>1</sub>∪" + it("D") + "<sub>2</sub>＝Ω，"
         + it("D") + "<sub>1</sub>" + it("D") + "<sub>2</sub>＝∅；",
         "（6）" + it("D") + "<sub>4</sub>＝" + it("C") + "<sub>5</sub>∪" + it("C") + "<sub>6</sub>；")
    qrow("（7）" + it("E") + "＝" + it("C") + "<sub>1</sub>∪" + it("C") + "<sub>3</sub>∪"
         + it("C") + "<sub>5</sub>；",
         "（8）" + it("E") + "，" + it("F") + " 为对立事件；")
    qrow("（9）" + it("D") + "<sub>2</sub>∪" + it("D") + "<sub>3</sub>＝" + it("D") + "<sub>2</sub>；",
         "（10）" + it("D") + "<sub>2</sub>∩" + it("D") + "<sub>3</sub>＝" + it("D")
         + "<sub>3</sub>．")

    html = "\n".join(out)
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(</i>(?:<sub>[^<]*</sub>)?)，(?=<i>)", r"\1,", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=[Ωω∅])" % _CJK, "", html)
    html = re.sub(r"(?<=[Ωω∅]) +(?=%s)" % _CJK, "", html)
    html = html.replace("<sup>", '<sup style="font-size:.72em;vertical-align:.55em;line-height:0">')
    html = html.replace("<sub>", '<sub style="font-size:.72em;vertical-align:-.28em;line-height:0">')
    return [{"kind": "raw", "html": html}]


def _reshape_1011(blocks):
    """10.1.1「有限样本空间与随机事件」（1-based 页 235–238 / 页脚 228–231）。

    - 本页几乎全是定义与四个例子，文本层抽出来是整块长段（标题字还在段首混着乱码），
      按原页顺序整段重写比逐块修补干净：变量走 <i>，术语走 b.kw（与 8.4 以后各页一致）。
    - 10.1 的大标题（50.7pt）不吃进页：页 h1 已经是「10.1.1 有限样本空间与随机事件」，
      大节标题再排一遍就是层内层（与 8.6 拆页的做法一致）；10.1 的引言接在正文最前。
    - 图 10.1-1、10.1-2 是右侧绕排小图，走 .figside；图 10.1-3 与练习第 2 题是居中大图。
      图 10.1-1 的底沿要收到 452——443 会把「第二枚」那组下面两个 0/1 切掉一半。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def kw(x):
        if len(re.sub(r"<[^>]+>", "", x)) <= 5:
            return '<b class="kw" style="white-space:nowrap">%s</b>' % x
        return '<b class="kw">%s</b>' % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def wof(src, cap_px=620):
        return min(cap_px, int(round(Image.open(str(OUT / "img" / src)).width / 3.0 * 1.62)))

    def pic(name, cap_px=620, gap="10px 0&nbsp;4px"):
        out.append('<figure class="fig" style="margin:%s"><img src="img/%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, name, wof(name, cap_px)))

    def side(name, capt, cap_px=300):
        out.append('<div class="figside"><figure class="fig"><img src="img/%s" style="width:%dpx"'
                   ' alt="教材插图"></figure><p class="figcap">%s</p></div>'
                   % (name, wof(name, cap_px), capt))

    def cap(t):
        out.append('<p class="figcap">%s</p>' % t)

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def exam(no, stem):
        out.append('<div class="example"><p><span class="no">例 %s</span>'
                   '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h):
        out.append('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    para("在初中，我们已经初步了解了随机事件的概念，并学习了在试验结果等可能的情形下求简单随机事件的"
         "概率．本节我们将进一步研究随机事件及其概率的计算，探究随机事件概率的性质．")
    para("研究某种随机现象的规律，首先要观察它所有可能的基本结果．例如，将一枚硬币抛掷 2 次，观察正面、"
         "反面出现的情况；从你所在的班级随机选择 10 名学生，观察近视的人数；在一批灯管中任意抽取一只，"
         "测试它的寿命；从一批发芽的水稻种子中随机选取一些，观察分蘖数；记录某地区 7 月份的降雨量；等等．")
    para("我们把对随机现象的实现和对它的观察称为" + kw("随机试验") + "（random trial），简称试验，"
         "常用字母 " + it("E") + " 表示．我们感兴趣的是具有以下特点的随机试验：")
    sub("（1）试验可以在相同条件下重复进行；")
    sub("（2）试验的所有可能结果是明确可知的，并且不止一个；")
    sub("（3）每次试验总是恰好出现这些可能结果中的一个，但事先不能确定出现哪一个结果．")
    box("think", "思考", "体育彩票摇号时，将 10 个质地和大小完全相同、分别标号 0，1，2，…，9 的球放入"
        "摇奖器中，经过充分搅拌后摇出一个球，观察这个球的号码．这个随机试验共有多少种可能结果？"
        "如何表示这些结果？")
    para("观察球的号码，共有 10 种可能结果．用数字 " + it("m") + " 表示“摇出的球的号码为 " + it("m")
         + "”这一结果，那么所有可能结果可用集合表示为｛0，1，2，3，4，5，6，7，8，9｝．")
    out.append('<aside class="note">奥地利数学家米泽斯（Richard von Mises，1883—1953）在 1928 年'
               '引进了样本空间的概念．</aside>')
    para("我们把随机试验 " + it("E") + " 的每个可能的基本结果称为" + kw("样本点") + "，全体样本点的"
         "集合称为试验 " + it("E") + " 的" + kw("样本空间") + "（sample space）．一般地，我们用 Ω 表示"
         "样本空间，用 ω 表示样本点．在本书中，我们只讨论 Ω 为有限集的情况．如果一个随机试验有 "
         + it("n") + " 个可能结果 ω<sub>1</sub>，ω<sub>2</sub>，…，ω<sub>" + it("n") + "</sub>，则称"
         "样本空间 Ω＝｛ω<sub>1</sub>，ω<sub>2</sub>，…，ω<sub>" + it("n") + "</sub>｝为"
         + kw("有限样本空间") + "．有了样本点和样本空间的概念，我们就可以用数学方法描述和研究随机"
         "现象了．")

    exam("1", "抛掷一枚硬币，观察它落地时哪一面朝上，写出试验的样本空间．")
    sol("因为落地时只有正面朝上和反面朝上两个可能结果，所以试验的样本空间可以表示为"
        "Ω＝｛正面朝上，反面朝上｝．如果用 " + it("h") + " 表示“正面朝上”，" + it("t")
        + " 表示“反面朝上”，则样本空间 Ω＝｛" + it("h") + "，" + it("t") + "｝．")
    exam("2", "抛掷一枚骰子（tóuzi），观察它落地时朝上的面的点数，写出试验的样本空间．")
    sol("用 " + it("i") + " 表示朝上面的“点数为 " + it("i") + "”．因为落地时朝上面的点数有 1，2，"
        "3，4，5，6 共 6 个可能的基本结果，所以试验的样本空间可以表示为"
        "Ω＝｛1，2，3，4，5，6｝．")
    exam("3", "抛掷两枚硬币，观察它们落地时朝上的面的情况，写出试验的样本空间．")
    sol("掷两枚硬币，第一枚硬币可能的基本结果用 " + it("x") + " 表示，第二枚硬币可能的基本结果用 "
        + it("y") + " 表示，那么试验的样本点可用（" + it("x") + "，" + it("y") + "）表示．于是，"
        "试验的样本空间")
    eq("Ω＝｛（正面，正面），（正面，反面），（反面，正面），（反面，反面）｝．")
    para("如果我们用 1 表示硬币“正面朝上”，用 0 表示硬币“反面朝上”，那么样本空间还可以简单表示为"
         "Ω＝｛（1，1），（1，0），（0，1），（0，0）｝．")
    side("s1011-f1.png", "图 10.1-1")
    para("如图 10.1-1 所示，画树状图可以帮助我们理解例 3 的解答过程．")
    box("think", "思考", "在体育彩票摇号试验中，摇出“球的号码为奇数”是随机事件吗？摇出“球的号码为 3 的"
        "倍数”是否也是随机事件？如果用集合的形式来表示它们，那么这些集合与样本空间有什么关系？")
    para("显然，“球的号码为奇数”和“球的号码为 3 的倍数”都是随机事件．我们用 " + it("A") + " 表示"
         "随机事件“球的号码为奇数”，则 " + it("A") + " 发生，当且仅当摇出的号码为 1，3，5，7，9 "
         "之一，即事件 " + it("A") + " 发生等价于摇出的号码属于集合｛1，3，5，7，9｝．因此可以用"
         "样本空间 Ω＝｛0，1，2，3，4，5，6，7，8，9｝的子集｛1，3，5，7，9｝表示随机事件 " + it("A")
         + "．类似地，可以用样本空间的子集｛0，3，6，9｝表示随机事件“球的号码为 3 的倍数”．")
    para("一般地，随机试验中的每个随机事件都可以用这个试验的样本空间的子集来表示．为了叙述方便，我们将"
         "样本空间 Ω 的子集称为" + kw("随机事件") + "（random event），简称事件，并把只包含一个样本点"
         "的事件称为" + kw("基本事件") + "（elementary event）．随机事件一般用大写字母 " + it("A") + "，"
         + it("B") + "，" + it("C") + "，…表示．在每次试验中，当且仅当 " + it("A") + " 中某个样本点"
         "出现时，称为事件 " + it("A") + " 发生．")
    para("Ω 作为自身的子集，包含了所有的样本点，在每次试验中总有一个样本点发生，所以 Ω 总会发生，"
         "我们称 Ω 为" + kw("必然事件") + "．而空集 ∅ 不包含任何样本点，在每次试验中都不会发生，"
         "我们称 ∅ 为" + kw("不可能事件") + "．必然事件与不可能事件不具有随机性．为了方便统一处理，"
         "将必然事件和不可能事件作为随机事件的两个极端情形．这样，每个事件都是样本空间 Ω 的一个子集．")

    side("s1011-f2.png", "图 10.1-2")
    exam("4", "如图 10.1-2，一个电路中有 " + it("A") + "，" + it("B") + "，" + it("C")
         + " 三个电器元件，每个元件可能正常，也可能失效．把这个电路是否为通路看作一个随机现象，观察"
         "这个电路中各元件是否正常．")
    sub("（1）写出试验的样本空间；")
    sub("（2）用集合表示下列事件：")
    out.append('<div class="numgrid"><p>' + it("M") + "＝“恰好两个元件正常”；</p>"
               "<p>" + it("N") + "＝“电路是通路”；</p>"
               "<p>" + it("T") + "＝“电路是断路”．</p></div>")
    sol("（1）分别用 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub> 和 " + it("x")
        + "<sub>3</sub> 表示元件 " + it("A") + "，" + it("B") + " 和 " + it("C")
        + " 的可能状态，则这个电路的工作状态可用（" + it("x") + "<sub>1</sub>，" + it("x")
        + "<sub>2</sub>，" + it("x") + "<sub>3</sub>）表示．进一步地，用 1 表示元件的“正常”状态，"
        "用 0 表示“失效”状态，则样本空间")
    eq("Ω＝｛（0，0，0），（1，0，0），（0，1，0），（0，0，1），")
    eq("&emsp;&emsp;（1，1，0），（1，0，1），（0，1，1），（1，1，1）｝．")
    para("如图 10.1-3，还可以借助树状图帮助我们列出试验的所有可能结果．")
    pic("s1011-f3.png", 400, "8px 0&nbsp;4px")
    cap("图 10.1-3")
    sub("（2）“恰好两个元件正常”等价于（" + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，"
        + it("x") + "<sub>3</sub>）∈Ω，且 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，"
        + it("x") + "<sub>3</sub> 中恰有两个为 1，所以")
    eq(it("M") + "＝｛（1，1，0），（1，0，1），（0，1，1）｝．")
    para("“电路是通路”等价于（" + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，" + it("x")
         + "<sub>3</sub>）∈Ω，" + it("x") + "<sub>1</sub>＝1，且 " + it("x") + "<sub>2</sub>，" + it("x")
         + "<sub>3</sub> 中至少有一个是 1，所以")
    eq(it("N") + "＝｛（1，1，0），（1，0，1），（1，1，1）｝．")
    para("同理，“电路是断路”等价于（" + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，" + it("x")
         + "<sub>3</sub>）∈Ω，" + it("x") + "<sub>1</sub>＝0，或 " + it("x") + "<sub>1</sub>＝1，"
         + it("x") + "<sub>2</sub>＝" + it("x") + "<sub>3</sub>＝0．所以")
    eq(it("T") + "＝｛（0，0，0），（0，1，0），（0，0，1），（0，1，1），（1，0，0）｝．")

    drill("练习")
    sub("1.写出下列各随机试验的样本空间：")
    sub("（1）采用抽签的方式，随机选择一名同学，并记录其性别；")
    sub("（2）采用抽签的方式，随机选择一名同学，观察其 ABO 血型；")
    sub("（3）随机选择一个有两个小孩的家庭，观察两个孩子的性别；")
    sub("（4）射击靶 3 次，观察各次射击中靶或脱靶情况；")
    sub("（5）射击靶 3 次，观察中靶的次数．")
    sub("2.如图，由 " + it("A") + "，" + it("B") + " 两个元件分别组成串联电路（图（1））和并联电路"
        "（图（2）），观察两个元件正常或失效的情况．")
    sub("（1）写出试验的样本空间；")
    sub("（2）对串联电路，写出事件 " + it("M") + "＝“电路是通路”包含的样本点；")
    sub("（3）对并联电路，写出事件 " + it("N") + "＝“电路是断路”包含的样本点．")
    pic("s1011-p2.png", 470, "12px 0&nbsp;4px")
    cap("（第 2 题）")
    sub("3.袋子中有 9 个大小和质地相同的球，标号为 1，2，3，4，5，6，7，8，9，从中随机摸出一个球．")
    sub("（1）写出试验的样本空间；")
    sub("（2）用集合表示事件 " + it("A") + "＝“摸到球的号码小于 5”，事件 " + it("B")
        + "＝“摸到球的号码大于 4”，事件 " + it("C") + "＝“摸到球的号码是偶数”．")

    html = "\n".join(out)
    # 中文与斜体变量之间不留半角空格：教材是「字母E表示」，写成「字母 E 表示」会在两端对齐的
    # 段落里拉出一串空档，行末还会被拆成「表　示」。数字两侧的空格保留（那是教材的字间空）。
    _CJK = r"[\u4e00-\u9fff，．；：、（）｛｝“”]"
    html = re.sub(r"(?<=%s) +(?=<i>)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=</sub>) +(?=%s)" % _CJK, "", html)
    html = re.sub(r"(?<=%s) +(?=<span)" % _CJK, "", html)
    html = re.sub(r"(?<=</i>) +(?=<span)", "", html)
    html = re.sub(r"(?<=</i>) +(?=<b class=\"kw\")", "", html)
    html = re.sub(r"(</i>(?:<sub>[^<]*</sub>)?)，(?=<i>)", r"\1,", html)
    html = re.sub(r"｛[^｛｝]*｝", lambda m: m.group(0).replace("，", ","), html)
    html = re.sub(r"(?<=%s) +(?=<sub>)" % _CJK, "", html)
    # Ω、ω、∅ 是正体，没走 <i>，但它们两侧的半角空格同样会把行拉出空档
    html = re.sub(r"(?<=%s) +(?=[Ωω∅])" % _CJK, "", html)
    html = re.sub(r"(?<=[Ωω∅]) +(?=%s)" % _CJK, "", html)
    html = html.replace("<sup>", '<sup style="font-size:.72em;vertical-align:.55em;line-height:0">')
    html = html.replace("<sub>", '<sub style="font-size:.72em;vertical-align:-.28em;line-height:0">')
    return [{"kind": "raw", "html": html}]


def _reshape_924(blocks):
    """9.2.4「总体离散程度的估计」（1-based 页 218–225 / 页脚 211–218）。

    - 本页公式极多（方差、标准差、例 6 的分层合并方差），教材原页的多层求和号是矢量排的，
      文本层抽出来是散字。这里全部用 HTML 重排：求和号走 sig()（上限/Σ/下限三行竖排），
      x̄、ȳ、z̄ 走 span.ovl，分式走 frac()。不追求字形 100% 还原，保证式子可读、与页面同字体。
    - 图 9.2-13（甲乙射击频数条形图）rect top 要收到 592，否则顶端带进上一行正文的残字。
    - 习题 9.2 收在本页尾（与 9.1.3 收习题 9.1 的做法一致）。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def ovl(x):
        return '<span class="ovl">%s</span>' % x

    def xb():
        return ovl("<i>x</i>")

    def yb():
        return ovl("<i>y</i>")

    def zb():
        return ovl("<i>z</i>")

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def frac(n, dd):
        return ('<span class="frac"><span class="fn">%s</span><span class="fd">%s</span></span>'
                % (n, dd))

    def sig(lo, hi):
        return ('∑<span style="display:inline-flex;flex-direction:column;font-size:.68em;'
                "line-height:1.16;vertical-align:.3em;margin:0 .2em 0 .05em;text-align:left\">"
                "<span>%s</span><span>%s</span></span>" % (hi, lo))

    def wof(src, cap_px=620):
        return min(cap_px, int(round(Image.open(str(OUT / "img" / src)).width / 3.0 * 1.62)))

    def pic(name, cap_px=620, gap="10px 0&nbsp;4px"):
        out.append('<figure class="fig" style="margin:%s"><img src="img/%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, name, wof(name, cap_px)))

    def cap(txt):
        out.append('<p class="figcap">%s</p>' % txt)

    def note(txt, label="思考"):
        out.append('<aside class="note"><b>%s</b>%s</aside>' % (label, txt))

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def h3(name):
        out.append('<p style="font-weight:700;margin:26px 0&nbsp;10px">%s</p>' % name)

    para("平均数、中位数和众数为我们提供了一组数据的集中趋势的信息，这是概括一组数据的特征的有效"
         "方法．但仅知道集中趋势的信息，很多时候还不能使我们做出有效决策，下面的问题就是一个例子．")
    para("<b>问题3</b>　有两位射击运动员在一次射击测试中各射靶 10 次，每次命中的环数如下：")
    out.append('<div class="numgrid"><p>甲　7　8　7　9　5　4　9　10　7　4</p>'
               "<p>乙　9　5　7　8　7　6　8　6　7　7</p></div>")
    para("如果你是教练，你如何对两位运动员的射击情况作出评价？如果这是一次选拔性考核，你应当如何"
         "作出选择？")
    para("通过简单的排序和计算，可以发现甲、乙两名运动员射击成绩的平均数、中位数、众数都是 7．从"
         "这个角度看，两名运动员之间没有差别．但从图 9.2-13 中看，甲的成绩比较分散，乙的成绩相对"
         "集中，即甲的成绩波动幅度比较大，而乙的成绩比较稳定．可见，他们的射击成绩是存在差异的．"
         "那么，如何度量成绩的这种差异呢？")
    pic("s924-f13.png", 599, "10px 0&nbsp;4px")
    cap("图 9.2-13")
    para("一种简单的度量数据离散程度的方法就是用极差．根据甲、乙运动员的 10 次射击成绩，可以得到"
         "甲命中环数的极差＝10－4＝6，乙命中环数的极差＝9－5＝4．可以发现甲的成绩波动范围比乙的"
         "大．极差在一定程度上刻画了数据的离散程度．但因为极差只使用了数据中最大、最小两个值的"
         "信息，对其他数据的取值情况没有涉及，所以极差所含的信息量很少．")
    para("我们知道，如果射击的成绩很稳定，那么大多数的射击成绩离平均成绩不会太远；相反，如果射击"
         "的成绩波动幅度很大，那么大多数的射击成绩离平均成绩会比较远．因此，我们可以通过这两组射击"
         "成绩与它们的平均成绩的“平均距离”来度量成绩的波动幅度．")
    note("你还能想出其他刻画数据离散程度的办法吗？")
    box("observe", "思考", "如何定义“平均距离”？")
    para("假设一组数据是 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，"
         + it("x") + "<sub>" + it("n") + "</sub>，用 " + xb() + " 表示这组数据的平均数．我们用每个"
         "数据与平均数的差的绝对值作为“距离”，即 |" + it("x") + "<sub>" + it("i") + "</sub>－"
         + xb() + "|（" + it("i") + "＝1，2，…，" + it("n") + "）作为 " + it("x") + "<sub>"
         + it("i") + "</sub> 到 " + xb() + " 的“距离”．可以得到这组数据 " + it("x")
         + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x") + "<sub>" + it("n")
         + "</sub> 到 " + xb() + " 的“平均距离”为")
    eq(frac("1", it("n")) + sig("i＝1", it("n")) + "|" + it("x") + "<sub>" + it("i") + "</sub>－"
       + xb() + "|．")
    note("想一想，为什么用“平均距离”刻画离散程度，用“总距离”行吗？")
    note("可以使用计算器求一组数据的方差．需要注意的是，计算器可能按 "
         + frac("1", it("n") + "－1") + " " + sig("i＝1", it("n"))
         + "（" + it("x") + "<sub>" + it("i") + "</sub>－" + xb() + "）<sup>2</sup> 计算方差，"
         "此时需要乘 " + frac(it("n"), it("n") + "－1") + " 进行调整．")
    para("为了避免式中含有绝对值，通常改用平方来代替，即")
    eq(frac("1", it("n")) + sig("i＝1", it("n")) + "（" + it("x") + "<sub>" + it("i")
       + "</sub>－" + xb() + "）<sup>2</sup>．（1）")
    para("我们称（1）式为这组数据的方差（variance）．有时为了计算方差的方便，我们还把方差写成"
         "以下形式")
    eq(frac("1", it("n")) + sig("i＝1", it("n")) + it("x") + "<sub>" + it("i")
       + "</sub><sup>2</sup>－" + xb() + "<sup>2</sup>．")
    para("由于方差的单位是原始数据的单位的平方，与原始数据不一致．为了使二者单位一致，我们对方差"
         "开平方，取它的算术平方根，即")
    eq('<span style="font-size:1.15em">√</span>' + '<span style="border-top:1px solid currentColor;'
       'padding:0 .1em">' + frac("1", it("n")) + sig("i＝1", it("n")) + "（" + it("x")
       + "<sub>" + it("i") + "</sub>－" + xb() + "）<sup>2</sup>" + "</span>．（2）")
    note("标准差的取值范围是什么？标准差为 0 的一组数据有什么特点？")
    para("我们称（2）式为这组数据的标准差（standard deviation）．")
    para("如果总体中所有个体的变量值分别为 " + it("Y") + "<sub>1</sub>，" + it("Y")
         + "<sub>2</sub>，…，" + it("Y") + "<sub>" + it("N") + "</sub>，总体平均数为 " + ovl(
             "<i>Y</i>") + "，则称")
    eq(it("S") + "<sup>2</sup>＝" + frac("1", it("N")) + sig("i＝1", it("N")) + "（" + it("Y")
       + "<sub>" + it("i") + "</sub>－" + ovl("<i>Y</i>") + "）<sup>2</sup>")
    para("为总体方差，" + it("S") + "＝√(" + it("S") + "<sup>2</sup>) 为总体标准差．与总体均值"
         "类似，总体方差也可以写成加权的形式．如果总体的 " + it("N") + " 个变量值中，不同的值共有 "
         + it("k") + "（" + it("k") + "≤" + it("N") + "）个，不妨记为 " + it("Y")
         + "<sub>1</sub>，" + it("Y") + "<sub>2</sub>，…，" + it("Y") + "<sub>" + it("k")
         + "</sub>，其中 " + it("Y") + "<sub>" + it("i") + "</sub> 出现的频数为 " + it("f")
         + "<sub>" + it("i") + "</sub>（" + it("i") + "＝1，2，…，" + it("k") + "），则总体"
         "方差为")
    eq(it("S") + "<sup>2</sup>＝" + frac("1", it("N")) + sig("i＝1", it("k")) + it("f")
       + "<sub>" + it("i") + "</sub>（" + it("Y") + "<sub>" + it("i") + "</sub>－"
       + ovl("<i>Y</i>") + "）<sup>2</sup>．")
    para("如果一个样本中个体的变量值分别为 " + it("y") + "<sub>1</sub>，" + it("y")
         + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n") + "</sub>，样本平均数为 " + yb()
         + "，则称")
    eq(it("s") + "<sup>2</sup>＝" + frac("1", it("n")) + sig("i＝1", it("n")) + "（" + it("y")
       + "<sub>" + it("i") + "</sub>－" + yb() + "）<sup>2</sup>")
    para("为样本方差，" + it("s") + "＝√(" + it("s") + "<sup>2</sup>) 为样本标准差．")
    para("标准差刻画了数据的离散程度或波动幅度，标准差越大，数据的离散程度越大；标准差越小，数据"
         "的离散程度越小．显然，在刻画数据的分散程度上，方差和标准差是一样的．但在解决实际问题中，"
         "一般多采用标准差．")
    para("在实际问题中，总体平均数和总体标准差都是未知的．就像用样本平均数估计总体平均数一样，"
         "通常我们也用样本标准差去估计总体标准差．在随机抽样中，样本标准差依赖于样本的选取，具有"
         "随机性．")
    para("在问题 3 中，我们可以根据标准差来判断两名运动员的成绩的离散程度，计算可得 " + it("s")
         + "<sub>甲</sub>＝2，" + it("s") + "<sub>乙</sub>≈1.095．由 " + it("s")
         + "<sub>甲</sub>＞" + it("s") + "<sub>乙</sub> 可知，甲的成绩离散程度大，乙的成绩离散"
         "程度小．由此可以估计，乙比甲的射击成绩稳定．")
    para("如果要从这两名选手中选择一名参加比赛，要看一下他们的平均成绩在所有参赛选手中的位置．"
         "如果两人都排在前面，就选成绩稳定的乙选手，否则可以选甲．")

    out.append('<p style="margin:20px 0&nbsp;8px"><b>例 6</b>　在对树人中学高一年级学生身高的调查中，'
               "采用样本量比例分配的分层随机抽样，如果不知道样本数据，只知道抽取了男生 23 人，其"
               "平均数和方差分别为 170.6 和 12.59，抽取了女生 27 人，其平均数和方差分别为 160.6 "
               "和 38.62．你能由这些数据计算出总样本的方差，并对高一年级全体学生的身高方差作出"
               "估计吗？</p>")
    para("<b>解：</b>把男生样本记为 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，"
         + it("x") + "<sub>23</sub>，其平均数记为 " + xb() + "，方差记为 " + it("s")
         + "<sub>" + it("x") + "</sub><sup>2</sup>；把女生样本记为 " + it("y") + "<sub>1</sub>，"
         + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>27</sub>，其平均数记为 " + yb()
         + "，方差记为 " + it("s") + "<sub>" + it("y") + "</sub><sup>2</sup>；把总样本数据的"
         "平均数记为 " + zb() + "，方差记为 " + it("s") + "<sup>2</sup>．")
    para("根据方差的定义，总样本方差为")
    eq(it("s") + "<sup>2</sup>＝" + frac("1", "50") + "［" + sig("i＝1", "23") + "（" + it("x")
       + "<sub>" + it("i") + "</sub>－" + zb() + "）<sup>2</sup>＋" + sig("j＝1", "27") + "（"
       + it("y") + "<sub>" + it("j") + "</sub>－" + zb() + "）<sup>2</sup>］")
    eq("＝" + frac("1", "50") + "［" + sig("i＝1", "23") + "（" + it("x") + "<sub>" + it("i")
       + "</sub>－" + xb() + "＋" + xb() + "－" + zb() + "）<sup>2</sup>＋" + sig("j＝1", "27")
       + "（" + it("y") + "<sub>" + it("j") + "</sub>－" + yb() + "＋" + yb() + "－" + zb()
       + "）<sup>2</sup>］．")
    para("由 " + sig("i＝1", "23") + "（" + it("x") + "<sub>" + it("i") + "</sub>－" + xb()
         + "）＝" + sig("i＝1", "23") + it("x") + "<sub>" + it("i") + "</sub>－23" + xb()
         + "＝0，可得")
    eq(sig("i＝1", "23") + "2（" + it("x") + "<sub>" + it("i") + "</sub>－" + xb() + "）（" + xb()
       + "－" + zb() + "）＝2（" + xb() + "－" + zb() + "）" + sig("i＝1", "23") + "（" + it("x")
       + "<sub>" + it("i") + "</sub>－" + xb() + "）＝0．")
    para("同理可得")
    eq(sig("j＝1", "27") + "2（" + it("y") + "<sub>" + it("j") + "</sub>－" + yb() + "）（" + yb()
       + "－" + zb() + "）＝0．")
    para("因此，")
    eq(it("s") + "<sup>2</sup>＝" + frac("1", "50") + "［" + sig("i＝1", "23") + "（" + it("x")
       + "<sub>" + it("i") + "</sub>－" + xb() + "）<sup>2</sup>＋" + sig("i＝1", "23") + "（"
       + xb() + "－" + zb() + "）<sup>2</sup>＋" + sig("j＝1", "27") + "（" + it("y")
       + "<sub>" + it("j") + "</sub>－" + yb() + "）<sup>2</sup>＋" + sig("j＝1", "27") + "（"
       + yb() + "－" + zb() + "）<sup>2</sup>］")
    eq("＝" + frac("1", "50") + "｛23［" + it("s") + "<sub>" + it("x") + "</sub><sup>2</sup>＋（"
       + xb() + "－" + zb() + "）<sup>2</sup>］＋27［" + it("s") + "<sub>" + it("y")
       + "</sub><sup>2</sup>＋（" + yb() + "－" + zb() + "）<sup>2</sup>］｝．　　　①")
    para("由 " + xb() + "＝170.6，" + yb() + "＝160.6，根据按比例分配分层随机抽样总样本平均数与"
         "各层样本平均数的关系，可得总样本平均数为")
    eq(zb() + "＝" + frac("23", "23＋27") + xb() + "＋" + frac("27", "23＋27") + yb())
    eq("＝" + frac("23×170.6＋27×160.6", "50"))
    eq("＝165.2．")
    para("把已知的男生、女生样本平均数和方差的取值代入①，可得")
    eq(it("s") + "<sup>2</sup>＝" + frac("1", "50") + "｛23×［12.59＋（170.6－165.2）<sup>2</sup>］"
       "＋27×［38.62＋（160.6－165.2）<sup>2</sup>］｝")
    eq("＝51.486&nbsp;2．")
    para("我们可以计算出总样本的方差为 51.486&nbsp;2，并据此估计高一年级学生身高的总体方差为 51.486&nbsp;2．")
    para("样本标准差刻画了数据离平均数波动的幅度大小，平均数和标准差一起能反映数据取值的信息．"
         "例如，根据 9.2.1 节中 100 户居民用户的月均用水量数据，可以计算出样本平均数 " + xb()
         + "＝8.79，样本标准差 " + it("s") + "≈6.20．")
    eq(xb() + "－" + it("s") + "＝2.59，" + xb() + "＋" + it("s") + "＝14.99，")
    eq(xb() + "－2" + it("s") + "＝－3.61，" + xb() + "＋2" + it("s") + "＝21.19．")
    para("如图 9.2-14 所示，可以发现，这 100 个数据中大部分落在区间［" + xb() + "－" + it("s")
         + "，" + xb() + "＋" + it("s") + "］＝［2.59，14.99］内，在区间［" + xb() + "－2"
         + it("s") + "，" + xb() + "＋2" + it("s") + "］＝［－3.61，21.19］外的只有 7 个．也就是"
         "说，绝大部分数据落在［" + xb() + "－2" + it("s") + "，" + xb() + "＋2" + it("s")
         + "］内．")
    pic("s924-f14.png", 586, "12px 0&nbsp;4px")
    cap("图 9.2-14")

    drill("练习")
    sub("1.不经过计算，你能给下列各组数的方差排序吗？")
    out.append('<p class="sub">（1）5，5，5，5，5，5，5，5，5；（2）4，4，4，5，5，5，6，6，6；</p>')
    out.append('<p class="sub">（3）3，3，4，4，5，6，6，7，7；（4）2，2，2，2，5，8，8，8，8．</p>')
    sub("2.数据 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x")
        + "<sub>" + it("n") + "</sub> 的方差为 " + it("s") + "<sub>" + it("x")
        + "</sub><sup>2</sup>，数据 " + it("y") + "<sub>1</sub>，" + it("y") + "<sub>2</sub>，…，"
        + it("y") + "<sub>" + it("n") + "</sub> 的方差为 " + it("s") + "<sub>" + it("y")
        + "</sub><sup>2</sup>，" + it("a") + "，" + it("b") + " 为常数．证明：")
    sub("（1）如果 " + it("y") + "<sub>1</sub>＝" + it("x") + "<sub>1</sub>＋" + it("b") + "，"
        + it("y") + "<sub>2</sub>＝" + it("x") + "<sub>2</sub>＋" + it("b") + "，…，" + it("y")
        + "<sub>" + it("n") + "</sub>＝" + it("x") + "<sub>" + it("n") + "</sub>＋" + it("b")
        + "，那么 " + it("s") + "<sub>" + it("y") + "</sub><sup>2</sup>＝" + it("s")
        + "<sub>" + it("x") + "</sub><sup>2</sup>；")
    sub("（2）如果 " + it("y") + "<sub>1</sub>＝" + it("a") + it("x") + "<sub>1</sub>，" + it("y")
        + "<sub>2</sub>＝" + it("a") + it("x") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n")
        + "</sub>＝" + it("a") + it("x") + "<sub>" + it("n") + "</sub>，那么 " + it("s")
        + "<sub>" + it("y") + "</sub><sup>2</sup>＝" + it("a") + "<sup>2</sup>" + it("s")
        + "<sub>" + it("x") + "</sub><sup>2</sup>．")
    sub("3.农场种植的甲、乙两种水稻，在面积相等的两块稻田中连续 6 年的产量如下：单位：kg")
    tb = ['<table class="ntab mtx">',
          "<thead><tr><th>品种</th><th>第 1 年</th><th>第 2 年</th><th>第 3 年</th><th>第 4 年</th>"
          "<th>第 5 年</th><th>第 6 年</th></tr></thead><tbody>",
          "<tr><th>甲</th><td>900</td><td>920</td><td>900</td><td>850</td><td>910</td><td>920</td></tr>",
          "<tr><th>乙</th><td>890</td><td>960</td><td>950</td><td>850</td><td>860</td><td>890</td></tr>",
          "</tbody></table>"]
    out.append("".join(tb))
    sub("哪种水稻的产量比较稳定？")
    sub("4.一个小商店从一家公司购进 21 袋白糖，每袋白糖的标准质量是 500 g，为了了解这些白糖的"
        "质量情况，称出各袋白糖的质量（单位：g）如下：")
    out.append('<div class="numgrid"><p>486　495　496　498　499　493　493</p>'
               "<p>498　484　497　504　489　495　503</p>"
               "<p>499　503　509　498　487　500　508</p></div>")
    sub("（1）21 袋白糖的平均质量 " + xb() + " 是多少？标准差 " + it("s") + " 是多少？")
    sub("（2）质量位于 " + xb() + "－" + it("s") + " 与 " + xb() + "＋" + it("s") + " 之间有"
        "多少袋白糖？所占的百分比是多少？")
    sub("5.某学校有高中学生 500 人，其中男生 320 人，女生 180 人．有人为了获得该校全体高中学生的"
        "身高信息，采用分层抽样的方法抽取样本，并观测样本的指标值（单位：cm），计算得男生样本的"
        "均值为 173.5，方差为 17，女生样本的均值为 163.83，方差为 30.03．")
    sub("（1）根据以上信息，能够计算出总样本的均值和方差吗？为什么？")
    sub("（2）如果已知男、女样本量按比例分配，你能计算出总样本的均值和方差各为多少吗？")
    sub("（3）如果已知男、女的样本量都是 25，你能计算出总样本的均值和方差各为多少吗？它们分别"
        "作为总体均值和方差的估计合适吗？为什么？")

    # ── 习题 9.2 ──────────────────────────────────────────────────────────
    drill("习题 9.2")
    h3("复习巩固")
    sub("1.棉花的纤维长度是棉花质量的重要指标．在一批棉花中随机抽测了 60 根棉花的纤维长度"
        "（单位：mm），按从小到大排序结果如下：")
    out.append('<div class="numgrid">'
               "<p>25　28　33　50　52　58　59　60　61　62　82　86　113　115　140</p>"
               "<p>143　146　170　175　195　202　206　233　236　238　255　260　263　264　265</p>"
               "<p>293　293　294　296　301　302　303　305　305　306　321　323　325　326　328</p>"
               "<p>340　343　346　348　350　352　355　357　357　358　360　370　380　383　385</p>"
               "</div>")
    sub("（1）请你选择合适的组距，作出这个样本的频率分布直方图，分析这批棉花纤维长度分布的特征；")
    sub("（2）请你估计这批棉花的第 5，95 百分位数．")
    sub("2.甲、乙两台机床同时生产一种零件，在 10 天中，两台机床每天生产的次品数分别为：")
    out.append('<div class="numgrid"><p>甲　0　1　0　2　2　0　3　1　2　4</p>'
               "<p>乙　2　3　1　1　0　2　1　1　0　1</p></div>")
    sub("分别计算这两组数据的平均数和标准差，从计算结果看，哪台机床的性能更好？")
    sub("3.在去年的足球联赛上，一队每场比赛平均失球数是 1.5，全年比赛失球个数的标准差为 1.1；"
        "二队每场比赛平均失球数是 2.1，全年失球个数的标准差是 0.4．你认为下列说法中哪一种是正确"
        "的，为什么？")
    sub("（1）平均说来一队比二队防守技术好；（2）二队比一队技术水平更稳定；")
    sub("（3）一队在防守中有时表现较差，有时表现又非常好；（4）二队很少不失球．")
    sub("4.数据 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x")
        + "<sub>" + it("n") + "</sub> 的方差和标准差分别为 " + it("s") + "<sub>" + it("x")
        + "</sub><sup>2</sup>，" + it("s") + "<sub>" + it("x") + "</sub>，数据 " + it("y")
        + "<sub>1</sub>，" + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n")
        + "</sub> 的方差和标准差分别为 " + it("s") + "<sub>" + it("y") + "</sub><sup>2</sup>，"
        + it("s") + "<sub>" + it("y") + "</sub>．若 " + it("y") + "<sub>1</sub>＝" + it("a")
        + it("x") + "<sub>1</sub>＋" + it("b") + "，" + it("y") + "<sub>2</sub>＝" + it("a")
        + it("x") + "<sub>2</sub>＋" + it("b") + "，…，" + it("y") + "<sub>" + it("n")
        + "</sub>＝" + it("a") + it("x") + "<sub>" + it("n") + "</sub>＋" + it("b") + " 成立，"
        + it("a") + "，" + it("b") + " 为常数，证明：" + it("s") + "<sub>" + it("y")
        + "</sub><sup>2</sup>＝" + it("a") + "<sup>2</sup>" + it("s") + "<sub>" + it("x")
        + "</sub><sup>2</sup>，" + it("s") + "<sub>" + it("y") + "</sub>＝|" + it("a") + "|"
        + it("s") + "<sub>" + it("x") + "</sub>．")
    sub("5.数据 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x")
        + "<sub>" + it("n") + "</sub> 的方差 " + it("s") + "<sup>2</sup>＝0，证明：所有的 "
        + it("x") + "<sub>" + it("i") + "</sub>（" + it("i") + "＝1，2，…，" + it("n")
        + "）都相同．")

    h3("综合运用")
    sub("6.以往的招生统计数据显示，某所大学录取的新生高考总分的中位数基本上稳定在 550 分．你的"
        "一位高中校友在今年的高考中得了 520 分，你是立即劝阻他报考这所大学，还是先进一步查阅一下"
        "这所大学以往招生的其他统计信息？解释一下你的选择．")
    sub("7.甲、乙两个班级，一次数学考试的分数排序如下：")
    out.append('<div class="numgrid"><p>甲班　51　54　59　60　64　68　68　68　70　71</p>'
               "<p>　　　72　72　74　76　77　78　79　79　80　80</p>"
               "<p>　　　82　85　85　86　86　87　87　87　88　89</p>"
               "<p>　　　90　90　91　96　97　98　98　98　100　100</p></div>")
    out.append('<div class="numgrid"><p>乙班　61　63　63　66　70　71　71　73　75　75</p>'
               "<p>　　　76　79　79　80　80　80　81　81　82　82</p>"
               "<p>　　　83　83　83　84　84　84　85　85　85　85</p>"
               "<p>　　　85　85　86　87　87　88　90　91　94　98</p></div>")
    sub("请你就这次考试成绩，对两个班级的数学学习情况进行评价．")
    sub("8.有一种鱼的身体吸收汞，一定量身体中汞的含量超过其体重的 1.00×10<sup>－6</sup> 的鱼"
        "被人食用后，就会对人体产生危害．在 30 条鱼的样本中发现的汞含量（乘百万分之一）如下：")
    out.append('<div class="numgrid"><p>0.07　0.24　0.95　0.98　1.02　0.98　1.37　1.40　0.39　1.02</p>'
               "<p>1.44　1.58　0.54　1.08　0.61　0.72　1.20　1.14　1.62　1.68</p>"
               "<p>1.85　1.20　0.81　0.82　0.84　1.29　1.26　2.10　0.91　1.31</p></div>")
    sub("（1）请用合适的统计图描述上述数据，并分析这 30 条鱼的汞含量的分布特点；")
    sub("（2）求出上述样本数据的平均数和标准差；")
    sub("（3）从实际情况看，许多鱼的汞含量超标的原因是这些鱼在出售之前没有被检测过．你认为每批"
        "这种鱼的平均汞含量都比 1.00×10<sup>－6</sup> 大吗？")
    sub("（4）在上述样本中，有多少条鱼的汞含量在以平均数为中心、2 倍标准差的范围内？")
    sub("9.在一次人才招聘会上，有一家公司的招聘员告诉你，“我们公司的收入水平很高”“去年，在 50 "
        "名员工中，最高年收入达到了 200 万，员工年收入的平均数是 10 万”，而你的预期是获得 9 万元"
        "年薪．")
    sub("（1）你是否能够判断年薪为 9 万元的员工在这家公司算高收入者？")
    sub("（2）如果招聘员继续告诉你，“员工年收入的变化范围是从 3 万到 200 万”，这个信息是否足以"
        "使你作出自己是否受聘的决定？为什么？")
    sub("（3）如果招聘员继续给你提供了如下信息，员工收入的第一四分位数为 4.5 万，第三四分位数为 "
        "9.5 万，你又该如何使用这条信息来作出是否受聘的决定？")
    sub("（4）根据（3）中招聘员提供的信息，你能估计出这家公司员工收入的中位数是多少吗？为什么"
        "平均数比估计出的中位数高很多？")
    sub("10.有 20 种不同的零食，每 100 g 可食部分包含的能量（单位：kJ）如下：")
    out.append('<div class="numgrid"><p>110　120　123　165　432　190　174　235　428　318</p>'
               "<p>249　280　162　146　210　120　123　120　150　140</p></div>")
    sub("（1）以上述 20 个数据组成总体，求总体平均数与总体标准差．")
    sub("（2）设计恰当的随机抽样方法，从总体中抽取一个容量为 7 的样本，求样本的平均数与标准差．")

    # 本页上下标极多（s²、xᵢ、y₁₀₀），CSS 里没有全局 sup/sub 规则，
    # 浏览器默认只小一点、抬一点，平方号和下标几乎看不出来。这里统一给本页补内联样式。
    html = "\n".join(out)
    html = html.replace("<sup>", '<sup style="font-size:.72em;vertical-align:.55em;'
                                 'line-height:0">')
    html = html.replace("<sub>", '<sub style="font-size:.72em;vertical-align:-.28em;'
                                 'line-height:0">')
    return [{"kind": "raw", "html": html}]


def _reshape_923(blocks):
    """9.2.3「总体集中趋势的估计」（1-based 页 212–216 / 页脚 205–209）。

    - 平均数符号用 span.ovl（CSS 里给的 text-indent:0 + 上边框），不要用 combining macron。
    - 图 9.2-8 的三幅形态图原本整块躺在「探究」绿框里，裁图后泛洪刷白，框改由页面 box 承担；
      图内自带 (1)(2)(3)，页面只补 figcap。
    - 图 9.2-10/11/12 是同一组数据的三张频率分布直方图（各自的虚线标注不同），
      rect 的 left 要外扩到 106 才带得全竖排轴标题「频率/组距」。
    - 长公式（0.077×3×(1.2+2.4)/2 + … = 8.96）里每个底边中点都是竖式分式，
      整式单独成 p.eq 居中行，允许浏览器折行，不塞进段落。
    - 本页引用图 9.2-1（在 9.2.1a 页），给成链接。
    """
    from PIL import Image

    out = []
    LINK = '<a href="math-a-g1b-9-2-1a.html">%s</a>'

    def it(x):
        return "<i>%s</i>" % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def frac(n, dd):
        return ('<span class="frac"><span class="fn">%s</span><span class="fd">%s</span></span>'
                % (n, dd))

    def ybar():
        return '<span class="ovl"><i>y</i></span>'

    def wof(src, cap_px=620):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(name, cap_px=620, gap="10px 0&nbsp;4px", pad=2):
        src = _crop_from(name)
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, src, wof(src, cap_px)))

    def _crop_from(name):
        return "img/" + name

    def cap(txt):
        out.append('<p class="figcap">%s</p>' % txt)

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    para("为了了解总体的情况，前面我们研究了如何通过样本的分布规律估计总体的分布规律．但有时候，"
         "我们可能不太关心总体的分布规律，而更关注总体取值在某一方面的特征．例如，对于某县今年小麦"
         "的收成情况，我们可能会更关注该县今年小麦的总产量或平均每公顷的产量，而不是产量的分布；"
         "对于一个国家国民的身高情况，我们可能会更关注身高的平均数或中位数，而不是身高的分布；"
         "等等．")
    para("在初中的学习中我们已经了解到，平均数、中位数和众数等都是刻画“中心位置”的量，它们从不同"
         "角度刻画了一组数据的集中趋势．下面我们通过具体实例进一步了解这些量的意义，探究它们之间的"
         "联系与区别，并根据样本的集中趋势估计总体的集中趋势．")

    out.append('<p style="margin:18px 0&nbsp;8px"><b>例 4</b>　利用 9.2.1 节中 100 户居民用户的月均用水量'
               "的调查数据，计算样本数据的平均数和中位数，并据此估计全市居民用户月均用水量的平均数"
               "和中位数．</p>")
    para("<b>解：</b>根据 9.2.1 节中 100 户居民用户月均用水量的数据，由样本平均数的定义，可得")
    eq(ybar() + "＝" + frac("y<sub>1</sub>+y<sub>2</sub>+…+y<sub>100</sub>", "100") + "＝8.79，")
    para("即 100 户居民的月均用水量的平均数为 8.79 t．")
    para("将样本数据按从小到大排序，得第 50 个数和第 51 个数均为 6.8，由中位数的定义，可得 100 户"
         "居民的月均用水量的中位数是 6.8 t．")
    para("因为数据是抽自全市居民户的简单随机样本，所以我们可以据此估计全市居民用户的月均用水量约为 "
         "8.79 t，其中位数约为 6.8 t．")

    box("explore", "探究", "小明用统计软件计算了 100 户居民用水量的平均数和中位数．但在录入数据时，"
        "不小心把一个数据 7.7 录成了 77．请计算录入数据的平均数和中位数，并与真实的样本平均数和中位"
        "数作比较．哪个量的值变化更大？你能解释其中的原因吗？")
    para("通过简单计算可以发现，平均数由原来的 8.79 t 变为 9.483 t，中位数没有变化，还是 6.8 t．"
         "这是因为样本平均数与每一个样本数据有关，样本中的任何一个数据的改变都会引起平均数的改变；"
         "但中位数只利用了样本数据中间位置的一个或两个值，并未利用其他数据，所以不是任何一个样本"
         "数据的改变都会引起中位数的改变．因此，与中位数比较，平均数反映出样本数据中的更多信息，"
         "对样本中的极端值更加敏感．")

    box("explore", "探究", "平均数和中位数都描述了数据的集中趋势，它们的大小关系和数据分布的形态"
        "有关．在图 9.2-8 的三种分布形态中，平均数和中位数的大小存在什么关系？")
    pic("s923-f8.png", 640, "10px 0&nbsp;4px", 2)
    cap("图 9.2-8")
    para("一般来说，对一个单峰的频率分布直方图来说，如果直方图的形状是对称的（图 9.2-8（1）），"
         "那么平均数和中位数应该大体上差不多；如果直方图在右边“拖尾”（图 9.2-8（2）），那么平均数"
         "大于中位数；如果直方图在左边“拖尾”（图 9.2-8（3）），那么平均数小于中位数．也就是说，"
         "和中位数相比，平均数总是在“长尾巴”那边．")

    out.append('<p style="margin:20px 0&nbsp;8px"><b>例 5</b>　某学校要定制高一年级的校服，学生根据厂家'
               "提供的参考身高选择校服规格．据统计，高一年级女生需要不同规格校服的频数如表 9.2-5 "
               "所示．</p>")
    tb = ['<table class="ntab mtx"><caption>表 9.2-5</caption>',
          "<thead><tr><th>校服规格</th><th>155</th><th>160</th><th>165</th><th>170</th><th>175</th>"
          "<th>合计</th></tr></thead><tbody>",
          "<tr><th>频数</th><td>39</td><td>64</td><td>167</td><td>90</td><td>26</td><td>386</td></tr>"
          "</tbody></table>"]
    out.append("".join(tb))
    para("如果用一个量来代表该校高一年级女生所需校服的规格，那么在中位数、平均数和众数中，哪个量"
         "比较合适？试讨论用表 9.2-5 中的数据估计全国高一年级女生校服规格的合理性．")
    para("<b>分析：</b>虽然校服规格是用数字表示的，但它们事实上是几种不同的类别．对于这样的分类"
         "数据，用众数作为这组数据的代表比较合适．")
    para("<b>解：</b>为了更直观地观察数据的特征，我们用条形图来表示表中的数据（图 9.2-9）．可以"
         "发现，选择校服规格为“165”的女生的频数最高，所以用众数 165 作为该校高一年级女生校服的规格"
         "比较合适．")
    pic("s923-f9.png", 471, "10px 0&nbsp;4px", 2)
    cap("图 9.2-9")
    para("由于全国各地的高一年级女生的身高存在一定的差异，所以用一个学校的数据估计全国高一年级"
         "女生的校服规格不合理．")
    para("众数只利用了出现次数最多的那个值的信息．众数只能告诉我们它比其他值出现的次数多，但并未"
         "告诉我们它比别的数值多的程度．因此，众数只能传递数据中的信息的很少一部分，对极端值也不"
         "敏感．")
    para("一般地，对数值型数据（如用水量、身高、收入、产量等）集中趋势的描述，可以用平均数、中位"
         "数；而对分类型数据（如校服规格、性别、产品质量等级等）集中趋势的描述，可以用众数．")

    box("explore", "探究", "样本的平均数、中位数和众数可以分别作为总体的平均数、中位数和众数的估计，"
        "但在某些情况下我们无法获知原始的样本数据．例如，我们在报纸、网络上获得的往往是已经整理好的"
        "统计表或统计图．这时该如何估计样本的平均数、中位数和众数？你能以" + (LINK % "图 9.2-1")
        + " 中频率分布直方图提供的信息为例，给出估计方法吗？")
    para("在频率分布直方图中，我们无法知道每个组内的数据是如何分布的．此时，通常假设它们在组内"
         "均匀分布．这样就可以获得样本的平均数、中位数和众数的近似估计，进而估计总体的平均数、"
         "中位数和众数．")
    para("因为样本平均数可以表示为数据与它的频率的乘积之和，所以在频率分布直方图中，样本平均数可以"
         "用每个小矩形底边中点的横坐标与小矩形的面积的乘积之和近似代替．如图 9.2-10 所示，可以测出"
         "图中每个小矩形的高度，于是平均数的近似值为")
    pic("s923-f10.png", 620, "12px 0&nbsp;4px", 2)
    cap("图 9.2-10")
    def fq(n_, d_):
        return '<span style="margin:0 .1em">' + frac(n_, d_) + "</span>"

    eq("0.077×3×" + fq("1.2+2.4", "2") + "＋0.107×3×" + fq("4.2+7.2", "2")
       + "＋…＋0.007×3×" + fq("25.2+28.2", "2") + "＝8.96，")
    para("这个结果与根据原始数据计算的样本平均数 8.79 相差不大．")
    para("根据中位数的意义，在样本中，有 50% 的个体小于或等于中位数，也有 50% 的个体大于或等于"
         "中位数．因此，在频率分布直方图中，中位数左边和右边的直方图的面积应该相等．由于")
    eq("0.077×3＝0.231，（0.077＋0.107）×3＝0.552．")
    para("因此中位数落在区间［4.2，7.2）内．设中位数为 " + it("x") + "，由")
    eq("0.077×3＋0.107×（" + it("x") + "－4.2）＝0.5，")
    para("得到 " + it("x") + "≈6.71．因此，中位数约为 6.71，如图 9.2-11 所示．这个结果与根据原始"
         "数据求得的中位数 6.8 很接近．")
    pic("s923-f11.png", 620, "12px 0&nbsp;4px", 2)
    cap("图 9.2-11")
    para("在频率分布直方图 9.2-1 中，月均用水量在区间［4.2，7.2）内的居民最多，可以将这个区间的"
         "中点 5.7 作为众数的估计值，如图 9.2-12 所示．众数常用在描述分类型数据中，在这个实际问题"
         "中，众数“5.7”让我们知道月均用水量在区间［4.2，7.2）内的居民用户最多．这个信息具有实际"
         "意义．")
    pic("s923-f12.png", 620, "12px 0&nbsp;4px", 2)
    cap("图 9.2-12")
    para("以上我们讨论了平均数、中位数和众数等特征量在刻画一组数据的集中趋势时的各自特点，并研究了"
         "用样本的特征量估计总体的特征量的方法．需要注意的是，这些特征量有时也会被利用而产生误导．"
         "例如，假设你到人力市场去找工作，有一个企业老板告诉你，“我们企业员工的年平均收入是 20 "
         "万元”，你该如何理解这句话？")
    para("这句话是真实的，但它可能描述的是差异巨大的实际情况．例如，可能这个企业的工资水平普遍较"
         "高，也就是员工年收入的中位数、众数与平均数差不多；也可能是绝大多数员工的年收入较低（如"
         "大多数是 5 万元左右），而少数员工的年收入很高，甚至达到 100 万元，在这种情况下年收入的"
         "平均数就比中位数大得多．尽管在后一种情况下，用中位数或众数比用平均数更合理些，但这个企业"
         "的老板为了招揽员工，却用了平均数．")
    para("所以，我们要强调“用数据说话”，但同时又要防止被数据误导，这就需要掌握更多的统计知识和"
         "方法．")

    drill("练习")
    sub("1.根据表 9.2-2 中的数据，估计该市 2015 年全年空气质量指数的平均数、中位数和第 80 百分"
        "位数．（注：已知该市属于“严重污染”等级的空气质量指数不超过 400）")
    sub("2.假设你是某市一名交通部门的工作人员，你打算向市长报告国家对本市 26 个公路项目投资的"
        "平均资金数额．已知国家对本市一条新公路的建设投资为 2000 万元人民币，对另外 25 个公路项目"
        "的投资都在 15 万元到 65 万元之间，这 26 个投资金额的中位数是 25 万元，平均数是 100 万元，"
        "众数是 20 万元．请你根据上面的信息给市长写一份简要的报告．")
    sub("3.某校举行演讲比赛，10 位评委对两位选手的评分如下：")
    out.append('<div class="numgrid"><p>甲　7.5　7.5　7.8　7.8　8.0　8.0　8.2　8.3　8.4　9.9</p>'
               "<p>乙　7.5　7.8　7.8　7.8　8.0　8.0　8.3　8.3　8.5　8.5</p></div>")
    sub("选手的最终得分为去掉一个最低分和一个最高分之后，剩下 8 个评分的平均数．那么，这两个选手的"
        "最后得分是多少？若直接用 10 位评委评分的平均数作为选手的得分，两位选手的排名有变化吗？"
        "你认为哪种评分办法更好？为什么？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_922(blocks):
    """9.2.2「总体百分位数的估计」（1-based 页 209 底–211 / 页脚 202–204）。

    - 小节标题走页 h1（等于小节标题，不再裁标题图）。
    - 例 2 的 27 个女生数据在原页排三行九列，用 numgrid 三行排。
    - 百分位数的两步公式（13.6+13.8 除以 2、例 3 的两个线性插值）都单独成居中行，
      不嵌在长段落里，避免撑行距、打散两端对齐。
    - 两个棕色问号框走 box.think.side（右浮 35%），蓝色说明框走 box.observe。
    """
    from PIL import Image  # noqa: F401

    out = []

    LINK = '<a href="math-a-g1b-9-2-1a.html">%s</a>'

    def it(x):
        return "<i>%s</i>" % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def frac(n, d):
        return ('<span class="frac"><span class="fn">%s</span><span class="fd">%s</span></span>'
                % (n, d))

    def note(txt, label="说明"):
        out.append('<aside class="note"><b>%s</b>%s</aside>' % (label, txt))

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    para("前面我们用频率分布表、频率分布直方图描述了居民用户月均用水量的样本数据，通过对图表的"
         "观察与分析，得出了一些样本数据的频率分布规律，并由此推测了该市全体居民用户月均用水量的"
         "分布情况，得出了“大部分居民用户的月均用水量集中在一个较低值区域”等推断．接下来的问题是，"
         "如何利用这些信息，为政府决策服务呢？下面我们对此进行讨论．")
    para('<b>问题2</b>　如果该市政府希望使 80% 的居民用户生活用水费用支出不受影响，根据 9.2.1 节中'
         "100 户居民用户的月均用水量数据，你能给市政府提出确定居民用户月均用水量标准的建议吗？")
    para("首先要明确一下问题：根据市政府的要求确定居民用户月均用水量标准，就是要寻找一个数 "
         f"{it('a')}，使全市居民用户月均用水量中不超过 {it('a')} 的占 80%，大于 {it('a')} 的占 20%．"
         "下面我们通过样本数据对 "
         f"{it('a')} 的值进行估计．")
    box("think side", "思考", "你所在的地区是采用阶梯水价吗？标准是多少？")

    para("把 100 个样本数据按从小到大排序，得到第 80 个和第 81 个数据分别为 13.6 和 13.8．可以"
         "发现，区间［13.6，13.8）内的任意一个数，都能把样本数据分成符合要求的两部分．一般地，"
         "我们取这两个数的平均数")
    eq(frac("13.6+13.8", "2") + "＝13.7，")
    para("并称此数为这组数据的第 80 百分位数（percentile），或 80% 分位数．")
    para("根据样本数据的第 80 百分位数，我们可以估计总体数据的第 80 百分位数为 13.7 左右．由于"
         "样本的取值规律与总体的取值规律之间会存在偏差，而在决策问题中，只要临界值近似为第 80 "
         "百分位数即可，因此为了实际中操作的方便，可以建议市政府把月均用水量标准定为 14 t，或者"
         "把年用水量标准定为 168 t．")
    box("think side", "思考", "你认为 14 t 这个标准一定能够保证 80% 的居民用水不超标吗？如果不一定，"
        "那么哪些环节可能会导致结论的差别？")

    para(f"一般地，一组数据的第 {it('p')} 百分位数是这样一个值，它使得这组数据中至少有 "
         f"{it('p')}% 的数据小于或等于这个值，且至少有 "
         f'<span style="white-space:nowrap">（100－{it("p")}）%</span> 的数据大于或等于这个值．')
    para(f"可以通过下面的步骤计算一组 {it('n')} 个数据的第 {it('p')} 百分位数：")
    para("第 1 步，按从小到大排列原始数据．")
    para(f"第 2 步，计算 {it('i')}＝{it('n')}×{it('p')}%．")
    para(f"第 3 步，若 {it('i')} 不是整数，而大于 {it('i')} 的比邻整数为 {it('j')}，则第 "
         f"{it('p')} 百分位数为第 {it('j')} 项数据；若 {it('i')} 是整数，则第 {it('p')} 百分位数为"
         f"第 {it('i')} 项与第（{it('i')}＋1）项数据的平均数．")
    box("observe", "说明", f"对于任意一组数据，满足第 {it('p')} 百分位数定义的值可能不唯一．计算"
        "百分位数的方法有多种，我们取一种计算方法比较简单的．")
    para("我们在初中学过的中位数，相当于是第 50 百分位数．在实际应用中，除了中位数外，常用的"
         "分位数还有第 25 百分位数，第 75 百分位数．这三个分位数把一组由小到大排列后的数据分成"
         "四等份，因此称为四分位数．其中第 25 百分位数也称为第一四分位数或下四分位数等，第 75 "
         "百分位数也称为第三四分位数或上四分位数等．另外，像第 1 百分位数，第 5 百分位数，第 95 "
         "百分位数和第 99 百分位数在统计中也经常被使用．")

    out.append('<p style="margin:18px 0&nbsp;8px"><b>例 2</b>　根据 9.1.2 节问题 3 中女生的样本数据，'
               "估计树人中学高一年级女生的第 25，50，75 百分位数．</p>")
    para("<b>解：</b>把 27 名女生的样本数据按从小到大排序，可得")
    out.append('<div class="numgrid"><p>148.0　149.0　154.0　154.0　155.0　155.0　155.5　157.0　157.0</p>'
               "<p>158.0　158.0　159.0　161.0　161.0　162.0　162.5　162.5　163.0</p>"
               "<p>163.0　164.0　164.0　164.0　165.0　170.0　171.0　172.0　172.0</p></div>")
    para("由 25%×27＝6.75，50%×27＝13.5，75%×27＝20.25，可知样本数据的第 25，50，75 百分位数为"
         "第 7，14，21 项数据，分别为 155.5，161，164．据此可以估计树人中学高一年级女生的第 25，"
         "50，75 百分位数分别约为 155.5，161 和 164．")
    note("由于女生的样本量比较小，所以这里对总体的估计可能会存在比较大的误差．")

    out.append('<p style="margin:20px 0&nbsp;8px"><b>例 3</b>　根据' + (LINK % "表 9.2-1")
               + "或" + (LINK % "图 9.2-1") + "，估计月均用水量的样本数据的 80% 和 95% 分位数．</p>")
    para("<b>分析：</b>在某些情况下，我们只能获得整理好的统计表或统计图，与原始数据相比，它们"
         "损失了一些信息．例如由表 9.2-1，我们知道在［16.2，19.2）内有 5 个数据，但不知道这 5 个"
         "数据具体是多少．此时，我们通常把它们看成均匀地分布在此区间上．")
    para("<b>解：</b>由表 9.2-1 可知，月均用水量在 13.2 t 以下的居民用户所占比例为")
    eq("23%+32%+13%+9%＝77%．")
    para("在 16.2 t 以下的居民用户所占的比例为")
    eq("77%+9%＝86%．")
    para("因此，80% 分位数一定位于［13.2，16.2）内．由")
    eq("13.2＋3×" + frac("0.80-0.77", "0.86-0.77") + "＝14.2，")
    para("可以估计月均用水量的样本数据的 80% 分位数约为 14.2．")
    para("类似地，由")
    eq("22.2＋3×" + frac("0.95-0.94", "0.98-0.94") + "＝22.95，")
    para("可以估计月均用水量的样本数据的 95% 分位数约为 22.95．")

    drill("练习")
    sub("1.在居民用户月均用水量标准制定的问题中，根据教科书中的调查数据，如果要让 60% 的居民"
        "不超出标准，居民用户月均用水量标准定为多少合适？")
    sub("2.根据 9.1.2 节问题 3 中男生的样本数据，请你估计树人中学高一年级男生的第 25，50，75 "
        "百分位数．如果要减少估计的误差，你觉得应该怎么做？")
    sub("3.分别根据" + (LINK % "图 9.2-2") + "（1）（2）中的数据，估计这组数据的月均用水量的第 80 和 "
        "95 百分位数．与根据" + (LINK % "图 9.2-1") + "估计的结果比较，它们一样吗？你认为根据哪个图"
        "得到的估计更好？为什么？")
    box("observe", "思考", "假设某个居民小区有 2000 户，你能估计该小区的月用水总量吗？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_921b(blocks):
    """9.2.1「总体取值规律的估计」后半（书内页 206 中–209）：统计图的选择与例 1。

    - 例 1 的 5 月/6 月空气质量指数在文本层里粘连，按行 bbox 裁原页数据块（5 月 31 个、
      6 月 30 个，与月份天数一致）。
    - 表 9.2-2/3/4 用 ntab mtx 还原；9.2-3、9.2-4 是「频数、频率 × 六个等级 + 合计」的
      两行表头表，首列行名作 th。
    - 图 9.2-3（条形图）、9.2-4（扇形图）、9.2-5（折线图）、9.2-6（复合条形图）、
      9.2-7（频率分布条形图）全部裁原图、各带原图注。
    """
    from PIL import Image

    out = []

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def wof(src, cap_px=620):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(page, rect, name, cap_px=620, gap="10px 0&nbsp;4px", pad=2):
        src = _crop(page, rect, name, 3, pad)
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, src, wof(src, cap_px)))

    def cap(txt):
        out.append('<p class="figcap">%s</p>' % txt)

    def note(txt, label="思考"):
        out.append('<aside class="note"><b>%s</b>%s</aside>' % (label, txt))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def grade_table(caption, days, freqs):
        """频数、频率 × 六个等级的两行表头表。"""
        levels = ["优", "良", "轻度污染", "中度污染", "重度污染", "严重污染"]
        th1 = ('<thead><tr><th rowspan="2">频数、频率</th>'
               '<th colspan="6">空气质量等级</th><th rowspan="2">合计</th></tr><tr>'
               + "".join("<th>%s</th>" % x for x in levels) + "</tr></thead>")
        r1 = "<tr><th>天数</th>" + "".join("<td>%s</td>" % d for d in days) + \
             "<td>%s</td></tr>" % sum(days)
        r2 = "<tr><th>频率</th>" + "".join("<td>%s</td>" % f for f in freqs) + "<td>100%</td></tr>"
        out.append('<table class="ntab mtx"><caption>%s</caption>%s<tbody>%s%s</tbody></table>'
                   % (caption, th1, r1, r2))

    # ── 统计图的选择 ───────────────────────────────────────────────────────
    para("除频率分布直方图外，我们在初中还学习过条形图、扇形图、折线图、频数分布直方图等．不同的"
         "统计图在表示数据上有不同的特点．例如，扇形图主要用于直观描述各类数据占总数的比例，条形图"
         "和直方图主要用于直观描述不同类别或分组数据的频数和频率，折线图主要用于描述数据随时间的"
         "变化趋势．不同的统计图适用的数据类型也不同．例如，条形图适用于描述离散型的数据，直方图"
         "适用描述连续型数据等．因此，在解决问题的过程中，要根据实际问题的特点，选择恰当的统计图"
         "对数据进行可视化描述，以使我们能通过图形直观地发现样本数据的分布情况，进而估计总体的"
         "分布规律．")

    # ── 例 1 ──────────────────────────────────────────────────────────────
    out.append('<p style="margin:16px 0&nbsp;8px"><b>例 1</b>　已知某市 2015 年全年空气质量等级如'
               "表 9.2-2 所示．</p>")
    rows = [("优（AQI≤50）", "83", "22.8%"), ("良（50＜AQI≤100）", "121", "33.2%"),
            ("轻度污染（100＜AQI≤150）", "68", "18.6%"),
            ("中度污染（150＜AQI≤200）", "49", "13.4%"),
            ("重度污染（200＜AQI≤300）", "30", "8.2%"), ("严重污染（AQI＞300）", "14", "3.8%")]
    tb = ['<table class="ntab mtx"><caption>表 9.2-2</caption>',
          "<thead><tr><th>空气质量等级（空气质量指数（AQI））</th><th>频数</th>"
          "<th>频率</th></tr></thead><tbody>"]
    for a1, a2, a3 in rows:
        tb.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (a1, a2, a3))
    tb.append("<tr><th>合计</th><th>365</th><th>100%</th></tr></tbody></table>")
    out.append("".join(tb))

    para("2022 年 5 月和 6 月的空气质量指数如下：")
    pic(206, (158, 597, 433, 757), "s921b-data.png", 520, "8px 0&nbsp;12px", 4)
    para("选择合适的统计图描述数据，并回答下列问题：")
    sub("（1）分析该市 2022 年 6 月的空气质量情况．")
    sub("（2）比较该市 2022 年 5 月和 6 月的空气质量，哪个月的空气质量较好？")
    sub("（3）比较该市 2022 年 6 月与该市 2015 年全年的空气质量，2022 年 6 月的空气质量是否好于"
        "2015 年？")

    para("<b>解：</b>（1）根据该市 2022 年 6 月的空气质量指数和空气质量等级分级标准，可以画出该市"
         "这个月的不同空气质量等级的频数与频率分布表（表 9.2-3）．")
    grade_table("表 9.2-3", [17, 13, 0, 0, 0, 0], ["56.67%", "43.33%", "0", "0", "0", "0"])
    para("从表中可以看出，6 月的空气质量都为“优”或“良”，“优”“良”的天数分别为 17 天和 13 天，"
         "各占整月的 56.67% 和 43.33%．")
    para("我们可以用条形图和扇形图对数据作出直观的描述，如图 9.2-3 和图 9.2-4．从条形图中可以"
         "看出，空气质量等级只有“优”和“良”两种，空气质量为“优”的天数比“良”的天数多，后四个"
         "等级的天数为零．从扇形图中可以看出，空气质量为“优”的天数超过总天数的一半，其余的为"
         "“良”．因此，整体上 6 月的空气质量很好．")
    pic(207, (96, 440, 316, 580), "s921-f3.png", 380, "10px 0&nbsp;4px", 2)
    cap("图 9.2-3")
    pic(207, (357, 485, 490, 580), "s921-f4.png", 250, "8px 0&nbsp;4px", 2)
    cap("图 9.2-4")
    para("我们还可以用折线图展示空气质量指数随时间的变化情况，如图 9.2-5．容易发现，6 月的空气"
         "质量指数在 50 附近波动．")
    pic(208, (130, 36, 495, 212), "s921-f5.png", 600, "8px 0&nbsp;4px", 2)
    cap("图 9.2-5")

    para("（2）根据该市 2022 年 5 月的空气质量指数和空气质量分级标准，可以画出该市这个月的不同"
         "空气质量等级的频数和频率分布表（表 9.2-4）．")
    grade_table("表 9.2-4", [17, 14, 0, 0, 0, 0], ["54.84%", "45.16%", "0", "0", "0", "0"])
    para("为了便于比较，我们选用复合条形图，将两组数据同时反映到一个条形图上．通过条形图中柱的"
         "高低，可以更直观地进行两个月的空气质量的比较（图 9.2-6）．")
    pic(208, (176, 438, 427, 590), "s921-f6.png", 460, "8px 0&nbsp;4px", 2)
    cap("图 9.2-6")
    para("由表 9.2-4 和图 9.2-6 可以发现，5 月和 6 月空气质量基本相同．“优”的天数相同，均为 17 天，"
         "5 月“良”的天数比 6 月多 1 天，两个月均没有为轻度污染及以上的天数．")

    para("（3）把 2022 年 6 月和 2015 年全年的空气质量进行比较，由于一个月和一年的天数差别很大，"
         "所以直接通过频数比较没有意义，应该转化成频率分布进行比较．可以通过二者的空气质量指数的"
         "频率分布直方图或空气质量等级的频率分布条形图进行比较（图 9.2-7）．")
    pic(209, (166, 58, 415, 222), "s921-f7.png", 420, "8px 0&nbsp;4px", 2)
    cap("图 9.2-7")
    para("通过图 9.2-7 可以看出，2022 年 6 月的空气质量为“优”和“良”的频率都明显高于 2015 年，"
         "而且 2022 年 6 月空气质量为污染的天气频率为 0，明显低于 2015 年．所以从整体上看，2022 年"
         "6 月的空气质量要明显好于 2015 年全年的空气质量．")
    note("由此，你能得出“2022 年的空气质量比 2015 年明显改善了”的结论吗？为什么？", "思考")

    # ── 练习 ─────────────────────────────────────────────────────────────
    drill("练习")
    sub("1.某市某月 30 天的空气质量指数如下：")
    out.append('<div class="numgrid"><p>35　54　80　86　72　85　58　125　111　53</p>'
               "<p>10　66　46　36　18　25　23　40　60　89</p>"
               "<p>88　54　79　14　16　40　59　67　11　16</p></div>")
    sub("你觉得这个月的空气质量如何？请设计适当的频率分布直方图展示这组数据，并结合空气质量等级"
        "标准分析数据．")
    sub("2.统计你们班所有同学的鞋号，选择合适的统计图进行描述，并分析鞋号的分布有什么特点．能用"
        "你们班同学鞋号的分布估计你所在学校全体高中学生鞋号的分布吗？估计全国高中学生的鞋号分布呢？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _reshape_921(blocks):
    """9.2.1「总体取值规律的估计」前半（书内页 200–206 上）：频率分布直方图。

    - 100 户居民月均用水量的 100 个数据在文本层里是粘连的全角字符，按行 bbox 裁原页两块
      （p200 底 2 行 + p201 顶 8 行）上下紧贴，列对齐与原书一致。
    - 表 9.2-1 用 ntab mtx 还原，保留「划记」列（正字）。
    - 图 9.2-1、图 9.2-2 的 (1)(2) 裁原图；图 9.2-2 整块在「探究」绿框内，裁图时把框底色刷白。
    - 后半（统计图的选择与例 1，206 中–209）另起一页 9.2.1b。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def h3(name):
        out.append('<p style="font-weight:700;margin:24px 0&nbsp;10px">%s</p>' % name)

    def wof(src, cap_px=690):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(page, rect, name, cap_px=690, gap="10px 0&nbsp;12px", pad=2):
        src = _crop(page, rect, name, 3, pad)
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, src, wof(src, cap_px)))

    def note(txt, label="思考"):
        out.append('<aside class="note"><b>%s</b>%s</aside>' % (label, txt))

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def frac(n, d):
        return ('<span class="frac"><span class="fn">%s</span><span class="fd">%s</span></span>'
                % (n, d))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    # ── 9.2 节导入 ─────────────────────────────────────────────────────────
    para("收集数据是为了寻找数据中蕴含的信息．因为实际问题中数据多而且杂乱，往往无法直接从原始"
         "数据中发现规律，所以需要根据问题的背景特点，选择合适的统计图表对数据进行整理和直观"
         "描述．在此基础上，通过数据分析，找出数据中蕴含的信息，就可以用这些信息来解决实际问题了．")
    para("下面我们讨论对随机抽样获取的数据的处理方法．")

    # ── 9.2.1 ─────────────────────────────────────────────────────────────
    para("面对一个统计问题，在随机抽样获得观测数据的基础上，需要根据数据分析的需要，选择适当的"
         "统计图表描述和表示数据，获得样本的规律，并利用样本的规律估计总体的规律，解决相应的"
         "实际问题．请看下面的问题．")
    para('<b>问题1</b>　我国是世界上严重缺水的国家之一，城市缺水问题较为突出．某市政府为了减少'
         "水资源的浪费，计划对居民生活用水费用实施阶梯式水价制度，即确定一户居民月均用水量标准"
         f"{it('a')}，用水量不超过{it('a')}的部分按平价收费，超出{it('a')}的部分按议价收费．"
         "如果希望确定一个比较合理的标准，以使大部分居民用户的水费支出不受影响，你认为需要做"
         "哪些工作？")
    para("每户居民月均用水量标准如果定得太低，会影响很多居民的日常生活；如果标准太高，则不利于"
         "节水．为了确定一个较为合理的用水标准，必须先了解在全市所有居民用户中，月用水量在不同"
         "范围内的居民用户所占的比例情况．")
    para("如果经费、时间等条件允许，我们可以通过全面调查获得过去一年全市所有居民用户的月均用水"
         "量数据，进而得到月均用水量在不同范围内的居民用户所占的比例．由于全市居民用户很多，"
         "通常采用抽样调查的方式，通过分析样本观测数据，来估计全市居民用户月均用水量的分布情况．")
    para("在这个问题中，总体是该市的全体居民用户，个体是每户居民用户，调查的变量是居民用户的"
         "月均用水量．")
    para("假设通过简单随机抽样，获得了 100 户居民用户的月均用水量数据（单位：t）：")
    pic(200, (111.0, 725.9, 488.8, 776.3), "s921-data-a.png", 690, "8px 0&nbsp;0", 4)
    pic(201, (100.7, 50.6, 478.5, 203.1), "s921-data-b.png", 684, "0&nbsp;0&nbsp;14px", 4)

    para("从这组数据我们能发现什么信息呢？如果将这组数据从小到大排序，容易发现，这组数据的最小值"
         "是 1.3 t，最大值是 28.0 t，其他在 1.3 t 至 28.0 t 之间．为了更深入地挖掘数据蕴含的"
         "信息，需要对数据作进一步的整理与分析．")
    para("为了探索一组数据的取值规律，一般先要用表格对数据进行整理，或者用图将数据直观表示出来．"
         "在初中，我们曾用频数分布表和频数分布图来整理和表示这种数值型数据，由此能使我们清楚地"
         "知道数据分布在各个小组的个数．")
    note("用表格整理数据是通过改变数据的组织方式，为数据的解释提供新方式．用图表示数据不仅有利于"
         "从数据中提取信息，还可以利用图形传递信息．", "思考")
    para("在这个实际问题中，因为我们更关心月均用水量在不同范围内的居民用户占全市居民用户的比例，"
         "所以选择频率分布表（frequency distribution table）和频率分布直方图（frequency "
         "distribution histogram）来整理和表示数据．与画频数分布直方图类似，我们可以按以下步骤"
         "制作频率分布表、画频率分布直方图．")

    out.append('<p class="sub" style="font-weight:700">1.求极差</p>')
    para("极差为一组数据中最大值与最小值的差．样本观测数据的最小值是 1.3 t，最大值是 28.0 t，"
         "极差为 28.0−1.3＝26.7，这说明样本观测数据的变化范围是 26.7 t．")
    note("数据分组可以是等距的，也可以是不等距的，要根据数据的特点而定．有时为了方便，往往按等距"
         "分组，或者除了第一和最后的两段，其他各段按等距分组．", "思考")

    out.append('<p class="sub" style="font-weight:700">2.决定组距与组数</p>')
    para("合适的组距与组数对发现数据分布规律有重要意义．组数太多或太少，都会影响我们了解数据的"
         "分布情况．组距与组数的确定没有固定的标准，常常需要一个尝试和选择的过程．数据分组的组数"
         "与数据的个数有关，一般数据的个数越多，所分组数也越多．当样本量不超过 100 时，常分成"
         "5～12 组．为方便起见，一般取等长组距，并且组距应力求“取整”．")
    out.append('<p class="eq">分组时可以先确定组距，也可以先确定组数．如果我们取所有组距为 3，则'
               + frac("极差", "组距") + "＝" + frac("26.7", "3") + "＝8.9，</p>")
    para("即可以将数据分为 9 组，这也说明这个组距是比较合适的．")

    out.append('<p class="sub" style="font-weight:700">3.将数据分组</p>')
    para("由于组距为 3，9 个组距的长度超过极差，我们可以使第一组的左端点略小于数据中的最小值，"
         "最后一组的右端点略大于数据中的最大值．例如，可以取区间为［1.2，28.2］，按如下方式把"
         "样本观测数据以组距 3 分为 9 组：［1.2，4.2），［4.2，7.2），…，［25.2，28.2］．")

    out.append('<p class="sub" style="font-weight:700">4.列频率分布表</p>')
    para("计算各小组的频率，例如第一小组的频率是 " + frac("频数", "样本量") + "＝"
         + frac("23", "100") + "＝0.23．")
    para("作出频率分布表（表 9.2-1）．")
    rows = [
        ("［1.2，4.2）", "正正正正", "23", "0.23"),
        ("［4.2，7.2）", "正正正正正正", "32", "0.32"),
        ("［7.2，10.2）", "正正", "13", "0.13"),
        ("［10.2，13.2）", "正", "9", "0.09"),
        ("［13.2，16.2）", "正", "9", "0.09"),
        ("［16.2，19.2）", "正", "5", "0.05"),
        ("［19.2，22.2）", "", "3", "0.03"),
        ("［22.2，25.2）", "", "4", "0.04"),
        ("［25.2，28.2］", "", "2", "0.02"),
    ]
    tb = ['<table class="ntab mtx"><caption>表 9.2-1</caption>',
          "<thead><tr><th>分组</th><th>划记</th><th>频数</th><th>频率</th></tr></thead><tbody>"]
    for a1, a2, a3, a4 in rows:
        tb.append('<tr><td>%s</td><td style="white-space:nowrap">%s</td><td>%s</td><td>%s</td></tr>'
                  % (a1, a2, a3, a4))
    tb.append('<tr><th>合计</th><td></td><th>100</th><th>1.00</th></tr></tbody></table>')
    out.append("".join(tb))

    out.append('<p class="sub" style="font-weight:700">5.画频率分布直方图</p>')
    para("根据表 9.2-1 可以得到如图 9.2-1 所示的频率分布直方图．")
    note("频率分布直方图与频数分布直方图有什么区别？", "思考")
    para("在图 9.2-1 中，横轴表示月均用水量，纵轴表示 " + frac("频率", "组距") + "．")
    pic(203, (127.6, 275.1, 455.9, 467.4), "s921-f1.png", 620, "10px 0&nbsp;4px", 2)
    out.append('<p class="figcap">图 9.2-1</p>')
    note("利用统计软件，可以快速、准确地画出频率分布直方图，频率分布直方图把样本数据落在各小组"
         "的比例大小直观化，更有利于我们从整体上把握数据分布的特点．", "思考")
    para("这里，组距实际上就是频率分布直方图中各小长方形的高度，它反映了各组样本观测数据的"
         "疏密程度．")
    out.append('<p class="eq">因为 ' + frac("频率", "组距") + "×组距＝频率，</p>")
    para("所以各小长方形的面积表示相应各组的频率．")
    para("这样，频率分布直方图就以面积的形式反映了数据落在各个小组的频率的大小．容易知道，在频率"
         "分布直方图中，各小长方形的面积的总和等于 1，即样本数据落在整个区间的频率为 1．")
    box("observe", "观察", "观察表 9.2-1 和图 9.2-1，你觉得这组数据中蕴含了哪些有用的信息？你能从"
        "图表中发现居民用户月均用水量的哪些分布规律？你能给出适当的语言描述吗？")
    para("从频率分布表 9.2-1 可以清楚地看出，样本观测数据落在各个小组的比例大小．例如，月均用水量"
         "在区间［4.2，7.2）内的居民用户最多，在区间［1.2，4.2）内的次之，而月均用水量超过 16.2 "
         "的各区间内数据所占比例较小，等等．")
    para("从频率分布直方图 9.2-1 容易看出，居民用户月均用水量的样本观测数据的分布是不对称的，图形"
         "的左边高、右边低，右边有一个较长的“尾巴”．这表明大部分居民用户的月均用水量集中在一个"
         "较低值区域，尤其在区间［1.2，7.2）最为集中，少数居民用户的月均用水量偏多，而且随着月均"
         "用水量的增加，居民用户数呈现降低趋势．")
    para("有了样本观测数据的频率分布，我们可以用它估计总体的取值规律．根据 100 户居民用户的月均"
         "用水量的频率分布，可以推测该市全体居民用户月均用水量也会有类似的分布，即大部分居民用户"
         "月均用水量集中在较低值区域．这使我们确定用水量标准时，可以定一个合适的值，以达到既不"
         "影响大多数居民用户的水费支出，又能节水的目的．需要注意的是，由于样本的随机性，这种估计"
         "可能会存在一定误差，但这一误差一般不会影响我们对总体分布情况的大致了解．")

    box("explore", "探究", "分别以 3 和 27 为组数，对数据进行等距分组，画出 100 户居民用户月均用水量"
        "的频率分布直方图（图 9.2-2）．观察图形，你发现不同的组数对于直方图呈现数据分布规律有"
        "什么影响？")
    pic(204, (196.2, 255.0, 407.7, 378.9), "s921-f2a.png", 380, "10px 0&nbsp;4px", 2)
    out.append('<p class="figcap">（1）“组数为 3”</p>')
    pic(204, (146.0, 405.0, 458.4, 568.0), "s921-f2b.png", 560, "8px 0&nbsp;4px", 2)
    out.append('<p class="figcap">（2）“组数为 27”</p>')
    out.append('<p class="figcap" style="margin-top:2px">图 9.2-2</p>')

    para("从图 9.2-2 中可以看出，同一组数据，组数不同，得到的直方图形状也不尽相同．图 9.2-2（1）"
         "中直方图的组数少、组距大，从图中容易看出，数据分布的整体规律是随着月均用水量的增加，"
         "居民用户数的频率在降低，而且月均用水量在区间［1.2，10.2）内的居民用户数的频率，远大于在"
         "另两个区间［10.2，19.2）和［19.2，28.2］内的频率，这说明大部分居民用户的月均用水量都"
         "少于 10.2 t．图 9.2-2（2）中直方图的组数多、组距小，从图中可以看出，数据主要集中在低值"
         "区，尤其在区间［5.2，6.2）内最为集中．从总体上看，随着月均用水量的增加，居民用户数的"
         "频率呈现下降趋势，但存在个别区间频率变大或者缺失的现象．")
    para("从上述分析可见，当频率分布直方图的组数少、组距大时，容易从中看出数据整体的分布特点，"
         "但由于无法看出每组内的数据分布情况，损失了较多的原始数据信息；当频率分布直方图的组数"
         "多、组距小时，保留了较多的原始数据信息，但由于小长方形较多，有时图形会变得非常不规则，"
         "不容易从中看出总体数据的分布特点．")
    para("这里我们再次指出，对于同一组数据，因为组距、组数不同而得到不同形状的直方图，会给人以"
         "不同的频率分布印象，这种印象有时会影响人们对总体的判断．因此，我们要注意积累数据分组、"
         "合理使用图表的经验．")

    # ── 练习 ─────────────────────────────────────────────────────────────
    drill("练习")
    sub("1.从某小区抽取 100 户居民用户进行月用电量调查，发现他们的用电量都在 50～350 kW·h 之间，"
        "进行适当分组后（每组为左闭右开的区间），画出如图所示的频率分布直方图．")
    pic(205, (140.5, 303.0, 451.7, 470.5), "s921-ex1.png", 560, "8px 0&nbsp;4px", 2)
    out.append('<p class="figcap">（第 1 题）</p>')
    sub(f"（1）直方图中{it('x')}的值为<span class=\"nb\">＿＿＿＿</span>；")
    sub("（2）在被调查的用户中，用电量落在区间［100，250）内的户数为<span class=\"nb\">＿＿＿＿"
        "</span>．")

    sub("2.如图，胡晓统计了他爸爸 9 月的手机通话明细清单，发现他爸爸该月共通话 60 次．胡晓按每次"
        "通话时间长短进行分组（每组为左闭右开的区间），画出了频率分布直方图．")
    pic(205, (168.0, 571.0, 435.5, 718.2), "s921-ex2.png", 480, "8px 0&nbsp;4px", 2)
    out.append('<p class="figcap">（第 2 题）</p>')
    sub("（1）通话时长在区间［15，20），［20，30）内的次数分别为多少？")
    sub("（2）区间［20，30）上的小长方形高度低于［15，20）上的小长方形的高度，说明什么？")

    sub("3.请班上每位同学估计一下自己平均每天的课外学习时间（单位：min），然后统计数据，作出"
        "全班同学课外学习时间的频率分布直方图．能否由这个频率分布直方图估计出你们学校全体学生"
        "课外学习时间的分布情况？可以用它来估计你所在地区（城市、乡镇或村庄）全体学生课外学习"
        "时间的分布情况吗？为什么？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _frac_p(a, b):
    """小结页用它排正文里的 1/6 这类小分式：字号跟着正文走，不被 p>.frac 压成脚注大小。"""
    return ('<span class="frac" style="font-size:17px;vertical-align:middle">'
            '<span class="fn">%s</span><span class="fd">%s</span></span>') % (a, b)


def _sum10(blocks):
    """第十章「小结 + 复习参考题 10」（书内页 264–268）。

    - 「一、本章知识结构」是整幅概率知识框图，按 figure bbox 一次裁、不写图注。
    - 「二、回顾与思考」里的函数性质 / 概率性质对比表按两列重排（教材左列是「函数 y=f(x)
      的性质」、右列是「概率 P(A) 的性质」，共 4 条 + 省略号），表格内的求和用竖排上下限。
    - 复习参考题 10 第 2 题的 Venn 图与第 8 题的树状图按原图裁回原位；第 3、4 题的两张统计表
      用 HTML 三线表还原。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def h3(name):
        out.append('<p style="font-weight:700;margin:24px 0&nbsp;10px">%s</p>' % name)

    def grp(name):
        out.append('<p style="font-weight:700;margin:20px 0&nbsp;8px">%s</p>' % name)

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def wof(src, cap_px=690):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(page, rect, name, cap_text=None, cap_px=690, gap="14px 0&nbsp;6px", pad=3):
        src = _crop(page, rect, name, 3, pad)
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def bigsum():
        # 竖排求和号：上 n、下 i=1（表格内共用 12px 上下限、17px 的 Σ）
        return ('<span style="display:inline-flex;flex-direction:column;align-items:center;'
                'vertical-align:middle;line-height:1.15;margin:0&nbsp;2px">'
                '<span style="font-size:12.5px">%s</span>'
                '<span style="font-size:17px;line-height:1">∑</span>'
                '<span style="font-size:12.5px"><i>i</i>=1</span></span>') % it("n")

    def cmp_td(h):
        return '<td style="text-align:left">%s</td>' % h

    def stat_tab(head, rows, width="auto"):
        cell = '<tr><th>%s</th>%s</tr>' % (head[0], "".join("<td>%s</td>" % c for c in head[1:]))
        for r in rows:
            cell += '<tr><th>%s</th>%s</tr>' % (r[0], "".join("<td>%s</td>" % c for c in r[1:]))
        out.append('<table class="ntab mtx t32" style="width:%s;margin:14px auto 16px">'
                   '<tbody>%s</tbody></table>' % (width, cell))

    # ── 一、本章知识结构 ───────────────────────────────────────────────────
    h3("一、本章知识结构")
    pic(271, (120, 162, 500, 412), "s10s-f1.png", None, 690, "14px 0&nbsp;4px")

    # ── 二、回顾与思考 ─────────────────────────────────────────────────────
    h3("二、回顾与思考")
    para("在自然界和人类社会存在的各种现象中，有些在一定条件下能预知结果，称为确定性现象；"
         "有些不能预知结果，称为不确定性现象．我们把在一定条件下不能事先预知结果，但在大量"
         "重复观测下，各个结果出现的频率具有稳定性的现象称为随机现象．概率论是研究随机现象"
         "规律性的数学分支．")
    para("在本章，我们在明确概率的研究对象的基础上，引进了样本点和有限样本空间的概念，并把"
         "随机事件定义为样本空间的子集，再类比集合的关系和运算，研究了随机事件的关系和运算；"
         "然后，我们重点研究了古典概型的特征、古典概率的定义及计算，探究了概率的基本性质；"
         "接着，利用概率讨论了事件之间的一种特殊关系，即事件的独立性，并利用独立性简化某些"
         "概率计算；最后，我们研究了随机事件频率的稳定性，以及用频率估计概率时很实用的随机"
         "模拟方法．")
    para("在初中的学习中，我们对随机事件、等可能条件下概率的计算以及用频率估计概率已有初步"
         "认识．本章我们从随机试验抽象出样本点、样本空间的概念，将随机事件看作样本空间的子集，"
         "这是研究概率问题的基础．用样本点表示随机事件是把现实问题转化为数学问题的关键步骤，"
         "必须给予充分重视．根据概率的定义，设一个随机试验的样本空间为 Ω，对于每个事件 "
         "<i>A</i>⊆Ω，都有唯一确定的实数 <i>P</i>(<i>A</i>)∈[0,1] 与之对应．由此想到，我们可以"
         "类比函数的研究过程和方法来构建概率的研究路径，发现和提出概率中要研究的问题，形成研究"
         "方法，得出有关结论．例如，我们可以建立一个表格，通过类比函数的性质，发现和提出概率的"
         "性质：")

    rows = [
        ("1. 定义域：" + it("x") + " 的取值范围&nbsp;" + it("D") + "．",
         "1. 事件 " + it("A") + " 的“取值范围”，" + it("A") + " 是样本空间 Ω 的子集，"
         + it("A") + " 中元素取自 Ω．"),
        ("2. 值域：" + it("f") + "(" + it("x") + ") 的取值范围．",
         "2. " + it("P") + "(" + it("A") + ") 的取值范围：0≤" + it("P") + "(" + it("A") + ")≤1．"),
        ("3. 特殊点的取值：如对于 " + it("y") + "=" + it("a") + "<sup>" + it("x") + "</sup>("
         + it("a") + ">0，" + it("a") + "≠1)，" + it("a") + "<sup>0</sup>=1．",
         "3. 特殊事件的概率：(1) " + it("P") + "(∅)=0；(2) " + it("P") + "(Ω)=1；"
         "(3) 设 ｛" + it("ω") + "<sub>1</sub>｝，…，｛" + it("ω") + "<sub>" + it("n")
         + "</sub>｝为基本事件，那么 " + bigsum() + it("P") + "(｛" + it("ω")
         + "<sub>" + it("i") + "</sub>｝)=1．"),
        ("4. 单调性：任意 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>∈"
         + it("D") + "，当 " + it("x") + "<sub>1</sub><" + it("x") + "<sub>2</sub> 时，有 "
         + it("f") + "(" + it("x") + "<sub>1</sub>)<" + it("f") + "(" + it("x")
         + "<sub>2</sub>)（或 " + it("f") + "(" + it("x") + "<sub>1</sub>)>" + it("f")
         + "(" + it("x") + "<sub>2</sub>)）．",
         "4. 单调性：如果 " + it("A") + "⊆" + it("B") + "，那么 " + it("P") + "(" + it("A")
         + ")≤" + it("P") + "(" + it("B") + ")．"),
    ]
    tb = ['<table class="ntab mtx" style="font-size:13.5px;line-height:1.75">'
          '<thead><tr><th>函数 ' + it("y") + "=" + it("f") + "(" + it("x") + ") 的性质</th>"
          '<th>概率 ' + it("P") + "(" + it("A") + ") 的性质</th></tr></thead><tbody>"]
    for a, b in rows:
        tb.append("<tr>%s%s</tr>" % (cmp_td(a), cmp_td(b)))
    tb.append('<tr><td style="text-align:center">……</td>'
              '<td style="text-align:center">……</td></tr>')
    tb.append("</tbody></table>")
    out.append("".join(tb))

    para("当然，概率的研究对象比函数的研究对象复杂得多，所以在概率的学习中要拓宽思路．例如，"
         "我们还可以从事件的关系和运算入手，或者类比长度、面积的性质，发现概率的一些基本性质．")
    para("随机事件在一次试验中是否发生是不确定的，但在大量重复试验中，它的发生呈现出规律性．"
         "概率是随机事件发生可能性大小的度量．古典概型是最简单的概率模型，可以直接计算相关"
         "事件的概率．需要注意的是，只有在试验结果是有限的、每个结果的出现是等可能的特征下，"
         "才能定义出古典概型中随机事件发生的概率．在学习中，要注意在理解样本空间、随机事件等"
         "概念的基础上，理解随机事件概率的意义；同时，要注意借助古典概型认识样本空间以及随机"
         "事件发生的含义．")
    para("在现实中，还有大量随机事件不能像古典概型一样直接计算概率，要利用频率来估计．要注意"
         "理解频率的特性、概率与频率的关系．随机事件发生的频率是概率的近似值，随着试验次数的"
         "增加，频率会逐渐稳定于概率；频率具有随机性，试验次数不同，频率可能不同，即使相同"
         "次数的不同试验，频率也可能不同．不过，概率是一个确定的数，与每次试验无关．")
    para("与统计的研究一样，概率中也需要进行大数据的处理．本章我们学习了随机模拟方法，利用"
         "计算机产生整数随机数、模拟某些随机试验，这不仅能提高数据处理的效率，而且能使我们"
         "更好地体会概率的意义．所以，要重视信息技术的作用，尽可能学会用计算工具来处理数据，"
         "进行随机模拟．")

    para("请你带着下面的问题，复习一下全章的内容吧！")
    sub("1.你能举出一些随机现象的例子吗？你会用什么方法了解这个随机现象的规律？")
    sub("2.你能举出几个在日常生活中利用概率决策的例子吗？")
    sub("3.古典概型有哪些特征？")
    sub("4.由概率的基本性质你还能推出概率的其他性质吗？")
    sub("5.如果两个事件 " + it("A") + " 和 " + it("B") + " 独立，那么 " + it("P") + "("
        + it("AB") + ") 与 " + it("P") + "(" + it("A") + ")，" + it("P") + "(" + it("B")
        + ") 有什么关系？")
    sub("6.重复试验 100 次一定比重复试验 50 次得到的频率更接近概率吗？你有什么办法了解你得到的"
        "频率是否接近概率吗？")
    sub("7.利用随机模拟得到的计算结果是频率还是概率？")

    # ── 复习参考题 10 ──────────────────────────────────────────────────────
    drill("复习参考题 10")
    grp("复习巩固")

    sub("1.在一个盒子中有 3 个球，蓝球、红球、绿球各 1 个，从中随机地取出 1 个球，观察其颜色后"
        "放回，然后再随机取出 1 个球．")
    sub("（1）用适当的符号表示试验的可能结果，写出试验的样本空间；")
    sub("（2）用集合表示“第一次取出的是红球”的事件；")
    sub("（3）用集合表示“两次取出的球颜色相同”的事件．")

    sub("2.如图是一个古典概型的样本空间 Ω 和事件 " + it("A") + " 和 " + it("B") + "，其中 "
        + it("n") + "(Ω)=24，" + it("n") + "(" + it("A") + ")=12，" + it("n") + "("
        + it("B") + ")=8，" + it("n") + "(" + it("A") + "∪" + it("B") + ")=16，那么")
    pic(273, (244, 512, 352, 580), "s10s-p2.png", "（第 2 题）", 190, "10px 0&nbsp;4px")
    sub("（1）" + it("n") + "(" + it("AB") + ")=______，" + it("P") + "(" + it("AB")
        + ")=______，" + it("P") + "(" + it("A") + "∪" + it("B") + ")=______，" + it("P")
        + '(<span class="ovl"><i>A</i></span><span class="ovl"><i>B</i></span>)=______；')
    sub("（2）事件 " + it("A") + " 与 " + it("B") + " 互斥吗？事件 " + it("A") + " 与 "
        + it("B") + " 相互独立吗？")

    sub("3.某个制药厂正在测试一种减肥药的疗效，有 500 名志愿者服用此药，结果如下：")
    out.append('<div class="numgrid" style="text-align:center">')
    stat_tab(["体重变化", "体重减轻", "体重不变", "体重增加"],
             [["人数", "276", "144", "80"]])
    out.append("</div>")
    sub("如果另有一人服用此药，估计下列事件发生的概率：")
    sub("（1）这个人的体重减轻了；")
    sub("（2）这个人的体重不变；")
    sub("（3）这个人的体重增加了．")

    grp("综合运用")
    sub("4.某中学有教职工 130 人，对他们进行年龄状况和受教育程度的调查，其结果如下：")
    stat_tab(["年龄状况", "本科", "研究生", "合计"],
             [["35 岁以下", "50", "35", "85"],
              ["35～50 岁", "20", "13", "33"],
              ["50 岁以上", "10", "2", "12"]])
    sub("从这 130 名教职工中随机地抽取一人，求下列事件的概率：")
    sub("（1）学历为“本科”；")
    sub("（2）35 岁及以上；")
    sub("（3）35 岁以下且学历为“研究生”．")

    sub("5.一个袋子中有 4 个红球，6 个绿球，采用不放回方式从中依次随机地取出 2 个球．")
    sub("（1）求第二次取到红球的概率；")
    sub("（2）求两次取到的球颜色相同的概率；")
    sub("（3）如果是 4 个红球，" + it("n") + " 个绿球，已知取出的 2 个球都是红球的概率为 "
        + _frac_p("1", "6") + "，那么 " + it("n") + " 是多少？")

    sub("6.有 2 个人在一座 7 层大楼的底层进入电梯，假设每一个人自第二层开始在每一层"
        '<span class="nb">离开电梯是等可能的．</span>')
    sub("（1）求这两个人在不同层离开电梯的概率；")
    sub("（2）求这两个人在同一层离开电梯的概率．")

    sub("7.柜子里有 3 双不同的鞋，分别用 " + it("a") + "<sub>1</sub>，" + it("a")
        + "<sub>2</sub>，" + it("b") + "<sub>1</sub>，" + it("b") + "<sub>2</sub>，" + it("c")
        + "<sub>1</sub>，" + it("c") + "<sub>2</sub> 表示 6 只鞋，从中随机地取出 2 只．")
    sub("（1）写出试验的样本空间；")
    sub("（2）求下列事件的概率，并说明它们的关系：")
    sub("① " + it("A") + "=“取出的鞋不成双”；")
    sub("② " + it("B") + "=“取出的鞋都是左脚的”；")
    sub("③ " + it("C") + "=“取出的鞋都是一只脚的”；")
    sub("④ " + it("D") + "=“取出的鞋是一只左脚一只右脚的，但不是一双鞋”．")

    grp("拓广探索")
    sub("8.某高校的入学面试中有 3 道难度相当的题目，李明答对每道题目的概率都是 0.6．若每位"
        "面试者共有三次机会，一旦某次答对抽到的题目，则面试通过，否则就一直抽题到第 3 次为止．"
        "用 " + it("Y") + " 表示答对题目，用 " + it("N") + " 表示没有答对题目，假设对抽到的"
        "不同题目能否答对是独立的．")
    pic(275, (163, 58, 425, 160), "s10s-p8.png", "（第 8 题）", 470, "10px 0&nbsp;4px")
    sub("（1）在下面的树状图中填写样本点，并写出样本空间；")
    sub("（2）求李明第二次答题通过面试的概率；")
    sub("（3）求李明最终通过面试的概率．")

    sub("9.有两个盒子，其中 1 号盒子中有 95 个红球，5 个白球；2 号盒子中有 95 个白球，5 个"
        "红球．现在从两个盒子中任意选择一个，再从中任意摸出一个球．如果摸到的是红球，你认为"
        "选择的是哪个盒子？做出你的推断，并说说你的想法．你认为能否做出完全正确的判断？")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _sum6(blocks):
    """第六章「小结 + 复习参考题 6」（书内页 57–62）。

    - 「一、本章知识结构」与「二、回顾与思考」里的关系框图都是整幅矢量图，按 figure bbox
      一次裁（`s6s-f1.png` 763×773、`s6s-f2.png` 1088×390），不重画、不写图注。
    - 复习参考题 6 共 19 题，含 4 个选择题组（第 2 题的 6 小题、第 13 题的 6 小题）。四选项按
      长短分两种排法：短的走两列两行（`qcol` 47%），长的一行一个；第 2(5) 的 OM、2OM、3OM、
      4OM 四项都很短，一行排完。
    - 第 1 题的判断括号在教材里靠右页边，用 `float:right` 挂到行末，不用 `qcol` 推到版心中间。
    - 第 10、16、19 题的插图按原图裁回原位（`s6s-p10/p16/p19.png`），图注「（第 N 题）」由页面补。
      第 10、16 题的裁切矩形要避开题目外框的青线。
    """
    from PIL import Image

    out = []

    def it(x):
        return "<i>%s</i>" % x

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def h3(name):
        out.append('<p style="font-weight:700;margin:24px 0&nbsp;10px">%s</p>' % name)

    def grp(name):
        out.append('<p style="font-weight:700;margin:20px 0&nbsp;8px">%s</p>' % name)

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    def wof(src, cap_px=690):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(page, rect, name, cap_text=None, cap_px=690, gap="14px 0&nbsp;6px", pad=4, px=None):
        src = _crop(page, rect, name, 3, pad)
        w = wof(src, cap_px) if px is None else px
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材插图"></figure>' % (gap, src, w))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def v2(a, b, sb=None):
        h = '<span class="vec"><i>%s</i><i>%s</i>' % (a, b)
        if sb:
            h += "<sub>%s</sub>" % sb
        return h + "</span>"

    def row(*cells):
        out.append('<p class="sub">%s</p>' % "".join(
            '<span class="qcol">%s</span>' % c for c in cells))

    def one(h):
        out.append('<p class="sub">%s</p>' % h)

    a_, b_, c_, d_ = _vb("a"), _vb("b"), _vb("c"), _vb("d")

    # ── 一、本章知识结构 ───────────────────────────────────────────────────
    h3("一、本章知识结构")
    pic(64, (168, 140, 436, 407), "s6s-f1.png", None, 690, "14px 0&nbsp;4px", 4)

    # ── 二、回顾与思考 ─────────────────────────────────────────────────────
    h3("二、回顾与思考")
    para("向量是刻画现实世界中“既有大小又有方向的量”的数学工具．本章我们类比数及其运算，"
         "学习了向量及其运算，以及向量运算的几何意义，并用向量方法解决了一些几何问题、物理"
         "问题，特别是用向量方法研究了任意三角形的边角关系，得到了正弦定理、余弦定理．其研究"
         "的内容、过程是：向量现实背景、几何背景→向量的概念→向量的运算和运算律→相关知识的"
         "联系→实际应用．")
    para("我们通过分析位移、力、速度等了解了向量的实际背景，引入了向量概念．其中，位移是"
         "向量的最佳现实模型．定义向量概念时，我们首先明确了向量的内涵（大小、方向），并用"
         "有向线段表示向量，然后认识了单位向量、零向量等“特殊”向量，明确了两向量的平行、"
         "相等、共线等“特殊关系”．这里，明确数学对象的内涵及表示是定义一个数学对象的基本"
         "要求．")
    para("向量的运算，是“带方向的量的运算”．这里，如何对方向进行运算是核心问题．用“位移的"
         "合成”很好地解释了“两个方向之和”，以此为背景我们定义了向量加法的三角形法则；而以"
         "“力的合成”为背景定义了向量加法的平行四边形法则．“定义了一种运算就要研究运算律”，"
         "向量加法满足交换律、结合律，而交换律就是“平行四边形的两组对边分别平行且相等”的"
         "向量表达式．")
    para("类比数 " + it("a") + " 的整数倍 " + it("na") + " 是 " + it("n") + " 个 " + a_
         + " 相加的总和，可以把 " + it("n") + " 个 " + a_ + " 相加的总和写为 " + it("na")
         + "．一般地，实数 λ 与向量 " + a_ + " 的乘积 λ" + a_ + " 是一个向量，它所满足的运算律"
         "（1）λ" + a_ + "+μ" + a_ + "=(λ+μ)" + a_ + "，（2）λ(μ" + a_ + ")=(λμ)" + a_
         + "，（3）λ(" + a_ + "+" + b_ + ")=λ" + a_ + "+λ" + b_ + " 与实数乘法的运算律有所"
         "差异．这里有两个特别有用的结论：一是 " + it("k") + "(" + a_ + "+" + b_ + ")="
         + it("k") + a_ + "+" + it("k") + b_ + " 是“相似三角形对应边的比等于相似比”的代数化"
         "形式；二是 λ" + a_ + " 与 " + a_ + " 共线，由此，两个非零向量 " + a_ + "，" + b_
         + " 共线（平行）的充要条件是 " + a_ + "=λ" + b_ + "．其实，联系数轴概念，如果设 "
         + it("e") + " 是与数轴 " + it("Ox") + " 的方向相同的单位向量，数轴上任意一点 "
         + it("P") + " 的坐标为 " + it("x") + "，那么 " + v2("O", "P") + "=" + it("x")
         + it("e") + "；反之也对．")
    para("以物理中力做功为背景，我们定义了两个向量的数量积，并研究了它的运算律，其中分配律"
         "是非常重要的．向量数量积不同于向量的线性运算，因为它的运算结果是数量，不是向量．"
         "向量数量积与距离、夹角等紧密相联，用它可以解决一些涉及距离、夹角的几何问题．")
    para("为了彻底实现几何的代数化，需要进一步研究平面上点的向量表示问题．对于平面 α 上任意"
         "一点 " + it("P") + "，可以利用向量的加法和数乘向量，把平面 α 上的向量 " + v2("O", "P")
         + " 表示为 " + it("k") + "<sub>1</sub>" + a_ + "+" + it("k") + "<sub>2</sub>" + b_
         + "（其中向量 " + a_ + "，" + b_ + " 不共线），从而使它成为可运算的对象．在解决几何"
         "问题时，这种表示发挥了基础性作用，因此我们把它叫做平面向量基本定理．特别地，我们以"
         "｛" + it("i") + "，" + it("j") + "｝为基底，建立了平面直角坐标系 " + it("Oxy")
         + " 中的向量 " + v2("O", "A") + " 与点 " + it("A") + " 的坐标间的一一对应．")
    para("通过本章的学习我们发现，与集合是一种特殊的运算对象类似，向量也是一种不同于实数的"
         "运算对象，而向量运算与实数运算既有差别又有共性．在定义向量的运算法则，探索其相应的"
         "运算律时，我们总是类比数及其运算来发现和提出问题．因此，本章的学习对于提高我们对"
         "数学运算的认识水平，理解数学运算和逻辑推理的关系等，都有很大的帮助．")
    para("用向量方法解决平面几何问题，其特色是仅用向量加法法则（称为“向量回路”）、向量"
         "数乘的意义及其运算律、向量数量积的意义和运算律（特别是相互垂直的向量数量积为 0），"
         "以及平面向量基本定理等 4 条基本法则、定理，与平面几何有大量基本事实、定理比较，"
         "向量法在解决某些几何问题时简捷得多．例如，利用“三角形回路” " + v2("A", "B") + "+"
         + v2("B", "C") + "=" + v2("A", "C") + " 和数量积，我们非常快捷地得到了余弦定理．")
    para("平面向量及其运算与空间向量及其运算紧密联系，与数及其运算也直接相关，在其他学科"
         "（特别是物理）中也有广泛应用．这种联系我们可以用下面的框图表示．")
    pic(66, (100, 84, 490, 227), "s6s-f2.png", None, 690, "16px 0&nbsp;6px", 4)

    para("请你带着下面的问题，复习一下全章的内容吧！")
    sub("1.向量的概念是什么？用有向线段如何表示一个向量？")
    sub("2.你能说说向量的加法、减法、向量的数乘运算、向量的数量积是如何定义的吗？")
    sub("3.运算律是运算的灵魂．你能通过实例，说明向量的加法、向量的数乘运算、向量的数量积"
        "各有哪些运算律吗？这些运算律的几何意义是什么？这些运算律与数的运算律的联系与区别"
        "是什么？")
    sub("4.平面向量基本定理是什么？这个定理的意义是什么？你能说说什么是向量的坐标表示吗？")
    sub("5.你能用向量的坐标表示描述向量共线的条件吗？你能用向量的坐标表示描述向量的长度及"
        "两个向量的夹角吗？")
    sub("6.用向量方法解决平面几何问题要经过哪些步骤？要注意哪些问题？你能通过实例说明如何"
        "选择基底吗？")
    sub("7.你能通过实例，说明向量在物理中的应用吗？")
    sub("8.回顾用向量方法推导正弦定理、余弦定理的过程，你能总结一下其中的思想方法吗？")

    # ── 复习参考题 6 ───────────────────────────────────────────────────────
    drill("复习参考题 6")
    grp("复习巩固")

    sub("1.判断下列命题是否正确（正确的在括号内打“√”，错误的打“×”）．")
    box = '<span style="float:right">（　　）</span>'
    one("（1）" + v2("A", "B") + "+" + v2("B", "A") + "=<b>0</b>．" + box)
    one("（2）" + v2("A", "B") + "+" + v2("B", "C") + "=" + v2("A", "C") + "．" + box)
    one("（3）" + v2("A", "B") + "−" + v2("A", "C") + "=" + v2("B", "C") + "．" + box)
    one("（4）<b>0</b>·" + v2("A", "B") + "=<b>0</b>．" + box)

    sub("2.选择题")
    sub("（1）如果 " + a_ + "，" + b_ + " 是两个单位向量，那么下列四个结论中正确的是（　　）．")
    row("（A）" + a_ + "=" + b_, "（B）" + a_ + "·" + b_ + "=1")
    row("（C）" + a_ + "<sup>2</sup>≠" + b_ + "<sup>2</sup>",
        "（D）|" + a_ + "|<sup>2</sup>=|" + b_ + "|<sup>2</sup>")

    sub("（2）对于任意两个向量 " + a_ + " 和 " + b_ + "，下列命题中正确的是（　　）．")
    one("（A）若 " + a_ + "，" + b_ + " 满足 |" + a_ + "|>|" + b_ + "|，且 " + a_ + " 与 "
        + b_ + " 同向，则 " + a_ + ">" + b_)
    one("（B）|" + a_ + "+" + b_ + "|≤|" + a_ + "|+|" + b_ + "|")
    one("（C）|" + a_ + "·" + b_ + "|≥|" + a_ + "||" + b_ + "|")
    one("（D）|" + a_ + "−" + b_ + "|≤|" + a_ + "|−|" + b_ + "|")

    sub("（3）在四边形 " + it("ABCD") + " 中，若 " + v2("A", "C") + "=" + v2("A", "B") + "+"
        + v2("A", "D") + "，则（　　）．")
    row("（A）四边形 " + it("ABCD") + " 是矩形", "（B）四边形 " + it("ABCD") + " 是菱形")
    row("（C）四边形 " + it("ABCD") + " 是正方形", "（D）四边形 " + it("ABCD") + " 是平行四边形")

    sub("（4）设 " + a_ + " 是非零向量，λ 是非零实数，下列结论中正确的是（　　）．")
    row("（A）" + a_ + " 与 −λ" + a_ + " 的方向相反", "（B）|−λ" + a_ + "|≥|" + a_ + "|")
    row("（C）" + a_ + " 与 λ<sup>2</sup>" + a_ + " 的方向相同",
        "（D）|−λ" + a_ + "|=|λ|" + a_)

    sub("（5）设 " + it("M") + " 是 ▱" + it("ABCD") + " 的对角线的交点，" + it("O")
        + " 为任意一点，则 " + v2("O", "A") + "+" + v2("O", "B") + "+" + v2("O", "C") + "+"
        + v2("O", "D") + "=（　　）．")
    one("（A）" + v2("O", "M") + "　（B）2" + v2("O", "M") + "　（C）3" + v2("O", "M")
        + "　（D）4" + v2("O", "M"))

    e1 = _vb("e") + "<sub>1</sub>"
    e2 = _vb("e") + "<sub>2</sub>"
    sub("（6）在下列各组向量中，可以作为基底的是（　　）．")
    row("（A）" + e1 + "=(0，0)，" + e2 + "=(1，−2)",
        "（B）" + e1 + "=(−1，2)，" + e2 + "=(5，7)")
    row("（C）" + e1 + "=(3，5)，" + e2 + "=(6，10)",
        "（D）" + e1 + "=(2，−3)，" + e2 + "=(" + _frac_p("1", "2") + "，−"
        + _frac_p("3", "4") + ")")

    sub("3.已知六边形 " + it("ABCDEF") + " 为正六边形，且 " + v2("A", "C") + "=" + a_ + "，"
        + v2("B", "D") + "=" + b_ + "，分别用 " + a_ + "，" + b_ + " 表示 "
        + v2("D", "E") + "，" + v2("A", "D") + "，" + v2("B", "C") + "，" + v2("E", "F")
        + "，" + v2("F", "A") + "，" + v2("A", "B") + "，" + v2("C", "E") + "．")

    sub("4.已知平面直角坐标系中，点 " + it("O") + " 为原点，" + it("A") + "(−3，−4)，"
        + it("B") + "(5，−12)．")
    sub("（1）求 " + v2("A", "B") + " 的坐标及 |" + v2("A", "B") + "| 的值；")
    sub("（2）若 " + v2("O", "C") + "=" + v2("O", "A") + "+" + v2("O", "B") + "，"
        + v2("O", "D") + "=" + v2("O", "A") + "−" + v2("O", "B") + "，求 " + v2("O", "C")
        + " 与 " + v2("O", "D") + " 的坐标；")
    sub("（3）求 " + v2("O", "A") + "·" + v2("O", "B") + " 的值．")

    sub("5.已知点 " + it("A") + "(1，1)，" + it("B") + "(−1，0)，" + it("C") + "(0，1)，若 "
        + v2("A", "B") + "=" + v2("C", "D") + "，则点 " + it("D") + " 的坐标是什么？")

    sub("6.已知向量 " + a_ + "=(1，0)，" + b_ + "=(1，1)，" + c_ + "=(−1，0)，求满足 "
        + c_ + "=λ" + a_ + "+μ" + b_ + " 的 λ 和 μ 的值．")

    sub("7.已知△" + it("ABC") + " 的顶点坐标分别为 " + it("A") + "(1，1)，" + it("B")
        + "(4，1)，" + it("C") + "(4，5)，求 cos " + it("A") + "，cos " + it("B")
        + "，cos " + it("C") + " 的值．")

    sub("8.已知向量 " + a_ + "=(1，0)，" + b_ + "=(1，1)．当 λ 为何值时，" + a_ + "+λ"
        + b_ + " 与 " + a_ + " 垂直？")

    sub("9.已知向量 " + a_ + " 与 " + b_ + " 的夹角为 30°，|" + a_ + "|=" + _sq("3") + "，|"
        + b_ + "|=2，求 |" + a_ + "+" + b_ + "|，|" + a_ + "−" + b_ + "| 的值．")

    sub("10.如图，支座 " + it("A") + " 受 " + _vb("F") + "<sub>1</sub>，" + _vb("F")
        + "<sub>2</sub> 两个力的作用，已知 " + _vb("F") + "<sub>1</sub> 与水平线成 θ 角，|"
        + _vb("F") + "<sub>1</sub>|=40 N，" + _vb("F") + "<sub>2</sub> 沿水平方向，|"
        + _vb("F") + "<sub>2</sub>|=70 N，" + _vb("F") + "<sub>1</sub> 与 " + _vb("F")
        + "<sub>2</sub> 的合力 " + _vb("F") + " 的大小为 100 N，求 cos θ 以及 " + _vb("F")
        + " 与 " + _vb("F") + "<sub>2</sub> 的夹角 β 的余弦值．")
    pic(67, (406, 638, 524, 728), "s6s-p10.png", "（第 10 题）", 690, "10px 0&nbsp;4px", 6, 250)

    sub("11.在△" + it("ABC") + " 中，分别根据下列条件解三角形（角度精确到 1′，边长精确到 "
        "0.01 cm）：")
    sub("（1）" + it("a") + "=12 cm，" + it("b") + "=5 cm，" + it("A") + "=120°；")
    sub("（2）" + it("a") + "=6 cm，" + it("b") + "=8 cm，" + it("A") + "=30°；")
    sub("（3）" + it("a") + "=7 cm，" + it("b") + "=23 cm，" + it("C") + "=130°；")
    sub("（4）" + it("a") + "=2 cm，" + it("b") + "=3 cm，" + it("c") + "=4 cm．")

    sub("12.海中有一座小岛，周围 3 n mile 内有暗礁．一艘海轮由西向东航行，望见该岛在北偏东 "
        "75°；海轮航行 8 n mile 以后，望见该岛在北偏东 55°．如果这艘海轮不改变航向继续前进，"
        "有没有触礁的危险？")

    grp("综合运用")
    sub("13.选择题")
    sub("（1）已知 " + a_ + "，" + b_ + " 是不共线的向量，且 " + v2("A", "B") + "=" + a_
        + "+5" + b_ + "，" + v2("B", "C") + "=−2" + a_ + "+8" + b_ + "，" + v2("C", "D")
        + "=3(" + a_ + "−" + b_ + ")，则（　　）．")
    row("（A）" + it("A") + "，" + it("B") + "，" + it("D") + " 三点共线",
        "（B）" + it("A") + "，" + it("B") + "，" + it("C") + " 三点共线")
    row("（C）" + it("B") + "，" + it("C") + "，" + it("D") + " 三点共线",
        "（D）" + it("A") + "，" + it("C") + "，" + it("D") + " 三点共线")

    sub("（2）已知正方形 " + it("ABCD") + " 的边长为 1，" + v2("A", "B") + "=" + a_ + "，"
        + v2("B", "C") + "=" + b_ + "，" + v2("A", "C") + "=" + c_ + "，则 |" + a_ + "+"
        + b_ + "+" + c_ + "|=（　　）．")
    one("（A）0　（B）3　（C）" + _sq("2") + "　（D）2" + _sq("2"))

    sub("（3）已知 " + v2("O", "A") + "=" + a_ + "，" + v2("O", "B") + "=" + b_ + "，"
        + v2("O", "C") + "=" + c_ + "，" + v2("O", "D") + "=" + d_ + "，且四边形 " + it("ABCD")
        + " 为平行四边形，则（　　）．")
    row("（A）" + a_ + "+" + b_ + "+" + c_ + "+" + d_ + "=<b>0</b>",
        "（B）" + a_ + "−" + b_ + "+" + c_ + "−" + d_ + "=<b>0</b>")
    row("（C）" + a_ + "+" + b_ + "−" + c_ + "−" + d_ + "=<b>0</b>",
        "（D）" + a_ + "−" + b_ + "−" + c_ + "+" + d_ + "=<b>0</b>")

    sub("（4）若 " + e1 + "，" + e2 + " 是夹角为 60° 的两个单位向量，则 " + a_ + "=2" + e1
        + "+" + e2 + " 与 " + b_ + "=−3" + e1 + "+2" + e2 + " 的夹角为（　　）．")
    one("（A）30°　（B）60°　（C）120°　（D）150°")

    sub("（5）已知等边三角形 " + it("ABC") + " 的边长为 1，" + v2("B", "C") + "=" + a_ + "，"
        + v2("C", "A") + "=" + b_ + "，" + v2("A", "B") + "=" + c_ + "，那么 " + a_ + "·"
        + b_ + "+" + b_ + "·" + c_ + "+" + c_ + "·" + a_ + "=（　　）．")
    row("（A）3", "（B）−3", "（C）" + _frac("3", "2"), "（D）−" + _frac("3", "2"))

    sub("（6）若向量 " + a_ + "，" + b_ + "，" + c_ + " 两两的夹角相等，且 |" + a_ + "|=1，|"
        + b_ + "|=1，|" + c_ + "|=3，则 |" + a_ + "+" + b_ + "+" + c_ + "|=（　　）．")
    row("（A）2", "（B）5", "（C）2 或 5", "（D）" + _sq("2") + " 或 " + _sq("5"))

    sub("14.已知 " + a_ + "，" + b_ + "，" + c_ + "，" + d_ + " 为非零向量，证明下列结论，并"
        "解释其几何意义．")
    sub("（1）" + a_ + "⊥" + b_ + "⇔|" + a_ + "+" + b_ + "|=|" + a_ + "−" + b_ + "|；")
    sub("（2）若 " + a_ + "+" + b_ + "=" + c_ + "，" + a_ + "−" + b_ + "=" + d_ + "，则 |"
        + a_ + "|=|" + b_ + "|⇔" + c_ + "⊥" + d_ + "．")

    P1 = it("P") + "<sub>1</sub>"
    P2 = it("P") + "<sub>2</sub>"
    P3 = it("P") + "<sub>3</sub>"
    OP1 = v2("O", "P", "1")
    OP2 = v2("O", "P", "2")
    OP3 = v2("O", "P", "3")
    sub("15.已知△" + P1 + P2 + P3 + "，向量 " + OP1 + "，" + OP2 + "，" + OP3 + " 满足条件 "
        + OP1 + "+" + OP2 + "+" + OP3 + "=<b>0</b>，|" + OP1 + "|=|" + OP2 + "|=|" + OP3
        + "|．求证：△" + P1 + P2 + P3 + " 是等边三角形．")

    sub("16.如图，已知 " + v2("O", "A") + "=" + a_ + "，" + v2("O", "B") + "=" + b_
        + "，任意点 " + it("M") + " 关于点 " + it("A") + " 的对称点为 " + it("S") + "，点 "
        + it("S") + " 关于点 " + it("B") + " 的对称点为 " + it("N") + "，用 " + a_ + "，"
        + b_ + " 表示向量 " + v2("M", "N") + "．（本题可以运用信息技术发现规律）")
    pic(68, (442, 596, 521, 756), "s6s-p16.png", "（第 16 题）", 690, "10px 0&nbsp;4px", 6, 155)

    sub("17.一个人骑自行车由 " + it("A") + " 地出发向东骑行了 9 km 到达 " + it("B")
        + " 地，然后由 " + it("B") + " 地向南偏东 30° 方向骑行了 6 km 到达 " + it("C")
        + " 地，再从 " + it("C") + " 地向北偏东 30° 骑行了 16 km 到达 " + it("D") + " 地，求"
        "这个人由 " + it("A") + " 地到 " + it("D") + " 地的位移（角度精确到 1°）．")

    grp("拓广探索")
    sub("18.设计一种借助两个观察点 " + it("C") + "，" + it("D") + "（其中 " + it("C") + "，"
        + it("D") + " 之间的距离是 " + it("d") + "）测量航船的航向与速度的方法．")

    sub("19.如图，直线 " + it("l") + " 与△" + it("ABC") + " 的边 " + it("AB") + "，"
        + it("AC") + " 分别相交于点 " + it("D") + "，" + it("E") + "．设 " + it("AB")
        + "=" + c_ + "，" + it("BC") + "=" + a_ + "，" + it("CA") + "=" + b_ + "，∠"
        + it("ADE") + "=θ，请用向量方法探究 θ 与△" + it("ABC") + " 的边和角之间的等量关系．")
    pic(69, (398, 108, 520, 248), "s6s-p19.png", "（第 19 题）", 690, "10px 0&nbsp;8px", 6, 250)

    return [{"kind": "raw", "html": "\n".join(out)}]


def _sum9(blocks):
    """第九章「小结 + 复习参考题 9」（书内页 229–233）。

    - 「一、本章知识结构」是整幅统计流程图，按 figure bbox 一次裁、不写图注。
    - 复习参考题 9 的第 8/9/10/11 题各带一长串样本数据。文本层里这些数字是全角字符、
      列间空格只在首行保留，逐字重排既易错也排不齐，故按行 bbox 并集裁原页数据块（保真）。
      第 11 题的 200 个数据跨 p232–p233，按页裁两段上下紧贴（教材本身跨页断开）。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def h3(name):
        out.append('<p style="font-weight:700;margin:24px 0&nbsp;10px">%s</p>' % name)

    def grp(name):
        out.append('<p style="font-weight:700;margin:20px 0&nbsp;8px">%s</p>' % name)

    def wof(src, cap_px=700):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def pic(page, rect, name, cap_px=700, gap="12px 0&nbsp;14px", pad=6):
        src = _crop(page, rect, name, 3, pad)
        out.append('<figure class="fig" style="margin:%s"><img src="%s" style="width:%dpx"'
                   ' alt="教材数据"></figure>' % (gap, src, wof(src, cap_px)))
        return src

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    # ── 一、本章知识结构 ───────────────────────────────────────────────────
    h3("一、本章知识结构")
    pic(229, (74.7, 146.1, 509.6, 512.0), "s9sum-1.png", 690, "14px 0&nbsp;6px", 6)

    # ── 二、回顾与思考 ─────────────────────────────────────────────────────
    h3("二、回顾与思考")
    para("统计是研究数据的学问，所以学习统计的首要任务是掌握获取数据的方法．")
    para("为此，本章我们首先通过实例学习了简单随机抽样、分层随机抽样等常用的抽样方法，并在简单的"
         "实际情境中，讨论了如何根据实际问题的特点设计抽样方法．接着，我们学习了根据实际问题的特点，"
         "选择恰当的统计图表对数据进行可视化描述的方法，从中我们看到，合理使用统计图表对于从数据中"
         "获取信息是非常重要的．在此基础上，我们研究了用样本估计总体的取值规律、百分位数、集中趋势"
         "参数（平均数、中位数、众数）和离散程度参数（标准差、方差、极差）等问题，了解了百分位数、"
         "集中趋势参数、离散程度参数的统计含义．")
    para("这个学习过程实际上反映了用统计方法解决实际问题的基本过程．")
    para("用统计的知识解决实际问题，首先要明确面临的是一个怎样的统计问题，这时常常需要先搞清楚"
         "问题的背景知识，才能提出有意义的统计问题．在抽样调查中，最核心的问题是样本的代表性．"
         "一般来说，增加样本量有利于提高样本的代表性，但样本量增加会导致调查成本增加，因此需要"
         "根据实际问题来确定合适的样本量．对一个具体的统计问题，总体的取值规律、百分位数、集中"
         "趋势参数、离散程度参数等都是确定的，但具体是什么却是未知的，我们可以通过样本去估计．"
         "因为样本具有随机性，所以样本的取值规律、百分位数、集中趋势参数、离散程度参数等都有"
         "随机性．因此，由样本估计总体时，所作出的统计推断结果具有或然性，这是运用统计结果解释"
         "实际问题时需要注意的．")
    para("在用统计方法解决实际问题时，要尽可能运用计算工具来处理数据．实际上，学会使用统计软件"
         "作统计图表、计算样本平均数、样本方差等特征值，不仅能避免烦琐的运算，而且有利于我们"
         "积累数据分析的经验，更好地体会统计思想，某种意义上也是现代社会一个公民应具备的基本素养．")
    para("请你带着下面的问题，复习一下全章的内容吧．")
    sub("1.你能从自己的学习、生活中提出一些统计问题吗？为什么你认为研究这些问题是有意义的？")
    sub("2.简单随机抽样和分层随机抽样有什么联系与区别？它们各自的特点和适用范围是什么？在分层"
        "随机抽样中，分层的目的是什么？")
    sub("3.请你举例说明：")
    sub("（1）用频率分布表或频率分布直方图刻画数据的取值规律时，从中可以获得哪些信息？")
    sub("（2）百分位数可以告诉我们什么信息？")
    sub("（3）用平均数和中位数、众数刻画数据的集中趋势时，它们各自的特点是什么？")
    sub("（4）用方差和标准差、极差刻画数据的离散程度时，它们各有什么特点？")
    sub("4.在某次考试中，如果已知每班同学数学成绩的平均数、方差以及班级人数，由此你能计算出"
        "全年级同学数学成绩的平均数和方差吗？")
    sub("5.为什么说用样本估计总体时所作出的统计推断结果具有或然性？你能举例说明吗？")

    # ── 复习参考题 9 ───────────────────────────────────────────────────────
    drill("复习参考题 9")
    grp("复习巩固")

    sub("1.为了了解某地参加计算机水平测试的 5000 名学生的成绩，从中抽取了 200 名学生进行调查"
        "分析．在这个问题中，被抽取的 200 名学生是（　　）．")
    out.append('<p class="sub"><span class="qcol">（A）总体</span>'
               '<span class="qcol">（B）个体</span></p>')
    out.append('<p class="sub"><span class="qcol">（C）样本</span>'
               '<span class="qcol">（D）样本量</span></p>')

    sub("2.四名同学各掷骰子 5 次，分别记录每次骰子出现的点数．根据四名同学的统计结果，可以判断出"
        "一定没有出现点数 6 的是（　　）．")
    out.append('<p class="sub"><span class="qcol">（A）平均数为 3，中位数为 2</span>'
               '<span class="qcol">（B）中位数为 3，众数为 2</span></p>')
    out.append('<p class="sub"><span class="qcol">（C）平均数为 2，方差为 2.4</span>'
               '<span class="qcol">（D）中位数为 3，方差为 2.8</span></p>')

    sub("3.如果一组数据的中位数比平均数小很多，下面哪种叙述一定是错误的？为什么？")
    sub("（1）数据中可能有异常值；")
    sub("（2）这组数据是近似对称的；")
    sub("（3）数据中可能有极端大的值；")
    sub("（4）数据中众数可能和中位数相同．")

    sub("4.（1）在已分组的若干数据中，每组的频数是指<span class=\"nb\">＿＿＿＿</span>，每组的"
        "频率是指<span class=\"nb\">＿＿＿＿</span>．")
    sub(f"（2）一个公司共有{it('N')}名员工，下设一些部门，要采用样本量比例分配的分层随机抽样方法"
        f"从全体员工中抽取样本量为{it('n')}的样本．如果某部门有{it('m')}名员工，那么从该部门抽取的"
        "员工人数是<span class=\"nb\">＿＿＿＿</span>．")

    sub("5.一家著名的全国性连锁服装店进行了一项关于当年秋季服装流行色的民意调查．调查者通过向顾客"
        "发放饮料，并让顾客通过挑选饮料杯上印着的颜色来对自己喜欢的服装颜色“投票”．根据这次调查"
        "结果，在某大城市 A，服装颜色的众数是红色，而当年全国服装协会发布的调查结果是咖啡色．")
    sub("（1）服装店的调查结果是否代表 A 城市的人的看法？")
    sub("（2）你认为这两种调查的差异是由什么引起的？")

    grp("综合运用")
    sub("6.从一本英语书中随机抽取 100 个句子，数出每个句子中的单词数，作出这 100 个数据的频率"
        "分布表，由此你可以作出什么估计？")

    sub("7.在一个文艺比赛中，12 名专业人士和 12 名观众代表各组成一个评委小组，给参赛选手打分．"
        "下面是两组评委对同一名选手的打分：")
    out.append('<div class="numgrid"><p>小组 A　42　45　48　46　52　47　49　55　42　51　47　45</p>'
               '<p>小组 B　55　36　70　66　75　49　46　68　42　62　58　47</p></div>')
    sub("（1）选择一个可以度量每一组评委打分相似性的量，并对每组评委的打分计算度量值．")
    sub("（2）你能据此判断小组 A 与小组 B 中哪一个更像是由专业人士组成的吗？")

    sub("8.一名学生通过计步仪器，记录了自己 100 天每天走的步数，数据如下：")
    pic(232, (97.1, 70.4, 495.7, 266.6), "s9sum-q8.png", 690, "8px 0&nbsp;12px", 4)
    sub("（1）画出这组数据的频率分布直方图，并分析数据的分布特点；")
    sub("（2）计算这组数据的平均数、中位数和标准差，并根据这些数值描述这名学生的运动情况．")

    sub("9.一家水果店的店长为了解本店苹果的日销售情况，记录了过去 30 天苹果的日销售量（单位：kg），"
        "结果如下：")
    pic(232, (204.7, 334.4, 424.3, 399.1), "s9sum-q9.png", 420, "8px 0&nbsp;12px", 4)
    sub("（1）请计算该水果店过去 30 天苹果日销售量的中位数、平均数、极差和标准差．")
    sub("（2）一次进货太多，水果会变得不新鲜；进货太少，又不能满足顾客的需求．店长希望每天的苹果"
        "尽量新鲜，又能 80% 地满足顾客的需求（在 100 天中，大约有 80 天可以满足顾客的需求）．"
        "请问，每天应该进多少千克苹果？")

    sub("10.一家保险公司决定对推销员实行目标管理，即给推销员确定一个具体的销售目标．确定的销售"
        "目标是否合适，直接影响到公司的经济效益．如果目标定得过高，多数推销员完不成任务，会使"
        "推销员失去信心；如果目标定得太低，将不利于挖掘推销员的工作潜力．下面一组数据是部分推销员"
        "的月销售额（单位：万元）：")
    pic(232, (102.3, 541.8, 471.3, 662.6), "s9sum-q10.png", 640, "8px 0&nbsp;6px", 4)
    sub("请根据这组样本数据提出使 65% 的职工能够完成销售指标的建议．")

    sub("11.为了解某市家庭用电量的情况，该市统计局调查了 200 户居民去年一年的月均用电量"
        "（单位：kW·h），数据从小到大排序如下：")
    pic(232, (102.2, 711.5, 507.9, 775.7), "s9sum-q11a.png", 690, "8px 0&nbsp;0", 4)
    pic(233, (110.2, 51.5, 502.7, 267.2), "s9sum-q11b.png", 686, "0&nbsp;0&nbsp;12px", 4)
    sub("为了既满足居民的基本用电需求，又提高能源的利用效率，市政府计划采用阶梯电价，使 75% 的"
        "居民缴费在第一档，20% 的居民缴费在第二档，其余 5% 的居民缴费在第三档．请确定各档的范围．")

    grp("拓广探索")
    sub("12.要了解全校学生的体重情况，请你设计一个调查方案，并实施调查，完成一份统计调查分析报告．")

    return [{"kind": "raw", "html": "\n".join(out)}]


def _sum8(blocks):
    """第八章「小结 + 复习参考题 8」（书内页 174–178）。

    - 「一、本章知识结构」整幅框图是两段位图（上：空间几何体/点线面关系，下：平行垂直的转化），
      按两段裁、上下叠放，不写图注。
    - 「二、回顾与思考」的第四段（直观感知、操作确认…）在 PDF 文本层断在「…发现数学命题，」，
      后半段「再通过逻辑推理证明命题…是非常重要的．」按原页字形手打补全。
    - 复习参考题 8 第 1 题是一张五列空表（多面体 / V / E / F / V+F−E），用 HTML 表格还原。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def h3(name):
        out.append('<p style="font-weight:700;margin:24px 0&nbsp;10px">%s</p>' % name)

    def crop(page, x0, y0, x1, y1, name, pad=4):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def fig(page, x0, y0, x1, y1, name, cap_text, cap_px=520, pad=8):
        src = crop(page, x0, y0, x1, y1, name, pad)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    # ── 一、本章知识结构 ───────────────────────────────────────────────────
    h3("一、本章知识结构")
    fig(174, 100, 138, 505, 378, "s8sum-1.png", "", 620, 6)
    fig(174, 112, 378, 472, 494, "s8sum-2.png", "", 620, 4)

    # ── 二、回顾与思考 ─────────────────────────────────────────────────────
    h3("二、回顾与思考")
    para("立体几何是研究现实世界中物体的形状、大小与位置关系的数学分支．在本章，我们从对空间几何体的"
         "整体观察入手，通过认识柱、锥、台、球等基本立体图形的组成元素及其相互关系，认识了这些图形的"
         "几何结构特征，学习了它们在平面上的直观图表示以及它们的表面积和体积的计算．然后以组成立体"
         "图形的基本元素——点、直线、平面为对象，在研究平面基本性质的基础上，认识了空间点、直线、"
         "平面的位置关系，重点研究了直线、平面的平行和垂直这两种特殊的位置关系．")
    para("直观感知、操作确认、推理论证、度量计算是我们认识和探索空间图形、研究它们性质的重要手段．"
         "通过对实物模型的直观感知和操作，我们认识了空间几何体的结构特征，进一步掌握了在平面上表示"
         "空间图形的方法，了解了它们的表面积和体积的计算．通过对图形的直观想象，我们认识了刻画平面"
         "性质的三个基本事实．在给出直线、平面平行（垂直）的定义（即给出了这种位置关系的一个充要"
         "条件）后，通过探究直线、平面平行（垂直）的充分条件，我们得到了相应位置关系的判定定理；"
         "通过探究直线、平面平行（垂直）的必要条件，我们得到了相应位置关系的性质定理，并进行了"
         "证明．在这一过程中，我们可以充分感受到，通过直观想象、类比、归纳等发现数学命题，再通过"
         "逻辑推理证明命题，进而获得数学定理，这是研究数学对象的“基本之道”．其中，我们应特别注意"
         "学习，在明确研究对象或问题的基础上，如何通过归纳、类比等发现数学规律、提出数学猜想的方法，"
         "这对提升我们的创新思维水平是非常重要的．")
    para(f"空间图形问题经常转化为平面图形问题，这是解决空间图形问题的重要思想方法．简单地说，就是要把"
         f"相关的点、直线（段）转化到同一个平面上，而转化的基本依据就是四个基本事实．例如，探究直线与"
         f"平面平行的性质，就是在直线{it('a')}平行于平面α的条件下，探究直线{it('a')}、平面α与空间中"
         f"其他直线、平面的位置关系，利用基本事实可以发现，过{it('a')}的平面β与α的交线与{it('a')}"
         f"平行，而且这些交线相互平行．")
    para("在研究直线、平面的位置关系时，由简单到复杂、由易到难是研究的一般思路．我们利用直线与直线的"
         "位置关系，研究直线与平面的位置关系，利用直线与平面的位置关系研究平面与平面的位置关系．"
         "反过来，由平面与平面的位置关系可进一步掌握直线与平面的位置关系，由直线与平面、平面与平面的"
         "位置关系又可进一步确定直线与直线的位置关系．这种方法，是我们研究与解决空间直线、平面位置"
         "关系的重要方法．")
    para("请你带着下面的问题，复习一下全章的内容吧！")
    sub("1.我们是从哪些角度入手研究基本几何体的结构特征的？你能用基本几何体的结构特征解释身边物体的"
        "结构吗？请举例说明．")
    sub("2.对于空间几何体，可以有不同的分类．你能选择不同的分类标准对柱、锥、台、球等空间几何体进行"
        "分类吗？请举例说明．")
    sub("3.利用斜二测画法可以画出空间几何体的直观图．你能结合实例说出用斜二测画法画空间几何体的直观图"
        "的基本步骤吗？")
    sub("4.如何计算柱、锥、台、球的表面积和体积？你能说出柱、锥、台的体积公式之间的联系吗？")
    sub("5.刻画平面的三个基本事实是立体几何公理体系的基石，是研究空间图形、进行逻辑推理的基础．"
        "实际上，三个基本事实刻画了平面的“平”、平面的“无限延展”．你能归纳一下刻画的方法吗？")
    sub("6.在直线、平面的位置关系中，“平行”和“垂直”是最重要的．")
    sub("（1）在研究这些位置关系的判定时，我们采用了哪些思想方法？以直线与平面垂直为例，总结一下"
        "研究判定的内容、过程和方法．")
    sub("（2）研究这些位置关系的性质，实际上就是要研究什么问题？以两个平面相互垂直为例，总结一下"
        "研究性质的内容、过程和方法．")

    # ── 复习参考题 8 ───────────────────────────────────────────────────────
    drill("复习参考题 8")
    out.append('<p style="font-weight:700;margin:20px 0&nbsp;8px">复习巩固</p>')

    sub("1.从多面体角度去考察棱柱、棱锥、棱台，填写下列表格：")
    out.append(
        '<table class="ntab mtx"><thead><tr><th>多面体</th><th>顶点数 ' + it("V") +
        '</th><th>棱数 ' + it("E") + '</th><th>面数 ' + it("F") + '</th><th>' + it("V") + "+"
        + it("F") + "−" + it("E") + '</th></tr></thead><tbody>'
        '<tr><td>' + it("n") + '棱柱</td><td></td><td></td><td></td><td></td></tr>'
        '<tr><td>' + it("n") + '棱锥</td><td></td><td></td><td></td><td></td></tr>'
        '<tr><td>' + it("n") + '棱台</td><td></td><td></td><td></td><td></td></tr>'
        '</tbody></table>')

    sub(f"2.在直四棱柱{it('ABCD-A₁B₁C₁D₁')}中，{it('AB')}∥{it('CD')}，∠{it('DAB')}=90°，"
        f"{it('AB')}=2，{it('CD')}=1，{it('AD')}=3，{it('AA₁')}=4．")
    sub(f"（1）画出四棱柱{it('ABCD-A₁B₁C₁D₁')}的直观图；")
    sub(f"（2）将四棱柱{it('ABCD-A₁B₁C₁D₁')}补成一个长方体，并说出补上的几何体的名称．")

    sub("3.填空题")
    sub(f"（1）正方体的棱长扩大到原来的{it('n')}倍，则其表面积扩大到原来的"
        f"<span class=\"nb\">＿＿＿＿</span>倍，体积扩大到原来的<span class=\"nb\">＿＿＿＿</span>倍；")
    sub(f"（2）球的半径扩大到原来的{it('n')}倍，则其表面积扩大到原来的"
        f"<span class=\"nb\">＿＿＿＿</span>倍，体积扩大到原来的<span class=\"nb\">＿＿＿＿</span>倍．")

    sub(f"4.如图，一块边长为10 cm的正方形铁片上有四块阴影部分．将这些阴影部分裁下来，然后用余下的"
        f"四个全等的等腰三角形加工成一个正四棱锥形容器，把容器的容积{it('V')}（单位：cm³）表示为"
        f"{it('x')}（单位：cm）的函数．")
    fig(176, 430, 630, 530, 733, "s8sum-q4.png", "（第 4 题）", 230)

    sub("5.三个平面可将空间分成几部分？请分情况说明．")

    sub(f"6.已知α，β，γ是三个平面，且α∩β={it('a')}，α∩γ={it('b')}，β∩γ={it('c')}．")
    sub(f"（1）若{it('a')}∩{it('b')}={it('O')}，求证：{it('a')}，{it('b')}，{it('c')}三线共点．")
    sub(f"（2）若{it('a')}∥{it('b')}，则{it('a')}与{it('c')}，{it('b')}与{it('c')}有什么关系？"
        f"为什么？")

    sub(f"7.如图，四边形{it('A′B′C′D′')}是{it('ABCD')}在平面α上的投影"
        f"（{it('AA′')}∥{it('BB′')}∥{it('CC′')}∥{it('DD′')}），求证：四边形{it('A′B′C′D′')}"
        f"是平行四边形．")
    fig(177, 136, 148, 290, 258, "s8sum-q7.png", "（第 7 题）", 300)

    sub(f"8.如图，一块正方体形木料的上底面有一点{it('E')}．若经过点{it('E')}在上底面上画一条直线"
        f"与{it('CE')}垂直，则应该怎样画？")
    fig(177, 346, 144, 459, 252, "s8sum-q8.png", "（第 8 题）", 280)

    sub(f"9.如图，在三棱锥{it('P-ABC')}中，{it('PC')}⊥底面{it('ABC')}，{it('AB')}⊥{it('BC')}，"
        f"{it('D')}，{it('E')}分别是{it('AB')}，{it('PB')}的中点．求证：")
    fig(177, 429, 274, 520, 371, "s8sum-q9.png", "（第 9 题）", 230)
    sub(f"（1）{it('DE')}∥平面{it('PAC')}；")
    sub(f"（2）{it('AB')}⊥{it('PB')}．")

    sub(f"10.如图，在边长为2的正方形{it('ABCD')}中，点{it('E')}是{it('AB')}的中点，点{it('F')}是"
        f"{it('BC')}的中点，将△{it('AED')}，△{it('BEF')}，△{it('DCF')}分别沿{it('DE')}，"
        f"{it('EF')}，{it('DF')}折起，使{it('A')}，{it('B')}，{it('C')}三点重合于点{it('A′')}．")
    fig(177, 175, 514, 418, 613, "s8sum-q10.png", "（第 10 题）", 520)
    sub(f"（1）求证{it('A′D')}⊥{it('EF')}；")
    sub(f"（2）求三棱锥{it('A′-EFD')}的体积．")

    sub(f"11.如图，在四面体{it('A-BCD')}中，{it('M')}是{it('AD')}的中点，{it('P')}是{it('BM')}"
        f"的中点，点{it('Q')}在线段{it('AC')}上，且{it('AQ')}=3{it('QC')}．求证："
        f"{it('PQ')}∥平面{it('BCD')}．")
    fig(178, 169, 44, 279, 162, "s8sum-q11.png", "（第 11 题）", 260)

    sub(f"12.如图，在正方体{it('ABCD-A₁B₁C₁D₁')}中，求证：")
    fig(178, 334, 51, 446, 162, "s8sum-q12.png", "（第 12 题）", 260)
    sub(f"（1）{it('B₁D')}⊥平面{it('A₁BC₁')}；")
    sub(f"（2）{it('B₁D')}与平面{it('A₁BC₁')}的交点{it('H')}是△{it('A₁C₁B')}的重心．")

    sub(f"13.如图，在三棱锥{it('P-ABC')}中，∠{it('ACB')}=90°，{it('PA')}⊥底面{it('ABC')}．")
    fig(178, 172, 302, 286, 412, "s8sum-q13.png", "（第 13 题）", 260)
    sub(f"（1）求证：平面{it('PAC')}⊥平面{it('PBC')}；")
    sub(f"（2）若{it('AC')}={it('BC')}={it('PA')}，{it('M')}是{it('PB')}的中点，求{it('AM')}"
        f"与平面{it('PBC')}所成角的正切值．")

    sub(f"14.如图，在四棱锥{it('P-ABCD')}中，底面{it('ABCD')}为正方形，侧面{it('PAD')}是正三角形，"
        f"侧面{it('PAD')}⊥底面{it('ABCD')}，{it('M')}是{it('PD')}的中点．")
    fig(178, 342, 324, 443, 412, "s8sum-q14.png", "（第 14 题）", 230)
    sub(f"（1）求证：{it('AM')}⊥平面{it('PCD')}；")
    sub(f"（2）求侧面{it('PBC')}与底面{it('ABCD')}所成二面角的余弦值．")

    sub(f"15.从直线{it('a')}，{it('b')}和平面ω这三个空间元素中任取两个，若已知它们与第三个元素"
        f"有平行或垂直关系，则所取的两个元素是否也有平行或垂直关系？你能得到哪些结论？写出一些"
        f"你认为重要的．如果三个元素分别是直线{it('m')}、平面α和β，你能得到哪些结论？")

    sub(f"16.已知{it('m')}，{it('n')}为异面直线，{it('m')}⊥平面α，{it('n')}⊥平面β．若直线"
        f"{it('l')}满足{it('l')}⊥{it('m')}，{it('l')}⊥{it('n')}，{it('l')}⊄α，{it('l')}⊄β，"
        f"则（　　）．")
    sub(f"（A）α∥β，{it('l')}∥α　　（B）α与β相交，且交线平行于{it('l')}")
    sub(f"（C）α⊥β，{it('l')}⊥β　　（D）α与β相交，且交线垂直于{it('l')}")

    return [{"kind": "raw", "html": "\n".join(out)}]



# -*- coding: utf-8 -*-
# ---------------------------------------------------------------- 4.1 指数

def _rt(i, x):
    """n 次根式：根指数压成小字贴在 √ 左上，被开方数压在上划线内（教材是 ∛ 那种排法）。
    平方根没有根指数，`i` 传空串。"""
    if not i:
        return '√<span class="sq">%s</span>' % x
    return '<sup class="ri">%s</sup>√<span class="sq">%s</span>' % (i, x)


def _pe(base, m, n=""):
    """分数指数幂：base 右上角竖排 m/n。文本层会把它抽成 a<sup>m</sup><sup>n</sup> 的平排，
    这里按教材排成上下两层、中间一条细线；`n` 传空串是「整数或单行指数」（不画那条线）。"""
    if not n:
        return '<span class="nb">%s<sup class="px">%s</sup></span>' % (base, m)
    return ('<span class="nb">%s<span class="pe"><span class="frac"><span class="fn">%s</span>'
            '<span class="fd">%s</span></span></span></span>' % (base, m, n))


def _reshape_41(blocks):
    """4.1 指数（书内页 104–110）：整节手写。

    这一节的坏法全在根式与分数指数幂上：
    - 文本层把 ⁿ√a 抽成「<sup>n</sup>√a」，把 a^(m/n) 抽成「a<sup>m</sup><sup>n</sup>」，
      而且 ⁵√32 会抽成「√<sup>5</sup>32」（根指数跑到被开方数后面），例 1 到例 4 一共
      七十多处。全部走 `_rt` / `_pe` 重排，不靠正则收拾碎片。
    - 例 1（4）与 p112 探究框里两个分段式被抽成一串「{a-b，a≥b，{b-a，a<b．」，按分段式重排。
    - 表 4.1-1 在抽取里只剩「1.41.5」这种两列糊在一起的碎片，五列全部按原页重排。
    - 图 4.1-1（数轴）与两个小节标题按原页裁图，标题字是方正书版字，文本层取不回来。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def two(a, b):
        raw('<p class="sub q12"><span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b))

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(kind, label, h):
        raw('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>' % (kind, label, h))

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">例 %s</span><span class="stem">%s</span></p></div>'
            % (no, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def solx(h):
        raw('<p class="sol">%s</p>' % h)

    def drill(name):
        raw('<div class="drill"><h2>%s</h2></div>' % name)

    def grp(name):
        raw('<p class="grp">%s</p>' % name)

    def lawbox(rows):
        raw('<div class="lawbox">%s</div>' % "".join("<p>%s</p>" % r for r in rows))

    Ns = '<i>N</i><sup>*</sup>'          # N*
    Q = '<i>Q</i>'
    R = '<i>R</i>'

    # ------------------------------------------------ 书内页 104（1-based 111）
    para("为了研究指数函数，我们需要把指数的范围拓展到全体实数．")
    para("初中已经学过整数指数幂．在学习幂函数时，我们把正方形场地的边长<i>c</i>关于面积<i>S</i>的函数"
         "<i>c</i>=%s记作<i>c</i>=%s．像<i>S</i>%s这样以分数为指数的幂，其意义是什么呢？"
         "下面从已知的平方根、立方根的意义入手展开研究．"
         % (_rt("", "<i>S</i>"), _pe("<i>S</i>", "1", "2"), _pe("", "1", "2")))

    raw(_h2crop(111, (53.5, 301.0, 246.5, 333.5), "h2-p111-4_1_1.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    para("我们知道：")
    para("如果<i>x</i><sup>2</sup>=<i>a</i>，那么<i>x</i>叫做<i>a</i>的平方根．例如，±2 就是 4 的平方根．")
    para("如果<i>x</i><sup>3</sup>=<i>a</i>，那么<i>x</i>叫做<i>a</i>的立方根．例如，2 就是 8 的立方根．")
    para("类似地，由于(±2)<sup>4</sup>=16，我们把 ±2 叫做 16 的 4 次方根；由于 2<sup>5</sup>=32，"
         "2 叫做 32 的 5 次方根．")
    para("一般地，如果<i>x</i><sup><i>n</i></sup>=<i>a</i>，那么<i>x</i>叫做<i>a</i>的<i>n</i>次方根，"
         "其中<i>n</i>&gt;1，且<i>n</i>∈%s．" % Ns)
    para("当<i>n</i>是奇数时，正数的<i>n</i>次方根是一个正数，负数的<i>n</i>次方根是一个负数．"
         "这时，<i>a</i>的<i>n</i>次方根用符号%s表示．例如，%s=2，%s=-2，%s=%s．"
         % (_rt("<i>n</i>", "<i>a</i>"), _rt("5", "32"), _rt("5", "-32"),
            _rt("6", "(<i>a</i><sup>3</sup>)<sup>3</sup>"), _pe("<i>a</i>", "3×3", "6")))
    para("当<i>n</i>是偶数时，正数的<i>n</i>次方根有两个，这两个数互为相反数．这时，正数<i>a</i>的正的"
         "<i>n</i>次方根用符号%s表示，负的<i>n</i>次方根用符号-%s表示．正的<i>n</i>次方根与负的"
         "<i>n</i>次方根可以合并写成±%s(<i>a</i>&gt;0)．例如，%s=2，-%s=-2，±%s=±2．"
         % (_rt("<i>n</i>", "<i>a</i>"), _rt("<i>n</i>", "<i>a</i>"), _rt("<i>n</i>", "<i>a</i>"),
            _rt("4", "16"), _rt("4", "16"), _rt("4", "16")))
    note("为什么负数没有偶次方根？")
    para("负数没有偶次方根．")
    para("0 的任何次方根都是 0，记作%s=0．" % _rt("<i>n</i>", "0"))
    para("式子%s叫做根式(radical)，这里<i>n</i>叫做根指数，<i>a</i>叫做被开方数．"
         % _rt("<i>n</i>", "<i>a</i>"))
    para("根据<i>n</i>次方根的意义，可得")
    eq("(%s)<sup><i>n</i></sup>=<i>a</i>．" % _rt("<i>n</i>", "<i>a</i>"))
    para("例如，(%s)<sup>2</sup>=5，(%s)<sup>5</sup>=-3．" % (_rt("", "5"), _rt("5", "-3")))

    # ------------------------------------------------ 书内页 105（1-based 112）
    box("explore", "探究",
        "%s表示<i>a</i><sup><i>n</i></sup>的<i>n</i>次方根，%s=<i>a</i>一定成立吗？"
        "如果不一定成立，那么%s等于什么？"
        % (_rt("<i>n</i>", "<i>a</i><sup><i>n</i></sup>"),
           _rt("<i>n</i>", "<i>a</i><sup><i>n</i></sup>"),
           _rt("<i>n</i>", "<i>a</i><sup><i>n</i></sup>")))
    para("可以得到：")
    para("当<i>n</i>为奇数时，%s=<i>a</i>；"
         % _rt("<i>n</i>", "<i>a</i><sup><i>n</i></sup>"))
    para("当<i>n</i>为偶数时，%s=|<i>a</i>|=%s"
         % (_rt("<i>n</i>", "<i>a</i><sup><i>n</i></sup>"),
            _pw(["<i>a</i>，<i>a</i>≥0，", "-<i>a</i>，<i>a</i>&lt;0．"])))

    ex("1", "求下列各式的值：")
    two("（1）%s；" % _rt("3", "(-8)<sup>3</sup>"),
        "（2）%s；" % _rt("", "(-10)<sup>2</sup>"))
    two("（3）%s；" % _rt("4", "(3-π)<sup>4</sup>"),
        "（4）%s．" % _rt("", "(<i>a</i>-<i>b</i>)<sup>2</sup>"))
    sol("（1）%s=-8；" % _rt("3", "(-8)<sup>3</sup>"))
    solx("（2）%s=|-10|=10；" % _rt("", "(-10)<sup>2</sup>"))
    solx("（3）%s=|3-π|=π-3；" % _rt("4", "(3-π)<sup>4</sup>"))
    solx("（4）%s=|<i>a</i>-<i>b</i>|=%s"
         % (_rt("", "(<i>a</i>-<i>b</i>)<sup>2</sup>"),
            _pw(["<i>a</i>-<i>b</i>，<i>a</i>≥<i>b</i>，", "<i>b</i>-<i>a</i>，<i>a</i>&lt;<i>b</i>．"])))

    para("根据<i>n</i>次方根的定义和数的运算，我们知道")
    eq("%s=%s=<i>a</i><sup>2</sup>=%s(<i>a</i>&gt;0)，"
       % (_rt("5", "<i>a</i><sup>10</sup>"), _rt("5", "(<i>a</i><sup>2</sup>)<sup>5</sup>"),
          _pe("<i>a</i>", "10", "5")))
    eq("%s=%s=<i>a</i><sup>3</sup>=%s(<i>a</i>&gt;0)，"
       % (_rt("4", "<i>a</i><sup>12</sup>"), _rt("4", "(<i>a</i><sup>3</sup>)<sup>4</sup>"),
          _pe("<i>a</i>", "12", "4")))
    para("这就是说，当根式的被开方数(看成幂的形式)的指数能被根指数整除时，根式可以表示为"
         "分数指数幂的形式．")
    box("think", "思考", "当根式的被开方数的指数不能被根指数整除时，根式是否也可以表示为"
        "分数指数幂的形式？")
    para("把根式表示为分数指数幂的形式时，例如，把%s，%s，%s等写成下列形式："
         % (_rt("3", "<i>a</i><sup>2</sup>"), _rt("", "<i>b</i>"), _rt("4", "<i>c</i><sup>5</sup>")))
    eq("%s=%s(<i>a</i>&gt;0)，" % (_rt("3", "<i>a</i><sup>2</sup>"), _pe("<i>a</i>", "2", "3")))
    eq("%s=%s(<i>b</i>&gt;0)，" % (_rt("", "<i>b</i>"), _pe("<i>b</i>", "1", "2")))
    eq("%s=%s(<i>c</i>&gt;0)，" % (_rt("4", "<i>c</i><sup>5</sup>"), _pe("<i>c</i>", "5", "4")))

    # ------------------------------------------------ 书内页 106（1-based 113）
    note("数学中，引进一个新的概念或法则时，总希望它与已有的概念或法则相容．")
    para("我们希望整数指数幂的运算性质，如(<i>a</i><sup><i>r</i></sup>)<sup><i>s</i></sup>="
         "<i>a</i><sup><i>rs</i></sup>，对分数指数幂仍然适用．")
    para("由此，我们规定，正数的正分数指数幂的意义是")
    eq("%s=%s(<i>a</i>&gt;0，<i>m</i>，<i>n</i>∈%s，<i>n</i>&gt;1)．"
       % (_pe("<i>a</i>", "<i>m</i>", "<i>n</i>"), _rt("<i>n</i>", "<i>a</i><sup><i>m</i></sup>"), Ns))
    para("于是，在条件<i>a</i>&gt;0，<i>m</i>，<i>n</i>∈%s，<i>n</i>&gt;1 下，根式都可以写成"
         "分数指数幂的形式．" % Ns)
    para("正数的负分数指数幂的意义与负整数指数幂的意义相仿，我们规定，")
    eq("%s=%s=%s(<i>a</i>&gt;0，<i>m</i>，<i>n</i>∈%s，<i>n</i>&gt;1)．"
       % (_pe("<i>a</i>", "-<i>m</i>", "<i>n</i>"),
          _frac("1", _pe("<i>a</i>", "<i>m</i>", "<i>n</i>")),
          _frac("1", _rt("<i>n</i>", "<i>a</i><sup><i>m</i></sup>")), Ns))
    para("例如，%s=%s=%s，%s=%s=%s．"
         % (_pe("5", "-3", "4"), _frac("1", _pe("5", "3", "4")), _frac("1", _rt("4", "5<sup>3</sup>")),
            _pe("<i>a</i>", "-1", "2"), _frac("1", _pe("<i>a</i>", "1", "2")),
            _frac("1", _rt("", "<i>a</i>"))))
    note("这里，略去了规定合理性的说明．")
    para("与 0 的整数指数幂的意义相仿，我们规定，")
    raw('<p class="thm">0 的正分数指数幂等于 0，0 的负分数指数幂没有意义．</p>')
    para("规定了分数指数幂的意义以后，幂<i>a</i><sup><i>x</i></sup>中指数<i>x</i>的取值范围"
         "就从整数拓展到了有理数．")
    para("整数指数幂的运算性质对于有理数指数幂也同样适用，即对于任意有理数<i>r</i>，<i>s</i>，"
         "均有下面的运算性质．")
    lawbox([
        "(1) <i>a</i><sup><i>r</i></sup><i>a</i><sup><i>s</i></sup>="
        "<i>a</i><sup><i>r</i>+<i>s</i></sup>(<i>a</i>&gt;0，<i>r</i>，<i>s</i>∈%s)；" % Q,
        "(2) (<i>a</i><sup><i>r</i></sup>)<sup><i>s</i></sup>="
        "<i>a</i><sup><i>rs</i></sup>(<i>a</i>&gt;0，<i>r</i>，<i>s</i>∈%s)；" % Q,
        "(3) (<i>ab</i>)<sup><i>r</i></sup>=<i>a</i><sup><i>r</i></sup>"
        "<i>b</i><sup><i>r</i></sup>(<i>a</i>&gt;0，<i>b</i>&gt;0，<i>r</i>∈%s)．" % Q,
    ])

    ex("2", "求值：")
    two("（1）%s；" % _pe("8", "2", "3"),
        "（2）%s．" % _pe("(%s)" % _frac("16", "81"), "-3", "4"))
    sol("（1）%s=(2<sup>3</sup>)%s=2<sup>3×%s</sup>=2<sup>2</sup>=4；"
         % (_pe("8", "2", "3"), _pe("", "2", "3"), _frac("2", "3")))
    solx("（2）%s=%s=%s=%s=%s=%s．"
         % (_pe("(%s)" % _frac("16", "81"), "-3", "4"),
            _pe("(%s)" % _frac("81", "16"), "3", "4"),
            _pe("(%s)" % _frac("3<sup>4</sup>", "2<sup>4</sup>"), "3", "4"),
            _pe("(%s)" % _frac("3", "2"), "4×%s" % _frac("3", "4"), ""),
            _pe("(%s)" % _frac("3", "2"), "3", ""), _frac("27", "8")))

    ex("3", "用分数指数幂的形式表示并计算下列各式(其中<i>a</i>&gt;0)：")
    two("（1）<i>a</i><sup>2</sup>·%s；" % _rt("3", "<i>a</i><sup>2</sup>"),
        "（2）%s．" % _rt("", "<i>a</i>%s" % _rt("", "<i>a</i>")))
    sol("（1）<i>a</i><sup>2</sup>·%s=<i>a</i><sup>2</sup>%s=%s=%s；"
         % (_rt("3", "<i>a</i><sup>2</sup>"), _pe("<i>a</i>", "2", "3"),
            _pe("<i>a</i>", "2+%s" % _frac("2", "3"), ""), _pe("<i>a</i>", "8", "3")))
    solx("（2）%s=(<i>a</i>·%s)%s=%s=%s．"
         % (_rt("", "<i>a</i>%s" % _rt("", "<i>a</i>")), _pe("<i>a</i>", "1", "2"),
            _pe("", "1", "2"), _pe("(<i>a</i><sup>%s</sup>)" % _frac("3", "2"), "1", "2"),
            _pe("<i>a</i>", "3", "4")))

    # ------------------------------------------------ 书内页 107（1-based 114）
    ex("4", "计算下列各式(式中字母均是正数)：")
    two("（1）(2%s%s)(-6%s%s)÷(-3%s%s)；"
         % (_pe("<i>a</i>", "2", "3"), _pe("<i>b</i>", "1", "2"),
            _pe("<i>a</i>", "1", "2"), _pe("<i>b</i>", "1", "3"),
            _pe("<i>a</i>", "1", "6"), _pe("<i>b</i>", "5", "6")),
        "（2）(%s%s)<sup>8</sup>；"
        % (_pe("<i>m</i>", "1", "4"), _pe("<i>n</i>", "-3", "8")))
    item("（3）(%s-%s)÷%s．"
         % (_rt("3", "<i>a</i><sup>2</sup>"), _rt("", "<i>a</i><sup>3</sup>"),
            _rt("4", "<i>a</i><sup>2</sup>")))
    sol("（1）(2%s%s)(-6%s%s)÷(-3%s%s)"
         % (_pe("<i>a</i>", "2", "3"), _pe("<i>b</i>", "1", "2"),
            _pe("<i>a</i>", "1", "2"), _pe("<i>b</i>", "1", "3"),
            _pe("<i>a</i>", "1", "6"), _pe("<i>b</i>", "5", "6")))
    eq("=[2×(-6)÷(-3)]%s%s"
       % (_pe("<i>a</i>", "%s+%s-%s" % (_frac("2", "3"), _frac("1", "2"), _frac("1", "6")), ""),
          _pe("<i>b</i>", "%s+%s-%s" % (_frac("1", "2"), _frac("1", "3"), _frac("5", "6")), "")))
    eq("=4<i>ab</i><sup>0</sup>")
    eq("=4<i>a</i>；")
    solx("（2）(%s%s)<sup>8</sup>=(%s)<sup>8</sup>(%s)<sup>8</sup>"
         % (_pe("<i>m</i>", "1", "4"), _pe("<i>n</i>", "-3", "8"),
            _pe("<i>m</i>", "1", "4"), _pe("<i>n</i>", "-3", "8")))
    eq("=<i>m</i><sup>2</sup><i>n</i><sup>-3</sup>")
    eq("=%s；" % _frac("<i>m</i><sup>2</sup>", "<i>n</i><sup>3</sup>"))
    solx("（3）(%s-%s)÷%s=(%s-%s)÷%s"
         % (_rt("3", "<i>a</i><sup>2</sup>"), _rt("", "<i>a</i><sup>3</sup>"),
            _rt("4", "<i>a</i><sup>2</sup>"),
            _pe("<i>a</i>", "2", "3"), _pe("<i>a</i>", "3", "2"), _pe("<i>a</i>", "1", "2")))
    eq("=%s÷%s-%s÷%s" % (_pe("<i>a</i>", "2", "3"), _pe("<i>a</i>", "1", "2"),
                         _pe("<i>a</i>", "3", "2"), _pe("<i>a</i>", "1", "2")))
    eq("=%s-<i>a</i>" % _pe("<i>a</i>", "1", "6"))
    eq("=%s-<i>a</i>．" % _rt("6", "<i>a</i>"))

    drill("练习")
    item("1. 用根式的形式表示下列各式(<i>a</i>&gt;0)：")
    raw('<p class="sub qn4"><span class="qcol">（1）%s；</span><span class="qcol">（2）%s；</span>'
        '<span class="qcol">（3）%s；</span><span class="qcol">（4）%s．</span></p>'
        % (_pe("<i>a</i>", "1", "2"), _pe("<i>a</i>", "3", "4"),
           _pe("<i>a</i>", "-3", "5"), _pe("<i>a</i>", "-5", "6")))
    item("2. 用分数指数幂的形式表示并计算下列各式：")
    two("（1）%s(<i>x</i>&gt;0)；" % _rt("3", "<i>x</i><sup>2</sup>"),
        "（2）%s(<i>m</i>&gt;<i>n</i>)；" % _rt("5", "(<i>m</i>-<i>n</i>)<sup>4</sup>"))
    two("（3）%s%s(<i>p</i>&gt;0)；" % (_rt("", "<i>p</i><sup>6</sup>"), _rt("5", "<i>p</i><sup>5</sup>")),
        "（4）%s(<i>a</i>&gt;0)．" % _frac("<i>a</i><sup>3</sup>", _rt("", "<i>a</i>")))
    item("3. 计算下列各式：")
    two("（1）%s；" % _pe("(%s)" % _frac("36", "49"), "3", "2"),
        "（2）2%s×%s×%s；" % (_rt("", "3"), _rt("3", "1.5"), _rt("6", "12")))
    two("（3）%s%s%s(<i>a</i>&gt;0)；"
        % (_pe("<i>a</i>", "1", "2"), _pe("<i>a</i>", "1", "3"), _pe("<i>a</i>", "-1", "8")),
        "（4）2%s(%s-%s)．"
        % (_pe("<i>x</i>", "-1", "3"),
           _pe("(%s<i>x</i><sup>%s</sup>)" % (_frac("1", "2"), _frac("1", "3")), "", ""),
           _pe("2<i>x</i>", "-2", "3")))

    raw(_h2crop(114, (63.9, 650.5, 286.8, 683.5), "h2-p114-4_1_2.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))
    para("上面我们将<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0)中指数<i>x</i>的取值范围从整数"
         "拓展到了有理数．那么，当指数<i>x</i>是无理数时，<i>a</i><sup><i>x</i></sup>的意义是什么？"
         "它是一个确定的数吗？如果是，那么它有什么运算性质？")
    para("在初中的学习中，我们通过有理数认识了一些无理数．类似地，也可以通过有理数指数幂来认识"
         "无理数指数幂．")

    # ------------------------------------------------ 书内页 108（1-based 115）
    box("explore", "探究",
        "根据%s的不足近似值<i>x</i>和过剩近似值<i>y</i>(表 4.1-1)，利用计算工具计算相应的"
        "5<sup><i>x</i></sup>，5<sup><i>y</i></sup>的近似值并填入表中，观察它们的变化趋势，"
        "你有什么发现？" % _rt("", "2"))

    rows = [("1.4", "1.5"), ("1.41", "1.42"), ("1.414", "1.415"),
            ("1.414&nbsp;2", "1.414&nbsp;3"), ("1.414&nbsp;21", "1.414&nbsp;22"),
            ("1.414&nbsp;213", "1.414&nbsp;214"), ("1.414&nbsp;213&nbsp;5", "1.414&nbsp;213&nbsp;6"),
            ("1.414&nbsp;213&nbsp;56", "1.414&nbsp;213&nbsp;57"), ("1.414&nbsp;213&nbsp;562", "1.414&nbsp;213&nbsp;563"),
            ("…", "…")]
    tb = ['<table class="ntab t33 t411">']
    tb.append("<caption>表 4.1-1</caption>")
    tb.append("<thead><tr>"
              "<th>%s的不足近似值<i>x</i></th><th>5<sup><i>x</i></sup>的近似值</th>"
              "<th>%s的过剩近似值<i>y</i></th><th>5<sup><i>y</i></sup>的近似值</th></tr></thead>"
              % (_rt("", "2"), _rt("", "2")))
    tb.append("<tbody>")
    for a, b in rows:
        tb.append("<tr><td>%s</td><td></td><td>%s</td><td></td></tr>" % (a, b))
    tb.append("</tbody></table>")
    raw("".join(tb))

    para("可以发现，当%s的不足近似值<i>x</i>和过剩近似值<i>y</i>逐渐逼近%s时，"
         "5<sup><i>x</i></sup>和 5<sup><i>y</i></sup>都趋向于同一个数，这个数就是 5<sup>%s</sup>．"
         "也就是说，5<sup>%s</sup>是一串逐渐增大的有理数指数幂 5<sup>1.4</sup>，5<sup>1.41</sup>，"
         "5<sup>1.414</sup>，5<sup>1.414&nbsp;2</sup>，…和另一串逐渐减小的有理数指数幂 5<sup>1.5</sup>，"
         "5<sup>1.42</sup>，5<sup>1.415</sup>，5<sup>1.414&nbsp;3</sup>，…逐步逼近的结果，"
         "这个过程可以用图 4.1-1 表示．"
         % (_rt("", "2"), _rt("", "2"), _rt("", "2"), _rt("", "2")))
    raw('<figure class="fig"><img src="%s" alt="图 4.1-1"></figure>'
        % _crop(115, (101.0, 430.0, 486.0, 470.0), "fig-4-1-1.png", pad=4))
    raw('<p class="figcap">图 4.1-1</p>')

    box("think", "思考", "参照以上过程，你能再给出一个无理数指数幂，如 2<sup>%s</sup>，"
        "说明它也是一个确定的实数吗？" % _rt("", "3"))
    para("一般地，无理数指数幂<i>a</i><sup>α</sup>(<i>a</i>&gt;0，α 为无理数)是一个确定的实数．"
         "这样，我们就将指数幂<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0)中指数<i>x</i>的取值范围"
         "从整数逐步拓展到了实数．实数指数幂是一个确定的实数．")
    para("整数指数幂的运算性质也适用于实数指数幂，即对于任意实数<i>r</i>，<i>s</i>，均有下面的"
         "运算性质．")
    lawbox([
        "(1) <i>a</i><sup><i>r</i></sup><i>a</i><sup><i>s</i></sup>="
        "<i>a</i><sup><i>r</i>+<i>s</i></sup>(<i>a</i>&gt;0，<i>r</i>，<i>s</i>∈%s)；" % R,
        "(2) (<i>a</i><sup><i>r</i></sup>)<sup><i>s</i></sup>="
        "<i>a</i><sup><i>rs</i></sup>(<i>a</i>&gt;0，<i>r</i>，<i>s</i>∈%s)；" % R,
        "(3) (<i>ab</i>)<sup><i>r</i></sup>=<i>a</i><sup><i>r</i></sup>"
        "<i>b</i><sup><i>r</i></sup>(<i>a</i>&gt;0，<i>b</i>&gt;0，<i>r</i>∈%s)．" % R,
    ])

    # ------------------------------------------------ 书内页 109（1-based 116）
    drill("练习")
    item("1. 计算下列各式：")
    two("（1）(2%s)<sup>2%s</sup>；"
        % (_rt("3", "<i>m</i>%s" % _rt("3", "<i>m</i>")), _rt("", "3")),
        "（2）%s%s%s．"
        % (_pe("<i>a</i>", "π", "3"), _pe("<i>a</i>", "2π", "3"), _pe("<i>a</i>", "-π", "")))
    item("2. 利用计算工具，探究下列实数指数幂的变化规律：")
    item("（1）<i>x</i>取负实数，使得|<i>x</i>|的值逐渐增大并趋向于无穷大，计算相应的"
         "2<sup><i>x</i></sup>(<i>x</i>∈%s)的值，观察变化趋势；" % R)
    item("（2）<i>x</i>取正实数，使得<i>x</i>的值逐渐增大并趋向于无穷大，计算相应的%s"
         "(<i>x</i>∈%s)的值，观察变化趋势．"
         % (_pe("(%s)" % _frac("1", "2"), "<i>x</i>", ""), R))

    raw('<div class="drill"><h2>习题 4.1</h2></div>')
    grp("复习巩固")
    item("1. 求下列各式的值：")
    raw('<p class="sub qn4"><span class="qcol">（1）%s；</span><span class="qcol">（2）%s；</span>'
        '<span class="qcol">（3）%s；</span><span class="qcol">（4）%s．</span></p>'
        % (_rt("4", "100<sup>4</sup>"), _rt("5", "(-0.1)<sup>5</sup>"),
           _rt("", "(π-4)<sup>2</sup>"), _rt("6", "(<i>x</i>-<i>y</i>)<sup>6</sup>")))
    item("2. 选择题")
    raw('<p class="sub">（1）设<i>a</i>&gt;0，则下列运算中正确的是（&nbsp;&nbsp;&nbsp;&nbsp;）．</p>')
    raw('<p class="sub qn4 opt4"><span class="qcol">(A) %s%s=<i>a</i></span>'
        '<span class="qcol">(B) <i>a</i>÷%s=%s</span>'
        '<span class="qcol">(C) %s%s=0</span>'
        '<span class="qcol">(D) (%s)<sup>4</sup>=<i>a</i></span></p>'
        % (_pe("<i>a</i>", "4", "3"), _pe("<i>a</i>", "3", "4"),
           _pe("<i>a</i>", "2", "3"), _pe("<i>a</i>", "3", "2"),
           _pe("<i>a</i>", "2", "3"), _pe("<i>a</i>", "-2", "3"),
           _pe("<i>a</i>", "1", "4")))
    raw('<p class="sub">（2）设<i>a</i>&gt;0，<i>m</i>，<i>n</i>是正整数，且<i>n</i>&gt;1，'
        '则下列各式</p>')
    eq("%s=%s，<i>a</i><sup>0</sup>=1，%s=%s，"
       % (_pe("<i>a</i>", "<i>m</i>", "<i>n</i>"), _rt("<i>n</i>", "<i>a</i><sup><i>m</i></sup>"),
          _pe("<i>a</i>", "-<i>m</i>", "<i>n</i>"), _frac("1", _rt("<i>n</i>", "<i>a</i><sup><i>m</i></sup>"))))
    raw('<p class="sub">正确的个数是（&nbsp;&nbsp;&nbsp;&nbsp;）．</p>')
    raw('<p class="sub qn4 opt4"><span class="qcol">(A) 3</span><span class="qcol">(B) 2</span>'
        '<span class="qcol">(C) 1</span><span class="qcol">(D) 0</span></p>')
    item("3. 填空题")
    raw('<p class="sub">（1）在%s，2<sup>%s</sup>，%s，2<sup>-1</sup>中，最大的数是'
        '<span class="fill fill8"></span>；'
        % (_pe("(-%s)" % _frac("1", "2"), "-1"), _frac("-1", "2"),
           _pe("(%s)" % _frac("1", "2"), "-1")))
    raw('<p class="sub">（2）按从小到大的顺序，可将 2<sup>%s</sup>，3<sup>%s</sup>，'
        'π<sup>%s</sup>，2<sup>π</sup>重新排列为<span class="fill fill8"></span>'
        '（可用计算工具）．'
        % (_pe("", "2", "3"), _rt("", "2"), _rt("", "5")))
    item("4. 用分数指数幂表示并计算下列各式(式中字母均为正数)：")
    two("（1）%s；" % _rt("", "%s%s" % (_frac("<i>b</i><sup>3</sup>", "<i>a</i>"),
                                       _rt("", "%s" % _frac("<i>a</i><sup>2</sup>", "<i>b</i><sup>6</sup>")))),
        "（2）%s；" % _rt("", "<i>a</i><sup>%s</sup>%s"
                        % (_frac("1", "2"), _rt("", "<i>a</i><sup>%s</sup>%s"
                                                % (_frac("1", "2"), _rt("", "<i>a</i>"))))))
    item("（3）%s．"
         % _frac("%s%s%s" % (_rt("", "<i>m</i>"), _rt("3", "<i>m</i>"), _rt("4", "<i>m</i>")),
                 "(%s)<sup>5</sup><i>m</i><sup>%s</sup>"
                 % (_rt("6", "<i>m</i>"), _frac("1", "4"))))
    item("5. 计算下列各式(式中字母均为正数)：")
    two("（1）%s%s%s；" % (_pe("<i>a</i>", "1", "3"), _pe("<i>a</i>", "1", "4"),
                          _pe("<i>a</i>", "7", "12")),
        "（2）%s%s÷%s；" % (_pe("<i>a</i>", "2", "3"), _pe("<i>a</i>", "3", "4"),
                           _pe("<i>a</i>", "5", "6")))
    two("（3）(%s)<sup>12</sup>；" % (_pe("<i>x</i>", "1", "3") + _pe("<i>y</i>", "-3", "4")),
        "（4）4%s%s÷(-%s%s%s)．"
        % (_pe("<i>a</i>", "2", "3"), _pe("<i>b</i>", "-1", "3"),
           _frac("2", "3"), _pe("<i>a</i>", "-1", "3"), _pe("<i>b</i>", "-1", "3")))

    # ------------------------------------------------ 书内页 110（1-based 117）
    grp("综合运用")
    item("6. 如果在某种细菌培养过程中，细菌每 10 min 分裂 1 次(1 个分裂成 2 个)，"
         "那么经过 1 h，1 个这种细菌可以分裂成<span class=\"fill fill5\"></span>个．")
    item("7.（1）已知 10<sup><i>m</i></sup>=2，10<sup><i>n</i></sup>=3，求 %s 的值；"
         % _pe("10", "3<i>m</i>-2<i>n</i>", "2"))
    item("（2）已知<i>a</i><sup>2<i>x</i></sup>=3，求%s的值．"
         % _frac("<i>a</i><sup>3<i>x</i></sup>+<i>a</i><sup>-3<i>x</i></sup>",
                 "<i>a</i><sup><i>x</i></sup>+<i>a</i><sup>-<i>x</i></sup>"))
    item("8. 已知%s+%s=3(<i>a</i>&gt;0)，求下列各式的值："
         % (_pe("<i>a</i>", "1", "2"), _pe("<i>a</i>", "-1", "2")))
    two("（1）<i>a</i>+<i>a</i><sup>-1</sup>；", "（2）<i>a</i><sup>2</sup>+<i>a</i><sup>-2</sup>．")
    grp("拓广探索")
    item("9. 从盛有 1 L 纯酒精的容器中倒出%s L，然后用水填满；再倒出%s L，又用水填满……"
         % (_frac("1", "3"), _frac("1", "3")))
    item("（1）连续进行 5 次，容器中的纯酒精还剩下多少？")
    item("（2）连续进行 <i>n</i> 次，容器中的纯酒精还剩下多少？")
    item("10.（1）当 <i>n</i>=1，2，3，10，100，1&nbsp;000，10&nbsp;000，100&nbsp;000，…时，用计算工具计算"
         "%s(<i>n</i>∈%s)的值；" % (_pe("(1+%s)" % _frac("1", "<i>n</i>"), "<i>n</i>", ""), Ns))
    item("（2）当 <i>n</i> 越来越大时，%s的底数越来越小，而指数越来越大，那么%s是否也会"
         "越来越大？有没有最大值？"
         % (_pe("(1+%s)" % _frac("1", "<i>n</i>"), "<i>n</i>", ""),
            _pe("(1+%s)" % _frac("1", "<i>n</i>"), "<i>n</i>", "")))
    return out


def _reshape_42(blocks):
    """4.2 指数函数（书内页 111–120，1-based 118–127）：整节手写。

    这一节数字多、表格多：
    - 表 4.2-1（15 年 × A/B 两地四列）在抽取里被糊成「６００|２７８|６０９|９|３０９」，
      左右两地的列对不上，按原页重排五行。
    - 表 4.2-2（y=2^x 的对应值表）教材故意留空一半，抽取只剩数字，空行要补回来。
    - 表 4.2-3 格子里嵌着两幅小图，纯 HTML 撑不住，整幅裁图。
    - 图 4.2-1..4.2-7 七幅图、两个小节标题全部裁图；练习 1 的四选一图象、习题第 5 题的
      g(x) 图象各裁一张。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def two(a, b):
        raw('<p class="sub q12"><span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b))

    def four(a, b, c2, d):
        raw('<p class="sub qn4"><span class="qcol">%s</span><span class="qcol">%s</span>'
            '<span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b, c2, d))

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(kind, label, h):
        raw('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>' % (kind, label, h))

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">例 %s</span><span class="stem">%s</span></p></div>'
            % (no, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def solx(h):
        raw('<p class="sol">%s</p>' % h)

    def ana(h):
        raw('<p class="sol"><span class="lead">分析：</span>%s</p>' % h)

    def drill(name):
        raw('<div class="drill"><h2>%s</h2></div>' % name)

    def grp(name):
        raw('<p class="grp">%s</p>' % name)

    def figrow(a, b):
        raw('<div class="fig2">%s</div>' % (a + b))

    def fig(name, cap, alt="教材插图"):
        return ('<div class="figcell"><figure class="fig"><img src="img/%s" alt="%s"></figure>'
                '<p class="figcap">%s</p></div>' % (name, alt, cap))

    def figin(name, alt="教材插图"):
        return '<figure class="fig"><img src="img/%s" alt="%s"></figure>' % (name, alt)

    R = '<i>R</i>'
    x = '<i>x</i>'
    y = '<i>y</i>'
    a = '<i>a</i>'
    f = '<i>f</i>'
    g = '<i>g</i>'

    # ================================================ 书内页 111（1-based 118）
    para("对于幂%s(%s&gt;0)，我们已经把指数%s的范围拓展到了实数．上一章学习了函数的概念和基本性质，"
         "通过对幂函数的研究，进一步了解了研究一类函数的过程和方法．下面继续研究其他类型的基本初等函数．"
         % (_pe(a, x), a, x))

    raw(_h2crop(118, (62, 258, 218, 291), "h2-p118-4_2_1.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    raw('<p class="sub"><b class="kw">问题 1</b>　随着中国经济高速增长，人民生活水平不断提高，'
        '旅游成了越来越多家庭的重要生活方式．由于旅游人数不断增加，A，B 两地景区自 2001 年起'
        '采取了不同的应对措施，A 地提高了景区门票价格，而 B 地则取消了景区门票．表 4.2-1 给出了 A，B '
        '两地景区 2001 年至 2015 年的游客人次以及逐年增加量．</p>')

    # 表 4.2-1
    rows = [
        ("2001", "600", "", "278", ""),
        ("2002", "609", "9", "309", "31"),
        ("2003", "620", "11", "344", "35"),
        ("2004", "631", "11", "383", "39"),
        ("2005", "641", "10", "427", "44"),
        ("2006", "650", "9", "475", "48"),
        ("2007", "661", "11", "528", "53"),
        ("2008", "671", "10", "588", "60"),
        ("2009", "681", "10", "655", "67"),
        ("2010", "691", "10", "729", "74"),
        ("2011", "702", "11", "811", "82"),
        ("2012", "711", "9", "903", "92"),
        ("2013", "721", "10", "1&nbsp;005", "102"),
        ("2014", "732", "11", "1&nbsp;118", "113"),
        ("2015", "743", "11", "1&nbsp;244", "126"),
    ]
    body = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in rows)
    raw('<table class="ntab t33 t421"><caption>表 4.2-1</caption>'
        '<thead><tr><th rowspan="2">年份</th><th colspan="2">A 地景区</th><th colspan="2">B 地景区</th></tr>'
        '<tr><th>人次/万次</th><th>年增加量/万次</th><th>人次/万次</th><th>年增加量/万次</th></tr></thead>'
        '<tbody>%s</tbody></table>' % body)

    # ================================================ 书内页 112（1-based 119）
    para("比较两地景区游客人次的变化情况，你发现了怎样的变化规律？")
    para("为了有利于观察规律，根据表 4.2-1，分别画出 A，B 两地景区采取不同措施后的 15 年游客人次的"
         "图象（图 4.2-1 和图 4.2-2）．")
    note("为了便于观察，可以先根据表格中的数据描点，然后用平滑的曲线将离散的点连起来．")
    figrow(fig("fig-4-2-1.png", "图 4.2-1"),
           fig("fig-4-2-2.png", "图 4.2-2"))
    para("观察图象和表格，可以发现，A 地景区的游客人次近似于直线上升（线性增长），年增加量大致相等"
         "（约为 10 万次）；B 地景区的游客人次则是非线性增长，年增加量越来越大，但从图象和年增加量"
         "都难以看出变化规律．")

    box("explore", "探究",
        "我们知道，年增加量是对相邻两年的游客人次做减法得到的．能否通过对 B 地景区每年的游客人次"
        "做其他运算发现游客人次的变化规律呢？请你试一试．")

    para("从 2002 年起，将 B 地景区每年的游客人次除以上一年的游客人次，可以得到")
    eq("%s=%s≈1.11，"
       % (_frac("2002 年游客人次", "2001 年游客人次"), _frac("309", "278")))
    eq("%s=%s≈1.11，"
       % (_frac("2003 年游客人次", "2002 年游客人次"), _frac("344", "309")))
    eq("……")
    eq("%s=%s≈1.11．"
       % (_frac("2015 年游客人次", "2014 年游客人次"), _frac("1&nbsp;244", "1&nbsp;118")))
    para("结果表明，B 地景区的游客人次的年增长率都约为 1.11-1=0.11，是一个常数．")
    note("做减法可以得到游客人次的年增加量，做除法可以得到游客人次的年增长率．增加量、增长率是"
         "刻画事物变化规律的两个很重要的量．")
    para("像这样，增长率为常数的变化方式，我们称为指数增长．因此，B 地景区的游客人次近似于指数增长．")
    para("显然，从 2001 年开始，B 地景区游客人次的变化规律可以近似描述为：")
    item("1 年后，游客人次是 2001 年的 1.11<sup>1</sup> 倍；")
    item("2 年后，游客人次是 2001 年的 1.11<sup>2</sup> 倍；")
    item("3 年后，游客人次是 2001 年的 1.11<sup>3</sup> 倍；")
    item("……")
    item("%s 年后，游客人次是 2001 年的 1.11<sup>%s</sup> 倍．" % (x, x))
    para("如果设经过%s 年后的游客人次为 2001 年的%s倍，那么" % (x, y))
    eq("<i>y</i>=1.11<sup><i>x</i></sup>（<i>x</i>∈[0,+∞)）．　　　　①")
    para("这是一个函数，其中指数%s是自变量．" % x)

    # ================================================ 书内页 113（1-based 120）
    raw('<p class="sub"><b class="kw">问题 2</b>　当生物死亡后，它机体内原有的碳 14 含量会按确定的比率'
        '衰减（称为衰减率），大约每经过 5&nbsp;730 年衰减为原来的一半，这个时间称为“半衰期”．按照上述'
        '变化规律，生物体内碳 14 含量与死亡年数之间有怎样的关系？</p>')
    para("设死亡生物体内碳 14 含量的年衰减率为%s，如果把刚死亡的生物体内碳 14 含量看成 1 个单位，那么"
         % '<i>p</i>')
    item("死亡 1 年后，生物体内碳 14 含量为(1-<i>p</i>)<sup>1</sup>；")
    item("死亡 2 年后，生物体内碳 14 含量为(1-<i>p</i>)<sup>2</sup>；")
    item("死亡 3 年后，生物体内碳 14 含量为(1-<i>p</i>)<sup>3</sup>；")
    item("……")
    item("死亡 5&nbsp;730 年后，生物体内碳 14 含量为(1-<i>p</i>)<sup>5&nbsp;730</sup>．")
    para("根据已知条件，(1-<i>p</i>)<sup>5&nbsp;730</sup>=%s，从而 1-<i>p</i>=%s，所以 "
         "<i>p</i>=1-%s．"
         % (_frac("1", "2"), _pe("", "1", "5&nbsp;730"), _pe("", "1", "5&nbsp;730")))
    para("设生物死亡年数为%s，死亡生物体内碳 14 含量为%s，那么%s=(1-<i>p</i>)<sup>%s</sup>，即"
         % (x, y, y, x))
    eq("<i>y</i>=%s（<i>x</i>∈[0,+∞)）．　　　　②" % _pe("(%s)" % _frac("1", "2"), x, "5&nbsp;730"))
    para("这也是一个函数，指数%s是自变量．死亡生物体内碳 14 含量每年都以 1-%s 的衰减率衰减．"
         "像这样，衰减率为常数的变化方式，我们称为指数衰减．因此，死亡生物体内碳 14 含量呈指数衰减．"
         % (x, _pe("", "1", "5&nbsp;730")))
    para("如果用字母%s代替上述①②两式中的底数 1.11 和 %s，那么函数 <i>y</i>=1.11<sup><i>x</i></sup> 和 "
         "<i>y</i>=%s就可以表示为"
         % (a, _pe("", "1", "5&nbsp;730"), _pe("(%s)" % _frac("1", "2"), x, "5&nbsp;730")))
    eq("<i>y</i>=<i>a</i><sup><i>x</i></sup>")
    para("的形式，其中指数%s是自变量，底数%s是一个大于 0 且不等于 1 的常量．" % (x, a))
    para("一般地，函数 <i>y</i>=<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0，且 <i>a</i>≠1) 叫做"
         "<b class=\"kw\">指数函数</b>（exponential function），其中指数%s是自变量，定义域是%s．" % (x, R))

    # ================================================ 书内页 114（1-based 121）
    ex("1", "已知指数函数 <i>f</i>(<i>x</i>)=<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0，且 <i>a</i>≠1)，"
            "且 <i>f</i>(3)=π，求 <i>f</i>(0)，<i>f</i>(1)，<i>f</i>(-3) 的值．")
    ana("要求 <i>f</i>(0)，<i>f</i>(1)，<i>f</i>(-3) 的值，应先求出 <i>f</i>(<i>x</i>)=<i>a</i><sup><i>x</i></sup> "
        "的解析式，即先求 <i>a</i> 的值．")
    sol("因为 <i>f</i>(<i>x</i>)=<i>a</i><sup><i>x</i></sup>，且 <i>f</i>(3)=π，则 <i>a</i><sup>3</sup>=π，"
        "解得 <i>a</i>=%s，于是" % _pe("", "1", "3"))
    eq("<i>f</i>(<i>x</i>)=%s．" % _pe("π", "<i>x</i>", "3"))
    solx("所以，<i>f</i>(0)=π<sup>0</sup>=1，<i>f</i>(1)=%s=%s，<i>f</i>(-3)=π<sup>-1</sup>=%s．"
         % (_pe("π", "1", "3"), _rt("3", "π"), _frac("1", "π")))

    ex("2", "（1）在问题 1 中，如果平均每位游客出游一次可给当地带来 1&nbsp;000 元（不含门票）的收入，"
            "A 地景区的门票价格为 150 元，比较这 15 年间 A，B 两地旅游收入变化情况．")
    item("（2）在问题 2 中，某生物死亡 10&nbsp;000 年后，它体内碳 14 的含量衰减为原来的百分之几？")
    sol("（1）设经过%s年，游客给 A，B 两地带来的收入分别为 <i>f</i>(<i>x</i>) 和 <i>g</i>(<i>x</i>)，则"
        % x)
    eq("<i>f</i>(<i>x</i>)=150×(10<i>x</i>+600)，")
    eq("<i>g</i>(<i>x</i>)=1&nbsp;000×278×1.11<sup><i>x</i></sup>．")
    raw('<div class="figside">%s<p class="figcap">图 4.2-3</p></div>'
        % figin("fig-4-2-3.png", "图 4.2-3"))
    para("利用计算工具可得，")
    item("当%s=0 时，<i>f</i>(0)-<i>g</i>(0)=412&nbsp;000．" % x)
    item("当%s≈10.22 时，<i>f</i>(10.22)≈<i>g</i>(10.22)．" % x)
    para("结合图 4.2-3 可知：")
    item("当%s&lt;10.22 时，<i>f</i>(<i>x</i>)&gt;<i>g</i>(<i>x</i>)；" % x)
    item("当%s&gt;10.22 时，<i>f</i>(<i>x</i>)&lt;<i>g</i>(<i>x</i>)．" % x)
    item("当%s=14 时，<i>g</i>(14)-<i>f</i>(14)≈347&nbsp;303．" % x)
    para("这说明，在 2001 年，游客给 A 地带来的收入比 B 地多 412&nbsp;000 万元；随后 10 年，虽然 "
         "<i>f</i>(<i>x</i>)&gt;<i>g</i>(<i>x</i>)，但 <i>g</i>(<i>x</i>) 的增长速度大于 <i>f</i>(<i>x</i>)；"
         "根据上述数据，并考虑到实际情况，在 2011 年 3 月某个时刻就有 <i>f</i>(<i>x</i>)=<i>g</i>(<i>x</i>)，"
         "这时游客给 A 地带来的收入和 B 地差不多；此后，<i>f</i>(<i>x</i>)&lt;<i>g</i>(<i>x</i>)，游客给 B 地"
         "带来的收入超过了 A 地；由于 <i>g</i>(<i>x</i>) 增长得越来越快，在 2015 年，B 地的收入已经比 A 地"
         "多 347&nbsp;303 万元了．")
    solx("（2）设生物死亡%s年后，它体内碳 14 含量为 <i>h</i>(<i>x</i>)．" % x)
    para("如果把刚死亡的生物体内碳 14 含量看成 1 个单位，那么")
    eq("<i>h</i>(<i>x</i>)=%s．" % _pe("(%s)" % _frac("1", "2"), x, "5&nbsp;730"))
    para("当%s=10&nbsp;000 时，利用计算工具求得 <i>h</i>(10&nbsp;000)=%s≈0.30．"
         % (x, _pe("(%s)" % _frac("1", "2"), "10&nbsp;000", "5&nbsp;730")))
    para("所以，生物死亡 10&nbsp;000 年后，它体内碳 14 含量衰减为原来的约 30%．")
    para("在实际问题中，经常会遇到类似于例 2(1) 的指数增长模型：设原有量为 N，每次的增长率为%s，"
         "经过%s次增长，该量增长到%s，则 <i>y</i>=<i>N</i>(1+<i>p</i>)<sup><i>x</i></sup>"
         "(<i>x</i>∈N)．形如 <i>y</i>=<i>ka</i><sup><i>x</i></sup>(<i>k</i>∈%s，且 <i>k</i>≠0；"
         "<i>a</i>&gt;0，且 <i>a</i>≠1) 的函数是刻画指数增长或指数衰减变化规律的非常有用的函数模型．"
         % ('<i>p</i>', x, y, R))

    # ================================================ 书内页 115（1-based 122）
    drill("练习")
    item("1. 下列图象中，有可能表示指数函数的是（　　）．")
    raw(figin("p122-p1.png", "练习第 1 题的四个图象"))
    item("2. 已知函数 <i>y</i>=<i>f</i>(<i>x</i>)，<i>x</i>∈%s，且 <i>f</i>(0)=3，%s=2，%s=2，…，"
         "%s=2，<i>n</i>∈N<sup>*</sup>，求函数 <i>y</i>=<i>f</i>(<i>x</i>) 的一个解析式．"
         % (R, _frac("<i>f</i>(0.5)", "<i>f</i>(0)"), _frac("<i>f</i>(1)", "<i>f</i>(0.5)"),
            _frac("<i>f</i>(0.5<i>n</i>)", "<i>f</i>(0.5(<i>n</i>-1))")))
    item("3. 在某个时期，某湖泊中的蓝细菌每天以 6.25% 的增长率呈指数增长，那么经过 30 天，该湖泊的"
         "蓝细菌会变为原来的多少倍？（可以使用计算工具）")

    # ================================================ 书内页 116（1-based 123）
    raw(_h2crop(123, (52, 58, 300, 91), "h2-p123-4_2_2.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))
    para("下面我们类比研究幂函数性质的过程和方法，进一步研究指数函数．首先画出指数函数的图象，"
         "然后借助图象研究指数函数的性质．")
    para("先从简单的函数 <i>y</i>=2<sup><i>x</i></sup> 开始．")
    para("请同学们完成%s，%s的对应值表 4.2-2，并用描点法画出函数 <i>y</i>=2<sup><i>x</i></sup> 的图象"
         "（图 4.2-4）．" % (x, y))
    rows2 = [("-2", ""), ("-1.5", "0.35"), ("-1", ""), ("-0.5", "0.71"), ("0", ""),
             ("0.5", "1.41"), ("1", ""), ("1.5", "2.83"), ("2", "")]
    body2 = "".join("<tr><td>%s</td><td>%s</td></tr>" % r for r in rows2)
    raw('<div class="fig2"><div style="flex:0&nbsp;0&nbsp;34%%">'
        '<table class="ntab t33 t422"><caption>表 4.2-2</caption>'
        '<thead><tr><th><i>x</i></th><th><i>y</i></th></tr></thead>'
        '<tbody>%s</tbody></table></div>'
        '<div class="figcell" style="flex:0 0 46%%">%s<p class="figcap">图 4.2-4</p></div></div>'
        % (body2, figin("fig-4-2-4.png", "图 4.2-4")))
    para("为了得到指数函数 <i>y</i>=<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0，且 <i>a</i>≠1) 的性质，"
         "我们还需要画出更多的具体指数函数的图象进行观察．")

    box("explore", "探究",
        "画出函数 <i>y</i>=%s 的图象，并与函数 <i>y</i>=2<sup><i>x</i></sup> 的图象进行比较，"
        "它们有什么关系？能否利用函数 <i>y</i>=2<sup><i>x</i></sup> 的图象，画出函数 <i>y</i>=%s 的图象？"
        % (_pe("(%s)" % _frac("1", "2"), x), _pe("(%s)" % _frac("1", "2"), x)))

    raw('<div class="figside">%s<p class="figcap">图 4.2-5</p></div>'
        % figin("fig-4-2-5.png", "图 4.2-5"))
    para("因为 <i>y</i>=%s=2<sup><i>-x</i></sup>，点(%s，%s)与点(-%s，%s)关于%s轴对称，所以函数 "
         "<i>y</i>=2<sup><i>x</i></sup> 图象上任意一点 <i>P</i>(%s，%s) 关于%s轴的对称点 "
         "<i>P</i><sub>1</sub>(-%s，%s) 都在函数 <i>y</i>=%s 的图象上，反之亦然．由此可知，"
         "底数互为倒数的两个指数函数的图象关于%s轴对称．根据这种对称性，就可以利用一个函数的图象，"
         "画出另一个函数的图象，比如利用函数 <i>y</i>=2<sup><i>x</i></sup> 的图象，画出 "
         "<i>y</i>=%s 的图象（图 4.2-5）．"
         % (_pe("(%s)" % _frac("1", "2"), x), x, y, x, y, y, x, y, y, x, y,
            _pe("(%s)" % _frac("1", "2"), x), y, _pe("(%s)" % _frac("1", "2"), x)))

    # ================================================ 书内页 117（1-based 124）
    box("explore", "探究",
        "选取底数%s(%s&gt;0，且 %s≠1)的若干个不同的值，在同一直角坐标系内画出相应的指数函数的图象．"
        "观察这些图象的位置、公共点和变化趋势，它们有哪些共性？由此你能概括出指数函数 "
        "<i>y</i>=<i>a</i><sup><i>x</i></sup>(<i>a</i>&gt;0，且 <i>a</i>≠1) 的值域和性质吗？"
        % (a, a, a))
    para("如图 4.2-6，选取底数%s的若干值，用信息技术画图，发现指数函数 <i>y</i>=<i>a</i><sup><i>x</i></sup> "
         "的图象按底数%s的取值，可分为 0&lt;<i>a</i>&lt;1 和 <i>a</i>&gt;1 两种类型．因此，指数函数的"
         "性质也可以分 0&lt;<i>a</i>&lt;1 和 <i>a</i>&gt;1 两种情况进行研究．" % (a, a))
    para("一般地，指数函数的图象和性质如表 4.2-3 所示．")
    figrow('<div>%s<p class="figcap">图 4.2-6</p></div>' % figin("fig-4-2-6.png", "图 4.2-6"),
           '<div><p class="tabcap">表 4.2-3</p>%s</div>' % figin("tab-4-2-3.png", "表 4.2-3"))

    ex("3", "比较下列各题中两个值的大小：")
    item("（1）1.7<sup>2.5</sup>，1.7<sup>3</sup>；　　　（2）0.8<sup>%s</sup>，0.8<sup>%s</sup>；"
         "　　　（3）1.7<sup>0.3</sup>，0.9<sup>3.1</sup>．"
         % ("-"+_rt("", "2"), "-"+_rt("", "3")))
    ana("对于(1)(2)，要比较的两个值可以看作一个指数函数的两个函数值，因此可以直接利用指数函数的"
        "单调性进行比较；对于(3)，1.7<sup>0.3</sup> 和 0.9<sup>3.1</sup> 不能看作某一个指数函数的两个"
        "函数值．可以利用函数 <i>y</i>=1.7<sup><i>x</i></sup> 和 <i>y</i>=0.9<sup><i>x</i></sup> 的单调性，"
        "以及“%s=0 时，%s=1”这条性质把它们联系起来．" % (x, y))
    sol("（1）1.7<sup>2.5</sup> 和 1.7<sup>3</sup> 可看作函数 <i>y</i>=1.7<sup><i>x</i></sup> 当%s分别取 "
        "2.5 和 3 时所对应的两个函数值．" % x)
    solx("因为底数 1.7&gt;1，所以指数函数 <i>y</i>=1.7<sup><i>x</i></sup> 是增函数．")
    solx("因为 2.5&lt;3，所以 1.7<sup>2.5</sup>&lt;1.7<sup>3</sup>．")
    solx("（2）同(1)理，因为 0&lt;0.8&lt;1，所以指数函数 <i>y</i>=0.8<sup><i>x</i></sup> 是减函数．")
    solx("因为-%s&gt;-%s，所以 0.8<sup>%s</sup>&lt;0.8<sup>%s</sup>．"
         % (_rt("", "2"), _rt("", "3"), "-"+_rt("", "2"), "-"+_rt("", "3")))

    # ================================================ 书内页 118（1-based 125）
    solx("（3）由指数函数的性质知")
    eq("1.7<sup>0.3</sup>&gt;1.7<sup>0</sup>=1，")
    eq("0.9<sup>3.1</sup>&lt;0.9<sup>0</sup>=1，")
    solx("所以 1.7<sup>0.3</sup>&gt;0.9<sup>3.1</sup>．")
    note("由例 3 可以看到，利用指数函数的单调性，通过自变量的大小关系可以判断相应函数值的大小关系．")

    ex("4", "如图 4.2-7，某城市人口呈指数增长．")
    item("（1）根据图象，估计该城市人口每翻一番所需的时间（倍增期）；")
    item("（2）该城市人口从 80 万人开始，经过 20 年会增长到多少万人？")
    raw('<div class="figside">%s<p class="figcap">图 4.2-7</p></div>'
        % figin("fig-4-2-7.png", "图 4.2-7"))
    ana("（1）因为该城市人口呈指数增长，而同一指数函数的倍增期是相同的，所以可以从图象中选取适当"
        "的点计算倍增期．（2）要计算 20 年后的人口数，关键是要找到 20 年与倍增期的数量关系．")
    sol("（1）观察图 4.2-7，发现该城市人口经过 20 年约为 10 万人，经过 40 年约为 20 万人，"
        "即由 10 万人口增加到 20 万人口所用的时间约为 20 年，所以该城市人口每翻一番所需的时间约为 20 年．")
    solx("（2）因为倍增期为 20 年，所以每经过 20 年，人口将翻一番．因此，从 80 万人开始，经过 20 年，"
         "该城市人口大约会增长到 160 万人．")

    drill("练习")
    item("1. 在同一直角坐标系中画出函数 <i>y</i>=3<sup><i>x</i></sup> 和 <i>y</i>=%s 的图象，"
         "并说明它们的关系．" % _pe("(%s)" % _frac("1", "3"), x))
    item("2. 比较下列各题中两个值的大小：")
    raw('<p class="sub q12"><span class="qcol">（1）6<sup>%s</sup>，7<sup>%s</sup>；</span>'
        '<span class="qcol">（2）0.3<sup>-3.5</sup>，0.3<sup>-2.3</sup>；</span>'
        '<span class="qcol">（3）1.2<sup>0.5</sup>，0.5<sup>1.2</sup>．</span></p>'
        % (_rt("", "2"), _rt("", "2")))
    item("3. 体内癌细胞初期增加得很缓慢，但到了晚期就急剧增加，画一幅能反映体内癌细胞数量随时间"
         "变化的示意图．")

    # ================================================ 书内页 119（1-based 126）
    drill("习题 4.2")
    grp("复习巩固")
    item("1. 求下列函数的定义域：")
    four("（1）<i>y</i>=2<sup class='px'>3-<i>x</i></sup>；",
         "（2）<i>y</i>=3<sup class='px'>2<i>x</i>+1</sup>；",
         "（3）<i>y</i>=%s；" % _pe("(%s)" % _frac("1", "2"), "<i>5x</i>"),
         "（4）<i>y</i>=0.7<sup><i>x</i></sup>．")
    item("2. 一种产品原来的年产量是%s件，今后%s年内，计划使产量平均每年比上一年增加%s%%，"
         "写出年产量%s（单位：件）关于经过的年数%s的函数解析式．"
         % (a, '<i>m</i>', '<i>p</i>', y, x))
    item("3. 比较满足下列条件的%s，%s的大小：" % ('<i>m</i>', '<i>n</i>'))
    two("（1）2<sup>m</sup>&lt;2<sup>n</sup>；", "（2）0.2<sup>m</sup>&lt;0.2<sup>n</sup>；")
    two("（3）<i>a</i><sup>m</sup>&lt;<i>a</i><sup>n</sup>(0&lt;<i>a</i>&lt;1)；",
        "（4）<i>a</i><sup>m</sup>&gt;<i>a</i><sup>n</sup>(<i>a</i>&gt;1)．")
    item("4. 设函数 <i>f</i>(<i>x</i>)=<i>Q</i>(1+<i>r</i>)<sup><i>x</i></sup>，且 <i>f</i>(10)=20.23，"
         "<i>f</i>(11)=23.26．")
    two("（1）求函数 <i>f</i>(<i>x</i>) 的增长率 <i>r</i>；", "（2）求 <i>f</i>(12) 的值．")

    grp("综合运用")
    item("5. 求下列函数可能的一个解析式：")
    item("（1）函数 <i>f</i>(<i>x</i>) 的数据如下表：")
    raw('<table class="ntab t33 t425"><thead><tr><th><i>x</i></th><th>0</th><th>1</th><th>2</th></tr></thead>'
        '<tbody><tr><th><i>f</i>(<i>x</i>)</th><td>3.50</td><td>4.20</td><td>5.04</td></tr></tbody></table>')
    item("（2）函数 <i>g</i>(<i>x</i>) 的图象如下：")
    raw('<figure class="fig sm"><img src="img/p126-p5.png" alt="第 5 题 g(x) 的图象"></figure>')
    raw('<p class="figcap">（第 5 题）</p>')
    item("6. 比较下列各题中两个值的大小：")
    two("（1）3<sup>0.8</sup>，3<sup>0.7</sup>；", "（2）0.75<sup>-0.1</sup>，0.75<sup>0.1</sup>；")
    two("（3）1.01<sup>2.7</sup>，1.01<sup>3.5</sup>；", "（4）0.99<sup>3.3</sup>，0.99<sup>4.5</sup>．")
    item("7. 当死亡生物组织内碳 14 的含量不足死亡前的千分之一时，用一般的放射性探测器就测不到碳 14 了．"
         "如果死亡生物组织内的碳 14 经过九个“半衰期”后，那么用一般的放射性探测器能测到碳 14 吗？")
    raw('<aside class="note">复利是一种计算利息的方法，即把前一期的利息和本金加在一起算作本金，'
        '再计算下一期的利息．我国现行定期储蓄中的自动转存业务就是类似复利计算的储蓄．</aside>')
    item("8. 按复利计算利息的一种储蓄，本金为%s（单位：元），每期利率为%s，本利和为%s（单位：元），"
         "存期数为%s．" % (a, '<i>r</i>', y, x))
    two("（1）写出本利和 %s 关于存期数 %s 的函数解析式；" % (y, x),
        "（2）如果存入本金 1&nbsp;000 元，每期利率为 2.25%%，试计算 5 期后的本利和．")

    # ================================================ 书内页 120（1-based 127）
    grp("拓广探索")
    item("9. 已知函数 <i>y</i>=<i>a</i>%s+<i>b</i> 的图象过原点，且无限接近直线 <i>y</i>=2 但又不与该"
         "直线相交．" % _pe("(%s)" % _frac("1", "2"), "|<i>x</i>|"))
    two("（1）求该函数的解析式，并画出图象；", "（2）判断该函数的奇偶性和单调性．")
    item("10. 已知 <i>f</i>(<i>x</i>)=<i>a</i><sup><i>x</i></sup>，<i>g</i>(<i>x</i>)=%s"
         "(<i>a</i>&gt;0，且 <i>a</i>≠1)，" % _pe("(%s)" % _frac("1", a), x))
    two("（1）讨论函数 <i>f</i>(<i>x</i>) 和 <i>g</i>(<i>x</i>) 的单调性．",
        "（2）如果 <i>f</i>(<i>x</i>)&lt;<i>g</i>(<i>x</i>)，那么 %s 的取值范围是多少？" % x)

    return out


def _reshape_43(blocks):
    """4.3 对数（书内页 122–127，1-based 129–134）：整节手写。

    这一节的难点全在记号的还原：
    - 对数记号 log_a N 的底数是被加密成单字形的，抽取里「log犪犖」看不出层级，
      统一用 log<sub>a</sub>N 重排；lg、ln 是正体缩写，与后面的式子之间留一个半角空格。
    - 教材把「当 a>0，且 a≠1 时，a^x=N ⇔ x=log_a N」「负数和 0 没有对数」刷成蓝色，
      用 b.kw 承接，不另造样式。
    - 例 2 的四问各有一次「因为…所以」的推导，中间夹分数指数幂与根式，需要 _pe/_rt 组合。
    - 换底公式所在的推导是「设/因为/所以」三行左标右式，用 div.deriv 网格对齐。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def two(a, b):
        raw('<p class="sub q12"><span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b))

    def four(a, b, c2, d):
        raw('<p class="sub qn4"><span class="qcol">%s</span><span class="qcol">%s</span>'
            '<span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b, c2, d))

    def three(a, b, c2):
        raw('<p class="sub qn3"><span class="qcol">%s</span><span class="qcol">%s</span>'
            '<span class="qcol">%s</span></p>' % (a, b, c2))

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(kind, label, h):
        raw('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>' % (kind, label, h))

    def boxp(kind, label, paras):
        inner = "".join("<p>%s</p>" % p for p in paras)
        raw('<div class="box %s"><div class="tag">%s</div>%s</div>' % (kind, label, inner))

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">例 %s</span><span class="stem">%s</span></p></div>'
            % (no, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def solx(h):
        raw('<p class="sol">%s</p>' % h)

    def drill(name):
        raw('<div class="drill"><h2>%s</h2></div>' % name)

    def grp(name):
        raw('<p class="grp">%s</p>' % name)

    def deriv(rows):
        html = "".join('<div class="deriv"><span>%s</span><span>%s</span></div>' % r for r in rows)
        raw(html)

    x = '<i>x</i>'
    y = '<i>y</i>'
    a = '<i>a</i>'
    b = '<i>b</i>'
    c = '<i>c</i>'
    m = '<i>m</i>'
    n = '<i>n</i>'
    M = '<i>M</i>'
    N = '<i>N</i>'
    E = '<i>E</i>'

    def PW(base, e):
        return "%s<sup>%s</sup>" % (base, e)

    def SB(base, e):
        return "%s<sub>%s</sub>" % (base, e)

    def LOG(base, arg):
        return 'log<sub>%s</sub>%s' % (base, arg)

    def LG(arg):
        return 'lg&#8201;%s' % arg

    def LN(arg):
        return 'ln&#8201;%s' % arg

    # ================================================ 书内页 122（1-based 129）
    para("在 4.2.1 的问题 1 中，通过指数幂运算，我们能从 %s 中求出经过%s年后 B 地景区的游客人次为 "
         "2001 年的倍数%s．反之，如果要求经过多少年游客人次是 2001 年的 2 倍，3 倍，4 倍，…，"
         "那么该如何解决？" % (_pe("1.11", x), x, y))
    raw(_h2crop(129, (54, 258, 178, 286), "h2-p129-4_3_1.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    para("上述问题实际上就是从 2=%s，3=%s，4=%s，…中分别求出%s，即已知底数和幂的值，求指数．"
         "这是本节要学习的对数．" % (_pe("1.11", x), _pe("1.11", x), _pe("1.11", x), x))

    note('“log” 是 logarithm<br>（对数）的缩写．')

    para("一般地，如果 %s(%s&gt;0，且 %s≠1)，那么数%s叫做以%s为底%s的对数"
         "（logarithm），记作" % (_pe(a, x), a, a, x, a, N))
    raw('<p class="eq">%s=%s．</p>' % (x, LOG(a, N)))
    para("其中%s叫做对数的底数，%s叫做真数．" % (a, N))

    note("通过查阅互联网，进一步了解无理数 e、常用对数和自然对数．")

    para("例如，由于 2=%s，所以%s就是以 1.11 为底 2 的对数，记作 %s=%s；再如，由于 "
         "%s，所以以 4 为底 16 的对数是 2，记作 %s．"
         % (_pe("1.11", x), x, x, LOG("1.11", "2"), PW("4", "2") + "=16", LOG("4", "16") + "=2"))

    para("通常，我们将以 10 为底的对数叫做常用对数（common logarithm），并把 %s 记为 %s．"
         "另外，在科技、经济以及社会生活中经常使用以无理数 e=2.718&#8201;28… 为底数的对数，"
         "以 e 为底的对数称为自然对数（natural logarithm），并把 %s 记为 %s．"
         % (LOG("10", N), LG(N), LOG("e", N), LN(N)))

    para("根据对数的定义，可以得到对数与指数间的关系：")
    para('<b class="kw">当 %s&gt;0，且 %s≠1 时，%s⇔%s．</b>' % (a, a, _pe(a, x) + "=" + N, x + "=" + LOG(a, N)))
    para("由指数与对数的这个关系，可以得到关于对数的如下结论：")
    para('<b class="kw">负数和 0 没有对数；</b>')
    para('<b class="kw">%s=0，%s=1．</b>' % (LOG(a, "1"), LOG(a, a)))
    para("请你利用对数与指数间的关系证明这两个结论．")

    ex("1", "把下列指数式化为对数式，对数式化为指数式：")
    three("（1）%s；" % (PW("5", "4") + "=625"),
          "（2）%s；" % (PW("2", "-6") + "=" + _frac("1", "64")),
          "（3）%s；" % (_pe(_frac("1", "3"), m) + "=5.73"))
    three("（4）%s；" % (LOG(_frac("1", "2"), "16") + "=-4"),
          "（5）%s；" % (LG("0.01") + "=-2"),
          "（6）%s．" % (LN("10") + "=" + n))
    sol("（1）%s；（2）%s；（3）%s；" % (LOG("5", "625") + "=4", LOG("2", _frac("1", "64")) + "=-6",
                                      LOG(_frac("1", "3"), "5.73") + "=" + m))
    solx("（4）%s；（5）%s；（6）%s．" % (_pe(_frac("1", "2"), "-4") + "=16", PW("10", "-2") + "=0.01",
                                       _pe("e", n) + "=10"))

    # ================================================ 书内页 123（1-based 130）
    ex("2", "求下列各式中%s的值：" % x)
    four("（1）%s；" % (LOG("64", x) + "=" + _frac("-2", "3")),
         "（2）%s；" % (LOG(x, "8") + "=6"),
         "（3）%s；" % (LG("100") + "=" + x),
         "（4）%s．" % ("-" + LN(PW("e", "2")) + "=" + x))

    sol("（1）因为 %s，所以" % (LOG("64", x) + "=" + _frac("-2", "3")))
    eq("%s=%s=%s=%s．" % (x, _pe("64", "-2", "3"), _pe("(%s)" % PW("4", "3"), "-2", "3"), PW("4", "-2") + "=" + _frac("1", "16")))
    solx("（2）因为 %s，所以 %s．又 %s&gt;0，所以" % (LOG(x, "8") + "=6", _pe(x, "6") + "=8", x))
    eq("%s=%s=%s=%s．" % (x, _pe("8", "1", "6"), _pe("(%s)" % PW("2", "3"), "1", "6"), _pe("2", "1", "2") + "=" + _rt("", "2")))
    solx("（3）因为 %s，所以" % (LG("100") + "=" + x))
    eq("%s=100，%s=%s" % (PW("10", x), PW("10", x), PW("10", "2")))
    solx("于是")
    eq("%s=2．" % x)
    solx("（4）因为 %s，所以" % ("-" + LN(PW("e", "2")) + "=" + x))
    eq("%s=%s，%s=%s，" % (LN(PW("e", "2")), "-" + x, PW("e", "2"), PW("e", "-" + x)))
    solx("于是")
    eq("%s=-2．" % x)

    drill("练习")
    item("1. 把下列指数式写成对数式，对数式写成指数式：")
    three("（1）%s；" % (PW("2", "3") + "=8"),
          "（2）%s；" % (_pe("e", m) + "=" + m),
          "（3）%s；" % (_pe("27", "-1", "3") + "=" + _frac("1", "3")))
    three("（4）%s；" % (LOG("9", "2") + "=2"),
          "（5）%s；" % (LG(n) + "=2.3"),
          "（6）%s．" % (LOG(_frac("1", "8"), "81") + "=-4"))
    item("2. 求下列各式的值：")
    four("（1）%s；" % (LOG("5", "25")),
         "（2）%s；" % (LOG("10", "0.1")),
         "（3）%s；" % (LN(_frac("1", "e"))),
         "（4）%s．" % (LG("0.001")))
    item("3. 求下列各式中%s的值：" % x)
    four("（1）%s；" % (LOG("2", x) + "=-3"),
         "（2）%s；" % (LOG("49", x) + "=4"),
         "（3）%s；" % (LG("0.000&#8201;01") + "=" + x),
         "（4）%s．" % (LN(_rt("", "e")) + "=-" + x))

    # ================================================ 书内页 124（1-based 131）
    raw(_h2crop(131, (54, 57, 178, 85), "h2-p131-4_3_2.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))
    para("在引入对数之后，自然应研究对数的运算性质．你认为可以怎样研究？")

    box("explore", "探究",
        "我们知道了对数与指数间的关系，能否利用指数幂运算性质得出相应的对数运算性质呢？")

    deriv([("设", "%s=%s，%s=%s，" % (M, _pe(a, m), N, _pe(a, n))),
           ("因为", "%s=%s，" % (_pe(a, m) + _pe(a, n), _pe(a, m + "+" + n))),
           ("所以", "%s=%s．" % (M + N, _pe(a, m + "+" + n)))])
    para("根据对数与指数间的关系可得")
    eq("%s=%s，%s=%s，" % (LOG(a, M), m, LOG(a, N), n))
    eq("%s=%s．" % (LOG(a, "(%s%s)" % (M, N)), m + "+" + n))
    para("这样，就得到了对数的一个运算性质：")
    eq("%s=%s．" % (LOG(a, "(%s%s)" % (M, N)), LOG(a, M) + "+" + LOG(a, N)))
    para("同样地，同学们可以仿照上述过程，由 %s 和 %s，自己推出对数运算的其他性质．"
         % (_pe(a, m) + "÷" + _pe(a, n) + "=" + _pe(a, m + "-" + n),
            _pe("(%s)" % _pe(a, m), n) + "=" + _pe(a, m + n)))
    para("于是，我们得到如下的对数运算性质．")
    raw('<div class="lawbox">'
        '<p>如果 <i>a</i>&gt;0，且 <i>a</i>≠1，<i>M</i>&gt;0，<i>N</i>&gt;0，那么</p>'
        '<p>（1）%s；</p>'
        '<p>（2）%s；</p>'
        '<p>（3）%s．</p></div>'
        % (LOG(a, "(%s%s)" % (M, N)) + "=" + LOG(a, M) + "+" + LOG(a, N),
           LOG(a, _frac(M, N)) + "=" + LOG(a, M) + "-" + LOG(a, N),
           LOG(a, PW(M, n)) + "=" + n + LOG(a, M) + "（" + n + "∈" + '<i>R</i>' + "）"))

    ex("3", "求下列各式的值：")
    two("（1）%s；" % (LG(_rt(3, "100"))), "（2）%s．" % (LOG("2", "(%s×%s)" % (PW("4", "7"), PW("2", "5")))))
    sol("（1）%s=%s=%s；" % (LG(_rt(3, "100")), LG(_pe("100", "1", "3")), _frac("1", "3") + LG("100") + "=" + _frac("2", "3")))
    sol("（2）%s" % (LOG("2", "(%s×%s)" % (PW("4", "7"), PW("2", "5")))))
    eq("=%s+%s" % (LOG("2", PW("4", "7")), LOG("2", PW("2", "5"))))
    eq("=7%s+5%s" % (LOG("2", "4"), LOG("2", "2")))
    eq("=7×2+5×1")
    eq("=19．")

    # ================================================ 书内页 125（1-based 132）
    ex("4", "用 %s，%s，%s 表示 %s．"
       % (LN(x), LN(y), LN("z"), LN(_frac(_pe(x, "2") + _rt("", y), _rt(3, "z")))))
    sol("%s=%s" % (LN(_frac(_pe(x, "2") + _rt("", y), _rt(3, "z"))),
                   LN("(%s)" % (_pe(x, "2") + _rt("", y))) + "-" + LN(_rt(3, "z"))))
    eq("=%s+%s-%s" % (LN(_pe(x, "2")), LN(_rt("", y)), LN(_rt(3, "z"))))
    eq("=2%s+%s%s-%s%s" % (LN(x), _frac("1", "2"), LN(y), _frac("1", "3"), LN("z")))

    para("数学史上，人们经过大量的努力，制作了常用对数表和自然对数表，只要通过查表就能求出任意"
         "正数的常用对数或自然对数．现在，利用计算工具，也可以直接求出任意正数的常用对数或自然"
         "对数．这样，如果能将其他底的对数转换为以 10 或 e 为底的对数，就能方便地求出这些对数．")

    boxp("explore", "探究", [
        "（1）利用计算工具求 %s，%s 的近似值；" % (LN("2"), LN("3")),
        "（2）根据对数的定义，你能利用 %s，%s 的值求 %s 的值吗？" % (LN("2"), LN("3"), LOG("2", "3")),
        "（3）根据对数的定义，你能用 %s，%s 表示 %s(%s&gt;0，且 %s≠1；%s&gt;0；%s&gt;0，"
        "且 %s≠1) 吗？" % (LOG(a, b), LOG(a, c), LOG(b, c), a, a, b, c, c),
    ])

    deriv([("设", "%s=%s，则 %s=%s，于是" % (LOG(c, b), x, _pe(a, x), b)),
           ("根据性质（3）得", "%s=%s，即" % (x + "·" + LOG(c, a), LOG(c, b)))])

    raw('<div class="lawbox">'
        '<p>%s=%s&#8195;(%s&gt;0，且 %s≠1；%s&gt;0；%s&gt;0，且 %s≠1)．</p></div>'
        % (LOG(b, c), _frac(LOG(c, b), LOG(c, a)), a, a, b, c, c))

    para('我们把上式叫做<b class="kw">对数换底公式</b>．')

    para("在 4.2.1 的问题 1 中，求经过多少年 B 地景区的游客人次是 2001 年的 2 倍，就是计算 "
         "%s 的值．由换底公式，可得" % (x + "=" + LOG("1.11", "2")))
    eq("%s=%s=%s．" % (x, LOG("1.11", "2"), _frac(LG("2"), LG("1.11"))))
    para("利用计算工具，可得")
    eq("%s=%s≈6.64≈7．" % (x, _frac(LG("2"), LG("1.11"))))
    para("由此可得，大约经过 7 年，B 地景区的游客人次就达到 2001 年的 2 倍．类似地，可以求出游客"
         "人次是 2001 年的 3 倍，4 倍，…所需要的年数．")

    # ================================================ 书内页 126（1-based 133）
    ex("5", "尽管目前人类还无法准确预报地震，但科学家通过研究，已经对地震有所了解，例如，地震时"
            "释放出的能量 %s(单位：焦耳)与地震里氏震级 %s 之间的关系为" % (E, M))
    eq("%s=%s．" % (LG(E), "4.8+1.5" + M))
    para("2011 年 3 月 11 日，日本东北部海域发生里氏 9.0 级地震，它所释放出来的能量是 2008 年 "
         "5 月 12 日我国汶川发生里氏 8.0 级地震的多少倍（精确到 1）？")

    sol("设里氏 9.0 级和 8.0 级地震的能量分别为 %s 和 %s．" % (SB(E, "1"), SB(E, "2")))
    para("由 %s=%s，可得" % (LG(E), "4.8+1.5" + M))
    eq("%s=%s，" % (LG(SB(E, "1")), "4.8+1.5×9.0"))
    eq("%s=%s．" % (LG(SB(E, "2")), "4.8+1.5×8.0"))
    para("于是，%s" % (LG(_frac(SB(E, "1"), SB(E, "2")))))
    eq("=%s-%s" % (LG(SB(E, "1")), LG(SB(E, "2"))))
    eq("=(4.8+1.5×9.0)-(4.8+1.5×8.0)=1.5．")
    para("利用计算工具可得，%s．" % (_frac(SB(E, "1"), SB(E, "2")) + "=" + _pe("10", "1.5") + "≈32"))
    para("虽然里氏 9.0 级地震与里氏 8.0 级地震仅相差 1 级，但前者释放出来的能量却是后者的约 32 倍．")

    note("想一想，为什么两次地震的里氏震级仅差 1 级，而释放的能量却相差那么多呢？")

    drill("练习")
    item("1. 求下列各式的值：")
    four("（1）%s；" % (LOG("2", "(27×%s)" % PW("9", "2"))),
         "（2）%s；" % (LG("5") + "+" + LG("2")),
         "（3）%s；" % (LN("3") + "+" + LN(_frac("1", "3"))),
         "（4）%s．" % (LOG("5", "3") + "-" + LOG("5", "15")))
    item("2. 用 %s，%s，%s 表示下列各式：" % (LG(x), LG(y), LG("z")))
    four("（1）%s；" % (LG(x + y + "z")), "（2）%s；" % (LG(_frac(x + PW(y, "2"), "z"))),
         "（3）%s；" % (LG(_frac(x, PW(y, "3") + "z"))), "（4）%s．" % (LG(_frac(_rt("", x), PW(y, "2") + "z"))))
    item("3. 化简下列各式：")
    two("（1）%s；" % (LOG("2", "3") + "×" + LOG("3", "4") + "×" + LOG("4", "5") + "×" + LOG("5", "2")),
        "（2）2(%s+%s)(%s+%s)．" % (LOG("3", x), LOG("3", y), LOG("2", x), LOG("2", y)))

    raw('<div class="drill"><h2>习题 4.3</h2></div>')
    grp("复习巩固")
    item("1. 把下列指数式写成对数式，对数式写成指数式：")
    four("（1）%s；" % (PW("3", x) + "=1"), "（2）%s；" % (PW("4", x) + "=" + _frac("1", "6")),
         "（3）%s；" % (PW("10", x) + "=6"), "（4）%s；" % (_pe("e", x) + "=25"))
    four("（5）%s；" % (x + "=" + LOG("2", "7")), "（6）%s；" % (x + "=" + LOG(_frac("1", "3"), "2")),
         "（7）%s；" % (x + "=" + LG("0.3")), "（8）%s．" % (x + "=" + LN(_rt(3, "3"))))

    # ================================================ 书内页 127（1-based 134）
    item("2. 选择题")
    raw('<p class="sub">（1）使式子 %s 有意义的%s的取值范围是（　　）．</p>'
        % (LOG("2<i>x</i>-1", "(2-" + x + ")"), x))
    four("（A）%s&gt;2" % x, "（B）%s&lt;2" % x,
         "（C）%s&lt;%s&lt;2" % (_frac("1", "2"), x),
         "（D）%s&lt;%s&lt;2，且 %s≠1" % (_frac("1", "2"), x, x))
    para('（2）若 %s 与 %s 互为相反数，则（　　）．' % (LG(a) + "(" + a + "&gt;0)", LG(b) + "(" + b + "&gt;0)"))
    four("（A）%s=0" % (a + "+" + b), "（B）%s=0" % (a + "-" + b),
         "（C）%s=1" % (a + b), "（D）%s=1" % _frac(a, b))

    item("3. 求下列各式的值：")
    three("（1）%s；" % (LOG("2", "6") + "-" + LOG("2", "3")),
          "（2）%s；" % (LG("5") + "-" + LG("2")),
          "（3）%s；" % (LG(_frac("1", "4")) + "-" + LG("25")))
    three("（4）%s；" % ("2" + LOG("5", "25") + "-" + "3" + LOG("2", "64")),
          "（5）%s；" % (LOG("2", "(%s)" % PW("2", "5"))),
          "（6）%s．" % (LOG("2", "25") + "×" + LOG("3", "4") + "×" + LOG("5", "9")))
    item("4. 求满足下列条件的%s的值：" % x)
    two("（1）%s；" % (LN(x) + "=" + LN(a) + "+" + LN(b)),
        "（2）%s；" % (LG(x) + "=3" + LG(n) + "-" + LG(m)))
    two("（3）%s；" % (LOG(a, x) + "=" + _frac("1", "2") + LOG(a, b) + "-" + LOG(a, c)),
        "（4）%s．" % (LOG(x, "[" + LOG("2", "(" + LOG("3", x) + ")") + "]") + "=0"))

    grp("综合运用")
    item("5. 已知 %s，%s，求下列各式的值：" % (LG("2") + "=" + a, LG("3") + "=" + b))
    four("（1）%s；" % (LG("6")), "（2）%s；" % (LOG("4", "4")), "（3）%s；" % (LOG("2", "12")),
         "（4）%s．" % (LG(_frac("3", "2"))))

    item("6. 求满足下列条件的各式的值：")
    two("（1）若 %s，求 %s 的值；" % (x + LOG("3", "4") + "=1", PW("4", x) + "+" + PW("4", "-" + x)),
        "（2）若 %s=%s，求 %s 的值．" % ("f(" + x + ")", PW("3", x), "f(" + LOG("3", "2") + ")"))

    item("7. 证明：")
    two("（1）%s；" % (LOG(a, b) + "·" + LOG(b, c) + "·" + LOG(c, a) + "=1"),
        "（2）%s．" % (LOG(_pe(a, m), _pe(b, n)) + "=" + _frac(n, m) + LOG(a, b)))

    item("8. 某地 GDP 的年平均增长率为 6.5%，按此增长率，多少年后该地 GDP 会翻两番？")

    grp("拓广探索")
    item("9. 我们可以把 %s 看作每天的“进步”率都是 1%%，一年后是 %s；而把 %s 看作每天的"
         "“落后”率都是 1%%，一年后是 %s．利用计算工具计算并回答下列问题："
         % (_pe("(1+1%%)", "365"), _pe("1.01", "365"), _pe("(1-1%%)", "365"), _pe("0.99", "365")))
    item("（1）一年后“进步”的是“落后”的多少倍？")
    item("（2）大约经过多少天后“进步”的分别是“落后”的 10 倍、100 倍、1&#8201;000 倍？")
    item("10. 酒驾是严重危害交通安全的违法行为．为了保障交通安全，根据国家有关规定：100 mL 血液"
         "中酒精含量达到 20～79 mg 的驾驶员即为酒后驾车，80 mg 及以上认定为醉酒驾车．假设某驾"
         "驶员喝了一定量的酒后，其血液中的酒精含量上升到了 1 mg/mL．如果在停止喝酒以后，他血液"
         "中酒精含量会以每小时 30%% 的速度减少，那么他至少经过几个小时才能驾驶？")

    return out


def _reshape_44(blocks):
    """4.4 对数函数（书内页 130–141，1-based 137–148）：整节手写。

    这一节的麻烦有三处：
    - 碳 14 那段的对数记号是 log 带双角标（底数 1/2、指数 1/5730），两个角标同时是
      分式，竖式分式在双角标下糊成一团，改用斜杠分式 log_{1/2}^{1/5730}y。
    - 表 4.4-1/3/4/5 是纯数据表，用 HTML 表格；表 4.4-2 里含两幅小图象，只能整幅裁图。
    - 教材把「表 + 图」两两并排（表 4.4-1 与图 4.4-2、图 4.4-4 与表 4.4-2、
      表 4.4-3 与图 4.4-5、表 4.4-4 与图 4.4-6、表 4.4-5 与图 4.4-7），用 div.fig2。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def two(a, b):
        raw('<p class="sub q12"><span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b))

    def three(a, b, c2):
        raw('<p class="sub qn3"><span class="qcol">%s</span><span class="qcol">%s</span>'
            '<span class="qcol">%s</span></p>' % (a, b, c2))

    def four(a, b, c2, d):
        raw('<p class="sub qn4"><span class="qcol">%s</span><span class="qcol">%s</span>'
            '<span class="qcol">%s</span><span class="qcol">%s</span></p>' % (a, b, c2, d))

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def eqs(h):
        raw('<p class="eqstack">%s</p>' % h)

    def box(kind, label, h):
        raw('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>' % (kind, label, h))

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">例 %s</span><span class="stem">%s</span></p></div>'
            % (no, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def solx(h):
        raw('<p class="sol">%s</p>' % h)

    def drill(name):
        raw('<div class="drill"><h2>%s</h2></div>' % name)

    def grp(name):
        raw('<p class="grp">%s</p>' % name)

    def deriv(rows):
        html = "".join('<div class="deriv"><span>%s</span><span>%s</span></div>' % r for r in rows)
        raw(html)

    def figin(name, alt):
        return '<img src="img/%s" alt="%s">' % (name, alt)

    def figside(name, cap, alt):
        raw('<aside class="figside"><figure class="fig">%s</figure><p class="figcap">%s</p></aside>'
            % (figin(name, alt), cap))

    def figdown(name, cap, alt, cls=""):
        c = " " + cls if cls else ""
        raw('<figure class="fig%s">%s<p class="figcap">%s</p></figure>'
            % (c, figin(name, alt), cap))

    def figcell(inner):
        return '<div class="figcell">%s</div>' % inner

    def figrow(a, b):
        raw('<div class="fig2">%s%s</div>' % (a, b))

    def tabcap(h):
        raw('<p class="tabcap">%s</p>' % h)

    def ntab(rows, cls="", head=True):
        body = []
        for i, r in enumerate(rows):
            tag = "th" if (head and i == 0) else "td"
            body.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, c2, tag) for c2 in r))
        raw('<table class="ntab %s">%s</table>' % (cls, "".join(body)))

    x = '<i>x</i>'
    y = '<i>y</i>'
    a = '<i>a</i>'
    b = '<i>b</i>'
    m = '<i>m</i>'
    n = '<i>n</i>'
    t = '<i>t</i>'
    w = '<i>w</i>'
    v = '<i>v</i>'
    M = '<i>M</i>'
    N = '<i>N</i>'
    E = '<i>E</i>'
    O = '<i>O</i>'
    Q = '<i>Q</i>'
    I = '<i>I</i>'
    k = '<i>k</i>'
    f = '<i>f</i>'
    g = '<i>g</i>'
    P_ = '<i>P</i>'
    x0 = x + "<sub>0</sub>"
    y0 = y + "<sub>0</sub>"
    nbsp = "&#8201;"

    def PW(base, e):
        return "%s<sup>%s</sup>" % (base, e)

    def SB(base, e):
        return "%s<sub>%s</sub>" % (base, e)

    def LOG(base, arg):
        return '<span class="nw">log<sub>%s</sub>&#8201;</span>%s' % (base, arg)

    def LG(arg):
        return 'lg&#8201;%s' % arg

    def LN(arg):
        return 'ln&#8201;%s' % arg

    def LOGS(base, arg):
        """底数本身是分式时用斜杠写在角标里：竖式分式在 subscript 里会向上凸起压行。"""
        return '<span class="nw">log<sub class="lgf">%s</sub>&#8201;</span>%s' % (base, arg)

    def LOGF(arg):
        """双角标对数 log 1/2 的 1/5730 次方（斜杠分式，竖式在双角标下不可读）。"""
        return 'log<sub class="lgf">1/2</sub><sup class="lgf">1/5730</sup>&#8201;%s' % arg

    HALF = "(" + _frac("1", "2") + ")"
    HALF5730 = '<span class="nw">%s</span>' % PW(HALF, '<span class="lgf">%s/5730</span>' % x)

    # ================================================ 书内页 130（1-based 137）
    para("在 4.2 节中，我们用指数函数模型研究了呈指数增长或衰减变化规律的问题．对这样的问题，"
         "在引入对数后，我们还可以从另外的角度，对其蕴含的规律作进一步的研究．")

    raw(_h2crop(137, (54, 236, 212, 270), "h2-p137-4_4_1.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    box("think", "思考",
        "在 4.2.1 的问题 2 中，我们已经研究了死亡生物体内碳 14 的含量 %s 随死亡时间 %s 的变化而"
        "衰减的规律．反过来，已知死亡生物体内碳 14 的含量，如何得知它死亡了多长时间呢？"
        "进一步地，死亡时间 %s 是碳 14 的含量 %s 的函数吗？" % (y, x, x, y))

    figside("fig-4-4-1.png", "图 4.4-1", "过 y 轴正半轴上一点作 x 轴的平行线，与指数函数图象有唯一交点")

    para("根据指数与对数的关系，由 %s=%s（%s≥0）得到 %s=%s（0&lt;%s≤1）．如图 4.4-1，"
         "过 %s 轴正半轴上任意一点（0，%s）（0&lt;%s≤1）作 %s 轴的平行线，与 %s=%s（%s≥0）"
         "的图象有且只有一个交点（%s，%s）．这就说明，对于任意一个 %s∈（0，1］，通过对应关系 "
         "%s=%s，在［0，+∞）上都有唯一确定的数 %s 和它对应，所以 %s 也是 %s 的函数．也就是说，"
         "函数 %s=%s，%s∈（0，1］刻画了时间 %s 随碳 14 含量 %s 的衰减而变化的规律．"
         % (y, HALF5730, x, x, LOGF(y), y, y, y0, y0, x, y, HALF5730, x, x0, y0, y,
            x, LOGF(y), x, x, y, x, LOGF(y), y, x, y))

    para("同样地，根据指数与对数的关系，由 %s=%s（%s&gt;0，且 %s≠1）可以得到 %s=%s"
         "（%s&gt;0，且 %s≠1），%s 也是 %s 的函数．通常，我们用 %s 表示自变量，%s 表示函数．"
         "为此，将 %s=%s（%s&gt;0，且 %s≠1）中的字母 %s 和 %s 对调，写成 %s=%s"
         "（%s&gt;0，且 %s≠1）．"
         % (y, _pe(a, x), a, a, x, LOG(a, y), a, a, x, y, x, y, x, LOG(a, y), a, a, x, y,
            y, LOG(a, x), a, a))

    para("一般地，函数 %s=%s（%s&gt;0，且 %s≠1）叫做对数函数（logarithmic function），"
         "其中 %s 是自变量，定义域是（0，+∞）．" % (y, LOG(a, x), a, a, x))

    ex("1", "求下列函数的定义域：")
    two("（1）%s=%s；" % (y, LOG("3", PW(x, "2"))),
        "（2）%s=%s（%s&gt;0，且 %s≠1）．" % (y, LOG(a, "(4-%s)" % x), a, a))

    sol("（1）因为 %s&gt;0，即 %s≠0，所以函数 %s=%s 的定义域是" % (PW(x, "2"), x, y, LOG("3", PW(x, "2"))))
    eq("｛%s｜%s≠0｝．" % (x, x))
    solx("（2）因为 4-%s&gt;0，即 %s&lt;4，所以函数 %s=%s 的定义域是" % (x, x, y, LOG(a, "(4-%s)" % x)))
    eq("｛%s｜%s&lt;4｝．" % (x, x))

    # ================================================ 书内页 131（1-based 138）
    ex("2", "假设某地初始物价为 1，每年以 5%% 的增长率递增，经过 %s 年后的物价为 %s．" % (t, w))
    item("（1）该地的物价经过几年后会翻一番？")
    item("（2）填写下表，并根据表中的数据，说明该地物价的变化规律．")

    ntab([["物价 " + w, "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
          ["年数 " + t] + ["&#160;"] * 10], "t44b")

    sol("（1）由题意可知，经过 %s 年后物价 %s 为" % (t, w))
    eq("%s=%s，即 %s=%s（%s∈［0，+∞））．"
       % (w, PW("(1+5%)", t), w, PW("1.05", t), t))
    solx("由对数与指数间的关系，可得")
    eq("%s=%s，%s∈［1，+∞）．" % (t, LOG("1.05", w), w))
    solx("由计算工具可得，当 %s=2 时，%s≈14．" % (w, t))
    solx("所以，该地区的物价大约经过 14 年后会翻一番．")
    solx("（2）根据函数 %s=%s，%s∈［1，+∞），利用计算工具，可得下表：" % (t, LOG("1.05", w), w))
    ntab([["物价 " + w, "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
          ["年数 " + t, "0", "14", "23", "28", "33", "37", "40", "43", "45", "47"]], "t44b",
         head=False)
    solx("由表中的数据可以发现，该地区的物价随时间的增长而增长，但大约每增加 1 所需要的年数在"
         "逐渐缩小．")

    drill("练习")
    item("1. 求下列函数的定义域：")
    two("（1）%s=%s；" % (y, LN("(1-%s)" % x)),
        "（2）%s=%s；" % (y, _frac("1", LG(x))))
    two("（3）%s=%s；" % (y, LOG("7", _frac("1", "1-3" + x))),
        "（4）%s=%s（%s&gt;0，且 %s≠1）．" % (y, LOG(a, "|" + x + "|"), a, a))
    item("2. 画出下列函数的图象：")
    two("（1）%s=%s；" % (y, LG(PW("10", x))),
        "（2）%s=%s．" % (y, PW("10", "lg&#8201;" + x)))
    item("3. 已知集合 A=｛1，2，3，4，…｝，集合 B=｛2，4，6，8，10，…｝，下列表达式能建立从"
         "集合 A 到集合 B 的函数关系的是______．")
    four("① %s=%s；" % (y, PW("2", x)),
         "② %s=%s；" % (y, PW(x, "2")),
         "③ %s=%s；" % (y, LOG("2", x)),
         "④ %s=2%s．" % (y, x))

    # ================================================ 书内页 132（1-based 139）
    raw(_h2crop(139, (54, 55, 246, 91), "h2-p139-4_4_2.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    para("与研究指数函数一样，我们首先画出其图象，然后借助图象研究其性质．不妨先画函数 "
         "%s=%s 的图象．请同学们完成 %s，%s 的对应值表 4.4-1，并用描点法画出函数 %s=%s 的"
         "图象（图 4.4-2）．" % (y, LOG("2", x), x, y, y, LOG("2", x)))

    t1 = ('<div class="figcell"><p class="tabcap">表 4.4-1</p><table class="ntab t441">'
          '<tr><th>%s</th><th>%s</th></tr>'
          '<tr><td>0.5</td><td>-1</td></tr>'
          '<tr><td>1</td><td>0</td></tr>'
          '<tr><td>2</td><td>1</td></tr>'
          '<tr><td>4</td><td></td></tr>'
          '<tr><td>6</td><td></td></tr>'
          '<tr><td>8</td><td></td></tr>'
          '<tr><td>12</td><td></td></tr>'
          '<tr><td>16</td><td></td></tr>'
          '</table></div>' % (x, y))
    figrow(t1, figcell('<figure class="fig">%s<p class="figcap">图 4.4-2</p></figure>'
                       % figin("fig-4-4-2.png", "函数 y=log2 x 的图象")))

    box("think", "思考",
        "我们知道，底数互为倒数的两个指数函数的图象关于 %s 轴对称．对于底数互为倒数的两个"
        "对数函数，比如 %s=%s 和 %s=%s，它们的图象是否也有某种对称关系呢？可否利用其中一个"
        "函数的图象画出另一个函数的图象？"
        % (y, y, LOG("2", x), y, LOGS("1/2", x)))

    figside("fig-4-4-3.png", "图 4.4-3", "底数互为倒数的两个对数函数图象关于 x 轴对称")

    para("利用换底公式，可以得到 %s=%s=-%s．因为点（%s，%s）与点（%s，-%s）关于 %s 轴对称，"
         "所以 %s=%s 图象上任意一点 %s（%s，%s）关于 %s 轴的对称点 %s（%s，-%s）都在 "
         "%s=%s 的图象上，反之亦然．由此可知，底数互为倒数的两个对数函数的图象关于 %s 轴对称．"
         "根据这种对称性，就可以利用 %s=%s 的图象画出 %s=%s 的图象（图 4.4-3）．"
         % (y, LOGS("1/2", x), LOG("2", x), x, y, x, y, x, y, LOG("2", x), P_, x, y, x,
            SB(P_, "1"), x, y, y, LOGS("1/2", x), x, y, LOG("2", x), y, LOGS("1/2", x)))

    para("为了得到函数 %s=%s（%s&gt;0，且 %s≠1）的性质，我们还需要画出更多具体对数函数的"
         "图象进行观察．" % (y, LOG(a, x), a, a))

    box("explore", "探究",
        "选取底数 %s（%s&gt;0，且 %s≠1）的若干个不同的值，在同一直角坐标系内画出相应的"
        "对数函数的图象．观察这些图象的位置、公共点和变化趋势，它们有哪些共性？由此你能"
        "概括出对数函数 %s=%s（%s&gt;0，且 %s≠1）的值域和性质吗？"
        % (a, a, a, y, LOG(a, x), a, a))

    # ================================================ 书内页 133（1-based 140）
    para("如图 4.4-4，选取底数 %s 的若干值，用计算工具画图，发现对数函数 %s=%s 的图象按底数 "
         "%s 的取值，可分为 0&lt;%s&lt;1 和 %s&gt;1 两种类型．因此，对数函数的性质也可以分 "
         "0&lt;%s&lt;1 和 %s&gt;1 两种情况进行研究．" % (a, y, LOG(a, x), a, a, a, a, a))

    para("一般地，对数函数的图象和性质如表 4.4-2 所示．")

    figrow(figcell('<figure class="fig">%s<p class="figcap">图 4.4-4</p></figure>'
                   % figin("fig-4-4-4.png", "底数不同的对数函数图象")),
           figcell('<figure class="fig">%s</figure>' % figin("tab-4-4-2.png", "表 4.4-2 对数函数的图象和性质")))

    ex("3", "比较下列各题中两个值的大小：")
    three("（1）%s，%s；" % (LOG("2", "3.4"), LOG("2", "8.5")),
          "（2）%s，%s；" % (LOG("0.3", "1.8"), LOG("0.3", "2.7")),
          "（3）%s，%s（%s&gt;0，且 %s≠1）．" % (LOG(a, "5.1"), LOG(a, "5.9"), a, a))

    sol("（1）%s 和 %s 可看作函数 %s=%s 的两个函数值．因为底数 2&gt;1，对数函数 %s=%s 是"
        "增函数，且 3.4&lt;8.5，所以"
        % (LOG("2", "3.4"), LOG("2", "8.5"), y, LOG("2", x), y, LOG("2", x)))
    eqs("%s&lt;%s．" % (LOG("2", "3.4"), LOG("2", "8.5")))
    solx("（2）%s 和 %s 可看作函数 %s=%s 的两个函数值．因为底数 0.3&lt;1，对数函数 "
         "%s=%s 是减函数，且 1.8&lt;2.7，所以"
         % (LOG("0.3", "1.8"), LOG("0.3", "2.7"), y, LOG("0.3", x), y, LOG("0.3", x)))
    eqs("%s&gt;%s．" % (LOG("0.3", "1.8"), LOG("0.3", "2.7")))
    solx("（3）%s 和 %s 可看作函数 %s=%s 的两个函数值．对数函数的单调性取决于底数 %s 是"
         "大于 1 还是小于 1，因此需要对底数 %s 进行讨论．" % (LOG(a, "5.1"), LOG(a, "5.9"), y, LOG(a, x), a, a))
    solx("当 %s&gt;1 时，因为函数 %s=%s 是增函数，且 5.1&lt;5.9，所以" % (a, y, LOG(a, x)))
    eqs("%s&lt;%s；" % (LOG(a, "5.1"), LOG(a, "5.9")))
    solx("当 0&lt;%s&lt;1 时，因为函数 %s=%s 是减函数，且 5.1&lt;5.9，所以" % (a, y, LOG(a, x)))
    eqs("%s&gt;%s．" % (LOG(a, "5.1"), LOG(a, "5.9")))

    # ================================================ 书内页 134（1-based 141）
    ex("4", "溶液酸碱度的测量．")
    para("溶液酸碱度是通过 pH 计量的．pH 的计算公式为 pH=-%s，其中［%s］表示溶液中氢离子的"
         "浓度，单位是摩尔/升．" % (LG("[H<sup>+</sup>]"), "H<sup>+</sup>"))
    item("（1）根据对数函数性质及上述 pH 的计算公式，说明溶液酸碱度与溶液中氢离子的浓度之间的"
         "变化关系；")
    item("（2）已知纯净水中氢离子的浓度为［H<sup>+</sup>］=%s 摩尔/升，计算纯净水的 pH．"
         % PW("10", "-7"))

    sol("（1）根据对数的运算性质，有")
    eq("pH=-%s=%s=%s．" % (LG("[H<sup>+</sup>]"), LG(PW("[H<sup>+</sup>]", "-1")),
                          LG(_frac("1", "[H<sup>+</sup>]"))))
    para("在（0，+∞）上，随着［H<sup>+</sup>］的增大，%s 减小，相应地，%s 也减小，即 pH 减小．"
         "所以，随着［H<sup>+</sup>］的增大，pH 减小，即溶液中氢离子的浓度越大，溶液的酸性就"
         "越强．" % (_frac("1", "[H<sup>+</sup>]"), LG(_frac("1", "[H<sup>+</sup>]"))))

    note("胃酸中氢离子的浓度是 2.5×%s 摩尔/升，胃酸的 pH 是多少？" % PW("10", "-2"))

    solx("（2）当［H<sup>+</sup>］=%s 时，pH=-%s=7．所以，纯净水的 pH 是 7．"
         % (PW("10", "-7"), LG(PW("10", "-7"))))

    para("前面根据指数与对数的关系，由 %s=%s（%s≥0）得 %s=%s（0&lt;%s≤1）．由函数定义可知 "
         "%s=%s，%s∈（0，1］是一个函数．这样，由指数函数 %s=%s，%s∈［0，+∞）可得到对数函数 "
         "%s=%s，%s∈（0，1］．这个对数函数的定义域（0，1］、值域［0，+∞）分别是指数函数 "
         "%s=%s，%s∈［0，+∞）的值域和定义域．这时就说函数 %s=%s，%s∈（0，1］是函数 "
         "%s=%s，%s∈［0，+∞）的反函数（inverse function）．"
         % (y, HALF5730, x, x, LOGF(y), y, x, LOGF(y), y, y, HALF5730, x,
            x, LOGF(y), y, y, HALF5730, x, x, LOGF(y), y, y, HALF5730, x))

    para("通常，我们用 %s 表示自变量，%s 表示函数．为此，把 %s=%s 写成 %s=%s．这样，"
         "对数函数 %s=%s，%s∈（0，1］是指数函数 %s=%s，%s∈［0，+∞）的反函数．同时，"
         "指数函数 %s=%s，%s∈［0，+∞）也是对数函数 %s=%s，%s∈（0，1］的反函数．因此，"
         "指数函数 %s=%s，%s∈［0，+∞）与对数函数 %s=%s，%s∈（0，1］互为反函数，它们的"
         "定义域与值域正好互换．"
         % (x, y, x, LOGF(y), y, LOGF(x), y, LOGF(x), x, y, HALF5730, x,
            y, HALF5730, x, y, LOGF(x), x, y, HALF5730, x, y, LOGF(x), x))

    # ================================================ 书内页 135（1-based 142）
    box("explore", "探究",
        "对于指数函数 %s=%s，你能利用指数与对数间的关系，得到与之对应的对数函数吗？"
        "它们的定义域、值域之间有什么关系？它们也互为反函数吗？" % (y, PW("2", x)))

    para("一般地，指数函数 %s=%s（%s&gt;0，且 %s≠1）与对数函数 %s=%s（%s&gt;0，且 %s≠1）"
         "互为反函数，它们的定义域与值域正好互换．"
         % (y, _pe(a, x), a, a, y, LOG(a, x), a, a))

    drill("练习")
    item("1. 在同一直角坐标系中画出函数 %s=%s 和 %s=%s 的图象，并说明它们的关系．"
         % (y, LOG("3", x), y, LOGS("1/3", x)))
    item("2. 比较下列各题中两个值的大小：")
    three("（1）%s，%s；" % (LG("0.6"), LG("0.8")),
          "（2）%s，%s；" % (LOG("0.5", "6"), LOG("0.5", "4")),
          "（3）%s，%s．" % (LOG(m, "5"), LOG(m, "7")))
    item("3. 某地去年的 GDP（国内生产总值）为 3%s000 亿元人民币，预计未来 5 年的平均增长率为 "
         "6.8%%，" % nbsp)
    item("（1）设经过 %s 年达到的年 GDP 为 %s 亿元，试写出未来 5 年内，%s 关于 %s 的函数"
         "解析式；" % (x, y, y, x))
    item("（2）经过几年该地 GDP 能达到 3%s900 亿元人民币？" % nbsp)

    # ================================================ 书内页 136（1-based 143）
    raw(_h2crop(143, (54, 57, 252, 95), "h2-p143-4_4_3.png").replace('<h2 class="sub">', '<h2 class="sub tight">'))

    para("在前面的学习中我们看到，一次函数与指数函数的增长方式存在很大差异．事实上，这种差异"
         "正是不同类型现实问题具有不同增长规律的反映．因此，如果把握了不同函数增长方式的差异，"
         "那么就可以根据现实问题的增长情况，选择合适的函数模型刻画其变化规律．下面就来研究"
         "一次函数、指数函数和对数函数增长方式的差异．")

    box("explore", "探究",
        "选取适当的指数函数与一次函数，探索它们在区间［0，+∞）上的增长差异，你能描述一下"
        "指数函数增长的特点吗？")

    para("不妨以函数 %s=%s 和 %s=2%s 为例．" % (y, PW("2", x), y, x))

    para("利用信息技术，列出上述两个函数的自变量与函数值的对应值表（表 4.4-3），并在同一直角"
         "坐标系中画出它们的图象（图 4.4-5）．可以看到，函数 %s=%s 的图象有两个交点（1，2），"
         "（2，4）．在区间［0，1）上，函数 %s=%s 的图象位于 %s=2%s 的图象之上，%s&gt;2%s；"
         "在区间（1，2）上，函数 %s=%s 的图象位于 %s=2%s 的图象之下，%s&lt;2%s；在区间"
         "（2，3）上，函数 %s=%s 的图象位于 %s=2%s 的图象之上，%s&gt;2%s．这表明，虽然这两个"
         "函数在［0，+∞）上都单调递增，但它们的增长速度不同，函数 %s=2%s 的增长速度保持不变，"
         "而函数 %s=%s 的增长速度在变化．"
         % (y, PW("2", x), y, PW("2", x), y, x, PW("2", x), x, y, PW("2", x), y, x,
            PW("2", x), x, y, PW("2", x), y, x, PW("2", x), x, y, x, y, PW("2", x)))

    t3 = ('<div class="figcell"><p class="tabcap">表 4.4-3</p><table class="ntab t443">'
          '<tr><th>%s</th><th>%s</th><th>%s</th></tr>'
          % (x, y + "=" + PW("2", x), y + "=2" + x))
    t3 += "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in [
        ("0", "1", "0"), ("0.5", "1.414", "1"), ("1", "2", "2"), ("1.5", "2.828", "3"),
        ("2", "4", "4"), ("2.5", "5.657", "5"), ("3", "8", "6"), ("…", "…", "…")])
    t3 += '</table></div>'
    figrow(t3, figcell('<figure class="fig">%s<p class="figcap">图 4.4-5</p></figure>'
                       % figin("fig-4-4-5.png", "y=2^x 与 y=2x 的图象")))

    para("下面在更大的范围内，观察 %s=%s 和 %s=2%s 的增长情况．" % (y, PW("2", x), y, x))

    # ================================================ 书内页 137（1-based 144）
    para("从表 4.4-4 和图 4.4-6 可以看到，当自变量 %s 越来越大时，%s=%s 的图象就像与 %s 轴"
         "垂直一样，%s 的值快速增长；而函数 %s=2%s 的增长速度依然保持不变，与函数 %s=%s 的"
         "增长速度相比几乎微不足道．"
         % (x, y, PW("2", x), x, PW("2", x), y, x, y, PW("2", x)))

    t4 = ('<div class="figcell"><p class="tabcap">表 4.4-4</p><table class="ntab t444">'
          '<tr><th>%s</th><th>%s</th><th>%s</th></tr>'
          % (x, y + "=" + PW("2", x), y + "=2" + x))
    t4 += "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in [
        ("0", "1", "0"), ("2", "4", "4"), ("4", "16", "8"), ("6", "64", "12"),
        ("8", "256", "16"), ("10", "1" + nbsp + "024", "20"),
        ("12", "4" + nbsp + "096", "24"), ("…", "…", "…")])
    t4 += '</table></div>'
    figrow(t4, figcell('<figure class="fig">%s<p class="figcap">图 4.4-6</p></figure>'
                       % figin("fig-4-4-6.png", "y=2^x 与 y=2x 在更大范围内的增长情况")))

    para("综上所述，虽然函数 %s=%s 与 %s=2%s 在区间［0，+∞）上都单调递增，但它们的增长速度"
         "不同，而且不在同一个“档次”上．随着 %s 的增大，%s=%s 的增长速度越来越快，会超过并"
         "远远大于 %s=2%s 的增长速度．尽管在 %s 的一定变化范围内，%s 会小于 2%s，但由于 "
         "%s=%s 的增长最终会快于 %s=2%s 的增长，因此，总会存在一个 %s，当 %s&gt;%s 时，恒有 "
         "%s&gt;2%s．"
         % (y, PW("2", x), y, x, x, y, PW("2", x), y, x, x, PW("2", x), x, y, PW("2", x),
            y, x, x0, x, x0, PW("2", x), x))

    para("一般地，指数函数 %s=%s（%s&gt;1）与一次函数 %s=%s%s（%s&gt;0）的增长差异都与上述"
         "情况类似．即使 %s 的值远远大于 %s 的值，%s=%s（%s&gt;1）的增长速度最终都会大大超过 "
         "%s=%s%s（%s&gt;0）的增长速度．"
         % (y, _pe(a, x), a, y, k, x, k, k, a, y, _pe(a, x), a, y, k, x, k))

    note("指数函数不像一次函数那样按同一速度增长，而是越来越快，呈爆炸性增长．")

    box("explore", "探究",
        "选取适当的对数函数与一次函数，探索它们在区间（0，+∞）上的增长差异，你能描述一下"
        "对数函数增长的特点吗？")

    para("不妨以函数 %s=%s 和 %s=%s%s 为例．" % (y, LG(x), y, _frac("1", "10"), x))

    para("利用信息技术，列出上述两个函数的自变量与函数值的对应值表（表 4.4-5），并在同一直角"
         "坐标系中画出它们的图象（图 4.4-7）．可以看到，虽然它们在（0，+∞）上都单调递增，"
         "但增长速度存在着明显的差异．函数 %s=%s%s 的增长速度保持不变，而 %s=%s 的增长速度"
         "在变化．随着 %s 的增大，函数 %s=%s%s 的图象离 %s 轴越来越远，而函数 %s=%s 的图象"
         "越来越平缓，就像与 %s 轴平行一样．例如 %s=1，%s=2，%s=3，%s=4；而 %s×10=1，"
         "%s×100=10，%s×1%s000=100，%s×10%s000=1%s000．这说明，当 %s&gt;10，即 %s=%s&gt;1 "
         "时，%s=%s 与 %s=%s%s 相比增长得就很慢了．"
         % (y, _frac("1", "10"), x, y, LG(x), x, y, _frac("1", "10"), x, x, y, LG(x), x,
            LG("10"), LG("100"), LG("1" + nbsp + "000"), LG("10" + nbsp + "000"),
            _frac("1", "10"), _frac("1", "10"), _frac("1", "10"), nbsp,
            _frac("1", "10"), nbsp, nbsp, x, y, LG(x), y, LG(x), y, _frac("1", "10"), x))

    # ================================================ 书内页 138（1-based 145）
    t5 = ('<div class="figcell"><p class="tabcap">表 4.4-5</p><table class="ntab t445">'
          '<tr><th>%s</th><th>%s</th><th>%s</th></tr>'
          % (x, y + "=" + LG(x), y + "=" + _frac("1", "10") + x))
    t5 += "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in [
        ("0", "不存在", "0"), ("10", "1", "1"), ("20", "1.301", "2"), ("30", "1.477", "3"),
        ("40", "1.602", "4"), ("50", "1.699", "5"), ("60", "1.778", "6"), ("…", "…", "…")])
    t5 += '</table></div>'
    figrow(t5, figcell('<figure class="fig">%s<p class="figcap">图 4.4-7</p></figure>'
                       % figin("fig-4-4-7.png", "y=lg x 与 y=x/10 的图象")))

    box("think", "思考",
        "如果将 %s 放大 1%s000 倍，再对函数 %s=1%s000%s 和 %s=%s%s 的增长情况进行比较，"
        "那么仍有上述规律吗？"
        % (LG(x), nbsp, y, nbsp, LG(x), y, _frac("1", "10"), x))

    para("一般地，虽然对数函数 %s=%s（%s&gt;1）与一次函数 %s=%s%s（%s&gt;0）在区间（0，+∞）"
         "上都单调递增，但它们的增长速度不同．随着 %s 的增大，一次函数 %s=%s%s（%s&gt;0）"
         "保持固定的增长速度，而对数函数 %s=%s（%s&gt;1）的增长速度越来越慢．即使 %s 的值很小，"
         "在一定范围内，%s 可能会大于 %s%s，但由于 %s 的增长最终会慢于 %s%s 的增长，因此总会"
         "存在一个 %s，当 %s&gt;%s 时，恒有 %s&lt;%s%s．"
         % (y, LOG(a, x), a, y, k, x, k, x, y, k, x, k, y, LOG(a, x), a, k,
            LOG(a, x), k, x, LOG(a, x), k, x, x0, x, x0, LOG(a, x), k, x))

    note("对数函数比较适合于描述增长速度平缓的变化规律．")

    box("explore", "探究",
        "类比上述过程，<br>（1）画出一次函数 %s=2%s，对数函数 %s=%s 和指数函数 %s=%s 的图象，"
        "并比较它们的增长差异；<br>（2）试着概括一次函数 %s=%s%s（%s&gt;0），对数函数 "
        "%s=%s（%s&gt;1）和指数函数 %s=%s（%s&gt;1）的增长差异；<br>（3）讨论交流“直线上升”"
        "“对数增长”“指数爆炸”的含义．"
        % (y, x, y, LG(x), y, PW("2", x), y, k, x, k, y, LOG(a, x), a, y, _pe(b, x), b))

    # ================================================ 书内页 139（1-based 146）
    drill("练习")
    item("1. 三个变量 %s，%s，%s 随变量 %s 变化的数据如下表："
         % (SB(y, "1"), SB(y, "2"), SB(y, "3"), x))
    figdown("p146-q1tab.png", "", "三个变量随 x 变化的数据表")
    item("其中关于 %s 呈指数增长的变量是______．" % x)
    item("2. （1）（2）（3）分别是函数 %s=%s 和 %s=5%s 在不同范围的图象，借助计算工具估算出使 "
         "%s&gt;5%s 的 %s 的取值范围（精确到 0.01）．"
         % (y, PW("3", x), y, x, PW("3", x), x, x))
    figdown("p146-q2figs.png", "（第 2 题）", "y=3^x 与 y=5x 在不同范围的图象")
    item("3. 如图，对数函数 %s=%s 的图象与一次函数 %s=%s（%s）的图象有 A，B 两个公共点，"
         "求一次函数 %s=%s（%s）的解析式．" % (y, LG(x), y, f, x, y, f, x))
    figdown("p146-q3figs.png", "", "第 3 题与第 4 题的图象")
    item("4. 函数 %s=%s（%s）的图象如图所示，则 %s=%s（%s）可能是（　　）．" % (y, f, x, y, f, x))
    two("（A）%s=1-%s，%s∈（0，+∞）" % (y, PW(x, "-1"), x),
        "（B）%s=%s-%s，%s∈（0，+∞）" % (y, _frac("3", "2"), PW("(" + _frac("1", "2") + ")", x), x))
    two("（C）%s=%s" % (y, LN(x)),
        "（D）%s=%s-1，%s∈（0，+∞）" % (y, x, x))

    # ================================================ 书内页 140（1-based 147）
    raw('<div class="drill"><h2>习题 4.4</h2></div>')
    grp("复习巩固")
    item("1. 求下列函数的定义域：")
    two("（1）%s=%s；" % (y, _rt("3", LOG("2", x))),
        "（2）%s=%s．" % (y, _rt("", LOG("0.5", "(4%s-3)" % x))))
    item("2. 比较满足下列条件的两个正数 %s，%s 的大小：" % (m, n))
    two("（1）%s&lt;%s；" % (LOG("3", m), LOG("3", n)),
        "（2）%s&lt;%s；" % (LOG("0.3", m), LOG("0.3", n)))
    two("（3）%s&lt;%s（0&lt;%s&lt;1）；" % (LOG(a, m), LOG(a, n), a),
        "（4）%s&gt;%s（%s&gt;1）．" % (LOG(a, m), LOG(a, n), a))
    item("3. 假设在不考虑空气阻力的条件下，火箭的最大速度 %s（单位：m/s）和燃料的质量 %s"
         "（单位：kg）、火箭（除燃料外）的质量 %s（单位：kg）的函数关系是 %s=2%s000"
         "%s．当燃料质量是火箭质量的多少倍时，火箭的最大速度可达到 12 km/s？"
         % (v, M, m, v, nbsp, LN("(1+%s)" % _frac(M, m))))
    figside("p147-q4fig.png", "", "三条对数函数图象")

    item("4. 函数 %s=%s，%s=%s，%s=%s 的图象如图所示，" % (y, LOG("2", x), y, LOG("5", x), y, LG(x)))
    item("（1）试说明哪个函数对应于哪个图象，并解释为什么；")
    item("（2）以已有图象为基础，在同一直角坐标系中画出 %s=%s，%s=%s，%s=%s 的图象；"
         % (y, LOGS("1/2", x), y, LOGS("1/5", x), y, LOGS("1/10", x)))
    item("（3）从（2）的图中你发现了什么？")
    item("5. 大西洋鲑鱼每年都要逆流而上，游回产地产卵．研究鲑鱼的科学家发现鲑鱼的游速 %s"
         "（单位：m/s）可以表示为 %s，其中 %s 表示鱼的耗氧量的单位数．"
         % (v, '<span class="nw">%s</span>' % (v + "=" + _frac("1", "2") + LOG("3", _frac(O, "100"))), O))
    item("（1）当一条鱼的耗氧量是 2%s700 个单位时，它的游速是多少？" % nbsp)
    item("（2）计算一条鱼静止时耗氧量的单位数．")
    item("6. 在 2 h 内将某种药物注射进患者的血液中．在注射期间，血液中的药物含量呈线性增加；"
         "停止注射后，血液中的药物含量呈指数衰减．能反映血液中药物含量 %s 随时间 %s 变化的"
         "图象是（　　）．" % (Q, t))
    figdown("p147-q6figs.png", "", "四种药物含量随时间变化的图象")

    grp("综合运用")
    item("7. 判断下列各对函数是否互为反函数．若是，则求出它们的定义域和值域：")
    two("（1）%s=%s，%s=%s；" % (y, LN(x), y, _pe("e", x)),
        "（2）%s=-%s，%s=%s．" % (y, LOG(a, x), y, PW("(" + _frac("1", a) + ")", x)))

    # ================================================ 书内页 141（1-based 148）
    item("8. 设 %s=%s（%s）表示摄氏温度为 %s 时，华氏温度为 %s，" % (y, f, x, x, y))
    item("（1）如果函数 %s=%s（%s）的反函数是 %s=%s（%s），那么 %s=%s（%s）表示什么？"
         % (y, f, x, y, g, x, y, g, x))
    item("（2）如果 %s（30）=86，那么求 %s（86），并说明其实际意义．" % (f, g))
    item("9. 某地由于人们健康水平的不断提高，某种疾病的患病率正以每年 15%% 的比例降低．"
         "要将当前的患病率降低一半，需要多少年？")
    item("10. 声强级 %s（单位：dB）由公式" % SB("L", I))
    eq("%s=10%s" % (SB("L", I), LG(_frac(I, PW("10", "-12")))))
    item("给出，其中 %s 为声强（单位：W/m%s）．" % (I, PW("", "2")))
    item("（1）一般正常人听觉能忍受的最高声强为 1 W/m%s，能听到的最低声强为 %s W/m%s．"
         "求人听觉的声强级范围．" % (PW("", "2"), PW("10", "-12"), PW("", "2")))
    item("（2）平时常人交谈时的声强约为 %s W/m%s，求其声强级．" % (PW("10", "-6"), PW("", "2")))
    item("11. 假设有一套住房的房价从 2002 年的 20 万元上涨到 2012 年的 40 万元．下表给出了两种"
         "价格增长方式，其中 %s 是按直线上升的房价，%s 是按指数增长的房价，%s 是 2002 年以来"
         "经过的年数．" % (SB("P", "1"), SB("P", "2"), t))
    figdown("p148-q11tab.png", "", "两种价格增长方式的数据表")
    item("（1）求函数 %s=%s（%s）的解析式；" % (SB("P", "1"), f, t))
    item("（2）求函数 %s=%s（%s）的解析式；" % (SB("P", "2"), g, t))
    item("（3）完成上表空格中的数据，并在同一直角坐标系中画出两个函数的图象，然后比较两种"
         "价格增长方式的差异．")

    grp("拓广探索")
    item("12. 已知 %s&lt;1，%s&lt;1，%s&lt;1，求实数 %s 的取值范围．"
         % (LOG(a, _frac("1", "2")), PW("(" + _frac("1", "2") + ")", a), PW(a, _frac("1", "2")), a))
    item("13. 比较下列各题中三个值的大小：")
    two("（1）%s，%s，%s；" % (LOG("0.2", "6"), LOG("0.3", "6"), LOG("0.4", "6")),
        "（2）%s，%s，%s．" % (LOG("2", "3"), LOG("3", "4"), LOG("4", "5")))

    return out


def _reshape_51(blocks):
    """5.1 任意角和弧度制（教材第 175–183 页）。

    机抽稿在这节崩得最厉害，按原页重写。要点：
    ① 5.1.1／5.1.2 两个小标题是正文黑体，不是标题字，直接写字，不裁图；
    ② 图 5.1-3、5.1-4 是「一组两幅 + 一个图注」的并排图，机抽把图注丢了、
       只剩一行「（1）（2）」；图 5.1-1 是左页边的绕排小图，机抽当成了行内图；
    ③ p180「公元 6 世纪…」是右栏旁注，机抽把旁注和正文按行拼成了一段
       （「穷小分析概论》中，提出角度制…」），必须拆开重排；
    ④ p181 特殊角的度数与弧度数对应表是双向填空表（度给定处弧度空、弧度给定处
       度空），机抽成了纯文字；按原表重画，空的格留空不填；
    ⑤ 例 6 的三个扇形公式、p182 的证明链是竖式分式，按原页逐行写出；
    ⑥ 换算关系（180°=π rad、1°=π/180 rad、1 rad=(180/π)°）教材画成三级框图，
       这里按三行等式排，不另做框（同一事实不重复编码）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def law(h):
        raw('<p class="law">%s</p>' % h)

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def box(tag, inner):
        out.append({"kind": "box", "tag": tag, "inner": inner})

    def cfig(page, rect, name, cap=None, cls="fig", pad=0):
        src = _crop(page, rect, name, pad=pad)
        body = '<img src="%s" alt="">' % src
        if cap:
            body += '<p class="figcap">%s</p>' % cap
        raw('<figure class="%s">%s</figure>' % (cls, body))

    def cimg(page, rect, name):
        return '<img src="%s" alt="">' % _crop(page, rect, name)

    def figrow(cells, cap):
        raw('<div class="fig2">%s</div>'
            % "".join('<div class="figcell">%s</div>' % c for c in cells))
        raw('<p class="figcap">%s</p>' % cap)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">%s</span>'
            '<span class="stem">%s</span></p></div>' % (no, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def prf(h):
        raw('<p class="sol"><span class="lead">证明：</span>%s</p>' % h)

    A = "<i>α</i>"
    B = "<i>β</i>"
    G = "<i>γ</i>"
    X = "<i>x</i>"
    Y = "<i>y</i>"
    R = "<i>R</i>"
    L = "<i>l</i>"
    S = "<i>S</i>"
    O = "<i>O</i>"
    P = "<i>P</i>"
    Q = "<i>Q</i>"
    K = "<i>k</i>"
    N = "<i>n</i>"
    r_ = "<i>r</i>"
    Z = "Z"
    fill = '<span class="fill"></span>'
    PI = "π"

    # ---------------- 引入 ----------------
    cfig(175, (86, 256, 174, 337), "s51-1.png", "图 5.1-1", "fig lft")
    para("圆周运动是一种常见的周期性变化现象．如图 5.1-1，⊙" + O + " 上的点 " + P
         + " 以 <i>A</i> 为起点做逆时针方向的旋转．如何刻画点 " + P + " 的位置变化呢？")
    para("我们知道，角可以看成一条射线绕着它的端点旋转所成的图形．在图 5.1-1 中，"
         "射线的端点是圆心 " + O + "，它从起始位置 <i>OA</i> 按逆时针方向旋转到终止"
         "位置 <i>OP</i>，形成一个角 " + A + "，射线 <i>OA</i>，<i>OP</i> 分别是角 " + A
         + " 的始边和终边．当角 " + A + " 确定时，终边 <i>OP</i> 的位置就确定了．这时，"
         "射线 <i>OP</i> 与⊙" + O + " 的交点 " + P + " 也就确定了．由此想到，可以借助"
         "角 " + A + " 的大小变化刻画点 " + P + " 的位置变化．")
    para("由初中知识可知，射线 <i>OA</i> 绕端点 " + O + " 按逆时针方向旋转一周回到"
         "起始位置，在这个过程中可以得到 0°～360° 范围内的角．如果继续旋转，那么所"
         "得到的角就超出这个范围了．所以，为了借助角的大小变化刻画圆周运动，需要先"
         "扩大角的范围．")

    # ---------------- 5.1.1 任意角 ----------------
    h2("5.1.1　任意角")
    para("现实生活中随处可见超出 0°～360° 范围的角．例如，体操中有“前空翻转体 "
         "540 度”“后空翻转体 720 度”这样的动作名称，这里不仅有超出 0°～360° 范围"
         "的角，而且旋转的方向也不相同；又如，图 5.1-2 是两个齿轮旋转的示意图，被动"
         "轮随着主动轮的旋转而旋转，而且被动轮与主动轮有相反的旋转方向．这样，<i>OA</i>"
         " 绕点 " + O + " 旋转所成的角与 <i>O</i>′<i>B</i> 绕点 <i>O</i>′ 旋转所成的角"
         "就会有不同的方向．因此，要准确地描述这些现象，不仅要知道旋转的度数，还要"
         "知道旋转的方向，这就需要对角的概念进行推广．")
    cfig(175, (360, 518, 532, 616), "s51-2.png", "图 5.1-2", "fig md")
    para("我们规定，一条射线绕其端点按逆时针方向旋转形成的角叫做正角，按顺时针"
         "方向旋转形成的角叫做负角．如果一条射线没有做任何旋转，就称它形成了一个"
         "零角．这样，零角的始边与终边重合．如果 " + A + " 是零角，那么 " + A
         + "=0°．图 5.1-3（1）中的角是一个正角，它等于 750°；图 5.1-3（2）中，正角 "
         + A + "=210°，负角 " + B + "=−150°，" + G + "=−660°．正常情况下，如果以"
         "零时为起始位置，那么钟表的时针或分针在旋转时所形成的角总是负角．")
    figrow([cimg(176, (183, 136, 283, 232), "s51-3a.png") + '<p class="figcap">（1）</p>',
            cimg(176, (316, 128, 422, 232), "s51-3b.png") + '<p class="figcap">（2）</p>'],
           "图 5.1-3")
    para("这样，我们就把角的概念推广到了任意角，包括正角、负角和零角．设角 " + A
         + " 由射线 <i>OA</i> 绕端点 " + O + " 旋转而成，角 " + B + " 由射线 <i>O</i>′"
         "<i>A</i>′ 绕端点 <i>O</i>′ 旋转而成．如果它们的旋转方向相同且旋转量相等，"
         "那么就称 " + A + "=" + B + "．")
    para("设 " + A + "，" + B + " 是任意两个角．我们规定，把角 " + A + " 的终边旋转"
         "角 " + B + "，这时终边所对应的角是 " + A + "+" + B + "．")
    para("类似于实数 <i>a</i> 的相反数是 −<i>a</i>，我们引入任意角 " + A + " 的相反"
         "角的概念．如图 5.1-4，我们把射线 <i>OA</i> 绕端点 " + O + " 按不同方向旋转"
         "相同的量所成的两个角叫做互为相反角．角 " + A + " 的相反角记为 −" + A
         + "．于是，像实数减法的“减去一个数等于加上这个数的相反数”一样，我们有")
    eq(A + "−" + B + "=" + A + "+（−" + B + "）．")
    para("这样，角的减法可以转化为角的加法．")
    figrow([cimg(176, (96, 476, 222, 588), "s51-4a.png") + '<p class="figcap">（1）</p>',
            cimg(176, (232, 476, 357, 588), "s51-4b.png") + '<p class="figcap">（2）</p>'],
           "图 5.1-4")
    para("我们通常在直角坐标系内讨论角．为了方便，使角的顶点与原点重合，角的始边"
         "与 " + X + " 轴的非负半轴重合．那么，角的终边在第几象限，就说这个角是第几"
         "象限角．例如，图 5.1-5 中的 30° 角、−120° 角分别是第一象限角和第三象限角．"
         "如果角的终边在坐标轴上，那么就认为这个角不属于任何一个象限．")
    cfig(176, (384, 452, 510, 610), "s51-5.png", "图 5.1-5", "fig sm")
    note("你能说说在直角坐标系内讨论角的好处吗？")

    box("探究", [
        {"kind": "raw", "html":
         "<p>将角按照上述方法放在直角坐标系中后，给定一个角，就有唯一的一条终边与"
         "之对应．反之，对于直角坐标系内任意一条射线 <i>OB</i>（图 5.1-6），以它为"
         "终边的角是否唯一？如果不唯一，那么终边相同的角有什么关系？</p>"
         '<div class="figcell r" style="width:46%%">%s'
         '<p class="figcap">图 5.1-6</p></div>'
         % cimg(177, (402, 92, 518, 202), "s51-6.png")},
    ])

    para("不难发现，在图 5.1-6 中，如果 −32° 角的终边是 <i>OB</i>，那么 328°，−392°，"
         "…角的终边都是 <i>OB</i>，并且与 −32° 角终边相同的这些角都可以表示成 −32° "
         "的角与 " + K + " 个（" + K + "∈" + Z + "）周角的和，如")
    eq("328°=−32°+360°（这里 " + K + "=" + fill + "），")
    eq("−392°=−32°−360°（这里 " + K + "=" + fill + "）．")
    para("设 " + S + "=｛" + B + "|" + B + "=−32°+" + K + "·360°，" + K + "∈" + Z
         + "｝，则 328°，−392° 角都是 " + S + " 的元素，−32° 角也是 " + S + " 的元素"
         "（此时 " + K + "=" + fill + "）．因此，所有与 −32° 角终边相同的角，连同 −32° "
         "角在内，都是集合 " + S + " 的元素；反过来，集合 " + S + " 的任一元素显然"
         "与 −32° 角的终边相同．")
    para("一般地，我们有：")
    law("所有与角 " + A + " 终边相同的角，连同角 " + A + " 在内，可构成一个集合")
    eq(S + "=｛" + B + "|" + B + "=" + A + "+" + K + "·360°，" + K + "∈" + Z + "｝，")
    law("即任一与角 " + A + " 终边相同的角，都可以表示成角 " + A + " 与整数个周角的和．")
    note("在直角坐标系中，角的终边绕原点旋转 360° 后回到原来的位置．因此，在直角"
         "坐标系中讨论角可以很好地表现角的“周而复始”的变化规律．")

    ex("例 1", "在 0°～360° 范围内，找出与 −950°12′ 角终边相同的角，并判定它是"
               "第几象限角．")
    sol("−950°12′=129°48′−3×360°，所以在 0°～360° 范围内，与 −950°12′ 角终边"
        "相同的角是 129°48′，它是第二象限角．")

    ex("例 2", "写出终边在 " + Y + " 轴上的角的集合．")
    sol("在 0°～360° 范围内，终边在 " + Y + " 轴上的角有两个，即 90°，270° 角"
        "（图 5.1-7）．因此，所有与 90° 角终边相同的角构成集合")
    eq("<i>S</i><sub>1</sub>=｛" + B + "|" + B + "=90°+" + K + "·360°，" + K
       + "∈" + Z + "｝，")
    para("而所有与 270° 角终边相同的角构成集合")
    eq("<i>S</i><sub>2</sub>=｛" + B + "|" + B + "=270°+" + K + "·360°，" + K
       + "∈" + Z + "｝．")
    para("于是，终边在 " + Y + " 轴上的角的集合")
    eq(S + "=<i>S</i><sub>1</sub>∪<i>S</i><sub>2</sub>=｛" + B + "|" + B
       + "=90°+" + N + "·180°，" + N + "∈" + Z + "｝．")
    cfig(177, (410, 630, 518, 735), "s51-7.png", "图 5.1-7", "fig sm")

    ex("例 3", "写出终边在直线 " + Y + "=" + X + " 上的角的集合 " + S + "．" + S
               + " 中满足不等式 −360°≤" + B + "&lt;720° 的元素 " + B + " 有哪些？")
    sol("如图 5.1-8，在直角坐标系中画出直线 " + Y + "=" + X + "，可以发现它与 " + X
        + " 轴的夹角是 45°，在 0°～360° 范围内，终边在直线 " + Y + "=" + X
        + " 上的角有两个：45°，225°．因此，终边在直线 " + Y + "=" + X + " 上的角"
        "的集合")
    eq(S + "=｛" + B + "|" + B + "=45°+" + K + "·180°，" + K + "∈" + Z + "｝．")
    cfig(178, (418, 210, 540, 343), "s51-8.png", "图 5.1-8", "fig sm")
    para(S + " 中适合不等式 −360°≤" + B + "&lt;720° 的元素 " + B + " 有")
    eq("45°−2×180°=−315°，45°−1×180°=−135°，")
    eq("45°+0×180°=45°，45°+1×180°=225°，")
    eq("45°+2×180°=405°，45°+3×180°=585°．")

    h2("练习")
    item("1.（口答）锐角是第几象限角？第一象限角一定是锐角吗？再分别就直角、钝角来"
         "回答这两个问题．")
    item("2.（口答）今天是星期三，那么 7" + K + "（" + K + "∈" + Z + "）天后的"
         "那一天是星期几？7" + K + "（" + K + "∈" + Z + "）天前的那一天是星期几？"
         "100 天后的那一天是星期几？")
    item("3. 已知角的顶点与直角坐标系的原点重合，始边与 " + X + " 轴的非负半轴重合，"
         "作出下列各角，并指出它们是第几象限角：")
    item("（1）420°；　　（2）−75°；　　（3）855°；　　（4）−510°．")
    item("4. 在 0°～360° 范围内，找出与下列各角终边相同的角，并指出它们是第几"
         "象限角：")
    item("（1）−54°18′；　　（2）395°8′；　　（3）−1&#8201;190°30′．")
    item("5. 写出与下列各角终边相同的角的集合，并找出集合中适合不等式 −720°≤" + B
         + "&lt;360° 的元素 " + B + "：")
    item("（1）1&#8201;303°18′；　　（2）−225°．")

    # ---------------- 5.1.2 弧度制 ----------------
    h2("5.1.2　弧度制")
    para("度量长度可以用米、英尺等不同的单位制，度量质量可以用千克、磅等不同的"
         "单位制．不同的单位制能给解决问题带来方便．角的度量是否也能用不同的单位制"
         "呢？能否像度量长度那样，用十进制的实数来度量角的大小呢？")
    para("我们知道，角可以用度为单位进行度量，1 度的角等于周角的 " + _frac("1", "360")
         + "．这种用度作为单位来度量角的单位制叫做角度制．")
    para("下面介绍在数学和其他科学研究中经常采用的另一种度量角的单位制——弧度制．")
    para("如图 5.1-9，射线 <i>OA</i> 绕端点 " + O + " 旋转到 <i>OB</i> 形成角 " + A
         + "．在旋转过程中，射线 <i>OA</i> 上的一点 " + P + "（不同于点 " + O
         + "）的轨迹是一条圆弧，这条圆弧对应于圆心角 " + A + "．")
    para("设 " + A + "=" + N + "°，<i>OP</i>=" + r_ + "，点 " + P + " 所形成的圆弧 "
         "<i>PP</i><sub>1</sub> 的长为 " + L + "．由初中所学知识可知 " + L + "="
         + _frac(N + PI + r_, "180") + "，于是")
    eq(_frac(L, r_) + "=" + N + "·" + _frac(PI, "180") + "．")
    cfig(179, (404, 244, 500, 324), "s51-9.png", "图 5.1-9", "fig sm")
    box("探究", [
        {"kind": "raw", "html":
         "<p>如图 5.1-10，在射线 <i>OA</i> 上任取一点 " + Q + "（不同于点 " + O
         + "），<i>OQ</i>=" + r_ + "<sub>1</sub>．在旋转过程中，点 " + Q
         + " 所形成的圆弧 <i>QQ</i><sub>1</sub> 的长为 " + L + "<sub>1</sub>．" + L
         + "<sub>1</sub> 与 " + r_ + "<sub>1</sub> 的比值是多少？你能得出什么结论？"
         "</p>"
         '<div class="figcell r" style="width:46%%">%s'
         '<p class="figcap">图 5.1-10</p></div>'
         % cimg(179, (410, 425, 502, 502), "s51-10.png")},
    ])
    para("可以发现，圆心角 " + A + " 所对的弧长与半径的比值，只与 " + A
         + " 的大小有关．也就是说，这个比值随 " + A + " 的确定而唯一确定．这就启发"
         "我们，可以利用圆的弧长与半径的关系度量圆心角．")
    para("我们规定：长度等于半径长的圆弧所对的圆心角叫做 1 <b class=\"kw\">弧度</b>"
         "（radian）的角，弧度单位用符号 rad 表示，读作弧度．")
    para("我们把半径为 1 的圆叫做单位圆．如图 5.1-11，在单位圆 " + O + " 中，"
         "<i>AB</i> 的长等于 1，∠<i>AOB</i> 就是 1 弧度的角．")
    cfig(179, (412, 594, 506, 690), "s51-11.png", "图 5.1-11", "fig sm")
    para("根据上述规定，在半径为 " + r_ + " 的圆中，弧长为 " + L + " 的弧所对的"
         "圆心角为 " + A + " rad，那么")
    eq("|" + A + "|=" + _frac(L, r_) + "．")
    para("其中，" + A + " 的正负由角 " + A + " 的终边的旋转方向决定，即逆时针旋转为"
         "正，顺时针旋转为负．当角的终边旋转一周后继续旋转，就可以得到弧度数大于 "
         "2π 或小于 −2π 的角．这样就可以得到弧度为任意大小的角．")
    law("一般地，正角的弧度数是一个正数，负角的弧度数是一个负数，零角的弧度数"
        "是 0．")
    box("探究", [
        {"kind": "raw", "html":
         "<p>角度制、弧度制都是角的度量制，它们之间应该可以换算．如何换算呢？</p>"},
    ])
    note("公元 6 世纪，印度人在制作正弦表时，曾用同一单位度量半径和圆周，孕育着"
         "最早的弧度制概念．欧拉是明确提出弧度制思想的数学家．1748 年，在他的一部"
         "划时代著作《无穷小分析概论》中，提出把圆的半径作为弧长的度量单位，使一个"
         "圆周角等于 2π 弧度，1 弧度等于周角的 " + _frac("1", "2π") + "．这一思想将"
         "线段与弧的度量统一起来，大大简化了三角公式及计算．")
    para("用角度制和弧度制来度量零角，单位不同，但量数相同（都是 0）；用角度制和"
         "弧度制度量任一非零角，单位不同，量数也不同．因为周角的弧度数是 2π，而在"
         "角度制下的度数是 360，所以")
    eq("360°=2π rad，180°=π rad，")
    eq("1°=" + _frac(PI, "180") + " rad≈0.017&#8201;45 rad．")
    para("反过来有")
    eq("1 rad=（" + _frac("180", PI) + "）°≈57.30°=57°18′．")
    para("一般地，把角度化成弧度，只需乘 " + _frac(PI, "180") + "；把弧度化成角度，"
         "只需乘 " + _frac("180", PI) + "．这样就可以进行弧度与角度的换算了．")

    ex("例 4", "按照下列要求，把 67°30′ 化成弧度：")
    item("（1）精确值；　　（2）精确到 0.001 的近似值．")
    sol("（1）因为 67°30′=（" + _frac("135", "2") + "）°，所以")
    eq("67°30′=" + _frac("135", "2") + "×" + _frac(PI, "180") + " rad="
       + _frac("3", "8") + "π rad．")
    item("（2）利用计算器有")
    raw('<figure class="fig">%s</figure>' % cimg(181, (78, 78, 420, 145), "s51-cal1.png"))
    para("因此，67°30′≈1.178 rad．")

    ex("例 5", "将 3.14 rad 换算成角度（用度数表示，精确到 0.001）．")
    sol("利用计算器有")
    raw('<figure class="fig">%s</figure>' % cimg(181, (78, 226, 344, 292), "s51-cal2.png"))
    para("179.908&#8201;747&#8201;7．")
    para("因此，3.14 rad≈179.909°．")

    para("今后用弧度制表示角时，“弧度”二字或“rad”通常略去不写，而只写该角所"
         "对应的弧度数．例如，角 " + A + "=2 就表示 " + A + " 是 2 rad 的角；sin "
         + _frac(PI, "3") + " 就表示 " + _frac(PI, "3") + " rad 的角的正弦，即")
    eq("sin " + _frac(PI, "3") + "=sin 60°=" + _frac("√3", "2") + "．")
    para("填写下列特殊角的度数与弧度数的对应表：")
    raw('<table class="ntab t51">'
        '<tr><th>度</th><td>0°</td><td>30°</td><td>45°</td><td></td><td></td>'
        '<td>120°</td><td>135°</td><td>150°</td><td></td><td></td><td>360°</td></tr>'
        '<tr><th>弧度</th><td></td><td></td><td></td><td>%s</td><td>%s</td>'
        '<td></td><td></td><td></td><td>π</td><td>%s</td><td></td></tr></table>'
        % (_frac(PI, "3"), _frac(PI, "2"), _frac("3π", "2")))
    para("角的概念推广后，在弧度制下，角的集合与实数集 <b>R</b> 之间建立起一一对应"
         "的关系：每一个角都有唯一的一个实数（等于这个角的弧度数）与它对应；反过来，"
         "每一个实数也都有唯一的一个角（即弧度数等于这个实数的角）与它对应"
         "（图 5.1-12）．")
    cfig(181, (405, 513, 532, 604), "s51-12.png", "图 5.1-12", "fig sm")

    ex("例 6", "利用弧度制证明下列关于扇形的公式：")
    raw('<p class="sub"><span class="qcol">（1）' + L + "=" + A + R + "；</span>"
        '<span class="qcol">（2）' + S + "=" + _frac("1", "2") + A + R
        + "<sup>2</sup>；</span>"
        '<span class="qcol">（3）' + S + "=" + _frac("1", "2") + L + R + "．</span></p>")
    para("其中 " + R + " 是圆的半径，" + A + "（0&lt;" + A + "&lt;2π）为圆心角，" + L
         + " 是扇形的弧长，" + S + " 是扇形的面积．")
    prf("由公式 |" + A + "|=" + _frac(L, r_) + " 可得")
    eq(L + "=" + A + R + "．")
    para("下面证明（2）（3）．")
    para("半径为 " + R + "，圆心角为 " + N + "° 的扇形的弧长公式和面积公式分别是")
    eq(L + "=" + _frac(N + "π" + R, "180") + "，　" + S + "="
       + _frac(N + "π" + R + "<sup>2</sup>", "360") + "，")
    para("将 " + N + "° 转换为弧度，得")
    eq(A + "=" + _frac(N + PI, "180") + "，")
    para("于是，")
    eq(S + "=" + _frac("1", "2") + A + R + "<sup>2</sup>．")
    para("将 " + L + "=" + A + R + " 代入上式，即得")
    eq(S + "=" + _frac("1", "2") + L + R + "．")
    para("显然，弧度制下的弧长公式和扇形面积公式形式简单了．在今后的学习中，我们还"
         "将进一步看到弧度制带来的便利．")

    h2("练习")
    item("1. 把下列角度化成弧度：")
    item("（1）22°30′；　　（2）−210°；　　（3）1&#8201;200°．")
    item("2. 把下列弧度化成角度：")
    item("（1）" + _frac(PI, "12") + "；　　（2）−" + _frac("4π", "3") + "；　　（3）"
         + _frac("3π", "10") + "．")
    item("3. 用弧度表示：")
    item("（1）终边在 " + X + " 轴上的角的集合；")
    item("（2）终边在 " + Y + " 轴上的角的集合．")
    item("4. 利用计算工具比较下列各对值的大小：")
    item("（1）cos 0.75° 和 cos 0.75；　　（2）tan 1.2° 和 tan 1.2．")
    item("5. 分别用角度制、弧度制下的弧长公式，计算半径为 1 m 的圆中，60° 的圆心角"
         "所对的弧的长度（可用计算工具）．")
    item("6. 已知半径为 120 mm 的圆上，有一条弧的长是 144 mm，求该弧所对的圆心角"
         "（正角）的弧度数．")

    # ---------------- 习题 5.1 ----------------
    raw('<h1 class="sec mid">习题 5.1</h1>')
    h3("复习巩固")
    item("1. 在 0°～360° 范围内，找出与下列各角终边相同的角，并指出它们是哪个象限"
         "的角：")
    item("（1）−265°；　　（2）−1&#8201;000°；　　（3）−843°10′；　　（4）"
         "3&#8201;900°．")
    item("2. 写出与下列各角终边相同的角的集合，并找出集合中适合不等式 −360°≤" + B
         + "&lt;360° 的元素 " + B + "：")
    item("（1）60°；　（2）−75°；　（3）−824°30′；　（4）475°；")
    item("（5）90°；　（6）270°；　（7）180°；　（8）0°．")
    item("3. 分别用角度和弧度写出第一、二、三、四象限角的集合．")
    item("4. 一条弦的长等于半径，这条弦所对的圆心角等于 1 弧度吗？为什么？")
    item("5. 把下列角度化成弧度：")
    item("（1）36°；　（2）−150°；　（3）1&#8201;095°；　（4）1&#8201;440°．")
    item("6. 把下列弧度化成角度（第（3）（4）题精确到 0.01°）：")
    item("（1）−" + _frac("7", "6") + "π；　（2）−" + _frac("10", "3") + "π；　"
         "（3）1.4；　（4）" + _frac("2", "3") + "．")

    h3("综合运用")
    item("7. 选择题")
    item("（1）已知 " + A + " 是锐角，那么 2" + A + " 是（　　）．")
    item("（A）第一象限角　　（B）第二象限角　　（C）小于 180° 的正角　　"
         "（D）第一或第二象限角")
    item("（2）已知 " + A + " 是第一象限角，那么 " + _frac(A, "2") + " 是（　　）．")
    item("（A）第一象限角　　（B）第二象限角　　（C）第一或第二象限角　　"
         "（D）第一或第三象限角")
    item("8. 要在半径 <i>OA</i>=100 cm 的圆形金属板上截取一块扇形板，使其弧 "
         "<i>AB</i> 的长为 112 cm，那么圆心角∠<i>AOB</i> 是多少度（可用计算工具，"
         "精确到 1°）？")
    item("9. 已知弧长 50 cm 的弧所对圆心角为 200°，求这条弧所在的圆的半径（可用"
         "计算工具，精确到 1 cm）．")

    h3("拓广探索")
    item("10. 每人准备一把扇形的扇子，然后与本小组其他同学的对比，从中选出一把展开"
         "后看上去形状较为美观的扇子，并用计算工具算出它的面积 <i>S</i><sub>1</sub>．")
    item("（1）假设这把扇子是从一个圆面中剪下的，而剩余部分的面积为 <i>S</i><sub>2"
         "</sub>，求 <i>S</i><sub>1</sub> 与 <i>S</i><sub>2</sub> 的比值；")
    item("（2）要使 <i>S</i><sub>1</sub> 与 <i>S</i><sub>2</sub> 的比值为 0.618，则"
         "扇子的圆心角应为几度（精确到 1°）？")
    item("11.（1）时间经过 4 h（时），时针、分针各转了多少度？各等于多少弧度？")
    item("（2）有人说，钟的时针和分针一天内会重合 24 次．你认为这种说法是否正确？"
         "请说明理由．")
    item("（提示：从午夜零时算起，假设分针走了 <i>t</i> min 会与时针重合，一天内"
         "分针和时针会重合 " + N + " 次，利用分针与时针转动的速度，建立 <i>t</i> "
         "关于 " + N + " 的函数解析式，并求解．）")
    item("12. 已知相互啮合的两个齿轮，大轮有 48 齿，小轮有 20 齿．")
    item("（1）当大轮转动一周时，求小轮转动的角度；")
    item("（2）如果大轮的转速为 180 r/min（转/分），小轮的半径为 10.5 cm，那么"
         "小轮周上一点每 1 s 转过的弧长是多少？")

    return out


def _reshape_54(blocks):
    """5.4 三角函数的图象与性质（教材第 203–221 页）。

    三个小节：5.4.1 图象（五点法、正弦曲线/余弦曲线）、5.4.2 性质（周期性、奇偶性、
    单调性、最大最小值）、5.4.3 正切函数的性质与图象。教材里的两个「探究与发现」
    栏目按长期口径不进节页。

    机抽稿的问题：图 5.4-1～5.4-11 十一张图全部未裁；表 5.4-1/5.4-2/5.4-3 与例 1 的
    两张五点表被拍平成文字；余弦函数的填空式归纳句丢了横线；例 2～例 6 的多行推导被
    并成一段。按原页重写。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def intro(h):
        raw('<p class="intro">' + h + "</p>")

    def cpara(h):
        raw('<p class="cpara">' + h + "</p>")

    def item(h):
        raw('<p class="sub">' + h + "</p>")

    def eq(h):
        raw('<p class="eq">' + h + "</p>")

    def eqs(rows):
        raw('<p class="eqstack">' + "<br>".join(rows) + "</p>")

    def law(h):
        raw('<p class="law">' + h + "</p>")

    def num(t):
        raw('<p class="num">' + t + "</p>")

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    def note(h):
        raw('<aside class="note">' + h + "</aside>")

    def box(tag, inner):
        out.append({"kind": "box", "tag": tag, "inner": inner})

    def boxraw(tag, html):
        out.append({"kind": "box", "tag": tag,
                    "inner": [{"kind": "raw", "html": html}]})

    def cfig(page, rect, name, cap=None, cls="fig", pad=0):
        src = _crop(page, rect, name, pad=pad)
        body = '<img src="' + src + '" alt="">'
        if cap:
            body += '<p class="figcap">' + cap + "</p>"
        raw('<figure class="' + cls + '">' + body + "</figure>")

    def grp2(t):
        raw('<p class="grp2">' + t + "</p>")

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">' + no + '</span>'
            '<span class="stem">' + stem + "</span></p></div>")

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>' + h + "</p>")

    def anal(h):
        raw('<p class="sol"><span class="lead">分析：</span>' + h + "</p>")

    A = "<i>α</i>"
    X = "<i>x</i>"
    Y = "<i>y</i>"
    Z = "<b>Z</b>"
    Rz = "<b>R</b>"
    O = "<i>O</i>"
    K = "<i>k</i>"
    PI = "π"
    fill = '<span class="fill"></span>'
    AR = "↗"
    AD = "↘"

    # ================= 引子 =================
    intro("前面给出了三角函数的定义，如何从定义出发研究这个函数呢？类比已有的研究方法，"
          "可以先画出函数图象，通过观察图象的特征，获得函数性质的一些结论．")
    intro("我们知道，单位圆上任意一点在圆周上旋转一周就回到原来的位置，这一现象可以用"
          "公式")
    eq("sin（" + X + "±2π）=sin " + X + "，cos（" + X + "±2π）=cos " + X)
    intro("来表示．这说明，自变量每增加（减少）2π，正弦函数值、余弦函数值将重复出现．"
          "利用这一特性，就可以简化正弦函数、余弦函数的图象与性质的研究过程．")

    # ================= 5.4.1 =================
    h2("5.4.1　正弦函数、余弦函数的图象")
    para("下面先研究函数 " + Y + "=sin " + X + "，" + X + "∈" + Rz + " 的图象，从画函数 "
         + Y + "=sin " + X + "，" + X + "∈［0，2π］的图象开始．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>在［0，2π］上任取一个值 " + X + "<sub>0</sub>，如何利用正弦函数的定义，确定"
         "正弦函数值 sin " + X + "<sub>0</sub>，并画出点 <i>T</i>（" + X + "<sub>0</sub>，"
         "sin " + X + "<sub>0</sub>）？</p>"},
    ])
    para("如图 5.4-1，在直角坐标系中画出以原点 " + O + " 为圆心的单位圆，⊙" + O + " 与 "
         + X + " 轴正半轴的交点为 <i>A</i>（1，0）．在单位圆上，将点 <i>A</i> 绕着点 " + O
         + " 旋转 " + X + "<sub>0</sub> 弧度至点 <i>B</i>，根据正弦函数的定义，点 <i>B</i> "
         "的纵坐标 " + Y + "<sub>0</sub>=sin " + X + "<sub>0</sub>．由此，以 " + X
         + "<sub>0</sub> 为横坐标，" + Y + "<sub>0</sub> 为纵坐标画点，即得到函数图象上的点 "
         "<i>T</i>（" + X + "<sub>0</sub>，sin " + X + "<sub>0</sub>）．")
    cfig(203, (107, 632, 482, 758), "s54-1.png", "图 5.4-1", "fig wide")
    para("若把 " + X + " 轴上从 0 到 2π 这一段分成 12 等份，使 " + X + "<sub>0</sub> 的值分别为 "
         "0，" + _frac("π", "6") + "，" + _frac("π", "3") + "，" + _frac("π", "2")
         + "，…，2π，它们所对应的角的终边与单位圆的交点将圆周 12 等分，再按上述画点 "
         "<i>T</i>（" + X + "<sub>0</sub>，sin " + X + "<sub>0</sub>）的方法，就可画出自变量"
         "取这些值时对应的函数图象上的点（图 5.4-2）．")
    cfig(204, (117, 139, 488, 290), "s54-2.png", "图 5.4-2", "fig wide")
    para("事实上，利用信息技术，可使 " + X + "<sub>0</sub> 在区间［0，2π］上取到足够多的值而"
         "画出足够多的点 <i>T</i>（" + X + "<sub>0</sub>，sin " + X + "<sub>0</sub>），将这些点"
         "用光滑的曲线连接起来，可得到比较精确的函数 " + Y + "=sin " + X + "，" + X
         + "∈［0，2π］的图象（图 5.4-3）．")
    cfig(204, (117, 382, 488, 519), "s54-3.png", "图 5.4-3", "fig wide")
    box("思考", [
        {"kind": "raw", "html":
         "<p>根据函数 " + Y + "=sin " + X + "，" + X + "∈［0，2π］的图象，你能想象函数 "
         + Y + "=sin " + X + "，" + X + "∈" + Rz + " 的图象吗？</p>"},
    ])
    para("由诱导公式一可知，函数 " + Y + "=sin " + X + "，" + X + "∈［2" + K + "π，2（" + K
         + "+1）π］，" + K + "∈" + Z + " 且 " + K + "≠0 的图象与 " + Y + "=sin " + X + "，"
         + X + "∈［0，2π］的图象形状完全一致．因此将函数 " + Y + "=sin " + X + "，" + X
         + "∈［0，2π］的图象不断向左、向右平移（每次移动 2π 个单位长度），就可以得到"
         "正弦函数 " + Y + "=sin " + X + "，" + X + "∈" + Rz + " 的图象（图 5.4-4）．")
    cfig(205, (99, 62, 486, 141), "s54-4.png", "图 5.4-4", "fig wide")
    para("正弦函数的图象叫做<b class=\"kw\">正弦曲线</b>（sine curve），是一条"
         "“波浪起伏”的连续光滑曲线．")
    box("思考", [
        {"kind": "raw", "html": "<p>在确定正弦函数的图象形状时，应抓住哪些关键点？</p>"},
    ])
    para("观察图 5.4-3，在函数 " + Y + "=sin " + X + "，" + X + "∈［0，2π］的图象上，以下"
         "五个点：")
    eq("（0，0），（" + _frac("π", "2") + "，1），（π，0），（" + _frac("3π", "2")
       + "，−1），（2π，0）")
    para("在确定图象形状时起关键作用．描出这五个点，函数 " + Y + "=sin " + X + "，" + X
         + "∈［0，2π］的图象形状就基本确定了．因此，在精确度要求不高时，常先找出这五个"
         "关键点，再用光滑的曲线将它们连接起来，得到正弦函数的简图．这种近似的“五点"
         "（画图）法”是非常实用的．")
    para("由三角函数的定义可知，正弦函数、余弦函数是一对密切关联的函数．下面我们利用"
         "这种关系，借助正弦函数的图象画出余弦函数的图象．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>你认为应该利用正弦函数和余弦函数的哪些关系，通过怎样的图形变换，才能将"
         "正弦函数的图象变换为余弦函数的图象？</p>"},
    ])
    para("对于函数 " + Y + "=cos " + X + "，由诱导公式 cos " + X + "=sin（" + X + "+"
         + _frac("π", "2") + "）得，")
    eq(Y + "=cos " + X + "=sin（" + X + "+" + _frac("π", "2") + "），" + X + "∈" + Rz + "．")
    raw('<div class="box think side"><div class="tag">思考</div>'
        '<p>你能说明理由吗？</p></div>')
    para("而函数 " + Y + "=sin（" + X + "+" + _frac("π", "2") + "），" + X + "∈" + Rz
         + " 的图象可以通过正弦函数 " + Y + "=sin " + X + "，" + X + "∈" + Rz
         + " 的图象向左平移 " + _frac("π", "2") + " 个单位长度而得到．所以，将正弦函数的"
         "图象向左平移 " + _frac("π", "2") + " 个单位长度，就得到余弦函数的图象，如图 5.4-5 "
         "所示．")
    cfig(206, (108, 60, 496, 128), "s54-5.png", "图 5.4-5", "fig wide")
    para("余弦函数 " + Y + "=cos " + X + "，" + X + "∈" + Rz + " 的图象叫做<b class=\"kw\">"
         "余弦曲线</b>（cosine curve）．它是与正弦曲线具有相同形状的“波浪起伏”的"
         "连续光滑曲线．")
    boxraw("探究",
           "<p>类似于用“五点法”画正弦函数图象，找出余弦函数在区间［−π，π］上相应的五个"
           "关键点，将它们的坐标填入表 5.4-1，然后画出 " + Y + "=cos " + X + "，" + X
           + "∈［−π，π］的简图．</p>"
           '<p class="tabcap">表 5.4-1</p>'
           '<table class="ntab t54b wide5"><tr><th>' + X + "</th><td></td><td></td><td></td>"
           "<td></td><td></td></tr>"
           "<tr><th>cos " + X + "</th><td></td><td></td><td></td><td></td><td></td>"
           "</tr></table>")

    # ---------------- 例 1 ----------------
    ex("例 1", "画出下列函数的简图：")
    item("（1）" + Y + "=1+sin " + X + "，" + X + "∈［0，2π］；　　　　（2）" + Y
         + "=−cos " + X + "，" + X + "∈［0，2π］．")
    sol("（1）按五个关键点列表：")
    raw('<table class="ntab t54"><tr><th>' + X + "</th><th>0</th><th>" + _frac("π", "2")
        + "</th><th>π</th><th>" + _frac("3π", "2") + "</th><th>2π</th></tr>"
        "<tr><th>sin " + X + "</th><td>0</td><td>1</td><td>0</td><td>−1</td><td>0</td></tr>"
        "<tr><th>1+sin " + X + "</th><td>1</td><td>2</td><td>1</td><td>0</td><td>1</td></tr>"
        "</table>")
    para("描点并将它们用光滑的曲线连接起来（图 5.4-6）：")
    cfig(206, (188, 598, 440, 731), "s54-6.png", "图 5.4-6", "fig md")
    sol("（2）按五个关键点列表：")
    raw('<table class="ntab t54"><tr><th>' + X + "</th><th>0</th><th>" + _frac("π", "2")
        + "</th><th>π</th><th>" + _frac("3π", "2") + "</th><th>2π</th></tr>"
        "<tr><th>cos " + X + "</th><td>1</td><td>0</td><td>−1</td><td>0</td><td>1</td></tr>"
        "<tr><th>−cos " + X + "</th><td>−1</td><td>0</td><td>1</td><td>0</td><td>−1</td></tr>"
        "</table>")
    para("描点并将它们用光滑的曲线连接起来（图 5.4-7）：")
    cfig(207, (182, 194, 404, 312), "s54-7.png", "图 5.4-7", "fig md")
    box("思考", [
        {"kind": "raw", "html":
         "<p>你能利用函数 " + Y + "=sin " + X + "，" + X + "∈［0，2π］的图象，通过图象变换"
         "得到 " + Y + "=1+sin " + X + "，" + X + "∈［0，2π］的图象吗？同样地，利用函数 "
         + Y + "=cos " + X + "，" + X + "∈［0，2π］的图象，通过怎样的图象变换就能得到"
         "函数 " + Y + "=−cos " + X + "，" + X + "∈［0，2π］的图象？</p>"},
    ])

    # ---------------- 练习（5.4.1） ----------------
    h2("练习")
    item("1. 在同一直角坐标系中，画出函数")
    eq(Y + "=sin " + X + "，" + X + "∈［0，2π］，")
    eq(Y + "=cos " + X + "，" + X + "∈［−" + _frac("π", "2") + "，" + _frac("3π", "2")
       + "］")
    item("的图象．通过观察两条曲线，说出它们的异同．")
    item("2. 用五点法分别画下列函数在［−π，π］上的图象：")
    item("（1）" + Y + "=−sin " + X + "；　　　　（2）" + Y + "=2−cos " + X + "．")
    item("3. 想一想函数 " + Y + "=|sin " + X + "| 与 " + Y + "=sin " + X
         + " 的图象及其关系，并借助信息技术画出函数的图象进行检验．")
    item("4. （多项选择题）函数 " + Y + "=1+cos " + X + "，" + X + "∈（" + _frac("π", "3")
         + "，2π）的图象与直线 " + Y + "=<i>t</i>（<i>t</i> 为常数）的交点可能有"
         "（　　）．")
    item("（A）0 个　　　（B）1 个　　　（C）2 个　　　（D）3 个　　　（E）4 个")

    # ================= 5.4.2 =================
    h2("5.4.2　正弦函数、余弦函数的性质")
    box("探究", [
        {"kind": "raw", "html":
         "<p>类比以往对函数性质的研究，你认为应研究正弦函数、余弦函数的哪些性质？观察"
         "它们的图象，你能发现它们具有哪些性质？</p>"},
    ])
    para("根据研究函数的经验，我们要研究正弦函数、余弦函数的单调性、奇偶性、最大（小）"
         "值等．另外，三角函数是刻画“周而复始”现象的数学模型，与此对应的性质是特别而"
         "重要的．")

    num("1. 周期性")
    para("观察正弦函数的图象，可以发现，在图象上，横坐标每隔 2π 个单位长度，就会出现"
         "纵坐标相同的点，这就是正弦函数值具有的“周而复始”的变化规律．实际上，这一点"
         "既可从定义中看出，也能从诱导公式 sin（" + X + "+2" + K + "π）=sin " + X
         + "（" + K + "∈" + Z + "）中得到反映，即自变量 " + X + " 的值增加 2π 整数倍时"
         "所对应的函数值，与 " + X + " 所对应的函数值相等．数学上，用周期性这个概念来"
         "定量地刻画这种“周而复始”的变化规律．")
    para("一般地，设函数 <i>f</i>（" + X + "）的定义域为 <i>D</i>，如果存在一个非零常数 "
         "<i>T</i>，使得对每一个 " + X + "∈<i>D</i> 都有 " + X + "+<i>T</i>∈<i>D</i>，且")
    eq("<i>f</i>（" + X + "+<i>T</i>）=<i>f</i>（" + X + "），")
    para("那么函数 <i>f</i>（" + X + "）就叫做<span class=\"kw\">周期函数</span>"
         "（periodic function）．非零常数 <i>T</i> 叫做这个函数的<span class=\"kw\">周期"
         "</span>（period）．")
    para("周期函数的周期不止一个．例如，2π，4π，6π，…以及 −2π，−4π，−6π，…都是正弦"
         "函数的周期．事实上，∀" + K + "∈" + Z + " 且 " + K + "≠0，常数 2" + K
         + "π 都是它的周期．")
    para("如果在周期函数 <i>f</i>（" + X + "）的所有周期中存在一个最小的正数，那么这个"
         "最小正数就叫做 <i>f</i>（" + X + "）的<span class=\"kw\">最小正周期</span>．")
    para("根据上述定义，我们有：")
    law("正弦函数是周期函数，2" + K + "π（" + K + "∈" + Z + " 且 " + K
        + "≠0）都是它的周期，最小正周期是 2π．")
    law("类似地，余弦函数也是周期函数，2" + K + "π（" + K + "∈" + Z + " 且 " + K
        + "≠0）都是它的周期，最小正周期是 2π．<sup class=\"ri\">①</sup>")

    # ---------------- 例 2 ----------------
    ex("例 2", "求下列函数的周期：")
    item("（1）" + Y + "=3sin " + X + "，" + X + "∈" + Rz + "；")
    item("（2）" + Y + "=cos 2" + X + "，" + X + "∈" + Rz + "；")
    item("（3）" + Y + "=2sin（" + _frac("1", "2") + X + "−" + _frac("π", "6") + "），"
         + X + "∈" + Rz + "．")
    anal("通常可以利用三角函数的周期性，通过代数变形，得出等式 <i>f</i>（" + X
         + "+<i>T</i>）=<i>f</i>（" + X + "）而求出相应的周期．")
    para("对于（2），应从余弦函数的周期性出发，通过代数变形得出 cos 2（" + X
         + "+<i>T</i>）=cos 2" + X + "，" + X + "∈" + Rz + "；")
    para("对于（3），应从正弦函数的周期性出发，通过代数变形得出 sin［" + _frac("1", "2")
         + "（" + X + "+<i>T</i>）−" + _frac("π", "6") + "］=sin（" + _frac("1", "2") + X
         + "−" + _frac("π", "6") + "），" + X + "∈" + Rz + "．")
    sol("（1）∀" + X + "∈" + Rz + "，有")
    eq("3sin（" + X + "+2π）=3sin " + X + "．")
    para("由周期函数的定义可知，原函数的周期为 2π．")
    para("（2）令 <i>z</i>=2" + X + "，由 " + X + "∈" + Rz + " 得 <i>z</i>∈" + Rz
         + "，且 " + Y + "=cos <i>z</i> 的周期为 2π，即")
    eq("cos（<i>z</i>+2π）=cos <i>z</i>，")
    para("于是　　　　cos（2" + X + "+2π）=cos 2" + X + "，")
    para("所以　　　　cos 2（" + X + "+π）=cos 2" + X + "，" + X + "∈" + Rz + "．")
    para("由周期函数的定义可知，原函数的周期为 π．")
    para("（3）令 <i>z</i>=" + _frac("1", "2") + X + "−" + _frac("π", "6") + "，由 " + X
         + "∈" + Rz + " 得 <i>z</i>∈" + Rz + "，且 " + Y + "=2sin <i>z</i> 的周期为 2π，即")
    eq("2sin（<i>z</i>+2π）=2sin <i>z</i>，")
    para("于是　　　　2sin（" + _frac("1", "2") + X + "−" + _frac("π", "6") + "+2π）"
         "=2sin（" + _frac("1", "2") + X + "−" + _frac("π", "6") + "），")
    para("所以　　　　2sin［" + _frac("1", "2") + "（" + X + "+4π）−" + _frac("π", "6")
         + "］=2sin（" + _frac("1", "2") + X + "−" + _frac("π", "6") + "）．")
    para("由周期函数的定义可知，原函数的周期为 4π．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>回顾例 2 的解答过程，你能发现这些函数的周期与解析式中哪些量有关吗？</p>"},
    ])

    num("2. 奇偶性")
    para("观察正弦曲线和余弦曲线，可以看到正弦曲线关于原点 " + O + " 对称，余弦曲线关于 "
         + Y + " 轴对称．这个事实，也可由诱导公式")
    eq("sin（−" + X + "）=−sin " + X + "，cos（−" + X + "）=cos " + X)
    para("得到．所以")
    law("正弦函数是奇函数，余弦函数是偶函数．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>知道一个函数具有周期性和奇偶性，对研究它的图象与性质有什么帮助？</p>"},
    ])

    # ---------------- 练习（5.4.2 周期性/奇偶性） ----------------
    h2("练习")
    item("1. 等式 sin（" + _frac("π", "6") + "+" + _frac("2", "3") + "π）=sin "
         + _frac("π", "6") + " 是否成立？如果这个等式成立，能否说 " + _frac("2", "3")
         + "π 是正弦函数 " + Y + "=sin " + X + "，" + X + "∈" + Rz + " 的一个周期？"
         "为什么？")
    item("2. 求下列函数的周期，并借助信息技术画出下列函数的图象进行检验：")
    item("（1）" + Y + "=sin " + _frac("3", "4") + X + "，" + X + "∈" + Rz
         + "；　　　　（2）" + Y + "=cos 4" + X + "，" + X + "∈" + Rz + "；")
    item("（3）" + Y + "=" + _frac("1", "2") + "cos（2" + X + "−" + _frac("π", "3")
         + "），" + X + "∈" + Rz + "；　　（4）" + Y + "=sin（" + _frac("1", "3") + X
         + "+" + _frac("π", "4") + "），" + X + "∈" + Rz + "．")
    item("3. 下列函数中，哪些是奇函数？哪些是偶函数？")
    item("（1）" + Y + "=2sin " + X + "；　　　（2）" + Y + "=1−cos " + X
         + "；　　　（3）" + Y + "=" + X + "+sin " + X + "；　　　（4）" + Y
         + "=−sin " + X + "cos " + X + "．")
    item("4. 设函数 <i>f</i>（" + X + "）（" + X + "∈" + Rz + "）是以 2 为最小正周期的"
         "周期函数，且当 " + X + "∈［0，2］时，<i>f</i>（" + X + "）=<span class=\"nw\">（"
         + X + "−1）<sup class=\"px\">2</sup></span>．求 <i>f</i>（3），<i>f</i>（"
         + _frac("7", "2") + "）的值．")

    # ---------------- 单调性 ----------------
    num("3. 单调性")
    para("根据正弦函数的周期性，我们可以先在它的一个周期的区间（如［−" + _frac("π", "2")
         + "，" + _frac("3π", "2") + "］）上讨论它的单调性，再利用它的周期性，将单调性扩展"
         "到整个定义域．")
    cfig(211, (412, 482, 530, 557), "s54-8.png", "图 5.4-8", "fig xs")
    para("观察图 5.4-8，可以看到：")
    para("当 " + X + " 由 −" + _frac("π", "2") + " 增大到 " + _frac("π", "2")
         + " 时，曲线逐渐上升，sin " + X + " 的值由 −1 增大到 1；当 " + X + " 由 "
         + _frac("π", "2") + " 增大到 " + _frac("3π", "2") + " 时，曲线逐渐下降，sin "
         + X + " 的值由 1 减小到 −1．")
    para("sin " + X + " 的值的变化情况如表 5.4-2 所示：")
    raw('<p class="tabcap">表 5.4-2</p>'
        '<table class="ntab t54c"><tr><th>' + X + "</th><th>−" + _frac("π", "2")
        + "</th><th>" + AR + "</th><th>0</th><th>" + AR + "</th><th>" + _frac("π", "2")
        + "</th><th>" + AR + "</th><th>π</th><th>" + AR + "</th><th>" + _frac("3π", "2")
        + "</th></tr>"
        "<tr><th>sin " + X + "</th><td>−1</td><td>" + AR + "</td><td>0</td><td>" + AR
        + "</td><td>1</td><td>" + AD + "</td><td>0</td><td>" + AD + "</td><td>−1</td>"
        "</tr></table>")
    para("这就是说，")
    law("正弦函数 " + Y + "=sin " + X + " 在区间［−" + _frac("π", "2") + "，" + _frac("π", "2")
        + "］上单调递增，在区间［" + _frac("π", "2") + "，" + _frac("3π", "2")
        + "］上单调递减．")
    para("由正弦函数的周期性可得，")
    law("正弦函数在每一个闭区间［−" + _frac("π", "2") + "+2" + K + "π，" + _frac("π", "2")
        + "+2" + K + "π］（" + K + "∈" + Z + "）上都单调递增，其值从 −1 增大到 1；在每"
        "一个闭区间［" + _frac("π", "2") + "+2" + K + "π，" + _frac("3π", "2") + "+2" + K
        + "π］（" + K + "∈" + Z + "）上都单调递减，其值从 1 减小到 −1．")
    para("类似地，观察余弦函数在一个周期区间（如［−π，π］）上函数值的变化规律，将看到"
         "的函数值的变化情况填入表 5.4-3：")
    raw('<p class="tabcap">表 5.4-3</p>'
        '<table class="ntab t54c"><tr><th>' + X + "</th><th>−π</th><th>" + AR
        + "</th><th>−" + _frac("π", "2") + "</th><th>" + AR + "</th><th>0</th><th>" + AR
        + "</th><th>" + _frac("π", "2") + "</th><th>" + AR + "</th><th>π</th></tr>"
        "<tr><th>cos " + X + "</th><td></td><td></td><td></td><td></td><td></td><td></td>"
        "<td></td><td></td><td></td></tr></table>")
    para("由此可得，")
    law("函数 " + Y + "=cos " + X + "，" + X + "∈［−π，π］在区间" + fill
        + "上单调递增，其值从 −1 增大到 1；在区间" + fill + "上单调递减，其值从 1 减小"
        "到 −1．")
    para("由余弦函数的周期性可得，")
    law("余弦函数在每一个闭区间" + fill + "上都单调递增，其值从 −1 增大到 1；在每一个"
        "闭区间" + fill + "上都单调递减，其值从 1 减小到 −1．")

    # ---------------- 最大值与最小值 ----------------
    num("4. 最大值与最小值")
    para("从上述对正弦函数、余弦函数的单调性的讨论中容易得到，")
    law("正弦函数当且仅当 " + X + "=" + fill + "时取得最大值 1，当且仅当 " + X + "="
        + fill + "时取得最小值 −1；")
    law("余弦函数当且仅当 " + X + "=" + fill + "时取得最大值 1，当且仅当 " + X + "="
        + fill + "时取得最小值 −1．")

    # ---------------- 例 3 ----------------
    ex("例 3", "下列函数有最大值、最小值吗？如果有，请写出取最大值、最小值时自变量 "
       + X + " 的集合，并求出最大值、最小值．")
    item("（1）" + Y + "=cos " + X + "+1，" + X + "∈" + Rz + "；")
    item("（2）" + Y + "=−3sin 2" + X + "，" + X + "∈" + Rz + "．")
    sol("容易知道，这两个函数都有最大值、最小值．")
    para("（1）使函数 " + Y + "=cos " + X + "+1，" + X + "∈" + Rz + " 取得最大值的 " + X
         + " 的集合，就是使函数 " + Y + "=cos " + X + "，" + X + "∈" + Rz
         + " 取得最大值的 " + X + " 的集合")
    eq("｛" + X + "|" + X + "=2" + K + "π，" + K + "∈" + Z + "｝；")
    para("使函数 " + Y + "=cos " + X + "+1，" + X + "∈" + Rz + " 取得最小值的 " + X
         + " 的集合，就是使函数 " + Y + "=cos " + X + "，" + X + "∈" + Rz
         + " 取得最小值的 " + X + " 的集合")
    eq("｛" + X + "|" + X + "=（2" + K + "+1）π，" + K + "∈" + Z + "｝．")
    para("函数 " + Y + "=cos " + X + "+1，" + X + "∈" + Rz + " 的最大值是 1+1=2；最小值"
         "是 −1+1=0．")
    para("（2）令 <i>z</i>=2" + X + "，使函数 " + Y + "=−3sin <i>z</i>，<i>z</i>∈" + Rz
         + " 取得最大值的 <i>z</i> 的集合，就是使 " + Y + "=sin <i>z</i>，<i>z</i>∈" + Rz
         + " 取得最小值的 <i>z</i> 的集合")
    eq("｛<i>z</i>|<i>z</i>=−" + _frac("π", "2") + "+2" + K + "π，" + K + "∈" + Z + "｝．")
    para("由 2" + X + "=<i>z</i>=−" + _frac("π", "2") + "+2" + K + "π，得 " + X + "=−"
         + _frac("π", "4") + "+" + K + "π．所以，使函数 " + Y + "=−3sin 2" + X + "，" + X
         + "∈" + Rz + " 取得最大值的 " + X + " 的集合是")
    eq("｛" + X + "|" + X + "=−" + _frac("π", "4") + "+" + K + "π，" + K + "∈" + Z + "｝．")
    para("同理，使函数 " + Y + "=−3sin 2" + X + "，" + X + "∈" + Rz
         + " 取得最小值的 " + X + " 的集合是")
    eq("｛" + X + "|" + X + "=" + _frac("π", "4") + "+" + K + "π，" + K + "∈" + Z + "｝．")
    para("函数 " + Y + "=−3sin 2" + X + "，" + X + "∈" + Rz + " 的最大值是 3，最小值是 −3．")

    # ---------------- 例 4 ----------------
    ex("例 4", "不通过求值，比较下列各组数的大小：")
    item("（1）sin（−" + _frac("π", "18") + "）与 sin（−" + _frac("π", "10")
         + "）；　　　（2）cos（−" + _frac("23π", "5") + "）与 cos（−" + _frac("17π", "4")
         + "）．")
    anal("可利用三角函数的单调性比较两个同名三角函数值的大小．为此，先用诱导公式将已知"
         "角化为同一单调区间内的角，然后再比较大小．")
    sol("（1）因为")
    eq("−" + _frac("π", "2") + "&lt;−" + _frac("π", "10") + "&lt;−" + _frac("π", "18")
       + "&lt;0，")
    para("正弦函数 " + Y + "=sin " + X + " 在区间［−" + _frac("π", "2") + "，0］上单调"
         "递增，所以")
    eq("sin（−" + _frac("π", "18") + "）&gt;sin（−" + _frac("π", "10") + "）．")
    para("（2）cos（−" + _frac("23π", "5") + "）=cos " + _frac("23π", "5") + "=cos "
         + _frac("3π", "5") + "，")
    eq("cos（−" + _frac("17π", "4") + "）=cos " + _frac("17π", "4") + "=cos "
       + _frac("π", "4") + "．")
    para("因为 0&lt;" + _frac("π", "4") + "&lt;" + _frac("3π", "5") + "&lt;π，且函数 "
         + Y + "=cos " + X + " 在区间［0，π］上单调递减，所以")
    eq("cos " + _frac("π", "4") + "&gt;cos " + _frac("3π", "5") + "，")
    para("即")
    eq("cos（−" + _frac("17π", "4") + "）&gt;cos（−" + _frac("23π", "5") + "）．")
    raw('<div class="box think side"><div class="tag">思考</div>'
        '<p>你能借助单位圆直观地比较上述两对函数值的大小吗？试一试．</p></div>')

    # ---------------- 例 5 ----------------
    ex("例 5", "求函数 " + Y + "=sin（" + _frac("1", "2") + X + "+" + _frac("π", "3")
       + "），" + X + "∈［−2π，2π］的单调递增区间．")
    anal("令 <i>z</i>=" + _frac("1", "2") + X + "+" + _frac("π", "3") + "，" + X
         + "∈［−2π，2π］，当自变量 " + X + " 的值增大时，<i>z</i> 的值也随之增大，因此"
         "若函数 " + Y + "=sin <i>z</i> 在某个区间上单调递增，则函数 " + Y + "=sin（"
         + _frac("1", "2") + X + "+" + _frac("π", "3") + "）在相应的区间上也一定单调"
         "递增．")
    sol("令 <i>z</i>=" + _frac("1", "2") + X + "+" + _frac("π", "3") + "，" + X
         + "∈［−2π，2π］，则 <i>z</i>∈［−" + _frac("2π", "3") + "，" + _frac("4π", "3")
         + "］．")
    para("因为 " + Y + "=sin <i>z</i>，<i>z</i>∈［−" + _frac("2π", "3") + "，" + _frac("4π", "3")
         + "］的单调递增区间是［−" + _frac("π", "2") + "，" + _frac("π", "2")
         + "］，且由")
    eq("−" + _frac("π", "2") + "≤" + _frac("1", "2") + X + "+" + _frac("π", "3") + "≤"
       + _frac("π", "2") + "，")
    para("得 −" + _frac("5π", "3") + "≤" + X + "≤" + _frac("π", "3") + "．")
    para("所以，函数 " + Y + "=sin（" + _frac("1", "2") + X + "+" + _frac("π", "3") + "），"
         + X + "∈［−2π，2π］的单调递增区间是［−" + _frac("5π", "3") + "，" + _frac("π", "3")
         + "］．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>你能求出函数 " + Y + "=sin（−" + _frac("1", "2") + X + "+" + _frac("π", "3")
         + "），" + X + "∈［−2π，2π］的单调递增区间吗？</p>"},
    ])

    # ---------------- 练习（5.4.2 单调性/最值） ----------------
    h2("练习")
    item("1. 观察正弦曲线和余弦曲线，写出满足下列条件的 " + X + " 所在的区间：")
    item("（1）sin " + X + "&gt;0；　　　（2）sin " + X + "&lt;0；　　　（3）cos " + X
         + "&gt;0；　　　（4）cos " + X + "&lt;0．")
    item("2. 求使下列函数取得最大值、最小值的自变量的集合，并求出最大值、最小值．")
    item("（1）" + Y + "=2sin " + X + "，" + X + "∈" + Rz + "；　　　　（2）" + Y
         + "=2−cos " + _frac(X, "3") + "，" + X + "∈" + Rz + "．")
    item("3. 下列关于函数 " + Y + "=4sin " + X + "，" + X + "∈［0，2π］的单调性的叙述，"
         "正确的是（　　）．")
    item("（A）在［0，π］上单调递增，在［π，2π］上单调递减")
    item("（B）在［0，" + _frac("π", "2") + "］上单调递增，在［" + _frac("3π", "2")
         + "，2π］上单调递减")
    item("（C）在［0，" + _frac("π", "2") + "］及［" + _frac("3π", "2") + "，2π］上单调"
         "递增，在［" + _frac("π", "2") + "，" + _frac("3π", "2") + "］上单调递减")
    item("（D）在［" + _frac("π", "2") + "，" + _frac("3π", "2") + "］上单调递增，在［0，"
         + _frac("π", "2") + "］及［" + _frac("3π", "2") + "，2π］上单调递减")
    item("4. 不通过求值，比较下列各组中两个三角函数值的大小：")
    item("（1）cos " + _frac("2", "7") + "π 与 cos（−" + _frac("3π", "5")
         + "）；　　　（2）sin 250°与 sin 260°．")
    item("5. 求函数 " + Y + "=3sin（2" + X + "+" + _frac("π", "4") + "），" + X
         + "∈［0，π］的单调递减区间．")

    # ================= 5.4.3 =================
    h2("5.4.3　正切函数的性质与图象")
    box("思考", [
        {"kind": "raw", "html":
         "<p>（1）根据研究正弦函数、余弦函数的经验，你认为应如何研究正切函数的图象与"
         "性质？</p>"
         "<p>（2）你能用不同的方法研究正切函数吗？</p>"},
    ])
    para("有了前面的知识准备，我们可以换个角度，即从正切函数的定义出发研究它的性质，"
         "再利用性质研究正切函数的图象．")

    num("1. 周期性")
    para("由诱导公式")
    eq("tan（" + X + "+π）=tan " + X + "，" + X + "∈" + Rz + "，且 " + X + "≠" + _frac("π", "2")
       + "+" + K + "π，" + K + "∈" + Z)
    para("可知，<span class=\"kw\">正切函数是周期函数，周期是 π</span>．")

    num("2. 奇偶性")
    para("由诱导公式")
    eq("tan（−" + X + "）=−tan " + X + "，" + X + "∈" + Rz + "，且 " + X + "≠" + _frac("π", "2")
       + "+" + K + "π，" + K + "∈" + Z)
    para("可知，<span class=\"kw\">正切函数是奇函数</span>．")
    box("思考", [
        {"kind": "raw", "html":
         "<p>你认为正切函数的周期性和奇偶性对研究它的图象及其他性质会有什么帮助？</p>"},
    ])
    para("可以先考察函数 " + Y + "=tan " + X + "，" + X + "∈［0，" + _frac("π", "2")
         + "）的图象与性质，然后再根据奇偶性、周期性进行拓展．")
    box("探究", [
        {"kind": "raw", "html":
         "<p>如何画出函数 " + Y + "=tan " + X + "，" + X + "∈［0，" + _frac("π", "2")
         + "）的图象？</p>"},
    ])
    cfig(217, (346, 408, 522, 517), "s54-9.png", "图 5.4-9", "fig sm")
    para("如图 5.4-9，设 " + X + "∈［0，" + _frac("π", "2") + "），在直角坐标系中画出角 "
         + X + " 的终边与单位圆的交点 <i>B</i>（" + X + "<sub>0</sub>，" + Y
         + "<sub>0</sub>）．过点 <i>B</i> 作 " + X + " 轴的垂线，垂足为 <i>M</i>；过点 "
         "<i>A</i>（1，0）作 " + X + " 轴的垂线与角 " + X + " 的终边交于点 <i>T</i>，则")
    eq("tan " + X + "=" + _frac(Y + "<sub>0</sub>", X + "<sub>0</sub>") + "="
       + _frac("<i>MB</i>", "<i>OM</i>") + "=" + _frac("<i>AT</i>", "<i>OA</i>")
       + "=<i>AT</i>．")
    para("由此可见，当 " + X + "∈［0，" + _frac("π", "2") + "）时，线段 <i>AT</i> 的长度"
         "就是相应角 " + X + " 的正切值．我们可以利用线段 <i>AT</i> 画出函数 " + Y
         + "=tan " + X + "，" + X + "∈［0，" + _frac("π", "2") + "）的图象，如图 5.4-10 "
         "所示．")
    cfig(217, (300, 566, 526, 740), "s54-10.png", "图 5.4-10", "fig md")
    para("观察图 5.4-10 可知，当 " + X + "∈［0，" + _frac("π", "2") + "）时，随着 " + X
         + " 的增大，线段 <i>AT</i> 的长度也在增大，而且当 " + X + " 趋向于 " + _frac("π", "2")
         + " 时，<i>AT</i> 的长度趋向于无穷大．相应地，函数 " + Y + "=tan " + X + "，" + X
         + "∈［0，" + _frac("π", "2") + "）的图象从左向右呈不断上升趋势，且向右上方无限"
         "逼近直线 " + X + "=" + _frac("π", "2") + "．")
    box("探究", [
        {"kind": "raw", "html":
         "<p>你能借助以上结论，并根据正切函数的性质，画出正切函数的图象吗？正切函数的"
         "图象有怎样的特征？</p>"},
    ])
    para("根据正切函数是奇函数，只要画 " + Y + "=tan " + X + "，" + X + "∈［0，" + _frac("π", "2")
         + "）的图象关于原点的对称图形，就可得到 " + Y + "=tan " + X + "，" + X + "∈（−"
         + _frac("π", "2") + "，0］的图象；根据正切函数的周期性，只要把函数 " + Y
         + "=tan " + X + "，" + X + "∈（−" + _frac("π", "2") + "，" + _frac("π", "2")
         + "）的图象向左、右平移，每次平移 π 个单位，就可得到正切函数")
    eq(Y + "=tan " + X + "，" + X + "∈" + Rz + "，" + X + "≠" + _frac("π", "2") + "+" + K
       + "π，" + K + "∈" + Z)
    para("的图象，我们把它叫做<b class=\"kw\">正切曲线</b>（tangent curve）"
         "（图 5.4-11）．")
    cfig(218, (181, 410, 426, 572), "s54-11.png", "图 5.4-11", "fig md")
    para("从图 5.4-11 可以看出，正切曲线是由被与 " + Y + " 轴平行的一系列直线 " + X + "="
         + _frac("π", "2") + "+" + K + "π，" + K + "∈" + Z + " 所隔开的无穷多支形状相同的"
         "曲线组成的．")

    num("3. 单调性")
    para("观察正切曲线可知，正切函数在区间（−" + _frac("π", "2") + "，" + _frac("π", "2")
         + "）上单调递增．")
    para("由正切函数的周期性可得，")
    law("正切函数在每一个区间（−" + _frac("π", "2") + "+" + K + "π，" + _frac("π", "2")
        + "+" + K + "π）（" + K + "∈" + Z + "）上都单调递增．")

    num("4. 值域")
    para("当 " + X + "∈（−" + _frac("π", "2") + "，" + _frac("π", "2") + "）时，tan " + X
         + " 在（−∞，+∞）内可取到任意实数值，但没有最大值、最小值．因此，<span class=\"kw\">"
         "正切函数的值域是实数集 " + Rz + "</span>．")

    # ---------------- 例 6 ----------------
    ex("例 6", "求函数 " + Y + "=tan（" + _frac("π", "2") + X + "+" + _frac("π", "3")
       + "）的定义域、周期及单调区间．")
    anal("利用正切函数的性质，通过代数变形可以得出相应的结论．")
    sol("自变量 " + X + " 的取值应满足")
    eq(_frac("π", "2") + X + "+" + _frac("π", "3") + "≠" + K + "π+" + _frac("π", "2")
       + "，" + K + "∈" + Z + "，")
    para("即")
    eq(X + "≠2" + K + "+" + _frac("1", "3") + "，" + K + "∈" + Z + "．")
    para("所以，函数的定义域是｛" + X + "|" + X + "≠2" + K + "+" + _frac("1", "3") + "，"
         + K + "∈" + Z + "｝．")
    para("设 <i>z</i>=" + _frac("π", "2") + X + "+" + _frac("π", "3") + "，又 tan（<i>z</i>+π）"
         "=tan <i>z</i>，")
    para("所以　　　　tan［（" + _frac("π", "2") + X + "+" + _frac("π", "3") + "）+π］=tan（"
         + _frac("π", "2") + X + "+" + _frac("π", "3") + "），")
    para("即　　　　tan［" + _frac("π", "2") + "（" + X + "+2）+" + _frac("π", "3") + "］=tan（"
         + _frac("π", "2") + X + "+" + _frac("π", "3") + "）．")
    para("因为 ∀" + X + "∈｛" + X + "|" + X + "≠2" + K + "+" + _frac("1", "3") + "，" + K
         + "∈" + Z + "｝都有")
    eq("tan［" + _frac("π", "2") + "（" + X + "+2）+" + _frac("π", "3") + "］=tan（"
       + _frac("π", "2") + X + "+" + _frac("π", "3") + "），")
    para("所以，函数的周期为 2．")
    para("由 −" + _frac("π", "2") + "+" + K + "π&lt;" + _frac("π", "2") + X + "+"
         + _frac("π", "3") + "&lt;" + _frac("π", "2") + "+" + K + "π，" + K + "∈" + Z
         + " 解得")
    eq("−" + _frac("5", "3") + "+2" + K + "&lt;" + X + "&lt;" + _frac("1", "3") + "+2" + K
       + "，" + K + "∈" + Z + "．")
    para("因此，函数的单调递增区间为（−" + _frac("5", "3") + "+2" + K + "，" + _frac("1", "3")
         + "+2" + K + "），" + K + "∈" + Z + "．")

    # ---------------- 练习（5.4.3） ----------------
    h2("练习")
    item("1. 借助函数 " + Y + "=tan " + X + " 的图象解不等式 tan " + X + "≥−1，" + X
         + "∈［0，" + _frac("π", "2") + "）∪（" + _frac("π", "2") + "，π）．")
    item("2. 观察正切曲线，写出满足下列条件的 " + X + " 值的范围：")
    item("（1）tan " + X + "&gt;0；　　　（2）tan " + X + "=0；　　　（3）tan " + X
         + "&lt;0．")
    item("3. 求函数 " + Y + "=tan 3" + X + " 的定义域．")
    item("4. 求下列函数的周期：")
    item("（1）" + Y + "=tan 2" + X + "，" + X + "≠" + _frac("π", "4") + "+" + _frac(K + "π", "2")
         + "（" + K + "∈" + Z + "）；　　　（2）" + Y + "=5tan " + _frac(X, "2") + "，" + X
         + "≠（2" + K + "+1）π（" + K + "∈" + Z + "）．")
    item("5. 不通过求值，比较下列各组中两个正切值的大小：")
    item("（1）tan（−52°）与 tan（−47°）；　　　（2）tan " + _frac("13π", "4") + " 与 tan "
         + _frac("17π", "5") + "．")

    # ---------------- 习题 5.4 ----------------
    raw('<h1 class="sec mid">习题 5.4</h1>')
    h3("复习巩固")
    item("1. 画出下列函数的简图：")
    item("（1）" + Y + "=1−sin " + X + "，" + X + "∈［0，2π］；　　　　（2）" + Y
         + "=3cos " + X + "+1，" + X + "∈［0，2π］．")
    item("2. 求下列函数的周期：")
    item("（1）" + Y + "=sin " + _frac("2", "3") + X + "，" + X + "∈" + Rz
         + "；　　　　（2）" + Y + "=" + _frac("1", "2") + "cos 4" + X + "，" + X + "∈"
         + Rz + "．")
    item("3. 下列函数中，哪些是奇函数？哪些是偶函数？哪些既不是奇函数，也不是偶函数？")
    item("（1）" + Y + "=|sin " + X + "|；　　　（2）" + Y + "=1−cos 2" + X + "；")
    item("（3）" + Y + "=−3sin 2" + X + "；　　　（4）" + Y + "=1+2tan " + X + "．")
    item("4. 求使下列函数取得最大值、最小值的自变量 " + X + " 的集合，并求出最大值、"
         "最小值：")
    item("（1）" + Y + "=1−" + _frac("1", "2") + "cos " + _frac("π", "3") + X + "，" + X
         + "∈" + Rz + "；　　　　（2）" + Y + "=3sin（2" + X + "+" + _frac("π", "4")
         + "），" + X + "∈" + Rz + "；")
    item("（3）" + Y + "=−" + _frac("3", "2") + "cos（" + _frac("1", "2") + X + "−"
         + _frac("π", "6") + "），" + X + "∈" + Rz + "；")
    item("（4）" + Y + "=" + _frac("1", "2") + "sin（" + _frac("1", "2") + X + "+" + _frac("π", "3")
         + "），" + X + "∈" + Rz + "．")
    item("5. 利用函数的单调性比较下列各组中两个三角函数值的大小：")
    item("（1）sin 103°15′与 sin 164°30′；　　　（2）cos（−" + _frac("3", "10") + "π）与 "
         "cos（−" + _frac("4", "9") + "π）；")
    item("（3）sin 508°与 sin 144°；　　　（4）cos " + _frac("47", "10") + "π 与 cos "
         + _frac("44", "9") + "π．")
    item("6. 求下列函数的单调区间：")
    item("（1）" + Y + "=1+sin " + X + "，" + X + "∈［0，2π］；　　　（2）" + Y
         + "=−cos " + X + "，" + X + "∈［0，2π］．")
    item("7. 求函数 " + Y + "=−tan（" + X + "+" + _frac("π", "6") + "）+2 的定义域．")
    item("8. 求函数 " + Y + "=tan（2" + X + "−" + _frac("π", "3") + "），" + X + "≠"
         + _frac("5π", "12") + "+" + _frac(K + "π", "2") + "（" + K + "∈" + Z + "）的周期．")
    item("9. 利用正切函数的单调性比较下列各组中两个函数值的大小：")
    item("（1）tan（−" + _frac("π", "5") + "）与 tan（−" + _frac("3π", "7") + "）；　　　"
         "（2）tan 1&#8201;519°与 tan 1&#8201;493°；")
    item("（3）tan 6" + _frac("9", "11") + "π 与 tan（−" + _frac("5", "11") + "3π）；　　　"
         "（4）tan " + _frac("7π", "8") + " 与 tan " + _frac("π", "6") + "．")

    h3("综合运用")
    item("10. 求下列函数的值域：")
    item("（1）" + Y + "=sin " + X + "，" + X + "∈［" + _frac("π", "4") + "，" + _frac("5π", "4")
         + "］；　　　（2）" + Y + "=cos（" + X + "+" + _frac("π", "3") + "），" + X
         + "∈［0，" + _frac("π", "2") + "］．")
    item("11. 根据正弦函数、余弦函数的图象，写出使下列不等式成立的 " + X + " 的取值集合：")
    item("（1）sin " + X + "≥" + _frac("√3", "2") + "（" + X + "∈" + Rz + "）；　　　"
         "（2）√2+2cos " + X + "≥0（" + X + "∈" + Rz + "）．")
    item("12. 下列四个函数中，以 π 为最小正周期，且在区间（" + _frac("π", "2")
         + "，π）上单调递减的是（　　）．")
    item("（A）" + Y + "=|sin " + X + "|　　　（B）" + Y + "=cos " + X + "　　　（C）"
         + Y + "=tan " + X + "　　　（D）" + Y + "=cos " + _frac(X, "2"))
    item("13. 若 " + X + " 是斜三角形的一个内角，写出使下列不等式成立的 " + X + " 的集合：")
    item("（1）1+tan " + X + "≤0；　　　（2）tan " + X + "−√3≥0．")
    item("14. 求函数 " + Y + "=−tan（2" + X + "−" + _frac("3π", "4") + "）的单调区间．")
    item("15. 已知函数 " + Y + "=<i>f</i>（" + X + "）是定义在 " + Rz + " 上周期为 2 的"
         "奇函数，若 <i>f</i>（0.5）=1，求 <i>f</i>（1），<i>f</i>（3.5）的值．")
    item("16. 已知函数 <i>f</i>（" + X + "）=" + _frac("1", "2") + "sin（2" + X + "−"
         + _frac("π", "3") + "），" + X + "∈" + Rz + "．")
    item("（1）求 <i>f</i>（" + X + "）的最小正周期；　　　（2）求 <i>f</i>（" + X
         + "）在区间［−" + _frac("π", "4") + "，" + _frac("π", "4") + "］上的最大值和"
         "最小值．")

    h3("拓广探索")
    item("17. 在直角坐标系中，已知⊙" + O + " 是以原点 " + O + " 为圆心，半径长为 2 的圆，"
         "角 " + X + "（rad）的终边与⊙" + O + " 的交点为 <i>B</i>，求点 <i>B</i> 的纵坐标 "
         + Y + " 关于 " + X + " 的函数解析式，并借助信息技术画出其图象．")
    item("18. 已知函数 " + Y + "=<i>f</i>（" + X + "）（" + X + "∈" + Rz + "）是周期函数，"
         "周期为 2，其部分图象如图所示，")
    cfig(221, (296, 582, 512, 670), "s54-che18.png", "（第 18 题）", "fig md")
    item("（1）写出函数 " + Y + "=<i>f</i>（" + X + "）的解析式；")
    item("（2）画出函数 " + Y + "=<i>f</i>（" + X + "+1）的图象．")
    item("19. 容易知道，正弦函数 " + Y + "=sin " + X + " 是奇函数，正弦曲线关于原点对称，"
         "即原点是正弦曲线的对称中心．除原点外，正弦曲线还有其他对称中心吗？如果有，"
         "那么对称中心的坐标是什么？另外，正弦曲线是轴对称图形吗？如果是，那么对称轴的"
         "方程是什么？你能用已经学过的正弦函数性质解释上述现象吗？对余弦函数和正切函数，"
         "讨论上述同样的问题．")

    return out


def _reshape_53(blocks):
    """5.3 诱导公式（教材第 195–202 页）。

    机抽稿的问题：公式二～公式六的蓝框整块丢失；图 5.3-1～5.3-5 五张单位圆对称图未裁；
    「任意角→锐角」的转化框图被拍成一行文字；例 1/例 2/例 4 的多行推导被并成一段；
    练习 4 的七列填表消失。按原页重写。图注归页面，裁图不含教材原图注（D-427）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def intro(h):
        raw('<p class="intro">' + h + "</p>")

    def item(h):
        raw('<p class="sub">' + h + "</p>")

    def eq(h):
        raw('<p class="eq">' + h + "</p>")

    def eqs(rows):
        raw('<p class="eqstack">' + "<br>".join(rows) + "</p>")

    def law(h):
        raw('<p class="law">' + h + "</p>")

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    def note(h):
        raw('<aside class="note">' + h + "</aside>")

    def sidebox(h):
        raw('<div class="box think side"><div class="tag">思考</div><p>' + h + "</p></div>")

    def box(tag, inner):
        out.append({"kind": "box", "tag": tag, "inner": inner})

    def boxraw(tag, html):
        out.append({"kind": "box", "tag": tag,
                    "inner": [{"kind": "raw", "html": html}]})

    def cfig(page, rect, name, cap=None, cls="fig", pad=0):
        src = _crop(page, rect, name, pad=pad)
        body = '<img src="' + src + '" alt="">'
        if cap:
            body += '<p class="figcap">' + cap + "</p>"
        raw('<figure class="' + cls + '">' + body + "</figure>")

    def cimg(page, rect, name):
        return '<img src="' + _crop(page, rect, name) + '" alt="">'

    def grp2(t):
        raw('<p class="grp2">' + t + "</p>")

    def lawbox(rows):
        raw('<div class="lawbox">' + "".join('<p class="eq">' + r + "</p>" for r in rows)
            + "</div>")

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">' + no + '</span>'
            '<span class="stem">' + stem + "</span></p></div>")

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>' + h + "</p>")

    def prf(h):
        raw('<p class="sol"><span class="lead">证明：</span>' + h + "</p>")

    def anal(h):
        raw('<p class="sol"><span class="lead">分析：</span>' + h + "</p>")

    A = "<i>α</i>"
    B = "<i>β</i>"
    G = "<i>γ</i>"
    X = "<i>x</i>"
    Y = "<i>y</i>"
    Z = "<b>Z</b>"
    O = "<i>O</i>"
    K = "<i>k</i>"
    PI = "π"
    P = "<i>P</i>"
    P1 = "<i>P</i><sub>1</sub>"
    P2 = "<i>P</i><sub>2</sub>"
    P3 = "<i>P</i><sub>3</sub>"
    P4 = "<i>P</i><sub>4</sub>"
    P5 = "<i>P</i><sub>5</sub>"
    fill = '<span class="fill"></span>'

    # ---------------- 引子 ----------------
    intro("前面利用圆的几何性质，得到了同角三角函数之间的基本关系．我们知道，圆的最重要的"
          "性质是对称性，而对称性（如奇偶性）也是函数的重要性质．由此想到，可以利用圆的"
          "对称性，研究三角函数的对称性．")

    # ---------------- 探究 1 ----------------
    boxraw("探究1",
           "<p>如图 5.3-1，在直角坐标系内，设任意角 " + A + " 的终边与单位圆交于点 "
           + P1 + "．</p>"
           '<div class="figcell r" style="width:34%">'
           + cimg(195, (372, 292, 482, 432), "s53-1.png")
           + '<p class="figcap">图 5.3-1</p></div>'
           "<p>（1）作 " + P1 + " 关于原点的对称点 " + P2 + "，以 <i>OP</i><sub>2</sub> 为终边"
           "的角 " + B + " 与角 " + A + " 有什么关系？角 " + B + "，" + A + " 的三角函数值之间"
           "有什么关系？</p>"
           "<p>（2）如果作 " + P1 + " 关于 " + X + " 轴（或 " + Y + " 轴）的对称点 " + P3
           + "（或 " + P4 + "），那么又可以得出什么结论？</p>")

    para("下面，借助单位圆的对称性进行探究．")
    cfig(195, (372, 492, 478, 632), "s53-2.png", "图 5.3-2", "fig rgt")
    para("如图 5.3-2，以 <i>OP</i><sub>2</sub> 为终边的角 " + B + " 都是与角 π+" + A
         + " 终边相同的角，即 " + B + "=2" + K + "π+（π+" + A + "）（" + K
         + "∈" + Z + "）．因此，只要探究角 π+" + A + " 与 " + A + " 的三角函数值之间的关系"
         "即可．")
    para("设 " + P1 + "（" + X + "<sub>1</sub>，" + Y + "<sub>1</sub>），" + P2 + "（" + X
         + "<sub>2</sub>，" + Y + "<sub>2</sub>）．因为 " + P2 + " 是点 " + P1
         + " 关于原点的对称点，所以")
    eq(X + "<sub>2</sub>=−" + X + "<sub>1</sub>，" + Y + "<sub>2</sub>=−" + Y
       + "<sub>1</sub>．")
    para("根据三角函数的定义，得")
    eq("sin " + A + "=" + Y + "<sub>1</sub>，　　　cos " + A + "=" + X + "<sub>1</sub>，　　　"
       "tan " + A + "=" + _frac(Y + "<sub>1</sub>", X + "<sub>1</sub>") + "；")
    eq("sin（π+" + A + "）=" + Y + "<sub>2</sub>，　　cos（π+" + A + "）=" + X
       + "<sub>2</sub>，　　tan（π+" + A + "）="
       + _frac(Y + "<sub>2</sub>", X + "<sub>2</sub>") + "．")
    para("从而得")
    note("角 π+" + A + " 还可以看作是角 " + A + " 的终边按逆时针方向旋转角 π 得到的．")

    # ---------------- 公式二 ----------------
    grp2("公式二")
    lawbox(["sin（π+" + A + "）=−sin " + A + "，",
            "cos（π+" + A + "）=−cos " + A + "，",
            "tan（π+" + A + "）=tan " + A + "．"])

    # ---------------- 公式三 ----------------
    cfig(196, (384, 58, 486, 200), "s53-3.png", "图 5.3-3", "fig rgt")
    para("如图 5.3-3，作 " + P1 + " 关于 " + X + " 轴的对称点 " + P3 + "，则以 <i>OP</i>"
         "<sub>3</sub> 为终边的角为 −" + A + "，并且有")
    grp2("公式三")
    lawbox(["sin（−" + A + "）=−sin " + A + "，",
            "cos（−" + A + "）=cos " + A + "，",
            "tan（−" + A + "）=−tan " + A + "．"])

    # ---------------- 公式四 ----------------
    cfig(196, (382, 244, 486, 384), "s53-4.png", "图 5.3-4", "fig rgt")
    para("如图 5.3-4，作 " + P1 + " 关于 " + Y + " 轴的对称点 " + P4 + "，则以 <i>OP</i>"
         "<sub>4</sub> 为终边的角为 π−" + A + "，并且有")
    grp2("公式四")
    lawbox(["sin（π−" + A + "）=sin " + A + "，",
            "cos（π−" + A + "）=−cos " + A + "，",
            "tan（π−" + A + "）=−tan " + A + "．"])
    note("请你类比公式二，证明公式三和公式四．")

    # ---------------- 例 1 ----------------
    ex("例 1", "利用公式求下列三角函数值：")
    item("（1）cos 225°；　　　　（2）sin " + _frac("8π", "3") + "；")
    item("（3）sin（−" + _frac("16π", "3") + "）；　　　（4）tan（−2&#8201;040°）．")
    sol("（1）cos 225°=cos（180°+45°）")
    eqs(["　　　　=−cos 45°=−" + _frac("√2", "2") + "；",
         "（2）sin " + _frac("8π", "3") + "=sin（2π+" + _frac("2π", "3") + "）",
         "　　　=sin " + _frac("2π", "3") + "=sin（π−" + _frac("π", "3") + "）",
         "　　　=sin " + _frac("π", "3") + "=" + _frac("√3", "2") + "；",
         "（3）sin（−" + _frac("16π", "3") + "）=−sin " + _frac("16π", "3"),
         "　　　=−sin（5π+" + _frac("π", "3") + "）",
         "　　　=−（−sin " + _frac("π", "3") + "）=" + _frac("√3", "2") + "；",
         "（4）tan（−2&#8201;040°）=−tan 2&#8201;040°",
         "　　　=−tan（6×360°−120°）",
         "　　　=tan 120°=tan（180°−60°）",
         "　　　=−tan 60°=−√3．"])

    # ---------------- 思考 ----------------
    box("思考", [
        {"kind": "raw", "html":
         "<p>由例 1，你对公式一～公式四的作用有什么进一步的认识？你能自己归纳一下把任意角"
         "的三角函数转化为锐角三角函数的步骤吗？</p>"},
    ])

    para("利用公式一～公式四，可以把任意角的三角函数转化为锐角三角函数，一般可按下面步骤"
         "进行：")
    raw('<div class="flow">'
        '<div class="frow"><div class="fbox">任意负角的<br>三角函数</div>'
        '<div class="farr">用公式三或一 →</div>'
        '<div class="fbox">任意正角的<br>三角函数</div></div>'
        '<div class="frow"><div class="fbox">任意正角的<br>三角函数</div>'
        '<div class="farr">用公式一 →</div>'
        '<div class="fbox">0～2π 的角<br>的三角函数</div></div>'
        '<div class="frow"><div class="fbox">0～2π 的角<br>的三角函数</div>'
        '<div class="farr">用公式二或四 →</div>'
        '<div class="fbox">锐角的<br>三角函数</div></div></div>')
    para("数学史上，求三角函数值曾经是一个重要而困难的问题．数学家制作了锐角三角函数表，"
         "并通过公式一～公式四，按上述步骤解决了问题．现在，我们可以利用计算工具方便地求"
         "任意角的三角函数值，所以这些公式的“求值”作用已经不重要了，但它们所体现的三角"
         "函数的对称性，在解决三角函数的各种问题中却依然有重要的作用．")

    # ---------------- 例 2 ----------------
    ex("例 2", "化简")
    eq(_frac("cos（180°+" + A + "）sin（" + A + "+360°）",
             "tan（−" + A + "−180°）cos（−180°+" + A + "）") + "．")
    sol("tan（−" + A + "−180°）=tan［−（180°+" + A + "）］")
    eqs(["　　　=−tan（180°+" + A + "）",
         "　　　=−tan " + A + "，",
         "cos（−180°+" + A + "）=cos［−（180°−" + A + "）］",
         "　　　=cos（180°−" + A + "）",
         "　　　=−cos " + A + "，"])

    # ---------------- p198 ----------------
    para("所以")
    eq("原式=" + _frac("−cos " + A + "sin " + A,
                       "（−tan " + A + "）（−cos " + A + "）")
       + "=−cos " + A + "．")

    # ---------------- 练习（p198） ----------------
    h2("练习")
    item("1. 将下列三角函数转化为锐角三角函数，并填在题中横线上：")
    item("（1）cos " + _frac("13", "9") + "π=" + fill + "；　　　（2）sin（1+π）=" + fill
       + "；　　　（3）sin（−" + _frac("π", "5") + "）=" + fill + "；")
    item("（4）tan（−70°6′）=" + fill + "；　　（5）cos " + _frac("6π", "7") + "=" + fill
       + "；　　（6）tan 1&#8201;000°21′=" + fill + "．")
    item("2. 利用公式求下列三角函数值：")
    item("（1）cos（−420°）；　　　（2）sin（−" + _frac("7", "6") + "π）；　　　"
       "（3）tan（−1&#8201;140°）；")
    item("（4）cos（−" + _frac("77", "6") + "π）；　　　（5）tan 315°；　　　"
       "（6）sin（−" + _frac("11", "4") + "π）．")
    item("3. 化简：")
    item("（1）sin（−" + A + "−180°）cos（−" + A + "）sin（−" + A + "+180°）；")
    item("（2）cos<sup>3</sup>（−" + A + "）sin（2π+" + A + "）tan<sup>2</sup>（−" + A
       + "−π）．")
    item("4. 填表：")
    raw('<p class="tabcap">表 5.3-1</p>'
        '<table class="ntab t53"><tr><th>' + A + "</th>"
        "<th>−" + _frac("4π", "3") + "</th><th>−" + _frac("5π", "4") + "</th>"
        "<th>−" + _frac("5π", "3") + "</th><th>−" + _frac("7π", "4") + "</th>"
        "<th>−" + _frac("8π", "3") + "</th><th>−" + _frac("11π", "4") + "</th></tr>"
        "<tr><th>sin " + A + "</th><td></td><td></td><td></td><td></td><td></td><td></td></tr>"
        "<tr><th>cos " + A + "</th><td></td><td></td><td></td><td></td><td></td><td></td></tr>"
        "<tr><th>tan " + A + "</th><td></td><td></td><td></td><td></td><td></td><td></td></tr>"
        "</table>")

    para("下面在探究 1 的基础上继续探究．")
    box("探究2", [
        {"kind": "raw", "html":
         "<p>作 " + P1 + " 关于直线 " + Y + "=" + X + " 的对称点 " + P5
         + "，以 <i>OP</i><sub>5</sub> 为终边的角 " + G + " 与角 " + A
         + " 有什么关系？角 " + G + " 与角 " + A + " 的三角函数值之间有什么关系？</p>"},
    ])
    para("如图 5.3-5，以 <i>OP</i><sub>5</sub> 为终边的角 " + G + " 都是与角 "
         + _frac("π", "2") + "−" + A + " 终边相同的角，即 " + G + "=2" + K + "π+（"
         + _frac("π", "2") + "−" + A + "）（" + K + "∈" + Z + "）．因此，只要探究 "
         + _frac("π", "2") + "−" + A + " 与 " + A + " 的三角函数值之间的关系即可．")

    # ---------------- p199 ----------------
    cfig(199, (396, 58, 510, 196), "s53-5.png", "图 5.3-5", "fig rgt")
    para("设 " + P5 + "（" + X + "<sub>5</sub>，" + Y + "<sub>5</sub>），由于 " + P5
         + " 是点 " + P1 + " 关于直线 " + Y + "=" + X + " 的对称点，可以证明")
    eq(X + "<sub>5</sub>=" + Y + "<sub>1</sub>，" + Y + "<sub>5</sub>=" + X
       + "<sub>1</sub>．　　①")
    para("根据三角函数的定义，得")
    eq("sin（" + _frac("π", "2") + "−" + A + "）=" + Y + "<sub>5</sub>，　　cos（"
       + _frac("π", "2") + "−" + A + "）=" + X + "<sub>5</sub>．")
    para("从而得")
    grp2("公式五")
    lawbox(["sin（" + _frac("π", "2") + "−" + A + "）=cos " + A + "，",
            "cos（" + _frac("π", "2") + "−" + A + "）=sin " + A + "．"])
    sidebox("你能利用平面几何的知识，就图 5.3-5 所示的情况证明①式吗？其他情况呢？")
    box("探究3", [
        {"kind": "raw", "html": "<p>作 " + P5 + " 关于 " + Y + " 轴的对称点，又能得到"
                                "什么结论？</p>"},
    ])
    para("类似地，可得")
    grp2("公式六")
    lawbox(["sin（" + _frac("π", "2") + "+" + A + "）=cos " + A + "，",
            "cos（" + _frac("π", "2") + "+" + A + "）=−sin " + A + "．"])
    sidebox("角 " + _frac("π", "2") + "+" + A + " 的终边与角 " + A + " 的终边具有怎样的"
            "对称性？据此你将如何证明公式六？")
    para("利用公式五或公式六，可以实现正弦函数与余弦函数的相互转化．")
    law("公式一～公式六都叫做<span class=\"kw\">诱导公式</span>．")

    # ---------------- 例 3 ----------------
    ex("例 3", "证明：")
    item("（1）sin（" + _frac("3π", "2") + "−" + A + "）=−cos " + A + "；")
    item("（2）cos（" + _frac("3π", "2") + "+" + A + "）=sin " + A + "．")
    prf("（1）sin（" + _frac("3π", "2") + "−" + A + "）=sin［π+（" + _frac("π", "2")
        + "−" + A + "）］")
    eqs(["　　　=−sin（" + _frac("π", "2") + "−" + A + "）=−cos " + A + "；",
         "（2）cos（" + _frac("3π", "2") + "+" + A + "）=cos［π+（" + _frac("π", "2")
         + "+" + A + "）］",
         "　　　=−cos（" + _frac("π", "2") + "+" + A + "）=sin " + A + "．"])

    # ---------------- 例 4 ----------------
    ex("例 4", "化简")
    eq(_frac("sin（2π−" + A + "）cos（π+" + A + "）cos（" + _frac("π", "2") + "+" + A
             + "）cos（" + _frac("11π", "2") + "−" + A + "）",
             "cos（π−" + A + "）sin（3π−" + A + "）sin（−π−" + A + "）sin（"
             + _frac("9π", "2") + "+" + A + "）") + "．")
    sol("原式")
    eqs(["　　=" + _frac("（−sin " + A + "）（−cos " + A + "）（−sin " + A + "）cos［5π+（"
                        + _frac("π", "2") + "−" + A + "）］",
                        "（−cos " + A + "）sin（π−" + A + "）［−sin（π+" + A + "）］sin［4π+（"
                        + _frac("π", "2") + "+" + A + "）］"),
         "　　=" + _frac("−sin<sup>2</sup>" + A + "cos " + A + "［−cos（" + _frac("π", "2")
                        + "−" + A + "）］",
                        "（−cos " + A + "）sin " + A + "［−（−sin " + A + "）］sin（"
                        + _frac("π", "2") + "+" + A + "）"),
         "　　=−" + _frac("sin " + A, "cos " + A) + "=−tan " + A + "．"])

    # ---------------- 例 5 ----------------
    ex("例 5", "已知 sin（53°−" + A + "）=" + _frac("1", "5")
       + "，且 −270°&lt;" + A + "&lt;−90°，求 sin（37°+" + A + "）的值．")
    anal("联系条件与结论，注意到（53°−" + A + "）+（37°+" + A + "）=90°，由此可利用诱导"
         "公式解决．")
    sol("因为（53°−" + A + "）+（37°+" + A + "）=90°，所以由诱导公式五，得")
    eqs(["　　　sin（37°+" + A + "）=sin［90°−（53°−" + A + "）］",
         "　　　　　　　　　=cos（53°−" + A + "）．",
         "因为　　　−270°&lt;" + A + "&lt;−90°，",
         "所以　　　143°&lt;53°−" + A + "&lt;323°．"])
    para("由 sin（53°−" + A + "）=" + _frac("1", "5") + "&gt;0，得 143°&lt;53°−" + A
         + "&lt;180°．")
    para("所以　　　cos（53°−" + A + "）=−√<span class=\"ovl\">1−sin<sup>2</sup>（53°−"
         + A + "）</span>=−√（1−（" + _frac("1", "5")
         + "）<sup>2</sup>）=−" + _frac("2√6", "5") + "，")
    para("所以　　　sin（37°+" + A + "）=−" + _frac("2√6", "5") + "．")

    # ---------------- 练习（p201） ----------------
    h2("练习")
    item("1. 用诱导公式求下列三角函数值（可用计算工具，第（3）（4）（6）题精确到 0.000&#8201;1）：")
    item("（1）cos " + _frac("65", "6") + "π；　　　（2）sin（−" + _frac("31", "4")
       + "π）；　　　（3）cos（−1&#8201;182°13′）；")
    item("（4）sin 670°39′；　　　（5）tan（−" + _frac("26", "3") + "π）；　　　"
       "（6）tan 580°21′．")
    item("2. 证明：")
    item("（1）cos（" + _frac("5", "2") + "π−" + A + "）=sin " + A + "；　　　　（2）cos（"
       + _frac("7", "2") + "π+" + A + "）=sin " + A + "；")
    item("（3）sin（" + _frac("9", "2") + "π−" + A + "）=cos " + A + "；　　　　（4）sin（"
       + _frac("11", "2") + "π−" + A + "）=−cos " + A + "．")
    item("3. 化简：")
    item("（1）" + _frac("cos（" + A + "−" + _frac("π", "2") + "）",
                      "sin（" + _frac("5π", "2") + "+" + A + "）")
       + "sin（" + A + "−2π）cos（2π−" + A + "）；")
    item("（2）cos<sup>2</sup>（−" + A + "）" + _frac("tan（2π+" + A + "）",
                                                   "cos（" + _frac("π", "2") + "+" + A + "）")
       + "；")
    item("（3）" + _frac("cos（" + A + "−3π）cos（" + _frac("3π", "2") + "−" + A + "）",
                      "sin<sup>2</sup>（" + A + "−" + _frac("π", "2") + "）") + "．")

    # ---------------- 习题 5.3 ----------------
    raw('<h1 class="sec mid">习题 5.3</h1>')
    h3("复习巩固")
    item("1. 用诱导公式求下列三角函数值（可用计算工具，第（2）（3）（4）（5）题精确到 "
         "0.000&#8201;1）：")
    item("（1）cos（−" + _frac("17π", "4") + "）；　　　（2）sin（−1&#8201;574°）；　　　"
       "（3）sin（−2&#8201;160°52′）；")
    item("（4）cos（−1&#8201;751°36′）；　　　（5）cos 1&#8201;615°8′；　　　"
       "（6）sin（−" + _frac("26", "3") + "π）．")
    item("2. 求证：")
    item("（1）sin（360°−" + A + "）=−sin " + A + "；　　（2）cos（360°−" + A
       + "）=cos " + A + "；")
    item("（3）tan（360°−" + A + "）=−tan " + A + "．")
    item("3. 化简：")
    item("（1）1+sin（" + A + "−2π）sin（π+" + A + "）−2cos<sup>2</sup>（−" + A + "）；")
    item("（2）sin（−1&#8201;071°）sin 99°+sin（−171°）sin（−261°）．")
    item("4. 在单位圆中，已知角 " + A + " 的终边与单位圆的交点为 " + P + "（−"
       + _frac("3", "5") + "，" + _frac("4", "5") + "），分别求角 π+" + A + "，−" + A
       + "，" + _frac("π", "2") + "+" + A + " 的正弦、余弦函数值．")

    h3("综合运用")
    item("5. 已知 sin（" + _frac("7π", "2") + "+" + A + "）=" + _frac("3", "5")
       + "，那么 cos " + A + "=（　　）．")
    item("（A）−" + _frac("4", "5") + "　　　（B）−" + _frac("3", "5") + "　　　（C）"
       + _frac("3", "5") + "　　　（D）" + _frac("4", "5"))
    item("6. 已知 sin（π+" + A + "）=−" + _frac("1", "2") + "，计算：")
    item("（1）sin（5π−" + A + "）；　　　（2）sin（" + _frac("π", "2") + "+" + A
       + "）；　　　（3）cos（" + A + "−" + _frac("3π", "2") + "）；")
    item("（4）<span class=\"nw\">tan（" + _frac("π", "2") + "−" + A + "）</span>．")
    item("7. 在△<i>ABC</i> 中，试判断下列关系是否成立，并说明理由．")
    item("（1）cos（<i>A</i>+<i>B</i>）=cos <i>C</i>；　　　　（2）sin（<i>A</i>+<i>B</i>）"
       "=sin <i>C</i>；")
    item("（3）sin " + _frac("<i>A</i>+<i>B</i>", "2") + "=sin "
       + _frac("<i>C</i>", "2") + "；　　　　（4）cos "
       + _frac("<i>A</i>+<i>B</i>", "2") + "=cos " + _frac("<i>C</i>", "2") + "．")
    item("8. 已知 sin（" + _frac("π", "3") + "−" + X + "）=" + _frac("1", "3")
       + "，且 0&lt;" + X + "&lt;" + _frac("π", "2") + "，求 sin（" + _frac("π", "6")
       + "+" + X + "）和 cos（" + _frac("2π", "3") + "+" + X + "）的值．")

    h3("拓广探索")
    item("9. 化简下列各式，其中 <i>n</i>∈" + Z + "：")
    item("（1）sin（" + _frac("<i>n</i>π", "2") + "+" + A + "）；　　　（2）cos（"
       + _frac("<i>n</i>π", "2") + "−" + A + "）．")
    item("10. 借助单位圆，还可以建立角的终边之间的哪些特殊位置关系？由此还能得到三角函数"
         "值之间的哪些恒等关系？")

    return out


def _reshape_52(blocks):
    """5.2 三角函数的概念（教材第 184–193 页）。

    机抽稿的问题：定义 (1)(2)(3) 里的竖式分式 y/x 被拍成斜杠；表 5.2-1 与练习 1 的
    填表整块丢失；例 2 的相似三角形推导被并成一行；图 5.2-6 三个象限符号图未裁。
    按原页重写。图注归页面，裁图不含教材原图注（口径见 D-427）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def item(h):
        raw('<p class="sub">' + h + "</p>")

    def eq(h):
        raw('<p class="eq">' + h + "</p>")

    def eqs(rows):
        raw('<p class="eqstack">' + "<br>".join(rows) + "</p>")

    def law(h):
        raw('<p class="law">' + h + "</p>")

    def h2(t):
        out.append({"kind": "h2", "text": t})

    def h3(t):
        out.append({"kind": "h3", "text": t})

    def note(h):
        raw('<aside class="note">' + h + "</aside>")

    def box(tag, inner):
        out.append({"kind": "box", "tag": tag, "inner": inner})

    def cfig(page, rect, name, cap=None, cls="fig", pad=0):
        src = _crop(page, rect, name, pad=pad)
        body = '<img src="' + src + '" alt="">'
        if cap:
            body += '<p class="figcap">' + cap + "</p>"
        raw('<figure class="' + cls + '">' + body + "</figure>")

    def cimg(page, rect, name):
        return '<img src="' + _crop(page, rect, name) + '" alt="">'

    def lawbox(rows, tail=None):
        h = '<div class="lawbox">'
        h += "".join('<p class="eq">' + r + "</p>" for r in rows)
        if tail:
            h += '<p class="eq">' + tail + "</p>"
        h += "</div>"
        raw(h)

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">' + no + '</span>'
            '<span class="stem">' + stem + "</span></p></div>")

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>' + h + "</p>")

    def prf(h):
        raw('<p class="sol"><span class="lead">证明：</span>' + h + "</p>")

    def anal(h):
        raw('<p class="sol"><span class="lead">分析：</span>' + h + "</p>")

    A = "<i>α</i>"
    B = "<i>β</i>"
    X = "<i>x</i>"
    Y = "<i>y</i>"
    Z = "<b>Z</b>"
    Rz = "<b>R</b>"
    O = "<i>O</i>"
    P = "<i>P</i>"
    M = "<i>M</i>"
    R = "<i>r</i>"
    T = "<i>θ</i>"
    K = "<i>k</i>"
    PI = "π"
    fill = '<span class="fill"></span>'

    # ---------------- 引入 ----------------
    para("在弧度制下，我们已经将角的范围扩展到全体实数．下面借助这些知识研究上一节"
         "开头提出的问题．不失一般性，先研究单位圆上点的运动．现在的任务是：")
    para("如图 5.2-1，单位圆<span class=\"odot\">⊙</span>" + O + " 上的点 " + P + " 以 <i>A</i> 为起点做逆时针"
         "方向旋转，建立一个数学模型，刻画点 " + P + " 的位置变化情况．")
    cfig(184, (96, 148, 198, 236), "s52-1.png", "图 5.2-1", "fig lft")

    # ---------------- 5.2.1 ----------------
    h2("5.2.1　三角函数的概念")
    para("根据研究函数的经验，我们利用直角坐标系来研究上述问题．")
    para("如图 5.2-2，以单位圆的圆心 " + O + " 为原点，以射线 <i>OA</i> 为 " + X
         + " 轴的非负半轴，建立直角坐标系，点 <i>A</i> 的坐标为（1，0），点 " + P
         + " 的坐标为（" + X + "，" + Y + "）．射线 <i>OA</i> 从 " + X + " 轴的非负"
         "半轴开始，绕点 " + O + " 按逆时针方向旋转角 " + A + "，终止位置为 <i>OP</i>．")
    cfig(184, (405, 335, 545, 447), "s52-2.png", "图 5.2-2", "fig xs")

    box("探究", [
        {"kind": "raw", "html":
         "<p>当 " + A + "=" + _frac(PI, "6") + " 时，点 " + P + " 的坐标是什么？当 "
         + A + "=" + _frac(PI, "2") + " 或 " + _frac("2π", "3") + " 时，点 " + P
         + " 的坐标又是什么？它们是唯一确定的吗？</p>"
         "<p>一般地，任意给定一个角 " + A + "，它的终边 <i>OP</i> 与单位圆交点 " + P
         + " 的坐标能唯一确定吗？</p>"},
    ])

    para("利用勾股定理可以发现，当 " + A + "=" + _frac(PI, "6") + " 时，点 " + P
         + " 的坐标是（" + _frac("√3", "2") + "，" + _frac("1", "2") + "）；当 " + A
         + "=" + _frac(PI, "2") + " 或 " + _frac("2π", "3") + " 时，点 " + P
         + " 的坐标分别是（0，1）和（−" + _frac("1", "2") + "，" + _frac("√3", "2")
         + "）．它们都是唯一确定的．")
    para("一般地，任意给定一个角 " + A + "∈" + Rz + "，它的终边 <i>OP</i> 与单位圆"
         "交点 " + P + " 的坐标，无论是横坐标 " + X + " 还是纵坐标 " + Y + "，都是唯一"
         "确定的．所以，点 " + P + " 的横坐标 " + X + "、纵坐标 " + Y + " 都是角 " + A
         + " 的函数．下面给出这些函数的定义．")
    para("设 " + A + " 是一个任意角，" + A + "∈" + Rz + "，它的终边 <i>OP</i> 与单位圆"
         "相交于点 " + P + "（" + X + "，" + Y + "）．")

    item("（1）把点 " + P + " 的纵坐标 " + Y + " 叫做 " + A + " 的<b class=\"kw\">正弦"
         "函数</b>（sine function），记作 " + "sin " + A + "，即")
    eq(Y + "=sin " + A + "；")
    item("（2）把点 " + P + " 的横坐标 " + X + " 叫做 " + A + " 的<b class=\"kw\">余弦"
         "函数</b>（cosine function），记作 " + "cos " + A + "，即")
    eq(X + "=cos " + A + "；")
    item("（3）把点 " + P + " 的纵坐标与横坐标的比值 " + _frac(Y, X) + " 叫做 " + A
         + " 的<b class=\"kw\">正切</b>，记作 " + "tan " + A + "，即")
    eq(_frac(Y, X) + "=tan " + A + "（" + X + "≠0）．")

    para("可以看出，当 " + A + "=" + _frac(PI, "2") + "+" + K + "π（" + K + "∈" + Z
         + "）时，" + A + " 的终边在 " + Y + " 轴上，这时点 " + P + " 的横坐标 " + X
         + " 等于 0，所以 " + '<span class="nw">' + _frac(Y, X) + "=tan " + A
         + "</span>" + " 无意义．除此之外，对于确定"
         "的角 " + A + "，" + '<span class="nw">' + _frac(Y, X) + "</span>"
         + " 的值也是唯一确定的．所以，" + '<span class="nw">' + _frac(Y, X) + "=tan "
         + A + "（" + X + "≠0）</span>也是以角为自变量，以单位圆上点的纵坐标与"
         "横坐标的比值为函数值的函数，称为正切函数（tangent function）．")
    para("我们将正弦函数、余弦函数和正切函数统称为<b class=\"kw\">三角函数</b>"
         "（trigonometric function），通常将它们记为：")
    item("正弦函数　" + Y + "=sin " + X + "，" + X + "∈" + Rz + "；")
    item("余弦函数　" + Y + "=cos " + X + "，" + X + "∈" + Rz + "；")
    item("正切函数　" + Y + "=tan " + X + "，" + X + "∈｛" + X + "|" + X + "≠"
         + _frac(PI, "2") + "+" + K + "π（" + K + "∈" + Z + "）｝．")

    box("探究", [
        {"kind": "raw", "html":
         "<p>在初中我们学了锐角三角函数，知道它们都是以锐角为自变量，以比值为函数值"
         "的函数．设 " + X + "<span class=\"nw\">∈（0，" + _frac(PI, "2") + "）</span>，把按锐角三角函数定义求"
         "得的锐角 " + X + " 的正弦记为 <i>z</i><sub>1</sub>，并把按本节三角函数定义"
         "求得的 " + X + " 的正弦记为 <i>y</i><sub>1</sub>．<i>z</i><sub>1</sub> 与 "
         "<i>y</i><sub>1</sub> 相等吗？对于余弦、正切也有相同的结论吗？</p>"},
    ])

    # ---------------- 例 1 ----------------
    ex("例 1", "求 " + _frac("5π", "3") + " 的正弦、余弦和正切值．")
    cfig(185, (420, 600, 540, 735), "s52-3.png", "图 5.2-3", "fig xs")
    sol("在直角坐标系中，作∠<i>AOB</i>=" + _frac("5π", "3") + "（图 5.2-3）．易知"
        "∠<i>AOB</i> 的终边与单位圆的交点坐标为<span class=\"nw\">（" + _frac("1", "2")
        + "，−" + _frac("√3", "2") + "）</span>．所以，")
    eq("sin " + _frac("5π", "3") + "=−" + _frac("√3", "2") + "，")
    eq("cos " + _frac("5π", "3") + "=" + _frac("1", "2") + "，")
    eq("tan " + _frac("5π", "3") + "=−√3．")

    # ---------------- 例 2 ----------------
    ex("例 2", "如图 5.2-4，设 " + A + " 是一个任意角，它的终边上任意一点 " + P
       + "（不与原点 " + O + " 重合）的坐标为（" + X + "，" + Y + "），点 " + P
       + " 与原点的距离为 " + R + "．求证：sin " + A + "=" + _frac(Y, R) + "，cos "
       + A + "=" + _frac(X, R) + "，tan " + A + "=" + _frac(Y, X) + "．")
    cfig(186, (428, 148, 543, 266), "s52-4.png", "图 5.2-4", "fig xs")
    anal("观察图 5.2-5，由△<i>OMP</i>∽△<i>OM</i><sub>0</sub><i>P</i><sub>0</sub>，"
         "根据三角函数的定义可以得到证明．")
    prf("如图 5.2-5，设角 " + A + " 的终边与单位圆交于点 <i>P</i><sub>0</sub>（"
        "<i>x</i><sub>0</sub>，<i>y</i><sub>0</sub>）．分别过点 " + P + "，<i>P</i>"
        "<sub>0</sub> 作 " + X + " 轴的垂线 <i>PM</i>，<i>P</i><sub>0</sub><i>M</i>"
        "<sub>0</sub>，垂足分别为 " + M + "，<i>M</i><sub>0</sub>，则")
    eqs(["<i>P</i><sub>0</sub><i>M</i><sub>0</sub>=|<i>y</i><sub>0</sub>|，<i>PM</i>=|"
         + Y + "|，",
         "<i>OM</i><sub>0</sub>=|<i>x</i><sub>0</sub>|，<i>OM</i>=|" + X + "|，",
         "△<i>OMP</i>∽△<i>OM</i><sub>0</sub><i>P</i><sub>0</sub>．"])
    cfig(186, (430, 325, 540, 440), "s52-5.png", "图 5.2-5", "fig xs")
    para("于是")
    eq(_frac("<i>P</i><sub>0</sub><i>M</i><sub>0</sub>", "1") + "="
       + _frac("<i>PM</i>", R) + "，")
    para("即")
    eq("|<i>y</i><sub>0</sub>|=" + _frac("|" + Y + "|", R) + "．")
    para("因为 <i>y</i><sub>0</sub> 与 " + Y + " 同号，所以")
    eq("<i>y</i><sub>0</sub>=" + _frac(Y, R) + "，")
    para("即")
    eq("sin " + A + "=" + _frac(Y, R) + "．")
    para("同理可得")
    eq("cos " + A + "=" + _frac(X, R) + "，tan " + A + "=" + _frac(Y, X) + "．")
    para("根据勾股定理，" + R + "=√(<i>x</i><sup>2</sup>+<i>y</i><sup>2</sup>)．由例 2 "
         "可知，只要知道角 " + A + " 终边上任意一点 " + P + " 的坐标，就可以求得角 "
         + A + " 的各个三角函数值，并且这些函数值不会随 " + P + " 点位置的改变而改变．")

    # ---------------- 练习 ----------------
    h2("练习")
    item("1. 利用三角函数定义，求 0，" + _frac(PI, "2") + "，π，" + _frac("3π", "2")
         + " 的三个三角函数值．")
    item("2. 利用三角函数定义，求 " + _frac("7π", "6") + " 的三个三角函数值．")
    item("3. 已知角 " + T + " 的终边过点 " + P + "（−12，5），求角 " + T
         + " 的三角函数值．")
    item("4. 已知点 " + P + " 在半径为 2 的圆上按顺时针方向做匀速圆周运动，角速度为 "
         "1 rad/s．求 2 s 时点 " + P + " 所在的位置．")

    # ---------------- 表 5.2-1 与图 5.2-6 ----------------
    para("学习了三角函数的定义，接下来研究它们的一些性质．")
    box("探究", [
        {"kind": "raw", "html":
         "<p>根据任意角的三角函数定义，先将正弦、余弦、正切函数在弧度制下的定义域"
         "填入表 5.2-1，再将这三种函数的值在各象限的符号填入图 5.2-6 中的括号．</p>"
         '<p class="tabcap">表 5.2-1</p>'
         '<table class="ntab t52"><tr><th>三角函数</th><th>定义域</th></tr>'
         "<tr><td>sin " + A + "</td><td></td></tr>"
         "<tr><td>cos " + A + "</td><td></td></tr>"
         "<tr><td>tan " + A + "</td><td></td></tr></table>"
         '<div class="figcell r" style="width:100%">' + cimg(187, (202, 250, 592, 364),
                                                            "s52-6.png")
         + '<p class="figcap">图 5.2-6</p></div>'},
    ])

    # ---------------- 例 3 ----------------
    ex("例 3", "求证：角 " + T + " 为第三象限角的充要条件是")
    raw('<p class="eq">' + _pw(["sin " + T + "&lt;0，　　①", "tan " + T + "&gt;0．　　②"])
        + "</p>")
    prf("先证充分性，即如果①②式都成立，那么 " + T + " 为第三象限角．")
    para("因为①式 sin " + T + "&lt;0 成立，所以 " + T + " 角的终边可能位于第三或第四"
         "象限，也可能与 " + Y + " 轴的非正半轴重合；")
    para("又因为②式 tan " + T + "&gt;0 成立，所以 " + T + " 角的终边可能位于第一或第三"
         "象限．")
    para("因为①②式都成立，所以 " + T + " 角的终边只能位于第三象限．于是角 " + T
         + " 为第三象限角．")
    para("必要性请同学们自己证明．")

    # ---------------- 公式一 ----------------
    law("由三角函数的定义，可以知道：终边相同的角的同一三角函数的值相等．")
    para("由此得到一组公式：")
    raw('<p class="grp2">公式一</p>')
    lawbox(["sin（" + A + "+" + K + "·2π）=sin " + A + "，",
            "cos（" + A + "+" + K + "·2π）=cos " + A + "，",
            "tan（" + A + "+" + K + "·2π）=tan " + A + "，"],
           "其中 " + K + "∈" + Z + "．")
    note("由公式一可知，三角函数值有“周而复始”的变化规律，即角 " + A
         + " 的终边每绕原点旋转一周，函数值将重复出现．")
    para("利用公式一，可以把求任意角的三角函数值，转化为求 0～2π（或 0°～360°）角"
         "的三角函数值．")

    # ---------------- 例 4 ----------------
    ex("例 4", "确定下列三角函数值的符号，然后用计算工具验证：")
    item("（1）cos 250°；　　（2）sin（−" + _frac(PI, "4") + "）；")
    item("（3）tan（−672°）；　　（4）tan 3π．")
    sol("（1）因为 250° 是第三象限角，所以")
    eq("cos 250°&lt;0；")
    item("（2）因为 −" + _frac(PI, "4") + " 是第四象限角，所以")
    eq("sin（−" + _frac(PI, "4") + "）&lt;0；")
    item("（3）因为 tan（−672°）=tan（48°−2×360°）=tan 48°，而 48° 是第一象限角，"
         "所以")
    eq("tan（−672°）&gt;0；")
    item("（4）因为")
    eq("tan 3π=tan（π+2π）=tan π，")
    para("而 π 的终边在 " + X + " 轴上，所以")
    eq("tan π=0．")
    para("请同学们自己完成用计算工具验证．")

    # ---------------- 例 5 ----------------
    ex("例 5", "求下列三角函数值：")
    item("（1）sin 1&#8201;480°10′（精确到 0.001）；")
    item("（2）cos " + _frac("9π", "4") + "；")
    item("（3）tan（−" + _frac("11π", "6") + "）．")
    sol("（1）sin 1&#8201;480°10′=sin（40°10′+4×360°）")
    eq("=sin 40°10′≈0.645；")
    item("（2）cos " + _frac("9π", "4") + "=cos（" + _frac(PI, "4") + "+2π）=cos "
         + _frac(PI, "4") + "=" + _frac("√2", "2") + "；")
    item("（3）tan（−" + _frac("11π", "6") + "）=tan（" + _frac(PI, "6") + "−2π）=tan "
         + _frac(PI, "6") + "=" + _frac("√3", "3") + "．")
    note("可以直接利用计算工具求三角函数的值．用计算工具求值时要注意设置角的适当的"
         "度量制．")

    # ---------------- 练习（第二组） ----------------
    h2("练习")
    item("1. 填表：")
    raw('<table class="ntab t52">'
        "<tr><th>" + A + "</th><td>2π</td><td>" + _frac("13π", "6") + "</td>"
        "<td>−π</td><td>−" + _frac("4π", "3") + "</td><td>"
        + _frac("15π", "4") + "</td></tr>"
        "<tr><th>sin " + A + "</th><td></td><td></td><td></td><td></td><td></td></tr>"
        "<tr><th>cos " + A + "</th><td></td><td></td><td></td><td></td><td></td></tr>"
        "<tr><th>tan " + A + "</th><td></td><td></td><td></td><td></td><td></td></tr>"
        "</table>")
    item("2.（口答）设 " + A + " 是三角形的一个内角，在 sin " + A + "，cos " + A
         + "，tan " + A + "，tan " + _frac(A, "2") + " 中，哪些有可能取负值？")
    item("3. 确定下列三角函数值的符号：")
    item("（1）sin 156°；　（2）cos " + _frac("16π", "5") + "；　（3）cos（−450°）；")
    item("（4）tan（−" + _frac("17π", "8") + "）；　（5）sin（−" + _frac("4π", "3")
         + "）；　（6）tan 556°．")
    item("4. 对于①sin " + T + "&gt;0，②sin " + T + "&lt;0，③cos " + T + "&gt;0，"
         "④cos " + T + "&lt;0，⑤tan " + T + "&gt;0 与⑥tan " + T + "&lt;0，选择恰当的"
         "关系式序号填空：")
    item("（1）角 " + T + " 为第一象限角的充要条件是" + fill + "；")
    item("（2）角 " + T + " 为第二象限角的充要条件是" + fill + "；")
    item("（3）角 " + T + " 为第三象限角的充要条件是" + fill + "；")
    item("（4）角 " + T + " 为第四象限角的充要条件是" + fill + "．")
    item("5. 求下列三角函数值（可用计算工具，第（1）题精确到 0.000&#8201;1）：")
    item("（1）cos 1&#8201;109°；　（2）tan " + _frac("19π", "3") + "；　（3）sin"
         "（−1&#8201;050°）；　（4）tan（−" + _frac("31π", "4") + "）．")

    # ---------------- 5.2.2 ----------------
    h2("5.2.2　同角三角函数的基本关系")
    box("探究", [
        {"kind": "raw", "html":
         "<p>公式一表明终边相同的角的同一三角函数值相等，那么，终边相同的角的三个"
         "三角函数值之间是否也有某种关系呢？</p>"},
    ])
    para("因为三个三角函数值都是由角的终边与单位圆交点所唯一确定的，所以终边相同的"
         "角的三个三角函数值一定有内在联系．由公式一可知，我们不妨讨论同一个角的三个"
         "三角函数值之间的关系．")
    para("如图 5.2-7，设点 " + P + "（" + X + "，" + Y + "）是角 " + A + " 的终边与"
         "单位圆的交点．过 " + P + " 作 " + X + " 轴的垂线，交 " + X + " 轴于 " + M
         + "，则△<i>OMP</i> 是直角三角形，而且 <i>OP</i>=1．由勾股定理有")
    eq("<i>OM</i><sup>2</sup>+<i>MP</i><sup>2</sup>=1．")
    cfig(190, (390, 100, 528, 212), "s52-7.png", "图 5.2-7", "fig xs")
    para("因此，<i>x</i><sup>2</sup>+<i>y</i><sup>2</sup>=1，即")
    lawbox(["sin<sup>2</sup>" + A + "+cos<sup>2</sup>" + A + "=1．"])
    para("显然，当 " + A + " 的终边与坐标轴重合时，这个公式也成立．")
    para("根据三角函数的定义，当 " + A + "≠" + K + "π+" + _frac(PI, "2")
         + "（" + K + "∈" + Z + "）时，有")
    lawbox([_frac("sin " + A, "cos " + A) + "=tan " + A + "．"])
    law("这就是说，同一个角 " + A + " 的正弦、余弦的平方和等于 1，商等于角 " + A
        + " 的正切．")

    # ---------------- 例 6 ----------------
    ex("例 6", "已知 sin " + A + "=−" + _frac("3", "5") + "，求 cos " + A + "，tan "
       + A + " 的值．")
    sol("因为 sin " + A + "&lt;0，sin " + A + "≠−1，所以 " + A
        + " 是第三或第四象限角．由 sin<sup>2</sup>" + A + "+cos<sup>2</sup>" + A
        + "=1 得")
    eq("cos<sup>2</sup>" + A + "=1−sin<sup>2</sup>" + A + "=1−（−" + _frac("3", "5")
       + "）<sup>2</sup>=" + _frac("16", "25") + "．")
    para("如果 " + A + " 是第三象限角，那么 cos " + A + "&lt;0．于是")
    eq("cos " + A + "=−√" + _frac("16", "25") + "=−" + _frac("4", "5") + "，")
    para("从而")
    eq("tan " + A + "=" + _frac("sin " + A, "cos " + A) + "=（−" + _frac("3", "5")
       + "）×（−" + _frac("5", "4") + "）=" + _frac("3", "4") + "．")
    para("如果 " + A + " 是第四象限角，那么")
    eq("cos " + A + "=" + _frac("4", "5") + "，tan " + A + "=−" + _frac("3", "4")
       + "．")

    # ---------------- 例 7 ----------------
    ex("例 7", "求证：" + _frac("cos " + X, "1−sin " + X) + "="
       + _frac("1+sin " + X, "cos " + X) + "．")
    raw('<p class="sol"><span class="lead">证法 1：</span>由 cos ' + X + "≠0，知 sin " + X
        + "≠−1，所以 1+sin " + X + "≠0，于是</p>")
    eqs(["左边=" + _frac("cos " + X + "（1+sin " + X + "）",
                       "（1−sin " + X + "）（1+sin " + X + "）"),
         "=" + _frac("cos " + X + "（1+sin " + X + "）",
                    "1−sin<sup>2</sup>" + X),
         "=" + _frac("cos " + X + "（1+sin " + X + "）", "cos<sup>2</sup>" + X),
         "=" + _frac("1+sin " + X, "cos " + X) + "=右边．"])
    para("所以，原式成立．")
    raw('<p class="sol"><span class="lead">证法 2：</span>因为</p>')
    eqs(["（1−sin " + X + "）（1+sin " + X + "）",
         "=1−sin<sup>2</sup>" + X + "=cos<sup>2</sup>" + X,
         "=cos " + X + "·cos " + X + "，"])
    para("且 1−sin " + X + "≠0，cos " + X + "≠0，所以")
    eq(_frac("cos " + X, "1−sin " + X) + "=" + _frac("1+sin " + X, "cos " + X) + "．")
    note("今后，除特殊注明外，我们假定三角恒等式是在使两边都有意义的情况下的恒等式．")

    # ---------------- 练习（第三组） ----------------
    h2("练习")
    item("1. 已知 cos " + A + "=−" + _frac("4", "5") + "，且 " + A + " 为第三象限角，"
         "求 sin " + A + "，tan " + A + " 的值．")
    item("2. 已知 tan " + "<i>φ</i>" + "=−√3，求 sin " + "<i>φ</i>" + "，cos "
         + "<i>φ</i>" + " 的值．")
    item("3. 已知 sin " + T + "=0.35，求 cos " + T + "，tan " + T
         + " 的值（精确到 0.01）．")
    item("4. 化简：")
    item("（1）cos " + T + "tan " + T + "；　　（2）"
         + _frac("2cos<sup>2</sup>" + A + "−1", "1−2sin<sup>2</sup>" + A)
         + "；　　（3）（1+tan<sup>2</sup>" + A + "）cos<sup>2</sup>" + A + "．")
    item("5. 求证：sin<sup>4</sup>" + A + "+sin<sup>2</sup>" + A + "cos<sup>2</sup>"
         + A + "+cos<sup>2</sup>" + A + "=1．")

    # ---------------- 习题 5.2 ----------------
    raw('<h1 class="sec mid">习题 5.2</h1>')
    h3("复习巩固")
    item("1. 用定义法、公式一求下列角的三个三角函数值（可用计算工具）：")
    item("（1）−" + _frac("17π", "3") + "；　（2）" + _frac("21π", "4") + "；　（3）−"
         + _frac("23π", "6") + "；　（4）1&#8201;500°．")
    item("2. 已知角 " + A + " 的终边上有一点 " + P + " 的坐标是（3<i>a</i>，4<i>a</i>），"
         "其中 <i>a</i>≠0，求 sin " + A + "，cos " + A + "，tan " + A + " 的值．")
    item("3. 计算：")
    item("（1）6sin（−90°）+3sin 0°−8sin 270°+12cos 180°；")
    item("（2）10cos 270°+4sin 0°+9tan 0°+15cos 360°；")
    item("（3）2cos " + _frac(PI, "2") + "−tan " + _frac(PI, "4") + "+"
         + _frac("3", "4") + "tan<sup>2</sup>" + _frac(PI, "6") + "−sin "
         + _frac(PI, "6") + "+cos<sup>2</sup>" + _frac(PI, "6") + "+sin "
         + _frac("3π", "2") + "；")
    item("（4）sin<sup>2</sup>" + _frac(PI, "3") + "+cos<sup>4</sup>"
         + _frac("3π", "2") + "−tan<sup>2</sup>" + _frac(PI, "3") + "．")
    item("4. 化简：")
    item("（1）<i>a</i> sin 0°+<i>b</i> cos 90°+<i>c</i> tan 180°；")
    item("（2）−<i>p</i><sup>2</sup>cos 180°+<i>q</i><sup>2</sup>sin 90°−2<i>pq</i>"
         "cos 0°；")
    item("（3）<i>a</i><sup>2</sup>cos 2π−<i>b</i><sup>2</sup>sin "
         + _frac("3π", "2") + "+<i>ab</i> cos π−<i>ab</i> sin " + _frac(PI, "2") + "；")
    item("（4）<i>m</i> tan 0+<i>n</i> cos " + _frac("1", "2") + "π−<i>p</i> sin π−"
         "<i>q</i> cos " + _frac("3", "2") + "π−<i>r</i> sin 2π．")
    item("5. 确定下列三角函数值的符号：")
    item("（1）sin 186°；　（2）tan 505°；　（3）sin 7.6π；")
    item("（4）tan（−" + _frac("23π", "4") + "）；　（5）cos 940°；　（6）cos（−"
         + _frac("59π", "17") + "）．")
    item("6.（1）已知 sin " + A + "=−" + _frac("√3", "2") + "，且 " + A
         + " 为第四象限角，求 cos " + A + "，tan " + A + " 的值；")
    item("（2）已知 cos " + A + "=−" + _frac("5", "13") + "，且 " + A
         + " 为第二象限角，求 sin " + A + "，tan " + A + " 的值；")
    item("（3）已知 tan " + A + "=−" + _frac("3", "4") + "，求 sin " + A + "，cos "
         + A + " 的值；")
    item("（4）已知 cos " + A + "=0.68，求 sin " + A + "，tan " + A
         + " 的值（精确到 0.01）．")

    h3("综合运用")
    item("7. 根据下列条件求函数 <i>f</i>（" + X + "）=sin（" + X + "+" + _frac(PI, "4")
         + "）+2sin（" + X + "−" + _frac(PI, "4") + "）−4cos 2" + X + "+3cos（" + X
         + "+" + _frac("3π", "4") + "）的值：")
    item("（1）" + X + "=" + _frac(PI, "4") + "；　　（2）" + X + "=" + _frac("3π", "4")
         + "．")
    item("8. 确定下列式子的符号：")
    item("（1）tan 125°sin 273°；　　（2）" + _frac("tan 108°", "cos 305°") + "；")
    item("（3）sin " + _frac("5π", "4") + "cos " + _frac("4π", "5") + "tan "
         + _frac("11π", "6") + "；　　（4）" + _frac("cos " + _frac("5π", "6") + "tan "
                                                     + _frac("11π", "6"),
                                                     "sin " + _frac("2π", "3")) + "．")
    item("9. 求下列三角函数值（可用计算工具，第（1）（3）（4）题精确到 0.000&#8201;1）：")
    item("（1）sin（−" + _frac("67π", "12") + "）；　（2）tan（−" + _frac("15π", "4")
         + "）；　（3）cos 398°13′；　（4）tan 766°15′．")
    item("10. 求证：")
    item("（1）角 " + T + " 为第二或第三象限角的充要条件是 sin " + T + "tan " + T
         + "&lt;0；")
    item("（2）角 " + T + " 为第三或第四象限角的充要条件是 cos " + T + "tan " + T
         + "&lt;0；")
    item("（3）角 " + T + " 为第一或第四象限角的充要条件是 "
         + _frac("sin " + T, "tan " + T) + "&gt;0；")
    item("（4）角 " + T + " 为第一或第三象限角的充要条件是 sin " + T + "cos " + T
         + "&gt;0．")
    item("11. 已知 sin " + X + "=−" + _frac("1", "3") + "，求 cos " + X + "，tan "
         + X + " 的值．")
    item("12. 已知 tan " + A + "=√3，π&lt;" + A + "&lt;" + _frac("3π", "2") + "，求 cos "
         + A + "−sin " + A + " 的值．")

    h3("拓广探索")
    item("13. 已知角 " + A + " 的终边不在坐标轴上，")
    item("（1）用 cos " + A + " 表示 sin " + A + "，tan " + A + "；　（2）用 sin " + A
         + " 表示 cos " + A + "，tan " + A + "．")
    item("14. 求证：")
    item("（1）" + _frac("1−2sin " + X + "cos " + X,
                        "cos<sup>2</sup>" + X + "−sin<sup>2</sup>" + X) + "="
         + _frac("1−tan " + X, "1+tan " + X) + "；")
    item("（2）tan<sup>2</sup>" + A + "−sin<sup>2</sup>" + A + "=tan<sup>2</sup>" + A
         + "sin<sup>2</sup>" + A + "；")
    item("（3）（cos " + B + "−1）<sup>2</sup>+sin<sup>2</sup>" + B + "=2−2cos " + B
         + "；")
    item("（4）sin<sup>4</sup>" + X + "+cos<sup>4</sup>" + X + "=1−2sin<sup>2</sup>"
         + X + "cos<sup>2</sup>" + X + "．")
    item("15. 已知 tan " + A + "=2，求 " + _frac("sin " + A + "+cos " + A,
                                          "sin " + A + "−cos " + A) + " 的值．")
    item("16. 化简 √" + _frac("1+sin " + A, "1−sin " + A) + "−√"
         + _frac("1−sin " + A, "1+sin " + A) + "，其中 " + A + " 为第二象限角．")
    item("17. 从本节的例 7 可以看出，" + _frac("cos " + X, "1−sin " + X) + "="
         + _frac("1+sin " + X, "cos " + X) + " 就是 sin<sup>2</sup>" + X
         + "+cos<sup>2</sup>" + X + "=1 的一个变形．你能利用同角三角函数的基本关系"
         "推导出更多的关系式吗？")
    item("18.（1）分别计算 sin<sup>4</sup>" + _frac(PI, "3") + "−cos<sup>4</sup>"
         + _frac(PI, "3") + " 和 sin<sup>2</sup>" + _frac(PI, "3") + "−cos<sup>2</sup>"
         + _frac(PI, "3") + " 的值，你有什么发现？")
    item("（2）任取一个 " + A + " 的值，分别计算 sin<sup>4</sup>" + A + "−cos<sup>4</sup>"
         + A + "，sin<sup>2</sup>" + A + "−cos<sup>2</sup>" + A
         + "，你又有什么发现？")
    item("（3）证明：∀" + X + "∈" + Rz + "，sin<sup>2</sup>" + X + "−cos<sup>2</sup>"
         + X + "=sin<sup>4</sup>" + X + "−cos<sup>4</sup>" + X + "．")

    return out


def _reshape_45(blocks):
    """4.5 函数的应用（二）（书内页 142–156，1-based 149–163；154 是阅读页跳过）。

    三小节：4.5.1 函数的零点与方程的解、4.5.2 用二分法求方程的近似解、
    4.5.3 函数模型的应用。整节 9 幅图、6 张表，是本册图表最多的一节。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw(f"<p>{h}</p>")

    def item(h):
        raw(f'<p class="sub">{h}</p>')

    def two(a, b):
        raw(f'<p class="sub q12"><span class="qcol">{a}</span><span class="qcol">{b}</span></p>')

    def three(a, b, c2):
        raw(f'<p class="sub qn3"><span class="qcol">{a}</span><span class="qcol">{b}</span>'
            f'<span class="qcol">{c2}</span></p>')

    def four(a, b, c2, d):
        raw(f'<p class="sub qn4"><span class="qcol">{a}</span><span class="qcol">{b}</span>'
            f'<span class="qcol">{c2}</span><span class="qcol">{d}</span></p>')

    def eq(h):
        raw(f'<p class="eq">{h}</p>')

    def eqs(h):
        raw(f'<p class="eqstack">{h}</p>')

    def box(kind, label, h):
        raw(f'<div class="box {kind}"><div class="tag">{label}</div><p>{h}</p></div>')

    def box2(kind, label, h1, h2):
        raw(f'<div class="box {kind}"><div class="tag">{label}</div><p>{h1}</p><p>{h2}</p></div>')

    def note(h):
        raw(f'<aside class="note">{h}</aside>')

    def ex(no, stem):
        raw(f'<div class="example"><p><span class="no">例 {no}</span><span class="stem">{stem}</span></p></div>')

    def ana(h):
        raw(f'<p class="sol"><span class="lead">分析：</span>{h}</p>')

    def sol(h):
        raw(f'<p class="sol"><span class="lead">解：</span>{h}</p>')

    def solx(h):
        raw(f'<p class="sol">{h}</p>')

    def drill(name):
        raw(f'<div class="drill"><h2>{name}</h2></div>')

    def grp(name):
        raw(f'<p class="grp">{name}</p>')

    def lawbox(rows):
        raw('<div class="lawbox">%s</div>' % "".join("<p>%s</p>" % r for r in rows))

    def figin(name, alt):
        return f'<img src="img/{name}" alt="{alt}">'

    def figside(name, cap, alt):
        raw(f'<aside class="figside"><figure class="fig">{figin(name, alt)}</figure>'
            f'<p class="figcap">{cap}</p></aside>')

    def figdown(name, cap, alt, cls=""):
        c = " " + cls if cls else ""
        caph = f'<p class="figcap">{cap}</p>' if cap else ""
        raw(f'<figure class="fig{c}">{figin(name, alt)}{caph}</figure>')

    def figcell(inner):
        return f'<div class="figcell">{inner}</div>'

    def fig_in(name, alt, cap=""):
        inner = figin(name, alt)
        if cap:
            inner += f'<p class="figcap">{cap}</p>'
        return inner

    def figrow(a, b):
        raw(f'<div class="fig2">{a}{b}</div>')

    def tabcap(h):
        raw(f'<p class="tabcap">{h}</p>')

    def ntab(rows, cls="", head=True):
        body = []
        for i, rw in enumerate(rows):
            tag = "th" if (head and i == 0) else "td"
            body.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, c2, tag) for c2 in rw))
        raw('<table class="ntab %s">%s</table>' % (cls, "".join(body)))

    x = '<i>x</i>'
    y = '<i>y</i>'
    a = '<i>a</i>'
    b = '<i>b</i>'
    c = '<i>c</i>'
    t = '<i>t</i>'
    v = '<i>v</i>'
    r = '<i>r</i>'
    p = '<i>p</i>'
    e = '<i>e</i>'
    Q = '<i>Q</i>'
    eps = '<i>ε</i>'
    f_ = '<i>f</i>'
    q_ = '<i>q</i>'
    fx = f_ + '(' + x + ')'
    g_ = '<i>g</i>'
    gx = g_ + '(' + x + ')'
    k_ = '<i>k</i>'
    x0 = x + "<sub>0</sub>"
    y0 = y + "<sub>0</sub>"
    nbsp = "&#8201;"

    def PW(base, ex_):
        return f"{base}<sup>{ex_}</sup>"

    def SB(base, ex_):
        return f"{base}<sub>{ex_}</sub>"

    def LOG(base, arg):
        return f'<span class="nw">log<sub>{base}</sub>&#8201;{arg}</span>'

    def LG(arg):
        return f'<span class="nw">lg&#8201;{arg}</span>'

    def LN(arg):
        return f'<span class="nw">ln&#8201;{arg}</span>'

    # ================================================ 书内页 142（1-based 149）
    para("在“函数的应用（一）”中，通过一些实例，我们初步了解了建立函数模型解决实际问题的过程，"
         "学习了用函数描述客观事物变化规律的方法．本节将先学习运用函数性质求方程近似解的基本方法"
         "（二分法），再结合实例，更深入地理解用函数构建数学模型的基本过程，学习运用模型思想发现和"
         "提出问题、分析和解决问题的方法．")

    raw(_h2crop(149, (52, 295, 250, 333), "h2-p149-4_5_1.png"))

    box("think", "思考",
        f"我们已经学习了用二次函数的观点认识一元二次方程，知道一元二次方程的实数根就是相应二次"
        f"函数的零点．像 {LN(x + '+2' + x + '&minus;6')}=0 这样不能用公式求解的方程，是否也能"
        f"采用类似的方法，用相应的函数研究它的解的情况呢？")

    para(f"与二次函数的零点一样，对于一般函数 {y}={fx}，我们把使 {fx}=0 的实数 {x} "
         f"叫做函数 {y}={fx} 的<b>零点</b>（zero）．")

    para(f"这样，函数 {y}={fx} 的零点就是方程 {fx}=0 的实数解，也就是函数 {y}={fx} 的图象与 "
         f"{x} 轴的公共点的横坐标．所以")

    lawbox([f"方程 {fx}=0 有实数解",
            f"&#8660;&#160;函数 {y}={fx} 有零点",
            f"&#8660;&#160;函数 {y}={fx} 的图象与 {x} 轴有公共点"])

    para(f"由此可知，求方程 {fx}=0 的实数解，就是确定函数 {y}={fx} 的零点．一般地，对于不能用"
         f"公式求解的方程 {fx}=0，我们可以把它与相应的函数 {y}={fx} 联系起来，利用函数的图象"
         f"和性质找出零点，从而得到方程的解．")

    para("下面从考察二次函数存在零点时函数图象的特征，以及零点附近函数值的变化规律入手．")

    # ================================================ 书内页 143（1-based 150）
    box2("explore", "探究",
         f"对于二次函数 {fx}={PW(x, '2')}&minus;2{x}&minus;3，观察它的图象（图 4.5-1），发现它在"
         f"区间［2，4］上有零点．这时，函数图象与 {x} 轴有什么关系？在区间［&minus;2，0］上是否"
         f"也有这种关系？你认为应如何利用函数 {fx} 的取值规律来刻画这种关系？",
         f"再任意画几个函数的图象，观察函数零点所在区间，以及这一区间内函数图象与 {x} 轴的关系，"
         f"并探究用 {fx} 的取值刻画这种关系的方法．")

    figside("fig-4-5-1.png", "图 4.5-1", "二次函数 f(x)=x²-2x-3 的图象")

    para(f"可以发现，在零点附近，函数图象是连续不断的，并且“穿过”{x} 轴．函数在端点 {x}=2 和 "
         f"{x}=4 的取值异号，即 {f_}(2){f_}(4)&lt;0，函数 {fx}={PW(x, '2')}&minus;2{x}&minus;3 "
         f"在区间（2，4）内有零点 {x}=3，它是方程 {PW(x, '2')}&minus;2{x}&minus;3=0 的一个根．"
         f"同样地，{f_}(&minus;2){f_}(0)&lt;0，函数 {fx}={PW(x, '2')}&minus;2{x}&minus;3 在"
         f"（&minus;2，0）内有零点 {x}=&minus;1，它是方程 {PW(x, '2')}&minus;2{x}&minus;3=0 "
         f"的另一个根．")

    para("一般地，我们有：")

    raw(f'<p class="thm"><b class="kw">函数零点存在定理</b>&#160;&#160;如果函数 {y}={fx} 在区间'
        f'［{a}，{b}］上的图象是一条连续不断的曲线，且有 {f_}({a}){f_}({b})&lt;0，那么，函数 '
        f'{y}={fx} 在区间<span class="nw">（{a}，{b}）</span>内至少有一个零点，即存在 <span class="nw">{c}&isin;（{a}，{b}）</span>，使得 '
        f'{f_}({c})=0，这个 {c} 也就是方程 {fx}=0 的解．</p>')

    ex("1", f"求方程 {LN(x + '+2' + x + '&minus;6')}=0 的实数解的个数．")
    ana(f"可以先借助计算工具画出函数 {y}={LN(x + '+2' + x + '&minus;6')} 的图象或列出 {x}，{y} "
        f"的对应值表，为观察、判断零点所在区间提供帮助．")
    sol(f"设函数 {fx}={LN(x + '+2' + x + '&minus;6')}，利用计算工具，列出函数 {y}={fx} 的对应值表"
        f"（表 4.5-1），并画出图象（图 4.5-2）．")

    tabcap("表 4.5-1")
    t451 = [["<i>x</i>", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
            ["<i>y</i>", "&minus;4", "&minus;1.306&#8201;9", "1.098&#8201;6",
             "3.386&#8201;3", "5.609&#8201;4", "7.791&#8201;8", "9.945&#8201;9",
             "12.079&#8201;4", "14.197&#8201;2"]]
    h451 = '<table class="ntab t45a"><tr>%s</tr><tr>%s</tr></table>' % (
        "".join("<th>%s</th>" % c2 for c2 in t451[0]),
        "".join("<td>%s</td>" % c2 for c2 in t451[1]))
    raw(h451)
    figdown("fig-4-5-2.png", "图 4.5-2", "函数与 x 轴的公共点", "sm")

    # ================================================ 书内页 144（1-based 151）
    para(f"由表 4.5-1 和图 4.5-2 可知，{f_}(2)&lt;0，{f_}(3)&gt;0，则 {f_}(2){f_}(3)&lt;0．"
         f"由函数零点存在定理可知，函数 {fx}={LN(x + '+2' + x + '&minus;6')} 在区间（2，3）内"
         f"至少有一个零点．")
    para(f"容易证明，函数 {fx}={LN(x + '+2' + x + '&minus;6')}，{x}&isin;（0，+&infin;）是增函数，"
         f"所以它只有一个零点，即相应方程 {LN(x + '+2' + x + '&minus;6')}=0 只有一个实数解．")

    note(f"为什么由图 4.5-2 和 {f_}(2){f_}(3)&lt;0 还不能说明函数 {fx} 只有一个零点？你能证明函数 "
         f"{y}={fx} 是增函数吗？")

    drill("练习")
    item(f"1．图（1）（2）（3）分别为函数 {y}={fx} 在三个不同范围的图象．能否仅根据其中一个图象，"
         f"得出函数 {y}={fx} 在某个区间只有一个零点的判断？为什么？")
    figdown("p151-q1figs.png", "", "函数 y=f(x) 在三个不同范围的图象")
    item(f"2．利用计算工具画出函数的图象，并指出下列函数零点所在的大致区间：")
    two(f"（1）{fx}=&minus;{PW(x, '3')}&minus;3{x}+5；",
        f"（2）{fx}=2{x}{LN('(' + x + '&minus;2)')}&minus;3；")
    two(f"（3）{fx}={PW(e, x + '&minus;1')}+4{x}&minus;4；",
        f"（4）{fx}=3({x}+2)({x}&minus;3)({x}+4)+{x}．")

    raw(_h2crop(151, (52, 525, 266, 563), "h2-p151-4_5_2.png"))

    para(f"我们已经知道，函数 {fx}={LN(x + '+2' + x + '&minus;6')} 在区间（2，3）内存在一个零点．"
         f"进一步的问题是，如何求出这个零点呢？")
    note("大多数方程都不能像一元二次方程那样用公式求出精确解．在实际问题中，往往只需求出满足"
         "一定精确度的近似解．")
    para("一个直观的想法是：如果能将零点所在的范围尽量缩小，那么在一定精确度的要求下，就可以得到"
         "符合要求的零点的近似值．为了方便，可以通过取区间中点的方法，逐步缩小零点所在的范围．")
    para(f"取区间（2，3）的中点 2.5，用计算工具算得 {f_}(2.5)&asymp;&minus;0.084．因为 "
         f"{f_}(2.5){f_}(3)&lt;0，所以零点在区间（2.5，3）内．")
    note(f"一般地，称 {x}={_frac(a + '+' + b, '2')} 为区间（{a}，{b}）的中点．")

    # ================================================ 书内页 145（1-based 152）
    para(f"再取区间（2.5，3）的中点 2.75，用计算工具算得 {f_}(2.75)&asymp;0.512．因为 "
         f"{f_}(2.5){f_}(2.75)&lt;0，所以零点在区间（2.5，2.75）内．")
    para(f"由于（2，3）&#8839;（2.5，3）&#8839;（2.5，2.75），所以零点所在的范围变小了．如果"
         f"重复上述步骤，那么零点所在的范围会越来越小（如表 4.5-2 和图 4.5-3）．这样，我们就可以"
         f"通过有限次重复相同的步骤，将零点所在范围缩小到满足一定精确度的区间，区间内的任意一点"
         f"都可以作为函数零点的近似值．为了方便，我们把区间的一个端点作为零点的近似值．")

    figrow(figcell(fig_in("tab-4-5-2.png", "表 4.5-2")),
           figcell(fig_in("fig-4-5-3.png", "图 4.5-3", "图 4.5-3")))

    para(f"例如，当精确度为 0.01 时，因为 |2.539&#8201;062&#8201;5&minus;2.531&#8201;25|="
         f"0.007&#8201;812&#8201;5&lt;0.01，所以区间（<span class='nw'>2.531&#8201;25</span>，<span class='nw'>2.539&#8201;062&#8201;5</span>）"
         f"内任意一点都可以作为零点的近似值，也可以将 {x}=2.531&#8201;25 作为函数 "
         f"{fx}={LN(x + '+2' + x + '&minus;6')} 零点的近似值，也即方程 "
         f"{LN(x + '+2' + x + '&minus;6')}=0 的近似解．")
    para(f"对于在区间［{a}，{b}］上图象连续不断且 {f_}({a}){f_}({b})&lt;0 的函数 {y}={fx}，"
         f"通过不断地把它的零点所在区间一分为二，使所得区间的两个端点逐步逼近零点，进而得到零点"
         f"近似值的方法叫做<b class=\"kw\">二分法</b>（bisection method）．")
    para(f"给定精确度 {eps}，用二分法求函数 {y}={fx} 零点 {x0} 的近似值的一般步骤如下：")
    item(f"1．确定零点 {x0} 的初始区间［{a}，{b}］，验证 {f_}({a}){f_}({b})&lt;0．")
    item(f"2．求区间（{a}，{b}）的中点 {c}．")
    item(f"3．计算 {f_}({c})，并进一步确定零点所在的区间：")
    item(f"（1）若 {f_}({c})=0（此时 {x0}={c}），则 {c} 就是函数的零点；")
    item(f"（2）若 {f_}({a}){f_}({c})&lt;0（此时 {x0}&isin;（{a}，{c}）），则令 {b}={c}；")
    item(f"（3）若 {f_}({c}){f_}({b})&lt;0（此时 {x0}&isin;（{c}，{b}）），则令 {a}={c}．")
    item(f"4．判断是否达到精确度 {eps}：若 |{a}&minus;{b}|&lt;{eps}，则得到零点近似值 {a}"
         f"（或 {b}）；否则重复步骤 2～4．")
    para("由函数零点与相应方程解的关系，我们可用二分法来求方程的近似解．")
    note(f"为了刻画与准确值的接近程度，这里给出了精确度 {eps}，由 |{a}&minus;{b}|&lt;{eps} 可知，"
         f"区间［{a}，{b}］中任意一个值都是零点 {x0} 满足精确度 {eps} 的近似值（想一想，为什么）．")

    # ================================================ 书内页 146（1-based 153）
    ex("2", f"借助信息技术，用二分法求方程 {PW('2', x)}+3{x}=7 的近似解（精确度为 0.1）．")
    sol(f"原方程即 {PW('2', x)}+3{x}&minus;7=0，令 {fx}={PW('2', x)}+3{x}&minus;7，用信息技术"
        f"画出函数 {y}={fx} 的图象（图 4.5-4），并列出它的对应值表（表 4.5-3）．")

    tabcap("表 4.5-3")
    t453 = [["<i>x</i>", "0", "1", "2", "3", "4", "5", "6", "7", "8"],
            ["<i>y</i>", "&minus;6", "&minus;2", "3", "10", "21", "40", "75", "142", "273"]]
    h453 = '<table class="ntab t45a"><tr>%s</tr><tr>%s</tr></table>' % (
        "".join("<th>%s</th>" % c2 for c2 in t453[0]),
        "".join("<td>%s</td>" % c2 for c2 in t453[1]))
    raw(h453)
    figdown("fig-4-5-4.png", "图 4.5-4", "函数与 x 轴的公共点", "sm")

    para(f"观察图 4.5-4 或表 4.5-3，可知 {f_}(1){f_}(2)&lt;0，说明该函数在区间（1，2）内存在"
         f"零点 {x0}．")
    para(f"取区间（1，2）的中点 {SB(x, '1')}=1.5，用信息技术算得 {f_}(1.5)&asymp;0.33．因为 "
         f"{f_}(1){f_}(1.5)&lt;0，所以 {x0}&isin;（1，1.5）．")
    para(f"再取区间（1，1.5）的中点 {SB(x, '2')}=1.25，用信息技术算得 {f_}(1.25)&asymp;&minus;0.87．"
         f"因为 {f_}(1.25){f_}(1.5)&lt;0，所以 {x0}&isin;（1.25，1.5）．")
    para(f"同理可得，{x0}&isin;（1.375，1.5），{x0}&isin;（1.375，1.437&#8201;5）．")
    solx("由于")
    eq("|1.375&minus;<span class='nw'>1.437&#8201;5</span>|="
       "<span class='nw'>0.062&#8201;5</span>&lt;0.1，")
    para("所以，原方程的近似解可取为 1.375．")
    para("由例 2 可见，用二分法求方程的近似解，计算量较大，而且是重复相同的步骤．因此，可以通过"
         "设计一定的计算程序，借助信息技术完成计算．图 4.5-5 就是表示二分法求方程近似解过程的"
         "程序框图．有兴趣的同学，可以在此基础上用有关算法语言编写程序，利用信息技术求方程的"
         "近似解．")
    figdown("fig-4-5-5.png", "图 4.5-5", "二分法求方程近似解过程的程序框图", "md")

    drill("练习")
    item(f"1．借助信息技术，用二分法求函数 {fx}={PW(x, '3')}+1.1{PW(x, '2')}+0.9{x}&minus;1.4 "
         f"在区间（0，1）内零点的近似值（精确度为 0.1）．")
    item(f"2．借助信息技术，用二分法求方程 {x}=3&minus;{LG(x)} 在区间（2，3）内的近似解"
         f"（精确度为 0.1）．")

    # ================================================ 书内页 148（1-based 155）
    raw(_h2crop(155, (52, 56, 254, 93), "h2-p155-4_5_3.png"))

    para("我们知道，函数是描述客观世界变化规律的数学模型，不同的变化规律需要用不同的函数模型来"
         "刻画．面临一个实际问题，该如何选择恰当的函数模型来刻画它呢？")

    ex("3", "人口问题是当今世界各国普遍关注的问题．认识人口数量的变化规律，可以为制定一系列相关"
            "政策提供依据．早在 1798 年，英国经济学家马尔萨斯（T. R. Malthus，1766—1834）就提出了"
            "自然状态下的人口增长模型")
    eq(f"{y}={y0}{PW('e', 'rt')}，")
    para(f"其中 {t} 表示经过的时间，{y0} 表示 {t}=0 时的人口数，{r} 表示人口的增长率，{r} 是常数．")
    item("（1）根据国家统计局网站公布的数据，我国 1950 年末、1959 年末的人口总数分别为 "
         "55&#8201;196 万和 67&#8201;207 万．根据这些数据，用马尔萨斯人口增长模型建立我国在 "
         "1950～1959 年期间的具体人口增长模型．")
    item("（2）利用（1）中的模型计算 1951～1958 年各年末的人口总数．查阅国家统计局网站公布的我国"
         "在 1951～1958 年间各年末的实际人口总数，检验所得模型与实际人口数据是否相符．")
    item("（3）以（1）中的模型作预测，大约在什么时候我国人口总数达到 13 亿？")
    ana(f"用马尔萨斯人口增长模型建立具体人口增长模型，就是要确定其中的初始量 {y0} 和增长率 {r}．")
    sol(f"（1）由题意可设 1950 年为 {t}=0，则 {y0}=55&#8201;196．根据马尔萨斯人口增长模型，有")
    eqs(f"67&#8201;207=55&#8201;196{PW('e', '9' + r)}，")
    solx("由计算工具得")
    eqs(f"{r}&asymp;0.021&#8201;876．")
    solx("因此，用马尔萨斯人口增长模型建立的我国在 1950～1959 年期间的人口增长模型为")
    eqs(f"{y}=55&#8201;196{PW('e', '0.021' + nbsp + '876' + t)}，{t}&isin;［0，9］．")
    solx(f"（2）分别取 {t}=1，2，&hellip;，8，由 {y}=55&#8201;196{PW('e', '0.021' + nbsp + '876' + t)} "
         f"可得我国在 1951～1958 年间的各年末人口总数；查阅国家统计局网站，得到我国 1951～1958 年"
         f"各年末的实际人口总数，如表 4.5-4 所示．")

    figdown("tab-4-5-4.png", "", "我国 1951—1958 年各年末人口总数与实际人口总数")

    note("尽管对马尔萨斯人口理论存在一些争议，但它对人口学和经济学的发展都产生了一定的影响．"
         "上网了解，还有哪些人口模型，它们与我们所学的函数有怎样的关系？")

    # ================================================ 书内页 149（1-based 156）
    para(f"根据 1950～1959 年我国人口总数的实际数据画出散点图，并画出函数 "
         f"{y}=55&#8201;196{PW('e', '0.021' + nbsp + '876' + t)}（{t}&isin;［0，9］）的图象"
         f"（图 4.5-6）．")
    figdown("fig-4-5-6.png", "图 4.5-6", "人口散点图与指数增长模型图象")
    para("由表 4.5-4 和图 4.5-6 可以看出，所得模型与 1950～1959 年的实际人口数据基本吻合．")
    solx(f"（3）将 {y}=130&#8201;000 代入")
    eqs(f"{y}=55&#8201;196{PW('e', '0.021' + nbsp + '876' + t)}，")
    solx("由计算工具得")
    eqs(f"{t}&asymp;39.16．")
    para("所以，如果人口按照（1）中的模型增长，那么大约在 1950 年后的第 40 年（即 1990 年），"
         "我国的人口就已达到 13 亿．")

    box("think", "思考",
        "事实上，我国 1990 年的人口数为 11.43 亿，直到 2005 年才突破 13 亿．对由函数模型所得的"
        "结果与实际情况不符，你有何看法？")

    para("因为人口基数较大，人口增长过快，与我国经济发展水平产生了较大矛盾，所以我国从 20 世纪 "
         "70 年代逐步实施了计划生育政策．因此这一阶段的人口增长条件并不符合马尔萨斯人口增长模型"
         "的条件，自然就出现了依模型得到的结果与实际不符的情况．")
    note("在已知的函数模型刻画实际问题时，应注意模型的适用条件．")
    para("下面来解决章引言中的问题．")

    ex("4", "2010 年，考古学家对良渚古城水利系统中一条水坝的建筑材料（草裹泥）上提取的草茎遗存"
            "进行碳 14 年代学检测，检测出碳 14 的残留量约为初始量的 55.2%，能否以此推断此水坝大概"
            "是什么年代建成的？")
    ana(f"因为死亡生物机体内碳 14 的初始量按确定的衰减率衰减，属于指数衰减，所以应选择函数 "
        f"{y}={k_}{PW(a, x)}（{k_}&isin;<b>R</b>，且 {k_}&ne;0；{a}&gt;0，且 {a}&ne;1）建立"
        f"数学模型．")
    sol(f"设样本中碳 14 的初始量为 {k_}，衰减率为 {p}（0&lt;{p}&lt;1），经过 {x} 年后，残余量"
        f"为 {y}．根据问题的实际意义，可选择如下模型：")

    # ================================================ 书内页 150（1-based 157）
    eq(f"{y}={k_}{PW('(1&minus;' + p + ')', x)}（{k_}&isin;<b>R</b>，且 {k_}&ne;0；"
       f"0&lt;{p}&lt;1；{x}&ge;0）．")
    solx("由碳 14 的半衰期为 5&#8201;730 年，得")
    eqs(f"{k_}{PW('(1&minus;' + p + ')', '5' + nbsp + '730')}={_frac('1', '2')}{k_}．")
    solx("于是")
    eqs(f"1&minus;{p}={_rt('5' + nbsp + '730', '(1/2)')}，")
    solx("所以")
    eqs(f"{y}={k_}{PW('(' + _rt('5' + nbsp + '730', '(1/2)') + ')', x)}．")
    solx("由样本中碳 14 的残余量约为初始量的 55.2%可知，")
    eqs(f"{k_}{PW('(' + _rt('5' + nbsp + '730', '(1/2)') + ')', x)}="
        f"55.2%{nbsp}{k_}，")
    solx("即")
    eqs(f"{PW('(' + _rt('5' + nbsp + '730', '(1/2)') + ')', x)}=0.552．")
    solx("解得")
    eqs(f"{x}=<span class='nw'>log<sub class='lgf'>5&#8201;730&#8730;(1/2)</sub>"
        "&#8201;</span>0.552．")
    solx("由计算工具得")
    eqs(f"{x}&asymp;4&#8201;912．")
    solx("因为 2010 年之前的 4&#8201;912 年是公元前 2903 年，所以推断此水坝大概是公元前 2903 年"
         "建成的．")

    drill("练习")
    item("1．已知 1650 年世界人口为 5 亿，当时人口的年增长率为 0.3%；1970 年世界人口为 36 亿，"
         "当时人口的年增长率为 2.1%．")
    item("（1）用马尔萨斯人口模型计算，什么时候世界人口是 1650 年的 2 倍？什么时候世界人口是 "
         "1970 年的 2 倍？")
    item("（2）实际上，1850 年以前世界人口就超过了 10 亿；而 2004 年世界人口还没有达到 72 亿．"
         "你对同样的模型得出的两个结果有何看法？")
    item("2．在一段时间内，某地的野兔快速繁殖，野兔总只数的倍增期为 21 个月，那么 1 万只野兔"
         "增长到 1 亿只野兔大约需要多少年？")
    item("3．1959 年，考古学家在河南洛阳偃师二里头村发掘出了一批古建筑群，从其中的某样本中检测"
         "出碳 14 的残余量约为初始量的 62.76%．能否以此推断二里头遗址大概是什么年代的？")

    para("在实际问题中，有的能应用已知的函数模型解决，有的需要根据问题的条件建立函数模型加以"
         "解决．")

    ex("5", "假设你有一笔资金用于投资，现有三种投资方案供你选择，这三种方案的回报如下：")

    # ================================================ 书内页 151（1-based 158）
    item("方案一：每天回报 40 元；")
    item("方案二：第一天回报 10 元，以后每天比前一天多回报 10 元；")
    item("方案三：第一天回报 0.4 元，以后每天的回报比前一天翻一番．")
    para("请问，你会选择哪种投资方案？")
    ana("我们可以先建立三种投资方案所对应的函数模型，再通过比较它们的增长情况，为选择投资方案"
        "提供依据．")
    sol(f"设第 {x} 天所得回报是 {y} 元，则方案一可以用函数 {y}=40（{x}&isin;<b>N</b><sup>*</sup>）进行描述；"
        f"方案二可以用函数 {y}=10{x}（{x}&isin;<b>N</b><sup>*</sup>）进行描述；方案三可以用函数 "
        f"{y}=0.4&times;{PW('2', x + '&minus;1')}（{x}&isin;<b>N</b><sup>*</sup>）进行描述．三个模型中，"
        f"第一个是常数函数，后两个都是增函数．要对三个方案作出选择，就要对它们的增长情况进行"
        f"分析．")
    para("我们先用信息技术计算一下三种方案所得回报的增长情况（表 4.5-5）．")
    figdown("tab-4-5-5.png", "", "三种方案所得回报的增长情况")
    para("再画出三个函数的图象（图 4.5-7）．")
    figdown("fig-4-5-7.png", "图 4.5-7", "三种投资方案回报的函数图象")
    note("函数图象是分析问题的好帮手．为了便于观察，用虚线连接离散的点．")

    # ================================================ 书内页 152（1-based 159）
    para("由表 4.5-5 和图 4.5-7 可知，方案一的函数是常数函数，方案二、方案三的函数都是增函数，"
         "但方案三的函数与方案二的函数的增长情况很不相同．可以看到，尽管方案一、方案二在第 1 天"
         "所得回报分别是方案三的 100 倍和 25 倍，但它们的增长量固定不变，而方案三是“指数增长”，"
         "其“增长量”是成倍增加的，从第 7 天开始，方案三比其他两个方案增长得快得多，这种增长速度"
         "是方案一、方案二所无法企及的．从每天所得回报看，在第 1～3 天，方案一最多；在第 4 天，"
         "方案一和方案二一样多，方案三最少；在第 5～8 天，方案二最多；第 9 天开始，方案三比其他"
         "两个方案所得回报多得多，到第 30 天，所得回报已超过 2 亿元．")
    note("根据这里的分析，是否应作这样的选择：投资 5 天以下选方案一，投资 5～8 天选方案二，投资 "
         "8 天以上选方案三？")
    para("下面再看累计的回报数．通过信息技术列表如下（表 4.5-6）．")
    figdown("tab-4-5-6.png", "", "三种方案的累计回报数")
    para("因此，投资 1～6 天，应选择方案一；投资 7 天，应选择方案一或方案二；投资 8～10 天，"
         "应选择方案二；投资 11 天（含 11 天）以上，则应选择方案三．")
    para("上述例子只是一种假想情况，但从中可以看到，不同的函数增长模型，增长变化存在很大差异．")

    ex("6", "某公司为了实现 1&#8201;000 万元利润的目标，准备制定一个激励销售人员的奖励方案："
            "在销售利润达到 10 万元时，按销售利润进行奖励，且奖金 y（单位：万元）随销售利润 "
            "x（单位：万元）的增加而增加，但奖金总数不超过 5 万元，同时奖金不超过利润的 25%．"
            f"现有三个奖励模型：{y}=0.25{x}，{y}={LOG('2', x)}+1，{y}={PW('1.002', x)}，"
            "其中哪个模型能符合公司的要求？")
    ana("本例提供了三个不同增长方式的奖励模型，要求选择其中一个函数刻画奖金总数与销售利润的"
        "关系．由于公司总的利润目标为 1&#8201;000 万元，所以销售人员的销售利润一般不会超过公司"
        "总的利润．于是，只需在区间［10，1000］上，寻找并验证所选函数是否满足两条要求：第一，"
        "奖金总数不超过 5 万元，即最大值不大于 5；第二，奖金不超过利润的 25%，即 "
        f"{y}&le;0.25{x}．")
    para("不妨先画出函数图象，通过观察函数图象，得到初步的结论，再通过具体计算，确认结果．")

    # ================================================ 书内页 153（1-based 160）
    sol(f"借助信息技术画出函数 {y}=5，{y}=0.25{x}，{y}={LOG('2', x)}+1，{y}={PW('1.002', x)} "
        f"的图象（图 4.5-8）．观察图象发现，在区间［10，1000］上，模型 {y}=0.25{x}，"
        f"{y}={PW('1.002', x)} 的图象都有一部分在直线 {y}=5 的上方，只有模型 {y}={LOG('2', x)}+1 "
        f"的图象始终在 {y}=5 的下方，这说明只有按模型 {y}={LOG('2', x)}+1 进行奖励时才符合"
        f"公司的要求．")
    figdown("fig-4-5-8.png", "图 4.5-8", "三个奖励模型与直线 y=5 的图象")
    para("下面通过计算确认上述判断．")
    para("先计算哪个模型的奖金总数不超过 5 万元．")
    para(f"对于模型 {y}=0.25{x}，它在区间［10，1000］上单调递增，而且当 {x}=20 时，{y}=5，"
         f"因此，当 {x}&gt;20 时，{y}&gt;5，所以该模型不符合要求；")
    para(f"对于模型 {y}={PW('1.002', x)}，由函数图象，并利用信息技术，可知在区间（805，806）内"
         f"有一个点 {x0} 满足 {PW('1.002', x0)}=5，由于它在区间［10，1000］上单调递增，因此当 "
         f"{x}&gt;{x0} 时，{y}&gt;5，所以该模型也不符合要求；")
    para(f"对于模型 {y}={LOG('2', x)}+1，它在区间［10，1000］上单调递增，而且当 {x}=1000 时，"
         f"{y}={LOG('2', "<span class='nw'>1" + nbsp + "000</span>")}+1&asymp;4.55&lt;5，所以它符合奖金总数不超过 5 万元"
         f"的要求．")
    para(f"再计算按模型 {y}={LOG('2', x)}+1 奖励时，奖金是否不超过利润的 25%，即当 "
         f"{x}&isin;［10，1000］时，是否有 {y}&le;0.25{x}，即 {LOG('2', x)}+1&le;0.25{x} 成立．")
    para(f"令 {fx}={LOG('2', x)}+1&minus;0.25{x}，{x}&isin;［10，1000］．利用信息技术画出它的图象"
         f"（图 4.5-9）．")
    figdown("fig-4-5-9.png", "图 4.5-9", "函数 f(x)=log₂x+1-0.25x 的图象")
    para(f"由图象可知函数 {fx} 在区间［10，1000］上单调递减，因此")
    eq(f"{fx}&le;{f_}(10)&asymp;&minus;0.316&#8201;7&lt;0．")

    # ================================================ 书内页 154（1-based 161）
    para("即")
    eq(f"{LOG('2', x)}+1&lt;0.25{x}．")
    para(f"所以，当 {x}&isin;［10，1000］时，{y}&le;0.25{x}，说明按模型 {y}={LOG('2', x)}+1 奖励，"
         f"奖金不会超过利润的 25%．")
    para(f"综上所述，模型 {y}={LOG('2', x)}+1 确实能符合公司要求．")

    figdown("fig-4-5-gn.png", "", "用函数建立数学模型解决实际问题的基本过程")

    drill("练习")
    item(f"1．某地今年 1 月，2 月，3 月患某种传染病的人数分别为 52，61，68．为了预测以后各月的"
         f"患病人数，甲选择了模型 {y}={a}{PW(x, '2')}+{b}{x}+{c}，乙选择了模型 "
         f"{y}={p}{PW('q', x)}+{r}，其中 {y} 为患病人数，{x} 为月份数，{a}，{b}，{c}，{p}，{q_}，"
         f"{r} 都是常数．结果 4 月，5 月，6 月份的患病人数分别为 74，78，83，你认为谁选择的模型"
         f"更符合实际？")
    item("2．由于提高了养殖技术并扩大了养殖规模，某地的肉鸡产量在不断增加．2008～2018 年的 "
         "11 年，上市的肉鸡产量如下：")
    figdown("p161-q2tab1.png", "", "2008—2018 年某地上市的肉鸡产量")
    item("同期该地的人口数如下：")
    figdown("p161-q2tab2.png", "", "2008—2018 年同期该地的人口数")
    item("（1）分别求出能近似地反映上述两组数据变化规律的函数；")
    item("（2）如果 2017 年该地上市的肉鸡基本能满足本地的需求，那么 2018 年是否能满足市场的"
         "需求？")
    item("（3）按上述两表的变化趋势，你对该地 2018 年后肉鸡市场的发展有何建议？")

    # ================================================ 书内页 155（1-based 162）
    drill("习题 4.5")
    grp("复习巩固")
    item("1．下列函数图象与 x 轴均有交点，其中不能用二分法求其零点的是______．（填写上所有"
         "符合条件的图号）")
    figdown("p162-q1figs.png", "", "四幅函数图象")
    item("2．已知函数 y=f(x) 的图象是一条连续不断的曲线，且有如下对应值表：")
    figdown("p162-q2tab.png", "", "函数 y=f(x) 的对应值表")
    item("函数 y=f(x) 在哪个区间内一定有零点？为什么？")
    item("3．已知函数 f(x)=x³−2x+1，求证：方程 f(x)=x 在（−1，2）内至少有两个实数解．")
    item(f"4．利用信息技术，用二分法求函数 {fx}={LN(x)}&minus;{_frac('2', x)} 的零点"
         f"（精确度为 0.1）．")
    item(f"5．利用信息技术，用二分法求方程 {PW('0.8', x)}&minus;1={LN(x)} 的近似解"
         f"（精确度为 0.1）．")
    item("6．一种专门占据内存的计算机病毒，开机时占据内存 2 KB，然后每 3 分自身复制一次，复制后"
         "所占内存是原来的 2 倍．那么开机后多少分，该病毒会占据 64 MB 内存（1 MB=1 024 KB）？")

    grp("综合运用")
    item(f"7．设函数 {fx}={a}{PW(x, '2')}+{b}{x}+{c}（{a}&gt;0，{b}，{c}&isin;<b>R</b>），且 "
         f"{f_}(1)=&minus;{_frac(a, '2')}．求证：函数 {fx} 在（0，2）内至少有一个零点．")
    item(f"8．已知函数 {fx}=&minus;{PW(x, '2')}&minus;3{x}&minus;2，{gx}=2&minus;"
         f"{PW('[' + fx + ']', '2')}．")
    item(f"（1）求函数 {y}={gx} 的解析式；")
    item(f"（2）利用信息技术，画出函数 {y}={gx} 的图象；")
    item(f"（3）求函数 {y}={gx} 的零点（精确度为 0.1）．")
    item(f"9．如图，某池塘里浮萍的面积 {y}（单位：m²）与时间 {t}（单位：月）的关系为 "
         f"{y}={PW(a, t)}．关于下列说法：")
    item("①浮萍每月的增长率为 1；")
    item("②第 5 个月时，浮萍面积就会超过 30 m²；")
    item("③浮萍每月增加的面积都相等；")
    item(f"④若浮萍蔓延到 2 m²，3 m²，6 m² 所经过的时间分别是 {SB(t, '1')}，{SB(t, '2')}，"
         f"{SB(t, '3')}，则 {SB(t, '1')}+{SB(t, '2')}={SB(t, '3')}．")
    item("其中正确的说法是（　&#160;）．")
    item("（A）①②&#160;&#160;&#160;&#160;（B）①②③&#160;&#160;&#160;&#160;（C）①②④"
         "&#160;&#160;&#160;&#160;（D）①②③④")
    figdown("p162-q9fig.png", "（第 9 题）", "浮萍面积与时间关系的图象", "sm")

    # ================================================ 书内页 156（1-based 163）
    item("10．一种药在病人血液中的量保持在 1&#8201;500 mg 以上时才有疗效．现给某病人的静脉注射了"
         "这种药 2&#8201;500 mg，如果药在血液中以每小时 20% 的比例衰减，为保证有疗效，最迟应在"
         "什么时候再向病人的血液补充这种药（精确到 0.1 h）？")
    item("11．人类已进入大数据时代．目前，数据量已经从 TB（1 TB=<span class='nw'>1&#8201;024</span> GB）级别跃升到 PB"
         "（1 PB=<span class='nw'>1&#8201;024</span> TB），EB（1 EB=<span class='nw'>1&#8201;024</span> PB）乃至 ZB（1 ZB=<span class='nw'>1&#8201;024</span> EB）"
         "级别．经研究结果表明，2008 年全球产生的数据量为 0.49 ZB，2009 年的数据量为 0.8 ZB，"
         "2010 年增长到 1.2 ZB，2011 年的数据量更是高达 1.82 ZB．")
    item("（1）为了较好地描述 2008 年起全球产生的数据量与时间 x（单位：年）的关系，根据上述数据"
         "信息，从函数 f(x)=kx+b 和 g(x)=abˣ 中选择一个，并求出解析式．")
    item("（2）根据（1）中所求函数模型，估计 2018 年全球所产生的数据量，并与所公布数据比较，"
         "你有何看法？")
    item("12．某地不同身高的未成年男性的体重平均值如下表：")
    figdown("p163-q12tab.png", "", "某地不同身高的未成年男性的体重平均值")
    item("（1）根据表中提供的数据建立恰当的函数模型，使它能近似地反映这个地区未成年男性平均"
         "体重 y（单位：kg）与身高 x（单位：cm）的函数关系，并写出这个函数的解析式；")
    item("（2）若体重超过相同身高男性体重平均值的 1.2 倍为偏胖，低于 0.8 倍为偏瘦，那么该地一名"
         "身高为 175 cm，体重为 78 kg 的在校男生的体重是否正常？")

    grp("拓广探索")
    item(f"13．有一道题“若函数 {fx}=24{a}{PW(x, '2')}+4{x}&minus;1 在区间（&minus;1，1）内恰有"
         f"一个零点，求实数 {a} 的取值范围”，某同学给出了如下解答：")
    eq(f"由 {f_}(&minus;1){f_}(1)=(24{a}&minus;5)(24{a}+3)&lt;0，解得 "
       f"&minus;{_frac('1', '8')}&lt;{a}&lt;{_frac('5', '24')}．")
    eq(f"所以，实数 {a} 的取值范围是（&minus;{_frac('1', '8')}，{_frac('5', '24')}）．")
    item("上述解答正确吗？若不正确，请说明理由，并给出正确的解答．")
    item("14．从甲地到乙地的距离约为 240 km，经多次实验得到一辆汽车每小时耗油量 Q（单位：L）"
         "与速度 v（单位：km/h）（0≤v≤120）的下列数据：")

    ntab([["<i>v</i>", "0", "40", "60", "80", "120"],
          ["<i>Q</i>", "0.000", "6.667", "8.125", "10.000", "20.000"]], "t45q")

    item("为了描述汽车每小时耗油量与速度的关系，现有以下三种模型供选择：")
    eq(f"{Q}={a}{PW(v, '3')}+{b}{PW(v, '2')}+{c}{v}，{Q}=0.5{v}+{a}，"
       f"{Q}={k_}{LOG(a, v)}+{b}．")
    item("（1）选出你认为最符合实际的函数模型，并写出相应的函数解析式；")
    item("（2）从甲地到乙地，这辆车应以什么速度行驶才能使总耗油量最少？")

    return out


def _reshape_911(blocks):
    """第九章 9.1.1 简单随机抽样（书内 180–188 上半）。

    版式要点：
    - 「探究」用 `.box explore`；暖色问号旁注用 `.box think side`；蓝边侧注用 `aside note`；
    - 图 9.1-1/9.1-2 是软件截图，原样裁（不换底色）；图 9.1-3 是散点图，居中；
    - 表 9.1-1 是双表头（样本量 × 10 个样本的平均数），用 `table.ntab.mtx` 还原；
    - 第 187 页视力变量 Y_i 的分段定义是位图（文本层只有残片），按原图裁一小条居中呈现。
    """
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def kw(s):
        return '<b class="kw">%s</b>' % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def note(txt, label="想一想"):
        out.append('<aside class="note"><b>%s</b>%s</aside>' % (label, txt))

    def side(txt, label="想一想"):
        out.append('<div class="box think side"><div class="tag">%s</div><p>%s</p></div>'
                   % (label, txt))

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def crop(page, x0, y0, x1, y1, name, pad=6):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def fig(page, x0, y0, x1, y1, name, cap_text=None, cap_px=640, pad=6, cls=""):
        src = crop(page, x0, y0, x1, y1, name, pad)
        c = (' class="%s"' % cls) if cls else ""
        out.append('<figure class="fig"%s><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (c, src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    def figside(page, x0, y0, x1, y1, name, cap_text=None, w=34, cls="fit"):
        src = crop(page, x0, y0, x1, y1, name)
        inner = ('<figure class="fig"><img src="%s" style="width:100%%" alt="教材插图"></figure>'
                 % src)
        if cap_text:
            inner += '<p class="figcap">%s</p>' % cap_text
        out.append('<div class="figside %s" style="width:%d%%">%s</div>' % (cls, w, inner))
        return src


    # ── 9.1 节导入（书内 180）─────────────────────────────────────────────
    para("统计的研究对象是数据，核心是通过数据分析研究和解决问题．因此，首先要设法获取与问题有关的"
         "数据，从而为解决问题奠定基础．")
    figside(180, 68, 217, 211, 313, "s911-photo.png", None, 20, "ph")
    para("例如，准确掌握全国的人口数据，可以为科学制定国民经济和社会发展规划及其他方针政策提供依据．"
         "2020年我国进行了第七次人口普查，对全国人口普遍地、逐户逐人地进行一次性调查登记．调查内容"
         "包括每位居民的姓名、性别、年龄、民族、受教育程度等．这里，居民为调查对象，而居民的性别、"
         "年龄、民族、受教育程度等是要调查的指标．由于不同调查对象的指标值往往不同，它是一个变化的量，"
         "所以常把指标称为变量．像人口普查这样，对每一个调查对象都进行调查的方法，称为全面调查，"
         "又称" + kw("普查") + "．在一个调查中，我们把调查对象的全体称为" + kw("总体")
         + "（population），组成总体的每一个调查对象称为" + kw("个体") + "（individual）．"
         "为了强调调查目的，也可以把调查对象的某些指标的全体作为总体，每一个调查对象的相应指标作为"
         "个体．")
    para("由于人口普查需要花费巨大的财力、物力，因而不宜经常进行．为了及时掌握全国人口变动状况，"
         "我国每年还会进行一次人口变动情况的调查．这种调查是抽取一部分居民进行调查，根据抽取的居民"
         "情况来推断总体的人口变动情况．")
    para("像这样，根据一定目的，从总体中抽取一部分个体进行调查，并以此为依据对总体的情况作出估计和"
         "推断的调查方法，称为" + kw("抽样调查") + "（sampling survey）．我们把从总体中抽取的那部分"
         "个体称为" + kw("样本") + "（sample），样本中包含的个体数称为" + kw("样本容量")
         + "，简称" + kw("样本量") + "．调查样本获得的变量值称为样本的观测数据，简称样本数据．")
    para("相对全面调查而言，抽样调查由于只抽取一部分个体进行调查，因此具有花费少、效率高的特点．"
         "在总体规模比较大的调查中，如果经费、时间上受限，那么抽样调查是比较合适的调查方法．在有些"
         "调查中，抽样调查则具有不可替代的作用．例如，检测一批灯泡的寿命，或一批种子的发芽率，"
         "或一批待售袋装牛奶的细菌数是否超标，这些检测具有毁损性，此时只能用抽样调查．")

    # ── 9.1.1 ────────────────────────────────────────────────────────────
    para("随着社会的发展，抽样调查的应用范围越来越广泛．下面我们研究两种基本的抽样方法——"
         "简单随机抽样和分层随机抽样．")
    note("从总体中，逐个不放回地随机抽取 " + it("n") + " 个个体作为样本，一次性批量随机抽取 "
         + it("n") + " 个个体作为样本，两种方法是等价的．")
    para("抽样调查的目的是了解总体的情况．例如，抽样调查一批待售袋装牛奶的细菌数是否超标，其目的是"
         "要了解整批牛奶的细菌含量超标情况，而不只是局限在抽查到的那几袋牛奶的情况．因此，通过抽样"
         "调查了解总体的情况，自然希望抽取的样本数据能很好地反映总体的情况，即样本含有和总体基本相同"
         "的信息．")
    box("explore", "探究",
        "假设口袋中有红色和白色共 1&nbsp;000 个小球，除颜色外，小球的大小、质地完全相同．你能通过抽样"
        "调查的方法估计袋中红球所占的比例吗？")
    para("这里袋中所有小球是调查的总体，每一个小球是个体，小球的颜色是所关心的变量．我们可以从袋中"
         "随机地摸出一个球，记录颜色后放回，摇匀后再摸出一个球，如此重复 " + it("n") + " 次．"
         "根据初中的概率知识可知，随着摸球次数的增加，摸到红球的频率会逐渐稳定于摸到红球的概率，"
         "即口袋中红球所占的比例．因此，我们可以通过放回摸球，用频率估计出红球的比例．")
    para("在有放回地摸球中，同一个小球有可能被摸中多次，极端情况是每次摸到同一个小球，而被重复摸中"
         "的小球只能提供同一个小球的颜色信息．如果我们采用不放回摸球，即从袋中摸出一个球后不再放回"
         "袋中，每次摸球都在余下的球中随机摸取，这样就可以避免同一个小球被重复摸中．特别地，当样本量 "
         + it("n") + "=1&nbsp;000 时，不放回摸球已经把袋中的所有球取出，这就完全了解了袋中红球的比例，"
         "而有放回摸球一般还不能对袋中红球的比例作出准确的判断．")
    para("一般地，设一个总体含有 " + it("N") + "（" + it("N") + " 为正整数）个个体，从中逐个抽取 "
         + it("n") + "（1≤" + it("n") + "<" + it("N") + "）个个体作为样本，如果抽取是放回的，"
         "且每次抽取时总体内的各个个体被抽到的概率都相等，我们把这样的抽样方法叫做放回简单随机抽样；"
         "如果抽取是不放回的，且每次抽取时总体内未进入样本的各个个体被抽到的概率都相等，我们把这样的"
         "抽样方法叫做不放回简单随机抽样．放回简单随机抽样和不放回简单随机抽样统称为" + kw("简单随机抽样")
         + "（simple random sampling）．通过简单随机抽样获得的样本称为简单随机样本．")
    para("与放回简单随机抽样比较，不放回简单随机抽样的效率更高，因此实践中人们更多采用不放回简单"
         "随机抽样．除非特殊声明，本章所称的简单随机抽样指不放回简单随机抽样．")

    # ── 问题 1 ────────────────────────────────────────────────────────────
    para('<b class="kw">问题 1</b>　一家家具厂要为树人中学高一年级制作课桌椅，他们事先想了解全体'
         "高一年级学生的平均身高，以便设定可调节课桌椅的标准高度．已知树人中学高一年级有 712 名学生，"
         "如果要通过简单随机抽样的方法调查高一年级学生的平均身高，应该怎样抽取样本？")
    para("在这个问题中，树人中学全部高一年级的学生构成调查的总体，每一位学生是个体，学生的身高是"
         "调查的变量．与“探究”栏目中估计红球的比例类似，我们可以对高一年级进行简单随机抽样，用抽出"
         "的样本的平均身高估计高一年级学生的平均身高．实现简单随机抽样的方法有很多，抽签法和随机数法"
         "是比较常用的两种方法．")
    sub("<b>1. 抽签法</b>")
    para("先给 712 名学生编号，例如按 1～712 进行编号．然后把所有编号写在外观、质地等无差别的小纸片"
         "（也可以是卡片、小球等）上作为号签，并将这些小纸片放在一个不透明的盒里，充分搅拌．最后从盒中"
         "不放回地逐个抽取号签，使与号签上的编号对应的学生进入样本，直到抽足样本所需要的人数．")
    side("为什么要给学生编号？编号用学号可以吗？", "想一想")
    para("抽签法简单易行，但当总体较大时，操作起来比较麻烦．因此，抽签法一般适用于总体中个体数不多"
         "的情形．")
    side("比较随机数法与抽签法，它们各有什么优点和缺点？", "想一想")
    sub("<b>2. 随机数法</b>")
    para("先给 712 名学生编号，例如按 1～712 进行编号．用随机数工具产生 1～712 范围内的整数随机数，"
         "把产生的随机数作为抽中的编号，使与编号对应的学生进入样本．重复上述过程，直到抽足样本所需要"
         "的人数．")
    para("如果生成的随机数有重复，即同一编号被多次抽到，可以剔除重复的编号并重新产生随机数，"
         "直到产生的不同编号个数等于样本所需要的人数．")
    note("一般说来，在计算器或计算机软件没有特殊设定的情况下，它们生成的随机数都是可重复的．为了"
         "确认你使用的计算器或计算机软件的情况，可以查阅它的说明书，也可以通过测试它能否生成 3 个"
         "整数随机数 1 或 2 来进行判断．")
    sub("（1）用随机试验生成随机数")
    para("准备 10 个大小、质地一样的小球，小球上分别写上数字 0，1，2，…，9，把它们放入一个不透明的"
         "袋中．从袋中有放回摸取 3 次，每次摸取前充分搅拌，并把第一、二、三次摸到的数字分别作为百、"
         "十、个位数，这样就生成了一个三位随机数．如果这个三位数在 1～712 范围内，就代表对应编号的"
         "学生被抽中，否则舍弃编号．这样产生的随机数可能会有重复．")
    sub("（2）用信息技术生成随机数")
    sub("①用计算器生成随机数")
    para("进入计算器的计算模式（不同的计算器型号可能会有不同），调出生成随机数的函数并设置参数，"
         "例如 RandInt#（1，712），按“=”键即可生成 1～712 范围内的整数随机数．重复按“=”键，"
         "可以生成多个随机数．这样产生的随机数可能会有重复．")
    sub("②用电子表格软件生成随机数")
    para("在电子表格软件的任一单元格中，输入“=RANDBETWEEN（1，712）”，即可生成一个 1～712 范围内"
         "的整数随机数．再利用电子表格软件的自动填充功能，可以快速生成大量的随机数（图 9.1-1）．"
         "这样产生的随机数可能会有重复．")
    fig(183, 196, 302, 388, 470, "s911-f1.png", "图 9.1-1", 470)
    sub("③用 R 统计软件生成随机数")
    para("在 R 软件的控制台中，输入“sample（1：712，50，replace=F）”，按回车键，就可以得到 50 个"
         "1～712 范围内的不重复的整数随机数（图 9.1-2）．")
    note("R 软件是免费的统计软件，该软件具有比较强大的数据处理、绘图和分析等统计功能，在统计学研究和"
         "学习中被广泛使用．")
    fig(183, 78, 553, 342, 738, "s911-f2.png", "图 9.1-2", 470)
    para("随着信息技术的发展，人们越来越多地利用计算器、数学软件、统计软件等工具来生成随机数．"
         "尤其是一些统计软件，可以非常方便地按要求生成各种随机数．用信息技术工具产生随机数最大的优点"
         "是方便、快捷．")

    # ── 样本量 ────────────────────────────────────────────────────────────
    box("explore", "探究", "用简单随机抽样方法抽取样本，样本量是否越大越好？")
    para("我们知道，在重复试验中，试验次数越多，频率接近概率的可能性越大．与此类似，用简单随机抽样"
         "的方法抽取学生，样本量越大，样本中不同身高的比例接近总体中相应身高的比例的可能性也越大，"
         "样本的平均身高接近总体的平均身高的可能性也越大．即对于样本的代表性，一般说来，样本量大的"
         "会好于样本量小的．尤其是样本量不大时，增加样本量可以较好地提高估计的效果．但是，在实际抽样"
         "中，样本量的增大会导致调查的人力、费用、时间等成本的增加．因此，抽样调查中样本量的选择要"
         "根据实际问题的需要，并不一定是越大越好．")
    note("在简单随机抽样调查中，当样本量和总体一样大时，就是全面调查了．")

    # ── 练习（184–185）───────────────────────────────────────────────────
    out.append('<p style="font-weight:700;margin:18px 0&nbsp;8px">练习</p>')
    sub("1.在以下调查中，总体、个体各是什么？哪些适合用全面调查？哪些适合用抽样调查？")
    sub("（1）调查一个班级学生每周的体育锻炼时间；")
    sub("（2）调查一个地区结核病的发病率；")
    sub("（3）调查一批炮弹的杀伤半径；")
    sub("（4）调查一个水库所有鱼中草鱼所占的比例．")
    sub("请你再举一些不宜用全面调查的例子，并说明理由．")
    sub("2.如图，由均匀材质制成的一个正二十面体（每个面都是正三角形），将 20 个面平分成 10 组，"
        "第 1 组标上 0，第 2 组标上 1，…，第 10 组标上 9．")
    sub("（1）投掷正二十面体，若把朝上一面的数字作为投掷结果，则出现 0，1，2，…，9 是等可能的吗？")
    sub("（2）三个正二十面体分别涂上红、黄、蓝三种颜色，分别代表百位、十位、个位，同时投掷可以产生"
        "一个三位数（百位为 0 的也看作三位数），它是 000～999 范围内的随机数吗？")
    fig(184, 424, 543, 541, 660, "s911-x2.png", "（第 2 题）", 210)
    sub("3.实验室的笼子里共有 100 只小白鼠，现要从中抽取 10 只作试验用．下列两种情况是否属于简单"
        "随机抽样？请说明理由．")
    sub("（1）每次不经任何挑选地抓一只，抓满 10 只为止；")
    sub("（2）将笼中的 100 只小白鼠按 1～100 编号，任意选出编号范围内的 10 个不重复数字，把相应编号"
        "的小白鼠作为试验用的小白鼠．")
    sub("4.如果计算器只能生成［0，1）内的随机数，你有办法把它转化为 1～100 范围内的整数随机数吗？"
        "转化为 1～712 范围内的整数随机数呢？")
    sub("5.在抽样调查中，请你说说通过“随机”选择样本的优、缺点．")

    # ── 用样本平均数估计总体平均数（185–186）──────────────────────────────
    para("下面是用随机数法从树人中学高一年级学生中抽取的一个容量为 50 的简单随机样本，他们的身高"
         "变量值（单位：cm）如下：")
    data1 = [
        "156.0&nbsp;166.0&nbsp;157.0&nbsp;155.0&nbsp;162.0&nbsp;168.0&nbsp;173.0&nbsp;155.0&nbsp;157.0&nbsp;160.0",
        "175.0&nbsp;177.0&nbsp;158.0&nbsp;155.0&nbsp;161.0&nbsp;158.0&nbsp;161.5&nbsp;166.0&nbsp;174.0&nbsp;170.0",
        "162.0&nbsp;155.0&nbsp;156.0&nbsp;158.0&nbsp;183.0&nbsp;164.0&nbsp;173.0&nbsp;155.5&nbsp;176.0&nbsp;171.0",
        "164.5&nbsp;160.0&nbsp;149.0&nbsp;172.0&nbsp;165.0&nbsp;176.0&nbsp;176.0&nbsp;168.5&nbsp;171.0&nbsp;169.0",
        "156.0&nbsp;171.0&nbsp;151.0&nbsp;158.0&nbsp;156.0&nbsp;165.0&nbsp;158.0&nbsp;175.0&nbsp;165.0&nbsp;171.0",
    ]
    out.append('<div class="numgrid">%s</div>'
               % "".join("<p>%s</p>" % r for r in data1))
    para("由这些样本观测数据，我们可以计算出样本的平均数为 164.3．据此，可以估计树人中学高一年级"
         "学生的平均身高为 164.3 cm 左右．")
    para("上面我们通过简单随机抽样得到部分学生的平均身高，并把样本平均身高作为树人中学高一年级"
         "所有学生平均身高的估计值．")
    para("一般地，总体中有 " + it("N") + " 个个体，它们的变量值分别为 " + it("Y") + "<sub>1</sub>，"
         + it("Y") + "<sub>2</sub>，…，" + it("Y") + "<sub>" + it("N") + "</sub>，则称")
    out.append('<p class="eq">%s</p>' % (
        '<span class="ovl">Y</span> = ' + _frac(it("Y") + "<sub>1</sub>+" + it("Y") + "<sub>2</sub>+…+"
        + it("Y") + "<sub>" + it("N") + "</sub>", it("N")) + " = "
        + _frac("1", it("N")) + " <span class=\"sg\"><sup>" + it("N") + "</sup><span>∑</span><sub>" + it("i") + "=1</sub></span> " + it("Y") + "<sub>" + it("i") + "</sub>"))
    para("为" + kw("总体均值") + "（population mean），又称" + kw("总体平均数") + "．如果总体的 "
         + it("N") + " 个变量值中，不同的值共有 " + it("k") + "（" + it("k") + "≤" + it("N")
         + "）个，不妨记为 " + it("Y") + "<sub>1</sub>，" + it("Y") + "<sub>2</sub>，…，"
         + it("Y") + "<sub>" + it("k") + "</sub>，其中 " + it("Y") + "<sub>" + it("i")
         + "</sub> 出现的频数为 " + it("f") + "<sub>" + it("i") + "</sub>（" + it("i") + "=1，2，…，"
         + it("k") + "），则总体均值还可以写成加权平均数的形式")
    out.append('<p class="eq">%s</p>' % (
        '<span class="ovl">Y</span> = ' + _frac("1", it("N"))
        + " <span class=\"sg\"><sup>" + it("k") + "</sup><span>∑</span><sub>" + it("i") + "=1</sub></span> "
        + it("f") + "<sub>" + it("i") + "</sub>" + it("Y") + "<sub>" + it("i") + "</sub>．"))
    aside_txt = ("∑为求和符号，读音为/sɪgmə/，主要用于多项式求和．"
                 "<br>∑<sub>" + it("i") + "=1</sub><sup>" + it("N") + "</sup>" + it("Y")
                 + "<sub>" + it("i") + "</sub> = " + it("Y") + "<sub>1</sub>+" + it("Y")
                 + "<sub>2</sub>+…+" + it("Y") + "<sub>" + it("N") + "</sub>．")
    note(aside_txt, "注")
    para("如果从总体中抽取一个容量为 " + it("n") + " 的样本，它们的变量值分别为 " + it("y")
         + "<sub>1</sub>，" + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n")
         + "</sub>，则称")
    out.append('<p class="eq">%s</p>' % (
        '<span class="ovl">y</span> = ' + _frac(it("y") + "<sub>1</sub>+" + it("y") + "<sub>2</sub>+…+"
        + it("y") + "<sub>" + it("n") + "</sub>", it("n")) + " = "
        + _frac("1", it("n")) + " <span class=\"sg\"><sup>" + it("n") + "</sup><span>∑</span><sub>" + it("i") + "=1</sub></span> " + it("y") + "<sub>" + it("i") + "</sub>"))
    para("为" + kw("样本均值") + "（sample mean），又称" + kw("样本平均数") + "．在简单随机抽样中，"
         "我们常用样本平均数 <span class=\"ovl\">y</span> 去估计总体平均数 "
         "<span class=\"ovl\">Y</span>．")
    note("很多科学型计算器都具有求平均数的功能．只要输入数据，按相应的键，就可以快速求出平均数．", "注")
    # ── 表 9.1-1 与图 9.1-3（186）───────────────────────────────────────
    box("explore", "探究",
        "小明想考察一下简单随机抽样的估计效果．若树人中学高一年级学生的平均身高为 165.0 cm，小明用简单"
        "随机抽样的方法，从高一年级学生身高数据中抽取了样本量为 50 和 100 的样本各 10 个，分别计算出"
        "样本平均数，如表 9.1-1 所示．从小明多次抽样所得的结果中，你有什么发现？")
    head = "".join("<th>%d</th>" % k for k in range(1, 11))
    row50 = "165.2&nbsp;162.8&nbsp;164.4&nbsp;164.4&nbsp;165.6&nbsp;164.8&nbsp;165.3&nbsp;164.7&nbsp;165.7&nbsp;165.0".split()
    row100 = "164.4&nbsp;165.0&nbsp;164.7&nbsp;164.9&nbsp;164.6&nbsp;164.9&nbsp;165.1&nbsp;165.2&nbsp;165.1&nbsp;165.2".split()
    out.append('<table class="ntab mtx"><caption>表 9.1-1</caption><thead><tr>'
               '<th rowspan="2">样本量</th><th colspan="10">10 个样本的平均数</th></tr>'
               '<tr>%s</tr></thead><tbody>'
               '<tr><th>样本量为 50</th>%s</tr>'
               '<tr><th>样本量为 100</th>%s</tr>'
               '</tbody></table>'
               % (head,
                  "".join("<td>%s</td>" % v for v in row50),
                  "".join("<td>%s</td>" % v for v in row100)))
    para("为了更方便地观察数据，以便我们分析样本平均数的特点以及与总体平均数的关系，我们把这 20 次"
         "试验的平均数用图形表示出来，如图 9.1-3 所示．图中的红线表示树人中学高一年级全体学生身高的"
         "平均数．")
    fig(186, 172, 404, 432, 582, "s911-f3.png", "图 9.1-3", 500)
    para("从试验结果看，不管样本量为 50，还是为 100，不同样本的平均数往往是不同的．由于样本的选取是"
         "随机的，因此样本平均数也具有随机性，这与总体平均数是一个确定的数不同．虽然在所有 20 个样本"
         "平均数中，与总体平均数完全一致的很少，但除了样本量为 50 的第 2 个样本外，样本平均数偏离总体"
         "平均数都不超过 1 cm，即大部分样本平均数离总体平均数不远，在总体平均数附近波动．比较样本量"
         "为 50 和样本量为 100 的样本平均数，还可以发现样本量为 100 的波动幅度明显小于样本量为 50 的，"
         "这与我们对增加样本量可以提高估计效果的认识是一致的．")

    # ── 用样本比例估计总体比例（187）────────────────────────────────────
    para("总体平均数是总体的一项重要特征．另外，某类个体在总体中所占的比例也是人们关心的一项总体"
         "特征，例如全部产品中合格品所占的比例、赞成某项政策的人在整个人群中所占的比例等．")
    para('<b class="kw">问题 2</b>　眼睛是心灵的窗口，保护好视力非常重要．树人中学在“全国爱眼日”前，'
         "想通过简单随机抽样的方法，了解一下全校 2&nbsp;174 名学生中视力不低于 5.0 的学生所占的比例，"
         "你觉得该怎么做？")
    para("在这个问题中，全校学生构成调查的总体，每一位学生是个体，学生的视力是考察的变量．为了便于"
         "问题的描述，我们记“视力不低于 5.0”为 1，“视力低于 5.0”为 0，则第 " + it("i") + "（"
         + it("i") + "=1，2，…，2&nbsp;174）个学生的视力变量值为")
    out.append('<p class="eq"><i>Y</i><sub><i>i</i></sub> = <span class="sys">'
               '<span class="br">{</span><span class="ln">'
               '<span>1，视力不低于 5.0，</span><span>0，视力低于 5.0．</span>'
               '</span></span></p>')
    para("于是，在全校学生中，“视力不低于 5.0”的人数就是 " + it("Y") + "<sub>1</sub>+"
         + it("Y") + "<sub>2</sub>+…+" + it("Y") + "<sub>2&nbsp;174</sub>．可以发现，在总体中，"
         "“视力不低于 5.0”的人数所占的比例 " + it("P") + " 就是学生视力变量的总体平均数")
    out.append('<p class="eq"><i>P</i> = %s = <span class="ovl">Y</span>．</p>'
               % _frac(it("Y") + "<sub>1</sub>+" + it("Y") + "<sub>2</sub>+…+" + it("Y")
                       + "<sub>2&nbsp;174</sub>", "2&nbsp;174"))
    para("类似地，若抽取容量为 " + it("n") + " 的样本，把它们的视力变量值分别记为 " + it("y")
         + "<sub>1</sub>，" + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n")
         + "</sub>，则在样本中，“视力不低于 5.0”的人数所占的比例 " + it("p") + " 就是学生视力变量的"
         "样本平均数")
    out.append('<p class="eq"><i>p</i> = %s = <span class="ovl">y</span>．</p>'
               % _frac(it("y") + "<sub>1</sub>+" + it("y") + "<sub>2</sub>+…+" + it("y")
                       + "<sub>" + it("n") + "</sub>", it("n")))
    para("我们可以用样本平均数 <span class=\"ovl\">y</span> 估计总体平均数 "
         "<span class=\"ovl\">Y</span>，用样本中的比例 " + it("p") + " 估计总体中的比例 " + it("P")
         + "．")
    para("现在，我们从树人中学所有学生中抽取一个容量为 50 的简单随机样本，其视力变量取值如下：")
    out.append('<div class="numgrid"><p>1101001011　1000110100　0111011011</p>'
               '<p>1101101010　0010011100</p></div>')
    para("由样本观测数据，我们可以计算出样本平均数为 <span class=\"ovl\">y</span>=0.54．据此，"
         "我们估计在树人中学全体学生中，“视力不低于 5.0”的比例约为 0.54．")
    para("简单随机抽样方法简单、直观，用样本平均数估计总体平均数也比较方便．简单随机抽样是一种基本"
         "抽样方法，是其他抽样方法的基础．但在实际应用中，简单随机抽样有一定的局限性．例如，当总体"
         "很大时，简单随机抽样给所有个体编号等准备工作非常费事，甚至难以做到；抽中的个体往往很分散，"
         "要找到样本中的个体并实施调查会遇到很多困难；简单随机抽样没有利用其他辅助信息，估计效率不是"
         "很高；等等．因此，在规模较大的调查中，直接采用简单随机抽样的并不多，一般是把简单随机抽样和"
         "其他抽样方法组合使用．")

    return [{"kind": "raw", "html": "\n".join(out)}]

# -*- coding: utf-8 -*-
def _reshape_912(blocks):
    """第九章 9.1.2 分层随机抽样（书内 188 下半–192 上半）。"""
    from PIL import Image

    out = []

    def it(s):
        return "<i>%s</i>" % s

    def kw(s):
        return '<b class="kw">%s</b>' % s

    def ov(s):
        return '<span class="ovl">%s</span>' % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def box(kind, label, txt):
        out.append('<div class="box %s"><div class="tag">%s</div><p>%s</p></div>'
                   % (kind, label, txt))

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def sg(up, lo="i=1"):
        return ('<span class="sg"><sup>%s</sup><span>∑</span><sub>%s</sub></span>'
                % (up, lo))

    def crop(page, x0, y0, x1, y1, name, pad=6):
        return _crop(page, (x0, y0, x1, y1), name, pad=pad)

    def wof(src, cap_px=810):
        return min(cap_px, int(round(Image.open(str(OUT / src)).width / 3.0 * 1.62)))

    def fig(page, x0, y0, x1, y1, name, cap_text=None, cap_px=560, pad=6):
        src = crop(page, x0, y0, x1, y1, name, pad)
        out.append('<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图">'
                   '</figure>' % (src, wof(src, cap_px)))
        if cap_text:
            out.append('<p class="figcap">%s</p>' % cap_text)
        return src

    # ── 引子与问题 3 ─────────────────────────────────────────────────────
    para("抽样调查最核心的问题是样本的代表性．简单随机抽样是使总体中每一个个体都有相等的机会被抽中，"
         "但因为抽样的随机性，有可能会出现比较“极端”的样本．例如，在对树人中学高一年级学生身高的"
         "调查中，可能出现样本中 50 个个体大部分来自高个子或矮个子的情形．这种“极端”样本的平均数会"
         "大幅度地偏离总体平均数，从而使估计出现较大误差．")
    para("能否利用总体中的一些额外信息对抽样方法进行改进呢？")
    para(f'<b class="kw">问题 3</b>　在树人中学高一年级的 712 名学生中，男生有 326 名，女生有 386 名．'
         "能否利用这个辅助信息改进简单随机抽样方法，减少“极端”样本的出现，从而提高对整个年级平均"
         "身高的估计效果呢？")
    para("我们知道，影响身高的因素有很多，性别是其中的一个主要因素．高中男生的身高普遍高于女生的身高，"
         "而相同性别的身高差异相对较小．我们可以利用性别和身高的这种关系，把高一年级学生分成男生和"
         "女生两个身高有明显差异的群体，对两个群体分别进行简单随机抽样，然后汇总作为总体的一个样本．"
         "由于在男生和女生两个群体中都抽取了相应的个体，这样就能有效地避免“极端”样本．")
    box("explore", "探究", "对男生、女生分别进行简单随机抽样，样本量在男生、女生中应如何分配？")
    para("自然地，为了使样本的结构与总体的分布相近，人数多的群体应多抽一些，人数少的群体应少抽一些．"
         "因此，按男生、女生在全体学生中所占的比例进行分配是一种比较合理的方式，即")
    out.append('<p class="eq">男生样本量 = %s×总样本量，</p>'
               % _frac("男生人数", "全体学生数"))
    out.append('<p class="eq">女生样本量 = %s×总样本量．</p>'
               % _frac("女生人数", "全体学生数"))
    para("这样无论是男生还是女生，每个学生被抽到的概率都相等．当总样本量为 50 时，可以计算出从男生、"
         "女生中分别应抽取的人数为")
    out.append('<p class="eq">%s = %s×50≈23，</p>'
               % (it("n") + "<sub>男</sub>", _frac("326", "712")))
    out.append('<p class="eq">%s = %s×50≈27．</p>'
               % (it("n") + "<sub>女</sub>", _frac("386", "712")))

    # ── 样本观测数据 ─────────────────────────────────────────────────────
    para("我们按上述方法抽取了一个容量为 50 的样本，其观测数据（单位：cm）如下：")
    boys = ["173.0&nbsp;174.0&nbsp;166.0&nbsp;172.0&nbsp;170.0&nbsp;165.0&nbsp;165.0&nbsp;168.0&nbsp;164.0&nbsp;173.0",
            "172.0&nbsp;173.0&nbsp;175.0&nbsp;168.0&nbsp;170.0&nbsp;172.0&nbsp;176.0&nbsp;175.0&nbsp;168.0&nbsp;173.0",
            "167.0&nbsp;170.0&nbsp;175.0"]
    girls = ["163.0&nbsp;164.0&nbsp;161.0&nbsp;157.0&nbsp;162.0&nbsp;165.0&nbsp;158.0&nbsp;155.0&nbsp;164.0&nbsp;162.5",
             "154.0&nbsp;154.0&nbsp;164.0&nbsp;149.0&nbsp;159.0&nbsp;161.0&nbsp;170.0&nbsp;171.0&nbsp;155.0&nbsp;148.0",
             "172.0&nbsp;162.5&nbsp;158.0&nbsp;155.5&nbsp;157.0&nbsp;163.0&nbsp;172.0"]
    out.append('<div class="numgrid"><p class="ngrp">男生</p>%s</div>'
               % "".join("<p>%s</p>" % r for r in boys))
    out.append('<div class="numgrid"><p class="ngrp">女生</p>%s</div>'
               % "".join("<p>%s</p>" % r for r in girls))
    para("通过计算，得出男生和女生身高的样本平均数分别为 170.6，160.6．根据男生、女生身高的样本"
         "平均数以及他们各自的人数，可以估计总体平均数为")
    out.append('<p class="eq">%s≈165.2，</p>'
               % _frac("170.6×326+160.6×386", "712"))
    para("即估计树人中学高一年级学生的平均身高在 165.2 cm 左右．")

    # ── 定义 ─────────────────────────────────────────────────────────────
    para("上面我们按性别变量，把高一学生划分为男生、女生两个身高差异较小的子总体分别进行抽样，"
         "进而得到总体的估计．一般地，按一个或多个变量把总体划分成若干个子总体，每个个体属于且仅属于"
         "一个子总体，在每个子总体中独立地进行简单随机抽样，再把所有子总体中抽取的样本合在一起作为"
         "总样本，这样的抽样方法称为" + kw("分层随机抽样") + "（stratified random sampling），"
         "每一个子总体称为" + kw("层") + "．在分层随机抽样中，如果每层样本量都与层的大小成比例，"
         "那么称这种样本量的分配方式为" + kw("比例分配") + "．")
    para("在分层随机抽样中，如果层数分为 2 层，第 1 层和第 2 层包含的个体数分别为 " + it("M") + " 和 "
         + it("N") + "，抽取的样本量分别为 " + it("m") + " 和 " + it("n") + "．我们用 " + it("X")
         + "<sub>1</sub>，" + it("X") + "<sub>2</sub>，…，" + it("X") + "<sub>" + it("M")
         + "</sub> 表示第 1 层各个个体的变量值，用 " + it("x") + "<sub>1</sub>，" + it("x")
         + "<sub>2</sub>，…，" + it("x") + "<sub>" + it("m") + "</sub> 表示第 1 层样本的各个个体"
         "的变量值；用 " + it("Y") + "<sub>1</sub>，" + it("Y") + "<sub>2</sub>，…，" + it("Y")
         + "<sub>" + it("N") + "</sub> 表示第 2 层各个个体的变量值，用 " + it("y") + "<sub>1</sub>，"
         + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n") + "</sub> 表示第 2 层样本"
         "的各个个体的变量值，则第 1 层的总体平均数和样本平均数分别为")
    eq("%s = %s = %s%s%s，　%s = %s = %s%s%s．" % (
        ov(it("X")), _frac(it("X") + "<sub>1</sub>+" + it("X") + "<sub>2</sub>+…+" + it("X")
                       + "<sub>" + it("M") + "</sub>", it("M")),
        _frac("1", it("M")), sg(it("M")), " " + it("X") + "<sub>" + it("i") + "</sub>",
        ov(it("x")), _frac(it("x") + "<sub>1</sub>+" + it("x") + "<sub>2</sub>+…+" + it("x")
                       + "<sub>" + it("m") + "</sub>", it("m")),
        _frac("1", it("m")), sg(it("m")), " " + it("x") + "<sub>" + it("i") + "</sub>"))
    para("第 2 层的总体平均数和样本平均数分别为")
    eq("%s = %s = %s%s%s，　%s = %s = %s%s%s．" % (
        ov(it("Y")), _frac(it("Y") + "<sub>1</sub>+" + it("Y") + "<sub>2</sub>+…+" + it("Y")
                       + "<sub>" + it("N") + "</sub>", it("N")),
        _frac("1", it("N")), sg(it("N")), " " + it("Y") + "<sub>" + it("i") + "</sub>",
        ov(it("y")), _frac(it("y") + "<sub>1</sub>+" + it("y") + "<sub>2</sub>+…+" + it("y")
                       + "<sub>" + it("n") + "</sub>", it("n")),
        _frac("1", it("n")), sg(it("n")), " " + it("y") + "<sub>" + it("i") + "</sub>"))
    para("总体平均数和样本平均数分别为")
    eq("%s = %s，　%s = %s．" % (
        ov(it("W")),
        _frac("%s%s + %s%s" % (sg(it("M")), it("X") + "<sub>" + it("i") + "</sub>",
                               sg(it("N")), it("Y") + "<sub>" + it("i") + "</sub>"),
              it("M") + "+" + it("N")),
        ov(it("w")),
        _frac("%s%s + %s%s" % (sg(it("m")), it("x") + "<sub>" + it("i") + "</sub>",
                               sg(it("n")), it("y") + "<sub>" + it("i") + "</sub>"),
              it("m") + "+" + it("n"))))
    para("由于用第 1 层的样本平均数 " + ov(it("x")) + " 可以估计第 1 层的总体平均数 " + ov(it("X"))
         + "，用第 2 层的样本平均数 " + ov(it("y")) + " 可以估计第 2 层的总体平均数 " + ov(it("Y"))
         + "，因此我们可以用")
    eq("%s = %s%s + %s%s" % (
        _frac(it("M") + "×" + ov(it("x")) + "+" + it("N") + "×" + ov(it("y")), it("M") + "+" + it("N")),
        _frac(it("M"), it("M") + "+" + it("N")), ov(it("x")),
        _frac(it("N"), it("M") + "+" + it("N")), ov(it("y"))))
    out.append('<p class="eq">估计总体平均数 %s．</p>' % ov(it("W")))

    # ── 比例分配下的合成 ─────────────────────────────────────────────────
    para("在比例分配的分层随机抽样中，")
    eq("%s = %s = %s，" % (_frac(it("m"), it("M")), _frac(it("n"), it("N")),
                          _frac(it("m") + "+" + it("n"), it("M") + "+" + it("N"))))
    para("可得")
    eq("%s%s + %s%s = %s%s + %s%s = %s．" % (
        _frac(it("M"), it("M") + "+" + it("N")), ov(it("x")),
        _frac(it("N"), it("M") + "+" + it("N")), ov(it("y")),
        _frac(it("m"), it("m") + "+" + it("n")), ov(it("x")),
        _frac(it("n"), it("m") + "+" + it("n")), ov(it("y")), ov(it("w"))))
    para("因此，在比例分配的分层随机抽样中，我们可以直接用样本平均数 " + ov(it("w"))
         + " 估计总体平均数 " + ov(it("W")) + "．")

    # ── 探究 · 表 9.1-2 ──────────────────────────────────────────────────
    box("explore", "探究",
        "与考察简单随机抽样估计效果类似，小明也想通过多次抽样考察一下分层随机抽样的估计效果．他用"
        "比例分配的分层随机抽样方法，从高一年级的学生中抽取了 10 个样本量为 50 的样本，计算出样本"
        "平均数如表 9.1-2 所示．与上一小节“探究”中相同样本量的简单随机抽样的结果比较，小明有了一个"
        "重要的发现．你是否也有所发现？")
    head = "".join("<th>%d</th>" % k for k in range(1, 11))
    r1 = "170.0&nbsp;170.7&nbsp;169.8&nbsp;171.7&nbsp;172.7&nbsp;171.9&nbsp;171.6&nbsp;170.6&nbsp;172.6&nbsp;170.9".split()
    r2 = "162.2&nbsp;160.3&nbsp;159.7&nbsp;158.1&nbsp;161.1&nbsp;158.4&nbsp;159.7&nbsp;160.0&nbsp;160.6&nbsp;160.2".split()
    r3 = "165.8&nbsp;165.1&nbsp;164.3&nbsp;164.3&nbsp;166.4&nbsp;164.6&nbsp;165.2&nbsp;164.9&nbsp;166.1&nbsp;165.1".split()
    out.append('<table class="ntab mtx"><caption>表 9.1-2</caption><thead><tr>'
               '<th rowspan="2">样本的“层”</th><th colspan="10">10 个样本的平均数</th></tr>'
               '<tr>%s</tr></thead><tbody>'
               '<tr><th>男生样本</th>%s</tr><tr><th>女生样本</th>%s</tr>'
               '<tr><th>总样本</th>%s</tr></tbody></table>'
               % (head, "".join("<td>%s</td>" % v for v in r1),
                  "".join("<td>%s</td>" % v for v in r2),
                  "".join("<td>%s</td>" % v for v in r3)))

    para("我们把分层随机抽样的平均数与上一小节样本量为 50 的简单随机抽样的平均数用图形表示"
         "（图 9.1-4），其中红线表示整个年级学生身高的平均数．")
    fig(191, 150, 97, 433, 262, "s912-f4.png", "图 9.1-4", 500)
    para("从试验结果看，分层随机抽样的样本平均数围绕总体平均数波动，与简单随机抽样的结果比较，"
         "分层随机抽样并没有明显优于简单随机抽样．但相对而言，分层随机抽样的样本平均数波动幅度更均匀，"
         "简单随机抽样中出现了一个（第 2 个）偏离总体平均数的幅度比较大的样本平均数，即出现了比较"
         "“极端”的样本，而分层随机抽样没有出现．")
    para("实际上，在个体之间差异较大的情形下，只要选取的分层变量合适，使得各层间差异明显、层内差异"
         "不大，分层随机抽样的效果一般会好于简单随机抽样，也好于很多其他抽样方法．分层随机抽样的"
         "组织实施也比简单随机抽样方便，而且除了能得到总体的估计外，还能得到每层的估计．")
    para("在实际抽样调查中，由于实际问题的复杂性，除了要考虑获得的样本的代表性，还要考虑调查实施中"
         "人力、物力、时间等因素，因此通常会把多种抽样方法组合起来使用．例如，在分层抽样中，不同的"
         "层内除了用简单随机抽样外，还可以用其他的抽样方法，有时层内还需要再进行分层，等等．")
    box("think", "思考",
        "如果要了解某电视节目在你所在地区（城市、乡镇或村庄）的收视率，你能帮忙设计一个抽样方案吗？"
        "结合你所在地区的实际情况，和同学展开讨论．")

    # ── 练习 ─────────────────────────────────────────────────────────────
    out.append('<p style="font-weight:700;margin:18px 0&nbsp;8px">练习</p>')
    sub("1.数据 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x")
        + "<sub>" + it("m") + "</sub> 的平均数为 " + ov(it("x")) + "，数据 " + it("y") + "<sub>1</sub>，"
        + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n") + "</sub> 的平均数为 "
        + ov(it("y")) + "，证明：")
    eq("%s = %s%s + %s%s．" % (
        _frac("%s%s + %s%s" % (sg(it("m")), it("x") + "<sub>" + it("i") + "</sub>",
                               sg(it("n")), it("y") + "<sub>" + it("i") + "</sub>"),
              it("m") + "+" + it("n")),
        _frac(it("m"), it("m") + "+" + it("n")), ov(it("x")),
        _frac(it("n"), it("m") + "+" + it("n")), ov(it("y"))))
    sub("2.有人说：“如果抽样方法设计得好，用样本进行视力调查与对 24&nbsp;300 名学生进行视力普查的结果"
        "差不多．而且对于想要掌握学生视力状况的教育部门来说，节省了人力、物力和财力，抽样调查更可取．”"
        "你认为这种说法有道理吗？为什么？")
    sub("3.高二年级有男生 490 人，女生 510 人，张华按男生、女生进行分层，通过分层随机抽样的方法，"
        "得到男生、女生的平均身高分别为 170.2 cm 和 160.8 cm．")
    sub("（1）如果张华在各层中按比例分配样本，总样本量为 100，那么在男生、女生中分别抽取了多少名？"
        "在这种情况下，请估计高二年级全体学生的平均身高．")
    sub("（2）如果张华从男生、女生中抽取的样本量分别为 30 和 70，那么在这种情况下，如何估计高二"
        "年级全体学生的平均身高更合理？")
    sub("4.要调查全市普通高中高一年级学生中患色盲的比例，小明根据性别对总体进行分层，用分层随机抽样"
        "的方法进行调查．请你查阅有关资料，说说这样的分层是否合理．你觉得在选择分层变量时应注意什么？")

    return [{"kind": "raw", "html": "\n".join(out)}]


# -*- coding: utf-8 -*-
def _reshape_913(blocks):
    """第九章 9.1.3 获取数据的途径 + 练习 + 习题 9.1（书内 193 下半–197）。"""
    out = []

    def it(s):
        return "<i>%s</i>" % s

    def kw(s):
        return '<b class="kw">%s</b>' % s

    def ov(s):
        return '<span class="ovl">%s</span>' % s

    def para(h):
        out.append("<p>%s</p>" % h)

    def sub(h):
        out.append('<p class="sub">%s</p>' % h)

    def eq(h):
        out.append('<p class="eq">%s</p>' % h)

    def head(t):
        out.append('<p style="font-weight:700;margin:18px 0&nbsp;8px">%s</p>' % t)

    def item(n, t):
        out.append('<p class="sub">%s.%s</p>' % (n, t))

    def drill(name):
        out.append('<div class="drill"><h2>%s</h2></div>' % name)

    # ── 9.1.3 正文 ───────────────────────────────────────────────────────
    para("统计学是通过收集数据和分析数据来认识未知现象的，因此，如何收集数据是统计学研究的重要内容．")
    para("在实践中，获取数据的途径多种多样，常见的有统计报表和年鉴、社会调查、普查和抽样、互联网、"
         "试验设计等．下面介绍获取数据的一些基本途径．")
    para("<b>1. 通过调查获取数据</b>　对于有限总体问题，如人口总数、城乡就业状况、农村贫困人口脱贫"
         "状况、生态环境改善状况、青少年受教育状况、高中生近视的比例、产品合格率、高中生日平均上网"
         "时间等问题，我们一般通过抽样调查或普查的方法获取数据．")
    para("针对不同问题的特点，为了有效收集所需数据，专家发明了各种不同的抽样方法．除了我们已经学过的"
         "简单随机抽样和分层随机抽样，还有系统抽样、整群抽样、不等概率抽样、自适应抽样、两阶段抽样等"
         "很多其他的方法．在实际应用中，关键在于是否能充分有效地利用背景信息选择或创建更好的抽样方法，"
         "并有效避免抽样过程中的人为错误．在前面的学习中，我们对此有了一定的认识．")
    para("<b>2. 通过试验获取数据</b>　试验是获取样本观测数据的另一种重要途径．例如，要判断研制的新药"
         "是否有效、培育的小麦新品种是否具有更高的产量等情况，没有现存的数据可以查询，就需要通过对比"
         "试验的方法去获取样本观测数据．又如特种钢、轮胎的配方和产品质量等，也需要通过试验获取样本"
         "观测数据．")
    para("通过试验获取数据时，我们需要严格控制试验环境，通过精心的设计安排试验，以提高数据质量，"
         "为获得好的分析结果奠定基础．在统计学中，这种安排试验的学问叫做“试验设计”，感兴趣的同学"
         "可以查阅试验设计教科书．")
    para("<b>3. 通过观察获取数据</b>　在现实生活中，我们感兴趣的很多自然现象都不能被人类所控制，"
         "如地震、降水、大气污染、宇宙射线等．自然现象会随着时间的变化而变化，不能用我们已经学过的"
         "有限总体来刻画，也就不能用抽样的方法获取观测数据；另一方面，由于自然现象不能被人为控制，"
         "也不能通过试验获取观测数据．研究这类现象，只能通过长久的持续观察获取数据．")
    para("对于各个不同的行业，往往需要专业测量设备获取观测数据．随着科技水平的提高，专业测量设备的"
         "自动化程度越来越高，通过观测获取和存储数据的成本越来越低，这成为大数据产生的根源．一般地，"
         "通过观察自然现象所获取的数据性质比较复杂，其中蕴含着所观察现象的本质信息，这些信息十分宝贵，"
         "统计学理论和方法是挖掘这些信息的强有力的工具之一．")
    para("<b>4. 通过查询获得数据</b>　我们感兴趣的问题，可能有众多专家研究过，他们在研究中所收集的"
         "样本观测数据可能存储于学术论文、专著、新闻稿、公报或互联网上．这些数据是宝贵的财富，"
         "我们可以收集前人的劳动成果并加以利用，从而减少收集数据的成本．我们往往把这样获得的数据"
         "叫做" + kw("二手数据") + "．国家统计局是我国最主要的统计数据收集和发布的部门，调查统计的"
         "数据涉及经济、社会、民生的方方面面．国家统计局的统计数据通过多种形式进行公布，例如定期发布"
         "新闻稿、举办新闻发布会、发布统计公报、出版各类统计资料等．统计公报有年度统计公报、经济普查"
         "公报、人口普查公报、农业普查公报等；统计资料出版物有《中国统计摘要》、以《中国统计年鉴》"
         "为代表的统计年鉴系列等．")
    para("例如，我们想了解 2014 年全国的交通事故情况，通过查找《中国统计年鉴》可以得到如表 9.1-3 "
         "所示的数据．如果我们关心机动车交通事故逐年变化的情况，那么需要通过查找每年的数据表，并把"
         "它们合并整理．")

    rows = [
        ("机动车", ["180&nbsp;321", "54&nbsp;944", "194&nbsp;887", "103&nbsp;386.0"]),
        ("非机动车", ["14&nbsp;175", "2&nbsp;311", "15&nbsp;737", "2&nbsp;719.4"]),
        ("行人乘车人", ["2&nbsp;242", "1&nbsp;247", "1&nbsp;167", "1&nbsp;403.5"]),
        ("其他", ["74", "21", "91", "34.1"]),
        ("总计", ["196&nbsp;812", "58&nbsp;523", "211&nbsp;882", "107&nbsp;543"]),
    ]
    body = "".join("<tr><th>%s</th>%s</tr>" % (c, "".join("<td>%s</td>" % v for v in vs))
                   for c, vs in rows)
    out.append('<table class="ntab mtx"><caption>表 9.1-3　2014 年全国交通事故情况</caption>'
               '<thead><tr><th>类型</th><th>发生数/起</th><th>死亡人数/人</th>'
               '<th>受伤人数/人</th><th>直接财产损失/万元</th></tr></thead>'
               '<tbody>%s</tbody></table>' % body)

    para("随着信息技术的发展，通过互联网获取数据越来越成为获取二手数据的主要方式．例如，可以从国家"
         "统计局的官方网站查询得到国家统计局公布的各种统计数据．在网络上，也有专门提供数据服务的公司，"
         "它们提供政府部门允许公开的各类数据．")
    para("当然，互联网的最大优势是，人们可以利用它强大的搜索功能，在整个网络上查找所需要的数据．"
         "但从网络上查找的数据，因为数据来历和渠道多样，所以质量会参差不齐，必须根据问题背景知识"
         "“清洗”数据，去伪存真，为进一步的数据分析奠定基础．")

    # ── 练习 ─────────────────────────────────────────────────────────────
    head("练习")
    item(1, "请从国家统计局网站上查找我国水资源及其使用情况的一些数据，根据数据谈谈当前保护水资源的"
            "重要性．")
    item(2, "近视是青少年存在的普遍问题，你能查找相关数据，并利用数据说说近几年我国在防治青少年近视上"
            "取得的成效吗？")

    # ── 习题 9.1 ─────────────────────────────────────────────────────────
    drill("习题 9.1")
    head("复习巩固")
    item(1, "下列情况中哪些适合用全面调查，哪些适合用抽样调查？说明理由．")
    sub("（1）了解某城市居民的食品消费结构；")
    sub("（2）调查一个县各村的粮食播种面积；")
    sub("（3）了解某地区小学生中患沙眼的人数；")
    sub("（4）了解一批玉米种子的发芽率；")
    sub("（5）调查一条河流的水质；")
    sub("（6）某企业想了解其产品在市场的占有率．")
    item(2, "某刊物对其读者进行满意度调查，调查表随刊物送到读者手中，对寄回的调查表进行分析．这是不是"
            "一项抽样调查？样本抽取是不是属于简单随机抽样？为什么？")
    item(3, "中央电视台希望在春节联欢晚会播出后一周内获得该节目的收视率．下面是三名同学为电视台设计"
            "的调查方案．")
    para("同学 A：我把这张《春节联欢晚会收视率调查表》放在互联网上，只要上网登录该网址的人就可以看到"
         "这张表，他们填写的信息可以很快地反馈到我的电脑中．这样，我就可以很快统计出收视率了．")
    para("同学 B：我给我们居民小区的每一个住户发一份是否在除夕晚上看过中央电视台春节联欢晚会的调查表，"
         "只要一两天就可以统计出收视率．")
    para("同学 C：我在一个电话号码本上随机地选出一定数量的手机号码，然后逐个给他们打电话，问一下手机"
         "用户是否收看了中央电视台春节联欢晚会，我不出家门就可以统计出中央电视台春节联欢晚会的收视率．")
    sub("请问：上述三名同学设计的调查方案获得比较准确的收视率的可能性大吗？为什么？")
    item(4, "下列从总体中抽得的样本是否为简单随机样本？")
    sub("（1）总体编号为 1～75，在 0～99 中产生随机整数 " + it("r") + "．若 " + it("r") + "=0 或 "
        + it("r") + ">75，则舍弃，重新抽取．")
    sub("（2）总体编号为 1～75，在 0～99 中产生随机整数 " + it("r") + "，" + it("r") + " 除以 75 "
        "的余数作为抽中的编号．若余数为 0，则抽中 75．")
    sub("（3）总体编号为 6&nbsp;001～6&nbsp;876，在 1～876 范围内产生一个随机整数 " + it("r") + "，把 " + it("r")
        + "+6&nbsp;000 作为抽中的编号．")
    item(5, "一支田径队有男运动员 56 人，女运动员 42 人，按性别进行分层，用分层随机抽样的方法从全体"
            "运动员中抽出一个容量为 28 的样本．如果样本按比例分配，那么男、女运动员应各抽取多少名？")

    head("综合运用")
    item(6, "数据 " + it("x") + "<sub>1</sub>，" + it("x") + "<sub>2</sub>，…，" + it("x")
         + "<sub>" + it("n") + "</sub> 的平均数为 " + ov(it("x")) + "，数据 " + it("y")
         + "<sub>1</sub>，" + it("y") + "<sub>2</sub>，…，" + it("y") + "<sub>" + it("n")
         + "</sub> 的平均数为 " + ov(it("y")) + "，" + it("a") + "，" + it("b") + " 为常数．如果满足 "
         + it("y") + "<sub>1</sub>=" + it("a") + it("x") + "<sub>1</sub>+" + it("b") + "，"
         + it("y") + "<sub>2</sub>=" + it("a") + it("x") + "<sub>2</sub>+" + it("b") + "，…，"
         + it("y") + "<sub>" + it("n") + "</sub>=" + it("a") + it("x") + "<sub>" + it("n")
         + "</sub>+" + it("b") + "，证明 " + ov(it("y")) + "=" + it("a") + ov(it("x")) + "+"
         + it("b") + "．")
    item(7, "已知总体划分为 3 层，通过分层随机抽样，得到各层的样本平均数分别为 " + ov(it("x")) + "，"
         + ov(it("y")) + "，" + ov(it("z")) + "．")
    sub("（1）根据以上信息可以估计总体平均数吗？如果不能，还需要什么条件？写出估计式．")
    sub("（2）如果样本量是按比例分配，第 1，2，3 层的个体数分别为 " + it("L") + "，" + it("M") + "，"
        + it("N") + "，样本量分别为 " + it("l") + "，" + it("m") + "，" + it("n") + "，证明：")
    eq("%s%s + %s%s + %s%s = %s%s + %s%s + %s%s．" % (
        _frac(it("L"), it("L") + "+" + it("M") + "+" + it("N")), ov(it("x")),
        _frac(it("M"), it("L") + "+" + it("M") + "+" + it("N")), ov(it("y")),
        _frac(it("N"), it("L") + "+" + it("M") + "+" + it("N")), ov(it("z")),
        _frac(it("l"), it("l") + "+" + it("m") + "+" + it("n")), ov(it("x")),
        _frac(it("m"), it("l") + "+" + it("m") + "+" + it("n")), ov(it("y")),
        _frac(it("n"), it("l") + "+" + it("m") + "+" + it("n")), ov(it("z"))))
    item(8, "校学生会希望调查学生对本学期学生活动计划的意见．你自愿担任调查员，并打算在学校里抽取 10%"
            "的同学作为样本．")
    sub("（1）怎样安排抽样，可以提高样本的代表性？")
    sub("（2）在调查抽样中你可能遇到哪些问题？")
    sub("（3）这些问题可能会影响什么？")
    sub("（4）你打算怎样解决这些问题？")
    item(9, "一般来说，影响农作物收成的因素有气候、土质、田间管理水平等．如果你是一个农村调查队成员，"
            "要在麦收季节对你所在地区的小麦进行估产调查，你将如何设计调查方案？")

    head("拓广探索")
    item(10, "如果调查目的是要确定被调查者的收入水平，请设计一种提问方法．")
    item(11, "你可能想了解全校同学生活、学习中的一些情况，例如，全校同学比较喜欢哪门课程，每月的零花"
             "钱平均是多少，喜欢看《新闻联播》的同学的比例是多少，每天大约什么时间起床，每天睡眠的平均"
             "时间是多少，等．选一些自己关心的问题，设计一份调查问卷，利用简单随机抽样方法调查你们学校"
             "同学的情况，并解释你得到的结论．")
    item(12, "查询中央电视台最近五年春节联欢晚会的收视率，从中你能发现一些什么信息？查阅一些收视率"
             "调查所用的方法，在分析这些方法的合理性和不足的基础上，请你自行设计一个调查收视率的方案．")

    return [{"kind": "raw", "html": "\n".join(out)}]


def build_sum(ch, a, b, title):
    """章末页：同一套壳、同一副 CSS，一级标题换成「小结」，第二个一级标题是复习参考题。"""
    use_book(book_of(str(ch) + ".0"))
    parts = []
    blocks = _reshape_sum(ch, extract(str(_CUR["path"]), a, b)["blocks"])
    render(blocks, parts)
    chname = CHAPTERS[ch]
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(chname)s %(title)s · 高中数学 人教A版 %(label)s</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中数学</a></b><span>人教 A 版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><span>%(chname)s</span>
<div class="right">%(title)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec">小结</h1>
<div class="sec-meta">%(label)s · %(chname)s · 教材 第 %(a)d–%(b)d 页</div>
%(body)s
<footer class="pilot">内容由教材 PDF 文本层自动抽取（字符级重排 + 上下叠排分式还原 + 三线表还原 + 栏目框按配色识别），
公式以 Unicode 数学符号直接排版，插图按矢量描边裁切后嵌回原位，小节标题词按原页裁图补字。</footer>
</article></div></body></html>""" % dict(title=title, css=CSS, toc=_toc_html(ch + ".sum"),
                                     chname=chname, a=a, b=b, body="\n".join(parts),
                                     label=_CUR["label"])
    dst = OUT / ("math-a-%s-%s-sum.html" % (_CUR["code"], ch))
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
.hero h1{font-size:28px;margin:0&nbsp;0&nbsp;8px;font-weight:600;color:var(--blue)}
.hero h1 em{font-style:normal;font-size:15px;color:var(--sub);font-weight:400;margin-left:10px}
.hero p{margin:0;color:var(--sub);font-size:13.5px;line-height:1.9;max-width:74ch}
.main{max-width:1240px;margin:0 auto;padding:24px 28px 90px}
.bk{background:#fff;border:1px solid var(--line);border-radius:3px;padding:24px 30px 26px;margin-bottom:16px}
.bk h2{font-size:19px;margin:0&nbsp;0&nbsp;4px;font-weight:600}
.bk .bm{font-size:12.5px;color:#a0a0a8;margin-bottom:16px}
.bk .bm i{font-style:normal;color:#c3c3cb;margin:0&nbsp;6px}
.secs{display:grid;grid-template-columns:repeat(auto-fill,minmax(196px,1fr));gap:10px}
.cch{font-size:13px;color:var(--sub);margin:14px 0&nbsp;9px;letter-spacing:.02em}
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
        # 册的章与节一律从 BOOKS 注册表取，不在这一页另写一份清单：
        # 一节做完，这一页自动多一张可点的卡。
        bk = next((x for x in BOOKS if "math-a-" + x["code"] == bid), None)
        if bk:
            for c in bk["chapters"]:
                secs_c = [s for s in bk["sections"] if s[0].split(".")[0] == c]
                if not secs_c:
                    continue
                grp = []
                for sec, a, b, t in secs_c:
                    fn = "math-a-%s-%s.html" % (bk["code"], sec.replace(".", "-"))
                    if (OUT / fn).exists():
                        n_built += 1
                        grp.append('<a href="%s"><span class="n">%s</span>%s</a>' % (fn, sec, t))
                    else:
                        grp.append('<span class="off"><span class="n">%s</span>%s</span>' % (sec, t))
                for sc, _, _, st in bk["summaries"]:   # 章末小结挂在章内所有节之后
                    if sc != c:
                        continue
                    fn2 = "math-a-%s-%s-sum.html" % (bk["code"], c)
                    if (OUT / fn2).exists():
                        grp.append('<a href="%s"><span class="n">◆</span>%s</a>' % (fn2, st))
                cells.append('<div class="cch">%s</div><div class="secs">%s</div>'
                             % (bk["chapters"][c], "".join(grp)))
            if not chname:
                chname = " · ".join(bk["chapters"][c].split(" ", 1)[-1] for c in bk["chapters"]
                                    if any(s[0].split(".")[0] == c for s in bk["sections"]))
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
<div class="right"><a href="chn-index.html">高中语文 →</a> · <a href="../index.html">← 全站</a></div></div></div>
<div class="hero"><h1>高中数学<em>人教 A 版 · 必修 + 选择性必修</em></h1>
<p>按教材册次排。必修第一册 12 节已全部拆完，必修第二册从 6.1 平面向量起逐节推进，一节一页，
正文按教材原页重排；选择性必修三册的 PDF 还没进管线。册次与年级的对应关系见首页「按年级看」。</p></div>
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

        # p61 那两张抛物线（图 2.3-6／2.3-7）的标签「y=x<sup>2</sup>−110x+3&nbsp;000」里，
        # 减号和千分位分隔后的首位数字被 mask 当成「切进来的正文」涂白了，图里读成
        # 「y=x<sup>2</sup> 110x+3&nbsp;000」。这两张是纯矢量图，框里没有正文，整块不涂。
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


# ---------------------------------------------------------------- 3.1
# 3.1 是必修一里「表 + 图 + 分段函数」三样都密的第一个节，自动抽取能过的部分很少：
#   五张表（3.1-1…3.1-5）结构全抽不出来，只剩粘连字；
#   图 3.1-1（AQI）与练习第 2 题（温度走势）根本没被识别成 figure，页面上只有图注；
#   分段函数的大括号被切成 4~7 个互不相接的 item，行序还错（例 3 的（3）（4）、例 8 的 7 行）。
# 所以这一节按原页逐段手写，自动结果只留纯叙述段与已经正确的图。
SUB31 = re.compile(r"(?<![A-Za-z0-9])([ABC])([1-4])(?![0-9])")
_QNO = re.compile(r"^(问题\s*\d+)\s*")


def _T(s):
    """3.1 正文段：只补数集下标（A₁…C₄）。

    不要再 esc/fillify——render() 里已经统一做过，这里再转一次会把 `&lt;` 变成
    `&amp;lt;`，页面上就会出现字面的 `a&lt;b`。
    """
    return SUB31.sub(r"\1<sub>\2</sub>", s)


def _P31(html, cls=""):
    return "<p%s>%s</p>" % (' class="%s"' % cls if cls else "", html)


def _eq31(html, tag=""):
    t = '<span class="tag">%s</span>' % tag if tag else ""
    return '<p class="eq">%s%s</p>' % (html, t)


def _reshape_31(blocks):
    out = []
    figs = {i: b for i, b in enumerate(blocks) if b["kind"] == "figure"}

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def keep(b):
        x = dict(b)
        if x.get("text"):
            x["text"] = _T(x["text"])
        # 「问题 1」「问题 2」在教材上是蓝色小标签，和手写的「问题 3」「问题 4」统一
        m = _QNO.match(x.get("text") or "")
        if m and x["kind"] == "para":
            x["text"] = ('<span class="qno">%s</span>'
                         % m.group(1).replace("问题", "问题 ")) + x["text"][m.end():]
        out.append(x)

    def drop():
        pass

    def frac(a, b):
        return _frac(a, b)

    for i, b in enumerate(blocks):
        k = b["kind"]
        t = b.get("text") or ""

        # 章名由页头承担
        if k == "h1":
            continue

        # ---- p67：复兴号照片是右栏绕排，必须排在「这里，t 和 s……」之前
        if i == 5:
            raw('<div class="figside fit">%s</div>' % fig_html(figs[6]))
            keep(b)
            continue
        if i == 6:
            continue

        # ---- 问题 1 用更精确的语言（① 单独成行）
        if i == 10:
            head, tail = t.split("s=350t．①", 1)
            raw(_P31(_T(head) + " "))
            raw(_eq31("s=350<i>t</i>．", "①"))
            raw(_P31(_T(tail)))
            continue

        # ---- 问题 2 的工资函数（② 单独成行）
        if i == 12:
            head, tail = t.split("w=350d．②", 1)
            raw(_P31(_T(head)))
            raw(_eq31("w=350<i>d</i>．", "②"))
            raw(_P31(_T(tail)))
            continue

        # ---- 问题 3 之后补 AQI 图（图 3.1-1 没被识别成 figure）
        if i == 14:
            raw(_P31('<span class="qno">问题 3</span>图 3.1-1 是某市某日的空气质量指数（Air Quality Index，'
                     '简称 AQI）变化图．如何根据该图确定这一天内任一时刻 <i>t</i> h 的空气质量指数（AQI）'
                     '的值 <i>I</i>？你认为这里的 <i>I</i> 是 <i>t</i> 的函数吗？'))
            raw('<figure class="fig"><img src="%s" alt="图 3.1-1"></figure>'
                % _crop(68, (100, 342, 508, 512), "aqi31.png", pad=3))
            raw('<p class="figcap">图 3.1-1</p>')
            continue

        # ---- 问题 4：恩格尔系数分式被抽成「食总物支支出出金金额额」
        if i == 17:
            raw(_P31('<span class="qno">问题 4</span>国际上常用恩格尔系数 <i>r</i>（<i>r</i>='
                     + frac("食物支出金额", "总支出金额") + "×100%）反映一个地区人民生活质量的高低，"
                     "恩格尔系数越低，生活质量越高．表 3.1-1 是我国城镇居民恩格尔系数变化情况．"))
            continue

        # ---- 表 3.1-1：表题进 caption，正文那行「表 3.1-1 我国…」去掉
        if i == 18:
            raw(_t311())
            continue
        if i == 19:
            continue

        # ---- 「归纳」栏：教材是第四个栏目框，抽取只剩框内一段话
        if i == 22:
            raw('<div class="box sum"><div class="tag">归纳</div>%s</div>' % _P31(_T(t)))
            continue

        # ---- 函数定义：记作 y=f(x) 单独成行
        if i == 28:
            head, tail = t.split("记作y=f（x），x∈A．", 1)
            raw(_P31(_T(head)))
            raw(_eq31("<i>y</i>=<i>f</i>(<i>x</i>)，<i>x</i>∈<i>A</i>．"))
            raw(_P31(_T(tail)))
            continue

        # ---- 值域的枚举跨行被切成 para + item，并回一段
        if i == 30:
            raw(_P31(_T(t + blocks[31]["text"])))
            continue
        if i == 31:
            continue

        # ---- 二次函数值域：分式坏成 {y|y≥(4acb/4a)-²}
        if i == 33:
            f = frac("4ac−b<sup>2</sup>", "4a")
            raw(_P31(
                "二次函数 <i>y</i>=<i>ax</i><sup>2</sup>+<i>bx</i>+<i>c</i>（<i>a</i>≠0）的定义域是 <b>R</b>，"
                "值域是 <i>B</i>．当 <i>a</i>&gt;0 时，<i>B</i>={y|y≥" + f + "}；"
                "当 <i>a</i>&lt;0 时，<i>B</i>={y|y≤" + f + "}．"
                "对应关系 <i>f</i> 把 <b>R</b> 中的任意一个数 <i>x</i>，对应到 <i>B</i> 中唯一确定的数 "
                "<i>ax</i><sup>2</sup>+<i>bx</i>+<i>c</i>（<i>a</i>≠0）．"))
            continue

        # ---- 3.1.1 练习第 1 题（炮弹）：题干跨 item/para 两段，h=130t−5t² 另起一行
        if i == 42:
            raw(_P31("1. 一枚炮弹发射后，经过 26 s 落到地面击中目标．炮弹的射高为 845 m，"
                     "且炮弹距地面的高度 <i>h</i>（单位：m）与时间 <i>t</i>（单位：s）的关系为"))
            raw(_eq31("<i>h</i>=130<i>t</i>−5<i>t</i><sup>2</sup>．", "①"))
            raw(_P31("求①所表示的函数的定义域与值域，并用函数的定义描述这个函数．"))
            continue
        if i == 43:
            continue

        # ---- 练习第 2 题：温度走势图（蓝底折线）同样没被识别成 figure
        if i == 47:
            raw('<figure class="fig"><img src="%s" alt="（第 2 题）"></figure>'
                % _crop(71, (88, 116, 493, 203), "temp31.png", pad=3))
            raw('<p class="figcap">（第 2 题）</p>')
            continue

        # ---- 练习第 3 题：题干里的「（第3题）」移到图注
        if i == 48:
            raw(_P31("3. 集合 <i>A</i>，<i>B</i> 与对应关系 <i>f</i> 如下图所示："))
            raw('<figure class="fig">%s</figure>' % fig_html(figs[49]))
            raw('<p class="figcap">（第 3 题）</p>')
            continue
        if i == 49:
            continue

        # ---- 表 3.1-2 / 3.1-3：右列是数轴图，按行线各切一条
        if i == 59:
            raw(_t312())
            continue
        if i in (60, 61):
            continue
        if i == 64:
            raw(_t313())
            continue
        if i in (65, 66):
            continue

        # ---- 例 2（2）：f(−3) 与 f(2/3) 两个代入各占一行，抽取把分式切成了碎块
        if i == 74:
            raw(_P31(
                "（2）将 −3 与 " + frac("2", "3") + " 代入解析式，有"))
            raw(_eq31("<i>f</i>(−3)=√(−3+3)+" + frac("1", "−3+2") + "=0−1=−1，"))
            raw(_eq31("<i>f</i>(" + frac("2", "3") + ")=√(" + frac("2", "3")
                      + "+3)+" + frac("1", frac("2", "3") + "+2")
                      + "=√" + frac("11", "3") + "+" + frac("3", "8")
                      + "=" + frac("√33", "3") + "+" + frac("3", "8") + "．"))
            continue

        # ---- 例 2（3）：f(a−1) 的分母被咬坏（a1+2）
        if i == 76:
            raw(_P31(
                "<i>f</i>(<i>a</i>)=√(<i>a</i>+3)+" + frac("1", "<i>a</i>+2") + "；"
                "<i>f</i>(<i>a</i>−1)=√(<i>a</i>−1+3)+" + frac("1", "<i>a</i>−1+2")
                + "=√(<i>a</i>+2)+" + frac("1", "<i>a</i>+1") + "．"))
            continue

        # ---- 例 3 的四个选项排成 2×2（教材是两列对齐）
        if i == 81:
            raw(_P31("（1）<i>y</i>=(√<i>x</i>)<sup>2</sup>；　　　　"
                     "（2）<i>u</i>=∛(<i>v</i><sup>3</sup>)；"))
            continue
        if i == 82:
            raw(_P31("（3）<i>y</i>=√(<i>x</i><sup>2</sup>)；　　　　"
                     "（4）<i>m</i>=" + frac("<i>n</i><sup>2</sup>", "<i>n</i>") + "．"))
            continue
        if i == 85:
            raw(_P31("（2）<i>u</i>=∛(<i>v</i><sup>3</sup>)=<i>v</i>（<i>v</i>∈<b>R</b>），"
                     "它与函数 <i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）不仅对应关系相同，"
                     "而且定义域也相同，所以这个函数与函数 <i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）"
                     "是同一个函数．"))
            continue

        # ---- 例 3（3）：分段函数被拆成「{-x，x<0，」「{x，x≥0，」两片，中间夹着正文
        if i == 86:
            raw(_P31("（3）<i>y</i>=√(<i>x</i><sup>2</sup>)=|<i>x</i>|="
                     + _pw(["−<i>x</i>，<i>x</i>&lt;0，", "<i>x</i>，<i>x</i>≥0，"],
                           tail="　它与函数 <i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）")))
            continue
        if i in (87, 88):
            continue
        if i == 89:
            raw(_P31(
                "的定义域都是实数集 <b>R</b>，但是当 <i>x</i>&lt;0 时，它的对应关系与函数 "
                "<i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）不相同．所以这个函数与函数 "
                "<i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）不是同一个函数．"))
            continue

        # ---- 例 3（4）：m=n²/n 的分子指数被甩到分式外面
        if i == 90:
            raw(_P31("（4）<i>m</i>=" + frac("<i>n</i><sup>2</sup>", "<i>n</i>")
                     + "=<i>n</i>（<i>n</i>∈{<i>n</i>|<i>n</i>≠0}），"
                     "它与函数 <i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）"))
            continue
        if i == 91:
            raw(_P31("的对应关系相同但定义域不相同．所以这个函数与函数 "
                     "<i>y</i>=<i>x</i>（<i>x</i>∈<b>R</b>）不是同一个函数．"))
            continue

        # ---- 例 4：解析法那行公式单独居中；列表法的表格手写；旁边的误裁碎图去掉
        if i == 111:
            raw(_P31("用解析法可将函数 <i>y</i>=<i>f</i>(<i>x</i>) 表示为"))
            raw(_eq31("<i>y</i>=5<i>x</i>，<i>x</i>∈{1，2，3，4，5}．"))
            continue
        if i == 113:
            cells = "".join("<td class=\"num\">%d</td>" % v for v in (1, 2, 3, 4, 5))
            vals = "".join("<td class=\"num\">%d</td>" % v for v in (5, 10, 15, 20, 25))
            raw('<table class="ntab mtx"><tr><th class="rh">笔记本数 <i>x</i></th>%s</tr>'
                '<tr><th class="rh">钱数 <i>y</i></th>%s</tr></table>' % (cells, vals))
            continue
        if i in (114, 115):
            continue
        if i == 116:
            raw(_P31("用图象法可将函数 <i>y</i>=<i>f</i>(<i>x</i>) 表示为图 3.1-2．"))
            continue
        if i == 117:
            raw('<figure class="fig">%s</figure>' % fig_html(b))
            continue
        if i == 118:
            raw('<p class="figcap">图 3.1-2</p>')
            continue
        # 教材上「判断图形是不是函数图象」的思考框在图的右栏，版心放不下并排
        if i == 102:
            raw('<p class="side">函数图象既可以是光滑的曲线，也可以是直线、折线、离散的点等．'
                '那么判断一个图形是不是函数图象的依据是什么？</p>')
            continue

        # ---- 例 5：分段被压成一行「y={{-x，x<0，{x，x≥0．」
        if i == 121:
            raw(_P31("解：由绝对值的概念，我们有"))
            raw(_eq31(_pw(["−<i>x</i>，<i>x</i>&lt;0，", "<i>x</i>，<i>x</i>≥0．"], lead="<i>y</i>=")))
            raw(_P31("所以，函数 <i>y</i>=|<i>x</i>| 的图象如图 3.1-3 所示．"))
            continue

        # ---- 分段函数的定义段：教材原句被图里的大括号切断后错切重组
        if i == 124:
            raw(_P31("像例 5 中 " + _pw(["−<i>x</i>，<i>x</i>&lt;0，", "<i>x</i>，<i>x</i>≥0"],
                                       lead="<i>y</i>=")
                     + " 这样的函数称为分段函数．生活中，有很多可以用分段函数描述的实际问题，"
                     "如出租车的计费、个人所得税纳税额等．"))
            continue

        # ---- 例 6（2）：「由中函数取值的情况」缺「图」字
        if i == 135:
            raw(_P31("（2）由图中函数取值的情况，结合函数 <i>M</i>(<i>x</i>) 的定义，"
                     "可得函数 <i>M</i>(<i>x</i>) 的图象（图 3.1-5）．"))
            continue

        # ---- 例 6 的 M(x) 解析式：三行分段
        if i == 138:
            raw(_P31("结合图 3.1-5，得出函数 <i>M</i>(<i>x</i>) 的解析式为"))
            raw(_eq31(_pw(["（<i>x</i>+1）<sup>2</sup>，<i>x</i>≤−1，",
                           "<i>x</i>+1，−1&lt;<i>x</i>≤0，",
                           "（<i>x</i>+1）<sup>2</sup>，<i>x</i>&gt;0．"], lead="<i>M</i>(<i>x</i>)=")))
            continue

        # ---- 3.1.2 练习第 1 题：圆柱图是右栏绕排，必须排在题干之前
        if i == 141:
            raw(_figside(figs[144], "（第 1 题）", fit=True))
            raw(_P31("1. 如图，把直截面半径为 25 cm 的圆柱形木头锯成直截面为矩形的木料，"
                     "如果矩形的一边长为 <i>x</i>（单位：cm），面积为 <i>y</i>（单位：cm<sup>2</sup>），"
                     "把 <i>y</i> 表示为 <i>x</i> 的函数．"))
            continue
        if i == 144:
            continue
        if i == 145:
            raw(_P31("（1）画出函数 <i>f</i>(<i>x</i>)，<i>g</i>(<i>x</i>) 的图象；"))
            continue

        # ---- 表 3.1-4
        if i == 149:
            raw(_t314())
            continue
        if i == 150:
            continue

        # ---- 例 7 的图 3.1-6：图上、图注、旁注按原页顺序（旁注在图右侧，改放图注后）
        if i == 154:
            raw('<figure class="fig">%s</figure>' % fig_html(b))
            raw('<p class="figcap">图 3.1-6</p>')
            raw('<p class="side">为了更容易看出一个同学的学习情况，我们将表示每位同学成绩的函数图象'
                '（离散的点）用虚线连接．</p>')
            continue
        if i in (155, 156):
            continue

        # ---- 例 8 题干：左右栏交叉错切，两个公式与右栏旁注要按原页重排
        if i == 157:
            raw('<div class="example"><p><span class="no">例 8</span>'
                "依法纳税是每个公民应尽的义务，个人取得的所得应依照《中华人民共和国个人所得税法》"
                "向国家缴纳个人所得税（简称个税）．2019 年 1 月 1 日起，个税税额根据应纳税所得额、"
                "税率和速算扣除数确定，计算公式为</p></div>")
            raw(_eq31("个税税额=应纳税所得额×税率−速算扣除数．", "①"))
            raw(_P31("应纳税所得额的计算公式为"))
            raw(_eq31("应纳税所得额=综合所得收入额−基本减除费用−专项扣除−专项附加扣除"
                      "−依法确定的其他扣除．", "②"))
            raw('<p class="side">“综合所得”包括工资、薪金，劳务报酬，稿酬，特许权使用费；'
                '“专项扣除”包括居民个人按照国家规定的范围和标准缴纳的基本养老保险、基本医疗保险、'
                '失业保险等社会保险费和住房公积金等；“专项附加扣除”包括子女教育、继续教育、大病医疗、'
                '住房贷款利息或者住房租金、赡养老人等支出．</p>')
            raw(_P31("其中，“基本减除费用”（免征额）为每年 60&nbsp;000 元．税率与速算扣除数见表 3.1-5．"))
            continue
        if i == 158:
            continue

        # ---- 表 3.1-5
        if i == 159:
            raw(_t315())
            continue

        # ---- 例 8 两小问：右栏旁注「专项扣除、专项附加扣除之外…」被塞进了题干中间
        if i == 160:
            raw(_P31("（1）设全年应纳税所得额为 <i>t</i>，应缴纳个税税额为 <i>y</i>，求 <i>y</i>=<i>f</i>(<i>t</i>)，"
                     "并画出图象；"))
            raw(_P31("（2）小王全年综合所得收入额为 117&nbsp;600 元，假定缴纳的基本养老保险、"
                     "基本医疗保险、失业保险等社会保险费和住房公积金占综合所得收入额的比例分别是 "
                     "8%，2%，1%，9%，专项附加扣除是 9&nbsp;600 元，依法确定其他扣除是 560 元，"
                     "那么他全年应缴纳多少综合所得个税？"))
            raw('<p class="side">专项扣除、专项附加扣除之外，由国务院决定以扣除方式减少纳税的'
                '优惠政策规定的费用．</p>')
            continue

        # ---- 例 8 的分析：教材分「第一步/第二步/第三步」三行
        if i == 161:
            raw(_P31("分析：根据个税产生办法，可按下列步骤计算应缴纳个税税额："))
            raw(_P31("第一步，根据②计算出应纳税所得额 <i>t</i>；", "sub"))
            raw(_P31("第二步，由 <i>t</i> 的值并根据表 3.1-5 得出相应的税率与速算扣除数；", "sub"))
            raw(_P31("第三步，根据①计算出个税税额 <i>y</i> 的值．", "sub"))
            continue

        # ---- 例 8（1）的七行分段：抽取切成 4 片且行序打乱
        if i == 163:
            raw(_P31("解：（1）根据表 3.1-5，可得函数 <i>y</i>=<i>f</i>(<i>t</i>) 的解析式为"))
            raw(_eq31(_pw(["0.03<i>t</i>，0≤<i>t</i>≤36&nbsp;000，",
                           "0.1<i>t</i>−2&nbsp;520，36&nbsp;000&lt;<i>t</i>≤144&nbsp;000，",
                           "0.2<i>t</i>−16&nbsp;920，144&nbsp;000&lt;<i>t</i>≤300&nbsp;000，",
                           "0.25<i>t</i>−31&nbsp;920，300&nbsp;000&lt;<i>t</i>≤420&nbsp;000，",
                           "0.3<i>t</i>−52&nbsp;920，420&nbsp;000&lt;<i>t</i>≤660&nbsp;000，",
                           "0.35<i>t</i>−85&nbsp;920，660&nbsp;000&lt;<i>t</i>≤960&nbsp;000，",
                           "0.45<i>t</i>−181&nbsp;920，<i>t</i>&gt;960&nbsp;000．"],
                           lead="<i>y</i>="), "③"))
            continue
        if i in (164, 165, 166):
            continue

        # ---- 例 8（2）的三行推导：按原页把等号对齐成三行
        if i == 170:
            raw(_P31("（2）根据②，小王全年应纳税所得额为"))
            raw(_eq31('<span class="eqblock">'
                      '<i>t</i>=117&nbsp;600−60&nbsp;000−117&nbsp;600×（8%+2%+1%+9%）−9&nbsp;600−560<br>'
                      '　=0.8×117&nbsp;600−70&nbsp;160<br>'
                      '　=23&nbsp;920．</span>'))
            continue

        # ---- 例 8（2）的第二句要补千分位空格（抽取是连写的 23920）
        if i == 171:
            raw(_P31("将 <i>t</i> 的值代入③，得 <i>y</i>=0.03×23&nbsp;920=717.6．"))
            continue

        # ---- 习题 3.1 的标题要显示成「习题 3.1」
        if i == 184:
            raw('<h2 class="sub">习题 3.1</h2>')
            continue

        # ---- 习题 1：两个分式都被咬坏（x4- / √4x-）
        if i == 187:
            raw(_P31("（1）<i>f</i>(<i>x</i>)=" + frac("3<i>x</i>", "<i>x</i>−4")
                     + "；　　　　（2）<i>f</i>(<i>x</i>)=√(<i>x</i><sup>2</sup>)；"))
            continue
        if i == 188:
            raw(_P31("（3）<i>f</i>(<i>x</i>)=" + frac("6", "<i>x</i><sup>2</sup>−3<i>x</i>+2")
                     + "；　　　　（4）<i>f</i>(<i>x</i>)="
                     + frac("√(4−<i>x</i>)", "<i>x</i>−1") + "．"))
            continue

        # ---- 习题 2（1）（3）：分式与根式都被切开
        if i == 190:
            raw(_P31("（1）<i>f</i>(<i>x</i>)=<i>x</i>−1，<i>g</i>(<i>x</i>)="
                     + frac("<i>x</i><sup>2</sup>", "<i>x</i>") + "−1；"))
            continue
        if i == 192:
            continue
        if i == 193:
            raw(_P31("（3）<i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup>，<i>g</i>(<i>x</i>)=∛(<i>x</i><sup>6</sup>)．"))
            continue

        # ---- 习题 5：分母被咬成 x6-
        if i == 198:
            raw(_P31("5. 已知函数 <i>f</i>(<i>x</i>)=" + frac("<i>x</i>+2", "<i>x</i>−6") + "，"))
            continue

        # ---- 习题 7：分段函数被拆成三段、并且和（2）交错
        if i == 203:
            raw(_P31("7. 画出下列函数的图象："))
            raw(_P31("（1）<i>f</i>(<i>x</i>)="
                     + _pw(["0，<i>x</i>≤0，", "1，<i>x</i>&gt;0；"])))
            continue
        if i in (204, 205):
            continue

        # ---- 习题 8：矩形图是右栏绕排，必须排在题干之前
        if i == 207:
            raw(_figside(figs[209], "（第 8 题）", fit=True))
            raw(_P31("8. 如图，矩形的面积为 10．如果矩形的长为 <i>x</i>，宽为 <i>y</i>，"
                     "对角线为 <i>d</i>，周长为 <i>l</i>，那么你能获得关于这些量的哪些函数？"))
            continue
        if i == 209:
            continue

        # ---- 习题 9：题干跨两段，中间夹着第 8 题的图注
        if i == 208:
            raw(_P31("9. 一个圆柱形容器的底部直径是 <i>d</i> cm，高是 <i>h</i> cm．"
                     "现在向容器内每秒注入某种溶液 <i>v</i> cm<sup>3</sup>．"
                     "求容器内溶液的高度 <i>x</i>（单位：cm）关于"))
            continue
        if i == 210:
            raw(_P31("注入溶液的时间 <i>t</i>（单位：s）的函数解析式，并写出函数的定义域和值域．"))
            continue

        # ---- 习题 11：坐标轴标签被抽成「-5O26p」，图注错位
        if i == 216:
            raw('<figure class="fig">%s</figure>' % fig_html(figs[217]))
            raw('<p class="figcap">（第 11 题）</p>')
            continue
        if i == 217:
            continue
        if i == 218:
            continue
        if i == 215:
            raw('<p class="side">图中，曲线 <i>l</i> 与直线 <i>m</i> 无限接近，但永不相交．</p>')
            continue

        # ---- 习题 14：y=½ax² 被抽成 y=2·(1/a)x²
        if i == 223:
            raw(_P31("14. 构建一个问题情境，使其中的变量关系能用解析式 "
                     "<i>y</i>=" + frac("1", "2") + "<i>ax</i><sup>2</sup>（<i>a</i>&gt;0）来描述．"))
            continue

        # ---- 习题 16：方程①与两小问被压进同一个 item
        if i == 230:
            raw(_P31("16. 给定数集 <i>A</i>=<b>R</b>，<i>B</i>=（−∞，0］，方程"))
            raw(_eq31("<i>u</i><sup>2</sup>+2<i>v</i>=0．", "①"))
            raw(_P31("（1）任给 <i>u</i>∈<i>A</i>，对应关系 <i>f</i> 使方程①的解 <i>v</i> 与 <i>u</i> 对应，"
                     "判断 <i>v</i>=<i>f</i>(<i>u</i>) 是否为函数；"))
            continue

        keep(b)

    # 文本层把「350 km/h」的斜线吃掉了（问题 1 与思考框里各一处），统一补回
    for b in out:
        for cell in [b] + list(b.get("inner") or []):
            if cell.get("text"):
                cell["text"] = re.sub(r"(\d+)\s*km\s*/?\s*h", r"\1 km/h", cell["text"])
                # 量词与单位之间补空格（教材是「350 km」「845 m」），多字母单位才补
                cell["text"] = re.sub(r"(\d)(km|cm|kg|h)", r"\1 \2", cell["text"])
        # 手写段里的 <i>/<b> 全去掉：抽取出来的正文本来就没有斜体，
        # 只给个别变量加斜体反而让同一行里中英混排看着割裂
        if b.get("html"):
            h = b["html"].replace("<i>", "").replace("</i>", "")
            b["html"] = h.replace("<b>", "").replace("</b>", "")
    return out


def _T32(s):
    """3.2 正文：补下标（x1→x₁、V2→V₂），并把「x<sup>2</sup>1」这种上下标颠倒的恢复。"""
    s = re.sub(r"<sup>2</sup>([12])", r"<sub>\1</sub><sup>2</sup>", s)
    return re.sub(r"([xyVp])([012])(?![0-9])", r"\1<sub>\2</sub>", s)


def _tab32(cap, rows):
    """表 3.2-1 / 3.2-2：首列是行头（浅蓝）、首行是列头（浅蓝），中间九列对应表。"""
    h = ['<table class="ntab mtx t32"><caption>%s</caption>' % cap]
    for name, cells in rows:
        h.append("<tr><th>%s</th>%s</tr>"
                 % (name, "".join("<td>%s</td>" % c for c in cells)))
    h.append("</table>")
    return "".join(h)


def _reshape_32(blocks):
    """3.2 函数的基本性质（书内页 83–94）：整节手写整形。

    这一节抽取坏得比较整齐，但坏得很密，按原页逐块重排：
    - 三处并排图（3.2-1 三幅、3.2-6/3.2-7/3.2-8 各两幅）原 bbox 互相压边，按原页矩形各自裁，
      走 .figrow 等高并排；教材的「（1）（2）」单独一行、图注再一行。
    - 表 3.2-1 / 3.2-2 是「首行首列都是表头」的 3×9 对应表，抽取只剩碎片，按原页重写
      （表 3.2-2 的数值格在教材上本来就是空的，留空让学生填）。
    - 例 1/2/3/5 的推导是「所以／于是／即 ＋同一行居中公式」，走 .eqr；
      例 4 的烟花照是右栏绕排（.figside.ph），必须排在题干之前。
    - p94 下半页起是独立栏目「信息技术应用·用计算机绘制函数图象」，不属本节正文，整段截断。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def side(h):
        raw('<p class="side">%s</p>' % h)

    def eqc(h):
        raw('<p class="eq">%s</p>' % h)

    def eqr(lbl, h):
        raw('<p class="eqr"><span class="lbl">%s</span>'
            '<span class="rhs">%s</span></p>' % (lbl, h))

    def ex(n, stem):
        raw('<div class="example"><p><span class="no">例 %s</span>'
            '<span class="stem">%s</span></p></div>' % (n, stem))

    def sol(h):
        raw('<p class="sol"><span class="lead">解：</span>%s</p>' % h)

    def prf(h):
        raw('<p class="sol"><span class="lead">证明：</span>%s</p>' % h)

    def fig1(src, cap="", sub=None):
        raw('<figure class="fig"><img src="%s" alt=""></figure>' % src)
        if sub:
            raw('<p class="subrow">%s</p>' % "".join("<span>%s</span>" % x for x in sub))
        if cap:
            raw('<p class="figcap">%s</p>' % cap)

    def figrow(srcs, cap="", sub=None):
        raw('<div class="figrow">%s</div>'
            % "".join('<figure><img src="%s" alt=""></figure>' % s for s in srcs))
        if sub:
            raw('<p class="subrow">%s</p>' % "".join("<span>%s</span>" % x for x in sub))
        if cap:
            raw('<p class="figcap">%s</p>' % cap)

    def picw(page, rect, name, pad=2):
        """裁图后把栏目框底色刷白：图 3.2-8 / 3.2-9 原在绿框、米黄框里，图要放框外。"""
        src = _crop(page, rect, name, pad=pad)
        from PIL import Image

        f = OUT / "img" / name
        im = Image.open(f).convert("RGB")
        w, h = im.size
        px = im.load()
        for y in range(h):
            for x in range(w):
                r, g, bb = px[x, y]
                # 「亮色但不是纯白」就是栏目框底色（米黄 / 浅绿都落在这个区间），
                # 曲线是品红、坐标轴是黑或灰蓝，都不满足 g>140 且 b>120，不会被误刷
                if r > 150 and g > 140 and bb > 120 and bb < 252:
                    px[x, y] = (255, 255, 255)
        im.save(f)
        return src

    F5 = "<i>f</i>(<i>x</i>)=" + _frac("2", "<i>x</i>−1")

    for i, b in enumerate(blocks):
        k = b["kind"]
        t = b.get("text") or ""

        if k == "h1":
            continue
        # p94 下半页的「信息技术应用」是独立栏目，本节到此为止
        if k == "h2" and "用计算机" in t:
            break

        # ---- p83：图 3.2-2 的右栏旁注被抽到了全页最前
        if i == 0:
            continue

        # ---- p83 那个空的蓝框 figure：剥掉正文后只剩一个矢量空框，丢掉
        if i == 4:
            continue

        # ---- 引言：教材左边是「变化中的不变性……」的蓝框旁注，正文被它切碎
        if i in (2, 3):
            if i == 2:
                side("变化中的不变性就是性质，变化中的规律性也是性质．")
                para("前面学习了函数的定义和表示法，知道函数 <i>y</i>=<i>f</i>(<i>x</i>)"
                     "（<i>x</i>∈<i>A</i>）描述了客观世界中变量之间的一种对应关系．这样，"
                     "我们就可以通过研究函数的变化规律来把握客观世界中事物的变化规律．"
                     "因此，研究函数的性质，如随着自变量的增大函数值是增大还是减小，"
                     "有没有最大值或最小值，函数图象有什么特征等，是认识客观规律的重要方法．")
            continue

        # ---- 图 3.2-1：三幅并排，原 bbox 互相压边 6pt，按原页矩形各自裁
        if i == 6:
            figrow([_crop(83, (92, 338, 207, 473), "f321a.png", pad=2),
                    _crop(83, (215, 338, 349, 473), "f321b.png", pad=2),
                    _crop(83, (353, 338, 497, 473), "f321c.png", pad=2)],
                   cap="图 3.2-1")
            continue
        if i in (7, 8):
            continue

        # ---- 3.2.1 的小节标题：标题字是方正书版，只能按原页裁（原 bbox 右端切掉「值」）
        if i == 9:
            raw('<h2 class="sub"><img class="h2img" src="%s" alt="3.2.1"></h2>'
                % _crop(83, (48, 490, 264, 534), "h2-321.png", pad=3))
            continue

        if i == 10:
            continue

        # ---- p83 下半：二次函数单调性的符号化描述（x²1 上下标颠倒）
        if i == 13:
            para("画出它的图象（如图 3.2-2），可以看到：")
            para("图象在 <i>y</i> 轴左侧部分从左到右是下降的，也就是说，当 <i>x</i>≤0 时，"
                 "<i>y</i> 随 <i>x</i> 的增大而减小．用符号语言描述，就是任意取 "
                 "<i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈（−∞，0］，得到 "
                 "<i>f</i>(<i>x</i><sub>1</sub>)=<i>x</i><sub>1</sub><sup>2</sup>，"
                 "<i>f</i>(<i>x</i><sub>2</sub>)=<i>x</i><sub>2</sub><sup>2</sup>，"
                 "那么当 <i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub> 时，有 "
                 "<i>f</i>(<i>x</i><sub>1</sub>)&gt;<i>f</i>(<i>x</i><sub>2</sub>)．"
                 "这时我们就说函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup> "
                 "在区间（−∞，0］上是单调递减的．")
            continue
        if i == 14:
            fig1(_crop(83, (382, 526, 507, 662), "f322.png", pad=3), cap="图 3.2-2")
            side("你能说明为什么 <i>f</i>(<i>x</i><sub>1</sub>)&gt;"
                 "<i>f</i>(<i>x</i><sub>2</sub>) 吗？")
            continue
        if i == 15:
            continue
        if i == 17:
            side("你能说明为什么 <i>f</i>(<i>x</i><sub>1</sub>)&lt;"
                 "<i>f</i>(<i>x</i><sub>2</sub>) 吗？")
            continue

        if i == 20:
            para("特别地，当函数 <i>f</i>(<i>x</i>) 在它的定义域上单调递增时，"
                 "我们就称它是增函数（increasing function）．")
            continue

        # ---- 图 3.2-3：教材是（1）（2）两幅并排 + 各自下方标号 + 居中图注
        if i == 21:
            fig1(_crop(84, (145, 311, 460, 428), "f323.png", pad=3),
                 sub=["（1）", "（2）"], cap="图 3.2-3")
            continue
        if i in (22, 23):
            continue

        if i == 25:
            para("特别地，当函数 <i>f</i>(<i>x</i>) 在它的定义域上单调递减时，"
                 "我们就称它是减函数（decreasing function）．")
            continue

        # ---- 例 1：解里的 ① ② 各带一条居中式、一条「即」式
        if i == 28:
            ex("1", "根据定义，研究函数 <i>f</i>(<i>x</i>)=<i>kx</i>+<i>b</i>（<i>k</i>≠0）"
                    "的单调性．")
            continue
        if i == 29:
            para("分析：根据函数单调性的定义，需要考察当 "
                 "<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub> 时，"
                 "<i>f</i>(<i>x</i><sub>1</sub>)&lt;<i>f</i>(<i>x</i><sub>2</sub>) 还是 "
                 "<i>f</i>(<i>x</i><sub>1</sub>)&gt;<i>f</i>(<i>x</i><sub>2</sub>)．"
                 "根据实数大小关系的基本事实，只要考察 "
                 "<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>) 与 0 "
                 "的大小关系．")
            continue
        if i == 30:
            sol("函数 <i>f</i>(<i>x</i>)=<i>kx</i>+<i>b</i>（<i>k</i>≠0）的定义域是 <b>R</b>．"
                "∀<i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈<b>R</b>，且 "
                "<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，则")
            eqc("<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)"
                "=（<i>kx</i><sub>1</sub>+<i>b</i>）−（<i>kx</i><sub>2</sub>+<i>b</i>）<br>"
                "　　=<i>k</i>（<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>）．")
            para("由 <i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，得 "
                 "<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>&lt;0．所以")
            para("①当 <i>k</i>&gt;0 时，<i>k</i>（<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>）"
                 "&lt;0．于是")
            eqc("<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)&lt;0，")
            eqr("即", "<i>f</i>(<i>x</i><sub>1</sub>)&lt;<i>f</i>(<i>x</i><sub>2</sub>)．")
            para("这时，<i>f</i>(<i>x</i>)=<i>kx</i>+<i>b</i> 是增函数．")
            para("②当 <i>k</i>&lt;0 时，<i>k</i>（<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>）"
                 "&gt;0．于是")
            eqc("<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)&gt;0，")
            eqr("即", "<i>f</i>(<i>x</i><sub>1</sub>)&gt;<i>f</i>(<i>x</i><sub>2</sub>)．")
            para("这时，<i>f</i>(<i>x</i>)=<i>kx</i>+<i>b</i> 是减函数．")
            side("在初中，我们利用函数图象得到了上述结论，这里用严格的推理运算得到了函数 "
                 "<i>f</i>(<i>x</i>)=<i>kx</i>+<i>b</i> 的单调性．")
            continue
        if i in (31, 32, 33, 34, 35, 36):
            continue

        # ---- 例 2：玻意耳定律；证明里两条分式相等
        if i == 37:
            ex("2", "物理学中的玻意耳定律 <i>p</i>=" + _frac("<i>k</i>", "<i>V</i>")
               + "（<i>k</i> 为正常数）告诉我们，对于一定质量的气体，当其温度不变时，"
               "体积 <i>V</i> 减小，压强 <i>p</i> 将增大．试对此用函数的单调性证明．")
            continue
        if i == 38:
            para("分析：根据题意，只要证明函数 <i>p</i>="
                 + _frac("<i>k</i>", "<i>V</i>")
                 + "（<i>V</i>∈（0，+∞））是减函数即可．")
            continue
        if i == 39:
            prf("∀<i>V</i><sub>1</sub>，<i>V</i><sub>2</sub>∈（0，+∞），且 "
                "<i>V</i><sub>1</sub>&lt;<i>V</i><sub>2</sub>，则")
            eqc("<i>p</i><sub>1</sub>−<i>p</i><sub>2</sub>="
                + _frac("<i>k</i>", "<i>V</i><sub>1</sub>") + "−"
                + _frac("<i>k</i>", "<i>V</i><sub>2</sub>") + "=<i>k</i>"
                + _frac("<i>V</i><sub>2</sub>−<i>V</i><sub>1</sub>",
                        "<i>V</i><sub>1</sub><i>V</i><sub>2</sub>") + "．")
            para("由 <i>V</i><sub>1</sub>，<i>V</i><sub>2</sub>∈（0，+∞），得 "
                 "<i>V</i><sub>1</sub><i>V</i><sub>2</sub>&gt;0；")
            para("由 <i>V</i><sub>1</sub>&lt;<i>V</i><sub>2</sub>，得 "
                 "<i>V</i><sub>2</sub>−<i>V</i><sub>1</sub>&gt;0．")
            para("又 <i>k</i>&gt;0，于是")
            eqc("<i>p</i><sub>1</sub>−<i>p</i><sub>2</sub>&gt;0，")
            eqr("即", "<i>p</i><sub>1</sub>&gt;<i>p</i><sub>2</sub>．")
            para("所以，根据函数单调性的定义，函数 <i>p</i>="
                 + _frac("<i>k</i>", "<i>V</i>")
                 + "，<i>V</i>∈（0，+∞）是减函数．也就是说，当体积 <i>V</i> 减小时，"
                 "压强 <i>p</i> 将增大．")
            continue
        if i in (40, 41, 42, 43, 44, 45, 46):
            continue

        # ---- 例 3：y=x+1/x 在(1,+∞)上单调递增；两行等号对齐的长推导
        if i == 47:
            ex("3", "根据定义证明函数 <i>y</i>=<i>x</i>+" + _frac("1", "<i>x</i>")
               + " 在区间（1，+∞）上单调递增．")
            continue
        if i == 48:
            prf("∀<i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈（1，+∞），且 "
                "<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，有")
            eqc("<i>y</i><sub>1</sub>−<i>y</i><sub>2</sub>=（<i>x</i><sub>1</sub>+"
                + _frac("1", "<i>x</i><sub>1</sub>") + "）−（<i>x</i><sub>2</sub>+"
                + _frac("1", "<i>x</i><sub>2</sub>") + "）=（<i>x</i><sub>1</sub>−"
                "<i>x</i><sub>2</sub>）+（" + _frac("1", "<i>x</i><sub>1</sub>") + "−"
                + _frac("1", "<i>x</i><sub>2</sub>") + "）<br>"
                "　　=（<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>）+"
                + _frac("<i>x</i><sub>2</sub>−<i>x</i><sub>1</sub>",
                        "<i>x</i><sub>1</sub><i>x</i><sub>2</sub>") + "="
                + _frac("<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>",
                        "<i>x</i><sub>1</sub><i>x</i><sub>2</sub>")
                + "（<i>x</i><sub>1</sub><i>x</i><sub>2</sub>−1）．")
            para("由 <i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈（1，+∞），得 "
                 "<i>x</i><sub>1</sub>&gt;1，<i>x</i><sub>2</sub>&gt;1．")
            eqr("所以", "<i>x</i><sub>1</sub><i>x</i><sub>2</sub>&gt;1，"
                       "<i>x</i><sub>1</sub><i>x</i><sub>2</sub>−1&gt;0．")
            para("又由 <i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，得 "
                 "<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>&lt;0．")
            eqr("于是", _frac("<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>",
                              "<i>x</i><sub>1</sub><i>x</i><sub>2</sub>")
                     + "（<i>x</i><sub>1</sub><i>x</i><sub>2</sub>−1）&lt;0，")
            eqr("即", "<i>y</i><sub>1</sub>&lt;<i>y</i><sub>2</sub>．")
            para("所以，函数 <i>y</i>=<i>x</i>+" + _frac("1", "<i>x</i>")
                 + " 在区间（1，+∞）上单调递增．")
            continue
        if i in (49, 50, 51, 52):
            continue

        # ---- 练习 1 的图与「（第 1 题）」图注错位
        if i == 55:
            fig1(_crop(86, (238, 395, 370, 506), "p86q1.png", pad=3))
            continue
        if i == 56:
            raw('<p class="figcap">（第 1 题）</p>')
            continue
        if i == 57:
            side("通过观察图象，先对函数是否具有某种性质做出猜想，然后通过逻辑推理，"
                 "证明这种猜想的正确性，是研究函数性质的一种常用方法．")
            continue
        if i == 60:
            item("4. 画出反比例函数 <i>y</i>=" + _frac("<i>k</i>", "<i>x</i>")
                 + " 的图象．")
            continue

        # ---- 例 4：烟花照片右栏绕排，必须排在题干之前；题干要绕排就不能 clear:right
        if i == 70:
            raw('<div class="figside ph"><figure class="fig"><img src="%s" alt="">'
                '</figure></div>' % _crop(87, (415, 316, 530, 463), "firework.png", pad=2))
            raw('<div class="example ph"><p><span class="no">例 4</span>'
                '<span class="stem">“菊花”烟花是最壮观的烟花之一．制造时一般是期望在它'
                '达到最高点时爆裂．如果烟花距地面的高度 <i>h</i>（单位：m）与时间 '
                '<i>t</i>（单位：s）之间的关系为 <i>h</i>(<i>t</i>)=−4.9<i>t</i><sup>2</sup>'
                '+14.7<i>t</i>+18，那么烟花冲出后什么时候是它爆裂的最佳时刻？'
                '这时距地面的高度是多少（精确到 1 m）？</span></p></div>')
            continue
        if i == 71:
            sol("画出函数 <i>h</i>(<i>t</i>)=−4.9<i>t</i><sup>2</sup>+14.7<i>t</i>+18 "
                "的图象（图 3.2-4）．显然，函数图象的顶点就是烟花上升的最高点，"
                "顶点的横坐标就是烟花爆裂的最佳时刻，纵坐标就是这时距地面的高度．")
            continue
        if i == 73:
            fig1(_crop(87, (140, 476, 280, 600), "f324.png", pad=3), cap="图 3.2-4")
            continue
        if i in (72, 75):
            continue
        if i == 74:
            side("烟花设计者就是按照这些数据设定引火线的长度，以达到施放烟花的最佳效果．")
            continue
        if i == 76:
            para("由二次函数的知识，对于函数 <i>h</i>(<i>t</i>)=−4.9<i>t</i><sup>2</sup>"
                 "+14.7<i>t</i>+18，我们有：")
            eqc("当 <i>t</i>=" + _frac("14.7", "2×（−4.9）") + "=1.5 时，函数有最大值")
            eqc("<i>h</i>=" + _frac("4×（−4.9）×18−14.7<sup>2</sup>", "4×（−4.9）")
                + "≈29．")
            para("于是，烟花冲出后 1.5 s 是它爆裂的最佳时刻，这时距地面的高度约为 29 m．")
            continue
        if i == 77:
            continue

        # ---- 例 5：分母被咬成「x1-」，四行推导全坏
        if i == 78:
            ex("5", "已知函数 " + F5 + "（<i>x</i>∈［2，6］），求函数的最大值和最小值．")
            continue
        if i == 79:
            para("分析：由函数 " + F5 + "（<i>x</i>∈［2，6］）的图象（图 3.2-5）可知，"
                 "函数 " + F5 + " 在区间［2，6］上单调递减．所以，函数 " + F5
                 + " 在区间［2，6］的两个端点上分别取得最大值和最小值．")
            continue
        if i == 80:
            fig1(_crop(88, (405, 80, 540, 200), "f325.png", pad=3), cap="图 3.2-5")
            continue
        if i == 81:
            continue
        if i == 82:
            sol("∀<i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈［2，6］，且 "
                "<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，则")
            eqc("<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)="
                + _frac("2", "<i>x</i><sub>1</sub>−1") + "−"
                + _frac("2", "<i>x</i><sub>2</sub>−1") + "<br>"
                "　　=" + _frac("2［（<i>x</i><sub>2</sub>−1）−（<i>x</i><sub>1</sub>−1）］",
                                "（<i>x</i><sub>1</sub>−1）（<i>x</i><sub>2</sub>−1）") + "<br>"
                "　　=" + _frac("2（<i>x</i><sub>2</sub>−<i>x</i><sub>1</sub>）",
                                "（<i>x</i><sub>1</sub>−1）（<i>x</i><sub>2</sub>−1）") + "．")
            para("由 2≤<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>≤6，得 "
                 "<i>x</i><sub>2</sub>−<i>x</i><sub>1</sub>&gt;0，"
                 "（<i>x</i><sub>1</sub>−1）（<i>x</i><sub>2</sub>−1）&gt;0，")
            eqr("于是", "<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)&gt;0，")
            eqr("即", "<i>f</i>(<i>x</i><sub>1</sub>)&gt;<i>f</i>(<i>x</i><sub>2</sub>)．")
            para("所以，函数 " + F5 + " 在区间［2，6］上单调递减．")
            para("因此，函数 " + F5 + " 在区间［2，6］的两个端点上分别取得最大值与最小值．"
                 "在 <i>x</i>=2 时取得最大值，最大值是 2；在 <i>x</i>=6 时取得最小值，"
                 "最小值是 0.4．")
            continue
        if i in (83, 84, 85):
            continue

        # ---- p92 起：3.2.2 的小节标题同 3.2.1，按原页裁（字是方正书版，text 层取不到）
        if i == 92:
            raw('<h2 class="sub"><img class="h2img" src="%s" alt="3.2.2"></h2>'
                % _crop(89, (48, 50, 262, 94), "h2-322.png", pad=3))
            continue

        # ---- 3.2.2 起：偶函数定义与表 3.2-1
        if i == 91:
            continue    # 该旁注归到 p89 末，见 i == 102
        if i == 94:
            para("画出并观察函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup> 和 "
                 "<i>g</i>(<i>x</i>)=2−|<i>x</i>| 的图象（图 3.2-6），"
                 "你能发现这两个函数图象有什么共同特征吗？")
            continue
        if i == 95:
            figrow([_crop(89, (125, 184, 242, 333), "f326a.png", pad=3),
                    _crop(89, (347, 184, 464, 333), "f326b.png", pad=3)], cap="图 3.2-6")
            continue
        if i == 96:
            continue
        if i == 97:
            para("可以发现，这两个函数的图象都关于 <i>y</i> 轴对称．")
            continue
        if i == 100:
            continue
        if i == 101:
            raw(_tab32("表 3.2-1", [
                ("<i>x</i>", ["⋯", "−3", "−2", "−1", "0", "1", "2", "3", "⋯"]),
                ("<i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup>",
                 ["⋯", "9", "4", "1", "0", "1", "4", "9", "⋯"]),
                ("<i>g</i>(<i>x</i>)=2−|<i>x</i>|",
                 ["⋯", "−1", "0", "1", "2", "1", "0", "−1", "⋯"])]))
            continue
        if i == 102:
            para("可以发现，当自变量取一对相反数时，相应的两个函数值相等．")
            para("例如，对于函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup>，有")
            eqc("<i>f</i>(−3)=9=<i>f</i>(3)；")
            eqc("<i>f</i>(−2)=4=<i>f</i>(2)；")
            eqc("<i>f</i>(−1)=1=<i>f</i>(1)．")
            para("实际上，∀<i>x</i>∈<b>R</b>，都有 "
                 "<i>f</i>(−<i>x</i>)=(−<i>x</i>)<sup>2</sup>=<i>x</i><sup>2</sup>="
                 "<i>f</i>(<i>x</i>)，这时称函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup> "
                 "为偶函数．")
            side("请你仿照这个过程，说明函数 <i>g</i>(<i>x</i>)=2−|<i>x</i>| 也是偶函数．")
            continue

        # ---- p90：偶函数两例的图（右栏那幅是（2），抽取把它排在了（1）前面）
        if i == 104:
            para("例如，函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup>+1，"
                 "<i>g</i>(<i>x</i>)=" + _frac("2", "<i>x</i><sup>2</sup>+1")
                 + " 都是偶函数，它们的图象分别如图 3.2-7（1）（2）所示．")
            continue
        if i == 105:
            figrow([_crop(90, (139, 141, 262, 276), "f327a.png", pad=3),
                    _crop(90, (327, 141, 469, 276), "f327b.png", pad=3)],
                   sub=["（1）", "（2）"], cap="图 3.2-7")
            continue
        if i in (106, 107):
            continue
        if i == 108:
            raw('<div class="box explore"><div class="tag">探究</div><p>'
                '观察函数 <i>f</i>(<i>x</i>)=<i>x</i> 和 <i>g</i>(<i>x</i>)='
                + _frac("1", "<i>x</i>")
                + " 的图象（图 3.2-8），你能发现这两个函数图象有什么共同特征吗？"
                "你能用符号语言精确地描述这一特征吗？</p></div>")
            figrow([picw(90, (144, 412, 272, 532), "f328a.png", pad=2),
                    picw(90, (332, 412, 466, 532), "f328b.png", pad=2)], cap="图 3.2-8")
            continue
        if i == 110:
            continue
        if i == 111:
            raw(_tab32("表 3.2-2", [
                ("<i>x</i>", ["⋯", "", "", "", "", "", "", "", "⋯"]),
                ("<i>f</i>(<i>x</i>)=<i>x</i>", ["⋯", "", "", "", "", "", "", "", "⋯"]),
                ("<i>g</i>(<i>x</i>)=" + _frac("1", "<i>x</i>"),
                 ["⋯", "", "", "", "", "", "", "", "⋯"])]))
            continue

        # ---- p91：奇函数
        if i == 113:
            para("例如，对于函数 <i>f</i>(<i>x</i>)=<i>x</i>，有")
            eqc("<i>f</i>(−3)=−3=−<i>f</i>(3)；")
            eqc("<i>f</i>(−2)=−2=−<i>f</i>(2)；")
            eqc("<i>f</i>(−1)=−1=−<i>f</i>(1)．")
            para("实际上，∀<i>x</i>∈<b>R</b>，都有 "
                 "<i>f</i>(−<i>x</i>)=−<i>x</i>=−<i>f</i>(<i>x</i>)．"
                 "这时称函数 <i>f</i>(<i>x</i>)=<i>x</i> 为奇函数．")
            side("请你仿照这个过程，说明函数 <i>g</i>(<i>x</i>)="
                 + _frac("1", "<i>x</i>") + " 也是奇函数．")
            continue
        if i in (114, 115):
            continue
        if i == 116:
            para("一般地，设函数 <i>f</i>(<i>x</i>) 的定义域为 <i>D</i>，如果∀<i>x</i>∈"
                 "<i>D</i>，都有 −<i>x</i>∈<i>D</i>，且 <i>f</i>(−<i>x</i>)="
                 "−<i>f</i>(<i>x</i>)，那么函数 <i>f</i>(<i>x</i>) 就叫做奇函数"
                 "（odd function）．")
            continue

        # ---- 例 6：四小问 + 四段「定义域→f(-x)→结论」
        if i == 117:
            ex("6", "判断下列函数的奇偶性：")
            item("（1）<i>f</i>(<i>x</i>)=<i>x</i><sup>4</sup>；　　　　"
                 "（2）<i>f</i>(<i>x</i>)=<i>x</i><sup>5</sup>；")
            item("（3）<i>f</i>(<i>x</i>)=<i>x</i>+" + _frac("1", "<i>x</i>")
                 + "；　　　（4）<i>f</i>(<i>x</i>)="
                 + _frac("1", "<i>x</i><sup>2</sup>") + "．")
            side("奇偶性是函数在它的定义域上的整体性质，所以判断函数的奇偶性应先明确"
                 "它的定义域．")
            continue
        if i in (118, 119, 120):
            continue
        if i == 121:
            sol("（1）函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>4</sup> 的定义域为 <b>R</b>．")
            para("因为∀<i>x</i>∈<b>R</b>，都有 −<i>x</i>∈<b>R</b>，且")
            eqc("<i>f</i>(−<i>x</i>)=(−<i>x</i>)<sup>4</sup>=<i>x</i><sup>4</sup>="
                "<i>f</i>(<i>x</i>)，")
            para("所以，函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>4</sup> 为偶函数．")
            continue
        if i == 123:
            item("（2）函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>5</sup> 的定义域为 <b>R</b>．")
            para("因为∀<i>x</i>∈<b>R</b>，都有 −<i>x</i>∈<b>R</b>，且")
            eqc("<i>f</i>(−<i>x</i>)=(−<i>x</i>)<sup>5</sup>=−<i>x</i><sup>5</sup>="
                "−<i>f</i>(<i>x</i>)，")
            para("所以，函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>5</sup> 为奇函数．")
            continue
        if i == 125:
            item("（3）函数 <i>f</i>(<i>x</i>)=<i>x</i>+" + _frac("1", "<i>x</i>")
                 + " 的定义域为｛<i>x</i>|<i>x</i>≠0｝．")
            para("因为∀<i>x</i>∈｛<i>x</i>|<i>x</i>≠0｝，都有 −<i>x</i>∈"
                 "｛<i>x</i>|<i>x</i>≠0｝，且")
            eqc("<i>f</i>(−<i>x</i>)=−<i>x</i>+" + _frac("1", "−<i>x</i>")
                + "=−（<i>x</i>+" + _frac("1", "<i>x</i>") + "）=−<i>f</i>(<i>x</i>)，")
            para("所以，函数 <i>f</i>(<i>x</i>)=<i>x</i>+" + _frac("1", "<i>x</i>")
                 + " 为奇函数．")
            continue
        if i == 127:
            item("（4）函数 <i>f</i>(<i>x</i>)=" + _frac("1", "<i>x</i><sup>2</sup>")
                 + " 的定义域为｛<i>x</i>|<i>x</i>≠0｝．")
            para("因为∀<i>x</i>∈｛<i>x</i>|<i>x</i>≠0｝，都有 −<i>x</i>∈"
                 "｛<i>x</i>|<i>x</i>≠0｝，且")
            eqc("<i>f</i>(−<i>x</i>)=" + _frac("1", "（−<i>x</i>）<sup>2</sup>") + "="
                + _frac("1", "<i>x</i><sup>2</sup>") + "=<i>f</i>(<i>x</i>)，")
            para("所以，函数 <i>f</i>(<i>x</i>)=" + _frac("1", "<i>x</i><sup>2</sup>")
                 + " 为偶函数．")
            continue
        if i in (122, 124, 126, 128):
            continue

        # ---- p92 的「思考」框：图 3.2-9 在框内，按框外排（画完底色已刷白）
        if i == 129:
            raw('<div class="box think"><div class="tag">思考</div>')
            raw("<p>（1）判断函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>3</sup>+<i>x</i> "
                "的奇偶性．</p>")
            raw("<p>（2）图 3.2-9 是函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>3</sup>+<i>x</i> "
                "图象的一部分，你能根据 <i>f</i>(<i>x</i>) 的奇偶性画出它在 <i>y</i> 轴"
                "左边的图象吗？</p>")
            raw("<p>（3）一般地，如果知道 <i>y</i>=<i>f</i>(<i>x</i>) 为偶（奇）函数，"
                "那么我们可以怎样简化对它的研究？</p></div>")
            fig1(picw(92, (432, 88, 526, 218), "f329.png", pad=2), cap="图 3.2-9")
            continue

        # ---- 练习（p92）：两幅图并排 + 「（第 1 题）」图注
        if i == 132:
            figrow([_crop(92, (120, 320, 262, 409), "p92q1a.png", pad=3),
                    _crop(92, (343, 320, 484, 409), "p92q1b.png", pad=3)],
                   cap="（第 1 题）")
            continue
        if i in (133, 134):
            continue

        # ---- 习题 3.2
        if i == 139:
            raw('<h2 class="sub">习题 3.2</h2>')
            continue
        if i == 142:
            continue    # 坐标轴标签与「（第 1 题）」的碎片，图注改由 i == 143 出
        if i == 143:
            fig1(_crop(92, (166, 628, 434, 752), "t32q1.png", pad=2), cap="（第 1 题）")
            continue
        if i == 150:
            item("4. 某汽车租赁公司的月收益 <i>y</i>（单位：元）与每辆车的月租金 "
                 "<i>x</i>（单位：元）间的关系为 <i>y</i>=−"
                 + _frac("<i>x</i><sup>2</sup>", "50")
                 + "+162<i>x</i>−21000，那么，每辆车的月租金为多少元时，租赁公司的月收益最大？"
                 "最大月收益是多少？")
            continue
        if i == 152:
            item("（1）<i>f</i>(<i>x</i>)=<i>x</i><sup>2</sup>+1；　　　　"
                 "（2）<i>f</i>(<i>x</i>)="
                 + _frac("<i>x</i>", "<i>x</i><sup>2</sup>+1") + "．")
            continue
        if i == 166:
            fig1(_crop(93, (375, 603, 520, 678), "t32q10.png", pad=3), cap="（第 10 题）")
            continue
        if i == 167:
            item("11. 已知函数 <i>f</i>(<i>x</i>) 是定义域为 <b>R</b> 的奇函数，"
                 "当 <i>x</i>≥0 时，")
            continue
        if i == 174:
            continue    # p94 尾部「信息技术应用」的装饰图

        # ---- 最大值定义收尾与「最小值」思考框：英文括注在文本层粘成一串
        if i == 68:
            para("那么，我们称 <i>M</i> 是函数 <i>y</i>=<i>f</i>(<i>x</i>) 的最大值"
                 "（maximum value）．")
            continue
        if i == 69:
            raw('<div class="box think"><div class="tag">思考</div><p>'
                '你能仿照函数最大值的定义，给出函数 <i>y</i>=<i>f</i>(<i>x</i>) 的最小值'
                '（minimum value）的定义吗？</p></div>')
            continue

        # ---- 偶函数定义：同上一处，evenfunction 在文本层粘连
        if i == 103:
            para("一般地，设函数 <i>f</i>(<i>x</i>) 的定义域为 <i>D</i>，如果"
                 "∀<i>x</i>∈<i>D</i>，都有 −<i>x</i>∈<i>D</i>，且 "
                 "<i>f</i>(−<i>x</i>)=<i>f</i>(<i>x</i>)，那么函数 <i>f</i>(<i>x</i>) "
                 "就叫做偶函数（even function）．")
            continue

        x = dict(b)
        if x.get("text"):
            x["text"] = _T32(x["text"])
        out.append(x)

    # 3.1 起统一口径：手写段不带斜体/粗体，全页同一字面
    for x in out:
        if x.get("html"):
            h = x["html"].replace("<i>", "").replace("</i>", "")
            x["html"] = h.replace("<b>", "").replace("</b>", "")
    return out


def _tab33():
    """表 3.3-1：项目 × 五个幂函数 的空白对照表（数值格教材本来就是空的，留给学生填）。"""
    fs = ["<i>y</i>=<i>x</i>", "<i>y</i>=<i>x</i><sup>2</sup>", "<i>y</i>=<i>x</i><sup>3</sup>",
          "<i>y</i>=<i>x</i><sup>" + _frac("1", "2") + "</sup>", "<i>y</i>=<i>x</i><sup>−1</sup>"]
    h = ['<table class="ntab t33"><caption>表 3.3-1</caption><thead><tr><th>项目</th>']
    h += ["<th>%s</th>" % f for f in fs]
    h.append("</tr></thead><tbody>")
    for r in ("定义域", "值域", "奇偶性", "单调性"):
        h.append("<tr><th>%s</th>%s</tr>" % (r, "<td></td>" * 5))
    h.append("</tbody></table>")
    return "".join(h)


def _reshape_33(blocks):
    """3.3 幂函数（书内页 96–98）：整节手写整形。

    这一节的坏法很集中：
    - 两处蓝框旁注（「√S 也可以表示为 S^½」「幂的指数除了可以取整数之外……」）在文本层被抽到
      全页最前，正文因此断开，必须按原页位置重排回去。
    - 五个幂函数里的分数指数 x^½ 与负指数 x^−1 被抽成两个连续 <sup>（`x<sup>1</sup><sup>2</sup>`），
      整节出现十几处。
    - 例的推导是三条居中公式，其中第二、三条的分子分母各自成段、分数线被当成 figure 抽出，
      只能按原页分式重写。
    - 图 3.3-1 的 figure bbox top=115，而该页文字底边 y=119.5，直接裁会带进半行字头，顶边取 121。
    - p99「阅读与思考·探究函数 y=x+1/x」是独立栏目，整段截断（同 3.1/3.2 口径）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eqc(h):
        raw('<p class="eq">%s</p>' % h)

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    X = "<i>x</i>"
    HALF = "<sup>" + _frac("1", "2") + "</sup>"

    def pw(exp):
        return X + "<sup>%s</sup>" % exp

    for i, b in enumerate(blocks):
        k = b["kind"]
        t = b.get("text") or ""

        if k == "h1":
            continue
        # p99 的「探究函数 y=x+1/x」是阅读与思考栏目，本节到此为止
        if k == "h2" and "探究函数" in t:
            break

        # ---- 两处蓝框旁注被抽到了全页最前，正文里再按原位插回
        if i in (0, 1):
            continue

        if i == 3:
            para("前面学习了函数的概念，利用函数概念和对图象的观察，研究了函数的一些性质．"
                 "本节我们利用这些知识研究一类新的函数．先看几个实例．")
            continue
        if i == 4:
            item("（1）如果张红以 1 元/kg 的价格购买了某种蔬菜 <i>w</i> kg，"
                 "那么她需要支付 <i>p</i>=<i>w</i> 元，这里 <i>p</i> 是 <i>w</i> 的函数；")
            continue
        if i == 5:
            item("（2）如果正方形的边长为 <i>a</i>，那么正方形的面积 "
                 "<i>S</i>=<i>a</i><sup>2</sup>，这里 <i>S</i> 是 <i>a</i> 的函数；")
            continue
        if i == 6:
            item("（3）如果立方体的棱长为 <i>b</i>，那么立方体的体积 "
                 "<i>V</i>=<i>b</i><sup>3</sup>，这里 <i>V</i> 是 <i>b</i> 的函数；")
            continue
        if i == 7:
            # 教材上这个蓝框旁注贴着（4）的右侧，纵跨到（5）中间
            note("√<i>S</i> 也可以表示为 <i>S</i>" + HALF + "．")
            item("（4）如果一个正方形场地的面积为 <i>S</i>，那么这个正方形的边长 "
                 "<i>c</i>=√<i>S</i>，这里 <i>c</i> 是 <i>S</i> 的函数；")
            continue
        if i == 8:
            item("（5）如果某人 <i>t</i> s 内骑车行进了 1 km，那么他骑车的平均速度 "
                 "<i>v</i>=" + _frac("1", "<i>t</i>") + " km/s，即 "
                 "<i>v</i>=<i>t</i><sup>−1</sup>，这里 <i>v</i> 是 <i>t</i> 的函数．")
            continue
        if i == 9:
            raw('<div class="box observe"><div class="tag">观察</div><p>'
                '观察（1）～（5）中的函数解析式，它们有什么共同特征？</p></div>')
            continue
        if i == 10:
            para("实际上，这些函数的解析式都具有幂的形式，而且都是以幂的底数为自变量；"
                 "幂的指数都是常数，分别是 1，2，3，" + _frac("1", "2") + "，−1；"
                 "它们都是形如 " + pw("<i>α</i>") + " 的函数．")
            continue
        if i == 11:
            para("一般地，函数 " + pw("<i>α</i>") + " 叫做幂函数（power function），"
                 "其中 <i>x</i> 是自变量，<i>α</i> 是常数．")
            note("幂的指数除了可以取整数之外，还可以取其他实数，当它们取其他实数时幂也具有"
                 "各自的含义，这些会在后面学习．")
            continue
        if i == 12:
            para("对于幂函数，我们只研究 <i>α</i>=1，2，3，" + _frac("1", "2")
                 + "，−1 时的图象与性质．")
            continue
        if i == 13:
            raw('<div class="box think"><div class="tag">思考</div><p>'
                '结合以往学习函数的经验，你认为应该如何研究这些函数？</p></div>')
            continue
        if i == 14:
            para("通常可以先根据函数解析式求出函数的定义域，画出函数的图象；"
                 "再利用图象和解析式，讨论函数的值域、单调性、奇偶性等问题．")
            continue
        if i == 15:
            para("在同一坐标系中画出函数 <i>y</i>=<i>x</i>，<i>y</i>=<i>x</i><sup>2</sup>，"
                 "<i>y</i>=<i>x</i><sup>3</sup>，<i>y</i>=" + pw(_frac("1", "2"))
                 + " 和 <i>y</i>=<i>x</i><sup>−1</sup> 的图象（图 3.3-1）．")
            continue
        if i == 16:
            raw('<figure class="fig"><img src="%s" alt=""></figure>'
                % _crop(97, (188, 121, 396, 316), "f331.png", pad=2))
            raw('<p class="figcap">图 3.3-1</p>')
            continue
        if i == 17:
            continue
        if i == 18:
            raw('<div class="box explore"><div class="tag">探究</div>'
                '<p>观察函数图象并结合函数解析式，将你发现的结论写在表 3.3-1 内．</p>'
                + _tab33()
                + '<p>这些函数图象有公共点吗？</p></div>')
            continue
        if i == 19:
            continue
        if i == 20:
            para("通过图 3.3-1 与表 3.3-1，我们得到：")
            continue
        if i == 21:
            item("（1）函数 <i>y</i>=<i>x</i>，<i>y</i>=<i>x</i><sup>2</sup>，"
                 "<i>y</i>=<i>x</i><sup>3</sup>，<i>y</i>=" + pw(_frac("1", "2"))
                 + " 和 <i>y</i>=<i>x</i><sup>−1</sup> 的图象都通过点（1，1）；")
            continue
        if i == 22:
            item("（2）函数 <i>y</i>=<i>x</i>，<i>y</i>=<i>x</i><sup>3</sup>，"
                 "<i>y</i>=<i>x</i><sup>−1</sup> 是奇函数，"
                 "函数 <i>y</i>=<i>x</i><sup>2</sup> 是偶函数；")
            continue
        if i == 23:
            item("（3）在区间（0，+∞）上，函数 <i>y</i>=<i>x</i>，"
                 "<i>y</i>=<i>x</i><sup>2</sup>，<i>y</i>=<i>x</i><sup>3</sup>，<i>y</i>="
                 + pw(_frac("1", "2")) + " 单调递增，函数 <i>y</i>=<i>x</i><sup>−1</sup>"
                 "单调递减；")
            continue
        if i == 24:
            item("（4）在第一象限内，函数 <i>y</i>=<i>x</i><sup>−1</sup> 的图象向上与 "
                 "<i>y</i> 轴无限接近，向右与 <i>x</i> 轴无限接近．")
            continue

        # ---- 例（教材这一处只有「例」没有编号）：三条居中公式，分数线原被抽成 figure
        if i == 25:
            raw('<div class="example"><p><span class="no">例</span>'
                '<span class="stem">证明幂函数 <i>f</i>(<i>x</i>)=√<i>x</i> 是增函数．'
                '</span></p></div>')
            continue
        if i == 26:
            raw('<p class="sol"><span class="lead">证明：</span>函数的定义域是［0，+∞）．</p>')
            continue
        if i == 27:
            para("∀<i>x</i><sub>1</sub>，<i>x</i><sub>2</sub>∈［0，+∞），且 "
                 "<i>x</i><sub>1</sub>&lt;<i>x</i><sub>2</sub>，有")
            # 三条公式的等号要纵向对齐：第二、三行用等宽隐形占位顶到第一行的等号位置
            head = ("<i>f</i>(<i>x</i><sub>1</sub>)−<i>f</i>(<i>x</i><sub>2</sub>)")
            pad = '<span class="hd">%s</span>' % head
            eqc(head + "=√<i>x</i><sub>1</sub>−√<i>x</i><sub>2</sub>")
            eqc(pad + "=" + _frac("（√<i>x</i><sub>1</sub>−√<i>x</i><sub>2</sub>）"
                                  "（√<i>x</i><sub>1</sub>+√<i>x</i><sub>2</sub>）",
                                  "√<i>x</i><sub>1</sub>+√<i>x</i><sub>2</sub>"))
            eqc(pad + "=" + _frac("<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>",
                                  "√<i>x</i><sub>1</sub>+√<i>x</i><sub>2</sub>") + "．")
            continue
        if i in (28, 29, 30, 31, 32):
            continue
        if i == 33:
            para("因为　<i>x</i><sub>1</sub>−<i>x</i><sub>2</sub>&lt;0，"
                 "√<i>x</i><sub>1</sub>+√<i>x</i><sub>2</sub>&gt;0，")
            para("所以 <i>f</i>(<i>x</i><sub>1</sub>)&lt;<i>f</i>(<i>x</i><sub>2</sub>)，"
                 "即幂函数 <i>f</i>(<i>x</i>)=√<i>x</i> 是增函数．")
            continue

        if i == 34:
            pass    # h2 练习 走 keep

        # ---- 练习三题：上下标与括号被抽坏，手写
        if i == 35:
            item("1. 已知幂函数 <i>y</i>=<i>f</i>(<i>x</i>) 的图象过点（2，√2），"
                 "求这个函数的解析式．")
            continue
        if i == 36:
            item("2. 利用幂函数的性质，比较下列各题中两个值的大小：")
            continue
        if i == 37:
            item("（1）（−1.5）<sup>3</sup>，（−1.4）<sup>3</sup>；　　　　"
                 "（2）" + _frac("1", "−1.5") + "，" + _frac("1", "−1.4") + "．")
            continue
        if i == 38:
            item("3. 根据单调性和奇偶性的定义，讨论函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>3</sup>"
                 " 的单调性，并判断其奇偶性．")
            continue

        # ---- 习题 3.3
        if i == 39:
            raw('<h2 class="sub">习题 3.3</h2>')
            continue
        if i == 41:
            item("1. 画出函数 <i>y</i>=√|<i>x</i>| 的图象，并判断函数的奇偶性，"
                 "讨论函数的单调性．")
            continue
        if i == 43:
            item("2. 在固定压力差（压力差为常数）下，当气体通过圆形管道时，其流量 <i>v</i>"
                 "（单位：cm<sup>3</sup>/s）与管道半径 <i>r</i>（单位：cm）的四次方成正比．")
            continue
        if i == 44:
            item("（1）写出气体流量 <i>v</i> 关于管道半径 <i>r</i> 的函数解析式；")
            continue
        if i == 45:
            item("（2）若气体在半径为 3 cm 的管道中，流量为 400 cm<sup>3</sup>/s，"
                 "求该气体通过半径为 <i>r</i> 的管道时，其流量 <i>v</i> 的表达式；")
            continue
        if i == 46:
            item("（3）已知（2）中的气体通过的管道半径为 5 cm，计算该气体的流量"
                 "（精确到 1 cm<sup>3</sup>/s）．")
            continue
        if i == 47:
            item("3. 试用描点法画出函数 <i>f</i>(<i>x</i>)=<i>x</i><sup>−2</sup> 的图象，"
                 "求函数的定义域、值域；讨论函数的单调性、奇偶性，并证明．")
            continue

        x = dict(b)
        if x.get("text"):
            x["text"] = _T33(x["text"])
        out.append(x)

    for x in out:
        if x.get("html"):
            h = x["html"].replace("<i>", "").replace("</i>", "")
            x["html"] = h.replace("<b>", "").replace("</b>", "")
    return out


def _T33(s):
    """3.3 正文：分数指数与负指数被抽成两个连续 <sup>（`x<sup>1</sup><sup>2</sup>`）。"""
    s = s.replace("<sup>1</sup><sup>2</sup>", "<sup>" + _frac("1", "2") + "</sup>")
    s = re.sub(r"<sup>-</sup><sup>(\d)</sup>", r"<sup>−\1</sup>", s)
    return s


def _tab34a():
    """习题 3.4 第 3 题的阶梯水价表：两列四行，首行是表头，教材刷浅蓝。"""
    rows = [("不超过 12 m<sup>3</sup> 的部分", "3 元/m<sup>3</sup>"),
            ("超过 12 m<sup>3</sup> 但不超过 18 m<sup>3</sup> 的部分", "6 元/m<sup>3</sup>"),
            ("超过 18 m<sup>3</sup> 的部分", "9 元/m<sup>3</sup>")]
    h = ['<table class="ntab mtx t34a"><thead><tr><th>每户每月用水量</th>'
         '<th>水价</th></tr></thead><tbody>']
    for a, b2 in rows:
        h.append("<tr><td>%s</td><td>%s</td></tr>" % (a, b2))
    h.append("</tbody></table>")
    return "".join(h)


def _tab34b():
    """习题 3.4 第 5 题的弹簧数据表：首列是量名（F / x），其余五列等宽。"""
    h = ['<table class="ntab mtx t34b"><tbody>']
    h.append("<tr><th><i>F</i></th>%s</tr>"
             % "".join("<td>%s</td>" % v for v in "1&nbsp;2&nbsp;3&nbsp;4&nbsp;5".split()))
    h.append("<tr><th><i>x</i></th>%s</tr>"
             % "".join("<td>%s</td>" % v for v in "14.2&nbsp;28.8&nbsp;41.3&nbsp;57.5&nbsp;70.2".split()))
    h.append("</tbody></table>")
    return "".join(h)


def _reshape_34(blocks):
    """3.4 函数的应用（一）（书内页 100–103）：整节手写整形。

    这一节的坏法全在「大段推导 + 分段函数 + 小表格」上：
    - 例 1 的个税模型有两处分段函数（t 关于 x 两段、y 关于 x 八段），抽取把八行拆成
      六个 item 且混进「y={④」这种编号碎片，只能一次重写成 `_pw`。
    - 例 2 的里程表分段（五段）被 p102 右栏图 3.4-2 的 y 轴刻度（2&nbsp;300 / 2&nbsp;200）串了进来。
    - 阶梯水价表、弹簧数据表抽取后各自只剩一行粘在一起的碎片，两表手写。
    - p103 的两个小标题（综合运用 / 拓广探索）文本层取错了字（抽成「复习巩固」「综合运用」），
      按原页文字手写。
    - 第 4 题的三幅小图抽取顺序是（2）（1）（3），按 bbox 重排为（1）（2）（3）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eqc(h):
        raw('<p class="eq">%s</p>' % h)

    def note(h):
        raw('<aside class="note">%s</aside>' % h)

    def fig1(src, cap=""):
        raw('<figure class="fig"><img src="%s" alt=""></figure>' % src)
        if cap:
            raw('<p class="figcap">%s</p>' % cap)

    X = "<i>x</i>"
    T = "<i>t</i>"
    Y = "<i>y</i>"

    for i, b in enumerate(blocks):
        k = b["kind"]

        if k == "h1":
            continue

        if i == 1:
            para("我们学习过的一次函数、二次函数、幂函数等都与现实世界有紧密联系．"
                 "下面通过一些实例感受它们的广泛应用，体会利用函数模型解决实际问题的"
                 "过程与方法．")
            continue

        # ============ 例 1：个税模型 ============
        if i == 2:
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">'
                '设小王的专项扣除比例、专项附加扣除金额、依法确定的其他扣除金额与 3.1.2 '
                '例 8 相同，全年综合所得收入额为 ' + X + '（单位：元），应缴纳综合所得个税'
                '税额为 ' + Y + '（单位：元）．</span></p></div>')
            continue
        if i == 3:
            item("（1）求 " + Y + " 关于 " + X + " 的函数解析式；")
            continue
        if i == 4:
            item("（2）如果小王全年的综合所得由 117&nbsp;600 元增加到 153&nbsp;600 元，"
                 "那么他全年应缴纳多少综合所得个税？")
            continue
        if i == 5:
            para("分析：根据 3.1.2 例 8 中公式②，可得应纳税所得额 " + T + " 关于综合所得"
                 "收入额 " + X + " 的解析式 " + T + "=<i>g</i>(" + X + ")，再结合 "
                 + Y + "=<i>f</i>(" + T + ") 的解析式③，即可得出 " + Y + " 关于 " + X
                 + " 的函数解析式．")
            continue
        if i == 6:
            raw('<p class="sol"><span class="lead">解：</span>（1）由个人应纳税所得额'
                '计算公式，可得</p>')
            pad = '<span class="hd">%s</span>' % T
            eqc(T + "=" + X + "−60&nbsp;000−" + X + "（8%+2%+1%+9%）−9&nbsp;600−560")
            eqc(pad + "=0.8" + X + "−70&nbsp;160．")
            continue
        if i == 7:
            para("令 " + T + "=0，得 " + X + "=87&nbsp;700．")
            continue
        if i == 8:
            para("根据个人应纳税所得额的规定可知，当 0≤" + X + "≤87&nbsp;700 时，" + T
                 + "=0．所以，个人应纳税所得额 " + T + " 关于综合所得收入额 " + X
                 + " 的函数解析式为")
            eqc(_pw(["0，0≤" + X + "≤87&nbsp;700，",
                     "0.8" + X + "−70&nbsp;160，" + X + "&gt;87&nbsp;700．"], lead=T + "="))
            continue
        if i == 9:
            para("结合 3.1.2 例 8 的解析式③，可得：")
            para("当 0≤" + X + "≤87&nbsp;700 时，" + T + "=0，所以 " + Y + "=0；")
            groups = [
                ("87&nbsp;700", "132&nbsp;700", "0", "36&nbsp;000", "3%", "0.024", "2&nbsp;104.8"),
                ("132&nbsp;700", "267&nbsp;700", "36&nbsp;000", "144&nbsp;000", "10%", "0.08", "9&nbsp;536"),
                ("267&nbsp;700", "462&nbsp;700", "144&nbsp;000", "300&nbsp;000", "20%", "0.16", "30&nbsp;952"),
                ("462&nbsp;700", "612&nbsp;700", "300&nbsp;000", "420&nbsp;000", "25%", "0.2", "49&nbsp;460"),
                ("612&nbsp;700", "912&nbsp;700", "420&nbsp;000", "660&nbsp;000", "30%", "0.24", "73&nbsp;968"),
                ("912&nbsp;700", "1&nbsp;287&nbsp;700", "660&nbsp;000", "960&nbsp;000", "35%", "0.28", "110&nbsp;476"),
            ]
            for lo, hi, tlo, thi, rate, k1, k2 in groups:
                para("当 %s&lt;%s≤%s 时，%s&lt;%s≤%s，所以"
                     % (lo, X, hi, tlo, T, thi))
                eqc(Y + "=" + T + "×%s−%s=%s%s−%s；" % (rate, k2, k1, X, k2))
            para("当 " + X + "&gt;1&nbsp;287&nbsp;700 时，" + T + "&gt;960&nbsp;000，所以")
            eqc(Y + "=" + T + "×45%−181&nbsp;920=0.36" + X + "−213&nbsp;492．")
            continue
        if i == 10:
            para("所以，函数解析式为")
            eqc(_pw(["0，0≤" + X + "≤87&nbsp;700，",
                     "0.024" + X + "−2&nbsp;104.8，87&nbsp;700&lt;" + X + "≤132&nbsp;700，",
                     "0.08" + X + "−9&nbsp;536，132&nbsp;700&lt;" + X + "≤267&nbsp;700，",
                     "0.16" + X + "−30&nbsp;952，267&nbsp;700&lt;" + X + "≤462&nbsp;700，",
                     "0.2" + X + "−49&nbsp;460，462&nbsp;700&lt;" + X + "≤612&nbsp;700，",
                     "0.24" + X + "−73&nbsp;968，612&nbsp;700&lt;" + X + "≤912&nbsp;700，",
                     "0.28" + X + "−110&nbsp;476，912&nbsp;700&lt;" + X + "≤1&nbsp;287&nbsp;700，",
                     "0.36" + X + "−213&nbsp;492，" + X + "&gt;1&nbsp;287&nbsp;700．"],
                    lead=Y + "=", tail="<span class=\"eqno\">④</span>"))
            continue
        if i in (11, 12, 13, 14, 15):
            continue
        if i == 16:
            item("（2）根据④，当 " + X + "=153&nbsp;600 时，")
            eqc(Y + "=0.08×153&nbsp;600−9&nbsp;536=2&nbsp;752．")
            para("所以，小王全年需要缴纳的综合所得个税税额为 2&nbsp;752 元．")
            continue
        if i == 17:
            continue
        if i == 18:
            para("根据个人收入情况，利用上面获得的个税和综合所得收入关系的函数解析式，"
                 "就可以直接求得应缴纳的个税．")
            continue

        # ============ 例 2：汽车里程表 ============
        if i == 19:
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">'
                '一辆汽车在某段路程中行驶的平均速率 <i>v</i>（单位：km/h）与时间 '
                + T + '（单位：h）的关系如图 3.4-1 所示，</span></p></div>')
            continue
        if i == 20:
            item("（1）求图 3.4-1 中阴影部分的面积，并说明所求面积的实际含义；")
            continue
        if i == 21:
            item("（2）假设这辆汽车的里程表在汽车行驶这段路程前的读数为 2&nbsp;004 km，"
                 "试建立行驶这段路程时汽车里程表读数 <i>s</i>（单位：km）与时间 " + T
                 + " 的函数解析式，并画出相应的图象．")
            continue
        if i == 22:
            fig1(_crop(101, (152, 612, 283, 736), "f341.png", pad=2), cap="图 3.4-1")
            continue
        if i == 23:
            note("你能根据图 3.4-1 画出汽车行驶路程关于时间变化的图象吗？")
            continue
        if i == 24:
            continue
        if i == 25:
            para("分析：当时间 " + T + " 在［0，5］内变化时，对于任意的时刻 " + T
                 + " 都有唯一确定的行驶路程与之相对应．根据图 3.4-1，在时间段［0，1），"
                 "［1，2），［2，3），［3，4），［4，5］内行驶的平均速率分别为 50 km/h，"
                 "80 km/h，90 km/h，75 km/h，65 km/h，因此在每个时间段内，行驶路程与"
                 "时间的关系也不一样，需要分段表述．")
            continue
        if i == 26:
            raw('<p class="sol"><span class="lead">解：</span>（1）阴影部分的面积为</p>')
            eqc("50×1+80×1+90×1+75×1+65×1=360．")
            continue
        if i == 27:
            para("阴影部分的面积表示汽车在这 5 h 内行驶的路程为 360 km．")
            continue
        if i == 28:
            # 图 3.4-2 在右栏绕排，必须先于分段函数出现
            raw('<div class="figside"><figure class="fig"><img src="%s" alt="">'
                '</figure><p class="figcap">图 3.4-2</p></div>'
                % _crop(102, (404, 196, 540, 309), "f342.png", pad=2))
            item("（2）根据图 3.4-1，有")
            eqc(_pw(["50" + T + "+2&nbsp;004，0≤" + T + "&lt;1，",
                     "80（" + T + "−1）+2&nbsp;054，1≤" + T + "&lt;2，",
                     "90（" + T + "−2）+2&nbsp;134，2≤" + T + "&lt;3，",
                     "75（" + T + "−3）+2&nbsp;224，3≤" + T + "&lt;4，",
                     "65（" + T + "−4）+2&nbsp;299，4≤" + T + "≤5．"], lead="<i>s</i>="))
            continue
        if i in (29, 30):
            continue
        if i == 31:
            para("这个函数的图象如图 3.4-2 所示．")
            continue
        if i == 32:
            para("本题的解答过程表明，函数图象对分析和理解题意很有帮助．因此，我们要"
                 "注意提高读图能力．另外，本题用到了分段函数，解决现实问题时经常会用到"
                 "这类函数．")
            continue

        # ============ 练习 ============
        if i == 34:
            item("1. 若用模型 " + Y + "=<i>ax</i><sup>2</sup> 描述汽车紧急刹车后滑行的距离 "
                 + Y + "（单位：m）与刹车时的速率 " + X + "（单位：km/h）的关系，而某种型号"
                 "的汽车在速率为 60 km/h 时，紧急刹车后滑行的距离为 20 m．在限速为 "
                 "100 km/h 的高速公路上，一辆这种型号的车紧急刹车后滑行的距离为 50 m，"
                 "那么这辆车是否超速行驶？")
            continue
        if i == 35:
            item("2. 某广告公司要为客户设计一幅周长为 <i>l</i>（单位：m）的矩形广告牌，"
                 "如何设计这个广告牌可以使广告牌的面积最大？")
            continue
        if i == 36:
            item("3. 某公司生产某种产品的固定成本为 150 万元，而每件产品的可变成本为 "
                 "2&nbsp;500 元，每件产品的售价为 3&nbsp;500 元．若该公司所生产的产品全部销售出去，则")
            item("（1）设总成本为 <i>y</i><sub>1</sub>（单位：万元），单位成本为 "
                 "<i>y</i><sub>2</sub>（单位：万元），销售总收入为 <i>y</i><sub>3</sub>"
                 "（单位：万元），总利润为 <i>y</i><sub>4</sub>（单位：万元），分别求出"
                 "它们关于总产量 " + X + "（单位：件）的函数解析式；")
            continue
        if i == 37:
            item("（2）根据所求函数的图象，对这个公司的经济效益做出简单分析．")
            continue

        # ============ 习题 3.4 ============
        if i == 38:
            raw('<h2 class="sub practice">习题 3.4</h2>')
            continue
        if i == 39:
            raw('<p class="grp">综合运用</p>')
            continue
        if i == 40:
            item("1. 某人开汽车以 60 km/h 的速率从 <i>A</i> 地到 150 km 远处的 <i>B</i> 地，"
                 "在 <i>B</i> 地停留 1 h 后，再以 50 km/h 的速率返回 <i>A</i> 地．把汽车与 "
                 "<i>A</i> 地的距离 " + X + "（单位：km）表示为时间 " + T + "（单位：h）"
                 "（从 <i>A</i> 地出发时开始）的函数；再把车速 <i>v</i>（单位：km/h）"
                 "表示为时间 " + T + " 的函数，并分别画出这两个函数的图象．")
            continue
        if i == 41:
            item("2. 要建造一个容积为 1&nbsp;200 m<sup>3</sup>，深为 6 m 的长方体无盖蓄水池，"
                 "池壁的造价为 95 元/m<sup>2</sup>，池底的造价为 135 元/m<sup>2</sup>，"
                 "如何设计水池的长与宽，才能使水池的总造价控制在 7 万元以内"
                 "（精确到 0.1 m）？")
            continue
        if i == 42:
            item("3. 为了保护水资源，提倡节约用水，某城市对居民生活用水实行“阶梯水价”．"
                 "计费方法如下表：")
            continue
        if i == 43:
            raw(_tab34a())
            continue
        if i == 44:
            continue    # 表框的矢量底图
        if i == 45:
            para("若某户居民本月交纳的水费为 48 元，求此户居民本月用水量．")
            continue
        if i == 46:
            raw('<p class="grp">拓广探索</p>')
            continue
        if i == 47:
            item("4. 图（1）是某条公共汽车线路收支差额 " + Y + " 关于乘客量 " + X
                 + " 的图象．")
            continue
        if i == 48:
            item("（1）试说明图（1）上点 <i>A</i>，点 <i>B</i> 以及射线 <i>AB</i> 上的点"
                 "的实际意义；")
            continue
        if i == 49:
            item("（2）由于目前本条线路亏损，公司有关人员提出了两种扭亏为盈的建议，"
                 "如图（2）（3）所示．")
            continue
        if i == 50:
            item("你能根据图象，说明这两种建议是什么吗？")
            continue
        if i == 51:
            # 三幅小图抽取顺序是（2）（1）（3），按 bbox 重排
            raw('<div class="figrow sm">%s</div>'
                % "".join('<figure><img src="%s" alt=""></figure>' % s for s in [
                    _crop(103, (108, 493, 223, 558), "f344a.png", pad=2),
                    _crop(103, (235, 493, 350, 558), "f344b.png", pad=2),
                    _crop(103, (362, 493, 475, 558), "f344c.png", pad=2)]))
            raw('<p class="subrow wide">%s</p>'
                % "".join("<span>%s</span>" % s for s in ("（1）", "（2）", "（3）")))
            raw('<p class="figcap">（第 4 题）</p>')
            continue
        if i in (52, 53, 54, 55):
            continue
        if i == 56:
            item("5. 下表是拉力 <i>F</i>（单位：N）与弹簧伸长长度 " + X
                 + "（单位：cm）的相关数据：")
            continue
        if i == 57:
            raw(_tab34b())
            continue
        if i == 58:
            para("描点画出弹簧伸长长度随拉力变化的图象，并写出一个能基本反映这一变化"
                 "现象的函数解析式．")
            continue

        x = dict(b)
        out.append(x)

    return out


def _vsub(*ls):
    """带下标的向量字母串（习题 6.2 第 17 题（3）的 A₁A₂ 这种多边形顶点）：
    `_vsub("A","1","A","2")`，下标不进斜体，横线与箭头仍由 .vec 提供。"""
    h = []
    for k, t in enumerate(ls):
        h.append("<sub>%s</sub>" % t if k % 2 else "<i>%s</i>" % t)
    return '<span class="vec">%s</span>' % "".join(h)


def _v(*ls):
    """向量的有向线段写法 AB（上方横线 + 右端箭头，长度随字母数自适应）。
    字母按数学体斜体，与教材一致。"""
    return '<span class="vec">%s</span>' % "".join("<i>%s</i>" % c for c in ls)


def _vm(*ls):
    """向量的模 |AB|：两根竖线夹一个 _v。"""
    return '|<span class="vec">%s</span>|' % "".join("<i>%s</i>" % c for c in ls)


def _vb(s):
    """印刷体的向量单字母（a、b、c、零向量 0）：教材是黑体斜体，不带箭头。"""
    return '<span class="vb">%s</span>' % s


def _h2crop(page, rect, name):
    """小节标题的标题词是方正书版标题字，文本层只留编号。按原页矩形裁一条整标题
    （编号 + 标题词都在图里），与必修一 3.1.1 / 3.2.2 同法。"""
    src = _crop(page, rect, name, pad=2)
    return '<h2 class="sub"><img class="h2img" src="%s" alt="小节标题"></h2>' % src


def _reshape_61(blocks):
    """6.1 平面向量的概念（书内页 9–12）：整节手写整形。

    这一节的坏法集中在向量符号上：
    - `\\overrightarrow{AB}` 在文本层被拆成「A<sup> </sup><sup> </sup>B→」，模 |AB| 同样碎，
      约四十处。全部走 `_v` / `_vm` 重排，不靠正则收拾碎片。
    - 米黄「?」旁注（物理学中常称向量为矢量）被抽到全页最前，原页贴在 p9「在数学中…」段右侧；
      p10 右上两个蓝框旁注（起点写在终点前 / 印刷用黑体 a）同理，按原页位置插回。
    - 图 6.1-1（重力）与 6.1-2（浮力）在 p9 底部并排，抽取顺序反过来（浮力在前），按 bbox 重排。
    - 图 6.1-7 是两块 figure（左侧一组平行向量 + 右侧直线 l 上的三个向量），合成一张。
    - p12 两个图注「（第1题）（第2题）」被文本层粘成一整段，拆成两列压在各图下方；
      「（第4题）」粘在第 4 题题干末尾，剥下来还给图注。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def note(h):
        raw('<aside class="note"><b>想一想</b>%s</aside>' % h)

    def grp(h):
        raw('<p class="grp">%s</p>' % h)

    def fside(b, cap, w, fit=True):
        raw(_figside(b, cap, fit, w))

    def fig2(b1, cap1, w1, b2, cap2, w2):
        """两张图并排（教材 p9 的重力 / 浮力图、p12 的第 1 / 2 题坐标纸）。
        走 `nat`：图按原页实宽显示、底部对齐，不被 figrow 的定高拉到一样高。"""
        raw('<div class="figrow nat">%s</div>'
            % "".join('<div>%s<p class="figcap">%s</p></div>' % (fig_html(bx, wx), cap)
                      for bx, cap, wx in ((b1, cap1, w1), (b2, cap2, w2))))

    for i, b in enumerate(blocks):

        # ── p9 引言与小节 6.1.1 ────────────────────────────────────────────
        if i == 0:
            continue                       # 米黄「?」旁注，挪到「在数学中…」段之前
        if i == 1:
            continue                       # h1，页面壳自己写
        if i == 2:
            para("我们知道，力、位移、速度等物理量是既有大小、又有方向的量．本节我们将通过对"
                 "这些量的抽象，形成向量概念及其表示方法；通过研究向量之间的一些特殊关系，"
                 "初步认识向量的一些特征．")
            continue
        if i == 3:
            raw(_h2crop(9, (56, 258, 340, 298), "h611.png"))
            continue
        if i == 4:
            para("在本章引言中，小船位移的大小是 <i>A</i>，<i>B</i> 两地之间的距离 15 n mile，"
                 "位移的方向是东南方向；小船航行速度的大小是 10 n mile/h，速度的方向是东南方向．"
                 "又如，物体受到的重力是竖直向下的（图 6.1-1），物体的质量越大，它受到的重力越大；"
                 "物体在液体中受到的浮力是竖直向上的（图 6.1-2），物体浸在液体中的体积越大，"
                 "它受到的浮力越大．")
            continue
        if i == 5:
            # 教材左图 6.1-1（重力）、右图 6.1-2（浮力）并排；抽取顺序是浮力在前
            fig2(blocks[7], "图 6.1-1", 192, b, "图 6.1-2", 233)
            continue
        if i in (6, 7, 8):
            continue
        if i == 9:
            para("力、位移、速度等有各自的特性，而“既有大小，又有方向”是它们的共同属性．"
                 "我们知道，从一支笔、一棵树、一本书……中，可以抽象出只有大小的数量“1”．"
                 "类似地，我们可以对力、位移、速度……这些量进行抽象，形成一种新的量．")
            continue
        if i == 10:
            note("物理学中常称向量为矢量，数量为标量，你还能举出物理学中的一些向量和数量吗？")
            para("在数学中，我们把既有大小又有方向的量叫做向量（vector），而把只有大小没有"
                 "方向的量称为数量，如年龄、身高、长度、面积、体积、质量等都是数量．")
            continue

        # ── 6.1.2 向量的几何表示 ──────────────────────────────────────────
        if i == 11:
            raw(_h2crop(9, (56, 695, 340, 735), "h612.png"))
            continue
        if i == 12:
            para("由于数量可以用实数表示，而实数与数轴上的点一一对应，所以数量可用数轴上的点"
                 "表示，而且不同的点表示不同的数量．那么，该如何表示向量呢？")
            continue
        if i == 13:
            para("我们仍以位移为例，小船以 <i>A</i> 为起点，<i>B</i> 为终点，我们可以用连接 "
                 "<i>A</i>，<i>B</i> 两点的线段长度代表小船行进的距离，并在终点 <i>B</i> 处加上"
                 "箭头表示小船行驶的方向．于是，这条“带有方向的线段”就可以用来表示位移．"
                 "受此启发，我们可以用带箭头的线段来表示向量，线段按一定比例（标度）画出，"
                 "它的长短表示向量的大小，箭头的指向表示向量的方向．")
            continue
        if i == 14:
            note("表示有向线段时，起点一定要写在终点的前面．")
            fside(blocks[17], "图 6.1-3", 200)
            para("通常，在线段 <i>AB</i> 的两个端点中，规定一个顺序，假设 <i>A</i> 为起点，"
                 "<i>B</i> 为终点，我们就说线段 <i>AB</i> 具有方向，具有方向的线段叫做有向线段"
                 "（directed line segment）（图 6.1-3）．通常在有向线段的终点处画上箭头表示"
                 "它的方向．以 <i>A</i> 为起点、<i>B</i> 为终点的有向线段记作 " + _v("A", "B")
                 + "，线段 <i>AB</i> 的长度也叫做有向线段 " + _v("A", "B")
                 + " 的长度，记作 " + _vm("A", "B") + "．")
            continue
        if i == 15:
            continue                       # 蓝框旁注已在 i==14 插回
        if i == 16:
            para("有向线段包含三个要素：起点、方向、长度．知道了有向线段的起点、方向和长度，"
                 "它的终点就唯一确定了．")
            continue
        if i in (17, 18):
            continue                       # 图 6.1-3 已在 i==14 浮动
        if i == 19:
            para("向量可以用有向线段 " + _v("A", "B") + " 来表示，我们把这个向量记作向量 "
                 + _v("A", "B") + "．有向线段的长度 " + _v("A", "B") + " 表示向量的大小，"
                 "有向线段的方向表示向量的方向．用有向线段表示向量，使向量有了直观形象．")
            continue
        if i == 20:
            para("向量 " + _v("A", "B") + " 的大小称为向量 " + _v("A", "B")
                 + " 的长度（或称模），记作 " + _vm("A", "B") + "．长度为 0 的向量叫做零向量"
                 "（zero vector），记作 " + _vb("0") + "．长度等于 1 个单位长度的向量，"
                 "叫做单位向量（unit vector）．")
            continue
        if i == 21:
            note("印刷用黑体 %s，书写用 %s．" % (_vb("a"), _v("a")))
            continue
        if i == 22:
            para("向量也可以用字母 %s，%s，%s，…表示．"
                 % (_vb("a"), _vb("b"), _vb("c")))
            continue

        # ── 例 1（图 6.1-4 绕排）────────────────────────────────────────
        if i == 23:
            fside(blocks[25], "图 6.1-4", 152)
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">'
                '在图 6.1-4 中，分别用向量表示 <i>A</i> 地至 <i>B</i>，<i>C</i> 两地的位移，'
                '并根据图中的比例尺，求出 <i>A</i> 地至 <i>B</i>，<i>C</i> 两地的实际距离'
                '（精确到 1 km）．</span></p></div>')
            continue
        if i == 24:
            raw('<p class="sol"><span class="lead">解：</span>%s 表示 <i>A</i> 地至 <i>B</i> 地的'
                '位移，且 %s≈<span class="fill"></span>；%s 表示 <i>A</i> 地至 <i>C</i> 地的'
                '位移，且 %s≈<span class="fill"></span>．'
                % (_v("A", "B"), _vm("A", "B"), _v("A", "C"), _vm("A", "C")))
            continue
        if i in (25, 26):
            continue                       # 图 6.1-4 已在 i==23 浮动

        # ── 6.1.3 相等向量与共线向量 ──────────────────────────────────────
        if i == 27:
            raw(_h2crop(10, (66, 613, 360, 653), "h613.png"))
            continue
        if i == 28:
            para("下面，我们通过向量之间的关系进一步认识向量．")
            continue
        if i == 29:
            fside(blocks[30], "图 6.1-5", 113)
            para("方向相同或相反的非零向量叫做平行向量（parallel vectors）．"
                 "如图 6.1-5，用有向线段表示的向量 %s 与 %s 是两个平行向量．"
                 "向量 %s 与 %s 平行，记作 %s∥%s．"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i in (30, 31):
            continue
        if i == 32:
            para("我们规定：零向量与任意向量平行，即对于任意向量 %s，都有 %s∥%s．"
                 % (_vb("a"), _vb("0"), _vb("a")))
            continue
        if i == 33:
            fside(blocks[35], "图 6.1-6", 104)
            para("长度相等且方向相同的向量叫做相等向量（equal vectors）．"
                 "如图 6.1-6，用有向线段表示的向量 %s 与 %s 相等，记作 %s=%s．"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 34:
            para("任意两个相等的非零向量，都可用同一条有向线段表示，并且与有向线段的起点"
                 "无关；同时，两条方向相同且长度相等的有向线段表示同一个向量，因为向量"
                 "完全由它的模和方向确定．")
            continue
        if i in (35, 36):
            continue                       # 图 6.1-6 已在 i==33 浮动
        if i == 37:
            para("如图 6.1-7，%s，%s，%s 是一组平行向量，任作一条与 %s 所在直线平行的"
                 "直线 <i>l</i>，在 <i>l</i> 上任取一点 <i>O</i>，则可在 <i>l</i> 上分别作出 "
                 "%s=%s，%s=%s，%s=%s．这就是说，任一组平行向量都可以平移到同一条直线上，"
                 "因此，平行向量也叫做共线向量（collinear vectors）．"
                 % (_vb("a"), _vb("b"), _vb("c"), _vb("a"),
                    _v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"), _v("O", "C"), _vb("c")))
            continue
        if i == 38:
            # 图 6.1-7 由两块 figure 拼成：左侧三条平行向量 a、b、c（第三条第 bbox 漏在
            # 实体簇外，只按块自带的 223–274 裁会把 c 切掉），右侧直线 l 上的 C、O、B、A。
            # 下边界留到 287（图注 290.2 起），上边界 217。
            raw('<figure class="fig"><img src="%s" alt="图 6.1-7" style="width:410px"></figure>'
                % _crop(11, (164, 217, 421, 287), "f617.png", pad=3))
            continue
        if i == 39:
            continue
        if i == 40:
            raw('<p class="figcap">图 6.1-7</p>')
            continue

        # ── 例 2（图 6.1-8 绕排）────────────────────────────────────────
        if i == 41:
            fside(blocks[45], "图 6.1-8", 179)
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">'
                '如图 6.1-8，设 <i>O</i> 是正六边形 <i>ABCDEF</i> 的中心．</span></p></div>')
            continue
        if i == 42:
            item("（1）写出图中的共线向量；")
            continue
        if i == 43:
            item("（2）分别写出图中与 %s，%s，%s 相等的向量．"
                 % (_v("O", "A"), _v("O", "B"), _v("O", "C")))
            continue
        if i == 44:
            raw('<p class="sol"><span class="lead">解：</span>（1）%s，%s，%s，%s 是共线向量；'
                '%s，%s，%s，%s 是共线向量；%s，%s，%s，%s 是共线向量．</p>'
                % (_v("O", "A"), _v("C", "B"), _v("D", "O"), _v("F", "E"),
                   _v("O", "B"), _v("D", "C"), _v("E", "O"), _v("A", "F"),
                   _v("O", "C"), _v("A", "B"), _v("E", "D"), _v("F", "O")))
            continue
        if i in (45, 46):
            continue                       # 图 6.1-8 已在 i==41 浮动
        if i == 47:
            raw('<p class="sol">（2）%s=%s=%s；%s=%s=%s；%s=%s=%s=%s．</p>'
                % (_v("O", "A"), _v("C", "B"), _v("D", "O"),
                   _v("O", "B"), _v("D", "C"), _v("E", "O"),
                   _v("O", "C"), _v("A", "B"), _v("E", "D"), _v("F", "O")))
            continue

        # ── 练习（p11）──────────────────────────────────────────────────
        if i == 48:
            raw('<h2 class="practice">练习</h2>')
            item("1. 下列量中哪些是向量？")
            continue
        if i == 49:
            item("悬挂物受到的拉力，压强，摩擦力，频率，加速度．")
            continue
        if i == 50:
            item("2. 画两条有向线段，分别表示一个竖直向下、大小为 18 N 的力和一个水平向左、"
                 "大小为 28 N 的力．（用 1 cm 长表示 10 N）")
            continue
        if i == 51:
            fside(blocks[54], "（第 3 题）", 195)
            item("3. 指出图中各向量的长度．（规定小方格的边长为 0.5）")
            continue
        if i == 52:
            item("4. 将向量用具有同一起点 <i>O</i> 的有向线段表示．")
            continue
        if i == 53:
            item("（1）当 %s 与 %s 是相等向量时，判断终点 <i>M</i> 与 <i>N</i> 的位置关系；"
                 % (_v("O", "M"), _v("O", "N")))
            continue
        if i == 54:
            continue                       # 坐标纸图已在 i==51 浮动
        if i == 55:
            # 原块末尾粘着「（第3题）」——已还给第 3 题的图注
            item("（2）当 %s 与 %s 是平行向量，且 %s=2%s=1 时，求向量 %s 的长度，"
                 "并判断 %s 的方向与 %s 的方向之间的关系．"
                 % (_v("O", "M"), _v("O", "N"), _vm("O", "M"), _vm("O", "N"),
                    _v("M", "N"), _v("M", "N"), _v("O", "N")))
            continue
        if i == 56:
            continue

        # ── 习题 6.1（p12）──────────────────────────────────────────────
        if i == 57:
            raw('<h2 class="sub practice">习题 6.1</h2>')
            continue
        if i == 58:
            grp("复习巩固")
            continue
        if i == 59:
            item("1. 在如图所示的坐标纸（规定小方格的边长为 1）中，用直尺和圆规画出下列向量：")
            continue
        if i == 60:
            item("（1）%s=4，点 <i>A</i> 在点 <i>O</i> 正南方向；" % _vm("O", "A"))
            continue
        if i == 61:
            item("（2）%s=2√2，点 <i>B</i> 在点 <i>O</i> 北偏西 45° 方向；" % _vm("O", "B"))
            continue
        if i == 62:
            item("（3）%s=2，点 <i>C</i> 在点 <i>O</i> 南偏西 30° 方向．" % _vm("O", "C"))
            continue
        if i == 63:
            # 两个图注被文本层粘成一整段，各还给自己的图（左第 1 题、右第 2 题）
            fig2(blocks[65], "（第 1 题）", 176, blocks[64], "（第 2 题）", 274)
            continue
        if i in (64, 65):
            continue
        if i == 66:
            item("2. 如图，点 <i>O</i> 是□<i>ABCD</i> 的对角线的交点，且 %s=%s，%s=%s，"
                 "%s=%s，分别写出□<i>ABCD</i> 和折线 <i>MPQRST</i> 中与 %s，%s，%s 相等的向量．"
                 % (_v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"), _v("A", "B"), _vb("c"),
                    _vb("a"), _vb("b"), _vb("c")))
            continue
        if i == 67:
            grp("综合运用")
            continue
        if i == 68:
            item("3. 判断下列结论是否正确（正确的在括号内打“√”，错误的打“×”），"
                 "并说明理由．")
            continue
        if i == 69:
            item("（1）若 %s 与 %s 都是单位向量，则 %s=%s.（&nbsp;&nbsp;）"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 70:
            item("（2）方向为南偏西 60° 的向量与北偏东 60° 的向量是共线向量．（&nbsp;&nbsp;）")
            continue
        if i == 71:
            item("（3）直角坐标平面上的 <i>x</i> 轴、<i>y</i> 轴都是向量．（&nbsp;&nbsp;）")
            continue
        if i == 72:
            item("（4）若 %s 与 %s 是平行向量，则 %s=%s．（&nbsp;&nbsp;）"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 73:
            item("（5）若用有向线段表示的向量 %s 与 %s 不相等，则点 <i>M</i> 与 <i>N</i> "
                 "不重合．（&nbsp;&nbsp;）" % (_v("A", "M"), _v("A", "N")))
            continue
        if i == 74:
            item("（6）海拔、温度、角度都不是向量．（&nbsp;&nbsp;）")
            continue
        if i == 75:
            grp("拓广探索")
            continue
        if i == 76:
            fside(blocks[77], "（第 4 题）", 173)
            item("4. 如图，在矩形 <i>ABCD</i> 中，<i>AB</i>=2<i>BC</i>=2，<i>M</i>，<i>N</i> "
                 "分别为边 <i>AB</i>，<i>CD</i> 的中点，在以 <i>A</i>，<i>B</i>，<i>C</i>，"
                 "<i>D</i>，<i>M</i>，<i>N</i> 为起点和终点的所有有向线段表示的向量中，"
                 "相等的向量共有多少对？")
            continue
        if i == 77:
            continue                       # 第 4 题图已在 i==76 浮动

        out.append(dict(b))

    return out

# ── 6.2 平面向量的运算 ──────────────────────────────────────────────────────
# 这一节的图比 6.1 密得多，而且多数贴着正文行、图注压在两张子图之间：`fig_html` 那套
# 「一簇矢量 + 上下各留 1pt」会把邻行字头或图注切进来，所以每张图都显式给矩形，
# 显示宽度一律按原宽(pt) × 1.62（见 D-381）。


def _img(page, rect, name, w, cap=None, num=None):
    """按原页矩形裁一张图，给显示宽度；`cap` 不为空时把图注一起带出来。

    图注被裁进图里（`cap=""`）时用 `num` 补一个 hidden 的图注行：屏幕上不重复显示，
    但图号仍在 DOM 里，图号闸门照样数得到。"""
    src = _crop(page, rect, name, pad=2)
    h = '<figure class="fig"><img src="%s" style="width:%dpx" alt="教材插图"></figure>' % (src, w)
    if cap:
        h += '<p class="figcap">%s</p>' % cap
    elif num:
        h += '<p class="figcap" hidden>%s</p>' % num
    return h


def _side2(page, rect, name, cap, w, num=None):
    """教材右栏绕排的图（图 6.2-4 平行四边形、6.2-8 渡船照片、6.2-9 速度合成）。
    按图实宽收窄，后面正文绕在左边。"""
    return '<div class="figside fit">%s</div>' % _img(page, rect, name, w, cap, num)


def _figrow2(items):
    """按原页实宽并排若干图，每张自带图注：items = [(page, rect, name, w, cap)]。"""
    return ('<div class="figrow nat">%s</div>'
            % "".join("<div>%s</div>" % _img(p, r, n, w, c) for p, r, n, w, c in items))


def _kw(s):
    """教材正文里的重点词（向量的加法、平行四边形法则这类）是蓝色加粗。"""
    return '<b class="kw">%s</b>' % s


def _m(s):
    """模的竖线：|a|、|a+b| 这种夹黑体字母（或式子）的写法。
    有向线段（|AB|）走 `_vm`，它里面还要画那条箭头横线，两者不能混。"""
    return "|%s|" % s


def _sq(s):
    """根号：教材的被开方内容压在上划线下（√ 后接一条横线）。"""
    return '√<span class="sq">%s</span>' % s


def _reshape_621(blocks):
    """6.2.1 向量的加法运算（书内页 7–10）。

    坏法三处：
    - 「位移 AB」这类有向线段在文本层全拆成 `A<sup> </sup><sup> </sup>B→`，模与平行四边形
      符号 □ 直接丢字（「以 OA，OB 为邻边作OACB」），逐句按原页重写，符号走 `_v/_vm/_vb`。
    - 图 6.2-5 的图形没进任何 figure 块（被并进正文行里的矢量簇），按原页矩形手裁。
    - p17 的练习标题（绿条「练习」）在文本层整块缺失，手插。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(cls, tag, inner):
        raw('<div class="box %s"><div class="tag">%s</div>%s</div>' % (cls, tag, inner))

    for i, b in enumerate(blocks[:65]):
        # ── 节首页：引言 + 6.2.1 ──────────────────────────────────────────
        if i == 0:
            continue                                   # h1，页面壳自己写
        if i == 1:
            para("我们知道，数能进行运算，因为有了运算而使数的威力无穷．那么，向量是否也能"
                 "像数一样进行运算呢？人们从向量的物理背景和数的运算中得到启发，引进了向量"
                 "的运算．")
            continue
        if i == 2:
            para("本节我们就来研究平面向量的运算，探索其运算性质，体会向量运算的作用．")
            continue
        if i == 3:
            raw('<p class="sub">下面先学习向量的加法．</p>')
            continue
        if i == 4:
            raw(_h2crop(14, (62, 294, 224, 334), "h621.png"))
            continue
        if i == 5:
            para("我们知道，位移、力是向量，它们可以合成．能否从位移、力的合成中得到启发，"
                 "引进向量的加法呢？")
            continue
        if i == 6:
            box("think", "思考",
                _side2(14, (413, 404, 502, 507), "f621.png", "图 6.2-1", 138)
                + "<p>如图 6.2-1，某质点从点 <i>A</i> 经过点 <i>B</i> 到点 <i>C</i>，"
                  "这个质点的位移如何表示？</p>")
            continue
        if i == 7:
            para("物理知识告诉我们，这个质点两次位移 %s，%s 的结果，与从点 <i>A</i> 直接到"
                 "点 <i>C</i> 的位移 %s 结果相同．因此，位移 %s 可以看作位移 %s 与 %s 合成的．"
                 "数的加法启发我们，从运算的角度看，%s 可以看作 %s 与 %s 的和，即位移的合成"
                 "可以看作向量的加法．"
                 % (_v("A", "B"), _v("B", "C"), _v("A", "C"), _v("A", "C"),
                    _v("A", "B"), _v("B", "C"), _v("A", "C"), _v("A", "B"), _v("B", "C")))
            continue
        if i == 8:
            para("如图 6.2-2，已知非零向量 %s，%s，在平面内取任意一点 <i>A</i>，作 %s=%s，"
                 "%s=%s，则向量 %s 叫做 %s 与 %s 的和，记作 %s+%s，即 "
                 "%s+%s=%s+%s=%s．"
                 % (_vb("a"), _vb("b"), _v("A", "B"), _vb("a"), _v("B", "C"), _vb("b"),
                    _v("A", "C"), _vb("a"), _vb("b"), _vb("a"), _vb("b"),
                    _vb("a"), _vb("b"), _v("A", "B"), _v("B", "C"), _v("A", "C")))
            continue
        if i == 9:
            # 图 6.2-2 两幅：抽取顺序是三角形在前，按原页左「a、b 两向量」右「三角形」重排
            raw(_figrow2([(14, (207, 658, 260, 748), "f622a.png", 88, ""),
                          (14, (324, 658, 396, 739), "f622b.png", 117, "")]))
            continue
        if i == 10:
            raw('<p class="figcap">图 6.2-2</p>')
            continue

        # ── p15：三角形法则 → 平行四边形法则 ───────────────────────────────
        if i == 11:
            para("求两个向量和的运算，叫做%s．这种求向量和的方法，称为%s．位移的合成可以"
                 "看作向量加法三角形法则的物理模型．"
                 % (_kw("向量的加法"), _kw("向量加法的三角形法则")))
            continue
        if i == 12:
            para("我们再来看力的合成问题．")
            continue
        if i == 13:
            box("think", "思考",
                _side2(15, (425, 151, 492, 221), "f623.png", "图 6.2-3", 104)
                + "<p>如图 6.2-3，在光滑的平面上，一个物体同时受到两个外力 <b><i>F</i></b>"
                  "<sub>1</sub> 与 <b><i>F</i></b><sub>2</sub> 的作用，你能作出这个物体所受"
                  "的合力 <b><i>F</i></b> 吗？</p>")
            continue
        if i == 14:
            para("我们知道，合力 <b><i>F</i></b> 在以 <i>OA</i>，<i>OB</i> 为邻边的平行四边形的"
                 "对角线上，并且大小等于这条对角线的长．从运算的角度看，<b><i>F</i></b> 可以"
                 "看作 <b><i>F</i></b><sub>1</sub> 与 <b><i>F</i></b><sub>2</sub> 的和，即力的"
                 "合成可以看作向量的加法．")
            continue
        if i == 15:
            raw(_side2(15, (387, 340, 516, 393), "f624.png", "图 6.2-4", 205))
            para("如图 6.2-4，以同一点 <i>O</i> 为起点的两个已知向量 %s，%s，以 <i>OA</i>，"
                 "<i>OB</i> 为邻边作□<i>OACB</i>，则以 <i>O</i> 为起点的向量 %s（<i>OC</i> 是"
                 "□<i>OACB</i> 的对角线）就是向量 %s 与 %s 的和．我们把这种作两个向量和的方法"
                 "叫做%s．力的合成可以看作向量加法平行四边形法则的物理模型．"
                 % (_vb("a"), _vb("b"), _v("O", "C"), _vb("a"), _vb("b"),
                    _kw("向量加法的平行四边形法则")))
            continue
        if i in (16, 17):
            continue                                   # 图 6.2-4 已在 i==15 浮动
        if i == 18:
            box("think", "思考", "<p>向量加法的平行四边形法则与三角形法则一致吗？为什么？</p>")
            continue
        if i == 19:
            para("对于零向量与任意向量 %s，我们规定" % _vb("a"))
            continue
        if i == 20:
            eq("%s+%s=%s+%s=%s．"
               % (_vb("a"), _vb("0"), _vb("0"), _vb("a"), _vb("a")))
            continue

        # ── 例 1：两种作法 × 图 6.2-5 / 6.2-6 ──────────────────────────────
        if i == 21:
            # 例 1 的题干块把「作法 1／作法 2」串成一整段，按原页拆三行
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">'
                '如图 6.2-5，已知向量 %s，%s，求作向量 %s+%s．</span></p>'
                '<p class="sub"><b>作法 1：</b>在平面内任取一点 <i>O</i>（图 6.2-6（1）），'
                '作 %s=%s，%s=%s，则 %s=%s+%s．</p>'
                '<p class="sub"><b>作法 2：</b>在平面内任取一点 <i>O</i>（图 6.2-6（2）），'
                '作 %s=%s，%s=%s．以 <i>OA</i>，<i>OB</i> 为邻边作□<i>OACB</i>，连接 <i>OC</i>，'
                '则 %s=%s+%s=%s+%s．</p></div>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("b"),
                   _v("O", "A"), _vb("a"), _v("A", "B"), _vb("b"),
                   _v("O", "B"), _vb("a"), _vb("b"),
                   _v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"),
                   _v("O", "C"), _v("O", "A"), _v("O", "B"), _vb("a"), _vb("b")))
            continue
        if i == 22:
            # 图 6.2-5 的图形没进 figure 块（被并进正文矢量簇），按原页矩形手裁；
            # 6.2-6 是两幅子图，(1)(2) 压在各图下，图号居中在两幅下方。
            raw(_figrow2([(15, (104, 650, 236, 726), "f625.png", 214, "图 6.2-5"),
                          (15, (232, 646, 341, 707), "f626a.png", 176, "（1）"),
                          (15, (325, 647, 476, 718), "f626b.png", 240, "（2）")]))
            continue
        if i == 23:
            continue
        if i == 24:
            raw('<p class="figcap">图 6.2-6</p>')
            continue

        # ── p16：模的不等式 → 运算律 ───────────────────────────────────────
        if i == 25:
            box("explore", "探究",
                '<p class="sub">（1）如果向量 %s，%s 共线，它们的加法与数的加法有什么关系？'
                '你能作出向量 %s+%s 吗？</p>'
                '<p class="sub">（2）结合例 1，探索 %s+%s，%s，%s 之间的关系．</p>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("b"),
                   _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 26:
            para("一般地，我们有")
            continue
        if i == 27:
            eq("%s≤%s+%s，" % (_m(_vb("a") + "+" + _vb("b")),
                              _m(_vb("a")), _m(_vb("b"))))
            continue
        if i == 28:
            para("当且仅当 %s，%s 中有一个是零向量或 %s，%s 是方向相同的非零向量时，"
                 "等号成立．" % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 29:
            para("根据数的运算的学习经验，定义了一种运算，就要研究相应的运算律，运算律可以"
                 "有效地简化运算．")
            continue
        if i == 30:
            box("explore", "探究",
                "<p>数的加法满足交换律、结合律，向量的加法是否也满足交换律和结合律呢？</p>")
            continue
        if i == 31:
            para("如图 6.2-7（1），作 %s=%s，%s=%s，以 <i>AB</i>，<i>AD</i> 为邻边作"
                 "□<i>ABCD</i>，容易发现 %s=%s，%s=%s，故 %s=%s+%s=%s+%s．又 "
                 "%s=%s+%s=%s+%s，所以 %s+%s=%s+%s．"
                 % (_v("A", "B"), _vb("a"), _v("A", "D"), _vb("b"),
                    _v("B", "C"), _vb("b"), _v("D", "C"), _vb("a"),
                    _v("A", "C"), _v("A", "B"), _v("B", "C"), _vb("a"), _vb("b"),
                    _v("A", "C"), _v("A", "D"), _v("D", "C"), _vb("b"), _vb("a"),
                    _vb("a"), _vb("b"), _vb("b"), _vb("a")))
            continue
        if i == 32:
            raw(_figrow2([(16, (150, 449, 288, 518), "f627a.png", 220, ""),
                          (16, (382, 398, 476, 518), "f627b.png", 150, "")]))
            continue
        if i == 33:
            raw('<p class="subrow wide"><span>（1）</span><span>（2）</span></p>')
            continue
        if i == 34:
            raw('<p class="figcap">图 6.2-7</p>')
            continue
        if i == 35:
            # 一句问 + 行末公式，教材排成「一句话 + 居中公式」
            para("由图 6.2-7（2），你能否验证")
            eq("（%s+%s）+%s=%s+（%s+%s）？"
               % (_vb("a"), _vb("b"), _vb("c"), _vb("a"), _vb("b"), _vb("c")))
            continue
        if i == 36:
            para("综上所述，向量的加法满足交换律和结合律．")
            continue

        # ── 例 2：渡船（图 6.2-8 实景照片绕排）──────────────────────────────
        if i == 37:
            raw('<div class="example">'
                + _side2(16, (351, 628, 533, 716), "f628.png", "图 6.2-8", 290)
                + '<p><span class="no">例 2</span><span class="stem">长江两岸之间没有大桥的'
                  '地方，常常通过轮渡进行运输．如图 6.2-8，一艘船从长江南岸 <i>A</i> 地出发，'
                  '垂直于对岸航行，航行速度的大小为 15 km/h，同时江水的速度为向东 6 km/h．'
                  '</span></p></div>')
            continue
        if i in (38, 39):
            continue                                   # 图 6.2-8 已在 i==37 浮动
        if i == 40:
            item("（1）用向量表示江水速度、船速以及船实际航行的速度；")
            continue
        if i == 41:
            item("（2）求船实际航行的速度的大小（结果保留小数点后一位）与方向（用与江水速度"
                 "间的夹角表示，精确到 1°）．")
            continue
        if i == 42:
            continue                                   # 只剩两个箭头碎片
        if i == 43:
            raw(_side2(17, (447, 92, 500, 183), "f629.png", "图 6.2-9", 75)
                + '<p class="sol"><span class="lead">解：</span>（1）如图 6.2-9．%s 表示船速，'
                  '%s 表示江水速度，以 <i>AD</i>，<i>AB</i> 为邻边作□<i>ABCD</i>，则 %s 表示'
                  '船实际航行的速度．</p>'
                  % (_v("A", "D"), _v("A", "B"), _v("A", "C")))
            continue
        if i in (45, 46):
            continue                                   # 图 6.2-9 已在 i==43 浮动
        if i == 44:
            item("（2）在 Rt△<i>ABC</i> 中，%s=6，%s=15，于是"
                 % (_vm("A", "B"), _vm("B", "C")))
            eq("%s=%s=%s=%s≈16.2．"
               % (_vm("A", "C"),
                  _sq("%s<sup>2</sup>+%s<sup>2</sup>" % (_vm("A", "B"), _vm("B", "C"))),
                  _sq("6<sup>2</sup>+15<sup>2</sup>"), _sq("261")))
            continue
        if i == 47:
            para("因为 tan∠<i>CAB</i>=%s=%s，所以利用计算工具可得 ∠<i>CAB</i>≈68°．"
                 % (_frac(_vm("B", "C"), _vm("A", "B")), _frac("5", "2")))
            continue
        if i == 48:
            continue                                   # 这块是正文行里的矢量簇，被误判成 figure
        if i == 49:
            para("因此，船实际航行速度的大小约为 16.2 km/h，方向与江水速度间的夹角约为 68°．")
            continue

        # ── 练习 ────────────────────────────────────────────────────────
        if i == 50:
            raw('<h2 class="practice">练习</h2>')      # 绿条「练习」在文本层整块缺失
            item("1．如图，在下列各小题中，已知向量 %s，%s，分别用两种方法求作向量 %s+%s．"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 51:
            # 四个小图连同 (1)(2)(3)(4) 一起裁（标号位置就是题意的一部分，逐张对齐还不如原样）
            raw('<figure class="fig"><img src="%s" style="width:650px" alt="第 1 题"></figure>'
                % _crop(17, (104, 343, 508, 407), "f62q1.png", pad=2))
            raw('<p class="figcap">（第 1 题）</p>')
            continue
        if i == 52:
            item("2．当向量 %s，%s 满足什么条件时，|%s+%s|=|%s|－|%s|（或 |%s|－|%s|）？"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b"), _vb("a"), _vb("b"),
                    _vb("b"), _vb("a")))
            continue
        if i == 53:
            item("3．根据图示填空：")
            continue
        if i == 54:
            raw(_side2(17, (427, 420, 528, 505), "f62q3.png", "（第 3 题）", 157))
            item('（1）%s+%s=<span class="fill fill5"></span>；' % (_vb("a"), _vb("b")))
            continue
        if i == 55:
            item('（2）%s+%s=<span class="fill fill5"></span>；' % (_vb("c"), _vb("d")))
            continue
        if i == 56:
            continue                                   # 第 3 题图已在 i==54 浮动
        if i == 57:
            item('（3）%s+%s+%s=<span class="fill fill5"></span>；'
                 % (_vb("a"), _vb("b"), _vb("d")))
            continue
        if i == 58:
            item('（4）%s+%s+%s=<span class="fill fill5"></span>．'
                 % (_vb("c"), _vb("d"), _vb("e")))
            continue
        if i == 59:
            raw(_side2(17, (407, 533, 529, 609), "f62q4.png", "（第 4 题）", 191))
            item("4．如图，四边形 <i>ABCD</i> 是平行四边形，点 <i>P</i> 在 <i>CD</i> 上，"
                 "判断下列各式是否正确（正确的在括号内打“√”，错误的打“×”）．")
            continue
        if i == 60:
            item("（1）%s+%s=%s．（&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;）"
                 % (_v("D", "A"), _v("D", "P"), _v("P", "A")))
            continue
        if i == 61:
            continue                                   # 第 4 题图已在 i==59 浮动
        if i == 62:
            item("（2）%s+%s+%s=%s．（&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;）"
                 % (_v("D", "A"), _v("A", "B"), _v("B", "P"), _v("D", "P")))
            continue
        if i == 63:
            item("（3）%s+%s+%s=%s．（&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;）"
                 % (_v("A", "B"), _v("B", "C"), _v("C", "P"), _v("P", "A")))
            continue
        if i == 64:
            item("5．有一条东西向的小河，一艘小船从河南岸的渡口出发渡河．小船航行速度的大小为 "
                 "15 km/h，方向为北偏西 30°，水流的速度为向东 7.5 km/h，求小船实际航行速度"
                 "的大小与方向．")
            continue
    return out


def _reshape_62(blocks):
    """6.2 平面向量的运算（书内页 14–31）。四小节各自成形，末段是习题 6.2。
    块边界按小节标题与「习题 6.2」的块号切：6.2.1 = 0–64、6.2.2 = 65–96、
    6.2.3 = 97–158、6.2.4 = 159–257、习题 = 258–末尾。"""
    out = _reshape_621(blocks[:65])
    out += _reshape_622(blocks)      # 传整节、按绝对块号分支，切片会让 i==65 全部落空
    out += _reshape_623(blocks)
    out += _reshape_624(blocks)
    out += _reshape_62x(blocks)
    return out


def _reshape_622(blocks):
    """6.2.2 向量的减法运算（书内页 11–13）。

    这一节的坏法：
    - 「平行四边形符号 □」与「∥」都丢字（「在四边形OCAB中，OB瓚CA」、`<sub>-</sub>形`），
      按原页重写；`-(-a)` 里的括号在文本层被拆成上下标，也一并改回。
    - 图 6.2-11 是三幅（向量 a、向量 b、三角形 OAB），抽取只给了右边那一幅，
      按原页整条裁；图 6.2-12 的两幅与 (1)(2) 标号粘在一起，按矩形分开裁、标号留在图里。
    - 作图题 2 的空格被抽成一个伪分式（空白 / a+b），按原页两行五空重排。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(cls, tag, inner):
        raw('<div class="box %s"><div class="tag">%s</div>%s</div>' % (cls, tag, inner))

    for i, b in enumerate(blocks):
        if i == 65:
            raw(_h2crop(18, (60, 50, 285, 96), "h622.png"))
            continue
        if i == 66:
            box("think", "思考",
                "<p>在数的运算中，减法是加法的逆运算，其运算法则是“减去一个数等于加上这个数"
                "的相反数”．类比数的减法，向量的减法与加法有什么关系？如何定义向量的减法法则？</p>")
            continue
        if i == 67:
            para("与数 <i>x</i> 的相反数是－<i>x</i> 类似，我们规定，与向量 %s 长度相等、"
                 "方向相反的向量，叫做 %s 的%s，记作－%s．由于方向反转两次仍回到原来的方向，"
                 "因此 %s 和－%s 互为相反向量，于是"
                 % (_vb("a"), _vb("a"), _kw("相反向量"), _vb("a"), _vb("a"), _vb("a")))
            eq("－（－%s）=%s．" % (_vb("a"), _vb("a")))
            continue
        if i == 68:
            para("我们规定，零向量的相反向量仍是零向量．")
            continue
        if i == 69:
            para("由两个向量和的定义易知")
            eq("%s+（－%s）=（－%s）+%s=%s，"
               % (_vb("a"), _vb("a"), _vb("a"), _vb("a"), _vb("0")))
            para("即任意向量与其相反向量的和是零向量．这样，如果 %s，%s 互为相反向量，那么"
                 % (_vb("a"), _vb("b")))
            eq("%s=－%s，%s=－%s，%s+%s=%s．"
               % (_vb("a"), _vb("b"), _vb("b"), _vb("a"), _vb("a"), _vb("b"), _vb("0")))
            continue
        if i == 70:
            para("向量 %s 加上 %s 的相反向量，叫做 %s 与 %s 的差，即"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            eq("%s－%s=%s+（－%s）．"
               % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 71:
            para("求两个向量差的运算叫做%s．" % _kw("向量的减法"))
            continue
        if i == 72:
            para("我们看到，向量的减法可以转化为向量的加法来进行：减去一个向量相当于加上"
                 "这个向量的相反向量．")
            continue
        if i == 73:
            box("explore", "探究", "<p>向量减法的几何意义是什么？</p>")
            continue
        if i == 74:
            raw(_side2(18, (410, 598, 539, 710), "f6210.png", "图 6.2-10", 209))
            para("如图 6.2-10，设 %s=%s，%s=%s，%s=－%s，连接 <i>AB</i>，由向量减法的"
                 "定义知"
                 % (_v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"),
                    _v("O", "D"), _vb("b")))
            eq("%s－%s=%s+（－%s）=%s+%s=%s．"
               % (_vb("a"), _vb("b"), _vb("a"), _vb("b"),
                  _v("O", "A"), _v("O", "D"), _v("O", "C")))
            continue
        if i == 75:
            para("在四边形 <i>OCAB</i> 中，<i>OB</i>∥<i>CA</i>，所以 <i>OCAB</i> 是平行四边形．"
                 "所以")
            eq("%s=%s=%s－%s．" % (_v("B", "A"), _v("O", "C"), _vb("a"), _vb("b")))
            continue
        if i in (76, 77):
            continue                                   # 图 6.2-10 已在 i==74 浮动
        if i == 78:
            para("由此，我们得到 %s－%s 的作图方法．" % (_vb("a"), _vb("b")))
            para("如图 6.2-11，已知向量 %s，%s，在平面内任取一点 <i>O</i>，作 %s=%s，"
                 "%s=%s，则 %s=%s－%s．即 %s－%s 可以表示为从向量 %s 的终点指向向量 %s 的"
                 "终点的向量，这是向量减法的几何意义．"
                 % (_vb("a"), _vb("b"), _v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"),
                    _v("B", "A"), _vb("a"), _vb("b"), _vb("a"), _vb("b"),
                    _vb("b"), _vb("a")))
            continue
        if i == 79:
            # 三幅挤在同一行、原页图注只在三角形下方居中，整条裁
            raw('<figure class="fig"><img src="%s" style="width:418px" alt="图 6.2-11"></figure>'
                % _crop(19, (152, 95, 410, 168), "f6211.png", pad=2))
            raw('<p class="figcap">图 6.2-11</p>')
            continue
        if i == 80:
            box("think", "思考",
                '<p class="sub">（1）在图 6.2-11 中，如果从 %s 的终点到 %s 的终点作向量，'
                '那么所得向量是什么？</p>'
                '<p class="sub">（2）如果改变图 6.2-11 中向量 %s 的方向，使 %s∥%s，'
                '怎样作出 %s－%s 呢？</p>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 81:
            raw('<div class="example"><p><span class="no">例 3</span><span class="stem">'
                '如图 6.2-12（1），已知向量 %s，%s，%s，%s，求作向量 %s－%s，%s－%s．'
                '</span></p></div>'
                % (_vb("a"), _vb("b"), _vb("c"), _vb("d"),
                   _vb("a"), _vb("b"), _vb("c"), _vb("d")))
            continue
        if i == 82:
            # 题干块里混着「（1）（2）」与一个伪分式（BD / c-d），按原页拆成
            # 「两幅图 + 图注 + 作法 + 两行结果」
            raw(_figrow2([(19, (162, 310, 278, 430), "f6212a.png", 188, ""),
                          (19, (314, 310, 420, 430), "f6212b.png", 172, "")]))
            raw('<p class="figcap">图 6.2-12</p>')
            raw('<p class="sub"><b>作法：</b>如图 6.2-12（2），在平面内任取一点 <i>O</i>，'
                '作 %s=%s，%s=%s，%s=%s，%s=%s．则</p>'
                % (_v("O", "A"), _vb("a"), _v("O", "B"), _vb("b"),
                   _v("O", "C"), _vb("c"), _v("O", "D"), _vb("d")))
            eq("%s=%s－%s，" % (_v("B", "A"), _vb("a"), _vb("b")))
            eq("%s=%s－%s．" % (_v("D", "C"), _vb("c"), _vb("d")))
            continue
        if i in (83, 84):
            continue                                   # 图 6.2-12 已在 i==82 排好
        if i == 85:
            raw('<div class="example">'
                + _side2(19, (406, 544, 535, 620), "f6213.png", "图 6.2-13", 200)
                + '<p><span class="no">例 4</span><span class="stem">如图 6.2-13，在□<i>ABCD</i> '
                  '中，%s=%s，%s=%s，你能用 %s，%s 表示向量 %s，%s 吗？</span></p></div>'
                  % (_v("A", "B"), _vb("a"), _v("A", "D"), _vb("b"),
                     _vb("a"), _vb("b"), _v("A", "C"), _v("D", "B")))
            continue
        if i == 86:
            raw('<p class="sol"><span class="lead">解：</span>由向量加法的平行四边形法则，'
                '我们知道</p>')
            eq("%s=%s+%s．" % (_v("A", "C"), _vb("a"), _vb("b")))
            continue
        if i in (87, 88):
            continue                                   # 图 6.2-13 已在 i==85 浮动
        if i == 89:
            para("同样，由向量的减法，知")
            eq("%s=%s－%s=%s－%s．"
               % (_v("D", "B"), _v("A", "B"), _v("A", "D"), _vb("a"), _vb("b")))
            continue
        if i == 90:
            raw('<h2 class="practice">练习</h2>')
            item("1．如下图，在各小题中，已知 %s，%s，分别求作 %s－%s．"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 91:
            raw('<figure class="fig"><img src="%s" style="width:688px" alt="第 1 题"></figure>'
                % _crop(20, (105, 50, 528, 140), "f62q1b.png", pad=2))
            raw('<p class="figcap">（第 1 题）</p>')
            continue
        if i == 92:
            continue                                   # 四小图的 (1)(2)(3)(4) 已在裁图内
        if i == 93:
            item("2．填空：")
            continue
        if i == 94:
            raw('<p class="sub">%s－%s=<span class="fill fill5"></span>；'
                '%s－%s=<span class="fill fill5"></span>；'
                '%s－%s=<span class="fill fill5"></span>；</p>'
                % (_v("A", "B"), _v("A", "D"), _v("B", "A"), _v("B", "C"),
                   _v("B", "C"), _v("B", "A")))
            raw('<p class="sub">%s－%s=<span class="fill fill5"></span>；'
                '%s－%s=<span class="fill fill5"></span>．</p>'
                % (_v("O", "D"), _v("O", "A"), _v("O", "A"), _v("O", "B")))
            continue
        if i == 95:
            item("3．作图验证：－（%s+%s）=－%s－%s．"
                 % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 96:
            # 这块黄框旁注在原页右栏、与 6.2.3 开头的段落并排，交给 6.2.3 处理
            continue
    return out


def _reshape_623(blocks):
    """6.2.3 向量的数乘运算（书内页 13–16）。

    这一节的坏法：
    - 3a / -3a 的模全丢（`3a=3a`），文字里还插着三个伪分式（`aaa/OABC`、`aaa/NMP`），
      按原页逐句重写。
    - 运算律 (1)(2)(3) 在教材里是一个描边框，抽取成 figure；旁注「你能证明这些运算律吗？」
      是右侧黄框。两者版面并排，用一个 flex 行同时排。
    - 例 6 的 1/2 分数被拆成 `-12A→`、`<span class="frac">1/2</span>` 混排，四处全走 `_frac`。
    - 例 8 的方程组被抽成 `{{t+…=0，` 加一个 figure 大括号，改用 `_sys`。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(cls, tag, inner):
        raw('<div class="box %s"><div class="tag">%s</div>%s</div>' % (cls, tag, inner))

    def note(txt):
        raw('<aside class="note"><b>想一想</b>%s</aside>' % txt)

    A, B = _vb("a"), _vb("b")
    half = lambda x: _frac("1", "2") + x

    for i, b in enumerate(blocks):
        if i == 97:
            raw(_h2crop(20, (65, 268, 258, 306), "h623.png"))
            continue
        if i == 98:
            box("explore", "探究",
                "<p>已知非零向量 %s，作出 %s+%s+%s 和（－%s）+（－%s）+（－%s）．"
                "它们的长度和方向分别是怎样的？</p>"
                % (A, A, A, A, A, A, A))
            continue
        if i == 99:
            para("如图 6.2-14，%s=%s+%s+%s=%s+%s+%s．类比数的乘法，我们把 "
                 "%s+%s+%s 记作 3%s，即 %s=3%s．显然 3%s 的方向与 %s 的方向相同，"
                 "3%s 的长度是 %s 的长度的 3 倍，即 %s=3%s．"
                 % (_v("O", "C"), _v("O", "A"), _v("A", "B"), _v("B", "C"),
                    A, A, A, A, A, A, A, _v("O", "C"), A, A, A, A, A,
                    _m("3" + A), _m(A)))
            raw(_side2(20, (391, 414, 528, 517), "f6214.png", "", 222, "图 6.2-14"))
            para("类似地，由图 6.2-14 可知，%s=%s+%s+%s=（－%s）+（－%s）+（－%s），"
                 "我们把（－%s）+（－%s）+（－%s）记作－3%s，即 %s=－3%s．显然－3%s 的"
                 "方向与 %s 的方向相反，－3%s 的长度是 %s 的长度的 3 倍，即 %s=3%s．"
                 % (_v("P", "N"), _v("P", "Q"), _v("Q", "M"), _v("M", "N"),
                    A, A, A, A, A, A, A, _v("P", "N"), A, A, A, A, A,
                    _m("－3" + A), _m(A)))
            continue
        if i in (100, 101, 102, 103):
            continue                                   # 图 6.2-14 已在 i==99 浮动
        if i == 104:
            para("一般地，我们规定实数 λ 与向量 %s 的积是一个向量，这种运算叫做%s"
                 "（scalar multiplication of vectors），记作 λ%s，它的长度与方向规定如下："
                 % (A, _kw("向量的数乘"), A))
            continue
        if i == 105:
            item("（1）%s=%s；" % (_m("λ" + A), _m("λ") + _m(A)))
            continue
        if i == 106:
            item("（2）当 λ&gt;0 时，λ%s 的方向与 %s 的方向相同；当 λ&lt;0 时，λ%s 的方向"
                 "与 %s 的方向相反．" % (A, A, A, A))
            continue
        if i == 107:
            para("由（1）可知，当 λ=0 时，λ%s=%s．" % (A, _vb("0")))
            continue
        if i == 108:
            para("由（1）（2）可知，（－1）%s=－%s．" % (A, A))
            note("<p>你对零向量、相反向量有什么新的认识？</p>")
            continue
        if i == 109:
            box("think", "思考",
                "<p>如果把非零向量 %s 的长度伸长到原来的 3.5 倍，方向不变得到向量 %s，"
                "向量 %s 该如何表示？向量 %s，%s 之间的关系怎样？</p>" % (A, B, B, A, B))
            continue
        if i == 110:
            para("根据实数与向量的积的定义，可以验证下面的运算律是成立的．")
            para("设 λ，μ 为实数，那么")
            continue
        if i == 111:
            continue                                   # 黄框与 114 的描边框并排，见 i==114
        if i in (112, 113):
            continue                                   # 三条运算律在 i==114 一起排
        if i == 114:
            raw('<div class="lawnote"><div class="lawbox">'
                '<p>（1）λ（μ%s）=（λμ）%s；</p>'
                '<p>（2）（λ+μ）%s=λ%s+μ%s；</p>'
                '<p>（3）λ（%s+%s）=λ%s+λ%s．</p></div>'
                '<aside class="note"><b>想一想</b><p>你能证明这些运算律吗？</p></aside>'
                '</div>'
                % (A, A, A, A, A, A, B, A, B))
            continue
        if i == 115:
            para("特别地，我们有")
            continue
        if i == 116:
            eq("（－λ）%s=－（λ%s）=λ（－%s），" % (A, A, A))
            eq("λ（%s－%s）=λ%s－λ%s．" % (A, B, A, B))
            para("向量的加、减、数乘运算统称为%s．向量线性运算的结果仍是向量．"
                 "对于任意向量 %s，%s，以及任意实数 λ，μ<sub>1</sub>，μ<sub>2</sub>，恒有"
                 % (_kw("向量的线性运算"), A, B))
            eq("λ（μ<sub>1</sub>%s±μ<sub>2</sub>%s）=λμ<sub>1</sub>%s±λμ<sub>2</sub>%s．"
               % (A, B, A, B))
            continue
        if i == 117:
            raw('<div class="example"><p><span class="no">例 5</span>'
                '<span class="stem">计算：</span></p></div>')
            continue
        if i == 118:
            raw('<p class="sub"><span class="qcol">（1）（－3）×4%s；</span>'
                '<span class="qcol">（2）3（%s+%s）－2（%s－%s）－%s；</span></p>'
                % (A, A, B, A, B, A))
            continue
        if i == 119:
            item("（3）（2%s+3%s－%s）－（3%s－2%s+%s）．" % (A, B, _vb("c"), A, B, _vb("c")))
            continue
        if i == 120:
            raw('<p class="sol"><span class="lead">解：</span>（1）原式=（－3×4）%s=－12%s；'
                '</p>' % (A, A))
            continue
        if i == 121:
            raw('<p class="sol">（2）原式=3%s+3%s－2%s+2%s－%s=5%s；</p>'
                % (A, B, A, B, A, B))
            continue
        if i == 122:
            raw('<p class="sol">（3）原式=2%s+3%s－%s－3%s+2%s－%s</p>' % (A, B, _vb("c"), A, B, _vb("c")))
            raw('<p class="eq">=－%s+5%s－2%s．</p>' % (A, B, _vb("c")))
            continue
        if i == 123:
            raw('<div class="example">'
                + _side2(21, (415, 585, 528, 656), "f6215.png", "图 6.2-15", 183)
                + '<p><span class="no">例 6</span><span class="stem">如图 6.2-15，□<i>ABCD</i> '
                  '的两条对角线相交于点 <i>M</i>，且 %s=%s，%s=%s，用 %s，%s 表示 %s，'
                  '%s，%s 和 %s．</span></p></div>'
                  % (_v("A", "B"), A, _v("A", "D"), B, A, B,
                     _v("M", "A"), _v("M", "B"), _v("M", "C"), _v("M", "D")))
            continue
        if i == 124:
            raw('<p class="sol"><span class="lead">解：</span>在□<i>ABCD</i> 中，</p>')
            eq("%s=%s+%s=%s+%s，" % (_v("A", "C"), _v("A", "B"), _v("A", "D"), A, B))
            eq("%s=%s－%s=%s－%s．" % (_v("D", "B"), _v("A", "B"), _v("A", "D"), A, B))
            continue
        if i in (125, 126):
            continue                                   # 图 6.2-15 已在 i==123 浮动
        if i == 127:
            h = _frac("1", "2")
            mi = lambda x: "－" + h + x
            para("由平行四边形的两条对角线互相平分，得")
            eq(_v("M", "A") + "=" + mi(_v("A", "C")) + "=" + mi("（" + A + "+" + B + "）")
               + "=" + mi(A) + mi(B) + "，")
            eq(_v("M", "B") + "=" + h + _v("D", "B") + "=" + h + "（" + A + "－" + B + "）="
               + h + A + mi(B) + "，")
            eq(_v("M", "C") + "=" + h + _v("A", "C") + "=" + h + A + "+" + h + B + "，")
            eq(_v("M", "D") + "=" + mi(_v("D", "B")) + "=" + mi(A) + "+" + h + B + "．")
            continue
        if i == 128:
            raw('<h2 class="practice">练习</h2>')
            item("1．任画一向量 %s，分别求作向量 %s=4%s，%s=－4%s．"
                 % (_vb("e"), A, _vb("e"), B, _vb("e")))
            continue
        if i == 129:
            item("2．点 <i>C</i> 在线段 <i>AB</i> 上，且 %s=%s，则 %s=%s%s，"
                 "%s=%s%s．"
                 % (_frac(_v("A", "C"), _v("C", "B")), _frac("5", "2"),
                    _v("A", "C"), '<span class="fill fill5"></span>', _v("A", "B"),
                    _v("B", "C"), '<span class="fill fill5"></span>', _v("A", "B")))
            continue
        if i == 130:
            item("3．把下列各小题中的向量 %s 表示为实数与向量 %s 的积：" % (B, A))
            continue
        if i == 131:
            raw('<p class="sub"><span class="qcol">（1）%s=3%s，%s=6%s；</span>'
                '<span class="qcol">（2）%s=8%s，%s=－14%s；</span></p>'
                % (A, _vb("e"), B, _vb("e"), A, _vb("e"), B, _vb("e")))
            continue
        if i == 132:
            raw('<p class="sub"><span class="qcol">（3）%s=－%s%s，%s=%s%s；</span>'
                '<span class="qcol">（4）%s=－%s%s，%s=－%s%s．</span></p>'
                % (A, _frac("2", "3"), _vb("e"), B, _frac("1", "3"), _vb("e"),
                   A, _frac("3", "4"), _vb("e"), B, _frac("2", "3"), _vb("e")))
            continue
        if i == 133:
            box("explore", "探究",
                "<p>引入向量数乘运算后，你能发现实数与向量的积与原向量之间的位置关系吗？</p>")
            continue
        if i == 134:
            para("可以发现，实数与向量的积与原向量共线．")
            para("事实上，对于向量 %s（%s≠%s），%s，如果有一个实数 λ，使 %s=λ%s，"
                 "那么由向量数乘的定义可知 %s 与 %s 共线．"
                 % (A, A, _vb("0"), B, B, A, A, B))
            continue
        if i == 135:
            para("反过来，已知向量 %s 与 %s 共线，且向量 %s 的长度是向量 %s 的长度的 μ 倍，"
                 "即 %s=μ%s，那么当 %s 与 %s 同方向时，有 %s=μ%s；当 %s 与 %s 反方向时，"
                 "有 %s=－μ%s．"
                 % (A, B, B, A, _m(B), _m(A), A, B, B, A, A, B, B, A))
            continue
        if i == 136:
            para("综上，我们有如下定理：")
            raw('<p class="thm">向量 %s（%s≠%s）与 %s 共线的充要条件是：存在唯一一个'
                '实数 λ，使 %s=λ%s．</p>' % (A, A, _vb("0"), B, B, A))
            continue
        if i == 137:
            para("根据这一定理，设非零向量 %s 位于直线 <i>l</i> 上，那么对于直线 <i>l</i> 上的"
                 "任意一个向量 %s，都存在唯一的一个实数 λ，使 %s=λ%s．也就是说，位于同一直线"
                 "上的向量可以由位于这条直线上的一个非零向量表示．" % (A, B, B, A))
            continue
        if i == 138:
            raw('<div class="example">'
                + _side2(22, (452, 626, 514, 716), "f6216.png", "", 94, "图 6.2-16")
                + '<p><span class="no">例 7</span><span class="stem">如图 6.2-16，已知任意两个'
                  '非零向量 %s，%s，试作 %s=%s+%s，%s=%s+2%s，%s=%s+3%s．猜想 <i>A</i>，'
                  '<i>B</i>，<i>C</i> 三点之间的位置关系，并证明你的猜想．</span></p></div>'
                  % (A, B, _v("O", "A"), A, B, _v("O", "B"), A, B, _v("O", "C"), A, B))
            continue
        if i == 139:
            para("<b>分析：</b>判断三点之间的位置关系，主要是看这三点是否共线，为此只要看其中"
                 "一点是否在另两点所确定的直线上．在本题中，应用向量知识判断 <i>A</i>，<i>B</i>，"
                 "<i>C</i> 三点是否共线，可以通过判断向量 %s，%s 是否共线，即是否存在 λ，"
                 "使 %s=λ%s 成立．"
                 % (_v("A", "C"), _v("A", "B"), _v("A", "C"), _v("A", "B")))
            continue
        if i == 140:
            raw('<p class="sol"><span class="lead">解：</span>分别作向量 %s，%s，%s，'
                '过点 <i>A</i>，<i>C</i> 作直线 <i>AC</i>（图 6.2-17）．观察发现，不论向量 '
                '%s，%s 怎样变化，点 <i>B</i> 始终在直线 <i>AC</i> 上，猜想 <i>A</i>，'
                '<i>B</i>，<i>C</i> 三点共线．</p>'
                % (_v("O", "A"), _v("O", "B"), _v("O", "C"), A, B))
            raw(_side2(23, (428, 45, 528, 208), "f6217.png", "图 6.2-17", 163))
            continue
        if i == 141:
            para("事实上，因为")
            continue
        if i == 142:
            eq("%s=%s－%s=%s+2%s－（%s+%s）=%s，"
               % (_v("A", "B"), _v("O", "B"), _v("O", "A"), A, B, A, B, B))
            eq("%s=%s－%s=%s+3%s－（%s+%s）=2%s，"
               % (_v("A", "C"), _v("O", "C"), _v("O", "A"), A, B, A, B, B))
            para("所以 %s=2%s．" % (_v("A", "C"), _v("A", "B")))
            para("因此，<i>A</i>，<i>B</i>，<i>C</i> 三点共线．")
            continue
        if i in (143, 144):
            continue                                   # 图 6.2-17 已在 i==140 浮动
        if i == 145:
            continue                                   # 「因此…三点共线」已并入 i==142
        if i == 146:
            raw('<div class="example"><p><span class="no">例 8</span><span class="stem">'
                '已知 %s，%s 是两个不共线的向量，向量 %s－<i>t</i>%s，%s%s－%s%s 共线，'
                '求实数 <i>t</i> 的值．</span></p></div>'
                % (A, B, B, A, half(""), A, _frac("3", "2"), B))
            continue
        if i == 147:
            raw('<p class="sol"><span class="lead">解：</span>由 %s，%s 不共线，易知向量 '
                '%s%s－%s%s 为非零向量．由向量 %s－<i>t</i>%s，%s%s－%s%s 共线，可知存在实数 '
                'λ，使得</p>'
                % (A, B, half(""), A, _frac("3", "2"), B, B, A, half(""), A,
                   _frac("3", "2"), B))
            eq("%s－<i>t</i>%s=λ（%s%s－%s%s），"
               % (B, A, half(""), A, _frac("3", "2"), B))
            continue
        if i == 148:
            para("即")
            eq("（<i>t</i>+%sλ）%s=（%sλ+1）%s．"
               % (_frac("1", "2"), A, _frac("3", "2"), B))
            continue
        if i == 149:
            h = _frac("1", "2")
            big = ('<span class="frac big"><span class="fn">'
                   + _frac_sm("3", "2") + "λ+1</span><span class=\"fd\"><i>t</i>+"
                   + _frac_sm("1", "2") + "λ</span></span>")
            para("由 %s，%s 不共线，必有 <i>t</i>+%sλ=%sλ+1=0．"
                 % (A, B, h, _frac("3", "2")))
            eq("否则，不妨设 <i>t</i>+%sλ≠0，则 %s=%s%s．" % (h, A, big, B))
            para("由两个向量共线的充要条件知，%s，%s 共线，与已知矛盾．" % (A, B))
            continue
        if i == 150:
            continue                                   # 方程组的大括号走 _sys，见 i==151
        if i == 151:
            raw('<p class="eqr"><span class="lbl">由</span><span class="rhs">'
                + _sys(["<i>t</i>+" + _frac("1", "2") + "λ=0，",
                        _frac("3", "2") + "λ+1=0，"])
                + "解得 <i>t</i>=" + _frac("1", "3") + "．</span></p>")
            para("因此，当向量 %s－<i>t</i>%s，%s%s－%s%s 共线时，<i>t</i>=%s．"
                 % (B, A, half(""), A, _frac("3", "2"), B, _frac("1", "3")))
            continue
        if i == 152:
            raw('<h2 class="practice">练习</h2>')
            item("1．判断下列各小题中的向量 %s 与 %s 是否共线：" % (A, B))
            continue
        if i == 153:
            raw('<p class="sub"><span class="qcol">（1）%s=－2%s，%s=2%s；</span>'
                '<span class="qcol">（2）%s=%s<sub>1</sub>－%s<sub>2</sub>，'
                '%s=－2%s<sub>1</sub>+2%s<sub>2</sub>．</span></p>'
                % (A, _vb("e"), B, _vb("e"), A, _vb("e"), _vb("e"),
                   B, _vb("e"), _vb("e")))
            continue
        if i == 154:
            item("2．化简：")
            continue
        if i == 155:
            item("（1）5（3%s－2%s）+4（2%s－3%s）；" % (A, B, B, A))
            item("（2）%s（%s－2%s）－%s（3%s－2%s）－%s（%s－%s）；"
                 % (_frac("1", "3"), A, B, _frac("1", "4"), A, B,
                    _frac("1", "2"), A, B))
            continue
        if i == 156:
            item("（3）（<i>x</i>+<i>y</i>）%s－（<i>x</i>－<i>y</i>）%s．" % (A, A))
            continue
        if i == 157:
            item("3．已知 %s<sub>1</sub>，%s<sub>2</sub> 是两个不共线的向量，%s=%s<sub>1</sub>－2%s<sub>2</sub>，"
                 "%s=2%s<sub>1</sub>+<i>k</i>%s<sub>2</sub>．若 %s 与 %s 是共线向量，"
                 "求实数 <i>k</i> 的值．"
                 % (_vb("e"), _vb("e"), A, _vb("e"), _vb("e"),
                    B, _vb("e"), _vb("e"), A, B))
            continue
        if i == 158:
            continue                                   # 6.2.4 的旁注（夹角记作〈a，b〉）
    return out


def _calc(lines, lead=""):
    """多行等号对齐的推导（教材「解：a·b=…，=…，=-10．」这种）。
    第一行顶格、「解：」直接挂在行首，后续行缩进到等号下面。"""
    pad = "&emsp;&emsp;" if not lead else "&emsp;&emsp;"
    body = "<br>".join(
        [pad + l if i else l for i, l in enumerate(lines)])
    return ('<p class="calc"><span class="lead">%s</span>'
            '<span class="eqblock">%s</span></p>' % (lead, body))


def _proj(ls, sub="1"):
    """投影向量 OM₁：箭头只盖住字母，下标 1 落在箭头外（教材就是这么排）。"""
    return _v(*ls) + "<sub>%s</sub>" % sub


def _reshape_624(blocks):
    """6.2.4 向量的数量积（书内页 17–22）。

    这一节的坏法是「模」整体丢失：`|a|=5` 抽成 `a=5`、`|a||b|cosθ` 抽成 `abcosθ`、
    `2/3π` 抽成 `23π`、`3/4π` 抽成 `34π`，约六十处。逐句按原页重写，模走 `_m`。
    另外 186–206 十来段正文被误判成 h2，也一并还原。

    版面：
    - 图 6.2-18/19/20/21/22 全部按矩形裁；图 6.2-21 三幅并排、标号留在图里。
    - 数量积定义、运算律 (1)(2)(3)、分配律证明各有一处描边框（教材浅色细框），走 `lawbox`。
    - p26 右侧两个旁注：橙框「如果 a·b=0…」走 `aside.note`，蓝框「a·a 常常记作 a²」走 `aside.tip`。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def eq(h):
        raw('<p class="eq">%s</p>' % h)

    def box(cls, tag, inner):
        raw('<div class="box %s"><div class="tag">%s</div>%s</div>' % (cls, tag, inner))

    def note(txt):
        raw('<aside class="note"><b>想一想</b>%s</aside>' % txt)

    A, B = _vb("a"), _vb("b")
    C3, E = _vb("c"), _vb("e")
    th = "<i>θ</i>"
    m = _m

    for i, b in enumerate(blocks):
        if i == 159:
            raw(_h2crop(24, (65, 56, 258, 94), "h624.png"))
            continue
        if i == 160:
            para("前面我们学习了向量的加、减运算．类比数的运算，出现了一个自然的问题："
                 "向量能否相乘？如果能，那么向量的乘法该怎样定义？")
            continue
        if i == 161:
            raw(_side2(24, (423, 112, 539, 180), "f6218.png", "图 6.2-18", 188))
            para("在物理课中我们学过功的概念．一般地，如果一个物体在力 %s 的作用下产生位移 "
                 "%s（图 6.2-18），那么力 %s 所做的功"
                 % (_vb("F"), _vb("s"), _vb("F")))
            eq("<i>W</i>=%s%s cos %s，" % (m(_vb("F")), m(_vb("s")), th))
            para("其中 %s 是 %s 与 %s 的夹角．" % (th, _vb("F"), _vb("s")))
            continue
        if i in (162, 163):
            continue                                   # 图 6.2-18 已在 i==161 浮动
        if i == 164:
            para("功是一个标量，它由力和位移两个向量来确定．这给我们一种启示，能否把“功”"
                 "看作两个向量“相乘”的结果呢？受此启发，我们引入向量“数量积”的概念．")
            continue
        if i == 165:
            para("因为力做功的计算公式中涉及力与位移的夹角，所以我们先要定义向量的夹角概念．")
            continue
        if i == 166:
            raw(_side2(24, (425, 288, 514, 390), "f6219.png", "图 6.2-19", 144))
            para("已知两个非零向量 %s，%s（图 6.2-19），<i>O</i> 是平面上的任意一点，作 "
                 "%s=%s，%s=%s，则∠<i>AOB</i>=%s（0≤%s≤π）叫做向量 %s 与 %s 的%s．"
                 % (A, B, _v("O", "A"), A, _v("O", "B"), B, th, th, A, B, _kw("夹角")))
            continue
        if i in (167, 168):
            continue                                   # 图 6.2-19 已在 i==166 浮动
        if i == 169:
            para("显然，当 %s=0 时，%s 与 %s 同向；当 %s=π 时，%s 与 %s 反向．"
                 % (th, A, B, th, A, B))
            para("如果 %s 与 %s 的夹角是 %s，我们说 %s 与 %s %s，记作 %s⊥%s．"
                 % (A, B, _frac("π", "2"), A, B, _kw("垂直"), A, B))
            continue
        if i == 170:
            para("已知两个非零向量 %s 与 %s，它们的夹角为 %s，我们把数量 %s%s cos %s 叫做"
                 "向量 %s 与 %s 的%s（或%s（inner product）），记作 %s·%s，即"
                 % (A, B, th, m(A), m(B), th, A, B,
                    _kw("数量积"), _kw("内积"), A, B))
            eq("%s·%s=%s%s cos %s．" % (A, B, m(A), m(B), th))
            raw('<aside class="tip"><p>%s，%s 的夹角记作〈%s，%s〉．</p></aside>'
                % (A, B, A, B))
            continue
        if i == 171:
            para("规定：零向量与任一向量的数量积为 %s．" % _vb("0"))
            continue
        if i == 172:
            para("对比向量的线性运算，我们发现，向量线性运算的结果是一个向量，而两个向量的"
                 "数量积是一个数量，这个数量的大小与两个向量的长度及其夹角有关．")
            continue
        if i == 173:
            raw('<div class="example"><p><span class="no">例 9</span><span class="stem">'
                '已知 %s=5，%s=4，%s 与 %s 的夹角 %s=%s，求 %s·%s．</span></p></div>'
                % (m(A), m(B), A, B, th, _frac("2π", "3"), A, B))
            continue
        if i in (174, 175):
            if i == 174:
                raw(_calc(["解：%s·%s=%s%s cos %s" % (A, B, m(A), m(B), th),
                           "=5×4×cos " + _frac("2π", "3"),
                           "=5×4×（－" + _frac("1", "2") + "）",
                           "=－10．"]))
            continue
        if i == 176:
            raw('<div class="example"><p><span class="no">例 10</span><span class="stem">'
                '设 %s=12，%s=9，%s·%s=－54√2，求 %s 与 %s 的夹角 %s．</span></p></div>'
                % (m(A), m(B), A, B, A, B, th))
            continue
        if i == 177:
            raw('<p class="sol"><span class="lead">解：</span>由 %s·%s=%s%s cos %s，得</p>'
                % (A, B, m(A), m(B), th))
            raw('<p class="eq">cos %s=%s=%s=－%s．</p>'
                % (th,
                   _frac("%s·%s" % (A, B), "%s%s" % (m(A), m(B))),
                   _frac("－54" + _sq("2"), "12×9"),
                   _frac(_sq("2"), "2")))
            continue
        if i == 178:
            para("因为 %s∈［0，π］，所以 %s=%s．" % (th, th, _frac("3π", "4")))
            continue
        if i == 179:
            para("如图 6.2-20（1），设 %s，%s 是两个非零向量，%s=%s，%s=%s，我们考虑如下的"
                 "变换：过 %s 的起点 <i>A</i> 和终点&nbsp;<i>B</i>，分别作 %s 所在直线的垂线，"
                 "垂足分别为 <i>A</i><sub>1</sub>，<i>B</i><sub>1</sub>，得到 %s，我们称上述"
                 "变换为向量 %s 向向量 %s %s（project），%s 叫做向量 %s 在向量 %s 上的"
                 "%s．"
                 % (A, B, _v("A", "B"), A, _v("C", "D"), B,
                    _v("A", "B"), _v("C", "D"), _proj(["A", "B"]),
                    A, B, _kw("投影"), _proj(["A", "B"]), A, B, _kw("投影向量")))
            raw(_figrow2([(25, (148, 276, 232, 420), "f6220a.png", 136, ""),
                          (25, (350, 312, 436, 420), "f6220b.png", 139, "")]))
            raw('<p class="figcap">图 6.2-20</p>')
            continue
        if i in (180, 181, 182):
            continue                                   # 图 6.2-20 已在 i==179 排好
        if i == 183:
            para("如图 6.2-20（2），我们可以在平面内任取一点 <i>O</i>，作 %s=%s，%s=%s．"
                 "过点 <i>M</i> 作直线 <i>ON</i> 的垂线，垂足为 <i>M</i><sub>1</sub>，则 %s "
                 "就是向量 %s 在向量 %s 上的投影向量．"
                 % (_v("O", "M"), A, _v("O", "N"), B,
                    _proj(["O", "M"]), A, B))
            continue
        if i in (184, 185):
            if i == 184:
                box("explore", "探究",
                    "<p>如图 6.2-20（2），设与 %s 方向相同的单位向量为 %s，%s 与 %s 的"
                    "夹角为 %s，那么 %s 与 %s，%s，%s 之间有怎样的关系？</p>"
                    % (B, E, A, B, th, _proj(["O", "M"]), E, A, th))
            continue
        if i == 186:
            para("显然，%s 与 %s 共线，于是" % (_proj(["O", "M"]), E))
            continue
        if i == 187:
            eq("%s=λ%s．" % (_proj(["O", "M"]), E))
            continue
        if i in (188, 189):
            if i == 188:
                para("下面我们探究 λ 与 %s，%s 的关系，进而给出 %s 的明确表达式．我们分 %s "
                     "为锐角、直角、钝角以及 %s=0，%s=π 等情况进行讨论．"
                     % (A, th, _proj(["O", "M"]), th, th, th))
            continue
        if i == 190:
            para("当 %s 为锐角（图 6.2-21（1））时，%s 与 %s 方向相同，λ=%s=%s cos %s，"
                 "所以" % (th, _proj(["O", "M"]), E, m(_proj(["O", "M"])), m(A), th))
            continue
        if i == 191:
            eq("%s=%s%s=%s cos %s %s；"
               % (_proj(["O", "M"]), m(_proj(["O", "M"])), E, m(A), th, E))
            continue
        if i == 192:
            para("当 %s 为直角（图 6.2-21（2））时，λ=0，所以" % th)
            continue
        if i == 193:
            eq("%s=%s=%s cos %s %s；"
               % (_proj(["O", "M"]), _vb("0"), m(A), _frac("π", "2"), E))
            continue
        if i == 195:
            para("当 %s 为钝角（图 6.2-21（3））时，%s 与 %s 方向相反，所以"
                 % (th, _proj(["O", "M"]), E))
            continue
        if i == 196:
            raw('<p class="eq"><span class="eqblock">λ=－%s=－%s cos∠<i>MOM</i><sub>1</sub><br>'
                '&emsp;&emsp;=－%s cos（π－%s）=%s cos %s，</span></p>'
                % (m(_proj(["O", "M"])), m(A), m(A), th, m(A), th))
            continue
        if i == 197:
            para("即")
            eq("%s=%s cos %s %s；" % (_proj(["O", "M"]), m(A), th, E))
            continue
        if i in (198, 199, 200, 201, 202):
            if i == 198:
                raw(_figrow2([(26, (122, 158, 206, 264), "f6221a.png", 136, ""),
                              (26, (250, 158, 332, 264), "f6221b.png", 133, ""),
                              (26, (373, 162, 482, 264), "f6221c.png", 176, "")]))
                raw('<p class="figcap">图 6.2-21</p>')
            continue
        if i == 203:
            para("当 %s=0 时，λ=%s，所以" % (th, m(A)))
            continue
        if i == 204:
            eq("%s=%s%s=%s cos 0 %s；" % (_proj(["O", "M"]), m(A), E, m(A), E))
            continue
        if i == 205:
            para("当 %s=π 时，λ=－%s，所以" % (th, m(A)))
            eq("%s=－%s%s=%s cos π %s．"
               % (_proj(["O", "M"]), m(A), E, m(A), E))
            continue
        if i == 206:
            para("从上面的讨论可知，对于任意的 %s∈［0，π］，都有" % th)
            eq("%s=%s cos %s %s．" % (_proj(["O", "M"]), m(A), th, E))
            continue
        if i == 207:
            box("explore", "探究",
                "<p>从上面的探究我们看到，两个非零向量 %s 与 %s 相互平行或垂直时，"
                "向量 %s 在向量 %s 上的投影向量具有特殊性．这时，它们的数量积又有怎样的"
                "特殊性？</p>" % (A, B, A, B))
            continue
        if i == 208:
            para("由向量数量积的定义，可以得到向量数量积的如下重要性质．")
            continue
        if i == 209:
            para("设 %s，%s 是非零向量，它们的夹角是 %s，%s 是与 %s 方向相同的单位向量，则"
                 % (A, B, th, E, B))
            item("（1）%s·%s=%s·%s=%s cos %s．" % (A, E, E, A, m(A), th))
            continue
        if i == 210:
            item("（2）%s⊥%s ⇔ %s·%s=0．" % (A, B, A, B))
            note("<p>如果 %s·%s=0，是否有 %s=%s，或 %s=%s？</p>"
                 % (A, B, A, _vb("0"), B, _vb("0")))
            continue
        if i == 211:
            raw('<p class="sub">（3）当 %s 与 %s 同向时，%s·%s=%s%s；当 %s 与 %s 反向时，'
                '%s·%s=－%s%s．特别地，%s·%s=%s<sup>2</sup> 或 %s=%s．</p>'
                % (A, B, A, B, m(A), m(B), A, B, A, B, m(A), m(B),
                   A, A, m(A), m(A), _sq("%s·%s" % (A, A))))
            raw('<aside class="tip"><p>%s·%s 常常记作 %s<sup>2</sup>．</p></aside>'
                % (A, A, A))
            continue
        if i == 212:
            continue                                   # 蓝框旁注已在 i==211 排好
        if i == 213:
            para("此外，由 %s≤1 还可以得到" % m("cos " + th))
            item("（4）%s≤%s%s．" % (m("%s·%s" % (A, B)), m(A), m(B)))
            continue
        if i == 214:
            raw('<h2 class="practice">练习</h2>')
            item("1．已知 %s=8，%s=6，%s 和 %s 的夹角是 60°，求 %s·%s．"
                 % (m(_vb("p")), m(_vb("q")), _vb("p"), _vb("q"), _vb("p"), _vb("q")))
            continue
        if i == 215:
            item("2．已知△<i>ABC</i> 中，%s=%s，%s=%s，当 %s·%s&lt;0 或 %s·%s=0 时，"
                 "试判断△<i>ABC</i> 的形状．"
                 % (_v("A", "B"), A, _v("A", "C"), B, A, B, A, B))
            continue
        if i == 216:
            item("3．已知 %s=6，%s 为单位向量，当向量 %s，%s 的夹角 %s 分别等于 45°，90°，"
                 "135° 时，求向量 %s 在向量 %s 上的投影向量．"
                 % (m(A), E, A, E, th, A, E))
            continue
        if i == 217:
            para("与向量的线性运算一样，定义了向量的数量积后，就要研究数量积运算是否满足"
                 "一些运算律．")
            continue
        if i == 218:
            box("explore", "探究",
                "<p>类比数的乘法运算律，结合向量的线性运算的运算律，你能得到数量积运算的"
                "哪些运算律？你能证明吗？</p>")
            continue
        if i == 219:
            para("由向量数量积的定义，可以发现下列运算律成立：")
            para("对于向量 %s，%s，%s 和实数 λ，有" % (A, B, C3))
            continue
        if i in (220, 221, 222):
            if i == 220:
                raw('<div class="lawbox" style="margin:16px auto 20px">'
                    '<p>（1）%s·%s=%s·%s；</p>'
                    '<p>（2）（λ%s）·%s=λ（%s·%s）=%s·（λ%s）；</p>'
                    '<p>（3）（%s+%s）·%s=%s·%s+%s·%s．</p></div>'
                    % (A, B, B, A, A, B, A, B, A, B, A, B, C3, A, C3, B, C3))
            continue
        if i == 223:
            para("下面我们利用向量投影证明分配律（3）．")
            continue
        if i == 224:
            raw(_side2(27, (381, 488, 542, 610), "f6222.png", "图 6.2-22", 244))
            raw('<p class="sol"><span class="lead">证明：</span>如图 6.2-22，任取一点 <i>O</i>，'
                '作 %s=%s，%s=%s，%s=%s，<span style="white-space:nowrap">%s=%s+%s</span>．</p>'
                % (_v("O", "A"), A, _v("O", "B"), B, _v("O", "C"), C3,
                   _v("O", "D"), A, B))
            continue
        if i in (225, 226):
            if i == 225:
                para("设向量 %s，%s，%s+%s 与 %s 的夹角分别为 %s<sub>1</sub>，%s<sub>2</sub>，"
                     "%s，它们在向量 %s 上的投影向量分别为 %s，%s，%s，与 %s 方向相同的"
                     "单位向量为 %s，则"
                     % (A, B, A, B, C3, th, th, th, C3,
                        _proj(["O", "A"]), _proj(["O", "B"]), _proj(["O", "D"]),
                        C3, E))
            continue
        if i == 227:
            continue                                   # 图 6.2-22 已在 i==224 浮动
        if i == 228:
            continue                                   # 图号在图注里手写
        if i == 229:
            eq("%s=%s cos %s<sub>1</sub>%s，"
               % (_proj(["O", "A"]), m(A), th, E))
            eq("%s=%s cos %s<sub>2</sub>%s，"
               % (_proj(["O", "B"]), m(B), th, E))
            eq("%s=%s cos %s %s．"
               % (_proj(["O", "D"]), m(A + "+" + B), th, E))
            continue
        if i == 230:
            continue                                   # 三个投影向量已在 i==229 排完
        if i == 231:
            continue
        if i == 232:
            para("因为 %s=%s，所以 %s=%s．于是"
                 % (A, _v("B", "D"), _proj(["O", "A"]), _proj(["B", "D"])))
            continue
        if i == 233:
            eq("%s=%s+%s=%s+%s，"
               % (_proj(["O", "D"]), _proj(["O", "B"]), _proj(["B", "D"]),
                  _proj(["O", "B"]), _proj(["O", "A"])))
            continue
        if i == 234:
            para("即")
            continue
        if i == 235:
            eq("%s cos %s %s=%s cos %s<sub>1</sub>%s+%s cos %s<sub>2</sub>%s．"
               % (m(A + "+" + B), th, E, m(A), th, E, m(B), th, E))
            para("整理，得（%s cos %s－%s cos %s<sub>1</sub>－%s cos %s<sub>2</sub>）%s=%s，"
                 "所以 %s cos %s－%s cos %s<sub>1</sub>－%s cos %s<sub>2</sub>=0，即 %s cos %s="
                 "%s cos %s<sub>1</sub>+%s cos %s<sub>2</sub>．所以 %s%s cos %s=%s%s cos %s<sub>1</sub>"
                 "+%s%s cos %s<sub>2</sub>．"
                 % (m(A + "+" + B), th, m(A), th, m(B), th, E, _vb("0"),
                    m(A + "+" + B), th, m(A), th, m(B), th,
                    m(A + "+" + B), th, m(A), th, m(B), th,
                    m(A + "+" + B), m(C3), th, m(A), m(C3), th, m(B), m(C3), th))
            continue
        if i == 236:
            para("因此")
            continue
        if i == 237:
            eq("（%s+%s）·%s=%s·%s+%s·%s．" % (A, B, C3, A, C3, B, C3))
            continue
        if i == 238:
            box("think", "思考",
                "<p>设 %s，%s，%s 是向量，（%s·%s）%s=%s（%s·%s）一定成立吗？为什么？</p>"
                % (A, B, C3, A, B, C3, A, B, C3))
            continue
        if i == 239:
            raw('<div class="example"><p><span class="no">例 11</span><span class="stem">'
                '我们知道，对任意 <i>a</i>，<i>b</i>∈<b>R</b>，恒有（<i>a</i>+<i>b</i>）'
                '<sup>2</sup>=<i>a</i><sup>2</sup>+2<i>ab</i>+<i>b</i><sup>2</sup>，'
                '（<i>a</i>+<i>b</i>）（<i>a</i>－<i>b</i>）=<i>a</i><sup>2</sup>－'
                '<i>b</i><sup>2</sup>．对任意向量 %s，%s，是否也有下面类似的结论？'
                '</span></p></div>' % (A, B))
            continue
        if i == 240:
            item("（1）（%s+%s）<sup>2</sup>=%s<sup>2</sup>+2%s·%s+%s<sup>2</sup>；"
                 % (A, B, A, A, B, B))
            continue
        if i == 241:
            item("（2）（%s+%s）·（%s－%s）=%s<sup>2</sup>－%s<sup>2</sup>．"
                 % (A, B, A, B, A, B))
            continue
        if i == 242:
            raw('<p class="sol"><span class="lead">解：</span>（1）（%s+%s）<sup>2</sup>'
                '=（%s+%s）·（%s+%s）</p>' % (A, B, A, B, A, B))
            continue
        if i == 243:
            eq("=%s·%s+%s·%s+%s·%s+%s·%s=%s<sup>2</sup>+2%s·%s+%s<sup>2</sup>；"
               % (A, A, A, B, B, A, B, B, A, A, B, B))
            continue
        if i == 244:
            raw('<p class="sol">（2）（%s+%s）·（%s－%s）=%s·%s－%s·%s+%s·%s－%s·%s'
                '=%s<sup>2</sup>－%s<sup>2</sup>．</p>'
                % (A, B, A, B, A, A, A, B, B, A, B, B, A, B))
            continue
        if i == 245:
            para("因此，上述结论是成立的．")
            continue
        if i == 246:
            raw('<div class="example"><p><span class="no">例 12</span><span class="stem">'
                '已知 %s=6，%s=4，%s 与 %s 的夹角为 60°，求（%s+2%s）·（%s－3%s）．'
                '</span></p></div>' % (m(A), m(B), A, B, A, B, A, B))
            continue
        if i == 247:
            raw('<p class="sol"><span class="lead">解：</span>（%s+2%s）·（%s－3%s）</p>'
                % (A, B, A, B))
            continue
        if i == 248:
            eq("=%s·%s－3%s·%s+2%s·%s－6%s·%s=%s<sup>2</sup>－%s·%s－6%s<sup>2</sup>"
               "=%s<sup>2</sup>－%s%s cos %s－6%s<sup>2</sup>"
               "=6<sup>2</sup>－6×4×cos 60°－6×4<sup>2</sup>=－72．"
               % (A, A, A, B, B, A, B, B, A, A, B, B,
                  m(A), m(A), m(B), th, m(B)))
            continue
        if i == 249:
            raw('<div class="example"><p><span class="no">例 13</span><span class="stem">'
                '已知 %s=3，%s=4，且 %s 与 %s 不共线．当 <i>k</i> 为何值时，向量 %s+<i>k</i>%s '
                '与 %s－<i>k</i>%s 互相垂直？</span></p></div>'
                % (m(A), m(B), A, B, A, B, A, B))
            continue
        if i == 250:
            raw('<p class="sol"><span class="lead">解：</span>%s+<i>k</i>%s 与 %s－<i>k</i>%s '
                '互相垂直的充要条件是（%s+<i>k</i>%s）·（%s－<i>k</i>%s）=0，即 '
                '%s<sup>2</sup>－<i>k</i><sup>2</sup>%s<sup>2</sup>=0．</p>'
                % (A, B, A, B, A, B, A, B, A, B))
            continue
        if i == 251:
            para("因为 %s<sup>2</sup>=3<sup>2</sup>=9，%s<sup>2</sup>=4<sup>2</sup>=16，所以 "
                 "9－16<i>k</i><sup>2</sup>=0．" % (A, B))
            continue
        if i == 252:
            eq("解得 <i>k</i>=±%s．" % _frac("3", "4"))
            continue
        if i == 253:
            para("也就是说，当 <i>k</i>=±%s 时，%s+<i>k</i>%s 与 %s－<i>k</i>%s 互相垂直．"
                 % (_frac("3", "4"), A, B, A, B))
            continue
        if i == 254:
            raw('<h2 class="practice">练习</h2>')
            item("1．已知 %s=1，%s=2，%s=3，向量 %s 与 %s 的夹角为 %s，向量 %s 与 %s 的"
                 "夹角为 %s，计算："
                 % (m(A), m(B), m(C3), A, B, _frac("π", "6"), B, C3, _frac("π", "4")))
            continue
        if i == 255:
            raw('<p class="sub"><span class="qcol">（1）（%s·%s）%s；</span>'
                '<span class="qcol">（2）%s（%s·%s）．</span></p>'
                % (A, B, C3, A, B, C3))
            continue
        if i == 256:
            item("2．已知 %s=%s，%s=1，且 %s－%s 与 %s+2%s 互相垂直，求证 %s⊥%s．"
                 % (m(A), _sq("2"), m(B), A, B, A, B, A, B))
            continue
        if i == 257:
            item("3．求证：（%s+%s）<sup>2</sup>－（%s－%s）<sup>2</sup>=4%s·%s．"
                 % (A, B, A, B, A, B))
            continue
        if i == 258:
            break
    return out


def _reshape_62x(blocks):
    """习题 6.2（书内页 23–25）：24 题分三组，复习巩固 1–12、综合运用 13–20、
    拓广探索 21–24。题面里向量的有向线段全部损坏，逐题重写；第 9、15、17、22、24
    题的图按原页矩形裁。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def item(h, lv=1):
        raw('<p class="sub" style="padding-left:%dem">%s</p>' % (2 * lv, h))

    def para(h):
        raw("<p>%s</p>" % h)

    A, B, C3 = _vb("a"), _vb("b"), _vb("c")
    m = _m

    for i, b in enumerate(blocks):
        if i == 258:
            raw('<h2 class="practice">习题 6.2</h2>')
            continue
        if i == 259:
            raw('<p class="grp">复习巩固</p>')
            continue
        if i == 260:
            item("1．如果 %s 表示“向东走 10 km”，%s 表示“向西走 5 km”，%s 表示“向北走 "
                 "10 km”，%s 表示“向南走 5 km”，那么下列向量具有什么意义？"
                 % (A, B, C3, _vb("d")))
            continue
        if i == 261:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）%s+%s；</span>'
                '<span class="qcol">（2）%s+%s；</span>'
                '<span class="qcol">（3）%s+%s；</span></p>' % (A, A, A, B, A, C3))
            continue
        if i == 262:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（4）%s+%s；</span>'
                '<span class="qcol">（5）%s+%s+%s；</span>'
                '<span class="qcol">（6）%s+%s+%s．</span></p>'
                % (B, _vb("d"), B, C3, B, _vb("d"), A, _vb("d")))
            continue
        if i == 263:
            item("2．一架飞机向北飞行 300 km，然后改变方向向西飞行 400 km，求飞机飞行的"
                 "路程及两次位移的合成．")
            continue
        if i == 264:
            item("3．一艘船垂直于对岸航行，航行速度的大小为 16 km/h，同时河水流速的大小为 "
                 "4 km/h．求船实际航行的速度的大小与方向（精确到 1°）．")
            continue
        if i == 265:
            item("4．化简：")
            continue
        if i == 266:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）%s+%s+%s；</span>'
                '<span class="qcol">（2）（%s+%s）+%s+%s；</span></p>'
                % (_v("A", "B"), _v("B", "C"), _v("C", "A"),
                   _v("A", "B"), _v("M", "B"), _v("B", "O"), _v("O", "M")))
            continue
        if i == 267:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（3）%s+%s+%s+%s；</span>'
                '<span class="qcol">（4）%s－%s+%s－%s；</span></p>'
                % (_v("O", "A"), _v("O", "C"), _v("B", "O"), _v("C", "O"),
                   _v("A", "B"), _v("A", "C"), _v("B", "D"), _v("C", "D")))
            continue
        if i == 268:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（5）%s－%s+%s；</span>'
                '<span class="qcol">（6）%s－%s－%s；</span></p>'
                % (_v("O", "A"), _v("O", "D"), _v("A", "D"),
                   _v("A", "B"), _v("A", "D"), _v("D", "C")))
            continue
        if i == 269:
            raw('<p class="sub" style="padding-left:4em">（7）%s+%s+%s－%s．</p>'
                % (_v("N", "Q"), _v("Q", "P"), _v("M", "N"), _v("M", "P")))
            continue
        if i == 270:
            item("5．作图验证：")
            continue
        if i == 271:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）%s（%s+%s）+%s'
                '（%s－%s）=%s；</span><span class="qcol">（2）%s（%s+%s）－%s（%s－%s）=%s．</span></p>'
                % (_frac("1", "2"), A, B, _frac("1", "2"), A, B, A,
                   _frac("1", "2"), A, B, _frac("1", "2"), A, B, B))
            continue
        if i == 272:
            item("6．（1）已知向量 %s，%s，求作向量 %s，使 %s+%s+%s=%s．"
                 % (A, B, C3, A, B, C3, _vb("0")))
            continue
        if i == 273:
            item("（2）（1）中表示 %s，%s，%s 的有向线段能构成三角形吗？" % (A, B, C3), 2)
            continue
        if i == 274:
            item("7．已知 %s，%s 为两个非零向量，" % (A, B))
            continue
        if i == 275:
            item("（1）求作向量 %s+%s，%s－%s；" % (A, B, A, B), 2)
            continue
        if i == 276:
            item("（2）当向量 %s，%s 成什么位置关系时，满足 %s=%s？（不要求证明）"
                 % (A, B, m(A + "+" + B), m(A + "－" + B)), 2)
            continue
        if i == 277:
            item("8．化简：")
            continue
        if i == 278:
            item("（1）5（2%s－2%s）+4（2%s－3%s）；" % (A, B, B, A), 2)
            continue
        if i == 279:
            item("（2）6（%s－3%s+%s）－4（－%s+%s－%s）；" % (A, B, C3, A, B, C3), 2)
            continue
        if i == 280:
            item("（3）%s［（3%s－2%s）+5%s－%s（6%s－9%s）］；"
                 % (_frac("1", "2"), A, B, A, _frac("1", "3"), A, B), 2)
            continue
        if i == 281:
            item("（4）（<i>x</i>－<i>y</i>）（%s+%s）－（<i>x</i>－<i>y</i>）（%s－%s）．"
                 % (A, B, A, B), 2)
            continue
        if i == 282:
            item("9．如图，%s=%s%s，%s=%s%s．求证 %s=%s%s．"
                 % (_v("A", "M"), _frac("1", "3"), _v("A", "B"),
                    _v("A", "N"), _frac("1", "3"), _v("A", "C"),
                    _v("M", "N"), _frac("1", "3"), _v("B", "C")))
            raw(_img(30, (421, 235, 528, 320), "f62x9.png", 173, "（第 9 题）"))
            continue
        if i == 283:
            continue                                   # 第 9 题已与图一起排
        if i == 284:
            item("10．填空：")
            continue
        if i == 285:
            item("（1）若 %s，%s 满足 %s=2，%s=3，则 %s 的最大值为"
                 % (A, B, m(A), m(B), m(A + "+" + B))
                 + '<span class="fill fill5"></span>，最小值为'
                 '<span class="fill fill5"></span>；', 2)
            continue
        if i == 286:
            item("（2）当不共线的向量 %s，%s 满足" % (A, B)
                 + '<span class="fill fill8"></span>时，%s+%s 平分 %s 与 %s 的夹角．'
                 % (A, B, A, B), 2)
            continue
        if i == 287:
            item("11．（1）已知 %s=3，%s=4，且 %s 与 %s 的夹角 %s=150°，求 %s·%s，"
                 "（%s+%s）<sup>2</sup>，%s；"
                 % (m(A), m(B), A, B, "<i>θ</i>", A, B, A, B, m(A + "+" + B)), 2)
            continue
        if i == 288:
            item("（2）已知 %s=2，%s=5，且 %s·%s=－3，求 %s，%s．"
                 % (m(A), m(B), A, B, m(A + "+" + B), m(A + "－" + B)), 2)
            continue
        if i == 289:
            item("12．求证：")
            continue
        if i == 290:
            raw('<p class="eq" style="white-space:nowrap">（λ%s）·%s=λ（%s·%s）=%s·（λ%s）．</p>'
                % (A, B, A, B, A, B))
            continue
        if i == 291:
            raw('<p class="grp">综合运用</p>')
            continue
        if i == 292:
            item("13．根据下列各小题中的条件，分别判断四边形 <i>ABCD</i> 的形状，并给出证明：")
            continue
        if i == 293:
            item("（1）%s=%s；" % (_v("A", "D"), _v("B", "C")), 2)
            continue
        if i == 294:
            item("（2）%s=%s%s；" % (_v("A", "D"), _frac("1", "3"), _v("B", "C")), 2)
            continue
        if i == 295:
            item("（3）%s=%s，且 %s=%s．"
                 % (_v("A", "B"), _v("D", "C"), m(_v("A", "B")), m(_v("A", "D"))), 2)
            continue
        if i == 296:
            item("14．在△<i>ABC</i> 中，%s=%s%s，<i>DE</i>∥<i>BC</i>，且与边 <i>AC</i> 相交于点 "
                 "<i>E</i>，△<i>ABC</i> 的中线 <i>AM</i> 与 <i>DE</i> 相交于点 <i>N</i>．"
                 "设 %s=%s，%s=%s，用 %s，%s 分别表示向量 %s，%s，%s，%s，%s，%s，%s．"
                 % (_v("A", "D"), _frac("1", "4"), _v("A", "B"),
                    _v("A", "B"), A, _v("A", "C"), B, A, B,
                    _v("A", "E"), _v("B", "C"), _v("D", "E"), _v("D", "B"),
                    _v("E", "C"), _v("D", "N"), _v("A", "N")))
            continue
        if i == 297:
            item("15．如图，在任意四边形 <i>ABCD</i> 中，<i>E</i>，<i>F</i> 分别为 <i>AD</i>，"
                 "<i>BC</i> 的中点，求证：%s+%s=2%s．"
                 % (_v("A", "B"), _v("D", "C"), _v("E", "F")))
            raw(_img(30, (441, 638, 528, 720), "f62x15.png", 141, "（第 15 题）"))
            continue
        if i == 298:
            continue                                   # 第 15 题的求证句已并进题面
        if i == 299:
            continue
        if i == 300:
            item("16．飞机从甲地沿北偏西 15° 的方向飞行 1&nbsp;400 km 到达乙地，再从乙地沿南偏东 "
                 "75° 的方向飞行 1&nbsp;400 km 到达丙地．画出飞机飞行的位移示意图，并说明丙地在"
                 "甲地的什么方向？丙地距甲地多远？")
            continue
        if i == 301:
            continue                                   # 第 16 题题面已在 i==300 排完
        if i == 302:
            item("17．（1）如图（1），在△<i>ABC</i> 中，计算 %s+%s+%s；"
                 % (_v("A", "B"), _v("B", "C"), _v("C", "A")))
            continue
        if i == 303:
            item("（2）如图（2），在四边形 <i>ABCD</i> 中，计算 %s+%s+%s+%s；"
                 % (_v("A", "B"), _v("B", "C"), _v("C", "D"), _v("D", "A")), 2)
            continue
        if i in (304, 305):
            if i == 304:
                item("（3）如图（3），在 <i>n</i> 边形 <i>A</i><sub>1</sub><i>A</i><sub>2</sub>"
                     "<i>A</i><sub>3</sub>…<i>A</i><sub><i>n</i></sub> 中，%s+%s+%s+…+%s+%s=？"
                     % (_vsub("A", "1", "A", "2"), _vsub("A", "2", "A", "3"),
                        _vsub("A", "3", "A", "4"),
                        _vsub("A", "<i>n</i>－1", "A", "<i>n</i>"),
                        _vsub("A", "<i>n</i>", "A", "1")), 2)
                item("证明你的结论．", 2)
            continue
        if i in (306, 307, 308, 309):
            if i == 306:
                raw(_figrow2([(31, (123, 131, 215, 208), "f62x17a.png", 149, ""),
                              (31, (249, 128, 341, 208), "f62x17b.png", 149, ""),
                              (31, (382, 127, 462, 208), "f62x17c.png", 130, "")]))
                raw('<p class="figcap">（第 17 题）</p>')
            continue
        if i == 310:
            continue                                   # 图注已手写
        if i == 311:
            item("18．已知 %s=4，%s=3，且（2%s－3%s）·（2%s+%s）=61，求 %s 与 %s 的夹角 %s．"
                 % (m(A), m(B), A, B, A, B, A, B, "<i>θ</i>"))
            continue
        if i == 312:
            item("19．已知 %s=8，%s=10，且 %s=16，求 %s 与 %s 的夹角 %s（精确到 1°）．"
                 "（可用计算工具）" % (m(A), m(B), m(A + "+" + B), A, B, "<i>θ</i>"))
            continue
        if i == 313:
            item("20．已知 %s 是非零向量，%s≠%s，求证：%s·%s=%s·%s ⇔ %s⊥（%s－%s）．"
                 % (A, B, C3, A, B, A, C3, A, B, C3))
            continue
        if i == 314:
            raw('<p class="grp">拓广探索</p>')
            continue
        if i == 315:
            item("21．已知△<i>ABC</i> 的外接圆圆心为 <i>O</i>，且 2%s=%s+%s，%s=%s，则向量 "
                 "%s 在向量 %s 上的投影向量为（　　）．"
                 % (_v("A", "O"), _v("A", "B"), _v("A", "C"),
                    _v("O", "A"), _v("A", "B"), _v("B", "A"), _v("B", "C")))
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（A）%s%s</span>'
                '<span class="qcol">（B）%s%s</span></p>'
                % (_frac("1", "4"), _v("B", "C"), _frac(_sq("3"), "4"), _v("B", "C")))
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（C）－%s%s</span>'
                '<span class="qcol">（D）－%s%s</span></p>'
                % (_frac("1", "4"), _v("B", "C"), _frac(_sq("3"), "4"), _v("B", "C")))
            continue
        if i == 316:
            item("22．如图，<i>O</i> 是平行四边形 <i>ABCD</i> 外一点，用 %s，%s，%s 表示 %s．"
                 % (_v("O", "A"), _v("O", "B"), _v("O", "C"), _v("O", "D")))
            raw(_img(31, (236, 447, 348, 532), "f62x22.png", 181, "（第 22 题）"))
            continue
        if i == 317:
            continue
        if i == 318:
            continue                                   # 图注已由 _img 带出
        if i == 319:
            item("23．已知 <i>O</i> 为四边形 <i>ABCD</i> 所在平面内一点，且向量 %s，%s，%s，"
                 "%s 满足等式 %s．"
                 % (_v("O", "A"), _v("O", "B"), _v("O", "C"), _v("O", "D"),
                    '<span style="white-space:nowrap">%s+%s=%s+%s</span>'
                    % (_v("O", "A"), _v("O", "C"), _v("O", "B"), _v("O", "D"))))
            continue
        if i == 320:
            item("（1）作出满足条件的四边形 <i>ABCD</i>．", 2)
            continue
        if i == 321:
            item("（2）四边形 <i>ABCD</i> 有什么特点？请证明你的猜想．", 2)
            continue
        if i == 322:
            item("24．如图，在⊙<i>C</i> 中，是不是只需知道 ⊙<i>C</i> 的半径或弦 <i>AB</i> 的长度，"
                 "就可以求出 %s·%s 的值？"
                 % (_v("A", "B"), _v("A", "C")))
            raw(_img(31, (431, 581, 508, 660), "f62x24.png", 125, "（第 24 题）"))
            continue
        if i == 323:
            continue
    return out


def _reshape_631(blocks):
    """6.3.1 平面向量基本定理（书内页 25–27）。

    坏法：所有有向线段是空的 `O<sup></sup><sup></sup>C→`；e₁/e₂/λ₁/λ₂ 的下标整体丢失
    （抽成 `e1`、`λ1`）；块 9 的 `e1=-（λ2-μ2）/（λ1-μ1）e2` 被抽成伪分式
    `eλλ2₁--μμ2₁`；块 65 的「解：由图 6.3-10 可知」被误判成 h2（那是 6.3.2 的事）。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def e(n):                      # 黑体基向量 e₁
        return _vb("e<sub>%s</sub>" % n)

    def lam(n, pre=""):            # 实数 λ₁
        return "%s<i>λ</i><sub>%s</sub>" % (pre, n)

    for i, b in enumerate(blocks):
        if i == 0:
            out.append({"kind": "h1", "text": "平面向量基本定理及坐标表示"})
            continue
        if i == 1:
            para("上节我们学习了向量的运算，知道位于同一直线上的向量可以由位于这条直线上的"
                 "一个非零向量表示．类似地，平面内任一向量是否可以由同一平面内的两个不共线"
                 "向量表示呢？")
            continue
        if i == 2:
            raw(_h2crop(32, (65, 250, 258, 293), "h631.png"))
            continue
        if i == 3:
            raw(_side2(32, (437, 306, 538, 388), "f631.png", "图 6.3-1", 160, None))
            para("我们知道，已知两个力，可以求出它们的合力；反过来，一个力可以分解为两个力．"
                 "如图 6.3-1，我们可以根据解决实际问题的需要，通过作平行四边形，将力 <b>F</b> "
                 "分解为多组大小、方向不同的分力．")
            continue
        if i == 4:
            para("由力的分解得到启发，我们能否通过作平行四边形，将向量 %s 分解为两个向量，"
                 "使向量 %s 是这两个向量的和呢？" % (_vb("a"), _vb("a")))
            continue
        if i in (5, 6):
            continue                                   # 图 6.3-1 已随 i==3 排
        if i == 7:
            raw('<div class="box explore"><div class="tag">探究</div>')
            para("如图 6.3-2（1），设 %s，%s 是同一平面内两个不共线的向量，%s 是这一平面内"
                 "与 %s，%s 都不共线的向量．如图 6.3-2（2），在平面内任取一点 <i>O</i>，作 "
                 "%s=%s，%s=%s，%s=%s．将 %s 按 %s，%s 的方向分解，你有什么发现？"
                 % (e(1), e(2), _vb("a"), e(1), e(2),
                    _v("O", "A"), e(1), _v("O", "B"), e(2), _v("O", "C"), _vb("a"),
                    _vb("a"), e(1), e(2)))
            # 下边界要让图内 (1)(2) 标号进来（原页 950px÷1.6≈594pt）
            raw(_img(32, (130, 502, 440, 596), "f632.png", 430, "图 6.3-2", None))
            raw("</div>")
            continue
        if i == 8:
            continue                                   # 探究框内容已排
        if i == 9:
            para("如图 6.3-3，过点 <i>C</i> 作平行于直线 <i>OB</i> 的直线，与直线 <i>OA</i> "
                 "交于点 <i>M</i>；过点 <i>C</i> 作平行于直线 <i>OA</i> 的直线，与直线 "
                 "<i>OB</i> 交于点 <i>N</i>，则 %s=%s+%s．由 %s 与 %s 共线，%s 与 %s 共线"
                 "可得，存在实数 %s，%s，使得 %s=%s%s，%s=%s%s，所以 %s=%s%s+%s%s．也就是"
                 "说，与 %s，%s 都不共线的向量 %s 都可以表示成 %s%s+%s%s 的形式．"
                 % (_v("O", "C"), _v("O", "M"), _v("O", "N"),
                    _v("O", "M"), e(1), _v("O", "N"), e(2),
                    lam(1), lam(2),
                    _v("O", "M"), lam(1), e(1), _v("O", "N"), lam(2), e(2),
                    _vb("a"), lam(1), e(1), lam(2), e(2),
                    e(1), e(2), _vb("a"), lam(1), e(1), lam(2), e(2)))
            continue
        if i == 10:
            para("当 %s 是与 %s 或 %s 共线的非零向量时，%s 也可以表示成 %s%s+%s%s 的形式；"
                 "当 %s 是零向量时，%s 同样可以表示成 %s%s+%s%s 的形式．（为什么？）"
                 % (_vb("a"), e(1), e(2), _vb("a"), lam(1), e(1), lam(2), e(2),
                    _vb("a"), _vb("a"), lam(1), e(1), lam(2), e(2)))
            continue
        if i == 11:
            para("上述讨论表明，平面内任一向量 %s 都可以按 %s，%s 的方向分解，表示成 "
                 "%s%s+%s%s 的形式，而且这种表示形式是唯一的．事实上，如果 %s 还可以表示成 "
                 "%s%s+%s%s 的形式，那么"
                 % (_vb("a"), e(1), e(2), lam(1), e(1), lam(2), e(2),
                    _vb("a"), "<i>μ</i><sub>1</sub>", e(1), "<i>μ</i><sub>2</sub>", e(2)))
            raw('<p class="eq">%s%s+%s%s=%s%s+%s%s．</p>'
                % (lam(1), e(1), lam(2), e(2),
                   "<i>μ</i><sub>1</sub>", e(1), "<i>μ</i><sub>2</sub>", e(2)))
            para("可得 （%s－<i>μ</i><sub>1</sub>）%s+（%s－<i>μ</i><sub>2</sub>）%s=%s．由此式"
                 "可以推出 %s－<i>μ</i><sub>1</sub>，%s－<i>μ</i><sub>2</sub> 全为 0（假设 "
                 "%s－<i>μ</i><sub>1</sub>，%s－<i>μ</i><sub>2</sub> 不全为 0，不妨假设 "
                 "%s－<i>μ</i><sub>1</sub>≠0，则 %s=%s%s．由此可得 %s，%s 共线．这与已知 "
                 "%s，%s 不共线矛盾），即 %s=<i>μ</i><sub>1</sub>，%s=<i>μ</i><sub>2</sub>．"
                 "也就是说，有且只有一对实数 %s，%s，使 %s=%s%s+%s%s．"
                 % (lam(1), e(1), lam(2), e(2), _vb("0"),
                    lam(1), lam(2), lam(1), lam(2), lam(1),
                    e(1), "－" + _frac("<i>λ</i><sub>2</sub>－<i>μ</i><sub>2</sub>",
                                       "<i>λ</i><sub>1</sub>－<i>μ</i><sub>1</sub>"), e(2),
                    e(1), e(2), e(1), e(2), lam(1), lam(2),
                    lam(1), lam(2), _vb("a"), lam(1), e(1), lam(2), e(2)))
            continue
        if i in (12, 13):
            continue                                   # 图 6.3-3 与旁注在 i==14 排
        if i == 14:
            raw(_side2(33, (178, 47, 258, 131), "f633.png", "图 6.3-3", 150, None))
            raw('<aside class="tip"><p>利用信息技术工具，可以动态地展示 %s=%s%s+%s%s．</p>'
                '</aside>' % (_vb("a"), lam(1), e(1), lam(2), e(2)))
            para("综上，我们得到如下定理：")
            raw('<p class="thm">平面向量基本定理　如果 %s，%s 是同一平面内的两个不共线向量，'
                '那么对于这一平面内的任一向量 %s，有且只有一对实数 %s，%s，使 '
                '%s=%s%s+%s%s．</p>'
                % (e(1), e(2), _vb("a"), lam(1), lam(2),
                   _vb("a"), lam(1), e(1), lam(2), e(2)))
            continue
        if i == 15:
            para("若 %s，%s 不共线，我们把｛%s，%s｝叫做表示这一平面内所有向量的一个"
                 "<b>基底</b>（base）．" % (e(1), e(2), e(1), e(2)))
            continue
        if i == 16:
            para("由平面向量基本定理可知，任一向量都可以由同一个基底唯一表示，这为我们研究"
                 "问题带来了极大的方便．")
            continue
        if i == 17:
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">'
                '如图 6.3-4，%s，%s 不共线，且 %s=<i>t</i>%s（<i>t</i>∈<b>R</b>），用 %s，%s '
                '表示 %s．</span></p></div>'
                % (_v("O", "A"), _v("O", "B"), _v("A", "P"), _v("A", "B"),
                   _v("O", "A"), _v("O", "B"), _v("O", "P")))
            continue
        if i == 18:
            raw('<p class="sol"><span class="lead">解：</span>因为 %s=<i>t</i>%s，</p>'
                % (_v("A", "P"), _v("A", "B")))
            raw('<p class="calc">%s</p>' % ("所以&nbsp;&nbsp;%s=%s+%s"
                                            % (_v("O", "P"), _v("O", "A"), _v("A", "P"))))
            raw('<p class="eq">=%s+<i>t</i>%s=%s+<i>t</i>（%s－%s）</p>'
                % (_v("O", "A"), _v("A", "B"), _v("O", "A"), _v("O", "B"), _v("O", "A")))
            continue
        if i == 19:
            raw(_side2(33, (402, 438, 498, 525), "f634.png", "图 6.3-4", 150, None))
            continue
        if i == 20:
            raw('<p class="eq">=%s+<i>t</i>%s－<i>t</i>%s=（1－<i>t</i>）%s+<i>t</i>%s．</p>'
                % (_v("O", "A"), _v("O", "B"), _v("O", "A"),
                   _v("O", "A"), _v("O", "B")))
            continue
        if i == 21:
            raw('<aside class="tip"><p>观察 %s=（1－<i>t</i>）%s+<i>t</i>%s，你有什么发现？</p>'
                '</aside>' % (_v("O", "P"), _v("O", "A"), _v("O", "B")))
            continue
        if i == 22:
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">'
                '如图 6.3-5，<i>CD</i> 是△<i>ABC</i> 的中线，<i>CD</i>=%s<i>AB</i>，用向量方法'
                '证明△<i>ABC</i> 是直角三角形．</span></p></div>' % _frac("1", "2"))
            continue
        if i == 23:
            raw(_side2(33, (393, 652, 504, 724), "f635.png", "图 6.3-5", 170, None))
            para("<b>分析：</b>由平面向量基本定理可知，任一向量都可由同一个基底表示．本题可取"
                 "｛%s，%s｝为基底，用它表示 %s，%s．证明 %s·%s=0，可得 %s⊥%s，"
                 "从而证得△<i>ABC</i> 是直角三角形．"
                 % (_v("C", "D"), _v("D", "A"), _v("C", "A"), _v("C", "B"),
                    _v("C", "A"), _v("C", "B"), _v("C", "A"), _v("C", "B")))
            continue
        if i in (24, 25):
            continue                                   # 图 6.3-5 已随 i==23 排
        if i == 26:
            raw(_side2(34, (427, 52, 539, 125), "f636.png", "图 6.3-6", 180, None))
            raw('<p class="sol"><span class="lead">证明：</span>如图 6.3-6，设 %s=%s，%s=%s，'
                '则 %s=%s+%s，%s=－%s，于是 %s=%s－%s．</p>'
                % (_v("C", "D"), _vb("a"), _v("D", "A"), _vb("b"),
                   _v("C", "A"), _vb("a"), _vb("b"), _v("D", "B"), _vb("b"),
                   _v("C", "B"), _vb("a"), _vb("b")))
            continue
        if i in (27, 28, 29):
            if i == 29:
                raw('<p class="calc">%s·%s=（%s+%s）·（%s－%s）=%s<sup>2</sup>－%s<sup>2</sup>．</p>'
                    % (_v("C", "A"), _v("C", "B"), _vb("a"), _vb("b"), _vb("a"), _vb("b"),
                       _vb("a"), _vb("b")))
                para("因为 <i>CD</i>=%s<i>AB</i>，所以 <i>CD</i>=<i>DA</i>．" % _frac("1", "2"))
                para("因为 %s<sup>2</sup>=<i>CD</i><sup>2</sup>，%s<sup>2</sup>=<i>DA</i><sup>2</sup>，"
                     "所以 %s·%s=%s．"
                     % (_vb("a"), _vb("b"), _v("C", "A"), _v("C", "B"), _vb("0")))
                raw('<aside class="tip"><p>向量的数量积是否为零，是判断相应的两条线段（或直线）'
                    '是否垂直的重要方法之一．</p></aside>')
                para("因此 <i>CA</i>⊥<i>CB</i>．")
                para("于是△<i>ABC</i> 是直角三角形．")
            continue
        if i == 30:
            continue                                   # 已在 i==29 归并
        if i == 35:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．如图，<i>AD</i>，<i>BE</i>，<i>CF</i> '
                '是△<i>ABC</i> 的三条中线，%s=%s，%s=%s．用 %s，%s 表示 %s，%s，%s，%s．</p>'
                '<div class="figrow nat">%s%s</div>'
                '<p class="figcap">（第 1 题）　　（第 2 题）</p>'
                % (_v("C", "A"), _vb("a"), _v("C", "B"), _vb("b"), _vb("a"), _vb("b"),
                   _v("A", "B"), _v("A", "D"), _v("B", "E"), _v("C", "F"),
                   _img(34, (148, 339, 252, 427), "f63q1.png", 160, None),
                   _img(34, (337, 351, 459, 427), "f63q2.png", 190, None)))
            continue
        if i in (36, 37, 38, 39):
            continue                                   # 练习 1、2 的两幅图与图注已排
        if i == 40:
            raw('<p class="sub" style="padding-left:2em">2．如图，平行四边形 <i>ABCD</i> 的两条'
                '对角线相交于点 <i>O</i>，%s=%s，%s=%s，点 <i>E</i>，<i>F</i> 分别是 <i>OA</i>，'
                '<i>OC</i> 的中点，<i>G</i> 是 <i>CD</i> 的三等分点（<i>DG</i>=%s<i>CD</i>）．</p>'
                % (_v("A", "B"), _vb("a"), _v("A", "D"), _vb("b"), _frac("1", "3")))
            continue
        if i == 41:
            raw('<p class="sub" style="padding-left:4em">（1）用 %s，%s 表示 %s，%s，%s；</p>'
                % (_vb("a"), _vb("b"), _v("D", "E"), _v("F", "B"), _v("O", "G")))
            continue
        if i == 42:
            raw('<p class="sub" style="padding-left:4em">（2）能由（1）得出 <i>DE</i>，<i>BF</i> '
                '的关系吗？</p>')
            continue
        if i == 43:
            raw('<p class="sub" style="padding-left:2em">3．如图，在△<i>ABC</i> 中，<i>AD</i>=%s'
                '<i>AB</i>，点 <i>E</i>，<i>F</i> 分别是 <i>AC</i>，<i>BC</i> 的中点．设 '
                '%s=%s，%s=%s．</p>' % (_frac("1", "4"), _v("A", "B"), _vb("a"),
                                       _v("A", "C"), _vb("b")))
            continue
        if i == 44:
            raw('<p class="sub" style="padding-left:4em">（1）用 %s，%s 表示 %s，%s．</p>'
                % (_vb("a"), _vb("b"), _v("C", "D"), _v("E", "F")))
            continue
        if i == 45:
            raw(_img(34, (418, 552, 539, 626), "f63q3.png", 190, None))
            continue
        if i == 46:
            raw('<p class="sub" style="padding-left:4em">（2）如果∠<i>A</i>=60°，<i>AB</i>=2<i>AC</i>，'
                '<i>CD</i>，<i>EF</i> 有什么关系？用向量方法证明你的结论．</p>'
                '<p class="figcap">（第 3 题）</p>')
            continue
        if i >= 47:
            break
    return out


def _reshape_63(blocks):
    out = _reshape_631(blocks)
    out += _reshape_632(blocks)
    out += _reshape_633(blocks)
    out += _reshape_634(blocks)
    out += _reshape_635(blocks)
    out += _reshape_63x(blocks)
    return out


def _reshape_632(blocks):
    """6.3.2 正交分解与坐标表示（书内页 27–29）。

    坏法：块 61 的「OA→ 的坐标」被抽出伪分式 `a/xx`；块 65 的「解：由图 6.3-10 可知」
    被误判成 h2；块 67 只剩「同理，----」；块 68 里夹着 `<sup>-</sup>` 噪声负号。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def e(n):
        return _vb("e<sub>%s</sub>" % n)

    def lam(n):
        return "<i>λ</i><sub>%s</sub>" % n

    for i, b in enumerate(blocks):
        if i < 47:
            continue
        if i == 47:
            raw(_h2crop(34, (65, 688, 510, 735), "h632.png"))
            continue
        if i == 48:
            para("给定平面内两个不共线的向量 %s，%s，由平面向量基本定理可知，平面上的任意"
                 "向量 %s，均可分解为两个向量 %s%s，%s%s，即 %s=%s%s+%s%s，其中向量 "
                 "%s%s 与 %s 共线，向量 %s%s 与 %s 共线．"
                 % (e(1), e(2), _vb("a"), lam(1), e(1), lam(2), e(2),
                    _vb("a"), lam(1), e(1), lam(2), e(2),
                    lam(1), e(1), e(1), lam(2), e(2), e(2)))
            continue
        if i == 49:
            raw(_side2(35, (170, 172, 296, 241), "f637.png", "图 6.3-7", 190, None))
            para("不共线的两个向量相互垂直是一种重要的情形．把一个向量分解为两个互相垂直的"
                 "向量，叫做把向量作<b>正交分解</b>．如图 6.3-7，重力 <b>G</b> 沿互相垂直的"
                 "两个方向分解就是正交分解．正交分解是向量分解中常见而实用的一种情形．")
            continue
        if i in (50, 52):
            continue                                   # 图 6.3-7 已随 i==49 排
        if i == 51:
            raw('<aside class="tip"><p>重力 <b>G</b> 可以分解为这样两个分力：平行于斜面使木块'
                '沿斜面下滑的力 <b>F</b><sub>1</sub>，垂直于斜面的压力 <b>F</b><sub>2</sub>．'
                '</p></aside>')
            continue
        if i == 53:
            para("在平面上，如果选取互相垂直的向量作为基底，将为我们研究问题带来方便．")
            continue
        if i == 54:
            raw('<div class="box think"><div class="tag">思考</div>')
            para("如图 6.3-8，在平面直角坐标系中，设与 <i>x</i> 轴、<i>y</i> 轴方向相同的两个"
                 "单位向量分别为 %s，%s，取｛%s，%s｝作为基底．对于平面内的任意一个向量 %s，"
                 "由平面向量基本定理可知，有且只有一对实数 <i>x</i>，<i>y</i>，使得 "
                 "%s=<i>x</i>%s+<i>y</i>%s．"
                 % (_vb("i"), _vb("j"), _vb("i"), _vb("j"), _vb("a"),
                    _vb("a"), _vb("i"), _vb("j")))
            raw(_img(35, (413, 420, 500, 533), "f638.png", 170, "图 6.3-8", None))
            raw("</div>")
            continue
        if i in (55, 56, 57):
            continue                                   # 图 6.3-8 已随思考框排
        if i == 58:
            para("这样，平面内的任一向量 %s 都可由 <i>x</i>，<i>y</i> 唯一确定，我们把有序数对"
                 "（<i>x</i>，<i>y</i>）叫做向量 %s 的坐标，记作 %s=（<i>x</i>，<i>y</i>）．①"
                 "其中，<i>x</i> 叫做 %s 在 <i>x</i> 轴上的坐标，<i>y</i> 叫做 %s 在 <i>y</i> "
                 "轴上的坐标，①叫做向量 %s 的坐标表示．"
                 % (_vb("a"), _vb("a"), _vb("a"), _vb("a"), _vb("a"), _vb("a")))
            continue
        if i == 59:
            para("显然，%s=（1，0），%s=（0，1），%s=（0，0）．"
                 % (_vb("i"), _vb("j"), _vb("0")))
            continue
        if i == 60:
            para("如图 6.3-9，在直角坐标平面中，以原点 <i>O</i> 为起点作 %s=%s，则点 <i>A</i> "
                 "的位置由向量 %s 唯一确定．"
                 % (_v("O", "A"), _vb("a"), _vb("a")))
            continue
        if i == 61:
            raw(_side2(35, (396, 645, 502, 736), "f639.png", "图 6.3-9", 190, None))
            para("设 %s=<i>x</i>%s+<i>y</i>%s，则向量 %s 的坐标（<i>x</i>，<i>y</i>）就是终点 "
                 "<i>A</i> 的坐标；反过来，终点 <i>A</i> 的坐标（<i>x</i>，<i>y</i>）也就是向量 "
                 "%s 的坐标．因为 %s=%s，所以终点 <i>A</i> 的坐标（<i>x</i>，<i>y</i>）就是向量 "
                 "%s 的坐标．这样就建立了向量的坐标与点的坐标之间的联系．"
                 % (_v("O", "A"), _vb("i"), _vb("j"), _v("O", "A"),
                    _v("O", "A"), _v("O", "A"), _vb("a"), _vb("a")))
            continue
        if i == 62:
            continue                                   # 图 6.3-9 已随 i==61 排
        if i == 64:
            raw('<div class="example"><p><span class="no">例 3</span><span class="stem">'
                '如图 6.3-10，分别用基底｛%s，%s｝表示向量 %s，%s，%s，%s，并求出它们的坐标．'
                '</span></p></div>'
                % (_vb("i"), _vb("j"), _vb("a"), _vb("b"), _vb("c"), _vb("d")))
            continue
        if i == 65:
            raw(_side2(36, (408, 52, 539, 218), "f6310.png", "图 6.3-10", 230, None))
            raw('<p class="sol"><span class="lead">解：</span>由图 6.3-10 可知，'
                '%s=%s+%s=2%s+3%s，所以 %s=（2，3）．</p>'
                % (_vb("a"),
                   '<span class="vec"><i>A</i><i>A</i><sub>1</sub></span>',
                   '<span class="vec"><i>A</i><i>A</i><sub>2</sub></span>',
                   _vb("i"), _vb("j"), _vb("a")))
            continue
        if i == 66:
            continue                                   # 「所以 a=（2，3）」已并入解首段
        if i in (67, 68):
            if i == 68:
                raw('<p class="calc">同理，%s=－2%s+3%s=（－2，3），'
                    '%s=－2%s－3%s=（－2，－3），<br>%s=2%s－3%s=（2，－3）．</p>'
                    % (_vb("b"), _vb("i"), _vb("j"),
                       _vb("c"), _vb("i"), _vb("j"),
                       _vb("d"), _vb("i"), _vb("j")))
            continue                                   # 块 67 只剩「同理，----」
        if i == 69:
            continue                                   # 图 6.3-10 已随 i==65 排
        if i >= 70:
            break
    return out


def _reshape_633(blocks):
    """6.3.3 平面向量加、减运算的坐标表示（书内页 29–31）。

    坏法：块 81 只剩 `→→` 两个空箭头（探究框里的图 6.3-11 被抽散）；块 89、92 的
    方程组抽成 `{1=3-x，{x=2，即{{2=4-y，解得{{y=2`；块 94 的解法 2 三串连等式挤在
    一行，且带着 `<sub>-</sub>` 噪声。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def xy(n, k):
        return "<i>%s</i><sub>%s</sub>" % (n, k)

    V1 = "%s%s+%s%s" % (xy("x", 1), _vb("i"), xy("y", 1), _vb("j"))
    V2 = "%s%s+%s%s" % (xy("x", 2), _vb("i"), xy("y", 2), _vb("j"))

    for i, b in enumerate(blocks):
        if i < 71:
            continue
        if i == 71:
            # PDF 给这块的 bbox 只包住「6.3.3」编号，标题词排到 x≈325pt
            raw(_h2crop(36, (62, 225, 330, 248), "h633.png"))
            continue
        if i == 72:
            raw('<div class="box think"><div class="tag">思考</div>')
            para("已知 %s=（%s，%s），%s=（%s，%s），你能得出 %s+%s，%s－%s 的坐标吗？"
                 % (_vb("a"), xy("x", 1), xy("y", 1), _vb("b"), xy("x", 2), xy("y", 2),
                    _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            raw("</div>")
            continue
        if i == 73:
            raw('<p class="eq">%s+%s=（%s）+（%s）</p>' % (_vb("a"), _vb("b"), V1, V2))
            raw('<p class="eq">=%s%s+%s%s+%s%s+%s%s</p>'
                % (xy("x", 1), _vb("i"), xy("x", 2), _vb("i"),
                   xy("y", 1), _vb("j"), xy("y", 2), _vb("j")))
            raw('<p class="eq">=（%s+%s）%s+（%s+%s）%s，</p>'
                % (xy("x", 1), xy("x", 2), _vb("i"), xy("y", 1), xy("y", 2), _vb("j")))
            para("即")
            raw('<p class="eq">%s+%s=（%s+%s，%s+%s）．</p>'
                % (_vb("a"), _vb("b"), xy("x", 1), xy("x", 2), xy("y", 1), xy("y", 2)))
            continue
        if i in (74, 75):
            continue                                   # 推导已并进 i==73
        if i == 76:
            para("同理可得")
            raw('<p class="eq">%s－%s=（%s－%s，%s－%s）．</p>'
                % (_vb("a"), _vb("b"), xy("x", 1), xy("x", 2), xy("y", 1), xy("y", 2)))
            continue
        if i == 77:
            raw('<p class="thm">这就是说，两个向量和（差）的坐标分别等于这两个向量相应坐标'
                '的和（差）．</p>')
            continue
        if i == 78:
            raw('<div class="example"><p><span class="no">例 4</span><span class="stem">'
                '已知 %s=（2，1），%s=（－3，4），求 %s+%s，%s－%s 的坐标．</span></p></div>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 79:
            raw('<p class="calc"><span class="lead">解：</span>%s+%s=（2，1）+（－3，4）=（－1，5），'
                '<br>%s－%s=（2，1）－（－3，4）=（5，－3）．</p>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 80:
            raw('<div class="box explore"><div class="tag">探究</div>')
            para("如图 6.3-11，已知 <i>A</i>（%s，%s），<i>B</i>（%s，%s），你能得出 %s 的"
                 "坐标吗？" % (xy("x", 1), xy("y", 1), xy("x", 2), xy("y", 2), _v("A", "B")))
            raw(_img(36, (384, 638, 550, 714), "f6311.png", 250, "图 6.3-11", None))
            raw("</div>")
            continue
        if i in (81, 82, 83):
            if i == 82:
                para("如图 6.3-12，作向量 %s，%s，则" % (_v("O", "A"), _v("O", "B")))
                raw('<p class="eq">%s=%s－%s=（%s，%s）－（%s，%s）</p>'
                    % (_v("A", "B"), _v("O", "B"), _v("O", "A"),
                       xy("x", 2), xy("y", 2), xy("x", 1), xy("y", 1)))
                raw('<p class="eq">=（%s－%s，%s－%s）．</p>'
                    % (xy("x", 2), xy("x", 1), xy("y", 2), xy("y", 1)))
            continue                                   # 块 81 是 `→→` 残片
        if i in (84, 85):
            continue                                   # 图 6.3-12 在 i==86 排
        if i == 86:
            raw(_side2(37, (401, 52, 528, 148), "f6312.png", "图 6.3-12", 200, None))
            para("因此，一个向量的坐标等于表示此向量的有向线段的终点的坐标减去起点的坐标．")
            continue
        if i == 87:
            raw('<div class="example"><p><span class="no">例 5</span><span class="stem">'
                '如图 6.3-13，已知▱<i>ABCD</i> 的三个顶点 <i>A</i>，<i>B</i>，<i>C</i> 的坐标'
                '分别是（－2，1），（－1，3），（3，4），求顶点 <i>D</i> 的坐标．'
                '</span></p></div>')
            continue
        if i == 88:
            raw('<p class="sol"><span class="lead">解法 1：</span>如图 6.3-13，设顶点 <i>D</i> '
                '的坐标为（<i>x</i>，<i>y</i>）．</p>')
            continue
        if i == 89:
            raw('<p class="sol">因为 %s=（－1－（－2），3－1）=（1，2），%s=（3－<i>x</i>，'
                '4－<i>y</i>），又 %s=%s，所以 （1，2）=（3－<i>x</i>，4－<i>y</i>）．</p>'
                % (_v("A", "B"), _v("D", "C"), _v("A", "B"), _v("D", "C")))
            raw('<p class="eq">%s 即 %s，解得 %s．</p>'
                % (_sys(["1=3－<i>x</i>", "2=4－<i>y</i>"]),
                   _sys(["<i>x</i>=2", "<i>y</i>=2"]),
                   _sys(["<i>x</i>=2", "<i>y</i>=2"])))
            para("所以顶点 <i>D</i> 的坐标为（2，2）．")
            continue
        if i == 90:
            raw(_side2(37, (404, 182, 526, 298), "f6313.png", "图 6.3-13", 200, None))
            continue
        if i in (91, 92, 93):
            continue                                   # 方程组与结论已并进 i==89
        if i == 94:
            raw('<p class="sol"><span class="lead">解法 2：</span>如图 6.3-14，由向量加法的'
                '平行四边形法则可知</p>')
            raw('<p class="calc">%s=%s+%s=（－2－（－1），1－3）+（3－（－1），4－3）=（3，－1），'
                '<br>而 %s=%s+%s=（－1，3）+（3，－1）=（2，2）．</p>'
                % (_v("B", "D"), _v("B", "A"), _v("B", "C"),
                   _v("O", "D"), _v("O", "B"), _v("B", "D")))
            continue
        if i == 95:
            raw(_side2(37, (407, 314, 529, 430), "f6314.png", "图 6.3-14", 200, None))
            continue
        if i == 97:
            raw('<aside class="tip"><p>你能比较一下两种解法在思想方法上的异同点吗？</p>'
                '</aside>')
            continue
        if i in (96, 98, 99):
            if i == 98:
                para("所以顶点 <i>D</i> 的坐标为（2，2）．")
            continue
        if i == 100:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．在下列各小题中，已知向量 %s，%s '
                '的坐标，分别求 %s+%s，%s－%s 的坐标：</p>'
                % (_vb("a"), _vb("b"), _vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i in (101, 102):
            if i == 101:
                raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）%s=（－2，4），'
                    '%s=（5，2）；</span><span class="qcol">（2）%s=（4，3），%s=（－3，8）；</span></p>'
                    % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            else:
                raw('<p class="sub" style="padding-left:4em"><span class="qcol">（3）%s=（2，3），'
                    '%s=（－2，－3）；</span><span class="qcol">（4）%s=（3，0），%s=（0，4）．</span></p>'
                    % (_vb("a"), _vb("b"), _vb("a"), _vb("b")))
            continue
        if i == 103:
            raw('<p class="sub" style="padding-left:2em">2．在下列各小题中，已知 <i>A</i>，<i>B</i> '
                '两点的坐标，分别求 %s，%s 的坐标：</p>' % (_v("A", "B"), _v("B", "A")))
            continue
        if i in (104, 105):
            if i == 104:
                raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）<i>A</i>（3，5），'
                    '<i>B</i>（6，9）；</span><span class="qcol">（2）<i>A</i>（－3，4），'
                    '<i>B</i>（6，3）；</span></p>')
            else:
                raw('<p class="sub" style="padding-left:4em"><span class="qcol">（3）<i>A</i>（0，3），'
                    '<i>B</i>（0，5）；</span><span class="qcol">（4）<i>A</i>（3，0），'
                    '<i>B</i>（8，0）．</span></p>')
            continue
        if i == 106:
            raw('<p class="sub" style="padding-left:2em">3．若点 <i>A</i>（0，1），<i>B</i>（1，0），'
                '<i>C</i>（1，2），<i>D</i>（2，1），则 %s 与 %s 有什么位置关系？证明你的猜想．'
                '</p>' % (_v("A", "B"), _v("C", "D")))
            continue
        if i >= 107:
            break
    return out


def _reshape_634(blocks):
    """6.3.4 平面向量数乘运算的坐标表示（书内页 38–40）。

    坏法：下标整体丢失（x1/y1/λ1）；块 133/138/139/140/141/143/149 七处正文被 PDF
    判成 h2；块 132 的中点坐标公式被抽成一行内联文本 `x=x1+x2/2`、方程组大括号丢失；
    块 141 只剩 `→→→→1→` 残片；块 134/144 是公式里残留的小图块；块 150 的探究框
    （图 6.3-18）正文与图整段丢失，只能照原页重写并手裁图。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def V(*items):
        """有向线段：字符串=斜体字母，元组=(字母, 下标)。"""
        h = '<span class="vec">'
        for it in items:
            if isinstance(it, tuple):
                h += "<i>%s</i><sub>%s</sub>" % it
            else:
                h += "<i>%s</i>" % it
        return h + "</span>"

    def fr(n, d):
        return _frac(n, d)

    X1 = "<i>x</i><sub>1</sub>"
    Y1 = "<i>y</i><sub>1</sub>"
    X2 = "<i>x</i><sub>2</sub>"
    Y2 = "<i>y</i><sub>2</sub>"
    P1 = "<i>P</i><sub>1</sub>"
    P2 = "<i>P</i><sub>2</sub>"
    a = _vb("a")
    b = _vb("b")
    OP = V("O", "P")
    OP1 = V("O", ("P", "1"))
    OP2 = V("O", ("P", "2"))
    P1P = V(("P", "1"), "P")
    PP2 = V("P", ("P", "2"))
    P1P2 = V(("P", "1"), ("P", "2"))

    for i, blk in enumerate(blocks):
        if i < 107:
            continue
        if i == 107:
            raw(_h2crop(38, (62, 50, 300, 93), "h634.png"))
            continue
        if i == 108:
            raw('<div class="box think"><div class="tag">思考</div>')
            para("已知 " + a + "=（<i>x</i>，<i>y</i>），你能得出 <i>λ</i>" + a
                 + " 的坐标吗？")
            raw("</div>")
            continue
        if i == 109:
            raw('<p class="eq"><i>λ</i>' + a + "=<i>λ</i>（<i>x</i>" + _vb("i")
                + "+<i>y</i>" + _vb("j") + "）=<i>λ</i><i>x</i>" + _vb("i")
                + "+<i>λ</i><i>y</i>" + _vb("j") + "，</p>")
            para("即")
            raw('<p class="eq"><i>λ</i>' + a + "=（<i>λ</i><i>x</i>，<i>λ</i><i>y</i>）．</p>")
            raw('<p class="thm">这就是说，实数与向量的积的坐标等于用这个实数乘原来向量的'
                '相应坐标．</p>')
            continue
        if i == 110:
            raw('<div class="example"><p><span class="no">例 6</span><span class="stem">'
                '已知 ' + a + "=（2，1），" + b + "=（－3，4），求 3" + a + "+4" + b
                + " 的坐标．</span></p></div>")
            continue
        if i == 111:
            raw('<p class="calc"><span class="lead">解：</span>3' + a + "+4" + b
                + "=3（2，1）+4（－3，4）=（6，3）+（－12，16）<br>=（－6，19）．</p>")
            continue
        if i == 112:
            continue
        if i == 113:
            raw('<div class="box explore"><div class="tag">探究</div>')
            para("如何用坐标表示两个向量共线的条件？")
            raw("</div>")
            continue
        if i == 114:
            para("设 " + a + "=（" + X1 + "，" + Y1 + "），" + b + "=（" + X2 + "，" + Y2
                 + "），其中 " + b + "≠0．我们知道，" + a + "，" + b
                 + " 共线的充要条件是存在实数 <i>λ</i>，使")
            raw('<p class="eq">' + a + "=<i>λ</i>" + b + "．</p>")
            continue
        if i == 115:
            para("如果用坐标表示，可写为")
            raw('<p class="eq">（' + X1 + "，" + Y1 + "）=<i>λ</i>（" + X2 + "，" + Y2
                + "），</p>")
            para("即")
            raw('<p class="eq">' + _sys(["<i>x</i><sub>1</sub>=<i>λ</i><i>x</i><sub>2</sub>",
                                        "<i>y</i><sub>1</sub>=<i>λ</i><i>y</i><sub>2</sub>"])
                + "</p>")
            continue
        if i == 116:
            para("消去 <i>λ</i>，得")
            raw('<p class="eq">' + X1 + Y2 + "－" + X2 + Y1 + "=0．</p>")
            continue
        if i == 117:
            continue
        if i == 118:
            para("这就是说，向量 " + a + "，" + b + " 共线的充要条件是")
            raw('<p class="eq">' + X1 + Y2 + "－" + X2 + Y1 + "=0．</p>")
            continue
        if i == 119:
            raw('<div class="example"><p><span class="no">例 7</span><span class="stem">'
                '已知 ' + a + "=（4，2），" + b + "=（6，<i>y</i>），且 " + a + "∥" + b
                + "，求 <i>y</i>．</span></p></div>")
            continue
        if i == 120:
            raw('<p class="calc"><span class="lead">解：</span>因为 ' + a + "∥" + b
                + "，<br>所以 4<i>y</i>－2×6=0．<br>解得 <i>y</i>=3．</p>")
            continue
        if i == 121:
            continue
        if i == 122:
            raw('<div class="example"><p><span class="no">例 8</span><span class="stem">'
                '已知 <i>A</i>（－1，－1），<i>B</i>（1，3），<i>C</i>（2，5），判断 '
                '<i>A</i>，<i>B</i>，<i>C</i> 三点之间的位置关系．</span></p></div>')
            continue
        if i == 123:
            raw(_side2(39, (425, 45, 545, 210), "f6315.png", "图 6.3-15", 210, None))
            raw('<p class="sol"><span class="lead">解：</span>在平面直角坐标系中作出 '
                '<i>A</i>，<i>B</i>，<i>C</i> 三点（图 6.3-15）．观察图形，我们猜想 '
                '<i>A</i>，<i>B</i>，<i>C</i> 三点共线．下面来证明．</p>')
            continue
        if i == 124:
            raw('<p class="sol">因为 ' + V("A", "B") + "=（1－（－1），3－（－1））=（2，4），"
                "<br>" + V("A", "C") + "=（2－（－1），5－（－1））=（3，6），"
                "<br>又 2×6－4×3=0，<br>所以 " + V("A", "B") + "∥" + V("A", "C")
                + "．</p>")
            continue
        if i in (125, 126):
            continue
        if i == 127:
            raw('<p class="sol">又 直线 <i>AB</i>，直线 <i>AC</i> 有公共点 <i>A</i>，<br>'
                '所以 <i>A</i>，<i>B</i>，<i>C</i> 三点共线．</p>')
            continue
        if i == 128:
            raw('<div class="example"><p><span class="no">例 9</span><span class="stem">'
                '设 <i>P</i> 是线段 ' + P1 + P2 + " 上的一点，点 " + P1 + "，" + P2
                + " 的坐标分别是（" + X1 + "，" + Y1 + "），（" + X2 + "，" + Y2
                + "）．</span></p>")
            raw('<p class="sub" style="padding-left:1.6em">（1）当 <i>P</i> 是线段 '
                + P1 + P2 + " 的中点时，求点 <i>P</i> 的坐标；</p>")
            raw('<p class="sub" style="padding-left:1.6em">（2）当 <i>P</i> 是线段 '
                + P1 + P2 + " 的一个三等分点时，求点 <i>P</i> 的坐标．</p>")
            raw("</div>")
            continue
        if i in (129, 130):
            continue
        if i == 131:
            raw('<p class="sol"><span class="lead">解：</span>（1）如图 6.3-16，由向量的'
                '线性运算可知</p>')
            continue
        if i == 132:
            raw('<aside class="tip"><p>若点 ' + P1 + "，" + P2 + " 的坐标分别为（"
                + X1 + "，" + Y1 + "），（" + X2 + "，" + Y2 + "），线段 " + P1 + P2
                + " 的中点 <i>P</i> 的坐标为（<i>x</i>，<i>y</i>），则</p>"
                + '<p class="eq">'
                + _sys(["<i>x</i>=" + _frac_sm(X1 + "+" + X2, "2"),
                        "<i>y</i>=" + _frac_sm(Y1 + "+" + Y2, "2")]) + "</p>"
                + "<p>此公式为线段 " + P1 + P2 + " 的中点坐标公式．</p></aside>")
            continue
        if i == 133:
            raw('<p class="eq">' + OP + "=" + fr("1", "2") + "（" + OP1 + "+" + OP2
                + "）=（" + fr(X1 + "+" + X2, "2") + "，" + fr(Y1 + "+" + Y2, "2")
                + "）．</p>")
            continue
        if i == 134:
            continue
        if i == 135:
            para("所以，点 <i>P</i> 的坐标是（" + fr(X1 + "+" + X2, "2") + "，"
                 + fr(Y1 + "+" + Y2, "2") + "）．")
            continue
        if i == 136:
            raw(_img(39, (183, 428, 308, 545), "f6316.png", 230, "图 6.3-16", None))
            continue
        if i == 137:
            continue
        if i == 138:
            raw("<p class=\"nj\">（2）如图 6.3-17，当点 <i>P</i> 是线段 " + P1 + P2
                 + " 的一个三等分点时，有两种情况，即 " + P1P + "=" + fr("1", "2") + PP2
                 + " 或 " + P1P + "=2" + PP2 + "．</p>")
            continue
        if i == 139:
            continue
        if i == 140:
            raw("<p class=\"nj\">如果 " + P1P + "=" + fr("1", "2") + PP2
                + "（图 6.3-17（1）），那么</p>")
            continue
        if i == 141:
            continue
        if i == 142:
            raw('<p class="eq">' + OP + "=" + OP1 + "+" + P1P + "=" + OP1 + "+"
                + fr("1", "3") + P1P2 + "</p>")
            continue
        if i == 143:
            raw('<p class="eq">=' + OP1 + "+" + fr("1", "3") + "（" + OP2 + "－" + OP1
                + "）=" + fr("2", "3") + OP1 + "+" + fr("1", "3") + OP2 + "</p>")
            continue
        if i == 144:
            continue
        if i == 145:
            raw('<p class="eq">=（' + fr("2" + X1 + "+" + X2, "3") + "，"
                + fr("2" + Y1 + "+" + Y2, "3") + "），</p>")
            para("即点 <i>P</i> 的坐标是（" + fr("2" + X1 + "+" + X2, "3") + "，"
                 + fr("2" + Y1 + "+" + Y2, "3") + "）．")
            continue
        if i == 146:
            raw(_img(40, (125, 86, 480, 218), "f6317.png", 520, "图 6.3-17", None))
            continue
        if i in (147, 148):
            continue
        if i == 149:
            raw("<p class=\"nj\">同理，如果 " + P1P + "=2" + PP2 + "（图 6.3-17（2）），那么点 <i>P</i> "
                 "的坐标是（" + fr(X1 + "+2" + X2, "3") + "，"
                 + fr(Y1 + "+2" + Y2, "3") + "）．</p>")
            continue
        if i == 150:
            raw('<div class="box explore"><div class="tag">探究</div>')
            para("如图 6.3-18，线段 " + P1 + P2 + " 的端点 " + P1 + "，" + P2
                 + " 的坐标分别是（" + X1 + "，" + Y1 + "），（" + X2 + "，" + Y2
                 + "），点 <i>P</i> 是直线 " + P1 + P2 + " 上的一点．当 " + P1P
                 + "=<i>λ</i>" + PP2 + " 时，点 <i>P</i> 的坐标是什么？")
            raw(_img(40, (238, 368, 382, 476), "f6318.png", 250, "图 6.3-18", None))
            raw("</div>")
            continue
        if i == 151:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．已知 ' + a + "=（3，2），" + b
                + "=（0，－1），求－2" + a + "+4" + b + "，4" + a + "+3" + b
                + " 的坐标．</p>")
            continue
        if i == 152:
            raw('<p class="sub" style="padding-left:2em">2．当 <i>x</i> 为何值时，' + a
                + "=（2，3）与 " + b + "=（<i>x</i>，－6）共线？</p>")
            continue
        if i == 153:
            raw('<p class="sub" style="padding-left:2em">3．若点 <i>A</i>（－2，－3），'
                '<i>B</i>（2，2），<i>C</i>（－1，3），<i>D</i>（－7，－4.5），则 '
                + V("A", "B") + "与 " + V("C", "D") + " 是否共线？</p>")
            continue
        if i == 154:
            raw('<p class="sub" style="padding-left:2em">4．求线段 <i>AB</i> 的中点坐标：</p>')
            continue
        if i == 155:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）<i>A</i>'
                '（2，1），<i>B</i>（4，3）；</span><span class="qcol">（2）<i>A</i>'
                '（－1，2），<i>B</i>（3，6）；</span></p>')
            continue
        if i == 156:
            raw('<p class="sub" style="padding-left:4em">（3）<i>A</i>（5，－4），'
                '<i>B</i>（3，－6）．</p>')
            continue
        if i == 157:
            raw('<p class="sub" style="padding-left:2em">5．已知点 <i>O</i>（0，0），向量 '
                + V("O", "A") + "=（2，3），" + V("O", "B")
                + "=（6，－3），点 <i>P</i> 是线段 <i>AB</i> 的三等分点，求点 <i>P</i> "
                "的坐标．</p>")
            continue
        if i >= 158:
            break
    return out


def _reshape_635(blocks):
    """6.3.5 平面向量数量积的坐标表示（书内页 41–43）。

    坏法：块 160 把「数量积坐标推导 + a·b=x₁x₂+y₁y₂ + |a| 公式 + 两点距离公式」
    四件事塞进一段；块 171/172/178/179 的 `cosθ=(a·b)/(|a||b|)` 被抽成
    `cosθ=ab/ab·=x¹x²+y¹y²` 加一行孤立根号，指数写成 `<sup>1</sup>` 而不是下标；
    块 162/163 是公式里被当成 figure 的碎片；块 193 把练习第 2、3 题粘成一段。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def V(*items):
        h = '<span class="vec">'
        for it in items:
            if isinstance(it, tuple):
                h += "<i>%s</i><sub>%s</sub>" % it
            else:
                h += "<i>%s</i>" % it
        return h + "</span>"

    X1 = "<i>x</i><sub>1</sub>"
    Y1 = "<i>y</i><sub>1</sub>"
    X2 = "<i>x</i><sub>2</sub>"
    Y2 = "<i>y</i><sub>2</sub>"
    a = _vb("a")
    b = _vb("b")
    i_ = _vb("i")
    j_ = _vb("j")
    OA = V("O", "A")
    OB = V("O", "B")
    AB = V("A", "B")
    AC = V("A", "C")
    abs_a = "|" + a + "|"
    abs_b = "|" + b + "|"

    for i, blk in enumerate(blocks):
        if i < 158:
            continue
        if i == 158:
            raw(_h2crop(41, (58, 52, 300, 94), "h635.png"))
            continue
        if i == 159:
            raw('<div class="box explore"><div class="tag">探究</div>')
            para("已知 " + a + "=（" + X1 + "，" + Y1 + "），" + b + "=（" + X2 + "，" + Y2
                 + "），怎样用 " + a + " 与 " + b + " 的坐标表示 " + a + "·" + b + " 呢？")
            raw("</div>")
            continue
        if i == 160:
            raw('<p class="calc" style="padding-left:2em">因为 ' + a + "=" + X1 + i_ + "+"
                + Y1 + j_ + "，" + b + "=" + X2 + i_ + "+" + Y2 + j_ + "，<br>"
                + "所以 " + a + "·" + b + "=（" + X1 + i_ + "+" + Y1 + j_ + "）·（" + X2 + i_
                + "+" + Y2 + j_ + "）=" + X1 + X2 + i_ + "<sup>2</sup>+" + X1 + Y2 + i_ + "·"
                + j_ + "+" + Y1 + X2 + j_ + "·" + i_ + "+" + Y1 + Y2 + j_
                + "<sup>2</sup>．<br>" + "又 " + i_ + "·" + i_ + "=1，" + j_ + "·" + j_
                + "=1，" + i_ + "·" + j_ + "=" + j_ + "·" + i_ + "=0，<br>"
                + "所以 " + a + "·" + b + "=" + X1 + X2 + "+" + Y1 + Y2 + "．</p>")
            raw('<p class="thm">这就是说，两个向量的数量积等于它们对应坐标的乘积的和．</p>')
            para("由此可得")
            raw('<p class="calc" style="padding-left:2em">（1）若 ' + a + "=（<i>x</i>，<i>y</i>），则 "
                + abs_a + "<sup>2</sup>=<i>x</i><sup>2</sup>+<i>y</i><sup>2</sup>，或 "
                + abs_a + "=" + _sq("<i>x</i><sup>2</sup>+<i>y</i><sup>2</sup>") + "．</p>")
            para("如果表示向量 " + a + " 的有向线段的起点和终点的坐标分别为（" + X1 + "，"
                 + Y1 + "），（" + X2 + "，" + Y2 + "），那么")
            raw('<p class="eq">' + a + "=（" + X2 + "－" + X1 + "，" + Y2 + "－" + Y1 + "），</p>")
            raw('<p class="eq">' + abs_a + "=" + _sq("（" + X2 + "－" + X1 + "）<sup>2</sup>+（"
                + Y2 + "－" + Y1 + "）<sup>2</sup>") + "．</p>")
            continue
        if i == 161:
            raw('<p class="calc" style="padding-left:2em">（2）设 ' + a + "，" + b + " 是非零向量，"
                + a + "=（" + X1 + "，" + Y1 + "），" + b + "=（" + X2 + "，" + Y2 + "），则</p>")
            raw('<p class="eq">' + a + "⊥" + b + " ⇔ " + X1 + X2 + "+" + Y1 + Y2 + "=0．</p>")
            continue
        if i in (162, 163):
            continue
        if i == 164:
            raw('<div class="example"><p><span class="no">例 10</span><span class="stem">'
                '若点 <i>A</i>（1，2），<i>B</i>（2，3），<i>C</i>（－2，5），则△<i>ABC</i> '
                '是什么形状？证明你的猜想．</span></p></div>')
            continue
        if i == 165:
            raw(_side2(41, (428, 440, 532, 550), "f6319.png", "图 6.3-19", 210, None))
            raw('<p class="sol"><span class="lead">解：</span>如图 6.3-19，在平面直角坐标系中'
                '画出点 <i>A</i>，<i>B</i>，<i>C</i>，我们发现△<i>ABC</i> 是直角三角形．'
                '证明如下．</p>')
            continue
        if i in (166, 167):
            continue
        if i == 168:
            raw('<p class="sol">因为 ' + AB + "=（2－1，3－2）=（1，1），<br>" + AC
                + "=（－2－1，5－2）=（－3，3），<br>所以 " + AB + "·" + AC
                + "=1×（－3）+1×3=0．</p>")
            continue
        if i == 169:
            raw('<p class="sol">于是 ' + AB + "⊥" + AC + "．</p>")
            continue
        if i == 170:
            raw('<p class="sol">因此，△<i>ABC</i> 是直角三角形．</p>')
            continue
        if i == 171:
            raw('<p class="calc" style="padding-left:2em">设 ' + a + "，" + b
                + " 都是非零向量，" + a + "=（" + X1 + "，" + Y1 + "），" + b + "=（" + X2 + "，"
                + Y2 + "），<i>θ</i> 是 " + a + " 与 " + b + " 的夹角，根据向量数量积的定义"
                "及坐标表示可得</p>")
            raw('<p class="eq"><i>cosθ</i>=' + _frac(a + "·" + b, abs_a + abs_b) + "="
                + _frac(X1 + X2 + "+" + Y1 + Y2,
                        _sq(X1 + "<sup>2</sup>+" + Y1 + "<sup>2</sup>")
                        + _sq(X2 + "<sup>2</sup>+" + Y2 + "<sup>2</sup>")) + "．</p>")
            continue
        if i in (172, 173):
            continue
        if i == 174:
            raw('<div class="example"><p><span class="no">例 11</span><span class="stem">'
                '设 ' + a + "=（5，－7），" + b + "=（－6，－4），求 " + a + "·" + b + " 及 "
                + a + "，" + b + " 的夹角 <i>θ</i>（精确到 1°）．</span></p></div>")
            continue
        if i == 175:
            raw('<p class="calc"><span class="lead">解：</span>' + a + "·" + b
                + "=5×（－6）+（－7）×（－4）<br>=－30+28<br>=－2．</p>")
            continue
        if i in (176, 177):
            continue
        if i == 178:
            raw('<p class="sol nj">因为 ' + abs_a + "=" + _sq("5<sup>2</sup>+（－7）<sup>2</sup>")
                + "=" + _sq("74") + "，" + abs_b + "="
                + _sq("（－6）<sup>2</sup>+（－4）<sup>2</sup>") + "=" + _sq("52")
                + "，所以用计算器计算可得</p>")
            raw('<p class="eq"><i>cosθ</i>=' + _frac("－2", _sq("74") + "×" + _sq("52"))
                + "≈－0.03．</p>")
            continue
        if i == 179:
            continue
        if i == 180:
            raw('<p class="sol">利用计算工具可得 <i>θ</i>≈92°．</p>')
            continue
        if i == 181:
            raw('<div class="example"><p><span class="no">例 12</span><span class="stem">'
                '用向量方法证明两角差的余弦公式 <i>cos</i>（<i>α</i>－<i>β</i>）'
                '=<i>cosαcosβ</i>+<i>sinαsinβ</i>．</span></p></div>')
            continue
        if i == 182:
            raw('<p class="sol"><span class="lead">证明：</span>如图 6.3-20，在平面直角坐标系 '
                '<i>Oxy</i> 内作单位圆 <i>O</i>，以 <i>x</i> 轴的非负半轴为始边作角 <i>α</i>，'
                '<i>β</i>，它们的终边与单位圆 <i>O</i> 的交点分别为 <i>A</i>，<i>B</i>．则</p>')
            raw('<p class="eq">' + OA + "=（<i>cosα</i>，<i>sinα</i>），" + OB
                + "=（<i>cosβ</i>，<i>sinβ</i>）．</p>")
            continue
        if i == 183:
            raw(_img(42, (133, 358, 472, 508), "f6320.png", 420, "图 6.3-20", None))
            continue
        if i in (184, 185):
            continue
        if i == 186:
            raw('<p class="sol">由向量数量积的坐标表示，有</p>')
            raw('<p class="eq">' + OA + "·" + OB
                + "=<i>cosαcosβ</i>+<i>sinαsinβ</i>．</p>")
            continue
        if i == 187:
            raw('<p class="sol">设 ' + OA + " 与 " + OB + " 的夹角为 <i>θ</i>，则</p>")
            raw('<p class="eq">' + OA + "·" + OB + "=|" + OA + "||" + OB
                + "|<i>cosθ</i>=<i>cosθ</i>．</p>")
            raw('<p class="sol">所以 <i>cosθ</i>=<i>cosαcosβ</i>+<i>sinαsinβ</i>．</p>')
            continue
        if i == 188:
            raw('<p class="sol">另一方面，由图 6.3-20（1）可知，<i>α</i>=2<i>kπ</i>+<i>β</i>'
                '+<i>θ</i>；由图 6.3-20（2）可知，<i>α</i>=2<i>kπ</i>+<i>β</i>－<i>θ</i>．'
                '于是 <i>α</i>－<i>β</i>=2<i>kπ</i>±<i>θ</i>，<i>k</i>∈<b>Z</b>．所以 '
                '<i>cos</i>（<i>α</i>－<i>β</i>）=<i>cosθ</i>．</p>')
            continue
        if i == 189:
            para("于是")
            continue
        if i == 190:
            raw('<aside class="note"><p>运用向量工具进行探索，过程多么简洁啊！</p></aside>')
            continue
        if i == 191:
            raw('<p class="eq"><i>cos</i>（<i>α</i>－<i>β</i>）'
                '=<i>cosαcosβ</i>+<i>sinαsinβ</i>．</p>')
            continue
        if i == 192:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．已知 ' + a + "=（－3，4），" + b
                + "=（5，2），求 " + a + "，" + b + "，" + a + "·" + b + "．</p>")
            continue
        if i == 193:
            raw('<p class="sub" style="padding-left:2em">2．已知 ' + a + "=（2，3），" + b
                + "=（－2，4），" + _vb("c") + "=（－1，－2）．求 " + a + "·" + b + "，（"
                + a + "+" + b + "）·（" + a + "－" + b + "），" + a + "·（" + b + "+"
                + _vb("c") + "），（" + a + "+" + b + "）<sup>2</sup>．</p>")
            raw('<p class="sub" style="padding-left:2em">3．已知 ' + a + "=（3，2），" + b
                + "=（5，－7），利用计算工具，求 " + a + " 与 " + b
                + " 的夹角 <i>θ</i>（精确到 1°）．</p>")
            continue
        if i >= 194:
            break
    return out


def _reshape_63x(blocks):
    """习题 6.3（书内页 43–44）。

    坏法：三张图的图注「（第1题）」「（第11题）」「（第15题）」被文本层粘进题干末尾
    （块 199、219、228）；块 208 是第 7 题第（3）小问却单独成块、前面丢了编号；
    块 219/220 把「用向量方法证明你的结论」切断；有向线段一律 `A<sup></sup><sup></sup>→B`。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def q(n, h, ind=2):
        raw('<p class="sub" style="padding-left:%dem">%s．%s</p>' % (ind, n, h))

    def qq(h, ind=4):
        raw('<p class="sub" style="padding-left:%dem">%s</p>' % (ind, h))

    def V(*items):
        h = '<span class="vec">'
        for it in items:
            if isinstance(it, tuple):
                h += "<i>%s</i><sub>%s</sub>" % it
            else:
                h += "<i>%s</i>" % it
        return h + "</span>"

    a = _vb("a")
    b = _vb("b")
    fr = _frac

    for i, blk in enumerate(blocks):
        if i < 194:
            continue
        if i == 194:
            raw(_h2crop(43, (262, 192, 474, 240), "x63.png"))
            continue
        if i == 195:
            raw('<p class="grp">复习巩固</p>')
            continue
        if i == 196:
            raw('<div class="jq"><p class="sub" style="padding-left:2em">1．如图，在△<i>ABC</i> 中，'
                + V("A", "D") + "=" + fr("1", "3") + V("A", "B")
                + "，点 <i>E</i> 是 <i>CD</i> 的中点．设 " + V("A", "B") + "=" + a + "，"
                + V("A", "C") + "=" + b + "，用 " + a + "，" + b + " 表示 " + V("C", "D")
                + "，" + V("A", "E") + "．</p></div>")
            continue
        if i == 197:
            q(2, "已知作用在坐标原点的三个力分别为 <b>F</b><sub>1</sub>=（3，4），"
                 "<b>F</b><sub>2</sub>=（2，－5），<b>F</b><sub>3</sub>=（3，1），求作用在"
                 "原点的合力 <b>F</b><sub>1</sub>+<b>F</b><sub>2</sub>+<b>F</b><sub>3</sub> "
                 "的坐标．")
            continue
        if i == 198:
            raw(_side2(43, (408, 268, 520, 368), "x63q1.png", "（第 1 题）", 190))
            continue
        if i == 199:
            q(3, "在下列各小题中，已知向量 " + a + " 的坐标，以及表示 " + a + " 的有向线段 "
                 + V("A", "B") + " 的起点 <i>A</i> 的坐标，求终点 <i>B</i> 的坐标：")
            continue
        if i == 200:
            qq('<span class="qcol">（1）' + a + "=（－2，1），<i>A</i>（0，0）；</span>"
               '<span class="qcol">（2）' + a + "=（1，3），<i>A</i>（－1，5）；</span>")
            continue
        if i == 201:
            qq("（3）" + a + "=（－2，－5），<i>A</i>（3，7）．")
            continue
        if i == 202:
            q(4, "已知▱<i>ABCD</i> 的顶点 <i>A</i>（－1，－2），<i>B</i>（3，－1），"
                 "<i>C</i>（5，6），求顶点 <i>D</i> 的坐标．")
            continue
        if i == 203:
            q(5, "已知点 <i>O</i>（0，0），<i>A</i>（1，2），<i>B</i>（－1，3），且 "
                 + '<span class="vec"><i>O</i><i>A</i><i>′</i></span>' + "=2"
                 + V("O", "A") + "，" + '<span class="vec"><i>O</i><i>B</i><i>′</i></span>'
                 + "=3" + V("O", "B") + "，求点 <i>A</i>′，<i>B</i>′ 及向量 "
                 + '<span class="vec"><i>A</i><i>′</i><i>B</i><i>′</i></span>' + " 的坐标．")
            continue
        if i == 204:
            q(6, "已知点 <i>A</i>（1，1），<i>B</i>（－1，5），且 " + V("A", "C") + "="
                 + fr("1", "2") + V("A", "B") + "，" + V("A", "D") + "=2" + V("A", "B")
                 + "，" + V("A", "E") + "=－" + fr("1", "2") + V("A", "B")
                 + "，求点 <i>C</i>，<i>D</i>，<i>E</i> 的坐标．")
            continue
        if i == 205:
            q(7, "你认为下列各组点具有什么样的位置关系？证明你的猜想．")
            continue
        if i == 206:
            qq("（1）<i>A</i>（1，2），<i>B</i>（－3，－4），<i>C</i>（2，3.5）；")
            continue
        if i == 207:
            qq("（2）<i>P</i>（－1，2），<i>Q</i>（0.5，0），<i>R</i>（5，－6）；")
            continue
        if i == 208:
            qq("（3）<i>E</i>（9，1），<i>F</i>（1，－3），<i>G</i>（8，0.5）．")
            continue
        if i == 209:
            q(8, "分别在平面直角坐标系中作出下列各组点，猜想以 <i>A</i>，<i>B</i>，<i>C</i> "
                 "为顶点的三角形的形状，然后给出证明：")
            continue
        if i == 210:
            qq("（1）<i>A</i>（－1，－4），<i>B</i>（5，2），<i>C</i>（3，4）；")
            continue
        if i == 211:
            qq("（2）<i>A</i>（－2，－3），<i>B</i>（19，4），<i>C</i>（－1，－6）；")
            continue
        if i == 212:
            qq("（3）<i>A</i>（2，5），<i>B</i>（5，2），<i>C</i>（10，7）．")
            continue
        if i == 213:
            q(9, "已知 |" + a + "|=3，" + b + "=（1，2），且 " + a + "∥" + b + "，求 "
                 + a + " 的坐标．")
            continue
        if i == 214:
            q(10, "已知 " + a + "=（4，2），求与 " + a + " 垂直的单位向量的坐标．")
            continue
        if i == 215:
            raw('<p class="grp">综合运用</p>')
            continue
        if i == 216:
            raw('<div class="jq"><p class="sub" style="padding-left:2em">11．如图，在平行四边形 '
                '<i>ABCD</i> 中，点 <i>E</i> 是 <i>AB</i> 的中点，点 <i>F</i>，<i>G</i> 分别是 '
                '<i>AD</i>，<i>BC</i> 的三等分点（' + V("A", "F") + "=" + fr("1", "3")
                + V("A", "D") + "，" + V("B", "G") + "=" + fr("1", "3") + V("B", "C")
                + "）．设 " + V("A", "B") + "=" + a + "，" + V("A", "D") + "=" + b + "，</p>")
            raw('<p class="sub" style="padding-left:3em">（1）用 ' + a + "，" + b + " 表示 "
                + V("E", "F") + "，" + V("E", "G") + "．</p>")
            raw('<p class="sub" style="padding-left:3em">（2）如果 ' + b + "=" + fr("3", "2")
                + a + "，" + V("E", "F") + "，" + V("E", "G")
                + " 有什么位置关系？用向量方法证明你的结论．</p></div>")
            continue
        if i == 217:
            raw(_side2(44, (410, 75, 530, 167), "x63q11.png", "（第 11 题）", 200))
            continue
        if i in (218, 219, 220):
            continue
        if i == 221:
            q(12, "已知点 <i>O</i>（0，0），<i>A</i>（1，2），<i>B</i>（4，5），" + V("O", "P")
                 + "=" + V("O", "A") + "+<i>t</i>" + V("A", "B") + "．当 <i>t</i>=1，"
                 + fr("1", "2") + "，－2，2 时，分别求点 <i>P</i> 的坐标．")
            continue
        if i == 222:
            q(13, "已知 <i>A</i>（2，3），<i>B</i>（4，－3），点 <i>P</i> 在线段 <i>AB</i> "
                 "的延长线上，且 " + V("A", "P") + "=" + fr("3", "2") + V("P", "B")
                 + "，求点 <i>P</i> 的坐标．")
            continue
        if i == 223:
            q(14, "求证：以 <i>A</i>（1，0），<i>B</i>（5，－2），<i>C</i>（8，4），"
                 "<i>D</i>（4，6）为顶点的四边形是一个矩形．")
            continue
        if i == 224:
            raw('<p class="grp">拓广探索</p>')
            continue
        if i == 225:
            raw('<div class="jq"><p class="sub" style="padding-left:2em">15．如图，设 <i>Ox</i>，'
                '<i>Oy</i> 是平面内相交成 60° 角的两条数轴，' + _vb("e<sub>1</sub>") + "，"
                + _vb("e<sub>2</sub>") + " 分别是与 <i>x</i> 轴、<i>y</i> 轴正方向同向的单位"
                "向量．若向量 " + V("O", "P") + '=<i>x</i>' + _vb("e<sub>1</sub>") + "+<i>y</i>"
                + _vb("e<sub>2</sub>") + "，则把有序数对（<i>x</i>，<i>y</i>）叫做向量 "
                + V("O", "P") + " 在坐标系 <i>Oxy</i> 中的坐标．设 " + V("O", "P") + "=3"
                + _vb("e<sub>1</sub>") + "+2" + _vb("e<sub>2</sub>") + "，</p>")
            raw('<p class="sub" style="padding-left:3em">（1）计算 |' + V("O", "P")
                + "| 的大小；</p>")
            raw('<p class="sub" style="padding-left:3em">（2）根据平面向量基本定理判断，本题中'
                '对向量坐标的规定是否合理．</p></div>')
            continue
        if i == 226:
            raw(_side2(44, (394, 383, 530, 477), "x63q15.png", "（第 15 题）", 210))
            continue
        if i in (227, 228, 229):
            continue
        if i == 230:
            q(16, "用向量方法证明：对于任意的 <i>a</i>，<i>b</i>，<i>c</i>，<i>d</i>∈<b>R</b>，"
                 "恒有不等式（<i>ac</i>+<i>bd</i>）<sup>2</sup>≤（<i>a</i><sup>2</sup>+<i>b</i>"
                 "<sup>2</sup>）（<i>c</i><sup>2</sup>+<i>d</i><sup>2</sup>）．")
            continue
    return out


def _reshape_641(blocks):
    """6.4.1 平面几何中的向量方法（书内页 45–47）。

    坏法：块 0 是章扉页的题记（不进正文）；块 6 的「分析」把 AB→/AC→/DE→/BC→ 抽成
    空的有向线段；块 24 把「第一步」「第二步」和两条式子塞成一段；第 2、3 题的图被抽成
    两块 figure（顺序是右先左后）+ 一块 imgline，图注「（第2题）（第3题）」粘在末块。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>" + "")

    def V(*items):
        h = '<span class="vec">'
        for it in items:
            if isinstance(it, tuple):
                h += "<i>%s</i><sub>%s</sub>" % it
            else:
                h += "<i>%s</i>" % it
        return h + "</span>"

    a = _vb("a")
    b = _vb("b")
    AB, AC, DE, BC = V("A", "B"), V("A", "C"), V("D", "E"), V("B", "C")
    AD, AE = V("A", "D"), V("A", "E")
    DB = V("D", "B")

    for i, blk in enumerate(blocks):
        if i == 0:
            continue
        if i == 1:
            out.append({"kind": "h1", "text": "平面向量的应用"})
            continue
        if i == 2:
            para("前面我们学习了平面向量的概念和运算，并通过平面向量基本定理，把向量的运算"
                 "化归为实数的运算．本节我们将学习运用向量方法解决平面几何、物理中的问题，"
                 "感受向量在解决数学和实际问题中的作用．同时我们还将借助向量的运算，探索"
                 "三角形边长与角度的关系，把解直角三角形问题拓展到解任意三角形问题．")
            continue
        if i == 3:
            raw(_h2crop(45, (58, 283, 300, 330), "h641.png"))
            continue
        if i == 4:
            para("由于向量的线性运算和数量积运算具有鲜明的几何背景，平面几何图形的许多性质，"
                 "如全等、相似、长度、夹角等都可以由向量的线性运算及数量积表示出来，因此"
                 "平面几何中的许多问题都可用向量运算的方法加以解决．下面通过两个具体实例，"
                 "说明向量方法在平面几何中的应用．")
            continue
        if i == 5:
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">'
                '如图 6.4-1，<i>DE</i> 是△<i>ABC</i> 的中位线，用向量方法证明：<i>DE</i>∥'
                '<i>BC</i>，<i>DE</i>=' + _frac("1", "2") + '<i>BC</i>．</span></p></div>')
            continue
        if i == 6:
            raw('<p class="sol">分析：初中证明这个结论时要加辅助线，有一定难度．如果用向量'
                '方法证明这个结论，可以取｛' + AB + "，" + AC + "｝为基底，用 " + AB + "，"
                + AC + " 表示 " + DE + "，" + BC + "，证明 " + DE + "=" + _frac("1", "2")
                + BC + " 即可．</p>")
            continue
        if i == 7:
            raw(_side2(45, (409, 446, 500, 545), "f641.png", "图 6.4-1", 180, None))
            continue
        if i == 8:
            continue
        if i == 9:
            raw('<p class="sol"><span class="lead">证明：</span>如图 6.4-2，因为 <i>DE</i> 是'
                '△<i>ABC</i> 的中位线，所以 ' + AD + "=" + _frac("1", "2") + AB + "，" + AE
                + "=" + _frac("1", "2") + AC + "．</p>")
            continue
        if i == 10:
            raw('<p class="calc">从而 ' + DE + "=" + AE + "－" + AD + "=" + _frac("1", "2") + AC
                + "－" + _frac("1", "2") + AB + "=" + _frac("1", "2") + "（" + AC + "－" + AB
                + "）．</p>")
            continue
        if i == 11:
            raw('<p class="calc">又 ' + BC + "=" + AC + "－" + AB + "，所以 " + DE + "="
                + _frac("1", "2") + BC + "．</p>")
            continue
        if i == 12:
            raw(_side2(45, (403, 599, 494, 698), "f642.png", "图 6.4-2", 180, None))
            continue
        if i == 13:
            continue
        if i == 14:
            raw('<p class="nj">于是 <i>DE</i>∥<i>BC</i>，<i>DE</i>=' + _frac("1", "2")
                + "<i>BC</i>．</p>")
            continue
        if i == 15:
            para("平面几何经常涉及距离（线段长度）和角度问题，而平面向量的运算，特别是"
                 "数量积主要涉及向量的模以及向量之间的夹角，因此我们可以用向量方法解决某些"
                 "几何问题．用向量方法解决几何问题时，通常先用向量表示相应的点、线段、"
                 "夹角等几何元素，然后通过向量的运算来研究点、线段等元素之间的关系，最后"
                 "再把运算结果“翻译”成几何关系，便得到几何问题的结论．")
            continue
        if i == 16:
            para("用向量方法解决平面几何问题的“三步曲”：")
            continue
        if i == 17:
            raw('<p class="sub" style="padding-left:2em">（1）建立平面几何与向量的联系，'
                '用向量表示问题中涉及的几何元素，将平面几何问题转化为向量问题；</p>')
            continue
        if i == 18:
            raw('<p class="sub" style="padding-left:2em">（2）通过向量运算，研究几何元素'
                '之间的关系，如距离、夹角等问题；</p>')
            continue
        if i == 19:
            raw('<p class="sub" style="padding-left:2em">（3）把运算结果“翻译”成几何关系．</p>')
            continue
        if i == 20:
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">'
                '如图 6.4-3，已知平行四边形 <i>ABCD</i>，你能发现对角线 <i>AC</i> 和 '
                '<i>BD</i> 的长度与两条邻边 <i>AB</i> 和 <i>AD</i> 的长度之间的关系吗？'
                '</span></p></div>')
            continue
        if i == 21:
            raw(_side2(46, (419, 275, 540, 350), "f643.png", "图 6.4-3", 190, None))
            continue
        if i == 22:
            continue
        if i == 23:
            raw('<p class="sol">分析：平行四边形中与两条对角线对应的向量恰是与两条邻边对应'
                '的两个向量的和与差，我们可以通过向量运算来探索它们的模之间的关系．</p>')
            continue
        if i == 24:
            raw(_side2(46, (419, 398, 540, 472), "f644.png", "图 6.4-4", 190, None))
            raw('<p class="sol"><span class="lead">解：</span>第一步，建立平面几何与向量的'
                '联系，用向量表示问题中的几何元素，将平面几何问题转化为向量问题：如图 '
                '6.4-4，取｛' + AB + "，" + AD + "｝为基底，设 " + AB + "=" + a + "，" + AD
                + "=" + b + "，则 " + AC + "=" + a + "+" + b + "，" + DB + "=" + a + "－"
                + b + "．</p>")
            raw('<p class="calc">第二步，通过向量运算，研究几何元素之间的关系：<br>'
                + AC + "<sup>2</sup>=（" + a + "+" + b + "）<sup>2</sup>=" + a
                + "<sup>2</sup>+2" + a + "·" + b + "+" + b + "<sup>2</sup>，<br>" + DB
                + "<sup>2</sup>=（" + a + "－" + b + "）<sup>2</sup>=" + a
                + "<sup>2</sup>－2" + a + "·" + b + "+" + b + "<sup>2</sup>．</p>")
            continue
        if i == 25:
            continue
        if i == 26:
            continue
        if i == 27:
            raw('<aside class="note"><p>你能用自然语言叙述这个关系式的意义吗？</p></aside>')
            continue
        if i == 28:
            raw('<p class="calc">上面两式相加，得 ' + AC + "<sup>2</sup>+" + DB
                + "<sup>2</sup>=2（" + a + "<sup>2</sup>+" + b + "<sup>2</sup>）．</p>")
            continue
        if i == 29:
            raw('<p class="calc">第三步，把运算结果“翻译”成几何关系：<i>AC</i><sup>2</sup>+'
                '<i>BD</i><sup>2</sup>=2（<i>AB</i><sup>2</sup>+<i>AD</i><sup>2</sup>）．</p>')
            continue
        if i == 30:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．证明：等腰三角形的两个底角相等．</p>')
            continue
        if i == 31:
            raw('<p class="sub" style="padding-left:2em">2．如下页图，正方形 <i>ABCD</i> 的'
                '边长为 ' + a + "，<i>E</i> 是 <i>AB</i> 的中点，<i>F</i> 是 <i>BC</i> 边上"
                "靠近点 <i>B</i> 的三等分点，<i>AF</i> 与 <i>DE</i> 交于点 <i>M</i>，求 "
                "∠<i>EMF</i> 的余弦值．</p>")
            continue
        if i == 32:
            raw('<p class="sub" style="padding-left:2em">3．如图，在△<i>ABC</i> 中，点 <i>O</i> '
                '是 <i>BC</i> 的中点，过点 <i>O</i> 的直线分别交直线 <i>AB</i>，<i>AC</i> 于'
                '不同的两点 <i>M</i>，<i>N</i>．</p>')
            continue
        if i == 33:
            raw('<p class="sub" style="padding-left:2em">设 ' + AB + "=<i>m</i>" + V("A", "M")
                + "，" + AC + "=<i>n</i>" + V("A", "N") + "，求 <i>m</i>+<i>n</i> 的值．</p>")
            continue
        if i == 34:
            raw(_figrow2([(47, (157, 95, 253, 200), "f64q2.png", 150, "（第 2 题）"),
                          (47, (301, 80, 441, 204), "f64q3.png", 220, "（第 3 题）")]))
            continue
        if i in (35, 36, 37):
            continue
        if i >= 38:
            break
    return out


def _reshape_642(blocks):
    """6.4.2 向量在物理中的应用举例（书内页 47–49）。

    坏法：块 43 的 |F₁|=|G|/(2cos(θ/2)) 被抽成「可以知道GF1=．」，分母「2cos(θ/2)」
    跑到块 44 最前面；块 44、49 把多个 θ/2、π/3 分式塞成长段；块 48 的探究框两个小问
    整段丢失（照 p47 原页补）；块 55 的 √(v₁²−v₂²) 抽成 `v=<sup> </sup>√v1²-v2²`，
    t=d/v 的两个分式挤在一起还多出一个 `05`。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    a = _vb("a")
    th2 = _frac("θ", "2")
    F1 = "<b>F</b><sub>1</sub>"
    F2 = "<b>F</b><sub>2</sub>"
    G = "<b>G</b>"
    v1 = "<i>v</i><sub>1</sub>"
    v2 = "<i>v</i><sub>2</sub>"

    for i, blk in enumerate(blocks):
        if i < 38:
            continue
        if i == 38:
            raw(_h2crop(47, (58, 246, 300, 293), "h642.png"))
            continue
        if i == 39:
            para("下面，我们再来感受一下向量在物理中的应用．")
            continue
        if i == 40:
            raw('<div class="example"><p><span class="no">例 3</span><span class="stem">'
                '在日常生活中，我们有这样的经验：两个人共提一个旅行包，两个拉力夹角越大'
                '越费力；在单杠上做引体向上运动，两臂的夹角越小越省力．你能从数学的角度'
                '解释这种现象吗？</span></p></div>')
            continue
        if i == 41:
            raw('<p class="sol">分析：不妨以两人共提旅行包为例，只要研究清楚两个拉力的合力、'
                '旅行包所受的重力以及两个拉力的夹角三者之间的关系，就可以获得问题的数学'
                '解释．</p>')
            continue
        if i == 42:
            raw('<p class="sol"><span class="lead">解：</span>先来看共提旅行包的情况．如图 '
                '6.4-5，设作用在旅行包上的两个拉力分别为 ' + F1 + "，" + F2
                + "，为方便起见，我们不妨设 |" + F1 + "|=|" + F2 + "|．另设 " + F1 + "，"
                + F2 + " 的夹角为 <i>θ</i>，旅行包所受的重力为 " + G + "．</p>")
            continue
        if i == 43:
            raw('<p class="sol">由向量的平行四边形法则、力的平衡以及直角三角形的知识，'
                '可以知道</p>')
            raw('<p class="eq">|' + F1 + "|=" + _frac("|" + G + "|", "2<i>cos</i>"
                + _frac_sm("θ", "2")) + "．</p>")
            continue
        if i == 44:
            raw(_side2(47, (436, 477, 530, 578), "f645.png", "图 6.4-5", 175, None))
            raw('<p class="sol">这里，|' + G + "| 为定值．分析上面的式子，我们发现，当 "
                '<i>θ</i> 由 0 逐渐变大到 <i>π</i> 时，' + th2 + " 由 0 逐渐变大到 "
                + _frac("π", "2") + "，<i>cos</i>" + th2 + " 的值由大逐渐变小，此时 |" + F1
                + "| 由小逐渐变大；反之，当 <i>θ</i> 由 <i>π</i> 逐渐变小到 0 时，" + th2
                + " 由 " + _frac("π", "2") + " 逐渐变小到 0，<i>cos</i>" + th2
                + " 的值由小逐渐变大，此时 |" + F1 + "| 由大逐渐变小．这就是说，" + F1
                + "，" + F2 + " 之间的夹角越大越费力，夹角越小越省力．</p>")
            continue
        if i in (45, 46):
            continue
        if i == 47:
            raw('<p class="sol">同理，在单杠上做引体向上运动，两臂的夹角越小越省力．</p>')
            continue
        if i == 48:
            raw('<div class="box explore"><div class="tag">探究</div>')
            raw('<p>（1）当 <i>θ</i> 为何值时，|' + F1 + "| 最小？最小值是多少？</p>")
            raw('<p>（2）|' + F1 + "| 能等于 |" + G + "| 吗？为什么？</p>")
            raw("</div>")
            continue
        if i == 49:
            raw('<p class="nj">事实上，要使 |' + F1 + "| 最小，只需 <i>cos</i>" + th2
                + " 最大，此时 <i>cos</i>" + th2 + "=1，可得 <i>θ</i>=0．于是 |" + F1
                + "| 的最小值为 " + _frac("|" + G + "|", "2") + "．若要使 |" + F1 + "|=|" + G
                + "|，只需 <i>cos</i>" + th2 + "=" + _frac("1", "2") + "，此时 " + th2 + "="
                + _frac("π", "3") + "，即 <i>θ</i>=" + '<span style="white-space:nowrap">' + _frac("2π", "3") + "．</span></p>")
            continue
        if i == 50:
            raw('<div class="example"><p><span class="no">例 4</span><span class="stem">'
                '如图 6.4-6，一条河两岸平行，河的宽度 <i>d</i>=500 m，一艘船从河岸边的 '
                '<i>A</i> 地出发，向河对岸航行．已知船的速度 <b>v</b><sub>1</sub> 的大小为 '
                '|' + v1 + "|=10 km/h，水流速度 <b>v</b><sub>2</sub> 的大小为 |" + v2
                + "|=2 km/h，那么当航程最短时，这艘船行驶完全程需要多长时间"
                '（精确到 0.1 min）？</span></p></div>')
            continue
        if i == 51:
            raw('<p class="sol">分析：如果水是静止的，那么船只要取垂直于河岸的方向行驶，'
                '就能使航程最短，此时所用时间也是最短的．考虑到水的流速，要使航程最短，'
                '船的速度与水流速度的合速度 <b>v</b> 必须垂直于河岸．</p>')
            continue
        if i == 52:
            raw(_side2(48, (364, 135, 540, 278), "f646.png", "图 6.4-6", 235, None))
            continue
        if i == 53:
            continue
        if i == 54:
            raw('<p class="sol"><span class="lead">解：</span>设点 <i>B</i> 是河对岸一点，'
                '<i>AB</i> 与河岸垂直，那么当这艘船实际沿着 <i>AB</i> 方向行驶时，船的航程'
                '最短．</p>')
            continue
        if i == 55:
            raw('<p class="nj">如图 6.4-7，设 <b>v</b>=<b>v</b><sub>1</sub>+<b>v</b><sub>2</sub>，'
                '则 |<b>v</b>|=' + _sq("|" + v1 + "|<sup>2</sup>－|" + v2
                + "|<sup>2</sup>") + "=" + _sq("96") + "（km/h）．此时，船的航行时间</p>")
            raw('<p class="eq"><i>t</i>=' + _frac("<i>d</i>", "|<b>v</b>|") + "="
                + _frac("0.5", _sq("96")) + "×60≈3.1（min）．</p>")
            continue
        if i == 56:
            raw(_side2(48, (458, 328, 519, 457), "f647.png", "图 6.4-7", 92, None))
            continue
        if i == 57:
            continue
        if i == 58:
            raw('<p class="sol">所以，当航程最短时，这艘船行驶完全程需要 3.1 min．</p>')
            continue
        if i == 59:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．一物体在力 <b>F</b> 的作用下，由点 '
                '<i>A</i>（20，15）移动到点 <i>B</i>（7，0）．已知 <b>F</b>=（4，－5），'
                '求 <b>F</b> 对该物体所做的功．</p>')
            continue
        if i == 60:
            raw('<p class="sub" style="padding-left:2em">2．如图，一滑轮组中有两个定滑轮 '
                '<i>A</i>，<i>B</i>，在从连接点 <i>O</i> 出发的三根绳的端点处，挂着 3 个重物，'
                '它们所受的重力分别为 4 N，4 N 和 4' + _sq("3")
                + ' N．此时整个系统恰处于平衡状态，求∠<i>AOB</i> 的大小．</p>')
            continue
        if i == 61:
            raw(_side2(48, (414, 571, 540, 648), "f64q2b.png", "（第 2 题）", 175))
            continue
        if i == 62:
            raw('<p class="sub" style="padding-left:2em">3．若平面上的三个力 <b>F</b><sub>1</sub>，'
                '<b>F</b><sub>2</sub>，<b>F</b><sub>3</sub> 作用于一点，且处于平衡状态．已知 |'
                '<b>F</b><sub>1</sub>|=1 N，|<b>F</b><sub>2</sub>|=' + _frac(_sq("6") + "+"
                + _sq("2"), "2") + ' N，<b>F</b><sub>1</sub> 与 <b>F</b><sub>2</sub> 的夹角为 '
                '45°，求：</p>')
            continue
        if i == 63:
            raw('<p class="sub" style="padding-left:4em">（1）<b>F</b><sub>3</sub> 的大小；</p>')
            continue
        if i == 64:
            raw('<p class="sub" style="padding-left:4em">（2）<b>F</b><sub>3</sub> 与 '
                '<b>F</b><sub>1</sub> 夹角的大小．</p>')
            continue
        if i == 65:
            raw('<aside class="note"><p>从这里的推导过程，你感受到向量运算的力量了吗？</p>'
                '</aside>')
            continue
        if i >= 66:
            break
    return out


def _reshape_643(blocks):
    """6.4.3 余弦定理、正弦定理（书内页 49–55）。

    坏法：h2「6.4.3」的 bbox 只盖住编号，标题「余弦定理、正弦定理」要按原页给宽；
    块 71/84/87/108/117 是空探究/思考框（内容整段丢，照 p49/p50/p52 原页补）；
    块 73–80 的推导是「c²=c·c=（a-b）·（a-b）＝a·a+b·b-2a·b＝…」连成一片的文本；
    块 85 推论把三个分式抽成「cosA=b²+2cb²c-a²」这类乱码；块 92、96、99、100 的
    分式分子分母被抽平（「342²×+3441²×-4610²」）；块 111 的三个 sin 分式挤在一句里。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    def V(*items):
        h = '<span class="vec">'
        for it in items:
            if isinstance(it, tuple):
                h += "<i>%s</i><sub>%s</sub>" % it
            else:
                h += "<i>%s</i>" % it
        return h + "</span>"

    a, b, c = _vb("a"), _vb("b"), _vb("c")
    sA = _frac("a", "sin <i>A</i>")
    sB = _frac("b", "sin <i>B</i>")
    sC = _frac("c", "sin <i>C</i>")
    half = _frac("π", "2")

    for i, blk in enumerate(blocks):
        if i < 66:
            continue
        if i == 66:
            raw(_h2crop(49, (56, 50, 322, 94), "h643.png"))
            continue
        if i == 67:
            para("一个三角形含有各种各样的几何量，例如三边边长、三个内角的度数、面积等，"
                 "它们之间存在着确定的关系．例如，在初中，我们得到过勾股定理、锐角三角函数，"
                 "这是直角三角形中的边、角定量关系．对于一般三角形，我们已经定性地研究过"
                 "三角形的边、角关系，得到了 SSS，SAS，ASA，AAS 等判定三角形全等的方法．"
                 "这些判定方法表明，给定三角形的三个角、三条边这六个元素中的某些元素，"
                 "这个三角形就是唯一确定的．那么三角形的其他元素与给定的某些元素有怎样的"
                 "数量关系？")
            continue
        if i == 68:
            para("下面我们利用向量方法研究这个问题．")
            continue
        if i == 69:
            raw('<p class="h3num">1．余弦定理</p>')
            continue
        if i == 70:
            para("我们知道，两边和它们的夹角分别相等的两个三角形全等．这说明，给定两边"
                 "及其夹角的三角形是唯一确定的．也就是说，三角形的其他边、角都可以用这两边"
                 "及其夹角来表示．那么，表示的公式是什么？")
            continue
        if i == 71:
            raw('<div class="box explore"><div class="tag">探究</div>')
            raw('<p>在△<i>ABC</i> 中，三个角 <i>A</i>，<i>B</i>，<i>C</i> 所对的边分别是 '
                '<i>a</i>，<i>b</i>，<i>c</i>，怎样用 <i>a</i>，<i>b</i> 和 <i>C</i> 表示 '
                '<i>c</i>？</p>')
            raw("</div>")
            continue
        if i == 72:
            para("因为涉及的是三角形的两边长和它们的夹角，所以我们考虑用向量的数量积来探究．")
            continue
        if i == 73:
            raw('<p>如图 6.4-8，设 ' + V("C", "B") + "=" + a + "，" + V("C", "A") + "=" + b + "，" + V("A", "B") + "=" + c + "，那么 <b>c</b>=" + a + "－" + b + '．<span class="tag1">①</span></p>')
            raw('<p>我们的研究目标是用 |' + a + "|，|" + b + "| 和 <i>C</i> 表示 |" + c + '|，联想到数量积的性质 <b>c</b>·<b>c</b>=|<b>c</b>|<sup>2</sup>，可以考虑用向量 <b>c</b>（即 <b>a</b>－<b>b</b>）与其自身作数量积运算．</p>')
            continue
        if i == 74:
            raw(_side2(49, (399, 443, 532, 540), "f648.png", "图 6.4-8", 200, None))
            continue
        if i == 75:
            continue
        if i == 76:
            raw('<p>由<span class="tag1">①</span>得</p>')
            continue
        if i in (77, 78):
            continue
        if i == 79:
            raw('<p class="eq">|' + c + "|<sup>2</sup>=" + c + "·" + c + "=（" + a + "－" + b
                + "）·（" + a + "－" + b + "）<br>"
                '<span style="display:inline-block;width:6.6em"></span>=' + a + "·" + a + "+"
                + b + "·" + b + "－2" + a + "·" + b + "<br>"
                '<span style="display:inline-block;width:6.6em"></span>=|' + a + "|<sup>2</sup>+|"
                + b + "|<sup>2</sup>－2|" + a + "||" + b + "|<i>cos C</i>．</p>")
            raw('<p style="text-indent:0">所以</p>')
            raw('<p class="eq"><i>c</i><sup>2</sup>=<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>'
                '－2<i>ab cos C</i>．</p>')
            raw('<p style="text-indent:0">同理可得</p>')
            raw('<p class="eq"><i>a</i><sup>2</sup>=<i>b</i><sup>2</sup>+<i>c</i><sup>2</sup>'
                '－2<i>bc cos A</i>，<br><i>b</i><sup>2</sup>=<i>c</i><sup>2</sup>+'
                '<i>a</i><sup>2</sup>－2<i>ca cos B</i>．</p>')
            continue
        if i == 80:
            continue
        if i == 81:
            raw('<div class="lawbox"><p><b class="law">余弦定理</b>（cosine theorem）　'
                '三角形中任何一边的平方，等于其他两边平方的和减去这两边与它们夹角的余弦的'
                '积的两倍．即</p>')
            raw('<p class="eq"><i>a</i><sup>2</sup>=<i>b</i><sup>2</sup>+<i>c</i><sup>2</sup>'
                '－2<i>bc cos A</i>，</p>')
            raw('<p class="eq"><i>b</i><sup>2</sup>=<i>c</i><sup>2</sup>+<i>a</i><sup>2</sup>'
                '－2<i>ca cos B</i>，</p>')
            raw('<p class="eq"><i>c</i><sup>2</sup>=<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>'
                '－2<i>ab cos C</i>．</p></div>')
            continue
        if i == 82:
            raw('<aside class="note"><p>你能用其他方法证明余弦定理吗？</p></aside>')
            continue
        if i == 83:
            para("利用余弦定理，我们可以从三角形已知的两边及其夹角直接求出第三边．")
            continue
        if i == 84:
            raw('<div class="box think"><div class="tag">思考</div>')
            raw('<p>余弦定理指出了三角形的三条边与其中的一个角之间的关系．应用余弦定理，'
                '我们可以解决已知三角形的三边确定三角形的角的问题，怎么确定呢？</p>')
            raw("</div>")
            continue
        if i == 85:
            raw('<p>由余弦定理，可以得到如下推论：</p>')
            raw('<p class="eq"><i>cos A</i>=' + _frac("<i>b</i><sup>2</sup>+<i>c</i><sup>2</sup>"
                "－<i>a</i><sup>2</sup>", "2<i>bc</i>") + "，</p>")
            raw('<p class="eq"><i>cos B</i>=' + _frac("<i>c</i><sup>2</sup>+<i>a</i><sup>2</sup>"
                "－<i>b</i><sup>2</sup>", "2<i>ca</i>") + "，</p>")
            raw('<p class="eq"><i>cos C</i>=' + _frac("<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>"
                "－<i>c</i><sup>2</sup>", "2<i>ab</i>") + "．</p>")
            raw('<p>利用推论，可以由三角形的三边直接计算出三角形的三个角．</p>')
            raw('<p>从余弦定理及其推论可以看出，三角函数把几何中关于三角形的定性结论变成了'
                '可定量计算的公式．</p>')
            continue
        if i == 86:
            raw('<aside class="note"><p>余弦定理及其推论把用“SAS”和“SSS”判定三角形全等的'
                '方法从数量化的角度进行了刻画．</p></aside>')
            continue
        if i == 87:
            raw('<div class="box think"><div class="tag">思考</div>')
            raw('<p>勾股定理指出了直角三角形中三边之间的关系，余弦定理则指出了三角形的三条边'
                '与其中的一个角之间的关系．你能说说这两个定理之间的关系吗？</p>')
            raw("</div>")
            continue
        if i == 88:
            para("如果△<i>ABC</i> 中有一个角是直角，例如，<i>C</i>=90°，这时 <i>cos C</i>=0．"
                 "由余弦定理可得 <i>c</i><sup>2</sup>=<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>，"
                 "这就是勾股定理．由此可见，余弦定理是勾股定理的推广，而勾股定理是余弦定理的"
                 "特例．")
            continue
        if i == 89:
            para("一般地，三角形的三个角 <i>A</i>，<i>B</i>，<i>C</i> 和它们的对边 <i>a</i>，"
                 "<i>b</i>，<i>c</i> 叫做三角形的元素．已知三角形的几个元素求其他元素的过程"
                 "叫做<b>解三角形</b>（solving a triangle）．")
            continue
        if i == 90:
            raw('<div class="example"><p><span class="no">例 5</span><span class="stem">'
                '在△<i>ABC</i> 中，已知 <i>b</i>=60 cm，<i>c</i>=34 cm，<i>A</i>=41°，'
                '解这个三角形（角度精确到 1°，边长精确到 1 cm）．</span></p></div>')
            continue
        if i == 91:
            raw('<p class="sol"><span class="lead">解：</span>由余弦定理，得</p>')
            raw('<p class="eq"><i>a</i><sup>2</sup>=<i>b</i><sup>2</sup>+<i>c</i><sup>2</sup>'
                '－2<i>bc cos A</i>=60<sup>2</sup>+34<sup>2</sup>－2×60×34×<i>cos</i> 41°'
                '≈1676.78，</p>')
            raw('<p class="sol">所以 <i>a</i>≈41（cm）．</p>')
            continue
        if i == 92:
            raw('<p class="nj">由余弦定理的推论，得</p>')
            raw('<p class="eq"><i>cos B</i>=' + _frac(
                "<i>c</i><sup>2</sup>+<i>a</i><sup>2</sup>－<i>b</i><sup>2</sup>",
                "2<i>ca</i>") + "≈" + _frac(
                "34<sup>2</sup>+41<sup>2</sup>－60<sup>2</sup>", "2×34×41") + "=－"
                + _frac("763", "2788") + "，</p>")
            raw('<p class="sol">利用计算器，可得 <i>B</i>≈106°．</p>')
            continue
        if i == 93:
            raw('<p class="sol">所以 <i>C</i>=180°－（<i>A</i>+<i>B</i>）≈180°－（41°+106°）'
                '=33°．</p>')
            continue
        if i == 94:
            raw('<div class="example"><p><span class="no">例 6</span><span class="stem">'
                '在△<i>ABC</i> 中，<i>a</i>=7，<i>b</i>=8，锐角 <i>C</i> 满足 <i>sin C</i>='
                + _frac("3" + _sq("3"), "14") + '，求 <i>B</i>（精确到 1°）．</span></p></div>')
            continue
        if i == 95:
            raw('<p class="sol">分析：由条件可求 <i>cos C</i>，再利用余弦定理及其推论可求出 '
                '<i>B</i> 的值．</p>')
            continue
        if i == 96:
            raw('<p class="nj"><span class="lead">解：</span>因为 <i>sin C</i>='
                + _frac("3" + _sq("3"), "14") + '，且 <i>C</i> 为锐角，所以</p>')
            raw('<p class="eq"><i>cos C</i>=' + _sq("1－<i>sin</i><sup>2</sup><i>C</i>") + "="
                + _sq("1－（" + _frac("3" + _sq("3"), "14") + "）<sup>2</sup>") + "="
                + _frac("13", "14") + "．</p>")
            continue
        if i in (97, 98):
            continue
        if i == 99:
            raw('<p class="sol">由余弦定理，得</p>')
            raw('<p class="eq"><i>c</i><sup>2</sup>=<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>'
                '－2<i>ab cos C</i>=49+64－2×7×8×' + _frac("13", "14") + "=9，</p>")
            raw('<p class="sol">所以 <i>c</i>=3．</p>')
            continue
        if i == 100:
            raw('<p class="nj">进而</p>')
            raw('<p class="eq"><i>cos B</i>=' + _frac(
                "<i>c</i><sup>2</sup>+<i>a</i><sup>2</sup>－<i>b</i><sup>2</sup>",
                "2<i>ca</i>") + "=" + _frac("9+49－64", "2×3×7") + "=－"
                + _frac("1", "7") + "．</p>")
            continue
        if i == 101:
            raw('<p class="sol">利用计算器，可得</p>')
            continue
        if i == 102:
            raw('<p class="eq"><i>B</i>≈98°．</p>')
            continue
        if i == 103:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．（1）在△<i>ABC</i> 中，已知 '
                '<i>b</i>=12.9 cm，<i>c</i>=15.4 cm，<i>A</i>=42.3°，解这个三角形'
                '（角度精确到 0.1°，边长精确到 0.1 cm）；</p>')
            continue
        if i == 104:
            raw('<p class="sub" style="padding-left:4em">（2）在△<i>ABC</i> 中，已知 '
                '<i>a</i>=5，<i>b</i>=2，<i>C</i>=' + _frac("π", "3") + "，求 <i>c</i>．</p>")
            continue
        if i == 105:
            raw('<p class="sub" style="padding-left:2em">2．在△<i>ABC</i> 中，已知 <i>a</i>=2，'
                '<i>b</i>=' + _sq("2") + "，<i>c</i>=" + _sq("3")
                + "+1，解这个三角形．</p>")
            continue
        if i == 106:
            raw('<p class="sub" style="padding-left:2em">3．在△<i>ABC</i> 中，已知 <i>b</i>=5，'
                '<i>c</i>=2，锐角 <i>A</i> 满足 <i>sin A</i>=' + _frac(_sq("231"), "20")
                + "，求 <i>C</i>（精确到 1°）．</p>")
            continue
        if i == 107:
            raw('<p class="h3num">2．正弦定理</p>')
            continue
        if i == 108:
            raw('<div class="box explore"><div class="tag">探究</div>')
            raw('<p>余弦定理及其推论分别给出了已知两边及其夹角、已知三边直接解三角形的公式．'
                '如果已知两角和一边，是否也有相应的直接解三角形的公式呢？</p>')
            raw("</div>")
            continue
        if i == 109:
            para("在初中，我们得到了三角形中等边对等角的结论．实际上，三角形中还有大边对大角，"
                 "小边对小角的边角关系．从量化的角度看，可以将这个边、角关系转化为：在△"
                 "<i>ABC</i> 中，设 <i>A</i> 的对边为 <i>a</i>，<i>B</i> 的对边为 <i>b</i>，"
                 "求 <i>A</i>，<i>B</i>，<i>a</i>，<i>b</i> 之间的定量关系．")
            continue
        if i == 110:
            para("如果得出了这个定量关系，那么就可以直接解决“在△<i>ABC</i> 中，已知 <i>A</i>，"
                 "<i>B</i>，<i>a</i>，求 <i>b</i>”的问题．")
            continue
        if i == 111:
            raw(_side2(52, (458, 270, 540, 392), "f649.png", "图 6.4-9", 175, None))
            raw('<p class="nj">我们从熟悉的直角三角形的边、角关系的分析入手．根据锐角三角函数，'
                '在 Rt△<i>ABC</i> 中（如图 6.4-9），有 <i>sin A</i>=' + _frac("a", "c")
                + "，<i>sin B</i>=" + _frac("b", "c") + "．</p>")
            raw('<p class="nj">显然，上述两个关系式在一般三角形中不成立．观察发现，它们有一个'
                '共同元素 <i>c</i>，利用它把两个式子联系起来，可得 ' + sA + "=" + sB
                + "=<i>c</i>．</p>")
            raw('<p class="nj">又因为 <i>sin C</i>=<i>sin</i> 90°=1，所以上式可以写成边与它的'
                '对角的正弦的比相等的形式，即</p>')
            raw('<p class="eq">' + sA + "=" + sB + "=" + sC + "．</p>")
            continue
        if i in (112, 113):
            continue
        if i == 114:
            para("对于锐角三角形和钝角三角形，以上关系式是否仍然成立？")
            continue
        if i == 115:
            para("因为涉及三角形的边、角关系，所以仍然采用向量方法来研究．")
            continue
        if i == 116:
            para("我们希望获得△<i>ABC</i> 中的边 <i>a</i>，<i>b</i>，<i>c</i> 与它们所对角 "
                 "<i>A</i>，<i>B</i>，<i>C</i> 的正弦之间的关系式．在向量运算中，两个向量的"
                 "数量积与长度、角度有关，这就启示我们可以用向量的数量积来探究．")
            continue
        if i == 117:
            raw('<div class="box think"><div class="tag">思考</div>')
            raw('<p>向量的数量积运算中出现了角的余弦，而我们需要的是角的正弦．如何实现转化？'
                '</p>')
            raw("</div>")
            continue
        if i == 118:
            raw('<p class="nj">由诱导公式 <i>cos</i>（' + half + "－<i>α</i>）=<i>sin α</i> "
                '可知，我们可以通过构造角之间的互余关系，把边与角的余弦关系转化为正弦关系．</p>')
            continue
        if i == 119:
            para("下面先研究锐角三角形的情形．")
            continue
        if i == 120:
            raw('<p class="nj">如图 6.4-10，在锐角△<i>ABC</i> 中，过点 <i>A</i> 作与 '
                + V("A", "C") + " 垂直的单位向量 <i>j</i>，则 <i>j</i> 与 " + V("A", "B")
                + " 的夹角为 " + half + "－<i>A</i>，<i>j</i> 与 " + V("C", "B")
                + " 的夹角为 " + half + "－<i>C</i>．</p>")
            continue
        if i == 121:
            raw(_side2(53, (403, 68, 528, 146), "f6410.png", "图 6.4-10", 215, None))
            continue
        if i == 122:
            continue
        if i == 123:
            raw('<p class="nj">因为 ' + V("A", "C") + "+" + V("C", "B") + "=" + V("A", "B") + "，所以</p>")
            raw('<p class="eq"><i>j</i>·（' + V("A", "C") + "+" + V("C", "B") + "）=<i>j</i>·"
                + V("A", "B") + "．</p>")
            raw('<p class="nj">由分配律，得</p>')
            raw('<p class="eq"><i>j</i>·' + V("A", "C") + "+<i>j</i>·" + V("C", "B") + "=<i>j</i>·"
                + V("A", "B") + "，</p>")
            raw('<p class="nj">即</p>')
            raw('<p class="eq"><i>j</i>|' + V("A", "C") + "|<i>cos</i> " + half + "+<i>j</i>|"
                + V("C", "B") + "|<i>cos</i>（" + half + "－<i>C</i>）"
                "=<i>j</i>|" + V("A", "B") + "|<i>cos</i>（" + half + "－<i>A</i>），</p>")
            raw('<p class="nj">也即 <i>a sin C</i>=<i>c sin A</i>．</p>')
            raw('<p style="text-indent:0">所以</p>')
            raw('<p class="eq">' + sA + "=" + sC + "．</p>")
            continue
        if i == 124:
            continue
        if i == 125:
            continue
        if i == 126:
            raw('<p class="nj">同理，过点 <i>C</i> 作与 ' + V("C", "B") + " 垂直的单位向量 "
                '<i>m</i>，可得 ' + sB + "=" + sC + "．</p>")
            raw('<p style="text-indent:0">因此</p>')
            raw('<p class="eq">' + sA + "=" + sB + "=" + sC + "．</p>")
            continue
        if i in (127, 128):
            continue
        if i == 129:
            raw('<p class="nj">当△<i>ABC</i> 是钝角三角形时，不妨设 <i>A</i> 为钝角'
                '（如图 6.4-11）．过点 <i>A</i> 作与 ' + V("A", "C") + " 垂直的单位向量 "
                '<i>j</i>，则 <i>j</i> 与 ' + V("A", "B") + " 的夹角为 <i>A</i>－" + half
                + "，<i>j</i> 与 " + V("C", "B") + " 的夹角为 " + half + "－<i>C</i>．"
                '仿照上述方法，同样可得</p>')
            raw('<p class="eq">' + sA + "=" + sB + "=" + sC + "．</p>")
            continue
        if i == 130:
            raw(_side2(53, (412, 472, 519, 559), "f6411.png", "图 6.4-11", 195, None))
            continue
        if i == 131:
            continue
        if i == 132:
            raw('<p>综上，我们得到下面的定理：</p>')
            raw('<div class="lawbox"><p><b class="law">正弦定理</b>（sine theorem）　在一个'
                '三角形中，各边和它所对角的正弦的比相等，即</p>')
            raw('<p class="eq">' + sA + "=" + sB + "=" + sC + "．</p></div>")
            continue
        if i == 133:
            raw('<aside class="note"><p>这个公式表达形式的统一性、对称性，不仅使结果更和谐'
                '优美，而且更突显了三角形边角关系的本质．</p></aside>')
            continue
        if i == 134:
            para("正弦定理给出了任意三角形中三条边与它们各自所对的角的正弦之间的一个定量"
                 "关系．利用正弦定理，不仅可以解决“已知两角和一边，解三角形”的问题，还可以"
                 "解决“已知两边和其中一边的对角，解三角形”的问题．")
            continue
        if i == 135:
            para("以上我们利用向量方法获得了正弦定理、余弦定理．事实上，探索和证明这两个定理"
                 "的方法很多，有些方法甚至比上述方法更加简洁．你还能想到其他方法吗？")
            continue
        if i >= 136:
            break
    return out


def _reshape_644(blocks):
    """例 7、例 8（书内页 54–55）。

    坏法：块 140–147、157–170 的多行大分式被抽成「（3+si√3n1）2si0n°15°」这种字行乱序，
    分子分母的括号、`×`、`√` 全散；块 147、163、171 还各挂着一个游离的 `√3/2`、`1/2`
    （上一行分式的分母），要按原页 p54/p55 的多行版面重排。块 153 的旁注「为什么角 C
    有两个值？」是 p54 右下角的浮框。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    IND = '<span style="display:inline-block;width:1.7em"></span>'
    sq = _sq
    F = _frac
    Fs = _frac_sm
    cos = "<i>cos</i>"
    sin = "<i>sin</i>"

    for i, blk in enumerate(blocks):
        if i < 136:
            continue
        if i == 136:
            raw('<div class="example"><p><span class="no">例 7</span><span class="stem">在△<i>ABC</i> 中，已知 <i>A</i>=15°，<i>B</i>=45°，<i>c</i>=3+' + sq("3") + '，解这个三角形．</span></p></div>')
            continue
        if i == 137:
            raw('<p class="nj"><span class="lead">解：</span>由三角形内角和定理，得 <i>C</i>=180°－（<i>A</i>+<i>B</i>）=180°－（15°+45°）=120°．</p>')
            continue
        if i == 138:
            raw('<p class="sol">由正弦定理，得</p>')
            continue
        if i == 139:
            continue
        if i in (140, 141, 142, 143, 144):
            if i == 140:
                raw('<div class="fqblock">')
                raw('<p class="eq"><i>a</i>=' + F("c " + sin + " <i>A</i>", sin + " <i>C</i>") + "=" + F("（3+" + sq("3") + "）" + sin + " 15°", sin + " 120°") + "=" + F("（3+" + sq("3") + "）" + sin + "（45°－30°）", sin + " 120°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F("（3+" + sq("3") + "）（" + sin + " 45°" + cos + " 30°－" + cos + " 45°" + sin + " 30°）", sin + " 120°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F("（3+" + sq("3") + "）×（" + Fs(sq("2"), "2") + "×" + Fs(sq("3"), "2") + "－" + Fs(sq("2"), "2") + "×" + Fs("1", "2") + "）", Fs(sq("3"), "2")) + "=" + sq("2") + "．</p>")
                raw("</div>")
            continue
        if i in (145, 146, 147, 148):
            if i == 145:
                raw('<div class="fqblock">')
                raw('<p class="eq"><i>b</i>=' + F("c " + sin + " <i>B</i>", sin + " <i>C</i>") + "=" + F("（3+" + sq("3") + "）" + sin + " 45°", sin + " 120°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F("（3+" + sq("3") + "）×" + Fs(sq("2"), "2"), Fs(sq("3"), "2")) + "=" + sq("6") + "+" + sq("2") + "．</p>")
                raw("</div>")
            continue
        if i == 149:
            raw('<div class="example"><p><span class="no">例 8</span><span class="stem">在△<i>ABC</i> 中，已知 <i>B</i>=30°，<i>b</i>=' + sq("2") + '，<i>c</i>=2，解这个三角形．</span></p></div>')
            continue
        if i == 150:
            raw('<p class="sol">分析：这是已知三角形两边及其一边的对角求解三角形的问题，可以利用正弦定理．</p>')
            continue
        if i == 151:
            raw('<p class="nj"><span class="lead">解：</span>由正弦定理，得</p>')
            raw('<p class="eq">' + sin + " <i>C</i>=" + F("c " + sin + " <i>B</i>", "b") + "=" + F("2 " + sin + " 30°", sq("2")) + "=" + F(sq("2"), "2") + "．</p>")
            continue
        if i == 152:
            raw('<p class="sol">因为 <i>c</i>><i>b</i>，<i>B</i>=30°，所以 30°<<i>C</i><180°．</p>')
            continue
        if i == 153:
            raw('<aside class="note"><p>为什么角 <i>C</i> 有两个值？</p></aside>')
            continue
        if i == 154:
            raw('<p class="sol">于是 <i>C</i>=45°，或 <i>C</i>=135°．</p>')
            continue
        if i == 155:
            raw('<p class="sol">（1）当 <i>C</i>=45° 时，<i>A</i>=105°．</p>')
            continue
        if i == 156:
            raw('<p class="sol">此时</p>')
            continue
        if i in (157, 158, 159, 160, 161, 162):
            if i == 157:
                raw('<div class="fqblock">')
                raw('<p class="eq"><i>a</i>=' + F("b " + sin + " <i>A</i>", sin + " <i>B</i>") + "=" + F(sq("2") + " " + sin + " 105°", sin + " 30°") + "=" + F(sq("2") + " " + sin + "（60°+45°）", sin + " 30°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F(sq("2") + "（" + sin + " 60°" + cos + " 45°+" + cos + " 60°" + sin + " 45°）", sin + " 30°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F(sq("2") + "×（" + Fs(sq("3"), "2") + "×" + Fs(sq("2"), "2") + "+" + Fs("1", "2") + "×" + Fs(sq("2"), "2") + "）", Fs("1", "2")) + "=" + sq("3") + "+1．</p>")
                raw("</div>")
            continue
        if i == 163:
            raw('<p class="sol">（2）当 <i>C</i>=135° 时，<i>A</i>=15°．</p>')
            continue
        if i == 164:
            raw('<p class="sol">此时</p>')
            continue
        if i in (165, 166, 167, 168, 169, 170):
            if i == 165:
                raw('<div class="fqblock">')
                raw('<p class="eq"><i>a</i>=' + F("b " + sin + " <i>A</i>", sin + " <i>B</i>") + "=" + F(sq("2") + " " + sin + " 15°", sin + " 30°") + "=" + F(sq("2") + " " + sin + "（45°－30°）", sin + " 30°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F(sq("2") + "（" + sin + " 45°" + cos + " 30°－" + cos + " 45°" + sin + " 30°）", sin + " 30°") + "</p>")
                raw('<p class="eq">' + IND + "=" + F(sq("2") + "×（" + Fs(sq("2"), "2") + "×" + Fs(sq("3"), "2") + "－" + Fs(sq("2"), "2") + "×" + Fs("1", "2") + "）", Fs("1", "2")) + "=" + sq("3") + "－1．</p>")
                raw("</div>")
            continue
        if i == 171:
            raw('<p>由三角函数的性质可知，在区间（0，<i>π</i>）内，余弦函数单调递减，所以利用余弦定理求角，只有一解；正弦函数在区间（0，' + F("π", "2") + "）内单调递增，在区间（" + F("π", "2") + "，<i>π</i>）内单调递减，所以利用正弦定理求角，可能有两解．</p>")
            continue
        if i == 172:
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．完成下列解三角形问题（角度精确到 1°，边长精确到 1 cm）：</p>')
            continue
        if i == 173:
            raw('<p class="sub" style="padding-left:4em">（1）在△<i>ABC</i> 中，已知 <i>A</i>=60°，<i>B</i>=45°，<i>c</i>=20 cm；</p>')
            continue
        if i == 174:
            raw('<p class="sub" style="padding-left:4em">（2）在△<i>ABC</i> 中，已知 <i>a</i>=20 cm，<i>b</i>=11 cm，<i>B</i>=30°．</p>')
            continue
        if i == 175:
            raw('<p class="sub" style="padding-left:2em">2．（1）在△<i>ABC</i> 中，已知 <i>a</i>=2，<i>c</i>=' + F("2" + sq("3"), "3") + "，<i>A</i>=120°，求 <i>b</i> 和 <i>C</i>；</p>")
            continue
        if i == 176:
            raw('<p class="sub" style="padding-left:4em">（2）在△<i>ABC</i> 中，已知 <i>b</i>=2，<i>A</i>=45°，<i>C</i>=75°，求 <i>c</i>．</p>')
            continue
        if i == 177:
            raw('<p class="sub" style="padding-left:2em">3．在△<i>ABC</i> 中，已知 <i>cos A</i>=' + F("4", "5") + "，<i>B</i>=" + F("π", "3") + "，<i>b</i>=" + sq("3") + "，求 <i>a</i>，<i>c</i>．</p>")
            continue
        if i >= 178:
            break
    return out


def _reshape_645(blocks):
    """3.余弦定理、正弦定理应用举例（书内页 55–59）。

    坏法：块 178 把小标题「3.余弦定理、正弦定理应用举例」和后面的正文粘成一句；
    块 179 正文中间插进「经纬仪」三个字（是右下那台仪器的图注串行）；块 186、189
    的正弦/余弦定理式被抽成「AC=sin［18a0s°in-（γ（β++δγ）+δ）］」这种字行乱序，
    189 还是个覆盖三项的大根号；块 194 把例 10 的题干和分析粘在一起；块 212 尾、
    215 里混进了「（第1题）」图注；块 219 把两个题的图注粘成「（第2题）（第3题）」。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>" + h + "</p>")

    sq = _sq
    F = _frac
    sin = "<i>sin</i>"
    cos = "<i>cos</i>"

    for i, blk in enumerate(blocks):
        if i < 178:
            continue
        if i == 178:
            raw('<p class="h3num">3．余弦定理、正弦定理应用举例</p>')
            raw('<p>在实践中，我们经常会遇到测量距离、高度、角度等实际问题．解决这类问题，通常需要借助经纬仪以及卷尺等测量角和距离的工具进行测量．</p>')
            continue
        if i == 179:
            raw('<p>具体测量时，我们常常遇到“不能到达”的困难，这就需要设计恰当的测量方案．下面我们通过几道例题来说明这种情况．需要注意的是，题中为什么要给出这些已知条件，而不是其他的条件．事实上，这些条件往往隐含着相应测量问题在某种特定情境和条件限制下的一个测量方案，而且是这种情境与条件限制下的恰当方案．</p>')
            continue
        if i == 180:
            raw(_side2(55, (412, 612, 515, 762), "jyj.png", "经纬仪", 150))
            continue
        if i == 181:
            raw('<div class="example"><p><span class="no">例 9</span><span class="stem">如图 6.4-12，<i>A</i>，<i>B</i> 两点都在河的对岸（不可到达），设计一种测量 <i>A</i>，<i>B</i> 两点间距离的方法，并求出 <i>A</i>，<i>B</i> 间的距离．</span></p></div>')
            continue
        if i == 182:
            raw('<p class="sol">分析：若测量者在 <i>A</i>，<i>B</i> 两点的对岸取定一点 <i>C</i>（称作测量基点），则在点 <i>C</i> 处只能测出∠<i>ACB</i> 的大小，因而无法解决问题．为此，可以再取一点 <i>D</i>，测出线段 <i>CD</i> 的长，以及∠<i>ACD</i>，∠<i>CDB</i>，∠<i>BDA</i>，这样就可借助正弦定理和余弦定理算出距离了．</p>')
            continue
        if i == 183:
            raw(_side2(56, (411, 136, 542, 208), "f6412.png", "图 6.4-12", 225, None))
            continue
        if i == 184:
            continue
        if i == 185:
            raw('<p class="nj"><span class="lead">解：</span>如图 6.4-13，在 <i>A</i>，<i>B</i> 两点的对岸选定两点 <i>C</i>，<i>D</i>，测得 <i>CD</i>=<i>a</i>，并且在 <i>C</i>，<i>D</i> 两点分别测得∠<i>BCA</i>=<i>α</i>，∠<i>ACD</i>=<i>β</i>，∠<i>CDB</i>=<i>γ</i>，∠<i>BDA</i>=<i>δ</i>．</p>')
            continue
        if i == 186:
            raw('<p class="sol">在△<i>ADC</i> 和△<i>BDC</i> 中，由正弦定理，得</p>')
            raw('<p class="eq"><i>AC</i>=' + F("a " + sin + "（<i>γ</i>+<i>δ</i>）", sin + "[180°－（<i>β</i>+<i>γ</i>+<i>δ</i>）]") + "=" + F("a " + sin + "（<i>γ</i>+<i>δ</i>）", sin + "（<i>β</i>+<i>γ</i>+<i>δ</i>）") + "，</p>")
            raw('<p class="eq"><i>BC</i>=' + F("a " + sin + " <i>γ</i>", sin + "[180°－（<i>α</i>+<i>β</i>+<i>γ</i>）]") + "=" + F("a " + sin + " <i>γ</i>", sin + "（<i>α</i>+<i>β</i>+<i>γ</i>）") + "．</p>")
            continue
        if i == 187:
            raw(_side2(56, (411, 266, 542, 374), "f6413.png", "图 6.4-13", 235, None))
            continue
        if i == 188:
            continue
        if i == 189:
            raw('<p class="sol">于是，在△<i>ABC</i> 中，由余弦定理可得 <i>A</i>，<i>B</i> 两点间的距离</p>')
            raw('<p class="eq"><i>AB</i>=' + sq("<i>AC</i><sup>2</sup>+<i>BC</i><sup>2</sup>－2<i>AC</i>×<i>BC</i> " + cos + " <i>α</i>") + "</p>")
            raw('<p class="nj" style="text-indent:0;clear:both;white-space:nowrap">= <span class="bigrad">√</span>［ ' + F("<i>a</i><sup>2</sup>" + sin + "<sup>2</sup>（<i>γ</i>+<i>δ</i>）", sin + "<sup>2</sup>（<i>β</i>+<i>γ</i>+<i>δ</i>）") + ' + ' + F("<i>a</i><sup>2</sup>" + sin + "<sup>2</sup><i>γ</i>", sin + "<sup>2</sup>（<i>α</i>+<i>β</i>+<i>γ</i>）") + ' － ' + F("2<i>a</i><sup>2</sup>" + sin + "（<i>γ</i>+<i>δ</i>）" + sin + " <i>γ</i> " + cos + " <i>α</i>", sin + "（<i>β</i>+<i>γ</i>+<i>δ</i>）" + sin + "（<i>α</i>+<i>β</i>+<i>γ</i>）") + ' ］．</p>')
            continue
        if i == 190:
            continue
        if i == 191:
            raw('<div class="box think"><div class="tag">思考</div>')
            raw('<p>在上述测量方案下，还有其他计算 <i>A</i>，<i>B</i> 两点间距离的方法吗？</p>')
            raw("</div>")
            continue
        if i == 192:
            raw('<p>在测量过程中，我们把根据测量的需要而确定的线段叫做<b>基线</b>，如例 9 中的 <i>CD</i>．为使测量具有较高的精确度，应根据实际需要选取合适的基线长度．一般来说，基线越长，测量的精确度越高．</p>')
            continue
        if i == 193:
            raw('<p>下面看一个测量高度的问题．</p>')
            continue
        if i == 194:
            raw('<div class="example"><p><span class="no">例 10</span><span class="stem">如图 6.4-14，<i>AB</i> 是底部 <i>B</i> 不可到达的一座建筑物，<i>A</i> 为建筑物的最高点．设计一种测量建筑物高度 <i>AB</i> 的方法，并求出建筑物的高度．</span></p></div>')
            raw('<p class="sol">分析：由锐角三角函数知识可知，只要获得一点 <i>C</i>（点 <i>C</i> 到地面的距离可求）到建筑物的顶部 <i>A</i> 的距离 <i>CA</i>，并测出由点 <i>C</i> 观察 <i>A</i> 的仰角，就可以计算出建筑物的高度．为此，应再选取一点 <i>D</i>，构造另一个含有 <i>CA</i> 的△<i>ACD</i>，并进行相关的长度和角度的测量，然后通过解三角形的方法计算出 <i>CA</i>．</p>')
            continue
        if i == 195:
            raw(_side2(56, (347, 606, 539, 742), "f6414.png", "图 6.4-14", 230, None))
            continue
        if i == 196:
            continue
        if i == 197:
            raw('<p class="nj"><span class="lead">解：</span>如图 6.4-14，选择一条水平基线 <i>HG</i>，使 <i>H</i>，<i>G</i>，<i>B</i> 三点在同一条直线上．在 <i>G</i>，<i>H</i> 两点用测角仪器测得 <i>A</i> 的仰角分别是 <i>α</i>，<i>β</i>，<i>CD</i>=<i>a</i>，测角仪器的高是 <i>h</i>．那么，在△<i>ACD</i> 中，由正弦定理，得</p>')
            raw('<p class="eq"><i>AC</i>=' + F("a " + sin + " <i>β</i>", sin + "（<i>α</i>－<i>β</i>）") + "．</p>")
            continue
        if i == 198:
            raw('<aside class="note"><p>在实际操作时，使 <i>H</i>，<i>G</i>，<i>B</i> 三点共线不是一件容易的事情．你有什么替代方案吗？</p></aside>')
            continue
        if i == 199:
            raw('<p class="sol">所以，这座建筑物的高度为</p>')
            raw('<div class="fqblock">')
            raw('<p class="eq"><i>AB</i>=<i>AE</i>+<i>h</i></p>')
            raw('<p class="eq">' + '<span style="display:inline-block;width:2.6em"></span>' + "=<i>AC</i> " + sin + " <i>α</i>+<i>h</i></p>")
            raw('<p class="eq">' + '<span style="display:inline-block;width:2.6em"></span>' + "=" + F("a " + sin + " <i>α</i> " + sin + " <i>β</i>", sin + "（<i>α</i>－<i>β</i>）") + "+<i>h</i>．</p>")
            raw("</div>")
            continue
        if i == 200:
            raw('<p>下面再来看一个测量角度的问题．</p>')
            continue
        if i == 201:
            raw('<div class="example"><p><span class="no">例 11</span><span class="stem">位于某海域 <i>A</i> 处的甲船获悉，在其正东方向相距 20 n mile 的 <i>B</i> 处有一艘渔船遇险后抛锚等待营救．甲船立即前往救援，同时把消息告知位于甲船南偏西 30°，且与甲船相距 7 n mile 的 <i>C</i> 处的乙船．那么乙船前往营救遇险渔船时的目标方向线（由观测点看目标的视线）的方向是北偏东多少度（精确到 1°）？需要航行的距离是多少海里（精确到 1 n mile）？</span></p></div>')
            continue
        if i == 202:
            raw('<p class="sol">分析：首先应根据“正东方向”“南偏西 30°”“目标方向线”等信息，画出示意图．</p>')
            continue
        if i == 203:
            raw('<p class="sol"><span class="lead">解：</span>根据题意，画出示意图（图 6.4-15）．由余弦定理，得</p>')
            raw('<p class="eq"><i>BC</i><sup>2</sup>=<i>AB</i><sup>2</sup>+<i>AC</i><sup>2</sup>－2<i>AB</i>·<i>AC</i>·' + cos + " 120°</p>")
            raw('<p class="eq">' + '<span style="display:inline-block;width:4.6em"></span>' + "=20<sup>2</sup>+7<sup>2</sup>－2×20×7×（－" + F("1", "2") + "）=589．</p>")
            continue
        if i == 204:
            raw(_img(57, (174, 550, 314, 636), "f6415.png", 290, "图 6.4-15"))
            continue
        if i == 205:
            raw('<aside class="note"><p>由于题目中没有给出图形，因此正确理解题意、画出示意图，是解决问题的重要环节．</p></aside>')
            continue
        if i == 206:
            continue
        if i == 207:
            raw('<p class="sol">于是</p>')
            continue
        if i == 208:
            raw('<p class="eq"><i>BC</i>≈24（n mile）．</p>')
            continue
        if i == 209:
            raw('<p class="sol">由正弦定理，得</p>')
            continue
        if i == 210:
            raw('<p class="eq">' + F(sin + " <i>C</i>", "20") + "=" + F(sin + " 120°", "24") + "，</p>")
            raw('<p class="nj">于是</p>')
            raw('<p class="eq">' + sin + " <i>C</i>=" + F("20×" + sin + " 120°", "24") + "=" + F("20×" + F(sq("3"), "2"), "24") + "=" + F("5" + sq("3"), "12") + "．</p>")
            continue
        if i == 211:
            raw('<p class="sol">由于 0°&lt;<i>C</i>&lt;90°，所以 <i>C</i>≈46°．</p>')
            continue
        if i == 212:
            raw('<p class="sol">因此，乙船前往营救遇险渔船时的方向约是北偏东 46°+30°=76°，大约需要航行 24 n mile．</p>')
            raw('<p class="grp">练习</p>')
            raw('<p class="sub" style="padding-left:2em">1．如图，一艘船向正北航行，航行速度的大小为 32.2 n mile/h，在 <i>A</i> 处看灯塔 <i>S</i> 在船的北偏东 20° 的方向上．30 min 后，船航行到 <i>B</i> 处，在 <i>B</i> 处看灯塔在船的北偏东 65° 的方向上．已知距离此灯塔 6.5 n mile 以外的海区为航行安全区域，这艘船可以继续沿正北方向航行吗？</p>')
            raw(_side2(58, (455, 305, 539, 457), "f64q1.png", "（第 1 题）", 180))
            continue
        if i == 213:
            raw('<p class="sub" style="padding-left:2em">2．如图，在山脚 <i>A</i> 测得山顶 <i>P</i> 的仰角为 <i>α</i>，沿倾斜角为 <i>β</i> 的斜坡向上走 <i>a</i> m 到达 <i>B</i> 处，在 <i>B</i> 处测得山顶 <i>P</i> 的仰角为 <i>γ</i>．求证：山高 <i>h</i>=' + F("a " + sin + " <i>α</i> " + sin + "（<i>γ</i>－<i>α</i>）", sin + "（<i>γ</i>－<i>β</i>）") + "．</p>")
            continue
        if i == 214:
            raw(_side2(58, (357, 514, 517, 621), "f64q2c.png", "（第 2 题）", 215))
            continue
        if i == 215:
            raw('<p class="sub" style="padding-left:2em">3．如图，一艘海轮从 <i>A</i> 出发，沿北偏东 75° 的方向航行 67.5 n mile 后到达海岛 <i>B</i>，然后从 <i>B</i> 出发，沿北偏东 32° 的方向航行 54 n mile 后到达海岛 <i>C</i>．如果下次航行直接从 <i>A</i> 出发到达 <i>C</i>，那么这艘船应该沿怎样的方向航行，需要航行的距离是多少？（角度精确到 0.1°，距离精确到 0.01 n mile）</p>')
            raw(_side2(58, (87, 511, 303, 621), "f64q3c.png", "（第 3 题）", 215))
            continue
        if i in (216, 217, 218, 219):
            continue
        if i == 220:
            continue
        if i >= 221:
            break
    return out


def _reshape_646(blocks):
    """习题 6.4（书内页 59–61）：23 题分三组，复习巩固 1–10、综合运用 11–18、
    拓广探索 19–23。

    坏法：块 223 第 1 题的单位向量式把分母 |AB|、|AC| 抽丢（只剩箭头），块 224
    单剩一串「ABACABAC」；块 227、228 把四个选项和下一题题干粘成一行；块 240 尾、
    247 里混进「（第8题）」「（第12题）」图注；块 255 的中线公式抽成
    「ma=12 √2（b2+c2）-a2」；块 261、267 的根式丢根号；块 267 把（2）（3）和
    三个高的公式挤成一段。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def item(h):
        raw('<p class="sub" style="padding-left:2em">%s</p>' % h)

    def sub(h):
        raw('<p class="sub" style="padding-left:4em">%s</p>' % h)

    def opts(cells):
        for k in range(0, len(cells), 2):
            raw('<p class="sub" style="padding-left:4em">%s</p>'
                % "".join('<span class="qcol">%s</span>' % c for c in cells[k:k + 2]))

    v = _v
    m = _vm
    Fr = _frac
    sq = _sq
    a2 = "<i>a</i><sup>2</sup>"
    b2 = "<i>b</i><sup>2</sup>"
    c2 = "<i>c</i><sup>2</sup>"
    sA, sB, sC = "<i>sin</i><i>A</i>", "<i>sin</i><i>B</i>", "<i>sin</i><i>C</i>"
    cA, cB = "<i>cos</i><i>A</i>", "<i>cos</i><i>B</i>"
    v1 = '%s<sub>1</sub>' % _vb("v")
    v2 = '%s<sub>2</sub>' % _vb("v")
    sA_ = '%s<sub><i>A</i></sub>' % _vb("s")
    sB_ = '%s<sub><i>B</i></sub>' % _vb("s")

    for i, b in enumerate(blocks):
        if i < 221:
            continue
        if i == 221:
            raw('<h2 class="practice">习题 6.4</h2>')
            continue
        if i == 222:
            raw('<p class="grp">复习巩固</p>')
            continue
        if i == 223:
            uab = Fr(v("A", "B"), m("A", "B"))
            uac = Fr(v("A", "C"), m("A", "C"))
            item('1．若非零向量 %s 与 %s 满足（%s+%s）·%s=0，且 %s·%s=%s，<span style="white-space:nowrap">则△<i>ABC</i> 为（　　）．</span>'
                 % (v("A", "B"), v("A", "C"), uab, uac, v("B", "C"), uab, uac, Fr("1", "2")))
            continue
        if i == 224:
            continue
        if i == 225 or i == 226:
            continue
        if i == 227:
            opts(["（A）三边均不相等的三角形", "（B）直角三角形",
                  "（C）底边和腰不相等的等腰三角形", "（D）等边三角形"])
            item('2．已知 <i>O</i>，<i>N</i>，<i>P</i> 在△<i>ABC</i> 所在平面内，满足 %s=%s=%s，%s+%s+%s=%s，且 %s·%s=%s·%s=%s·%s，则点 <i>O</i>，<i>N</i>，<i>P</i> 依次是△<i>ABC</i> 的（　　）．'
                 % (m("O", "A"), m("O", "B"), m("O", "C"),
                    v("N", "A"), v("N", "B"), v("N", "C"), _vb("0"),
                    v("P", "A"), v("P", "B"), v("P", "B"), v("P", "C"), v("P", "C"), v("P", "A")))
            raw('<aside class="note"><p>垂心是三角形三条高所在直线的交点．</p></aside>')
            continue
        if i == 228:
            opts(["（A）重心，外心，垂心", "（B）重心，外心，内心",
                  "（C）外心，重心，垂心", "（D）外心，重心，内心"])
            item("3．用向量法证明：直径所对的圆周角是直角．")
            continue
        if i == 229:
            item('4．两个粒子 <i>A</i>，<i>B</i> 从同一发射源发射出来，在某一时刻，它们的位移分别为 <span style="white-space:nowrap">%s=（4，3）</span>，<span style="white-space:nowrap">%s=（2，10）</span>．'
                 % (sA_, sB_))
            continue
        if i == 230:
            sub("（1）写出此时粒子 <i>B</i> 相对粒子 <i>A</i> 的位移 %s；" % _vb("s"))
            sub("（2）计算 %s 在 %s 上的投影向量．" % (_vb("s"), sA_))
            continue
        if i == 231:
            item('5．一个人在静水中游泳时，速度的大小为 2%s km/h．当他在水流速度的大小为 2 km/h 的河中游泳时，'
                 % sq("3"))
            continue
        if i == 232:
            sub("（1）如果他垂直游向河对岸，那么他实际沿什么方向前进（角度精确到 1°）？实际前进速度的大小为多少？")
            continue
        if i == 233:
            sub("（2）他必须朝哪个方向游，才能沿与水流垂直的方向前进（角度精确到 1°）？实际前进速度的大小为多少？")
            continue
        if i == 234:
            item("6．在△<i>ABC</i> 中，分别根据下列条件解三角形（角度精确到 1°，边长精确到 1 cm）：")
            continue
        if i == 235:
            sub("（1）<i>a</i>=49 cm，<i>b</i>=26 cm，<i>C</i>=107°；")
            continue
        if i == 236:
            sub("（2）<i>a</i>=9 cm，<i>b</i>=10 cm，<i>c</i>=15 cm．")
            continue
        if i == 237:
            item("7．在△<i>ABC</i> 中，分别根据下列条件解三角形（角度精确到 1°，边长精确到 1 cm）：")
            continue
        if i == 238:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）<i>A</i>=70°，<i>C</i>=30°，<i>c</i>=20 cm；</span>'
                '<span class="qcol">（2）<i>b</i>=26 cm，<i>c</i>=15 cm，<i>C</i>=23°．</span></p>')
            continue
        if i == 239:
            item('8．如图，测量河对岸的塔高 <i>AB</i> 时，可以选取与塔底 <i>B</i> 在同一水平面内的两个测量基点 <i>C</i> 与 <i>D</i>．现测得∠<i>BCD</i>=<i>α</i>，∠<i>BDC</i>=<i>β</i>，<i>CD</i>=<i>s</i>，在点 <i>C</i> 测得塔顶 <i>A</i> 的仰角为 <i>θ</i>，求塔高 <i>AB</i>．')
            raw(_side2(59, (375, 602, 522, 734), "f64x8.png", "（第 8 题）", 200, None))
            continue
        if i == 240:
            item("9．在气象台 <i>A</i> 的正西方向 300 km 处有一台风中心，它正向东北方向移动，移动速度的大小为 40 km/h，距台风中心 250 km 以内的地区都将受到影响．若台风中心的这种移动趋势不变，气象台所在地是否会受到台风的影响？如果会，大约多长时间后受到影响？持续时间有多长（精确到 1 min）？")
            continue
        if i == 241:
            continue
        if i == 242:
            item("10．你能用三角形的边和角的正弦表示三角形的面积吗？")
            continue
        if i == 243:
            raw('<p class="grp">综合运用</p>')
            continue
        if i == 244:
            item('11．已知对任意平面向量 %s=（<i>x</i>，<i>y</i>），把 %s 绕其起点沿逆时针方向旋转 <i>θ</i> 角得到向量 %s=（<i>x</i>%s－<i>y</i>%s，<i>x</i>%s+<i>y</i>%s），叫做把点 <i>B</i> 绕点 <i>A</i> 沿逆时针方向旋转 <i>θ</i> 角得到点 <i>P</i>．已知平面内点 <i>A</i>（1，2），点 <i>B</i>（1+%s，2－2%s），把点 <i>B</i> 绕点 <i>A</i> 沿顺时针方向旋转 %s 后得到点 <i>P</i>，求点 <i>P</i> 的坐标．'
                 % (v("A", "B"), v("A", "B"), v("A", "P"),
                    '<i>cos</i><i>θ</i>', '<i>sin</i><i>θ</i>', '<i>sin</i><i>θ</i>', '<i>cos</i><i>θ</i>',
                    sq("2"), sq("2"), Fr("<i>π</i>", "4")))
            continue
        if i == 245:
            item('12．如图，在△<i>ABC</i> 中，已知 <i>AB</i>=2，<i>AC</i>=5，∠<i>BAC</i>=60°，<i>BC</i>，<i>AC</i> 边上的两条中线 <i>AM</i>，<i>BN</i> 相交于点 <i>P</i>，求∠<i>MPN</i> 的余弦值．')
            raw(_side2(60, (418, 212, 533, 268), "f64x12.png", "（第 12 题）", 210, None))
            continue
        if i == 246:
            continue
        if i == 247:
            item('13．一条河的两岸平行，河的宽度 <i>d</i>=500 m，一艘船从河岸边的 <i>A</i> 处出发到河对岸．已知船在静水中的速度 %s 的大小为 %s=10 km/h，水流速度 %s 的大小为 %s=2 km/h．如果要使船行驶的时间最短，那么船行驶的距离与合速度的大小的比值必须最小．'
                 % (v1, m(v1), v2, m(v2)))
            continue
        if i == 248:
            raw("<p>此时我们分三种情况讨论：</p>")
            continue
        if i == 249:
            sub("（1）当船逆流行驶，与水流成钝角时；")
            continue
        if i == 250:
            sub("（2）当船顺流行驶，与水流成锐角时；")
            continue
        if i == 251:
            sub("（3）当船垂直于对岸行驶，与水流成直角时．")
            continue
        if i == 252:
            raw("<p>请同学们计算上面三种情况下船行驶的时间，判断是否当船垂直于对岸行驶，与水流成直角时所用时间最短．</p>")
            continue
        if i == 253:
            raw("<p></p>")
            continue
        if i == 254:
            item('14．一条东西方向的河流两岸平行，河宽 250 m，水流的速度为向东 2%s km/h．一艘小货船准备从河的南岸码头 <i>A</i> 处出发，航行到位于河对岸 <i>B</i>（<i>AB</i> 与河的方向垂直）的正西方向并且与 <i>B</i> 相距 250%s m 的码头 <i>C</i> 处卸货．若水流的速度与小货船航行的速度的合速度的大小为 6 km/h，则当小货船的航程最短时，求合速度的方向，并求此时小货船航行速度的大小．'
                 % (sq("3"), sq("3")))
            continue
        if i == 255:
            ma = "<i>m</i><sub><i>a</i></sub>"
            mb = "<i>m</i><sub><i>b</i></sub>"
            mc = "<i>m</i><sub><i>c</i></sub>"
            item("15．△<i>ABC</i> 的三边分别为 <i>a</i>，<i>b</i>，<i>c</i>，边 <i>BC</i>，<i>CA</i>，<i>AB</i> 上的中线分别记为 %s，%s，%s，利用余弦定理证明" % (ma, mb, mc))
            raw('<p class="eq">%s=%s%s，</p>' % (ma, Fr("1", "2"), sq("2（%s+%s）－%s" % (b2, c2, a2))))
            raw('<p class="eq">%s=%s%s，</p>' % (mb, Fr("1", "2"), sq("2（%s+%s）－%s" % (a2, c2, b2))))
            raw('<p class="eq">%s=%s%s．</p>' % (mc, Fr("1", "2"), sq("2（%s+%s）－%s" % (a2, b2, c2))))
            continue
        if i in (256, 257, 258):
            continue
        if i == 259:
            item("16．在△<i>ABC</i> 中，求证：<i>c</i>（<i>a</i>%s－<i>b</i>%s）=%s－%s．" % (cB, cA, a2, b2))
            continue
        if i == 260:
            item("17．证明：设三角形的外接圆的半径是 <i>R</i>，则 <i>a</i>=2<i>R</i>%s，<i>b</i>=2<i>R</i>%s，<i>c</i>=2<i>R</i>%s．" % (sA, sB, sC))
            continue
        if i == 261:
            item("18．利用第 10 题的结论，证明三角形的面积公式")
            raw('<p class="eq">%s=%s%s%s</p>' % ("<i>S</i>", Fr("1", "2"), a2, Fr("%s %s" % (sB, sC), sA)))
            continue
        if i == 262:
            raw('<p class="grp">拓广探索</p>')
            continue
        if i == 263:
            item("19．如图，在▱<i>ABCD</i> 中，点 <i>E</i>，<i>F</i> 分别是 <i>AD</i>，<i>DC</i> 边的中点，<i>BE</i>，<i>BF</i> 分别与 <i>AC</i> 交于 <i>R</i>，<i>T</i> 两点，你能发现 <i>AR</i>，<i>RT</i>，<i>TC</i> 之间的关系吗？用向量方法证明你的结论．")
            raw(_side2(61, (378, 82, 520, 168), "f64x19.png", "（第 19 题）", 235, None))
            continue
        if i == 264:
            item("20．已知△<i>ABC</i> 的三个角 <i>A</i>，<i>B</i>，<i>C</i> 的对边分别为 <i>a</i>，<i>b</i>，<i>c</i>，设 <i>p</i>=%s（<i>a</i>+<i>b</i>+<i>c</i>），求证：" % Fr("1", "2"))
            continue
        if i == 265:
            continue
        if i == 266:
            sub("（1）三角形的面积 <i>S</i>=%s；" % sq("<i>p</i>（<i>p</i>－<i>a</i>）（<i>p</i>－<i>b</i>）（<i>p</i>－<i>c</i>）"))
            continue
        if i == 267:
            sub("（2）若 <i>r</i> 为三角形的内切圆半径，则")
            raw('<p class="eq"><i>r</i>=%s；</p>' % sq(Fr("（<i>p</i>－<i>a</i>）（<i>p</i>－<i>b</i>）（<i>p</i>－<i>c</i>）", "<i>p</i>")))
            sub("（3）把边 <i>BC</i>，<i>AC</i>，<i>AB</i> 上的高分别记为 <i>h</i><sub><i>a</i></sub>，<i>h</i><sub><i>b</i></sub>，<i>h</i><sub><i>c</i></sub>，则")
            rad = sq("<i>p</i>（<i>p</i>－<i>a</i>）（<i>p</i>－<i>b</i>）（<i>p</i>－<i>c</i>）")
            raw('<p class="eq">%s=%s%s，</p>' % ("<i>h</i><sub><i>a</i></sub>", Fr("2", "<i>a</i>"), rad))
            raw('<p class="eq">%s=%s%s，</p>' % ("<i>h</i><sub><i>b</i></sub>", Fr("2", "<i>b</i>"), rad))
            raw('<p class="eq">%s=%s%s．</p>' % ("<i>h</i><sub><i>c</i></sub>", Fr("2", "<i>c</i>"), rad))
            continue
        if i in (268, 269, 270, 271):
            continue
        if i == 272:
            item("21．如图，为了测量两山顶 <i>M</i>，<i>N</i> 间的距离，飞机沿水平方向在 <i>A</i>，<i>B</i> 两点进行测量，<i>A</i>，<i>B</i>，<i>M</i>，<i>N</i> 在同一个铅垂平面内．请设计一个测量方案，包括：")
            raw(_side2(61, (336, 383, 500, 468), "f64x21.png", "（第 21 题）", 250, None))
            continue
        if i == 273 or i == 274:
            continue
        if i == 275:
            sub("（1）指出要测量的数据（用字母表示，并标示在图中）；")
            continue
        if i == 276:
            sub("（2）用文字和公式写出计算 <i>M</i>，<i>N</i> 间的距离的步骤．")
            continue
        if i == 277:
            item("22．已知 <i>a</i>，<i>b</i>，<i>c</i> 分别为△<i>ABC</i> 三个内角 <i>A</i>，<i>B</i>，<i>C</i> 的对边，且 <i>a</i>%s+%s<i>a</i>%s－<i>b</i>－<i>c</i>=0．"
                 % (cA, sq("3"), sC))
            continue
        if i == 278:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）求 <i>A</i>；</span>'
                '<span class="qcol">（2）若 <i>a</i>=2，且△<i>ABC</i> 的面积为 %s，求 <i>b</i>，<i>c</i>．</span></p>'
                % sq("3"))
            continue
        if i == 279:
            item("23．根据实际需要，利用本节所学的知识完成一次有关测量的实习作业，并写出实习报告（包括测量问题、测量工具、测得数据和计算过程及结论）．")
            continue
    return out


def _reshape_71(blocks):
    """7.1 复数的概念（书内页 75–81）：整节手写整形。

    坏法：p75–p79 六个「探究 / 思考」框在文本层只剩空 box，内容整段丢失，照原页补回；
    p78 正文与右侧蓝框旁注「韦塞尔 1797…阿尔冈图」被抽成逐行交错的串行段（块 41），
    拆成正文 + aside.note；p79 的不等式组抽成「{z<2，/ {z>1．」的假分式，改走 `_sys`；
    模 |z|、共轭 z̄ 的符号全部丢失；p77 练习 1、2 的 −2+⅓i、⅐/₂i 被抽成 1/i、2/i。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def sub(h):
        raw('<p class="sub" style="padding-left:4em">%s</p>' % h)

    def grp(h):
        raw('<p class="grp">%s</p>' % h)

    def box(cls, tag, txt):
        raw('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))
        para(txt)
        raw("</div>")

    def link(txt):
        raw('<div class="lawbox"><p>%s</p></div>' % txt)

    F = _frac
    sq = _sq
    I = "<i>i</i>"
    Z = "<i>z</i>"
    AR = "←→"
    oz = _v("O", "Z")
    ovz = _v("O", "Z") + "<sub>1</sub>，<span class=\"vec\"><i>O</i><i>Z</i></span><sub>2</sub>"
    zb = '<span style="text-decoration:overline"><i>z</i></span>'
    ZQ = ('<span style="font-family:\'Cambria Math\',\'Segoe UI Symbol\',serif">'
          "⊊</span>")

    for i, b in enumerate(blocks):

        # ── p75 引言与 7.1.1 ──────────────────────────────────────────────
        if i == 0:
            continue                       # 米黄「想一想」，挪到 7.1.1 标题下
        if i == 1:
            continue                       # 蓝框欧拉注，挪到「回顾已有的数集扩充过程」段
        if i == 2:
            continue                       # h1，页面壳自己写
        if i == 3:
            para("在解决求判别式小于 0 的实系数一元二次方程根的问题时，一个自然的想法是，"
                 "能否像引进无理数而把有理数集扩充到实数集那样，通过引进新的数而使实数集得到"
                 "扩充，从而使方程变得可解呢？复数概念的引入与这种想法直接相关．")
            continue
        if i == 4:
            raw(_h2crop(75, (54, 250, 272, 294), "h711h.png"))
            raw('<aside class="note"><b>想一想</b><p>这是为什么？</p></aside>')
            continue
        if i == 5:
            para("从方程的角度看，负实数能不能开平方，就是方程 <i>x</i><sup>2</sup>+<i>a</i>=0"
                 "（<i>a</i>&gt;0）有没有解，进而可以归结为方程 <i>x</i><sup>2</sup>+1=0 有没有解．")
            continue
        if i == 6:
            box("explore", "探究", "我们知道，方程 <i>x</i><sup>2</sup>+1=0 在实数集中无解．"
                "联系从自然数集到实数集的扩充过程，你能给出一种方法，适当扩充实数集，"
                "使这个方程有解吗？")
            continue
        if i == 7:
            para("回顾已有的数集扩充过程，可以看到，每一次扩充都与实际需求密切相关．例如，"
                 "为了解决正方形对角线的度量，以及 <i>x</i><sup>2</sup>−2=0 这样的方程在有理数集中"
                 "无解的问题，人们把有理数集扩充到了实数集．数集扩充后，在实数集中规定的加法"
                 "运算、乘法运算，与原来在有理数集中规定的加法运算、乘法运算协调一致，并且加法"
                 "和乘法都满足交换律和结合律，乘法对加法满足分配律．")
            raw('<aside class="tip"><p><i>i</i> 是数学家欧拉（Leonhard Euler，1707—1783）最早'
                "引入的，它取自 imaginary（想象的，假想的）一词的词头．<i>i</i><sup>2</sup>="
                "<i>i</i>·<i>i</i>．</p></aside>")
            continue
        if i == 8:
            para("依照这种思想，为了解决 <i>x</i><sup>2</sup>+1=0 这样的方程在实数系中无解的问题，"
                 "我们设想引入一个新数 " + I + "，使得 <i>x</i>=" + I + " 是方程 "
                 "<i>x</i><sup>2</sup>+1=0 的解，即使得 " + I + "<sup>2</sup>=−1．")
            continue
        if i == 9:
            box("think", "思考", "把新引进的数 " + I + " 添加到实数集中，我们希望数 " + I +
                " 和实数之间仍然能像实数那样进行加法和乘法运算，并希望加法和乘法都满足交换律、"
                "结合律，以及乘法对加法满足分配律．那么，实数系经过扩充后，得到的新数系由哪些"
                "数组成呢？")
            continue

        # ── p76 复数的定义 ────────────────────────────────────────────────
        if i == 10:
            para("依照以上设想，把实数 <i>b</i> 与 " + I + " 相乘，结果记作 <i>b</i>" + I +
                 "；把实数 <i>a</i> 与 <i>b</i>" + I + " 相加，结果记作 <i>a</i>+<i>b</i>" + I +
                 "．注意到所有实数以及 " + I + " 都可以写成 <i>a</i>+<i>b</i>" + I +
                 "（<i>a</i>，<i>b</i>∈<b>R</b>）的形式，从而这些数都在扩充后的新数集中．")
            continue
        if i == 11:
            para("我们把形如 <i>a</i>+<i>b</i>" + I + "（<i>a</i>，<i>b</i>∈<b>R</b>）的数叫做"
                 "<b>复数</b>（complex number），其中 " + I + " 叫做<b>虚数单位</b>"
                 "（imaginary unit）．全体复数构成的集合 C=｛<i>a</i>+<i>b</i>" + I +
                 "|<i>a</i>，<i>b</i>∈<b>R</b>｝叫做<b>复数集</b>（set of complex numbers）．"
                 "这样，方程 <i>x</i><sup>2</sup>+1=0 在复数集 C 中就有解 <i>x</i>=" + I + " 了．")
            continue
        if i == 12:
            para("复数通常用字母 " + Z + " 表示，即 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 "（<i>a</i>，<i>b</i>∈<b>R</b>）．以后不作特殊说明时，复数 " + Z +
                 "=<i>a</i>+<i>b</i>" + I + " 都有 <i>a</i>，<i>b</i>∈<b>R</b>，其中的 <i>a</i> 与 "
                 "<i>b</i> 分别叫做复数 " + Z + " 的<b>实部</b>（real part）与<b>虚部</b>"
                 "（imaginary part）．")
            continue
        if i == 13:
            para("在复数集 C=｛<i>a</i>+<i>b</i>" + I + "|<i>a</i>，<i>b</i>∈<b>R</b>｝中任取两个数 "
                 "<i>a</i>+<i>b</i>" + I + "，<i>c</i>+<i>d</i>" + I +
                 "（<i>a</i>，<i>b</i>，<i>c</i>，<i>d</i>∈<b>R</b>），我们规定：")
            raw('<p class="eq"><i>a</i>+<i>b</i>' + I + " 与 <i>c</i>+<i>d</i>" + I +
                " 相等当且仅当 <i>a</i>=<i>c</i> 且 <i>b</i>=<i>d</i>．</p>")
            continue
        if i == 14:
            para("对于复数 <i>a</i>+<i>b</i>" + I + "（<i>a</i>，<i>b</i>∈<b>R</b>），当且仅当 "
                 "<i>b</i>=0 时，它是实数；当且仅当 <i>a</i>=<i>b</i>=0 时，它是实数 0；当 "
                 "<i>b</i>≠0 时，它叫做<b>虚数</b>（imaginary number）；当 <i>a</i>=0 且 "
                 "<i>b</i>≠0 时，它叫做<b>纯虚数</b>．")
            continue
        if i == 15:
            raw('<p class="nj">例如，3+2' + I + "，" + F("1", "2") + "−" + sq("3") + I + "，−" +
                sq("3") + "−" + F("1", "2") + I + "，−0.2" + I + " 都是虚数，它们的实部分别是 3，" +
                F("1", "2") + "，−" + sq("3") + "，0，虚部分别是 2，−" + sq("3") + "，−" +
                F("1", "2") + "，−0.2，并且其中只有 −0.2" + I + " 是纯虚数．</p>")
            continue
        if i == 16:
            box("think", "思考", "复数集 C 与实数集 <b>R</b> 之间有什么关系？")
            continue
        if i == 17:
            para("显然，实数集 <b>R</b> 是复数集 C 的真子集，即 <b>R</b>" + ZQ + "C．这样，复数 " + Z +
                 "=<i>a</i>+<i>b</i>" + I + "（<i>a</i>，<i>b</i>∈<b>R</b>）可以分类如下：")
            raw('<p class="nj" style="text-indent:0">复数' +
                _sys(["实数（<i>b</i>=0），", "虚数（<i>b</i>≠0）（当 <i>a</i>=0 时为纯虚数）．"]) +
                "</p>")
            para("复数集、实数集、虚数集、纯虚数集之间的关系，可用图 7.1-1 表示．")
            continue
        if i == 18:
            raw(_side2(76, (383, 514, 516, 607), "h711.png", "图 7.1-1", 170, None))
            continue
        if i == 19:
            continue
        if i == 20:
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">当实数 '
                "<i>m</i> 取什么值时，复数 " + Z + "=<i>m</i>+1+（<i>m</i>−1）" + I +
                " 是下列数？</span></p></div>")
            continue
        if i == 21:
            raw('<p class="sub" style="padding-left:2em"><span class="qcol">（1）实数；</span>'
                '<span class="qcol">（2）虚数；</span><span class="qcol">（3）纯虚数．</span></p>')
            continue
        if i == 22:
            raw('<p class="sol">分析：因为 <i>m</i>∈<b>R</b>，所以 <i>m</i>+1，<i>m</i>−1 都是实数．'
                "由复数 " + Z + "=<i>a</i>+<i>b</i>" + I + "（<i>a</i>，<i>b</i>∈<b>R</b>）是实数、"
                "虚数和纯虚数的条件可以确定 <i>m</i> 的取值．</p>")
            continue
        if i == 23:
            raw('<p class="sol">解：（1）当 <i>m</i>−1=0，即 <i>m</i>=1 时，复数 ' + Z +
                " 是实数．</p>")
            continue
        if i == 24:
            raw('<p class="sol" style="padding-left:2.6em">（2）当 <i>m</i>−1≠0，即 <i>m</i>≠1 时，'
                "复数 " + Z + " 是虚数．</p>")
            continue
        if i == 25:
            raw('<p class="sol" style="padding-left:2.6em">（3）当 <i>m</i>+1=0，且 <i>m</i>−1≠0，'
                "即 <i>m</i>=−1 时，复数 " + Z + " 是纯虚数．</p>")
            continue

        # ── p77 练习 + 7.1.2 ─────────────────────────────────────────────
        if i == 26:
            raw('<h2 class="practice">练习</h2>')
            raw('<p class="sub nj">1．说出下列复数的实部和虚部：−2+' + F("1", "3") + I + "，" +
                sq("2") + "+" + I + "，" + F("√2", "2") + "，−" + sq("3") + I + "，" + I +
                "，0．</p>")
            continue
        if i == 27:
            item("2．指出下列各数中，哪些是实数，哪些是虚数，哪些是纯虚数．为什么？")
            continue
        if i == 28:
            raw('<p class="sub nj" style="padding-left:2em;text-indent:0">2+' + sq("7") +
                "，0.618，" + F("2", "7") + I + "，0，" + I + "，5" + I + "+8，3−9" +
                sq("2") + I + "，" + I + "（1−" + sq("3") + "），" + sq("2") + "−" +
                sq("2") + I + "．</p>")
            continue
        if i == 29:
            item("3．求满足下列条件的实数 <i>x</i>，<i>y</i> 的值：")
            continue
        if i == 30:
            sub("（1）（<i>x</i>+<i>y</i>）+（<i>y</i>−1）" + I +
                "=（2<i>x</i>+3<i>y</i>）+（2<i>y</i>+1）" + I + "；")
            sub("（2）（<i>x</i>+<i>y</i>−3）+（<i>x</i>−2）" + I + "=0．")
            continue
        if i == 31:
            raw(_h2crop(77, (54, 314, 220, 358), "h712h.png"))
            continue
        if i == 32:
            para("我们知道，实数与数轴上的点一一对应，因此实数可以用数轴上的点来表示．"
                 "复数有什么几何意义呢？")
            continue
        if i == 33:
            box("think", "思考", "根据复数相等的定义，任何一个复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                " 都可以由一个有序实数对（<i>a</i>，<i>b</i>）唯一确定；反之也对．由此你能想到"
                "复数的几何表示方法吗？")
            continue
        if i == 34:
            para("因为任何一个复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 " 都可以由一个有序实数对（<i>a</i>，<i>b</i>）唯一确定，并且任给一个复数也可以唯一"
                 "确定一个有序实数对，所以复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 " 与有序实数对（<i>a</i>，<i>b</i>）是一一对应的．而有序实数对（<i>a</i>，<i>b</i>）"
                 "与平面直角坐标系中的点是一一对应的，所以复数集与平面直角坐标系中的点集之间可以"
                 "建立一一对应关系．")
            continue
        if i == 35:
            para("如图 7.1-2，点 <i>Z</i> 的横坐标是 <i>a</i>，纵坐标是 <i>b</i>，复数 " + Z +
                 "=<i>a</i>+<i>b</i>" + I + " 可用点 <i>Z</i>（<i>a</i>，<i>b</i>）表示．这个建立了"
                 "直角坐标系来表示复数的平面叫做<b>复平面</b>，<i>x</i> 轴叫做<b>实轴</b>，<i>y</i> 轴"
                 "叫做<b>虚轴</b>．显然，实轴上的点都表示实数；除了原点外，虚轴上的点都表示纯虚数．")
            raw(_side2(77, (416, 521, 521, 631), "h712.png", "图 7.1-2", 150, None))
            continue
        if i in (36, 37):
            continue
        if i == 38:
            para("例如，复平面内的原点（0，0）表示实数 0，实轴上的点（2，0）表示实数 2，虚轴上"
                 "的点（0，−1）表示纯虚数 −" + I + "，点（−2，3）表示复数 −2+3" + I + " 等．")
            continue

        # ── p78 一一对应 + 模 ─────────────────────────────────────────────
        if i == 39:
            para("按照这种表示方法，每一个复数，有复平面内唯一的一个点和它对应；反过来，复平面"
                 "内的每一个点，有唯一的一个复数和它对应．由此可知，复数集 C 中的数与复平面内的点"
                 "按如下方式建立了一一对应关系")
            link("复数 " + Z + "=<i>a</i>+<i>b</i>" + I + " " + AR +
                 " 复平面内的点 <i>Z</i>（<i>a</i>，<i>b</i>）")
            para("这是复数的一种几何意义．")
            continue
        if i == 40:
            box("think", "思考", "在平面直角坐标系中，每一个平面向量都可以用一个有序实数对来表示，"
                "而有序实数对与复数是一一对应的．你能用平面向量来表示复数吗？")
            continue
        if i == 41:
            para("如图 7.1-3，设复平面内的点 <i>Z</i> 表示复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 "，连接 <i>OZ</i>，显然向量 " + oz + " 由点 <i>Z</i> 唯一确定；反过来，点 <i>Z</i> "
                 "也可以由向量 " + oz + " 唯一确定．因此，复数集 C 中的数与复平面内以原点为起点的"
                 "向量建立了如下一一对应关系（实数 0 与零向量对应），即")
            link("复数 " + Z + "=<i>a</i>+<i>b</i>" + I + " " + AR + " 平面向量 " + oz)
            para("这是复数的另一种几何意义．")
            para("为方便起见，我们常把复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 " 说成点 <i>Z</i> 或说成向量 " + oz + "，并且规定，相等的向量表示同一个复数．")
            raw('<aside class="tip"><p>在本书的第六章，我们提到复数的这种几何表示是由韦塞尔在 '
                "1797 年提出的．后来，阿尔冈出书对此进行讨论，并得到高斯的认同，因此这种几何表示"
                "也称阿尔冈图（Argand diagram）．正是这种直观的几何表示，揭开了复数的神秘的、"
                "不可思议的“面纱”，确立了复数在数学中的地位．</p></aside>")
            continue
        if i == 42:
            raw(_side2(78, (287, 273, 393, 383), "h713.png", "图 7.1-3", 165, None))
            continue
        if i in (43, 44):
            continue
        if i == 45:
            para("图 7.1-3 中向量 " + oz + " 的模叫做复数 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 " 的<b>模</b>（modulus of a complex number）或<b>绝对值</b>，记作 |" + Z +
                 "| 或 |<i>a</i>+<i>b</i>" + I + "|，即")
            raw('<p class="eq">|' + Z + "|=|<i>a</i>+<i>b</i>" + I + "|=" +
                sq("<i>a</i><sup>2</sup>+<i>b</i><sup>2</sup>") + "，</p>")
            para("其中 <i>a</i>，<i>b</i>∈<b>R</b>．")
            continue
        if i == 46:
            para("如果 <i>b</i>=0，那么 " + Z + "=<i>a</i>+<i>b</i>" + I +
                 " 是一个实数 <i>a</i>，它的模就等于 |<i>a</i>|（<i>a</i> 的绝对值）．")
            continue

        # ── p78 例 2 与 p79 共轭复数 ─────────────────────────────────────
        if i == 47:
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">设复数 '
                "<i>z</i><sub>1</sub>=4+3" + I + "，<i>z</i><sub>2</sub>=4−3" + I +
                "．</span></p></div>")
            continue
        if i == 48:
            sub("（1）在复平面内画出复数 <i>z</i><sub>1</sub>，<i>z</i><sub>2</sub> 对应的点和向量；")
            continue
        if i == 49:
            sub("（2）求复数 <i>z</i><sub>1</sub>，<i>z</i><sub>2</sub> 的模，并比较它们的模的大小．")
            continue
        if i == 50:
            raw('<p class="sol nj">解：（1）如图 7.1-4，复数 <i>z</i><sub>1</sub>，<i>z</i><sub>2</sub> '
                "对应的点分别为 <i>Z</i><sub>1</sub>，<i>Z</i><sub>2</sub>，对应的向量分别为 " +
                ovz + "．</p>")
            raw(_side2(79, (152, 44, 282, 178), "h714.png", "图 7.1-4", 230, None))
            raw('<aside class="note"><b>想一想</b><p>点 <i>Z</i><sub>1</sub>，<i>Z</i><sub>2</sub> '
                "有怎样的关系？</p></aside>")
            continue
        if i in (51, 52, 53):
            continue
        if i == 54:
            raw('<p class="sol nj" style="padding-left:2.6em">（2）|<i>z</i><sub>1</sub>|=|4+3' + I +
                "|=" + sq("4<sup>2</sup>+3<sup>2</sup>") + "=5，</p>")
            raw('<p class="sol nj" style="padding-left:5.2em">|<i>z</i><sub>2</sub>|=|4−3' + I +
                "|=" + sq("4<sup>2</sup>+（−3）<sup>2</sup>") + "=5．</p>")
            continue
        if i == 55:
            para("所以 |<i>z</i><sub>1</sub>|=|<i>z</i><sub>2</sub>|．")
            continue
        if i == 56:
            continue
        if i == 57:
            para("一般地，当两个复数的实部相等，虚部互为相反数时，这两个复数叫做互为"
                 "<b>共轭复数</b>（conjugate complex number）．虚部不等于 0 的两个共轭复数也叫做"
                 "共轭虚数．复数 " + Z + " 的共轭复数用 " + zb + " 表示，即如果 " + Z +
                 "=<i>a</i>+<i>b</i>" + I + "，那么 " + zb + "=<i>a</i>−<i>b</i>" + I + "．")
            continue
        if i == 58:
            box("think", "思考", "如果 <i>z</i><sub>1</sub>，<i>z</i><sub>2</sub> 是共轭复数，"
                "那么在复平面内它们所对应的点有怎样的关系？")
            continue
        if i == 59:
            raw('<div class="example"><p><span class="no">例 3</span><span class="stem">设 ' + Z +
                "∈C，在复平面内 " + Z + " 对应的点为 <i>Z</i>，那么满足下列条件的点 <i>Z</i> 的"
                "集合是什么图形？</span></p></div>")
            continue
        if i == 60:
            raw('<p class="sub" style="padding-left:2em"><span class="qcol">（1）|' + Z +
                "|=1；</span><span class=\"qcol\">（2）1&lt;|" + Z + "|&lt;2．</span></p>")
            continue
        if i == 61:
            raw('<p class="sol">解：（1）由 |' + Z + "|=1 得，向量 " + oz + " 的模等于 1，所以满足"
                "条件 |" + Z + "|=1 的点 <i>Z</i> 的集合是以原点 <i>O</i> 为圆心，以 1 为半径的圆．</p>")
            continue
        if i == 62:
            raw('<p class="sol nj" style="padding-left:2.6em">（2）不等式 1&lt;|' + Z + "|&lt;2 可化为"
                "不等式组</p>")
            raw('<p class="eq">' + _sys(["|" + Z + "|&lt;2，", "|" + Z + "|&gt;1．"]) + "</p>")
            raw('<p class="sol nj" style="padding-left:2em">不等式 |' + Z + "|&lt;2 的解集是圆 |" + Z +
                "|=2 的内部所有的点组成的集合，"
                "不等式 |" + Z + "|&gt;1 的解集是圆 |" + Z + "|=1 外部所有的点组成的集合，"
                "这两个集合的交集，就是上述不等式组的解集，也就是满足条件 1&lt;|" + Z +
                "|&lt;2 的点 <i>Z</i> 的集合．容易看出，所求的集合是以原点 <i>O</i> 为圆心，"
                "以 1 及 2 为半径的两个圆所夹的圆环，但不包括圆环的边界（图 7.1-5）．</p>")
            continue
        if i == 63:
            raw(_side2(79, (396, 506, 528, 632), "h715.png", "图 7.1-5", 215, None))
            continue
        if i == 64:
            continue

        # ── p80 练习 ─────────────────────────────────────────────────────
        if i == 65:
            raw('<h2 class="practice">练习</h2>')
            item("1．说出图中复平面内各点所表示的复数（每个小方格的边长为 1）．")
            raw(_side2(80, (378, 80, 531, 218), "h71q1.png", "（第 1 题）", 245, None))
            continue
        if i == 66:
            item("2．在复平面内，描出表示下列复数的点：")
            continue
        if i == 67:
            raw('<p class="sub nj" style="padding-left:2em">（1）2+5' + I + "；　（2）−3+2" + I +
                "；　（3）2−4" + I + "；</p>")
            continue
        if i == 68:
            raw('<p class="sub nj" style="padding-left:2em">（4）−3−' + I + "；　（5）5；　（6）−3" +
                I + "．</p>")
            continue
        if i == 69:
            item("3．已知复数 2+" + I + "，−2+4" + I + "，−2" + I + "，4，" + F("3", "2") +
                 "−4" + I + "，")
            continue
        if i == 70:
            sub("（1）在复平面内画出这些复数对应的向量；")
            continue
        if i == 71:
            continue
        if i == 72:
            sub("（2）求这些复数的模．")
            continue
        if i == 73:
            continue

        # ── p80–p81 习题 7.1 ────────────────────────────────────────────
        if i == 74:
            raw('<h2 class="practice">习题 7.1</h2>')
            continue
        if i == 75:
            grp("复习巩固")
            continue
        if i == 76:
            item("1．符合下列条件的复数一定存在吗？若存在，请举出例子；若不存在，请说明理由．")
            continue
        if i == 77:
            raw('<p class="sub nj" style="padding-left:2em">（1）实部为 −' + sq("2") +
                " 的虚数；　（2）虚部为 −" + sq("2") + " 的虚数；　（3）虚部为 −" + sq("2") +
                " 的纯虚数．</p>")
            continue
        if i in (78, 79):
            continue
        if i == 80:
            item("2．当实数 <i>m</i> 取什么值时，复数（<i>m</i><sup>2</sup>−5<i>m</i>+6）+"
                 "（<i>m</i><sup>2</sup>−3<i>m</i>）" + I + " 是下列数？")
            continue
        if i == 81:
            raw('<p class="sub nj" style="padding-left:2em">（1）实数；　（2）虚数；　（3）纯虚数．</p>')
            continue
        if i in (82, 83):
            continue
        if i == 84:
            item("3．求适合下列方程的实数 <i>x</i> 与 <i>y</i> 的值：")
            continue
        if i == 85:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）（3<i>x</i>+2<i>y</i>）'
                "+（5<i>x</i>−<i>y</i>）" + I + "=17−2" + I + "；</span>"
                '<span class="qcol">（2）（<i>x</i>+<i>y</i>−3）+（<i>x</i>−4）' + I +
                "=0．</span></p>")
            continue
        if i == 86:
            item("4．如果 <i>P</i> 是复平面内表示复数 <i>a</i>+<i>b</i>" + I +
                 "（<i>a</i>，<i>b</i>∈<b>R</b>）的点，分别指出在下列条件下点 <i>P</i> 的位置．")
            continue
        if i == 87:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）<i>a</i>&gt;0，'
                "<i>b</i>&gt;0；</span><span class=\"qcol\">（2）<i>a</i>&lt;0，<i>b</i>&gt;0；</span></p>")
            continue
        if i == 88:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（3）<i>a</i>=0，'
                "<i>b</i>≤0；</span><span class=\"qcol\">（4）<i>b</i>&lt;0．</span></p>")
            continue
        if i == 89:
            raw('<p class="sub nj">5．求复数 <i>z</i><sub>1</sub>=3+4' + I +
                " 及 <i>z</i><sub>2</sub>=" +
                F("1", "2") + "−" + sq("2") + I + " 的模，并比较它们的模的大小．</p>")
            continue
        if i == 90:
            grp("综合运用")
            continue
        if i == 91:
            item("6．当实数 <i>m</i> 取什么值时，复平面内表示复数 " + Z + "=（<i>m</i><sup>2</sup>−"
                 "8<i>m</i>+15）+（<i>m</i><sup>2</sup>−5<i>m</i>−14）" + I +
                 " 的点分别满足下列条件？")
            continue
        if i == 92:
            sub("（1）位于第四象限；")
            continue
        if i == 93:
            sub("（2）位于第一象限或第三象限；")
            continue
        if i == 94:
            sub("（3）位于直线 <i>y</i>=<i>x</i> 上．")
            continue
        if i == 95:
            item("7．在复平面内，<i>O</i> 是原点，向量 " + _v("O", "A") + " 对应的复数是 2+" + I + "．")
            continue
        if i == 96:
            sub("（1）如果点 <i>A</i> 关于实轴的对称点为点 <i>B</i>，求向量 " + _v("O", "B") +
                " 对应的复数；")
            continue
        if i == 97:
            sub("（2）如果（1）中点 <i>B</i> 关于虚轴的对称点为点 <i>C</i>，求点 <i>C</i> 对应的复数．")
            continue
        if i == 98:
            item("8．设 " + Z + "∈C，在复平面内 " + Z + " 对应的点为 <i>Z</i>，那么满足下列条件的"
                 "点 <i>Z</i> 的集合是什么图形？")
            continue
        if i == 99:
            raw('<p class="sub" style="padding-left:4em"><span class="qcol">（1）|' + Z +
                "|=3；</span><span class=\"qcol\">（2）2≤|" + Z + "|&lt;5．</span></p>")
            continue
        if i == 100:
            item("9．如果复数 " + Z + " 的实部为正数，虚部为 3，那么在复平面内，复数 " + Z +
                 " 对应的点应位于怎样的图形上？")
            continue
        if i == 101:
            grp("拓广探索")
            continue
        if i == 102:
            item("10．已知复数 " + Z + " 的虚部为 " + sq("3") + "，在复平面内复数 " + Z +
                 " 对应的向量的模为 2，求这个复数 " + Z + "．")
            continue
        if i == 103:
            item("11．在复平面内指出与复数 <i>z</i><sub>1</sub>=1+2" + I +
                 "，<i>z</i><sub>2</sub>=" + sq("2") + "+" + sq("3") + I +
                 "，<i>z</i><sub>3</sub>=" + sq("3") + "−" + sq("2") + I +
                 "，<i>z</i><sub>4</sub>=−2+" + I + " 对应的点 <i>Z</i><sub>1</sub>，"
                 "<i>Z</i><sub>2</sub>，<i>Z</i><sub>3</sub>，<i>Z</i><sub>4</sub>．判断这 4 个点"
                 "是否在同一个圆上，并证明你的结论．")
            continue
        if i == 104:
            continue
    return out


def _reshape_72(blocks):
    """7.2 复数的四则运算（书内页 82–88）：整节手写整形。

    坏法：
    - p82–p85 四个「思考 / 探究」框在文本层是空 box（加法交换律、减法定义、减法几何意义、
      乘法运算律、除法逆运算），照原页补回；
    - 加/减/乘/除四条法则的居中公式被抽进同一段正文（块 3/10/14/15/34/54），按原页拆开；
    - 例 5（块 56）的除法过程抽成「34i」「3-8+6i+4i=3-4i」「5+10i/25」一串碎块，
      例 6（2）（块 62/64/65）的配方与求根抽成「a(b/x)」「b²4-a4₂ac」「(2-aΔ)₂」，
      逐式按原页重排；
    - 求根公式两条（块 69/72）在教材上是居中大分式，分子含 ± 与根号；
    - 练习 3（块 81/82）、习题 1(3)（块 89）、习题 3(3)(4)（块 93）、习题 4（块 96）
      的分数全被抽成「12−√3i」这种粘连串。
    p88 下半个「阅读与思考·代数基本定理」是独立栏目，块 108 起跳出本节。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def pnj(h):
        raw('<p class="nj">%s</p>' % h)

    def peq(h):
        raw('<p class="eq">%s</p>' % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def itnj(h):
        raw('<p class="sub nj">%s</p>' % h)

    def grp(h):
        raw('<p class="grp">%s</p>' % h)

    def box(cls, tag, txt):
        raw('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))
        para(txt)
        raw("</div>")

    def link(*rows):
        raw('<div class="lawbox">%s</div>'
            % "".join("<p>%s</p>" % r for r in rows))

    F = _frac
    Fs = _frac_sm
    sq = _sq
    I = "<i>i</i>"
    Z = "<i>z</i>"
    A, B, C, D = "<i>a</i>", "<i>b</i>", "<i>c</i>", "<i>d</i>"
    X, Y = "<i>x</i>", "<i>y</i>"
    M = "<i>m</i>"

    def zz(i):
        return "<i>z</i><sub>%d</sub>" % i

    def Zp(i):
        return "<i>Z</i><sub>%d</sub>" % i

    def vOZ(i=None):
        return _v("O", "Z" if i is None else "Z<sub>%s</sub>" % i)

    for i, b in enumerate(blocks):

        if i == 0:
            continue

        # ── p82&nbsp;7.2.1 加法 ──────────────────────────────────────────────
        if i == 1:
            para("在上一节，我们把实数集扩充到了复数集．引入新数集后，就要研究其中的数之间"
                 "的运算．下面就来讨论复数集中的运算问题．")
            continue
        if i == 2:
            raw(_h2crop(82, (58, 228, 380, 272), "h721h.png"))
            continue
        if i == 3:
            para("我们规定，复数的加法法则如下：")
            para("设 " + zz(1) + "=" + A + "+" + B + I + "，" + zz(2) + "=" + C + "+" + D + I +
                 "（" + A + "，" + B + "，" + C + "，" + D + "∈<b>R</b>）是任意两个复数，"
                 "那么它们的和")
            peq("（" + A + "+" + B + I + "）+（" + C + "+" + D + I + "）=（" + A + "+" + C +
                "）+（" + B + "+" + D + "）" + I + "．")
            continue
        if i == 4:
            para("很明显，两个复数的和仍然是一个确定的复数．特别地，当 " + zz(1) + "，" + zz(2) +
                 " 都是实数时，把它们看作复数时的和就是这两个实数的和．")
            continue
        if i == 5:
            para("可以看出，两个复数相加，类似于两个多项式相加．")
            continue
        if i == 6:
            box("think", "思考", "复数的加法满足交换律、结合律吗？")
            continue
        if i == 7:
            para("容易得到，对任意 " + zz(1) + "，" + zz(2) + "，" + zz(3) + "∈C，有")
            link(zz(1) + "+" + zz(2) + "=" + zz(2) + "+" + zz(1) + "，",
                 "（" + zz(1) + "+" + zz(2) + "）+" + zz(3) + "=" + zz(1) + "+（" + zz(2) + "+" +
                 zz(3) + "）．")
            continue
        if i == 8:
            continue
        if i == 9:
            box("explore", "探究", "我们知道，复数与复平面内以原点为起点的向量一一对应．"
                "而我们讨论过向量加法的几何意义，你能由此出发讨论复数加法的几何意义吗？")
            continue
        if i == 10:
            para("设 " + vOZ(1) + "，" + vOZ(2) + " 分别与复数 " + A + "+" + B + I + "，" +
                 C + "+" + D + I + " 对应，则 " + vOZ(1) + "=（" + A + "，" + B + "），" +
                 vOZ(2) + "=（" + C + "，" + D + "）．由平面向量的坐标运算法则，得")
            peq(vOZ(1) + "+" + vOZ(2) + "=（" + A + "+" + C + "，" + B + "+" + D + "）．")
            para("这说明两个向量 " + vOZ(1) + " 与 " + vOZ(2) + " 的和就是与复数（" + A + "+" +
                 C + "）+（" + B + "+" + D + "）" + I + " 对应的向量．因此，复数的加法可以按照"
                 "向量的加法来进行（图 7.2-1），这就是复数加法的几何意义．")
            continue
        if i == 11:
            raw(_side2(83, (220, 50, 350, 182), "f72x1.png", "图 7.2-1", 220, None))
            continue
        if i == 12:
            continue

        # ── p83 减法 ───────────────────────────────────────────────────
        if i == 13:
            box("think", "思考", "我们知道，实数的减法是加法的逆运算．类比实数减法的意义，"
                "你认为该如何定义复数的减法？")
            continue
        if i == 14:
            para("我们规定，复数的减法是加法的逆运算，即把满足")
            peq("（" + C + "+" + D + I + "）+（" + X + "+" + Y + I + "）=" + A + "+" + B + I)
            para("的复数 " + X + "+" + Y + I + "（" + X + "，" + Y + "∈<b>R</b>）叫做复数 " +
                 A + "+" + B + I + "（" + A + "，" + B + "∈<b>R</b>）减去复数 " + C + "+" + D +
                 I + "（" + C + "，" + D + "∈<b>R</b>）的差，记作（" + A + "+" + B + I + "）−（" +
                 C + "+" + D + I + "）．")
            continue
        if i == 15:
            para("根据复数相等的含义，")
            peq(C + "+" + X + "=" + A + "，" + D + "+" + Y + "=" + B + "，")
            para("因此")
            peq(X + "=" + A + "−" + C + "，" + Y + "=" + B + "−" + D + "，")
            para("所以")
            peq(X + "+" + Y + I + "=（" + A + "−" + C + "）+（" + B + "−" + D + "）" + I + "，")
            para("即")
            peq("（" + A + "+" + B + I + "）−（" + C + "+" + D + I + "）=（" + A + "−" + C +
                "）+（" + B + "−" + D + "）" + I + "．")
            continue
        if i == 16:
            para("这就是复数的减法法则．由此可见，两个复数的差是一个确定的复数．可以看出，"
                 "两个复数相减，类似于两个多项式相减．")
            continue
        if i == 17:
            box("explore", "探究", "类比复数加法的几何意义，你能得出复数减法的几何意义吗？")
            continue

        # ── p83–p84 例 1、例 2 ─────────────────────────────────────────
        if i == 18:
            raw('<div class="example"><p><span class="no">例 1</span><span class="stem">计算'
                "（5−6" + I + "）+（−2−" + I + "）−（3+4" + I + "）．</span></p></div>")
            continue
        if i == 19:
            raw('<p class="sol nj">解：（5−6' + I + "）+（−2−" + I + "）−（3+4" + I + "）</p>")
            continue
        if i == 20:
            raw('<p class="sol nj" style="padding-left:2.6em">=（5−2−3）+（−6−1−4）' + I + "</p>")
            raw('<p class="sol nj" style="padding-left:2.6em">=−11' + I + "．</p>")
            continue
        if i == 21:
            raw('<div class="example"><p><span class="no">例 2</span><span class="stem">根据复数'
                "及其运算的几何意义，求复平面内的两点 " + Zp(1) + "（<i>x</i><sub>1</sub>，"
                "<i>y</i><sub>1</sub>），" + Zp(2) + "（<i>x</i><sub>2</sub>，<i>y</i><sub>2</sub>）"
                "之间的距离．</span></p></div>")
            continue
        if i == 22:
            raw('<p class="sol nj">分析：由于复平面内的点 ' + Zp(1) + "（<i>x</i><sub>1</sub>，"
                "<i>y</i><sub>1</sub>），" + Zp(2) + "（<i>x</i><sub>2</sub>，<i>y</i><sub>2</sub>）"
                "对应的复数分别为 " + zz(1) + "=<i>x</i><sub>1</sub>+<i>y</i><sub>1</sub>" + I +
                "，" + zz(2) + "=<i>x</i><sub>2</sub>+<i>y</i><sub>2</sub>" + I +
                "，由复数减法的几何意义知，复数 " + zz(2) + "−" + zz(1) + " 对应的向量为 " +
                _v("Z<sub>1</sub>", "Z<sub>2</sub>") + "，从而点 " + Zp(1) + "，" + Zp(2) +
                " 之间的距离为 |" + _v("Z<sub>1</sub>", "Z<sub>2</sub>") + "|=|" + zz(2) + "−" +
                zz(1) + "|．</p>")
            continue
        if i == 23:
            raw('<p class="sol nj">解：因为复平面内的点 ' + Zp(1) + "（<i>x</i><sub>1</sub>，"
                "<i>y</i><sub>1</sub>），" + Zp(2) + "（<i>x</i><sub>2</sub>，<i>y</i><sub>2</sub>）"
                "对应的复数分别为 " + zz(1) + "=<i>x</i><sub>1</sub>+<i>y</i><sub>1</sub>" + I +
                "，" + zz(2) + "=<i>x</i><sub>2</sub>+<i>y</i><sub>2</sub>" + I +
                "，所以点 " + Zp(1) + "，" + Zp(2) + " 之间的距离为</p>")
            continue
        if i == 24:
            raw('<div class="nj" style="display:grid;grid-template-columns:max-content auto;'
                'margin:6px 0&nbsp;0;line-height:2;font-family:Times New Roman,serif">'
                '<span>|<i>Z</i><sub>1</sub><i>Z</i><sub>2</sub>|=|' +
                _v("Z<sub>1</sub>", "Z<sub>2</sub>") + "|=|" + zz(2) + "−" + zz(1) + "|</span>"
                "<span>=|（<i>x</i><sub>2</sub>+<i>y</i><sub>2</sub>" + I + "）−（"
                "<i>x</i><sub>1</sub>+<i>y</i><sub>1</sub>" + I + "）|</span>"
                "<span></span><span>=|（<i>x</i><sub>2</sub>−<i>x</i><sub>1</sub>）+（"
                "<i>y</i><sub>2</sub>−<i>y</i><sub>1</sub>）" + I + "|</span>"
                "<span></span><span>=" + sq("（<i>x</i><sub>2</sub>−<i>x</i><sub>1</sub>）"
                "<sup>2</sup>+（<i>y</i><sub>2</sub>−<i>y</i><sub>1</sub>）<sup>2</sup>") +
                "．</span></div>")
            continue
        if i == 25:
            continue

        # ── p84 练习 ───────────────────────────────────────────────────
        if i == 26:
            raw('<h2 class="practice">练习</h2>')
            item("1．计算：")
            continue
        if i == 27:
            raw('<p class="sub nj" style="padding-left:2em">（1）（2+4' + I + "）+（3−4" + I +
                "）；　（2）5−（3+2" + I + "）；</p>")
            continue
        if i == 28:
            raw('<p class="sub nj" style="padding-left:2em">（3）（−3−4' + I + "）+（2+" + I +
                "）−（1−5" + I + "）；（4）（2−" + I + "）−（2+3" + I + "）+4" + I + "．</p>")
            continue
        if i == 29:
            item("2．如图，向量 " + vOZ() + " 对应的复数是 " + Z +
                 "，分别作出下列运算的结果对应的向量：")
            raw(_side2(84, (404, 322, 548, 442), "f72x2.png", "（第 2 题）", 224, None))
            continue
        if i == 30:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + Z + "+1；　（2）" + Z +
                "−" + I + "；　（3）" + Z + "+（−2+" + I + "）．</p>")
            item("3．证明复数的加法满足交换律、结合律．")
            item("4．求复平面内下列两个复数对应的两点之间的距离：")
            continue
        if i == 31:
            continue
        if i == 32:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + zz(1) + "=2+" + I + "，" +
                zz(2) + "=3−" + I + "；　（2）" + zz(3) + "=8+5" + I + "，" + zz(4) + "=4+2" +
                I + "．</p>")
            continue

        # ── p84&nbsp;7.2.2 乘法 ─────────────────────────────────────────────
        if i == 33:
            raw(_h2crop(84, (58, 484, 400, 530), "h722h.png"))
            continue
        if i == 34:
            para("我们规定，复数的乘法法则如下：")
            para("设 " + zz(1) + "=" + A + "+" + B + I + "，" + zz(2) + "=" + C + "+" + D + I +
                 "（" + A + "，" + B + "，" + C + "，" + D + "∈<b>R</b>）是任意两个复数，"
                 "那么它们的积")
            peq("（" + A + "+" + B + I + "）（" + C + "+" + D + I + "）=" + A + C + "+" + B + C +
                I + "+" + A + D + I + "+" + B + D + I + "<sup>2</sup>")
            peq("=（" + A + C + "−" + B + D + "）+（" + A + D + "+" + B + C + "）" + I + "．")
            continue
        if i == 35:
            para("很明显，两个复数的积是一个确定的复数．特别地，当 " + zz(1) + "，" + zz(2) +
                 " 都是实数时，把它们看作复数时的积就是这两个实数的积．")
            continue
        if i == 36:
            para("可以看出，两个复数相乘，类似于两个多项式相乘，只要在所得的结果中把 " + I +
                 "<sup>2</sup> 换成 −1，并且把实部与虚部分别合并即可．")
            continue
        if i == 37:
            box("think", "思考", "复数的乘法是否满足交换律、结合律？乘法对加法满足分配律吗？")
            continue
        if i == 38:
            para("容易得到，对于任意 " + zz(1) + "，" + zz(2) + "，" + zz(3) + "∈C，有")
            link(zz(1) + zz(2) + "=" + zz(2) + zz(1) + "，",
                 "（" + zz(1) + zz(2) + "）" + zz(3) + "=" + zz(1) + "（" + zz(2) + zz(3) + "），",
                 zz(1) + "（" + zz(2) + "+" + zz(3) + "）=" + zz(1) + zz(2) + "+" + zz(1) +
                 zz(3) + "，")
            continue
        if i == 39:
            continue
        if i == 40:
            raw('<div class="example"><p><span class="no">例 3</span><span class="stem">计算'
                "（1−2" + I + "）（3+4" + I + "）（−2+" + I + "）．</span></p></div>")
            continue
        if i == 41:
            raw('<p class="sol nj">解：（1−2' + I + "）（3+4" + I + "）（−2+" + I + "）</p>")
            continue
        if i == 42:
            raw('<p class="sol nj" style="padding-left:2.6em">=（11−2' + I + "）（−2+" + I + "）</p>")
            continue
        if i == 43:
            raw('<p class="sol nj" style="padding-left:2.6em">=−20+15' + I + "．</p>")
            continue
        if i == 44:
            raw('<div class="example"><p><span class="no">例 4</span><span class="stem">计算：'
                "</span></p></div>")
            continue
        if i == 45:
            raw('<p class="sub nj" style="padding-left:2em">（1）（2+3' + I + "）（2−3" + I +
                "）；　（2）（1+" + I + "）<sup>2</sup>．</p>")
            continue
        if i == 46:
            raw('<aside class="tip"><p><sup>①</sup> 指的是与实数系中的乘法公式相对应的公式．'
                "</p></aside>")
            continue
        if i == 47:
            raw('<p class="sol nj">分析：本例可以用复数的乘法法则计算，也可以用乘法公式'
                '<sup class="fnmark">①</sup>计算．</p>')
            continue

        # ── p85 例 4 的解 + 除法 ───────────────────────────────────────
        if i == 48:
            raw('<p class="sol nj">解：（1）（2+3' + I + "）（2−3" + I + "）</p>")
            continue
        if i == 49:
            raw('<p class="sol nj" style="padding-left:2.6em">=2<sup>2</sup>−（3' + I +
                "）<sup>2</sup></p>")
            continue
        if i == 50:
            raw('<aside class="note"><b>想一想</b><p>若 ' + zz(1) + "，" + zz(2) +
                " 是共轭复数，则 " + zz(1) + zz(2) + " 是一个怎样的数？</p></aside>")
            continue
        if i == 51:
            raw('<p class="sol nj" style="padding-left:2.6em">=4−（−9）</p>')
            raw('<p class="sol nj" style="padding-left:2.6em">=13；</p>')
            continue
        if i == 52:
            raw('<p class="sol nj" style="padding-left:2.6em">（2）（1+' + I + "）<sup>2</sup>"
                "=1+2" + I + "+" + I + "<sup>2</sup></p>")
            raw('<p class="sol nj" style="padding-left:5.2em">=1+2' + I + "−1</p>")
            raw('<p class="sol nj" style="padding-left:5.2em">=2' + I + "．</p>")
            continue
        if i == 53:
            box("explore", "探究", "类比实数的除法是乘法的逆运算，我们规定复数的除法是乘法的"
                "逆运算．请探求复数除法的法则．")
            continue
        if i == 54:
            para("复数除法的法则是：")
            raw('<p class="eq">（' + A + "+" + B + I + "）÷（" + C + "+" + D + I + "）=" +
                F(A + C + "+" + B + D, C + "<sup>2</sup>+" + D + "<sup>2</sup>") + "+" +
                F(B + C + "−" + A + D, C + "<sup>2</sup>+" + D + "<sup>2</sup>") + I +
                "（" + A + "，" + B + "，" + C + "，" + D + "∈<b>R</b>，且 " + C + "+" + D +
                I + "≠0）．</p>")
            para("由此可见，两个复数相除（除数不为 0），所得的商是一个确定的复数．")
            pnj("在进行复数除法运算时，通常先把（" + A + "+" + B + I + "）÷（" + C + "+" + D +
                I + "）写成 " + F(A + "+" + B + I, C + "+" + D + I) + " 的形式，再把分子与分母都乘"
                "分母的共轭复数 " + C + "−" + D + I + "，化简后就可得到上面的结果．这里分子、"
                "分母都乘分母的“实数化因式”（共轭复数），从而使分母“实数化”．")
            continue

        # ── p86 例 5（除法） ───────────────────────────────────────────
        if i == 55:
            raw('<div class="example"><p><span class="no">例 5</span><span class="stem">计算'
                "（1+2" + I + "）÷（3−4" + I + "）．</span></p></div>")
            continue
        if i == 56:
            raw('<p class="sol nj">解：（1+2' + I + "）÷（3−4" + I + "）=" +
                F("1+2" + I, "3−4" + I) + "</p>")
            raw('<p class="sol nj" style="padding-left:2.6em">=' +
                F("（1+2" + I + "）（3+4" + I + "）", "（3−4" + I + "）（3+4" + I + "）") + "=" +
                F("3−8+6" + I + "+4" + I, "3<sup>2</sup>+4<sup>2</sup>") + "</p>")
            raw('<p class="sol nj" style="padding-left:2.6em">=' +
                F("−5+10" + I, "25") + "=−" + F("1", "5") + "+" + F("2", "5") + I + "．</p>")
            continue

        # ── p86 例 6（解方程） ─────────────────────────────────────────
        if i == 57:
            raw('<div class="example"><p><span class="no">例 6</span><span class="stem">在复数范围内'
                "解下列方程：</span></p></div>")
            continue
        if i == 58:
            raw('<p class="sub nj" style="padding-left:2em">（1）<i>x</i><sup>2</sup>+2=0；</p>')
            continue
        if i == 59:
            raw('<p class="sub nj" style="padding-left:2em">（2）' + A + "<i>x</i><sup>2</sup>+" +
                B + "<i>x</i>+" + C + "=0，其中 " + A + "，" + B + "，" + C + "∈<b>R</b>，且 " +
                A + "≠0，Δ=" + B + "<sup>2</sup>−4" + A + C + "&lt;0．</p>")
            continue
        if i == 60:
            pnj("分析：利用复数的乘法容易得到（1）中方程的根．对于（2），当 Δ=" + B +
                "<sup>2</sup>−4" + A + C + "&lt;0 时，一元二次方程 " + A + "<i>x</i><sup>2</sup>+" +
                B + "<i>x</i>+" + C + "=0 无实数根．利用求解一元二次方程的“根本大法”——"
                "配方法，类似于（1），就能在复数范围内求得（2）中方程的根．")
            continue
        if i == 61:
            raw('<p class="sol nj">解：（1）因为（√2' + I + "）<sup>2</sup>=（−√2" + I +
                "）<sup>2</sup>=−2，所以方程 <i>x</i><sup>2</sup>+2=0 的根为 <i>x</i>=±√2" +
                I + "．</p>")
            continue
        if i == 62:
            raw('<p class="sol nj" style="padding-left:2.6em">（2）将方程 ' + A +
                "<i>x</i><sup>2</sup>+" + B + "<i>x</i>+" + C + "=0 的二次项系数化为 1，得</p>")
            peq("<i>x</i><sup>2</sup>+" + F(B, A) + "<i>x</i>+" + F(C, A) + "=0．")
            continue
        if i == 63:
            para("配方，得")
            continue
        if i == 64:
            peq("（<i>x</i>+" + F(B, "2" + A) + "）<sup>2</sup>=" +
                F(B + "<sup>2</sup>−4" + A + C, "4" + A + "<sup>2</sup>") + "，")
            continue
        if i == 65:
            pnj("由 Δ&lt;0，知 −" + F("−（" + B + "<sup>2</sup>−4" + A + C + "）",
                                     "（2" + A + "）<sup>2</sup>") + "=" +
                F("−Δ", "（2" + A + "）<sup>2</sup>") + "&gt;0．类似（1），可得")
            peq("<i>x</i>+" + F(B, "2" + A) + "=±" +
                F(sq("−（" + B + "<sup>2</sup>−4" + A + C + "）"), "2" + A) + I + "．")
            continue
        if i == 66:
            continue
        if i == 67:
            peq("所以原方程的根为 <i>x</i>=−" + F(B, "2" + A) + "±" +
                F(sq("−（" + B + "<sup>2</sup>−4" + A + C + "）"), "2" + A) + I + "．")
            continue
        if i == 68:
            para("在复数范围内，实系数一元二次方程 " + A + "<i>x</i><sup>2</sup>+" + B +
                 "<i>x</i>+" + C + "=0（" + A + "≠0）的求根公式为：")
            continue
        if i == 69:
            peq("（1）当 Δ≥0 时，<i>x</i>=" +
                F("−" + B + "±" + sq(B + "<sup>2</sup>−4" + A + C), "2" + A) + "；")
            continue
        if i in (70, 71):
            continue
        if i == 72:
            peq("（2）当 Δ&lt;0 时，<i>x</i>=" +
                F("−" + B + "±" + sq("−（" + B + "<sup>2</sup>−4" + A + C + "）") + I, "2" + A) +
                "．")
            continue
        if i == 73:
            box("think", "思考", "根据复数的加法法则、乘法法则，你能说明实数系经过扩充后得到的"
                "新数集就是复数集 C 吗？")
            continue

        # ── p87 练习 ───────────────────────────────────────────────────
        if i == 74:
            raw('<h2 class="practice">练习</h2>')
            item("1．计算：")
            continue
        if i == 75:
            raw('<p class="sub nj" style="padding-left:2em">（1）（7−6' + I + "）（−3" + I +
                "）；　（2）（3+4" + I + "）（−2−3" + I + "）；</p>")
            continue
        if i == 76:
            raw('<p class="sub nj" style="padding-left:2em">（3）（1+2' + I + "）（3−4" + I +
                "）（−2−" + I + "）．</p>")
            continue
        if i == 77:
            item("2．计算：")
            continue
        if i == 78:
            raw('<p class="sub nj" style="padding-left:2em">（1）（' + sq("3") + "+" + sq("2") +
                I + "）（−" + sq("3") + "+" + sq("2") + I + "）；　（2）（1−" + I +
                "）<sup>2</sup>；</p>")
            continue
        if i == 79:
            raw('<p class="sub nj" style="padding-left:2em">（3）' + I + "（2−" + I + "）"
                "（1−2" + I + "）．</p>")
            continue
        if i == 80:
            item("3．计算：")
            continue
        if i == 81:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + F("1+" + I, "1−" + I) +
                "；　（2）" + F("1", I) + "；</p>")
            continue
        if i == 82:
            raw('<p class="sub nj" style="padding-left:2em">（3）' + F("7+" + I, "3+4" + I) +
                "；　（4）" + F("（−1+" + I + "）（2+" + I + "）", "−" + I) + "．</p>")
            continue
        if i == 83:
            item("4．在复数范围内解下列方程：")
            continue
        if i == 84:
            raw('<p class="sub nj" style="padding-left:2em">（1）9<i>x</i><sup>2</sup>+16=0；　'
                "（2）<i>x</i><sup>2</sup>+<i>x</i>+1=0．</p>")
            continue

        # ── p87–p88 习题 7.2 ───────────────────────────────────────────
        if i == 85:
            raw('<h2 class="practice">习题 7.2</h2>')
            continue
        if i == 86:
            grp("复习巩固")
            continue
        if i == 87:
            item("1．计算：")
            continue
        if i == 88:
            raw('<p class="sub nj" style="padding-left:2em">（1）（6−5' + I + "）+（3+2" + I +
                "）；　（2）5" + I + "−（2+2" + I + "）；</p>")
            continue
        if i == 89:
            raw('<p class="sub nj" style="padding-left:2em">（3）（' + Fs("2", "3") + "+" + I +
                "）+（1−" + Fs("3", "2") + I + "）−（" + Fs("1", "2") + "+" + Fs("4", "3") + I +
                "）；</p>")
            raw('<p class="sub nj" style="padding-left:2em">（4）（0.5+1.3' + I + "）−"
                "（1.2+0.7" + I + "）+（1−0.4" + I + "）．</p>")
            continue
        if i == 90:
            pnj("2．在复平面内，复数 6+5" + I + "，−3+4" + I + " 对应的向量分别是 " + vOZ("A") +
                "，" + vOZ("B") + "，其中 <i>O</i> 是原点，求向量 " + _v("A", "B") + "，" +
                _v("B", "A") + " 对应的复数．")
            continue
        if i == 91:
            item("3．计算：")
            continue
        if i == 92:
            raw('<p class="sub nj" style="padding-left:2em">（1）（−8−7' + I + "）（−3" + I +
                "）；　（2）（4−3" + I + "）（−5−4" + I + "）；</p>")
            continue
        if i == 93:
            raw('<p class="sub nj" style="padding-left:2em">（3）（−' + Fs("1", "2") + "+" +
                Fs("√3", "2") + I + "）（1+" + I + "）；</p>")
            raw('<p class="sub nj" style="padding-left:2em">（4）（' + Fs("√3", "2") + "−" +
                Fs("1", "2") + "）（−" + Fs("1", "2") + "+" + Fs("√3", "2") + I + "）；</p>")
            continue
        if i == 94:
            raw('<p class="sub nj" style="padding-left:2em">（5）（1+' + I + "）（1−" + I +
                "）+（−1+" + I + "）．</p>")
            continue
        if i == 95:
            item("4．计算：")
            continue
        if i == 96:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + F("2" + I, "2−" + I) +
                "；　（2）" + F("2+" + I, "7+4" + I) + "；</p>")
            raw('<p class="sub nj" style="padding-left:2em">（3）' +
                F("1", "（2−" + I + "）<sup>2</sup>") + "；　（4）" +
                F("5（4+" + I + "）<sup>2</sup>", I + "（2+" + I + "）") + "．</p>")
            continue
        if i == 97:
            grp("综合运用")
            continue
        if i == 98:
            pnj("5．四边形 <i>ABCD</i> 是复平面内的平行四边形，<i>A</i>，<i>B</i>，<i>C</i> 三点"
                "对应的复数分别是 1+3" + I + "，−" + I + "，2+" + I + "，求点 <i>D</i> 对应的复数．")
            continue
        if i == 99:
            item("6．在复数范围内解下列方程：")
            continue
        if i == 100:
            raw('<p class="sub nj" style="padding-left:2em">（1）<i>x</i><sup>2</sup>+4<i>x</i>+5=0；　'
                "（2）2<i>x</i><sup>2</sup>−3<i>x</i>+4=0．</p>")
            continue
        if i == 101:
            pnj("7．已知 2" + I + "−3 是关于 <i>x</i> 的方程 2<i>x</i><sup>2</sup>+<i>px</i>+"
                "<i>q</i>=0 的一个根，求实数 <i>p</i>，<i>q</i> 的值．")
            continue
        if i == 102:
            grp("拓广探索")
            continue
        if i == 103:
            pnj("8．利用公式 " + A + "<sup>2</sup>+" + B + "<sup>2</sup>=（" + A + "+" + B + I +
                "）（" + A + "−" + B + I + "），把下列各式分解成一次因式的积：")
            continue
        if i == 104:
            continue
        if i == 105:
            raw('<p class="sub nj" style="padding-left:2em">（1）<i>x</i><sup>2</sup>+4；　'
                "（2）" + A + "<sup>4</sup>−" + B + "<sup>4</sup>．</p>")
            continue
        if i == 106:
            pnj("9．若 " + Z + "=" + X + "+" + Y + I + "（" + X + "，" + Y + "∈<b>R</b>），则复平面"
                "内满足 |" + Z + "−（2+" + I + "）|=3 的点 <i>Z</i> 的集合是什么图形？")
            continue
        if i == 107:
            pnj("10．使用信息技术手段进行试验：尝试在复数集中对实系数多项式进行因式分解，"
                "观察并记录所发现的规律．")
            continue

        # 块 108 起是「阅读与思考·代数基本定理」，独立栏目，不进节页
        break

    return out


def _reshape_73(blocks):
    """7.3 复数的三角表示（书内页 90–97，选学章节）。整节手写整形。

    坏法：
    - 七个「思考 / 探究」框（块 17/19/49/61/68/87/91）在文本层是空 box，照原页补回；
    - 向量符号被抽成 `O<sup></sup><sup></sup>Z→`，全节三十余处，一律走 `_v`；
    - 分式的分子分母被粘成一串（`<span class=fn>√3</span><span class=fd>i</span>2`
      ＝ √3/2 i），逐处按原页重写成 `_frac_sm` / `_frac`；
    - 块 30/31 把例 1 的（1）（2）题面、「分析」和图碎片混进同一段；
    - 块 36/37 把 `arg（1-i）=7π/4` 抽成「7π．」+「4-」两截；
    - 块 40/76/92/93 的方括号是乱码「熿燀 / 燄燅」，手写 ［］；
    - 块 62–65 的四行乘法推导被拆成四段，末行还粘着「即 r1(cosθ1+isinθ1)·r2(cosθ2+isinθ2)」；
    - 块 88 的除法推导粘成一串 `rr1<sub>2</sub>（（ccoossθθ1<sub>2</sub>…`，连白框公式一起重写；
    - 练习（块 51–58）与习题（块 107–139）的分数被抽成 `cos32π` 这种连写，全部按原式重建。
    块 127 起是「探究与发现·1 的 n 次方根」独立栏目，不进节页。
    """
    out = []

    def raw(h):
        out.append({"kind": "raw", "html": h})

    def para(h):
        raw("<p>%s</p>" % h)

    def pnj(h):
        raw('<p class="nj">%s</p>' % h)

    def peq(h):
        raw('<p class="eq">%s</p>' % h)

    def peqr(h):
        raw('<p class="eq" style="padding-left:5em">%s</p>' % h)

    def item(h):
        raw('<p class="sub">%s</p>' % h)

    def itnj(h):
        raw('<p class="sub nj">%s</p>' % h)

    def grp(h):
        raw('<p class="grp">%s</p>' % h)

    def sol(h, indent=0):
        st = ' style="padding-left:%gem"' % indent if indent else ""
        raw('<p class="sol nj"%s>%s</p>' % (st, h))

    def box(cls, tag, txt):
        raw('<div class="box %s"><div class="tag">%s</div>' % (cls, tag))
        para(txt)
        raw("</div>")

    def link(*rows):
        raw('<div class="lawbox">%s</div>'
            % "".join("<p>%s</p>" % r for r in rows))

    def ex(no, stem):
        raw('<div class="example"><p><span class="no">例 %s</span>'
            '<span class="stem">%s</span></p></div>' % (no, stem))

    def chain(lhs, rhs):
        """连等式：首行左式 + 右式，后续行只给右式，所有 `=` 对齐到同一竖线。"""
        cells = ["<span>%s</span><span>=%s</span>" % (lhs, rhs[0])]
        for r in rhs[1:]:
            cells.append("<span></span><span>=%s</span>" % r)
        raw('<div class="nj" style="display:grid;grid-template-columns:max-content auto;'
            'margin:6px 0&nbsp;0;line-height:1.95;font-family:Times New Roman,serif">%s</div>'
            % "".join(cells))

    F = _frac
    Fs = _frac_sm
    sq = _sq
    kw = _kw
    I = "<i>i</i>"
    Z = "<i>z</i>"
    A, B = "<i>a</i>", "<i>b</i>"
    U = "<i>r</i>"
    T = "<i>θ</i>"

    def zz(k):
        return "<i>z</i><sub>%s</sub>" % k

    def uu(k):
        return "<i>r</i><sub>%s</sub>" % k

    def tt(k):
        return "<i>θ</i><sub>%s</sub>" % k

    def vOZ(sub=None):
        return _v("O", "Z" if sub is None else "Z<sub>%s</sub>" % sub)

    def vOZp():
        return _v("O", "Z′")

    def tri(rh, th):
        """r（cos θ+isin θ）：括号照教材走中文全角。"""
        return "%s（cos %s+isin %s）" % (rh, th, th)

    def cn(h):
        """cos θ 的写法（cos 与角之间留一个薄空格）。"""
        return "cos " + h

    def sn(h):
        return "sin " + h

    for i, b in enumerate(blocks):

        if i == 0:
            continue

        # ── p90 引言 + 7.3.1 三角表示式 ────────────────────────────────
        if i == 1:
            para("前面我们研究了复数 " + A + "+" + B + I + " 及其四则运算，本节研究复数的"
                 "另一种重要表示———复数的三角表示．它可以帮助我们进一步认识复数，同时能"
                 "给复数的运算带来便利．")
            continue
        if i == 2:
            raw(_h2crop(90, (58, 228, 320, 274), "h731h.png"))
            continue
        if i == 3:
            para("我们知道，复数可以用 " + A + "+" + B + I + "（" + A + "，" + B +
                 "∈<b>R</b>）的形式来表示，复数 " + A + "+" + B + I + " 与复平面内的点 "
                 "<i>Z</i>（" + A + "，" + B + "）是一一对应的，与平面向量 " + vOZ() + "=（"
                 + A + "，" + B + "）也是一一对应的．借助复数的几何意义，复数能不能用其他"
                 "形式来表示呢？")
            continue
        if i == 4:
            raw('<div class="box explore"><div class="tag">探究</div>')
            raw(_side2(90, (422, 370, 538, 468), "h731.png", "图 7.3-1", 176))
            para("如图 7.3-1，复数 " + Z + "=" + A + "+" + B + I + " 与向量 " + vOZ() + "=（"
                 + A + "，" + B + "）一一对应，复数 " + Z + " 由向量 " + vOZ() + " 的坐标（"
                 + A + "，" + B + "）唯一确定．我们知道向量也可以由它的大小和方向唯一确定，"
                 "那么能否借助向量的大小和方向这两个要素来表示复数呢？如何表示？")
            raw("</div>")
            continue
        if i == 5:
            para("向量的大小可以用模来刻画，那么向量的方向如何刻画呢？由图 7.3-1 容易想到，"
                 "可以借助以 <i>x</i> 轴的非负半轴为始边，以向量 " + vOZ() + " 所在射线（射线 "
                 "<i>OZ</i>）为终边的角 " + T + " 来刻画 " + vOZ() + " 的方向．")
            continue
        if i == 6:
            box("think", "思考", "你能用向量 " + vOZ() + " 的模和角 " + T + " 来表示复数 "
                + Z + " 吗？")
            continue
        if i == 7:
            para("记向量的模 |" + vOZ() + "|=|" + A + "+" + B + I + "|=" + U +
                 "，由图 7.3-1 可以得到，")
            raw('<p class="eq">%s</p>'
                % _sys([A + "=" + U + "cos " + T, B + "=" + U + "sin " + T]))
            continue
        if i == 8:
            continue

        # ── p91 三角形式的定义 ─────────────────────────────────────────
        if i == 9:
            pnj("所以")
            peqr(A + "+" + B + I + "=" + U + "cos " + T + "+" + I + U + "sin " + T + "="
                 + tri(U, T) + "，")
            pnj("其中")
            peqr(U + "=" + sq(A + "²+" + B + "²") + "，")
            peqr("cos " + T + "=" + Fs(A, U) + "，")
            peqr("sin " + T + "=" + Fs(B, U) + "．")
            continue
        if i == 10:
            raw('<aside class="note"><b>想一想</b><p>当点 <i>Z</i> 在实轴或虚轴上时，这个'
                "结论成立吗？</p></aside>")
            continue
        if i == 11:
            para("这样，我们就用刻画向量大小的模 " + U + " 和刻画向量方向的角 " + T
                 + " 表示了复数 " + Z + "．")
            continue
        if i == 12:
            para("一般地，任何一个复数 " + Z + "=" + A + "+" + B + I + " 都可以表示成")
            peq(tri(U, T))
            para("的形式．其中，" + U + " 是复数 " + Z + " 的模；" + T + " 是以 <i>x</i> 轴的"
                 "非负半轴为始边，向量 " + vOZ() + " 所在射线为终边的角，叫做复数 " + Z + "="
                 + A + "+" + B + I + " 的" + kw("辐角") + "（argument of a complex number）．"
                 + tri(U, T) + " 叫做复数 " + Z + "=" + A + "+" + B + I + " 的"
                 + kw("三角表示式") + "，简称" + kw("三角形式") + "．为了与三角形式区分开来，"
                 + A + "+" + B + I + " 叫做复数的" + kw("代数表示式") + "，简称"
                 + kw("代数形式") + "．")
            continue
        if i == 13:
            para("显然，任何一个不为零的复数的辐角有无限多个值，且这些值相差 2π 的整数倍．"
                 "例如，复数 " + I + " 的辐角是 " + Fs("π", "2") + "+2<i>k</i>π，其中 "
                 "<i>k</i> 可以取任何整数．对于复数 0，因为它对应着零向量，而零向量的方向是"
                 "任意的，所以复数 0 的辐角也是任意的．我们规定在 0≤" + T + "<2π 范围内的"
                 "辐角 " + T + " 的值为" + kw("辐角的主值") + "．通常记作 arg " + Z + "，即 0"
                 "≤arg " + Z + "<2π．例如，arg 1=0，arg " + I + "=" + Fs("π", "2")
                 + "，arg（−1）=π，arg（−" + I + "）=" + Fs("3π", "2") + "．")
            continue
        if i == 14:
            para("复数的代数形式可以转化为三角形式，三角形式也可以转化为代数形式．我们可以"
                 "根据运算的需要，将复数的三角形式和代数形式进行互化．")
            continue

        # ── p91–p92 例 1 ──────────────────────────────────────────────
        if i == 15:
            ex("1", "画出下列复数对应的向量，并把这些复数表示成三角形式：")
            continue
        if i == 16:
            itnj("（1）" + Fs("1", "2") + "+" + Fs("√3", "2") + I + "；　　（2）1−" + I + "．")
            pnj("分析：只要确定复数的模和一个辐角，就能将复数的代数形式转化为三角形式．")
            continue
        if i == 17:
            raw(_side2(91, (405, 604, 528, 744), "h732.png", "图 7.3-2", 202))
            sol("解：（1）复数 " + Fs("1", "2") + "+" + Fs("√3", "2") + I +
                " 对应的向量如图 7.3-2 所示，则")
            peq(U + "=" + sq("（" + Fs("1", "2") + "）²+（" + Fs("√3", "2")
                             + "）²") + "=1，cos " + T + "=" + Fs("1", "2") + "．")
            continue
        if i == 18:
            pnj("因为与 " + Fs("1", "2") + "+" + Fs("√3", "2") + I + " 对应的点在第一象限，"
                "所以 arg（" + Fs("1", "2") + "+" + Fs("√3", "2") + I + "）="
                + Fs("π", "3") + "．")
            pnj("于是 " + Fs("1", "2") + "+" + Fs("√3", "2") + I + "=cos " + Fs("π", "3")
                + "+" + I + "sin " + Fs("π", "3") + "．")
            continue
        if i == 19:
            continue
        if i == 20:
            continue
        if i == 21:
            raw(_side2(92, (432, 134, 542, 240), "h733.png", "图 7.3-3", 188))
            itnj("（2）复数 1−" + I + " 对应的向量如图 7.3-3 所示，则")
            peq(U + "=" + sq("1²+（−1）²") + "=" + sq("2")
                + "，cos " + T + "=" + Fs("1", "√2") + "=" + Fs("√2", "2") + "．")
            continue
        if i == 22:
            pnj("因为与 1−" + I + " 对应的点在第四象限，所以 arg（1−" + I + "）="
                + Fs("7π", "4") + "．")
            continue
        if i == 23:
            continue
        if i == 24:
            continue
        if i == 25:
            continue
        if i == 26:
            pnj("于是 1−" + I + "=" + sq("2") + "（cos " + Fs("7π", "4") + "+" + I + "sin "
                 + Fs("7π", "4") + "）．当然，把一个复数表示成三角形式时，辐角 " + T
                 + " 不一定取主值．例如 " + sq("2") + "［cos（−" + Fs("π", "4") + "）+" + I
                 + "sin（−" + Fs("π", "4") + "）］也是 1−" + I + " 的三角形式．")
            continue

        # ── p92 例 2 ──────────────────────────────────────────────────
        if i == 27:
            ex("2", "分别指出下列复数的模和一个辐角，画出它们对应的向量，并把这些复数表示成"
                    "代数形式：")
            continue
        if i == 28:
            itnj("（1）cos π+" + I + "sin π；　　（2）6（cos " + Fs("11π", "6") + "+" + I
                 + "sin " + Fs("11π", "6") + "）．")
            continue
        if i == 29:
            raw(_side2(92, (401, 386, 505, 478), "h734.png", "图 7.3-4", 168))
            sol("解：（1）复数 cos π+" + I + "sin π 的模 " + U + "=1，一个辐角 " + T
                + "=π，对应的向量如图 7.3-4 所示．所以")
            peq("cos π+" + I + "sin π=−1+0" + I + "=−1．")
            continue
        if i == 30:
            continue
        if i == 31:
            raw(_side2(92, (392, 490, 529, 602), "h735.png", "图 7.3-5", 218))
            itnj("（2）复数 6（cos " + Fs("11π", "6") + "+" + I + "sin " + Fs("11π", "6")
                 + "）的模 " + U + "=6，一个辐角 " + T + "=" + Fs("11π", "6") + "，对应的向量"
                 "如图 7.3-5 所示．所以")
            continue
        if i == 32:
            continue
        if i == 33:
            chain("6（cos " + Fs("11π", "6") + "+" + I + "sin " + Fs("11π", "6") + "）",
                  ["6cos " + Fs("11π", "6") + "+（6sin " + Fs("11π", "6") + "）" + I,
                   "6×" + Fs("√3", "2") + "+6×（−" + Fs("1", "2") + "）" + I,
                   "3" + sq("3") + "−3" + I + "．"])
            continue
        if i == 34:
            continue
        if i == 35:
            continue
        if i == 36:
            box("think", "思考", "两个用三角形式表示的复数在什么条件下相等？")
            continue
        if i == 37:
            para("每一个不等于零的复数有唯一的模与辐角的主值，并且由它的模与辐角的主值唯一"
                 "确定．因此，两个非零复数相等当且仅当它们的模与辐角的主值分别相等．")
            continue

        # ── p93 练习 ──────────────────────────────────────────────────
        if i == 38:
            raw('<h2 class="practice">练习</h2>')
            item("1．画出下列复数对应的向量，并把这些复数表示成三角形式：")
            continue
        if i == 39:
            raw('<p class="sub nj" style="padding-left:2em">（1）4；　　（2）−' + I
                + "；　　（3）2" + sq("3") + "+2" + I + "；　　（4）−" + Fs("1", "2") + "−"
                + Fs("√3", "2") + I + "．</p>")
            continue
        if i == 40:
            item("2．下列复数是不是三角形式？如果不是，把它们表示成三角形式．")
            continue
        if i == 41:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + Fs("1", "2") + "（cos "
                + Fs("π", "4") + "−" + I + "sin " + Fs("π", "4") + "）；（2）−" + Fs("1", "2")
                + "（cos " + Fs("π", "3") + "+" + I + "sin " + Fs("π", "3") + "）；</p>")
            continue
        if i == 42:
            raw('<p class="sub nj" style="padding-left:2em">（3）' + Fs("1", "2") + "（sin "
                + Fs("5π", "12") + "+" + I + "cos " + Fs("5π", "12") + "）；（4）cos "
                + Fs("7π", "5") + "+" + I + "sin " + Fs("7π", "5") + "；</p>")
            continue
        if i == 43:
            raw('<p class="sub nj" style="padding-left:2em">（5）2（cos ' + Fs("π", "3")
                + "+" + I + "sin " + Fs("π", "6") + "）．</p>")
            continue
        if i == 44:
            item("3．把下列复数表示成代数形式：")
            continue
        if i == 45:
            raw('<p class="sub nj" style="padding-left:2em">（1）6（cos ' + Fs("3π", "2")
                + "+" + I + "sin " + Fs("3π", "2") + "）；（2）2（cos " + Fs("5π", "3")
                + "+" + I + "sin " + Fs("5π", "3") + "）．</p>")
            continue

        # ── p93&nbsp;7.3.2 乘、除运算的三角表示 ────────────────────────────
        if i == 46:
            raw('<h2 class="sub"><img class="h2img" style="height:36px" src="img/h732h.png" alt="7.3.2 复数乘、除运算的三角表示及其几何意义"></h2>')
            continue
        if i == 47:
            para("前面，我们研究了复数代数形式的乘、除运算，下面我们利用复数的三角表示研究"
                 "复数的乘、除运算及其几何意义．")
            continue
        if i == 48:
            box("think", "思考", "如果把复数 " + zz(1) + "，" + zz(2) + " 分别写成三角形式 "
                + zz(1) + "=" + tri(uu(1), tt(1)) + "，" + zz(2) + "=" + tri(uu(2), tt(2))
                + "，你能计算 " + zz(1) + zz(2) + " 并将结果表示成三角形式吗？")
            continue
        if i == 49:
            para("根据复数的乘法法则以及两角和的正弦、余弦公式，可以得到")
            chain(zz(1) + zz(2),
                  [tri(uu(1), tt(1)) + "·" + tri(uu(2), tt(2)),
                   uu(1) + uu(2) + "（cos " + tt(1) + "+" + I + "sin " + tt(1) + "）（cos "
                   + tt(2) + "+" + I + "sin " + tt(2) + "）",
                   uu(1) + uu(2) + "［（cos " + tt(1) + "cos " + tt(2) + "−sin " + tt(1)
                   + "sin " + tt(2) + "）+" + I + "（sin " + tt(1) + "cos " + tt(2) + "+cos "
                   + tt(1) + "sin " + tt(2) + "）］",
                   uu(1) + uu(2) + "［cos（" + tt(1) + "+" + tt(2) + "）+" + I + "sin（"
                   + tt(1) + "+" + tt(2) + "）］．"])
            continue
        if i == 50:
            continue
        if i == 51:
            continue
        if i == 52:
            pnj("即")
            link(tri(uu(1), tt(1)) + "·" + tri(uu(2), tt(2)),
                 "=" + uu(1) + uu(2) + "［cos（" + tt(1) + "+" + tt(2) + "）+" + I
                 + "sin（" + tt(1) + "+" + tt(2) + "）］．")
            continue
        if i == 53:
            continue
        if i == 54:
            para("这就是说，" + kw("两个复数相乘，积的模等于各复数的模的积，积的辐角等于各"
                                   "复数的辐角的和") + "．")
            continue
        if i == 55:
            box("explore", "探究", "由复数乘法运算的三角表示，你能得到复数乘法的几何意义吗？")
            continue
        if i == 56:
            para("两个复数 " + zz(1) + "，" + zz(2) + " 相乘时，可以像图 7.3-6 那样，先分别"
                 "画出与 " + zz(1) + "，" + zz(2) + " 对应的向量 " + vOZ(1) + "，"
                 + vOZ(2) + "，然后把向量 " + vOZ(1) + " 绕点 <i>O</i> 按逆时针方向旋转角 "
                 + tt(2) + "（如果 " + tt(2) + "<0，就要把 " + vOZ(1) + " 绕点 <i>O</i> 按"
                 "顺时针方向旋转角 " + '<span class="nw">|' + tt(2) + "|</span>），再把它的模变为原来的 " + uu(2)
                 + " 倍，得到向量 " + vOZ() + "，" + vOZ() + " 表示的复数就是积 " + zz(1)
                 + zz(2) + "．这是复数乘法的几何意义．")
            raw(_img(94, (168, 262, 297, 402), "h736.png", 232, "图 7.3-6"))
            continue
        if i == 57:
            continue
        if i == 58:
            raw('<aside class="note"><b>想一想</b><p>你能解释 ' + I + "²=−1 和"
                "（−1）²=1 的几何意义吗？</p></aside>")
            continue
        if i == 59:
            continue

        # ── p94 例 3 ──────────────────────────────────────────────────
        if i == 60:
            ex("3", "已知 " + zz(1) + "=" + Fs("3", "2") + tri("", Fs("π", "6")) + "，"
                    + zz(2) + "=2" + tri("", Fs("π", "3")) + "，求 " + zz(1) + zz(2)
                    + "，请把结果化为代数形式，并作出几何解释．")
            continue
        if i == 61:
            chain("解：" + zz(1) + zz(2),
                  [Fs("3", "2") + tri("", Fs("π", "6")) + "×2" + tri("", Fs("π", "3")),
                   Fs("3", "2") + "×2［cos（" + Fs("π", "6") + "+" + Fs("π", "3") + "）+" + I
                   + "sin（" + Fs("π", "6") + "+" + Fs("π", "3") + "）］",
                   "3（cos " + Fs("π", "2") + "+" + I + "sin " + Fs("π", "2") + "）",
                   "3" + I + "．"])
            continue
        if i == 62:
            raw('<aside class="tip"><p>当不要求把计算结果化为代数形式时，也可以用三角形式'
                "表示．</p></aside>")
            continue
        if i == 63:
            continue
        if i == 64:
            continue
        if i == 65:
            raw(_side2(94, (409, 618, 494, 750), "h737.png", "图 7.3-7", 152))
            para("首先作与 " + zz(1) + "，" + zz(2) + " 对应的向量 " + vOZ(1) + "，"
                 + vOZ(2) + "，然后把向量 " + vOZ(1) + " 绕点 <i>O</i> 按逆时针方向旋转 "
                 + Fs("π", "3") + "，再将其长度伸长为原来的 2 倍，这样得到一个长度为 3，"
                 "辐角为 " + Fs("π", "2") + " 的向量 " + vOZ() + "（图 7.3-7）．" + vOZ()
                 + " 即为积 " + zz(1) + zz(2) + "=3" + I + " 所对应的向量．")
            continue
        if i == 66:
            continue
        if i == 67:
            continue

        # ── p95 例 4 ──────────────────────────────────────────────────
        if i == 68:
            raw(_side2(95, (343, 64, 509, 172), "h738.png", "图 7.3-8", 258))
            ex("4", "如图 7.3-8，向量 " + vOZ() + " 对应的复数为 1+" + I + "，把 " + vOZ()
                    + " 绕点 <i>O</i> 按逆时针方向旋转 120°，得到 " + vOZp() + "．求向量 "
                    + vOZp() + " 对应的复数（用代数形式表示）．")
            continue
        if i == 69:
            pnj("分析：根据复数乘法的几何意义，向量 " + vOZp() + " 对应的复数是复数 1+" + I
                + " 与 " + zz(0) + " 的积，其中复数 " + zz(0) + " 的模是 1，辐角的主值是 120°．")
            continue
        if i == 70:
            continue
        if i == 71:
            continue
        if i == 72:
            sol("解：向量 " + vOZp() + " 对应的复数为")
            sol("（1+" + I + "）（cos 120°+" + I + "sin 120°）", 1.6)
            continue
        if i == 73:
            sol("=（1+" + I + "）（−" + Fs("1", "2") + "+" + Fs("√3", "2") + I + "）", 1.6)
            sol("=−" + F("1+" + sq("3"), "2") + "+" + F(sq("3") + "−1", "2") + I + "．", 1.6)
            continue
        if i == 74:
            box("explore", "探究", "复数的除法运算是乘法运算的逆运算．根据复数乘法运算的"
                "三角表示，你能得出复数除法运算的三角表示吗？")
            continue
        if i == 75:
            para("设 " + zz(1) + "=" + tri(uu(1), tt(1)) + "，" + zz(2) + "="
                 + tri(uu(2), tt(2)) + "，且 " + zz(2) + "≠0，因为")
            peq(tri(uu(2), tt(2)) + "·" + Fs(uu(1), uu(2)) + "［cos（" + tt(1) + "−" + tt(2)
                + "）+" + I + "sin（" + tt(1) + "−" + tt(2) + "）］=" + tri(uu(1), tt(1)) + "，")
            pnj("所以根据复数除法的定义，有")
            link(F(tri(uu(1), tt(1)), tri(uu(2), tt(2))) + "=" + Fs(uu(1), uu(2)) + "［cos（"
                 + tt(1) + "−" + tt(2) + "）+" + I + "sin（" + tt(1) + "−" + tt(2) + "）］．")
            continue
        if i == 76:
            continue
        if i == 77:
            para("这就是说，" + kw("两个复数相除，商的模等于被除数的模除以除数的模所得的商，"
                                   "商的辐角等于被除数的辐角减去除数的辐角所得的差") + "．")
            continue
        if i == 78:
            box("explore", "探究", "类比复数乘法的几何意义，由复数除法运算的三角表示，你能"
                "得出复数除法的几何意义吗？")
            continue

        # ── p95–p96 例 5 ──────────────────────────────────────────────
        if i == 79:
            ex("5", "计算 4（cos " + Fs("4π", "3") + "+" + I + "sin " + Fs("4π", "3")
                    + "）÷［2（cos " + Fs("5π", "6") + "+" + I + "sin " + Fs("5π", "6")
                    + "）］，并把结果化为代数形式．")
            continue
        if i == 80:
            sol("解：原式=2［cos（" + Fs("4π", "3") + "−" + Fs("5π", "6") + "）+" + I
                + "sin（" + Fs("4π", "3") + "−" + Fs("5π", "6") + "）］")
            sol("=2（cos " + Fs("π", "2") + "+" + I + "sin " + Fs("π", "2") + "）=2（0+" + I
                + "）=2" + I + "．", 1.6)
            continue

        # ── p96 练习 ──────────────────────────────────────────────────
        if i == 81:
            raw('<h2 class="practice">练习</h2>')
            item("1．计算：")
            continue
        if i == 82:
            raw('<p class="sub nj" style="padding-left:2em">（1）8（cos ' + Fs("π", "6")
                + "+" + I + "sin " + Fs("π", "6") + "）×2（cos " + Fs("π", "4") + "+" + I
                + "sin " + Fs("π", "4") + "）；</p>")
            continue
        if i == 83:
            raw('<p class="sub nj" style="padding-left:2em">（2）2（cos ' + Fs("4π", "3")
                + "+" + I + "sin " + Fs("4π", "3") + "）×4（cos " + Fs("5π", "6") + "+" + I
                + "sin " + Fs("5π", "6") + "）；</p>")
            continue
        if i == 84:
            raw('<p class="sub nj" style="padding-left:2em">（3）' + sq("2") + "（cos 240°+"
                + I + "sin 240°）×" + Fs("√3", "2") + "（cos 60°+" + I + "sin 60°）；</p>")
            continue
        if i == 85:
            raw('<p class="sub nj" style="padding-left:2em">（4）3（cos 18°+' + I
                + "sin 18°）×2（cos 54°+" + I + "sin 54°）×5（cos 108°+" + I
                + "sin 108°）．</p>")
            continue
        if i == 86:
            item("2．计算：")
            continue
        if i == 87:
            raw('<p class="sub nj" style="padding-left:2em">（1）12（cos ' + Fs("7π", "4")
                + "+" + I + "sin " + Fs("7π", "4") + "）÷［6（cos " + Fs("2π", "3") + "+" + I
                + "sin " + Fs("2π", "3") + "）］；</p>")
            continue
        if i == 88:
            raw('<p class="sub nj" style="padding-left:2em">（2）' + sq("3") + "（cos 150°+"
                + I + "sin 150°）÷［" + sq("2") + "（cos 225°+" + I
                + "sin 225°）］；</p>")
            continue
        if i == 89:
            raw('<p class="sub nj" style="padding-left:2em">（3）2÷（cos ' + Fs("π", "4")
                + "+" + I + "sin " + Fs("π", "4") + "）；</p>")
            continue
        if i == 90:
            raw('<p class="sub nj" style="padding-left:2em">（4）−' + I + "÷［2（cos 120°+"
                + I + "sin 120°）］．</p>")
            continue
        if i == 91:
            item("3．在复平面内，把与复数 3−" + sq("3") + I + " 对应的向量绕原点 <i>O</i> "
                 "按顺时针方向旋转 60°，求与所得的向量对应的复数（用代数形式表示）．")
            continue

        # ── p96–p97 习题 7.3 ──────────────────────────────────────────
        if i == 92:
            raw('<h2 class="practice">习题 7.3</h2>')
            continue
        if i == 93:
            grp("复习巩固")
            continue
        if i == 94:
            item("1．画出下列复数对应的向量，并把这些复数表示成三角形式：")
            continue
        if i == 95:
            raw('<p class="sub nj" style="padding-left:2em">（1）6；　　（2）1+' + I + "；</p>")
            continue
        if i == 96:
            raw('<p class="sub nj" style="padding-left:2em">（3）1−' + sq("3") + I
                + "；　　（4）−" + Fs("√3", "2") + "+" + Fs("1", "2") + I + "．</p>")
            continue
        if i == 97:
            item("2．把下列复数表示成代数形式：")
            continue
        if i == 98:
            raw('<p class="sub nj" style="padding-left:2em">（1）3' + sq("2") + "（cos "
                + Fs("π", "4") + "+" + I + "sin " + Fs("π", "4") + "）；（2）8（cos "
                + Fs("11π", "6") + "+" + I + "sin " + Fs("11π", "6") + "）；</p>")
            continue
        if i == 99:
            raw('<p class="sub nj" style="padding-left:2em">（3）9（cos π+' + I
                + "sin π）；（4）6（cos " + Fs("4π", "3") + "+" + I + "sin " + Fs("4π", "3")
                + "）．</p>")
            continue
        if i == 100:
            item("3．计算：")
            continue
        if i == 101:
            raw('<p class="sub nj" style="padding-left:2em">（1）3（cos ' + Fs("π", "3")
                + "+" + I + "sin " + Fs("π", "3") + "）×3（cos " + Fs("π", "6") + "+" + I
                + "sin " + Fs("π", "6") + "）；</p>")
            continue
        if i == 102:
            raw('<p class="sub nj" style="padding-left:2em">（2）' + sq("10") + "（cos "
                + Fs("π", "2") + "+" + I + "sin " + Fs("π", "2") + "）×" + sq("2")
                + "（cos " + Fs("π", "4") + "+" + I + "sin " + Fs("π", "4") + "）；</p>")
            continue
        if i == 103:
            raw('<p class="sub nj" style="padding-left:2em">（3）10（cos ' + Fs("2π", "3")
                + "+" + I + "sin " + Fs("2π", "3") + "）÷［5（cos " + Fs("π", "3") + "+" + I
                + "sin " + Fs("π", "3") + "）］；</p>")
            continue
        if i == 104:
            raw('<p class="sub nj" style="padding-left:2em">（4）12（cos ' + Fs("3π", "2")
                + "+" + I + "sin " + Fs("3π", "2") + "）÷［6（cos " + Fs("π", "6") + "+" + I
                + "sin " + Fs("π", "6") + "）］．</p>")
            continue
        if i == 105:
            item("4．计算下列各式，并作出几何解释：")
            continue
        if i == 106:
            raw('<p class="sub nj" style="padding-left:2em">（1）' + sq("2") + "（cos "
                + Fs("2π", "3") + "+" + I + "sin " + Fs("2π", "3") + "）×2" + sq("2")
                + "（cos " + Fs("π", "3") + "+" + I + "sin " + Fs("π", "3") + "）；</p>")
            continue
        if i == 107:
            raw('<p class="sub nj" style="padding-left:2em">（2）2（cos 75°+' + I
                + "sin 75°）×（" + Fs("1", "2") + "−" + Fs("1", "2") + I + "）；</p>")
            continue
        if i == 108:
            raw('<p class="sub nj" style="padding-left:2em">（3）4（cos 300°+' + I
                + "sin 300°）÷［" + sq("2") + "（cos " + Fs("3π", "4") + "+" + I + "sin "
                + Fs("3π", "4") + "）］；</p>")
            continue
        if i == 109:
            raw('<p class="sub nj" style="padding-left:2em">（4）（−' + Fs("1", "2") + "+"
                + Fs("√3", "2") + I + "）÷［2（cos " + Fs("π", "3") + "+" + I + "sin "
                + Fs("π", "3") + "）］．</p>")
            continue
        if i == 110:
            grp("综合运用")
            continue
        if i == 111:
            raw('<p class="sub nj">5．（1）求证 ' + F("1", "cos " + T + "+" + I + "sin " + T)
                + "=cos " + T + "−" + I + "sin " + T + "；</p>")
            continue
        if i == 112:
            raw('<p class="sub nj" style="padding-left:2em">（2）写出下列复数 ' + Z + " 的倒数 "
                + Fs("1", Z) + " 的模与辐角：" + Z + "=4（cos " + Fs("π", "12") + "+" + I
                + "sin " + Fs("π", "12") + "），　" + Z + "=cos " + Fs("π", "6") + "−" + I
                + "sin " + Fs("π", "6") + "，　" + Z + "=" + Fs("√2", "2") + "（1−" + I
                + "）．</p>")
            continue
        if i == 113:
            item("6．求证：")
            continue
        if i == 114:
            raw('<p class="sub nj" style="padding-left:2em">（1）（cos 75°+' + I
                + "sin 75°）（cos 15°+" + I + "sin 15°）=" + I + "；</p>")
            continue
        if i == 115:
            raw('<p class="sub nj" style="padding-left:2em">（2）（cos 3' + T + "−" + I
                + "sin 3" + T + "）（cos 2" + T + "−" + I + "sin 2" + T + "）=cos 5" + T
                + "−" + I + "sin 5" + T + "．</p>")
            continue
        if i == 116:
            item("7．化简：")
            continue
        if i == 117:
            raw('<p class="sub nj" style="padding-left:2em">（1）［'
                + F("cos 7" + T + "+" + I + "sin 7" + T, "cos 5" + T + "+" + I + "sin 5" + T)
                + "］·［" + F("cos 2" + T + "+" + I + "sin 2" + T,
                              "cos 3" + T + "+" + I + "sin 3" + T) + "］；</p>")
            continue
        if i == 118:
            raw('<p class="sub nj" style="padding-left:2em">（2）'
                + F("cos <i>φ</i>−" + I + "sin <i>φ</i>",
                    "cos <i>φ</i>+" + I + "sin <i>φ</i>") + "．</p>")
            continue
        if i == 119:
            item("8．设 " + Z + "=" + sq("3") + "−" + I + " 对应的向量为 " + vOZ()
                 + "，将 " + vOZ() + " 绕点 <i>O</i> 按逆时针方向和顺时针方向分别旋转 45°"
                 "和 60°，求所得向量对应的复数（用代数形式表示）．")
            continue
        if i == 120:
            grp("拓广探索")
            continue
        if i == 121:
            item("9．如下页图，复平面内的△<i>ABC</i> 是等边三角形，它的两个顶点 <i>A</i>，"
                 "<i>B</i> 的坐标分别为（1，0），（2，1），求点 <i>C</i> 的坐标．")
            continue
        if i == 122:
            item("10．如下页图，已知平面内并列的三个全等的正方形，利用复数证明∠1+∠2+∠3="
                 + Fs("π", "2") + "．")
            continue
        if i == 123:
            raw(_figrow2([(98, (123, 58, 245, 160), "h73q9.png", 186, "（第9题）"),
                          (98, (287, 58, 491, 160), "h73q10.png", 292, "（第10题）")]))
            continue
        if i == 124:
            continue
        if i == 125:
            continue
        if i == 126:
            continue

        # 块 127 起是「探究与发现·1 的 n 次方根」，独立栏目，不进节页
        break

    return out

if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if not only:
        # 全量重建时先清掉上一轮的裁图：整节推行线、图块坐标会变，旧图不会有人删，
        # 目录里就会攒下一堆没人引用的 fig-pXX-xxx.png（合并图之后尤其明显）。
        for f in (OUT / "img").glob("*.png"):
            f.unlink()
    for bk in BOOKS:
        use_book(bk)
        for s, a, b, t in SECTIONS:
            if s in SKIP or (only and s != only):
                continue
            print(s, "->", build(s, a, b, t).name)
        for c, a, b, t in SUMMARIES:
            if only and only != c + ".sum":
                continue
            print(c + ".sum", "->", build_sum(c, a, b, t).name)
    use_book(BOOKS[0])
    if not only:
        print("index ->", index_page().name)

