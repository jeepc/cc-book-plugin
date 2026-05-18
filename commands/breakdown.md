---
description: 从 EPUB 文件生成保留原书目录的精简版,经过类型识别、全局地图、核心提取、最终产出四阶段
argument-hint: <epub文件路径>
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

启动 **book-breakdown** skill,处理用户传入的 EPUB 文件。

EPUB 路径: `$ARGUMENTS`

## 关键执行约束

1. 必须立即加载并完整阅读 `skills/book-breakdown/SKILL.md`,严格按其中的 4 个阶段顺序执行
2. 每个阶段开头必须复述当前任务和约束(防止跑偏)
3. 每个用户审核节点必须**暂停等待**,绝不擅自继续
4. 中间产物全部写到 `./projects/<book-slug>/` 下,跨阶段持久化

如果 `$ARGUMENTS` 为空或不是有效路径,直接告知用户:
> 用法:`/breakdown <epub文件路径>`
> 示例:`/breakdown ./books/happiness-trap.epub`

否则,从 SKILL.md 的"阶段 1:解析 + 识别"开始。
