# M7 架构决策记录

> 记录 M7 关键技术决策、备选方案、优缺点与选择理由。  
> 这些是设计决策，不代表已实现。  
> 状态：`提议 / 已接受（设计阶段） / 待验证 / 推迟`。

## ADR-001：AI 分析采用 AST + LLM 混合，而不是 LLM-only

### 状态

已接受（设计阶段）。

### 背景

M1 已有 `StaticFacts`、`GenericTrace`、`ExecutionTrace`，但 M7 要从用户代码提取算法类型、结构、变量、操作。  
LLM 擅长语义解释，但不擅长保证变量名、行号、结构存在性等事实。

### 备选方案

| 方案 | 优点 | 缺点 |
|---|---|---|
| A. LLM-only | 实现快、能处理自然语言思路 | 幻觉变量/行号/结构；不可校验；提示注入风险高 |
| B. AST-only | 事实可靠、可测试、无隐私外发 | 难以理解算法意图、变量角色、教学表达 |
| C. AST + LLM | 事实由 AST 保证，语义由 LLM 补充；可校验 | 仍需处理 LLM 失败/不一致；实现量中等 |

### 决策

采用 **C：AST + LLM 混合**。

- AST/`CodeFeatures` 是事实来源；
- LLM 只输出“解释/建议”，必须通过 schema 和 cross-check；
- 无 LLM 时仍能产出低置信度静态草案；
- 不把 LLM 输出当成执行事实。

### 后果

- 需要新增 `CodeFeatureAnalyzer`，不能只改 `StaticFacts`；
- 需要 `AnalysisValidator` 做变量/行号/枚举交叉检查；
- 需要提示词、usage 统计、失败降级；
- 需要教师审核。

### 重新评估条件

- 如果 LLM 连续无法通过校验，考虑缩小到静态模式；
- 如果 AST 特征不足以解释常见算法，考虑增加受限的代码模式库，而不是放宽 LLM 权限。

---

## ADR-002：组件匹配以确定性 Matcher 为主，LLM 只给 visual intent

### 状态

已接受（设计阶段）。

### 背景

M6 已有 27 个机器可读 `ComponentCapability` 和 `/api/v1/components`。  
M7 需要把算法分析映射到组件组合，而不是让 LLM 直接生成 Vue 模板。

### 备选方案

| 方案 | 优点 | 缺点 |
|---|---|---|
| A. LLM 直接选组件 | 灵活 | 可能选不存在的 kind；缺少 required_data；不可复现；难测试 |
| B. 纯规则 Matcher | 可测试、可解释 | 对模糊算法意图不灵活 |
| C. Matcher + LLM visual intent | 规则保证合法性，LLM 提供教学意图 | 需要两个阶段和冲突合并 |

### 决策

采用 **C**：

- LLM 的输出只包含 `visual_intent`（例如“show window”“show stack”），不直接决定最终 Vue 组件；
- `ComponentMatcher` 查询 M6 能力目录，按结构/操作/required_data/布局评分；
- 最终 `VisualPlan` 只能使用目录中 `implemented=True` 的 kind；
- 未知 kind 直接拒绝；
- 教师可覆盖，但仍必须通过目录和数据校验。

### 后果

- 匹配逻辑可单测、可解释；
- LLM 不能绕过能力目录；
- 需要 `ComponentMatch` 的 reasons/missing 字段给教师看；
- 需要布局模板注册表，避免复杂自动布局。

### 重新评估条件

- 如果规则匹配经常无法覆盖，可增加“候选集合 + LLM 排序”，但最终仍由 Matcher 校验；
- 不允许退化为“LLM 直接输出任意组件 JSON”。

---

## ADR-003：SemanticAdapter 采用混合模式 D，LLM 只生成声明式计划

### 状态

已接受（设计阶段），核心决策。

### 背景

M1 目前只有 Two Sum / Binary Search 手写语义适配。  
M7 需要处理新算法，同时保证真实执行、可验证、可降级。

### 备选方案

#### A. 预置适配器库

按算法类型选择手写 adapter。

- 优点：最可靠、可测试、性能好；
- 缺点：无法泛化；每新增算法要写代码；
- 适用：Two Sum、Binary Search、未来高价值算法。

