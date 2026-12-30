# Marble 数学 × 我方：概念覆盖（第二层，逐域）

> 基准面：Marble `data/topics.json` 里 Mathematics 某 domain 的**全部条目**，不按年龄切。判定表 `data/derived/marble_coverage.json`（唯一权威源，脚本只读不算）；生成脚本 `scripts/build_marble_coverage.py`。

## 总览

表按 <code>docs/math-taxonomy.md</code> 的树排：块 → 分支 → 子分支 → 域。**带行（加粗）只做小计**：条数直接加，两个百分比按条数重新算，不是百分比平均；判定的单位仍是域。同一子分支内的域按**起始年龄**排（小的在前），同龄按跨度、再按条数——这条顺序不是 Marble 给的，是这里定的：它读起来等于「孩子几岁会撞上这一块」。

| 域（按三层树排） | 年龄 | 基准条数 | 其中小学段 | 有 | 形有 | 学前有 | 无 | 池内覆盖 | 池内概念化 | 小学段覆盖 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **一、数学基础与逻辑 · Foundations & Logic** | — | **50** | **50** | **12** | **36** | **0** | **2** | **96%** | **24%** | **96%** |
| **数学思维与推理** | — | **50** | **50** | **12** | **36** | **0** | **2** | **96%** | **24%** | **96%** |
| 数学思维 · Mathematical Thinking | 4–12 岁 | 50 | 50 | 12 | 36 | 0 | 2 | 96% | 24% | 96% |
| **二、纯数学 · Pure Mathematics** | — | **406** | **378** | **317** | **52** | **4** | **33** | **91%** | **78%** | **90%** |
| **代数学** | — | **265** | **247** | **209** | **36** | **1** | **19** | **92%** | **79%** | **92%** |
| **算术** | — | **234** | **227** | **187** | **33** | **0** | **14** | **94%** | **80%** | **94%** |
| 数数与基数 · Counting & Cardinality | 4–9 岁 | 18 | 18 | 9 | 6 | 0 | 3 | 83% | 50% | 83% |
| 数的表示与位值 · Number Representation & Place Value | 5–14 岁 | 47 | 43 | 39 | 5 | 0 | 3 | 94% | 83% | 95% |
| 加减 · Addition & Subtraction | 4–13 岁 | 43 | 43 | 33 | 9 | 0 | 1 | 98% | 77% | 98% |
| 乘除 · Multiplication & Division | 5–13 岁 | 49 | 49 | 41 | 5 | 0 | 3 | 94% | 84% | 94% |
| 分数 · 小数 · 百分数 · Fractions | 5–13 岁 | 59 | 59 | 53 | 4 | 0 | 2 | 97% | 90% | 97% |
| 比与比例 · Ratio & Proportion | 9–14 岁 | 18 | 15 | 12 | 4 | 0 | 2 | 89% | 67% | 87% |
| **初等代数** | — | **31** | **20** | **22** | **3** | **1** | **5** | **81%** | **71%** | **70%** |
| 代数 · Algebra | 4–14 岁 | 31 | 20 | 22 | 3 | 1 | 5 | 81% | 71% | 70% |
| **几何学与拓扑学** | — | **141** | **131** | **108** | **16** | **3** | **14** | **88%** | **77%** | **87%** |
| **几何** | — | **141** | **131** | **108** | **16** | **3** | **14** | **88%** | **77%** | **87%** |
| 几何 · Geometry | 3–15 岁 | 74 | 64 | 62 | 6 | 2 | 4 | 92% | 84% | 91% |
| 测量 · Measurement | 4–13 岁 | 67 | 67 | 46 | 10 | 1 | 10 | 84% | 69% | 84% |
| **三、应用数学与交叉学科 · Applied & Interdisciplinary** | — | **58** | **52** | **35** | **11** | **0** | **12** | **79%** | **60%** | **79%** |
| **概率论** | — | **14** | **12** | **8** | **2** | **0** | **4** | **71%** | **57%** | **75%** |
| 概率 · Probability | 6–14 岁 | 14 | 12 | 8 | 2 | 0 | 4 | 71% | 57% | 75% |
| **数理统计** | — | **44** | **40** | **27** | **9** | **0** | **8** | **82%** | **61%** | **80%** |
| 数据与统计 · Data & Statistics | 5–14 岁 | 44 | 40 | 27 | 9 | 0 | 8 | 82% | 61% | 80% |

### ②G9＋③ 段 169 条按子分支（D-763）

页面上不再单独开一带：这 169 条按<br>我方的节 / 概念族归到 12 个子分支，和基础池条目同节并列。数论那格 Marble 侧本来就没有条目，组合数学只有 3 条、微分方程 6 条，全在 ②G9＋③ 段才出现。

三段按 6＋3＋3 切，条目**按起点归段**：① PreK–G6（3–11 岁）② G7–G9（12–14 岁）③ G10–G12 / AP（15–18 岁）。页面② 融合显示（基础池 34 ＋ 自建 22 ＝ 56）、③ 只写 G10–G12 / AP，不点「自建」；账仍是 480 ＋ 56 ＋ 147 ＝ 683，底账 480 ＋ 34 ＋ 22 ＋ 147 ＝ 683。

