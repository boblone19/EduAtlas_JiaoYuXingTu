# 用湘教版补概率：中国侧唯一没有教材支撑的一块

## 一句话结论

人教 2024 版九上没有概率章，手上的九下 PDF 又是 2013 旧版（概率在旧版九上第 25 章），两头都缺——这就是湘教版存在的意义。抽湘教版九下**第 4 章概率**三节（12588 字、4 例）入层后，Marble 侧 `mid_unbridged` **42 → 36**，其中 **6 条靠"借来的证据"结案**，剩 3 条湘教版也没讲（对立事件、独立/相依事件、Venn 图）。

## 一、为什么是"借"，而不是假装人教有

| 事实 | 依据 |
| --- | --- |
| 人教 2024 版九上（第 25–30 章）无概率 | `data/derived/math/math-g9a/outline.json`：一元二次方程、二次函数、反比例函数、旋转、圆、直线与圆 |
| 人教九下 PDF 是 2013 旧版（第 26–29 章） | 同上，`math-g9b`；2013 版概率初步在旧版九上第 25 章 |
| 湘教版九下第 4 章正好是概率 | 目录：4.1 随机事件与可能性（p119）、4.2 概率及其计算（p124）、4.3 用频率估计概率（p134） |

所以在数据层加了一个 **`borrowed` 字段**：`state=has` 照常判（中国课程确实有这个内容），但每一条都记着"证据来自湘教版九下第 4 章"。桥输出 `marble_curriculum_map.json` 里也留了这一列，`stats.marbleBorrowed = 6`。

这样两个问题可以分开回答，不会混成一个数：

- **中国侧有没有这块内容**？有（6 条 has）。
- **人教这一版有没有这块内容**？没有（6 条全带 borrowed）。

## 二、抽取怎么做的：不解析目录，用人工核对的页区间

湘教版目录是三栏排版、章名拆成「概　率」两行、页码单独成行，套 `parse_toc` 会得到一堆半截名字。补充册只抽一两章，改走新脚本 `scripts/extract_math_supp.py`：

- 输入 `data/specs/math-supp/<book_id>.json`（书 id、偏移、章、节的印刷页起止）
- 版面识别全部复用初中版：行聚类、例题/练习正则、字数统计、`emit_primary_schema`
- 输出与其它册**完全同构**（`outline.json` / `units.json` / `units/*.json` / `sections/*.json` / `meta.json`），额外加一个 `supp.json` 记录"这是节选"

书 id 用 manifest 里现成的 `math-g9b-hn`（湘教版九年级下册），不新造 id——`build_manifest.py` 是按 PDF 全量重扫的，手写的 id 活不过下一次重建。

| 项 | 值 |
| --- | --- |
| 偏移 | +6（印刷 119 = 0 基 125，即物理第 126 页） |
| 章 / 节 | 1 / 3 |
| 例题 | 4（4.1 立方体涂色、4.2 掷两枚硬币 + 三人传球、4.3 瓷砖合格品） |
| 练习板块 | 9 |
| 正文 | 12,588 字 |
| 目标 | 6 条 |

## 三、修的一个版面坑：湘教版的「例」是徽章图形

湘教版把「例」画成图形徽章，图形里的「例」也进了文本层，于是行首成了 `例例1`，`^例\s*\d` 匹配不上，4.1 那条例题整天丢失（首跑 `例 3`，只有 4.2 的两例和 4.3 的一例）。

改法：`scan_section` 里，若行首是 `例例`，先去掉一个「例」再匹配。人教版的版面没有这种重复，重跑 `math-g9b` 仍是 `节 26 · 例 30 · 49792 字`，无回归。

## 四、回填 6 条（全部标 borrowed）

| Marble 条目 | 年龄 | 改判 | 依据 |
| --- | --- | --- | --- |
| Calculating Simple Probability | 10–13 | none → **has** | 4.2.1 概率的概念（p124 摸球 1/2、转盘 1/3）、P(A)=m/n（p125） |
| Experimental probability | 10–13 | form → **has** | 4.3 用频率估计概率：掷硬币（p135）、例瓷砖（p136）、频率稳定后估计（p139） |
| Probability models | 12–13 | none → **has** | 4.2 等可能模型（n 种等可能结果各 1/n）＋ 4.3 频率模型 |
| Simulating chance events | 12–13 | none → **has** | 4.3「IT 教室 用计算机模拟掷硬币试验」（p139–p140）：RAND/COUNTIF 模拟 5000 次 |
| The 0-to-1 Probability Scale | 10–12 | none → **has** | 4.2.1（p125）：0≤m≤n → 0≤P(A)≤1，必然 1、不可能 0，附可能性数轴 |
| Tree diagrams | 12–14 | none → **has** | 4.2.2 树状图法（p129 剪刀石头布）、例2（p129–p130）三人传球 8 种结果 |

**没结的 3 条**（湘教版这一章也没有正文，按 D-177 不硬判）：

- `Complementary events`——全章"对立""相反"出现 0 次，没讲 P(A)+P(对立)=1。
- `Independent and dependent events`——"独立"出现 0 次；三人传球虽是独立重复，但正文没把独立性作为概念讲。
- `Sets & Venn Diagrams`——"维恩""集合"出现 0 次。

## 五、读数变化

| 指标 | 九下入层后 | 补湘教版概率后 |
| --- | --- | --- |
| Marble `mid_unbridged` | 42 | **36** |
| Marble `both` | 228 | **233** |
| Marble `covered_no_kb` | 125 | **126** |
| 其中 `borrowed` | 0 | **6** |
| 课标 `both` / `kb_only` / `kb_unmatched` | 163 / 39 / 18 | **165 / 38 / 17** |
| 概念总条数 | 692 | **698**（math 416 / en 154 / chn 128） |

剩 36 条构成：数据与统计 11、代数 5、几何 5、比与比例 5、概率 3、乘除 2、分数小数百分数 2、加减 1、数的表示与位值 1、测量 1。

## 六、主题列：归到「可能性」，不新开一列

`scripts/unit_theme.py` 的 `THEME_ORDER` 是从小学单元反推的，并有一条断言兜底。给补充册写「统计与概率」会立刻触发 `AssertionError: 主题顺序漏了`——这正是断言存在的意义。

处理：归到小学已有的 **「可能性」**（人教五上第 4 单元就是概率的第一段），初中概率挂同一条链，天然构成"五上可能性 → 九年级概率"的螺旋进阶。不新开列，也不偷偷插下标。

## 七、复现

```powershell
python scripts\extract_math_supp.py math-g9b-hn
python scripts\build_math_knowledge.py math-g9b-hn
python scripts\build_concepts.py
python scripts\build_marble_curriculum_map.py
python scripts\build_all.py
```

抽取读数：`math-g9b-hn 偏移+6 · 章 1 · 节 3 · 例 4 · 练习 9 · 正文 12588 字`。
