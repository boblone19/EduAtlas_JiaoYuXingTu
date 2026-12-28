# -*- coding: utf-8 -*-
"""初中英语 5 册（en-g7a…en-g9a）自建能力点框架。

**为什么这一段要自建**：`D-673` 查清了 Marble 在 10 岁以上段只有高阶能力点
（Formal Debates / Performing Scripts / Grammar for Effect / Evaluating Arguments），
它假设母语孩子 12 岁早会日常对话，不再设基础口语与基础句法条目。所以初中段
借不到细粒度——这一段的 can-do 体系只能我们自己立。

**原材料已经有了**：`data/derived/concepts.json` 里英语 309 条概念中有 154 条落在
初中 5 册 39 个单元，形态正好是 can-do 句（动词开头，来自人教 2024 新版单元页
「In this unit, you will …」的四类目标）：

    introduce yourself and others.                                  交际
    talk about personal information in the simple present tense (be). 语言形式
    make your own personal profile.                                  产出
    explore how to make new friends.                                 主题探究

所以这一步不是重造条目，而是**给已有的 154 条判能力域**，让它们能和 Marble 那套
域体系对上话，然后接进单元页。

判域用动词规则（可解释、跨单元一致），不用「第几条＝哪个域」的位置法：
35 个单元是 4 条，另有 3 个单元 3 条、1 个单元 5 条，位置法一错位就整单元串域。

产物：`data/derived/en/jr_skill_framework.json`
    units[uid] = {name, no, skills[{domain, domain_cn, text, verb, concept_id}], domains_cn[]}
    grid = {domain: {n, units: [...]}}   # 全域盘点
"""
import json
import re
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONCEPTS = ROOT / "data" / "derived" / "concepts.json"
EN = ROOT / "data" / "derived" / "en"
OUT = EN / "jr_skill_framework.json"

JR_BOOKS = ("en-g7a", "en-g7b", "en-g8a", "en-g8b", "en-g9a")

DOM_CN = {
    "Speaking & Listening": "口语交际",
    "Grammar & Punctuation": "语法与标点",
    "Writing Composition": "写作",
    "Reading Comprehension": "阅读理解",
    "Vocabulary": "词汇",
    "English Thinking": "英语思维",
}

# 语言形式的标记：这些词一出现，这条讲的就是「用什么形式说」，归语法
FORM = re.compile(
    r"\b(tense|clauses?|voice|using|with since|comparative|superlative|"
    r"in the \w+ tense|-'s|-’s|in English|word order|prepositions?|"
    r"modal verbs?|infinitive|gerund|participle|imperatives?|"
    r"pronouns?|adverbs?|articles?|conjunctions?|nouns?|countable|uncountable|"
    r"plural|singular|possessive|passive|reported speech|direct speech)\b", re.I)

VERB_DOM = {
    "explore": "English Thinking", "discover": "English Thinking",
    "learn": "English Thinking", "find": "English Thinking",
    "understand": "English Thinking", "reflect": "English Thinking",
    "compare": "English Thinking", "explain": "English Thinking",
    "know": "English Thinking", "think": "English Thinking",
    "make": "Writing Composition", "write": "Writing Composition",
    "design": "Writing Composition", "create": "Writing Composition",
    "draft": "Writing Composition", "draw": "Writing Composition",
    "read": "Reading Comprehension", "retell": "Reading Comprehension",
    "identify": "Reading Comprehension",   # 「identify the features of a speech」是读文本特征
    "name": "Vocabulary", "spell": "Vocabulary",
    "appreciate": "English Thinking",   # 鉴赏/体会属主题探究
    "talk": "Speaking & Listening", "introduce": "Speaking & Listening",
    "ask": "Speaking & Listening", "answer": "Speaking & Listening",
    "discuss": "Speaking & Listening", "greet": "Speaking & Listening",
    "say": "Speaking & Listening", "describe": "Speaking & Listening",
    "share": "Speaking & Listening", "tell": "Speaking & Listening",
    "express": "Speaking & Listening", "give": "Speaking & Listening",
    "hear": "Speaking & Listening", "listen": "Speaking & Listening",
    "prepare": "Speaking & Listening", "present": "Speaking & Listening",
    "act": "Speaking & Listening", "perform": "Speaking & Listening",
    "sing": "Speaking & Listening", "recite": "Speaking & Listening",
    "use": "Speaking & Listening",
}


