# -*- coding: utf-8 -*-
"""数学科「双星 / 多归属」归并只读 PoC。

目的：
- 验证同一数学概念在多册 / 多单元重复出现时，能否用保守规则产出候选 `bids[]`。
- 只读取 data/derived 下的现有产物，并写一份 PoC 报告 JSON；不接入 build_pair.py，
  不修改 output/web/map3d-pair.html，也不改变主盘渲染。

重要边界：
- `repeat_of` 是“同一句原文重复”的强线索，不等于人工确认的同一课程实体。
- `chains.json` 是单元 / 主题级螺旋链，只能作为复核上下文，不能直接把链上所有点合并。
- `unlock_edges.json` 是先修依赖；若候选点之间已有先修边，反而要警惕它们是“先后关系”，
  不是“同一星点的多个归属”。
- 所有 fuzzy 候选都必须人工复核后才能进入正式 `bids[]` 构建。
"""

import collections
import datetime
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DER = os.path.join(ROOT, "data", "derived")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from unit_theme import UNIT_THEME  # noqa: E402

BORROWED_BOOKS = {"math-g8a-hn", "math-g8b-hn", "math-g9b-hn"}
OUT = os.path.join(DER, "poc_binary_star_math.json")

# 保守阈值：先跑通候选发现，不追求召回率；正式接入前必须人工抽样校准。
FUZZY_JACCARD = 0.58
FUZZY_CONTAINMENT = 0.82
FUZZY_MIN_LEN = 6


def load(name):
    with open(os.path.join(DER, name), encoding="utf-8") as f:
        return json.load(f)


