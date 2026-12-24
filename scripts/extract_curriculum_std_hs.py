# -*- coding: utf-8 -*-
"""把《普通高中数学课程标准（2017年版2020年修订）》的「内容要求」抽成结构化条目。

输入 raw_material/普通高中数学课程标准(2017年版2020年修订).*.pdf（有文本层，不用 OCR）
输出 data/derived/curriculum_std_hs.json

口径（逐条可核，不猜）：
  1. 只取「【内容要求】」到「【教学提示】/【学业要求】/下一个主题」之间的文字。
     学业要求与教学提示是对同一条的行为描述与教法建议，混进来会把一条拆成三条。
  2. 课程层按「（一）必修课程 /（二）选择性必修课程 /（三）选修课程」切；
     主题按「主题X　名称」切；单元按「１．名称」切（PDF 里那个点是私有区字符 \ue010，
     只按行首编号认，不按标点认）。
  3. 一个条目 = 一个编号块（①②③ / （１）（２） / 无编号的整段），按出现顺序取号，
     id 形如 cn-hs:M一-U01-02（必修-主题-单元-序号），不做语义猜分。
  4. 单元抬头后的引言段（「本单元的学习，可以帮助学生……」）与「内容包括：……」清单
     不是要求，不进条目；它们只用来定位后面（１）（２）小节。
  5. 选修课程（A–E 类）只登记类目与专题名：那部分是微积分、空间向量、社会调查等
     专题化内容，与 Marble（无微积分）几乎没有可比项，逐条抽会在对照表里堆一大片
     「中国有、Marble 无」，把真正的差异淹掉。要抽就单独一轮。
  6. 行重建：PDF 的 line 会把 24.7pt 的编号和 11.6pt 的正文挤进同一行，所以不用
     get_text() 的行，改按 span 的纵向中心重新聚行（tol=4pt）。

版本必须标明：2017 年版 2020 年修订，中华人民共和国教育部制定，人民教育出版社。
"""
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDF = os.path.join(ROOT, "raw_material",
                   "普通高中数学课程标准(2017年版2020年修订).20250207213419.pdf")
OUT = os.path.join(ROOT, "data", "derived", "curriculum_std_hs.json")

COURSE = re.compile(r"^（([一二三])）(必修课程|选择性必修课程|选修课程)\s*$")
THEME = re.compile(r"^主题([一二三四五六])[　 ]?(.{2,20})$")
# 「１．集合」「１\ue010概率」：编号 + 一个非汉字分隔
UNIT = re.compile(r"^([１２３４５６７８９])\s*[^０-９0-9一-龥]?\s*([一-龥].{0,30})$")
SUB = re.compile(r"^（([１２３４５６７８９])）\s*(.+?)\s*$")
CIRC = re.compile(r"^([①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳])\s*(.*)$")
MARK = re.compile(r"^【(内容要求|教学提示|学业要求)】")
NOISE = [
    re.compile(r"^普通高中数学课程标准"),
    re.compile(r"^[０-９0-9]{1,3}$"),
    re.compile(r"^续表$"),
    re.compile(r"^表[０-９0-9]"),
    re.compile(r"^［[０-９0-9]+］"),
    re.compile(r"^[!-/:-@\[-`{-~]{1,4}$"),
]
FW = str.maketrans("０１２３４５６７８９", "0123456789")
# 印刷页 47 的「（３）……的应用」小节标题在 PDF 里只剩排版游标，与书眉「微积分的
# 创立与发展」两段残字被聚成一条无意义文本，手工剔除（该小节的①在正文里也不存在，
# 课标此节只有「微积分的创立与发展」这份选学资料）。
MANUAL_DROP = {"的应用微积分的创立与发展"}
COURSE_CN = {"一": "必修", "二": "选择性必修", "三": "选修"}
TOL = 4.0


