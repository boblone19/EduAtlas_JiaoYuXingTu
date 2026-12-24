# Marble 高中扩展层 · Chemistry（Grade 9-12）

## 1 锚点

Marble 上游没有高中化学码（NGSS 只到 MS、UK NC 到 KS3、ACARA 到 6 年级、安大略科学与技术到 G8，D-359 已实测）。化学沿用物理那套自建预科池里的 **AP Chemistry**（U1-U9，55 个单元条目，`data/marble_hs/standards_precollege_science.json`），本层 **55/55 全认领**。

## 2 规模

| 项 | 值 |
| --- | --- |
| 主题 | 67（Chemical Reactions 34 · Matter & Materials 24 · Energy 9） |
| 先修边 | 99（hard 55 / soft 44） |
| 接缝 | 15 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 55 / 55 |
| 叶子 | 8（D-360 补下游后，从 26 降到 8） |
| 年级 | G9 3 · G10 14 · G11 23 · G12 27 |
| id 前缀 | `mtx_chm_`；subject 沿用上游的 `Science` |

九单元对应：U1 原子结构与性质 7 条 · U2 化合物结构与性质 7 · U3 物质性质 6 · U4 化学反应 6 · U5 动力学 6 · U6 热化学 6 · U7 平衡 6 · U8 酸碱 6 · U9 热力学与电化学 5。

## 3 与物理那轮的一致之处

- **subject 用 `Science`**（上游没有 Chemistry 一科），登记共用 subject、各带一对文件与前缀，合并层按 subject 汇总。
- **新增一个域** `Chemical Reactions`：反应、动力学、平衡、酸碱、电化学在上游的 20 个小学口径科学域里只能塞进 `Matter & Materials`，会让盘上的族标签说谎。星图 `ARMS["Science"]` 加「化学反应与平衡」一臂，`DOMCN` 补中文名。
- 热化学与电化学的自由能放在 `Energy` 域，与物理的热学同族可见。

## 4 闸门读数

```
topics 67 | edges 99 (hard 55 / soft 44) | seam 15 | reachable 67/67 | leaves 8
by grade G9=3 G10=14 G11=23 G12=27
precollege ap-chemistry: 55 / 55
```

## 5 复现

```
.venv\Scripts\python.exe scripts\author_precollege_science.py    # 预科池（含 ap-chemistry 55 码）
.venv\Scripts\python.exe scripts\author_marble_hs_chemistry.py   # 化学账本 → 数据
.venv\Scripts\python.exe scripts\validate_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_hs.py && scripts\build_pair.py
```

## 6 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0；AP 单元编号属公开大纲事实，条目短名本项目自写，不复制 College Board 原文。见 `NOTICE` 第 3、4 条。
## 7 下游补链（D-360）

第一版 55 条里有 26 条叶子，分析化学与材料结构两条支线各自断在单点。补了 12 条应用侧主题，把宏观支线接出去：定性分析 → 定量分析 · 仪器方法 · 材料选择 → 聚合物 · 燃料 · 工业工艺 · 电池 · 电镀 · 水处理 · 生理缓冲 · 实验设计。

- 主题 55 → **67**，边 63 → **99**，叶子 26 → **8**。
- 新增主题的课标码**复用**已认领的 AP 单元：同一个单元既含引入条目也含应用条目，这里取的是它在应用侧的那一条（例如「定量分析」引 `U8/titrations` 与 `U3/photons`）。因此码覆盖仍显示 55/55，不新增认领。
- 剩余 8 条叶子是真正的终点（定量分析、仪器方法、水处理、生理缓冲、聚合物、电镀、工业工艺、实验设计），不再补。