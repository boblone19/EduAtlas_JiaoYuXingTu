"""把内容层 + 知识点层打包成可直接双击打开的纯网页（单文件、数据内联、无需服务器）。

输入
- data/derived/chn/<book>/lessons/*.json        内容层
- data/derived/chn/<book>/knowledge/*.json      知识点层
- data/derived/chn/<book>/knowledge_index.json  全册索引 + 单元目标
- data/knowledge/<book>/addl_lessons.json       课外专项（手写，只有配了的册才有）
- web/templates/{style.css,app.js,chn.html}

输出
- output/web/chn/<book>/index.html    一册一页：左栏课目录 + 右栏三形态（玩一玩 / 想一想 / 学一学）

为什么一册一页：原来是「目录页 + 课页」两页，但两页注入的是同一份全量数据，
每册两个 492 KB 的文件，分页没省下任何东西，反而多一次跳转、目录页和课页各有一套骨架。
现在和数学、英语一样，一册一个文件，左栏一直能看见整册的课。

为什么内联：file:// 下浏览器禁止 fetch 本地 JSON（CORS），拆文件会变成「必须起服务器」，
和「家长双击就能用」的目标冲突。全册 49 课打包后约 900 KB，可接受。

用法
    python scripts/build_web.py [book_id]
"""

from __future__ import annotations

import json
import re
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
    # 不带参数 = 重建全部 12 册（以前默认只建 chn-g1a，其余 11 册停在旧数据上，
    # 改一次册次写法/要素就会只更新一册，页面之间口径不一致）。
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    books = [arg] if arg and arg != "all" else [
        "chn-g%d%s" % (g, s) for g in range(1, 7) for s in "ab"]
    for b in books:
        build_one(b)


