# -*- coding: utf-8 -*-
"""给「没有单元页目标层」的册补一层 objectives，供能力域判定使用。

两类来源，必须分清（下游按 source 给权重）：
  printed —— 教材单元页原文。高中人教 2019 版 7 册 36 单元都有「In this unit, you will …」
             四句，已由解析器抽进 knowledge_index.units[].objectives，这里原样搬。
  derived —— 教材没有目标层，按单元已有字段拼出来。人教小学 8 册 61 单元属此类：
             句型取 patterns（问答对取问句侧），词汇取 vocab 计数与前几个例词，
             拼读从 points 的「字母 ou/ow」抓，故事与活动从 points 的 Story time / Fun time 抓。
             derived 是结构性描述，不是教材原话——写文件时标 source，不冒充原文。

其余 13 册（湘少 6 + 人教初中 5 + 湘少 g5b/g6b）不生成：前 11 册已有概念层
（concepts.json 按单元目标计票），g5b/g6b 的 goal 已是明确的中文目标，都不需要这一层。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "data" / "derived" / "en"

HS = ["en-b1", "en-b2", "en-b3", "en-s1", "en-s2", "en-s3", "en-s4"]
RM = ["en-rm-g3a", "en-rm-g3b", "en-rm-g4a", "en-rm-g4b",
      "en-rm-g5a", "en-rm-g5b", "en-rm-g6a", "en-rm-g6b"]

LETTERS = re.compile(r"字母\s*([A-Za-z][A-Za-z–\-—/ ]*)")
STORY = re.compile(r"^Story time\s*[·:]\s*(.+)$")
FUN = re.compile(r"^Fun time\s*[·:]\s*(.+)$")


def ask_side(p):
    """句型取问句侧：'Q — A' 拆开取 Q；无破折号就整条。"""
    q = re.split(r"\s*—\s*", p, maxsplit=1)[0].strip()
    return q


def derive(u):
    out = []
    pats = [p for p in (u.get("patterns") or []) if isinstance(p, str) and p.strip()]
    if pats:
        qs = []
        for p in pats:
            q = ask_side(p)
            if q and q not in qs:
                qs.append(q)
        out.append("能用这些句型问答与表达：" + " / ".join(qs[:3]))
    vocab = u.get("vocab") or []
    words = [v[0] for v in vocab if isinstance(v, (list, tuple)) and v]
    if words:
        out.append("认读 %d 个词：" % len(words) + " / ".join(words[:6])
                   + ("…" if len(words) > 6 else ""))
    pts = [p for p in (u.get("points") or []) if isinstance(p, dict)]
    for p in pts:
        t = str(p.get("title") or "")
        m = LETTERS.search(t)
        if m:
            out.append("掌握字母 " + m.group(1).strip() + " 的拼读与书写")
    for p in pts:
        t = str(p.get("title") or "")
        m = STORY.match(t)
        if m:
            out.append("读懂故事：" + m.group(1).strip())
    for p in pts:
        t = str(p.get("title") or "")
        m = FUN.match(t)
        if m:
            out.append("参与活动：" + m.group(1).strip())
    return out


def main():
    made = []
    for b in HS:
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        units = {}
        for u in ki["units"]:
            ob = [s.strip() for s in (u.get("objectives") or []) if s and s.strip()]
            units[u["unit_id"]] = {"name": u.get("name"), "source": "printed", "objectives": ob}
        doc = {"meta": {"book_id": b, "generated_by": "scripts/build_en_unit_objectives.py",
                        "source": "printed",
                        "note": "教材单元页「In this unit, you will …」原文，取自 knowledge_index.units[].objectives。"},
               "units": units}
        (EN / b / "unit_objectives.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        made.append((b, len(units), "printed", sum(1 for v in units.values() if v["objectives"])))

    for b in RM:
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        units = {}
        for u in ki["units"]:
            units[u["unit_id"]] = {"name": u.get("name"), "source": "derived",
                                   "objectives": derive(u)}
        doc = {"meta": {"book_id": b, "generated_by": "scripts/build_en_unit_objectives.py",
                        "source": "derived",
                        "note": "教材无单元目标层，按 patterns / vocab / points 派生；"
                                "是结构性描述，不是教材原话。"},
               "units": units}
        (EN / b / "unit_objectives.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        made.append((b, len(units), "derived", sum(1 for v in units.values() if v["objectives"])))

    print("生成 %d 册" % len(made))
    for b, n, src, ok in made:
        print("  %-12s %2d 单元 | %-8s 有目标 %2d" % (b, n, src, ok))
    tot = sum(n for _, n, _, _ in made)
    print("合计 %d 单元" % tot)


if __name__ == "__main__":
    main()
