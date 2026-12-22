"""抽人教版小学英语 8 册（三上–六下）的单元与功能问句。

人教版没有湘少版那张 Objectives & Tasks 目标表（逐册扫过，0 页命中），
所以「点」的口径与湘少版保持同一条：教材印的问句原文优先，问句取不到就用单元名。

人教版内部两种子版式，目录与正文都要分别处理：
  精通版（三上/三下/四上/四下/五上/六上）：CONTENTS 是「Unit N ⏎ 名称 ⏎ 页码」，
        正文前有单元扉页（Unit N + 名称 + 主题句）。
  PEP 版（五下/六下）：CONTENTS 的标题块与页码块分开排版，需按 y 坐标配对；
        正文没有扉页，单元直接以对话开篇。

离线：pdf 页 = 印刷页 + 5（p7 是印刷第 2 页）。

产物落 data/derived/en/_renjiao/，与 _new_edition/ 一样只是预览。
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
OUT = ROOT / "data" / "derived" / "en" / "_renjiao"

OFFSET = 5
BOOKS = [
    ("三年级上册", "en-rj3a"), ("三年级下册", "en-rj3b"),
    ("四年级上册", "en-rj4a"), ("四年级下册", "en-rj4b"),
    ("五年级上册", "en-rj5a"), ("五年级下册", "en-rj5b"),
    ("六年级上册", "en-rj6a"), ("六年级下册", "en-rj6b"),
]

TALK = re.compile(r"^Let[’'`]s\s+talk\.?$", re.I)
SEC = re.compile(
    r"^Let[’'`]s\s+(talk|learn|spell|try|play|do|sing|chant|check|find out|read)\.?$|"
    r"^(Read and write|Story time|Start to read|Let[’'`]s wrap it up)\.?$",
    re.I,
)
ASK = re.compile(
    r"^(What|Where|When|Who|Whom|Whose|Which|Why|How|Are|Is|Do|Does|Did|"
    r"Can|Could|Will|Would|Shall|Should|May|Might|Have|Has|I’m|I'm)\b",
    re.I,
)
CJK = re.compile(r"[\u4e00-\u9fff]")
UNIT = re.compile(r"^Unit\s*(\d+)$", re.I)


def blocks_of(doc, pg):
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
        out.append({"pg": pg, "x0": round(x0, 1), "y0": round(y0, 1),
                    "x1": round(x1, 1), "y1": round(y1, 1), "lines": lines,
                    "plain": re.sub(r"\s+", " ", " ".join(l["t"] for l in lines)).strip()})
    return out


def find_toc(doc):
    for pg in range(1, min(12, doc.page_count) + 1):
        if re.search(r"\bCONTENTS\b", doc[pg - 1].get_text()):
            return pg
    return None


def parse_toc(doc, pg):
    """返回 [(unit_no, name, printed_page)]，精通式与 PEP 式都试。"""
    bs = blocks_of(doc, pg)
    # 精通式：一块里顺序是 Unit N / 名称 / 页码
    seq = []
    for b in sorted(bs, key=lambda b: (b["x0"], b["y0"])):
        for i, ln in enumerate(b["lines"]):
            seq.append((b["x0"], ln["y0"], ln["t"]))
    seq.sort(key=lambda r: (round(r[0] / 100), r[1]))
    out = []
    i = 0
    flat = [t for _, _, t in seq]
    while i < len(flat) - 2:
        m = UNIT.match(flat[i])
        if m and not re.fullmatch(r"[\d\s]+", flat[i + 1]) and re.fullmatch(r"\d{1,3}", flat[i + 2]):
            name = flat[i + 1]
            if CJK.search(name):
                i += 1
                continue
            out.append((int(m.group(1)), name, int(flat[i + 2])))
            i += 3
        else:
            i += 1
    if len(out) >= 4:
        return out, "flat"
    # PEP 式：标题行「Unit N 名称」与独立页码按 y 配对
    titles, nums = [], []
    for b in bs:
        for ln in b["lines"]:
            t = ln["t"]
            m = re.match(r"^Unit\s*(\d+)\s*(.+)$", t, re.I)
            if m and not CJK.search(m.group(2)):
                titles.append((ln["x0"], ln["y0"], int(m.group(1)), m.group(2).strip()))
            if re.fullmatch(r"\d{1,3}", t):
                nums.append((ln["x0"], ln["y0"], int(t)))
    out = []
    for tx, ty, no, name in sorted(titles, key=lambda r: r[1]):
        cand = [n for n in nums if abs(n[1] - ty) <= 14]
        if cand:
            out.append((no, name, min(cand, key=lambda n: abs(n[0] - tx))[2]))
    return sorted(out), "pep"


def head_of(b):
    """栏目标题只看块内第一行——精通版常把「Let's talk.」和「A」排在同一块。"""
    m = SEC.match(b["lines"][0]["t"])
    return m.group(0).lower().rstrip(".") if m else None


