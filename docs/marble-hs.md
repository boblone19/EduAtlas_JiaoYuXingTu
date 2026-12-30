# Marble 高中扩展层（Mathematics · Grade 9-12）

**一句话**：Marble 上游的公开数据止于 15 岁（美式 G8 / 英式 Year 9 前段），本项目在 `data/marble_hs/` 下按同一 schema 写了一层 **Grade 9-12 数学**（169 条微知识点 / 329 条先修边 / 认领 CCSS 高中数学全部 185 条课标码 + 31 条预科锚点，覆盖到 AP 微积分 BC 与 AP Precalculus），**上游 base 一个字节不改**。

- 编写账本：`scripts/author_marble_hs.py`
- 四道闸门：`scripts/validate_marble_hs.py`
- 合并派生：`scripts/build_marble_hs.py` → `data/derived/marble_hs_merge.json`、`data/derived/marble_hs_codes.json`
- 决策记录：`docs/DECISIONS.md` D-320

---

## 1 为什么要扩：上游上界是实测出来的，不是猜的

抓 `withmarbleapp/os-taxonomy` 的 `data/topics.json`（2,799,138 字节，sha256 `f81676d3…2cf63e`）逐条统计：

| 年龄带（`ageRangeEnd`） | 条数 |
| --- | --- |
| ≤ 8 岁 | 488 |
| 9-11 岁 | 814 |
| 12-13 岁 | 398 |
| 14-15 岁 | 110（上界 = 14 的 109 条，= 15 的仅 1 条：`Trigonometry basics` 13-15） |
| **> 15 岁** | **0** |

三重为零，互相独立：

1. **topic 层**：1,810 条里没有一条 `ageRangeEnd > 15`。
2. **课标层**：`curriculum-standards.json` 里 CCSS 数学 High School **185 条全文入库**（`textIncluded: true`），被 topic 连上 **0** 条；CCSS ELA 9-10（116 条）、11-12（114 条）同样 0。
3. **来源层**：21 个课程框架中没有任何高中源——NGSS 只有 `k5` 与 `ms`（无 `ngss-hs`）、UK 只到 KS3、ACARA 只到 Year 6、Ontario 到 8/9 年级，无 AP / IB DP / A-Level。

**但初中段是真写过的**（所以不是"整库都是小学"）：UK Key Stage 3（Year 7-9）137 条中 118 条已被连上，CCSS 数学 6/7/8 年级 133 条连上 113 条。深度止于英式 Year 9 前段 / 美式 G8。

![Marble 与扩展层的年龄覆盖曲线](marble-hs-coverage.svg)

上图为「每个整数年龄上被多少条主题覆盖」，取自 `scripts/build_marble_hs.py`（随数据重算，不手绘）。左：3-15 岁全貌，两条线基本重合；右：14-18 岁放大 6 倍，能看到 base 在 15 岁断崖、扩展层接管 16（50 条）/17（28 条）/18（5 条）。**注意这不是"内容量"曲线**：5-11 岁覆盖数高是因为大量主题的年龄区间互相重叠（一条 5-11 岁的主题会给 7 个年龄各计一次）。

数学 514 条的年龄重心还要更早：起点 3-10 岁占 413 条（80%），起点 ≥ 12 岁只有 34 条。

上游定位原文亦如此：README 写 "what children learn across the **primary/elementary years**"，官网 6-12 岁，curriculum 页 "everything a child learns **through primary school**"。（注意 README 里的 1,861 / 4,003 与实际 data 的 1,810 / 3,796 不符，引用请以 `manifest.json` 或官网为准。）

**结论**：中国初中（人教七-九年级）与高中（必修+选择性必修）在 Marble 侧都没有对等物。美式 G9-12 亦然——这正是本项目要补的。

---

## 2 为什么是"同构扩展层"，不是 fork

三条都指向同一结论：

1. **上游还会更新**（`taxonomyVersion v1`，`generatedAt 2026-11-02`）。整库 fork 后每次同步都要解冲突。
2. **合并回上游麻烦**。以 `mtx_` 前缀 + 独立文件的形式存在，想给上游提 PR 时可以直接摘出来。
3. **许可传染范围**。Marble 数据层是 ODbL-1.0（衍生库须同开），整库 fork 会把教材侧的 40 万行数据一起卷进 ODbL 的边界里；独立文件可以把边界画清楚。

