"""给语文节页生成「本课字卡」：一节课要认的汉字 + 读音（点读用）。

读音有两个来源，优先级从高到低：

1. **文本层配对**（`pages_text.json`）：PDF 里拼音 span 就压在汉字 span 正上方、x 区间基本重合，
   配对出来的就是教材自己标的读音（含多音字的教材取舍）。音节数与字数对不上、或 x 不重叠时不猜。
2. **`pypinyin` 兜底**：一上第 2–17 页（第一个识字单元）的拼音在 PDF 里是矢量/描画，文本层取不到
   （那一册 109 页里只有 89 页有拼音 run，且从第 20 页才开始）。教材本来标了音，我们只能按常用音补，
   这一点在数据里留着（`"src": "auto"`）——哪天换了源 PDF，配对一到位就会自动改回 `"tl"`。

字从哪来：`data/derived/chn/<book>/lessons/*.json` 的 `title` + `body` 块（课文题目与正文），
按出现顺序去重。课与节的对应仍按「（章，标题）」匹配（lesson 的 `no` 全是 null），
章名去掉「·识字」后缀、标题去掉空格。练习说明里的字也会进来——它们确实是这一课页上的字，
字卡标的是「本课页上的字」，不硬凑生字表的严格口径。

产物：`data/derived/chn/<book>/chars.json`
    {"book": "...", "sections": {"1.2": [{"c": "一", "p": "yī", "src": "tl"}, ...]}}

用法：
    python scripts/gen_chn_chars.py chn-g1a
    python scripts/gen_chn_chars.py chn-g1a --report
    python scripts/gen_chn_chars.py chn-g1a --all        # 整个学段的语文册一起跑
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pypinyin import Style, pinyin

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"

BODY_KINDS = ("title", "body", "poem")


def is_han(ch: str) -> bool:
    return len(ch) == 1 and "\u4e00" <= ch <= "\u9fff"


def nc(s: str) -> str:
    """章名归一：'第一单元·识字' → '第一单元'（与 lessons 的 unit 同口径）。"""
    return re.split(r"[·\s]", (s or "").strip())[0]


def nt(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def auto_py(ch: str) -> str:
    try:
        r = pinyin(ch, style=Style.TONE, heteronym=False)
        return r[0][0] if r and r[0] else ""
    except Exception:
        return ""


def overlap(a: dict, b: dict, pad: float = 0.012) -> bool:
    return a["x"] - pad <= b["x"] + b["w"] and b["x"] - pad <= a["x"] + a["w"]


def pair_page(pg: dict) -> list[tuple[str, str]]:
    """一页里把拼音配到它正下方的汉字上。

    拼音和汉字在 PDF 里是**两行**（拼音自己的 line，y 比汉字小半个字高），
    所以不能只在「同一行」里配——那永远配不到（一下 115 页有拼音，同行配法一个都出不来）。
    判据：x 区间相交 + 汉字 y 在拼音 y 下方 0.055 个页高以内 + 音节数 == 汉字数。
    """
    chars = [r for ln in pg["lines"] for r in ln["runs"]
             if r["k"] in ("text", "title") and is_han(r["t"].strip())]
    pys = [r for ln in pg["lines"] for r in ln["runs"]
           if r["k"] == "pinyin" and (r.get("p") or "").strip()]
    out = []
    for r in pys:
        syl = [s for s in (r["p"] or "").split() if s]
        cands = [c for c in chars if overlap(r, c) and 0 <= c["y"] - r["y"] <= 0.055]
        cands.sort(key=lambda c: c["x"])
        if not syl or len(syl) != len(cands):
            continue
        for s, c in zip(syl, cands):
            out.append((c["t"].strip(), s))
    return out


def sec_pages(sec: dict) -> list[str]:
    """本节包含哪些印刷页（取整页图的 alt「教材第 N 页」，与文本层同一口径）。"""
    out = []
    for b in sec.get("blocks") or []:
        if b.get("kind") != "fig":
            continue
        m = re.search(r"第\s*(\d+)\s*页", (b.get("alt") or "") + " " + (b.get("cap") or ""))
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def load_lessons(book: str) -> dict:
    d = DER / book / "lessons"
    out = {}
    if not d.is_dir():
        return out
    for p in sorted(d.glob("*.json")):
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        out[(nc(j.get("unit") or ""), nt(j.get("title") or ""))] = j
    return out


def build(book: str) -> dict:
    src = SEC / f"{book}.json"
    if not src.exists():
        sys.exit(f"缺内容层：{src}")
    tp = DER / book / "pages_text.json"
    pt = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else {"pages": {}}
    secs = json.loads(src.read_text(encoding="utf-8"))["sections"]
    lessons = load_lessons(book)

    out, stat = {}, {"secs": 0, "from_tl": 0, "from_auto": 0}
    for sec in secs:
        # ① 文本层配对（按本节各页）
        pair = {}
        for pno in sec_pages(sec):
            pg = (pt.get("pages") or {}).get(pno)
            if not pg:
                continue
            for ch, py in pair_page(pg):
                pair.setdefault(ch, py)
        # ② 本课正文的汉字序列
        j = lessons.get((nc(sec.get("chapter") or ""), nt(sec.get("title") or "")))
        seq = []
        if j:
            for b in j.get("blocks") or []:
                if (b.get("kind") or "") not in BODY_KINDS:
                    continue
                for ch in b.get("text") or "":
                    if is_han(ch) and ch not in seq:
                        seq.append(ch)
        if not seq:
            # 初中册没有 lessons 目录：直接从本节页文本层取汉字，按版面顺序（先 y 后 x）
            runs = []
            for pno in sec_pages(sec):
                pg = (pt.get("pages") or {}).get(pno)
                if not pg:
                    continue
                for ln in pg.get("lines") or []:
                    for r in ln.get("runs") or []:
                        if r.get("k") not in ("text", "title"):
                            continue
                        t = (r.get("t") or "").strip()
                        if t:
                            runs.append((round(float(r.get("y") or 0), 4),
                                         round(float(r.get("x") or 0), 4), t))
            runs.sort()
            for _y, _x, t in runs:
                for ch in t:
                    if is_han(ch) and ch not in seq:
                        seq.append(ch)
        rows = []
        for ch in seq:
            if ch in pair:
                rows.append({"c": ch, "p": pair[ch], "src": "tl"})
                stat["from_tl"] += 1
            else:
                py = auto_py(ch)
                if py:
                    rows.append({"c": ch, "p": py, "src": "auto"})
                    stat["from_auto"] += 1
        if rows:
            out[sec["no"]] = rows[:80]
            stat["secs"] += 1
    return {"book": book, "sections": out, "stat": stat}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("book", nargs="?", default="")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--all", action="store_true", help="整个学段的语文册一起跑（chn-*）")
    a = ap.parse_args()
    books = ([p.name for p in DER.glob("chn-*") if p.is_dir() and (SEC / f"{p.name}.json").exists()]
             if a.all else [a.book])
    if not books or books == [""]:
        sys.exit("给一册书号，或 --all")
    for b in books:
        data = build(b)
        st = data["stat"]
        print(f"{b}: {st['secs']} 节有字卡（教材标音 {st['from_tl']} 字 · 自动补音 {st['from_auto']} 字）")
        if a.report:
            for no in list(data["sections"])[:2]:
                print(f"   {no}: " + " ".join(f"{r['c']}({r['p']})" for r in data["sections"][no][:14]))
            continue
        out = DER / b / "chars.json"
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print("  写出", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
