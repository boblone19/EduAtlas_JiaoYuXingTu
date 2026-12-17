# 抽取质检报告 · chn-g1a

> 由 `scripts/validate_lessons.py` 生成，请勿手改。

- 课目：**49** 条（pinyin 17、reading 13、literacy 11、orientation 4、appendix 4）
- 印刷页覆盖：第 2–110 页
- 页码空洞：无
- 结构问题：0 项
- 正文拼音覆盖率：**98.1%**（汉字 2891 个）
- 会认字条拼音覆盖率：**85.6%**（汉字 727 个）
- 会认字（去重）：**280** 个 · 会写字（去重）：**100** 个
- 生字来源：table/table 17、table/blocks 13、garden/garden 8、blocks/blocks 3
- 抽取告警：1 条

## 块类型分布

| 类型 | 数量 |
| --- | ---: |
| body | 405 |
| vocab | 137 |
| pinyin_letter | 123 |
| prompt | 97 |
| note | 79 |
| byline | 62 |
| write_char | 47 |
| title | 35 |
| pinyin_title | 13 |
| display | 4 |

## 拼音覆盖率最低的 8 课

| 课目 | 课次 | 覆盖率 | 字数 |
| --- | --- | ---: | ---: |
| `chn-g1a-u10-a2` | 写字表 | 75% | 126 |
| `chn-g1a-u9-l3` | 雨点儿 | 95% | 105 |
| `chn-g1a-u10-a1` | 识字表 | 96% | 247 |
| `chn-g1a-u6-l1` | 秋天 | 96% | 54 |
| `chn-g1a-u8-r1` | 语文园地七 | 99% | 304 |
| `chn-g1a-u3-r1` | 语文园地二 | 100% | 282 |
| `chn-g1a-u3-l4` | d t n l | 100% | 28 |
| `chn-g1a-u4-l1` | g h | 100% | 56 |

## 既无会认字也无会写字的课目

- chn-g1a-u2-b1（快乐读书吧读书真快乐）

## 抽取告警

- `chn-g1a-u4-l5`：标题以正文为准：目录「yw」/ 正文「y」
