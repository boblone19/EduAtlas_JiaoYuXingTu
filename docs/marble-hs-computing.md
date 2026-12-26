# Marble 高中扩展层 · Computing（Grade 9-12）

## 1 锚点与科目归属

Marble 上游计算课标最深 13 岁（UK Computing 到 KS3、ACARA Digital Technologies 到 6 年级、cbse-ctai 只到 Class V），高中段无码可挂（D-359 实测）。计算用预科池里的 **AP CSA（U1-U10，29 码）+ AP CSP（U1-U5，15 码）**，本层 **44/44 全认领**。

与理科不同，这一科的 `subject` 就是上游的 `Computing`（计算本来是一科，不用挂到 Science 下）。

## 2 规模

| 项 | 值 |
| --- | --- |
| 主题 | 43（编程与算法 24 · 数据表示 11 · 隐私与安全 3 · 数字系统 2 · 数字工具与协作 2 · 数字方案设计 1） |
| 先修边 | 53（hard 36 / soft 17） |
| 接缝 | 17 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 43 / 43 |
| 叶子 | 18（允许） |
| 年级 | G9 7 · G10 11 · G11 13 · G12 11 |
| id 前缀 | `mtx_cs_` |

## 3 这一轮必须一起做的：把计算搬上盘

在此之前 `LIT` 只有数学/英语/科学/历史/地理五科，**Computing 整科从未上盘**——base 52 条 + 扩展 43 条都会是隐形数据。所以本轮同时：

- `LIT` 加第六科（`cs`/计算/`#8fb8ff`）；
- `ARMS["Computing"]` 四臂：编程与算法（Algorithms & Programming + Designing Digital Solutions）· 数据与系统（Data Representation + Digital Systems）· 智能与安全（Artificial Intelligence + Privacy & Security）· 数字协作（Digital Tools & Collaboration）；
- `DOMCN` 补 7 个计算域的中文名。

**不新增域**：上游计算的 7 个域足够放高中内容（数组/列表/二维数组归 Data Representation，继承与递归归 Algorithms & Programming）。

## 4 闸门读数

```
topics 43 | edges 53 (hard 36 / soft 17) | seam 17 | reachable 43/43 | leaves 18
by grade G9=7 G10=11 G11=13 G12=11
precollege ap-cs-a: 29 / 29 · ap-cs-principles: 15 / 15
```

## 5 复现

```
.venv\Scripts\python.exe scripts\author_precollege_science.py   # 预科池（含 CSA 29 + CSP 15）
.venv\Scripts\python.exe scripts\author_marble_hs_computing.py  # 计算账本 → 数据
.venv\Scripts\python.exe scripts\validate_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_hs.py && scripts\build_pair.py
```

## 6 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0；AP 单元编号属公开大纲事实，条目短名本项目自写，不复制 College Board 原文。见 `NOTICE` 第 3、4 条。