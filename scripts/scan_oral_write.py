# -*- coding: utf-8 -*-
"""抽一二年级语文的「口语交际」「写话」——这两种栏目教材目录里根本不列。

为什么单独一支脚本：`extract_chinese.py` 按目录页解析，而一二年级的目录只有
「课文 / 语文园地 / 快乐读书吧」，口语交际和写话只出现在正文里。二上目录两页里
「口语交际」「写话」出现 0 次，正文里却各有 4 处和 3 处——所以按目录抽必然全漏，
`gen_unit_goals.py` 也就生成不出说写类目标，`knowledge_index` 里一二年级的技能栏是空的。

怎么定标题：一二年级的栏目标题是**逐字竖排的大字**，字号和正文、拼音注音混在一起，
按字号猜必错（试过：会抓到「有」「你」「邀」这种单字）。所以标题与要点都人工核过
——把每册命中页渲染成图逐页看，抄教材原文。页码、所属单元由脚本按 PDF 页和 toc 算。

输出：data/derived/chn/<book>/oral_write.json
"""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "elementary-school" / "chinese"
DER = ROOT / "data" / "derived" / "chn"

# (PDF 页，栏目，标题，教材原文要点)
MANUAL = {
    "chn-g1a": [
        (22, "口语交际", "我说你做", ["说话时声音要洪亮，吐字要清楚", "别人说话时要认真听"]),
        (75, "口语交际", "交朋友", ["主动与他人交流", "说话的时候，看着对方的眼睛"]),
        (97, "口语交际", "用多大的声音说话",
         ["有时候要大声说话，让别人听清楚", "有时候要小声说话，不影响其他人"]),
        (108, "口语交际", "我会想办法", ["大胆说出自己的想法"]),
    ],
    "chn-g1b": [
        (18, "口语交际", "请你帮个忙",
         ["注意使用礼貌用语：请、请问、您、您好、谢谢、不客气"]),
        (41, "口语交际", "打电话", ["给别人打电话时，要说清楚自己是谁", "接电话时，要主动向对方问好"]),
        (63, "口语交际", "一起做游戏", ["主动邀请别人", "一边说，一边做动作，这样别人更容易明白"]),
        (100, "口语交际", "听故事，讲故事",
         ["听故事的时候，可以借助图画记住故事内容", "讲故事的时候，声音要大一些，让别人听清楚"]),
    ],
    "chn-g2a": [
        (18, "口语交际", "有趣的动物", ["说话前先想好要说的内容", "有不明白的地方，有礼貌地提问"]),
        (42, "口语交际", "做手工", ["按照顺序说", "注意听，记住主要信息"]),
        (57, "写话", "喜爱的玩具", ["一段话的开头要空两格，标点符号一般也要占一格"]),
        (70, "口语交际", "商量", ["用合适的语气和别人商量", "把自己的想法说清楚"]),
        (84, "写话", "学写留言条", ["留言条要写清楚是写给谁的、什么事，最后写上自己的名字和日期"]),
        (98, "写话", "看图写故事", ["先和同学说一说，再写下来，注意书写工整"]),
        (111, "口语交际", "看图讲故事",
         ["按顺序讲清楚图意", "认真听，判断别人讲的是哪幅图的内容"]),
    ],
    "chn-g2b": [
        (18, "口语交际", "用怎样的语气说话", ["说话的语气不要太生硬", "尽量使用温和的语气"]),
        (31, "写话", "我的好朋友", ["写清他是谁、长什么样子、你们经常一起做什么"]),
        (44, "口语交际", "长大以后做什么",
         ["清楚地表达想法，简单说明理由", "对感兴趣的内容多问一问"]),
        (58, "写话", "看图写故事", ["用「早上」「过了一会儿」「到了下午」「天黑了」把几幅图按时间顺序写清楚"]),
        (72, "口语交际", "图书借阅公约", ["主动发表意见", "一个人说完，另一个人再说"]),
        (86, "写话", "心中的「问号」", ["把问题写在卡片上，和小伙伴交换卡片，互相交流对问题的思考"]),
        (103, "写话", "我想养小动物", ["写清楚想养什么，写写理由，试着多写几条"]),
        (116, "口语交际", "推荐一部动画片",
         ["注意说话的速度，让别人听清楚", "认真听，了解别人讲的内容"]),
    ],
}

PDF_NAME = {"chn-g1a": "一年级上册", "chn-g1b": "一年级下册",
            "chn-g2a": "二年级上册", "chn-g2b": "二年级下册"}


def printed_page_of(page) -> int | None:
    """书上印的页码：取页面最后一行的纯数字。中途有未编号插图，页码偏移会变，不能整册套一个值。"""
    for line in reversed(page.get_text().splitlines()):
        s = line.strip()
        if re.fullmatch(r"\d{1,3}", s):
            return int(s)
    return None


def unit_of(toc: list, printed: int | None):
    if printed is None:
        return None, ""
    for u in toc:
        for e in u["lessons"]:
            if e["page"] <= printed <= (e.get("page_end") or e["page"]):
                return e["_unit_no"], u["name"]
    # 末单元的口语交际排在语文园地之后，超出了 toc 的 page_end（最后一课没有「下一课」可当边界）
    last = toc[-1]
    tail = max(e.get("page_end") or e["page"] for e in last["lessons"])
    if tail < printed <= tail + 20:
        return last["lessons"][0]["_unit_no"], last["name"] + "（排在园地之后，按末单元计）"
    return None, ""


def main() -> None:
    for book, rows in MANUAL.items():
        doc = pymupdf.open(next(RAW.glob("*%s*.pdf" % PDF_NAME[book])))
        toc = json.loads((DER / book / "toc.json").read_text(encoding="utf-8"))
        items = []
        for pdf_page, kind, title, needs in rows:
            page = doc[pdf_page - 1]
            printed = printed_page_of(page)
            uno, uname = unit_of(toc, printed)
            # 交叉核对：这一页必须真的印着栏目名，否则页码抄错了
            if kind not in page.get_text():
                raise SystemExit("%s p%d 页上没有「%s」，页码或栏目写错了" % (book, pdf_page, kind))
            items.append({
                "unit_no": uno, "unit": uname, "kind": kind, "title": title,
                "printed_page": printed, "pdf_page": pdf_page, "needs": needs,
            })

        doc_out = {
            "book_id": book,
            "source": "manual_scan",
            "note": "一二年级教材目录不列「口语交际」「写话」，这些条目从正文页人工核出；"
                    "标题与要点抄教材原文，页码与所属单元由脚本按 PDF 页和 toc 计算。",
            "items": items,
        }
        dst = DER / book / "oral_write.json"
        dst.write_text(json.dumps(doc_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        miss = [it["title"] for it in items if it["unit_no"] is None]
        print("%s %d 条 → %s%s" % (book, len(items), dst.relative_to(ROOT),
                                   ("   ⚠ 单元未定: %s" % miss) if miss else ""))
        for it in items:
            print("   %-6s p%-4s u%-2s %-14s %s" % (it["kind"], it["printed_page"], it["unit_no"],
                                                   it["title"], " / ".join(it["needs"])[:46]))


if __name__ == "__main__":
    main()
