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

from build_shelf import chn_chars  # noqa: E402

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
    if bad:
        print("! " + "；".join(bad))
        print("  首页是生成的，跑一次 python scripts/build_shelf.py")
        return 1
    print("首页与数据一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
