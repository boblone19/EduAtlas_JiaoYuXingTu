# -*- coding: utf-8 -*-
"""A3（D-327）闸门：册页里的图谱块必须与 data/derived/unit_graph_block.json 逐单元一致。

为什么单开一道闸门：这一块数字是「册页从图里抄来的」，抄一次没问题，抄一百册就会漂——
比如改了 l2_edges 却没重跑 build_unit_graph_block，或者册页用了旧的单元表。
这里只做确定性比对，不判断语义：
  1. 每册页面必须能抽出 <script id="ugraph"> 的 JSON（抽不出就是构建没注入）；
  2. 页面里出现的单元集合 == 该册 knowledge_index.json 里有知识点的单元集合（少一个就是漏抄）；
  3. 每个单元的四组数字（n / sup / inUnit / cp 条数 / co 条数 / 强度分布）必须与聚合文件完全一致。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK = os.path.join(ROOT, "data", "derived", "unit_graph_block.json")
KDIR = os.path.join(ROOT, "data", "derived", "math")
WEB = os.path.join(ROOT, "output", "web", "math")
RE = re.compile(r'<script id="ugraph" type="application/json">(.*?)</script>', re.S)


def num(u):
    return (u.get("n", 0), u.get("sup", 0), u.get("inUnit", 0),
            len(u.get("cp") or []), len(u.get("co") or []),
            sum(1 for x in u.get("cp") or [] if int(x.get("w", 1)) >= 2),
            sum(1 for x in u.get("co") or [] if int(x.get("w", 1)) >= 2))


def main():
    block = json.load(io.open(BLOCK, encoding="utf-8"))["units"]
    books = sorted(b for b in os.listdir(WEB) if os.path.isdir(os.path.join(WEB, b)))
    errs, pages, units_ok = [], 0, 0
    for b in books:
        page = os.path.join(WEB, b, "index.html")
        idx = os.path.join(KDIR, b, "knowledge_index.json")
        if not os.path.exists(page) or not os.path.exists(idx):
            continue
        pages += 1
        html = io.open(page, encoding="utf-8").read()
        m = RE.search(html)
        if not m:
            errs.append("%s：页面里没有 ugraph 块（构建没注入）" % b)
            continue
        try:
            got = json.loads(m.group(1))
        except Exception as ex:                       # noqa: BLE001
            errs.append("%s：ugraph JSON 解析失败 %s" % (b, ex))
            continue
        want_units = {u["unit_id"] for u in json.load(io.open(idx, encoding="utf-8"))["units_detail"]
                      if u.get("stats", {}).get("topic") or u.get("stats", {}).get("section")}
        want_units &= set(block.keys())
        missing = want_units - set(got.keys())
        extra = set(got.keys()) - set(block.keys())
        if missing:
            errs.append("%s：漏 %d 个单元（例 %s）" % (b, len(missing), sorted(missing)[0]))
        if extra:
            errs.append("%s：多出 %d 个不在聚合文件里的单元（例 %s）"
                        % (b, len(extra), sorted(extra)[0]))
        for uid, gu in got.items():
            if uid not in block:
                continue
            if num(gu) != num(block[uid]):
                errs.append("%s %s：数字漂了 页 %s ≠ 图 %s"
                            % (b, uid, num(gu), num(block[uid])))
            else:
                units_ok += 1
    print("A10 图页对齐：%d 册页面 · %d 个单元逐条比对 · 问题 %d" % (pages, units_ok, len(errs)))
    for e in errs[:10]:
        print("   ", e)
    if errs:
        print("停：先跑 build_unit_graph_block.py 再重跑册页；数字不许手改。")
        sys.exit(1)


if __name__ == "__main__":
    main()

