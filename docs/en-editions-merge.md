# 两套小学英语教材对齐评估

> 本文件由 `scripts/align_en_editions.py` 生成，逐单元归属见 `data/derived/en-merge/units.csv`。

## 一句话结论

两套可以装进同一张领域表，且互补性很明显：40 个领域里，**共有 28 个、仅湘少版有 9 个、仅人教社有 3 个**。所以「整合共同处、差异补齐」在领域层是成立的，不需要为两套各建一套体系。

## 1. 判定口径

- **按语义包含判，不按单元名字面判。** 人教社 `Greetings` 覆盖湘少版 `Hello!` / `Hi!`（打招呼＋问名字），判为同一领域，不记差异。同类：`My day` ≈ `Daily life`、`Drinks and fruits` = 食物 + 水果、`Where did you go?` ≈ `Where you went`。
- **一个单元可跨多个领域。** 跨域单元在矩阵里各计一次，不折算权重。
- **领域是内容域，不是课时、不是语法点。** 只回答「这套教材在这个域里有没有单元」。

## 2. 两套的体量与结构

| | 册数 | 单元数 | 单元/册 | 单元名来源 |
| --- | ---: | ---: | ---: | --- |
| 湘少版 | 8 | 81 | 10（五下 12、六下 9） | 目录页主题栏 |
| 人教社 | 8 | 46 | 6（六下 4） | 目录页 Unit 名 |

**这里有个必须先说清的事实**：人教社这 8 册不是同一系列——
`en-rm-g5b` PEP、`en-rm-g6b` PEP、`en-rm-g3a` 精通、`en-rm-g3b` 精通、`en-rm-g4a` 精通、`en-rm-g4b` 精通、`en-rm-g5a` 精通、`en-rm-g6a` 精通。
精通系列与 PEP 系列的单元划分、分级都不同，所以「人教社」在本表里只能作为一个来源整体，不能当成一条连续的年级进度线。

## 3. 覆盖矩阵

数字 = 该领域内的单元数（一个单元跨域会重复计数）。

| 领域 | 簇 | 湘少版 | 人教社 | 判定 |
| --- | --- | ---: | ---: | --- |
| 问候与告别 | 人际 | 2 | 1 | 共有 |
| 自我介绍与姓名 | 人际 | 1 | 1 | 共有 |
| 家庭与亲属 | 人际 | 1 | 1 | 共有 |
| 朋友·同学·互助 | 人际 | 4 | 2 | 共有 |
| 情绪·心愿·祝福 | 人与自我 | 4 | 2 | 共有 |
| 身体与外貌 | 人与自我 | 3 | 1 | 共有 |
| 数字·年龄·数量 | 基础概念 | 2 | 0 | 仅湘少 |
| 颜色 | 基础概念 | 1 | 1 | 共有 |
| 学校·教室·文具 | 校园 | 2 | 2 | 共有 |
| 班级·课堂行为 | 校园 | 0 | 3 | 仅人教 |
| 学科与课程 | 校园 | 1 | 1 | 共有 |
| 时间·作息·自理 | 生活 | 5 | 2 | 共有 |
| 家居·家务·整理 | 生活 | 2 | 2 | 共有 |
| 运动·爱好·课余 | 生活 | 2 | 5 | 共有 |
| 出行·假期·出游计划 | 生活 | 3 | 2 | 共有 |
| 购物 | 生活 | 1 | 0 | 仅湘少 |
| 食物·饮料·饮食 | 生活 | 4 | 2 | 共有 |
| 水果与蔬菜 | 生活 | 1 | 1 | 共有 |
| 健康与自理 | 生活 | 4 | 0 | 仅湘少 |
| 玩具与物品 | 生活 | 0 | 1 | 仅人教 |
| 衣服 | 生活 | 1 | 1 | 共有 |
| 地点·城市·世界 | 世界 | 6 | 4 | 共有 |
| 交通工具 | 世界 | 1 | 1 | 共有 |
| 方位·问路 | 世界 | 2 | 1 | 共有 |
| 职业·工作场所 | 世界 | 3 | 2 | 共有 |
| 动物与宠物 | 自然 | 3 | 3 | 共有 |
| 天气与季节 | 自然 | 2 | 3 | 共有 |
| 植物与自然 | 自然 | 1 | 1 | 共有 |
| 地球与太空 | 自然 | 1 | 0 | 仅湘少 |
| 环保与灾害 | 自然 | 3 | 0 | 仅湘少 |
| 月份·日期·活动日 | 时间 | 2 | 3 | 共有 |
| 节日·庆祝·生日 | 时间 | 8 | 2 | 共有 |
| 规则·秩序·礼仪 | 社会 | 4 | 2 | 共有 |
| 关爱他人·合作 | 社会 | 4 | 0 | 仅湘少 |
| 榜样人物 | 社会 | 0 | 1 | 仅人教 |
| 比较·排序·今昔变化 | 认知 | 4 | 5 | 共有 |
| 计划与安排 | 认知 | 3 | 1 | 共有 |
| 解决问题 | 认知 | 1 | 0 | 仅湘少 |
| 探究·动手·科技 | 认知 | 3 | 0 | 仅湘少 |
| 故事与阅读表达 | 认知 | 1 | 0 | 仅湘少 |

