# 小学英语接入「节页」体系（人教·精通先，湘少后）

口径：小学英语不走 `en/<book>/index.html` 那套老册页（一册一页 + 单元切页签），
改成和语文、数学一样的节页体系——`data/sections/<book>.json` → `scripts/section_page.py`
→ `output/web/prim/en/<book>/`，左栏目录、单元页、册桥与另外两科共用一套壳。

## 一、先做哪套书（用户 2026-12-26 定：人教版先，湘少后）

人教版 8 册**不是一条连续年级线**，实测（`raw_material/elementary-school/english/人教版_*.pdf`）：

| 册 | 系列/版次 | 页数 | 页面尺寸(pt) | 带「仅供个人学习使用」水印的页 | 单元数 | 结构 |
|---|---|---|---|---|---|---|
| 三上 | 精通 · 2024 修订 | 102 | 521.6×737 | 100 | 6 | Unit → Lesson 1/2/3 + Fun time + Story time |
| 三下 | 精通 · 2024 修订 | 102 | 521.6×737 | 0（干净） | 6 | 同上 |
| 四上 | 精通 · 2024 修订 | 102 | 521.6×737 | 100 | 6 | 同上 |
| 四下 | 精通 · 2024 修订 | 99 | 521.6×737 | 0（干净） | 6 | 同上 |
| 五上 | 精通 · 2025 修订 | 98 | 521.6×737 | 96 | 6 | 同上 |
| 六上 | 精通 · 2025 修订 | 98 | 521.6×737 | 96 | 6 | 同上 |
| 五下 | PEP · 2014 版 | 87 | 521.6×737 | 86 | 6 | Unit → Part A/B/C（My day / My weekend …） |
| 六下 | PEP · 2014 版 | 78 | 521.6×737 | 77 | 4 | 同上（How tall are you / Last weekend …） |

判据是文本特征，不是文件名：精通 6 册每册都有 6 处 `Questions`、6 处 `Fun time`、`Lesson 1/2/3`；
五下、六下三样一个没有，单元名是 PEP 旧版主题。

所以：**精通 6 册是一条同构的线，先铺**；五下、六下是 PEP 旧版，结构（Part A/B/C）与课时数
都不同，**单独标定**，不要和精通混在同一套节号规则里。

湘少版 8 册（`data/derived/en/en-g3a…g6b`，含 Lingling / Anne / Peter / Dino）是另一套：
1080 → 正文页 533×754pt，印刷页 = PDF − 7，单元内 A–I 九个活动分在 5 页（**一页一节**，见 §二之三）。
人教 8 册铺完后（2026-12-26）按同一套流水接，第一册 `en-g3a` 三上已落页。

## 二、节怎么切（人教·精通）

教材自己把课时印成 `Lesson 1 / Lesson 2 / Lesson 3`，每课 2 页（A、B 两个栏），
所以**节 = 课时/栏目，不是页**（这一点与数学「整页还原但一节多页」一致，与湘少「一页一节」不同）：

| 节号 | 内容 | 教材页 |
|---|---|---|
| X.1 | Lesson 1（Let's talk + Look, say and chant / Look, listen and number + Let's play） | p2k–p2k+1 |
| X.2 | Lesson 2 | +2 |
| X.3 | Lesson 3（Let's read + Let's learn the letters） | +4 |
| X.r | Fun time（Let's do + Good to know + Self-check） | +6 |
| X.b | Story time（Let's read + Act out the story） | +8 |

- `X.r` / `X.b` 与语文（语文园地 X.r、快乐读书吧 X.b）、数学（综合实践 X.r）同构；
  `X.r` 在标题里渲染成 ◆，不占课时号。
- 单元扉页（含主题句）与 Questions 情境页不属于任何一节，放**单元页**顶部的「单元原页」。
- 全册课时数：6 单元 × 5 节 + 两个复习单元各 2 节 = **34 节/册**，6 册 204 节（远小于语文 66 册口径的量级）。

### 二之二、节怎么切（人教 PEP 旧版：五下 / 六下）

PEP 2014 旧版没有 Lesson，单元内是 Part A / B / C，每单元 10 页（扉页 2 页 + 正文 8 页）。
八个正文页正好一页一栏目，于是**一单元 7 节**——把「读写 + 检查」两页并成一节，其余一页一节：

| 节号 | 栏目 | 教材页（以单元首页 s 为基准） |
|---|---|---|
| X.1 | Part A · Let's talk（含 Let's try） | s+2 |
| X.2 | Part A · Let's learn | s+3 |
| X.3 | Let's spell（语音） | s+4 |
| X.4 | Part B · Let's talk（含 Let's try） | s+5 |
| X.5 | Part B · Let's learn | s+6 |
| X.6 | Read and write + Let's check & Let's wrap it up | s+7、s+8 |
| X.b | Part C · Story time | s+9 |

- 扉页两页（左：大图 + 单元名 Unit One；右：单元标题 + 学习目标）同样收进**单元页**的「单元原页」。
- 复习单元 Recycle 1 / Recycle 2 各 4 页，切 **R1.1 / R1.2 / R2.1 / R2.2** 两节一组：
  R1 前两页是「周末电话 + 家人作息表」（听说），后两页是「悉尼来信 + 诗歌找词」（读写）。
- 五下全册：6 单元 × 7 节 + 4 节复习 = **46 节**，正文 p2–p69（p70–p80 的 Songs / Words in each unit /
  Vocabulary / Useful expressions 四个附录不出图）。
- 注意 toc 组名与 `sections[].chapter` 的写法差异（踩过一次）：左栏组名可以合并成一个 `Recycle`，
  但每节的 `chapter` 必须写 `Recycle 1` / `Recycle 2`，否则 `gen_section_links.py` 拿 `Recycle`
  去匹配两个候选单元（-r1 / -r2）会判为「未匹配」，闸门直接报 4 个未匹配节 + toc 没进桥。
- **footer 写法有一条硬约束（踩过一次，PEP 版特有）**：PEP 大量课时是**单页**，footer 只能写
  `Let's talk（第 4 页）· Unit 1 My day（教材第 2–11 页）`。`parse_pages()` 已改成按出现顺序取第一个
  「第 X 页 / 第 X–Y 页」，但**单页那格务必写成「第 N 页」而不是只写 N**：旧版实现先 `findall` 任意范围，
  会把后面的单元范围 2–11 当成这一节的页码 → 整单元 7 节同页码、`sort_key` 首键全相等、
  单元页每行都印「教材 p2–11」、`X.b` 还会因 tail rank 排到 `X.1` 前面（2026-12-26 已修，见 §五末）。
  自检一行：`section_links.json` 里同一单元的 `sections[].pages` 必须各不相同（读写的 [19,20] 除外）。

### 二之三、节怎么切（湘少版：一页一节）

湘少没有 Lesson 也没有 Part，一个单元 5 页装 A–I 九个活动，版式是**固定的一页一栏目**，
所以**一页一节、一单元 5 节**（与精通「一节两页」、PEP「一页一栏目但并读写」都不同）：

| 节号 | 栏目（U1–U6） | 栏目（U7–U10） | 教材页（以单元首页 s 为基准） |
|---|---|---|---|
| X.1 | A Look, Listen and Point + B Look, Listen and Say | 同左 | s |
| X.2 | C Look, Listen and Learn + D Let's Act | 同左 | s+1 |
| X.3 | E Listen and Tick / Circle / Number / Match + F Read and Match | E 同类 + **F Let's Learn to Learn** | s+2 |
| X.4 | G Read and Act | G Read and Act + **H Let's Chant** | s+3 |
| X.5 | H Let's Chant + I Let's Have Fun | **I Read and Trace + J Let's Have Fun** | s+4 |

- 低段（U1–U6）是 9 个活动摊在 5 页：p1 A+B、p2 C+D、p3 E+F、p4 G、p5 H+I。
  高段（U7–U10）换版式：p3 的 F 变 `Let's Learn to Learn`，p4 挤进 G+H，p5 是 `I Read and Trace + J Let's Have Fun`。
  **两种版式的节号含义不变**（都是「第 k 页」），所以切法一套到底。
- 复习块不叫 Revision / Recycle，教材上是三个「文化 + 评价」连体块，每块 5 页：切成 `R1.1–R1.5` / `R2.1–R2.5` / `R3.1–R3.5`，
  `chapter` 与 `knowledge_index` 的 `name` 统一写 `Review 1/2/3`（`gen_section_links.py` 整串匹配即可，无前缀可剥）。
- **单元第 1 页本身就是 X.1**，没有扉页 → 册数据里写 **`unit_opener: 0`**，
  `build_en_sections_web.py` 的 `n_op` 读到 0 就整块不出「单元原页」（新字段，见 §五）。
- 三上全册：10 单元 × 5 节 + 3 个 Review × 5 节 = **65 节**，正文 p1–p65；
  附录 p66–p81（Vocabulary / Word List / Structures / Some Common Animals / Alphabet /
  Classroom Language / Formative Assessment）**不出图、不设节**，页图范围写 `(1, 65)`。

## 三、页面形态：整页还原 + 台词稿（不重排）

英语正文是「情境漫画 + 气泡台词」，PDF 文字层是交错的（同一页多个气泡的句子前后穿插，
页上还有几十个矢量图元、若干位图），重排必丢「谁在跟谁说话」。所以：

- 整页图：`img/p<印刷页>.png`（册目录下的 `img/` 直接放图，**不再套一层册名目录**；
  再由 `webp_pages.py` 转 `.webp`，渲染器自动优先）
- 文本稿：台词（`box.observe`，说话人加粗）、词句（`box.think`）、练习题干（`box.explore`）、
  小知识（`box.sum`）、节末一问（`hint`）
- 字母、chant、歌谣后续可走 `interactive` 块（既有规范，站内自包含 HTML）

## 四、页码与裁切（逐册标定，别跨册套）

- 人教·精通三上：印刷页 = PDF 页 − 5（pdf7 = 第 2 页），裁窗 `(14, 2, 508, 692)`
  去掉页脚页码与「仅供个人学习使用…」样张水印（水印在 y≈699–733）
- 人教·精通三下：同版式同偏移，`off=5`、同一裁窗，可直接沿用（水印页为 0，切了也无损）
- 人教·精通四上：同版式同偏移，`off=5`、同一裁窗（p2–p81，80 张，样张水印实测 y 699–733，同样切掉）
- 人教·精通四下：同版式同偏移，`off=5`、同一裁窗（p2–p81，80 张）；**全册无水印**（扫全 99 页无「仅供个人学习使用」文本块），切窗只去页脚页码
- 人教·精通五上：同版式同偏移，`off=5`、同一裁窗（p2–p81，80 张）；水印实测 y 715–733、正文底 ~689，
  裁窗下沿 692 刚好把页码（699–716）与水印一起切掉
