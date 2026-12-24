# -*- coding: utf-8 -*-
"""把扩展层与 Marble 上游合并，产出下游页面可直接读的派生数据。

输入
  data/cache/marble/topics.json / dependencies.json
  data/marble_hs/topics_hs*.json / dependencies_hs*.json（科目清单见 scripts/marble_hs_subjects.py）
输出
  data/derived/marble_hs_merge.json   合并索引：册带、域、来源、度数、叶/根标记
  data/derived/marble_hs_codes.json   课标码 → 认领它的主题（逐条可核）

只读上游，不改上游。跑之前先过 scripts/validate_marble_hs.py。
"""
import json
import os
import collections
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(ROOT, "data", "cache", "marble")
HS = os.path.join(ROOT, "data", "marble_hs")
DER = os.path.join(ROOT, "data", "derived")

sys.path.insert(0, HERE)
from marble_hs_subjects import SUBJECTS  # noqa: E402

GRADES = [("G9", 14, 15), ("G10", 15, 16), ("G11", 16, 17), ("G12", 17, 18)]


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def grade_of(t):
    for g, lo, hi in GRADES:
        if t["ageRangeStart"] == lo and t["ageRangeEnd"] == hi:
            return g
    return None


def write_coverage_svg(idx, path):
    """年龄覆盖：每个整数年龄上「有主题覆盖」的条数。双面板（3-15 全貌 + 14-18 放大），
    因为 16-18 岁的几十条在 900 的量级下看不见。"""
    def cov(rows, a):
        return sum(1 for r in rows if r["age"][0] <= a <= r["age"][1])
    base_rows = [r for r in idx if r["source"] == "base"]
    W, H = 1140, 440
    L, R, T, B, GAP = 58, 22, 68, 62, 86
    ph = H - T - B
    pw1 = 552
    pw2 = W - L - R - GAP - pw1
    p1 = (3, 15, L, pw1, 900, [0, 300, 600, 900])
    p2 = (14, 18, L + pw1 + GAP, pw2, 150, [0, 50, 100, 150])

    def X(a, lo, hi, x0, w):
        return x0 + (a - lo) / (hi - lo) * w

    def Y(v, ymax):
        return T + ph - v / ymax * ph

    def series(rows, lo, hi, x0, w, ymax, color, width):
        pts = ["%.1f,%.1f" % (X(a, lo, hi, x0, w), Y(cov(rows, a), ymax)) for a in range(lo, hi + 1)]
        return ('<polyline fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round" '
                'points="%s"/>' % (color, width, " ".join(pts)))

    def panel(lo, hi, x0, w, ymax, ticks, title):
        out = ['<text x="%d" y="%d" font-size="12" fill="#7a7266">%s</text>' % (x0, T - 22, title)]
        for v in ticks:
            out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e6e1d6"/>'
                       % (x0, Y(v, ymax), x0 + w, Y(v, ymax)))
            out.append('<text x="%d" y="%.1f" font-size="11" fill="#9a9285" text-anchor="end">%d</text>'
                       % (x0 - 8, Y(v, ymax) + 4, v))
        out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#cfc8ba"/>'
                   % (x0, Y(0, ymax), x0 + w, Y(0, ymax)))
        for a in range(lo, hi + 1):
            out.append('<text x="%.1f" y="%d" font-size="11" fill="#6f685d" text-anchor="middle">%d</text>'
                       % (X(a, lo, hi, x0, w), T + ph + 20, a))
        return out

    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
         'font-family="system-ui,-apple-system,\'Segoe UI\',sans-serif">' % (W, H, W, H),
         '<rect width="%d" height="%d" fill="#fbfaf7"/>' % (W, H),
         '<text x="%d" y="28" font-size="14" fill="#3d3830">每个年龄上「有主题覆盖」的条数 · '
         'Marble 上游止于 15 岁，16-18 岁由扩展层补齐</text>' % L]

    s += panel(*p1, "3-15 岁 · 全貌")
    s += panel(*p2, "14-18 岁 · 放大 %d×" % round(p1[4] / p2[4]))
    s.append(series(base_rows, *p1[:4], p1[4], "#b9b2a5", 2.4))
    s.append(series(idx, *p1[:4], p1[4], "#2f6f8f", 2.8))
    s.append(series(base_rows, *p2[:4], p2[4], "#b9b2a5", 2.4))
    s.append(series(idx, *p2[:4], p2[4], "#2f6f8f", 2.8))

    # 上游边界与 15-18 岁读数
    lo, hi, x0, w, ymax, _ = p2
    xb = X(15.5, lo, hi, x0, w)
    s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%.1f" stroke="#c0392b" stroke-width="1.4" '
             'stroke-dasharray="5 4"/>' % (xb, T - 8, xb, T + ph))
    s.append('<text x="%.1f" y="%d" font-size="11" fill="#c0392b">上游数据到此为止</text>'
             % (xb + 6, T + 12))
    for a in (15, 16, 17, 18):
        v = cov(idx, a)
        s.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#2f6f8f"/>'
                 % (X(a, lo, hi, x0, w), Y(v, ymax)))
        s.append('<text x="%.1f" y="%.1f" font-size="11" fill="#2f6f8f" text-anchor="middle">%d</text>'
                 % (X(a, lo, hi, x0, w), Y(v, ymax) - 9, v))
    s.append('<text x="%.1f" y="%d" font-size="12" fill="#6f685d" text-anchor="middle">年龄（岁）</text>'
             % (x0 + w / 2, T + ph + 44))

    # 图例：扩展层条数按实际算，不写死
    lx, ly = L + pw1 - 250, T + 12
    for i, (color, label) in enumerate([("#b9b2a5", "base（上游 %d 条）" % len(base_rows)),
                                        ("#2f6f8f", "base + 扩展层（+%d 条）" % (len(idx) - len(base_rows)))]):
        yy = ly + i * 20
        s.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="3"/>'
                 % (lx, yy, lx + 24, yy, color))
        s.append('<text x="%d" y="%d" font-size="12" fill="#4a443b">%s</text>' % (lx + 32, yy + 4, label))
    s.append('</svg>')
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(s) + "\n")
    print("-> %s" % path)


