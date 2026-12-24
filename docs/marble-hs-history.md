# Marble 高中扩展层 · History（Grade 9-12）

Marble 上游的历史只到 14 岁（Ancient Egypt 30 · Ancient Greece & Rome 31 · Medieval Times 26 · Modern History 15 · Historical Thinking 11 · Family & Community History 7 · Early Societies 2，共 122 条），没有 15–18 岁的内容。本层按 Marble 的数据结构与逻辑自建高中段历史，锚点用 C3 Framework 的 9-12 带。

## 1 规模

| 项 | 值 |
| --- | --- |
| 主题 | 45（历史思维 20 · 现代史 14 · 中世纪 5 · 古埃及 2 · 古希腊与古罗马 2 · 家庭与社区史 2） |
| 先修边 | 76（hard 34 / soft 42） |
| 接缝 | 26 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 45 / 45 |
| 叶子 | 18（允许，逐条登记见 §4） |
| 年级 | G9 11 · G10 12 · G11 16 · G12 6 |
| 锚点 | `c3-social-studies` 的 `D1.*.9-12`（5）+ `D2.His.*.9-12`（17）= **22 / 22 全认领** |
| id 前缀 | `mtx_hist_` |

数据文件：`data/marble_hs/topics_hs_history.json`、`dependencies_hs_history.json`；账本 `scripts/author_marble_hs_social.py`（与 Geography 同一份）。

## 2 锚点口径（C3 与 Marble 的差异）

C3 在 Marble 缓存（`data/cache/marble/curriculum-standards.json`）里 **`textIncluded=false`、`data` 为 null**，条目只有 `{key, code}`，没有标准正文，也没有 `gradeLevel` 字段可筛。两点据此定：

1. **学段按 code 后缀判**：C3 的 K-2 / 3-5 / 6-8 / 9-12 四档直接写在编号末尾（`D2.His.11.9-12`），所以注册表里 History / Geography 的 anchors 判据是 `lambda t: t["code"].endswith("9-12")`，闸门的判据入参也相应从 `data` 字典改成整条课标条目（D-346）。
2. **标准释义自写**：code 归属公开框架（编号是公开事实），但每条编号对应的技能短名与描述由本项目撰写，写进 `name` / `description`，不复制 C3 原文。这与预科锚点池“只记编号、短名自写”的口径一致（D-338）。

**码族收窄**：C3 是社会科总框架，9-12 带 131 条里含 Civ 14 · Eco 15 · Psy 23 · Soc 18 · Anth 15。历史只对 `D1.`（探究）与 `D2.His.` 负责，其余族属于公民/经济/心理/社会/人类学，不该算历史缺口。注册表加了 `code_families` 字段，闸门只在本科目负责的族里报「还缺多少」——所以读数是 `22 / 22`，而不是 `22 / 131`。

## 3 闸门（`scripts/validate_marble_hs.py`，四道，逐科目跑）

```
=== Marble HS extension · History Grade 9-12
topics        45
edges         76  (hard 34 / soft 42)
seam to base  26 topics carry at least one mt_ edge
reachable     45 / 45 topics can walk back to base
leaves        18 (unlock nothing, allowed)
by grade      G9=11  G10=12  G11=16  G12=6
c3-social-studies: codes claimed 22 / 22  (family D1.·D2.His.)
topics with a non-cn anchor 45 / 45
```

四道：schema（字段集与上游逐字同构、年龄 14–18、证据与 `{{name}}` 占位符齐备）· graph（id 不撞 base、前置存在、hard 边年龄单调）· codes（码真实存在且落在本科目声明的 9-12 锚点里）· seam（根话题必须有回 base 的边、无孤立点、每条都能走回 base）。全局再跑一次合并环检测。

## 4 叶子清单（18 条，逐条登记）

叶子 = 没有任何扩展条目把它当先修的末端主题。历史内容主题天然是「应用节点」，不往外解锁是正常的；这里逐条登记，避免以后把「叶子多」误读成漏连。