对照：湘少版 81 个单元摊在 40 个领域里，人教社 46 个单元摊在同一张表上。

## 4. 差异清单（补齐的依据）

> 「单元层没有」≠「这套没教」。下面每条都去对方教材正文里扫过关键词，把「藏在别的单元里」的情况单列出来——这类不该按缺口补，只该补单元级组织。

### 4.1 仅湘少版有（人教社缺，共 9 个领域）

#### 数字·年龄·数量（基础概念）

- **湘少版 单元**：3a-U3 How old are you?、3b-U5 How many kites are there?
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p10（≈U1 Greetings）「play. D Look, listen and number. C Sofia Smith Li Yaoyao」；g3a p52（≈U4 Friends）「Yaoyao? Look, listen and number. Let’s guess. C D I have」；g3b p12（≈U1 My classroom）「y. C D 1 Look, listen and number. Let me clean the blackbo」；共 40 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 购物（生活）

- **湘少版 单元**：5a-U6 Which one do you want?
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p61（≈U5 Drinks and fruits）「milk milk Mum: Let’s buy some water and juice. X」；g3a p62（≈U5 Drinks and fruits）「ck. Let’s play. C D Let’s buy some milk. Let’s buy some」；g3a p65（≈U5 Drinks and fruits）「t does Andy’s mum want to buy? (2) What does Andy’s da」；共 38 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 健康与自理（生活）

- **湘少版 单元**：3b-U7 Wash your hands、5a-U2 I’d like a sandwich、6a-U5 I will bring a bottle of orange juice、6b-U3 We should learn to take care of ourselves
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p59（≈U5 Drinks and fruits）「An apple a day keeps the doctor away. 54 仅供个人学习使用，未经授权不得另」；g3b p7（≈U1 My classroom）「sroom makes you happy and healthy. 2」；g4a p7（≈U1 Sports）「Sports make us happy and healthy. 2 仅供个人学习使用，未经授权不得另做他用」；共 29 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 地球与太空（自然）

- **湘少版 单元**：6b-U5 Our Earth looks like this in space
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p47（≈U4 Friends）「friends is a life without the sun. 42 仅供个人学习使用，未经授权不得另做他用」；g5a p40（≈U3 Workplaces）「entists do research on a space station. Wildlife rangers」；g5a p59（≈U5 A tidy house）「nit 5 A tidy house A tidy space, a happy place. 54 仅供个人学习」；共 18 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 环保与灾害（自然）

- **湘少版 单元**：6a-U4 It will be sunny and cool tomorrow、6a-U7 We shouldn’t waste water、6b-U4 Planting trees is good for us
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g5b p5「Unit 3 My school calendar Recycle 1 Unit 6 Work quietly! Re」；g5b p37「e names. Sarah’s weekend Recycle 1 Call your friends and p」；g5b p71「he do? Listen and match. Recycle 2 Mike’s summer camp List」；共 5 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 关爱他人·合作（社会）

- **湘少版 单元**：4b-U4 Class One gets 54 points、4b-U8 He is cleaning the window、5a-U4 Can I use your pencil, please?、6a-U6 What can I do?
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p30（≈U2 School things）「t out the story. B And together, you’re the best! 25 仅供」；g3a p41（≈U3 Toys）「Story time Can we play together? Sorry! I’m busy now. Gra」；g3a p42（≈U3 Toys）「out the story. B Playing together is fun! 37 仅供个人学习使用，未经授权不」；共 94 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 解决问题（认知）

- **湘少版 单元**：6a-U9 I don’t feel well
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p57（≈U4 Friends）「hat about Elephant? Good idea! He is strong! I want so」；g4a p29（≈U2 Hobbies）「together. But there is a problem. My dad likes fishing. H」；g4a p30（≈U2 Hobbies）「ll we do? Mum has a good idea. ... I like reading. I us」；共 21 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 探究·动手·科技（认知）

- **湘少版 单元**：5a-U3 I can email my friends with the computer、5b-U2 We’re going to do some research、5b-U3 Let’s make a kite
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p64（≈U5 Drinks and fruits）「, and tick or cross. Do a survey. C D Name Xinxin √」；g3a p76（≈U6 Food）「k, listen and match. Do a survey. C D Name Yaoyao √ What d」；g3b p9（≈U1 My classroom）「on the desk? Lisa: A computer? Miss Wu: Yes. And wha」；共 37 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

