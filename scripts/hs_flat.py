# -*- coding: utf-8 -*-
"""平面向量与立体几何插图生成器（D-501 的 A 类产路：可计算结构图 → 纯 SVG）。

两条来路：

1) **rip**（第 6 章绝大多数图）—— 按 build_hs_pages.py 里 `_crop/_side2/_figrow2` 给出的
   `(page, rect)` 回到 PDF，把框内的 stroke / fill / 文字**原样**转成 SVG，外面套一个
   `translate(tx,ty) scale(3)`，几何与字号全用 PDF 的 pt 坐标。因为 `_crop` 的位图是
   3 倍渲染后按墨迹白裁的，`webp 像素 = 3×(pt − rect.tl) − trim`，所以这样转出来的
   viewBox 与旧位图**逐像素同尺寸**：页面里的显示宽度不用改、版面零改动，坐标也零误差
   （不必再像 6.1 那样靠 6× 渲染 + Hough 反推端点）。
2) **手画** —— 6.1 的图 6.1-3 / 6.1-5 / 6.1-6（原图是矢量的两支箭头，但书上把箭头头画成
   小三角、标签是汉字，逐条量测后手写更可控），保留 6× 量测的拟合值。

纪律：
* viewBox 一律等于旧位图像素尺寸，`<g>` 里一律 pt。
* 属性里不能出现裸双引号（字体栈不加内层引号），写出前 `parse()` 自检。
* 框内若含**位图**（照片、扫描），rip 还原不出内容 → 打印 SKIP，那张继续用 WebP。

用法：
    python scripts/hs_flat.py              # 写出全部 SVG
    python scripts/hs_flat.py --list       # 只列表（page/rect/旧名/新名/字节）
    python scripts/hs_flat.py --only f621  # 只出一张
"""
from __future__ import annotations

import io
import math
import re
import sys
from pathlib import Path

from hs_solids import IMG, INK, _arr, _ln, wrap

LW = 2.4              # 位图里线身约 2.3–2.5px（6× 量测 4.5–5px）
AH = 13.0             # 箭头长（6× 量测约 26–30px）
MAG = "#e40084"       # 洋红向量（实测 228,0,132）
CYA = "#00a8e4"       # 青向量（实测 0,168,228）
GRY = "#808080"

LAT = "Times New Roman,Times,serif"
CJK = "Songti SC,Source Han Serif SC,SimSun,serif"

# 本册 Type3 造字（FZSSJW / Symbol 子集）的 ToUnicode 坏了，少量字提出来是别的码位。
# 只收实测核对过原图的（比对旧 webp 逐张看）：北＝罗盘、终/边＝象限角标注、
# θ＝符号字体里的 theta、半角括号与逗号。新增条目必须先在旧图上确认。
FIX = {
    "\u04d2": "北",
    "\u133c": "终",
    "\u18f8": "边",
    "\u00a2": "θ",
    "\u1f46": "(",
    "\u1f4a": ",",
    "\u1f47": ")",
}

# 同一个坏码位 Ă：第 7 章 7.3-8 的共轭标注里它是 A 上的横杠（Ā），第 8 章所有立体图标注里
# 它是顶点撇号（A′ B′ D′）。按图名区分——只有 h738 是横杠。
PRIME = "\u2032"
BAR_IN = {"h738.png"}

# 书版字体（FZSSJW/CID）里的全角括号与逗号在 ToUnicode 里是**空格**，位置留着、字没了：
# 第 7 章 4 个「Z(…)」标注就丢成了「Z₁ 4 3」。这里按原件 origin 逐条补回（坐标实测，
# 来自 `get_text("rawdict")` 里那几个 9pt 空格 span 的 origin；顺序恒为 ( 、 , 、 ) ）。
PUNCT = {
    "f72x1.png": [(251.21, 101.68, "("), (259.60, 102.10, ","), (271.42, 101.68, ")"),
                  (321.10, 132.10, "("), (330.29, 132.52, ","), (341.31, 132.10, ")")],
    "h714.png": [(245.33, 173.50, "("), (254.59, 173.55, ","), (269.92, 173.50, ")"),
                 (242.84, 77.30, "("), (252.10, 77.38, ","), (265.20, 77.30, ")")],
}