**方法类（7）**：`qs_experts` 史家之争 · `qs_contexts` 时代的提问条件 · `persp_present` 当下如何改写对过去的读法 · `significance` 历史重要性 · `interp_sources_used` 二手解释背后的史料 · `arg_evidence` 史料进入论证 · `inquiry_extend` 顺着新问题找新史料

**内容类（11）**：`anc_rome` 从共和到帝国 · `anc_belief` 古代信仰与政治权力 · `med_islam` 伊斯兰黄金时代与知识转移 · `em_renaissance` 印刷、赞助与文艺复兴 · `em_slave_trade` 大西洋奴隶贸易及其经济 · `mod_enlighten` 启蒙思想与革命 · `mod_imperial` 帝国主义与瓜分非洲 · `mod_holocaust` 二战与大屠杀 · `mod_decolon` 非殖民化与新国家 · `mod_global` 1990 年以来的全球化 · `fam_migration` 公共档案里的家族迁徙

合计 7 + 11 = 18。

条数解释：初版 26 条叶子，补了 §5 的 8 条边后降到 18。剩下这 18 条里，方法类 7 条本来就是「终点技能」（写论证、比较解释、顺问题找史料，没有更高阶的历史主题要它们当前置），内容类 11 条是 16–18 岁的末端主题（大屠杀、全球化、非殖民化这类）——不往外解锁是教材编排的正常形状，不是漏连。

## 5 第一轮叶子分诊（补的 8 条边，都是真漏连）

第一轮 26 条叶子，逐条看过之后补 8 条内容链的边（其余判定为正常末端，登记在 §4）：

| 边 | 强度 | 理由 |
| --- | --- | --- |
| `anc_belief ← anc_nile` | soft | 王权把河流的秩序接到神圣秩序上 |
| `anc_rome ← anc_polis` | soft | 罗马共和是透过希腊政治思想被读的 |
| `med_trade ← med_feudal` | hard | 城镇从它逐渐取代的庄园经济里长出来 |
| `med_trade ← med_crusade` | soft | 十字军路线带的就是复活城镇的贸易 |
| `em_renaissance ← med_trade` | soft | 文艺复兴是城市商业财富买的 |
| `em_reform ← med_plague` | soft | 瘟疫后劳工的不满汇进改革潮流 |
| `em_slave_trade ← em_columbian` | soft | 大西洋体系从哥伦布交换开始 |
| `mod_enlighten ← em_science` | hard | 启蒙论证建立在新自然哲学上 |

（上表 8 条，其中 `mod_enlighten ← em_science` 是 hard，故 hard 从 32 升到 34；叶子从 26 降到 18。）

## 6 盘上实测（2026-12-24）

`output/web/map3d-pair.html` 右盘（Marble 侧）：历史 **167 点**（base 122 + 扩展 45），14–18 岁暖色刻度环内出现「史家之争」「史料来源」「多重因果」「十字军」「大屠杀」「非殖民化」等扩展主题；历史科目的科内引力边随先修边一起上盘。图例「高中扩展层 N 条」按合并层实际条数走（现 256 条）。

## 7 复现

```
.venv\Scripts\python.exe scripts\author_marble_hs_social.py     # 账本 → 四份数据文件
.venv\Scripts\python.exe scripts\validate_marble_hs.py          # 四道闸门（逐科目）+ 全局无环
.venv\Scripts\python.exe scripts\build_marble_hs.py             # 合并层 v2 + 码索引 + 年龄覆盖图
.venv\Scripts\python.exe scripts\build_pair.py                  # 双星系页
```

`scripts/build_all.py` 里是相邻四步：`数据·高中扩展层·史地` → `数据·扩展层闸门` → `数据·扩展层合并` →（后续）`图谱·双星系对位页`。

## 8 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0，与上游同许可分层；上游文件不改，扩展层以 `mtx_hist_` 前缀独立存放，上游指纹记在 `base.sha256`。详见 `NOTICE` 第 3 条。C3 编号属公开框架，条目释文本项目自写（§2）。
