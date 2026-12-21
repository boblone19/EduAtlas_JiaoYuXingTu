"""从语文教材 PDF 的单元扉页抽「语文要素」（统编版每单元开头那两三条 ◎ 引导语）。

为什么做这件事：`gen_unit_goals.py` 生成的单元目标是用模板拼的
（"学习《{titles}》，正确、流利地朗读"），只证明"这一单元有这几篇课文"，
不包含教材真正的教学指向。四上第一单元的 ◎ 是「边读边想象画面，加深对课文内容的理解」
——这一句才是老师备课的依据，也是跨册串能力线的唯一锚点。

口径
    单元扉页特征：整页去空白后含「第X单元」，且不是目录页（目录页带 .... 引导点）。
    要素行：行首是 ◎；若该条以「，；：、」结尾，说明被 PDF 折行，吃下一行短句续上。
    页脚纯数字即印刷页码。
    抽不到就留空——不编造，页面上退回模板句。

用法
    python scripts/extract_chn_elements.py            # 全部 12 册
    python scripts/extract_chn_elements.py chn-g4a    # 单册
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "raw_material" / "elementary-school" / "chinese"
OUT = ROOT / "data" / "derived" / "chn"

BOOKS = {
    "chn-g1a": "一年级上册", "chn-g1b": "一年级下册",
    "chn-g2a": "二年级上册", "chn-g2b": "二年级下册",
    "chn-g3a": "三年级上册", "chn-g3b": "三年级下册",
    "chn-g4a": "四年级上册", "chn-g4b": "四年级下册",
    "chn-g5a": "五年级上册", "chn-g5b": "五年级下册",
    "chn-g6a": "六年级上册", "chn-g6b": "六年级下册",
}

UNIT_NO = "一二三四五六七八"
NOISE = re.compile(r"^(仅供|第$|[一二三四五六七八]$|单元$|单元\d|\d+$|——)")


def flat(s: str) -> str:
    return re.sub(r"\s+", "", s)


def page_of(page) -> int | None:
    """扉页上的印刷页码：取整页最后一个 1–300 的纯数字行（「仅供…」之类会夹在后面）"""
    found = None
    for line in page.get_text().splitlines():
        s = flat(line)
        if re.fullmatch(r"\d{1,3}", s) and 1 <= int(s) <= 300:
            found = int(s)
    return found


def parse_book(book: str) -> dict:
    # 文件名带出版社前缀（人教版_ / 湘教版_ …），用 glob 取，别写死前缀
    pdf = next(iter(sorted(PDF_DIR.glob(f"*语文_{BOOKS[book]}.pdf"))))
    doc = pymupdf.open(pdf)
    units: dict[str, dict] = {}
    try:
        for i, page in enumerate(doc):
            raw = page.get_text()
            f = flat(raw)
            m = re.search(r"第([一二三四五六七八])单元", f)
            if not m:
                continue
            if "...." in raw:                     # 目录页（引导点是半角句点）
                continue
            printed = page_of(page)
            items: list[str] = []
            cur = ""
            for line in raw.splitlines():
                s = flat(line)
                if not s:
                    continue
                if s.startswith("◎"):
                    if cur:
                        items.append(cur)
                    cur = s.lstrip("◎")
                elif cur and cur[-1] not in "。！？":
                    # 没有句末标点 = PDF 折行，吃下一行短句续上
                    if NOISE.match(s) or s.startswith("◎"):
                        continue
                    if len(s) <= 30:
                        cur += s
            if cur:
                items.append(cur)
            items = [x for x in items if 6 <= len(x) <= 80]
            if len(items) < 1:
                continue
            name = f"第{m.group(1)}单元"
            prev = units.get(name)
            if prev and len(prev["items"]) >= len(items):
                continue
            units[name] = {"items": items, "pdf_page": i + 1, "printed_page": printed}
    finally:
        doc.close()
    return units


def main() -> None:
    targets = sys.argv[1:] or list(BOOKS)
    for book in targets:
        units = parse_book(book)
        d = OUT / book
        d.mkdir(parents=True, exist_ok=True)
        payload = {
            "book_id": book,
            "source": "pdf_unit_opener",
            "note": "单元扉页 ◎ 引导语原文。抽不到即留空，页面退回模板句，不编造。",
            "units": units,
        }
        (d / "unit_elements.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        n = sum(len(u["items"]) for u in units.values())
        print(f"{book}  {len(units)} 单元 · {n} 条要素")
        for name, u in units.items():
            for it in u["items"]:
                print(f"    {name} p{u['printed_page']}: {it}")


if __name__ == "__main__":
    main()
