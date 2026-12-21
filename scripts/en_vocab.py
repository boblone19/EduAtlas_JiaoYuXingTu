# -*- coding: utf-8 -*-
"""英语 6 册的词汇复现统计。

为什么要单独算：英语 8 册里 五年级下、六年级下 没有带中文释义的词表（另一套版式），
其余 6 册的词表早就抽在 data/derived/en/<book>/units/<uid>.json 的 words 字段里，
但从没被用起来过。这张统计回答一个具体问题：**一个词学完之后，还会不会再出现？**

比较前先压成同一个键：去括注、去复数标记、去 `a / b` 的多义写法、统一小写。
不压的话 `apple` 和 `apples`、`clean` 和 `clean (v.)` 会被当成不同的词。

输出：data/derived/en/vocab_stat.json
"""
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "data" / "derived" / "en"
BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g6a"]
LAYERS = dict(zip(BOOKS, ["三年级上", "三年级下", "四年级上", "四年级下", "五年级上", "六年级上"]))


def key(w: str) -> str:
    s = re.sub(r"[（(].*?[)）]", "", w).strip().lower()
    s = s.split("/")[0].split(",")[0].strip()
    return re.sub(r"\s+", " ", s)


def stat() -> dict:
    occ = collections.defaultdict(list)
    per_unit = {}
    tokens = 0
    for b in BOOKS:
        for f in sorted((EN / b / "units").glob("*.json")):
            d = json.load(open(f, encoding="utf-8"))
            uid = d["unit_id"]
            ws = d.get("words") or []
            per_unit[uid] = len(ws)
            for w in ws:
                k = key(w["w"])
                if not k:
                    continue
                tokens += 1
                occ[k].append({"uid": uid, "w": w["w"], "zh": w.get("zh", "")})

    repeated = []
    for k, v in occ.items():
        units = {x["uid"] for x in v}
        if len(units) > 1:
            zhs = {x["zh"] for x in v if x["zh"]}
            repeated.append({
                "w": k,
                "count": len(units),
                "units": [{"uid": x["uid"], "layer": LAYERS.get(x["uid"].rsplit("-", 1)[0], ""),
                           "zh": x["zh"]} for x in v],
                "polysemy": len(zhs) > 1,     # 同一个词在不同单元释义不同 = 换了意思
            })
    repeated.sort(key=lambda r: (-r["count"], r["w"]))

    return {
        "books": BOOKS,
        "note": "五年级下、六年级下 是另一套版式，书末没有带中文释义的词表，未计入",
        "tokens": tokens,
        "unique": len(occ),
        "perUnit": {
            "avg": round(tokens / max(1, len(per_unit)), 1),
            "max": max(per_unit.values()) if per_unit else 0,
            "min": min(per_unit.values()) if per_unit else 0,
            "units": len(per_unit),
        },
        "repeated": repeated,
        "repeatedPolysemy": sum(1 for r in repeated if r["polysemy"]),
    }


if __name__ == "__main__":
    s = stat()
    (EN / "vocab_stat.json").write_text(
        json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("词条 %d · 去重 %d · 每单元平均 %s 个（%d–%d）"
          % (s["tokens"], s["unique"], s["perUnit"]["avg"],
             s["perUnit"]["min"], s["perUnit"]["max"]))
    print("在不止一个单元出现过：%d 个，其中换了意思的 %d 个"
          % (len(s["repeated"]), s["repeatedPolysemy"]))
    for r in s["repeated"]:
        print("  %-10s %d 处  %s" % (r["w"], r["count"],
                                     " ".join("%s-u%s" % (u["layer"], u["uid"].rsplit("-u", 1)[1])
                                              for u in r["units"])))
