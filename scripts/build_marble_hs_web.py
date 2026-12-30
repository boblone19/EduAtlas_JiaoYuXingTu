# -*- coding: utf-8 -*-
"""海外课程 · 3–18 岁全量索引页（D-783；学段写法见 D-763 补记十）。

一页摊开 Marble 全部 2339 条：上游基础层 1810 条（12 学科，3–14/15 岁）＋
本项目按同一口径接上的扩展层 529 条（8 份账本，14–18 岁），按学科分段、
段内按 Grade 段折叠（基础层按条目起点归段）。数学那一段可切「按条目看／按域看」，
另挂三份 14–18 岁资料层（簇摘要 / 教法 / 课标对位账本）。

事实来源：data/cache/marble/topics.json（基础层）、data/cache/marble/dependencies.json、
data/derived/marble_coverage.json（数学 514 条的四态判定与我方节）、
data/marble_hs/*（扩展层八份账本 + 三份资料层）、data/derived/marble_hs_merge.json（只核对条数）。
"""
import json
import os
import sys
from html import escape as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from marble_hs_subjects import SUBJECTS  # noqa: E402
import marble_name_zh as MZ  # noqa: E402  D-772 补记五：英文条目名下补中文

HS = ROOT / "data" / "marble_hs"
CACHE = ROOT / "data" / "cache" / "marble"
DERIVED = ROOT / "data" / "derived"
OUT = ROOT / "output" / "web"
TPL = ROOT / "web" / "templates"

# 12 个上游学科：中文名、页内 slug、锚点说明、颜色（与星盘一致的科色优先）
SUBJ = {
    "Mathematics": ("数学", "math", "#6fd6e8", "CCSS 数学 + AP 微积分 AB/BC · Precalculus · 统计 · IB AA HL · 英国 A-Level · 安大略 G12"),
    "English": ("英语", "en", "#a89cf2", "CCSS ELA 9-10 / 11-12 两带"),
    "Science": ("科学", "sci", "#7ed6a0", "物理 AP Physics 1/2 · 化学 AP Chemistry · 生物 AP Biology"),
    "History": ("历史", "hist", "#f0b06e", "C3 社会科框架 9-12 带（D1 探究 + D2.His）"),
    "Geography": ("地理", "geo", "#e0a3c8", "C3 社会科框架 9-12 带（D2.Geo）"),
    "Computing": ("计算", "cs", "#8fb8ff", "AP CSA（U1-U10）+ AP CSP（U1-U5）"),
    "Learning to Learn": ("学会学习", "l2l", "#b9b3a6", ""),
    "Life Skills": ("生活技能", "life", "#c8b08a", ""),
    "Personal & Social Development": ("个人与社会", "psd", "#d8a9a0", ""),
    "Art & Design": ("艺术与设计", "art", "#b7c9a3", ""),
    "Performing Arts": ("表演艺术", "perf", "#c9b6d6", ""),
    "Français": ("法语", "fr", "#a9c3d9", ""),
}
SUBJ_ORDER = ["Mathematics", "English", "Science", "History", "Geography", "Computing",
              "Learning to Learn", "Life Skills", "Personal & Social Development",
              "Art & Design", "Performing Arts", "Français"]

# 基础层按起点年龄归段（上游最晚 13 岁起、15 岁终）。段名走家族 Grade 口径（G1=6 岁、G9=14 岁），
# 年龄只出现在副标题里——否则「12–15 岁」会和后面「14–18 岁」的扩展层撞车，看着像两套年龄轴打架
BANDS = [(3, 5, "PreK–K"), (6, 8, "G1–G3"), (9, 11, "G4–G6"), (12, 13, "G7–G8")]

STATE = {"has": ("有", "st-has"), "form": ("形有", "st-form"),
         "none": ("无", "st-none"), "edited": ("已编", "st-edit")}
NOTE_FALLBACK = {
    "has": "我方课里能直接对上这个点，判为「有」；逐条对应见覆盖账本。",
    "form": "我方课只讲到形近的那一层，判为「形有」。",
    "none": "我们教材里没有落点，判为「无」，是要补的地方。",
    "edited": "已按我方口径改写过，判为「已编」。",
}

