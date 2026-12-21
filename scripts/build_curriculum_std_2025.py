# -*- coding: utf-8 -*-
"""抽《义务教育数学课程标准 日常修订版（2022年版2025年修订）》的「内容要求」条目。

与 `build_curriculum_std.py`（2022 版）用同一套切分口径与同一批函数，只换：
  · OCR 目录 data/cache/kb2025/ocr
  · 页码边界（目录已核：小学 17/27/36/42；初中 53/62/73，综合与实践 76）
  · 产物 data/derived/curriculum_std_2025.json、docs/curriculum-std-2025-cn.md
两版共用口径，`scripts/diff_curriculum_std.py` 才能逐条比。
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_curriculum_std as base  # noqa: E402  先导入：它自己会把 stdout 包成 utf-8

OCRD = os.path.join(ROOT, "data", "cache", "kb2025", "ocr")
OUT_JSON = os.path.join(ROOT, "data", "derived", "curriculum_std_2025.json")
OUT_MD = os.path.join(ROOT, "docs", "curriculum-std-2025-cn.md")

PART = [(17, 52, "小学"), (53, 78, "初中")]
DOMAIN_RANGE = {
    "小学": [(17, 27, "数与代数"), (27, 36, "图形与几何"), (36, 42, "统计与概率")],
    "初中": [(53, 62, "数与代数"), (62, 73, "图形与几何"), (73, 76, "统计与概率")],
}
# 2025 版页眉带「2022年版2025年修订」，放宽 2022 版那条正则
base.HEADER = re.compile(r"^[!Il|1]?\s*义务教育数学课程标准.*?[)）]\s*")
# 2025 版把页脚注释排进正文流里，OCR 会当成正文并打断条目（p.63 的 ④ 就被切断了）。
# 这几条是全书的页脚注释开头，命中就丢行；比按字号/位置判稳。
FOOTNOTE = re.compile(r"^[\[【（(]?[0-9]?\s*(在尺规作图中|本标准中多边形|这些定理不要求|标有)")


def load():
    out = []
    for bp in sorted(int(f[1:-5]) for f in os.listdir(OCRD) if f.endswith(".json")):
        page = json.load(open(os.path.join(OCRD, "p%d.json" % bp), encoding="utf-8"))
        page["lines"] = [r for r in page["lines"] if not FOOTNOTE.match(r["txt"].strip())]
        out.append(page)
    return out


def main():
    items, log = [], []
    part = domain = band = topic = subtopic = section = None
    act = None

    def flush():
        nonlocal act
        if act and act["paras"]:
            items.append({"part": part, "domain": domain, "band": band,
                          "topic": act["title"], "subtopic": None,
                          "page": act["page"], "text": "".join(act["paras"]),
                          "kind": "activity"})
        act = None

    for page in load():
        bp = page["book_page"]
        part = next((p for a, b, p in PART if a <= bp <= b), None)
        if part is None:
            continue
        dom = next((d for a, b, d in DOMAIN_RANGE[part] if a <= bp < b), None)
        if dom is None:
            continue
        if dom != domain:
            flush()
            domain, topic, subtopic, section = dom, None, None, None
        for x0, h, txt in base.paragraphs(page):
            t = txt.strip().strip("【】").strip()
            b = base.band_of(t)
            if b and len(t) <= 16:
                flush()
                band, section, topic, subtopic = b, None, None, None
                continue
            if base.SECTIONS:
                # 400 dpi 下「【内容要求】」常和紧接的领域副标题粘成一段（'【内容要求】图形的性质'），
                # 所以按前缀判小节，而不是要求整段相等
                tt = t.strip("【】[]（）() 　")
                hit = next((s for s in base.SECTIONS if tt.startswith(s) and len(t) <= 20), None)
                if hit:
                    flush()
                    section = hit
                    continue
            if section != "内容要求":
                continue
            if part == "初中":
                if base.ITEM_CN.match(t):
                    short = len(t) <= 14 and "。" not in t and not t.endswith("；")
                    if short and not base.ITEM_CIRCLED.match(t):
                        subtopic = base.ITEM_CN.sub("", t).strip()
                        continue
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": subtopic, "page": bp,
                                  "text": t, "kind": "item"})
                    continue
                if base.ITEM_CIRCLED.match(t):
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": subtopic, "page": bp,
                                  "text": t, "kind": "item"})
                    continue
                m = base.TOPIC.match(t)
                if m and len(t) <= 16:
                    topic = base.TOPIC.sub("", t).strip()
                    subtopic = None
                    continue
                if items and len(t) >= 2:
                    items[-1]["text"] += t
                    continue
                log.append((bp, "初中·未分类", t[:40]))
                continue

            m = base.TOPIC.match(t)
            if m:
                rest = base.TOPIC.sub("", t).strip()
                if len(rest) <= 12:
                    topic = rest
                    continue
                mm = base.BOUND.search(rest, 2)
                if mm:
                    topic, rest = rest[:mm.start()].strip(), rest[mm.start():].strip()
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": None, "page": bp,
                                  "text": rest, "kind": "item", "unnumbered": True})
                    continue
            if base.ITEM_CN.match(t):
                # 同 2022 版：跨行尾巴「18)。」会被当成「编号 18」的条目
                rest = base.ITEM_CN.sub("", t).strip(" （）。")
                if items and len(rest) < 6 and len(t) <= 8:
                    items[-1]["text"] += t
                    continue
                items.append({"part": part, "domain": domain, "band": band,
                              "topic": topic, "subtopic": None, "page": bp,
                              "text": t, "kind": "item"})
                continue
            if items and len(t) >= 2:
                items[-1]["text"] += t
                continue
            log.append((bp, "小学·未分类", t[:40]))
    flush()

    for i, it in enumerate(items, 1):
        it["id"] = "cs25-%03d" % i
    meta = {
        "ver": "2025",
        "source": "义务教育数学课程标准 日常修订版（2022年版2025年修订）·四、课程内容"
                  "（小学 p.17–42、初中 p.53–76）",
        "method": "扫描件 OCR（rapidocr）→ 段落还原 → 只取「内容要求」，口径同 2022 版",
        "n": len(items),
        "note": "综合与实践（小学 p.42–52、初中 p.76–79）不在内；口径与 2022 版一致以便逐条比对。",
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "items": items}, f, ensure_ascii=False, indent=1)

    from collections import Counter
    print("写出 %s（%d 条）" % (OUT_JSON, len(items)))
    for k, v in sorted(Counter((x["part"], x["domain"]) for x in items).items()):
        print("  %s %s：%d" % (k[0], k[1], v))
    print("按学段 ", dict(Counter((x["part"], x["band"]) for x in items)))
    print("缺学段 %d / 缺主题 %d" % (sum(1 for x in items if not x["band"]),
                                    sum(1 for x in items if not x["topic"])))
    print("未分类 %d 处：" % len(log))
    for bp, why, t in log[:20]:
        print("   p.%d %s %s" % (bp, why, t))


if __name__ == "__main__":
    main()

