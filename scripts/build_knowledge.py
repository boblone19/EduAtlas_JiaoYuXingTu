"""从课级 JSON 生成知识点层（对齐教材），供活动层直接消费。

输入
- data/derived/chn/<book>/lessons/*.json   内容层（权威）
- data/knowledge/kp_taxonomy.json          知识点类型体系
- data/knowledge/<book>/unit_goals.json    单元目标（对齐教材编排）
- data/knowledge/<book>/extra_cards.json   知识扩展卡（教材之外，标注来源）

输出
- data/derived/chn/<book>/knowledge/<lesson_id>.json   每课知识点
- data/derived/chn/<book>/knowledge_index.json         全册汇总 + 单元目标正文

用法
    python scripts/build_knowledge.py [book_id]
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "data" / "knowledge" / "kp_taxonomy.json"

BOOK = "chn-g1a"      # main() 会按命令行参数改写

CJK = re.compile(r"[\u4e00-\u9fff]")
TONE_MARKS = {"\u0304", "\u0301", "\u030c", "\u0300"}  # ˉ ˊ ˇ ˋ
SHENGMU = {"b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h", "j", "q", "x",
           "z", "c", "s", "zh", "ch", "sh", "r", "y", "w"}


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def base_letter(s: str) -> str:
    """去掉声调符号：ā → a，ǚ → u。"""
    return "".join(c for c in unicodedata.normalize("NFD", s) if c not in TONE_MARKS)


def dict_pinyin(ch: str) -> str:
    from pypinyin import Style, pinyin

    r = pinyin(ch, style=Style.TONE, heteronym=False)
    return r[0][0] if r and r[0] else ""


# 课后练习 → 语文要素（学习方法）的提炼规则，按顺序匹配，命中即止
SKILL_RULES = [
    (r"背诵", "背诵"),
    (r"分角色|对话", "分角色朗读"),
    (r"自然段", "认识自然段"),
    (r"变调|读音|读准|声调|读一读", "读准字音"),
    (r"笔顺|书写|写一写|描红|写字", "按笔顺写字"),
    (r"朗读|读课文|读儿歌", "朗读课文"),
    (r"说一说|讲一讲|介绍|交流|跟同学", "口语表达"),
    (r"数一数|观察|看看|发现", "观察与发现"),
    (r"猜", "猜谜"),
    (r"连一连|填一填|选一选|圈一圈|涂一涂|画一画", "练习操作"),
    (r"读一读|词语", "积累词语"),
]


def skill_of(text: str) -> str | None:
    for pat, label in SKILL_RULES:
        if re.search(pat, text):
            return label
    return None


def read_chars_of(lesson: dict) -> list[tuple[str, int]]:
    """课后「会认字」条里的单字。返回 [(字, 页码)]。

    优先用书末识字表（`vocab_table`）：那是全册权威清单，页内块常常漏字。
    回退到页内块时只认整条都是单字的：像「一 一片片 一会儿 一群」这种是词语条，
    里面的「一」不算本课生字，否则会把变调的「一」混进生字表。
    """
    page = lesson["source_pages"]["printed_start"]
    if lesson.get("garden_no") is not None:
        return []          # 语文园地只看识字加油站（garden_vocab），不从页内杂块里捞字
    table = [c for c in (lesson.get("vocab_table") or []) if len(c) == 1 and CJK.match(c)]
    if table:
        return [(c, page) for c in table]

    out: list[tuple[str, int]] = []
    for b in lesson["blocks"]:
        if b["kind"] != "vocab":
            continue
        items = b.get("items") or []
        if len(items) < 2 or not all(len(i) == 1 and CJK.match(i) for i in items):
            continue
        for i in items:
            out.append((i, b["page"]))
    return out


def write_chars_of(lesson: dict) -> list[tuple[str, int]]:
    page = lesson["source_pages"]["printed_start"]
    if lesson.get("garden_no") is not None:
        return []          # 语文园地只看 garden_write
    table = [c for c in (lesson.get("write_table") or []) if len(c) == 1 and CJK.match(c)]
    if table:
        return [(c, page) for c in table]

    # 没有写字表组时：只有正课（识字/阅读）的田字格才算会写字，
    # 入学教育、快乐读书吧里的「大字展示」不是写字任务
    if lesson.get("id_prefix") != "l" or lesson["type"] not in ("literacy", "reading"):
        return []

    out: list[tuple[str, int]] = []
    for b in lesson["blocks"]:
        if b["kind"] != "write_char":
            continue
        for ch in b["text"]:
            if CJK.match(ch):
                out.append((ch, b["page"]))
    return out


def table_pinyin(lesson: dict) -> dict[str, str]:
    """识字表/写字表自带的注音，比页内配对更可靠。"""
    out: dict[str, str] = {}
    for key in ("vocab_table_pinyin", "write_table_pinyin",
                "garden_vocab_pinyin", "garden_write_pinyin"):
        for ch, py in (lesson.get(key) or {}).items():
            if py:
                out.setdefault(ch, py)
    return out


def collect_char_pinyin(lesson: dict) -> dict[str, str]:
    """教材里出现过注音的字 → 拼音（以教材为准）。"""
    out: dict[str, str] = {}
    for b in lesson["blocks"]:
        for cell in b.get("char_pinyin") or []:
            ch, py = cell.get("ch", ""), cell.get("pinyin", "")
            if len(ch) == 1 and CJK.match(ch) and py and ch not in out:
                out[ch] = py
    return out


def build_lesson(lesson: dict, unit_id: str, goals: list[dict], extras: list[dict]) -> dict:
    lid = lesson["lesson_id"]
    points: list[dict] = []
    seen: set[str] = set()

    def add(point: dict) -> None:
        if point["id"] in seen:
            return
        seen.add(point["id"])
        points.append(point)

    taught = collect_char_pinyin(lesson)
    tabled = table_pinyin(lesson)

    # 会认字：书末识字表为准（无表则回退课后「会认字」条）
    from_table = bool(lesson.get("vocab_table"))
    for item, page in read_chars_of(lesson):
        py = tabled.get(item) or taught.get(item) or ""
        src = "textbook" if py else "dict"
        if not py:
            py = dict_pinyin(item)
        add({
            "id": f"kp:{lid}:read:{item}",
            "type": "read_char",
            "label": item,
            "pinyin": py,
            "pinyin_source": src,
            "merge_key": f"char:{item}",
            "page": page,
            "evidence": "vocab_table" if from_table else "vocab",
        })

    # 会写字：书末写字表为准（无表则回退田字格）
    from_table_w = bool(lesson.get("write_table"))
    for ch, page in write_chars_of(lesson):
        add({
            "id": f"kp:{lid}:write:{ch}",
            "type": "write_char",
            "label": ch,
            "pinyin": tabled.get(ch) or taught.get(ch) or dict_pinyin(ch),
            "merge_key": f"char:{ch}",
            "page": page,
            "evidence": "write_table" if from_table_w else "write_char",
        })

    # 语文园地「识字加油站」：教材要求认的字，但不是课文生字，用独立 evidence 标出来
    for field, typ_, ev in (("garden_vocab", "read_char", "garden_vocab"),
                            ("garden_write", "write_char", "garden_write")):
        for ch in lesson.get(field) or []:
            if len(ch) != 1 or not CJK.match(ch):
                continue
            add({
                "id": f"kp:{lid}:{typ_}:{ch}",
                "type": typ_,
                "label": ch,
                "pinyin": tabled.get(ch) or taught.get(ch) or dict_pinyin(ch),
                "merge_key": f"char:{ch}",
                "page": lesson["source_pages"]["printed_start"],
                "evidence": ev,
            })

    # 拼音：课题（无声调）+ 四线格字母行（四声）
    for b in lesson["blocks"]:
        if b["kind"] != "pinyin_title":
            continue
        add({
            "id": f"kp:{lid}:py:{re.sub(r'[^a-z]', '', b['text'].lower()) or 'title'}",
            "type": "pinyin_letter",
            "label": b["text"],
            "tones": [],
            "merge_key": f"pinyin:{b['text'].replace(' ', '')}",
            "page": b["page"],
            "evidence": "pinyin_title",
        })
    for b in lesson["blocks"]:
        if b["kind"] != "pinyin_letter":
            continue
        tones = [c for c in b.get("pinyin", "")]
        if len(tones) != 4:
            continue  # 「aaooee」这类拼读串不进字母知识点
        name = base_letter(tones[0])
        add({
            "id": f"kp:{lid}:py:{name}",
            "type": "pinyin_letter",
            "label": name,
            "tones": tones,
            "merge_key": f"pinyin:{name}",
            "page": b["page"],
            "evidence": "pinyin_letter",
        })

    # 课文朗读 / 背诵
    bodies = [b for b in lesson["blocks"] if b["kind"] == "body"]
    prompts = [b["text"] for b in lesson["blocks"] if b["kind"] == "prompt"]
    if bodies and lesson["type"] in ("reading", "literacy", "pinyin"):
        add({
            "id": f"kp:{lid}:text:read",
            "type": "text",
            "label": f"朗读《{lesson['title']}》",
            "merge_key": f"text:{lid}",
            "page": bodies[0]["page"],
            "chars": sum(len(CJK.findall(b["text"])) for b in bodies),
            "evidence": "body",
        })

    # 语文要素：从课后练习提炼
    for text in prompts:
        label = skill_of(text)
        if not label:
            continue
        add({
            "id": f"kp:{lid}:skill:{label}",
            "type": "skill",
            "label": label,
            "from": text,
            "merge_key": f"skill:{label}",
            "page": next(b["page"] for b in lesson["blocks"] if b.get("text") == text),
            "evidence": "prompt",
        })

    # 文化：注释出处、园地、读书吧、入学教育
    for b in lesson["blocks"]:
        if b["kind"] == "note":
            add({
                "id": f"kp:{lid}:culture:source",
                "type": "culture",
                "label": "课文出处",
                "from": b["text"],
                "merge_key": "culture:source",
                "page": b["page"],
                "evidence": "note",
            })
    if lesson["type"] in ("orientation", "appendix") or "园地" in lesson["title"] or "读书吧" in lesson["title"]:
        add({
            "id": f"kp:{lid}:culture:theme",
            "type": "culture",
            "label": lesson["title"],
            "merge_key": f"culture:{lesson['title']}",
            "page": lesson["source_pages"]["printed_start"],
            "evidence": "lesson",
        })

    # 知识点挂单元目标：同类型的目标全挂上（一个知识点可服务多个目标）
    goal_by_type: dict[str, list[str]] = {}
    for g in goals:
        goal_by_type.setdefault(g["type"], []).append(g["id"])
    for p in points:
        ids = goal_by_type.get(p["type"])
        if ids:
            p["goals"] = ids

    stats = Counter(p["type"] for p in points)
    return {
        "lesson_id": lid,
        "book_id": BOOK,
        "unit_id": unit_id,
        "unit": lesson["unit"],
        "title": lesson["title"],
        "type": lesson["type"],
        "pages": lesson["source_pages"],
        "goals": [g["id"] for g in goals],
        "points": points,
        "stats": dict(sorted(stats.items())),
        "extras": extras,
        "warnings": lesson.get("warnings", []),
    }


def unit_key(lesson: dict) -> str:
    """lesson_id 的 u<数字> 段就是单元键（单元序号含入学教育，u2 = 第一单元）。"""
    m = re.search(r"-(u\d+)-", lesson["lesson_id"])
    if not m:
        raise SystemExit(f"lesson_id 缺少单元段：{lesson['lesson_id']}")
    return m.group(1)


def main() -> None:
    global BOOK
    book = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    BOOK = book
    base = ROOT / "data" / "derived" / "chn" / book
    kdir = ROOT / "data" / "knowledge" / book
    out_dir = base / "knowledge"

    taxonomy = read_json(TAXONOMY)
    goals_path = kdir / "unit_goals.json"
    extras_path = kdir / "extra_cards.json"
    if not goals_path.exists():
        raise SystemExit(f"{book}: 缺少 {goals_path.relative_to(ROOT)}，先跑 scripts/gen_unit_goals.py")
    goals_doc = read_json(goals_path)
    extras_doc = read_json(extras_path) if extras_path.exists() else {"lessons": {}}
    lessons = [read_json(p) for p in sorted((base / "lessons").glob("*.json"))]
    # 课时顺序 = 教材顺序 = 印刷页码顺序（D-272）。
    # 不能按文件名排：文件名带 b(读书吧) / l(课文) / o(口语交际) / r(园地) / w(习作) 前缀，
    # 字典序会把「快乐读书吧」排到单元最前（一上第一单元）、把「习作」排到「语文园地」之后
    # （三上起几乎每个单元）。页码缺失的排到最后，同类内部保持原文件名序（sorted 稳定）。
    def page_key(l):
        pg = (l.get("source_pages") or {}).get("printed_start")
        return pg if isinstance(pg, int) and pg > 0 else 10 ** 6

    lessons.sort(key=page_key)

    # ---- 先算全册统计，用于填充单元目标里的 {read_count} 等占位
    per_unit: dict[str, dict[str, set]] = {}
    all_read: list[str] = []
    all_write: list[str] = []
    for l in lessons:
        uk = unit_key(l)
        reads = {c for c, _ in read_chars_of(l)}
        writes = {c for c, _ in write_chars_of(l)}
        garden_r = set(l.get("garden_vocab") or [])
        garden_w = set(l.get("garden_write") or [])
        py = set()
        for b in l["blocks"]:
            if b["kind"] == "pinyin_letter" and len(b.get("pinyin", "")) == 4:
                py.add(base_letter(b["pinyin"][0]))
            elif b["kind"] == "pinyin_title":
                # 声母课的四线格不带声调，字母只在课题里出现（如「g k h」「zh ch sh r」）
                for tok in re.split(r"[\s，,、/]+", b["text"]):
                    t = base_letter(tok).strip()
                    if t and t.isascii() and 1 <= len(t) <= 3:
                        py.add(t)
        slot = per_unit.setdefault(uk, {"read": set(), "write": set(), "pinyin": set(), "titles": []})
        slot["read"] |= reads
        slot["write"] |= writes
        slot["pinyin"] |= py
        if (l["type"] in ("literacy", "reading") and "园地" not in l["title"]
                and "读书吧" not in l["title"] and not l.get("skimming")):
            slot["titles"].append(l["title"])
        if uk != "u10":
            all_read += sorted(reads | garden_r)      # 全册统计含园地「识字加油站」
            all_write += sorted(writes | garden_w)

    # 附录单元用全册汇总数（字表就是全册清单）
    per_unit.setdefault("u10", {"read": set(), "write": set(), "pinyin": set(), "titles": []})
    per_unit["u10"]["read"] = set(all_read)
    per_unit["u10"]["write"] = set(all_write)

    resolved_goals: dict[str, list[dict]] = {}
    for uk, slot in per_unit.items():
        spec = goals_doc["units"].get(uk)
        if not spec:
            resolved_goals[uk] = []
            continue
        # 拼音字母按声母/韵母分开填，否则会出现「认识单韵母 a b e f i m o u ü」这种错话
        shengmu = sorted(l for l in slot["pinyin"] if l in SHENGMU)
        yunmu = sorted(l for l in slot["pinyin"] if l not in SHENGMU)
        fmt = {
            "read_count": len(slot["read"]),
            "write_count": len(slot["write"]),
            "titles": "》《".join(slot["titles"]),
            "syllables": " ".join(sorted(slot["pinyin"])),
            "shengmu": " ".join(shengmu) if shengmu else "（本单元未出现声母）",
            "yunmu": " ".join(yunmu) if yunmu else "（本单元未出现韵母）",
        }
        resolved_goals[uk] = [
            {"id": g["id"], "type": g["type"], "text": g["text"].format(**fmt)} for g in spec["goals"]
        ]

    # ---- 逐课生成（附录三表本身就是生字清单，不再当课文出知识点）
    for stale in out_dir.glob("*.json"):
        stale.unlink()
    index_lessons = []
    for l in lessons:
        if l["type"] == "appendix":
            continue
        uk = unit_key(l)
        extras = extras_doc["lessons"].get(l["lesson_id"], [])
        doc = build_lesson(l, uk, resolved_goals.get(uk, []), extras)
        write_json(out_dir / f"{l['lesson_id']}.json", doc)
        index_lessons.append({
            "lesson_id": l["lesson_id"],
            "unit_id": uk,
            "unit": l["unit"],
            "title": l["title"],
            "type": l["type"],
            "pages": l["source_pages"],
            "stats": doc["stats"],
            "points": len(doc["points"]),
            "goals": [g["id"] for g in resolved_goals.get(uk, [])],
            "extras": len(extras),
        })

    by_type = Counter(i["type"] for i in index_lessons)
    total_points = sum(i["points"] for i in index_lessons)
    index = {
        "book_id": book,
        "version": 1,
        "taxonomy_version": taxonomy["version"],
        "subjects": [],
        "units": [
            {
                "unit_id": uk,
                "name": goals_doc["units"].get(uk, {}).get("name", ""),
                "goals": resolved_goals.get(uk, []),
                "lessons": [i["lesson_id"] for i in index_lessons if i["unit_id"] == uk],
            }
            for uk in sorted(per_unit, key=lambda k: int(k[1:]))
        ],
        "lessons": index_lessons,
        "stats": {
            "lessons": len(index_lessons),
            "by_type": dict(by_type),
            "points": total_points,
            "read_char_unique": len(set(all_read)),
            "write_char_unique": len(set(all_write)),
            "with_extras": sum(1 for i in index_lessons if i["extras"]),
        },
    }
    write_json(base / "knowledge_index.json", index)

    print(f"{book}: 课目 {len(lessons)}，知识点 {total_points} 个，"
          f"会认字去重 {index['stats']['read_char_unique']}，会写字去重 {index['stats']['write_char_unique']}")
    print(f"-> {out_dir}")
    print(f"-> {base / 'knowledge_index.json'}")


if __name__ == "__main__":
    main()