DOMCN = {
    "Chemical Reactions": "化学反应", "Electricity & Magnetism": "电与磁",
    "Atomic & Nuclear Physics": "原子与原子核", "Algorithms & Programming": "算法与编程",
    "Data Representation": "数据表示", "Digital Systems": "数字系统",
    "Privacy & Security": "隐私与安全", "Designing Digital Solutions": "数字方案设计",
    "Digital Tools & Collaboration": "数字工具与协作", "Artificial Intelligence": "人工智能",
    "Matter & Materials": "物质与材料", "Organisms & Life Processes": "生命与生命过程",
    "Ecosystems & Habitats": "生态与栖息地", "The Human Body": "人体",
    "Forces & Motion": "力与运动", "Energy": "能量", "Waves, Light & Sound": "波·光·声",
    "Scientific Inquiry": "科学探究", "Design & Technology": "设计与技术",
    "Volcanoes & Earthquakes": "火山与地震", "Weather & Climate": "天气与气候",
    "Dinosaurs & Paleontology": "恐龙与古生物", "Animals of the World": "世界动物",
    "Ocean Life": "海洋生物", "Space Exploration": "太空探索", "Polar Regions": "极地",
    "Rainforests": "雨林", "Insects & Minibeasts": "昆虫与小型生物",
    "Earth's Systems": "地球系统", "Space Systems & Earth's History": "太空系统与地球史",
    "Number Representation & Place Value": "数的表示与位值", "Algebra": "代数",
    "Geometry": "几何", "Probability": "概率", "Data & Statistics": "数据与统计",
    "Mathematical Thinking": "数学思维", "Counting & Cardinality": "数数与基数",
    "Addition & Subtraction": "加减", "Multiplication & Division": "乘除",
    "Fractions": "分数·小数·百分数", "Ratio & Proportion": "比与比例", "Measurement": "测量",
    "Reading Comprehension": "阅读理解", "Writing Composition": "写作",
    "Grammar & Punctuation": "语法与标点", "Vocabulary": "词汇", "Speaking & Listening": "听说",
    "English Thinking": "英语思维", "Phonics & Word Reading": "自然拼读与词读",
    "Spelling & Word Study": "拼写与词研", "Handwriting & Transcription": "书写与抄写",
    "Historical Thinking": "历史思维", "Modern History": "现代史", "Medieval Times": "中世纪",
    "Ancient Egypt": "古埃及", "Ancient Greece & Rome": "古希腊罗马",
    "Family & Community History": "家庭与社区史", "Early Societies": "早期社会",
    "Places & Environments": "地方与环境", "Maps & Spatial Skills": "地图与空间技能",
    "Learning to Learn": "学会学习", "Money & Finance": "金钱与理财",
    "Entrepreneurship": "创业", "Food & Cooking": "食物与烹饪", "Health & Safety": "健康与安全",
    "Responsible Decision-Making": "负责任决策", "Empathy & Social Awareness": "同理心与社会意识",
    "Friendship & Cooperation": "友谊与合作", "Self-Regulation & Resilience": "自我调节与韧性",
    "Emotional Literacy": "情绪素养", "Self-Awareness": "自我认知",
    "Drawing & Mark Making": "绘画与笔痕", "Visual Composition": "视觉构图",
    "Music": "音乐", "Dance & Movement": "舞蹈与律动",
    "Langage oral": "口语", "Orthographe": "拼写",
}

# 扩展层 cfg 的 title 写成「Mathematics Grade 9-12」，折叠条上换成中文科名
SUBJCN = {"Mathematics": "数学", "English": "英语", "Physics": "物理", "Chemistry": "化学",
          "Biology": "生物", "Science": "科学", "History": "历史", "Geography": "地理",
          "Computing": "计算", "Learning to Learn": "学会学习", "Life Skills": "生活技能",
          "Personal & Social Development": "个人与社会", "Art & Design": "艺术与设计",
          "Performing Arts": "表演艺术", "Français": "法语"}

