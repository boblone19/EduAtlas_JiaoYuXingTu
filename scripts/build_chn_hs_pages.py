# -*- coding: utf-8 -*-
"""高中语文课文页：一「课」一页（与教材编号、学习提示、单元学习任务对齐）。

分工
  data/hs/chinese/<code>.json   册结构（册 → 单元 → 课 → 篇，含印刷页码）由 build_chn_toc.py 生成
  chn_layout.extract_pieces     页 → 块（篇名 / 作者 / 正文 / 诗句 / 注释 / 学习提示）
  本脚本                          块 → HTML（外壳、左栏、注释双栏、学习提示框）

用法
  python -X utf8 scripts\\build_chn_hs_pages.py                  # 按 PROTO 列表出样
  python -X utf8 scripts\\build_chn_hs_pages.py --book chn-g1a --units 1,6   # 出整册某些单元
  python -X utf8 scripts\\build_chn_hs_pages.py --list            # 只列结构
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/web/hs"
DATA = ROOT / "data/hs/chinese"
CSS = (ROOT / "web/templates/chn_hs_section.css").read_text(encoding="utf-8")

# 高中语文从 `hs/` 根平铺迁进 `hs/chn/<book>/`（对齐 `hs/math/<book>/`）：
#   页面 hs/chn/<book>/chn-a-g1a-1-1.html   → 回 chn-index 走 ../../chn-index.html
#   图   hs/chn/<book>/img/*.webp           → 页面里仍写 src="img/…"，与图同级
#   样式 hs/chn/_base.css                   → 页面 ../_base.css（一份，不再逐页内联）
# 图只随册落盘，`hs/img/` 不再新增（D-684）。
SEC = OUT / "chn"
BASE_CSS = SEC / "_base.css"


def sec_dir(code: str) -> Path:
    return SEC / code


def img_dir(code: str) -> Path:
    return sec_dir(code) / "img"


def page_path(code: str, name: str) -> Path:
    return sec_dir(code) / name
SUP_RE = re.compile(r"<SUP(\d+)>")
NOTE_RE = re.compile(r"<NOTE(\d+)>")


def sup(n: int) -> str:
    circled = ("①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
               "㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿")
    ch = circled[n - 1] if 1 <= n <= len(circled) else "(%d)" % n
    return '<sup class="fm">%s</sup>' % ch


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TOKEN_RE = re.compile(r"<(SUP|NOTE)(\d+)>")


def inline(s: str) -> str:
    """把 <SUP n> / <NOTE n> 换成带圈数码；只转义正文里的尖括号，别把替换出的标签也转掉。"""
    out, last = [], 0
    for m in TOKEN_RE.finditer(s):
        out.append(esc(s[last:m.start()]))
        n = int(m.group(2))
        out.append(sup(n) if m.group(1) == "SUP"
                   else '<span class="no">%s</span>' % sup(n))
        last = m.end()
    out.append(esc(s[last:]))
    return "".join(out)


def piece_html(pc: dict, idx: int, total: int, verse_first: bool = False) -> str:
    out = []
    title = pc["blocks"][0]["text"]
    by = pc["blocks"][0].get("by") or ""
    head = '<h2 class="piece">' + inline(title) + "</h2>"
    out.append(head)
    if by:
        # 作者行是居中的三五个字，字距被拉开后会被缺字判据当成空档补上 □（「李□煜」）；
        # 作者名里不会有真正的缺字，这里直接清掉占位符。
        out.append('<p class="by">' + inline(by.replace("□", "")) + "</p>")
    # 正文：诗句合成一块（教材是居中的短行），散文段逐段。
    # 诵读单元的排法是「〔序〕→ 诗 → 页底注释 → 赏析短文」，而注释与赏析在抽取里是分开收集的；
    # 纯散文篇（整本书阅读等）保持段在前、注释在后。
    verse_parts, prose_before, prose_after = [], [], []
    verse_buf = []

    def flush_verse():
        if verse_buf:
            verse_parts.append('<div class="verse-block">' +
                               "".join('<p class="verse">%s</p>' % inline(v) for v in verse_buf)
                               + "</div>")
            del verse_buf[:]

    for i, b in enumerate(pc["blocks"][1:]):
        if b["t"] == "verse":
            verse_buf.append(b["text"])
            continue
        flush_verse()
        if b["t"] == "fig":
            # 表格 / 结构图按坐标裁的原图（WebP），宽度按「原宽 pt × 1.62」给上限，宽表自动缩到版心
            prose_after.append('<figure class="fig"><img src="%s" alt="教材原表（图）"'
                               ' width="%d" height="%d" style="width:min(100%%,%dpx)"></figure>'
                               % (b["src"], b.get("pw") or 0, b.get("ph") or 0, b["w"]))
            continue
        if b["t"] == "h3":
            # 活动单元的小节标题（「一记录家乡的人和物」），14pt，按正文顺序排。
            prose_after.append('<p class="subh">%s</p>' % inline(b["text"]))
            continue
        if b["t"] == "p" and b["text"].strip() == "活动提示":
            prose_after.append('<p class="aphint">活动提示</p>')
            continue
        if b["t"] == "p":
            # 诵读单元的「诗/文」判定会失手：诗行居中、字距大，pstdev(x0) 超出阈值，
            # 整首诗被当成散文段；而且两行诗常被并成一段。这里按「纯字数」兜一道
            # （SUP 上标记要先剥掉，否则长度虚高）：短句当诗行居中，长段当散文。
            plain = re.sub(r"<SUP\d+>", "", b["text"]).strip()
            if verse_first:
                if len(plain) <= 30:
                    verse_buf.append(b["text"].strip())
                    continue
                segs = [s.strip() for s in b["text"].strip().replace("。", "。\x01").split("\x01") if s.strip()]
                if len(segs) > 1 and max(len(re.sub(r"<SUP\d+>", "", s)) for s in segs) <= 30:
                    verse_buf.extend(segs)
                    continue
                # 长段：篇首的「并序」排在诗前，其余（赏析/导读）排在注释之后。
                holder = prose_before if (i == 0 and not verse_parts and not prose_before) else prose_after
                holder.append("<p>" + inline(b["text"]) + "</p>")
                continue
            prose_after.append("<p>" + inline(b["text"]) + "</p>")
    flush_verse()
    notes = ""
    if pc["notes"]:
        items = "".join('<p class="it">%s</p>' % inline(n) for n in pc["notes"])
        notes = '<div class="notes"><p class="h">注　释</p><div class="cols">%s</div></div>' % items
    if verse_first:
        out.extend(prose_before)
        out.append("".join(verse_parts))
        if notes:
            out.append(notes)
        out.extend(prose_after)
    else:
        out.append("".join(verse_parts))
        out.extend(prose_after)
        if notes:
            out.append(notes)
    return "\n".join(out)


def tail_html(pc: dict) -> str:
    tail = pc.get("tail") or ""
    if not tail:
        return ""
    title = pc.get("tail_title") or "学习提示"
    paras = "".join("<p>%s</p>" % inline(p) for p in tail.split("\n") if p.strip())
    return '<div class="tipbox"><p class="tag">%s</p>%s</div>' % (title.strip(), paras)


def label_of(unit: dict, lesson: dict) -> str:
    return "第%s单元" % unit["no"] if unit["kind"] == "reading" else unit["theme"]


# 古诗词诵读 / 整本书阅读这两种非阅读单元单独出页：
# 诵读单元篇名是 18pt（课文页是 21pt），篇数少、每首一页印在教材上，按「一单元一页」收。
RECITAL_MIN = 17.5
POSTSCRIPT = "后记"
RECITAL_KEY = "reci"
WHOLE_KEY = "whole"
# 活动单元（家乡文化生活 / 信息时代的语文生活 / 逻辑的力量…）：扉页与「学习活动」都是 21pt，
# 小节标题「一…/二…/三…」是 14pt，要留在正文里当小标题。
ACTIVITY_KEY = "act"
ACT_TITLE_MIN = 19.0
# 非阅读单元的扉页标题（不是篇目，只当页首导语）
INTRO_RE = re.compile(r"^(第[一二三四五六七八九十]+单元|整本书阅读|古诗词诵读|单元学习任务|单元研习任务)")

# 靠灰底 / 画线承载的版块（表格、方框+箭头的结构图）补回页面。
# 抽取层只看得见字，看不见「这些字在一个表格里」：灰底表的字要么整块消失（表内 10pt
# 不在正文口径），要么留下却挤成乱序段落；结构图的字留下、箭头方向全丢。
# 这类版块一律按坐标裁图，矩形同时用作抽取阶段的「跳过区域」，表内文字不进正文。
#   (印刷页, 裁图矩形, 图片名, 落位方式)
# 图片插在「第一个 (页, 行首 y) 严格在矩形右下角之后」的块之前 —— 也就是教材上的原位。
FIGURES = {
    "chn-a-g1a": [
        (72, (58, 602, 530, 776), "chn-tab-1-1.png", ()),   # 附一 访谈记录表
        (73, (60, 56, 538, 236), "chn-tab-1-2.png", ()),    # 附二 历史建筑登记表
        (74, (58, 57, 530, 400), "chn-tab-1-3.png", ()),    # 附三 调查报告结构表
        (81, (66, 596, 537, 746), "chn-tab-g1a-81.png", ()),  # 整本书阅读·概念对照表
        (82, (58, 52, 530, 277), "chn-tab-g1a-82.png", ()),   # 同表下半
        # 正文插图（画作、照片、古画）。第四个字段：() 按 (页, 图底) 落位；
        # "top" 表示图与正文左右并排（图在版心一侧、正文不绕排），插在该页首块之后。
        (23, (68, 57, 414, 289), "chn-img-g1a-23.png", ()),    # 《百合花》插图
        (33, (65, 57, 443, 293), "chn-img-g1a-33.png", ()),    # 袁隆平
        (39, (125, 70, 345, 326), "chn-img-g1a-39.png", ()),   # 张秉贵
        (45, (66, 526, 473, 766), "chn-img-g1a-45.png", ()),   # 钟扬在西藏
        (67, (342, 102, 538, 493), "chn-img-g1a-67.png", "top"),  # 《声声慢》仕女图（右栏）
        (86, (58, 58, 268, 350), "chn-img-g1a-86.png", "top"),    # 《论语》木刻（左栏）
        (114, (153, 57, 530, 327), "chn-img-g1a-114.png", ()),  # 故都的秋
        (119, (65, 278, 537, 450), "chn-img-g1a-119.png", ()),  # 赤壁赋·山水
        (121, (402, 58, 537, 459), "chn-img-g1a-121.png", "top"),  # 登泰山记·手卷（右栏）
    ],
    "chn-a-g1b": [
        # 一词多义表：教材印在 p19，但那段文字属「单元学习任务·四」的示例，
        # 课文页（1-3）里同样收了这段（既有的页归属问题），所以这里只跳过抽取、
        # 不插图，图统一插到单元任务页的锚点处（见 TASK_FIGS）。
        (19, (105, 52, 499, 348), None, ()),
        # 正文插图
        (10, (166, 323, 518, 619), "chn-img-g1b-10.png", ()),    # 秦晋围郑图
        (15, (333, 58, 537, 491), "chn-img-g1b-15.png", "top"),
        (34, (122, 443, 530, 717), "chn-img-g1b-34.png", ()),    # 《雷雨》剧照
        (39, (136, 467, 537, 752), "chn-img-g1b-39.png", ()),    # 马克思墓前演讲
        (46, (58, 206, 278, 355), "chn-img-g1b-46.png", "top"),  # 吴健雄
        (52, (55, 58, 302, 378), "chn-img-g1b-52.png", "top"),   # 青蒿素分子结构
        (55, (305, 459, 561, 662), "chn-img-g1b-55.png", "top"),
        (56, (34, 329, 296, 506), "chn-img-g1b-56.png", "top"),
        (57, (305, 306, 565, 483), "chn-img-g1b-57.png", "top"),
        (58, (31, 202, 290, 378), "chn-img-g1b-58.png", "top"),
        (64, (117, 57, 468, 745), "chn-img-g1b-64.png", ()),     # 《说「木叶」》水墨
        (83, (257, 288, 562, 506), "chn-img-g1b-83.png", "top"),
        (89, (89, 366, 441, 631), "chn-img-g1b-89.png", ()),
        (95, (341, 58, 537, 333), "chn-img-g1b-95.png", "top"),
        (111, (285, 48, 556, 383), "chn-img-g1b-111.png", "top"),
        (114, (58, 170, 300, 481), "chn-img-g1b-114.png", "top"),
        (116, (58, 236, 381, 430), "chn-img-g1b-116.png", "top"),
        (121, (297, 58, 560, 406), "chn-img-g1b-121.png", "top"),
        (140, (58, 83, 530, 704), "chn-img-g1b-140.png", ()),    # 《红楼梦》插图
        (145, (268, 58, 537, 416), "chn-img-g1b-145.png", "top"),
        (149, (335, 58, 537, 443), "chn-img-g1b-149.png", "top"),  # 古代山水
    ],
    "chn-a-x1": [
        (90, (83, 404, 531, 670), "chn-tab-x1-90.png", ()),   # 布恩迪亚家族人物表
        (97, (86, 594, 518, 734), "chn-fig-x1-1.png", ()),    # 论证结构图
        # 正文插图
        (12, (46, 58, 218, 371), "chn-img-x1-12.png", "top"),    # 毛泽东在政协会议
        (14, (232, 574, 476, 750), "chn-img-x1-14.png", ()),     # 中苏友好
        (17, (66, 58, 537, 367), "chn-img-x1-17.png", ()),       # 抗战胜利
        (18, (235, 297, 461, 557), "chn-img-x1-18.png", "top"),  # 焦裕禄
        (27, (300, 322, 537, 661), "chn-img-x1-27.png", "top"),  # 白杨
        (33, (65, 58, 537, 390), "chn-img-x1-33.png", ()),       # 庆祝大会
        (44, (58, 161, 225, 505), "chn-img-x1-44.png", "top"),   # 孔子行教像
        (48, (154, 342, 530, 538), "chn-img-x1-48.png", ()),     # 山水画
        (59, (293, 437, 550, 700), "chn-img-x1-59.png", "top"),  # 油画
        (69, (298, 58, 537, 385), "chn-img-x1-69.png", "top"),   # 素描
        (74, (57, 330, 371, 552), "chn-img-x1-74.png", "top"),   # 版画
        (82, (57, 351, 369, 571), "chn-img-x1-82.png", "top"),   # 版画
        (104, (184, 253, 404, 685), "chn-img-x1-104.png", ()),   # 山水手卷
    ],
    "chn-a-x2": [
        (11, (90, 478, 418, 705), "chn-img-x2-11.png", ()),       # 手稿
        (15, (64, 458, 442, 674), "chn-img-x2-15.png", ()),       # 报纸
        (31, (65, 502, 537, 760), "chn-img-x2-31.png", ()),       # 版画
        (40, (58, 56, 223, 311), "chn-img-x2-40.png", "top"),     # 肖像
        (49, (326, 405, 537, 602), "chn-img-x2-49.png", "top"),   # 油画
        (65, (347, 58, 537, 285), "chn-img-x2-65.png", "top"),    # 绘画
        (68, (56, 57, 255, 238), "chn-img-x2-68.png", "top"),     # 版画
        (76, (42, 243, 247, 487), "chn-img-x2-76.png", "top"),    # 版画
        (87, (390, 156, 537, 439), "chn-img-x2-87.png", "top"),   # 苏武像
        (93, (271, 221, 561, 484), "chn-img-x2-93.png", "top"),   # 地图
        (103, (65, 416, 518, 711), "chn-img-x2-103.png", ()),     # 油画
        (117, (179, 369, 423, 690), "chn-img-x2-117.png", ()),    # 油画
        (120, (145, 316, 443, 746), "chn-img-x2-120.png", ()),    # 照片
    ],
    "chn-a-x3": [
        (15, (287, 58, 537, 708), "chn-img-x3-15.png", "top"),    # 花鸟立轴
        (17, (64, 304, 538, 502), "chn-img-x3-17.png", ()),       # 望海潮配画
        (18, (56, 265, 531, 585), "chn-img-x3-18.png", ()),       # 扬州慢配画
        (24, (203, 299, 482, 682), "chn-img-x3-24.png", ()),      # 版画
        (32, (58, 58, 446, 343), "chn-img-x3-32.png", "top"),     # 古建照片
        # p45《再别康桥》整页是一张淡底水乡照片，诗句逐行叠压其上（「软泥上的青荇」那两节
        # 正压在照片上）。裁图必然把诗句一起裁走，正文就少了 8 行、还带走「青荇②」那枚标记。
        # 按「图里烧进印好的字、正文又排一遍」时的取舍：保字，这一页不裁图。
        (63, (66, 466, 533, 750), "chn-img-x3-63.png", ()),       # 照片
        (78, (179, 235, 525, 465), "chn-img-x3-78.png", "top"),   # 版画
        (79, (400, 217, 538, 383), "chn-img-x3-79.png", "top"),   # 书影
        (81, (65, 151, 537, 332), "chn-img-x3-81.png", ()),       # 古画
        (87, (142, 106, 458, 709), "chn-img-x3-87.png", ()),      # 书法长卷
        (93, (347, 58, 513, 302), "chn-img-x3-93.png", "top"),    # 托尔斯泰像
        (100, (152, 315, 531, 589), "chn-img-x3-100.png", ()),    # 星系照片
        (101, (128, 238, 393, 484), "chn-img-x3-101.png", ()),    # 星系照片
        (109, (303, 59, 561, 227), "chn-img-x3-109.png", "top"),  # 雕塑
    ],
}

# 单元任务页里的表格：正文是纯文本（无页/纵向位置），只能按「段落锚点」插图。
#   (锚点串, 图片名, 印刷页, 裁图矩形)
# 插在「最后一条含锚点串的段落」之后。锚点取表前正文的末句片段，不用标题，
# 免得同页多个小标题撞车。
TASK_FIGS = {
    "chn-a-g1b": [
        ("制作卡片", "chn-tab-g1b-19.png", 19, (105, 52, 499, 348)),
        ("可以参考", "chn-tab-g1b-154.png", 154, (78, 52, 508, 206)),
    ],
    "chn-a-x1": [
        ("以卡片或表格的形式", "chn-tab-x1-53.png", 53, (86, 623, 540, 752)),
    ],
    "chn-a-x3": [
        ("参考下列示例", "chn-tab-x3-89.png", 89, (86, 645, 540, 748)),
    ],
}


def crop_fig(book_code: str, pno: int, rect, name: str) -> tuple[str, int, int]:
    """按坐标从 PDF 裁图，直接落 WebP（q82），返 (页面用 src, 像素宽, 像素高)。

    PNG 只当中间文件：`CL.crop_png` 落盘后再转 WebP、删掉 PNG。82 张图原来
    在 `hs/img/` 是 28 MB PNG（平均 345 KB），转 WebP 后约 3–4 MB。
    图随册落 `hs/chn/<book>/img/`，页面写 `img/xxx.webp`（与图同级）。
    """
    from PIL import Image

    d = img_dir(book_code)
    d.mkdir(parents=True, exist_ok=True)
    stem = Path(name).stem
    tmp = d / ("_tmp_%s.png" % stem)
    CL.crop_png(BOOK_DOC, pno, rect, tmp)
    dst = d / ("%s.webp" % stem)
    im = Image.open(tmp).convert("RGB")
    im.save(dst, "WEBP", quality=82, method=6)
    tmp.unlink(missing_ok=True)
    return "img/" + dst.name, im.width, im.height


def lazy_imgs(html: str) -> str:
    """页面里第一张插图随首屏加载，第二张起 `loading="lazy"`（与英语 D-654 同口径）。

    高中语文每页最多三四张图（表格 / 画作），首张常在正文开头，懒加载会先留白。
    """
    n = [0]

    def one(m):
        n[0] += 1
        return m.group(0) if n[0] == 1 else m.group(0).replace("<img ", '<img loading="lazy" ', 1)

    return re.sub(r'<img src="img/[^"]+"', one, html)


def attach_task_figs(book_code: str, paras: list, span: tuple) -> list:
    """任务页按锚点插表图；找不到锚点就贴到页末（不能丢图）。

    `span` 是本单元的印刷页区间，只处理落在这个区间里的图 —— 一册的清单共享，
    别的单元的任务页不该在这儿试落位。
    """
    out = list(paras)
    a, b = span
    for anchor, name, page, rect in TASK_FIGS.get(book_code, []):
        if not (a <= page <= b):
            continue
        src, pw, ph = crop_fig(book_code, page + PAGE_OFF, rect, name)
        fig = ('<figure class="fig"><img src="%s" alt="教材原表（图）" width="%d" height="%d" '
               'style="width:min(100%%,%dpx)"></figure>'
               % (src, pw, ph, int((rect[2] - rect[0]) * 1.62)))
        idx = None
        for i, p in enumerate(out):
            if anchor in p:
                idx = i
        if idx is None:
            out.append(fig)
        else:
            out.insert(idx + 1, fig)
    return out


def figs_of(book_code: str) -> list:
    """本册的图表清单：印刷页 → doc 索引，与抽取阶段同口径。

    每项第四个字段是落位方式：`()`/`""` 走「(页, 图底) 之后的第一个块」；
    `"top"` 用于图与正文左右并排的页（图占版心一侧、正文不绕排），插在该页首块之后。
    """
    return [(page + PAGE_OFF, rect, name, mode) for page, rect, name, mode
            in FIGURES.get(book_code, [])]


def fig_skips(book_code: str, pages) -> list:
    """本课/本单元范围内需要「跳过抽取」的矩形（表内文字不进正文）。"""
    return [(pno, rect) for pno, rect, _, _ in figs_of(book_code) if pno in pages]


def apply_figures(book_code: str, pieces: list, pages) -> int:
    """把本册图表裁成 PNG、按教材位置插进对应篇的块树。返回插了几张。

    只处理本课/本单元覆盖的页：一册的图表清单是共享的，别的页不该在这页上试落位。
    """
    n = 0
    for pno, rect, name, mode in figs_of(book_code):
        if pno not in pages or name is None:
            continue
        src, pw, ph = crop_fig(book_code, pno, rect, name)
        blk = {"t": "fig", "src": src, "w": int((rect[2] - rect[0]) * 1.62),
               "pw": pw, "ph": ph}
        top = mode == "top"
        placed = False
        for pc in pieces:
            blocks = pc["blocks"]
            if top:
                # 左右并排页：插在该页首块之后（首块通常是篇名，图紧随篇名下方）
                head = next((i for i, b in enumerate(blocks)
                             if (b.get("page") or 0) >= pno), None)
                idx = None if head is None else head + 1
            else:
                idx = next((i for i, b in enumerate(blocks)
                            if ((b.get("page") or 0), (b.get("y") or 0)) > (pno, rect[3])), None)
            if idx is None:
                continue
            if idx == 0:
                # 图块不能当篇首块：piece_html 用 blocks[0]["text"] 取篇名
                idx = 1
            blocks.insert(idx, dict(blk))
            placed = True
            n += 1
            break
        if not placed:
            # 表在该课最后一页的页底（后面没有正文块了）：贴到末篇末尾，不能丢图
            pieces[-1]["blocks"].append(dict(blk))
            n += 1
    return n


def intro_html(pc: dict, hide_head: bool = False) -> str:
    """扉页导语：标题 + 正文段，排在篇目之前。只有标题、没有正文的扉页不渲染。

    hide_head=True：页 h1 已印了单元名（活动单元），导语块里不再重复一遍。
    """
    head = re.sub(r"<SUP\d+>", "", pc["blocks"][0]["text"]).strip()
    body_blocks = [b for b in pc["blocks"][1:] if b["t"] in ("p", "verse") and b["text"].strip()]
    if not body_blocks:
        return ""
    out = []
    if not hide_head:
        out.append('<div class="unit-intro"><p class="ih">%s</p>' % inline(head))
    else:
        out.append('<div class="unit-intro">')
    if pc["blocks"][0].get("by"):
        out.append('<p class="by">%s</p>' % inline(pc["blocks"][0]["by"]))
    for b in body_blocks:
        if b["t"] == "p":
            out.append("<p>%s</p>" % inline(b["text"]))
        elif b["t"] == "verse":
            out.append('<p class="verse">%s</p>' % inline(b["text"]))
    out.append("</div>")
    return "".join(out)


def unit_span(book: dict, unit: dict) -> tuple[int, int]:
    """非阅读单元的印刷页区间：单元首页 → 下一单元首页 −1，册末收在「后记」之前。"""
    doc, off = BOOK_DOC, PAGE_OFF
    last = doc.page_count - 1 - off
    start = unit["page"] or 1
    idx = book["units"].index(unit)
    end = book["units"][idx + 1]["page"] - 1 if idx + 1 < len(book["units"]) else last
    end = min(end, last)
    # 「后记」是 24pt 通栏标题，它后面是版权页，不算单元内容
    # rows_of 收的是 doc 索引：印刷页 p → doc[p + off - 1]（off 是「物理页 − 印刷页」）
    for p in range(start, min(end, start + 12) + 1):
        rows = CL.rows_of(doc[p + off - 1], p)
        if any(r["size"] >= 23 and r["text"].strip() == POSTSCRIPT for r in rows):
            end = p - 1
            break
    return start, end


def extras_key(book_code: str, unit: dict, ekey: str) -> str:
    """非阅读单元的页档名。活动单元一册可有两个，必须带单元号。"""
    if ekey == ACTIVITY_KEY:
        return "%s-%s-u%d.html" % (book_code, ekey, UNIT_NUM[unit["no"]])
    return "%s-%s.html" % (book_code, ekey)


def build_unit_extras(book: dict, unit: dict, tag_kind: str) -> dict:
    """诵读 / 整本书阅读 / 活动单元出页：整单元一页。

    诵读与整本书按篇名切篇；活动单元只有「学习活动」一个大标题，小节靠 14pt 的 h3。
    """
    a, b = unit_span(book, unit)
    if b < a:
        return {}
    act = tag_kind == ACTIVITY_KEY
    u_no = UNIT_NUM.get(unit["no"])
    pages = [p + PAGE_OFF for p in range(a, b + 1)]
    pieces = CL.extract_pieces(BOOK_DOC, pages, tag="%s u%s %s" % (book["code"], unit["no"], tag_kind),
                               title_size=(RECITAL_MIN if tag_kind == RECITAL_KEY
                                           else RECITAL_MIN if act else None),
                               act_mode=act, skip_rects=fig_skips(book["code"], pages))
    if not pieces:
        print("  ! %s u%s %s 抽不出篇（p%d-%d）" % (book["code"], unit["no"], tag_kind, a, b))
        return {}
    # 单元扉页的通栏标题（「第X单元」「整本书阅读」「古诗词诵读」）也是 18–21pt，
    # 会被当成一篇；它们不是篇目，只作页首导语。
    intro, pages_pc = [], []
    for pc in pieces:
        head = re.sub(r"<SUP\d+>", "", pc["blocks"][0]["text"]).strip()
        # 活动单元的扉页写的是单元名本身（21pt「家乡文化生活」），页 h1 已经印了，
        # 所以它也归导语、只取下面的两段导语文字。
        if INTRO_RE.match(head) or (act and head == (unit["theme"] or "").strip()):
            intro.append(pc)
        else:
            pages_pc.append(pc)
    pieces = pages_pc
    if not pieces:
        print("  ! %s u%s %s 只有扉页、没有篇（p%d-%d）" % (book["code"], unit["no"], tag_kind, a, b))
        return {}
    part_intro = "".join(intro_html(pc, hide_head=act) for pc in intro)
    key = extras_key(book["code"], unit, tag_kind)
    n_fig = apply_figures(book["code"], pieces, pages)
    # 诗行还原（短行居中）只给诵读单元；整本书阅读与活动单元是散文，
    # 误用会把「任务1…」「一记录家乡的人和物」整成居中短行。
    vf = tag_kind == RECITAL_KEY
    body = part_intro + "\n".join(piece_html(pc, i, len(pieces), verse_first=vf)
                                  for i, pc in enumerate(pieces))
    if act:
        # 活动单元页首列「节」名：直接用册 JSON 的 items（与册索引清单同源），
        # 第一项是单元名，已作页标题，不再重复。
        names = [it.get("title") or "" for it in (unit.get("items") or [])[1:]]
        if not names:
            names = [b["text"] for pc in pieces for b in pc["blocks"] if b["t"] == "h3"]
    else:
        names = [re.sub(r"<SUP\d+>", "", pc["blocks"][0]["text"]).strip() for pc in pieces]
    n_m = sum(pc["n_marks"] for pc in pieces)
    n_n = sum(len(pc["notes"]) for pc in pieces)
    foot = ("内容由教材 PDF 文本层抽取（行簇重组 + 上标记回填 + 页底注释两栏配对）；"
            "插图与手迹未收录。")
    if act:
        # 活动单元没有页底注释，正文里的 ①②③ 是列举序号，不是注释标记，不做对账。
        n_m = n_n = 0
    if n_m != n_n:
        foot += " 本单元注释 %d 条、正文上标记 %d 处，差 %d 条，待校。" % (n_n, n_m, abs(n_n - n_m))
    title = {"reci": "古诗词诵读", "whole": "整本书阅读"}.get(tag_kind) or (unit["theme"] or "活动单元")
    items = "".join('<span class="chip">%s</span>' % esc(t) for t in names)
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s · 高中语文 人教版 %(label)s</title>
<link rel="stylesheet" href="../_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../../chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<div class="right">%(title)s</div></div></div>
<div class="wrap"><nav class="toc">%(toc)s</nav><article>
<h1 class="sec">%(title)s</h1>
<div class="sec-meta">%(label)s · 教材 第 %(a)d–%(b)d 页 · %(np)s</div>
<div class="extras-head">%(items)s</div>
%(body)s
<footer class="pilot">%(foot)s</footer>
</article></div></body></html>""" % dict(
        label=esc(book["label"]), title=title, toc=toc_html(book, unit, key),
        a=a, b=b, np=("%d 节" % len(names)) if act else ("%d 篇" % len(pieces)),
        items=items, body=body, foot=foot)
    dst = page_path(book["code"], key)
    page = lazy_imgs(page)
    dst.write_text(page, encoding="utf-8")
    print("  写出 %-20s p%d-%d  %d 篇  %d 注" % (key, a, b, len(pieces), n_n))
    return {"key": key[:-5], "path": dst, "pages": (a, b), "pieces": len(pieces),
            "marks": n_m, "notes": n_n, "kind": tag_kind,
            "unbalanced": n_m != n_n}


