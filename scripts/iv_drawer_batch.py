# -*- coding: utf-8 -*-
"""小学数节页互动课件：页内抽屉注入 + 就近教材页紧凑条（批量、幂等）。

为什么需要这个脚本
------------------
节页由 section_page.py 生成，但历史产物在「右侧分屏抽屉 / 就近紧凑条」特性之前落盘，
整节重建又会带入与本特性无关的模板/数据漂移。本脚本对已落盘 HTML 做最小后处理：

  phase=inject   给 href 指向 interactive/ 的 .widget-card 追加 js-iv-card，
                 并在 </body> 前插入与 section_page.IV_BLOCK 同源的抽屉块（幂等）。
  phase=relocate 把能定位到「教材第 N 页」的互动大卡换成 .iv-inline 紧凑条，
                 插到该页 <figure> + <p class="figcap"> 之后；定位不到的保留原卡
                 （仍可点抽屉），绝不硬插。

就近粒度（用户 2026-12-31 拍板）
--------------------------------
每个课件只放一条紧凑条，落在其对应教材范围的**起始页**页标之后；副标注明完整
范围与探究数（如「对应教材 p14–20 · 4 个探究」）。多 tab 课件（一节一个、内含
2–4 个探究、分别对应多页）不重复铺入口——课件暂不支持按 tab 直达，重复放置只会
让同一入口在多页出现且打开仍停在首个 tab。单页/单例课件就落在该页，例号优先于
探究数显示。

定位信号（按可靠性，候选页均须在该节 figcap/alt 页码集合内）
------------------------------------------------------------
1. --anchors 手工覆盖 {课件文件名: {"after_page": N, "sub": "..."}}（最高优先）；
2. 课件 <script> 内各 tab 的 scope「对应教材第 X–Y 页（图名）」：取覆盖页中最小
   且命中本页页标的一页（起始优先），并统计 tab/探究数；另有「教材第 N 页例 M」
   时在副标带例号；
3. 课件首屏可见声明「教材第 X–Y 页」：起始页 X 优先，X 不在页标集合时取范围内
   最小命中页，再退末页 Y；
4. 卡片 .wc-desc 中的页码（按出现顺序取首个命中）；
5. 卡片紧邻的 figcap（仅当前面信号全缺时；文末卡片区的最后一张卡不会被误判，
   因为 2/3/4 通常已命中，且 dom 仅作兜底）。

目标页必须在该节 HTML 的 figcap/alt 页码集合内；否则判 B 类保留文末大卡（仍可点
抽屉），绝不硬插。g3a/g3b 等正文重建页没有整页教材扫描图与页标，会整体落 B 类，
属预期（用户已确认本批不硬插、后续再按例题/插图人工锚定）。

用法（默认 dry-run，不写盘）
----------------------------
  python scripts/iv_drawer_batch.py --book math-g1a
  python scripts/iv_drawer_batch.py --book math-g1a --apply
  python scripts/iv_drawer_batch.py --book math-g1a --phase inject --apply
  python scripts/iv_drawer_batch.py --files output/web/prim/math/math-g5a/math-g5a-3-2.html
  python scripts/iv_drawer_batch.py --anchors E:/Temp/iv-drawer/anchors.json --apply

幂等：inject 见 id="ivDock" 跳过；relocate 只处理仍是 .widget-card 的卡，
已转成 .iv-inline 的节点不再触碰，可重复运行。写盘保留原文件 CRLF/LF。
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import section_page as sp  # noqa: E402

WEB = ROOT / "output/web/prim/math"
IV = sp.IV_BLOCK.strip("\n")

# ── 正则 ────────────────────────────────────────────────────────────────────
A_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.S | re.I)
HEAD_RE = re.compile(r"<a\b[^>]*>", re.S | re.I)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)
CLASS_RE = re.compile(r'class=["\']([^"\']*)["\']', re.I)
TITLE_RE = re.compile(r'class="wc-title"[^>]*>(.*?)</span>', re.S)
DESC_RE = re.compile(r'class="wc-desc"[^>]*>(.*?)</span>', re.S)
FIGCAP_RE = re.compile(r'<p class="figcap">\s*教材第\s*(\d+)\s*页\s*</p>', re.I)
ALT_PAGE_RE = re.compile(r'alt=["\'][^"\']*?教材第\s*(\d+)\s*页[^"\']*["\']', re.I)
FIG_BLOCK_RE = re.compile(
    r'(<figure\b[^>]*>.*?</figure>)\s*(<p class="figcap">[^<]*</p>)?',
    re.S | re.I,
)
CN_PAGE_RE = re.compile(r"第\s*(\d+)\s*(?:[–\-—~～]\s*(\d+)\s*)?页")
P_PAGE_RE = re.compile(r"(?<![A-Za-z])[pP]\s*(\d+)\s*(?:[–\-—~～]\s*(\d+)\s*)?")
SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.S | re.I)
STYLE_RE = re.compile(r"<style\b[^>]*>.*?</style>", re.S | re.I)
TAG_RE = re.compile(r"<[^>]+>")
DECL_RE = re.compile(r"教材第\s*(\d+)\s*(?:[–\-—~～]\s*(\d+)\s*)?页")
# 旧模板：scope/正文里精确到例号「教材第 N 页例 M」
EX_RE = re.compile(r"教材第\s*(\d+)\s*页\s*例\s*(\d+)")
# 新模板：每个探究 tab 的 scope 字段「对应教材第 X–Y 页（图名）」
TAB_SCOPE_RE = re.compile(
    r'scope\s*:\s*["\']对应教材第\s*(\d+)\s*(?:[–\-—~～]\s*(\d+)\s*)?\s*页'
)
# 宽松兜底：任意位置的「对应教材第 X–Y 页」
DY_PAGE_RE = re.compile(r"对应教材第\s*(\d+)\s*(?:[–\-—~～]\s*(\d+)\s*)?\s*页")
INTERACTIVE_HREF_RE = re.compile(r'''href=["']interactive/''', re.I)

# 与 g5a3.2 样板一致的图标（菱形探究）
ICON_SVG = (
    '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<polygon points="12 2 22 8.5 12 15 2 8.5 12 2"/>'
    '<polyline points="2 15.5 12 22 22 15.5"/></svg>'
)

# inject 阶段：只给 href 指向 interactive/ 的 widget-card 开标签加 class
INJECT_TAG_RE = re.compile(
    r'<a\b(?=[^>]*class="[^"]*widget-card)(?=[^>]*href="interactive/)[^>]*>',
    re.I,
)


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub("", s or "")).strip()


def read_text(path: pathlib.Path):
    raw = path.read_bytes()
    return raw.decode("utf-8"), (b"\r\n" in raw)


def write_text(path: pathlib.Path, text: str) -> None:
    # newline="" 不做换行转换，保留原文 CRLF/LF
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def visible_text(html: str) -> str:
    h = SCRIPT_RE.sub(" ", html)
    h = STYLE_RE.sub(" ", h)
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", h))


def courseware_signal(book_dir: pathlib.Path, src: str) -> dict:
    """课件页码信号。

    返回：
      decl       首屏可见的整节/标题范围 (x, y) 或 None；
      ranges     各探究 tab 的「对应教材第 X–Y 页」区间（去重保序）；
      tab_count  探究 tab 数（含同页重复，用于副标「N 个探究」）；
      ex         精确到例号的 (page, ex) 或 None。
    """
    empty = {"decl": None, "ranges": [], "tab_count": 0, "ex": None}
    p = book_dir / "interactive" / src
    if not p.exists():
        return empty
    raw = p.read_text(encoding="utf-8", errors="replace")
    vis = visible_text(raw)

    decl = None
    dm = DECL_RE.search(vis)
    if dm:
        decl = (int(dm.group(1)), int(dm.group(2) or dm.group(1)))

    tab_hits = TAB_SCOPE_RE.findall(raw)
    if tab_hits:
        tab_count = len(tab_hits)
        raw_ranges = [(int(a), int(b) if b else int(a)) for a, b in tab_hits]
    else:
        dy_hits = DY_PAGE_RE.findall(raw)
        tab_count = len(dy_hits)
        raw_ranges = [(int(a), int(b) if b else int(a)) for a, b in dy_hits]

    ranges, seen = [], set()
    for a, b in raw_ranges:
        if (a, b) not in seen:
            seen.add((a, b))
            ranges.append((a, b))

    em = EX_RE.search(raw)
    ex = (int(em.group(1)), int(em.group(2))) if em else None
    return {"decl": decl, "ranges": ranges, "tab_count": tab_count, "ex": ex}


def desc_pages(desc: str):
    out, seen = [], set()
    for rx in (CN_PAGE_RE, P_PAGE_RE):
        for m in rx.finditer(desc or ""):
            pg = int(m.group(2) or m.group(1))
            if pg not in seen:
                seen.add(pg)
                out.append(pg)
    return out


def dom_adjacent(art: str, start: int):
    """卡起始位置前，最后一个 figcap 到卡之间只有空白时，返回该页，否则 None。"""
    pre = art[max(0, start - 400):start]
    caps = list(FIGCAP_RE.finditer(pre))
    if not caps:
        return None
    last = caps[-1]
    if re.fullmatch(r"\s*", pre[last.end():]):
        return int(last.group(1))
    return None


def build_inline(href: str, title: str, sub: str, full_desc: str) -> str:
    sub_html = f'<span class="ivi-sub">{htmllib.escape(sub, quote=True)}</span>' if sub else ""
    tip = htmllib.escape(full_desc or title, quote=True)
    return (
        f'<a class="iv-inline js-iv-card" href="{href}" target="_blank" rel="noopener" title="{tip}">'
        f'<span class="ivi-ico" aria-hidden="true">{ICON_SVG}</span>'
        f'<span class="ivi-main"><span class="ivi-t">{htmllib.escape(title, quote=True)}</span>'
        f'{sub_html}</span>'
        f'<span class="ivi-cta">打开互动 ↗</span></a>'
    )


def inject_file(path: pathlib.Path, text: str, crlf: bool, apply: bool, stats: dict) -> str:
    if 'id="ivDock"' in text:
        stats["inject_skip"] += 1
        return text
    n = 0

    def add_cls(m: re.Match) -> str:
        nonlocal n
        tag = m.group(0)
        if "js-iv-card" in tag:
            return tag
        n += 1
        if 'class="widget-card"' in tag:
            return tag.replace('class="widget-card"', 'class="widget-card js-iv-card"', 1)
        return re.sub(
            r'(class="[^"]*widget-card)(\s|"|[^"]*")',
            lambda mm: mm.group(1) + " js-iv-card" + mm.group(2),
            tag, count=1,
        )

    text2 = INJECT_TAG_RE.sub(add_cls, text)
    if n == 0:
        # 没有互动主卡（例如只有 toc-widget 胶囊的单元/册页）：不插抽屉块，避免污染无关页面
        stats["inject_skip"] += 1
        return text
    if "</body>" not in text2:
        raise SystemExit(f"缺少 </body>：{path}")
    block = IV.replace("\n", "\r\n") if crlf else IV
    nl = "\r\n" if crlf else "\n"
    text2 = text2.replace("</body>", block + nl + "</body>", 1)
    stats["inject_files"] += 1
    stats["inject_cards"] += n
    if apply:
        write_text(path, text2)
    return text2


def relocate_file(path: pathlib.Path, text: str, anchors: dict, apply: bool, stats: dict,
                  details: list) -> str:
    am = re.search(r"(<article\b[^>]*>)(.*)(</article>)", text, re.S)
    if not am:
        return text
    art = am.group(2)
    book_dir = path.parent

    # page -> 锚点串（figure + 可选 figcap）
    figs = {}
    for fm in FIG_BLOCK_RE.finditer(art):
        pm = ALT_PAGE_RE.search(fm.group(1))
        if not pm and fm.group(2):
            pm = re.search(r"教材第\s*(\d+)\s*页", fm.group(2))
        if pm:
            figs.setdefault(int(pm.group(1)), fm.group(0))
    fset = set(figs)

    # 收集仍是大卡的 interactive 入口（已转 iv-inline 的跳过）
    cards = []
    for m in A_RE.finditer(art):
        tag = m.group(0)
        head = tag[: tag.find(">") + 1]
        cm = CLASS_RE.search(head)
        cls = cm.group(1) if cm else ""
        hm = HREF_RE.search(head)
        href = hm.group(1) if hm else ""
        if "interactive/" not in href or "widget-card" not in cls:
            continue
        src = href.split("interactive/", 1)[1].split("?", 1)[0].split("#", 1)[0]
        tm = TITLE_RE.search(tag)
        dm = DESC_RE.search(tag)
        cards.append({
            "span": m.span(), "raw": tag, "href": href, "src": src,
            "title": clean(tm.group(1)) if tm else "互动课件",
            "desc": clean(dm.group(1)) if dm else "",
        })
    if not cards:
        return text

    # 占位：仅把目标互动大卡替换成占位符，避免剪切/插入时位置偏移。
    # 占位 idx 按文档顺序递增，与 cards 列表下标一致。
    placeholders = {}

    def to_ph_target(m: re.Match) -> str:
        tag = m.group(0)
        head = tag[: tag.find(">") + 1]
        cm = CLASS_RE.search(head)
        cls = cm.group(1) if cm else ""
        hm = HREF_RE.search(head)
        href = hm.group(1) if hm else ""
        if "interactive/" in href and "widget-card" in cls:
            idx = len(placeholders)
            placeholders[idx] = tag
            return f"@@IVCARD_{idx}@@"
        return tag

    art2 = A_RE.sub(to_ph_target, art)

    inserts = {}   # page -> [inline,...]
    restore = {}   # idx -> raw（B 类）

    # 占位 idx 与 cards 下标一一对应（均按文档顺序）
    for idx, c in enumerate(cards):
        src = c["src"]
        manual = anchors.get(src) or {}
        sig = courseware_signal(book_dir, src)
        decl = sig["decl"]
        ranges = sig["ranges"]
        tab_count = sig["tab_count"]
        ex = sig["ex"]
        dp = desc_pages(c["desc"])
        adj = dom_adjacent(art, c["span"][0])

        target = None
        source = None
        rng = None
        sub = manual.get("sub")

        def first_in_figs(pages):
            for pg in pages:
                if pg in fset:
                    return pg
            return None

        if manual.get("after_page"):
            pg = int(manual["after_page"])
            if pg in fset:
                target, source = pg, "manual"

        # 2) 各 tab scope：起始页优先（起始 tab 首页 → 覆盖页内最小命中）；
        #    rng 取 scope 并集 min–max，仅供副标展示完整范围。
        if target is None and ranges:
            rng = (min(a for a, _ in ranges), max(b for _, b in ranges))
            starts = [a for a, _ in ranges]
            covered = sorted({p for a, b in ranges for p in range(a, b + 1)})
            cand = starts + [p for p in covered if p not in starts]
            target = first_in_figs(cand)
            if target is not None:
                source = "scope-start"

        # 3) 首屏可见范围：起始 X 优先，X 缺失时取范围内最小命中，最后退末页 Y
        if target is None and decl:
            x, y = decl
            rng = (x, y)
            cand = [x] + [p for p in range(x + 1, y + 1)]
            target = first_in_figs(cand)
            if target is not None:
                source = "decl-start"

        # 4) 卡片描述页码（按出现顺序）
        if target is None:
            target = first_in_figs(dp)
            if target is not None:
                source = "desc"

        # 5) DOM 相邻页标兜底
        if target is None and adj is not None and adj in fset:
            target, source = adj, "dom-adjacent"

        if target is not None and target in figs:
            if not sub:
                if rng:
                    x, y = rng
                    base = f"对应教材 p{x}" if x == y else f"对应教材 p{x}–{y}"
                else:
                    base = f"对应教材 p{target}"
                if ex and ex[0] == target:
                    sub = f"{base} · 例{ex[1]}"
                elif tab_count and tab_count >= 2:
                    sub = f"{base} · {tab_count} 个探究"
                else:
                    sub = base
            inline = build_inline(c["href"], c["title"], sub, c["desc"])
            inserts.setdefault(target, []).append(inline)
            stats["A_move"] += 1
            stats["src_" + source] = stats.get("src_" + source, 0) + 1
            details.append((path.name, src, target, source, "move", sub))
        else:
            reason = "no-fig-anchor" if not figs else (
                "page-not-in-figs" if (decl or ranges or ex or dp or manual) else "no-page-signal")
            restore[idx] = c["raw"]
            stats["B_keep"] += 1
            stats["B_" + reason] = stats.get("B_" + reason, 0) + 1
            details.append((path.name, src, None, reason, "keep", ""))

    # 先还原 B 类占位、移除 A 类占位
    for idx in range(len(cards)):
        ph = f"@@IVCARD_{idx}@@"
        if idx in restore:
            art2 = art2.replace(ph, restore[idx], 1)
        else:
            art2 = art2.replace(ph, "", 1)

    # 插入就近紧凑条；anchor 缺失则该页卡回退为原卡（安全兜底）
    for page, inlines in inserts.items():
        anchor = figs[page]
        if anchor not in art2:
            stats["anchor_missing"] += 1
            # 该页所有卡回退：无法在此精确取回（占位已清），记错误并跳过插入
            print(f"  WARN anchor p{page} 缺失，跳过插入：{path.name}")
            continue
        art2 = art2.replace(anchor, anchor + "".join(inlines), 1)

    art2 = re.sub(r"@@IVCARD_\d+@@", "", art2)
    out = text[: am.start(2)] + art2 + text[am.end(2):]
    if apply:
        write_text(path, out)
    return out


def has_target_card(text: str) -> bool:
    """只认 <article> 内的互动主卡（widget-card）或已就近的 iv-inline；
    单元/册页上的 toc-widget 胶囊不算，避免给无关页面注入抽屉。"""
    am = re.search(r"(<article\b[^>]*>)(.*)(</article>)", text, re.S)
    if not am:
        return False
    art = am.group(2)
    for m in A_RE.finditer(art):
        tag = m.group(0)
        head = tag[: tag.find(">") + 1]
        if "interactive/" not in head:
            continue
        cm = CLASS_RE.search(head)
        cls = cm.group(1) if cm else ""
        if "widget-card" in cls or "iv-inline" in cls:
            return True
    return False


def collect_files(args) -> list[pathlib.Path]:
    if args.files:
        return [pathlib.Path(x) for x in args.files]
    books = args.book or sorted(p.name for p in WEB.glob("math-g*") if p.is_dir())
    paths = []
    for b in books:
        paths.extend(sorted((WEB / b).glob("*.html")))
    return paths


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--book", action="append", help="册目录名，如 math-g1a；可多次")
    ap.add_argument("--anchors")
    ap.add_argument("--phase", choices=["all", "inject", "relocate"], default="all")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)

    anchors = {}
    if args.anchors:
        anchors = json.loads(pathlib.Path(args.anchors).read_text(encoding="utf-8"))

    stats = {"inject_files": 0, "inject_cards": 0, "inject_skip": 0,
             "A_move": 0, "B_keep": 0, "anchor_missing": 0}
    details = []
    targets = []
    for p in collect_files(args):
        if not p.exists():
            print("MISSING", p)
            continue
        text, crlf = read_text(p)
        if not has_target_card(text):
            continue
        targets.append(p)
        if args.phase in ("all", "inject"):
            text = inject_file(p, text, crlf, args.apply, stats)
        if args.phase in ("all", "relocate"):
            relocate_file(p, text, anchors, args.apply, stats, details)

    mode = "APPLY" if args.apply else "DRY "
    print(f"\n===== {mode} 目标文件 {len(targets)} 个 =====")
    for k, v in sorted(stats.items()):
        print(f"  {k:18s} {v}")
    print("\n-- 兜底保留明细（B） --")
    for row in details:
        if row[4] == "keep":
            print("  KEEP", row[0], row[1], row[3])
    print("\n-- 就近移动抽样（前 24） --")
    moved = [r for r in details if r[4] == "move"]
    for row in moved[:24]:
        print("  MOVE", row[0], "p%s" % row[2], row[3], row[1], "|", row[5])
    print(f"\n移动 {len(moved)} 张，保留 {sum(1 for r in details if r[4]=='keep')} 张")
    if not args.apply:
        print("dry-run 完成，加 --apply 写盘")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
