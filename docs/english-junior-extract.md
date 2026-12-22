# 初中英语（人教 2024 新版，七上–九上，**没有九年级下册**）抽取说明

## 为什么和小学英语不是同一件事

小学英语（`extract_english.py` / `extract_english2.py`，湘少版）抽的是「单元 → 栏目名 → 句子 / 词表」，
单元的栏目是 `Look, Listen and Say`、`Let's Act` 这种。初中这套的版面是新的：

- 单元扉页三块：`BIG Question`（14pt 两行）、`In this unit, you will`（3–5 条编号目标）、`Look and share`（3 个看图问题）；
- 课文分 **Section A / B**，B 页是一个 42.5pt 的竖排字母「B」；
- 七上开头有三个 **Starter Unit**（过渡单元），没有扉页三块，只有 Section A 页顶一个 20pt 的大问题；
- 书末词表带音标 + 词性 + 中文，四册以上词条**全部**带中文（小学五下、六下没有）。

所以 `extract_en_junior.py` 抽的是「册 → 单元（含扉页三块）→ Section → 句子 / 词条」，
**输出 schema 与小学英语完全一致**（`meta.json` / `units.json` / `units/<uid>.json`），册页构建器可以复用。

## 六处版面事实（都是踩过的坑）

1. **单元号靠字号认**：≥45pt 的大数字就是单元号（正式单元 71pt、Starter 50pt）。
   `STARTER UNIT`（13.9pt DIN-Bold）与 `UNIT`（18pt DIN-BoldAlternate）是两块不同标签，
   `kind` 用**文本**里有没有 `STARTER` 判，不能看字体名。
2. **单元名会折行**：38–48pt 连续拼接（`My Favourite` + `Subject`）。窗口取 40–46pt 会漏掉 46.2pt 的 `Hello!`。
3. **Section B 起点**是单元内第一个印着 40–45pt 字母 `B` 的页；找不到就整单元算一组。
4. **词表区间**：起点是「`Vocabulary` + 一页 ≥20 条 `p.N`」的页 —— 目录页也印 `Vocabulary` 和一串 `p.N`，
   但只有十来条。终点是 `Irregular Verbs` 或 `Vocabulary A–Z` 页。
5. **八下 / 九上的词表是 A–Z 排序、没有单元小标题**，每条结尾只有 `p.页码`。
   所以解析统一「先抽全部词条，再由调用方按页码归单元」，七上–八上（按单元分块）也用同一条路径。
6. **附录边界**从「最后一个单元扉页之后」往后搜 `Reading Plus` / `Listening Scripts`，
   不能从第 0 页找（目录页也印这两个词）。印刷页偏移 = PDF 页 − 8。

## 句子口径（页级语料，不是手工校对课文库）

`page_sentences()` 逐页扫文本层，然后逐条过 `is_sentence()`。排掉的：

- 题干祈使句（首词在 `INSTR_VERBS`：listen / read / look / tick / match / … / notice / pronounce）；
- 含 `/` 的（选项、年龄区间、音标）；含 `…`、`___` 的句型框；
- 邮箱与邮件头（`@`、`To:/From:/Send:`）；竖排 `S E C T I O N`（连续单字母）；
- 国际音标行；`BLANK_GAP`（`I 13 years old.` 这种缺系动词的填空档案句）；
- 主语开头、七个词以内、一个谓语都没有的（`Her favourite food Mapo tofu.`）；
- 语法填空的括号原形（`It made me (decide) to try skiing.`）；
- 跨栏把表格两列拼成一句（`Conversation` 出现 ≥2 次）；同一短语连着出现两遍；
- 句末悬空冠词 / 介词（`… talking about and show.`）、编号残留（`… at the music festival 1.`）。

**仍然会有残句**：教材的改错题、挖空比较级的练习会整条进库（例：`Ella: Emma always earlier than me.`）。
抽样约 1–2%。这些句子的特点是「书上也这么印」，不是抽取掉词。页面在「课文」页签上写明这一条，
认词 / 填空两种题型只认词条与中文释义，不受影响。

## 词条清洗

