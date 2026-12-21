# Marble 数学 × 我方：概念覆盖（第二层，逐域）

> 基准面：Marble `data/topics.json` 里 Mathematics 某 domain 的**全部条目**，不按年龄切。判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；生成脚本 `scripts/build_marble_coverage.py`。

## 总览

域按**起始年龄**排（小的在前），同龄按跨度、再按条数。这个顺序不是 Marble 给的，是这里定的：它读起来等于「孩子几岁会撞上这一块」。

| 域 | 年龄 | 基准条数 | 其中小学段 | 有 | 形有 | 学前有 | 无 | 全量覆盖 | 全量概念化 | 小学段覆盖 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 几何 | 3–15 岁 | 74 | 64 | 49 | 4 | 2 | 19 | 72% | 66% | 78% |
| 数数与基数 | 4–9 岁 | 18 | 18 | 9 | 6 | 0 | 3 | 83% | 50% | 83% |
| 数学思维 | 4–12 岁 | 50 | 50 | 12 | 36 | 0 | 2 | 96% | 24% | 96% |
| 测量 | 4–13 岁 | 67 | 67 | 41 | 15 | 1 | 10 | 84% | 61% | 84% |
| 加减 | 4–13 岁 | 43 | 43 | 32 | 8 | 0 | 3 | 93% | 74% | 93% |
| 代数 | 4–14 岁 | 31 | 20 | 7 | 7 | 1 | 16 | 45% | 23% | 55% |
| 分数 · 小数 · 百分数 | 5–13 岁 | 59 | 59 | 53 | 4 | 0 | 2 | 97% | 90% | 97% |
| 乘除 | 5–13 岁 | 49 | 49 | 40 | 5 | 0 | 4 | 92% | 82% | 92% |
| 数的表示与位值 | 5–14 岁 | 47 | 43 | 35 | 5 | 0 | 7 | 85% | 74% | 93% |
| 数据与统计 | 5–14 岁 | 44 | 40 | 12 | 9 | 0 | 23 | 48% | 27% | 52% |
| 概率 | 6–14 岁 | 14 | 12 | 2 | 3 | 0 | 9 | 36% | 14% | 42% |
| 比与比例 | 9–14 岁 | 18 | 15 | 11 | 5 | 0 | 2 | 89% | 61% | 87% |

四态：**有**＝我方有概念；**形有**＝教材有内容、概念层空（我们自己的洞）；**学前有**＝教材不编，但《3—6岁儿童学习与发展指南》数学认知里有这条目标（不是缺口）；**无**＝教材和指南都不列。`学前有`只可能出现在 6 岁前的条目上——指南只覆盖 3–6 岁。

「小学段」＝年龄上界 ≤13 的条目。第一层用的是这个子集，所以两层的数字要分开看：Marble 有些域深到 15 岁（几何），全量口径会把初中条目算成我们的缺口。

## 6 岁前：25 条对《3—6岁儿童学习与发展指南》

教材从 1 年级（6 岁）开始编，Marble 有一批条目从 3–5 岁就起。判它们「缺失」之前，得先问一句中国这套课程在这个年龄有没有目标——答案是教育部 2012 年那份指南，数学认知列在科学领域下，三条目标。

**结果：20 条指南有目标（强 10 / 部分 10），5 条两边都不列。**有目标的那批不是缺口，是「入学前就该有、教材默认孩子带着进来」。

| Marble 条目 | 年龄 | 领域 | 教材 | 指南目标 · 年龄档 | 指南原文 | 判定 |
|---|---|---|---|---|---|---|
| Patterns & Sequences | 3–7 岁 | 几何 | 形有 | 目标1 · 5~6岁 | 「能发现事物简单的排列规律，并尝试创造新的排列规律。」 | 强 |
| Positional Language | 3–6 岁 | 几何 | 无 | 目标3 · 3~4岁 | 「能感知物体基本的空间位置与方位，理解上下、前后、里外等方位词。」 | 强 |
| Comparing Capacity | 4–7 岁 | 测量 | 无 | 目标2 · 3~4岁 | 「能感知和区分物体的大小、多少、高矮长短等量方面的特点……」 | 部分 |
| Comparing Lengths & Heights | 4–6 岁 | 测量 | 形有 | 目标2 · 3~4岁 | 「能感知和区分物体的大小、多少、高矮长短等量方面的特点，并能用相应的词表示。」 | 强 |
| Estimating quantities in visible collections | 4–6 岁 | 数数与基数 | 形有 | — | — | 无 |
| Finding the repeating unit | 4–7 岁 | 代数 | 无 | 目标1 · 5~6岁 | 「能发现事物简单的排列规律，并尝试创造新的排列规律。」 | 强 |
| Measurable Attributes of Objects | 4–7 岁 | 测量 | 形有 | 目标2 · 4~5岁 | 「能感知和区分物体的粗细、厚薄、轻重等量方面的特点，并能用相应的词语描述。」 | 强 |
| One More Each Time | 4–6 岁 | 数数与基数 | 形有 | 目标2 · 4~5岁 | 「能通过实际操作理解数与数之间的关系，如5比4多1；2和3合在一起是5。」 | 强 |
| Ordering Events in Time | 4–6 岁 | 测量 | 无 | — | — | 无 |
| Representing Addition and Subtraction | 4–6 岁 | 加减 | 形有 | 目标2 · 5~6岁 | 「借助实际情境和操作（如合并或拿取）理解“加”和“减”的实际意义。」 | 强 |
| Subitising to 5 | 4–6 岁 | 数数与基数 | 形有 | 目标2 · 3~4岁 | 「能手口一致地点数5个以内的物体，并能说出总数。能按数取物。」 | 部分 |
| Time comparison words | 4–6 岁 | 测量 | 无 | — | — | 无 |
| Using objects to model real problems | 4–7 岁 | 数学思维 | 形有 | 目标2 · 教育建议 | 「借助实际情境和操作（如合并或拿取）理解“加”和“减”的实际意义。」 | 部分 |
| Arrays for multiplication | 5–8 岁 | 乘除 | 形有 | — | — | 无 |
| Comparing groups: more or fewer | 5–7 岁 | 数数与基数 | 形有 | 目标2 · 3~4岁 | 「能通过一一对应的方法比较两组物体的多少。」 | 强 |
| Counting in 2s | 5–7 岁 | 数数与基数 | 形有 | — | — | 无 |
| Early Maths Vocabulary | 5–7 岁 | 数学思维 | 形有 | 目标2 · 3~4岁 | 「……并能用相应的词表示。」 | 部分 |
| Formulating mathematical problems | 5–8 岁 | 数学思维 | 形有 | 目标1 · 5~6岁 | 「能发现生活中许多问题都可以用数学的方法来解决……」 | 部分 |
| Hands-On Problem Solving | 5–7 岁 | 数学思维 | 形有 | 目标2 · 5~6岁 | 「能通过实物操作或其它方法进行10以内的加减运算。」 | 部分 |
| Making Sense of Problems | 5–7 岁 | 数学思维 | 形有 | 目标1 · 5~6岁 | 「能发现生活中许多问题都可以用数学的方法来解决，体验解决问题的乐趣。」 | 部分 |
| Pictograms and tally charts | 5–7 岁 | 数据与统计 | 形有 | 目标2 · 5~6岁 | 「能用简单的记录表、统计图等表示简单的数量关系。」 | 强 |
| Real-World to Maths Connections | 5–7 岁 | 数学思维 | 形有 | 目标1 · 5~6岁 | 「能发现生活中许多问题都可以用数学的方法来解决，体验解决问题的乐趣。」 | 部分 |
| Seeing parts within 10 | 5–6 岁 | 数数与基数 | 形有 | 目标2 · 4~5岁 | 「能通过实际操作理解数与数之间的关系，如5比4多1；2和3合在一起是5。」 | 强 |
| Spotting mathematical patterns | 5–7 岁 | 数学思维 | 形有 | 目标1 · 5~6岁 | 「能发现事物简单的排列规律，并尝试创造新的排列规律。」 | 部分 |
| Turns & Directions | 5–7 岁 | 几何 | 无 | 目标3 · 5~6岁 | 「能辨别自己的左右。／能使用上下、前后、里外、中间、旁边等方位词描述物体的位置和运动方向。」 | 部分 |

