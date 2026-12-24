# 高中数学课标 × Marble 高中扩展层：双向对照

数据源：**《普通高中数学课程标准（2017 年版 2020 年修订）》**（中华人民共和国教育部制定，人民教育出版社）之「内容要求」；Marble 侧为本站自建的高中扩展层（`data/marble_hs/`，77 条 `mtx_` 主题，见 `docs/marble-hs.md`）。

一句话：**两边都有的 64 条，Marble 有而课标必修/选必没有的 40 条，课标有而 Marble 完全没有的 44 条。**

## 1. 口径（先看这段再看数）

- 对照单位是**课标「内容要求」条目 ↔ Marble 主题**，不是教材页码、不是课时。课标是底线要求，Marble 是可测评的最小知识点颗粒，两者不是同一层东西，所以状态机只判「有没有对应要求」，不判「谁教得深」。
- 课标侧只抽**必修 + 选择性必修**（共同基础与选考范围）：157 条，来自 20 个单元、9 个主题。选修 A–E（微积分、空间向量与代数、社会调查等）**未逐条抽**，只登记了类目，所以本表只能说「必修/选必没有」，不能说「中国没有」。
- Marble 侧的「没有」必须分类，不能都写成「课标没要求」：
  - **初中已覆盖**：义务教育课标里有，高中课标不再列（如相似、圆的性质、尺规作图）；
  - **体系不同**：中国课标不设或已删（如矩阵、矩阵解法）；
  - **课标未收**：课标确实没这条要求，Marble 多出来（如反三角函数、有理函数图象）。
- 课本抽字有公式残缺：课标里带公式的条目（共 10 条）在 JSON 里 `hasFormula=true`，原文字形被打散（如「槡犪犫」=√ab），引用时以 PDF 原件为准。

## 2. 总账

| 方向 | 条数 | 明细 |
| --- | --- | --- |
| Marble 主题（共 104） | 有课标对应 **64** | 对应 36 · 部分重叠 22 · 课标更细 6 |
| Marble 主题 | 课标没有 **40** | 课标未收 28 · 初中已覆盖 9 · 体系不同 3 |
| 课标条目（共 157） | 被 Marble 认领 **113** | 必修 53 / 选择性必修 60（必修共 93、选必共 64） |
| 课标条目 | Marble 完全没有 **44** | 见第 4 节 |

## 3. Marble 有、课标必修/选必没有（40 条）

### 3.1 体系不同（最值得注意） · 3 条

| Marble 主题 | 域 | 年级 | 说明 |
| --- | --- | --- | --- |
| Inequalities in Two Variables (`a_ineq_two_var`) | Algebra | G9 | 二元不等式与线性规划：2003 版大纲有，2017 版课标已删 |
| Matrices and Linear Systems (`a_systems_matrix`) | Algebra | G11 | 矩阵与矩阵解法：中国高中课标不设（旧大纲有矩阵与变换） |
| Matrices and Their Operations (`g_matrices`) | Algebra | G11 | 矩阵及其运算：中国高中课标不设 |

### 3.2 初中已覆盖 · 9 条

| Marble 主题 | 域 | 年级 | 说明 |
| --- | --- | --- | --- |
| Operations with Rational and Irrational Numbers (`n_irr_ops`) | Number Representation & Place Value | G9 | 无理数与有理数的运算性质属义务教育，高中课标不再列 |
| Rational Expressions and Their Operations (`a_rational_expr`) | Algebra | G10 | 分式运算与化简属义务教育 |
| Rigid Motions and Congruence (`g_rigid`) | Geometry | G9 | 平移、旋转、轴对称与全等属义务教育 |
| Formal Constructions and Inscribed Polygons (`g_constructions`) | Geometry | G10 | 尺规作图属义务教育（2022 版课标有尺规作图要求） |
| Similarity Transformations and the AA Criterion (`g_similarity`) | Geometry | G9 | 相似变换与 AA 判定属义务教育 |
| Using Similarity Criteria (`g_similar_apply`) | Geometry | G10 | 相似判定应用属义务教育 |
| Circle Angle Relationships (`g_circle_angles`) | Geometry | G10 | 圆周角、圆心角关系属义务教育「圆的性质」 |
| Inscribed, Circumscribed and Tangent Circles (`g_circle_tangent`) | Geometry | G11 | 切线、内切外接圆属义务教育 |
| Arc Length and Sector Area (`g_arc_sector`) | Geometry | G11 | 弧长与扇形面积属义务教育；课标高中只要求弧度制 |

