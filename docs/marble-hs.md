# Marble 高中扩展层（Mathematics · Grade 9-12）

**一句话**：Marble 上游的公开数据止于 15 岁（美式 G8 / 英式 Year 9 前段），本项目在 `data/marble_hs/` 下按同一 schema 写了一层 **Grade 9-12 数学**（77 条微知识点 / 142 条先修边 / 认领 CCSS 高中数学全部 185 条课标码），**上游 base 一个字节不改**。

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
| 主题 | **77**（`mtx_` 前缀） |
| 先修边 | **142**（hard 117 / soft 25） |
| 带接缝边的主题 | 38 |
| 可回溯到 base | 77 / 77 |
| CCSS 高中数学码认领 | **185 / 185**（100%） |
| 按域 | Algebra 35 · Geometry 24 · Number Representation & Place Value 6 · Data & Statistics 6 · Probability 6 |
| 按年级 | G9 22 · G10 27 · G11 23 · G12 5 |
| 合并全图 | 1,887 主题 / 3,938 边 |
| base 是否改动 | 未动（1,810 / 3,796，sha 一致） |

**G12 只有 5 条是正常的**：CCSS 高中课标本身不按年级分（只有 HS 整体），本项目按常见教学序列（Algebra I → Geometry → Algebra II → Precalculus）估的年级归属；而微积分不在 CCSS 里，所以 G12 自然薄。这一栏是**教学序列标签，不是课标规定**，页面上引用时应这么写。

---

## 5 四道闸门（`scripts/validate_marble_hs.py`）

| 闸门 | 检查什么 |
| --- | --- |
| `schema` | 字段集严格等于上游 12 字段；`type` 在枚举内；年龄落在 14-18；`evidence` 非空；`assessmentPrompt` 必含 `{{name}}`；`description` ≥ 40 字符；每个 `standard` key 真实存在且属 CCSS High School |
| `graph` | id 唯一且不撞 base；前置必须存在；**合并全图**跑 Kahn 拓扑（无环）；hard 边年龄不倒序 |
| `codes` | 反向报告 185 条码里哪些没人认领（现在 0） |
| `seam` | 根话题必须带 base 边；无孤立点；每条主题可沿前置走回 base |

当前输出：`gates: OK`，`exit=0`。

### 一次真实的失败→校准（记下来，别再改回去）

首版把 hard 边规则写成"前置 `ageRangeEnd` ≤ 本主题 `ageRangeStart`"，跑出 16 条违规。改用 base 自身校准：2,162 条 hard 边里 **0 条倒序**、**1,264 条同带或重叠**（前置起点 ≤ 本文起点）、898 条严格先后。

> 上游的真实口径是 **前置 `ageRangeStart` ≤ 本主题 `ageRangeStart`**，允许同带内相连。

据此改写闸门；同时把"非末端却 unlock nothing"从 error **降级为合法叶子**（上游本来就有大量叶子），并把联通性检查升级成"每条扩展主题必须能走回 base"。

---

## 6 叶子分诊登记（11 条，已判，不是漏连）

闸门报 `leaves 11`。逐个判过，全部是**支线末端**，不再补边：

| id | 年龄 | 判定 |
| --- | --- | --- |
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

**改内容只改账本**，不要手改 `topics_hs.json`（否则与账本脱钩，下次重跑被覆盖）。

---

## 9 还没做的（明确记着，别当成已完成）

- **视觉入口未接**：`output/web/map3d-pair.html` 与 `build_pair.py` / `build_marble_galaxy.py` / `build_marble_coverage.py` 都按 base 的 3-15 岁铺环（`DR_MB = (596.0-96.0)/12`，13 环）。要显示高中段，得加 15-18 岁的环并把扩展层读进来——环数与轴标签都要改，属独立一轮。
- **`build_all.py` 未加步**：扩展层目前没有页面消费，所以没进 41 步构建链。接入页面时再加，并把上面三个脚本按顺序串进去。
- **中国高中侧做不了双向对照**：`raw_material/senior-high-school/` 只有 39 册教材 PDF（语文 5、数学 16、英语 7、物理 6、化学 5），**没有高中数学课程标准（2017 年版 2020 年修订）**。没有课标只能做"北美高中单边"，无法做双向对照。要用中国侧，需先拿到课标原文。
- **其余科目**：科学（NGSS 高中 PE 约 60 余条**不在上游仓库**，需另抓）、英语（CCSS ELA 9-10/11-12 共 230 条码已在仓库）、历史公民（C3 的 `D1.1.9-12` 类码已在仓库但被引 0 次）。按用户决策，先只做数学。