逐条判定的理由、以及「部分」为什么只算部分，见 `docs/pre6-guide-mapping.md`（由 `scripts/build_pre6_guide.py` 从同一份 `pre6_guide.json` 生成，两边不会漂）。

---

## 几何（3–15 岁）：74 条，教材讲了 72%，概念化 66%

四态：**有** 49 / **形有** 4 / **学前有** 2 / **无** 19。教材覆盖度 =（有+形有）/ 74 = 72%；概念化率 = 有 / 74 = 66%。

只看小学段（年龄上界 ≤13）的 64 条：有 46 / 形有 4 / 学前有 2 / 无 12，覆盖 **78%**、概念化 **72%**；另外 10 条落在 14–15 岁（初中），本就不在小学教材范围。

6 岁前那 7 条单独记：有 5、形有 1、学前有 1、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 4 条

- **Patterns & Sequences**（3–7 岁）  2024 版删掉了旧版 一年级下「找规律」单元；二年级下 有余数除法里有「按规律排列」，未成概念｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现事物简单的排列规律，并尝试创造新的排列规律。」——课程里这层有出处，缺口只在我们的概念层。
- **Congruent shapes and objects by matching**（6–11 岁）  教材有「完全重合」的叠合比较（轴对称、平移处），但小学不用「全等」这个词，也没成概念
- **Regular and irregular polygons**（9–12 岁）  教材只认正三角形、正方形，没有「正多边形/不规则多边形」这个分类层
- **Tessellations and transformation patterns**（11–12 岁）  五年级上 u7「有趣的密铺」是活动单元（纯 activity，概念层 0 条）

### 学前有 2 条

教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。

- **Positional Language**（3–6 岁）上下、前后、里外这类位置词，人教版 1–2 年级没有位置单元（一年级上、一年级下、二年级上、二年级下 目录都没有），位置内容到 六年级上「位置与方向」才出现｜【学前指南】科学·数学认知 目标3（3~4岁）：「能感知物体基本的空间位置与方位，理解上下、前后、里外等方位词。」——教材不编，学前有目标，不是我们的缺口。
- **Turns & Directions**（5–7 岁）左转右转、转半圈这类转向，1–2 年级教材不编，要到 三年级下「生活中的运动现象」才碰旋转｜【学前指南】科学·数学认知 目标3（5~6岁）：「能辨别自己的左右。／能使用上下、前后、里外、中间、旁边等方位词描述物体的位置和运动方向。」——教材不编，学前有目标，不是我们的缺口。

### 无 19 条

- **Position, direction, and movement**（6–8 岁）3 年级没有位置与方向单元；教材到 六年级上 才讲数对与「方向+距离」。Marble 把它当作角与直角的前置，我方 三年级上 直接认角，属顺序差异
- **Rotational symmetry**（8–12 岁）旋转对称（中心对称）人教版小学不编，初中才讲
- **Why objects suit their uses**（8–9 岁）「为什么轮子是圆的」这类结构与用途的解释，教材不做
- **Approximating objects with shapes**（9–10 岁）用几何体近似实物（这个盒子约是个长方体），教材不单列这层
- **Shapes on a coordinate grid**（11–12 岁）给顶点坐标求面积这类，人教版小学不做
- **Coordinate Transformations**（11–14 岁）坐标变换，初中内容
- **Diagonals of quadrilaterals**（11–12 岁）对角线，初中内容，小学不碰
- **Drawing triangles accurately**（11–13 岁）尺规精确作三角形，初中内容。它被 Marble 当作「哪些三角形可能」的前提，我方 四年级下 就用三边关系判断，属顺序差异，不是缺前提
- **Geometry notation and sketching**（11–13 岁）△ABC、∠A 这类几何记号，初中才系统引入。Marble 把它当作三角形四边形性质的前置
- **Understanding angles (age 11+)**（11–13 岁）初中的角（对顶角、邻补角）。Marble 把它当作多边形内角和的前置
- **Symmetry of 3-D solids**（11–13 岁）立体的对称面，初中内容
- **3-D shapes (age 11+)**（11–13 岁）初中立体几何（棱柱、棱锥、球的截面）
- **Drawing perspective views**（12–13 岁）透视作图，初中美术/几何，数学教材不编
- **Similarity and enlargement**（12–14 岁）相似与放大，初中内容
- **Congruent triangles**（12–14 岁）全等三角形，初中内容
- **Ruler and compass constructions**（12–14 岁）尺规作图，初中内容
- **Angles with parallel lines**（12–14 岁）平行线性质（同位角、内错角），初中内容
- **Applying Pythagoras' theorem**（13–14 岁）勾股定理，初中内容
- **Trigonometry basics**（13–15 岁）三角比，初中后期/高中

### 前置断层

两端都落在本域的硬前置边 103 条：真断层 5、半断层 1。

- 缺 **Drawing triangles accurately** → 却教了 **Which triangles are possible**
- 缺 **Position, direction, and movement** → 却教了 **Understanding angles**
- 缺 **Position, direction, and movement** → 却教了 **Right Angles & Turns**
- 缺 **Geometry notation and sketching** → 却教了 **Properties of triangles and quadrilaterals**
- 缺 **Understanding angles (age 11+)** → 却教了 **Angle sums in triangles and polygons**
- **Regular and irregular polygons**（形有）→ **Classifying shapes by properties**（有）

---

## 数数与基数（4–9 岁）：18 条，教材讲了 83%，概念化 50%

四态：**有** 9 / **形有** 6 / **学前有** 0 / **无** 3。教材覆盖度 =（有+形有）/ 18 = 83%；概念化率 = 有 / 18 = 50%。

6 岁前那 6 条单独记：有 3、形有 3、学前有 0、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 6 条

