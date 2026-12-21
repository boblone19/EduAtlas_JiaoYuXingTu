# 初中数学（人教 2024 版）七上 pilot：把「教材 → 概念 → 课标 / Marble」这条链接到七年级

> 一句话结论：**七上这一册能接进现有的概念层与四象限桥，而且不用改小学任何一步**；但它只消化 `mid_unbridged` 87 → **80**。
> 剩下 80 条的主体是八上–九下内容（勾股、三角比、全等、一次/二次函数、箱线图、散点、韦恩图…），不是七上该补的缺口。
> 换句话说：**要吃饱，得铺 6 册；铺 1 册只能证明管道通，不能证明缺口小。**

## 一、这一册为什么不能直接用小学脚本

`scripts/extract_math.py` 是照小学版面写的，两处硬伤在初中直接失效（实测，不是推测）：

| 失效点 | 小学版面 | 初中版面 | 跑小学版的后果 |
| --- | --- | --- | --- |
| 目录层级 | 「一 观察物体 1」，序号是单个汉字 | 「第一章 有理数」+「１．１ 正数和负数」，两级、全角数字 | 33 条全挤成 `kind=practice`、`no=None`，章和节平铺成一张表 |
| 例题编号 | 画在徽章图形里（要数 drawing） | 排版文本「例１」；几何章只写「例」，不编号 | 例题标记 **0 个**，概念层无法按例题生成 |
| 练习题 | 「练习 1.1」是文本 | 「练习」标题是装饰图形，**文本层里根本不存在** | 全书只抽到 1 条练习板块 |

所以另写了 `scripts/extract_math_junior.py`（不改小学脚本），它做四件事：

1. 认「第X章 / X.Y / 阅读与思考 / 数学活动 / 小结 / 综合与实践」两类层级；
2. 例题两种写法都认：`例１`（norm 后匹配，编号是全角）、`例 如图…`（靠原串空格区分「例如」）；
3. 输出两套结构：`outline.json`（章→节，人读）+ `units.json / units/<uid>.json / meta.json`（**兼容小学 schema**，章=unit、节=section、例题带 printed/pdf_page），这样 `build_math_knowledge.py`、`build_concepts.py`、桥全都不用改一行；
4. 练习题抽不到就不编：`practices` 留空并在文档里写明原因。

## 二、七上跑出来的版面事实

| 项 | 数 | 备注 |
| --- | --- | --- |
| 章 | 6 | 有理数 / 有理数的运算 / 代数式 / 整式的加减 / 一元一次方程 / 几何图形初步（2024 版七上确有第 6 章，不是旧版 4 章） |
| 小节（目录条目） | 38 | 其中课时节 **15**（2+3+2+2+3+3），其余是 23 个旁栏板块 |
| 例题 | **64** | 几何章 2 条无编号（`label=null`），60 条有编号 |
| 正文 | **100,996 字** | 目录页 pdf4，偏移 +6 |
| 练习板块 | 1 | 「练习」标题不在文本层，见上表 |

过程中修掉三个真问题（都写进脚本注释，防复发）：

- **页码是全角数字**：`re.fullmatch(r"\d{1,3}", texts[-1])` 对「１」不成立 → 「第一章 有理数 １」整行被当成续行丢掉，整章消失。
- **页眉「目 录」污染续行缓存**：折行名字要攒前缀（「综合与实践 设计学校田径运动会」+「比赛场地 １８９」），但页眉也走这条路，把下一条整成「目录第一章有理数」。
- **「小结」吃书末附录**：最后一章的「小结」没有下一节可夹，一路读到 p195（12 页，大半是附录）。旁栏板块统一限 6 页，并标 `span_clamped=true` 说明这是估的。

## 三、概念层：39 条，全部带页与例题依据

`data/knowledge/math-g7a/unit_goals.json`，按小学同一口径手写：一条一句「会/能…」，`from` 必须带例题号+印刷页，几何章写「正文（p）」或「例（p）+图号」。

- 粒度：**停在「一节能做的事」**，不按每个小问拆。七上 39 条 / 15 课时 ≈ 2.6 条每节，与小学「每册 15–22 条」的密度同量级（初中一册信息量本来就大一倍）。
- 全库概念：math 225 → **264** 条（总 546）。桥要按 `grade` 做学段过滤，所以 `build_concepts.py` 的 `AGE` 必须从 1–6 扩到 7–9（12–13 / 13–14 / 14–15），否则 `age_start/age_end` 是 `None`，`mid_unbridged` 永远对不上。
- 顺手修的类型坑：manifest 里 `grade` 是字符串 `"7"`，写进 `meta.json` 会与小学的 int 混比（`TypeError: '<' not supported`）。extractor 里转 int。

## 四、桥：两道闸，只开一道等于没开

