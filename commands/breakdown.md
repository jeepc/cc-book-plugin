---
description: 从 EPUB 文件生成保留原书目录的精简版,经过类型识别、全局地图、核心提取、最终产出四阶段;支持 --auto 全自动模式
argument-hint: <epub文件路径> [--auto --depth=... --length=... [--type=...] [--purpose=...] [--read-before=...]]
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

启动 **book-breakdown** skill,处理用户传入的 EPUB 文件。

参数: `$ARGUMENTS`

## 关键执行约束

1. 必须立即加载并完整阅读 `skills/book-breakdown/SKILL.md`,严格按其中的 4 个阶段顺序执行
2. 每个阶段开头必须复述当前任务和约束(防止跑偏)
3. 默认(交互模式)每个用户审核节点必须**暂停等待**,绝不擅自继续
4. 中间产物全部写到 `./projects/<book-slug>/` 下,跨阶段持久化

## 参数解析

第一个位置参数 = EPUB 路径。其余 token 按 `--key=value` 解析为运行参数:

| 参数 | 模式 | 必填? | 说明 |
|---|---|---|---|
| `--auto` | 自动模式 | — | 显式开启全自动 / 无人值守模式;无此 flag 走默认交互模式 |
| `--depth` | 自动模式 | **是** | `了解级` / `应用级` / `深度掌握` —— 对应原审核节点 2 的拆书深度选择 |
| `--length` | 自动模式 | **是** | 目标字数(整数,如 `5000`)—— 对应原审核节点 2 的长度选择 |
| `--type` | 自动模式 | 否 | 显式指定书类型(`methodology` / `cognitive` / `biography` / `business` / `science` / `general`);不给则用 type_guess,但要求 `type_confidence ≥ medium` |
| `--purpose` | 自动模式 | 否 | `解决具体问题` / `建立认知` / `兴趣阅读` —— 对应原审核节点 1 |
| `--read-before` | 自动模式 | 否 | `yes` / `no` —— 用户是否读过同类书,影响提取深度 |

## 输入校验(在加载 SKILL.md 之前完成)

1. **EPUB 路径校验**:`$ARGUMENTS` 为空或第一个 token 不是有效路径时:
   > 用法:
   > - 交互模式: `/breakdown <epub文件路径>`
   > - 自动模式: `/breakdown <epub文件路径> --auto --depth=应用级 --length=5000`
   > 示例: `/breakdown ./books/happiness-trap.epub --auto --depth=应用级 --length=5000 --type=cognitive`

2. **自动模式必填参数校验**:命中 `--auto` 但缺 `--depth` 或 `--length` 时**立即报错退出**(不创建 `projects/` 目录):
   > ❌ 自动模式启动失败:`--auto` 需要同时指定 `--depth` 与 `--length`。
   > 这两个值原本在审核节点 2 由用户给出,自动模式必须事前提供。
   > 例:`/breakdown <epub> --auto --depth=应用级 --length=5000`

3. **`--depth` 取值校验**:必须是 `了解级` / `应用级` / `深度掌握` 之一,否则报错并列出可选值。

4. **`--length` 取值校验**:必须是正整数,否则报错。

5. **`--type` 取值校验**(若提供):必须是 SKILL.md 表格中的 6 类之一。

校验全部通过后,把解析出的参数透传给 SKILL.md 流程(写入 state.json 的 `auto_mode` 与 `auto_inputs`),从"阶段 1:解析 + 类型识别"开始执行。

自动模式下流程在每个原审核节点的行为详见 SKILL.md 的"自动模式分支"子段。
