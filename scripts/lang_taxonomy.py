# -*- coding: utf-8 -*-
"""语言分类体系 · L-001 骨架（D-834）+ 英语 K–12 阶梯与汉语反推（D-835，2027-01-01）

口径（D-834 定案）：
  1. 主干七域 语文 / English 共用，只建一棵树；域 → 子域 → 概念节点。
  2. 节点共用，节点下写两行实现：zh（中文实现）、en（English 实现）；节点名中英双写（n / ne）。
  3. kind 四态：
       same    相通          两语都有，做法相近
       diff    手段不同      两语都有此概念，手段不同
       only_en 仅英语有形态  英语有屈折形态；汉语无，zh 里必须写明替代手段
       only_cn 仅汉语有形态  汉语有特有形态；英语无，en 里写明替代手段
  4. 树与路径分开：本文件只放体系；年级 / 年龄路径放 PATH_EN_US（英语母语 · 美国 CCSS 语法线）。

D-835 本批：
  · 把用户提供的英语 K–12 语法阶梯（K–G8 + 高中，45 条）收成路径数据 PATH_EN_US，
    每条挂到树上节点 id（refs），并给每个年级段一条说明。
  · 按这份阶梯「反推汉语对应点」，回填 50 条双语节点，覆盖：
      语音与书写 10 条、语法与句法 41 条（6 子域）、表达与写作 1 条、文学与文化 2 条（修辞）、语用与交际 1 条。
  · 反推不出来的汉语特有节点（汉字、拼音、量词、把/被、助词、病句六类等）一并写进同一棵树。
"""

KINDS = {
    "same":    ("相通", "两语都有，做法相近"),
    "diff":    ("手段不同", "两语都有这个概念，用不同手段实现"),
    "only_en": ("仅英语有形态", "英语有屈折形态；汉语无，靠词汇 / 语序等替代（写在中文实现里）"),
    "only_cn": ("仅汉语有形态", "汉语有特有的形态；英语无，靠词汇 / 语序等替代（写在 English 实现里）"),
}

# 英语阶梯按中国学段分带（D-839）：小学含学前 K（K–G5）→ 初中（G6–G8）→ 高中（G9–G12）
EN_BANDS = [
    ("pri", "小学（含学前 K）", "K–G5", "5–11 岁"),
    ("jr",  "初中", "G6–G8", "11–14 岁"),
    ("hs",  "高中", "G9–G12", "14–18 岁"),
]


def C(cid, n, ne, kind, zh, en, how=""):
    """一条概念节点：cid 锚点 id；n / ne 节点名（中文 / English）；zh / en 两语各自实现；
    how 做法（一句可操作的做法，对应数学页「做法」列；老节点缺省时从 HOW 表补）。"""
    return {"id": cid, "n": n, "ne": ne, "kind": kind, "zh": zh, "en": en, "how": how}


# ── 英语 K–12 阶梯（母语 · 美国 CCSS 语言标准语法线，D-835）────────────────────
# 结构：阶段 → 年级 → 条目。每条：n（条目）、en（英文关键词）、refs（挂接的节点 id，可多个）。
# 说明：年级 / 年龄是「英语母语（美国）」这一条身份路径，不写进树；语文 / 英语外语路径另存。
PATH_EN_US = {
    "name": "英语母语 · K–12 语法与标点阶梯",
    "source": "美国 CCSS 语言标准（Language strands）语法线，按年级排列",
    "stages": [
        {
            "id": "s1", "band": "pri", "cn": "第一阶段：启蒙与基础句构", "en": "Foundations of a Sentence",
            "range": "K–G2 / 5–8 岁",
            "blurb": "建立「什么是一个完整句子」的语感，认识最基本词性与标点。",
            "grades": [
                {"g": "K", "age": "5–6 岁", "items": [
                    {"n": "大小写与标点", "en": "Capitalization & end punctuation",
                     "refs": ["orth-case", "orth-punct"]},
                    {"n": "基础词性：名词、动词、疑问词", "en": "Nouns, verbs & question words",
                     "refs": ["pos-noun", "pos-verb", "clause-question"]},
                    {"n": "规则复数与方位介词", "en": "Regular plurals & prepositions",
                     "refs": ["number-plural", "pos-prep"]},
                    {"n": "口语句与扩写短句", "en": "Complete oral sentences & expanding",
                     "refs": ["clause-pattern"]},
                ]},
                {"g": "G1", "age": "6–7 岁", "items": [
                    {"n": "专有名词大写与所有格 's", "en": "Proper nouns & possessive nouns",
                     "refs": ["orth-case", "number-case"]},
                    {"n": "人称代词与冠词、指示词", "en": "Pronouns, articles & demonstratives",
                     "refs": ["pos-pronoun", "number-definite"]},
                    {"n": "三种时态概念与主谓一致", "en": "Past / present / future & subject-verb agreement",
                     "refs": ["tense-simple", "clause-agreement"]},
                    {"n": "形容词、连接词与四种句类", "en": "Adjectives, conjunctions & four sentence types",
                     "refs": ["pos-adjadv", "pos-conj", "clause-question"]},
                    {"n": "列表与日期里的逗号", "en": "Commas in dates & lists",
                     "refs": ["orth-punct"]},
                ]},
                {"g": "G2", "age": "7–8 岁", "items": [
                    {"n": "集合名词与不规则复数", "en": "Collective & irregular plural nouns",
                     "refs": ["number-plural"]},
                    {"n": "反身代词与不规则过去式", "en": "Reflexive pronouns & irregular past tense",
                     "refs": ["pos-pronoun", "tense-simple"]},
                    {"n": "形容词与副词的分工", "en": "Adjectives vs adverbs",
                     "refs": ["pos-adjadv"]},
                    {"n": "缩写与撇号", "en": "Contractions & apostrophes",
                     "refs": ["orth-punct"]},
                    {"n": "两句合并与重组", "en": "Sentence combining",
                     "refs": ["writing-variety"]},
                ]},
            ],
        },
        {
            "id": "s2", "band": "pri", "cn": "第二阶段：词性深化与复合句型", "en": "Parts of Speech & Compound Sentences",
            "range": "G3–G5 / 8–11 岁",
            "blurb": "正式引入语法术语，重点在时态精度、词性功能分析与连接复杂想法。",
            "grades": [
                {"g": "G3", "age": "8–9 岁", "items": [
                    {"n": "抽象名词与词性功能", "en": "Abstract nouns & function of parts of speech",
                     "refs": ["pos-noun", "pos-content"]},
                    {"n": "主谓一致、代词与先行词一致", "en": "Subject-verb & pronoun-antecedent agreement",
                     "refs": ["clause-agreement", "errors-reference"]},
                    {"n": "比较级与最高级", "en": "Comparative & superlative",
                     "refs": ["number-degree"]},
                    {"n": "对等/从属连词与三大句型", "en": "Conjunctions; simple, compound, complex",
                     "refs": ["pos-conj", "complex-simple"]},
                    {"n": "引号与逗号搭配", "en": "Quotation marks with commas",
                     "refs": ["orth-punct"]},
                ]},
                {"g": "G4", "age": "9–10 岁", "items": [
                    {"n": "关系代词与关系副词", "en": "Relative pronouns & adverbs",
                     "refs": ["complex-relative"]},
                    {"n": "进行式", "en": "Progressive tenses",
                     "refs": ["tense-progressive"]},
                    {"n": "情态助动词", "en": "Modal auxiliaries",
                     "refs": ["tense-modal"]},
                    {"n": "形容词排列顺序", "en": "Order of adjectives",
                     "refs": ["clause-wordorder"]},
                    {"n": "介词短语补充时间地点方式", "en": "Prepositional phrases",
                     "refs": ["pos-prep"]},
                    {"n": "残句、连写句与易混同音词", "en": "Fragments, run-ons & homophones",
                     "refs": ["errors-fragment", "errors-runon", "orth-form"]},
                ]},
                {"g": "G5", "age": "10–11 岁", "items": [
                    {"n": "完成式", "en": "Perfect tenses",
                     "refs": ["tense-perfect"]},
                    {"n": "长段写作里的时态一致", "en": "Tense consistency",
                     "refs": ["tense-consistency"]},
                    {"n": "关联连接词", "en": "Correlative conjunctions",
                     "refs": ["pos-conj"]},
                    {"n": "句首成分、称呼语逗号与书名体例", "en": "Introductory elements, tags & titles",
                     "refs": ["orth-punct"]},
                ]},
            ],
        },
        {
            "id": "s3", "band": "jr", "cn": "第三阶段：句法分析、语态与修辞风格", "en": "Syntax, Voice & Style",
            "range": "G6–G8+ / 11–14 岁+",
            "blurb": "从「把句子写对」进入句法剖析与写作修辞，是标准化考试（SAT/ACT、DSE 写作）的核心考点。",
            "grades": [
                {"g": "G6", "age": "11–12 岁", "items": [
                    {"n": "代词格位与强调代词", "en": "Pronoun case & intensive pronouns",
                     "refs": ["number-case"]},
                    {"n": "代词清晰度：人称、数、指代不明", "en": "Pronoun shifts & vague pronouns",
                     "refs": ["errors-reference"]},
                    {"n": "非限定成分的标点", "en": "Nonrestrictive / parenthetical elements",
                     "refs": ["orth-punct"]},
                    {"n": "句子多样性与开头变化", "en": "Sentence variety",
                     "refs": ["writing-variety"]},
                ]},
                {"g": "G7", "age": "12–13 岁", "items": [
                    {"n": "独立子句、从属子句与同位语片语", "en": "Independent / dependent clauses & appositives",
                     "refs": ["complex-subord", "complex-appos"]},
                    {"n": "四种句型综合运用", "en": "Simple, compound, complex, compound-complex",
                     "refs": ["complex-simple"]},
                    {"n": "错置修饰语与悬垂修饰语", "en": "Misplaced & dangling modifiers",
                     "refs": ["errors-order"]},
                    {"n": "并列形容词的逗号规则", "en": "Coordinate adjectives",
                     "refs": ["orth-punct"]},
                ]},
                {"g": "G8", "age": "13–14 岁", "items": [
                    {"n": "动名词、分词与不定式", "en": "Gerunds, participles & infinitives",
                     "refs": ["tense-verbals"]},
                    {"n": "主动语态与被动语态", "en": "Active & passive voice",
                     "refs": ["tense-voice"]},
                    {"n": "动词语气（直陈、祈使、条件、虚拟）", "en": "Verb moods & subjunctive",
                     "refs": ["tense-mood"]},
                    {"n": "分号、冒号、破折号与省略号", "en": "Semicolon, colon, dash, ellipsis",
                     "refs": ["orth-punct"]},
                ]},
            ],
        },
        {
            "id": "s4", "band": "hs", "cn": "高中阶段：修辞与进阶句法", "en": "Rhetoric & Advanced Syntax",
            "range": "G9–G12 / 14–18 岁",
            "blurb": "转向平行结构、倒装、名词化，以及正式学术与口语语体的精准切换。",
            "grades": [
                {"g": "G9–G12", "age": "14–18 岁", "items": [
                    {"n": "平行结构（Parallelism）", "en": "Parallel structure",
                     "refs": ["rhetoric-parallel"]},
                    {"n": "倒装句", "en": "Inversions",
                     "refs": ["clause-wordorder"]},
                    {"n": "名词化（Nominalization）", "en": "Nominalization",
                     "refs": ["rhetoric-nominal"]},
                    {"n": "正式学术与口语语体切换", "en": "Register shifting",
                     "refs": ["pragma-register"]},
                ]},
            ],
        },
    ],
}