所以扩展层是 **两个文件、一个前缀、一套 schema**：

```
data/marble_hs/topics_hs.json          version / note / base{repo,file,sha256,topicCount,edgeCount} / topicCount / topics[]
data/marble_hs/dependencies_hs.json    version / baseSha256 / edgeCount / dependencies[]
```

`base.sha256` 是**上游指纹**：上游一更新，闸门的 `base untouched` 检查就会报出来，提醒复核接缝锚点是否还存在。

---

## 3 七条编写口径

1. **字段完全同构**：`id / type / subject / domain / name / description / centrality / evidence / assessmentPrompt / standards / ageRangeStart / ageRangeEnd`——一个不多、一个不少。`type` 只用上游五个枚举值（`CONCEPTUAL / PROCEDURAL / META / LANGUAGE / REPRESENTATIONAL`）。
2. **id 一律 `mtx_` 前缀**，与 base 的 `mt_` 不冲突；base 一个字节都不改。
3. **domain 复用 Marble 数学既有 12 个域**，不新造域（否则星图的缕数会漂）。
4. **码优先**：每条主题至少认领 1 条**真实存在**的 CCSS 高中数学课标码（先有码再写 topic，不是先写 topic 再找码凑）。
5. **年龄轴**：G9 = 14-15 / G10 = 15-16 / G11 = 16-17 / G12 = 17-18。
6. **接缝不断头**：每个根话题必须有一条指向 base `mt_` 的边；进一步要求**每条扩展主题都能沿前置一路走回 base**。
7. **梯度锚**：base 的 `Trigonometry basics` 上界 15 岁，所以凡 hard 依赖它的主题一律 15 岁起，不许 14 岁起。

---

## 4 规模

| 项 | 值 |
| --- | --- |
| 主题 | **169**（`mtx_` 前缀；含 D-759 的 65 条预科细条目） |
| 先修边 | **329**（hard 224 / soft 105） |
| 带接缝边的主题 | 40（接缝边 48 条） |
| 可回溯到 base | 169 / 169 |
| CCSS 高中数学码认领 | **185 / 185**（100%） |
| 预科锚点认领（AP / IB） | **31 / 31**（AB 15 · BC 5 · Precalc 6 · IB 5，D-340） |
| 中国课标条目认领 | 0 / 157（本层已不挂中国锚点） |
| 按域 | Algebra 99 · Geometry 48 · Probability 8 · Number Representation & Place Value 6 · Data & Statistics 6 · Mathematical Thinking 2 |
| 按年级 | G9 22 · G10 40 · G11 55 · G12 52 |
| 合并全图 | 2,339 主题 / 4,632 边（八科合计） |
| base 是否改动 | 未动（1,810 / 3,796，sha 一致） |

**G12 涨到 15 条是第三批预科内容顶上来的**：CCSS 高中课标本身不按年级分（只有 HS 整体），本项目按常见教学序列（Algebra I → Geometry → Algebra II → Precalculus）估的年级归属；而微积分不在 CCSS 里，所以 G12 自然薄。这一栏是**教学序列标签，不是课标规定**，页面上引用时应这么写。

### 4.1 锚点池：CCSS 185 条 + 预科 31 条（D-338 / D-340）

**事实前提**：Marble 上游那 21 套课标（CCSS 数学 503、UK 国家课程 1,117、ACARA v9 620、安大略数学 2020 465、NCERT 三套……）**全部止于高中毕业线**。用 `derivativ|instantaneous|differential calculus`、`dot product|scalar product|3-D coordinate`、`mathematical induction` 三类关键词扫全池，命中分别是 0 / 0 / 0（唯一命中是英国 KS3 **物理**的 "Forces as Vectors"）。所以导数、三维向量、数量积、数学归纳法不是"切法不同"，是整体缺席。

**处置**：新增自立锚点池 `data/marble_hs/standards_precollege.json`，按公开大纲的**单元编号**建锚，条目短名自写（不复制大纲原文，也不虚构官方细目号），`code` 形如 `<curriculum>:<unit>/<slug>`：