- 人教·精通六上：同版式同偏移，`off=5`、p2–p81 80 张，但**裁窗下沿单列为 702**（不是 692）：
  第 44 页 `autumn / winter` 两个词排到 y≈700.7，收到 692 会把 winter 整行切掉；收到 702 既保住这两行，
  也仍在水印（715–733）与页码字形墨迹之上（页码块 699.4 起，但字形实际更低，702 处无残影，已实测 p44）
- 湘少三上（2026-12-26 实测）：印刷页 = PDF 页 − 7（pdf8 = 第 1 页），正文页 533×754pt，
  裁窗 `(0, 2, 533, 726)`——**左 0 右满宽**（湘少的装饰条压到页边，留 14pt 会把色块切掉），
  下沿 726 是「不切正文」的下限：全册正文文本最底在 p49 的 `rat` 708.5，比页码块（y 703.9–721.4）还低，
  所以**页码（右下绿叶形）无论怎么切都会留在图内**，与 PEP 五下/六下同口径保留。
  页码 x483–491 / y703.9–721.4，PDF 无「仅供个人学习使用」水印。页图 `p001–p065` 共 65 张（`dpi_scale 2.0` → 1066×1448）。
- 湘少另 7 册：版式同（封面 1080×754 + 88 页 533×754、`off=7`），但**正文止页要逐册量**（g5b/g6b 已知正文到 p82、
  各有一页 541×754）；附录页数也逐册不同，接册时先跑 `struct_xs.py` 再定 `pages`。
- 五下（PEP 2014）：`off=5`（pdf7 = 第 2 页，与精通同偏移），但页内版式不同——**页码块在 y 677–696.7、
  正文最底 689.8，两者在同一水平带上，所以这一册无论怎么切都切不掉页码**；裁窗取 `(14, 2, 508, 706)`：
  下沿 706 让页码墨迹（止于 696.7）留 9pt 呼吸、又在水印块（715 起）之下留 9pt 安全，实测 700/706/712
  三档目检后定 706（700 太贴，712 会被页码外的装饰图元素顶到边）。**页码保留在图内**是这一册的既定口径。
- 六下（PEP 2014）：页脚位置与五下同一套，接册时照五下复量一次即可

## 五、已落地的代码

| 文件 | 作用 |
|---|---|
| `scripts/gen_en_pages.py` | 整页图：`BOOKS` 里一册一条（pdf / 印刷页偏移 / 裁窗 / 页码范围），产出 `img/pNNN.png`（册目录下 `img/` 扁平放图）+ `data/derived/en/<book>/page_crops.json` |
| `data/derived/en/<book>/knowledge_index.json` | 单元语义层：`name / goal / pages / questions / vocab / patterns / points`（桥生成器只认它） |
| `data/sections/<book>.json` | 内容层：toc + sections（块见上） |
| `scripts/build_en_sections_web.py` | 生成「一单元一页」的 `uN.html` + 册桥 `<book>-unit.html`，壳/左栏/CSS 全复用 `section_page.py`；`unit_opener` 可配（默认 2 = 扉页两页进「单元原页」，湘少写 0 则整块不出，见 §二之三）；页图引用走 `page_src()` = 有同名 `.webp` 就用 `.webp`、否则 `.png`（与节页同口径，2026-12-27 修，见 §六 收尾 ③′） |
| `scripts/section_page.py` | `PATCHES["en.prim"] = "prim_section.css"`（课本规格同小学档，暂不另立补丁）；另出 `audio_card()` / `audio_html()` / `audio_css()`，见 §五之二 |
| `scripts/en_audio_map.py` | 配套音频认领：归一化两套命名体例 → 按体例择「覆盖最全 + 体积最大」的一套 → `data/derived/en/<book>/audio_map.json`（含 `unmapped` 清单，现为 0） |
| `scripts/en_audio_build.py` | 按 map 把音频转成 AAC 32k 单声道（`.m4a`）落 `output/web/prim/en/<book>/audio/`，并把时长回填进 map（幂等；编码按后缀自动选） |
| `web/templates/section_audio.css` | 音频卡样式，只在有 `audio_map.json` 的册拼进页面 |
| `scripts/gen_section_links.py` | 新增 `EN_PREFIX = ^Unit\s*\d+\s*`：章名「Unit 1 Greetings」剥前缀后与 KI 的 `Greetings` 精确匹配（否则退化成子串匹配会撞车） |
| `scripts/build_section_registry.py` | `("en","primary") → en.prim`，账本才能记英语的补丁归口 |
| `scripts/build_en_web.py` | 英语书架页（`output/web/en/index.html`）：`bridge_books(prefix)` / `bridge_cards()` 出「小学 · 湘少版 8 册」「小学 · 人教版 8 册」两段，卡直连册桥，数字现算；`--prep` 只重出书架与预备页 |
| `scripts/build_shelf.py` | `book_href()` 的 `en` 分支：有册桥的册走 `prim/en/<book>/<book>-unit.html`，否则老册页（含 `EN_DERIVED` 常量） |

首册整册已铺完（`en-rm-g3a`，8 组 34 节，2026-12-26）：
`output/web/prim/en/en-rm-g3a/` 下 34 张节页 + 8 张单元页（`en-rm-g3a-u1…u6`、`en-rm-g3a-r1/r2`）
+ 册桥 `en-rm-g3a-unit.html`；页图 p2–p81 共 80 张（PNG 58.7MB → WebP 6.5MB，11%，PNG 已删净）；
`check_section_links.py en-rm-g3a` 通过（8 单元 34 节，0 错 0 警告）。

第二册也已铺完（`en-rm-g3b` 三下，同日）：同样是 8 组 34 节，页图 p2–p81 80 张
（PNG 45.4MB → WebP 6.1MB，13%，PNG 已删净），闸门 0 错 0 警告。

第三册也已铺完（`en-rm-g4a` 四上，同日）：8 组 34 节（U1 Sports / U2 Hobbies / U3 Weather /
R1 / U4 Fun activities / U5 Animals / U6 My day / R2），`book_label` 为「人教版（精通）· 四年级上册」；
页图 p2–p81 80 张（PNG 51.1MB → WebP 6.3MB，12%，PNG 已删净），34 张节页 + 8 张单元页
（`en-rm-g4a-u1…u6`、`-r1/-r2`）+ 册桥 `en-rm-g4a-unit.html` 共 43 个 HTML；
`check_section_links.py en-rm-g4a` 通过（8 单元 34 节，0 错 0 警告），
toc 34 条 href 与磁盘文件名逐字一致、84 处页图引用缺 0。
四上第一次出现的教材形态：U6 把「数词 → 加法问答 → 钟点 → 我的一天」串成一条线，
R2 读写是「天气 + 活动 + 时间」三件套的范文，可直接当册末写作模板。

第四册也已铺完（`en-rm-g4b` 四下，同日）：8 组 34 节（U1 Transport / U2 School subjects /
U3 After-school activities / R1 / U4 Weekend activities / U5 Special days / U6 Asking for directions / R2）；
页图 p2–p81 80 张（PNG 56.9MB → WebP 7.1MB，12%，PNG 已删净），34 张节页 + 8 张单元页 + 册桥共 43 个 HTML；
`check_section_links.py en-rm-g4b` 通过（8 单元 34 节，0 错 0 警告），toc 34 条 href 与磁盘逐字一致、
84 处页图引用缺 0，浏览器抽验 4 页（册桥 / u1 / 1.1 / 6.2）零坏图。
四下的两处新形态：U6 是全册唯一 there be 单元（Is there a … around here?），
R2.2 的语音归类把 oo、ow 各再分长短两读，是本册最难的归类题。

第五册也已铺完（`en-rm-g5a` 五上，2025 修订版，同日）：8 组 34 节（U1 Around the world / U2 Jobs /
U3 Workplaces / R1 / U4 Putting things in order / U5 A tidy house / U6 Be yourself / R2），
`book_label` 为「人教版（精通）· 五年级上册」；页图 p2–p81 80 张（PNG 54.8MB → WebP 6.9MB，13%，PNG 已删净），
34 张节页 + 8 张单元页（`en-rm-g5a-u1…u6`、`-r1/-r2`）+ 册桥 `en-rm-g5a-unit.html` 共 43 个 HTML；
`check_section_links.py en-rm-g5a` 通过（8 单元 34 节，0 错 0 警告），toc 34 条 href 与磁盘逐字一致、
84 处页图引用缺 0。
五上与四册的差别都在「复习单元」上：R1/R2 不再是低年级那种棋盘游戏，改成
`R1.1 Listen and play（国家配孩子 + 工作地点 Bingo）` / `R1.2 Read and write（Emma 一家的未来职业意见）`
与 `R2.1 Listen and play（物主代词 + Lily 一家家务表）` / `R2.2 Read and write（哪吒小传四问）`，
即**每个复习单元都是「听说游戏 + 读写范文」两条节**，与四上/四下 R1.1 仍是棋盘的形态不同。
内容层面本册才是语法主战场：U4 形容词性/名词性物主代词成对出现（my–mine、their–theirs），
U6 第一次把比较级成体系铺开（-er 与 more 两条路），R2.2 的四问正好复脚本册
「What is he like? / What does he like? / What can he do? / Why …?」这套问法。

第六册也已铺完（`en-rm-g6a` 六上，2025 修订，2026-12-26）：8 组 34 节（U1 Travelling / U2 My feelings /
U3 Planting and growing / R1 / U4 Seasons / U5 Celebration days / U6 Heroes / R2），
`book_label` 为「人教版（精通）· 六年级上册」；页图 p2–p81 80 张（PNG 57.9MB → WebP 7.7MB，13%，PNG 已删净），
34 张节页 + 8 张单元页（`en-rm-g6a-u1…u6`、`-r1/-r2`）+ 册桥 `en-rm-g6a-unit.html` 共 43 个 HTML；
`check_section_links.py en-rm-g6a` 通过（8 单元 34 节，0 错 0 警告），toc 34 条 href 与磁盘逐字一致、
84 处页图引用缺 0。**至此人教·精通 6 册（三上/三下/四上/四下/五上/六上）全部落页，共 204 节、480 张页图。**
六上的两个新形态：①六个单元的格言句就是单元主题（The world is a book … / You reap what you sow. /
Each season has its own beauty. / Don't count the days; make the days count. / Heroes are made, not born.），
单元页导览可直接用它当一句话目标；②语法两条线并进——U3 序数词（on the fifth day）+ 步骤顺序语
（First/Second/Third/Fourth/Last），U5 月份与「日号式」日期（on the eighth of March）与
「第几个星期几式」日期（on the second Sunday of May）两套并存，U6 是 `the first … to do` 结构。
语音线本册成对：U1 th /θ/ 与 U2 th /ð/ 对照，U3 oi/oy、U4 ch/tch、U5 au/oa、U6 eer/ign，
R1.2 把 th 的清浊两栏合起来归类，R2.2 把 ch/tch/au/eer/oa/ign 五组一起归类。

