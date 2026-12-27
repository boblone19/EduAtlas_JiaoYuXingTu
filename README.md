# EduAtlas_JiaoYuXingTu · 教育星图

教材不是目录，是一张可以被"看"的知识结构图。**教育星图**把小学到高中的语文 / 数学 / 英语 / 物理 / 化学 / 生物 / 历史教材拆成结构化知识单元，再用一套统一的**星系隐喻**画出来（星系 / 大星云 / 星环 / 子星云 / 星点 / 引力 / 星桥 / 星轨，另用暗星标易混点、基准星标课标锚点），并在其上生成互动练习、脑图总结与跨册知识地图。

两件超出"教材目录"的事：**① 知识点之间有边** —— 每个点都带「先会什么，才解锁什么」的先修关系（强依赖实线、弱关联虚线），不是一张散点图；**② 同一张图里有第二套体系** —— 海外 Marble Curriculum 的星系与人教版星系并置，两条时间轴（教材册次 / 年龄）同屏对读，边看边判"他们有我们没有的，课标要不要补"。

![教育星图 · 星系群：人教版（左）与海外 Marble 版（右）两套时间轴同屏](docs/images/edu-atlas-galaxy-pair.png)

*教育星图 · 星系群（[`output/web/map3d-pair.html`](output/web/map3d-pair.html)，双击即用、无需联网）：两朵星系同屏、错落成一近一远，镜头默认缓转（可关）；点一朵星云就地飞进，沿「星系 → 大星云 → 星环 → 子星云 → 星点」逐层展开，点标尺刻度可查看该册的逐点页码清单。*

![点开一颗恒星后的卡片：先会 1 条、解锁 2 条，各带强弱与因果理由](docs/images/edu-atlas-star-card.png)

*点一颗恒星，卡片当场给出它的**先会**（它靠谁）与**解锁**（谁靠它），每条边标强弱（硬／软）；盘面上同时亮起引力线与流动光点。*

## 快速开始

1. 直接双击 **[`output/web/index.html`](output/web/index.html)**：默认「按年级看」（同一年在学的几本书并在一行），也可切「按科目看」，全部是本地网页，不联网、不用装东西。
2. 最常用的三个入口：
   - **门户书架** [`output/web/index.html`](output/web/index.html)：选科目、选册次；
   - **教育星图 · 星系群** [`output/web/map3d-pair.html`](output/web/map3d-pair.html)：双星系知识图谱，项目的视觉主入口；
   - **搜一搜** [`output/web/search.html`](output/web/search.html)：跨册检索生字、词语、课题、单元与例题，结果带教材页码，支持 `?q=分数` 深链。
3. 学习进度、错题本与练习记录都存在本机浏览器（localStorage），不上传、不联网，各页面内可清空。

> 所有页面都是自包含 HTML（数据内联），双击即可在浏览器打开；`file://` 下错题本等本地存储可在各册页与门户总账之间共享。

## 覆盖范围

当前构建覆盖 **66 册 / 7 个学科 / 三个学段**（数字从 `data/subjects.json` 派生，以门户首页卡片为准）：

| 学段 | 学科与册数 | 内容颗粒 |
|---|---|---|
| 小学 32 册 | 语文 12 · 数学 12 · 英语 8 | 语文：生字 / 拼音 / 课文 / 练习 / 扩展卡，「学一学 · 想一想 · 玩一玩」三页签；数学：单元 / 课时 / 例题 / 口算与动手器材 ＋ 内容拓展（选修 · 非课本内容，按册一页）；英语：课文 / 单词 / 练习 / 排序 |
| 初中 29 册 | 语文 6 · 数学 6 · 英语 5 · 物理 3 · 化学 2 · 生物 1 · 历史 6 | 语文：结构 ＋ 单元知识点层（初中条目无生字表）；数学接小学同一横轴、部分单元借湘教版补位；英语与小学同版面；物理 / 化学为 2024 人教版；生物只有七年级上 1 册（样例，用来实测"加一科 / 加一册"的接入流程）；历史下册为扫描件 OCR，只到课 |
| 高中 5 册 | 数学 5（人教 A 版：必修一 / 二、选择性必修一 / 二 / 三） | 模块册：必修与选必按"同一年在学的几本并在一行"排；逐节内容页在建（`output/web/hs/math/`，一册一目录），册清单与首页入口已接 |

初中各科的颗粒差异是刻意的：没有统一生字表或文本层的学科不硬造知识点，只摆能从教材证实的结构。

> **图例口径**：恒星 · 概念 / 行星 · 技能 / 小行星 · 知识点（国内盘按教学层级命名）。海外盘的图例按 Marble 五类细分（`CONCEPTUAL / PROCEDURAL / REPRESENTATIONAL / LANGUAGE / META`），其中 `PROCEDURAL` 的正式译名是"程序性知识"，图例上两盘统一写作**技能**——它是短标签，不是术语表，细节在 [`docs/galaxy-design.md`](docs/galaxy-design.md)。

## 入口地图

