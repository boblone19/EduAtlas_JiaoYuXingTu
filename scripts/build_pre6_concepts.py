# -*- coding: utf-8 -*-
"""把《3—6岁儿童学习与发展指南》里被 Marble 6 岁前条目撞上的那些目标句，收成「概念」。

为什么要有这一层：
    覆盖率页原来只会说「学前有」——第三列写着指南原文，第二列（我方最接近的概念）却是「—」。
    可判断「补不补、补什么」靠的正是第二列：如果中国这套课程在学前就有明确目标句，
    那它就是我们这边最接近的概念，只是不在教材里、在《指南》里。

    所以这里把 25 条对上的原文按「目标 + 年龄段 + 句子」去重（25 → 12 条概念），
    每条给一个短名（页面上要用短名，原文太长），并记下它罩住了哪些 Marble 条目。

输入：data/derived/pre6_guide.json（唯一权威源，人工逐条判定）
输出：data/derived/pre6_concepts.json
"""
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "data", "derived", "pre6_guide.json")
OUT = os.path.join(ROOT, "data", "derived", "pre6_concepts.json")

# 12 条概念：短名是这里起的，match 是在原文里认这条句子用的子串（按先长后短匹配）。
# age 用指南的年龄段；kind=typical 是「典型表现」，kind=advice 是「教育建议」（弱一档，只能算 part）。
CONCEPTS = [
    dict(key="C1", target="G2", band="4~5岁", age=[4, 5], kind="typical",
         name="量的属性：粗细·厚薄·轻重", match="粗细、厚薄、轻重"),
    dict(key="C2", target="G2", band="3~4岁", age=[3, 4], kind="typical",
         name="量的属性：大小·多少·高矮·长短", match="大小、多少、高矮长短",
         # 有的条目只截了这句话的尾巴（「……并能用相应的词表示。」），靠这句尾巴认
         also=["并能用相应的词表示"]),
    dict(key="C3", target="G2", band="4~5岁", age=[4, 5], kind="typical",
         name="数与数之间的关系（多 1 / 合起来）", match="5比4多1"),
    dict(key="C4", target="G2", band="3~4岁", age=[3, 4], kind="typical",
         name="5 以内的点数与按数取物", match="手口一致地点数5个以内"),
    dict(key="C5", target="G2", band="3~4岁", age=[3, 4], kind="typical",
         name="一一对应比多少", match="一一对应"),
    dict(key="C6", target="G3", band="3~4岁", age=[3, 4], kind="typical",
         name="空间方位词：上下·前后·里外", match="基本的空间位置与方位"),
    dict(key="C7", target="G1", band="5~6岁", age=[5, 6], kind="typical",
         name="发现并创造排列规律", match="简单的排列规律"),
    dict(key="C8", target="G3", band="5~6岁", age=[5, 6], kind="typical",
         name="辨别左右·用方位词说方向", match="辨别自己的左右"),
    dict(key="C9", target="G2", band="5~6岁", age=[5, 6], kind="advice",
         name="借操作理解加与减的意义", match="合并或拿取"),
    dict(key="C10", target="G1", band="5~6岁", age=[5, 6], kind="typical",
         name="用数学方法解决生活问题", match="许多问题都可以用数学的方法来解决"),
    dict(key="C11", target="G2", band="5~6岁", age=[5, 6], kind="typical",
         name="10 以内加减（实物操作）", match="10以内的加减运算"),
    dict(key="C12", target="G2", band="5~6岁", age=[5, 6], kind="typical",
         name="用记录表·统计图表示数量关系", match="记录表、统计图"),
]

gd = json.load(io.open(SRC, encoding="utf-8"))
targets = gd["targets"]

# 先长后短，避免「大小、多少、高矮长短」被更短的串抢先认走
order = sorted(CONCEPTS, key=lambda c: -len(c["match"]))

concepts = []
left = []
for c in CONCEPTS:
    concepts.append(dict(c, quote="", marbles=[]))

for it in gd["items"]:
    if it["verdict"] not in ("strong", "part"):
        continue
    # 原文可能落在 quote（典型表现），也可能落在 band（教育建议整句），两处都要认
    texts = [it.get("quote") or "", it.get("band") or ""]
    hit = None
    for c in order:
        keys = [c["match"]] + list(c.get("also") or [])
        if any(k in t for k in keys for t in texts):
            hit = c["key"]
            break
    if not hit:
        left.append((it["name"], texts))
        continue
    for c in concepts:
        if c["key"] == hit:
            long_txt = max(texts, key=len)
            if len(long_txt) > len(c["quote"]):
                c["quote"] = long_txt            # 同一句被截断过，留最长的那份
            c["marbles"].append({"id": it["id"], "name": it["name"], "verdict": it["verdict"]})
            break

if left:
    raise SystemExit("这些条目没认到概念，先补 match：\n  "
                     + "\n  ".join("%s %s" % (n, t) for n, t in left))

# 概念按年龄排，同龄按目标号——页面上从小到大读
concepts.sort(key=lambda c: (c["age"][0], c["target"], c["key"]))

out = {
    "version": 1,
    "note": ("《3—6岁儿童学习与发展指南》科学·数学认知里，被 Marble 6 岁前条目撞上的目标句，"
             "按「目标＋年龄段＋句子」去重后的概念层。name 是短名（页面用），quote 是指南原文，"
             "marbles 是这条概念罩住的 Marble 条目（verdict: strong=典型表现逐字对上；"
             "part=只对上目标的一面，或只对到教育建议）。"),
    "source": gd["source"],
    "source_urls": gd["source_urls"],
    "targets": targets,
    "coverage": {"items_in": len(gd["items"]),
                 "items_mapped": sum(len(c["marbles"]) for c in concepts),
                 "concepts": len(concepts)},
    "concepts": concepts,
}
io.open(OUT, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")

print("写出 %s：%d 条概念，罩住 %d 条 Marble 6 岁前条目（指南共 %d 条）"
      % (OUT, len(concepts), out["coverage"]["items_mapped"], out["coverage"]["items_in"]))
for c in concepts:
    print("  %s %s %-6s %-22s ← %d 条" % (c["key"], c["target"], c["band"], c["name"], len(c["marbles"])))
