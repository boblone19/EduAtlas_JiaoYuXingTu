"""从 interactive-teaching 技能里抽出「长方体展开图」这一件器材，落到项目的 web/vendor/。

只抽真正用到的部分（不含 art.js 833 KB 的材质库、不含 components.js 的交互组件）：
- web/vendor/boxnet.js   svgEl + boxArea + NET_FACES/NET_EDGES + boxNetModel + boxNet
- web/vendor/boxnet.css  boxNet 用到的 11 条样式（颜色写死，不引全局变量，避免污染现有页面）

用法
    python scripts/vendor_boxnet.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SK = (Path.home() / "AppData/Local/DoubaoWork/User Data/Default/.doubaowork"
      / "agent_mode/workspace/.skills/interactive-teaching/references/assets")
OUT = ROOT / "web" / "vendor"

JS_HEAD = """/* boxNet：长方体展开图器材（只抽了这一个器材，随页面内联）
 *
 * 来源：interactive-teaching 技能 references/assets 下的
 *   components.js 的 svgEl / instruments/math.js 的 boxArea、NET_*、boxNetModel、boxNet
 * 只在内联了它的页面里用（当前仅数学五下「长方体和正方体」单元）。
 * 技能里的 art.js（833 KB 材质库）、canvas.js、其余器材都不需要，这里没有带。
 * 不依赖 vendor/ 下的第三方库（d3 / p5 / three 均未用到），不用附第三方许可。
 * 生成：python scripts/vendor_boxnet.py（不要手改本文件）
 */

"""

CSS = """/* boxNet 用到的样式（从技能 base.css 摘出，只留这 11 条）
 * 颜色和线宽写死：技能的原值是给 1080 高白板投影用的，这里按 520px 画布缩了一档；
 * 也不用 var(--…)，免得和页面自己的设计变量撞名。
 * 生成：python scripts/vendor_boxnet.py（不要手改） */

.bd-fill-subject { fill: #B2DDFF; stroke: #2D55B2; stroke-width: 2.4px; }
.bd-fill-observe { fill: #FFDAB0; stroke: #FE752D; stroke-width: 2.4px; }
.bd-fill-subject.bd-rcm-face-up { fill: #D9EEFF; }
.bd-fill-subject.bd-rcm-face-side { fill: #94BFEE; }
.bd-main { fill: none; stroke-width: 2.4px; stroke-linecap: round; stroke-linejoin: round; }
.bd-aux { fill: none; stroke-width: 1.8px; stroke-linecap: round; stroke-linejoin: round; }
.bd-ink { fill: none; stroke: #23272E; stroke-width: 2.4px; stroke-linecap: round; stroke-linejoin: round; }
.bd-thin { stroke-width: 1.5px; stroke-linejoin: round; }
.bd-dash { stroke-dasharray: 7px 5px; stroke-linecap: butt; }
.bd-observe { stroke: #FE752D; }
.bd-label {
  font: 600 15px "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  paint-order: stroke; stroke: #FFFFFF; stroke-width: 5px; stroke-linejoin: round; fill: #1F2D3D;
}
"""


def cut(text: str, start: str, end_marker: str, inclusive_end: str = "\n}\n") -> str:
    i = text.index(start)
    j = text.index(end_marker, i)
    k = text.index(inclusive_end, j) + len(inclusive_end)
    return text[i:k].rstrip() + "\n"


def main() -> None:
    comp = (SK / "components.js").read_text(encoding="utf-8")
    math = (SK / "instruments" / "math.js").read_text(encoding="utf-8")

    parts = [
        cut(comp, "function svgEl(", "function svgEl("),
        cut(math, "function boxArea(", "function boxArea("),
        "var NET_FACES = ['下', '上', '前', '后', '左', '右'];\n"
        "var NET_EDGES = ['下前', '下后', '下左', '下右', '上前', '上后', '上左', '上右', '前左', '前右', '后左', '后右'];\n",
        cut(math, "function boxNetModel(", "function boxNetModel("),
        cut(math, "function boxNet(parent", "return { ok: M.ok && !overlap"),
    ]
    js = JS_HEAD + "\n".join(parts)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "boxnet.js").write_text(js, encoding="utf-8")
    (OUT / "boxnet.css").write_text(CSS, encoding="utf-8")

    print(f"-> web/vendor/boxnet.js   {len(js) / 1024:.1f} KB")
    print(f"-> web/vendor/boxnet.css  {len(CSS) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