### 3.3 课标未收 · 28 条

| Marble 主题 | 域 | 年级 | 说明 |
| --- | --- | --- | --- |
| Reasoning with Quantities and Units (`n_quantity`) | Number Representation & Place Value | G10 | 课标没有「量与单位推理」条目，单位与量纲散在建模与物理 |
| Complex Solutions of Polynomial Equations (`n_complex_roots`) | Number Representation & Place Value | G12 | 课标没有复系数方程求根（代数基本定理） |
| Polynomial Identities (`a_poly_identity`) | Algebra | G10 | 课标没有「多项式恒等式」条目，恒等变形只散在三角恒等变换里 |
| Radical and Simple Rational Equations (`a_radical_eq`) | Algebra | G10 | 根式方程、简单分式方程课标未列 |
| Solving Equations as Reasoning (`a_reason_steps`) | Algebra | G9 | 课标没有「把解方程每一步说成推理」这样的元要求 |
| Linear and Quadratic Systems (`a_systems_nonlinear`) | Algebra | G10 | 一次与二次混合方程组课标未列 |
| Rearranging Formulas (`a_rearrange`) | Algebra | G9 | 公式变形课标未单列，散在具体公式推导中 |
| Reading the Structure of Expressions (`a_structure`) | Algebra | G9 | 「读表达式的结构」课标未单列 |
| Graphing Rational Functions (`fn_graph_rational`) | Algebra | G11 | 有理函数图象课标未列 |
| Combining and Composing Functions (`fn_compose`) | Algebra | G10 | 复合函数只在导数处出现（限于 f(ax+b)），不作独立概念 |
| Cross-Sections and Solids of Revolution (`g_cross_section`) | Geometry | G11 | 截面与旋转体课标未列（只有直观认识柱锥台球） |
| Inverse Trigonometric Functions and Equations (`trig_inverse`) | Geometry | G11 | 反三角函数不在必修与选择性必修 |
| Expected Payoff and Fair Decisions (`p_decision`) | Probability | G12 | 期望收益与公平决策课标未列 |
| Limits and How to Estimate Them (`cal_limit_intro`) | Algebra | G10 | 极限内容，中国课标未列条目 |
| Continuity and the Intermediate Value Theorem (`cal_continuity`) | Algebra | G11 | 连续性与介值定理，中国课标未列条目 |
| Antiderivatives and Indefinite Integrals (`cal_antideriv`) | Algebra | G11 | 原函数与不定积分，中国课标未列条目 |
| Accumulation and the Definite Integral (`cal_integral_accum`) | Algebra | G11 | 定积分与累积，中国课标未列条目 |
| The Fundamental Theorem of Calculus (`cal_ftc`) | Algebra | G12 | 微积分基本定理，中国课标未列条目 |
| Areas and Volumes by Integration (`cal_int_apply`) | Algebra | G12 | 积分求面积体积，中国课标未列条目 |
| Average Value and Net Change (`cal_int_avg`) | Algebra | G12 | 平均值与净变化，中国课标未列条目 |
| Slope Fields and Separable Equations (`cal_diffeq`) | Algebra | G12 | 微分方程与斜率场，中国课标未列条目 |
| Exponential and Logistic Growth Models (`cal_logistic`) | Algebra | G12 | logistic 模型，中国课标未列条目 |
| Parametric Equations and Curves (`calc_param`) | Geometry | G11 | 参数方程，中国课标未列条目 |
| Polar Coordinates and Polar Curves (`calc_polar`) | Geometry | G11 | 极坐标，中国课标未列条目 |
| Vector-Valued Functions and Motion in the Plane (`calc_vec_motion`) | Geometry | G12 | 向量值函数与平面运动，中国课标未列条目 |
| Infinite Series and Convergence Tests (`ser_converge`) | Algebra | G12 | 无穷级数收敛判别，中国课标未列条目 |
| Power Series and Taylor Polynomials (`ser_power`) | Algebra | G12 | 幂级数与泰勒展开，中国课标未列条目 |
| Determinants and Linear Transformations (`calc_matrix_det`) | Algebra | G11 | 行列式与线性变换，中国课标未列条目 |

