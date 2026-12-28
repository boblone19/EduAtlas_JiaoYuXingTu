# 把老册页迁进节页体系：操作清单

> 适用：**已经有节页的一册**（`data/sections/<book>.json` + `output/web/prim/math/<book>/<book>-<no>.html` 都在），
> 但老的册级单元导航页（`output/web/math/<book>/index.html`）还挂着、还在册架上被点。
>
> 目标：那一册的单元内容（单元目标 / 知识点 / 跨册链条 / 同一域 / 知识图谱 / 知识扩展 / 内容拓展 / 器材 / 口算）
> 全部落在节页同类目录里，节页顶栏点「第一单元 …」就能打开它，老的 `math/<book>/index.html` **可以删掉**，
> 而且重建不会把它复活。
>
> 一句话口径：**不物化合并数据，只加一张桥；单元视图一单元一页；左栏与节页同一份。**
> 规则与原因写在 `docs/section-page-template.md` 末尾「册页 ↔ 节页：桥文件」与「融合后的入口」两节，本文件只讲怎么跑。
>
> **现状（2026-12-25）**：
> - `math-g3a`（三上）：9 单元 / 27 节 / 0 未匹配 / 0 断链；老 `math/math-g3a/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g1a`（一上）：7 单元（含「数学游戏」）/ 19 节 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g1a/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g1b`（一下）：8 单元（含「欢乐购物街」）/ 28 节 / 63 张图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g1b/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g2a`（二上）：8 单元（含「校园小导游」「身体上的尺子」两个综合实践）/ 33 节 / 68 张图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g2a/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g2b`（二下）：7 单元（含「时间在哪里」「数学连环画」两个综合实践）/ 43 节 / 62 张图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g2b/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g3b`（三下）：8 单元（含「年、月、日的秘密」这个 no_cn 单元）/ 48 节 / 57 张图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g3b/index.html` 已删，目录只剩 `addl-print.html`。
> - `math-g4a`（四上）：9 单元 / 23 节 / 67 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g4a/index.html` 已删。
> - `math-g4b`（四下）：11 单元（含「营养午餐」这个 no_cn 单元）/ 27 节 / 115 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g4b/index.html` 已删。
> - `math-g5a`（五上）：9 单元（含「有趣的密铺」这个 no_cn 单元）/ 29 节 / 120 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g5a/index.html` 已删，`math/index.html` 里两张专题卡（旋转 / 转一转）已改指节页与单元页。
> - `math-g5b`（五下）：11 单元（含「探索图形」「怎样通知最快」两个 practice 单元）/ 32 节 / 122 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g5b/index.html` 已删，`math/index.html` 里「展示网」专题卡已改指 3.1 节页。
> - `math-g6a`（六上）：9 单元（含「生活中的负数」「体育中的数学」「水是生命之源」三个 practice 单元）/ 27 节 / 121 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g6a/index.html` 已删，`math/index.html` 里「拼一拼·圆的面积」专题卡已改指 4.3 节页。
> - `math-g6b`（六下）：8 单元（含「生活与百分数」「自行车里的数学」两个 practice 单元）/ 29 节 / 116 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g6b/index.html` 已删，`math/index.html` 里「卷一卷 / 切拼 / 倒三次」三张专题卡已改指 3.1 / 3.3 / 3.5 节页。
> - `math-g7a`（七上）：6 章 / 17 节 / 194 页图 / 0 未匹配 / 闸门 0 错 0 警；落 `output/web/jr/math/math-g7a/`，老 `math/math-g7a/index.html` 已删（目录已空）。
> - `math-g7b`（七下）：6 章 / 20 节 / 193 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g7b/index.html` 已删。
> - `math-g8a`（八上）：6 章 / 21 节 / 175 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g8a/index.html` 已删。
> - `math-g8b`（八下）：6 章 / 20 节 / 197 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g8b/index.html` 已删。
> - `math-g9a`（九上）：6 章 / 20 节 / 178 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g9a/index.html` 已删。
> - `math-g9b`（九下）：4 章 / 10 节 / 113 页图 / 0 未匹配 / 闸门 0 错 0 警；老 `math/math-g9b/index.html` 已删。
> - `math-g9b-hn`（九下·湘教版节选）：2 章 / 4 节 / 26 页图 / 0 未匹配 / 闸门 0 错 0 警；只收人教缺的 3.2「直棱柱、圆锥的侧面展开图」与第 4 章「概率」，老 `math/math-g9b-hn/index.html` 已删，`math/index.html` 末尾那条借册说明与 `search.html` 已改指 `jr/math/math-g9b-hn/math-g9b-hn-unit.html`。
>
- `chn-g1a`（语文一上）：10 组 / 49 课 / 109 页图 / 闸门 0 错 0 警；落 `output/web/prim/chn/chn-g1a/`，老 `chn/chn-g1a/index.html` 已删，该目录已整体删除（`addl-print.html` 归位到 `prim/chn/chn-g1a/`，D-609）。
  **语文口径**（与数学不同的三处，写进脚本，不再临时判断）：
  1. **一课一页**：语文是「课」为单位，节号取「单元号.课序」（`1.1`…`1.4`），语文园地固定 `X.r`、快乐读书吧 `X.b`、
     入学教育 `0.x`、附录 `9.x`；单元号跟教材单元号走（`第一单元` → `1`），不跟「第几个组」的序号。
  2. **老页不是「单元聚合视图」，而是「一课五页签」**：所以不做数学那种「单元页=整单元视图」的重写，
     而是把老册页整体改造成册桥 `/uN.html`（`build_chn_web.py`）：左栏换成节页那份静态目录、
     注入 `__SIDE_STATIC=1` 让老 SideNav 不再画第二套目录、注入 `__DEF_L` 让开屏落在该单元第一课、
     5 个扩展页签（想一想 / 玩一玩 / 辨一辨 / 知识扩展 / 内容拓展）原样保留。
  3. **面包屑与纸色要跟节页同一套**：品牌「小学语文」、版别「人教版 · 一年级上册」、当前项为该单元名；
     节页少一个「1.1」课号，单元页标题用 `#l-title::before` 补上，两页标题口径一致。