七上概念进库后，`mid_unbridged` **87 → 87**，一条没动。原因不是教材没编，是桥的两道闸都关着：

1. **Marble 侧**：`state` 只有 `has` 才算「有」，而 87 条的 `state` 全是 `none/form`，`ours` 为空。教材编了也没人告诉桥。
2. **课标侧**：`part == "初中"` 时脚本直接判 `out_of_scope`（原文注释：等初中概念层建好再接）。七上就是「初中概念层」。

### 具体做了三步

| 步 | 动作 | 效果 |
| --- | --- | --- |
| ① 回填 18 条判读 | 7 条判 `has`（带 ours 概念 id + 页码理由），11 条判 `form`（部分覆盖，理由写清「哪部分在七上、哪部分在八上/七下」） | `mid_unbridged` 87 → 80 |
| ② 课标闸改成动态 | `part=="初中"` 且该学段**一条概念都没有**才判 `out_of_scope` | 第四学段 137 条首次有判定：both 27 / kb_only 71 / kb_unmatched 39 |
| ③ 补初中术语 15 个 canonical | 有理数、相反数、绝对值、乘方、科学记数法、四舍五入、代数式的值、整式、同类项、解方程步骤、一元一次方程、棱柱棱锥、两点确定一条直线、角平分线与余补角、尺规作图 | kb_unmatched 53 → 43，Marble both 209 → 211 |

### 七上真正「has」的 7 条（mid_unbridged 消化量）

| Marble 条目 | 七上依据 |
| --- | --- |
| Sign Rules for Multiplication | 2.2 乘法与除法，例1–例4（p39–p44） |
| Adding and Subtracting Integers | 2.1 加法法则（例1 p27、例2 p29）、减法转加（例4 p31、例5 p32） |
| Absolute value as distance | 1.2 绝对值定义（例4 p13） |
| Powers of Ten Notation | 2.3 科学记数法（例5 p55） |
| Collecting Like Terms | 4.2 合并同类项（例1 p96） |
| Expressions & Equations Vocabulary | 3.1（例2 p71）、4.1（例1 p90、例2 p92）、5.1（例1 p113）；不等式不在七上 |
| Solving Linear Equations | 5.2 移项/合并（例1 p120、例3 p123）、去括号（例5 p125）、去分母（例7 p128） |

### 判 `form` 的 11 条为什么不能算 has

举三条最能说明口径的：

- **Square and cube numbers**：七上只有乘方与幂，平方根/立方根在八上「实数」。条目要求 `associated real roots` → 只能 `form`。
- **Ruler and compass constructions**：七上只有「作一条线段等于已知线段」（例 p165）；条目要的是垂直平分线、过点作垂线、作角平分线（八上）。
- **Understanding angles (age 11+)**：七上有角的和差、角平分线、余角补角，条目要的「对顶角 / 同一点处角和 360°」在七下相交线。

另有 3 条判「不补」，原因是**切片口径差**而非内容差：`Numbers on a number line`（Marble 写成「选工具」宽口径，含百数表）、`Drawing perspective views`（教材是正/左/上三视图，不是等轴测）、`Fluent addition and subtraction (age 9+)`（多位整数竖式，三上已编）。

## 五、当前四象限读数（2026-12-21 重建）

| 侧 | 读数 |
| --- | --- |
| 课标 220 条 | both **102** / kb_only **75** / kb_unmatched **43**（原 75 / 4 / 4 + 初中 137 条全部 out_of_scope） |
| Marble 514 条 | need **1** / both **211** / marble_only **118** / mid_unbridged **80** / covered_no_kb **104** |

`need` 仍是 1（`Solving problems with measurement conversions`，见补丁卡文档），说明这一轮没有因为放闸而制造新的「必补」。

## 六、下一步的三条路（按性价比排）

1. **铺七下（`math-g7b`）**：同一脚本、同一口径，只需写 `unit_goals`。七下含「相交线与平行线」（对顶角、平行线性质）与「实数」（平方根、立方根），能把上面判 `form` 的 3–4 条变成 `has`，并能接住 `Angles with parallel lines`、`Congruent triangles` 的一部分。
2. **再铺八上/八下**：勾股、全等、一次函数一次到位，`mid_unbridged` 预计能掉到 40 以下；九上（二次函数、相似、三角比）最后一波。
3. **语文/英语暂不动**：没有 Marble 对照物，做了也判不了缺口 —— 与你之前的判断一致。

## 七、可复现命令

```powershell
python scripts\extract_math_junior.py math-g7a     # 版面事实
python scripts\build_math_knowledge.py math-g7a    # 知识点层（例题/section）
python scripts\build_concepts.py                   # 概念层（含 7 年级）
python scripts\build_marble_curriculum_map.py      # 四象限
```

产物：`data/derived/math/math-g7a/{outline.json, units.json, units/*.json, sections/*.json, knowledge_index.json}`
