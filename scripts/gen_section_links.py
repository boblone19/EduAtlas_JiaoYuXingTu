# -*- coding: utf-8 -*-
"""生成「单元 ↔ 节页」桥文件：data/derived/math/<book>/section_links.json

数据来源（都不改）：
  1. 语义层  data/derived/math/<book>/knowledge_index.json    —— unit_id / name / pages / goals / points
  2. 正文层  data/sections/<book>.json                        —— sections[].no/chapter/title

匹配键：chapter 去掉「第X单元 」前缀后的 unit 名，与 knowledge_index 的 unit.name 对齐。
三上的坑：老索引里「曹冲称象的故事」「数字编码」不占编号（no_cn 为 None），
所以教材的「第四单元」对应索引的 u4、「第五单元」对应 u5，编号差 2 —— 不能用编号匹配，只能用名字。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
BOOK = sys.argv[1] if len(sys.argv) > 1 else "math-g3a"

# 学科前缀 → 派生数据目录名（math-g3a / chn-g1a / en-g7a …）
SUBJ = BOOK.split("-")[0]
KI_PATH = ROOT / "data/derived" / SUBJ / BOOK / "knowledge_index.json"
SEC_PATH = ROOT / "data/sections" / f"{BOOK}.json"
OUT_PATH = ROOT / "data/derived" / SUBJ / BOOK / "section_links.json"

# 册页 <学科>/<book>/index.html → 节页 prim|jr/<学科>/<book>/<book>-8-1.html
_SEG = "jr" if BOOK.split("-g")[1][0] in "789" else "prim"
REL_PREFIX = f"../../{_SEG}/{SUBJ}/{BOOK}"

# 小学是「第X单元」，初中是「第X章」；两种前缀都剥掉，再按单元名对齐
# 「单元」两字必须整体吃掉：原来写 [单元章] 只吃「单」一个字符，
# 「第一单元·阅读」会被剥成「元·阅读」，靠 fallback 子串匹配偶然对上，
# 一遇到同字头的第二单元（识字）就撞车（u2 与 u10 同时命中 → 整单元掉空）。
CH_PREFIX = re.compile(r"^第[一二三四五六七八九十]+(?:单元|章)\s*")

# 英语（人教·精通）的章名写作「Unit 1 Greetings」：前缀不吃掉，clean 后会剩整串，
# 只能靠子串兜底；子串一撞（Food vs Drinks and fruits）就整单元掉空，所以显式剥前缀。
EN_PREFIX = re.compile(r"^Unit\s*\d+\s*", re.I)


def clean(ch):
    # 剥掉「第X单元」后语文还剩一个分隔中点（第二单元·识字 → ·识字），必须一并去掉，
    # 否则精确匹配不上 KI 里的「识字」，退化成带「·」的子串匹配，撞上别的同字单元。
    s = CH_PREFIX.sub("", (ch or "").strip())
    s = EN_PREFIX.sub("", s)
    return re.sub(r"^[·・、\s]+", "", s)


def parse_pages(text):
    """从 footer「第八单元（教材第 73–78 页）」里取 (73, 78)。

    必须按**出现顺序**取第一个「第 X 页 / 第 X–Y 页」：英语 PEP 五下的单页节写成
    「Let's talk（第 4 页）· Unit 1 My day（教材第 2–11 页）」，旧写法先 findall 任意范围
    会抓到后面的单元范围 2–11，整单元 7 节就都是同一段页码（排序全乱、单元页每行都印 p2–11）。
    """
    if not text:
        return None
    m = re.findall(r"第\s*(\d+)\s*(?:[–\-—~]\s*(\d+))?\s*页", text)
    if m:
        a, b = m[0]
        return [int(a), int(b or a)]
    m = re.findall(r"(\d+)\s*[–\-—~]\s*(\d+)", text)
    if m:
        return [int(m[0][0]), int(m[0][1])]
    m = re.findall(r"第\s*(\d+)\s*页", text)
    if m:
        return [int(m[0]), int(m[0])]
    return None


ki = json.loads(KI_PATH.read_text(encoding="utf-8"))
book = json.loads(SEC_PATH.read_text(encoding="utf-8"))

units = ki.get("units", [])
by_name = {}
for u in units:
    by_name.setdefault(u["name"].strip(), []).append(u)

out_units = {}
unmatched = []
for s in book["sections"]:
    # 先按整串章名精确匹配（语文「第一单元·识字」这种整串就是单元名），再退回去前缀匹配。
    # 两点必须防：① KI 里的单元名也可能是脏的（二上 u2 写作「第二单元·识字·识字」），
    # 所以子串比对要用 clean 后的名字；② KI 里存在 name 为空的占位单元（二上 u10），
    # 空串是任何串的子串，会让每个 key 都多出一个候选 → 必须显式排除空名。
    raw = (s.get("chapter") or "").strip()
    key = clean(raw)
    cands = by_name.get(raw) or by_name.get(key) or [
        u for u in units
        if (u.get("name") or "").strip()
        and key and (key in clean(u["name"]) or clean(u["name"]) in key)]
    if not cands:
        # 理科的章名以教材目录为准，复合名带空格（「电压 电阻」），而索引里是连写
        # 「电压电阻」；子串比对两边都不成立，最后按「去掉所有空白后相等」兜一次。
        squashed = re.sub(r"\s+", "", key)
        cands = [u for u in units
                 if (u.get("name") or "").strip()
                 and squashed and re.sub(r"\s+", "", u["name"]) == squashed]
    if len(cands) != 1:
        unmatched.append({"no": s["no"], "chapter": s.get("chapter"), "key": key, "candidates": [u["unit_id"] for u in cands]})
        continue
    u = cands[0]
    # 单元名以教材写法为准：索引把「电压 电阻」连写成「电压电阻」时，单元页/册桥跟着教材
    nm = u["name"]
    if nm != key and re.sub(r"\s+", "", nm) == re.sub(r"\s+", "", key):
        nm = key
    name = f"{BOOK}-{s['no'].replace('.', '-')}.html"
    up = u.get("pages") or parse_pages(s.get("footer"))
    if isinstance(up, list) and len(up) == 2:
        up = {"printed_start": up[0], "printed_end": up[1]}
    slot = out_units.setdefault(u["unit_id"], {
        "unit_id": u["unit_id"], "name": nm, "no_cn": u.get("no_cn"),
        "pages": up, "sections": [],
    })
    slot["sections"].append({
        "no": s["no"], "title": s["title"],
        "href": name, "rel": f"{REL_PREFIX}/{name}",
        # footer 缺失时（如 g3a 第三单元三节）回退 meta 的「教材 第 a–b 页」，
        # 否则桥里 pages=null，闸门只给 WARN 且单元内排序掉到最后。
        "pages": parse_pages(s.get("footer")) or parse_pages(s.get("meta")),
    })

# 单元内按页序排（教材顺序就是页序）。
# 只按节号排会出错：初中任务群单元的条目是「任务一(5.r) 课文(5.1…) 任务二(5.r2)」，
# 节号排序会把 5.r2/5.r3 挤到 5.1 前面、把 5.r 甩到单元末，左栏顺序就和书不一样了。
def sort_key(x):
    pg = x.get("pages") or (10**6, 10**6)
    # 历史整册课号连续（第 1 课…第 24 课），节号本身就是「16」这种不带点的号：
    # 拆不出点数时把它当 a、b 留空，靠页序兜底排序（课与课首尾相接，页序=书序）。
    # 初中生物是三层节号 单元.章.节（4.6.1：章号在单元内重排，必须带单元号才不撞）——
    # 两段拆分会在 "4.6.1".split(".") 上直接抛 ValueError，所以第二段取「剩下的全部」
    # （"4.6.1" → a="4", b="6.1"；"4.6.p1" → a="4", b="6.p1"；"4.r" 仍走两段）。
    # b 不是纯数字时下面的 tail 兜底成 0，真正排序靠页序（条目的页码范围互不重叠）。
    if "." in x["no"]:
        parts = x["no"].split(".")
        a, b = parts[0], ".".join(parts[1:])
    else:
        a, b = x["no"], ""
    # 英语的复习单元节号是 R1.1 / R2.2，a 不是纯数字（"R1"）：取其中的数字做次级序，
    # 非数字前缀排在同数字单元之后，避免 int("R1") 直接抛 ValueError。
    an = int(re.sub(r"\D", "", a) or 0)
    rank = 0 if a.isdigit() else 1
    m = re.fullmatch(r"([a-z])(\d*)", b)
    # 页序相同才轮到 tail 兜底：数字节号永远排在字母节号（X.r / X.b）前面，
    # 早前把 "b" 记作 0 会让 2.b 挤到 2.1 前头；字母之间按字母序（r 在 b 后）。
    tail = (1, m.group(1), int(m.group(2) or 0)) if m else (0, "", int(b) if b.isdigit() else 0)
    return (pg[0], pg[1], an, rank, tail)

for v in out_units.values():
    v["sections"].sort(key=sort_key)

# 语文的 KI 单元页码范围本身有脏数据（二上 u2 只写 p16-17，而它含 2.1–2.r 到 p27），
# 单元页码范围一律以本单元各节 footer 的实测范围汇总为准，免得单元页/册桥标题写错页。
if SUBJ == "chn":
    for v in out_units.values():
        ps = [s["pages"] for s in v["sections"] if s.get("pages")]
        if ps:
            v["pages"] = {"printed_start": min(p[0] for p in ps),
                          "printed_end": max(p[1] for p in ps)}
    # 同一份范围回写 knowledge_index，否则闸门会报「页码范围与索引不同」（索引那格是脏的/空的）
    for u in ki.get("units", []):
        v = out_units.get(u.get("unit_id"))
        if v:
            u["pages"] = v["pages"]
    KI_PATH.write_text(json.dumps(ki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

section_to_unit = {sec["no"]: uid for uid, v in out_units.items() for sec in v["sections"]}

data = {
    "book_id": BOOK,
    "source": ["data/derived/%s/%s/knowledge_index.json" % (SUBJ, BOOK), "data/sections/%s.json" % BOOK],
    "rel_from_book_page": REL_PREFIX,
    "units": out_units,
    "section_to_unit": section_to_unit,
    "unmatched": unmatched,
}
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"写入 {OUT_PATH.relative_to(ROOT)}")
print(f"单元 {len(out_units)} / 节 {len(section_to_unit)} / 未匹配 {len(unmatched)}")
for uid, v in out_units.items():
    nos = " ".join(s["no"] for s in v["sections"])
    print(f"  {uid:14} {v['name']:<16} p{v['pages']['printed_start']}-{v['pages']['printed_end']:<4} [{nos}]")
if unmatched:
    print("!! 未匹配：")
    for u in unmatched:
        print("   ", u)
