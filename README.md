# book-breakdown

Claude Code Plugin: 把 EPUB 电子书拆解为高质量结构化拆书。

经过 4 个阶段(EPUB 解析 → 类型识别 → 全局地图 → 核心提取 → 拆书产出),
在关键节点暂停等待用户审核,产出符合"八大质量标准"的拆书。

---

## 安装

### 依赖

- Python 3.10+(推荐 3.11; 命令优先使用 `python3`, Windows 可用 `python`)
- pip 包:`ebooklib`、`beautifulsoup4`

```bash
pip install ebooklib beautifulsoup4
```

### 加载 Plugin

在本仓库的父目录(或任何位置)启动 Claude Code,加载本 plugin:

```bash
claude --plugin-dir <本仓库的绝对路径>
# 例:claude --plugin-dir C:\Projects\AIProjects\cc-book-plugin
```

加载后,在 Claude Code 内输入 `/breakdown` 应能在命令面板看到。

---

## 使用

### 基础用法

```
/breakdown <epub文件路径>
```

例:

```
/breakdown ./books/happiness-trap.epub
/breakdown C:/Users/me/Documents/thinking-fast-slow.epub
```

### 流程

```
[阶段 1] 解析 + 类型识别
        ↓ ⏸ 用户审核类型(对/不对/混合)
[阶段 2] 全局地图(book_plan.md)
        ↓ ⏸ 用户审核地图 + 选深度/长度
[阶段 3] 核心提取(core_extracts.yaml)+ 自动自检
        ↓ ⏸ 用户审核素材
[阶段 4] 拆书产出(breakdown.md + mindmap.html)+ 最终质检
```

每个 ⏸ 节点 Claude 会暂停并提出 2-3 个具体问题,等你回答后再继续。

### 查看进度

```
/breakdown-status              # 列所有任务
/breakdown-status <book-slug>  # 看单本详情
```

---

## 中间产物

所有产物写到 `./projects/<book-slug>/` 下:

| 文件 | 何时产生 | 作用 |
|---|---|---|
| `parse_output.json` | 阶段 1 | EPUB 解析后的结构化数据(含章节 ID + 段落结构信号) |
| `book_plan.md` | 阶段 2 | 全局地图(可手工编辑) |
| `core_extracts.yaml` | 阶段 3 | 7 类素材库(可手工编辑) |
| `self_check_report.md` | 阶段 3 | 自检报告 |
| `breakdown.md` | 阶段 4 | 最终拆书 |
| `mindmap.html` | 阶段 4 | markmap 思维导图(浏览器打开) |
| `state.json` | 全程 | 进度追踪 |

阶段 2-4 会运行 `skills/book-breakdown/scripts/validate_project.py` 做机器校验,覆盖章节 ID、quote 命中、素材覆盖和最终目录完整性。

---

## 八大质量标准(产出必达)

每份 `breakdown.md` 都对照下列标准自检:

| # | 标准 | 检查方法 |
|---|---|---|
| 1 | 观点配论据 | 抽 5 个观点,看 evidence 是否非同义改写 |
| 2 | 方法可执行 | 任 1 个方法,你能立刻动手做吗?四要素齐全? |
| 3 | 砍得准 | discarded ≥ 3 条,理由具体 |
| 4 | 保留作者声音 | raw_quote ≥ 5 处,Grep 在原文可命中 |
| 5 | 暴露边界 | "作者没说但你该知道的"段落具体且非空 |
| 6 | 诚实定位 + 目录完整 | 原书阅读建议给"必精读 / 可跳过"双清单,每章都有 H2 |
| 7 | 章节级密度差异化 | ★★★★★ 章明显长于 ★★ 章,异常时反查内容深度 |
| 8 | 章节核心 takeaway 完整性 | 每个非跳过章 top takeaway 均覆盖 |

详见 `skills/book-breakdown/reference/quality-standards.md`。

---

## 支持的书类型

| 类型 | 模板 | 例 |
|---|---|---|
| methodology | 方法论 / 工具书 | 《幸福的陷阱》《非暴力沟通》 |
| cognitive | 认知 / 思想 | 《思考快与慢》《反脆弱》 |
| biography | 历史 / 传记 | 《乔布斯传》《万历十五年》 |
| business | 商业 / 案例 | 《从 0 到 1》《好战略·坏战略》 |
| science | 科普 | 《自私的基因》《时间简史》 |
| general | 通用兜底 | 混合型、新颖体裁 |

每种类型在 `skills/book-breakdown/book-types/<type>.md` 有专属侧重表。

---

## 已知限制

- **只支持 EPUB**:PDF / Mobi / Word 等格式不处理。如有需要,先用 Calibre 转 EPUB
- **不处理 DRM**:DRM 保护的 EPUB 解析会失败,先用工具去 DRM
- **单本处理**:一次跑一本,不批量
- **不做听书 / TTS / 音频**:本 plugin 只做拆书
- **质量依赖人工审核**:跳过审核节点 → 产出质量会显著下降
- **examples/happiness-trap-good.md 是占位**:真正的高质量范本需要跑过一次后人工精修生成

---

## 项目结构

```
cc-book-plugin/
├── .claude-plugin/plugin.json          # Plugin manifest
├── README.md
├── skills/
│   └── book-breakdown/
│       ├── SKILL.md                    # 主工作流
│       ├── reference/
│       │   ├── quality-standards.md    # 八大标准
│       │   ├── extraction-schema.yaml  # 7 类素材 schema
│       │   ├── output-template.md      # 拆书产出模板
│       │   └── self-check-rules.md     # 自检规则
│       ├── book-types/                 # 6 种类型模板
│       ├── examples/                   # 高质量范本(占位)
│       └── scripts/parse_epub.py       # EPUB 解析
└── commands/
    ├── breakdown.md                    # /breakdown <epub>
    └── breakdown-status.md             # /breakdown-status [slug]
```

---

## 开发与迭代

修改 plugin 后用 `/reload-plugins` 在 Claude Code 内重载,无需重启。

迭代方向参考 `Claude_Code_拆书_实施计划_v2.md` 第 10 节。

---

## License & 信念

> 先做拆书,做扎实,再说别的。
> 不追求一键产出;不追求 AI 自动化高分。
> 关键节点必停,诚实暴露边界,有取舍地砍。