SRC = Path(__file__).with_name("build_hs_pages.py")

# (page, (x0,y0,x1,y1), "旧名.png", ...) —— 第 6 章各图在 build_hs_pages 里的裁切调用
CALL = re.compile(r'\((\d{1,3}),\s*\(\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),'
                  r'\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)\s*\),\s*"([fh]6[^"]+\.(?:png|webp))"(.*)$')


def _dot(x, y, r=4.0, c=INK):
    return '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (x, y, r, c)


def parse(svg, name="?"):
    """写出前先自检 XML：属性里出现裸引号时浏览器只显示破图，构建阶段就得炸。"""
    import xml.etree.ElementTree as ET

    try:
        ET.fromstring(svg)
    except ET.ParseError as e:
        raise SystemExit("%s 不是合法 SVG：%s" % (name, e))


def _t(x, y, t, fs=30, anchor="start", italic=False, font=LAT, tlen=None):
    """y 是基线。教材里这些字母压在空白处，不加白描边（原图没有描边）。

    `tlen` 给整串的推进宽度：教材的「（起点）」这类汉字标签字距比默认宽，靠
    textLength 把 4 个字撑到实测字盒宽度，字身大小仍由 fs 控制。
    """
    return ('<text x="%.1f" y="%.1f" text-anchor="%s" font-size="%g" font-family="%s"%s%s '
            'fill="%s">%s</text>'
            % (x, y, anchor, fs, font, ' font-style="italic"' if italic else "",
               ' textLength="%.1f" lengthAdjust="spacing"' % tlen if tlen else "", INK, t))


def _vig(a, b, c=MAG, lw=LW, size=AH):
    """a→b 的向量：线身 + b 端实心小三角。"""
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    k = max(0.0, (L - size * 0.62) / L)
    m = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    return _ln(a, m, c, lw) + _arr(b[0], b[1], ang, c, size)


# ------------------------------------------------------------------ 6.1 平面向量的概念
def f613():
    """图 6.1-3：向量 a 从起点 A 指向终点 B（378×209，对齐 ox=0 oy=74）。

    实测：洋红 (15.5,165.5)→(260,13)；两端实心点 (263.8,10.2) r4.0、(12.8,168.8) r4.0；
    右上「B(终点)」B 起 x267、括号与汉字起 x302、基线 26（字形盒 y5.5–29.5，宽 66.5）；
    左下「A(起点)」A 起 x11、括号起 x41.5、基线 202（字形盒 y182.5–206，宽 82——书上
    这行的字距比上面那行宽，用 textLength 撑开，见 _t）。
    """
    W, H = 378, 209
    s = [_vig((15.5, 165.5), (260.0, 13.0), MAG),
         _dot(12.8, 168.8), _dot(263.8, 10.2),
         _t(267, 26, "B", 30, italic=True),
         _t(302, 26, "(终点)", 23, font=CJK, tlen=68),
         _t(11, 202, "A", 30, italic=True),
         _t(41.5, 202, "(起点)", 23, font=CJK, tlen=84)]
    return wrap(W, H, "".join(s), "图 6.1-3 一个向量：从起点 A 指向终点 B")


def f615():
    """图 6.1-5：两个方向不同的向量 a、b（234×214，对齐 ox=0 oy=23）。

    实测：洋红 (187.5,210.5)→(6.5,28)；青 (105,7)→(228.5,130.5)；
    标签 a 字形盒 x107–120 y102.5–116、b x158.5–171.5 y32.5–53（基线=盒底）。
    """
    W, H = 234, 214
    s = [_vig((187.5, 210.5), (6.5, 28.0), MAG),
         _vig((105.0, 7.0), (228.5, 130.5), CYA),
         _t(107, 116, "a", 30, italic=True),
         _t(158.5, 53, "b", 30, italic=True)]
    return wrap(W, H, "".join(s), "图 6.1-5 两个方向不同的向量 a、b")