#### B. LLM 生成 SemanticAdapter 代码

LLM 生成 Python 类，系统执行。

- 优点：理论上最灵活；
- 缺点：
  - 生成代码不可验证；
  - 可能执行任意逻辑、读取文件/网络；
  - 难以测试和复现；
  - 与 LocalSandbox 的信任边界冲突；
- 结论：**M7 拒绝**。

#### C. 通用执行事件 + 结构化语义规则

用声明式规则解释真实事件。

- 优点：安全、可校验、可复用、可测试；
- 缺点：规则表达能力有限；复杂算法覆盖不足；
- 适用：M7 核心。

#### D. 混合：预置 adapter + 通用规则 + LLM 建议 + generic fallback

- 优点：兼顾可靠性、扩展性和安全性；
- 缺点：实现复杂度中等；
- 适用：M7 推荐。

### 决策

采用 **D**，并明确优先级：

```text
1. 现有 Two Sum / Binary Search adapter（最高优先）
2. Pattern-based SemanticPlan（常见模式，高置信度）
3. LLM-proposed SemanticPlan（JSON，需校验，needs_review）
4. GenericCodeTraceAdapter（L0 兜底）
```

LLM **不生成可执行 Python 代码**，只生成 `SemanticPlan` JSON。  
`PlanInterpreter` 是可信代码，只读真实事件和允许的变量。

### 证据链约束

本决策成立的前提是 M1 事件足够支撑计划。实际核对后确认：

- `call` 事件没有 `locals_after`、没有 `changed`；
- `line` 的 `locals_after` 由同 frame 下一个事件确认；
- `return/exception` 的 `changed` 为空；
- `locals` 是 SafeSerializer 快照，可能截断/unsupported；
- set 被转成排序 list，不能恢复插入顺序；
- `BranchArc` 是 sequential + AST 行号推断，不是运行时分支 ID。

因此：

- `SemanticRule` 必须声明 `criticality/requires_after/allow_truncated`；
- 不允许假设每个事件都有完整 after；
- core 规则缺证据 → `GENERIC`，不能标 `PARTIAL` 算法演示；
- auxiliary 缺失才允许 `PARTIAL`，并显示 warning；
- 每个 CaseRun 独立 `SemanticRunReport`。

### 原型门槛

必须先做 **M7-4A**，并拆成两段：

- **4A-1 语义证据**：
  - 只用人工编写的 Valid Parentheses `SemanticPlan` JSON；
  - 只验证 stack push/pop/compare/return 与 evidence；
  - 只依赖 M7-1，可与 M7-2/M7-3 并行；
  - 不写 PatternSynthesizer、不接 LLM、不做播放器。
- **4A-2 播放集成**：
  - 依赖 M7-3 审核后的 VisualPlan；
  - 复用现有 Vue 播放器/VisualHost；
  - 不重构播放器、不新增组件。

**4A 总门槛 = 4A-1 + 4A-2 都通过。**  
4A 不通过，不允许进入 4B/4C/4D。  
4D（LLMPlanProposer）是增强功能，不参与 M7 核心验收，默认关闭。

### 后果

- 需要 `SemanticPlan` DSL 和解释器；
- 需要 `PatternPlanSynthesizer`；
- 需要 `PlanTraceAdapter` 和 `GenericCodeTraceAdapter`；
- 需要 `SemanticPlanValidator`；
- 复杂算法可能只能 L0/L3 实验；
- 现有 Two Sum/Binary Search 不迁移，避免回归。

### 重新评估条件

- 如果规则 DSL 覆盖不足，优先扩展规则/模式库；
- 如果确实需要生成代码，必须引入沙箱、代码审计、人工确认和独立执行环境，不能在本轮直接做。

---

## ADR-004：不允许 LLM 生成并执行 Vue 模板或任意代码

### 状态

已接受。

### 备选方案

| 方案 | 风险 |
|---|---|
| LLM 生成 Vue 模板 | XSS、任意逻辑、无法审查、破坏组件协议 |
| LLM 生成 Python adapter 并执行 | 任意代码执行、绕过沙箱、不可复现 |
| LLM 生成 JSON VisualPlan/SemanticPlan | 可 schema 校验、可白名单、可审核 |

### 决策

