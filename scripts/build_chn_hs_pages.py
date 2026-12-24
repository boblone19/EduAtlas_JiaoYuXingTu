# -*- coding: utf-8 -*-
"""高中语文课文页：一「课」一页（与教材编号、学习提示、单元学习任务对齐）。

分工
  data/hs/chinese/<code>.json   册结构（册 → 单元 → 课 → 篇，含印刷页码）由 build_chn_toc.py 生成
  chn_layout.extract_pieces     页 → 块（篇名 / 作者 / 正文 / 诗句 / 注释 / 学习提示）
  本脚本                          块 → HTML（外壳、左栏、注释双栏、学习提示框）

用法
  python -X utf8 scripts\\build_chn_hs_pages.py                  # 按 PROTO 列表出样
  python -X utf8 scripts\\build_chn_hs_pages.py --book chn-g1a --units 1,6   # 出整册某些单元
  python -X utf8 scripts\\build_chn_hs_pages.py --list            # 只列结构
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/web/hs"
DATA = ROOT / "data/hs/chinese"
CSS = (ROOT / "web/templates/chn_hs_section.css").read_text(encoding="utf-8")
SUP_RE = re.compile(r"<SUP(\d+)>")
NOTE_RE = re.compile(r"<NOTE(\d+)>")


def sup(n: int) -> str:
    circled = ("①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
               "㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿")
    ch = circled[n - 1] if 1 <= n <= len(circled) else "(%d)" % n
    return '<sup class="fm">%s</sup>' % ch


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TOKEN_RE = re.compile(r"<(SUP|NOTE)(\d+)>")


def inline(s: str) -> str:
    """把 <SUP n> / <NOTE n> 换成带圈数码；只转义正文里的尖括号，别把替换出的标签也转掉。"""
    out, last = [], 0
    for m in TOKEN_RE.finditer(s):
        out.append(esc(s[last:m.start()]))
        n = int(m.group(2))
        out.append(sup(n) if m.group(1) == "SUP"
                   else '<span class="no">%s</span>' % sup(n))
        last = m.end()
    out.append(esc(s[last:]))
    return "".join(out)


def piece_html(pc: dict, idx: int, total: int) -> str:
    out = []
    title = pc["blocks"][0]["text"]
    by = pc["blocks"][0].get("by") or ""
    head = '<h2 class="piece">' + inline(title) + "</h2>"
    out.append(head)
    if by:
        out.append('<p class="by">' + inline(by) + "</p>")
    # 正文：诗句合成一块（教材是居中的短行），散文段逐段
    verse_buf = []
    for b in pc["blocks"][1:]:
        if b["t"] == "verse":
            verse_buf.append(b["text"])
            continue
        if verse_buf:
            out.append('<div class="verse-block">' +
                       "".join('<p class="verse">%s</p>' % inline(v) for v in verse_buf) + "</div>")
            verse_buf = []
        if b["t"] == "p":
            out.append("<p>" + inline(b["text"]) + "</p>")
    if verse_buf:
        out.append('<div class="verse-block">' +
                   "".join('<p class="verse">%s</p>' % inline(v) for v in verse_buf) + "</div>")
    if pc["notes"]:
        items = "".join('<p class="it">%s</p>' % inline(n) for n in pc["notes"])
        out.append('<div class="notes"><p class="h">注　释</p><div class="cols">%s</div></div>' % items)
    return "\n".join(out)


def tail_html(pc: dict) -> str:
    tail = pc.get("tail") or ""
    if not tail:
        return ""
    title = pc.get("tail_title") or "学习提示"
    paras = "".join("<p>%s</p>" % inline(p) for p in tail.split("\n") if p.strip())
    return '<div class="tipbox"><p class="tag">%s</p>%s</div>' % (title.strip(), paras)


def label_of(unit: dict, lesson: dict) -> str:
    return "第%s单元" % unit["no"] if unit["kind"] == "reading" else unit["theme"]


def page_key(book: dict, unit: dict, lesson: dict) -> str:
    return "%s-%s-%d" % (book["code"], UNIT_NUM[unit["no"]], lesson["no"])


UNIT_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "1": 1,
            "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8}


def lesson_range(book: dict, unit: dict, lesson: dict) -> tuple[int, int]:
    """一课的印刷页码区间：本篇首页 → 下一课首页前一夜（含学习提示页）。"""
    start = min(p["page"] for p in lesson["pieces"])
    nxt = None
    u_idx = book["units"].index(unit)
    for u in book["units"][u_idx:]:
        for l in u["lessons"]:
            if l is lesson:
                continue
            if min(p["page"] for p in l["pieces"]) > start:
                nxt = min(p["page"] for p in l["pieces"])
                break
        if nxt:
            break
    # 范围一路放到「下一单元首页−1」：单元末课后面紧跟的「单元学习任务」要包进来，
    # 不然任务页既进不了课文页、也出不了独立页（选必里第 3/4 单元后面没有阅读课，
    # 早前 next-lesson 找不到就退到 start+6，正好把任务页切在外面）。
    end = (nxt - 1) if nxt else min(start + 10, book["page_count"])
    if u_idx + 1 < len(book["units"]):
        end = min(end, book["units"][u_idx + 1]["page"] - 1)
    return start, end


def build_lesson(book: dict, unit: dict, lesson: dict) -> dict:
    doc = BOOK_DOC
    off = PAGE_OFF
    a, b = lesson_range(book, unit, lesson)
    pages = [p + off for p in range(a, b + 1)]
    pieces = CL.extract_pieces(doc, pages, tag="%s u%s k%s" % (book["code"], unit["no"], lesson["no"]))
    if not pieces:
        return {}
    body = "\n".join(piece_html(pc, i, len(pieces)) for i, pc in enumerate(pieces))
    body += tail_html(pieces[-1])
    names = " · ".join(p["title"] for p in lesson["pieces"])
    key = page_key(book, unit, lesson)
    n_m = sum(pc["n_marks"] for pc in pieces)
    n_n = sum(len(pc["notes"]) for pc in pieces)
    foot = ("内容由教材 PDF 文本层抽取（行簇重组 + 上标记回填 + 页底注释两栏配对），"
            "诗句逐行保留、散文按缩进并段；插图与手迹未收录。")
    if n_m != n_n:
        foot += " 本课注释 %d 条、正文上标记 %d 处，差 %d 条，待校。" % (n_n, n_m, abs(n_n - n_m))
    residue = pieces[-1].get("note_residue", 0)
    if residue > 0:
        foot += (" 页底另有 %d 条注释没有对应上标记（多为出处注、图注），未并入本课。"
                 % residue)
    if residue < 0:
        foot += " 正文有 %d 处上标记在页底找不到注释，待校。" % (-residue)
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第%(un)s单元 %(names)s · 高中语文 人教版 %(label)s</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<span style="color:#c9c9d0">/</span><span>%(ulabel)s</span>
<div class="right">第 %(kn)d 课 %(names)s</div></div></div>
<div class="wrap">
<nav class="toc">%(toc)s</nav>
<article>
<h1 class="sec"><span class="num">%(un)s-%(kn)d</span>%(names)s</h1>
<div class="sec-meta">%(label)s · %(ulabel)s · 教材 第 %(a)d–%(b)d 页 · %(np)d 篇</div>
%(body)s
<footer class="pilot">%(foot)s</footer>
</article></div></body></html>""" % dict(
        un=unit["no"], kn=lesson["no"], names=esc(names), css=CSS, label=book["label"],
        ulabel=label_of(unit, lesson), toc=toc_html(book, unit, key), a=a, b=b,
        np=len(pieces), body=body, foot=foot)
    dst = OUT / ("%s.html" % key)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(page, encoding="utf-8")
    info = {"key": key, "path": dst, "pages": (a, b), "pieces": len(pieces),
            "marks": sum(pc["n_marks"] for pc in pieces),
            "notes": sum(len(pc["notes"]) for pc in pieces),
            "residue": pieces[-1].get("note_residue", 0),
            "unit_task": pieces[-1].get("unit_task"),
            "unbalanced": sum(pc["n_marks"] for pc in pieces) != sum(len(pc["notes"]) for pc in pieces)
            or pieces[-1].get("note_residue", 0) != 0}
    if info["unbalanced"]:
        # 差额台账：逐篇记下标记数、注释数与注释首字（标签），
        # 供人对着教材原页点名——页脚只报总数，台账要点到具体篇。
        AUDIT.append({"key": key, "book": book["code"], "unit": unit["no"], "lesson": lesson["no"],
                      "pages": [a, b], "marks": info["marks"], "notes": info["notes"],
                      "residue": info["residue"],
                      "pieces": [{"title": pc.get("title") or "",
                                  "marks": pc["n_marks"], "notes": len(pc["notes"]),
                                  "labels": [x[:3] for x in pc["notes"]]} for pc in pieces]})
    return info