- **One More Each Time**（4–6 岁）  一年级上 p22「5 添上 1 是 6」有这道例题，但「每次多 1」没写成概念｜【学前指南】科学·数学认知 目标2（4~5岁）：「能通过实际操作理解数与数之间的关系，如5比4多1；2和3合在一起是5。」——课程里这层有出处，缺口只在我们的概念层。
- **Subitising to 5**（4–6 岁）  一年级上 情境图（1 个太阳、2 只小鸟）直接给数量，隐含目测数群，但没有「不数、一眼看出」的教学｜【学前指南】科学·数学认知 目标2（3~4岁）：「能手口一致地点数5个以内的物体，并能说出总数。能按数取物。」——课程里这层有出处，缺口只在我们的概念层。
- **Estimating quantities in visible collections**（4–6 岁）  教材 一年级下、二年级上 有「估一估有多少」的活动页，未单列为概念｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Comparing groups: more or fewer**（5–7 岁）  一年级上 p17「比多少」用一一对应比较，概念层未单列（一年级上 u1 开篇游戏里的「男生多 1 个」也不进图）｜【学前指南】科学·数学认知 目标2（3~4岁）：「能通过一一对应的方法比较两组物体的多少。」——课程里这层有出处，缺口只在我们的概念层。
- **Counting in 2s**（5–7 岁）  二年级上 乘法口诀（2、5、10 的乘法）里体现跳数，但没有「2 个 2 个数」的跳数概念｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Seeing parts within 10**（5–6 岁）  一年级上 有数的组成（6 可以分成 5 和 1），概念层未单列——这是 一年级上 概念层最明显的一个洞｜【学前指南】科学·数学认知 目标2（4~5岁）：「能通过实际操作理解数与数之间的关系，如5比4多1；2和3合在一起是5。」——课程里这层有出处，缺口只在我们的概念层。

### 无 3 条

- **Counting forwards and backwards**（6–8 岁）3 个 3 个数，人教版不教这种跳数；3 的乘法另走乘法口诀
- **Skip Counting (4s, 8s, 50s, 100s)**（7–9 岁）4、8、50、100 的跳数，人教版不单教
- **Counting in 6s**（8–9 岁）6、7、9 只在乘法口诀里出现；25、1000 的跳数人教版不教

### 前置断层

两端都落在本域的硬前置边 13 条：真断层 0、半断层 3。

- **Counting in 2s**（形有）→ **Counting big collections in groups**（有）
- **Counting in 2s**（形有）→ **Counting Within 1,000**（有）
- **Counting in 2s**（形有）→ **Counting forwards and backwards (age 6+)**（有）

---

## 数学思维（4–12 岁）：50 条，教材讲了 96%，概念化 24%

四态：**有** 12 / **形有** 36 / **学前有** 0 / **无** 2。教材覆盖度 =（有+形有）/ 50 = 96%；概念化率 = 有 / 50 = 24%。

6 岁前那 2 条单独记：有 1、形有 1、学前有 0、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 36 条

- **Using objects to model real problems**（4–7 岁）  一年级上 用圆片、小棒摆一摆再算，教材有这个动作，但没写成「用实物表示问题」｜【学前指南】科学·数学认知 目标2（教育建议）：「借助实际情境和操作（如合并或拿取）理解“加”和“减”的实际意义。」——课程里这层有出处，缺口只在我们的概念层。
- **Making Sense of Problems**（5–7 岁）  每个「解决问题」板块都有「知道了什么？要解决什么？」三步，未成概念｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现生活中许多问题都可以用数学的方法来解决，体验解决问题的乐趣。」——课程里这层有出处，缺口只在我们的概念层。
- **Spotting mathematical patterns**（5–7 岁）  一年级上 有 3+2 与 2+3 得数相同的练习，但「交换顺序总数不变」没写成概念｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现事物简单的排列规律，并尝试创造新的排列规律。」——课程里这层有出处，缺口只在我们的概念层。
- **Early Maths Vocabulary**（5–7 岁）  数数、比较、描述图形与位置的词教材都用，但词汇本身不作为教学内容｜【学前指南】科学·数学认知 目标2（3~4岁）：「……并能用相应的词表示。」——课程里这层有出处，缺口只在我们的概念层。
- **Real-World to Maths Connections**（5–7 岁）  情境图 → 算式 → 说一说是 一年级上 每节课的固定环节，概念层未单列｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现生活中许多问题都可以用数学的方法来解决，体验解决问题的乐趣。」——课程里这层有出处，缺口只在我们的概念层。
- **Hands-On Problem Solving**（5–7 岁）  一年级上 用手指、小棒、圆片帮忙解题，教材有，未成概念｜【学前指南】科学·数学认知 目标2（5~6岁）：「能通过实物操作或其它方法进行10以内的加减运算。」——课程里这层有出处，缺口只在我们的概念层。
- **Formulating mathematical problems**（5–8 岁）  一年级上起每个练习都有「你还能提出什么数学问题」，教材有，未成概念｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现生活中许多问题都可以用数学的方法来解决……」——课程里这层有出处，缺口只在我们的概念层。
- **Explaining Mathematical Reasoning**（6–8 岁）  「说一说你是怎么想的」是教材固定栏目，未成概念
- **Connecting maths to real life**（6–8 岁）  用线段图、算式表示实际问题（二年级上 起有线段图），未成概念
- **Numbers on a number line**（6–7 岁）  一年级上 直尺上的数、一年级下 百数表、二年级上 数线，工具都在用，未成「选工具」的概念
- **Generalising Patterns**（6–8 岁）  二年级上 背口诀时找规律（相邻口诀差几），教材有引导，未成概念
- **Precise Maths Communication**（6–8 岁）  说清算式里各部分的意思、带单位，教材有要求，未成概念
- **Connecting Representations**（6–8 岁）  实物—图形—算式三种表示的互译，教材在做，未成概念
- **Shape patterns**（6–7 岁）  用运算性质与位值规律简化计算（二年级下 万以内加减的规律），未成概念
- **Understanding fractions (age 7+)**（7–8 岁）  精确用语（位值、分数、单位）在 三年级上、三年级下 都有要求，未成概念
- **Justifying mathematical reasoning**（7–8 岁）  三年级上 起有「为什么这样算」「错在哪里」的追问，未成概念
- **Understanding fractions**（7–8 岁）  三位数与分数在情境、图、算式之间转换，教材在做，未成概念
- **Choosing the right strategy**（7–9 岁）  三年级上 起有「估算还是精算」的选择，未成「策略选择」概念
- **Shape patterns (age 7+)**（7–8 岁）  用位值规律做三位数运算（三年级上 多位数乘一位数的规律），未成概念
- **Extending Table Patterns**（7–8 岁）  二年级上 起有「用已背的口诀推没背的」，未成概念
- **Mathematical Precision**（8–9 岁）  分数小数词汇、角的名称、带单位，教材有要求，未成概念
- **Modelling with multiplication and fractions**（8–9 岁）  用乘法、面积、分数、单位换算建模，教材有情境，未成「建模」概念
- **Justifying mathematical reasoning (age 8+)**（8–9 岁）  「说说你的理由」「他错在哪」教材有，未成概念
- **Choosing mathematical tools**（8–9 岁）  心算、笔算、画图之间选择，教材隐含，未成概念
- **Connecting multiplication, fraction and decimal representations**（8–9 岁）  乘法—分数—小数三种表示的互译，教材分散在各单元，未成概念
- **Times tables (age 8+)**（8–9 岁）  口诀规律与等价分数的推广（三年级上 分数初步），未成概念
- **Using Mathematical Structure**（8–9 岁）  小数点移动的位值规律（四年级下）、分配律拆数（四年级下 运算律），教材有，未成概念
- **Precise Maths Vocabulary**（9–10 岁）  质数因数倍数、角的类型、多边形名称（五年级下），术语散落，未成概念
- **Understanding fractions (age 9+)**（9–10 岁）  多步论证与批评他人推理（五年级下 分数单元有「说说你的想法」），未成概念
- **Choosing representations strategically**（9–10 岁）  心算、笔算、量角器、计算器之间选择，教材不教计算器，其余隐含
- **Connecting multiplication, fraction, decimal and percentage representations**（9–10 岁）  分数—小数—百分数三种表示互译（五年级下、六年级上），教材在做，未成概念
- **Reasoning with Equivalences**（9–10 岁）  用等价关系做推理（通分、约分的根据是分数基本性质），教材有，未成概念
- **Understanding fractions (age 10+)**（10–11 岁）  表达式、坐标网格、表格之间的互译（六年级上），教材有，未成概念
- **Constructing mathematical arguments**（10–11 岁）  形式化的多步论证（六年级上 起有「为什么」追问），未成概念
- **Advanced Maths Vocabulary**（10–11 岁）  比、比例、代数式、体积、坐标的术语（六年级上、六年级下），未成概念
- **Choosing Maths Tools**（10–11 岁）  心算、笔算、代数式、计算器之间选择，教材不教计算器，其余隐含

