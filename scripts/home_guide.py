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
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "web"
SECTIONS = ROOT / "data" / "sections"
DERIVED = ROOT / "data" / "derived"

GR_CN = "一二三四五六七八九"      # 小学 1–6 + 初中 7–9；册表按年级分行的行头取这里

# 03 课本：一科一个页签，顺序就是这个顺序。每科 panel 里先排「已换成一课一节一页」的学段，
# 再排还没换的学段（一行一段）。段是数据判据：小学段看 href 是否落在 prim/，旧段看注册表里那几张卡。
TAB_ORDER = (("math", "数学"), ("chn", "语文"), ("en", "英语"),
             ("phy", "物理"), ("chem", "化学"), ("bio", "生物"), ("hist", "历史"))
TAB_LABEL = dict(TAB_ORDER)

# 「还没进节页体系的册」不再列名单：一律拿注册表每张卡的 books 减掉已经进节页族的册，
# 剩下的按册排成表（D-599）。所以哪一册迁完，它自己从旧表里消失、出现在学段册表里。
STAGE_CN = {"primary": "小学", "junior": "初中", "senior": "高中"}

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
/* 扉页排成一条信息带：标题 | 三层体系 | 四个总数 + 星图入口（D-568） */
.hero .in{max-width:1240px;margin:0 auto;padding:24px 28px 16px}
.hero-top{display:flex;align-items:flex-end;justify-content:space-between;
  gap:20px;flex-wrap:wrap}
