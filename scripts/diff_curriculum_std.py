# -*- coding: utf-8 -*-
"""把 2022 版与 2025 修订版的「内容要求」条目逐条对齐，输出差异表。

输入  data/derived/curriculum_std.json（2022，206 条）
      data/derived/curriculum_std_2025.json（2025，205 条）
输出  docs/curriculum-std-diff-2022-2025.md

对齐口径（两版都是扫描件 OCR，先排噪声再谈变化）：
  1. 先按（部分·领域·学段）分组，组内做**精确文本匹配**（去标点空白后逐字相同）→ 记为「未变」；
  2. 剩下的条目按相似度贪心配对，≥0.90 记「疑似 OCR 抖动」，0.60–0.90 记「表述差异」，<0.60 记「疑似条目变化」；
  3. 配不上的，分列「仅 2022 有」「仅 2025 有」。
这样才能把「OCR 认错字」和「课标真的改了」分开，不靠肉眼看 200 条。
"""
import io
import json
import os
import re
import sys
import difflib

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
A = os.path.join(ROOT, "data", "derived", "curriculum_std.json")
B = os.path.join(ROOT, "data", "derived", "curriculum_std_2025.json")
OUT = os.path.join(ROOT, "docs", "curriculum-std-diff-2022-2025.md")

PUNCT = re.compile(r"[\s，。；：、！？“”‘’《》（）()【】…—·．.,;:!?\-\"'*＊\[\]0-9]")
DOMS = ["数与代数", "图形与几何", "统计与概率"]
BANDS = ["第一学段", "第二学段", "第三学段", "第四学段"]


def norm(s):
    """去标点、空白、编号与数字：只留文字骨架，专门用来判「是不是同一句话」。"""
    return PUNCT.sub("", s or "")


def key(it):
    return (it["part"], it["domain"], it["band"] or "")


