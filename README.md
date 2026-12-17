# 项目主页

小学生课本学习工具：把语文 / 数学 / 英语教材变成结构化的知识单元，再生成互动游戏、脑图总结与知识扩展。

- 项目说明（范围、架构、数据契约）：[`docs/SPEC.md`](docs/SPEC.md)
- 决策记录：[`docs/DECISIONS.md`](docs/DECISIONS.md)
- 素材体检报告：[`docs/inventory.md`](docs/inventory.md)
- 素材清单：`data/manifest.csv`

## 现在就能用

直接双击 **`output/web/index.html`**：先是「选科目」（语文 / 数学 / 搜一搜），点语文进 12 册书架，再点一册就是那一册的课目总览。
（也可以直接双击某一册，例如 `output/web/chn/chn-g1a/index.html`。）

**搜一搜**（`output/web/search.html`）：一个输入框搜 24 册的生字、词语、课题、单元名、例题题干、单元目标，
结果按语文 / 数学分组、带教材页码，点一条直接进那一课或那个单元。不用一册册点开翻了。

每一课三个页签：

- **玩一玩**：认字辨调，四个选项是同音节的四个声调，8 题一轮
- **想一想**：一课一张脑图（单元目标 / 课文 / 会认字 / 会写字 / 拼音 / 我能做到 / 小知识），点节点看详情
- **学一学**：单元目标 + 本课知识点 + 课文练习原文 + 扩展卡

答错的题会进**错题本**：页顶显示「错题 N 道」，点开能看清单（正确答案、自己选过什么、教材页码、错了几次），
可以「重练这 N 道」，家长也可以按册清空。数据存在本机浏览器里，不上传、不联网。
**门户页（`output/web/index.html`）也有一个总账**：右上「错题本 N 道」点开就是全部册次的清单，
每条带「语文 · 二年级上册」这样的册标签和「去看看」深链，能混着重练 8 道、也能一键清空。

不需要联网、不需要装东西、不需要起服务器。

## 目录

```
raw_material/    原始教材 PDF（只读，不进版本库）
docs/            项目说明、决策记录、质检报告
data/            manifest.csv、derived/ 结构化产物与知识点、knowledge/ 知识规则与扩展卡、cache/ 缓存
scripts/         处理脚本
web/templates/   活动层模板（HTML/CSS/JS，不含数据）
assets/          从教材裁出的媒体资源
output/          review/ Markdown 校对稿、web/ 可直接打开的学习页
```

## 起步

```bash
pip install -r requirements.txt
python scripts/normalize_names.py --apply   # 统一原始教材文件名（可先不加 --apply 预演）
python scripts/build_manifest.py            # 扫描素材，生成清单与体检报告
python scripts/build_pinyin_map.py          # 推导拼音声调字母映射表（约 4 分钟）
python scripts/extract_chinese.py chn-g1a    # 抽取一册语文：课级 JSON + Markdown 校对稿
python scripts/extract_chinese.py --all      # 语文 12 册全量重跑
python scripts/validate_lessons.py chn-g1a   # 质检：页码覆盖、拼音覆盖率、告警
python scripts/validate_lessons.py --all     # 12 册汇总 → docs/qc-chn-summary.md
python scripts/build_knowledge.py chn-g1a    # 知识点层：生字以书末三表为准、挂教材单元目标
python scripts/gen_unit_goals.py --all       # 其余 11 册的单元目标（按教材目录自动生成）
python scripts/gen_extra_cards.py --all      # 知识扩展卡：按本册字表聚类出「同音字」卡
python scripts/build_web.py chn-g1a          # 打包成两个自包含 HTML
python scripts/build_shelf.py                # 生成语文书架 output/web/chn/index.html + 科目门户 output/web/index.html
python scripts/build_search.py               # 生成跨册检索页 output/web/search.html（24 册一份索引）
```

> 顺序：改模板或数据后 **先跑各册 build_web / build_math_web，最后跑 build_shelf 和 build_search**——
> 后两个要汇总各册数字，早跑会写进旧数字。

数学（内容层已通，知识点层一上打通）：

```bash
python scripts/extract_math.py --all         # 12 册数学：单元 / 课时 / 例题 / 练习 / 单元原文
python scripts/qc_math.py                    # 数学质检：页区间、正文密度、例题断号
python scripts/gen_math_outline.py           # 导出目录总表 docs/math-units.md
python scripts/build_math_knowledge.py --all # 知识点层：挂 12 册 unit_goals.json 里的 225 条单元目标
python scripts/extract_math_drills.py        # 口算题池：教材里印全的算式 + 程序核对的答案
python scripts/build_math_web.py --all       # 数学网页：output/web/math/（12 册书架 + 单册单元导航）
python scripts/vendor_boxnet.py             # 抽「长方体展开图」器材到 web/vendor/（只在改器材时跑）
python scripts/vendor_spinner.py            # 抽「转盘」器材到 web/vendor/（只在改器材时跑）
```

## 当前阶段

M0 骨架、M1 单册内容层、M2 三形态打样、M3 语文 12 册内容层、**M4 知识点层与网页全部铺开**均已完成。

- **12 册合计 517 课目 / 7238 知识点 / 324 张扩展卡（覆盖 313 课）**，入口 `output/web/index.html`（选科目）→ `output/web/chn/index.html`（语文书架），每册的两个 HTML 都能直接双击打开。
- `chn-g1a`：45 课目（附录三表已排除）、545 个知识点；会认字去重 **280**、会写字去重 **100**，
  与书上印的「共280个生字」「共100个字」完全对上；印刷页 2–110 全覆盖，3 节课有手写示范卡。
