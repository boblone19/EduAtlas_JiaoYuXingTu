"""抽取语文教材：PDF -> 册级 meta / 目录 / 课级 JSON（可选：人工校对用 Markdown）。

设计约束（见 docs/SPEC.md）
--------------------------
1. JSON 是权威源，Markdown 只是由它生成的校对视图，单向，不反向解析；
   该校对视图自 2026-12-26 起默认不写（`WRITE_REVIEW = False`，见 D-009 修订）；
2. 每个块都必须带 page（课本印刷页码），保证「可追溯到原页」；
3. 拼音一律经 data/pinyin_map.json 还原；出现未登记的编码字母时，
   不静默保留乱码，而是在 warnings 里点名，并把原文留在 pinyin_raw。

跨册通用性（v0.2）
------------------
各册、各年级的排版差异比预想大，脚本里的阈值一律相对「本课正文字号」，
不写死磅数：
- 正文字号按课内所有行的汉字数加权取众数（标题字少，压不过正文）；
- 课题 ≈ 正文 ×1.45，展示大字 ≈ ×1.9，田字格 ≈ 正文 ×1.15 且字字等距，
  练习提示 ≈ ×0.7，注释 ≈ ×0.65；
- 目录有两种版式：一上「课号 / 课题 / 页码」三行式，三年级以后
  「课号 课题…………页码」点引导线式，解析器两种都吃；
- 三年级起有略读课文（*）、口语交际、习作，各有独立的编号前缀。

用法
----
    python scripts/extract_chinese.py chn-g1a
"""

from __future__ import annotations

import difflib
import json
import re
import statistics
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "manifest.csv"
PY_MAP = ROOT / "data" / "pinyin_map.json"
DERIVED = ROOT / "data" / "derived"
REVIEW = ROOT / "output" / "review"
# 2026-12-26：Markdown 校对稿停写（D-009 修订）。理由见 docs/DECISIONS.md——
# 524 份逐课 md 曾长期跟着 git 走（1.4 MB），而正文层后来的修正不会回写它，
# 作为「校对底本」已经比数据旧。要恢复校对视图：把这里改成 True 再重跑该册。
WRITE_REVIEW = False

PY_FONT = "HanyuXi"
DOT_FONT = "Kenten"          # 着重号（字下小圆点），文本层里是数字 3，必须剔除
FOOTER_MARK = "仅供个人学习使用"
PAGE_NO_RE = re.compile(r"^\d{1,3}$")
LEADER_RE = re.compile(r"^(?P<title>.*?)[.．·]{3,}\s*(?P<page>\d{1,3})\s*$")
UNIT_RE = re.compile(r"^第([一二三四五六七八九十]+)单元\s*(?:[·•]\s*(.+?))?\s*(?:[.．·]{3,}\s*\d{1,3})?$")
INLINE_NO_RE = re.compile(r"^(\d{1,2})\s*(?:[*＊]\s*)?(.*)$")
APPENDIX_NAMES = ("识字表", "写字表", "词语表", "笔画名称表", "常用偏旁名称表", "后记")
APPENDIX_RE = re.compile("(" + "|".join(APPENDIX_NAMES) + ")$")
# 目录里的分区标签：它们本身不是课，只决定紧随其后那条内容是哪种课
SECTION_LABELS = ("阅读", "口语交际", "习作", "写话", "综合性学习", "语文园地", "快乐读书吧")
ACTIVITY_LABELS = ("口语交际", "习作", "写话", "综合性学习")
CJK_ONLY = re.compile(r"[\u4e00-\u9fff]+")


# ---------------------------------------------------------------- 基础工具

def clean(s: str) -> str:
    """去掉全角空格、零宽字符等排版填充，压缩多余空白。"""
    s = re.sub(r"[\u2002\u2003\u2009\u00a0\u200b\u200c\u200d\t]", " ", s)
    return re.sub(r"[ ]{2,}", " ", s).strip()


def norm_toc(s: str) -> str:
    """目录行归一：去掉所有排版空白，便于匹配引导线。"""
    return re.sub(r"[\u2002\u2003\u2009\u00a0\t ]", "", s)


def strip_tone(s: str) -> str:
    return "".join(c for c in s if not ("\u0300" <= c <= "\u036f"))


