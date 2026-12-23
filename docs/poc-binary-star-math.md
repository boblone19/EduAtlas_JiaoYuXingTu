# 数学科双星 / 多归属归并 PoC

> 状态：P6a 种子、P6b 构建期加载器与 P6c 星卡展示已落地；当前无 `approved` 分组，因此默认 payload 与主盘视觉不变，星卡归属 UI 处于待真实 approved 数据激活状态。
> 复跑：`python scripts/poc_binary_star_math.py`
> 候选输出：`data/derived/poc_binary_star_math.json`
> 复核种子：`data/derived/math_multi_attribution.json`（P6b 只消费 `approved`；`candidate` / `rejected` 仅计数留档）

## 1. 结论

双星隐喻适合表达**同一课程实体在同一星系内的多归属**，例如一个数学技能同时出现在多册、多单元；但它不适合表达人教与 Marble 两套体系之间的覆盖差。跨体系覆盖差继续使用「孤星 + `marble-cover.html` 对照表」。

本次 PoC 用数学科 473 个星点验证了一件事：**现有数据能支持保守候选发现，但不足以自动生成正式 `bids[]`**。精确同名和 `repeat_of` 线索很少，模糊名称相似度会把“同主题进阶”误判成“同一实体”。因此正式落地应采用“人工复核映射文件 + 构建期校验 + 星卡展示”的路线，不能让 fuzzy 结果直接进入静态 payload。

## 2. 数据现状

PoC 复用 `build_galaxy.build_payload()` 的数学过滤口径：

- 主概念文件 `data/derived/concepts.json`：数学 425 条。
- 补充文件 `data/derived/concepts_supplement.json`：数学 48 条。
- 合计 **473 个数学星点**：concept 168、skill 273、activity 20、review 12。
- 覆盖 21 个 `book_id`（含 3 个湘教补充册）、139 个 `unit_id`。
- 27 个点无法通过 `unit_theme.py` + `marble_map.json` 映射到数学知识域，主要是综合实践类单元。

单元 / 主题级螺旋线索很丰富：

- `chains.json` 有 23 条主题链，其中 20 条跨册。
- 115 个单元落在主题链上，覆盖 446 / 473 个数学点。
- 但这些链表达的是“同一主题跨册发展”，不是“同一个星点属于多个单元”。

## 3. 隐喻边界

| 关系 | 业务含义 | 合适表达 | 本次结论 |
|---|---|---|---|
| 同一数学技能 / 概念出现在多册或多单元 | 一个课程实体有多个归属 | 双星 / 聚星、`bids[]`、星卡归属清单 | 适合，但需人工确认 |
| 人教 vs Marble 覆盖差 | 两套课程体系的有 / 无 / 学前覆盖 | 孤星环、`cov`、`marble-cover.html` | 不使用双星 |
| 湘教版补充人教内容 | 同体系内版本借用 | 现有 `br` / 「借自湘教版」 | 不另造 `borrowed` |
| 跨星系引用外部概念 | 来源、方向、引用边 | 过境星 | 当前缺少引用数据，不做 |
| 先修依赖 | 一个概念先于另一个概念 | 引力线 / 递进星桥 | 不能当作多归属 |

## 4. PoC 方法

脚本 `scripts/poc_binary_star_math.py` 只读取现有派生数据：

1. 合并 `concepts.json` 与 `concepts_supplement.json` 的数学记录。
2. 用 `unit_theme.UNIT_THEME` 和 `marble_map.json` 给单元补知识域。
3. 生成三类候选信号：
   - `explicit_repeat`：源数据 `repeat_of` 显式指向首次出现记录。
   - `exact_name`：规范化名称完全相同且跨册 / 跨单元。
   - `fuzzy_name`：同知识域、同类型、跨册，名称字符 Jaccard ≥ 0.58 或包含度 ≥ 0.82。
4. 叠加复核上下文：
   - `chains.json` 共享主题链；
   - `unlock_edges.json` 直接先修边警告。
5. 输出候选 JSON，不写主盘渲染。

阈值只用于发现候选，不代表自动合并精度。

## 5. 候选结果与人工判断

共得到 **4 对候选**：high 1、medium 2、low 1；其中 3 对共享主题链，1 对存在先修边警告。

