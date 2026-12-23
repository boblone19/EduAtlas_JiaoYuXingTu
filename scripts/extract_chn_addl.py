"""把「课外专项讲义」（raw_material/elementary-school/<book>-addl/）抽成可回溯的文本层。

这些讲义不是教材：每讲两份 PDF——`随堂笔记`（方法 + 当堂练习 + 答案）与 `通关手册`
（综合卷 + 答案解析）。本项目只借它们的**方法骨架**，页面上的练习题另编；本脚本只负责
把「哪一讲、哪一页、印了什么字」抽出来，供 `data/knowledge/<book>/addl_lessons.json`
（手工整理）逐条回查。

不做语义理解、不做 OCR：这批评测 PDF 自带文本层，但**选项图片、田字格占格图是无文本的**，
遇到这种题文本里只剩「A. B. C.」，页面口径写成「图形题，原卷以图片给出」，不猜。

用法
    python scripts/extract_chn_addl.py [book_id]      # 默认 chn-g1a
输出
    data/derived/chn/<book>/addl/source_text.json
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw_material" / "elementary-school"

# 文件名 → 讲号 / 板块 / 文档类型。文件名本身不太规整（有点号、有空格、有半个括号、
# 有的册没有【板块】），所以只认三个硬锚点：开头的讲号、`【基/阅/作/口】`（可缺）、
# `随堂笔记/通关手册`。板块缺了不猜，交给手工整理时定。
NAME_RE = re.compile(r"^(\d+)[\.、\s]*")
BAND_RE = re.compile(r"[【（(]\s*(基|阅|作|口)\s*[】）)]")
DOC_TYPES = ("随堂笔记", "通关手册")
DOC_SUFFIX_RE = re.compile(r"[（(]?\s*(随堂笔记|通关手册)\s*(pdf)?\s*[）)]?\s*$", re.I)
GRADE_RE = re.compile(r"^[一二三四五六][上下]")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_name(p: Path) -> dict:
    stem = p.stem
    name = p.name
    m = NAME_RE.match(stem)
    no = int(m.group(1)) if m else None
    b = BAND_RE.search(name)
    band = b.group(1) if b else ""
    doc = next((d for d in DOC_TYPES if d in name), "")
    # 标题：去讲号、去【板块】、去文档后缀，剩下的就是讲名（各册写法不一，一律这样收）
    title = NAME_RE.sub("", stem)
    title = BAND_RE.sub("", title)
    title = GRADE_RE.sub("", title)
    title = DOC_SUFFIX_RE.sub("", title)
    title = re.sub(r"[\s　、.．]+", "", title)
    return {"no": no, "band": band, "doc": doc, "title": title}


def pages_of(p: Path) -> list[dict]:
    doc = pymupdf.open(p)
    out = []
    for i, page in enumerate(doc):
        out.append({
            "pdf_page": i + 1,
            "width": round(page.rect.width),
            "height": round(page.rect.height),
            "images": len(page.get_images()),
            "text": page.get_text("text").strip(),
        })
    doc.close()
    return out


def main() -> None:
    book = sys.argv[1] if len(sys.argv) > 1 else "chn-g1a"
    src = RAW / f"{book}-addl"
    if not src.is_dir():
        print(f"{book}: 没有 {src.name}/ 目录，跳过（课外专项不是每册都有）")
        return

    topics: dict[str, dict] = {}
    for p in sorted(src.glob("*.pdf")):
        meta = parse_name(p)
        key = f"{meta['no']:02d}" if meta["no"] is not None else p.stem
        rec = topics.setdefault(key, {
            "no": meta["no"], "band": meta["band"], "title": meta["title"], "files": [],
        })
        # 两册标题写法可能有细微差异（「认识逗号、句号」两册一致），取更长的那个当标题
        if len(meta["title"]) > len(rec["title"]):
            rec["title"] = meta["title"]
        rec["files"].append({
            "doc": meta["doc"], "file": p.name, "bytes": p.stat().st_size,
            "sha256": sha256(p), "pages": pages_of(p),
        })

    for rec in topics.values():
        rec["files"].sort(key=lambda f: DOC_TYPES.index(f["doc"]) if f["doc"] in DOC_TYPES else 9)

    out_dir = ROOT / "data" / "derived" / "chn" / book / "addl"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "book_id": book,
        "source_dir": str(src.relative_to(ROOT)).replace("\\", "/"),
        "note": "课外专项讲义（非教材）。只抽文本层与页码，供 addl_lessons.json 逐条回查；"
                "选项图、田字格占格图无文本，图形题不猜答案。",
        "topics": [topics[k] for k in sorted(topics)],
        "stats": {
            "topics": len(topics),
            "files": sum(len(t["files"]) for t in topics.values()),
            "pages": sum(len(f["pages"]) for t in topics.values() for f in t["files"]),
            "chars": sum(len(pg["text"]) for t in topics.values() for f in t["files"] for pg in f["pages"]),
        },
    }
    dst = out_dir / "source_text.json"
    dst.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    s = payload["stats"]
    print(f"-> {dst.relative_to(ROOT)}  {dst.stat().st_size / 1024:.0f} KB")
    print(f"{book}: {s['topics']} 讲 / {s['files']} 份 / {s['pages']} 页 / {s['chars']} 字")
    for t in payload["topics"]:
        docs = "、".join(f"{f['doc']}{len(f['pages'])}页" for f in t["files"])
        print(f"  {t['no']:>2} 【{t['band']}】{t['title']}  （{docs}）")


if __name__ == "__main__":
    main()
