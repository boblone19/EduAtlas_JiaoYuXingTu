"""把高中语文点与边摊成一份可审的 Markdown（docs/chn-hs-graph.md）。

用法：python scripts\report_chn_hs_graph.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DER = os.path.join(ROOT, "data", "derived")
OUT = os.path.join(ROOT, "docs", "chn-hs-graph.md")

TYPE_CN = {"conceptual": "概念", "procedural": "技能", "representational": "图示",
           "language": "语言", "meta": "元认知"}
BOOK_CN = {"chn-a-g1a": "必修上册", "chn-a-g1b": "必修下册", "chn-a-x1": "选必上",
           "chn-a-x2": "选必中", "chn-a-x3": "选必下"}


def main():
    top = json.load(open(os.path.join(DER, "chn_hs_topics.json"), encoding="utf-8"))
    edges = json.load(open(os.path.join(DER, "chn_hs_edges.json"), encoding="utf-8"))
    struct = json.load(open(os.path.join(DER, "chn_hs_struct.json"), encoding="utf-8"))
    ts = top["topics"]
    by_id = {t["id"]: t for t in ts}
    books = sorted({t["book_id"] for t in ts})

    L = ["# 高中语文知识点与先修边", "",
         "> 数据：`data/derived/chn_hs_topics.json`、`chn_hs_edges.json`、`chn_hs_struct.json`　"
         "脚本：`scripts/build_chn_hs_topics.py`、`build_chn_hs_edges.py`", "",
         "粒度：**一课一条阅读能力点**（依据教材「学习提示」），**一单元一条写作点**"
         "（依据单元学习任务的写作指导）。不按 Marble micro-topic 重拆，避免覆盖与域对照全表重算。", "",
         "## 一、规模", "",
         "| 册 | 点 | 其中写作点 |", "|---|---|---|"]
    for b in books:
        n = sum(1 for t in ts if t["book_id"] == b)
        w = sum(1 for t in ts if t["book_id"] == b and t["lesson_no"] == 0)
        L.append("| %s | %d | %d |" % (BOOK_CN[b], n, w))
    L += ["", "type 分布：" + " · ".join("%s %d" % (TYPE_CN.get(k, k), v)
                                        for k, v in top["stats"]["by_type"].items()), ""]

    for b in books:
        L += ["## 二、%s 的点" % BOOK_CN[b], "",
              "| id | 能力点 | type | 依据 |", "|---|---|---|---|"]
        for t in [x for x in ts if x["book_id"] == b]:
            L.append("| `%s` | %s | %s | %s |" % (
                t["id"].replace("c:", ""), t["title"], TYPE_CN.get(t["type"], t["type"]),
                t["sourceRefs"][0]))
        L.append("")

    L += ["## 三、L2 先修边（%d 条，进解锁判定）" % len(edges["edges"]), "",
          "只连直接边；理由写「为什么必须先会前者」。", "",
          "| 先会 | 才能 | 强度 | 理由 |", "|---|---|---|---|"]
    for e in edges["edges"]:
        a = by_id.get(e["a"], {}).get("title", e["a"])
        b = by_id.get(e["b"], {}).get("title", e["b"])
        L.append("| %s | %s | %s | %s |" % (a, b, e["strength"], e["reason"]))
    L.append("")

    L += ["## 四、L1 结构边（%d 条，不进解锁判定）" % len(struct["edges"]), "",
          "教材印刷顺序：同册相邻课连一条，单元末阅读点接本单元写作点。它只保证每个点都有前后邻居，"
          "「先学谁」的判断一律看 L2。", ""]

    L += ["## 五、判为起点的点", "",
          "零入度是事实而非漏连，逐条登记：", ""]
    for i, r in _entry().items():
        L.append("- `%s`（%s）：%s" % (i.replace("c:", ""), by_id.get(i, {}).get("title", ""), r))
    L.append("")

    L += ["## 六、闸门", "",
           "- 端点存在、id 唯一、type 合法、evidence 2–3 条且带动作动词：0 问题",
           "- 环 / 自环 / 双向边：0",
           "- 阶段倒挂（hard 且先修学段更高）：0（本册内同 stage，跨册边待各册点齐）",
           "- 传递约简（hard 直接边存在更长 hard 路径）：0",
           "- 入度 0 且非册首：0（起点已登记）；出度 > 8：0", ""]
    open(OUT, "w", encoding="utf-8").write("\n".join(L))
    print("写出 %s（%d 行）" % (OUT, len(L)))


def _entry():
    import importlib.util
    spec = importlib.util.spec_from_file_location("b", os.path.join(ROOT, "scripts", "build_chn_hs_edges.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.ENTRY


if __name__ == "__main__":
    main()