**湘少版第一册也已铺完（`en-g3a` 三上，2026-12-26）**：13 组 65 节（10 单元 × 5 + Review 1/2/3 各 5），
`book_label` 为「湘少版 · 三年级上册」，`unit_opener: 0`；页图 p1–p65 共 65 张
（PNG 37.9MB → WebP 7.0MB，19%，PNG 已删净），裁窗 `(0, 2, 533, 726)`、页码绿叶保留在图内；
65 张节页 + 13 张单元页（`en-g3a-u1…u10`、`-r1/r2/r3`）+ 册桥 `en-g3a-unit.html` 共 79 个 HTML；
`check_section_links.py en-g3a` 通过（13 单元 65 节，0 错 0 警告），toc 65 条 href 零缺失、65 处页图引用缺 0。
接湘少时的四条新经验（其余 7 册照此）：

1. **切节粒度换了**（见 §二之三）：一页一节、一单元 5 节，U1–U6 与 U7–U10 两种版式共用一套节号含义。
2. **`unit_opener` 要能关**：湘少单元第 1 页就是 X.1，没有扉页；`build_en_sections_web.py` 原来固定吃 2 页，
   现改成读册数据的 `unit_opener`（默认 2，湘少写 0 → 整块不出）。
3. **G 栏（Read and Act）的台词必须先看图**：文字层只给散句，不给说话人和格序。三上 1.4 初稿把
   「Dino 被网罩住 → Tim 掀网救出」写成了「Tim 先自我介绍、Dino 被球砸」；6.4 把发问的 Benny 写成 Tim；
   7.4（变色龙：树干上 brown、爬上 Dino 背变 green）、8.4（duck→goose→swan 三次改口）、9.4（同一只橘子
   「I don't like」→「I like … now」）、10.4（长寿面 + 小 Dino 玩偶）都是照图才写对的。
4. **片段里的引号只准用中文引号**：`en-g3a` 的 U6 第 6.3 节导读曾用 ASCII 双引号收尾，
   JSON 能写进去但页面会渲染出裸 `"`，与全站口径不符（已改成顿号句式）。

**湘少版第二册也铺完了（`en-g3b` 三下，2026-12-26）**：13 组 65 节，形态与三上完全同构
（U1–U10 各 5 节 + Review 1/2/3 各 5 节），`book_label`「湘少版 · 三年级下册」、`unit_opener: 0`；
页图 p1–p65 共 65 张（PNG 36.1MB → WebP 7.1MB，20%，PNG 已删净），裁窗沿用 `(0, 2, 533, 726)`；
65 张节页 + 13 张单元页（`-u1…-u10`、`-r1/r2/r3`）+ 册桥 `en-g3b-unit.html` 共 79 个 HTML；
`check_section_links.py en-g3b` 0 错 0 警告，`verify.py`：toc 65 href 缺 0、65 处页图引用缺 0、
PNG 65 / WebP 65 / HTML 79。三下补了两条只有整册跑完才暴露的经验：

1. **单元 `goal` 必须 ≤78 字**：册桥卡片正文取 `goal[:78]` 硬切，超长会切在半句上（三下初稿 U3 末尾切成
   「……hot / wet /」、U10 切成「……She's a farmer.」），页面没有省略号提示，读者看不出被截。
   压到 78 字内（R1–R3 也压到 55 字上下），单元页导语仍然读得通。
2. **活动页（E/F 栏）的 box 要报「选项内容」而不是「选项数量」**：三下的 F 栏是听音打钩、连线、涂色、
   数方块一类操作页，只写「四组听音」等于没写；改成「1 A 开车的女司机 / B 穿白大褂的护士 / C 讲台前的女老师」
   这样逐项报，学生不翻页也知道要听什么。
3. G 栏按格序写台词的教训继续生效：三下逐页看图才写对的有 U2（Tim 举作息表对 17:00 电子钟）、
   U4（Tim 送睡帽 → 自己 T 恤太小 → 给玩具狗做小 T 恤）、U6（Dino 喝番茄汁皱脸 → 桌上两梨一苹果 → 再榨）、
   U7（妈妈四步吩咐：报九点 → 刷牙洗脸 → 洗澡 → 上床）、U9（公交上看粉车、大船、急刹 Ouch!）、
   U10（Dino 连猜送货员/农民/医生三次才问 What is he?）；文字层给不出这些顺序。

**湘少版第三册也铺完了（`en-g4a` 四上，2026-12-26）**：**14 组 67 节**，比三上/三下多一组：
U1–U10 各 5 节 + Review 1/2/3 各 5 节 + **新增 `Read More` 2 节**（`RM.1`/`RM.2`）。
`book_label`「湘少版 · 四年级上册」、`unit_opener: 0`；页图 p1–p67 共 67 张
（PNG 38.7MB → WebP 8.2MB，21%，PNG 已删净），裁窗沿用 `(0, 2, 533, 726)`、`dpi_scale 2.0`（1066×1448）；
67 张节页 + 14 张单元页（`-u1…-u10`、`-r1/r2/r3`、`-rm`）+ 册桥 `en-g4a-unit.html` 共 82 个 HTML；
`check_section_links.py en-g4a` 报「14 单元 67 节 错误 0 警告 0 闸门通过」，
`verify.py en-g4a`：toc 67 href 缺 0、67 处页图引用缺 0、PNG 67 / WebP 67 / HTML 82。
四上与前三册的实质差别（下一册 g4b 要不要沿用，得先 `struct_xs.py` 看）：

1. **正文止页变成 p67**（三上/三下是 p65），p68 起才是单元词表（p68 Unit1-4、p69 Unit5-7、p70 Unit8-10）
   与附录（p71–74 Page×2、p75–80 空白、p81 单元列表）。照旧口径「p66 起不出图」会**漏掉两页正文**。
2. **每单元第 4 页变成 F + G 同页**：四上一页一个活动字母，A 首页、B+C、D+E、**F Read and Write + G Read and Act**、
   H+I 各一页，仍是「一页一节」5 节，但 X.4 那一节要同时写两个栏目。
3. **多了 `Let's Read More`（Stories from Around the World）两篇长故事**：p66 Big Bird and Little Fish、
   p67 I Want to Be a Spaceman!。这两页不是附录、有 Activity，所以收进正文当第 14 组：
   组名 `Read More`（短名，避免左栏把「N 节」挤行），单元页 `en-g4a-rm.html`，
   实现方式是 `xs_g4a_build.py` 里给 `no == "RM"` 加了专用 uid 分支（`{book}-rm`），
   `chapter` 直接取组名——`gen_section_links.py` 的整串匹配就能对上 KI 的同名单元（不写「Unit N」前缀）。
4. 四上 G 栏仍是「按格序写台词」的重灾区，逐页读图才写对的：U1 p4（Dino 黑板乱画被制止 → 转去美术教室）、
   U2 p6（姐姐拉窗帘问作息 → 妈妈报 7:30）、U3 p11（说饿 → 食堂点菜五幕）、U4 p21（六格：先猜错狮子才是老虎）、
   U5 p29（Tim 连问跑/跳都说不会 → Dino 反说会飞 → 打乒乓）、U7 p44（红帽从 Dino 头上到小白狗）、
   U8 p49（影院三错：喊人 → 吃喝出声 → 丢盒子）、U9 p54（恐龙爷奶来访，Dino 抢问卧室在哪）、
   U10 p59（Dino 举火柴自称 fire man → 被制止）。
5. E 栏「开放性填空」要标出**可接受答案**：U7.3 的帽子一排里，白色折帽既可写 the nurse's hat 也可写
   the worker's hat（课本只给 cook's / farmer's 两栏示范），写法上按「职业」而非颜色/材料判定，
   节页 box 里两者并列写出来，避免学生以为只有一个正确答案。
6. 四上的 goal 长度同样卡 78 字（三下踩过的坑）：本轮初稿有 6 组超长（u7 94 字最狠），
   合成后用 `max(len(goal))` 自查再压，最后 14 组全部 ≤78。

**湘少版第四册也铺完了（`en-g4b` 四下，2026-12-26）**：**14 组 67 节**，与四上完全同构
（U1–U10 各 5 节 + Review 1/2/3 各 5 节 + `Read More` 2 节）；`book_label`「湘少版 · 四年级下册」、`unit_opener: 0`；
页图 p1–p67 共 67 张（PNG 40.6MB → WebP 8.2MB，20%，**PNG 已删净**，备份在 `E:\Temp\eduatlas-en-pilot\png-backup\en-g4b`），
裁窗**沿用** `(0, 2, 533, 726)`、`dpi_scale 2.0`；67 张节页 + 14 张单元页 + 册桥 `en-g4b-unit.html` 共 82 个 HTML；
`check_section_links.py en-g4b`「14 单元 67 节 错误 0 警告 0 闸门通过」，`verify.py en-g4b`：
toc 67 href 缺 0、67 处页图引用缺 0、PNG 67 / WebP 67 / HTML 82。四下的结构虽然是四上的翻版，仍有五处必须单独记：

1. **裁窗没改，但下沿余量变小了**：四上正文最底 720.9，四下最底是 **p48 的 724.9**，
   `726` 只余 1.1pt 仍容得下（再往上收到 724 会切掉那一页的字，往下放会把页码带进来）。**别照四上「还有 5pt 余量」的印象往下收。**
2. **Read More 是两篇互不相干的独立故事**：p66 `David and the Big, Bad Man`（苏格兰小镇、扔石头）、
   p67 `Golden Monkeys`（金丝猴 Qinmou、砍树与护林），两页各有自己的 `Stories from Around the World` 版头，
   不是四上那种「同一系列两篇」。chapter 仍取组名、靠 `gen_section_links.py` 整串匹配，写法与四上相同。
3. **这两篇是长段落，box 里必须按段抄原文**：p66 两段、p67 三段，节页的 box 用「第一段/第二段/第三段」分段标签把原文排全，
   再做 but 转折、引号 `“home”`、`stop sb. from doing` 这类点读——只写译文的话，学生回到原文找不到依据。
4. **D 栏标题这一册有五种，节标题必须逐页照抄结构量出来的**：`D Listen and Tick`（U1/U6/U8）、
   `D Listen and Match`（U2/U5/U9）、`D Listen, Write and Choose`（U3）、`D Listen and Write Numbers`（U4）、
   `D Listen and Number`（U7/U10）。四上只有 Tick/Match 两种，套上一册会写错节名。
5. **G 栏这次多为「有唯一解」的算题，答案要把算式一起写进 box**：U4.4 故事书 35 + 图画书 30 = **sixty-five**；
   U4.3 缺数题 15+23+26+27=91、100−91=**9**；R2.4 判断第 1 题 23+22=**45**（文中写 fifty-four 是错项，别照着抄）。
   另外 U4.5 的 I 栏是「七个圆、三条线各凑 100」，box 里只写思路不写唯一解——这题解法不唯一。

附一条语音线：本册 H 栏从字母走到字母组合，**U1 `Uu` 长音 /juː/ 与 U2 `Uu` 短音 /ʌ/ 相邻出现（同一字母两种音，全册第一次）**，
U3 `Vv`、U4 `Ww`、U5 `Xx`、U6 `Yy`、U7 `Zz`，之后转组合：U8 `ai` /eɪ/、U9 `ea` /iː/、U10 `ea` /e/（同一组合两种音）。

