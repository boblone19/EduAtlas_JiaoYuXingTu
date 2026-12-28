# -*- coding: utf-8 -*-
"""生成英语单元的「能力域 + 参考条目」，以及全局的「学段 × 域」能力点指南。

**为什么不是逐单元精确挂条目**：第一版试过（TF-IDF 余弦 + 域加成），251 个单元挂了 753 条，
抽检直接崩——`en-g3a-u1 Hello!`（打招呼、报名字）被挂到「Knowing all letters」与
「Evaluating a Speaker's Argument」，`en-g7a-u1` 因为命中 make / new 挂到「Colons after labels」，
`en-rm-g3a-u1 Greetings` 因为命中 down 挂到「Planning Ideas Before Writing」。

根因不是阈值：教材单元是「话题 + 功能 + 语法」（Greetings / Around the world / Time to Relax），
Marble 条目是「能力」（cite evidence / evaluate arguments），词面上重叠的全是话题词与虚词。
所以逐单元自动锚定做不出来，硬做只会产出看起来精细、实际误导的数据。

**改成两层，都能站住**：
  ① 单元 → 能力域（这是可靠的：11 册取 concepts.json 的单元目标按 cls_en 计票，
     其余册按 goal/objectives 的中英文关键词规则判；判不出的留空，不猜）；
  ② 域 → 参考条目（同域、同学段、verdict=transferable，按 centrality 降序、
     年龄接近度次之，每个单元给 3 条、每格给 4 条，明确是「这个域在你这个年龄段的
     可借条目」，不是「这条属于这个单元」）。

逐单元的精确锚定仍需人工，脚本不假装能做。
"""
import json
import re
import sys
import collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import marble_scopes as MS  # noqa: E402

EN_DIR = ROOT / "data" / "derived" / "en"
IDX = ROOT / "data" / "derived" / "marble_en_index.json"
CONCEPTS = ROOT / "data" / "derived" / "concepts.json"
GUIDE = EN_DIR / "marble_skill_guide.json"

UNIT_REFS = 3
GRID_REFS = 4
ANCHOR = {"prim": 9, "jr": 13, "hs": 16}

CN_RULES = [
    ("Phonics & Word Reading", ["字母", "发音", "拼读", "音标", "读音"]),
    ("Grammar & Punctuation", ["语法", "时态", "句型", "句式", "单数", "复数", "一般现在",
                               "be going to", "过去式", "was / were", "was/were", "动名词",
                               "序数词", "比较级", "最高级", "should", "shall we"]),
    ("Writing Composition", ["写作", "写一写", "仿写", "书写", "写一篇", "写句子", "步骤", "秋游"]),
    ("Reading Comprehension", ["阅读", "读一读", "读懂", "课文", "故事", "复述"]),
    ("Vocabulary", ["单词", "词汇", "词语", "认读", "词组", "反义词"]),
    ("Speaking & Listening", ["打招呼", "问好", "问候", "介绍", "对话", "交流", "询问",
                              "邀请", "谈论", "说一说", "听说", "表达", "问路", "点餐",
                              "商量", "请求", "告诉", "描述", "问答"]),
]
EN_RULES = [
    ("Phonics & Word Reading", ["letter", "sound", "phonic", "phoneme", "spell"]),
    ("Grammar & Punctuation", ["grammar", "tense", "clause", "sentence", "punctuat", "voice",
                               "past tense", "be going to", "gerund", "ordinal",
                               "comparative", "superlative", "passive"]),
    ("Writing Composition", ["write", "writing", "essay", "profile", "draft", "paragraph"]),
    ("Reading Comprehension", ["read", "reading", "passage", "text", "comprehend", "literature",
                               "story", "story time"]),
    ("Speaking & Listening", ["talk", "listen", "speak", "discuss", "present", "conversation",
                              "pronunciation", "greet", "greeting", "introduce", "hello",
                              "ask for", "say"]),
    ("Vocabulary", ["vocabulary", "word", "expression", "phrase", "idiom"]),
    ("English Thinking", ["explore", "discover", "reflect", "understand"]),
]
# 复习 / 测评单元：本质是回顾既有单元，没有单一新域——留空是结论，不是漏判
REVIEW = re.compile(r"review|assessment|复习|测评|复盘|阶段测", re.I)