def f616():
    """图 6.1-6：两个方向相同的向量 a、b（215×201，对齐 ox=6 oy=10）。

    实测：洋红 (9,153)→(127.5,5.5)；青 (90,198)→(208.5,50)；
    标签 a 字形盒 x55–68 y58.5–72、b x133–146 y101–121。
    """
    W, H = 215, 201
    s = [_vig((9.0, 153.0), (127.5, 5.5), MAG),
         _vig((90.0, 198.0), (208.5, 50.0), CYA),
         _t(55, 72, "a", 30, italic=True),
         _t(133, 121, "b", 30, italic=True)]
    return wrap(W, H, "".join(s), "图 6.1-6 两个方向相同的向量 a、b")


HAND = [("s61-3.svg", f613), ("s61-5.svg", f615), ("s61-6.svg", f616)]


# ------------------------------------------------------------------ rip：PDF 矢量原样转 SVG
_S: dict = {}


def _env():
    """懒加载：第 6 章那一册的 PDF 与模块句柄（build_hs_pages 的 PDF 常量是第一册）。"""
    if "doc" not in _S:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import pymupdf as fitz

        import build_hs_pages as B

        bk = [b for b in B.BOOKS if "6" in b["chapters"]][0]
        B.use_book(bk)
        _S["B"] = B
        _S["doc"] = fitz.open(str(B._CUR["path"]))
        _S["fitz"] = fitz
    return _S["B"], _S["doc"], _S["fitz"]


def ch6():
    """扫 build_hs_pages.py，取第 6 章每张图的 (page, rect, 旧名, pad, clean, 图注)。"""
    before = len(_CALLS)
    for ln in SRC.read_text(encoding="utf-8").split("\n"):
        m = CALL.search(ln)
        if not m:
            continue
        pg, x0, y0, x1, y1, old, tail = m.groups()
        pad = re.search(r'pad=(\d+)', tail)
        cap = re.match(r',\s*"([^"]*)"', tail)
        _CALLS.append({"page": int(pg), "rect": (float(x0), float(y0), float(x1), float(y1)),
                       "old": old, "pad": int(pad.group(1)) if pad else 6,
                       "clean": "clean=True" in tail,
                       "cap": cap.group(1) if cap and re.match(r'^(图|（)', cap.group(1)) else "",
                       "svg": "s" + old[1:].rsplit(".", 1)[0] + ".svg"
                              if old[0] == "f" else old.rsplit(".", 1)[0] + ".svg"})
    return _CALLS[before:]


def chap(n):
    """通用版：取第 n 章里 `_side2/_crop(page, (x0,y0,x1,y1), "h<n>xx.png"…)` 这类调用。

    第 6 章那 100 多张是靠 ch6() 的 `[fh]6` 正则攒的；7 章以后的名字是 h7xx，通用化的正则
    按章号收，免得每章再改一遍常量。
    """
    pat = re.compile(r'\((\d{1,3}),\s*\(\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),'
                     r'\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)\s*\),\s*"([fh]%d[^"]+\.(?:png|webp))"(.*)$'
                     % n)
    out = []
    for ln in SRC.read_text(encoding="utf-8").split("\n"):
        m = pat.search(ln)
        if not m:
            continue
        pg, x0, y0, x1, y1, old, tail = m.groups()
        pad = re.search(r'pad=(\d+)', tail)
        cap = re.match(r',\s*"([^"]*)"', tail)
        if any(e["old"] == old for e in out):
            continue
        out.append({"page": int(pg), "rect": (float(x0), float(y0), float(x1), float(y1)),
                    "old": old, "pad": int(pad.group(1)) if pad else 6,
                    "clean": "clean=True" in tail,
                    "cap": cap.group(1) if cap and re.match(r'^(图|（)', cap.group(1)) else "",
                    "svg": "s" + old[1:].rsplit(".", 1)[0] + ".svg"
                           if old[0] == "f" else old.rsplit(".", 1)[0] + ".svg"})
    return out


_CALLS = []


# 6.3 练习里那几张（x63q…）和 6.4 的经纬仪照片，也是 _side2 按确定矩形切的，只是名字不带 f/h
CALL_X = re.compile(r'\((\d{1,3}),\s*\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)\s*\),\s*'
                    r'"((?:x6|jyj)[^"]*\.(?:png|webp))"(.*)$')


