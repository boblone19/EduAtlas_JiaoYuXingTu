# _legacy · 单盘存档（D-152）

这两个文件是**退场的单星系页**，不是入口。对外的唯一入口是 `../map3d-pair.html`（星系群）。

| 文件 | 是什么 | 由谁生成 |
| --- | --- | --- |
| `map3d.html` | 星系-中国小学人教版 · 三科单盘星图（551 点 / 224 子星云 / 12 环 / 628 条先修） | `scripts/build_galaxy.py` |
| `map3d-marble.html` | 星系-海外小学 Marble版 · 数学+英语单盘星图（841 点 / 153 星团 / 两套轴） | `scripts/build_marble_galaxy.py` |
| `map3d-cone.html` | 更早的 V 形锥体版（507 点，D-144 就退场了），纯对照 | `scripts/build_map3d.py` |

原地址 `output/web/map3d.html`、`output/web/map3d-marble.html`、`output/web/map3d-cone.html`、
更早的 `output/web/map3d-galaxy.html` 现在各是一张 0 秒跳转壳（`scripts/_redirect.py` 写），
跳到 `map3d-pair.html`。

## 为什么还留着

只有一个理由：**视觉调参时的 1:1 参照**。星系群页两盘并排 + 扇区 + 臂雾，细节和单盘不一样，
改星点大小、光晕、引力线这些参数时，拿单盘对照更快看清差异。

## 它们已经没有独占功能

三层就地展开、臂雾、旋臂、递进星桥、孤星、科目筛选、星环点击、**逐点页码清单**、年级↔年龄对照，
全部在 `map3d-pair.html` 里（见 `docs/galaxy-design.md` 第 6 节）。所以这份存档随时可删：

- 删文件：`output/web/_legacy/`（连同目录）、`web/templates/map3d.html`、`web/templates/map3d_marble.html`、
  `web/templates/map3d_cone.html`、`scripts/build_map3d.py`，
  以及 `scripts/build_galaxy.py` / `scripts/build_marble_galaxy.py` 的 `main()` 与产物路径。
- **不能一起删的**：`build_galaxy.build_payload()` 与 `build_marble_galaxy.build_payload()` ——
  `scripts/build_pair.py` 直接 import 它们取数。删之前先把这两个函数搬进 `build_pair.py`
  或独立的 `galaxy_payload.py`，否则星系群页会构建失败。

## 重新生成

```
.venv\Scripts\python.exe scripts\build_galaxy.py         # → _legacy/map3d.html + 两张跳转壳
.venv\Scripts\python.exe scripts\build_marble_galaxy.py  # → _legacy/map3d-marble.html + 一张跳转壳
.venv\Scripts\python.exe scripts\build_pair.py           # → ../map3d-pair.html（入口）
```
