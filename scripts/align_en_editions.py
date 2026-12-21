# -*- coding: utf-8 -*-
"""把湘少版与人教社（精通/PEP）小学英语的单元，映射到同一套「领域」上，做覆盖对比并出评估报告。

口径（重要）：
1. 不按单元名字面比对，按**语义包含**判定。例：人教社 "Greetings" 涵盖湘少版 "Hello!"/"Hi!"
   —— 判为同一领域，不因名字不同算差异。
2. 一个单元可同时落在多个领域（如 "Drinks and fruits" = 食物 + 水果）。
3. 领域是「内容域」，不是课时、不是语法点；覆盖只说明「这套教材在这个域里有单元」。

输出：
  data/derived/en-merge/units.csv     两套逐单元归属（可核对）
  docs/en-editions-merge.md           评估报告（含覆盖矩阵与补齐清单）

用法：python scripts/align_en_editions.py
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "data" / "derived" / "en"          # 湘少版
EN_RM = ROOT / "data" / "derived" / "en-rm"    # 人教社
OUT_DIR = ROOT / "data" / "derived" / "en-merge"
OUT_MD = ROOT / "docs" / "en-editions-merge.md"

# 领域：code -> (中文名, 所属簇)
DOMAINS = {
    "greeting":    ("问候与告别", "人际"),
    "self_intro":  ("自我介绍与姓名", "人际"),
    "family":      ("家庭与亲属", "人际"),
    "friend":      ("朋友·同学·互助", "人际"),
    "feeling":     ("情绪·心愿·祝福", "人与自我"),
    "body":        ("身体与外貌", "人与自我"),
    "number":      ("数字·年龄·数量", "基础概念"),
    "colour":      ("颜色", "基础概念"),
    "school":      ("学校·教室·文具", "校园"),
    "class":       ("班级·课堂行为", "校园"),
    "subject":     ("学科与课程", "校园"),
    "routine":     ("时间·作息·自理", "生活"),
    "house":       ("家居·家务·整理", "生活"),
    "sport":       ("运动·爱好·课余", "生活"),
    "travel":      ("出行·假期·出游计划", "生活"),
    "shopping":    ("购物", "生活"),
    "food":        ("食物·饮料·饮食", "生活"),
    "fruit":       ("水果与蔬菜", "生活"),
    "health":      ("健康与自理", "生活"),
    "toy":         ("玩具与物品", "生活"),
    "clothes":     ("衣服", "生活"),
    "place":       ("地点·城市·世界", "世界"),
    "transport":   ("交通工具", "世界"),
    "direction":   ("方位·问路", "世界"),
    "job":         ("职业·工作场所", "世界"),
    "animal":      ("动物与宠物", "自然"),
    "weather":     ("天气与季节", "自然"),
    "nature":      ("植物与自然", "自然"),
    "earth":       ("地球与太空", "自然"),
    "environment": ("环保与灾害", "自然"),
    "calendar":    ("月份·日期·活动日", "时间"),
    "festival":    ("节日·庆祝·生日", "时间"),
    "rules":       ("规则·秩序·礼仪", "社会"),
    "help":        ("关爱他人·合作", "社会"),
    "hero":        ("榜样人物", "社会"),
    "compare":     ("比较·排序·今昔变化", "认知"),
    "plan":        ("计划与安排", "认知"),
    "problem":     ("解决问题", "认知"),
    "research":    ("探究·动手·科技", "认知"),
    "story":       ("故事与阅读表达", "认知"),
}

# 单元标签 -> 领域（人工判定，依据：单元名 + 扉页导语 + 湘少版 objectives）
MAPPING = {
    # —— 湘少版 ——
    "Greetings": ("greeting",),
    "Names": ("self_intro",),
    "Numbers": ("number",),
    "Family": ("family",),
    "School things": ("school",),
    "Body": ("body",),
    "Colours": ("colour",),
    "Animals": ("animal",),
    "Fruit": ("fruit",),
    "Birthdays": ("festival", "calendar"),
    "Time": ("routine",),
    "Weather": ("weather",),
    "Clothes": ("clothes",),
    "Food": ("food",),
    "Self-care": ("routine", "health"),
    "Festivals": ("festival",),
    "Transport": ("transport",),
    "Jobs": ("job",),
    "School": ("school",),
    "Daily life": ("routine",),
    "Sports": ("sport",),
    "Nature": ("nature",),
    "Peer interaction": ("friend",),
    "Rules": ("rules",),
    "Home": ("house",),
    "Positions": ("direction",),
    "School subjects": ("subject",),
    "Plans": ("travel", "plan"),
    "Helping each other": ("friend", "help"),
    "Seasons": ("weather",),
    "Places": ("place",),
    "Describing people": ("body",),
    "Healthy diet": ("food", "health"),
    "Modern world": ("research",),
    "Pets": ("animal",),
    "Shopping": ("shopping",),
    "Chores": ("house",),
    "Hobbies": ("sport",),
    "Feelings": ("feeling",),
    "Doing research": ("research",),
    "Making things": ("research", "plan"),
    "Cards and wishes": ("feeling",),
    "Asking the way": ("direction",),
    "Where you were": ("place", "compare"),
    "Order and ranking": ("compare", "rules"),
    "Where you went": ("place", "compare"),
    "Natural disasters": ("environment",),
    "The environment": ("environment",),
    "Caring for elderly people": ("help",),
    "Comparison": ("compare",),
    "Solving problems": ("problem",),
    "Family outings": ("travel",),
    "Stories": ("story",),
    "The Earth and space": ("earth",),
    "Wishes": ("feeling",),
    # —— 人教社（精通 + PEP）——
    "Toys": ("toy",),
    "Friends": ("friend",),
    "Drinks and fruits": ("food", "fruit"),
    "My classroom": ("school", "class"),
    "My class": ("class", "friend"),
    "My family": ("family",),
    "Fun activities": ("sport",),
    "My day": ("routine",),
    "After-school activities": ("sport", "plan"),
    "Weekend activities": ("sport",),
    "Special days": ("calendar", "festival"),
    "Asking for directions": ("direction",),
    "Around the world": ("place",),
    "Workplaces": ("job",),
    "Putting things in order": ("house", "rules"),
    "A tidy house": ("house",),
    "Be yourself": ("feeling", "self_intro"),
    "My favourite season": ("weather",),
    "My school calendar": ("calendar",),
    "When is the art show?": ("calendar", "compare"),
    "Whose dog is it?": ("animal",),
    "Work quietly!": ("rules", "class"),
    "Travelling": ("travel", "place"),
    "My feelings": ("feeling",),
    "Planting and growing": ("nature",),
    "Celebration days": ("festival",),
    "Heroes": ("hero",),
    "How tall are you?": ("body", "compare"),
    "Last weekend": ("travel", "compare"),
    "Where did you go?": ("place", "compare"),
    "Then and now": ("compare", "place"),
}

BROKEN = {d for doms in MAPPING.values() for d in doms if d not in DOMAINS}

# 领域正文探针：矩阵只数「单元」，会被误读成「这套没教」。
# 这里对「仅单边覆盖」的领域，去另一边教材正文里搜关键词，把「藏在别的单元里」的情况标出来。
DOMAIN_PROBE = {
    "number": r"\bHow many\b|\bCount\b|\bone,?\s*two,?\s*three\b|\bnumbers?\b",
    "shopping": r"\bshop\b|\bbuy\b|\bprice\b|\byuan\b|\bhow much\b",
    "health": r"\bhealthy\b|\bill\b|\bdoctor\b|\bhospital\b|\bwash your hands\b",
    "earth": r"\bthe earth\b|\bthe moon\b|\bthe sun\b|\bspace\b|\bplanet",
    "environment": r"\benvironment\b|\bpollut|\brecycle\b|\bsave water\b|\bwaste\b",
    "help": r"\bhelp\b|\bcare for\b|\bthe old\b|\belderly\b|\btogether\b",
    "problem": r"\bproblem\b|\bsolve\b|\bhow can we\b|\bidea\b",
    "research": r"\bresearch\b|\bsurvey\b|\bexperiment\b|\bcomputer\b|\binternet\b",
    "story": r"\bstory\b|\bread the story\b|\bonce upon\b",
    "class": r"\bclass\b|\bgrade\b|\bquiet\b|\bline up\b|\bblackboard\b",
    "toy": r"\btoy\b|\bball\b|\bdoll\b|\bkite\b|\bgame\b",
    "hero": r"\bhero\b|\bbrave\b|\bfamous\b",
}


def load_manifest() -> dict[str, str]:
    """canonical_id -> rel_path，用来定位 PDF（湘少版 meta 里没记 source_pdf）。"""
    path = ROOT / "data" / "manifest.csv"
    out: dict[str, str] = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r["canonical_id"]:
                    out[r["canonical_id"]] = r["rel_path"]
    return out


MANIFEST = load_manifest()


def probe_in_books(edition: str, pattern: str) -> list[str]:
    """在某一版教材正文里搜关键词，返回 ['三年级下 p28（≈U2 My class）', ...]。

    单元定位只对人教社可靠（单元扉页 pdf 页码已抽）；湘少版没有扉页页码，只报册与页。
    """
    import re

    import pymupdf

    rx = re.compile(pattern, re.I)
    src = EN if edition == "湘少版" else EN_RM
    hits: list[str] = []
    for b in sorted(src.iterdir()):
        if not b.is_dir():
            continue
        meta = json.loads((b / "meta.json").read_text(encoding="utf-8"))
        rel = meta.get("source_pdf") or MANIFEST.get(b.name, "")
        if not rel:
            continue
        pdf = ROOT / rel
        units = json.loads((b / "units.json").read_text(encoding="utf-8"))["units"]
        openers = sorted((u["pdf_opener"], f"U{u['no']} {u['name']}")
                         for u in units if u.get("pdf_opener"))
        with pymupdf.open(pdf) as doc:
            for i in range(doc.page_count):
                text = doc[i].get_text()
                m = rx.search(text)
                if not m:
                    continue
                vol = b.name.split("-")[-1]
                where = ""
                if openers:
                    cur = ""
                    for p, label in openers:
                        if p <= i + 1:
                            cur = label
                    where = f"≈{cur}"
                snip = " ".join(text[max(0, m.start() - 26):m.end() + 26].split())
                hits.append(f"{vol} p{i + 1}"
                            + (f"（{where}）" if where else "")
                            + f"「{snip}」")
    return hits


def load_xiangshao() -> list[dict]:
    rows = []
    for b in sorted(EN.iterdir()):
        if not b.is_dir():
            continue
        meta = json.loads((b / "meta.json").read_text(encoding="utf-8"))
        themes = json.loads((b / "themes.json").read_text(encoding="utf-8"))["units"]
        units = json.loads((b / "units.json").read_text(encoding="utf-8"))["units"]
        for u in units:
            rows.append({
                "edition": "湘少版", "series": "湘少版", "book": b.name,
                "grade": b.name[4:6], "unit_no": u["no"],
                "unit_name": u["name"], "label": themes.get(str(u["no"]), u["name"]),
                "detail": " / ".join(u.get("objectives", [])),
                "pdf_pages": meta.get("pdf_pages", ""),
            })
    return rows


def load_renjiao() -> list[dict]:
    rows = []
    for b in sorted(EN_RM.iterdir()):
        if not b.is_dir():
            continue
        meta = json.loads((b / "meta.json").read_text(encoding="utf-8"))
        units = json.loads((b / "units.json").read_text(encoding="utf-8"))["units"]
        for u in units:
            rows.append({
                "edition": "人教社", "series": meta.get("series", ""), "book": b.name,
                "grade": b.name[7:9], "unit_no": u["no"],
                "unit_name": u["name"], "label": u["name"],
                "detail": u.get("goal", ""),
                "pdf_pages": meta.get("pdf_pages", ""),
            })
    return rows


def main() -> None:
    if BROKEN:
        raise SystemExit(f"映射里有未登记的领域: {sorted(BROKEN)}")
    rows = load_xiangshao() + load_renjiao()
    missing = {r["label"] for r in rows if r["label"] not in MAPPING}
    if missing:
        raise SystemExit(f"这些标签还没判定领域: {sorted(missing)}")

    for r in rows:
        r["domains"] = ";".join(MAPPING[r["label"]])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fields = ["edition", "series", "book", "grade", "unit_no", "unit_name",
              "label", "domains", "detail", "pdf_pages"]
    with (OUT_DIR / "units.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # 覆盖：域 -> 版 -> [(年级, 单元号, 名)]
    cover: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for d in r["domains"].split(";"):
            cover[d][r["edition"]].append(
                f"{r['grade']}-U{r['unit_no']} {r['unit_name']}")

    xs = [r for r in rows if r["edition"] == "湘少版"]
    rj = [r for r in rows if r["edition"] == "人教社"]
    both = [d for d in DOMAINS if cover[d].get("湘少版") and cover[d].get("人教社")]
    only_x = [d for d in DOMAINS if cover[d].get("湘少版") and not cover[d].get("人教社")]
    only_r = [d for d in DOMAINS if cover[d].get("人教社") and not cover[d].get("湘少版")]
    neither = [d for d in DOMAINS
               if not cover[d].get("湘少版") and not cover[d].get("人教社")]

    write_report(rows, cover, xs, rj, both, only_x, only_r, neither)
    print(f"湘少版 {len(xs)} 单元 / 人教社 {len(rj)} 单元 / 领域 {len(DOMAINS)} 个")
    print(f"共有 {len(both)} · 仅湘少 {len(only_x)} · 仅人教 {len(only_r)} · 都没占 {len(neither)}")
    print("仅湘少：", "、".join(DOMAINS[d][0] for d in only_x))
    print("仅人教：", "、".join(DOMAINS[d][0] for d in only_r))
    print(f"\n表 -> {OUT_DIR / 'units.csv'}\n报告 -> {OUT_MD}")


def write_report(rows, cover, xs, rj, both, only_x, only_r, neither) -> None:
    series = sorted({(r["series"], r["book"]) for r in rj})
    L = [
        "# 两套小学英语教材对齐评估",
        "",
        "> 本文件由 `scripts/align_en_editions.py` 生成，逐单元归属见 `data/derived/en-merge/units.csv`。",
        "",
        "## 一句话结论",
        "",
        f"两套可以装进同一张领域表，且互补性很明显：{len(DOMAINS)} 个领域里，"
        f"**共有 {len(both)} 个、仅湘少版有 {len(only_x)} 个、仅人教社有 {len(only_r)} 个**。"
        "所以「整合共同处、差异补齐」在领域层是成立的，不需要为两套各建一套体系。",
        "",
        "## 1. 判定口径",
        "",
        "- **按语义包含判，不按单元名字面判。** 人教社 `Greetings` 覆盖湘少版 `Hello!` / `Hi!`"
        "（打招呼＋问名字），判为同一领域，不记差异。同类：`My day` ≈ `Daily life`、"
        "`Drinks and fruits` = 食物 + 水果、`Where did you go?` ≈ `Where you went`。",
        "- **一个单元可跨多个领域。** 跨域单元在矩阵里各计一次，不折算权重。",
        "- **领域是内容域，不是课时、不是语法点。** 只回答「这套教材在这个域里有没有单元」。",
        "",
        "## 2. 两套的体量与结构",
        "",
        "| | 册数 | 单元数 | 单元/册 | 单元名来源 |",
        "| --- | ---: | ---: | ---: | --- |",
        f"| 湘少版 | 8 | {len(xs)} | 10（五下 12、六下 9） | 目录页主题栏 |",
        f"| 人教社 | 8 | {len(rj)} | 6（六下 4） | 目录页 Unit 名 |",
        "",
        "**这里有个必须先说清的事实**：人教社这 8 册不是同一系列——",
        "、".join(f"`{b}` {s}" for s, b in series if s) + "。",
        "精通系列与 PEP 系列的单元划分、分级都不同，所以「人教社」在本表里只能作为一个来源整体，"
        "不能当成一条连续的年级进度线。",
        "",
        "## 3. 覆盖矩阵",
        "",
        "数字 = 该领域内的单元数（一个单元跨域会重复计数）。",
        "",
        "| 领域 | 簇 | 湘少版 | 人教社 | 判定 |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for code, (cn, cluster) in DOMAINS.items():
        a = len(cover[code].get("湘少版", []))
        b = len(cover[code].get("人教社", []))
        mark = "共有" if a and b else ("仅湘少" if a else ("仅人教" if b else "空缺"))
        L.append(f"| {cn} | {cluster} | {a} | {b} | {mark} |")
    L += ["", f"对照：湘少版 {len(xs)} 个单元摊在 {len(DOMAINS)} 个领域里，"
              f"人教社 {len(rj)} 个单元摊在同一张表上。", ""]

    def detail(codes: list[str], probe_edition: str = "") -> list[str]:
        out = []
        for code in codes:
            cn, cluster = DOMAINS[code]
            out.append(f"#### {cn}（{cluster}）")
            out.append("")
            for edition in ("湘少版", "人教社"):
                units = cover[code].get(edition, [])
                if units:
                    out.append(f"- **{edition} 单元**：{'、'.join(units)}")
                else:
                    out.append(f"- **{edition} 单元**：无")
            if probe_edition and code in DOMAIN_PROBE:
                hits = probe_in_books(probe_edition, DOMAIN_PROBE[code])
                if hits:
                    shown = "；".join(hits[:3])
                    more = f"；共 {len(hits)} 处" if len(hits) > 3 else ""
                    out.append(f"- **{probe_edition} 正文**：关键词命中（自动扫描，"
                               f"未逐处核验，括号内为命中片段）——{shown}{more}。"
                               "这类要么是「藏在别的单元里」，要么只是顺带出现；"
                               "补齐前需按片段人工确认，不要一律当缺口")
                else:
                    out.append(f"- **{probe_edition} 正文**：未检出该领域关键词")
            out.append("")
        return out

    L += ["## 4. 差异清单（补齐的依据）", "",
          "> 「单元层没有」≠「这套没教」。下面每条都去对方教材正文里扫过关键词，"
          "把「藏在别的单元里」的情况单列出来——这类不该按缺口补，只该补单元级组织。",
          "",
          f"### 4.1 仅湘少版有（人教社缺，共 {len(only_x)} 个领域）", ""]
    L += detail(only_x, "人教社")
    L += [f"### 4.2 仅人教社有（湘少版缺，共 {len(only_r)} 个领域）", ""]
    L += detail(only_r, "湘少版")
    if neither:
        L += [f"### 4.3 两套都没占到（{len(neither)} 个领域）", "",
              "、".join(DOMAINS[d][0] for d in neither) + "。", "",
              "这几个领域不是缺口，是本项目暂不打算在小学英语里做的内容，"
              "列出来是为了说明这张表已经封口——不用再往外扩。", ""]
    else:
        L += [f"### 4.3 {len(DOMAINS)} 个领域全部被至少一套覆盖", "",
              "没有「两套都没占到」的空领域——说明这张领域表已经封口，"
              "不需要再往外扩；后续工作只会在领域内部往细拆，不再新增顶层领域。", ""]
    L += [f"### 4.4 共有领域（{len(both)} 个，合并时不需要新节点）", "",
          "、".join(DOMAINS[d][0] for d in both) + "。",
          "",
          "## 5. 建议的合并方式", "",
          "**不要按「教材」建两套体系，按「领域」建一套，教材作为来源标签。**具体三层：",
          "",
          "1. **领域节点（40 个，固定）**：就是上面这张表，两套共用，不重复建。",
          "2. **单元节点（逐册）**：保留各自单元名与页码，挂 `edition` 标签"
          "（`湘少版` / `人教社精通` / `人教社PEP`），再连到领域节点。",
          "3. **单元内目标句**：这是「共同处」的真正落点。共有领域里，两套的目标句往往一深一浅"
          "（例：湘少 `Greet people / Say your name`，人教 `Greet people politely and you will "
          "make more friends`），合并时**两条都留、标注来源**，不要合成一句——合成会丢掉"
          "「湘少教怎么做、人教教为什么」的差别。",
          "",
          "**补齐规则**：",
          "",
          "- 单边领域 → 把该侧单元直接补进领域节点，不新建重复节点。",
          "- 共有领域 → 单元都保留，另建 `same_content` 边标明「这两单元讲同一件事」，供检索合并展示。",
          "- 冲突（同名不同义，如人教 `My class` 指班级同学、湘少 `School` 指校园场所）→ "
          "以目标句为准，分别落领域，不强行合并。",
          "",
          "## 6. 风险与成本", "",
          "1. **人教社只有 8 册，且 2 册是 PEP。** 要做真正的 PEP 全线，需再补 PEP 三上~六上 6 册；"
          "否则「人教社」这条线在三年级是精通、在五年级下册突然换成 PEP，年级对拉会失真。",
          "2. **本次只到单元层。** 词表、音标、句型未抽；跨教材词表合并（同一词在两套里出现几次、"
          "哪套先教）是下一层工作，成本比单元层高一个量级。",
          "3. **精通系列的单元页数少（6 单元/册）但单册页数不少（98–102 页）**，说明每单元内部"
          "信息密度高；按单元数直接比「覆盖多少」会低估人教社。矩阵只表示「有没有」，不表示「多深」。",
          "",
          "## 7. 下一步（需要你拍板）", "",
          "- [ ] 是否按第 5 节落地领域层（40 个领域 + 单元节点 + `same_content` 边）？",
          "- [ ] PEP 三上~六上 6 册是否补齐？（补齐才能把人教社这条线拉直）",
          "- [ ] 是否继续往下抽词表层（跨教材词表合并）？",
          "",
          "> 生成命令：`python scripts/extract_en_rm.py`（人教社单元层）→ "
          "`python scripts/align_en_editions.py`（本报告）。",
          ]
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
