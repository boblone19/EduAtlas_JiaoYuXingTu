"""把 raw_material 下三个学段、五个科目的教材 PDF 统一改名并按科目分目录归档。

命名规范（与已整理好的 elementary-school 语文/数学一致）
--------------------------------------------------------
    义务教育教科书：<出版社>_义务教育教科书·<科目>_<年级><上|下|全一>册.pdf
        人教版_义务教育教科书·数学_七年级上册.pdf
        湘教版_义务教育教科书·数学_八年级下册.pdf
    普通高中教科书：<出版社>_普通高中教科书·<科目>[（A版）]<必修|选择性必修><…>.pdf
        人教版_普通高中教科书·数学（A版）必修 第二册.pdf
        湘教版_普通高中教科书·数学选择性必修 第一册.pdf

规则（来自需求）
----------------
1. 「义务教育教科书」「普通高中教科书」前统一补 `人教版_`；
2. 已经带 `湘教版` 前缀的不变成人教版，只把 `湘教版-` 统一成 `湘教版_`；
3. `（根据2022年版课程标准修订）`、下载 UUID 与时间戳从文件名移除（版本信息进 manifest 的 edition）；
4. 只改名 + 移动，不删除、不覆盖任何文件；
5. 按科目归入 `chinese/ english/ mathematics/ physics/ chemistry/`。

设计要点
--------
- 默认 dry-run，加 `--apply` 才真正动文件；目标已存在时一律跳过，绝不覆盖；
- 每条改名连同 SHA-256 追加到 `data/rename_log.csv`，即使名字变了也能证明「新名字 == 原文件」；
- 幂等：跑第二遍全部落进「已是目标名」。

用法
----
    python scripts/normalize_names.py              # 预演
    python scripts/normalize_names.py --apply      # 执行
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

LEVELS = ("elementary-school", "junior-high-school", "senior-high-school")
SUBJECT_DIR = {"语文": "chinese", "数学": "mathematics", "英语": "english",
               "物理": "physics", "化学": "chemistry"}

PUBLISHERS = ("人教版", "湘教版", "湘少版", "北师大版", "苏教版", "沪教版",
              "外研版", "译林版", "教科版", "冀教版", "鲁教版", "浙教版")
DEFAULT_PUB = "人教版"

EDITION_RE = re.compile(r"\s*[（(]\s*根据\d{4}年版课程标准修订\s*[）)]\s*")
UUID_RE = re.compile(r"_[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                     r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}(?:_[\d\-]+)?$")
PUB_RE = re.compile(r"^(%s)\s*[_\-—]\s*" % "|".join(PUBLISHERS))
VOLUME_RE = re.compile(r"([一二三四五六七八九])年级\s*(上|下|全一)\s*册")
SENIOR_VOL_RE = re.compile(r"(选择性必修|必修)\s*(?:第([一二三四五])册|([一二三四五\d])|(上册|中册|下册))")

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_stem(stem: str) -> str:
    s = stem.replace("•", "·")
    s = EDITION_RE.sub("", s)
    s = UUID_RE.sub("", s)
    return s.strip()


def split_pub(s: str) -> tuple[str, str]:
    m = PUB_RE.match(s)
    if m:
        return m.group(1), s[m.end():]
    return DEFAULT_PUB, s


def build_name(stem: str, level: str) -> tuple[str, str] | None:
    """返回 (科目中文, 目标文件名)；认不出科目/册次时返回 None。"""
    s = clean_stem(stem)
    pub, rest = split_pub(s)

    if "普通高中教科书" in rest:
        stage = "sen"
        body = rest.split("普通高中教科书", 1)[1].lstrip("·-_ ")
    elif "义务教育教科书" in rest:
        stage = "jun" if level == "junior-high-school" else "pri"
        body = rest.split("义务教育教科书", 1)[1].lstrip("·-_ ")
    else:
        return None

    subj = next((k for k in SUBJECT_DIR if k in body), None)
    if not subj:
        return None
    tail = body.split(subj, 1)[1]

    if stage == "sen":
        m = SENIOR_VOL_RE.search(tail)
        if not m:
            return None
        # 保留 tail 原样（含（A版）与「化学反应原理」这类副题），只去掉多余空格
        keep = re.sub(r"\s+", " ", tail).strip(" ·-_")
        return subj, f"{pub}_普通高中教科书·{subj}{keep}.pdf"

    m = VOLUME_RE.search(tail)
    if not m:
        return None
    grade, sem = m.group(1), m.group(2)
    return subj, f"{pub}_义务教育教科书·{subj}_{grade}年级{sem}册.pdf"


def plan() -> list[dict]:
    rows = []
    for level in LEVELS:
        base = RAW / level
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.pdf")):
            got = build_name(path.stem, level)
            if not got:
                rows.append({"status": "skip", "reason": "无法解析科目或册次", "src": path})
                continue
            subj, name = got
            dst = base / SUBJECT_DIR[subj] / name
            if dst == path:
                rows.append({"status": "skip", "reason": "已是目标名", "src": path, "dst": dst})
            elif dst.exists():
                rows.append({"status": "skip", "reason": "目标文件已存在", "src": path, "dst": dst})
            else:
                rows.append({"status": "move", "src": path, "dst": dst})
    return rows


def main() -> None:
    apply = "--apply" in sys.argv
    rows = plan()
    todo = [r for r in rows if r["status"] == "move"]

    targets = [r["dst"] for r in todo]
    dup = {t for t in targets if targets.count(t) > 1}
    if dup:
        raise SystemExit("目标名冲突，已中止：\n" + "\n".join(str(p) for p in dup))

    print(f"{'将改名并归档' if not apply else '改名并归档'} {len(todo)} 个文件\n")
    cur = None
    for r in todo:
        key = r["dst"].parent.relative_to(RAW).as_posix()
        if key != cur:
            print(f"[{key}]")
            cur = key
        src_rel = r["src"].relative_to(RAW).as_posix()
        print(f"  {src_rel}")
        print(f"    -> {r['dst'].name}")
    for r in rows:
        if r["status"] == "skip":
            print(f"  跳过（{r['reason']}）：{r['src'].relative_to(RAW).as_posix()}")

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
        r["dst"].parent.mkdir(parents=True, exist_ok=True)
        old_rel = r["src"].relative_to(ROOT).as_posix()
        r["src"].rename(r["dst"])
        log_rows.append({
            "renamed_at": stamp,
            "subject": r["dst"].parent.name,
            "old_name": r["src"].name,
            "new_name": r["dst"].name,
            "rel_path": r["dst"].relative_to(ROOT).as_posix(),
            "sha256": digest,
            "old_rel_path": old_rel,
        })

    LOG.parent.mkdir(parents=True, exist_ok=True)
    fields = ["renamed_at", "subject", "old_name", "new_name", "rel_path", "sha256", "old_rel_path"]
    with LOG.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(log_rows)
    print(f"\n完成，映射已追加到 {LOG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
