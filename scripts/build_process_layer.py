# -*- coding: utf-8 -*-
"""过程能力层（process layer）：把「教材每课都在做的动作」从 PDF 里数出来

为什么要单独一层：第二层判完 12 域发现，数学思维域教材覆盖 96% 但概念化只有 24%。
差的 36 条不是知识点，是「怎么做数学」——读懂题意、说思路、检验、举反例、找规律、
动手摆一摆。这些动作在教材里是固定栏目与固定句式，天天出现，但一条都进不了「一个概念
一个知识点」的概念层（D-126 已决定不往概念层里塞）。

所以这里另建一层，口径：
- 只认教材原文的固定句式，逐册逐页数出现次数，不手写、不补写。
- 每条过程能力 = 一组固定句式的并集，次数是该组句式命中页数之和。
- 同时记录分布到几册（覆盖册数），单册独有的是年级特色，全册都有的才是通用能力。
- 与 Marble Mathematical Thinking 的对应关系单独一列，只为说明「24% 去哪了」，
  不改判定表、不算覆盖率。

产出：data/derived/process_layer.json、docs/process-layer.md、output/web/process.html
"""
import glob
import json
import os
import re
import sys

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw_material", "elementary-school", "mathematics")
BOOKS = [
    ("一年级上册", 1, "a"), ("一年级下册", 1, "b"),
    ("二年级上册", 2, "a"), ("二年级下册", 2, "b"),
    ("三年级上册", 3, "a"), ("三年级下册", 3, "b"),
    ("四年级上册", 4, "a"), ("四年级下册", 4, "b"),
    ("五年级上册", 5, "a"), ("五年级下册", 5, "b"),
    ("六年级上册", 6, "a"), ("六年级下册", 6, "b"),
]
OFF = 4  # 印刷页 + 4 = PDF 索引（12 册已验证）

# 过程能力：key -> (名称, 说明, [固定句式], [对应 Marble 条目名])
LAYERS = [
    ("P1", "读懂题意", "把情境转成「已知什么、要求什么」", ["知道了什么", "要解决什么问题", "阅读与理解"],
     ["Making Sense of Problems", "Real-World to Maths Connections"]),
    ("P2", "计划与选策略", "先想怎么算，再动手；在几种办法里挑一种", ["怎样解答", "分析与解答", "怎样计算"],
     ["Choosing the right strategy", "Choosing mathematical tools", "Choosing Maths Tools"]),
    ("P3", "检验与反思", "算完回头查一遍，说清哪一步容易错", ["解答正确吗", "回顾与反思", "检验一下", "验算"],
     []),
    ("P4", "说清思路", "用自己的话说「我是怎么想的」，并说明理由", ["怎样想的", "为什么", "说一说你的想法"],
     ["Explaining Mathematical Reasoning", "Justifying mathematical reasoning",
      "Justifying mathematical reasoning (age 8+)", "Constructing mathematical arguments",
      "Precise Maths Communication"]),
    ("P5", "动手与画图", "摆一摆、画一画、涂一涂，把关系变成看得见的东西", ["摆一摆", "画一画", "涂一涂", "画图"],
     ["Using objects to model real problems", "Hands-On Problem Solving", "Connecting Representations"]),
    ("P6", "估一估", "不算出精确值也能判断大概是多少、够不够", ["估一估", "估算", "大约"],
     []),
    ("P7", "找简便", "同一个结果，找更省事的那条路", ["简便"],
     ["Using Mathematical Structure"]),
    ("P8", "发现规律", "从几个例子里看出共同点，再往下推", ["你发现了什么", "规律", "类推", "照样子"],
     ["Spotting mathematical patterns", "Generalising Patterns", "Shape patterns",
      "Shape patterns (age 7+)", "Extending Table Patterns"]),
    ("P9", "提出问题", "学完一个情境，自己再编一道题", ["提出数学问题", "提出其他数学问题", "你还能提出"],
     ["Formulating mathematical problems"]),
    ("P10", "举例与说理", "举一个例子证明，或者举一个反例推翻", ["举例", "举个例子", "举一反三"],
     ["Reasoning with Equivalences", "Mathematical Precision"]),
    ("P11", "合作与交流", "和同伴说、听别人说、把话说到别人听懂", ["小组合作", "互相交流", "和同伴说一说", "同桌"],
     ["Early Maths Vocabulary", "Precise Maths Vocabulary", "Advanced Maths Vocabulary"]),
    ("P12", "整理与结构化", "把一单元学到的连成网，自己画知识结构图", ["知识结构图", "成长小档案", "本单元结束了", "你还有什么"],
     ["Understanding fractions", "Understanding fractions (age 7+)", "Understanding fractions (age 8+)",
      "Understanding fractions (age 9+)", "Understanding fractions (age 10+)"]),
]


