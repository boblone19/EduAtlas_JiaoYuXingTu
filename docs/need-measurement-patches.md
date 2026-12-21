# 三条测量类 need 的补丁卡

`data/derived/marble_curriculum_map.json` 里 514 条 Marble 数学条目按四象限分开后，只有 **3 条 `need`**（有课标支撑、教材层没落实），全部落在 Measurement 域。这三条是真要动手的地方，所以逐条拆到「补什么动作 / 插在哪 / 怎么算达标 / 不补什么」的粒度。

## 先说一条判定规则：need ≠ 教材没编

Marble 条目 state=`form` 的含义是「课标要、教材层没落实」，它**不区分**下面三种完全不同的原因。补课之前必须先分清，否则会把「我方抽取漏了」当成「教材缺内容」，白补一遍。

| 类型 | 特征 | 处理 |
| --- | --- | --- |
| A 教材真没编 | 教材原文里搜不到对应动作或单位 | 补课（插单元、写达标标准） |
| B 教材编了、概念层没抽到 | 教材原文有原话，`concepts.json` 里没有这一条 | 补抽取（补概念条），不动课 |
| C Marble 段位错位 | 内容我方有，但 Marble 把它切在学前或别的年龄带 | 不补，在映射里注明 |

三条 need 的实际成分：**1 条是 A（决策型换算）、1 条是 A+B 混合（质量与容积）、1 条主要是 C（比较与排序）**。

| # | Marble 条目 | 年龄 | 我方判定 | 主要动作 |
| --- | --- | --- | --- | --- |
| 1 | Measuring length | 6–8 | C 为主 | 不补课；把「比较与排序」补成概念条，注明 Marble 段位错位 |
| 2 | Calculating with measurements | 7–10 | A+B | 补两条概念条（质量、容积）＋ 补一条规则（同类量才能加减） |
| 3 | Solving problems with measurement conversions | 10–12 | A | 补 1 个专题：混单位多步题里的「要不要先统一单位」决策 |

---

## 卡 1 · Measuring length（6–8 岁，PROCEDURAL，`mt_skYly2Qm01`）

**Marble 原句**
> Order three objects by length and compare the lengths of two objects indirectly using a third object.

**译**：把三个物体按长短排序；借第三个物体间接比较两个物体的长短（不靠尺直接读数）。

**我方现状（已编的部分）**

- 二上 第 5 单元「厘米和米」：认识长度单位厘米和米 / 认识线段 / 会用厘米、米判断和估计物体大约有多长。
- 二上 第 6 单元「身体上的尺子」：用身体上的「尺子」量长度（拃、步、庹）——这就是「借第三物间接比较」的雏形。

**缺的到底是什么**：单位、测量工具、估测都有了，**缺「不读数的比较逻辑」这一条**：三物排序、传递性（甲比乙长、乙比丙长 → 甲比丙长）、借第三物把两个不可直接并排的物体比出来。这三件事教材在用，但没有成为一条可考核的概念。

**插在哪**：不插新单元。在二上 第 5 单元之前补 1 课时「比一比：谁更长」，或者在「身体上的尺子」之后补 1 个活动。

**达标标准（可观察）**

1. 给三支铅笔，不翻到刻度面，能排出长短并说出依据。
2. 只用一根绳子，能比较课桌宽与窗户宽，并解释「因为绳子……所以……」。
3. 能判断推理：甲比乙长、乙比丙长，则甲比丙长。

**不补什么**：不补 Marble 的同名切片（`Measuring length (age 5+)`、`Measuring length (age 7+)`、`Measuring length and height` 等重复条目）；不要求非标准单位之间的换算。

---

## 卡 2 · Calculating with measurements（7–10 岁，`mt_6oxQPNLHNv`）

**Marble 原句**
> Measure, estimate, compare, add, and subtract lengths (m/cm/mm), mass (kg/g), and liquid volume/capacity (l/ml) using standard units, and solve one-step word problems (including multiplicative problems) involving mass or volume.

**译**：用标准单位对长度、质量、容积三类量做测量、估测、比较、加减，并解一步实际问题（含乘法型）。

**我方现状**