# ── 语文课标路径（母语 · 义务教育 2022 版四学段 + 高中 2017 版 2020 修订三类课程，D-838）──
# 结构同 PATH_EN_US：阶段 → 学段/课程 → 条目；每条挂到七域树上的节点 id（refs）。
# 来源：义务教育语文课程标准（2022 年版）「学段要求」（识字与写字 / 阅读与鉴赏 / 表达与交流 / 梳理与探究）；
#       普通高中语文课程标准（2017 年版 2020 年修订）18 个学习任务群（必修 7 / 选择性必修 9 / 选修 9）。
PATH_ZH_CN = {
    "name": "语文课标 · 四学段 + 高中学习任务群",
    "source": "义务教育语文课程标准（2022 年版）学段要求 + 普通高中语文课程标准（2017 年版 2020 年修订）学习任务群",
    "stages": [
        {
            "id": "z1", "tag": "义教课标 2022 · 第一学段（1–2 年级）", "src": "义教课标·第一学段",
            "cn": "第一学段：识字写字与学拼音", "en": "Stage 1: Literacy & Phonics",
            "range": "1–2 年级 / 6–8 岁",
            "blurb": "认识 1600 字、会写 800 字；学汉语拼音先于识字，读短诗文，学写话。",
            "grades": [
                {"g": "1–2 年级", "age": "6–8 岁", "items": [
                    {"n": "汉语拼音：声母、韵母、声调、整体认读音节", "en": "Pinyin: initials, finals & tones",
                     "refs": ["orth-phonics", "phon-syllable", "phon-tone"]},
                    {"n": "笔画笔顺、偏旁部首与写字姿势（田字格）", "en": "Strokes, radicals & handwriting posture",
                     "refs": ["orth-case", "orth-direction"]},
                    {"n": "识字兴趣与识字量：认识常用汉字 1600 个左右、会写 800 个左右", "en": "Recognize 1600 characters, write 800",
                     "refs": ["orth-script", "orth-units"]},
                    {"n": "借助拼音认读汉字，学音序检字法与部首检字法", "en": "Read with pinyin; pinyin & radical lookup",
                     "refs": ["dict-pinyin", "dict-radical", "dict-types"]},
                    {"n": "辨析形近字，在生活中识字", "en": "Distinguish look-alike characters",
                     "refs": ["orth-form"]},
                    {"n": "朗读与默读起步；读童话、寓言、儿歌与浅近古诗", "en": "Read aloud; fairy tales, fables & children's poems",
                     "refs": ["strategy-readaloud", "litgenre-poetry", "phon-stress"]},
                    {"n": "结合上下文和生活实际了解词句；体会句号、问号、感叹号的语气", "en": "Word meaning in context; punctuation tones",
                     "refs": ["sense-context", "orth-punct"]},
                    {"n": "尝试阅读整本书，向他人介绍读过的书；学写读书笔记", "en": "Try whole-book reading & introduce books",
                     "refs": ["whole-method", "whole-notes"]},
                    {"n": "积累成语、格言警句；背诵优秀诗文 50 篇（段），课外阅读不少于 5 万字", "en": "Accumulate idioms; recite 50 poems; read 50k characters",
                     "refs": ["idiom-chengyu", "classic-shice"]},
                    {"n": "学说普通话：认真倾听、复述故事、礼貌交谈", "en": "Listen, retell & speak politely",
                     "refs": ["oral-listen", "oral-tell", "intent-politeness"]},
                    {"n": "写话：写想说的话与想象中的事物，乐于用学到的词语", "en": "Write freely about ideas & imagination",
                     "refs": ["process-material", "wgenre-creative"]},
                ]},
            ],
        },
        {
            "id": "z2", "tag": "义教课标 2022 · 第二学段（3–4 年级）", "src": "义教课标·第二学段",
            "cn": "第二学段：句段阅读与习作起步", "en": "Stage 2: Paragraph Reading & First Essays",
            "range": "3–4 年级 / 8–10 岁",
            "blurb": "累计认识 2500 字、会写 1600 字；学硬笔正楷与毛笔临摹；写见闻、便条与书信。",
            "grades": [
                {"g": "3–4 年级", "age": "8–10 岁", "items": [
                    {"n": "累计认识常用汉字 2500 个左右、会写 1600 个左右", "en": "Recognize 2500 characters, write 1600",
                     "refs": ["orth-units", "wordform-liushu"]},
                    {"n": "硬笔正楷与毛笔临摹；感受汉字形、音、义联系与书法之美", "en": "Pen regular script, brush tracing & character form-meaning",
                     "refs": ["culture-art", "wordform-affix"]},
                    {"n": "用音序、部首检字法查字典词典；联系上下文理解词义", "en": "Look up words; infer meaning from context",
                     "refs": ["sense-polysemy", "strategy-infer"]},
                    {"n": "初步把握文章主要内容，学圈点批注与略读", "en": "Main idea; annotate; skim",
                     "refs": ["strategy-close", "strategy-skim", "struct-paragraph"]},
                    {"n": "复述叙事性作品，感受形象与语言；读说明性文章抓要点", "en": "Retell narratives; grasp key points of exposition",
                     "refs": ["genre-narrative", "genre-expository", "info-method"]},
                    {"n": "阅读整本书，分享感受；诵读优秀诗文，体验情感", "en": "Whole-book sharing; recite poems",
                     "refs": ["whole-notes", "whole-inquiry", "classic-shice", "litgenre-prose"]},
                    {"n": "倾听转述，就不懂处请教、对不同意见商讨", "en": "Listen, retell, ask & discuss",
                     "refs": ["oral-listen", "oral-debate"]},
                    {"n": "清楚讲述见闻；观察周围世界，不拘形式写下见闻与想象", "en": "Tell observations; write freely about what is observed",
                     "refs": ["oral-tell", "process-audience", "process-topic"]},
                    {"n": "学写便条、简短书信、留言条等日常应用文", "en": "Write notes & short letters",
                     "refs": ["genre-applied", "wgenre-applied"]},
                    {"n": "修改习作中有明显错误的词句，正确使用冒号、引号", "en": "Revise obvious errors; colon & quotation marks",
                     "refs": ["revision-peer", "orth-punct"]},
                    {"n": "列提纲、画思维导图表达想法，主动记录问题", "en": "Outline & mind-map ideas; record questions",
                     "refs": ["process-outline", "process-draft", "info-source"]},
                ]},
            ],
        },
        {
            "id": "z3", "tag": "义教课标 2022 · 第三学段（5–6 年级）", "src": "义教课标·第三学段",
            "cn": "第三学段：篇的阅读与记实习作", "en": "Stage 3: Whole-text Reading & Composition",
            "range": "5–6 年级 / 10–12 岁",
            "blurb": "累计认识 3000 字、会写 2500 字；默读每分钟不少于 300 字；写记实作文与想象作文。",
            "grades": [
                {"g": "5–6 年级", "age": "10–12 岁", "items": [
                    {"n": "硬笔楷书行款整齐，毛笔书写楷书", "en": "Neat regular script; brush calligraphy",
                     "refs": ["culture-art"]},
                    {"n": "联系上下文推想词句意思，辨别词语感情色彩", "en": "Infer word meaning; connotation",
                     "refs": ["sense-color", "sense-synonym"]},
                    {"n": "体会顿号与逗号、分号与句号的不同用法", "en": "Punctuation distinctions",
                     "refs": ["orth-punct"]},
                    {"n": "了解文章的表达顺序与基本表达方法", "en": "Order of ideas & basic expression methods",
                     "refs": ["struct-order", "struct-cohesion", "struct-openclose"]},
                    {"n": "阅读叙事性作品，了解梗概、描述场景人物；阅读诗歌把握诗意", "en": "Narratives & poems: plot, scenes, poetic meaning",
                     "refs": ["genre-narrative", "litgenre-poetry"]},
                    {"n": "读说明性文章与非连续性文本，尝试多种媒介阅读", "en": "Expository & non-continuous texts; multimodal reading",
                     "refs": ["info-noncontinuous", "info-media"]},
                    {"n": "阅读整本书，把握主要内容并向同学推荐", "en": "Whole-book: grasp content & recommend",
                     "refs": ["whole-classic", "whole-method"]},
                    {"n": "背诵优秀诗文 60 篇（段），课外阅读不少于 100 万字", "en": "Recite 60 poems; read 1 million characters",
                     "refs": ["classic-shice"]},
                    {"n": "听人说话抓住要点并简要转述；讨论时发表意见、作简单发言", "en": "Summarize speech; speak in discussion",
                     "refs": ["oral-listen", "oral-speech", "intent-politeness"]},
                    {"n": "留心观察、积累习作素材；写记实作文与想象作文，分段表述", "en": "Collect material; factual & imaginative essays",
                     "refs": ["process-material", "wgenre-narrative", "wgenre-creative"]},
                    {"n": "学写读书笔记与常见应用文；修改自己与他人的习作", "en": "Reading notes & applied writing; revise own & peers' work",
                     "refs": ["whole-notes", "wgenre-applied", "revision-polish", "revision-peer"]},
                    {"n": "读短论、简评，结合实际事例有理有据地表达观点", "en": "Read short commentary; argue with evidence",
                     "refs": ["genre-argument", "info-method"]},
                ]},
            ],
        },
        {
            "id": "z4", "tag": "义教课标 2022 · 第四学段（7–9 年级）", "src": "义教课标·第四学段",
            "cn": "第四学段：文体阅读与议论文写作", "en": "Stage 4: Genres, Argument & Senior-High Prep",
            "range": "7–9 年级 / 12–15 岁",
            "blurb": "累计认识 3500 字；默读每分钟不少于 500 字；读议论文、新闻、浅易文言文；写记叙文、说明文、议论文与应用文。",
            "grades": [
                {"g": "7–9 年级", "age": "12–15 岁", "items": [
                    {"n": "熟练使用字典词典独立识字，会用多种检字方法；累计认识 3500 字左右", "en": "Independent lookup; 3500 characters",
                     "refs": ["dict-types", "dict-stroke", "dict-digital"]},
                    {"n": "学写行楷，临摹欣赏名家书法", "en": "Running script & calligraphy appreciation",
                     "refs": ["culture-art", "orth-direction"]},
                    {"n": "默读每分钟不少于 500 字，运用略读、浏览扩大阅读范围", "en": "Silent reading speed; skimming & scanning",
                     "refs": ["strategy-readaloud", "strategy-skim"]},
                    {"n": "理清思路，推敲重要词句在语境中的意义与作用", "en": "Analyze structure & key words in context",
                     "refs": ["strategy-close", "sense-derive", "sense-context"]},
                    {"n": "了解叙述、描写、说明、议论、抒情等表达方式；区分诗歌、散文、小说、戏剧", "en": "Modes of expression & four literary genres",
                     "refs": ["litgenre-poetry", "litgenre-prose", "litgenre-fiction", "litgenre-drama"]},
                    {"n": "欣赏文学作品，品味富于表现力的语言；比较阅读", "en": "Appreciate literary language; comparative reading",
                     "refs": ["rhetoric-metaphor", "strategy-compare"]},
                    {"n": "阅读议论文：区分观点与材料；读新闻、说明文、科技作品与非连续性文本", "en": "Argument: claim vs evidence; news, exposition & infographics",
                     "refs": ["genre-argument", "info-news", "info-source", "info-noncontinuous"]},
                    {"n": "诵读古代诗词，阅读浅易文言文，背诵优秀诗文 80 篇（段）", "en": "Classical poetry & simple Classical Chinese",
                     "refs": ["classic-wenyan", "classic-shice"]},
                    {"n": "每学年阅读两三部名著，开展专题探究", "en": "Read 2–3 classics a year; thematic inquiry",
                     "refs": ["whole-classic", "whole-inquiry", "struct-clue"]},
                    {"n": "随文学习词汇与语法知识：词类、短语与句子成分、常用修辞", "en": "Learn vocabulary & grammar in context",
                     "refs": ["pos-content", "pos-noun", "pos-verb", "pos-adjadv", "pos-pronoun", "pos-prep", "pos-conj", "pos-particle",
                              "clause-constituents", "clause-pattern", "complex-simple"]},
                    {"n": "了解常用修辞手法及其表达效果", "en": "Common rhetorical devices & effects",
                     "refs": ["rhetoric-hyperbole", "rhetoric-question", "rhetoric-parallel"]},
                    {"n": "了解重要作家作品知识与文化常识：传统节日、称谓礼仪、历法节气、古代文体", "en": "Authors, works & cultural knowledge",
                     "refs": ["classic-modern", "classic-foreign", "culture-festival", "culture-appellation",
                              "culture-calendar", "culture-wenzhang"]},
                    {"n": "利用图书馆、网络搜集资料，制订阅读计划，课外阅读不少于 260 万字", "en": "Research & reading plan; 2.6 million characters",
                     "refs": ["info-source", "whole-method"]},
                    {"n": "文明得体地交流，专注倾听，理解对方的观点与意图", "en": "Listen attentively; grasp speaker's intent",
                     "refs": ["intent-context", "intent-audience", "oral-listen"]},
                    {"n": "自信负责地表达观点，清楚连贯；讲述、复述、演讲、讨论", "en": "Express views clearly; tell, retell, speak, discuss",
                     "refs": ["oral-tell", "oral-speech", "oral-debate"]},
                    {"n": "写作要有真情实感：写记叙文、简单说明文与议论文、常见应用文", "en": "Write narratives, exposition, argument & applied texts",
                     "refs": ["wgenre-narrative", "wgenre-expository", "wgenre-argument", "wgenre-applied"]},
                    {"n": "多角度观察生活，发现素材；45 分钟写 500 字，每学年作文不少于 14 次", "en": "Observe life; timed writing",
                     "refs": ["process-material", "process-topic", "process-draft"]},
                    {"n": "作文修改：借语感与语文常识修改自己的作文，正确使用标点", "en": "Revise with grammar sense & punctuation",
                     "refs": ["revision-polish", "writing-variety", "orth-punct"]},
                    {"n": "综合性学习：组织活动、办刊、演讲、调查访问写研究报告", "en": "Integrated projects: activities, surveys & reports",
                     "refs": ["whole-inquiry", "oral-interview"]},
                ]},
            ],
        },
        {
            "id": "z5", "tag": "高中课标 · 必修（8 学分，7 个学习任务群）", "src": "高中课标·必修",
            "cn": "高中必修：共同基础（7 个学习任务群）", "en": "Senior High Compulsory (7 task groups)",
            "range": "15–18 岁 / 必修 8 学分",
            "blurb": "整本书阅读与研讨、当代文化参与、跨媒介阅读与交流、语言积累梳理与探究、文学阅读与写作、思辨性阅读与表达、实用性阅读与交流。",
            "grades": [
                {"g": "必修", "age": "15–18 岁", "items": [
                    {"n": "整本书阅读与研讨：读整本书，建构读书方法（如《论语》《红楼梦》）", "en": "Whole-book reading & discussion",
                     "refs": ["whole-classic", "whole-method", "whole-notes"]},
                    {"n": "当代文化参与：调查、访谈身边文化现象", "en": "Contemporary cultural participation",
                     "refs": ["culture-festival", "oral-interview", "whole-inquiry"]},
                    {"n": "跨媒介阅读与交流：辨别媒介信息，跨媒介表达", "en": "Cross-media reading & communication",
                     "refs": ["info-media", "info-noncontinuous"]},
                    {"n": "语言积累、梳理与探究：积累汉字汉语现象，梳理文言词义与古今异义", "en": "Language accumulation: Classical vs modern meanings",
                     "refs": ["wordform-shift", "classic-wenyan", "dict-digital"]},
                    {"n": "语言积累、梳理与探究：分析句子结构、修改病句，体会虚词作用", "en": "Analyze sentence structure; correct faulty sentences",
                     "refs": ["clause-constituents", "clause-pattern", "pos-particle", "pos-prep", "pos-conj",
                              "errors-fragment", "errors-runon", "errors-order", "errors-reference", "errors-logic"]},
                    {"n": "语言积累、梳理与探究：比较口语与书面语语体差异；敬谦辞与礼貌", "en": "Spoken vs written register; honorifics",
                     "refs": ["pragma-register", "register-honorific", "intent-politeness"]},
                    {"n": "语言积累、梳理与探究：建构逻辑与修辞知识，提高语用能力", "en": "Build logic & rhetoric knowledge",
                     "refs": ["rhetoric-parallel", "rhetoric-nominal", "intent-implicature"]},
                    {"n": "语言积累、梳理与探究：汉英语法对比——时体、语态、数量、格与级、疑问与语序", "en": "Chinese–English contrast: tense, aspect, voice, number, case, degree",
                     "refs": ["tense-simple", "tense-progressive", "tense-perfect", "tense-consistency", "tense-voice",
                              "tense-modal", "tense-mood", "tense-verbals",
                              "number-plural", "number-classifier", "number-case", "number-definite", "number-degree",
                              "clause-agreement", "clause-question", "clause-wordorder",
                              "complex-coord", "complex-subord", "complex-relative", "complex-appos",
                              "phon-stress"]},
                    {"n": "文学阅读与写作：读诗歌、散文、小说、剧本并尝试写作", "en": "Read & write poetry, prose, fiction, drama",
                     "refs": ["litgenre-poetry", "litgenre-prose", "litgenre-fiction", "litgenre-drama", "wgenre-creative"]},
                    {"n": "思辨性阅读与表达：读议论性文章，立论与驳论", "en": "Critical reading & argumentation",
                     "refs": ["genre-argument", "wgenre-argument", "struct-cohesion"]},
                    {"n": "实用性阅读与交流：读新闻、说明文、应用文，写实用文本", "en": "Practical reading & writing",
                     "refs": ["info-news", "info-method", "genre-applied", "wgenre-applied", "genre-expository"]},
                ]},
            ],
        },
        {
            "id": "z6", "tag": "高中课标 · 选择性必修（6 学分，9 个学习任务群）", "src": "高中课标·选择性必修",
            "cn": "高中选择性必修：拓展研习（9 个学习任务群）", "en": "Senior High Selective Compulsory (9 task groups)",
            "range": "16–18 岁 / 选择性必修 6 学分",
            "blurb": "在必修基础上拓展：中华传统文化经典、中国革命传统作品、现当代与外国作家作品、科学与文化论著。",
            "grades": [
                {"g": "选择性必修", "age": "16–18 岁", "items": [
                    {"n": "整本书阅读与研讨（穿插安排）", "en": "Whole-book reading (embedded)",
                     "refs": ["whole-classic", "whole-inquiry"]},
                    {"n": "当代文化参与（穿插安排）", "en": "Contemporary cultural participation (embedded)",
                     "refs": ["culture-art", "culture-festival"]},
                    {"n": "跨媒介阅读与交流（穿插安排）", "en": "Cross-media reading (embedded)",
                     "refs": ["info-media"]},
                    {"n": "语言积累、梳理与探究：在语境中解读词汇、理解语义", "en": "Language accumulation: lexical & semantic analysis",
                     "refs": ["sense-polysemy", "sense-derive", "orth-punct"]},
                    {"n": "中华传统文化经典研习：研读《论语》《老子》与经典诗文", "en": "Classical Chinese classics",
                     "refs": ["classic-wenyan", "classic-shice", "culture-wenzhang", "culture-appellation", "classic-novels"]},
                    {"n": "中国革命传统作品研习", "en": "Chinese revolutionary tradition",
                     "refs": ["classic-modern"]},
                    {"n": "中国现当代作家作品研习", "en": "Modern & contemporary Chinese writers",
                     "refs": ["classic-modern", "litgenre-prose"]},
                    {"n": "外国作家作品研习", "en": "Foreign writers & works",
                     "refs": ["classic-foreign", "litgenre-fiction"]},
                    {"n": "科学与文化论著研习", "en": "Science & cultural treatises",
                     "refs": ["info-method", "genre-expository", "info-source"]},
                ]},
            ],
        },
        {
            "id": "z7", "tag": "高中课标 · 选修（0–6 选修分，9 个学习任务群）", "src": "高中课标·选修",
            "cn": "高中选修：专题研讨（9 个学习任务群）", "en": "Senior High Electives (9 task groups)",
            "range": "17–18 岁 / 选修 0–6 学分",
            "blurb": "面向个性发展的专题研讨：汉字汉语、传统文化、革命传统、现当代作家、跨文化、学术论著。",
            "grades": [
                {"g": "选修", "age": "17–18 岁", "items": [
                    {"n": "整本书阅读与研讨（穿插安排）", "en": "Whole-book reading (embedded)",
                     "refs": ["whole-method", "whole-classic"]},
                    {"n": "当代文化参与（穿插安排）", "en": "Contemporary cultural participation (embedded)",
                     "refs": ["culture-calendar", "intent-context"]},
                    {"n": "跨媒介阅读与交流（穿插安排）", "en": "Cross-media reading (embedded)",
                     "refs": ["info-media", "dict-digital"]},
                    {"n": "汉字汉语专题研讨：造字法、构词、词义演变、熟语与搭配", "en": "Chinese characters & lexicology seminar",
                     "refs": ["wordform-liushu", "wordform-compound", "wordform-affix", "wordform-loan",
                              "sense-synonym", "sense-color", "idiom-chengyu", "idiom-saying", "idiom-collocation", "idiom-couplet"]},
                    {"n": "中华传统文化专题研讨：节日、称谓礼仪、书法、古代文体", "en": "Traditional culture seminar",
                     "refs": ["culture-festival", "culture-appellation", "culture-art", "culture-wenzhang", "culture-calendar"]},
                    {"n": "中国革命传统作品专题研讨", "en": "Revolutionary tradition seminar",
                     "refs": ["classic-modern"]},
                    {"n": "中国现当代作家作品专题研讨", "en": "Modern Chinese writers seminar",
                     "refs": ["classic-modern", "litgenre-prose"]},
                    {"n": "跨文化专题研讨：中外礼仪、英汉表达差异、文化负载词与网络语", "en": "Intercultural seminar",
                     "refs": ["inter-etiquette", "inter-style", "inter-translate", "inter-respect", "register-internet", "pragma-register"]},
                    {"n": "学术论著专题研讨：读学术论著，写小论文与研究报告", "en": "Academic writing seminar",
                     "refs": ["genre-argument", "wgenre-expository", "info-source", "revision-polish", "wgenre-argument"]},
                ]},
            ],
        },
    ],
}