def is_cjk(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def decode(raw: str, mapping: dict[str, str]) -> tuple[str, list[str]]:
    """把原始拼音串还原成带调拼音；返回 (结果, 未登记字母)。"""
    out, missing = [], []
    for c in raw:
        if c in mapping:
            out.append(mapping[c])
        else:
            out.append(c)
            if c.isupper():
                missing.append(c)
    return "".join(out), missing


# ---------------------------------------------------------------- 版面解析

def cluster_lines(spans: list[dict], tol: float = 8.0) -> list[dict]:
    """按 y 聚类成行，行内按 x 排序。

    注：曾试过加「同行字号必须接近」的护栏，想拆开「正文练习 + 小字说明」被粘成一句的情况，
    但实测会把四线格里的音节行拆碎（34 课受影响），收益远小于风险，故回退。
    小字说明被并入上一句的问题记在 DECISIONS D-013，属已知外观瑕疵，内容本身无误。
    """
    spans = sorted(spans, key=lambda s: (round(s["bbox"][1]), s["bbox"][0]))
    lines: list[list[dict]] = []
    for sp in spans:
        y = sp["bbox"][1]
        if lines and abs(lines[-1][0]["bbox"][1] - y) <= tol:
            lines[-1].append(sp)
        else:
            lines.append([sp])
    out = []
    for group in lines:
        group.sort(key=lambda s: s["bbox"][0])
        out.append({
            "spans": group,
            "text": clean("".join(s["text"] for s in group)),
            "x0": min(s["bbox"][0] for s in group),
            "x1": max(s["bbox"][2] for s in group),
            "y0": min(s["bbox"][1] for s in group),
            "y1": max(s["bbox"][3] for s in group),
            "size": max(s["size"] for s in group),
            "fonts": {s["font"] for s in group},
        })
    return out


def char_cells(line: dict) -> list[dict]:
    """把一行拆成「字格」：多字 span 按宽度均分，便于逐字贴拼音。"""
    cells = []
    for s in line["spans"]:
        txt = s["text"]
        if not txt:
            continue
        x0, y0, x1, y1 = s["bbox"]
        n = len(txt)
        w = (x1 - x0) / n if n else 0
        for i, ch in enumerate(txt):
            cells.append({
                "ch": ch,
                "x0": x0 + i * w,
                "x1": x0 + (i + 1) * w,
                "y0": y0,
            })
    return cells


def attach_pinyin(line: dict, py_spans: list[dict], mapping: dict) -> tuple[list[dict], list[str]]:
    """给行内每个汉字贴上正上方的拼音。"""
    cells = char_cells(line)
    out, missing_all = [], []
    for cell in cells:
        ch = cell["ch"]
        if not is_cjk(ch):
            out.append({"ch": ch, "pinyin": ""})
            continue
        cx = (cell["x0"] + cell["x1"]) / 2
        best, best_d = None, 99.0
        for p in py_spans:
            px0, py0, px1, py1 = p["bbox"]
            if not (line["y0"] - 24 <= py0 <= line["y0"] - 1):
                continue
            if px1 < cell["x0"] - 2 or px0 > cell["x1"] + 2:
                continue
            d = abs((px0 + px1) / 2 - cx)
            if d < best_d:
                best, best_d = p, d
        if best is None or best_d > max(6.0, (cell["x1"] - cell["x0"]) * 0.8):
            out.append({"ch": ch, "pinyin": ""})
            continue
        text, missing = decode(best["text"].strip(), mapping)
        missing_all += missing
        out.append({"ch": ch, "pinyin": text})
    return out, missing_all


def body_size_of(lines: list[dict], default: float = 14.0) -> float:
    """本课正文字号：按汉字数加权取众数（标题字太少，压不过正文）。"""
    weight: dict[float, int] = {}
    for ln in lines:
        if any(PY_FONT in f for f in ln["fonts"]):
            continue
        n = sum(1 for c in ln["text"] if is_cjk(c))
        if n < 4:
            continue
        key = round(ln["size"], 1)
        weight[key] = weight.get(key, 0) + n
    if not weight:
        return default
    return max(weight.items(), key=lambda kv: kv[1])[0]


def is_grid(line: dict) -> bool:
    """判断是否「田字格」：每个字是独立 span，且字与字之间留出格距。"""
    spans = [s for s in line["spans"] if s["text"].strip()]
    if len(spans) < 2:
        return False
    if not all(len(s["text"].strip()) == 1 and is_cjk(s["text"].strip()) for s in spans):
        return False
    gaps = [b["bbox"][0] - a["bbox"][2] for a, b in zip(spans, spans[1:])]
    return statistics.median(gaps) > line["size"] * 0.22


def pinyin_coverage(line: dict, py_spans: list[dict]) -> float:
    """行内汉字有多少比例带注音（用来认出生字条）。"""
    cells = [c for c in char_cells(line) if is_cjk(c["ch"])]
    if not cells:
        return 0.0
    hit = 0
    for cell in cells:
        cx = (cell["x0"] + cell["x1"]) / 2
        for p in py_spans:
            px0, py0, px1, py1 = p["bbox"]
            if line["y0"] - 24 <= py0 <= line["y0"] - 1 and px1 >= cell["x0"] - 2 \
                    and px0 <= cell["x1"] + 2 and abs((px0 + px1) / 2 - cx) <= max(
                        6.0, (cell["x1"] - cell["x0"]) * 0.8):
                hit += 1
                break
    return hit / len(cells)


def classify(line: dict, body: float, py_cov: float) -> str:
    text, size, fonts = line["text"], line["size"], line["fonts"]
    if not text:
        return "empty"
    if FOOTER_MARK in text:
        return "footer"
    if any("Futura" in f for f in fonts):
        return "lesson_no"        # 课题左侧的课次数字，单独识别，不混进标题
    if any(PY_FONT in f for f in fonts):
        cjk_in_line = sum(1 for c in text if is_cjk(c))
        if cjk_in_line == 0:
            # 整行没有汉字，才是真正的拼音行：课题、四线格、字上注音
            if size >= body * 2.0:
                return "pinyin_title"     # 拼音课的课题，本身是拼音
            if size >= body * 0.75:
                return "pinyin_letter"    # 四线格里的字母与声调练习
            return "pinyin_annot"         # 汉字上方的注音，已随字采集，行本身丢弃
        # 汉字与注音混排（高年级注释里的生僻字注音）：按普通文本行继续判定
    if PAGE_NO_RE.match(text) and line["y0"] > 650:
        return "page_number"
    if "单元" in text and line["y0"] < 45:
        return "header"
    cjk = [c for c in text if is_cjk(c)]
    others = [c for c in text if not is_cjk(c) and not c.isspace()]
    # 页首大字号只是「嫌疑课题」，最终由 extract_lesson 与目录比对确认
    if size >= body * 1.42 and 78 <= line["y0"] <= 150:
        return "title_candidate"
    # 特大号字：识字课把单个字放得很大做展示，一般不超过 3 个字
    if size >= body * 1.9 and others == [] and 1 <= len(cjk) <= 3:
        return "display"
    # 生字条：整行都是汉字、字数不多。两个判据任一成立即可——
    # ① 每个字上方都印了注音（低年级全文注音册）；② 条目之间留了空格（表格化排版）。
    # 古诗行虽然也是纯汉字，但没有空格也没有逐字注音，不会被误收。
    if others == [] and 1 <= len(cjk) <= 16 and body * 0.75 <= size <= body * 1.6:
        if py_cov >= 0.55:
            return "vocab"
        if 2 <= len(cjk) <= 14 and " " in text.strip() and size <= body * 1.1:
            return "vocab"
    # 田字格「会写字」：无注音、字号明显大于正文的纯汉字短行。
    # 不能用「字与字之间有格距」判，描红字常被画成一串紧邻的 span。
    if others == [] and 2 <= len(cjk) <= 10 and size > body * 1.1:
        return "write_char"
    if size >= body * 0.9:
        return "body"
    if size >= body * 0.66:
        # 短到只有「汉乐府」「〔唐〕李白」这种，是作者/出处行，不是练习指令
        if len(text) <= 8 and not re.search(r"[。？，：]", text):
            return "byline"
        return "prompt"           # 课后练习提示 / 题干
    # 字号明显小于正文：注释、图注、版权说明
    return "note"


def read_page(page: pymupdf.Page, pdf_index: int) -> dict:
    """读一页：剔除旋转文字、着重号与空 span，返回聚类后的行。"""
    d = page.get_text("dict")
    spans, printed = [], None
    for b in d["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            if line.get("dir", (1, 0))[0] < 0.7:
                continue                      # 竖排边栏（单元侧标 / 页码标签）
            for s in line["spans"]:
                if DOT_FONT in s["font"] or s["size"] < 4.5:
                    continue                  # 着重号在文本层里是数字 3
                if not s["text"].strip():
                    continue
                spans.append(s)
    py_spans = [s for s in spans if PY_FONT in s["font"]]
    # 课次数字用的是 Futura，紧贴课题同一行；提前剔除，否则会把整行标题一起判成课号
    body = [s for s in spans if "Futura" not in s["font"]]
    lines = cluster_lines(body)
    # 页眉左侧的单元标签（「阅读」「习作」按字拉开排版）会被当成大字，剔掉；
    # 页边竖排的标签同理。课题在 y≈50，不受影响。
    right = page.rect.width * 0.86
    lines = [ln for ln in lines
             if not (ln["x0"] > right and len(ln["text"]) <= 4)
             and not (ln["y0"] < 46 and len(ln["text"]) <= 4)]
    return {"pdf_index": pdf_index, "printed": printed, "lines": lines, "py": py_spans}


def printed_page_no(page: pymupdf.Page) -> int | None:
    """取页面底部印的页码。目录页不印页码，用它把目录与正文分开。"""
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            text = clean("".join(s["text"] for s in line["spans"]))
            if PAGE_NO_RE.match(text) and line["bbox"][1] > 650:
                return int(text)
    return None


def parse_toc(doc: pymupdf.Document) -> tuple[list[dict], int]:
    """从目录页解析单元与条目。返回 (条目列表, 页码偏移)。

    兼容两种版式：
    - 三行式（一上）：课号 / 课题 / 页码 各占一行；
    - 引导线式（二上起）：课号 课题…………页码 同一行。

    目录是双栏排版，文本层的先后顺序与阅读顺序不一致（四下的「母鸡」「白鹅」
    会出现在「第四单元」标题之前）。所以这里不按扫描顺序定单元归属，而是：
    先把单元标题本身也当成一个带页码的条目，全部按页码排序，
    再让每个条目归属「页码不超过它、且离它最近的单元标题」。
    """
    stream: list[dict] = []          # 单元标题与课目混排的原始流，保留扫描序号
    repairs: list[str] = []          # 目录文本粘连等修补记录
    pend: dict = {"no": None, "title": None, "marker": None, "label": None, "skim": False}

    def reset() -> None:
        pend.update({"no": None, "title": None, "marker": None, "label": None, "skim": False})

    def emit(title: str, page: int) -> None:
        # 页内粘连：「习作：我学会了语文园地」这类把下一条吸进了标题
        if "语文园地" in title[1:] and not title.startswith("语文园地"):
            repairs.append(f"目录标题粘连：{title}")
            title = title.split("语文园地")[0]
        # 目录里「快乐读书吧」与它的主题分两行，抽取后会粘成「快乐读书吧读书真快乐」；
        # 补回分隔符，和别的册「快乐读书吧：读古典名著，品百味人生」写法对齐
        if title.startswith("快乐读书吧") and len(title) > len("快乐读书吧"):
            rest = title[len("快乐读书吧"):].lstrip("：:· 　")
            if rest:
                repairs.append(f"读书吧标题补分隔符：{title} -> 快乐读书吧：{rest}")
                title = "快乐读书吧：" + rest
        label = pend["label"]
        for key in ("口语交际", "综合性学习", "习作例文", "习作", "写话"):
            if title.startswith(key):
                label = "习作" if key == "习作例文" else key
                title = title[len(key):].lstrip("：: ")
                break
        stream.append({
            "kind": "entry", "no": pend["no"], "title": title, "page": page,
            "marker": pend["marker"], "label": label, "skim": pend["skim"],
            "order": len(stream),
        })
        reset()

    # 目录页从「目录」二字所在页开始，最多连续 4 页；
    # 不能无条件扫前 10 页——一上的首页印着单元名，会被误当成目录。
    toc_start = next((p for p in range(min(10, doc.page_count))
                      if "目录" in doc[p].get_text("text")), None)
    toc_pages = []
    if toc_start is not None:
        for p in range(toc_start, min(toc_start + 5, doc.page_count)):
            if printed_page_no(doc[p]) is not None:
                break                  # 出现页脚页码，说明已经离开目录、进入正文
            toc_pages.append(p)
    for pno in toc_pages:
        raw = doc[pno].get_text("text")
        for token in raw.splitlines():
            t = norm_toc(token)
            if not t or FOOTER_MARK in t or t == "目录":
                continue
            m = UNIT_RE.match(t)
            if m:
                name = f"第{m.group(1)}单元"
                if m.group(2):
                    name += f"·{m.group(2)}"
                stream.append({"kind": "unit", "name": name, "page": None,
                               "order": len(stream)})
                reset()
                continue
            if t in ("我上学了",):
                stream.append({"kind": "unit", "name": "入学教育", "page": None,
                               "order": len(stream)})
                reset()
                continue
            # 附录三表
            if APPENDIX_RE.search(t) and not t[0].isdigit():
                m = LEADER_RE.match(t)
                page = int(m["page"]) if m else None
                name = APPENDIX_RE.search(t).group(1)
                if page is None:
                    pend["title"] = name
                    pend["marker"] = "附录"
                else:
                    stream.append({"kind": "unit", "name": "附录", "page": None,
                                   "order": len(stream)})
                    pend["marker"] = "附录"
                    emit(name, page)
                continue
            # 纯数字：没有待定课题时是课号，有则是页码
            if PAGE_NO_RE.match(t):
                if pend["title"]:
                    if pend["marker"] == "附录":
                        stream.append({"kind": "unit", "name": "附录", "page": None,
                                       "order": len(stream)})
                    emit(pend["title"], int(t))
                else:
                    pend["no"] = int(t)
                continue

            m = LEADER_RE.match(t)
            title_raw = m["title"] if m else t
            page = int(m["page"]) if m else None
            marker = "◎" if "◎" in title_raw else pend["marker"]
            if "◎" in title_raw:
                pend["marker"] = "◎"
            skim = "*" in title_raw or "＊" in title_raw
            title_raw = title_raw.replace("◎", "").replace("*", "").replace("＊", "")
            no = pend["no"]
            if re.match(r"^\d{1,2}(?![\d.])", title_raw):
                m2 = INLINE_NO_RE.match(title_raw)
                no, title_raw = int(m2.group(1)), m2.group(2)
            title_raw = clean(title_raw)

            # 分区标签行：只登记「接下来是哪种课」
            if title_raw in SECTION_LABELS and page is None:
                pend["label"] = title_raw
                continue
            if not title_raw:
                continue
            if page is None:
                # 尚未拿到页码：先攒着课题（可能是下一行才给页码）
                pend["title"] = f"{pend['title']} {title_raw}".strip() if pend["title"] else title_raw
                pend["no"] = no
                pend["skim"] = skim
                continue

            # 有页码：整条成型
            if pend["title"]:
                title_raw = f"{pend['title']}{title_raw}"
            label = pend["label"]
            last = next((x for x in reversed(stream) if x["kind"] == "entry"), None)
            if no is None and marker is None and label not in ACTIVITY_LABELS and last:
                # 无课号、无 ◎ 的缩进子条目：古诗二首下的单篇、习作下的例文
                last.setdefault("parts", []).append({"title": title_raw, "page": page})
                pend.update({"title": None, "no": None, "label": None, "marker": None})
                continue
            pend["no"] = no
            pend["marker"] = marker
            pend["label"] = label
            pend["skim"] = skim or pend["skim"]
            emit(title_raw, page)

    # 单元标题补页码：取它后面最近一条课目的页码（同栏紧邻）
    for i, item in enumerate(stream):
        if item["kind"] == "unit" and item["page"] is None:
            nxt = next((x["page"] for x in stream[i + 1:] if x.get("page")), None)
            item["page"] = nxt if nxt is not None else 10 ** 6

    stream.sort(key=lambda x: (x["page"], x["order"]))
    entries, unit = [], "未分组"
    for item in stream:
        if item["kind"] == "unit":
            unit = item["name"]
            continue
        entries.append({k: v for k, v in item.items() if k != "order"} | {"unit": unit})

    # 目录文本层把「我上学了」排在第二单元之后，页码排序后自会归位
    entries.sort(key=lambda e: e["page"])

    # 页码偏移：印刷页码 -> PDF 索引
    offsets = []
    for pno in range(doc.page_count):
        text = doc[pno].get_text("text")
        if FOOTER_MARK not in text:
            continue
        nums = [int(n) for n in re.findall(r"^\s*(\d{1,3})\s*$", text, re.M)]
        if nums:
            offsets.append(pno - max(nums))
    offset = int(statistics.median(offsets)) if offsets else 0
    if repairs:
        print(f"  目录修补 {len(repairs)} 处：{'；'.join(repairs[:3])}")
    return entries, offset


# ---------------------------------------------------------------- 附录生字表

TABLE_HEAD_RE = re.compile(r"^([识写词])\s*([字语])\s*表$")
GROUP_RE = re.compile(r"^(\d{1,2})\s*(.*)$")
PINYIN_LINE_RE = re.compile(r"^[A-Za-z]{1,7}$")
SECTION_NAMES = ("识字", "汉语拼音", "阅读", "课文")
GARDEN_RE = re.compile(r"^语文园地([一二三四五六七八九十]{1,3})?$")
COPYRIGHT_HINTS = ("义务教育教科", "人民教育出版社", "仅供个人", "ISBN",
                   "定价", "开本", "印张", "版权所有")
CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9}


def cn_number(text: str | None) -> int | None:
    """「四」→4、「十一」→11、「十二」→12。"""
    if not text:
        return None
    if text == "十":
        return 10
    if "十" in text:
        head, _, tail = text.partition("十")
        tens = CN_DIGITS.get(head, 1) if head else 1
        return tens * 10 + (CN_DIGITS.get(tail, 0) if tail else 0)
    return CN_DIGITS.get(text)


def table_cells(page, y_max: float) -> list[list[tuple[str, float]]]:
    """把一页重排成「视觉行 → 单元格」，返回 [[(文本, x0), ...], ...]。

    教材附录表是表格排版，PDF 文本流顺序并不等于视觉顺序：一上第 106 页把左栏顶部的
    「汉语拼音 10–14」整段排到了全页最后，照文本流读就会把它们错挂到「识字」板块。
    所以按坐标先聚行（行内按 x 排序），再按间距切单元格。
    y_max 以上的内容（页脚版权行、印刷页码）直接扔掉。
    """
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for s in line.get("spans", []):
                txt = clean(s["text"]).strip()
                if txt and s["bbox"][3] < y_max:
                    spans.append((s["bbox"][1], s["bbox"][0], s["bbox"][2], txt))
    spans.sort()
    rows, cur, cy = [], [], None
    for y0, x0, x1, txt in spans:
        if cy is None or abs(y0 - cy) <= 7:
            cur.append((x0, x1, txt))
            cy = y0 if cy is None else cy
        else:
            rows.append(cur)
            cur, cy = [(x0, x1, txt)], y0
    if cur:
        rows.append(cur)

    out = []
    for r in rows:
        r.sort(key=lambda t: t[0])
        cells, buf, first, last = [], "", None, None
        for x0, x1, txt in r:
            if last is not None and x0 - last > 6:
                cells.append((buf, first))
                buf, first = "", None
            if first is None:
                first = x0
            buf += txt
            last = x1
        if buf:
            cells.append((buf, first))
        out.append(cells)
    return out


def split_leading_no(cells: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """把「10俭」「1天地人」这类粘连单元格拆成「课号 + 字」。

    表格里课号与第一个字常挨得极近（<6pt），按间距切格会粘在一起，
    不拆就会漏掉整课、字还会串到上一课去。
    """
    out = []
    for text, x0 in cells:
        m = re.match(r"^(\d{1,2})\s*([^\d].*)$", text)
        if m and is_cjk(m.group(2)[0]):
            out.append((m.group(1), x0))
            out.append((m.group(2), x0 + 7))
        else:
            out.append((text, x0))
    return out


def parse_vocab_tables(doc: pymupdf.Document) -> dict:
    """解析书末「识字表 / 写字表 / 词语表」，按板块 + 课号分组。

    这三张表是整册生字的权威清单：识字表=会认字，写字表=会写字（都带注音），
    词语表=课文词语。高年级课后不再逐课列生字条，全靠它们。
    低年级课号按板块重新编号（识字 1–8、汉语拼音 1–14、阅读 1–10），
    所以键是「板块#课号」；三年级以后没有板块标头，键就是「#课号」。
    语文园地的字单独成组，键是「#garden<N>」（N 取「语文园地四」里的四）。

    返回 {表名: {键: {"chars": [...], "py": {字: 编码}}}}。
    """
    tables: dict[str, dict] = {}
    cur_table = None
    section = ""
    garden_ct = 0
    anchors: list[tuple[float, str]] = []   # 跨页保留：园地标签有时印在内容之后/下一页开头

    def pick(x0: float, anchor_list) -> str | None:
        key = None
        for ax, ak in anchor_list:
            if x0 >= ax - 3:
                key = ak
        return key

    for pno in range(int(doc.page_count * 0.55), doc.page_count):
        page = doc[pno]
        raw = page.get_text("text")
        if FOOTER_MARK not in raw and "表" not in raw:
            continue
        rows = table_cells(page, page.rect.height * 0.9)

        # 第一遍：把表名/板块/课号/园地标签认出来，定出每一行的锚点
        row_anchors: list[list[tuple[float, str]]] = []
        keep: list[list[tuple[str, float]]] = []
        for cells in rows:
            joined = re.sub(r"\s", "", "".join(t for t, _ in cells))
            if not joined:
                continue
            if "笔画名称表" in joined or "偏旁名称表" in joined:
                cur_table = None                     # 笔画/偏旁表不是生字表，停止收字
                continue
            m = TABLE_HEAD_RE.match(joined.rstrip("①②③④⑤⑥⑦⑧⑨⑩"))
            if m:                                    # 换表（表名可能在页首也可能在页脚）
                cur_table = f"{m.group(1)}{m.group(2)}表"
                tables.setdefault(cur_table, {})
                section, garden_ct, anchors = "", 0, []
                continue
            if cur_table is None:
                continue
            if any(h in joined for h in COPYRIGHT_HINTS):   # 版权页/版权行
                continue
            if re.search(r"共\s*\d+\s*个(生字|字)", joined):   # 表尾统计行
                continue
            cells = split_leading_no(cells)
            marks = [c for c in cells
                     if re.fullmatch(r"\d{1,2}", c[0])
                     or GARDEN_RE.match(c[0]) or c[0] in SECTION_NAMES]
            if marks:
                anchors = []
                for text, x0 in marks:
                    if text in SECTION_NAMES:
                        section, anchors = text, []
                    elif GARDEN_RE.match(text):
                        n = cn_number(GARDEN_RE.match(text).group(1)) or (garden_ct + 1)
                        garden_ct = max(garden_ct, n)
                        key = f"#garden{n}"
                        tables[cur_table].setdefault(key, {"chars": [], "py": {}})
                        anchors.append((x0, key))
                    else:
                        key = f"{section}#{int(text)}"
                        tables[cur_table].setdefault(key, {"chars": [], "py": {}})
                        anchors.append((x0, key))
            keep.append(cells)
            row_anchors.append(list(anchors))

        # 第二遍：字按本行锚点归组；注音行自己没有课号又排在字行上方，
        # 所以借用「下一行」的锚点，否则会整体错位到上一组。
        for i, cells in enumerate(keep):
            nxt = row_anchors[i + 1] if i + 1 < len(row_anchors) else None
            for text, x0 in cells:
                if text in SECTION_NAMES or GARDEN_RE.match(text) or re.fullmatch(r"\d{1,2}", text):
                    continue
                if all(is_cjk(c) for c in text):
                    slot = tables[cur_table].get(pick(x0, row_anchors[i]) or "")
                    if slot is not None:
                        slot["chars"] += list(text)
                        # 词语表的一个格子就是一个词（「妈妈」「四海为家」），
                        # chars 是拍平的字序、丢了词边界；words 把整词留一份，出「同音字选字」题要用。
                        if cur_table == "词语表" and 2 <= len(text) <= 4:
                            slot.setdefault("words", []).append(text)
                    continue
                if not PINYIN_LINE_RE.match(text):
                    continue
                anchor_list = nxt if (nxt and any(x0 >= ax - 3 for ax, _ in nxt)) else row_anchors[i]
                target = tables[cur_table].get(pick(x0, anchor_list) or "")
                if target is not None:
                    target.setdefault("_py", []).append(text)

    for tab_name, tab in tables.items():
        for slot in tab.values():
            words = slot.pop("words", None)
            seq = slot.pop("_py", [])
            # 注音与字一一对应才采用，长度不符说明这一组漏字或有跨栏，宁可留给字典补音
            slot["py"] = {c: p for c, p in zip(slot["chars"], seq)} if len(seq) == len(slot["chars"]) else {}
            if tab_name == "词语表":
                slot["words"] = words or []
    return tables


SECTION_OF_TYPE = {"literacy": ("识字",), "pinyin": ("汉语拼音",),
                   "reading": ("阅读", "课文"), "activity": ("口语交际", "习作")}


def pick_table_group(table: dict, les_type: str, seq, garden_no=None) -> dict | None:
    """按课的类型挑板块，再按「板块内连续课次」取组。

    课本课次（no）在低年级是分单元重编的，而附录表按板块连续编号，
    所以对齐用的是 section_seq（识字 1–8、汉语拼音 1–14、阅读 1–10）。
    语文园地没有课次，按「语文园地几」取 #garden<N>。
    """
    if not table:
        return None
    if garden_no is not None:
        g = table.get(f"#garden{garden_no}")
        return g if g and g["chars"] else None
    if not isinstance(seq, int):
        return None
    for sec in SECTION_OF_TYPE.get(les_type, ()) + ("",):
        g = table.get(f"{sec}#{seq}") if sec else table.get(f"#{seq}")
        if g and g["chars"]:
            return g
    return None


def attach_vocab_tables(lesson: dict, tables: dict, mapping: dict) -> dict:
    """把附录表里同一课的生字挂到课上（含注音，便于出题）。

    语文园地（识字加油站）的字单独放 garden_* 字段：它们确实是教材要求认的字，
    但不属于课文生字，混进 vocab_table 会让「本册共 N 个生字」和书上印的数字对不上。
    """
    seq, typ = lesson.get("section_seq"), lesson.get("type")
    gno = lesson.get("garden_no") if lesson.get("id_prefix") == "r" else None
    pairs = (("写字表", "write_table"), ("识字表", "vocab_table"))
    for name, field in pairs:
        if gno is not None:
            field = "garden_write" if field == "write_table" else "garden_vocab"
        les = pick_table_group(tables.get(name, {}), typ, seq, gno)
        if not les:
            continue
        lesson[field] = les["chars"]
        py = {c: decode(raw, mapping)[0] for c, raw in les["py"].items()}
        if py:
            lesson[f"{field}_pinyin"] = py
    # 词语表的词（不分园地）：一个词一个格子，这里是原样的词，不是拍平的字。
    if gno is None:
        wt = pick_table_group(tables.get("词语表", {}), typ, seq, None)
        if wt and wt.get("words"):
            lesson["vocab_words"] = wt["words"]
    return lesson


# ---------------------------------------------------------------- 组装

def build_units(entries: list[dict], total_pages: int) -> list[dict]:
    """给每个条目算页码范围，并分配稳定 ID 片段。

    ID 规则：课文 l{n}、语文园地 r{n}、快乐读书吧 b{n}、
    口语交际 o{n}、习作/写话 w{n}、附录 a{n}。
    各自编号互不干扰，避免「语文园地一」被编成第 5 课。
    """
    for e in entries:
        e["title"] = re.sub(r"^[\d\s◎]+", "", e["title"]).strip()
    for i, e in enumerate(entries):
        end = entries[i + 1]["page"] - 1 if i + 1 < len(entries) else e["page"]
        e["page_end"] = max(end, e["page"])

    units: dict[str, dict] = {}
    counters: dict[tuple[str, str], int] = {}
    for e in entries:
        u = units.setdefault(e["unit"], {"name": e["unit"], "lessons": []})
        prefix = "l"
        if e["marker"] == "附录" or e["unit"] == "附录":
            prefix = "a"
        elif e.get("label") in ("口语交际",):
            prefix = "o"
        elif e.get("label") in ("习作", "写话", "综合性学习"):
            prefix = "w"
        elif e["marker"] == "◎":
            prefix = "b" if "读书吧" in e["title"] else "r"
        key = (e["unit"], prefix)
        counters[key] = counters.get(key, 0) + 1
        seq = e["no"] if (e["no"] is not None and prefix == "l") else counters[key]
        u["lessons"].append({**e, "seq": seq, "id_part": f"{prefix}{counters[key]}"})
    return list(units.values())


def lesson_type(unit: str, entry: dict) -> str:
    if unit == "入学教育":
        return "orientation"
    if entry.get("label") in ACTIVITY_LABELS:
        return "activity"
    if "拼音" in unit:
        return "pinyin"
    if "识字" in unit:
        return "literacy"
    if "阅读" in unit:
        return "reading"
    if unit == "附录" or entry.get("marker") == "附录":
        return "appendix"
    if re.match(r"^第[一二三四五六七八九十]+单元$", unit):
        return "reading"          # 三年级以后单元名里不再写「·阅读」
    return "other"


def clean_title(text: str) -> str:
    """课题清洗：去掉课号、略读星号、脚注序号、粘连的「注释」标签与排版空格。"""
    text = re.sub(r"[①②③④⑤⑥⑦⑧⑨⑩]", "", text)
    text = re.sub(r"^[\d\s*＊]+", "", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])[\s]+(?=[\u4e00-\u9fff])", "", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])注释$", "", text)
    return text.strip()


