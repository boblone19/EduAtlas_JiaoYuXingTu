# -*- coding: utf-8 -*-
"""小学英语配套音频 → data/derived/en/<book>/audio_map.json

素材是两个扁平目录（audio_人教版 / audio_湘少版），文件名体例混杂、同一课常有
两三份拷贝。本脚本只做「认领」这一件事：

1) 归一化文件名（去盘号 01/02、双点号、全角符号、扩展名重复等），抽出
   （册, 单元, 课/页, 板块）；
2) 按「命名体例」分套：同一册里体例越全越优先作主套，主套内同一 key 取体积
   最大的那份；主套缺的 key 再从别的套补（= 文件最大且整套齐全）；
3) 落 audio_map.json：节号 → [{label, file, src, kb, dur}]，另有 units 段放
   整单元/附录音频，unmapped 段列没认领到的文件名。

音频落盘与转码见 en_audio_build.py；本脚本不写 output/web。

用法：python scripts/en_audio_map.py [book ...]     # 默认 12 册有音频的册
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "elementary-school" / "english"
DERIVED = ROOT / "data" / "derived" / "en"
SECT = ROOT / "data" / "sections"

# 我方册 → (素材目录, 年级册字)
BOOKS = {
    "en-rm-g3a": ("audio_人教版", "三上"),
    "en-rm-g3b": ("audio_人教版", "三下"),
    "en-rm-g4a": ("audio_人教版", "四上"),
    "en-rm-g4b": ("audio_人教版", "四下"),
    "en-rm-g5a": ("audio_人教版", "五上"),
    "en-rm-g6a": ("audio_人教版", "六上"),
    "en-g3a": ("audio_湘少版", "三上"),
    "en-g3b": ("audio_湘少版", "三下"),
    "en-g4a": ("audio_湘少版", "四上"),
    "en-g4b": ("audio_湘少版", "四下"),
    "en-g5a": ("audio_湘少版", "五上"),
    "en-g6a": ("audio_湘少版", "六上"),
}

GRADE = re.compile(r"([一二三四五六])年级\s*(上|下)册")


def style_of(name: str) -> str:
    """命名体例：同一册里往往几条体例并存，按体例成套择一。"""
    if re.search(r"册\s*-\s*\d{2}\s", name):
        return "dial"          # … 三年级 上册 - 01 Unit 1 …
    if "（精通）" in name or "(精通)" in name:
        return "jingtong"      # … 英语（精通） 三年级 上册 - Unit 1 …
    if "•" in name:
        return "bullet"        # … 义务教育教科书•英语 三年级上册 - Unit 1_Lesson 1_A …
    return "plain"             # … 英语三年级下册 - Unit 1 …


def tidy(s: str) -> str:
    s = s.replace("_", " ").replace("’", "'")
    s = s.replace("！", "!").replace("？", "?").replace("，", ",").replace("：", ":")
    s = s.replace("（", "(").replace("）", ")")
    s = re.sub(r"\s+", " ", s).strip(" .·-")
    return s


def tail_of(name: str) -> str:
    """去掉「（根据…修订）义务教育教科书 英语xx 三年级 上册 - 」这类公共前缀。"""
    i = name.find("册")
    t = name[i + 1:] if i >= 0 else name
    t = t.lstrip(" -·•.")
    t = re.sub(r"^\d{2}\s+", "", t)                    # 盘号 01/02
    t = re.sub(r"\.+mp3$", "", t, flags=re.I)
    t = re.sub(r"\.mp3$", "", t, flags=re.I)
    return tidy(t)


# ── 人教（精通）：Unit 1 Lesson 1 A Let's talk / Unit 1 Vocabulary / Revision 1 B … ──
RJ_SEC = re.compile(r"^Unit\s*(\d+)\s*Lesson\s*(\d+)\s*([ABC])\b\s*(.*)$", re.I)
RJ_VOC = re.compile(r"^Unit\s*(\d+)\s*Vocabulary\b", re.I)
RJ_APP = re.compile(r"^Appendix\s*\d+\s*Vocabulary\s*in\s*Unit\s*(\d+)", re.I)
RJ_REV = re.compile(r"^Revis?i?on\s*(\d+)\s*([ABCD])\b\s*(.*)$", re.I)

# ── 湘少：P1 Unit 1 _Unit 1 Hello! / P16 Let's Know More_Greetings / Songs 1_… ──
XS_PAGE = re.compile(r"^P(\d+)\s+(.*)$")
XS_UNIT = re.compile(r"^Unit\s*(\d+)\b\s*(.*)$")
XS_APX = re.compile(r"^(Vocabulary|Word List|Structures|Alphabet|Classroom Language|"
                    r"Assessment\s*[IV]+|Songs?\s*\d*|Let'?s Know More.*|Some Common Animals.*)$", re.I)


def rj_key(tail: str, secs: dict) -> tuple | None:
    """人教：返回 (kind, key, part, label)。part = 板块字母，同一节的 A/B/C 各是一条。"""
    m = RJ_SEC.match(tail)
    if m:
        u, l, part, rest = m.group(1), m.group(2), m.group(3).upper(), m.group(4).strip()
        no = f"{u}.{l}"
        if no not in secs:                              # 节没落地就不硬塞
            return None
        rest = "" if rest.isdigit() else rest           # Lesson 3 的「… 2」是页码后缀
        return ("sec", no, part, f"{part} {rest}".strip())
    m = RJ_REV.match(tail)
    if m:
        n, part, rest = m.group(1), m.group(2).upper(), m.group(3).strip()
        no = f"R{n}.1" if part in "AB" else f"R{n}.2"
        if no not in secs:
            return None
        rest = re.sub(r"\s+\d$", "", rest)              # 「… (1) 1」尾上那个页码
        return ("sec", no, part, f"{part} {rest}".strip())
    m = RJ_VOC.match(tail) or RJ_APP.match(tail)
    if m:
        u = m.group(1)
        return ("unit", f"u{u}", "vocab", f"Unit {u} 单词")
    return None


# ── 湘少：文件名常是「P16 Let's Know More_Greetings」这种两段式，
#    另有同一录音的「Greetings」无页码版；主套优先取带 P 页码的那套 ──
XS_HEAD = re.compile(r"^(Let'?s Know More|Assessment\s*[IV]+|Songs?\s*\d*|Vocabulary|"
                     r"Word List|Structures|Alphabet|Classroom Language|Some Common Animals)$",
                     re.I)
XS_UNIT_HEAD = re.compile(r"^Unit\s*(\d+)$", re.I)


def xs_parse(name: str, subs: dict[str, str]) -> tuple | None:
    """返回 (kind, key, part, label, page)。subs = Let's Know More 副标题 → key。"""
    t = name.split("册", 1)[1] if "册" in name else name
    t = t.lstrip(" -·•.")
    t = re.sub(r"\.+mp3$", "", t, flags=re.I)
    t = re.sub(r"\.mp3$", "", t, flags=re.I)
    page = None
    mp = re.match(r"^P(\d+)\s*", t)
    if mp:
        page = int(mp.group(1))
        t = t[mp.end():]
    t = re.sub(r"\s+", " ", t.replace("_", " _ ")).strip()
    head, sub = (t.split(" _ ", 1) + [""])[:2] if " _ " in t else (t, "")
    head, sub = head.strip(), sub.strip()
    norm = lambda s: (s.replace("’", "'").replace("！", "!").replace("？", "?")
                      .replace("，", ",").replace("：", ":")).strip()

    mu = XS_UNIT_HEAD.match(head) or re.match(r"^Unit\s*(\d+)\b", head, re.I)
    if mu:                                             # 单元整段录音
        return ("unit", f"u{mu.group(1)}", "", f"Unit {mu.group(1)}", page)
    mh = XS_HEAD.match(head)
    if mh:
        h = norm(mh.group(0))
        if re.match(r"^Let'?s Know More$", h, re.I):
            key = "lkm-" + _slug(norm(sub)) if sub else "lkm"
            label = f"Let's Know More · {norm(sub)}" if sub else "Let's Know More"
        elif re.match(r"^Assessment", h, re.I):
            key = "as-" + _slug(h)
            label = h
        elif re.match(r"^Songs?", h, re.I):
            key = "song-" + _slug(h)
            label = f"{h} · {norm(sub)}" if sub else h
        else:
            key = "apx-" + _slug(h)
            label = h
        return ("unit", key, "", label, page)
    # 无页码、无前缀的纯主题名：多半是 Let's Know More 的副标题
    plain = norm(head if not sub else sub)
    if plain in subs:
        return ("unit", subs[plain], "", f"Let's Know More · {plain}", page)
    if re.match(r"^Unit\s*\d+", t, re.I):
        return None
    return ("unit", "lkm-" + _slug(plain), "", plain, page)


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