# 老 50 条节点（D-835 写定时没有 how 字段）的「做法」补表：与数学页「做法」列同口径，一句可操作的做法。
HOW = {
    "phon-syllable": "先拆声母、韵母，再定调号位置，最后连读。",
    "phon-tone": "同一个音节读四个声调，各配一个词辨义。",
    "phon-stress": "读多音节词时，把重音移到不同音节，听词义或词性变没变。",
    "orth-script": "把同音的一个汉字与一个英文单词对比写，看一个记义、一个记音。",
    "orth-units": "把词拆到最小的有义单位，再对照英文前缀、词根、后缀。",
    "orth-phonics": "用拼音字母表对照音标，读同音的字与字母组合。",
    "orth-form": "把形近或同音的字放一起组词，用词语把字固定下来。",
    "orth-case": "写一句英文，标出句首、专名、代词 I 的大写；中文对照写一遍。",
    "orth-direction": "看同一段话的两种行款，确认从左到右横排、格线位置。",
    "orth-punct": "在短文里圈出每个标点，说明为什么用这个而不是逗号或句号。",
    "number-plural": "把「们」、数量词与英文 -s 放在同一个句子里做替换。",
    "number-classifier": "数物品时先选量词，再换成英文 a／an／the 比较。",
    "number-case": "把「我的、我、我买了」三句译成英文，对照 I／me／my。",
    "number-definite": "把「这本书／一本书」翻成英文，看 the／a 的差别。",
    "number-degree": "用「更」「最」和 -er／-est 各造三个由短到长的句子。",
    "pos-content": "把一句话里的词分两堆：实词能单独答问，虚词不能。",
    "pos-noun": "在句子里圈出名词，判断它指人、物、时间还是方位。",
    "pos-verb": "把动词后面加「着／了／过」，再对照英文的 -ed／-ing。",
    "pos-adjadv": "同一个词先修饰名词、再修饰动词，看它变不变形。",
    "pos-pronoun": "用代词替换句中的人名，检查人称与数有没有跟着变。",
    "pos-prep": "把「在……里」「from…to…」套进同一个地点句里比较语序。",
    "pos-conj": "在两句之间填关联词，先读通再判断关系（因果、转折、条件）。",
    "pos-particle": "删去句中的「的、了、着、过、吗」，看句意或语气少了什么。",
    "clause-constituents": "把句子切成主谓宾，再用「谁—做什么—什么」逐块提问。",
    "clause-agreement": "换主语（我／他／他们）看英文动词加不加 -s，中文对照。",
    "clause-pattern": "把一句短话扩成带定状补的句子，再拆回基本句型。",
    "clause-question": "把陈述句改疑问句：中文加「吗」或疑问词，英文倒装。",
    "clause-wordorder": "把状语移到句首或句尾，看句子通不通、是否强调。",
    "complex-simple": "把两个短句用句号、连词、分号各连一次，比哪种更顺。",
    "complex-coord": "给两个完整句加对等连词，检查有没有变成连写句。",
    "complex-subord": "在句首加「因为／虽然／如果」，把它改成从属子句。",
    "complex-relative": "把一句长定语翻成英文的关系从句，比较先后顺序。",
    "complex-appos": "给句中人名或地名加一个同位语，用逗号隔开。",
    "tense-simple": "在同动词上换时间词（昨天／明天／每天），对照英文的 -ed／will。",
    "tense-progressive": "把「正在」加进句子，再译成 be＋-ing。",
    "tense-perfect": "在动作后加「已经……了」或「过」，再译成 have done。",
    "tense-consistency": "读一段话，圈出每个动词的时间词，看有没有前后打架。",
    "tense-voice": "把主动句改成「被」字句和 be done 被动句，看施事还在不在。",
    "tense-modal": "在动词前加「能／会／必须」或 can／must，看语气强弱。",
    "tense-mood": "把同一句改成疑问、祈使、假设三种语气，各加相应标志。",
    "tense-verbals": "把动词改成「游泳」「跑步的人」「to swim」，看它充当什么成分。",
    "errors-fragment": "给一个句子找主语与谓语，缺哪个补哪个。",
    "errors-runon": "给一逗到底的句子断句：加句号、分号或连词。",
    "errors-order": "把定语、状语换个位置读一遍，看会不会产生歧义。",
    "errors-reference": "检查代词「他、这」有没有明确指代对象，替换成名词试试。",
    "errors-logic": "把双重否定改单重，看意思是否相反；数一数否定词个数。",
    "writing-variety": "数相邻三句的句式，把重复的改成另一种长短句。",
    "rhetoric-parallel": "把并列成分拉出来对齐词性与句式，不一致的改齐。",
    "rhetoric-nominal": "把一句带「的」字结构的话缩成名词短语，看是否更紧凑。",
    "pragma-register": "把一条口语消息改写成书面通知，划掉口语词与语气词。",
}