**百分比的分母**（页面是一张 7 列表：格子里印 `(分子/分母)`，鼠标悬停还会给出这一格的算式与含义）：列序照算式走——① PreK–G6 · ② G7–G9 · ③ G10–G12 / AP 三段条数，接着是这一行判出来的四态（条数正好是 ①＋②＋③），最后是拿四态算出来的「覆盖 / 概念化」。两者的分母都是**整行**＝这一子分支 PreK–AP 的全部条目（全表 **683** 条），和条数同一个口径，不是只算池内 514 条。原先单列的「14–18 岁段覆盖」已撤（它是 ②③ 的重算，多数行与整行覆盖同值），那一段的读数改挂在「覆盖」「四态」的悬停气泡末行（分母 169 条，另一把尺子，别和整行覆盖比大小）。本文件上面那张逐域表仍是**池内口径**（分母 ＝ 该 Marble 域的 PreK–G9 条目，全表 514 条）——域表和子分支行的分母不同，两个数不要横着比。

**两张账本放在同一处，用两个视图 tab 切换**：页面的主表区一个标题「两张对照账本」，下面两个 tab——「按子分支（math-taxonomy 的树）」摆 7 列整行表，「按 Marble 域（域没丢，只是进了节）」摆 12 行域级反查表。域表不再是页尾附注：它是同一批数据的另一个切法，所以两项并排，但**分母不同**——域表的分母是本域 3–15 岁条（池内 514 条这一层），列头因此写「域内覆盖 / 域内概念化」，鼠标悬停会说明扩展层 169 条按子分支落、不按域落。页尾只留基准与判定表出处。

| 子分支 | ① PreK–G6 | ② G7–G9 | ③ G10–G12 / AP | 整行 | 覆盖 | 概念化 | 有·形有·已编·无 | 只挂大学预科锚 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 数学思维与推理 | 50 | 1 | 1 | 52 | 96%（50/52） | 27%（14/52） | 14 · 36 · 0 · 2 | 1 |
| 算术 | 227 | 7 | 4 | 238 | 94%（223/238） | 79%（189/238） | 189 · 34 · 1 · 14 | 0 |
| 数论 | 0 | 0 | 0 | 0 | — | — | 0 · 0 · 0 · 0 | 0 |
| 初等代数 | 23 | 21 | 26 | 70 | 79%（55/70） | 66%（46/70） | 46 · 9 · 7 · 8 | 8 |
| 线性代数 | 0 | 0 | 13 | 13 | 54%（7/13） | 54%（7/13） | 7 · 0 · 0 · 6 | 8 |
| 几何 | 131 | 14 | 26 | 171 | 87%（148/171） | 74%（127/171） | 127 · 21 · 5 · 18 | 9 |
| 解析几何 | 0 | 0 | 12 | 12 | 50%（6/12） | 50%（6/12） | 6 · 0 · 0 · 6 | 6 |
| 微积分 | 0 | 1 | 47 | 48 | 35%（17/48） | 21%（10/48） | 10 · 7 · 0 · 31 | 46 |
| 微分方程 | 0 | 0 | 6 | 6 | 0%（0/6） | 0%（0/6） | 0 · 0 · 0 · 6 | 6 |
| 组合数学 | 0 | 0 | 3 | 3 | 100%（3/3） | 100%（3/3） | 3 · 0 · 0 · 0 | 2 |
| 概率论 | 10 | 5 | 5 | 20 | 80%（16/20） | 70%（14/20） | 14 · 2 · 0 · 4 | 0 |
| 数理统计 | 39 | 7 | 4 | 50 | 84%（42/50） | 66%（33/50） | 33 · 9 · 0 · 8 | 0 |

四态：**有**＝我方有概念；**形有**＝教材有内容、概念层空（我们自己的洞）；**学前有**＝教材不编，但《3—6岁儿童学习与发展指南》数学认知里有这条目标（不是缺口）；**无**＝教材和指南都不列。`学前有`只可能出现在 6 岁前的条目上——指南只覆盖 3–6 岁。

比的是什么池子（这句比百分比重要）：我方基数 **688 条**＝教材概念 639（一至六年级 225 · 七至九年级 414）+ 活动页补录 49；判定表实际引用到 **283 条**（小学 200 · 七至九年级 83）。剩下 405 条没被引用不是漏判——本层是从 Marble 的条目出发问「我方有没有」，Marble 没有对应提问的概念，天然不会出现在这张表里。

「小学段」＝年龄上界 ≤13 的条目。这一列留着的唯一用途是跟第一层同尺（第一层只比小学 12 册那六年）。本层的判定表已经含七至九年级六册——几何、代数、数据与统计、概率、比与比例这几个深到 14–15 岁的域，全量口径是拿人教版一至九年级整条线在比，不是「七至九年级不在范围」式的免责。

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

## 数学思维（4–12 岁）：50 条，教材讲了 96%，概念化 24%

<code>一、数学基础与逻辑 › 数学思维与推理</code>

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

## 数数与基数（4–9 岁）：18 条，教材讲了 83%，概念化 50%

<code>二、纯数学 › 代数学 › 算术</code>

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

## 数的表示与位值（5–14 岁）：47 条，教材讲了 94%，概念化 83%

<code>二、纯数学 › 代数学 › 算术</code>

四态：**有** 39 / **形有** 5 / **学前有** 0 / **无** 3。教材覆盖度 =（有+形有）/ 47 = 94%；概念化率 = 有 / 47 = 83%。

只看小学段（年龄上界 ≤13）的 43 条：有 36 / 形有 5 / 学前有 0 / 无 2，覆盖 **95%**、概念化 **84%**；另外 4 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

### 形有 5 条

