# -*- coding: utf-8 -*-
"""把 OCR 行还原成《义务教育数学课程标准（2022年版）》的「内容要求」条目。

输入 data/cache/kb/ocr/p{book_page}.json（kb_ocr_pages.py 的产物），输出：
  data/derived/curriculum_std.json   结构化条目（供 marble-cover 对读）
  docs/curriculum-std-cn.md          人读版

切分口径（逐条可核，不猜）：
  · 领域按目录页码锁定（小学 数与代数 17、图形与几何 27、统计与概率 36、综合与实践 42；
    初中 53 / 62 / 73 / 77），不靠标题识别——OCR 漏一个「（一）数与代数」就会把 27 条挂空。
  · 学段按「第X学段（n～m年级）」标题切。
  · 条目只取「内容要求」小节：
      小学·数与代数/图形与几何/统计与概率 → 「（1）（2）…」编号段
      初中（第四学段）                    → 子主题「（1）有理数」下再分「①②③」
      综合与实践（两个部分）              → 「主题活动N：」「项目学习N：」整块（标题 + 其下各段）
  · 学业要求、教学提示不取：它们是对同一条的行为描述与教法建议，混进来会把一条拆成三条。
"""
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OCRD = os.path.join(ROOT, "data", "cache", "kb", "ocr")
OUT_JSON = os.path.join(ROOT, "data", "derived", "curriculum_std.json")
OUT_MD = os.path.join(ROOT, "docs", "curriculum-std-cn.md")
OUT_HTML = os.path.join(ROOT, "output", "web", "curriculum-std.html")

# 目录给定的页码边界（书页），左闭右开
PART = [(17, 52, "小学"), (53, 79, "初中")]
# 只收三个内容领域。综合与实践在课标里是「主题活动／项目学习」整块，
# 没有编号条目，Marble 分类里也没有对应域，硬抽会把活动标题和活动说明糊成一条——
# 留着以后单独做，先进来的数据必须条条可核。
DOMAIN_RANGE = {
    "小学": [(17, 27, "数与代数"), (27, 36, "图形与几何"),
             (36, 42, "统计与概率")],
    "初中": [(53, 62, "数与代数"), (62, 73, "图形与几何"),
             (73, 77, "统计与概率")],
}
SKIP_RANGE = {"小学": [(42, 53)], "初中": [(77, 80)]}
HEAD_BAND = re.compile(r"^第[一二三四]学段")
ITEM_CN = re.compile(r"^[（(]?\d{1,2}[)）]")
ITEM_CIRCLED = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]")
TOPIC = re.compile(r"^(\d{1,2})[.．、]\s*")
# 主题名与正文粘连时，从这里断：主题名后面一定接一个行为动词
BOUND = re.compile(r"[会对能掌理认感知经历探索]")
ACT = re.compile(r"^(主题活动|项目学习)\s*(\d+)\s*[：:]?\s*(.*)$")
SECTIONS = ("内容要求", "学业要求", "教学提示")
DOMAINS = ("数与代数", "图形与几何", "统计与概率", "综合与实践")
HEADER = re.compile(r"^[!Il|1]?\s*义务教育数学课程标准\s*[（(]\s*2022\s*年版\s*[)）]\s*")
# 见到这些记号就换段：小节名、学段、领域、主题、条目编号
SPLIT = re.compile(
    r"^(【?(?:内容要求|学业要求|教学提示)】?"
    r"|第[一二三四]学段"
    r"|[（(][一二三四][)）]"
    r"|[（(]?\d{1,2}[)）]"
    r"|[①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]"
    r"|\d{1,2}[.．、]\s*\S)"
    r"|^(?:主题活动|项目学习)\s*\d*"
)
# 综合与实践不分主题、按学段成块，靠这句话定学段
BAND_INTRO = re.compile(r"^第([一二三四])学段综合与实践")
SKIP_PAGES = {17}          # 课程内容总表（领域×学段），没有条目
# 页脚注释（正文流里以这些字开头）。2022 版带「1」编号，2025 版带「[1]」。
FOOTNOTE = re.compile(r"^[\[【（(]?[0-9]?\s*(在尺规作图中|本标准中多边形|这些定理不要求|标有)")