def main():
    base = load(os.path.join(CACHE, "topics.json"))["topics"]
    base_deps = load(os.path.join(CACHE, "dependencies.json"))["dependencies"]

    # 多科目：按注册表把每科的扩展层都并进来
    ext, ext_deps, base_meta = [], [], None
    ext_files = []
    for cfg in SUBJECTS:
        tp_path = os.path.join(HS, cfg["topics"])
        if not os.path.exists(tp_path):
            continue
        tp = load(tp_path)
        ex = tp["topics"]
        dp = load(os.path.join(HS, cfg["deps"]))["dependencies"]
        if base_meta is None:
            base_meta = tp["base"]
        ext += ex
        ext_deps += dp
        ext_files.append((cfg["subject"], cfg["topics"], cfg["deps"], len(ex), len(dp)))

    bid = {t["id"] for t in base}
    outdeg = collections.Counter(d["prerequisiteId"] for d in base_deps + ext_deps)
    indeg = collections.Counter(d["topicId"] for d in base_deps + ext_deps)
    base_edge = collections.Counter(d["topicId"] for d in ext_deps if d["prerequisiteId"] in bid)

    idx = []
    for t in base + ext:
        src = "base" if t["id"] in bid else "ext"
        idx.append({
            "id": t["id"],
            "name": t["name"],
            "subject": t["subject"],
            "domain": t["domain"],
            "age": [t["ageRangeStart"], t["ageRangeEnd"]],
            "grade": grade_of(t),
            "source": src,
            "in": indeg[t["id"]],
            "out": outdeg[t["id"]],
            "seam": base_edge[t["id"]] if src == "ext" else 0,
            "codes": [s for s in t.get("standards", []) if ":" in s],
        })

    ext_idx = [x for x in idx if x["source"] == "ext"]
    by_grade = collections.Counter(x["grade"] for x in ext_idx)
    by_domain = collections.Counter(x["domain"] for x in ext_idx)
    by_subject = collections.Counter(x["subject"] for x in ext_idx)
    leaves = [x["id"] for x in ext_idx if x["out"] == 0]
    roots = [x["id"] for x in ext_idx if x["in"] == 0]

    # 课标码 → 认领者（完整键 slug:code，跨科目不混）
    codes = collections.defaultdict(list)
    for x in ext_idx:
        for c in x["codes"]:
            codes[c].append(x["id"])

    # base 的年龄带汇总（不复制条目本身）
    def band(e):
        if e <= 8:
            return "<=8"
        if e <= 11:
            return "9-11"
        if e <= 13:
            return "12-13"
        if e <= 15:
            return "14-15"
        return ">15"
    bb = collections.Counter(band(t["ageRangeEnd"]) for t in base)
    base_bands = {k: bb.get(k, 0) for k in ("<=8", "9-11", "12-13", "14-15", ">15")}

    merge = {
        "version": 2,
        "note": "高中扩展层索引（多科目）。base 的权威源是 data/cache/marble/topics.json，此处只记它的年龄带汇总，"
                "不复制条目；ext 条目带 in/out 度数、seam（挂了几个接缝到 base）与认领的课标码（完整键 slug:code）。",
        "base": base_meta,
        "subjects": [{"subject": s, "topics": tf, "deps": df, "topicCount": n, "edgeCount": m}
                     for (s, tf, df, n, m) in ext_files],
        "counts": {
            "baseTopics": len(base),
            "extTopics": len(ext),
            "mergedTopics": len(idx),
            "baseEdges": len(base_deps),
            "extEdges": len(ext_deps),
            "mergedEdges": len(base_deps) + len(ext_deps),
        },
        "baseByAgeEnd": base_bands,
        "extBySubject": dict(by_subject.most_common()),
        "extByGrade": {g: by_grade.get(g, 0) for g, _, _ in GRADES},
        "extByDomain": dict(by_domain.most_common()),
        "extRoots": roots,
        "extLeaves": leaves,
        "extTopics": ext_idx,
    }
    cm = {
        "version": 2,
        "note": "高中锚点课标码（完整键 slug:code）→ 认领它的扩展主题。用于反向查「这个码有没有人写」；"
                "码自身存在于 data/cache/marble/curriculum-standards.json（ccss-math / ccss-ela），"
                "或 data/marble_hs/standards_precollege.json（ap-* / ib-*）。",
        "codeCount": len(codes),
        "codes": {k: sorted(v) for k, v in sorted(codes.items())},
    }
    with open(os.path.join(DER, "marble_hs_merge.json"), "w", encoding="utf-8") as f:
        json.dump(merge, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(os.path.join(DER, "marble_hs_codes.json"), "w", encoding="utf-8") as f:
        json.dump(cm, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("merged topics %d (base %d + ext %d)" % (len(idx), len(base), len(ext)))
    print("merged edges  %d (base %d + ext %d)" % (len(base_deps) + len(ext_deps), len(base_deps), len(ext_deps)))
    print("ext by subject " + " · ".join("%s %d" % (s, n) for s, n in by_subject.most_common()))
    print("ext by grade  " + "  ".join("%s=%d" % (g, by_grade.get(g, 0)) for g, _, _ in GRADES))
    print("ext by domain " + " · ".join("%s %d" % (d, n) for d, n in by_domain.most_common()))
    print("roots %d  leaves %d" % (len(roots), len(leaves)))
    print("codes claimed %d" % len(codes))
    write_coverage_svg(idx, os.path.join(ROOT, "docs", "marble-hs-coverage.svg"))
    print("-> data/derived/marble_hs_merge.json, data/derived/marble_hs_codes.json")


if __name__ == "__main__":
    main()