- `chn-g1b`（语文一下）：9 单元 / 40 课 / 119 页图 / 闸门 0 错 0 警；落 `output/web/prim/chn/chn-g1b/`，老 `chn/chn-g1b/index.html` 已删，该目录已整体删除（`addl-print.html` 归位到 `prim/chn/chn-g1b/`，D-609）；册卡、门户、`chnmap.html` 均改指 `prim/chn/chn-g1b/chn-g1b-unit.html`。
  **一下补到的两处壳层对齐**（`build_chn_web.py` 的 `UNIT_TOC_SKIN`，后续语文册通用）：
  1. **左栏 `▸` 与 `.ch` 必须整条复位**：老册页 CSS 里 `.ch` 是「生字卡」样式（`display:inline-flex; flex-direction:column`），
     与节页左栏组头共用同一个类名，只压 background/border 不够——组头会变成「◎ 粗蓝大标 + 课数折行」。
     复位要写全 `flex-direction:row`、`.ch{width:auto}`、`.grp{font`/`color`/`::before` 全清、`.ch-mark::before` 用真字符 `▸`；
     另注意样式串若是 Python 普通字符串，`content:"\25B8"` 会被当八进制转义成 `□B8`，要写 `\u25B8`。
  2. **课号颜色跟着标题走**：`#l-title::before` 里补的课号原为 `#9a9aa2`，节页是整行蓝，改成 `var(--blue)`；
     老册页顶栏的「错题 N 道」气泡（`.wb-slot`）在节页上没有，单元页/册桥统一收掉，两页之间切不再跳。