AUDIT: list[dict] = []


BUILT: dict[str, str] = {}


def toc_html(book: dict, cur_unit: dict, cur_key: str) -> str:
    out = []
    for u in book["units"]:
        if u["kind"] != "reading":
            continue
        n = UNIT_NUM.get(u["no"])
        out.append('<div class="ch">第%s单元%s<em>　%d 课</em></div>'
                   % (u["no"], ("　" + u["theme"]) if u["theme"] else "", len(u["lessons"])))
        for l in u["lessons"]:
            key = "%s-%d-%d" % (book["code"], n, l["no"])
            name = " · ".join(p["title"] for p in l["pieces"])
            if key in BUILT:
                cls = ' class="on"' if key == cur_key else ""
                out.append('<a href="%s.html"%s><span class="n">%s</span>%s</a>'
                           % (key, cls, l["no"], esc(name)))
            else:
                out.append('<a class="off" title="本课尚未生成"><span class="n">%s</span>%s</a>'
                           % (l["no"], esc(name)))
    return "\n".join(out)


BOOK_CODES = ["chn-a-g1a", "chn-a-g1b", "chn-a-x1", "chn-a-x2", "chn-a-x3"]


def index_page(book: dict, built: list[dict]):
    """首页把 5 册合在一起列（每册按阅读单元逐课），只挂已生成的课页。"""
    sections, n_lesson, n_ready = [], 0, 0
    for code in BOOK_CODES:
        fp = DATA / ("%s.json" % code)
        if not fp.exists():
            continue
        b = json.loads(fp.read_text(encoding="utf-8"))
        rows = []
        for u in b["units"]:
            n = UNIT_NUM.get(u["no"])
            if u["kind"] != "reading":
                # 活动 / 整本书 / 诵读单元不出课文页，但目录里要留名与篇目，
                # 否则翻册页会以为这册只有阅读单元。
                kind = {"activity": "活动单元", "whole": "整本书阅读", "recital": "古诗词诵读"}.get(
                    u["kind"], u["kind"])
                items = u["items"]
                head = esc(u["theme"])
                if kind != u["theme"]:
                    head += " · " + kind
                if u["no"] not in ("诵",):
                    head = "%s · %s" % (esc(u["no"]), head)
                rows.append('<div class="grp">%s<em>　%d 项</em></div>' % (head, len(items)))
                for it in items:
                    rows.append('<div class="it">%s<span>p%s</span></div>'
                                % (esc(it.get("title") or it.get("name") or ""),
                                   it.get("page", "")))
                continue
            for l in u["lessons"]:
                n_lesson += 1
                key = "%s-%d-%d" % (code, n, l["no"])
                name = " · ".join(p["title"] for p in l["pieces"])
                start = min(p["page"] for p in l["pieces"])
                if (OUT / ("%s.html" % key)).exists():
                    n_ready += 1
                    rows.append('<a class="ln" href="%s.html"><span class="u">%s-%d</span>%s'
                                '<span class="p">p%d%s</span></a>'
                                % (key, u["no"], l["no"], esc(name), start,
                                   " · 自读" if l["pieces"][0]["self"] else ""))
            tkey = "%s-u%s-task" % (code, n)
            if (OUT / ("%s.html" % tkey)).exists():
                rows.append('<a class="ln task" href="%s.html"><span class="u">%s</span>%s'
                            '<span class="p">单元学习任务</span></a>'
                            % (tkey, u["no"], esc((u["theme"] or "") + " · 单元任务")))
        sections.append('<div class="bk"><h2>%s<em>　%d 课 · 已生成 %d</em></h2>%s</div>'
                        % (esc(b["label"]), sum(1 for u in b["units"] if u["kind"] == "reading"
                                                for _ in u["lessons"]),
                           sum(1 for r in rows if 'class="ln"' in r),
                           "".join(rows) or '<p class="tip">待生成</p>'))
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>高中语文 · 人教版 5 册</title>
<style>%(css)s
.bk{margin:26px 0 0}
.bk h2{font:600 20px/1.4 "Songti SC",serif;margin:0 0 10px;color:#1f2328}
.bk h2 em{font:400 13px/1.4 "Microsoft YaHei",sans-serif;color:var(--muted);font-style:normal}
a.ln{display:flex;gap:12px;align-items:baseline;padding:7px 10px;border-bottom:1px solid var(--line);
  text-decoration:none;color:#1f2328;font:400 15px/1.5 "Microsoft YaHei",sans-serif}
a.ln:hover{background:#f5f7fb}
a.ln .u{font:600 13px/1 "Microsoft YaHei",sans-serif;color:var(--blue);min-width:38px}
a.ln .p{margin-left:auto;font:400 12px/1 "Microsoft YaHei",sans-serif;color:var(--muted)}
a.ln.task{border-bottom:1px solid var(--line);background:#fbfaf7}
a.ln.task .u{color:#8a4d12;font-weight:400}
.grp{margin:16px 0 2px;font:600 13.5px/1.6 "Microsoft YaHei",sans-serif;color:#3a3a42}
.grp em,.bk h2 em{font-style:normal}
.grp em{font-weight:400;color:var(--muted)}
.it{display:flex;gap:10px;padding:4px 10px;font:400 13.5px/1.5 "Microsoft YaHei",sans-serif;
  color:#55555e;border-bottom:1px dashed #eee}
.it span{margin-left:auto;color:#a8a8b0;font-size:12px}
</style></head><body>
<div class="topbar"><div class="in"><b><a href="index.html">高中</a></b><span>人教版 · 语文 5 册</span>
<div class="right">语文 · 必修上/下 + 选择性必修上/中/下</div></div></div>
<div class="wrap"><nav class="toc"></nav><article>
<h1 class="sec">高中语文 · 人教版五册</h1>
<div class="sec-meta">5 册 · %(lessons)d 课（阅读单元）· 已生成 %(ready)d 课</div>
<p>每课一页：篇名、作者、正文、页底注释、学习提示；诗行逐行保留，散文按缩进并段。</p>
%(sections)s
<footer class="pilot">页码为教材印刷页码；结构与课文页均由 PDF 自动抽取，插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(css=CSS, lessons=n_lesson, ready=n_ready, sections="".join(sections))
    (OUT / "chn-index.html").write_text(page, encoding="utf-8")


TASK_HEAD_RE = re.compile(r"(?=(?:[一二三四五六七八九十]、|[\d]{1,2}\.))")
CJK_GAP = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")


def task_paras(text: str) -> list[str]:
    """单元学习任务按「一、二、三」大项与「1. 2.」小条断开，一项一段。

    PDF 抽出来是一整段流水（12pt 行逐行拼接），直接排会糊成一大坨；这里只按
    行首标记切，不改一个字。「一□」里的 □ 是落款序号后的顿号缺字，补成「一、」。
    大项序号有时紧跟在上一句句末标点后面（「…写一则读书札记。二、"把故事讲好"…」），
    所以先按「句末标点 + 序号」插一个换行，再统一切。
    """
    out = []
    # \x01标题\x01 是 chn_layout 标出来的单元末尾写作小标题，先摘出来单独成段，
    # 否则它会被并进上一句（「…创作一篇小小说。学写小小说小小说，又称…」）
    for seg in re.split(r"(\x01[^\x01]*\x01)", text):
        if not seg.strip():
            continue
        if seg.startswith("\x01") and seg.endswith("\x01"):
            out.append('<p class="taskp taskh sub">%s</p>' % esc(seg.strip("\x01")))
            continue
        seg = seg.replace("\n", "")
        seg = re.sub(r"([一二三四五六七八九十])\u25a1", r"\1、", seg)
        # 序号后的顿号常缺字（「二"把故事讲好"」），补顿号再断
        seg = re.sub(r"([。！？])([一二三四五六七八九十])(?=[“\"《])", "\\1\n\\2、", seg)
        seg = re.sub(r"([。！？])[\s\u3000]*([一二三四五六七八九十]、)", "\\1\n\\2", seg)
        seg = CJK_GAP.sub("", seg)
        for blk in TASK_HEAD_RE.split(seg):
            for line in blk.split("\n"):
                line = line.strip()
                if not line:
                    continue
                cls = "taskp taski" if re.match(r"\d{1,2}\.", line) else "taskp"
                if re.match(r"[一二三四五六七八九十]、", line):
                    cls = "taskp taskh"
                out.append('<p class="%s">%s</p>' % (cls, inline(line)))
    return out


def unit_task_page(book: dict, unit: dict, last_info: dict) -> str:
    """单元学习任务（选择性必修叫「单元研习任务」）独立出一页。

    它印在每个单元最后一课的末尾，14pt 标题、12pt 正文；以前整段尾巴只认第一个标题，
    任务的标题被当成普通行丢掉，正文混进了「学习提示」框。单独一页才看得出这是单元任务。
    """
    task = last_info.get("unit_task") or {}
    if not task.get("text"):
        return ""
    n = UNIT_NUM[unit["no"]]
    key = "%s-u%s-task" % (book["code"], n)
    paras = "".join(task_paras(task["text"]))
    a, b = last_info["pages"]
    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第%(cn)s单元 %(tk)s · 高中语文 人教版 %(label)s</title>
<style>%(css)s</style></head><body>
<div class="topbar"><div class="in"><b><a href="chn-index.html">高中语文</a></b><span>人教版 · %(label)s</span>
<div class="right">第%(cn)s单元 %(tk)s</div></div></div>
<div class="wrap"><nav class="toc">%(toc)s</nav><article>
<h1 class="sec">第%(cn)s单元 · %(tk)s<em>%(theme)s</em></h1>
<div class="sec-meta">%(label)s · 课文止于第 %(b)d 页，%(tk)s排在它后面</div>
<p class="taskp note">课文页只放课文；这页只放%(tk)s，可对着课文页逐条做。</p>
%(paras)s
<footer class="pilot">内容由教材 PDF 文本层抽取；插图与手迹未收录。</footer>
</article></div></body></html>""" % dict(
        css=CSS, label=book["label"], cn=esc(unit["no"]), tk=task["title"],
        theme=esc(unit["theme"] or ""),
        toc=toc_html(book, unit, key + ".html"), a=a, b=b, paras=paras)
    dst = OUT / ("%s.html" % key)
    dst.write_text(page, encoding="utf-8")
    return key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="", help="只建一册；不给就五册全建（build_all.py 就走这一条）")
    ap.add_argument("--all", action="store_true", help="显式五册全建，建完再出 chn-index.html")
    ap.add_argument("--units", default="")
    ap.add_argument("--lessons", default="", help="如 1-1,6-10")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    all_books = args.all or not args.book
    codes = BOOK_CODES if all_books else [args.book]
    total = 0
    for code in codes:
        total += build_book(args, code)
    if all_books:
        print("五册合计写出 %d 课" % total)
    if not args.list:
        audit = ROOT / "data/hs/chinese/notes_audit.json"
        audit.write_text(json.dumps({"note": "注释与正文上标记对账不平的课页台账（差额逐篇点名，供人对着教材原页核）",
                                     "lessons": AUDIT}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        print("差额台账 → %s（%d 课）" % (audit, len(AUDIT)))


def build_book(args, code: str) -> int:
    book = json.loads((DATA / ("%s.json" % code)).read_text(encoding="utf-8"))
    global BOOK_DOC, PAGE_OFF
    BOOK_DOC = CL.open_book(ROOT / book["pdf"])
    PAGE_OFF = CL.page_offset(BOOK_DOC)
    print("%s %s | 页偏移 %d" % (book["code"], book["label"], PAGE_OFF))

    want_units = {UNIT_NUM[x.strip()] for x in args.units.split(",") if x.strip()} \
        if args.units else None
    want = set()
    if args.lessons:
        for part in args.lessons.split(","):
            u, k = part.split("-")
            want.add((UNIT_NUM[u], int(k)))

    built = []
    for u in book["units"]:
        if u["kind"] != "reading":
            continue
        n = UNIT_NUM[u["no"]]
        if want_units and n not in want_units:
            continue
        last_info = None
        for l in u["lessons"]:
            if want and (n, l["no"]) not in want:
                continue
            if args.list:
                print("  第%s单元 第%d课 %s  p%d  %s" %
                      (u["no"], l["no"], " · ".join(p["title"] for p in l["pieces"]),
                       min(p["page"] for p in l["pieces"]),
                       "自读" if l["pieces"][0]["self"] else ""))
                continue
            key = "%s-%d-%d" % (book["code"], n, l["no"])
            BUILT[key] = key
            info = build_lesson(book, u, l)
            if info:
                built.append(info)
                last_info = info
                flag = "（对账不平）" if info["unbalanced"] else ""
                print("  %-22s p%d-%d  %d 篇  %d 注%s"
                      % (info["key"], info["pages"][0], info["pages"][1],
                         info["pieces"], info["notes"], flag))
        # 单元学习任务挂在「本单元最后一课」的尾巴上，单独出一页，
        # 顺手在最后一课页脚挂一条入口（不然它只藏在一课的尾巴里）。
        if last_info and last_info.get("unit_task"):
            tkey = unit_task_page(book, u, last_info)
            if tkey and last_info["path"].exists():
                html = last_info["path"].read_text(encoding="utf-8")
                html = html.replace('<footer class="pilot">',
                                    '<p class="tasklink">本单元%s → <a href="%s.html">独立一页</a></p>'
                                    '<footer class="pilot">' % (last_info["unit_task"]["title"], tkey), 1)
                last_info["path"].write_text(html, encoding="utf-8")

    if not args.list and built:
        index_page(book, built)
        print("写出 %d 页 → %s" % (len(built), OUT))
    return len(built)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import chn_layout as CL
    main()
