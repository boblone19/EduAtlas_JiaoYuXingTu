# EduAtlas_JiaoYuXingTu · 教育星图

教材不是目录，是一张可以被"看"的知识结构图。**教育星图**把小学与初中的语文 / 数学 / 英语 / 物理 / 化学 / 历史教材拆成结构化知识单元，再用一套统一的**星系隐喻**画出来（星系 / 星云 / 恒星 / 行星 / 彗星 / 引力 / 星桥 / 星轨），并在其上生成互动练习、脑图总结与跨册知识地图。

![教育星图 · 星系群：星系-中国小学人教版（左）与星系-海外小学 Marble版（右）两套时间轴同屏](docs/images/edu-atlas-galaxy-pair.png)

*教育星图 · 星系群（[`output/web/map3d-pair.html`](output/web/map3d-pair.html)，双击即用、无需联网）：两套时间轴同屏，点一朵星云就地飞进，沿「星系 → 大星云 → 星环 → 子星云 → 星点」逐层展开；点标尺刻度可查看该册的逐点页码清单。*

## 快速开始

1. 直接双击 **[`output/web/index.html`](output/web/index.html)**：按「小学 / 初中 / 跨科目」分段的门户书架，全部是本地网页，不联网、不用装东西。
2. 最常用的三个入口：
   - **门户书架** [`output/web/index.html`](output/web/index.html)：选科目、选册次；
   - **教育星图 · 星系群** [`output/web/map3d-pair.html`](output/web/map3d-pair.html)：双星系知识图谱，项目的视觉主入口；
   - **搜一搜** [`output/web/search.html`](output/web/search.html)：跨册检索生字、词语、课题、单元与例题，结果带教材页码，支持 `?q=分数` 深链。
3. 学习进度、错题本与练习记录都存在本机浏览器（localStorage），不上传、不联网，各页面内可清空。

> 所有页面都是自包含 HTML（数据内联），双击即可在浏览器打开；`file://` 下错题本等本地存储可在各册页与门户总账之间共享。

## 覆盖范围

当前构建覆盖 **60 册 / 6 个学科**，分两个学段（具体以门户首页卡片为准）：

| 学段 | 学科与册数 | 内容颗粒 |
|---|---|---|
| 小学 32 册 | 语文 12 · 数学 12 · 英语 8 | 语文：生字 / 拼音 / 课文 / 练习 / 扩展卡，「学一学 · 想一想 · 玩一玩」三页签；数学：单元 / 课时 / 例题 / 口算与动手器材 ＋ 内容拓展（选修 · 非课本内容，按册一页）；英语：课文 / 单词 / 练习 / 排序 |
| 初中 28 册 | 语文 6 · 数学 6 · 英语 5 · 物理 3 · 化学 2 · 历史 6 | 语文只抽结构（篇目 + 活动，无生字表与单元目标）；数学接小学同一横轴、部分单元借湘教版补位；英语与小学同版面；化学仅九上 / 九下（人教 2024）；历史下册为扫描件 OCR，只到课 |

初中各科的颗粒差异是刻意的：没有统一生字表或文本层的学科不硬造知识点，只摆能从教材证实的结构。

## 入口地图

### 学习页（按册学习）

| 入口 | 说明 |
|---|---|
| [小学 / 初中门户](output/web/index.html) | 分段书架与跨科目入口总览 |
| [语文书架](output/web/chn/index.html) | 小学 12 册 + 初中 6 册（初中段 `#jhs`） |
| [数学书架](output/web/math/index.html?seg=prim) | 小学 12 册（`?seg=prim`）；初中 6 册用 `?seg=jhs` |
| [英语书架](output/web/en/index.html) | 小学 8 册 + 初中 5 册（初中段 `#jhs`） |
| [初中物理](output/web/phy/index.html) · [化学](output/web/chem/index.html) · [历史](output/web/hist/index.html) | 初中三科书架 |

### 知识图谱与跨体系对照

| 入口 | 说明 |
|---|---|
| [教育星图 · 星系群](output/web/map3d-pair.html) | **唯一星图入口**：人教版 × Marble 双星系同屏，飞进展开、点星看引力与页码 |
| [数学概念网格](output/web/mathematics.html) | 18 册 × Marble 12 域，同主题跨册连线 |
| [语文概念地图](output/web/chnmap.html) · [英语话题地图](output/web/enmap.html) | 语文按域 × 册次、英语按话题 × 册次 |
| [物理](output/web/phymap.html) · [化学](output/web/chemmap.html) · [历史概念地图](output/web/histmap.html) | 初中三科的点阵概念图 |
| [Marble 覆盖条](output/web/marble.html) · [概念覆盖](output/web/marble-cover.html) · [课程对照](output/web/marble-curriculum.html) | 人教版与海外 Marble Curriculum 的覆盖 / 领域 / 课程对照（外部对照） |
| [课标对照](output/web/curriculum-std.html) | 义务教育课程标准 2022 版与 2025 修订版比对 |
| [过程能力层](output/web/process.html) | 跨学科过程能力层 |
| `output/web/_legacy/` | 旧版单盘星图与跳转壳，仅存档，不再是入口 |

### 学习工具

