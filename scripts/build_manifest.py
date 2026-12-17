"""扫描 raw_material 下的教材 PDF，生成素材清单与体检报告。

产出：
  data/manifest.csv   机器可读清单（canonical_id -> 原文件 的权威映射）
  docs/inventory.md   人类可读的素材体检报告

约定：raw_material 为只读区，本脚本绝不修改、不重命名原始文件。
用法：python scripts/build_manifest.py
"""

from __future__ import annotations

import csv
import hashlib
import re
import statistics
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material"
OUT_CSV = ROOT / "data" / "manifest.csv"
OUT_MD = ROOT / "docs" / "inventory.md"

SUBJECTS = {"语文": "chn", "数学": "math", "英语": "eng"}
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
GRADE_CN = {v: k for k, v in CN_NUM.items()}


VOLUME_RE = re.compile(r"([一二三四五六])年级\s*([上下])册")


def parse_meta(path: Path) -> dict:
    """从文件名推断册次。只在 "X年级上册/下册" 上取册次，
    避免把 "英语（三年级起点）五年级下册" 误判成三年级。
    """
    name = path.stem
    subj_cn = next((k for k in SUBJECTS if k in name), None)
    m = VOLUME_RE.search(name)
    if not subj_cn or not m:
        return {"canonical_id": "", "subject": SUBJECTS.get(subj_cn or "", ""),
                "grade": "", "semester": ""}
    subj = SUBJECTS[subj_cn]
    grade = CN_NUM[m.group(1)]
    sem = "a" if m.group(2) == "上" else "b"
    return {"canonical_id": f"{subj}-g{grade}{sem}", "subject": subj,
            "grade": grade, "semester": sem}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_pdf(path: Path) -> dict:
    """测量页数、文本层厚度、图片密度——用于判断该册能否直取文本还是必须走 OCR/视觉理解。"""
    with pymupdf.open(path) as doc:
        pages = doc.page_count
        chars_per_page = []
        images = 0
        for page in doc:
            chars_per_page.append(len(page.get_text("text").strip()))
            images += len(page.get_images(full=False))
    pages_with_text = sum(1 for c in chars_per_page if c >= 20)
    return {
        "pages": pages,
        "text_chars": sum(chars_per_page),
        "median_chars_per_page": int(statistics.median(chars_per_page)) if chars_per_page else 0,
        "pages_with_text": pages_with_text,
        "text_ratio": round(pages_with_text / pages, 2) if pages else 0.0,
        "images": images,
        "images_per_page": round(images / pages, 2) if pages else 0.0,
    }


def classify(row: dict) -> str:
    if row["text_ratio"] >= 0.8 and row["median_chars_per_page"] >= 100:
        return "rich"      # 可直接抽取文本
    if row["text_ratio"] >= 0.3:
        return "sparse"    # 文本层不完整，需 OCR 校对补全
    return "image-only"    # 等同于扫描件，走视觉理解/OCR


def load_rename_log() -> dict[str, str]:
    """读取改名记录：sha256 -> 下载时的原始文件名。

    改名后文件名不再携带「2022年版课程标准修订」这类版本信息，
    靠这张表把它补回到清单的 edition 字段里。
    """
    log = ROOT / "data" / "rename_log.csv"
    if not log.exists():
        return {}
    with log.open(encoding="utf-8-sig", newline="") as f:
        return {r["sha256"]: r["old_name"] for r in csv.DictReader(f)}


def infer_edition(stem: str, original: str = "") -> str:
    text = f"{stem} {original}"
    if "2022年版课程标准修订" in text:
        return "2022课标修订"
    return ""


