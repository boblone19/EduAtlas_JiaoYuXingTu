# -*- coding: utf-8 -*-
"""教材节页通用渲染器：把 data/sections/<book>.json 的块列表渲染成一节一页的教材页。

用法
    python scripts/section_page.py math-g3a          # 出该册已写好的全部节
    python scripts/section_page.py math-g3a 3.1      # 只出一节

分层（这是整套模板的核心，改动前先读 docs/section-page-template.md）
    内容层  data/sections/<book>.json   只写「书上印了什么」：段落、栏目、例题、图、页码。
                                        不含任何类名、色号、字号。
    页面层  本文件                      块 → 骨架；只认语义件（段落/栏目/例题/图），不认学科。
    样式层  web/templates/section_page.css（通用壳）+ <学科>_section.css（学科补丁）
    接入新学科 = 选一个 patch + 定栏目标签名，内容层与渲染器都不用动。
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "web/templates"
SHELL = "section_page.css"

# 学科 → 补丁层。补丁层只写"本科教材跟别科不一样"的那几条，色号不许写在补丁里。
PATCHES = {
    "math.prim": "prim_section.css",     # 小学数学
    "math.jhs": "prim_section.css",      # 初中数学（课本规格与小学同档，沿用）
    "math.hs": "hs_section.css",         # 高中数学（现有 45 节页的基准外观）
    "chn.prim": "prim_section.css",      # 小学语文（整页还原，与小学数学同档）
    "chn.jhs": "prim_section.css",       # 初中语文（同上）
    "chn.hs": "chn_hs_section.css",      # 高中语文（待拆成补丁层，见文档"未完成"）
    "en.prim": "prim_section.css",      # 小学英语（人教·精通，整页还原 + 台词稿；课本规格同小学档）
    "en.hs": "prim_section.css",        # 高中英语（人教版 2019，整页还原；与小学/初中英语同一档）
    "chem.jhs": "prim_section.css",     # 初中化学（2026-12-28 起，整页还原；课本规格同初中数学）
    "phy.jhs": "prim_section.css",      # 初中物理（同上，2026-12-28 起）
    "hist.jhs": "prim_section.css",     # 初中历史（同上，2026-12-28 起；教材单位是「课」）
    "bio.jhs": "prim_section.css",      # 初中生物（同上，2026-12-28 起；三层 单元→章→节）
}


def subj_seg(book: dict) -> str:
    """subject_stage（math.prim / chn.jhs / en.hs）→ 落盘分段 prim|jr|hs。"""
    st = book.get("subject_stage", "")
    if st.endswith(".jhs"):
        return "jr"
    if st.endswith(".hs"):
        return "hs"
    return "prim"


def subj_name(book: dict) -> str:
    """subject_stage → 学科目录名（math / chn / en / …）。"""
    return (book.get("subject_stage") or "math.prim").split(".")[0]


def derived_dir(book: dict) -> Path:
    """派生数据目录：data/derived/<学科>/<册>。学科、学段都不写死。"""
    return ROOT / "data" / "derived" / subj_name(book) / book["book_id"]


def css_for(patch: str) -> str:
    """通用壳 + 左栏目录 + 学科补丁。顺序不可颠倒：壳定 tokens 与通用件，补丁只做覆盖。
    左栏（section_toc.css）单独一份：单元页 prim/<uid>.html 也注入同一份，两处左栏不会跳。"""
    return "\n".join((TPL / p).read_text(encoding="utf-8")
                     for p in (SHELL, "section_toc.css", patch))


def e(s: str) -> str:
    return html.escape(s or "", quote=False)


# ── 语义件 ──────────────────────────────────────────────────────────────────
def p_(d):        return f'<p>{d["html"]}</p>'
def sub(d):       return f'<p class="sub">{d["html"]}</p>'
def h2(d):        return f'<h2 class="sub"><span class="num">{e(d["num"])}</span>{e(d["text"])}</h2>'
def sg(d):        return f'<p class="side">{d["html"]}</p>'


def box(d):
    return f'<div class="box {d["box"]}"><div class="tag">{e(d["tag"])}</div>\n{d["html"]}\n</div>'


def concl(d):     return f'<div class="concl">{d["text"]}</div>'


def example(d):
    return (f'<div class="example"><p><span class="no">{e(d["no"])}</span>'
            f'<span class="stem">{d["stem"]}</span></p></div>')


def hint(d):      return f'<p class="hint">{d["html"]}</p>'
def sol(d):       return f'<p class="sol">{d["html"]}</p>'


_IMG = {"dir": None}


def _img(src: str) -> str:
    """页图取哪个文件：同目录有 `.webp`（`scripts/webp_pages.py` 转的）就用它。

    数据层 `data/sections/<book>.json` 里记的永远是 `.png`（原始产物名，可从 PDF 重出），
    换格式是展示层的事——这样「转了一半」「没转的册」「刚重出图还没转」三种状态能同时成立。
    """
    if not src.endswith(".png") or _IMG["dir"] is None:
        return src
    return src[:-4] + ".webp" if (Path(_IMG["dir"]) / src).with_suffix(".webp").exists() else src


_IMG_SRC_RE = re.compile(r'(<img\b[^>]*?\bsrc=["\'])([^"\']+?\.png)(["\'])', re.IGNORECASE)


def _img_html(html: str) -> str:
    """富文本字段（box/p/note/raw 等手写 HTML 串）里的 <img src=.png> 也走 _img()。

    结构化 fig 块在 fig() 里已替换；但 data/sections 里有些图直接写在
    kind=box 的 html 字符串中，渲染时原样输出，需要在块渲染出口统一补一次。
    没有同名 .webp 时 _img() 原样返回，故对未转换/阈值跳过的图零影响。
    """
    if not html or ".png" not in html:
        return html
    return _IMG_SRC_RE.sub(lambda m: m.group(1) + _img(m.group(2)) + m.group(3), html)


_IMG_TAG_RE2 = re.compile(r"<img\b([^>]*?)>")


def img_attrs(html: str, base_dir) -> str:
    """给页面里的 <img> 补 width/height 与非首图的 loading="lazy"。

    课时页常是 2–4 张整页教材图，解码前没有尺寸，滚动时版面会跳一截；
    把实际文件尺寸写进属性、第二张起加 lazy，首屏只求第一张。
    读不到文件（外链、图缺失、非位图）就只加 loading，不猜尺寸；幂等，重复跑不改第二次。
    """
    base = Path(base_dir)
    seen = {"n": 0}

    def rep(m):
        attrs = m.group(1)
        if "loading=" in attrs:
            return m.group(0)
        seen["n"] += 1
        add = []
        if "width=" not in attrs:
            src = re.search(r'\bsrc="([^"]+)"', attrs)
            if src:
                p = base / src.group(1)
                try:
                    from PIL import Image
                    with Image.open(p) as im:
                        w, h = im.size
                    add.append('width="%d" height="%d"' % (w, h))
                except Exception:
                    pass
        if seen["n"] > 1:
            add.append('loading="lazy"')
        if not add:
            return m.group(0)
        return "<img" + attrs.rstrip() + " " + " ".join(add) + ">"

    return _IMG_TAG_RE2.sub(rep, html)


def fig(d):
    """插图。width 三选一，按优先级：wpt（教材原宽，pt）> w（宽度档 70/80/86/92/98）> 不设（满栏）。

    wpt 是给「按原书比例还原」用的：教材正文栏宽 420pt（人教版小学 522pt 页、左右各留 50pt 边），
    所以 380pt 的整栏插图就是 90%。这样插图大小跟着教材走，不必每张去挑宽度档。

    语文册另有「文本层」：整页图是像素，文字检索不到；`_TL` 里有这一页时在图上面叠一层
    透明可选的文字（见 `text_layer`），视觉不变，选中、Ctrl+F、读屏都能拿到原文字。
    """
    if d.get("wpt"):
        style = f' style="width:{max(18, min(100, round(d["wpt"] / 4.2)))}%"'
        cls = "fig"
    else:
        style = ""
        cls = "fig w%d" % d["w"] if d.get("w") else "fig"
    if d.get("card"):
        cls += " card"
    src = _img(d["src"])
    tl = text_layer(d.get("alt", ""))
    if tl:
        cls += " has-tl"
        cap = f"\n<p class=\"figcap\">{d['cap']}</p>" if d.get("cap") else ""
        return (f'<figure class="{cls}"><img src="{src}" alt="{e(d.get("alt", ""))}"{style}>'
                f'{tl}</figure>{cap}')
    cap = f'\n<p class="figcap">{d["cap"]}</p>' if d.get("cap") else ""
    return (f'<figure class="{cls}"><img src="{src}" alt="{e(d.get("alt", ""))}"{style}>'
            f'</figure>{cap}')


def figrow(d):
    cells = "".join(f'<figure><img src="{_img(s)}" alt=""></figure>' for s in d["srcs"])
    sub_ = ""
    if d.get("caps"):
        sub_ = '<p class="subrow">' + "".join(f"<span>{c}</span>" for c in d["caps"]) + "</p>"
    return f'<div class="figrow">{cells}</div>{sub_}'


def _safe_internal_src(src: str, what: str) -> str:
    """入口卡 src 只允许站内相对路径：拒绝协议外链、协议相对 URL、根路径与反斜杠绝对路径。"""
    src = (src or "").strip()
    if (not src or re.match(r"^[a-z][a-z0-9+.-]*:", src, re.I)
            or src.startswith(("//", "/", "\\"))):
        raise SystemExit(f"{what} 的 src 必须是站内相对路径：{src!r}")
    return src


def interactive(d):
    """互动课件入口卡：课件是同册 interactive/ 目录下的自包含 HTML，新标签打开。

    内容层只给站内相对 src 与文案；src 拒绝协议外链/根路径，避免把远程页面或
    绝对路径塞进教材站。课件自身离线可用，不依赖这里的任何脚本。
    """
    src = _safe_internal_src(d.get("src"), "interactive")
    title = e(d.get("title", "互动课件"))
    desc = d.get("desc", "")
    cta = e(d.get("cta", "打开互动课件"))
    desc_html = f'<span class="wc-desc">{e(desc)}</span>' if desc else ""
    icon = ('<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<polygon points="12 2 22 8.5 12 15 2 8.5 12 2"/>'
            '<polyline points="2 15.5 12 22 22 15.5"/></svg>')
    return (
        '<a class="widget-card js-iv-card" href="' + html.escape(src, quote=True) + '" '
        'target="_blank" rel="noopener">'
        f'<span class="wc-ico">{icon}</span>'
        f'<span class="wc-main"><span class="wc-title">{title}</span>{desc_html}</span>'
        f'<span class="wc-cta">{cta}<span aria-hidden="true">↗</span></span></a>'
    )


# 互动课件「页内分屏抽屉」：只注入到含 interactive 卡的节页（build() 按 js-iv-card 判定）。
# 无 JS 时蓝卡仍是 target=_blank 新标签，这段不影响兜底；240 个课件本身零改动。
IV_BLOCK = r"""
<style>
/* ===== 互动课件页内抽屉（宽屏右侧分屏 / 窄屏全屏） ===== */
:root{--iv-w:46vw}
#ivDock{position:fixed;inset:0;z-index:100;visibility:hidden;pointer-events:none;
  transition:visibility 0s linear .24s}
#ivDock.on{visibility:visible;transition:visibility 0s}
/* 容器铺满视口但不拦事件：只有面板与窄屏遮罩接收指针，桌面分屏时左半课本仍可点/可滚 */
#ivDock.on .iv-panel,#ivDock.on .iv-scrim{pointer-events:auto}
.iv-scrim{position:absolute;inset:0;background:rgba(12,16,24,.46);opacity:0;transition:opacity .2s}
.iv-panel{position:absolute;top:0;right:0;height:100vh;height:100dvh;width:min(var(--iv-w),100vw);
  min-width:340px;background:#f6f7f9;display:flex;flex-direction:column;
  box-shadow:-14px 0 44px rgba(15,23,42,.22);
  transform:translateX(102%);transition:transform .24s cubic-bezier(.22,.8,.3,1)}
