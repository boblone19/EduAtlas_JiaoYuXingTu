# -*- coding: utf-8 -*-
"""写"跳转壳"页：旧地址留一张 0 秒跳转，避免书签 / 旧标签页 404。

D-152 起 `map3d.html`（人教版单盘）与 `map3d-marble.html`（Marble 单盘）
真身挪进 `output/web/_legacy/`，原地址只留跳转壳，统一跳 `map3d-pair.html`。
"""
import io
import os


def write_stub(path, url, text, title="页面已并入教育星图"):
    """path：跳转壳落点；url：相对当前目录的目标页；text：页面上那句话。"""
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
        '</div></body></html>' % (title, url, text, url, url))
    return path