### 无 2 条

- **Using a calculator well**（8–11 岁）人教版小学不教计算器，教材明确要求笔算与估算
- **Generalising with repeated reasoning**（10–11 岁）写第 n 项的代数规则，小学不教；六年级下 只到「探索规律」的具体推算

### 前置断层

两端都落在本域的硬前置边 40 条：真断层 0、半断层 4。

- **Modelling with multiplication and fractions**（形有）→ **Real-World Maths Modelling**（有）
- **Making Sense of Problems**（形有）→ **Guided Multi-Step Problem Solving**（有）
- **Using Mathematical Structure**（形有）→ **Fractions, Decimals & Percentages**（有）
- **Connecting maths to real life**（形有）→ **Working with money**（有）

---

## 测量（4–13 岁）：67 条，教材讲了 84%，概念化 61%

四态：**有** 41 / **形有** 15 / **学前有** 1 / **无** 10。教材覆盖度 =（有+形有）/ 67 = 84%；概念化率 = 有 / 67 = 61%。

6 岁前那 6 条单独记：有 1、形有 2、学前有 1、无 2。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 15 条

- **Measurable Attributes of Objects**（4–7 岁）  「长度、质量、容量都是可测量的属性」这层元认识，教材不单列，靠单元标题隐含｜【学前指南】科学·数学认知 目标2（4~5岁）：「能感知和区分物体的粗细、厚薄、轻重等量方面的特点，并能用相应的词语描述。」——课程里这层有出处，缺口只在我们的概念层。
- **Comparing Lengths & Heights**（4–6 岁）  一年级上 p5 开篇游戏只出现「我最高」一句，未成教学点，不足以补录成概念；我方最早的长度概念是 二年级上 认识厘米｜【学前指南】科学·数学认知 目标2（3~4岁）：「能感知和区分物体的大小、多少、高矮长短等量方面的特点，并能用相应的词表示。」——课程里这层有出处，缺口只在我们的概念层。
- **Choosing measurement units**（6–8 岁）→ g3a「建立 1 克、1 千克、1 …」  只有质量「选合适单位」成了概念；长度与容量的选单位没单列
- **Measuring length**（6–8 岁）→ g2a「认识长度单位厘米和米」  「三个物体比长短并排序」教材 一年级上 有，未成概念
- **Comparing and ordering measurements**（6–7 岁）→ g2a「会用厘米、米判断和估计物体大…」  长度有估计，质量与容量的比较排序没有对应概念
- **Comparing mass and capacity indirectly**（6–8 岁）→ g3a「会用已知质量的物品当标准去估…」  质量有「用已知质量物品估测」，容量的间接比较没有
- **Calculating with measurements**（7–10 岁）→ g3a「会进行长度单位之间的换算」  换算成了概念；「带单位的加减计算」没单列
- **Addition and subtraction word problems (lengths)**（7–9 岁）  长度情境的加减问题教材有，未作为测量概念单列（只在数的应用里）
- **Comparing lengths by measuring**（7–8 岁）  「量完再求长多少」没单列；一年级下 求相差是纯数的情境
- **Area and the distributive property**（8–10 岁）  分配律在 四年级下 运算律里有了，但「用拼摆讲面积分配」没连起来
- **Estimating, comparing and calculating measures and money**（8–11 岁）→ g3a「建立 1 克、1 千克、1 …」、g3a「会用已知质量的物品当标准去估…」  估测与选单位有；「估算—比较—计算」合成一条的层没单列
- **Finding start or finish times**（8–10 岁）→ g2b「会算一件事经过了多长时间（从…」  只有正向算经过时间；已知时长反推起止时刻未单列
- **Measurement word problems with fractions and decimals**（9–10 岁）  分数小数解决问题教材有，但没挂到测量情境上
- **Perimeter of Compound Shapes**（9–11 岁）  组合图形只做面积（五年级上），周长没做
- **Solving problems with measurement conversions**（10–12 岁）→ g3a「会进行长度单位之间的换算」  换算会，但「多步换算+计算」的合成问题没单列

### 学前有 1 条

教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。

- **Comparing Capacity**（4–7 岁）容量的直接比较，教材没有；容量到 五年级下 才以「容积」出现｜【学前指南】科学·数学认知 目标2（3~4岁）：「能感知和区分物体的大小、多少、高矮长短等量方面的特点……」——教材不编，学前有目标，不是我们的缺口。

### 无 10 条

- **Ordering Events in Time**（4–6 岁）按时间顺序排事件，教材不单列；二年级下 时间单元只做认钟与时长｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Time comparison words**（4–6 岁）快慢、先后这类时间比较词，教材不单列｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Measuring & Plotting Lengths**（7–8 岁）教材没有测量点图（line plot），测量数据走条形统计图
- **Roman-numeral clock faces**（7–8 岁）教材不教罗马数字钟面，不必补
- **Halves and quarters (age 8+)**（8–9 岁）「测量数据精确到半单位/四分之一单位」，教材不做
- **Length stays the same when moved or bent**（8–11 岁）长度守恒是发展心理学的点，教材不单列，不必补
- **Liquid volume stays the same during pouring**（8–11 岁）容量守恒同上，教材不单列
- **Measurement Line Plots**（9–10 岁）同 line plot，教材没有
- **Metric & Imperial Conversion**（9–11 岁）英制单位（英寸、英尺、品脱）教材不教，不必补
- **Volume with fraction lengths**（11–12 岁）分数边长的体积，教材没有

### 前置断层

