# -*- coding: utf-8 -*-
"""生成 data/derived/marble_en_index.json：Marble 英语 415 条（base 327 + HS 88）逐条索引。

为什么要有这一层：Marble English 是母语课（base 为英国国家课程 KS1–3 识字路线，HS 88 条为
CCSS ELA 9–12），我们的英语是三年级起点的外语课。两边条目不能按「缺/不缺」直接对齐，
必须先给每一条落一个迁移判定，否则会把拼写测验、握笔书写、美国文献这类东西当成「缺口」。

判定三类：
  transferable    能力本身跨课程成立，可直接作为我方单元能力点（阅读策略、词汇策略、
                  写作过程、口语讨论、监控理解…）
  adapt           方向对但载体是母语课：文学分析、整本书、修辞三诉求、研究论文与引用规范，
                  要降到「短文本 + 观点加理由」这一层才可用
  not_applicable  外语课不承担：拼写规则与听写、握笔与连笔书写、英美文学史与美国建国文献、
                  历史/科学学科读写（rh_ / rst_ / whst_ 三组）

标志位与依据：
  ① 拼写 22 条、书写 7 条按 domain 整格排除（整格 = 结论，不是漏判）；
  ② 母语文学与文化专有按 id 显式列出，不靠关键词猜（避免「poem」把「诗律」和「诗歌朗读」混判）；
  ③ 其余默认 transferable —— 默认值取宽，宁可多给一条可用的，也不把真能借的判丢。
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

BASE = ROOT / "data" / "cache" / "marble" / "topics.json"
HS = ROOT / "data" / "marble_hs" / "topics_hs_english.json"
OUT = ROOT / "data" / "derived" / "marble_en_index.json"

DOM_CN = {
    "Reading Comprehension": "阅读理解",
    "Grammar & Punctuation": "语法与标点",
    "Writing Composition": "写作",
    "Phonics & Word Reading": "字母与拼读",
    "Speaking & Listening": "口语交际",
    "Vocabulary": "词汇",
    "Spelling & Word Study": "拼写",
    "English Thinking": "英语思维",
    "Handwriting & Transcription": "书写",
}

# 整格排除：外语课没有这两门训练（英语课有词表，不等于有拼写规则课）
NA_DOMAINS = {
    "Spelling & Word Study": "外语课不设拼写规则与听写训练，拼写随词表走",
    "Handwriting & Transcription": "外语课不设握笔、字母书写与连笔训练",
}

# 文化/文学史专有：换一门课就不成立
NA_IDS = {
    "mt_qdd0t4Sj6A": "澳原住民文学（First Nations Australian）语境，我方不承接",
    "mt_UcmVDMgFGX": "同上，跨文化文学选文语境",
    "mt_ix4nIsZzS3": "同上，原住民文学与文化语境",
    "mtx_en_lit_tradition_adv": "美国文学史分期与作品谱系，外语课不承接",
    "mtx_en_info_docs": "美国建国文献（独立宣言类）文本分析",
    "mtx_en_info_docs_adv": "17–19 世纪美国建国文献，外语课不承接",
}

# 历史/科学学科读写：属于「内容学科读写」，我方英语课不承担（17 条整组）
def _is_content_literacy(tid):
    return tid.startswith(("mtx_en_rh_", "mtx_en_rst_", "mtx_en_whst_"))

# 母语文学分析 / 整本书 / 修辞与论证：方向可用，载体要换
ADAPT_IDS = {
    # —— base 里 4–6 岁的语音意识与印刷概念：我方三年级起点已越过，只作课前热身 ——
    "mt_xvKvxDXdJj": "数句子里的词（5–6 岁），我方起点已越过，降为热身",
    "mt_UvNrOXny1i": "听辨与数音节（3–6 岁），降为字母音热身",
    "mt_j89i4u2fKr": "首韵 alliteration（5–6 岁），降为兴趣活动",
    "mt_1KCwbGvm1F": "印刷概念（4–6 岁：从左到右、按页组织），我方已具备",
    "mt_of2GggtxFl": "词间空格（4–6 岁），我方已具备",
    # —— base 里的母语文学与诗律 ——
    "mt_gR5_n99Ntt": "诗歌体裁与表演，降到朗读与节奏即可",
    "mt_aClzPBiS9k": "诗律（十四行、格律、韵式）超出外语课范围，只留节奏与意象",
    "mt_tIi6L1n7kF": "戏剧演出与舞台语汇，外语课只取剧本朗读",
    "mt_4IxR66uGLc": "诗歌/戏剧/散文文体差异，降到「文体辨认」一层",
    "mt_hvmqr1qcTU": "双关与文字游戏，汉语母语者难迁移，只作兴趣点",
    "mt_mSpJK-rKW_": "诗歌声音手段，降到押韵与节奏辨认",
    "mt_TffvIu6VgG": "诗歌衔接手段，降到「重复与韵脚」一层",
    "mt_yHQacItlhf": "跨文化母题与民间故事惯例，取「主题」不取「母题谱系」",
    "mt_v33BwiyRnd": "寓言故事的寓意，取寓意不取跨文化母题比较",
    "mt_tX0R4-4WXy": "跨文化主题比较，降到同主题两篇短文比较",
    "mt_ZanQuV90qi": "神话与文化典故（allusion），外语课只作注释性了解",
    "mt_sUVOS2jH3J": "整本书比较，降到同体裁两篇短文比较",
    "mt_9k1qcpvVi_": "整本书广泛阅读，我方无整本书阅读课时，降为分级读物建议",
    "mt_7xt5pXdVvl": "作者风格辨认，降到「同一作者两篇短文的用词差异」",
    "mt_5n-O41lUgn": "联结自身经验，保留但需给外语语境的支架",
    # —— HS 文学分析 ——
    "mtx_en_lit_theme": "主题发展与客观摘要，降到「短文主旨 + 不加评价的复述」",
    "mtx_en_lit_character": "复杂人物动机，降到「人物做了什么、为什么」",
    "mtx_en_lit_language": "内涵与外延累积效果，降到「同一个词的两种译法」",
    "mtx_en_lit_structure": "小说/戏剧结构效果，降到「段落顺序为什么这样排」",
    "mtx_en_lit_pov": "叙述视角与文化经验，只取「谁在讲」",
    "mtx_en_lit_medium": "文本与影视改编比较，外语课只作拓展",
    "mtx_en_lit_source": "典故与源文本，外语课只作注释",
    "mtx_en_lit_theme_adv": "多重主题互抗，超出外语课，降到单一主题",
    "mtx_en_lit_choices_adv": "作者对人物与情节的安排，降到「为什么这样写」",
    "mtx_en_lit_words_adv": "歧义与陌生化语言，降到「一词多义」",
    "mtx_en_lit_structure_adv": "整部作品架构（framing、多时间线），无对应载体",
    "mtx_en_lit_irony_adv": "反讽、讽刺与克制陈述，降到「说反话」的字面义与真实义",
    "mtx_en_lit_readings_adv": "同一作品的不同版本与译本，外语课只作比较阅读拓展",
    "mtx_en_lit_band": "按 9–10 年级文本复杂度整本阅读，无对应课时",
    "mtx_en_lit_band_adv": "按 11–12 年级复杂度读 20 世纪前文本，无对应课时",
    # —— HS 信息文本与修辞 ——
    "mtx_en_info_unfold": "作者如何展开分析，可取「论点怎么一步步推」",
    "mtx_en_info_structure": "论证结构（让步、对比、标题），可取「先说什么后说什么」",
    "mtx_en_info_rhetoric": "修辞三诉求（逻辑/人格/情感），降到「说理的三种抓手」",
    "mtx_en_info_medium": "同一主题跨媒介报道比较，只作拓展",
    "mtx_en_info_argument": "论证评估与谬误命名，降到「理由站不站得住」",
    "mtx_en_info_unfold_adv": "复杂观点序列的展开，降到多段说明文的结构",
    "mtx_en_info_structure_adv": "复杂说明与论证的结构效力评估，降为选读",
    "mtx_en_info_rhetoric_adv": "公共论证的修辞特征，降为「说服手段辨认」",
    "mtx_en_info_premises_adv": "前提、目的与证据充分性，降到「证据够不够」",
    "mtx_en_info_band": "按 9–10 年级复杂度读非虚构，无对应课时",
    "mtx_en_info_band_adv": "按 11–12 年级复杂度读非虚构，无对应课时",
    # —— HS 写作 ——
    "mtx_en_w_arg_claim": "论点与反论点写作，降为「观点 + 两条理由 + 一句让步」",
    "mtx_en_w_arg_evidence": "正反双方证据与衔接，降为「每条理由配一个例子」",
    "mtx_en_w_arg_style": "正式语体与学科规范，降为「正式与非正式语体选择」",
    "mtx_en_w_explain": "说明文的复杂观点组织，可取「总—分—总」",
    "mtx_en_w_explain_finish": "说明文的衔接与术语精确，降为「连接词 + 术语准确性」",
    "mtx_en_w_narrative": "叙事技法（节奏、视角、对话），取「按时间顺序 + 一处对话」",
    "mtx_en_w_research": "短研究项目与来源评估，降为「查两条资料并注明出处」",
    "mtx_en_w_arg_adv": "高阶论证写作，超出外语课写作量",
    "mtx_en_w_explain_adv": "高阶说明文，超出外语课写作量",
    "mtx_en_w_narrative_adv": "高阶叙事（时间与视角转换），超出外语课写作量",
    "mtx_en_w_research_adv": "长周期研究与多源综合，超出外语课写作量",
    "mtx_en_w_range_adv": "跨体裁长周期写作，超出外语课写作量",
}

T_CN = {"transferable": "可迁移", "adapt": "需改造", "not_applicable": "不适用"}


def stage_of(a0, a1):
    """年龄带 → 我方学段。取起始年龄：外语起点晚，同一条对我们要低一档。"""
    if a0 is None:
        return "hs" if (a1 or 0) >= 14 else "prim"
    if a0 <= 9:
        return "prim"
    if a0 <= 13:
        return "jr"
    return "hs"


def verdict_of(tid, dom):
    if dom in NA_DOMAINS:
        return "not_applicable", NA_DOMAINS[dom]
    if tid in NA_IDS:
        return "not_applicable", NA_IDS[tid]
    if _is_content_literacy(tid):
        return "not_applicable", "历史/科学学科读写，属内容学科，外语课不承担"
    if tid in ADAPT_IDS:
        return "adapt", ADAPT_IDS[tid]
    return "transferable", ""

STAGE_CN = {"prim": "小学", "jr": "初中", "hs": "高中"}


def main():
    base = [x for x in json.loads(BASE.read_text(encoding="utf-8"))["topics"]
            if x["subject"] == "English"]
    hs = json.loads(HS.read_text(encoding="utf-8"))["topics"]
    topics = []
    for src, arr in (("base", base), ("hs", hs)):
        for x in arr:
            v, reason = verdict_of(x["id"], x["domain"])
            a0, a1 = x.get("ageRangeStart"), x.get("ageRangeEnd")
            st = stage_of(a0, a1)
            topics.append({
                "id": x["id"], "source": src, "type": x.get("type"),
                "domain": x["domain"], "domain_cn": DOM_CN.get(x["domain"], ""),
                "name": x.get("name"),
                "description": x.get("description"),
                "age_start": a0, "age_end": a1,
                "stage": st, "stage_cn": STAGE_CN[st],
                "centrality": x.get("centrality"),
                "standards": x.get("standards") or [],
                "evidence": x.get("evidence") or [],
                "assessment_prompt": x.get("assessmentPrompt"),
                "verdict": v, "verdict_cn": T_CN[v], "reason": reason,
            })
    topics.sort(key=lambda t: (t["verdict"] != "transferable",
                               t["domain"], t["age_start"] or 0))
    cnt = {}
    for t in topics:
        cnt[t["verdict"]] = cnt.get(t["verdict"], 0) + 1
    dom = {}
    for t in topics:
        d = dom.setdefault(t["domain"], {"n": 0, "transferable": 0, "adapt": 0, "not_applicable": 0})
        d["n"] += 1
        d[t["verdict"]] += 1
    doc = {
        "meta": {
            "note": "Marble English 415 条（base 327 + HS 88）逐条迁移判定，供英语单元挂能力点用；"
                    "判定规则见 scripts/build_marble_en_index.py 文件头",
            "n": len(topics), "n_base": len(base), "n_hs": len(hs),
            "verdicts": cnt, "verdict_cn": T_CN, "domains": DOM_CN,
            "source": {"base": "data/cache/marble/topics.json (subject=English)",
                       "hs": "data/marble_hs/topics_hs_english.json"},
        },
        "domains": [dict(name=k, cn=DOM_CN.get(k, ""), **v) for k, v in
                    sorted(dom.items(), key=lambda kv: -kv[1]["n"])],
        "topics": topics,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("写出", OUT, OUT.stat().st_size, "B")
    print("三类", cnt)
    for d in doc["domains"]:
        print("  %-30s n=%2d  可迁移 %2d  需改造 %2d  不适用 %2d"
              % (d["name"], d["n"], d["transferable"], d["adapt"], d["not_applicable"]))
    st = {}
    for t in topics:
        k = (t["stage"], t["verdict"])
        st[k] = st.get(k, 0) + 1
    for s in ("prim", "jr", "hs"):
        print("  %s: 可迁移 %d / 需改造 %d / 不适用 %d"
              % (STAGE_CN[s], st.get((s, "transferable"), 0),
                 st.get((s, "adapt"), 0), st.get((s, "not_applicable"), 0)))
    un = [t["id"] for t in topics if t["verdict"] == "transferable" and not t["reason"]]
    print("可迁移条数", len(un))


if __name__ == "__main__":
    sys.exit(main())