## 4. 课标有、Marble 完全没有（44 条）

按课标单元归拢。这些是扩展层下一轮的候选缺口——不是「Marble 弱」，而是 Marble 上游整个高中段本来就没写（见 `docs/marble-hs.md` §1）。

**「课标独有」指高中扩展层没有，不等于 Marble 全库没有。** 按英文关键词扫过 base（`data/cache/marble/topics.json`，1,810 条）：

- base 里**有**的：抽样与样本（`Populations, samples and fair sampling` 11–13 岁）、数列的规律生成（`Generating Sequences` 11–14 岁）——所以「抽样」「数列」的入门不算空白；
- base 里**搜不到**的：`derivative` / `vector` / `matrix` / `arithmetic sequence` / `geometric sequence` / `set notation` / `universal set` 各 0 命中。即**导数、平面与空间向量、矩阵、等差与等比数列、集合语言**在 Marble 全库都没有，这些是中国高中课标有、Marble 全库无的真缺口。

### 必修 · 集合（7 条）

- `M一-U1-01` 通过实例，了解集合的含义，理解元素与集合的属于关系。
- `M一-U1-02` 针对具体问题，能在自然语言和图形语言的基础上，用符号语言刻画集合。
- `M一-U1-03` 在具体情境中，了解全集与空集的含义。
- `M一-U1-04` 理解集合之间包含与相等的含义，能识别给定集合的子集。
- `M一-U1-05` 理解两个集合的并集与交集的含义，能求两个集合的并集与交集。
- `M一-U1-06` 理解在给定集合中一个子集的补集的含义，能求给定子集的补集。
- `M一-U1-07` 能使用Ｖｅｎｎ图表达集合的基本关系与基本运算，体会图形对理解抽象概念的作用。

### 必修 · 常用逻辑用语（6 条）

- `M一-U2-01` 通过对典型数学命题的梳理，理解必要条件的意义，理解性质定理与必要条件的关系。
- `M一-U2-02` 通过对典型数学命题的梳理，理解充分条件的意义，理解判定定理与充分条件的关系。
- `M一-U2-03` 通过对典型数学命题的梳理，理解充要条件的意义，理解数学定义与充要条件的关系。
- `M一-U2-04` 通过已知的数学实例，理解全称量词与存在量词的意义。
- `M一-U2-05` 能正确使用存在量词对全称量词命题进行否定。
- `M一-U2-06` 能正确使用全称量词对存在量词命题进行否定。

### 必修 · 相等关系与不等关系（2 条）

- `M一-U3-01` 梳理等式的性质，理解不等式的概念，掌握不等式的性质。
- `M一-U3-02` 犪＋犫掌握基本不等式槡犪犫≤（犪，犫≥０）。结合具体实例，能用基本不等式解决简单的最大值或最小值问题。

### 必修 · 从函数观点看一元二次方程和一元二次不等式（1 条）

- `M一-U4-02` 经历从实际情境中抽象出一元二次不等式的过程，了解一元二次不等式的现实意义。能借助一元二次函数求解一元二次不等式，并能用集合表示一元二次不等式的解集。

### 必修 · 函数概念与性质（4 条）

