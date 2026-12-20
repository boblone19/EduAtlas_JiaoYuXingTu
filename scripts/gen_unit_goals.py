"""按教材目录与抽取结果，自动生成某一册的单元目标（data/knowledge/<book>/unit_goals.json）。

为什么自动生成：12 册 × 8 单元 ≈ 90 个单元，手写会与抽取数据脱节（生字数、课文名一变就错）。
这里只写「教材结构本来就有的事实」——本单元有哪些精读/略读课文、有没有园地/口语交际/习作/读书吧、
生字多少字——不编造教学法。`chn-g1a` 用的是手写版（口径更贴近教参），脚本不覆盖它。

用法
    python scripts/gen_unit_goals.py chn-g3a
    python scripts/gen_unit_goals.py --all      # 除 chn-g1a 外的 11 册
"""

from __future__ import annotations

import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data" / "derived" / "chn"
KNOW = ROOT / "data" / "knowledge"

BOOKS = [
    "chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b", "chn-g3a", "chn-g3b",
    "chn-g4a", "chn-g4b", "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b",
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def unit_of(lesson: dict) -> str:
    m = re.search(r"-(u\d+)-", lesson["lesson_id"])
    if not m:
        raise SystemExit(f"lesson_id 缺单元段：{lesson['lesson_id']}")
    return m.group(1)


def build_book(book: str) -> dict:
    lessons = [read_json(p) for p in sorted((DERIVED / book / "lessons").glob("*.json"))]
    units: OrderedDict[str, dict] = OrderedDict()

    # 一二年级教材目录不列「口语交际」「写话」，这两类要从正文页取（scripts/scan_oral_write.py）
    oral_by_unit: dict[str, list] = {}
    oral_doc = DERIVED / book / "oral_write.json"
    if oral_doc.exists():
        for it in read_json(oral_doc)["items"]:
            if it.get("unit_no"):
                oral_by_unit.setdefault("u%d" % it["unit_no"], []).append(it)

    for l in lessons:
        if l["type"] == "appendix":
            continue
        uk = unit_of(l)
        u = units.setdefault(uk, {"name": l["unit"], "lessons": []})
        u["lessons"].append(l)

    out: OrderedDict[str, dict] = OrderedDict()
    for uk, u in units.items():
        ls = u["lessons"]
        has_pinyin = any(l["type"] == "pinyin" for l in ls)
        only_literacy = all(l["type"] in ("literacy", "reading") or l["id_prefix"] != "l" for l in ls) and any(
            l["type"] == "literacy" for l in ls
        )
        name = u["name"]
        if has_pinyin:
            name = f"{name}·汉语拼音"
        elif only_literacy:
            name = f"{name}·识字"

        goals: list[dict] = []
        n = 0

        def add(typ: str, text: str) -> None:
            nonlocal n
            n += 1
            goals.append({"id": f"ug.{book}.{uk}.{n}", "text": text, "type": typ})

        jingdu = [l["title"] for l in ls if l["id_prefix"] == "l" and not l.get("skimming")]
        luedu = [l["title"] for l in ls if l.get("skimming")]

        if has_pinyin:
            add("pinyin_letter", "认识本单元的声母 {shengmu}")
            add("pinyin_letter", "认识本单元的韵母 {yunmu}，读准四声")
            add("skill", "在四线三格里把字母写在正确的位置上，笔顺不出格")
            if any(l["type"] == "pinyin" and (l.get("vocab_table") or l.get("garden_vocab")) for l in ls):
                add("read_char", "借助拼音认读本单元的 {read_count} 个生字")
        else:
            if any(l.get("vocab_table") or l.get("garden_vocab") for l in ls):
                add("read_char", "认识本单元 {read_count} 个生字，会写 {write_count} 个字")
            if jingdu:
                add("text", "学习《{titles}》，正确、流利地朗读，读准生字新词")

        if luedu:
            add("text", f"略读《{'》《'.join(luedu)}》，用较快的速度默读，粗知文章大意")

        garden = [l["title"] for l in ls if l["id_prefix"] == "r"]
        if garden:
            add("culture", "完成《语文园地》，梳理本单元的字词与表达方法，读背「日积月累」")

        oral = [l["title"] for l in ls if l["id_prefix"] == "o"]
        if oral:
            add("skill", f"口语交际《{'》《'.join(oral)}》：把自己的想法说清楚，认真听别人说")

        write = [l["title"] for l in ls if l["id_prefix"] == "w"]
        if write:
            add("skill", f"习作《{'》《'.join(write)}》：把内容写清楚，写完后自己读一遍再改一改")

        reader = [l["title"] for l in ls if l["id_prefix"] == "b"]
        if reader:
            add("culture", f"快乐读书吧《{'》《'.join(reader)}》：读整本书，每天读一点，记下喜欢的地方")

        # 目录不列的那两类：标题与要点都抄教材原文，不用模板句
        for it in oral_by_unit.get(uk, []):
            add("skill", "%s《%s》：%s" % (it["kind"], it["title"], "；".join(it["needs"])))

        out[uk] = {"name": name, "goals": goals}

    return {
        "book_id": book,
        "note": "由 scripts/gen_unit_goals.py 按教材目录自动生成（单元有哪些课文/园地/习作、生字多少字），"
                "可人工校订；{read_count}/{write_count}/{titles}/{shengmu}/{yunmu} 由构建脚本按实际数据填充。",
        "source": "derived",
        "units": out,
    }


def main() -> None:
    args = sys.argv[1:]
    books = BOOKS[1:] if (not args or args[0] == "--all") else args
    for book in books:
        if book == "chn-g1a" and "--force" not in args:
            print(f"{book}: 手写版单元目标，跳过")
            continue
        doc = build_book(book)
        d = KNOW / book
        d.mkdir(parents=True, exist_ok=True)
        (d / "unit_goals.json").write_text(
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"{book}: {len(doc['units'])} 个单元，{sum(len(u['goals']) for u in doc['units'].values())} 条目标")


if __name__ == "__main__":
    main()
