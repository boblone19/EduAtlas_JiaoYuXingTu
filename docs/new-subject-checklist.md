# 新增学科 / 新增一册 · 接入清单

> 用途：以后再加一科（比如生物、地理）或加一册（同科下一册）时，照这份清单走，不用重新设计壳。
> 壳层已经统一（D-265 / D-266）：**页头、统计条、左栏目录、颜色变量只有一处定义**。新增学科时如果又写了一套 `header{}` 或 `aside button{}`，说明走错了。
> 数据契约（字段含义）见 [`SPEC.md`](SPEC.md) 第 4 节；这里只讲**怎么接**。

---

## 0. 先分清两件事

| 情形 | 要做的章节 | 大致工作量 |
| --- | --- | --- |
| **加一册**（同科，如数学二下） | §2 → §3 → §5 | 半天：抽取 + 打一册 + 三处汇总 |
| **加一科**（如生物） | §1 → §2 → §3 → §4 → §5 | 1–2 天：多一份模板、一个构建脚本、一处品牌色 |

---

## 1. 加一科：数据与颜色

### 1.1 数据先落地

```
data/derived/<subj>/<book>/meta.json       册级：canonical_id / grade / semester / publisher / edition / source_pdf
data/derived/<subj>/<book>/knowledge_index.json   单元 → 课时/课 → 知识点（字段见 SPEC §4）
```

- **`publisher` 与 `edition` 必须写实**（人民教育出版社 / 统编版 / 2022 课标修订 / 2024……）。页面副标题会用到，只写书名不算数。
- 这一科**没有**知识点层也允许（初中语文、历史只抽结构）：那就只出 `units[].lessons[]`，**不要为了对齐别的科目硬造 points**。
- `raw_material/` 里的 PDF 只读；`data/manifest.csv` 由 `python scripts/build_manifest.py` 生成，不手改。

### 1.2 品牌色

`web/templates/tokens.css` 里已有一组，照抄一行改名即可：

```css
.subj-bio { --brand: #6b7f19; --brand-soft: #f5f8e6; --brand-line: #dde6b8; --brand-deep: #4c5c0f; }
```

四个色要**同时**抄进 `data/subjects.json` 该科的 `brand.main/soft/line/deep`（`check_subjects.py` 会比对，不一致就红）。

页面 `body` 上挂 `class="subj-bio"`。左栏选中条、页头 `<em>`、tab 选中态都吃这四个变量——**不需要在模板里再写任何选中色**。

---

## 2. 加一科 / 加一册：册页模板

### 2.1 从最小的那份抄

`web/templates/phy.html`（约 8 KB，单页滚动 + 锚点左栏）是最好的起点；要「点条目换右栏」就抄 `en.html` 或 `math.html` 的左栏段。

必须保留的骨架：

```html
<style>
{{TOKENS}}          <!-- tokens.css：变量 + reset + 页头 + 统计 + 左栏 -->
  /* 这里只放本科自己的正文样式 */
</style>
...
<body class="subj-bio">
<header class="book-head">
  <div class="bh-main">
    <div class="links"><a href="../index.html">← 生物两册</a> · <a href="../../index.html">全站首页</a></div>
    <h1>{{BOOK_TITLE}}</h1>      <!-- 允许含 <em>册次</em>，em 自动取品牌色 -->
    <p>{{PAGE_SUB}}</p>
  </div>
  <div class="bh-side">
    <div class="stats" id="stats"></div>
    <div id="wb-slot" class="wb-slot"></div>   <!-- 需要错题本才放 -->
  </div>
</header>
<main class="layout">
  <nav class="units" id="nav"></nav>
  <div id="body"></div>
</main>
<script id="data" type="application/json">{{DATA_JSON}}</script>
<script>{{SIDENAV}}</script>     <!-- sidenav.js -->
```

### 2.2 统计条：只有一种写法

```js
var s = el('div','stat');
s.appendChild(el('b', null, String(值)));   // 数字，22px
s.appendChild(el('i', null, '标签'));        // 标签，12px 灰
```

- **不要**写 `<b>3</b>章` 这种一行式（物理化学原来就是，D-265 已经统一掉了）。
- 数字一律现算；「没有这一项」和「这一项没抽」要分开写（历史扫描册用的是「扫描版 · 子目未抽」，不是 0）。

### 2.3 左栏：只调 `SideNav.render`

```js
SideNav.render(document.getElementById('nav'), {
  mode: 'anchor',            // 点条目滚到页内锚点
  // mode: 'switch',         // 或：点条目换右栏（要配 onPick）
  current: 'u0',             // 当前条目，负责展开所在组 + 高亮
  items: [
    { t:'head', label:'第1单元 走进生物', count:'5 课' },        // 组头，可点开合
    { t:'item', id:'u0', no:'第1课', label:'生物的特征', meta:'p2–5', href:'#u0' },
    { t:'note', text:'整栏说明条（可选，渲染在所有组之外）' }
  ],
  onPick: function(id){ /* switch 模式才需要 */ }
});
```