def extra():
    """第 6 章里不走 f/h 命名的另外几张（练习配图、经纬仪），矩形同样从源码里读。"""
    out, txt = [], SRC.read_text(encoding="utf-8")
    for ln in txt.split("\n"):
        m = CALL_X.search(ln)
        if not m:
            continue
        pg, x0, y0, x1, y1, old, tail = m.groups()
        pad = re.search(r'pad=(\d+)', tail)
        cap = re.match(r',\s*"([^"]*)"', tail)
        out.append({"page": int(pg), "rect": (float(x0), float(y0), float(x1), float(y1)),
                    "old": old, "pad": int(pad.group(1)) if pad else 6,
                    "clean": "clean=True" in tail,
                    "cap": cap.group(1) if cap else "",
                    "svg": old.rsplit(".", 1)[0] + ".svg"})
    return out


def figs():
    """6.1 里走 fig_html 的那批：文件名自带页码，矩形交给模板匹配去对，这里只要页码。"""
    out = []
    for p in sorted((IMG.parent).glob("math-a-g1b-6-*.html")):
        for m in re.finditer(r'img/(fig-p(\d+)-(\d+)-(\d+))\.(?:webp|png)', p.read_text(encoding="utf-8")):
            old = m.group(1) + ".png"
            if not (IMG / (m.group(1) + ".webp")).exists() and not (IMG / old).exists():
                continue
            if any(e["old"] == old for e in out):
                continue
            out.append({"page": int(m.group(2)), "rect": (0.0, 0.0, 1.0, 1.0), "old": old,
                        "pad": 0, "clean": False, "cap": "", "svg": m.group(1) + ".svg"})
    return out


def _page3(page):
    """整页 3× 灰度（缓存）：与旧位图同尺度，用来定位它当年框的是哪一块。"""
    _pg = _S.setdefault("pg", {})
    if page not in _pg:
        import numpy as np
        from PIL import Image

        B, d, fitz = _env()
        pm = d[page - 1].get_pixmap(matrix=fitz.Matrix(3, 3))
        _pg[page] = np.array(Image.open(io.BytesIO(pm.tobytes("png"))).convert("L"))
    return _pg[page]


