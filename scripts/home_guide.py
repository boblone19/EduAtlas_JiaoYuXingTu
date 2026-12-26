"""生成首页「课本指南」：output/web/index.html

口径
    首页不再是卡片墙，而是节页体系里的一页：左栏目录 + 白纸正文卡，
    版式与 prim/<subj>/<book>/<book>-*.html 同一套（细边、3px 主卡、8px 内盒、
    雅黑标题 / 宋体正文、蓝色品牌、金色内容拓展）。
    内容只做三件事：说清新版怎么排、把 24 册按年级列成一张表、把旧版学段与工具收进底部。

数据
    册数 / 科目数 / 进索引册数 → data/subjects.json（D-270 唯一来源）
    每册单元 · 课时 → data/sections/<book>.json 的 toc（编号单元 / 非编号专题 / 课时）
    会认 · 会写    → build_shelf.chn_chars()（12 册按字去重，check_home_stats 用同一份）
    互动课件 / 内容拓展 → 磁盘上真实产物（interactive/*.html、addl-print.html 里的 topics）
    六张图上的数 → 各 build_*map 模块的常量，不在页面里写死

用法
    由 scripts/build_shelf.py 调用（首页唯一写入者），不单独跑。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "web"
SECTIONS = ROOT / "data" / "sections"
DERIVED = ROOT / "data" / "derived"

GR_CN = "一二三四五六"

# 小学课本那张表按这个顺序出页签；哪一科的册还没进节页族（href 不在 prim/ 下）就先不出现
TAB_ORDER = (("math", "数学"), ("chn", "语文"), ("en", "英语"))
TAB_LABEL = dict(TAB_ORDER)

CSS = """
/* 首页 = 节页体系里的一页。配色/字形/圆角全部沿用 prim 节页：
   冷纸 #f6f6f8、白卡 3px、内盒 8px、雅黑标题 + 宋体正文、蓝 #0b63b6、
   金色 #c98a2b 只留给「内容拓展」。 */
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body.guide{
  --paper:#f6f6f8;--card:#fff;--ink:#1b1b1f;--sub:#5f5f67;--mute:#9a9aa2;
  --line:#e4e5e9;--line-soft:#eff0f3;
  --blue:#0b63b6;--blue-soft:#eaf4fb;--blue-tag:#bfe0f4;--blue-deep:#0a4f92;
  --gold:#c98a2b;--gold-soft:#fdf8ee;--gold-line:#e3c489;--gold-ink:#8a5a12;
  --warm-soft:#fbf4e4;--green-soft:#e8f2f0;--sum-soft:#eae8f2;
  background:var(--paper);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC","Hiragino Sans GB",sans-serif;
  font-size:15px;line-height:1.7;-webkit-font-smoothing:antialiased;
}
a{color:inherit;text-decoration:none}
.serif,p{font-family:"Songti SC","Source Han Serif SC",SimSun,serif}

/* ── 顶栏：与节页 .topbar 同一副骨架 ───────────────────────────────── */
.gbar{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:30}
.gbar .in{max-width:1240px;margin:0 auto;padding:12px 28px;display:flex;align-items:baseline;
  gap:14px;flex-wrap:wrap}
