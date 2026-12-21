# 八下（math-g8b）入层报告

承接 `docs/junior-math-g8a.md`。八下是六册里最长的一册（10.8 万字正文），也是第一次把「勾股、四边形、函数、一次函数、数据的分析」全装进来的一册，因此这一册的 `mid_unbridged` 掉得最多。

## 一、抽取器改了什么

`CN` 章号表原来手写到「二十」。2024 版初中章号是**全书连续**的，八下排到第 24 章，于是「二十一」到「二十四」全部解析成 `None`，四章的内容被并进第 20 章（首跑 `章 2 · 节 39`）。

改法：把字典换成算法。

```python
def _cn2int(t):
    if "十" not in t:
        return _CN_D.index(t)
    head, _, tail = t.partition("十")
    tens = _CN_D.index(head) if head else 1
    ones = _CN_D.index(tail) if tail else 0
    return tens * 10 + ones
```

配套把章名正则的容量从 `{1,2}` 放到 `{1,3}`。这样九上（第 25–29 章）也不用再改。

顺带踩了一个自己挖的坑：替换时用 `s.index('\n\n')` 截取旧块，把紧随其后的 `FW`、`APPENDIX`、`EXAMPLE_RE` 等常量一起吞掉，运行时报 `NameError: FW`。已补回并 `ast.parse` 验证过语法。**教训：按行块替换不要用「下一个空行」当右边界，那不是语义边界。**

## 二、版面事实

| 项 | 八上 | 八下 |
| --- | --- | --- |
| 章 | 6（第 13–18 章） | 6（第 **19–24** 章） |
| 课时 | 19 | 18 |
| 例题 | 64 | 64 |
| 正文 | 8.8 万字 | 10.8 万字 |
| 无例题的节 | 0 | 0 |

章目：

| 章 | 内容 | 主题列 |
| --- | --- | --- |
| 19 | 二次根式 | 式与方程 |
| 20 | 勾股定理 | 平面图形 |
| 21 | 四边形 | 平面图形 |
| 22 | 函数 | 式与方程 |
| 23 | 一次函数 | 式与方程 |
| 24 | 数据的分析 | 统计 |

第 24 章是这一册的价值所在，四节分别是**集中趋势、离散程度、四分位数、数据的分组**。其中 24.3 出现了 16 次「箱线图」，24.4 用「组内离差平方和最小」讲分组——这是 2024 版相对旧教材的新东西，正好对上 Marble 的 `Box plots` 与 `Quartiles and interquartile range`，两条在旧口径下只能算「我方没有」。

## 三、概念层

`data/knowledge/math-g8b/unit_goals.json` 手写 **35 条**（六章 5/5/7/5/6/7）。math 332→**367**，全库 614→**649**。

## 四、回填：13 条 `has` + 1 条 `form`

| Marble 条目 | 年龄 | 依据 |
| --- | --- | --- |
| Applying Pythagoras' theorem | 13–14 | 20.1 求未知边（例1 p25）、门框（例2 p26）、梯子（例3 p26）＋20.2 逆定理 |
| Linear Function Graphs | 12–14 | 23.2 k、b 对图象的影响（例2 p119、例3 p120） |
| Plotting Linear Graphs | 12–14 | 23.2 画图（例1 p117、例2 p119、例3 p120）＋待定系数（例4 p121） |
| Real-Life & Distance-Time Graphs | 13–14 | 23.2 例5（p122）360 km 赴访行程＋22.2 例2（p103）路程—时间图 |
| Modelling with Expressions, Tables & Graphs | 11–13 | 第 22 章三种表示（p100–p109），例3 水库水位表（p106） |
| Simple formulae | 12–14 | 22.1 例2（p94）油箱解析式＋自变量范围；23.1 例（p115）弹簧 |
| Diagonals of quadrilaterals | 11–12 | 21.2 对角线互相平分（例1 p57、例2 p58）；21.3 正方形对角线（例5 p76） |
| Averages and range | 11–13 | 24.1 平均数/加权（例1 p151、例2 p152）、中位数众数（例5 p158、例6 p159）；24.2 极差 |
| Quartiles and interquartile range | 11–14 | 24.3 四分位数与四分位距（例 p179） |
| Box plots | 11–14 | 24.3 箱线图（p176–p181，「箱线图」出现 16 次） |
| Describing distributions | 11–13 | 24.2 极差/方差/标准差（例1 p170、例2 p172、例3 p173）＋24.3 箱线图 |
| Estimating from a sample | 12–13 | 24.1 例3（p155）20 名学生身高、例4（p155）50 盏节能灯 |
| Comparing two populations | 12–13 | 24.2 例1（p170）射击稳定性、例3（p173）两地气温 |

`Describing distributions` 是**第二次翻案**：七上判 `form`（理由「中位数与众数在八下」），八下把 24.2 与 24.3 补齐后升 `has`。note 里改了判据，改判理由保留。

`How samples vary` 判 `form`：24.1 只有「用样本估计总体」，没讲抽样波动/抽样误差的量化。

## 五、读数变化

| 口径 | 八上后 | 八下后 |
| --- | --- | --- |
| 课标 both | 158 | **179** |
| 课标 kb_only | 40 | **23** |
| 课标 kb_unmatched | 22 | **18** |
| Marble need | 1 | **1** |
| Marble both | 223 | **229** |
| Marble marble_only | 118 | 118 |
| Marble mid_unbridged | 61 | **48** |
| Marble covered_no_kb | 111 | **118** |

`kb_unmatched` 首次掉到 18，`kb_only` 从 40 回落到 23——八上看的那两个反向指标，这一册都回去了。

## 六、剩余 48 条

| 域 | 条数 | 卡在哪 |
| --- | --- | --- |
| 数据与统计 | 11 | 散点图与相关、茎叶图/点图、媒体统计批判、抽样波动 |
| 几何 | 9 | 九上（旋转、中心对称、圆）＋ 九下（相似、三角比） |
| 概率 | 9 | **九上第 25 章**（人教版概率全在九年级） |
| 代数 | 6 | 九上（一元二次方程、二次函数） |
| 比与比例 | 6 | 九下（比例线段、相似比） |
| 其余杂项 | 7 | 两位数除法、奇偶规则、估算、切片口径差 |

**概率 9 条与代数 6 条是同一次动作**：都在九上。

## 七、可复现

```powershell
python scripts\extract_math_junior.py math-g8b
python scripts\build_math_knowledge.py math-g8b
python scripts\build_concepts.py
python scripts\build_marble_curriculum_map.py
python scripts\build_all.py
```

## 八、下一步

九上（`math-g9a`，10.3 万字）：一元二次方程、二次函数、旋转、圆、概率初步。这一册能一次结掉 **概率 9 + 代数 6**，是「按域清零」的最后一次大机会。注意九上章号是第 25 章起，`CN` 已算法化，不必再改。