> **语文 12 册全部完成（`chn-g1a`–`chn-g6b`）**：`output/web/chn/` 下 10 个语文册目录已整体删除（`addl-print.html` 随 D-609 归位；目录内 `index.html` 早已清零），只剩顶层 `index.html`（待退役）与 `chars.html`（字词索引，保留）；
> 产物统一落 `output/web/prim/chn/<book>/`（节页 `<book>-<no>.html`、`uN.html`、`<book>-unit.html`、`addl-print.html`、扁平 `img/`）。
>
> | 册 | 单元 | 课 | 页图 | 闸门 |
> | --- | --- | --- | --- | --- |
> | `chn-g1a` | 10 | 49 | 109 | 0 错 0 警 |
> | `chn-g1b` | 9 | 40 | 119 | 0 错 0 警 |
> | `chn-g2a` | 8 | 36 | 104 | 0 错 0 警 |
> | `chn-g2b` | 8 | 37 | 109 | 0 错 0 警 |
> | `chn-g3a` | 8 | 46 | 106 | 0 错 0 警 |
> | `chn-g3b` | 8 | 46 | 108 | 0 错 0 警 |
> | `chn-g4a` | 8 | 47 | 119 | 0 错 0 警 |
> | `chn-g4b` | 8 | 47 | 134 | 0 错 0 警 |
> | `chn-g5a` | 8 | 44 | 111 | 0 错 0 警 |
> | `chn-g5b` | 8 | 44 | 116 | 0 错 0 警 |
> | `chn-g6a` | 8 | 45 | 123 | 0 错 0 警 |
> | `chn-g6b` | 7 | 43 | 119 | 0 错 0 警 |
>
> **语文批量链路（10 册通用，`gen_chn_pages.py` 的 `BOOKS` 一条一册，读 `toc.json` 的 `page/page_end` 自动出节数据+整页图）**：
> `gen_chn_pages.py` → `gen_section_links.py <book>` → `build_chn_web.py` → `section_page.py <book>`
> → `gen_chn_textlayer.py <book>` → `section_page.py <book>`（二次，挂文本层）→ `check_textlayer.py` + `check_section_links.py`。
>
> **批量时踩到、写进脚本的五处**：
> 1. `CH_PREFIX` 必须写 `^第[一二三四五六七八九十]+(?:单元|章)\s*`：只吃「单」一个字会把「第一单元·阅读」剥成「元·阅读」；
>    剥完还要再剥前导 `·`/`、`/空白，否则 key 是「·识字」精确匹配不上。
> 2. 子串兜底要**排除空名单元**：空串是任何串的子串，一个空名占位单元会给每个 key 多出一个候选（二上 u10 就是这样整单元掉空）。
> 3. 语文单元页码范围以本单元各节 footer 实测范围汇总为准，并**回写 `knowledge_index.json` 的 `units[].pages`**，
>    否则闸门必报「页码范围与索引不同」（二上 u2 索引写 p16-17、实际到 p27）。
> 4. 六下 `toc.json` 把书末「古诗词诵读」抽成了最前一个未分组组、页码写成 1–1、节号撞第一单元 1.1；
>    按 PDF 实测重排为独立组（10 首连续 110–119），`gen_chn_pages.py` 的 `unit_prefix` 加「古诗词」→ 前缀 `9`，出 9.1–9.10 不撞号。
> 5. 图片渲染**不要丢后台批跑**（后台沙箱写文件审核会把单页从 1s 拖到 26s，7 分钟只出 16 张），前台逐册/三册一批最稳（~60–90s/册）。
>
> 文本层这一层的口径（拼音映射、字号口径、逐字定位、双栏间隙）见 `docs/textlayer.md`。
>
> **初中语文 6 册（`chn-g7a`–`chn-g9b`）全部完成**：产物落 `output/web/jr/chn/<book>/`（节页 249 个、单元页 35 张、册桥 6 张），
> `output/web/chn/` 下 6 个初中目录的 `index.html` 已清零；册卡、门户、搜索一律走 `jr/chn/<book>/<book>-unit.html`。
>
> | 册 | 单元 | 节 | 页图 | 闸门 |
> | --- | --- | --- | --- | --- |
> | `chn-g7a` | 6 | 43 | 153 | 0 错 0 警 |
> | `chn-g7b` | 6 | 44 | 173 | 0 错 0 警 |
> | `chn-g8a` | 6 | 44 | 160 | 0 错 0 警 |
> | `chn-g8b` | 6 | 43 | 154 | 0 错 0 警 |
> | `chn-g9a` | 5（第六单元源缺） | 37 | 127 | 0 错 0 警 |
> | `chn-g9b` | 6 | 38 | 146 | 0 错 0 警 |
>
> **初中语文和小学语文是两套源数据**：小学是 `extract_chinese.py` 的 `lessons/*.json` + `knowledge_index.json`；
> 初中只有 `extract_chn_junior.py` 的 `outline.json`（单元 → items，`kind` = ke / 任务一·二·三 / 阅读综合实践 / 写作 /
> 整本书阅读 / 专题学习活动 / 课外古诗词诵读 / 综合性学习 / 名著导读 / 口语交际），节页链路只认小学那套。
> 所以先补一层**格式翻译**：`scripts/gen_chn_junior_toc.py` 把 outline 翻成 `toc.json` + `knowledge_index.json`
> （ke 走 `X.N`，其余走 `X.r`/`X.r2`…；节范围 = 本条页 → 下一条页−1，末条用 `printed_end` → 下单元扉页−1 → 全册印刷页上限）。
>
> **初中链路（6 册通用）**：
> `gen_chn_junior_toc.py <book>` → `gen_chn_pages.py <book>` → `gen_section_links.py <book>` → `gen_chn_textlayer.py <book>`
> → `section_page.py <book>` → `build_chn_jr_web.py <book>` → `check_textlayer.py` + `check_section_links.py`。
> （初中不跑 `build_chn_web.py`，见下面第 4 条。）
>
> **五处坑**：
> 1. **pdf→印刷页偏移是 +7，不是小学的 +5**（`gen_chn_pages.py` 的 `BOOKS` 里初中 6 册 `off` 已改；照抄 +5 会让整册页图偏 2 页，只能整批重跑）。
> 2. **`outline.page_count` 是 PDF 页数**：末条兜底要 `page_count - page_offset` 才是印刷页上限，否则 `doc[166]` 直接 `IndexError`（七上 166→153 页）。
> 3. **节号排序要按页序**：`gen_section_links.py` 的 `sort_key` 原按 `order={"r":98,"b":97}`，会把 `1.r2/1.r3` 排到 `1.r` 前、
>    把第五单元的「任务一 5.r」甩到单元末；改成 `(pages[0], pages[1], 章号, 字母+数字)` 即回到教材顺序。
> 4. **老册页模板不同、注入孔不存在**：`build_chn_web.py` 靠 `id="units"` / `lessonOrder` / `renderSide` 注入，对初中老页直接报
>    「注入孔没找到」。初中另写 `scripts/build_chn_jr_web.py`：直接 `import section_page`，用 `shell()`/`toc_for()`/`css_for()`
>    出 `uN.html`（单元导语 + 节卡）与 `<book>-unit.html`（全册单元卡），左栏、顶栏、纸色、字号层级与节页同源；
>    节页顶栏「单元页 ↗」走 `section_page.unit_href()`，它优先认 `<book>/<uid>.html`，正好命中这里产出的文件名，渲染器一行没改。
> 5. **文本层闸门两处放宽**（`check_textlayer.py`）：① 顶部越界只拦「整段都在框外」（`y+h<0`）——「专题学习活动」「整本书阅读」
>    这类栏目标签骑在裁切顶边上（y≈−0.02）；② 层数比对改成按「有字的页」计数——纯图片页（整本书阅读封面、古诗词插图）
>    `lines` 为空、渲染器不挂 `<span class="tl">`，按总页数比会假报「图有 N 张只挂 N−1 层」。
>
> **九上第六单元源缺**：`outline.json` 的 `units[5]` 的 `items` 为空（源 PDF 这一单元串页成了九下《曹刿论战》等篇目），
> toc 生成时直接跳过该单元（九上只有 5 个单元），`build_shelf.py` 的 g9a 册卡挂 flag「第六单元源缺」。换源后再补。
>
> **小学数学 12 册（g1a–g6b）全部完成**：`output/web/math/` 下 12 个数学册目录只剩 `addl-print.html`，`index.html` 已清零；
> `output/web/math/index.html` 与 `output/web/index.html` 的 12 张数学卡片 / 年级表 chip 全部指向 `prim/math/<book>/<book>-unit.html`。
>
> **初中 6 册 + 湘教借册（g7a–g9b、g9b-hn）全部完成**：产物落 `output/web/jr/math/<book>/`（与 `prim/math/<book>/` 同深度，
> 单元页里 `../../`、`../../../math/<book>/addl-print.html` 的相对层级不用分叉）；`output/web/math/` 下 7 个初中目录已清零，
> 全站对 `math-g[789][ab]/index.html`、`math-g9b-hn/index.html` 无残留；册卡走 `../jr/math/<book>/<book>-unit.html`，
> 全站首页年级表 chip 走 `jr/math/<book>/<book>-unit.html`。
>
> **初中口径（与小学的四处差异）**：①学段目录分家——`build_math_web.py` 的 `JR_SUB` / `is_junior()` / `book_dir()`、
> `build_shelf.py` 的 `book_href()`、`check_section_links.py` 的 `PAGES`、`gen_section_links.py` 的 `REL_PREFIX` 都按 `jr`/`prim` 分派；
> ②章不是单元——`gen_section_links.py` 的 `CH_PREFIX` 正则已扩到 `[单元章]`，否则「第二章 有理数的运算」会被「有理数」子串抢匹配；
> ③整页还原区 `BOX=(36,28,486,682)`（页 521×737pt，章扉页标题 ~54.8pt、节标题 46.9pt、正文 24.5pt，无页眉，
> 页脚 y≈688–708 单元名+页码，y≈715–733 是水印），生成器 `scripts/gen_jr_pages.py`（`BOOKS` 里一本一条 cn/pdf/off/plan）；
> ④pdf→印刷页偏移**七上、七下、八上、八下、九上都是 +7**，九下（2013 旧版）是 **+6**；旧版九下还带「小结 / 复习题」，
> 按「章末并进本章最后一节」处理（如 29.3 收到 106–114）。
> 综合与实践在初中一律用 `X.r` 挂在所属章下（×.2、×.3 这种二级节号并进它的上位节，如 27.2.1/27.2.2 并成 27.2）；
> 借册节号照原书（`gen_jr_pages.py` 的 PLAN 支持第 4 个元素显式给节号，如 `"3.2"`），`cn` 里写「（节选）」，`edition` 写「湘教版」。
> 借册另有一坑：只取一章里的**一格**节时（如只收 3.2），`knowledge_index.json` / `units.json` 里这个单元的
> 页码必须覆盖该节的实际页码范围（湘教 3.2 是 p102–105，原索引写 101–104），否则闸门报
> `ERR 3.2 页码 [102, 105] 超出单元 … 的 101-104`。
>
> **正文标题口径（单元页 + 册桥必须一致）**：两者都走 `build_math_web.apply_unit_names()`，
> 把老索引的 `name` 换成节页左栏那一句组名（小学「第五单元 多位数乘一位数」、初中「第二十五章 一元二次方程」），
> 并把 `no_cn` 清空，避免同屏两个编号。以前只有单元页注入了这段改名、册桥漏了，于是册桥标题是裸章名
> （「一元二次方程」），现已统一。初中各册的 `no_cn` 仍按 `data/derived/math/<book>/units.json` 写「第X章」，
> 模板里 `cnHead()` 按「第…章 名字 / 一、名字」两种标点分派（借册 3.2、概率同理）。