.kick{margin:0 0 10px 4px;padding-left:18px;border-left:1px solid var(--line);
  font-size:12px;letter-spacing:.14em;color:#9a9aa2;white-space:nowrap}
.hero h1{margin:0 0 2px;font-size:34px;line-height:1.2;font-weight:600;letter-spacing:.04em}
.hero h1 span{color:var(--blue)}
.hero .lead{margin:10px 0 0;max-width:1140px;font-size:15px;
  line-height:1.95;color:#4a4a52;text-wrap:pretty}
.hero .lead b{color:#1b1b1f;font-weight:600;white-space:nowrap}
/* 统计与「看星图」按钮同一行：按钮靠右、与统计底线齐，省掉独占的一行 */
.stats-row{display:flex;align-items:flex-end;justify-content:flex-end;gap:20px;
  flex-wrap:nowrap;margin:0 0 2px}
.stats{display:flex;gap:34px;flex-wrap:wrap}
.stat b{display:block;font-size:24px;line-height:1.2;font-weight:600;letter-spacing:.01em}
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
table.books.hs thead th.g{padding-top:0;font-size:11.5px;letter-spacing:.14em;color:#a8a8b0}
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

/* 课本：一科一个页签；页签里先是小学册表，再是还没换新版的学段（一行一段） */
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

/* 页签里的学段：段头 + 册表；旧段坠在册表说明下面，一行一段 */
h4.seg{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 12px;
  font-size:15px;font-weight:600;color:#1b1b1f;letter-spacing:.02em}
h4.seg b{font-weight:600}
h4.seg span{font:400 12.5px/1.8 "Microsoft YaHei",sans-serif;color:#9a9aa2;letter-spacing:0}
/* .olds / .old 一整族随「一行旧段 + 二段入口」退役（D-599）：旧册一律排成册表 */
.nw{white-space:nowrap}
.s-chn{--sc:#c2701c;--sc-soft:#fcf2e4}
.s-math{--sc:#1e63b0;--sc-soft:#eaf2fb}
.s-en{--sc:#0f766e;--sc-soft:#e7f3f1}
.s-phy{--sc:#6d28d9;--sc-soft:#f1ecfb}
.s-chem{--sc:#15803d;--sc-soft:#e8f5ec}
.s-bio{--sc:#6b7f19;--sc-soft:#f1f4e2}
.s-hist{--sc:#a16207;--sc-soft:#fbf2e0}
.s-other{--sc:#8a8a92;--sc-soft:#f3f4f6}

/* 看体系：星图入口卡（封面 + 一句话 + 按钮），下面是六张分科图 */
.star{display:grid;grid-template-columns:300px 1fr;gap:26px;align-items:center;
  margin:4px 0 6px;padding:18px 20px;border:1px solid var(--line);border-radius:8px;
  background:linear-gradient(180deg,#fbfdff,#f6fafd);text-decoration:none;color:inherit;
  transition:border-color .14s,box-shadow .14s}
.star:hover{border-color:#cddced;box-shadow:0 1px 8px rgba(11,99,182,.07)}
.star svg{display:block;width:100%;height:auto}
.star-tx{min-width:0}
.star-tx b{display:block;font:600 17px/1.5 "Microsoft YaHei",sans-serif;color:#1b1b1f}
.star-tx b span{margin-left:9px;font-size:12.5px;font-weight:400;color:#9a9aa2;letter-spacing:.02em}
.star-tx em{display:block;margin:7px 0 12px;font:400 13px/1.9 "Microsoft YaHei",sans-serif;
  font-style:normal;color:#7a7a82}
.star-go{display:inline-block;padding:6px 15px;border-radius:999px;background:var(--blue-deep);
  color:#fff;font:600 12.5px/1.6 "Microsoft YaHei",sans-serif}
.star:hover .star-go{background:#0a559c}
.maps-h{margin:26px 0 12px;font-size:11.5px;letter-spacing:.14em;color:#9a9aa2;font-weight:600}
/* 扉页那枚次按钮：只开星图，弱样式，不抢「找册」 */
.hero-act{margin:0 0 3px}
.hero-act a{display:inline-block;padding:7px 15px;border:1px solid var(--line);border-radius:999px;
  background:#fff;color:#5f6b78;font:400 13px/1.6 "Microsoft YaHei",sans-serif;text-decoration:none;
  transition:color .12s,border-color .12s}
.hero-act a:hover{color:var(--blue-deep);border-color:#cddced}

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
/* 能动手的器材：原旧册架底部那几张卡，现在收成 05 卡底一行胶囊（D-548） */
.inst{margin:20px 0 0;padding:15px 16px 13px;border:1px solid var(--line);border-radius:8px;background:#fcfdff}
.inst-h{margin:0 0 10px;line-height:1.8}
.inst-h b{display:block;margin-bottom:3px;font-size:13.5px;color:var(--ink)}
.inst-h span{font-size:12.5px;color:#8a8a92}
.inst-l{display:flex;flex-wrap:wrap;gap:7px;margin:0;padding:0;list-style:none}
.inst-l a{display:inline-block;padding:3px 10px;border-radius:999px;background:#fff;border:1px solid #dde5ee;
  color:#41505f;font-size:12.5px;line-height:1.7;text-decoration:none;transition:color .12s,border-color .12s}
.inst-l a:hover{color:#0b63b6;border-color:#b9cfe4}
.inst-l a i{margin-left:6px;font-style:normal;color:#a8a8b0;font-size:11.5px}

.tool{display:block;padding:14px 16px 12px;border:1px solid var(--line);border-radius:8px;
  background:#fcfcfd;transition:border-color .12s,background .12s}
.tool:hover{border-color:var(--blue-tag);background:#f7fbfe}
.tool b{display:block;font-size:14px;font-weight:600;margin-bottom:4px}
.tool span{display:block;font-size:12.5px;line-height:1.75;color:#8a8a92}
.tool.static{cursor:default;grid-column:1/-1}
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
  .hero .in{padding:34px 20px 26px}
  .hero-top{display:block}
  .hero h1{font-size:34px;margin:10px 0 12px}
  .kick{margin:0 0 8px;padding-left:0;border-left:0}
  .stats-row{justify-content:flex-start;margin:18px 0 0;flex-wrap:wrap}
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
  .stats-row{display:block}
  .hero-act{margin:18px 0 0}
}
@media (max-width:720px){
  .gbar .right{margin-left:0;width:100%}
  .hero h1{font-size:30px}
  .hero .lead{font-size:14.5px}
  .kick{font-size:11.5px;letter-spacing:.14em}
  .stats{gap:22px}
  .stat+.stat{padding-left:22px}
  .stat b{font-size:22px}
  .legend{grid-template-columns:1fr}
  .tools{grid-template-columns:1fr}
  .tabs button{padding:8px 11px 10px;font-size:13.5px}
  table.books th.g{width:52px;padding-top:16px}
  .bk-m{flex-direction:column;align-items:flex-start;gap:5px}
  .mapl li{grid-template-columns:1fr;gap:5px}
  .star{grid-template-columns:1fr;gap:14px;padding:16px}
  .star svg{max-width:340px}
}
@media (max-width:640px){.right .wide-only{display:none}
  /* 七科页签在手机上一行放不下，改成横向滚动的胶囊，不折行、不换行占两排 */
  .tabs{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;
    scrollbar-width:none;border-bottom:1px solid var(--line)}
  .tabs::-webkit-scrollbar{display:none}
  .tabs button{flex:0 0 auto;background:#f7f8fa;border-radius:999px;margin-bottom:10px;
    border-bottom:2px solid transparent}
  .tabs button[aria-selected="true"]{background:var(--blue-deep);color:#fff}
  .tabs button[aria-selected="true"] em{color:#d6e8f8}
  .tabs button:hover{background:#eef4fa}
  /* 册表在窄屏改成「一年级」一行两格：三列表最小宽度会把页面顶宽 */
  table.books thead{display:none}
  table.books tbody{display:block}
  table.books tbody tr{display:grid;grid-template-columns:1fr 1fr;gap:2px 12px;
    padding:13px 0 11px;border-bottom:1px solid var(--line-soft)}
  table.books tbody tr:hover{background:none}
  table.books th.g{grid-column:1 / -1;width:auto;padding:0 0 6px;font-size:12px;
    letter-spacing:.1em;color:#9a9aa2}
  table.books td{padding:0;border:0}
  table.books.hs tbody tr{grid-template-columns:1fr}
  table.books.hs tbody th.g{display:none}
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

# 教育星图的封面：两朵盘并排、星点按域撒开。不写数字、不引外部图，跟着首页一起双击就能看。
STAR_SVG = """<svg viewBox="0 12 400 146" role="img" aria-label="教育星图 · 星系群示意：两朵盘并排">
<g transform="translate(100,84) rotate(-16)">
  <ellipse rx="94" ry="35" fill="#e6f0fa" stroke="#b9d3e9"/>
  <ellipse rx="64" ry="23" fill="none" stroke="#d9e7f4"/>
  <ellipse rx="36" ry="12" fill="none" stroke="#d9e7f4" stroke-dasharray="3 3.5"/>
  <circle r="5" fill="#0b63b6"/>
  <g fill="#2f7fc4">
    <circle cx="31" cy="-7" r="2.9"/><circle cx="-47" cy="6" r="2.7"/><circle cx="60" cy="9" r="2.3"/>
    <circle cx="-16" cy="-15" r="2.5"/><circle cx="80" cy="-5" r="2.2"/><circle cx="-76" cy="-3" r="2.4"/>
    <circle cx="11" cy="14" r="2.5"/><circle cx="-27" cy="12" r="2.2"/><circle cx="43" cy="-13" r="2.1"/>
    <circle cx="-58" cy="-11" r="2.1"/><circle cx="18" cy="-22" r="1.9"/>
  </g>
  <g fill="#7fb3dd">
    <circle cx="22" cy="20" r="1.9"/><circle cx="-60" cy="13" r="1.8"/><circle cx="69" cy="-16" r="1.8"/>
    <circle cx="-36" cy="-20" r="1.7"/><circle cx="50" cy="19" r="1.8"/>
  </g>
</g>
<g transform="translate(300,86) rotate(-16)">
  <ellipse rx="80" ry="30" fill="#e4f2ef" stroke="#b0d5cf"/>
  <ellipse rx="52" ry="19" fill="none" stroke="#d5eae6" stroke-dasharray="3 3.5"/>
  <circle r="4.4" fill="#0b7b74"/>
  <g fill="#17968c">
    <circle cx="25" cy="-6" r="2.6"/><circle cx="-39" cy="7" r="2.4"/><circle cx="54" cy="7" r="2"/>
    <circle cx="-13" cy="-12" r="2.2"/><circle cx="68" cy="-9" r="1.9"/><circle cx="-64" cy="-2" r="2.1"/>
    <circle cx="9" cy="12" r="2.2"/><circle cx="-24" cy="10" r="1.9"/><circle cx="34" cy="-14" r="1.8"/>
  </g>
  <g fill="#79bdb6">
    <circle cx="17" cy="16" r="1.7"/><circle cx="-50" cy="9" r="1.6"/><circle cx="44" cy="15" r="1.6"/>
  </g>
</g>
<g stroke="#dcdce2" fill="none">
  <path d="M184 84 h32" stroke-dasharray="2 4"/><path d="M226 86 h-8" stroke-dasharray="2 4"/>
</g>
<circle cx="200" cy="84" r="1.7" fill="#c9c9d1"/>
</svg>"""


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
    """(编号单元, 非编号专题, 课时)。toc 是教材目录原样：ch 形如「第三单元 分数除法」。

    英语这套的 ch 是「Unit 1 …」「Revision 1」「Recycle」，没有「第…单元」，
    而且复习单元在左栏会被合并成一条（五下 Recycle 1/2 只剩一个 ch），所以英语的单元数
    不数 toc，改数节页体系那份 section_links.json 的单元（那才是真正落了几张单元页）。
    """
    d = read_json(SECTIONS / f"{book}.json")
    toc = d.get("toc", [])
    lessons = sum(len(t.get("items", [])) for t in toc)
    if book.startswith("bio-"):
        # 生物的条目里混着综合实践项目（4.6.p1）与单元小结（4.r）：它们有页有号，但不是节。
        # 册卡上「24 课时」会把 10 节数成 12，所以生物只数节，量词也换成「节」。
        lessons = sum(1 for t in toc for it in t.get("items", [])
                      if not re.search(r"\.(?:r|p\d+)$", it.get("no") or ""))
    if str(d.get("subject_stage", "")).startswith("en"):
        sl = DERIVED / "en" / book / "section_links.json"
        if sl.exists():
            units = json.loads(sl.read_text(encoding="utf-8")).get("units") or {}
            if units:
                return len(units), 0, lessons
    numbered = sum(1 for t in toc
                   if str(t.get("ch", "")).startswith("第")
                   or re.match(r"^(Unit|Recycle|Revision|Module)\b", str(t.get("ch", "")).strip()))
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


CHN_JR_BOOKS = ("chn-g7a", "chn-g7b", "chn-g8a", "chn-g8b", "chn-g9a", "chn-g9b")


def chn_jr_addl() -> tuple[int, int, int] | None:
    """初中语文六册的内容拓展练习纸：册数 / 讲数 / 题数。

    全部从各册 addl-print.html 内嵌的 data JSON 现算（与节页组卡、册桥、单元页同一份数据），
    不写死「70 讲 700 题」——九上只有 5 个单元时这里自然变成 10 讲 100 题。
    """
    books = [b for b in CHN_JR_BOOKS if addl_n(b)]
    if not books:
        return None
    n_topic = n_q = 0
    for b in books:
        p = _book_dir(b) / "addl-print.html"
        m = re.search(r'<script id="data" type="application/json">(.*?)</script>',
                      p.read_text(encoding="utf-8"), re.S)
        for t in json.loads(m.group(1)).get("topics") or []:
            n_topic += 1
            n_q += len(t.get("drills") or []) + len(t.get("quiz") or [])
    return len(books), n_topic, n_q


def chn_skill_n(domain: str) -> int:
    """语文能力点页（prim/chn/skills.html）里某个域的作者条目数。D-705：60 条只补两个空域，
    单独计数、不并入教材的 686 条；数字从 chn_skill_framework.json 现读，不写死 47 / 13。"""
    p = DERIVED / "chn" / "chn_skill_framework.json"
    if not p.exists():
        return 0
    try:
        meta = json.loads(p.read_text(encoding="utf-8")).get("meta") or {}
    except Exception:
        return 0
    return int((meta.get("by_domain_author") or {}).get(domain, 0) or 0)


def unit_word(book: str) -> str:
    """教材里最小单位的写法：历史整册连续课号（第1课…第24课），写「课」；其余写「课时」。

    生物例外写「节」：教材单位就是节，单元里还夹着综合实践项目与单元小结（`sec_counts` 只数节）。
    """
    if book.startswith("hist-"):
        return "课"
    return "节" if book.startswith("bio-") else "课时"


def cell(book: str, href_fn) -> str:
    nu, nx, nl = sec_counts(book)
    name = _NAMES[book]
    short = name.split(" ", 1)[1] if " " in name else name
    meta = f'<span class="num">{nu} 单元 · {nl} {unit_word(book)}</span>'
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


# 高中数学：注册表册 id（x1/x2/x3=选择性必修）与磁盘文件名前缀（g2a/g2b/g2c）不是一套，
# 映射只写这一处。五册各占一个目录（D-628，对齐 prim/math）：
# output/web/hs/math/math-a-<前缀>/math-a-<前缀>-<章>-<节>.html。
HS_MATH = {"math-a-g1a": "g1a", "math-a-g1b": "g1b",
           "math-a-x1": "g2a", "math-a-x2": "g2b", "math-a-x3": "g2c"}
HS_SHORT = {"math-a-g1a": "必修一", "math-a-g1b": "必修二",
            "math-a-x1": "选必一", "math-a-x2": "选必二", "math-a-x3": "选必三"}


def hs_page_href(fn: str) -> str:
    """数学页文件名 → 站内相对路径（页在 hs/math/math-a-<前缀>/ 下，册目录与图都在上一层）。"""
    return "hs/math/math-a-%s/%s" % (fn.split("-")[2], fn)


@lru_cache(maxsize=1)
def hs_math_index() -> dict:
    """高中数学五册的章/节：没有 data/sections/<book>.json，数据只在磁盘上。

    所以扫 output/web/hs/math/math-a-*/math-a-*.html：文件名给册/章/节，`<title>` 前半句给节名。
    返回 {前缀: {"ch": {章号…}, "secs": [(章, 节, 子, 文件名)…] 按节次排, "sum": 小结数}}。
    """
    sec_re = re.compile(r"^math-a-(g\d[a-c])-(\d+)-(\d+)(?:-([0-9a-z]+))?\.html$")
    sum_re = re.compile(r"^math-a-(g\d[a-c])-(\d+)-sum\.html$")
    idx: dict = {}
    for f in sorted((OUT / "hs" / "math").glob("math-a-*/math-a-*.html")):
        m, sm = sec_re.match(f.name), sum_re.match(f.name)
        if not m and not sm:
            continue
        pre = (m or sm).group(1)
        d = idx.setdefault(pre, {"ch": set(), "secs": [], "sum": 0})
        d["ch"].add(int((m or sm).group(2)))
        if sm:
            d["sum"] += 1
        else:
            d["secs"].append((int(m.group(2)), int(m.group(3)), m.group(4) or "", f.name))
    for d in idx.values():
        d["secs"].sort()
    return idx


def hs_segline(books) -> str:
    """高中段头那串数字：册 · 章 · 节 · 章小结（都是现扫磁盘，不写死）。"""
    idx = hs_math_index()
    ds = [idx[HS_MATH[b]] for b in books if HS_MATH.get(b) in idx]
    n_ch = sum(len(d["ch"]) for d in ds)
    n_sec = sum(len(d["secs"]) for d in ds)
    n_sum = sum(d["sum"] for d in ds)
    return ("%d 册 · %d 章 · %d 节（另 %d 个章小结，共 %d 页）· 点册名从第一节进，左栏是整册章节目录"
            % (len(ds), n_ch, n_sec, n_sum, n_sec + n_sum))


def hs_book_table(books, href_fn) -> str:
    """高中册表：没有上下册之分，五册一排——册 | 章 · 节。

    册名点进去落在该册**第一节**：高中还没有册页（一册一页的册总览），而每张节页的左栏
    就是整册章节目录，所以从第一节进等于从册目录进，格子里明写「从 1.1 进」不让人猜。
    """
    idx = hs_math_index()
    rows = []
    for b in books:
        d = idx.get(HS_MATH.get(b, ""))
        if not d:
            continue
        nm = _NAMES.get(b, b)
        short = re.sub(r"（[^）]*）", "", nm.split(" ", 1)[1] if " " in nm else nm).strip()
        first = d["secs"][0]
        # 节号层级：11-1-1 → 11.1.1；9-2-1a 的尾字母是并列节（不放点），与页面标题口径一致
        f0 = "%d.%d" % (first[0], first[1]) + (
            ("." + first[2]) if first[2].isdigit() else first[2])
        rows.append('<tr><th class="g">%s</th><td><a class="bk" href="%s" title="%s">'
                    '<span class="bk-t">%s</span><span class="bk-m">'
                    '<span class="num">%d 章 · %d 节</span><i class="tg">从 %s 进</i>'
                    '</span></a></td></tr>'
                    % (HS_SHORT.get(b, b), hs_page_href(first[3]), nm, short,
                       len(d["ch"]), len(d["secs"]), f0))
    return ('<table class="books hs"><thead><tr><th class="g">册</th><th>章 · 节</th></tr></thead>'
            '<tbody>%s</tbody></table>' % "".join(rows))


def hs_i3d_links() -> list:
    """高中数学带可动示意图的节：扫页面里的 `class="i3d` 块，节号与节名从 h1 取。

    首页原来只列册数与节数，两处可动件埋在节页正文里、外面翻不到（D-621 补）。
    """
    out = []
    for f in sorted((OUT / "hs" / "math").glob("math-a-*/math-a-*.html")):
        t = f.read_text(encoding="utf-8")
        if 'class="i3d' not in t:
            continue
        m = re.search(r'<h1 class="sec"><span class="num">(.*?)</span>(.+?)</h1>', t, re.S)
        num = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
        nm = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))).strip() if m else ""
        out.append((f.name, num, nm))
    return out


HS_CHN_DIR = ROOT / "data" / "hs" / "chinese"


def hs_chn_short(label: str) -> str:
    """「选择性必修 中册」→ 选必中（高中册表第一列的短标签，只有这一处派生）。"""
    tail = next((c for c in ("上", "中", "下") if c in label), "")
    return ("选必" if "选择性" in label else "必修") + tail


@lru_cache(maxsize=1)
def hs_chn_index() -> dict:
    """高中语文五册：`data/hs/chinese/chn-a-<前缀>.json` 就是权威结构（units → lessons → pieces），
    比扫磁盘准。首课固定是 `hs/chn/chn-a-<前缀>/chn-a-<前缀>-1-1.html`（各册第 1 单元第 1 课），
    磁盘上有才给链接；册桥与单元页同目录（D-683 图随册、页随册）。"""
    idx = {}
    for f in sorted(HS_CHN_DIR.glob("chn-a-*.json")):
        d = read_json(f)
        book = d["code"]
        pre = book.replace("chn-a-", "")
        first = "chn/%s/%s-1-1.html" % (book, book)
        c = d.get("counts") or {}
        idx[book] = {"label": d.get("label", ""), "units": c.get("units", len(d.get("units") or [])),
                     "lessons": c.get("lessons", 0), "pieces": c.get("pieces", 0),
                     "first": first if (OUT / "hs" / first).exists() else "",
                     "bridge": "chn/%s/%s-unit.html" % (book, book)}
    return idx


def hs_chn_segline(books) -> str:
    idx = hs_chn_index()
    ds = [idx[b] for b in books if b in idx]
    return ("%d 册 · %d 单元 · %d 课（%d 篇）· 点册名从第 1 课进，页顶有册桥与单元页"
            % (len(ds), sum(d["units"] for d in ds), sum(d["lessons"] for d in ds),
               sum(d["pieces"] for d in ds)))


def hs_chn_table(books, href_fn) -> str:
    """高中语文册表：与数学高中段同一套两列表（册 | 单元 · 课），落点也是该册第一课。"""
    idx = hs_chn_index()
    rows = []
    for b in books:
        d = idx.get(b)
        if not d or not d["first"]:
            continue
        nm = _NAMES.get(b, b)
        short = re.sub(r"（[^）]*）", "", nm.split(" ", 1)[1] if " " in nm else nm).strip()
        rows.append('<tr><th class="g">%s</th><td><a class="bk" href="hs/%s" title="%s">'
                    '<span class="bk-t">%s</span><span class="bk-m">'
                    '<span class="num">%d 单元 · %d 课</span><i class="tg">从 1.1 进</i>'
                    '</span></a></td></tr>'
                    % (hs_chn_short(d["label"]), d["first"], nm, short,
                       d["units"], d["lessons"]))
    return ('<table class="books hs"><thead><tr><th class="g">册</th><th>单元 · 课</th></tr></thead>'
            '<tbody>%s</tbody></table>' % "".join(rows))


def hs_en_index(book: str) -> dict | None:
    """高中英语一册的规模：单元 / 课时 / 教材原页（整页还原图 + 扉页）。

    与小学初中英语同一套 sections JSON，单元数取 toc（高中英语的 toc 就是 UNIT 1..5 + Welcome Unit），
    课时取 sections，原页数 = 节内整页 fig + openers。
    """
    f = SECTIONS / f"{book}.json"
    if not f.exists():
        return None
    d = read_json(f)
    secs = d.get("sections") or []
    n_img = (sum(1 for s in secs for bl in (s.get("blocks") or []) if bl.get("kind") == "fig")
             + len(d.get("openers") or []))
    return {"units": len(d.get("toc") or []), "lessons": len(secs), "imgs": n_img,
            "wu": any((s.get("no") or "").upper().startswith("W") for s in secs)}


def hs_en_segline(books) -> str:
    ds = [d for d in (hs_en_index(b) for b in books) if d]
    return ("%d 册 · %d 单元 · %d 课时 · %d 张教材原页（点册名进册桥）"
            % (len(books), sum(d["units"] for d in ds), sum(d["lessons"] for d in ds),
               sum(d["imgs"] for d in ds)))


def hs_en_table(books, href_fn) -> str:
    """高中英语册表：册 id 是 en-b1 / en-s1，排不进「年级 × 上/下册」，所以也用两列表。

    第一列写「必1 / 选1」（注册表 terms 里的 tag），第二列是这一册的规模，落点是册桥。
    """
    rows = []
    for b in books:
        d = hs_en_index(b)
        if not d:
            continue
        nm = _NAMES.get(b, b)
        short = nm.split(" ", 1)[1] if " " in nm else nm
        t = _REG.term_of(b) if _REG else None
        tag = (t or {}).get("tag") or short
        extra = '<i class="tg">含 Welcome Unit</i>' if d.get("wu") else ""
        rows.append('<tr><th class="g">%s</th><td><a class="bk" href="%s" title="%s">'
                    '<span class="bk-t">%s</span><span class="bk-m">'
                    '<span class="num">%d 单元 · %d 课时 · %d 原页</span>%s'
                    '</span></a></td></tr>'
                    % (tag, href_fn(b), nm, short, d["units"], d["lessons"], d["imgs"], extra))
    return ('<table class="books hs"><thead><tr><th class="g">册</th><th>单元 · 课时 · 原页</th>'
            '</tr></thead><tbody>%s</tbody></table>' % "".join(rows))


def book_table(books, href_fn, cell_fn=None) -> str:
    """年级行表（年级 × 上/下册）。`cell_fn` 给格内数字另有来源的册用——

    初中英语 5 册还没有 status 式 sections JSON，单元数得问 data/derived/en 的 units.json。
    册 id 的学期位还有 `c`（「全一册」，物理九年级是九上九下合订的一册）：这种册
    没有「下册」可排，一格横跨两列，写成「九年级 | 全册」（同 legacy_table 的口径）。
    """
    cell_fn = cell_fn or cell
    by: dict = {}
    other: list[str] = []
    for b in books:
        m = re.search(r"-g(\d)([abc])$", b)
        if not m:
            other.append(b)
            continue
        by.setdefault(int(m.group(1)), {})[m.group(2)] = b
    rows = []
    for g in sorted(by):
        d = by[g]
        if "c" in d:
            rows.append('<tr><th class="g">%s年级</th>%s</tr>'
                        % (GR_CN[g - 1], cell_fn(d["c"], href_fn).replace("<td>", '<td colspan="2">', 1)))
            continue
        cells = []
        for t in ("a", "b"):
            b = d.get(t)
            cells.append(cell_fn(b, href_fn) if b else '<td class="na"></td>')
        rows.append('<tr><th class="g">%s年级</th>%s</tr>' % (GR_CN[g - 1], "".join(cells)))
    for b in other:
        rows.append('<tr><th class="g">%s</th>%s</tr>'
                    % (short_book(b), cell_fn(b, href_fn).replace("<td>", '<td colspan="2">', 1)))
    return ('<table class="books"><thead><tr><th class="g">年级</th>'
            '<th>上册</th><th>下册</th></tr></thead><tbody>%s</tbody></table>' % "".join(rows))


def legacy_parts(book: str) -> list:
    """还没进节页体系的册里能数什么：各科计数器不同，只在这一处映射。

    物理章/节、化学单元/课题、生物单元/章/节、历史单元/课、初中英语单元/词，
    数据分别来自 knowledge_index.json、outline.json、units.json；缺数据就返回空，
    格子退化成只有册名，不编数字。
    """
    sub = book.split("-")[0]
    if sub == "hist":
        p = DERIVED / "hist" / book / "outline.json"
        st = (read_json(p).get("stats") if p.exists() else None) or {}
        return [(st.get("units", 0), "单元"), (st.get("lessons", 0), "课")]
    if sub == "en":
        p = DERIVED / "en" / book / "units.json"
        if not p.exists():
            return []
        us = read_json(p).get("units") or []
        return [(len(us), "单元"), (sum(u.get("n_words", 0) for u in us), "词")]
    p = DERIVED / sub / book / "knowledge_index.json"
    st = (read_json(p).get("stats") if p.exists() else None) or {}
    if sub == "phy":
        return [(st.get("units", 0), "章"), (st.get("sections", 0), "节")]
    if sub == "chem":
        return [(st.get("units", 0), "单元"), (st.get("sections", 0), "课题")]
    if sub == "bio":
        return [(st.get("units", 0), "单元"), (st.get("chapters", 0), "章"),
                (st.get("sections", 0), "节")]
    return []


def _legacy_meta(book: str) -> str:
    return " · ".join("%d %s" % p for p in legacy_parts(book) if p[0])


def legacy_segline(books) -> str:
    """旧册段头：册 · 这一科自己的计数器之和，并明写还是一册一页。"""
    parts = legacy_parts(books[0])
    tot = [0] * len(parts)
    for b in books:
        for i, (n, _) in enumerate(legacy_parts(b)):
            if i < len(tot):
                tot[i] += n
    txt = " · ".join("%d %s" % (tot[i], parts[i][1]) for i in range(len(parts)))
    return ("%d 册 · %s · 还是一册一页（点册名进整册）" % (len(books), txt)) if txt \
        else "%d 册 · 还是一册一页（点册名进整册）" % len(books)


def legacy_cell(book: str, href_fn) -> str:
    """旧册格：册名 + 这一册的数，落点是该册整册页。"""
    nm = _NAMES.get(book, book)
    short = nm.split(" ", 1)[1] if " " in nm else nm
    return ('<td><a class="bk" href="%s" title="%s">'
            '<span class="bk-t">%s</span>'
            '<span class="bk-m"><span class="num">%s</span></span></a></td>'
            % (href_fn(book), nm, short, _legacy_meta(book)))


def legacy_table(books, href_fn) -> str:
    """旧册表：有上下册的排「年级 × 上/下册」，含全一册的排「册 | 内容」。

    物理九年级是合订的「九全」，塞进上册列会被读成「还有下册」，所以这种册走两列表。
    """
    if all(re.search(r"-g\d[ab]$", b) for b in books):
        return book_table(books, href_fn, legacy_cell)
    rows = []
    for b in books:
        nm = _NAMES.get(b, b)
        rows.append('<tr><th class="g">%s</th><td><a class="bk" href="%s" title="%s">'
                    '<span class="bk-t">%s</span><span class="bk-m">'
                    '<span class="num">%s</span></span></a></td></tr>'
                    % (short_book(b), href_fn(b), nm,
                       nm.split(" ", 1)[1] if " " in nm else nm, _legacy_meta(b)))
    return ('<table class="books hs"><thead><tr><th class="g">册</th><th>内容</th></tr></thead>'
            '<tbody>%s</tbody></table>' % "".join(rows))


def short_book(book: str) -> str:
    """math-g5a → 五上；册表与器材条上的短名只有这一处派生规则。"""
    m = re.search(r"-g(\d)([abc])$", book)
    if not m:
        return book
    # c 是「全一册」（物理九年级合订），短名照样只两个字
    return GR_CN[int(m.group(1)) - 1] + {"a": "上", "b": "下", "c": "全"}[m.group(2)]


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


SEG_NAME = {"prim": "小学", "jr": "初中", "hs": "高中"}


def _stage_of(book: str, book_href) -> str:
    """册页实际落在哪个学段目录：prim / jr；还留在旧册页的返回空串。"""
    h = book_href(book)
    for st in ("prim", "jr"):
        if h.startswith(st + "/"):
            return st
    # 高中数学、高中语文都已在节页族里（一课一节一页），只是目录是 hs/ 下扁平一套、还没有册页，
    # 所以按册 id 前缀认这两科（语文原话是「并到语文的页签」，见 D-558）。
    if book.startswith(("math-a-", "chn-a-")):
        return "hs"
    # 高中英语（人教 2019 版，en-b1 起）：册页落在 hs/en/<book>/，与上面两科同一套节页族，
    # 只是册 id 是 b1（必修一）/ s1（选必一），解析不出 -g<年级><学期>，所以同样按前缀认。
    if book.startswith(("en-b", "en-s")):
        return "hs"
    return ""


def new_segments(subj: str, book_href) -> list[tuple[str, list[str]]]:
    """该科已经进节页族（一课一节一页）的段：[(段名, 册…)]，小学在前、初中在后。

    判据是册页实际落在 `prim/` 还是 `jr/`，所以哪一段迁完，它自己从「一行旧段」
    变成册表，模板一个字都不用改（D-536 的口径，D-547 起把初中并进来）。
    英语有两套小学书，都进节页族了，所以小学段拆成两支：「小学·人教」在前、「小学·湘少」在后
    （用户口径：人教是主用版本，先出现）；两支各排各的册表；初中 5 册也已进 jr/en，排在第三段。
    借册（`-hn`）是为补人教缺页单开的，不进册数口径，这里不列。
    """
    cand = ([b for b in _NAMES if b.startswith(("en-g", "en-rm-", "en-b", "en-s"))]
            if subj == "en"
            else [b for b in _NAMES if b.startswith(subj + "-")])
    got: dict[str, list[str]] = {}
    xs: list[str] = []          # 英语小学·湘少
    rm: list[str] = []          # 英语小学·人教
    for b in cand:
        if b.endswith("-hn"):
            continue
        st = _stage_of(b, book_href)
        if st not in SEG_NAME:
            continue
        if subj == "en" and st == "prim":
            (rm if b.startswith("en-rm-") else xs).append(b)
            continue
        got.setdefault(st, []).append(b)
    out = []
    if rm:
        out.append(("小学·人教", rm))
    if xs:
        out.append(("小学·湘少", xs))
    for st in ("prim", "jr", "hs"):
        if got.get(st):
            out.append((SEG_NAME[st], got[st]))
    return out


def _book_tabs(book_href, subj_block, cards) -> tuple[str, list, list]:
    """03 课本：一科一个页签，panel 里先排小学册表，再排还没换新版的学段（一行一段）。

    页签不再筛科目：只要注册表里这一科有册，就有一个页签——物理、化学、生物、历史
    整科都还是旧版，也照样进页签，panel 里就一行「初中 3 册 · … · 进书架」。
    段是按 `book_href` 判的，所以哪一段迁完，它自己从「一行旧段」变成「册表」，不用改模板。
    返回 (html, 每科信息, 小学段的科目名, 初中段的科目名)。
    """
    groups = []
    for subj, label in TAB_ORDER:
        segs = new_segments(subj, book_href)
        # 旧册 = 这一科注册表卡里的册 减去 已进节页族的册。不写名单，也不写「旧版里有什么」：
        # 段头那串数字从各册派生数据现算（legacy_segline）。
        covered = {b for _, bs in segs for b in bs}
        olds = []
        for key, c in cards.items():
            if key.split("-")[0] != subj:
                continue
            left = [b for b in (c.get("books") or []) if b not in covered]
            if left:
                olds.append((STAGE_CN.get(c.get("stage"), ""), left))
        if not segs and not olds:
            continue
        groups.append({"subj": subj, "label": label, "segs": segs, "olds": olds,
                       "n": sum(len(b) for _, b in segs) + sum(len(bs) for _, bs in olds)})

    btns, panels = [], []
    prim_names, jr_names, hs_names = [], [], []
    for i, g in enumerate(groups):
        tail_notes = None
        on = i == 0
        subj = g["subj"]
        btns.append('<button type="button" role="tab" id="tb-%s" aria-controls="pn-%s" '
                    'aria-selected="%s" data-subj="%s" tabindex="%d">%s<em>%d 册</em></button>'
                    % (subj, subj, "true" if on else "false", subj, 0 if on else -1,
                       g["label"], g["n"]))
        part = ['<p class="psub">%s</p>' % _psub(g)]
        segs = g["segs"]
        if segs:
            allb = [b for nm, bs in segs if nm != "高中" for b in bs]
            # 一段就够（语文、英语现在还只有小学）时，段头照样写，说明直接跟在这一段后面；
            # 两段（数学：小学 12 册 + 初中 6 册）时，段头各带各的数字，说明只在该科末尾出一次。
            for nm, bs in segs:
                if nm == "高中" and subj == "en":
                    # 高中英语有 sections JSON（单元/课时/原页都能现算），但册 id 是 en-b1/en-s1，
                    # 排不进 book_table 的「年级 × 上/下册」，所以单出一张两列表（册 | 单元·课时·原页）。
                    part.append('<h4 class="seg"><b>%s</b><span>%s</span></h4>'
                                % (nm, hs_en_segline(bs)))
                    part.append(hs_en_table(bs, book_href))
                    hs_names.append(nm + g["label"])
                    if len(segs) == 1:
                        part.append(subj_block(subj, bs, True, nm)[1])
                    continue
                if nm == "高中":
                    # 高中两科都没有 sections JSON（所以不进 subj_block 的单元/课时统计）：
                    # 数学扫磁盘上的节页数章/节，语文读 data/hs/chinese 的册 JSON；
                    # 两边都出两列表，落点都是该册第一节 / 第一课。
                    if subj == "chn":
                        part.append('<h4 class="seg"><b>%s</b><span>%s</span></h4>'
                                    % (nm, hs_chn_segline(bs)))
                        part.append(hs_chn_table(bs, book_href))
                    else:
                        part.append('<h4 class="seg"><b>%s</b><span>%s</span></h4>'
                                    % (nm, hs_segline(bs)))
                        part.append(hs_book_table(bs, book_href))
                        # 首页原本只有册与节数：两处可动示意图、整册章节目录页都没有入口（D-621）。
                        i3d = hs_i3d_links()
                        if i3d:
                            lk = "、".join('<a href="%s" style="color:#0b63b6">%s %s</a>'
                                          % (hs_page_href(fn), num, n2) for fn, num, n2 in i3d)
                            part.append(
                                '<p style="margin:10px 0 0;font-size:12.5px;line-height:1.9;'
                                'color:#6a6a72">可动示意图 %d 处（拖滑杆看变化）：%s。'
                                '整册章节目录见 <a href="hs/math/index.html" style="color:#0b63b6">'
                                '高中数学册目录</a>；其余插图已按判类矢量化——结构图与数据图是 '
                                'SVG，照片、写实渲染与软件界面截图留 WebP。</p>'
                                % (len(i3d), lk))
                    hs_names.append(nm + g["label"])
                    continue
                s_txt, notes = subj_block(subj, bs, len(segs) == 1, nm)
                part.append('<h4 class="seg"><b>%s</b><span>%s</span></h4>' % (nm, s_txt))
                part.append(book_table(bs, book_href))
                # 段名带版本（小学·湘少 / 小学·人教）只为把两套书分开，报到页头和标题时
                # 只说学段与科目：两段都归「小学英语」，同一串名字只留一个。
                nm1 = nm.split(chr(0xB7))[0] + g["label"]      # 小学·湘少 → 小学
                (prim_names if nm.startswith("小学") else jr_names).append(nm1)
                if len(segs) == 1:
                    part.append(notes)
            if len(segs) > 1:
                # 一段以上的科目，说明最后统一出一次；先攒着，等初中段排完再落到 panel 末尾，
                # 否则「初中 5 册还是一册一页…」这句会压在初中册表前面，读者还没看到表就被打断。
                tail_notes = subj_block(subj, allb, True, "")[1]
        # 还没换成一课一节一页的学段，一样按册排成表（D-599）：段头写明「还是一册一页」，
        # 册格给这一册自己的计数，点册名进那一册的整册页。不再有「进书架」这种二段入口。
        for stage, bs in g["olds"]:
            part.append('<h4 class="seg"><b>%s</b><span>%s</span></h4>'
                        % (stage, legacy_segline(bs)))
            part.append(legacy_table(bs, book_href))
        if tail_notes:
            part.append(tail_notes)
        panels.append('<div class="panel" role="tabpanel" id="pn-%s" aria-labelledby="tb-%s"%s>%s</div>'
                      % (subj, subj, "" if on else " hidden", "".join(part)))
    # 深链锚点放在页签条**前面**，不放 panel 里：`#books-chn` 这种地址是给「直接落到这一科」用的，
    # 落在页签行上，页签条仍在视口里（放 panel 里会被滚出视口，只剩册表，看不出还能切科）。
    # 一个科一个空锚、都同处一行，不占位；`data/subjects.json` 的卡片与 check_subjects 都查这个 id。
    anchors = "".join('<a id="books-%s"></a>' % g["subj"] for g in groups)
    html = ('%s<div class="tabs" role="tablist" aria-label="按科目看册表">%s</div>%s'
            % (anchors, "".join(btns), "".join(panels)))
    return html, groups, prim_names, jr_names, hs_names


def _psub(g) -> str:
    """页签第一行先交代这一科的全貌：多少册、哪一学段已换成节页、哪一段还是一册一页。"""
    label, n = g["label"], g["n"]
    segs = g["segs"]
    new_txt = "、".join("%s %d 册" % (nm, len(bs)) for nm, bs in segs)
    old_txt = "、".join("%s %d 册" % (st, len(bs)) for st, bs in g["olds"])
    if segs and g["olds"]:
        return ("%s共 %d 册：%s已换成一课一节一页；%s还没换，册表一样在下面，点册名进整册"
                % (label, n, new_txt, old_txt))
    if segs:
        return "%s共 %d 册，全部已换成一课一节一页" % (label, n)
    return "%s还没换成一课一节一页，%d 册按册列在下面，点册名进整册" % (label, n)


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
    # 有互动课件的册：说明里按册名列，不再写死「三年级下册、五年级下册」（D-600 前的文案已过时）
    w_books = [b for b in math_books if widget_n(b)]
    sheets = m_l + c_l
    mp = _map_numbers()

    n_subj_v, n_books_v = REG.n_subj(), REG.n_books()
    search_n = len(REG.search_books())

    def subj_block(subj, books, whole=True, seg=""):
        """一科一段：上面一行小字（多少册 / 单元 / 课时），下面是表和说明。

        whole=False 是「这一科按学段分段」时的某一段；`seg` 是段名（小学 / 初中）。
        内容拓展「每册 N 讲」、会认会写 2904/2405 都是小学那 12 册的口径，
        只写在小学段上；初中段只报这一段自己的册 / 单元 / 课时。
        """
        u, x, l, a = subject_totals(books)
        n = len(books)
        if subj == "math":
            sub = "%d 册 · %d 单元" % (n, u)
            if x:
                sub += "（另 %d 个不编号的专题）" % x
            sub += " · %d 课时" % l
            if a and seg.startswith("小学"):
                sub += " · " + a_txt
            notes = ('<ul class="notes">'
                     '<li><b>单元按教材编号</b>；教材里不编号的活动课（生活中的负数、体育中的数学、'
                     '水是生命之源）单独记「专题」。</li>'
                     '<li><b>内容拓展</b>是每册一份 A4 练习纸（随堂笔记 + 练习 + 答案），'
                     '节页上的金卡直接跳到对应那一讲。</li>'
                     '<li><b>互动课件</b>做了 %d 个，在小学 %s；其余节的蓝卡位置留着，'
                     '没内容就不显示。</li>'
                     '</ul>' % (n_widget, "、".join(short_book(b) for b in w_books)))
        elif subj == "chn":
            sub = "%d 册 · %d 单元" % (n, u)
            if x:
                sub += "（另 %d 个专题）" % x
            sub += " · %d 课时" % l
            if seg.startswith("小学"):
                sub += (" · <b>%d</b>会认字 · <b>%d</b>会写字（%d 册按字去重）"
                        % (cc["read"], cc["write"], n))
            # 「内容拓展」只有初中六册有（小学语文的 addl 讲义是另一套，别混着报）
            cj = chn_jr_addl()
            addl_li = ('<li><b>内容拓展</b>初中 %d 册每册一份 A4 练习纸（%d 讲 / %d 题，'
                       '每讲 6 道写一写 + 4 道选一选，附答案与理由）：册桥、单元页都有入口，'
                       '节页正文末尾的靛青组卡直跳本课那一讲。</li>' % cj) if cj else ''
            notes = ('<ul class="notes">'
                     '<li><b>课时按教材篇目算</b>：一篇课文、一次习作、一个语文园地，各算一课。</li>'
                     '<li><b>会认 / 会写</b>是 %d 册按字去重后的合计数，单册字数在节页生字表和字词索引里。</li>'
                     '<li>按字查课文：<a class="lk" href="prim/chn/chars.html">字词索引</a>（一字一条，回链到那一课）；'
                     '按能力点查：<a class="lk" href="prim/chn/skills.html">语文能力点</a>'
                     '（语法与标点 %d 条 + 字形与词语 %d 条，来自课外专项讲义，每条带出处）。</li>'
                     % (n, chn_skill_n("Grammar & Punctuation"), chn_skill_n("Spelling & Word Study"))
                     + addl_li
                     + '</ul>')
        elif subj == "en":
            sub = "%d 册 · %d 单元 · %d 课时" % (n, u, l)
            if seg == "高中":
                notes = ('<ul class="notes">'
                         '<li>人教 2019 版高中 7 册全部落页：<b>必修第一～三册 + 选择性必修一～四</b>'
                         '（必修第一册另含 Welcome Unit）。'
                         '一单元一页、一单元五课时，按教材板块切——必修是听与说 / 读与思 / 语法与听说 / 读与写 / '
                         '评价·项目·视频；选择性必修把中间两块换成读与思 / 语言学习 / 听与说 / 读与写 / 评价·项目·视频。</li>'
                         '<li><b>单元页</b>收的是扉页那一套：格言、In this unit, you will 的目标、'
                         'Questions 与书末词表；教材原页逐页整页还原，图下注印刷页码。</li>'
                         '<li>这些册<b>没有配套音频素材</b>（初中 5 册那套音轨高中没有），页面上不出播放条。</li>'
                         '</ul>')
            else:
                # 一段以上的科目，这段说明落到 panel 末尾、只出一次，所以要把本科各学段都交代到
                notes = ('<ul class="notes">'
                         '<li>小学两套与初中 5 册都切成课时页：湘少一页一节，人教小学按课时切，'
                         '初中一单元两课时（Section A / B）。</li>'
                         '<li>初中 5 册（七上–九上，这套没有九下）的扉页有 BIG Question、单元目标（In this unit, you will）'
                         '和 Look and share，课文分 Section A / B；每册另带配套音频，贴在教材图右下角播放。</li>'
                         '<li>高中 7 册全部落页：<b>必修第一～三册 + 选择性必修一～四</b>'
                         '（人教 2019 版，必修第一册另含 Welcome Unit）——一单元五课时，按教材板块切，'
                         '必修是听与说 / 读与思 / 语法与听说 / 读与写 / 评价·项目·视频，'
                         '选择性必修换成读与思 / 语言学习 / 听与说 / 读与写 / 评价·项目·视频；'
                         '单元页收的是扉页格言、In this unit, you will 与书末词表，这些册没有音频素材。</li>'
                         '<li>1–2 年级还没有课文：<a class="lk" href="en/prep.html">每天 20 分钟怎么起步</a>'
                         '（给一二年级家长的起步指南）。</li>'
                         '</ul>')
        else:
            # 历史整册连续课号，教材单位是「课」（「134 课时」读着像课时安排表，不是教材目录）；
            # 生物三层（单元→章→节），教材单位是「节」，且条目里含项目/单元小结，只数节
            uw = "课" if subj == "hist" else ("节" if subj == "bio" else "课时")
            sub = "%d 册 · %d 单元 · %d %s" % (n, u, l, uw)
            notes = ('<ul class="notes">'
                     '<li>册表跟着数据走：单元、%s、专题数都从 <code>data/sections</code> 现读。</li>'
                     '</ul>' % uw)
        return sub, notes

    cards = {c["key"]: c for c in REG.cards()}
    book_tabs, tab_groups, prim_names, jr_names, hs_names = _book_tabs(
        book_href, subj_block, cards)
    # 小学英语两套书（湘少 8 册 + 人教 8 册）的节页数都要算进「节课页」，
    # 但册数已经由页签算了，所以这里只补节数，不再加册数，免得重复。
    rm_sections = 0
    for b in _NAMES:
        if not (b.startswith(("en-g", "en-rm-")) and book_href(b).startswith("prim/")):
            continue
        f = ROOT / "data" / "derived" / "en" / b / "section_links.json"
        if f.exists():
            units = json.loads(f.read_text(encoding="utf-8")).get("units") or {}
            rm_sections += sum(len(u.get("sections") or []) for u in units.values())
    new_books = sum(len(bs) for g in tab_groups for _, bs in g["segs"])
    # 初中数学的节页也进「节课页」这一格：原来只数小学三科，初中迁完后不数就少一百多节
    for g in tab_groups:
        for nm, bs in g["segs"]:
            if nm == "初中":
                sheets += sum(sec_counts(b)[2] for b in bs)
            elif nm == "高中":
                if g["subj"] == "chn":
                    # 语文按「课」计（与小学/初中的课时口径一致，不含活动/整本书/诵读页）
                    ci = hs_chn_index()
                    sheets += sum(ci[b]["lessons"] for b in bs if b in ci)
                elif g["subj"] == "en":
                    # 英语高中册有 sections JSON：课时数直接从那儿数，和小学初中同一把尺
                    sheets += sum(sec_counts(b)[2] for b in bs)
                else:
                    # 数学一套课一节一页：每个节页都是一个 HTML（含章小结页），直接数磁盘
                    hi = hs_math_index()
                    sheets += sum(len(hi[HS_MATH[b]]["secs"]) + hi[HS_MATH[b]]["sum"]
                                  for b in bs if HS_MATH.get(b) in hi)
    # 还没换新版的册数 = 注册表总册数 − 已经进节页族的册；不另写一份名单
    n_old = n_books_v - new_books
    # 已经换了新版的科目（页签里有册表的那些），扉页、顶栏、标题都按这几个名字走
    tab_names = "、".join(dict.fromkeys(prim_names + jr_names + hs_names))
    # 还剩旧版时提一句「其余照旧」；全站都换完了这句自然消失，页面不用再改
    old_line = "其余学段仍是一册一页，入口在同一科的页签里往下翻。" if n_old else ""
    stat3_label = "册已换新版" if n_old else "册（新版）"
    books_sub = ("一科一个页签：先排已换成一课一节一页的学段，还没换的学段排在下面、一样按册列出"
                 if n_old else "一科一个页签，七个科目的册都在这里，全部已换成一课一节一页")
    if rm_sections:
        sheets += rm_sections

    # 器材清单只在 build_math_web.py 维护一份（math_instruments），这里借来出 05 卡底部那一行
    from build_math_web import math_instruments
    insts = math_instruments()
    inst_chips = "".join(
        '<li><a href="%s" title="%s · %s · 教材第 %s 页">%s · %s<i>p%s</i></a></li>'
        % (book_href(t["book"]), _NAMES.get(t["book"], t["book"]), t["unit_name"], t["page"],
           short_book(t["book"]), t["name"], t["page"])
        for t in insts)
    inst_block = ('<div class="inst"><p class="inst-h"><b>能动手 %d 处</b>'
                  '<span>旋转、转盘、摆一摆、拼一拼、卷一卷、切拼、倒三次，都挂在对应单元的'
                  '「能动手」页签上；点名字进那一册</span></p>'
                  '<ul class="inst-l">%s</ul></div>'
                  % (len(insts), inst_chips))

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
  <div class="right">{tab_names} <b>{new_books}</b> 册<span class="wide-only">　·　双击打开，不联网</span></div>
</div></header>

<div class="hero"><div class="in">
  <div class="hero-top">
  <h1>课本<span>指南</span></h1>
  <p class="kick"><span class="nw">一册一页总览</span>　·　<span class="nw">一单元一页</span>　·　<span class="nw">一课一节一页</span></p>
  <div class="stats-row">
    <div class="stats">
      <div class="stat"><b>{n_subj_v}</b><span>科目</span></div>
      <div class="stat"><b>{n_books_v}</b><span>册</span></div>
      <div class="stat"><b>{new_books}</b><span>{stat3_label}</span></div>
      <div class="stat"><b>{sheets}</b><span>节课页</span></div>
    </div>
    <p class="hero-act"><a href="map3d-pair.html">看星图 · 人教版 × 海外版 →</a></p>
  </div>
  </div>
  <p class="lead">{tab_names}共 {new_books} 册，一节课一页：<b>册总览 → 单元页 → 一课一节一页</b>。
     教材原页、<span class="nw">栏目框</span>、例题与练习都落在各自那一页上，地址从一册细到一节，
     一节课能单独发给学生、单独印一张 A4。<br>
     {old_line}这一页说清这套页面怎么排、从哪儿点进去。</p>
</div></div>

<main class="layout">
<nav class="toc" id="toc">
  <p class="toc-h">本页</p>
  <a href="#books"><span class="n">01</span>课本（{n_subj_v} 科页签）</a>
  <a href="#anatomy"><span class="n">02</span>一页里有什么</a>
  <a href="#maps"><span class="n">03</span>看体系（星图）</a>
  <a href="#tools"><span class="n">04</span>工具</a>
</nav>

<div class="col">
  <section class="card" id="books">
    <h2><span class="no">01</span>课本</h2>
    <p class="sub">{books_sub}</p>
    {book_tabs}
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

  <section class="card" id="maps">
    <h2><span class="no">03</span>看体系</h2>
    <p class="sub">不是书架：星图是总图，六张概念图是每个盘的正面视角；纵轴都是册次，横轴各是各的</p>
    <a class="star" href="map3d-pair.html">
      <span>{STAR_SVG}</span>
      <span class="star-tx">
        <b>教育星图 · 星系群<span>人教版 × 海外版</span></b>
        <em>两套课程的时间轴并排：星点＝知识点，按学科域着色、按起始年龄排成星环。
          点盘进入学科，点星回查教材页码；海外那朵盘换的是 Marble 的来源。</em>
        <i class="star-go">进入星图 ↗</i>
      </span>
    </a>
    <h4 class="maps-h">六张分科概念图</h4>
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
    <p>对照层（不是书架，也不是教材）：<a class="lk" href="marble.html">Marble 覆盖条</a>、
       <a class="lk" href="marble-hs.html">海外课程 Grade 9–12</a>——
       星图上那朵海外盘的数据侧明细，两者互为校验。</p>
  </section>

  <section class="card" id="tools">
    <h2><span class="no">04</span>工具</h2>
    <p class="sub">不按册走、随手能用的几样</p>
    <div class="tools">
      <a class="tool" href="today.html"><b>今天练 10 道</b>
        <span>随机十道口算 / 选择，本地记成绩，不用登录。</span></a>
      <a class="tool" href="search.html"><b>搜一搜 {search_n} 册</b>
        <span>按字、词、句子找课文，从搜到的位置点回原页。</span></a>
      <a class="tool" href="prim/chn/chars.html"><b>字词索引</b>
        <span>小学语文一字一条，按字或拼音查册课。</span></a>
      <a class="tool" href="prim/chn/skills.html"><b>语文能力点</b>
        <span>语法与标点 {chn_skill_n("Grammar & Punctuation")} 条 · 字形与词语 {chn_skill_n("Spelling & Word Study")} 条，按册查，每条带讲义出处（D-705）。</span></a>
      <a class="tool" href="curriculum-std.html"><b>课标对照</b>
        <span>义务教育数学课程标准 2022 的内容要求条目。</span></a>
      <a class="tool" href="process.html"><b>过程能力层</b>
        <span>教材天天在练的动作：观察、操作、说理、记录。</span></a>
      <div class="tool static"><b>错题本</b>
        <span>在每个节页与这一页右上角，同一台机器的所有页面共用一份。</span></div>
    </div>
    {inst_block}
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
