# Marble 数学 taxonomy × 本项目小学数学：第一层对照

> 数据：Marble `os-taxonomy` v1 的 `data/topics.json`（数学 514 条）+ 本项目 `data/derived/concepts.json`。
> 生成脚本 `scripts/build_marble_compare.py`，映射表 `data/derived/marble_map.json`。改映射不用改脚本。

## 结论（一句话）

扣掉整体粒度差（它比我细 2.36 倍）之后：**几何、分数、乘除这三块教材切得比 Marble 更细；数学思维、统计、代数、概率这四块明显更粗；测量看着粗，主要是时间、钱、质量被编成了活动页、没进图**。

## 0. 先看口径，否则表会读错

| | 条数 | 说明 |
|---|---:|---|
| Marble 数学（全部） | 514 | 12 个 domain，年龄 3–15 岁 |
| Marble 数学（小学段） | 451 | ageRange 整段落在 5–13 岁，与本项目 6–12 岁对齐 |
| 本项目小学数学 | 191 | 进图的 concept + skill；activity / review 不入 |
| 整体粒度换算率 | **2.36** | Marble 一条 ≈ 本项目 0.42 条 |

三条口径选择（改任何一条，下面的结论会翻，见第 4 节）：
① 每个教材主题只挂一个 Marble domain，挂法按 **Marble 的切法**（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；
② Marble 侧取 5–13 岁整段落入的条目，前后各放宽 1 岁，因为它的 ageRange 是近似区间；
③ 我方只算进图的 191 条，「综合实践」里的 2 条与 activity / review 不入。

## 1. 领域密度矩阵

「折算」= 我方条数 × 2.36，即**如果按 Marble 的粒度切，这个领域该有多少条**。缺口为正 = 它在这里比我们细（我们缺），为负 = 我们比它细。

| Marble domain | Marble（小学段） | 本项目 | 折算 | 缺口 | 判定 |
|---|---:|---:|---:|---:|---|
| Measurement | 61 | 22 | 52 | +9 | 它略细 |
| Fractions | 59 | 34 | 80 | -21 | 我细得多 |
| Geometry | 57 | 34 | 80 | -23 | 我细得多 |
| Multiplication & Division | 49 | 26 | 61 | -12 | 我略细 |
| Mathematical Thinking | 48 | 12 | 28 | +20 | 它细得多 |
| Number Representation & Place Value | 43 | 22 | 52 | -9 | 我略细 |
| Data & Statistics | 40 | 11 | 26 | +14 | 它细得多 |
| Addition & Subtraction | 36 | 14 | 33 | +3 | 它略细 |
| Algebra | 19 | 3 | 7 | +12 | 它细得多 |
| Ratio & Proportion | 15 | 11 | 26 | -11 | 我细得多 |
| Probability | 12 | 2 | 5 | +7 | 它细得多 |
| Counting & Cardinality | 12 | 0 | 0 | +12 | 只有它有 |

按缺口排序（只看两边都有的）：

- **Mathematical Thinking +20**（48 vs 12，我们缺）
- **Data & Statistics +14**（40 vs 11，我们缺）
- **Algebra +12**（19 vs 3，我们缺）
- **Measurement +9**（61 vs 22，我们缺）
- **Probability +7**（12 vs 2，我们缺）
- **Number Representation & Place Value -9**（43 vs 22，我们细）
- **Ratio & Proportion -11**（15 vs 11，我们细）
- **Multiplication & Division -12**（49 vs 26，我们细）
- **Fractions -21**（59 vs 34，我们细）
- **Geometry -23**（57 vs 34，我们细）

## 2. 三类清单

### 2.1 只有它有

- **Counting & Cardinality** 12 条。例：Rote counting to 100、Counting objects to 20、Comparing groups: more or fewer

Counting & Cardinality 判成「只有它有」是口径造成的：我们的数数、比多少写在「数的认识」的单元目标里（1上 20 以内、1下 100 以内），没有单列成一个主题；Marble 把「数到 100」「两组比多少」拆成了 12 条独立想法。

### 2.2 只有我有

（无。但「只有我有」在领域层看不出来——教材特有的东西散在主题里，见 2.3 的反向项）

### 2.3 两边都有，但相对整体粒度偏离 ≥ 25%

「倍数」是原始条数比；「偏离」是扣掉整体粒度差（2.36 倍）之后还剩多少。