只允许 LLM 生成**受限 JSON**：

- `AlgorithmAnalysis`
- `SemanticPlan`
- `visual_intent`

不允许生成：

- Vue 模板/JS；
- Python/任何可执行代码；
- shell 命令；
- 文件路径；
- 网络请求。

### 后果

- 组件仍由 Vue Registry 提供；
- 语义仍由可信解释器执行；
- 需要 JSON schema 校验和组件 kind 白名单；
- 灵活性下降，但安全/可验证性显著提高。

---

## ADR-005：真实执行是 AnimationTrace 的唯一事实来源

### 状态

已接受。

### 背景

现有 M1 已经区分 `ExecutionTrace`（事实）和 `AnimationTrace`（视觉）。  
M7 最大的风险是“AI 生成看起来合理的假轨迹”。

### 决策

- 分析阶段**不执行**用户代码；
- 执行阶段**不调用 LLM 生成轨迹**；
- 每个 `AnimationTrace` 必须能追溯到真实 `ExecutionTrace`：
  - `metadata.execution_trace_id`
  - `program.source_hash`
  - `ExecutionTrace.events`
- 任何 `SemanticOperation` 必须有 `evidence_event_ids`；
- 没有真实事件时，只能返回错误或 L0 代码级演示，不能生成动画步骤。

### 后果

- 执行失败时 UI 必须显示真实错误；
- 不允许“AI 补全缺失事件”；
- 不允许“分析结果直接当 trace”；
- 测试必须验证 source hash/证据链。

---

## ADR-006：分析/审核与项目数据分离，不自动覆盖教师输入

### 状态

已接受。

### 背景

教师原始题目、代码、测试用例是权威输入。  
AI 分析可能错误；如果直接覆盖，会破坏教师工作。

### 决策

- 新增 `analyses` / `analysis_events` 表；
- 分析保存项目**快照**，不写回 `projects/problems/test_cases`；
- 快照至少绑定：
  - 源码 SHA-256；
  - 题目/思路 canonical hash；
  - 测试用例 canonical hash（id/input/expected/source）；
  - 入口函数/`source_style`；
  - 输入绑定；
  - 复合 `snapshot_hash`；
- 教师确认只改变分析的分项 review，不改变项目；
- 分项审核按阶段开放：M7-2 只 analysis，M7-3 加 visual_plan，M7-4 在 4A-1 产出第一份 SemanticPlan 后加 semantic_plan；
- L0 `required_sections=[analysis, visual_plan]`；L1/L2 加 semantic_plan；
- `confirmed_snapshot` 不可变，且绑定 `confirmed_revision / confirmed_analysis_hash / confirmed_visual_plan_hash / confirmed_semantic_plan_hash`；
- 执行只使用确认快照；
- 源码/题目/用例/入口/绑定任一变化 → `stale`；
- 输入未变但 revision/plan hash 变化 → `outdated`；
- 每次编辑增加 `revision`，保留审计事件；
- Run 记录实际使用的 `analysis_id / analysis_revision / analysis_hash / snapshot_hash / visual_plan_hash / semantic_plan_hash`；
- 已确认方案再编辑 → 新 revision + 重新审核，旧 revision 不被覆盖。

### 后果

- 需要新表、列和迁移；
- 需要 UI 区分“项目原始数据”“分析草案”“已确认快照”；
- 教师可以安全地反复分析/拒绝；
- Run 可追溯实际使用的分析版本；
- 旧项目完全不受影响。

---

## ADR-007：AI 自动测试用例推迟到 M8

### 状态

已接受（M7 不做）。

### 背景

测试用例是正确性判断的一部分。  
AI 生成用例如果直接插入，可能把错误预期当成“AC 标准”。

### 备选方案

| 方案 | 风险 |
|---|---|
| M7 自动生成并插入 | 错误预期污染项目；覆盖分支不等于正确性 |
| M7 生成候选用例，教师确认后插入 | 较安全，但增加 UI/验证/正确性讨论 |
| 推迟到 M8 | M7 聚焦分析/组件/语义 |

### 决策

M7 **不实现**自动测试用例生成/插入。  
如果未来做，必须：

- `source=ai_generated`；
- 不自动插入；
- 教师确认；
- 真实执行验证；
- 明确“覆盖不等于正确性证明”。