| slug | 依据 | 提供哪些锚 |
| --- | --- | --- |
| `ap-calculus-ab` | AP Calculus AB CED (2020) | Unit 1 极限与连续 / Unit 2 导数定义与法则 / Unit 3 链式法则 / Unit 4 变化率语境 / Unit 5 单调极值最值 / Unit 6 原函数·累积·基本定理 / Unit 7 微分方程与 logistic / Unit 8 面积体积与平均值（15 条） |
| `ap-calculus-bc` | AP Calculus BC CED (2020) | Unit 9 参数·极坐标·向量值函数 / Unit 10 收敛判别与泰勒（5 条） |
| `ap-precalculus` | AP Precalculus CED (2023) | Unit 1 多项式与有理函数 / Unit 2 指数对数 / Unit 3 三角与极坐标 / Unit 4 参数·向量·矩阵（6 条） |
| `ib-math-aa-hl` | IB DP Math AA HL (2021 首考) | T1 数学归纳法 / T3 点积与投影 / T3 三维向量 / T3 直线与平面方程 / T3 叉积（5 条） |

对应关系：三个导数话题 → AP Calculus AB（`cal_deriv_def` 另留 `F-IF.6` 平均变化率作 CCSS 侧的部分锚）；`v2_dot`、`v3_coords`、`v3_ops`、`v3_app` → IB AA HL 的 T3；`sq_induction` → IB AA HL 的 T1。**扩展层现在 169 / 169 条都有非中国锚点，`cn-hs` 认领数归 0。**

为什么 3D 向量和归纳法只能用 IB 而不是 AP：AP Calculus BC 的 Unit 9 是**平面**向量值函数（运动学），没有三维坐标与平面方程；AP Precalculus 的向量单元不含点积。北美 K-12 体系里这两块本就不教，IB AA HL 是唯一在高中阶段覆盖它们的公开大纲（北美私立/国际学校普遍开设）。

**第三批（D-340）把预科从「锚点」做成「内容」**：池子扩到 31 条码（AP Calculus AB 全 8 单元 15 条、BC 的 Unit 9–10 共 5 条、AP Precalculus 四单元 6 条、IB AA HL 5 条），并新增 15 条主题把 AP 大纲的主要单元填上：

| 支线 | 新主题 | 年龄 |
| --- | --- | --- |
| 极限 → 连续 | 极限的估计、连续性与介值定理 | 15-16 / 16-17 |
| 微分 → 反演 → 方程 | 原函数与不定积分、斜率场与可分离方程、指数与 logistic 模型 | 16-18 |
| 累积 → 基本定理 → 应用 | 累积与定积分、微积分基本定理、面积与体积、平均值与净变化 | 16-18 |
| 参数 / 极坐标 / 运动 | 参数方程、极坐标、向量值函数与平面运动 | 16-18 |
| 级数 | 无穷级数收敛判别、幂级数与泰勒 | 17-18 |
| 线性 | 行列式与线性变换 | 16-17 |

**年龄轴的上界是 18，不是 19**：G12 的年龄带是 17–18，AP 课程也在 16–18 内；18–19 已属大学一年级，闸门对 14–18 之外的年龄直接报错（本轮把 logistic 从 18-19 改回 17-18 就是被这道闸门拦下的）。

### 4.2 预科细条目：31 个单元锚从「一单元一条」拆到「一单元 2–5 条」（D-759）

第三批（D-340）把预科做成了 26 条**大伞**：31 个单元锚里 27 个只被 1 条主题认领，单元页上看不出细节。D-759 另立账本 `scripts/marble_precollege_topics.py`（在 `author_marble_hs.py` 里 `TOPICS += TOPICS_PRE` 并入），按单元把伞拆成细条目：