- **Representing numbers to 120**（6–9 岁）  一年级下 100 以内数的认识有数线图（直尺、数轴），但「把数放到数轴上、用不同表征表示同一个数」没成概念。概念层只有「会按顺序排一排」
- **Representing numbers to 1000**（7–9 岁）  同上：二年级下 有数线图与算盘，但「多种表征同一个数」没成概念
- **10 or 100 More or Less**（7–9 岁）  二年级下 u4 有「整百、整千数加减法」一节，但概念层 math-g2b-u4 只抽了计数单位、读写、算盘、比大小四条，这一节没进图
- **1000 More or Less**（8–9 岁）  同 mt_izien3ZX51：二年级下 u4「整百、整千数加减法」教材有，概念层漏抽
- **Counting forwards and backwards (age 9+)**（9–10 岁）  四年级上 讲大数时有一千一千、一万一万地数（数位顺序表填空），但「按 10 的幂跳数」没成概念

### 无 3 条

- **Renaming two-digit numbers**（6–9 岁）人教版只做标准分解（34 就是 3 个十和 4 个一），不做「34 = 2 个十 14 个一」这类非标准换名。后者是 base-ten blocks 体系特有练法，我国用计数器与算盘代替
- **Roman numerals to 1000**（8–10 岁）人教版小学不教罗马数字。2022 课标把「数学文化」放在阅读材料里，不作为计算内容
- **Estimating by rounding**（12–14 岁）用舍入估算并写出误差区间（a < x ≤ b）属七至九年级。小学估算只到「够不够」

### 前置断层

两端都落在本域的硬前置边 61 条：真断层 0、半断层 1。

- **Representing numbers to 1000**（形有）→ **Numbers to 10,000**（有）

---

## 加减（4–13 岁）：43 条，教材讲了 98%，概念化 77%

<code>二、纯数学 › 代数学 › 算术</code>

四态：**有** 33 / **形有** 9 / **学前有** 0 / **无** 1。教材覆盖度 =（有+形有）/ 43 = 98%；概念化率 = 有 / 43 = 77%。

6 岁前那 7 条单独记：有 6、形有 1、学前有 0、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 9 条

- **Representing Addition and Subtraction**（4–6 岁）  一年级上 每道例题都先给情境图再列式，一年级上 u3 还有「能看图讲一件带数量的事」，但「用实物、图、心象表示加减」这层没成概念｜【学前指南】科学·数学认知 目标2（5~6岁）：「借助实际情境和操作（如合并或拿取）理解“加”和“减”的实际意义。」——课程里这层有出处，缺口只在我们的概念层。
- **Three-number word problems**（6–7 岁）  一年级下、二年级上 都有连加连减（三个数），概念层只抽到「用连减解决能装满几袋」（g1b-u4-g3），连加没成概念
- **Adding Three Small Numbers**（6–8 岁）  同 Three-number word problems：一年级上 u6 有「凑十」连加（3+7+2），结合律分组没成概念
- **Addition and subtraction strategies (age 7+)**（7–9 岁）  「说一说你是怎么算的」是人教版固定栏目，但「用位值和运算性质解释算法为什么对」没成概念。与数学思维域同一处洞
- **Mental addition and subtraction of 3-digit numbers**（7–9 岁）  二年级下 u4 有「整百、整千数加减法」（与位值域 izien3ZX51 同一节），概念层没抽。三位数加一位/整十的心算散在练习里
- **Adding numbers**（7–8 岁）  「四个两位数相加」属连加，概念层没抽（同 Three-number word problems）
- **Fluent addition and subtraction (age 9+)**（9–12 岁）  多位整数竖式加减是小学内容（三上已编），Marble 把它切到 12 岁，属切片口径差
- **Checking Answers by Rounding**（9–11 岁）  估算检验散在 二年级下、三年级上 的「估一估」里，但「用近似数回代检验答案」没成概念
- **Mental addition and subtraction (age 9+)**（9–10 岁）  大数心算（拆位、凑整）在人教版是练习层，没成概念

### 无 1 条

- **Numbers on a number line**（7–8 岁）人教版做加减不用数轴：用凑十、破十、竖式、计数器的算珠。数轴只用于认识数与负数

### 前置断层

两端都落在本域的硬前置边 56 条：真断层 0、半断层 2。

- **Representing Addition and Subtraction**（形有）→ **Addition and subtraction word problems**（有）
- **Fluent addition and subtraction (age 9+)**（形有）→ **Adding and subtracting (age 9+)**（有）

---

## 乘除（5–13 岁）：49 条，教材讲了 94%，概念化 84%

<code>二、纯数学 › 代数学 › 算术</code>

四态：**有** 41 / **形有** 5 / **学前有** 0 / **无** 3。教材覆盖度 =（有+形有）/ 49 = 94%；概念化率 = 有 / 49 = 84%。

### 形有 5 条

- **Arrays for multiplication**（5–8 岁）  二年级上 乘法单元用圆片、小棒排成方阵来数，但概念层没抽「阵列模型」（横×竖）这一件工具｜【两边都无】《3—6岁儿童学习与发展指南》数学认知三目标里也没有这一条——不算缺口，是两边都不单列。
- **Patterns in Times Tables**（8–10 岁）  二年级上 口诀表有横竖对照找规律的活动，但概念层没有「用运算性质解释口诀表规律」。与数学思维域 Patterns 同源，此处不重复补
- **Shape patterns**（8–10 岁）  二年级下 有余数除法「按规律排列」的题（我方 g2b-u2-g3 含解这类题），但「给规则生成规律、描述规则外的特征」不编。与数学思维域 Patterns 同源
- **Square and cube numbers**（9–11 岁）  a³、a² 记号在 五年级下 体积公式、六年级上 圆面积里出现，但「平方数、立方数」作为数列概念不编
- **Odd and even number rules**（9–12 岁）  奇偶数定义在 五年级下 p9，但「奇+奇=偶」这类运算规律只在练习里推断，未成节