def split_bands(blocks):
    heads = sorted((b["pg"], b["y0"], h) for b in blocks if (h := head_of(b)))
    bands = {}
    for b in blocks:
        if head_of(b):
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


def talk_questions(blocks, limit=3):
    pats = []
    for b in sorted(blocks, key=lambda b: (b["pg"], b["y0"])):
        for seg in re.split(r"(?<=[.!?])\s+", b["plain"]):
            seg = seg.strip()
            if not seg.endswith("?") or not (5 <= len(seg) <= 70):
                continue
            if CJK.search(seg) or not ASK.match(seg):
                continue
            # 句首小写 = 跨行被截断的后半句（真正的句首一定大写），丢掉
            if seg[:1].islower():
                continue
            # 纯回问、无信息的追问
            if re.fullmatch(r"(What|How) about you\?", seg, re.I):
                continue
            if re.search(r"\b(picture|pictures|page|passage|text|chart)\b", seg, re.I):
                continue  # 导入/练习指令，不是功能句
            if seg not in pats:
                pats.append(seg)
            if len(pats) >= limit:
                return pats
    return pats


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = {"units": 0, "talk": 0, "title": 0}
    for vol, book in BOOKS:
        doc = pymupdf.open(RAW / f"人教版_义务教育教科书·英语_{vol}.pdf")
        toc_pg = find_toc(doc)
        units, style = parse_toc(doc, toc_pg)
        if not units:
            print(f"!! {vol} 目录解析失败（p{toc_pg}）")
            continue
        rows = []
        print(f"\n===== {vol}（{style}，{len(units)} 单元，目录 p{toc_pg}）=====")
        for idx, (no, name, pp) in enumerate(units):
            ps = pp + OFFSET
            pe = (units[idx + 1][2] + OFFSET - 1) if idx + 1 < len(units) else min(ps + 8, doc.page_count)
            blocks = []
            for pg in range(ps, pe + 1):
                blocks += blocks_of(doc, pg)
            bands = split_bands(blocks)
            pats = talk_questions(bands.get("let’s talk", []) + bands.get("let's talk", []))
            src = "Let's talk"
            if not pats:
                allq = talk_questions(blocks)
                if allq:
                    pats, src = allq, "单元问句"
            if not pats:
                pats, src = [name], "单元名"
            total["talk" if src != "单元名" else "title"] += len(pats)
            total["units"] += 1
            rows.append({"no": no, "name": name, "printed_start": pp,
                         "pdf_start": ps, "pdf_end": pe, "src": src,
                         "practise": pats, "learn": []})
            print(f"  U{no:<2} {name[:30]:32} p{pp:<3} 句 {len(pats)}({src})")
            for p in pats:
                print(f"        ▸ {p}")
        (OUT / f"{book}.json").write_text(
            json.dumps({"book_id": book, "vol": vol, "style": style, "units": rows},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"\n合计：单元 {total['units']} · 点 {total['talk'] + total['title']}")
    print("产物：", OUT)


if __name__ == "__main__":
    main()