**踩到一个真坑：删 PNG 之前必须重建一次节页，否则 67 个图全断。** `webp_pages.py` 只产 `.webp`、**不改 HTML 里的引用**；
「页面优先取 `.webp`」是 `section_page.py` 的 `_img()` 在**渲染时**按「同目录有无同名 webp」决定的。
四下这次是先 `section_page.py`、后 `webp_pages.py`，所以 HTML 里字面还是 `p001.png`；
PNG 一删，`verify.py` 立刻报「页图引用 67 缺文件 67」。正确顺序是 `webp_pages.py` → **再跑一遍 `section_page.py`** → `verify.py`，
重建后引用变 `img/en-g4b/p001.webp`、缺文件 0（四下已按此修好，节页截图确认图从 WebP 正常渲染）。
四上当时没撞上，是因为它的节页本来就是在 webp 生成之后才渲的——**这个顺序依赖不能靠运气，按上面四步走**。

**湘少版第五册也铺完了（`en-g5a` 五上，2026-12-26）**：**14 组 67 节**，组数与四上/四下相同
（U1–U10 各 5 节 + Review 1/2/3 各 5 节 + `Read More` 2 节）；`book_label`「湘少版 · 五年级上册」、`unit_opener: 0`；
页图 p1–p67 共 67 张（PNG 32.3MB → WebP 7.5MB，23%，**PNG 已删净**，备份在 `E:\Temp\eduatlas-en-pilot\png-backup\en-g5a`），裁窗沿用 `(0, 2, 533, 726)`、`dpi_scale 2.0`；
67 张节页 + 14 张单元页（`-u1…-u10`、`-r1/r2/r3`、`-rm`）+ 册桥 `en-g5a-unit.html` 共 82 个 HTML；
`check_section_links.py en-g5a`「14 单元 67 节 错误 0 警告 0 闸门通过」，`verify.py en-g5a`：
toc 67 href 缺 0、67 处页图引用缺 0（字面已全是 `.webp`，所以删 PNG 后复跑仍缺 0）、
删 PNG 后 PNG 0 / WebP 67 / HTML 82。本册与四上/四下的差别：

1. **每单元第 5 页栏序倒过来：H 在前、G 在后**，且**本册只有 A–H 八个活动，没有 `I Let's Have Fun`**，
   所以 5 节切法仍是 A / B·C / D·E / F / 第 5 页，但第 5 节标题要写成「G Let's Write · H Let's Learn to Learn」——
   照四上/四下写「H · I」会指到一个不存在的栏目。
2. **正文最底 720.9（p1–p67 全同，p68 起附录才 721.4）**，`726` 余 5.1pt，比四下（724.9）宽松、比四上（720.9）相同；
   四上/四下/五上三册的裁窗可以共用，但每次仍要 `measure_text_bottom.py` 复核。
3. **D 栏标题这一册十个单元全叫 `D Read and Act`、E 栏全叫 `Let's Chant`**（四下是五种的混合），
   节标题写法因此可以统一，但也意味着「看得像同一套」——**别拿四下的节名表来套**。
