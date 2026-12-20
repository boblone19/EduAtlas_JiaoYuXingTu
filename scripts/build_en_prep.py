# -*- coding: utf-8 -*-
"""生成 output/web/en/prep/index.html —— 英语一二年级预备层（字母表 + 自然拼读）

这一页不是教材：英语教材从三年级起，12 册里没有一二年级。
补的是「语文用两年学拼音」的对照物——字母和音，没有课文、没有对话。
enmap.html 最左两格（1上/1下）指向这里。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "web" / "templates" / "en_prep.html"
TOKENS = ROOT / "web" / "templates" / "tokens.css"
OUT = ROOT / "output" / "web" / "en" / "prep" / "index.html"


def render_main():
    html = TPL.read_text(encoding="utf-8")
    tokens = TOKENS.read_text(encoding="utf-8") if TOKENS.exists() else ""
    html = html.replace("{{TOKENS}}", tokens)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print("写出 %s (%d 字节)" % (OUT, OUT.stat().st_size))
    if "{{" in html:
        print("!! 残留模板占位")


if __name__ == "__main__":
    render_main()
