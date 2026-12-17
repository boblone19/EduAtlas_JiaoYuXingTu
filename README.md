# 项目主页

小学生课本学习工具：把语文 / 数学 / 英语教材变成结构化的知识单元，再生成互动游戏、脑图总结与知识扩展。

- 项目说明（范围、架构、数据契约）：[`docs/SPEC.md`](docs/SPEC.md)
- 决策记录：[`docs/DECISIONS.md`](docs/DECISIONS.md)
- 素材体检报告：[`docs/inventory.md`](docs/inventory.md)
- 素材清单：`data/manifest.csv`

## 目录

```
raw_material/   原始教材 PDF（只读，不进版本库）
docs/           项目说明、决策记录、体检报告
data/           manifest.csv、derived/ 结构化产物、cache/ 缓存
scripts/        处理脚本
assets/         从教材裁出的媒体资源
output/         交付物（游戏、脑图、扩展卡片）
```

## 起步

```bash
pip install -r requirements.txt
python scripts/normalize_names.py --apply   # 统一原始教材文件名（可先不加 --apply 预演）
python scripts/build_manifest.py            # 扫描素材，生成清单与体检报告
```

## 当前阶段

M0 完成（骨架 + 清单）。下一步 M1：以 `chn-g2a` 为样本打通「内容层」到课级 JSON。
