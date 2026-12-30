# -*- coding: utf-8 -*-
"""把《普通高中数学课程标准（2017年版2020年修订）》「（三）选修课程」A–E 类抽成结构化条目。

输入 raw_material/普通高中数学课程标准(2017年版2020年修订).*.pdf（与 extract_curriculum_std_hs.py 同一份）
输出 data/derived/curriculum_std_hs_elective.json

为什么单列一份（不并进 curriculum_std_hs.json）：
  必修 / 选择性必修那 157 条是面向全体学生的内容要求，Marble 有对手；
  选修 A–E 是分类供选的专题课（微积分、空间向量与代数、矩阵、社会调查、音乐美术里的数学），
  结构也不同——没有【内容要求】/【教学提示】/【学业要求】三段，直接是
  类 → 专题 → 单元（１．）→ 条目（（１））。所以单抽、单存，页面单列一段。

口径（逐条可核）：
  1. 类抬头是 28.5pt 的「犃类课程」这类行（字形落在数学斜体区，犃=Ａ）；类下的总述段
     （「Ａ类课程包括……学分」）不是要求，只留作 note。
  2. 专题抬头是 12.4pt 的小标题行（微积分、空间向量与代数、概率与统计……）。字号比正文小，
     这是这本书的排版特例，不能按「越大越是标题」判。
  3. 单元（１．数列极限）按行首全角序号认，允许缺间隔点（书里「２二次曲线模型」没有点）。
  4. 专题导语（「本专题在……」）与「内容包括：……」清单不是要求，整块跳过。
  5. 一个条目 = 一个（１）块或一整段无编号正文，与必修口径一致；不按语义再切。
  6. E 类没有内容要求条目（只有「拓展视野的数学课程例如……」这类清单），只登记类目与清单。
  7. 私有区字符、公式残形、跨行公式碎片按必修那套过滤，汉字少于 4 个的整条丢掉。

版本必须标明：2017 年版 2020 年修订，中华人民共和国教育部制定，人民教育出版社。
"""
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extract_curriculum_std_hs import PDF, page_lines  # noqa: E402

try:  # 被 import 的那个脚本已把 stdout 换成 utf-8 wrapper，这里只补编码，别再套一层
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "data", "derived", "curriculum_std_hs_elective.json")

# 学分：课标把学分写在每「类」的说明句里（全角数字、长句、跨行），不在 note 上做正则，
# 人抄一份与之互为校对（note 原文照旧输出，页面上两处可对看）。键＝类 → {专题名: 学分}。
CREDITS = {
    "A": {"微积分": 2.5, "空间向量与代数": 2, "概率与统计": 1.5},
    "B": {"微积分": 2, "空间向量与代数": 1, "应用统计": 2, "模型": 1},
    "C": {"逻辑推理初步": 2, "数学模型": 2, "社会调查与数据分析": 2},
    "D": {"美与数学": 1, "音乐中的数学": 1, "美术中的数学": 1, "体育运动中的数学": 1},
}
# 类级一句话（页面上直接印，避免把学分只留在一个数字里说不清口径）
CREDIT_NOTE = {
    "A": "按专题给：微积分 2.5、空间向量与代数 2、概率与统计 1.5",
    "B": "按专题给：微积分 2、空间向量与代数 1、应用统计 2、模型 1",
    "C": "每个专题 2 学分",
    "D": "每个专题 1 学分",
    "E": "学校自己开发或选用，课标不给学分",
}

START = "（三）选修课程"
END = "（一）学业质量内涵"
CLS = re.compile(r"^([犃犅犆犇犈]|[Ａ-Ｅ])类课程\s*$")
CLS_LETTER = {"犃": "A", "犅": "B", "犆": "C", "犇": "D", "犈": "E",
              "Ａ": "A", "Ｂ": "B", "Ｃ": "C", "Ｄ": "D", "Ｅ": "E"}
