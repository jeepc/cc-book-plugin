---
description: 查看进行中的拆书任务状态(读取 ./projects/*/state.json)
argument-hint: [book-slug,可选;不传则列全部]
allowed-tools: Read, Glob, Bash
---

查看 book-breakdown 任务的当前进度。

参数:`$ARGUMENTS`(可选,book-slug;为空则列出所有)

## 执行步骤

1. 如果 `$ARGUMENTS` 非空:
   - 读取 `./projects/$ARGUMENTS/state.json`
   - 显示:阶段、阶段名、待办、上一步产出文件路径
   - 若文件不存在,提示用户检查 slug 是否正确

2. 如果 `$ARGUMENTS` 为空:
   - 用 Glob 找出 `./projects/*/state.json`
   - 对每个,展示一行摘要:`<slug>  阶段 N(<stage_name>)  上次更新 <时间>`
   - 末尾给出"使用 `/breakdown-status <slug>` 查看详情"提示

## 输出格式(单本时)

```
📖 <slug> —— 《[书名]》

  阶段:N / 4
  状态:[stage_name]
  类型:[type_guess]
  下一步:[next 字段]

  已产出:
  - parse_output.json     ✅
  - book_plan.md          ✅
  - core_extracts.yaml    ⏳ 待用户审核
  - self_check_report.md  ✅
  - breakdown.md          ⬜
  - mindmap.html          ⬜

  续接命令:重新 /breakdown <epub_path>,流程会从未完成阶段恢复。
```

## 输出格式(列表时)

```
📚 当前 N 个拆书任务:

  happiness-trap        阶段 3 / 4(extracts_review)
  nonviolent-comm       阶段 1 / 4(type_review)
  thinking-fast-slow    阶段 4 / 4(done)

使用 /breakdown-status <slug> 查看详情。
```

## 错误处理

- `./projects/` 目录不存在 → "尚无拆书任务,先运行 /breakdown <epub_path>"
- 指定 slug 的 state.json 不存在 → "未找到任务 '<slug>'。可用 /breakdown-status 查看全部"
