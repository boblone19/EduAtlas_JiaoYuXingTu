# -*- coding: utf-8 -*-
"""生成 output/web/math-grid.html（零 JS 热力矩阵，冷纸风，与数学结构页同一套色）。"""
import json, os, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, *p)

CSS = """
:root{--paper:#f6f6f8;--paper-2:#f0f1f4;--card:#fff;--ink:#1b1b1f;--muted:#8a8a92;
--line:#e4e5e9;--brand:#1e63b0;--brand-soft:#eaf2fb;--brand-line:#c9dcf2;--brand-deep:#0a4f92;
--radius:8px;--radius-sm:6px;--shadow:0 1px 3px rgba(0,0,0,.05);--page-max:1240px;
--font:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",system-ui,-apple-system,"Segoe UI",sans-serif;
--kai:"Songti SC","Source Han Serif SC",SimSun,serif}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.7 var(--font)}
.wrap{max-width:var(--page-max);margin:0 auto;padding:34px 26px 60px}
.crumb{font-size:12px;color:var(--muted);margin-bottom:14px}
.crumb a{color:var(--brand);text-decoration:none}
h1{font-size:26px;margin:0 0 6px;letter-spacing:.5px}
.sub{color:var(--muted);font-size:13px;margin-bottom:22px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:18px 18px 8px;margin-bottom:18px}
.card h2{font-size:16px;margin:0 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line-soft)}
.grid{width:100%;table-layout:fixed;border-collapse:separate;border-spacing:3px;margin-bottom:8px}
.grid th{font-weight:400;font-size:11.5px;color:var(--muted);padding:2px 0}
.grid th.dom{width:22%;text-align:left;padding-left:2px;color:var(--ink);font-size:12.5px}
.grid td.cell{border-radius:var(--radius-sm);text-align:center;padding:7px 2px;line-height:1.25;border:1px solid transparent}
.grid td.cell .it{font-size:15px;font-weight:600;color:var(--brand-deep)}
.grid td.cell .me{font-size:10.5px;color:var(--muted);display:block}
.grid td.cell.gap{border:1px dashed #d8cfe0;background:#faf8fb}
.grid td.cell.gap .it{color:#9b7ab0}
.grid td.cell.zero .me{color:#b4544b;font-weight:600}
.legend{display:flex;gap:14px;align-items:center;font-size:11.5px;color:var(--muted);flex-wrap:wrap;margin:6px 0 10px}
.legend .sw{display:inline-flex;gap:3px}
.legend .b{width:16px;height:10px;border-radius:2px;background:var(--brand)}
.legend .b1{opacity:.14}.legend .b2{opacity:.3}.legend .b3{opacity:.5}.legend .b4{opacity:.72}.legend .b5{opacity:.95}
.tag{display:inline-block;font-size:10.5px;padding:0 5px;border-radius:4px;border:1px solid var(--brand-line);color:var(--brand-deep);background:var(--brand-soft);margin-left:6px}
ol.points{margin:2px 0 14px;padding-left:20px}
ol.points li{margin-bottom:7px}
ol.points b{color:var(--brand-deep);font-weight:600}
.note{font-size:12px;color:var(--muted);line-height:1.75}
.note p{margin:0 0 6px}
footer{margin-top:26px;font-size:11.5px;color:var(--muted);border-top:1px solid var(--line);padding-top:12px}
@media print{body{background:#fff}.card{box-shadow:none;break-inside:avoid}.wrap{padding:0}}
"""

B = ["3–5", "6–7", "8–9", "10–11", "12–13", "14–15", "16–18"]


def tint(n):
    if n == 0:
        return "b1"
    if n <= 8:
        return "b2"
    if n <= 20:
        return "b3"
    if n <= 35:
        return "b4"
    return "b5"


