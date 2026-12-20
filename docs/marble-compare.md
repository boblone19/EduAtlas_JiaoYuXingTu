# Marble 数学 taxonomy × 本项目小学数学：第一层对照

> 数据：Marble `os-taxonomy` v1 的 `data/topics.json`（数学 514 条）+ 本项目 `data/derived/concepts.json`（191 条）与其补录层 `data/derived/concepts_supplement.json`（22 条）。
> 生成脚本 `scripts/build_marble_compare.py`，映射表 `data/derived/marble_map.json`。改映射不用改脚本。

## 结论（一句话）

扣掉整体粒度差（它比我细 2.12 倍）之后：**数学思维、统计、代数、概率这四块明显比我们细；比例、几何、测量、分数这几块是我们比它细**。补录活动页之前，测量那一行显示「缺 9」，补录后翻成「更细 32」——那个缺口从头到尾就是口径挡出来的，不是教材没教。

## 0. 先看口径，否则表会读错

| | 条数 | 说明 |
|---|---:|---|
| Marble 数学（全部） | 514 | 12 个 domain，年龄 3–15 岁 |
| Marble 数学（小学段） | 451 | ageRange 整段落在 5–13 岁，与本项目 6–12 岁对齐 |
| 本项目（进图） | 191 | concept + skill；「综合实践」里的 2 条与 activity / review 不入 |
| 本项目（补录） | 22 | 活动单元里被整块记成 activity 的知识点，按原页补回（见第 3 节） |
| 本项目（合计） | **213** | 本表用它做分母 |
| 整体粒度换算率 | **2.12** | Marble 一条 ≈ 本项目 0.47 条（补录前是 2.36） |

三条口径选择（改任何一条，下面的结论会翻，见第 4 节）：
① 每个教材主题只挂一个 Marble domain，挂法按 **Marble 的切法**（小数并进 Fractions、运算律进 Mathematical Thinking），不按教材的切法；
② Marble 侧取 5–13 岁整段落入的条目，前后各放宽 1 岁，因为它的 ageRange 是近似区间；
③ 我方用 **213 条 = 进图 191 + 补录 22**；补录条目同样是「一个板块一条」的教材目标粒度，没有按 Marble 的 micro-topic 拆细。

## 1. 领域密度矩阵

「折算」= 合计条数 × 2.12，即**如果按 Marble 的粒度切，这个领域该有多少条**。缺口为正 = 它在这里比我们细（我们缺），为负 = 我们比它细。

| Marble domain | Marble（小学段） | 进图 | 补录 | 合计 | 折算 | 缺口 | 判定 |
|---|---:|---:|---:|---:|---:|---:|---|
| Measurement | 61 | 22 | 22 | 44 | 93 | -32 | 我细得多 |
| Fractions | 59 | 34 | 0 | 34 | 72 | -13 | 我略细 |
| Geometry | 57 | 34 | 0 | 34 | 72 | -15 | 我略细 |
| Multiplication & Division | 49 | 26 | 0 | 26 | 55 | -6 | 我略细 |
| Mathematical Thinking | 48 | 12 | 0 | 12 | 25 | +23 | 它细得多 |
| Number Representation & Place Value | 43 | 22 | 0 | 22 | 47 | -4 | 相当 |
| Data & Statistics | 40 | 11 | 0 | 11 | 23 | +17 | 它细得多 |
| Addition & Subtraction | 36 | 14 | 0 | 14 | 30 | +6 | 它略细 |
| Algebra | 19 | 3 | 0 | 3 | 6 | +13 | 它细得多 |
| Ratio & Proportion | 15 | 11 | 0 | 11 | 23 | -8 | 我细得多 |
| Probability | 12 | 2 | 0 | 2 | 4 | +8 | 它细得多 |
| Counting & Cardinality | 12 | 0 | 0 | 0 | 0 | +12 | 只有它有 |

按缺口排序（只看两边都有的）：

- **Mathematical Thinking +23**（48 vs 12，我们缺）
- **Data & Statistics +17**（40 vs 11，我们缺）
- **Algebra +13**（19 vs 3，我们缺）
- **Probability +8**（12 vs 2，我们缺）
- **Addition & Subtraction +6**（36 vs 14，我们缺）
- **Number Representation & Place Value -4**（43 vs 22，我们细）
- **Multiplication & Division -6**（49 vs 26，我们细）
- **Ratio & Proportion -8**（15 vs 11，我们细）
- **Fractions -13**（59 vs 34，我们细）
- **Geometry -15**（57 vs 34，我们细）
- **Measurement -32**（61 vs 44，我们细）

## 2. 三类清单

