# -*- coding: utf-8 -*-
"""把 data/derived/pre6_guide.json 渲染成 docs/pre6-guide-mapping.md。

只做两件事：①校验（25 条是否恰好覆盖所有「起始年龄 ≤5 且未被教材覆盖」的条目，有没有落空或多写）；
②渲染成一张能逐条读的表。校验不过就直接报错退出，不写文件——宁可没有这份文档，也不要一份对不上的。
"""
import io, json, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DER = os.path.join(ROOT, "data", "derived")
OUT = os.path.join(ROOT, "docs", "pre6-guide-mapping.md")

VERDICT = {"strong": "强", "part": "部分", "none": "无"}


def load(name):
    return json.load(io.open(os.path.join(DER, name), encoding="utf-8"))


def main():
    cov = load("marble_coverage.json")
    guide = load("pre6_guide.json")

    items, dom_of = {}, {}
    for D in cov["domains"]:
        for it in D["items"]:
            items[it["id"]] = it
            dom_of[it["id"]] = D["cn"]

    # 应有集合：起始年龄 ≤5 且 state 不是 has
    need = set()
    for i, it in items.items():
        age = it["age"] if isinstance(it["age"], list) else [it["age"], it["age"]]
        if it.get("pre6", age[0] <= 5) and it["state"] != "has":
            need.add(i)

    got = [r["id"] for r in guide["items"]]
    errs = []
    if len(got) != len(set(got)):
        errs.append("有重复 id")
    for i in set(got) - set(items):
        errs.append("覆盖率表里没有这个 id：%s" % i)
    for i in need - set(got):
        errs.append("漏了这一条：%s（%s）" % (i, items[i]["name"]))
    for i in set(got) - need:
        errs.append("这条不该进映射（教材已覆盖或不在 6 岁前）：%s（%s）" % (i, items[i]["name"]))
    for r in guide["items"]:
        if r["verdict"] not in VERDICT:
            errs.append("verdict 非法：%s" % r["id"])
        if r["verdict"] != "none" and not (r.get("quote") and r.get("target")):
            errs.append("strong/part 必须带 target 与 quote：%s" % r["id"])
    if errs:
        print("\n".join("  ✗ " + e for e in errs))
        sys.exit(1)

    cnt = collections.Counter(r["verdict"] for r in guide["items"])
    L = []
    L.append("# 6 岁前条目 × 《3—6岁儿童学习与发展指南》逐条对照\n")
    L.append("这份表回答一个问题：覆盖率页上那 25 条「6 岁前、教材没编」的 Marble 条目，"
             "到底是**我们缺数据**，还是**中国这套课程本来就不在学前编**。\n")
    L.append("判定源是教育部《3—6岁儿童学习与发展指南》(2012) 科学领域（二）数学认知的三条目标及其典型表现。"
             "指南只到「目标 + 典型表现」这一粒度，没有知识点清单，所以这里判的是**有没有对应的学前目标**，"
             "不是「教到哪一步」。\n")
    L.append("| 判定 | 条数 | 含义 |\n|---|---|---|")
    L.append("| 强 | %d | 指南有明确对应的典型表现（能逐字或近乎逐字对上） |" % cnt["strong"])
    L.append("| 部分 | %d | 只对上目标的某一面，或只对到「教育建议」而非典型表现 |" % cnt["part"])
    L.append("| 无 | %d | 指南也没有这一条——两边都不单列，不算我们的缺口 |" % cnt["none"])
    L.append("\n> 生成方式：`python scripts/build_pre6_guide.py`（数据源 `data/derived/pre6_guide.json`，"
             "判定表 `marble_coverage.json` 只读）。这条链会在条目对不上时直接报错，不会悄悄少一条。\n")

    for v, title in (("strong", "一、指南有明确对应（强）"),
                     ("part", "二、只对上一部分（部分）"),
                     ("none", "三、指南也没有（无）")):
        rows = [r for r in guide["items"] if r["verdict"] == v]
        rows.sort(key=lambda r: (r["age"][0], r["name"]))
        L.append("\n## %s — %d 条\n" % (title, len(rows)))
        if v == "none":
            L.append("| Marble 条目 | 年龄 | 领域 | 为什么两边都不列 |\n|---|---|---|---|")
            for r in rows:
                L.append("| %s | %d–%d | %s | %s |" % (r["name"], r["age"][0], r["age"][1], dom_of[r["id"]], r["why"]))
        else:
            L.append("| Marble 条目 | 年龄 | 领域 | 指南目标 · 年龄档 | 指南原文 | 为什么这么判 |\n|---|---|---|---|---|---|")
            for r in rows:
                t = guide["targets"][r["target"]]["name"]
                L.append("| %s | %d–%d | %s | %s · %s | 「%s」 | %s |"
                         % (r["name"], r["age"][0], r["age"][1], dom_of[r["id"]],
                            t, r["band"], r["quote"], r["why"]))

    L.append("\n---\n")
    L.append("## 读法\n")
    L.append("- **强 + 部分 = %d 条**：这些不是缺口，是「学前已经有目标、小学教材不再重复编」。"
             "覆盖率页把它们记为 `none`，是因为页面对照的只有人教版 1–6 年级。\n" % (cnt["strong"] + cnt["part"]))
    L.append("- **无 = %d 条**：指南的数学认知只到「10 以内加减 + 简单记录表」，"
             "跳数、估算、乘法阵列、事件时间排序本来就不在学前目标里。\n" % cnt["none"])
    L.append("- 指南原文出处：%s\n" % "；".join(guide["source_urls"]))
    L.append("- 这份表**只覆盖数学**。Marble 英语 327 点里 3–5 岁的部分是母语读写（音素、blending），"
             "指南 5 个领域里没有英语，中国幼儿园也不设英语课——那是结构差异，不是缺口，不该进这张表。\n")

    io.open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("写出 %s（%d 条：强 %d / 部分 %d / 无 %d）"
          % (OUT, len(guide["items"]), cnt["strong"], cnt["part"], cnt["none"]))


if __name__ == "__main__":
    main()
