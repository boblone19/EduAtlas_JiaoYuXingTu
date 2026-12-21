# raw_material — 原始教材（只读区）

## 铁律

本目录下的文件是**不可变的原始素材**：不修改内容、不就地覆盖、不在此目录里做任何加工。
所有加工产物请写到 `data/derived/`，所有交付物写到 `output/`。

文件名统一由 `scripts/normalize_names.py` 管理，**不要手工改名**（否则清单与改名记录会对不上）。

## 目录与命名规范

三层：`<学段>/<科目>/<出版社>_<书名>.pdf`。学段是 `elementary-school` / `junior-high-school` /
`senior-high-school`；科目是 `chinese` / `english` / `mathematics` / `physics` / `chemistry`。

```
义务教育（小学、初中）：
  <出版社>_义务教育教科书·<科目>_<年级><上|下|全一>册.pdf
  例：人教版_义务教育教科书·语文_二年级上册.pdf
      湘教版_义务教育教科书·数学_八年级上册.pdf

普通高中：
  <出版社>_普通高中教科书·<科目>[（A版|B版）]<必修|选择性必修><册次>.pdf
  例：人教版_普通高中教科书·数学（A版）必修 第二册.pdf
      人教版_普通高中教科书·化学选择性必修1 化学反应原理.pdf
      湘教版_普通高中教科书·数学必修 第一册.pdf
```

- **出版社前缀默认人教版**：原名没标版别的一律补 `人教版_`；已带 `湘教版` 的只把分隔符规范成
  `湘教版_`，不会被改成人教版。`湘少版`（湖南少年儿童出版社）与湘教版不是同一社，独立保留。
- 原名里的 `（根据2022年版课程标准修订）`、`（三年级起点）`、下载 UUID 与 `2026-12-21-10-33-xx`
  时间戳后缀已移除；版本信息改记录在 `data/manifest.csv` 的 `edition` 字段。
- 改名映射与校验值见 `data/rename_log.csv`（含 `old_rel_path`，可反查已不存在的旧路径）。

## 内容

107 册，共 15,385 页，4.13 GB，覆盖三学段五科目。

| 学段 | 科目 | 目录 | 册数 | 出版社 | 覆盖 |
| --- | --- | --- | ---: | --- | --- |
| 小学 | 语文 | `elementary-school/chinese/` | 12 | 人教版 | 一上 ~ 六下，完整 |
| 小学 | 数学 | `elementary-school/mathematics/` | 12 | 人教版 | 一上 ~ 六下，完整 |
| 小学 | 英语 | `elementary-school/english/` | 16 | 人教版 8 / 湘少版 8 | 三上 ~ 六下，两套并行（英语自三年级起开设，一、二年级无教材） |
| 初中 | 语文 | `junior-high-school/chinese/` | 6 | 人教版 | 七上 ~ 九下，完整 |
| 初中 | 数学 | `junior-high-school/mathematics/` | 12 | 人教版 6 / 湘教版 6 | 七上 ~ 九下，两套并行 |
| 初中 | 英语 | `junior-high-school/english/` | 5 | 人教版 | 七上 ~ 八下 + 九上（九年级下册无教材） |
| 初中 | 物理 | `junior-high-school/physics/` | 3 | 人教版 | 八上、八下、九全一册，完整 |
| 初中 | 化学 | `junior-high-school/chemistry/` | 2 | 人教版 | 九上、九下，完整 |
| 高中 | 语文 | `senior-high-school/chinese/` | 5 | 人教版 | 必修上下 + 选择性必修上中下 |
| 高中 | 数学 | `senior-high-school/mathematics/` | 16 | 人教版 A 5 / B 7 / 湘教版 4 | 必修 + 选择性必修 |
| 高中 | 英语 | `senior-high-school/english/` | 7 | 人教版 | 必修 1-3 + 选择性必修 1-4 |
| 高中 | 物理 | `senior-high-school/physics/` | 6 | 人教版 | 必修 1-3 + 选择性必修 1-3 |
| 高中 | 化学 | `senior-high-school/chemistry/` | 5 | 人教版 | 必修 1-2 + 选择性必修 1-3 |

合计与逐册页数、文本层体检结果见 `docs/inventory.md`（由脚本生成，勿手改）。

### 两个和「册数是否完整」有关的常识，别当成缺失

- **小学英语从三年级起开设**，一、二年级本就没有英语教材；人教、湘少都只出 3~6 年级。
- **初中英语九年级只有上册**（九下用于中考复习，不是教材册次）。

### 英语两套并存的三点注意

1. 小学英语 `人教版 8 册` **不是同一个系列**：三上~六上是「精通」，五下、六下是「PEP（三年级起点）」。
   做跨教材对齐时不能把人教社当成一条连续年级线。
   **补 PEP 册时文件名必须带 `PEP`**，例：`人教版PEP_义务教育教科书·英语（三年级起点）_三年级上册.pdf`，
   否则会和精通同册次撞 `book_id`（脚本会直接报错中止，不会静默覆盖）。
   待补：PEP 三上、三下、四上、四下、五上、六上（6 册）。
2. 现行派生数据（`data/derived/en/`）**按湘少版抽取**，清单里 `eng-g3a` 指湘少版、`eng-g3a-rm` 指人教社。
   要换源先跑 `scripts/extract_en_rm.py` 抽人教社，别直接改 `PUBLISHER`。
3. 两套的领域对齐结论见 `docs/en-editions-merge.md`（40 个领域：共有 28、仅湘少 9、仅人教 3）。

## 与清单的关系

文件名不作为册次依据。册次以 `data/manifest.csv` 为准，该表由 `scripts/build_manifest.py` 从本目录扫描生成，包含：

- `canonical_id`：稳定册次 ID，下游 `extract_*` 脚本按它查文件
  - 义务教育：`<科目>-g<年级><a|b>`（`chn-g2a`、`math-g8b`、`phy-g9c` 全一册）
  - 高中：`<科目>-s-<bx|xx><册>[-a|-b]`（`math-s-bx1-a` = 人教 A 版必修第一册；
    语文按上下册分：`chn-s-bx-a`、`chn-s-xx-m`）
  - 同册次多出版社并存时，**主用版本占基础 id，其余加出版社后缀**：
    小学英语基础 id 归**湘少版**（`eng-g3a`，现行派生数据按它建），人教版为 `eng-g3a-rm`；
    初中数学基础 id 归人教版（`math-g7a`），湘教版为 `math-g7a-hn`
- `stage` / `publisher` / `volume`：学段、出版社、高中册次
- `rel_path`：相对本项目根目录的路径
- `sha256`：文件校验值，用于确认原始件未被替换或损坏
- `pages` / `text_ratio` / `text_layer`：体检指标

新增或替换素材后，先跑 `scripts/normalize_names.py`（可先不带 `--apply` 预演），
再跑 `python scripts/build_manifest.py` 刷新清单与体检报告。

> 解释器提示：`build_manifest.py` 与各 `extract_*` 需要 pymupdf，用**系统 python** 跑；
> `.venv` 里没有 pymupdf，只能跑 `normalize_names.py` 这类纯文本脚本。

## 使用边界

素材页脚自带「仅供个人学习使用，未经授权不得另做他用」。本项目定位为家庭自用学习工具；
若后续需要对外发布，只发布自建的游戏、题目与总结内容，不再分发教材原文与插图（见 `docs/SPEC.md` 第 11 节）。