### 2.1 只有它有

- **Counting & Cardinality** 12 条。例：Rote counting to 100、Counting objects to 20、Comparing groups: more or fewer

Counting & Cardinality 判成「只有它有」是口径造成的：我们的数数、比多少写在「数的认识」的单元目标里（1上 20 以内、1下 100 以内），没有单列成一个主题；Marble 把「数到 100」「两组比多少」拆成了 12 条独立想法。

### 2.2 只有我有

（无。但「只有我有」在领域层看不出来——教材特有的东西散在主题里，见 2.3 的反向项）

### 2.3 两边都有，但相对整体粒度偏离 ≥ 25%

「倍数」是原始条数比；「偏离」是扣掉整体粒度差（2.12 倍）之后还剩多少。

| domain | 它 / 我 | 倍数 | 偏离 | 它那一侧最核心的三条 | 我这一侧的主题 |
|---|---:|---:|---:|---|---|
| Algebra | 19 / 3 | 6.3× | +199% | Coordinates in All Four Quadrants；What a symbol stands for；Using Simple Formulae | 式与方程（1 册） |
| Probability | 12 / 2 | 6.0× | +183% | Simulating chance events；Experimental probability；Complementary events | 可能性（1 册） |
| Mathematical Thinking | 48 / 12 | 4.0× | +89% | Real-World Mathematical Modelling；Advanced Multi-Step Problems；Understanding fractions (age 10+) | 运算与数量关系（3 册） |
| Data & Statistics | 40 / 11 | 3.6× | +72% | Pictograms and tally charts；Data Display Vocabulary；Sorting Data into Categories | 统计（5 册） |
| Ratio & Proportion | 15 / 11 | 1.4× | -36% | Area from scale drawings；Scale drawings and maps；Scale and similar shapes | 百分数、比和比例（2 册） |
| Measurement | 61 / 44 | 1.4× | -35% | Days, Weeks, Months & Years；Measuring length and height (age 5+)；Choosing measurement units | 常见的量、周长、面积、体积与容积（6 册） |

## 3. 补录层：活动页里的知识点，与被它挡住的测量

教材把下面这几样编成了**活动单元**（整块活动页、无编号例题），抽取时整个单元记成一条 activity，于是里面的知识点一条都没进概念图。补录层按单元原页把它们补回来，**粒度与 `concepts.json` 一致：一个板块一条**，不按 Marble 的 micro-topic 拆细。原页页码已逐条核对过，写进每条的 `source`。

| 内容 | 教材里的位置 | 落进 | 补录 | 为什么当初是 0 |
|---|---|---|---:|---|
| 时间（认钟表、时分秒、年月日、24 时计时法、经过时间） | math-g2b-u1、math-g3b-u6 | Measurement | 10 | 教材把它编成「时间在哪里」（2下 第一单元）和「年、月、日的秘密」（3下 第六单元）两个活动单元，抽取时整个单元记为 activity，知识点没进概念图。 |
| 人民币（元角分、换钱、付钱找零） | math-g1b-u7 | Measurement | 4 | 「欢乐购物街」是模拟购物活动单元，整块按 activity 处理。 |
| 质量（克、千克、吨、读秤、量感、斤两） | math-g3a-u4 | Measurement | 5 | 「曹冲称象的故事」承载质量单位与等量代换，按活动页处理。 |
| 长度测量（量身体、身体尺、统一单位的必要） | math-g2a-u6 | Measurement | 3 | 「身体上的尺子」是活动单元；「常见的量」那一列只收进了 2上 的厘米和米、3上 的毫米分米千米，没有收这一块。 |

补录后这一块的账（测量是全部补录的去处）：

- 测量：进图 22 + 补录 22 = **44 条**；按 2.12 折算 93 条，对 Marble 的 61 条，缺口 **-32**。补录前是 **+9**（口径 2.36、22 条）。同一个领域、同一批 Marble 条目，差别全在「活动页里的知识点算不算数」。**从「缺」翻成「更细」。**

补录了什么（按单元）：

- **欢乐购物街**（math-g1b-u7，4 条）：
  - 认识人民币的单位是元、角、分，认得出常见面额　`p78`
  - 知道 1 元 = 10 角、1 角 = 10 分，会把几元几角换成角　`p79`
  - 会把一张大面额换成几张小额（20 元换 2 张 10 元或 4 张 5 元）　`p79`
  - 在购物里算总价、付钱、找零　`p80`
- **身体上的尺子**（math-g2a-u6，3 条）：
  - 会用尺量出身高、肩宽、腰围、头围这些身体部位的长度　`p68`
  - 认识身体尺（拃、庹、步、脚），会用身体尺估测长度　`p69`
  - 体会长度单位要统一：两人都用庹量黑板，结果不一样　`p71`
