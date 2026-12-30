# -*- coding: utf-8 -*-
"""旧版对照页生成器：把 data/knowledge/<book>/legacy_pages.json 里的旧教材重排页
写成 data/sections/<book>.json 的 section + toc 条目（幂等：先删旧页再插到现行节后面）。

  · 页面编号 <现行节号>.1，左栏紧跟现行节（如 2.1 → 2.1.1 → 2.2）；
  · 版式照旧教材原页重排（字母、四声、四线三格是文字，插图是新绘 WebP，不搬扫描页）；
  · section 标 no_read：旧版对照页不放点读/朗读，不挂字卡。

跑法
    python scripts/gen_chn_legacy_pages.py chn-g1a
然后照常重刷节页：python scripts/section_page.py chn-g1a
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNO = ROOT / "data" / "knowledge"
SEC = ROOT / "data" / "sections"

STYLE = """
<style>
.lp{max-width:880px;margin:0 auto;font-family:"KaiTi","STKaiti","Kaiti SC","SimSun",serif;color:#1f2a33}
.lp-tag{display:flex;flex-wrap:wrap;align-items:center;gap:8px;background:#fbf5e6;border:1px solid #eadcc0;
  border-radius:10px;padding:9px 14px;margin:0 0 16px;font-size:14px;line-height:1.7;color:#7a5a25}
.lp-tag b{color:#8a5a12;letter-spacing:.04em}
.lp-tag i{font-style:normal;background:#eaf3e6;color:#2f6b3f;border-radius:8px;padding:0 8px;font-size:12.5px}
.lp-row{display:grid;grid-template-columns:1fr 1.1fr;gap:26px;align-items:center;padding:20px 10px;
  border-bottom:1px dashed #d9cdb6}
.lp-row.rev{grid-template-columns:1.1fr 1fr}
.lp-fig{display:flex;justify-content:center}
.lp-fig img{width:100%;max-width:280px;height:auto;border-radius:14px;display:block}
.lp-card{display:flex;flex-direction:column;align-items:center;gap:4px;text-align:center}
.lp-let{font:600 112px/1 "Times New Roman",Georgia,serif;color:#22313f}
.lp-tones{font:500 42px/1.35 "Times New Roman",Georgia,serif;letter-spacing:.16em;color:#22313f;white-space:nowrap}
.lp-tip{font-size:15px;color:#7c6a4d;letter-spacing:.05em}
.lp-write{margin:22px auto 0;max-width:600px}
.lp-grid{position:relative;height:132px;border-top:1.5px solid #b9a58a;border-bottom:1.5px solid #b9a58a;
  background:linear-gradient(#c9b79c,#c9b79c) 0 33.333%/100% 1px no-repeat,
             linear-gradient(#c9b79c,#c9b79c) 0 66.666%/100% 1px no-repeat}
.lp-grid span{position:absolute;top:50%;transform:translateY(-52%);font:400 84px/1 "Times New Roman",Georgia,serif;color:#22313f}
.lp-grid span:nth-child(1){left:22%}.lp-grid span:nth-child(2){left:47%}.lp-grid span:nth-child(3){left:72%}
.lp-wtip{margin:10px 0 0;font-size:14px;color:#7c6a4d;text-align:center;letter-spacing:.04em}
.lp-foot{margin:24px 0 0;padding:14px 16px;background:#faf7ef;border:1px solid #eadfc8;border-radius:12px;
  font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:14px;line-height:1.85;color:#5d4e36}
.lp-foot b{color:#8a5a12}
.lp-links{margin:6px 0 0;display:flex;flex-wrap:wrap;gap:6px 18px}
.lp-links a{color:#2563a8;text-decoration:none}
.lp-links a:hover{text-decoration:underline}
@media (max-width:640px){
  .lp-row,.lp-row.rev{grid-template-columns:1fr;gap:10px;padding:16px 4px}
  .lp-row.rev .lp-fig{order:-1}
  .lp-fig img{max-width:220px}
  .lp-let{font-size:88px}.lp-tones{font-size:32px}
  .lp-grid{height:108px}.lp-grid span{font-size:64px}
}
</style>
"""


def aoe_card(p: dict, book_id: str, parent_href: str, addl_href: str | None, addl_label: str | None = None) -> str:
    e = html.escape
    org = p.get("origin") or {}
    doc = org.get("doc") or "旧教材"
    pp = org.get("printed_page")
    rows = []
    for i, r in enumerate(p.get("rows") or []):
        tones = " ".join(e(t) for t in r.get("tones") or [])
        lazy = ' loading="lazy"' if i else ""
        img = (f'<div class="lp-fig"><img src="{e(r["img"])}" alt="{e(r.get("alt") or "")}" '
               f'width="720" height="720"{lazy}></div>')
        card = (f'<div class="lp-card"><div class="lp-let">{e(r["letter"])}</div>'
                f'<div class="lp-tones">{tones}</div>'
                + (f'<div class="lp-tip">{e(r["tip"])}</div>' if r.get("tip") else "")
                + '</div>')
        rev = " rev" if r.get("side") == "left" else ""
        rows.append(f'<div class="lp-row{rev}">{card}{img}</div>' if r.get("side") == "left"
                    else f'<div class="lp-row">{img}{card}</div>')
    write = "".join(f'<span>{e(x)}</span>' for x in p.get("write") or [])
    links = [f'<a href="{e(parent_href)}">对照现行教材 {e(p.get("parent") or "")} →</a>']
    if addl_href:
        links.append(f'<a href="{e(addl_href)}" target="_blank" rel="noopener">{e(addl_label or "配套练习纸")} →</a>')
    foot = (
        '<div class="lp-foot">'
        f'<div><b>这页从哪来</b>　照 {e(doc)} 第 {e(str(pp))} 页的原版式重排：一字母一行，左边（或右边）是配图，'
        '字母旁排四声，页底四线三格写一写。字母、声调是可选中的文字；插图据原图构图重新绘制，不是原书扫描页。</div>'
        + (f'<div class="lp-links">{"".join(links)}</div>' if links else "")
        + '</div>'
    )
    return (
        STYLE
        + '<div class="lp">'
        + f'<div class="lp-tag"><b>旧版对照</b><span>{e(doc)} · 印刷 p{e(str(pp))}</span>'
          '<i>据原版式重排重绘</i></div>'
        + "".join(rows)
        + ('<div class="lp-write"><div class="lp-grid">' + write + '</div>'
           + (f'<p class="lp-wtip">{e(p.get("write_tip") or "")}</p>' if p.get("write_tip") else "")
           + '</div>' if write else "")
        + foot
        + '</div>'
    )


LAYOUTS = {"aoe-card": aoe_card}


def build(book: str) -> None:
    kp = KNO / book / "legacy_pages.json"
    if not kp.exists():
        print(f"{book}: 没有 legacy_pages.json，跳过")
        return
    conf = json.loads(kp.read_text(encoding="utf-8"))
    sp = SEC / f"{book}.json"
    sec_data = json.loads(sp.read_text(encoding="utf-8"))
    pages = conf.get("pages") or []
    mine = {p["sec_no"] for p in pages}
    # 1) 先清掉旧的对照页 section / toc 条目（幂等）
    sec_data["sections"] = [s for s in sec_data["sections"] if s.get("no") not in mine]
    for g in sec_data.get("toc") or []:
        g["items"] = [it for it in g.get("items") or [] if it.get("no") not in mine]
    # 2) 逐页插到现行节后面
    for p in pages:
        no = p["sec_no"]
        parent = str(p.get("parent") or "")
        fn = f"{book}-{no.replace('.', '-')}.html"
        parent_fn = f"{book}-{parent.replace('.', '-')}.html"
        prac = p.get("practice") or {}
        addl_href = (f"addl-print.html?v=sec#{prac['id']}" if prac.get("id") else None)
        addl_label = (f"配套练：{prac['label']}" if prac.get("label") else None)
        body = LAYOUTS[p["layout"]](p, book, parent_fn, addl_href, addl_label)
        sec = {
            "no": no,
            "title": p["title"],
            "chapter": p.get("chapter") or "",
            "meta": p.get("meta") or "",
            "footer": p.get("footer") or "",
            "no_read": True,
            "blocks": [{"kind": "raw", "html": body}],
        }
        # 找父节在 sections / toc 里的位置
        si = next((i for i, s in enumerate(sec_data["sections"]) if s.get("no") == parent), None)
        if si is None:
            raise SystemExit(f"{book}: 找不到父节 {parent}（{no} 要挂在它后面）")
        sec_data["sections"].insert(si + 1, sec)
        placed = False
        for g in sec_data.get("toc") or []:
            for k, it in enumerate(g.get("items") or []):
                if it.get("no") == parent:
                    g["items"].insert(k + 1, {"no": no, "title": p["title"], "href": fn})
                    placed = True
                    break
            if placed:
                break
        if not placed:
            raise SystemExit(f"{book}: 左栏目录里找不到父节 {parent}（{no} 插不进去）")
    # 3) 左栏组头的课数按条目重算（加了 2.1.1 仍写「5 课」就少了一课）
    for g in sec_data.get("toc") or []:
        if str(g.get("em") or "").endswith("课"):
            g["em"] = f"{len(g.get('items') or [])} 课"
    sp.write_text(json.dumps(sec_data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{book}: 旧版对照页 {len(pages)} 页 → " + "、".join(p["sec_no"] for p in pages))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    for b in args or ["chn-g1a"]:
        build(b)


if __name__ == "__main__":
    main()