def extract_lesson(doc, entry: dict, unit: str, offset: int, mapping: dict) -> dict:
    blocks, warnings = [], []
    pages = []
    for printed in range(entry["page"], entry["page_end"] + 1):
        pdf_index = printed + offset
        if not (0 <= pdf_index < doc.page_count):
            continue
        data = read_page(doc[pdf_index], pdf_index)
        pages.append((printed, data))

    # 正文字号先全课统计，再回头分类，避免同一册里识字课大字把阈值带偏
    body = body_size_of([ln for _, d in pages for ln in d["lines"]])

    for printed, data in pages:
        for ln in data["lines"]:
            py_cov = pinyin_coverage(ln, data["py"])
            kind = classify(ln, body, py_cov)
            if kind in ("footer", "header", "empty", "lesson_no", "pinyin_annot", "page_number"):
                continue
            block = {"kind": kind, "text": ln["text"], "page": printed,
                     "_x0": ln["x0"], "_x1": ln["x1"]}
            if kind == "title_candidate":
                block["text"] = clean_title(block["text"])
            if kind in ("body", "title", "display", "write_char", "vocab", "pinyin_title", "pinyin_letter"):
                cells, missing = attach_pinyin(ln, data["py"], mapping)
                if kind == "pinyin_letter":
                    # 四线格里是纯拼音（含声调符号），整体解码即可
                    decoded, miss = decode(ln["text"].replace(" ", ""), mapping)
                    block["pinyin"] = decoded
                    if miss:
                        warnings.append(f"第 {printed} 页拼音格存在未登记编码：{''.join(sorted(set(miss)))}")
                    blocks.append(block)
                    continue
                py = [c["pinyin"] for c in cells if c["pinyin"]]
                if py:
                    block["char_pinyin"] = cells
                    block["pinyin"] = " ".join(py) if kind != "pinyin_title" else ""
                if missing:
                    warnings.append(f"第 {printed} 页出现未登记拼音编码：{''.join(sorted(set(missing)))}")
            if kind == "vocab":
                items = [c for c in ln["text"].split() if c]
                # 会认字条里每个字单独排版，文本层可能不带空格，形如「秋气了树叶黄片从来飞」。
                # 只含汉字、无空格、且整体长度 > 1 的，按单字拆分；词语条目（含空格）不动。
                if len(items) == 1 and len(items[0]) > 1 and CJK_ONLY.fullmatch(items[0]):
                    items = list(items[0])
                block["items"] = items
            blocks.append(block)

    # 先定标题，再合并正文：被降级的「嫌疑课题」也要参与段落合并
    # 标题以正文页为准，与目录标题最相似的那一块才算课题；
    # 目录文本层偶尔丢字（「g k h」丢成「g h」），所以用相似度而不是完全相等。
    toc_norm = re.sub(r"\s+", "", clean_title(entry["title"]))
    py_title = next((b for b in blocks
                     if b["kind"] == "pinyin_title" and b["page"] == entry["page"]), None)
    title = entry["title"]
    if py_title is not None:
        title = clean_title(py_title["text"]) or entry["title"]     # 拼音课的课题本身就是拼音
    else:
        best, best_ratio = None, 0.0
        for b in blocks:
            if b["page"] != entry["page"]:
                continue
            cand = re.sub(r"\s+", "", clean_title(b["text"]))
            if not cand or abs(len(cand) - len(toc_norm)) > 4:
                continue
            ratio = difflib.SequenceMatcher(None, cand, toc_norm).ratio()
            if ratio > best_ratio:
                best, best_ratio = b, ratio
        if best is not None and best_ratio >= 0.6:
            best["kind"] = "title"
            best["text"] = clean_title(best["text"])
            title = best["text"]
            if title != entry["title"]:
                warnings.append(f"标题以正文为准：目录「{entry['title']}」/ 正文「{title}」")
    for b in blocks:
        if b["kind"] == "title_candidate":
            b["kind"] = "body" if re.search(r"[。，！？]", b["text"]) else "display"

    # 田字格的描红会把同一个字重复绘制，抽出来是「口口口耳耳耳」这种纯汉字重复串，
    # 统一折叠成单字并归到 write_char，避免污染正文
    for b in blocks:
        if b["kind"] in ("body", "display") and re.fullmatch(r"[\u4e00-\u9fff\s]{2,16}", b["text"]) \
                and re.search(r"(.)\1", b["text"].replace(" ", "")):
            b["kind"] = "write_char"
            b["text"] = re.sub(r"(.)\1+", r"\1", b["text"].replace(" ", ""))
            b.pop("pinyin", None)
            b.pop("char_pinyin", None)

    # 正文按版面折行，需还原段落：上一行顶到右边界且没有句末标点，就并入下一行
    merged: list[dict] = []
    for b in blocks:
        prev = merged[-1] if merged else None
        if (prev and b["kind"] == "body" and prev["kind"] == "body"
                and prev["page"] == b["page"]
                and not re.search(r"[。！？…”』」；]$", prev["text"])
                and prev["_x1"] >= 400
                and abs(prev["_x0"] - b["_x0"]) <= 25):
            prev["text"] += b["text"]
            if prev.get("pinyin") and b.get("pinyin"):
                prev["pinyin"] += " " + b["pinyin"]
            if prev.get("char_pinyin") and b.get("char_pinyin"):
                prev["char_pinyin"] = prev["char_pinyin"] + b["char_pinyin"]
            prev["_x1"] = b["_x1"]
            continue
        merged.append(b)

    # 去重：田字格里同一字常被描红重复绘制（"三"+"三三" 叠在同一格）
    deduped = []
    for b in merged:
        if b["kind"] == "write_char":
            b["text"] = re.sub(r"(.)\1+", r"\1", b["text"])
            if deduped and deduped[-1]["kind"] == "write_char" and deduped[-1]["page"] == b["page"]:
                if b["text"] not in deduped[-1]["text"]:
                    deduped[-1]["text"] += b["text"]
                continue
        deduped.append(b)
    for b in deduped:
        b.pop("_x0", None)
        b.pop("_x1", None)

    lesson_id = f"{entry['_book']}-u{entry['_unit_no']}-{entry['id_part']}"
    return {
        "lesson_id": lesson_id,
        "unit": unit,
        "no": entry.get("no"),          # 课本上的课次；语文园地/习作等为 null
        "seq": entry["seq"],            # 同类条目在单元内的序号，用于排序与显示
        "id_prefix": entry["id_part"][0],
        "title": title,
        "toc_title": entry["title"],
        "type": lesson_type(unit, entry),
        "skimming": bool(entry.get("skim")),
        "parts": entry.get("parts", []),
        "source_pages": {"printed_start": entry["page"], "printed_end": entry["page_end"]},
        "pdf_pages": [entry["page"] + offset, entry["page_end"] + offset],
        "body_size": body,
        "blocks": deduped,
        "warnings": warnings,
    }