| 大纲 | 单元锚 | 拆后认领次数 | 细条目举例 |
| --- | ---: | ---: | --- |
| `ap-calculus-ab` | 15 | 47 | U6 累积：黎曼和与 Σ 记号、定积分性质、累积函数；U6 基本定理：变上限求导、用原函数求值 |
| `ap-calculus-bc` | 5 | 16 | U9 参数：参数曲线一阶/二阶导、弧长与速率；U10：几何级数与 p 级数、比较/比值/积分判别、交错级数与误差界、泰勒多项式、收敛半径、拉格朗日余项 |
| `ap-precalculus` | 6 | 18 | U1：多项式端行为与零点、多项式/分式不等式的符号表；U4：向量加减与数乘、方位角与合力、消参、矩阵运算与逆、用矩阵解线性方程组 |
| `ib-math-aa-hl` | 5 | 21 | 计数原理与排列组合、二项式定理及其归纳证明、强归纳与不等式归纳、点积在几何与做功、空间直线方程、平面法式与距离、线面交与夹角、叉积与面积体积 |

口径：字段与 `TOPICS` 元组完全同构；域仍复用 12 域（微积分归 Algebra、向量与参数极坐标归 Geometry、计数归 Probability、强归纳归 Mathematical Thinking）；每条只挂预科池里真实存在的单元码；细条目一律以「指向本单元大伞」的先修边挂回主图，**根话题与接缝不变**（接缝主题仍 40 条、接缝边仍 48 条）。31 条锚现全部 2–5 条认领，条目侧共 102 次认领。

**判域账本同步**：`marble_hs_view.py` 的 `MANUAL` 为这 65 条逐条补了人教A版五册对位——导数族在选必二第五章、空间向量族在选必一第一章、计数族在选必三第六章判「有」；定积分、级数、极坐标/参数方程、矩阵、二阶导与中值定理判「无」（2019 版五册不编，属**超纲**不是漏编）；教材出现记号但没有对应节的判「形有」。覆盖表因此从 104 条（有 66／形有 8／初中 13／无 17）变成 **169 条（有 85／形有 19／初中 13／无 52）**，每行新增 `track`（`hs` 83 条带 CCSS 高中码、`pre` 86 条只挂预科锚），页面上写明「pre 段的『无』是超纲不是漏编」。
---

### 4.3 六个零条目域：只做跨域点名，不新造条目（D-762）

测量 / 分数 / 乘除 / 加减 / 计数 / 比与比例这 6 个域高中段 0 条，是**域边界**不是缺口：上游本身就是早期闭域（计数止 9 岁、测量/分数/乘除/加减止 13 岁、比与比例止 14 岁），高中形态被别的域以别的名义收下，CCSS 数学 185 码 `used 185 / unused 0`。覆盖页只做标注——测量 3 条（几何 3）、比与比例 5 条（几何 5）、分数 2 条（代数 2）、乘除 4 条（代数 2 · 数的表示与位值 1 · 几何 1）、加减 3 条（代数 3）、计数 4 条（概率论 4），合计 21 条点名；条目、边、四态计数一律不动。

### 4.4 G9–G12＋预科带并进 12 个子分支：覆盖页不再单开一带（D-763）

`marble-cover.html` 的一级单元从 Marble 的 12 个域换成 `docs/math-taxonomy.md` 的 12 个子分支，Marble 域降为节内小节；原来单开的第 13 个 tab「G9–G12 ＋ 预科」撤掉，169 条按归属落进各自子分支节尾。

归属三步：先看条目挂的我方节（`MT.iter_subs()` 的 `hs_sections` 现建 `sec2sub`，覆盖 113 节）；挂多个节且跨子分支时，`HS_SUB` 显式表优先、否则多数票；没节的按 `HS_SUB` 概念族点名，最后按域默认。

| 子分支 | 3–15 条 | G9–12＋预科条 | 有·形有·G7–9 已编·无 |
| --- | ---: | ---: | --- |
| 数学思维与推理 | 50 | 2 | 2 · 0 · 0 · 0 |
| 算术 | 234 | 4 | 2 · 1 · 1 · 0 |
| 数论 | 0 | 0 | 0 · 0 · 0 · 0 |
| 初等代数 | 31 | 39 | 24 · 6 · 7 · 2 |
| 线性代数 | 0 | 13 | 7 · 0 · 0 · 6 |
| 几何 | 141 | 30 | 19 · 5 · 5 · 1 |
| 解析几何 | 0 | 12 | 6 · 0 · 0 · 6 |
| 微积分 | 0 | 48 | 10 · 7 · 0 · 31 |
| 微分方程 | 0 | 6 | 0 · 0 · 0 · 6 |
| 组合数学 | 0 | 3 | 3 · 0 · 0 · 0 |
| 概率论 | 14 | 6 | 6 · 0 · 0 · 0 |
| 数理统计 | 44 | 6 | 6 · 0 · 0 · 0 |

