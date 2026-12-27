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

# 全角数字/句点 → ASCII（第 9 章 Type3 表格用全角数字排版，位置逐字给好，换窄字形才像原件）
FW2A = {0xFF10 + i: str(i) for i in range(10)}
FW2A[0xFF0E] = "."

# 书版字体（FZSSJW/CID）里的全角括号与逗号在 ToUnicode 里是**空格**，位置留着、字没了：
# 第 7 章 4 个「Z(…)」标注就丢成了「Z₁ 4 3」。这里按原件 origin 逐条补回（坐标实测，
# 来自 `get_text("rawdict")` 里那几个 9pt 空格 span 的 origin；顺序恒为 ( 、 , 、 ) ）。
PUNCT = {
    "f72x1.png": [(251.21, 101.68, "("), (259.60, 102.10, ","), (271.42, 101.68, ")"),
                  (321.10, 132.10, "("), (330.29, 132.52, ","), (341.31, 132.10, ")")],
    "h714.png": [(245.33, 173.50, "("), (254.59, 173.55, ","), (269.92, 173.50, ")"),
                 (242.84, 77.30, "("), (252.10, 77.38, ","), (265.20, 77.30, ")")],
    # 第 5 章小结知识结构图（p258）公式框 y=Asin(ωx+φ)：这两个字形在 PDF 里既没有
    # 可用码位也没在 trace 里留字（＋被 Times 的 3pt 垫字同 origin 顶掉，φ 整颗缺失），
    # 端口只补这两颗，字号沿用 PUNCT 的 9pt（与框内 8.7pt 视觉一致）
    "s5s1.webp": [(430.10, 173.10, "+"), (437.60, 173.10, "\u03c6")],
    # p179 图 5.1-10 的两个「Q」：原书是小尺寸内嵌位图（8×5pt），trace 里没有字形，
    # 只留了右上角的角标 1，端点按位图位置补两颗斜体 Q（与图中的 P₁/α 同为 Times-Italic）
    "s51-10.webp": [(448.30, 450.00, "Q", "i"), (469.80, 499.20, "Q", "i")],
    # p206 图 5.4-6 两处「x∈[0, 2π]」的 ∈：这颗属于 FZSSJW 而标签本体是 Times，
    # 逐字落位时按 span 字体过滤掉了（同页 s54-4/5/7 的 ∈ 都跟着落了，只这两颗漏）
    "s54-6.webp": [(339.36, 640.15, "\u2208", "", "#ec008c",),
                   (341.44, 721.00, "\u2208", "", "#00aeef")],
    # p207 图 5.4-7 同上两处（y=−cos x, x∈[0,2π] 的玫红与青两行）
    "s54-7.webp": [(294.52, 230.92, "\u2208", "", "#ec008c"),
                   (289.33, 304.44, "\u2208", "", "#00aeef")],
    # p239 图 5.6-4 的 Q₁ / Q₀：和 5.1-10 一样，Q 是原书 8×5pt 的内嵌小位图，
    # trace 里只有下标 1/0，Q 本体得按位图位置补（斜体，与 P、F、G 同族）
    "s56-4.webp": [(216.20, 690.20, "Q", "i"), (216.20, 709.40, "Q", "i")],
    # p240/p242 图 5.6-5、5.6-6 的 Q₁ 同理（Q 是灰色内嵌小位图，只剩下标 1）
    "s56-5.webp": [(226.50, 699.20, "Q", "i")],
    "s56-6.webp": [(261.70, 139.20, "Q", "i")],
    # p249 图 5.7-1（散点图）纵轴 −10/−14/−18/−22 的负号：原书这四行的「−」是独立
    # 一枚 3pt 小线段，trace 里既没有字形也没有 span，只落了数字，不补就成了正数
    "s57-sc1.webp": [(172.50, 634.56, "-"), (172.50, 647.41, "-"),
                     (172.50, 660.29, "-"), (172.50, 672.74, "-")],
    # p252 图 5.7-3 纵轴下限「−311」的负号、以及「（第 3 题）」的题号：两者在 PDF 里
    # 都是被拆到别的 span / 私用区码位，trace 里没留可还原的字形。负号原在 x=199.6，
    # 已在定位框外（旧位图也切掉了），整串左移 0.7 塞进框内，避免半个负号挂在边上
    "s57-l3.webp": [(295.30, 271.75, "3")],
    # p255 图 5.7-4 右峰的「戊」：私用区码位、GLYPH 未登记（宁缺勿错被丢掉了）
    "s57-l4.webp": [(355.00, 414.00, "\u620a")],
    # p262 复习参考题 5 第 23 题的正方形（图里那个左顶点的 Q 是内嵌小位图）
    "s5q23.webp": [(429.50, 691.50, "Q", "i")],
}

# 逐字改写：同一字体名（FZSSJW--GB1-0-GBK-EUC-H2）在不同小节里嵌的是**不同的子集**，
# gid 编号并不通用，个别字自动还原会串字（p153 图 4.5-5 的「开始」落成了「结」、「ε」
# 落成了「?」）。这几种只在这一张图里出现，不值得为它另立一整张子集表，就按最终落位坐标
# 直接改写：{(旧位图, 原 x, 原 y): (新 x, 新文本)}，坐标为 SVG 用户单位（= 旧位图像素）。
TEXT_FIX = {
    ("fig-4-5-5.webp", 416.53, 302.72): (407.53, "开始"),
    ("fig-4-5-5.webp", 407.12, 545.95): (407.12, "结束"),
    ("fig-4-5-5.webp", 411.58, 359.79): (411.58, "\u03b5"),
    ("fig-4-5-5.webp", 418.62, 485.14): (418.62, "<\u03b5"),
    # 第 5 章 p252 图 5.7-3 纵轴下限：原书是「−311」，负号被拆成 3pt 小线段丢掉了，
    # 不补就成了正数 311（比缺符号更误导）
    ("s57-l3.webp", 204.79, 244.45): (204.10, "\u2212311"),
}

# 组合标注重排：有些标签在原 PDF 里是「基串 + 若干堆叠分式 + 括号碎片」拼出来的
# （p237 五章习题图 5.5-19 的 C(cos ½(α+β)，sin ½(α+β))），逐串落位后基串被
# textLength 铺开、分式和它对不上，挤成一坨。这类整片清掉、按原样重排成一整串：
# {图名: [(清空框(SVG 用户单位), [(x, y, 文本, 字号, textLength), ...])]}
REBUILD = {
    "s55-che19.webp": [
        # 分式的横杠和 (α+β) 里的「＋」在原 PDF 里是矢量线段（不是字），清不掉也不该清，
        # 所以按原件的分段落字：两枚 1/2 叠在原有横杠上，(α / β) 避开「＋」的十字
        ((288.0, 535.0, 412.0, 561.0),
         [(291.46, 547.27, "C(cos", 9.97),
          (316.52, 541.98, "1", 9.97), (316.52, 552.50, "2", 9.97),
          (322.00, 547.27, "(\u03b1", 9.97),
          (339.50, 547.27, "\u03b2),", 9.97),
          (353.50, 547.27, "sin", 9.97),
          (367.14, 541.98, "1", 9.97), (367.14, 552.50, "2", 9.97),
          (373.00, 547.27, "(\u03b1", 9.97),
          (391.50, 547.27, "\u03b2))", 9.97)]),
    ],
}


