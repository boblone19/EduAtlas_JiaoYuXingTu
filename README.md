# 项目主页

小学生课本学习工具：把语文 / 数学 / 英语教材变成结构化的知识单元，再生成互动游戏、脑图总结与知识扩展。

- 项目说明（范围、架构、数据契约）：[`docs/SPEC.md`](docs/SPEC.md)
- 决策记录：[`docs/DECISIONS.md`](docs/DECISIONS.md)
- 素材体检报告：[`docs/inventory.md`](docs/inventory.md)
- 素材清单：`data/manifest.csv`

## 现在就能用

直接双击 **`output/web/chn-g1a/index.html`**：语文一年级上册 49 课，每课三个页签——

- **玩一玩**：认字辨调，四个选项是同音节的四个声调，8 题一轮
- **想一想**：一课一张脑图（目标 / 课文 / 会认字 / 会写字 / 拼音 / 我能做到 / 小知识），点节点看详情
- **学一学**：单元目标 + 本课知识点 + 课文练习原文 + 扩展卡

不需要联网、不需要装东西、不需要起服务器。

## 目录

```
raw_material/   原始教材 PDF（只读，不进版本库）
docs/           项目说明、决策记录、质检报告
data/           manifest.csv、derived/ 结构化产物与知识点、knowledge/ 知识规则与扩展卡、cache/ 缓存
scripts/        处理脚本
web/src/        活动层模板（HTML/CSS/JS，不含数据）
assets/         从教材裁出的媒体资源
output/         review/ Markdown 校对稿、web/ 可直接打开的学习页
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
python scripts/build_web.py chn-g1a          # 打包成两个自包含 HTML
```

## 当前阶段

M0 骨架、M1 单册内容层、M2 三形态打样、**M3 语文 12 册内容层**均已完成。

- `chn-g1a`：45 课目（附录三表已排除）、**545 个知识点**；
  会认字去重 **280**、会写字去重 **100**——与书上印的「共280个生字」「共100个字」完全对上；
  印刷页 2–110 全覆盖，3 节课有知识扩展卡。
- 语文 12 册：**页码空洞 0、结构问题 0**，告警共 3 条（全是目录/正文标题不一致），
  数字见 `docs/qc-chn-summary.md`。低年级拼音覆盖率高、六年级接近 0 都符合教材实际（只有一年级全文注音、六上没有识字表）。

下一步：把 12 册都接上知识点层与网页，或先做数学/英语的跨科验证。