层级规则（照抄即可）：

| 数据里有几层 | 左栏怎么写 | 例子 |
| --- | --- | --- |
| 只有「单元」 | 全部给 `item`（无组头），`mode:'switch'` | 英语 13 册：Unit 就是单元，**不挂 Part** |
| 单元 → 课/篇目 | `head` + `item`，`href:'#u{ i }l{ j }'` | 历史、初中语文 |
| 单元 → 章 → 节 | `head`=单元，`item`=节；**条目 id 必须带单元号** `u{单元}-s{节}` | 生物（七上，实测见 D-269） |
| 单元 → 课时（右栏仍是单元页） | `head` + 第一条固定「整单元」+ 课时 `item` | 数学（D-266） |
| 一班到底（一章一节平铺） | 全部 `item`，`mode:'anchor'` | 物理、化学 |

### 2.4 三条禁令

1. **模板里不许再写页头 / 统计条 / 左栏的 CSS**。`tokens.css` 已经有 `.book-head / .stat / .units / .uhead / .ubody / .lbtn / .side-note`，再写一份就是第二个来源。
2. **不要把页头写成 `<header>` 光板**。`<header>` 不带 `.book-head` 就没有 max-width、没有左右两栏，全站页头立刻不齐。
3. **不要给左栏写 `aside button{...}`**。`.lbtn` 已含 hover、选中条、两行 meta。

### 2.5 构建脚本

`scripts/build_<subj>_web.py`（140 行上下），核心就三件事：

```python
tpl  = (TPL / "bio.html").read_text(encoding="utf-8")
html = (tpl
        .replace("{{TOKENS}}",  (TPL / "tokens.css").read_text(encoding="utf-8"))
        .replace("{{SIDENAV}}", (TPL / "sidenav.js").read_text(encoding="utf-8"))
        .replace("{{BOOK_TITLE}}", f"生物 <em>{name}</em>")
        .replace("{{PAGE_SUB}}",   esc(brief) + "　·　" + publisher_line)
        .replace("{{DATA_JSON}}",  json.dumps(index, ensure_ascii=False).replace("</", "<\\/")))
(OUT / book).mkdir(parents=True, exist_ok=True)
(OUT / book / "index.html").write_text(html, encoding="utf-8")
```

- 输出路径固定：`output/web/<subj>/<book>/index.html`。
- **册架**（`output/web/<subj>/index.html`）二选一：脚本自己写，或交给 `build_shelf.py` 统一写——**别两处都写**，否则谁后跑谁覆盖。
- 在 `scripts/build_all.py` 的 `STEPS` 里插一行，位置在「页面·主题网格」之前：

```python
("页面·生物册页", "scripts/build_bio_web.py"),
```

---

## 3. 一处注册表，三处消费（D-270 之后）

科目 / 册清单**只写在 `data/subjects.json`**，读入口是 `scripts/subjects.py`。加一科只在注册表里加一段，下面三处不再各写一份清单。

| 位置 | 谁读 | 漏登记会怎样 |
| --- | --- | --- |
| 门户首页卡片、册数、学段文案 | `build_shelf.py` → `REG.n_books() / stage_line() / stage_counts() / card()` | 首页说 61 册，书架少一张卡 |
| 搜一搜索引、分组、配色、册名 | `build_search.py` → `REG.search_specs() / browse_specs() / book_names()` | 新科的单元搜不到、按册看少一组 |
| 校验 | `check_home_stats.py` + `check_subjects.py` | 直接红，拦在提交前 |

注册表里每科要登记的东西：

- `brand` 四色（`main / soft / line / deep`），要和 `web/templates/tokens.css` 的 `.subj-<id>` 对上；页面还挂在 `:root` 上的（历史）写 `brand_defined: false`，校验跳过。
- `cards[]`：首页每张卡一个 `key / label / stage(primary|junior) / href / books`。
- `search[]`：搜一搜每个 kind 一个 `kind / label / color / order / builder / books / data_dir / probe / href(/href2) / title / page / fields(/unit/sub) / note / foot_label`。`builder` 是 `build_search.py` 里的函数名，`href` 里 `{b}` `{u}` `{l}` 由行数据填。
- `browse[]`：按册看每组一个 `label / color / kind / unitLabel / order / books / href`。数学分小学 / 初中就写两条，别在代码里猜册号。
- 顶层 `book_names`：册 id → 显示名（「语文 一年级上册」），缺了搜一搜会显示裸 id。

页脚那段「索引来自 61 册…」也由注册表拼（`note` + `books` 长度），不用手写数字。

学科概念地图（`build_<subj>map.py`）和星图（`build_galaxy.py` / `build_pair.py`）**还没接注册表**，加科时仍要单独看一眼；星图目前只收语数英与初中六科。

---

## 4. 已知的坑（都是实际踩过的）

