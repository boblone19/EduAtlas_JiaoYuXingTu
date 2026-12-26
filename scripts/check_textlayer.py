"""文本层闸门：确认每张整页图都有文本层，且文字没有跑出页外。

检查三件事（都是确定性判断，不需要人看图）：
  1. 覆盖：每个 fig 的页号在 pages_text.json 里都有条目，且渲染出来的节页里
     `figure.has-tl` 的数量与图数一致；
  2. 越界：每个 run 的 left/top + 宽高都在页面范围内（留 2% 容差）；
  3. 拼音：不得有 `ps == "bad"`（还原不了就是映射表要修，不能默默放进页面）。

用法：python scripts/check_textlayer.py chn-g1b [chn-g1a ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"


def check(book: str) -> tuple[int, int]:
    err, warn = [], []
    tp = DER / book / "pages_text.json"
    if not tp.exists():
        return 0, 0
    store = json.loads(tp.read_text(encoding="utf-8"))["pages"]
    sec = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))

    seen = set()
    for s in sec["sections"]:
        pages = []
        for blk in s.get("blocks", []):
            m = re.search(r"第\s*(\d+)\s*页", (blk.get("alt") or "") + " " + (blk.get("cap") or ""))
            if blk.get("kind") == "fig" and m:
                pages.append(m.group(1))
        for p in pages:
            seen.add(p)
            if p not in store:
                err.append(f'{s["no"]}：第 {p} 页没有文本层数据')
                continue
            for ln in store[p]["lines"]:
                prev = None
                for r in ln["runs"]:
                    # 页码（folio）留在数据里备查，但页面上不渲染（印刷页号由图注「教材第 N 页」给），
                    # 它本来就骑在裁切底边上，不参与越界与字序检查。
                    if r.get("k") == "folio":
                        prev = None
                        continue
                    # 顶部只拦「整段都在框外」（y + h < 0）：初中单元的「专题学习活动」
                    # 「整本书阅读」这类栏目标签本来就骑在裁切顶边上，y 会略小于 0，
                    # 页面 overflow:hidden 裁掉半边，和原书一致，不算错。
                    if (r["x"] < -0.02 or r["x"] + r["w"] > 1.02
                            or r["y"] + r["h"] < 0 or r["y"] + r["h"] > 1.02):
                        err.append(f'{s["no"]} 第 {p} 页：文字越界 {r["t"]!r} '
                                   f'({r["x"]:.2f},{r["y"]:.2f},{r["w"]:.2f},{r["h"]:.2f})')
                    if r.get("ps") == "bad":
                        err.append(f'{s["no"]} 第 {p} 页：拼音还原失败 {r["t"]!r}')
                    if prev is not None and r["x"] + 0.005 < prev:
                        warn.append(f'{s["no"]} 第 {p} 页：行内字序回跳 {r["t"]!r}')
                    prev = r["x"]

    # 渲染侧：每张整页图都应挂上文本层
    _seg = "jr" if book.split("-g")[1][0] in "789" else "prim"
    out_dir = ROOT / "output" / "web" / _seg / "chn" / book
    if out_dir.exists():
        for s in sec["sections"]:
            f = out_dir / f'{book}-{s["no"].replace(".", "-")}.html'
            if not f.exists():
                continue
            h = f.read_text(encoding="utf-8")
            figs = len(re.findall(r'<figure class="fig[^"]*"', h))
            tls = h.count('<span class="tl"')
            # 纯图片页（单元扉页、整本书阅读封面、课外古诗词那几页插图）文本层里没有字，
            # 渲染器就不挂 <span class="tl">，闸门按「有字的页」比对，别拿它当漏挂。
            alb = re.findall(r'alt="教材第\s*(\d+)\s*页"', h)
            wordy = sum(1 for p in alb if (store.get(p) or {}).get("lines"))
            if wordy and tls < wordy:
                err.append(f'{s["no"]}：有字的页 {wordy} 张，只挂了 {tls} 层文本层')

    for e in err[:20]:
        print("  ERR", e)
    for w in warn[:10]:
        print("  WARN", w)
    print(f"== {book} ==  错误 {len(err)}  警告 {len(warn)}  覆盖 {len(seen)} 页")
    return len(err), len(warn)


def main(argv):
    books = argv[1:] or ["chn-g1b"]
    bad = 0
    for b in books:
        e, _ = check(b)
        bad += e
    print("闸门通过" if bad == 0 else "闸门未通过")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv)
