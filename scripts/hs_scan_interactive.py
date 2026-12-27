# -*- coding: utf-8 -*-
"""扫全册节页，找「教材原文要求交互/观察动态过程」的栏目框，供 B 类（可动图）选点。

判据（D-510）：
  P0 —— 教材明示操作动词（拖动 / 绕…转动 / 翻折 / 展开 / 还原 / 旋转得到 / 滑动），
        不做交互就完成不了这个教学活动；
  P1 —— 要求观察「变化趋势 / 随着…的变化 / 改变某参数」，静态图只能给一个瞬间；
  其余（观察静态图形的位置关系）静态图够用，不列。

用法：python scripts/hs_scan_interactive.py [--json out.json]
"""
import glob
import io
import json
import os
import re
import sys

ROOT = r"E:\GitHub\EduAtlas_JiaoYuXingTu\output\web\hs\math"   # D-630：数学收在 hs/math/

P0 = ["拖动", "沿曲线", "绕着", "绕它", "翻折", "展开图", "还原为", "转动",
      "旋转得到", "移动点", "滑动"]
P1 = ["变化趋势", "的变化", "变化时", "随着", "逐渐", "越来越大", "越来越小",
      "任意角", "任意取", "改变", "增大", "减小", "观察它们", "动态"]


def plain(h):
    h = re.sub(r"<[^>]+>", "", h)
    h = h.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    return re.sub(r"\s+", " ", h).strip()


def boxes(html):
    """切出 [(kind, tag, inner)]。按 <div> 配平，不能正则一次吃掉（框里还套着 figure/div）。"""
    out = []
    for m in re.finditer(r'<div class="box ([a-z ]+)"><div class="tag">([^<]*)</div>', html):
        start = m.end()
        depth, i = 1, start
        while i < len(html) and depth > 0:
            o, c = html.find("<div", i), html.find("</div>", i)
            if c < 0:
                break
            if 0 <= o < c:
                depth += 1
                i = o + 4
            else:
                depth -= 1
                i = c + 6
        out.append((m.group(1), m.group(2), html[start:i - 6]))
    return out


def scan():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "math-a-*", "math-a-*.html"))):
        html = io.open(p, encoding="utf-8", errors="ignore").read()
        page = os.path.basename(p).replace("math-a-", "").replace(".html", "")
        figs = re.findall(r'src="(?:\.\./)*img/([^"]+)"', html)
        for kind, tag, inner in boxes(html):
            if tag not in ("探究", "观察", "思考"):
                continue
            t = plain(inner)
            if len(t) < 15:
                continue
            kw0 = [k for k in P0 if k in t]
            kw1 = [k for k in P1 if k in t]
            if kw0:
                lv = "P0"
            elif kw1:
                lv = "P1"
            else:
                continue
            rows.append({"page": page, "tag": tag, "level": lv,
                         "kw": kw0 + kw1, "text": t[:240],
                         "box_has_img": "<img" in inner, "page_figs": len(figs)})
    return rows


if __name__ == "__main__":
    rows = scan()
    p0 = [r for r in rows if r["level"] == "P0"]
    p1 = [r for r in rows if r["level"] == "P1"]
    print("P0 %d 条 / P1 %d 条" % (len(p0), len(p1)))
    for r in p0 + p1:
        print("%-14s [%s] %s img=%s  %s" % (r["page"], r["tag"], r["level"],
                                            r["box_has_img"], r["text"][:80]))
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        io.open(out, "w", encoding="utf-8").write(
            json.dumps(rows, ensure_ascii=False, indent=1))
        print("->", out)