### 后果

- M7 范围更聚焦；
- 教师仍使用现有测试用例；
- M8 可单独设计测试用例建议。

---

## ADR-008：协议演进只加可选字段，保持旧数据可读

### 状态

已接受。

### 背景

M1～M6 已产生大量 JSON/数据库/前端类型；M7 不能破坏旧数据。

### 决策

- `ExecutionTrace` / `SemanticOperation` / `AnimationStep` 不改旧字段；
- `TraceMetadata` 增加**可选** `analysis_id`、`semantic_plan_id`、`semantic_quality`；
- `VisualState` 增加**可选** `custom` 块和 `VisualKind.CUSTOM`（L0 代码级演示）；
- **不新增** `VisualKind.MAP`；`HashMapView` 继续消费现有 `dict_state`；
- `VisualPlan` 继续 0.1/0.2，不强制升级；
- 新表 `IF NOT EXISTS`；
- `runs.analysis_id` 用 `ALTER TABLE` 迁移，旧记录为 NULL；
- 旧 API 不删不改；
- 新功能用 feature flag 控制。

### 后果

- 旧 JSON 可继续 `model_validate`；
- 旧前端不受影响；
- M7 新字段可被旧前端忽略；
- 需要迁移测试（旧 SQLite 升级）。

### 重新评估条件

- 如果 `VisualState.CUSTOM` 设计不充分，可先不引入，改用 `code + variables + operation` 的现有组合；但不得伪造数组/树/图状态。

---

## ADR-009：M7 先做 L0/L1/L2，L3 实验，L4 推迟

### 状态

已接受。

### 背景

任意算法的自动语义是开放问题。  
树/图/DP/递归/链表的结构投影、别名分析、多结构同步远比数组/栈/队列难。

### 备选方案

| 方案 | 风险 |
|---|---|
| 声称支持所有算法 | 无法验证；大量假语义；维护灾难 |
| 只支持两个算法 | 不符合 M7 目标 |
| 分级支持 | 可控、可验证、可逐步扩展 |

### 决策

- L0：**在 M1 执行器支持且产生有效 `ExecutionTrace` 的前提下**，代码级演示；
  - 仅 Python function/leetcode_class；
  - 不接受 stdin/Java/C++；
  - 要求 `trace_complete=True`、至少一个 line 事件、source hash 一致、最后事件为 return/exception；
  - 主状态用 M7-1 新增的可选 `VisualKind.CUSTOM + CustomState`；不伪造空数组/空树；
  - 不满足 → `CaseRun ERROR`，不生成假 L0；
- L1：数组/字符串/哈希/集合/栈 + 标量（M7 核心）；`queue` 组件可用，但 M7 不承诺队列算法的自动语义；
- L2：双指针/滑动窗口（M7 核心）；
- L3：树/图/DP/链表（实验性，教师确认；部分 M8）；
- L4：递归/调用栈/复杂别名（M8+）。

### 后果

- 对教师诚实：明确“不支持什么”；
- 先交付可验证的通用能力；
- 组件库已有树/图/DP 组件，但“组件存在”不等于“任意代码可自动投影”；
- L0 不是“所有代码”的保证，只覆盖 M1 能真实追踪的代码；
- M8 可以扩展 L3/L4。

---

## ADR-010：M7 功能开关与灰度

### 状态

已接受。

### 决策

- 新分析 API/UI 默认关闭（feature flag）；
- 现有 two_sum/binary_search 路径默认不变；
- 开启后仍保留手动执行路径；
- 分析失败不影响旧流程；
- 新数据库表可保留，不因关闭功能删除。

### 理由

- 降低对现有课堂使用的影响；
- 允许逐步验证 LLM/匹配/计划；
- 出问题可快速回滚 UI/API，不迁移数据。

---

## ADR-011：输入绑定和变量投影只允许白名单/简单路径

### 状态

已接受。

### 背景

用户代码可能有任意对象、别名、动态属性、嵌套结构。  
LLM 很容易把变量错误映射到可视化状态。

### 决策

- 函数参数绑定：按参数名优先，位置绑定需教师确认；
- 变量投影只允许：
  - 简单变量名；
  - 受限的 `obj[key]` / `obj.attr` 路径；
  - 不允许任意表达式、函数调用、导入；