> **四年级起改用「整页还原」口径**：四上起正文里竖式、数位表、量角器刻度都是矢量化排版，
> 「正文重排 + 局部裁图」会把竖式拆成一串数字碎片（已试过，弃用）。现在一节 = 连续若干张
> 「教材原页整页图」（正文区 `BOX=(44,34,486,690)` 去水印，2.6 倍渲染 + 量化），一页一个 `fig`，
> 图注写「教材第 N 页」。生成器：四上 `scripts/gen_g4_pages.py`（按标题字号自动切节 + 单页小标题并入上一节），
> 四下 `scripts/gen_g4b_pages.py`（四下小节号与竖式大字都是 18–19.8pt，自动识别会把「940×[128-（154-31）]」
> 当标题，故课时切分按实际课时表在 `PLAN` 里显式给出）。
> 五上另有一处坑：这套 PDF 的**页眉是手写体「人民教育出版社」、页脚是「印刷页码 + 单元名」**，
> 正文区取 `BOX=(40,46,486,675)` 才三者都切掉；且整册 `units.json` 的 pdf 页范围比知识索引少 1 页
> （已按 `knowledge_index.json` 的 `printed_start` 重建，`page = printed_start`、`pdf_page = printed_start + 5`）。
> 生成器 `scripts/gen_g5_pages.py`：16pt 课时标题 + 汉字≥2（「平移」「旋转」只有两字），
> 「探秘百数表 / 格点多边形 / 设计图案 / 密铺」这类栏目保留独立节；五单元、七单元整单元没有课时标题
> （标题是矢量轮廓、文本层取不到），此时以单元名成节。
> 五下与五上同款版式（页眉手写体、页脚页码+单元名、`units.json` 同样比索引差 1 页，同样按 `printed_start + 5` 重建），
> 但**整册课时标题几乎全是矢量轮廓**，只有「长方体 / 正方体 / 体积和体积单位 / 分数的意义 / 约分 / 通分」几个能抽到文字，
> 所以 `scripts/gen_g5b_pages.py` 用 `PLAN` 按「每课收尾的练习X」显式切 32 节；节号跟**教材单元号**走（第四单元就是 4.x，
> 不再用「第几个单元」的序号），「探索图形 / 怎样通知最快」这类不占单元号的综合实践用 `X.r` 收尾（与三下 8.r 同口径）。
> 六上与五上同款版式（无页眉，页脚 y≈693–706 是页码/单元名，y≈715–733 是水印），正文区 `BOX=(46,26,484,688)`，
> `units.json` 同样比索引差 1 页（按 `page + 5` 重建）；课时标题虽是 16pt 但带「1.」前缀、和算式混排，
> 仍用 `PLAN` 显式切（`scripts/gen_g6a_pages.py`），三个综合实践用 3.r / 4.r / 5.r。
> 六下 `BOX=(46,24,484,686)`（页脚 y≈692–712 的页码 + 715–733 水印），`scripts/gen_g6b_pages.py` 用 `PLAN`。
> 六下的原索引还有一个数据缺陷：**「数学广角—鸽巢问题」被并进了「自行车里的数学」同一单元**（u6 页码 65–70、
> 目标写的是抽屉原理），已在 `knowledge_index.json` 里拆成 u8「五 数学广角—鸽巢问题」p67–70，
> u6 只留自行车 p65–66，`units.json` 随之按 `printed + 5` 重建；册内编号因此是 u1…u8（u8 排在 u7 前）。
> 总复习（第六单元）按知识索引的五课时切：数与代数 71–84 / 图形与几何 85–94 / 统计与概率 95–98 / 数学思考 99–103 / 综合与实践 104–117。

