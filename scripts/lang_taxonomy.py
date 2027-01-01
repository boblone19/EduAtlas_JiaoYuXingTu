# -*- coding: utf-8 -*-
"""语言分类体系 · L-001 骨架（D-834，2027-01-01）

口径（与用户两轮讨论后定下）：
  1. 主干七域 语文 / English 共用，不建两棵树；域 → 子域 是从「声音」到「交际」的通路，两语都认。
  2. 每个概念节点下写两行「实现」：中文字段 zh、English 字段 en。两语共用一个节点名（n 中文 / ne English）。
  3. 只有两类情况才分叉，用 kind 标出来：
       same    相通      两语都有、做法相近（例：注音/拼读工具、标点）
       diff    手段不同  两语都有这个概念，但用不同手段（例：量词 vs 冠词、汉字 vs 拼写）
       only_en 仅英语有形态  英语有屈折形态、汉语没有，zh 里必须写明汉语用什么替代
       only_cn 仅汉语有形态  汉语有、英语没有（本批样例里未出现，留给后续）
  4. 树与路径分开：本文件只放「体系」，不放年龄 / 年级 / 教材出处——那些按身份
     （语文母语 / 英语母语 / 英语外语）各存一份，不写进这棵树。

本批（D-834）是骨架 + 两片双语样例：
  · 「语音与书写 → 书写与正字法」6 条
  · 「语法与句法 → 数与指称」5 条
  其余 5 个域、20 个子域只落名字（骨架占位，concepts 为空），等样板验收后再铺。
"""

KINDS = {
    "same":    ("相通", "两语都有，做法相近"),
    "diff":    ("手段不同", "两语都有这个概念，用不同手段实现"),
    "only_en": ("仅英语有形态", "英语有屈折形态；汉语无，靠词汇 / 语序等替代（写在中文实现里）"),
    "only_cn": ("仅汉语有形态", "汉语有屈折或特有的形态；英语无，靠词汇 / 语序等替代"),
}


def C(n, ne, kind, zh, en):
    """一条概念节点：n / ne 是节点名（中文 / English），zh / en 是两语各自的实现。"""
    return {"n": n, "ne": ne, "kind": kind, "zh": zh, "en": en}