两端都落在本域的硬前置边 60 条：真断层 2、半断层 4。

- 缺 **Ordering Events in Time** → 却教了 **Days, Weeks, Months & Years**
- 缺 **Time comparison words** → 却教了 **Comparing and ordering durations**
- **Calculating with measurements**（形有）→ **Reading between scale marks**（有）
- **Choosing measurement units**（形有）→ **Reading between scale marks**（有）
- **Measurable Attributes of Objects**（形有）→ **Measuring mass and weight (age 4+)**（有）
- **Comparing Lengths & Heights**（形有）→ **Measuring length and height (age 5+)**（有）

---

## 加减（4–13 岁）：43 条，教材讲了 93%，概念化 74%

四态：**有** 32 / **形有** 8 / **学前有** 0 / **无** 3。教材覆盖度 =（有+形有）/ 43 = 93%；概念化率 = 有 / 43 = 74%。

6 岁前那 7 条单独记：有 6、形有 1、学前有 0、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 8 条

- **Representing Addition and Subtraction**（4–6 岁）  一年级上 每道例题都先给情境图再列式，一年级上 u3 还有「能看图讲一件带数量的事」，但「用实物、图、心象表示加减」这层没成概念｜【学前指南】科学·数学认知 目标2（5~6岁）：「借助实际情境和操作（如合并或拿取）理解“加”和“减”的实际意义。」——课程里这层有出处，缺口只在我们的概念层。
- **Three-number word problems**（6–7 岁）  一年级下、二年级上 都有连加连减（三个数），概念层只抽到「用连减解决能装满几袋」（g1b-u4-g3），连加没成概念
- **Adding Three Small Numbers**（6–8 岁）  同 Three-number word problems：一年级上 u6 有「凑十」连加（3+7+2），结合律分组没成概念
- **Addition and subtraction strategies (age 7+)**（7–9 岁）  「说一说你是怎么算的」是人教版固定栏目，但「用位值和运算性质解释算法为什么对」没成概念。与数学思维域同一处洞
- **Mental addition and subtraction of 3-digit numbers**（7–9 岁）  二年级下 u4 有「整百、整千数加减法」（与位值域 izien3ZX51 同一节），概念层没抽。三位数加一位/整十的心算散在练习里
- **Adding numbers**（7–8 岁）  「四个两位数相加」属连加，概念层没抽（同 Three-number word problems）
- **Checking Answers by Rounding**（9–11 岁）  估算检验散在 二年级下、三年级上 的「估一估」里，但「用近似数回代检验答案」没成概念
- **Mental addition and subtraction (age 9+)**（9–10 岁）  大数心算（拆位、凑整）在人教版是练习层，没成概念

### 无 3 条

- **Numbers on a number line**（7–8 岁）人教版做加减不用数轴：用凑十、破十、竖式、计数器的算珠。数轴只用于认识数与负数
- **Fluent addition and subtraction (age 9+)**（9–12 岁）五位以上整数的加减竖式人教版不设单元：整数加减笔算止于「万以内」（二年级下 u5，四位）。四年级上 之后不再编整数加减，直接进小数加减（四年级下 u6）
- **Adding and Subtracting Integers**（11–13 岁）负数加减属初中（七年级有理数运算）。小学只到「认识负数、在数轴上表示、比较大小」

### 前置断层

两端都落在本域的硬前置边 56 条：真断层 1、半断层 1。

- 缺 **Fluent addition and subtraction (age 9+)** → 却教了 **Adding and subtracting (age 9+)**
- **Representing Addition and Subtraction**（形有）→ **Addition and subtraction word problems**（有）

---

## 代数（4–14 岁）：31 条，教材讲了 45%，概念化 23%

四态：**有** 7 / **形有** 7 / **学前有** 1 / **无** 16。教材覆盖度 =（有+形有）/ 31 = 45%；概念化率 = 有 / 31 = 23%。

只看小学段（年龄上界 ≤13）的 20 条：有 7 / 形有 4 / 学前有 1 / 无 8，覆盖 **55%**、概念化 **35%**；另外 11 条落在 14–15 岁（初中），本就不在小学教材范围。

6 岁前那 1 条单独记：有 0、形有 0、学前有 1、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 7 条

- **Describing growing number patterns**（6–9 岁）  六年级下 p81「用小棒摆六边形：6、6+5、6+5+5……」就是在描述等差递增并说规则，但概念层没有「等差模式」这条（g5a-u5-g3 只写「能从图形排列里找出规律」）
- **Coordinates in All Four Quadrants**（10–13 岁）  五年级上「确定位置」用数对（第一象限）表示座位，六年级上 u1 用方向和距离；四象限（含负坐标）是初中
- **Nth-Term Rules**（11–14 岁）  六年级下 p81 第 4 题「摆 n 个六边形需要几根小棒」就是第 n 项表达（6+5(n−1)），但教材不给「公差、零项、第 n 项」这套工具，概念层也没有
- **Generating Sequences**（11–14 岁）  同上一处：六年级下 p81 有「按这个规律摆 150 个需要几根」，但「项到项的规则 vs 位置到项的规则」不教
- **Solving Linear Equations**（11–14 岁）  2024 版取消 五年级上「简易方程」单元（五年级上 全册无「方程」二字），定义与解法只在 六年级下 总复习 p80-81 以复习栏目出现（已补录 c:sup-math-g6b-u7-s1）。按「复习页不抵新授单元」的既有口径保持形有
- **Collecting Like Terms**（11–13 岁）  六年级下 p81「x + 2/5x = 42」需要先合并，但「合并同类项」不教术语、不成方法
- **Expressions & Equations Vocabulary**（11–13 岁）  六年级下 p80 明问「方程与等式有什么区别和联系」「你能举例说明等式的性质吗」——但这是整理和复习栏目，不是新授单元（与扇形统计图、方程降格同一口径）。已按复习栏目补录 c:sup-math-g6b-u7-s1，state 保持形有

### 学前有 1 条

教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。

- **Finding the repeating unit**（4–7 岁）识别重复单元（ABAB 里的 AB）。2024 版 1–2 年级没有「找规律」单元（旧版 一年级下 有，已删），全册也没有重复模式的专门教学｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现事物简单的排列规律，并尝试创造新的排列规律。」——教材不编，学前有目标，不是我们的缺口。

### 无 16 条