def band_of(txt):
    m = HEAD_BAND.match(txt)
    if not m:
        return None
    return m.group(0)


def clean(s):
    s = s.replace("　", " ")
    s = s.replace(" ", "") if not re.search(r"[A-Za-z0-9]", s) else s
    s = re.sub(r"\s+", " ", s).strip()
    if re.match(r"^\d{1,3}$", s):          # 页码
        return ""
    if s in ("续表",):
        return ""
    return s


def load():
    out = []
    for bp in sorted(int(f[1:-5]) for f in os.listdir(OCRD) if f.endswith(".json")):
        page = json.load(open(os.path.join(OCRD, "p%d.json" % bp), encoding="utf-8"))
        # 页脚注释被排进正文流，会被当成正文并打断条目（2025 版 ④ 就被切断了）。
        # 这几条是全书的页脚注释开头，命中就丢行；两版共用同一套剔除口径。
        page["lines"] = [r for r in page["lines"] if not FOOTNOTE.match(r["txt"].strip())]
        out.append(page)
    return out


def paragraphs(page):
    """把一页的行并成段落，返回 [(x0, height, text)]。

    切段不靠缩进缩得像不像（OCR 的缩进时有时无），而是靠**结构记号**：
    以【内容要求】/第X学段/（一）/（1）/1./① 开头的行一定另起一段，其余行一律接到上一段。
    这样标题不会被正文吞掉，正文折行也不会被劈成两条。
    页眉（y≈124）和脚注（「[1]亩…」）先剔掉：前者会顶在段首，后者是注释不是条目。
    """
    lines = []
    for r in page["lines"]:
        t = clean(HEADER.sub("", clean(r["txt"])))
        if not t or r["y0"] < 170:
            continue
        if re.match(r"^\[\d+\]", t) or re.match(r"^\d{1,2}\s*标有", t):
            continue
        lines.append((r["x0"], r["y1"] - r["y0"], t))
    out = []
    for x0, h, t in lines:
        if not out or SPLIT.match(t):
            out.append([x0, h, t])
        else:
            out[-1][2] += t
    return out


