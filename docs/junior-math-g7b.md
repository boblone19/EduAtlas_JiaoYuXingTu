# 七下（math-g7b）入层报告

承接 `docs/junior-math-g7a-pilot.md`。七下沿用七上定下的三条口径（一课时 1–3 条目标、`from` 带例题号+印刷页、`patch:false` 不冒充教材原话），只补了两处抽取器的硬伤。

## 一、版面事实

| 项 | 七上 | 七下 |
| --- | --- | --- |
| 章 | 6（第 1–6 章） | 6（第 **7–12** 章） |
| 节（课时） | 15 | 17（另有 21 个旁栏板块） |
| 例题 | 64 | 47 |
| 正文 | 10.1 万字 | 10.3 万字 |
| 无例题的节 | 0 | 2（10.1 二元一次方程组的概念、12.1 统计调查） |

七下两处「无例题」不是抽取漏了，是教材本身没编例题：10.1 是纯概念引入节（1584 字），12.1 整节用「调查班级同学视力」这类案例推进（5285 字）。这两节的目标只能从正文陈述句里取，`from` 写节名+页码区间，不写例题号。

## 二、抽取器修的两处

1. **两位数章号**：七下章号是「七、八、九、十、十一、十二」，`CN` 字典原来只到「十」，`十一`/`十二` 解析成 `None`。sid 不受影响（靠章序），但 `units.json` 的 `no` 一列全空，凡按章号排序或显示的地方都会乱。`CN` 已扩到「二十」。
2. **`grade` 字符串**：沿用七上的修法，写 `meta.json` 前转 int。

## 三、概念层

`data/knowledge/math-g7b/unit_goals.json` 手写 **31 条**（六章分别 7/5/4/5/6/4）。分章主题沿用小学列名，不新开列：

| 单元 | 章 | 主题 |
| --- | --- | --- |
| `math-g7b-u1` | 第七章 相交线与平行线 | 线与角 |
| `math-g7b-u2` | 第八章 实数 | 数的认识 |
| `math-g7b-u3` | 第九章 平面直角坐标系 | 位置与方向 |
| `math-g7b-u4` | 第十章 二元一次方程组 | 式与方程 |
| `math-g7b-u5` | 第十一章 不等式与不等式组 | 式与方程 |
| `math-g7b-u6` | 第十二章 数据的收集、整理与描述 | 统计 |

概念总数 math 264→**295**，全库 546→**577**。

## 四、回填：13 条 `has`

七下补进来之后，`mid_unbridged` 里有一批「其实就是七下内容」的条目可以结案。按先回填后放闸的旧顺序，逐条判读如下（`ours` 指向概念 id，note 带页码依据）：

| Marble 条目 | 年龄 | 判定 | 依据 |
| --- | --- | --- | --- |
| Angles with parallel lines | 12–14 | has | 7.2 平行线性质（例2 p16、例3 p17、例4 p18） |
| Understanding angles (age 11+) | 11–13 | has | 7.1 对顶角相等、邻补角互补（例1 p3）＋七上 6.3 余补角 |
| Geometry notation and sketching | 11–13 | has | 7.1 垂线（例2 p5）、7.2 `a∥b` 记法＋七上 6.2 记法 |
| Square and cube numbers | 11–14 | has | 8.1 平方根（例1 p40）、8.2 立方根（例1 p49） |
| Number Sets & Infinity | 13–14 | has（限缩） | 8.3 无理数与实数、一一对应（p52–p55）；「无限性」未展开，note 已写明 |
| Numbers on a number line | 11–14 | has | 8.3 实数上数轴（p55）；此前判 form 因「实数未讲」，已消解 |
| Coordinates in All Four Quadrants | 10–13 | has | 9.1 描点（例1 p65）、象限与轴上点特征（例2 p67） |
| Shapes on a coordinate grid | 11–12 | has | 9.2 用坐标表示图形（例2 p76、例3 p78） |
| Simultaneous Equations | 13–14 | has | 10.2 代入消元（例1–3）、加减消元（例5、6） |
| Statistical questions | 11–13 | has | 12.1 选择调查方式（p151–p158） |
| Populations, samples and fair sampling | 11–13 | has | 12.1 总体/个体/样本与抽样合理性 |
| Pie charts | 10–13 | has | 12.2 扇形统计图（例1 p160、例2 p163） |
| Histograms | 11–13 | has | 12.2 频数分布直方图（例3 p168） |

