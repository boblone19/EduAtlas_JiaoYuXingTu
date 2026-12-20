# Marble 测量 67 条 × 我方：概念覆盖（第二层试点）

> 基准面：Marble `data/topics.json` 里 Mathematics × Measurement 的**全部 67 条**，不按年龄切。判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；生成脚本 `scripts/build_marble_coverage.py`。

## 结论（一句话）

教材讲到 56 条（36 有 + 20 形有），占 **84%**；真正被抽成概念的只有 36 条，**概念化率 54%**。缺口主要不是教材没教，而是 **20 条「形有」**——教材有内容、我们的概念层是空的。

## 1. 三态口径

| 态 | 含义 | 谁的问题 | 本域 |
|---|---|---|---:|
| **有** | 我方有对应概念（可 1:N，一条 Marble 对我方多条） | — | 36 |
| **形有** | 教材里有这个内容，但概念层是空的（活动页、开篇、单元目标里） | **我们自己的抽取缺口** | 20 |
| **无** | 教材不编，或不教 | 教材缺口（要判该不该有） | 11 |

- **教材覆盖度** = （有 + 形有）/ 67 = **84%**
- **概念化率** = 有 / 67 = **54%** ← 我们自己把教材内容变成概念的比例

两个数必须分开看：只报前者会掩盖我们的空洞，只报后者会抹掉教材的真实缺口。

6 岁前（ageRangeStart ≤ 4）那 6 条单独记：有 1、形有 2、无 3。这批不因为「中国 6 岁才入学」被排除在外——年龄不是完整性维度。

## 2. 形有：20 条，我们自己漏掉的

这些是本轮最该动手的：教材里明明有，抽取时没成概念。按「能不能马上补」排序：

- **Measurable Attributes of Objects**（4–7 岁）  「长度、质量、容量都是可测量的属性」这层元认识，教材不单列，靠单元标题隐含
- **Comparing Lengths & Heights**（4–6 岁）  1上 准备课有比长短高矮，未成概念；我方最早的长度概念是 2上 认识厘米
- **Capacity and volume**（5–7 岁）  教材 5下 p38「容积和容积单位」教 1L=1dm³、1L=1000mL，概念层漏了整节
- **Choosing measurement units**（6–8 岁）→ g3a「建立 1 克、1 千克、1 …」  只有质量「选合适单位」成了概念；长度与容量的选单位没单列
- **Measuring length**（6–8 岁）→ g2a「认识长度单位厘米和米」  「三个物体比长短并排序」教材 1上 有，未成概念
- **Comparing and ordering measurements**（6–7 岁）→ g2a「会用厘米、米判断和估计物体大…」  长度有估计，质量与容量的比较排序没有对应概念
- **Comparing mass and capacity indirectly**（6–8 岁）→ g3a「会用已知质量的物品当标准去估…」  质量有「用已知质量物品估测」，容量的间接比较没有
- **Calculating with measurements**（7–10 岁）→ g3a「会进行长度单位之间的换算」  换算成了概念；「带单位的加减计算」没单列
- **Addition and subtraction word problems (lengths)**（7–9 岁）  长度情境的加减问题教材有，未作为测量概念单列（只在数的应用里）
- **Comparing lengths by measuring**（7–8 岁）  「量完再求长多少」没单列；1下 求相差是纯数的情境
- **Area and the distributive property**（8–10 岁）  分配律在 4下 运算律里有了，但「用拼摆讲面积分配」没连起来
- **Perimeters of polygons**（8–11 岁）→ g3b「会算长方形、正方形的周长」  只有长方形正方形周长；多边形周长未单列
- **Converting whole-number metric and time units**（8–10 岁）→ g3a「会进行长度单位之间的换算」、g3b「会进行面积单位之间的换算」  长度、面积、时间换算有；质量与容量换算缺
- **Estimating, comparing and calculating measures and money**（8–11 岁）→ g3a「建立 1 克、1 千克、1 …」、g3a「会用已知质量的物品当标准去估…」  估测与选单位有；「估算—比较—计算」合成一条的层没单列
- **Estimating capacity**（8–11 岁）  教材 5下 p38 有「一纸杯约多少毫升」，概念层缺
- **Finding start or finish times**（8–10 岁）→ g2b「会算一件事经过了多长时间（从…」  只有正向算经过时间；已知时长反推起止时刻未单列
- **Measurement word problems with fractions and decimals**（9–10 岁）  分数小数解决问题教材有，但没挂到测量情境上
- **Perimeter of Compound Shapes**（9–11 岁）  组合图形只做面积（5上），周长没做
- **Volume as additive**（10–11 岁）  体积可加只在排水法里隐含，未单列为概念
- **Solving problems with measurement conversions**（10–12 岁）→ g3a「会进行长度单位之间的换算」  换算会，但「多步换算+计算」的合成问题没单列