def page_lines(page):
    """按 span 纵向中心重建行，返回 (文本, 行内最大字号)。"""
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"]
                if t.strip():
                    x0, y0, x1, y1 = s["bbox"]
                    spans.append(((y0 + y1) / 2.0, x0, s["size"], t))
    spans.sort()
    groups, cur, y0 = [], [], None
    for y, x, sz, t in spans:
        if y0 is None or abs(y - y0) <= TOL:
            cur.append((x, sz, t))
            y0 = y if y0 is None else y0
        else:
            groups.append(cur)
            cur, y0 = [(x, sz, t)], y
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        g.sort()
        text = "".join(t for _, _, t in g).replace("\u3000", " ").strip()
        out.append((text, max(sz for _, sz, _ in g)))
    return out


def is_noise(s):
    return any(p.search(s) for p in NOISE)


def main():
    try:
        import pymupdf
    except ImportError:
        print("需要 pymupdf：pip install pymupdf")
        return 2
    doc = pymupdf.open(PDF)

    course = "必修"
    theme = None
    unit = None
    sub = None
    in_req = False
    lead = True          # 单元抬头后的引言段
    in_list = False      # 「内容包括：……」清单
    items, units, themes, elective, skipped = [], [], [], [], []
    cur = None

    def flush():
        nonlocal cur
        if cur and cur["text"].strip():
            cur["text"] = re.sub(r"\s+", "", cur["text"]).strip()
            cur["chars"] = len(cur["text"])
            items.append(cur)
        cur = None

    for pi in range(doc.page_count):
        for ln, lsz in page_lines(doc[pi]):
            if not ln or is_noise(ln):
                continue
            m = MARK.match(ln)
            if m:
                flush()
                in_req = m.group(1) == "内容要求"
                continue
            mc = COURSE.match(ln)
            if mc:
                flush()
                course = COURSE_CN[mc.group(1)]
                theme = unit = sub = None
                in_req, lead = False, True
                continue
            # 主题抬头只在正文字号上认：课时分配表里也有「主题一 函数」这种行
            mt = THEME.match(ln) if lsz >= 14.0 else None
            if mt:
                flush()
                theme = (mt.group(1), mt.group(2))
                themes.append({"course": course, "no": mt.group(1), "name": mt.group(2),
                               "pdfPage": pi + 1})
                unit, sub, lead = None, None, True
                continue
            if not in_req:
                if course == "选修" and re.match(r"^[Ａ-Ｅ]类课程包括", ln):
                    elective.append(ln)
                continue
            mu = UNIT.match(ln)
            ms = SUB.match(ln)
            mci = CIRC.match(ln)
            # 「内容包括：……」清单（可能跨行）不是要求：整块跳过，但遇到单元/小节/编号
            # 立刻收口——清单末行的句号常被排版拆到下一行，不这样的话会吞掉紧随的第一条。
            if in_list and not (mu or ms or mci):
                if ln.endswith("。") or ln.endswith("；"):
                    in_list = False
                continue
            if mu:
                flush()
                unit = (mu.group(1).translate(FW), mu.group(2).strip())
                units.append({"course": course, "themeNo": theme[0] if theme else "",
                              "themeName": theme[1] if theme else "",
                              "no": unit[0], "name": unit[1], "pdfPage": pi + 1})
                sub, lead, in_list = None, True, False
                continue
            ms = SUB.match(ln)
            if ms:
                flush()
                sub = ms.group(2)
                lead = False
                continue
            mci = CIRC.match(ln)
            if mci:
                flush()
                cur = item(course, theme, unit, sub, mci.group(1), mci.group(2), pi + 1)
                continue
            # 无编号整段
            if ln.startswith("内容包括"):
                flush()
                lead = False
                in_list = not (ln.endswith("。") or ln.endswith("；"))
                continue
            # 单元抬头后的引言段（本单元的学习，可以帮助学生……）：整段跳过
            if lead and unit is not None:
                skipped.append({"pdfPage": pi + 1, "text": ln[:40]})
                continue
            if cur is None:
                cur = item(course, theme, unit, sub, "", ln, pi + 1)
            else:
                cur["text"] += ln
            # 无编号整段按句号收口，免得把建模活动的几段揉成一条
            if cur["mark"] == "" and ln.endswith("。"):
                flush()
    flush()

    # 清字与体检：公式碎片（如「，。\ue012」「＝狓２，＝狓３」）不是条目，整条丢掉；
    # 私有区字符（\ue000-\uf8ff）是排版游标，正文里没有意义。
    PUA = re.compile(r"[\ue000-\uf8ff]")
    ASCIINOISE = re.compile(r"[!-/:-@\[-`{-~]{3,}")
    # 图注/游标里会混进高棉文、拉丁扩展等乱码，只留汉字、中日韩标点、全角、
    # ASCII 与常用数学符号
    ALLOWED = re.compile(r"[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\x20-\x7e"
                         r"\u2000-\u206f\u2100-\u22ff\u00b0-\u00ff]")
    cleaned, dropped = [], []
    for it in items:
        t = PUA.sub("", it["text"])
        t = ASCIINOISE.sub("", t)
        t = ALLOWED.sub("", t)
        t = re.sub(r"[，、；]+。$", "。", t)
        t = re.sub(r"\s+", "", t).strip()
        it["text"] = t
        it["chars"] = len(t)
        if t in MANUAL_DROP or len(re.findall(r"[\u4e00-\u9fff]", t)) < 4:
            dropped.append(it)
            continue
        it["hasFormula"] = bool(re.search(r"[犪-狀狓狔犃-犣]", t))
        cleaned.append(it)
    items = cleaned

    seq = {}
    for it in items:
        key = (it["course"], it["theme"], it["unit"])
        seq[key] = seq.get(key, 0) + 1
        it["id"] = "cn-hs:%s%s-U%s-%02d" % (
            {"必修": "M", "选择性必修": "X", "选修": "E"}[it["course"]],
            it["theme"], it["unit"], seq[key])
        it["code"] = it["id"].split(":", 1)[1]

    out = {
        "version": 1,
        "source": {
            "title": "普通高中数学课程标准",
            "edition": "2017 年版 2020 年修订",
            "issuer": "中华人民共和国教育部制定",
            "publisher": "人民教育出版社",
            "file": os.path.basename(PDF),
            "pdfPages": doc.page_count,
            "hasTextLayer": True,
        },
        "note": "「内容要求」条目，id = cn-hs:<M必修|X选择性必修>-主题-单元-序号。"
                "学业要求与教学提示不取；单元引言与「内容包括」清单不取；"
                "选修 A–E 只登记类目，未逐条抽。",
        "scope": {"courses": ["必修", "选择性必修"], "electiveRegistered": elective,
                  "skippedLeadParagraphs": len(skipped)},
        "counts": {"items": len(items),
                   "byCourse": {c: sum(1 for i in items if i["course"] == c)
                                for c in ("必修", "选择性必修")}},
        "themes": themes,
        "units": units,
        "items": items,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("条目 %d 条 · 单元 %d 个 · 跳过引言 %d 段 → %s"
          % (len(items), len(units), len(skipped), OUT))
    for c in ("必修", "选择性必修"):
        print("【%s】%d 条" % (c, out["counts"]["byCourse"][c]))
        for t in [x for x in themes if x["course"] == c]:
            us = [u for u in units if u["course"] == c and u["themeNo"] == t["no"]]
            n = sum(1 for i in items if i["course"] == c and i["theme"] == t["no"])
            print("  主题%s %s：%d 单元 / %d 条" % (t["no"], t["name"], len(us), n))
            for u in us:
                k = sum(1 for i in items if i["course"] == c and i["theme"] == t["no"]
                        and i["unit"] == u["no"])
                print("    %s %s → %d 条" % (u["no"], u["name"], k))
    short = [i for i in items if i["chars"] < 6]
    orphan = [i for i in items if not i["theme"] or not i["unit"]]
    print("体检：短条目 %d · 缺主题/单元 %d" % (len(short), len(orphan)))
    for i in short[:8]:
        print("  短 %s %r" % (i["id"], i["text"][:40]))
    for i in orphan[:8]:
        print("  孤 %s %r" % (i["id"], i["text"][:40]))
    return 0


def item(course, theme, unit, sub, mark, text, pdfPage):
    return {"course": course,
            "theme": theme[0] if theme else "",
            "themeName": theme[1] if theme else "",
            "unit": unit[0] if unit else "",
            "unitName": unit[1] if unit else "",
            "sub": sub or "",
            "mark": mark,
            "text": text,
            "pdfPage": pdfPage}


if __name__ == "__main__":
    sys.exit(main())