EXTRA_CSS = """
.hsbar { position: sticky; top: 0; z-index: 9; display: flex; gap: 8px; flex-wrap: wrap;
  padding: 10px 0; margin: 4px 0 6px; background: color-mix(in srgb, var(--paper) 92%, transparent);
  backdrop-filter: blur(6px); border-bottom: 1px solid var(--line); }
.hsbar a { font-size: 13px; padding: 5px 11px; border: 1px solid var(--line); border-radius: 999px;
  color: var(--ink); text-decoration: none; background: #fff; }
.hsbar a i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
.hsbar a.on { background: #2f6b74; border-color: #2f6b74; color: #fff; font-weight: 600; }
.hsbar a.on b { color: #fff; }
/* D-802：12 个学科改成页内切换，一次只看一科。没有 JS 时（.js 未加）退回全摊开，不影响阅读 */
.js .subj { display: none; }
.js .subj.on { display: block; }
/* 从别的页深链到某一条卡片（map3d-pair 的「在文字版里读这一条」）时，别让 sticky 导航条压住卡片 */
.bcard, .tcard { scroll-margin-top: 120px; }
@media print { .js .subj { display: block !important; } }
.subj { margin: 30px 0 8px; scroll-margin-top: 132px; }
.subj-h { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }
.subj-h h2 { font-size: 21px; margin: 0; }
.subj-h .dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
.subj-meta { font-size: 13px; color: var(--muted); margin: 6px 0 2px; line-height: 1.7; }
.tgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; margin: 12px 0 4px; align-items: start; }
.tcard { border: 1px solid var(--line); border-radius: 12px; background: #fff; padding: 12px 14px; }
/* 教法展开后这张卡横跨整行：386px 窄栏里中文每行只剩 26 字，读起来碎 */
.tcard:has(details.tr[open]) { grid-column: 1 / -1; }
.tcard:target { outline: 2px solid #c9a05a; outline-offset: 2px; background: #f4f5f7; }
.tcard h3 { font-size: 14.5px; margin: 0 0 5px; line-height: 1.45; }
.tcard .tag { font-size: 11.5px; color: var(--muted); letter-spacing: .3px; }
.tcard p { font-size: 12.8px; color: #4b463f; line-height: 1.72; margin: 7px 0 8px; }
.tcard .pre { font-size: 12px; color: var(--muted); line-height: 1.7; }
.tcard .pre b { color: #5f5f67; font-weight: 600; }
.codes { margin-top: 7px; display: flex; gap: 5px; flex-wrap: wrap; }
.codes span { font: 11px/1.5 ui-monospace, Consolas, monospace; padding: 1px 6px; border-radius: 5px;
  background: #f4f5f7; color: #5f5f67; }
.lede { font-size: 13.5px; color: var(--muted); line-height: 1.85; margin: 10px 0 0; }
.lede a { color: #8a5a2b; }

/* —— D-780：簇摘要 / 教法 / 课标对位账本 —— */
.clu { margin: 16px 0 6px; }
/* 一层数据的组标题：Marble 原表 / 我们补的那段，各自带着下面的折叠条或 tab */
.grp-h { display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px;
  margin: 20px 0 8px; padding-bottom: 6px; border-bottom: 1px solid var(--line); }
.grp-h b { font-size: 14.5px; color: #2f6b74; letter-spacing: .2px; }
.grp-h span { font-size: 12px; color: var(--muted); }
/* 学科内部再分子科（目前只有科学：物理 / 化学 / 生物 / 地球与太空 / 探究与技术） */
.subh { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 12px;
  margin: 18px 0 4px; padding: 7px 0 0; border-top: 2px solid #d7ebdd; }
.subh b { font-size: 13.5px; color: #3c7a55; letter-spacing: .2px; }
.subh span { font-size: 11.8px; color: var(--muted); }
.subh em { flex-basis: 100%; font-style: normal; font-size: 11.4px; color: #7b8479; line-height: 1.7; }
/* 14–18 岁没有独立条目的域：不硬凑段摘要，写清内容去了哪个域 */
.clucard.gone { background: #faf9f6; border-style: dashed; }
.clucard.gone h4 span { color: #a08a6a; }
.clucard.gone p { font-size: 12.4px; line-height: 1.78; color: #55504a; margin: 5px 0 0; }
/* 同一批条目的两种视法：radio 切换，零 JS（id 固定 mathview-0/1，只在数学段出现一次） */
.vtabs { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0 4px; }
.vtabs > input { display: none; }
.vtabs > label { font-size: 13px; padding: 6px 14px; border: 1px solid var(--line); border-radius: 999px;
  background: #fff; color: var(--ink); cursor: pointer; }
.vtabs > label:hover { border-color: #c9a05a; }
.vtabs > .v { display: none; flex: 1 0 100%; min-width: 0; }
#mathview-0:checked ~ .v0, #mathview-1:checked ~ .v1 { display: block; }
#mathview-0:checked ~ label[for="mathview-0"],
#mathview-1:checked ~ label[for="mathview-1"] { background: #2f6b74; color: #fff; border-color: #2f6b74; }
.clu > h3 { font-size: 15px; margin: 0 0 4px; }
.clu > p { font-size: 13px; color: var(--muted); line-height: 1.8; margin: 0 0 10px; }
.clugrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 10px; }
.clucard { border: 1px solid var(--line); border-radius: 12px; background: #fff; padding: 11px 14px 12px; }
.clucard h4 { font-size: 14px; margin: 0 0 3px; }
.clucard h4 span { font-size: 11.5px; color: var(--muted); font-weight: 400; margin-left: 6px; }
.clucard dl { margin: 6px 0 0; }
.clucard dt { font-size: 12px; color: #8a5a2b; letter-spacing: .2px; margin-top: 7px; }
.clucard dt:first-of-type { margin-top: 0; }
.clucard dd { font-size: 12.6px; line-height: 1.78; color: #47423b; margin: 2px 0 0; }
details.tr { margin-top: 8px; border-top: 1px dashed var(--line); padding-top: 7px; }
details.tr > summary { cursor: pointer; font-size: 12.2px; color: #8a5a2b; list-style: none; }
details.tr > summary::-webkit-details-marker { display: none; }
details.tr > summary::before { content: "▸ "; }
details.tr[open] > summary::before { content: "▾ "; }
details.tr .trb { margin-top: 7px; font-size: 12.4px; line-height: 1.76; color: #4b463f; }
details.tr .trb p { margin: 0 0 6px; }
details.tr .trb b { color: #5f5f67; font-weight: 600; }
details.tr .trb ul { margin: 2px 0 6px; padding-left: 18px; }
details.tr .trb li { margin: 1px 0; }
details.tr .src { font-size: 11.5px; color: var(--muted); margin-top: 6px; line-height: 1.7; }
.algn { width: 100%; border-collapse: collapse; font-size: 12.4px; margin: 10px 0 4px; }
.algn th, .algn td { border-bottom: 1px solid var(--line); padding: 6px 8px; vertical-align: top; text-align: left; }
.algn th { font-size: 11.8px; color: var(--muted); font-weight: 600; background: #fafafa; }
.algn td.t { font-size: 12.4px; line-height: 1.6; }
.algn td.t i { display: block; font-style: normal; font-size: 11.6px; color: var(--muted); }
.algn .cg { display: inline-flex; gap: 4px; align-items: baseline; margin: 0 10px 3px 0; }
.algn .cg em { font-style: normal; font-size: 11px; color: #8a5a2b; }
.algn .cg code { font: 11px/1.5 ui-monospace, Consolas, monospace; background: #f4f5f7; color: #5f5f67;
  padding: 1px 5px; border-radius: 5px; }
.tcard h3 i.zh { display: block; font-style: normal; font-weight: 400; font-size: 12.6px;
  color: var(--muted); margin-top: 3px; }
details.ledger { margin: 16px 0 4px; border: 1px solid var(--line); border-radius: 12px;
  background: #fff; padding: 11px 14px; }
details.ledger > summary { cursor: pointer; font-size: 13.5px; color: #8a5a2b; list-style: none; }
details.ledger > summary::-webkit-details-marker { display: none; }
details.ledger > summary::before { content: "▸ "; }
details.ledger[open] > summary::before { content: "▾ "; }

/* —— D-783：基础层分带折叠 + 紧凑卡 —— */
details.band { margin: 12px 0 0; border: 1px solid var(--line); border-radius: 12px; background: #fff; }
details.band > summary { cursor: pointer; font-size: 13.5px; padding: 10px 14px; color: #2f6b74;
  list-style: none; font-weight: 600; }
details.band > summary::-webkit-details-marker { display: none; }
details.band > summary::before { content: "▸ "; }
details.band[open] > summary::before { content: "▾ "; }
details.band > summary em { font-style: normal; font-weight: 400; color: var(--muted); margin-left: 8px; }
details.band .bin { padding: 0 14px 12px; }
.bgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 10px; }
.bcard { border: 1px solid var(--line); border-radius: 10px; background: #fdfdfc; padding: 10px 12px; }
.bcard:target { outline: 2px solid #c9a05a; outline-offset: 2px; }
.bcard h4 { font-size: 13.4px; margin: 0 0 3px; line-height: 1.45; }
.bcard h4 i.zh { display: block; font-style: normal; font-weight: 400; font-size: 12.2px;
  color: var(--muted); margin-top: 2px; }
.bcard .tag { font-size: 11.4px; color: var(--muted); letter-spacing: .2px; }
.bcard p { font-size: 12.3px; color: #4b463f; line-height: 1.7; margin: 5px 0 4px; }
.bcard .pre { font-size: 11.6px; color: var(--muted); line-height: 1.65; }
.bcard .pre b { color: #5f5f67; font-weight: 600; }
.st { display: inline-block; font-size: 11px; padding: 0 6px; border-radius: 999px;
  margin-left: 6px; border: 1px solid currentColor; }
.st-has { color: #3f7a52; } .st-form { color: #a8752a; }
.st-none { color: #a35a5a; } .st-ed { color: #5a6fa3; }
details.note > summary { cursor: pointer; font-size: 11.4px; color: #8a5a2b; list-style: none; margin-top: 3px; }
details.note > summary::-webkit-details-marker { display: none; }
details.note > summary::before { content: "▸ 为什么这么判"; }
details.note[open] > summary::before { content: "▾ 为什么这么判"; }
details.note p { font-size: 11.8px; color: #55504a; line-height: 1.72; margin: 4px 0 0; }
"""


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


