# -*- coding: utf-8 -*-
"""Marble 高中扩展层的科目注册表（单一来源）。

校验（scripts/validate_marble_hs.py）、合并（scripts/build_marble_hs.py）与
星图（scripts/build_marble_galaxy.py 经 build_pair 读合并产物）都从这里取科目清单，
新增科目只改这一处 + 一对数据文件（D-344）。

字段
  subject   上游 topics.json 的 subject 值（也是扩展条目的 subject）
  title     终端输出用的标题
  topics / deps   data/marble_hs/ 下的文件名
  prefix    id 前缀；必须是 mt_ 之后可区分的一段，且以 mtx_ 开头（星图靠 mtx_ 认扩展层）
  anchors   [(课标 slug, 判据)]：本科目「高中段锚点」池
  extras    额外允许的锚点池 slug（数学的预科大纲）
  allow_cn  是否允许挂 cn-hs 条目（数学保留为 0，英语不许）
"""

SUBJECTS = [
    {
        "subject": "Mathematics",
        "title": "Mathematics Grade 9-12",
        "topics": "topics_hs.json",
        "deps": "dependencies_hs.json",
        "prefix": "mtx_",
        "anchors": [("ccss-math", lambda d: d.get("gradeLevel") == "High School")],
        "extras": ["ap-calculus-ab", "ap-calculus-bc", "ap-precalculus", "ib-math-aa-hl"],
        "allow_cn": True,
    },
    {
        "subject": "English",
        "title": "English Grade 9-12",
        "topics": "topics_hs_english.json",
        "deps": "dependencies_hs_english.json",
        "prefix": "mtx_en_",
        "anchors": [("ccss-ela", lambda d: d.get("gradeLevel") in ("9-10", "11-12"))],
        "extras": [],
        "allow_cn": False,
    },
]