DOMAINS = [
    {
        "id": "sound", "cn": "语音与书写", "en": "Sound & Writing",
        "blurb": "从声音到文字：音节、声调与重音、文字类型、注音与拼读、书写规范。",
        "subs": [
            {"id": "phon", "cn": "语音", "en": "Phonology",
             "blurb": "音节、声调与语调、重音与节奏", "concepts": [
                 C("phon-syllable", "音节结构", "Syllable structure", "diff",
                   "一个字一个音节：声母＋韵母＋声调，结构简单，没有辅音丛（「双」shuāng 也只是一个声母一个韵母）。",
                   "音节＝辅音＋元音（可带韵尾），有开音节／闭音节、辅音丛（strengths 一个音节三个辅音连缀）。"),
                 C("phon-tone", "声调与语调", "Tone & intonation", "only_cn",
                   "有声调：mā（妈）／má（麻）／mǎ（马）／mà（骂）靠调值区别词义；疑问语气多用句末助词「吗」，语调较平。",
                   "没有声调（不区别词义），靠句重音与语调整体升／降表疑问、感叹等语气。"),
                 C("phon-stress", "重音与节奏", "Stress & rhythm", "only_en",
                   "多音节词有轻声（东西 dōngxi 与东西 dōngxī 不同），但重音不区别词性词义；节奏以字为单位。",
                   "词重音常区别词性或词义（ˈrecord 名词／reˈcord 动词）；句重音落在信息焦点上。"),
             ]},
            {"id": "orth", "cn": "书写与正字法", "en": "Writing & Orthography",
             "blurb": "文字类型、书写单位、注音与拼读、字形辨析、大小写、标点",
             "concepts": [
                 C("orth-script", "文字类型", "Script type", "diff",
                   "汉字：表意（语素）文字，一个字一个音节、大多一个语素，字形记义不记音。",
                   "拉丁字母：表音（音素）文字，26 个字母拼成单词，字形记音不记义。"),
                 C("orth-units", "书写单位层级", "Units of writing", "diff",
                   "字 → 词。语素构成词：「学习」＝ 学＋习 两个语素；「葡萄」两个字合起来才是一个语素。",
                   "字母 → 词。字母拼成词，词内可再拆词根词缀：un- ＋ happi ＋ -ness。"),
                 C("orth-phonics", "注音与拼读工具", "Sound annotation & decoding", "same",
                   "拼音：声母＋韵母＋声调，借用 26 个拉丁字母记音（xué＝x＋üé，省写为 u）；小学一年级先学拼音再识字。",
                   "音标（IPA）与拼读规则（phonics）：字母或字母组合与发音的对应（sh、th、magic e 不发音的 e）。"),
                 C("orth-form", "字形辨析", "Form discrimination", "diff",
                   "形近字、同音字、多音字：已／己／巳；长 cháng／zhǎng；同音词「在／再」。",
                   "形近字母 b／d／p／q；同音异形词 there／their／they're、to／too／two；不规则拼写（though／thought）。"),
                 C("orth-case", "大小写与书写规范", "Case & handwriting conventions", "only_en",
                   "无大小写，替代手段是笔顺、间架结构、田字格占位与行款；专名不加标记（「长江」「星期一」照写）。",
                   "有大小写：句首、专名（人名、地名、星期、月份）与代词 I 大写；书写规范在字母笔顺、连写与拼写规则。"),
                 C("orth-direction", "书写方向总览", "Direction & layout", "same",
                   "横排从左到右（历史上竖排右起）；有稿纸格、田字格。",
                   "从左到右横排；有横线纸、四线三格（低年级）。"),
                 C("orth-punct", "标点符号用法", "Punctuation conventions", "diff",
                   "用到位：逗号、顿号（列举词语）、分号、冒号、引号（「」“”）、书名号（《》）、破折号、省略号（……）、括号；"
                   "逗号不能连接两个完整句子（「一逗到底」是病句）。",
                   "逗号、分号、冒号、破折号、省略号（…）、引号、撇号（'）、连字符、斜体（书名）；"
                   "逗号 Splice／Run-on 是常见错；逗号还用于句首成分、称呼语、附加问句、并列形容词。"),
             ]},
        ],
    },
    {
        "id": "vocab", "cn": "词汇与语义", "en": "Vocabulary & Meaning",
        "blurb": "词是什么、词的意思怎么来、怎么配、怎么查。",
        "subs": [
            {"id": "sense", "cn": "词义与义项", "en": "Sense & meaning",
             "blurb": "单义与多义、本义与引申义、同义反义、感情色彩、语境义",
             "concepts": [
                 C("sense-polysemy", "单义词与多义词", "Monosemy & polysemy", "diff",
                   "单义词少（多为专名、科技术语）；多义词多，一个词常有好几个义项，靠语境辨义（「打」可打人、打球、打水）。",
                   "一词多义同样普遍（bank 河岸／银行），但拼写与读音固定；靠上下文或词典义项编号区分。",
                   "先定句中搭配对象，再从常用义项里挑一个替进去读通。"),
                 C("sense-derive", "本义与引申义", "Literal & derived senses", "diff",
                   "词义会引申、比喻、借代：「日」本义太阳，引申为日子、光阴；「来」本义麦子，后借作往来。",
                   "多义靠词源与比喻延伸（head 头→头目→顶端）；拉丁词根义常仍留在派生词里。",
                   "查词典先看第一义项，再想它和本义的比喻／引申关系。"),
                 C("sense-synonym", "同义词与反义词", "Synonyms & antonyms", "same",
                   "同义词要在词义轻重、范围、感情色彩、搭配对象上辨析（「优秀」重于「优良」）；反义词按义项成对。",
                   "synonyms 靠语域、强度、搭配区分（big／large／huge）；反义词常靠前缀派生（happy／unhappy）。",
                   "把两个词放进同一个句子，换着读，看哪里不通顺。"),
                 C("sense-color", "词语的感情色彩", "Connotation", "same",
                   "分明褒义、贬义、中性：「成果／后果」「果断／武断」；写文时褒贬用错就是病句。",
                   "大量形容词、动词带正负含义（stubborn／determined，slim／skinny）；近义词常只差色彩。",
                   "读句子先问作者是夸还是贬，再选感情色彩相合的词。"),
                 C("sense-context", "语境义与临时义", "Contextual meaning", "same",
                   "同一个词在具体语境里会临时变义或活用（「他很阳光」的「阳光」＝开朗）；理解要「词不离句」。",
                   "词义也随上下文变化，但词性变化常带派生或同形异义（google 名词→动词）。",
                   "碰到新用法，先还原上下文，再换一个日常词替代试试。"),
             ]},
            {"id": "wordform", "cn": "构词与词源", "en": "Word formation & etymology",
             "blurb": "单纯词与合成词、造字法、词根词缀、古今义演变、外来词",
             "concepts": [
                 C("wordform-compound", "单纯词与合成词", "Morphemes & compounds", "diff",
                   "单纯词（人、葡萄、蝴蝶、巧克力）只含一个语素；合成词按结构分并列（朋友）、偏正（火车）、动宾（司机）、补充（说明）、主谓（地震）、附加（桌子）。",
                   "word 由词根与词缀构成；复合词（fireplace）与派生词（unhappiness）两条路，语素意义透明。",
                   "把词拆成最小的有义单位，再看两部分是什么结构关系。"),
                 C("wordform-liushu", "造字法（六书）", "Character formation (six methods)", "only_cn",
                   "汉字造字法：象形（日、月）、指事（上、下）、会意（休、明）、形声（江、河，形旁表意声旁表音）；转注、假用为用字法。形声字占八成以上。",
                   "字母文字没有这套造字法，对应内容是字母拼写与词根词源。",
                   "见到生字先拆偏旁：形旁猜义类，声旁猜读音。"),
                 C("wordform-affix", "词根与词缀（前缀、后缀、类词缀）", "Roots & affixes", "diff",
                   "前缀少（老、阿、第、初），后缀多（子、儿、头、者、性、化、度）；「性、化、度」近似英语词缀，能产。",
                   "前缀（un-、re-、dis-）、后缀（-ness、-tion、-able）、词根（spect 看、port 拿）成体系，派生极能产。",
                   "按「词根义＋词缀义」拼出词义，再回原文核对。"),
                 C("wordform-shift", "古今词义演变（古今异义）", "Semantic change over time", "only_cn",
                   "文言词义扩大（「江」专指长江→江河）、缩小（「臭」泛指气味→难闻）、转移（「汤」热水→菜汤）、褒贬变化（「卑鄙」出身低微→品行差）。",
                   "英语也有词义演变（nice 愚笨→美好），但需要读古英语文本才能碰上；现代文里不构成考点。",
                   "读文言先按今义译一遍，读不通就查古义。"),
                 C("wordform-loan", "外来词与借词", "Loanwords", "same",
                   "有音译（咖啡、沙发）、音意兼译（基因、幽默）、日语借形（经济、社会、干部）；外来词进汉语后很快按汉语构词规律造出派生词。",
                   "英语借词比例极高，从法语、拉丁语、希腊语大量吸收（restaurant、education、phone）；拼写与读音一起借。",
                   "遇到似懂非懂的词，查词典标注的语源（〈英〉〈日〉等）。"),
             ]},
            {"id": "idiom", "cn": "熟语与搭配", "en": "Idioms & collocation",
             "blurb": "成语、谚语歇后语惯用语、固定搭配与语块、格言对联",
             "concepts": [
                 C("idiom-chengyu", "成语", "Four-character idioms", "only_cn",
                   "四字格为主，多来自寓言（守株待兔）、史书（完璧归赵）、诗文（落英缤纷）；结构固定，不能随便换字加字。",
                   "没有四字格对应物；英语惯用语是短语动词（look after）与习语（kick the bucket），同样不能拆改。",
                   "先查词典搞清字面义与比喻义，再看它能不能带宾语。"),
                 C("idiom-saying", "谚语、歇后语与惯用语", "Proverbs, xiehouyu & set phrases", "only_cn",
                   "谚语是民间经验（「瑞雪兆丰年」）；歇后语前后两截（「泥菩萨过江——自身难保」）；惯用语多三字格（「拍马屁」）。口语气息重。",
                   "有 proverb（Proverbs 谚语）、idiom、slang；没有歇后语这种『谜面—谜底』结构。",
                   "按场合分：正式文章少用歇后语，口语交际可以活用。"),
                 C("idiom-collocation", "固定搭配与语块", "Collocation & chunks", "same",
                   "动宾、偏正、量词搭配都有习惯（「提高水平」「养成习惯」；「一匹马」不说「一头马」）。搭配不当前后是病句头号考点。",
                   "搭配同样讲习惯（make a mistake 不说 do a mistake；heavy rain 不说 strong rain）；记语块比记单词有效。",
                   "学新词时连着常跟它的动词或名词一起背。"),
                 C("idiom-couplet", "格言警句与对联", "Maxims & couplets", "only_cn",
                   "对联讲对仗与平仄（字数相等、词性相对、仄起平收）；格言警句短小，常出自经典。",
                   "英语有 quote／proverb／aphorism，但没有对联这种格律文体。",
                   "读对联先看字数与词性对不对，再看上下联末字的平仄。"),
             ]},
            {"id": "dict", "cn": "辞书与检字", "en": "Dictionaries & lookup",
             "blurb": "字典词典类型、音序检字、部首检字、笔画检字、数字辞书",
             "concepts": [
                 C("dict-types", "字典、词典与辞书类型", "Dictionary types", "same",
                   "有字典（收字，如《新华字典》）、词典（收词，如《现代汉语词典》《成语词典》）、工具书（辞海、百科全书）；有音序、部首、笔画几种排法。",
                   "同样分 learner's dictionary、thesaurus（同义词词典）、collocation dictionary、encyclopedia。",
                   "按问题选工具书：查字用字典，查词义与用法用词典。"),
                 C("dict-pinyin", "音序检字法", "Alphabetical lookup (pinyin)", "diff",
                   "音序检字法：先数拼音首字母，找大写字母区；同字母下按韵母顺序排；再按声调找。要先知道字音。",
                   "按字母表顺序排词条（alphabetical order），查词前要先拼准单词。",
                   "先确定第一个字母或拼音首字母，再顺着字母表翻。"),
                 C("dict-radical", "部首检字法", "Radical lookup", "only_cn",
                   "部首检字法：先找字的部首，数除部首外的笔画数，在《部首目录》里找到页码再翻。不知道读音时靠它。",
                   "英语没有部首；拼写不确定时靠拼写检索或音标反查。",
                   "先定部首（形旁、起笔），再数剩余笔画。"),
                 C("dict-stroke", "笔画检字与字形检索", "Stroke lookup", "only_cn",
                   "笔画检字法：数总笔画，在「难检字笔画索引」里按起笔笔形（一丨丿丶乛）找；现代辞书多只在部首、笔画两套检字法间选用。",
                   "英语无笔画概念；相近的是按字母数或词形检索（word finder）。",
                   "实在找不到部首时，数总笔画，再按第一笔的笔形找。"),
                 C("dict-digital", "数字辞书与在线检索", "Digital dictionaries", "same",
                   "电子词典、输入法拆字、语料库检索都能查字词；查网上的解释要看来源是否可靠（辞书、课标、权威媒体）。",
                   "online dictionary、corpus（BNC/COCA）、词频表可以查搭配与用法；同样要核实来源。",
                   "线上查词优先选标明出处、有释义与例句的权威辞书。"),
             ]},
        ],
    },
    {
        "id": "grammar", "cn": "语法与句法", "en": "Grammar & Syntax",
        "blurb": "词类、成分、句子怎么组；数与指称、时体与语态、常见病句。",
        "subs": [
            {"id": "number", "cn": "数与指称", "en": "Number & Reference",
             "blurb": "名词的数、量词与冠词、人称与格、有定与不定、形容词的级",
             "concepts": [
                 C("number-plural", "名词的数", "Grammatical number", "only_en",
                   "无复数屈折，替代手段是「们」（指人：同学们）、数量词（三本书）与上下文语境。",
                   "单数／复数屈折：-s／-es，不规则 man→men、child→children、foot→feet；谓语动词与主语数一致。"),
                 C("number-classifier", "量词与冠词", "Classifiers & articles", "diff",
                   "量词发达：数词后必带量词（一个人、两匹马、三张纸）；有定无定靠「这／那」与语序。",
                   "无通用量词；有定无定靠冠词 a／an／the，以及可数／不可数名词。"),
                 C("number-case", "人称代词与格", "Personal pronouns & case", "only_en",
                   "我／你／他／她／它／我们；无格屈折，所有关系加「的」（我的书）；无强调代词形态。",
                   "主格／宾格／所有格三套：I／me／my，he／him／his；所有格名词加 's（Tom's book）；有强调代词 myself／themselves。"),
                 C("number-definite", "指称的有定与不定", "Definiteness", "diff",
                   "靠「这／那／一＋量词」与语序；光杆名词可表类指（「书是人类进步的阶梯」）。",
                   "靠冠词 the／a／an、指示词 this／that／these／those 与光杆复数（Books are…）。"),
                 C("number-degree", "形容词与副词的级", "Comparative & superlative", "only_en",
                   "用「更」「最」「比较」「一点」等词汇手段，无屈折。",
                   "屈折 -er／-est（tall→taller→tallest）或 more／most（more beautiful）；不规则 good→better→best。"),
             ]},
            {"id": "pos", "cn": "词类", "en": "Parts of speech",
             "blurb": "实词与虚词、名词、动词、形容词与副词、代词、介词、连词、助词",
             "concepts": [
                 C("pos-content", "实词与虚词", "Content vs function words", "diff",
                   "分实词（名、动、形、数、量、代）与虚词（副、介、连、助、叹）；虚词靠语序与搭配起作用，不单独作成分。",
                   "分实义词（名词、动词、形容词、副词）与功能词（限定词、介词、连词、代词）；功能词数量少但用频极高。"),
                 C("pos-noun", "名词", "Nouns", "diff",
                   "名词分人物、时间、处所、方位等；无复数屈折与所有格，所属关系用「的」；抽象名词（爱、自由、理想）。",
                   "名词分普通／专有／抽象／集合（team, family）；有复数屈折与所有格 's；作主语时谓语要跟它一致。"),
                 C("pos-verb", "动词", "Verbs", "diff",
                   "动词无屈折：动作、心理、趋向、判断（是）、能愿（能、会、可以）等；时体靠「着／了／过」＋时间词。",
                   "动词有时态、人称、语态屈折；分类：实义动词、连系动词（be, seem）、助动词（do, have）。"),
                 C("pos-adjadv", "形容词与副词", "Adjectives & adverbs", "diff",
                   "形容词作定语、谓语（「花很红」）；副词修饰动词、形容词与程度（很、非常、已经）；形副同形常见（快跑／跑得快）。",
                   "形容词修饰名词，副词修饰动词／形容词／整句；常见 -ly 派生（quick→quickly），有比较级最高级；"
                   "多个形容词有固定顺序（a small red bag）。"),
                 C("pos-pronoun", "代词", "Pronouns", "diff",
                   "人称代词（我／你／他／她／它／我们）、指示代词（这／那）、疑问代词（谁／什么／哪／怎么）。",
                   "人称、所有格、反身（myself）、指示（this／that）、疑问（who／what）、关系（who／which／that）、不定（someone）等类。"),
                 C("pos-prep", "介词与方位词", "Prepositions & postpositions", "diff",
                   "方位词（上／下／里／外／前／后）＋介词（在／从／到／向／往）组成框式：「在……里」「从……到……」。",
                   "介词在名词前单用：in, on, under, to, from, with；介词短语补充时间、地点、方式。"),
                 C("pos-conj", "连词与关联词", "Conjunctions", "diff",
                   "连词常与关联词配对：因为……所以、虽然……但是、不但……而且、如果……就、即使……也。",
                   "对等连词（and, but, or, so, nor, for, yet）与从属连词（because, although, if, when）；"
                   "关联连词成对（either…or, neither…nor, not only…but also）。"),
                 C("pos-particle", "助词", "Particles", "only_cn",
                   "特有词类：结构助词（的／地／得）、时态助词（着／了／过）、语气助词（吗／呢／吧／啊）。",
                   "无对应词类，替代手段是屈折（-'s, -ed, -ing）、语序与助动词（do／does／will）。"),
             ]},
            {"id": "clause", "cn": "句子成分", "en": "Clause structure",
             "blurb": "六种成分、主谓一致、基本句型、疑问句、语序与倒装",
             "concepts": [
                 C("clause-constituents", "句子成分", "Sentence constituents", "diff",
                   "主语、谓语、宾语、定语、状语、补语六种；定语在名词前，状语常在动词前。",
                   "主语、谓语、宾语、定语、状语、表语（主系表）、宾语补足语；定语、状语常后置。"),
                 C("clause-agreement", "主谓一致与指代一致", "Agreement", "only_en",
                   "无屈折一致：「我去」「他们去」同形；语义一致（「一家人」作主语）靠语境判断。",
                   "第三人称单数动词加 -s，be 随人称变位（He walks vs They walk）；代词与先行词在人称、数上一致。"),
                 C("clause-pattern", "基本句型", "Basic clause patterns", "diff",
                   "主谓、主谓宾、主谓双宾、主谓宾补，以及名词谓语句、形容词谓语句、主谓谓语句（「他饭量很大」）。",
                   "五种：SV、SVO、SVC、SVOO、SVOC；不能写残句（fragments），两个简单句合并成合句（sentence combining）。"),
                 C("clause-question", "疑问句与疑问词", "Questions & question words", "diff",
                   "语序不变，靠语气助词「吗」与疑问代词（谁、什么、哪里、什么时候、为什么、怎么）提问：「你吃饭了吗？」",
                   "疑问靠语序倒装（Do you…? Is he…?）＋ wh- 词前置（who, what, where, when, why, how）。"),
                 C("clause-wordorder", "语序、倒装与修饰语位置", "Word order, inversion & modifiers", "diff",
                   "语序是主要语法手段：修饰语在前、多次序固定；倒装是修辞手段（「起来了吗他」少用）。",
                   "SVO 语序固定；倒装（Inversions）多用于强调、否定前置、条件句；形容词排列顺序固定，修饰语错位会造成歧义。"),
             ]},
            {"id": "complex", "cn": "复句与从句", "en": "Complex sentences",
             "blurb": "三大句型、并列复句、主从复句、关系从句、同位语",
             "concepts": [
                 C("complex-simple", "简单句、合句与复句", "Simple, compound & complex sentences", "diff",
                   "单句与复句两分：复句含两个或以上分句，分句靠关联词与语序连接（因果、转折、条件、假设、让步）。",
                   "四分：简单句（Simple）、合句（Compound）、复句（Complex）、复合句（Compound-complex）；"
                   "可把短句合并或拆开，调节节奏（sentence variety）。"),
                 C("complex-coord", "并列复句", "Coordination", "diff",
                   "并列、承接、递进、选择复句：既……又、先……再、不但……而且、或者……或者。",
                   "对等连词连接（and, but, or, so）；两句都完整才是合句，否则变连写句（run-on）。"),
                 C("complex-subord", "主从复句与从属子句", "Subordination", "diff",
                   "偏正复句：原因、转折、条件、假设、让步（因为、虽然、如果、即使）；汉语把「因为」放在前一分句也成立。",
                   "从属子句三类：名词性从句（that／what）、形容词性／关系从句、副词性从句（because／although／if／when）；"
                   "带从属词就不是独立子句。"),
                 C("complex-relative", "关系从句与定语", "Relative clauses & attributives", "diff",
                   "无关系代词：定语在名词前加「的」（「我昨天买的那本书」）；长定语会「头重脚轻」，常拆成并列分句。",
                   "关系代词 who／whom／whose／which／that 与关系副词 where／when／why 引导定语从句，从句在名词后；"
                   "非限定从句用逗号隔开。"),
                 C("complex-appos", "同位语", "Appositives", "diff",
                   "同位语与所指成分并列（「北京，中国的首都」），用逗号隔开，多用于说明、补注。",
                   "同位语短语（appositive phrases）放在名词后（Tom, my best friend）；非限定同位语加逗号，限定同位语不加。"),
             ]},
            {"id": "tense", "cn": "时体与语态", "en": "Tense, aspect & voice",
             "blurb": "一般时、进行体、完成体、时态一致、语态、情态、语气、非谓语动词",
             "concepts": [
                 C("tense-simple", "一般时（过去、现在、将来）", "Simple tenses", "only_en",
                   "无时态屈折：靠时间词（昨天、明天、已经）与助词「了／过」；同一动词形式不变。",
                   "时态屈折：一般现在时（walk／walks）、一般过去时（walked，不规则 sat、hid、told）、一般将来时（will walk）。"),
                 C("tense-progressive", "进行体", "Progressive", "diff",
                   "用「在／正在……着」或「正在＋动词」表进行（「他正在写作业」）。",
                   "be＋-ing：现在进行（is walking）、过去进行（was walking）、将来进行（will be walking）。"),
                 C("tense-perfect", "完成体", "Perfect", "diff",
                   "用「已经……了」「过」（经历过）与「了」表完成、变化；无独立的完成时形式。",
                   "have／had／will have ＋ 过去分词：现在完成（have walked）、过去完成（had walked）、将来完成（will have walked）。"),
                 C("tense-consistency", "时态与体的一致", "Tense consistency", "only_en",
                   "无时态可切，连贯靠时间词、关联词与语境；常见问题是时间词前后矛盾（「昨天我去图书馆借书，明天我要还书」要交代清楚）。",
                   "长段落写作里保持时态一致，避免不合理切换（inappropriate shifts in verb tense）与无意义语态混用。"),
                 C("tense-voice", "主动语态与被动语态", "Active & passive voice", "diff",
                   "被动语态用「被／叫／让＋施事」；更常见的是受事主语句（「饭做好了」「书放在桌上」），不出现施事。",
                   "be＋过去分词（The book was read）；被动在说明文、学术写作用得多；避免无意义地混用主动与被动。"),
                 C("tense-modal", "情态与能愿动词", "Modal auxiliaries", "diff",
                   "情态靠能愿动词（能、会、可以、可能、必须、应该、愿意）＋副词（大概、一定）；无形态变化。",
                   "情态助动词 can, may, must, should, would, could 后用动词原形；表能力、许可、义务、推测。"),
                 C("tense-mood", "语气（直陈、疑问、祈使、感叹、虚拟）", "Mood", "diff",
                   "靠语序与语气助词（吗、呢、吧、啊）区分疑问、祈使、感叹；无虚拟形态，假设用「要是……就……」或「如果……就……」。",
                   "直陈（Indicative）、祈使（Imperative）、疑问（Interrogative）、条件（Conditional）与虚拟（Subjunctive，If I were you…）。"),
                 C("tense-verbals", "非谓语动词（动名词、分词、不定式）", "Verbals", "only_en",
                   "无动名词／分词／不定式的形态变化：动词短语可直接作主语、定语（「游泳很有用」「跑步的人」），或用「……的」名词化。",
                   "动名词 -ing 作名词、分词 -ing／-ed 作形容词或状语、不定式 to do 作主语、宾语、补语；同一 -ing 有两种词性。"),
             ]},
            {"id": "errors", "cn": "常见错误与病句", "en": "Common errors",
             "blurb": "成分残缺、句式杂糅与连写、语序与修饰语错位、搭配与指代、逻辑与否定",
             "concepts": [
                 C("errors-fragment", "成分残缺（残句）", "Fragments", "same",
                   "病句类型：成分残缺（缺主语、缺谓语、缺宾语）；「通过这次活动，使我明白了……」是典型缺主语。",
                   "Sentence fragments：没有主语或没有谓语、或从句单独成句；标点与连写句互为镜像。"),
                 C("errors-runon", "句式杂糅与连写句", "Run-ons & blended sentences", "same",
                   "病句类型：句式杂糅（两套句式混用，「之所以……是因为……」与「……原因是……」混在一起）、一逗到底。",
                   "Run-on sentences／comma splices：两个完整句用逗号直接连，或毫无标点；要用句号、分号或连词分开。"),
                 C("errors-order", "语序不当与修饰语错位", "Misplaced & dangling modifiers", "same",
                   "病句类型：语序不当（多项定语次序、关联词位置）、修饰语歧义（「他在火车上写标语」可两解）。",
                   "Misplaced modifiers（修饰语错位）与 dangling modifiers（悬垂修饰语：分词短语的主语不是句子主语）。"),
                 C("errors-reference", "搭配不当与指代不明", "Collocation & reference", "same",
                   "病句类型：搭配不当（「提高……水平」可以，其余搭配要查）、指代不明（「他告诉小明他通过了考试」）。",
                   "Vague pronouns（指代不明）、代词与先行词在人称／数上不一致、人称与单复数不当转换。"),
                 C("errors-logic", "逻辑与否定", "Logic & negation", "same",
                   "病句类型：不合逻辑（否定失当、前后矛盾、分类不当、强加因果）；双重否定表肯定要数清楚。",
                   "Double negatives 表肯定；定语与修饰语错置会造成逻辑错；要保持段内语气与时态连贯。"),
             ]},
        ],
    },
    {
        "id": "reading", "cn": "篇章与阅读", "en": "Discourse & Reading",
        "blurb": "文本怎么搭、怎么读、读什么。",
        "subs": [
            {"id": "genre", "cn": "文体与体裁", "en": "Text types",
             "blurb": "记叙文、说明文、议论文、应用文四大实用文体",
             "concepts": [
                 C("genre-narrative", "记叙文", "Narrative writing", "same",
                   "六要素：时间、地点、人物、起因、经过、结果；常用第一人称或第三人称，以叙述、描写为主，抒情议论为辅。",
                   "对应 narrative／personal narrative／story：同样讲 setting、characters、plot、point of view。",
                   "先找六要素，再看详写的是哪一段、为什么详写。"),
                 C("genre-expository", "说明文", "Expository text", "same",
                   "抓说明对象与特征；说明顺序（时间、空间、逻辑）；说明方法（举例子、列数字、打比方、作比较、分类别）。",
                   "对应 expository／informational text：main idea、supporting details、text features（headings、captions）。",
                   "先圈说明对象，再逐段找说明方法及其作用。"),
                 C("genre-argument", "议论文", "Argumentative writing", "same",
                   "三要素：论点、论据、论证；结构常见「提出问题—分析问题—解决问题」或总分总；论证方法有举例、道理、对比、比喻。",
                   "对应 argument／persuasive essay：claim、evidence、reasoning、counterargument。",
                   "先找中心论点，再看每段用什么材料证明它。"),
                 C("genre-applied", "应用文", "Practical writing", "same",
                   "便条、请假条、留言条、书信、通知、启事、日记、读（观）后感、倡议书；格式固定（称呼、正文、祝语、署名、日期）。",
                   "对应 emails、letters、notes、notices：同样有固定的格式与礼貌语。",
                   "写前先对格式：写给谁、什么事、要不要署名与日期。"),
             ]},
            {"id": "struct", "cn": "篇章结构", "en": "Text structure",
             "blurb": "段落层次、行文顺序、过渡照应、开头结尾、线索伏笔",
             "concepts": [
                 C("struct-paragraph", "段落与层次", "Paragraphs & sections", "same",
                   "自然段与意义段（结构段）；常见结构：总分、分总、总分总、并列、递进、对照。",
                   "topic sentence＋supporting details；文章分 introduction／body／conclusion。",
                   "先画段落提纲，把意思相近的段并成一层。"),
                 C("struct-order", "行文顺序", "Order of organization", "same",
                   "时间顺序、空间顺序、逻辑顺序（由总到分、由因到果、由主到次）；说明文与记叙文都靠顺序组织材料。",
                   "chronological、spatial、order of importance、problem–solution、cause–effect。",
                   "找标志词（首先、接着、后来；上下左右；因为、所以）判顺序。"),
                 C("struct-cohesion", "过渡与照应（衔接）", "Cohesion & transitions", "same",
                   "过渡句、过渡段承上启下；首尾照应、伏笔照应；指代与关联词把句子粘起来。",
                   "transition words（however、therefore、in addition）与 pronoun reference 实现衔接。",
                   "看前后两段话题变了没有，变了的地方多半有过渡句。"),
                 C("struct-openclose", "开头、结尾与详略", "Openings, endings & emphasis", "same",
                   "开头可开门见山、设置悬念、描写引入；结尾可总结全文、照应开头、点明主旨；详略由中心决定。",
                   "hook／lead、thesis statement；conclusion 回扣 thesis，详略看论证重点。",
                   "问自己：这一段不写行不行？不行才详写。"),
                 C("struct-clue", "线索与伏笔", "Clues & foreshadowing", "only_cn",
                   "线索可以是物（一件毛衣）、事、人、情；伏笔先埋后应，推动情节。这是语文阅读与写作的常用术语。",
                   "英语文学用 motif、symbol、foreshadowing 来讲，与线索最近的是 motif（反复出现的意象）。",
                   "找贯穿全文反复出现的人、物或句子，那就是线索。"),
             ]},
            {"id": "strategy", "cn": "阅读策略", "en": "Reading strategies",
             "blurb": "朗读与默读、略读浏览、精读批注、预测推断、比较群文",
             "concepts": [
                 C("strategy-readaloud", "朗读与默读", "Reading aloud & silent reading", "same",
                   "朗读要求正确、流利、有感情，注意停顿、重音、语调；默读不出声、不指读，有一定速度（小学每分钟不少于 300 字，初中不少于 500 字）。",
                   "英语同样分 read aloud（fluency、prosody）与 silent reading（速度与理解）。",
                   "朗读前先标停顿与重音；默读时用手指着会被老师提醒。"),
                 C("strategy-skim", "略读与浏览", "Skimming & scanning", "same",
                   "略读看标题、首尾段、每段首句抓大意；浏览按关键词快速找信息（人名、时间、数字）。",
                   "skimming 抓 gist、scanning 找 specific information，两种都要先看 headings。",
                   "先读每段第一句和最后一句，再决定哪段精读。"),
                 C("strategy-close", "精读与圈点批注", "Close reading & annotation", "same",
                   "逐句读，圈关键词、画中心句、写旁批；推敲词句在语境里的意义与作用。",
                   "close reading：annotate（highlight、margin notes）、作者用词与修辞效果。",
                   "不动笔墨不读书：圈—画—批三步走。"),
                 C("strategy-infer", "预测、推断与质疑", "Predicting & inferring", "same",
                   "读前看题目猜内容，读中据上下文推断词义与下文，读后对不理解的地方提出疑问。",
                   "predicting、making inferences、asking questions 同属阅读策略。",
                   "先盖住后文猜两句，再对照原文看猜对多少。"),
                 C("strategy-compare", "比较阅读与群文阅读", "Comparative reading", "same",
                   "把同一主题或同一作家的两篇（多篇）放在一起比：比内容、比写法、比情感。",
                   "compare–contrast reading、paired passages；常画 Venn diagram 比异同。",
                   "先各用一句话概括两篇，再列「同在哪里、不同在哪里」。"),
             ]},
            {"id": "info", "cn": "信息类文本", "en": "Informational text",
             "blurb": "非连续性文本、说明方法、信息来源、跨媒介阅读、新闻通讯",
             "concepts": [
                 C("info-noncontinuous", "非连续性文本", "Non-continuous text", "same",
                   "由图表、目录、说明书、广告、地图等组合成的文本；要能从图文之间提取并整合信息。",
                   "对应 infographics、charts、manuals、webpages；同样考信息整合。",
                   "先看标题与图注，再分类找「哪张图回答哪个问题」。"),
                 C("info-method", "说明方法与说明顺序", "Expository techniques", "same",
                   "举例子、列数字、打比方、作比较、分类别、摹状貌；作用都用「具体准确地说明了……」来答。",
                   "英语说明文常见 examples、statistics、comparisons、definitions；不单独命名说明方法。",
                   "先标说明对象，再逐句圈「举了什么例、列了什么数」。"),
                 C("info-source", "信息来源与资料检索", "Sources & research", "same",
                   "利用图书馆、网络搜集资料，查证出处；区分事实与观点，看来源是否可靠。",
                   "同样讲 source credibility、fact vs opinion、citing sources。",
                   "看到数据先找它出自哪份报告、哪年发布的。"),
                 C("info-media", "跨媒介阅读与呈现", "Multimodal reading", "same",
                   "读图、看视频、听音频都是阅读；能用文字、图表、演示文稿等多种媒介呈现探究结果。",
                   "multimodal texts：print、image、audio、video；write across media。",
                   "同一条信息换两种媒介表达，比哪种说得更清楚。"),
                 C("info-news", "新闻与通讯", "News & reports", "same",
                   "新闻讲时效与事实：标题、导语、主体、背景、结语；通讯更详，有人物与细节。",
                   "news report 结构倒金字塔（inverted pyramid）：headline、lead、body；feature story 更像特写。",
                   "读新闻先看导语，找出「何时何地何人何事」。"),
             ]},
            {"id": "whole", "cn": "整本书阅读", "en": "Whole-book reading",
             "blurb": "整本书阅读方法、名著、读书笔记、专题探究",
             "concepts": [
                 C("whole-method", "整本书阅读方法", "Whole-book reading methods", "same",
                   "看封面目录序跋、定阅读计划、做批注与进度标记、读完整理人物表或情节线；不同体裁用不同读法。",
                   "preview、reading schedule、annotation、book talk；同样强调读完整本并留下痕迹。",
                   "先翻目录与前言，再定「每天读几页、几天读完」。"),
                 C("whole-classic", "名著阅读（古典与现代）", "Reading classics", "diff",
                   "课标推荐：小学以童话、寓言、民间故事为主；初中每学年读两三部名著（《朝花夕拾》《西游记》《骆驼祥子》《水浒传》《红星照耀中国》等）；高中整本书阅读任务群读《论语》《红楼梦》等。",
                   "英语母语课标未统一规定书单，由学校或州定（常读 Anchor texts、新经典小说）；阅读方式相同。",
                   "边读边填人物关系表与情节大事记。"),
                 C("whole-notes", "读书笔记与读后感", "Reading notes & response", "same",
                   "摘抄、提纲、批注、心得、读后感（引—议—联—结）；写读书笔记是整本书阅读的硬任务。",
                   "reading log、journal response、summary＋reflection；同样要求引原文再谈感受。",
                   "读完一章就写三句话：讲什么、哪里打动我、我怎么想。"),
                 C("whole-inquiry", "专题探究与读书会", "Inquiry & book clubs", "same",
                   "围绕一个人物、一个主题或一种写法查资料、做小报或汇报，开展班级读书会。",
                   "literature circles、book club discussion、research project；同样先分工再分享。",
                   "定一个小问题（如「孙悟空为什么变了几次」），带着问题重读。"),
             ]},
        ],
    },
    {
        "id": "writing", "cn": "表达与写作", "en": "Composition & Writing",
        "blurb": "从审题到修改成文。",
        "subs": [
            {"id": "process", "cn": "写作过程", "en": "Writing process",
             "blurb": "审题立意、观察选材、提纲布局、起草分段、读者意识",
             "concepts": [
                 C("process-topic", "审题与立意", "Prompt analysis & thesis", "same",
                   "先圈题目里的限制词（时间、地点、对象、文体），再定中心：写什么事、表达什么情感或看法；立意要真、小、新。",
                   "英语写作同样先读 prompt、圈 task words，再定 thesis 或 focus。",
                   "把题目改写成一句话「要我写什么、写到什么程度」。"),
                 C("process-material", "观察与选材", "Observation & material", "same",
                   "留心观察周围事物，积累素材（生活小事、阅读所得）；选材要真实、典型、新颖，舍得丢掉与中心无关的材料。",
                   "brainstorming、journaling 积累素材；选 supporting details 贴合 topic。",
                   "动笔前先列三件能写的事，挑最熟、最有细节的那件。"),
                 C("process-outline", "列提纲与布局", "Outlining", "same",
                   "总—分—总、并列、递进几种结构；先定段序，再定每段写什么、哪段详写。",
                   "outline：introduction／body paragraphs（每段一个 topic sentence）／conclusion。",
                   "先写五条提纲，每条一句话，再动笔。"),
                 C("process-draft", "起草与分段表述", "Drafting & paragraphing", "same",
                   "一段一个中心意思，段首常有中心句；用关联词承接；不会写的字先空着，写完再查。",
                   "topic sentence＋supporting details，段落之间用 transitions；drafting 时不追求完美。",
                   "一段只讲一件事，段首写一句概括语。"),
                 C("process-audience", "读者意识与表达目的", "Audience & purpose", "same",
                   "写作是为了自我表达和与人交流：写给谁看、要达到什么目的，决定用词、语气与详略。",
                   "audience、purpose、tone 三问是英语写作的基本框架。",
                   "动笔前问：读的人是同学、老师还是陌生人？我要他看完后想什么？"),
             ]},
            {"id": "wgenre", "cn": "文体写作", "en": "Writing by genre",
             "blurb": "记叙文、说明文、议论文、应用文、想象与文学写作",
             "concepts": [
                 C("wgenre-narrative", "记叙文写作", "Narrative writing", "same",
                   "写清六要素；用细节描写（动作、语言、神态、心理、环境）写人记事；有波澜，有真情实感；开头结尾扣题。",
                   "narrative essay：show, don't tell；用 sensory details、dialogue 推进故事。",
                   "把最动人一个瞬间慢下来写，其余一笔带过。"),
                 C("wgenre-expository", "说明文写作", "Expository writing", "same",
                   "抓住说明对象特征，按一定顺序，用恰当的说明方法；语言要准确、简洁，少用抒情。",
                   "expository essay：thesis→explain with facts/examples→conclusion；语言客观。",
                   "先列对象的三条特征，每条配一个说明方法。"),
                 C("wgenre-argument", "议论文写作", "Argumentative writing", "same",
                   "论点明确、论据充足、论证合理；常用正反对比、举例论证、道理论证；反驳时要先立后破。",
                   "argument essay：claim→evidence→warrant→counterclaim→rebuttal。",
                   "写完每段问一句：这段能不能证明中心论点？"),
                 C("wgenre-applied", "应用文写作", "Practical writing", "same",
                   "书信、便条、请假条、通知、启事、倡议书、演讲稿、读后感；按格式写，用语得体。",
                   "letter／email、notice、speech、report；格式与语气随对象变。",
                   "先把格式框架写出来，再往格子里填内容。"),
                 C("wgenre-creative", "想象与文学写作", "Creative writing", "same",
                   "写想象作文、儿童诗、小小说、剧本；可虚构，但要合情合理、有形象、有情感。",
                   "creative writing：stories、poems、scripts；同样允许虚构但要说圆。",
                   "设一个「如果……会怎样」的问题，顺着它往下编。"),
             ]},
            {"id": "revision", "cn": "修改与润色", "en": "Revision & editing", "blurb": "句子多样性与合并、语言锤炼、互评互改", "concepts": [
                 C("writing-variety", "句子的多样与合并", "Sentence variety & combining", "same",
                   "长短句交错、整散结合；把两个短句合成递进／因果复句，把长句拆开；开头不要千篇一律。",
                   "Combining short sentences；变换句子长度与开头（sentence variety），避免反复同一句式，提升节奏与语气一致性。",
                   "数一数相邻三句是不是同一个句式，换掉一句。"),
                 C("revision-polish", "语言锤炼与润色", "Polishing language", "same",
                   "删去重复、啰唆的词句；把「很」「非常」换成具体描写；读一读，改掉拗口的句子。",
                   "word choice、concision、avoid repetition；朗读一遍听节奏。",
                   "大声读一遍，读不顺的地方就是要改的地方。"),
                 C("revision-peer", "交换修改与互评", "Peer review", "same",
                   "写完自己先读一遍改，再与同学交换互改；按「是否扣题、条理是否清楚、语言有没有病句」三项说意见。",
                   "peer review checklist：clarity、organization、grammar、spelling。",
                   "先夸一处，再提一条能改的建议。"),
             ]},
        ],
    },
    {
        "id": "literature", "cn": "文学与文化", "en": "Literature & Culture",
        "blurb": "体裁、修辞、经典文本与文化常识。",
        "subs": [
            {"id": "litgenre", "cn": "文学体裁", "en": "Literary genres",
             "blurb": "诗歌、散文、小说、戏剧四大文学体裁",
             "concepts": [
                 C("litgenre-poetry", "诗歌", "Poetry", "same",
                   "分行、押韵、有节奏；按内容分叙事诗、抒情诗、哲理诗，按形式分古体诗、近体诗（律诗、绝句）、词、曲、新诗。",
                   "poem：lines、stanzas、rhyme、meter、imagery；分 narrative、lyric、free verse。",
                   "先读出声找节奏，再看意象与情感。"),
                 C("litgenre-prose", "散文", "Prose / essay", "same",
                   "分叙事散文、抒情散文、议论散文；形散神聚，语言自由，常写真人真事真感情。",
                   "对应 essay、memoir、personal narrative；同样讲形散神不散（unity of theme）。",
                   "找贯穿全文的「神」（情感或主旨），再看材料怎么围着它转。"),
                 C("litgenre-fiction", "小说", "Fiction", "same",
                   "三要素：人物、情节、环境；情节分开端、发展、高潮、结局；有叙述视角与描写方法。",
                   "fiction：character、plot、setting、point of view、theme、conflict。",
                   "画一张情节曲线：开端—发展—高潮—结局。"),
                 C("litgenre-drama", "戏剧", "Drama", "same",
                   "剧本由人物对话（台词）与舞台说明组成；按冲突性质分悲剧、喜剧、正剧；按场次分幕、场。",
                   "drama／play：dialogue、stage directions、acts and scenes、tragedy／comedy。",
                   "先读舞台说明定场景，再读台词看冲突。"),
             ]},
            {"id": "rhetoric", "cn": "修辞", "en": "Rhetoric", "blurb": "比喻比拟、借代夸张、排比对偶、设问反问、平行结构、名词化", "concepts": [
                 C("rhetoric-metaphor", "比喻与比拟", "Metaphor & personification", "same",
                   "比喻分明喻（像、好像）、暗喻（是、成了）、借喻；本体＋比喻词＋喻体。比拟分拟人、拟物。",
                   "simile（like／as）、metaphor（is）、personification；同样比较本体与喻体。",
                   "找出「把什么比作什么」，再问比出了哪一点相似。"),
                 C("rhetoric-hyperbole", "借代与夸张", "Metonymy & hyperbole", "same",
                   "借代用相关事物代替本体（「人面不知何处去」以「人面」代姑娘）；夸张扩大或缩小特征（「白发三千丈」）。",
                   "metonymy／synecdoche 与 hyperbole／exaggeration 对应。",
                   "看句子里有没有「换名」或「说大话」的词。"),
                 C("rhetoric-question", "设问与反问", "Rhetorical questions", "same",
                   "设问自问自答，引人注意；反问只问不答，答案就在问句里，语气更强。",
                   "rhetorical question：答案不言自明，用于强调或引起思考。",
                   "看问号后面有没有答案：有是设问，没有是反问。"),
                 C("rhetoric-parallel", "平行结构与排比、对偶", "Parallelism", "same",
                   "排比（三个及以上结构相似的短语或句子）与对偶（两两相对）；用来增强气势与节奏，但不要为排比硬凑。",
                   "Parallel structure／parallelism：并列成分语法形式一致（动名词配动名词、不定式配不定式）；是 SAT/ACT 与正式写作的高频考点。",
                   "检查并列成分的词性与句式是否一致。"),
                 C("rhetoric-nominal", "名词化", "Nominalization", "diff",
                   "把动词、形容词转成名词性成分：用「……的」字结构、「性、化、度」等后缀（「他的到来」「可读性」）；学术语体常用，但要防「的的不休」。",
                   "Nominalization：把动词或形容词变成名词（arrive→arrival, decide→decision）；正式学术语体常见，用多了句子发闷（zombie nouns）。",
                   "把「我们分析了数据」改成「对数据的分析」，看句子是否更紧凑。"),
             ]},
            {"id": "classic", "cn": "经典与名著", "en": "Classics",
             "blurb": "古代诗词曲、浅易文言文、古典小说、现当代名家、外国名著",
             "concepts": [
                 C("classic-shice", "古代诗词曲", "Classical poetry", "only_cn",
                   "诗（古体诗、近体诗：律诗、绝句）、词（词牌、上下阕）、曲（散曲、杂剧）；小学到高中背诵优秀诗文，初中 80 篇（段）起。",
                   "英语对应 poetry 的 ballad、sonnet、blank verse；没有按声律与词牌分的体系。",
                   "读诗先看题目与作者，再抓意象，最后说情感。"),
                 C("classic-wenyan", "文言文（浅易）", "Classical Chinese", "only_cn",
                   "初中读浅易文言文，借助注释与工具书理解；积累实词、虚词（之乎者也）、通假字、古今异义、特殊句式（判断、被动、倒装、省略）。",
                   "英语对应 Early Modern English／Old English 文本，只在文学史里读，不要求日常写作使用。",
                   "先圈虚词，再看句式，最后连起来译一遍。"),
                 C("classic-novels", "古典小说与四大名著", "Classical novels", "only_cn",
                   "四大名著《西游记》《水浒传》《三国演义》《红楼梦》；另有《儒林外史》《聊斋志异》等；章回体，回目对仗。",
                   "英语对应 the canon（莎士比亚、狄更斯、奥斯汀等），但无章回体。",
                   "读回目猜情节，再核对原文。"),
                 C("classic-modern", "现当代名家名作", "Modern & contemporary literature", "same",
                   "鲁迅《朝花夕拾》《呐喊》、老舍《骆驼祥子》、巴金、朱自清、冰心、沈从文、曹禺等；读其文知其人。",
                   "对应英美现当代经典（Hemingway、Fitzgerald、Morrison 等），同样要结合作者与时代背景。",
                   "做一张「作者—作品—风格关键词」卡片。"),
                 C("classic-foreign", "外国文学名著", "Foreign classics in translation", "same",
                   "《伊索寓言》《海底两万里》《钢铁是怎样炼成的》《简·爱》《老人与海》等；读译本要留意译者与时代。",
                   "对应 world literature／translated classics；英语母语学生读原著。",
                   "先了解故事梗概与背景，再摘精彩段落细读。"),
             ]},
            {"id": "culture", "cn": "文化常识", "en": "Cultural knowledge",
             "blurb": "传统节日、姓名称谓与礼仪、历法纪年、书法艺术、古代文体",
             "concepts": [
                 C("culture-festival", "传统节日与习俗", "Traditional festivals", "only_cn",
                   "春节、元宵、清明、端午、中秋、重阳；各有来历、习俗与诗词（清明扫墓、端午赛龙舟包粽子、中秋赏月）。",
                   "英语对应 Christmas、Thanksgiving 等本国节日；中国节日用拼音或译名（Spring Festival）。",
                   "把节日与习俗、诗词、日期三样连起来记。"),
                 C("culture-appellation", "姓名称谓与礼仪（敬辞谦辞）", "Names, titles & honorifics", "only_cn",
                   "姓＋名、字、号；称谓（令尊、家父、犬子、拙作、惠赠、垂询）；平辈称字，尊称用「令、尊、贤」，自称用「家、舍、愚、拙」。",
                   "英语只有 Mr／Mrs／Ms／Dr 与 first name／family name，无敬谦辞体系，靠 please／would you mind 表礼貌。",
                   "看主语是谁：称对方用敬辞，称自己用谦辞。"),
                 C("culture-calendar", "历法与纪年（天干地支、节气）", "Calendar & solar terms", "only_cn",
                   "天干地支纪年（甲子、乙丑）、生肖；二十四节气（立春、惊蛰、清明、冬至）；古代计时（子时、午时、更）。",
                   "英语用公历与星期/月份名称，无干支与节气体系；Chinese zodiac 作为文化词介绍。",
                   "背节气歌，再对照公历日期记。"),
                 C("culture-art", "书法与传统艺术", "Calligraphy & traditional arts", "only_cn",
                   "书体：篆、隶、楷、行、草；文房四宝（笔墨纸砚）；京剧、国画、对联、剪纸等传统艺术。",
                   "英语对应 calligraphy、ink painting、opera；无书体演变体系。",
                   "按「书体—朝代—代表人物」三列记。"),
                 C("culture-wenzhang", "古代文体常识", "Classical text genres", "only_cn",
                   "记、序、说、铭、表、志、赋、论、传、书等：如《岳阳楼记》《送东阳马生序》《马说》《陋室铭》《出师表》。",
                   "英语无对应文体体系；最近的是 essay、letter、treatise。",
                   "看题目末字：记是记叙，说是说理，铭表多托物言志或陈情。"),
             ]},
        ],
    },
    {
        "id": "pragma", "cn": "语用与交际", "en": "Pragmatics & Communication",
        "blurb": "话在语境里怎么用：语体、礼貌、意图、跨文化。",
        "subs": [
            {"id": "register", "cn": "语体与礼貌", "en": "Register & politeness", "blurb": "语体切换、谦辞敬辞、网络语与新兴表达", "concepts": [
                 C("pragma-register", "语体切换（口语 / 书面 / 正式学术）", "Register", "same",
                   "口语、书面语、文言残留与网络语之间切换：口语句多短句、语气词；书面语多复句、关联词；正式场合少用口语词与语气词。",
                   "Formal academic vs informal register：缩写、第一人称 I、短语动词偏口语；被动、名词化、拉丁词根的词更书面。写作时保持语体一致。",
                   "写前先定场合，再挑口语词还是书面词。"),
                 C("register-honorific", "谦辞与敬辞", "Honorifics & humble terms", "only_cn",
                   "「令尊／家父」「惠赠／敬赠」「垂询／请教」「拙作／大作」；说对方用敬辞，说自己用谦辞。口语与书面信函都讲。",
                   "英语无成系统的敬谦辞，靠情态与礼貌句式（Could you possibly…? I was wondering if…）。",
                   "看句子的主语：是对方就用敬辞，是自己就用谦辞。"),
                 C("register-internet", "网络语与新兴表达", "Internet language & neologisms", "same",
                   "缩略（「yyds」「破防了」）、谐音、表情包与梗；正式写作与考试不提倡使用，日常交流可观察其构词法。",
                   "英语 internet slang 同样有缩写（lol、brb）、emojis、memes；正式写作用 standard English。",
                   "判断场合：发给朋友可以，写进作文要换回书面语。"),
             ]},
            {"id": "intent", "cn": "语境与意图", "en": "Context & intention", "blurb": "语境与情境、言外之意、目的与对象、礼貌得体", "concepts": [
                 C("intent-context", "语境与情境", "Context", "same",
                   "上下文（前后句）、情景语境（时间地点场合人物）、文化语境三层；理解一句话三个都要看。",
                   "linguistic context、situational context、cultural context 三分法相同。",
                   "理解一句话前先找：谁在什么时候对谁说。"),
                 C("intent-implicature", "言外之意与潜台词", "Implicature", "same",
                   "不直说而让对方体会：反语、委婉（「你再考虑考虑」有时是不赞成）、暗示；读文章要听出弦外之音。",
                   "implicature、sarcasm、euphemism；同样靠语境推断。",
                   "字面意思说不通时，换一个相反或委婉的意思再读一遍。"),
                 C("intent-audience", "表达目的与对象意识", "Purpose & audience awareness", "same",
                   "同一件事对老师、同学、陌生人说法不同：目的决定详略与语气，对象决定称呼与用词。",
                   "purpose（inform／persuade／entertain）＋audience 决定 tone 与 diction。",
                   "开口前先想：我说给谁听？想让他做什么？"),
                 C("intent-politeness", "礼貌原则与得体", "Politeness & appropriateness", "same",
                   "称呼得体、语气委婉、不打断对方；请求用「请」「能不能」，拒绝要留余地（「我尽量」）。",
                   "polite requests（Could you…?）、softening、turn-taking；同样讲 face‑saving。",
                   "把「给我」换成「请帮我」，把「不行」换成「可能不太方便」。"),
             ]},
            {"id": "oral", "cn": "口语交际", "en": "Oral communication", "blurb": "倾听转述、讲述复述、演讲发言、讨论辩论、采访主持", "concepts": [
                 C("oral-listen", "倾听与转述", "Listening & retelling", "same",
                   "认真耐心听，抓住要点，能简要转述；听故事能复述大意与感兴趣的情节。",
                   "active listening、paraphrasing／retelling key points。",
                   "听完用「他主要说了三点……」复述一遍，对照漏了什么。"),
                 C("oral-tell", "讲述与复述", "Telling & retelling", "same",
                   "讲述见闻要清楚明白，说出感受想法；复述故事力求具体生动，有顺序、有细节。",
                   "storytelling、summary retelling；同样讲顺序与细节。",
                   "按「先……接着……最后……」把话说完整。"),
                 C("oral-speech", "演讲与发言", "Public speaking", "same",
                   "观点明确、条理清楚、语气语调适当；有开场、主体、结尾；眼神与手势配合。",
                   "speech：signposting（first、second）、eye contact、pace and volume。",
                   "先写三条提纲，再站着讲一遍计时。"),
                 C("oral-debate", "讨论与辩论", "Discussion & debate", "same",
                   "讨论要围绕话题、尊重对方；辩论分清立场、摆事实讲道理、学会反驳与总结。",
                   "class discussion、debate：claim、evidence、rebuttal、respectful disagreement。",
                   "先复述对方观点再反驳，不人身攻击。"),
                 C("oral-interview", "采访与主持", "Interviewing & hosting", "same",
                   "采访前列问题清单，提问要具体、有追问；主持要控流程、接得住话。",
                   "interview questions（open vs closed）、hosting／moderating。",
                   "把「你开心吗」改成「当时你最想做什么」。"),
             ]},
            {"id": "inter", "cn": "跨文化交际", "en": "Intercultural communication", "blurb": "中外礼仪称呼、英汉表达差异、文化负载词、跨文化理解", "concepts": [
                 C("inter-etiquette", "中外礼仪与称呼差异", "Etiquette & forms of address", "diff",
                   "汉语直呼长辈用亲属称谓（叔叔、阿姨），英语直呼名字；汉语自谦，英语接受赞美常说 Thank you。",
                   "英语重个体与平等：first name 通行，赞美直接回应 thanks；汉语常先推辞。",
                   "遇到称呼拿不准时，跟随对方自我介绍的方式称呼。"),
                 C("inter-style", "英汉思维与表达差异", "Rhetorical differences", "diff",
                   "汉语篇章多「起承转合」，先铺垫后点题（螺旋式）；句式重意合，靠语序与语境连起来。",
                   "英语篇章重直线推进，先亮 thesis 再论证；句式重形合，靠连接词与从句标关系。",
                   "写英语时先给中心句；读汉语时先耐住铺垫。"),
                 C("inter-translate", "文化负载词与翻译", "Culture-loaded words & translation", "diff",
                   "「饺子」「对联」「青花瓷」「面子」这类词在英语里没有现成词，只能音译、直译加注或找近似说法。",
                   "对应 culture-specific items：dumplings／couplets／blue-and-white porcelain；也可拼音＋解释。",
                   "先判断对方有没有这个概念，再决定音译还是解释。"),
                 C("inter-respect", "跨文化理解与尊重", "Intercultural understanding", "same",
                   "不同文化的禁忌、习俗与价值观要理解尊重；用对方能接受的方式介绍本国文化。",
                   "同样强调 cultural awareness、avoiding stereotypes、code-switching。",
                   "先问一句「你们那儿通常怎么做」，再介绍自己的。"),
             ]},
        ],
    },
]


