# -*- coding: utf-8 -*-
"""首页 output/web/index.html 上的语文字数，从 data/derived 重算后回写。

首页不是生成的（没有模板），那两排数字是人手敲进去的，抽一次新数据就会漂。
这里只认两个有确证口径的数：会认字 = 12 册 stats.read_char_unique 之和，
会写字 = write_char_unique 之和。其余数字（课目、知识点、数学、英语）不动，
但会读出来跟页面上写的比一遍，对不上就报警，交给人判断，不擅自改。

跑法：python scripts/refresh_home_stats.py [--check]
  --check  只比对不写回（给提交前用）
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
HOME = ROOT / "output" / "web" / "index.html"


def sum_chn():
    r = w = p = l = n = 0
    for d in sorted(DER.glob("chn-g*")):
        f = d / "knowledge_index.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text(encoding="utf-8")).get("stats", {})
        r += s.get("read_char_unique") or 0
        w += s.get("write_char_unique") or 0
        p += s.get("points") or 0
        l += s.get("lessons") or 0
        n += 1
    return {"books": n, "read": r, "write": w, "points": p, "lessons": l}


def shown(html, label):
    m = re.search(r"<b>(\d+)</b>%s" % re.escape(label), html)
    return int(m.group(1)) if m else None


def main():
    check_only = "--check" in sys.argv
    html = HOME.read_text(encoding="utf-8")
    s = sum_chn()

    pairs = [("会认字", s["read"]), ("会写字", s["write"])]
    lines = []
    for label, want in pairs:
        got = shown(html, label)
        lines.append("  %s 页面 %s → 应为 %d" % (label, got, want))
        if not check_only and got != want:
            html = re.sub(r"(<b>)\d+(</b>%s)" % re.escape(label),
                          lambda m: "%s%d%s" % (m.group(1), want, m.group(2)), html)

    # 不动、但要对得上的几项
    for label, want in [("课目", s["lessons"]), ("知识点", s["points"]),
                        ("</span>\n      </div>\n      <div class=\"flag\">12 册全部打通", None)]:
        if want is None:
            continue
        got = shown(html, label)
        if got != want:
            print("! %s 页面 %s ≠ 数据 %d（这一项本脚本不改，请人工确认口径）"
                  % (label, got, want))

    print("语文 %d 册：会认 %d · 会写 %d · 课 %d · 知识点 %d"
          % (s["books"], s["read"], s["write"], s["lessons"], s["points"]))
    print("\n".join(lines))

    if check_only:
        print("（--check：未写回）")
        return
    if html != HOME.read_text(encoding="utf-8"):
        HOME.write_text(html, encoding="utf-8")
        print("已写回 %s" % HOME)
    else:
        print("页面已经是最新的，没动")


if __name__ == "__main__":
    main()
