# -*- coding: utf-8 -*-
"""单元 → 主题的显式映射，以及册次顺序。

这份映射是 map.html、map3d.html、chains.json 三处共用的唯一来源。
不靠关键词猜：关键词会把一年级「认识球和圆柱」的「圆」错归到六年级「圆的面积」，
也会让「式与方程」的条目被「加/减/乘」抢先命中。单元名是编者定的，比我们自己切词准。
"""

UNIT_THEME = {
    "math-g1a-u1": "综合实践", "math-g1a-u2": "数的认识", "math-g1a-u3": "数的认识",
    "math-g1a-u4": "立体图形", "math-g1a-u5": "数的认识", "math-g1a-u6": "加减法",
    "math-g1a-u7": "综合实践",
    "math-g1b-u1": "平面图形", "math-g1b-u2": "加减法", "math-g1b-u3": "数的认识",
    "math-g1b-u4": "加减法", "math-g1b-u5": "加减法", "math-g1b-u6": "加减法",
    "math-g1b-u7": "常见的量", "math-g1b-u8": "综合实践",
    "math-g2a-u1": "统计", "math-g2a-u2": "乘除法", "math-g2a-u3": "乘除法",
    "math-g2a-u4": "综合实践", "math-g2a-u5": "常见的量", "math-g2a-u6": "常见的量",
    "math-g2a-u7": "乘除法", "math-g2a-u8": "综合实践",
    "math-g2b-u1": "常见的量", "math-g2b-u2": "乘除法", "math-g2b-u3": "乘除法",
    "math-g2b-u4": "数的认识", "math-g2b-u5": "加减法", "math-g2b-u6": "综合实践",
    "math-g2b-u7": "综合实践",
    "math-g3a-u1": "观察物体", "math-g3a-u2": "运算与数量关系", "math-g3a-u3": "常见的量",
    "math-g3a-u4": "常见的量", "math-g3a-u5": "乘除法", "math-g3a-u6": "综合实践",
    "math-g3a-u7": "线与角", "math-g3a-u8": "分数", "math-g3a-u9": "综合实践",
    "math-g3b-u1": "图形的运动", "math-g3b-u2": "乘除法", "math-g3b-u3": "周长",
    "math-g3b-u4": "面积", "math-g3b-u5": "统计", "math-g3b-u6": "常见的量",
    "math-g3b-u7": "小数", "math-g3b-u8": "综合实践",
    "math-g4a-u1": "数的认识", "math-g4a-u2": "数的认识", "math-g4a-u3": "线与角",
    "math-g4a-u4": "乘除法", "math-g4a-u5": "运算与数量关系", "math-g4a-u6": "平面图形",
    "math-g4a-u7": "统计", "math-g4a-u8": "综合实践", "math-g4a-u9": "综合实践",
    "math-g4b-u1": "运算与数量关系", "math-g4b-u2": "观察物体", "math-g4b-u3": "运算与数量关系",
    "math-g4b-u4": "小数", "math-g4b-u5": "平面图形", "math-g4b-u6": "小数",
    "math-g4b-u7": "图形的运动", "math-g4b-u8": "统计", "math-g4b-u9": "综合实践",
    "math-g4b-u10": "综合实践",
    "math-g5a-u1": "观察物体", "math-g5a-u2": "小数", "math-g5a-u3": "小数",
    "math-g5a-u4": "图形的运动", "math-g5a-u5": "式与方程", "math-g5a-u6": "面积",
    "math-g5a-u7": "综合实践", "math-g5a-u8": "可能性", "math-g5a-u9": "综合实践",
    "math-g5b-u1": "观察物体", "math-g5b-u2": "因数与倍数", "math-g5b-u3": "体积与容积",
    "math-g5b-u4": "综合实践", "math-g5b-u5": "分数", "math-g5b-u6": "图形的运动",
    "math-g5b-u7": "分数", "math-g5b-u8": "综合实践", "math-g5b-u9": "统计",
    "math-g5b-u10": "综合实践", "math-g5b-u11": "综合实践",
    "math-g6a-u1": "位置与方向", "math-g6a-u2": "分数", "math-g6a-u3": "分数",
    "math-g6a-u4": "数的认识", "math-g6a-u5": "圆", "math-g6a-u6": "综合实践",
    "math-g6a-u7": "百分数", "math-g6a-u8": "综合实践", "math-g6a-u9": "综合实践",
    "math-g6b-u1": "数的认识", "math-g6b-u2": "百分数", "math-g6b-u3": "百分数",
    "math-g6b-u4": "体积与容积", "math-g6b-u5": "比和比例", "math-g6b-u6": "比和比例",
    "math-g6b-u7": "综合实践",
}

# 进图的 23 个主题，按知识点条数降序；「综合实践」是活动页，不进链条
THEME_ORDER = [
    "乘除法", "数的认识", "分数", "平面图形", "小数", "观察物体", "加减法",
    "运算与数量关系", "线与角", "统计", "图形的运动", "体积与容积", "比和比例",
    "面积", "常见的量", "百分数", "周长", "因数与倍数", "圆", "式与方程",
    "位置与方向", "立体图形", "可能性",
]

# 原「图形的认识」是一个 10 单元的大口袋：一年级认球、三年级看观察物体、
# 四年级量角、五年级拆长方体全挤在一列，于是「观察物体（三）」的「前面讲过」
# 第一个竟是「三角形」。按单元名精确拆成四条，各自成链。三处共用，改一处即可。
#
# 两处必须记下的取舍：
# - math-g3a-u1「观察物体」里混着「把长方体纸盒剪开认识展开图」。一个单元只能归一条线，
#   归「观察物体」（单元名与主导内容），于是展开图这一点跟着进了观察线。
#   **代价**：五下真正讲长方体展开图时，它挂在「体积与容积」下，两边对不上。
# - math-g4a-u6「平行四边形和梯形」里「认识平行与垂直」严格说是线条的内容，
#   但整单元的主线是「平行垂直 -> 平行四边形与梯形的特征」，归「平面图形」。


LAYERS = [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (3, "a"), (3, "b"),
          (4, "a"), (4, "b"), (5, "a"), (5, "b"), (6, "a"), (6, "b")]
LAYER_LABEL = ["%d%s" % (g, "上" if s == "a" else "下") for g, s in LAYERS]


def book_of(unit_id):
    """math-g3a-u5 → math-g3a"""
    return unit_id.rsplit("-", 1)[0]


def layer_of(book_id):
    """math-g3a → 4（0 基，1上=0）"""
    return LAYERS.index((int(book_id[6]), book_id[7]))


def label_of(book_id):
    return LAYER_LABEL[layer_of(book_id)]


def theme_of(unit_id):
    return UNIT_THEME[unit_id]
