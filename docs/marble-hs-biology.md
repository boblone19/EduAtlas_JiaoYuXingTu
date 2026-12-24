# Marble 高中扩展层 · Biology（Grade 9-12）

## 1 锚点

Marble 上游没有高中生物码（D-347 已实测：`ngss-ms` 止于初中、UK NC 到 KS3、ACARA 到 6 年级、安大略科学与技术到 G8）。生物用预科池里的 **AP Biology**（U1-U8，41 个单元条目），本层 **41/41 全认领**。

## 2 规模

| 项 | 值 |
| --- | --- |
| 主题 | 41（Organisms & Life Processes 29 · Matter & Materials 6 · Ecosystems & Habitats 5 · The Human Body 1） |
| 先修边 | 64（hard 33 / soft 31） |
| 接缝 | 27 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 41 / 41 |
| 叶子 | 21（允许） |
| 年级 | G9 2 · G10 9 · G11 13 · G12 17 |
| id 前缀 | `mtx_bio_`；subject 沿用上游的 `Science` |

八单元对应：U1 生命的化学 6 · U2 细胞结构与功能 5 · U3 细胞能量 4 · U4 通讯与细胞周期 4 · U5 遗传 5 · U6 基因表达与生物技术 7 · U7 演化 5 · U8 生态 5。

## 3 与理化两轮的不同

**生物不新增域。** 上游的 `Organisms & Life Processes`、`Ecosystems & Habitats`、`The Human Body` 本来就够放高中生物：细胞、遗传、演化都属生命过程，生态自成一族，稳态归人体。物理要补「电磁与近代」、化学要补「化学反应」，是因为上游的科学域里确实没有对应位置；生物没有这个缺口，就不该造第七、第八个新族。

## 4 闸门读数

```
topics 41 | edges 64 | seam 27 | reachable 41/41 | leaves 21
by grade G9=2 G10=9 G11=13 G12=17
precollege ap-biology: 41 / 41
```

## 5 复现

```
.venv\Scripts\python.exe scripts\author_precollege_science.py   # 预科池（含 ap-biology 41 码）
.venv\Scripts\python.exe scripts\author_marble_hs_biology.py    # 生物账本 → 数据
.venv\Scripts\python.exe scripts\validate_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_hs.py && scripts\build_pair.py
```

## 6 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0；AP 单元编号属公开大纲事实，条目短名本项目自写，不复制 College Board 原文。见 `NOTICE` 第 3、4 条。