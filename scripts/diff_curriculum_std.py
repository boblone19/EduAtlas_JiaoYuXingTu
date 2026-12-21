# -*- coding: utf-8 -*-
"""把 2022 版与 2025 修订版的「内容要求」条目逐条对齐，输出差异表。

输入  data/derived/curriculum_std.json（2022，206 条）
      data/derived/curriculum_std_2025.json（2025，205 条）
输出  docs/curriculum-std-diff-2022-2025.md

对齐口径（两版都是扫描件 OCR，先排噪声再谈变化）：
  1. 先按（部分·领域·学段）分组，组内做**精确文本匹配**（去标点空白后逐字相同）→ 记为「未变」；
  2. 剩下的条目按相似度贪心配对，≥0.90 记「疑似 OCR 抖动」，0.60–0.90 记「表述差异」，<0.60 记「疑似条目变化」；
  3. 配不上的，分列「仅 2022 有」「仅 2025 有」。
这样才能把「OCR 认错字」和「课标真的改了」分开，不靠肉眼看 200 条。
"""
import io
import json
import os
import re
import sys
import difflib

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
A = os.path.join(ROOT, "data", "derived", "curriculum_std.json")
B = os.path.join(ROOT, "data", "derived", "curriculum_std_2025.json")
OUT = os.path.join(ROOT, "docs", "curriculum-std-diff-2022-2025.md")

PUNCT = re.compile(r"[\s，。；：、！？“”‘’《》（）()【】…—·．.,;:!?\-\"'*＊\[\]0-9]")
DOMS = ["数与代数", "图形与几何", "统计与概率"]
BANDS = ["第一学段", "第二学段", "第三学段", "第四学段"]


def norm(s):
    """去标点、空白、编号与数字：只留文字骨架，专门用来判「是不是同一句话」。"""
    return PUNCT.sub("", s or "")


def key(it):
    return (it["part"], it["domain"], it["band"] or "")


def main():
    a = json.load(open(A, encoding="utf-8"))["items"]
    b = json.load(open(B, encoding="utf-8"))["items"]
    groups = []
    for it in a + b:
        if key(it) not in groups:
            groups.append(key(it))
    groups.sort(key=lambda k: (k[0] != "小学", DOMS.index(k[1]) if k[1] in DOMS else 9,
                               BANDS.index(k[2]) if k[2] in BANDS else 9))

    rows, detail = [], []
    tot = {"same": 0, "noise": 0, "word": 0, "struct": 0, "del": 0, "add": 0}
    for k in groups:
        ai = [x for x in a if key(x) == k]
        bi = [x for x in b if key(x) == k]
        # 1. 精确匹配（多重集）
        pool = {}
        for y in bi:
            pool.setdefault(norm(y["text"]), []).append(y)
        rest_a, same = [], 0
        for x in ai:
            bucket = pool.get(norm(x["text"]))
            if bucket:
                bucket.pop(0)
                same += 1
            else:
                rest_a.append(x)
        rest_b = [y for v in pool.values() for y in v]
        # 2. 剩余按相似度贪心配对
        pairs, noise, word, struct = [], 0, 0, 0
        for x in list(rest_a):
            cand = max(rest_b, key=lambda c: difflib.SequenceMatcher(None, norm(x["text"]), norm(c["text"])).ratio(),
                       default=None)
            if cand is None:
                continue
            r = difflib.SequenceMatcher(None, norm(x["text"]), norm(cand["text"])).ratio()
            if r >= 0.60:
                rest_a.remove(x)
                rest_b.remove(cand)
                if r >= 0.90:
                    noise += 1
                    pairs.append(("noise", x, cand, r))
                else:
                    word += 1
                    pairs.append(("word", x, cand, r))
        real_pairs = pairs
        if os.environ.get("CS_DIFF_DEBUG") and rest_a and rest_b:
            best = max(difflib.SequenceMatcher(None, norm(x["text"]), norm(y["text"])).ratio()
                       for x in rest_a for y in rest_b)
            print("  [dbg] %s 余 %d/%d 最高相似度 %.2f" % (k, len(rest_a), len(rest_b), best))
        rows.append((k, len(ai), len(bi), same, noise, word, len(rest_a), len(rest_b)))
        tot["same"] += same
        tot["noise"] += noise
        tot["word"] += word
        tot["del"] += len(rest_a)
        tot["add"] += len(rest_b)
        if real_pairs or rest_a or rest_b:
            detail.append((k, real_pairs, sorted(rest_a, key=lambda x: x["page"]),
                           sorted(rest_b, key=lambda x: x["page"])))

    L = ["# 义务教育数学课程标准：2022 版 → 2025 修订版「内容要求」逐条比对", "",
         "> 2022 版 `data/derived/curriculum_std.json`（206 条）｜2025 版 `data/derived/curriculum_std_2025.json`（205 条）",
         "> 两版同一套切分口径：`build_curriculum_std.py` / `build_curriculum_std_2025.py`，页码边界按各自目录锁定。",
         "> 两版都是扫描件 OCR。所以先做**精确文本匹配**（去标点、数字、编号），再做相似度配对：",
         "> ≥0.90 记「疑 OCR 抖动」，0.60–0.90 记「表述差异」，<0.60 不配对、分别落入「仅某版有」。", "",
         "## 概览", "",
         "| 部分 | 领域 | 学段 | 2022 | 2025 | 逐字相同 | 疑OCR抖动 | 表述差异 | 仅2022 | 仅2025 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, na, nb, same, noise, word, na2, nb2 in rows:
        L.append("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %d |"
                 % (k[0], k[1], k[2] or "—", na, nb, same, noise, word, na2, nb2))
    L += ["| **合计** | | | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |"
          % (len(a), len(b), tot["same"], tot["noise"], tot["word"], tot["del"], tot["add"]), ""]

    L += ["## 逐条差异", ""]
    for k, pairs, ra, rb in detail:
        L += ["### %s · %s · %s" % (k[0], k[1], k[2]), ""]
        for tag, x, y, r in pairs:
            sub = (" · " + x["subtopic"]) if x.get("subtopic") else ""
            L.append("- **〔%s·相似度 %.2f〕%s%s**（p.%d → p.%d）"
                     % ("疑 OCR 抖动" if tag == "noise" else "表述差异", r, x["topic"] or "—", sub,
                        x["page"], y["page"]))
            sm = difflib.SequenceMatcher(None, x["text"], y["text"])
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    continue
                L.append("  - `-` %s" % (x["text"][i1:i2] or "（无）"))
                L.append("  - `+` %s" % (y["text"][j1:j2] or "（无）"))
        for x in ra:
            sub = (" · " + x["subtopic"]) if x.get("subtopic") else ""
            L.append("- **〔仅 2022 有〕%s%s**（p.%d）" % (x["topic"] or "—", sub, x["page"]))
            L.append("  - %s" % x["text"])
        for y in rb:
            sub = (" · " + y["subtopic"]) if y.get("subtopic") else ""
            L.append("- **〔仅 2025 有〕%s%s**（p.%d）" % (y["topic"] or "—", sub, y["page"]))
            L.append("  - %s" % y["text"])
        L.append("")

    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("写出 %s" % OUT)
    print("合计 %d → %d｜逐字相同 %d｜疑OCR抖动 %d｜表述差异 %d｜仅2022 %d｜仅2025 %d"
          % (len(a), len(b), tot["same"], tot["noise"], tot["word"], tot["del"], tot["add"]))


if __name__ == "__main__":
    main()
