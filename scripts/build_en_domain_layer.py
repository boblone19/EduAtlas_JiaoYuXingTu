# -*- coding: utf-8 -*-
"""把「40 个统一领域 + 两套教材单元」落成一张可消费的图。

设计（与 docs/en-editions-merge.md 第 5 节一致）：
  领域节点  40 个，两套共用，不按教材复制
  单元节点  按册×单元，挂 edition / series 标签，连到领域
  member    单元 -> 领域（一个单元可多领域）
  same_content  跨教材「讲同一件事」的单元对（带置信度，不硬合并）

输出：
  data/derived/en-merge/graph.json   机器可读图（含统计与校验结果）
  docs/en-domain-layer.md            结构说明 + 统计 + 消费方式

用法：python scripts/build_en_domain_layer.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from align_en_editions import DOMAINS, MAPPING  # noqa: E402  同目录复用同一份领域表

EN = ROOT / "data" / "derived" / "en"
EN_RM = ROOT / "data" / "derived" / "en-rm"
OUT_DIR = ROOT / "data" / "derived" / "en-merge"
OUT_MD = ROOT / "docs" / "en-domain-layer.md"

CN = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六"}
STOP = {"my", "our", "the", "a", "an", "and", "of", "in", "on", "at", "to", "is",
        "are", "you", "your", "we", "i", "it", "this", "that", "with", "for"}


def grade_label(book_id: str, edition: str) -> str:
    """en-g3a / en-rm-g6b -> 三上 / 六下。"""
    tag = book_id.split("-")[-1]          # g3a
    g, sem = int(tag[1]), tag[2]
    return f"{CN[g]}年级{'上' if sem == 'a' else '下'}"


def tokens(text: str) -> set[str]:
    words = {w.lower() for w in re.findall(r"[A-Za-z’']+", text)}
    return {w for w in words if w not in STOP and len(w) > 2}


def load_units() -> list[dict]:
    units: list[dict] = []
    for b in sorted(EN.iterdir()):
        if not b.is_dir():
            continue
        meta = json.loads((b / "meta.json").read_text(encoding="utf-8"))
        themes = json.loads((b / "themes.json").read_text(encoding="utf-8"))["units"]
        for u in json.loads((b / "units.json").read_text(encoding="utf-8"))["units"]:
            label = themes.get(str(u["no"]), u["name"])
            goal = " / ".join(u.get("objectives", []))
            units.append({
                "id": f"en:unit:{b.name}-u{u['no']}", "kind": "unit",
                "edition": "湘少版", "series": "湘少版", "book": b.name,
                "grade": grade_label(b.name, "湘少版"), "unit_no": u["no"],
                "name": u["name"], "label": label, "goal": goal,
                "pages": u.get("pages", {}), "source_pdf": meta.get("source_pdf", ""),
                "domains": list(MAPPING[label]),
                "_tokens": tokens(label + " " + goal),
            })
    for b in sorted(EN_RM.iterdir()):
        if not b.is_dir():
            continue
        meta = json.loads((b / "meta.json").read_text(encoding="utf-8"))
        for u in json.loads((b / "units.json").read_text(encoding="utf-8"))["units"]:
            units.append({
                "id": f"en:unit:{b.name}-u{u['no']}", "kind": "unit",
                "edition": "人教社", "series": f"人教社{meta.get('series', '')}".strip(),
                "book": b.name, "grade": grade_label(b.name, "人教社"),
                "unit_no": u["no"], "name": u["name"], "label": u["name"],
                "goal": u.get("goal", ""), "pages": u.get("pages", {}),
                "source_pdf": meta.get("source_pdf", ""),
                "domains": list(MAPPING[u["name"]]),
                "_tokens": tokens(u["name"] + " " + u.get("goal", "")),
            })
    return units


def pair_same_content(units: list[dict]) -> list[dict]:
    """跨教材配「讲同一件事」的单元对。

    规则（保守，宁少不错）：
      - 同一领域内，两套各取一个单元；
      - 年级差 ≤1（三上 vs 四上算接近，三上 vs 六下不算）；
      - 相似度 = 标签/目标句词元 Jaccard；>0 才算候选，按相似度贪心配对，一单元最多配一次；
      - high = 标签同名 或 Jaccard≥0.5；medium = 其余入选对。
    """
    xs = [u for u in units if u["edition"] == "湘少版"]
    rj = [u for u in units if u["edition"] == "人教社"]
    gnum = {g: i for i, g in enumerate(
        [f"{CN[n]}{s}" for n in range(1, 7) for s in "上下"], start=1)}

    cands = []
    for a in xs:
        for b in rj:
            shared = set(a["domains"]) & set(b["domains"])
            if not shared:
                continue
            if abs(gnum[a["grade"]] - gnum[b["grade"]]) > 1:
                continue
            ta, tb = a["_tokens"], b["_tokens"]
            if not ta or not tb:
                continue
            jac = len(ta & tb) / len(ta | tb)
            same_label = a["label"].lower() == b["label"].lower()
            if not (same_label or jac > 0):
                continue
            score = 1.0 if same_label else jac
            cands.append((score, same_label, a, b, sorted(shared)))
    cands.sort(key=lambda x: -x[0])

    used_a, used_b, edges = set(), set(), []
    for score, same_label, a, b, shared in cands:
        if a["id"] in used_a or b["id"] in used_b:
            continue
        used_a.add(a["id"])
        used_b.add(b["id"])
        edges.append({
            "id": f"en:same:{a['id']}|{b['id']}", "kind": "same_content",
            "from": a["id"], "to": b["id"],
            "domain": shared[0] if len(shared) == 1 else shared,
            "confidence": "high" if (same_label or score >= 0.5) else "medium",
            "basis": (f"同一主题标签「{a['label']}」" if same_label
                      else f"词元重合 {score:.2f}（弱对齐，需人工确认）"),
        })
    return edges


def main() -> None:
    units = load_units()
    edges = pair_same_content(units)

    # 校验
    problems = []
    for u in units:
        if not u["domains"]:
            problems.append(f"单元无领域: {u['id']}")
    ids = [u["id"] for u in units]
    if len(ids) != len(set(ids)):
        problems.append("存在重复单元 id")

    by_dom: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for u in units:
        for d in u["domains"]:
            by_dom[d][u["edition"]] += 1
    empty = [d for d in DOMAINS if not by_dom[d]]
    if empty:
        problems.append(f"空领域: {empty}")

    domain_nodes = [{
        "id": f"en:dom:{code}", "kind": "domain", "code": code,
        "name": cn, "cluster": cluster,
        "unit_count": {"湘少版": by_dom[code].get("湘少版", 0),
                       "人教社": by_dom[code].get("人教社", 0)},
        "coverage": ("both" if by_dom[code].get("湘少版") and by_dom[code].get("人教社")
                     else "湘少版" if by_dom[code].get("湘少版") else "人教社"),
    } for code, (cn, cluster) in DOMAINS.items()]

    member_edges = [{
        "id": f"en:mem:{u['id']}|{d}", "kind": "member",
        "from": u["id"], "to": f"en:dom:{d}",
    } for u in units for d in u["domains"]]

    for u in units:
        u.pop("_tokens")

    both = sum(1 for d in domain_nodes if d["coverage"] == "both")
    xs_only = sum(1 for d in domain_nodes if d["coverage"] == "湘少版")
    rj_only = sum(1 for d in domain_nodes if d["coverage"] == "人教社")
    stats = {
        "units": {"湘少版": sum(1 for u in units if u["edition"] == "湘少版"),
                  "人教社": sum(1 for u in units if u["edition"] == "人教社")},
        "series": sorted({u["series"] for u in units}),
        "domains": {"total": len(domain_nodes), "both": both,
                    "xiangshao_only": xs_only, "renjiao_only": rj_only},
        "edges": {"member": len(member_edges),
                  "same_content": len(edges),
                  "same_content_high": sum(1 for e in edges if e["confidence"] == "high"),
                  "same_content_medium": sum(1 for e in edges if e["confidence"] == "medium")},
        "problems": problems,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "en-domain-layer/1",
        "note": "领域层：两套教材共用一张领域表；单元挂 edition，不按教材复制领域节点。",
        "stats": stats,
        "nodes": domain_nodes + units,
        "edges": member_edges + edges,
    }
    (OUT_DIR / "graph.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    write_doc(domain_nodes, units, edges, stats)
    print(f"节点 {len(domain_nodes)} 领域 + {len(units)} 单元；"
          f"边 member {len(member_edges)} + same_content {len(edges)}"
          f"（high {stats['edges']['same_content_high']} / "
          f"medium {stats['edges']['same_content_medium']}）")
    print(f"领域：共有 {both} / 仅湘少 {xs_only} / 仅人教 {rj_only}")
    print("校验：", "通过" if not problems else problems)
    print(f"\n图 -> {OUT_DIR / 'graph.json'}\n说明 -> {OUT_MD}")


def write_doc(domain_nodes, units, edges, stats) -> None:
    L = [
        "# 英语领域层（两套教材合并的数据结构）",
        "",
        "> 本文件由 `scripts/build_en_domain_layer.py` 生成；图数据在 "
        "`data/derived/en-merge/graph.json`。上层页面/图谱请读 JSON，不要抄这里的内容。",
        "",
        "## 1. 结构",
        "",
        "```",
        "domain  40 个         en:dom:<code>         共用，不按教材复制",
        "  ↑ member 边（一个单元可连多个领域）",
        "unit    127 个        en:unit:<book>-u<n>   挂 edition / series / 页码 / 目标句",
        "  ↔ same_content 边（跨教材「讲同一件事」，带 confidence）",
        "```",
        "",
        f"当前规模：领域 **{stats['domains']['total']}** 个；单元 "
        f"**{stats['units']['湘少版']} 湘少版 + {stats['units']['人教社']} 人教社**；"
        f"member 边 {stats['edges']['member']} 条，same_content 边 {stats['edges']['same_content']} 条"
        f"（high {stats['edges']['same_content_high']} / medium {stats['edges']['same_content_medium']}）。",
        "",
        "### 节点字段",
        "",
        "| 类型 | 关键字段 |",
        "| --- | --- |",
        "| `domain` | `code`、`name`、`cluster`、`unit_count{湘少版,人教社}`、"
        "`coverage`（both / 湘少版 / 人教社） |",
        "| `unit` | `edition`（湘少版 / 人教社）、`series`（人教社精通 / 人教社PEP）、"
        "`book`、`grade`（三上…）、`unit_no`、`name`、`label`（领域判定的依据文本）、"
        "`goal`（湘少=objectives，人教=单元导语）、`pages`、`source_pdf`、`domains[]` |",
        "",
        "### 边的判定口径",
        "",
        "- **member**：单元 → 领域，按 `docs/en-editions-merge.md` 的语义包含判定；跨域单元各连一次。",
        "- **same_content**：保守配对，宁少不错——同一领域、年级差 ≤1、主题标签相同或目标句词元重合；"
        "一单元最多配一次；主题标签同名的记 `high`，仅词元重合的记 `medium`。"
        "**它只表示「可以放在一起看」，不等于内容等价**：湘少 `What’s this?` 的主题标签是 Animals，"
        "配到人教 `Animals` 是主题对得上、课文不同，展示时必须标来源与置信度。",
        "",
        "## 2. 领域覆盖（生成的快照）",
        "",
        "| 领域 | 簇 | 湘少版单元 | 人教社单元 | 覆盖 |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for d in domain_nodes:
        L.append(f"| {d['name']} | {d['cluster']} | {d['unit_count']['湘少版']} | "
                 f"{d['unit_count']['人教社']} | {d['coverage']} |")
    L += [
        "",
        "## 3. 校验",
        "",
        f"- 每个单元至少落一个领域：{'通过' if not stats['problems'] else '失败'}",
        f"- 单元 id 无重复：{'通过' if not any('重复' in p for p in stats['problems']) else '失败'}",
        f"- 无空领域：{'通过' if not any('空领域' in p for p in stats['problems']) else '失败'}",
        "",
        "校验失败时脚本会写进 `stats.problems` 并原样打印，不会静默通过。",
        "",
        "## 4. 上层怎么用",
        "",
        "```python",
        "import json",
        "g = json.load(open('data/derived/en-merge/graph.json', encoding='utf-8'))",
        "doms = [n for n in g['nodes'] if n['kind'] == 'domain']",
        "units = [n for n in g['nodes'] if n['kind'] == 'unit']",
        "# 某领域下两套各有哪些单元",
        "d = next(x for x in doms if x['code'] == 'number')",
        "us = [u for u in units if d['code'] in u['domains']]",
        "```",
        "",
        "- **合并展示**：按 `coverage=both` 的领域并排两套单元；`same_content` 边用来决定哪两单元对齐展示。",
        "- **补齐内容**：`coverage=湘少版/人教社` 的领域就是单边领域，"
        "另一侧没有对应单元，直接补进来即可，不需要新建领域节点。",
        "- **不要做的事**：不要按「教材」再复制一套领域节点；不要把 `same_content` 当成内容等价；"
        "不要把 `medium` 置信度的对子当权威对齐。",
        "",
        "## 5. 已知缺口",
        "",
        "- **人教社只有 8 册**：三上~六上为精通系列，五下/六下为 PEP；"
        "PEP 缺 6 册（三上、三下、四上、四下、五上、六上），"
        "所以人教社这条线在领域层是「两段拼接」，不能按年级连续推进。"
        "补齐后跑 `python scripts/extract_en_rm.py` 即自动接入（PEP 册文件名必须带 `PEP`）。",
        "- 只到单元层：词表、句型、音标未纳入；跨教材词表合并是下一层工作。",
        "",
    ]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