5 个子分支（线性代数、解析几何、微积分、微分方程、组合数学）3–15 岁侧本来就是空的，并进来之后才有人；只剩数论两带皆空，页面上写明它只是登记位。四态合计仍 85·19·13·52，`track` hs 83 / pre 86。Marble 侧不设初中/高中：只按 ageRange 写年龄，grade ＝ 年龄 − 5（G1 ＝ 6 岁、G9 ＝ 14 岁、18 岁 ＝ 预科），所以两带叫 PreK–G10 与 G9–G12＋预科；四态里的「G7–G9 已编」指我方七–九年级那几册已编过，不是 Marble 有「初中」这一层。

## 5 四道闸门（`scripts/validate_marble_hs.py`）

| 闸门 | 检查什么 |
| --- | --- |
| `schema` | 字段集严格等于上游 12 字段；`type` 在枚举内；年龄落在 14-18；`evidence` 非空；`assessmentPrompt` 必含 `{{name}}`；`description` ≥ 40 字符；每个 `standard` key 真实存在——`ccss-math:` 必须是 High School 码，其余必须是预科池里登记过的 slug+code |
| `graph` | id 唯一且不撞 base；前置必须存在；**合并全图**跑 Kahn 拓扑（无环）；hard 边年龄不倒序 |
| `codes` | 反向报告 185 条码里哪些没人认领（现在 0）；预科池逐 slug 报认领数；`cn-hs` 认领数应为 0 |
| `seam` | 根话题必须带 base 边；无孤立点；每条主题可沿前置走回 base |

当前输出：`gates: OK`，`exit=0`。

### 一次真实的失败→校准（记下来，别再改回去）

首版把 hard 边规则写成"前置 `ageRangeEnd` ≤ 本主题 `ageRangeStart`"，跑出 16 条违规。改用 base 自身校准：2,162 条 hard 边里 **0 条倒序**、**1,264 条同带或重叠**（前置起点 ≤ 本文起点）、898 条严格先后。

> 上游的真实口径是 **前置 `ageRangeStart` ≤ 本主题 `ageRangeStart`**，允许同带内相连。

据此改写闸门；同时把"非末端却 unlock nothing"从 error **降级为合法叶子**（上游本来就有大量叶子），并把联通性检查升级成"每条扩展主题必须能走回 base"。

---

## 6 叶子分诊登记（17 条，已判，不是漏连）

闸门报 `leaves 17`。逐个判过，全部是**支线末端**，不再补边：

| id | 年龄 | 判定 |
| --- | --- | --- |
| `mtx_a_ineq_two_var` | 14-15 | 二元不等式只到画半平面；线性规划不在 CCSS，无后续码 |
| `mtx_n_complex_roots` | 17-18 | 末端（代数基本定理） |
| `mtx_g_geo_model` | 16-17 | `G-MG` 是应用域，建模即收口 |
| `mtx_trig_model` | 16-17 | 周期建模收口 |
| `mtx_trig_inverse` | 16-17 | 反三角解方程，无后续码 |
| `mtx_trig_identity` | 17-18 | 末端 |
| `mtx_d_experiment` | 17-18 | 末端（统计推断收口） |
| `mtx_p_decision` | 17-18 | 末端（期望决策收口） |
| `mtx_cal_deriv_apply` | 17-18 | 导数应用是微分支的末端（第二批） |
| `mtx_v3_app` | 16-17 | 空间向量应用是向量支的末端（第二批） |
| `mtx_cal_continuity` | 16-17 | 介值定理本身是存在性结论，不再向下展开（它的下游是导数，已连 `cal_deriv_def`） |
| `mtx_cal_int_apply` | 17-18 | 面积/体积是积分的应用收口 |
| `mtx_cal_int_avg` | 17-18 | 平均值与净变化是解读收口 |
| `mtx_cal_logistic` | 17-18 | logistic 是微分方程建模的终点 |
| `mtx_calc_polar` | 16-17 | 极坐标是表示法终点（极坐标求面积归在积分应用支） |
| `mtx_calc_vec_motion` | 17-18 | 平面运动学收口 |
| `mtx_ser_power` | 17-18 | 泰勒展开是级数支的末端 |
| `mtx_calc_matrix_det` | 16-17 | 行列式是线性变换的度量终点 |

