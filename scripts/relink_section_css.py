# -*- coding: utf-8 -*-
"""把已落页 HTML 的内联 CSS 换成当前模板（通用壳 + 学科补丁），不重建页面内容。

为什么需要它：节页是「HTML 里内联一整份 CSS」的自包含页。样式拆成两层之后，已落页的
内联块还停在拆分前的旧版；而全量重跑 `build_hs_pages.py` 又依赖 `output/web/hs/img/`
里完整存在的裁图（工作区里有一批未提交的删除），会因缺图中断。所以改样式走「只换内联块」：

    A 段（旧内联）与 B 段（新组合）除 <style> 内容外完全同一份 HTML —— 这样换完的页面
    在结构上不可能变，只可能因为 CSS 语义变化而变，像素闸门一跑就能定性。

用法
    python scripts/relink_section_css.py            # 全部已落页
    python scripts/relink_section_css.py --dry-run  # 只报会改哪几个文件
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "web/templates"

# 判定一份内联 CSS 属于哪一层 + 换成哪两层（顺序不可颠倒）
# 特征串取各补丁文件头注释里的独有句子，避免误伤已经迁移过的页面。
RULES = [
    ("高中数学节页", ("web/templates/section_page.css", "web/templates/hs_section.css")),
    ("小学数学节页", ("web/templates/section_page.css", "web/templates/prim_section.css")),
]

STYLE_RE = re.compile(r"(<style>)(.*?)(</style>)", re.S)


def css_for(files) -> str:
    return "\n".join((ROOT / f).read_text(encoding="utf-8") for f in files)


def main(argv):
    dry = "--dry-run" in argv
    out = ROOT / "output/web"
    targets = list(out.glob("hs/*.html")) + list(out.glob("prim/*.html"))
    changed, skipped = [], 0
    for path in sorted(targets):
        text = path.read_text(encoding="utf-8")
        m = STYLE_RE.search(text)
        if not m:
            skipped += 1
            continue
        body = m.group(2)
        rule = next((f for marker, f in RULES if marker in body), None)
        if rule is None:
            skipped += 1                      # 高中语文页仍是整份 chn 样式，不在本脚本范围内
            continue
        new_css = css_for(rule)
        if new_css.strip() == body.strip():
            continue
        if not dry:
            path.write_text(text[:m.start(2)] + new_css + text[m.end(2):], encoding="utf-8")
        changed.append(str(path.relative_to(ROOT)).replace("\\", "/"))
    print(f"{'[dry-run] ' if dry else ''}改写 {len(changed)} 个页面，跳过 {skipped}")
    for c in changed[:8]:
        print("  ", c)
    if len(changed) > 8:
        print(f"   … 其余 {len(changed) - 8} 个")


if __name__ == "__main__":
    main(sys.argv)