### 无 3 条

- **All times tables to 12×12**（8–10 岁）人教版口诀止于 9×9。12×12 是英美传统（十二进制残留），我国教材不编
- **Dividing by two-digit numbers**（10–12 岁）2024 版 四年级上 全册无除法计算单元（逐页核过，「除」只出现在 p49 积的变化规律）。旧版 四年级上 第六单元「除数是两位数的除法」被删。整数除法只到除数一位数（三年级下），之后直接进 五年级上 小数除法
- **Factor algorithms and spreadsheets**（10–11 岁）教材不教电子表格，也没有「带判断的逐步算法」这类表达。计算是手算 + 竖式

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

## 分数 · 小数 · 百分数（5–13 岁）：59 条，教材讲了 97%，概念化 90%

<code>二、纯数学 › 代数学 › 算术</code>

四态：**有** 53 / **形有** 4 / **学前有** 0 / **无** 2。教材覆盖度 =（有+形有）/ 59 = 97%；概念化率 = 有 / 59 = 90%。

### 形有 4 条

- **Decomposing a shape into more equal shares**（6–8 岁）  三年级上 有平均分成几份，但没有「把 1/4 再分成 1/8」这种再分割的讲法
- **Equivalent fractions on a number line**（7–10 岁）  同上；数轴上的等值分数没合起来讲
- **Area with Fractions**（10–11 岁）  六年级上 分数乘法有长方形面积情境，但「分数边长的面积」没单列为概念
- **Multiplication as scaling**（10–11 岁）  五年级上 有「乘数大于 1 / 小于 1，积与原数比」的规律（小数乘法），分数语境没单列

### 无 2 条

- **Four operations with positive and negative fractions & mixed numbers**（11–13 岁）正负数分数四则，七至九年级内容；小学 六年级下 只到认识负数与数轴
- **Decimals and fractions (age 11+)**（11–13 岁）11–13 岁段落在七至九年级（有理数）

### 前置断层

两端都落在本域的硬前置边 80 条：真断层 0、半断层 1。

- **Equivalent fractions on a number line**（形有）→ **Equivalent fractions (age 9+)**（有）

---

## 比与比例（9–14 岁）：18 条，教材讲了 89%，概念化 67%

<code>二、纯数学 › 代数学 › 算术</code>

四态：**有** 12 / **形有** 4 / **学前有** 0 / **无** 2。教材覆盖度 =（有+形有）/ 18 = 89%；概念化率 = 有 / 18 = 67%。

只看小学段（年龄上界 ≤13）的 15 条：有 9 / 形有 4 / 学前有 0 / 无 2，覆盖 **87%**、概念化 **60%**；另外 3 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

### 形有 4 条

- **Percentages (age 9+)**（9–11 岁）  百分数意义 六年级上 u7 成条、比例 六年级下 成条；但「部分-部分 / 部分-整体」这组区分、以及「比」本身的意义，全 12 册无新授，只在 六年级下 p83-84 整理和复习以填表形式要求回忆（已补录 c:sup-math-g6b-u7-s2）
- **Ratio Tables and Double Number Lines**（10–13 岁）  正比例 p44-45 就是用表格与图象表示对应关系（含「小明买的米数是小丽的 2 倍，花的钱是几倍」），表格有了；双数轴（double number line）人教版不用
- **Ratio Notation**（11–13 岁）  比号记法 a:b 全程在用（比例尺 1:5000000、模型 1:10），p52 要求「一般把比例尺写成前项或后项是 1」（化简比的应用）。但比的定义、前项后项、最简单的整数比：全 12 册无新授，只到 六年级下 p83-84 整理和复习以「填表回忆」形式出现（已补录 c:sup-math-g6b-u7-s2）
- **Proportional Reasoning Vocabulary**（11–13 岁）  比例、正比例、反比例、比例尺这些词 六年级下 都有并成条（g6b-u5-g1/g2/g3）；rate、unit rate、scale factor、part-to-part 这一组没有对应词，也没有「比」与「比值的区别」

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

---

## 代数（4–14 岁）：31 条，教材讲了 81%，概念化 71%

<code>二、纯数学 › 代数学 › 初等代数</code>

四态：**有** 22 / **形有** 3 / **学前有** 1 / **无** 5。教材覆盖度 =（有+形有）/ 31 = 81%；概念化率 = 有 / 31 = 71%。

只看小学段（年龄上界 ≤13）的 20 条：有 13 / 形有 1 / 学前有 1 / 无 5，覆盖 **70%**、概念化 **65%**；另外 11 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

6 岁前那 1 条单独记：有 0、形有 0、学前有 1、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 3 条

- **Describing growing number patterns**（6–9 岁）  六年级下 p81「用小棒摆六边形：6、6+5、6+5+5……」就是在描述等差递增并说规则，但概念层没有「等差模式」这条（g5a-u5-g3 只写「能从图形排列里找出规律」）
- **Nth-Term Rules**（11–14 岁）  六年级下 p81 第 4 题「摆 n 个六边形需要几根小棒」就是第 n 项表达（6+5(n−1)），但教材不给「公差、零项、第 n 项」这套工具，概念层也没有
- **Generating Sequences**（11–14 岁）  同上一处：六年级下 p81 有「按这个规律摆 150 个需要几根」，但「项到项的规则 vs 位置到项的规则」不教