- `M二-U1-02` 在实际情境中，会根据不同的需要选择恰当的方法（如图象法、列表法、解析法）表示函数，理解函数图象的作用。
- `M二-U1-05` 结合具体函数，了解奇偶性的概念和几何意义。
- `M二-U1-06` 结合三角函数，了解周期性的概念和几何意义。
- `M二-U1-07` 函数的形成与发展收集、阅读函数的形成与发展的历史资料，撰写小论文，论述函数发展的过程、重要结果、主要人物、关键事件及其对人类文明的贡献。

### 必修 · 幂函数、指数函数、对数函数（2 条）

- `M二-U2-01` ，＝狓，＝，＝狓２，＝槡狓，＝狓３通过具体实例结合狔狔狔狔狔的狓图象，理解它们的变化规律，了解幂函数。
- `M二-U2-08` 收集阅读对数概念的形成与发展的历史资料撰写小论文，论述对数发明的过程以及对数对简化运算的作用。

### 必修 · 三角函数（1 条）

- `M二-U3-03` 借助图象理解正弦函数、余弦函数在［０，２］上，正切函数在（－，）上的性质。

### 必修 · 函数应用（2 条）

- `M二-U4-02` 结合具体连续函数及其图象的特点，了解函数零点存在定理，探索用二分法求方程近似解的思路并会画程序框图，能借助计算工具用二分法求方程近似解，了解用二分法求方程近似解具有一般性。
- `M二-U4-05` 收集、阅读一些现实生活、生产实际或者经济领域中的数学模型，体会人们是如何借助函数刻画实际问题的，感悟数学模型中参数的现实意义。

### 必修 · 平面向量及其应用（4 条）

- `M三-U1-02` 理解平面向量的几何表示和基本要素。
- `M三-U1-04` 通过实例分析，掌握平面向量数乘运算及运算规则，理解其几何意义。理解两个平面向量共线的含义。
- `M三-U1-05` 了解平面向量的线性运算性质及其几何意义。
- `M三-U1-14` 会用向量方法解决简单的平面几何问题、力学问题以及其他实际问题，体会向量在解决数学和实际问题中的作用。

### 必修 · 复数（1 条）

- `M三-U2-01` 通过方程的解，认识复数。

### 必修 · 立体几何初步（5 条）

- `M三-U3-01` 利用实物、计算机软件等观察空间图形，认识柱、锥、台、
- `M三-U3-03` 能用斜二测法画出简单空间图形（长方体、球、圆柱、圆锥、棱柱及其简单组合）的直观图。
- `M三-U3-05` 从上述定义和基本事实出发，借助长方体，通过直观感知，了解空间中直线与直线、直线与平面、平面与平面的平行和垂直的关系，归纳出以下性质定理，并加以证明。一条直线与一个平面平行，如果过该直线的平面与此平面相交，那么该直线与交线平行。两个平面平行，如果另一个平面与这两个平面相交，那么两条交线平行。垂直于同一个平面的两条直线平行。两个平面垂直，如果一个平面内有一条直线垂直于这两个平面的交线，那么这条直线与另一个平面垂直。
- `M三-U3-06` 从上述定义和基本事实出发，借助长方体，通过直观感知，了解空间中直线与直线、直线与平面、平面与平面的平行和垂直的关系，归纳出以下判定定理。如果平面外一条直线与此平面内的一条直线平行，那么该直线与此平面平行。如果一个平面内的两条相交直线与另一个平面平行，那么这两个平面平行。如果一条直线与一个平面内的两条相交直线垂直，那么该直线与此平面垂直。如果一个平面过另一个平面的垂线，那么这两个平面垂直。
- `M三-U3-08` 几何学的发展收集、阅读几何学发展的历史资料，撰写小论文，论述几何学发展的过程、重要结果、主要人物、关键事件及其对人类文明的贡献。

### 必修 · 概率（2 条）