DOMAINS = [
    {
        "id": "sound", "cn": "语音与书写", "en": "Sound & Writing",
        "blurb": "从声音到文字：音节、声调与重音、文字类型、注音与拼读、书写规范。",
        "subs": [
            {"id": "phon", "cn": "语音", "en": "Phonology",
             "blurb": "音节、声调/重音、语调与节奏", "concepts": []},
            {"id": "orth", "cn": "书写与正字法", "en": "Writing & Orthography",
             "blurb": "文字类型、书写单位、注音与拼读、字形辨析、大小写、标点",
             "concepts": [
                 C("文字类型", "Script type", "diff",
                   "汉字：表意（语素）文字，一个字一个音节、大多一个语素，字形记义不记音。",
                   "拉丁字母：表音（音素）文字，26 个字母拼成单词，字形记音不记义。"),
                 C("书写单位层级", "Units of writing", "diff",
                   "字 → 词。语素构成词：「学习」＝ 学＋习 两个语素；「葡萄」两个字合起来才是一个语素。",
                   "字母 → 词。字母拼成词，词内可再拆词根词缀：un- ＋ happi ＋ -ness。"),
                 C("注音与拼读工具", "Sound annotation & decoding", "same",
                   "拼音：声母＋韵母＋声调，借用 26 个拉丁字母记音（xué＝x＋üé，省写为 u）；小学一年级先学拼音再识字。",
                   "音标（IPA）与拼读规则（phonics）：字母或字母组合与发音的对应（sh、th、magic e 不发音的 e）。"),
                 C("字形辨析", "Form discrimination", "diff",
                   "形近字、同音字、多音字：已／己／巳；长 cháng／zhǎng。",
                   "形近字母 b／d／p／q；同音异形词 there／their／they're；不规则拼写（though／thought）。"),
                 C("大小写与书写规范", "Case & handwriting conventions", "only_en",
                   "无大小写，替代手段是笔顺、间架结构、田字格占位与行款。",
                   "有大小写：句首、专名、代词 I 大写；书写规范在字母笔顺、连写与拼写规则。"),
                 C("标点与书写方向", "Punctuation & direction", "diff",
                   "横排从左到右（历史上竖排右起）；标点 ，。、；：！？—— 「」《》 与引号 “”。",
                   "从左到右；标点 , . ; : ! ? — 缩写撇号 '；引号 “ ” 引语、' ' 引语内引语。"),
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
        "blurb": "词类、成分、句子怎么组；数与指称、时体与语态。",
        "subs": [
            {"id": "number", "cn": "数与指称", "en": "Number & Reference",
             "blurb": "名词的数、量词与冠词、人称与格、有定无定、形容词的级",
             "concepts": [
                 C("名词的数", "Grammatical number", "only_en",
                   "无复数屈折，替代手段是「们」（指人：同学们）、数量词（三本书）与上下文语境。",
                   "单数／复数屈折：-s／-es，不规则 man→men、child→children；谓语动词与主语数一致。"),
                 C("量词与冠词", "Classifiers & articles", "diff",
                   "量词发达：数词后必带量词（一个人、两匹马、三张纸）；有定无定靠「这／那」与语序。",
                   "无通用量词；有定无定靠冠词 a／an／the，以及可数／不可数名词。"),
                 C("人称代词与格", "Personal pronouns & case", "only_en",
                   "我／你／他／她／它／我们；无格屈折，所有关系加「的」（我的书）。",
                   "主格／宾格／所有格三套：I／me／my，he／him／his。"),
                 C("指称的有定与不定", "Definiteness", "diff",
                   "靠「这／那／一＋量词」与语序；光杆名词可表类指（「书是人类进步的阶梯」）。",
                   "靠冠词 the／a／an 与光杆复数（Books are…）。"),
                 C("形容词的级", "Comparison", "only_en",
                   "用「更」「最」「比较」「一点」等词汇手段，无屈折。",
                   "屈折 -er／-est（tall→taller）或 more／most（more beautiful）。"),
             ]},
            {"id": "pos", "cn": "词类", "en": "Parts of speech", "blurb": "", "concepts": []},
            {"id": "clause", "cn": "句子成分", "en": "Clause structure", "blurb": "", "concepts": []},
            {"id": "complex", "cn": "复句与从句", "en": "Complex sentences", "blurb": "", "concepts": []},
            {"id": "tense", "cn": "时体与语态", "en": "Tense, aspect & voice", "blurb": "", "concepts": []},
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
            {"id": "revision", "cn": "修改与润色", "en": "Revision & editing", "blurb": "", "concepts": []},
        ],
    },
    {
        "id": "literature", "cn": "文学与文化", "en": "Literature & Culture",
        "blurb": "体裁、修辞、经典文本与文化常识。",
        "subs": [
            {"id": "litgenre", "cn": "文学体裁", "en": "Literary genres", "blurb": "", "concepts": []},
            {"id": "rhetoric", "cn": "修辞", "en": "Rhetoric", "blurb": "", "concepts": []},
            {"id": "classic", "cn": "经典与名著", "en": "Classics", "blurb": "", "concepts": []},
            {"id": "culture", "cn": "文化常识", "en": "Cultural knowledge", "blurb": "", "concepts": []},
        ],
    },
    {
        "id": "pragma", "cn": "语用与交际", "en": "Pragmatics & Communication",
        "blurb": "话在语境里怎么用：语体、礼貌、意图、跨文化。",
        "subs": [
            {"id": "register", "cn": "语体与礼貌", "en": "Register & politeness", "blurb": "", "concepts": []},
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


def counts():
    doms = len(DOMAINS)
    subs = sum(1 for _ in iter_subs())
    filled = [(d, s) for d, s in iter_subs() if s["concepts"]]
    nodes = sum(len(s["concepts"]) for _d, s in iter_subs())
    return {"domains": doms, "subs": subs, "nodes": nodes, "filled_subs": len(filled)}


def check(verbose=True):
    """数据硬闸：域 7 / 每个子域名字齐全 / 概念行四个字段齐全 / kind 合法 / id 唯一。"""
    errs = []
    if len(DOMAINS) != 7:
        errs.append("域数应为 7，实为 %d" % len(DOMAINS))
    ids = set()
    for d in DOMAINS:
        if not d.get("cn") or not d.get("en") or not d.get("id"):
            errs.append("域名不全：%s" % d.get("id"))
        if d["id"] in ids:
            errs.append("域 id 重复：%s" % d["id"])
        ids.add(d["id"])
        for s in d["subs"]:
            if not s.get("cn") or not s.get("en") or not s.get("id"):
                errs.append("子域名字不全：%s / %s" % (d["id"], s.get("id")))
            if s["id"] in ids:
                errs.append("子域 id 重复：%s" % s["id"])
            ids.add(s["id"])
            for c in s["concepts"]:
                for k in ("n", "ne", "kind", "zh", "en"):
                    if not (c.get(k) or "").strip():
                        errs.append("%s / %s 概念缺字段 %s：%r" % (d["cn"], s["cn"], k, c.get("n")))
                if c.get("kind") not in KINDS:
                    errs.append("kind 非法：%s（%s）" % (c.get("kind"), c.get("n")))
    if errs:
        raise SystemExit("lang_taxonomy 数据检查失败：\n  " + "\n  ".join(errs))
    if verbose:
        c = counts()
        print("语言分类体系：域 %d / 子域 %d / 已铺子域 %d / 概念节点 %d"
              % (c["domains"], c["subs"], c["filled_subs"], c["nodes"]))
    return True


if __name__ == "__main__":
    check()
