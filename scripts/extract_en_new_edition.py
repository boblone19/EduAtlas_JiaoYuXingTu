"""抽湘少版新版（五下・六下）单元的 Let's Learn 词块与 Let's Practise 句型。

背景：这两册正文前没有 Objectives & Tasks 目标表（旧版另外六册都有），
所以不能沿用 extract_english.py 那条「1. xxx」的目标抽取，会抽到 0 条。

改走版面坐标分区：
  1. 取每页的文本 block（pymupdf 已按版面把同一文本框的行聚成一簇）；
  2. 找栏目标题（Let's Learn / Let's Practise …）的 (页, y)，把 block 切成横带；
  3. Learn 带：块内按「同 x0 续行」合并成词块，整块是句子的跳过；
  4. Practise 带：块内去换行拼成一串，再按句切分，只留以 ? 结尾的完整问句。

产物落 data/derived/en/_new_edition/，只是预览，不接进页面。
"""
import io
import json
import re
import sys
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "elementary-school" / "english"
OUT = ROOT / "data" / "derived" / "en" / "_new_edition"

BOOKS = [("五年级下册", "en-g5b"), ("六年级下册", "en-g6b")]
OFFSET = 7  # pdf 页 = 印刷页 + 7（两册一致，pdf 8 是印刷第 1 页）

SEC = re.compile(
    r"^Let[’'`]s\s+(Listen and Say|Learn|Practise|Read|Read More|Have Fun|Write)$",
    re.I,
)
CJK = re.compile(r"[\u4e00-\u9fff]")


def page_blocks(doc, pg):
    out = []
    for b in doc[pg - 1].get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        lines = []
        for ln in b["lines"]:
            t = "".join(s["text"] for s in ln["spans"]).strip()
            if t:
                lines.append({"t": t, "x0": round(ln["bbox"][0], 1),
                              "y0": round(ln["bbox"][1], 1), "y1": round(ln["bbox"][3], 1)})
        if not lines:
            continue
        x0, y0, x1, y1 = b["bbox"]
        out.append({
            "pg": pg, "x0": round(x0, 1), "y0": round(y0, 1),
            "x1": round(x1, 1), "y1": round(y1, 1),
            "lines": lines,
            "plain": re.sub(r"\s+", " ", " ".join(l["t"] for l in lines)).strip(),
        })
    return out


def split_bands(blocks):
    heads = sorted(
        (b["pg"], b["y0"], SEC.match(b["plain"]).group(1))
        for b in blocks if SEC.match(b["plain"])
    )
    bands = {}
    for b in blocks:
        if SEC.match(b["plain"]):
            continue
        cur = None
        for hp, hy, name in heads:
            if (hp, hy) <= (b["pg"], b["y0"]):
                cur = name
            else:
                break
        if cur:
            bands.setdefault(cur, []).append(b)
    return bands


def learn_words(blocks):
    """Learn 带：一块里同 x0 的相邻行是同一个词块的断行。"""
    words = []
    for b in blocks:
        if re.search(r"[.?!]", b["plain"]):
            continue  # 整块是例句，不是词块表
        cur, cx, cy = None, None, None
        for ln in b["lines"]:
            # 断行续写：同 x0 且紧贴上一行（行距 ≤22）；否则是新词块
            if cur and abs(ln["x0"] - cx) <= 10 and 0 <= ln["y0"] - cy <= 22 and len(cur) < 24:
                cur += " " + ln["t"]
            else:
                if cur:
                    words.append(cur)
                cur = ln["t"]
            cx, cy = ln["x0"], ln["y1"]
        if cur:
            words.append(cur)
    out = []
    for w in words:
        w = re.sub(r"\s+", " ", w).strip(" .,")
        if not w or len(w) > 30 or CJK.search(w) or re.fullmatch(r"[\d.%/ ]+", w):
            continue
        if w not in out:
            out.append(w)
    return out


ASK = re.compile(
    r"^(What|Where|When|Who|Whom|Whose|Which|Why|How|Are|Is|Do|Does|Did|"
    r"Can|Could|Will|Would|Shall|Should|May|Might|Have|Has)\b",
    re.I,
)


def ask_questions(blocks, limit=3):
    """横带内：整块拼成串，按句切，只留以疑问词开头、以 ? 结尾的完整问句。"""
    pats = []
    for b in sorted(blocks, key=lambda b: (b["pg"], b["y0"])):
        for seg in re.split(r"(?<=[.!?])\s+", b["plain"]):
            seg = seg.strip()
            if not seg.endswith("?") or not (6 <= len(seg) <= 90):
                continue
            if CJK.search(seg) or not ASK.match(seg):
                continue
            if seg not in pats:
                pats.append(seg)
            if len(pats) >= limit:
                return pats
    return pats


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    grand = {"practise": 0, "learn": 0, "units": 0, "blank": 0}
    for vol, book in BOOKS:
        doc = pymupdf.open(RAW / f"湘少版_义务教育教科书·英语_{vol}.pdf")
        units = json.load(io.open(ROOT / "data" / "derived" / "en" / book / "units.json",
                                  encoding="utf-8"))["units"]
        rows_out = []
        print(f"\n===== {vol}（{len(units)} 单元）=====")
        for u in units:
            ps = u["pages"]["printed_start"] + OFFSET
            pe = u["pages"]["printed_end"] + OFFSET
            blocks = []
            for pg in range(ps, pe + 1):
                blocks += page_blocks(doc, pg)
            bands = split_bands(blocks)
            # 点：优先取 Practise 的操练问句；该单元 Practise 只有替换例句时，
            # 退到 Listen and Say 对话里的功能问句（两者都是教材印的原句）
            pats = ask_questions(bands.get("Practise", []))
            src = "Practise"
            if not pats:
                pats = ask_questions(bands.get("Listen and Say", []))
                src = "Listen"
            if not pats:
                # 该单元整篇是陈述型（六下多见），教材没印问句：
                # 退到 Contents 页印的单元名，标 Title，浮层里写明来源
                pats = [u["name"]]
                src = "Title"
            words = learn_words(bands.get("Learn", []))
            rows_out.append({"no": u["no"], "name": u["name"], "pages": u["pages"],
                             "src": src, "practise": pats, "learn": words})
            grand["practise"] += len(pats)
            grand["learn"] += len(words)
            grand["units"] += 1
            if not pats:
                grand["blank"] += 1
            print(f"  U{u['no']:<2} {u['name'][:32]:34} 句 {len(pats)}({src[:4]}) · 词 {len(words)}")
            for p in pats:
                print(f"        ▸ {p}")
        (OUT / f"{book}.json").write_text(
            json.dumps({"book_id": book, "vol": vol, "units": rows_out},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"\n合计：单元 {grand['units']} · 句型 {grand['practise']} · 词块 {grand['learn']}"
          f" · 无问句单元 {grand['blank']}")
    print("产物：", OUT)


if __name__ == "__main__":
    main()