### 学前有 1 条

教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。

- **Finding the repeating unit**（4–7 岁）识别重复单元（ABAB 里的 AB）。2024 版 1–2 年级没有「找规律」单元（旧版 一年级下 有，已删），全册也没有重复模式的专门教学｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现事物简单的排列规律，并尝试创造新的排列规律。」——教材不编，学前有目标，不是我们的缺口。

### 无 5 条

- **Following number algorithms**（8–11 岁）流程图式的算法（含判断分支）人教版不教。五年级下 u10「找次品」有策略，但不是流程图
- **Number Pattern Relationships**（10–12 岁）两个模式对应项、组成有序数对画图，小学不教
- **Equations with Two Unknowns**（10–11 岁）两个未知数的方程（a+b=10 找数对）人教版小学不涉及
- **Systematic Listing**（10–12 岁）系统列举组合（搭配问题）旧版在 三年级上 数学广角，2024 版删除数学广角后不编
- **Designing number algorithms**（10–12 岁）设计含分支与循环的算法，人教版不教

### 前置断层

两端都落在本域的硬前置边 27 条：真断层 0、半断层 1。

- **Describing growing number patterns**（形有）→ **Linear number sequences**（有）

---

## 几何（3–15 岁）：74 条，教材讲了 92%，概念化 84%

<code>二、纯数学 › 几何学与拓扑学 › 几何</code>

四态：**有** 62 / **形有** 6 / **学前有** 2 / **无** 4。教材覆盖度 =（有+形有）/ 74 = 92%；概念化率 = 有 / 74 = 84%。

只看小学段（年龄上界 ≤13）的 64 条：有 52 / 形有 6 / 学前有 2 / 无 4，覆盖 **91%**、概念化 **81%**；另外 10 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

6 岁前那 7 条单独记：有 5、形有 1、学前有 1、无 0。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 6 条

- **Patterns & Sequences**（3–7 岁）  2024 版删掉了旧版 一年级下「找规律」单元；二年级下 有余数除法里有「按规律排列」，未成概念｜【学前指南】科学·数学认知 目标1（5~6岁）：「能发现事物简单的排列规律，并尝试创造新的排列规律。」——课程里这层有出处，缺口只在我们的概念层。
- **Congruent shapes and objects by matching**（6–11 岁）  教材有「完全重合」的叠合比较（轴对称、平移处），但小学不用「全等」这个词，也没成概念
- **Rotational symmetry**（8–12 岁）  九上 28.2 讲的是「中心对称图形」（180° 旋转，出现 14 次），没有讲一般旋转对称（如五角星 72° 旋转后重合）；28.1 旋转正文也未出现「旋转对称」一词。按「不夸大」判 form
- **Tessellations and transformation patterns**（11–12 岁）  五年级上 u7「有趣的密铺」是活动单元（纯 activity，概念层 0 条）
- **3-D shapes (age 11+)**（11–13 岁）  七上 6.1 有面、棱、顶点与常见几何体（p150–p153）、展开图与三视图（例 p153）；平行截面未讲
- **Drawing perspective views**（12–13 岁）  九下 29.1 讲平行投影与中心投影、29.2 讲三视图（正投影），但没有讲透视画法的消失点与近大远小作图规则。按「不夸大」仍判 form

### 学前有 2 条

教材不编，但《3—6岁儿童学习与发展指南》有目标。这批**不算教材缺口**，也不能当成「我们不需要」——它是「入学前就要有」的内容，教材默认孩子带着它进来。

- **Positional Language**（3–6 岁）上下、前后、里外这类位置词，人教版 1–2 年级没有位置单元（一年级上、一年级下、二年级上、二年级下 目录都没有），位置内容到 六年级上「位置与方向」才出现｜【学前指南】科学·数学认知 目标3（3~4岁）：「能感知物体基本的空间位置与方位，理解上下、前后、里外等方位词。」——教材不编，学前有目标，不是我们的缺口。
- **Turns & Directions**（5–7 岁）左转右转、转半圈这类转向，1–2 年级教材不编，要到 三年级下「生活中的运动现象」才碰旋转｜【学前指南】科学·数学认知 目标3（5~6岁）：「能辨别自己的左右。／能使用上下、前后、里外、中间、旁边等方位词描述物体的位置和运动方向。」——教材不编，学前有目标，不是我们的缺口。

### 无 4 条

- **Position, direction, and movement**（6–8 岁）3 年级没有位置与方向单元；教材到 六年级上 才讲数对与「方向+距离」。Marble 把它当作角与直角的前置，我方 三年级上 直接认角，属顺序差异
- **Why objects suit their uses**（8–9 岁）「为什么轮子是圆的」这类结构与用途的解释，教材不做
- **Approximating objects with shapes**（9–10 岁）用几何体近似实物（这个盒子约是个长方体），教材不单列这层
- **Symmetry of 3-D solids**（11–13 岁）立体的对称面，七至九年级内容

### 前置断层

两端都落在本域的硬前置边 103 条：真断层 2、半断层 0。

- 缺 **Position, direction, and movement** → 却教了 **Understanding angles**
- 缺 **Position, direction, and movement** → 却教了 **Right Angles & Turns**

