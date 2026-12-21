"""抽取「版式不同」的两册英语（五下、六下）：只有课文句子，没有单元目标页和带中文的词表。

这两册的正文是多栏并排 + 对话框拆行，不能像另 6 册那样按文本流顺序切句，
必须按 span 坐标聚类：同一左边界（x0 相差 ≤4px）的连续行属于同一个对话框/同一栏，
组内按 y 排序后再按句末标点切句。见 docs/DECISIONS.md D-054。
"""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material" / "elementary-school" / "english"
OUT = ROOT / "data" / "derived" / "en"

# 出版社前缀（人教版_ / 湘少版_ …）不写死，第二列是目录里的册次
BOOKS = [("五年级下册", "en-g5b", "五年级下册"),
         ("六年级下册", "en-g6b", "六年级下册")]

OFFSET = 7          # 印刷页 = PDF 页 − 7
CJK = re.compile(r"[\u4e00-\u9fff]")
END = re.compile(r"[.?!]['\"”’]?$")
ABBR = re.compile(r"\b(Mr|Mrs|Ms|Miss|Dr|No|St|vs)\.$")
BARS = ["Let's Listen and Say", "Let's Learn", "Let's Practise", "Let's Read",
        "Let's Write", "Let's Have Fun", "Let's Know More", "Let's Read More",
        "Let's Sing", "Let's Act", "Let's Play", "Let's Do", "Let's Draw",
        "Let's Talk", "Let's Watch"]
STOP = re.compile(r"(Let.s Know More|Let.s Read More|^\s*Assessment|Word List|Structures)")
BAR_RE = re.compile(r"^Let.s\s+[A-Z][a-z]+( and [A-Z][a-z]+)?")


def norm(t: str) -> str:
    return t.replace("’", "'").replace("‘", "'")