- **Following number algorithms**（8–11 岁）流程图式的算法（含判断分支）人教版不教。五年级下 u10「找次品」有策略，但不是流程图
- **Number Pattern Relationships**（10–12 岁）两个模式对应项、组成有序数对画图，小学不教
- **Equations with Two Unknowns**（10–11 岁）两个未知数的方程（a+b=10 找数对）人教版小学不涉及
- **Systematic Listing**（10–12 岁）系统列举组合（搭配问题）旧版在 三年级上 数学广角，2024 版删除数学广角后不编
- **Designing number algorithms**（10–12 岁）设计含分支与循环的算法，人教版不教
- **Numbers on a number line**（11–14 岁）不等式与数轴上的解集属初中
- **Expanding Single Brackets**（11–13 岁）代数去括号（3(2x+5)=6x+15）小学不教。分配律只用于数值计算
- **Modelling with Expressions, Tables & Graphs**（11–13 岁）在文字、式子、表格、图象之间来回转，小学不教（六年级上 有正比例图象，但那是比例，不是代数建模）
- **Linear Function Graphs**（12–14 岁）一次函数 y=mx+c 与图象，初中内容
- **Plotting Linear Graphs**（12–14 岁）列表描点画一次函数图象，初中内容
- **Simple formulae**（12–14 岁）公式变形换主元（由 V=Sh 求 h 以外的主元），小学不教
- **Factorising Expressions**（12–13 岁）提公因式分解，初中内容
- **Real-Life & Distance-Time Graphs**（13–14 岁）路程—时间图、变化率图，初中内容。五年级下 折线统计图只做「看趋势」
- **Quadratic Graphs**（13–14 岁）二次函数图象，初中高段
- **Simultaneous Equations**（13–14 岁）二元一次方程组，初中内容
- **Expanding Double Brackets**（13–14 岁）两个二项式相乘，初中内容

### 前置断层

两端都落在本域的硬前置边 27 条：真断层 0、半断层 1。

- **Describing growing number patterns**（形有）→ **Linear number sequences**（有）

---

## 分数 · 小数 · 百分数（5–13 岁）：59 条，教材讲了 97%，概念化 90%

四态：**有** 53 / **形有** 4 / **学前有** 0 / **无** 2。教材覆盖度 =（有+形有）/ 59 = 97%；概念化率 = 有 / 59 = 90%。

### 形有 4 条

- **Decomposing a shape into more equal shares**（6–8 岁）  三年级上 有平均分成几份，但没有「把 1/4 再分成 1/8」这种再分割的讲法
- **Equivalent fractions on a number line**（7–10 岁）  同上；数轴上的等值分数没合起来讲
- **Area with Fractions**（10–11 岁）  六年级上 分数乘法有长方形面积情境，但「分数边长的面积」没单列为概念
- **Multiplication as scaling**（10–11 岁）  五年级上 有「乘数大于 1 / 小于 1，积与原数比」的规律（小数乘法），分数语境没单列

### 无 2 条

- **Four operations with positive and negative fractions & mixed numbers**（11–13 岁）正负数分数四则，初中内容；小学 六年级下 只到认识负数与数轴
- **Decimals and fractions (age 11+)**（11–13 岁）11–13 岁段落在初中（有理数）

### 前置断层

两端都落在本域的硬前置边 80 条：真断层 0、半断层 1。

- **Equivalent fractions on a number line**（形有）→ **Equivalent fractions (age 9+)**（有）

---

## 乘除（5–13 岁）：49 条，教材讲了 92%，概念化 82%

四态：**有** 40 / **形有** 5 / **学前有** 0 / **无** 4。教材覆盖度 =（有+形有）/ 49 = 92%；概念化率 = 有 / 49 = 82%。

### 形有 5 条

- **Arrays for multiplication**（5–8 岁）  二年级上 乘法单元用圆片、小棒排成方阵来数，但概念层没抽「阵列模型」（横×竖）这一件工具｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Patterns in Times Tables**（8–10 岁）  二年级上 口诀表有横竖对照找规律的活动，但概念层没有「用运算性质解释口诀表规律」。与数学思维域 Patterns 同源，此处不重复补
- **Shape patterns**（8–10 岁）  二年级下 有余数除法「按规律排列」的题（我方 g2b-u2-g3 含解这类题），但「给规则生成规律、描述规则外的特征」不编。与数学思维域 Patterns 同源
- **Square and cube numbers**（9–11 岁）  a³、a² 记号在 五年级下 体积公式、六年级上 圆面积里出现，但「平方数、立方数」作为数列概念不编
- **Odd and even number rules**（9–12 岁）  奇偶数定义在 五年级下 p9，但「奇+奇=偶」这类运算规律只在练习里推断，未成节

### 无 4 条

- **All times tables to 12×12**（8–10 岁）人教版口诀止于 9×9。12×12 是英美传统（十二进制残留），我国教材不编
- **Dividing by two-digit numbers**（10–12 岁）2024 版 四年级上 全册无除法计算单元（逐页核过，「除」只出现在 p49 积的变化规律）。旧版 四年级上 第六单元「除数是两位数的除法」被删。整数除法只到除数一位数（三年级下），之后直接进 五年级上 小数除法
- **Factor algorithms and spreadsheets**（10–11 岁）教材不教电子表格，也没有「带判断的逐步算法」这类表达。计算是手算 + 竖式
- **Sign Rules for Multiplication**（11–13 岁）负数 六年级上、六年级下 只到「认识、比较、在数轴上表示」，不做负数乘除。符号法则是初中

### 前置断层

两端都落在本域的硬前置边 65 条：真断层 5、半断层 2。

- 缺 **All times tables to 12×12** → 却教了 **Factors, multiples, and primes**
- 缺 **All times tables to 12×12** → 却教了 **Short division with remainders**
- 缺 **All times tables to 12×12** → 却教了 **Factor Pairs & Commutativity**
- 缺 **Dividing by two-digit numbers** → 却教了 **Division with Decimals**
- 缺 **Dividing by two-digit numbers** → 却教了 **Multi-step problems: choosing operations**
- **Arrays for multiplication**（形有）→ **What Multiplication Means**（有）
- **Square and cube numbers**（形有）→ **Problem solving with factors, multiples, squares, and cubes**（有）

---

## 数的表示与位值（5–14 岁）：47 条，教材讲了 85%，概念化 74%

四态：**有** 35 / **形有** 5 / **学前有** 0 / **无** 7。教材覆盖度 =（有+形有）/ 47 = 85%；概念化率 = 有 / 47 = 74%。

只看小学段（年龄上界 ≤13）的 43 条：有 35 / 形有 5 / 学前有 0 / 无 3，覆盖 **93%**、概念化 **81%**；另外 4 条落在 14–15 岁（初中），本就不在小学教材范围。

### 形有 5 条

- **Representing numbers to 120**（6–9 岁）  一年级下 100 以内数的认识有数线图（直尺、数轴），但「把数放到数轴上、用不同表征表示同一个数」没成概念。概念层只有「会按顺序排一排」
- **Representing numbers to 1000**（7–9 岁）  同上：二年级下 有数线图与算盘，但「多种表征同一个数」没成概念
- **10 or 100 More or Less**（7–9 岁）  二年级下 u4 有「整百、整千数加减法」一节，但概念层 math-g2b-u4 只抽了计数单位、读写、算盘、比大小四条，这一节没进图
- **1000 More or Less**（8–9 岁）  同 mt_izien3ZX51：二年级下 u4「整百、整千数加减法」教材有，概念层漏抽
- **Counting forwards and backwards (age 9+)**（9–10 岁）  四年级上 讲大数时有一千一千、一万一万地数（数位顺序表填空），但「按 10 的幂跳数」没成概念

### 无 7 条