- 长度：齐。二上「厘米和米」、三上 第 3 单元「毫米、分米和千米」（含单位换算）。
- 质量：**教材有，概念层漏**。三上 第 4 单元「曹冲称象的故事」p32 原文：「克（g）、千克（kg）是生活中常用的表示物体质量的单位」，还有「我在盘秤、天平和电子秤上找到了『克』」。`concepts.json` 里这个单元只有一条「在故事里体会用等量代换称出很重的东西」，**质量单位与称量动作一条没抽**；全书 225 条数学概念里搜不到「克 / 千克 / 吨」。
  - 注：2024 新人教版把质量单位放在三上「曹冲称象」，旧版在二下「克和千克」——所以二下单元表里查不到「克和千克」不是漏册。
- 容积：**同样是教材有、概念层漏**。五下 第 3 单元「长方体和正方体」p38 原文：「容积和容积单位……计量容积一般用体积单位，有时也用容积单位 升（L）和 毫升（mL）」「1 升液体的体积就是 1 立方分米，1L=1dm³」。概念层这个单元只有 4 条（特征、表面积、体积、排水法），**容积与升/毫升一条没有**。

**缺的到底是什么**

1. 质量单位（克、千克、吨）与称量/估测动作成条 —— 补抽取。
2. 容积单位（升、毫升）与 `1L=1dm³` 成条 —— 补抽取。
3. **同类量才能加减**这条规则（「3 米 + 2 千克」为什么不能算）—— 教材没有明说，是真要补的一句话规则。

**插在哪**：不动课。前两条在 `concepts.json` 里给 g3a-u4、g5b-u3 补概念条（同时进补录层，桥会自动认）；第三条做成三上 第 3 单元换算之后的一个 10 分钟活动「哪些能相加」。

**达标标准**

1. 给一张含 g/kg、L/mL 的购物小票，能换算同类单位、算出总重与总量。
2. 能指出「3 米 + 2 千克」不能相加，并说明理由。
3. 能量出 1 升水倒入 1 立方分米容器刚好满，用这个事实解释 `1L=1dm³`。

**不补什么**：不补英制单位；不补 Marble 的 `Estimating mass`、`Estimating capacity` 这类重复切片（估测已在长度上做过，迁移即可）。

---

## 卡 3 · Solving problems with measurement conversions（10–12 岁，`mt_SqhXQhAEUf`）

**Marble 原句**
> Choose and sequence unit conversion and calculation in multi-step real-world measurement problems using decimals. Decide when quantities need a common unit, carry out the operations and interpret and check the result; the conversion procedure itself is covered in Converting measurement units.

**译**：在小数参与的多步实际问题里，决定「什么时候需要先统一单位」，排好换算与计算的顺序，算完能解释并检查结果（换算程序本身是另一条）。

**我方现状**：换算**程序**有 —— 三上「毫米、分米和千米」的长度换算、三下「图形的面积」的面积单位换算、五上五下的小数乘除、六下比例。缺的是**决策环节**：教材的换算是「题目给你单位、你按规则换」，不是「题目混着单位、你自己判断要不要换、换到哪个」。

**缺的到底是什么**：多步题里的两个动作 —— ①先判断「这些量要不要统一单位、统一到哪个」；②算完检查量级是否合理。这是真需要补的教学动作，不是抽取问题。

**插在哪**：五上「小数乘法 / 小数除法」之后补 1 个专题（2 课时）。素材用真实场景：装修用料（米/厘米/平方米）、行车油耗（升/千米）、快递计费（千克/克）。

**达标标准**

1. 给混单位多步题（如 1.2 米 + 45 厘米 + 0.8 米），能先说出统一到哪个单位、为什么，再算。
2. 能解释「为什么这道题必须统一单位，那道题不用」（同类量之间比较或加减才需要）。
3. 算完能做量级估算检查，并指出明显不合理的答案。

**不补什么**：不补 `Converting measurement units`（换算程序教材已有，属 both）；不补复合单位的物理换算（km/h、g/cm³）。

---

## 建议顺序

1. **卡 2 的补抽取**先做：改 `concepts` 补录层，重跑映射，`need` 从 3 条会往下掉（质量与容积被认上之后，卡 2 的判定会变成 both 或 partially）。这一步成本最低、连带修掉悬空引用。
2. **卡 3 的专题**是真补课，写进教材改造清单。
3. **卡 1** 只补一条概念 + 注记，不排课。

执行完 1 之后需要重跑 `python scripts/build_marble_curriculum_map.py`，本文件的判定表会跟着变（判定依据以重跑后的 `data/derived/marble_curriculum_map.json` 为准）。