### 学习页（按册学习）

| 入口 | 说明 |
|---|---|
| [小学 / 初中门户](output/web/index.html) | 分段书架与跨科目入口总览 |
| [语文页签](output/web/index.html#books-chn) | 小学 12 册 + 初中 6 册 + 高中 5 册；旧册架 `chn/index.html` 已退役（D-610） |
| [数学页签](output/web/index.html#books-math) | 小学 12 册 + 初中 6 册；旧册架 `math/index.html` 已退役（D-547） |
| [英语书架](output/web/en/index.html) | 小学 8 册 + 初中 5 册（初中段 `#jhs`） |
| [初中物理](output/web/phy/index.html) · [化学](output/web/chem/index.html) · [生物](output/web/bio/index.html) · [历史](output/web/hist/index.html) | 初中四科书架（生物只有七上 1 册样例） |
| 高中数学（`output/web/hs/math/`，一册一目录） | 必修 / 选择性必修 5 册，模块册排法；**逐节内容页在建**，暂以目录页为准 |

### 知识图谱与跨体系对照

| 入口 | 说明 |
|---|---|
| [教育星图 · 星系群](output/web/map3d-pair.html) | **唯一星图入口**：人教版 × Marble 双星系同屏，飞进展开、点星看引力与页码 |
| [数学概念网格](output/web/mathematics.html) | 18 册 × Marble 12 域，同主题跨册连线 |
| [语文概念地图](output/web/chnmap.html) · [英语话题地图](output/web/enmap.html) | 语文按域 × 册次、英语按话题 × 册次 |
| [物理](output/web/phymap.html) · [化学](output/web/chemmap.html) · [历史概念地图](output/web/histmap.html) | 初中三科的点阵概念图（生物暂无独立图页） |
| [Marble 覆盖条](output/web/marble.html) · [概念覆盖](output/web/marble-cover.html) · [课程对照](output/web/marble-curriculum.html) | 人教版与海外 Marble Curriculum 的覆盖 / 领域 / 课程对照（外部对照，含高中数学的 9–12 扩展层） |
| [课标对照](output/web/curriculum-std.html) | 义务教育课程标准 2022 版与 2025 修订版比对 |
| [过程能力层](output/web/process.html) | 跨学科过程能力层 |
| `output/web/_legacy/` | 旧版单盘星图与跳转壳，仅存档，不再是入口 |

### 学习工具

- [搜一搜](output/web/search.html)：跨册全文检索，按学科分组、带教材页码，可直达课 / 单元。
- [今天练 10 道](output/web/today.html)：混练出题，最近错题优先，结算与近 7 天记录存本地。
- **错题本**：各册页与门户总账共用同一套 localStorage，可重练、按册清空；门户「错题本 N 道」可跨册混练。

## 本地构建

网页产物是静态 HTML（每册一个目录；英语等学科另引同目录层级的 `_base.css`，分发时把它一起带走），**日常使用不需要构建**；只有改了数据或模板后才需要重建。

```bash
pip install -r requirements.txt        # 仅抽取层需要 pymupdf、pypinyin；网页构建只用 Python 标准库
python scripts/build_all.py            # 全量 66 步（末行报「全部通过 · 66 步」），约 190 秒
python scripts/build_all.py --list     # 查看全部步骤
python scripts/build_all.py --full     # 连拼音表一起（约 3 分钟，仅抽取层需要）
```

- `build_all.py` 任一步非零退出即停，避免一半页面是新数据、一半是旧的；末尾校验内部链接、地图点链接、首页数字、科目注册表、图页与册页对齐（A10）以及**图卡引力与 clean 图逐条比对**（A11，缺口必须为 0）。
- 只改了星图模板时，可只跑 `python scripts/build_pair.py`（约 20 秒），再跑 `python scripts/check_graph_pages.py` 看 A10 / A11 两行读数。
- 改完模板或数据后，先跑各册 `build_*_web.py`，最后跑 `build_shelf.py` 与 `build_search.py`（后两者汇总各册数字）；总控已固定该顺序。
- 首次抽取 / 重抽某学科用 `scripts/extract_*.py`（如 `extract_chinese.py`、`extract_math_junior.py`、`extract_phys_junior.py`），字段契约与提取链路见 [`docs/SPEC.md`](docs/SPEC.md) 第 4、6 节。
- **英语音频不进 git**：`output/web/{prim,jr,hs}/en/*/audio/` 全在 `.gitignore` 里（17 册 857 条音轨、约 180 MB，随时可从 `raw_material` 重建）。所以刚 clone 的工作区页面能开、图全有，但一条音轨都没有——**发布或打包前先跑 `python scripts/check_en_audio.py`**：全齐退出 0，缺册退出 1 并直接打印该跑的重建命令（小学 `en_audio_map.py` + `en_audio_build.py`，初中 `en_audio_map_jhs.py --write` + `en_audio_build.py <book>`）。高中 7 册与小学 4 册下册本身没有素材，脚本把它们单列为「无配套素材」，不算失败。
- **要加一科或加一册**：照 [`docs/new-subject-checklist.md`](docs/new-subject-checklist.md) 走——壳层（页头 / 统计条 / 左栏 / 颜色变量）只有一处定义，新增时不该再写一套 CSS；科目与册清单只写 `data/subjects.json` 一处，首页 / 搜索 / 校验全部从它派生。

## 仓库结构

```
raw_material/   原始教材 PDF（只读，不进版本库）
docs/           SPEC、DECISIONS、星系设计、学科抽取与对照文档
data/           manifest.csv、derived/ 结构化产物（按学科分目录）、knowledge/ 规则、cache/ 可重建缓存
scripts/        抽取与构建脚本（build_all.py 为总控）
web/templates/  活动层模板（HTML/CSS/JS，不含数据）
assets/         从教材裁出的媒体资源
output/web/     可直接双击打开的学习页与知识图谱（构建产物）
```

## 文档导航

- **总纲**：[`docs/SPEC.md`](docs/SPEC.md)（三层架构、数据契约、构建链路）· [`docs/DECISIONS.md`](docs/DECISIONS.md)（D-001–D-376 决策记录，编号有撞号处已标注）· [`docs/galaxy-design.md`](docs/galaxy-design.md)（星系隐喻分层与图例口径）· [`docs/p8-data-audit.md`](docs/p8-data-audit.md)（待数据清单落地性审计）· [`docs/inventory.md`](docs/inventory.md)（素材体检）· [`docs/new-subject-checklist.md`](docs/new-subject-checklist.md)（新增学科 / 新增一册接入清单）
- **加一科只改一处**：[`data/subjects.json`](data/subjects.json) 是科目 / 册清单的唯一来源，读入口 `scripts/subjects.py`，校验 `scripts/check_subjects.py`
- **先修边（点与点的边）**：[`docs/unlock-graph.md`](docs/unlock-graph.md)（L1 结构边 / L2 语义先修边、hard-soft 与理由的写法）· [`docs/unlock-graph-audit.md`](docs/unlock-graph-audit.md)（全站边表体检：无理由边、孤点、断头边、过载点）
- **星图与对照**：[`docs/marble-compare.md`](docs/marble-compare.md) · [`docs/marble-coverage.md`](docs/marble-coverage.md) · [`docs/marble-curriculum-map.md`](docs/marble-curriculum-map.md) · [`docs/marble-hs.md`](docs/marble-hs.md)（9–12 岁扩展层的编写口径）· [`docs/curriculum-std-cn.md`](docs/curriculum-std-cn.md) · [`docs/curriculum-std-diff-2022-2025.md`](docs/curriculum-std-diff-2022-2025.md) · [`docs/process-layer.md`](docs/process-layer.md) · [`docs/pre6-guide-mapping.md`](docs/pre6-guide-mapping.md)
- **初中与学科抽取**：[`docs/junior-math-g7a-pilot.md`](docs/junior-math-g7a-pilot.md) 等 `docs/junior-math-g*.md` · [`docs/chinese-junior-extract.md`](docs/chinese-junior-extract.md) · [`docs/english-junior-extract.md`](docs/english-junior-extract.md) · [`docs/physics-extract.md`](docs/physics-extract.md) · [`docs/chemistry-extract.md`](docs/chemistry-extract.md) · [`docs/history-junior-extract.md`](docs/history-junior-extract.md)
- **质检与目录**：[`docs/math-units.md`](docs/math-units.md)（数学目录总表）· `docs/qc-chn-*.md`（语文 12 册质检报告）· [`docs/addl-howto.md`](docs/addl-howto.md)（新增一册课外专项的操作清单：预检 → 抽取 → 定锚点 → 打包验收）· [`docs/addl-chn-g1a.md`](docs/addl-chn-g1a.md)（一上课外专项 11 讲：盘点与挂点证据；入口形态见 D-268 / D-274）

> 小学各科的详细玩法（数学动手器材、语文能力线、英语练习题型、视觉与骨架规范等）已沉淀在 SPEC 第 5 节与 DECISIONS 中，README 不再展开。

## 数据、隐私与许可

- **代码许可**：本项目自建代码、脚本、网页模板与原创文档采用 [MIT License](LICENSE)；教材衍生内容、Marble 第三方数据与第三方依赖不适用 MIT，分层声明见 [NOTICE](NOTICE)。
- `raw_material/` 教材 PDF 仅用于本地学习抽取，不进版本库、不分发；`data/cache/` 为可重建缓存。
- 错题本与练习记录保存在浏览器 localStorage（键 `es.wrong.v1`、`es.today.hist.v1`），不上传、不联网，可在页面内清空。
- 海外对照数据来自 Marble Curriculum，许可为 **ODbL-1.0 / CC-BY-SA-4.0**，相关页面标注「外部对照」；Marble 无中文科，语文不设海外对照物。
- 本项目用于个人学习与研究；教材内容版权归原出版社所有，具体许可边界与第三方声明见 [NOTICE](NOTICE)。