# ---------------------------------------------------------------- Markdown

GRADE_CN = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六"}


def render_md(lesson: dict, book: dict) -> str:
    stage = f"{GRADE_CN.get(book['grade'], book['grade'])}年级{'上' if book['semester'] == 'a' else '下'}册"
    lines = [f"# {lesson['title']}", ""]
    tag = "（略读）" if lesson.get("skimming") else ""
    lines.append(f"> `{lesson['lesson_id']}` · {stage} · {lesson['unit']} · "
                 f"课本第 {lesson['source_pages']['printed_start']}–"
                 f"{lesson['source_pages']['printed_end']} 页 · 类型 {lesson['type']}{tag}")
    lines.append("")
    if lesson.get("parts"):
        lines += ["〔本课含〕" + "、".join(p["title"] for p in lesson["parts"]), ""]
    for b in lesson["blocks"]:
        k, t = b["kind"], b["text"]
        if k == "title":
            head = f"**课题**：{t}"
            lines += [head + (f"（{b['pinyin']}）" if b.get("pinyin") else ""), ""]
        elif k == "pinyin_title":
            lines += [f"**课题（拼音）**：{t}", ""]
        elif k == "pinyin_letter":
            lines += [f"拼音格：{b.get('pinyin') or t}", ""]
        elif k in ("body", "display"):
            lines.append(t)
            if b.get("pinyin"):
                lines.append(b["pinyin"])
            lines.append("")
        elif k == "vocab":
            lines += [f"**会认字**：{' '.join(b.get('items', []))}", ""]
        elif k == "prompt":
            lines += [f"*[练习]* {t}", ""]
        elif k == "byline":
            lines += [f"*〔作者/出处〕{t}*", ""]
        elif k == "note":
            lines += [f"<sub>{t}</sub>", ""]
        elif k == "write_char":
            lines.append(f"（田字格写字：{t}）")
        else:
            lines += [t, ""]
    if lesson["warnings"]:
        lines += ["", "**抽取告警**：", *[f"- {w}" for w in lesson["warnings"]]]
    return "\n".join(lines)


