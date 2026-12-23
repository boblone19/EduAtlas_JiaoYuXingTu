# -*- coding: utf-8 -*-
"""校验 data/subjects.json 与真实产物是否还对得上（D-270 的第 4 道校验）。

注册表是科目 / 册清单的唯一来源，但它自己不会疼——加一科忘了建册页、
改了品牌色忘了同步 tokens.css、卡片 href 写错了，页面照样生成，只是点进去 404。
这里把这些「沉默的错」变成构建失败。

查四件事：
1. search 里登记的每册，data/derived/<data_dir>/<book>/ 真的存在；
2. cards 的 href 与首页产物里的 <a class="book" href="..."> 双向覆盖；
3. book_names 覆盖 search 里出现的每一册（搜一搜的册名映射不能缺）；
4. 有 brand_defined 的科目，四色与 web/templates/tokens.css 的 .subj-<id> 一致。

跑法：python scripts/check_subjects.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import subjects as REG  # noqa: E402

WEB = ROOT / "output" / "web"
TOKENS = ROOT / "web" / "templates" / "tokens.css"
DERIVED = ROOT / "data" / "derived"


def check_books() -> list[str]:
    bad = []
    for q in REG.search_specs():
        folder = DERIVED / q["data_dir"]
        if not folder.is_dir():
            bad.append(f"{q['kind']}：数据目录 {q['data_dir']} 不存在")
            continue
        for b in q["books"]:
            if not (folder / b).is_dir():
                bad.append(f"{q['kind']}：登记的册 {b} 在 {q['data_dir']}/ 下没有目录")
    return bad


def check_cards() -> list[str]:
    bad = []
    home = WEB / "index.html"
    if not home.exists():
        return ["还没有 output/web/index.html，先跑 build_shelf.py"]
    html = home.read_text(encoding="utf-8")
    # 首页还有「概念地图」这类单页卡（mathematics.html / chnmap.html…），不是科目书架卡，跳过
    on_page = {h for h in re.findall(r'<a class="book" href="([^"]+)"', html)
               if "index.html" in h}
    in_reg = {c["href"] for c in REG.cards()}
    for h in sorted(in_reg - on_page):
        bad.append(f"注册表登记了卡片 {h}，首页没有这张卡")
    for h in sorted(on_page - in_reg):
        bad.append(f"首页卡片 {h} 没在注册表 cards 里登记（加科时容易漏）")
    return bad


def check_names() -> list[str]:
    names = REG.book_names()
    bad = []
    for q in REG.search_specs():
        for b in q["books"]:
            if b not in names:
                bad.append(f"book_names 缺 {b}（搜一搜会显示成裸 id）")
    return bad


def check_brand() -> list[str]:
    bad = []
    css = TOKENS.read_text(encoding="utf-8")
    for s in REG.subjects():
        if not s.get("brand_defined"):
            continue  # 历史页挂在 :root 上，没单独定义，跳过
        m = re.search(r"\.subj-%s\s*\{([^}]*)\}" % re.escape(s["id"]), css)
        if not m:
            bad.append(f"tokens.css 没有 .subj-{s['id']}（注册表说这科的品牌色已定义）")
            continue
        body = m.group(1)
        for key, var in (("main", "--brand"), ("soft", "--brand-soft"),
                         ("line", "--brand-line"), ("deep", "--brand-deep")):
            mm = re.search(re.escape(var) + r":\s*(#[0-9a-fA-F]{3,8})", body)
            got = (mm.group(1) if mm else "").lower()
            want = (s["brand"].get(key) or "").lower()
            if got != want:
                bad.append(f"{s['id']} 的 {var}：tokens.css {got or '(缺)'} ≠ 注册表 {want or '(缺)'}")
    return bad


def main() -> int:
    bad = check_books() + check_cards() + check_names() + check_brand()
    print(f"注册表：{REG.n_subj()} 科目 · {REG.n_books()} 册 · "
          f"{len(REG.search_specs())} 个搜索分组 · {len(REG.browse_specs())} 个按册看分组")
    if bad:
        for b in bad:
            print("! " + b)
        print("  注册表与产物对不上，改 data/subjects.json 或对应的构建脚本")
        return 1
    print("注册表与产物一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
