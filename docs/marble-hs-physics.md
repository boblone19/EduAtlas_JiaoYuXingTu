# Marble 高中扩展层 · Physics（Grade 9-12）

## 1 为什么物理的锚点要自建

Marble 上游的科学课标**全部止于初中**：NGSS 只有 `ngss-k5`（78）与 `ngss-ms`（59），安大略《科学与技术》到 G8（449），UK NC 到 KS3（14 岁，1117 条），ACARA 到 6 年级。所以高中物理在池内**一条可挂的码都没有**，只能按预科大纲的单元编号自建（口径同 D-338 的数学预科池，D-347）。

锚点池：`data/marble_hs/standards_precollege_science.json`（`scripts/author_precollege_science.py` 生成），含 6 套、216 个码：AP Physics 1（U1-U8，42）· AP Physics 2（U9-U15，34）· AP Chemistry（55）· AP Biology（41）· AP CS A（29）· AP CS Principles（15）。物理本层用前两套，**42/42 与 34/34 全认领**。

## 2 规模

| 项 | 值 |
| --- | --- |
| 主题 | 57（Forces & Motion 20 · Energy 17 · Electricity & Magnetism 10 · Waves, Light & Sound 7 · Atomic & Nuclear Physics 3） |
| 先修边 | 75（hard 43 / soft 32） |
| 接缝 | 25 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 57 / 57 |
| 叶子 | 22（允许） |
| 年级 | G9 3 · G10 13 · G11 20 · G12 21 |
| id 前缀 | `mtx_phy_`；subject 沿用上游的 `Science` |

## 3 两处与前面科目不同的写法

1. **subject 用 `Science`，不是 `Physics`**。上游没有 Physics 这一科，物理/化学/生物都在 Science（560 条）下面；所以三条登记（Physics / Chemistry / Biology）共用 `subject="Science"`，各带一对文件与前缀，合并层按 subject 汇总。硬造一个 `Physics` subject 会让 schema 闸门和盘上的科目色都对不上。
2. **新增两个域**：`Electricity & Magnetism`、`Atomic & Nuclear Physics`。Marble 的 20 个科学域是小学口径，没有电与近代物理的位置，塞进 `Matter & Materials` 会让盘上的族标签说谎。`build_marble_galaxy.py` 的 `ARMS["Science"]` 相应加了「电磁与近代」一臂（第 6 臂），`DOMCN` 补了中文名。

## 4 闸门读数

```
topics 57 | edges 75 (hard 43 / soft 32) | seam 25 | reachable 57/57 | leaves 22
by grade G9=3 G10=13 G11=20 G12=21
precollege ap-physics-1: 42 / 42
precollege ap-physics-2: 34 / 34
```

## 5 复现

```
.venv\Scripts\python.exe scripts\author_precollege_science.py   # 预科池（6 套 216 码）
.venv\Scripts\python.exe scripts\author_marble_hs_physics.py    # 物理账本 → 数据
.venv\Scripts\python.exe scripts\validate_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_hs.py && scripts\build_pair.py
```

## 6 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0；AP 单元编号属公开大纲事实，条目短名本项目自写，不复制 College Board 的 learning objective 原文。详见 `NOTICE` 第 3、4 条。
