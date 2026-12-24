# Marble 高中扩展层 · Geography（Grade 9-12）

Marble 上游的地理是全库最薄的一科：**只有 2 个域、34 条、最深 12 岁**（Maps & Spatial Skills 9 · Places & Environments 25）。高中段一条都没有。本层按 Marble 的数据结构与逻辑自建 14 岁以上地理，锚点用 C3 Framework 的 9-12 带（`D2.Geo.*`）。

## 1 规模

| 项 | 值 |
| --- | --- |
| 主题 | 19（地方与环境 13 · 地图与空间技能 6） |
| 先修边 | 31（hard 11 / soft 20） |
| 接缝 | 9 条主题带至少一条指向 base 的 `mt_` 边 |
| 可回 base | 19 / 19 |
| 叶子 | 7（允许，逐条登记见 §4） |
| 年级 | G9 2 · G10 5 · G11 6 · G12 6 |
| 锚点 | `c3-social-studies` 的 `D2.Geo.*.9-12` = **12 / 12 全认领** |
| id 前缀 | `mtx_geo_` |

数据文件：`data/marble_hs/topics_hs_geography.json`、`dependencies_hs_geography.json`；账本与 History 共用 `scripts/author_marble_hs_social.py`。

**为什么只有 19 条**：base 地理只有 34 条、2 个域、最深 12 岁，接缝点全部集中在 latitude/longitude、grid references、scales、managed environments for food、natural hazards 这几个小学/初中主题上；C3 的 D2.Geo 只有 12 条 9-12 码。规模跟着锚点与接缝走，没有为了凑数去铺「区域地理百科」——那既没有码可挂，也不是 Marble 的写法。

## 2 锚点口径

与 History 同一套（D-346）：

- C3 在 Marble 缓存里没有条目正文（`textIncluded=false`、`data` 为 null），学段只能按 **code 后缀 `9-12`** 判，注册表的 anchors 判据拿整条课标条目。
- `D2.Geo.1` … `D2.Geo.12` 的编号属公开框架，每条对应的技能短名与描述本项目自写，不复制 C3 原文。
- 注册表 `code_families: ("D2.Geo.",)`，闸门只在 `D2.Geo.` 族里报缺口，所以读数是 `12 / 12`（C3 同带的 Civ / Eco / Psy / Soc / Anth 不属于地理）。

## 3 闸门（`scripts/validate_marble_hs.py`）

```
=== Marble HS extension · Geography Grade 9-12
topics        19
edges         31  (hard 11 / soft 20)
seam to base  9 topics carry at least one mt_ edge
reachable     19 / 19 topics can walk back to base
leaves        7 (unlock nothing, allowed)
by grade      G9=2  G10=5  G11=6  G12=6
c3-social-studies: codes claimed 12 / 12  (family D2.Geo.)
topics with a non-cn anchor 19 / 19
```

四道闸门见 `docs/marble-hs.md` §3 与 `docs/marble-hs-history.md` §3，口径一致。

## 4 叶子清单（7 条，逐条登记）

`geo_data_limits` 地理数据的光照不到之处 · `geo_projection` 投影与失真 · `geo_food` 城市怎么被喂养 · `geo_deforest` 森林消失与碳循环 · `geo_globalize` 全球化与不均衡发展 · `geo_tourism` 旅游对地方的重塑 · `geo_political` 边界、主权与政治地理

这 7 条是 15–18 岁的末端主题（枢纽在 `geo_urban` / `geo_water` / `geo_disaster` 一条链上），不往外解锁是正常形状。

## 5 第一轮叶子分诊（补的 3 条边）

初版 9 条叶子，补 3 条：

| 边 | 强度 | 理由 |
| --- | --- | --- |
| `geo_data_limits ← geo_fieldwork` | soft | 判数据缺什么，先得自己采过一次 |
| `geo_disaster ← geo_population` | soft | 人口结构决定谁暴露在灾害里 |
| `geo_globalize ← geo_water` | soft | 资源竞争是全球化的尖锐面 |

另有一条被判为**不该补**：`geo_tourism ← geo_globalize` 会让 15 岁的旅游主题去要求 17 岁的全球化主题（年龄倒挂且语义不成立），故不补，旅游保持叶子。

## 6 上盘（D-346 顺带修的一处空缺）

**地理原先完全不在星图上**：`scripts/build_marble_galaxy.py` 的 `LIT` 只有 Mathematics / English / Science / History 四科，base 那 34 条地理从来不上盘，扩展层并入后同样不可见，图例「高中扩展层 N 条」也不计它。

高中段补齐后没有理由再让整科缺席，本轮把它加成**第五臂**（玫瑰色 `#e0a3c8`，两臂：地图与空间 · 地方与环境），`ARMS` / `DOMCN` 同步补上「地图与空间技能」「地方与环境」两条中文名。

盘上实测（2026-12-24，`output/web/map3d-pair.html`）：右盘 **1,813 点 / 393 星团**，地理 **53 点**（base 34 + 扩展 19），扩展层 256 点全部上盘（数学 104 · 英语 88 · 历史 45 · 地理 19）。

## 7 复现

```
.venv\Scripts\python.exe scripts\author_marble_hs_social.py     # 与 History 同一账本，写四份文件
.venv\Scripts\python.exe scripts\validate_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_hs.py
.venv\Scripts\python.exe scripts\build_marble_galaxy.py
.venv\Scripts\python.exe scripts\build_pair.py
```

## 8 许可

数据层 ODbL-1.0、文字层 CC-BY-SA-4.0；上游不改，`mtx_geo_` 前缀独立存放，上游指纹在 `base.sha256`。详见 `NOTICE` 第 3 条。