**第三批新增的 9 条里判出 2 条真漏连**（不是为压叶子数）：`cal_deriv_def ← cal_continuity`（hard，可导必连续，反例全是间断点）、`calc_vec_motion ← calc_param`（soft，位置向量就是路径的参数化）。补完叶子 19 → 17。

--- | --- | --- |
| `mtx_a_ineq_two_var` | 14-15 | 二元不等式只到画半平面；线性规划不在 CCSS，无后续码 |
| `mtx_fn_graph_exp_log` | 16-17 | 作图技能，后续码（S-ID 拟合）走的是参数与比较，不依赖作图 |
| `mtx_fn_exp_vs_poly` | 16-17 | 比较结论本身是分析终点 |
| `mtx_g_geo_model` | 16-17 | `G-MG` 是应用域，建模即收口 |
| `mtx_trig_model` | 16-17 | 周期建模收口；三角恒等不从建模来（它的前置是单位圆） |
| `mtx_trig_inverse` | 16-17 | 反三角解方程，无后续码 |
| `mtx_n_complex_roots` | 17-18 | 末端（代数基本定理） |
| `mtx_g_conics` | 17-18 | 末端 |
| `mtx_d_experiment` | 17-18 | 末端（统计推断收口） |
| `mtx_p_decision` | 17-18 | 末端（期望决策收口） |
| `mtx_trig_identity` | 17-18 | 末端 |
| `mtx_cal_deriv_apply` | 17-18 | 导数应用是微积分支的末端（D-335 第二批） |
| `mtx_v3_app` | 16-17 | 空间向量应用是向量支的末端（D-335 第二批） |

第一轮分诊从 39 条叶子补到 11 条，新增 29 条边全部是**数学上成立的**前置（例：`g_proof_congruence ← g_defs`（证明只能引用已建立的精确定义）、`p_conditional ← d_two_way`（条件概率直接从双向频数表读出）、`trig_inverse ← fn_inverse`（反三角是受限域上的反函数）、`p_random_var ← p_perm_comb`（计数的结果才谈分布））。没有为压数字凑边。

---

## 7 许可分层（已进公开仓库）

| 层 | 文件 | 许可 |
| --- | --- | --- |
| 数据层 | `data/marble_hs/*.json`、`data/derived/marble_hs_*.json` | **ODbL-1.0**（属 Marble 数据库的衍生，须同开） |
| 文字层 | `name` / `description` / `evidence` / `assessmentPrompt` / 边 `reason` | **CC-BY-SA-4.0** |
| 脚本 | `scripts/author_marble_hs.py` 等 | MIT（项目自建代码） |

与 `NOTICE` 第 3 条同构，见该文件。**注意**：`ODbL` 的传染性只覆盖数据库衍生，不覆盖教材侧数据——这正是扩展层独立成文件的原因。

---

## 8 怎么跑

```powershell
$py = "E:\Github\EduAtlas_JiaoYuXingTu\.venv\Scripts\python.exe"
& $py scripts\author_marble_hs.py      # 写两份 JSON（内容唯一权威源是脚本里的账本）
& $py scripts\validate_marble_hs.py    # 四道闸门，必须 gates: OK
& $py scripts\build_marble_hs.py       # 合并索引 + 码→主题映射 + 重算年龄覆盖图
```

这三步已接进 `scripts\build_all.py`（在"页面·教育星图"之前），日常只跑 `& $py scripts\build_all.py` 即可；单跑上面三行用于改内容时的快速回路。

**改内容只改账本**，不要手改 `topics_hs.json`（否则与账本脱钩，下次重跑被覆盖）。

