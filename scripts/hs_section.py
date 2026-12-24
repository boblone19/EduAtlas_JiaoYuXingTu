# -*- coding: utf-8 -*-
"""按「节」抽取高中数学：一行一行地判块类型，输出可直接喂给页面的 JSON。

块类型
    h1   节标题（「集合间的基本关系」，字号 ≥ 34）
    h2   小标题 / 习题名（「习题1.2」，字号 26–34）
    para 正文段
    example  以「例N」开头的题
    solution 以「解:」「证明:」开头
    exercise 以「练习N.N」「习题N.N」开头
    item 以「1.」「(1)」开头的分项
    note 侧注（白框里的旁注）

段落合并：上一块是 para 且结尾不是句末标点 → 直接接上（教材换行不断句）。
段落起始：行首 x0 比上一行缩进 ≥ 14pt，说明是首行缩进，另起一段。
"""

from __future__ import annotations

import json
import re
import sys

import pymupdf as fitz

from hs_text import page_lines

END_PUNCT = ("。", ".", "?", "!", "）", ")", "」", "”")
NOISE = ("仅供个人学习使用", "未经授权")


def is_noise(t: str) -> bool:
    t = t.strip()
    if not t:
        return True
    if any(n in t for n in NOISE):
        return True
    if re.search(r"第[一二三四五六七八九十]+章", t) and len(t) < 40:
        return True
    if re.fullmatch(r"图\s*\d+(\.\d+)*[-－]\d+", t):      # 图注单独成行时剔除，交给 figure
        return True
    if re.fullmatch(r"\d{1,3}", t):
        return True
    if re.fullmatch(r"[\W_]{1,4}", t):
        return True
    return False


def classify(t: str) -> str:
    t = t.lstrip()
    if re.match(r"^例\s*\d+", t):
        return "example"
    if re.match(r"^(解|证明|证)\s*[:：]", t):
        return "solution"
    if re.match(r"^(练习|习题)\s*[\d.]+", t):
        return "exercise"
    if re.match(r"^\d+\s*[.、]\s*", t):
        return "item"
    if re.match(r"^\(\d+\)", t):
        return "item"
    return "para"


def extract(pdf: str, a: int, b: int) -> dict:
    doc = fitz.open(pdf)
    blocks: list[dict] = []
    prev: dict | None = None

    for pno in range(a - 1, b):
        page = doc[pno]
        body, side = page_lines(page)
        for ln in body:
            plain = ln.plain.strip()
            if is_noise(plain):
                continue
            if ln.size >= 34:                       # 节标题
                title = re.sub(r"^[\d.\s]+", "", plain).strip() or plain
                blocks.append({"kind": "h1", "text": title, "page": pno + 1})
                prev = None
                continue
            if ln.size >= 26:                       # 习题名等
                blocks.append({"kind": "h2", "text": plain, "page": pno + 1})
                prev = None
                continue

            kind = classify(plain)
            indented = prev is not None and ln.x0 - prev.get("x0", ln.x0) >= 14
            if (kind == "para" and prev and prev["kind"] == "para"
                    and not indented
                    and not prev["text"].endswith(END_PUNCT)):
                prev["text"] += ln.text                  # 段内换行，直接接
            elif (kind == "para" and prev and prev["kind"] == "para"
                  and not indented
                  and prev["text"].endswith((",", "，", "、", ":"))):
                prev["text"] += ln.text
            else:
                prev = {"kind": kind, "text": ln.text,
                        "x0": round(ln.x0, 1), "page": pno + 1}
                blocks.append(prev)

        for ln in side:
            t = ln.plain.strip()
            if is_noise(t):
                continue
            blocks.append({"kind": "note", "text": t.strip("　 "), "page": pno + 1})

    # 侧注按出现页归并成条
    merged: list[dict] = []
    for b_ in blocks:
        if b_["kind"] == "note" and merged and merged[-1]["kind"] == "note" \
                and merged[-1]["page"] == b_["page"]:
            merged[-1]["text"] += b_["text"]
        else:
            merged.append(dict(b_))
    return {"pdf": pdf.rsplit("\\", 1)[-1], "pages": [a, b], "blocks": merged}


if __name__ == "__main__":
    res = extract(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
    txt = json.dumps(res, ensure_ascii=False, indent=1)
    print(txt)