## 0. 先确认这一册够不够格

```
python -c "import json;d=json.load(open('data/sections/math-g3a.json',encoding='utf-8'));print(len(d['sections']),'节')"
dir output\web\prim\math\math-g3a | findstr /c:"math-g3a-"
python -c "import json;d=json.load(open('data/derived/math/math-g3a/knowledge_index.json',encoding='utf-8'));print(len(d['units']),'单元')"
```

三样都要有：节页数据（`sections`）、节页文件（`prim/math/<book>/<book>-*.html`）、单元语义层（`knowledge_index.json` 的 `units`）。
缺节页就先做节页，本清单不负责从 PDF 拉正文。

## 1. 生成桥：`section_links.json`

```
python scripts\gen_section_links.py math-g3a
```

→ `data/derived/math/<book>/section_links.json`，三个键：`units`（uid → 名称/页码/节列表）、
`section_to_unit`（节号 → uid）、`unmatched`。

**匹配只认名字，不认编号**：节页 `chapter` 去掉「第X单元 」前缀 == 索引 `unit.name`。
三上的坑是「曹冲称象的故事」「数字编码」在索引里不占编号（`no_cn` 为 null），教材的第四单元对应索引 `u4`、
第五单元对应 `u5`，**编号差 2**。别为了「对齐」去改索引里的编号。

看输出：`unmatched` 必须是 0。不是 0 就是节页 `chapter` 写法和索引 `unit.name` 不一致，先改节页数据，别改匹配逻辑。

## 2. 过闸门

```
python scripts\check_section_links.py math-g3a
```

查五件事：每节必属且只属一单元 / 节页文件存在 / 节页码落在所属单元页码内 / toc 节号全覆盖 / `unmatched` 为 0。
退出码 0 才算过。

已知无害警告：三上的 3.1 / 3.2 / 3.r 因为 `footer` 为空、页码解析不出来，会报 3 条警告，**不算错**。
要消掉就给这三节补 `footer`（写成「教材 第 20–30 页」这种），属于要不要的问题，不是必须。

## 3. 出单元页（一份总览 + 一单元一页）

```
python -c "import sys;sys.path.insert(0,'scripts');import build_math_web as b;b.build_book('math-g3a')"
```

**只重建这一册，不要跑 `build_math_web.py` 的 `main()`**（那是全站 18 册）。

产出（`output/web/prim/math/<book>/`）：

| 文件 | 内容 | 谁指它 |
| --- | --- | --- |
| `<uid>.html`（如 `math-g3a-u1.html` … `-u9`） | 老单元视图，**打开就停在那个单元**（`var pick = "<uid>"` 写死），左栏换成节页那一份 | 节页顶栏章节名、左栏当前章组头、页底「本单元」条 |
| `<book>-unit.html` | 整册总览（9 单元左栏 + 统计卡），点单元在页内切换 | `math/index.html` 册架卡片、全站首页年级表 |
| `math/<book>/index.html` | **不再生成**（`is_merged()` 为真就跳过） | — |

几个必须知道的实现点（都是踩过的坑，改代码前看 `build_math_web.py` 里的注释）：