## 3. 无：11 条，教材不编或不教

要分开两类看——**该补的缺口**和**不必补的差异**：

- **Ordering Events in Time**（4–6 岁）按时间顺序排事件，教材不单列；2下 时间单元只做认钟与时长
- **Comparing Capacity**（4–7 岁）容量的直接比较，教材没有；容量到 5下 才以「容积」出现
- **Time comparison words**（4–6 岁）快慢、先后这类时间比较词，教材不单列
- **Measuring & Plotting Lengths**（7–8 岁）教材没有测量点图（line plot），测量数据走条形统计图
- **Roman-numeral clock faces**（7–8 岁）教材不教罗马数字钟面，不必补
- **Halves and quarters (age 8+)**（8–9 岁）「测量数据精确到半单位/四分之一单位」，教材不做
- **Length stays the same when moved or bent**（8–11 岁）长度守恒是发展心理学的点，教材不单列，不必补
- **Liquid volume stays the same during pouring**（8–11 岁）容量守恒同上，教材不单列
- **Measurement Line Plots**（9–10 岁）同 line plot，教材没有
- **Metric & Imperial Conversion**（9–11 岁）英制单位（英寸、英尺、品脱）教材不教，不必补
- **Volume with fraction lengths**（11–12 岁）分数边长的体积，教材没有

## 4. 前置断层：教了结论，没教前提

Marble 的硬前置边里，两端都落在这个 domain 的有 **60 条**。其中：

- **2 条真断层**：终点我方「有」，起点我方「无」——链子断在前一环。
- **6 条半断层**：终点「有」，起点「形有」——前提在教材里，但没抽成概念。

真断层逐条（按 Marble 的 centrality 不重要，按链条读）：

- 缺 **Ordering Events in Time** → 却教了 **Days, Weeks, Months & Years**
- 缺 **Time comparison words** → 却教了 **Comparing and ordering durations**

半断层（补上「形有」就自动消失的）：

- **Calculating with measurements**（形有）→ **Reading between scale marks**（有）
- **Choosing measurement units**（形有）→ **Reading between scale marks**（有）
- **Comparing Lengths & Heights**（形有）→ **Measuring length and height (age 5+)**（有）
- **Converting whole-number metric and time units**（形有）→ **Converting metric units with decimals**（有）
- **Measurable Attributes of Objects**（形有）→ **Measuring mass and weight (age 4+)**（有）
- **Perimeters of polygons**（形有）→ **Area and perimeter of rectangles**（有）

## 5. 下一步

1. 把第 2 节里能补的「形有」补成概念（像 D-115 那样按原页补，写进 `concepts_supplement.json`），补完重跑本脚本，看概念化率涨到多少。
2. 另外 11 个 domain 按同一口径推进：每域一张判定表，逐域接进 `marble_coverage.json`。
3. 全 12 域判完，才谈「Marble 是基准，我方完整度是多少」——现在这个数只对测量成立。

