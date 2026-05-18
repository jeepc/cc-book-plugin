# 自检规则清单

> 这份自检在**阶段 3 核心提取完成后**强制执行,在用户审核 `core_extracts.yaml` 之前。
>
> 关键原则:
> - 每条检查必须**列出具体证据**(id 映射、计数、grep 结果),不允许"是/否"
> - 任何检查不通过,**自动重新提取问题章节**,然后再跑一次自检
> - 自动修复后仍不通过的部分,在审核节点向用户**诚实暴露**(不要藏)

---

## 自检报告输出格式

每次自检都按下面格式输出到对话(同时写到 `./projects/<book-slug>/self_check_report.md`):

```
[自检中 —— 第 N 轮]

✅ 检查 1:核心论点都有论据
   43 个 core_argument,evidence 数量分布:
   - 1 条 evidence:18 个
   - 2 条 evidence:21 个
   - 3+ 条:4 个
   全部 ≥ 1,通过。

⚠️ 检查 2:可执行方法四要素
   8 个 actionable_method,其中 2 个缺要素:
   - M03 「认知解离」缺 failure_modes
   - M07 「价值观澄清」缺 success_signal
   处理:已自动重新提取这两个方法,补全缺失字段。重跑检查 2…
   ✅ 第 2 轮:全部四要素齐全。

⚠️ 检查 3:raw_quote 在原书可搜
   12 条 raw_quote,Grep 验证结果:
   - 命中:10 条
   - 未命中:Q05、Q11
     · Q05 原文 "幸福是个动词":未在 parse_output.json 命中
     · Q11 原文 "我们不是在拥有的瞬间幸福":未命中
   处理:对未命中的 Q05、Q11 重新查找,使用模糊匹配后:
   - Q05 修正为 "幸福本质上是一种行动状态"(第 8 章 第 12 段)—— Grep 命中
   - Q11 修正为 "幸福不在拥有,而在追逐"(第 6 章 第 23 段)—— Grep 命中
   ✅ 第 2 轮:12/12 命中。

✅ 检查 4:discarded 非空且具体
   discarded 列表 11 条,每条 why 字段:
   - 平均长度 38 字
   - 含具体章节/段落引用 9 条
   - 仅说"无关"的:0 条
   通过。

⚠️ 检查 5:反直觉洞察识别(语言模式扫描)
   5a 计数:counterintuitive_insights 8 条 ✅
   5b 语言模式扫描 23 条 argument:
   - P1 "既...也..." 命中:A02 (counterintuitive=false) ⚠️
   - P5 "取决于情境" 命中:A02 (同上)
   处理:A02 自动重标 counterintuitive=true,新增 C09 (行为没有静态对错,只有 workability)
   5c 对照型 evidence:E04/E05 检测为 contrast,关联 A02 已重标
   ✅ 第 2 轮:0 漏判。

✅ 检查 6:边界识别 ≥ 1
   boundaries 3 条:B01-B03,通过。

✅ 检查 7:重要性差异化
   importance 分布:5=8 条,4=15 条,3=12 条,2=6 条,1=2 条
   非全 5,有差异化,通过。

⚠️ 检查 8:章节核心节点复核
   33 章逐章核对:
   - 第 2 章:top 3 = ① 选择点框架(M08 ✅)② workability/双向(A02+E04 ✅)③ 行动 vs 感觉
   - 第 3 章:top 3 全部捕捉 ✅
   - ...
   处理:第 2 章漏 ③,补提取为新 argument。重跑…
   ✅ 第 2 轮:全部章节 top 3 节点齐全。

✅ 检查 9:对照例审计
   对照型 evidence:E04 (睡懒觉)、E05 (演讲排练) 共 2 条
   - 关联 argument 全部 counterintuitive=true ✅
   - 全部 type 已标 contrast ✅
   - 待 Stage 4 渲染时二次核对必须出现在 breakdown.md

[自检通过] 第 2 轮全部通过,等待用户审核 core_extracts.yaml
```

---

## 检查 1:核心论点都有有效论据

**规则**:每个 `core_arguments[].evidence` 数组长度 ≥ 1,且 evidence.summary 不能是 statement 的同义改写。

