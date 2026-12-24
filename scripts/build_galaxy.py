# -*- coding: utf-8 -*-
"""生成 output/web/_legacy/map3d.html —— 三科概念的"星系星图"（人教版单盘 · 参照系）
D-152：这个单盘已退到 `output/web/_legacy/`，**对外唯一入口是 `map3d-pair.html`**（星系群）。
原 `output/web/map3d.html` 的跳转壳已收进 `_legacy/_redirects/` 存档（D-154），原地址不再存在。

D-144：星系版升为主图，V 形锥体退场（`build_map3d.py` → `map3d-cone.html`）。
D-150：隐喻升 v2，"星桥"改名"旋臂"、"星轨"改名"递进星桥"（语义与画法见 docs/galaxy-design.md）。
保留这个单盘只为一个用途：调视觉参数时的 1:1 参照（星系群页两盘并排，看不清单盘细节）。

本脚本现在把数据组装抽成 `build_payload()`，`build_pair.py` 直接 import 它拿数据，
**不再读 map3d.html 里内联的 payload**（这样单页 HTML 挪走/删掉都不影响星系群构建）。

层级（只立数据支持得住的那几层）：
  大星云 = 科目（3）+ 初中数学（D-190：同一根径向轴上多立一条，数据层 subject 不变）
  星环   = 册（18：一年级上–九年级下，半径=册次=起始年龄 6–15）
  子星云 = 单元（math 102 / chn / en）
  恒星   = 单元目标里的核心概念（math concept；chn reading/writing；en function）
  行星   = 技能（math skill）
  小行星 = activity / review / other
  彗星   = 例题、做一做（只有计数，没有题目级数据）
  引力   = unlock_edges_clean.json 的先修边（闸门洗过，见 docs/unlock-graph-audit.md）
  旋臂   = process_layer 的 12 条过程能力 × 册（键名仍叫 bridges，保持数据契约不变）
  递进星桥 = chains.json 的 23 条主题链，挂在"单元"上（键名仍叫 chains）

数据里没有、所以不假装有的：
  · 考点 / 经典题型 / 易错：没有题目级标注，只有例 424 / 做一做 716 的计数
  · 概念级的跨学科联动：没有，旋臂只能到"册 ↔ 能力"
"""
import json, os, collections
from _redirect import STUB_DIR, write_stub

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
DER = os.path.join(ROOT, "data", "derived")

# D-190：星环从 12 册扩到 18 册（一年级上–九年级下），初中数学接在同一根径向轴上。
# 只延长轴、不改学科：初中数学在视图层另立一条"大星云"，数据层 subject 仍是 math。
LAYERS = [(g, s) for g in range(1, 10) for s in ("a", "b")]
CN = "一二三四五六七八九"
LABEL = ["%s年级%s" % (CN[g - 1], "上" if s == "a" else "下") for g, s in LAYERS]
LIDX = {k: i for i, k in enumerate(LAYERS)}
PRIMARY_MAX_GRADE = 6

KIND = {
    "math": {"concept": 0, "skill": 1, "activity": 2, "review": 2},
    "chn": {"reading": 0, "writing": 0, "other": 2},
    "en": {"function": 0},
}

# 借来的证据：湘教版补充册（只抽人教没有的节）。书 id 里带 -hn 后缀。
BORROWED_BOOKS = {"math-g8a-hn", "math-g8b-hn", "math-g9b-hn"}


def nebula_of(c):
    """视图层的大星云键：学科 + 学段。数据层不动 subject（D-190）。"""
    if c["subject"] != "math":
        return c["subject"]
    return "math" if (c.get("grade") or 0) <= PRIMARY_MAX_GRADE else "math-jhs"


def load(name):
    return json.load(open(os.path.join(DER, name), encoding="utf-8"))


def unit_key(c):
    if c["subject"] == "math" or c.get("unit_id"):
        return c.get("unit_id") or (c["book_id"] + "|" + (c.get("unit_name") or ""))
    return c["book_id"] + "|" + (c.get("unit_name") or "全册")


