# -*- coding: utf-8 -*-
"""化学 L2 边（D-336 第二步）：人判的、带一句因果的 17 条，写进 l2_edges.json 的最后一批。

怎么判的（口径与语数英那批一致，只做「不先学就做不了/讲不清」的边）：
  - 只在跨单元处连（章内顺序是结构边，D-136 已定不进解锁判定），所以化学这层边全部是团间边，
    册页上的「先会 / 解锁」按单元就答得出来；
  - 每条都指明具体两点（不是整章对整章），因为图与图卡是按点画的，章级断言落不到点上；
  - g9a → g9b 的边只连「b 册真的要用 a 册这条结论」的（CO 还原性→炼铁、CO2 灭火→燃烧条件、
    化石能源→能源优缺点），同主题可以互换学习顺序的一律不连；
  - 强度：不做这一步就写不出/说不清 = hard；先学能省力但能绕过去 = soft。

幂等：重复跑不会重复追加（按 (a,b) 去重）。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L2 = os.path.join(ROOT, "data", "derived", "l2_edges.json")
CHEM = os.path.join(ROOT, "data", "derived", "concepts_chem.json")

A = "pg:chem-g9a:u%d:%s"
B = "pg:chem-g9b:u%d:%s"

EDGES = [
    (A % (1, "g3"), A % (2, "g4"), "hard",
     "先会取用药品、给物质加热、连接仪器并检查气密性，才装得起制氧装置、收得到氧气。"),
    (A % (1, "g1"), A % (2, "g3"), "hard",
     "先分得清有没有新物质生成，才能把木炭、铁丝燃烧认成化学反应并说出氧化反应。"),
    (A % (1, "g1"), A % (3, "g2"), "hard",
     "先会判物理变化与化学变化，才有对象让「化学变化中分子可分、原子不可分」去解释。"),
    (A % (2, "g3"), A % (3, "g2"), "soft",
     "先见过氧气参与的燃烧这类具体反应，讲分子与原子时才有可解释的例子；不讲也能学，降软。"),
    (A % (2, "g3"), B % (1, "g7"), "soft",
     "先知道氧化反应不只在燃烧里发生，才把铁生锈认成缓慢氧化；照现象记也行，降软。"),
    (A % (3, "g6"), A % (4, "g4"), "hard",
     "先会说清元素与原子、分子的区别，才读得懂「水由氢元素和氧元素组成」这个结论。"),
    (A % (3, "g7"), A % (4, "g5"), "hard",
     "先会写元素符号、读得懂化合价，才写得出化学式并按化合价核对。"),
    (A % (4, "g5"), A % (5, "g3"), "hard",
     "先会写化学式，才写得出化学方程式，才谈得上它的质、量与粒子个数比。"),
    (A % (5, "g4"), A % (6, "g2"), "hard",
     "先会配平、标反应条件与气体符号，才写得对碳燃烧、碳还原氧化铜这些方程式。"),
    (A % (5, "g4"), B % (1, "g3"), "hard",
     "先会配平，才写得对镁、铝、铁与氧气反应的方程式。"),
    (A % (6, "g3"), A % (7, "g1"), "hard",
     "先会二氧化碳不燃烧也不支持燃烧，才讲得清「隔绝氧气」这条灭火原理为什么成立。"),
    (A % (6, "g4"), B % (1, "g6"), "hard",
     "先会一氧化碳的还原性，才说得清高炉里「CO 把铁从矿石里还原出来」这一步。"),
    (A % (7, "g4"), B % (4, "g4"), "hard",
     "先会说清煤、石油、天然气的组成与不可再生，才比较得出氢能、核能的优缺点。"),
    (A % (4, "g3"), B % (2, "g8"), "soft",
     "先会蒸馏、结晶这些分离手段的差别，才排得出海水晒盐与综合利用的流程；不先学也能背流程，降软。"),
    (A % (3, "g6"), B % (4, "g1"), "soft",
     "先会元素这个概念，谈常量与微量元素才有着落；只记缺铁缺碘的后果用不上它，降软。"),
    (B % (2, "g1"), B % (3, "g1"), "hard",
     "先会说清溶液、溶质与溶剂，才谈得上「酸溶液使石蕊变红」是在什么里发生的。"),
    (B % (1, "g4"), B % (3, "g3"), "hard",
     "先会金属与稀盐酸、稀硫酸反应的现象与方程式，才说得出「酸能与金属反应」这条通性。"),
]

BATCH = {
    "name": "化学九年级（两册）",
    "scope": "chem-g9a 80 点 / chem-g9b · 11 单元",
    "method": "章与章判：只连「不先学 a 册/前一章这条结论，就写不出、说不清 b 这条」的边；"
              "章内顺序属结构边不判解锁（D-136），同主题可互换顺序的不连。",
}


def main():
    chem = {c["id"] for c in json.load(io.open(CHEM, encoding="utf-8"))["concepts"]}
    d = json.load(io.open(L2, encoding="utf-8"))
    have = {(e["a"], e["b"]) for e in d["edges"]}
    add, bad = [], []
    for a, b, w, reason in EDGES:
        for x in (a, b):
            if x not in chem:
                bad.append(x)
        if (a, b) in have:
            continue
        add.append({"a": a, "b": b, "w": w, "reason": reason})
    if bad:
        raise SystemExit("端点不在化学点层里：%s" % "、".join(sorted(set(bad))))
    if add and not any(x.get("name") == BATCH["name"] for x in d["batches"]):
        d["batches"].append(BATCH)
    d["edges"].extend(add)
    io.open(L2, "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, ensure_ascii=False, indent=1))
    print("化学 L2 边：新增 %d 条（hard %d / soft %d），l2 共 %d 条"
          % (len(add), sum(1 for e in add if e["w"] == "hard"),
             sum(1 for e in add if e["w"] == "soft"), len(d["edges"])))


if __name__ == "__main__":
    sys.exit(main())