---

## 测量（4–13 岁）：67 条，教材讲了 84%，概念化 69%

<code>二、纯数学 › 几何学与拓扑学 › 几何</code>

四态：**有** 46 / **形有** 10 / **学前有** 1 / **无** 10。教材覆盖度 =（有+形有）/ 67 = 84%；概念化率 = 有 / 67 = 69%。

6 岁前那 6 条单独记：有 1、形有 2、学前有 1、无 2。这批不因为「6 岁才入学」被排除——学前指南里有目标的记为学前有，不再算我们的缺口。

### 形有 10 条

- **Measurable Attributes of Objects**（4–7 岁）  「长度、质量、容量都是可测量的属性」这层元认识，教材不单列，靠单元标题隐含｜【学前指南】科学·数学认知 目标2（4~5岁）：「能感知和区分物体的粗细、厚薄、轻重等量方面的特点，并能用相应的词语描述。」——课程里这层有出处，缺口只在我们的概念层。
- **Comparing Lengths & Heights**（4–6 岁）  一年级上 p5 开篇游戏只出现「我最高」一句，未成教学点，不足以补录成概念；我方最早的长度概念是 二年级上 认识厘米｜【学前指南】科学·数学认知 目标2（3~4岁）：「能感知和区分物体的大小、多少、高矮长短等量方面的特点，并能用相应的词表示。」——课程里这层有出处，缺口只在我们的概念层。
- **Choosing measurement units**（6–8 岁）→ g3a「建立 1 克、1 千克、1 …」  只有质量「选合适单位」成了概念；长度与容量的选单位没单列
- **Addition and subtraction word problems (lengths)**（7–9 岁）  长度情境的加减问题教材有，未作为测量概念单列（只在数的应用里）
- **Comparing lengths by measuring**（7–8 岁）  「量完再求长多少」没单列；一年级下 求相差是纯数的情境
- **Area and the distributive property**（8–10 岁）  分配律在 四年级下 运算律里有了，但「用拼摆讲面积分配」没连起来
- **Finding start or finish times**（8–10 岁）→ g2b「会算一件事经过了多长时间（从…」  只有正向算经过时间；已知时长反推起止时刻未单列
- **Measurement word problems with fractions and decimals**（9–10 岁）  分数小数解决问题教材有，但没挂到测量情境上
- **Perimeter of Compound Shapes**（9–11 岁）  组合图形只做面积（五年级上），周长没做
- **Solving problems with measurement conversions**（10–12 岁）→ g3a「会进行长度单位之间的换算」、g5a「在多步实际问题里先判断同类量…」  换算程序有（g3a-u3-g2）；「混单位多步题的决策＋量级检查」只在补课条目 c:sup-math-g5a-u3-s1（patch:true，未进教材）→ 保留 form，这是唯一真 need。课时包 docs/lesson-pack-B-unit-decision.md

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

两端都落在本域的硬前置边 60 条：真断层 2、半断层 6。

- 缺 **Ordering Events in Time** → 却教了 **Days, Weeks, Months & Years**
- 缺 **Time comparison words** → 却教了 **Comparing and ordering durations**
- **Choosing measurement units**（形有）→ **Calculating with measurements**（有）
- **Choosing measurement units**（形有）→ **Comparing and ordering measurements**（有）
- **Choosing measurement units**（形有）→ **Reading between scale marks**（有）
- **Measurable Attributes of Objects**（形有）→ **Measuring mass and weight (age 4+)**（有）
- **Comparing Lengths & Heights**（形有）→ **Measuring length and height (age 5+)**（有）
- **Comparing Lengths & Heights**（形有）→ **Measuring length**（有）

---

## 概率（6–14 岁）：14 条，教材讲了 71%，概念化 57%

<code>三、应用数学与交叉学科 › 概率论</code>

四态：**有** 8 / **形有** 2 / **学前有** 0 / **无** 4。教材覆盖度 =（有+形有）/ 14 = 71%；概念化率 = 有 / 14 = 57%。

只看小学段（年龄上界 ≤13）的 12 条：有 7 / 形有 2 / 学前有 0 / 无 3，覆盖 **75%**、概念化 **58%**；另外 2 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

### 形有 2 条

- **Simple Chance Experiments**（8–10 岁）  五年级上 p100-102 有三次成形实验：全班每人掷一次硬币并统计、盒中摸棋子每次放回摇匀重复 20 次、8 个小组汇总（红 123 次 / 黄 37 次）并「打开盒子验证判断」。教材有形，概念层只有「知道可能性有大小」「会用数量多少判断」，做实验、记录、汇总这三步一条没抽
- **Equally Likely Outcomes**（8–11 岁）  五年级上 p98-99 出现「通过掷硬币确定谁开球比较公平」——「公平」就是等可能，但「等可能」这个词和判断方法（每个结果机会一样 / 转盘扇面一样大）没有成概念。p103 反倒全是不等可能的转盘与卡片

### 无 4 条

- **Probability as a Fraction**（9–11 岁）五年级上 整个可能性单元没有出现一个分数表示概率。人教版把「用分数表示概率」放到七至九年级（九年级概率初步）
- **Independent and dependent events**（9–13 岁）教材有「每次摸出后放回去摇匀」这个操作（保证前后独立），但从不讲独立与相依，也不做「有放回 / 无放回」的对比
- **Complementary events**（10–13 岁）互斥事件概率和为 1、P(非A)=1−P(A)，小学不教
- **Sets & Venn Diagrams**（12–14 岁）集合、交集并集、韦恩图，小学不教