- 语文 12 册：**页码空洞 0、结构问题 0**，告警共 3 条（全是目录/正文标题不一致），
  数字见 `docs/qc-chn-summary.md`。低年级拼音覆盖率高、六年级接近 0 都符合教材实际（只有一年级全文注音、六上没有识字表）。
- 单元目标：`chn-g1a` 手写对齐教参，其余 11 册按教材目录结构自动生成（见 D-023），只写能从版面证实的事实。
- 略读课文：目录印 `*` 的册次直接用目录；五下/六上/六下目录不印，用正文首页课题旁的 `*` 补判（D-024），共补出 19 课。
- 知识扩展卡：先做「本册同音字」这一类——同音节不同字聚成一张卡，标出每个字出现在哪一课（D-025）；
  一上原有的 3 节手写卡（拼音小史 / 汉字字源 / 节气）保留不变。

## 数学（12 册全打通）

- **12 册 / 102 单元 / 424 例题 / 67 课时 / 225 条单元目标 / 452 道口算题**，可核对的目录总表在 `docs/math-units.md`。
- 网页入口 **`output/web/index.html`（选科目）→ `output/web/math/index.html`**。每册一页：左栏单元，右栏可切
  **「想一想」**（单元脑图：单元 → 课时 → 例题 → 练习板块）、**「细目」**（四块平铺，带页码）、**「算一算」**（8 题一轮的口算）。
- **五下「长方体和正方体」多一个「摆一摆」**：一个能点的长方体，点一条棱就剪开（12 条里要剪 7 条），剪对了才展得平，
  展开后逐个面报面积、加起来 94 平方单位。器材只抽了 `boxNet` 一件（11.4 KB），只注入这一册（D-036）。
- **同一单元下面还有「11 种展开图」**：教材 p43 练习十第 2 题问「正方体能展开成多少种不同的形状」，
  书里不给答案。这里把 792 种剪法全算一遍，去重后排出 11 张形状图（一四一 6 种、二三一 3 种、三三 1 种、阶梯 1 种），
  并写明「怎么数出来的」——11 是数学结论，不是教材答案（D-040）。
- **五上「可能性」多一个「转一转」**：转盘转起来，指针停在哪就记一笔，转 30 次后看「次数比例是不是靠近盘面上的份数比例」。
  两个盘面：7 等份红占 3（不公平）、4 等份各 1（公平）。器材只抽了 `spinner` 一件（4.1 KB），只注入这一册（D-037）。
- **五上「图形的运动」多一个「旋转」**：我方格纸上一把三角尺，拖滑块或点「转 90°」，看每个顶点转到哪个坐标；
  读数卡专门写「每个点到 O 的距离不变」，这是孩子自己检查转对没转对的办法。这件是自写的 200 行，没抽技能（D-039）。
- 单元分三类：编号单元、无序号综合实践（曹冲称象的故事 / 数字编码 / 欢乐购物街……）、复习（复习与关联 / 总复习），见 D-027。
- 例题靠版面上那圈「徽章」图形识别（一~二年级 27px 空心圆、五~六年级 37px 实心圆），不再用字号硬卡（D-026）。
- 知识点就用教材自己的编排（课时 / 例题 / 练习板块），不另造知识点名，见 D-028。
- 单元目标 12 册 225 条（一上 16 条是样张），每条带 `from` 写明依据哪个课时标题或哪道例题（D-032）。
- 口算题只收教材里三段印全的算式，**答案由程序算并核对，不冒充教材答案**；原题不足 8 道时按同类型加练补齐，
  加练题明确标注（D-032）。分数、百分数单元的算式是竖排分号结构，抽不成文本，这些单元暂不出题。
- 质检 `scripts/qc_math.py`：页区间首尾相接、正文密度离群、例题断号，当前只剩 2 条版面事实类提示
  （一上「数学游戏」每页 43 字、四下「图形的运动（二）」每页 102 字，都是图多字少的版面）。
- 下一步：分数/百分数单元的口算要不要引入 OCR；语文/数学都还没接课标编号 `curriculum`。

## 跨册检索、错题本、教材页码（M4.6）

- **搜一搜**：`output/web/search.html`，构建时把 517 课 + 102 单元压成约 100 KB 索引内联进页面（页面 184 KB），
  纯子串 + 字段权重匹配，结果分组、带页码、可直达；支持 `?q=分数` 这种深链（D-033）。
- **错题本**：两科共用一个模块 `web/templates/wrongbook.js`，存 `localStorage`（键 `es.wrong.v1`）。
  实测 `file://` 下可写且跨文件共享，所以「这本书错的题，别本书也看得到」不需要服务器。
  同题反复错只累加次数，300 条封顶，可按册清空（D-034）。
- **数学单元页脚**：每个单元末尾标「对应教材：第 X–Y 页」，只给可核对的印刷页码，不编造教参内容（D-035）。
- **跨册错题总账**：门户页 `output/web/index.html` 注入同一个 `wrongbook.js`，页顶「错题本 N 道」→
  全部册次清单（册标签 + 页码 + 错几次 + 「去看看」深链），可混着重练 8 道、可一键清空。
  门户没有题库，跨册重练的干扰项按答案形状现造（数字 ±1/±10、拼音换声调），不复制 45 万字题库（D-038）。
