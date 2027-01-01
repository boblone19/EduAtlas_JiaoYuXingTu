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


def C(cid, n, ne, kind, zh, en):
    """一条概念节点：cid 锚点 id；n / ne 节点名（中文 / English）；zh / en 两语各自实现。"""
    return {"id": cid, "n": n, "ne": ne, "kind": kind, "zh": zh, "en": en}


# ── 英语 K–12 阶梯（母语 · 美国 CCSS 语言标准语法线，D-835）────────────────────
# 结构：阶段 → 年级 → 条目。每条：n（条目）、en（英文关键词）、refs（挂接的节点 id，可多个）。
# 说明：年级 / 年龄是「英语母语（美国）」这一条身份路径，不写进树；语文 / 英语外语路径另存。
PATH_EN_US = {
    "name": "英语母语 · K–12 语法与标点阶梯",
    "source": "美国 CCSS 语言标准（Language strands）语法线，按年级排列",
    "stages": [
        {
            "id": "s1", "cn": "第一阶段：启蒙与基础句构", "en": "Foundations of a Sentence",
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
            "id": "s2", "cn": "第二阶段：词性深化与复合句型", "en": "Parts of Speech & Compound Sentences",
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
            "id": "s3", "cn": "第三阶段：句法分析、语态与修辞风格", "en": "Syntax, Voice & Style",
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
            "id": "s4", "cn": "高中阶段：修辞与进阶句法", "en": "Rhetoric & Advanced Syntax",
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
            {"id": "sense", "cn": "词义与义项", "en": "Sense & meaning", "blurb": "", "concepts": []},
            {"id": "wordform", "cn": "构词与词源", "en": "Word formation & etymology", "blurb": "", "concepts": []},
            {"id": "idiom", "cn": "熟语与搭配", "en": "Idioms & collocation", "blurb": "", "concepts": []},
            {"id": "dict", "cn": "辞书与检字", "en": "Dictionaries & lookup", "blurb": "", "concepts": []},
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
            {"id": "genre", "cn": "文体与体裁", "en": "Text types", "blurb": "", "concepts": []},
            {"id": "struct", "cn": "篇章结构", "en": "Text structure", "blurb": "", "concepts": []},
            {"id": "strategy", "cn": "阅读策略", "en": "Reading strategies", "blurb": "", "concepts": []},
            {"id": "info", "cn": "信息类文本", "en": "Informational text", "blurb": "", "concepts": []},
            {"id": "whole", "cn": "整本书阅读", "en": "Whole-book reading", "blurb": "", "concepts": []},
        ],
    },
    {
        "id": "writing", "cn": "表达与写作", "en": "Composition & Writing",
        "blurb": "从审题到修改成文。",
        "subs": [
            {"id": "process", "cn": "写作过程", "en": "Writing process", "blurb": "", "concepts": []},
            {"id": "wgenre", "cn": "文体写作", "en": "Writing by genre", "blurb": "", "concepts": []},
            {"id": "revision", "cn": "修改与润色", "en": "Revision & editing", "blurb": "句子多样性与合并", "concepts": [
                C("writing-variety", "句子的多样与合并", "Sentence variety & combining", "same",
                  "长短句交错、整散结合；把两个短句合成递进／因果复句，把长句拆开；开头不要千篇一律。",
                  "Combining short sentences；变换句子长度与开头（sentence variety），避免反复同一句式，提升节奏与语气一致性。"),
            ]},
        ],
    },
    {
        "id": "literature", "cn": "文学与文化", "en": "Literature & Culture",
        "blurb": "体裁、修辞、经典文本与文化常识。",
        "subs": [
            {"id": "litgenre", "cn": "文学体裁", "en": "Literary genres", "blurb": "", "concepts": []},
            {"id": "rhetoric", "cn": "修辞", "en": "Rhetoric", "blurb": "平行结构、名词化", "concepts": [
                C("rhetoric-parallel", "平行结构与排比、对偶", "Parallelism", "same",
                  "排比（三个及以上结构相似的短语或句子）与对偶（两两相对）；用来增强气势与节奏，但不要为排比硬凑。",
                  "Parallel structure／parallelism：并列成分语法形式一致（动名词配动名词、不定式配不定式）；是 SAT/ACT 与正式写作的高频考点。"),
                C("rhetoric-nominal", "名词化", "Nominalization", "diff",
                  "把动词、形容词转成名词性成分：用「……的」字结构、「性、化、度」等后缀（「他的到来」「可读性」）；学术语体常用，但要防「的的不休」。",
                  "Nominalization：把动词或形容词变成名词（arrive→arrival, decide→decision）；正式学术语体常见，用多了句子发闷（zombie nouns）。"),
            ]},
            {"id": "classic", "cn": "经典与名著", "en": "Classics", "blurb": "", "concepts": []},
            {"id": "culture", "cn": "文化常识", "en": "Cultural knowledge", "blurb": "", "concepts": []},
        ],
    },
    {
        "id": "pragma", "cn": "语用与交际", "en": "Pragmatics & Communication",
        "blurb": "话在语境里怎么用：语体、礼貌、意图、跨文化。",
        "subs": [
            {"id": "register", "cn": "语体与礼貌", "en": "Register & politeness", "blurb": "语体切换", "concepts": [
                C("pragma-register", "语体切换（口语 / 书面 / 正式学术）", "Register", "same",
                  "口语、书面语、文言残留与网络语之间切换：口语句多短句、语气词；书面语多复句、关联词；正式场合少用口语词与语气词。",
                  "Formal academic vs informal register：缩写、第一人称 I、短语动词偏口语；被动、名词化、拉丁词根的词更书面。写作时保持语体一致。"),
            ]},
            {"id": "intent", "cn": "语境与意图", "en": "Context & intention", "blurb": "", "concepts": []},
            {"id": "oral", "cn": "口语交际", "en": "Oral communication", "blurb": "", "concepts": []},
            {"id": "inter", "cn": "跨文化交际", "en": "Intercultural communication", "blurb": "", "concepts": []},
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


def node_index():
    """id → (域, 子域, 节点)。"""
    return {c["id"]: (d, s, c) for d, s, c in iter_nodes()}


def iter_path_items():
    """(阶段, 年级 dict, 条目) 的平铺迭代。"""
    for st in PATH_EN_US["stages"]:
        for g in st["grades"]:
            for it in g["items"]:
                yield st, g, it


def counts():
    doms = len(DOMAINS)
    subs = sum(1 for _ in iter_subs())
    filled = [(d, s) for d, s in iter_subs() if s["concepts"]]
    nodes = sum(len(s["concepts"]) for _d, s in iter_subs())
    items = sum(1 for _ in iter_path_items())
    return {"domains": doms, "subs": subs, "nodes": nodes, "filled_subs": len(filled), "items": items}


def check(verbose=True):
    """数据硬闸：域 7 / 名字齐全 / 节点 id 唯一 / kind 合法 / 路径每条 refs 都挂到树上节点。"""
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
                for k in ("id", "n", "ne", "kind", "zh", "en"):
                    if not (c.get(k) or "").strip():
                        errs.append("%s / %s 概念缺字段 %s：%r" % (d["cn"], s["cn"], k, c.get("n")))
                if c.get("id") in ids:
                    errs.append("节点 id 重复：%s" % c.get("id"))
                ids.add(c.get("id"))
                if c.get("kind") not in KINDS:
                    errs.append("kind 非法：%s（%s）" % (c.get("kind"), c.get("n")))
    idx = node_index()
    pids = set()
    for st in PATH_EN_US["stages"]:
        if st["id"] in pids:
            errs.append("阶段 id 重复：%s" % st["id"])
        pids.add(st["id"])
        for g in st["grades"]:
            if not g["g"] or not g["age"] or not g["items"]:
                errs.append("年级为空：%s / %s" % (st["id"], g.get("g")))
            for it in g["items"]:
                if not (it.get("n") or "").strip():
                    errs.append("阶梯条目缺 n：%s / %s" % (g["g"], it))
                if not it.get("refs"):
                    errs.append("阶梯条目没挂节点：%s / %s" % (g["g"], it.get("n")))
                for r in it.get("refs") or []:
                    if r not in idx:
                        errs.append("阶梯条目 %s 挂了不存在的节点 id：%s" % (it.get("n"), r))
    if errs:
        raise SystemExit("lang_taxonomy 数据检查失败：\n  " + "\n  ".join(errs))
    if verbose:
        c = counts()
        print("语言分类体系：域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d / 英语阶梯条目 %d"
              % (c["domains"], c["subs"], c["filled_subs"], c["nodes"], c["items"]))
    return True


if __name__ == "__main__":
    check()
