"""从语文教材 PDF 里单独抠出插图（示意图 / 地图 / 图表 / 配图）。

教材 PDF 不是一堆扫描图：每页的插图是**独立的嵌入图像对象**，带精确 bbox。
所以「整页扫描图里看不出哪块是图」这个前提其实是错的——图本来就能单独拿出来。

用法：
    python scripts/chn_figs.py chn-g1a              # 全书
    python scripts/chn_figs.py chn-g1a --pages 11,12
    python scripts/chn_figs.py chn-g1a --dry        # 只统计不写盘

产物：
    output/web/prim/chn/<book>/img/<book>-p<页>-<n>.webp
    data/derived/chn/<book>/page_figs.json  → {pages: {页码: [{file,w,h,x0,y0,x1,y1}]}}
"""
import json
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageStat

ROOT = Path(r"E:\Github\EduAtlas_JiaoYuXingTu")
JPAGE = ROOT / "data" / "sections"

SCALE = 3.0          # 渲染倍率：bbox 单位是 pt，3x ≈ 216dpi，网页够用
MIN_W, MIN_H = 55, 45    # 小于这个的是装饰点、页眉小图标
MIN_AREA = 0.055      # 占版心面积比：再小就是边角料
MAX_AREA = 0.82       # 接近整页的是背景/整页图，不是插图
EDGE_BAND = 0.34      # 字只压在框边一条带里（占框高不到这个比例）就当图注/条带裁掉
MID_TEXT = 0.10       # 字穿在图中部时，字面积占比低于它算「字是画面元素」
MID_CHARS = 20        # 中部文字超过这么多字就当成页面底图，不是插图
SMALL_H = 0.045       # 行高/页高 低于它算正文字号（正文 0.025、注音 0.012、教材大字 0.06+）
MIN_SMALL = 6         # 框内正文字号的字超过这么多，就是「文字被烧进了图」（保字口径，见下）
MIN_STD = 6.0         # 灰度标准差低于它就是纸底纹理/纯色块，不是插图
TOL = 0.6             # 黑名单坐标容差（pt）

# 18 册全部改「原页即正文」：节页正文取 data/sections 的块，原页整页图当主视图，
# 页图（fig-p<页>-<序>.webp）没有任何页面引用。2026-12-28 用户拍板分两批清退：
# 三–六年级 263 张 / 17 MB（D-653）、一～二年级 201 张 / 11.5 MB（D-656）。
# 名单已满 18 册，盘上一张 fig-p 都不剩；下面的抠图逻辑只剩历史意义，别再跑。
RETIRED = {"chn-g1a", "chn-g1b", "chn-g2a", "chn-g2b",
           "chn-g3a", "chn-g3b", "chn-g4a", "chn-g4b",
           "chn-g5a", "chn-g5b", "chn-g6a", "chn-g6b"}


def is_blank(img) -> bool:
    """几乎纯色的一片（纸底、纯色块）。只拦这一类，浅底花纹边框走黑名单。

    试过用「近白像素占比」兜底浅底花纹边框，但白底真插图（太阳笑脸、螳螂、
    手指人、雪花剪纸）也是近白铺底，直接误杀 70 张里的三十多张，所以撤了。
    """
    return ImageStat.Stat(img.convert("L")).stddev[0] < MIN_STD


def load_blocklist(book: str) -> dict:
    """人工确认的装饰件：{页码: [(x0,y0), ...]}，坐标容差 TOL pt。"""
    path = ROOT / "data" / "derived" / "chn" / "_fig_blocklist.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8")).get(book, {})
    return {int(k): [tuple(v) for v in vs] for k, vs in raw.items()}


def blocked(bl: dict, pno: int, clip) -> bool:
    for x0, y0 in bl.get(pno, []):
        if abs(clip.x0 - x0) <= TOL and abs(clip.y0 - y0) <= TOL:
            return True
    return False


def book_dir(book: str) -> Path:
    if book.startswith("chn-g") and book[5] in "123456":
        return ROOT / "output" / "web" / "prim" / "chn" / book
    return ROOT / "output" / "web" / "jr" / "chn" / book