def spans(page):
    """每个 span 一条：(x0, y, text)。用 span 不用 line——练习页里一行常并排两组文字。"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = re.sub(r"\s+", " ", s["text"]).strip()
                if t:
                    out.append((round(s["bbox"][0]), round(s["bbox"][1]), t))
    return out


def clusters(rows, tol=4):
    rows = sorted(rows, key=lambda r: (r[0], r[1]))
    gs = []
    for x0, y, t in rows:
        if gs and abs(x0 - gs[-1][0]) <= tol:
            gs[-1][1].append((y, t))
        else:
            gs.append([x0, [(y, t)]])
    for g in gs:
        g[1].sort()
    return [g[1] for g in gs]


def flush(buf: str):
    """把缓冲切成完整句，返回 (完整句, 没说完的尾巴)。尾巴必须留下，否则下一行会缺主语。"""
    done, cur = [], ""
    for tok in buf.split(" "):
        cur = (cur + " " + tok).strip() if cur else tok
        if END.search(tok) and not ABBR.search(tok):
            done.append(cur)
            cur = ""
    return done, cur


def ok(s: str) -> bool:
    if not re.match(r"^[A-Z\"“']", s):          # 教材句子首字母必大写；碎片多是 in the sun. 这种
        return False
    if s.endswith("..."):
        return False
    if re.search(r"\s\d+\.?$", s):              # 尾巴粘了题号
        return False
    return 4 <= len(s.split()) <= 20


def read_page(page, cut=None):
    ls = spans(page)
    if cut is not None:
        ls = [r for r in ls if r[1] >= cut]
    got = []
    for g in clusters(ls):
        buf = ""
        for _, t in g:
            nt = norm(t)
            if re.fullmatch(r"[\d\s.,;:()\-]+", t) or CJK.search(t):
                continue
            if nt in BARS or any(nt == b for b in BARS):
                continue
            buf = (buf + " " + t).strip() if buf else t
            done, buf = flush(buf)
            got += [s for s in done if ok(s)]
    return got


def sections_of(page):
    out = []
    for x, y, t in spans(page):
        if BAR_RE.match(norm(t)):
            s = norm(t)
            if s not in out:
                out.append(s)
    return out


def contents(doc):
    """Contents 跨两页，格式是「Unit N / 标题 / 页码」或「Unit N / 标题」同行。"""
    rows = []
    for p in (5, 6):
        for ln in doc[p].get_text().replace("\t", " ").splitlines():
            s = re.sub(r"\s+", " ", ln).strip()
            if s:
                rows.append(s)
    units, i = [], 0
    while i < len(rows):
        m = re.match(r"^Unit\s*(\d+)\s*(.*)$", rows[i])
        if m:
            n, rest = int(m.group(1)), m.group(2).strip()
            title, pg, j = rest, None, i + 1
            while j < len(rows) and j < i + 5:
                s = rows[j]
                if re.fullmatch(r"\d+", s):
                    pg = int(s)
                    break
                if re.match(r"^Unit\s*\d+", s) or norm(s) in BARS or STOP.search(s):
                    break
                title = (title + " " + s).strip()
                j += 1
            if pg:
                units.append((n, re.sub(r"\s*\.$", "", title).strip(), pg))
                i = j
        i += 1
    return units


def extract(fn: str, book_id: str, name: str):
    # 与 extract_english.py 一致：现行派生数据基于湘少版（89 页那套）
    cands = sorted(RAW.glob(f"湘少版_*英语_{fn}.pdf")) or sorted(RAW.glob(f"*英语_{fn}.pdf"))
    if not cands:
        raise SystemExit(f"找不到 湘少版_*英语_{fn}.pdf（看 raw_material/elementary-school/english）")
    doc = pymupdf.open(cands[0])
    us = contents(doc)
    if not us:
        raise SystemExit(f"{book_id}: Contents 解析不出单元")

    data = []
    for k, (n, title, pg) in enumerate(us):
        start = pg + OFFSET
        end = doc.page_count + 1
        for p1 in range(start + 1, doc.page_count + 1):     # 下一单元之前，遇附录即停
            if STOP.search(doc[p1 - 1].get_text()):
                end = p1
                break
        if k + 1 < len(us):
            end = min(end, us[k + 1][2] + OFFSET)

        uid = f"{book_id}-u{n}"
        sents, secs, seen = [], [], set()
        for p1 in range(start, end):
            page = doc[p1 - 1]
            cut = None
            if p1 == start:                                 # 单元首页：第一个栏目名之上是标题区
                bar = [y for x, y, t in spans(page) if norm(t) in BARS]
                cut = min(bar) if bar else None
            for s in read_page(page, cut):
                key = (s, p1)                               # 同一句在同一页抽出两遍（气泡文字有描边副本）
                if key in seen:
                    continue
                seen.add(key)
                sents.append({"t": s, "p": p1 - OFFSET})
            for s in sections_of(page):
                if s not in secs:
                    secs.append(s)

        if not sents:
            continue
        data.append({
            "no": n,
            "name": title,
            "theme": "",                                    # 这套书没有主题行
            "pages": {"printed_start": pg,
                      "printed_end": max(s["p"] for s in sents)},
            "objectives": [],                               # 没有单元目标页
            "sections": secs,
            "sentences": sents,
            "unit_id": uid,
            "book_id": book_id,
            "words": [],                                    # 书末 Word List 只有英文，无中文释义
            "n_sentences": len(sents),
        })

    return doc.page_count, data


def write(book_id: str, name: str, pages: int, data: list):
    d = OUT / book_id
    (d / "units").mkdir(parents=True, exist_ok=True)
    for u in data:
        tmp = {k: v for k, v in u.items() if k != "n_sentences"}
        (d / "units" / f"{u['unit_id']}.json").write_text(
            json.dumps(tmp, ensure_ascii=False, indent=1), encoding="utf-8")
    units = [{"unit_id": u["unit_id"], "no": u["no"], "name": u["name"],
              "pages": u["pages"], "n_sentences": u["n_sentences"], "n_words": 0,
              "objectives": [], "theme": "", "sections": u["sections"]} for u in data]
    (d / "units.json").write_text(
        json.dumps({"book_id": book_id, "units": units}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    meta = {"book_id": book_id, "subject": "english",
            "title": f"义务教育教科书·英语 {name}", "pdf_pages": pages,
            "printed_offset": OFFSET, "units": len(data),
            "sentences": sum(u["n_sentences"] for u in data), "words": 0,
            "note": "这套版式没有单元目标页，也没有带中文释义的词表；只抽课文句子"}
    (d / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


if __name__ == "__main__":
    for fn, bid, name in BOOKS:
        pages, data = extract(fn, bid, name)
        m = write(bid, name, pages, data)
        print(f"{bid}: {m['units']} 单元 · {m['sentences']} 句 · {m['pdf_pages']} 页")
        for u in data:
            print(f"   U{u['no']:2d} {u['n_sentences']:3d} 句  {u['name']}")
