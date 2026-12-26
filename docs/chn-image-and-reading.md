# 语文节页的第二、三层：页图瘦身与「点读 / 朗读 / 字卡 / 放大」

第一层（文本层，透明可选文字 + 显示文字核对态）见 `docs/textlayer.md`。
这一份写叠在它上面的两层：**第二层**把整页 PNG 换成 WebP 减小体积，**第三层**加
点读、整课的「朗读本课」、本课字卡，以及点图全屏放大。

两层都只对 `chn-*` 生效。数学册的节页是重排文字，产物逐字节不变——判据在
`section_page.py`：`_READ["on"] = bool(pages)`（这一册有 `pages_text.json` 才注入）。

## 第二层：页图转 WebP（小学语文已全量淘汰 PNG）

```powershell
python scripts/webp_pages.py chn-g1b                        # 单册，默认 q=86，够小才采用
python scripts/webp_pages.py chn-g1b --q 80                 # 压得更狠
python scripts/webp_pages.py chn-g1b --force --drop-png     # 有 PNG 就转 webp，转完删 PNG（现行口径）
python scripts/webp_pages.py chn-g1b --report               # 只看现状，不写文件
```

脚本找图两种目录形态都认：**新口径扁平** `output/web/{prim,jr}/chn/<book>/img/*.png`（img 下直接就是图），
**旧口径嵌套** `…/img/<book>/*.png`（初中 6 册仍是这种，兼容保留）。同名写 `.webp`。

编码口径（2026-12-26 起）：**每张图同时算一次 lossy(q=86) 与 lossless，取体积小的那个。**

- 照片/彩色插图层：lossy 通常只有原图 1/3，用它。
- 纯文字/线稿层（P 模式量化 PNG，占剩余 PNG 的绝大多数）：lossy 几乎不省（常 96–100%），
  但 **lossless 稳定省 25% 且像素零损失**，所以这类图不会再「因不够小而跳过」。
- 默认模式仍保留旧的 `len(webp) >= len(png) * 0.85 就跳过` 判据；`--force` 关掉这条，
  只要盘上有 PNG 就产出 webp（已有 webp 比新编码更小的则沿用旧的）。
- `--drop-png` 才删 PNG。**小学语文 12 册已按 `--force --drop-png` 全量跑完**：
  1377 张全部 WebP、0 张 PNG、`img/` 下无子目录，合计 206 MB → 184 MB。
- PNG 可以重出：原始 PDF 与 `scripts/gen_chn_pages.py` 还在（出图目录已同步改成扁平 `img/`），
  删错了重跑即可。所以 `--drop-png` 只是「要花时间重做」，不是丢数据。

**页面侧怎么用**：`section_page.py` 的 `_img()` 在拼 HTML 时，若同目录存在同名 `.webp` 就写 webp，
否则退回 `.png`。数据层（`data/sections/<book>.json` 里的 `src`）写的是 `.png` 原始产物名，
格式换不换是展示层的事——所以「转了一半 / 没转 / 刚重出图」三种状态可以同时成立，不会图裂。

**路径口径**：小学语文 12 册的 `src` 已是 `img/<文件名>`（数据层同步改完 1377 处）；
初中语文仍为 `img/<册名>/<文件名>`，要扁平化就照小学的做法走一遍：
改 `data/sections/chn-g*.json` 的 `src` → 搬文件到 `img/` → 跑 `webp_pages.py --force --drop-png` → 重渲染。

一上实测：109 张 → 11.4 MB；全 12 册 1377 张 / 184.4 MB（最初 PNG 口径 540 MB，累计 −66%）。


## 第三层：点读、朗读本课、字卡、看图放大

### 顶栏两个按钮

| 按钮 | 行为 |
| --- | --- |
| 点读 | 给 `body` 加 `read-on`：文本层每个 `<i>` 显出淡蓝底 + 虚线框，点字（或点拼音）按该字朗读；再点一次关闭 |
| 朗读本课 | 逐行朗读本页所有 `<i>`：当前行加 `.reading` 高亮并 `scrollIntoView`；再点一次停止 |

两者都基于浏览器自带的 Web Speech（`speechSynthesis`），音色取系统里的中文语音
（Windows Edge / Chrome 一般有「Microsoft Xiaoxiao Online」之类）。

- **headless 浏览器里 `getVoices()` 是空数组**，`speak()` 静默不响，但页面不报错；
  真实浏览器正常。所以截图验收只能看 DOM/CSS，声音要人听。
- 没有中文语音时不会自动报错，也不会退化成别的语言——宁可不出声，也不念错音。

### 本课字卡