#### 故事与阅读表达（认知）

- **湘少版 单元**：6b-U2 Some stories are more interesting
- **人教社 单元**：无
- **人教社 正文**：关键词命中（自动扫描，未逐处核验，括号内为命中片段）——g3a p17（≈U1 Greetings）「llo? Good evening! Hello? Story time Let’s read. A 12 仅供个」；g3a p18（≈U1 Greetings）「!!! Act out the story. B Hello! My name is Roo」；g3a p29（≈U2 School things）「Story time I can write. I’m th」；共 96 处。这类要么是「藏在别的单元里」，要么只是顺带出现；补齐前需按片段人工确认，不要一律当缺口

### 4.2 仅人教社有（湘少版缺，共 3 个领域）

#### 班级·课堂行为（校园）

- **湘少版 单元**：无
- **人教社 单元**：3b-U1 My classroom、3b-U2 My class、5b-U6 Work quietly!
- **湘少版 正文**：未检出该领域关键词

#### 玩具与物品（生活）

- **湘少版 单元**：无
- **人教社 单元**：3a-U3 Toys
- **湘少版 正文**：未检出该领域关键词

#### 榜样人物（社会）

- **湘少版 单元**：无
- **人教社 单元**：6a-U6 Heroes
- **湘少版 正文**：未检出该领域关键词

### 4.3 40 个领域全部被至少一套覆盖

没有「两套都没占到」的空领域——说明这张领域表已经封口，不需要再往外扩；后续工作只会在领域内部往细拆，不再新增顶层领域。

### 4.4 共有领域（28 个，合并时不需要新节点）

问候与告别、自我介绍与姓名、家庭与亲属、朋友·同学·互助、情绪·心愿·祝福、身体与外貌、颜色、学校·教室·文具、学科与课程、时间·作息·自理、家居·家务·整理、运动·爱好·课余、出行·假期·出游计划、食物·饮料·饮食、水果与蔬菜、衣服、地点·城市·世界、交通工具、方位·问路、职业·工作场所、动物与宠物、天气与季节、植物与自然、月份·日期·活动日、节日·庆祝·生日、规则·秩序·礼仪、比较·排序·今昔变化、计划与安排。

## 5. 建议的合并方式

**不要按「教材」建两套体系，按「领域」建一套，教材作为来源标签。**具体三层：

1. **领域节点（40 个，固定）**：就是上面这张表，两套共用，不重复建。
2. **单元节点（逐册）**：保留各自单元名与页码，挂 `edition` 标签（`湘少版` / `人教社精通` / `人教社PEP`），再连到领域节点。
3. **单元内目标句**：这是「共同处」的真正落点。共有领域里，两套的目标句往往一深一浅（例：湘少 `Greet people / Say your name`，人教 `Greet people politely and you will make more friends`），合并时**两条都留、标注来源**，不要合成一句——合成会丢掉「湘少教怎么做、人教教为什么」的差别。

**补齐规则**：

- 单边领域 → 把该侧单元直接补进领域节点，不新建重复节点。
- 共有领域 → 单元都保留，另建 `same_content` 边标明「这两单元讲同一件事」，供检索合并展示。
- 冲突（同名不同义，如人教 `My class` 指班级同学、湘少 `School` 指校园场所）→ 以目标句为准，分别落领域，不强行合并。

## 6. 风险与成本

1. **人教社只有 8 册，且 2 册是 PEP。** 要做真正的 PEP 全线，需再补 PEP 三上~六上 6 册；否则「人教社」这条线在三年级是精通、在五年级下册突然换成 PEP，年级对拉会失真。
2. **本次只到单元层。** 词表、音标、句型未抽；跨教材词表合并（同一词在两套里出现几次、哪套先教）是下一层工作，成本比单元层高一个量级。
3. **精通系列的单元页数少（6 单元/册）但单册页数不少（98–102 页）**，说明每单元内部信息密度高；按单元数直接比「覆盖多少」会低估人教社。矩阵只表示「有没有」，不表示「多深」。

## 7. 下一步（需要你拍板）

- [ ] 是否按第 5 节落地领域层（40 个领域 + 单元节点 + `same_content` 边）？
- [ ] PEP 三上~六上 6 册是否补齐？（补齐才能把人教社这条线拉直）
- [ ] 是否继续往下抽词表层（跨教材词表合并）？

> 生成命令：`python scripts/extract_en_rm.py`（人教社单元层）→ `python scripts/align_en_editions.py`（本报告）。
