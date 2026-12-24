# Marble 高中扩展层 · English（Grade 9-12）

Marble 上游 `withmarbleapp/os-taxonomy` 的英语只有 **327 条、最深 14 岁**（Reading Comprehension /
Grammar & Punctuation / Writing Composition / Phonics & Word Reading / Speaking & Listening /
Vocabulary / Spelling & Word Study / Handwriting & Transcription / English Thinking 九个域）。
这一层按同一套字段与逻辑把英语补到 18 岁，锚点是 Marble 课标缓存里真实存在的 **CCSS ELA 9-12**。

配套：`scripts/author_marble_hs_english.py`（账本）· `scripts/validate_marble_hs.py`（四道闸门）
· `scripts/build_marble_hs.py`（合并索引）· `scripts/marble_hs_subjects.py`（科目注册表）
数学层口径见 `docs/marble-hs.md`；本文件的数字与 `data/marble_hs/` 下的生成物逐条对得上。

## 1 规模

| 指标 | 值 |
| --- | --- |
| 主题 | **88 条**（`data/marble_hs/topics_hs_english.json`） |
| 先修边 | **109 条**（hard 69 / soft 40；`dependencies_hs_english.json`） |
| 接缝 | 19 条主题各至少一条 `mt_` 边挂回上游 |
| 可回上游 | 88 / 88（图不断头） |
| 叶子 | 33 条（逐条登记在 §4） |
| 年级 | G9 19 · G10 24 · G11 25 · G12 20 |
| 锚点 | **ccss-ela 230 / 230**（零未认领） |
| 合并后 | 主题 1,810 → **2,002**；边 3,796 → **4,115**（含数学 104 条 / 210 边） |

域分布（复用上游 9 个域中的 6 个，不新造域）：

| 域 | 条数 | 对应条带 |
| --- | --- | --- |
| Reading Comprehension | 38 | RL 9·RL 11-12 9·RI 9-10 10·RI 11-12 10 |
| English Thinking | 17 | RH 5·RST 5·WHST 7（跨科读写） |
| Writing Composition | 15 | W 9-10 9·W 11-12 6 |
| Grammar & Punctuation | 6 | L 1-3 |
| Vocabulary | 6 | L 4-6 |
| Speaking & Listening | 6 | SL |

龄×域（起龄）：

| 域 | 14 | 15 | 16 | 17 |
| --- | --- | --- | --- | --- |
| Reading Comprehension | 9 | 9 | 11 | 9 |
| English Thinking | 3 | 6 | 5 | 3 |
| Writing Composition | 3 | 4 | 4 | 4 |
| Grammar & Punctuation | 2 | 1 | 2 | 1 |
| Vocabulary | 1 | 2 | 2 | 1 |
| Speaking & Listening | 1 | 2 | 1 | 2 |

## 2 锚点口径

1. **只用 CCSS ELA 的高中带**：`ccss-ela` 在 Marble 缓存里 1,028 条，`gradeLevel` 为 `9-10`（116）
   与 `11-12`（114）的共 **230** 条是这一层的全部锚点池，全部被认领。`6-12`（10 条）与 `CCR`（28 条）
   是跨年级锚标准，不当具体条目的锚点。
2. **英语不需要预科锚点池**。数学要在 `standards_precollege.json` 里自建 AP/IB 锚，是因为
   导数/空间向量/点积/归纳法在 CCSS 完全没有码；英语的 230 条高中码本身齐备，所以这一层
   认领的 slug 只有 `ccss-ela`（闸门对本科目只放行这一个 slug）。
3. **码的写法不统一，作者层统一补全**。`ccss-ela` 池里 Speaking & Listening 的 code 带全前缀
   （`CCSS.ELA-Literacy.SL.9-10.1`），其余条带是短码（`RL.9-10.1` / `W.9-10.1.a` / `L.9-10.1a`）。
   账本里一律写短码，`SL.` 开头由 `code_of()` 补 `CCSS.ELA-Literacy.` 前缀。
4. **同一技能的两个学段各立一条**。CCSS 的 9-10 与 11-12 是两组平行条目，所以「引用证据」
   「主题」「结构」等技能在 14 岁与 16 岁各有一条，中间是一条真实的前置边（14 → 16），
   而不是把两个学段合并成一条、在字段里塞一个 14-18 的宽区间。

## 3 闸门（`scripts/validate_marble_hs.py`，四道，逐科目跑）

| 闸门 | 判什么 | 本科目读数 |
| --- | --- | --- |
| schema | 字段集严格等于上游 12 字段；`subject` = English；id 带 `mtx_en_`；年龄 14-18；evidence 非空；`assessmentPrompt` 必含 `{{name}}`；description ≥ 40 字符 | 通过 |
| graph | id 不撞 base 也不撞数学层；前置存在；strength ∈ {hard, soft}；hard 边前置起龄 ≤ 本主题起龄；合并全图无环 | 通过（全局合并 2,002 点无环） |
| codes | 码必须在 `curriculum-standards.json` 真实存在，且必须落在本科目声明的 `ccss-ela` 高中带；反向报未认领 | **230 / 230**，0 未认领 |
| seam | 根话题必须有边回 base；无孤立点；每条都能沿前置走回 base | 19 条接缝，88/88 可回上游 |