| 置信 | 候选 | 信号 | PoC 复核判断 |
|---|---|---|---|
| high | `c:mg-math-g3a-u8-g3`（三上·分数的初步认识）↔ `c:mg-math-g5b-u7-g1`（五下·分数的加法和减法） | `repeat_of`、精确同名、共享「分数」链；但存在先修边 | **不能直接自动合并**。三上是初步认识，五下是分数加减法，深度不同；`repeat_of` 只证明原文重复。若人工确认是同一技能的螺旋复现，可进入 approved 映射；否则保留两个星点，用递进星桥 / 引力表达发展关系。 |
| medium | `c:mg-math-g3b-u1-g1`（认识轴对称图形）↔ `c:mg-math-g4b-u7-g1`（认识轴对称图形的对称点和对称轴） | 模糊包含、共享「图形的运动」链 | 更像概念进阶，不是同一实体；倾向不合并。 |
| medium | `c:mg-math-g3a-u8-g3`（同分母分数加减法）↔ `c:mg-math-g5b-u7-g2`（异分母分数加减法） | 同域同链、名称相似 | 运算对象不同，属于相关技能；倾向不合并。 |
| low | `c:mg-math-g5a-u4-g1`（补全轴对称图形、画平移图形）↔ `c:mg-math-g7b-u1-g7`（画平移后的图形） | 局部名称重叠 | 单元主题从「图形的运动」转到「线与角」，跨学段且语义范围不同；不合并。 |

结果说明：**名称相似度不能作为双星归属的主依据**。教材螺旋课程中，同一主题会反复出现，但“反复出现”通常是进阶、依赖或主题链，不一定是同一个课程实体的多归属。

P6a 已把初步判断写入 `data/derived/math_multi_attribution.json`：第 1 对为 `candidate`，其余 3 对为 `rejected`；种子文件当前不被构建期消费。

## 6. 正式数据契约建议

### 6.1 人工复核映射文件

P6a 已建立种子文件 `data/derived/math_multi_attribution.json`，当前包含 1 个 `candidate` 与 3 个 `rejected` 分组；构建期未来只消费 `approved` 分组。正式 schema 如下：

```json
{
  "version": 1,
  "groups": [
    {
      "group_id": "math-binary-0001",
      "status": "approved",
      "canonical_name": "示例：同一技能的多册归属",
      "primary_point_id": "c:mg-math-g5b-u7-g1",
      "members": [
        {
          "point_id": "c:mg-math-g3a-u8-g3",
          "book_id": "math-g3a",
          "unit_id": "math-g3a-u8",
          "role": "secondary",
          "evidence": ["manual_review", "repeat_of"]
        },
        {
          "point_id": "c:mg-math-g5b-u7-g1",
          "book_id": "math-g5b",
          "unit_id": "math-g5b-u7",
          "role": "primary",
          "evidence": ["manual_review"]
        }
      ],
      "note": "人工确认同一课程实体；若只是螺旋进阶，不应进入此文件。"
    }
  ]
}
```

约束：

- `status` 只允许 `approved` / `candidate` / `rejected`；构建期只消费 `approved`。
- `candidate` / `rejected` 不被 P6b 构建读取；`rejected` 仅保留复核留档。
- 每个 group 必须有且仅有一个 `primary_point_id`。
- 每个 member 必须能在 `build_galaxy.build_payload()` 的数学点中找到，且 `book_id` / `unit_id` 与源单元一致。
- `evidence` 至少包含 `manual_review`；`repeat_of`、`shared_chain`、`name_similarity` 只能作为辅助证据。
- 种子中的 `assistant_pre_review` 是助手初筛，不是人工最终批准；`candidate` 必须经人工确认后才能改为 `approved`。
- 禁止把 `unlock_edges.json` 的先修边直接写进 `bids[]`。

P6b 已在 `scripts/build_pair.py` 实现 `load_approved_multi_attribution()` 与 `apply_approved_bids()`：