### 前置断层

两端都落在本域的硬前置边 20 条：真断层 2、半断层 2。

- 缺 **Probability as a Fraction** → 却教了 **The 0-to-1 Probability Scale**
- 缺 **Complementary events** → 却教了 **Probability models**
- **Simple Chance Experiments**（形有）→ **Experimental probability**（有）
- **Equally Likely Outcomes**（形有）→ **Calculating Simple Probability**（有）

---

## 数据与统计（5–14 岁）：44 条，教材讲了 82%，概念化 61%

<code>三、应用数学与交叉学科 › 数理统计</code>

四态：**有** 27 / **形有** 9 / **学前有** 0 / **无** 8。教材覆盖度 =（有+形有）/ 44 = 82%；概念化率 = 有 / 44 = 61%。

只看小学段（年龄上界 ≤13）的 40 条：有 23 / 形有 9 / 学前有 0 / 无 8，覆盖 **80%**、概念化 **57%**；另外 4 条落在 14–15 岁（我方八–九年级），本就不在小学教材范围。

### 形有 9 条

- **Pictograms and tally charts**（5–7 岁）  正字计数与统计表教材都有（三年级下 p66「1个『正』字有（ ）画，代表（ ）人」），已补录 c:sup-math-g3b-u5-s1；但象形图（pictogram，一格一图）人教版不用，仍判形有｜【学前指南】科学·数学认知 目标2（5~6岁）：「能用简单的记录表、统计图等表示简单的数量关系。」——课程里这层有出处，缺口只在我们的概念层。
- **Data Display Vocabulary**（6–8 岁）  数据、记录、统计表、类别这些词教材都在用，但「统计词汇」作为一层概念没抽
- **Comparing results from two groups**（6–8 岁）  三年级下 p72 有男女生两组对比、p67 复式表内比较，但「先预测另一组是否相同，再去收集验证」这个动作教材不做
- **Choosing displays for a purpose**（7–9 岁）  五年级下 p105「条形统计图便于了解数据的大小及差异，折线统计图便于了解变化趋势」正是这条，但这是总复习里的一句对比，没在概念层成条
- **Statistical Analysis Vocabulary**（9–11 岁）  11 条统计概念里只有「平均数」成条；频数、极差教材在用但没成术语概念；众数、中位数我方不教
- **Average distance from the mean**（11–12 岁）  湘教版八下 4.2 方差用**离差平方**刻画离散程度（p144 起），全章没有讲平均绝对偏差（离差绝对值的平均）。缺口位置明确：4.2 方差节
- **Writing a data summary**（11–12 岁）  湘教版八下 4.7 有「整理→分析→决策」的流程与用样本估计总体的例子（p171–p174），但没有教怎么写一份数据摘要（描述一组数据的报告），故判 form
- **What was measured, and how**（11–13 岁）  三年级下 p65「班里每名同学都要参加，每人只能选一个」就是在交代测量口径，但「先说清 n、测什么、怎么测」没成概念
- **Critiquing statistics in the media**（11–13 岁）  湘教版只在**习题**里设了批判任务：七下复习题6 第13题（同一组利润数据画成两种折线图、问「这样的统计图有误导成分吗」，p186）与八下 4.1 温故知新第4题（三个厂家广告都用 12h 待机时间，分别用平均数/众数/中位数，p144–p145）。没有正文讲解如何识别媒体统计误导，故判 form

### 无 8 条

- **Finding the mode**（7–10 岁）众数在 2022 课标修订版里被删除（旧版 五年级下 有「众数」一节）。逐页核 五年级下 全册无「众数」
- **Finding the median**（9–11 岁）中位数同样在 2022 课标修订版里被删除。核 五年级下 全册无「中位数」
- **Stem-and-leaf plots**（9–10 岁）茎叶图人教版小学不教，七至九年级也不作重点。我国统计图教学集中在条形、折线、（旧版）扇形三种
- **Comparing displays and distributions**（9–11 岁）「描述分布的形状与变异」不进小学。小学只到「哪种图看着方便」
- **Stacked-bar graphs**（10–13 岁）堆积条形图人教版不教。复式条形是并列，不是堆叠
- **Line plots with fractions**（10–11 岁）点图（line plot）人教版不用，测量数据走条形统计图
- **Validating and describing categorical data**（10–11 岁）教材不教用电子表格/软件做统计。全部手绘
- **Dot plots**（11–12 岁）点图不教

### 前置断层

两端都落在本域的硬前置边 56 条：真断层 2、半断层 10。

- 缺 **Validating and describing categorical data** → 却教了 **Comparing data sets digitally**
- 缺 **Validating and describing categorical data** → 却教了 **Planning a statistical investigation**
- **What was measured, and how**（形有）→ **Describing distributions**（有）
- **Average distance from the mean**（形有）→ **How far apart two groups are**（有）
- **Pictograms and tally charts**（形有）→ **Collecting data for a question**（有）
- **Pictograms and tally charts**（形有）→ **Carrying out a statistical investigation**（有）
- **Pictograms and tally charts**（形有）→ **Scaled picture and bar graphs**（有）
- **Statistical Analysis Vocabulary**（形有）→ **Averages and range**（有）
- **Data Display Vocabulary**（形有）→ **Pie charts**（有）
- **Data Display Vocabulary**（形有）→ **Bar graphs**（有）
- **Data Display Vocabulary**（形有）→ **Line graphs**（有）
- **Data Display Vocabulary**（形有）→ **Scaled picture and bar graphs**（有）


