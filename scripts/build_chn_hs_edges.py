"""高中语文先修边：L2 语义边（人判表，册内 + 跨册）+ L1 结构边（教材序），并跑确定性闸门。

- L2 一条一句 reason，讲「为什么必须先会前者」；只连直接边。
- L1 按（单元, 课）相邻连，单元末阅读点接本单元写作点，册间首尾衔接；不进解锁判定。
用法：python scripts\build_chn_hs_edges.py [--dry]
产出：data/derived/chn_hs_edges.json（L2）、data/derived/chn_hs_struct.json（L1）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = os.path.join(ROOT, "data", "derived", "chn_hs_topics.json")
OUT = os.path.join(ROOT, "data", "derived", "chn_hs_edges.json")
OUT_S = os.path.join(ROOT, "data", "derived", "chn_hs_struct.json")

P1 = "c:chn-a-g1a-"
P2 = "c:chn-a-g1b-"
P3 = "c:chn-a-x1-"
P4 = "c:chn-a-x2-"

RULES = [
    # ---- 必修上（册内）----
    (P1 + "u1-l1-r1", P1 + "u1-l2-r1", "soft",
     "先能在《沁园春·长沙》里指认意象、说出炼字的妙处，读四首新诗时才能把意象与节奏当作可比较的东西。"),
    (P1 + "u1-l2-r1", P1 + "u3-l8-r1", "soft",
     "先分清自由诗的意象组合与句式长短，再读乐府、律诗时手上才有可对照的尺子。"),
    (P1 + "u1-l1-r1", P1 + "u3-l7-r1", "soft",
     "先会读一首词的四言节奏与用典，才能在《短歌行》里听出四言的质朴刚健。"),
    (P1 + "u3-l7-r1", P1 + "u3-l8-r1", "soft",
     "知道四言与五言在节奏上的差别，才谈得上体会律诗「每联对仗、句法谨严」的严整。"),
    (P1 + "u3-l8-r1", P1 + "u3-l9-r1", "hard",
     "不先读懂《登高》这类律诗的意境与对仗，就没有可比照的标准去分辨词的豪放与婉约。"),
    (P1 + "u2-l6-r1", P1 + "u3-l7-r1", "soft",
     "先读出《芣苢》重章叠唱的复沓效果，才容易听出《短歌行》四言的反复咏叹。"),
    (P1 + "u1-l3-r1", P1 + "u2-l4-r1", "soft",
     "先会从小说的细节里读出人物，才能看出通讯用典型事件与细节写真人。"),
    (P1 + "u2-l4-r1", P1 + "u2-l5-r1", "hard",
     "不先分清通讯里的事实与人物品质，就无法在新闻评论里把「事实」与「观点」分开来看。"),
    (P1 + "u2-l5-r1", P1 + "u6-l12-r1", "hard",
     "先能挑出文中的事实与观点，才拆得开《拿来主义》的「破」与「立」。"),
    (P1 + "u6-l12-r1", P1 + "u6-l11-r1", "soft",
     "先画出破立结合的脉络，再评《反对党八股》的语言风格与针对性才有落点。"),
    (P1 + "u6-l10-r1", P1 + "u7-l16-r1", "hard",
     "不先借注释与背景读通《劝学》《师说》的文言议论，读《赤壁赋》的文言写景说理会被字词拦住。"),
    (P1 + "u7-l14-r1", P1 + "u7-l15-r1", "soft",
     "先能在《故都的秋》里看出景如何带出情绪，才能读出《我与地坛》景物背后的生死思考。"),
    (P1 + "u7-l14-r1", P1 + "u7-l16-r1", "soft",
     "现代散文的景情关系读顺了，读《赤壁赋》景、情、理三层融合时更容易分层。"),
    (P1 + "u1-l1-r1", P1 + "u1-w1", "hard",
     "不先会指认意象、说出炼字的妙处，写诗时选不出一个能承载情感的核心意象。"),
    (P1 + "u1-l2-r1", P1 + "u1-w1", "soft",
     "读过自由诗对句式长短的处理，写诗时才知道节奏也是表情的手段。"),
    (P1 + "u2-l4-r1", P1 + "u2-w1", "hard",
     "不先看清通讯如何用典型事件与细节立人，写人作文只能堆形容词。"),
    (P1 + "u3-l9-r1", P1 + "u3-w1", "hard",
     "不先能说出《声声慢》叠字怎样一层层加深愁绪，写文学短评就没有可分析的切口。"),
    (P1 + "u1-w1", P1 + "u3-w1", "soft",
     "先写过诗、知道创作的难处，评诗时才不至于只说空话。"),
    (P1 + "u2-l5-r1", P1 + "u6-w1", "hard",
     "不先分清事实与观点，议论文的「针对性」会滑成喊口号。"),
    (P1 + "u6-l12-r1", P1 + "u6-w1", "hard",
     "不会拆破立结构，就组织不出「先驳后立」的针对性议论。"),
    (P1 + "u7-l14-r1", P1 + "u7-w1", "hard",
     "不先看出《故都的秋》里景与情的对应，写情景交融只能是景情两张皮。"),
    (P1 + "u7-l16-r1", P1 + "u7-w1", "soft",
     "读过《赤壁赋》景、情、理融合的写法，写散文时多一个可借的范式。"),
    (P1 + "u1-l2-r1", P1 + "u2-l6-r1", "soft",
     "先听过自由诗里感叹词回环、句子长短造成的复沓，才听得出《芣苢》重章叠唱的复沓。"),
    (P1 + "u6-l12-r1", P1 + "u6-l13-r1", "soft",
     "先练过「找观点、找支撑」这一路梳理，读结构自由的随笔才不至于读成流水账。"),
    (P1 + "u1-l1-r1", P1 + "u7-l14-r1", "soft",
     "先会指认词句的妙处，才品得出《故都的秋》短句停顿、《荷塘月色》叠词的诗意。"),

    # ---- 必修下（册内）----
    (P2 + "u1-l1-r1", P2 + "u1-l2-r1", "soft",
     "先能读出孔子对四位弟子志向的不同态度，才揣摩得出烛之武说辞因人而异的语气。"),
    (P2 + "u1-l2-r1", P2 + "u1-l3-r1", "hard",
     "不先理清外交辞令的思路与语气，读《鸿门宴》时人物言行背后的意图会被表面礼节挡住。"),
    (P2 + "u1-l3-r1", P2 + "u1-w1", "hard",
     "不会从人物言行推出性格与事件走向，阐述观点时容易只表态、不举证。"),
    (P2 + "u2-l4-r1", P2 + "u2-l5-r1", "hard",
     "不先分清曲词与说白各承担什么，读《雷雨》的潜台词就听不出弦外之音。"),
    (P2 + "u2-l5-r1", P2 + "u2-l6-r1", "soft",
     "先在《雷雨》里练过抓潜台词，读哈姆莱特独白时才能听出内心冲突。"),
    (P2 + "u2-l5-r1", P2 + "u2-w1", "hard",
     "抓不住台词里的潜台词，排演时给不出人物动机，评议也只能说「演得好」。"),
    (P2 + "u3-l7-r1", P2 + "u3-l8-r1", "hard",
     "先能理清科普文章「过程—节点」的写法，才拆得开《中国建筑的特征》里「文法/词汇」这类概念的阐释层次。"),
    (P2 + "u3-l8-r1", P2 + "u3-l9-r1", "hard",
     "不先会用概念去归类现象，读《说「木叶」》从材料到理论的推进就跟不上。"),
    (P2 + "u3-l9-r1", P2 + "u3-w1", "hard",
     "不会从材料梳理出问题，写说明事理只能罗列现象。"),
    (P2 + "u5-l10-r1", P2 + "u5-l11-r1", "soft",
     "先体会过演说用比喻典故鼓动听众，才看得出奏疏与家书的语体差别。"),
    (P2 + "u5-l10-r1", P2 + "u5-w1", "hard",
     "不知道演讲要对着具体听众说话，写稿会写成一篇作文。"),
    (P2 + "u6-l12-r1", P2 + "u6-l13-r1", "hard",
     "不先会从人物与环境看命运，读《林教头》时看不出风雪也是「环境」的一部分。"),
    (P2 + "u6-l13-r1", P2 + "u6-l14-r1", "soft",
     "先理清情节如何推进人物，才比较得出两篇「人化为虫」的荒诞各自落在哪一步。"),
    (P2 + "u6-l12-r1", P2 + "u6-w1", "hard",
     "不会分析人物与环境的关系，写小说只能编情节，人物立不住。"),
    (P2 + "u8-l15-r1", P2 + "u8-l16-r1", "hard",
     "不先读懂奏疏「十思」的说理层次，读《阿房宫赋》的铺排与《六国论》的层进会混成一团。"),
    (P2 + "u8-l16-r1", P2 + "u8-w1", "hard",
     "分不清赋的铺排与论的层进，论证时不知道该铺材料还是该立分论点。"),
    (P2 + "u1-l3-r1", P2 + "u6-l12-r1", "soft",
     "先会从人物言行看性格，读《祝福》时才能把祥林嫂的遭遇落到具体的社会关系上。"),

    # ---- 跨册：必修上 → 必修下 ----
    (P1 + "u6-l10-r1", P2 + "u1-l1-r1", "hard",
     "不先借注释读通《劝学》《师说》的文言议论，读《侍坐》《齐桓晋文之事》会被字词拦住，读不出观点的分歧。"),
    (P1 + "u1-l3-r1", P2 + "u6-l12-r1", "hard",
     "不先会用小说细节读人物，读《祝福》时只能复述祥林嫂的遭遇，看不出谁在制造她的命运。"),
    (P1 + "u3-l9-r1", P2 + "u2-l4-r1", "soft",
     "先辨过词的风格与手法，读元杂剧曲词的节奏与本色素语更顺。"),
    (P1 + "u2-l4-r1", P2 + "u3-l7-r1", "soft",
     "先练过从通讯的典型事件里读事实，读科普文章时更容易抓住「过程—节点」。"),
    (P1 + "u6-l11-r1", P2 + "u5-l10-r1", "soft",
     "先想过文章「为谁写、为什么写」，写演讲稿时才会先分析听众。"),
    (P1 + "u7-l16-r1", P2 + "u8-l15-r1", "soft",
     "先读过《赤壁赋》这类文言赋的景情理，读《谏太宗十思疏》的骈散说理才不至于只见字词。"),
    (P1 + "u6-l12-r1", P2 + "u8-w1", "hard",
     "先会拆「破—立」结构，写「论点—论据—反驳」时才组织得起来。"),
    (P1 + "u1-w1", P2 + "u2-l4-r1", "soft",
     "写过诗、注意过节奏与炼字，读曲词时对节奏更敏感。"),

    # ---- 选必上（册内）----
    (P3 + "u1-l1-r1", P3 + "u1-l2-r1", "soft",
     "先能分出讲话里「回顾—当下—未来」的分层，才看得出回忆录把场面与议论怎么摆。"),
    (P3 + "u1-l2-r1", P3 + "u1-l3-r1", "hard",
     "不先能看出场面与细节如何承载历史时刻，读消息与通讯时容易把事实与背景混着抄。"),
    (P3 + "u1-l3-r1", P3 + "u1-l4-r1", "hard",
     "不先分清事实与背景材料，读《抗疫记》这种打乱时序的通讯就跟不上它的组织逻辑。"),
    (P3 + "u1-l3-r1", P3 + "u1-w1", "hard",
     "不会辨别事实与背景，积累的材料就用不到观点上，只能堆砌。"),
    (P3 + "u1-l4-r1", P3 + "u3-l11-r1", "soft",
     "先看过《抗疫记》用日常细节写宏大事件，才读得出《百年孤独》用小镇日常写百年历史。"),
    (P3 + "u2-l5-r1", P3 + "u2-l6-r1", "hard",
     "先能抓住儒家的核心概念，才对照得出道家「对待」关系的特别之处。"),
    (P3 + "u2-l6-r1", P3 + "u2-l7-r1", "soft",
     "读过道家的反常识论说，才体会得出墨子「反复说清」的另一种论说风格。"),
    (P3 + "u2-l5-r1", P3 + "u2-w1", "hard",
     "不会抓概念与主张，审题时立不出有分量的意，只能套题。"),
    (P3 + "u3-l8-r1", P3 + "u3-l9-r1", "soft",
     "先会扣线索看人物成长，才读得出聂赫留朵夫心灵转变处的细节。"),
    (P3 + "u3-l9-r1", P3 + "u3-l10-r1", "soft",
     "先练过从细节读心理，才读得出老人朴素短句里的张力。"),
    (P3 + "u3-l10-r1", P3 + "u3-l11-r1", "soft",
     "先适应「冷静密实」的写实笔法，才更容易接受魔幻现实主义的「如真似幻」。"),
    (P3 + "u3-l8-r1", P3 + "u3-w1", "hard",
     "不会用细节立人物，小小说只能写成情节梗概。"),

    # ---- 跨册：必修下 → 选必上 ----
    (P2 + "u1-l1-r1", P3 + "u2-l5-r1", "hard",
     "不先在《侍坐》《齐桓晋文之事》里读顺诸子对话与说理，再读《论语》《大学》《孟子》会被概念与句法双重拦住。"),
    (P2 + "u6-l12-r1", P3 + "u3-l8-r1", "hard",
     "不先会从人物与环境看命运，读《大卫·科波菲尔》时看不出环境与人物如何互相塑造。"),
    (P2 + "u1-l3-r1", P3 + "u1-l2-r1", "soft",
     "先读过史传里场面与人物言行的写法，读回忆录所记的历史场面时更容易还原现场。"),
    (P2 + "u6-l14-r1", P3 + "u3-l11-r1", "soft",
     "先读过「人化为虫」的荒诞，才进得去《百年孤独》的魔幻。"),
    (P2 + "u6-w1", P3 + "u3-w1", "hard",
     "先练过悬念与叙述顺序的安排，千字小小说里才写得出那处转折。"),

    # ---- 选必中（册内）----
    (P4 + "u1-l1-r1", P4 + "u1-l2-r1", "soft",
     "先读懂恩格斯对「经济基础」的界定，才看得清《改造我们的学习》里「理论联系实际」针对什么。"),
    (P4 + "u1-l2-r1", P4 + "u1-l3-r1", "hard",
     "不先练过梳理论述思路，读《实践是检验真理的唯一标准》的立论—驳论交替会散成一片。"),
    (P4 + "u1-l3-r1", P4 + "u1-l4-r1", "hard",
     "不先分清立论与驳论，读「两个结合」的「前提—结果—作用」三层会混作一层。"),
    (P4 + "u1-l4-r1", P4 + "u1-l5-r1", "soft",
     "先看过政论按层展开，才读得出《修辞立其诚》由概念到为人的推进。"),
    (P4 + "u1-l2-r1", P4 + "u1-w1", "hard",
     "不会梳理别人的论述思路，自己的理性思考也无从展开。"),
    (P4 + "u1-l3-r1", P4 + "u1-w1", "hard",
     "不会区分立论与驳论，写议论只会单向断言。"),
    (P4 + "u1-l5-r1", P4 + "u2-l6-r1", "soft",
     "先读过「诚」「正义」这类概念文章，读纪念散文时才分得清「至情」与理性思考。"),
    (P4 + "u2-l6-r1", P4 + "u2-l7-r1", "soft",
     "先能梳理纪念散文的情感脉络，才看得出报告文学把同情落在事实与背景上。"),
    (P4 + "u2-l7-r1", P4 + "u2-l8-r1", "hard",
     "不先分清报告文学的「真实」与「文学手法」，读革命题材小说时会把虚构与纪实混为一谈。"),
    (P4 + "u2-l8-r1", P4 + "u4-l12-r1", "soft",
     "先看过小说如何写社会处境，读《玩偶之家》的家庭冲突才看得出它问的是社会问题。"),
    (P4 + "u2-l8-r1", P4 + "u4-w1", "soft",
     "先看过小说如何写社会处境，观察社会现象时才提得出真问题。"),
    (P4 + "u3-l9-r1", P4 + "u3-l10-r1", "hard",
     "不先会从传记叙事里读出人格，读《苏武传》的剪裁与对比只看到故事。"),
    (P4 + "u3-l10-r1", P4 + "u3-l11-r1", "hard",
     "不先会看传记如何用对比立人，读两篇史论的对比铺陈就只当修辞。"),
    (P4 + "u4-l12-r1", P4 + "u4-l13-r1", "soft",
     "先看懂《玩偶之家》的突转与人物变化，才读得出抒情诗里的情绪转折。"),

    # ---- 跨册：选必上 → 选必中 ----
    (P3 + "u1-l4-r1", P4 + "u1-l2-r1", "soft",
     "先看过非时序的事实组织，梳理政论各部分逻辑关系时更抓得住骨架。"),
    (P3 + "u2-l5-r1", P4 + "u1-l5-r1", "hard",
     "不先会抓儒家的核心概念，接不住「诚」与「正义」这类伦理概念的辨析。"),
    (P3 + "u2-l7-r1", P4 + "u1-l3-r1", "soft",
     "先分析过墨子的反复论说，才看得清立论与驳论的交替。"),
    (P3 + "u1-l3-r1", P4 + "u2-l7-r1", "hard",
     "不先分清事实与背景材料，读报告文学时看不出它的新闻性从何而来。"),
    (P2 + "u1-l3-r1", P4 + "u3-l9-r1", "hard",
     "不先会在《鸿门宴》里读人物言行，就读不出《屈原列传》叙事中的人格。"),
]

ENTRY = {
    P1 + "u6-l10-r1": "初中文言已读过《论语》《狼》等短篇，本课是高中文言议论线的册内起点，先修在图外。",
}


def load_topics():
    return json.load(open(TOP, encoding="utf-8"))["topics"]


def struct_edges(topics):
    """同册内按（单元, 课）相邻连；单元末阅读点接本单元写作点；册间首尾衔接。"""
    books = ["chn-a-g1a", "chn-a-g1b", "chn-a-x1", "chn-a-x2", "chn-a-x3"]
    by_book = {}
    for t in topics:
        by_book.setdefault(t["book_id"], []).append(t)
    out, prev_last = [], None
    for book in books:
        ts = by_book.get(book)
        if not ts:
            continue
        ts = sorted(ts, key=lambda t: (t["unit_no"], t["lesson_no"]))
        reads = [t for t in ts if t["lesson_no"] > 0]
        if prev_last:
            out.append({"a": prev_last, "b": ts[0]["id"], "src": "struct"})
        for a, b in zip(reads, reads[1:]):
            out.append({"a": a["id"], "b": b["id"], "src": "struct"})
        for u in {t["unit_no"] for t in ts}:
            w = [t for t in ts if t["unit_no"] == u and t["lesson_no"] == 0]
            if not w:
                continue
            last = [t for t in reads if t["unit_no"] == u]
            if last:
                out.append({"a": last[-1]["id"], "b": w[0]["id"], "src": "struct"})
        prev_last = ts[-1]["id"]
    return out


def gate(topics, edges):
    ids = {t["id"]: t for t in topics}
    stage = {t["id"]: t.get("grade", 0) for t in topics}
    bad = []
    for e in edges:
        for k in ("a", "b"):
            if e[k] not in ids:
                bad.append("端点不存在 %s → %s" % (e["a"], e["b"]))
                break
    edges = [e for e in edges if e["a"] in ids and e["b"] in ids]
    pairs = {(e["a"], e["b"]) for e in edges}
    for e in edges:
        if e["a"] == e["b"]:
            bad.append("自环 " + e["a"])
        if (e["b"], e["a"]) in pairs:
            bad.append("双向边 %s ↔ %s" % (e["a"], e["b"]))
    for e in edges:
        if e["strength"] == "hard" and stage[e["a"]] > stage[e["b"]]:
            bad.append("阶段倒挂 %s(g%d) → %s(g%d)" % (e["a"], stage[e["a"]], e["b"], stage[e["b"]]))
    g = {}
    for e in edges:
        g.setdefault(e["a"], []).append(e["b"])
    color = {}

    def dfs(u, trail):
        color[u] = 1
        for v in g.get(u, []):
            if color.get(v, 0) == 1:
                bad.append("环 " + " → ".join(trail + [v]))
            elif color.get(v, 0) == 0:
                dfs(v, trail + [v])
        color[u] = 2

    for u in list(g):
        if color.get(u, 0) == 0:
            dfs(u, [u])
    hard = [e for e in edges if e["strength"] == "hard"]
    hg = {}
    for e in hard:
        hg.setdefault(e["a"], []).append(e["b"])

    def reach(u, skip=None):
        seen, stack = set(), [u]
        while stack:
            x = stack.pop()
            for y in hg.get(x, []):
                if y == skip or y in seen:
                    continue
                seen.add(y)
                stack.append(y)
        return seen

    for e in hard:
        if e["b"] in reach(e["a"], e["b"]):
            bad.append("传递约简：%s → %s 存在更长的 hard 路径" % (e["a"], e["b"]))
    indeg = {i: 0 for i in ids}
    outdeg = {i: 0 for i in ids}
    for e in edges:
        outdeg[e["a"]] += 1
        indeg[e["b"]] += 1
    for i, d in indeg.items():
        if d == 0 and ids[i]["lesson_no"] > 0 and ids[i]["unit_no"] > 1 and i not in ENTRY:
            bad.append("零入度且非册首 %s（%s）" % (i, ids[i]["title"]))
    for i, d in outdeg.items():
        if d > 8:
            bad.append("出度过载 %d %s" % (d, i))
    return bad, edges


def main():
    dry = "--dry" in sys.argv[1:]
    topics = load_topics()
    l2 = [{"a": a, "b": b, "strength": w, "reason": r, "src": "l2"} for a, b, w, r in RULES]
    s = struct_edges(topics)
    bad, l2 = gate(topics, l2)
    print("点 %d · L2 %d 条（hard %d / soft %d）· L1 %d 条" % (
        len(topics), len(l2), sum(1 for e in l2 if e["strength"] == "hard"),
        sum(1 for e in l2 if e["strength"] == "soft"), len(s)))
    print("闸门：%d 条问题" % len(bad))
    for x in bad[:20]:
        print("  x " + x)
    if dry:
        return
    json.dump({
        "version": 1,
        "note": ("高中语文 L2 先修边（人判）。理由写「为什么必须先会前者」，只连直接边。"
                 "册内按单元能力线，跨册按同一体裁/能力族的递进。"),
        "stats": {"count": len(l2),
                  "hard": sum(1 for e in l2 if e["strength"] == "hard"),
                  "soft": sum(1 for e in l2 if e["strength"] == "soft")},
        "edges": l2,
    }, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"version": 1,
               "note": "高中语文 L1 结构边：教材印刷顺序 + 单元末接写作点 + 册间首尾衔接。不进解锁判定。",
               "edges": s}, open(OUT_S, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写出 → %s / %s" % (OUT, OUT_S))


if __name__ == "__main__":
    main()
