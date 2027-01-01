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
             linear-gradient(#c9b79c,#c9b79c) 0 66.666%/100% 1px no-repeat;
  display:flex;align-items:center;justify-content:space-around;flex-wrap:wrap;gap:0 18px;padding:0 14px}
.lp-grid span{font:400 clamp(40px,7vw,76px)/1 "Times New Roman",Georgia,serif;color:#22313f;white-space:nowrap}
.lp-wtip{margin:10px 0 0;font-size:14px;color:#7c6a4d;text-align:center;letter-spacing:.04em}
.lp-hero{display:flex;justify-content:center;margin:4px 0 10px}
.lp-hero img{max-width:100%;max-height:430px;width:auto;height:auto;border-radius:14px;display:block}
.lp-part{display:flex;align-items:baseline;gap:10px;margin:18px 0 6px;padding:8px 12px;border-left:4px solid #c9a86a;
  background:#fbf5e6;border-radius:0 10px 10px 0}
.lp-part:first-of-type{margin-top:4px}
.lp-part-t{font:700 22px/1.4 "KaiTi","STKaiti","SimSun",serif;color:#6b4a18;letter-spacing:.04em}
.lp-part-p{font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:13px;color:#9a7a3c}
.lp-letters{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px 18px;
  padding:16px 6px 6px;border-bottom:1px dashed #d9cdb6}
.lp-lcol{display:flex;flex-direction:column;align-items:center;text-align:center;gap:2px;min-width:0}
.lp-lcol .lp-let{font-size:104px}
.lp-lcol .lp-let.sm{font-size:76px}
.lp-lcol .lp-let.xs{font-size:58px}
.lp-lcol .lp-tones{font-size:36px;letter-spacing:.12em;white-space:normal;display:flex;flex-wrap:wrap;justify-content:center;gap:0 .08em}
.lp-sub{font-size:16px;color:#6b5a3d;letter-spacing:.04em}
.lp-blk{padding:14px 6px;border-bottom:1px dashed #d9cdb6}
.lp-blk:last-of-type{border-bottom:0}
.lp-blabel{font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:13px;color:#9a7a3c;letter-spacing:.08em;margin:0 0 8px}
.lp-tones-row{display:flex;flex-wrap:wrap;justify-content:space-around;gap:8px 16px}
.lp-overall{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px 30px;padding:6px 4px 2px}
.lp-overall .lp-let{font-size:84px;line-height:1}
.lp-overall .lp-tones-row{gap:6px 18px}
.lp-overall .lp-tones-row b{font:500 38px/1.3 "Times New Roman",Georgia,serif;color:#22313f;letter-spacing:.04em;white-space:nowrap}
.lp-ov-tip{flex-basis:100%;text-align:center;font-size:15px;color:#7c6a4d;letter-spacing:.04em}
.lp-toneit{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:92px}
.lp-toneit b{font:500 38px/1.3 "Times New Roman",Georgia,serif;color:#22313f;letter-spacing:.04em}
.lp-toneit i{font-style:normal;font-size:15px;color:#7c6a4d}
.lp-fan{display:flex;flex-wrap:wrap;gap:12px 26px;align-items:flex-start;justify-content:space-around}
.lp-branch{display:flex;align-items:center;gap:12px;padding:6px 12px;border-radius:10px;background:#fbf8f0;border:1px solid #eee3cc}
.lp-branch .lp-fhead{font:600 64px/1 "Times New Roman",Georgia,serif;color:#22313f}
.lp-branch ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:2px}
.lp-branch li{font:400 28px/1.35 "Times New Roman",Georgia,serif;color:#22313f;white-space:nowrap}
.lp-branch li small{font-size:16px;color:#7c6a4d;margin-left:6px}
.lp-formulas{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px 22px}
.lp-formulas span{font:400 30px/1.5 "Times New Roman",Georgia,serif;color:#22313f;white-space:nowrap}
.lp-syl{display:flex;flex-direction:column;gap:4px}
.lp-syl div{font:400 32px/1.45 "Times New Roman",Georgia,serif;letter-spacing:.08em;color:#22313f}
.lp-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.lp-card2{display:flex;flex-direction:column;align-items:center;gap:2px;padding:10px 6px;border-radius:12px;background:#fbf8f0;border:1px solid #eee3cc;text-align:center}
.lp-card2 b{font:500 30px/1.25 "Times New Roman",Georgia,serif;color:#1f4d7a;letter-spacing:.03em}
.lp-card2 em{font-style:normal;font:600 46px/1.25 "KaiTi","STKaiti","SimSun",serif;color:#22313f}
.lp-card2 i{font-style:normal;font-size:14px;color:#7c6a4d}
.lp-sentence{padding:8px 4px;text-align:center}
.lp-sentence b{display:block;font:400 32px/1.6 "Times New Roman",Georgia,serif;letter-spacing:.05em;color:#22313f}
.lp-sentence span{display:block;font:400 20px/1.7 "KaiTi","STKaiti","SimSun",serif;color:#5d4e36;letter-spacing:.12em}
.lp-note{font-size:15px;line-height:1.85;color:#6b5a3d}
.lp-foot{margin:24px 0 0;padding:14px 16px;background:#faf7ef;border:1px solid #eadfc8;border-radius:12px;
  font-family:"Microsoft YaHei","PingFang SC",sans-serif;font-size:14px;line-height:1.85;color:#5d4e36}
.lp-foot b{color:#8a5a12}
.lp-links{margin:6px 0 0;display:flex;flex-wrap:wrap;gap:6px 18px}
.lp-links a{color:#2563a8;text-decoration:none}
.lp-links a:hover{text-decoration:underline}
.lp-text{margin:10px 0 4px;padding:4px 0 8px;border-bottom:1px dashed #d9cdb6}
.lp-trow{margin:9px 0;text-align:center}
.lp-tpy{font:400 20px/1.5 "Times New Roman",Georgia,serif;color:#4d6780;letter-spacing:.07em;overflow-wrap:anywhere}
.lp-tzi{font:500 34px/1.55 "KaiTi","STKaiti","SimSun",serif;color:#22313f;letter-spacing:.09em;
  overflow-wrap:anywhere}
.lp-words{display:flex;flex-wrap:wrap;justify-content:center;gap:10px 34px;padding:12px 4px;
  font:500 30px/1.4 "KaiTi","STKaiti","SimSun",serif;color:#22313f;letter-spacing:.06em}
.lp-chars{display:flex;flex-wrap:wrap;justify-content:center;gap:12px 18px;padding:14px 4px 4px}
.lp-char{display:flex;flex-direction:column;align-items:center;gap:4px}
.lp-char .py{font:400 17px/1.3 "Times New Roman",Georgia,serif;color:#4d6780;letter-spacing:.04em}
.lp-chbox{position:relative;width:66px;height:66px;border:1.5px solid #b9a58a;background:#fffdf8;
  display:flex;align-items:center;justify-content:center;
  font:500 44px/1 "KaiTi","STKaiti","SimSun",serif;color:#22313f}
.lp-chbox::before{content:"";position:absolute;left:50%;top:4px;bottom:4px;border-left:1px dashed #dccdb5}
.lp-chbox::after{content:"";position:absolute;top:50%;left:4px;right:4px;border-top:1px dashed #dccdb5}
.lp-chbox span{position:relative;z-index:1}
.lp-hints{text-align:center;font:400 18px/1.8 "KaiTi","STKaiti","SimSun",serif;color:#b45a72;letter-spacing:.08em}
.tp-ex{margin:16px 0 8px;padding:12px 4px 8px;border-top:1.5px solid #e3d6bd}
.tp-ex:first-child{border-top:0}
.tp-exh{display:flex;align-items:baseline;gap:10px;margin:0 0 8px}
.tp-no{flex:none;font:700 21px/1.5 "KaiTi","STKaiti","SimSun",serif;color:#8a5a12}
.tp-title{font:600 20px/1.75 "KaiTi","STKaiti","SimSun",serif;color:#4b3a22;letter-spacing:.03em}
.tp-items{display:flex;flex-wrap:wrap;justify-content:center;gap:8px 26px;padding:8px 6px 6px;
  font:400 30px/1.55 "Times New Roman",Georgia,serif;color:#22313f;letter-spacing:.05em}
.tp-items span{white-space:nowrap}
.tp-pairs{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:8px 22px;padding:8px 12px;
  font:400 24px/1.7 "Times New Roman","KaiTi",serif;color:#22313f;letter-spacing:.03em}
.tp-pairs span{white-space:normal;word-break:keep-all}
.tp-lines{padding:4px 10px;font:500 25px/1.95 "KaiTi","STKaiti","SimSun",serif;color:#22313f;letter-spacing:.04em}
.tp-lines div{margin:3px 0}
.tp-note{padding:2px 10px 6px;font:400 15px/1.8 "Microsoft YaHei","PingFang SC",sans-serif;color:#7c6a4d}
.tp-figs{display:grid;gap:12px;margin:8px 0 10px}
.tp-fig{min-width:0;background:#fffdf8;border:1px solid #eee3cc;border-radius:12px;overflow:hidden}
.tp-fig img{display:block;width:100%;height:auto}
.tp-fig figcaption{text-align:center;font:400 14px/1.7 "Microsoft YaHei","PingFang SC",sans-serif;
  color:#7c6a4d;padding:3px 6px}
.tp-sub{font:500 23px/1.9 "KaiTi","STKaiti","SimSun",serif;color:#2f5d42;padding:2px 8px;letter-spacing:.04em}
.tp-bank{display:flex;flex-wrap:wrap;justify-content:center;gap:8px 22px;margin:4px 0 8px;padding:8px 10px;
  border-radius:10px;background:#fbf8f0;border:1px solid #eee3cc;
  font:500 25px/1.6 "KaiTi","STKaiti","SimSun",serif;color:#22313f}
@media (max-width:640px){
  .lp-row,.lp-row.rev{grid-template-columns:1fr;gap:10px;padding:16px 4px}
  .lp-row.rev .lp-fig{order:-1}
  .lp-fig img{max-width:220px}
  .lp-let{font-size:88px}.lp-tones{font-size:32px}
  .lp-overall .lp-let{font-size:64px}.lp-overall .lp-tones-row b{font-size:28px}
  .lp-tpy{font-size:16px;white-space:normal}.lp-tzi{font-size:27px;white-space:normal}
  .lp-words{font-size:24px;gap:8px 22px}.lp-chbox{width:54px;height:54px;font-size:36px}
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


def _img_size(rel: str, book_id: str = "chn-g1a") -> tuple[int, int]:
    try:
        from PIL import Image
        with Image.open(ROOT / "output" / "web" / "prim" / "chn" / book_id / rel) as im:
            return im.size
    except Exception:
        return (0, 0)


def _pinyin_block(b: dict, e) -> str:
    k = b.get("kind")
    label = f'<div class="lp-blabel">{e(b["label"])}</div>' if b.get("label") else ""
    if k == "letters":
        cols = []
        for it in b.get("items") or []:
            let = str(it.get("letter") or "")
            sz = " sm" if len(let) == 2 else (" xs" if len(let) > 2 else "")
            tones = " ".join(e(t) for t in it.get("tones") or [])
            cols.append(
                f'<div class="lp-lcol"><div class="lp-let{sz}">{e(let)}</div>'
                + (f'<div class="lp-sub">{e(it["sub"])}</div>' if it.get("sub") else "")
                + (f'<div class="lp-tones">{tones}</div>' if tones else "")
                + (f'<div class="lp-tip">{e(it["tip"])}</div>' if it.get("tip") else "")
                + '</div>'
            )
        return f'<div class="lp-letters">{"".join(cols)}</div>'
    if k == "overall":
        # 整体认读音节（如 yuan）：不和 an/en 并排当第三个韵母，单独一行右接四声，四声不挤列
        tones = "".join(f'<b>{e(t)}</b>' for t in b.get("tones") or [])
        tip = f'<div class="lp-ov-tip">{e(b["tip"])}</div>' if b.get("tip") else ""
        return (f'<div class="lp-blk">{label}<div class="lp-overall">'
                f'<div class="lp-let">{e(b.get("letter") or "")}</div>'
                + (f'<div class="lp-tones-row">{tones}</div>' if tones else "")
                + tip + '</div></div>')
    if k == "tones":
        its = []
        for it in b.get("items") or []:
            its.append(
                f'<div class="lp-toneit"><b>{e(it["py"])}</b>'
                + (f'<i>{e(it["gloss"])}</i>' if it.get("gloss") else "")
                + '</div>'
            )
        return f'<div class="lp-blk">{label}<div class="lp-tones-row">{"".join(its)}</div></div>'
    if k == "fan":
        brs = []
        for br in b.get("branches") or []:
            lis = []
            for it in br.get("items") or []:
                f, o = (it if isinstance(it, (list, tuple)) else (it, ""))
                if o:
                    lis.append(f'<li>— {e(str(f))} → {e(str(o))}</li>')
                else:
                    lis.append(f'<li>— {e(str(f))}</li>')
            brs.append(
                f'<div class="lp-branch"><span class="lp-fhead">{e(br["head"])}</span><ul>{"".join(lis)}</ul></div>'
            )
        return f'<div class="lp-blk">{label}<div class="lp-fan">{"".join(brs)}</div></div>'
    if k == "formulas":
        its = "".join(f'<span>{e(x)}</span>' for x in b.get("items") or [])
        return f'<div class="lp-blk">{label}<div class="lp-formulas">{its}</div></div>'
    if k == "syl":
        rows = "".join(
            '<div>' + "　".join(e(x) for x in row) + '</div>' for row in (b.get("rows") or [])
        )
        return f'<div class="lp-blk">{label}<div class="lp-syl">{rows}</div></div>'
    if k == "cards":
        cs = []
        for it in b.get("items") or []:
            cs.append(
                f'<div class="lp-card2"><b>{e(it["py"])}</b><em>{e(it["zi"])}</em>'
                + (f'<i>{e(it["tip"])}</i>' if it.get("tip") else "")
                + '</div>'
            )
        return f'<div class="lp-blk">{label}<div class="lp-cards">{"".join(cs)}</div></div>'
    if k == "sentence":
        return (
            f'<div class="lp-blk">{label}<div class="lp-sentence"><b>{e(b["py"])}</b>'
            + (f'<span>{e(b["zi"])}</span>' if b.get("zi") else "")
            + '</div></div>'
        )
    if k == "note":
        return f'<div class="lp-blk">{label}<div class="lp-note">{e(b["text"])}</div></div>'
    return ""


def pinyin_page(p: dict, book_id: str, parent_href: str, addl_href: str | None, addl_label: str | None = None) -> str:
    e = html.escape
    org = p.get("origin") or {}
    doc = org.get("doc") or "旧教材"
    parts = p.get("parts") or [dict(p)]
    pgs = [x.get("printed_page") or org.get("printed_page") for x in parts]
    pgs_int = [int(x) for x in pgs if x is not None]
    if len(pgs_int) > 1 and pgs_int == list(range(pgs_int[0], pgs_int[-1] + 1)):
        prange = f"p{pgs_int[0]}–p{pgs_int[-1]}"
    elif len(pgs_int) > 1:
        prange = "、".join(f"p{x}" for x in pgs_int)
    else:
        prange = f"p{pgs_int[0]}" if pgs_int else ""
    out = [STYLE, '<div class="lp">']
    out.append(
        f'<div class="lp-tag"><b>旧版对照</b><span>{e(doc)} · 印刷 {e(prange)}</span>'
        '<i>据原版式重排重绘</i></div>'
    )
    for part in parts:
        if len(parts) > 1:
            out.append(
                '<div class="lp-part"><span class="lp-part-t">' + e(part.get("label") or "") + '</span>'
                + f'<span class="lp-part-p">原书 p{e(str(part.get("printed_page") or ""))}</span></div>'
            )
        hero = part.get("hero") or {}
        if hero.get("img"):
            w, h = _img_size(hero["img"], book_id)
            wh = f' width="{w}" height="{h}"' if w else ""
            out.append(
                f'<div class="lp-hero"><img src="{e(hero["img"])}" alt="{e(hero.get("alt") or "")}"{wh}></div>'
            )
        for b in part.get("blocks") or []:
            out.append(_pinyin_block(b, e))
        write = "".join(f'<span>{e(x)}</span>' for x in part.get("write") or [])
        if write:
            out.append(
                '<div class="lp-write"><div class="lp-grid">' + write + '</div>'
                + (f'<p class="lp-wtip">{e(part.get("write_tip") or "")}</p>' if part.get("write_tip") else "")
                + '</div>'
            )
    links = [f'<a href="{e(parent_href)}">对照现行教材 {e(p.get("parent") or "")} →</a>']
    if addl_href:
        links.append(f'<a href="{e(addl_href)}" target="_blank" rel="noopener">{e(addl_label or "配套练习纸")} →</a>')
    desc = p.get("desc") or "照原页重排：字母、声调、拼读、四声词和四线三格都按原书位置摆放；插图据原图构图重绘，不是原书扫描页。"
    out.append(
        '<div class="lp-foot">'
        f'<div><b>这页从哪来</b>　{e(doc)} 第 {e(prange)} 页。{e(desc)}</div>'
        f'<div class="lp-links">{"".join(links)}</div>'
        '</div>'
    )
    out.append('</div>')
    return "".join(out)


def _text_block(b: dict, e, book_id: str = "chn-g1a") -> str:
    k = b.get("kind")
    label = f'<div class="lp-blabel">{e(b["label"])}</div>' if b.get("label") else ""
    if k == "lines":
        rows = []
        for it in b.get("items") or []:
            rows.append('<div class="lp-trow">'
                        + (f'<div class="lp-tpy">{e(it["py"])}</div>' if it.get("py") else "")
                        + f'<div class="lp-tzi">{e(it["zi"])}</div></div>')
        return f'<div class="lp-blk">{label}<div class="lp-text">{"".join(rows)}</div></div>'
    if k == "words":
        return f'<div class="lp-blk">{label}<div class="lp-words">' + "".join(
            f'<span>{e(x)}</span>' for x in b.get("items") or []) + '</div></div>'
    if k == "chars":
        boxes = []
        for it in b.get("items") or []:
            boxes.append('<div class="lp-char">'
                         + (f'<span class="py">{e(it["py"])}</span>' if it.get("py") else "")
                         + f'<div class="lp-chbox"><span>{e(it["char"])}</span></div></div>')
        return f'<div class="lp-blk">{label}<div class="lp-chars">{"".join(boxes)}</div></div>'
    if k == "hints":
        return (f'<div class="lp-blk">{label}<div class="lp-hints">'
                + "　".join(e(x) for x in b.get("items") or []) + '</div></div>')
    if k == "words_note":
        return f'<div class="lp-blk">{label}<div class="lp-note">{e(b["text"])}</div></div>'
    if k in ("ex", "figs", "bank"):
        return _train_block(b, e, book_id)
    return _pinyin_block(b, e)


def _train_block(b: dict, e, book_id: str = "chn-g1a") -> str:
    """旧版训练页块：题号题面、图组、词卡、对比串、书写格。"""
    def figs_html(figs, cols=3):
        if not figs:
            return ""
        cells = []
        for i, f in enumerate(figs):
            rel = f.get("img") or ""
            w, h = _img_size(rel, book_id)
            wh = f' width="{w}" height="{h}"' if w and h else ""
            lazy = ' loading="lazy"' if i else ""
            cap = f'<figcaption>{e(f["caption"])}</figcaption>' if f.get("caption") else ""
            cells.append(
                f'<figure class="tp-fig"><img src="{e(rel)}" alt="{e(f.get("alt") or f.get("caption") or "")}"{wh}{lazy}>'
                + cap + '</figure>'
            )
        return (f'<div class="tp-figs" style="grid-template-columns:repeat({int(cols)},minmax(0,1fr))">'
                + "".join(cells) + '</div>')

    k = b.get("kind")
    if k == "figs":
        return figs_html(b.get("items") or [], b.get("cols", 3))
    if k == "bank":
        return '<div class="tp-bank">' + "".join(f'<span>{e(x)}</span>' for x in b.get("items") or []) + '</div>'
    # ex：一道原书大题
    hd = ""
    if b.get("no") or b.get("title"):
        hd = ('<div class="tp-exh">'
              + (f'<span class="tp-no">{e(b["no"])}</span>' if b.get("no") else "")
              + (f'<span class="tp-title">{e(b["title"])}</span>' if b.get("title") else "")
              + '</div>')
    inner = []
    if b.get("figs"):
        inner.append(figs_html(b.get("figs") or [], b.get("cols", 3)))
    if b.get("bank"):
        inner.append('<div class="tp-bank">' + "".join(f'<span>{e(x)}</span>' for x in b["bank"]) + '</div>')
    if b.get("pairs"):
        inner.append('<div class="tp-pairs">' + "".join(f'<span>{e(x)}</span>' for x in b["pairs"]) + '</div>')
    if b.get("items"):
        inner.append('<div class="tp-items">' + "".join(f'<span>{e(x)}</span>' for x in b["items"]) + '</div>')
    if b.get("lines"):
        inner.append('<div class="tp-lines">' + "".join(f'<div>{e(x)}</div>' for x in b["lines"]) + '</div>')
    if b.get("sub"):
        inner.append(f'<div class="tp-sub">{e(b["sub"])}</div>')
    if b.get("chars"):
        boxes = []
        for it in b["chars"]:
            boxes.append('<div class="lp-char">'
                         + (f'<span class="py">{e(it["py"])}</span>' if it.get("py") else "")
                         + f'<div class="lp-chbox"><span>{e(it["char"])}</span></div></div>')
        inner.append('<div class="lp-blk"><div class="lp-chars">' + "".join(boxes) + '</div></div>')
    if b.get("note"):
        inner.append(f'<div class="tp-note">{e(b["note"])}</div>')
    return f'<div class="tp-ex">{hd}{"".join(inner)}</div>'


def _pages_label(pgs_int: list[int]) -> str:
    """把连续页码压成区间：p35–p37、p41。"""
    if not pgs_int:
        return ""
    runs: list[list[int]] = []
    for n in pgs_int:
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    bits = []
    for r in runs:
        bits.append(f"p{r[0]}–p{r[-1]}" if len(r) > 1 else f"p{r[0]}")
    return "、".join(bits)


def text_page(p: dict, book_id: str, parent_href: str, addl_href: str | None, addl_label: str | None = None) -> str:
    """文字课文旧版页：正文按原书行序排拼音+汉字，附词语、生字田字格与重绘插图。"""
    e = html.escape
    org = p.get("origin") or {}
    doc = org.get("doc") or "旧教材"
    parts = p.get("parts") or [dict(p)]
    pgs = [x.get("printed_page") or org.get("printed_page") for x in parts]
    pgs_int = [int(x) for x in pgs if x is not None]
    if org.get("printed_pages"):
        pgs_int = [int(x) for x in org["printed_pages"]]
    prange = _pages_label(pgs_int)
    out = [STYLE, '<div class="lp">']
    out.append(
        f'<div class="lp-tag"><b>{e(p.get("tag") or "旧版对照")}</b><span>{e(doc)} · 印刷 {e(prange)}</span>'
        '<i>据原版式重排重绘</i></div>'
    )
    for part in parts:
        if len(parts) > 1:
            out.append(
                '<div class="lp-part"><span class="lp-part-t">' + e(part.get("label") or "") + '</span>'
                + f'<span class="lp-part-p">原书 p{e(str(part.get("printed_page") or ""))}</span></div>'
            )
        hero = part.get("hero") or {}
        if hero.get("img"):
            w, h = _img_size(hero["img"], book_id)
            wh = f' width="{w}" height="{h}"' if w else ""
            out.append(
                f'<div class="lp-hero"><img src="{e(hero["img"])}" alt="{e(hero.get("alt") or "")}"{wh}></div>'
            )
        for b in part.get("blocks") or []:
            out.append(_text_block(b, e, book_id))
    links = []
    if parent_href:
        links.append(f'<a href="{e(parent_href)}">对照现行教材 {e(p.get("parent") or "")} →</a>')
    if addl_href:
        links.append(f'<a href="{e(addl_href)}" target="_blank" rel="noopener">{e(addl_label or "配套练习纸")} →</a>')
    desc = p.get("desc") or "照原页重排：正文按原书行序排拼音和汉字，生字用田字格，插图据原图构图重绘，不是原书扫描页。"
    out.append(
        '<div class="lp-foot">'
        f'<div><b>这页从哪来</b>　{e(doc)} 第 {e(prange)} 页。{e(desc)}</div>'
        + (f'<div class="lp-links">{"".join(links)}</div>' if links else "")
        + '</div>'
    )
    out.append('</div>')
    return "".join(out)


LAYOUTS = {"aoe-card": aoe_card, "pinyin-page": pinyin_page, "text-page": text_page}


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
    # 1) 先清掉旧的对照页 section / toc 条目（幂等；旧版页改编号/合并后，老编号也要一起清掉）
    old_nos = set(mine)
    for g in sec_data.get("toc") or []:
        for it in g.get("items") or []:
            if it.get("legacy") or str(it.get("title") or "").endswith("（90年代旧版）"):
                old_nos.add(it.get("no"))
    sec_data["sections"] = [s for s in sec_data["sections"] if s.get("no") not in old_nos]
    for g in sec_data.get("toc") or []:
        g["items"] = [it for it in g.get("items") or [] if it.get("no") not in old_nos]
    # 2) 逐页插到现行节后面（附录旧版选读没有 parent，用 after 指定插在 9.4 后面）
    cnt: dict[str, int] = {}
    for p in pages:
        no = p["sec_no"]
        parent = str(p.get("parent") or "")
        after = str(p.get("after") or parent)
        fn = f"{book}-{no.replace('.', '-')}.html"
        parent_fn = f"{book}-{parent.replace('.', '-')}.html" if parent else ""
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
        # 找父节（或附录锚点）在 sections / toc 里的位置
        si = next((i for i, s in enumerate(sec_data["sections"]) if s.get("no") == after), None)
        if si is None:
            raise SystemExit(f"{book}: 找不到父节 {after}（{no} 要挂在它后面）")
        # 同一父节下有多页（2.3.1–2.3.4）时按顺序往后排，不把前一页挤到后面
        off = cnt.get(after, 0)
        sec_data["sections"].insert(si + 1 + off, sec)
        placed = False
        for g in sec_data.get("toc") or []:
            for k, it in enumerate(g.get("items") or []):
                if it.get("no") == after:
                    entry = {"no": no, "title": p["title"], "href": fn}
                    if parent:
                        entry.update({"legacy": True, "parent": parent})
                    g["items"].insert(k + 1 + off, entry)
                    placed = True
                    break
            if placed:
                break
        if not placed:
            raise SystemExit(f"{book}: 左栏目录里找不到 {after}（{no} 插不进去）")
        cnt[after] = off + 1
    # 3) 左栏组头的课数按现行条目重算：旧版对照是收在主课下面的参考页，不算新课
    for g in sec_data.get("toc") or []:
        if str(g.get("em") or "").endswith("课"):
            n_main = sum(1 for it in (g.get("items") or []) if not it.get("legacy"))
            g["em"] = f"{n_main} 课"
    sp.write_text(json.dumps(sec_data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{book}: 旧版对照页 {len(pages)} 页 → " + "、".join(p["sec_no"] for p in pages))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    for b in args or ["chn-g1a"]:
        build(b)


if __name__ == "__main__":
    main()