# ———————————————————————————————— 数学 14–18 岁的三份资料层
CUR_N = {
    "ccss-math": "CCSS 数学", "ap-calculus-ab": "AP 微积分 AB", "ap-calculus-bc": "AP 微积分 BC",
    "ap-precalculus": "AP Precalculus", "ap-statistics": "AP 统计", "ib-math-aa-hl": "IB 数学 AA HL",
    "uk-a-level-maths": "英国 A-Level 数学", "on-math-g12": "安大略 G12 数学",
}


# 12 个域里，14–18 岁这一段没有独立条目的那几个，内容去哪了（按 Marble 自己的收口位置写，不硬凑段摘要）
DOM_GONE = {
    "Measurement": "Marble 在这个域只编到 13 岁；高中的度量内容并进 Algebra（速率、单位与量纲）和 Geometry（面积与体积分）",
    "Fractions": "Marble 在这个域只编到 13 岁；高中的分数内容并进 Number Representation（有理数、有理指数）和 Algebra（有理式）",
    "Multiplication & Division": "Marble 在这个域只编到 13 岁；高中的乘除内容并进 Algebra（多项式、矩阵运算）",
    "Addition & Subtraction": "Marble 在这个域只编到 13 岁；高中的加减内容并进 Algebra（多项式与有理式加减）",
    "Counting & Cardinality": "Marble 在这个域只编到 12 岁；高中的计数内容并进 Probability（计数原理、排列组合）",
    "Ratio & Proportion": "Marble 在这个域只编到 14 岁；高中的比例内容并进 Algebra（变化率、相关变化率、百分率与比例推理）",
}


def clu_block(clusters, all_domains):
    by_dom = {}
    for c in clusters:
        by_dom.setdefault(c["domain"], []).append(c)
    order = sorted(by_dom, key=lambda d: -sum(x["topicCount"] for x in by_dom[d]))
    order += [d for d in all_domains if d not in by_dom]
    cards = []
    for dom in order:
        rows = sorted(by_dom.get(dom, []), key=lambda x: x["ageRangeStart"])
        if not rows:
            cards.append('<div class="clucard gone"><h4>%s<span>14–18 岁无独立条目</span></h4>'
                         '<p>%s</p></div>' % (E(DOMCN.get(dom, dom)), E(DOM_GONE.get(dom, ""))))
            continue
        n = sum(x["topicCount"] for x in rows)
        dts = []
        for c in rows:
            dts.append("<dt>%s · %d–%d 岁 · %d 条</dt><dd>%s</dd>"
                       % (c["gradeBand"], c["ageRangeStart"], c["ageRangeStart"] + 1,
                          c["topicCount"], c["summary"]))
        cards.append('<div class="clucard"><h4>%s<span>%d 条 / %d 个 Grade 段</span></h4><dl>%s</dl></div>'
                     % (E(DOMCN.get(dom, dom)), n, len(rows), "".join(dts)))
    nseg = len(clusters)
    return """<div class="clu">
  <h3>每个 Grade 段的孩子在学什么、难在哪</h3>
  <p>这一栏不含逐条卡，是同一批 169 条的另一种读法：按「域 × 起点 Grade」切成 %d 段，
     每段一两句讲清这一段在学什么、坎在哪。Marble 只编到 15 岁，这 %d 段是我们按同一条口径自己写的，不是译文。
     %d 个域都列在这里：有独立条目的给段摘要，没有的那几个写明内容并去了哪个域——不硬凑空段。</p>
  <div class="clugrid">%s</div>
</div>""" % (nseg, nseg, len(order), "\n".join(cards))


def vtabs(uid, views):
    """同一批数据的两种视法，纯 CSS radio 切换（不引 JS）。views = [(标签, HTML), …]"""
    ins = "".join('<input type="radio" name="%s" id="%s-%d"%s><label for="%s-%d">%s</label>'
                  % (uid, uid, i, " checked" if i == 0 else "", uid, i, t)
                  for i, (t, _) in enumerate(views))
    divs = "".join('<div class="v v%d">%s</div>' % (i, h) for i, (_, h) in enumerate(views))
    return '<div class="vtabs">%s%s</div>' % (ins, divs)


