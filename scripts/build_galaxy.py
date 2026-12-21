# -*- coding: utf-8 -*-
"""生成 output/web/map3d.html —— 三科概念的"星系星图"（主图）

D-144：星系版升为主图，V 形锥体退场（`build_map3d.py` → `map3d-cone.html`）。
D-150：隐喻升 v2，"星桥"改名"旋臂"、"星轨"改名"递进星桥"（语义与画法见 docs/galaxy-design.md）。
`map.html` / `chnmap.html` / `enmap.html` 里的「三科星图」指向的就是 map3d.html，
所以产物必须落在这里；`map3d-galaxy.html` 只留一张跳转页，免得旧链接 404。

本脚本现在把数据组装抽成 `build_payload()`，`build_pair.py` 直接 import 它拿数据，
**不再读 map3d.html 里内联的 payload**（这样单页 HTML 删了也不影响星系群构建）。

层级（只立数据支持得住的那几层）：
  大星云 = 科目（3）
  星环   = 册（12）
  子星云 = 单元（math 102 / chn / en）
  恒星   = 单元目标里的核心概念（math concept；chn reading/writing；en function）
  行星   = 技能（math skill）
  小行星 = activity / review / other
  彗星   = 例题、做一做（只有计数，没有题目级数据）
  引力   = unlock_edges.json 的先修边（628 条）
  旋臂   = process_layer 的 12 条过程能力 × 册（键名仍叫 bridges，保持数据契约不变）
  递进星桥 = chains.json 的 23 条主题链，挂在"单元"上（键名仍叫 chains）

数据里没有、所以不假装有的：
  · 考点 / 经典题型 / 易错：没有题目级标注，只有例 424 / 做一做 716 的计数
  · 概念级的跨学科联动：没有，旋臂只能到"册 ↔ 能力"
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
DER = os.path.join(ROOT, "data", "derived")

LAYERS = [(1, "a"), (1, "b"), (2, "a"), (2, "b"), (3, "a"), (3, "b"),
          (4, "a"), (4, "b"), (5, "a"), (5, "b"), (6, "a"), (6, "b")]
LABEL = ["%d%s" % (g, "上" if s == "a" else "下") for g, s in LAYERS]
LIDX = {k: i for i, k in enumerate(LAYERS)}

KIND = {
    "math": {"concept": 0, "skill": 1, "activity": 2, "review": 2},
    "chn": {"reading": 0, "writing": 0, "other": 2},
    "en": {"function": 0},
}


def load(name):
    return json.load(open(os.path.join(DER, name), encoding="utf-8"))


def unit_key(c):
    if c["subject"] == "math" or c.get("unit_id"):
        return c.get("unit_id") or (c["book_id"] + "|" + (c.get("unit_name") or ""))
    return c["book_id"] + "|" + (c.get("unit_name") or "全册")


def build_payload():
    cs = [c for c in load("concepts.json")["concepts"]
          if c["grade"] and c["semester"] in ("a", "b")]
    for c in load("concepts_supplement.json")["concepts"]:
        c = dict(c)
        c["sup"] = True
        cs.append(c)
    cs.sort(key=lambda c: (LIDX[(c["grade"], c["semester"])], c.get("unit_index") or 0, c["id"]))

    # ---- 单元 ----
    units, uk2i = [], {}
    for c in cs:
        k = (c["subject"], unit_key(c))
        if k not in uk2i:
            uk2i[k] = len(units)
            units.append({"s": c["subject"], "li": LIDX[(c["grade"], c["semester"])],
                          "name": c.get("unit_name") or LABEL[LIDX[(c["grade"], c["semester"])]],
                          "bid": c["book_id"], "n": 0, "ex": 0, "pr": 0})
        units[uk2i[k]]["n"] += 1

    # ---- 例题 / 做一做（只有数学有知识点文件）----
    drill = collections.defaultdict(lambda: {"ex": 0, "pr": 0})
    mdir = os.path.join(DER, "math")
    for book in sorted(os.listdir(mdir)):
        kdir = os.path.join(mdir, book, "knowledge")
        if not os.path.isdir(kdir):
            continue
        for fn in sorted(os.listdir(kdir)):
            if not fn.endswith(".json"):
                continue
            d = json.load(open(os.path.join(kdir, fn), encoding="utf-8"))
            uid = d.get("unit_id") or fn[:-5]
            t = collections.Counter(p["type"] for p in d.get("points", []))
            drill[uid]["ex"] += t.get("example", 0)
            drill[uid]["pr"] += t.get("practice", 0)
    for c in cs:
        if c["subject"] == "math" and c.get("unit_id") in drill:
            u = units[uk2i[("math", c["unit_id"])]]
            u["ex"], u["pr"] = drill[c["unit_id"]]["ex"], drill[c["unit_id"]]["pr"]

    # ---- 星点 ----
    pts, id2i = [], {}
    for c in cs:
        ui = uk2i[(c["subject"], unit_key(c))]
        name = c["name"]
        pts.append({"u": ui, "s": c["subject"], "k": KIND[c["subject"]].get(c["type"], 2),
                    "n": name, "p": c.get("printed_page"), "i": c["id"],
                    "cl": [x for x in (c.get("clauses") or []) if x and x != name][:4]})
        id2i[c["id"]] = len(pts) - 1

    # ---- 引力：先修边 ----
    unlock = load("unlock_edges.json")
    pre, miss = [], 0
    for e in unlock["edges"]:
        a, b = id2i.get(e["a"]), id2i.get(e["b"])
        if a is None or b is None:
            miss += 1
            continue
        pre.append([a, b, 1 if e["w"] == "hard" else 0, e.get("dup", 1)])

    # ---- 递进星桥：主题链（原"星轨"）----
    chains = []
    for t in load("chains.json")["themes"]:
        us = [uk2i[("math", it["u"])] for it in t["items"] if ("math", it["u"]) in uk2i]
        if len(us) >= 2:
            chains.append({"name": t["name"], "n": len(us), "us": us})

    # ---- 旋臂：过程能力 × 册（原"星桥"）----
    pl = load("process_layer.json")
    bn2li = {b["name"]: LIDX[(b["grade"], b["semester"])] for b in pl["books"]}
    bridges = []
    for L in pl["layers"]:
        per = {}
        for bn, cnt in (L.get("pages") or {}).items():
            if cnt and bn in bn2li:
                per[str(bn2li[bn])] = cnt
        if per:
            bridges.append({"k": L["key"], "name": L["name"], "desc": L["desc"],
                            "per": per, "total": L.get("total", 0)})

    sub = collections.Counter(p["s"] for p in pts)
    # 年级 ↔ 年龄对照（用户口径），只用来和 Marble 的年龄轴对读，不参与任何判定
    age = {}
    try:
        for b in load("grade_age.json")["books"]:
            age[b["li"]] = b["age"]
    except Exception:
        pass
    return {
        "books": [{"li": i, "label": LABEL[i], "age": age.get(i, "")} for i in range(12)],
        "units": units, "pts": pts, "pre": pre, "chains": chains, "bridges": bridges,
        "stats": {"pts": len(pts), "units": len(units), "pre": len(pre), "preMiss": miss,
                  "chains": len(chains), "bridges": len(bridges),
                  "math": sub.get("math", 0), "chn": sub.get("chn", 0), "en": sub.get("en", 0),
                  "star": sum(1 for p in pts if p["k"] == 0),
                  "planet": sum(1 for p in pts if p["k"] == 1),
                  "dwarf": sum(1 for p in pts if p["k"] == 2),
                  "ex": sum(u["ex"] for u in units), "pr": sum(u["pr"] for u in units)},
    }


def main():
    payload = build_payload()

    tpl = open(os.path.join(ROOT, "web", "templates", "map3d.html"), encoding="utf-8").read()
    out = os.path.join(ROOT, "output", "web", "map3d.html")
    open(out, "w", encoding="utf-8").write(
        tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False)))

    # 旧链接（原型期的 map3d-galaxy.html）留一张跳转页，别让书签和旧标签页 404
    stub = os.path.join(ROOT, "output", "web", "map3d-galaxy.html")
    open(stub, "w", encoding="utf-8").write(
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<title>星系星图已并入主图</title>'
        '<meta http-equiv="refresh" content="0;url=map3d.html">'
        '<style>html,body{height:100%;margin:0;background:#05070f;color:#9fb6e8;'
        'font:14px/1.8 "PingFang SC","Microsoft YaHei",system-ui;display:grid;place-items:center;text-align:center}'
        'a{color:#7fc0ff}</style></head><body><div>'
        '<p>星图已升为星系版，正在跳转……</p>'
        '<p><a href="map3d.html">手动进入 map3d.html</a></p>'
        '</div></body></html>')

    st = payload["stats"]
    print("星点 %d（恒星 %d / 行星 %d / 小行星 %d）| 单元 %d | 引力边 %d（落空 %d）| 递进星桥 %d | 旋臂 %d" % (
        st["pts"], st["star"], st["planet"], st["dwarf"], st["units"], st["pre"], st["preMiss"],
        st["chains"], st["bridges"]))
    print("例题 %d / 做一做 %d | 三科 %d/%d/%d | 写出 %s (%d 字节)" % (
        st["ex"], st["pr"], st["math"], st["chn"], st["en"], out, os.path.getsize(out)))
    print("旧路径 map3d-galaxy.html 已重写为跳转页")


if __name__ == "__main__":
    main()
