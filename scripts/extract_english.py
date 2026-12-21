# -*- coding: utf-8 -*-
"""从英语教材 PDF 抽单元、句子、单词。

英语 PDF 有文本层（不是扫图），所以走和语文数学一样的抽路，不需要 OCR。但版式是绘本式的，
文本流的行序不等于阅读序，角色名、页码、栏目标签、歌曲简谱都混在正文里，所以这里只做两件事：

1. **句子**：按行筛——够干净的那一类（≥2 个英文词、不是栏目名、不是页码、不是简谱），
   收进本单元的「课文」清单。不做角色配对：文本层里角色名是单独一行的，硬配会配错，
   与其编一份假的对话，不如老实给一份句子清单。
2. **单词**：从书末 Vocabulary 附录抽（按 `Unit N` 分组，英文行 + 中文行交替），这是全书
   结构最规整的一处，词与释义的对应关系可靠。

单元边界：`Objectives & Tasks of Unit N` 所在页起算，到下一个单元页前。
印刷页 = PDF 页 − 7（PDF 8 是印刷第 1 页）。

输出 data/derived/en/<book>/{meta.json, units.json, units/<unit_id>.json}
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "elementary-school" / "english"
DERIVED = ROOT / "data" / "derived" / "en"

# 册次 → (年级册次, 印刷页偏移)。偏移 = PDF 页号 − 印刷页号
# 文件名带出版社前缀（人教版_ / 湘少版_ …），运行时按 "*英语_<册次>.pdf" 取，不写死前缀
# 五下 / 六下 版式不同（没有单元目标页、没有书末 Vocabulary），暂不支持，见 D-051。
BOOKS = {
    "en-g3a": ("三年级上册", 7),
    "en-g3b": ("三年级下册", 7),
    "en-g4a": ("四年级上册", 7),
    "en-g4b": ("四年级下册", 7),
    "en-g5a": ("五年级上册", 7),
    "en-g6a": ("六年级上册", 7),
}


# 现行派生数据（data/derived/en）是按湘少版建的：8 册各 89 页，Unit 1 Hello! 那套。
# 人教社 2024 修订版（102 页、Unit 1 Greetings）同期在库里但未抽取；改这个值会推翻现有派生数据。
PUBLISHER = "湘少版"


def open_book(volume: str) -> Path:
    """按册次定位 PDF。出版社由 PUBLISHER 决定，不写死整条文件名。"""
    cands = sorted(RAW.glob(f"{PUBLISHER}_*英语_{volume}.pdf")) or \
        sorted(RAW.glob(f"*英语_{volume}.pdf"))
    if not cands:
        raise SystemExit(f"找不到 {PUBLISHER}_*英语_{volume}.pdf（看 raw_material/elementary-school/english）")
    return cands[0]

# 栏目名（版式里是独立一行的小标题，不是课文）
SECTION_WORDS = [
    "Look, Listen and Point", "Look, Listen and Say", "Look, Listen and Learn",
    "Let's Act", "Listen and Tick", "Read and Match", "Read and Act",
    "Let's Chant", "Let's Have Fun", "Let's sing", "Let's Sing",
    "Let's Know More", "Let's Learn", "Let's Play", "Let's Talk",
    "Listen and Number", "Listen and Circle", "Look and Say", "Read and Write",
    "Let's Check", "Let's Practise", "Let's Practice", "Project", "Story Time",
    "Listen, Read and Act", "Look, Listen and Read", "Read and Match",
    "Let's Review", "Let's Sum Up", "Assessment",
]
SECTION_SET = {s.lower().replace("'", "’") for s in SECTION_WORDS}

CTRL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")   # PDF 文本层里的控制符（\x07 会显示成方框）
OBJ = re.compile(r"Objectives\s*&\s*Tasks of Unit\s*(\d+)")
UNIT_LINE = re.compile(r"^Unit\s*(\d+)$")
OBJ_ITEM = re.compile(r"^(\d)\.\s*(.+)$")
CJK = re.compile(r"[\u4e00-\u9fff]")
WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
VOCAB_HEAD = re.compile(r"^\s*Vocabulary\s*$", re.M)
STOP_PAGE = re.compile(r"Let['’]s Know More|^\s*Assessment\b", re.M)


def read_contents(doc) -> list[dict]:
    """从 Contents 页拿单元号、标题、主题。版式是「数字 / 标题 / 主题 / 目标行」竖排。"""
    for i in range(min(8, doc.page_count)):
        text = doc[i].get_text()
        if "Contents" not in text:
            continue
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        out, k = [], 0
        while k < len(lines):
            if re.fullmatch(r"\d{1,2}", lines[k]) and k + 1 < len(lines):
                no = int(lines[k])
                title = lines[k + 1]
                j = k + 2
                # 标题会跨行：三下 U3「What's the weather / like?」、U5「How many kites are / there?」。
                # 续行的特征是小写起头，或以 ? , ; 收尾——主题行不会长这样。
                while j < len(lines) and (lines[j][:1].islower() or lines[j].endswith(("?", ",", ";"))):
                    title = title + " " + lines[j]
                    j += 1
                # 主题也会跨行（四下 U2「School / subjects」、六上 U3「A traditional / festival」），
                # 它后面一定紧跟目标行「1. …」，所以收到第一个目标行 / 下一个单元号为止。
                parts, m = [], j
                while m < len(lines) and len(parts) < 3:
                    if re.match(r"^\d\.", lines[m]) or re.fullmatch(r"\d{1,2}", lines[m]):
                        break
                    if re.match(r"^(Let['’]s Know More|Assessment)", lines[m]):
                        break
                    parts.append(lines[m])
                    m += 1
                theme = " ".join(parts)
                if 1 <= no <= 20 and WORD.search(title) and len(title) <= 40:
                    out.append({"no": no, "title": title, "theme": theme})
                k = m
                continue
            k += 1
        if out:
            return out
    return []


def is_sentence(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 90:
        return False
    if s.lower() in SECTION_SET:
        return False
    if s.lower().replace("'", "’") in SECTION_SET:
        return False
    if re.fullmatch(r"[\d\s.]+", s):                     # 纯页码 / 题号
        return False
    if len(s) <= 2:                                      # 栏目标签 A/B/C
        return False
    if CJK.search(s):                                    # 中文说明
        return False
    words = WORD.findall(s)
    if len(words) < 2:
        return False
    if re.search(r"\s-\s", s):                           # 歌曲被拆成「Hel - lo!」
        return False
    if re.search(r"\b\d+\s+\d+", s):                     # 简谱 3 5
        return False
    # 跨行被截断的半句：「Good morning,」「Follow me! Raise」「for you.」
    if s.endswith((",", ";", "and", "or", "the", "your", "my", "a", "an", "is", "are", "to", "for")):
        return False
    if s[0].islower():
        return False
    # 必须收在句末标点上——跨行被截断的半句（「Cake. Here is a birthday」）都栽在这里
    if not re.search(r"[.!?。！？”\"'’)\]]$", s):
        return False
    return True


def unit_pages(doc) -> dict[int, dict]:
    """定位每个单元从哪页开始。"""
    starts = {}
    for i in range(doc.page_count):
        m = OBJ.search(doc[i].get_text())
        if m:
            starts[int(m.group(1))] = {"pdf_page": i + 1}
    return starts


def split_units(doc, starts: dict[int, dict], offset: int, contents: list[dict]) -> list[dict]:
    """单元首页 → 下一页之前；中间夹的 Know More / Assessment 不算进单元。"""
    meta = {c["no"]: c for c in contents}
    nos = sorted(starts)
    out = []
    for idx, no in enumerate(nos):
        start_pdf = starts[no]["pdf_page"]
        hard_end = (starts[nos[idx + 1]]["pdf_page"] - 1) if idx + 1 < len(nos) else doc.page_count
        end_pdf = hard_end
        for pg in range(start_pdf + 1, hard_end + 1):      # 找紧跟着的专题页／测评页
            if STOP_PAGE.search(doc[pg - 1].get_text()):
                end_pdf = pg - 1
                break
        c = meta.get(no, {})
        out.append({
            "no": no,
            "title": c.get("title", ""),
            "theme": c.get("theme", ""),
            "pdf_start": start_pdf,
            "pdf_end": end_pdf,
            "printed_start": start_pdf - offset,
            "printed_end": end_pdf - offset,
        })
    return out


def read_unit(doc, u: dict, offset: int) -> dict:
    sentences, sections, objectives, seen = [], [], [], set()
    for pg in range(u["pdf_start"], u["pdf_end"] + 1):
        text = doc[pg - 1].get_text()
        printed = pg - offset
        for raw in text.splitlines():
            s = CTRL.sub("", raw).strip()
            if not s:
                continue
            if s.startswith("Objectives"):                 # 目标区标题，不是课文
                continue
            m = OBJ_ITEM.match(s)
            if m:
                # 目标只收单元首页那三条；别页的「1. Write letters.」是栏目里的活动指令
                if pg == u["pdf_start"] and len(objectives) < 5 and m.group(2) not in objectives:
                    objectives.append(m.group(2).strip())
                continue
            if s.lower() in SECTION_SET:
                if s not in sections:
                    sections.append(s)
                continue
            # 目标会跨行：三下 U3「Tell someone what weather you like or / don't like」
            if (pg == u["pdf_start"] and objectives and s[:1].islower()
                    and not objectives[-1].endswith(".") and WORD.search(s) and not CJK.search(s)):
                objectives[-1] = objectives[-1].rstrip() + " " + s
                continue
            if is_sentence(s) and s not in seen:
                seen.add(s)
                sentences.append({"t": s, "p": printed})
    return {
        "no": u["no"],
        "name": u["title"],
        "theme": u.get("theme", ""),
        "pages": {"printed_start": u["printed_start"], "printed_end": u["printed_end"]},
        "objectives": objectives,
        "sections": sections,
        "sentences": sentences,
    }


def read_vocab(doc) -> dict[int, list[dict]]:
    """书末 Vocabulary：`Unit N` 分组，英文行与中文行交替。

    这一页没有「Vocabulary」标题（版式上标题或是在页边，或是图），所以从 `Word List` 那页
    往前回溯：只要该页既有 `Unit N` 又有中文释义，就算词表页。
    """
    word_list = None
    for i in range(doc.page_count):
        t = doc[i].get_text()
        if "Contents" in t:                      # 目录页也会列「Word List」这个附录名，跳过
            continue
        if re.search(r"^\s*Word List\s*$", t, re.M):
            word_list = i
            break
    if word_list is None:
        return {}
    start = None
    for i in range(word_list - 1, -1, -1):
        t = doc[i].get_text()
        if CJK.search(t) and re.search(r"^Unit\s*\d+", t, re.M):
            start = i
        else:
            break
    if start is None:
        return {}
    groups: dict[int, list[dict]] = {}
    cur, pending = None, None
    for pg in range(start, doc.page_count):
        text = doc[pg].get_text()
        if re.search(r"^\s*Word List\s*$", text, re.M):     # 到 Word List 就停，别把附录吃进来
            break
        for raw in text.splitlines():
            s = CTRL.sub("", raw).strip()
            if not s:
                continue
            m = re.match(r"^Unit\s*(\d+)$", s)
            if m:
                cur = int(m.group(1))
                groups.setdefault(cur, [])
                pending = None
                continue
            if cur is None:
                continue
            if re.fullmatch(r"(Vocabulary|Word List|Structures|Phonics|Contents)", s):
                continue                          # 页脚/附录名，别当成词条
            if CJK.search(s):
                if pending:
                    groups[cur].append({"w": pending, "zh": s})
                    pending = None
                elif groups[cur]:
                    # 释义会跨行：`fine / 健康的； / 美好的`、`the / 这个；那个 / （特指）`
                    prev = groups[cur][-1]
                    prev["zh"] = prev["zh"] + s
                continue
            # 英文行：可能带 (pl. xxx) 之类的括注
            if WORD.search(s):
                if pending:                       # 上一个词没有释义（少数残缺），单独收
                    groups[cur].append({"w": pending, "zh": ""})
                pending = s
    if cur is not None and pending:
        groups[cur].append({"w": pending, "zh": ""})
    return groups


def main() -> None:
    for book, (volume, offset) in BOOKS.items():
        doc = pymupdf.open(open_book(volume))
        contents = read_contents(doc)
        starts = unit_pages(doc)
        units = split_units(doc, starts, offset, contents)
        vocab = read_vocab(doc)
        out_dir = DERIVED / book
        (out_dir / "units").mkdir(parents=True, exist_ok=True)

        manifest = []
        for u in units:
            data = read_unit(doc, u, offset)
            uid = f"{book}-u{u['no']}"
            data["unit_id"] = uid
            data["book_id"] = book
            data["words"] = vocab.get(u["no"], [])
            (out_dir / "units" / f"{uid}.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            manifest.append({
                "unit_id": uid, "no": u["no"], "name": u["title"],
                "pages": data["pages"],
                "n_sentences": len(data["sentences"]),
                "n_words": len(data["words"]),
                "objectives": data["objectives"],
            })
            print(f"U{u['no']:<2} {u['title'][:28]:30} 句 {len(data['sentences']):3} · 词 {len(data['words']):3}"
                  f" · 栏目 {len(data['sections'])} · p{u['printed_start']}-{u['printed_end']}")

        (out_dir / "units.json").write_text(
            json.dumps({"book_id": book, "units": manifest}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        (out_dir / "meta.json").write_text(
            json.dumps({
                "book_id": book, "subject": "english",
                "title": f"义务教育教科书·英语 {volume}",
                "pdf_pages": doc.page_count, "printed_offset": offset,
                "units": len(units),
                "sentences": sum(m["n_sentences"] for m in manifest),
                "words": sum(m["n_words"] for m in manifest),
            }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\n{book}: {len(units)} 单元 · {sum(m['n_sentences'] for m in manifest)} 句 · "
              f"{sum(m['n_words'] for m in manifest)} 词")


if __name__ == "__main__":
    main()