- `SafeSerializer` 已屏蔽用户 `repr/property`，投影只读序列化后的值；
- 无法投影 → `MissingDataView` / L0 兜底，不猜。

### 后果

- 覆盖常见数组/字典/栈/队列；
- 复杂对象/自定义类默认不支持；
- 教师可手动修改变量映射；
- 需要路径解析器和安全测试。

---

## ADR-012：SetView 复用真实组件，不用 HashMapView 冒充

### 状态

已接受，已核对真实代码。

### 背景

M6 协议中有 `SetState`，但审查意见要求确认前端是否真的有 SetView，不能把“协议存在”当成“组件存在”。

### 实际核对

```text
frontend/src/components/SetView.vue            存在
frontend/src/components/registry.ts  set       已注册
algoviz/protocol/visual.py ComponentKind.SET   存在
algoviz/components/capabilities.py SET         已注册
tests/test_m6_capabilities.py / frontend/src/components/m6-components.test.ts 覆盖
```

### 决策

- M7 使用真实 `SetView`；
- `SetState` 来源是真实 Python `set` 经 SafeSerializer 转成的排序 list；
- `SequenceProjection(target="set")` 只做投影，不推断语义；
- 集合添加/删除用 `SET_ADD/SET_REMOVE`，再映射 `INSERT/DELETE`，不是两个语义操作；
- before/after 差集计算 added/removed，不按排序 list 推断插入顺序；
- `SetState.items` 是字符串；混合类型可能碰撞时必须报 gap，不能猜；
- 不把 `HashMapView` 当 SetView；
- 若未来前端移除 SetView，M7 必须明确记录 gap 并选择新的显式 fallback，而不是静默替换；
- `set` 快照是排序 list，计划不依赖插入顺序。

### 后果

- M7-3/M7-4 的 set 依赖有真实代码依据；
- 测试必须验证 `SetView` 消费 `set_state`；
- 组件能力目录与 Vue Registry 的同步测试仍需保留。

---

## ADR-013：M7-4A 手写计划是语义层的硬门槛

### 状态

已接受。

### 背景

声明式 SemanticPlan 的表达力未经验证。  
如果直接写 PatternSynthesizer/LLMPlanProposer，可能在错误假设上构建大量代码。

### 备选方案

| 方案 | 风险 |
|---|---|
| 直接写通用 DSL + LLM | 失败成本高；无法定位是 DSL、解释器还是生成器问题 |
| 先手写一个最小计划 | 范围小、可验证、能最早发现证据不足 |
| 只保留 generic | 无法验证 M7 语义能力 |

### 决策

先做 **M7-4A**，并拆成：

- **4A-1 语义证据**：仅 Valid Parentheses、仅手写 `SemanticPlan` JSON、仅 stack push/pop/compare/return、真实执行、只依赖 M7-1；
- **4A-2 播放集成**：审核后的 VisualPlan + 现有 Vue 播放器/VisualHost；
- 不写 PatternSynthesizer，不接 LLM；
- 4A-1 + 4A-2 都通过才算 4A 通过；不通过 → 停止，不进入 4B/4C/4D。

4A-1 可以最早做，和 M7-2/M7-3 并行；4A-2 必须等 M7-3。这样能最早暴露“声明式计划是否够用”，又不把播放器问题误判为语义问题。

### 后果

- 最早验证 `locals_before/after` 是否足够；
- 最早暴露 `SemanticKind`/投影/质量分级问题；
- 可能需要调整协议，但成本可控；
- 通过后再扩展模式库和 LLM。

---

## ADR-014：阶段依赖以“证据门槛”而非线性编号为准

### 状态

已接受（设计阶段）。

### 背景

原计划把 4A→4B→4C→4D→5 排成单线，导致两个问题：

- 4A 必须先等 M7-1/3，无法最早验证语义证据；
- M7-5 被 4D 阻塞，而 4D 只是 LLM 增强，不是核心能力；
- 4A 的“单元语义”与“播放器集成”混在一起，失败时无法定位。

### 决策

