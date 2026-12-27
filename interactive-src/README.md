# interactive-src — 互动课件源工程

本目录存放 EduAtlas 教材站**互动探究课件的源文件**：每个课件一个子目录，主文件为 `page.html`
（可含额外素材，实际通常全内联、0 外链）。这里是开发/编辑母本，**不是发布目录**，不会被静态站直接访问。

## 与成品的关系

- **源（本目录）**：`interactive-src/<slug>/page.html`，手工编写或由 `E:\Temp\*\make*.py` 等构建器生成。
- **成品（发布）**：`output/web/prim/math/<book>/interactive/<slug>.html`，由 interactive-teaching
  技能的 `scripts/inline.py` 打包（OfflineCheck、外链拦截、内联），是自包含单文件离线 HTML。
- **节页入口**：`data/sections/<book>.json` 中 `kind=interactive` 块的 `src` 指向
  `interactive/<slug>.html?back=../<节页>.html`；`scripts/section_page.py` 的 `interactive()`
  把它渲染成节页里的蓝色 `.widget-card`。成品随 `output/web` 一起发布，源目录不发布。

## 常用流程

1. 新建/复制 `interactive-src/<slug>/page.html` 开发课件（沿用 1600×880 自研外壳、全 SVG、无位图外链）。
2. 打包：

   ```powershell
   python "<interactive-teaching 技能目录>/scripts/inline.py" `
     interactive-src/<slug>/page.html `
     -o output/web/prim/math/<book>/interactive/<slug>.html
   ```

3. 在 `data/sections/<book>.json` 对应节插入 interactive 块（`src` 用相对**册目录**的
   `interactive/<slug>.html?back=../<节页>.html`），重建或字节补丁节页，再做链接校验、
   截图目检与真实 DOM 自测。
4. 按路径白名单分块 git 提交（源 + 成品 + JSON + 节页），**不 push**；并发会话活跃时用临时索引 CAS。

## 约定

- `<slug>` 与成品文件名、JSON 块 `src` 中的文件名保持一致，建议 `math-<book>-<节号>-<主题>`。
- 课件只用于正文探究 / 知识网络类内容；练习、习题、整理复习、综合实践默认不做互动闯关
  （口径见 `docs/DECISIONS.md` 与长期偏好）。
- 2026-12-28 由 `interactive-pilots/` 更名而来（早期“试点 pilots”命名，实际已是正式源根）。
  `docs/DECISIONS.md` 历史条目里的 `interactive-pilots/...` 路径即指本目录，属历史档案，不再回改。