.gbar .home{font-size:15px;font-weight:600;color:#1b1b1f}
.gbar .home a:hover{color:var(--blue)}
.gbar .book,.gbar .cur{font-size:13px;color:#6a6a72}
.gbar .sep{font-size:13px;color:#c9c9d0}
.gbar .right{margin-left:14px;font-size:12.5px;color:#9a9aa2}
.gbar .right b{color:var(--blue);font-weight:600}

/* ── 扉页 ──────────────────────────────────────────────────────────── */
.hero{background:#fff;border-bottom:1px solid var(--line)}
.hero .in{max-width:1240px;margin:0 auto;padding:44px 28px 34px}
.kick{margin:0;font-size:12.5px;letter-spacing:.2em;color:#a8a8b0}
.hero h1{margin:12px 0 14px;font-size:40px;line-height:1.25;font-weight:600;letter-spacing:.04em}
.hero h1 span{color:var(--blue)}
.hero .lead{margin:0;max-width:780px;font-size:16px;line-height:2.05;color:#4a4a52}
.hero .lead b{color:#1b1b1f;font-weight:600;white-space:nowrap}
.stats{display:flex;gap:34px;margin-top:28px;flex-wrap:wrap}
.stat b{display:block;font-size:25px;line-height:1.25;font-weight:600;letter-spacing:.01em}
.stat span{font-size:12.5px;color:#8a8a92}
.stat+.stat{padding-left:34px;border-left:1px solid var(--line)}

/* ── 骨架：左栏目录 + 右栏白卡 ─────────────────────────────────────── */
.layout{max-width:1240px;margin:0 auto;padding:0 28px 76px;
  display:grid;grid-template-columns:206px minmax(0,1fr);gap:46px;align-items:start}
.layout>.col{min-width:0}
.toc{position:sticky;top:64px;padding-top:34px;font-size:14px}
.toc .toc-h{margin:0 0 8px;padding-left:12px;font-size:11.5px;letter-spacing:.16em;color:#b0b0b8}
.toc .toc-h+.toc-h,.toc a+a.second{margin-top:0}
.toc a{display:block;padding:7px 10px 7px 12px;border-left:2px solid transparent;border-radius:6px;
  color:#4a4a52;line-height:1.5;transition:background .12s,color .12s}
.toc a:hover{background:#eeeef2;color:var(--ink)}
.toc a.on{background:#fff;color:var(--blue);border-left-color:var(--blue);font-weight:600;
  box-shadow:0 1px 3px rgba(0,0,0,.05)}
.toc a .n{font-family:"Times New Roman",serif;font-size:12.5px;color:#b3b3bb;margin-right:8px}
.toc a.on .n{color:var(--blue)}
.toc .gap{height:18px}

.card{background:var(--card);border:1px solid var(--line);border-radius:3px;
  padding:38px 46px 40px;margin-top:24px}
.col>.card:first-child{margin-top:30px}
.card h2{margin:0 0 6px;font-size:22px;line-height:1.4;font-weight:600;letter-spacing:.01em}
.card h2 .no{font-family:"Times New Roman",serif;font-size:15px;color:var(--blue);
  letter-spacing:.08em;margin-right:12px;vertical-align:3px}
.card .sub{margin:0 0 24px;font-size:12.5px;line-height:1.95;color:#a0a0a8}
.card .sub b{color:#7a7a82;font-weight:600}
.card p{font-size:17px;line-height:2.02;margin:0 0 14px;text-indent:2em;text-align:justify}
.card p.ni{text-indent:0}
.card p:last-child{margin-bottom:0}
.card h3{margin:26px 0 10px;font-size:15.5px;font-weight:600}
.card h3:first-child{margin-top:0}
.card b.hl{font-weight:600}
.card a.lk{color:var(--blue-deep);border-bottom:1px solid var(--blue-tag)}
.card a.lk:hover{border-bottom-color:var(--blue)}

/* 旧版 / 新版 对照 */
.versus{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:22px 0 22px}
.vs{padding:16px 18px 14px;border:1px solid var(--line);border-radius:8px;background:#fafbfc}
.vs.new{background:#f4f9fe;border-color:#d6e7f8}
.vs h4{margin:0 0 8px;font-size:13px;font-weight:600;letter-spacing:.08em;color:#8a8a92}
.vs.new h4{color:var(--blue-deep)}
.vs ul{margin:0;padding-left:16px;font-size:13.5px;line-height:2;color:#4a4a52;
  font-family:"Microsoft YaHei",sans-serif}
.vs.new ul{color:#1f3f5e}
.vs li b{font-weight:600}

/* 三步 */
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:6px 0 4px}
.step{padding:18px 18px 14px;border:1px solid var(--line);border-radius:8px;background:#fff}
.step .sn{display:block;font-family:"Times New Roman",serif;font-size:25px;line-height:1;
  color:var(--blue);margin-bottom:10px}
.step h4{margin:0 0 6px;font-size:14.5px;font-weight:600}
.step p{margin:0;font-size:13px;line-height:1.9;color:#5c5c64;text-indent:0;
  font-family:"Microsoft YaHei",sans-serif}

/* 版式示意 */
.anat{margin:6px 0 0}
.anat svg{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:8px}
.legend{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:14px 24px;margin:20px 0 0;padding:0}
.legend li{display:flex;gap:10px;align-items:flex-start;font-size:13.5px;line-height:1.85;color:#4a4a52}
.legend .ln{flex:none;width:19px;height:19px;margin-top:3px;border-radius:50%;background:var(--blue);
  color:#fff;font:600 11.5px/19px "Times New Roman",serif;text-align:center}
.legend b{color:#1b1b1f;font-weight:600}

/* 册表 */
table.books{width:100%;border-collapse:collapse;margin:2px 0 6px;font-size:14px}
table.books th,table.books td{text-align:left;vertical-align:top;padding:14px 12px;
  border-bottom:1px solid var(--line-soft)}
table.books thead th{padding:0 12px 9px;font-size:11.5px;font-weight:600;letter-spacing:.14em;
  color:#9a9aa2;border-bottom:1px solid var(--line)}
table.books th.g{width:74px;padding-top:17px;font-size:13px;font-weight:600;color:#6a6a72;white-space:nowrap}
table.books tbody tr:hover{background:#fafbfd}
table.books td.na{color:#c9c9d1;padding-top:16px}
.bk{display:flex;flex-direction:column;gap:6px}
.bk-t{font-size:14.5px;font-weight:600;color:#1b1b1f;transition:color .12s}
.bk-t::after{content:"↗";margin-left:6px;font-size:10.5px;color:#c9c9d1;vertical-align:1px}
.bk:hover .bk-t{color:var(--blue)}
.bk:hover .bk-t::after{color:var(--blue)}
.bk-m{display:flex;align-items:center;gap:9px;flex-wrap:wrap;font-size:12.5px;color:#8a8a92}
.bk-m .num{white-space:nowrap}
.tg{font-style:normal;padding:0 7px;border:1px solid var(--line);border-radius:999px;
  background:#fafbfc;font-size:11.5px;line-height:1.65;color:#8a8a92;white-space:nowrap}
.tg.w{border-color:var(--blue-tag);background:var(--blue-soft);color:var(--blue-deep)}
.tg.a{border-color:var(--gold-line);background:var(--gold-soft);color:var(--gold-ink)}
.notes{list-style:none;margin:18px 0 0;padding:18px 0 0;border-top:1px dashed var(--line);
  font-size:13px;line-height:2;color:#6a6a72}
.notes li{padding-left:16px;position:relative}
.notes li::before{content:"·";position:absolute;left:4px;color:#b9b9c1}
.notes b{color:#4a4a52;font-weight:600}
.notes a{color:var(--blue-deep);border-bottom:1px solid var(--blue-tag)}

/* 小学课本：一科一个页签（数学 / 语文，英语改版后自己会多一个） */
.tabs{display:flex;gap:4px;margin:18px 0 22px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.tabs button{appearance:none;-webkit-appearance:none;border:0;background:none;cursor:pointer;
  padding:9px 15px 11px;margin-bottom:-1px;border-bottom:2px solid transparent;border-radius:3px 3px 0 0;
  font:600 14.5px/1.4 "Microsoft YaHei",sans-serif;color:#8a8a92;
  transition:color .12s,background .12s}
.tabs button:hover{color:var(--blue-deep);background:#f6fafd}
.tabs button[aria-selected="true"]{color:var(--blue-deep);border-bottom-color:var(--blue)}
.tabs button em{font:400 11.5px/1 "Microsoft YaHei",sans-serif;font-style:normal;color:#a8a8b0;margin-left:7px}
.tabs button[aria-selected="true"] em{color:var(--blue)}
.tabs button:focus-visible{outline:2px solid var(--blue-tag);outline-offset:-2px}
.panel[hidden]{display:none}
.card .panel .psub{margin:0 0 18px;font-size:12.5px;line-height:1.95;color:#a0a0a8;
  text-indent:0;text-align:left}
.card .panel .psub b{color:#7a7a82;font-weight:600}

/* 其余学段 */
table.reg{width:100%;border-collapse:collapse;font-size:13.5px;margin:2px 0 0}
table.reg th,table.reg td{text-align:left;padding:11px 10px;border-bottom:1px solid var(--line-soft);
  vertical-align:middle}
table.reg thead th{font-size:11.5px;letter-spacing:.14em;color:#9a9aa2;font-weight:600;
  border-bottom:1px solid var(--line);padding-bottom:8px}
table.reg tbody th{width:96px;font-weight:600;font-size:13.5px;color:#1b1b1f;white-space:nowrap}
table.reg .cnt{width:66px;color:#6a6a72;white-space:nowrap}
table.reg .why{color:#8a8a92;font-size:12.5px;line-height:1.8}
table.reg .go{width:96px;text-align:right;white-space:nowrap}
table.reg .go a{color:var(--blue-deep);border-bottom:1px solid var(--blue-tag);font-size:13px}
table.reg tbody tr:hover{background:#fafbfd}
.reg-note{margin:10px 2px 0;font-size:12.5px;line-height:1.9;color:#a0a0a8;text-indent:0}
.nw{white-space:nowrap}
.yearbox{margin-top:22px;border:1px solid var(--line);border-radius:8px;background:#fcfcfd;
  padding:0 16px 4px}
.yearbox>summary{cursor:pointer;list-style:none;padding:13px 0;font-size:13.5px;font-weight:600;
  color:#4a4a52}
.yearbox>summary::-webkit-details-marker{display:none}
/* 收起的 details 在新版 Chrome 里仍参与布局（content-visibility），窄屏下会把整页顶宽，
   所以关着的时候直接把内容摘出流 */
.yearbox:not([open]) .band{display:none}
.yearbox>summary::before{content:"▸";color:#b9b9c1;margin-right:8px;display:inline-block;
  transition:transform .16s}
.yearbox[open]>summary::before{transform:rotate(90deg)}
.yearbox .band{margin:4px 0 18px;overflow-x:auto;-webkit-overflow-scrolling:touch}
.yearbox .band-h{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:0 0 8px}
.yearbox .band-h h2{margin:0;font-size:12px;letter-spacing:.16em;color:#9a9aa2;font-weight:600}
.yearbox .band-h span{font-size:12px;color:#a8a8b0}
.yearbox table.terms{width:100%;border-collapse:separate;border-spacing:0;background:#fff;
  border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:13px}
.yearbox table.terms th,.yearbox table.terms td{padding:7px 9px;text-align:left;
  border-bottom:1px solid var(--line-soft);white-space:nowrap}
.yearbox table.terms thead th{background:#f7f8fa;font-size:11.5px;font-weight:600;color:#7a7a82}
.yearbox table.terms tbody tr:last-child th,.yearbox table.terms tbody tr:last-child td{border-bottom:0}
.yearbox table.terms th.g{width:70px;font-weight:600;color:#4a4a52;background:#fbfbfc}
.yearbox table.terms td.na{color:#dcdce2}
.yearbox table.terms .dot{display:inline-block;width:6px;height:6px;border-radius:2px;
  margin-right:6px;vertical-align:1px;background:var(--sc,#c9c9d1)}
.yearbox .chip{display:inline-block;margin:2px 6px 2px 0;padding:2px 9px;min-width:34px;
  text-align:center;background:var(--sc-soft,#f8f9fb);border:1px solid transparent;
  border-radius:5px;font-size:12px;color:#3a3a42}
.yearbox .chip:hover{background:#fff;border-color:var(--sc,#c9c9d1);color:var(--sc,#1b1b1f)}
.yearbox .band-note{margin:6px 0 0;font-size:12px;color:#a0a0a8}
.s-chn{--sc:#c2701c;--sc-soft:#fcf2e4}
.s-math{--sc:#1e63b0;--sc-soft:#eaf2fb}
.s-en{--sc:#0f766e;--sc-soft:#e7f3f1}
.s-phy{--sc:#6d28d9;--sc-soft:#f1ecfb}
.s-chem{--sc:#15803d;--sc-soft:#e8f5ec}
.s-bio{--sc:#6b7f19;--sc-soft:#f1f4e2}
.s-hist{--sc:#a16207;--sc-soft:#fbf2e0}
.s-other{--sc:#8a8a92;--sc-soft:#f3f4f6}

/* 六张图 / 工具 */
.mapl{list-style:none;margin:2px 0 0;padding:0}
.mapl li{display:grid;grid-template-columns:158px minmax(0,1fr);gap:18px;padding:14px 2px;
  border-bottom:1px solid var(--line-soft)}
.mapl li:last-child{border-bottom:0}
.mapl .mh{font-size:14.5px;font-weight:600;line-height:1.5}
.mapl .mh em{display:block;margin-top:3px;font-style:normal;font-size:11.5px;
  font-weight:400;color:#a0a0a8;letter-spacing:.02em}
.mapl .md{font-size:13.5px;line-height:1.9;color:#5c5c64}
.mapl a:hover .mh{color:var(--blue)}
.tools{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:2px 0 0}
.tool{display:block;padding:14px 16px 12px;border:1px solid var(--line);border-radius:8px;
  background:#fcfcfd;transition:border-color .12s,background .12s}
.tool:hover{border-color:var(--blue-tag);background:#f7fbfe}
.tool b{display:block;font-size:14px;font-weight:600;margin-bottom:4px}
.tool span{display:block;font-size:12.5px;line-height:1.75;color:#8a8a92}
.tool.static{cursor:default}
.tool.static:hover{border-color:var(--line);background:#fcfcfd}
footer{max-width:1240px;margin:0 auto;padding:0 28px 64px;font-size:12.5px;line-height:2;color:#9a9aa2}
footer b{color:#6a6a72;font-weight:600}

/* ── 错题本（共用 web/templates/wrongbook.js，样式按新皮肤重画一版）─────
   老门户是暖色一套；这里只换色与圆角：徽标虚线描边、弹窗 6px、蓝为主色。 */
body.guide{--berry:#b0243a;--grass:#16794f;--sky:#0b63b6;--paper-2:#f0f1f4;
  --kai:"Songti SC","Source Han Serif SC",SimSun,serif}
.wb-slot{display:flex;align-items:center;margin-left:auto}
.wb-badge{border:1px dashed #cfd0d6;background:#fff;color:#6a6a72;font-size:12px;
  padding:4px 11px;border-radius:999px;white-space:nowrap;cursor:pointer;font-family:inherit}
.wb-badge.on{border-style:solid;border-color:var(--berry);color:var(--berry)}
.wb-badge:hover{border-color:var(--berry);color:var(--berry)}
.wb-mask{position:fixed;inset:0;z-index:60;background:rgba(27,27,31,.42);display:flex;
  align-items:center;justify-content:center;padding:20px}
.wb-box{background:#fff;border:1px solid var(--line);border-radius:6px;width:min(680px,100%);
  max-height:86vh;display:flex;flex-direction:column;box-shadow:0 18px 48px rgba(27,27,31,.22)}
.wb-head{display:flex;align-items:center;gap:12px;padding:14px 20px;border-bottom:1px solid var(--line)}
.wb-head h3{margin:0;font-size:16px;font-family:var(--kai)}
.wb-x{margin-left:auto;border:none;width:28px;height:28px;border-radius:50%;background:var(--paper-2);
  color:#6a6a72;font-size:17px;line-height:1;cursor:pointer}
.wb-body{padding:14px 20px 18px;overflow:auto}
.wb-tip{font-size:12.5px;color:#8a8a92;margin-bottom:10px}
.wb-list{display:flex;flex-direction:column;gap:8px}
.wb-row{display:flex;align-items:center;gap:10px;background:#fbfbfc;border:1px solid var(--line);
  border-radius:8px;padding:8px 12px}
.wb-main{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;min-width:0}
.wb-main b{font-size:18px;font-family:var(--kai)}
.wb-ans{color:var(--grass);font-size:13.5px}
.wb-mine{color:var(--berry);font-size:12.5px;text-decoration:line-through}
.wb-meta{color:#9a9aa2;font-size:11.5px}
.wb-right{margin-left:auto;display:flex;align-items:center;gap:8px}
.wb-n{font-size:12px;color:var(--berry);background:#fdeef0;border-radius:999px;padding:1px 8px}
.wb-go{font-size:12px;color:var(--sky);white-space:nowrap}
.wb-acts{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap}
.wb-btn{border:1px solid var(--sky);background:var(--sky);color:#fff;font-size:13.5px;
  padding:8px 16px;border-radius:999px;cursor:pointer;font-family:inherit}
.wb-btn.ghost{background:transparent;color:#6a6a72;border-color:var(--line)}
.wb-empty{color:#8a8a92;font-size:13px;line-height:1.8;padding:14px 4px}
.wb-bar{font-size:12.5px;color:#8a8a92;margin-bottom:8px}
.wb-q{font-size:50px;line-height:1.2;font-family:var(--kai);text-align:center;margin:6px 0 2px;letter-spacing:4px}
.wb-q.big{font-size:58px}
.wb-ask{text-align:center;color:#8a8a92;font-size:13px;margin-bottom:14px}
.wb-opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px}
.wb-opt{border:1px solid var(--line);background:#fff;border-radius:8px;padding:11px 6px;
  font-size:20px;letter-spacing:.5px;cursor:pointer;font-family:inherit}
.wb-opt:hover:not(:disabled){border-color:var(--sky)}
.wb-opt.ok{background:#e8f6f0;border-color:var(--grass);color:#2f6f5b}
.wb-opt.bad{background:#fdeef0;border-color:var(--berry);color:#a2333f}
.wb-opt:disabled{cursor:default;opacity:.9}
.wb-done{text-align:center;font-size:14.5px;padding:12px 0}

@media (max-width:1080px){
  .gbar .in{padding:12px 20px}
  .hero .in{padding:34px 20px 28px}
  .layout{grid-template-columns:1fr;gap:0;padding:0 20px 60px}
  .toc{position:static;display:flex;flex-wrap:wrap;gap:6px;padding:16px 0 14px;
    border-bottom:1px solid var(--line)}
  .toc .toc-h{display:none}
  .toc .gap{display:none}
  .toc a{border:1px solid var(--line);border-radius:999px;background:#fff;font-size:13px;
    padding:5px 12px}
  .toc a .n{display:none}
  .toc a.on{background:var(--blue);border-color:var(--blue);color:#fff;box-shadow:none}
  .col>.card:first-child{margin-top:20px}
  .card{padding:28px 22px 30px}
}
@media (max-width:900px){
  .card p{text-align:left}
}
@media (max-width:720px){
  .gbar .right{margin-left:0;width:100%}
  .hero h1{font-size:30px}
  .hero .lead{font-size:15px}
  .kick{font-size:11.5px;letter-spacing:.14em}
  .stats{gap:22px}
  .stat+.stat{padding-left:22px}
  .stat b{font-size:22px}
  .steps{grid-template-columns:1fr}
  .versus{grid-template-columns:1fr}
  .legend{grid-template-columns:1fr}
  .tools{grid-template-columns:1fr}
  .tabs button{padding:8px 11px 10px;font-size:13.5px}
  table.books th.g{width:52px;padding-top:16px}
  .bk-m{flex-direction:column;align-items:flex-start;gap:5px}
  table.reg .why{display:none}
  .mapl li{grid-template-columns:1fr;gap:5px}
}
@media (max-width:640px){
  /* 册表在窄屏改成「一年级」一行两格：三列表最小宽度会把页面顶宽 */
  table.books thead{display:none}
  table.books tbody{display:block}
  table.books tbody tr{display:grid;grid-template-columns:1fr 1fr;gap:2px 12px;
    padding:13px 0 11px;border-bottom:1px solid var(--line-soft)}
  table.books tbody tr:hover{background:none}
  table.books th.g{grid-column:1 / -1;width:auto;padding:0 0 6px;font-size:12px;
    letter-spacing:.1em;color:#9a9aa2}
  table.books td{padding:0;border:0}
  .bk-t::after{display:none}
  .bk-t{font-size:14px}
  .bk-m{gap:4px}
}
@media print{
  .gbar,.toc{display:none}
  .layout{display:block;padding:0}
  .card{break-inside:avoid;border-color:#ddd}
  /* 页签在纸上点不动：印的时候把每一科都摊开，一科一表 */
  .tabs{display:none}
  .panel[hidden]{display:block}
  .panel+.panel{margin-top:22px;padding-top:22px;border-top:1px solid var(--line)}
}
"""

SVG_ANATOMY = """<svg viewBox="0 0 880 326" role="img" aria-labelledby="anatT">
<title id="anatT">一节页的版式示意：顶栏、左栏目录、正文白卡、栏目框、互动与拓展卡、本单元条</title>
<rect width="880" height="326" fill="#f6f6f8"/>
<!-- 顶栏 -->
<rect x="0" y="0" width="880" height="30" fill="#fff"/>
<rect x="0" y="29" width="880" height="1" fill="#e4e5e9"/>
<rect x="26" y="12" width="52" height="7" rx="3.5" fill="#c9c9d0"/>
<rect x="82" y="13" width="62" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="154" y="13" width="70" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="742" y="9" width="56" height="12" rx="6" fill="#eef0f3"/>
<!-- 左栏目录 -->
<rect x="20" y="52" width="80" height="5" rx="2.5" fill="#dcdce2"/>
<rect x="20" y="66" width="126" height="22" rx="5" fill="#fff"/>
<rect x="20" y="66" width="2.5" height="22" fill="#0b63b6"/>
<rect x="30" y="73" width="78" height="6" rx="3" fill="#0b63b6"/>
<rect x="30" y="94" width="92" height="5" rx="2.5" fill="#d7d7dd"/>
<rect x="30" y="107" width="72" height="5" rx="2.5" fill="#d7d7dd"/>
<rect x="20" y="128" width="100" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="20" y="150" width="112" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="20" y="172" width="88" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="20" y="194" width="104" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="20" y="216" width="76" height="5" rx="2.5" fill="#e0e0e5"/>
<rect x="20" y="238" width="96" height="5" rx="2.5" fill="#e0e0e5"/>
<!-- 正文白卡 -->
<rect x="162" y="44" width="698" height="272" rx="3" fill="#fff" stroke="#e4e5e9"/>
<rect x="184" y="66" width="152" height="11" rx="5.5" fill="#0b63b6"/>
<rect x="184" y="84" width="96" height="5" rx="2.5" fill="#dcdce2"/>
<!-- 教材原页 -->
<rect x="184" y="102" width="286" height="96" rx="2" fill="#f3f4f7" stroke="#e9eaee"/>
<rect x="214" y="122" width="226" height="6" rx="3" fill="#e4e5ea"/>
<rect x="214" y="138" width="180" height="6" rx="3" fill="#e4e5ea"/>
<rect x="214" y="154" width="204" height="6" rx="3" fill="#e4e5ea"/>
<rect x="214" y="170" width="140" height="6" rx="3" fill="#e4e5ea"/>
<rect x="300" y="204" width="54" height="4" rx="2" fill="#e0e0e5"/>
<!-- 两张卡：互动 / 拓展 -->
<rect x="486" y="102" width="352" height="42" rx="7" fill="#eaf4fb" stroke="#bfe0f4"/>
<rect x="500" y="114" width="16" height="16" rx="4" fill="#bfe0f4"/>
<rect x="526" y="113" width="120" height="7" rx="3.5" fill="#7fb4dd"/>
<rect x="526" y="127" width="76" height="5" rx="2.5" fill="#b9d3e6"/>
<rect x="486" y="152" width="352" height="42" rx="7" fill="#fdf8ee" stroke="#e3c489"/>
<rect x="500" y="164" width="16" height="16" rx="4" fill="#f0dcb4"/>
<rect x="526" y="163" width="104" height="7" rx="3.5" fill="#d8b475"/>
<rect x="526" y="177" width="62" height="5" rx="2.5" fill="#e6cf9f"/>
<!-- 栏目框 -->
<rect x="184" y="212" width="654" height="16" rx="3" fill="#eaf4fb"/>
<rect x="184" y="212" width="44" height="16" rx="3" fill="#bfe0f4"/>
<rect x="184" y="232" width="654" height="16" rx="3" fill="#fbf4e4"/>
<rect x="184" y="232" width="44" height="16" rx="3" fill="#efdfb4"/>
<rect x="184" y="252" width="654" height="16" rx="3" fill="#e8f2f0"/>
<rect x="184" y="252" width="44" height="16" rx="3" fill="#c3ddd7"/>
<!-- 本单元条 -->
<rect x="184" y="280" width="654" height="20" rx="3" fill="#fafbfc" stroke="#edeef1"/>
<rect x="194" y="287" width="42" height="6" rx="3" fill="#d7d7dd"/>
<rect x="246" y="287" width="32" height="6" rx="3" fill="#e0e0e5"/>
<rect x="286" y="287" width="36" height="6" rx="3" fill="#e0e0e5"/>
<rect x="330" y="287" width="32" height="6" rx="3" fill="#e0e0e5"/>
<rect x="370" y="287" width="36" height="6" rx="3" fill="#e0e0e5"/>
<!-- 编号 -->
<g font-family="Times New Roman,serif" font-size="10" font-weight="700" fill="#fff" text-anchor="middle">
<circle cx="14" cy="15" r="9" fill="#0b63b6"/><text x="14" y="18.6">1</text>
<circle cx="14" cy="77" r="9" fill="#0b63b6"/><text x="14" y="80.6">2</text>
<circle cx="172" cy="71" r="9" fill="#0b63b6"/><text x="172" y="74.6">3</text>
<circle cx="172" cy="220" r="9" fill="#0b63b6"/><text x="172" y="223.6">4</text>
<circle cx="474" cy="123" r="9" fill="#0b63b6"/><text x="474" y="126.6">5</text>
<circle cx="172" cy="290" r="9" fill="#0b63b6"/><text x="172" y="293.6">6</text>
</g>
</svg>"""


TABS_JS = """<script>
(function () {
  var tabs = [].slice.call(document.querySelectorAll('.tabs [role="tab"]'));
  if (!tabs.length) return;
  function pick(i, remember) {
    tabs.forEach(function (b, j) {
      var on = i === j;
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      b.tabIndex = on ? 0 : -1;
      var p = document.getElementById(b.getAttribute('aria-controls'));
      if (p) p.hidden = !on;
    });
    if (remember) {
      // 用 replace 而不是 hash=，免得点几下页签就多几条后退记录；file:// 下同页 fragment 不重载
      try { location.replace('#books-' + tabs[i].getAttribute('data-subj')); } catch (e) {}
    }
  }
  tabs.forEach(function (b, i) {
    b.addEventListener('click', function () { pick(i, true); });
    b.addEventListener('keydown', function (e) {
      var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!d) return;
      e.preventDefault();
      var j = (i + d + tabs.length) % tabs.length;
      pick(j, true);
      tabs[j].focus();
    });
  });
  // 老锚点 #math / #chn 和新锚点 #books-math 都能直接把页签翻到那一科
  var h = location.hash.replace('#', ''), k;
  for (k = 0; k < tabs.length; k++) {
    var s = tabs[k].getAttribute('data-subj');
    if (h === s || h === 'books-' + s) { pick(k, false); break; }
  }
})();
</script>"""


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sec_counts(book: str) -> tuple[int, int, int]:
    """(编号单元, 非编号专题, 课时)。toc 是教材目录原样：ch 形如「第三单元 分数除法」。"""
    d = read_json(SECTIONS / f"{book}.json")
    toc = d.get("toc", [])
    numbered = sum(1 for t in toc if str(t.get("ch", "")).startswith("第"))
    lessons = sum(len(t.get("items", [])) for t in toc)
    return numbered, len(toc) - numbered, lessons


def _book_dir(book: str) -> Path:
    seg = "jr" if book.split("-g")[1][0] in "789" else "prim"
    return OUT / seg / book.split("-")[0] / book


def widget_n(book: str) -> int:
    d = _book_dir(book) / "interactive"
    return len(list(d.glob("*.html"))) if d.is_dir() else 0


def addl_n(book: str) -> int:
    p = _book_dir(book) / "addl-print.html"
    if not p.exists():
        return 0
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>',
                  p.read_text(encoding="utf-8"), re.S)
    return len(json.loads(m.group(1)).get("topics", [])) if m else 0


def chn_write(book: str) -> int:
    p = DERIVED / "chn" / book / "knowledge_index.json"
    return read_json(p)["stats"].get("write_char_unique", 0) if p.exists() else 0


def cell(book: str, href_fn) -> str:
    nu, nx, nl = sec_counts(book)
    name = _NAMES[book]
    short = name.split(" ", 1)[1] if " " in name else name
    meta = f'<span class="num">{nu} 单元 · {nl} 课时</span>'
    tags = []
    if nx:
        tags.append(f'<i class="tg">{nx} 专题</i>')
    w = widget_n(book)
    if w:
        tags.append(f'<i class="tg w">互动 {w}</i>')
    if book.startswith("chn"):
        wr = chn_write(book)
        if wr >= 20:
            tags.append(f'<i class="tg">会写 {wr} 字</i>')
    return ('<td><a class="bk" href="%s" title="%s">'
            '<span class="bk-t">%s</span>'
            '<span class="bk-m">%s%s</span></a></td>'
            % (href_fn(book), name, short, meta, "".join(tags)))


def prim_books(subj: str) -> list[str]:
    """小学段某科的册：注册表里有几册就是几册（英语从三年级起，所以没有一年级两册）。"""
    out = []
    for g in range(1, 7):
        for t in ("a", "b"):
            b = f"{subj}-g{g}{t}"
            if b in _NAMES:
                out.append(b)
    return out


def book_table(books, href_fn) -> str:
    by: dict = {}
    for b in books:
        m = re.search(r"-g(\d)([ab])$", b)
        by.setdefault(int(m.group(1)), {})[m.group(2)] = b
    rows = []
    for g in sorted(by):
        cells = []
        for t in ("a", "b"):
            b = by[g].get(t)
            cells.append(cell(b, href_fn) if b else '<td class="na"></td>')
        rows.append('<tr><th class="g">%s年级</th>%s</tr>' % (GR_CN[g - 1], "".join(cells)))
    return ('<table class="books"><thead><tr><th class="g">年级</th>'
            '<th>上册</th><th>下册</th></tr></thead><tbody>%s</tbody></table>' % "".join(rows))


def subject_totals(books) -> tuple[int, int, int, int]:
    """(单元, 专题, 课时, 有拓展练习纸的册数)"""
    u = x = l = a = 0
    for book in books:
        nu, nx, nl = sec_counts(book)
        u += nu
        x += nx
        l += nl
        a += 1 if addl_n(book) else 0
    return u, x, l, a


def _map_numbers() -> dict:
    """六张图上的结构数：都问各自 build_*map 的常量，不在页面里写死。"""
    from unit_theme import THEME_ORDER
    import build_enmap
    import build_chemmap
    import build_chnmap
    import build_histmap
    import build_phymap

    en_page, _ = build_enmap.build("xs")
    st = en_page["stats"]
    lines = read_json(DERIVED / "chn_lines.json")["lines"]
    return {
        "n_theme": len(THEME_ORDER),
        # 语文是「3 条先决（拼音/识字/写字）+ 16 条读写线」，先决三条在 build_chnmap 里画，不进 chn_lines.json
        "n_chn_dom": len(build_chnmap.DOM_ORDER),
        "n_chn_line": len(lines) + 3,
        "n_en_dom": st["ndom"],
        "n_en_pile": st["piles"],
        "n_en_item": st["items"],
        "n_phy": len(build_phymap.THEMES),
        "n_chem": len(build_chemmap.THEMES),
        "n_hist": len(build_histmap.PERIODS),
    }


def _tabs(book_href, subj_block) -> tuple[str, list, list]:
    """小学课本那张表：一科一个页签。

    只给「册已经进节页族」（`book_href` 落在 `prim/` 下）的科目建页签——英语现在还是一册一页，
    等它的节页进 pipeline，这一页会自己多一个页签，不用改这里，也不用改模板。
    返回 (html, [(科目, 名字, 册)], 各科名)。
    """
    items = []
    for subj, label in TAB_ORDER:
        books = prim_books(subj)
        if len(books) < 6:
            continue
        hrefs = [book_href(b) for b in books]
        if not all(h.startswith("prim/") for h in hrefs):
            continue
        items.append((subj, label, books))
    btns, panels = [], []
    for i, (subj, label, books) in enumerate(items):
        on = i == 0
        btns.append('<button type="button" role="tab" id="tb-%s" aria-controls="pn-%s" '
                    'aria-selected="%s" data-subj="%s" tabindex="%d">%s<em>%d 册</em></button>'
                    % (subj, subj, "true" if on else "false", subj, 0 if on else -1, label, len(books)))
        sub, notes = subj_block(subj, books)
        panels.append('<div class="panel" role="tabpanel" id="pn-%s" aria-labelledby="tb-%s"%s>'
                      '<p class="psub">%s</p>%s%s</div>'
                      % (subj, subj, "" if on else " hidden", sub, book_table(books, book_href), notes))
    html = ('<div class="tabs" role="tablist" aria-label="按科目看册表">%s</div>%s'
            % ("".join(btns), "".join(panels)))
    return html, items, [label for _, label, _ in items]


def _other_stages(skip=()) -> str:
    """旧版学段：小学英语 8 册 + 初中 7 科 29 册 + 高中 2 科 10 册。册数与入口全从注册表读。

    `skip` 收的是已经有页签的科目（英语一改版就从小表里撤走），免得同一科在页面上出现两遍。
    """
    cards = {c["key"]: c for c in _REG.cards()}
    rows = []

    def row(key, why):
        c = cards[key]
        rows.append('<tr><th>%s</th><td class="cnt">%d 册</td><td class="why">%s</td>'
                    '<td class="go"><a href="%s">进书架 ↗</a></td></tr>'
                    % (c["label"], len(c["books"]), why, c["href"]))

    if "en-pri" not in skip:
        row("en-pri", "一册一页：课文句子 · 单元词表 · 练一练")
    for key, why in (
        ("chn-jhs", "七上–九下：一单元一页，引导语 · 课文 · 写作 · 整本书阅读"),
        ("math-jhs", "七上–九下：单元目标 · 课时 · 例题 · 单元脑图"),
        ("en-jhs", "七上–九上（这套没有九下）：BIG Question · Section A/B · 词表"),
        ("phy-jhs", "八上 / 八下 / 九全：目标 · 课时 · 课内知识点 · 练习页"),
        ("chem-jhs", "九上 / 九下：目标 · 课题 · 课题内小标题 · 练习页"),
        ("bio-jhs", "七上：单元目标 · 章 · 节 · 节内小标题"),
        ("hist-jhs", "七上–九下：单元 · 课 · 时段"),
        ("math-hs", "必修第一册已拆到节（29 节）；其余四册 PDF 未进管线"),
        ("chn-hs", "必修上 / 下 + 选择性必修上 / 中 / 下：一课一页，注释与学习提示都在"),
    ):
        if key in skip:
            continue
        row(key, why)
    return ('<table class="reg"><thead><tr><th>学段 · 科目</th><th class="cnt">册</th>'
            '<th class="why">旧版里有什么</th><th class="go"></th></tr></thead>'
            '<tbody>%s</tbody></table>' % "".join(rows))


_NAMES: dict = {}
_REG = None


def tighten(html: str) -> str:
    """去掉中文里被折行带进来的空格。

    模板是 f-string，句子难免在源码里换行；HTML 会把「，\\n  地址」渲染成「， 地址」，
    两端对齐时那个空格会被拉成一条沟。这里只清掉「汉字/中文标点 ↔ 汉字、标签、中文标点」
    之间的换行空白——「12 册」这种汉字与数字之间的空格是要留的，所以不收。
    """
    cjk = "\u4e00-\u9fff"
    punct = "\u3000-\u303f\uff01-\uff65\u2014\u2026\u2192\u00b7"
    out = re.sub(rf"(?<=[{cjk}{punct}])\s*\n\s*(?=[{cjk}{punct}<])", "", html)
    out = re.sub(rf"(?<=>)\s*\n\s*(?=[{cjk}{punct}])", "", out)
    return out


def _wrongbook(book_href) -> tuple[str, str]:
    """首页顶栏的错题本徽标：复用 web/templates/wrongbook.js，只换一份册名→入口映射。

    老门户把「去看看」链到 math/<book>/index.html?u=…&tab=drill 那种老册页，那些页已经删了；
    现在统一落到该册的册首页（节页族的 <book>-unit.html，或学长未改版册的 index.html），
    不给具体课时链接——错题记录里 ref 常为空，硬拼会得到死链。
    """
    import json
    js = (ROOT / "web" / "templates" / "wrongbook.js").read_text(encoding="utf-8")
    js = "<script>\n" + js + "\n</script>"
    names = _REG.book_names()
    bookmap = {b: {"n": names[b], "h": book_href(b)} for b in names}
    init = """<script>
(function () {
  var B = __BOOKMAP__;
  var SUBJ = { chn: '语文', math: '数学', en: '英语', phy: '物理', chem: '化学', bio: '生物', hist: '历史' };
  function bookName(s, b) { return (B[b] && B[b].n) || ((SUBJ[s] || s) + ' · ' + b); }
  function jumpHref(r) { return (B[r.book] && B[r.book].h) || 'index.html'; }
  function open() { WrongBook.openAll({ bookName: bookName, jumpHref: jumpHref, onChange: paint }); }
  function paint() {
    var slot = document.getElementById('wb-slot');
    if (!slot) return;
    var n = WrongBook.count({});
    slot.innerHTML = '';
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'wb-badge' + (n ? ' on' : '');
    b.textContent = '错题本 ' + n + ' 道';
    b.onclick = open;
    slot.appendChild(b);
  }
  paint();
  window.__wbPaint = paint;
})();
</script>""".replace("__BOOKMAP__", json.dumps(bookmap, ensure_ascii=False))
    return js, init


def render(grade_html: str, book_href) -> str:
    global _NAMES, _REG
    import subjects as REG
    from build_shelf import chn_chars

    _REG = REG
    _NAMES = REG.book_names()
    cc = chn_chars()
    math_books = prim_books("math")
    chn_books = prim_books("chn")
    m_u, m_x, m_l, m_a = subject_totals(math_books)
    c_u, c_x, c_l, c_a = subject_totals(chn_books)
    # 12 册的拓展讲数若一致，就写清「每册 N 讲」；不一致只说「每册一份」，不在首页写死数字
    addl_set = {addl_n(b) for b in math_books}
    a_txt = ("每册 %d 讲内容拓展" % addl_set.pop()) if len(addl_set) == 1 else "每册一份内容拓展"
    n_widget = sum(widget_n(b) for b in math_books)
    sheets = m_l + c_l
    mp = _map_numbers()
    # 学年表里没有某科的那一格，build_shelf.grade_view() 会填一个「·」占位；首页这边留空更干净
    grade_html = grade_html.replace('<td class="na">·</td>', '<td class="na"></td>')

    n_subj_v, n_books_v = REG.n_subj(), REG.n_books()
    search_n = len(REG.search_books())

    def subj_block(subj, books):
        """一科一段：上面一行小字（多少册 / 单元 / 课时），下面是表和说明。"""
        u, x, l, a = subject_totals(books)
        n = len(books)
        if subj == "math":
            sub = ("小学数学 %d 册 · %d 单元（另 %d 个不编号的专题） · %d 课时 · %s"
                   % (n, u, x, l, a_txt))
            notes = ('<ul class="notes">'
                     '<li><b>单元按教材编号</b>；教材里不编号的活动课（生活中的负数、体育中的数学、'
                     '水是生命之源）单独记「专题」。</li>'
                     '<li><b>内容拓展</b>是每册一份 A4 练习纸（随堂笔记 + 练习 + 答案），'
                     '节页上的金卡直接跳到对应那一讲。</li>'
                     '<li><b>互动课件</b>先做了 %d 个（三年级下册、五年级下册），其余节的蓝卡位置留着，'
                     '没内容就不显示。</li>'
                     '<li>整段书架：<a class="lk" href="math/index.html?seg=prim">小学数学 %d 册 一页排开</a>。</li>'
                     '</ul>' % (n_widget, n))
        elif subj == "chn":
            sub = ("小学语文 %d 册 · %d 单元（另 %d 个专题） · %d 课时 · <b>%d</b>会认字 · "
                   "<b>%d</b>会写字（%d 册按字去重）" % (n, u, x, l, cc["read"], cc["write"], n))
            notes = ('<ul class="notes">'
                     '<li><b>课时按教材篇目算</b>：一篇课文、一次习作、一个语文园地，各算一课。</li>'
                     '<li><b>会认 / 会写</b>是 %d 册按字去重后的合计数，单册字数在节页生字表和字词索引里。</li>'
                     '<li>按字查课文：<a class="lk" href="chn/chars.html">字词索引</a>（一字一条，回链到那一课）。</li>'
                     '<li>整段书架：<a class="lk" href="chn/index.html">小学语文 %d 册 一页排开</a>。</li>'
                     '</ul>' % (n, n))
        else:
            sub = "小学%s %d 册 · %d 单元 · %d 课时" % (TAB_LABEL.get(subj, ""), n, u, l)
            notes = ('<ul class="notes">'
                     '<li>册表跟着数据走：单元、课时、专题数都从 <code>data/sections</code> 现读。</li>'
                     '<li>整段书架：<a class="lk" href="%s/index.html">小学%s %d 册 一页排开</a>。</li>'
                     '</ul>' % (subj, TAB_LABEL.get(subj, ""), n))
        return sub, notes

    book_tabs, tab_items, tab_labels = _tabs(book_href, subj_block)
    new_books = sum(len(books) for _, _, books in tab_items)
    # 还没改版的册数 = 注册表总册数 − 已经进页签的册；不另写一份名单
    n_old = n_books_v - new_books
    have = {subj for subj, _, _ in tab_items}
    rest = ([] if "en" in have else ["小学英语"]) + ["初中", "高中"]
    rest_txt = "、".join(rest)
    tab_toc = " / ".join(tab_labels)
    tab_names = "、".join("小学" + l for l in tab_labels)

    wb_js, wb_init = _wrongbook(book_href)
    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>课本指南 · {tab_names} {new_books} 册 · EduAtlas</title>
<style>{CSS}</style>
</head>
<body class="guide">
<header class="gbar"><div class="in">
  <b class="home"><a href="index.html">课本学习工具</a></b>
  <span class="book">人教版 · 义务教育教科书</span>
  <span class="sep">/</span><span class="cur">首页指南</span>
  <div class="wb-slot" id="wb-slot"></div>
  <div class="right">{tab_names}已改版 <b>{new_books}</b> 册　·　双击打开，不联网</div>
</div></header>

<div class="hero"><div class="in">
  <p class="kick"><span class="nw">一册一页总览</span>　·　<span class="nw">一单元一页</span>　·　<span class="nw">一课一节一页</span></p>
  <h1>课本<span>指南</span></h1>
  <p class="lead">{tab_names}共 {new_books} 册换了版式：<b>册总览 → 单元页 → 一课一节一页</b>，
     不再是<span class="nw">「一整册塞进一个网页」</span>。教材原页、栏目框、例题与练习都落在各自那一页上，
     地址也从一册细到一节。<br>
     剩下的{rest_txt}仍是旧版一册一页，入口照旧。这一页说清新版怎么排、从哪儿点进去。</p>
  <div class="stats">
    <div class="stat"><b>{n_subj_v}</b><span>科目</span></div>
    <div class="stat"><b>{n_books_v}</b><span>册</span></div>
    <div class="stat"><b>{new_books}</b><span>册已改版</span></div>
    <div class="stat"><b>{sheets}</b><span>节课页</span></div>
  </div>
</div></div>

<main class="layout">
<nav class="toc" id="toc">
  <p class="toc-h">本页</p>
  <a href="#diff"><span class="n">01</span>改了什么</a>
  <a href="#anatomy"><span class="n">02</span>一页里有什么</a>
  <a href="#howto"><span class="n">03</span>怎么用</a>
  <a href="#books"><span class="n">04</span>小学课本（{tab_toc}）</a>
  <a href="#others"><span class="n">05</span>其余科目</a>
  <a href="#maps"><span class="n">06</span>六张图</a>
  <a href="#tools"><span class="n">07</span>工具</a>
</nav>

<div class="col">
  <section class="card" id="diff">
    <h2><span class="no">01</span>改了什么</h2>
    <p class="sub">旧版是「一册一页」，新版是「一册一页 + 一课一页」</p>
    <p>旧版把整整一册塞进一个网页：用页签切「学一学 / 想一想 / 玩一玩」，读完一课再点下一课，
       地址始终停在册上。<b class="hl">能读，但指不到课</b>——想单独发给学生一节、单独印一张，都做不到。</p>
    <p>新版把它拆成两层。<b class="hl">册总览</b>是一册的目录：哪几个单元、每个单元几课时、教材第几页到第几页；
       <b class="hl">节页</b>是一节课的网页：教材原页、栏目框、例题、练习全在那一页里。
       册总览的左栏按单元收拢，从第一课翻到最后一课不用回册页。</p>
    <div class="versus">
      <div class="vs"><h4>旧版 · 一册一页</h4><ul>
        <li>地址只到<b>册</b>，指不到课</li>
        <li>页签切内容，一页装整册</li>
        <li>打印只能整册印</li>
      </ul></div>
      <div class="vs new"><h4>新版 · 一课一节一页</h4><ul>
        <li>每节课一个地址，<b>可以单发</b></li>
        <li>左栏按单元收拢，翻节不跳</li>
        <li>A4 只印这一节，图例题表不切半</li>
        <li>同一节还能挂<b>互动课件</b>与<b>练习纸</b></li>
      </ul></div>
    </div>
    <p>代价是多点一次：以前在册页里点页签，现在是册 → 单元 → 课时。所以下面把三层的入口和每页有什么写清楚，
       找册的那张表就在第 04 节。</p>
  </section>

  <section class="card" id="anatomy">
    <h2><span class="no">02</span>一页里有什么</h2>
    <p class="sub">以一节数学课为例：六处地方，对上图里的六个编号</p>
    <div class="anat">{SVG_ANATOMY}</div>
    <ul class="legend">
      <li><span class="ln">1</span><div><b>顶栏</b>　册名 → 当前单元（点「单元页 ↗」回去）→ 本课时；
        右边是「打印本课时」。</div></li>
      <li><span class="ln">2</span><div><b>左栏目录</b>　一册的单元全在这，当前单元展开、其余收起；
        换到下一节，左栏原地不动。</div></li>
      <li><span class="ln">3</span><div><b>正文白卡</b>　教材原页逐页放大，图下注印刷页码；
        重排的节按教材行文，首行缩进两字。</div></li>
      <li><span class="ln">4</span><div><b>栏目框</b>　观察 / 思考 / 探究 / 归纳四色，取的是教材栏目底色——
        翻书和看屏幕是同一种颜色。</div></li>
      <li><span class="ln">5</span><div><b>两张卡</b>　蓝卡是能动手的互动课件，金卡是这一节的内容拓展
        （A4 练习纸，题 + 答案）。没有就空着，不占位。</div></li>
      <li><span class="ln">6</span><div><b>页底</b>　本单元其余课时，按教材页码范围排，直接从这儿跳。</div></li>
    </ul>
  </section>

  <section class="card" id="howto">
    <h2><span class="no">03</span>怎么用</h2>
    <p class="sub">三步：选册 → 看单元 → 进课时</p>
    <div class="steps">
      <div class="step"><span class="sn">1</span><h4>选册</h4>
        <p>在 04 节那张表里按年级点「上册 / 下册」，一进就是这一册的册总览；
           换科点表上面那一排页签。</p></div>
      <div class="step"><span class="sn">2</span><h4>看单元</h4>
        <p>册总览一单元一段：要学什么、在知识图谱里接哪、跨册的来龙去脉，
           点单元名进单元页。</p></div>
      <div class="step"><span class="sn">3</span><h4>进课时</h4>
        <p>左栏点节号。读完「打印本课时」；要动手点蓝卡，要练习点金卡。</p></div>
    </div>
    <p>手机上左栏会收成顶部一排胶囊，其余一样。所有页面都是单文件，双击打开，不联网、不用装东西。</p>
  </section>

  <section class="card" id="books">
    <h2><span class="no">04</span>小学课本</h2>
    <p class="sub">按年级摆成一张表，一科一个页签；同一行左右是上下学期，点册名进册总览</p>
    {book_tabs}
  </section>

  <section class="card" id="others">
    <h2><span class="no">05</span>其余科目</h2>
    <p class="sub">{rest_txt}共 {n_old} 册还没换成新版：高中数学必修第一册已经拆到节，其余仍是一册一页</p>
    {_other_stages(skip=("en-pri",) if "en" in have else ())}
    <details class="yearbox">
      <summary>全站学年表：一年一行，同一年的书摆在一格里</summary>
      {grade_html}
    </details>
  </section>

  <section class="card" id="maps">
    <h2><span class="no">06</span>六张图</h2>
    <p class="sub">不是书架，是看「知识怎么排、什么先学」；纵轴都是册次，横轴各是各的</p>
    <ul class="mapl">
      <li><a href="mathematics.html"><span class="mh">数学<em>{mp['n_theme']} 条主题</em></span></a>
        <div class="md">横轴是主题，按教材里第一次出现的顺序排：数的认识 → 立体图形 → … → 比和比例。
          哪条线在哪一册起、哪一册断，一眼看到。</div></li>
      <li><a href="chnmap.html"><span class="mh">语文<em>{mp['n_chn_dom']} 个域 · {mp['n_chn_line']} 条线</em></span></a>
        <div class="md">3 条先决（拼音 / 识字 / 写字）+ 16 条读写线；识字、写字只铺到五年级下，
          六年级的单元目标里不再写识字数。</div></li>
      <li><a href="enmap.html"><span class="mh">英语<em>{mp['n_en_dom']} 个域 · {mp['n_en_pile']} 根桩</em></span></a>
        <div class="md">桩是话题，点是「能做什么」的一句目标，共 {mp['n_en_item']} 条。
          口语交际一列占大头，不是分类分歪了——教材把目标写成了说话。</div></li>
      <li><a href="phymap.html"><span class="mh">物理<em>{mp['n_phy']} 条主题线</em></span></a>
        <div class="md">电学一格最粗（九全一册 5 章压在一列）；热学被册次切开，物态变化在八上、
          内能在九全，同一列上下两格不相邻就是这条线断过。</div></li>
      <li><a href="chemmap.html"><span class="mh">化学<em>{mp['n_chem']} 条主题线</em></span></a>
        <div class="md">只有 2 册 11 单元；酸碱盐只在最末，前面 9 个单元都是它的前置。</div></li>
      <li><a href="histmap.html"><span class="mh">历史<em>{mp['n_hist']} 个时段</em></span></a>
        <div class="md">单元名本身就是「时期 + 一句主题」，所以横轴换成时段；
          中外同期不在同一册，八上是中国，九上才回头讲世界。</div></li>
    </ul>
    <p>另外三页不是书架：<a class="lk" href="map3d-pair.html">双星系 · 人教版 × 海外版</a>、
       <a class="lk" href="marble.html">Marble 覆盖条</a>、
       <a class="lk" href="marble-hs.html">海外课程 Grade 9–12</a>。</p>
  </section>

  <section class="card" id="tools">
    <h2><span class="no">07</span>工具</h2>
    <p class="sub">不按册走、随手能用的几样</p>
    <div class="tools">
      <a class="tool" href="today.html"><b>今天练 10 道</b>
        <span>随机十道口算 / 选择，本地记成绩，不用登录。</span></a>
      <a class="tool" href="search.html"><b>搜一搜 {search_n} 册</b>
        <span>按字、词、句子找课文，从搜到的位置点回原页。</span></a>
      <a class="tool" href="chn/chars.html"><b>字词索引</b>
        <span>小学语文一字一条，按字或拼音查册课。</span></a>
      <a class="tool" href="curriculum-std.html"><b>课标对照</b>
        <span>义务教育数学课程标准 2022 的内容要求条目。</span></a>
      <a class="tool" href="process.html"><b>过程能力层</b>
        <span>教材天天在练的动作：观察、操作、说理、记录。</span></a>
      <div class="tool static"><b>错题本</b>
        <span>在每个节页与这一页右上角，同一台机器的所有页面共用一份。</span></div>
    </div>
  </section>
</div>
</main>

<footer>
  数据全部来自教材抽取：单元、课时、页码都是教材印刷页码，可逐条翻书核对。
  首页由 <b>scripts/build_shelf.py</b> 生成，数字跟着数据走，不手写。
  本页不联网、不需要服务器，双击即可打开。
</footer>

{TABS_JS}
<script>
(function () {{
  var links = [].slice.call(document.querySelectorAll('#toc a[href^="#"]'));
  var targets = links.map(function (a) {{
    return document.getElementById(a.getAttribute('href').slice(1));
  }});
  var ticking = false;
  function paint() {{
    ticking = false;
    var line = 120, best = 0;
    for (var i = 0; i < targets.length; i++) {{
      if (targets[i] && targets[i].getBoundingClientRect().top <= line) best = i;
    }}
    links.forEach(function (a, i) {{ a.classList.toggle('on', i === best); }});
  }}
  function onScroll() {{
    if (!ticking) {{ ticking = true; window.requestAnimationFrame(paint); }}
  }}
  window.addEventListener('scroll', onScroll, {{ passive: true }});
  paint();
}})();
</script>
{wb_js}
{wb_init}
</body>
</html>
"""

    wb_js, wb_init = _wrongbook(book_href)
    head, sep, rest = page.partition("</head>")
    # 去折行空格只对 HTML 做：<script> 里的中文注释一旦和下一行粘在一起，
    # 整行代码就被 // 吃掉，脚本会整段不执行（错题本徽标就是这么消失的）。
    parts = re.split(r"(<script\b.*?</script>)", rest, flags=re.S)
    rest = "".join(p if p.lstrip().startswith("<script") else tighten(p) for p in parts)
    return head + sep + rest
