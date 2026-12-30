# -*- coding: utf-8 -*-
"""一条命令从数据重建整站：按依赖顺序跑全部 build_*.py，再跑三道校验。

为什么要有这个：数据重抽之后，各 build_*.py 得逐个手动跑。漏跑谁，谁的页面就停在旧数上
——首页「会认字 2904」那次就是这样（D-105）。这里把顺序和校验固定下来，只可能漏一次。

顺序的依赖（不是随意排的）：
  chn_lines.json → chnmap        语文能力线先归好，地图才画得出
  knowledge_index → web/shelf    语文册页与书架都读全册索引
  chains.json    → math_web      数学册页要注入「这条线前后还有哪些单元」
  concepts.json  → mathematics / 星系群   两张概念图同源（mathematics.html 是网格；
                                 build_galaxy.py 出人教版单盘（存档 _legacy/）；
                                 build_pair.py import 前两者取数，出唯一入口 map3d-pair.html）
  旧的 V 形锥体要手动跑 build_map3d.py，产物已退到 output/web/_legacy/map3d-cone.html
  build_manifest 放最后          它统计的是别人产出的文件

跑法：
  python scripts/build_all.py           常规全量（不含慢步骤）
  python scripts/build_all.py --full    连拼音表一起（约 3 分钟，只有抽取层用得到）
  python scripts/build_all.py --only map,map3d
  python scripts/build_all.py --no-check
  python scripts/build_all.py --list
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("数据·语文能力线", "scripts/build_chn_lines.py"),
    ("数据·语文知识点", "scripts/build_knowledge.py"),
    ("数据·数学知识点", "scripts/build_math_knowledge.py"),
    # 物理走自己的抽取与知识点层：版面假设与数学不同（节号是「第N节」、知识点是节内小标题）
    ("数据·物理知识点", "scripts/build_phys_knowledge.py"),
    # 化学体例是「单元 → 课题」，知识点是课题内「一、二、」小标题，抽取器与物理不共用
    ("数据·化学知识点", "scripts/build_chem_knowledge.py"),
    # 初中语文只抽结构（单元 → 课文 / 活动 / 引导语），没有知识点层
    ("数据·初中语文结构", "scripts/extract_chn_junior.py"),
    # 初中历史只抽结构（单元 → 课 → 课内小标题 + 单元要求原文），没有知识点层
    ("数据·初中历史结构", "scripts/extract_hist_junior.py"),
    # 下册三册是扫描件（无文本层），走 OCR：目录页定结构、扉页取单元名与要求，只到课
    ("数据·初中历史扫描册", "scripts/extract_hist_scan.py"),
    ("数据·三科概念", "scripts/build_concepts.py"),
    # 化学点层（D-336）：80 条单元目标搬成点，字段对齐 concepts.json；闸门与单元图谱块都要读它，
    # 所以排在闸门之前。只搬运、不重抽，跑一次几百毫秒。
    ("数据·化学点层", "scripts/build_concepts_chem.py"),
    # 化学 L2 边（D-336）：人判的 17 条带因果，幂等追加进 l2_edges.json；闸门会把它们并进同一张图。
    ("数据·化学 L2 边", "scripts/add_l2_edges_chem.py"),
    # 物理点层（D-337）：119 条章目标搬成点，同化学一套口径，排在闸门之前。
    ("数据·物理点层", "scripts/build_concepts_phy.py"),
    # 物理 L2 边（D-337）：人判的 28 条带因果（hard 19 / soft 9），幂等追加进 l2_edges.json。
    ("数据·物理 L2 边", "scripts/add_l2_edges_phy.py"),
    ("数据·跨册链条", "scripts/build_chains.py"),
    ("数据·先修解锁图", "scripts/build_unlock_graph.py"),
    # 结构边只表达「教材把谁排在谁前面」，与上面的语义先修分开存、不进解锁判定（D-136 结论 4）。
    # 它读 concepts + chains + unlock（只为对照倒挂），所以必须排在先修图之后。
    ("数据·结构边（教材序）", "scripts/build_struct_edges.py"),
    # 闸门读 unlock_edges.json + struct_edges.json，产出 unlock_edges_clean.json（严格版），必须排在上面两步之后。
    ("数据·先修图闸门", "scripts/gate_unlock_graph.py"),
    # 候选池读闸门产出的 clean 图，所以只能排在闸门之后；它只出清单，不造边。
    ("数据·L2 候选池", "scripts/build_l2_candidates.py"),
    # 迁移边台账：读 marble_edge_review.json + concepts，按册列出 keep/drop 与理由，只出 doc。
    ("数据·迁移边台账", "scripts/report_marble_review.py"),
    # 单元图谱块（D-327）：把 clean 图按「单元」聚一次，给册页内联。
    # 必须排在闸门之后（读 clean 图）、册页之前（册页要注入它）。
    ("数据·单元图谱块", "scripts/build_unit_graph_block.py"),
    # D-320 的高中扩展层：账本 → 四道闸门 → 合并索引（含年龄覆盖图）。
    # 三步按此序；链条本来就是"任一步失败即停"，所以闸门失败会直接挡住后面的
    # map3d-pair —— 那一盘现在直接读 data/marble_hs/（D-321），闸门不过就不该出页面。
    # 扩展层内容没变时 author 只是重写同样字节，三步合计 1~2 秒，不做时间戳短路。
    ("数据·高中扩展层", "scripts/author_marble_hs.py"),
    # D-344：同一层按科目分账本（数学在上，英语各自一对文件；科目清单见
    # scripts/marble_hs_subjects.py）。闸门与合并都读注册表，新增科目只加一行。
    ("数据·高中扩展层·英语", "scripts/author_marble_hs_english.py"),
    # D-346：History / Geography 共用一份账本（C3 9-12 带；C3 只有编号没有正文，
    # 学段按 code 后缀判）。
    ("数据·高中扩展层·史地", "scripts/author_marble_hs_social.py"),
    # D-359：预科池 + 理科扩展层（物理先行；化学/生物/计算接着来）。
    ("数据·预科锚点池·理科", "scripts/author_precollege_science.py"),
    ("数据·高中扩展层·物理", "scripts/author_marble_hs_physics.py"),
    ("数据·高中扩展层·化学", "scripts/author_marble_hs_chemistry.py"),
    ("数据·高中扩展层·生物", "scripts/author_marble_hs_biology.py"),
    ("数据·高中扩展层·计算", "scripts/author_marble_hs_computing.py"),
    ("数据·扩展层闸门", "scripts/validate_marble_hs.py"),
    ("数据·扩展层合并", "scripts/build_marble_hs.py"),
    # 课外专项讲义（一上）：只抽文本层与页码，给 data/knowledge/chn-g1a/addl_lessons.json 回查；
    # 目录不在时脚本自己跳过（课外专项不是每册都有）
    ("数据·课外专项讲义", "scripts/extract_chn_addl.py"),
    # 生物只有样例数据（页码为占位），生成器与抽取出同构的 knowledge_index.json；
    # 真实抽取器到位后把这一步换成 extract_bio*.py + build_bio_knowledge.py 的组合
    ("数据·生物样例", "scripts/make_sample_bio_index.py"),
    # 高中语文（D-388）：目录页 → 册结构 JSON（册 → 单元 → 课 → 篇）；课页要读它，排在上面前面一步
    ("数据·高中语文结构", "scripts/build_chn_toc.py"),
    ("页面·语文册页", "scripts/build_web.py"),
    ("页面·数学册页", "scripts/build_math_web.py"),
    ("页面·物理册页", "scripts/build_phy_web.py"),
    ("页面·化学册页", "scripts/build_chem_web.py"),
    # 初中语文只抽结构（单元 → 课文 / 活动），没有知识点层：颗粒是篇目，不是生字
    ("页面·初中语文册页", "scripts/build_chn_j_web.py"),
    # 初中历史：单元 → 课 → 课内小标题，颗粒比语文还粗一档，同样只摆结构
    ("页面·初中历史册页", "scripts/build_hist_web.py"),
    ("页面·英语册页", "scripts/build_en_web.py"),
    # A10 图页对齐（D-327 / D-328）：数学、语文、英语三科册页里的图谱块都要与单元聚合文件逐单元一致。
    # 必须排在**三科册页都构建完**之后——排在英语前面时拿的是上一轮的英语页，等于没比。
    ("闸门·图页对齐", "scripts/check_graph_pages.py"),
    # 生物：样例接入（模板抄物理的薄页），验证「新增一科」的接入成本
    ("页面·生物册页", "scripts/build_bio_web.py"),
    # 高中语文课页（D-388）：一课一页，读上一步的册结构；与高中数学同壳，不重写模板
    ("页面·高中语文课页", "scripts/build_chn_hs_pages.py"),
    ("页面·主题网格", "scripts/build_map.py"),
    ("页面·立体星图（星系版）", "scripts/build_galaxy.py"),
    ("页面·Marble 单盘（存档）", "scripts/build_marble_galaxy.py"),
    ("页面·教育星图（星系群）", "scripts/build_pair.py"),
    # 全量文字版：12 学科、3–18 岁全量，一条一卡（D-361 起的出口，D-783 扩成全量）
    ("页面·海外课程 3–18 岁全量", "scripts/build_marble_hs_web.py"),
    # 覆盖率页第二列（我方最接近的概念）在 6 岁前那段要显示《指南》概念，先把它归并出来
    ("清单·6岁前×指南概念", "scripts/build_pre6_concepts.py"),
    ("页面·Marble 覆盖率", "scripts/build_marble_coverage.py"),
    # 第一层「同样六年」那张同尺对照：以前不在流程里，页面上还留着 216 条这种过期数字
    ("页面·Marble 领域对照", "scripts/build_marble_html.py"),
    ("页面·语文地图", "scripts/build_chnmap.py"),
    ("页面·物理地图", "scripts/build_phymap.py"),
    ("页面·化学地图", "scripts/build_chemmap.py"),
    ("页面·历史地图", "scripts/build_histmap.py"),
    ("页面·英语地图", "scripts/build_enmap.py"),
    ("页面·搜一搜", "scripts/build_search.py"),
    ("页面·今天练", "scripts/build_today.py"),
    ("页面·门户书架", "scripts/build_shelf.py"),
    ("清单·库存", "scripts/build_manifest.py"),
    ("清单·6岁前对照指南", "scripts/build_pre6_guide.py"),
    ("清单·课标内容要求", "scripts/build_curriculum_std.py"),
    ("清单·课标综合与实践", "scripts/build_curriculum_std_activities.py"),
    ("清单·课标↔Marble 对位", "scripts/build_marble_curriculum_map.py"),
]

# 约 3 分钟，产出 data/pinyin_map.json 只给抽取层（extract_chinese.py）用，
# 网页构建不读它，所以不进常规流程。
SLOW = [
    ("数据·拼音表（慢）", "scripts/build_pinyin_map.py"),
]

CHECKS = [
    ("内部链接", "data/cache/linkcheck.py"),
    ("地图点链接", "data/cache/_chk_points.py"),
    ("首页数字", "scripts/check_home_stats.py"),
    ("科目注册表", "scripts/check_subjects.py"),
]

TAIL = 12   # 失败时打印输出末尾几行


def run(label, rel):
    t = time.time()
    p = subprocess.run([sys.executable, str(ROOT / rel)], cwd=str(ROOT),
                       capture_output=True, text=True, errors="replace")
    dt = time.time() - t
    out = (p.stdout or "") + (p.stderr or "")
    lines = [ln for ln in out.strip().splitlines() if ln.strip()]
    last = lines[-1] if lines else ""
    ok = p.returncode == 0
    mark = "OK  " if ok else "FAIL"
    print("  [%s] %-12s %5.1fs  %s" % (mark, label, dt, last[:96]))
    if not ok:
        print("  ---- %s 最后 %d 行 ----" % (rel, TAIL))
        for ln in lines[-TAIL:]:
            print("  | " + ln)
    return ok, dt


def main():
    argv = sys.argv[1:]
    if "--list" in argv:
        for label, rel in STEPS + SLOW:
            print("%-16s %s" % (label, rel))
        return 0

    steps = list(STEPS)
    if "--full" in argv:
        steps += SLOW
    only = None
    for a in argv:
        if a.startswith("--only"):
            only = a.split("=", 1)[1] if "=" in a else argv[argv.index(a) + 1]
    if only:
        keys = [k.strip() for k in only.replace("scripts/", "").split(",") if k.strip()]
        picked = [(l, r) for l, r in steps
                  if any(k in r.replace("scripts/", "").replace(".py", "") for k in keys)]
        if not picked:
            print("没有匹配的步骤：%s" % only)
            return 2
        steps = picked

    print("构建 %d 步（项目根 %s）" % (len(steps), ROOT))
    t0 = time.time()
    spent = []
    for label, rel in steps:
        ok, dt = run(label, rel)
        spent.append((label, dt))
        if not ok:
            print("\n停在第 %d 步：%s（%s）" % (len(spent), label, rel))
            print("上面的页面没有被这一步之后的步骤更新过，先修这个。")
            return 1

    if "--no-check" not in argv:
        print("\n校验")
        for label, rel in CHECKS:
            ok, dt = run(label, rel)
            spent.append(("校验·" + label, dt))
            if not ok:
                print("\n校验没过：%s。页面能打开，但上面的数或链接有假的。" % label)
                return 1

    total = time.time() - t0
    slowest = max(spent, key=lambda x: x[1])
    print("\n全部通过 · %d 步 · %.1fs（最慢 %s %.1fs）"
          % (len(spent), total, slowest[0], slowest[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