- **Renaming two-digit numbers**（6–9 岁）人教版只做标准分解（34 就是 3 个十和 4 个一），不做「34 = 2 个十 14 个一」这类非标准换名。后者是 base-ten blocks 体系特有练法，我国用计数器与算盘代替
- **Roman numerals to 1000**（8–10 岁）人教版小学不教罗马数字。2022 课标把「数学文化」放在阅读材料里，不作为计算内容
- **Square and cube numbers**（11–14 岁）整数幂与方根属初中。小学见到 a²、a³ 只作面积体积公式的记号，不当数运算
- **Absolute value as distance**（11–12 岁）绝对值是初中（七年级有理数）。小学只到「在数轴上表示」，不讲距离形式的绝对值
- **Estimating by rounding**（12–14 岁）用舍入估算并写出误差区间（a < x ≤ b）属初中。小学估算只到「够不够」
- **Powers of Ten Notation**（12–14 岁）科学计数法 A×10ⁿ 是初中内容。小学 四年级上 只有「整万整亿改写成用万、亿作单位」
- **Number Sets & Infinity**（13–14 岁）数集与无穷是初中高段。小学不涉及

### 前置断层

两端都落在本域的硬前置边 61 条：真断层 0、半断层 1。

- **Representing numbers to 1000**（形有）→ **Numbers to 10,000**（有）

---

## 数据与统计（5–14 岁）：44 条，教材讲了 48%，概念化 27%

四态：**有** 12 / **形有** 9 / **学前有** 0 / **无** 23。教材覆盖度 =（有+形有）/ 44 = 48%；概念化率 = 有 / 44 = 27%。

只看小学段（年龄上界 ≤13）的 40 条：有 12 / 形有 9 / 学前有 0 / 无 19，覆盖 **52%**、概念化 **30%**；另外 4 条落在 14–15 岁（初中），本就不在小学教材范围。

### 形有 9 条

- **Pictograms and tally charts**（5–7 岁）  正字计数与统计表教材都有（三年级下 p66「1个『正』字有（ ）画，代表（ ）人」），已补录 c:sup-math-g3b-u5-s1；但象形图（pictogram，一格一图）人教版不用，仍判形有｜【学前指南】科学·数学认知 目标2（5~6岁）：「能用简单的记录表、统计图等表示简单的数量关系。」——课程里这层有出处，缺口只在我们的概念层。
- **Data Display Vocabulary**（6–8 岁）  数据、记录、统计表、类别这些词教材都在用，但「统计词汇」作为一层概念没抽
- **Comparing results from two groups**（6–8 岁）  三年级下 p72 有男女生两组对比、p67 复式表内比较，但「先预测另一组是否相同，再去收集验证」这个动作教材不做
- **Choosing displays for a purpose**（7–9 岁）  五年级下 p105「条形统计图便于了解数据的大小及差异，折线统计图便于了解变化趋势」正是这条，但这是总复习里的一句对比，没在概念层成条
- **Statistical Analysis Vocabulary**（9–11 岁）  11 条统计概念里只有「平均数」成条；频数、极差教材在用但没成术语概念；众数、中位数我方不教
- **Pie charts**（10–13 岁）  2024 版没有扇形统计图单元（全 12 册搜「扇形统计图」只有 六年级下 p95 一句）。但 六年级下 p96 出现「男生 55% 女生 45%」的占比扇形图并被要求读图——扇形图从「必学单元」降为「总复习里的一张图」。p95 那句「还学过……扇形统计图」是文本沿用旧版（旧版 六年级上 第七单元）
- **Planning a statistical investigation**（10–12 岁）  同 kxeuXm6EyC：三年级下、六年级下 都有完整统计活动（六年级下 p95「设计一张调查表」），但「规划一次统计」没成概念
- **What was measured, and how**（11–13 岁）  三年级下 p65「班里每名同学都要参加，每人只能选一个」就是在交代测量口径，但「先说清 n、测什么、怎么测」没成概念
- **Statistical questions**（11–13 岁）  三年级下 p65「有几个备选地点，如何选择」本身就是一个统计问题（答案要靠收集数据），但「统计问题与非统计问题的区别」教材不讲

### 无 23 条

- **Finding the mode**（7–10 岁）众数在 2022 课标修订版里被删除（旧版 五年级下 有「众数」一节）。逐页核 五年级下 全册无「众数」
- **Finding the median**（9–11 岁）中位数同样在 2022 课标修订版里被删除。核 五年级下 全册无「中位数」
- **Stem-and-leaf plots**（9–10 岁）茎叶图人教版小学不教，初中也不作重点。我国统计图教学集中在条形、折线、（旧版）扇形三种
- **Comparing displays and distributions**（9–11 岁）「描述分布的形状与变异」不进小学。小学只到「哪种图看着方便」
- **Stacked-bar graphs**（10–13 岁）堆积条形图人教版不教。复式条形是并列，不是堆叠
- **Line plots with fractions**（10–11 岁）点图（line plot）人教版不用，测量数据走条形统计图
- **Validating and describing categorical data**（10–11 岁）教材不教用电子表格/软件做统计。全部手绘
- **Average distance from the mean**（11–12 岁）平均绝对偏差（MAD）属初中统计
- **Writing a data summary**（11–12 岁）写一份完整的数据摘要（n、测什么、怎么测、中心、离散）属初中
- **Describing distributions**（11–13 岁）用中心、离散、形状描述分布，初中内容
- **Box plots**（11–14 岁）箱线图小学不教，初中也不在核心
- **Quartiles and interquartile range**（11–14 岁）四分位数与四分位距属初中统计
- **Histograms**（11–13 岁）直方图（等宽分组、条形相接）初中内容。小学的分组数据仍用统计表（三年级下 p69 跳绳等级）
- **Comparing data sets digitally**（11–12 岁）用软件做对比图，教材不涉及
- **Averages and range**（11–13 岁）我方只有平均数（四年级下），不进入「用集中量 + 离散量描述分布」。极差在小学不单列
- **Dot plots**（11–12 岁）点图不教
- **Critiquing statistics in the media**（11–13 岁）批判媒体统计（截断纵轴、夸大图形）人教版不编
- **Populations, samples and fair sampling**（11–13 岁）总体、样本、随机抽样属初中
- **Comparing two populations**（12–13 岁）用随机样本比较两个总体，初中内容
- **How samples vary**（12–14 岁）抽样变异性属初中
- **How far apart two groups are**（12–13 岁）两组分布差距的两种读法（视觉重叠与量差），初中
- **Estimating from a sample**（12–13 岁）用样本估计总体（比例、总数、均值）属初中
- **Scatter Graphs & Correlation**（13–14 岁）散点图与相关性属初中高段

### 前置断层

两端都落在本域的硬前置边 56 条：真断层 0、半断层 6。

- **Pictograms and tally charts**（形有）→ **Collecting data for a question**（有）
- **Pictograms and tally charts**（形有）→ **Carrying out a statistical investigation**（有）
- **Pictograms and tally charts**（形有）→ **Scaled picture and bar graphs**（有）
- **Data Display Vocabulary**（形有）→ **Bar graphs**（有）
- **Data Display Vocabulary**（形有）→ **Line graphs**（有）
- **Data Display Vocabulary**（形有）→ **Scaled picture and bar graphs**（有）