**判定方法**:
1. 遍历 `core_arguments`,统计 evidence 数量分布
2. 若有任何条目 evidence 为空 → 不通过
3. 抽样检查 5 条:evidence.summary 与 statement 的语义相似度——是否只是换说法而没有提供"为什么相信"
4. 不通过时:`Read core_extracts.yaml` 找到问题条目,重新读对应章节的 chapter.text,补充实际论据

**列出证据格式**:
```
N 个 core_argument,evidence 数量分布:
  - 0 条:K 个 ⚠️
  - 1 条:M 个
  - 2+ 条:L 个
抽样语义检查 5 条,同义改写嫌疑:K 条
```

---

## 检查 2:可执行方法四要素齐全

**规则**:每个 `actionable_methods[]` 必须 `scenario`、`steps`(非空数组,steps[0] 是具体动作)、`success_signal`、`failure_modes`(非空数组)四项都齐全且非空。

**判定方法**:
1. 遍历 `actionable_methods`
2. 任一字段为空字符串、空数组、或 steps[0] 是抽象动词(建立、提升、增强、改善、培养)→ 不通过
3. 不通过时:重新读对应章节,补全缺失要素;若原文实在没有四要素,把这条从 `actionable_methods` 移走,
   改写为 `core_arguments` 或 `counterintuitive_insights` 中的素材,不发明新 schema 字段

**抽象动词黑名单(steps[0] 中出现即视为不合格)**:
- 建立 / establish
- 提升 / improve
- 增强 / enhance
- 改善 / better
- 培养 / cultivate
- 形成 / form
- 觉察 / aware(单独出现时)
- 思考 / think(单独出现时)

---

## 检查 3:raw_quote 在原书可搜

**规则**:每条 `raw_quotes[].text` 必须在 `./projects/<book-slug>/parse_output.json` 中能精确搜到。

**判定方法**:
1. 对每条 raw_quote,使用 Grep 工具,pattern = text 的核心 8-15 字片段(避免标点差异),path = `parse_output.json`
2. 命中 = 通过;未命中 = 不通过
3. 不通过时:回到 chapter.text 重新查找;若找不到原句,改写 raw_quote.text 为真正能命中的原文(不允许编造)

**Grep 调用样板**:
```
Grep(pattern="幸福不在于获得想要的东西", path="./projects/happiness-trap/parse_output.json", output_mode="content")
```

---

## 检查 4:discarded 非空且具体

**规则**:`discarded` 数组长度 ≥ 3,每条 `why` 字段长度 ≥ 15 字,且不能是"无关""不重要""与主题无关"这类空话。

**判定方法**:
1. 计数 + why 字段长度统计
2. 检查 why 字段是否包含"为什么不重要"的具体说明(章节引用 / 与已收录内容的重复关系 / 与读者目标的关系)
3. 不通过时:重新审视 parse_output.json 的章节列表,主动找出还能砍的内容并补充

**禁用 why 短语**:
- "无关" / "不重要" / "与主题无关"(单独出现时)
- "作者写得不好"
- "不必要"

---

## 检查 5:反直觉洞察识别(语言模式扫描)

**规则**:不仅 `counterintuitive_insights` 数组长度 ≥ 1,还要通过**语言模式扫描**确保**没有漏判**。

**为什么要这么做**:counterintuitive 字段单纯靠主观判断,容易漏判。比如《幸福的陷阱》第 2 章 A02
"每种行为都既是趋向也是偏离,取决于情境"——明显反直觉(违反"行为有静态对错"的常识),
但若提取者没识别出"既...也...""取决于情境"这种语言模式,就会标错。

**判定方法**:

**5a. 计数**:`counterintuitive_insights` 数组长度 ≥ 1。

**5b. 语言模式扫描**(自动化判定):
对所有 `core_arguments[].statement`,逐条扫描下列语言模式,任一命中且 `counterintuitive: false` → **自动重标为 true 并补对应 C0X 条目**:

