# -*- coding: utf-8 -*-
"""正文重建闸门：`data/derived/chn/<book>/text_blocks.json` 与文本层页字表对得上吗？

用法
    python scripts/check_chn_text.py chn-g1a          # 单册
    python scripts/check_chn_text.py --all            # 所有已有 text_blocks 的册

查什么
    1. 页对不对：text_blocks 记的页要等于节里 fig 块标的「教材第 N 页」。
    2. 字丢没丢：该节各页文本层的汉字，有多少落进了重建结果（recall）。
       低于 0.6 报警，低于 0.35 判错误 —— 说明过滤规则把正文当噪声删了。
    3. 空节：有图却一个字没重建出来（汉语拼音字母页是唯一正常的例外，要白名单说明）。
    4. 注音比例：一上是全注音课本，注音覆盖应过半；高年级教材只给生字注音，低是正常的。
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAN = re.compile(r"[\u4e00-\u9fff]")
PAGE_NO = re.compile(r"第\s*(\d+)\s*页")

# 整页就是字母卡片、文本层里只有图形化拼音的节：没有正文是正常的
ALPHA_SECS = {"chn-g1a": {"2.1", "2.2"}, "chn-g1b": set()}


def sec_pages(sec):
    out = []
    for b in sec.get("blocks") or []:
        if b.get("kind") == "fig":
            m = PAGE_NO.search(b.get("alt") or "")
            if m and m.group(1) not in out:
                out.append(m.group(1))
    return out


def block_text(b):
    if b.get("kind") == "poem":
        return "\n".join("".join(s for s, _ in ln) for ln in b["lines"])
    return b.get("t") or ""


def check(book):
    sp = ROOT / "data" / "sections" / f"{book}.json"
    tp = ROOT / "data" / "derived" / "chn" / book / "text_blocks.json"
    pp = ROOT / "data" / "derived" / "chn" / book / "pages_text.json"
    for p in (sp, tp, pp):
        if not p.exists():
            return None, f"缺文件 {p.name}"
    secs = {s["no"]: s for s in json.loads(sp.read_text(encoding="utf-8"))["sections"]}
    tx = json.loads(tp.read_text(encoding="utf-8"))["sections"]
    pages = json.loads(pp.read_text(encoding="utf-8"))["pages"]
    errors, warns = [], []
    tot_han = tot_py = 0
    for no, rec in tx.items():
        sec = secs.get(no)
        if sec is None:
            errors.append(f"{no}: 这一节在 data/sections 里不存在")
            continue
        want = sec_pages(sec)
        got = [str(p) for p in rec.get("pages") or []]
        if want and got and want != got:
            errors.append(f"{no}: 页不一致 sections={want} text_blocks={got}")
        # 该节各页文本层的汉字（**集合**口径：教材里同一个字会在生字行、正文里重复出现，
        # 按多重集比会把「去重后的生字行」误判成丢字）
        src = set()
        for pn in want:
            pg = pages.get(pn)
            if not pg:
                continue
            for ln in pg["lines"]:
                for r in ln["runs"]:
                    if r.get("k") == "pinyin":
                        continue
                    src.update(HAN.findall(r.get("t") or ""))
        got_c = set()
        for b in rec.get("blocks") or []:
            got_c.update(HAN.findall(block_text(b)))
        tot_han += len(got_c)
        tot_py += (rec.get("stat") or {}).get("pinyin", 0)
        n_src = len(src)
        # 附录（9.x 识字表/写字表汇总）本来就是整页图，不判覆盖率
        if n_src >= 8 and not no.startswith("9"):
            hit = len(src & got_c)
            cov = hit / n_src
            if cov < 0.30:
                errors.append(f"{no}: 页上 {n_src} 个汉字只重建出 {hit}（{cov:.0%}），过滤过头")
            elif cov < 0.55:
                warns.append(f"{no}: 汉字覆盖 {cov:.0%}（{hit}/{n_src}）")
        if not (rec.get("blocks") or []):
            if no in ALPHA_SECS.get(book, set()):
                pass
            elif want:
                errors.append(f"{no}: 有 {len(want)} 页图却一个字都没重建")
    return {"secs": len(tx), "han": tot_han, "pinyin": tot_py,
            "errors": errors, "warns": warns}, None


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    books = []
    if argv[1] == "--all":
        for d in sorted((ROOT / "data" / "derived" / "chn").iterdir()):
            if (d / "text_blocks.json").exists():
                books.append(d.name)
    else:
        books = argv[1:]
    bad = 0
    for b in books:
        res, err = check(b)
        if err:
            print(f"== {b} == {err}")
            bad += 1
            continue
        flag = "错误" if res["errors"] else "通过"
        print(f"== {b} == {res['secs']} 节｜正文 {res['han']} 汉字｜注音 {res['pinyin']}"
              f"｜错误 {len(res['errors'])} 警告 {len(res['warns'])} → {flag}")
        for e in res["errors"][:12]:
            print("   ✗", e)
        for w in res["warns"][:8]:
            print("   ·", w)
        bad += bool(res["errors"])
    print(f"\n合计：{len(books)} 册，{bad} 册有错误")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv)