- 4A 拆为 4A-1（只依赖 M7-1）与 4A-2（依赖 M7-3）；
- 4A-1 可与 M7-2/M7-3 并行；
- M7-5 依赖 4A-2 + 4B，不依赖 4D；
- 4C 与 M7-5 可部分并行，M7-6 最终验收前完成；
- 4D 是增强，默认关闭，不参与完成定义；
- M7-7 移到 M8，不进入依赖图。

### 后果

- 最早暴露语义证据不足；
- 4D 失败不阻塞核心交付；
- 阶段图不再是“4D 必须完成才能运行”的假依赖。

---

## ADR-015：SemanticKind、StepType、AnimationStep 分层，禁止重复语义

### 状态

已接受（设计阶段）。

### 决策

- `SemanticKind` 表示算法语义；
- `StepType` 表示播放动作；
- 映射固定，`SemanticPlanValidator` 拒绝任意映射；
- `SET_ADD/SET_REMOVE` 只产生一个语义操作，分别映射 `INSERT/DELETE`；
- `COMPARE/RETURN` 有对应 StepType；
- 不改变旧 `TwoSumTraceAdapter` 的映射；
- 组件不推断语义。

### 后果

- 不会同时出现“SET_ADD 和 INSERT 两个操作”；
- LLM 不能直接决定 StepType；
- 旧 adapter 与新 PlanTraceAdapter 可以并存。

---

## ADR-016：组合约束由能力目录元数据驱动

### 状态

已接受（设计阶段）。

### 决策

`ComponentCapability` 增加可选：
`exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`。  
`ComponentCombinationValidator` 只读元数据；无法表达的规则注册为具名 constraint，不在 Matcher 中按组件名堆 `if`。

### 后果

- 新增组件主要是补目录元数据，不改 Matcher；
- 组合错误可解释、可单测；
- 旧能力目录/API 因字段可选而兼容。

---

## ADR-017：Canonical hash 与 InputBinder 必须“宁可不支持，也不猜”

### 状态

已接受（设计阶段）。

### 决策

- 源码 hash 用原始 UTF-8 字节，不做格式化；
- JSON 使用稳定 key 顺序、固定分隔符、换行归一、NFC、显式 `null`/空字符串、用例顺序和 case_id；
- `snapshot_hash` 包含入口/绑定；绑定模式变化必须 stale；
- InputBinder 只支持参数名/位置-only/尾部默认值/LeetCode class/self；
- keyword-only、`*args`、`**kwargs`、stdin、缺参、多 key 明确 unsupported/ERROR；
- `by_position` 必须教师显式确认，不能自动猜测。

### 后果

- hash 可复现，不会“格式化后洗白”；
- 错误绑定会明确失败，不会静默跑错输入；
- 需要 canonical/InputBinder 的固定向量测试。

---

## 14. 决策汇总

| 决策 | 结论 |
|---|---|
| ADR-001 | AST + LLM 混合分析 |
| ADR-002 | 确定性能力匹配 + LLM visual intent |
| ADR-003 | 现有 adapter > 模式计划 > LLM 计划 > generic fallback |
| ADR-004 | 不允许 LLM 生成/执行 Vue/Python |
| ADR-005 | 真实执行是唯一轨迹来源 |
| ADR-006 | 分析/审核独立存储，不覆盖项目 |
| ADR-007 | 自动测试用例推迟到 M8 |
| ADR-008 | 只加可选字段/表，旧数据兼容 |
| ADR-009 | L0/L1/L2 核心，L3 实验，L4 推迟 |
| ADR-010 | 新功能默认关闭、可回滚 |
| ADR-011 | 输入绑定/变量投影白名单化 |
| ADR-012 | SetView 复用真实组件，不冒充 HashMapView |
| ADR-013 | M7-4A 手写计划是语义层硬门槛（4A-1 + 4A-2） |
| ADR-014 | 阶段依赖以证据门槛为准；4D 增强、M7-7 推迟 M8 |
| ADR-015 | SemanticKind/StepType/AnimationStep 分层，禁止重复语义 |
| ADR-016 | 组合约束由能力目录元数据驱动 |
| ADR-017 | Canonical hash/InputBinder 宁可不支持也不猜 |

这些决策共同保证：

**AI 可以参与分析和规划，但不能成为执行事实的来源，也不能绕过组件协议和教师确认。**
