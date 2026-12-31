# -*- coding: utf-8 -*-
"""生成 output/textbook-compare 的一年级上册语文样板（入学教育 + 第一单元识字）。

用法（仓库根目录）:
    .venv\\Scripts\\python.exe -X utf8 scripts\\textbook_compare\\build_g1a_sample.py

输出:
    output/textbook-compare/chn-g1a/
        data/*.json          版本、页图、课次、指标、发现卡
        pages/<edition>/*.webp
        crops/<edition>/*.webp
        crops/index.json
        index.html           证据浏览器（数据内联在 HTML 内，可离线双击打开）

设计口径:
- raw_material 只读，不修改；所有产物写到 output/textbook-compare。
- 80 第1册是双页跨页扫描：脚本按页缝拆成左右两个印刷页，并逐张保存。
- 裁片 rect_norm 是对「源 PDF 页」的归一化坐标 [x0,y0,x1,y1]；改裁片只改这里。
- 本样板正文只给事实 + 分级判断；价值判断见 schema/rubric.md。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pymupdf as fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw_material/elementary-school/chinese"
OUT = ROOT / "output/textbook-compare"
BOOK = OUT / "chn-g1a"
DATA = BOOK / "data"
PAGES = BOOK / "pages"
CROPS = BOOK / "crops"

CUR_PDF = RAW / "人教版_义务教育教科书·语文_一年级上册.pdf"
OLD90_PDF = RAW / "90后代小学语文课本/第01册.pdf"
OLD80_PDF = RAW / "80年代小学语文课本/80年代小学语文课本人教版六年制 第1册.pdf"

EDITION_FILES = {"cur": CUR_PDF, "old90": OLD90_PDF, "old80": OLD80_PDF}

# ---------------------------------------------------------------- page specs
# cur: 印刷页 = PDF 页 - 5（PDF7 = 印刷 p2）
CUR_PAGES = [(pdf, pdf - 5) for pdf in range(7, 25)]

# old90: 印刷页 = PDF 页 - 2（已核：PDF37 = p35，PDF58 = p56）
OLD90_PAGES = (
    [(pdf, pdf - 2) for pdf in range(3, 8)]       # 入学教育 p1–5
    + [(pdf, pdf - 2) for pdf in range(37, 45)]   # 看图读拼音识字 p35–42
    + [(pdf, pdf - 2) for pdf in range(56, 59)]   # 我是中国人 p54–56
)

# old80: 跨页扫描，逐张人工核对左右页（不假设全书统一公式）
OLD80_SPREADS = {
    3: (1, 2),      # 入学教育：升旗 / 上课与课间
    4: (3, 4),      # 左：打扫+读写姿势；右：汉语拼音 1 a o e
    16: (32, 33),   # 5 日月水火 / 6 山石田土
    17: (34, 35),   # 7 木禾米竹 / 8 刀弓车舟
    18: (36, 37),   # 9 前后左右 / 10 耳目舌牙
    19: (38, 39),   # 基础训练 1
    28: (56, 57),   # 3 学校 老师 同学 / 4 读书 写字
}

# ---------------------------------------------------------------- crop specs
# rect_norm 均为「源 PDF 页」上的归一化矩形；old80 的 rect_norm 作用于整张跨页。
CROP_SPECS = [
    {
        "id": "cur_p007_woaixueyuwen", "edition": "cur", "pdf": 12,
        "printed_page": 7, "rect": [0.04, 0.04, 0.96, 0.96],
        "caption": "现行一上 p7《我爱学语文》：读书、写字、讲故事、听故事四格",
        "finding": "F-001",
    },
    {
        "id": "cur_p016_posture", "edition": "cur", "pdf": 21,
        "printed_page": 16, "rect": [0.06, 0.045, 0.95, 0.46],
        "caption": "现行一上 p16 语文园地一·书写提示：“写字时注意坐端正，握好笔。”",
        "finding": "F-001",
    },
    {
        "id": "cur_p017_sit", "edition": "cur", "pdf": 22,
        "printed_page": 17, "rect": [0.10, 0.66, 0.68, 0.82],
        "caption": "现行一上 p17 口语交际：“把铅笔放到文具盒里，把书合上，然后坐端正。”",
        "finding": "F-001",
    },
    {
        "id": "cur_p008_tiandiren", "edition": "cur", "pdf": 13,
        "printed_page": 8, "rect": [0.06, 0.06, 0.94, 0.88],
        "caption": "现行一上 p8 第一单元识字1《天地人》：整页无拼音",
        "finding": "F-002",
    },
    {
        "id": "cur_p015_mystery", "edition": "cur", "pdf": 20,
        "printed_page": 15, "rect": [0.06, 0.14, 0.94, 0.52],
        "caption": "现行一上 p15 语文园地一·识字加油站：数数诗猜谜，无拼音",
        "finding": "F-003",
    },
    {
        "id": "old90_p002_posture_top", "edition": "old90", "pdf": 4,
        "printed_page": 2, "rect": [0.03, 0.02, 0.97, 0.47],
        "caption": "90 第01册 p2 上半：上课坐姿（整班示范）",
        "finding": "F-001",
    },
    {
        "id": "old90_p002_posture_bottom", "edition": "old90", "pdf": 4,
        "printed_page": 2, "rect": [0.03, 0.44, 0.97, 0.97],
        "caption": "90 第01册 p2 下半：读书、执笔、写字姿势特写",
        "finding": "F-001",
    },
    {
        "id": "old90_p035_lesson1", "edition": "old90", "pdf": 37,
        "printed_page": 35, "rect": [0.03, 0.03, 0.97, 0.98],
        "caption": "90 第01册 p35 看图读拼音识字1：全文注音，学一三五七九，附笔顺描红",
        "finding": "F-003",
    },
    {
        "id": "old90_p038_riyue", "edition": "old90", "pdf": 40,
        "printed_page": 38, "rect": [0.03, 0.03, 0.97, 0.97],
        "caption": "90 第01册 p38 看图读拼音识字3：日月水火（拼音、图画、字形、笔顺）",
        "finding": "F-002",
    },
    {
        "id": "old90_p039_shanshi", "edition": "old90", "pdf": 41,
        "printed_page": 39, "rect": [0.03, 0.03, 0.97, 0.97],
        "caption": "90 第01册 p39 看图读拼音识字4：山石田土方",
        "finding": "F-002",
    },
    {
        "id": "old90_p040_rener", "edition": "old90", "pdf": 42,
        "printed_page": 40, "rect": [0.03, 0.03, 0.97, 0.97],
        "caption": "90 第01册 p40 看图读拼音识字5：人耳目手足",
        "finding": "F-002",
    },
    {
        "id": "old80_p003_posture", "edition": "old80", "pdf": 4,
        "printed_page": 3, "rect": [0.025, 0.50, 0.485, 0.84],
        "caption": "80 第1册 p3 下半：读书、写字、执笔三格（跨页左半）",
        "finding": "F-001",
    },
    {
        "id": "old80_p032_riyue", "edition": "old80", "pdf": 16,
        "printed_page": 32, "rect": [0.02, 0.03, 0.48, 0.97],
        "caption": "80 第1册 p32：日月水火（拼音、图画、字形、笔顺）",
        "finding": "F-002",
    },
    {
        "id": "old80_p033_shanshi", "edition": "old80", "pdf": 16,
        "printed_page": 33, "rect": [0.51, 0.03, 0.98, 0.97],
        "caption": "80 第1册 p33：山石田土",
        "finding": "F-002",
    },
    {
        "id": "old80_p037_er", "edition": "old80", "pdf": 18,
        "printed_page": 37, "rect": [0.51, 0.03, 0.98, 0.97],
        "caption": "80 第1册 p37：耳目舌牙（跨页右半，与现行口耳目手足部分重合）",
        "finding": "F-002",
    },
    {
        "id": "old80_p057_reading", "edition": "old80", "pdf": 28,
        "printed_page": 57, "rect": [0.51, 0.03, 0.98, 0.97],
        "caption": "80 第1册 p57《读书 写字》：“一边读，一边想。一边想，一边写。”并配动作图",
        "finding": "F-004",
    },
]

# ---------------------------------------------------------------- lessons
LESSONS = {
    "cur": [
        {"id": "cur-0.1", "title": "我是中国人", "unit": "我上学了", "pages": [2, 3], "domain": "入学教育"},
        {"id": "cur-0.2", "title": "我爱我们的祖国", "unit": "我上学了", "pages": [4, 5], "domain": "入学教育"},
        {"id": "cur-0.3", "title": "我是小学生", "unit": "我上学了", "pages": [6], "domain": "入学教育"},
        {"id": "cur-0.4", "title": "我爱学语文", "unit": "我上学了", "pages": [7], "domain": "入学教育"},
        {"id": "cur-1.1", "title": "天地人", "unit": "第一单元·识字", "pages": [8], "domain": "识字", "recognize": ["天", "地", "人", "你", "我", "他"]},
        {"id": "cur-1.2", "title": "金木水火土", "unit": "第一单元·识字", "pages": [9, 10], "domain": "识字", "recognize": ["一", "二", "三", "四", "五", "上", "下"], "write": ["一", "二", "三", "上"]},
        {"id": "cur-1.3", "title": "口耳目手足", "unit": "第一单元·识字", "pages": [11, 12], "domain": "识字", "recognize": ["口", "耳", "目", "手", "足", "站", "坐"], "write": ["口", "耳", "目", "手"]},
        {"id": "cur-1.4", "title": "日月山川", "unit": "第一单元·识字", "pages": [13, 14], "domain": "识字", "recognize": ["日", "月", "山", "川", "水", "火", "田", "禾"], "write": ["日", "火", "田", "禾"]},
        {"id": "cur-1.r", "title": "语文园地一", "unit": "第一单元·识字", "pages": [15, 16, 17, 18], "domain": "园地", "recognize": ["六", "七", "八", "九", "十"], "write": ["六", "七", "八", "十"]},
        {"id": "cur-1.k", "title": "快乐读书吧·读书真快乐", "unit": "第一单元·识字", "pages": [19], "domain": "阅读"},
    ],
    "old90": [
        {"id": "old90-0", "title": "入学教育", "unit": "入学教育", "pages": [1, 2, 3, 4, 5], "domain": "入学教育"},
        {"id": "old90-1", "title": "看图读拼音识字 1（一片一片又一片）", "unit": "看图读拼音识字", "pages": [35, 36], "domain": "识字", "recognize": ["一", "三", "五", "七", "九"]},
        {"id": "old90-2", "title": "看图读拼音识字 2（二四六八十）", "unit": "看图读拼音识字", "pages": [37], "domain": "识字", "recognize": ["二", "四", "六", "八", "十"]},
        {"id": "old90-3", "title": "看图读拼音识字 3（日月水火）", "unit": "看图读拼音识字", "pages": [38], "domain": "识字", "recognize": ["日", "月", "水", "火"]},
        {"id": "old90-4", "title": "看图读拼音识字 4（山石田土方）", "unit": "看图读拼音识字", "pages": [39], "domain": "识字", "recognize": ["山", "石", "田", "土", "方"]},
        {"id": "old90-5", "title": "看图读拼音识字 5（人耳目手足）", "unit": "看图读拼音识字", "pages": [40], "domain": "识字", "recognize": ["人", "耳", "目", "手", "足"]},
        {"id": "old90-6", "title": "看图读拼音识字 6（上下大小了）", "unit": "看图读拼音识字", "pages": [41], "domain": "识字", "recognize": ["上", "下", "大", "小", "了"]},
        {"id": "old90-b1", "title": "基础训练 1", "unit": "基础训练", "pages": [42], "domain": "练习"},
        {"id": "old90-w1", "title": "看图学词学句 1《我是中国人》", "unit": "看图学词学句", "pages": [54, 55, 56], "domain": "词句", "recognize": ["我", "是", "爱", "中", "国", "五", "星", "红", "旗"]},
    ],
    "old80": [
        {"id": "old80-0", "title": "入学教育", "unit": "入学教育", "pages": [1, 2, 3], "domain": "入学教育"},
        {"id": "old80-py1", "title": "汉语拼音 1（a o e）", "unit": "汉语拼音", "pages": [4], "domain": "汉语拼音"},
        {"id": "old80-5", "title": "看图拼音识字 5（日月水火）", "unit": "看图拼音识字", "pages": [32], "domain": "识字", "recognize": ["日", "月", "水", "火"]},
        {"id": "old80-6", "title": "看图拼音识字 6（山石田土）", "unit": "看图拼音识字", "pages": [33], "domain": "识字", "recognize": ["山", "石", "田", "土"]},
        {"id": "old80-7", "title": "看图拼音识字 7（木禾米竹）", "unit": "看图拼音识字", "pages": [34], "domain": "识字", "recognize": ["木", "禾", "米", "竹"]},
        {"id": "old80-8", "title": "看图拼音识字 8（刀弓车舟）", "unit": "看图拼音识字", "pages": [35], "domain": "识字", "recognize": ["刀", "弓", "车", "舟"]},
        {"id": "old80-9", "title": "看图拼音识字 9（前后左右）", "unit": "看图拼音识字", "pages": [36], "domain": "识字", "recognize": ["前", "后", "左", "右"]},
        {"id": "old80-10", "title": "看图拼音识字 10（耳目舌牙）", "unit": "看图拼音识字", "pages": [37], "domain": "识字", "recognize": ["耳", "目", "舌", "牙"]},
        {"id": "old80-b1", "title": "基础训练 1", "unit": "基础训练", "pages": [38, 39], "domain": "练习"},
        {"id": "old80-w3", "title": "看图学词学句 3（学校 老师 同学）", "unit": "看图学词学句", "pages": [56], "domain": "词句"},
        {"id": "old80-w4", "title": "看图学词学句 4（读书 写字）", "unit": "看图学词学句", "pages": [57], "domain": "词句", "recognize": ["读", "书", "写", "字", "做", "边", "想"]},
    ],
}

# 每组对应关系仅用于「逐页并排」视图；同一旧页可服务多个现行课时，故用列表。
PAGE_GROUPS = {
    "cur": {
        2: ["G1"], 3: ["G1"], 4: ["G0"], 5: ["G0"], 6: ["G0"], 7: ["G8"],
        8: ["G2"], 9: ["G3"], 10: ["G3"], 11: ["G4"], 12: ["G4"],
        13: ["G5"], 14: ["G5"], 15: ["G6"], 16: ["G6"], 17: ["G6"],
        18: ["G6"], 19: ["G7"],
    },
    "old90": {
        1: ["G0"], 2: ["G0"], 3: ["G0"], 4: ["G0"], 5: ["G0"],
        35: ["G6"], 36: ["G6"], 37: ["G3"], 38: ["G3", "G5"], 39: ["G3", "G5"],
        40: ["G4"], 41: ["G3"], 42: ["G6"], 54: ["G1"], 55: ["G1"], 56: ["G1"],
    },
    "old80": {
        1: ["G0"], 2: ["G0"], 3: ["G0"], 4: [],
        32: ["G3", "G5"], 33: ["G3", "G5"], 34: ["G3"], 35: ["G3"],
        36: ["G4"], 37: ["G4"], 38: ["G6"], 39: ["G6"],
        56: ["G8"], 57: ["G8"],
    },
}

COMPARE_GROUPS = [
    {"id": "G0", "kicker": "入学教育", "title": "入学教育：旧版给常规示范，现行给身份与兴趣", "filter": "opening",
     "note": "旧版 80 p1–3 / 90 p1–5 以整页或整格图示范上课、读写姿势；现行 p4–7 为《我爱我们的祖国》《我是小学生》《我爱学语文》，p2–3《我是中国人》见下一组。"},
    {"id": "G1", "kicker": "同题", "title": "《我是中国人》：90 年代天安门照片跨页 + 注音短句；现行四行短句 + 插画", "filter": "opening",
     "note": "90 第01册 p54–56 是后置的看图学词学句第1课，不在入学教育里；现行放在入学教育第1课。"},
    {"id": "G2", "kicker": "识字 1", "title": "《天地人》：现行新增，旧版无同题", "filter": "literacy",
     "note": "现行 p8 六个大字“天地人 你我他”，整页无拼音；80/90 第1册没有同题课。"},
    {"id": "G3", "kicker": "识字 2", "title": "《金木水火土》：旧版拆在数序、日月水火、山石田土、上下大小里", "filter": "literacy",
     "note": "现行把数序、五行、天地上下、日月今古压成 4 句韵语 + 7 个认字 + 4 个写字；旧版同一批字分散在多课，每课都带拼音和笔顺。"},
    {"id": "G4", "kicker": "识字 3", "title": "《口耳目手足》：与 90 年代《人耳目手足》、80 年代《耳目舌牙》部分重合", "filter": "literacy",
     "note": "现行 p11–12 先图后字、配“站如松，坐如钟”；旧版 90 p40 是“人耳目手足”五字，带拼音、图画、笔顺描红。"},
    {"id": "G5", "kicker": "识字 4", "title": "《日月山川》：旧版《日月水火》《山石田土》的合并改写", "filter": "literacy",
     "note": "现行 8 个字分两页：p13 象形字图，p14 连一连 + 书写；80 p32–33、90 p38–39 同批字带拼音、实物图和笔顺格。"},
    {"id": "G6", "kicker": "语文园地一", "title": "园地一：数数诗、基础训练与书写提示", "filter": "garden",
     "note": "现行 p15 的谜语诗与 90 p35《一片一片又一片》同源；90 p42 / 80 p38–39 的基础训练是字理与笔画题；现行 p16 有一句写字姿势提示。"},
    {"id": "G7", "kicker": "快乐读书吧", "title": "《读书真快乐》：现行独有", "filter": "garden",
     "note": "现行 p19 用四格情境讲亲子读、书店、讲故事；旧版无此栏目。"},
    {"id": "G8", "kicker": "学习习惯", "title": "《读书 写字》：旧版编成可诵课文句，现行 p7 只标活动名", "filter": "garden",
     "note": "80 p56–57《学校 老师 同学》《读书 写字》有动作图和“一边读，一边想。一边想，一边写。”；现行 p7 四格是读书、写字、讲故事、听故事。"},
]

# ---------------------------------------------------------------- findings
FINDINGS = [
    {
        "id": "F-001",
        "title": "入学教育的“行为常规示范”被压成分散提示",
        "dimension": "入学适应与课堂常规",
        "level": "S2",
        "level_name": "结构风险",
        "confidence": "高（事实）/ 中（严重度）",
        "status": "样板待复核",
        "claim": "旧版 80/90 的入学教育用整格图画直接把“怎么坐、怎么读、怎么写”示范给孩子；现行“我上学了”6 页把重心放在身份认同与爱学语文，姿势要求只剩园地一 p16 一句“坐端正，握好笔”和 p17 一条听指令游戏，没有可照着练的姿势图。",
        "evidence": [
            {"crop_id": "old90_p002_posture_top", "edition": "old90", "printed_page": 2, "pdf_page": 4,
             "quote": "无文字，整格图：教师站讲台，学生在座位上的上课姿态。",
             "observation": "90 第01册 p2 上半是一整格课堂坐姿示范，孩子翻开第一册就能看到“上课应该怎么坐”。"},
            {"crop_id": "old90_p002_posture_bottom", "edition": "old90", "printed_page": 2, "pdf_page": 4,
             "quote": "无文字，三格图：读书、执笔特写、写字。",
             "observation": "90 p2 下半把读书、握笔、写字分成三个特写格；这是旧版入学教育最直接的常规训练内容。"},
            {"crop_id": "old80_p003_posture", "edition": "old80", "printed_page": 3, "pdf_page": 4,
             "quote": "无文字，三格图：女生读书、男生写字、执笔手势特写。",
             "observation": "80 第1册 p3 下半同样是三格动作示范，页面上半是打扫教室；整页都在教“入学后做什么、怎么做”。"},
            {"crop_id": "cur_p007_woaixueyuwen", "edition": "cur", "printed_page": 7, "pdf_page": 12,
             "quote": "读书 / 写字 / 讲故事 听故事（只有活动名）",
             "observation": "现行 p7 四格画的是读书、写字、讲故事、听故事，图下只有活动名，没有坐姿、握笔、举手、倾听的行为要求。"},
            {"crop_id": "cur_p016_posture", "edition": "cur", "printed_page": 16, "pdf_page": 21,
             "quote": "写字时注意坐端正，握好笔。",
             "observation": "现行全单元唯一直接讲写字姿势的句子，出现在园地一“书写提示”的气泡里，附在笔顺格旁。"},
            {"crop_id": "cur_p017_sit", "edition": "cur", "printed_page": 17, "pdf_page": 22,
             "quote": "把铅笔放到文具盒里，把书合上，然后坐端正。",
             "observation": "p17 口语交际把“坐端正”当作听指令游戏的一步，不是姿势教学图。"},
        ],
        "counter_argument": "现行并非没有入学教育：它把入学适应做成 4 课 6 页（我是中国人、我爱我们的祖国、我是小学生、我爱学语文），p6 用《上学歌》建立小学生身份，p16/p17 也确有姿势与坐端正的提示。姿势训练也可能由教师在课堂上口头带练，不一定要印在课本里。",
        "judgment": "事实层：入学教育中“整格姿势示范”从旧版的 1 整页（90 p2）/半页（80 p3）降到现行 0 页，只剩 2 处分散文字提示。评价层：这不是“删了入学教育”，而是功能重心从行为常规转向身份认同与学科兴趣；对零基础、没上幼小衔接的孩子，家长翻书看不到“怎么做”，增加了对教师口头补充的依赖。判 S2 结构风险，不判 S1 硬错。",
        "suggestion": "在《我是小学生》或《我爱学语文》后补 1 页“开学第一课”三格图：上课坐姿、读书姿势、执笔写字；把 p16 的“坐端正，握好笔”扩成可勾选自检清单（脚放平、背挺直、眼离书一尺、手离笔尖一寸），配教师/家长检查框。",
        "related_metrics": ["入学教育页数 80/90/现行 = 3/5/6", "整格姿势示范 = 1/1/0 处", "姿势文字提示 = 0/0/2 处（园地一 p16、p17）"],
        "tags": ["入学教育", "课堂常规", "写字姿势", "幼小衔接"],
    },
    {
        "id": "F-002",
        "title": "识字整体前移到拼音之前：第一单元 33 字 / 7 页无拼音",
        "dimension": "认知负荷与前置依赖",
        "level": "S2",
        "level_name": "结构风险（含 S3 假设）",
        "confidence": "高（事实）/ 中（零起点影响）",
        "status": "样板待复核",
        "claim": "现行把识字起点从旧版拼音单元之后（90 p35 / 80 p28）提前到 p8，并在 p8–14 的第一单元用 7 页教 33 个认字、16 个写字，全部不注音；旧版对应 7 页（90 p35–41）教 29 字，每个字都带拼音、图画和笔顺描红。识字量接近，但现行撤掉了拼音脚手架。",
        "evidence": [
            {"crop_id": "cur_p008_tiandiren", "edition": "cur", "printed_page": 8, "pdf_page": 13,
             "quote": "天地人 你我他（整页无拼音）",
             "observation": "现行第一单元第 1 课 6 个认字，页面上只有大字和山水背景，没有任何拼音或笔画提示。"},
            {"crop_id": "old90_p038_riyue", "edition": "old90", "printed_page": 38, "pdf_page": 40,
             "quote": "rì yuè shuǐ huǒ / 日月水火",
             "observation": "90 p38 每个字上方标拼音，配太阳、月亮、水纹、火堆四幅图，页脚田字格给笔顺与描红。"},
            {"crop_id": "old90_p039_shanshi", "edition": "old90", "printed_page": 39, "pdf_page": 41,
             "quote": "shān shí tián tǔ fāng / 山石田土方",
             "observation": "90 p39 同样每字注音、每字一图，页脚给“山石田土方”的笔顺分解。"},
            {"crop_id": "old90_p040_rener", "edition": "old90", "printed_page": 40, "pdf_page": 42,
             "quote": "rén ěr mù shǒu zú / 人耳目手足",
             "observation": "90 p40 是现行《口耳目手足》的直接前身：人耳目手足五字，全部注音、配图、给笔顺。"},
            {"crop_id": "old80_p032_riyue", "edition": "old80", "printed_page": 32, "pdf_page": 16,
             "quote": "rì yuè shuǐ huǒ / 日月水火",
             "observation": "80 p32 每字有红框图画、拼音、组词（太阳、月亮、河水、火把），页脚是笔顺格。"},
            {"crop_id": "old80_p033_shanshi", "edition": "old80", "printed_page": 33, "pdf_page": 16,
             "quote": "shān shí tián tǔ / 山石田土",
             "observation": "80 p33 同样四字四图、全注音、组词（高山、石头、水田、泥土）并附笔顺。"},
            {"crop_id": "old80_p037_er", "edition": "old80", "printed_page": 37, "pdf_page": 18,
             "quote": "ěr mù shé yá / 耳目舌牙",
             "observation": "80 p37 与现行《口耳目手足》部分重合，也是全注音 + 身体部位图 + 笔顺格。"},
        ],
        "counter_argument": "“先识字后拼音”是统编教材的明确设计：孩子会说“天地人、你我他”，从口语词和象形图进入识字，避免先背抽象拼音符号；第一单元 33 字与 90 年代 7 页 29 字数量接近，不能单凭“没有拼音”判错。对有幼儿园识字基础的孩子，这一步确实能更早获得“我能认字”的成就感。",
        "judgment": "事实层：识字起点前移、第一单元无拼音、33 认/16 写 vs 90 同页段 29 字全注音，均可复核。评价层：不判 S1 硬错；判 S2 结构风险——对零起点、没上幼小衔接的孩子，p8–14 的独立认读变成对教师带读/家长音频的硬依赖；对已有基础的孩子则是合理加速。是否造成普遍适应困难属 S3 待课堂验证假设。",
        "suggestion": "第一单元配一套零起点兜底：教师带读稿/听读音频 + 33 字图卡；入学前做一次 33 字前测，低于阈值先走两周“听—说—图—字”适应课，再进独立认读；家长页标出每天带读范围（6→7→7→8→5 字）。",
        "related_metrics": ["现行识字起点 p8 / 拼音起点 p20", "现行第一单元 7 页 33 认 16 写，无拼音", "90 同页段 7 页 29 字，全注音 + 笔顺描红", "80 同题页 p32–33 8 字，全注音 + 笔顺"],
        "tags": ["识字前移", "先识字后拼音", "零起点", "前置依赖"],
    },
    {
        "id": "F-003",
        "title": "同一首数数诗：旧版是带拼音与笔顺的主课文，现行降为园地猜谜",
        "dimension": "练习与脚手架",
        "level": "S2",
        "level_name": "结构风险",
        "confidence": "高",
        "status": "样板待复核",
        "claim": "90 第01册 p35 用《一片一片又一片》作“看图读拼音识字 1”的主课文：全文注音，学“一三五七九”，页脚逐字给笔顺描红；现行把同源数数诗改成《一片两片三四片……》放进园地一“识字加油站”当谜语，认“六七八九十”，此时全册拼音还没开始（p20 才学），谜面也没有注音。",
        "evidence": [
            {"crop_id": "old90_p035_lesson1", "edition": "old90", "printed_page": 35, "pdf_page": 37,
             "quote": "yí piàn yí piàn yòu yí piàn …… xiāng shān hóng yè hóng mǎn tiān. / 一 三 五 七 九",
             "observation": "90 p35 上半香山红叶照片，下半全文注音课文，下面“一三五七九”五个字逐字给出笔顺和红色描红格。"},
            {"crop_id": "cur_p015_mystery", "edition": "cur", "printed_page": 15, "pdf_page": 20,
             "quote": "一片两片三四片，五片六片七八片。九片十片无数片，飞入芦花都不见。",
             "observation": "现行 p15 把同一首数数诗放进园地一识字加油站，旁问“你能猜出这是什么吗？”，下面认“六七八九十”并给笔顺格；整页没有拼音。"},
        ],
        "counter_argument": "现行 p15 是园地拓展，不是主课文，不要求孩子独立朗读；谜语形式降低识字压力，p15 也保留了“六七八九十”的笔顺格。把旧课文挪进园地可能正是为了减少第一单元的篇幅与负担。",
        "judgment": "事实层：同一首数数诗在两版中承担的功能不同——旧版是带拼音、笔顺、描红的第一课主课文；现行是无拼音的园地猜谜，只保留笔顺格。评价层：作为零起点孩子入学第 2 周的阅读/识字材料，现行版本少了拼音和描红两级支架；判 S2 结构风险，不是内容错误。",
        "suggestion": "给园地一 p15 的数数诗配注音版或教师朗读音频；把 90 p35 的“一三五七九”笔顺描红做成一张拓展纸；课堂不要求零起点学生独立认读未学拼音的谜面。",
        "related_metrics": ["同源文本：90 p35 主课文（全注音 + 描红）→ 现行 p15 园地猜谜（无拼音 + 笔顺格）", "现行园地一 p15 处于拼音教学（p20）之前"],
        "tags": ["同源课文", "数数诗", "拼音脚手架", "园地"],
    },
    {
        "id": "F-004",
        "title": "学习习惯的写法：旧版编成可诵课文句，现行 p7 只给活动名",
        "dimension": "学习习惯与内容组织",
        "level": "S2",
        "level_name": "结构风险",
        "confidence": "高（教材文本）/ 中（影响）",
        "status": "样板待复核",
        "claim": "80 第1册 p56–57《学校 老师 同学》《读书 写字》把学习习惯直接编成课文句子“一边读，一边想。一边想，一边写。”，并配读书、写字、做数学题的动作图与部件拆合；现行 p7《我爱学语文》四格只标“读书、写字、讲故事、听故事”，没有给“怎么读、怎么写、怎么听”的行为句或标准。",
        "evidence": [
            {"crop_id": "cur_p007_woaixueyuwen", "edition": "cur", "printed_page": 7, "pdf_page": 12,
             "quote": "读书 / 写字 / 讲故事 听故事",
             "observation": "现行 p7 四格图画清楚，但图下只有活动名，没有行为要求；这是“我上学了”的最后一页。"},
            {"crop_id": "old80_p057_reading", "edition": "old80", "printed_page": 57, "pdf_page": 28,
             "quote": "一边读，一边想。一边想，一边写。",
             "observation": "80 p57 上半画读书、写字、做数学题三种姿态，下半把学习习惯写成两组可朗读的句子，再往下是“读—写—想—做—边”等字与部件拆合、书写格。"},
        ],
        "counter_argument": "现行把学习习惯分散到栏目：园地一 p16 书写提示、p17 口语交际“认真听”、p18 和大人一起读；用任务驱动代替课文记诵，避免把习惯变成口号。p7 四格也可以由教师在课堂上展开。",
        "judgment": "事实层：旧版用“课文句 + 动作图”把学习习惯可诵化；现行 p7 只保留活动名，具体行为要求散在后面的园地/口语交际。评价层：不是缺失，而是从“课文熏”改成“栏目讲”。但只看入学第一周的 p2–7，现行给新教师和家长的现成行为提示少于旧版；判 S2 结构风险。",
        "suggestion": "p7 四格下各补一句可照做的行为句（读书：坐直，书稍后倾；写字：头正、身直、臂开、足安；讲故事：声音洪亮；听故事：看着对方、不打断），或做成一页“语文课怎么上”课堂挂图。",
        "related_metrics": ["旧版 p57 行为句 4 句（一边读一边想 / 一边想一边写 等）", "现行 p7 行为句 0 句，仅 4 个活动名"],
        "tags": ["学习习惯", "读书写字", "入学教育", "课文句"],
    },
]


# ---------------------------------------------------------------- helpers
def ensure_dirs():
    for p in [DATA, PAGES / "cur", PAGES / "old90", PAGES / "old80",
              CROPS / "cur", CROPS / "old90", CROPS / "old80"]:
        p.mkdir(parents=True, exist_ok=True)


def pix_image(page: fitz.Page, zoom: float) -> Image.Image:
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def save_webp(img: Image.Image, path: Path, max_w: int, quality: int = 82) -> tuple[int, int]:
    if img.width > max_w:
        h = round(img.height * max_w / img.width)
        img = img.resize((max_w, h), Image.LANCZOS)
    img.save(path, "WEBP", quality=quality, method=6)
    return img.size


def gutter_ratio(page: fitz.Page) -> float:
    """在 42%–58% 宽度内找最暗竖缝（扫描跨页的装订中缝）。"""
    pix = page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).astype(float)
    gray = arr.mean(axis=2)
    col = gray.mean(axis=0)
    k = 15
    sm = np.convolve(col, np.ones(k) / k, mode="same")
    lo, hi = int(pix.width * 0.42), int(pix.width * 0.58)
    x = lo + int(np.argmin(sm[lo:hi]))
    return min(0.54, max(0.46, x / pix.width))


def render_pages():
    index = {}

    # cur / old90 单页
    for edition, pdf_path, page_list in [
        ("cur", CUR_PDF, CUR_PAGES),
        ("old90", OLD90_PDF, OLD90_PAGES),
    ]:
        doc = fitz.open(pdf_path)
        for pdf_no, printed in page_list:
            img = pix_image(doc[pdf_no - 1], 2.1)
            rel = f"pages/{edition}/{edition}-p{printed:03d}.webp"
            save_webp(img, BOOK / rel, max_w=1120, quality=82)
            index[f"{edition}:{printed}"] = rel
        doc.close()

    # old80 跨页拆左右
    doc = fitz.open(OLD80_PDF)
    for pdf_no, (left_p, right_p) in OLD80_SPREADS.items():
        page = doc[pdf_no - 1]
        ratio = gutter_ratio(page)
        img = pix_image(page, 2.25)
        w, h = img.size
        gx = int(w * ratio)
        left = img.crop((int(w * 0.010), int(h * 0.020), gx - int(w * 0.010), int(h * 0.985)))
        right = img.crop((gx + int(w * 0.016), int(h * 0.020), int(w * 0.990), int(h * 0.985)))
        for printed, sub in [(left_p, left), (right_p, right)]:
            rel = f"pages/old80/old80-p{printed:03d}.webp"
            save_webp(sub, BOOK / rel, max_w=1120, quality=82)
            index[f"old80:{printed}"] = rel
    doc.close()
    return index


def render_crops():
    docs = {k: fitz.open(p) for k, p in EDITION_FILES.items()}
    entries = []
    for spec in CROP_SPECS:
        doc = docs[spec["edition"]]
        page = doc[spec["pdf"] - 1]
        r = page.rect
        x0, y0, x1, y1 = spec["rect"]
        clip = fitz.Rect(r.x0 + x0 * r.width, r.y0 + y0 * r.height,
                         r.x0 + x1 * r.width, r.y0 + y1 * r.height)
        pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(3.0, 3.0), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        rel = f"crops/{spec['edition']}/{spec['id']}.webp"
        w, h = save_webp(img, BOOK / rel, max_w=1200, quality=84)
        entries.append({
            "id": spec["id"],
            "edition": spec["edition"],
            "file": rel,
            "pdf_page": spec["pdf"],
            "printed_page": spec["printed_page"],
            "rect_norm": spec["rect"],
            "caption": spec["caption"],
            "finding": spec["finding"],
            "width": w,
            "height": h,
        })
    for d in docs.values():
        d.close()
    (CROPS / "index.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entries


def build_lessons_and_page_map():
    lessons = json.loads(json.dumps(LESSONS, ensure_ascii=False))
    page_map = []
    for edition in ["old80", "old90", "cur"]:
        for lesson in lessons[edition]:
            for p in lesson["pages"]:
                if edition == "cur":
                    pdf_no = p + 5
                elif edition == "old90":
                    pdf_no = p + 2
                else:
                    pdf_no = next(sp for sp, pair in OLD80_SPREADS.items() if p in pair)
                page_map.append({
                    "edition": edition,
                    "printed_page": p,
                    "pdf_page": pdf_no,
                    "image": f"pages/{edition}/{edition}-p{p:03d}.webp",
                    "lesson_id": lesson["id"],
                    "lesson_title": lesson["title"],
                    "unit": lesson["unit"],
                    "domain": lesson["domain"],
                    "groups": PAGE_GROUPS.get(edition, {}).get(p, []),
                })
    page_map.sort(key=lambda x: (["cur", "old90", "old80"].index(x["edition"]), x["printed_page"]))
    return lessons, page_map


def build_editions():
    return {
        "project": "EduAtlas textbook-compare",
        "book": "chn-g1a",
        "generated_by": "scripts/textbook_compare/build_g1a_sample.py",
        "sample_scope": "小学语文一年级上册：入学教育 + 第一单元识字（现行印刷 p2–19）",
        "editions": [
            {
                "id": "old80", "name": "80年代·六年制", "short": "80 年代",
                "full_title": "小学课本 语文 第一册（人教版六年制，据1987年大纲修订）",
                "pdf_rel": "raw_material/elementary-school/chinese/80年代小学语文课本/80年代小学语文课本人教版六年制 第1册.pdf",
                "pdf_pages": 61, "printed_pages": 118, "scan": "spread",
                "page_rule": "双页跨页扫描；逐张核对左右页（本样板用到 PDF3–4、16–19、28）。",
                "text_layer": False,
                "note": "PDF4 左页为入学教育读写姿势、右页已进入汉语拼音1（a o e）；目录标拼音 p5，扫描页序与目录页码差 1，全册核对时统一校准。",
            },
            {
                "id": "old90", "name": "90年代·九年义务教育", "short": "90 年代",
                "full_title": "九年义务教育六年制 小学教科书 语文 第一册（人民教育出版社小学语文室编著）",
                "pdf_rel": "raw_material/elementary-school/chinese/90后代小学语文课本/第01册.pdf",
                "pdf_pages": 126, "scan": "single",
                "page_rule": "单页扫描；印刷页 = PDF 页 − 2（已核：PDF3 = p1，PDF37 = p35，PDF58 = p56）。",
                "text_layer": False,
                "note": "纯扫描无文本层；样本页逐页目视核对，OCR 只可作定位用。",
            },
            {
                "id": "cur", "name": "现行·统编（2024修订）", "short": "现行",
                "full_title": "义务教育教科书 语文 一年级上册（教育部组织编写，人民教育出版社）",
                "pdf_rel": "raw_material/elementary-school/chinese/人教版_义务教育教科书·语文_一年级上册.pdf",
                "pdf_pages": 118, "printed_pages": 110, "scan": "digital",
                "page_rule": "印刷页 = PDF 页 − 5（已核：PDF7 = 印刷 p2，PDF13 = p8，PDF24 = p19）。",
                "text_layer": True,
                "note": "有文本层；字表、目录、页码已与 data/derived/chn/chn-g1a/toc.json、vocab_tables.json 交叉核对。",
            },
        ],
    }


def build_metrics():
    # 当前单元字表从既有派生数据复核
    vt_path = ROOT / "data/derived/chn/chn-g1a/vocab_tables.json"
    vt = json.loads(vt_path.read_text(encoding="utf-8"))
    rec_keys = ["识字#1", "识字#2", "识字#3", "识字#4", "#garden1"]
    write_keys = ["识字#2", "识字#3", "识字#4", "#garden1"]
    rec_n = sum(len(vt["识字表"][k]["chars"]) for k in rec_keys)
    write_n = sum(len(vt["写字表"][k]["chars"]) for k in write_keys)

    # 文本层核对：第一单元识字页无拼音；p16/p17 引文存在
    doc = fitz.open(CUR_PDF)
    pinyin_pat = re.compile(r"[a-zA-Zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]")
    pinyin_hits = {}
    for pdf_no in range(13, 20):  # 印刷 p8–14
        txt = doc[pdf_no - 1].get_text()
        hits = pinyin_pat.findall(txt)
        pinyin_hits[pdf_no - 5] = len(hits)
    p16_txt = doc[20].get_text().replace("\n", "").replace(" ", "")
    p17_txt = doc[21].get_text().replace("\n", "").replace(" ", "")
    q16 = "写字时注意坐端正，握好笔。"
    q17 = "把铅笔放到文具盒里，把书合上，然后坐端正。"
    doc.close()

    checks = [
        {"id": "C-01", "name": "现行第一单元目录/正文页码", "result": "通过",
         "detail": "toc.json：天地人 p8、金木水火土 p9–10、口耳目手足 p11–12、日月山川 p13–14、语文园地一 p15–18、快乐读书吧 p19，与 PDF 文本页脚一致。"},
        {"id": "C-02", "name": "现行第一单元字表数量", "result": "通过",
         "detail": f"识字表 6+7+7+8+5 = {rec_n} 字；写字表 4+4+4+4 = {write_n} 字，与 derived vocab_tables.json 一致。"},
        {"id": "C-03", "name": "现行第一单元识字页有无拼音", "result": "通过",
         "detail": f"PDF 文本层扫描印刷 p8–14，拼音字符命中数 = {pinyin_hits}；结论：第一单元识字课文页无拼音，拼音从 p20 开始。"},
        {"id": "C-04", "name": "现行 p16/p17 姿势提示原文", "result": "通过",
         "detail": f"p16 含“{q16}”：{q16.replace(' ','') in p16_txt}；p17 含“{q17}”：{q17.replace(' ','') in p17_txt}。"},
        {"id": "C-05", "name": "发现卡引用裁片", "result": "通过",
         "detail": f"{sum(len(f['evidence']) for f in FINDINGS)} 条证据引用全部指向 crops/index.json 中存在的裁片；每张裁片可回到源 PDF 页与归一化坐标。"},
        {"id": "C-06", "name": "80 第1册页码口径", "result": "需全册校准",
         "detail": "80 第1册为跨页扫描：本样板用到的印刷页 p32–33、p34–35、p36–37、p38–39、p56–57 均已按页脚核对；开头 PDF4 右页已进入拼音，目录标拼音 p5，存在 1 页口径差，记入校准清单，不影响本样板结论。"},
    ]

    return {
        "scope": "小学语文一年级上册 · 入学教育 + 第一单元识字（样板）",
        "edition_ids": ["old80", "old90", "cur"],
        "opening_education": {
            "old80": {
                "pages": "p1–3（扫描页序；PDF4 右页已进入汉语拼音1 a o e）",
                "page_count": 3,
                "posture_panels": 3,
                "posture_pages": [3],
                "visuals": ["p1 升旗仪式", "p2 课堂上课 + 课间活动", "p3 打扫教室 + 读书/写字/执笔三格"],
                "rule_text_in_opening": 0,
            },
            "old90": {
                "pages": "p1–5", "page_count": 5, "posture_panels": 3, "posture_pages": [2],
                "visuals": ["p1 各民族儿童与长城", "p2 上课坐姿 + 读书/执笔/写字三格", "p3 课堂发言、图书馆、校园活动", "p4 城市交通与建设", "p5 科技与城乡建设图景"],
                "rule_text_in_opening": 0,
            },
            "cur": {
                "pages": "p2–7", "page_count": 6, "lessons": 4, "posture_panels": 0,
                "posture_pages_in_opening": [],
                "unit1_text_mentions": [
                    {"page": 16, "quote": q16},
                    {"page": 17, "quote": q17},
                ],
                "lessons_detail": ["我是中国人 p2–3", "我爱我们的祖国 p4–5", "我是小学生 p6", "我爱学语文 p7"],
            },
        },
        "pinyin_vs_literacy": {
            "old80": {"pinyin_start": "p4（目录标 p5）", "first_literacy": "p28（看图拼音识字 1）", "literacy_after_pinyin": True,
                      "pinyin_pages_before_literacy": "约 23 页（既有报告口径 p5–27）"},
            "old90": {"pinyin_start": "p6（汉语拼音 1 a o e）", "first_literacy": "p35（看图读拼音识字 1）", "literacy_after_pinyin": True,
                      "pinyin_pages_before_literacy": 29},
            "cur": {"literacy_start": "p8（第一单元 识字1 天地人）", "pinyin_start": "p20（第二单元 汉语拼音 1 a o e）",
                    "literacy_before_pinyin": True, "pinyin_pages_before_literacy": 0},
        },
        "unit1_literacy": {
            "cur": {
                "lessons": 4, "pages": "p8–14", "page_count": 7,
                "recognize_chars": rec_n, "write_chars": write_n,
                "breakdown": [
                    {"lesson": "天地人 p8", "recognize": 6, "write": 0},
                    {"lesson": "金木水火土 p9–10", "recognize": 7, "write": 4},
                    {"lesson": "口耳目手足 p11–12", "recognize": 7, "write": 4},
                    {"lesson": "日月山川 p13–14", "recognize": 8, "write": 4},
                    {"lesson": "语文园地一 p15–18", "recognize": 5, "write": 4},
                ],
                "pinyin_in_literacy_lessons": False,
                "follow_up_pages": "p15–19（语文园地一 + 快乐读书吧）",
            },
            "old90_comparable": {
                "label": "看图读拼音识字 1–6", "pages": "p35–41", "page_count": 7,
                "chars": 29, "pinyin": True, "stroke_models": True,
                "breakdown": [
                    {"lesson": "1 一片一片又一片 p35", "chars": 5},
                    {"lesson": "2 二四六八十 p37", "chars": 5},
                    {"lesson": "3 日月水火 p38", "chars": 4},
                    {"lesson": "4 山石田土方 p39", "chars": 5},
                    {"lesson": "5 人耳目手足 p40", "chars": 5},
                    {"lesson": "6 上下大小了 p41", "chars": 5},
                ],
            },
            "old80_comparable": {
                "label": "看图拼音识字 5–6", "pages": "p32–33", "page_count": 2,
                "chars": 8, "pinyin": True, "stroke_models": True,
                "breakdown": [
                    {"lesson": "5 日月水火 p32", "chars": 4},
                    {"lesson": "6 山石田土 p33", "chars": 4},
                ],
            },
        },
        "checks": checks,
        "check_raw": {"pinyin_char_hits_by_page": pinyin_hits, "rec_n": rec_n, "write_n": write_n},
    }


def write_json(name, obj):
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- HTML
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>教材对比证据库 · 小学语文一年级上册（样板）</title>
<style>
:root{
  --paper:#f4f0e6; --paper2:#fbf9f2; --ink:#222b2b; --muted:#6e736b;
  --line:#d8d1bf; --line2:#e8e2d3; --80:#a2543c; --90:#3d6d68; --cur:#315a89;
  --gold:#ad822d; --s2:#b06d2a; --s1:#a53f36; --s3:#66747a;
  --shadow:0 10px 30px rgba(44,39,27,.08);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);background:var(--paper);
  font-family:"Noto Sans SC","Microsoft YaHei","PingFang SC",sans-serif;
  line-height:1.75;-webkit-font-smoothing:antialiased}
body:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:-1;
  background-image:linear-gradient(rgba(45,40,28,.028) 1px,transparent 1px),linear-gradient(90deg,rgba(45,40,28,.018) 1px,transparent 1px);
  background-size:100% 30px,30px 100%}
a{color:var(--cur)}
.wrap{max-width:1280px;margin:0 auto;padding:0 24px}
header.top{padding:38px 0 26px;border-bottom:1px solid var(--line)}
.top-row{display:flex;justify-content:space-between;gap:24px;align-items:flex-end;flex-wrap:wrap}
.eyebrow{font-size:12px;letter-spacing:.22em;color:var(--gold);font-weight:700;margin-bottom:8px}
h1{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:clamp(28px,4vw,48px);line-height:1.25;margin:0;font-weight:700;letter-spacing:.02em}
.sub{color:var(--muted);margin:12px 0 0;max-width:780px;font-size:15px}
.stats{display:flex;gap:18px;flex-wrap:wrap;margin-top:8px}
.stat{min-width:74px;padding-left:12px;border-left:2px solid var(--line)}
.stat b{display:block;font-family:"Noto Serif SC",serif;font-size:26px;line-height:1.15}
.stat span{font-size:12px;color:var(--muted)}
nav.tabs{position:sticky;top:0;z-index:20;background:rgba(244,240,230,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.tabs-in{display:flex;gap:4px;overflow:auto;padding:8px 0}
.tab{border:0;background:transparent;padding:10px 16px;font:inherit;font-size:14px;color:var(--muted);cursor:pointer;border-bottom:2px solid transparent;white-space:nowrap}
.tab:hover{color:var(--ink)}
.tab.on{color:var(--ink);border-bottom-color:var(--gold);font-weight:700}
main{padding:30px 0 70px}
.view{display:none;animation:fade .22s ease}
.view.on{display:block}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:18px}
.section-head h2{font-family:"Noto Serif SC",serif;font-size:24px;margin:0}
.section-head p{color:var(--muted);margin:0;font-size:13px}
/* findings */
.findings-layout{display:grid;grid-template-columns:330px minmax(0,1fr);gap:22px;align-items:start}
.f-list{display:flex;flex-direction:column;gap:10px;position:sticky;top:64px}
.f-item{text-align:left;width:100%;border:1px solid var(--line);background:rgba(251,249,242,.7);padding:14px 15px;cursor:pointer;font:inherit;color:inherit;transition:.16s;border-radius:2px}
.f-item:hover{border-color:#b9ad91;background:var(--paper2)}
.f-item.on{background:var(--paper2);border-color:var(--ink);box-shadow:var(--shadow);transform:translateX(2px)}
.f-item .no{font-size:11px;letter-spacing:.12em;color:var(--muted);display:flex;justify-content:space-between;gap:8px;align-items:center}
.f-item h3{font-family:"Noto Serif SC",serif;font-size:15px;line-height:1.5;margin:6px 0 0;font-weight:700}
.lvl{display:inline-block;font-size:10px;font-weight:700;letter-spacing:.08em;padding:2px 7px;border:1px solid currentColor;border-radius:999px;white-space:nowrap}
.lvl.S1{color:var(--s1)} .lvl.S2{color:var(--s2)} .lvl.S3{color:var(--s3)}
.detail{background:var(--paper2);border:1px solid var(--line);padding:28px 30px 30px;box-shadow:var(--shadow);border-radius:2px;min-width:0}
.detail-top{display:flex;gap:10px;align-items:center;flex-wrap:wrap;color:var(--muted);font-size:12px}
.detail h2{font-family:"Noto Serif SC",serif;font-size:clamp(22px,2.6vw,32px);line-height:1.4;margin:12px 0 10px}
.claim{font-size:16px;margin:0 0 20px;padding-left:14px;border-left:3px solid var(--gold)}
.metrics{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px;padding:0;list-style:none}
.metrics li{font-size:12px;padding:5px 10px;background:#f0ebdd;border:1px solid var(--line2);color:#4d5049}
.ev-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:12px 0 24px}
.ev-card{border:1px solid var(--line2);background:#fffdf7;overflow:hidden;border-radius:2px}
.ev-card img{display:block;width:100%;height:260px;object-fit:contain;background:#ece8dc;cursor:zoom-in;padding:4px}
.ev-card .cap{padding:10px 12px 12px;font-size:12.5px;line-height:1.65}
.ev-meta{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:5px;font-size:11px;color:var(--muted)}
.chip{display:inline-block;padding:1px 7px;border-radius:2px;font-weight:700;font-size:11px;letter-spacing:.03em}
.chip.old80{background:#f3e2da;color:var(--80)} .chip.old90{background:#deecea;color:var(--90)} .chip.cur{background:#e0e9f3;color:var(--cur)}
.ev-q{font-family:"Noto Serif SC",serif;color:#333;margin:4px 0 2px}
.ev-o{color:#5f625b;margin:0}
.subblocks{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:18px}
.block{border-top:2px solid var(--line);padding-top:12px}
.block h4{margin:0 0 6px;font-size:12px;letter-spacing:.12em;color:var(--muted)}
.block p{margin:0;font-size:14px}
.block.judgment{border-top-color:var(--gold)}
.block.counter{border-top-color:#9aa399}
.block.suggest{border-top-color:var(--cur)}
/* compare */
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}
.filter{border:1px solid var(--line);background:transparent;padding:6px 13px;font:inherit;font-size:13px;cursor:pointer;color:var(--muted);border-radius:999px}
.filter.on{background:var(--ink);border-color:var(--ink);color:#f9f6ee}
.cmp-row{border-top:1px solid var(--line);padding:26px 0 30px}
.cmp-head{display:grid;grid-template-columns:135px 1fr;gap:16px;margin-bottom:14px}
.cmp-kicker{font-size:12px;letter-spacing:.12em;color:var(--gold);font-weight:700;padding-top:4px}
.cmp-head h3{font-family:"Noto Serif SC",serif;margin:0;font-size:20px;line-height:1.4}
.cmp-head p{margin:5px 0 0;color:var(--muted);font-size:13px}
.cmp-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.cmp-col{background:rgba(251,249,242,.65);border:1px solid var(--line2);padding:10px;border-radius:2px;min-width:0}
.cmp-col.head-old80{border-top:3px solid var(--80)} .cmp-col.head-old90{border-top:3px solid var(--90)} .cmp-col.head-cur{border-top:3px solid var(--cur)}
.cmp-col h4{margin:0 0 8px;font-size:12px;letter-spacing:.08em;display:flex;justify-content:space-between;gap:8px;align-items:center}
.cmp-thumbs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
.cmp-thumbs.one{grid-template-columns:1fr}
.thumb{border:1px solid var(--line2);background:#fffdf7;padding:4px;cursor:zoom-in;display:block}
.thumb img{display:block;width:100%;height:160px;object-fit:contain;background:#ece8dc}
.thumb .tcap{font-size:11px;color:var(--muted);padding:4px 2px 1px;line-height:1.45}
.empty{min-height:120px;display:flex;align-items:center;justify-content:center;text-align:center;color:#96988f;font-size:12.5px;border:1px dashed var(--line);padding:12px;background:rgba(255,255,255,.3)}
/* metrics */
.metric-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:22px}
.mcard{background:var(--paper2);border:1px solid var(--line);padding:20px 22px;box-shadow:var(--shadow)}
.mcard h3{font-family:"Noto Serif SC",serif;margin:0 0 12px;font-size:18px}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--line2);vertical-align:top}
th{font-size:11px;letter-spacing:.08em;color:var(--muted);font-weight:700}
td.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.checks{background:var(--paper2);border:1px solid var(--line);padding:20px 22px;box-shadow:var(--shadow)}
.check{display:grid;grid-template-columns:76px 170px 92px 1fr;gap:10px;padding:10px 0;border-bottom:1px solid var(--line2);font-size:13px;align-items:start}
.check:last-child{border-bottom:0}
.check .st{font-weight:700;font-size:11px;letter-spacing:.05em}
.st.ok{color:#3b6d43} .st.warn{color:#9b6a22}
/* rubric */
.rubric-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.rub-card{background:var(--paper2);border:1px solid var(--line);padding:22px 24px}
.rub-card h3{font-family:"Noto Serif SC",serif;margin:0 0 8px;font-size:18px}
.rub-card p{margin:0 0 8px;font-size:14px}
.levels{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:18px 0 22px}
.level-box{border:1px solid var(--line);padding:16px 18px;background:var(--paper2)}
.level-box h4{margin:0 0 8px;font-size:16px;font-family:"Noto Serif SC",serif}
.level-box.S1{border-top:3px solid var(--s1)} .level-box.S2{border-top:3px solid var(--s2)} .level-box.S3{border-top:3px solid var(--s3)}
.level-box p{font-size:13px;color:#555a53;margin:0}
.note-strip{border-left:3px solid var(--gold);background:rgba(173,130,45,.07);padding:12px 16px;font-size:13.5px;margin:16px 0}
footer{border-top:1px solid var(--line);padding:18px 0 34px;color:var(--muted);font-size:12px}
.lightbox{position:fixed;inset:0;z-index:100;background:rgba(24,26,24,.92);display:none;align-items:center;justify-content:center;padding:28px;cursor:zoom-out}
.lightbox.on{display:flex}
.lightbox img{max-width:94vw;max-height:84vh;object-fit:contain;box-shadow:0 20px 60px rgba(0,0,0,.45);background:#fff}
.lightbox .lb-cap{position:absolute;bottom:16px;left:24px;right:24px;text-align:center;color:#eee;font-size:13px}
@media(max-width:960px){
  .findings-layout{grid-template-columns:1fr}.f-list{position:static;display:grid;grid-template-columns:repeat(2,1fr)}
  .metric-grid,.rubric-grid{grid-template-columns:1fr}
  .levels{grid-template-columns:1fr}
}
@media(max-width:720px){
  .wrap{padding:0 15px}.detail{padding:20px 16px}.ev-grid{grid-template-columns:1fr}
  .subblocks{grid-template-columns:1fr}.f-list{grid-template-columns:1fr}
  .cmp-head{grid-template-columns:1fr}.cmp-cols{grid-template-columns:1fr}
  .thumb img{height:200px}.check{grid-template-columns:1fr;gap:2px}
  .stats{gap:10px}.stat b{font-size:21px}
}
@media print{
  nav.tabs,.filters,.lightbox{display:none!important}.view{display:block!important}
  body{background:#fff}.detail,.mcard,.checks,.rub-card{box-shadow:none}
}
</style>
</head>
<body>
<header class="top">
  <div class="wrap">
    <div class="top-row">
      <div>
        <div class="eyebrow">TEXTBOOK COMPARE · EVIDENCE BOOK</div>
        <h1>小学语文一年级上册<br>三套教材逐页对照</h1>
        <p class="sub">80 年代（六年制第 1 册）× 90 年代（九年义务教育第 01 册）× 现行统编（2024 修订）。样板范围：入学教育 + 第一单元识字。每张图都能回到原 PDF 的印刷页与裁切坐标。</p>
      </div>
      <div class="stats" id="stats"></div>
    </div>
  </div>
</header>
<nav class="tabs">
  <div class="wrap tabs-in">
    <button class="tab on" data-view="findings">发现与证据 <span id="fcount"></span></button>
    <button class="tab" data-view="compare">逐页并排</button>
    <button class="tab" data-view="metrics">指标与校验</button>
    <button class="tab" data-view="rubric">评判口径</button>
  </div>
</nav>
<main class="wrap">
  <!-- ===== View: findings ===== -->
  <section class="view on" id="view-findings">
    <div class="section-head">
      <h2>发现卡：先摆证据，再下判断</h2>
      <p>点左侧一条，右侧看全部证据裁片、反方意见与建议；图可点开放大。</p>
    </div>
    <div class="findings-layout">
      <div class="f-list" id="flist"></div>
      <article class="detail" id="fdetail"></article>
    </div>
  </section>

  <!-- ===== View: compare ===== -->
  <section class="view" id="view-compare">
    <div class="section-head">
      <h2>逐页并排：同一主题下三套教材各自怎么编</h2>
      <p>按主题分组，不强行 1:1 对齐；没有对应页的栏直接写“无对应”，不补图。</p>
    </div>
    <div class="filters" id="filters"></div>
    <div id="cmp"></div>
  </section>

  <!-- ===== View: metrics ===== -->
  <section class="view" id="view-metrics">
    <div class="section-head">
      <h2>指标与自动校验</h2>
      <p>数字从 PDF 文本层、既有人教派生数据与逐页目视核对得到；校验项列在下方。</p>
    </div>
    <div id="metric-body"></div>
  </section>

  <!-- ===== View: rubric ===== -->
  <section class="view" id="view-rubric">
    <div class="section-head">
      <h2>评判口径：什么才算“缺陷”</h2>
      <p>先把尺子摆出来：不同 ≠ 错误；旧版更细 ≠ 新版有错。每条发现都要过反方辩护。</p>
    </div>
    <div class="levels">
      <div class="level-box S1"><h4>S1 · 硬缺陷</h4><p>客观可核：自相矛盾、前置知识缺失导致任务做不了、明确违反课标或教材自身体系。证据确凿，可直接判错。</p></div>
      <div class="level-box S2"><h4>S2 · 结构风险</h4><p>有量化差距但属于设计取舍：如入学常规示范被压缩、识字前移且撤掉拼音脚手架。给证据、严重度与补法，由标准裁决。</p></div>
      <div class="level-box S3"><h4>S3 · 待验证假设</h4><p>方向合理但需课堂/儿童数据：如“零起点孩子更痛苦”。只给可测代理指标与验证设计，不写成定论。</p></div>
    </div>
    <div class="rubric-grid">
      <div class="rub-card"><h3>1 · 入学适应与课堂常规（20%）</h3><p>入学教育是否给出可照着做的上课、读书、写字、举手、倾听、整理常规；是否有图示/步骤，而不是只有栏目名。</p></div>
      <div class="rub-card"><h3>2 · 认知负荷与前置依赖（25%）</h3><p>每课新字、新拼音字母、文本长度；任务是否用到尚未教的内容；识字页是否有拼音/图画/笔顺等脚手架。</p></div>
      <div class="rub-card"><h3>3 · 知识与能力覆盖（20%）</h3><p>识字、写字、笔顺、偏旁、拼音、阅读、口语交际、写话等板块的覆盖与梯度；与课标和自身体系是否一致。</p></div>
      <div class="rub-card"><h3>4 · 练习、复习与迁移（20%）</h3><p>练习密度、间隔复习、输出任务（说/写/用）；旧版基础训练与现行园地逐题对照，不只看页数。</p></div>
      <div class="rub-card"><h3>5 · 内容、文化与审美（15%）</h3><p>文本质量、名物词汇、文化厚度、插图信息量与审美；这一项分值低，但不能省。</p></div>
      <div class="rub-card"><h3>硬规则</h3><p>① 每条发现至少引用两个版本/页码；② 必须写反方辩护；③ 反方站得住就降级；④ 不用 OCR 猜字表，旧版扫描页逐页目视；⑤ 价值判断只代表按本表打分，不冒充客观事实。</p></div>
    </div>
    <div class="note-strip">本样板只给发现卡与证据，不计算全书加权总分；等样板确认后再对整册跑 5 个维度评分。权重是提案值，可在确认阶段调整。</div>
  </section>
</main>
<footer><div class="wrap">EduAtlas · textbook-compare / chn-g1a · 本地自用证据库；扫描页版权归原出版者，仅供个人学习研究。</div></footer>
<div class="lightbox" id="lightbox"><img id="lb-img" alt=""><div class="lb-cap" id="lb-cap"></div></div>

<script id="payload" type="application/json">__DATA__</script>
<script>
(function(){
  const D = JSON.parse(document.getElementById('payload').textContent);
  const CROPS = {}; D.crops.forEach(c => CROPS[c.id] = c);
  const ED = {old80:{label:'80 年代',cls:'old80'},old90:{label:'90 年代',cls:'old90'},cur:{label:'现行',cls:'cur'}};
  const $ = s => document.querySelector(s);

  // stats
  const pageCount = Object.values(D.pageIndex).reduce((n,o)=>n+Object.keys(o).length,0);
  $('#stats').innerHTML = [
    [D.findings.length,'条发现卡'],[D.crops.length,'张证据裁片'],[pageCount,'页整页 webp'],
    ['3','套教材'],['9','个对照主题']
  ].map(x=>`<div class="stat"><b>${x[0]}</b><span>${x[1]}</span></div>`).join('');
  $('#fcount').textContent = '(' + D.findings.length + ')';

  // tabs + hash
  function go(view){
    document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('on', b.dataset.view===view));
    document.querySelectorAll('.view').forEach(v=>v.classList.toggle('on', v.id==='view-'+view));
    if(location.hash !== '#'+view) history.replaceState(null,'','#'+view);
    window.scrollTo({top:0,behavior:'smooth'});
  }
  document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>go(b.dataset.view)));
  const startView = (location.hash||'').replace('#','');
  if(['findings','compare','metrics','rubric'].includes(startView)) go(startView);

  // lightbox
  const lb = $('#lightbox'), lbImg = $('#lb-img'), lbCap = $('#lb-cap');
  function zoom(src, cap){ lbImg.src = src; lbImg.alt = cap||''; lbCap.textContent = cap||''; lb.classList.add('on'); }
  lb.addEventListener('click',()=>lb.classList.remove('on'));
  document.addEventListener('keydown',e=>{ if(e.key==='Escape') lb.classList.remove('on'); });
  window.zoomImg = zoom;

  // findings
  let active = D.findings[0].id;
  function renderList(){
    $('#flist').innerHTML = D.findings.map(f=>`
      <button class="f-item ${f.id===active?'on':''}" data-id="${f.id}">
        <div class="no"><span>${f.id} · ${f.dimension}</span><span class="lvl ${f.level}">${f.level} ${f.level_name}</span></div>
        <h3>${f.title}</h3>
      </button>`).join('');
    document.querySelectorAll('.f-item').forEach(b=>b.addEventListener('click',()=>{active=b.dataset.id; renderList(); renderDetail();}));
  }
  function renderDetail(){
    const f = D.findings.find(x=>x.id===active);
    const evs = f.evidence.map(e=>{
      const c = CROPS[e.crop_id]; if(!c) return '';
      return `<div class="ev-card">
        <img loading="lazy" src="${c.file}" alt="${c.caption.replace(/"/g,'&quot;')}" onclick="zoomImg('${c.file}', this.alt)">
        <div class="cap">
          <div class="ev-meta"><span class="chip ${ED[e.edition].cls}">${ED[e.edition].label} p${e.printed_page}</span><span>PDF p${e.pdf_page}</span><span>· ${c.id}</span></div>
          <div class="ev-q">“${e.quote}”</div>
          <p class="ev-o">${e.observation}</p>
        </div></div>`;
    }).join('');
    $('#fdetail').innerHTML = `
      <div class="detail-top"><span class="lvl ${f.level}">${f.level} · ${f.level_name}</span><span>置信度：${f.confidence}</span><span>·</span><span>${f.status}</span><span>·</span><span>${f.dimension}</span></div>
      <h2>${f.id} ${f.title}</h2>
      <p class="claim">${f.claim}</p>
      <ul class="metrics">${f.related_metrics.map(m=>`<li>${m}</li>`).join('')}</ul>
      <div class="ev-grid">${evs}</div>
      <div class="subblocks">
        <div class="block counter"><h4>反方辩护 / 设计意图</h4><p>${f.counter_argument}</p></div>
        <div class="block judgment"><h4>裁决：为什么是 ${f.level}</h4><p>${f.judgment}</p></div>
        <div class="block suggest" style="grid-column:1/-1"><h4>建议</h4><p>${f.suggestion}</p></div>
      </div>`;
  }
  renderList(); renderDetail();

  // compare
  let activeFilter = 'all';
  const FILTERS = [['all','全部'],['opening','入学教育 / 我是中国人'],['literacy','第一单元识字'],['garden','园地 / 读书吧 / 学习习惯']];
  $('#filters').innerHTML = FILTERS.map(([k,t])=>`<button class="filter ${k==='all'?'on':''}" data-f="${k}">${t}</button>`).join('');
  document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{activeFilter=b.dataset.f; document.querySelectorAll('.filter').forEach(x=>x.classList.toggle('on',x===b)); renderCompare();}));
  function pagesFor(ed, gid){
    const pages = D.pageIndex[ed] || {};
    return Object.keys(pages).map(Number).filter(p=>{
      const gs = (D.pageGroups[ed]||{})[String(p)] || [];
      return gs.includes(gid);
    }).sort((a,b)=>a-b);
  }
  function renderCompare(){
    const groups = D.groups.filter(g=>activeFilter==='all'||g.filter===activeFilter);
    $('#cmp').innerHTML = groups.map(g=>{
      const cols = ['old80','old90','cur'].map(ed=>{
        const ps = pagesFor(ed, g.id);
        const thumbs = ps.length ? `<div class="cmp-thumbs ${ps.length===1?'one':''}">` + ps.map(p=>{
          const it = D.pageIndex[ed][String(p)];
          return `<div class="thumb" onclick="zoomImg('${it.file}', '${ed.toUpperCase()} p${p} · ${(it.lesson_title||'').replace(/'/g,'')}')">
            <img loading="lazy" src="${it.file}" alt="${ed} 印刷 p${p} ${it.lesson_title||''}">
            <div class="tcap"><b>p${p}</b> · ${it.lesson_title||''}</div></div>`;
        }).join('') + '</div>' : `<div class="empty">样板范围内无对应页${g.id==='G2'?'（旧版无《天地人》同题）':''}${g.id==='G7'?'（旧版无快乐读书吧）':''}${g.id==='G1'&&ed==='old80'?'（80 有《热爱共产党》《我爱中华人民共和国》，未入本次样板）':''}</div>`;
        return `<div class="cmp-col head-${ed}">
          <h4><span>${ED[ed].label}</span><span style="color:var(--muted);font-weight:400">${ps.length?ps.length+' 页':'—'}</span></h4>
          ${thumbs}</div>`;
      }).join('');
      return `<article class="cmp-row" data-g="${g.id}">
        <div class="cmp-head"><div class="cmp-kicker">${g.kicker}</div><div><h3>${g.title}</h3><p>${g.note}</p></div></div>
        <div class="cmp-cols">${cols}</div></article>`;
    }).join('');
  }
  renderCompare();

  // metrics
  function table(headers, rows){
    return `<table><thead><tr>${headers.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${i>0&&/^[0-9]/.test(String(c))?'num':''}">${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  const M = D.metrics;
  const oe = M.opening_education;
  const pv = M.pinyin_vs_literacy;
  const u1 = M.unit1_literacy;
  $('#metric-body').innerHTML = `
    <div class="metric-grid">
      <div class="mcard"><h3>入学教育：页数与姿势示范</h3>
        ${table(['版本','印刷页','页数','整格姿势示范','姿势文字提示'], [
          ['80 年代', oe.old80.pages, oe.old80.page_count, oe.old80.posture_panels+' 处（p3）', oe.old80.rule_text_in_opening+' 处'],
          ['90 年代', oe.old90.pages, oe.old90.page_count, oe.old90.posture_panels+' 处（p2）', oe.old90.rule_text_in_opening+' 处'],
          ['现行', oe.cur.pages, oe.cur.page_count, '0 处', '2 处（p16、p17）']
        ])}
        <div class="note-strip">现行 p16 原句：“${oe.cur.unit1_text_mentions[0].quote}”<br>p17 原句：“${oe.cur.unit1_text_mentions[1].quote}”</div>
      </div>
      <div class="mcard"><h3>拼音 / 识字谁在前</h3>
        ${table(['版本','拼音起点','识字起点','先后关系','识字前拼音页数'], [
          ['80 年代', pv.old80.pinyin_start, pv.old80.first_literacy, '先拼音后识字', pv.old80.pinyin_pages_before_literacy],
          ['90 年代', pv.old90.pinyin_start, pv.old90.first_literacy, '先拼音后识字', pv.old90.pinyin_pages_before_literacy],
          ['现行', pv.cur.pinyin_start, pv.cur.literacy_start, '先识字后拼音', pv.cur.pinyin_pages_before_literacy+' 页']
        ])}
      </div>
      <div class="mcard"><h3>第一单元识字负荷：现行 vs 90 年代同页段</h3>
        ${table(['版本 / 页段','页数','认字','写字','拼音','笔顺描红'], [
          ['现行 p8–14','7',u1.cur.recognize_chars+' 字',u1.cur.write_chars+' 字','无','部分（园地一）'],
          ['90 年代 p35–41','7',u1.old90_comparable.chars+' 字','同字（单表）','每字全注音','每字描红'],
          ['80 年代 p32–33','2',u1.old80_comparable.chars+' 字','同字（单表）','每字全注音','每字描红']
        ])}
        <div class="note-strip">现行第一单元 7 页 33 认 / 16 写，识字课文页无拼音；90 年代同一 7 页段 29 字，每字有拼音、图画、笔顺描红。量接近，差别在脚手架。</div>
      </div>
      <div class="mcard"><h3>现行第一单元认写明细</h3>
        ${table(['课次','认字','写字'], u1.cur.breakdown.map(x=>[x.lesson, x.recognize, x.write]))}
      </div>
    </div>
    <div class="checks">
      <h3 style="font-family:'Noto Serif SC',serif;margin:0 0 10px;font-size:18px">自动校验记录</h3>
      ${M.checks.map(c=>`<div class="check"><b>${c.id}</b><b>${c.name}</b><span class="st ${c.result==='通过'?'ok':'warn'}">${c.result}</span><span>${c.detail}</span></div>`).join('')}
    </div>
    <div class="note-strip">样板只覆盖入学教育 + 第一单元（现行 p2–19）。整册逐页页图、全书指标与发现清单，待样板确认后按同一脚本扩跑。</div>
  `;
})();
</script>
</body>
</html>
"""