def tr_details(rec):
    p, l, a = rec["pedagogy"], rec["learn"], rec["assess"]
    acts = l.get("activities") or []
    body = ['<p class="trs">%s</p>' % E(p["summary"]),
            "<p><b>做法</b></p><ul>%s</ul>" % "".join("<li>%s</li>" % E(x) for x in p["practices"]),
            "<p><b>表征</b>：%s</p>" % E("；".join(p["representations"])),
            "<p><b>常见误区</b>：%s</p>" % E("；".join(p["misconceptions"]))]
    if acts:
        a0 = acts[0]
        body.append("<p><b>一个任务</b>：%s<br><b>看什么</b>（Marble 原文）：%s</p>"
                    % (E(a0["action"]), E(a0["insight"])))
        body.append("<p><b>学生这样说就对口</b>：%s</p>" % E(a0["feedback"]))
    if a:
        body.append("<p><b>诊断</b>：%s<br><b>分档</b>：%s</p>"
                    % (E(a["task"]), E(" ／ ".join(a["levels"]))))
    src = "、".join(s["name"] for s in rec["sources"])
    body.append('<p class="src">可核锚点：%s（均未做外部核验）</p>' % E(src))
    return '<details class="tr"><summary>怎么教 · 怎么判断会了</summary><div class="trb">%s</div></details>' \
           % "".join(body)


def align_table(jur_rows, topics):
    by_t = {}
    for r in jur_rows:
        by_t.setdefault(r["topicId"], {}).setdefault(r["standards"][0].split(":", 1)[0], [])
        slug = r["standards"][0].split(":", 1)[0]
        for s in r["standards"]:
            by_t[r["topicId"]][slug].append(s.split(":", 1)[1])
    rows = []
    for t in sorted(topics, key=lambda x: (x["ageRangeStart"], x["ageRangeEnd"], x["domain"], x["name"])):
        got = by_t.get(t["id"], {})
        cells = []
        order = {s: i for i, s in enumerate(CUR_N)}
        for slug in sorted(got, key=lambda s: order.get(s, 99)):
            codes = "".join("<code>%s</code>" % c for c in sorted(got[slug]))
            cells.append('<span class="cg"><em>%s</em>%s</span>' % (CUR_N.get(slug, slug), codes))
        zh = MZ.zh(t["name"])
        rows.append('<tr><td class="t">%s%s</td><td>%d–%d</td><td>%s</td></tr>'
                    % (E(t["name"]), ("<i>%s</i>" % E(zh)) if zh else "",
                       t["ageRangeStart"], t["ageRangeEnd"], "".join(cells)))
    return """<table class="algn">
  <thead><tr><th style="width:34%%">主题</th><th style="width:8%%">年龄</th><th>认领的课标单元（%d 条主题 / %d 个课标）</th></tr></thead>
  <tbody>%s</tbody>
</table>""" % (len(topics), len(CUR_N), "\n".join(rows))


# ———————————————————————————————— 卡片
def base_card(t, pre, cov, zh, me=False):
    """基础层一张卡。me=True 时挂数学的四态判定与判定说明。"""
    dom = DOMCN.get(t["domain"], t["domain"])
    head = E(t["name"]) + (('<i class="zh">%s</i>' % E(zh)) if zh else "")
    tag = "%s · %d–%d 岁" % (E(dom), t["ageRangeStart"], t["ageRangeEnd"])
    if me and cov:
        lbl, cls = STATE.get(cov.get("state"), ("—", "st-none"))
        nours = len(cov.get("ours") or [])
        tag += '<span class="st %s">%s</span>' % (cls, lbl)
        if nours:
            tag += '<span class="tag"> 我方 %d 节</span>' % nours
    preline = ('<div class="pre"><b>先修：%s</b></div>' % E("、".join(pre))) if pre else ""
    note = ""
    if me and cov:
        txt = cov.get("note") or NOTE_FALLBACK.get(cov.get("state"))
        if txt:
            note = '<details class="note"><summary></summary><p>%s</p></details>' % E(txt)
    return """<div class="bcard" id="%s">
  <h4>%s</h4>
  <div class="tag">%s</div>
  <p>%s</p>%s%s
</div>""" % (t["id"], head, tag, E(t["description"]), preline, note)


def ext_card(t, pre, trd=None, zh=None):
    """扩展层一张卡（有锚点码、可挂教法）。"""
    dom = DOMCN.get(t["domain"], t["domain"])
    head = E(t["name"]) + (('<i class="zh">%s</i>' % E(zh)) if zh else "")
    cts = "".join("<span>%s</span>" % E(s.split(":", 1)[1].split("/")[-1].replace("-", " "))
                  for s in (t.get("standards") or []))
    preline = ('<div class="pre"><b>先修：%s</b></div>' % E("、".join(pre))) if pre else ""
    return """<div class="tcard" id="%s">
  <h3>%s</h3>
  <div class="tag">%s · %d–%d 岁</div>
  <p>%s</p>%s
  <div class="codes">%s</div>%s
</div>""" % (t["id"], head, E(dom), t["ageRangeStart"], t["ageRangeEnd"],
             E(t["description"]), preline, cts, trd or "")


def grp_head(title, note=""):
    """一层数据的组标题：把「Marble 原表」和「我们补的那段」显式分开，让下面的 tab／折叠条有归属。"""
    return '<div class="grp-h"><b>%s</b>%s</div>' % (E(title), ('<span>%s</span>' % E(note)) if note else "")