- **只注入 `style.css` 会丢掉全部变量。** `--paper / --ink / --line / --radius / --shadow` 现在都在 `tokens.css` 里；任何内联 CSS 的页面（首页、搜一搜、册页）都必须 **tokens 在前、本科 CSS 在后**。D-265 之后首页与搜一搜就白过一次。
- **`.stat` 必须是 `b` + `i` 两个节点。** 一行式 `<b>3</b>章` 会让数字和标签挤在同一行，和其它科不像。
- **高亮色不要写死。** 用 `var(--brand-soft)` 底 + `inset 3px 0 0 var(--brand)`，翻到哪科就是哪科的颜色。
- **锚点目标要留 `scroll-margin-top:16px`。** 否则跳过去第一行被页头顶住。
- **左栏组头只负责开合，不兼入口。** 如果右栏主视图是单元级的（数学的脑图、细目、算一算），组内第一条要放「整单元」；否则用户点开组只能落到某个课时上，进不去单元总览。
- **数据没有下一层就别造。** 英语 `units.json` 只有 `unit_id / no / name / pages / objectives / n_words / n_sentences`，没有 Part A/B，所以英语左栏就一层。造出来的层级后面一定要还。
- **条目 id 要带作用域的上级号。** 「单元 → 章 → 节」的 `sec` 只在一章内唯一（生物两个单元都有 `101`），用 `s<sec>` 当 id 会让当前项落到别的单元、展开错的组。写成 `u<单元>-s<节>`。
- **搜一搜的字段配额不是常数。** `phy_rows` 的 `subs[:14]` 是按「一单元=一章」定的；一单元跨几章、小标题二十多条时，排在后面的（如「食物链和食物网」）会被截掉、搜不到。按数据形状放宽（生物用 `chaps[:6]+secs[:16]`、`subs[:24]`）。
- **`<title>` 用纯文本。** `{{BOOK_TITLE}}` 里带 `<em>`，塞进 title 会显示成「生物 &lt;em&gt;七年级上册&lt;/em&gt;」。单独给一个 `{{PAGE_TITLE}}`。
- **数字一律现算。** 册数、课数、知识点数、地图条数都不许手写；首页与册页必须同一口径（`check_home_stats.py` 会拦）。
- **出版社与版本写在 `meta.json` 和页面副标题上**，别只写「语文 七年级上册」。

---

## 5. 验收

```bash
python scripts/build_all.py        # 41 个构建步骤 + 4 道校验，末行报「全部通过 · 45 步」，约 150 秒
```

末尾四道校验必须全绿：

- 内部链接（当前 324 条，失效 0）
- 地图点链接
- 首页数字一致
- 科目注册表（`data/subjects.json` ↔ 数据目录 / 首页卡片 / 册名 / 品牌色）

再掉一遍变量，确认没有页面只拿到半套 CSS：

```powershell
cd output/web
$bad=@(); Get-ChildItem -Recurse -Filter *.html | ForEach-Object {
  $t = Get-Content $_.FullName -Raw
  if ($t -match 'var\(--paper\)' -and $t -notmatch '--paper:') { $bad += $_.FullName } }
if ($bad.Count -eq 0) { "OK" } else { $bad }
```

肉眼四处：

1. 宽屏（≥1080）：页头左右两栏、左栏 sticky、右栏铺满；
2. 窄屏（≤820）：页头上下堆、左栏变静态、单列；
3. 左栏：默认只开当前组，点组头开合，换条目其余组收回；
4. 点条目：`anchor` 模式落到正确锚点且不被页头挡，`switch` 模式右栏换内容且高亮跟随。

---

## 6. 一页打勾清单

- [ ] `meta.json` 写了 `publisher` + `edition`
- [ ] `knowledge_index.json` 结构符合 SPEC §4（没有知识点层就只出结构）
- [ ] `tokens.css` 加了 `.subj-<科>` 四个品牌变量，`body` 挂上了类
- [ ] 模板只含 `{{TOKENS}} / {{SIDENAV}} / {{BOOK_TITLE}} / {{PAGE_SUB}} / {{DATA_JSON}}`
- [ ] 页头用 `.book-head`（左右两栏），统计条用 `b` + `i`
- [ ] 左栏只用 `SideNav.render`，层级按 §2.3 的表选
- [ ] 模板里没有页头 / 统计 / 左栏的私有 CSS
- [ ] `build_<subj>_web.py` 按顺序注入 tokens → sidenav → 本科 CSS
- [ ] `build_all.py` 的 `STEPS` 加了这一行
- [ ] `data/subjects.json` 加了这个科目的 `brand` / `cards` / `search`（`browse` 按需），`book_names` 补齐新册
- [ ] `build_shelf.py` 里那张卡片的 `ncard('key')` 与 `REG.card(key)` 对得上（`check_subjects.py` 会拦）
- [ ] `build_all.py` 45 步全过（41 + 4 道校验），四道校验全绿，四处肉眼过