# 落盘的容器：2026-12-27 起换 AAC 32k 单声道（.m4a，全平台含 Safari/iPad；
# 12 册 325.9 MB → 约 181 MB）。换回旧的 64k MP3 只改这一行，en_audio_build 按后缀选编码。
EXT = ".m4a"


def slug_file(kind: str, key: str, part: str) -> str:
    if kind == "sec":
        no, _, sub = key.partition(".")
        if no.startswith("R"):
            # Revision 一节里有 A/B（或 C/D）两条，必须带板块字母，否则互相覆盖
            return f"r{no[1:]}-{sub.lower()}-{part.lower()}{EXT}"
        return f"u{no}-l{sub}-{part.lower() or 'x'}{EXT}"
    if kind == "page":
        return f"{key}{EXT}"
    if part == "vocab":
        return f"u{key[1:]}-vocab{EXT}"
    return f"{key}{EXT}"


def build_book(book_id: str, verbose=True) -> dict:
    src_dir, gk = BOOKS[book_id]
    d = RAW / src_dir
    book = json.loads((SECT / f"{book_id}.json").read_text(encoding="utf-8"))
    secs = {s["no"]: s for s in book["sections"]}

    files = [p for p in sorted(d.iterdir())
             if p.suffix.lower() == ".mp3" and (m0 := GRADE.search(p.name))
             and (m0.group(1) + m0.group(2)) == gk]
    other_book = [p.name for p in sorted(d.iterdir())
                  if p.suffix.lower() == ".mp3" and p not in files]

    if src_dir == "audio_人教版":
        def parse(p):
            hit = rj_key(tail_of(p.name), secs)
            return hit + (None,) if hit else None
    else:
        # 先扫一遍 Let's Know More 的副标题，纯主题名的文件靠它认领
        subs = {}
        for p in files:
            t = p.name.split("册", 1)[1].lstrip(" -·•.") if "册" in p.name else p.name
            t = re.sub(r"^P\d+\s*", "", t).replace("_", " _ ")
            if " _ " in t:
                h, s2 = t.split(" _ ", 1)
                h2 = h.strip().replace("’", "'").replace("！", "!").replace("？", "?")
                if re.match(r"^Let'?s Know More$", h2, re.I):
                    k = _slug(s2.strip().replace("’", "'").replace("！", "!").replace("？", "?"))
                    subs[s2.strip().replace("’", "'").replace("！", "!").replace("？", "?")] = "lkm-" + k
        parse = lambda p: xs_parse(p.name, subs)

    cand = defaultdict(lambda: defaultdict(list))      # (kind,key,part) → style → [(size, path, label)]
    styles_cov = defaultdict(set)                      # style → {(kind,key,part)}
    pages_cov = defaultdict(set)                       # style → 带 P 页码的 key 数（湘少用）
    unmapped = []
    for p in files:
        hit = parse(p)
        if not hit:
            unmapped.append(p.name)
            continue
        kind, key, part, label, page = (hit + (None,))[:5] if len(hit) == 4 else hit
        st = style_of(p.name)
        cand[(kind, key, part)][st].append((p.stat().st_size, p, label, page))
        styles_cov[st].add((kind, key, part))
        if page:
            pages_cov[st].add((kind, key, part))

    # 主套 = 覆盖 key 最多的体例；湘少再看带页码的条数（有 P 的版本信息更全）；并列比体积
    def vol(st):
        return sum(sz for v in cand.values() for sz, *_ in v.get(st, []))
    order = sorted(styles_cov,
                   key=lambda s: (-len(styles_cov[s]), -len(pages_cov[s]), -vol(s)))

    def best_of(items):
        """同一 key 里选：标签信息更全的优先，其次体积更大。"""
        return max(items, key=lambda x: (len(x[2]) > 2, x[0]))

    picked, fallback = {}, 0
    for key, per_style in cand.items():
        main = per_style.get(order[0]) or []
        if main:
            best = best_of(main)
            # 主套里有时只剩「A」「B 2」这种被删了板块名的文件名：到副套取更完整的标签，
            # 只补标签、不改「本册一套体例贯穿」的选择
            if len(best[2]) <= 2:
                alt = [x for st in order[1:] for x in per_style.get(st, []) if len(x[2]) > 2]
                if alt:
                    best = max(alt, key=lambda x: x[0])
        else:
            best = None
            for st in order[1:]:
                if per_style.get(st):
                    best = best_of(per_style[st])
                    fallback += 1
                    break
        picked[key] = best

    out = {"book_id": book_id, "source": src_dir, "grade": gk,
           "style_cover": {s: len(styles_cov[s]) for s in order},
           "sections": defaultdict(list), "units": defaultdict(list),
           "unmapped": unmapped}
    for (kind, key, part), (size, path, label, page) in sorted(picked.items()):
        row = {"label": label, "file": "audio/" + slug_file(kind, key, part),
               "src": path.name, "kb": round(size / 1024), "dur": None}
        # scope 决定能不能「漂」到节页：unit=整单元录音（湘少，任何一节都能放），
        # vocab/apx=单词表与附录（只在单元页/册桥摆），sec=本节板块
        if kind == "sec":
            row["scope"] = "sec"
        elif re.match(r"^u\d+$", key):
            row["scope"] = "unit" if part != "vocab" else "vocab"
        else:
            row["scope"] = "apx"
        if page:
            row["page"] = page
        out["sections" if kind == "sec" else "units"][key].append(row)

    # 按节号/页码排序，写盘（indent=1 + LF，和别的派生数据一致）
    for k in ("sections", "units"):
        out[k] = {kk: out[k][kk] for kk in sorted(out[k], key=_sort_key)}
    dst = DERIVED / book_id / "audio_map.json"
    # 重跑时沿用旧表的时长，免得 en_audio_build 把几百条又 probe 一遍。
    # 按**去扩展名的 stem** 匹配：换容器（.mp3 → .m4a）后时长照样继承。
    old_dur = {}
    if dst.exists():
        try:
            old = json.loads(dst.read_text(encoding="utf-8"))
            for g in ("sections", "units"):
                for v in (old.get(g) or {}).values():
                    for r in v:
                        old_dur[Path(r.get("file") or "").stem] = r.get("dur")
        except Exception:
            pass
    for g in ("sections", "units"):
        for v in out[g].values():
            for r in v:
                stem = Path(r["file"]).stem
                if not r.get("dur") and old_dur.get(stem):
                    r["dur"] = old_dur[stem]

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8", newline="\n")

    if verbose:
        n_sec = len(out["sections"])
        n_ent = sum(len(v) for v in out["sections"].values())
        n_unit = sum(len(v) for v in out["units"].values())
        print(f"{book_id}: 主套 {order[0] if order else '-'} "
              f"（各体例覆盖 {out['style_cover']}）")
        print(f"  节级 {n_sec} 节 / {n_ent} 条；单元附录 {n_unit} 条；"
              f"跨套补 {fallback} 条；未认领 {len(unmapped)}；他册 {len(other_book)}")
        if unmapped:
            for n in unmapped[:8]:
                print("    !", n)
            if len(unmapped) > 8:
                print(f"    … 另 {len(unmapped) - 8} 个")
    return out


def _sort_key(k: str):
    m = re.match(r"^R?(\d+)", k)
    return (int(m.group(1)) if m else 99, k)


def main(argv):
    targets = argv[1:] or list(BOOKS)
    tot = 0
    for b in targets:
        if b not in BOOKS:
            print(f"跳过 {b}（无配套音频目录映射）")
            continue
        out = build_book(b)
        tot += sum(len(v) for v in out["sections"].values())
    print(f"合计节级音频 {tot} 条")


if __name__ == "__main__":
    main(sys.argv)