def band_block(title, note, cards, open_it=False):
    return """<details class="band"%s>
  <summary>%s<em>%s</em></summary>
  <div class="bin"><div class="bgrid">%s</div></div>
</details>""" % (" open" if open_it else "", title, note, "\n".join(cards))


def sub_head(title, meta, domline):
    """学科内部子科的小标题：比组标题轻一级，下面继续用 Grade 段折叠条。"""
    return ('<div class="subh"><b>%s</b><span>%s</span><em>%s</em></div>'
            % (E(title), E(meta), E(domline)))


def bands_of(items, bpre, cov_by_id, me=False):
    """把一批条目按 PreK–G8 四段切开，段内按起点年龄 → 终点年龄 → 域 → 名排。"""
    out = []
    for lo, hi, grade in BANDS:
        grp = [t for t in items if lo <= t["ageRangeStart"] <= hi]
        if not grp:
            continue
        cards = []
        for t in sorted(grp, key=lambda x: (x["ageRangeStart"], x["ageRangeEnd"], x["domain"], x["name"])):
            zh = MZ.zh(t["name"])
            pre = (bpre.get(t["id"]) or [])[:2]
            cards.append(base_card(t, pre, cov_by_id.get(t["id"]), zh, me=me))
        end = max(t["ageRangeEnd"] for t in grp)
        out.append(band_block("%s · %d 条" % (grade, len(grp)),
                              "起点 %d–%d 岁 · 段内条目最晚读到 %d 岁 · 按起点年龄升序" % (lo, hi, end), cards))
    return out