def _rebuild(old, txt):
    """按 REBUILD 把某图某片标注整体清掉重排（见 REBUILD 注释）。"""
    rules = REBUILD.get(old)
    if not rules:
        return txt
    s = "".join(txt)
    for (rx0, ry0, rx1, ry1), adds in rules:
        def _keep(m):
            g = m.group(0)
            mm = (re.search(r'\bx="([-\d.]+)"\s+y="([-\d.]+)"', g)
                  or re.search(r'translate\(([-\d.]+),([-\d.]+)\)', g))
            if mm:
                x, y = float(mm.group(1)), float(mm.group(2))
                if rx0 <= x <= rx1 and ry0 <= y <= ry1:
                    return ""
            return g
        s = re.sub(r"<text[^>]*>[^<]*</text>", _keep, s)
        for it in adds:
            x, y, t = it[0], it[1], it[2]
            fs = it[3] if len(it) > 3 else 9.97
            tl = it[4] if len(it) > 4 else None
            s += ('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s"%s fill="#231f20">%s</text>'
                  % (x, y, fs, LAT,
                     ' textLength="%.2f" lengthAdjust="spacingAndGlyphs"' % tl if tl else "",
                     t.replace("&", "&amp;").replace("<", "&lt;")))
    return [s]


def _dedupe_deg(txt):
    """同一坐标上同时落了「c/o」与「°」时只留「°」（D-574）。

    度数符号那枚小字在 PDF 里报成字母 c，span 的字数与 trace 字形数又对不上，
    容差会把邻字体的那颗 c 也圈进 Times span，于是同一个 origin 上多出一条 c。
    """
    s = "".join(txt)
    if "°" not in s:
        return txt
    pat = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>([cCoO])</text>')
    have = set(re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>°</text>', s))
    if not have:
        return txt
    out = s
    for m in pat.finditer(s):
        if (m.group(1), m.group(2)) in have:
            out = out.replace(m.group(0), "")
    return [out]


def _textfix(old, txt):
    """按 TEXT_FIX 改写已排好的 <text>：换字、必要时换坐标与字族。"""
    s = "".join(txt)
    for (o, ox, oy), (nx, ns) in TEXT_FIX.items():
        if o != old:
            continue
        pat = re.compile(r'<text x="%.2f" y="%.2f" (?P<at>[^>]*)>[^<]*</text>' % (ox, oy))
        hit = 0
        for m in list(pat.finditer(s)):
            at = m.group("at")
            fam = CJK if "\u4e00" <= ns[0] <= "\u9fff" else LAT
            at = re.sub(r'font-family="[^"]*"', 'font-family="%s"' % fam, at)
            at = re.sub(r'textLength="[^"]*"', 'textLength="%.2f"' % (9.08 * len(ns) * 0.98), at)
            new = ('<text x="%.2f" y="%.2f" %s>%s</text>'
                   % (nx, oy, at, ns.replace("&", "&amp;").replace("<", "&lt;")))
            s = s.replace(m.group(0), new)
            hit += 1
        if not hit:
            print("  ! TEXT_FIX 没命中 %s (%.2f,%.2f)" % (o, ox, oy))
    return s


# 整张图都改成「逐字按 trace 的 origin 落字」的：这些图的文本层里 span 切得稀碎——
# 一个方框的字被拆成 2–5 个 span，有的 span 报的字数还比字形多（必修一 p40「集合间的
# 基本关系」= [合间][的][基本关系] 三段），照 span 排会既漏字又重影，逐字落才和原页一致。
CHARS_ONLY = {
    "fig-p40-107-144.webp",      # 必修一第一章小结的知识结构图
}

# 第 9 章统计图整套用的 FZSSJW/FZSYK 系列字体没有可用 ToUnicode：`get_text` 出来的中文
# 全成了私用区/埃塞俄比亚文一类的乱码，连空格都占着「月/水」这类字的位置。字形本身没坏，
# 所以改走 `get_texttrace()` 的 gid → 汉字对照表（逐字在 5× 渲染图上核对过原字形）。
GLYPH = {
    "FZSSJW--GB1-0-GBK-EUC-H2": {
        16: "/", 17: "0", 18: "1", 19: "2", 22: "5", 23: "6",
        721: "严", 727: "中", 854: "优", 1051: "全", 1346: "号", 1705: "均",
        1849: "天", 2319: "度", 3200: "染", 3489: "气", 3530: "污",
        4107: "率", 4217: "用", 4227: "电", 4679: "空", 4750: "等",
        4895: "级", 4920: "组", 5346: "良", 6039: "话", 6159: "质", 6256: "距",
        6352: "轻", 6448: "通", 6616: "重", 6618: "量", 6862: "间", 7072: "频",
        8006: "（", 8007: "）",
        755: "乙", 879: "位", 2289: "平", 2973: "数", 3109: "月", 3113: "服",
        3235: "校", 3243: "格", 3509: "水", 4119: "环", 4225: "甲", 5947: "规",
        460: "、", 1132: "分", 1261: "单", 2127: "层", 2290: "年", 2304: "序",
        2714: "抽", 2761: "指", 3014: "日", 3025: "时", 3120: "期", 3125: "本",
        3131: "机", 3240: "样", 4773: "简", 6948: "随",
        5946: "观", 5984: "计", 5996: "议", 6856: "问", 6917: "际", 7077: "题",
        101: "·",       # kW·h 的中点
        # 第 10 章概率树/流程图（8× 渲染逐个核对）：第一枚、第二枚、元件、可能结果、中奖…
        4740: "第", 695: "一", 772: "二", 3174: "枚", 5033: "罐", 1874: "奖",
        704: "不", 1339: "可", 5215: "能", 4935: "结", 1035: "元", 840: "件",
        3175: "果", 3906: "点", 700: "三", 3411: "次", 102: "×",
        # 必修一第二章小结知识结构图（p63 相等关系/不等式/一元二次方程/函数…）
        2352: "式", 4654: "程", 1126: "函",
        # 必修一 p60「解不等式流程图」方框里的中文与全角符号（逐个放大 12–14× 核对）
        1300: "原", 1233: "化", 734: "为", 720: "两", 724: "个",
        8009: "＋", 8011: "－", 8026: "＜", 8027: "＝", 8028: "＞",
        8089: "｛", 8091: "｝", 311: "≠",
        2098: "将", 2631: "成", 2382: "形", 3557: "没", 3110: "有",
        3242: "根", 2410: "得", 2635: "或",
        # p47 绿地/仓库示意图的两个标注、p62 码头与热带风暴中心
        4975: "绿", 1697: "地", 4490: "码", 1856: "头", 3927: "热", 7091: "风",
        818: "仓", 2307: "库", 2268: "带", 3090: "暴", 2423: "心",
        # 第 3 章（p81 小岛/城镇/码头、p86 生产效率与工人数、p108 单价-数量曲线）
        1762: "城", 6810: "镇", 4215: "生", 791: "产", 2957: "效",
        2234: "工", 801: "人", 841: "价",
        # 第 4 章（p119 两幅折线图的「人次/万次」「年份」；D-573）
        698: "万", 843: "份",
        # p153 图 4.5-5 二分法程序框图（输入/输出解/结束）
        1050: "入", 1123: "出", 1917: "结", 6373: "输",
        # 第 5 章（D-574）：p181 负角、p243 程序框图「步骤1..4」「正弦曲线 y=…」、
        # p248 水面、p252 y/℃、p255 丙/丁（图象上的点）、p205 x∈R
        # 4915/3100/3430 按 p243 原图逐字 8× 核对：标题「正弦曲线」四颗依次是
        # 3428=正 2362=弦 3100=曲 4915=线（先前把 4915 误登记成「弦」），3430=步
        6151: "负", 7201: "骤", 4915: "线", 7015: "面", 262: "℃",
        713: "丙", 696: "丁", 290: "∈", 3428: "正", 3100: "曲", 3430: "步",
        # 第 16 章计数原理（D-586）：手写页那批图的标注字，逐个 8× 裁样核对
        # p9 字母/数字/得到的号码、p11 挂法表、p12 「2 秒」、p13 流程图、p19 上午/下午、
        # p20 十位、p22–25「n 种」、p26–28 组合数
        2010: "字", 1154: "到", 6392: "边", 3586: "法", 1343: "右",
        8016: "秒", 4632: "种", 2005: "子", 1713: "块",
        5857: "行", 6265: "路", 701: "上", 1253: "午", 702: "下",
        6437: "选", 1249: "十",
        # 这些字在书版子集里被存成真正的空格（u=0x20），按 gid 认回来：
        # 母（字母）、挂（挂法）、左、开/束（开始/结束）、执/径（执行路径）、排（排列）
        3463: "母", 2760: "挂", 2235: "左", 2344: "开", 3148: "束",
        2672: "执", 2399: "径", 2822: "排",
        8010: "，", 8006: "（", 8007: "）",
        # 「2 种」的 2 是全角造字数字（p12 八处）
        8016: "２",
    },
    # 必修一 p121「收入/亿元」与 x/年：书版子集，gid 与 FZFSJW 那套不同，单独登记
    # （D-573 逐字 16× 放大核对；16 = "/" 仍按码位-31）
    "FZSSK--GBK1-0-GBK-EUC-H2": {
        16: "/", 1004: "亿", 1648: "元", 1682: "入", 5025: "年", 6755: "收",
    },
    "FZFSJW--GB1-0-GBK-EUC-H2": {
        460: "、", 705: "与", 727: "中", 853: "众", 869: "估", 879: "位",
        884: "体", 985: "值", 1093: "决", 1102: "准", 1132: "分", 1321: "取",
        1705: "均", 2052: "实", 2240: "差", 2251: "布", 2289: "平", 2341: "建",
        2405: "律", 2484: "总", 2714: "抽", 2806: "据", 2973: "数", 2997: "方",
        3071: "普", 3125: "本", 3165: "极", 3210: "查", 3222: "标", 3240: "样",
        3646: "测", 4107: "率", 4360: "百", 4362: "的", 4758: "策", 5946: "观",
        5947: "规", 5984: "计", 5996: "议", 6856: "问", 6917: "际", 7072: "频",
        7077: "题",
        # 第 10 章本章小结的知识结构图（同一批字样，8× 渲染逐个核对）
        6948: "随", 3131: "机", 4120: "现", 6134: "象", 8010: "，", 6031: "试",
        7182: "验", 4663: "稳", 2048: "定", 2477: "性", 3381: "模", 2738: "拟",
        3906: "点", 4679: "空", 6862: "间", 4056: "独", 4705: "立",
        1779: "基", 6159: "质", 1329: "古", 1063: "典", 1740: "型", 4779: "算",
        771: "事", 840: "件", 1058: "关", 4871: "系", 6402: "运", 3344: "概",
        2308: "应", 4217: "用", 5965: "解",
        # 第 16 章 p41 本章知识结构图「二项式定理」的「项」（D-586）
        7050: "项",
        # 必修一第一章小结的知识结构图（p40）：12 个方框逐框按框内文字对齐登记的
        6948: "随", 6967: "集", 1356: "合", 2274: "常", 6463: "逻", 6372: "辑",
        6054: "语", 1381: "含", 743: "义", 1037: "充", 5942: "要", 3150: "条",
        2425: "必", 4646: "称", 6024: "词", 2011: "存", 1690: "在", 1425: "命",
        1431: "和", 1377: "否", 1226: "包", 4401: "相", 788: "交", 2291: "并",
        5866: "补", 1148: "判", 4145: "理", 2022: "学", 1051: "全", 6618: "量",
        4750: "等",
        # 第 3 章两张知识结构图（p106 函数/函数的现实背景/幂函数、p107 映射·推广·类比·
        # 联系·特殊化·例如…），逐框按框内文字位置对齐登记
        2448: "念", 5867: "表", 4584: "示", 5184: "背", 3072: "景", 2278: "幂",
        3042: "映", 2097: "射", 2830: "推", 2297: "广", 4829: "类", 3467: "比",
        5135: "联", 4018: "特", 3444: "殊", 1141: "列", 915: "例", 1888: "如",
        1318: "反", 2091: "对", 5960: "角",
        # 第 4 章本章知识结构图（p165「函数零点与方程的解」「图象、性质」；D-573）
        6982: "零", 1679: "图",
        # 第 5 章两张本章知识结构图（p258 三角函数、p259 三角函数的应用；D-574）。
        # 这两页的 FZFSJW 子集内含大量**被 ToUnicode 报成空格**的字（意/弧/角/度…），
        # 按 gid 登记后即便走 span 分支也能补回来。逐字 10× 放大核对。
        842: "任", 1156: "制", 1683: "圆", 1359: "同", 1415: "周", 6076: "调",
        998: "偶", 1848: "大", 6058: "诱", 1053: "公", 888: "余", 966: "倍",
        1323: "变", 2579: "意", 2319: "度", 2363: "弧", 13: "，", 700: "三",
        4400: "直", 4013: "物", 3945: "然", 4237: "界", 5293: "自", 1199: "动",
        2493: "恒", 2801: "换", 2094: "导", 1865: "奇", 2362: "弦", 3108: "最",
        2101: "小", 9: "(", 10: ")", 12: "+", 30: "=", 6761: "锐",
        # 第 17 章本章知识结构图（p94「加法公式/乘法公式/贝叶斯公式/…连续型随机变量」；
        # D-587）逐字 8× 放大核对
        1195: "加", 6149: "贝", 1345: "叶", 754: "乘", 4623: "离", 6228: "超",
        1111: "几", 885: "何", 6412: "连", 4958: "续", 20: "3", 1143: "则",
        # 同页被 ToUnicode 报成**真空格**的四枚（8× 样张核对）：贝叶斯/离散/连续型/态/密
        2995: "斯", 2969: "散", 2455: "态", 2075: "密",
    },
    # 必修一 Venn 图里的「U」（全集）与「∩」不走这张表：它们按字体前缀在 _gchar 里判

    # 必修一第 3 章统计图（p68 空气质量指数、p71 气温）：方正大黑/准圆子集，数字与
    # 「℃，：，时」都报成 U+FFFD，纵轴名「某市空气质量指数」整串在表里也没登记。
    # 逐字对照原页 8–10× 渲染核对（D-572）
    "FZDHTJW--GB1-0-GBK-EUC-H": {
        17: "0", 18: "1", 19: "2", 21: "4", 22: "5", 23: "6", 25: "8", 27: ":",
        3197: "某", 2250: "市", 3489: "气", 4679: "空",
        6159: "质", 6618: "量", 2761: "指", 2973: "数",
    },
    "FZY3JW--GB1-0-GBK-EUC-H2": {
        14: "−", 17: "0", 18: "1", 19: "2", 20: "3", 21: "4", 22: "5",
        23: "6", 24: "7", 25: "8", 26: "9", 262: "℃", 3025: "时",
    },
    # 必修一第 3 章两幅折线图的轴名/图例：华文宋体子集，gid 顺序各子集不相同，
    # 只能按完整子集名分开登记（p77 王伟/张城/赵磊/班级平均分，p79 离开家的距离/时间）
    "HYa6gj-GBK-EUC-H20001f45": {
        4331: "王", 856: "伟", 2445: "张", 1808: "城",
        6583: "赵", 4839: "磊",
        4371: "班", 5196: "级", 2368: "平", 1744: "均", 1139: "分",
    },
    "HYa6gj-GBK-EUC-H20001f58": {
        4907: "离", 2427: "开", 2133: "家", 4621: "的", 6617: "距",
        3137: "时", 7265: "间",
    },
    # 选择性必修一 p99 图 2.5-5（港口/轮船示意）：同一族但另一份子集，四枚 CJK 报 U+FFFD。
    # 按 trace 坐标定序（y=664.8 左→右 3923/1344＝「港口」；y=714.9 左→右 6710/5653＝「轮船」）
    "HYa6gj-GBK-EUC-H20001963": {
        3923: "港", 1344: "口", 6710: "轮", 5653: "船",
    },
    # 选择性必修三第 7 章（第 17 章）插图里的华文宋体子集：同一族但每份子集 gid 顺序不同，
    # 只能按完整子集名分开登记。逐字 8× 渲染核对（D-587）
    # p56 图 7.1-4 收发信号：发送/接收（后两枚被 ToUnicode 报成空格）
    "HYa6gj-GBK-EUC-H20000758": {1335: "发", 6805: "送", 2934: "接", 3061: "收"},
    # p78 图 7.4-1 树状图表头「试验结果」「X 的值」（果被报成空格）
    "HYa6gj-GBK-EUC-H20000fda": {6386: "试", 7617: "验", 5238: "结", 4621: "的", 988: "值",
                                 3300: "果"},
    # p85 图例「二项分布」「超几何分布」（布被报成空格）
    "HYa6gj-GBK-EUC-H2000100f": {765: "二", 7470: "项", 1139: "分", 6588: "超",
                                 1118: "几", 883: "何", 2328: "布"},
    # p88/p89 纵轴名「频率/组距」（两份子集，gid 顺序一致）
    "HYa6gj-GBK-EUC-H20001034": {7493: "频", 4329: "率", 18: "／", 5223: "组", 6617: "距"},
    "HYa6gj-GBK-EUC-H2000103c": {7493: "频", 4329: "率", 18: "／", 5223: "组", 6617: "距"},
    # p91 图 7.5-?「X 的密度曲线 / Y 的密度曲线」（密度曲被报成空格）
    "HYa6gj-GBK-EUC-H20001069": {4621: "的", 5218: "线", 2142: "密", 2399: "度", 3221: "曲"},
    # 第 14 章 p32 图 4.3-?「分裂」二分树（两枚都报成 U+FFFD 乱码）
    "HYa6gj-GBK-EUC-H20001162": {1139: "分", 6245: "裂"},

    "FZSYK--GBK1-0-GBK-EUC-H2": {6: "%"},
    # 必修一 p45 两条数轴下的 a<b / a>b：这两枚关系符来自一份没登记过的 GBK 宋体子集，
    # 码位报成 U+FFFD，span 文本却是拉丁扩展区的 ġ/ģ，直接落字会画出乱码
    "AdobeSongStd-Light-GBK-E": {289: "<", 291: ">", 269: "(", 270: ")"},
    # 第 10 章习题图的分图编号（（1）（2））：数字是这套 SimSun 子集里的私用区字形
    "SimSun-GBK-EUC-H20000066": {708: "（", 709: "）", 20: "1", 21: "2"},
}


# 方正这两套子集（书宋 FZSSJW / 书版 FZFSJW）用的是同一套 gid 顺序：30 个共有的 gid 上零冲突，
# 所以两张表合成一张查——第 2 章小结的「式/程/函」只在书版那张里登记过，书宋那张也得认。
_FS_MERGED = dict(GLYPH["FZSSJW--GB1-0-GBK-EUC-H2"])
_FS_MERGED.update(GLYPH["FZFSJW--GB1-0-GBK-EUC-H2"])

# 同一字体名在不同册是不同子集，gid 会撞车：第 10 章 FZSSJW 的 1917 是「结」，
# 到第 16 章同一枚 gid 是「始」（流程图「开始」）。这类只能按册覆盖，不能全局改表。
_GLYPH_BOOK = {
    "16": {("FZSSJW--GB1-0-GBK-EUC-H2", 1917): "始"},
}


def _badch(c):
    o = ord(c)
    return o < 32 or o == 0xFFFD or 0x1000 <= o <= 0x1CFF or 0xE000 <= o <= 0xF8FF


def _trace_chars(page):
    """page 的字符级 trace（缓存）：[(x0,y0,x1,y1,font,gid,unicode,ox,oy), ...]。"""
    key = ("tr", page)
    if key not in _S:
        B, d, fitz = _env()
        out = []
        for tr in d[page - 1].get_texttrace():
            for ch in tr["chars"]:
                bb, org = ch[3], ch[2]
                out.append((bb[0], bb[1], bb[2], bb[3], tr["font"], ch[1], ch[0], org[0], org[1]))
        _S[key] = out
    return _S[key]


def _gchar(font, gid, u):
    """gid → 真字：先查 GLYPH 表；FZSSJW 的 ASCII 段 gid = 码位-31（ToUnicode 不可信）。"""
    # 同名字体在不同册是不同子集，gid 会撞车（第 16 章 1917 是「始」，第 10 章是「结」），
    # 这类只能按当前册覆盖
    try:
        chs = _env()[0]._CUR.get("chapters") or ()
    except Exception:                                  # 还没 use_book 的时候不查覆盖表
        chs = ()
    for book, tbl in _GLYPH_BOOK.items():
        if book in chs:
            g = tbl.get((font, gid))
            if g is not None:
                return g
    g = (GLYPH.get(font) or {}).get(gid)
    if g is not None:
        return g
    if font.startswith(("FZSSJW", "FZFSJW")):
        g = _FS_MERGED.get(gid)
        if g is not None:
            return g
    if font.startswith("FZSSJW") and 1 <= gid <= 95:
        return chr(gid + 31)
    # 必修一 Venn 图的并/交符号：同一枚「∪」字形被分在好几个华文子集里（ec6/ed7/f01…），
    # gid 恒为 292。ed7/f01 那两处的 span 是 dir=(-1,0)，rip 照原样加 rotate(180)，
    # 转过来正好是 ∩——所以这里一律登记 ∪，不能登记 ∩，否则两处 Venn 会倒过来。
    # 另有 gid 56 是「全集 U」的字形（这套子集把它的 ToUnicode 误报成 8）。
    if font.startswith("HYa6gj-GBK-EUC-H2"):
        if gid == 292:
            return "∪"
        if gid == 56:
            return "U"
        # 选择性必修一第 1 章的撇号（A′B′C′D′）：ToUnicode 报成 U+FFFD，字形是撇
        if gid == 260:
            return "\u2032"
    # 第 5 章三角函数图的 π：SymbolMT 子集把 gid1 的 ToUnicode 报成 176（°），
    # 实际字形是圆周率 pai（p176/p211/p217/p239/p244 共 9 处，逐处裁图核对过全是 π）
    if "SymbolMT" in font and gid == 1 and u == 176:
        return "\u03c0"
    c = chr(u)
    return "" if _badch(c) else c


def _hit_chars(page, bbox, n, font=None):
    """按 bbox 取 trace 字符；容差逐级放宽到刚好凑够 n 个。

    判据：字的**左沿**落在 span 框内（右边留一级容差），纵向整字落在框内。不能要求整字被包住
    —— 这类 CID 字体的字形框常比 span 框宽出半个字（「间」的框起于 span 右沿），
    那样会漏掉尾字，整段退回乱码。给了 font 时优先只认同字体的字，免得轴名末尾的
    「t」「min」把字数顶多一个。
    """
    x0, y0, x1, y1 = bbox
    for tol in (0.5, 1.5, 3.0, 6.0):
        hit = [q for q in _trace_chars(page)
               if q[0] >= x0 - tol and q[0] <= x1 + tol
               and q[1] >= y0 - tol and q[3] <= y1 + tol]
        if font:
            same = [q for q in hit if q[4] == font]
            if len(same) == n:
                hit = same
        if len(hit) == n:
            xs = [q[0] for q in hit]
            ys = [q[1] for q in hit]
            if max(xs) - min(xs) >= max(ys) - min(ys):
                hit.sort(key=lambda q: q[0])        # 横排按 x，竖排按 y
            else:
                hit.sort(key=lambda q: q[1])
            return hit
    return []


def _chars_in(page, bbox, tol=3.0):
    """bbox 里能hit到的全部字符（不卡字数），给「span 报的字数与字形数对不上」时兜底。"""
    x0, y0, x1, y1 = bbox
    hit = [q for q in _trace_chars(page)
           if q[0] >= x0 - tol and q[0] <= x1 + tol
           and q[1] >= y0 - tol and q[3] <= y1 + tol]
    xs = [q[0] for q in hit]
    ys = [q[1] for q in hit]
    if hit:
        if max(xs) - min(xs) >= max(ys) - min(ys):
            hit.sort(key=lambda q: q[0])
        else:
            hit.sort(key=lambda q: q[1])
    return hit


def _span_glyphs(page, span):
    """把 span 拆成逐字 [(字, x, y)]；字数与 trace 对不上时返回 []。

    Type3 子集字体（统计图里的表格数字）整串画出来会挤成一团——原 PDF 是逐字定位的，
    所以这类 span 必须按 trace 里每个字自己的 origin 各写一条 text。
    """
    hit = _hit_chars(page, span["bbox"], len(span["text"]), span["font"])
    if not hit:
        return []
    out = []
    for q in hit:
        ch = _gchar(q[4], q[5], q[6]).translate(FW2A)
        if ch:
            out.append((ch, q[7], q[8]))
    return out


def _span_text(page, span, skip=None):
    """把 span 里的坏码位按 gid 查回真字；返回 (新文字, 缺字说明, 用掉的字形)。

    必须在**已登记字体**上做全量替换，不能只看「坏码位」：这类字体把「月/水/度/污/染」
    这类字存成真正的空格（u+0020），只换坏码位的话这些字会静默消失。

    skip 是同一行里已被前一个 span 用掉的字形 origin 集合：_hit_chars 的容差会
    把左邻那个字也圈进来，不去重就会画出「cc＝0」「xx＞x₂」这种重影（D-571）。
    """
    t = span["text"]
    # 第 5 章三角函数图的 π：SymbolMT 子集把 gid1 的 ToUnicode 报成 U+00B0（°），
    # span 文本直接就是「°」，走不到 _gchar 的还原分支，得在入口按 gid 认回来
    # （p176/p211/p217/p239/p244 共 9 处，逐处裁图核对过全是 π）
    if "SymbolMT" in span["font"] and t.strip() == "\u00b0":
        h = _hit_chars(page, span["bbox"], 1, span["font"])
        if h and h[0][5] == 1 and h[0][6] == 176:
            t = t.replace("\u00b0", "\u03c0")
    tbl = GLYPH.get(span["font"])
    # 华文那套（必修一 Venn 的 ∪/∩/U）也不在 GLYPH 表里，但它的码位看着「正常」（Ĥ、8），
    # 不先拦住就会原样返回，所以按前缀一并走 trace 还原
    if tbl is None and not span["font"].startswith("HYa6gj-GBK-EUC-H2") \
            and not any(_badch(c) or 0x0100 <= ord(c) <= 0x024F for c in t):
        # 码位没坏的 span（Times 等的字母数字）也把字形 origin 报上去：相邻那个方正 span
        # 的容差会伸手把左边的 c 抓走，不去重就画出「c＝0」（D-571）
        # 但只能报「本 span 真正对应的那几颗」：±0.6 的框会顺手把紧邻的方正字（p60 顶部
        # 「c＞0」的 ＞）也报成已用，下一 span 就把它当重影剔掉，字直接没了。按码位顺序对上才算。
        x0, y0, x1, y1 = span["bbox"]
        boxes = [q for q in _trace_chars(page)
                 if x0 - 0.6 <= q[7] <= x1 + 0.6 and y0 - 0.6 <= q[8] <= y1 + 0.6]
        used, k = [], 0
        for q in boxes:
            if k < len(t) and isinstance(q[6], int) and q[6] == ord(t[k]):
                used.append((round(q[7], 1), round(q[8], 1)))
                k += 1
        return t, "", used, (x1 - x0)
    x0, y0, x1, y1 = span["bbox"]
    hit = _hit_chars(page, span["bbox"], len(t), span["font"])
    if not hit:
        # 有些 span 报的字数比字形数多/少（第 10 章流程图里的「随机事件」报成 4 个字符），
        # 这时不卡字数，只要求框里的字形都能还原成字（或只是排版用的空白垫字）
        alt = _chars_in(page, span["bbox"])

        def _okq(q):
            if _gchar(q[4], q[5], q[6]):
                return True
            return (isinstance(q[6], int) and q[6] < 32) \
                or (q[2] - q[0]) < 0.6 * (span.get("size") or 10)

        if 1 <= len(alt) <= len(t) + 2 and all(_okq(q) for q in alt):
            if len(alt) > len(t):
                # 多出来的那颗基本是紧邻右邻 span 的字（它的 origin 正落在本框右沿上）：
                # 不收，让它归下一个 span 自己画（p63 中间「方程」框被切成两个 span）
                trimmed = [q for q in alt if q[7] < x1 - 0.2]
                if trimmed:
                    alt = trimmed
            hit = alt
    if hit and skip:
        h2 = [q for q in hit if (round(q[7], 1), round(q[8], 1)) not in skip]
        if h2:
            hit = h2
    # 容差会把左邻那个字圈进来（「c＝0」的 span 框从 ＝ 起，却把左边 Times 的 c 也抓了），
    # 圈进来的字 origin 落在框外左侧：一律剔掉（D-571）
    left = [q for q in hit if q[7] >= x0 - 1.0]
    if left:
        hit = left
    # 一个 span 只装一种字体：凑够字数时混进来的别的字体，是容差越界抓的邻居（「，或x」的
    # 尾巴 x 其实是下一个 Times span 的），剔掉（D-571）
    same = [q for q in hit if q[4] == span["font"]]
    if same and len(same) < len(hit):
        # 容差越界抓来的邻居只会挂在两端（「，或x」的尾巴 x 归下一个 Times span）；
        # 夹在中间的异字体字是这一行里真有的（p60「计算Δ＝b²−4ac」的 Δ 在 Symbol 里），
        # 丢掉它整串就少一位、后面的字还会前移到 Δ 的位置上压着重画
        i0 = min(i for i, q in enumerate(hit) if q[4] == span["font"])
        i1 = max(i for i, q in enumerate(hit) if q[4] == span["font"])
        hit = [q for i, q in enumerate(hit) if q[4] == span["font"] or i0 <= i <= i1]
    if not hit:
        return t, "", [], 0.0
    out, miss, keep = [], [], []
    for q in hit:
        u, gid = q[6], q[5]
        g = _gchar(q[4], gid, u)
        if g:
            out.append(g)
            keep.append(q)
            continue
        if isinstance(u, int) and u < 32:
            # 码位是控制符、表里又查不到：原书这里是排版用的空白垫字（p63 知识结构图
            # 第二行行首的 gid 1，只有 4.7pt 宽），丢掉它不能连累同 span 的「方程」
            continue
        if (q[2] - q[0]) < 0.6 * (span.get("size") or 10):
            # 同上，只是这套子集把这枚垫字报成 U+FFFD、宽度只有半个字
            continue
        miss.append("%s/%d" % (q[4].split("--")[0], gid))
        out.append(chr(u))
        keep.append(q)
    used = [(round(q[7], 1), round(q[8], 1)) for q in hit]
    # 真正落下来的那几颗字所占的横向长度（首字 origin → 末字右沿）：span 框里还夹着空白垫字时，
    # 按框宽钉字距会把「方程」撑成「方　　程」（p63 知识结构图），必须按实占长度钉
    ink = (keep[-1][2] - keep[0][7]) if keep else 0.0
    return "".join(out), ("缺 %s" % ",".join(sorted(set(miss))) if miss else ""), used, ink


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


def _grads(hits):
    """找出「软渐变团」：几十条同心、同形状、颜色微差的填充叠出来的球/椭球。

    第 10 章那几张概率树图的节点球就是这么画的（没有任何剪裁路径），逐条照抄能还原，
    但一张图 500KB 起。这里把同一中心、成员 ≥12 的那些聚成一团，交给调用方合成一枚
    SVG radialGradient（外沿取最大那层、中心取最小那层的颜色）。

    返回 [(最大层 dr, 最小层 dr, 成员 id 集合)]。
    """
    grp = {}
    for dr in hits:
        if dr["type"] not in ("f", "fs") or len(dr["items"]) != 4:
            continue
        r = dr["rect"]
        key = (round((r.x0 + r.x1) / 2.0, 1), round((r.y0 + r.y1) / 2.0, 1))
        grp.setdefault(key, []).append(dr)
    out = []
    for g in grp.values():
        if len(g) < 12:
            continue
        g = sorted(g, key=lambda d: -(d["rect"].width * d["rect"].height))
        out.append((g[0], g[-1], set(id(x) for x in g)))
    return out


def _radial(dr_out, dr_in, gid):
    """把一团渐变合成 <radialGradient>：中心取最内层颜色，外沿取最外层颜色。"""
    r = dr_out["rect"]
    cx, cy = (r.x0 + r.x1) / 2.0, (r.y0 + r.y1) / 2.0
    rad = max((r.x1 - r.x0), (r.y1 - r.y0)) / 2.0
    return ('<radialGradient id="g%d" cx="%.2f" cy="%.2f" r="%.2f" '
            'gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
            '</radialGradient>'
            % (gid, cx, cy, rad, _hexc(dr_in.get("fill")), _hexc(dr_out.get("fill"))))


def rip(page, rect, pad=6, clean=False, label="", old="", nfill_max=12):
    """把旧图那一框里的矢量与文字原样转成 SVG（viewBox 与旧位图同框同尺寸）。

    `nfill_max` 是「渐变/纹理」判据的填充色种数阈值：默认 12 种判 C。第 10 章那几张
    树状图的椭球/圆点是用几百条微差色带叠出来的软渐变（同色描边一起画），没有剪裁路径，
    这种把阈值放开到 400 反而能原样还原，所以由调用方显式放宽。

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
    defs = []
    if nfill >= nfill_max:
        # 例外：同心球/椭球的软渐变（第 10 章概率树的节点）没有剪裁，能合成一枚 radialGradient。
        gs = _grads(hits)
        outer = [g[0]["rect"] for g in gs]
        for i, (dr_out, dr_in, _ids) in enumerate(gs):
            r = dr_out["rect"]
            defs.append(_radial(dr_out, dr_in, i))
            body.append('<path d="%s" fill="url(#g%d)" stroke="none"/>' % (_pth(dr_out["items"]), i))
            # 外沿那一圈同色描边（0.76pt）也一起画，边缘才不虚
            body.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f"/>'
                        % (_pth(dr_out["items"]), _hexc(dr_out.get("fill")),
                           dr_out.get("width") or 0.76))
        drop = set()
        for g in gs:
            drop |= g[2]
        keep = []
        for x in hits:
            if id(x) in drop:
                continue
            rr = x["rect"]
            if any(rr.x0 >= r.x0 - 0.6 and rr.x1 <= r.x1 + 0.6
                   and rr.y0 >= r.y0 - 0.6 and rr.y1 <= r.y1 + 0.6 for r in outer):
                continue            # 渐变团里的另一遍同色描边
            keep.append(x)
        hits = keep
        nfill = len({_hexc(x.get("fill")) for x in hits if x["type"] in ("f", "fs")})
        if nfill >= nfill_max:
            return ("C", "渐变/纹理填充（%d 种填充色）" % nfill)
    imgs = 0
    for info in pg.get_image_info():
        ib = fitz.Rect(info["bbox"])
        if ib.x1 > win.x0 and ib.x0 < win.x1 and ib.y1 > win.y0 and ib.y0 < win.y1:
            if ib.get_area() < 0.02 * win.get_area():
                continue        # 版心边上那几枚 12pt 的隐形小图（印刷标记），不是插图内容
            if ib.get_area() > 3 * win.get_area():
                continue        # 整块栏目卡底纹（必修一 p22/p23「阅读与思考」的 CMYK 背景板，
            #                     291×298 分块铺满整页）：框只压到它一角，图本身仍是纯矢量，
            #                     照它判 C 会把漂亮的 Venn 图留在位图里（D-570）
            imgs += 1
    if imgs:
        return ("C", "框内含位图 %d 张" % imgs)
    for dr in hits:
        rr = dr["rect"]
        if clean and dr["type"] in ("f", "fs") and dr.get("fill") \
                and ((min(dr["fill"]) > 0.70 and rr.get_area() > 0.5 * win.get_area())
                     or (min(dr["fill"]) > 0.55 and rr.width > 0.9 * win.width
                         and rr.height < 0.15 * win.height)):
            continue                # 与 _crop(clean=True) 等价：把整框的浅底垫白
            #                         （栏目底板常被窗切成一条窄边，也一并算底色）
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
    chars_only = old in CHARS_ONLY
    # 整个窗口共用一份「已被 span 用掉的字形」：同一行常被切成好几个 block，
    # 按行重置就挡不住跨 block 的重描（D-571）
    used_chars = set()
    # 窗口内所有 span 的框：用来判某个字形是不是已经有正常 span 在管，别再补一遍
    boxes = [fitz.Rect(s["bbox"]) for bl in pg.get_text("dict", clip=win)["blocks"]
             if bl.get("type") != 1 for ln in bl.get("lines", []) for s in ln["spans"]]
    for bl in (() if chars_only else pg.get_text("dict", clip=win)["blocks"]):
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
            if pure and not re.search(r"[（）()]", line_all):
                pure = False        # 第 9 章统计图里整行数字（「9.0 13.6 14.9 …」）也是「纯」的，
            #                         但那是数据不是子图编号；没括号一律不走这条分支
            if pure and len(re.sub(r"[\s\ue000-\uf8ff]", "", line_all)) > 6:
                pure = False        # 子图编号最多「（1）（2）」六字，再长是数据行
            if pure and re.search(r"[0-9０-９]", line_all):
                # 「(5)」「（1）」并不都是 PK748 造字：必修一 Venn 图旁的元素个数 (5)(3)(9)
                # 就是货真价实的 10pt 数字，框高与字形等高。只有框被撑大一倍多才走换算，
                # 否则按普通 span 原样落字（D-570）
                _lb = [s["bbox"] for s in seen]
                _bx = fitz.Rect(min(b[0] for b in _lb), min(b[1] for b in _lb),
                                max(b[2] for b in _lb), max(b[3] for b in _lb))
                _qq = _chars_in(page, _bx)
                _bbh = max([q[3] - q[1] for q in _qq], default=0.0)
                if _qq and _bbh >= 0.7 * max(1e-6, _bx.y1 - _bx.y0):
                    pure = False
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
            # 「30°」的度数符号是从宋体里提出来的一枚小字，ToUnicode 报成 c。
            # 带标签的也一并认（p193 的「α=210c」「γ=-660c」「β=-150c」），前缀只允许短标签
            deg_tail = bool(re.fullmatch(
                r"[^\d０-９\n]{0,4}[−\-－]?[\d０-９][\d０-９．.\-−－]*\s*[cCoO]",
                line_all.strip(), flags=re.S))
            for sp in ln2["spans"]:
                t, _miss, _used, _ink = _span_text(page, sp, used_chars)
                used_chars.update(_used)
                if _miss:
                    print("   缺字 %s: %s %r" % (old, _miss, t))
                if not t.strip():
                    # 有些字（第 9 章「优」这类类目标签）span 一个字符都没报，只有 trace 里有字形。
                    # 但同一颗字常被另一个正常 span 也管着，那种情况补了就成重影，先剔掉。
                    bx0, by0, bx1, by1 = sp["bbox"]
                    self_b = fitz.Rect(sp["bbox"])
                    qs = [q for q in _trace_chars(page)
                          if bx0 - 1.5 <= q[0] <= bx1 + 1.5
                          and q[1] >= by0 - 1.5 and q[3] <= by1 + 1.5
                          and not any(r != self_b and r.x0 - 1.8 <= q[7] <= r.x1 + 1.8
                                      and r.y0 - 1.8 <= q[8] <= r.y1 + 1.8
                                      for r in boxes)]
                    if 0 < len(qs) <= 4:
                        qs.sort(key=lambda q: (round(q[1], 0), q[0]))
                        t = "".join(_gchar(q[4], q[5], q[6]) for q in qs)
                        # 只补纯汉字（类目名、轴名）。表格里的数字各有一份正常 span，
                        # 这里再补一遍就是同位置重描，会显得发糊。
                        if t.strip() and all("\u4e00" <= ch <= "\u9fff" for ch in t):
                            print("   补字 %s: %r" % (old, t))
                        else:
                            t = ""
                if not t.strip():
                    continue
                fs = sp["size"]
                # 本册的 Type3 子集字体（PK748 系列、E-XX9 系列）bbox 是实际的 2.7 倍，
                # 报出来的 size 也就跟着虚高：9pt 的表格数字报成 24.5。除以 2.7 折回真字号。
                type3 = ("PK748" in sp["font"]
                         or bool(re.match(r"^[A-Z]-[A-Z0-9]{2,}", sp["font"]))
                         # 「（第 3 题）」这类小标签走的是 FZSSK-GBK1-0 子集，字号同样虚高
                         or sp["font"].startswith("FZSSK-GBK1"))
                if type3:
                    fs = fs / 2.7
                if fs > 14:
                    dropped.append(t)       # 大号字除了（１）那种编号，都是旁边正文的碎片
                    continue
                # 框只切进半个字的情况（上/下行的正文碎片）：跨度只与窗口搭一点边就别收
                sx0, sy0, sx1, sy1 = sp["bbox"]
                sw, sh = max(1e-6, sx1 - sx0), max(1e-6, sy1 - sy0)
                ovx = max(0.0, min(sx1, win.x1) - max(sx0, win.x0)) / sw
                ovy = max(0.0, min(sy1, win.y1) - max(sy0, win.y0)) / sh
                # 轴名这类贴着下沿的标签会被窗口压掉一两成的字高，横向整整齐齐、纵向过中线就收
                if ovx * ovy < 0.7 and not (ovx >= 0.9 and ovy >= 0.5):
                    dropped.append(t)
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
                if any(_badch(ch) for ch in t):
                    dropped.append(t)       # 还查不回来的乱码（多半是没登记 gid）：宁缺勿错
                    continue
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
                # 分图编号的全角括号（Type3 造字，报成 7.4pt 一枚）：宋体的全角括号带两侧字边，
                # 原书是窄括号，换 Times 半角更贴近原件（位置本来就逐字给好）（D-570）
                if t in ("\uff08", "\uff09") and fs < 9:
                    t = "(" if t == "\uff08" else ")"
                # 全角数字/句点折成 ASCII：Type3 表格里「９．０」的齿宽和 Times 的窄数字差一截，
                # 位置本来就逐字给好了，换成窄字形反而与原书一致
                if not cn and any("\uff10" <= ch <= "\uff19" or ch == "\uff0e" for ch in t):
                    t = t.translate(FW2A)
                # 换成 ASCII 括号/逗号的那种，要用 Times 那套才和原书一致
                fam = CJK if (cn or ("SS" in sp["font"] and not t.isascii())) else LAT
                bold = ("Bold" in sp["font"] or sp["font"].endswith("-B") or "PS-B" in sp["font"])
                # 本册数学字母：向量/点用小写粗斜体（a、b），标量用直立粗体（F、N、P）
                ital = ("Italic" in sp["font"] or (bold and len(t) == 1 and t.islower())
                        or (len(t) == 1 and "\u03b1" <= t <= "\u03c9"))
                # 汉字整串（轴名、图例、类目标签）按原 bbox 宽度钉死字距：换字库后字宽略胖，
                # 不钉的话右邻的「t」「min」会被顶开、和图例叠在一起
                vert = fam == CJK and (sp["bbox"][3] - sp["bbox"][1]) > 1.6 * fs
                # 一行里夹了别的字体的符号时（p60「计算Δ＝」的 Δ 在 Symbol 里，＝ 的 origin 被
                # 推到 Δ 后面），整串按平均字距画会把差值摊到每个字缝上，看着像「计 算＝Δ」。
                # 这种字距不等的 span 改成逐字按真 origin 写。
                uneven = False
                if not type3 and not vert and 2 <= len(t) <= 24:
                    gl = _span_glyphs(page, sp)
                    if len(gl) == len(t):
                        gs = [gl[i + 1][1] - gl[i][1] for i in range(len(gl) - 1)]
                        uneven = (max(gs) - min(gs)) > 0.6
                tlen = ""
                if fam == CJK and len(t) >= 2 and not type3 and not vert:
                    bw = sp["bbox"][2] - sp["bbox"][0]
                    if _ink > 1:
                        bw = min(bw, _ink)      # 框里夹了空白垫字时按实际字占的长度钉（p63「方程」）
                    bw = min(bw, win.x1 - sp["origin"][0] - 0.5)   # 别让末字被图片右沿切掉
                    # 报出来的框只有一个字宽却装着两个字的（元件 A 的「元件」），钉死会把两字挤成一坨
                    if bw > 2 and bw >= 0.75 * len(t) * fs:
                        # 框比字宽（行里夹了别的字体的符号，p60「计算Δ＝b²−4ac」的 Δ）：只撑字距、
                        # 不放大字形，这样 ＝ 仍落在它本来的 origin 上，不会前移压住 Δ
                        adj = "spacing" if bw > len(t) * fs else "spacingAndGlyphs"
                        tlen = ' textLength="%.2f" lengthAdjust="%s"' % (bw, adj)
                # 「（           ）」这种拿空格撑开的下划线括号：空格的实际字宽比原书窄一截，
                # 也得按框宽钉死，否则两端括号会挤到一起。只能用 spacing 撑间距，
                # spacingAndGlyphs 会把两枚括号本身也拉成箭头
                if not tlen and not type3 and t.count(" ") >= 3:
                    bw = min(sp["bbox"][2] - sp["bbox"][0], win.x1 - sp["origin"][0] - 0.5)
                    if bw > 2:
                        tlen = ' textLength="%.2f" lengthAdjust="spacing"' % bw
                # 分图编号「（1）」：全角括号在 Times 里缺字，退回中文字库后比原书宽一截，
                # 按原框宽收回来（只压间距，括号本身不拉伸）（D-570）
                if not tlen and not type3 and re.fullmatch(r"[\s()（）0-9]{1,8}", t):
                    bw = sp["bbox"][2] - sp["bbox"][0]
                    if bw > 2:
                        tlen = ' textLength="%.2f" lengthAdjust="spacing"' % bw
                # 「（第 3 题）」的 第/题 走 FZSSK-GBK1-0 子集，报出的字号只有实际的一半，
                # 落下来的字形比原框窄一截、两字之间空出一道。按原框宽横向铺开（D-573）
                if not tlen and sp["font"].startswith("FZSSK-GBK1"):
                    bw = sp["bbox"][2] - sp["bbox"][0]
                    if bw > 2 and "\u4e00" <= t[0] <= "\u9fff":
                        tlen = ' textLength="%.2f" lengthAdjust="spacingAndGlyphs"' % bw
                # 华文那套并/交符号（∪，凡逆序排的转 180° 成 ∩）：字形比原框窄一截，
                # 按框中线居中，否则 A、B 两边一边贴字一边留空（D-570）
                txs = sp["origin"][0]
                anchor = ""
                if len(t) == 1 and (sp["font"].startswith("HYa6gj-GBK-EUC-H2")
                                    or sp["font"].startswith("AdobeSongStd")) \
                        and t != "\u2032":
                    # 撇号 A′ 不居中：它的框是从字母右肩起算的，居中会顶出一道缝
                    txs = (sx0 + sx1) / 2.0
                    anchor = ' text-anchor="middle"'
                if rot:
                    # 竖排轴名（p68「某市空气质量指数」、p107 各框竖排名）：dir 朝上时
                    # 笔迹从下往上走，而 _span_text 是按 y 升序（自上而下）拼出来的字串，
                    # 照原样落字整串会倒过来（「市某」「气空」）。朝上的竖排一律反序。
                    if abs(d[0]) < 0.2 and d[1] < 0:
                        t = t[::-1]
                    txt.append('<text transform="translate(%.2f,%.2f) rotate(%.2f)" font-size="%.2f"'
                               ' font-family="%s"%s%s%s%s fill="%s">%s</text>'
                               % (txs, sp["origin"][1], ang, fs, fam,
                                  ' font-style="italic"' if ital else "",
                                  ' font-weight="bold"' if bold else "", tlen, anchor,
                                  "#%06x" % (sp.get("color") or 0),
                                  t.replace("&", "&amp;").replace("<", "&lt;")))
                elif (type3 or vert or uneven) and len(t) > 1:
                    # Type3 子集、以及竖排的类目标签：逐字按原 origin 写。
                    # 前者整串画会挤成一团；后者（「优/良/轻度污染…」）本来就是一个字一行，
                    # 整串横排会把标签压到相邻类目上。
                    for ch, gx, gy in (_span_glyphs(page, sp) or []):
                        # 分图编号的全角括号：宋体的全角括号带着两侧字边，逐字落位会撑成
                        # 「（ 1 ）」，原书是窄括号；换 Times 的半角（位置本来就逐字给好）
                        ch = {"\uff08": "(", "\uff09": ")"}.get(ch, ch)
                        txt.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s"'
                                   ' fill="#%06x">%s</text>'
                                   % (gx, gy, fs, fam, sp.get("color") or 0,
                                      ch.replace("&", "&amp;").replace("<", "&lt;")))
                else:
                    txt.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s"%s%s%s%s fill="%s">%s</text>'
                               % (txs, sp["origin"][1], fs, fam,
                                  ' font-style="italic"' if ital else "",
                                  ' font-weight="bold"' if bold else "", tlen, anchor,
                                  "#%06x" % (sp.get("color") or 0),
                                  t.replace("&", "&amp;").replace("<", "&lt;")))
    if dropped and old:
        print("   丢弃文字 %s: %s" % (old, dropped))
    # 有些字 pymupdf 连 span 都不给（第 9 章「优」），只在 texttrace 里留下字形。
    # 只补「整个字落在窗口内、字体已登记、能还原成汉字、又没被任何 span 覆盖」的，
    # 否则会把页面边缘的正文碎片也补回来。
    covered = [] if chars_only else [fitz.Rect(s["bbox"]) for bl in pg.get_text("dict", clip=win)["blocks"]
                                    if bl.get("type") != 1
                                    for ln in bl.get("lines", []) for s in ln["spans"]]
    for tr in pg.get_texttrace():
        n3 = ("PK748" in tr["font"] or bool(re.match(r"^[A-Z]-[A-Z0-9]{2,}", tr["font"])))
        for ch in tr["chars"]:
            u, gid, org, bb = ch[0], ch[1], ch[2], ch[3]
            if len(bb) != 4 or not fitz.Rect(bb) in win:
                continue
            if any(r.contains(fitz.Point(org)) for r in covered):
                continue
            # 同一个字已经被某个 span 用掉（origin 记在 used_chars 里）就别再补一遍：
            # 框比字窄半格时 contains() 判不到，会补成「等式的性质质」（D-571）
            if (round(org[0], 1), round(org[1], 1)) in used_chars:
                continue
            g = _gchar(tr["font"], gid, u)
            if chars_only:
                if not g or not g.strip():
                    continue        # 逐字模式下空格/空白字形不落
            elif not g or not ("\u4e00" <= g <= "\u9fff"):
                continue
            fs = tr["size"] / 2.7 if n3 else tr["size"]
            fam = CJK if "\u4e00" <= g <= "\u9fff" else LAT
            # 不能复用 tx/ty：它们是整张 SVG 的根变换，被这里覆盖会把整幅图甩出画布
            bx, by = org[0], org[1]
            if g == "\u2032":
                # 撇号在原 PDF 里是华文的窄字形，换 Times 后左边缘bearing偏大，
                # 落原位会在 A 与 ′ 之间空出一道；贴回字母右肩
                bx -= 1.6
            txt.append('<text x="%.2f" y="%.2f" font-size="%.2f" font-family="%s" fill="%s">%s</text>'
                       % (bx, by, fs, fam, _hexc(tr.get("color") or (0, 0, 0)),
                          g.replace("&", "&amp;").replace("<", "&lt;")))
            print("   补字 %s: %r" % (old, g))
    for ent in PUNCT.get(old, ()):
        px, py, ch = ent[0], ent[1], ent[2]
        # 第 4 项可选 "i"：斜体（图形标签里的 Q/P 之类，原书是 Times-Italic）
        ital = ' font-style="italic"' if len(ent) > 3 and ent[3] == "i" else ""
        # 第 5 项可选颜色：补图里彩色标签上的符号时得跟标签同色（默认墨黑）
        col = ent[4] if len(ent) > 4 else "#231f20"
        txt.append('<text x="%.2f" y="%.2f" font-size="9" font-family="%s"%s fill="%s">%s</text>'
                   % (px, py, LAT, ital, col, ch))
    txt = _textfix(old, _dedupe_deg(_rebuild(old, txt)))
    # 旧位图的取样框是紧贴墨迹的，换字库后首/末字偶尔会探出框外半个字（数据表第一列的
    #「2.1」就被切掉过）。四周各留 8px 余量兜住，图宽只涨 1% 左右。
    # 带上 width/height：旧位图是 3 倍 PNG，浏览器按像素 1:1 显示；SVG 不给固有尺寸就会被
    # 撑成容器宽（必修一 1.3 的 Venn 会溢出正文栏），给了才与原位图同宽同高
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"'
           ' role="img" aria-label="%s">'
           '<rect width="%d" height="%d" fill="#fff"/>%s'
           '<g transform="translate(%.1f,%.1f) scale(3)">%s%s</g></svg>'
           % (W + 16, H + 16, W + 16, H + 16, label or old, W + 16, H + 16,
              "<defs>%s</defs>" % "".join(defs) if defs else "",
              tx + 8, ty + 8, "".join(body), "".join(txt)))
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