# ---------------------------------------------------------------- 主流程

def detect_skimming_star(doc, lesson: dict, offset: int) -> bool:
    """正文首页的课题旁若印着 `*`，这节课就是略读课文。

    目录里不印星号的册次（五下/六上/六下）靠这条兜底：教材把 `*` 排在课题行上，
    但它在文本流里是独立 span，会被当成正文块或在过滤器里丢掉，所以这里回到坐标判定。
    只在原判定为 False 时调用，不会把已有 True 改回去。
    """
    if lesson.get("skimming") or lesson.get("id_prefix") != "l":
        return bool(lesson.get("skimming"))
    pno = lesson["source_pages"]["printed_start"] + offset
    if not (0 <= pno < doc.page_count):
        return False
    page = doc[pno]
    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                t = span["text"].strip()
                if t:
                    spans.append((t, span["bbox"]))
    title_key = re.sub(r"[\s·．]", "", lesson["title"])[:3]
    title_y = None
    for t, (x0, y0, x1, y1) in spans:
        norm = re.sub(r"[\s·．]", "", t)
        if title_key and (norm.startswith(title_key) or title_key.startswith(norm[:2])):
            title_y = (y0 + y1) / 2
            break
    for t, (x0, y0, x1, y1) in spans:
        if "*" not in t and "＊" not in t:
            continue
        y = (y0 + y1) / 2
        if y < page.rect.height * 0.45:       # 星号印在课题行，课题在页面上半部
            return True
        if title_y is not None and abs(y - title_y) <= 40:
            return True
    # 最后兜底：块里已经抓到「3*」这种「课号+星号」
    for b in lesson["blocks"]:
        t = b["text"].strip()
        if t.endswith("*") and len(t) <= 4 and b["page"] == lesson["source_pages"]["printed_start"]:
            return True
    return False