- 只读取 `status=approved`；`candidate` / `rejected` 计数并跳过。
- approved 成员必须包含 `manual_review`，且 `point_id`、`book_id`、`unit_id` 必须与 `build_galaxy.build_payload()` 一致。
- 同一星点不得属于多个 approved 分组；每组必须恰好一个 primary。
- approved 分组的全部成员 `book_id` / `unit_id` 会去重合并进每个成员星点的 `bids[]`。
- 当前种子没有 approved 分组，因此 `build_cn()` 输出的 `bids[]` 与 P6b 前一致。

### 6.2 与现有 `pts[].bids[]` 的关系

P4 已在最终 pair payload 中预留 `pts[].bids[]`。P6b 保持字符串数组契约：基础值来自 `reserve_bids()` 派生的主归属册 ID，approved 分组的成员册/单元 ID 再合并进去。

P6c 已接入星卡展示，但没有把 `bids[]` 改成对象数组：存在 approved 分组时，构建期额外写入 `gal.cn.bidLabels` 与 `gal.cn.uidLabels`，前端按 ID 查中文标签；标签表缺失时再用 ID 规则兜底。这样 `bids[]` 保持轻量字符串契约，展示标签与归属 ID 分离。

未来若要在多盘、多科目间复用完整归属对象，再升级为：

```json
"bids": [
  {"kind": "book", "id": "math-g3a", "label": "三年级上"},
  {"kind": "unit", "id": "math-g3a-u8", "label": "分数的初步认识"}
]
```

升级时必须同步模板星卡、构建校验和 CDP 验证；当前字符串 ID 仍只承担构建期数据出口，主盘不据此绘制归属弧线。

### 6.3 渲染边界（P6c 已实现星卡层）

- 主盘不画多条归属弧线，避免与引力线、旋臂、递进星桥抢视觉。
- `bids.length <= 1` 时保持现状，不显示双星徽标或归属清单。
- `bids.length > 1` 且数据 approved 后，星卡标题显示「✦✦ 双星」徽标，卡内列出全部册 / 单元归属；标签来自构建期条件写入的 `bidLabels/uidLabels`，缺失时前端用 ID 规则兜底。
- P6c 不做主盘星点角标或轨道线；主盘角标是否增强需另行截图验收。
- 人教与 Marble 的跨体系对照不进入 `bids[]`，继续由 `cov`、孤星环和 `marble-cover.html` 表达。

## 7. 实施路线

1. **P6a 人工复核种子（初版已完成）**：已把 4 对候选写入 `math_multi_attribution.json`：1 个 `candidate`、3 个 `rejected`；仍需人工最终确认 candidate，且本阶段不接构建。
2. **P6b 构建期接入（初版已完成）**：`build_pair.py` 已实现 approved 加载、校验、去重与 `bids[]` 合并；当前无 approved 分组，构建日志会报告 approved / candidate / rejected 计数，几何与默认视觉不变。
3. **P6c 星卡展示（初版已完成）**：星卡标题显示双星徽标，卡内列出全部册 / 单元归属；普通点无变化，主盘不画归属弧线。真实 approved 数据进入后才会在默认产物中出现。
4. **P6d 扩展科目**：数学口径稳定后，再复制到语文 / 英语 / 物理 / 化学；每个科目必须有自己的人工映射或可靠稳定 ID，不能直接套用名称相似度。

## 8. 验收标准

- fuzzy 候选不得自动写入正式 payload。
- P6c 已用临时 approved 夹具验证：多归属星卡出现徽标与清单，普通星点不出现；验证后夹具不提交。
- P6a 种子必须通过 point id、book/unit、唯一 primary 与状态约束校验；`candidate` / `rejected` 不得进入最终 payload。
- approved 分组的所有 point id 必须存在，主归属唯一，成员去重。
- 构建日志报告 approved groups、members、覆盖星点数和被拒绝候选数。
- `bids.length <= 1` 的星点渲染与当前版本一致。
- 主盘不新增归属弧线；星卡清单不与引力线、星桥文案重叠。
- CDP 验证 `bids` 数据、星卡文案和截图；提交前运行 `node --check` 与 `python -m py_compile`。

## 9. 非目标

- 不把 `chains.json` 的主题链直接当作星点多归属。
- 不把 `unlock_edges.json` 的先修关系当作归属关系。
- 不实现人教 ↔ Marble 跨盘双星或过境星。
- 不在 V2 默认主盘中新增跨册归属连线。