def main():
    items = []
    part = domain = band = topic = subtopic = section = None
    act = None                                # 综合与实践的整块（标题 + 段落）
    log = []

    def flush():
        nonlocal act
        if act and act["paras"]:
            items.append({"part": part, "domain": domain, "band": band,
                          "topic": act["title"], "subtopic": None,
                          "page": act["page"], "text": "".join(act["paras"]),
                          "kind": "activity"})
        act = None

    for page in load():
        bp = page["book_page"]
        part = next((p for a, b, p in PART if a <= bp <= b), None)
        if part is None or bp in SKIP_PAGES:   # 11–15 是课程目标；17 是领域×学段总表
            continue
        dom = next((d for a, b, d in DOMAIN_RANGE[part] if a <= bp < b), None)
        if dom is None:                        # 综合与实践整段（42–52 / 77–79）暂不抽
            continue
        if dom and dom != domain:
            flush()
            domain, topic, subtopic, section = dom, None, None, None
        for x0, h, txt in paragraphs(page):
            t = txt.strip().strip("【】").strip()
            b = band_of(t)
            if b and len(t) <= 16:
                flush()
                band, section, topic, subtopic = b, None, None, None
                continue
            mb = BAND_INTRO.match(t)
            if mb:
                flush()
                band, topic, subtopic, section = "第%s学段" % mb.group(1), None, None, None
                continue
            if t in SECTIONS and len(t) <= 6:
                flush()
                section = t
                continue
            if section != "内容要求":
                continue

            # 综合与实践：小学按「主题活动N」整块；初中跟其他领域一样是（1）（2）条目
            if domain == "综合与实践" and part == "小学":
                m = ACT.match(t)
                if m:
                    flush()
                    act = {"title": "%s%s %s" % (m.group(1), m.group(2), m.group(3)),
                           "page": bp, "paras": []}
                elif act is not None:
                    act["paras"].append(t)
                else:                          # 学段导语（「第一学段综合与实践的主题活动，涉及…」）
                    log.append((bp, "综合实践·导语", t[:40]))
                continue

            # 初中：子主题 （1）有理数（短、无句号）；条目 ①… 或 （1）长句
            if part == "初中":
                if ITEM_CN.match(t):
                    short = len(t) <= 14 and "。" not in t and not t.endswith("；")
                    if short and not ITEM_CIRCLED.match(t):
                        subtopic = ITEM_CN.sub("", t).strip()
                        continue
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": subtopic, "page": bp,
                                  "text": t, "kind": "item"})
                    continue
                if ITEM_CIRCLED.match(t):
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": subtopic, "page": bp,
                                  "text": t, "kind": "item"})
                    continue
                m = TOPIC.match(t)
                if m and len(t) <= 16:
                    topic = TOPIC.sub("", t).strip()
                    subtopic = None
                    continue
                if items and len(t) > 10:       # 正文没写完，接上一条
                    items[-1]["text"] += t
                    continue
                log.append((bp, "初中·未分类", t[:40]))
                continue

            # 小学：主题 1.数与运算 ；条目 （1）…
            m = TOPIC.match(t)
            if m:
                rest = TOPIC.sub("", t).strip()
                if len(rest) <= 12:            # 干净的主题标题
                    topic = rest
                    continue
                # 主题名和正文被 OCR 粘成一行（例：「1.数据分类会对物体、图形或数据进行分类…」）
                mm = BOUND.search(rest, 2)
                if mm:
                    topic, rest = rest[:mm.start()].strip(), rest[mm.start():].strip()
                    items.append({"part": part, "domain": domain, "band": band,
                                  "topic": topic, "subtopic": None, "page": bp,
                                  "text": rest, "kind": "item", "unnumbered": True})
                    continue
            if ITEM_CN.match(t):
                # 「（例18)。」这类跨行尾巴会被 ITEM_CN 当成「编号 18」的条目（cs-026 就是这么来的）。
                # 去掉编号后不足 6 个字，一律当续行接上一条。
                rest = ITEM_CN.sub("", t).strip(" （）。")
                if items and len(rest) < 6 and len(t) <= 8:
                    items[-1]["text"] += t
                    continue
                items.append({"part": part, "domain": domain, "band": band,
                              "topic": topic, "subtopic": None, "page": bp,
                              "text": t, "kind": "item"})
                continue
            if items and len(t) > 10:           # 正文没写完，接上一条
                items[-1]["text"] += t
                continue
            log.append((bp, "小学·未分类", t[:40]))
    flush()

    for i, it in enumerate(items, 1):
        it["id"] = "cs-%03d" % i
    meta = {
        "source": "义务教育数学课程标准（2022年版）·四、课程内容"
                  "（小学 p.17–42、初中 p.53–77）",
        "method": "扫描件 OCR（rapidocr）→ 段落还原 → 只取「内容要求」",
        "n": len(items),
        "note": "综合与实践（小学 p.42–52、初中 p.77–79）不在内：课标里它是"
                "「主题活动／项目学习」整块，没有编号条目，Marble 分类也没有对应域。",
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "items": items}, f, ensure_ascii=False, indent=1)

    L = ["# 义务教育数学课程标准（2022年版）· 内容要求条目", "",
         "> 来源 `raw_material/义务教育数学课程标准_2022 年版.pdf`（扫描件，无文本层）。",
         "> 管线 `scripts/kb_ocr_pages.py`（OCR 出带坐标的行）→ `scripts/build_curriculum_std.py`"
         "（段落还原，只取每个领域每个学段「内容要求」）。",
         "> 学业要求、教学提示不取：它们是对同一条的行为描述与教法建议，混进来会把一条拆成三条。",
         "> 综合与实践（主题活动／项目学习整块、无编号条目）暂不进这张表。",
         "", "共 %d 条。" % len(items), ""]
    seen = {}
    for it in items:
        key = (it["part"], it["domain"], it["band"])
        if key not in seen:
            seen[key] = 0
            L += ["", "## %s · %s · %s" % key, ""]
        seen[key] += 1
        head = it["topic"] or ""
        if it.get("subtopic"):
            head += " · " + it["subtopic"]
        L.append("%d. %s%s <sub>p.%d</sub>" % (seen[key], ("**%s**　" % head) if head else "",
                                               it["text"], it["page"]))
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")

    # ---- 页面：便于逐条核对（PDF 是扫描件，肉眼对页最快） ----
    tokens = ""
    tk = os.path.join(ROOT, "web", "templates", "tokens.css")
    if os.path.exists(tk):
        tokens = open(tk, encoding="utf-8").read()
    BANDS = ["第一学段", "第二学段", "第三学段", "第四学段"]
    PARTS = ["小学", "初中"]
    DOMS = ["数与代数", "图形与几何", "统计与概率"]

    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    stats = []
    for p in PARTS:
        for d in DOMS:
            n = sum(1 for x in items if x["part"] == p and x["domain"] == d)
            stats.append('<tr><td>%s</td><td>%s</td>%s<td class="ct">%d</td></tr>'
                         % (p, d, "".join('<td class="ct">%d</td>' % sum(
                             1 for x in items if x["part"] == p and x["domain"] == d
                             and x["band"] == b) for b in BANDS), n))

    rows = []
    for p in PARTS:
        for d in DOMS:
            for b in BANDS:
                grp = [x for x in items if x["part"] == p and x["domain"] == d and x["band"] == b]
                if not grp:
                    continue
                rows.append('<tr class="grp" data-p="%s" data-d="%s" data-b="%s">'
                            '<td colspan="4">%s · %s · %s<span class="n">%d 条</span></td></tr>'
                            % (p, d, b, p, d, b, len(grp)))
                for x in grp:
                    topic = x["topic"] or "—"
                    if x.get("subtopic"):
                        topic += " · " + x["subtopic"]
                    rows.append('<tr class="it" data-p="%s" data-d="%s" data-b="%s">'
                                '<td class="tp">%s</td><td class="tx">%s</td>'
                                '<td class="id">%s</td><td class="pg">p.%d</td></tr>'
                                % (p[0], d, b, esc(topic), esc(x["text"]), x["id"], x["page"]))

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>义务教育数学课程标准 2022 · 内容要求条目</title>
<style>
__TOKENS__
*{box-sizing:border-box}
body{background:var(--paper)}
.wrap{max-width:1240px;margin:0 auto;padding:32px 20px 70px}
.kicker{margin:0 0 6px;font-size:12px;letter-spacing:.14em;color:var(--brand);text-transform:uppercase}
h1{margin:0 0 10px;font-size:26px;line-height:1.34}
.lede{margin:0 0 16px;max-width:74ch;font-size:14.5px;color:#5f5f67}
.lede b{color:#1b1b1f}
.rule{margin:0 0 20px;padding-left:13px;border-left:2px solid var(--brand);font-size:13px;
      line-height:1.85;color:#6a6a72;max-width:78ch}
table{width:100%;border-collapse:collapse;font-size:12.6px;background:var(--card);
      border:1px solid var(--line);border-radius:6px;overflow:hidden}
th{text-align:left;font-weight:600;font-size:11.3px;color:#9a9aa2;padding:8px 10px;
   border-bottom:1px solid var(--line);background:#f4f5f7}
td{padding:7px 10px;border-bottom:1px solid rgba(0,0,0,.05);vertical-align:top;line-height:1.62}
.ct{text-align:right;font-variant-numeric:tabular-nums}
tr.grp td{background:#f4f5f7;font-weight:600;color:#1b1b1f;font-size:12.8px}
tr.grp .n{margin-left:8px;font-weight:400;font-size:11.5px;color:#9a9aa2}
td.tp{width:19%;color:#8a5a12}
td.tx{color:#1b1b1f}
td.id{width:68px;color:#c9ccd4;font-size:11.5px}
td.pg{width:56px;text-align:right;color:#9a9aa2;font-variant-numeric:tabular-nums}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.chip{appearance:none;border:1px solid var(--line);background:var(--card);cursor:pointer;
      border-radius:999px;padding:5px 13px;font:inherit;font-size:12.5px;color:#6a6a72}
.chip.on{background:var(--brand);border-color:var(--brand);color:#fff;font-weight:600}
.hide{display:none}
h2{font-size:16px;margin:26px 0 10px}
</style></head><body class="subj-math"><div class="wrap">
<p class="kicker">基准 · 中国 · 义务教育数学课程标准（2022 年版）</p>
<h1>内容要求 __N__ 条：小学 __NP__ · 初中 __NC__</h1>
<p class="lede">这是判「该不该补」的第三条腿。Marble 说某条要有，教材里没编，
过去只能说「Marble 有我们没有」；加上这一层才能问出<b>「中国课标要不要求」</b>——
要求而不编是真缺，不要求就是结构差。</p>
<p class="rule">口径：只取四、课程内容里每个领域每个学段<b>「内容要求」</b>小节下的编号条目。
学业要求、教学提示不取（它们是对同一条的行为描述和教法建议，混进来会把一条拆成三条）。
综合与实践在课标里是「主题活动／项目学习」整块、没有编号条目，Marble 分类也没有对应域，暂不收录。</p>

<h2>分布</h2>
<table><thead><tr><th>部分</th><th>领域</th>__BANDHEAD__<th class="ct">合计</th></tr></thead>
<tbody>__STATS__</tbody></table>

<h2>逐条</h2>
<div class="chips" id="f">
  <button class="chip on" data-k="part" data-v="">全部</button>
  <button class="chip" data-k="part" data-v="小">小学</button>
  <button class="chip" data-k="part" data-v="初">初中</button>
  <span style="width:10px"></span>
  <button class="chip on" data-k="dom" data-v="">全领域</button>
  <button class="chip" data-k="dom" data-v="数与代数">数与代数</button>
  <button class="chip" data-k="dom" data-v="图形与几何">图形与几何</button>
  <button class="chip" data-k="dom" data-v="统计与概率">统计与概率</button>
</div>
<table><thead><tr><th>主题</th><th>内容要求（原文）</th><th>编号</th><th>页</th></tr></thead>
<tbody>__ROWS__</tbody></table>

<p class="rule" style="margin-top:20px">页码是<b>书页</b>（PDF 第 n+6 页）。原文是扫描件 OCR 结果，
已按段落还原并逐条可核；个别符号（如「＜」「≤」）OCR 会认错，引用前对一眼原页。</p>
</div>
<script>
var st = {part: "", dom: ""};
document.querySelectorAll('#f .chip').forEach(function (b) {
  b.addEventListener('click', function () {
    var k = b.dataset.k;
    st[k] = b.dataset.v;
    document.querySelectorAll('#f .chip').forEach(function (x) {
      if (x.dataset.k === k) x.classList.toggle('on', x === b);
    });
    document.querySelectorAll('tr.it,tr.grp').forEach(function (tr) {
      var ok = (!st.part || tr.dataset.p === st.part) && (!st.dom || tr.dataset.d === st.dom);
      tr.classList.toggle('hide', !ok);
    });
  });
});
</script></body></html>
"""
    html = (html.replace("__TOKENS__", tokens).replace("__BANDHEAD__",
            "".join('<th class="ct">%s</th>' % b for b in BANDS))
            .replace("__STATS__", "".join(stats)).replace("__ROWS__", "".join(rows))
            .replace("__N__", str(len(items)))
            .replace("__NP__", str(sum(1 for x in items if x["part"] == "小学")))
            .replace("__NC__", str(sum(1 for x in items if x["part"] == "初中"))))
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    open(OUT_HTML, "w", encoding="utf-8").write(html)
    print("写出 %s（%d 字节）" % (OUT_HTML, len(html.encode("utf-8"))))

    from collections import Counter
    print("写出 %s（%d 条）" % (OUT_JSON, len(items)))
    print("写出 %s" % OUT_MD)
    for k, v in Counter((x["part"], x["domain"]) for x in items).items():
        print("  %s %s：%d" % (k[0], k[1], v))
    print("按学段 ", dict(Counter((x["part"], x["band"]) for x in items)))
    print("kind  ", dict(Counter(x["kind"] for x in items)))
    print("缺学段 %d 条 / 缺主题 %d 条" % (sum(1 for x in items if not x["band"]),
                                          sum(1 for x in items if not x["topic"])))
    print("未分类 %d 处：" % len(log))
    for bp, why, t in log[:15]:
        print("   p.%d %s %s" % (bp, why, t))


if __name__ == "__main__":
    main()
