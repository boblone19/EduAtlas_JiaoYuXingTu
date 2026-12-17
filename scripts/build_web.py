"""把内容层 + 知识点层打包成可直接双击打开的纯网页（单文件、数据内联、无需服务器）。

输入
- data/derived/chn/<book>/lessons/*.json        内容层
- data/derived/chn/<book>/knowledge/*.json      知识点层
- data/derived/chn/<book>/knowledge_index.json  全册索引 + 单元目标
- web/templates/{style.css,app.js,index.html,lesson.html}

输出
- output/web/chn/<book>/index.html    课目总览
- output/web/chn/<book>/lesson.html   单课三形态（玩一玩 / 想一想 / 学一学）

为什么内联：file:// 下浏览器禁止 fetch 本地 JSON（CORS），拆文件会变成「必须起服务器」，
和「家长双击就能用」的目标冲突。全册 49 课打包后约 900 KB，可接受。

用法
    python scripts/build_web.py [book_id]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates"

BOOK_NAME = {
    "chn-g1a": "语文 一年级上册", "chn-g1b": "语文 一年级下册",
    "chn-g2a": "语文 二年级上册", "chn-g2b": "语文 二年级下册",
    "chn-g3a": "语文 三年级上册", "chn-g3b": "语文 三年级下册",
    "chn-g4a": "语文 四年级上册", "chn-g4b": "语文 四年级下册",
    "chn-g5a": "语文 五年级上册", "chn-g5b": "语文 五年级下册",
    "chn-g6a": "语文 六年级上册", "chn-g6b": "语文 六年级下册",
}
BOOKS = list(BOOK_NAME)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def main() -> None:
    book = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    base = ROOT / "data" / "derived" / "chn" / book
    out_dir = ROOT / "output" / "web" / "chn" / book

    index = json.loads(read(base / "knowledge_index.json"))
    # 同音字选字题（scripts/gen_homophone.py 生成）：词来自书末词语表，音来自书末字表
    homo_path = base / "homophone.json"
    homo = json.loads(read(homo_path)) if homo_path.exists() else {}
    lessons = {}
    for p in sorted((base / "lessons").glob("*.json")):
        content = json.loads(read(p))
        lid = content["lesson_id"]
        kpath = base / "knowledge" / f"{lid}.json"
        knowledge = json.loads(read(kpath)) if kpath.exists() else {"points": [], "unit_id": ""}
        lessons[lid] = {"content": content, "knowledge": knowledge, "extras": knowledge.get("extras", []),
                        "homo": homo.get(lid) or []}

    data = {
        "bookId": book,
        "bookName": BOOK_NAME.get(book, book),
        "stats": index["stats"],
        "units": index["units"],
        "index": {l["lesson_id"]: l for l in index["lessons"]},
        "lessonOrder": [l["lesson_id"] for l in index["lessons"]],
        "lessons": lessons,
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    css = read(TPL / "style.css")
    # 错题本模块两个科目共用，先内联它，再内联语文自己的交互
    js = read(TPL / "wrongbook.js") + "\n" + read(TPL / "app.js")
    out_dir.mkdir(parents=True, exist_ok=True)
    short = BOOK_NAME.get(book, book).replace("语文 ", "")

    for tpl_name, title in (
        ("index.html", f"{BOOK_NAME.get(book, book)} · 学习乐园"),
        ("lesson.html", f"一课一页 · {BOOK_NAME.get(book, book)}"),
    ):
        html = read(TPL / tpl_name)
        html = (html.replace("{{TITLE}}", title).replace("{{BOOK_SHORT}}", short)
                .replace("{{CSS}}", css).replace("{{JS}}", js).replace("{{DATA}}", payload))
        (out_dir / tpl_name).write_text(html, encoding="utf-8")
        print(f"-> {(out_dir / tpl_name).relative_to(ROOT)}  {(out_dir / tpl_name).stat().st_size / 1024:.0f} KB")

    print(f"{book}: 打包 {len(lessons)} 课，数据 {len(payload) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