---

## 概率（6–14 岁）：14 条，教材讲了 36%，概念化 14%

四态：**有** 2 / **形有** 3 / **学前有** 0 / **无** 9。教材覆盖度 =（有+形有）/ 14 = 36%；概念化率 = 有 / 14 = 14%。

只看小学段（年龄上界 ≤13）的 12 条：有 2 / 形有 3 / 学前有 0 / 无 7，覆盖 **42%**、概念化 **17%**；另外 2 条落在 14–15 岁（初中），本就不在小学教材范围。

### 形有 3 条

- **Simple Chance Experiments**（8–10 岁）  五年级上 p100-102 有三次成形实验：全班每人掷一次硬币并统计、盒中摸棋子每次放回摇匀重复 20 次、8 个小组汇总（红 123 次 / 黄 37 次）并「打开盒子验证判断」。教材有形，概念层只有「知道可能性有大小」「会用数量多少判断」，做实验、记录、汇总这三步一条没抽
- **Equally Likely Outcomes**（8–11 岁）  五年级上 p98-99 出现「通过掷硬币确定谁开球比较公平」——「公平」就是等可能，但「等可能」这个词和判断方法（每个结果机会一样 / 转盘扇面一样大）没有成概念。p103 反倒全是不等可能的转盘与卡片
- **Experimental probability**（10–13 岁）  五年级上 p102「摸出红球的次数比黄球多得多，我推测盒子里红球多」——这是相对频率当概率估计的雏形，且 p102 还追问「小亮认为黄多是因为摸到黄多，他的判断正确吗」。教材有形，概念层没有「频率」「用频率估计概率」这条

### 无 9 条

- **Probability as a Fraction**（9–11 岁）五年级上 整个可能性单元没有出现一个分数表示概率。人教版把「用分数表示概率」放到初中（九年级概率初步）
- **Independent and dependent events**（9–13 岁）教材有「每次摸出后放回去摇匀」这个操作（保证前后独立），但从不讲独立与相依，也不做「有放回 / 无放回」的对比
- **Complementary events**（10–13 岁）互斥事件概率和为 1、P(非A)=1−P(A)，小学不教
- **Calculating Simple Probability**（10–13 岁）P = 有利结果数 ÷ 全部结果数，小学不教（连分数表示概率都不出现）
- **The 0-to-1 Probability Scale**（10–12 岁）概率的 0 到 1 刻度、把事件放到刻度上，小学不教。五年级上 只用语言三档，不量化
- **Simulating chance events**（12–13 岁）设计模拟（随机数表、软件随机数）估计复合事件概率，小学不教
- **Tree diagrams**（12–14 岁）树图、样本空间枚举、理论概率计算，初中内容
- **Sets & Venn Diagrams**（12–14 岁）集合、交集并集、韦恩图，小学不教
- **Probability models**（12–13 岁）建立概率模型（全部结果的概率列表，和为 1），初中内容

### 前置断层

两端都落在本域的硬前置边 20 条：真断层 0、半断层 0。


---

## 比与比例（9–14 岁）：18 条，教材讲了 89%，概念化 61%

四态：**有** 11 / **形有** 5 / **学前有** 0 / **无** 2。教材覆盖度 =（有+形有）/ 18 = 89%；概念化率 = 有 / 18 = 61%。

只看小学段（年龄上界 ≤13）的 15 条：有 8 / 形有 5 / 学前有 0 / 无 2，覆盖 **87%**、概念化 **53%**；另外 3 条落在 14–15 岁（初中），本就不在小学教材范围。

### 形有 5 条

- **Percentages (age 9+)**（9–11 岁）  百分数意义 六年级上 u7 成条、比例 六年级下 成条；但「部分-部分 / 部分-整体」这组区分、以及「比」本身的意义，全 12 册无新授，只在 六年级下 p83-84 整理和复习以填表形式要求回忆（已补录 c:sup-math-g6b-u7-s2）
- **Ratio Tables and Double Number Lines**（10–13 岁）  正比例 p44-45 就是用表格与图象表示对应关系（含「小明买的米数是小丽的 2 倍，花的钱是几倍」），表格有了；双数轴（double number line）人教版不用
- **Ratio Notation**（11–13 岁）  比号记法 a:b 全程在用（比例尺 1:5000000、模型 1:10），p52 要求「一般把比例尺写成前项或后项是 1」（化简比的应用）。但比的定义、前项后项、最简单的整数比：全 12 册无新授，只到 六年级下 p83-84 整理和复习以「填表回忆」形式出现（已补录 c:sup-math-g6b-u7-s2）
- **Proportional Reasoning Vocabulary**（11–13 岁）  比例、正比例、反比例、比例尺这些词 六年级下 都有并成条（g6b-u5-g1/g2/g3）；rate、unit rate、scale factor、part-to-part 这一组没有对应词，也没有「比」与「比值的区别」
- **Area from scale drawings**（12–13 岁）  六年级下 p61 练习第 2 题问「观察三角形 A 和 B，它们的面积有什么变化？面积与边长是按相同的比变化的吗」——问题在，但教材不给「面积因子 = 长度比的平方」这个结论，也不成节

### 无 2 条

- **Bar Models for Ratios**（9–12 岁）条形模型 / 线段图表示比与部分-整体。人教版不用这套表征：比例关系用「表格 + 图象」（六年级下 p44-45），线段图只用于分数应用题
- **Dividing Quantities by Ratio**（11–13 岁）★ 2024 版把 六年级上「比」整单元删掉了（六年级上 目录：确定位置 / 分数乘法 / 分数除法 / 生活中的负数 / 圆 / 体育中的数学 / 百分数 / 水是生命之源 / 复习与关联）。按比分配原本是旧版 六年级上 u4「比的应用」唯一的落点，随之消失。六年级下 p59-60「用比例解决问题」是正比例、反比例解法，不是把总量按比拆份。全 六年级下 搜「分配」只在整理和复习 p76 出现一次

### 前置断层

两端都落在本域的硬前置边 30 条：真断层 3、半断层 10。

- 缺 **Bar Models for Ratios** → 却教了 **Unequal Sharing with Fractions**
- 缺 **Bar Models for Ratios** → 却教了 **Ratio Problems**
- 缺 **Dividing Quantities by Ratio** → 却教了 **Proportion**
- **Proportional Reasoning Vocabulary**（形有）→ **Scale drawings and maps**（有）
- **Proportional Reasoning Vocabulary**（形有）→ **Proportion**（有）
- **Proportional Reasoning Vocabulary**（形有）→ **Compound Units**（有）
- **Percentages (age 9+)**（形有）→ **Scale and similar shapes**（有）
- **Percentages (age 9+)**（形有）→ **Unequal Sharing with Fractions**（有）
- **Percentages (age 9+)**（形有）→ **Ratio Problems**（有）
- **Percentages (age 9+)**（形有）→ **Calculating Percentages**（有）
- **Ratio Tables and Double Number Lines**（形有）→ **Proportion**（有）
- **Ratio Notation**（形有）→ **Scale drawings and maps**（有）
- **Ratio Notation**（形有）→ **Proportion**（有）

