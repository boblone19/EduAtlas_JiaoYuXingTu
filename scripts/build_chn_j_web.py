# -*- coding: utf-8 -*-
"""初中语文册页：六册单元导航（阅读型，不带练习器）。

和物理 / 化学册页同一套骨架（`phy.html` / `chem.html`），语义按语文改：
一册 = 6 个单元，每单元 = 扉页引导语 + 课文（教读 / 自读*）+ 写作 / 阅读综合实践 /
专题学习活动 / 整本书阅读 / 课外古诗词诵读；「活动·探究」单元里先是任务一/二/三，课文排在任务一里。

数据只读 `data/derived/chn/<book>/outline.json`（extract_chn_junior.py 产出），
不另建知识层：初中语文的颗粒就是「篇目 + 活动」，硬写「这一单元要会」反而注水。

D-228：目录和 URL 跟小学语文并进同一个父目录（`chn/chn-g7a` 这种册次号），
数据格式仍分两套（小学 `knowledge_index.json`，初中 `outline.json`）——
一科一个父目录是 URL 的事，schema 分不分是内容的事，两件事不绑在一起。

输出
- `output/web/jr/chn/<book>/` 节页体系（单元页 + 课时页，由 section_page.py 铺开）；
  本脚本只在还没并进节页体系的册上生成老册页，那 6 册 2026-12-26 已并完，实际全部跳过，
  只负责把 `output/web/_legacy/_redirects/chn-j/` 的跳转壳刷成新目标。
- 旧册架 `output/web/chn/index.html` 已于 D-610 退役（入口＝首页语文页签 `index.html#books-chn`），
  本脚本不再指向它。

用法
    python scripts/build_chn_j_web.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from _redirect import write_stub  # noqa: E402

DERIVED = ROOT / "data" / "derived" / "chn"
TPL = ROOT / "web" / "templates"
OUT = ROOT / "output" / "web" / "chn"
OUT_OLD = ROOT / "output" / "web" / "chn-j"

BOOKS = [
    ("chn-g7a", "七年级上册", "四季 · 至爱亲情 · 学习生活 · 人生之舟 · 动物与人 · 想象之翼"),
    ("chn-g7b", "七年级下册", "杰出人物 · 家国情怀 · 凡人小事 · 中华美德 · 哲理之思 · 科幻探险"),
    ("chn-g8a", "八年级上册", "新闻 · 传记 · 山水 · 散文 · 说明文 · 先秦诗文"),
    ("chn-g8b", "八年级下册", "民俗 · 科学 · 古文 · 演讲 · 游记 · 诸子诗文"),
    ("chn-g9a", "九年级上册", "诗歌 · 议论 · 古文 · 小说 · 议论 · 小说（第六单元源缺）"),
    ("chn-g9b", "九年级下册", "诗歌 · 小说 · 文言 · 文艺论文 · 戏剧 · 古诗文"),
]


def read_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def build_book(book: str, name: str, brief: str) -> dict | None:
    src = DERIVED / book / "outline.json"
    if not src.exists():
        print(f"{book}: 跳过（还没跑 extract_chn_junior.py）")
        return None
    data = read_json(src)
    tpl = (TPL / "chn_j.html").read_text(encoding="utf-8")
    html = (tpl
            .replace("{{TOKENS}}", (TPL / "tokens.css").read_text(encoding="utf-8"))
            .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
            .replace("{{BOOK_TITLE}}", f"语文 <em>{name}</em>")
            .replace("{{PAGE_SUB}}", esc(brief) + "　·　人教 2024 统编版")
            .replace("{{HOME_LABEL}}", "语文")
            .replace("{{BOOK_LABEL}}", name)
            .replace("{{CURRENT_LABEL}}", f"语文 {name}")
            .replace("{{RIGHT_LABEL}}", esc(brief) + "　·　人教 2024 统编版")
            .replace("{{HOME_HREF}}", "../index.html"))
    html = html.replace("{{DATA_JSON}}",
                        json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out = OUT / book
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    return data["stats"]


def retire_old_dir() -> None:
    """D-228：`output/web/chn-j/` 不再是真身。删掉旧产物，按 D-154 的规矩把
    「旧地址 → 新地址」的映射壳存进 `output/web/_legacy/_redirects/chn-j/`，
    原地址必然 404（壳只是存档，不再占着 URL 让人误以为还有两套目录）。"""
    for sub in [None] + [b for b, _, _ in BOOKS]:
        # 壳实际落在 _redirects/chn-j/ 下（册页壳还多一层 chn-g7a/），所以到 output/web/ 是 3 或 4 层
        up = "../../../" if sub is None else "../../../../"
        # 初中 6 册 2026-12-26 已并进节页体系、老 `chn/<book>/index.html` 已删，
        # 壳的目标改指新的册桥 `jr/chn/<book>/<book>-unit.html`（D-610 后册架壳改指首页语文页签）。
        target = up + "index.html#books-chn" if sub is None else f"{up}jr/chn/{sub}/{sub}-unit.html"
        path = os.path.join("output", "web", "_legacy", "_redirects", "chn-j",
                            "index.html" if sub is None else os.path.join(sub, "index.html"))
        write_stub(path, target,
                   "初中语文已并进首页「语文」页签" if sub is None
                   else f"初中语文已并进 <b>jr/chn/</b>（{sub}）",
                   label="首页语文页签" if sub is None else f"jr/chn/{sub}/{sub}-unit.html")
    if OUT_OLD.exists():
        shutil.rmtree(OUT_OLD)
        print(f"删除旧目录 output/web/chn-j/（映射壳存进 _legacy/_redirects/chn-j/）")


def main() -> None:
    n = 0
    for book, name, brief in BOOKS:
        # 已并进节页体系的册（`output/web/jr/chn/<book>/<book>-unit.html` 在）不再生成老册页：
        # 那批册的老页 2026-12-26 已删，这里再生成就是把它复活，册架上会出现两套入口。
        if (ROOT / "output" / "web" / "jr" / "chn" / book / f"{book}-unit.html").exists():
            print(f"{book}: 已并入节页体系（jr/chn/{book}/），跳过老册页")
            continue
        st = build_book(book, name, brief)
        if st:
            n += 1
            print(f"{book}: 单元 {st['units']} · 课文 {st['lessons']}（自读 {st['self_read']}）"
                  f" · 条目 {st['items']} → output/web/chn/{book}/index.html")
    retire_old_dir()
    print(f"{n} 册老册页 → output/web/chn/（其余册已并入 jr/chn/；册架页已于 D-610 退役）")


if __name__ == "__main__":
    main()
