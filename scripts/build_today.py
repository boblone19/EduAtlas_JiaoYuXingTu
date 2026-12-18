"""生成「今天练 10 道」页：三科混着出题，纯前端判定，双击即用。

题目全部来自已经抽好的数据，不新造内容：
- 数学：`data/derived/math/<book>/drills.json` 的教材口算（答案取整数，干扰项按 ±1/±10 现算）
- 语文：`data/derived/chn/<book>/homophone.json` 的辨字题（词里挖掉一个字，给读音选字）
- 英语：复用 `build_en_web.make_cloze()` 的填空（6 册 313 道；五下六下没有中文词表，出不了题）
产出 output/web/today.html
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHN = ROOT / "data" / "derived" / "chn"
MATH = ROOT / "data" / "derived" / "math"
EN = ROOT / "data" / "derived" / "en"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web"

GRADES = ["g1a", "g1b", "g2a", "g2b", "g3a", "g3b", "g4a", "g4b", "g5a", "g5b", "g6a", "g6b"]
CHN_BOOKS = [f"chn-{g}" for g in GRADES]
MATH_BOOKS = [f"math-{g}" for g in GRADES]
EN_BOOKS = ["en-g3a", "en-g3b", "en-g4a", "en-g4b", "en-g5a", "en-g6a"]   # 只有这 6 册有中文词表

CN = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六"}


def stage_name(g: str) -> str:
    """g1a → 一年级上册（g[1] 是年级，g[2] 是上下册）。"""
    return f"{CN[g[1]]}年级{'上' if g[2] == 'a' else '下'}册"


BOOK_NAME = {
    "chn": {f"chn-{g}": stage_name(g) for g in GRADES},
    "math": {f"math-{g}": stage_name(g) for g in GRADES},
    "en": {"en-g3a": "三年级上册", "en-g3b": "三年级下册", "en-g4a": "四年级上册",
           "en-g4b": "四年级下册", "en-g5a": "五年级上册", "en-g6a": "六年级上册"},
}


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def num_opts(a: str, n: int = 3) -> list[str]:
    """口算的干扰项：先用差得明显的邻近数（±10 / ±20 / ±100），再退到 ±1。

    如果一上来就用 ±1，`15 × 14 = ?` 的选项会变成 209/210/211/212——
    四个数只差一两个，考的就成了「末尾校验」而不是「会不会算」。
    答案不是正整数就不出这道题（选项凑不出来）。
    """
    if not re.fullmatch(r"\d{1,4}", a):
        return []
    v = int(a)
    out = []
    for d in (10, -10, 20, -20, 100, -100, 2, -2, 1, -1):
        c = v + d
        if c >= 0 and str(c) != a and str(c) not in out:
            out.append(str(c))
        if len(out) >= n:
            break
    return out


def math_items() -> list[dict]:
    rows = []
    for bid in MATH_BOOKS:
        p = MATH / bid / "drills.json"
        if not p.exists():
            continue
        for uid, u in read_json(p)["units"].items():
            for it in u["items"]:
                o = num_opts(it["a"])
                if len(o) < 3:
                    continue
                rows.append({"k": "m", "b": bid, "r": uid, "p": it.get("page") or 0,
                             "q": it["q"] + " = ?", "a": it["a"], "o": o})
    return rows


def chn_items() -> list[dict]:
    rows = []
    for bid in CHN_BOOKS:
        p = CHN / bid / "homophone.json"
        if not p.exists():
            continue
        for lid, arr in read_json(p).items():
            for x in arr:
                w, i, a = x["w"], x["i"], x["a"]
                if not (0 <= i < len(w)):
                    continue
                o = [c for c in x["o"] if c != a][:3]
                if not o:
                    continue
                hidden = w[:i] + "＿" + w[i + 1:]
                rows.append({"k": "c", "b": bid, "r": lid, "p": 0,
                             "q": hidden, "z": x["py"], "a": a, "o": o})
    return rows


def load_en_module():
    spec = importlib.util.spec_from_file_location("benw", ROOT / "scripts" / "build_en_web.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def en_items() -> list[dict]:
    mod = load_en_module()
    rows = []
    for bid in EN_BOOKS:
        src = EN / bid
        if not (src / "units.json").exists():
            continue
        units = read_json(src / "units.json")["units"]
        data = [read_json(src / "units" / f"{u['unit_id']}.json") for u in units]
        pool: list[dict] = []
        for d in data:
            pool += [w for w in d["words"] if w.get("zh")]
        for d in data:
            for it in mod.make_cloze(d, pool):
                rows.append({"k": "e", "b": bid, "r": d["unit_id"], "p": it["p"],
                             "q": it["q"], "z": it["zh"], "a": it["a"], "o": it["o"]})
    return rows


def main() -> None:
    items = math_items() + chn_items() + en_items()
    payload = {"items": items, "books": BOOK_NAME}
    html = (TPL / "today.html").read_text(encoding="utf-8")
    html = html.replace("{{WRONGBOOK}}", (TPL / "wrongbook.js").read_text(encoding="utf-8"))
    html = html.replace("{{DATA}}", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "today.html").write_text(html, encoding="utf-8")
    n_m = sum(1 for x in items if x["k"] == "m")
    n_c = sum(1 for x in items if x["k"] == "c")
    n_e = sum(1 for x in items if x["k"] == "e")
    size = (OUT / "today.html").stat().st_size / 1024
    print(f"-> output/web/today.html  {size:.0f} KB")
    print(f"   数学 {n_m} 道 · 语文 {n_c} 道 · 英语 {n_e} 道 · 合计 {len(items)} 道")


if __name__ == "__main__":
    main()
