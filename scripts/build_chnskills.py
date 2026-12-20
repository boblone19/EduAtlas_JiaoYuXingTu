# -*- coding: utf-8 -*-
"""生成 output/web/chnskills.html —— 语文 12 册 436 条单元目标按「概念 / 识字 / 方法」堆叠

三桶口径在 chn_buckets.py（概念地图页的第二视图也用同一份，数字不会漂）。
这个文件只负责把它渲染成一张独立页。
"""
import json

from chn_buckets import build_payload, BOOKS, ROOT

TPL = ROOT / "web" / "templates" / "chnskills.html"
TOKENS = ROOT / "web" / "templates" / "tokens.css"
OUT = ROOT / "output" / "web" / "chnskills.html"


def render_main():
    payload = build_payload()
    tpl = TPL.read_text(encoding="utf-8")
    tokens = TOKENS.read_text(encoding="utf-8") if TOKENS.exists() else ""
    html = tpl.replace("{{TOKENS}}", tokens).replace(
        "/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
    OUT.write_text(html, encoding="utf-8")

    books = payload["books"]
    print("12 册 · 目标 %d 条 | 概念 %d / 识字 %d / 方法 %d | 柱高上限 %d"
          % (sum(b["total"] for b in books), sum(b["con"] for b in books),
             sum(b["lit"] for b in books), sum(b["method"] for b in books), payload["maxTotal"]))
    for b in books:
        print("  %s  概念%3d 识字%3d 方法%3d  共%3d   (拼音%d 写字%d 口语%d 写话%d)"
              % (b["label"], b["con"], b["lit"], b["method"], b["total"],
                 b["pinyin"], b["write"], b["oral"], b["compose"]))
    print("\n写出 %s (%d 字节)" % (OUT, OUT.stat().st_size))
    if "{{" in html:
        print("!! 残留模板占位")


if __name__ == "__main__":
    render_main()