另两条改判 `form` 并写清缺口：

- **Coordinate Transformations**（11–14）：七下只有平移前后坐标变化（例2 p76、例3 p78），旋转与轴对称的坐标变换在八上。
- **Describing distributions**（11–13）：会从直方图读分布（例3 p168），但没有「分布形状/离散程度」这套话术，中位数与众数在八下。

`Numbers on a number line` 这一条值得记一笔：七上时我判它属「切片口径差、不补」，现在 8.3 讲了实数与数轴一一对应，同一张表上两条同名条目（7–8 岁、6–7 岁）仍留 `none`/`form`，只有 11–14 这条升 has。也就是说——**同名条目必须逐条判，不能按名字批量处理**。

## 五、读数变化

| 口径 | 七上后 | 七下后 |
| --- | --- | --- |
| 课标 both | 102 | **152** |
| 课标 kb_only | 75 | **34** |
| 课标 kb_unmatched | 43 | **34** |
| Marble need | 1 | **1** |
| Marble both | 211 | **221** |
| Marble marble_only | 118 | 118 |
| Marble mid_unbridged | 80 | **67** |
| Marble covered_no_kb | 104 | **107** |

课标 both 一次跳 50 条，不是判定放宽，是第四学段（7–9 年级）的条目终于有了对应概念可配；`need` 仍是 1，没有靠放宽口径制造或消灭缺口。

## 六、剩下 67 条的构成

| 域 | 条数 | 主体落在哪 |
| --- | --- | --- |
| 数据与统计 | 17 | 八下（中位数/众数、箱线图、散点、抽样偏差） |
| 代数 | 14 | 八上–九下（一次函数、二次函数、因式分解、一元二次方程） |
| 几何 | 14 | 八上–九下（全等、勾股、相似、圆、三角比） |
| 概率 | 9 | 九上第 25 章（人教版概率全在九年级） |
| 比与比例 | 6 | 八下–九下（比例线段、相似比） |
| 其余（乘除/分数/数的表示/测量/加减） | 7 | 多为切片口径差，已在七上报告里记过 |

按域看，**概率 9 条必须等到九上**，其余都能靠八上/八下/九上/九下依次消化。图表类 17 条里有 5 条（点图、茎叶图、箱线图、散点图、分布描述）在新版人教里出现得很晚或根本没有，届时大概率留 `marble_only` 或 `form`，不要为了凑数硬判 has。

## 七、图侧

`build_map.py` / `build_map3d.py` / `build_galaxy.py` / `build_chains.py` / `build_unlock_graph.py` / `build_shelf.py` 仍显式限定小学 12 册（`grade<=6`），因此 `map3d-pair.html` 中国盘读数未变，也没有 `math-g7a`/`math-g7b` 字样漏出。`unit_theme.py` 已登记七下 6 个单元（复用小学列名），等初中上图时不用再补。

## 八、可复现

```powershell
python scripts\extract_math_junior.py math-g7b
python scripts\build_math_knowledge.py math-g7b
python scripts\build_concepts.py
python scripts\build_marble_curriculum_map.py
python scripts\build_all.py
```

## 九、下一步

八上（`math-g8a`，10.0 万字）—— 一次函数、全等三角形、整式乘法与因式分解、分式，正对 mid_unbridged 里的代数 14 与几何 14。建议顺序仍是：抽取 → 逐节例题核对 → goals → 回填 → 全量重建 → 报告。