def iter_subs():
    for d in DOMAINS:
        for s in d["subs"]:
            yield d, s


def iter_nodes():
    for d, s in iter_subs():
        for c in s["concepts"]:
            yield d, s, c


# 老节点（D-835 写定的 50 条）没有自带 how，这里从 HOW 表补进节点
for _d, _s, _c in iter_nodes():
    if not _c.get("how"):
        _c["how"] = HOW.get(_c["id"], "")


def node_index():
    """id → (域, 子域, 节点)。"""
    return {c["id"]: (d, s, c) for d, s, c in iter_nodes()}


def _iter_path(path):
    for st in path["stages"]:
        for g in st["grades"]:
            for it in g["items"]:
                yield st, g, it


def iter_path_items():
    """英语阶梯：(阶段, 年级 dict, 条目) 的平铺迭代。"""
    return _iter_path(PATH_EN_US)


def iter_zh_items():
    """语文课标路径：(阶段, 学段/课程 dict, 条目) 的平铺迭代。"""
    return _iter_path(PATH_ZH_CN)


def counts():
    doms = len(DOMAINS)
    subs = sum(1 for _ in iter_subs())
    filled = [(d, s) for d, s in iter_subs() if s["concepts"]]
    nodes = sum(len(s["concepts"]) for _d, s in iter_subs())
    items = sum(1 for _ in iter_path_items())
    zitems = sum(1 for _ in iter_zh_items())
    return {"domains": doms, "subs": subs, "nodes": nodes, "filled_subs": len(filled),
            "items": items, "zitems": zitems}