- `M四-U1-02` 结合具体实例，理解古典概型，能计算古典概型中简单随机事件的概率。
- `M四-U1-04` 结合实例，会用频率估计概率。

### 必修 · 统计（1 条）

- `M四-U2-06` 能根据实际问题的特点，选择恰当的统计图表对数据进行可视化描述，体会合理使用统计图表的重要性。

### 必修 · 数学建模活动（主题级，无单元）（2 条）

- `M五-U-02` 数学建模活动的基本过程如下：数学探究活动是围绕某个具体的数学问题，开展自主探究、合作研究并最终解决问题的过程。具体表现为：发现和提出有意义的数学问题，猜测合理的数学结论，提出解决问题的思路和方案，通过自主探索、合作研究论证数学结论。数学探究活动是运用数学知识解决数学问题的一类综合实践活动，也是高中阶段数学课程的重要内容。
- `M五-U-03` 数学建模活动与数学探究活动以课题研究的形式开展。在必修课程中，要求学生完成其中的一个课题研究。

### 选择性必修 · 数列（1 条）

- `X一-U1-07` 能在具体的问题情境中，发现数列的等比关系，并解决相应的问题。

### 选择性必修 · 一元函数导数及其应用（1 条）

- `X一-U2-09` 微积分的创立与发展收集、阅读对微积分的创立和发展起重大作用的有关资料，包括一些重要历史人物（牛顿、莱布尼茨、柯西、魏尔斯特拉斯等）和事件，采取独立完成或者小组合作的方式，完成一篇有关微积分创立与发展的研究报告。

### 选择性必修 · 平面解析几何（1 条）

- `X二-U2-15` 平面解析几何的形成与发展收集、阅读平面解析几何的形成与发展的历史资料，撰写小论文，论述平面解析几何发展的过程、重要结果、主要人物、关键事件及其对人类文明的贡献。

### 选择性必修 · 数学建模活动（主题级，无单元）（1 条）

- `X四-U-01` 数学建模活动与数学探究活动以课题研究的形式开展。在选择性必修课程中，要求学生完成一个课题研究，可以是数学建模的课题研究，也可以是数学探究的课题研究。课题可以是学生在学习必修课程时已完成课题的延续，或者是新的课题。

## 5. 两边都有（64 条）