def main() -> None:
    files = sorted(RAW.rglob("*.pdf"))
    log = load_rename_log()
    rows = []
    for path in files:
        meta = parse_meta(path)
        digest = sha256(path)
        row = {
            **meta,
            "title": path.stem,
            "edition": infer_edition(path.stem, log.get(digest, "")),
            "rel_path": path.relative_to(ROOT).as_posix(),
            "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
            "sha256": digest,
            "status": "raw",
            **probe_pdf(path),
        }
        row["text_layer"] = classify(row)
        rows.append(row)
        print(f"  {row['canonical_id'] or '??':12s} {row['pages']:>4}p  "
              f"text_ratio={row['text_ratio']:.2f}  {row['text_layer']}")

    fields = ["canonical_id", "subject", "grade", "semester", "title", "edition",
              "rel_path", "size_mb", "pages", "text_chars", "median_chars_per_page",
              "pages_with_text", "text_ratio", "images", "images_per_page",
              "text_layer", "status", "sha256"]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    write_report(rows)
    print(f"\n清单 -> {OUT_CSV}\n报告 -> {OUT_MD}")


def write_report(rows: list[dict]) -> None:
    subj_cn = {"chn": "语文", "math": "数学", "eng": "英语"}
    total_pages = sum(r["pages"] for r in rows)
    total_mb = sum(r["size_mb"] for r in rows)
    lines = [
        "# 素材体检报告",
        "",
        "> 本文件由 `scripts/build_manifest.py` 自动生成，请勿手改。原始 PDF 位于 `raw_material/`（只读区）。",
        "",
        f"共 **{len(rows)} 册**，**{total_pages} 页**，**{total_mb / 1024:.2f} GB**。",
        "",
    ]
    for subj in ["chn", "math", "eng"]:
        group = sorted((r for r in rows if r["subject"] == subj),
                       key=lambda r: (r["grade"], r["semester"]))
        if not group:
            continue
        lines += [
            f"## {subj_cn[subj]}（{len(group)} 册）",
            "",
            "| canonical_id | 册次 | 页数 | 有文本页占比 | 每页中位字数 | 页均图片 | 文本层 |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
        for r in group:
            label = f"{GRADE_CN[r['grade']]}年级{'上' if r['semester'] == 'a' else '下'}册"
            lines.append(
                f"| `{r['canonical_id']}` | {label} | {r['pages']} | "
                f"{r['text_ratio']:.0%} | {r['median_chars_per_page']} | "
                f"{r['images_per_page']} | {r['text_layer']} |"
            )
        lines.append("")

    rich = [r for r in rows if r["text_layer"] == "rich"]
    sparse = [r for r in rows if r["text_layer"] == "sparse"]
    image_only = [r for r in rows if r["text_layer"] == "image-only"]
    if len(rich) == len(rows):
        lines += [
            "## 结论：内容提取路线",
            "",
            f"**{len(rows)} 册全部带完整文本层，不需要跑 OCR。** 主要成本不在「认字」，而在三件事：",
        ]
    else:
        lines += [
            "## 结论：内容提取路线",
            "",
            f"- rich（可直接抽取文本层）：{len(rich)} 册",
            f"- sparse（需 OCR 补全校对）：{len(sparse)} 册 —— "
            + ("、".join(f"`{r['canonical_id']}`" for r in sparse) or "无"),
            f"- image-only（必须走视觉理解/OCR）：{len(image_only)} 册 —— "
            + ("、".join(f"`{r['canonical_id']}`" for r in image_only) or "无"),
            "",
            "提取链路需同时准备「直取文本」与「OCR」两条分支。主要成本在：",
        ]
    lines += [
        "",
        "1. **版面结构还原** —— 文本是按字符流抽出的，段落、标题、题号、栏目边界要靠坐标重建；",
        "2. **拼音修复** —— 语文册注音被写成 `yWng` / `shM`（带调字母映射成了 ASCII），"
        "需一张声调字母映射表还原，否则拼音数据不可用；",
        "3. **校对抽样** —— 文本层来自第三方 OCR，需按册抽检准确率，再决定全量人工校对的范围。",
        "",
        "另：所有册次均无 PDF 书签，**单元/课文目录必须自己从目录页抽取或人工整理**。",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
