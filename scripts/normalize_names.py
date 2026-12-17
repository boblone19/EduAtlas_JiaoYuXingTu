"""把 raw_material 下数学 / 英语教材的文件名统一成语文的命名风格。

语文现有风格（作为模板）：
    义务教育教科书·语文_一年级上册.pdf

统一后：
    义务教育教科书·数学_一年级上册.pdf
    义务教育教科书·英语_三年级上册.pdf

设计要点
--------
1. 模板不是硬编码的，而是从 chinese/ 目录里真取一个文件名替换科目与册次，
   保证分隔符（· 与 _）与语文完全一致；
2. 改名只动文件名，不动内容；每一条改名连同 SHA-256 写入 data/rename_log.csv，
   即使名字变了也能证明「新名字 == 原文件」；
3. 默认 dry-run，加 --apply 才真正改名；目标文件已存在时一律跳过，绝不覆盖。

用法
----
    python scripts/normalize_names.py           # 预演，只看映射
    python scripts/normalize_names.py --apply   # 真正改名
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_material"
LOG = ROOT / "data" / "rename_log.csv"

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6}
GRADE_CN = {v: k for k, v in CN_NUM.items()}
TARGET_SUBJECTS = {"math": "数学", "english": "英语"}
VOLUME_RE = re.compile(r"([一二三四五六])年级\s*([上下])册")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def chinese_template() -> str:
    """从 chinese/ 里取一个文件名当模板，保证命名风格与之一致。"""
    sample = sorted((RAW / "chinese").glob("*.pdf"))
    if not sample:
        raise SystemExit("未找到 chinese/ 下的样本文件，无法确定命名模板")
    name = sample[0].stem
    if "语文" not in name or not VOLUME_RE.search(name):
        raise SystemExit(f"样本文件名不符合预期模板：{name}")
    return name


def plan() -> list[dict]:
    template = chinese_template()
    rows = []
    for subj_dir, subj_cn in TARGET_SUBJECTS.items():
        base = RAW / subj_dir
        if not base.exists():
            continue
        for path in sorted(base.glob("*.pdf")):
            m = VOLUME_RE.search(path.stem)
            if not m:
                rows.append({"status": "skip", "reason": "无法识别册次", "src": path})
                continue
            grade_cn, sem = m.group(1), m.group(2)
            # 用语文模板换上目标科目与册次
            new_stem = template.replace("语文", subj_cn)
            new_stem = VOLUME_RE.sub(f"{grade_cn}年级{sem}册", new_stem)
            dst = path.with_name(new_stem + ".pdf")
            if dst.name == path.name:
                rows.append({"status": "skip", "reason": "已是目标名", "src": path, "dst": dst})
            elif dst.exists():
                rows.append({"status": "skip", "reason": "目标文件已存在", "src": path, "dst": dst})
            else:
                rows.append({"status": "rename", "src": path, "dst": dst})
    return rows


def main() -> None:
    apply = "--apply" in sys.argv
    rows = plan()
    todo = [r for r in rows if r["status"] == "rename"]

    # 冲突检查：不能有两个源文件指向同一个目标名
    targets = [r["dst"] for r in todo]
    dup = {t for t in targets if targets.count(t) > 1}
    if dup:
        raise SystemExit("目标名冲突，已中止：\n" + "\n".join(str(p) for p in dup))

    print(f"{'将改名' if not apply else '改名'} {len(todo)} 个文件\n")
    for r in todo:
        print(f"  {r['src'].parent.name}/{r['src'].name}")
        print(f"    -> {r['dst'].name}")
    for r in rows:
        if r["status"] == "skip":
            print(f"  跳过（{r['reason']}）：{r['src'].name}")

    if not apply:
        print("\n这是预演，未改动任何文件。确认无误后加 --apply 执行。")
        return

    stamp = datetime.now().isoformat(timespec="seconds")
    log_rows = []
    if LOG.exists():
        with LOG.open(encoding="utf-8-sig", newline="") as f:
            log_rows = list(csv.DictReader(f))
    for r in todo:
        digest = sha256(r["src"])
        r["src"].rename(r["dst"])
        log_rows.append({
            "renamed_at": stamp,
            "subject": r["src"].parent.name,
            "old_name": r["src"].name,
            "new_name": r["dst"].name,
            "rel_path": r["dst"].relative_to(ROOT).as_posix(),
            "sha256": digest,
        })
        print(f"  已改名 -> {r['dst'].name}")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    fields = ["renamed_at", "subject", "old_name", "new_name", "rel_path", "sha256"]
    with LOG.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(log_rows)
    print(f"\n改名完成，映射已记录到 {LOG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
