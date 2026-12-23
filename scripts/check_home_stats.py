# -*- coding: utf-8 -*-
"""校验 output/web/index.html 上的语文字数还跟得上数据。

首页是 scripts/build_shelf.py 生成的：改完 12 册数据必须重跑它，页面才会更新。
这里只做比对，不写文件——值对不上就说明「忘了重跑构建」，报错退出。

口径：会认 / 会写 = 12 册按字去重（同一字在多册出现只算一次，见 build_shelf.chn_chars），
**不是**把每册 stats.read_char_unique 相加——那会把跨册重复的字重复计一遍（约 241 / 221）。

跑法：python scripts/check_home_stats.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_shelf import (  # noqa: E402
    BIO_BOOKS, BOOKS, CHN_J_BOOKS, EN_BOOK_NAME, EN_JUNIOR, HIST_BOOKS, JHS_BOOKS,
    MATH_BOOK_NAME, chn_chars)

HOME = ROOT / "output" / "web" / "index.html"


def shown(html, label):
    m = re.search(r"<b>(\d+)</b>%s" % re.escape(label), html)
    return int(m.group(1)) if m else None


def main():
    if not HOME.exists():
        print("! 还没有 %s，先跑 python scripts/build_shelf.py" % HOME)
        return 1
    html = HOME.read_text(encoding="utf-8")
    want = chn_chars()
    bad = []
    for label, key in (("会认字", "read"), ("会写字", "write")):
        got = shown(html, label)
        if got != want[key]:
            bad.append("%s 页面 %s ≠ 数据 %d" % (label, got, want[key]))
    print("12 册按字去重：会认 %d · 会写 %d" % (want["read"], want["write"]))
    # 科目数 / 册数也跟着数据走：每加一科或几册，这里会先报出来，不靠人记
    n_books = (len(BOOKS) + len(MATH_BOOK_NAME) + len(EN_BOOK_NAME) + len(JHS_BOOKS) + 5
               + len(BIO_BOOKS) + len(CHN_J_BOOKS) + len(EN_JUNIOR) + len(HIST_BOOKS))
    n_subj = sum(1 for s in ("chn", "math", "en", "phy", "chem", "bio", "hist")
                 if (ROOT / "data" / "derived" / s).is_dir())
    m = re.search(r"<div class=\"stat\"><b>(\d+)</b><span>科目</span>", html)
    if m and int(m.group(1)) != n_subj:
        bad.append("科目 页面 %s ≠ 数据 %d（语数英物化历，有科目录才算）" % (m.group(1), n_subj))
    m = re.search(r"<div class=\"stat\"><b>(\d+)</b><span>册</span>", html)
    if m and int(m.group(1)) != n_books:
        bad.append("册数 页面 %s ≠ 数据 %d" % (m.group(1), n_books))
    # 搜一搜页头的「N 册一起找」是硬编码的，加册最容易漏改这一处
    search = ROOT / "output" / "web" / "search.html"
    if search.exists():
        st = search.read_text(encoding="utf-8")
        m = re.search(r"搜一搜 <span>(\d+) 册一起找", st)
        if m and int(m.group(1)) != n_books:
            bad.append("搜一搜 页面 %s 册 ≠ 数据 %d" % (m.group(1), n_books))
    if bad:
        print("! " + "；".join(bad))
        print("  首页是生成的，跑一次 python scripts/build_shelf.py")
        return 1
    print("首页与数据一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