def page_key(book: dict, unit: dict, lesson: dict) -> str:
    return "%s-%s-%d" % (book["code"], UNIT_NUM[unit["no"]], lesson["no"])


UNIT_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "1": 1,
            "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8}


def lesson_range(book: dict, unit: dict, lesson: dict) -> tuple[int, int]:
    """一课的印刷页码区间：本篇首页 → 下一课首页前一夜（含学习提示页）。"""
    start = min(p["page"] for p in lesson["pieces"])
    nxt = None
    u_idx = book["units"].index(unit)
    for u in book["units"][u_idx:]:
        for l in u["lessons"]:
            if l is lesson:
                continue
            if min(p["page"] for p in l["pieces"]) > start:
                nxt = min(p["page"] for p in l["pieces"])
                break
        if nxt:
            break
    # 范围一路放到「下一单元首页−1」：单元末课后面紧跟的「单元学习任务」要包进来，
    # 不然任务页既进不了课文页、也出不了独立页（选必里第 3/4 单元后面没有阅读课，
    # 早前 next-lesson 找不到就退到 start+6，正好把任务页切在外面）。
    end = (nxt - 1) if nxt else min(start + 10, book["page_count"])
    if u_idx + 1 < len(book["units"]):
        end = min(end, book["units"][u_idx + 1]["page"] - 1)
    return start, end


