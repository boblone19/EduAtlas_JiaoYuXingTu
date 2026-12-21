# -*- coding: utf-8 -*-
"""写"跳转壳"页：0 秒跳转，留一张给人看"这个旧地址去哪里了"。

D-152：`map3d.html` / `map3d-marble.html` 真身挪进 `output/web/_legacy/`，原地址留壳。
D-154：壳也从 `output/web/` 根上撤下来了 —— 它们现在落在 `output/web/_legacy/_redirects/`，
**原地址不再存在（404），壳只作为"旧地址映射表"的存档**。
为什么不放在 `_legacy/` 根上：`_legacy/map3d.html` 是真正的单盘存档页，
再放一个同名壳会把它覆盖掉。

壳里的链接要按它自己的位置写（在 `_legacy/_redirects/` 里，指向站内页面就是 `../../xxx.html`）。
"""
import io
import os

# 所有壳统一落在这里，跟"真身存档"分开
STUB_DIR = os.path.join("output", "web", "_legacy", "_redirects")


def write_stub(path, url, text, title="页面已并入教育星图", label=None):
    """path：壳的落点；url：相对壳自身所在目录的目标页；text：页面上那句话；
    label：链接文案，默认就用 url（壳在子目录里，url 带 ../，当文案不好看）。"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8").write(
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<title>%s</title>'
        '<meta http-equiv="refresh" content="0;url=%s">'
        '<style>html,body{height:100%%;margin:0;background:#05070f;color:#9fb6e8;'
        'font:14px/1.8 "PingFang SC","Microsoft YaHei",system-ui;display:grid;'
        'place-items:center;text-align:center}a{color:#7fc0ff}</style></head><body><div>'
        '<p>%s，正在跳转……</p>'
        '<p><a href="%s">手动进入 %s</a></p>'
        '</div></body></html>' % (title, url, text, url, label or url))
    return path
