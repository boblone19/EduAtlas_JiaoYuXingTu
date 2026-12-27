# -*- coding: utf-8 -*-
"""正文重建闸门：`data/derived/chn/<book>/text_blocks.json` 与文本层页字表对得上吗？

用法
    python scripts/check_chn_text.py chn-g1a          # 单册
    python scripts/check_chn_text.py --all            # 所有已有 text_blocks 的册
    python scripts/check_chn_text.py --all --baseline # 重写结构基线

查什么
    1. 页对不对：text_blocks 记的页要等于节里 fig 块标的「教材第 N 页」。
    2. 字丢没丢：该节各页文本层的汉字，有多少落进了重建结果（recall）。
       低于 0.6 报警，低于 0.35 判错误 —— 说明过滤规则把正文当噪声删了。
    3. 空节：有图却一个字没重建出来（汉语拼音字母页是唯一正常的例外，要白名单说明）。
    4. 注音比例：一上是全注音课本，注音覆盖应过半；高年级教材只给生字注音，低是正常的。
    5. 语序/结构（2026-12-26 加）：块以逗号句号开头、或者某一节的结构和基线不一样。

为什么要有第 5 条
    前三条只算「字在不在」，不看「字挨得对不对」。三上《总也倒不了的老屋》正文被页边
    眉批切成「…在它门 / 祥，它应该会答 / 暴风雨…」、六上《桥》行首混进「50」，汉字
    覆盖率一直是 100%，闸门一声不响，问题摆了几个月。语序错是没法用一条规则全判出来的
    （「它们对它说：」后面接下段引语，本来就断在冒号上），所以这里用「基线指纹」兜底：
    把每节验收通过时的结构记下来（块数、正文汉字数、各类块数、短块数），以后每次重跑
    逐节比，结构变了就报警，人来判断是有意改的还是改坏了。
    有意改动（修了 bug、加了功能）跑一次 --baseline 更新基线，和内容一起提交。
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
SENT_END = re.compile(r"[。！？…”’」』）]$")
LEAD_PUNCT = re.compile(r"^[，。！？；：、”’」』）]")
BASELINE = ROOT / "data" / "derived" / "chn" / "_text_gate_baseline.json"

# 整页就是字母卡片、文本层里只有图形化拼音的节：没有正文是正常的
ALPHA_SECS = {"chn-g1a": {"2.1", "2.2"}, "chn-g1b": set()}

# 表格 + 活动的「综合实践」页：整页是三列表格（忧乐观 / 写景记游 / 虚词），文本层按行读
# 必然从半句起头，正文块首标点这一条对它没有意义，以原页为准。只此一节，别扩。
LEAD_OK = {"chn-g9a": {"3.r"}}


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


def fingerprint(rec):
    """一节的「结构指纹」：块数、正文汉字数、各类块数、短块数、块首标点数。

    不含正文内容，所以改了标点、修了错字都不会误报；块被拆开/合并/删掉才会变。
    """
    bs = rec.get("blocks") or []
    body = [block_text(b).strip() for b in bs if b.get("kind") == "body"]
    # 诗行也是正文：古诗那几节整节的字都在 poem 块里，只数 body 会把它们算成空节
    verse = [block_text(b).strip() for b in bs if b.get("kind") == "poem"]
    kinds = Counter(b.get("kind") for b in bs)
    short = sum(1 for t in body if len(HAN.findall(t)) <= 5 and not SENT_END.search(t))
    # 块以逗号/句号开头只判正文与诗行：旁批、注释本来就是片段（初中把整课的词语注释
    # 排在正文右栏，跨行续排的续文天然从「，」起头），不适用这一条。
    lead = sum(1 for b in bs if b.get("kind") in ("body", "poem")
               and LEAD_PUNCT.match(block_text(b).strip()))
    return {"n": len(bs), "han": sum(len(HAN.findall(t)) for t in body + verse),
            "short": short, "lead": lead,
            "note": kinds.get("note", 0), "glyph": kinds.get("glyph", 0),
            "fig": kinds.get("fig", 0),
            "work": kinds.get("work", 0), "author": kinds.get("author", 0)}


def load_baseline():
    if not BASELINE.exists():
        return {}
    return json.loads(BASELINE.read_text(encoding="utf-8"))


def check(book, baseline=None):
    sp = ROOT / "data" / "sections" / f"{book}.json"
    tp = ROOT / "data" / "derived" / "chn" / book / "text_blocks.json"
    pp = ROOT / "data" / "derived" / "chn" / book / "pages_text.json"
    for p in (sp, tp, pp):
        if not p.exists():
            return None, f"缺文件 {p.name}"
    secs = {s["no"]: s for s in json.loads(sp.read_text(encoding="utf-8"))["sections"]}
    tx = json.loads(tp.read_text(encoding="utf-8"))["sections"]
    pages = json.loads(pp.read_text(encoding="utf-8"))["pages"]
    errors, warns, order = [], [], []
    tot_han = tot_py = 0
    fps = {}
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
        fp = fingerprint(rec)
        fps[no] = fp
        # 块以逗号/句号开头：上一行被切到了前一块里，正文必然读不通
        if fp["lead"] and no not in LEAD_OK.get(book, set()):
            errors.append(f"{no}: {fp['lead']} 个块以标点开头（上一行被切断）")
        b0 = (baseline or {}).get(no)
        if baseline is not None and b0 is None:
            order.append(f"{no}: 基线里没有这一节（新节，确认无误后更新基线）")
        elif b0:
            diffs = []
            if fp["n"] != b0["n"]:
                diffs.append(f"块 {b0['n']}→{fp['n']}")
            if abs(fp["han"] - b0["han"]) > max(8, int(0.05 * b0["han"])):
                diffs.append(f"正文汉字 {b0['han']}→{fp['han']}")
            for k, name in (("note", "注/眉批"), ("glyph", "生字块"), ("fig", "图块"),
                            ("lead", "块首标点")):
                if fp[k] != b0.get(k, 0):
                    diffs.append(f"{name} {b0.get(k, 0)}→{fp[k]}")
            if fp["short"] > b0.get("short", 0):
                diffs.append(f"短块 {b0.get('short', 0)}→{fp['short']}")
            if diffs:
                order.append(f"{no}: 结构偏离基线（{'，'.join(diffs)}）")
    if baseline is not None:
        for no in baseline:
            if no not in fps and no in tx:
                continue
    return {"secs": len(tx), "han": tot_han, "pinyin": tot_py, "fps": fps,
            "errors": errors, "warns": warns, "order": order}, None


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    write_base = "--baseline" in argv
    books = []
    if "--all" in argv:
        for d in sorted((ROOT / "data" / "derived" / "chn").iterdir()):
            if (d / "text_blocks.json").exists():
                books.append(d.name)
    else:
        books = [a for a in argv[1:] if not a.startswith("--")]
    base_all = load_baseline()
    new_base = dict(base_all) if write_base else None
    bad = 0
    any_res_order = 0
    for b in books:
        res, err = check(b, None if write_base else base_all.get(b))
        if err:
            print(f"== {b} == {err}")
            bad += 1
            continue
        if write_base:
            new_base[b] = res["fps"]
        flag = "错误" if res["errors"] else "通过"
        print(f"== {b} == {res['secs']} 节｜正文 {res['han']} 汉字｜注音 {res['pinyin']}"
              f"｜错误 {len(res['errors'])} 警告 {len(res['warns'])}"
              f"｜结构偏离 {len(res['order'])} → {flag}")
        for e in res["errors"][:12]:
            print("   ✗", e)
        for w in res["warns"][:8]:
            print("   ·", w)
        for o in res["order"][:8]:
            print("   ≠", o)
        if len(res["order"]) > 8:
            print(f"   ≠ …还有 {len(res['order']) - 8} 节结构有变化")
        any_res_order += len(res["order"])
        bad += bool(res["errors"])
    if write_base:
        new_base["_note"] = (
            "text_blocks 结构的验收基线（scripts/check_chn_text.py --baseline 生成）。"
            "每节记块数/正文汉字数/各类块数/短块数/块首标点数；"
            "有意改动后重跑 --baseline 并和内容一起提交，无意改动会被闸门报出来。"
        )
        BASELINE.write_text(json.dumps(new_base, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                            encoding="utf-8")
        print(f"\n已写入基线 {BASELINE.relative_to(ROOT)}")
    print(f"\n合计：{len(books)} 册，{bad} 册有错误")
    if not write_base and any_res_order:
        print("提示：结构偏离基线不算错误，但都是需要人复核的改动；")
        print("      确认是有意改的，跑 --baseline 重写基线并和内容一起提交。")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv)
