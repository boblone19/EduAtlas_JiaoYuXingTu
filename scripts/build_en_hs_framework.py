# -*- coding: utf-8 -*-
"""高中英语 7 册（en-b1…en-s4）自建能力点框架。

**与初中（`build_en_jr_framework.py`）的差别**：初中要自己立 can-do（`concepts.json`
那 154 条），因为人教 2024 初中单元页的四类目标只落到 concepts 里；高中反过来，
教材单元页「In this unit, you will …」的四条原文**早就抽出来了**
（`data/derived/en/<book>/unit_objectives.json`，`meta.source == "printed"`，
36 单元 100% 覆盖，D-675），所以高中这一步不是造条目，而是**给这 145 条 printed
原文判能力域**，让它们能和 Marble 的域体系对上话。

高中这四条形态极规整（36 单元里 35 个是 4 条、1 个 5 条），几乎就是固定的四类：
读（read about…）／听说（listen to and talk about…）／写（write…）／主题探究
（learn about…、explore…）。首动词就是类别标记，`FORM` 正则在这批文本上零命中
（高中 objectives 不含时态、从句这类术语），判域比初中还干净。

判域函数直接复用初中的（`FORM` / `VERB_DOM` / `first_verb` / `domain_of`），
保证两个学段口径一致。

产物：`data/derived/en/hs_skill_framework.json`
    units[uid] = {name, no, book_id, skills[{domain, domain_cn, text, verb}], domains_cn[]}
    grid = {domain: {n, n_units, units}}
"""
import json
import re
import collections
from pathlib import Path

from build_en_jr_framework import (DOM_CN, FORM, VERB_DOM, first_verb,  # noqa
                                  domain_of)

# 复合目标：「read about the pros and cons …, and write your opinions」这类一句里两个
# 动作，按首动词只能落一个域，另一域会丢。高中这批里有 2 条（s1-u2、s3-u2）是「读后写观点」，
# 给个副域标上，比强行二选一准确。
ALT = ((re.compile(r",?\s*and\s+write\b", re.I), "Writing Composition"),)

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "data" / "derived" / "en"
OUT = EN / "hs_skill_framework.json"

HS_BOOKS = ("en-b1", "en-b2", "en-b3", "en-s1", "en-s2", "en-s3", "en-s4")


def main():
    units = {}
    dom_units = collections.defaultdict(set)
    stat = collections.Counter()
    n_skill = 0
    n_units = 0

    for b in HS_BOOKS:
        # 单元名/序号走 knowledge_index，目标原文走 unit_objectives，两处各取所长
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        meta = {k["unit_id"]: k for k in ki.get("units") or []}
        uo_p = EN / b / "unit_objectives.json"
        if not uo_p.exists():
            print("缺 %s（高中 7 册都该有 printed 目标）" % uo_p)
            continue
        uo = json.loads(uo_p.read_text(encoding="utf-8"))
        src = (uo.get("meta") or {}).get("source")
        if src != "printed":
            print("%s 的 objectives 不是 printed（%s），跳过" % (b, src))
            continue
        for uid, u in (uo.get("units") or {}).items():
            objs = [str(o).strip() for o in (u.get("objectives") or []) if str(o).strip()]
            if not objs:
                continue
            skills = []
            for o in objs:
                v = first_verb(o)
                d = domain_of(o, v)
                sk = {"domain": d, "domain_cn": DOM_CN[d], "text": o, "verb": v}
                for pat, d2 in ALT:
                    if pat.search(o) and d2 != d:
                        sk["alt"] = d2
                        sk["alt_cn"] = DOM_CN[d2]
                        dom_units[d2].add(uid)
                        break
                skills.append(sk)
                dom_units[d].add(uid)
                stat[d] += 1
                n_skill += 1
            seen = []
            for s in skills:
                for dd in (s["domain"], s.get("alt")):
                    if dd and dd not in seen:
                        seen.append(dd)
            k = meta.get(uid) or {}
            units[uid] = {"name": u.get("name") or k.get("name"), "no": str(k.get("no") or ""),
                          "book_id": b, "skills": skills,
                          "domains_cn": [DOM_CN[d] for d in seen]}
            n_units += 1

    grid = {}
    for dom in DOM_CN:
        us = sorted(dom_units.get(dom, set()))
        if not us:
            continue
        grid[DOM_CN[dom]] = {"n": stat[dom], "n_units": len(us), "units": us}

    doc = {
        "meta": {
            "generated_by": "scripts/build_en_hs_framework.py",
            "source": "data/derived/en/<book>/unit_objectives.json（meta.source == printed，"
                      "教材单元页「In this unit, you will …」原文）",
            "note": "高中 7 册自建能力点：145 条 printed 原文逐条判域，判域函数复用初中那套"
                    "（FORM 优先、首动词映射）。高中 objectives 形态固定为读／听说／写／主题探究"
                    "四类，FORM 在这批文本上零命中。Marble 在 9–12 段只有 CCSS ELA 高阶条目"
                    "（D-673），只作对标。",
            "n_books": len(HS_BOOKS), "n_units": n_units, "n_skills": n_skill,
            "by_domain": dict(stat),
        },
        "domains": DOM_CN,
        "units": units,
        "grid": grid,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8",
                   newline="\n")
    print("高中 %d 册 %d 单元 %d 条 → %s (%.1f KB)" % (
        len(HS_BOOKS), n_units, n_skill, OUT.name, OUT.stat().st_size / 1024))
    for dom, v in grid.items():
        print("  %-8s %3d 条 / %2d 单元" % (dom, v["n"], v["n_units"]))
    for b in HS_BOOKS:
        ki = json.loads((EN / b / "knowledge_index.json").read_text(encoding="utf-8"))
        miss = [k["unit_id"] for k in ki["units"] if k["unit_id"] not in units]
        print("  %-8s 单元 %d，有自建能力点 %d%s" % (
            b, len(ki["units"]), len(ki["units"]) - len(miss),
            ("，缺 " + " ".join(miss)) if miss else ""))


if __name__ == "__main__":
    main()
