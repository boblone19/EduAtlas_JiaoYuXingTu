# -*- coding: utf-8 -*-
"""《义务教育数学课程标准（2022 年版）》综合与实践 · 主题活动 结构化。

为什么要单独建这一层：四象限桥只读了「内容要求」里的四个领域条目（小学 68 条），
而**质量单位、货币单位、时间单位、身体尺**这些「常见的量」在课标里只出现在
**综合与实践的主题活动**里（第一学段 p43、第二学段 p46–47、第三学段 p50）。
不建这一层，Marble 的 `Calculating with measurements`（质量/容积）就没有一等公民依据，
只能借 cs-035（长度/面积换算）的句子去凑，判定会虚高。

本脚本不重新 OCR，而是**逐条回原文页校验**：每条主题活动都带 page 与 quote，
脚本在 `data/cache/kb/ocr/p{page}.json` 里确认该句存在，缺一句就报错退出。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCR = os.path.join(ROOT, "data", "cache", "kb", "ocr")
OUT = os.path.join(ROOT, "data", "derived", "curriculum_std_activities.json")
DOC = os.path.join(ROOT, "docs", "curriculum-std-activities-cn.md")

# (id, 学段, 类别, 名称, page, quote 片段（原文，OCR 逐字）, 摘要)
ITEMS = [
    ("ca-001", "第一学段", "主题活动", "数学游戏分享", 43,
     ["主题活动1：数学游戏分享", "唤起数学学习感性认识"],
     "回顾学前阶段的数学活动经验，尝试用与数学学习相关的词语表达，衔接幼小过渡。"),
    ("ca-002", "第一学段", "主题活动", "欢乐购物街", 43,
     ["主题活动2：欢乐购物街", "认识人民币，能进行简单的单位换算"],
     "在实际情境中认识人民币、做简单单位换算，了解货币意义。"),
    ("ca-003", "第一学段", "主题活动", "时间在哪里", 43,
     ["主题活动3：时间在哪里", "认识时、分、秒"],
     "在生活情境中认识时、分、秒，体会并述说时间的长短。"),
    ("ca-004", "第一学段", "主题活动", "我的教室", 43,
     ["主题活动4：我的教室", "认识东、南、西、北四个方向"],
     "用上下左右前后描述相对位置，认识东南西北四个方向。"),
    ("ca-005", "第一学段", "主题活动", "身体上的尺子", 43,
     ["主题活动5：身体上的尺子", "利用这些“长度”作为单位，测量空间或其他物体"],
     "发现身体上的「长度」并当单位去量物体，积累测量经验、发展量感。**这是「借第三物间接比较」的课标出处。**"),
    ("ca-006", "第一学段", "主题活动", "数学连环画", 43,
     ["主题活动6：数学连环画", "运用学过的数学知识记录自已的经历"],
     "用数学知识记录生活经历，或读他人的连环画并说出其中的数量关系。"),
    ("ca-007", "第二学段", "主题活动", "年、月、日的秘密", 46,
     ["主题活动1：年、月、日的秘密", "知道24时记时法；认识年、月、日"],
     "24 时记时法、年月日关系，了解古人如何认识一年四季。"),
    ("ca-008", "第二学段", "主题活动", "曹冲称象的故事", 47,
     ["主题活动2：曹冲称象的故事", "感受并认识克、干克、吨，以及它们之间的关系", "感受等量的等量相等"],
     "借故事认识克、千克、吨及关系，感受等量的等量相等。**这是「质量单位」在小学生课标里唯一的出处**"
     "（OCR 的「干克」是「千克」的识别抖动）。"),
    ("ca-009", "第二学段", "主题活动", "寻找“宝藏”", 47,
     ["主题活动3：寻找“宝藏”", "认识东北、西北、东南、西南四个方向"],
     "在东南西北基础上认识四个斜方向，了解「几点钟方向」。"),
    ("ca-010", "第二学段", "主题活动", "度量衡的故事", 47,
     ["主题活动4：度量衡的故事", "知道中国在秦朝统一了度量衡", "知道最初的度量方法都是借助日常用品"],
     "秦统一度量衡，理解最早的度量都借助日常用品——单位统一的历史由来。"),
    ("ca-011", "第三学段", "主题活动", "如何表达具有相反意义的量", 50,
     ["主题活动1：如何表达具有相反意义的量", "知道负数在情境中表达的具体意义"],
     "在熟悉情境中了解相反意义的数量，建立负数意义。"),
    ("ca-012", "第三学段", "主题活动", "校园平面图", 50,
     ["主题活动2：校园平面图", "综合应用比例尺、方向、位置、测量等知识"],
     "综合运用比例尺、方向、位置、测量绘制校园平面简图。"),
    ("ca-013", "第三学段", "主题活动", "体育中的数学", 50,
     ["主题活动3：体育中的数学", "收集重大体育赛事的信息"],
     "从赛事规则与运动员技术数据里提出并解决问题。"),
    ("ca-014", "第三学段", "项目学习", "营养午餐", 50,
     ["项目学习1：营养午餐", "设计一周合理的营养午餐食谱"],
     "调查营养需求与一周午餐构成，提出改进建议。"),
    ("ca-015", "第三学段", "项目学习", "水是生命之源", 50,
     ["项目学习2：水是生命之源", "制订校园或家庭节水方案"],
     "调查用水习惯与淡水资源信息，制订节水方案。"),
]

BANDS = {"第一学段": (1, 2), "第二学段": (3, 4), "第三学段": (5, 6)}


def flat(o):
    if isinstance(o, str):
        return o
    if isinstance(o, list):
        return "".join(flat(x) for x in o)
    if isinstance(o, dict):
        return "".join(flat(v) for v in o.values() if isinstance(v, (str, list, dict)))
    return ""


def page_text(p):
    path = os.path.join(OCR, "p%d.json" % p)
    return re.sub(r"\s+", "", flat(json.load(open(path, encoding="utf-8"))))


def main():
    cache, bad = {}, []
    rows = []
    for cid, band, kind, name, page, quotes, summary in ITEMS:
        if page not in cache:
            cache[page] = page_text(page)
        t = cache[page]
        miss = [q for q in quotes if re.sub(r"\s+", "", q) not in t]
        if miss:
            bad.append((cid, page, miss))
            continue
        rows.append({
            "id": cid,
            "part": "小学",
            "band": band,
            "grade": list(BANDS[band]),
            "domain": "综合与实践",
            "domain_cn": "综合与实践",
            "topic": kind,
            "subtopic": name,
            "page": page,
            "kind": "activity",
            "text": name + "：" + summary,
            "quote": quotes,
        })
    if bad:
        for b in bad:
            print("原文校验失败：%s p%s 缺 %s" % b, file=sys.stderr)
        sys.exit(1)

    data = {
        "source": "义务教育数学课程标准（2022年版）·四、课程内容·综合与实践（小学 p.43–50）",
        "method": "逐条回 OCR 原文页校验（quote 必须逐字存在），不重新识别",
        "n": len(rows),
        "note": "只收小学三个学段的主题活动/项目学习；初中综合与实践（p.77–79）未收。"
                "主题活动没有编号条目，所以 id 自建为 ca-xxx；`quote` 保留原文片段以便复核。",
        "items": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    L = ["# 小学综合与实践 · 主题活动（课标 2022）", "",
         "课标四个领域的「内容要求」是 205 条编号条目，`docs/curriculum-std-cn.md` 已经覆盖；"
         "**综合与实践**在课标里没有编号条目，是按学段列的主题活动，所以单独落在本文件。".replace("**", "**"), "",
         "它之所以必须存在：质量单位（克/千克/吨）、货币单位、时间单位、身体尺这些「常见的量」，"
         "在小学课标里**只出现在主题活动里**，四个领域的内容要求一条都没提。缺这层，"
         "Marble 的质量类条目就找不到课标依据，只能借长度/面积的句子去凑。", "",
         "| id | 学段 | 类别 | 主题活动 | 页 | 原文摘要 |",
         "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        L.append("| %s | %s | %s | %s | p%d | %s |" % (
            r["id"], r["band"], r["topic"], r["subtopic"], r["page"], r["text"].split("：", 1)[1]))
    L += ["", "数据：`data/derived/curriculum_std_activities.json`（%d 条，每条带原文 quote 与页码，脚本会回原文校验）。" % len(rows)]
    open(DOC, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("综合与实践主题活动：%d 条" % len(rows))


if __name__ == "__main__":
    main()