def main() -> None:
    import collections
    import csv
    book_id = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    if book_id == "--all":
        books = [f"chn-g{ga}{ab}" for ga in range(1, 7) for ab in ("a", "b")]
        for b in books:
            sys.argv = [sys.argv[0], b]
            try:
                main()
            except Exception as exc:  # 单册失败不阻断其余册次
                print(f"{b}: 失败 {type(exc).__name__}: {exc}")
        return
    row = next(r for r in csv.DictReader(MANIFEST.open(encoding="utf-8-sig"))
               if r["canonical_id"] == book_id)
    mapping = json.loads(PY_MAP.read_text(encoding="utf-8"))["mapping"]

    pdf = ROOT / row["rel_path"]
    out_dir = DERIVED / "chn" / book_id
    rev_dir = REVIEW / book_id
    # 清掉上一轮产物，避免改名/改结构后残留旧文件造成「看起来对、其实是旧的」
    stale = list((out_dir / "lessons").glob("*.json"))
    if WRITE_REVIEW:
        stale += list(rev_dir.glob("*.md"))
    for f in stale:
        f.unlink()
    (out_dir / "lessons").mkdir(parents=True, exist_ok=True)
    if WRITE_REVIEW:
        rev_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(pdf)
    entries, offset = parse_toc(doc)
    units = build_units(entries, doc.page_count)
    print(f"{book_id}: 目录 {len(entries)} 条，{len(units)} 个单元，页码偏移 {offset:+d}")

    uni_no = {u["name"]: i + 1 for i, u in enumerate(units)}
    lessons = []
    for u in units:
        for e in u["lessons"]:
            e["_book"], e["_unit_no"] = book_id, uni_no[u["name"]]
            lessons.append(extract_lesson(doc, e, u["name"], offset, mapping))

    # 目录没印 `*` 的册次：用正文首页的星号补判略读
    filled = 0
    for les in lessons:
        if not les.get("skimming") and detect_skimming_star(doc, les, offset):
            les["skimming"] = True
            filled += 1
    if filled:
        print(f"  略读补判：正文星号认领 {filled} 课（目录未印 *）")

    # 附录三表：按「板块 + 板块内连续课次」把全册生字挂到各课
    # 课本课次在低年级分单元重编（识字 1–4、识字 1–4…），附录表却是连续编号，
    # 所以这里再给每课算一个 section_seq：同类课文按全书顺序连续计数。
    counters: dict[str, int] = {}
    for les in lessons:
        if les["id_prefix"] != "l":
            les["section_seq"] = None
            continue
        counters[les["type"]] = counters.get(les["type"], 0) + 1
        les["section_seq"] = counters[les["type"]]

    # 语文园地：按全书顺序给编号，再优先用课题里的「语文园地X」，好对上表内 #garden<N>
    gno = 0
    for les in lessons:
        if les["id_prefix"] != "r":
            continue
        gno += 1
        m = re.match(r"^语文园地\s*([一二三四五六七八九十]+)", les["title"])
        les["garden_no"] = cn_number(m.group(1)) if m else gno
    tables = parse_vocab_tables(doc)
    for les in lessons:
        attach_vocab_tables(les, tables, mapping)
    hit_v = sum(1 for l in lessons if l.get("vocab_table"))
    hit_w = sum(1 for l in lessons if l.get("write_table"))
    print(f"  附录表对齐：识字表 {hit_v}/{len(lessons)} 课，写字表 {hit_w}/{len(lessons)} 课")
    (out_dir / "vocab_tables.json").write_text(
        json.dumps(tables, ensure_ascii=False, indent=1), encoding="utf-8")

    meta = {
        "canonical_id": book_id,
        "subject": row["subject"],
        "grade": int(row["grade"]),
        "semester": row["semester"],
        "title": row["title"],
        "edition": row["edition"],
        "source_pdf": row["rel_path"],
        "source_sha256": row["sha256"],
        "page_count": int(row["pages"]),
        "page_offset": offset,
        "extractor": "extract_chinese.py@0.2",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "toc.json").write_text(json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8")

    for les in lessons:
        (out_dir / "lessons" / f"{les['lesson_id']}.json").write_text(
            json.dumps(les, ensure_ascii=False, indent=2), encoding="utf-8")
        if WRITE_REVIEW:
            (rev_dir / f"{les['lesson_id']}.md").write_text(
                render_md(les, meta), encoding="utf-8")

    kinds = collections.Counter(b["kind"] for l in lessons for b in l["blocks"])
    warn = sum(len(l["warnings"]) for l in lessons)
    blocks = sum(len(l["blocks"]) for l in lessons)
    types = collections.Counter(l["type"] for l in lessons)
    print(f"课数目 {len(lessons)}（{dict(types)}），块 {blocks}，告警 {warn}")
    print(f"块类型 {dict(kinds.most_common())}")
    print(f"-> {out_dir.relative_to(ROOT)}" +
          (f" | {rev_dir.relative_to(ROOT)}" if WRITE_REVIEW else ""))


if __name__ == "__main__":
    main()
