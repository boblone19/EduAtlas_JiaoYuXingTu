# -*- coding: utf-8 -*-
"""Marble 条目英文名 → 中文译名（D-772 补记五）。

数据源：data/marble_name_zh.json（手写源，674 条＝池内 506 ＋ 高中扩展层 168，两边不重叠）。
覆盖页的两个渲染器共用这一份：build_marble_coverage.py 的 rows_html()、marble_hs_view.py 的
rows_table()——英文名下面多一行中文小字。查不到就地抛错，不让页面悄悄漏译。
"""
from html import escape

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "marble_name_zh.json")

_ZH = None


def table():
    global _ZH
    if _ZH is None:
        _ZH = json.load(io.open(SRC, encoding="utf-8"))["zh"]
    return _ZH


def zh(name):
    return table().get(name, "")


def zh_line(name):
    """单元格里英文下面那行中文；缺译名直接报错。"""
    t = table().get(name)
    if not t:
        raise KeyError("marble_name_zh.json 缺译名：%r" % name)
    return '<i class="zh">%s</i>' % escape(t)


def audit(names):
    """构建期末尾核对：这次页面用到的每个英文名都得有中文。"""
    miss = sorted(set(n for n in names if table().get(n) is None))
    if miss:
        raise KeyError("marble_name_zh.json 缺 %d 条译名：%s"
                       % (len(miss), "、".join(miss[:8])))
    return len(table())
