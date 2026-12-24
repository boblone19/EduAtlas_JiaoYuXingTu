# -*- coding: utf-8 -*-
"""Marble 迁移边分诊（D-311）。

背景：clean 图里有 229 条 `src=marble` 的边，是从 Marble micro-topic 对位迁过来的，
没有一条带人工 reason。它们不是"缺一句文案"，而是"可能判错了"——例如
`理解加、减法的含义 → 知道什么是平均分`(hard) 这种跨度，A0~A8 只保结构、管不了语义。

本脚本只做**确定性信号**，不下判断：
  1 是否同单元    2 印刷页序（a 的页 < b 的页）    3 年级跨度
  4 删掉这条后 b 有没有别的入边                   5 删掉这条后 a 还能不能走到 b（替代路径）
判断（keep / keep 降 soft / drop + reason）由人写进 `data/derived/marble_edge_review.json`。

产物：`docs/marble-edge-triage.md`（可排序清单，按册/页排）、`data/derived/marble_edge_triage.json`（同数据）
"""
import collections
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN = os.path.join(ROOT, "data/derived/unlock_edges_clean.json")
CONC = os.path.join(ROOT, "data/derived/concepts.json")
SUPP = os.path.join(ROOT, "data/derived/concepts_supplement.json")
OUT_MD = os.path.join(ROOT, "docs/marble-edge-triage.md")
OUT_JSON = os.path.join(ROOT, "data/derived/marble_edge_triage.json")

SEM = {"a": 0, "b": 1}


def load_meta():
    meta = {}
    d = json.load(io.open(CONC, encoding="utf-8"))
    for c in d["concepts"]:
        meta[c["id"]] = c
    if os.path.exists(SUPP):
        s = json.load(io.open(SUPP, encoding="utf-8"))
        for c in s.get("concepts") or []:
            meta[c["id"]] = c
    return meta


def okey(c):
    return ((c.get("grade") or 99) - 1) * 2 + SEM.get(c.get("semester") or "a", 0),
    # 教材印刷序是唯一口径；页缺就排到单元末尾


def sort_key(c):
    return ((c.get("grade") or 99), SEM.get(c.get("semester") or "a", 0),
            c.get("unit_index") or 99, c.get("printed_page") or 9999, c["id"])


def main():
    meta = load_meta()
    d = json.load(io.open(CLEAN, encoding="utf-8"))
    edges = d["edges"]
    cand = [e for e in edges if (e.get("src") or "") == "marble" and not e.get("reason")]

    succ = collections.defaultdict(set)
    indeg = collections.Counter()
    for e in edges:
        succ[e["a"]].add(e["b"])
        indeg[e["b"]] += 1

    def reach(src, dst, skip):
        """不走 skip 这条边，src 能否到达 dst。"""
        seen, stack = set(), [src]
        while stack:
            u = stack.pop()
            if u == dst:
                return True
            if u in seen:
                continue
            seen.add(u)
            for v in succ[u]:
                if (u, v) == skip:
                    continue
                stack.append(v)
        return False

    rows = []
    for e in cand:
        a, b = meta.get(e["a"], {}), meta.get(e["b"], {})
        pa, pb = a.get("printed_page"), b.get("printed_page")
        same_unit = bool(a.get("unit_id")) and a.get("unit_id") == b.get("unit_id")
        if a.get("book_id") != b.get("book_id"):
            page = "跨册"                     # 不同册的页码不可比，别拿来做"倒页"判据
        elif pa and pb:
            page = "顺" if pa < pb else ("同页" if pa == pb else "倒")
        else:
            page = "缺页"
        gspan = (b.get("grade") or 0) - (a.get("grade") or 0)
        other_in = max(indeg[e["b"]] - 1, 0)
        alt = reach(e["a"], e["b"], (e["a"], e["b"]))
        rows.append({
            "a": e["a"], "b": e["b"], "w": e["w"],
            "book": b.get("book_id") or "?", "a_book": a.get("book_id") or "?",
            "unit": b.get("unit_index"), "a_unit": a.get("unit_index"),
            "a_name": a.get("name") or e["a"], "b_name": b.get("name") or e["b"],
            "a_page": pa, "b_page": pb, "same_unit": same_unit, "page": page,
            "gspan": gspan, "sspan": (b.get("semester") or "") != (a.get("semester") or ""),
            "other_in": other_in, "alt_path": alt,
        })

    rows.sort(key=lambda r: (sort_key(meta[r["b"]]), r["a_name"]))
    json.dump({"note": "本文件由 scripts/triage_marble_edges.py 生成，数字不要手改",
               "count": len(rows), "rows": rows},
              io.open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def need(r):
        """建议先看哪几条：同册顺页且同单元的多半真；跨册跨度大、页倒、无替代的最可疑。"""
        if r["page"] == "倒":
            return "倒页"
        if r["gspan"] >= 3:
            return "跨度大"
        if not r["same_unit"] and r["gspan"] >= 1 and r["w"] == "hard":
            return "跨册硬"
        return "常规"

    L = ["# Marble 迁移边分诊（%d 条）" % len(rows), "",
         "> 本文件由 `scripts/triage_marble_edges.py` 生成，数字不要手改。",
         "> 判断写进 `data/derived/marble_edge_review.json`：`keep` / `keep`+降软 / `drop` + reason。",
         "",
         "这些边全部 `src=marble`、无 reason——不是缺一句文案，而是可能判错。A0~A8 只保结构，",
         "管不了语义跨度（例：`理解加、减法的含义 → 知道什么是平均分` hard）。",
         "",
         "| # | 册 | 依赖方所在单元 | 先修 a | 依赖 b | 强度 | 同单元 | 页 | 年级跨 | b 其他入边 | 替代路径 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append("| %d | %s | u%s | %s | %s | %s | %s | %s | %+d | %d | %s |"
                 % (i, r["book"], r["unit"], r["a_name"][:26], r["b_name"][:26], r["w"],
                    "是" if r["same_unit"] else "否", r["page"], r["gspan"], r["other_in"],
                    "有" if r["alt_path"] else "无"))
    cnt = collections.Counter(need(r) for r in rows)
    L += ["", "## 按可疑度分组", "",
          "| 类型 | 条数 | 含义 |", "|---|---|---|",
          "| 倒页 | %d | a 的印刷页在 b 之后 → 方向或点选错了，最先看 |" % cnt["倒页"],
          "| 跨度大 | %d | 年级差 ≥3 的 hard 边，多半是 Marble 簇迁移带进来的 |" % cnt["跨度大"],
          "| 跨册硬 | %d | 跨册且 hard：跨册 hard 只该出现在真接力线（分数→分式那种） |" % cnt["跨册硬"],
          "| 常规 | %d | 同册、页序顺，逐条判「是不是真前置」 |" % cnt["常规"]]
    io.open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("无 reason 的 marble 边", len(rows), "→", OUT_MD)
    print("分组", dict(cnt))


if __name__ == "__main__":
    main()
