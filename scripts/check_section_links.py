# -*- coding: utf-8 -*-
"""闸门：校验「单元 ↔ 节页」桥文件自洽，且节页文件真的存在。

用法：python scripts/check_section_links.py math-g3a
退出码 0 = 全通过；1 = 有硬错误。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
BOOK = sys.argv[1] if len(sys.argv) > 1 else "math-g3a"

SUBJ = BOOK.split("-")[0]
LINK = ROOT / "data/derived" / SUBJ / BOOK / "section_links.json"
SEC = ROOT / "data/sections" / f"{BOOK}.json"
KI = ROOT / "data/derived" / SUBJ / BOOK / "knowledge_index.json"
# 小学 prim/<学科>/<book>/，初中（g7–g9）jr/<学科>/<book>/
_SEG = "jr" if BOOK.split("-g")[1][0] in "789" else "prim"
PAGES = ROOT / "output/web" / _SEG / SUBJ / BOOK

errs, warns = [], []

link = json.loads(LINK.read_text(encoding="utf-8"))
book = json.loads(SEC.read_text(encoding="utf-8"))
ki = json.loads(KI.read_text(encoding="utf-8"))

sec_nos = {s["no"] for s in book["sections"]}
linked = {}

# 1. 未匹配必须为零
if link.get("unmatched"):
    errs.append(f"未匹配节 {len(link['unmatched'])} 个：{[u['no'] for u in link['unmatched']]}")

# 2. 每个节恰好归属一个单元
for uid, u in link["units"].items():
    for s in u["sections"]:
        linked.setdefault(s["no"], []).append(uid)
for no in sec_nos:
    got = linked.get(no, [])
    if not got:
        errs.append(f"节 {no} 没挂到任何单元")
    elif len(got) > 1:
        errs.append(f"节 {no} 挂了多个单元：{got}")
for no in linked:
    if no not in sec_nos:
        errs.append(f"桥里有节 {no}，但 data/sections 里没有")

# 3. 节页文件存在
ki_units = {u["unit_id"]: u for u in ki.get("units", [])}
for uid, u in link["units"].items():
    if uid not in ki_units:
        errs.append(f"单元 {uid} 不在 knowledge_index 里")
    else:
        # 名字要比对，但允许「只差空白」：初中物理的章名照教材目录写（「电压 电阻」，
        # 复合词中间有空格），派生索引里是连写「电压电阻」，两者指的是同一章。
        if re.sub(r"\s+", "", u["name"]) != re.sub(r"\s+", "", ki_units[uid]["name"]):
            errs.append(f"{uid} 名字不一致：桥「{u['name']}」/索引「{ki_units[uid]['name']}」")
        if u.get("pages") != ki_units[uid].get("pages"):
            warns.append(f"{uid} 页码范围与索引不同：{u.get('pages')} vs {ki_units[uid].get('pages')}")
    for s in u["sections"]:
        if not (PAGES / s["href"]).exists():
            errs.append(f"节页文件缺失：{s['href']}（{s['no']} {s['title']}）")

# 4. 节页码范围落在所属单元的页码范围里
for uid, u in link["units"].items():
    lo, hi = u["pages"]["printed_start"], u["pages"]["printed_end"]
    for s in u["sections"]:
        pg = s.get("pages")
        if not pg:
            warns.append(f"{s['no']} 没有可解析的页码")
            continue
        if pg[0] < lo or pg[1] > hi:
            errs.append(f"{s['no']} 页码 {pg} 超出单元 {uid} 的 {lo}-{hi}")

# 5. 节覆盖：toc 里出现的节号都要在桥里
toc_nos = {it["no"] for g in book["toc"] for it in g.get("items", []) if it["no"] != "◆"}
missing = toc_nos - set(linked)
if missing:
    errs.append(f"toc 里有节号没进桥：{sorted(missing)}")

print(f"== {BOOK} ==")
print(f"单元 {len(link['units'])}  节 {len(linked)}  错误 {len(errs)}  警告 {len(warns)}")
for e in errs:
    print("  ERR ", e)
for w in warns:
    print("  WARN", w)
print("闸门通过" if not errs else "闸门未通过")
sys.exit(0 if not errs else 1)