def check(verbose=True):
    """数据硬闸：域 7 / 名字齐全 / 节点 id 唯一 / kind 合法 / 每条节点有做法 /
    两条路径的条目 refs 都挂到树上节点，且每条节点至少被语文课标路径挂到一次。"""
    errs = []
    if len(DOMAINS) != 7:
        errs.append("域数应为 7，实为 %d" % len(DOMAINS))
    ids = set()
    for d in DOMAINS:
        if not d.get("cn") or not d.get("en") or not d.get("id"):
            errs.append("域名不全：%s" % d.get("id"))
        if d["id"] in ids:
            errs.append("id 重复：%s" % d["id"])
        ids.add(d["id"])
        for s in d["subs"]:
            if not s.get("cn") or not s.get("en") or not s.get("id"):
                errs.append("子域名字不全：%s / %s" % (d["id"], s.get("id")))
            if s["id"] in ids:
                errs.append("id 重复：%s" % s["id"])
            ids.add(s["id"])
            for c in s["concepts"]:
                for k in ("id", "n", "ne", "kind", "zh", "en", "how"):
                    if not (c.get(k) or "").strip():
                        errs.append("%s / %s 概念缺字段 %s：%r" % (d["cn"], s["cn"], k, c.get("n")))
                if c.get("id") in ids:
                    errs.append("节点 id 重复：%s" % c.get("id"))
                ids.add(c.get("id"))
                if c.get("kind") not in KINDS:
                    errs.append("kind 非法：%s（%s）" % (c.get("kind"), c.get("n")))
    idx = node_index()
    for path, label in ((PATH_EN_US, "英语阶梯"), (PATH_ZH_CN, "语文路径")):
        pids = set()
        bands = set(b[0] for b in EN_BANDS)
        for st in path["stages"]:
            if st["id"] in pids:
                errs.append("阶段 id 重复：%s" % st["id"])
            pids.add(st["id"])
            if path is PATH_EN_US and st.get("band") not in bands:
                errs.append("英语阶段 band 缺失或非法：%s（%r）" % (st["id"], st.get("band")))
            for g in st["grades"]:
                if not g["g"] or not g["age"] or not g["items"]:
                    errs.append("年级为空：%s / %s" % (st["id"], g.get("g")))
                for it in g["items"]:
                    if not (it.get("n") or "").strip():
                        errs.append("%s条目缺 n：%s / %s" % (label, g["g"], it))
                    if not it.get("refs"):
                        errs.append("%s条目没挂节点：%s / %s" % (label, g["g"], it.get("n")))
                    for r in it.get("refs") or []:
                        if r not in idx:
                            errs.append("%s条目 %s 挂了不存在的节点 id：%s" % (label, it.get("n"), r))
    zrefs = set(r for _st, _g, it in iter_zh_items() for r in it["refs"])
    for _d, _s, c in iter_nodes():
        if c["id"] not in zrefs:
            errs.append("节点没被语文课标路径挂到（建议掌握 / 出处会空）：%s（%s）" % (c["id"], c["n"]))
    if errs:
        raise SystemExit("lang_taxonomy 数据检查失败：\n  " + "\n  ".join(errs))
    if verbose:
        c = counts()
        print("语言分类体系：域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 语文路径 %d 条 / 英语阶梯 %d 条"
              % (c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["zitems"], c["items"]))
    return True


if __name__ == "__main__":
    check()