| Marble 主题 | 年级 | 关系 | 课标条目 | 备注 |
| --- | --- | --- | --- | --- |
| Rational Exponents and Radicals | G9 | 对应 | `M二-U2-02` | 有理数指数幂扩到实数指数幂、指数幂运算性质 |
| Arithmetic with Complex Numbers | G11 | 对应 | `M三-U2-02`、`M三-U2-03` | 复数代数表示、相等、四则运算 |
| The Complex Plane and Modulus | G11 | 部分重叠 | `M三-U2-02`、`M三-U2-04` | 课标有复数的几何意义与三角表示，但没有单独的「模与复平面距离」要求 |
| Arithmetic of Polynomials | G9 | 部分重叠 | `X三-U1-03` | 多项式四则属初中；课标高中只在二项式定理处出现多项式展开 |
| Zeros, Factors and the Remainder Theorem | G9 | 部分重叠 | `M一-U4-01`、`M二-U4-01` | 课标有零点与方程根的关系、零点存在定理，没有因式定理与余数定理 |
| Solving Quadratic Equations | G9 | 部分重叠 | `M一-U4-01` | 解法属初中；课标高中只从函数观点回顾一元二次方程 |
| Solving Equations Graphically | G10 | 对应 | `M一-U4-01`、`M二-U4-01` | 图象法看方程解、二分法求近似解 |
| Solving Linear Systems Algebraically | G9 | 部分重叠 | `X二-U2-05` | 解方程组只在求两直线交点处出现；方程组解法本身属初中 |
| Creating Equations from Context | G9 | 部分重叠 | `M五-U-01`、`M二-U4-03` | 课标在建模活动与函数模型里要求从情境建式，没有单列「列方程」条目 |
| Equivalent Forms of Expressions | G10 | 部分重叠 | `M二-U3-07` | 等价形式课标只在三角恒等变换里成体系要求 |
| Quadratic Functions in Vertex Form | G9 | 部分重叠 | `M一-U4-01` | 顶点式属初中；高中用二次函数图象讨论零点与不等式解集 |
| Summing Geometric Series | G11 | 对应 | `X一-U1-05`、`X一-U1-06` | 等比数列通项与前 n 项和 |
| Function Definition and Notation | G9 | 对应 | `M二-U1-01` | 集合语言与对应关系刻画函数 |
| Key Features, Domain and Average Rate of Change | G9 | 对应 | `M二-U1-01`、`M二-U1-04`、`X一-U2-01` | 定义域、单调性与最值、平均变化率 |
| Comparing Functions in Different Representations | G10 | 部分重叠 | `M二-U4-04` | 课标只要求比较对数/一次/指数函数的增长速度，没有跨表示形式的系统比较 |
| Graphing Linear and Quadratic Functions | G9 | 部分重叠 | `M一-U4-03`、`M二-U1-04` | 一次与二次函数图象属初中；高中借图象讨论性质与不等式 |
| Polynomial and Piecewise Function Graphs | G10 | 部分重叠 | `M二-U1-03` | 课标有分段函数；一般多项式函数图象不作要求 |
| Graphing Exponential and Logarithmic Functions | G11 | 对应 | `M二-U2-04`、`M二-U2-06` | 指数函数、对数函数的图象与单调性 |
| Interpreting Parameters of Exponential Functions | G10 | 部分重叠 | `M二-U2-03`、`M二-U2-04` | 课标要求理解指数函数概念与图象，未要求解读参数 a 的意义 |
| Sequences as Functions | G10 | 对应 | `X一-U1-04`、`X一-U1-08` | 等差数列与一次函数、等比数列与指数函数的对应 |
| Transformations of Function Graphs | G10 | 部分重叠 | `M二-U3-04` | 图象变换课标只在 y=Asin(ωx+φ) 上讲参数 A、ω、φ 的影响 |
| Inverse Functions | G11 | 部分重叠 | `M二-U2-07` | 课标只要求知道指对函数互为反函数，没有反函数的一般概念 |
| Exponential Growth and Decay Models | G10 | 对应 | `M二-U4-03`、`M二-U4-04` | 指数增长模型与增长速度比较 |
| Constant Rate of Change | G9 | 部分重叠 | `X一-U2-01` | 常变化率属初中；课标在导数处讲平均变化率到瞬时变化率 |
| Exponential Growth Compared with Polynomial Growth | G11 | 对应 | `M二-U4-04` | 对数增长、直线上升、指数爆炸的比较 |
| Logarithms as Inverses of Exponentials | G11 | 对应 | `M二-U2-05`、`M二-U2-07` | 对数概念与运算性质、对数函数与指数函数互为反函数 |
| Precise Geometric Definitions | G9 | 部分重叠 | `M三-U3-04` | 课标抽象空间点线面的定义；平面几何的精确定义属初中 |
| Proving Theorems about Lines, Angles and Triangles | G10 | 部分重叠 | `M三-U3-07` | 课标要求证明空间位置关系的简单命题；平面全等证明属初中 |
| Defining Trigonometric Ratios | G10 | 部分重叠 | `M二-U3-02` | 课标直接用单位圆定义三角函数，不以直角三角形边比为先导 |
| Solving Right Triangles | G10 | 课标更细 | `M三-U1-15`、`M三-U1-16` | 课标从直角三角形走到任意三角形的正弦定理、余弦定理 |
| Laws of Sines and Cosines | G11 | 对应 | `M三-U1-15`、`M三-U1-16` | 正弦定理、余弦定理及其应用 |
| The Equation of a Circle | G11 | 对应 | `X二-U2-07`、`X二-U2-08`、`X二-U2-09` | 圆的标准方程与一般方程、直线与圆的位置关系 |
| A Parabola as a Locus | G11 | 对应 | `X二-U2-10`、`X二-U2-12`、`X二-U2-14` | 抛物线的定义、标准方程与简单几何性质 |
| Ellipses and Hyperbolas | G12 | 对应 | `X二-U2-11`、`X二-U2-12`、`X二-U2-13` | 椭圆、抛物线、双曲线的定义与简单几何性质 |
| Coordinate Proof and Segment Partitioning | G11 | 部分重叠 | `X二-U2-13` | 课标以「数形结合」为要求，未单列坐标证明与线段分割 |
| Reasoning about Area and Volume Formulas | G10 | 对应 | `M三-U3-02` | 柱锥台球的表面积与体积公式 |
| Modelling with Geometry and Density | G11 | 部分重叠 | `M五-U-01` | 几何与密度建模课标只在建模活动中体现，无专门条目 |
| Vectors: Representation and Operations | G10 | 课标更细 | `M三-U1-01`、`M三-U1-03`、`M三-U1-06`、`M三-U1-09`、`M三-U1-10` | 课标把平面向量做成完整单元：概念、线性运算、数量积、基本定理与坐标表示 |
| Radians and the Unit Circle | G10 | 对应 | `M二-U3-01`、`M二-U3-02` | 弧度制与单位圆定义三角函数 |
| Modelling Periodic Phenomena | G11 | 对应 | `M二-U3-04`、`M二-U3-09` | y=Asin(ωx+φ) 的参数意义与周期现象建模 |
| Trigonometric Identities | G12 | 课标更细 | `M二-U3-05`、`M二-U3-06`、`M二-U3-07`、`M二-U3-08` | 课标要求从两角差余弦公式推出一整套和差、二倍角公式并会做恒等变换 |
| Distributions, Centre, Spread and Standard Deviation | G9 | 课标更细 | `M四-U2-07`、`M四-U2-08`、`M四-U2-09`、`M四-U2-10` | 课标多出百分位数，并把集中趋势、离散程度、取值规律分开要求 |
| Two-Way Frequency Tables | G9 | 对应 | `X三-U3-05`、`X三-U3-06` | 2×2 列联表与独立性检验 |
| Scatter Plots and Fitting Functions | G10 | 对应 | `X三-U3-01`、`X三-U3-02` | 样本相关系数及其比较 |
| Interpreting Linear Models | G10 | 对应 | `X三-U3-03`、`X三-U3-04` | 一元线性回归模型、最小二乘与预测 |
| Statistics as a Process of Inference | G11 | 部分重叠 | `M四-U2-01`、`M四-U2-02` | 课标有获取数据的基本途径与总体样本概念，没有「统计推断过程」的整体表述 |
| Estimating from Samples and Comparing Treatments | G12 | 部分重叠 | `M四-U2-03`、`M四-U2-04`、`M四-U2-05` | 课标有简单随机抽样、分层抽样与抽样方法选择，没有随机化比较实验 |
| Events as Subsets of a Sample Space | G9 | 对应 | `M四-U1-01` | 样本点、有限样本空间、随机事件与样本点的关系 |
| Conditional Probability and Independence | G10 | 对应 | `M四-U1-05`、`X三-U2-01`、`X三-U2-02` | 事件独立性、条件概率及其与独立性的关系 |
| The Addition and Multiplication Rules | G10 | 课标更细 | `M四-U1-03`、`X三-U2-03`、`X三-U2-04` | 课标多出全概率公式与贝叶斯公式 |
| Permutations and Combinations | G11 | 对应 | `X三-U1-01`、`X三-U1-02` | 两个基本计数原理、排列与组合 |
| Random Variables and Expected Value | G11 | 课标更细 | `X三-U2-05`、`X三-U2-06`、`X三-U2-07` | 课标多出超几何分布，并要求分布列的数字特征 |
| Arithmetic Sequences | G10 | 对应 | `X一-U1-01`、`X一-U1-02`、`X一-U1-03`、`X一-U1-04` | 等差数列的概念、通项、前 n 项和，以及与一次函数的对应 |
| Mathematical Induction | G11 | 对应 | `X一-U1-09` | 数学归纳法的原理与用它证明数列中的简单命题 |
| The Derivative as an Instantaneous Rate | G11 | 对应 | `X一-U2-01`、`X一-U2-02`、`X一-U2-03` | 平均变化率到瞬时变化率、导数概念与几何意义、极限思想 |
| Differentiation Rules | G11 | 对应 | `X一-U2-04`、`X一-U2-05`、`X一-U2-06` | 按定义求导数、基本初等函数公式与四则/复合求导、导数公式表 |
| Derivatives and the Shape of a Graph | G12 | 对应 | `X一-U2-07`、`X一-U2-08` | 导数判断单调性、求极值与闭区间最值 |
| Bases and Coordinates for Plane Vectors | G10 | 对应 | `M三-U1-09`、`M三-U1-10`、`M三-U1-11`、`M三-U1-12`、`M三-U1-13` | 平面向量基本定理、正交分解与坐标表示、用坐标算加减数乘与数量积 |
| The Dot Product, Projection and Angle | G10 | 对应 | `M三-U1-06`、`M三-U1-07`、`M三-U1-08` | 数量积的概念与计算、投影与投影向量、用数量积判垂直 |
| Coordinates in Space | G11 | 对应 | `X二-U1-01`、`X二-U1-02` | 空间直角坐标系与空间两点间距离公式 |
| Vectors in Space | G11 | 对应 | `X二-U1-03`、`X二-U1-04`、`X二-U1-05`、`X二-U1-06`、`X二-U1-07`、`X二-U1-08` | 空间向量的概念与运算、基本定理与坐标表示、数量积与投影 |
| Space Vectors Applied to Solids | G11 | 对应 | `X二-U1-09`、`X二-U1-10`、`X二-U1-11`、`X二-U1-12` | 方向向量与法向量、用向量表述夹角与平行垂直、证判定定理、求距离 |
| Lines and Their Equations | G10 | 对应 | `X二-U2-01`、`X二-U2-02`、`X二-U2-03`、`X二-U2-04`、`X二-U2-05`、`X二-U2-06` | 直线位置的几何要素、斜率、方程形式、交点、两点与点到直线距离 |
| The Normal Distribution | G12 | 对应 | `X三-U2-08`、`X三-U2-09` | 正态分布的特征、均值与方差的含义 |