- **时间在哪里**（math-g2b-u1，5 条）：
  - 认识钟面：12 个大格、每格 5 小格、共 60 小格，能认出整时　`p2`
  - 知道 1 时 = 60 分、1 分 = 60 秒：时针一圈 12 时、分针一圈 60 分、秒针一圈 60 秒　`p3`
  - 会读钟面上的几时几分（分针从 12 起数过几个小格）　`p4`
  - 体验 1 分、1 秒有多长，会估一段时间（闭眼数到 30 秒）　`p5`
  - 会算一件事经过了多长时间（从几点到几点用了多久）　`p7`
- **曹冲称象的故事**（math-g3a-u4，5 条）：
  - 认识质量单位克和千克，知道 1 千克 = 1000 克　`p32`
  - 认识质量单位吨，知道 1 吨 = 1000 千克　`p33`
  - 会读秤上的刻度（指针指到几就是几克或几千克）　`p33`
  - 建立 1 克、1 千克、1 吨的量感，会给物品选合适的质量单位　`p34`
  - 会用已知质量的物品当标准去估测（没有秤的时候）　`p36`
- **年、月、日的秘密**（math-g3b-u6，5 条）：
  - 知道一年有 12 个月，大月 31 天、小月 30 天，2 月除外　`p78`
  - 知道平年 2 月 28 天、闰年 29 天，会判断某一年是平年还是闰年　`p78`
  - 会算经过的天数（保质期到哪天、假期有多少天）　`p79`
  - 知道 1 日 = 24 时（地球自转一圈），会用 24 时计时法记时间　`p81`
  - 会把普通计时法和 24 时计时法互相改写，并算出营业了多长时间　`p81`

这次没补的：

- 位置与路线（用方向和距离描述路线）（math-g4a-u8）——「寻找宝藏」属 Geometry，不影响测量这块的定稿，留到第二层一起看。

**结论**：测量那一行补录前写「缺 9」，补录后写「更细 32」。同一个领域、同一份数据，差别全在「活动页里的知识点算不算数」。**第一层到这里定稿：测量不再是待办项。**

## 4. 口径敏感项：四处会翻结论的选择

1. **小数归 Fractions**（本表最大的一个选择）。Marble 把小数并进分数家族（decimal 命中 Fractions 14 条）。本表按它的切法算，Fractions 是 34 vs 59，判「我略细」。**若按教材口径让小数独立成一线，Fractions 立刻变成 19 vs 59，判「它细得多」——同一个领域，结论 180 度反转。**
2. **运算与数量关系归 Mathematical Thinking**。教材这一列讲的是运算规则，Marble 把 order of operations、结合律交换律放进 Mathematical Thinking。若判它不属于这个 domain，Mathematical Thinking 会变成 48 vs 0——「只有它有」。
3. **活动页补不补**。见第 3 节。补录前测量「缺 9」，补录后「更细 32」，同时整体换算率从 2.36 降到 2.12（分母多了 22 条），其余各行也跟着小幅移动。
4. **补录的粒度**。本表按「一个板块一条」（22 条）。若按 Marble 的 micro-topic 拆，时间一块就能拆出二三十条，测量会一路「更细」到失真；反过来若只补到单元级（4 条），测量仍会显示「缺」。**22 条是照着课时目标定的。**

## 5. 结构差异（数字之外，两条）

- **Marble 是图，我们是线**。它 514 条数学条目之间有 1,213 条前置边（hard/soft + 一句理由），同一个概念可以跨年龄反复出现；本项目一条概念绑一册教材的一条目标，没有前置边，先后关系只能从册次读。
- **它按「可教的一个想法」命名，我们按教材原句命名**。它的 `What Is a Half?`、`A Ten Is Ten Ones` 是一条能被单独教、单独测的想法；我们的「在教材开篇的数学游戏里做数数、观察、比较」是单元目标的切句。这也是两边条数差 2.4 倍的主因之一。

## 6. 下一步（第二层）

1. ~~把活动页补成概念~~（已完成，22 条，见第 3 节）。剩「寻找宝藏」的路线描述没补，它属几何，不影响测量。
2. 对齐年龄轴：Marble 的 ageRange 换成中国册次（6–7 岁 = 1上），做「同一册次两边各有多少条」的对照，看教得早还是晚。
3. 只对第 1 节缺口最大的三个 domain（Mathematical Thinking、Data & Statistics、Algebra）做逐条抽样比对，20–30 对，标定换算率。