- **左栏只有一份 CSS**：`web/templates/section_toc.css`。节页经 `section_page.css` 之外拼进来，
  单元页经 `unit_html(..., with_toc=True)` 注入同一份 + `UNIT_TOC_SKIN`（212px、sticky 位置、页头压矮）。
  改左栏只改这个文件，两处一起变。**不要**再往 `section_page.css` 里写 `.toc`。
- **老页的 SideNav 要换空壳，不能置 null**：
  `window.SideNav = {setCurrent:function(){},render:function(){}}`。
  写成 `null` 会因为初始化脚本里 `else { SideNav.setCurrent(pick); }` 没有 guard 而抛错，整块脚本中断、正文空白。
- **注入的 JS 是裸代码，不能带 `<script>` 标签**：位置在已有 `<script>` 块中间（`renderStats();` 之前），
  插标签会语法错误，同样表现为正文空白。
- **正文标题要对齐左栏**：老索引是教材印刷号（「四、多位数乘一位数」），左栏是顺序号（「第五单元 …」），
  同屏两个编号。`unit_names()` 把它换成左栏那一句、`no_cn` 清空。
- **跨册链条的链接**：融合册点自家单元走 `<uid>.html`，没融合的册走 `../math/<bid>/index.html?u=…`。
  模板里文件名单独放在 `IDXFILE_` 变量，**不能写成连串的 `index.html?`**——会被 `unit_html()` 的批量替换一起改掉，
  变成「自家册里的别册单元」这种死链。
- **页头两条链接**：新位置在 `prim/math/<book>/`（比老 `prim/` 根多一层），
  `href="../index.html"` → `../../math/index.html`（册架），
  `href="../../index.html"` → `../../index.html`（全站首页）。
  第二条替换必须排在第一条**之后**，否则会被一起改写。
- `math/<book>/addl-print.html`（内容拓展打印页）**留在老目录**，单元页用 `../../../math/<book>/addl-print.html` 指过去。
  删老册页只删 `index.html`，别整目录删。

## 4. 重渲节页（让入口指向新页面）

```
python scripts\section_page.py math-g3a
```

`unit_href()` 优先返回 `<uid>.html`，所以节页顶栏章节名、左栏当前章组头、「本单元」条都会换成新地址。
改 `section_page.css` / `section_toc.css` 之后也必须重跑这一句，否则页面里内联的还是旧 CSS。

## 5. 验收（四条都要过）

```
# 1) 27 个节页都挂了入口，且指向的文件都在（无输出 = 全过）
Set-Location output\web\prim
Get-ChildItem math-g3a-*.html |
  Where-Object { $_.Name -notlike '*-unit.html' -and $_.Name -notlike '*-u[0-9]*' } |
  ForEach-Object {
    $t = Get-Content -Raw $_.FullName
    [regex]::Matches($t,'href="(math-g3a-u\d+\.html)"') | ForEach-Object {
      if (-not (Test-Path $_.Groups[1].Value)) { "缺文件: $($_.Name) -> $($_.Groups[1].Value)" }
    }
  }
Set-Location ..\..\..

# 2) 全站已无老页引用（无输出 = 全过）
Select-String -Path output\web\*.html,output\web\*\*.html -Pattern 'math-g3a/index\.html'

# 3) 单元页正文真的渲染出来了（不是空白）：dump 出来的 panel 里要有大段内容
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu --virtual-time-budget=4000 `
  --dump-dom "file:///E:/Github/EduAtlas_JiaoYuXingTu/output/web/prim/math/math-g3a/math-g3a-u1.html" | Select-String 'section class="panel" id="panel"'

