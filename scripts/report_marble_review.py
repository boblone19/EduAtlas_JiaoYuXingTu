# -*- coding: utf-8 -*-
"""marble 迁移边判定台账：docs/marble-edge-ledger.md

读 data/derived/marble_edge_review.json + concepts(+supplement)，
按册列出每一条 keep / drop / 降强度 的判定与因果理由。
本文件由脚本生成，数字不要手改。
"""
import io
import json

SEM = {"a": 0, "b": 1}


def load(path):
    return json.load(io.open(path, encoding="utf-8"))


def main():
    d = load("data/derived/marble_edge_review.json")
    cj = load("data/derived/concepts.json")
    cj2 = load("data/derived/concepts_supplement.json")
    idx = {}
    for c in cj["concepts"] + cj2["concepts"]:
        idx[c["id"]] = c

    items = d["items"]
    keep = [it for it in items if it["verdict"] == "keep"]
    drop = [it for it in items if it["verdict"] == "drop"]
    keep_soft = [it for it in keep if it.get("strength") == "soft"]
    keep_hard = [it for it in keep if it.get("strength") == "hard"]
    noend = [it for it in items if it["a"] not in idx or it["b"] not in idx]

    books = {}
    for it in items:
        a = idx.get(it["a"])
        bid = a["book_id"] if a else "?"
        books.setdefault(bid, []).append(it)

    def okey(bid):
        a = next((idx[x["a"]] for x in books[bid] if x["a"] in idx), None)
        if not a:
            return (99, 0, 99, 9999)
        return (a["grade"], SEM.get(a["semester"], 1), a["unit_index"] or 99, a["printed_page"] or 9999)

    def tag(it):
        if it["verdict"] == "drop":
            return "drop"
        if it.get("strength"):
            return "keep·改%s" % it["strength"]
        return "keep"

    L = []
    L.append("# marble 迁移边判定台账")
    L.append("")
    L.append("> 本文件由 `scripts/report_marble_review.py` 生成，数字不要手改。")
    L.append("")
    L.append("来源：`data/derived/marble_edge_review.json`。这些边的初版全部由 Marble micro-topic 迁移而来"
             "（`src=marble`），没有 reason，语义跨度大到跨册、小到同簇远邻。逐条人判后："
             "**drop 的边从图上删除；keep 的边挂上这里写的一句因果理由；改强度的边按新强度进图。**")
    L.append("")
    L.append("| 项 | 数 |")
    L.append("| --- | --- |")
    L.append("| 判定总条数 | %d |" % len(items))
    L.append("| keep | %d |" % len(keep))
    L.append("| — 其中判 hard | %d |" % len(keep_hard))
    L.append("| — 其中判 soft | %d |" % len(keep_soft))
    L.append("| drop（从图上删除） | %d |" % len(drop))
    L.append("| 删率 | %.0f%% |" % (100.0 * len(drop) / len(items)))
    L.append("| 端点已不存在的条目 | %d |" % len(noend))
    L.append("")
    L.append("## 分轮次")
    L.append("")
    L.append("| 轮次 | 覆盖 | 说明 |")
    L.append("| --- | --- | --- |")
    for b in d.get("batches", []):
        L.append("| %s | %s | %s |" % (b.get("name", ""), b.get("scope", ""), b.get("method", "").replace("|", "·")))
    L.append("")
    L.append("## 按册")
    L.append("")
    for bid in sorted(books, key=okey):
        rows = sorted(books[bid], key=lambda it: (
            (idx[it["a"]]["unit_index"] or 99) if it["a"] in idx else 99,
            (idx[it["a"]]["printed_page"] or 9999) if it["a"] in idx else 9999))
        k = len([x for x in rows if x["verdict"] == "keep"])
        L.append("### %s（%d 条：keep %d / drop %d）" % (bid, len(rows), k, len(rows) - k))
        L.append("")
        L.append("| 判定 | 先修 | 依赖 | 强度 | 理由 |")
        L.append("| --- | --- | --- | --- | --- |")
        for it in rows:
            a = idx.get(it["a"])
            b = idx.get(it["b"])
            an = "%s（u%s p%s）" % (a["name"], a["unit_index"], a["printed_page"]) if a else it["a"]
            bn = "%s（u%s p%s）" % (b["name"], b["unit_index"], b["printed_page"]) if b else it["b"]
            L.append("| %s | %s | %s | %s | %s |" % (
                tag(it), an.replace("|", "·"), bn.replace("|", "·"),
                it.get("strength") or "—", (it.get("reason") or "").replace("|", "·")))
        L.append("")

    io.open("docs/marble-edge-ledger.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("台账 %d 条（keep %d / drop %d / 断端 %d）→ docs/marble-edge-ledger.md"
          % (len(items), len(keep), len(drop), len(noend)))


if __name__ == "__main__":
    main()