WORD = re.compile(r"[a-z][a-z'-]*")


def stage_of_book(book):
    if book.startswith("en-rm-") or re.match(r"^en-g[3-6]", book):
        return "prim"
    if re.match(r"^en-g[789]", book):
        return "jr"
    return "hs"


def unit_text(u):
    parts = [u.get("name") or "", u.get("goal") or "", u.get("lead") or ""]
    parts += list(u.get("questions") or [])
    parts += [p for p in (u.get("patterns") or []) if isinstance(p, str)]
    # 人教小学的 points 是课时结构，title 里夹着「字母 ou/ow」「Story time」这类信号
    for p in (u.get("points") or []):
        if isinstance(p, dict) and p.get("title"):
            parts.append(str(p["title"]))
    return " ".join(parts)


def _add(c, text, w):
    low = text.lower()
    words = set(WORD.findall(low))
    for dom, keys in CN_RULES:
        for k in keys:
            if k in text:
                c[dom] += w
    for dom, keys in EN_RULES:
        for k in keys:
            if k in words:
                c[dom] += w
            elif k in low:
                c[dom] += w // 2


def rule_domains(text, objs=()):
    """返回按票数降序的域列表（最多 3 个）。复习/测评单元返回空——留空是结论。

    objs 是单元目标层（教材原文或派生），一条一句、句首就是能力动词，
    比我方 goal 的散文可靠得多，权重给到 4（普通叙述 2）。
    """
    if REVIEW.search(text):
        return []
    c = collections.Counter()
    _add(c, text, 2)
    for o in objs:
        _add(c, str(o), 4)
    if not c and ("?" in text or "？" in text):
        c["Speaking & Listening"] = 1
    return [d for d, n in c.most_common(3) if n >= 4] or ([c.most_common(1)[0][0]] if c else [])