def norm_name(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[，。、；：？！“”‘’（）()【】《》〈〉·\-—…\[\]{}<>\"'`.,;:!?/\\|@#$%^&*_+=~]", "", s)
    return s


def domain_of(unit_id, theme_dom):
    theme = UNIT_THEME.get(unit_id)
    if not theme:
        return None
    return theme_dom.get(theme, {}).get("domain")


def make_record(c, supplement, theme_dom):
    unit_id = c.get("unit_id")
    return {
        "id": c["id"],
        "name": c.get("name", ""),
        "norm": norm_name(c.get("name")),
        "book_id": c.get("book_id"),
        "grade": c.get("grade"),
        "semester": c.get("semester"),
        "unit_id": unit_id,
        "unit_name": c.get("unit_name"),
        "type": c.get("type"),
        "domain": domain_of(unit_id, theme_dom),
        "theme": UNIT_THEME.get(unit_id),
        "br": 1 if c.get("book_id") in BORROWED_BOOKS else 0,
        "repeat_of": c.get("repeat_of"),
        "printed_page": c.get("printed_page"),
        "source": c.get("source"),
        "supplement": bool(supplement),
    }


def bigrams(s):
    if len(s) <= 1:
        return {s} if s else set()
    return {s[i:i + 2] for i in range(len(s) - 1)}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    aa, bb = bigrams(a), bigrams(b)
    union = aa | bb
    return len(aa & bb) / len(union) if union else 0.0


def containment(a, b):
    if not a or not b:
        return 0.0
    aa, bb = bigrams(a), bigrams(b)
    return len(aa & bb) / min(len(aa), len(bb))


def brief(r):
    return {
        "id": r["id"],
        "name": r["name"],
        "book_id": r["book_id"],
        "grade": r["grade"],
        "semester": r["semester"],
        "unit_id": r["unit_id"],
        "unit_name": r["unit_name"],
        "type": r["type"],
        "domain": r["domain"],
        "theme": r["theme"],
        "br": r["br"],
        "repeat_of": r["repeat_of"],
        "printed_page": r["printed_page"],
        "supplement": r["supplement"],
    }


def main():
    theme_dom = load("marble_map.json")["themes"]
    main_concepts = load("concepts.json")["concepts"]
    supplement_concepts = load("concepts_supplement.json")["concepts"]

    records = []
    for c in main_concepts:
        if c.get("subject") == "math" and c.get("grade") and c.get("semester") in ("a", "b"):
            records.append(make_record(c, False, theme_dom))
    for c in supplement_concepts:
        if c.get("subject") == "math":
            records.append(make_record(c, True, theme_dom))

    by_id = {r["id"]: r for r in records}

    unit_chains = collections.defaultdict(set)
    chains_data = load("chains.json")
    for theme in chains_data["themes"]:
        for item in theme.get("items", []):
            if item.get("u"):
                unit_chains[item["u"]].add(theme["name"])

    edge_pairs = set()
    for e in load("unlock_edges.json")["edges"]:
        edge_pairs.add((e["a"], e["b"]))
        edge_pairs.add((e["b"], e["a"]))

    candidates = {}

    def add_candidate(a, b, signal, score, reasons):
        if a["id"] == b["id"]:
            return
        key = tuple(sorted((a["id"], b["id"])))
        shared_chains = sorted(unit_chains.get(a["unit_id"], set()) & unit_chains.get(b["unit_id"], set()))
        prereq_warning = (a["id"], b["id"]) in edge_pairs
        if key in candidates:
            old = candidates[key]
            old["signals"] = sorted(set(old["signals"] + [signal]))
            old["reasons"] = sorted(set(old["reasons"] + reasons))
            old["score"] = max(old["score"], score)
            old["shared_chain_themes"] = sorted(set(old.get("shared_chain_themes", []) + shared_chains))
            old["prerequisite_edge_warning"] = old["prerequisite_edge_warning"] or prereq_warning
            return

        if signal in ("explicit_repeat", "exact_name"):
            confidence = "high"
        elif shared_chains and not prereq_warning:
            confidence = "medium"
        else:
            confidence = "low"
        if prereq_warning:
            reasons = reasons + ["存在先修边：可能是依赖关系，不能直接当作同一归属"]
        if shared_chains:
            reasons = reasons + ["共享单元主题链：" + "、".join(shared_chains)]

        candidates[key] = {
            "confidence": confidence,
            "signals": [signal],
            "score": round(score, 4),
            "reasons": reasons,
            "shared_chain_themes": shared_chains,
            "prerequisite_edge_warning": prereq_warning,
            "a": brief(a),
            "b": brief(b),
        }

    # 1) 显式 repeat_of：同一句原文在后续册次重复出现。
    for r in records:
        target_id = r.get("repeat_of")
        if target_id and target_id in by_id:
            add_candidate(by_id[target_id], r, "explicit_repeat", 1.0,
                          ["源数据 repeat_of 显式指向首次出现记录"])

    # 2) 规范化名称完全相同，且跨册 / 跨单元。
    name_groups = collections.defaultdict(list)
    for r in records:
        if r["norm"]:
            name_groups[r["norm"]].append(r)
    for group in name_groups.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if a["book_id"] != b["book_id"] or a["unit_id"] != b["unit_id"]:
                    add_candidate(a, b, "exact_name", 0.95,
                                  ["规范化名称完全相同", "跨册或跨单元出现"])

    # 3) 同知识域、同类型、跨册的模糊名称候选；只做人工复核候选，不自动合并。
    for i, a in enumerate(records):
        for b in records[i + 1:]:
            if a["book_id"] == b["book_id"]:
                continue
            if not a["domain"] or a["domain"] != b["domain"]:
                continue
            if a["type"] != b["type"]:
                continue
            if a["norm"] == b["norm"]:
                continue
            jac = jaccard(a["norm"], b["norm"])
            cont = containment(a["norm"], b["norm"])
            if jac >= FUZZY_JACCARD or (cont >= FUZZY_CONTAINMENT and min(len(a["norm"]), len(b["norm"])) >= FUZZY_MIN_LEN):
                add_candidate(a, b, "fuzzy_name", max(jac, cont),
                              ["同知识域且同类型", "名称字符相似度达到 PoC 阈值"])

    candidate_list = list(candidates.values())
    rank = {"high": 0, "medium": 1, "low": 2}
    candidate_list.sort(key=lambda x: (rank[x["confidence"]], -x["score"], x["a"]["id"], x["b"]["id"]))

    # 单元 / 主题级链只是复核上下文：它能说明“同一主题跨册发展”，不能直接证明两个星点是同一实体。
    theme_units = collections.defaultdict(set)
    theme_points = collections.Counter()
    for theme in chains_data["themes"]:
        for item in theme.get("items", []):
            unit_id = item.get("u")
            if unit_id:
                theme_units[theme["name"]].add(unit_id)
    for r in records:
        for theme_name in unit_chains.get(r["unit_id"], ()):
            theme_points[theme_name] += 1
    chain_context = {
        "themes": len(theme_units),
        "cross_book_themes": sum(
            1 for units in theme_units.values()
            if len({u.rsplit("-u", 1)[0] for u in units}) > 1
        ),
        "chain_units": len({u for units in theme_units.values() for u in units}),
        "points_in_chain_units": sum(1 for r in records if unit_chains.get(r["unit_id"])),
        "top_themes": [
            {
                "theme": theme_name,
                "units": len(units),
                "books": len({u.rsplit("-u", 1)[0] for u in units}),
                "points": theme_points[theme_name],
            }
            for theme_name, units in sorted(
                theme_units.items(), key=lambda kv: theme_points[kv[0]], reverse=True
            )[:10]
        ],
    }

    summary = {
        "generated_at": datetime.date.today().isoformat(),
        "scope": "math only; read-only PoC; not integrated into build_pair or map3d-pair.html",
        "records": len(records),
        "by_type": dict(collections.Counter(r["type"] or "unknown" for r in records)),
        "by_domain": dict(collections.Counter(r["domain"] or "UNKNOWN" for r in records)),
        "explicit_repeat_pairs": sum(1 for x in candidate_list if "explicit_repeat" in x["signals"]),
        "exact_name_pairs": sum(1 for x in candidate_list if "exact_name" in x["signals"]),
        "fuzzy_name_pairs": sum(1 for x in candidate_list if "fuzzy_name" in x["signals"]),
        "candidate_pairs_total": len(candidate_list),
        "high_confidence": sum(1 for x in candidate_list if x["confidence"] == "high"),
        "medium_confidence": sum(1 for x in candidate_list if x["confidence"] == "medium"),
        "low_confidence": sum(1 for x in candidate_list if x["confidence"] == "low"),
        "shared_chain_pairs": sum(1 for x in candidate_list if x["shared_chain_themes"]),
        "prerequisite_warning_pairs": sum(1 for x in candidate_list if x["prerequisite_edge_warning"]),
        "theme_chain_context": chain_context,
        "thresholds": {
            "fuzzy_jaccard": FUZZY_JACCARD,
            "fuzzy_containment": FUZZY_CONTAINMENT,
            "fuzzy_min_len": FUZZY_MIN_LEN,
        },
        "next_step": "人工复核 high/medium 候选；确认后再生成正式 bids 映射，禁止把 fuzzy 结果直接写入静态 payload。",
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "candidates": candidate_list}, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\nTop candidates:")
    for x in candidate_list[:15]:
        print("[%s/%s] %s ~ %s | %s -> %s | chains=%s prereq=%s" % (
            x["confidence"], ",".join(x["signals"]), x["a"]["name"], x["b"]["name"],
            x["a"]["book_id"], x["b"]["book_id"],
            ",".join(x["shared_chain_themes"]) or "-", x["prerequisite_edge_warning"]))
    print("\n写出", OUT)


if __name__ == "__main__":
    main()