## 6. 怎么跑

```
python scripts/extract_curriculum_std_hs.py   # 课标 PDF → data/derived/curriculum_std_hs.json
python scripts/author_cn_hs_map.py            # 账本 → data/derived/cn_hs_map.json + 本文
python scripts/validate_cn_hs_map.py          # 闸门
```

三步**不进** `build_all.py`：第一步要读 `raw_material/` 下的课标 PDF，那是版权材料、不在仓库里（只提交了 `raw_material/README.md`），公开克隆后链条会在这一步断掉。产物 `data/derived/curriculum_std_hs.json` 与 `cn_hs_map.json` 已入库，下游只读它们。

## 7. 没有做的事

- **没有抽选修 A–E 的条目**（微积分、空间向量与代数、应用统计、模型、逻辑推理初步、社会调查与数据分析、美与数学等），只登记了类目名。补这一块会把「课标独有」从 44 条推高，但那是另一套口径，混进来会失真。
- **没有做教材层对照**：`raw_material/senior-high-school/` 里 39 册教材 PDF 还没抽成册页，所以本表不含人教 A 版必修/选必第一册第几页这类信息。
- **没有出静态页**：目前只有数据与本文。要和 `marble-curriculum.html` 那样上站，得先定口径（页面读 77 还是读 157，是否展示公式残缺条目）。