UNIT = re.compile(r"^([１２３４５６７８９])[\s\ue000-\uf8ff．.]*([一-龥“（].{1,30})$")
CIRC = re.compile(r"^（([１２３４５６７８９])）\s*(.*)$")
LIST = re.compile(r"^内容包括[：:]")
NOISE = [
    re.compile(r"^普通高中数学课程标准"),
    re.compile(r"^[０-９0-9]{1,3}$"),
    re.compile(r"^续表$"),
    re.compile(r"^表[０-９0-9]"),
    re.compile(r"^［[０-９0-9]+］"),
    re.compile(r"^[!-/:-@\[-`{-~]{1,4}$"),
]
FW = str.maketrans("０１２３４５６７８９", "0123456789")
PUA = re.compile(r"[\ue000-\uf8ff]")
ASCIINOISE = re.compile(r"[!-/:-@\[-`{-~]{3,}")
ALLOWED = re.compile(r"[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\x20-\x7e"
                     r"\u2000-\u206f\u2100-\u22ff\u00b0-\u00ff]")


def clean(t):
    t = PUA.sub("", t)
    t = ASCIINOISE.sub("", t)
    t = ALLOWED.sub("", t)
    t = re.sub(r"[，、；]+。$", "。", t)
    return re.sub(r"\s+", "", t).strip()


def is_noise(s):
    return any(p.search(s) for p in NOISE)


