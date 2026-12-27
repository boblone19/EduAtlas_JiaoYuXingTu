"""闸门：高中数学节页的「图号」与正文引用必须对得上。

教材的规矩是「图 <节号>-<本节第几张图>」，正文里用「（图 1.3-1）」这种括注引用它。
管线里图号和图是两条路来的（图号由 _cap_line 从原页小字认，图由矢量簇裁），
一旦其中一条漏了，页面上就会出现「引用了一个不存在的图号」或者「图下没号」，
而这种漂移肉眼很难逐节盯住——1.3 就曾经只有正文引用、图下全无编号。所以设一道闸门：

  1. 图号必须从 1 开始连续编号，不跳号；
  2. 正文里每一条「图 x.y-n」引用，本节必须有同号图注；
  3. 图号不能挂错节（1.3 的页面里不许出现「图 1.2-」）。

不检查反方向（有图号但正文没引用）——教材里确实存在只在图下编号、正文不再回指的图。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_hs_pages as B  # noqa: E402

FIG = re.compile(r"图\s*(\d+\.\d+)-(\d+)")

bad = 0
fam = {}

# 预扫描：收集全册各「图 x.y-」前缀下所有页出现过的图号。9.2.2 之类的页会引用
# 前一小节页上的图（例 3 引 图 9.2-1、练习 3 引 图 9.2-2），这些引用不算漏图。
allcaps = {}
for bk in B.BOOKS:
    B.use_book(bk)
    for sec, _, _, _ in bk["sections"]:
        page = (ROOT / "output" / "web" / "hs" / "math" / ("math-a-%s" % bk["code"])
                / ("math-a-%s-%s.html" % (bk["code"], sec.replace(".", "-"))))
        if not page.exists():
            continue
        body0 = re.sub(r"<style.*?</style>", "", page.read_text(encoding="utf-8"), flags=re.S)
        head = ".".join(B._dsec(sec).split(".")[:2])
        allcaps.setdefault((bk["code"], head), set()).update(
            int(m) for m in re.findall(
                r'<p class="figcap(?: in)?"[^>]*>图\s*%s-(\d+)</p>' % re.escape(head), body0))

for bk in B.BOOKS:
    B.use_book(bk)
    for sec, _, _, _ in bk["sections"]:
        page = (ROOT / "output" / "web" / "hs" / "math" / ("math-a-%s" % bk["code"])
                / ("math-a-%s-%s.html" % (bk["code"], sec.replace(".", "-"))))
        if not page.exists():
            print("缺少页面：%s" % page.name)
            bad += 1
            continue
        html = page.read_text(encoding="utf-8")
        body = re.sub(r"<style.*?</style>", "", html, flags=re.S)
        # 图号的前缀永远只到「节」这一级：8.6 拆成 8.6.1/8.6.2/8.6.3 三页时，
        # 三页的图仍然叫「图 8.6-n」，所以比对用的号取前两段。
        figsec = ".".join(B._dsec(sec).split(".")[:2])

        # 图注是独立一行 <p class="figcap">图 x.y-n</p>，先单独取出来，再从正文里剔掉，
        # 免得把「图下的号」当成「正文的引用」——那样这条闸门就永远通过了。
        # 图注被裁进图里时页面只留一个 hidden 的图注行，`[^>]*` 让它们也算数。
        caps = [int(m) for m in re.findall(
            r'<p class="figcap(?: in)?"[^>]*>图\s*%s-(\d+)</p>' % re.escape(figsec), body)]
        text = re.sub(r"<[^>]+>", "", re.sub(r'<p class="figcap(?: in)?"[^>]*>.*?</p>', "", body,
                                             flags=re.S))
        refs = sorted({int(n) for s, n in FIG.findall(text) if s == figsec})
        other = sorted({"%s-%s" % (s, n) for s, n in FIG.findall(text) if s != figsec})

        print("%s 图号=%s 引用=%s%s" % (B._dsec(sec), caps or "无", refs or "无",
                                       "  越界=%s" % other if other else ""))
        if caps and caps != list(range(caps[0], caps[0] + len(caps))):
            print("    ✗ 图号不连续：%s" % caps)
            bad += 1
        if caps:
            # 8.6 这类长节按三级小节拆页，图号跨页连续（8.6.2 从 8.6-7 起）。
            # 只要同一图号前缀的几页合起来是 1..n 连续的，就不是漏图。
            fam.setdefault((bk["code"], figsec), []).extend(caps)
        missing = [n for n in refs if n not in caps]
        cross = [n for n in missing if n in allcaps.get((bk["code"], figsec), set())]
        if cross:
            print("    · 跨页引用（图在本册其他页）：%s" % cross)
        missing = [n for n in missing if n not in cross]
        if missing:
            print("    ✗ 正文引用了不存在的图号：%s" % missing)
            bad += 1
        if other:
            print("    ✗ 出现了别节的图号：%s" % other)
            bad += 1

for (code, figsec), nums in sorted(fam.items()):
    uni = sorted(set(nums))
    gaps = [n for n in range(1, uni[-1] + 1) if n not in set(uni)]
    if gaps:
        print("    ✗ %s 拆页后图号有空洞：缺 %s" % (figsec, gaps))
        bad += 1

print("\n图号闸门：" + ("不通过 %d 处" % bad if bad else "通过"))
sys.exit(1 if bad else 0)
