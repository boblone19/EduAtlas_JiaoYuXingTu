# 先修 / 解锁图：点与点之间的边是怎么来的

> 数据：`data/derived/unlock_edges_clean.json`　脚本：`scripts/gate_unlock_graph.py`　页面：`output/web/map3d.html`（单盘）、`output/web/map3d-pair.html`（双星系）
> 本文件由闸门脚本生成，**数字不要手改**；逐条清单见 `docs/unlock-graph-audit.md` 与 `docs/struct-edges.md`

## 一、两层边，别混着看

| 层 | 是什么 | 怎么来 | 进不进解锁判定 |
|---|---|---|---|
| L1 结构边 | 教材自己的先后：同册相邻、册间衔接、跨册同主题接力 | 纯代码（`scripts/build_struct_edges.py`），按印刷页序 | **不进**。它保证每个点都有前后邻居，但不等于是「必须先会」 |
| L2 语义先修边 | 「不先会 A，就做不了 B」 | 人判，hard / soft + 一句因果 reason | **进**。解锁判定只看这一层 |

L1 现有 973 条（覆盖全部 1469 个点）；L2 与迁移边合成 clean 图 978 条。

## 二、这张图现在长什么样

| 边 | hard | soft | 点 | 可达对（全强度 / 仅 hard） |
|---|---:|---:|---:|---|
| **978** | 780 | 198 | 951 | 8,385 / 4,460 |

其中 L2 人判补边：`data/derived/l2_edges.json` 共 882 条，并入图 814 条（与迁移边重复跳过 68 条）；其余来自 Marble 迁移与人工判定（`unlock_edge_review.json`：留 18 / 删 35 / 反向 21）。

## 三、怎么读一条边

`edges[]` 里每条是 `{a, b, w, src, reason?}`：**`a` 是先修、`b` 是依赖方**（`b` 解锁需要 `a`）。`w=hard`「不先会就做不了」，`w=soft`「先会能省力但不是前提」。Marble 原表的 `topicId` / `prerequisiteId` 方向与这里相反，迁移时已翻过来。

判边只留**直接边**：若 A→B→C 成立，就不连 A→C；同一主题里可以互换顺序的两条，不连。

## 四、零前置的点分五类（页面文案照这个写）

| kind | 数 | 意思 |
|---|---:|---|
| start | 189 | 本学段起点：这条线在教材里的第一站，它要的先修在图外（更早学段 / 生活经验） |
| activity | 18 | 活动 · 综合课：本身是把已学的用起来，天然不挂先修 |
| peer | 5 | 并列实例：同一句型 / 同一练习的几个说法，先后可换，故意不连边 |
| gap | 457 | 待补：同单元前面已有可挂的点却没连上 → 下一批 L2 的活 |
| hold | 0 | 抽取待修：这一条原文串坏了，先不判前后 |

启发式只能判 start / activity / gap 三种，peer 与 hold、以及「某条新线的第一段」写在 `data/derived/entry_overrides.json`，只改类别不改图。

## 五、去哪查

- 逐条边、倒挂清单、过载点、疑似漏连：`docs/unlock-graph-audit.md`（闸门每次重写）
- 结构边（教材序）明细：`docs/struct-edges.md`
- 为什么这么定：`docs/DECISIONS.md` 的 D-291 / D-292 / D-304 / D-305 / D-306 / D-307
- 迁移第一批的历史口径与当时数字（628 / 195，已过时）：`docs/unlock-graph-marble.md`