# 4) 重建不会复活老页（Test-Path 应为 False）
python -c "import sys;sys.path.insert(0,'scripts');import build_math_web as b;b.build_book('math-g3a')"
Test-Path output\web\math\math-g3a\index.html
```

第 3 条的输出要能看到 `<section class="panel" id="panel">` 里面有大段内容；空的就是第 3 步那两个坑之一。

页面级再看三张截图（工作区 `shot.py`）：节页顶部（章节名带「单元页 ↗」胶囊、左栏当前章组头带 `↗`）·
单元页顶部（左栏与节页同一套、正文标题与左栏同字）· 单元页底部（页签与「这条线」）。

## 6. 删老页 + 改指向

两个指向都已经在代码里按 `is_merged()` 自动切换了，正常情况下不用手改：

- `build_math_web.book_href()` —— `math/index.html` 册架那 18 张卡
- `build_shelf.book_href()` —— 全站首页「按年级看」那张表里的册 chip

但**这两个页面本身要重建一次**才会跟着变。全站重建代价大，小步做法是先对生成的 HTML 做一次定向替换
（`href="math-g3a/index.html"` → `href="prim/math/math-g3a/math-g3a-unit.html"`、`href="math/math-g3a/index.html"` → `href="prim/math/math-g3a/math-g3a-unit.html"`），
源码已经改好，将来全量重建自然会一致。

确认第 5 步第 2 条无输出后：

```
Remove-Item output\web\math\math-g3a\index.html -Force
```

回滚：删 `data/derived/math/<book>/section_links.json` → `is_merged()` 变假 → 重跑 `build_book()` 会重新写出老册页，
`prim/math/<book>/` 下的单元页留着也不影响（没人再指它）。这是「不物化合并」的直接好处。

## 7. 一册做完记一笔

在本文件顶部「现状」里追加：册号、单元数 / 节数 / `unmatched`、删掉的出入口、还有哪些残留（如 `addl-print.html`）。
同时把 `docs/section-page-template.md` 里「融合后的入口」那节的册清单补上——那份讲规则，这份讲进度。

## 附：还没迁的册

小学数学 12 册已全部迁完；初中数学 7 册（含湘教借册）已迁完；语文 18 册（小学 12 + 初中 6）已迁完。
剩下的是生物（源 PDF 2026-12-28 已补齐，尚未开工）。英语 28 册、初中化学 2 册、初中物理 3 册、初中历史 6 册已过完这一遍（化学 D-679、物理 D-681、历史 D-685，均 2026-12-28）。
一册的迁移成本主要在第 3 步之后的人工核对，脚本部分是三分钟的事。

三下的额外经验（中年级、纯手写 DSL 的第一册）：

- 生成器 `scripts/gen_g3b_sections.py` 用 `with Sec(no,title,ch,pages) as s:` + 块函数累积正文，
  DSL 比三上的自动流水线更可控：`P/H2/CONCL/EX/SIDE/NOTE/BOX/RAW/F/FR/IMG/GRID`。
- `F(page,rect,alt,cap)` 里 **rect 的坐标一律按印刷页 pt 写**，上下边界能用 `yb(页, '文字')`/`yt(...)`
  锚到题干或下一行的行底/行顶，比手数像素稳。
- **`trim_white` 的阈值必须是 253（不是 250）**：教材里「简便写法」「冲一冲」一类面板底色是 240~250，
  按 250 判白会把面板底整行当空白削掉，图被切掉半个框（三下 2.9 踩过）。
- `snap()` 会把落在文字行上的边界往里推；**面板类裁图的下边界要放到面板下方的空白处**，
  贴着文字行写会被推上去，同样导致切框。
- 「计算类」例题不要整块裁「题干＋算式＋算理」：只裁**图形/竖式**，算理与旁注用 `SIDE/P` 写；
  算式本身是 PDF 文字，`rect` 顶要放在算式下方，否则文字被裁进图里与正文重复。
- 数据表类内容（统计表、等级评定表、复式统计表）**不裁图，写成 `RAW` + `.tbl` 表格 HTML**：
  `web/templates/prim_section.css` 末尾已有 `.tbl` 样式（表头浅蓝底、细灰边、斑马行），比裁图清楚且能自适应。
- 纯概念页（面积单位、24 时计时法、小数认识）用文字＋`CONCL`＋`SIDE` 讲，不硬凑图。
- `NOTE("注", ...)` 的标签要写人话（`"注"`/`"拓展"`），写 `"b"` 会渲染成一个孤零零的字母徽标。

一上的额外经验（低年级与中年级的差别）：

- 一上的教材正文是「整幅情境图 + 图上气泡台词」，没有可整段抽取的讲解文字，所以节页不是重排正文，
  而是**整页图去页眉水印后满栏贴出 + 节末一个「看图说一说」框**。生成脚本是 `scripts/gen_g1a_sections.py`
  （声明式：每节写导语、`parts`（小标题 + 印刷页号）、`points`，脚本自动出 JSON 并裁图）。
- 裁切窗统一 `(0, 28, 522, 696)`，再按像素削掉上下整行近白的部分（`trim_white`）；出图 1000 宽、
  **PNG 量化到 256 色**——不量化每张 1MB 上下，66 张就 70MB，量化后 7MB 且插画看不出差别。
- 印刷页偏移仍是 **+5**（封面、扉页、致同学、目录共 5 页）。
- 「做一做」进节页，「练一练」「思考题」不进；每单元末「整理和复习」不单独开节，挂在该单元最后一节的
  末尾，用 h2「整理和复习」分段。只有一页正文的薄节（9加几）补一页练一练，免得节页只剩一张图。

一下的经验（与一上同型，但已出现例题）：

- 生成脚本是 `scripts/gen_g1b_sections.py`，结构与一上那份一模一样，只换 `BOOK` / `TOC` / `SEC` 三块数据。
- 页眉水印在这一册的页底（y=715）而页码在 y=695，所以裁切窗底部收到 **690**（一上是 696）；顶部仍是 28。
  63 张图量化后 **4.9MB**。
- 一下已经不是纯「看图说话」了：十几减 9、笔算竖式、比多少都带着算式，所以节末的「看图说一说」不只问图上的事，
  还要**把算理说成一句话**（破十、想加算减、满十进 1、不够减退 1、求多几用减法）。这是低年级型往中年级型过渡的样子。
- 节号与教材单元号会错开：教材里「欢乐购物街」是综合与实践、不占单元号，但它占一节号序列（`7.x`），
  于是「复习与关联」的节号变成 `8.x` 而教材单元号仍是「第七单元」。桥按**单元名**匹配，不受影响；
  但也别再指望「节号首段 == 教材单元号」。
- 一上的「数学游戏」和一下的「欢乐购物街」都属同一类：`no_cn` 为 null 的单元，`chapter` 不写「第X单元 」前缀。

二上的经验（第三册低年级，两页起步、算式最多）：

- 生成脚本 `scripts/gen_g2a_sections.py`，仍是「`BOOK` / `TOC` / `SEC` 三块数据 + 自动裁图」那套，没有新机制。
  33 节 / 68 张图，量化后 **5.53MB**（跟一下一样控制在 6MB 以内）。
- 这一册**原本没有节页**，是从 PDF 从零铺的：8 单元里「校园小导游」「身体上的尺子」两个综合实践不占教材单元号、
  但共占 11 页（p49–54、p68–72），必须各占节号（`4.x`、`6.x`），于是「第四单元 厘米和米」的节号是 `5.x`、
  「第六单元 复习与关联」是 `8.x`——**节号首段与教材单元号整体错开，也不必去对齐**，桥按单元名匹配。
- 薄节判断要按「正文页数」而不是「有没有练习」：5 的乘法口诀、乘加乘减、解决问题（除法）各只有 1 页正文，
  直接单页成节 + 一个「看图说一说」，不要为凑长度把后面的练一练整页拉进来。
- 「看图说一说」写什么，这一册比一下更明确地分成五类算理：几个几相加 → 乘法；一句口诀 ↔ 两句乘法两句除法；
  平均分的两种问法；1 米=100 厘米与「选单位先估一估」；东南西北「定一个定三个」。写到这一层，
  家长照着念就能问出问题，比复述图上有什么有用得多。
- 复习单元（第六单元）一节不要只给一张图：`8.1` 是四页（数与运算 / 数量关系 / 图形的位置与测量 / 数据分类），
  每页一个 h2 小节名，四张图连成一个「一屏能看完的知识图」。

二下的经验（第四册低年级，43 节、全站至今最多）：

- 生成脚本 `scripts/gen_g2b_sections.py`，仍是「`BOOK` / `TOC` / `SEC` 三块数据 + 自动裁图」，没有新机制。
  **43 节 / 62 张图 / 7 单元 / 0 未匹配 / 闸门 0 错 0 警**，页眉水印同样在页底（裁切窗底部 690）。
- 这一册的教材顺序很「反直觉」：**开篇就是不占单元号的综合实践「时间在哪里」（p1–9）**，中间又插一个
  「数学连环画」（p83–86）。所以 `1.x` 属于「时间在哪里」、`2.x` 才是教材「第一单元 有余数的除法」、
  `7.x` 是「第五单元 复习与关联」——**节号整体比教材单元号大 1**，这是正常的，别去对齐，桥按单元名匹配。
- 分类时别拿「教材目录的页码」当节号依据，要拿 `knowledge_index.json` 的 `units[].no_cn/name/pages`：
  两个 `no_cn` 单元就是这两个综合实践，`chapter` 只写 name、不写「第X单元 」。
- 万以内数这一单元（第三单元）有 11 节、跨度 23 页，是最容易被压成 2–3 节的地方——**不要合并**。
  1000 以内数、一千、10000 以内数、算盘、一万与数位顺序表、读法、写法、比大小、近似数、简单加减、
  整理和复习，每一块各成一节，左栏点得进去、节节一屏，家长要查「算盘怎么拨」才找得到。
- 「看图说一说」这一册要落在这些算理上：余数必须比除数小、被除数=除数×商+余数、
  试商是「想乘法找乘数」、倍是「把谁看作 1 份」、读数写数的 0 规则、
  相同数位对齐是为了「相同计数单位的个数相加减」、连续进位/退位、估算判「够不够」。
  这一册的练习页很密（做一做 + 练一练 + 思考题），**只取正文页**，别把练习整页拉进节页。

## 附录：目录口径与「图片丢了怎么办」

**一册的所有产物都在 `output/web/prim/math/<book>/` 里**，不在 `prim/` 根下：

```
output/web/prim/math/math-g3b/
    math-g3b-1-1.html …        # 节页，文件名 <book>-<节号>.html
    math-g3b-u1.html …         # 单元页（一单元一页）
    math-g3b-unit.html         # 册桥（本册导航，全站入口指这里）
    img/math-g3b/*.png         # 本册插画，按 <book>-<节号>-<序号>.png 或 p<印刷页>-<关键词>.png
```

`data/sections/<book>.json` 里的 `out_dir` 必须写成 `output/web/prim/math/<book>`；
`section_page.py` 用它决定页面落在哪、`check_section_links.py` 也去同一处找文件（它的 `PAGES` 是硬编码这一层）。
写成 `output/web/prim` 会让节页落到 `prim/` 根、闸门立刻报「48 个节页文件缺失」——**平铺是错的，别去"修"成平铺。**

图片目录丢了或换了机器，按 `crops.json` 重出图即可，不用改内容层：

```
python scripts\recrop_from_crops.py math-g3b          # 认 page(印刷页)/rect/out 这套记录
python scripts\recrop_from_crops.py math-g3a          # 三上认 pdf(1-based)/rect/name 这套记录
python scripts\fill_g3a_extra_figs.py                 # 三上 3.1/3.2 早期手工裁的 10 张（crops.json 里没记录）
```

`recrop_from_crops.py` 三上口径里 `pdf` 是 1-based PDF 页码，索引要 `pdf - 1`（不是 `pdf - OFFSET`，
写错会整册图错位到别的页，页面看起来"图文不符"）；三下口径里 `page` 是印刷页，索引要 `page + OFFSET - 1`。
新铺一册时把这两类记录统一成「`page`(印刷页) + `rect` + `out`」，就不会再踩这个坑。

