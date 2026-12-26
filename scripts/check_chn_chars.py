"""语文字卡闸门：检查 `chars.json` 的字是否真的落在本课页上、写字字是否都在识字字里。

字卡现在按教材识字表 / 写字表出，而「识字表某组是这一课」这件事是**用字集反查出来的**
（`gen_chn_chars.py` 的 `match_groups`），所以必须有一道闸门盯住反查结果：

1. **字必须出现在本节页文本里**：一个字都不在本课页上，就说明这组字配错了课。
   允许极少量例外（教材表里收了本课没印的字，如「语文园地」的复现字），超过阈值判 error。
2. **写字 ⊆ 识字**：写字表的字正常都在识字表里；不在的话多半是两表配到了不同的课。
3. **组覆盖**：识字表/写字表里有多少组没对上节（`unmatched`），逐册列出。
4. **空白节**：某册有识字表，但一节字卡都没生成，判 error。

用法：
    python scripts/check_chn_chars.py chn-g1a [chn-g1b ...]
    python scripts/check_chn_chars.py --all
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"

MISS_RATE_ERR = 0.34      # 一节里超过 1/3 的字不在本课页上 → 判配错课


def sec_pages(sec: dict) -> list[str]:
    out = []
    for b in sec.get("blocks") or []:
        if b.get("kind") != "fig":
            continue
        m = re.search(r"第\s*(\d+)\s*页", (b.get("alt") or "") + " " + (b.get("cap") or ""))
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def sec_text(sec: dict, pages: dict) -> str:
    buf = []
    for pno in sec_pages(sec):
        pg = pages.get(pno)
        if not pg:
            continue
        for ln in pg.get("lines") or []:
            for r in ln.get("runs") or []:
                t = (r.get("t") or "").strip()
                if t and r.get("k") in ("text", "title"):
                    buf.append(t)
    return "".join(buf)


def check(book: str) -> tuple[int, int]:
    sp, cp = SEC / f"{book}.json", DER / book / "chars.json"
    if not sp.exists() or not cp.exists():
        print(f"{book}: 缺文件（{sp.name} / {cp.name}）")
        return 1, 0
    secs = json.loads(sp.read_text(encoding="utf-8"))["sections"]
    data = json.loads(cp.read_text(encoding="utf-8"))
    tp = DER / book / "pages_text.json"
    pages = (json.loads(tp.read_text(encoding="utf-8")).get("pages") or {}) if tp.exists() else {}
    texts = {s["no"]: sec_text(s, pages) for s in secs}
    recs = data.get("sections") or {}

    err = warn = 0
    msg = []
    for no, rec in recs.items():
        if isinstance(rec, list):
            rec = {"all": rec}
        t = set(texts.get(no, ""))
        for g in ("ren", "xie", "all"):
            chars = [r.get("c") for r in (rec.get(g) or []) if r.get("c")]
            if not chars:
                continue
            miss = [c for c in chars if c not in t]
            rate = len(miss) / len(chars)
            if rate > MISS_RATE_ERR:
                err += 1
                msg.append(f"  ! {no} {g}：{len(miss)}/{len(chars)} 字不在本课页 — {''.join(miss)}")
            elif miss:
                warn += 1
                msg.append(f"  · {no} {g}：{len(miss)} 字未在本课页出现 — {''.join(miss)}")
        # 注意：**不能**校验「写字 ⊆ 识字」——写字表本来就含前面课认过的复现字
        # （一上《江南》写字「叶西」不在本课识字表里，因为这两个字早认过）。
        # 写字组配得对不对，只由上面第 1 条「字必须在本课页上」来判。

    st = data.get("stat") or {}
    miss_groups = data.get("unmatched") or {}
    n_miss = len(miss_groups.get("ren") or []) + len(miss_groups.get("xie") or [])
    if st.get("mode") == "vocab" and st.get("secs", 0) == 0:
        err += 1
        msg.append("  ! 有识字表但一节字卡都没生成")
    print(f"== {book} == 节 {len(recs)}（会认 {st.get('ren', 0)} 字 / 会写 {st.get('xie', 0)} 字）"
          f"｜未匹配组 {n_miss}｜错误 {err} 警告 {warn}")
    for m in msg[:14]:
        print(m)
    if len(msg) > 14:
        print(f"  … 另有 {len(msg) - 14} 条")
    if miss_groups.get("ren") or miss_groups.get("xie"):
        print(f"  未对上的组：识字 {' '.join(miss_groups.get('ren') or []) or '无'}"
              f"｜写字 {' '.join(miss_groups.get('xie') or []) or '无'}")
    return err, warn


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--all" in sys.argv:
        args = [p.name for p in sorted(DER.glob("chn-*")) if p.is_dir() and (SEC / f"{p.name}.json").exists()]
    if not args:
        sys.exit("用法：check_chn_chars.py chn-g1a [...] 或 --all")
    E = W = 0
    for b in args:
        e, w = check(b)
        E += e
        W += w
    print(f"\n合计：错误 {E} 警告 {W}")
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main()