def _window(page, rect, old, pad=6):
    """旧位图在页上的确切窗口，返回 (x0px, y0px, W, H)。

    优先级：有旧位图就用模板匹配定位（分数 ≥0.9 才认），这样新 SVG 的 viewBox 与旧图
    **逐像素同框**——页面里的显示宽度与高度都不用动；没有旧图时退回「rect 内墨迹 bbox + pad」。
    """
    from pathlib import Path as _P

    import numpy as np
    from PIL import Image

    p = _P(IMG) / (old.rsplit(".", 1)[0] + ".webp")
    if not p.exists():
        p = _P(IMG) / old
    if p.exists():
        import cv2

        t = np.array(Image.open(p).convert("L"))
        r2 = cv2.matchTemplate(_page3(page), t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, (x, y) = cv2.minMaxLoc(r2)
        if mx >= 0.9:
            return x, y, t.shape[1], t.shape[0], mx
    # 兜底：墨迹 bbox
    print("  ! %s 没有旧位图可定位，退回 rect+墨迹 bbox（viewBox 会比原图胖一圈）" % old)
    B, d, fitz = _env()
    r = fitz.Rect(*rect)
    pm = d[page - 1].get_pixmap(clip=r, matrix=fitz.Matrix(3, 3))
    m = np.array(Image.open(io.BytesIO(pm.tobytes("png"))).convert("L"))
    ys, xs = np.where(m <= 246)
    x0, y0 = max(0, xs.min() - pad), max(0, ys.min() - pad)
    return int(3 * r.x0 + x0), int(3 * r.y0 + y0), \
        int(xs.max() + pad - x0 + 1), int(ys.max() + pad - y0 + 1), 0.0


def _hexc(c):
    if c is None:
        return "none"
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def _pth(items):
    """把 get_drawings 的 items 拼成一条 d。

    **相邻的 l / c 必须串成同一个子路径**：PDF 里一个多边形就是 n 条首尾相接的 'l'，
    若每条都单起一个 M，填充段会退化成零面积（6.2 的箭头头与方块底色一开始就是这么丢的）。
    """
    d, cur, last = [], None, None
    for it in items:
        k = it[0]
        if k == "l":
            p0, p1 = it[1], it[2]
            if cur is None or (abs(last.x - p0.x) > 0.02 or abs(last.y - p0.y) > 0.02):
                d.append("M%.2f %.2f" % (p0.x, p0.y))
                cur = p0
            d.append("L%.2f %.2f" % (p1.x, p1.y))
            last = p1
        elif k == "c":
            p0, p1, p2, p3 = it[1], it[2], it[3], it[4]
            if cur is None or (abs(last.x - p0.x) > 0.02 or abs(last.y - p0.y) > 0.02):
                d.append("M%.2f %.2f" % (p0.x, p0.y))
                cur = p0
            d.append("C%.2f %.2f %.2f %.2f %.2f %.2f" % (p1.x, p1.y, p2.x, p2.y, p3.x, p3.y))
            last = p3
        elif k == "re":
            q = it[1]
            d.append("M%.2f %.2f H%.2f V%.2f H%.2f Z" % (q.x0, q.y0, q.x1, q.y1, q.x0))
            cur = last = None
        elif k == "qu":
            q = it[1]
            d.append("M%.2f %.2f L%.2f %.2f L%.2f %.2f L%.2f %.2f Z"
                     % (q.ul.x, q.ul.y, q.ur.x, q.ur.y, q.lr.x, q.lr.y, q.ll.x, q.ll.y))
            cur = last = None
    return " ".join(d)


def rip(page, rect, pad=6, clean=False, label="", old=""):
    """把旧图那一框里的矢量与文字原样转成 SVG（viewBox 与旧位图同框同尺寸）。

    返回 (svg, (W,H), 窗口分数) 或 None。
    """
    B, d, fitz = _env()
    x0, y0, W, H, sc = _window(page, rect, old, pad)
    if W <= 0 or H <= 0:
        return None
    win = fitz.Rect(x0 / 3.0, y0 / 3.0, (x0 + W) / 3.0, (y0 + H) / 3.0)
    tx, ty = -float(x0), -float(y0)
    pg = d[page - 1]
    body, skip = [], 0
    hits = []
    for dr in pg.get_drawings():
        rr = dr["rect"]
        lw = dr.get("width") or 0
        pad = lw / 2.0 + 0.6
        # 不能用 Rect.intersects：横线/竖线的 rect 高度或宽度为 0，pymupdf 当空矩形直接
        # 判不相交，6.2 那一排水平箭头杆整根丢失就是这么来的。这里按「外扩半个线宽」手判。
        if rr.x1 + pad < win.x0 or rr.x0 - pad > win.x1 \
                or rr.y1 + pad < win.y0 or rr.y0 - pad > win.y1:
            skip += 1
            continue
        if rr.get_area() > 20 * win.get_area():
            skip += 1               # 整页底纹/大框，不进插图
            continue
        hits.append(dr)
    # 渐变/纹理是靠几百条微差色带的填充拼出来的（且依赖剪裁路径，剪裁不在 get_drawings 里），
    # 这种框还原出来会多出一片底色 → 判 C 类，继续用 WebP。
    nfill = len({_hexc(x.get("fill")) for x in hits if x["type"] in ("f", "fs")})
    if nfill >= 12:
        return ("C", "渐变/纹理填充（%d 种填充色）" % nfill)
    imgs = 0
    for info in pg.get_image_info():
        ib = fitz.Rect(info["bbox"])
        if ib.x1 > win.x0 and ib.x0 < win.x1 and ib.y1 > win.y0 and ib.y0 < win.y1:
            imgs += 1
    if imgs:
        return ("C", "框内含位图 %d 张" % imgs)
    for dr in hits:
        rr = dr["rect"]
        if clean and dr["type"] in ("f", "fs") and dr.get("fill") \
                and min(dr["fill"]) > 0.77 and rr.get_area() > 0.6 * win.get_area():
            continue                # 与 _crop(clean=True) 等价：把整框的浅底垫白
        dd = _pth(dr["items"])
        if not dd:
            continue
        if dr["type"] in ("f", "fs"):
            op = dr.get("fill_opacity")
            body.append('<path d="%s" fill="%s"%s stroke="none"/>'
                        % (dd, _hexc(dr.get("fill")),
                           ' fill-opacity="%.2f"' % op if op not in (None, 1) else ""))
        if dr["type"] in ("s", "fs"):
            dash = ""
            ds = dr.get("dashes")
            if ds and ds not in ("[] 0", "[]0"):
                nums = re.findall(r"[-\d.]+", ds.split("]")[0])
                if nums:
                    dash = ' stroke-dasharray="%s"' % " ".join(nums)
            body.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f"%s stroke-linecap="round"/>'
                        % (dd, _hexc(dr.get("color")), dr.get("width") or 1, dash))
    txt, dropped = [], []
    for bl in pg.get_text("dict", clip=win)["blocks"]:
        if bl.get("type") == 1:
            continue
        for ln2 in bl.get("lines", []):
            line_all = "".join(s["text"] for s in ln2["spans"])
            if re.match(r"^[\s\u3000]*图\s*[\d０-９]", line_all):
                dropped.append(line_all)    # 图注：页面自己有 figcaption，不再烧进图里
                continue                    # 整行判，别让「６．２」「１６」散片漏回来
            seen = [s for s in ln2["spans"] if s["text"].strip()]
            big = [s for s in seen if s["size"] > 14]
            pure = bool(re.fullmatch(r"[\s\u3000（）()0-9０-９．·\ue000-\uf8ff]{1,80}", line_all))
            if (big or pure) and pure and re.search(r"[0-9０-９]", line_all):
                # 子图编号「（１）」：PK748 造字报出来的 bbox 是实际的 2.7 倍左右，
                # 拿 f6221a / f6320 两张旧图逐像素量反推（都落在 13.0×7.33pt），
                # 所以字号取 bbox 高的 0.32、基线取 bbox 底往上 0.30、宽度按每字 13/3 pt 钉死。
                # 一行里常并排好几组（「（１）（２）（３）」中间是大幅字距），按 x 间距拆开各写各的。
                grp, last_x = [], None
                for s in sorted(seen, key=lambda z: z["bbox"][0]):
                    if last_x is not None and s["bbox"][0] - last_x > 6:
                        grp.append([])
                    if not grp:
                        grp.append([])
                    grp[-1].append(s)
                    last_x = s["bbox"][2]
                for g in grp:
                    gtext = "".join(s["text"] for s in g).strip()
                    if not gtext:
                        continue
                    gh = max(s["bbox"][3] for s in g) - min(s["bbox"][1] for s in g)
                    nn = len(re.sub(r"[\s\ue000-\uf8ff]", "", gtext))
                    txt.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s"'
                               ' textLength="%.2f" lengthAdjust="spacingAndGlyphs" fill="#%06x">%s</text>'
                               % (min(s["bbox"][0] for s in g),
                                  max(s["bbox"][3] for s in g) - 0.34 * gh, 0.45 * gh, CJK,
                                  5.8 * nn, (g[0].get("color") or 0), gtext))
                continue
            d = ln2.get("dir", (1, 0))
            ang = math.degrees(math.atan2(d[1], d[0]))
            rot = abs(ang) > 0.2
            # 「30°」的度数符号是从宋体里提出来的一枚小字，ToUnicode 报成 c
            deg_tail = bool(re.fullmatch(r"[\d０-９．.]+\s*[cCoO]", line_all.strip(), flags=re.S))
            for sp in ln2["spans"]:
                t = sp["text"]
                if not t.strip():
                    continue
                fs = sp["size"]
                if fs > 14:
                    dropped.append(t)       # 大号字除了（１）那种编号，都是旁边正文的碎片
                    continue
                if deg_tail and t.strip() in ("c", "C", "o", "O"):
                    t = t.replace(t.strip(), "°")
                    print("   修字 %s: 度数符号 %r" % (old, line_all.strip()))
                t2 = "".join(ch for ch in t if not ("\ue000" <= ch <= "\uf8ff"))
                if t2 != t:
                    dropped.append(t)       # Type3 造字的私用区码位，浏览器只会画出方框
                if not t2.strip():
                    continue
                t = t2
                fixed = ""
                for ch, rep in FIX.items():
                    if ch in t:
                        t = t.replace(ch, rep)
                        fixed += "%s→%s" % (ch, rep)
                if "\u0102" in t:
                    rep = "\u0100" if old in BAR_IN else PRIME
                    t = t.replace("\u0102", rep)
                    fixed += "\\u0102→%s" % rep
                if fixed:
                    print("   修字 %s: %s %r" % (old, fixed, t))
                cn = any("\u4e00" <= ch <= "\u9fff" for ch in t)
                # 换成 ASCII 括号/逗号的那种，要用 Times 那套才和原书一致
                fam = CJK if (cn or ("SS" in sp["font"] and not t.isascii())) else LAT
                bold = ("Bold" in sp["font"] or sp["font"].endswith("-B") or "PS-B" in sp["font"])
                # 本册数学字母：向量/点用小写粗斜体（a、b），标量用直立粗体（F、N、P）
                ital = ("Italic" in sp["font"] or (bold and len(t) == 1 and t.islower())
                        or (len(t) == 1 and "\u03b1" <= t <= "\u03c9"))
                if rot:
                    txt.append('<text transform="translate(%.2f,%.2f) rotate(%.2f)" font-size="%.2f"'
                               ' font-family="%s"%s%s fill="%s">%s</text>'
                               % (sp["origin"][0], sp["origin"][1], ang, fs, fam,
                                  ' font-style="italic"' if ital else "",
                                  ' font-weight="bold"' if bold else "",
                                  "#%06x" % (sp.get("color") or 0),
                                  t.replace("&", "&amp;").replace("<", "&lt;")))
                else:
                    txt.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s"%s%s fill="%s">%s</text>'
                               % (sp["origin"][0], sp["origin"][1], fs, fam,
                                  ' font-style="italic"' if ital else "",
                                  ' font-weight="bold"' if bold else "",
                                  "#%06x" % (sp.get("color") or 0),
                                  t.replace("&", "&amp;").replace("<", "&lt;")))
    if dropped and old:
        print("   丢弃文字 %s: %s" % (old, dropped))
    for px, py, ch in PUNCT.get(old, ()):
        txt.append('<text x="%.2f" y="%.2f" font-size="9" font-family="%s" fill="#231f20">%s</text>'
                   % (px, py, LAT, ch))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="%s">'
           '<rect width="%d" height="%d" fill="#fff"/>'
           '<g transform="translate(%.1f,%.1f) scale(3)">%s%s</g></svg>'
           % (W, H, label or old, W, H, tx, ty, "".join(body), "".join(txt)))
    return svg, (W, H), sc


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    if "--list" not in sys.argv:
        for name, fn in HAND:
            if only and only not in name:
                continue
            svg = fn()
            parse(svg, name)        # 属性里再有裸引号会整张图变破图（6.1 第一版就踩了）
            (IMG / name).write_text(svg, encoding="utf-8")
            print("%-10s %6d B" % (name, len(svg.encode("utf-8"))))
    n = 0
    if "--ch" in sys.argv:
        todo = chap(int(sys.argv[sys.argv.index("--ch") + 1]))
    else:
        todo = [e for e in ch6() if e["old"][0] != "h"] + extra() + figs()
    for e in todo:
        if only and only not in e["old"]:
            continue
        got = rip(e["page"], e["rect"], e["pad"], e["clean"],
                  e["cap"] or e["svg"], e["old"])
        if got and got[0] == "C":
            p = IMG / e["svg"]
            if p.exists():
                p.unlink()               # 判回 C 类时清掉上一轮留下的 SVG，免得被误引用
            print("%-14s KEEP-WEBP（%s）" % (e["old"], got[1]))
            continue
        if not got:
            print("%-14s SKIP（框内没有可还原的矢量）" % e["old"])
            continue
        svg, (W, H), sc = got
        parse(svg, e["svg"])
        (IMG / e["svg"]).write_text(svg, encoding="utf-8")
        n += 1
        print("%-14s -> %-12s %4dx%-4d %6d B  p%d 定位%.3f%s"
              % (e["old"], e["svg"], W, H, len(svg.encode("utf-8")), e["page"], sc,
                 "" if sc > 0.9 or sc == 0 else "  <<< 与旧图对不上"))
    print("rip 写出", n, "张")


if __name__ == "__main__":
    main()