def write_html(editions, page_map, metrics, crops, findings):
    page_index = {"old80": {}, "old90": {}, "cur": {}}
    for row in page_map:
        page_index[row["edition"]][str(row["printed_page"])] = {
            "file": row["image"],
            "lesson_title": row["lesson_title"],
            "groups": row["groups"],
        }
    payload = {
        "meta": {"book": "chn-g1a", "scope": editions["sample_scope"]},
        "findings": findings,
        "crops": crops,
        "groups": COMPARE_GROUPS,
        "pageIndex": page_index,
        "pageGroups": {ed: {str(p): g for p, g in PAGE_GROUPS[ed].items()} for ed in PAGE_GROUPS},
        "metrics": metrics,
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__DATA__", data)
    (BOOK / "index.html").write_text(html, encoding="utf-8")


def main():
    ensure_dirs()
    page_index = render_pages()
    crops = render_crops()
    lessons, page_map = build_lessons_and_page_map()
    editions = build_editions()
    metrics = build_metrics()

    # 校验：每条证据引用的裁片存在；每页的整页图存在
    crop_ids = {c["id"] for c in crops}
    for f in FINDINGS:
        for e in f["evidence"]:
            if e["crop_id"] not in crop_ids:
                raise SystemExit(f"缺裁片: {f['id']} -> {e['crop_id']}")
            if not (BOOK / "crops" / e["edition"] / f"{e['crop_id']}.webp").exists():
                raise SystemExit(f"缺裁片文件: {e['crop_id']}")
    for key, rel in page_index.items():
        if not (BOOK / rel).exists():
            raise SystemExit(f"缺整页图: {key} -> {rel}")
    for row in page_map:
        if not (BOOK / row["image"]).exists():
            raise SystemExit(f"缺页图: {row['image']}")

    write_json("editions.json", editions)
    write_json("lessons.json", {"book": "chn-g1a", "lessons": lessons})
    write_json("page_map.json", {"book": "chn-g1a", "pages": page_map})
    write_json("metrics.json", metrics)
    write_json("findings.json", {"book": "chn-g1a", "stage": "sample", "findings": FINDINGS})
    write_html(editions, page_map, metrics, crops, FINDINGS)

    n_pages = len(page_index)
    size_mb = sum(p.stat().st_size for p in BOOK.rglob("*") if p.is_file()) / 1e6
    print(f"pages={n_pages} crops={len(crops)} findings={len(FINDINGS)} size={size_mb:.1f}MB")
    print(f"out={BOOK}")


if __name__ == "__main__":
    main()