def scan():
    """返回 [(句子, {册: 命中页数}), ...] 与每册页数"""
    pages = {}
    texts = {}
    for name, g, s in BOOKS:
        cands = sorted(glob.glob(os.path.join(RAW, "*数学_%s.pdf" % name)),
                       key=lambda p: (not os.path.basename(p).startswith("人教版"), p))
        if not cands:
            raise SystemExit("找不到 *数学_%s.pdf（看 raw_material/elementary-school/mathematics）" % name)
        d = pymupdf.open(cands[0])
        texts[name] = [d[i].get_text().replace("\n", "") for i in range(d.page_count)]
        pages[name] = d.page_count
    return texts, pages


def main():
    texts, pages = scan()
    result = []
    for key, name, desc, pats, marble in LAYERS:
        per_book = {}
        first = None
        total = 0
        for bk, _, _ in BOOKS:
            n = 0
            for i, t in enumerate(texts[bk]):
                if any(p in t for p in pats):
                    n += 1
                    if first is None:
                        first = (bk, i + 1 - OFF)
            per_book[bk] = n
            total += n
        result.append({
            "key": key, "name": name, "desc": desc, "patterns": pats,
            "pages": per_book, "total": total,
            "books": sum(1 for v in per_book.values() if v > 0),
            "first": {"book": first[0], "page": first[1]} if first else None,
            "marble": marble,
        })

    out = {
        "version": 1,
        "note": ("过程能力层：从 12 册数学 PDF 逐页数固定句式得到，不是手写归纳。"
                 "次数 = 命中页数；books = 命中的册数（12 册里）。"
                 "只说明「教材天天在练什么」，不改判定表、不算入覆盖率。"),
        "books": [{"name": b, "grade": g, "semester": s, "pages": pages[b]} for b, g, s in BOOKS],
        "layers": result,
    }
    P = os.path.join(ROOT, "data", "derived", "process_layer.json")
    json.dump(out, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.stdout.write("写出 %s\n" % P)
    for r in result:
        sys.stdout.write("%-4s %-10s 命中 %4d 页 / %2d 册  %s\n"
                         % (r["key"], r["name"], r["total"], r["books"],
                            "、".join(str(v) for v in r["pages"].values())))

    # ---------- md ----------
    L = []
    L.append("# 过程能力层：教材天天在练、但进不了概念层的那些动作\n")
    L.append("第二层判完 12 域后有一处对不上：**数学思维域教材覆盖 96%，概念化只有 24%**。"
             "差的 36 条不是知识点，是「怎么做数学」——读懂题意、说思路、检验、找规律、提出问题。"
             "这些动作在教材里是固定栏目与固定句式，几乎每课都出现，但一条都进不了"
             "「一个概念一个知识点」的概念层。\n")
    L.append("这一层不手写、不补写：**只数教材原文的固定句式**，逐册逐页统计命中页数。"
             "次数 = 命中页数；册数 = 12 册里命中的册数（单册独有是年级特色，12 册都有才是通用能力）。\n")
    L.append("## 十二条过程能力\n")
    L.append("| 编号 | 名称 | 命中页数 | 覆盖册数 | 固定句式（教材原文） | 对应 Marble 条目 |")
    L.append("|---|---|---:|---:|---|---|")
    for r in result:
        L.append("| %s | %s | %d | %d/12 | %s | %s |" % (
            r["key"], r["name"], r["total"], r["books"],
            "、".join("「%s」" % p for p in r["patterns"]),
            "；".join(r["marble"]) if r["marble"] else "—（Marble 没有对应条目）"))
    L.append("")
    L.append("## 逐册分布\n")
    head = "| 过程能力 | " + " | ".join(b for b, _, _ in BOOKS) + " |"
    L.append(head)
    L.append("|---|" + "---:|" * len(BOOKS))
    for r in result:
        L.append("| %s %s | %s |" % (r["key"], r["name"],
                                     " | ".join(str(r["pages"][b]) for b, _, _ in BOOKS)))
    L.append("")
    L.append("## 怎么用这一层\n")
    L.append("- **判「教材没教」之前先看这里**。例如「找规律」在代数域判了形有，"
             "p8 显示「你发现了什么 / 规律」在 12 册里出现 %d 页——教材不是没教，是没写成概念。"
             % next(r["total"] for r in result if r["key"] == "P8"))
    L.append("- **「提出问题」是教材的固定收尾动作**（p9 共 %d 页），Marble 只有一条 "
             "`Formulating mathematical problems` 对应——这是我方比 Marble 密的地方。"
             % next(r["total"] for r in result if r["key"] == "P9"))
    L.append("- **P3 检验与反思、P6 估一估、P11 合作与交流没有 Marble 对应条目**。"
             "不是 Marble 漏了，是它把这三件事放进了别的域（检验在加减域、估在测量域）；"
             "从「数学思维」这个角度看，我方教材在这三件事上比 Marble 的域划分更连贯。")
    L.append("- **P12 整理与结构化**（知识结构图、成长小档案）对应到 Marble 的 5 条 "
             "`Understanding fractions` 是错位的：Marble 用「反复回到分数」表达结构，"
             "人教版用「每单元一张结构图」表达结构。同一件事，两种做法。")
    P2 = os.path.join(ROOT, "docs", "process-layer.md")
    open(P2, "w", encoding="utf-8").write("\n".join(L) + "\n")
    sys.stdout.write("写出 %s\n" % P2)

    # ---------- html ----------
    css = open(os.path.join(ROOT, "web", "templates", "tokens.css"), encoding="utf-8").read()
    mx = max(r["total"] for r in result) or 1
    rows = []
    for r in result:
        w = max(2.0, 100.0 * r["total"] / mx)
        mp = ("；".join(r["marble"])) if r["marble"] else "—"
        rows.append(
            '<tr><td class="k">%s</td><td class="nm">%s<div class="d">%s</div>'
            '<div class="pt">%s</div></td>'
            '<td class="bar"><div class="b" style="width:%.1f%%"></div>'
            '<span class="v">%d 页</span></td>'
            '<td class="bk">%d/12</td><td class="mp">%s</td></tr>'
            % (r["key"], r["name"], r["desc"], "·".join(r["patterns"]), w, r["total"],
               r["books"], mp))
    grid = []
    for b, _, _ in BOOKS:
        cells = "".join('<i style="opacity:%.2f"></i>' % min(1.0, r["pages"][b] / 30.0)
                        for r in result)
        grid.append('<div class="gb"><span>%s</span>%s</div>' % (b, cells))
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>过程能力层 · 教材天天在练的动作</title><style>__CSS__
body{margin:0;background:var(--paper);color:#241f1a;font:15px/1.7 -apple-system,"Microsoft YaHei",sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:36px 28px 72px}
h1{font-size:26px;margin:0 0 6px}h2{font-size:18px;margin:38px 0 12px}
.lead{color:#6b5f52;margin:0 0 8px}.hint{font-size:13px;color:#8a7c6c;margin:10px 0 24px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
th{font-size:12px;color:#8a7c6c;text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);background:#fbf3e6}
td{padding:12px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}
tr:last-child td{border-bottom:0}
.k{font-weight:600;color:#1e63b0;width:44px}.nm{width:34%}.d{color:#8a7c6c;font-size:12.5px}
.pt{color:#a8967f;font-size:12px;margin-top:4px}
.bar{width:24%;position:relative;padding-top:22px!important}
.b{height:12px;background:linear-gradient(90deg,#1e63b0,#4a90d9);border-radius:6px;min-width:8px}
.v{position:absolute;top:2px;left:0;font-size:12px;color:#1e63b0;font-weight:600}
.bk{width:52px;color:#6b5f52;text-align:center}.mp{width:26%;color:#6b5f52;font-size:12.5px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.gb{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 10px;
display:flex;align-items:center;gap:4px;font-size:12px;color:#6b5f52}
.gb span{width:66px;flex:none}
.gb i{display:block;flex:1;height:14px;background:#1e63b0;border-radius:3px}
.foot{margin-top:36px;font-size:12px;color:#8a7c6c;border-top:1px solid var(--line);padding-top:14px}
</style></head><body><div class="wrap">
<h1>过程能力层</h1>
<p class="lead">教材天天在练、但进不了「一个概念一个知识点」的那些动作。</p>
<p class="hint">不手写、不补写：只数 12 册数学教材原文里的固定句式，逐页统计。次数 = 命中页数；册数 = 12 册里命中的册数。对应 Marble 一列只为说明「数学思维域 24% 概念化」的去处，不计入任何覆盖率。</p>
<table><tr><th>编号</th><th>能力与教材原句式</th><th>命中页数</th><th>册</th><th>对应 Marble 条目</th></tr>
__ROWS__
</table>
<h2>逐册热度</h2>
<p class="hint">每格一块砖，深浅是该册该能力的命中页数（越深越密）。</p>
<div class="grid">__GRID__</div>
<div class="foot">数据：data/derived/process_layer.json · 生成脚本：scripts/build_process_layer.py · 12 册人教版 2024 课标修订版 · 印刷页 = PDF 索引 − 4</div>
</div></body></html>""".replace("__CSS__", css).replace("__ROWS__", "\n".join(rows)).replace("__GRID__", "\n".join(grid))
    P3 = os.path.join(ROOT, "output", "web", "process.html")
    open(P3, "w", encoding="utf-8").write(html)
    sys.stdout.write("写出 %s（%d 字节）\n" % (P3, len(html.encode("utf-8"))))


if __name__ == "__main__":
    main()