| 模式编号 | 语言标识 | 反直觉性质 |
|---|---|---|
| P1 | "既...也..." / "既是 X 也是 Y" | 打破二元判断 |
| P2 | "看似 X 实则 Y" / "看起来 X,实际 Y" | 打破表象判断 |
| P3 | "不是 A 而是 B" / "不在 A,而在 B" | 反对常识替代 |
| P4 | "反而" / "越...越..."(违反线性) | 反线性预期 |
| P5 | "取决于情境" / "依情境而定" | 打破绝对判断 |
| P6 | "不能消除,只能 X" / "不必 X,只需 Y" | 反对消除/对抗思路 |
| P7 | "很多人误以为" / "与流行观念相反" / "你可能听说过 X,但..." | 作者明确反常识 |

**5c. evidence 对照型扫描**:
扫描所有 evidence,如 type=contrast 或 summary 含"场景 A...场景 B..."、"工作日...假期..."等对照结构,
关联的 argument 必须 counterintuitive=true。否则自动重标。

**修复动作**:
1. 命中模式但漏判的 argument:重标 counterintuitive=true
2. 同时检查 counterintuitive_insights 是否有对应 C0X 条目;没有则按 schema 新增
3. 重标后必须填三要素:`statement` / `common_belief`(读者朴素期待) / `why_wrong`(为什么常识在这里错)

**列出证据格式**:
```
counterintuitive_insights 数组长度:N
语言模式扫描结果:扫描 K 条 argument
- P1 "既...也..." 命中:[A02], A02 当前 counterintuitive=false → 自动重标 true,新增 C0X
- P5 "取决于情境" 命中:[A02](同上)
- ...
evidence 对照型扫描:M 条 contrast 型 evidence
- E04 (双向例) 关联 A02 已重标
重标后 counterintuitive_insights 长度:N+K
```

---

## 检查 6:边界识别 ≥ 1

**规则**:`boundaries` 数组长度 ≥ 1。

**判定方法**:
1. 计数
2. 不通过时:重新审视 actionable_methods,问"什么时候这个方法不灵";若书内确实没明说,可引入 source_type=inferred 的边界。
   只有存在可核验书外资料时,才使用 source_type=external 并填写来源。

---

## 检查 7:重要性有差异化

**规则**:所有素材的 `importance` 字段不能全是 5(也不能全是同一个值)。

**判定方法**:
1. 统计所有 importance 字段(core_arguments / actionable_methods / counterintuitive_insights / boundaries 各自的)的分布
2. 若某一类全是 5(或全是某一个值),不通过
3. 不通过时:重新评估,严格按"全书核心 / 重要 / 一般 / 次要 / 边角"5 档分配

---

## 检查 8:章节核心节点复核

**规则**:每个**非 ★1 章节**不仅要有 ≥1 条素材覆盖(数量门控),还要捕捉到**该章的 top 3 核心节点**(质量门控)。

**为什么从计数升级**:某章可能 yaml 里有 1 条素材但漏掉了作者真正强调的 2-3 个核心节点。"睡懒觉双向"这种例子的丢失就是因为章节级覆盖只检查"≥1 条"而不是"核心节点是否捕捉"。

**判定方法**:
1. 对每个非 ★1 章节,**读 `parse_output.json` 中该 chapter 的关键段落标识**:
   - 章节开头(通常是问题陈述或核心论断)
   - 各个小标题(粗体/h-tag,作者用结构信号告诉读者"这一段重要")
   - 作者明示语言("关键""重要""注意""核心""值得记住""一个常见误解")
   - 章末总结段(常含"本章要点""请记住"等)
2. 从这些段落提取**作者本章 top 3 想让读者带走的内容**(可以是论点/方法/反直觉/对照例/边界等)
3. 对照 `core_extracts.yaml` 中 `chapter_id: "chNN"` 的所有素材,核对 top 3 是否都有对应捕捉:
   - 论点 → core_arguments
   - 方法 → actionable_methods
   - 反直觉 → counterintuitive(或 argument.counterintuitive=true)
   - 对照例 / 重要案例 → evidence(优先 type=contrast / case)
   - 边界 → boundaries
4. 漏的 top 3 节点 → 不通过,**回到 chapter.text 补提取**