def main():
    idx = json.loads(IDX.read_text(encoding="utf-8"))
    cand = [t for t in idx["topics"] if t["verdict"] == "transferable"]
    by = collections.defaultdict(list)
    for t in cand:
        by[(t["stage"], t["domain"])].append(t)
    for k, arr in by.items():
        # 中心度优先、起点低次之：母语课 9 岁的「高阶阅读策略」对 EFL 9 岁并不合适，
        # 年龄对齐在 EFL 场景会失效，改用 Marble 自己给的中心度挑更基础的能力点。
        arr.sort(key=lambda t: (-(t["centrality"] or 0.0), (t["age_start"] or 99), t["name"] or ""))

    cs = json.loads(CONCEPTS.read_text(encoding="utf-8"))["concepts"]
    per = collections.defaultdict(collections.Counter)
    for c in cs:
        if c.get("subject") != "en" or not c.get("grade"):
            continue
        per[c["unit_id"]][MS.cls_en(c)] += 1
    mdom = {k: [d for d, _ in v.most_common(2)] for k, v in per.items()}

    books = sorted(p.name for p in EN_DIR.iterdir()
                   if p.is_dir() and not p.name.startswith("_")
                   and (p / "knowledge_index.json").exists())
    # 自建能力点：初中 5 册（concepts 的 154 条 can-do，D-686）+ 高中 7 册（教材单元页
    # printed 原文 145 条，D-687）。两段 Marble 都只有高阶条目、借不到细粒度，所以本单元
    # 能力点用我们自己这套，Marble 降为「可对标的更高阶目标」。
    fw = {}
    for name in ("jr_skill_framework.json", "hs_skill_framework.json"):
        fw_p = EN_DIR / name
        if fw_p.exists():
            fw.update(json.loads(fw_p.read_text(encoding="utf-8")).get("units") or {})
    stat = collections.Counter()
    tot_u = 0
    for book in books:
        st = stage_of_book(book)
        ki = json.loads((EN_DIR / book / "knowledge_index.json").read_text(encoding="utf-8"))
        uo_p = EN_DIR / book / "unit_objectives.json"
        uo = json.loads(uo_p.read_text(encoding="utf-8"))["units"] if uo_p.exists() else {}
        uo_src = json.loads(uo_p.read_text(encoding="utf-8"))["meta"]["source"] if uo_p.exists() else None
        out = {"book_id": book, "stage": st,
               "meta": {"generated_by": "scripts/build_en_skill_refs.py",
                        "index": "data/derived/marble_en_index.json",
                        "note": "单元只定能力域（可多域）；refs 是同域同学段的参考条目，不是「属于本单元」的映射。"
                                "精确锚定需人工。"},
               "units": {}}
        for u in ki.get("units") or []:
            uid = u["unit_id"]
            tot_u += 1
            objs = list((uo.get(uid) or {}).get("objectives") or [])
            if not objs:
                objs = [str(x) for x in (u.get("objectives") or []) if isinstance(x, str)]
            doms = mdom.get(uid) or []
            src = "concepts" if doms else "rule"
            if not doms:
                doms = rule_domains(unit_text(u), objs)
                src = "rule" if doms else "none"
            refs, seen = [], set()
            if doms:
                # 一个单元常横跨读/说/写几域，按域轮流各取一条，不把 3 条全堆在首域
                for rounds in range(UNIT_REFS):
                    for d in doms[:3]:
                        pool = by.get((st, d), [])
                        if rounds >= len(pool):
                            continue
                        t = pool[rounds]
                        if t["id"] in seen:
                            continue
                        seen.add(t["id"])
                        refs.append({"id": t["id"], "name": t["name"], "domain": t["domain"],
                                     "domain_cn": t["domain_cn"],
                                     "age": "%s-%s" % (t["age_start"], t["age_end"]),
                                     "centrality": t["centrality"]})
                        if len(refs) >= UNIT_REFS:
                            break
                    if len(refs) >= UNIT_REFS:
                        break
            own = (fw.get(uid) or {}).get("skills") or []
            out["units"][uid] = {"name": u.get("name"), "no": u.get("no"),
                                 "domains": doms,
                                 "domains_cn": [MS.EN_DOM_CN.get(d, d) for d in doms],
                                 "domain_source": src,
                                 "own_skills": own,
                                 "objectives": objs,
                                 "objectives_source": (uo_src if uid in uo
                                                       else ("printed" if u.get("objectives") else None)),
                                 "refs": refs}
            stat[src] += 1
        (EN_DIR / book / "skill_refs.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    grid = []
    for st, scn in (("prim", "小学"), ("jr", "初中"), ("hs", "高中")):
        for dom in MS.EN_DOM_CN:
            arr = by.get((st, dom), [])
            if not arr:
                continue
            min_age = min((t["age_start"] or 99) for t in arr)
            # Marble 是母语课：10 岁以上那一段没有「基础口语/基础句法」条目（它假设母语孩子早会了），
            # 所以该段池子即使条数不少，也只能给高阶能力——这是要自建信号，不是可借信号。
            tier = "基础层可借" if min_age <= 9 else "仅高阶，需自建"
            grid.append({"stage": st, "stage_cn": scn, "domain": dom,
                         "domain_cn": MS.EN_DOM_CN[dom], "n_avail": len(arr),
                         "min_age": min_age, "tier": tier,
                         "refs": [{"id": t["id"], "name": t["name"],
                                   "age": "%s-%s" % (t["age_start"], t["age_end"]),
                                   "centrality": t["centrality"]} for t in arr[:GRID_REFS]]})
    doc = {"meta": {"generated_by": "scripts/build_en_skill_refs.py",
                    "index": "data/derived/marble_en_index.json",
                    "note": "按学段 × 域的参考清单：该域在该段有多少条可迁移条目、推荐前几条。"
                            "tier=基础层可借 表示池内有 9 岁及以下的基础条目；"
                            "tier=仅高阶，需自建 表示该段 Marble 只有高阶能力点，借不到细粒度。"
                            "条目原文见 marble_en_index.json。",
                    "n_units": tot_u,
                    "unit_stats": dict(stat)},
           "grid": grid}
    GUIDE.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("册 %d 单元 %d；域来源 %s" % (len(books), tot_u, dict(stat)))
    print("指南格 %d 个 → %s" % (len(grid), GUIDE.name))
    for g in grid:
        print("  %-4s %-30s %-12s 可借 %2d 条 | %s" % (g["stage_cn"], g["domain"], g["tier"],
              g["n_avail"], " / ".join(r["name"][:22] for r in g["refs"][:3])))


if __name__ == "__main__":
    main()