def main():
    base_topics = read(CACHE / "topics.json")["topics"]
    base_names = {t["id"]: t["name"] for t in base_topics}
    base_deps = read(CACHE / "dependencies.json")["dependencies"]
    cov = read(DERIVED / "marble_coverage.json")
    cov_by_id = {i["id"]: i for dm in cov["domains"] for i in dm["items"]}
    merge = read(DERIVED / "marble_hs_merge.json")
    ext_by_subject = merge.get("extBySubject") or {}

    # 基础层先修：只取 hard 边，每个主题最多挂 2 个前置名
    bpre = {}
    for e in base_deps:
        if e.get("strength") != "hard":
            continue
        nm = base_names.get(e["prerequisiteId"])
        if nm:
            bpre.setdefault(e["topicId"], []).append(nm)

    # 数学 14–18 岁三份资料层
    CLU = read(HS / "clusters_hs.json")
    TR = read(HS / "teaching_research_hs.json")
    AL = read(HS / "curriculum_alignments_hs.json")
    tr_by_topic = {r["topicId"]: r for r in TR["records"]}
    jur_rows = [r for r in AL["alignments"] if r["scope"] == "jurisdiction"]

    # 扩展层按上游 subject 归组（物理/化学/生物同属 Science）
    ext_cfg = {}
    for cfg in SUBJECTS:
        ext_cfg.setdefault(cfg["subject"], []).append(cfg)

    # 科学：Marble 原表只到 domain，没有物理/化学/生物字段。这份映射是我方把 20 个域归到 5 个子科，
    # 只用于页面分块显示，条数仍以 topics.json 为准（下面有两条断言守着）
    SCI = read(DERIVED / "marble_science_split.json")
    sci_key_of_dom = {d["name"]: b["key"] for b in SCI["blocks"] for d in b["domains"]}
    sci_topics = [t for t in base_topics if t["subject"] == "Science"]
    assert all(t["domain"] in sci_key_of_dom for t in sci_topics), \
        "科学有域没进 marble_science_split.json：%s" % sorted({t["domain"] for t in sci_topics} - set(sci_key_of_dom))
    assert sum(b["topicCount"] for b in SCI["blocks"]) == len(sci_topics), \
        "科学五子科条数与 topics.json 不一致"

    nav, secs, printed = [], [], {}
    n_base_all = n_ext_all = 0
    for subj in SUBJ_ORDER:
        cn, slug, color, anchor_note = SUBJ[subj]
        bts = [t for t in base_topics if t["subject"] == subj]
        cfgs = ext_cfg.get(subj, [])
        ext_tot = sum(len(read(HS / c["topics"])["topics"]) for c in cfgs)
        n_base_all += len(bts)
        n_ext_all += ext_tot

        # 科头（条数交给下面两个组标题，这里只说域、年龄与接续位置，不重复）
        ages = sorted({t["ageRangeStart"] for t in bts})
        doms = sorted({t["domain"] for t in bts})
        meta_bits = []
        if bts:
            dom_txt = "%d 个域" % len(doms)
            if subj == "Science":
                dom_txt = "%d 个域 → 5 个子科（%s）" % (len(doms), " / ".join(b["cn"] for b in SCI["blocks"]))
            meta_bits.append("%s · 起点 %d–%d 岁 · 条目终点到 %d 岁"
                             % (dom_txt, min(ages), max(ages), max(t["ageRangeEnd"] for t in bts)))
        if cfgs:
            meta_bits.append("Marble 没编到 14–18 岁，这一段是我们补的")
        else:
            meta_bits.append("Marble 只到 PreK–G8，没有 14–18 岁主题")
        meta = " · ".join(meta_bits)
        if anchor_note:
            meta += "<br>锚点来源：" + anchor_note

        nav.append('<a href="#%s"><i style="background:%s"></i>%s <b>%d</b></a>'
                   % (slug, color, cn, len(bts) + ext_tot))

        blocks = []

        # 组一：Marble 原表（PreK–G8 四段）
        if bts:
            blocks.append(grp_head("Marble 原表 · PreK–G8 · %d 条" % len(bts),
                                   "Marble 自己编的那部分原样搬来、一个字没改；按条目起点归段，段内按起点年龄从低到高排"
                                   "（起点相同的再按终点年龄，同域的挨在一起），同一条会横跨两三段"
                                   + ("；科学按子科分成 5 块——Marble 原表只有域、没有分科，归并口径见页底"
                                      if subj == "Science" else "")))
        if subj == "Science" and bts:
            # 科学：先按 5 个子科分块，每块内再按 Grade 段折叠
            for b in SCI["blocks"]:
                sub = [t for t in bts if sci_key_of_dom[t["domain"]] == b["key"]]
                if not sub:
                    continue
                ages2 = sorted({t["ageRangeStart"] for t in sub})
                blocks.append(sub_head(
                    "科学 · " + b["cn"],
                    "%d 条 · 条目覆盖 %d–%d 岁"
                    % (len(sub), ages2[0], max(t["ageRangeEnd"] for t in sub)),
                    "原表这块来自 %d 个域：%s"
                    % (len(b["domains"]), "、".join("%s %d" % (DOMCN.get(d["name"], d["name"]), d["topicCount"])
                                                   for d in b["domains"]))))
                blocks.extend(bands_of(sub, bpre, cov_by_id))
        else:
            blocks.extend(bands_of(bts, bpre, cov_by_id, me=(subj == "Mathematics")))

        # 组二：扩展层（G9–G12 ＋ 大学预科）；一门科可能有多个 cfg（Science 的物理/化学/生物）
        ext_blocks = []
        ext_n = 0
        for c in cfgs:
            tp = read(HS / c["topics"])
            dp = read(HS / c["deps"])
            topics = tp["topics"]
            by_id = {t["id"]: t for t in topics}
            xpre = {}
            for e in dp["dependencies"]:
                pid = e["prerequisiteId"]
                nm = by_id[pid]["name"] if pid in by_id else base_names.get(pid.replace("mtx_", "mt_"), "Marble 条目")
                if e.get("strength") == "hard":
                    xpre.setdefault(e["topicId"], []).append(nm)
            cards = []
            for t in sorted(topics, key=lambda x: (x["ageRangeStart"], x["ageRangeEnd"], x["domain"], x["name"])):
                zh = MZ.zh(t["name"]) if subj == "Mathematics" else None
                pre = list(dict.fromkeys(xpre.get(t["id"], [])))[:2]
                trd = tr_details(tr_by_topic[t["id"]]) if t["id"] in tr_by_topic else None
                cards.append(ext_card(t, pre, trd, zh))
            printed[subj] = printed.get(subj, 0) + len(topics)
            ext_n += len(topics)
            label_cn = c["title"].replace(" Grade 9-12", "")
            label_cn = SUBJCN.get(label_cn, label_cn)
            if subj == "Mathematics":
                head = "逐条卡 · %d 条" % len(topics)
            elif subj == "Science":
                head = "科学 · %s · %d 条" % (label_cn, len(topics))
            else:
                head = "逐条卡 · %s · %d 条" % (label_cn, len(topics))
            ext_blocks.append(band_block(head, "14–18 岁 · 按起点年龄升序 · Marble 没有这一段，我们按同一套字段补的", cards))

        if cfgs:
            blocks.append(grp_head("Marble 没编、我们补的 · 14–18 岁 · G9–G12 ＋ 大学预科 · %d 条" % ext_n,
                                   "G9–G12 ＋ 大学预科＝高中三年加预科，G9 从 14 岁算起；Marble 最多编到 15 岁，"
                                   "这一段是我们按同一套字段接上的，锚点换成公开预科大纲的单元编号"))

        # 组二里数学能切两种视法：逐条摊卡 / 按域看每段要过哪道坎
        if subj == "Mathematics" and ext_blocks:
            alldoms = sorted({t["domain"] for t in bts},
                             key=lambda d: -sum(1 for t in bts if t["domain"] == d))
            blocks.append(vtabs("mathview", [
                ("按条目看 · %d 条" % ext_n, "".join(ext_blocks)),
                ("按域看 · %d 个域 / %d 段摘要" % (len(alldoms), len(CLU["clusters"])),
                 clu_block(CLU["clusters"], alldoms)),
            ]))
        else:
            blocks.extend(ext_blocks)

        # ④ 数学：课标对位账本
        if subj == "Mathematics" and cfgs:
            mt = read(HS / "topics_hs.json")["topics"]
            blocks.append('<details class="ledger"><summary>课标对位账本 · %d 条主题认领的 %d 个课标的单元码'
                          '</summary>%s</details>' % (len(mt), len(CUR_N), align_table(jur_rows, mt)))

        secs.append("""<section class="subj" id="%s">
  <div class="subj-h"><span class="dot" style="background:%s"></span><h2>%s</h2>
    <span class="tag">%s · 3–18 岁</span></div>
  <div class="subj-meta">%s</div>
%s
</section>""" % (slug, color, cn, subj, meta, "\n".join(blocks)))

    # 与合并层核对：扩展层条数只允许有一套数
    for subj, n in printed.items():
        assert ext_by_subject.get(subj) == n, (
            "科目 %s 的条数与合并层不一致：页面 %d / 合并 %s" % (subj, n, ext_by_subject.get(subj)))
    assert n_ext_all == sum(ext_by_subject.values()), "扩展层总条数与合并层不一致"
    assert n_base_all == len(base_topics), "基础层条数与 topics.json 不一致"

    css = ((TPL / "tokens.css").read_text(encoding="utf-8")
           + (TPL / "style.css").read_text(encoding="utf-8") + EXTRA_CSS)
    total = n_base_all + n_ext_all
    html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>海外课程 · 3–18 岁全量（Marble %d 条：原表 %d ＋ 我们补的 %d）</title>