---

## 9 星图接入（D-321，已完成）

`output/web/map3d-pair.html` 的右盘（星系·海外版）已从 3–15 岁 13 环扩到 **3–18 岁 16 环**，并把扩展层读进来。

| 改动点 | 位置 | 做法 |
| --- | --- | --- |
| 环数 | `build_pair.py` `MB_A0/MB_A1` | 3–18 共 16 环，`DR_MB = (OUTER-R0)/15` |
| 螺旋螺距 | `TW_R` | **锁死 D-205 的旧值** `0.072/((596-96)/12)`，不从新环距反推——否则人教盘会跟着多拧 25% |
| 数据 | `build_marble_galaxy.build_payload(with_hs=True)` | 只 `build_pair` 传 True；单盘 `_legacy` 与其它页面仍只读上游 |
| 上界环 | `ghost` | 3–17 岁都有起点，18 岁只有上界 → ghost 从 2 环降到 1 环 |
| 归属标识 | 刻度色 / 图例 / 卡片 | 14–18 岁刻度转暖色（`hsRings`）；图例「高中扩展层 N 条（自建 · 非上游）」，N 取 `meta.mb.hs`（现 104）；星点卡片与悬停提示写「高中扩展层（自建 · 非 Marble 上游）」 |

**盘上实测**：104 颗星落在第 11–15 环（14–18 岁），扩展层 210 条边全部落在盘内为引力（内部 162 + 接缝 48），跨科索条数不变（153）。合并后右盘 1,627 点 / 341 星团，引力 3,386 条。

**顺带修掉一个旧问题**：两盘的「口径行」在 1440 宽下原来会画出视口（人教版那行从左侧被切掉），原因是按盘心居中、不量宽度。改成 `fitText()` 按"离最近边界的距离"缩字号（最小 8.5px），只缩不截，口径行里的数字一个不少。

**未做的**：人教盘仍只到 15 岁（18 册 + 幼儿园 3 环），高中段没有对应册可摆——`raw_material` 里有 39 册高中教材 PDF 但尚未抽取成册页，这是另一条线。

---

## 10 还没做的（明确记着，别当成已完成）

- **`build_all.py` 已加步（52 步）**：`数据·高中扩展层 → 数据·扩展层闸门 → 数据·扩展层合并`，排在一切页面之前；闸门失败会中止整条链（链条本来任一步失败即停），所以扩展层不合规时 `map3d-pair` 不会更新。
- **覆盖率页 / 领域对照页仍只讲上游**：`marble-cover.html`、`build_marble_coverage.py` 的数字仍是 514 条数学（上游口径），未并入扩展层。这是有意的——那两页是"上游覆盖到哪"的账，扩展层进不进要单独定口径。
- ~~中国高中侧仍只能单边~~ **已做（D-330）**：高中数学课标已抽成 **157 条"内容要求"**（必修 93 / 选择性必修 64），与 `mtx_` 主题做了双向对照，账本与结论在 `docs/cn-hs-map.md`、数据在 `data/derived/cn_hs_map.json`。第一轮（77 条时）：52 条主题有课标对应、25 条没有、课标 79 条 Marble 完全没有。第二轮补了 12 条（D-335：等差/等比数列之外的等差项、数学归纳法、导数三段、平面向量基本定理与数量积、空间向量三段、直线与方程、正态分布），现在 89 条里 **64 条有对应**，课标独有降到 **44 条**（剩下的主要是必修的集合、常用逻辑用语、立体几何位置关系，以及选修 A–E 未抽的部分）。**选修 A–E 未逐条抽**，所以那 79 条只能说"必修/选必没有"。
- **对照还没上站**：`docs/cn-hs-map.md` 目前只是文档，没有像 `marble-curriculum.html` 那样的静态页。要上站得先定口径（页读 77 还是 157、公式残缺条目怎么展示）。
- **其余科目**：科学（NGSS 高中 PE 约 60 余条**不在上游仓库**，需另抓）、英语（CCSS ELA 9-10/11-12 共 230 条码已在仓库）、历史公民（C3 的 `D1.1.9-12` 类码已在仓库但被引 0 次）。按用户决策，先只做数学。