## ②G9＋③ 段 · G9–G12 ＋ 大学预科（Marble 169 条）

Marble 的 ②G9＋③ 段（14–18 岁，G9–G12 ＋ 大学预科）单列一带，不与上面 514 条合并，也不参与 1.22 那类换算率。四态里「学前有」换成 **G7–G9 已编**（Marble 9 年级＝我方初三，七–九年级已编、五册不复编）。

| 域 | 它（条） | 我（节） | 我（条） | 有 | 形有 | G7–G9 已编 | 无 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 代数（Algebra） | 99 | 22 | 54 | 35 | 15 | 7 | 42 |
| 几何（Geometry） | 48 | 46 | 84 | 30 | 3 | 5 | 10 |
| 概率论（Probability） | 8 | 21 | 25 | 8 | 0 | 0 | 0 |
| 数的表示与位值（Number Representation & Place Value） | 6 | 4 | 12 | 4 | 1 | 1 | 0 |
| 数据与统计（Data & Statistics） | 6 | 14 | 15 | 6 | 0 | 0 | 0 |
| 数学思维（Mathematical Thinking） | 2 | 6 | 24 | 2 | 0 | 0 | 0 |
| **合计** | 169 | 113 | 214 | 85 | 19 | 13 | 52 |

### 六个零条目域：②G9＋③ 段 0 条，内容收在别的域（D-762）

Marble 上游这 6 个域本身就是早期闭域（计数止 9 岁、测量/分数/乘除/加减止 13 岁、比与比例止 14 岁），②G9＋③ 段 0 条；它们的高中形态被 12 域里别的域以别的名义收下，逐域点名到具体条目（D-762），不新造重复概念。

| 域 | 上游止于 | 高中形态 | 收在 | 课标码族 | 点名条目 |
| --- | ---: | ---: | --- | --- | --- |
| 测量（Measurement） | 13 岁 | 3 条 | 几何 3 | HSG-GMD.A.1–3 / HSG-GMD.B.4 / HSG-MG.A.1–3 | Reasoning about Area and Volume Formulas、Cross-Sections and Solids of Revolution、Modelling with Geometry and Density |
| 比与比例（Ratio & Proportion） | 14 岁 | 5 条 | 几何 5 | HSG-SRT.A–C（13 码）/ HSF-TF.A–B | Defining Trigonometric Ratios、Similarity Transformations and the AA Criterion、Using Similarity Criteria、Modelling Periodic Phenomena、Trigonometric Identities |
| 分数（Fractions） | 13 岁 | 2 条 | 代数 2 | HSA-APR.1 / HSA-APR.6 / HSA-APR.7 | Rational Expressions and Their Operations、Radical and Simple Rational Equations |
| 乘除（Multiplication & Division） | 13 岁 | 4 条 | 代数 2 · 数的表示与位值 1 · 几何 1 | HSN-VM.6–12 / HSN-CN.1–3 | Matrices and Their Operations、Matrices and Linear Systems、Arithmetic with Complex Numbers、Vectors: Representation and Operations |
| 加减（Addition & Subtraction） | 13 岁 | 3 条 | 代数 3 | HSA-APR.1 / HSA-APR.4 | Arithmetic of Polynomials、Rational Expressions and Their Operations、Polynomial Identities |
| 计数（Counting & Cardinality） | 9 岁 | 4 条 | 概率论 4 | HSS-CP.1–9 / HSS-MD.1–5 | Permutations and Combinations、The Addition and Multiplication Rules、Events as Subsets of a Sample Space、Random Variables and Expected Value |


### 按子分支：这 169 条落在哪（D-763）

有条目的按我方节归位（math_taxonomy 的 hs_sections），没有节的按概念族显式点名；数论那格 Marble 侧本来就没有条目。

| 子分支 | 条数 | 有 | 形有 | G7–G9 已编 | 无 | 只挂大学预科锚 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 微积分 | 48 | 10 | 7 | 0 | 31 | 46 |
| 初等代数 | 39 | 24 | 6 | 7 | 2 | 8 |
| 几何 | 30 | 19 | 5 | 5 | 1 | 9 |
| 线性代数 | 13 | 7 | 0 | 0 | 6 | 8 |
| 解析几何 | 12 | 6 | 0 | 0 | 6 | 6 |
| 微分方程 | 6 | 0 | 0 | 0 | 6 | 6 |
| 概率论 | 6 | 6 | 0 | 0 | 0 | 0 |
| 数理统计 | 6 | 6 | 0 | 0 | 0 | 0 |
| 算术 | 4 | 2 | 1 | 1 | 0 | 0 |
| 组合数学 | 3 | 3 | 0 | 0 | 0 | 2 |
| 数学思维与推理 | 2 | 2 | 0 | 0 | 0 | 1 |


「课标全无」灰标 6 条：必修、选必之外逐条对过选修 A–E 的 151 条，仍无单元认领（账本 `data/derived/cn_hs_elective_map.json` verdict=no）。这几条的「无」是**课标都没这块要求**，不是教材漏编。


判定来源：**判域点名**（`marble_map_hs.json` 某节 why 点到它）与 **人工对位**（判域未点到、按教材实况补判）。逐条判定表 `data/derived/marble_coverage_hs.json`，生成脚本 `scripts/marble_hs_view.py`。