`char_cards(sec)` 在正文之后、单元导航之前插一段「本课字卡」：田字格卡片，
拼音在顶、汉字居中，点一下按 0.78 倍速朗读这个字。

- 上限 80 字，超出时底部提示「共 N 个字，这里列前 80 个」。
- 打印时整段隐藏（和 `#lb`、两个按钮一起进 `@media print` 的隐藏清单）。

数据来自 `scripts/gen_chn_chars.py`：

```powershell
python scripts/gen_chn_chars.py chn-g1a        # 单册
python scripts/gen_chn_chars.py --all          # 全部 chn-*
python scripts/gen_chn_chars.py chn-g1a --report  # 只看前两节的字表
```

产物 `data/derived/chn/<book>/chars.json`：节号 → `[{c: 字, p: 拼音, src: tl|auto}]`。

**字从哪来**（两条路，按册自动选）：

1. 小学册有 `data/derived/chn/<book>/lessons/*.json`：取 `title` + `body` 块的汉字，
   按出现顺序去重。课与节按「（章名去 ·识字 后缀，标题去空格）」匹配。
2. 初中 6 册没有 `lessons/` 目录：直接把本节各页文本层里的汉字按版面顺序（先 y 后 x）取出来去重。

**读音从哪来**（也是两条路，优先级固定）：

1. `tl`＝教材自己标的音：文本层里拼音 run 和汉字 run 配对。
   **关键判据**是页级的，不是行级——拼音与汉字在 PDF 里是两套 span（拼音的 y 比汉字小半个字高），
   在「同一 line」里配永远配不到。判据：x 区间相交 + 汉字 y 在拼音 y 下方 0.055 页高以内 + 音节数 == 汉字数。
2. `auto`＝`pypinyin`（`Style.TONE`）兜底。

现状（18 册 773 节，755 节出卡，共 56953 个字位）：

| 册 | 有卡节 | 字位 | 教材标音 tl | 兜底 auto |
| --- | --- | --- | --- | --- |
| chn-g1a | 44 | 1669 | 596 | 1073 |
| chn-g1b | 39 | 2508 | 953 | 1555 |
| chn-g2a | 36 | 2720 | 605 | 2115 |
| chn-g2b | 37 | 2828 | 110 | 2718 |
| chn-g3a | 46 | 3641 | 53 | 3588 |
| chn-g3b | 46 | 3648 | 46 | 3602 |
| chn-g4a | 47 | 3759 | 50 | 3709 |
| chn-g4b | 47 | 3741 | 33 | 3708 |
| chn-g5a | 44 | 3520 | 13 | 3507 |
| chn-g5b | 43 | 3378 | 19 | 3359 |
| chn-g6a | 44 | 3520 | 11 | 3509 |
| chn-g6b | 33 | 2640 | 7 | 2633 |
| chn-g7a–g9b | 247 | 18381 | 0 | 18381 |
| **合计** | **755** | **56953** | **2496** | **54457** |

教材标音的比例随年级快速衰减：一上整册在教拼音所以过半能配对，中高年级课本只给少量生字注音，
初中课文的注音几乎都在「读读写写」的脚注里、不在正文行间，所以初中全走兜底。
18 节没有字卡，基本都是「口语交际 / 习作 / 语文园地 / 附录」这类没有正文的节。

**口径取舍（明说，不藏）**：字卡标的是「这一课页上的字」，不硬凑教材的识字表 / 写字表。
所以「朗读课文」「认识田字格」这类练习说明里的字也会进卡——一上 1.2《金木水火土》因此有 63 张卡，
而课文正文只有 20 个字。要严格到识字表，得接 `vocab_tables.json`，目前没接。

### 看图放大

页面底部只有一个 `#lb` 容器：点 `figure.fig img` 全屏显示，滚轮缩放（0.3–4 倍），
点空白处或 Esc 关闭。`.hit` 类给点击反馈。

## 改动落点（`scripts/section_page.py`）

| 位置 | 内容 |
| --- | --- |
| `_IMG` / `_img()` | webp 优先的图片 URL 选择 |
| `_READ` / `load_chars()` / `char_cards()` | 第三层开关与字卡渲染 |
| `READ_CSS` | 点读态、字卡田字格、`#lb`、打印隐藏 |
| `READ_JS` | 点读开关、逐行朗读、lightbox 缩放 |
| `shell(...)` | 往顶栏塞 `rd-btn` / `play-btn`，往 `<body>` 末尾塞 `#lb` |
| `build()` | 设 `_READ["on"]`、`_IMG["dir"]`，`body = render_blocks(sec) + char_cards(sec)` |

改完只需重跑 `python scripts/section_page.py <book>`（一册一秒级，纯拼 HTML，图片不重出）。
