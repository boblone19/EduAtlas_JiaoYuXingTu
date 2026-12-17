"""从 interactive-teaching 技能里抽出「转盘」这一件器材，落到项目的 web/vendor/。

只抽真正用到的部分：
- web/vendor/spinner.js   svgEl + GEO_RAD / geoAt / geoMod / geoPath + GEO_SPIN + spinner
- web/vendor/spinner.css  spinner 用到的样式（颜色写死；只在 .spin-board 里给 --ink/--surface/--metal，
                         不往页面的 :root 里塞变量）

用法
    python scripts/vendor_spinner.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SK = (Path.home() / "AppData/Local/DoubaoWork/User Data/Default/.doubaowork"
      / "agent_mode/workspace/.skills/interactive-teaching/references/assets")
OUT = ROOT / "web" / "vendor"

JS_HEAD = """/* spinner：转盘器材（只抽了这一个器材，随页面内联）
 *
 * 来源：interactive-teaching 技能 references/assets 下的
 *   components.js 的 svgEl / instruments/geometry.js 的 GEO_RAD、geoAt、geoMod、geoPath、GEO_SPIN、spinner
 * 只在内联了它的页面里用（当前仅数学五上「可能性」单元）。
 * 技能的 geometry.js 里其余 700 多行（圆、圆锥、旋转、树状图）与 art.js 材质库都没带。
 * 不依赖第三方库（d3 / p5 / three 均未用到），不用附第三方许可。
 * 生成：python scripts/vendor_spinner.py（不要手改本文件）
 */

"""

CSS = """/* spinner 用到的样式（从技能 base.css 摘出）
 * 技能的原值是给 1080 高白板投影用的，这里按 520px 画布缩了一档；
 * 变量只在 .spin-board 里给，不碰页面自己的 :root。 */
.spin-board { --ink: #23272E; --surface: #FFFFFF; --metal: #D5DBE2; }
.bd-ink { fill: none; stroke: #23272E; stroke-width: 2.4px; stroke-linejoin: round; }
.bd-label {
  font: 600 15px "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  paint-order: stroke; stroke: #FFFFFF; stroke-width: 5px; stroke-linejoin: round; fill: #1F2D3D;
}
.nm-flat { stroke: none; }   /* 图中名称不带白边，靠位置避开线条 */
.nm-spin-red { fill: #E5483A; } .nm-spin-yellow { fill: #F6D33C; }
.nm-spin-green { fill: #3E9F52; } .nm-spin-blue { fill: #3B95DB; }
.nm-spin-off { fill-opacity: 0.3; }
.nm-needle { fill: #23272E; stroke: #FFFFFF; stroke-width: 3px; stroke-linejoin: round; }
.nm-hub { fill: #D5DBE2; stroke: #23272E; stroke-width: 2px; }
.bd-fill-cat-1 { fill: #B2DDFF; stroke: #2D55B2; stroke-width: 2px; }
.bd-fill-cat-2 { fill: #FFDAB0; stroke: #C2410C; stroke-width: 2px; }
.bd-fill-cat-3 { fill: #C8ECC4; stroke: #3E7A34; stroke-width: 2px; }
.bd-fill-cat-4 { fill: #E4D3F5; stroke: #7B4FA8; stroke-width: 2px; }
.bd-fill-cat-5 { fill: #FBE3A2; stroke: #A16207; stroke-width: 2px; }
.bd-fill-cat-6 { fill: #F7CCD6; stroke: #B33A5B; stroke-width: 2px; }
"""


def cut(text: str, start: str, end_marker: str, inclusive_end: str = "\n}\n") -> str:
    i = text.index(start)
    j = text.index(end_marker, i)
    k = text.index(inclusive_end, j) + len(inclusive_end)
    return text[i:k].rstrip() + "\n"


def grab_line(text: str, needle: str) -> str:
    """取第一个以 needle 开头的整行（GEO_RAD / geoAt / geoMod / geoPath / GEO_SPIN 都是一行写完的）。"""
    for ln in text.splitlines():
        if ln.startswith(needle):
            return ln
    raise LookupError(f"技能里找不到 {needle!r}（素材改过？）")


def main() -> None:
    comp = (SK / "components.js").read_text(encoding="utf-8")
    geo = (SK / "instruments" / "geometry.js").read_text(encoding="utf-8")

    parts = [
        cut(comp, "function svgEl(", "function svgEl("),
        grab_line(geo, "var GEO_RAD") + "\n",
        grab_line(geo, "function geoAt(") + "\n",
        grab_line(geo, "function geoMod(") + "\n",
        grab_line(geo, "function geoPath(") + "\n",
        "/* ---------- 概率 ---------- */\n" + grab_line(geo, "var GEO_SPIN") + "\n",
        cut(geo, "function spinner(parent", "return { center: O, tip: tip"),
    ]
    js = JS_HEAD + "\n".join(parts)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spinner.js").write_text(js, encoding="utf-8")
    (OUT / "spinner.css").write_text(CSS, encoding="utf-8")

    print(f"-> web/vendor/spinner.js   {len(js) / 1024:.1f} KB")
    print(f"-> web/vendor/spinner.css  {len(CSS) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