## 4 叶子清单（33 条，逐条登记）

叶子 = 层内没有下游的条主题。英语的叶子多是**条带终点**（读完这一学段就到顶）或**跨科写作终点**，
不是漏连；第一轮分诊已补掉 9 条真漏连（见 §5）。

| 域 | 叶子 |
| --- | --- |
| Reading Comprehension | Allusions and Source Material(15) · Reading Literature at Grade 9-10 Complexity(15) · Reading Nonfiction at Grade 9-10 Complexity(15) · Impact of Author's Choices(16) · Whole-Work Structure(16) · Satire, Irony and Understatement(16) · Evidence in Complex Nonfiction(16) · Development of an Argument at 11-12(16) · Precise Meaning and Tone at 11-12(16) · Multiple Interpretations Across Adaptations(17) · Foundational Works of American Literature(17) · Reading Literature at Grade 11-12 Complexity(17) · Structural Effectiveness in Complex Nonfiction(17) · Rhetorical Features of Public Argument(17) · Premises and Evidence Sufficiency(17) · 17th-19th Century U.S. Documents(17) · Reading Nonfiction at Grade 11-12 Complexity(17) |
| Writing Composition | Drawing Evidence from Literary and Informational Texts(16) · Advanced Argument Writing(16) · Advanced Explanatory Writing(16) · Advanced Narrative Writing(17) · Writing Across a Range of Tasks(17) |
| English Thinking | Narrative Accounts in Content Areas(15) · Advanced Argument in History and Science(16) · Advanced Explanation in Content Areas(16) · Sustained Research in Content Areas(17) |
| Grammar & Punctuation | Usage as Convention(16) · Advanced Conventions: Hyphenation and Spelling(16) |
| Vocabulary | Figurative Language in Argument and Literature(16) · Academic Vocabulary for College and Career(17) |
| Speaking & Listening | Advanced Collaborative Discussion(16) · Evaluating Perspectives and Reasoning(17) · Advanced Presentation and Media(17) |

## 5 第一轮叶子分诊（补的 9 条边，都是真漏连）

| 边 | 强度 | 理由 |
| --- | --- | --- |
| Drawing Evidence ← 文学高级证据 | soft | 写分析只能引到「读」读出来的证据 |
| Drawing Evidence ← 信息类中心思想（11-12） | soft | 从非文学文本取证据要先找到中心思想 |
| 内容区研究写作 ← 历史源整合阅读 | soft | 研究写作从已整合的史料起步 |
| 内容区研究写作 ← 科学数据整合 | soft | 同一次研究要已整合的数据 |
| 内容区持续研究 ← 历史高级整合 | soft | 持续研究假定源已比较判过 |
| 内容区持续研究 ← 科学高级整合 | soft | 同上，技术结论已比较 |
| 多义与新鲜语言 ← 复杂文本词义 | soft | 读多义性要先能定夺词义 |
| 高级写作过程 ← 句法效果 | soft | 句法效果是修改时的动作 |
| 高级演讲 ← 延伸研究与综合 | soft | 报告发现依赖已综合的研究 |

## 6 盘上实测（2026-12-24）

- `output/web/map3d-pair.html` 1,407,594 B；右盘 **1,715 点 / 365 星团 / 引力 3,495**（跨科索 153），
  1,699/1,715 点有引力。
- 图例读数：**「高中扩展层 192 条（自建 · 非上游）」**（数学 104 + 英语 88）；右盘环 3-18 岁共 16 环，
  14-18 岁 5 环按暖色刻度标出（`hsRings`）。
- 英语这 88 条落在 Reading Comprehension / Writing Composition / Grammar & Punctuation /
  Vocabulary / Speaking & Listening / English Thinking 六个既有域里，星团、旋臂、配色都不需要新增分支。

## 7 复现

```
scripts/author_marble_hs.py            # 数学层（不变）
scripts/author_marble_hs_english.py    # 英语层
scripts/validate_marble_hs.py          # 四道闸门（逐科目 + 全局无环）
scripts/build_marble_hs.py             # 合并索引 + 年龄覆盖图
scripts/build_pair.py                  # 双星系页面（读合并索引）
```

`build_all.py` 的链条里这四步相邻（`数据·高中扩展层` → `数据·高中扩展层·英语` → `数据·扩展层闸门`
→ `数据·扩展层合并`），闸门失败会挡住后面的 `页面·教育星图（星系群）`。

## 8 许可

数据层（条目、边、码）随仓库以 **ODbL-1.0** 提供，文字层（description / evidence /
assessmentPrompt）以 **CC-BY-SA-4.0** 提供，与 `NOTICE` 的分层声明一致。锚点是 CCSS ELA 的
条目编号与短名，属公开标准的引用，不复制其全文。
