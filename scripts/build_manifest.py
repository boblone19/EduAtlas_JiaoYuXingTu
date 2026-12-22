"""扫描 raw_material 下的教材 PDF，生成素材清单与体检报告。

产出：
  data/manifest.csv   机器可读清单（canonical_id -> 原文件 的权威映射）
  docs/inventory.md   人类可读的素材体检报告

目录约定（2026-12 起）：
  raw_material/<stage>/<subject>/<出版社>_<书名>.pdf
    stage   = elementary-school | junior-high-school | senior-high-school
    subject = chinese | english | mathematics | physics | chemistry
  文件名由 scripts/normalize_names.py 统一生成，本脚本只读、不改名。

canonical_id 规则（下游 extract_* 依赖，改动需谨慎）：
  义务教育（小学/初中）：<subj>-g<年级><a|b>        例 chn-g1a / math-g8b
  高中：               <subj>-s-<bx|xx><册>[-a|-b]  例 math-s-bx1-a
  同名撞号时给非人教社加出版社后缀：math-g7a-hn / eng-g3a-xs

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

STAGES = {"elementary-school": "小学",
          "junior-high-school": "初中",
          "senior-high-school": "高中"}
SUBJECTS = {"语文": "chn", "数学": "math", "英语": "eng",
            "物理": "phy", "化学": "chem"}
SUBJ_CN = {v: k for k, v in SUBJECTS.items()}

# 出版社 → 短码（只在 canonical_id 撞号时用作后缀）
PUBLISHERS = {
    "人教版": "rm", "湘教版": "hn", "湘少版": "xs", "北师大版": "bsd",
    "苏教版": "sj", "沪教版": "hj", "外研版": "wy", "译林版": "yl",
    "教科版": "jk", "冀教版": "jj", "鲁教版": "lj", "浙教版": "zj",
}

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9}
GRADE_CN = {v: k for k, v in CN_NUM.items()}

# 同册次多出版社并存时，谁是 canonical_id 的主用版本（下游派生数据按它建）
DEFAULT_PUB = {("elementary-school", "eng"): "湘少版"}

VOLUME_RE = re.compile(r"([一二三四五六七八九])年级\s*([上下])册")
FULL_VOL_RE = re.compile(r"([一二三四五六七八九])年级\s*全[一1]册")
SENIOR_VOL_RE = re.compile(r"(选择性必修|必修)\s*第?\s*([一二三四五1-5])")
SENIOR_SEM_RE = re.compile(r"(选择性必修|必修)\s*([上中下])册")
EDITION_RE = re.compile(r"（([AB])版）")


def split_name(stem: str) -> tuple[str, str]:
    """拆出出版社前缀与书名主体。没前缀的按人教版。"""
    if "_" in stem:
        head, rest = stem.split("_", 1)
        if head in PUBLISHERS:
            return head, rest
    return "人教版", stem


def parse_meta(path: Path) -> dict:
    """从路径 + 文件名推断学段、科目、出版社、册次。

    只在 "X年级上册/下册" 或 "必修第N册" 上取册次，避免把
    "英语（三年级起点）五年级下册" 误判成三年级。
    """
    stage_dir = path.parent.parent.name
    stage = stage_dir if stage_dir in STAGES else ""
    pub, stem = split_name(path.stem)
    subj_cn = next((k for k in SUBJECTS if k in stem), None)
    if not subj_cn:
        return {"stage": stage, "subject": "", "publisher": pub,
                "grade": "", "semester": "", "volume": "", "canonical_id": ""}
    subj = SUBJECTS[subj_cn]

    m = VOLUME_RE.search(stem)
    if m:
        grade, sem = CN_NUM[m.group(1)], ("a" if m.group(2) == "上" else "b")
        return {"stage": stage, "subject": subj, "publisher": pub,
                "grade": grade, "semester": sem, "volume": f"g{grade}{sem}",
                "canonical_id": f"{subj}-g{grade}{sem}", "edition_tag": ""}

    m = FULL_VOL_RE.search(stem)
    if m:  # 九年级全一册（物理）
        grade = CN_NUM[m.group(1)]
        return {"stage": stage, "subject": subj, "publisher": pub,
                "grade": grade, "semester": "c", "volume": f"g{grade}c",
                "canonical_id": f"{subj}-g{grade}c", "edition_tag": ""}

    m = SENIOR_VOL_RE.search(stem)
    if m:
        kind = "bx" if m.group(1) == "必修" else "xx"
        raw_no = m.group(2)
        no = int(CN_NUM.get(raw_no, raw_no))
        em = EDITION_RE.search(stem)
        tag = em.group(1).lower() if em else ""
        tail = f"-{tag}" if tag else ""
        return {"stage": stage, "subject": subj, "publisher": pub,
                "grade": "", "semester": "", "volume": f"{kind}{no}",
                "canonical_id": f"{subj}-s-{kind}{no}{tail}",
                "edition_tag": tag}

    m = SENIOR_SEM_RE.search(stem)
    if m:  # 语文：必修 上册 / 选择性必修 中册
        kind = "bx" if m.group(1) == "必修" else "xx"
        sem = {"上": "a", "中": "m", "下": "b"}[m.group(2)]
        return {"stage": stage, "subject": subj, "publisher": pub,
                "grade": "", "semester": "", "volume": f"{kind}-{sem}",
                "canonical_id": f"{subj}-s-{kind}-{sem}", "edition_tag": ""}

    return {"stage": stage, "subject": subj, "publisher": pub,
            "grade": "", "semester": "", "volume": "",
            "canonical_id": "", "edition_tag": ""}


def dedupe_ids(rows: list[dict]) -> None:
    """同一 canonical_id 出现多次时，保留「主用版本」，其余加出版社后缀。

    主用版本 = DEFAULT_PUB 指定（小学英语用湘少版，其余用人教版），
    因为下游派生数据就是按它建的。
    """
    default_pub = {(r["stage"], r["subject"]): r["publisher"] for r in rows
                   if (r["stage"], r["subject"]) in DEFAULT_PUB
                   and r["publisher"] == DEFAULT_PUB[(r["stage"], r["subject"])]}
    seen: dict[str, int] = {}
    for r in rows:
        if r["canonical_id"]:
            seen[r["canonical_id"]] = seen.get(r["canonical_id"], 0) + 1
    for r in rows:
        cid = r["canonical_id"]
        if not (cid and seen[cid] > 1):
            continue
        keep = default_pub.get((r["stage"], r["subject"]), "人教版")
        if r["publisher"] != keep:
            r["canonical_id"] = f"{cid}-{PUBLISHERS.get(r['publisher'], 'x')}"
    final: dict[str, list[str]] = {}
    for r in rows:
        if r["canonical_id"]:
            final.setdefault(r["canonical_id"], []).append(r["rel_path"])
    for k, v in final.items():
        if len(v) > 1:
            print(f"  [警告] canonical_id 重复 {k}: {v}")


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


def grade_label(r: dict) -> str:
    if r["grade"]:
        sem = {"a": "上册", "b": "下册", "c": "全一册"}.get(r["semester"], "")
        return f"{GRADE_CN[r['grade']]}年级{sem}"
    if r["volume"]:
        v = r["volume"]
        kind = "必修" if v.startswith("bx") else "选择性必修"
        tail = f"（{r['edition_tag'].upper()}版）" if r.get("edition_tag") else ""
        if v[2:3] == "-":                      # bx-a / xx-m
            sem = {"a": "上册", "m": "中册", "b": "下册"}[v[3:]]
            return f"{kind}{tail} {sem}"
        no = GRADE_CN.get(int(v[2:]), v[2:])   # bx1 / xx2
        return f"{kind}{tail} 第{no}册"
    return ""


def main() -> None:
    files = sorted(RAW.rglob("*.pdf"))
    log = load_rename_log()
    rows = []
    for path in files:
        meta = parse_meta(path)
        # 空文件 / 截断的 PDF（0 字节占位，比如还没补的七下英语）不该让整个库存步骤炸掉，
        # 记一行 status=empty 让人一眼看见缺口。
        if path.stat().st_size == 0:
            print(f"  [空文件] {path.relative_to(ROOT).as_posix()}")
            rows.append({
                **meta, "title": path.stem, "edition": "",
                "rel_path": path.relative_to(ROOT).as_posix(), "size_mb": 0.0,
                "sha256": "", "status": "empty", "pages": 0, "text_chars": 0,
                "median_chars_per_page": 0, "pages_with_text": 0, "text_ratio": 0.0,
                "images": 0, "images_per_page": 0.0, "text_layer": "none",
                "grade_label": grade_label(meta),
            })
            continue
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
        row["grade_label"] = grade_label(row)
        rows.append(row)
        print(f"  {row['canonical_id'] or '??':16s} {row['pages']:>4}p  "
              f"text_ratio={row['text_ratio']:.2f}  {row['text_layer']}  {row['title'][:36]}")

    dedupe_ids(rows)
    rows.sort(key=lambda r: (list(STAGES).index(r["stage"]) if r["stage"] in STAGES else 9,
                             r["subject"], r["grade"] or 99, r["semester"],
                             r["volume"], r["publisher"]))

    fields = ["canonical_id", "stage", "subject", "publisher", "grade", "semester",
              "volume", "grade_label", "title", "edition",
              "rel_path", "size_mb", "pages", "text_chars", "median_chars_per_page",
              "pages_with_text", "text_ratio", "images", "images_per_page",
              "text_layer", "status", "sha256"]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    write_report(rows)
    print(f"\n清单 -> {OUT_CSV}\n报告 -> {OUT_MD}")


def write_report(rows: list[dict]) -> None:
    total_pages = sum(r["pages"] for r in rows)
    total_mb = sum(r["size_mb"] for r in rows)
    lines = [
        "# 素材体检报告",
        "",
        "> 本文件由 `scripts/build_manifest.py` 自动生成，请勿手改。"
        "原始 PDF 位于 `raw_material/`（只读区，文件名由 `scripts/normalize_names.py` 管理）。",
        "",
        f"共 **{len(rows)} 册**，**{total_pages} 页**，**{total_mb / 1024:.2f} GB**，"
        f"覆盖 **{len({r['stage'] for r in rows})} 个学段 / "
        f"{len({r['subject'] for r in rows})} 个科目**。",
        "",
        "## 清单概览",
        "",
        "| 学段 | 科目 | 册数 | 出版社 | 页数 |",
        "| --- | --- | ---: | --- | ---: |",
    ]
    for stage, stage_cn in STAGES.items():
        for subj in SUBJECTS.values():
            group = [r for r in rows if r["stage"] == stage and r["subject"] == subj]
            if not group:
                continue
            pubs: dict[str, int] = {}
            for r in group:
                pubs[r["publisher"]] = pubs.get(r["publisher"], 0) + 1
            pub_str = "、".join(f"{k} {v}" for k, v in pubs.items())
            lines.append(f"| {stage_cn} | {SUBJ_CN[subj]} | {len(group)} | "
                         f"{pub_str} | {sum(r['pages'] for r in group)} |")
    lines.append("")

    for stage, stage_cn in STAGES.items():
        stage_rows = [r for r in rows if r["stage"] == stage]
        if not stage_rows:
            continue
        lines += [f"# {stage_cn}（{len(stage_rows)} 册）", ""]
        for subj in SUBJECTS.values():
            group = [r for r in stage_rows if r["subject"] == subj]
            if not group:
                continue
            lines += [
                f"## {SUBJ_CN[subj]}（{len(group)} 册）",
                "",
                "| canonical_id | 册次 | 出版社 | 页数 | 有文本页占比 | 每页中位字数 | 页均图片 | 文本层 |",
                "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
            ]
            for r in group:
                lines.append(
                    f"| `{r['canonical_id']}` | {r['grade_label']} | {r['publisher']} | "
                    f"{r['pages']} | {r['text_ratio']:.0%} | "
                    f"{r['median_chars_per_page']} | {r['images_per_page']} | {r['text_layer']} |"
                )
            lines.append("")

    rich = [r for r in rows if r["text_layer"] == "rich"]
    sparse = [r for r in rows if r["text_layer"] == "sparse"]
    image_only = [r for r in rows if r["text_layer"] == "image-only"]
    if len(rich) == len(rows):
        lines += [
            "# 结论：内容提取路线",
            "",
            f"**{len(rows)} 册全部带完整文本层，不需要跑 OCR。** 主要成本不在「认字」，而在三件事：",
        ]
    else:
        lines += [
            "# 结论：内容提取路线",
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