- 词头剥掉括注、变体、残留音标：`goose (pl. geese /ɡiːs/)` → `goose`、`centre (= center)` → `centre`、
  `a lot of / lots of` → `a lot of`、`sb / sth / sb’s` 占位符删掉。
- 一个词条印着两个词性时（`alone adj. /əˈləʊn/ adv.`），循环剥离直到词头干净，第一个词性留下。
- 页码行被当成词条（`{'w': '113', 'cn': '仅供个人学习…'}`）整条丢；释义里出现版权页字样也丢。
- 释义里混着的变位注记去掉：`交易；协议 v. (dealt /delt/, dealt) 对付` → `交易；协议 对付`。
- **源文本缺字**（记在 `meta.json` 的 `src_fix`）：`full ame / last ame / first ame` → `name`；
  八上 p26 `ovel` → `novel`。

## 产物

| 学段 | 目录 | 文件 | 说明 |
|---|---|---|---|
| 小学 8 册 | `data/derived/en/en-g3a…en-g6b/` | `units.json` + `units/*.json` | 词条 `{w, zh}` |
| 初中 5 册 | `data/derived/en/en-g7a…en-g9a/` | `units.json` + `units/*.json` | 词条 `{w, ipa, pos, cn, p}`；单元多 `kind / big_question / look / section_pages` |

一个父目录 `en/`，册号带学段（`en-g7a`、`en-g3a` 并排），跟数学、语文一致。

- `data/derived/en/<book>/meta.json` — 源 PDF、页数、偏移、`edition="人教 2024 新版"`、`src_fix`、`stats`
- `data/derived/en/<book>/units.json` — 单元索引（`unit_id / no / kind / name / big_question / pages / n_sentences / n_words`）
- `data/derived/en/<book>/units/<uid>.json` — 单元全文：`objectives[]`、`look[]`、
  `section_pages{a,b}`、`sections[{name,n}]`、`sentences[{t,p}]`、`words[{w,ipa,pos,cn,p}]`
- `output/web/en/<book>/index.html` — 册页（`build_en_web.py`，模板 `web/templates/en.html`）
- `output/web/en/index.html` — 13 册册架（小学段 `#pri` / 初中段 `#jhs`），由 `build_en_web.py` 生成

**uid 规则**：过渡单元 `en-g7a-s1…s3`，正式单元 `en-g7a-u1…u7`。册页按 `kind === 'starter'` 显示 `Starter N`。

## 用法

```
python scripts\extract_en_junior.py                # 五册
python scripts\extract_en_junior.py en-g8a         # 单册
python scripts\build_en_web.py                     # 13 册册页 + 册架（小学 8 + 初中 5）
python scripts\build_en_web.py --prep              # 只重建册架和 1–2 年级家长指南
```

## 五册实测

| 册 | 单元 | 其中过渡 | 句 | 词 |
|---|---|---|---|---|
| 七上 | 10 | Starter 1–3 | 749 | 323 |
| 七下 | 8 | 0 | 916 | 457 |
| 八上 | 8 | 0 | 1027 | 544 |
| 八下 | 8 | 0 | 1251 | 571 |
| 九上 | 8 | 0 | 1097 | 470 |
| 合计 | 42 | 3 | 5040 | 2365 |

- 每单元 3–5 条目标、1 个大问题 + 3 个 Look and share 问题（七下 U2 教材本身只有 3 条目标）。
- 词条 100% 带中文释义，`words_orphan = 0`（没有哪条词落不进任何单元）。
- **没有九年级下册**：人教 2024 新版这套只到九上，首页和书架都按 5 册写，`en-g9b` 不存在。

## 不做的两件事（都是刻意）

- **不写 `unit_goals`**：目标是教材扉页原文（英文），页面上照抄，不另写中文「这一单元要会」。
- **不并进 enmap（英语话题地图）**：那张图横轴是小学 10 册的话题切分，初中单元没有「话题」这一层字段，
  硬塞进去会把 55 条话题改成 100+ 条、把 8 册纵轴拉成 13 册，纵轴就不再是同一个尺子。要做另开一张。