- [搜一搜](output/web/search.html)：跨册全文检索，按学科分组、带教材页码，可直达课 / 单元。
- [今天练 10 道](output/web/today.html)：混练出题，最近错题优先，结算与近 7 天记录存本地。
- **错题本**：各册页与门户总账共用同一套 localStorage，可重练、按册清空；门户「错题本 N 道」可跨册混练。

## 本地构建

网页产物是自包含 HTML，**日常使用不需要构建**；只有改了数据或模板后才需要重建。

```bash
pip install -r requirements.txt        # 仅抽取层需要 pymupdf、pypinyin；网页构建只用 Python 标准库
python scripts/build_all.py            # 41 个构建步骤 + 4 道校验（末行报「45 步」），约 150 秒
python scripts/build_all.py --list     # 查看全部步骤
python scripts/build_all.py --full     # 连拼音表一起（约 3 分钟，仅抽取层需要）
```

- `build_all.py` 任一步非零退出即停，避免一半页面是新数据、一半是旧的；末尾校验内部链接、地图点链接与首页数字。
- 改完模板或数据后，先跑各册 `build_*_web.py`，最后跑 `build_shelf.py` 与 `build_search.py`（后两者汇总各册数字）；总控已固定该顺序。
- 首次抽取 / 重抽某学科用 `scripts/extract_*.py`（如 `extract_chinese.py`、`extract_math_junior.py`、`extract_phys_junior.py`），字段契约与提取链路见 [`docs/SPEC.md`](docs/SPEC.md) 第 4、6 节。
- **要加一科或加一册**：照 [`docs/new-subject-checklist.md`](docs/new-subject-checklist.md) 走——壳层（页头 / 统计条 / 左栏 / 颜色变量）只有一处定义，新增时不该再写一套 CSS。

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

- **总纲**：[`docs/SPEC.md`](docs/SPEC.md)（三层架构、数据契约、构建链路）· [`docs/DECISIONS.md`](docs/DECISIONS.md)（D-001–D-270 决策记录）· [`docs/galaxy-design.md`](docs/galaxy-design.md)（星系隐喻分层）· [`docs/p8-data-audit.md`](docs/p8-data-audit.md)（待数据清单落地性审计）· [`docs/inventory.md`](docs/inventory.md)（素材体检）· [`docs/new-subject-checklist.md`](docs/new-subject-checklist.md)（新增学科 / 新增一册接入清单）
- **加一科只改一处**：[`data/subjects.json`](data/subjects.json) 是科目 / 册清单的唯一来源，读入口 `scripts/subjects.py`，校验 `scripts/check_subjects.py`
- **星图与对照**：[`docs/marble-compare.md`](docs/marble-compare.md) · [`docs/marble-coverage.md`](docs/marble-coverage.md) · [`docs/marble-curriculum-map.md`](docs/marble-curriculum-map.md) · [`docs/curriculum-std-cn.md`](docs/curriculum-std-cn.md) · [`docs/curriculum-std-diff-2022-2025.md`](docs/curriculum-std-diff-2022-2025.md) · [`docs/process-layer.md`](docs/process-layer.md) · [`docs/unlock-graph.md`](docs/unlock-graph.md) · [`docs/pre6-guide-mapping.md`](docs/pre6-guide-mapping.md)
- **初中与学科抽取**：[`docs/junior-math-g7a-pilot.md`](docs/junior-math-g7a-pilot.md) 等 `docs/junior-math-g*.md` · [`docs/chinese-junior-extract.md`](docs/chinese-junior-extract.md) · [`docs/english-junior-extract.md`](docs/english-junior-extract.md) · [`docs/physics-extract.md`](docs/physics-extract.md) · [`docs/chemistry-extract.md`](docs/chemistry-extract.md) · [`docs/history-junior-extract.md`](docs/history-junior-extract.md)
- **质检与目录**：[`docs/math-units.md`](docs/math-units.md)（数学目录总表）· `docs/qc-chn-*.md`（语文 12 册质检报告）· [`docs/addl-howto.md`](docs/addl-howto.md)（新增一册课外专项的操作清单：预检 → 抽取 → 定锚点 → 打包验收）· [`docs/addl-chn-g1a.md`](docs/addl-chn-g1a.md)（一上课外专项 11 讲：盘点与挂点证据；入口形态见 D-268 / D-274）

> 小学各科的详细玩法（数学动手器材、语文能力线、英语练习题型、视觉与骨架规范等）已沉淀在 SPEC 第 5 节与 DECISIONS 中，README 不再展开。

## 数据、隐私与许可

- **代码许可**：本项目自建代码、脚本、网页模板与原创文档采用 [MIT License](LICENSE)；教材衍生内容、Marble 第三方数据与第三方依赖不适用 MIT，分层声明见 [NOTICE](NOTICE)。
- `raw_material/` 教材 PDF 仅用于本地学习抽取，不进版本库、不分发；`data/cache/` 为可重建缓存。
- 错题本与练习记录保存在浏览器 localStorage（键 `es.wrong.v1`、`es.today.hist.v1`），不上传、不联网，可在页面内清空。
- 海外对照数据来自 Marble Curriculum，许可为 **ODbL-1.0 / CC-BY-SA-4.0**，相关页面标注「外部对照」；Marble 无中文科，语文不设海外对照物。
- 本项目用于个人学习与研究；教材内容版权归原出版社所有，具体许可边界与第三方声明见 [NOTICE](NOTICE)。
