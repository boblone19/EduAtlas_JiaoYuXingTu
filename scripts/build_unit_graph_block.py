# -*- coding: utf-8 -*-
"""A1（D-327）：把 clean 图按「单元」聚合一份，给册页用。

为什么要有这一步：map3d-pair 的星团卡早就答得出「这一团先会哪个团、解锁哪个团」（D-309），
但册页（output/web/math/<book>/）读的是 data/knowledge，一个字都不提图——同一条事实两个入口，
只有图那一边有。这里把同一份边算成单元级聚合，落成 JSON 给册页内联。

口径与 build_pair.build_cn() 保持一致（同一份 clean 图、同一条「只记一个方向」的规矩）：
  一条点边 a → b（a 是先修），若两点不同单元，就记成上游团 → 下游团 一行；
  同一对团只留一行，n 记条数，w 取最强（hard=2 / soft=1），留一条代表边（人看的那条 reason）。
不许在这里另算一套强度，也不许把团内的边往团间搬。

产物：data/derived/unit_graph_block.json
      {version, note, units:{unit_id:{n, sup, supNames, inUnit, cp[], co[]}}}
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subjects                                              # noqa: E402
CLEAN = os.path.join(ROOT, "data", "derived", "unlock_edges_clean.json")
CONC = [os.path.join(ROOT, "data", "derived", "concepts.json"),
        os.path.join(ROOT, "data", "derived", "concepts_supplement.json"),
        os.path.join(ROOT, "data", "derived", "concepts_chem.json"),
        # 物理点层（D-337）
        os.path.join(ROOT, "data", "derived", "concepts_phy.json")]
OUT = os.path.join(ROOT, "data", "derived", "unit_graph_block.json")

CN = "一二三四五六七八九"


def WF(w):
    """强度：clean 图里写的是 'hard'/'soft'，也有少量旧边写成 2/1，统一折成 2/1。
    2=硬、1=软，跟 map3d-pair 的 cp/co 用同一套数。"""
    if isinstance(w, (int, float)):
        return int(w)
    return 2 if str(w).strip().lower() in ("hard", "2") else 1


def book_label(bid, grade, sem):
    """册标签：跟页面上的写法一致（「七年级 上」）。湖南版之类带后缀的照后缀走。

    D-735：高中册（math-a-*）的 grade 可能缺省，缺省按高一（10）算；10–12 年级写「高一/高二/高三」，
    不写「10 年级」——站上高中册一律用高一/高二/高三这套叫法。
    """
    grade = grade or 10
    if 1 <= grade <= 9:
        g = CN[grade - 1] + "年级"
    elif 10 <= grade <= 12:
        g = ("高一", "高二", "高三")[grade - 10]
    else:
        g = str(grade) + "年级"
    return g + (" 上" if sem == "a" else " 下")


def load_points():
    pts = []
    for p in CONC:
        pts.extend(json.load(io.open(p, encoding="utf-8"))["concepts"])
    meta = {}
    for p in pts:
        meta[p["id"]] = {
            "unit_id": p.get("unit_id"),
            "key": ukey(p["book_id"], p.get("unit_id"), p.get("unit_index")),
            "unit_name": p.get("unit_name") or "",
            "bk": book_label(p["book_id"], p["grade"], p["semester"]),
            "book_id": p["book_id"],
            "unit_index": p.get("unit_index"),
            "name": p["name"],
            "sup": p["id"].startswith("c:sup-"),
        }
    return meta


def ukey(book_id, unit_id, unit_index):
    """单元键：有 unit_id 就用它（数学 / 英语），语文的 unit_id 是 null，退回「册#第N单元」。
    语文册页左栏的单元号就是 u1..uN，所以这个键在页面上能直接对起来（见 build_web.py）。"""
    if unit_id:
        return unit_id
    return "%s#u%s" % (book_id, unit_index)


def uprm(unit_id, unit_index):
    """页面参数：那一页 ?u= 后面写的东西。数学 / 英语就是 unit_id，语文是 u1..uN。
    跨册链接只靠这一行的键，页面这边读的是同一套（app.js / math.html / en.html 都认 ?u=）。"""
    if unit_id:
        return unit_id
    return None if unit_index is None else "u%s" % unit_index


def main():
    meta = load_points()
    # 哪些册真有册页：以科目注册表为准（data/subjects.json 的 cards[].books）。
    # 湘教版那几册（math-g8a-hn / math-g8b-hn）的少数点也在图上，但站点没有它们的册页，
    # 链过去就是死链——所以这类目标只写「哪一册 · 哪个单元」，不做链接（行上 pg=0 记下来）。
    PAGED = set(subjects.all_books())
    # 借湘教版单列的那一页（math-g9b-hn）是 build_math_web 里 HN_BOOKS 单独出的页，注册表没登记它，
    # 但页是真的有——不加进来就会把好好的链接当死链。册清单仍只在两处：注册表 + 这个 HN_BOOKS。
    try:
        import build_math_web as _BM
        PAGED |= set(_BM.HN_BOOKS)
    except Exception:                                       # noqa: BLE001
        pass
    clean = json.load(io.open(CLEAN, encoding="utf-8"))
    edges = clean["edges"]

    units = {}
    u_bk, u_un = {}, {}
    u_bid, u_prm = {}, {}                  # 跨册链接要用的两点：哪一册、那一页 ?u= 写什么
    for pid, m in meta.items():
        uid = m["key"]
        if not uid:
            continue
        u_bk.setdefault(uid, m["bk"])
        u_un.setdefault(uid, m["unit_name"])
        u_bid.setdefault(uid, m["book_id"])
        u_prm.setdefault(uid, uprm(m["unit_id"], m["unit_index"]))
        u = units.setdefault(uid, {"n": 0, "sup": 0, "supNames": [], "inUnit": 0,
                                   "cp": [], "co": []})
        u["n"] += 1
        if m["sup"]:
            u["sup"] += 1
            u["supNames"].append(m["name"])

    agg = {}
    for e in edges:
        ma, mb = meta.get(e["a"]), meta.get(e["b"])
        if not ma or not mb:
            continue
        ua, ub = ma["key"], mb["key"]
        if not ua or not ub or "#uNone" in ua or "#uNone" in ub:
            continue
        if ua == ub:
            units[ua]["inUnit"] += 1
            continue
        k = (ua, ub)
        cur = agg.get(k)
        if cur is None:
            agg[k] = {"uid": ub, "bk": mb["bk"], "un": mb["unit_name"],
                      "pg": 1 if mb["book_id"] in PAGED else 0,
                      "bid": mb["book_id"] if mb["book_id"] in PAGED else "",
                      "prm": (u_prm.get(ub) or "") if mb["book_id"] in PAGED else "",
                      "n": 1, "w": WF(e["w"]),
                      "why": e.get("reason") or "",
                      "pa": meta[e["a"]]["name"], "pb": meta[e["b"]]["name"]}
        else:
            cur["n"] += 1
            if WF(e["w"]) > cur["w"]:       # 强度取最强；换代表边，reason 跟着换
                cur["w"] = WF(e["w"])
                cur["why"] = e.get("reason") or ""
                cur["pa"], cur["pb"] = meta[e["a"]]["name"], meta[e["b"]]["name"]

    for (ua, ub), v in agg.items():
        if ua in units:
            units[ua]["co"].append(dict(v))                    # 我 → 下游（解锁）
        if ub in units:
            _ok = u_bid.get(ua, "") in PAGED
            units[ub]["cp"].append(dict(v, uid=ua,
                                        bk=u_bk.get(ua, ""), un=u_un.get(ua, ""),
                                        pg=1 if _ok else 0,
                                        bid=u_bid.get(ua, "") if _ok else "",
                                        prm=(u_prm.get(ua) or "") if _ok else ""))
    for u in units.values():
        for r in u["cp"]:
            r.setdefault("bk", u_bk.get(r["uid"], ""))
            r.setdefault("un", u_un.get(r["uid"], ""))
            r.setdefault("pg", 0)
            r.setdefault("bid", "")
            r.setdefault("prm", "")
        u["cp"].sort(key=lambda x: (-x["w"], -x["n"], x["uid"]))
        u["co"].sort(key=lambda x: (-x["w"], -x["n"], x["uid"]))

    payload = {
        "version": "1",
        "note": "由 scripts/build_unit_graph_block.py 从 unlock_edges_clean.json 现算生成；"
                "数字不要手改。a=先修，b=依赖方；cp=先会，co=解锁；w 2=硬 1=软。",
        "units": units,
    }
    json.dump(payload, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    hard = sum(1 for e in edges if WF(e["w"]) == 2)
    cross = sum(v["n"] for v in agg.values())
    with_cp = sum(1 for u in units.values() if u["cp"])
    with_co = sum(1 for u in units.values() if u["co"])
    print("单元图谱块：%d 个单元（先会 %d / 解锁 %d），跨团边 %d 行，点边 %d（hard %d）"
          % (len(units), with_cp, with_co, len(agg), len(edges), hard))
    print("产物：%s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())