4. **E 栏歌谣的字母组合序列**：U1 `ee`、U2 `oa`、U3 `oo` 长、U4 `oo` 短、U5 `ou`、U6 `ar`、U7 `ay`、U8 `er`、
   U9 `ir`、U10 `or`。两处要提醒学生：`er` 在 worker 里读 /ə/、在 her 里不读；U10 的 `or` 多数读 /ɔː/（horse/fork/forty/short），
   但 **work 里的 or 读 /ɜː/**，和第 6 单元 work hard 撞过，节页里单独点了一句。
5. **G 栏多为「有唯一解」的填表/写话，答案要连算式与词序一起写进 box**：U1.5 四空（name / is / has / look 或 wears）、
   U2.4 四人点餐表、U3.4 六空（computer / email / take / paint / search / play）、U3.5 四空、U5.4 五题 T/F = F/T/T/T/F、
   U6.5 十六件衣物价目（合计对 200 元）、U8.5 五空、R3.4 C 六配图 = **1-F 2-A 3-B 4-C 5-E 6-D**、
   R3.4 D 四空 = **shopping / dinner / food / welcome**（末空靠 `stay up late to` 后的动词原形定死）。
6. **D 栏人物仍是 Tim 与 Dino，「朋友」这种代称会写错**：9.3 初稿把「Don't worry. I can fix it.」写成「朋友」说的，
   读原页才发现是小狗 Puppy 咬坏 Dino、**Tim 抱着 Dino 修**、修好后 Dino 说 I'm happy now, thank you Tim。
   这是三上第 3 条教训的第五次复现——G/D 栏台词一律先看图。
7. **Read More 两篇仍是互不相干的独立故事**：p66 `The Story of Nian`（年兽怕红）、p67 `A Big Fire`（农场火灾寓言），
   各有自己的版头与 Activity（p66 画年兽并问答、p67 四张照片判 G/B = 烤肉 G、森林大火 B、蜡烛 G、壁炉 G），
   box 按段抄原文（p66 四段、p67 五段）；p67 还有个形态要留神——**火会说话**（`The fire asks, “Do you want a big fire?”`），
   引号里的台词不能当成旁白改写。
8. **goal 78 字闸门第三次踩到**：本轮初稿 u2 83 / u6 81 / u7 81 / u8 83，压到全册最长 77 字。合成器本身就打
   「goal 超 78 字」清单，跑完先看这一行，别等册桥卡片切成半句才发现。

**湘少版第六册也铺完了（`en-g5b` 五下，2026-12-26）**：**17 组 66 节**，
= **12 个单元 × 4 页**（不是前十册的 10×5）+ **4 个 Review 各 4 页** + `Read More` 2 节；
`book_label`「湘少版 · 五年级下册」、`unit_opener: 0`；裁窗仍 `(0, 2, 533, 726)`、`dpi_scale 2.0`、`off=7`；
66 张节页 + 17 张单元页（`-u1…-u12`、`-r1…-r4`、`-rm`）+ 册桥 `en-g5b-unit.html` 共 **84 个 HTML**；
页图 p1–p66 共 66 张（PNG 38.5MB → WebP 7.5MB，19%）。本册与四上/四下/五上的差别：

1. **一单元只有 4 页，栏目改用全名**：p1 `A Let's Listen and Say`、p2 `B Let's Learn` + `C Let's Practise`、
   p3 `D Let's Read`、p4 `E Let's Write` + `F Let's Have Fun`，所以节是 **X.1–X.4**。
   四上/四下/五上那套「5 页 5 节、第 5 页 G/H 栏」**整段不能套**。
2. **Review 也是 4 页起 4 节，顺序固定**：`Let's Know More`（p29 那页是三个节日 / p45 城市里的三处地方 /
   p13 上网查三种吃虫植物）→ `Assessment A·B`（全听力，无文字可抄）→ `Assessment C·D`（读写）→ `E I can do it` + `F I like to do it`。
   p30 与 p62 这两页**文字层几乎全空**（只有题号与图），节页正文只能写「考什么 + 怎么听」，别硬凑原文。
3. **正文止 p66**：p65–p66 是 `Let's Read More` 两篇（p65 `David and the Big, Bad Man` 苏格兰、p66 `The Old Man and the Mountains` 愚公移山），
   p67 起才是词表附录。`measure_text_bottom.py` 对 p1–p82 一律报 **724.1 / 723.9**（整页同值，疑为页框线不是文字），
   所以 726 下沿只剩 1.9pt，比五上（720.9，余 5.1）更紧——**别以为 724 是正文底，就放心加窗**。
4. **两篇 Read More 主题是呼应的**（弱小对强大：矮个子对巨人、老人对两座山），
   与五上「两篇互不相干」不同，节页可以对照着写一句；答案 p65 选第二项（throws a stone into the man's eye）、
   p66 Y/Y/N/Y（Zhi Sou 只嘲笑没帮忙）。
5. **唯一解清单**（都写进 box，别留空）：
   11.2 十人成绩名次 = **1 Henry 14″00 · 2 Peter 14″11 · 3 David 14″31 · 4 Tom 14″35 · 5 Bob 14″40 ·
   6 William 14″43 · 7 Nick 14″50 · 8 Paul 15″02 · 9 Mike 15″08 · 10 Frank 15″12**（秒数越小越快）；
   R3.3 C 五句 = **F / T / F / F / T**、D 三空 = **left / go along / right**；
   R4.3 C 三选 = **A / B / B**、D 五答 = Last Saturday / It was sunny. / Lingling and Lucy. / Peter. / They were so excited.；
   R2.3 D 四节日 = **8th March、12th March、10th September、1st October**；
   10.4 E 四城天气 = windy / rainy / sunny / cloudy；9.3 判断题 = **T / F / F / F**（他只是帮补语文，不是语文老师）。
6. **地图题的「左右」一律以走路的人为准**：R3.3 D 是本册最容易写错的一题（红点向东 → 第一个路口 West Street、
   第二个 East Street → 北边是火车站 → **左转**、沿线走车站落**右手边**）。
7. **goal 78 字闸门第四次踩到，而且踩得最狠**：初稿 7 处超长（u2 **109**、u1 88、u8 85、u7 84、u5 82、u3 81、u10 80），
   压到全册最长 **77**（u9）。合成器那行「goal 超 78 字」要当硬闸看。
8. **PNG 已删净**：本轮按「gen → webp → 合成 → 链接 → 单元页 → 节页 → verify」走，HTML 字面全是 `.webp`（`.png` 命中 0），
   所以删图后复跑仍缺 0：`verify.py` = toc 66 href 缺 0、66 处页图引用缺 0、**PNG 0 / WebP 66 / HTML 84**。
   66 张 PNG（38.5MB）已备份到 `E:\Temp\eduatlas-en-pilot\png-backup\en-g5b`，删前逐张核过文件名 + 字节数（0 处不符）、每张都有同名 `.webp`。
9. **本册答案是「开放题」的那几处要留两种都可**：R1.3 D 四句看图写话（Peter 听音乐 / Anne 看电视 / Mingming 看书 /
   Lingling 做风筝）、5.4 E 五空（Word Bank 六选五，顺序合理即可）、4.4 E 两条舍规、8.4 E 两空指路——
   box 里给「可用答案 + 判断办法」，不要写成唯一解。

**湘少版第七册也铺完了（`en-g6a` 六上，2026-12-26）**：**14 组 67 节**
（U1–U10 各 5 节 + Review 1/2/3 各 5 节 + `Read More` 2 节），`book_label`「湘少版 · 六年级上册」、`unit_opener: 0`；
页图 p1–p67 共 67 张（PNG 35.3MB → WebP 7.8MB，22%，**PNG 已删净**，备份在 `E:\Temp\eduatlas-en-pilot\png-backup\en-g6a`；2026-12-27 8 册收官后统一清）；
裁窗沿用 `(0, 2, 533, 726)`、`dpi_scale 2.0`；67 张节页 + 14 张单元页 + 册桥 `en-g6a-unit.html` 共 **82 个 HTML**；
`check_section_links.py en-g6a`「14 单元 67 节 错误 0 警告 0 闸门通过」，`verify.py en-g6a`：
toc 67 href 缺 0、67 处页图引用缺 0、PNG 67 / WebP 67 / HTML 82。本册与五上/五下的差别：

1. **每单元第 1 页多一个目标框**：p1 顶部有 `Objectives & Tasks of Unit N` 两行（如 U1「Talk about what you did during
   the holidays / Introduce your hometown or cities in China」），这是五上、五下都没有的；写进 X.1 的 box，标题用「本单元两件事」
   （U2 是三件），别漏——它就是本单元的落点，册桥 goal 也按它写。
2. **栏目全部改回全名，且 `A` 换成 `Look`**：p1 `A Look, Listen and Say`（五下是 `A Let's Listen and Say`）、
   p2 `B Listen and Learn` + `C Let's Practise`、p3 `D Let's Read`、p4 `E Let's Write` + `F Let's Learn to Learn`、
   p5 `G Let's Chant` + `H Read and Think`。五下那套「D Let's Read / E Let's Write / F Let's Have Fun」不能套。
3. **`dump_ord.py` 在 p4/p5 会把右栏排到左栏前**（U2/U3/U5/U8/U9/U10 报「先 F 后 E」），
   但按 x 坐标 E 恒在左（x≈52）、F 在右（x≈251–436），G 恒在左、H 在右——**按 x 判栏，别按 dump 的行序改标题**。
4. **Review 的 `Let's Know More` 占两页五节**：第一页（p16 Travelling around China / p36 Outings, picnics and parties /
   p61 Let's compare!）→ 第二页（p17 Flying to the moon / p37 Services for the elderly / p62 Let's save water!）→
   `Assessment A·B`（全听力）→ `Assessment C·D`（读写）→ `E I can do it` + `Self-Assessment`。
   五上/五下的 Review 是「Let's Know More 一页 + Assessment 两页 + I can do it」，页数分配不同，别照抄节名。
5. **正文止 p67**：p66–67 是 `Let's Read More` 两篇（p66 `A Helping Hand` 纽约地铁站扶老人、p67 `Two Trees` 加拿大圣诞转送圣诞树），
   **两篇都落在「给与帮」上**（五下也是呼应型，五上是不相干的两篇）；p68–p70 单元词表、p71 起附录、p81 有 `1=H` 歌曲。
   `measure_text_bottom.py` 报 p1–p68 一律 **720.9**、p69/71/73 才 721.4，所以 726 下沿余 5.1，与五上同宽。
6. **唯一解清单**（都写进 box）：
   8.3 D 四题 = **✔ ✔ ✘ ✔**（第 3 题 Judy 才是小的那个）；
   8.2 C 四条线 = the second shorter than the third / the first the shortest / 第四线照图比；
   4.3 表格 = 北京 `Saturday · sunny and cool · go to the park, go to the zoo, have fun` / 广州 `Next Monday · a big storm · stay at home, park cars in safe places`；
   R1.4 C 六空 = **went / had / went / learned / do / write**、D 五句 = celebrating the Mid-Autumn Festival / eating mooncakes / drinking tea /
   enjoying watching the moon / very happy；
   R2.4 C 四句 = three pots of yogurt / some fruit / some bread and candy / meet（at the park at eight o'clock）、
   D 三空 = **cloudy / light rain / heavy rain**（表上 New York 6–9℃ cloudy、London 6–10℃ light rain、Sydney 22–25℃ heavy rain）；
   R3.3 B 三组 = **shorter+taller / longer+shorter+shortest / bigger+smaller+white cat**；
   R3.4 D 六空 = **talk / decorate / gifts / eat / sing / celebrate**；
   RM p66 四题 = **Y / Y / Y / N**（回报是信 + 六张电影票，不是钱）。
7. **goal 78 字闸门这册一次过**：初稿最长 73（U10），合成器「goal 超 78 字：无」——五下踩过 7 处之后，
   这册写 goal 时就按住「一句问 + 一句答 + 一个能力」三截写。
8. **G 栏语音是十个双辅音连缀**：U1 `gl`、U2 `pl`、U3 `sl`、U4 `br`、U5 `cr`、U6 `sk`、U7 `sm`、U8 `sp`、U9 `st`、U10 `str`；
   与五上的 `ee/oa/oo/ou/ar…` 元音组合完全换了一套，节页要按辅音连缀讲「不插元音」，别讲成长短音。

**湘少版第八册（最后一册）也铺完了（`en-g6b` 六下，2026-12-26）**：**13 组 56 节**
（U1–U9 各 4 节 + Review 1/2/3 各 4 节 + `Read More` 四个故事**八页八节**），`book_label`「湘少版 · 六年级下册」、`unit_opener: 0`；
页图 p1–p56 共 56 张（PNG 29.8MB → WebP 6.3MB，21%，**PNG 已删净**，备份在 `E:\Temp\eduatlas-en-pilot\png-backup\en-g6b`；删后复验 HTML 70 / 页图引用 56 / 缺 0 / 引用 .png 0）；
**裁窗 `(0, 2, 533, 742)`——八册里唯一一册不是 726**（见下第 4 条）、`dpi_scale 2.0` 出 1066×1480；
56 张节页 + 13 张单元页 + 册桥 `en-g6b-unit.html` 共 **70 个 HTML**；
`check_section_links.py en-g6b`「13 单元 56 节 错误 0 警告 0 闸门通过」，`verify.py en-g6b`：
toc 56 href 缺 0、56 处页图引用缺 0、PNG 56 / WebP 56 / HTML 70。四张截面目检（2.3 / 8.4 / RM.3 / RM.6）+ 册桥全部通过。
本册与六上的差别：

1. **单元只有 4 页**（六上是 5 页）：p1 `A Let's Listen and Say` / p2 `B Let's Learn` + `C Let's Practise` / p3 `D Let's Read` /
   p4 `E Let's Write` + `F Let's Have Fun`。**没有 G 语音栏、没有单元首页目标框**，形态与五上/五下同型，六上那套「A Look」「G Let's Chant」
   「Objectives & Tasks」不能套。
2. **9 个单元而不是 10 个**，Review 各 **4 页**：`Let's Know More` 一页（p13 运动 / p29 四地季节 / p45 聚会六步）+
   `Assessment A·B`（听力）+ `C·D`（读写）+ `E I can do it` + `F I like to do it`——一句话一页四面切四节，与六上「Know More 占两页五节」不同。
3. **Read More 是四个故事、每个故事「故事页 + Activities 页」共 8 节**（p49–56）：`The Flute Player`（吹笛人带走老鼠）、
   `I Want to Be a Spaceman!`（Andy 与曾祖父 Neil Armstrong）、`Write It on a Stone`（沙上写伤心、石上写好话）、
   `I'll Miss You!`（小学毕业、周杰一家搬去北京）。组名沿用六上的 `Let's Read More · Stories from Around the World`，
   **8 节的 RM 组在 `gen_section_links` 里正常排，不用改脚本**；Activities 页每页三题，多为开放题（喜好勾选、说自己），
   只有第 2 题是判断型，答案要按故事内容给。
4. **裁窗必须单独量**：`measure_text_bottom.py 六年级下册` 报 p1–p69 一律 **734.1**、p70 起附录才 726.0；
   照前七册的 726 会切掉正文下沿 8pt（人教帕 734 那册的经验反过来了），所以下沿取 **742**（余 7.9）。
   p49 图目检确认页码「1」完整在图内。**跨册套 726 是这册唯一会踩的结构坑。**
5. **正文止 p56**：p57–p69 是练习附录、p70 起词表，一律不出图；四个故事之后没有单元词表页。
6. **唯一解清单**（都写进 box）：
   2.3 三题 = **(c) Fairy tales / (c) Read more books / 配对：仙子→fairy tale、实验→science book、飞碟地球→space story**；
   3.3 三问 = 80 岁 / 太极 + 长走 / 米饭配菜鱼鸡，五判断 = **(b)(d)(e) ✔**、(a)(c) ✘；
   4.3 六题打钩**全 ✔**（六句都与短文意思一致）；
   5.3 三题 = 四季 / **(d) Winter** / 同季 England·Canada·USA·Germany，不同季 Australia·New Zealand；
   6.4 E 五句 = dance / learn to play the piano / write to his friends / fly his kite / sing English songs；
   7.4 E 五空 = **tired / happy / difficult / clever / hungry**；
   8.3 六图 = picnic in the park / class party / play games / see a film / go to the museum / **She goes shopping**；
   8.4 E 六空 = **party / games / songs / clothes / cakes / International Children's Day**，
   F 纵横 = **watch / sang / home（横）· party / cakes / games（竖）**；
   9.4 E 四配对 = Big Ben→英国、Eiffel→法国、Golden Gate→美国、Great Wall→中国；
   R2.3 C = stars·is / a ball·water and land / moon·a ball，D 六空 = **Tree Planting Day / warm and nice / got up early / with his friends / worked hard / make the place beautiful**；
   R3.3 C 五句 = **the USA / France / China / Australia / the UK**；
   RM.2 活动 2 = **(d) A rat**；RM.6 活动 2 = 左栏四条全钩、右栏只钩 (c)(d)。
7. **goal 78 字闸门一次过**：初稿最长 77（RM），合成器「goal 超 78 字：无」。
8. **本册两处文案初稿写错、目检时改净**（照六上的流程，四张截图不是走过场）：2.3 第 3 题原来把三张图写成「科学书=实验器材、
   童话=城堡仙子」，实际左图是仙子、中图是两个孩子做实验、右图是飞碟与地球，改成按图逐一配对；7.1 的 goal 原来写了
   `I'm not good at …`，但本册没有这个说法，改成正文里真有的 `I'm not clever.`。
9. **生成器口径**：`scripts/gen_en_pages.py` 加 `BOOKS["en-g6b"]`（裁窗 742、pages (1,56)）；
   合成器 `E:\Temp\en-sec\xs_g6b_build.py` 从六上版派生，只需把 `glob("xs_g6a_*")` 改成 `xs_g6b_*`
   （`ki.note` 已是「Read More 四个故事八页八节」，不用再改）。

**人教·PEP 旧版第一册也已铺完（`en-rm-g5b` 五下，2014 年版，2026-12-26）**：7 组 46 节
（6 单元 × 7 节 + Recycle 1/2 各 2 节），`book_label` 为「人教版（PEP）· 五年级下册」；
页图 p2–p69 共 68 张（PNG 53.6MB → WebP 7.0MB，13%，PNG 已删净），裁窗 `(14, 2, 508, 706)`、页码保留在图内；
46 张节页 + 8 张单元页（`en-rm-g5b-u1…u6`、`-r1/-r2`）+ 册桥 `en-rm-g5b-unit.html` 共 55 个 HTML；
`check_section_links.py en-rm-g5b` 通过（8 单元 46 节，0 错 0 警告），toc 46 条 href 零缺失、
72 处页图引用缺 0。这册与精通六册的三处实质差别：

1. **节的粒度变细**：精通一节 = 一课时 = 2 页；PEP 一页一栏目，所以 7 节里有 6 节是单页
   （只有 X.6 读写课吃两页：Read and write + Let's check & wrap it up）。
2. **单元内多了「语音课」独立成节**（X.3 Let's spell：cl/pl → gr/br → sh/ch → th → ng/nk → wh），
   六册精通是把字母读音塞进 Lesson 3 的 B 栏，这里给了独立一节，左栏能直接点开练语音。
3. **复习单元叫 Recycle 而不是 Revision**，内容形态也变了：R1 是「给朋友打电话约周末 + 爸爸的夜班作息表
   + 悉尼四月来信 +  Stevenson 的 Bed in Summer 找韵词」，R2 是「夏令营听力 + 三十天月份歌 + 照片五问 + 物主代词找朋友」，
   都是跨单元混练，没有新语言点。

五下的语法主线只有两条，但铺得很开：**时间/日期表达**（at 钟点 → in 月份 → on 具体某日 → 序数词 1st–31st，
U1–U4 一路递进）与**「谁的 / 正在做」**（名词性物主代词 my–mine 全表 + 现在进行时，U5–U6）。
中国特色内容也集中在这册：生日吃长寿面、中秋月饼、端午粽子、植树节、国庆节。

五下收尾时修掉两个**只在 PEP 版暴露**的显示缺陷（代码已改、整链重跑，闸门复过 0 错 0 警告）：

1. **册桥导语的原页数**：`build_en_sections_web.py` 原来用 `n_pages`（页图引用处计数 = 56）报「N 张教材原页」，
   而实际出图 68 张（读写课两页一图合并、附录不出图 → 引用数天然小于页数）。新增 `book_pages`
   （按 `knowledge_index` 单元页码范围求和）并改成 `{book_pages or n_pages}`；`n_pages` 留给单元页 footer。
2. **单元页「本单元 7 节」的页码与顺序**：`gen_section_links.py` 的 `parse_pages()` 旧实现先抓 footer 里
   任意「a–b」范围，PEP 单页节的 footer 是「（第 4 页）· …（教材第 2–11 页）」，于是抓到单元范围 2–11，
   整单元 7 节同页码 → `sort_key` 首键全等 → tail 兜底把 `2.b` 排到 `2.1` 前。两处都改：
   `parse_pages()` 按出现顺序取第一个「第 X 页 / 第 X–Y 页」；`tail` 改成数字节号恒在字母节号之前
   （`(1, 字母, n)` vs `(0, "", n)`），字母之间按字母序。修完精通 6 册重跑 `gen_section_links` 数据一字未变
   （它们 footer 本来就是节范围在前，属同口径）。

三上·三下踩过、已修掉的四个通用缺陷（其余册照抄即可，别再踩）：

- `gen_section_links.py` 的 `sort_key()` 原本 `int(a)`，遇复习单元节号 `R1.1` 直接抛 `ValueError`。
  改为「剥出数字做次级序 + 非数字前缀排后」，任何 `R1.x / 复1.x` 类节号都能排。
- `build_en_sections_web.py` 的单元顺序原本 `sorted(units)`，按 unit_id 字母排会把 `r1/r2` 顶到
  `u1` 前面。改为按 `knowledge_index.json` 的 `units[]` 顺序（教材顺序），再加兜底补漏。
- 复习单元不是「Unit R1」：`no` 为 `R1/R2` 时标题与册桥卡片只写 `Revision 1`。
- **toc 里的 href 必须保留节号原样大小写**：节页文件名由 `no.replace('.','-')` 生成，
  复习节是 `en-rm-g3b-R1-1.html`（大写 R）。手写 toc 时若顺手 `.lower()`，Windows 上照样点得开，
  部署到区分大小写的静态托管就会 404。三上已回头修正 4 处。

## 五之二、配套音频（2026-12-27 落地）

素材是 `raw_material/elementary-school/english/` 下两个扁平目录：`audio_人教版`（550 mp3 / 790 MB）、
`audio_湘少版`（151 mp3 / 578 MB）。**16 册里只有 12 册有音频**：缺人教 PEP 五下/六下
（`en-rm-g5b` / `en-rm-g6b`）与湘少五下/六下（`en-g5b` / `en-g6b`）——这 4 册节页与单元页不出音频卡、也不留空占位，只在册桥页 `<book>-unit.html` 给一句「本册暂无配套音频」。

**两套粒度完全不同**（决定了 UI 只能一套组件、两种填法）：

| 教材 | 粒度 | 落到哪 |
|---|---|---|
| 人教（精通/ PEP） | 课时 × 板块 `Unit 1 Lesson 1 A Let's talk`，附 `Unit N Vocabulary`、`Revision N B/D` | 节页（`1.1` 挂 A/B/C 三条，`R1.1/R1.2` 挂 Revision 板块）；单词表进单元页 |
| 湘少 | 整单元一条 `Unit 1`，另有 `Let's Know More` / `Assessment I–III` / `Songs 1–2` / `Vocabulary` / `Word List` / `Structures` / `Alphabet` / `Classroom Language` | 节页只出「整单元录音」（本单元任何一节都能听整段），附录按印刷页归到单元页 |

**命名体例混杂且大量重复**，所以认领不能靠人名硬编码：

- 人教同一册常有 2–3 套并存（`…英语（精通） 三年级 上册 - Unit 1 …` / `…英语三年级下册 - Unit 1 …` /
  `…义务教育教科书•英语 三年级上册 - Unit 1_Lesson 1_A …` / `…- 01 Unit 1 …` 带盘号），
  550 个文件归一化后只有 403 组内容；
- 湘少是「`P16 Let's Know More_Greetings`」与「`Greetings`」两套同录音，另有 `…C.mp3.mp3` 双点号脏名。

认领口径（`scripts/en_audio_map.py`）：归一化抽（册, 单元, 课, 板块）→ 按命名体例分「套」→
**每册选覆盖 key 最多的那套作主套，主套内同一 key 取体积最大的那份，主套缺的 key 再从副套补**
（= 用户 2026-12-27 定的「文件最大且整套齐全」）；主套里若只剩「A」「B 2」这种被删了板块名的文件名，
到副套借一个更完整的标签，但音频本体仍取主套。

**转码与落盘**（`scripts/en_audio_build.py`）：**编码按目标文件后缀自动选**，换格式只改
`en_audio_map.py` 的 `EXT` 一处，build 脚本不用动。

- `.m4a`（现役，2026-12-27 起）：AAC 32 kbps / 单声道 / 44.1 kHz + `-movflags +faststart`。
  选它而不是 Opus 的唯一理由是兼容性：Ogg 容器 Safari（macOS、iPad、iPhone）不支持，m4a 全平台原生可播。
  实测 12 册 501 条合计 **141.9 MB**（原 64k MP3 325.9 MB，省 56.5%，与 Opus 32k 的 144 MB 基本持平）——
  教材录音都是语音，AAC 32k 单声道的平均码率落在 20 多 kbps。
- `.opus`：libopus 32 kbps / 单声道 / 48 kHz VBR，体积与 m4a 相当；只有明确「只面向 Chrome/Edge」时才用。
- `.mp3`：旧口径 64 kbps（语音 22.05 kHz 单声道、歌曲 44.1 kHz 立体声），保留作回滚。

ffmpeg 走 `imageio-ffmpeg` 自带的二进制（`pip install imageio-ffmpeg`，不必装系统 ffmpeg；自带
libopus 与 aac 编码器）。落 `output/web/prim/en/<book>/audio/`，与 `img/` 平级、扁平，文件名规整为
`u1-l1-a.m4a` / `r1-1-b.m4a` / `u1-vocab.m4a`（人教）、`u1.m4a` / `lkm-greetings.m4a` / `as-assessment-i.m4a`（湘少）。

**音频不进 git**：`.gitignore` 里有 `/output/web/prim/en/*/audio/`，重建只需
`python scripts/en_audio_map.py && python scripts/en_audio_build.py`（幂等，已有文件跳过，`--force` 重转）。

**数据层** `data/derived/en/<book>/audio_map.json`（indent=1 + LF）：

```json
"sections": {"1.1": [{"label":"A Let's talk","file":"audio/u1-l1-a.mp3",
                      "src":"（原始文件名）","kb":392,"dur":16.7,"scope":"sec"}]},
