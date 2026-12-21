"""英语 8 册的「话题」这一层。

为什么要单独抽：英语的单元结构跟数学不一样——数学一个单元里装几条知识点，
英语一个单元就是一个话题（Teachers / Pets / Shopping）。做英语的概念地图，
纵轴该是话题，横轴是册次，一个单元一个点。

话题从哪来：
- 6 册（三年级上、三年级下、四年级上、四年级下、五年级上、六年级上）的目录页有 `Themes/Topics` 栏，直接抽。
  目录版式是「单元号 / 标题（可能折行）/ 话题（可能折行）/ 1. 目标 ...」，
  标题用 units.json 里已知的单元名去对齐，剩下的就是话题。
- 五年级下、六年级下 这两册是另一套版式，目录只有单元号和标题，没有话题栏，也没有目标页。
  （meta.json 里当初就记着：「这套版式没有单元目标页，也没有带中文释义的词表」。）
  这 21 个单元的话题由 MANUAL 人工给，按单元标题定，与教材同类话题用同一套词。

输出：data/derived/en/<book>/themes.json
  {book_id, source: "contents"|"manual"|"mixed", units: {"1": "Greetings", ...}}
不写回 units.json：那是 extract_english.py 的产物，重跑会覆盖。

验证：python scripts/extract_en_themes.py
"""
import json
import re
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "data" / "derived" / "en"
PDF_DIR = ROOT / "raw_material" / "elementary-school" / "english"

CN = {"3": "三", "4": "四", "5": "五", "6": "六"}
SEM = {"a": "上", "b": "下"}

AUTO_BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g6a"]

# 五年级下、六年级下 目录没有话题栏，按单元标题人工定。
# 用词尽量与教材自己那 60 个话题同一套（Body / Greetings / Places / Festivals ...），
# 好在图上和前面几册连得上。
MANUAL = {
    "en-g5b": {
        "1": "Future plans",          # We're going to read stories
        "2": "Doing research",        # We're going to do some research
        "3": "Making things",         # Let's make a kite
        "4": "Rules",                 # Don't talk here
        "5": "Birthdays and dates",   # When's your birthday?
        "6": "Cards and wishes",      # I'll make a beautiful card
        "7": "Places near school",    # There's a post office near my school
        "8": "Asking the way",        # Can you show me the way to the Xinhua Hotel?
        "9": "Describing people",     # He's kind to children
        "10": "Where you were",       # Where were you yesterday?
        "11": "Order and ranking",    # Who was first?
        "12": "Where you went",       # Where did you go?
    },
    "en-g6b": {
        "1": "Family outings",            # A family outing
        "2": "Stories",                   # Some stories are more interesting
        "3": "Taking care of yourself",   # We should learn to take care of ourselves
        "4": "The environment",           # Planting trees is good for us
        "5": "The Earth and space",       # Our Earth looks like this in space
        "6": "Wishes",                    # Anne wanted to dance
        "7": "Feelings",                  # I'm not afraid!
        "8": "Festivals",                 # International Children's Day
        "9": "Places in the world",       # Look at these beautiful places in the world
    },
}


# 教材自己写的话题名不统一：同一个「节日」在 四年级下有「A traditional festival」、
# 在 六年级下有「Festivals」。不归并，图上就会散成两条互不相干的线，
# 看不出「六年里节日讲了六次」——而那正是这张图要说的事。
#
# 归并只做一件事：**同一件事的不同说法**。不做上位归并——
# Fruit（水果）和 Food（食物）不并，Body（身体部位）和 Self-care（卫生习惯）不并。
ALIAS = {
    "A traditional festival": "Festivals",
    "Children’s Day": "Festivals",
    "School rules": "Rules",
    "Signs and rules": "Rules",
    "Taking care of yourself": "Self-care",
    "Healthy lifestyles": "Healthy diet",
    "Green life": "The environment",
    "Birthdays and dates": "Birthdays",
    "Future plans": "Plans",
    "Daily plan": "Daily life",
    "People": "Jobs",                     # 四年级下 u5「She helps students」讲的就是职业
    "Teamwork": "Helping each other",
    "Working together": "Helping each other",
    "Teachers": "Describing people",       # 五年级上 u1 是「描述老师长什么样」
    "Fruit and vegetables": "Food",
    "Places where we live": "Places",
    "Cities in China": "Places",
    "Places in the world": "Places",
    "Places near school": "Places",       # 五年级下「邮局在我学校附近」，同一条「地方」线
    "Age": "Numbers",                     # 三年级上「How old are you?」同时数 1–10，接 三年级下 的 13–20
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("’", "'").replace("‘", "'")).strip().lower()