| domain | 它 / 我 | 倍数 | 偏离 | 它那一侧最核心的三条 | 我这一侧的主题 |
|---|---:|---:|---:|---|---|
| Algebra | 19 / 3 | 6.3× | +168% | Coordinates in All Four Quadrants；What a symbol stands for；Using Simple Formulae | 式与方程（1 册） |
| Probability | 12 / 2 | 6.0× | +154% | Simulating chance events；Experimental probability；Complementary events | 可能性（1 册） |
| Mathematical Thinking | 48 / 12 | 4.0× | +69% | Real-World Mathematical Modelling；Advanced Multi-Step Problems；Understanding fractions (age 10+) | 运算与数量关系（3 册） |
| Data & Statistics | 40 / 11 | 3.6× | +54% | Pictograms and tally charts；Data Display Vocabulary；Sorting Data into Categories | 统计（5 册） |
| Ratio & Proportion | 15 / 11 | 1.4× | -42% | Area from scale drawings；Scale drawings and maps；Scale and similar shapes | 百分数、比和比例（2 册） |
| Geometry | 57 / 34 | 1.7× | -29% | Turns & Directions；Position, direction, and movement；Drawing perspective views | 立体图形、平面图形、观察物体、线与角、图形的运动、位置与方向、圆（9 册） |
| Fractions | 59 / 34 | 1.7× | -27% | What Is a Half?；Finding halves and quarters (age 5+)；Fractions of amounts | 分数、小数（6 册） |

## 3. 活动页盲区（这张表最容易读错的地方）

教材把下面这几样编成了**活动单元**，抽取时按 activity 处理，没进概念图——所以它们在本项目这一列是 0 条，在 Marble 那边是几十条：

| 内容 | 教材里的位置 | Marble 落在 | 为什么是 0 |
|---|---|---|---|
| 时间（认钟表、年月日、经过时间） | math-g2b-u5、math-g3b-u2 | Measurement | 教材把它编成「时间在哪里」「年、月、日的秘密」两个活动单元，抽取时按活动页处理，没进概念图。 |
| 人民币（元角分、算钱找钱） | math-g1b-u5 | Measurement | 「欢乐购物街」是模拟购物活动，同样没进概念图。 |
| 质量（克、千克、吨） | math-g3a-u2 | Measurement | 「曹冲称象的故事」承载等量代换与质量单位，按活动页处理。 |
| 方向与位置里「用方向和距离确定位置」以外的路线描述 | math-g4a-u6 | Geometry | 「寻找宝藏」是活动单元，只在「位置与方向」列留下 2 条。 |

**结论**：Measurement 那个 +9 的缺口里，有相当一部分是这道口径挡出来的，不是教材没教。时间、钱、质量若补成概念，这个缺口会从正翻负。

## 4. 口径敏感项：三处会翻结论的选择

1. **小数归 Fractions**（本表最大的一个选择）。Marble 把小数并进分数家族（decimal 命中 Fractions 14 条）。本表按它的切法算，Fractions 是 34 vs 59，判「我细得多」。**若按教材口径让小数独立成一线，Fractions 立刻变成 19 vs 59，判「它细得多」——同一个领域，结论 180 度反转。**
2. **运算与数量关系归 Mathematical Thinking**。教材这一列讲的是运算规则，Marble 把 order of operations、结合律交换律放进 Mathematical Thinking。若判它不属于这个 domain，Mathematical Thinking 会变成 48 vs 0——「只有它有」。
3. **活动页不计入**。见第 3 节。时间、钱、质量三样进来后，Measurement 与 Data & Statistics 的缺口会被吃掉大半。

## 5. 结构差异（数字之外，两条）

- **Marble 是图，我们是线**。它 514 条数学条目之间有 1,213 条前置边（hard/soft + 一句理由），同一个概念可以跨年龄反复出现；本项目一条概念绑一册教材的一条目标，没有前置边，先后关系只能从册次读。
- **它按「可教的一个想法」命名，我们按教材原句命名**。它的 `What Is a Half?`、`A Ten Is Ten Ones` 是一条能被单独教、单独测的想法；我们的「在教材开篇的数学游戏里做数数、观察、比较」是单元目标的切句。这也是两边条数差 2.4 倍的主因之一。

## 6. 下一步（第二层）

1. 把第 3 节那 4 处活动页补成概念（时间、钱、质量、路线），重跑本脚本——看 Measurement 的缺口还剩多少。**这一步做完，第一层的结论才算定稿。**
2. 对齐年龄轴：Marble 的 ageRange 换成中国册次（6–7 岁 = 1上），做「同一册次两边各有多少条」的对照，看教得早还是晚。
3. 只对第 1 节缺口最大的三个 domain（Mathematical Thinking、Data & Statistics、Algebra）做逐条抽样比对，20–30 对，标定换算率。

