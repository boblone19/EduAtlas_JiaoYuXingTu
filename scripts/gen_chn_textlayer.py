"""语文教材「第一层：文本层」生成器。

把 PDF 的文本层抽成按页的结构化 JSON，供节页做「PDF 式不可见文本层」和站内分析使用。

为什么需要映射表：教材 PDF 的拼音用 HanyuXi 字体，带调字母被映射成普通大写 ASCII
（`hé` 抽出来是 `hR`、`lǜ` 抽出来是 `lC`）。这张表是从「拼音 span ↔ 汉字 span」位置配对
反推出来的（见 `_probe_pinyin2.py`），全册 6529/6671 个音节自洽，剩余的是无调音节与拼音字母表。
若换一套 PDF（不同版次/出版社）后自洽率明显下降，要先重跑探针校正映射，再信这份产物。

用法：
    python scripts/gen_chn_textlayer.py chn-g1b                # 全册
    python scripts/gen_chn_textlayer.py chn-g1b --only 6.3     # 只做一节（样板/验收）
    python scripts/gen_chn_textlayer.py chn-g1b --report       # 只打质量报告
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf
from pypinyin.pinyin_dict import pinyin_dict

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived" / "chn"
SEC = ROOT / "data" / "sections"
sys.path.insert(0, str(ROOT / "scripts"))
import gen_chn_pages as G  # noqa: E402  册配置（pdf / off / BOX）跟着页图生成器走，不另立一份

# ---- 教材 PDF 拼音字体的「大写 ASCII → 带调字母」映射 -------------------------------
# 一下全册（6519 个音节）反推所得；一上多出 V/B 两个码位（「女」nǚ、「lǜ」），
# 因为一上第 2 单元整册在教汉语拼音，ü 的四声另有字母卡。
PY_MAP = {
    "A": "ǎ", "B": "ǜ", "C": "ǜ", "D": "ě", "E": "ē", "F": "è", "G": "ǒ", "H": "ò",
    "I": "í", "J": "ǐ", "K": "ì", "L": "ǔ", "M": "ù", "O": "ū", "P": "ú",
    "Q": "ā", "R": "é", "S": "à", "T": "ō", "U": "ī", "V": "ǚ", "W": "á", "Y": "ó",
}

# 字母/韵母教学卡上的字（「b p m f」「ai ei ui」「ang eng ing ong」…），
# 它们不是音节，还原成带调字母反而更看不懂，一律按「字母」处理并保留原文。
PY_LETTERS = set("""
b p m f d t n l g k h j q x zh ch sh r z c s y w
a o e i u ü ai ei ui ao ou iu ie üe er an en in un ün
ang eng ing ong
ia iao ian iang iong
ua uo uai uan uang ueng üan
zhi chi shi ri zi ci si yi wu yu ye yue yuan yin yun ying
""".split())
PUNCT = "‘’“”'\"—–-.·、，。！？；：（）()《》〈〉…"
TONE2BASE = {
    "ā": "a", "á": "a", "ǎ": "a", "à": "a", "ē": "e", "é": "e", "ě": "e", "è": "e",
    "ī": "i", "í": "i", "ǐ": "i", "ì": "i", "ō": "o", "ó": "o", "ǒ": "o", "ò": "o",
    "ū": "u", "ú": "u", "ǔ": "u", "ù": "u", "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v",
    "ü": "v", "ń": "n", "ň": "n", "ǹ": "n", "ḿ": "m",
}


def base_of(s: str) -> str:
    return "".join(TONE2BASE.get(c, c) for c in s)


def tone_table() -> tuple[set[str], set[str]]:
    toned, plain = set(), set()
    for v in pinyin_dict.values():
        for s in re.split(r"[\s,]+", v):
            if not s:
                continue
            toned.add(s)
            plain.add(base_of(s))
    return toned, plain


TONED, PLAIN = tone_table()


def restore_pinyin(tok: str) -> str:
    return "".join(PY_MAP.get(c, c) if c.isupper() else c for c in tok)


def _split_py(tok: str) -> list[str]:
    return [p for p in re.split(r"[\s\u2002\u2003\t]+", tok) if p.strip()]


def _clean(p: str) -> str:
    return p.strip().strip(PUNCT).replace(":", "").replace("：", "")


def _part_state(p: str) -> str:
    """一个（已切开的）拼音片段属于哪类。顺序要紧：先认「是真音节」，再退到字母卡，
    否则「安 ān」这种音节会因为 an 也在韵母表里被当成字母卡，显示回乱码。"""
    p = _clean(p)
    if not p:
        return "skip"
    if p in PY_LETTERS:
        return "letter"                     # 无调字母/韵母卡（b p m f、ai ei ui）
    r = restore_pinyin(p)
    if r in TONED:
        return "ok"
    if r.endswith("r") and r[:-1] in TONED:
        return "ok"                         # 儿化音 huìr nǎr
    if base_of(r) in PLAIN and re.fullmatch(r"[a-zvāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]+", r):
        return "plain"                      # 合法音节但书上没标调
    if base_of(r) in PY_LETTERS:
        return "letter"                     # 带调韵母卡：uài、ǚn 之类
    if re.fullmatch(r"[a-zA-Z]{1,2}", p):
        return "letter"                     # 声母、单字母
    return "bad"


def py_state(tok: str) -> str:
    """整段拼音的状态。一格拼音常常挤了多个音节（「lún chuán」），先拆再分别判。

    ok 有音节 / plain 无调音节 / letter 字母表 / bad 认不出（映射表要修）
    """
    parts = _split_py(tok)
    if not parts:
        return "skip"
    states = [_part_state(p) for p in parts]
    if "bad" in states:
        return "bad"
    if any(s == "ok" for s in states):
        return "ok"
    if any(s == "plain" for s in states):
        return "plain"
    return "letter"


def restore_text(tok: str) -> str:
    """还原整段拼音；字母表部分保留原文（b p m f 还原了反而看不懂）。"""
    parts = _split_py(tok)
    if not parts:
        return tok
    out = []
    for p in parts:
        out.append(p if _part_state(p) == "letter" else restore_pinyin(p))
    return " ".join(out)


# ---- 版面分类 ---------------------------------------------------------------------
def guess_kind(font: str, size: float, text: str, box: tuple[float, ...], page_w: float) -> str:
    t = text.strip()
    if not t:
        return "skip"
    if "SimSun" in font and size >= 16 and len(t) > 12:
        return "watermark"      # 页脚那行「仅供个人学习使用…」
    # 页码：贴底边的纯数字（box 是这个 span 自己的 bbox，box[1] 即它的 y0）。
    # 四下版式的页码是 CenturyGothic 12pt、y0=680.1，正好压在裁切底边（680）上，
    # 所以别把 size 卡在 13 以下、也别拿裁切框去比——放宽到 16 并只看 span 的 y0。
    if re.fullmatch(r"\d{1,3}", t) and size <= 16 and box[1] > 650:
        return "folio"          # 页码
    if "HanyuXi" in font:
        return "pinyin"
    if size >= 20:
        return "title"          # 课时号 / 大标题数字
    if "Futura" in font or "Century" in font:
        return "label"
    if size <= 11.2:
        return "note"           # 脚注、旁注、图注
    return "text"


def build_page(page: pymupdf.Page, pdf_no: int, printed: int | None,
               box: tuple[float, float, float, float]) -> dict:
    """逐 span 取字 → 按视觉行聚类。

    教材 PDF 是逐字定位的，`get_text("dict")` 里一个汉字就是一个 line；不聚类的话
    一页会碎成一百四十多「行」，既没法按句读，文本层也没法整行选中。
    这里按 y0 聚类（阈值随字号走），行内按 x 排，再把 bbox 折算成相对页宽高的比例。
    """
    bw, bh = box[2] - box[0], box[3] - box[1]
    raw = []
    for b in page.get_text("rawdict")["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            for s in ln["spans"]:
                t = "".join(c["c"] for c in s.get("chars", []))
                if not t.strip():
                    continue
                x0, y0, x1, y1 = s["bbox"]
                if y1 < box[1] - 2 or y0 > box[3] + 2:
                    continue
                kind = guess_kind(s["font"], s["size"], t, s["bbox"], bw)
                if kind == "skip" or kind == "watermark":
                    continue
                run = {
                    "t": t, "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                    "size": float(s["size"]),
                    "k": kind,
                    "f": "py" if "HanyuXi" in s["font"] else
                         ("kai" if "FZKTRJK" in s["font"] else
                          "song" if "FZFSK" in s["font"] or "SimSun" in s["font"] else "sans"),
                }
                # 逐字位置：rawdict 里每个字符都有自己的 bbox，中文排版会把标点压成半格、
                # 把引号挤进行内，只有拿到字符级坐标，标点多的行才不会越往右越偏。
                chs = s.get("chars") or []
                if len(chs) == len(t) and len(t) >= 2:
                    run["chars"] = [(c["c"], c["bbox"]) for c in chs]
                if kind == "pinyin":
                    run["p"] = restore_text(t.strip())
                    run["ps"] = py_state(t.strip())
                raw.append(run)

    # 按视觉行聚类：同一行的字 y0 几乎相同，行间距按字号 0.55 倍容差
    raw.sort(key=lambda r: (r["y0"], r["x0"]))

    def _touch(row, r):
        """r 跟这一行在横向上是不是挨着（中间没有栏间白）。"""
        rx0 = min(q["x0"] for q in row)
        rx1 = max(q["x1"] for q in row)
        if r["x0"] > rx1:
            gap = r["x0"] - rx1
        elif r["x1"] < rx0:
            gap = rx0 - r["x1"]
        else:
            gap = -1.0
        return gap <= 0.5 * max(r["size"], row[0]["size"])

    rows: list[list[dict]] = []
    for r in raw:
        hit = None
        for row in rows:
            ref = row[0]
            tol = max(3.2, 0.55 * max(ref["size"], r["size"]))
            # 同行要求字号基本一致。旁批是页边小字（0.019）配正文（0.025），放宽到
            # 0.6~1.7 会把它并进正文行，读出来就是「准备往旁边倒去。图中的老屋“等等」。
            sr = (ref["size"] / r["size"]) if r["size"] else 1.0
            if abs(r["y0"] - ref["y0"]) > tol:
                continue
            # 差一档字号的 span 有两种：贴在同一行里的（上标①②、行内小字说明、标题下的
            # 「[唐] 白居易」）要并；隔着栏间白、而且一边是页边旁注一边是正文的，就是两栏，
            # 并起来会把旁批塞进句子中间——五下《我的朋友容容》「容容总是搬着椅子，爬」
            # +「写了容容的动作，」+「上去，踮起脚」。所以 0.90~1.11 之外还要求
            # 「一边 note、一边不是 note」且横向不挨着，两个条件缺一不可。
            if not (0.90 <= sr <= 1.11):
                kinds = {q["k"] for q in row}
                mixed = ("note" in kinds) != (r["k"] == "note")
                if mixed and not _touch(row, r):
                    continue
            if 0.85 <= sr <= 1.18:
                hit = row
                break
        if hit is None:
            rows.append([r])
        else:
            hit.append(r)

    lines = []
    for row in rows:
        row.sort(key=lambda r: r["x0"])
        x0 = min(r["x0"] for r in row)
        y0 = min(r["y0"] for r in row)
        x1 = max(r["x1"] for r in row)
        y1 = max(r["y1"] for r in row)
        # 单字的 bbox 只包字形，不含教材正文里那点字距；逐字按 bbox 摆，一行四十字
        # 累积下来行末要短一大截（页面上的表现就是字挤在一堆、整行对不上）。
        # 这里把每个字的宽度换成「到下一个字的距离」——即含字距的实际占位。
        # 含字距的占位宽只给正文用：拼音/标题/旁注在 PDF 里本来就是紧排的，
        # 换成「到下一段」的距离会把框撑大，页面上的 fit() 便不再收窄，
        # 系统字体比教材拼音宽出来的那点就会压到相邻音节上（6.3 荷叶圆圆一度叠字）。
        # 中高年级正文在 PDF 里常常是「整行一个 span」（一年级拼音教材才是逐字 span）。
        # 整行丢给浏览器排版，每个字落在哪儿由系统字体的字宽决定，跟教材的等宽排布
        # 差一点点，一行三十多字就攒成半字偏差（六上《草原》整段看着像叠字）。
        # 教材正文是等宽排布，所以按字符数把这一行的占位等分、逐字定位，
        # 精度就回到「单字」这一级。拼音/标题/旁注在 PDF 里本来就是逐段紧排，不拆。
        spread = []
        for r in row:
            n = len(r["t"])
            chs = r.get("chars")
            if r["k"] == "text" and chs and n >= 4:
                for ch, cb in chs:
                    q = {k: v for k, v in r.items() if k != "chars"}
                    q["t"] = ch
                    q["x0"] = cb[0]
                    q["x1"] = cb[2]
                    spread.append(q)
            elif r["k"] == "text" and n >= 4:
                # 兜底：拿不到字符级坐标时按字数等分这一行的占位（教材正文等宽排布）
                step = (r["x1"] - r["x0"]) / n
                for i, ch in enumerate(r["t"]):
                    q = dict(r)
                    q["t"] = ch
                    q["x0"] = r["x0"] + i * step
                    q["x1"] = q["x0"] + step * 0.98
                    spread.append(q)
            else:
                spread.append(r)
        row = spread
        # 拼音 run 靠「贴着它的那个字」找宿主。整行只有旁注/页面元素时，底下没有字给它贴：
        # 五下 78 页「踮」的 diǎn 落在上一行旁批的 y 上，被并进旁批行，把行宽从 0.175
        # 撑到 0.558，于是旁批行「够宽不像小字」，判据认不出它，排成 34px 生字行。
        # 这类孤儿拼音直接丢掉（宁缺：真丢了只是少一个注音，留着会毁掉整行分类）。
        if any(r["k"] == "note" for r in row) and \
                all(r["k"] in ("note", "pinyin", "folio") for r in row):
            row = [r for r in row if r["k"] != "pinyin"]
            if not row:
                continue
            # 丢掉孤儿拼音之后必须重算这一行的框：x0/x1 是丢之前算的，那个拼音的框
            # 一直伸到正文栏（五下 p80 旁批行 w 0.175 → 0.413 / 0.873），旁批行
            # 「够宽不像小字」，`_small` 的 w<=0.30 认不出它，折行也接不成一串。
            x0 = min(r["x0"] for r in row)
            y0 = min(r["y0"] for r in row)
            x1 = max(r["x1"] for r in row)
            y1 = max(r["y1"] for r in row)
        for i, r in enumerate(row):
            nxt = row[i + 1]["x0"] if i + 1 < len(row) else x1
            own = r["x1"] - r["x0"]
            # 行内大间隙（双栏并到一行：左栏诗句 + 右栏注释、栏间空白、图注与正文同基线）
            # 不能拿「到下一个字的距离」当占位：那样一个三字词的框会横跨整栏，
            # 页面上的 fit() 便把这几个字拉平铺满，和右栏注释压在一起（九上《沁园春·雪》
            # 注释一团）。间隙超过 3 个字就退回自己的 bbox 宽，各段各就各位。
            if nxt - r["x0"] > max(3.0 * r["size"], own * 1.8):
                r["adv"] = own
            else:
                r["adv"] = max(nxt - r["x0"], own * 0.5)
        runs = [{
            "t": r["t"],
            "x": round((r["x0"] - box[0]) / bw, 4),
            "y": round((r["y0"] - box[1]) / bh, 4),
            "w": round((r["adv"] if r["k"] == "text" else (r["x1"] - r["x0"])) / bw, 4),
            "h": round((r["y1"] - r["y0"]) / bh, 4),
            "s": round(r["size"] / bh, 4),
            # 字号另有「按页宽」的一份：汉字宽度就是字号，而教材页 521.6×737 高宽比 1.41，
            # 若只给「相对页高」的 size，页面按高度算字号会比按宽度算的框大 36%，
            # 渲染出来整行被横向压扁（cqh 的坑）。所以宽度口径单独存一份。
            "sw": round(r["size"] / bw, 4),
            "k": r["k"],
            "f": r["f"],
            **({"p": r["p"], "ps": r["ps"]} if "p" in r else {}),
        } for r in row]
        lines.append({"x": round((x0 - box[0]) / bw, 4), "y": round((y0 - box[1]) / bh, 4),
                      "w": round((x1 - x0) / bw, 4), "h": round((y1 - y0) / bh, 4),
                      "runs": runs})
    lines.sort(key=lambda l: (round(l["y"], 3), l["x"]))
    return {"pdf": pdf_no + 1, "printed": printed, "lines": lines}


def text_of_page(pg: dict) -> str:
    out = []
    for ln in pg["lines"]:
        seg = "".join(r["t"] for r in ln["runs"] if r["k"] != "pinyin").strip()
        if seg:
            out.append(seg)
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--only", default="", help="只做这一节，如 6.3")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    book = args.book
    if book not in G.BOOKS:
        sys.exit(f"gen_chn_pages.py 的 BOOKS 里没有 {book}，先补册配置")
    conf = G.BOOKS[book]
    pdf_path = G.RAW_PRIM / conf["pdf"] if (G.RAW_PRIM / conf["pdf"]).exists() else G.RAW_JR / conf["pdf"]
    off = int(conf["off"])
    box = tuple(conf.get("box", G.BOX))
    print(f"{book}: {pdf_path.name} off={off} box={box}")

    sec = json.loads((SEC / f"{book}.json").read_text(encoding="utf-8"))
    sections = sec["sections"]
    if args.only:
        sections = [s for s in sections if s["no"] == args.only]
        if not sections:
            sys.exit(f"没有这一节：{args.only}")

    pdf = pymupdf.open(pdf_path)
    out_dir = DER / book
    out_dir.mkdir(parents=True, exist_ok=True)
    tp = out_dir / "pages_text.json"
    store = json.loads(tp.read_text(encoding="utf-8")) if tp.exists() else {"book": book, "pages": {}}

    stat = Counter()
    for s in sections:
        # 页号从 blocks 里那几张整页图的 alt（「教材第 66 页」）取，section 本身不带 pages
        pages = []
        for blk in s.get("blocks", []):
            m = re.search(r"第\s*(\d+)\s*页", (blk.get("alt") or "") + " " + (blk.get("cap") or ""))
            if blk.get("kind") == "fig" and m:
                pages.append(int(m.group(1)))
        for printed in pages:
            pdf_no = printed + off - 1
            pg = build_page(pdf[pdf_no], pdf_no, printed, box)
            store["pages"][str(printed)] = pg
            stat["pages"] += 1
            for ln in pg["lines"]:
                for r in ln["runs"]:
                    stat["run_" + r["k"]] += 1
                    if r["k"] == "pinyin":
                        stat["py_" + r["ps"]] += 1

    store["book"] = book
    store["pdf"] = str(pdf_path.relative_to(ROOT)).replace("\\", "/")
    store["off"] = off
    store["box"] = list(box)
    tp.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
    print("写出", tp.relative_to(ROOT), f"（{len(store['pages'])} 页）")

    # 顺带出一份纯文本：站内检索、字频/识字量统计、AI 分析都直接吃这个，不必再解析 JSON
    txt = out_dir / "book_text.txt"
    chunks = []
    for pno in sorted(store["pages"], key=lambda x: int(x)):
        pg = store["pages"][pno]
        lines = []
        for ln in pg["lines"]:
            seg = "".join(r["t"] for r in ln["runs"] if r["k"] != "pinyin").strip()
            if seg:
                lines.append(seg)
        chunks.append(f"=== 印刷第 {pno} 页（PDF 第 {pg.get('pdf')} 页） ===\n" + "\n".join(lines))
    txt.write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
    print("写出", txt.relative_to(ROOT), f"（{txt.stat().st_size // 1024} KB）")

    print(dict(sorted(stat.items())))
    bad = [(k, v) for k, v in stat.items() if k.startswith("py_bad")]
    if bad:
        print("!! 有无法还原的拼音", bad)


if __name__ == "__main__":
    main()