<script>document.documentElement.className += ' js';</script>
<style>
%s
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>海外课程 <span>3–18 岁全量 · PreK–G12 ＋ 大学预科</span></h1>
      <p>Marble 原表 1810 条的起点从 3 岁铺到 13 岁，终点最高 15 岁（数学），其余学科到 12–14 岁，
         G9–G12 ＋ 大学预科（14–18 岁）这一段一条锚点都没有。这一页把两段一起摊开：<b>Marble 原表 %d 条</b>（12 学科，原样照搬）＋
         <b>我们补的 %d 条</b>（Marble 没有这一段，按同一套字段接上，学段／域／先修边沿用 Marble 写法、
         锚点换成公开预科大纲的单元编号），共 <b>%d 条</b>。按学科分段，每科先放 Marble 原表的四段
         （<b>按条目起点归段</b>——同一条会横跨两三段，所以段名写北美 Grade、年龄只进副标题，
         免得段与段在年龄上互相压住），再放「14–18 岁 · G9–G12 ＋ 大学预科」这一段补的；
         点开哪一段就看哪一段；上面 12 个学科点哪个看哪个，3–18 岁全在这一页。</p>
    </div>
    <div class="stats">
      <div class="stat"><b>%d</b><span>学科</span></div>
      <div class="stat"><b>%d</b><span>主题</span></div>
      <div class="stat"><b>3–18</b><span>岁</span></div>
    </div>
  </div>
  <p class="lede">数学那一段最厚：514 条每条都标着与我们教材的关系（有／形有／无，点开「为什么这么判」
     可看理由；「我方 N 节」是我们教材里对应的节数）；14–18 岁那一段能切「按条目看／按域看」两种视法，另有 169 条教法与诊断、
     一张课标对位账本。
     其余 11 学科的中文译名还没做（只有数学 674 条已译），条目按英文原名呈现——这是数据现状，不硬凑。</p>
  <nav class="hsbar">%s</nav>
%s
  <p class="lede" style="margin-top:26px">数据层 ODbL-1.0、文字层 CC-BY-SA-4.0。AP 单元编号属公开大纲事实，
     条目短名由我们自写，不复制 College Board 原文。详见 NOTICE 与 docs/marble-hs-*.md。
     同一批点也在 <a href="map3d-pair.html">双星系</a> 上；覆盖口径的算法与逐条判定见
     <a href="marble-cover.html">覆盖账本</a>，课标逐条对位见 <a href="marble-curriculum.html">课标对位表</a>。
     科学那 5 个子科（物理 / 化学 / 生物 / 地球与太空 / 探究与技术）是我们按 Marble 的 20 个域归并的——
     原表只到域这一级、没有分科字段，所以每块标题都把所辖的域列了出来，映射见
     data/derived/marble_science_split.json。</p>
  <div class="section-title"><a href="index.html">← 全部科目</a> · <a href="map3d-pair.html">双星系</a>
    · <a href="marble-cover.html">覆盖账本（PreK–AP）</a> · <a href="marble-curriculum.html">课标对位表</a></div>
</div>
<script>
(function () {
  var secs = [].slice.call(document.querySelectorAll('.subj'));
  var links = [].slice.call(document.querySelectorAll('.hsbar a'));
  if (!secs.length || !links.length) return;
  function show(id) {
    var hit = false;
    secs.forEach(function (s) {
      var on = (s.id === id);
      s.classList.toggle('on', on);
      if (on) hit = true;
    });
    if (!hit) { id = secs[0].id; secs[0].classList.add('on'); }
    links.forEach(function (a) {
      a.classList.toggle('on', a.getAttribute('href') === '#' + id);
    });
    return id;
  }
  function openDetails(el) {
    var d = el.closest ? el.closest('details') : null;
    while (d) {
      d.open = true;
      d = d.parentElement && d.parentElement.closest ? d.parentElement.closest('details') : null;
    }
  }
  function barTop() {
    var bar = document.querySelector('.hsbar');
    if (!bar) return 0;
    var y = bar.getBoundingClientRect().top + window.pageYOffset - 8;
    return y > 0 ? y : 0;
  }
  function fromHash() {
    var h = (location.hash || '').slice(1);
    var el = h ? document.getElementById(h) : null;
    if (!el) { show(secs[0].id); return; }
    var sec = el.closest ? el.closest('.subj') : null;
    show(sec ? sec.id : secs[0].id);
    if (!sec) return;
    openDetails(el);
    if (el !== sec) { el.scrollIntoView(); return; }
    window.scrollTo(0, barTop());
  }
  links.forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      var id = a.getAttribute('href').slice(1);
      show(id);
      if (history.replaceState) history.replaceState(null, '', '#' + id);
      window.scrollTo(0, barTop());
    });
  });
  window.addEventListener('hashchange', fromHash);
  fromHash();
})();
</script>
</body>
</html>
""" % (total, n_base_all, n_ext_all, css, n_base_all, n_ext_all, total,
       len(SUBJ_ORDER), total, "".join(nav), "\n".join(secs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "marble-hs.html").write_text(html, encoding="utf-8")
    print("-> output/web/marble-hs.html  %d 学科 / 基础 %d ＋ 扩展 %d = %d 条  %.0f KB"
          % (len(SUBJ_ORDER), n_base_all, n_ext_all, total,
             (OUT / "marble-hs.html").stat().st_size / 1024))


if __name__ == "__main__":
    main()
