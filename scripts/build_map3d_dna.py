# -*- coding: utf-8 -*-
"""生成 output/web/map3d-dna.html —— map3d 的"DNA 双螺旋"原型

只做视觉原型，不改 map3d.html 本身、也不进 build_all 的交付清单：
- 数据直接复用 output/web/map3d.html 里已经烘好的那份 payload（同一份点、同一份先修边），
  不再重算一遍，避免两处口径跑偏。
- 布局（哪条链、绕几圈）在页面的 JS 里算，改参数不用重跑脚本。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根：不写死盘符，改目录名/换机器都不用改脚本
SRC = os.path.join(ROOT, "output", "web", "map3d-cone.html")
TPL = os.path.join(ROOT, "web", "templates", "map3d_dna.html")
OUT = os.path.join(ROOT, "output", "web", "map3d-dna.html")

text = open(SRC, encoding="utf-8").read()
key = "const DATA = "
i = text.index(key) + len(key)
payload, _ = json.JSONDecoder().raw_decode(text[i:])

tpl = open(TPL, encoding="utf-8").read()
html = tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)

st = payload["stats"]
print("点 %d（数学 %d / 语文 %d / 英语 %d）| 先修边 %d | 写出 %s (%d 字节)" % (
    len(payload["points"]), st["math"], st["chn"], st["en"], len(payload["pre"]),
    OUT, os.path.getsize(OUT)))