def first_verb(text: str) -> str:
    m = re.match(r"\s*([a-z]+)", text.lower())
    return m.group(1) if m else ""


def domain_of(text: str, verb: str) -> str:
    # 先看形式标记：can-do 句里出现时态/从句/using，讲的是语言形式，优先归语法
    if FORM.search(text):
        return "Grammar & Punctuation"
    return VERB_DOM.get(verb, "Speaking & Listening")


def main():
    cs = json.loads(CONCEPTS.read_text(encoding="utf-8"))["concepts"]
    jr = [c for c in cs if c.get("subject") == "en"
          and any((c.get("book_id") or "").startswith(b) for b in JR_BOOKS)]

    units = {}
    dom_units = collections.defaultdict(set)
    stat = collections.Counter()
    n_skill = 0
    for c in jr:
        uid = c["unit_id"]
        text = (c.get("text") or c.get("name") or "").strip()
        if not text:
            continue
        verb = first_verb(text)
        dom = domain_of(text, verb)
        u = units.setdefault(uid, {"name": None, "no": None,
                                   "book_id": c.get("book_id"), "skills": []})
        u["skills"].append({"domain": dom, "domain_cn": DOM_CN[dom], "text": text,
                            "verb": verb, "concept_id": c.get("id") or c.get("origin_id")})
        dom_units[dom].add(uid)
        stat[dom] += 1
        n_skill += 1

    # 单元名与序号从 knowledge_index 补，别从 concepts 猜
    n_units = 0
    for b in JR_BOOKS:
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        for k in ki.get("units") or []:
            uid = k["unit_id"]
            if uid in units:
                units[uid]["name"] = k.get("name")
                units[uid]["no"] = str(k.get("no") or "")
                n_units += 1

    for u in units.values():
        seen = []
        for s in u["skills"]:
            if s["domain"] not in seen:
                seen.append(s["domain"])
        u["domains_cn"] = [DOM_CN[d] for d in seen]

    grid = {}
    for dom in DOM_CN:
        us = sorted(dom_units.get(dom, set()))
        if not us:
            continue
        grid[DOM_CN[dom]] = {"n": stat[dom], "n_units": len(us), "units": us}

    doc = {
        "meta": {
            "generated_by": "scripts/build_en_jr_framework.py",
            "source": "data/derived/concepts.json（subject=en 且 book 在 en-g7a…en-g9a）",
            "note": "初中 5 册自建能力点：人教 2024 新版单元页四类目标（交际 / 语言形式 / 产出 / 主题探究）"
                    "逐条判域。这一段 Marble 只有高阶条目、借不到细粒度（D-673），所以 can-do 体系本项目自建。"
                    "判域用动词规则，带 tense/using/clauses 等语言形式标记的优先归语法。",
            "n_books": len(JR_BOOKS), "n_units": n_units, "n_skills": n_skill,
            "by_domain": dict(stat),
        },
        "domains": DOM_CN,
        "units": units,
        "grid": grid,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8",
                   newline="\n")
    print("初中 %d 册 %d 单元 %d 条 → %s (%.1f KB)" % (
        len(JR_BOOKS), n_units, n_skill, OUT.name, OUT.stat().st_size / 1024))
    for dom, v in grid.items():
        print("  %-8s %3d 条 / %2d 单元" % (dom, v["n"], v["n_units"]))
    for b in JR_BOOKS:
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        miss = [k["unit_id"] for k in ki["units"] if k["unit_id"] not in units]
        print("  %-8s 单元 %d，有自建能力点 %d%s" % (
            b, len(ki["units"]), len(ki["units"]) - len(miss),
            ("，缺 " + " ".join(miss)) if miss else ""))


if __name__ == "__main__":
    main()