def build_lesson(book: dict, unit: dict, lesson: dict) -> dict:
    doc = BOOK_DOC
    off = PAGE_OFF
    a, b = lesson_range(book, unit, lesson)
    pages = [p + off for p in range(a, b + 1)]
    pieces = CL.extract_pieces(doc, pages, tag="%s u%s k%s" % (book["code"], unit["no"], lesson["no"]),
                               skip_rects=fig_skips(book["code"], pages))
    if not pieces:
        return {}
    apply_figures(book["code"], pieces, pages)
    body = "\n".join(piece_html(pc, i, len(pieces)) for i, pc in enumerate(pieces))
    body += tail_html(pieces[-1])
    names = " · ".join(p["title"] for p in lesson["pieces"])
    key = page_key(book, unit, lesson)
    n_m = sum(pc["n_marks"] for pc in pieces)
    n_n = sum(len(pc["notes"]) for pc in pieces)
    foot = ("内容由教材 PDF 文本层抽取（行簇重组 + 上标记回填 + 页底注释两栏配对），"
            "诗句逐行保留、散文按缩进并段；插图与手迹未收录。")
    if n_m != n_n:
        foot += " 本课注释 %d 条、正文上标记 %d 处，差 %d 条，待校。" % (n_n, n_m, abs(n_n - n_m))
    residue = pieces[-1].get("note_residue", 0)
    if residue > 0:
        foot += (" 页底另有 %d 条注释没有对应上标记（多为出处注、图注），未并入本课。"
                 % residue)
    if residue < 0:
        foot += " 正文有 %d 处上标记在页底找不到注释，待校。" % (-residue)
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第%(un)s单元 %(names)s · 高中语文 人教版 %(label)s</title>
<link rel="stylesheet" href="../_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../../chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><a class="crumb" href="u%(uu)d.html">第%(un)s单元</a>
<div class="right">第 %(kn)d 课 %(names)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec"><span class="num">%(un)s-%(kn)d</span>%(names)s</h1>
<div class="sec-meta">%(label)s · %(ulabel)s · 教材 第 %(a)d–%(b)d 页 · %(np)d 篇</div>
%(body)s
<footer class="pilot">%(foot)s</footer>
</article></div></body></html>""" % dict(
        un=unit["no"], uu=UNIT_NUM[unit["no"]], kn=lesson["no"], names=esc(names),
        label=book["label"], ulabel=label_of(unit, lesson), toc=toc_html(book, unit, key),
        a=a, b=b, np=len(pieces), body=body, foot=foot)
    dst = page_path(book["code"], "%s.html" % key)
    dst.parent.mkdir(parents=True, exist_ok=True)
    page = lazy_imgs(page)
    dst.write_text(page, encoding="utf-8")
    info = {"key": key, "path": dst, "pages": (a, b), "pieces": len(pieces),
            "marks": sum(pc["n_marks"] for pc in pieces),
            "notes": sum(len(pc["notes"]) for pc in pieces),
            "residue": pieces[-1].get("note_residue", 0),
            "unit_task": pieces[-1].get("unit_task"),
            "unbalanced": sum(pc["n_marks"] for pc in pieces) != sum(len(pc["notes"]) for pc in pieces)
            or pieces[-1].get("note_residue", 0) != 0}
    if info["unbalanced"]:
        # 差额台账：逐篇记下标记数、注释数与注释首字（标签），
        # 供人对着教材原页点名——页脚只报总数，台账要点到具体篇。
        AUDIT.append({"key": key, "book": book["code"], "unit": unit["no"], "lesson": lesson["no"],
                      "pages": [a, b], "marks": info["marks"], "notes": info["notes"],
                      "residue": info["residue"],
                      "pieces": [{"title": pc.get("title") or "",
                                  "marks": pc["n_marks"], "notes": len(pc["notes"]),
                                  "labels": [x[:3] for x in pc["notes"]]} for pc in pieces]})
    return info


AUDIT: list[dict] = []


BUILT: dict[str, str] = {}
# 全册构建时先排好「本册会出哪些页」，左栏目录按计划点亮，不等文件写完。
# 否则第 1 课的目录里第 2、3 课是灰的（`BUILT` 只记已写盘的），一册翻到底只有最后一页是全亮的。
PLANNED: dict[str, set] = {}


def plan_book(book: dict) -> None:
    s = set()
    for u in book["units"]:
        if u["kind"] == "reading":
            n = UNIT_NUM[u["no"]]
            s.update("%s-%d-%d" % (book["code"], n, l["no"]) for l in u["lessons"])
        else:
            ekey = {"recital": RECITAL_KEY, "whole": WHOLE_KEY,
                    "activity": ACTIVITY_KEY}.get(u["kind"])
            if ekey:
                s.add(extras_key(book["code"], u, ekey)[:-5])
    PLANNED[book["code"]] = s


def toc_html(book: dict, cur_unit: dict, cur_key: str) -> str:
    """册内目录：严格按书的单元顺序排，阅读单元展开到课，非阅读单元各占一行。"""
    out = []
    MARK = {RECITAL_KEY: "诵", WHOLE_KEY: "整", ACTIVITY_KEY: "活"}
    NAME = {RECITAL_KEY: "古诗词诵读", WHOLE_KEY: "整本书阅读"}
    for u in book["units"]:
        if u["kind"] == "reading":
            n = UNIT_NUM.get(u["no"])
            out.append('<div class="ch">第%s单元%s<em>　%d 课</em></div>'
                       % (u["no"], ("　" + u["theme"]) if u["theme"] else "", len(u["lessons"])))
            for l in u["lessons"]:
                key = "%s-%d-%d" % (book["code"], n, l["no"])
                name = " · ".join(p["title"] for p in l["pieces"])
                if key in BUILT or key in PLANNED.get(book["code"], ()):
                    cls = ' class="on"' if key == cur_key else ""
                    out.append('<a href="%s.html"%s><span class="n">%s</span>%s</a>'
                               % (key, cls, l["no"], esc(name)))
                else:
                    out.append('<a class="off" title="本课尚未生成"><span class="n">%s</span>%s</a>'
                               % (l["no"], esc(name)))
            continue
        ekey = {"recital": RECITAL_KEY, "whole": WHOLE_KEY,
                "activity": ACTIVITY_KEY}.get(u["kind"])
        if not ekey:
            continue
        fname = extras_key(book["code"], u, ekey)
        key = fname[:-5]
        label = NAME.get(ekey) or (u["theme"] or "活动单元")
        cls = ' class="on"' if key == cur_key else ""
        if page_path(book["code"], fname).exists() or key in PLANNED.get(book["code"], ()):
            out.append('<a href="%s"%s><span class="n">%s</span>%s</a>'
                       % (fname, cls, MARK[ekey], esc(label)))
        else:
            out.append('<a class="off" title="尚未生成"><span class="n">%s</span>%s</a>'
                       % (MARK[ekey], esc(label)))
    return "\n".join(out)


BOOK_CODES = ["chn-a-g1a", "chn-a-g1b", "chn-a-x1", "chn-a-x2", "chn-a-x3"]


def index_page(book: dict, built: list[dict]):
    """首页把 5 册合在一起列（每册按阅读单元逐课），只挂已生成的课页。"""
    sections, n_lesson, n_ready = [], 0, 0
    for code in BOOK_CODES:
        fp = DATA / ("%s.json" % code)
        if not fp.exists():
            continue
        b = json.loads(fp.read_text(encoding="utf-8"))
        rows = []
        for u in b["units"]:
            n = UNIT_NUM.get(u["no"])
            if u["kind"] != "reading":
                # 活动 / 整本书 / 诵读单元不出课文页，但目录里要留名与篇目，
                # 否则翻册页会以为这册只有阅读单元。
                kind = {"activity": "活动单元", "whole": "整本书阅读", "recital": "古诗词诵读"}.get(
                    u["kind"], u["kind"])
                items = u["items"]
                head = esc(u["theme"])
                if kind != u["theme"]:
                    head += " · " + kind
                if u["no"] not in ("诵",):
                    head = "%s · %s" % (esc(u["no"]), head)
                ekey = {"recital": RECITAL_KEY, "whole": WHOLE_KEY, "activity": ACTIVITY_KEY}.get(u["kind"])
                fname = extras_key(code, u, ekey) if ekey else ""
                if fname and page_path(code, fname).exists():
                    # 已出整单元页：这一行直接可点，篇目不再重复列
                    # items 的第一项是单元名本身（活动单元 / 整本书阅读），不算篇/节
                    n_it = len(items) - (1 if u["kind"] in ("whole", "activity") else 0)
                    unit_word = " 节" if ekey == ACTIVITY_KEY else " 篇"
                    rows.append('<a class="ln grp-on" href="chn/%s/%s">%s<em>%d%s</em></a>'
                                % (code, fname, head, n_it, unit_word))
                    continue
                rows.append('<div class="grp">%s<em>　%d 项</em></div>' % (head, len(items)))
                for it in items:
                    rows.append('<div class="it">%s<span>p%s</span></div>'
                                % (esc(it.get("title") or it.get("name") or ""),
                                   it.get("page", "")))
                continue
            for l in u["lessons"]:
                n_lesson += 1
                key = "%s-%d-%d" % (code, n, l["no"])
                name = " · ".join(p["title"] for p in l["pieces"])
                start = min(p["page"] for p in l["pieces"])
                if page_path(code, ("%s.html" % key)).exists():
                    n_ready += 1
                    rows.append('<a class="ln" href="chn/%s/%s.html"><span class="u">%s-%d</span>%s'
                                '<span class="p">p%d%s</span></a>'
                                % (code, key, u["no"], l["no"], esc(name), start,
                                   " · 自读" if l["pieces"][0]["self"] else ""))
            tkey = "%s-u%s-task" % (code, n)
            if page_path(code, ("%s.html" % tkey)).exists():
                rows.append('<a class="ln task" href="chn/%s/%s.html"><span class="u">%s</span>%s'
                            '<span class="p">单元学习任务</span></a>'
                            % (code, tkey, u["no"],
                               esc(((u["theme"] + " · ") if u["theme"] else "") + "单元任务")))
        sections.append('<div class="bk"><h2>%s<em>　%d 课 · 已生成 %d　·　单元页 %d</em>'
                        '<a class="bklink" href="chn/%s/%s-unit.html">册桥 · 单元页目录 ↗</a></h2>%s</div>'
                        % (esc(b["label"]), sum(1 for u in b["units"] if u["kind"] == "reading"
                                                for _ in u["lessons"]),
                           sum(1 for r in rows if 'class="ln"' in r and "grp-on" not in r),
                           sum(1 for u in b["units"] if u["kind"] == "reading"
                               and page_path(code, "u%d.html" % UNIT_NUM[u["no"]]).exists()),
                           code, code,
                           "".join(rows) or '<p class="tip">待生成</p>'))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>高中语文 · 人教版 5 册</title>
<link rel="stylesheet" href="chn/_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../index.html#books-chn">高中</a></b><span>人教版 · 语文 5 册</span>
<div class="right">语文 · 必修上/下 + 选择性必修上/中/下</div></div></div>
<div class="wrap"><nav class="toc"></nav><article>
<h1 class="sec">高中语文 · 人教版五册</h1>
<div class="sec-meta">5 册 · %(lessons)d 课（阅读单元）· 已生成 %(ready)d 课</div>
<p>每课一页：篇名、作者、正文、页底注释、学习提示；诗行逐行保留，散文按缩进并段。
册名进<a href="chn/chn-a-g1a/chn-a-g1a-unit.html">册桥</a>（单元卡 + 逐课目录），单元页再按单元排课。</p>
%(sections)s
<footer class="pilot">页码为教材印刷页码；结构与课文页均由 PDF 自动抽取，插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(lessons=n_lesson, ready=n_ready, sections="".join(sections))
    (OUT / "chn-index.html").write_text(page, encoding="utf-8")


# —— 页级样式：全站一份 hs/chn/_base.css ——
# 原来课文页把 chn_hs_section.css 逐页内联（103 页 × 5.1 KB = 532 KB），
# 单元任务页与 extras 页各自再内联一段补丁。迁移后统一走一份外链：
#   hs/chn/<book>/xxx.html  →  ../_base.css
#   hs/chn-index.html       →  chn/_base.css
BASE_EXTRA = """
/* 面包屑：册 / 第X单元 两级都能点回 */
a.crumb{color:inherit;text-decoration:none;border-bottom:1px dashed #c9c9d0}
a.crumb:hover{color:#0b63b6;border-bottom-color:#0b63b6}

/* —— 单元页（u1..uN.html）—— */
.uv-head{margin:0 0 4px}
.uv-item{display:flex;gap:14px;align-items:baseline;padding:11px 14px;
 border-bottom:1px solid var(--line);text-decoration:none;color:#1f2328;
 font:400 15.5px/1.6 "Microsoft YaHei",sans-serif}
.uv-item:hover{background:#f5f7fb}
.uv-item .no{font:600 13px/1 "Microsoft YaHei",sans-serif;color:var(--blue);min-width:2.2em}
.uv-item .tt{flex:1 1 auto;min-width:0}
.uv-item .pg{font:400 12px/1 "Microsoft YaHei",sans-serif;color:var(--muted);white-space:nowrap}
.uv-item .ss{font:400 11.5px/1 "Microsoft YaHei",sans-serif;color:#8a4d12;
 border:1px solid #eadfcc;background:#fbf8f1;padding:3px 6px;border-radius:2px;font-style:normal}
.uv-item .go{margin-left:10px;color:#c2c2cc;font-style:normal}
.uv-item.off{color:#a8a8b0}
.uv-item.off .go{display:none}
.uv-item.task{background:#fbfaf7}
.uv-item.task .no{color:#8a4d12;font-weight:400}
.uv-nav{display:flex;gap:14px;flex-wrap:wrap;margin:28px 0 0;
 font:400 13.5px/1.8 "Microsoft YaHei",sans-serif}
.uv-nav a{color:#0b63b6;text-decoration:none}
.uv-nav a:hover{text-decoration:underline}
.uv-nav .sp{margin-left:auto}

/* —— 册桥（<book>-unit.html）—— */
.bridge-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:20px 0 0}
@media (max-width:820px){.bridge-grid{grid-template-columns:1fr}}
.uu{display:block;padding:16px 18px;border:1px solid var(--line);border-radius:3px;
 background:#fff;text-decoration:none;color:#1f2328}
.uu:hover{border-color:#b9c6d6;box-shadow:0 2px 8px rgba(31,35,40,.05)}
.uu .no{font:600 12.5px/1 "Microsoft YaHei",sans-serif;color:var(--blue);letter-spacing:.5px}
.uu .tt{display:block;margin:8px 0 0;font:600 17px/1.5 "Songti SC",serif}
.uu .mt{display:block;margin:6px 0 0;font:400 12.5px/1.6 "Microsoft YaHei",sans-serif;color:var(--muted)}
.uu .go{display:block;margin:10px 0 0;font:400 12.5px/1 "Microsoft YaHei",sans-serif;color:#0b63b6}
.uu.off{background:#f7f8fa;border-style:dashed}
.uu.off .go{color:#a8a8b0}

/* —— chn-index.html（五册总目录）—— */
.bk{margin:26px 0 0}
.bk h2{font:600 20px/1.4 "Songti SC",serif;margin:0 0 10px;color:#1f2328;display:flex;
 align-items:baseline;gap:12px;flex-wrap:wrap}
.bk h2 em{font:400 13px/1.4 "Microsoft YaHei",sans-serif;color:var(--muted);font-style:normal}
.bk h2 a.bklink{margin-left:auto;font:400 12.5px/1.4 "Microsoft YaHei",sans-serif;
 color:#0b63b6;text-decoration:none;border-bottom:1px dashed #b9c9dd}
.bk h2 a.bklink:hover{border-bottom-style:solid}
a.ln{display:flex;gap:12px;align-items:baseline;padding:7px 10px;border-bottom:1px solid var(--line);
  text-decoration:none;color:#1f2328;font:400 15px/1.5 "Microsoft YaHei",sans-serif}
a.ln:hover{background:#f5f7fb}
a.ln .u{font:600 13px/1 "Microsoft YaHei",sans-serif;color:var(--blue);min-width:38px}
a.ln .p{margin-left:auto;font:400 12px/1 "Microsoft YaHei",sans-serif;color:var(--muted)}
a.ln.task{border-bottom:1px solid var(--line);background:#fbfaf7}
a.ln.task .u{color:#8a4d12;font-weight:400}
.grp{margin:16px 0 2px;font:600 13.5px/1.6 "Microsoft YaHei",sans-serif;color:#3a3a42}
.grp em,.bk h2 em{font-style:normal}
a.ln.grp-on{border-bottom:1px solid var(--line);background:#fbfaf7;font-weight:600}
a.ln.grp-on em{font:400 12px/1 "Microsoft YaHei",sans-serif;color:var(--muted);font-style:normal;
 margin-left:auto}
.grp em{font-weight:400;color:var(--muted)}
.it{display:flex;gap:10px;padding:4px 10px;font:400 13.5px/1.5 "Microsoft YaHei",sans-serif;
  color:#55555e;border-bottom:1px dashed #eee}
.it span{margin-left:auto;color:#a8a8b0;font-size:12px}

/* —— extras 页（诵读 / 整本书 / 活动单元）—— */
.extras-head{margin:0 0 6px}
.chip{display:inline-block;margin:0 8px 8px 0;padding:2px 9px;border:1px solid #ddd8c8;
 border-radius:2px;font:400 12.5px/1.7 "Microsoft YaHei",sans-serif;color:#6b5a2a;background:#fbf8ee}
.unit-intro{border-left:3px solid #e8e0c8;background:#fcfaf3;padding:14px 18px 6px;margin:0 0 30px}
.unit-intro .ih{font:600 15px/1.7 "Microsoft YaHei",sans-serif;color:#7a6428;margin:0 0 8px}
.unit-intro p{font-size:15px;line-height:1.9;margin:0 0 8px}
.unit-intro .verse{text-align:center}
/* 诵读单元的诗行是一行一段，收紧行距，别让 4 首之间散成两屏 */
.verse-block{margin:0}
.verse-block .verse{margin:0 0 2px;line-height:1.95}
/* 诵读页注释在赏析之前，补一点下边距，别让赏析段贴住注释末行 */
.notes{margin:10px 0 18px}
/* 活动单元的小节标题（14pt 原题「一…/二…/三…」） */
p.subh{font:600 16px/1.85 "Songti SC",serif;color:#2a2f36;margin:26px 0 10px;text-indent:0}
p.subh:first-child{margin-top:0}
/* 「活动提示」是教材的 13pt 小标签，压在节内正文之上，别和正文同级 */
p.aphint{font:600 13px/1.6 "Microsoft YaHei",sans-serif;color:#8a6d3b;letter-spacing:.5px;
 margin:18px 0 6px;text-indent:0}
/* 表格 / 结构图：按坐标裁的教材原图（WebP），显示宽度按原宽 pt×1.62 封顶 */
figure.fig{margin:20px 0 26px;text-align:center}
figure.fig img{display:inline-block;max-width:100%;height:auto}
"""


def write_base_css() -> None:
    SEC.mkdir(parents=True, exist_ok=True)
    BASE_CSS.write_text(CSS + BASE_EXTRA, encoding="utf-8", newline="\n")
    print("样式 → %s（%.1f KB）" % (BASE_CSS.relative_to(ROOT),
                                   BASE_CSS.stat().st_size / 1024))


def unit_page(book: dict, unit: dict) -> str:
    """一单元一页：单元名 + 本单元逐课（链到课页）+ 单元任务 + 上下单元。

    高中语文是「一课一页」，单元页只做入口与目录，不复制正文——点课名才进正文页。
    """
    code = book["code"]
    n = UNIT_NUM[unit["no"]]
    a, b = unit_span(book, unit)
    rows = []
    for l in unit["lessons"]:
        key = "%s-%d-%d" % (code, n, l["no"])
        name = " · ".join(p["title"] for p in l["pieces"])
        start = min(p["page"] for p in l["pieces"])
        inner = ('<span class="no">%d</span><span class="tt">%s</span><span class="pg">p%d</span>'
                 '<i class="ss">自读</i>' % (l["no"], esc(name), start)
                 if l["pieces"][0]["self"] else
                 '<span class="no">%d</span><span class="tt">%s</span><span class="pg">p%d</span>'
                 % (l["no"], esc(name), start))
        if page_path(code, "%s.html" % key).exists():
            rows.append('<a class="uv-item" href="%s.html">%s<i class="go">↗</i></a>' % (key, inner))
        else:
            rows.append('<div class="uv-item off" title="本课尚未生成">%s</div>' % inner)
    tkey = "%s-u%s-task" % (code, n)
    if page_path(code, tkey + ".html").exists():
        rows.append('<a class="uv-item task" href="%s.html"><span class="no">任务</span>'
                    '<span class="tt">单元学习任务</span><span class="pg"></span>'
                    '<i class="go">↗</i></a>' % tkey)
    nav = ['<a href="%s-unit.html">← 整册单元</a>' % code]
    if page_path(code, "u%d.html" % (n - 1)).exists():
        nav.append('<a href="u%d.html">← 第%s单元</a>'
                   % (n - 1, next((u["no"] for u in book["units"]
                                   if UNIT_NUM.get(u["no"]) == n - 1), "")))
    nxt = next((u for u in book["units"] if UNIT_NUM.get(u["no"]) == n + 1), None)
    if nxt and page_path(code, "u%d.html" % (n + 1)).exists():
        nav.append('<a class="sp" href="u%d.html">第%s单元 →</a>' % (n + 1, nxt["no"]))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(head)s · 高中语文 %(label)s</title>
<link rel="stylesheet" href="../_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../../chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><a class="crumb" href="%(code)s-unit.html">整册单元</a>
<div class="right">%(head)s</div></div></div>
<div class="wrap"><nav class="toc"></nav><article>
<h1 class="sec"><span class="num">%(head)s</span>%(theme)s</h1>
<div class="sec-meta">%(label)s · 教材 第 %(a)d–%(b)d 页 · %(nl)d 课</div>
<p class="uv-head">这一单元按课排；课名点进去是正文页（篇名、正文、页底注释、学习提示）。</p>
%(rows)s
<div class="uv-nav">%(nav)s</div>
<footer class="pilot">页码为教材印刷页码；结构与课文页均由 PDF 自动抽取，插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(
        head=("第%s单元" % esc(unit["no"])), theme=esc(unit["theme"] or ""), label=esc(book["label"]),
        code=code, a=a, b=b, nl=len(unit["lessons"]), rows="".join(rows), nav="".join(nav))
    dst = page_path(code, "u%d.html" % n)
    dst.write_text(page, encoding="utf-8")
    return dst.name


def bridge_page(book: dict) -> str:
    """册桥：一册的单元卡（阅读单元 + 诵读/整本书/活动单元），点卡进单元页。"""
    code = book["code"]
    cards = []
    for u in book["units"]:
        n = UNIT_NUM.get(u["no"])
        kind = u["kind"]
        if kind == "reading":
            link = "u%d.html" % n
            # 卡片首行与标题不重复：有单元主题时首行「第X单元」+ 主题；没主题时首行写「阅读单元」
            if u["theme"]:
                no, title = "第%s单元" % u["no"], u["theme"]
            else:
                no, title = "阅读单元", "第%s单元" % u["no"]
            a, b = unit_span(book, u)
            meta = "%d 课 · 教材 p%d–%d" % (len(u["lessons"]), a, b)
        else:
            ekey = {"recital": RECITAL_KEY, "whole": WHOLE_KEY,
                    "activity": ACTIVITY_KEY}.get(kind)
            fname = extras_key(code, u, ekey) if ekey else ""
            link = fname
            title = u.get("theme") or {"recital": "古诗词诵读", "whole": "整本书阅读",
                                       "activity": "活动单元"}.get(kind, "")
            no = {"recital": "诵读", "whole": "整本书", "activity": "活动"}.get(kind, "")
            items = u.get("items") or []
            n_it = len(items) - (1 if kind in ("whole", "activity") else 0)
            meta = ("%d %s" % (n_it, "节" if kind == ACTIVITY_KEY else "篇")
                    + " · 整单元一页")
        ok = bool(link) and page_path(code, link).exists()
        cards.append(
            '<a class="uu%s" href="%s">'
            '<span class="no">%s</span><span class="tt">%s</span>'
            '<span class="mt">%s</span><span class="go">%s</span></a>'
            % ("" if ok else " off", link if ok else "#",
               esc(no), esc(title), esc(meta),
               "打开单元页 ↗" if ok else "尚未生成"))
    n_read = sum(1 for u in book["units"] if u["kind"] == "reading")
    n_less = sum(len(u["lessons"]) for u in book["units"] if u["kind"] == "reading")
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(label)s · 高中语文 人教版</title>
<link rel="stylesheet" href="../_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../../chn-index.html">高中语文</a></b><span>人教版 · 五册</span>
<div class="right">%(label)s</div></div></div>
<div class="wrap"><nav class="toc"></nav><article>
<h1 class="sec">%(label)s<em>　整册</em></h1>
<div class="sec-meta">%(n_read)d 个阅读单元 · %(n_less)d 课 · 教材 %(pc)d 页</div>
<p>先按单元进（单元页列本单元所有课），也可以直接点课；每课一页：篇名、作者、正文、页底注释、学习提示。</p>
<div class="bridge-grid">%(cards)s</div>
<div class="uv-nav"><a href="../../chn-index.html">← 五册总目录</a>
<a class="sp" href="%(first)s">从第 1 课进 →</a></div>
<footer class="pilot">页码为教材印刷页码；结构与课文页均由 PDF 自动抽取，插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(
        label=esc(book["label"]), n_read=n_read, n_less=n_less,
        pc=book.get("page_count") or "", cards="".join(cards),
        first="%s-1-1.html" % code if page_path(code, "%s-1-1.html" % code).exists() else "#")
    dst = page_path(code, "%s-unit.html" % code)
    dst.write_text(page, encoding="utf-8")
    return dst.name


TASK_HEAD_RE = re.compile(r"(?=(?:[一二三四五六七八九十]、|[\d]{1,2}\.))")
CJK_GAP = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")


def task_paras(text: str) -> list[str]:
    """单元学习任务按「一、二、三」大项与「1. 2.」小条断开，一项一段。

    PDF 抽出来是一整段流水（12pt 行逐行拼接），直接排会糊成一大坨；这里只按
    行首标记切，不改一个字。「一□」里的 □ 是落款序号后的顿号缺字，补成「一、」。
    大项序号有时紧跟在上一句句末标点后面（「…写一则读书札记。二、"把故事讲好"…」），
    所以先按「句末标点 + 序号」插一个换行，再统一切。
    """
    out = []
    # \x01标题\x01 是 chn_layout 标出来的单元末尾写作小标题，先摘出来单独成段，
    # 否则它会被并进上一句（「…创作一篇小小说。学写小小说小小说，又称…」）
    for seg in re.split(r"(\x01[^\x01]*\x01)", text):
        if not seg.strip():
            continue
        if seg.startswith("\x01") and seg.endswith("\x01"):
            out.append('<p class="taskp taskh sub">%s</p>' % esc(seg.strip("\x01")))
            continue
        seg = seg.replace("\n", "")
        seg = re.sub(r"([一二三四五六七八九十])\u25a1", r"\1、", seg)
        # 序号后的顿号常缺字（「二"把故事讲好"」），补顿号再断
        seg = re.sub(r"([。！？])([一二三四五六七八九十])(?=[“\"《])", "\\1\n\\2、", seg)
        seg = re.sub(r"([。！？])[\s\u3000]*([一二三四五六七八九十]、)", "\\1\n\\2", seg)
        seg = CJK_GAP.sub("", seg)
        for blk in TASK_HEAD_RE.split(seg):
            for line in blk.split("\n"):
                line = line.strip()
                if not line:
                    continue
                cls = "taskp taski" if re.match(r"\d{1,2}\.", line) else "taskp"
                if re.match(r"[一二三四五六七八九十]、", line):
                    cls = "taskp taskh"
                out.append('<p class="%s">%s</p>' % (cls, inline(line)))
    return out


def unit_task_page(book: dict, unit: dict, last_info: dict) -> str:
    """单元学习任务（选择性必修叫「单元研习任务」）独立出一页。

    它印在每个单元最后一课的末尾，14pt 标题、12pt 正文；以前整段尾巴只认第一个标题，
    任务的标题被当成普通行丢掉，正文混进了「学习提示」框。单独一页才看得出这是单元任务。
    """
    task = last_info.get("unit_task") or {}
    if not task.get("text"):
        return ""
    n = UNIT_NUM[unit["no"]]
    key = "%s-u%s-task" % (book["code"], n)
    a, b = last_info["pages"]
    paras = "".join(attach_task_figs(book["code"], task_paras(task["text"]), (a, b)))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第%(cn)s单元 %(tk)s · 高中语文 人教版 %(label)s</title>
<link rel="stylesheet" href="../_base.css"></head><body>
<div class="topbar"><div class="in"><b><a href="../../chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><a class="crumb" href="u%(uu)d.html">第%(cn)s单元</a>
<div class="right">第%(cn)s单元 %(tk)s</div></div></div>
<div class="wrap"><nav class="toc">%(toc)s</nav><article>
<h1 class="sec">第%(cn)s单元 · %(tk)s<em>%(theme)s</em></h1>
<div class="sec-meta">%(label)s · 课文止于第 %(b)d 页，%(tk)s排在它后面</div>
<p class="taskp note">课文页只放课文；这页只放%(tk)s，可对着课文页逐条做。</p>
%(paras)s
<footer class="pilot">内容由教材 PDF 文本层抽取；插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(
        label=book["label"], cn=esc(unit["no"]), uu=n, tk=task["title"],
        theme=esc(unit["theme"] or ""),
        toc=toc_html(book, unit, key + ".html"), a=a, b=b, paras=paras)
    dst = page_path(book["code"], "%s.html" % key)
    page = lazy_imgs(page)
    dst.write_text(page, encoding="utf-8")
    return key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="", help="只建一册；不给就五册全建（build_all.py 就走这一条）")
    ap.add_argument("--all", action="store_true", help="显式五册全建，建完再出 chn-index.html")
    ap.add_argument("--units", default="")
    ap.add_argument("--lessons", default="", help="如 1-1,6-10")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    all_books = args.all or not args.book
    codes = BOOK_CODES if all_books else [args.book]
    if not args.list:
        write_base_css()
    total = 0
    for code in codes:
        total += build_book(args, code)
    if all_books:
        print("五册合计写出 %d 课" % total)
    if not args.list:
        audit = ROOT / "data/hs/chinese/notes_audit.json"
        audit.write_text(json.dumps({"note": "注释与正文上标记对账不平的课页台账（差额逐篇点名，供人对着教材原页核）",
                                     "lessons": AUDIT}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        print("差额台账 → %s（%d 课）" % (audit, len(AUDIT)))


def build_book(args, code: str) -> int:
    book = json.loads((DATA / ("%s.json" % code)).read_text(encoding="utf-8"))
    global BOOK_DOC, PAGE_OFF
    BOOK_DOC = CL.open_book(ROOT / book["pdf"])
    PAGE_OFF = CL.page_offset(BOOK_DOC)
    print("%s %s | 页偏移 %d" % (book["code"], book["label"], PAGE_OFF))

    want_units = {UNIT_NUM[x.strip()] for x in args.units.split(",") if x.strip()} \
        if args.units else None
    want = set()
    if args.lessons:
        for part in args.lessons.split(","):
            u, k = part.split("-")
            want.add((UNIT_NUM[u], int(k)))
    if not want and not want_units:
        plan_book(book)

    built = []
    for u in book["units"]:
        if u["kind"] != "reading":
            ekey = {"recital": RECITAL_KEY, "whole": WHOLE_KEY, "activity": ACTIVITY_KEY}.get(u["kind"])
            if ekey and not args.list:
                n0 = UNIT_NUM.get(u["no"]) if u["no"] != "诵" else None
                if want_units and (n0 is None or n0 not in want_units):
                    continue
                info = build_unit_extras(book, u, ekey)
                if info:
                    built.append(info)
            continue
        n = UNIT_NUM[u["no"]]
        if want_units and n not in want_units:
            continue
        last_info = None
        for l in u["lessons"]:
            if want and (n, l["no"]) not in want:
                continue
            if args.list:
                print("  第%s单元 第%d课 %s  p%d  %s" %
                      (u["no"], l["no"], " · ".join(p["title"] for p in l["pieces"]),
                       min(p["page"] for p in l["pieces"]),
                       "自读" if l["pieces"][0]["self"] else ""))
                continue
            key = "%s-%d-%d" % (book["code"], n, l["no"])
            BUILT[key] = key
            info = build_lesson(book, u, l)
            if info:
                built.append(info)
                last_info = info
                flag = "（对账不平）" if info["unbalanced"] else ""
                print("  %-22s p%d-%d  %d 篇  %d 注%s"
                      % (info["key"], info["pages"][0], info["pages"][1],
                         info["pieces"], info["notes"], flag))
        # 单元学习任务挂在「本单元最后一课」的尾巴上，单独出一页，
        # 顺手在最后一课页脚挂一条入口（不然它只藏在一课的尾巴里）。
        if last_info and last_info.get("unit_task"):
            tkey = unit_task_page(book, u, last_info)
            if tkey and last_info["path"].exists():
                html = last_info["path"].read_text(encoding="utf-8")
                html = html.replace('<footer class="pilot">',
                                    '<p class="tasklink">本单元%s → <a href="%s.html">独立一页</a></p>'
                                    '<footer class="pilot">' % (last_info["unit_task"]["title"], tkey), 1)
                last_info["path"].write_text(html, encoding="utf-8")

    if not args.list and built:
        # 单元页与册桥要等本册课页都落盘后再出：单元页按课页存在性给链接，
        # 册桥按单元页存在性给「打开单元页」。
        n_units = 0
        for u in book["units"]:
            if u["kind"] == "reading" and UNIT_NUM.get(u["no"]) is not None:
                unit_page(book, u)
                n_units += 1
        bridge_page(book)
        index_page(book, built)
        print("写出 %d 页 + 单元页 %d + 册桥 1 → %s"
              % (len(built), n_units, sec_dir(book["code"]).relative_to(ROOT)))
    return len(built)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import chn_layout as CL
    main()
