"""给语文节页生成「本课字卡」：一节课要认的汉字 / 要写的汉字 + 读音（点读用）。

**字从哪来（2026-12-26 改口径）**：优先用教材自己的**识字表 / 写字表**
（`data/derived/chn/<book>/vocab_tables.json`），分「会认字」「会写字」两组。
之前的口径是「本课页上出现过的所有汉字」，会把图注（「图傅抱石绘」）、脚注（「本文是民间歌谣，
选作课文时有改动」）、练习说明（「朗读课文」「认识田字格」）的字全收进字卡——一上 1.2 因此
63 张卡，而这一课识字表只有 7 字（一二三四五上下）。现在按识字表来，字卡才和教学口径一致。

**识字表怎么对到节**：`vocab_tables.json` 的组键是册内顺序号（`识字#1`、`写字#3`），
没有课名。所以用**字集反查**：把这组字拿去和每节所有页的文本层比，
取「在上一组匹配到的节之后、命中最高的那一节」。
- 命中率 100% 且唯一 → 直接认；命中 ≥0.85 → 认；低于 0.6 → 判为对不上，字卡不出。
- 顺序约束保证单调递增（识字#N 不会跳到识字#N-1 前面），防止个别字在别课也出现时抢错。
- 对不上的组写进 `unmatched`，闸门脚本 `check_chn_chars.py` 会把它列出来。

**读音**：教材文本层的拼音配对优先（`pages_text.json`，拼音 span 压在汉字正上方、x 区间重合、
音节数 == 字数），取不到的用 `pypinyin` 单字本音补（`"src": "auto"`）。教材标音本来就按语流标，
所以「一」在识字表里仍读本音 yī，这里**不做变调**——识字表口径要的就是本音。

**没有识字表的册/学段**（初中 6 册没有 `vocab_tables.json`）自动退回旧口径：
本节各页文本层的汉字按版面顺序（先 y 后 x）去重，作为单一组 `all`。

产物：`data/derived/chn/<book>/chars.json`
    {"book": "chn-g1a",
     "sections": {"1.2": {"ren": [{"c": "一", "p": "yī", "src": "tl"}, ...],
                          "xie": [{"c": "一", "p": "yī", "src": "tl"}, ...],
                          "match": {"ren": "识字#2", "xie": "识字#2"}}},
     "unmatched": {"ren": ["识字#37"], "xie": []},
     "stat": {...}}

用法：
    python scripts/gen_chn_chars.py chn-g1a
    python scripts/gen_chn_chars.py chn-g1a --report
    python scripts/gen_chn_chars.py --all               # 整个学段的语文册一起跑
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
MAX_CARDS = 60          # 单组最多列这么多（识字表一组最多二十来字，正常够用）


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


def load_vocab(book: str):
    """(识字表组, 写字表组)；没有这份文件（初中）返回 None。"""
    p = DER / book / "vocab_tables.json"
    if not p.exists():
        return None
    j = json.loads(p.read_text(encoding="utf-8"))
    ren, xie = [], []
    for key, g in (j.get("识字表") or {}).items():
        cs = [c for c in (g.get("chars") or []) if is_han(c)]
        if cs:
            ren.append((key, cs))
    for key, g in (j.get("写字表") or {}).items():
        cs = [c for c in (g.get("chars") or []) if is_han(c)]
        if cs:
            xie.append((key, cs))
    if not ren and not xie:
        return None
    return ren, xie


def sec_texts(secs: list, pt: dict) -> dict:
    """节号 → 该节所有页的文本层汉字串（判断识字表字是否出现在这一课）。"""
    pages = (pt or {}).get("pages") or {}
    out = {}
    for s in secs:
        buf = []
        for pno in sec_pages(s):
            pg = pages.get(pno)
            if not pg:
                continue
            for ln in pg.get("lines") or []:
                for r in ln.get("runs") or []:
                    t = (r.get("t") or "").strip()
                    if t and r.get("k") in ("text", "title"):
                        buf.append(t)
        out[s["no"]] = "".join(buf)
    return out


def is_appendix(sec: dict) -> bool:
    """附录里的「识字表 / 写字表」页本身就是全册生字的汇总页。

    它会把识字表的每一组都命中 100%（字全在那儿），所以匹配时必须排除，
    否则第一组就跳到附录、后面的组全被顺序约束废掉。
    """
    no = str(sec.get("no") or "")
    title = nt(sec.get("title") or "")
    chapter = nc(sec.get("chapter") or "")
    return (no.startswith("9") or "字表" in title or "字表" in chapter
            or "附录" in title or "附录" in chapter)


def match_groups(groups: list, secs: list, texts: dict) -> tuple[dict, list]:
    """识字表/写字表的每一组 → 节号。

    `vocab_tables.json` 的组键顺序**不等于**课文顺序（识字表里会出现 `汉语拼音#8` 排在
    `汉语拼音#6` 前面的情况，因为抽取按 PDF 表格版面走），所以不能用「顺序递增」硬约束。
    改用「候选唯一性」贪心：先给候选少、命中率高的组定节，一节只能被一组占用，
    抢不到的写进 missed 交给闸门。
    """
    cand = []
    for key, chars in groups:
        cs = set(chars)
        scored = []
        for s in secs:
            t = set(texts.get(s["no"], ""))
            if not t:
                continue
            sc = len(cs & t) / len(cs)
            if sc >= 0.85:
                scored.append((s["no"], sc))
        scored.sort(key=lambda x: -x[1])
        if scored:
            cand.append((key, scored))
        else:
            cand.append((key, []))
    out, missed, used = {}, [], {}
    order = sorted(cand, key=lambda kv: (len(kv[1]) if kv[1] else 99,
                                         -(kv[1][0][1] if kv[1] else 0)))
    for key, scored in order:
        placed = False
        for no, sc in scored:
            if no in used:
                continue
            out[key] = (no, round(sc, 3))
            used[no] = key
            placed = True
            break
        if not placed:
            missed.append(key)
    return out, missed


def card_rows(chars: list, pair: dict) -> list:
    rows = []
    for ch in chars[:MAX_CARDS]:
        if ch in pair:
            rows.append({"c": ch, "p": pair[ch], "src": "tl"})
        else:
            py = auto_py(ch)
            if py:
                rows.append({"c": ch, "p": py, "src": "auto"})
    return rows


def legacy_rows(sec: dict, lesson: dict | None, pt: dict) -> list:
    """旧口径兜底（初中没有识字表）：本节各页文本按版面顺序取汉字去重。"""
    seq = []
    if lesson:
        for b in lesson.get("blocks") or []:
            if (b.get("kind") or "") not in BODY_KINDS:
                continue
            for ch in b.get("text") or "":
                if is_han(ch) and ch not in seq:
                    seq.append(ch)
    if not seq:
        runs = []
        pages = (pt or {}).get("pages") or {}
        for pno in sec_pages(sec):
            pg = pages.get(pno)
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
    return seq


def build(book: str) -> dict:
    src = SEC / f"{book}.json"
    if not src.exists():
        sys.exit(f"缺内容层：{src}")
    tp = DER / book / "pages_text.json"
    pt = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else {"pages": {}}
    secs = json.loads(src.read_text(encoding="utf-8"))["sections"]
    lessons = load_lessons(book)
    vocab = load_vocab(book)
    texts = sec_texts(secs, pt)

    out, stat = {}, {"secs": 0, "ren": 0, "xie": 0, "from_tl": 0, "from_auto": 0,
                     "matched_ren": 0, "matched_xie": 0, "mode": "vocab" if vocab else "legacy"}
    unmatched = {"ren": [], "xie": []}

    # ① 拼音配对表（按节）
    pair_by_sec = {}
    for sec in secs:
        pair, pages = {}, (pt.get("pages") or {})
        for pno in sec_pages(sec):
            pg = pages.get(pno)
            if not pg:
                continue
            for ch, py in pair_page(pg):
                pair.setdefault(ch, py)
        pair_by_sec[sec["no"]] = pair

    if vocab:
        ren_groups, xie_groups = vocab
        # 附录里的字表汇总页要排除（它会把每组都命中 100%，见 is_appendix）
        msecs = [s for s in secs if not is_appendix(s)]
        ren_map, ren_miss = match_groups(ren_groups, msecs, texts)
        # 写字表的组号**与识字表不同课**（写字表只有 25 组，编号是「第几个写字任务」，
        # 一上「识字#5 云雨虫山水」在识字表#5（对韵歌）里根本不存在），所以必须独立按字集反查。
        # 同一节课可以既有识字组又有写字组，因此不排除已被识字组占用的节。
        xie_map, xie_miss = match_groups(xie_groups, msecs, texts)
        unmatched = {"ren": ren_miss, "xie": xie_miss}
        stat["matched_ren"] = len(ren_map)
        stat["matched_xie"] = len(xie_map)
        ren_by_sec = {no: key for key, (no, _sc) in ren_map.items()}
        xie_by_sec = {no: key for key, (no, _sc) in xie_map.items()}
        chars_of = dict(ren_groups), dict(xie_groups)
        for sec in secs:
            no = sec["no"]
            pair = pair_by_sec[no]
            rec = {"match": {}}
            rk, xk = ren_by_sec.get(no), xie_by_sec.get(no)
            if rk:
                rec["ren"] = card_rows(chars_of[0][rk], pair)
                rec["match"]["ren"] = rk
            if xk:
                rec["xie"] = card_rows(chars_of[1][xk], pair)
                rec["match"]["xie"] = xk
            ren_n, xie_n = len(rec.get("ren") or []), len(rec.get("xie") or [])
            if ren_n or xie_n:
                out[no] = rec
                stat["secs"] += 1
                stat["ren"] += ren_n
                stat["xie"] += xie_n
                stat["from_tl"] += sum(1 for r in (rec.get("ren") or []) + (rec.get("xie") or []) if r["src"] == "tl")
                stat["from_auto"] += sum(1 for r in (rec.get("ren") or []) + (rec.get("xie") or []) if r["src"] == "auto")
    else:
        for sec in secs:
            pair = pair_by_sec[sec["no"]]
            seq = legacy_rows(sec, lessons.get((nc(sec.get("chapter") or ""), nt(sec.get("title") or ""))), pt)
            rows = card_rows(seq, pair)
            if rows:
                out[sec["no"]] = {"all": rows, "match": {}}
                stat["secs"] += 1
                stat["ren"] += len(rows)
                stat["from_tl"] += sum(1 for r in rows if r["src"] == "tl")
                stat["from_auto"] += sum(1 for r in rows if r["src"] == "auto")
    return {"book": book, "sections": out, "unmatched": unmatched, "stat": stat}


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
        if st["mode"] == "vocab":
            print(f"{b}: {st['secs']} 节有字卡（会认 {st['ren']} 字 / 会写 {st['xie']} 字；"
                  f"教材标音 {st['from_tl']} · 自动补音 {st['from_auto']}）"
                  f"｜识字表对上 {st['matched_ren']} 组、写字表对上 {st['matched_xie']} 组")
            miss = data["unmatched"]
            if miss["ren"] or miss["xie"]:
                print(f"   未对上：识字 {' '.join(miss['ren']) or '无'}｜写字 {' '.join(miss['xie']) or '无'}")
        else:
            print(f"{b}: {st['secs']} 节有字卡（旧口径：整页取字 {st['ren']} 字；"
                  f"教材标音 {st['from_tl']} · 自动补音 {st['from_auto']}）")
        if a.report:
            for no in list(data["sections"])[:2]:
                rec = data["sections"][no]
                for g, name in (("ren", "认"), ("xie", "写"), ("all", "全")):
                    rows = rec.get(g) or []
                    if rows:
                        print(f"   {no} {name}: " + " ".join(f"{r['c']}({r['p']})" for r in rows[:16]))
            continue
        out = DER / b / "chars.json"
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print("  写出", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
