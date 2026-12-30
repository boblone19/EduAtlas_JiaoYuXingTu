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
  anchors   [(课标 slug, 判据)]：判据拿**整条课标条目**（topic dict）判，判据里可取
            data.gradeLevel（ccss-math / ccss-ela）或 code 后缀（C3 只有编号没有正文）
  extras    额外允许的锚点池 slug（数学的预科大纲）
  allow_cn  是否允许挂 cn-hs 条目（数学保留为 0，其余科目不许）
"""

SUBJECTS = [
    {
        "subject": "Mathematics",
        "title": "Mathematics Grade 9-12",
        "topics": "topics_hs.json",
        "deps": "dependencies_hs.json",
        "prefix": "mtx_",
        "anchors": [("ccss-math", lambda t: (t.get("data") or {}).get("gradeLevel") == "High School")],
        "extras": ["ap-calculus-ab", "ap-calculus-bc", "ap-precalculus", "ib-math-aa-hl",
                   # D-779：14–18 岁锚点池补三份（统计/概率、英国 A-Level 主线、安大略 G12）
                   "ap-statistics", "uk-a-level-maths", "on-math-g12"],
        "allow_cn": True,
    },
    {
        "subject": "English",
        "title": "English Grade 9-12",
        "topics": "topics_hs_english.json",
        "deps": "dependencies_hs_english.json",
        "prefix": "mtx_en_",
        "anchors": [("ccss-ela", lambda t: (t.get("data") or {}).get("gradeLevel") in ("9-10", "11-12"))],
        "extras": [],
        "allow_cn": False,
    },
    {
        # C3 在缓存里只存编号、没有条目正文（textIncluded=false），所以学段只能按编号
        # 后缀判：C3 的 K-2 / 3-5 / 6-8 / 9-12 四档直接写在 code 末尾。
        "subject": "History",
        "title": "History Grade 9-12",
        "topics": "topics_hs_history.json",
        "deps": "dependencies_hs_history.json",
        "prefix": "mtx_hist_",
        "anchors": [("c3-social-studies", lambda t: t["code"].endswith("9-12"))],
        "extras": [],
        "allow_cn": False,
        # C3 是「社会科」总框架，9-12 档 131 条里含 Civ / Eco / Psy / Soc / Anth。
        # 历史只该为 D1（探究）与 D2.His 负责，其余族在别的科目里，不算本层缺口。
        "code_families": ("D1.", "D2.His."),
    },
    {
        "subject": "Geography",
        "title": "Geography Grade 9-12",
        "topics": "topics_hs_geography.json",
        "deps": "dependencies_hs_geography.json",
        "prefix": "mtx_geo_",
        "anchors": [("c3-social-studies", lambda t: t["code"].endswith("9-12"))],
        "extras": [],
        "allow_cn": False,
        "code_families": ("D2.Geo.",),
    },
    {
        # 物理/化学/生物在上游同属 Science 一科（560 条，最深 14 岁），所以三条登记
        # 共用 subject="Science"，各自一对文件与前缀；合并层按 subject 汇总。
        # 锚点只能来自预科池：Marble 的科学课标止于初中（NGSS K-5/MS、UK NC 到 KS3、
        # ACARA 到 6 年级、安大略科学与技术到 G8），高中段无码可挂（D-359）。
        "subject": "Science",
        "title": "Physics Grade 9-12",
        "topics": "topics_hs_physics.json",
        "deps": "dependencies_hs_physics.json",
        "prefix": "mtx_phy_",
        "anchors": [],
        "extras": ["ap-physics-1", "ap-physics-2"],
        "allow_cn": False,
    },
    {
        # 化学与物理同属上游 Science；锚点来自 AP Chemistry（U1-U9）的预科池（D-348）。
        # 新增域 Chemical Reactions：反应、动力学、平衡、酸碱、电化学在上游小学口径里
        # 只能塞进 Matter & Materials，会让盘上的族标签说谎。
        "subject": "Science",
        "title": "Chemistry Grade 9-12",
        "topics": "topics_hs_chemistry.json",
        "deps": "dependencies_hs_chemistry.json",
        "prefix": "mtx_chm_",
        "anchors": [],
        "extras": ["ap-chemistry"],
        "allow_cn": False,
    },
    {
        # 生物与理化同属上游 Science；锚点来自 AP Biology（U1-U8）的预科池（D-354）。
        # domain 全部复用上游既有域，生物不需要新增域。
        "subject": "Science",
        "title": "Biology Grade 9-12",
        "topics": "topics_hs_biology.json",
        "deps": "dependencies_hs_biology.json",
        "prefix": "mtx_bio_",
        "anchors": [],
        "extras": ["ap-biology"],
        "allow_cn": False,
    },
    {
        # 计算（D-355）：上游 Computing 52 条最深 13 岁，高中锚点同样只能来自预科池。
        # 与理科不同，这一科的 subject 就是上游的 "Computing"。
        # 43 条主题把 AP CSA（U1-U10，29 码）与 AP CSP（U1-U5，15 码）全部认领。
        "subject": "Computing",
        "title": "Computing Grade 9-12",
        "topics": "topics_hs_computing.json",
        "deps": "dependencies_hs_computing.json",
        "prefix": "mtx_cs_",
        "anchors": [],
        "extras": ["ap-cs-a", "ap-cs-principles"],
        "allow_cn": False,
    },
]