**列出证据格式**:
```
章节核心节点复核:33 章逐章核对
- 第 2 章「选择点」:
  · top 3 识别:① 选择点框架(method)② workability/双向(argument + counterintuitive)③ 行动 vs 感觉(argument)
  · yaml 覆盖:① M08 ✅ ② A02 ✅ 但 counterintuitive=false ⚠️;E04 双向例 ✅ ③ 缺失 ⚠️
  · 处理:A02.counterintuitive 改 true,新增 C09;补提取 ③ 为新 argument。重跑…
- 第 3 章「控制的黑洞」:
  · top 3 识别:① 控制反噬(诊断核心)② 白熊实验(experiment)③ 经验性回避数据(data)
  · yaml 覆盖:① A01 ✅ ② E01 ✅ ③ E03 ✅
  · 通过 ✅
- ...
```

---

## 检查 9:对照例 / 双向例审计

**规则**:任何 type=contrast 或包含双向对照的 evidence,关联的 argument 必须 counterintuitive=true,且 Stage 4 渲染时这条 evidence **不能被舍弃**。

**为什么要这一项**:作者用对照例(双向例 / 工作日 vs 假期 / 对照组 vs 实验组)就是为了打破二元思维。这是反直觉的"教学利器"——丢掉对照例 = 丢掉作者最有力的 illustration。

**判定方法**:
1. 扫描所有 evidence,如 type=contrast 或 summary 含下列模式,标为「对照型 evidence」:
   - "场景 A 是 X,场景 B 是 Y"
   - "工作日...假期..." / "在 X 中是 A,在 Y 中是 B"
   - "对照组 vs 实验组" / "第一次 vs 第二次"
2. 对每条对照型 evidence:
   - 关联的 argument 必须 counterintuitive=true(否则自动重标)
   - Stage 4 渲染该章时,**这条 evidence 必须出现在产出里**(自检在最终质检阶段二次核对)
3. 每条对照型 evidence 在 `core_extracts.yaml` 里**显式标注** type 为 contrast(便于 Stage 4 识别 + 优先渲染)

**列出证据格式**:
```
对照型 evidence 审计:
- E04「睡懒觉:工作日为回避而赖床=偏离;假期享受赖床=趋向」(type=contrast,关联 A02)
  · A02.counterintuitive:false → 自动重标 true ✅
  · type 字段:case → 改为 contrast ✅
  · Stage 4 渲染必须出现 ✅(由最终质检在 breakdown.md 中 grep 验证)
- E05「脑中排练演讲:办公室=趋向;在家面对所爱的人时=偏离」(type=contrast,关联 A02)
  · 同上处理 ✅
共发现 K 条对照型 evidence,全部正确标记。
```

---

## 自动修复策略

| 失败检查 | 自动修复动作 |
|---|---|
| 检查 1 evidence 缺失 | 重新读问题章节,提取实际论据 |
| 检查 2 四要素缺失 | 补全;若原文真没有,移出 actionable_methods,改入 core_arguments 或 counterintuitive_insights |
| 检查 3 raw_quote 搜不到 | 回 chapter.text 重新找原文,改写到能命中为止 |
| 检查 4 discarded 不足 | 主动审视 toc,找还能砍的章节/段落 |
| 检查 5a 数量不足 | 回头扫 core_arguments 找 counterintuitive=true 的 |
| 检查 5b 语言模式漏判 | 命中模式但 counterintuitive=false 的 argument,自动重标 + 新增 C0X |
| 检查 5c 对照型 evidence 漏判 | 关联 argument 重标 + evidence type 改 contrast |
| 检查 6 数量不足 | 重审 actionable_methods,找"什么时候不灵";书内确实没明说则用 inferred,有可靠来源才用 external |
| 检查 7 全 5 星 | 按 5 档重新评级 |
| 检查 8 章节核心节点漏抓 | 读 chapter.text 关键段落,补提取 top 3 节点为新素材 |
| 检查 9 对照例标记错误 | 重标 evidence type=contrast + 关联 argument counterintuitive=true |

**最大修复轮数:3 轮**。3 轮后仍有项不通过,**诚实暴露给用户**:

```
[自检多轮后仍未通过]

⚠️ 检查 X 在 3 轮修复后仍未通过:
   原因:[具体说明]
   建议:[让用户决定如何处理]

请用户审核此问题再继续。
```

---

## 阶段 4(拆书产出)的最终质检

在生成 `breakdown.md` 后,对照 `quality-standards.md` 末尾的"自检 Checklist"逐项核对,
不通过项必须修改 `breakdown.md`,直到全部通过才能宣告完成。