def build_payload():
    # D-190：18 册全上（小学 12 + 初中 6）。七年级起只有数学有概念，语文英语本来就只到六年级，
    # 所以外圈会是"只有一条大星云"的窄环——那正是数据现状，不补假点。
    cs = [c for c in load("concepts.json")["concepts"]
          if c["grade"] and c["grade"] <= 9 and c["semester"] in ("a", "b")]
    for c in load("concepts_supplement.json")["concepts"]:
        c = dict(c)
        c["sup"] = True
        cs.append(c)
    cs.sort(key=lambda c: (LIDX[(c["grade"], c["semester"])], c.get("unit_index") or 0, c["id"]))

    # ---- 单元 ----
    # 英语的单元名是教材原文（What time is it?），界面要中文 → 译名表统一管，缺了就用原文
    gloss = load("en_gloss.json")
    units, uk2i = [], {}
    for c in cs:
        k = (c["subject"], unit_key(c))
        if k not in uk2i:
            uk2i[k] = len(units)
            uname = c.get("unit_name") or LABEL[LIDX[(c["grade"], c["semester"])]]
            units.append({"s": c["subject"], "li": LIDX[(c["grade"], c["semester"])],
                          "nb": nebula_of(c),
                          "br": 1 if c["book_id"] in BORROWED_BOOKS else 0,
                          "name": uname,
                          # uid 只在数学上有（unit_theme 的键）；pair 页要拿它查主题→知识域，
                          # 语文/英语按 (册, 单元名) 聚合，没有这个键就得回去猜名字
                          "uid": c.get("unit_id") or "",
                          "zh": gloss["units"].get(uname, "") if c["subject"] == "en" else "",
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
        pts.append({"u": ui, "s": c["subject"], "nb": nebula_of(c),
                    "br": 1 if c["book_id"] in BORROWED_BOOKS else 0,
                    "k": KIND[c["subject"]].get(c["type"], 2),
                    "n": name, "p": c.get("printed_page"), "i": c["id"],
                    "zh": gloss["pts"].get(c["id"], "") if c["subject"] == "en" else "",
                    "cl": [x for x in (c.get("clauses") or []) if x and x != name][:4]})
        id2i[c["id"]] = len(pts) - 1

    # ---- 引力：先修边 ----
    unlock = load("unlock_edges_clean.json")
    # 零前置点的分类（gate 里算好）：start 起点 / activity 活动课 / gap 疑似未接线
    _ep = unlock.get("entry", {})
    for p in pts:
        p["ep"] = _ep.get(p["i"])
    pre, miss = [], 0
    for e in unlock["edges"]:
        a, b = id2i.get(e["a"]), id2i.get(e["b"])
        if a is None or b is None:
            miss += 1
            continue
        pre.append([a, b, 1 if e["w"] == "hard" else 0, e.get("dup", 1)])

    # ---- 引力：英语人工种子（教材没登记英语依赖，unlock_edges.json 全是数学；见 D-157）----
    # 单独一份文件，是为了让"哪些边是数出来的、哪些是人工建的"在仓库里一眼能分开
    nseed = 0
    for e in load("en_pre_seed.json")["edges"]:
        a, b = id2i.get(e["a"]), id2i.get(e["b"])
        if a is None or b is None:
            print("  ! 英语种子边落空：%s → %s" % (e["a"], e["b"]))
            continue
        pre.append([a, b, 1 if e["w"] == "hard" else 0, 1])
        nseed += 1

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
    nb = collections.Counter(p["nb"] for p in pts)
    # 年级 ↔ 年龄对照（用户口径），只用来和 Marble 的年龄轴对读，不参与任何判定
    age = {}
    try:
        for b in load("grade_age.json")["books"]:
            age[b["li"]] = b["age"]
    except Exception:
        pass
    return {
        "books": [{"li": i, "label": LABEL[i], "age": age.get(i, "")} for i in range(len(LAYERS))],
        "units": units, "pts": pts, "pre": pre, "chains": chains, "bridges": bridges,
        "stats": {"pts": len(pts), "units": len(units), "pre": len(pre), "preMiss": miss,
                  "preSeed": nseed,
                  "chains": len(chains), "bridges": len(bridges),
                  "math": sub.get("math", 0), "chn": sub.get("chn", 0), "en": sub.get("en", 0),
                  # D-190：数学分小学/初中两段报数，"借湘教"单独报，免得混进人教版自己编的数里
                  "mathPri": nb.get("math", 0), "mathJhs": nb.get("math-jhs", 0),
                  "borrowed": sum(1 for p in pts if p["br"]),
                  "booksPri": 12, "booksJhs": 6,
                  "star": sum(1 for p in pts if p["k"] == 0),
                  "planet": sum(1 for p in pts if p["k"] == 1),
                  "dwarf": sum(1 for p in pts if p["k"] == 2),
                  "ex": sum(u["ex"] for u in units), "pr": sum(u["pr"] for u in units)},
    }


def main():
    payload = build_payload()

    tpl = open(os.path.join(ROOT, "web", "templates", "map3d.html"), encoding="utf-8").read()
    # D-152：单盘真身挪进 _legacy（当"参照系"留档），对外的唯一入口是 map3d-pair.html
    out = os.path.join(ROOT, "output", "web", "_legacy", "map3d.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(
        tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False)))

    # 旧地址映射表存档（D-154 起不在 output/web/ 根上，原地址已 404，壳只留档）
    write_stub(os.path.join(ROOT, STUB_DIR, "map3d.html"), "../../map3d-pair.html",
               "人教版单盘已并入教育星图（星系群 · 星系~中国人教版 × 星系~海外版）",
               label="map3d-pair.html")
    write_stub(os.path.join(ROOT, STUB_DIR, "map3d-galaxy.html"), "../../map3d-pair.html",
               "星系星图已并入教育星图（星系群 · 星系~中国人教版 × 星系~海外版）",
               label="map3d-pair.html")

    st = payload["stats"]
    print("星点 %d（恒星 %d / 行星 %d / 小行星 %d）| 单元 %d | 引力边 %d（落空 %d）| 递进星桥 %d | 旋臂 %d" % (
        st["pts"], st["star"], st["planet"], st["dwarf"], st["units"], st["pre"], st["preMiss"],
        st["chains"], st["bridges"]))
    print("例题 %d / 做一做 %d | 数学 %d（小学 %d · 初中 %d，其中借湘教 %d）语文 %d 英语 %d | 写出 %s (%d 字节)" % (
        st["ex"], st["pr"], st["math"], st["mathPri"], st["mathJhs"], st["borrowed"],
        st["chn"], st["en"], out, os.path.getsize(out)))
    print("旧地址映射表 → _legacy/_redirects/（原地址已 404，只留档）")


if __name__ == "__main__":
    main()