def contents_pages(doc) -> list[int]:
    out = []
    for i in range(min(10, doc.page_count)):
        t = doc[i].get_text()
        if "Objectives & Tasks" in t or "Themes/" in t:
            out.append(i)
    return out


def parse_contents(doc, names: dict[int, str]) -> dict[str, str]:
    lines = []
    for i in contents_pages(doc):
        lines += [l.strip() for l in doc[i].get_text().splitlines() if l.strip()]
    res, last_no, i = {}, None, 0
    while i < len(lines):
        s = lines[i]
        if re.fullmatch(r"\d{1,2}", s) and (last_no is None or int(s) == last_no + 1):
            no = int(s)
            buf, j = [], i + 1
            hit = None
            while j < len(lines) and j < i + 5:
                buf.append(lines[j])
                if norm(" ".join(buf)) == norm(names.get(no, "\x00")):
                    hit = j
                    break
                j += 1
            if hit is None:
                i += 1
                continue
            them, k = [], hit + 1
            while k < len(lines) and k < hit + 3:
                if re.match(r"^\d\.", lines[k]):
                    break
                them.append(lines[k])
                k += 1
            res[str(no)] = " ".join(them).strip()
            last_no, i = no, k
            continue
        i += 1
    return res


def pdf_of(book_id: str) -> Path:
    tag = book_id.replace("en-g", "")
    key = "%s年级%s册" % (CN[tag[0]], SEM[tag[1]])
    # 同册次有人教社与湘少版两本，派生数据按湘少版建（与 extract_english.py 一致）
    cands = [p for p in PDF_DIR.glob(f"湘少版_*{key}.pdf")] or \
            [p for p in PDF_DIR.glob("*.pdf") if key in p.name]
    if not cands:
        raise SystemExit("%s: 找不到 %s 的 PDF" % (book_id, key))
    return sorted(cands)[0]


def main() -> None:
    total = ok = 0
    for book in sorted(EN.iterdir()):
        if not book.is_dir():
            continue
        bid = book.name
        units = json.load(open(book / "units.json", encoding="utf-8"))["units"]
        names = {u["no"]: u["name"] for u in units}
        total += len(units)

        if bid in MANUAL:
            got, source = dict(MANUAL[bid]), "manual"
        else:
            doc = fitz.open(pdf_of(bid))
            got, source = parse_contents(doc, names), "contents"
            if len(got) != len(names):
                source = "mixed"
        n_ok = sum(1 for k in names if got.get(str(k)))
        ok += n_ok
        raw = {str(k): got.get(str(k), "") for k in sorted(names)}
        canon = {k: ALIAS.get(v, v) for k, v in raw.items()}
        json.dump({"book_id": bid, "source": source, "units": canon, "raw": raw},
                  open(book / "themes.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("%s  %-7s %2d/%2d 个单元有话题" % (bid, source, n_ok, len(names)))
        for k in sorted(names):
            t = got.get(str(k), "")
            if not t:
                print("     ! u%-2d %s —— 空" % (k, names[k][:40]))

    print("\n合计 %d/%d 个单元有话题" % (ok, total))

    # 话题重复情况：跨册出现 2 次以上的是「真的回来了」的那几条
    import collections
    idx = collections.defaultdict(list)
    for book in sorted(EN.iterdir()):
        f = book / "themes.json"
        if not f.exists():
            continue
        d = json.load(open(f, encoding="utf-8"))
        for k, t in d["units"].items():
            if t:
                idx[t].append("%s-u%s" % (d["book_id"], k))
    multi = {t: v for t, v in idx.items() if len(v) > 1}
    print("话题 %d 个，其中跨单元重复 %d 个：" % (len(idx), len(multi)))
    for t, v in sorted(multi.items(), key=lambda x: -len(x[1])):
        print("   %-26s %s" % (t, "  ".join(v)))


if __name__ == "__main__":
    main()