"units":    {"u1": [{"label":"Unit 1 单词","file":"audio/u1-vocab.mp3","scope":"vocab"}],
             "lkm-greetings": [{"label":"Let's Know More · Greetings","page":16,"scope":"apx"}]}
```

`scope` 决定能不能漂到节页：只有 `sec`（本节板块）与 `unit`（湘少整单元录音）进节页，
`vocab` / `apx` 只在单元页摆——否则没有配套音频的 Fun time / Story time 会挂上一条 Unit Vocabulary。

**渲染**：`section_page.py` 的 `audio_card(sec)` 插在 `h1` 下 meta 之后（`.sec-audio` 卡，CSS 走
`web/templates/section_audio.css`，只在有 `audio_map.json` 的册拼进去，无音频的册产物与以前逐字节一致）；
`build_en_sections_web.py` 的 `unit_audio_rows()` 在单元页「单元原页」之后出「本单元音频」（卡头不写
「单元音频」小标：上面已有同名 `h2`；湘少整单元只有一条录音，提示语换成「整单元一条录音，含本单元各课时内容」）。
注意单元页的 CSS 拼法不能照抄节页：`css_for()` 只给纯 CSS、`CARD_CSS` 自带一对独立 `<style>…</style>`，
必须写成 `"<style>" + css_for(...) + audio_css() + "</style>" + CARD_CSS`，否则基础样式整段落进 head 当正文显示。
全页**只有一个 `<audio preload="none">`**，板块按钮只换 `src`（换板块时 `au.load()` 显式归零），
另有播放/暂停、进度点选（键盘 ←/→ ±5s）、0.75/1/1.25/1.5 倍速、单段循环，以及按文件记在
`localStorage` 的断点续播。**不做句级点读**：录音是整段录的，没有时间戳，切不到句；
现实的交互上限就是板块级播放（等于教材点读笔按板块按一下）。

验收（2026-12-27，AAC 32k 口径）：`audio_map` 12 册 501 条、`audio/*.m4a` 合计 **141.9 MB**
（原始素材 1.37 GB，压到 10%；同一批内容先按 64k MP3 落过 325.9 MB，换 m4a 后设备占用再降 56.5%）；
16 册 996 页里 487 页有音频卡、727 处 `data-src` 引用、缺文件 0、页内 `.mp3` 残留 0、每页 `<audio>` ≤ 1；
12 册 `check_section_links.py` 全过；无音频的 4 册只有册桥页一处提示（产物 diff 限于 `<book>-unit.html`）。
实操验收（Chrome headless 注入点击）：`data-src` 全是 `.m4a`、播放启动、拖到 8.35s、倍速 0.75、
循环 `aria-pressed=true`、切板块 `src` 变更且进度归零。

## 六、还没做（按顺序）

1. ~~铺完 G3A 之外的 5 个单元~~ ✅、~~第二册 G3B 整册~~ ✅、~~第三册 G4A 整册~~ ✅、
   ~~第四册 G4B 整册~~ ✅、~~第五册 G5A 整册~~ ✅、~~第六册 G6A 整册~~ ✅
   （2026-12-26，**精通 6 册 204 节全部落页**，闸门均 0 错 0 警告）
2. ~~第五册 G5A~~ ✅、第六册 G6A ✅ → **精通 6 册全部落页**；~~五下 G5B~~ ✅（PEP 旧版第一册，46 节）
3. ~~六下（PEP 2014，78 页）~~ ✅（2026-12-26）：节号规则沿用五下但没有 Let's spell ——
   六下正文 8 页是「A talk / A learn / B talk / B learn / Read and write（2 页）/ Let's check & wrap / Story time」，
   故一单元 7 节 = X.1–X.4 + X.5（读写两页）+ X.6（检查与归纳）+ X.b；
   末尾 Recycle 是「Mike's happy days」，**Day 1–8 一天一页、Day 8 占 p49–50**，再 + Story time，
   切 9 节（`R.1`…`R.8`、`R.b`，chapter 统一写 `Recycle`，单复习单元不会撞候选）。
   全册 4×7 + 9 = **37 节**，页图 p2–p51 共 50 张（PNG 42.9MB → WebP 5.8MB，13%，PNG 已删净），
   裁窗 `(14, 2, 508, 706)`（页码块与五下逐项一致、正文最底 p19 的 694.4，页码保留在图内）。
   闸门 `check_section_links en-rm-g6b`：5 单元 37 节 0 错 0 警告；`verify.py`：toc 37 href 缺 0、
   52 处页图引用缺 0、PNG 50 / WebP 50 / HTML 43（37 节页 + 5 单元页 + 册桥）。
   - 片段文件只有 5 个（`g6b_u1…u4.json` + `g6b_r.json`），合并脚本 `merge_g6b.py`；
     复习节全在一个 Recycle 单元里，所以没有五下那种「toc 合并、chapter 分开」的问题
4. **接路由**（2026-12-26 起做，分两半）：
   - ✅ 已做（不动注册表，先让入口通）：
     - `scripts/build_en_web.py`：新增 `bridge_books(prefix)` / `bridge_cards()`（当时叫 `rm_books()` / `rm_cards()`，只认人教），英语书架页（`output/web/en/index.html`）
       顶部先出「小学 · 人教版 · 8 册（精通 6 + PEP 五下/六下）· 节页体系」一段，8 张卡直连各册册桥
       `../prim/en/<book>/<book>-unit.html`；卡上数字全现算（`section_links.json` 数单元与节、`page_crops.json` 数原页），
       判据是「派生数据 + 册桥文件都在」，所以以后接湘少同一套、不写死名单。
       湘少 8 册与初中 5 册两段原样保留在下，标题句改成「湘少版小学 8 册 + 初中 5 册」，页头册数改成现算（8+8+5=21）。
       重建只需 `python scripts/build_en_web.py --prep`（只重出书架 + 预备页，不动 13 册老册页）。
     - `scripts/build_shelf.py`：`book_href()` 加 `en` 分支，`en-rm-*` 且有册桥 → `prim/en/<book>/<book>-unit.html`，
       否则落老册页；新增 `EN_DERIVED` 常量。这一支现在只在注册表登记后才会被走到。
     - 引用核对：书架 22 个 href/src、8 张册桥各 43（五下 55）条引用全部命中，缺 0。
   - ✅ 注册表已登记（2026-12-26，用户拍板「要」）：`data/subjects.json` 里 en 新增一张卡
     `en-rm-pri` / label「小学英语 · 人教版」/ `href: en/index.html#rm` / 8 册 id；
     `book_names` 补 8 行，写法是「英语 六年级下册（人教 PEP）」这种，精通册标「人教·精通」。
     册数：71 → 79（小学 32 → 40 册），首页「册」「册已改版」「节课页」「还没换成新版」四处数字全部跟着变。
   - ✅ 首页跟着改的三处（`scripts/home_guide.py`）：
     - `_tabs()`：英语不再整科跳过，改成「只把已进节页族的那些册建页签」，页签名「英语·人教」（8 册）：
       湘少那 8 册还是一册一页，留在 05 其余科目里，两边不混。
     - `sec_counts()`：英语 toc 的 ch 是 `Unit 1 …` / `Revision 1` / `Recycle`，没有「第 N 单元」，
       原来会显示「0 单元」；现在英语改数 `section_links.json` 的单元数（复习单元在左栏被合并成一条，数 toc 会少）。
       页签实测：8 册 · 61 单元 · 287 课时（精通 48 + 五下 8 + 六下 5）。
     - `sheets`（节课页）加上英语 287：889 → 1176；`new_books` 会因页签自动 +8：24 → **32**；
       `n_old` = 79 − 32 = **47**（= 湘少 8 + 初中 29 + 高中 10）；05 其余科目表的 skip 改成 `("en-rm-pri",)`。
   - ✅ 搜一搜纳人教（2026-12-26）：
     - `scripts/build_search.py` 新增 `en_rm_rows()`：一行一个单元，从 `knowledge_index.json` 取
       单元目标（→ `th`）、词表（→ `w`，`[[词, 义], …]` 拼成「taller 更高 · …」）、句型 + 节标题（→ `s`）。
       `u` 只放 `unit_id` 的尾段（`u1`/`r1`），因为要拼成单元页文件名 `<book>-u1.html`；实测 61 行（精通 48 + 五下 8 + 六下 5），
       61 个深链全部存在、`th/w/s` 无空字段；猜词抽测 taller / shoe / weekend / recycle / goalkeeper 命中都对。
     - `data/subjects.json` en 下新增 search 分组 `enrm`（label「英语 · 人教版」，order 31，
       href `prim/en/{b}/{b}-{u}.html`，probe `knowledge_index.json`，data_dir `en`）；
       browse（按册看）也加一条同 kind 分组，href `en/index.html#rm`，8 张册卡靠 `__BOOKHREF` 直跳册桥（已核到 8 条）。
     - `web/templates/search.html`：短词规则原来只对 `kind === "en"` 生效（一个字母、the/how 会命中整册），
       改成 `en` 与 `enrm` 一起管。
     - 效果：搜一搜 61 → 69 册、9 个搜索分组；`?q=taller` 实测出「英语 · 人教版 2 条」+「英语 1 条」，行尾是册名与 p2–11，摘录带高亮；
       `?view=books` 里新增「英语 · 人教版 · 8 册」一组（三上（人教·精通）8 单元 … 六下（人教 PEP）5 单元）。
   - ✅ `scripts/build_shelf.py` 的 `grade_view()`：同一格出现同一科两套书时 chip 只写「上/下」分不清，
     人教册的 chip 后缀加「·人教」（按册名判断，不写死 id），学年表英语格现在是「上 下 上·人教 下·人教」。
   - ✅ 引用核对：书架 22 个 href/src、8 张册桥各 43（五下 55）条引用全部命中，缺 0。
   - ✅ `scripts/check_subjects.py` 的 `check_cards()` 重写（2026-12-26）：原来按 `<a class="book" href>` 抓首页卡片，
     首页换成指南版后对**所有**科目都报「首页没有这张卡」（常红闸门）。现在正向改成「href 落到真实文件、
     带 `#锚点` 的锚点也要真在那一页里」（所以 `en/index.html#rm` 能查出来指的就是英语书架页那段人教版），
     反向只查「像科目卡的链接」（各科 `index.html`、`hs/index.html`、`hs/chn-index.html`）是否漏登记。
     负例验过三种：坏页 / 坏锚点 / 漏登记都能报出来，基线 `注册表与产物一致` 退出码 0。
   - ✅ 已定口径（2026-12-26）：**老册页的练习页签弃用**。认词 / 填空 / 排序 / 练习这几块**不并入**新体系，
     节页体系只做「整页还原 + 台词稿 + 词句盒」，单元页也不再复刻练习入口。
     老册页在湘少 8 册、初中 5 册接入之前**先留着当查阅页**（它们目前只有这一套页面，删了就断内容）；
     等那 13 册都进节页体系，再按第 6 条整批删，`search.href` 也在那时一并改指节页。
5. ~~账本~~ ✅（2026-12-26）：`build_section_registry.py` 两处修好后重跑，`data/section_pages.json`
   现在记到 79 册 / 有产物 51 / 已知课时 1511 / 已落页 1952，8 张人教册全部「已落页·prim_section.css」：
   - `sections_of()` 加 fallback：`units.json` 的 `stats.sections` 读不到时改读 `section_links.json` 的 `units{}.sections`（34/46/37 对得上闸门）。
   - `pages_built()` 正则补大写 `[0-9A-Za-z-]`：英语复习节是 `R-1` / `R1-1`，只认小写会漏页把册判成「进行中」；
     补后 g3a 43、g5b 55、g6b 43，正好等于各册 HTML 数；数学语文全小写，计数不变（math-g3a 37、chn-g1a 50）。
6. **清老页**：全仓扫 0 引用后再删 `output/web/en/<book>/index.html`。
   - ✅ 湘少 8 个 `en-g3a…en-g6b` 已于 2026-12-27 退役（每个只有 1 个 `index.html` 0.1MB、无图资产，git 可取回）。
     卡点是 `output/web/enmap.html`（英语九域星图，首页「看体系」进）数据里的 185 处
     `"href": "en/<book>/index.html?u=<book>-uN"` —— 点桩落到老册页的 `?u=` 单元视图。
     `scripts/build_enmap.py` 两处 href 改为 `prim/en/<book>/<book>-uN.html`（`items_xs()` 里目标表那支 +
     五下/六下补录那支），重建后 185 处全指向节页体系、81 个单元页 0 缺，老册引用归 0 才删；
     删后全站 `en/en-g*/index.html` 引用 0，书架 22 条 0 坏，星图页渲染正常（点桩→新单元页）。
   - 剩初中 5 个 `en-g7a…en-g9a`：仍是书架 `id="jhs"` 段的唯一入口（内容没进节页体系），等它们进完再删。
7. ~~最后再做湘少 8 册~~ ✅ 已完成（2026-12-26，8 册 520 节）：
   - ✅ 第一册 `en-g3a` 三上整册落页（13 组 65 节，闸门 0 错 0 警告，见 §五末）。
   - ✅ 第二册 `en-g3b` 三下整册落页（13 组 65 节，闸门 0 错 0 警告，见 §五末）。
   - ✅ 第三册 `en-g4a` 四上整册落页（**14 组 67 节**，多一组 Read More 两节，闸门 0 错 0 警告，见 §五末）。
   - ✅ 第四册 `en-g4b` 四下整册落页（**14 组 67 节**，与四上同构；裁窗沿用但下沿只剩 1.1pt 余量，见 §五末）。
   - ✅ 第五册 `en-g5a` 五上整册落页（**14 组 67 节**；第 5 页栏序改为 H 前 G 后、本册无 I 栏，见 §五末）。
   - ✅ 第六册 `en-g5b` 五下整册落页（**17 组 66 节**；一单元 4 页、Review 各 4 页、正文止 p66，见 §五末；PNG 66 张已删净）。
   - ✅ 第七册 `en-g6a` 六上整册落页（**14 组 67 节**；每单元首页多目标框、栏目改全名、Review 的 Let's Know More 占两页，见 §五末；PNG 67 张已删净）。
   - ✅ 第八册 `en-g6b` 六下整册落页（**13 组 56 节**；一单元 4 页、Review 各 4 页、Read More 四故事八节、
     裁窗 742 唯一一册不同，见 §五末；PNG 56 张已删净）。**至此湘少 8 册 520 节全部落页**，闸门均 0 错 0 警告。
   - ✅ 收尾 ③ 湘少 8 册页图 520 张全部删净（2026-12-27；先逐张核同名 `.webp` 齐全、字节一致后备份到
     `E:\Temp\eduatlas-en-pilot\png-backup\<book>`，再删；删后复验 en-g6a 82/67/0、en-g6b 70/56/0、en-g5b 84/66/0，
     「HTML / 页图引用 / 缺文件」三项全 0 缺、盘上 PNG 0）。
   - ✅ 收尾 ② 已于 2026-12-27 完成，做法见下面第 8 条。
   - ✅ 收尾 ③′ 人教 8 册页图 598 张（441.7MB）删净（2026-12-27，与湘少同法；**至此小学英语 16 册 PNG 0**）：
     前置修复是 `scripts/build_en_sections_web.py` 新增 `page_src()` —— 单元页/册桥的页图 src 原来字面写死
     `img/<book>/pNNN.png`，而节页那支（`section_page.py`）早已是「有 `.webp` 就用 `.webp`」，两边不同步，
     所以人教册一删 PNG 就会断「单元原页」那两张扉页。改成同口径后重跑 8 册单元页与册桥
     （g3a/g3b/g4a/g4b/g5a/g6a 各 8 单元页 + 1 册桥、g5b 8+1、g6b 5+1），16 册整体体检「引用 png 页 0 / 缺文件 0」；
     再逐册核同名 `.webp` 齐全 + 字节一致（598/598）备份到 `E:\Temp\eduatlas-en-pilot\png-backup\<book>` 后才删，
     删后各册余 PNG 0 / WebP 80·80·80·80·80·68·80·50，`output/web/prim/en` 全站 PNG 0 / WebP 1118 张 / 112.9MB；
     `check_section_links.py` 抽 4 册（g3a 8 单元 34 节、g4a 34 节、g5b 8 单元 46 节、g6b 5 单元 37 节）闸门 0 错 0 警告，
     另截 g3a Unit 1 / g5b Unit 6 两张单元页目检，「单元原页」两图正常显示 WebP 无破图。
   - ✅ 收尾 ③″ 页图目录扁平化（2026-12-27，用户报「`en-rm-g3a/img` 下还套着一个 `en-rm-g3a`，图应直接在 `img` 下」）：
     16 册 1118 张（湘少 520 + 人教 598）从 `<book>/img/<book>/pNNN.*` 移到 `<book>/img/pNNN.*`，册内 `img/` 直放图、无子目录；
     `data/sections/en-*.json` 里 `src` 的 `img/<book>/` 前缀一并去掉（共 846 处），两支生成器同改：
     `build_en_sections_web.py` 的 `page_src()` / 单元扉页存在性检查去掉 `book_id` 层，`gen_en_pages.py` 落盘目录改 `img/`；
     `webp_pages.py` 的 `page_dirs()` 本来就认「册内扁平」形态，无需改（实测 en-g3a / en-rm-g3a 都解析到 `<book>/img`）。
     重跑 16 册两支后体检：引用 1148 处、形态异常 0、缺图 0、图合计 1118、各册 `img` 下子目录 0；
     闸门 en-rm-g3a（8 单元 34 节）、en-g5b（17 单元 66 节）0 错 0 警告，单元页与节页截图目检图正常。
   - 仍待做：① 老册页 `output/web/en/<book>/index.html`（湘少 8 + 初中 5）等初中 5 册也进节页体系后再整批删；
     ④ push（main 已累计约 140 个未 push 提交）。
9. **每个英语页的顶栏都回得去**（2026-12-27 两轮才定口径，起因都是用户点 `en-rm-g3a-2-2.html` 左上角「小学英语」落点不对）：
   - 口径（与数学 `index.html#books-math` 同一套）：节页 / 单元页 / 册桥顶栏首级「小学英语」→ **整站首页英语页签**
     `../../../index.html#books-en`，**不回**学科自己的旧册架 `en/index.html`。旧册架是待退役物（D-547 列了七个学科），
     不该继续当学科入口。
   - 落库：`data/sections/en-*.json` 16 册 `home_href` = `../../../index.html#books-en`；
     `section_page.py`（节页）与 `build_en_sections_web.py`（单元页、册桥）渲染同一字段，所以改数据必须**两支一起重跑**
     （先 `build_en_sections_web.py <book>` 出单元页/册桥，再 `section_page.py <book>` 出节页）。
     16 册全量重出 807 节页 + 189 单元页/册桥 = 996 个 HTML，统计 996/996 命中、`output/web/prim/en` 下 `en/index.html` 残留 0；
     闸门抽 en-rm-g3a（8 单元 34 节）、en-g6b（13 单元 56 节）0 错 0 警告。
   - `#books-en` 已实测可用：首页英语页签 `data-subj="en"`，Edge 直接打开 `file:///…/output/web/index.html#books-en`
     就翻到英语页签、显示「英语 21 册」册表（人教 8 按年级上下册、湘少 8、初中 5 一行），每格直达 `prim/en/<book>/<book>-unit.html`。
   - 旧书架页仍留：`en/index.html` 是首页英语 panel「整段书架：小学英语 16 册一页排开」的落点，也是初中 5 册唯一入口（`id="jhs"`）；
     它自己的 `.crumb`「← 全部科目」→ `../index.html`，`en/prep.html`「← 英语 N 册 · 全部科目」，
     册数由 `build_en_web.py` 的 `shelf_count()` 现算 21（一处口径，别两处各写一套）。
     等初中 5 册进节页体系后，随七个学科旧册架整批退役。
   - 书架页页脚那句「湘少各册旧整册页仍在…」已改成「已于 2026-12-27 退役，只剩初中 5 册是整册页」。
