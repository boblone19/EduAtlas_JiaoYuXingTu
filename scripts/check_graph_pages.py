# -*- coding: utf-8 -*-
"""A10（D-327 / D-328）闸门：册页里的图谱块必须与 data/derived/unit_graph_block.json 逐单元一致。

三科的键不一样，这里统一成「页面键 → 聚合键」再比：
  数学 / 英语：concept 有 unit_id，页面单元也叫 unit_id，两边同名；
  语文：concept 没有 unit_id，聚合键是「册#第N单元」，页面左栏的单元号是 u1..uN。

只做确定性比对，不判语义：
  1. 每页必须能抽出 <script id="ugraph"> 的 JSON（抽不出就是构建没注入）；
  2. 聚合文件里属于这一册的每个单元，页面必须都有，且数字完全一致；
  3. 页面里不许出现聚合文件里没有的单元（多抄）。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK = os.path.join(ROOT, "data", "derived", "unit_graph_block.json")
WEB = {"math": os.path.join(ROOT, "output", "web", "math"),
       "chn": os.path.join(ROOT, "output", "web", "chn"),
       "en": os.path.join(ROOT, "output", "web", "en"),
       # 化学（D-336）：页面键就是 unit_id，接法与数学/英语相同
       "chem": os.path.join(ROOT, "output", "web", "chem"),
       # 物理（D-337）：同上，键 = unit_id（phy-g8a-u1 这种）
       "phy": os.path.join(ROOT, "output", "web", "phy")}
RE = re.compile(r'<script id="ugraph" type="application/json">(.*?)</script>', re.S)
# A11（D-342）：双星系图的引力必须与 clean 图同一份。图页的点在页面上换了 id（语文小学是
# ug.chn-<册>.u<单元>.<序>），所以比对时先做别名，再断言「能接的边一条都不许少」。
PAIR = os.path.join(ROOT, "output", "web", "map3d-pair.html")
CLEAN = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
PRX = re.compile(r"const DATA = (\{.*?\});\n", re.S)
CRX = re.compile(r"^c:(chn-g\d[ab])-u(\d+)-i(\d+)$")


def pair_alias(pid):
    m = CRX.match(pid or "")
    return "ug.%s.u%s.%s" % (m.group(1), m.group(2), m.group(3)) if m else pid


def _pix(pid, id2i):
    """先认原 id（知识点层已按 clean 图的 id 上星），认不出再走语文目标层别名。"""
    if pid in id2i:
        return id2i[pid]
    return id2i.get(pair_alias(pid))


def check_pair():
    """返回 (图上引力度数, clean 图能接的边数, 缺口列表)。缺口非空就是图页静默丢了引力。"""
    if not (os.path.exists(PAIR) and os.path.exists(CLEAN)):
        return 0, 0, []
    m = PRX.search(io.open(PAIR, encoding="utf-8").read())
    if not m:
        return 0, 0, ["map3d-pair：找不到 DATA 数据块"]
    g = json.loads(m.group(1))["gal"][0]
    id2i = {p["id"]: i for i, p in enumerate(g["pts"]) if p.get("id")}
    have = {(e[0], e[1]) for e in g["edges"]}
    need = 0
    gaps = []
    for e in json.load(io.open(CLEAN, encoding="utf-8"))["edges"]:
        ia, ib = _pix(e["a"], id2i), _pix(e["b"], id2i)
        if ia is None or ib is None:
            continue                      # 端点不在这张图上（跨学段 / 无知识点层），不算丢
        need += 1
        if (ia, ib) not in have:
            gaps.append("%s → %s" % (e["a"], e["b"]))
    return len(g["edges"]), need, gaps



def num(u):
    return (u.get("n", 0), u.get("sup", 0), u.get("inUnit", 0),
            len(u.get("cp") or []), len(u.get("co") or []),
            sum(1 for x in u.get("cp") or [] if int(x.get("w", 1)) >= 2),
            sum(1 for x in u.get("co") or [] if int(x.get("w", 1)) >= 2))


_PK = {}


def page_keys(sub, book):
    """目标页 ugraph 块里的键集合；页不存在或没注入块就返回 None。
    跨册链接（D-329）落到哪，全靠这里对一次——链到空页比不链更糟。"""
    key = (sub, book)
    if key in _PK:
        return _PK[key]
    path = os.path.join(WEB[sub], book, "index.html")
    val = None
    if os.path.exists(path):
        m = RE.search(io.open(path, encoding="utf-8").read())
        if m:
            try:
                val = set(json.loads(m.group(1)))
            except Exception:                      # noqa: BLE001
                val = None
    _PK[key] = val
    return val


def main():
    block = json.load(io.open(BLOCK, encoding="utf-8"))["units"]
    by_book = {}
    for k in block:
        book = k.split("#")[0] if "#" in k else k.rsplit("-u", 1)[0]
        by_book.setdefault(book, set()).add(k)

    errs, rows = [], {}
    for sub, path in WEB.items():
        if not os.path.isdir(path):
            continue
        books = sorted(b for b in os.listdir(path)
                       if os.path.isdir(os.path.join(path, b)) and b.startswith(sub))
        ok = 0
        for b in books:
            page = os.path.join(path, b, "index.html")
            if not os.path.exists(page):
                continue
            html = io.open(page, encoding="utf-8").read()
            want = by_book.get(b, set())
            # 图里没有这一册的点（初中语文只抽结构、没有知识点层）就不该有这一块，跳过
            if not want:
                continue
            m = RE.search(html)
            if not m:
                errs.append("%s/%s：页面里没有 ugraph 块（构建没注入）" % (sub, b))
                continue
            try:
                got = json.loads(m.group(1))
            except Exception as ex:                    # noqa: BLE001
                errs.append("%s/%s：ugraph JSON 解析失败 %s" % (sub, b, ex))
                continue
            want = by_book.get(b, set())
            pk = {}
            for k in want:
                pk[k.split("#", 1)[1] if "#" in k else k] = k
            missing = set(pk) - set(got)
            extra = set(got) - set(pk)
            if missing:
                errs.append("%s/%s：图上有的 %d 个单元页上缺（例 %s）"
                            % (sub, b, len(missing), sorted(missing)[0]))
            if extra:
                errs.append("%s/%s：页上多出 %d 个图上没有的单元（例 %s）"
                            % (sub, b, len(extra), sorted(extra)[0]))
            for p, bk in pk.items():
                if p not in got:
                    continue
                if num(got[p]) != num(block[bk]):
                    errs.append("%s/%s %s：数字漂了 页 %s ≠ 图 %s"
                                % (sub, b, p, num(got[p]), num(block[bk])))
                else:
                    ok += 1
        rows[sub] = (len(books), ok)

    # 跨册链接（D-329）：每一条「先会 / 解锁」都带 bid + prm，链过去的那一页必须真有这个单元。
    # 只对落点做确定性检查，不管文案；页缺失、没注入块、键对不上，都算错。
    # pg=0 = 目标册在站点没有册页（湘教版那几册），这类只写「哪一册 · 哪个单元」不做链接，不算错。
    links = text_only = 0
    for k, u in block.items():
        sub = k.split("-", 1)[0]
        if sub not in WEB:
            continue
        for side in ("cp", "co"):
            for r in u.get(side) or []:
                if not r.get("pg"):
                    text_only += 1
                    continue
                if not (r.get("bid") and r.get("prm")):
                    errs.append("%s：%s 里「%s」有册页却没给 bid/prm（聚合脚本漏字段）"
                                % (k, side, r.get("uid")))
                    continue
                pk = page_keys(sub, r["bid"])
                if pk is None:
                    errs.append("%s → %s：目标页不存在或没有 ugraph 块" % (k, r["bid"]))
                elif r["prm"] not in pk:
                    errs.append("%s → %s：目标页没有单元 %s（链接会落空）"
                                % (k, r["bid"], r["prm"]))
                else:
                    links += 1

    print("A10 图页对齐：数学 %d 册/%d 单元 · 语文 %d 册/%d 单元 · 英语 %d 册/%d 单元 · "
          "化学 %d 册/%d 单元 · 物理 %d 册/%d 单元 · 跨册链接 %d 条（%d 条目标册无册页只写文字）· 问题 %d"
          % (rows.get("math", (0, 0)) + rows.get("chn", (0, 0)) + rows.get("en", (0, 0))
             + rows.get("chem", (0, 0)) + rows.get("phy", (0, 0))
             + (links, text_only, len(errs))))
    for e in errs[:12]:
        print("   ", e)

    # A11（D-342）：双星系图的引力与 clean 图逐条比，端点不在这张图上的不算丢。
    pn, pneed, pgaps = check_pair()
    print("A11 图卡引力：图上 %d 条 · clean 图能接 %d 条 · 缺 %d 条" % (pn, pneed, len(pgaps)))
    for e in pgaps[:6]:
        print("   ", e)
    if pgaps:
        errs.append("map3d-pair：%d 条 clean 边没接上图" % len(pgaps))

    if errs:
        print("停：先跑 build_unit_graph_block.py 再重跑册页；数字不许手改。")
        sys.exit(1)


if __name__ == "__main__":
    main()