#ivDock.on .iv-panel{transform:none}
.iv-resize{position:absolute;left:-7px;top:0;bottom:0;width:14px;cursor:col-resize;z-index:3;touch-action:none}
.iv-resize::after{content:"";position:absolute;left:6px;top:0;bottom:0;width:2px;background:transparent;transition:background .15s}
.iv-resize:hover::after,.iv-resize.drag::after{background:#0b63b6}
.iv-head{flex:none;display:flex;align-items:center;gap:10px;padding:10px 12px 10px 16px;background:#fff;
  border-bottom:1px solid #e4e7ee;font-family:"Microsoft YaHei",sans-serif}
.iv-title{flex:1;min-width:0;font-size:14.5px;font-weight:600;color:#1c2430;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.iv-btn{flex:none;display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 12px;
  border:1px solid #cfd6e2;border-radius:8px;background:#fff;color:#33405a;font-size:13px;
  cursor:pointer;text-decoration:none;font-family:inherit}
.iv-btn:hover{border-color:#0b63b6;color:#0b63b6;background:#f2f7fd}
.iv-btn.icon{width:34px;padding:0;justify-content:center;font-size:16px;line-height:1}
.iv-body{flex:1;position:relative;min-height:0;background:#eef0f4}
.iv-body iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#fff}
.iv-loading{position:absolute;inset:0;display:grid;place-items:center;color:#7a8499;
  font:14px "Microsoft YaHei",sans-serif;background:#f6f7f9;z-index:1;pointer-events:none}
#ivDock.ready .iv-loading{display:none}
@media (min-width:1200px){
  body.iv-split{padding-right:var(--iv-w)}
  .iv-scrim{display:none}
  .iv-panel{width:var(--iv-w);max-width:72vw}
  /* 同屏专注模式：收起左栏目录，把宽度让给课本正文；关闭抽屉后目录自动恢复 */
  body.iv-split .wrap{grid-template-columns:minmax(0,1fr);gap:0}
  body.iv-split .toc{display:none}
}
@media (max-width:1199.98px){
  .iv-panel{width:100vw;min-width:0;max-width:100vw}
  #ivDock.on .iv-scrim{opacity:1}
  body.iv-lock{overflow:hidden}
  .iv-resize{display:none}
}
/* 就近紧凑互动条：由重排脚本插到对应教材页 <figure> 之后，点击仍走抽屉（js-iv-card） */
.iv-inline{display:flex;align-items:center;gap:12px;margin:14px 0 6px;padding:11px 16px;
  border:1px solid #b9d6ef;border-left:4px solid #0b63b6;border-radius:8px;
  background:linear-gradient(0deg,#f1f8fe,#f8fbff);color:inherit;text-decoration:none;
  font-family:"Microsoft YaHei",sans-serif;transition:box-shadow .15s,border-color .15s}
.iv-inline:hover{border-color:#0b63b6;box-shadow:0 4px 14px rgba(11,99,182,.14)}
.iv-inline .ivi-ico{flex:none;width:34px;height:34px;border-radius:8px;display:grid;place-items:center;
  background:#0b63b6;color:#fff}
.iv-inline .ivi-main{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.iv-inline .ivi-t{font-size:14.5px;font-weight:600;color:#16324f;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.iv-inline .ivi-sub{font-size:12.5px;color:#5a718c;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.iv-inline .ivi-cta{flex:none;font-size:13px;font-weight:600;color:#0b63b6;white-space:nowrap}
@media(max-width:760px){.iv-inline{padding:10px 12px;gap:10px}.iv-inline .ivi-sub{display:none}}
@media print{
  #ivDock{display:none!important}
  .iv-inline{display:none!important}
  body.iv-split{padding-right:0!important}
  body.iv-lock{overflow:visible!important}
}
</style>
<div id="ivDock" role="dialog" aria-modal="false" aria-label="互动课件">
  <div class="iv-scrim" data-iv-close></div>
  <aside class="iv-panel" aria-label="互动课件面板">
    <div class="iv-resize" id="ivResize" title="拖动调整课件宽度"></div>
    <div class="iv-head">
      <span class="iv-title" id="ivTitle">互动课件</span>
      <a class="iv-btn" id="ivOpenNew" target="_blank" rel="noopener" href="#">在新标签打开 ↗</a>
      <button class="iv-btn icon" id="ivClose" type="button" aria-label="关闭互动课件">✕</button>
    </div>
    <div class="iv-body">
      <div class="iv-loading">课件加载中…</div>
      <iframe id="ivFrame" title="互动课件"
              allow="fullscreen; autoplay; clipboard-read; clipboard-write"></iframe>
    </div>
  </aside>
</div>
<script>
(function(){
  var dock=document.getElementById('ivDock');
  if(!dock) return;
  var frame=document.getElementById('ivFrame');
  var titleEl=document.getElementById('ivTitle');
  var openNew=document.getElementById('ivOpenNew');
  var closeBtn=document.getElementById('ivClose');
  var resize=document.getElementById('ivResize');
  var root=document.documentElement;
  var mq=window.matchMedia('(min-width:1200px)');
  var lastFocus=null, dragging=false, loadTimer=null;
  try{
    var saved=parseInt(localStorage.getItem('edu_iv_w')||'',10);
    if(saved>=380){ root.style.setProperty('--iv-w', saved+'px'); }
  }catch(e){}
  function desktop(){ return mq.matches; }
  function absUrl(href){ try{ return new URL(href, location.href).href; }catch(e){ return href; } }
  function embedUrl(href){
    var u=absUrl(href);
    try{ var x=new URL(u); x.searchParams.set('embed','1'); return x.href; }
    catch(e){ return u+(u.indexOf('?')>=0?'&':'?')+'embed=1'; }
  }
  function setMode(){
    var on=dock.classList.contains('on');
    document.body.classList.toggle('iv-split', on && desktop());
    document.body.classList.toggle('iv-lock', on && !desktop());
    dock.setAttribute('aria-modal', (on && !desktop()) ? 'true' : 'false');
  }
  /* 抽屉开着时跨越 1200px 断点（拖窗/旋转）也要同步分屏/全屏与锁滚 */
  if(mq.addEventListener){ mq.addEventListener('change', setMode); }
  else if(mq.addListener){ mq.addListener(setMode); }
  function openCard(card){
    var raw=card.getAttribute('href');
    if(!raw) return;
    lastFocus=document.activeElement;
    var t=card.querySelector('.wc-title,.ivi-t');
    titleEl.textContent=t ? t.textContent.replace(/\s+/g,' ').trim() : '互动课件';
    openNew.setAttribute('href', absUrl(raw));
    dock.classList.remove('ready');
    frame.src=embedUrl(raw);
    dock.classList.add('on');
    setMode();
    clearTimeout(loadTimer);
    loadTimer=setTimeout(function(){ dock.classList.add('ready'); },1200);
    try{ closeBtn.focus(); }catch(e){}
  }
  function closeDock(){
    if(!dock.classList.contains('on')) return;
    dock.classList.remove('on','ready');
    setMode();
    setTimeout(function(){ if(!dock.classList.contains('on')){ frame.src='about:blank'; } },240);
    if(lastFocus && lastFocus.focus){ try{ lastFocus.focus(); }catch(e){} }
  }
  document.addEventListener('click', function(ev){
    if(ev.button!==0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var card=ev.target.closest ? ev.target.closest('a.js-iv-card') : null;
    if(!card) return;
    ev.preventDefault();
    openCard(card);
  });
  closeBtn.addEventListener('click', closeDock);
  dock.querySelector('[data-iv-close]').addEventListener('click', closeDock);
  document.addEventListener('keydown', function(ev){
    if(ev.key==='Escape' && dock.classList.contains('on')) closeDock();
  });
  /* 同源（http 静态服务/部署）时接管课件里“返回教材”按钮，让它直接关抽屉；
     file:// 双击打开时浏览器可能禁止访问 iframe 内部，try 静默，用抽屉 ✕ 退出。 */
  frame.addEventListener('load', function(){
    dock.classList.add('ready');
    clearTimeout(loadTimer);
    try{
      var doc=frame.contentDocument;
      if(!doc || doc.__ivHooked) return;
      doc.__ivHooked=true;
      doc.addEventListener('click', function(ev){
        var b=ev.target.closest ? ev.target.closest('#back-btn,.bd-back') : null;
        if(b && /教材|课本/.test(b.textContent||'')){
          ev.preventDefault(); ev.stopPropagation(); closeDock();
        }
      }, true);
    }catch(e){}
  });
  /* 拖分隔条调宽（仅桌面），宽度记 localStorage */
  function clampW(w){ return Math.max(380, Math.min(window.innerWidth*0.72, window.innerWidth-380, w)); }
  resize.addEventListener('pointerdown', function(ev){
    if(!desktop()) return;
    dragging=true; resize.classList.add('drag');
    try{ resize.setPointerCapture(ev.pointerId); }catch(e){}
    ev.preventDefault();
  });
  resize.addEventListener('pointermove', function(ev){
    if(!dragging) return;
    root.style.setProperty('--iv-w', clampW(window.innerWidth-ev.clientX)+'px');
  });
  function endDrag(){
    if(!dragging) return;
    dragging=false; resize.classList.remove('drag');
    try{
      var w=parseInt(root.style.getPropertyValue('--iv-w'),10);
      if(w>=380) localStorage.setItem('edu_iv_w', String(w));
    }catch(e){}
  }
  resize.addEventListener('pointerup', endDrag);
  resize.addEventListener('pointercancel', endDrag);
  function onMq(){ setMode(); }
  if(mq.addEventListener){ mq.addEventListener('change', onMq); }
  else if(mq.addListener){ mq.addListener(onMq); }
})();
</script>
"""


def addl(d):
    """内容拓展（选修）入口卡：直达同册 addl-print.html 的某一讲（笔记/练习/答案），新标签打开。

    与 interactive 共用 .widget-card 结构与站内相对路径校验，金色主题由 .addl-card 修饰。
    topic 只用于构建期 topic↔section 映射校验，不渲染到页面。
    """
    src = _safe_internal_src(d.get("src"), "addl")
    title = e(d.get("title", "内容拓展"))
    desc = d.get("desc", "")
    cta = e(d.get("cta", "打开拓展练习"))
    desc_html = f'<span class="wc-desc">{e(desc)}</span>' if desc else ""
    icon = ('<svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>'
            '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>'
            '<path d="M9 7h7M9 11h7"/></svg>')
    return (
        '<a class="widget-card addl-card" href="' + html.escape(src, quote=True) + '" '
        'target="_blank" rel="noopener">'
        f'<span class="wc-ico">{icon}</span>'
        f'<span class="wc-main"><span class="wc-title">{title}</span>{desc_html}</span>'
        f'<span class="wc-cta">{cta}<span aria-hidden="true">↗</span></span></a>'
    )


def addl_group(d):
    """内容拓展组卡（语文）：一节课文挂多讲时合并成一张，行内每讲各带自己的锚点。

    与数学那张金色单讲卡（addl）分开——class 用 .addl-group、样式写在 prim_section.css，
    数学/英语的 addl 卡一个字节都不受影响。整册页与每讲的 src 都走站内相对路径校验。
    """
    src = html.escape(_safe_internal_src(d.get("src") or "addl-print.html", "addl_group"), quote=True)
    topics = d.get("topics") or []
    head = e(d.get("title") or f"内容拓展 · 这一课有 {len(topics)} 讲练习纸")
    cta = e(d.get("cta") or "整册练习纸")
    icon = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>'
            '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>'
            '<path d="M9 7h7M9 11h7"/></svg>')
    rows = []
    for t in topics:
        # 每讲链接带上 ?v=sec：从节页点进来先看到「按课」那套目录，落点仍是这一讲的锚点
        base, _, frag = (t.get("src") or "").partition("#")
        href = html.escape(_safe_internal_src(base, "addl_group") + "?v=sec"
                           + ("#" + frag if frag else ""), quote=True)
        tip = html.escape(t.get("desc") or "", quote=True)
        rows.append(
            f'<li><a href="{href}" target="_blank" rel="noopener"'
            + (f' title="{tip}"' if tip else "")
            + f'><span class="ag-no">{e(t.get("label") or "")}</span>'
            f'<span class="ag-tt">{e(t.get("title") or "")}</span>'
            '<span class="ag-go">打开<span aria-hidden="true">↗</span></span></a></li>'
        )
    return (
        '<div class="addl-group">'
        f'<div class="ag-head"><span class="ag-ico">{icon}</span>'
        f'<span class="ag-t">{head}</span>'
        f'<a class="ag-all" href="{src}" target="_blank" rel="noopener">'
        f'{cta}<span aria-hidden="true">↗</span></a></div>'
        '<ul class="ag-list">' + "".join(rows) + "</ul></div>"
    )


def skill_group(d):
    """能力点组卡（语文节页）：把这一课拆出来的教材能力点摊在节页正文末尾。

    与 addl_group 同一套靛青壳，只是图标、抬头与落点不同：条目本身不进节页全文，
    只给栏目名 + 前半句，点开落到 prim/chn/skills.html?b=<册>&owner=<课>（那边按册与
    课名定位）。条目超过 8 条时截断，末行给「另 N 条」的整组入口。
    """
    src = html.escape(_safe_internal_src(d.get("src") or "../../../prim/chn/skills.html",
                                         "skill_group"), quote=True)
    rows = d.get("rows") or []
    n = d.get("count") or len(rows)
    owner = (d.get("owner") or "").strip()
    # 课文级条目写「本课」；单元末栏目（写作/阅读综合实践/专题学习活动）写栏目名
    head = e(d.get("title") or (
        f"能力点 · 写作 {n} 条" if owner in ("写作", "阅读综合实践", "专题学习活动")
        else f"能力点 · 本课 {n} 条"))
    cta = e(d.get("cta") or f"在能力点页看这 {n} 条")
    icon = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M9 5h10M9 12h10M9 19h10"/><path d="M4 5h.01M4 12h.01M4 19h.01"/></svg>')
    lis = []
    for r in rows[:8]:
        tag = " · ".join(x for x in (r.get("type"), r.get("dom")) if x)
        lis.append(
            f'<li><a href="{src}" target="_blank" rel="noopener">'
            f'<span class="sg-no">{e(r.get("col") or "")}</span>'
            f'<span class="sg-tt">{e(r.get("text") or "")}</span>'
            + (f'<span class="sg-tag">{e(tag)}</span>' if tag else "")
            + "</a></li>"
        )
    more = ""
    if len(rows) > 8:
        more = (f'<li class="sg-more"><a href="{src}" target="_blank" rel="noopener">'
                f'还有 {len(rows) - 8} 条，在能力点页看全部<span aria-hidden="true"> ↗</span></a></li>')
    return (
        '<div class="skl-group">'
        f'<div class="sg-head"><span class="sg-ico">{icon}</span>'
        f'<span class="sg-t">{head}</span>'
        f'<a class="sg-all" href="{src}" target="_blank" rel="noopener">'
        f'{cta}<span aria-hidden="true"> ↗</span></a></div>'
        '<ul class="sg-list">' + "".join(lis) + more + "</ul></div>"
    )


def note(d):
    return f'<aside class="note"><b>{e(d["b"])}</b>{d["html"]}</aside>'


# ── 文本层（语文整页图的「PDF 式」可选文字） ────────────────────────────────
# 数据来自 scripts/gen_chn_textlayer.py：按页给出每段文字的相对位置（相对教材正文裁切框）。
# 这里只负责把它铺成绝对定位的透明文字，视觉上完全不挡图。
_TL = {"pages": {}, "on": False}

TL_CSS = """
/* ===== 文本层：整页图上叠一层透明可选文字 =====
   位置与字号都是相对页宽高的比例（字号用 cqh，容器就是这层本身），
   所以图片随版心缩放时文字跟着缩放，不需要 JS 重算。 */
figure.has-tl{position:relative}
/* 图必须是块级：inline 图底部会留 descender 空隙，figure 就比图本身高，
   文本层按百分比定位会整体被拉伸一点点，越往下偏得越多（一行字对不上就是这样来的）。 */
figure.has-tl img{display:block}
figure.has-tl .tl{position:absolute;inset:0;container-type:size;pointer-events:none;
  z-index:2;overflow:hidden}
/* 每个字一段：按 PDF 的 bbox 定宽高，flex 垂直居中把「基线偏差」抵掉。
   只按 top + line-height:1 摆的话，字会比原图偏上半个字（ascent 不参与布局）。 */
figure.has-tl .tl i{position:absolute;display:flex;align-items:center;justify-content:flex-start;
  font-style:normal;line-height:1;white-space:nowrap;overflow:visible;
  color:transparent;background:transparent;pointer-events:auto;
  font-family:"Songti SC","Source Han Serif SC",SimSun,serif;
  -webkit-user-select:text;user-select:text}
figure.has-tl .tl i[data-k="pinyin"]{font-family:"Microsoft YaHei",sans-serif}
/* 内层 b 是「自然宽度」的度量对象：系统字体比教材拼音字体宽一点，
   chūn 会横着压到后面的 fēng 上，看着像多了一个字母。脚本按 data-w 把它压回原宽。 */
figure.has-tl .tl i>b{font-weight:inherit;font-style:normal;display:inline-block;
  transform-origin:0 50%;white-space:nowrap}
body.tl-show figure.has-tl .tl i{color:#0b63b6;background:rgba(11,99,182,.10);
  outline:1px dashed rgba(11,99,182,.45);outline-offset:1px}
.tl-btn{margin-right:10px;font-size:12.5px;padding:3px 9px;border:1px solid var(--line);
  border-radius:999px;background:#fff;color:var(--sub);cursor:pointer}
.tl-btn[aria-pressed="true"]{border-color:#bfd8ef;background:#eef4fb;color:var(--blue)}
@media print{body.tl-show figure.has-tl .tl i{color:transparent;background:transparent;outline:0}}
"""


# ── 第三层：点读 / 本课字卡 / 朗读本课 / 看图放大 ──────────────────────────
# 语音一律走浏览器自带的 Web Speech（speechSynthesis）：静态站里不放音频文件，
# 双击本地 html（file://）也能用，音色跟系统走（Edge/Chrome 的「中文（普通话）」）。
# 只对语文册注入（判据是「这一册有文本层」），数学等科目页面一个字节都不变。
READ_CSS = """
/* ===== 第三层：点读 / 字卡 / 朗读本课 / 看图放大 ===== */
figure.fig img{cursor:zoom-in}
/* 点读模式：文字仍透明（不遮原图），只给一层极淡的底与虚线，告诉人「这里能点」 */
body.read-on figure.has-tl .tl i{background:rgba(31,95,191,.07);
  outline:1px dashed rgba(31,95,191,.34);outline-offset:1px;cursor:pointer}
.tl i{cursor:pointer}
/* 命中 / 正在朗读的那一行：只染底色，不改字色，核对态下也不会被盖住 */
figure.has-tl .tl i.hit{background:rgba(255,196,0,.5)!important}
figure.has-tl .tl i.reading{background:rgba(110,185,255,.45)!important}
.chars{margin:44px 0 0;border-top:1px solid #e6e8ee;padding-top:24px}
.chars-h{margin:0;font-size:16px;color:#1c2430;font-weight:600;display:flex;align-items:baseline;gap:10px}
.chars-h em{font-style:normal;font-weight:400;font-size:12.5px;color:#8b95a7}
.cc-h{margin:20px 0 0;font-size:13.5px;color:#4d5867;font-weight:600;display:flex;align-items:baseline;gap:8px}
.cc-h em{font-style:normal;font-weight:400;font-size:12px;color:#8b95a7}
.cc-grid{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}
.cc{position:relative;width:64px;height:64px;padding:0;border:1px solid #cfd8e6;border-radius:6px;
  background:#fff;cursor:pointer;transition:border-color .15s,box-shadow .15s}
.cc:hover{border-color:#9fb9dd;box-shadow:0 2px 10px rgba(31,95,191,.12)}
.cc:active{background:#f4f9ff}
.cc s{position:absolute;top:5px;left:0;right:0;font-size:10.5px;line-height:1;color:#7c8798;
  text-decoration:none;text-align:center;font-family:"Microsoft YaHei",sans-serif}
.cc b{position:absolute;left:0;right:0;bottom:2px;top:16px;display:grid;place-items:center;
  font:400 28px/1 "Songti SC","Source Han Serif SC",SimSun,serif;color:#1c2430}
/* 田字格的十字线（细，颜色浅，别抢字） */
.cc::before,.cc::after{content:"";position:absolute;background:#e3e9f3}
.cc::before{left:50%;top:14%;bottom:14%;width:1px}
.cc::after{top:50%;left:14%;right:14%;height:1px}
.cc.hit{background:#eef6ff;border-color:#7fb0e6}
.cc-tip{font-size:12.5px;color:#8b95a7;margin:10px 0 0}
/* 看图放大 */
#lb{position:fixed;inset:0;z-index:60;display:none;background:rgba(10,14,22,.93);
  overflow:auto;padding:28px 24px 56px;text-align:center}
#lb.on{display:block}
#lb img{max-width:none;background:#fff;box-shadow:0 12px 44px rgba(0,0,0,.55)}
#lb .lb-hint{position:fixed;left:0;right:0;bottom:16px;color:#c8d3e6;font-size:12.5px;pointer-events:none}
@media print{#lb,.chars,.rd-btn,.play-btn{display:none!important}
  figure.fig img{cursor:auto}}
"""


# ── 不点读的册（三–六年级：原页即正文 + 生字圈）只要字卡的静态样式 ──────────
# READ_CSS 里点读高亮、看图放大、朗读按钮这一堆这类册一个都用不上，
# TX_CSS（正文重建层样式，8.7KB）更是连 HTML 都不输出；整册都不点读时只拼这一段。
READ_CSS_STATIC = """
/* ===== 本课字卡（只展示，点不动） ===== */
.chars{margin:44px 0 0;border-top:1px solid #e6e8ee;padding-top:24px}
.chars-h{margin:0;font-size:16px;color:#1c2430;font-weight:600;display:flex;align-items:baseline;gap:10px}
.chars-h em{font-style:normal;font-weight:400;font-size:12.5px;color:#8b95a7}
.cc-h{margin:20px 0 0;font-size:13.5px;color:#4d5867;font-weight:600;display:flex;align-items:baseline;gap:8px}
.cc-h em{font-style:normal;font-weight:400;font-size:12px;color:#8b95a7}
.cc-grid{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}
.cc{position:relative;width:64px;height:64px;padding:0;border:1px solid #cfd8e6;border-radius:6px;
  background:#fff;cursor:default}
.cc s{position:absolute;top:5px;left:0;right:0;font-size:10.5px;line-height:1;color:#7c8798;
  text-decoration:none;text-align:center;font-family:"Microsoft YaHei",sans-serif}
.cc b{position:absolute;left:0;right:0;bottom:2px;top:16px;display:grid;place-items:center;
  font:400 28px/1 "Songti SC","Source Han Serif SC",SimSun,serif;color:#1c2430}
.cc::before,.cc::after{content:"";position:absolute;background:#e3e9f3}
.cc::before{left:50%;top:14%;bottom:14%;width:1px}
.cc::after{top:50%;left:14%;right:14%;height:1px}
.cc-tip{font-size:12.5px;color:#8b95a7;margin:10px 0 0}
@media print{.chars{display:none!important}}
"""


READ_JS = """<script>
(function(){
var has=!!(window.speechSynthesis&&window.SpeechSynthesisUtterance);
function speak(t,rate){ if(!has||!t) return; speechSynthesis.cancel();
  var u=new SpeechSynthesisUtterance(t); u.lang="zh-CN"; u.rate=rate||0.92; speechSynthesis.speak(u); }
/* 本课字卡：点字听读音（语速放慢一点，低年级听得清） */
document.querySelectorAll(".cc").forEach(function(b){
  b.addEventListener("click",function(){ var c=b.querySelector("b"); if(!c) return;
    b.classList.add("hit"); setTimeout(function(){b.classList.remove("hit")},420);
    speak(c.textContent,0.78); }); });
/* 文本层单块点读：把块拆到「字」，点哪个字念哪个字，点块内空白念整块。
   拼音段（a o e、b p m f）同样能点：它的文本是还原后的音节，点字母读字母。
   原页优先的节同一套逻辑：点字模式下照此生效，通读模式下字层不接事件（交给整页）。 */
document.querySelectorAll("figure.has-tl .tl i").forEach(function(i){
  var b=i.querySelector("b"); if(!b) return;
  var w=document.createTreeWalker(b,NodeFilter.SHOW_TEXT,null), ns=[], n;
  while((n=w.nextNode())) ns.push(n);
  ns.forEach(function(tn){
    var s=tn.nodeValue||""; if(s.length<2) return;
    var frag=document.createDocumentFragment();
    for(var k=0;k<s.length;k++){
      var c=s.charAt(k);
      if(!c.trim()){ frag.appendChild(document.createTextNode(c)); continue }
      var sp=document.createElement("span"); sp.className="ch"; sp.textContent=c; frag.appendChild(sp); }
    tn.parentNode.replaceChild(frag,tn); });
});
document.querySelectorAll("figure.has-tl .tl i").forEach(function(el){
  el.addEventListener("click",function(ev){
    var inOrig=!!el.closest(".orig-main");
    if(inOrig&&document.body.classList.contains("md-read")) return;  /* 通读模式：交给整页 */
    var sel=""; try{ sel=window.getSelection().toString() }catch(e){}
    if(sel&&sel.length>1) return;
    var ch=ev.target.closest&&ev.target.closest(".ch");
    var t=ch?(ch.textContent||"").trim():(el.textContent||"").trim(); if(!t) return;
    if(inOrig) ev.stopPropagation();      /* 别让这一下冒到整页去念全文 */
    var hitEl=ch||el; hitEl.classList.add("hit");
    setTimeout(function(){hitEl.classList.remove("hit")},520);
    speak(t, ch?0.8:(el.getAttribute("data-k")==="pinyin"?0.7:0.9)); }); });
/* 点读模式开关（记在 localStorage，翻页不丢） */
var rb=document.querySelector(".rd-btn");
if(rb){ var on=false; try{ on=localStorage.getItem("edu_read")==="1" }catch(e){}
  var set=function(v){ document.body.classList.toggle("read-on",v);
    rb.setAttribute("aria-pressed",v?"true":"false"); rb.textContent=v?"关闭点读":"点读";
    try{ localStorage.setItem("edu_read",v?"1":"0") }catch(e){} };
  set(on); rb.onclick=function(){ set(!document.body.classList.contains("read-on")) }; }
/* 朗读：原页优先的节按「图 = 一页」逐页读；普通节读正文或图上的文本层 */
var cur=null, idx=0, playing=false, pb=document.querySelector(".play-btn");
/* 按钮本名随视图走：原页优先的节叫「点读本页」，普通节仍叫「朗读本课」 */
var plbl=pb?(pb.getAttribute("data-lbl")||"朗读本课"):"朗读本课";
/* 去掉 <em> 拼音再取文本：否则朗读会把注音一起念出来 */
function plain(el){ var c=el.cloneNode(true);
  c.querySelectorAll("rt").forEach(function(x){ x.remove() });
  return (c.textContent||"").trim(); }
/* 一张图（= 教材一页）上的字，按 top 排成行，行内按 left 拼句。
   两条特例：① 多栏版式（语文园地、附录表格）同一水平线上左右两栏的字不能拼成一句，
   行内遇到大间隙就另起一句；② 拼音页（a o e / b p m f）汉字行几乎为空，
   这时把拼音段也纳入，否则整页没得读；汉字够多时仍跳过拼音，免得把课文念成「qiu tian 秋天」。 */
function rowsOf(f){
  var all=[].slice.call(f.querySelectorAll(".tl i"));
  var han=all.filter(function(i){ var k=i.getAttribute("data-k"); return k==="text"||k==="title"; });
  var py=all.filter(function(i){ return i.getAttribute("data-k")==="pinyin"; });
  var hanN=han.reduce(function(n,i){ var m=(i.textContent||"").match(/[\u4e00-\u9fff]/g); return n+(m?m.length:0); },0);
  var items=hanN>=4?han:han.concat(py);
  if(!items.length) return [];
  function T(e){ return (e.textContent||"").trim(); }
  function F(e,n){ return parseFloat(e.style[n])||0; }
  function HAN(e){ return /[\u4e00-\u9fff]/.test(T(e)); }
  var rows=[];
  items.forEach(function(i){
    var t=parseFloat(i.style.top)||0, l=parseFloat(i.style.left)||0, r=null;
    for(var j=0;j<rows.length;j++){ if(Math.abs(rows[j].t-t)<1.2){ r=rows[j]; break } }
    if(r) r.items.push([l,i]); else rows.push({t:t,items:[[l,i]]}); });
  rows.sort(function(a,b){ return a.t-b.t });
  function hanOf(r){ return r.items.filter(function(p){ var k=p[1].getAttribute("data-k"); return k==="text"||k==="title" }).map(function(p){ return p[1] }); }
  /* 全页汉字块字号的中位数与最大值：标题是页里字最大的那一行，生字条的字小于它，靠这个分开 */
  var fss=han.map(function(e){ return F(e,"fontSize") }).filter(function(x){ return x>0 }).sort(function(a,b){ return a-b });
  var med=fss.length?fss[Math.floor(fss.length/2)]:0;
  var maxf=fss.length?fss[fss.length-1]:0;
  var PUNC=/[，。！？：；、,.!?:;“”‘’「」《》（）()—…·]/;
  /* 练习区不念：
     ① 田字格写字练习——同一个字都排了两遍以上（两两 / 条条 / 了了了），判据最硬；
     ② 生字条——贴着写字格区上方那一两行字卡（「霜吹落降飘游池入」）：
        一行六字以上、每块一个字、块宽几乎相等、没有标点、整条从左边距往里缩、字号小于页内标题。
     离开写字格区的字卡多半是课文里的词卡（「青草红花游鱼飞鸟」），照念，别把课文内容吃掉。 */
  function isPair(r){
    var h=hanOf(r); if(h.length<4) return false;
    /* 写字练习的块常把几个格子并成一串（「了了」「大大」），按首字记数再判 */
    var cnt={}, pair=0;
    h.forEach(function(e){ var t=T(e);
      if(t.length===1||/^(.)\\1+$/.test(t)){ var c=t.charAt(0); cnt[c]=(cnt[c]||0)+1 } });
    h.forEach(function(e){ var t=T(e);
      if((t.length===1||/^(.)\\1+$/.test(t))&&cnt[t.charAt(0)]>=2) pair++ });
    return pair/h.length>=0.8;
  }
  function isCard(r){
    var h=hanOf(r); if(h.length<6) return false;
    var one=h.every(function(e){ var t=T(e); return t.length===1&&!PUNC.test(t) });
    if(!one) return false;
    var w0=1e9, w1=-1, l=1e9, rr=-1, fs=0;
    h.forEach(function(e){ var w=F(e,"width"); w0=Math.min(w0,w); w1=Math.max(w1,w);
      l=Math.min(l,F(e,"left")); rr=Math.max(rr,F(e,"left")+w); fs+=F(e,"fontSize") });
    fs/=h.length;
    return (w1-w0)<2.0 && (rr-l)<75 && l>12 && maxf>0 && fs<maxf*0.9;
  }
  /* 描红示范不念：拼音页上字号明显小于本页字号的小字母行（四线格里比着写的 c o e），
     以及同一个字母反复描的一行（a a o o e e）。只认纯字母行，不动汉字行。 */
  var allf=items.map(function(e){ return F(e,"fontSize") }).filter(function(x){ return x>0 }).sort(function(a,b){ return a-b });
  var base=med>0?med:(allf.length?allf[Math.floor(allf.length/2)]:0);
  function isDemo(r){
    if(hanOf(r).length) return false;
    var els=r.items.map(function(p){ return p[1] });
    if(/[\u4e00-\u9fff]/.test(els.map(T).join(""))) return false;
    var fs=0, n=0;
    els.forEach(function(e){ var v=F(e,"fontSize"); if(v>0){ fs+=v; n++ } });
    if(n&&base>0&&fs/n<base*0.6) return true;
    var one=els.every(function(e){ return T(e).length===1 });
    if(one&&els.length>=4){ var seen={}; els.forEach(function(e){ seen[T(e)]=1 });
      if(Object.keys(seen).length<=els.length/2) return true; }
    return false;
  }
  var wgTop=1e9;
  rows.forEach(function(r){ if(isPair(r)&&r.t<wgTop) wgTop=r.t });
  function drop(r){
    if(isPair(r)) return true;
    if(isDemo(r)) return true;
    return wgTop<1e9 && r.t<wgTop && (wgTop-r.t)<=16 && isCard(r);
  }
  var dropT=[];
  rows.forEach(function(r){ if(drop(r)) dropT.push(r.t) });
  /* 汉字行被判要跳过时，正上方那一行纯拼音（拼音比汉字高一行）一起跳过 */
  function isDropped(r){
    for(var i=0;i<dropT.length;i++){ if(Math.abs(dropT[i]-r.t)<1.2) return true }
    if(hanOf(r).length) return false;
    for(var j=0;j<dropT.length;j++){ var d=dropT[j]-r.t; if(d>0&&d<3.0) return true }
    return false;
  }
  /* 兜底：真要跳过七成以上的字，说明这页本来就全是标题/字表，宁可多念也不漏念 */
  var sk=0, tot=0;
  rows.forEach(function(r){
    var n=hanOf(r).reduce(function(a,e){ var m=T(e).match(/[\u4e00-\u9fff]/g); return a+(m?m.length:0) },0);
    tot+=n; if(isDropped(r)) sk+=n; });
  var guard = !(tot>0&&sk/tot>0.7);
  /* 字表页（识字表、写字表这类整页单字表）：按行念，别把整页接成一条长串 */
  var oneN=0, puncN=0;
  han.forEach(function(e){ var t=T(e);
    if(t.length===1&&!PUNC.test(t)) oneN++;
    if(PUNC.test(t)) puncN++; });
  var listPage=han.length>=40&&oneN/han.length>=0.85&&puncN<=Math.max(2,han.length*0.06);
  var out=[];
  rows.forEach(function(r,ri){
    if(guard&&isDropped(r)) return;
    r.items.sort(function(a,b){ return a[0]-b[0] });
    /* 栏间切句：相邻两块横向空隙超过页宽 30% 就另起一句（双栏/三栏/表格靠这条断开；
       诗句里字符之间的大空格通常在 10% 上下，不会被切开） */
    var segs=[], seg=null, prevR=-1;
    r.items.forEach(function(p){
      var el=p[1], l=p[0], w=F(el,"width");
      if(!seg||l-prevR>30){ seg=[]; segs.push(seg); prevR=-1; }
      seg.push(el); prevR=Math.max(prevR,l+w); });
    var multi=segs.length>1;
    segs.forEach(function(s){
      /* 课序号剥掉：「1」这种纯数字块不念（同行还有两个以上汉字才剥，免得吃掉真正的数字） */
      /* 课序号剥掉：「1」这种纯数字块不念。同行还有两个以上汉字，或者它排在页面顶上两行
         且这一句里还有别的块（拼音页 a o e 前面那个 1），都按课序号处理 */
      var hN=s.filter(HAN).length;
      var keep=s.filter(function(e,ei){
        if(!/^[0-9]{1,2}$/.test(T(e))) return true;
        if(ei>0) return true;                    /* 只剥行首那一个 */
        return !(hN>=2||(ri<2&&s.length>=2)); });
      /* 块直接拼起来时，标点旁常带出空格（「：“ 鲤鱼阿姨」），拼完压掉 */
      var txt=keep.map(function(e){ return e.textContent }).join("").trim()
        .replace(/[ \t\u3000]+([，。！？：；、”’」》】）])/g,"$1")
        .replace(/([“‘「《【（])[ \t\u3000]+/g,"$1")
        .replace(/([”’」》）】])[ \t\u3000]+/g,"$1")
        .replace(/\\s{2,}/g," ").trim();
      if(!txt) return;
      var l0=1e9, r1=-1, hi=0;
      keep.forEach(function(e){ l0=Math.min(l0,F(e,"left")); r1=Math.max(r1,F(e,"left")+F(e,"width")); hi=Math.max(hi,F(e,"height")) });
      out.push({t:txt, els:keep, l0:l0, r1:r1, h:hi, top:r.t, multi:multi});
    });
  });
  /* 同一栏的连续行接成一句：行距正常、行宽相当，且下一行不比上一行更靠右（首行缩进就是把上一行
     往右缩两个字，所以「上一行更右、下一行顶到左边」是同一段的折行；反过来就是新段起头，要断开）。
     不接的话，长课文绕图排成窄行时会念成「过了几天，长出了 / 两条前腿」这样一行一顿。
     单个多栏行（表格、双栏）不参与合并；一段最多 60 字，免得一句太长。 */
  var seq=[];
  out.forEach(function(s){
    var p=seq[seq.length-1];
    var dl=p?(p.l0-s.l0):0;
    if(p&&!listPage&&!p.multi&&!s.multi&&dl>-0.5&&dl<12
       &&((s.r1-s.l0)-(p.r1-p.l0))<12
       &&(s.top-p.top)<=2.3*Math.max(p.h,1)&&p.t.length+s.t.length<=60){
      p.t+=s.t; p.els=p.els.concat(s.els); p.r1=s.r1; p.top=s.top;
      if(s.l0<p.l0) p.l0=s.l0;
    } else {
      seq.push({t:s.t, els:s.els, l0:s.l0, r1:s.r1, h:s.h, top:s.top, multi:s.multi});
    }
  });
  /* 只剩一个句号的句子（填空横线把一句切成两块）并回前一句 */
  var fin=[];
  seq.forEach(function(s){ var p=fin[fin.length-1];
    if(p&&/^[，。！？：；、,.!?;:]+$/.test(s.t)){ p.t+=s.t; p.els=p.els.concat(s.els); }
    else fin.push(s); });
  return fin; }
/* 原页优先的节里没有文字正文块，读的就是叠在整页图上的那层字 */
function pageFigs(){
  return [].slice.call(document.querySelectorAll(".orig-main figure.has-tl")); }
function grab(){
  var pf=document.body.classList.contains("pf");
  var ps=pf?[]:[].slice.call(document.querySelectorAll(".tx"));
  if(ps.length) return ps.map(function(p){ return {t:plain(p), els:[p]} })
                         .filter(function(x){ return x.t; });
  var out=[];
  (pf?pageFigs():[].slice.call(document.querySelectorAll("figure.has-tl")))
    .forEach(function(f){ out=out.concat(rowsOf(f)) });
  return out; }
function mark(i){ if(!cur) return;
  cur.forEach(function(l,k){ l.els.forEach(function(e){ e.classList.toggle("reading",k===i) }) });
  var el=cur[i]&&cur[i].els[0];
  if(el&&el.scrollIntoView) el.scrollIntoView({block:"center",behavior:"smooth"}); }
function stop(){ playing=false; if(has) speechSynthesis.cancel();
  if(cur) cur.forEach(function(l){ l.els.forEach(function(e){ e.classList.remove("reading") }) });
  if(pb){ pb.textContent=plbl; pb.setAttribute("aria-pressed","false") } }
function playList(arr){
  if(!has){ alert("这个浏览器没有语音合成，换 Edge 或 Chrome 再试"); return; }
  if(playing){ stop(); return; }
  if(!arr||!arr.length){ return; }
  cur=arr; idx=0; playing=true;
  if(pb){ pb.textContent="停止朗读"; pb.setAttribute("aria-pressed","true") }
  (function next(){
    if(!playing||idx>=cur.length){ stop(); return; }
    mark(idx);
    var u=new SpeechSynthesisUtterance(cur[idx].t); u.lang="zh-CN"; u.rate=0.9;
    u.onend=function(){ if(!playing) return; idx++; setTimeout(next,150) };
    u.onerror=function(){ if(!playing) return; idx++; setTimeout(next,150) };
    speechSynthesis.speak(u); })(); }
/* 顶栏按钮：原页视图下连读整课（含每一页），文字视图下念正文 */
if(pb) pb.onclick=function(){ playList(grab()) };
/* 原页整页可点（只通读模式生效）：点哪一页就从那一页第一句念到最后一句；正在念时点它=停 */
document.querySelectorAll(".orig-main figure.fig").forEach(function(f){
  f.addEventListener("click",function(){
    if(!document.body.classList.contains("md-read")) return;  /* 点字模式：整页不接管 */
    if(playing){ stop(); return; }
    var arr=rowsOf(f);
    if(arr.length) playList(arr); }); });
window.addEventListener("beforeunload",function(){ if(has) speechSynthesis.cancel() });
/* 看图放大：点整页图全屏，滚轮缩放，点空白或 Esc 关 */
var lb=document.getElementById("lb"), lbImg=lb&&lb.querySelector("img"), z=1;
function lset(){ if(lbImg&&lbImg.naturalWidth) lbImg.style.width=Math.round(lbImg.naturalWidth*z)+"px"; }
function lopen(src,alt){ if(!lb||!lbImg) return; lbImg.alt=alt||""; lbImg.src=src;
  lb.classList.add("on"); document.body.style.overflow="hidden";
  var fit=(window.innerWidth-80)/1200; z=Math.min(1,Math.max(0.3,fit));
  if(lbImg.complete) lset(); else lbImg.onload=lset; }
function lclose(){ if(!lb) return; lb.classList.remove("on"); document.body.style.overflow=""; }
document.querySelectorAll("figure.fig img").forEach(function(im){
  /* 原页优先的节：整页图上的点击是「读这一页」，不弹放大层 */
  if(im.closest(".orig-main")) return;
  im.addEventListener("click",function(){ lopen(im.currentSrc||im.src, im.alt) }); });
if(lb){
  lb.addEventListener("click",function(e){ if(e.target===lb) lclose() });
  lb.addEventListener("wheel",function(e){
    if(!lb.classList.contains("on")) return; e.preventDefault();
    z=Math.max(0.3,Math.min(4,z*(e.deltaY<0?1.12:0.9))); lset(); },{passive:false});
  document.addEventListener("keydown",function(e){ if(e.key==="Escape") lclose() });
}
})();
</script>"""

# 本课字卡的字表：`data/derived/chn/<book>/lessons/*.json` 的 blocks[].char_pinyin。
# 那是「这一课正文逐字 + 拼音」，去重后就是本课要认的字（低年级正文每个字都带拼音）。
# 课与节的对应只能按「（章，标题）」匹配：lesson 的 `no` 字段全是 null，`lesson_id` 也不在
# `data/sections/<book>.json` 里；章名要去掉「·识字」「·汉语拼音」这类后缀，标题要去掉空格
#（教材里是「a o e」，lesson 里常写成「aoe」）。一上 49 节能对上 47 节，剩下两节不出字卡。
MK_CSS = """
/* ===== 生字标记：会认（青）· 会写（朱）=====
   高年级的「原页即正文」节不再点读，改用这一层把本课生字在原文里点出来。
   标记按字层 bbox 定位（百分比），随图缩放，不改字色、不挡识别。 */
figure.has-tl .mk{position:absolute;inset:0;pointer-events:none;z-index:3}
figure.has-tl .mk b{position:absolute;border-radius:2px;box-sizing:border-box}
figure.has-tl .mk b.r{border:1.6px solid rgba(18,120,120,.92);border-radius:7px}
figure.has-tl .mk b.w{border:1.6px solid rgba(186,60,34,.92);border-radius:7px}
.mk-lg{display:flex;gap:18px;align-items:center;font-size:12.5px;color:#5f6b78;margin:0 0 10px}
.mk-lg span{display:inline-flex;align-items:center}
.mk-lg i{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px}
.mk-lg i.r{border:1.6px solid rgba(18,120,120,.92);border-radius:4px}
.mk-lg i.w{border:1.6px solid rgba(186,60,34,.92);border-radius:4px}
/* 不点读的节：图上文字只作可选文本（Ctrl+F 能搜到），光标不再变手型 */
body.nr figure.has-tl .tl i{cursor:auto}
.chars.plain .cc{cursor:default}
.chars.plain .cc:hover{border-color:#cfd8e6;box-shadow:none}
.chars.plain .cc:active{background:#fff}
body.nr .orig-main figure.fig::after{display:none!important}
@media print{.mk-lg{display:none}}
"""

_READ = {"on": False, "chars": {}}


def _nc(s: str) -> str:
    return re.split(r"[·\s]", (s or "").strip())[0]


def _nt(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def load_chars(book: dict) -> dict:
    """字卡字表：{节号: [(字, 拼音), ...]}。

    主源是 `gen_chn_chars.py` 出的 `chars.json`（节号 → 字表，读音优先取教材拼音，
    取不到的用 pypinyin 补），没有那份文件才退回 lessons 的 `char_pinyin`
    （它只在字表页上有，课文页是空的，所以只是兜底）。
    """
    d = derived_dir(book)
    p = d / "chars.json"
    if p.exists():
        try:
            j = json.loads(p.read_text(encoding="utf-8"))
            out = {}
            for no, rec in (j.get("sections") or {}).items():
                if isinstance(rec, dict):
                    grp = {}
                    for g in ("ren", "xie", "all"):
                        cs = [(r.get("c"), r.get("p")) for r in (rec.get(g) or [])
                              if r.get("c") and r.get("p")]
                        if cs:
                            grp[g] = cs
                    if grp:
                        out[no] = grp
                else:
                    cs = [(r.get("c"), r.get("p")) for r in (rec or [])
                          if r.get("c") and r.get("p")]
                    if cs:
                        out[no] = {"all": cs}
            if out:
                return out
        except Exception:
            pass
    ls = d / "lessons"
    out = {}
    if not ls.is_dir():
        return out
    for f in sorted(ls.glob("*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        rows, seen = [], set()
        for b in j.get("blocks") or []:
            for it in (b.get("char_pinyin") or []):
                ch = (it.get("ch") or "").strip()
                py = (it.get("pinyin") or "").strip()
                if len(ch) == 1 and "\u4e00" <= ch <= "\u9fff" and py and ch not in seen:
                    seen.add(ch)
                    rows.append((ch, py))
        if rows:
            out[(_nc(j.get("unit") or ""), _nt(j.get("title") or ""))] = rows
    return out


def char_cards(sec: dict, plain: bool = False) -> str:
    """字卡区：会认字 / 会写字 两组（教材识字表·写字表口径）；旧数据（整页取字）走「本课字卡」单组。"""
    rec = (_READ["chars"].get(sec.get("no"))
           or _READ["chars"].get((_nc(sec.get("chapter") or ""), _nt(sec.get("title") or "")))
           or {})
    if not rec:
        return ""
    if isinstance(rec, list):
        rec = {"all": rec}
    parts, meta = [], []
    for g, label in (("ren", "会认字"), ("xie", "会写字"), ("all", "本课字卡")):
        rows = rec.get(g) or []
        if not rows:
            continue
        if plain:      # 高年级不点读：字卡只作生字表看，不给按钮样式与光标
            cells = "".join(f'<span class="cc"><s>{e(py)}</s><b>{e(ch)}</b></span>'
                            for ch, py in rows[:80])
        else:
            cells = "".join(f'<button class="cc" type="button" title="点一下听读音">'
                            f'<s>{e(py)}</s><b>{e(ch)}</b></button>' for ch, py in rows[:80])
        more = f'<p class="cc-tip">共 {len(rows)} 个字，这里列前 80 个。</p>' if len(rows) > 80 else ""
        parts.append(f'<h3 class="cc-h">{label}<em>{len(rows)} 字</em></h3>'
                     f'<div class="cc-grid">{cells}</div>{more}')
        meta.append(f"{label} {len(rows)}")
    if not parts:
        return ""
    head = "本课生字" if plain else "本课字卡"
    sub = " · ".join(meta) if plain else "点字听读音 · " + " · ".join(meta)
    cls = "chars plain" if plain else "chars"
    return (f'<section class="{cls}"><h2 class="chars-h">{head}'
            f'<em>{sub}</em></h2>'
            + "".join(parts) + '</section>')


def text_layer(alt: str) -> str:
    """一张整页图对应一个文本层；没数据就返回空串（图片照旧）。

    粒度是**一个字/一个词一段**（PDF 就这么给的），每段的宽度用「到下一个字的距离」
    （gen_chn_textlayer 算好的含字距占位），所以逐字摆也压得住整行；页面上的 fit()
    只处理系统字体比框宽的那点差量。
    """
    pages = _TL["pages"]
    if not pages or not alt:
        return ""
    m = re.search(r"第\s*(\d+)\s*页", alt)
    if not m:
        return ""
    pg = pages.get(m.group(1))
    if not pg:
        return ""
    out = []
    for ln in pg["lines"]:
        for r in ln["runs"]:
            # 页码（folio）不渲染：它在裁切框底边上，印刷页号由图注给出
            if r["k"] in ("folio",) or not r["t"].strip():
                continue
            # 拼音在 PDF 里是乱码式大写（hé→hR），文本层要放还原后的音节，
            # 否则选中/检索出来是 hR 这种东西；还原失败的挂 data-bad 便于排查。
            txt, bad = r["t"], ""
            if r["k"] == "pinyin" and r.get("p"):
                txt = r["p"]
                if r.get("ps") == "bad":
                    bad = ' data-bad="1"'
            # 字号用 cqw（相对容器**宽**）：汉字宽度就约等于字号，而框宽也是按页宽算的，
            # 两边同口径才不会一个按高、一个按宽，导致整行被横向压扁。旧版用 cqh，
            # 在 521.6×737 的语文书上字号比框大 36%，fit() 只好把每个字压到 0.73 宽。
            fs = round(r.get("sw", r["s"] * 0.735) * 100, 2)
            out.append(f'<i data-k="{r["k"]}"{bad} data-w="{r["w"] * 100:.2f}" '
                       f'style="left:{r["x"] * 100:.2f}%;top:{r["y"] * 100:.2f}%;'
                       f'width:{r["w"] * 100:.2f}%;height:{r["h"] * 100:.2f}%;'
                       f'font-size:{fs}cqw"><b>{e(txt)}</b></i>')
    if not out:
        return ""
    return '<span class="tl" aria-hidden="true">' + "".join(out) + "</span>"


def load_textlayer(book_id: str) -> dict:
    """读 data/derived/chn/<book>/pages_text.json；数学等科目没有这份文件就不启用。"""
    p = ROOT / "data" / "derived" / "chn" / book_id / "pages_text.json"
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return data.get("pages", {})


# ── 正文重建（整页图 → 可读文字）────────────────────────────────────────────
# 数据来自 scripts/gen_chn_text.py 的 data/derived/chn/<book>/text_blocks.json。
# 语文节页原先是几张扫描图；有了正文块之后，文字成为主体，原页图收进「对照教材原页」折叠区，
# 想核对版式再展开。图不删：图是教材原貌（图注、表格、田字格都在里面）。
_TX = {"secs": {}}
# 正文里的插图：scripts/chn_figs.py 从 PDF 单独抠出来的图像对象（示意图、配图、地图…），
# 按页 + y 坐标插回正文对应位置。原页扫描图仍留在「对照教材原页」折叠区，两者不冲突：
# 一个是「图本身」，一个是「图在页面上的样子」。
_FIG = {"pages": {}}


def load_text_blocks(book_id: str) -> dict:
    p = ROOT / "data" / "derived" / "chn" / book_id / "text_blocks.json"
    if not p.exists():
        return {}
    return (json.loads(p.read_text(encoding="utf-8")) or {}).get("sections") or {}


def load_page_figs(book_id: str) -> dict:
    p = ROOT / "data" / "derived" / "chn" / book_id / "page_figs.json"
    if not p.exists():
        return {}
    return (json.loads(p.read_text(encoding="utf-8")) or {}).get("pages") or {}


def _sec_chars(no: str):
    rec = _READ["chars"].get(no) or {}
    if isinstance(rec, list):
        return set(), set()
    return ({c for c, _ in (rec.get("ren") or [])}, {c for c, _ in (rec.get("xie") or [])})


WORD = re.compile(r"[0-9A-Za-z\u3400-\u9fff]")
HAN_CH = re.compile(r"[\u3400-\u9fff]")


def segs_html(segs, ren=frozenset(), xie=frozenset(), drop_space=False,
              keep_fw=False) -> str:
    """[[文本, 拼音|null], ...] → HTML。有拼音的字做字块+注音，本课生字上色（会写红、会认蓝）。

    只有汉字/字母才做 1em 字块；标点直接跟着走。否则「口、耳、目」的顿号各自占一个
    1em 方框、顿号缩在框的左下角，看起来像每个字之间空了半格。
    """
    out, buf = [], []

    def flush():
        if buf:
            out.append(e("".join(buf)))
            buf.clear()

    if drop_space:
        segs = [[re.sub(r"[\s\u2002\u3000]", "", s), p] for s, p in segs]
        segs = [[s, p] for s, p in segs if s]
    for s, p in segs:
        for ch in s:
            # 中文正文没有词间空格：PDF 文本层那些空格全是版面对齐用的，
            # 留着就是「儿： " 你要到哪里去？ "」这种引号两侧的空洞
            if ch == "\u3000" and keep_fw:
                # 词表里的全角空格是词条分隔（并列成语/词语），要留着；正文里的空格一律丢
                buf.append(ch)
                continue
            if ch.isspace():
                continue
            if not WORD.match(ch):
                buf.append(ch)
                continue
            flush()
            inner = (f'<b class="cx">{e(ch)}</b>' if ch in xie
                     else f'<i class="cr">{e(ch)}</i>' if ch in ren else e(ch))
            if p:
                out.append(f"<ruby>{inner}<rt>{e(p)}</rt></ruby>")
                p = None      # 一个 seg 只有一个拼音，给了首字后面不再重复
            else:
                out.append(inner)
    flush()
    return "".join(out)


TX_CSS = """
/* ===== 正文区：整页图重建出来的可读文字 ===== */
.tx-wrap{margin:8px 0 0;padding:28px 34px 22px;background:#fff;border:1px solid #e6e8ee;
  border-radius:12px;box-shadow:0 1px 3px rgba(20,30,50,.04)}
.tx{margin:0 0 16px;font:400 19px/2.05 "Songti SC","Source Han Serif SC",SimSun,serif;
  color:#1c2430;text-indent:2em;text-align:left;word-break:break-word}
/* 中文逐字断行天然两端齐，不需要 justify。反过来 justify 会把每个 inline-block 字块
   之间的空隙拉开，一行字被撑得稀稀拉拉（第一版就是这样）。 */
.tx:last-child{margin-bottom:0}
/* 注音用 <ruby>：rt 比字宽时浏览器自己把那个字块加宽，行内字距随之均匀拉开——
   教材就是这么排的。曾试过「每字固定 1em 的 inline-block + 拼音绝对定位」，
   汉字是紧凑了，可 diǎnr、kōngzhōng 这种长音节横向溢出，直接压到隔壁字上。 */
.tx ruby{ruby-align:center;ruby-position:over}
.tx ruby rt{font:400 .42em/1.25 "Microsoft YaHei",sans-serif;color:#6a7787;
  letter-spacing:0;font-style:normal}
.tx b.cx{font-weight:400;color:#bb3a2c;border-bottom:2px solid #f2c4bc;cursor:pointer}
.tx i.cr{font-style:normal;color:#1f5fbf;border-bottom:2px dotted #a8c3e6;cursor:pointer}
.tx button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
.tx.p-poem{text-indent:0;text-align:center;line-height:2.25;margin:10px 0 22px;font-size:20px}
/* 古诗的骨架三行：诗题、著者行、诗行。诗题原来被当成生字条排成 34px，著者行
   「[唐]王维」原来直接并进首句读成「[唐]王维空山不见人」，现在分开排。 */
.tx.tx-work{text-indent:0;text-align:center;font-size:21px;font-weight:700;letter-spacing:.06em;
  margin:30px 0 4px;color:#1d2733}
.tx.tx-author{text-indent:0;text-align:center;font-size:15px;line-height:1.9;margin:0 0 12px;
  color:#7a8699;letter-spacing:.04em}
.tx.tx-work + .tx.tx-author{margin-top:-2px}
.tx.tx-author + .tx.p-poem{margin-top:0}
.tx.tx-big{text-indent:0;text-align:center;font-size:40px;line-height:1.75;letter-spacing:.1em;
  margin:20px 0 24px}
.tx.tx-glyph{text-indent:0;text-align:center;font-size:34px;letter-spacing:.34em;margin:16px 0 22px}
/* 生字行是「本课要认/要写的字」的罗列，大字下再压一条粗横线像画表格，去掉下划线只留颜色 */
.tx.tx-glyph b.cx,.tx.tx-glyph i.cr{border-bottom:0}
/* 课文页页脚那排「会认/会写」的字：页底「本课字卡」已经带拼音列过一遍，这里再排成 34px
   大字等于同一批字印两遍，还把正文挤成配角（三上 7.1 一页古诗下面顶着一行 34px 生字）。
   整块字都落在本课字卡里、本节又有实质正文时降成小字行，字和点读都还在。 */
.tx.tx-glyph-sm{text-indent:0;text-align:left;font-size:16px;line-height:2;letter-spacing:.16em;
  margin:14px 0 20px;color:#5b6678}
.tx.tx-glyph-sm b.cx,.tx.tx-glyph-sm i.cr{border-bottom:0}
/* 降级后字只有 16px，顶上再压 5px 的 rt 会糊成一条线；拼音在页底「本课字卡」里有 */
.tx.tx-glyph-sm ruby rt{display:none}
.tx.tx-task{font-size:15.5px;color:#46536a;text-indent:0;background:#f7f9fc;
  border-left:3px solid #c9d5e6;padding:9px 15px;border-radius:0 6px 6px 0;margin:20px 0 10px}
.tx-note{margin:0 0 7px;font-size:12.5px;line-height:1.9;color:#8b95a7;text-indent:0}
.tx-note:last-child{margin-bottom:0}
/* 眉批/提示语不注音：教材上这类页边小字本来就没标拼音，12.5px 的字顶着 5px 的 rt
   只会糊成一团（一上园地「你能猜出这是什么吗？」） */
.tx-note ruby rt{display:none}
.tx-wrap .tx-note+.tx{margin-top:16px}
/* 教材栏目名（「识字加油站」「日积月累」…）：在 PDF 里与眉批同形（贴边小字），
   但它是这一栏的标题，压成灰小字就等于把园地的骨架抹掉了。用左侧蓝竖条还原。
   line-height 给到 2.6：一年级全册注音，rt 要占掉半个字高，1.7 会让拼音压在字上。 */
.tx-label{margin:26px 0 10px;padding-left:10px;border-left:3px solid #0b63b6;text-indent:0;
  font:600 15.5px/2.6 "Microsoft YaHei","PingFang SC",sans-serif;color:#0b63b6;letter-spacing:.02em}
.tx-label:first-child{margin-top:0}
/* 栏目名不带注音：教材上这行本来就没标拼音，而且 15.5px 的雅黑顶着 rt 会把拼音压进字里 */
.tx-label ruby rt{display:none}
.tx-wrap .tx-label+.tx{margin-top:4px}
/* 词表（园地「识字加油站」的词语、「日积月累」的成语、课程表…）。
   文本层只看见「一整行纯汉字」，按生字行排会被放大成 34px，一页撑四五行；教材上这是
   小字词表。字距收到 .04em、居中、允许按字断行，长度落在一屏内。 */
.tx-terms{text-indent:0;text-align:center;font-size:16px;line-height:2.0;letter-spacing:.04em;
  word-break:break-all;margin:12px 0 18px}
.tx-terms ruby rt{display:none}
/* 表格（课程表、笔画名称表、偏旁名称表）。
   文本层把这些版面按行吐出来，并段后会横向滚成一长串（「语文语文数学语文数学…」）；
   块里带 rows 的就按真表格排：列宽自适应、窄屏可横向滚动，不拆字。 */
.tx-table{width:100%;margin:16px 0 20px;border-collapse:collapse;font-size:15.5px;
  line-height:1.7;background:#fff;table-layout:auto}
.tx-table td{border:1px solid #e3e8f0;padding:7px 10px;text-align:center;
  vertical-align:middle;word-break:break-word}
.tx-table td:first-child{color:#5b6678;background:#f7f9fc;white-space:nowrap}
.tx-table tr:first-child td{color:#0b63b6;background:#eaf4fb;font-weight:600}
.tx-table-wrap{overflow-x:auto;margin:16px 0 20px}
.tx-table-wrap .tx-table{margin:0;min-width:520px}
/* 正文里的插图（从 PDF 单独抠出来的图像对象）。
   小图不放大——放大只是把低清图糊满屏幕，不如让它按原尺寸待着。 */
.tx-fig{margin:26px 0;text-align:center;text-indent:0}
.tx-fig img{max-width:min(100%,640px);height:auto;border-radius:10px;
  box-shadow:0 2px 10px rgba(20,30,50,.10);background:#fff}
@media print{
  .tx-fig{margin:14px 0}
  .tx-fig img{max-width:80%;max-height:150mm;break-inside:avoid}
}
/* 识字课词卡：书上是一组插图各挂一个词（一下 1.1 的四幅扇面），文本层只认「一行字」，
   于是同一排的「夏雨」「秋霜」被并成一块、又被 glyph 判据当生字行放大，出现一小一大一小。
   靠节里声明的 kind:"cards" 还原成卡片组；卡片里的词仍走 segs_html，注音与生字上色不变。 */
.tx-cards{margin:20px 0 26px;text-indent:0}
.tx-cards .cd-row{display:flex;justify-content:center;flex-wrap:wrap;gap:16px;margin:0 0 14px}
.tx-cards .cd-row:last-child{margin-bottom:0}
/* 定宽而不是 min-width：拼音长短会把卡片撑成不等宽（「秋霜」的 shuāng 比「夏雨」宽一截） */
.tx-cards .card{width:172px;box-sizing:border-box;flex:0 0 auto;padding:18px 12px 15px;
  background:#fcfcfe;border:1px solid #e6e8ee;
  border-radius:8px;text-align:center;font:400 30px/1.7 "Songti SC","Source Han Serif SC",SimSun,serif;
  color:#1c2430;letter-spacing:.12em;cursor:pointer;transition:background .15s,border-color .15s}
.tx-cards .card:hover{background:#f5f9fe;border-color:#cddcec}
.tx-cards .card ruby rt{font:400 .46em/1.2 "Microsoft YaHei",sans-serif;color:#6a7787;letter-spacing:0}
/* letter-spacing 会给最后一个字也留一份间距，居中时整词看着偏右，用负边距抵掉 */
.tx-cards .card ruby:last-child{margin-right:-.12em}
.tx-cards b.cx{font-weight:400;color:#bb3a2c;border-bottom:0}
.tx-cards i.cr{font-style:normal;color:#1f5fbf;border-bottom:0}

/* 对照原页：正文之后的折叠区，展开就是原来那几张整页扫描图 */
.orig{margin:36px 0 0;border-top:1px solid #e6e8ee;padding-top:18px}
.orig>summary{cursor:pointer;font-size:13.5px;color:#1f5fbf;list-style:none;display:flex;
  align-items:center;gap:8px;padding:5px 0;user-select:none}
.orig>summary::-webkit-details-marker{display:none}
.orig>summary::before{content:"▸";color:#9fb9dd;transition:transform .15s;display:inline-block}
.orig[open]>summary::before{transform:rotate(90deg)}
.orig>summary em{font-style:normal;color:#8b95a7;font-size:12.5px}
.orig .figs{padding:18px 0 4px}
/* 节级 no_figs（整页就是一幅画的节）：正文不插图，原页直接摊开当主视图。
   上方去掉那条分隔线，摘要行退成小字提示；打印时也保留（下面 @media print 覆盖）。 */
.orig.orig-main{margin:8px 0 0;border-top:0;padding-top:0}
.orig.orig-main>summary{font-size:12.5px;color:#9fb9dd}
/* 原页优先的节（body.pf）：整页图就是正文，不再有第二份文字视图。
   保底：万一还有文字块，一律不显示（读的是叠在图上的那层字）。 */
body.pf .tx-wrap{display:none}
/* 原页优先的节：整页图自己就是正文，不必再挂一条「对照教材原页」的标题行 */
body.pf .orig.orig-main>summary{display:none}
/* 标题与图之间默认留着 30(meta)+8(orig)+18(figs) 的空白，原页当正文时这一段太空，
   收紧到「标题—一行副信息—图」的常规间距；只在本类节生效，别的节页不动。 */
body.pf .sec-meta{margin-bottom:10px}
body.pf .orig.orig-main{margin-top:0}
body.pf .orig-main .figs{padding-top:2px}
/* 点图上任意一处 = 读这一页的文字（逐句念、念到哪句亮哪句） */
.orig-main figure.fig{position:relative;cursor:pointer}
/* 图自己也换成手形：READ_CSS 里 figure.fig img{cursor:zoom-in} 是给正文插图的，这里不放大 */
.orig-main figure.fig img{cursor:inherit}
.orig-main figure.fig::after{position:absolute;right:10px;top:10px;
  font-size:12px;line-height:1;padding:5px 8px;border-radius:999px;color:#1f5fbf;
  background:rgba(255,255,255,.86);border:1px solid rgba(31,95,191,.28);pointer-events:none}
/* 两种读法一个开关：点字（默认，点哪个字读哪个字）/ 通读（点哪都念这一页）。
   只切「谁接鼠标事件」与角标文案，图与文本层本身不动。 */
body.pf:not(.md-read) .orig-main figure.fig .tl,
body.pf:not(.md-read) .orig-main figure.fig .tl i{pointer-events:auto}
body.pf:not(.md-read) .orig-main figure.fig .tl i{cursor:pointer}
/* 点字模式下整页不接管点击，光标就别装成手形（否则点空白没反应像坏了） */
body.pf:not(.md-read) .orig-main figure.fig{cursor:default}
body.pf.md-read .orig-main figure.fig .tl,
body.pf.md-read .orig-main figure.fig .tl i{pointer-events:none}
/* 点字模式下扫过字块给一层淡底：告诉人这里能点，而不只是「一张画」 */
body.pf:not(.md-read) .orig-main figure.fig .tl i:hover{background:rgba(31,95,191,.13);
  outline:1px dashed rgba(31,95,191,.4);outline-offset:1px}
body.pf:not(.md-read) .orig-main figure.fig::after{content:"🔊 点字即读"}
body.pf.md-read .orig-main figure.fig::after{content:"🔊 点图通读"}
/* 普通节页（图文并排的插图）点单字时的黄底回执；原页优先的节不接单字点击 */
figure.has-tl .tl i .ch.hit{background:rgba(255,196,0,.6);border-radius:2px}
@media print{.orig-main figure.fig::after{display:none}}
@media print{
  .orig{display:none!important}
  .orig.orig-main{display:block!important}
  .orig.orig-main>summary{display:none}      /* 打印件不要折叠提示，只出图 */
  .tx-wrap{border:0;padding:0;box-shadow:none}
  .tx,.tx.p-poem,.tx.tx-big,.tx.tx-glyph,.tx.tx-work,.tx.tx-author{break-inside:avoid}
.tx-table-wrap,.tx-table{break-inside:avoid}
  .tx-cards,.tx-cards .cd-row,.tx-cards .card{break-inside:avoid}
}
"""

TX_JS = """<script>
(function(){
  var has=!!(window.speechSynthesis&&window.SpeechSynthesisUtterance);
  function speak(t,rate){ if(!has||!t) return; speechSynthesis.cancel();
    var u=new SpeechSynthesisUtterance(t); u.lang="zh-CN";
    u.rate=rate||0.92; speechSynthesis.speak(u); }
  /* 去掉 <em> 里的拼音再取文本：否则「朗读本课」会把注音一起念出来 */
  function plain(el){ if(!el) return "";
    var c=el.cloneNode(true);
    c.querySelectorAll("rt").forEach(function(x){ x.remove() });
    return (c.textContent||"").trim(); }
  var wrap=document.querySelector(".tx-wrap");
  if(wrap){
    wrap.addEventListener("click",function(ev){
      var r=ev.target.closest("ruby"), b=ev.target.closest("b.cx,i.cr"), p=ev.target.closest("p");
      if(r){ var ch=plain(r); if(ch) speak(ch,0.72); return; }
      if(b){ speak(plain(b),0.72); return; }
      /* 词卡：整张卡就是一个词，点空白也念整个词，不要只念一个字 */
      var c=ev.target.closest(".card");
      if(c){ var w=plain(c); if(w) speak(w,0.8); return; }
      if(p){ var t=plain(p); if(t) speak(t,0.9); }
    });
    wrap.style.cursor="default";
  }
})();
</script>"""


def fig_html(item: dict, pno: str) -> str:
    """正文里的一张插图。不写图注——教材图注已经作为 note 块在正文里了，
    这里再编一句是伪造原文。"""
    src = "img/" + item["file"]
    alt = f"教材第 {pno} 页插图"
    return (f'<figure class="tx-fig"><img src="{e(src)}" alt="{e(alt)}" loading="lazy"'
            f' decoding="async" width="{item.get("w") or ""}"'
            f' height="{item.get("h") or ""}"></figure>')


def merge_figs(blocks, pages):
    """把某一节各页的插图按 y 坐标插进正文块之间。

    只做「按阅读顺序就近」：某页的图落在哪两个块之间，就插在那两个块之间。
    """
    pend = []
    for pno in sorted(pages, key=int):
        seen = set()
        for it in pages[pno]:
            # PDF 里同一张图常被两个内容流各提一次，bbox 一模一样（一上语文园地一那两张
            # 「识字加油站」整块扇图/page_figs 全站 39 页各多一张）。同一个框只收一张。
            k = (round(it.get("x0") or 0, 1), round(it.get("y0") or 0, 1),
                 round(it.get("x1") or 0, 1), round(it.get("y1") or 0, 1))
            if k in seen:
                continue
            seen.add(k)
            pend.append((int(pno), it.get("y0") or 0, it))
    pend.sort(key=lambda t: (t[0], t[1]))
    out = []
    for b in blocks:
        bp, by = b.get("page"), b.get("y")
        while pend:
            fp, fy, it = pend[0]
            if fp < bp or (fp == bp and by is not None and fy < by):
                out.append({"kind": "_fig", "no": fp, "item": it})
                pend.pop(0)
            else:
                break
        out.append(b)
    for fp, fy, it in pend:
        out.append({"kind": "_fig", "no": fp, "item": it})
    return out


# ── 识字课词卡（图/词并列的版面）────────────────────────────────────────────
# 文本层只看见「一行字」，词卡页的并列关系它看不见：一下 1.1《春夏秋冬》四幅扇面各挂
# 一个词，PDF 把同排的「夏雨」「秋霜」聚成一块「夏雨秋霜」，又因为整行纯汉字满 4 字被判
# 成生字行（glyph），渲染出来就是一小一大一小三行。
# 不在通用判据上做文章：全站汉字行里的横向大间隙有 987 处，绝大多数是田字格示范、偏旁表
# 和词表，一刀切会把它们拆碎。改成节级显式声明——节里写 kind:"cards" 给出每行几张卡，
# 正文块里被这些词顺序拼出来的那几块让位给卡片，拼音沿用块里本来配好的 segs。
CARD_KINDS = ("body", "glyph", "big")


def cards_def(sec: dict):
    for b in sec.get("blocks") or []:
        if b.get("kind") == "cards":
            return b
    return None


def cards_plan(blocks, words, sec_no="?"):
    """按 words 顺序消费 blocks，返回 (被吃掉的块序号集合, 逐字 [(字, 拼音), ...])。

    要求整块覆盖：被吃的块一个汉字都不能剩，否则正文会留下半句。切不齐就报错——
    数据里写的词和正文块对不上时，宁可构建当场失败，也不要静默出一张错卡。
    """
    flat = []                       # [(块序号, 字, 拼音)]
    for i, b in enumerate(blocks):
        if b.get("kind") not in CARD_KINDS:
            continue
        for s, p in b.get("segs") or []:
            for ch in s:
                if not ch.isspace():
                    flat.append((i, ch, p))
    want = "".join(words)
    hit = None
    for i in range(len(flat) - len(want) + 1):
        if "".join(ch for _, ch, _ in flat[i:i + len(want)]) == want:
            hit = i
            break
    if hit is None:
        raise SystemExit(f"节 {sec_no}：cards 里写的词（{want}）在正文块里拼不出来")
    win = flat[hit:hit + len(want)]
    used = []
    for i, _, _ in win:
        if i not in used:
            used.append(i)
    for i in used:      # 整块覆盖：被吃的块首尾汉字都得落在窗口里
        idxs = [k for k, (j, _, _) in enumerate(flat) if j == i]
        if idxs[0] < hit or idxs[-1] >= hit + len(want):
            raise SystemExit(f"节 {sec_no}：cards 的边界切在第 {i} 块中间，该块还有字没进卡")
    return set(used), [(ch, p) for _, ch, p in win]


def cards_html(cd: dict, cells, ren=frozenset(), xie=frozenset()) -> str:
    rows, k = [], 0
    for row in cd["rows"]:
        box = []
        for w in row:
            seg, k = cells[k:k + len(w)], k + len(w)
            box.append(f'<div class="card">{segs_html(seg, ren, xie)}</div>')
        rows.append('<div class="cd-row">' + "".join(box) + "</div>")
    return '<div class="tx-cards">' + "".join(rows) + "</div>"


_TX_LABELS = frozenset("""
识字加油站 字词句运用 词句段运用 日积月累 书写提示 我的发现 展示台 交流平台
初试身手 习作例文 口语交际 快乐读书吧 阅读链接 资料袋 拓展活动 和大人一起读
语文园地 综合性学习 古诗词诵读 识字表 写字表 习作
""".split())
# 长的先比：「习作例文」要压过「习作」
_TX_LABEL_ORDER = sorted(_TX_LABELS, key=len, reverse=True)


def _tx_plain(b: dict) -> str:
    return "".join((s[0] if isinstance(s, (list, tuple)) else str(s))
                   for s in (b.get("segs") or []))


def _segs_cut(segs, n: int):
    """segs 前 n 个字符 / 其余。栏目名与提示语被文本层并成一块时要在这里劈开。"""
    head, tail, seen = [], [], 0
    for s in segs:
        t = s[0] if isinstance(s, (list, tuple)) else str(s)
        py = s[1] if isinstance(s, (list, tuple)) and len(s) > 1 else None
        left = n - seen
        if left >= len(t):
            head.append(s)
        elif left <= 0:
            tail.append(s)
        else:
            head.append([t[:left], py])
            tail.append([t[left:], py])
        seen += len(t)
    return head, tail


def tx_html(sec: dict) -> str:
    """一节 → 正文区 HTML；没有重建数据返回空串（页面维持纯图）。"""
    rec = _TX["secs"].get(sec["no"])
    if not rec:
        return ""
    ren, xie = _sec_chars(sec["no"])
    pages = _FIG["pages"]
    raw = list(rec.get("blocks") or [])
    cd = cards_def(sec)
    if cd:
        words = [w for row in cd["rows"] for w in row]
        used, cells = cards_plan(raw, words, sec["no"])
        first = min(used)
        anchor = raw[first]
        raw = [b for i, b in enumerate(raw) if i not in used]
        # 第一张卡落在原位置：图画按 (page, y) 归位，卡片组才不会跳到整页图后面
        raw.insert(first, {"kind": "_cards", "cd": cd, "cells": cells,
                           "page": anchor.get("page"), "y": anchor.get("y")})
    blocks = merge_figs(raw, {p: pages[str(p)] for p in (rec.get("pages") or [])
                              if str(p) in pages})
    if sec.get("no_figs"):
        # 节级声明：整页就是一幅画（入学教育、拼音单元的情境图、口语交际），
        # 正文再插一遍就与下方摊开的原页图重复两次。这类节正文只排字，图交给 orig_figs。
        blocks = [b for b in blocks if b["kind"] != "_fig"]
    if not blocks:      # 拼音单元这类页没有正文块，但插图还是得露出来
        return ""
    body_han = sum(len(HAN_CH.findall(b.get("t") or "")) for b in blocks
                   if b["kind"] in ("body", "poem"))
    out = []
    for b in blocks:
        k = b["kind"]
        if k == "_fig":
            out.append(fig_html(b["item"], b["no"]))
        elif k == "_cards":
            out.append(cards_html(b["cd"], b["cells"], ren, xie))
        elif k == "poem":
            body = "<br>".join(segs_html(ln, ren, xie) for ln in b["lines"])
            out.append(f'<p class="tx p-poem">{body}</p>')
        elif k == "work":
            # 诗题：原来混在生字条/正文里（「望天门山」被排成 34px，「鹿柴」整块丢失）
            out.append(f'<p class="tx tx-work">{segs_html(b["segs"], ren, xie)}</p>')
        elif k == "author":
            # 著者行「[唐]王维」：原来并进首句，读成「[唐]王维空山不见人」
            out.append(f'<p class="tx tx-author">{segs_html(b["segs"], ren, xie)}</p>')
        elif k == "note":
            # 教材栏目名（「识字加油站」「日积月累」这类）在文本层里与眉批同形——都是贴边的
            # 小字块，只能靠那 2~6 个字认。整块正好是栏目名就按栏目名排；栏目名后面还粘着
            # 提示语时（「字词句运用读一读，比一比。」）在栏目名末尾劈开，前段当栏目名。
            t = _tx_plain(b)
            body = t.lstrip(" 　\u3000")
            pad = len(t) - len(body)
            hit = next((L for L in _TX_LABEL_ORDER if body.startswith(L)), None)
            if hit and body[len(hit):].strip(" 　\u3000") == "":
                out.append(f'<p class="tx tx-label">{segs_html(b["segs"], ren, xie)}</p>')
            elif hit:
                head, tail = _segs_cut(b["segs"], pad + len(hit))
                out.append(f'<p class="tx tx-label">{segs_html(head, ren, xie)}</p>')
                out.append(f'<p class="tx-note">{segs_html(tail, ren, xie)}</p>')
            else:
                # keep_fw：小字词表（「白色　雪白　米白　奶白」）的词间隔是全角空格，
                # tidy 只对词表行保留它们，这里照原样落出来，不能当版面填充丢掉。
                out.append(f'<p class="tx-note">{segs_html(b["segs"], ren, xie, keep_fw=True)}</p>')
        elif k == "glyph":
            # 生字行：字之间本来就带着 PDF 的对齐空格，靠 letter-spacing 排，别留空格。
            # 但「整块字都在本课字卡里 + 本节有实质正文」的那种是课文页页脚的会认/会写条，
            # 页底字卡已经有同样一批字（还带拼音），这里再放大一遍就成了正文的对手。
            glyph_cls = "tx tx-glyph"
            if body_han >= 40:
                cjk = {c for c in (b.get("t") or "") if HAN_CH.match(c)}
                if cjk and cjk <= (ren | xie):
                    glyph_cls = "tx tx-glyph-sm"
            out.append(f'<p class="{glyph_cls}">{segs_html(b["segs"], ren, xie, True)}</p>')
        elif k == "table":
            # 表格块（见 gen_chn_text.table_marks）：rows 是「一排若干格」
            trs = []
            for row in (b.get("rows") or []):
                tds = "".join(f"<td>{html.escape(c)}</td>" if c else "<td></td>"
                              for c in row)
                trs.append(f"<tr>{tds}</tr>")
            out.append('<div class="tx-table-wrap"><table class="tx-table"><tbody>'
                       + "".join(trs) + "</tbody></table></div>")
        elif k == "terms":
            # 词表：园地里的词语/成语/课程表，按小字居中排，不进生字行那套 34px 大字
            out.append(f'<p class="tx-terms">{segs_html(b["segs"], ren, xie, keep_fw=True)}</p>')
        else:
            cls = {"body": "tx", "big": "tx tx-big", "glyph": "tx tx-glyph",
                   "terms": "tx-terms", "task": "tx tx-task"}.get(k, "tx")
            out.append(f'<p class="{cls}">{segs_html(b["segs"], ren, xie)}</p>')
    if not out:
        return ""
    return '<section class="tx-wrap">' + "".join(out) + "</section>"


def _mk_of(sec: dict) -> dict:
    """本课要标的字：{字: "r"（会认）/ "w"（会写）}，两表都收的字按会写算。"""
    rec = (_READ["chars"].get(sec.get("no"))
           or _READ["chars"].get((_nc(sec.get("chapter") or ""), _nt(sec.get("title") or "")))
           or {})
    if not rec or isinstance(rec, list):
        return {}
    out = {c: "r" for c, _ in (rec.get("ren") or [])}
    for c, _ in (rec.get("xie") or []):
        out[c] = "w"
    return out


def _mark_layer(alt: str, todo: dict, done: set) -> str:
    """把本课还没标过的生字，在这一页的字层上按字框描出来。

    一个字只标全课第一次出现的那个位置：标完就算，一页最多十来个色块，
    不把整段课文涂花。字层多半是逐字块（少数是词，如「摔跤」），
    块里按字符均分取位。
    """
    m = re.search(r"第\s*(\d+)\s*页", alt or "")
    if not m or not todo:
        return ""
    pg = _TL["pages"].get(m.group(1))
    if not pg:
        return ""
    out = []
    for ln in pg["lines"]:
        for r in ln["runs"]:
            if r.get("k") not in ("text", "title"):
                continue
            # 裁切框外的碎片（y 为负、或压出页底）不标：这类 run 常是页眉装饰的残留字，
            # 标上去会和正文里同一个字的首现抢位置，落在图外谁也看不见
            if r.get("y", 0) < 0 or r.get("y", 0) + r.get("h", 0) > 1.02:
                continue
            t = r.get("t") or ""
            n = len(t)
            if not n:
                continue
            w = r["w"] / n * 100
            for i, ch in enumerate(t):
                g = todo.get(ch)
                if not g or ch in done:
                    continue
                done.add(ch)
                out.append(f'<b class="{g}" style="left:{r["x"] * 100 + w * i:.2f}%;'
                           f'top:{r["y"] * 100:.2f}%;width:{w:.2f}%;'
                           f'height:{r["h"] * 100:.2f}%"></b>')
    if not out:
        return ""
    return '<span class="mk" aria-hidden="true">' + "".join(out) + "</span>"


def _is_drill_sec(sec: dict) -> bool:
    """园地、习作、口语交际、字表这些节不是课文页：整页是词表、田字格练习和表格，
    字层里同一个字会在练习题、描红格、词表里反复出现，按「首现」描圈只会套住词条、
    压在格子边甚至落在空白上（二上 7.r 的「饥饿／洗濑」那一页最明显）。这类节不描圈。
    """
    t = re.sub(r"^[：:]\s*", "", (sec.get("title") or "").strip())
    return any(t.startswith(x) for x in _TX_LABEL_ORDER)


def orig_figs(sec: dict) -> str:
    """原页扫描图 → 「对照教材原页」折叠区。图不删，从主体降为可展开的核对件。"""
    figs = [b for b in sec.get("blocks") or [] if b.get("kind") == "fig"]
    if not figs:
        return ""
    pages = []
    for b in figs:
        m = re.search(r"第\s*(\d+)\s*页", b.get("alt") or "")
        if m and m.group(1) not in pages:
            pages.append(m.group(1))
    label = "、".join(pages) if pages else ""
    tip = f'<em>第 {label} 页</em>' if label else ""
    inner = "\n".join(fig(b) for b in figs)
    if sec.get("no_figs"):
        # 这类节（整页即一幅画）正文不插图，原页就是主视图：直接摊开当正文。
        # 摘要行由 CSS 隐掉（整页就是原页，不必再写一条标题）。
        # 语文册在这一层上叠生字标记：会认青、会写朱，一字只标首次出现处。
        todo = {} if _is_drill_sec(sec) else _mk_of(sec)
        leg = ""
        if todo:
            done = set()
            hs = []
            for b in figs:
                mk = _mark_layer(b.get("alt", ""), todo, done)
                fh = fig(b)
                if mk:
                    k = fh.rfind("</figure>")
                    fh = fh[:k] + mk + fh[k:]
                hs.append(fh)
            inner = "\n".join(hs)
            n_r = sum(1 for c, g in todo.items() if c in done and g == "r")
            n_w = sum(1 for c, g in todo.items() if c in done and g == "w")
            left = len(todo) - len(done)
            if n_r or n_w:
                # 只有一本书里有哪种表就只写哪种：六上、六下的识字表没进数据层，
                # 写「会认 0 字」会被读成「本课没有要认的字」，不如不提。
                ps = []
                if n_r:
                    ps.append(f'<span><i class="r"></i>会认 {n_r} 字</span>')
                if n_w:
                    ps.append(f'<span><i class="w"></i>会写 {n_w} 字</span>')
                tail = f'<span>另有 {left} 字未在正文出现</span>' if left else ""
                leg = '<div class="mk-lg">' + "".join(ps) + tail + '</div>'
        return (f'<details class="orig orig-main" open><summary>教材原页{tip}</summary>'
                f'{leg}<div class="figs">{inner}</div></details>')
    return (f'<details class="orig"><summary>对照教材原页{tip}'
            f'<span style="color:#9fb9dd">（版式、插图、田字格都在原图里）</span></summary>'
            f'<div class="figs">{inner}</div></details>')


def raw(d):       return d["html"]


# ── 配套音频（小学英语）──────────────────────────────────────────────────────
# 音频条目不在内容层 JSON 里：它由 data/derived/en/<book>/audio_map.json 提供
# （scripts/en_audio_map.py 生成、en_audio_build.py 回填时长）。没有该文件的册
# 一个字节都不变——数学、语文、英语 g5b/g6b 的产物与以前逐字节一致。
_AU = {"map": None}
# 单元内最小单位的文案：英语册（人教/湘少）写「课时」——教材单位是 Unit → 课时，
# 首页册卡也写课时；数学/语文/高中是教材印刷的章·节，保持「节」。build() 开头按册切换。
_UN = {"w": "节",
       "go": "单元页：目标 / 知识点 / 跨册来龙去脉 →"}


def load_audio_map(book_id: str):
    p = ROOT / "data" / "derived" / "en" / book_id / "audio_map.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def audio_rows(sec) -> list:
    """这一节能放的音频：先按节号精确取（人教 A/B/C），没有再退到「整单元录音」（湘少）。

    只有 scope=unit 的条目能漂到节页；单词表/附录（vocab、apx）只在单元页摆，
    否则没配套音频的 Fun time / Story time 会挂上一条 Unit Vocabulary，看着像有音频。
    """
    amap = _AU["map"]
    if not amap:
        return []
    rows = (amap.get("sections") or {}).get(sec.get("no")) or []
    if rows:
        return [dict(r, scope="sec") for r in rows]
    m = re.match(r"^Unit\s*(\d+)\b", sec.get("chapter") or "")
    if m:
        rows = (amap.get("units") or {}).get("u" + m.group(1)) or []
        if rows and all(r.get("scope") == "unit" for r in rows):
            return [dict(r) for r in rows]
    return []


def _fmt_t(s) -> str:
    s = max(0, int(round(float(s or 0))))
    return f"{s // 60}:{s % 60:02d}"


def audio_label(r: dict) -> str:
    lb = r.get("label") or ""
    # 整单元录音加后缀，免得和「单词表」那一行混在一起分不清哪条是整段。
    # 初中英语的 Starter 单元标签是 `Starter Unit 1`，同样要加。
    # （`^Unit` 那条链本来只认小学的 `Unit 1`，初中 Starter 用 `Starter Unit 1`。）
    if r.get("scope") == "unit" and re.match(r"^(Starter )?Unit\s*\d+$", lb):
        return lb + " 整单元录音"
    # 单元页把本单元各课时的板块音轨也列进来，标签前加节号（1.1 A 1b），
    # 否则六条「A 1b / A 2a」分不清是哪一课时的；节页自己的按钮没有 group，不受影响。
    if r.get("group"):
        return f'{r["group"]} {lb}'
    return lb


def audio_html(rows, hint=None, lead="本课音频", dock=False) -> str:
    """一条音频条：上排分段按钮、下排共享播放条。rows 为空返回空串（不留空占位）。

    dock=True（节页专用）时多出一个喇叭按钮，AU_JS 会把整块搬进第一张教材图内，
    变成贴着课本图的浮层；无 JS 时它退化成标题下那条普通卡，功能不丢。
    """
    if not rows:
        return ""
    unit = rows[0].get("scope") == "unit"
    if hint is None:
        hint = ("整单元一条录音，含本单元各课时内容" if unit
                else "点板块播放，与教材音轨一一对应")
    parts = "".join(
        f'<button type="button" class="sa-p{" on" if i == 0 else ""}"'
        f' data-src="{e(r["file"])}" data-dur="{r.get("dur") or ""}">'
        f'{e(audio_label(r))}</button>' for i, r in enumerate(rows))
    tot = _fmt_t(rows[0].get("dur")) if rows[0].get("dur") else "0:00"
    head = ((f'<span class="sa-t">{e(lead)}</span>' if lead else "")
            + f'<span class="sa-hint">{e(hint)}</span>')
    fab = ('<button type="button" class="sa-fab" aria-expanded="false" aria-label="本课音频"'
           ' title="本课音频：点开播放条">'
           '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"'
           ' stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M4 9.2v5.6h3.6L13 19V5L7.6 9.2H4z"/>'
           '<path d="M16.4 8.6a4.8 4.8 0 0 1 0 6.8"/>'
           '<path d="M19 6.2a8.4 8.4 0 0 1 0 11.6"/></svg></button>')
    dock_attr = ' data-dock="fig"' if dock else ""
    return (f'<div class="sec-audio" data-audio{dock_attr}>'
            f'{fab if dock else ""}'
            f'<div class="sa-panel">'
            f'<div class="sa-head">{head}'
            f'<button type="button" class="sa-close" aria-label="收起播放条" title="收起">×</button></div>'
            f'<div class="sa-parts">{parts}</div>'
            f'<div class="sa-bar">'
            f'<button type="button" class="sa-play" aria-label="播放" title="播放 / 暂停">▶</button>'
            f'<div class="sa-track" role="slider" tabindex="0" aria-label="播放进度"'
            f' aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="sa-fill"></div></div>'
            f'<span class="sa-time">0:00 / {tot}</span>'
            f'<button type="button" class="sa-rate" title="切换播放速度">1.0×</button>'
            f'<button type="button" class="sa-loop" aria-pressed="false" title="单段循环">↻</button>'
            f'</div>'
            f'</div>'
            f'<audio preload="none" src="{e(rows[0]["file"])}"></audio>'
            f'</div>')


def audio_card(sec) -> str:
    """节页用的那条：有音频时输出贴图浮层（dock），没有配套音频返回空串。"""
    return audio_html(audio_rows(sec), dock=True)


def audio_css() -> str:
    return (TPL / "section_audio.css").read_text(encoding="utf-8")


AU_JS = """<script>
/* 节页配套音频：全页只有一个 <audio>，分段按钮只换 src；倍速/循环/断点续播按文件记。 */
(function(){
var box=document.querySelector('[data-audio]');if(!box)return;
var au=box.querySelector('audio'),parts=[].slice.call(box.querySelectorAll('.sa-p')),
    play=box.querySelector('.sa-play'),track=box.querySelector('.sa-track'),
    fill=box.querySelector('.sa-fill'),tm=box.querySelector('.sa-time'),
    rate=box.querySelector('.sa-rate'),loop=box.querySelector('.sa-loop');
/* ── A 形态：节页把这条搬进第一张教材图，变成贴着课本图的浮层 ──
   收起时只剩一个喇叭按钮；无 JS 时不动它，页面保持标题下那条完整卡。 */
(function(){
  var fig=document.querySelector('article figure.fig'),
      fab=box.querySelector('.sa-fab'),close=box.querySelector('.sa-close');
  function open(v){box.classList.toggle('open',v);if(fab)fab.setAttribute('aria-expanded',v?'true':'false')}
  if(!fig||box.getAttribute('data-dock')!=='fig')return;
  fig.classList.add('has-audio');
  fig.appendChild(box);                /* 搬进图内：跟图一起滚，不占正文高度 */
  box.classList.add('in-fig');
  if(fab)fab.addEventListener('click',function(){open(!box.classList.contains('open'))});
  if(close)close.addEventListener('click',function(){open(false)});
  /* 播放中把图滚出视口：缩成右上角胶囊，点它滚回这张图 */
  if('IntersectionObserver' in window){
    new IntersectionObserver(function(es){
      var vis=es[0].isIntersecting;
      box.classList.toggle('pill',!vis&&!au.paused);
      if(!vis)open(false);
    },{threshold:0.2}).observe(fig);
  }
  box.addEventListener('click',function(e){
    if(!box.classList.contains('pill'))return;
    if(e.target.closest('.sa-play'))return;
    fig.scrollIntoView({behavior:'smooth',block:'center'});
  },true);
})();
var RATES=[1,0.75,1.25,1.5],RLBL=['1.0×','0.75×','1.25×','1.5×'],ri=0,i=0,MEM='edu_au:';
function fmt(s){s=Math.max(0,Math.floor(s||0));return Math.floor(s/60)+':'+('0'+s%60).slice(-2)}
function cur(){return parts[i]||{dataset:{}}}
function dur(){var d=parseFloat(cur().dataset.dur);return d>0?d:(au.duration||0)}
function paint(){
  var d=au.duration||dur();
  fill.style.width=(d?Math.min(100,au.currentTime/d*100):0)+'%';
  tm.textContent=fmt(au.currentTime)+' / '+fmt(d);
  track.setAttribute('aria-valuenow',d?Math.round(au.currentTime/d*100):0);
}
function mem(k,v){try{
  if(v===undefined)return parseFloat(localStorage.getItem(MEM+k))||0;
  localStorage.setItem(MEM+k,String(v));
}catch(e){return 0}}
function icon(){play.textContent=au.paused?'▶':'❚❚';}
function load(n,autoplay){
  n=Math.max(0,Math.min(parts.length-1,n));
  var s=parts[n].dataset.src;
  if(au.getAttribute('src')!==s){
    i=n;au.src=s;
    parts.forEach(function(b,k){b.classList.toggle('on',k===n)});
    fill.style.width='0%';tm.textContent='0:00 / '+fmt(dur());
    var p=mem(s);
    au.load();                       /* 换板块必须显式重载：否则时间停在上一段的位置 */
    try{au.currentTime=0}catch(e){}
    au.addEventListener('loadedmetadata',function once(){
      au.removeEventListener('loadedmetadata',once);
      if(p>2&&p<(au.duration||0)-3)au.currentTime=p;
      paint();
    });
  }
  if(autoplay){var pr=au.play();if(pr&&pr.catch)pr.catch(function(){});}
  paint();
}
parts.forEach(function(b,k){b.addEventListener('click',function(){load(k,true)})});
play.addEventListener('click',function(){
  if(au.paused){load(i,true)}else{au.pause()}
});
au.addEventListener('play',function(){icon();box.classList.add('playing')});
au.addEventListener('pause',function(){icon();box.classList.remove('playing');box.classList.remove('pill')});
icon();
au.addEventListener('timeupdate',function(){
  paint();
  if(au.duration>0&&au.currentTime>1&&au.currentTime<au.duration-2)mem(cur().dataset.src,au.currentTime);
});
au.addEventListener('ended',function(){
  mem(cur().dataset.src,0);fill.style.width='0%';paint();icon();
  if(!au.loop){au.currentTime=0}
});
function seek(e){
  var r=track.getBoundingClientRect(),x=(e.touches?e.touches[0].clientX:e.clientX)-r.left;
  var p=Math.max(0,Math.min(1,x/r.width)),d=au.duration||dur();
  if(d){au.currentTime=p*d;paint()}
}
track.addEventListener('click',seek);
track.addEventListener('keydown',function(e){
  var d=au.duration||dur();if(!d)return;
  if(e.key==='ArrowRight'){au.currentTime=Math.min(d,au.currentTime+5);paint();e.preventDefault()}
  if(e.key==='ArrowLeft'){au.currentTime=Math.max(0,au.currentTime-5);paint();e.preventDefault()}
});
rate.addEventListener('click',function(){
  ri=(ri+1)%RATES.length;au.playbackRate=RATES[ri];rate.textContent=RLBL[ri];
});
loop.addEventListener('click',function(){
  au.loop=!au.loop;loop.setAttribute('aria-pressed',au.loop?'true':'false');
});
})();
</script>"""


RENDER = {
    "p": p_, "sub": sub, "h2": h2, "side": sg, "box": box, "concl": concl,
    "example": example, "hint": hint, "sol": sol, "fig": fig, "figrow": figrow,
    "interactive": interactive, "addl": addl, "addl_group": addl_group,
    "skill_group": skill_group, "note": note, "raw": raw,
}


def render_blocks(blocks) -> str:
    out = []
    for b in blocks:
        fn = RENDER.get(b["kind"])
        if fn is None:
            raise SystemExit(f"未知块类型 {b['kind']!r}，可用：{sorted(RENDER)}")
        out.append(fn(b))
    return "\n".join(out)


def extra_cards(sec: dict) -> str:
    """正文重建分支（语文）里 sec["blocks"] 的位置由 chn_figs 单独插回插图，不走整块渲染；
    但「内容拓展」入口卡、互动卡这类非图块得落在正文末尾、字卡之前，否则永远出不来。

    只认 addl / interactive 两类（其余块如低年级的 cards 在文本层册里本来就不渲染，
    保持原样不动）。没配这类块就返回空串——产物逐字节不变（数学/英语没有文本层，
    走 render_blocks(sec["blocks"]) 的原路，这里对它们无效）。
    """
    blks = [b for b in (sec.get("blocks") or [])
            if b.get("kind") in ("addl", "addl_group", "skill_group", "interactive")]
    return render_blocks(blks) if blks else ""


# ── 本单元导航（与册页互链）────────────────────────────────────────────────
def _unit_of(link: dict, no: str) -> str:
    """节号 → 单元 id。优先读桥里的 `section_to_unit`，没有就按 units 里的节号反查。

    英语那 21 册的 section_links.json 是早期版本，只写了 `units`、没写
    `section_to_unit`（数学那边两样都有），于是 unit_href / unit_nav 一直返回空串，
    课时页的「本单元 · 共 2 课时」整条不出现，课时页只能回首页。桥由
    gen_section_links.py 生成，这里不再依赖它必须含某个字段。
    """
    m = link.get("section_to_unit") or {}
    if str(no) in m:
        return m[str(no)]
    for uid, u in (link.get("units") or {}).items():
        for s in u.get("sections") or []:
            if str(s.get("no")) == str(no):
                return uid
    return ""


def unit_href(book: dict, sec: dict, out_dir: Path) -> str:
    """这一节所属「单元页」的链接；没有桥、或单元页不存在时返回空串。

    单元页 = 原来册级导航页的单元视图（单元目标、知识图谱、跨册链条、知识扩展、内容拓展…），
    现在也出一份在节页体系里（prim/<book>-unit.html），与节页同目录，点过去不掉出这套页面。
    """
    book_id = book["book_id"]
    link_p = derived_dir(book) / "section_links.json"
    if not link_p.exists():
        return ""
    link = json.loads(link_p.read_text(encoding="utf-8"))
    uid = _unit_of(link, sec["no"])
    if not uid:
        return ""
    # 册内页与节页同目录：output/web/prim|jr/math/<book>/（节页、单元页、册桥同册聚拢）
    book_dir = out_dir
    # 一单元一页优先（<book>/<uid>.html，与节页同目录同皮肤）：点单元名 = 打开那一页
    if (book_dir / f"{uid}.html").exists():
        return f"{uid}.html"
    if (book_dir / f"{book_id}-unit.html").exists():
        return f"{book_id}-unit.html?u={uid}"
    idx_p = ROOT / "output" / "web" / subj_seg(book) / subj_name(book) / book_id / "index.html"
    if not idx_p.exists():
        return ""
    return os.path.relpath(idx_p, out_dir).replace("\\", "/") + "?u=" + uid


def unit_nav(book: dict, sec: dict, out_dir: Path, addl_map: dict | None = None) -> str:
    """节页脚上的「本单元」条：回单元页看单元目标/知识点，或在同单元各节之间横跳。

    数据来自 data/derived/math/<book>/section_links.json —— 那张桥由
    scripts/gen_section_links.py 从「单元索引 + 节页数据」派生，两边互不加字段。
    没有桥的册（高中数学节页、节页还没做的册）返回空串，页面与以前完全一致。
    addl_map 与本单元条同源：有讲解的节在一行末尾挂「拓展 N」小签（纯标记）。
    """
    addl_map = addl_map or {}
    book_id = book["book_id"]
    link_p = derived_dir(book) / "section_links.json"
    if not link_p.exists():
        return ""
    link = json.loads(link_p.read_text(encoding="utf-8"))
    uid = _unit_of(link, sec["no"])
    u = (link.get("units") or {}).get(uid or "")
    href_book = unit_href(book, sec, out_dir)
    if not u or not href_book:
        return ""
    cur = f'{book_id}-{sec["no"].replace(".", "-")}.html'
    lis = []
    for s in u["sections"]:
        on = ' class="on"' if s["href"] == cur else ""
        pg = ""
        if s.get("pages"):
            a, b = s["pages"]
            pg = f'<em>教材 p{a}' + (f'–{b}' if b != a else "") + "</em>"
        ad = addl_map.get(s["no"])
        tag = f'<i class="ad-n">拓展 {ad["n"]}</i>' if ad else ""
        lis.append(f'<li><a href="{s["href"]}"{on}><span class="n">{e(s["no"])}</span>'
                   f'{e(s["title"])}{pg}{tag}</a></li>')
    no_cn = ""   # 教材印刷的单元号（六 / 七）与节页的「第八单元」不是一套编号，导航条里不显示，免得同屏两个编号
    # 生物一条单元里除节之外还有综合实践项目（4.6.p1）与单元小结（4.r），导航条的「共 N 节」只数节
    cnt = len(u["sections"])
    if book_id.startswith("bio-"):
        cnt = sum(1 for s in u["sections"] if not re.search(r"\.(?:r|p\d+)$", s["no"]))
    if len(u["sections"]) == 1:
        # 只有一个节的单元（如一上「观察物体」）：只留回单元页那一条，不摆一个只有自己的清单
        return f"""
<div class="unit-nav">
  <div class="un-h"><b>本单元 · {e(u["name"])}</b><span>教材里这一单元只有这 1 {_UN['w']}</span>
    <a class="un-go" href="{href_book}">{_UN['go']}</a></div>
</div>"""
    return f"""
<div class="unit-nav">
  <div class="un-h"><b>本单元 · {e(u["name"])}</b>
    <span>{no_cn + " · " if no_cn else ""}共 {cnt} {_UN['w']}</span>
    <a class="un-go" href="{href_book}">{_UN['go']}</a></div>
  <ol>{''.join(lis)}</ol>
</div>"""


# ── 骨架 ────────────────────────────────────────────────────────────────────
def shell(*, home_href, home_label, book_label, chapter_label, sec_label, sec_no,
          sec_title, meta, toc, body, footer="", nav="", chapter_href="",
          view_toggle=False, no_read=False, pf=False, sec_audio="",
          audio_js=False) -> str:
    toc_html = []
    for g in toc:
        em = f'<em>　{e(g["em"])}</em>' if g.get("em") else ""
        # 折叠着的单元看不到行尾签：组头自己报一句「有几讲内容拓展」，翻到任何一课都不至于以为内容丢了
        ad = (f'<i class="ch-ad" title="这一单元共 {g["adn"]} 讲内容拓展练习纸">'
              f'拓展 {g["adn"]}</i>') if g.get("adn") else ""
        # 当前所在的这一章：组头也做成到单元页的入口（其余章组头保持纯文字，免得处处可点）
        cur = bool(chapter_href) and any(
            it.get("on") or any(k.get("on") for k in (it.get("legacy_children") or []))
            for it in g["items"])
        if cur:
            head = (f'<summary class="ch"><span class="ch-mark" aria-hidden="true"></span>'
                    f'<a href="{chapter_href}"'
                    f' title="看本单元的单元目标、知识图谱、跨册来龙去脉">{e(g["ch"])} ↗</a>{ad}{em}</summary>')
        else:
            head = (f'<summary class="ch"><span class="ch-mark" aria-hidden="true"></span>'
                    f'<span class="ch-label">{e(g["ch"])}</span>{ad}{em}</summary>')
        links = []
        for it in g["items"]:
            cls = ' class="on"' if it.get("on") else ""
            href = it.get("href", "#")
            row = f'<a href="{href}"{cls}><span class="n">{e(it["no"])}</span>{e(it["title"])}</a>'
            ad = it.get("addl")
            if ad:
                # 签是可点的第二枚链接：直接开那一课的练习题纸（带 ?v=sec 进「按课」那套目录）
                base, _, frag = (ad["src"] or "").partition("#")
                frag = frag or ad.get("frag") or ""
                ahref = html.escape(
                    _safe_internal_src(base or "addl-print.html", "toc_addl") + "?v=sec"
                    + (("#" + frag) if frag else ""), quote=True)
                row = (f'<div class="toc-row">{row}'
                       f'<a class="toc-adn" href="{ahref}" target="_blank" rel="noopener"'
                       f' title="这一课挂 {ad["n"]} 讲内容拓展练习纸，点开直接看那一课">'
                       f'拓展<b>{ad["n"]}</b></a></div>')
            kids = it.get("legacy_children") or []
            if kids:
                # 旧版对照是参考页，默认收在主课时里；点主课时旁边的小三角才展开
                sub = []
                for kd in kids:
                    kcls = ' class="on"' if kd.get("on") else ""
                    sub.append(f'<a href="{e(kd.get("href", "#"))}"{kcls}>'
                               f'<span class="n">{e(kd["no"])}</span>{e(kd["title"])}</a>')
                op = " open" if any(kd.get("on") for kd in kids) else ""
                row = (f'<div class="toc-item has-leg">{row}'
                       f'<details class="leg"{op}><summary class="leg-tog"'
                       f' title="旧版对照（参考），点开或收起"></summary>'
                       f'<div class="leg-sub">{"".join(sub)}</div></details></div>')
            links.append(row)
        toc_html.append(f'<details class="grp{" open" if cur else ""}"{" open" if cur else ""}>'
                        f'{head}<div class="ubody">{"".join(links)}</div></details>')
    # 顶栏章节名：能点就点，右边挂一个小「单元页」标记，一眼看出点进去不是本节内容
    ch_html = (f'<a class="unit-link" href="{chapter_href}"'
               f' title="看本单元的单元目标、知识图谱、跨册来龙去脉">{e(chapter_label)}'
               f'<span class="ul-i">单元页 ↗</span></a>' if chapter_href else e(chapter_label))
    # 「显示文字」是核对字层对齐用的开发态：原页优先的节没有文字块可描，也不给学生出这个按钮
    tl_btn = ('<button class="tl-btn tl-main" type="button" aria-pressed="false" '
              'title="把这一页的文字描出来，核对文本层与图片是否对齐">显示文字</button>'
              if _TL["pages"] and not view_toggle and not no_read else "")
    # 第三层（只有语文册注入）：点读开关 + 朗读按钮。_READ 关闭（数学等科目）时一个都不出，
    # 否则重建数学节页会得到一个没有任何脚本绑定的死「点读」按钮。
    play_lbl = "朗读整课" if view_toggle else "朗读本课"
    rd_btn = ""
    if _READ["on"] and not no_read:
        if not view_toggle:      # 原页优先的节不留「点读」开关：图上点字默认就生效
            rd_btn += ('<button class="rd-btn tl-btn" type="button" aria-pressed="false" '
                       'title="打开后点图上任意一个字/拼音听读音">点读</button>')
        rd_btn += (f'<button class="play-btn tl-btn" type="button" aria-pressed="false" '
                   f'data-lbl="{play_lbl}" title="从第一行起逐行朗读，读到哪行点亮哪行">'
                   f'{play_lbl}</button>')
    # 原页优先的节：顶栏只留一个「点字 / 通读」开关（两态切换），原页就是正文，不再有文字视图
    vw_btn = ""
    md_btn = ('<button class="tl-btn md-btn" type="button" aria-pressed="false" '
              'title="点字模式：点哪个字读哪个字；切到通读模式，点图上任意一处念这一页">点字</button>'
              if view_toggle and not no_read else "")
    lb_html = ('<div id="lb" role="dialog" aria-label="看图"><img alt="">'
               '<span class="lb-hint">滚轮缩放 · 点空白处或按 Esc 关闭</span></div>'
               if _READ["on"] and not no_read else "")
    read_js = READ_JS if (_READ["on"] and not no_read) else ""
    tx_js = TX_JS if (_TX["secs"] and not no_read) else ""
    tl_js = """<script>
(function(){var b=document.querySelector(".tl-main");if(!b)return;
function set(v){document.body.classList.toggle("tl-show",v);b.setAttribute("aria-pressed",v?"true":"false");
b.textContent=v?"隐藏文字":"显示文字";try{localStorage.setItem("edu_tl",v?"1":"0")}catch(e){}}
var on=false;try{on=localStorage.getItem("edu_tl")==="1"}catch(e){}
if(location.search.indexOf("tl=1")>=0||location.hash==="#tl")on=true;
set(on);b.onclick=function(){set(!document.body.classList.contains("tl-show"))};
/* 把过宽的文字压回 PDF 的框：系统字体比教材字体宽，不收一下会互相压字。
   框宽本身已经是「到下一个字的距离」（含字距），所以这里只管压缩，不再拉字距。 */
function fit(){document.querySelectorAll(".tl i").forEach(function(el){
  var t=el.firstElementChild;if(!t)return;
  t.style.transform="";
  var target=el.clientWidth,nat=t.getBoundingClientRect().width;
  if(nat>target+0.5&&nat>0){t.style.transform="scaleX("+(target/nat).toFixed(4)+")";}
});}
fit();
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(fit);}
window.addEventListener("resize",function(){fit();});
})();
</script>""" if _TL["pages"] else ""
    vw_js = ""
    # 点字 / 通读：只切「谁接图上点击」与角标文案，状态记在 localStorage，翻页不丢
    md_js = """<script>
(function(){var b=document.querySelector(".md-btn");if(!b)return;
function set(read){document.body.classList.toggle("md-read",read);
b.setAttribute("aria-pressed",read?"true":"false");
b.textContent=read?"通读":"点字";
b.title=read?"通读模式：点图上任意一处，从这一页第一句念到最后一句"
            :"点字模式：点哪个字读哪个字，点句内空白读整句";
try{localStorage.setItem("edu_md",read?"1":"0")}catch(e){}}
var on=false;try{on=localStorage.getItem("edu_md")==="1"}catch(e){}
/* 链接里可以直接指定：#tong 进通读、#zi 进点字（分享、验收截图用得上） */
if(location.hash==="#tong"||location.search.indexOf("md=read")>=0)on=true;
if(location.hash==="#zi"||location.search.indexOf("md=zi")>=0)on=false;
set(on);b.onclick=function(){set(!document.body.classList.contains("md-read"));};
})();
</script>""" if (view_toggle and not no_read) else ""
    cls_body = " ".join(x for x in ("pf" if pf else "", "nr" if no_read else "") if x)
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(sec_no)} {e(sec_title)} · {e(book_label)} · EduAtlas</title>
@@CSS@@</head><body{' class="' + cls_body + '"' if cls_body else ''}>
<div class="topbar"><div class="in"><b><a href="{home_href}">{e(home_label)}</a></b><span>{e(book_label)}</span>
<span style="color:#c9c9d0">/</span><span>{ch_html}</span>
<div class="right">{vw_btn}{md_btn}{tl_btn}{rd_btn}<button class="print-btn" type="button" onclick="window.print()">打印本课时</button>{e(sec_label)}</div></div></div>
<div class="wrap">
<nav class="toc">{''.join(toc_html)}</nav>
<article>
<h1 class="sec"><span class="num">{e(sec_no)}</span>{e(sec_title)}</h1>
<div class="sec-meta">{e(meta)}</div>
{sec_audio}
{body}
{nav}
</article>
</div>
{f'<div class="page-note">{footer}</div>' if footer else ''}
{lb_html}
{tl_js}
{read_js}
{tx_js}
{vw_js}
{md_js}{(sec_audio or audio_js) and AU_JS or ""}
</body></html>
"""


def addl_map_of(book: dict) -> dict:
    """{节号: {"n": 讲数, "src": 练习纸, "frag": 首讲 id}}——有内容拓展练习纸的课。

    唯一来源是本册内容层里该节的 addl / addl_group 块（讲数 = topics 条数），不另读
    addl_lessons.json：卡片与签必须指向同一批讲，两处各算一次迟早打架。
    节页左栏（本文件）与册桥 / 单元页左栏（build_chn_web.py）共用这一份，
    三处签因此永远同数。
    """
    out = {}
    for s in book["sections"]:
        for b in (s.get("blocks") or []):
            if not isinstance(b, dict) or b.get("kind") not in ("addl", "addl_group"):
                continue
            ts = b.get("topics") or []
            out[s["no"]] = {
                "n": len(ts) or 1,
                "src": b.get("src") or "addl-print.html",
                "frag": (ts[0].get("id") if ts and ts[0].get("id") else ""),
            }
    return out


def group_legacy(items: list) -> list:
    """把标了 legacy 的旧版对照页挂到它的主课时（parent）下面，主课时不单列成新课。

    返回的主课时项多一个 legacy_children 列表；旧版页是参考页，左栏默认收在主课时里，
    只有点主课时旁边的小三角才展开（section_page.shell 与 build_chn_web.sections_toc 共用）。
    """
    out = []
    for it in items:
        if not it.get("legacy"):
            out.append({**it, "legacy_children": []})
    idx = {it.get("no"): it for it in out}
    for it in items:
        if it.get("legacy"):
            par = idx.get(it.get("parent"))
            if par is not None:
                par["legacy_children"].append(it)
    return out


def toc_for(book: dict, fname: str, addl_map: dict | None = None) -> list:
    """左栏高亮跟着「正在渲染的这一页」走，不靠人工在 JSON 里写 on。

    内容层只写目录结构；哪一项是当前页由渲染器按文件名判断，避免每加一节就要
    回头去改上一节的 on 标记（漏改就会出现两个高亮或没有高亮）。
    addl_map 只把「这一课挂几讲」带进目录项，没有讲解的课不带这个键。
    """
    addl_map = addl_map or {}
    out = []
    for g in book["toc"]:
        items = [{**it, "on": it.get("href") == fname, "addl": addl_map.get(it.get("no") or "")}
                 for it in g["items"]]
        # 组头也报一次：折叠着的单元看不到行尾签，组名旁边得能看出「这一单元有几讲」
        adn = sum((it["addl"] or {}).get("n", 0) for it in items)
        out.append({**g, "items": group_legacy(items), "adn": adn})
    return out


def build(book: dict, only: str | None = None) -> list[Path]:
    patch = book.get("patch") or PATCHES[book["subject_stage"]]
    css_base = css_for(patch)
    css_extra = ""
    pages = load_textlayer(book["book_id"])
    _TL["pages"] = pages
    # 第三层的开关就是「这一册有没有文本层」：语文有、数学没有，
    # 数学页连 READ_CSS 都不拼，产物与以前逐字节一致。
    _READ["on"] = bool(pages)
    _READ["chars"] = load_chars(book) if pages else {}
    _TX["secs"] = load_text_blocks(book["book_id"]) if pages else {}
    _FIG["pages"] = load_page_figs(book["book_id"]) if pages else {}
    if pages:
        # 整册都不点读（三–六年级）：点读/看放大/正文重建样式的字节全省掉
        _all_nr = bool(book["sections"]) and all(x.get("no_read") for x in book["sections"])
        css_extra = (TL_CSS + (READ_CSS_STATIC if _all_nr else READ_CSS) + MK_CSS
                     + ("" if _all_nr else TX_CSS))
    out_dir = ROOT / book.get("out_dir", f"output/web/prim/math/{book['book_id']}")
    out_dir.mkdir(parents=True, exist_ok=True)
    # 配套音频：只有 data/derived/en/<book>/audio_map.json 存在才生效（小学英语 12 册），
    # 没有就整块不拼，别的学科页面一个字节都不变
    # 历史整册就一套连续课号（第1课…第24课），教材单位是「课」，不是「节」
    _UN["w"] = "课时" if book["book_id"].startswith("en-") else (
        "课" if book["book_id"].startswith("hist-") else "节")
    if book["book_id"].startswith("en-"):
        # 英语单元页摆的是单元目标、词表、句型、课时清单与教材原页，没有数学那种「跨册来龙去脉」
        _UN["go"] = "单元页：目标 / 词表 / 课时清单 →"
    _AU["map"] = load_audio_map(book["book_id"])
    # 音频样式 6.8KB：原来每页各内联一份，有声册的课时页共有 700 多页，等于白烧 4.5 MB。
    # 标了 ext_css 的册（英语 28 册）改成同目录 ../_audio.css 外链，浏览器跨页缓存；
    # 没标的外链学科（语文数学）本来就没有 audio_map，下面的 else 分支一个字节不变。
    audio_css_txt = (TPL / "section_audio.css").read_text(encoding="utf-8") if _AU["map"] else ""
    # 基础样式（导航、版心、卡片那 33KB）抽成外链：它按学段是同一份补丁，
    # 12 册每册每页各内联一遍太浪费，浏览器还能对它做一次缓存。
    # 只有内容层里标了 ext_css 的册才走外链，其余学科产物一个字节不变。
    if book.get("ext_css"):
        # 三个外链 CSS 都按 LF 落盘（newline="\n"）：Windows 上不写这一项会出 CRLF，
        # 与仓库里其余文件不同换行，`git diff` 看不出、交叉平台一比就全是差异。
        (out_dir.parent / "_base.css").write_text(css_base, encoding="utf-8", newline="\n")
        css = '<link rel="stylesheet" href="../_base.css">'
        # 无声册（高中 7 册、小学四册下册）不引这一份，省掉 6.8KB
        if audio_css_txt:
            (out_dir.parent / "_audio.css").write_text(audio_css_txt, encoding="utf-8", newline="\n")
            css += '<link rel="stylesheet" href="../_audio.css">'
        if css_extra:
            css += f"<style>{css_extra}</style>"
    else:
        css = f"<style>{css_base}{css_extra}{audio_css_txt}</style>"
    # 图在页面里写成相对本册目录的路径，`_img()` 要按同一处去找同名 .webp
    _IMG["dir"] = out_dir
    # 有练习题纸的课：报「本课挂几讲」，左栏课时行尾与页底「本单元」条各挂一枚签。
    # 唯一来源见 addl_map_of()：本册内容层里该节的 addl / addl_group 块，
    # 册桥与单元页左栏读的是同一份。
    addl_map = addl_map_of(book)
    written = []
    for sec in book["sections"]:
        if only and sec["no"] != only:
            continue
        fname = f'{book["book_id"]}-{sec["no"].replace(".", "-")}.html'
        # 节号：历史整册课号连续（1…24），标题栏要写「第16课」而不是光一个 16（会被当成页码），
        # 所以章节数据里可以另给 num；没给就沿用原来的口径。汇总页不占课时号，与左栏一致。
        num = sec.get("num") or ("◆" if sec["no"].endswith(".r") else sec["no"])
        tx = tx_html(sec)
        pf = bool(sec.get("no_figs"))
        nr = bool(sec.get("no_read"))
        # 原页优先的节即使没有文字重建数据（拼音页正文就是字母，文字块为空）也走原页分支，
        # 否则会落进「正文直接摆图」的老路：没有字层、没有通读、点字也就不成立。
        if tx or pf:
            # 有正文重建数据：文字在前、原页扫图收进「对照教材原页」，字卡照旧在最后
            # 原页优先的节（整页就是一幅画）：原页就是正文，文字正文块不再输出，只留图上字层供点字/通读
            body = ((orig_figs(sec) if pf else tx + orig_figs(sec))
                    + extra_cards(sec) + char_cards(sec, plain=nr))
        else:
            body = _img_html(render_blocks(sec["blocks"])) + char_cards(sec)
        page = shell(
            home_href=book.get("home_href", "#"),
            home_label=book["home_label"],
            book_label=book["book_label"],
            chapter_label=sec["chapter"],
            sec_label=f'{num} {sec["title"]}',
            sec_no=num, sec_title=sec["title"],
            meta=sec["meta"], toc=toc_for(book, fname, addl_map), body=body,
            footer=sec.get("footer", book.get("footer", "")),
            nav=unit_nav(book, sec, out_dir, addl_map),
            chapter_href=unit_href(book, sec, out_dir),
            view_toggle=pf and not nr, no_read=nr, pf=pf,
            sec_audio=audio_card(sec),
        ).replace("@@CSS@@", css)
        path = out_dir / fname
        # 英语三学段（prim/en、jr/en、hs/en）、初中语文（jr/chn）与小学数学（prim/math）
        # 的页图写死尺寸、第二张起懒加载；小学语文维持原输出，等排期再做。
        rel = str(out_dir).replace("\\", "/")
        if "/en/" in rel or "/jr/chn/" in rel or "/prim/math/" in rel:
            page = img_attrs(page, out_dir)
        # 互动课件页内抽屉：只有本节真渲染了 interactive 卡才注入，无互动的节产物逐字节不变。
        if 'js-iv-card' in page:
            page = page.replace("</body>", IV_BLOCK + "\n</body>", 1)
        # 页面与 _base.css 同一口径：写盘一律 LF（Windows 的 text 模式默认会把 \n 翻成 CRLF，
        # 一重出就把整文件换行全变、diff 里看不出真正的改动）。
        path.write_text(page, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    book_id, only = argv[1], (argv[2] if len(argv) > 2 else None)
    # 手写稿优先（人工校对过的那几节），没有才用抽取器出的 .auto.json
    cand = [ROOT / "data/sections" / f"{book_id}.json",
            ROOT / "data/sections" / f"{book_id}.auto.json"]
    src = next((p for p in cand if p.exists()), None)
    if src is None:
        raise SystemExit(f"缺内容层：data/sections/{book_id}.json")
    book = json.loads(src.read_text(encoding="utf-8"))
    for path in build(book, only):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv)