def main():
    g = json.load(open(D("data", "derived", "math", "sys_grid.json"), encoding="utf-8"))
    tot_it = sum(c["it_pass"] for r in g["cells"] for c in r["cells"])
    tot_me = sum(c["me_sec"] for r in g["cells"] for c in r["cells"])

    rows = []
    for r in g["cells"]:
        cells = []
        for c in r["cells"]:
            cls = "cell " + ("gap " if c["it_pass"] == 0 and c["me_sec"] == 0 else "") + ("zero " if c["me_sec"] == 0 else "")
            cells.append('<td class="%s" style="background:rgba(30,99,176,%.2f)">'
                         '<span class="it">%d</span><span class="me">%d 节</span></td>'
                         % (cls, [0.05, 0.12, 0.22, 0.34, 0.5][[0, 8, 20, 35, 999].index(
                             next(x for x in [0, 8, 20, 35, 999] if c["it_pass"] <= x))] if c["it_pass"] else 0.0,
                            c["it_pass"], c["me_sec"]))
        rows.append('<tr><th class="dom">%s<span class="tag">%s</span></th>%s</tr>'
                    % (r["cn"], r["domain"], "".join(cells)))

    # 空格清单
    gaps = [x for x in g["gaps"] if x["kind"] == "it-only"]
    gap_txt = "；".join("%s %s" % (x["cn"], x["band"]) for x in gaps)

    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>人教数学 · 12 域 × 7 年龄带网格诊断</title>
<style>%s</style></head><body><div class="wrap">
<div class="crumb"><a href="index.html">EduAtlas</a> ／ <a href="math-taxonomy.html">数学结构总图</a> ／ 网格诊断</div>
<h1>人教数学 · 网格诊断</h1>
<div class="sub">12 域 × 7 年龄带；它侧 %d 条主题经过（跨带计），我方 %d 节（去重后）。深色＝它要求密，红字＝我方该带无节。</div>

<div class="card">
<h2>矩阵</h2>
<div class="legend"><span>它侧经过条数（大字）／我方节数（小字）</span>
<span class="sw"><i class="b b1"></i><i class="b b2"></i><i class="b b3"></i><i class="b b4"></i><i class="b b5"></i></span>
<span>稀 → 密</span><span>▢ 两边都空</span><span style="color:#b4544b">红字＝我方空</span></div>
<table class="grid"><tr><th class="dom">域 ＼ 年龄带</th>%s</tr>%s</table>
<div class="note"><p>读法：两个数不同量纲，只判「有没有」与「够不够厚」，不比大小；跨带经过会重复计数。</p></div>
</div>

<div class="card">
<h2>五条最硬的事</h2>
<ol class="points">
<li><b>概率只有一节课。</b>小学全部概率＝五上「可能性」一个单元（p98–103，2 节）；它侧从 6 岁铺到 18 岁，41 条经过。用分数表示概率、独立与相依、对立事件三处为 none。</li>
<li><b>比例在 12–15 岁断裂。</b>六下比例 17 节全压在 10–11 带，初中 12–13 带 0 节；2024 版还把六上「比」整单元删掉。它侧这一带仍有 16 条经过。</li>
<li><b>高中微积分只到导数。</b>定积分、原函数、微积分基本定理、级数、微分方程 6 条 none；g2b 13 节全在数列与导数应用。</li>
<li><b>高中线代整块缺。</b>矩阵、行列式、线性变换 3 条 none；向量只到坐标运算与解立体几何。</li>
<li><b>整数除法断头。</b>2024 版删「除数是两位数的除法」，除法上限是除数一位数；两位数除法与算法表达两条 none。</li>
</ol>
<div class="note"><p>它侧要求、我方全空的格：%s。</p></div>
</div>

<div class="card">
<h2>口径</h2>
<div class="note">
<p>它侧＝Marble 12 域主题（K-9 514 + 高中 104），按 ageRangeStart 落带；我方＝人教 116 单元节数（章级判域，一章归一主域）＋高中 113 节判域表（book→grade 约定 grade+5）。</p>
<p>三处不硬凑：概率初中落点借湘教版（标 B 级）、低年级「数的认识＋加减」合章（标的表示域偏低，标 C 级）、高中 113 节跨域重复（96 归属）。</p>
</div>
</div>

<footer>数据 data/derived/math/sys_grid.json ｜ 文档 docs/renjiao-math-diagnosis.md ｜ 脚本 scripts/build_math_grid.py</footer>
</div></body></html>""" % (CSS, tot_it, tot_me, "".join('<th>%s</th>' % b for b in B), "".join(rows), gap_txt)

    p = D("output", "web", "math-grid.html")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print("写出", p, len(page.encode("utf-8")), "字节")


if __name__ == "__main__":
    main()