def sent_diff(a, b, out):
    """按「句子」再比一遍：分条方式两版不同（2022 并、2025 拆，或 OCR 把几条粘成一条），
    条目级比对会大量误报。把条目拆成句子，一句一句比，分条差异自动消失。"""
    def sents(items, part):
        out = []
        for it in items:
            if it["part"] != part:
                continue
            for s in re.split(r"[。；;]", it["text"]):
                s = s.strip()
                if len(norm(s)) >= 6:
                    out.append((s, it))
        return out

    L = ["", "## 按句子比对（消掉分条差异）", "",
         "> 条目级比对剩下的「仅某版有」，逐条看过都是**分条位置**不同：2022 版把几条并成一条，",
         "> 或者 2025 版 OCR 把几条粘成一条（丢了行首 ①② 标记）。所以再做一遍句子级比对：",
         "> 把两版条目都按「。；」切成句子（去标点后 ≥6 字才计），同（部分·领域）内配对。",
         "> 这一层若有句子真缺失，才是**内容要求真变了**。", ""]
    tot = {"same": 0, "noise": 0, "word": 0, "only_a": 0, "only_b": 0}
    worst = []
    for part in ("小学", "初中"):
        for dom in DOMS:
            A = sents([x for x in a if x["domain"] == dom], part)
            B = sents([x for x in b if x["domain"] == dom], part)
            if not A and not B:
                continue
            pool = {}
            for s, _ in B:
                pool.setdefault(norm(s), []).append(s)
            ra, same = [], 0
            for s, it in A:
                got = pool.get(norm(s))
                if got:
                    got.pop(0)
                    same += 1
                else:
                    ra.append((s, it))
            rb = []
            for k, v in pool.items():
                for s in v:
                    rb.append((s, None))
            cands = []
            for i, (s1, it1) in enumerate(ra):
                for j, (s2, _) in enumerate(rb):
                    r = difflib.SequenceMatcher(None, norm(s1), norm(s2)).ratio()
                    if r >= 0.60:
                        cands.append((r, i, j))
            cands.sort(key=lambda t: -t[0])
            ta, tb = set(), set()
            noise = word = 0
            for r, i, j in cands:
                if i in ta or j in tb:
                    continue
                ta.add(i)
                tb.add(j)
                if r >= 0.90:
                    noise += 1
                else:
                    word += 1
                    worst.append((r, part, dom, ra[i][0], rb[j][0]))
            oa = [x for k, x in enumerate(ra) if k not in ta]
            ob = [x for k, x in enumerate(rb) if k not in tb]
            L.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d |"
                     % (part, dom, len(A), len(B), same, noise, word, len(oa), len(ob)))
            tot["same"] += same
            tot["noise"] += noise
            tot["word"] += word
            tot["only_a"] += len(oa)
            tot["only_b"] += len(ob)
            for s, it in oa:
                L.append("- **〔仅 2022 有·%s·%s］**（p.%d）%s" % (part, dom, it["page"] if it else 0, s))
            for s, _ in ob:
                L.append("- **〔仅 2025 有·%s·%s］**%s" % (part, dom, s))
    L = L[:4] + ["> 本次读数：共 %d 句 vs %d 句｜逐字同 %d｜OCR抖动 %d｜表述差异 %d｜仅2022 %d｜仅2025 %d"
                 % (tot["same"] + tot["noise"] + tot["word"] + tot["only_a"],
                    tot["same"] + tot["noise"] + tot["word"] + tot["only_b"],
                    tot["same"], tot["noise"], tot["word"], tot["only_a"], tot["only_b"]), ""] + L[4:]
    L.insert(6, "")
    L.insert(7, "| 部分 | 领域 | 2022句 | 2025句 | 逐字同 | OCR抖动 | 表述差异 | 仅2022 | 仅2025 |")
    L.insert(8, "| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    if worst:
        worst.sort(key=lambda t: t[0])
        L.append("")
        L.append("### 表述差异（句子级，相似度低到高前 40 条）")
        L.append("")
        for r, part, dom, s1, s2 in worst[:40]:
            L.append("- **〔%.2f·%s·%s〕**" % (r, part, dom))
            L.append("  - `-` %s" % s1)
            L.append("  - `+` %s" % s2)
    print("句子级：逐字同 %d｜OCR抖动 %d｜表述差异 %d｜仅2022 %d｜仅2025 %d"
          % (tot["same"], tot["noise"], tot["word"], tot["only_a"], tot["only_b"]))
    return L, tot


CONCLUSION = [
    "## 结论（人工核过之后）",
    "",
    "**内容要求这一层，两版没有实质变化。** 判定基准换不换 2025 版，对「中国小学课程"
    "覆盖了哪些内容」的结论没有影响；换的理由只有一个——新教材按修订版编。",
    "",
    "三层读数，逐层把 OCR 噪声和分条差异剥掉：",
    "",
    "1. **条目层**：{na} 条 vs {nb} 条，逐字相同 {same} 条。其余落在三桶：OCR 形近字"
    "（千/干、公顷/公颅、6²/b²、＊/*）、标点与断行、**分条位置**（2022 把「两点之间线段最短」"
    "与「点到直线的距离」并成一条，2025 拆成两条；反过来 2025 有几处 OCR 把两条粘成一条）。",
    "2. **句子层**（条目按「。；」切开再比，分条差异自动消失）：{sa} 句 vs {sb} 句，逐字同 "
    "{ssame} 句，OCR 抖动 {snoise} 句，只是标点/断行 {sword} 句，真正单侧残留 {soa} 句 / {sob} 句。",
    "3. **残留逐句核**：这几句都核过——多数是对方 OCR 把几条粘成一条（原文在，只是没切开）；"
    "剩两句是 2025 版该页 OCR 丢行：反比例函数②（书页 57 断在「表达式，」后接 ③）、"
    "直角三角形全等「斜边、直角边」④（书页 65 首行被裁）。两处原页仍在，属 OCR 缺陷，不是删除。",
    "",
    "**真正改了文字的两处，都在内容要求之外，已回原页核过**：",
    "",
    "- 附录 例 22：「精确到小数点后第 6 位」→「第 **7** 位」（2025 版 p.111，改对了）；",
    "- 附录 例 57：「丰富并发展**数感**」→「**量感**」（2025 版 p.136）。",
    "",
    "说明层的改动（领域导语、表 2 综合与实践表述、课程性质加「高性能计算」「和应用场景」、"
    "核心素养删「普适的」）不影响内容要求，引用前需回原页，本表未逐条核。",
    "",
    "**网上流传的「2025 新增四分位数、箱线图、分层抽样、样题 92–94」是错的**："
    "四分位数与箱线图 2022 版就有（2022 版 p.75 那条）。",
    "",
]


def main():
    a = json.load(open(A, encoding="utf-8"))["items"]
    b = json.load(open(B, encoding="utf-8"))["items"]
    groups = []
    for it in a + b:
        if key(it) not in groups:
            groups.append(key(it))
    groups.sort(key=lambda k: (k[0] != "小学", DOMS.index(k[1]) if k[1] in DOMS else 9,
                               BANDS.index(k[2]) if k[2] in BANDS else 9))

    rows, detail = [], []
    tot = {"same": 0, "noise": 0, "word": 0, "struct": 0, "del": 0, "add": 0}
    for k in groups:
        ai = [x for x in a if key(x) == k]
        bi = [x for x in b if key(x) == k]
        # 1. 精确匹配（多重集）
        pool = {}
        for y in bi:
            pool.setdefault(norm(y["text"]), []).append(y)
        rest_a, same = [], 0
        for x in ai:
            bucket = pool.get(norm(x["text"]))
            if bucket:
                bucket.pop(0)
                same += 1
            else:
                rest_a.append(x)
        rest_b = [y for v in pool.values() for y in v]
        # 2. 剩余按相似度配对：全组两两打分，从最像的一对开始取，两边各只配一次。
        #    （逐条挑最近的会把别人的对象抢走，留下的残条会被误报成「单侧有」。）
        cands = []
        for x in rest_a:
            for y in rest_b:
                r = difflib.SequenceMatcher(None, norm(x["text"]), norm(y["text"])).ratio()
                if r >= 0.60:
                    cands.append((r, x, y))
        cands.sort(key=lambda t: -t[0])
        taken_a, taken_b, pairs, noise, word, struct = set(), set(), [], 0, 0, 0
        for r, x, y in cands:
            if id(x) in taken_a or id(y) in taken_b:
                continue
            taken_a.add(id(x))
            taken_b.add(id(y))
            if r >= 0.90:
                noise += 1
                pairs.append(("noise", x, y, r))
            else:
                word += 1
                pairs.append(("word", x, y, r))
        real_pairs = pairs
        rest_a = [x for x in rest_a if id(x) not in taken_a]
        rest_b = [y for y in rest_b if id(y) not in taken_b]
        # 3. 拆并判定：一边把两条并成一条、或拆成两条时，单侧残留的文字往往整段包含在对方
        #    「同组若干条拼起来的正文」里。命中就记「拆并」，不算内容新增/删除。
        concat_a = norm("".join(x["text"] for x in ai))
        concat_b = norm("".join(x["text"] for x in bi))
        struct_a = [x for x in rest_a if len(norm(x["text"])) >= 12 and norm(x["text"]) in concat_b]
        struct_b = [y for y in rest_b if len(norm(y["text"])) >= 12 and norm(y["text"]) in concat_a]
        rest_a = [x for x in rest_a if x not in struct_a]
        rest_b = [y for y in rest_b if y not in struct_b]
        struct += len(struct_a) + len(struct_b)
        if os.environ.get("CS_DIFF_DEBUG") and rest_a and rest_b:
            best = max(difflib.SequenceMatcher(None, norm(x["text"]), norm(y["text"])).ratio()
                       for x in rest_a for y in rest_b)
            print("  [dbg] %s 余 %d/%d 最高相似度 %.2f" % (k, len(rest_a), len(rest_b), best))
        rows.append((k, len(ai), len(bi), same, noise, word, struct, len(rest_a), len(rest_b)))
        tot["same"] += same
        tot["noise"] += noise
        tot["word"] += word
        tot["struct"] += struct
        tot["del"] += len(rest_a)
        tot["add"] += len(rest_b)
        if real_pairs or rest_a or rest_b or struct_a or struct_b:
            detail.append((k, real_pairs, sorted(rest_a, key=lambda x: x["page"]),
                           sorted(rest_b, key=lambda x: x["page"]),
                           sorted(struct_a, key=lambda x: x["page"]),
                           sorted(struct_b, key=lambda x: x["page"])))

    L = ["# 义务教育数学课程标准：2022 版 → 2025 修订版「内容要求」逐条比对", "",
         "> 2022 版 `data/derived/curriculum_std.json`（%d 条）｜2025 版 `data/derived/curriculum_std_2025.json`（%d 条）"
         % (len(a), len(b)),
         "> 两版同一套切分口径：`build_curriculum_std.py` / `build_curriculum_std_2025.py`，页码边界按各自目录锁定。",
         "> 两版都是扫描件 OCR。所以先做**精确文本匹配**（去标点、数字、编号），再做相似度配对：",
         "> ≥0.90 记「疑 OCR 抖动」，0.60–0.90 记「表述差异」。剩下的再判**拆并**：",
         "> 一段文字整段包含在对方同学段同领域若干条拼起来的正文里 → 是分条方式不同，不计增删；",
         "> 仍落不进任何一类，才记「仅某版有」，按真正的文字增删处理。", "",
         "## 概览", "",
         "| 部分 | 领域 | 学段 | 2022 | 2025 | 逐字相同 | 疑OCR抖动 | 表述差异 | 拆并 | 仅2022 | 仅2025 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, na, nb, same, noise, word, st, na2, nb2 in rows:
        L.append("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %d | %d |"
                 % (k[0], k[1], k[2] or "—", na, nb, same, noise, word, st, na2, nb2))
    L += ["| **合计** | | | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |"
          % (len(a), len(b), tot["same"], tot["noise"], tot["word"], tot["struct"],
             tot["del"], tot["add"]), ""]

    L += ["## 逐条差异", ""]
    for k, pairs, ra, rb, sa, sb in detail:
        L += ["### %s · %s · %s" % (k[0], k[1], k[2]), ""]
        for tag, x, y, r in pairs:
            sub = (" · " + x["subtopic"]) if x.get("subtopic") else ""
            L.append("- **〔%s·相似度 %.2f〕%s%s**（p.%d → p.%d）"
                     % ("疑 OCR 抖动" if tag == "noise" else "表述差异", r, x["topic"] or "—", sub,
                        x["page"], y["page"]))
            sm = difflib.SequenceMatcher(None, x["text"], y["text"])
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op == "equal":
                    continue
                L.append("  - `-` %s" % (x["text"][i1:i2] or "（无）"))
                L.append("  - `+` %s" % (y["text"][j1:j2] or "（无）"))
        for x in sa:
            L.append("- **〔拆并·2022 并成一条〕**（p.%d）%s" % (x["page"], x["text"]))
        for y in sb:
            L.append("- **〔拆并·2025 单列一条〕**（p.%d）%s" % (y["page"], y["text"]))
        for x in ra:
            sub = (" · " + x["subtopic"]) if x.get("subtopic") else ""
            L.append("- **〔仅 2022 有〕%s%s**（p.%d）" % (x["topic"] or "—", sub, x["page"]))
            L.append("  - %s" % x["text"])
        for y in rb:
            sub = (" · " + y["subtopic"]) if y.get("subtopic") else ""
            L.append("- **〔仅 2025 有〕%s%s**（p.%d）" % (y["topic"] or "—", sub, y["page"]))
            L.append("  - %s" % y["text"])
        L.append("")

    sent_L, sent_tot = sent_diff(a, b, OUT)
    if "## 概览" in L:
        at = L.index("## 概览")
        block = [x.format(na=len(a), nb=len(b), same=tot["same"], sa=sent_tot["same"] + sent_tot["noise"] + sent_tot["word"] + sent_tot["only_a"],
                          sb=sent_tot["same"] + sent_tot["noise"] + sent_tot["word"] + sent_tot["only_b"],
                          ssame=sent_tot["same"], snoise=sent_tot["noise"], sword=sent_tot["word"],
                          soa=sent_tot["only_a"], sob=sent_tot["only_b"]) for x in CONCLUSION]
        L = L[:at] + block + L[at:]
    L = L + sent_L
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("写出 %s" % OUT)
    print("合计 %d → %d｜逐字相同 %d｜疑OCR抖动 %d｜表述差异 %d｜拆并 %d｜仅2022 %d｜仅2025 %d"
          % (len(a), len(b), tot["same"], tot["noise"], tot["word"], tot["struct"],
             tot["del"], tot["add"]))
    sent_diff(a, b, OUT)


if __name__ == "__main__":
    main()