8. **湘少 8 册接入口**（2026-12-27，照人教那套，一处不落地对齐）：
   - `scripts/build_en_web.py`：`rm_books()` → `bridge_books(prefix)`、`rm_cards()` → `bridge_cards()`（判据仍是
     「派生数据 + 册桥文件都在」，`b.startswith(prefix)`）；`build_shelf()` 改成三段 —— `id="xs"`「小学 · 湘少版 · 8 册」
     + `id="rm"`「小学 · 人教版 · 8 册」+ `id="jhs"`「初中 · 5 册」，页头册数现算 21、导语改「小学两套书都已并进节页体系…共 16 册」。
     书架 22 条 href/src 核验 0 坏。
   - `data/subjects.json`：`en-pri` 卡片 label 改「小学英语 · 湘少版」、href 改 `en/index.html#xs`；老 search 分组
     `kind:"en"` 收缩到初中 5 册（label「英语 · 初中」，foot_label「英语·初中」，note 指向下面两组）；
     新增 `kind:"enxs"`（label「英语 · 湘少版」，order 32，builder `en_xs_rows`，href `prim/en/{b}/{b}-{u}.html`,
     probe `knowledge_index.json`）；browse 同步加一条同 kind 分组（href `en/index.html#xs`）。
   - `scripts/build_search.py`：新增 `en_xs_rows()` —— 与人教同一份 `knowledge_index.json` 口径，直接复用 `en_rm_rows()`。
     实测湘少 112 行（= 8 册单元数）、`?q=family outing` 命中「英语 · 湘少版 1 条 / Unit 1 A family outing / 英语 六年级下册 · p1–4」。
   - `web/templates/search.html`：短词规则扩到三个分组（`en` / `enrm` / `enxs`）。
   - `scripts/home_guide.py`：`new_segments()` 对英语特殊处理 —— 小学段拆两支「小学·湘少」「小学·人教」，各排各的册表
     （`_stage_of` 判 prim 后按 `en-rm-` 前缀分流）；`OLD_SEGMENTS` 撤掉湘少那条旧段（小学英语不再有「一册一页」残段）；
     `rm_sections` 统计从 `en-rm-` 扩到 `en-g` + `en-rm-`（湘少 520 节也进「节课页」）；`tab_names` 去重
     （两段都归「小学英语」，输出只留一个名字）。实测首页 03 英语页签 = 「英语 21 册」，段头「小学·湘少 8 册 · 112 单元 · 520 课时」
     /「小学·人教 8 册 · 61 单元 · 287 课时」，psub「英语共 21 册：小学·湘少 8 册、小学·人教 8 册已换成一课一节一页；
     初中 5 册还没换，只能进旧书架」；节课页 1664 → **2184**（+520）。
   - `scripts/build_shelf.py`：`book_href()` 的 en 分支本来就是「派生数据 + 册桥都在」即走册桥，湘少 8 册无需改代码
     （实测 en-g3a → `prim/en/en-g3a/en-g3a-unit.html`，en-g7a 仍 `en/en-g7a/index.html`），只更新注释。
   - `data/section_pages.json` 账本重跑：8 册全部「小学英语 · 湘少版」+ 课时 65/65/67/67/67/66/67/56，79 册 / 已落页 2605。
   - ⚠️ `scripts/check_subjects.py` 现在会对 `math-pri` / `math-jhs` 的 `index.html#books-math` 报两条「锚点找不到」——
     那是首页页签实现成 `#books-<subj>` 的 JS 路由（没有 `id="books-math"`），HEAD 上同样如此，属既有假阴性，
     不在本轮（英语）范围，等首页那条脚本的会话顺手改。
   - 下一册开工时的通用步骤（湘少已全做完，留给初中英语照用）：每册先 `struct_xs.py` 量正文止页与活动分布
     （四上/四下实测：F+G 同页、正文止 p67、p66–67 是 Read More），再照 §四 裁窗。
     三上/三下是「89 页、正文 p1–p65、p66 起是单元词表 + 字母表不出图」，**四上/四下已打破这条**（正文到 p67），
     所以**别跨册套**：先 `struct_xs.py` 看清止页再 `gen_en_pages.py`，`measure_text_bottom.py` 也要看最底那一页，别只看多数页。