def build_one(book: str) -> None:
    base = ROOT / "data" / "derived" / "chn" / book
    out_dir = ROOT / "output" / "web" / "chn" / book

    index = json.loads(read(base / "knowledge_index.json"))
    # 单元扉页的 ◎ 语文要素（scripts/extract_chn_elements.py 从 PDF 抽的原文）。
    # 一二年级教材不明示要素，抽不到就留空，页面退回模板目标，不编造。
    elem_path = base / "unit_elements.json"
    elems = json.loads(read(elem_path)).get("units", {}) if elem_path.exists() else {}
    # 能力线（scripts/build_chn_lines.py 生成）：单元要素按 16 条能力线归并后的前后位置。
    # 一二年级没有要素，这一格自然为空，不补。
    lines_path = ROOT / "data" / "derived" / "chn_lines.json"
    line_book = {}
    if lines_path.exists():
        line_book = json.loads(read(lines_path)).get("by_book", {}).get(book, {})
    for u in index["units"]:
        e = elems.get(u.get("name") or "")
        if not e:
            continue
        u["element"] = [
            {"id": f"el.{book}.{u['unit_id']}.{k + 1}", "type": "element",
             "text": t, "page": e.get("printed_page")}
            for k, t in enumerate(e["items"])
        ]
        u["goals"] = u["element"] + u.get("goals", [])
    for u in index["units"]:
        u["lines"] = line_book.get(u.get("name") or "", [])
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

    # 课外专项（data/knowledge/<book>/addl_lessons.json，手写）：一讲塞成一个「影子课」，
    # 由 unit 决定它出现在左栏哪个单元底下。它们不是教材课目——不进 stats / index /
    # lessonOrder，所以检索页、门户数字、错题本深链都不受影响；只有本册页面多这一条轨道。
    addl_path = ROOT / "data" / "knowledge" / book / "addl_lessons.json"
    addl_meta = None
    if addl_path.exists():
        addl = json.loads(read(addl_path))
        topics = addl["topics"]
        for t in topics:
            t["source"] = "addl"
            lessons[t["id"]] = {
                "content": {
                    "lesson_id": t["id"], "title": t["title"], "type": "addl",
                    "unit": addl["distribution"].get(t["unit"], t["unit"]),
                    "source_pages": {"printed_start": None, "printed_end": None},
                    "blocks": [],
                },
                "knowledge": {"points": [], "unit_id": t["unit"]},
                "extras": [], "homo": [], "addl": t,
            }
        for u in index["units"]:
            here = [t for t in topics if t["unit"] == u["unit_id"]]
            if here:
                u["addl"] = [{"id": t["id"], "no": t["no"], "band": t["band"], "title": t["title"],
                              "series": t.get("series", "")}
                             for t in sorted(here, key=lambda x: x.get("order", x["no"]))]

        # 册级总表：一个只读的「影子页」，把各讲按单元摊平。左栏只能顺着单元撞见，
        # 家长想「这册一共几讲、都挂在哪」时得有这一页。
        groups = []
        for u in index["units"]:
            here = sorted([t for t in topics if t["unit"] == u["unit_id"]],
                          key=lambda x: x.get("order", x["no"]))
            if not here:
                continue
            first = lambda t, k: ((t.get("anchor") or [{}])[0] or {}).get(k)
            # 目录里的单元名偶有「第一单元·识字·识字」这种尾巴重复，只在显示时收一次
            uname = re.sub(r"((?:·[^·]+))\1+$", r"\1", (u["name"] or u["unit_id"]))
            groups.append({
                "unit_id": u["unit_id"], "name": uname,
                "topics": [{
                    "id": t["id"], "no": t["no"], "title": t["title"], "line": t.get("line", ""),
                    "band": t["band"], "quiz": len(t.get("quiz") or []), "drills": len(t.get("drills") or []),
                    "anchor": first(t, "title") or "", "page": first(t, "page"),
                } for t in here],
            })
        lessons["addl-index"] = {
            "content": {"lesson_id": "addl-index", "title": "课外专项 · 总表", "type": "addl",
                        "unit": "", "source_pages": {"printed_start": None, "printed_end": None},
                        "blocks": []},
            "knowledge": {"points": []}, "extras": [], "homo": [], "addlIndex": True,
        }
        lines = []
        for t in topics:
            ln = t.get("line") or ""
            if ln and ln not in lines:
                lines.append(ln)
        addl_meta = {
            "count": len(topics),
            "source_name": addl["source"]["name"],
            "note": addl["source"]["note"],
            "extracted": addl["source"]["extracted"],
            "empty_units": addl["distribution"].get("empty_units", {}),
            "index": {
                "quiz": sum(len(t.get("quiz") or []) for t in topics),
                "drills": sum(len(t.get("drills") or []) for t in topics),
                "groups": groups,
                "lines": lines,
            },
        }
        print(f"{book}: 课外专项 {len(topics)} 讲，挂在 "
              f"{len({t['unit'] for t in topics})} 个单元下")

    data = {
        "bookId": book,
        "bookName": BOOK_NAME.get(book, book),
        "stats": index["stats"],
        # 目录里「第一单元·识字·识字」这类重复尾巴只在显示层收一次，不动派生数据
        "units": [dict(u, name=re.sub(r"((?:·[^·]+))\1+$", r"\1", u["name"])) if u.get("name") else u
                  for u in index["units"]],
        "index": {l["lesson_id"]: l for l in index["lessons"]},
        "lessonOrder": [l["lesson_id"] for l in index["lessons"]],
        "lessons": lessons,
        "addl": addl_meta,
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    css = read(TPL / "tokens.css") + "\n" + read(TPL / "style.css")
    # 错题本与左栏目录两个模块六科共用，先内联它们，再内联语文自己的交互
    js = (read(TPL / "wrongbook.js") + "\n" + read(TPL / "sidenav.js") + "\n"
          + read(TPL / "app.js"))
    out_dir.mkdir(parents=True, exist_ok=True)
    short = BOOK_NAME.get(book, book).replace("语文 ", "")

    html = read(TPL / "chn.html")
    # 页脚那一行只在真的有课外专项的册出现，其余 11 册这处是空串，口径不变
    addl_foot = (
        "<div>绿色「课外专项」是本项目按教材顺序另配的专项练习，<b>不是教材内容</b>："
        f"方法整理自{addl_meta['source_name']}，练习题与答案另编，原卷与解析没有搬进来。</div>"
    ) if addl_meta else ""
    html = (html.replace("{{TITLE}}", f"{BOOK_NAME.get(book, book)} · 学习乐园")
            .replace("{{BOOK_SHORT}}", short).replace("{{CSS}}", css)
            .replace("{{JS}}", js).replace("{{DATA}}", payload)
            .replace("{{ADDL_FOOT}}", addl_foot))
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    print(f"-> {(out_dir / 'index.html').relative_to(ROOT)}  {(out_dir / 'index.html').stat().st_size / 1024:.0f} KB")

    print(f"{book}: 打包 {len(lessons)} 课，数据 {len(payload) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