def main():
    try:
        import pymupdf
    except ImportError:
        print("需要 pymupdf：pip install pymupdf")
        return 2
    doc = pymupdf.open(PDF)

    cls = None            # 当前类字母
    topic = None          # 当前专题名
    unit = None           # (编号, 名称)
    topics, units, items, catalog = [], [], [], []
    e_lines = []
    class_note = {}
    cls_raw = {}
    cur = None
    in_lead = False       # 专题导语 / 「内容包括」清单
    started = False

    def flush():
        nonlocal cur
        if cur and cur["text"].strip():
            cur["text"] = clean(cur["text"])
            cur["chars"] = len(cur["text"])
            if len(re.findall(r"[\u4e00-\u9fff]", cur["text"])) >= 4:
                items.append(cur)
        cur = None

    for pi in range(doc.page_count):
        for ln, sz in page_lines(doc[pi]):
            if not ln or is_noise(ln):
                continue
            if not started:
                if ln.startswith(START) and sz >= 26:
                    started = True
                continue
            if ln.startswith(END):
                flush()
                started = False
                break
            mc = CLS.match(ln)
            if mc:
                flush()
                cls = CLS_LETTER[mc.group(1)]
                topic = unit = None
                in_lead = True
                continue
            if cls is None:
                continue
            # 专题抬头：12.4pt 小标题
            if 11.8 <= sz <= 13.5 and re.match(r"^[一-龥]{2,12}$", ln):
                flush()
                topic = ln
                unit = None
                in_lead = True
                topics.append({"cls": cls, "name": topic,
                               "no": sum(1 for t in topics if t["cls"] == cls) + 1,
                               "pdfPage": pi + 1})
                continue
            if LIST.match(ln):
                flush()
                in_lead = not (ln.endswith("。") or ln.endswith("；"))
                continue
            mu = UNIT.match(ln) if sz >= 20.0 else None
            if mu and topic:
                flush()
                unit = (mu.group(1).translate(FW), mu.group(2).strip())
                units.append({"cls": cls, "topic": topic, "no": unit[0],
                              "name": unit[1], "pdfPage": pi + 1})
                in_lead = False
                continue
            # 类总述段（「Ａ类课程包括……学分」/「Ｅ类课程是学校……」）：整段收下当 note，不当条目
            if cls and topic is None:
                cls_raw.setdefault(cls, []).append(ln)
                if cls == "E":
                    e_lines.append(ln)
                in_lead = True
                continue
            if in_lead:
                # E 类没有内容要求，只有「拓展视野的数学课程例如……」这类清单：留着当类目说明
                if cls == "E":
                    e_lines.append(ln)
                continue
            if unit is None:
                # E 类的清单行（「拓展视野的数学课程例如……」）：只登记，不建条目
                catalog.append(clean(ln))
                continue
            mci = CIRC.match(ln)
            if mci:
                flush()
                cur = {"cls": cls, "topic": topic, "unit": unit[0], "unitName": unit[1],
                       "mark": mci.group(1), "text": mci.group(2), "pdfPage": pi + 1}
                continue
            if cur is None:
                cur = {"cls": cls, "topic": topic, "unit": unit[0], "unitName": unit[1],
                       "mark": "", "text": ln, "pdfPage": pi + 1}
            else:
                cur["text"] += ln
                if cur["mark"] == "" and ln.endswith("。"):
                    flush()
    flush()

    # 类总述：整段拼接后取第一句（类说明常一句跨两三行）
    for c, lines in cls_raw.items():
        sents = [x for x in re.split(r"(?<=。)", clean("".join(lines))) if x.strip()]
        class_note[c] = sents[0] if sents else ""

    # E 类：整段拼接后按句号切，只留「……例如……」「……包括……」这类清单句
    if e_lines:
        blob = clean("".join(e_lines))
        for sent in [s for s in re.split(r"(?<=。)", blob) if s.strip()]:
            if sent.startswith(("拓展视野", "日常生活", "地方特色", "大学数学")):
                catalog.append(sent)

    seq = {}
    for it in items:
        key = (it["cls"], it["topic"], it["unit"])
        seq[key] = seq.get(key, 0) + 1
        tno = next(t["no"] for t in topics if t["cls"] == it["cls"] and t["name"] == it["topic"])
        it["topicNo"] = tno
        it["code"] = "E-%s%d-U%s-%02d" % (it["cls"], tno, it["unit"], seq[key])
        it["id"] = "cn-hs-elective:" + it["code"]

    classes = []
    for c in "ABCDE":
        ts = [t for t in topics if t["cls"] == c]
        cr = CREDITS.get(c) or {}
        tlist = []
        for t in ts:
            n = len([u for u in units if u["cls"] == c and u["topic"] == t["name"]])
            k = len([i for i in items if i["cls"] == c and i["topic"] == t["name"]])
            tlist.append({"no": t["no"], "name": t["name"], "units": n, "items": k,
                          "credit": cr.get(t["name"])})
        classes.append({
            "letter": c,
            "note": class_note.get(c, ""),
            "credit": (round(sum(v for v in cr.values()), 1) if cr else None),
            "creditNote": CREDIT_NOTE.get(c, ""),
            "topics": tlist,
            "units": len([u for u in units if u["cls"] == c]),
            "items": len([i for i in items if i["cls"] == c]),
        })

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
        "note": "「（三）选修课程」A–E 类。结构为 类 → 专题 → 单元 → 条目，"
                "没有【内容要求】/【教学提示】/【学业要求】三段。"
                "E 类只有课程清单、无内容要求条目，登记为 catalog。"
                "id = cn-hs-elective:E-<类><专题序>-U<单元>-<条目序>。",
        "counts": {"items": len(items),
                   "units": len(units),
                   "topics": len(topics),
                   "byClass": {c["letter"]: c["items"] for c in classes}},
        "classes": classes,
        "catalogE": catalog,
        "units": units,
        "items": items,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("选修：条目 %d · 单元 %d · 专题 %d → %s"
          % (len(items), len(units), len(topics), OUT))
    for c in classes:
        print("【%s 类】专题 %d / 单元 %d / 条目 %d · 学分 %s  %s"
              % (c["letter"], len(c["topics"]), c["units"], c["items"],
                 ("%g" % c["credit"]) if c["credit"] else "—", c["note"][:30]))
        for t in c["topics"]:
            print("    %s：%d 单元 / %d 条%s"
                  % (t["name"], t["units"], t["items"],
                     ("· %g 学分" % t["credit"]) if t["credit"] else ""))
    empty = [u for u in units if not [i for i in items
                                      if i["cls"] == u["cls"] and i["topic"] == u["topic"]
                                      and i["unit"] == u["no"]]]
    short = [i for i in items if i["chars"] < 8]
    print("体检：空单元 %d · 短条目 %d · E 类清单 %d 行" % (len(empty), len(short), len(catalog)))
    for c in classes:
        cr = CREDITS.get(c["letter"]) or {}
        names = set(t["name"] for t in c["topics"])
        if cr and set(cr) != names:
            print("  学分键不等专题名：%s 类 多 %s 少 %s"
                  % (c["letter"], sorted(set(cr) - names), sorted(names - set(cr))))
    for u in empty[:10]:
        print("  空 %s %s %s" % (u["cls"], u["topic"], u["name"]))
    for i in short[:10]:
        print("  短 %s %r" % (i["code"], i["text"][:40]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