def main(argv):
    book = argv[1]
    if book in RETIRED:
        print(f"{book}: 语文全 18 册已改「原页即正文」（节级 no_figs），正文插图不再由页图承担，"
              "fig-p*.webp 已全部退役——不要重跑，否则会把图又抠回来（见 D-653 / D-656）。")
        return
    only, dry = set(), "--dry" in argv
    if "--pages" in argv:
        only = {int(x) for x in argv[argv.index("--pages") + 1].split(",") if x.strip()}

    meta = json.loads((ROOT / "data" / "derived" / "chn" / book / "pages_text.json").read_text(encoding="utf-8"))
    pdf_path = ROOT / meta["pdf"]
    off = meta["off"]
    box = meta["box"]                      # 版心 [x0,y0,x1,y1]
    page_area = (box[2] - box[0]) * (box[3] - box[1])

    doc = fitz.open(pdf_path)
    out_dir = book_dir(book) / "img"
    bl = load_blocklist(book)
    pages = {}
    kept = skipped = 0

    for pno in sorted(int(k) for k in meta["pages"]):
        if only and pno not in only:
            continue
        page = doc[pno + off - 1]
        items = []
        for im in page.get_images(full=True):
            try:
                bb = page.get_image_bbox(im)
            except Exception:
                continue
            w, h = bb.x1 - bb.x0, bb.y1 - bb.y0
            if w < MIN_W or h < MIN_H:
                skipped += 1
                continue
            ratio = (w * h) / page_area
            if ratio < MIN_AREA or ratio > MAX_AREA:
                skipped += 1
                continue
            clip = fitz.Rect(max(bb.x0, box[0] - 8), max(bb.y0, box[1] - 8),
                             min(bb.x1, box[2] + 8), min(bb.y1, box[3] + 8))
            if clip.is_empty:
                skipped += 1
                continue
            if blocked(bl, pno, clip):
                skipped += 1
                continue
            # 教材 PDF 是「底图 + 文字层」叠出来的，图像对象里可能已经烧进印好的字。
            #   ① 框里没字 → 纯插图，整块留；
            #   ② 字只压在框的一条边带上（图注、生字条带、右侧正文列、页脚水印）→ 把带裁掉；
            #   ③ 字铺在框的中段 → 页面底图/整段文字烧进图，裁出来只会和正文重复，丢掉。
            words = page.get_text("words", clip=clip)
            if words:
                x0, x1 = clip.x0, clip.x1
                y0, y1 = clip.y0, clip.y1
                # 先按水平方向裁，再按垂直方向裁——两个方向要分开算。
                # 一上的《月儿弯弯》把正文竖排在插图右侧：那列字既在右带、末尾几个又落在下带，
                # 一次把四条带都算进去，上下裁剪会互相吃掉（y0 越过 y1），好图被当成空框丢掉。
                bandx = clip.width * EDGE_BAND
                leftw = [w for w in words if w[2] <= x0 + bandx]
                rightw = [w for w in words if w[0] >= x1 - bandx]
                others = [w for w in words if id(w) not in {id(v) for v in leftw + rightw}]
                if not others:                     # 字全挤在左右某一侧（或两侧都有）
                    if leftw:
                        x0 = max(w[2] for w in leftw) + 22
                    if rightw:
                        x1 = min(w[0] for w in rightw) - 22
                inner = [w for w in words if w[0] >= x0 - 0.5 and w[2] <= x1 + 0.5]
                band = clip.height * EDGE_BAND
                topw = [w for w in inner if w[3] <= y0 + band]
                botw = [w for w in inner if w[1] >= y1 - band]
                rest = [w for w in inner if id(w) not in {id(v) for v in topw + botw}]
                if not rest:                       # 留下来的字全在上下两条带里
                    if topw:
                        y0 = max(w[3] for w in topw) + 22
                    if botw:
                        y1 = min(w[1] for w in botw) - 22
                if x0 >= x1 - 10 or y0 >= y1 - 10:  # 裁到没有了
                    skipped += 1
                    continue
                clip = fitz.Rect(x0, y0, x1, y1)
                # 裁完之后，框里还压着的字还剩哪些
                midw = [w for w in words if w[0] >= x0 - 0.5 and w[2] <= x1 + 0.5
                        and w[1] >= y0 - 0.5 and w[3] <= y1 + 0.5]
                if midw:
                    # 少数插图把大字当画面元素（1.3 那三个孩子身上的「口耳目手足」），
                    # 这种字是几个孤零零的大字；页面底图压过来的是成段正文。
                    nchar = sum(len(w[4]) for w in midw)
                    ink = sum(max(0.0, w[2] - w[0]) * max(0.0, w[3] - w[1]) for w in midw)
                    if nchar > MID_CHARS or ink / max(1.0, (clip.x1 - clip.x0) * clip.height) > MID_TEXT:
                        skipped += 1
                        continue
                    # 「保字」口径（2026-12-26 用户拍板）：图里已经烧进去的正文/诗句/注释，
                    # 文本层同样抽得到、正文里已经排了一遍，再留这张图就是同一段字印两次。
                    # 正文字号的字（不是上面那种画面里的散落大字）只要够一行，就让位给文字，
                    # 这张图不进正文——要看原版式还有节页底部「对照教材原页」的整页图。
                    small = [w for w in midw if (w[3] - w[1]) / page.rect.height < SMALL_H]
                    if sum(len(w[4]) for w in small) >= MIN_SMALL:
                        skipped += 1
                        continue
                if clip.height < MIN_H or (clip.x1 - clip.x0) < MIN_W:
                    skipped += 1
                    continue
                ratio = ((clip.x1 - clip.x0) * clip.height) / page_area
                if ratio < MIN_AREA:
                    skipped += 1
                    continue
            items.append({"clip": clip, "ratio": ratio})
        if not items:
            continue
        items.sort(key=lambda d: (round(d["clip"].y0, 1), d["clip"].x0))
        # 同一幅插画在 PDF 里常挂着两个图像对象：整块一个，下沿再重复一个窄条
        # （一上 0.1《我是中国人》整幅 1452px 高，下面又贴一条 221px 的同宽度带），
        # 或者干脆同 bbox 再嵌一遍。不除就是「大图 + 底下又露一截」的重复。
        dedup = []
        for it in items:
            c = it["clip"]
            dup = False
            for k in dedup:
                d = k["clip"]
                if (abs(c.x0 - d.x0) <= 3 and abs(c.y0 - d.y0) <= 3
                        and abs(c.x1 - d.x1) <= 3 and abs(c.y1 - d.y1) <= 3):
                    dup = True
                    break
                # 窄条：几乎同宽（重复的条带常比整幅还宽一两磅）、不到整幅的三分之一高
                # ——那是重复的下沿，不是画中画。用交叠面积判「落在里面」，不吃几磅的错位。
                narrow = max(c.width, d.width)
                short = max(c.height, d.height)
                small = min(c.width * c.height, d.width * d.height)
                iw = min(c.x1, d.x1) - max(c.x0, d.x0)
                ih = min(c.y1, d.y1) - max(c.y0, d.y0)
                cover = (iw * ih) / small if iw > 0 and ih > 0 else 0.0
                if (cover >= 0.95 and min(c.height, d.height) <= 0.35 * short
                        and min(c.width, d.width) >= 0.9 * narrow):
                    dup = True
                    break
            if dup:
                skipped += 1
                continue
            dedup.append(it)
        items = dedup
        rows = []
        for i, it in enumerate(items, 1):
            clip = it["clip"]
            name = f"fig-p{pno}-{i}.webp"
            if not dry:
                pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(SCALE, SCALE))
                img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                # 纸底纹理、花纹边框、扉页浅底也能过尺寸和面积两道闸：尺寸够大、框里没字。
                # 它们的共同点是整幅几乎都是近白纸面，只压着淡淡花纹或几个孤立大字；
                # 真插图要么底色不白（水墨、彩图），要么明暗起伏足够大。
                if is_blank(img):
                    skipped += 1
                    continue
                out_dir.mkdir(parents=True, exist_ok=True)
                img.save(out_dir / name, "WEBP", quality=88, method=4)
            rows.append({"file": name, "w": int((clip.x1 - clip.x0) * SCALE),
                         "h": int((clip.y1 - clip.y0) * SCALE),
                         "x0": round(clip.x0, 1), "y0": round(clip.y0, 1),
                         "x1": round(clip.x1, 1), "y1": round(clip.y1, 1),
                         "ratio": round(it["ratio"], 3)})
            kept += 1
        pages[str(pno)] = rows

    if not dry:
        dst = ROOT / "data" / "derived" / "chn" / book / "page_figs.json"
        dst.write_text(json.dumps({"book": book, "pages": pages}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"{book}: 图 {kept} 张 / 页 {len(pages)} 页（跳过 {skipped} 个装饰件）"
          + ("  [dry]" if dry else f" → {out_dir.relative_to(ROOT)}"))


if __name__ == "__main__":
    main(sys.argv)
