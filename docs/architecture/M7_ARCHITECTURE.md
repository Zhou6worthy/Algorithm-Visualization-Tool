# M7 架构设计：AI 自动算法分析与可视化生成

> 本文是 M7 的架构设计，不是已实现功能。  
> 标记约定：**[已存在]** 表示 M1～M6 代码中已有；**[M7 计划]** 表示本轮设计、尚未编码；**[待验证]** 表示必须通过真实执行或浏览器测试确认。

## 1. M7 目标与边界

### 1.1 目标

M7 要让系统从：

```text
教师手工选择 two_sum / binary_search
→ 预置 Profile
→ 真实执行
→ 固定 VisualPlan
```

进一步发展为：

```text
教师输入题目、Python 源码、测试用例、可选思路
→ AI + AST 分析算法结构与关键操作
→ 查询 M6 ComponentCapability Registry
→ 提出 VisualPlan 与 SemanticPlan
→ 教师审核/修改/确认
→ 真实执行用户代码
→ 用已确认的语义计划生成 AnimationTrace
→ 复用现有课堂播放与 VisualHost
```

核心不是“让 AI 直接生成动画”，而是：

**AI 负责理解与规划，真实执行负责事实，教师负责确认。**

### 1.2 M7 明确不做

- 不让 LLM 生成并执行任意 Python / Vue 代码。
- 不让 AI 生成执行轨迹、结果或复杂度证明。
- 不新增大量具体算法 Tracer 来“假装通用”。
- 不实现完整的多语言（Java/C++）。
- 不把 LocalSandbox 说成生产级安全沙箱。
- 不在 M7 核心范围实现 AI 自动生成/修改测试用例。
- 不重写 M1～M6 的 Trace、VisualState、VisualPlan、播放器和组件实验室。

### 1.3 分级支持，避免过度承诺

M7 采用“能力分级”，而不是声称任意算法都能完整可视化：

| 级别 | 能力 | M7 定位 |
|---|---|---|
| L0 | 代码级演示：代码行 + 关键变量 + 通用操作，不声称算法语义 | M1 能真实追踪的 Python 代码的兜底 |
| L1 | 数组/字符串/哈希表/集合/栈 + 标量变量 + 指针/区间 | M7 核心可交付 |
| L2 | 双指针/滑动窗口 + 常见循环/分支模式 | M7 核心可交付 |
| L1 附加 | `queue` 组件可用，但 M7 不承诺队列算法的自动语义 | 组件能力 ≠ 语义模式 |
| L3 | 树/图/DP/链表的结构化投影 | 实验性，需教师确认；部分推迟到 M8 |
| L4 | 任意递归/调用栈/复杂别名分析 | 不作为 M7 承诺 |

**即使分析失败，系统也必须至少能明确报告“不支持什么”，而不是生成假动画。**

## 2. 当前架构审计（以实际代码为准）

### 2.1 已确认可复用的执行与语义链路

**[已存在]**：

```text
PythonExecutionAdapter.prepare()
  → LocalSandbox.run()
  → harness.py + PythonTraceCollector
  → GenericTrace（真实事件 + 分支弧）
  → StaticAnalyzer.analyze() / annotate_arcs()
  → SemanticAdapter.analyze(generic, static, context)
  → ExecutionTrace（events + semantic_ops + validation）
  → TraceAdapter.adapt(execution)
  → AnimationTrace（Trace）
```

关键代码：

- `algoviz/execution/orchestrator.py`
  - `M1Executor.run_function(...)` 已接受调用方传入的 `semantic` 和 `trace_adapter`。
  - 这是 M7 插入动态语义计划的**现成扩展点**。
  - `M1Executor.run_two_sum(...)` 保留为兼容入口。
- `algoviz/execution/profile_case_runner.py`
  - `ProfileCaseRunner` 通过 `AlgorithmProfile.semantic_factory()` 和 `trace_adapter_factory()` 构造适配器。
  - 每个用例独立 `run_id`、独立 `ExecutionTrace`。
- `algoviz/protocol/execution.py`
  - `ExecutionEvent` 有 `locals_before / locals_after / after_event_id / changed`。
  - `SemanticOperation` 必须带 `evidence_event_ids`。
  - `ExecutionTrace.semantic_quality` 目前只有 `specific / generic`。
- `algoviz/execution/validator.py`
  - 已校验 event 连续性、source hash、终态、证据 ID、return 值一致。
  - M7 需要在其上增加“语义计划校验”，不能替代它。

### 2.2 已确认可复用的教学与工作台链路

**[已存在]**：

- `AlgorithmProfile` 数据类：`visual_profile / semantic_factory / trace_adapter_factory / prepare_case / hints_builder / entry_point`。
- `ProfileCaseRunner`：真实执行多用例。
- `build_classroom_deck()`：把 `CaseRun` 转成 `ClassroomDeck`。
- `WorkbenchRunService`：后台线程执行、写 SQLite、生成课堂数据。
- `WorkbenchStore`：projects / problems / test_cases / runs / case_runs。
- `PlaybackController` 和 Vue `usePlayback`：教师手动与自动播放共用同一 `AnimationTrace`。
- VisualHost / ComponentRegistry / 27 个 Vue 组件 kind。

### 2.3 已确认可复用的 M6 组件能力

**[已存在]**：

```text
algoviz/components/capabilities.py
  ComponentCapability
  ComponentCapabilityRegistry
  build_default_capability_registry()
  get_capability_registry()

algoviz/components/api.py
  GET /api/v1/components
  GET /api/v1/components?structure=...
  GET /api/v1/components?operation=...
  GET /api/v1/components?category=...
  GET /api/v1/components/{kind}
```

`ComponentCapability` 字段：

```text
component_kind / component_name / category
supported_structures / supported_operations
required_data / optional_data / supported_highlights
layout_requirements / example_usage / protocol_version / implemented

# M7-3 计划新增（可选，默认空；旧 API 兼容）
exclusive_group / required_inputs / compatible_components
projection_sources / composition_constraints
```

### 2.4 已确认可复用的 AI 基础设施

**[已存在]**：

- `AIClient`：
  - DeepSeek OpenAI 兼容客户端；
  - `chat_json()` 支持 JSON 输出、截断重试、失败降级；
  - `start_usage()/finish_usage()` 记录调用状态；
  - 不负责 schema 校验。
- `TaskParser`：
  - 目前只把自然语言映射到 18 个预置算法；
  - 不是“分析任意用户代码”的组件，M7 不应复用它的算法枚举逻辑。
- `AIClient.available`：
  - 受 `DEEPSEEK_API_KEY` 和 `ALGOVIZ_AI_MODE` 控制。
- `.env` 已配置本地 Key，但 M7 设计不读取、不输出 Key。

### 2.5 发现的真实缺口

| 缺口 | 实际代码情况 | M7 影响 |
|---|---|---|
| 没有任意代码分析模型 | 只有 `TaskParser` → 18 个预置算法 | 需要新的 `AlgorithmAnalysis` 协议 |
| 没有声明式语义计划 | 只有 Two Sum / Binary Search 手写语义 | 需要 `SemanticPlan` + 解释器 |
| 没有通用状态投影 | 现有 adapter 手写 `VisualState` | 需要受控 `ProjectionPlan` |
| `WorkbenchRunService` 固定 `get_profile(algorithm)` | 只支持静态注册的两个 Profile | 需要动态 Profile 或可注入 resolver |
| `WorkbenchStore` 没有 analysis 表 | 只有 project/problem/case/run | 需要新表与迁移 |
| `ProblemPayload.algorithm` 是必填字符串 | 前端下拉只有两个选项 | 需要分析流程，不强制改旧表单 |
| `VisualState` 必须有主状态块 | 无法只展示“代码 + 变量” | M7-1 新增 `VisualKind.CUSTOM` + `CustomState` |
| `VisualKind` 没有 MAP/CUSTOM | 纯 map 只能借用 `array + dict_state` | 只新增 `CUSTOM`；不新增 `MAP`，`HashMapView` 继续消费 `dict_state` |
| `TraceMetadata` 没有分析/计划来源 | 只有 `execution_trace_id` | 建议新增可选 `analysis_id / semantic_plan_id` |
| `ComponentCapabilityRegistry.query` 只支持单条件 | `structure` 或 `operation` 单值 | M7 匹配器在内存中做多条件评分 |
| `StaticFacts` 没有读写集合/调用图 | 只有 loops/branches/assignments/returns | 新增 M7 `CodeFeatureAnalyzer`，不改 M1 |
| `AIClient.chat_json` 不校验 schema | 只保证 JSON 对象 | 新增 M7 `AnalysisValidator` |

### 2.6 文档与代码差异记录

- M6 报告说“27 个组件能力/27 个 Vue kind”：实际代码一致（`ComponentKind` 共 27 个，含 `CUSTOM`）。
- M6 报告说“协议示例明确标注”：实际 `gallery` 页面有 `sample-warning`，代码一致。
- M5 报告说“Two Sum / Binary Search 完整闭环”：实际 `ProfileCaseRunner + WorkbenchRunService` 一致。
- **未发现**“AI 自动分析”已实现的代码；M7 是新工作。
- **`VisualKind.CUSTOM` 与 `CustomState` 的真实状态（本轮重新核对）**：
  - `algoviz/protocol/events.py` 的 `VisualKind` 只有 `array/tree/graph/matrix/string/linked_list/stack/queue/set`；
  - **没有** `VisualKind.CUSTOM`，**没有** `VisualKind.MAP`；
  - `VisualState` 没有 `custom` 字段，且 `_check_block` 要求 `kind` 必须有对应状态块；
  - `algoviz/protocol/visual.py` 有 `ComponentKind.CUSTOM`，前端 `registry.ts` 有 `custom`，`CustomView.vue` 存在；
  - `VisualHost.vue` 可以解析并渲染 `custom` 组件，`CustomView.vue` 只读取 `options.note` / `state.note`；
  - **结论：组件层有 CUSTOM，状态协议层没有 CUSTOM。** 所以 L0 不能假装 `VisualKind.CUSTOM` 已存在，也不能用空数组/空树冒充主状态。
  - M7 决策：在 **M7-1** 增加可选 `VisualKind.CUSTOM` + `CustomState`（`heading/note/reason`），复用现有 `CustomView`；`CustomView` 需加一个最小的 `state.custom.note` 读取 fallback，不重写组件；旧 trace 不需要迁移。
  - **不新增 `VisualKind.MAP`**：现有 `HashMapView` 消费 `VisualState.dict_state`，主 kind 仍可用 `array` 或 `string`；新增 MAP 只会制造第二套 map 主状态，收益不足。
- **SetView 复核**：M6 代码中确实存在 `frontend/src/components/SetView.vue`，并在 `registry.ts` 注册为 `set`，`ComponentKind.SET` 与能力目录也已注册。
  - 因此 M7 不需要“用 HashMapView 冒充 SetView”；
  - 但 M7 仍需新增 `set_state` 投影，并验证 `SetView` 能消费它；
  - “SetState 协议存在”与“前端组件存在”这次已分别核对，不能只凭协议推断。

### 2.7 执行证据契约与限制（本轮审查修订）

这一节是本轮最重要的修订。M7 的 `SemanticPlan` 不能假设“每个事件都有完整局部变量快照”。

#### 实际由 M1 提供的事实

| 事件 | `locals_before` | `locals_after` | `after_event_id` | `changed` | 说明 |
|---|---|---|---|---|---|
| `call` | 有（当前 frame 快照） | **无** | **无** | **空** | 不能从 call 事件直接读 after |
| `line` | 有（执行该行前） | **由同 frame 下一个事件确认** | 有 | 仅确认后才有 | 最后 pending line 可能没有 after |
| `return` | 有 | 与 before 相同 | 无 | 空 | 带 `return_value` |
| `exception` | 有 | 与 before 相同 | 无 | 空 | 带 exception 信息；return 可能 `is_unwind` |

关键代码依据：

- `PythonTraceCollector.trace/_handle/_finalize_pending` 记录 `locals_before`；
- `line` 的 `locals_after` 由同一 frame 的下一个事件补写；
- `call` 事件只写 `before`，没有 `after`；
- `return/exception` 的 `before/after` 都是当前快照；
- `changed` 只在 `_finalize_pending` 中计算，且只对 line 事件；
- 如果追踪结束时仍有 pending line，`trace_complete=False`，不会假装完成。

#### 快照是“序列化后的 frame locals”，不是完整对象图

`SafeSerializer.serialize_locals(frame.f_locals)`：

- 最多保留 `max_locals_keys=50` 个 key；
- 每个值受 `max_value_bytes` / 总预算限制；
- `set` 被转成**排序后的 list**，不能据此恢复插入顺序；
- `dict` 的非原始 key 会被跳过，key 转成字符串；
- 自定义对象默认 `unsupported`，不读 property/repr；
- 截断会产生 `{"$truncated": ...}`，不可序列化会产生 `{"$unsupported": ...}`；
- `changed` 是对序列化快照的浅比较，不是绝对可靠的“唯一变化来源”。

#### `BranchArc` 的边界

- `PythonTraceCollector._build_arcs` 先产生 sequential arcs；
- `StaticAnalyzer.annotate_arcs` 再用 AST 行范围标记 `if_true/if_false/loop_back`；
- 这是**基于行号与 AST 的推断**，不是运行时分支 ID；
- M7 规则可以使用 `branch_kind`，但必须同时检查 `condition_text`、行号和实际事件，不能把 arc 当成完整语义证明。

#### 对 SemanticPlan 的硬约束

1. 规则必须声明 `requires_after`：
   - 需要操作后状态的规则，若 `locals_after` 缺失/未确认，**不能生成“成功”的 core op**；
   - 只能记录 `SemanticGap`，并按质量规则降级。
2. 不允许从任意下一个事件推断 after：
   - 只允许使用 `after_event_id` 指向的同一 frame 事件，或同一 frame 的 `next_event.locals_before`；
   - 不能跨 frame；
   - 不能从 `call` 事件读 after。
3. 规则必须检测截断/unsupported：
   - 选择的结构变量包含 `$truncated` / `$unsupported` 时，core rule 不能声称完整；
   - 组件应显示 `MissingDataView` 或降级。
4. `set` 操作必须用 before/after 的**集合差**：
   - 不能依赖遍历顺序；
   - 元素类型受 SafeSerializer 支持范围限制。
5. `dict` 的 key 视为字符串：
   - 非原始 key 无法恢复，不能作为可靠可视化依据。
6. 栈的 list 顺序可用（栈顶在末尾）；
   - 队列虽已有 `QueueView`/`QueueState`，但 M7 不承诺队列语义模式；
   - 嵌套元素可能是 dict/unsupported，投影需检查。
7. `changed` 只能作为辅助提示：
   - core rule 应显式比较 before/after 的目标变量；
   - 不能只依赖 `changed` 判断“操作发生”。

#### 需要扩展的信息（如果后续需要）

M7 不修改 M1；如果验证发现证据不足，优先用现有事件 + 更严格的规则解决。  
只有在确实无法满足时，才考虑**可选、向后兼容**的扩展：

```text
SemanticOperation.snapshot_before / snapshot_after
  （仅由 M7 的 PlanInterpreter 填充，供审计；不是 M1 事件字段）

SemanticRule.requires_after / criticality / allow_truncated
```

这些扩展必须由 M7-4A-1 语义证据原型验证后再决定，不能预先假设需要。

## 3. 总体数据流

```text
Project Snapshot (problem + source + cases)
        │
        ▼
M7 StaticFeatureAnalyzer (AST, trusted)
        │  CodeFeatures
        ▼
M7 Analyzer
   ├─ deterministic heuristic analysis
   └─ optional AIClient.chat_json (bounded, schema)
        │  AlgorithmAnalysis (validated)
        ▼
M7 AnalysisValidator
        │  status = needs_review / unsupported / failed
        ▼
M7 ComponentMatcher
        │  queries M6 capability registry
        ▼
VisualPlanProposal + ComponentMatch[]
        │
        ▼
M7 PlanSynthesizer
   ├─ existing adapter decision (two_sum / binary_search)
   ├─ pattern-based SemanticPlan
   ├─ LLM-proposed SemanticPlan (validated)
   └─ generic fallback plan
        │
        ▼
Teacher Review (分项 edit / confirm / reject)
        │  section decisions + confirmed snapshot + revision + plan hashes
        ▼
M7 AnalysisReviewService
        │  only after required sections confirmed
        ▼
M7 AnalysisRunService
        │  dynamic AlgorithmProfile
        ▼
ProfileCaseRunner / M1Executor.run_function()
        │  real execution only
        ▼
ExecutionTrace
        │
        ├─ existing SemanticAdapter (two_sum / binary_search)
        └─ PlanInterpreterSemanticTracer (generic plan)
        ▼
SemanticOperation[]
        │
        ├─ existing TraceAdapter
        └─ PlanTraceAdapter / GenericCodeTraceAdapter
        ▼
AnimationTrace
        ▼
build_classroom_deck()
        ▼
ClassroomDeck
        ▼
现有 Workbench API / Playback / VisualHost / 组件实验室
```

**分析阶段不执行用户代码。执行阶段不调用 LLM 生成轨迹。**

## 4. 新增模块与职责

建议目录（**唯一职责版本**）：

```text
algoviz/protocol/analysis.py       # 所有 M7 协议模型，不执行业务

algoviz/analysis/
  __init__.py
  code_features.py       # CodeFeatureAnalyzer（纯 AST 事实）
  analyzer.py            # AlgorithmAnalyzer（静态 + 可选 LLM，不落库）
  prompts.py             # M7 专用提示词
  validator.py           # AnalysisValidator / SemanticPlanValidator
  canonical.py           # canonical JSON / snapshot hash / plan hash
  input_binder.py        # InputBinder（参数绑定，不执行）
  matcher.py             # ComponentMatcher
  layout_templates.py    # LayoutTemplateRegistry
  combination.py         # ComponentCombinationValidator
  plan_synthesizer.py    # 模式库（4B/4C）
  projection.py          # ProjectionPlan 应用
  plan_interpreter.py    # SemanticPlan -> SemanticOperation[]
  trace_planner.py       # SemanticOperation -> AnimationTrace
  profile_factory.py     # DynamicAlgorithmProfile
  store.py               # AnalysisStore（只做 analyses/analysis_events 持久化）
  service.py             # AnalysisService（创建/编辑/分析草稿；不审核、不运行）
  review.py              # AnalysisReviewService（分项审核/整体确认；不分析、不运行）

algoviz/workbench/
  analysis_api.py        # FastAPI 路由，只做 HTTP 映射
  analysis_run_service.py# AnalysisRunService（已确认方案 -> 真实执行）
```

**明确不创建**：

```text
algoviz/workbench/analysis_service.py
```

原因：它会与 `algoviz/analysis/service.py` 形成两个“AnalysisService”，并把分析编排、审核、运行混在一起。M7 不使用这个路径。

### 4.1 职责边界（唯一划分）

| 模块 | 唯一职责 | 明确不负责 |
|---|---|---|
| `CodeFeatureAnalyzer` | AST 事实：签名、读写、下标、循环/分支、调用、容器候选、绑定候选 | 不调用 LLM、不执行代码、不判断输出 |
| `AlgorithmAnalyzer` | 把静态事实 + 可选 LLM 解释合并成 `AlgorithmAnalysis`；不落库 | 不持久化、不审核、不生成 VisualPlan/SemanticPlan |
| `AnalysisValidator` | schema、变量/行号/枚举/组件 kind、证据一致性 | 不保证算法正确性、不做教师确认 |
| `CanonicalHasher` | source/problem/cases/entry/binding/plan 的 canonical hash | 不做业务判断、不执行代码 |
| `InputBinder` | 把 case 输入绑定为入口参数；失败返回明确错误 | 不猜测、不执行、不读 stdin |
| `AnalysisStore` | `analyses` / `analysis_events` 的读写与迁移 | 不调用 LLM、不做审核决策、不运行 |
| `AnalysisService` | 创建分析、调用 Analyzer、编辑草稿、revision/artifact hash | 不审核、不确认、不运行 |
| `AnalysisReviewService` | 分项 decision、整体确认、stale/revision 校验、确认快照 | 不调用 LLM、不重新分析、不执行 |
| `ComponentMatcher` | 从能力目录选择组件与布局模板 | 不生成 Vue 代码、不做语义解释 |
| `ComponentCombinationValidator` | 组合硬约束/警告 | 不评分配件、不生成布局 |
| `PlanSynthesizer` | 从模式生成 `SemanticPlan`（4B/4C） | 不执行用户代码、不编造事件 |
| `PlanInterpreter` | 用真实事件解释计划，生成 `SemanticOperation` | 不发明事件、不执行字符串 |
| `PlanTraceAdapter` | `ExecutionTrace` + plan -> `AnimationTrace` | 不重新执行、不跨 frame 取 after |
| `GenericCodeTraceAdapter` | L0 代码级降级 | 不冒充算法语义、不伪造结构 |
| `DynamicProfile` | 实现 `AlgorithmProfile` 接口 | 不改 `AlgorithmProfile` 定义 |
| `AnalysisRunService` | 确认后的真实执行、课堂数据、Run 追溯字段 | 不分析、不审核、不改现有 run 语义 |
| `analysis_api.py` | HTTP 路由、状态码映射 | 不写分析/审核/执行业务逻辑 |

## 5. 核心数据模型

以下模型是 M7 计划新增，不是现有代码。建议放在 `algoviz/protocol/analysis.py`，全部使用 Pydantic `StrictModel`（`extra="forbid"`）。

### 5.1 分析枚举

```python
class AnalysisStatus(str, Enum):
    DRAFT = "draft"
    NEEDS_REVIEW = "needs_review"
    PARTIALLY_CONFIRMED = "partially_confirmed"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    UNSUPPORTED = "unsupported"
    STALE = "stale"
    FAILED = "failed"


class AnalysisSource(str, Enum):
    STATIC = "static"
    LLM = "llm"
    TEACHER = "teacher"
    HYBRID = "hybrid"


class StructureKind(str, Enum):
    ARRAY = "array"
    STRING = "string"
    MATRIX = "matrix"
    LINKED_LIST = "linked_list"
    TREE = "tree"
    GRAPH = "graph"
    STACK = "stack"
    QUEUE = "queue"
    SET = "set"
    MAP = "map"
    VARIABLES = "variables"


class VariableRole(str, Enum):
    INPUT = "input"
    INDEX = "index"
    POINTER = "pointer"
    VALUE = "value"
    ACCUMULATOR = "accumulator"
    CONTAINER = "container"
    RESULT = "result"
    OTHER = "other"


class AdapterDecision(str, Enum):
    REUSE_EXISTING = "reuse_existing"
    SYNTHESIZE_PLAN = "synthesize_plan"
    GENERIC_ONLY = "generic_only"
    UNSUPPORTED = "unsupported"
```

### 5.2 代码特征

```python
class CodeFeatures(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    source_hash: str
    function_name: str
    args: list[str]
    returns: int
    loops: list[LoopFact]
    branches: list[BranchFact]
    assignments: list[AssignmentFact]
    reads: dict[str, list[int]]       # 变量 -> 行号
    writes: dict[str, list[int]]
    subscripts: list[SubscriptFact]   # obj[key] 读/写
    calls: list[CallFact]             # 调用名、参数名、行号
    imports: list[str]
    has_recursion: bool
    container_candidates: list[ContainerCandidate]
    input_binding: list[ArgBinding]
```

`CodeFeatures` 是**可信 AST 事实**；LLM 不能修改它，只能基于它做语义解释。

### 5.3 算法分析

```python
class Evidence(StrictModel):
    kind: Literal["ast", "line", "identifier", "llm", "teacher"]
    detail: str
    line: int | None = None
    identifier: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class DetectedStructure(StrictModel):
    structure_id: str
    kind: StructureKind
    variable: str
    role: str
    confidence: float
    evidence: list[Evidence]
    shape_hint: dict[str, Any] = Field(default_factory=dict)


class DetectedVariable(StrictModel):
    name: str
    role: VariableRole
    type_hint: str = ""
    confidence: float
    evidence: list[Evidence]


class DetectedOperation(StrictModel):
    op: str                    # SemanticKind 或 StepType 值
    line: int | None = None
    variables: list[str]
    confidence: float
    evidence: list[Evidence]


class ComplexityEstimate(StrictModel):
    time: str = "未知"
    space: str = "未知"
    basis: Literal["static", "llm", "teacher", "sample"] = "static"
    confidence: float = 0.3


class AlgorithmAnalysis(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    algorithm_key: str = "auto"
    title: str
    family: str = "unknown"
    confidence: float
    input_signature: list[str]
    output_hint: str = ""
    structures: list[DetectedStructure]
    variables: list[DetectedVariable]
    operations: list[DetectedOperation]
    phases: list[str] = Field(default_factory=list)
    visual_intent: list[str] = Field(default_factory=list)
    complexity: ComplexityEstimate = Field(default_factory=ComplexityEstimate)
    adapter_decision: AdapterDecision
    existing_profile_key: str | None = None
    warnings: list[str] = Field(default_factory=list)
    source: AnalysisSource = AnalysisSource.STATIC
    evidence: list[Evidence] = Field(default_factory=list)
```

约束：

- `input_signature` 必须来自 `CodeFeatures.args`，不能由 LLM 凭空编造。
- `structures[].variable` 必须出现在 `CodeFeatures` 的 args/reads/writes 中。
- `operations[].line` 必须在源码行范围内。
- `existing_profile_key` 只能取已注册的 `AlgorithmProfile.key`。

### 5.4 组件匹配与 VisualPlan

```python
class ComponentMatch(StrictModel):
    kind: ComponentKind
    score: float
    selected: bool
    required_data: list[str]
    available_data: list[str]
    reasons: list[str]
    missing: list[str] = Field(default_factory=list)
    options: dict[str, Any] = Field(default_factory=dict)


class VisualPlanProposal(StrictModel):
    visual_plan: VisualPlan | None = None
    matches: list[ComponentMatch]
    layout_template: str
    fallback_used: bool = False
    warnings: list[str] = Field(default_factory=list)
```

`VisualPlan` 继续使用 M6 的 0.2；不新增组件 kind，除非确实缺少能力。

### 5.5 状态投影

```python
class ArrayProjection(StrictModel):
    target: Literal["array"] = "array"
    values_var: str
    pointers: dict[str, str] = Field(default_factory=dict)
    range_left_var: str | None = None
    range_right_var: str | None = None
    found_var: str | None = None
    target_var: str | None = None


class MapProjection(StrictModel):
    target: Literal["dict_state"] = "dict_state"
    entries_var: str
    lookup_key_var: str | None = None
    lookup_status_var: str | None = None


class SequenceProjection(StrictModel):
    target: Literal["stack", "queue", "set"]
    items_var: str
    front_var: str | None = None
    rear_var: str | None = None


class VariablesProjection(StrictModel):
    target: Literal["variables"] = "variables"
    names: list[str]
    changed_only: bool = False


class CustomState(StrictModel):
    """L0 代码级演示的显式主状态；不伪造数组/树/图。

    这是唯一允许“没有结构变量”的主状态。code_line 在 AnimationStep，
    变量在 VisualState.variables；这里只放标题、说明和降级原因。
    """

    heading: str = "代码级演示"
    note: str = ""
    reason: str = ""


class CustomProjection(StrictModel):
    target: Literal["custom"] = "custom"
    heading: str = "代码级演示"
    note: str = ""
    reason: str = ""
```

投影联合类型建议使用 Pydantic discriminator：

```python
Projection = Annotated[
    ArrayProjection | MapProjection | SequenceProjection | VariablesProjection | CustomProjection,
    Field(discriminator="target"),
]
```

M7 核心只支持**变量名**和少量安全路径（如 `obj[key]`），不支持任意表达式。  
投影读取的是 `ExecutionEvent.locals_before/after`（SafeSerializer 已处理），不是 AI 生成的值。

**协议扩展（M7-1 必做）**：

```python
class VisualKind(str, Enum):
    # ... 旧值保持不变
    CUSTOM = "custom"


class VisualState(StrictModel):
    # ... 旧字段保持不变
    custom: CustomState | None = None
```

`VisualState._check_block` 的映射增加 `"custom": "custom"`。  
旧 trace 不需要迁移；`CustomView.vue` 已存在，M7 补状态块和前端类型，并给它加最小的 `state.custom.note` 读取 fallback，不重写组件。  
**不新增 `VisualKind.MAP`**：`HashMapView` 继续消费 `dict_state`。

### 5.6 语义计划与质量分级

```python
class Criticality(str, Enum):
    CORE = "core"          # 缺少它就不能声称完整算法语义
    AUXILIARY = "auxiliary" # 辅助信息，可缺失但必须标注


class SemanticQuality(str, Enum):
    FULL = "full"          # core 规则全部命中，证据完整
    PARTIAL = "partial"    # core 完整，auxiliary 缺失/降级
    GENERIC = "generic"    # core 不完整，只保留代码级事实
    NONE = "none"          # 没有可播放 trace


class SemanticGapKind(str, Enum):
    RULE_NOT_MATCHED = "rule_not_matched"
    AFTER_MISSING = "after_missing"
    VARIABLE_MISSING = "variable_missing"
    VALUE_TRUNCATED = "value_truncated"
    PROJECTION_UNSUPPORTED = "projection_unsupported"
    COMPONENT_DATA_MISSING = "component_data_missing"
    TRACE_INCOMPLETE = "trace_incomplete"


class SemanticGap(StrictModel):
    rule_id: str
    kind: SemanticGapKind
    criticality: Criticality
    event_id: int | None = None
    detail: str


class SemanticRunReport(StrictModel):
    quality: SemanticQuality = SemanticQuality.NONE
    level: Literal["L0", "L1", "L2", "L3", "unknown"] = "unknown"
    core_rules: list[str] = Field(default_factory=list)
    matched_core_rules: list[str] = Field(default_factory=list)
    auxiliary_rules: list[str] = Field(default_factory=list)
    matched_auxiliary_rules: list[str] = Field(default_factory=list)
    attempted_operations: list[int] = Field(default_factory=list)
    gaps: list[SemanticGap] = Field(default_factory=list)
    semantic_steps_withheld: bool = False
    fallback_used: bool = False
    reasons: list[str] = Field(default_factory=list)
```

质量判定：

- `FULL`：所有 `criticality=core` 规则命中，且 auxiliary 规则也命中；每个 core op 有 evidence；投影变量完整；没有截断。
- `PARTIAL`：所有 core 规则命中，但部分 auxiliary 规则缺失/组件数据缺失；必须显示 warning，不能声称“完整演示”。
- `GENERIC`：有真实 `ExecutionTrace`，但 core 规则不完整；只生成 L0 代码级步骤，不能声称具体算法语义。
- `NONE`：没有有效 `ExecutionTrace` / 没有可播放步骤；`CaseRun` 为 ERROR 或 FAILED（视输出校验）。

`SemanticRule` 在原有字段外增加：

```text
criticality: core / auxiliary
requires_after: bool
allow_truncated: bool
```

`SemanticRunReport` 应写入每个 `CaseRun.execution_metadata["semantic_report"]`；  
建议 `CaseRun` 增加可选 `semantic_report` 字段（旧数据为 `None`），前端用它显示“完整/部分/代码级”徽标。  
`TraceMetadata` 增加可选：

```text
semantic_quality: "full" | "partial" | "generic" | "unknown" = "unknown"
analysis_id: str | None
actual_analysis_revision: int | None
semantic_plan_id: str | None
```

这不改变旧字段语义；旧 trace 缺省为 `unknown`。

规则结构：

```python
class RuleGuard(StrictModel):
    variable: str
    exists: bool = True
    equals: Any = None
    type_is: str | None = None


class RuleTrigger(StrictModel):
    event_types: list[Literal["line", "return", "exception"]] = ["line"]
    lines: list[int] = Field(default_factory=list)
    changed_any: list[str] = Field(default_factory=list)
    branch_kind: Literal["if_true", "if_false", "loop_back"] | None = None
    guards: list[RuleGuard] = Field(default_factory=list)


class SemanticRule(StrictModel):
    rule_id: str
    priority: int = 0
    criticality: Criticality = Criticality.AUXILIARY
    trigger: RuleTrigger
    op_kind: SemanticKind
    targets: dict[str, str] = Field(default_factory=dict)
    value_vars: list[str] = Field(default_factory=list)
    description: str = ""
    confidence: float = 0.7
    require_changed: list[str] = Field(default_factory=list)
    requires_after: bool = True
    allow_truncated: bool = False


class StepTypeMapping(StrictModel):
    semantic_kind: SemanticKind
    step_type: StepType


class SemanticPlan(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    plan_id: str
    source: Literal["pattern", "llm", "teacher", "existing"] = "pattern"
    primary_visual_kind: VisualKind
    projections: list[
        ArrayProjection | MapProjection | SequenceProjection | VariablesProjection | CustomProjection
    ]
    rules: list[SemanticRule]
    required_core_rules: list[str] = Field(default_factory=list)
    step_type_map: list[StepTypeMapping]
    generic_fallback: bool = True
    confidence: float = 0.5
    warnings: list[str] = Field(default_factory=list)
```

`SemanticRule` 只描述“在哪个真实事件上，把哪些真实变量解释成什么操作”，不包含可执行代码。  
`required_core_rules` 为空时，由 `criticality=core` 的规则自动推导；两者不一致视为 plan 校验失败。

#### 5.6.1 SemanticKind 扩展（M7-1 协议，向后兼容）

现有 `SemanticKind` 已有 `INIT / VISIT / COMPARE / HASH_LOOKUP / HASH_INSERT / POINTER_MOVE / DP_UPDATE / TREE_VISIT / GRAPH_RELAX / RETURN / COMPLETE / GENERIC_LINE`，但缺少栈/集合的明确操作。

M7-1 增加以下可选枚举值（旧 trace 不受影响）：

```python
class SemanticKind(str, Enum):
    # ... 旧值保持不变
    STACK_PUSH = "stack_push"
    STACK_POP = "stack_pop"
    SET_ADD = "set_add"
    SET_REMOVE = "set_remove"
    RANGE_UPDATE = "range_update"
```

**不增加** `QUEUE_ENQUEUE / QUEUE_DEQUEUE`。`StepType` 里虽然有 `ENQUEUE/DEQUEUE`，但 M7-4B/4C 不承诺队列语义模式；不能因为 M6 有 `QueueView` 就默认 M7 自动支持队列算法。若未来支持，必须单独定义 pilot 和验收。

#### 5.6.2 协议分层：SemanticKind / StepType / AnimationStep

这五层职责不同，不能互相替代：

| 层 | 回答的问题 | 不允许做什么 |
|---|---|---|
| `ExecutionEvent` | 真实执行发生了什么（行、frame、locals） | 不是算法语义，不能直接当动画 |
| `SemanticOperation` | 这条真实事件在算法上意味着什么 | 必须带 `evidence_event_ids`；不能编造事件 |
| `SemanticKind` | 语义操作的类型（`STACK_PUSH`/`COMPARE`/`RETURN`） | 不是视觉动作；不能决定布局 |
| `StepType` | 播放器/组件如何表现这个动作（`PUSH`/`COMPARE`/`RETURN`） | 不是算法语义；不能反向推断执行事实 |
| `AnimationStep` | 一帧可播放状态（before/after + line + targets） | 不能没有真实来源；不能伪造状态 |
| `VisualState` | 从真实 locals 投影出的结构快照 | 不能从模板/LLM 填值 |
| `VisualComponent` | 消费 `VisualState` 并展示 | 不能推断算法语义、不能补数据 |

数据流（每一步都标出证据来源）：

```text
ExecutionEvent（M1 collector：真实 line/call/return/exception + locals）
    ↓ 规则匹配：event_type/line/guard/after_event_id
SemanticOperation（SemanticKind + evidence_event_ids + values_before/after）
    ↓ 固定映射表（SemanticPlan.step_type_map 必须与表一致）
StepType（PUSH/POP/COMPARE/RETURN/...）
    ↓ PlanTraceAdapter：投影 + 构造
AnimationStep（state_before/state_after/code_line/meta）
    ↓ VisualState（真实快照投影，不是模板）
VisualComponent（VisualHost / 现有 Vue 组件）
```

**映射表（M7 允许的完整集合）**：

| SemanticKind | StepType | state_effect | requires_after | 证据来源 | 说明 |
|---|---|---|---|---|---|
| `INIT` | `INIT` | initialize | 否 | call / 首个 line | 初始状态；不能伪造 before |
| `VISIT` | `VISIT` | none | 否 | line | 高亮访问；不改变结构 |
| `COMPARE` | `COMPARE` | none | 否 | line + 真实操作数变量 | **有对应 StepType**；只提示比较，不改变结构 |
| `HASH_LOOKUP` | `COMPARE` | none | 否 | line + dict 真实状态 | hit/miss 必须由真实 dict 状态得出 |
| `HASH_INSERT` | `INSERT` | mutate | 是 | line before/after | 旧 TwoSum adapter 仍映射 `UPDATE`；M7 新 adapter 用本表 |
| `POINTER_MOVE` | `POINTER_MOVE` | annotate | 是 | line before/after | 指针值必须来自 locals |
| `DP_UPDATE` | `DP_UPDATE` | mutate | 是 | line before/after | 单元格来自真实表 |
| `TREE_VISIT` | `NODE_VISIT` | none | 否 | line + 节点变量 | 不自动生成树结构 |
| `GRAPH_RELAX` | `RELAX` | mutate | 是 | line before/after | 距离来自真实 dict |
| `RETURN` | `RETURN` | terminal | 否 | return 事件 | **有对应 StepType**；return 的 before/after 相同 |
| `COMPLETE` | `COMPLETE` | terminal | 否 | 最后状态 | 结束标记 |
| `GENERIC_LINE` | `NOTE` | none | 否 | line | 只允许 L0 使用 |
| `STACK_PUSH` | `PUSH` | mutate | 是 | line before/after 的 stack | 栈顶变化必须真实 |
| `STACK_POP` | `POP` | mutate | 是 | line before/after 的 stack | 弹出值必须真实 |
| `SET_ADD` | `INSERT` | mutate | 是 | line before/after 的 set | **与 INSERT 不是两个语义操作** |
| `SET_REMOVE` | `DELETE` | mutate | 是 | line before/after 的 set | **与 DELETE 不是两个语义操作** |
| `RANGE_UPDATE` | `RANGE_UPDATE` | annotate | 是 | line before/after 的 left/right | 区间不改变数组值 |

约束：

1. **每个 `AnimationStep` 都必须有 `state_before` 和 `state_after`**（协议强制）。  
   但只有 `state_effect=mutate` 的操作要求“after 与 before 有真实差异”，并必须由 `after_event_id`/同 frame 下一事件确认。  
   `state_effect=none/terminal` 的操作允许 `state_after` 与 `state_before` 相同；这是“无结构变化”，不是伪造变化。
2. `COMPARE`、`RETURN` 有对应 `StepType`；不能把 `COMPARE` 映射成 `PUSH`，也不能把 `RETURN` 映射成 `FOUND`（新 `PlanTraceAdapter` 用 `RETURN`；旧的 `TwoSumTraceAdapter` 保持不变）。
3. `SET_ADD/SET_REMOVE` 与 `INSERT/DELETE` 是**不同层**，不是重复枚举：
   - 语义层用 `SET_ADD/SET_REMOVE`；
   - 视觉层用 `INSERT/DELETE`；
   - 一个 set 操作只产生一个 `SemanticOperation`，再映射成一个 `AnimationStep`；
   - 不允许同时产生 `SET_ADD` 和 `INSERT` 两个语义操作。
4. `SemanticPlan.step_type_map` 只能包含上表允许的组合；`SemanticPlanValidator` 拒绝任意映射。LLM 不得直接指定 `StepType`。
5. 队列的 `ENQUEUE/DEQUEUE` 是保留 `StepType`，M7 没有对应 `SemanticKind`，因此 M7 不生成队列语义动画。
6. `AnimationStep.targets` 是逻辑目标（变量名/组件 id），不是执行事实；执行事实在 `meta.evidence_event_ids`。
7. `VisualComponent` 只读 `VisualState`；不得在组件内重新推断“这是 push 还是 pop”。

`ExecutionTrace.semantic_quality` 仍只有 `specific/generic`（旧字段），M7 不扩展这个 Literal；细节质量放 `SemanticRunReport` 与 `TraceMetadata.semantic_quality`：

```text
FULL / PARTIAL -> ExecutionTrace.semantic_quality = "specific"
GENERIC        -> ExecutionTrace.semantic_quality = "generic"
NONE           -> 没有有效 ExecutionTrace
```

这样旧 validator/旧 adapter 不需要改，M7 的 FULL/PARTIAL/GENERIC/NONE 仍有唯一权威报告。

### 5.7 校验与审核

```python
class AnalysisValidation(StrictModel):
    schema_ok: bool = False
    evidence_ok: bool = False
    static_consistency_ok: bool = False
    source_hash_ok: bool = False
    component_data_ok: bool = False
    semantic_plan_ok: bool = False
    executable: bool = False
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ReviewDecision(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    NOT_APPLICABLE = "not_applicable"


class SectionReview(StrictModel):
    """一个分项的审核记录；绑定 revision 和内容 hash。"""

    decision: ReviewDecision = ReviewDecision.PENDING
    revision: int = 0
    artifact_hash: str | None = None
    note: str = ""
    decided_at: str | None = None
    decided_by: str = "teacher"


class AnalysisReview(StrictModel):
    analysis: SectionReview = Field(default_factory=SectionReview)
    visual_plan: SectionReview = Field(default_factory=SectionReview)
    semantic_plan: SectionReview = Field(default_factory=SectionReview)
    overall: ReviewDecision = ReviewDecision.PENDING
    required_sections: list[
        Literal["analysis", "visual_plan", "semantic_plan"]
    ] = Field(default_factory=list)
    edited_fields: list[str] = Field(default_factory=list)
    note: str = ""
    confirmed_at: str | None = None
    confirmed_by: str = "teacher"
    confirmed_snapshot_hash: str | None = None
    confirmed_revision: int | None = None


class AnalysisSnapshot(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    source_hash: str
    problem_hash: str
    cases_hash: str
    entry_point: str
    source_style: Literal["function", "leetcode_class"]
    language: Literal["python"] = "python"
    input_binding: dict[str, Any] = Field(default_factory=dict)
    snapshot_hash: str


class AnalysisBundle(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    analysis_id: str
    project_id: str
    snapshot: AnalysisSnapshot
    revision: int = 0
    status: AnalysisStatus = AnalysisStatus.NEEDS_REVIEW
    analysis: AlgorithmAnalysis
    analysis_hash: str
    features: CodeFeatures
    matches: list[ComponentMatch] = Field(default_factory=list)
    visual_plan: VisualPlan | None = None
    semantic_plan: SemanticPlan | None = None
    visual_plan_hash: str | None = None
    semantic_plan_hash: str | None = None
    validation: AnalysisValidation = Field(default_factory=AnalysisValidation)
    review: AnalysisReview = Field(default_factory=AnalysisReview)
    llm_usage: dict[str, Any] = Field(default_factory=dict)
    confirmed_snapshot: AnalysisSnapshot | None = None
    confirmed_revision: int | None = None
    confirmed_analysis_hash: str | None = None
    confirmed_visual_plan_hash: str | None = None
    confirmed_semantic_plan_hash: str | None = None
    created_at: str
    updated_at: str
```

#### 5.7.1 快照、revision 与 hash 的职责

这四个概念不能混用：

| 字段 | 绑定什么 | 何时变化 | 作用 |
|---|---|---|---|
| `snapshot_hash` | 源码、题目/思路、用例、入口、`source_style`、输入绑定 | 任一**输入**变化 | 判断 `stale`；确认快照的输入身份 |
| `analysis_revision` | 整个 `AnalysisBundle` 的编辑代次 | 任何分项编辑成功 | 防止旧页面覆盖新内容；审计 |
| `analysis_hash` | 当前 `AlgorithmAnalysis` 的 canonical hash | AlgorithmAnalysis 内容变化 | 分项确认绑定分析内容 |
| `visual_plan_hash` | 当前 `VisualPlan` 的 canonical hash | VisualPlan 内容变化 | 分项确认 + Run 追溯 |
| `semantic_plan_hash` | 当前 `SemanticPlan` 的 canonical hash | SemanticPlan 内容变化 | 分项确认 + Run 追溯 |

- `snapshot_hash` 变化 = **stale**（输入已变，必须重新分析）。
- `snapshot_hash` 不变、但 `revision` 或某个 plan hash 变化 = **outdated**（输入未变，但方案/确认已过期）。
- API 必须区分：`409 analysis_stale` 与 `409 analysis_outdated / revision_conflict`。
- `confirmed_snapshot` 是确认时的完整输入快照；它**不可变**。
- `confirmed_revision` + `confirmed_analysis_hash` + `confirmed_visual_plan_hash` + `confirmed_semantic_plan_hash` 是整体确认绑定的内容指纹。
- Run 创建时复制这些值到 Run 记录；之后的编辑不会改变已创建 Run。

#### 5.7.2 分项审核生命周期

审核顺序由阶段决定，不能提前：

| 阶段 | 可审核分项 | 其他分项 | 说明 |
|---|---|---|---|
| M7-2 | `analysis` | `visual_plan` / `semantic_plan` = `not_applicable` | 只审核算法分析，不生成/审核组件或语义计划 |
| M7-3 | `analysis` + `visual_plan` | `semantic_plan` = `not_applicable` | VisualPlan 生成后才可审核 |
| M7-4 | `analysis` + `visual_plan` + `semantic_plan` | L0 时 `semantic_plan=not_applicable` | 4A-1 手写计划通过后才开放 SemanticPlan 审核 |
| M7-5 | 按当前执行路径要求 | 不足则 409 | 只有必要分项确认后才能运行 |

- **M7-2 不能审核 VisualPlan/SemanticPlan**：API 返回 `409 section_not_available`，不能假装已审核。
- **M7-3 不能审核 SemanticPlan**：同上。
- **M7-4 的开放点**：第一份 SemanticPlan 在 4A-1 产出并通过语义证据校验后开放审核；4B/4C 的新计划仍走同一分项审核。这里的 `M7-4` 是语义层总称，不是要求 4C 全部结束才开放。
- **L0 路径**：`required_sections = [analysis, visual_plan]`，`semantic_plan=not_applicable`。
- **L1/L2 路径**：`required_sections = [analysis, visual_plan, semantic_plan]`，三者都 `confirmed`。
- `overall=confirmed` 只在 `required_sections` 全部确认，且每个 `SectionReview.artifact_hash` 与当前内容一致时成立。

编辑失效规则：

| 编辑 | 失效范围 | revision |
|---|---|---|
| 修改 `AlgorithmAnalysis` | analysis + visual_plan + semantic_plan 全部回 `pending` | +1 |
| 修改 `VisualPlan` | visual_plan 回 `pending`；若 projection/组件数据契约变化，semantic_plan 也回 `pending` | +1 |
| 修改 `SemanticPlan` | semantic_plan 回 `pending` | +1 |
| 修改输入（源码/题目/用例/入口/绑定） | 整个分析 `stale`；所有分项确认失效 | 不静默 +1，状态置 `stale` |
| 任何编辑 | `overall` 立即回 `pending`；旧确认保留审计，不被覆盖 | +1 |

- 确认后的内容只能通过**新 revision**编辑，不能原地覆盖。
- 旧 `analysis_events` 保留；旧 `confirmed_*` 记录保留，供审计和已创建 Run 追溯。
- 教师拒绝某分项 → `rejected`；不能运行，直到重新编辑并确认。
- 教师可只确认 analysis（M7-2），但 `overall` 仍 `pending`，不能运行。

#### 5.7.3 Canonical hash 规范（M7-1 固化）

`snapshot_hash` / `analysis_hash` / `visual_plan_hash` / `semantic_plan_hash` 必须使用同一个 `CanonicalHasher`，否则会出现“看起来没改却 stale”。

**源码**：

- 直接对**原始 UTF-8 字节**做 SHA-256；
- 不做 `strip`、不做 `ast.unparse`、不转 CRLF/LF、不删除空行、不格式化；
- 因为执行器用的是原始 `source`，任何格式化都会让 hash 与真实执行源码不一致。

**题目/思路/用例/绑定/计划等 JSON**：

- UTF-8，无 BOM；
- JSON 对象 key 按 Unicode 码点升序；
- 分隔符固定 `(",", ":")`，不写多余空白；
- `ensure_ascii=False`；
- 文本字段统一换行：`\r\n`/`\r` → `\n`；Unicode 做 NFC（仅这些文本字段，不作用于源码）；
- 显式字段全部输出；`None` 写 `null`，空字符串写 `""`，**不把二者合并**；
- 测试用例保持列表顺序；每项包含 `case_id/name/input_data/expected_output/source/description`，**不包含** `created_at/updated_at` 等易变字段；
- `case_id` 重复 → 分析创建失败（422），不能靠排序“修复”；
- 浮点数使用 Python `json.dumps` 的稳定表示，不额外 round；
- 计算时加域前缀，避免跨类型碰撞：
  ```text
  sha256("algoviz:m7:snapshot:1\n" + canonical_json)
  sha256("algoviz:m7:analysis:1\n" + canonical_json)
  sha256("algoviz:m7:visual_plan:1\n" + canonical_json)
  sha256("algoviz:m7:semantic_plan:1\n" + canonical_json)
  ```
- `AnalysisSnapshot.input_binding` 也进入 `snapshot_hash`；绑定模式从 `by_name` 改为 `by_position` 必须 stale。

**已知限制**：

- JSON 数字 `1` 与 `1.0` 在 Python 中可能序列化不同；M7 要求 case 输入保持教师原值，不自动 round。
- 源码注释/空行变化会改变 `source_hash`，这是正确的：执行源码确实变了。
- 如果未来支持多文件/依赖，`snapshot_hash` 必须扩展为文件树 hash；M7 只做单文件。

## 6. AI 算法分析器

### 6.1 混合方案

推荐：**AST/静态特征 + LLM 语义解释 + 确定性校验**。

- AST 是事实来源：变量名、行号、循环/分支、读写、调用、参数。
- LLM 只做“解释、命名、建议”，不能修改 AST 事实。
- 所有 LLM 输出先经过 Pydantic schema 校验，再做 cross-check。
- LLM 不可用/输出无效时，仍能产出静态分析草案；不会阻塞真实执行。

### 6.2 输入

```text
problem_title / description / idea
source_code（有长度上限）
CodeFeatures（AST 摘要，不把整棵 AST 塞给模型）
case_summaries（输入结构；可选 expected output 的结构，不把真实执行当分析事实）
capability_summary（仅需要的 structure/operation 子集）
existing_profiles（two_sum / binary_search 的 key 与能力，供复用判断）
```

### 6.3 输出

严格 JSON：

```json
{
  "algorithm_key": "valid_parentheses",
  "title": "有效的括号",
  "family": "stack",
  "confidence": 0.86,
  "input_signature": ["s"],
  "structures": [
    {"kind": "string", "variable": "s", "role": "input"},
    {"kind": "stack", "variable": "stack", "role": "container"}
  ],
  "variables": [
    {"name": "ch", "role": "value"},
    {"name": "stack", "role": "container"}
  ],
  "operations": [
    {"op": "stack_push", "line": 6, "variables": ["stack", "ch"]},
    {"op": "compare", "line": 8, "variables": ["stack", "pairs"]},
    {"op": "stack_pop", "line": 10, "variables": ["stack"]},
    {"op": "return", "line": 13, "variables": ["stack"]}
  ],
  "phases": ["遍历字符", "左括号入栈", "右括号匹配"],
  "visual_intent": ["string", "stack", "operation", "variables", "code"],
  "adapter_decision": "synthesize_plan"
}
```

### 6.4 校验规则

`AnalysisValidator` 至少检查：

1. JSON schema 是否合法；
2. `structures/variables/operations` 是否在允许枚举中；
3. 变量是否出现在 `CodeFeatures` 的 args/reads/writes 中；
4. 行号是否在源码范围内；
5. `input_signature` 是否等于函数参数（或明确标记为 LLM 推断）；
6. `existing_profile_key` 是否在注册表中；
7. `visual_intent` 中的 kind 是否在 M6 能力目录中；
8. 是否出现“执行结果/复杂度证明”等越权声明；
9. 是否包含可执行代码片段（不应包含）；
10. 是否引用了未提供的组件 kind。

校验失败：

- 第一次：可让 LLM 在严格 schema 下修复一次；
- 第二次仍失败：丢弃 LLM 结果，使用确定性静态分析，`status=needs_review`；
- 如果连结构都无法识别：`status=unsupported`，但仍可提供 L0 代码级演示。

### 6.5 确定性静态分析（无 LLM 也能工作）

`CodeFeatureAnalyzer` 提供：

- 函数签名、参数名；
- 每个变量的读/写行号；
- 下标读/写；
- 容器候选：列表字面量、`append/pop`、`dict[...]`、`set.add`、`collections.deque`、`heapq`；
- 循环/分支嵌套；
- 递归调用；
- 返回结构；
- 输入绑定候选（参数名 → 用例 JSON key）。

静态启发式只能生成低置信度草案，不能自动确认。

## 7. 组件能力自动匹配

### 7.1 推荐方案

**确定性 Matcher 为主，LLM 只提供 `visual_intent` 提示。**

原因：

- M6 的能力目录是机器可读的单一来源；
- 组件选择必须可测试、可解释、可复现；
- LLM 直接选择组件容易产生不存在的 kind、缺少 required_data、布局冲突；
- 教师需要看到“为什么选这个组件”。

### 7.2 匹配流程

```text
analysis.structures + analysis.operations
  → 生成 role requirements
  → 对每个 role 查询 M6 capability registry
  → 硬过滤：implemented=True、required_data 可由 projection 提供
  → 评分
  → 选择 primary structure / auxiliary / operation / variables / code
  → 选择布局模板
  → 生成 VisualPlan 并校验
  → 数据缺失时 drop + warning
  → 仍无结构组件时 fallback 到 code + variables + operation
```

评分建议：

```text
+4  primary structure 精确匹配
+2  每个 supported_operation 匹配
+1  category 匹配教学角色
+1  layout 适合当前结构
-10 required_data 无法从 projection 提供
-5  与已选组件重复/冗余
```

硬约束：

- `code` 组件在有源码时必选；
- 有变量投影时 `variables` 必选；
- `operation` 组件在存在语义操作时必选；
- 不能选择 `implemented=False` 的能力；
- 不能选择前端 Registry 不存在的 kind（用测试保证两侧一致）。

### 7.3 布局模板

不要做复杂自动布局引擎。M7 使用**有限布局模板**：

```text
single_structure_code
structure_aux_code
array_aux_vars_code
multi_structure_code
fallback_code_vars
```

模板定义 `slots` 与每个组件的 preferred slot。  
`VisualPlan` 仍用 M6 的 `LayoutBox`；模板注册表是 M7 的新模块，避免在组件里写布局逻辑。

### 7.4 数据可用性

Matcher 必须检查：

- 所选组件的 `required_data` 能否由 `ProjectionPlan` 产生；
- 如果选择 `ArrayView`，必须有 `ArrayProjection.values_var`；
- 如果选择 `HashMapView`，必须有 `MapProjection.entries_var`；
- 如果选择 `SlidingWindowView`，必须有 `array/string.active_range` 来源；
- 如果缺少，drop 组件并写 warning；
- 如果**辅助组件**全部被 drop，保留真实主结构 + code + variables，质量允许 `PARTIAL`；
- 如果**主结构组件**全部被 drop，不能假装 L1/L2；降级 L0（`GENERIC`），或在前置条件不满足时 ERROR。

**分析阶段只能检查“计划上可提供”；真实执行后还要检查“实际状态里是否真的存在”。** 后者由 `VisualHost` 的 `MissingDataView` 和 M7 执行后校验共同处理。

### 7.5 组件组合约束（能力目录驱动，避免 Matcher 硬编码）

**问题**：如果 `ComponentCombinationValidator` 直接写 `matrix/dp_table`、`tree/binary_tree/...` 的字符串判断，Matcher 每加一个组件就要改代码，最终变成不可维护的组件特判集合。

**M7-3 决策**：扩展 `ComponentCapability` 的**可选**组合元数据（默认空，旧目录/API 兼容）：

```python
class ComponentCapability(StrictModel):
    # ... 旧字段保持不变
    exclusive_group: str | None = None
    required_inputs: list[str] = Field(default_factory=list)
    compatible_components: list[str] = Field(default_factory=list)
    projection_sources: list[str] = Field(default_factory=list)
    composition_constraints: dict[str, Any] = Field(default_factory=dict)
```

- `exclusive_group`：同一组最多选一个（如 `table_display`、`tree_display`、`graph_display`、`queue_display`）。
- `required_inputs`：组件运行所需的**投影输入名**（如 `active_range`、`left/right`、`path`），不是 `required_data` 的 state 路径。
- `compatible_components`：非空时，只允许与列出的 kind 组合。
- `projection_sources`：可消费的 projection target（如 `array`、`dict_state`、`set`）。
- `composition_constraints`：数量/同源/槽位等结构化约束，例如：
  ```json
  {"max_instances": 1, "same_source_group": "active_range", "role": "auxiliary"}
  ```

`ComponentCombinationValidator` 只读取这些元数据 + `LayoutBox`，不按组件名写分支。无法用元数据表达的规则，必须注册为**具名 constraint**（`constraint_id -> validator`），不能在 Matcher 内散落 `if kind == ...`。

组合规则：

| 约束 | 规则（由元数据驱动） |
|---|---|
| 唯一结构展示 | `exclusive_group` 相同且非空 → 最多一个；`matrix`/`dp_table`、`tree` 三兄弟、`graph` 三兄弟、`queue`/`deque` 分别同组 |
| 结构重复 | 同一 `projection_id` 不能被两个结构组件消费；否则 warning/drop |
| `code` | 有源码时恰好一个 |
| `variables` | 有白名单时最多一个 |
| `operation` | 有语义操作时最多一个 |
| `search_range` / `sliding_window` | 可共存，但必须同源 `active_range`；不同源 → warning，不静默选一个 |
| `sliding_window` | 需要 array/string + `active_range` 或 `left/right` |
| `two_pointers` | 需要 array/string + `left/right` |
| `path` | 需要 graph.path 或 array.found_indices |
| 组件数量 | 超过 5 个 warning；超过 7 个拒绝 |
| slot 唯一 | 两个组件不能占同一 slot；模板负责分配 |
| 布局重叠 | `LayoutBox` 合法；模板内不允许重叠 |

**核心/辅助组件缺失的统一处理**（与 `SemanticQuality` 对齐）：

| 缺失对象 | 结果 |
|---|---|
| 辅助组件缺失（如 operation banner、pointer 标签） | 允许 `PARTIAL`，但 core 语义步骤必须完整，UI 显示 warning |
| 核心结构组件缺失（主数组/栈/集合无法展示） | 不允许 `PARTIAL` 冒充 L1/L2；降级 L0 → `GENERIC`；若 L0 前置不满足 → `ERROR/NONE` |
| 执行证据非法（无 trace/无 line/source hash 不符） | `ERROR/NONE`，不进入组件降级逻辑 |

`ComponentCombinationValidator` 是 M7-3 的必需模块；它不生成布局，只做硬约束/警告。

### 7.6 SetView 的实际能力与 Set 语义

本轮已核对：

```text
frontend/src/components/SetView.vue          存在（43 行）
frontend/src/components/registry.ts: set     已注册
algoviz/protocol/visual.py: ComponentKind.SET 已存在 [M6]
algoviz/components/capabilities.py: SET      已注册
SetState.items: list[str]                    只接受字符串
```

因此 M7 对 set 的策略是：

- 使用现有 `SetView` + `set_state`，**不允许**用 `HashMapView` 冒充；
- `SetState` 来源：真实 Python `set` 变量经 SafeSerializer 转成排序后的 list；
- `SequenceProjection(target="set")` 只负责把 `items_var` 的真实 before/after 快照映射成 `SetState.items`；
- `SetView` 负责展示 `items/lookup_key/lookup_status/highlighted`，**不推断算法语义**；
- 集合添加/删除由 `SET_ADD/SET_REMOVE` 语义操作表达，再由 `PlanTraceAdapter` 映射 `INSERT/DELETE`；
- 添加/删除的判定必须用 before/after **集合差**：
  ```text
  added   = set(after_items) - set(before_items)
  removed = set(before_items) - set(after_items)
  ```
- 不依赖排序后的 list 顺序推断插入顺序；
- `SetState.items` 是字符串，投影必须做稳定、无歧义的字符串化；混合类型可能碰撞时，该 core 规则记 `PROJECTION_UNSUPPORTED`，不得猜；
- 若需要区分新增/删除的高亮，M7-4C 可给 `SetState` 增加可选 `added/removed` 字段，并让 `SetView` 只读展示；旧数据默认空；
- 如果 `SetView` 运行时缺失，显示 `UnknownView` 或降级 L0；**不能静默替换成 HashMapView**。

## 8. SemanticAdapter 方案

### 8.1 方案比较

| 方案 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| A. 预置适配器库 | 按算法类型选择手写 adapter | 最可靠、可测试 | 无法泛化到新算法 | 作为第一优先级保留 |
| B. LLM 生成 SemanticAdapter 代码 | LLM 生成 Python 类并执行 | 灵活 | 不可验证、安全风险高、易幻觉、难测试 | **拒绝** |
| C. 通用事件 + 结构化语义规则 | 用声明式规则解释真实事件 | 安全、可校验、可复用 | 规则覆盖有限 | **M7 核心** |
| D. 混合 | 现有 adapter + 规则计划 + LLM 建议 + generic fallback | 兼顾可靠性与扩展 | 实现复杂度中等 | **推荐** |

### 8.2 推荐：D 的具体落地

```text
1. 如果 algorithm_key 是 two_sum / binary_search
   → 直接复用现有 AlgorithmProfile / SemanticTracer / TraceAdapter
2. 否则，如果老师提供/已确认手写 SemanticPlan（M7-4A）
   → PlanInterpreter + PlanTraceAdapter
3. 否则，如果 PatternSynthesizer 能高置信度匹配常见模式（M7-4B/4C）
   → 生成 SemanticPlan（pattern）
4. 否则，如果 LLM 能提供合法 SemanticPlan（M7-4D，增强、默认关闭）
   → 校验后作为 needs_review 的建议
5. 否则
   → GenericCodeTraceAdapter（L0），只展示真实变量变化与代码行
```

**M7-4D 不是核心验收项**：LLMPlanProposer 是增强功能，默认关闭；FULL/PARTIAL 的 L1/L2 能力由手写计划 + PatternPlanSynthesizer 证明，不依赖 LLM 计划生成。

### 8.3 PlanInterpreter

输入：

- `GenericTrace`（真实事件 + 分支弧）
- `StaticFacts`
- `SemanticPlan`
- `SemanticContext`（algorithm_hint/source）

输出：

- `SemanticResult`（operations / unmapped_event_ids / semantic_quality）
- 与现有 `TwoSumSemanticTracer` 相同的返回接口，可直接插入 `M1Executor.run_function`。

解释步骤：

1. 建立 `event_id -> event`、`frame -> next_event`、`from_event_id -> BranchArc` 索引。
2. 按 `event_id` 顺序遍历事件。
3. 对每个事件匹配规则：
   - `event_types`
   - `lines`
   - `changed_any`
   - `branch_kind`
   - `guards`（只读 `locals_before/after`）
4. 每个命中生成一个 `SemanticOperation`：
   - `evidence_event_ids` 至少包含当前事件；必要时加入确认事件；
   - `values_before/after` 只包含规则声明的变量；
   - `data` 只包含从真实 locals 提取的值；
   - `confidence` 来自规则，不伪造 1.0。
5. 按最小 evidence event 排序并重排 `op_id`。
6. 未映射的 line 事件写入 `unmapped_event_ids`。
7. 如果没有 return/exception 终态，返回 generic 结果，不声称 specific。

**保证：**
- 不会产生没有 evidence 的 op；
- 不会写出 `locals` 中不存在的变量值；
- 不会改变 `state_before/state_after` 的真实来源；
- 不会执行规则中的字符串作为代码；
- **PlanInterpreter 必须是 total 的**：单条规则失败只跳过该规则；全部失败返回 `SemanticResult(..., "generic")`，不抛异常。  
  这样 M1 仍能生成真实 `ExecutionTrace`，教师看到的是 L0 降级，而不是整个用例 ERROR。
- 只有“真实执行失败”才应让 `CaseRun ERROR`；计划不匹配不应伪装成执行失败。

#### 8.3.1 部分失败与质量判定

每个 `CaseRun` 独立计算 `SemanticRunReport`：

```text
core_rules_planned / core_rules_matched
auxiliary_rules_planned / auxiliary_rules_matched
gaps[]
quality = FULL / PARTIAL / GENERIC / NONE
semantic_steps_withheld = true/false
fallback_used
reasons[]
```

判定算法（严格按顺序）：

1. 没有有效 `ExecutionTrace`，或无法构造任何可播放 `AnimationStep` → `NONE`；`CaseRun ERROR`。
2. 存在**任一** core 规则未命中、core op 无证据、core 所需 after 缺失、core 变量截断 → `GENERIC`。
   - **必须丢弃该 case 的语义 AnimationTrace**，改由 `GenericCodeTraceAdapter` 生成 L0；
   - 已经匹配到的部分 core ops 只写入 `SemanticRunReport.attempted_operations` 供审计，**不能播放成“部分算法动画”**；
   - `semantic_steps_withheld=true`，UI 不能显示“完整/部分算法演示”。
3. core 规则全部命中，且 auxiliary 全部命中 → `FULL`。
4. core 规则全部命中，auxiliary 缺失/降级 → `PARTIAL`；保留完整 core 步骤，显示 warning。
5. `required_core_rules` 为空但可从 core 规则推导 → 允许；推导后没有任何 core 规则 → plan 本身无效，不能进入质量判定。
6. L0 计划不使用 `SemanticPlan`，直接 `quality=GENERIC`、`semantic_steps_withheld=false`（因为只播放 L0 步骤）。

单条规则失败可以记录 `SemanticGap`，但**是否允许继续播放由 criticality 决定**：

- core 失败 → 整个 case 不播放语义步骤（只 L0）；
- auxiliary 失败 → 继续播放 core 步骤（`PARTIAL`）。

`CaseRunStatus` 与 `SemanticRunReport` 是**两个维度**：

| CaseRunStatus | SemanticQuality | 含义 |
|---|---|---|
| SUCCESS | FULL | 输出正确 + 完整语义 |
| SUCCESS | PARTIAL | 输出正确 + 部分辅助信息缺失，UI 必须提示 |
| SUCCESS | GENERIC | 输出正确 + 只有代码级演示，不能声称算法语义 |
| FAILED | FULL/PARTIAL/GENERIC | 输出不一致，但真实 trace 仍可查看 |
| ERROR | NONE | 执行/追踪失败，没有 AnimationTrace |

不允许把 `GENERIC` 或 `PARTIAL` 在 UI 上显示成“完整算法演示”。  
`GENERIC` 的播放步骤必须全部来自 `GenericCodeTraceAdapter`，不能混入被 withholds 的语义步骤。

### 8.4 PlanTraceAdapter

输入：

- `ExecutionTrace` + `SemanticPlan` + `VisualPlan`

对每个 `SemanticOperation`：

1. 找 evidence 事件；
2. 取 `event.locals_before`；`event.locals_after` **可能为 None**：
   - 优先用 `after_event_id` 指向的同 frame 事件；
   - 或同 frame 下一个事件的 `locals_before`；
   - 不能跨 frame、不能从 `call` 事件读 after；
3. 用 `ProjectionPlan` 把 before/after 快照投影成 `VisualState`；
4. 用 `step_type_map` 把 semantic kind 映射到 `StepType`；映射必须符合 5.6.2 的固定表，不能由 LLM 任意指定；
5. 构造 `AnimationStep`：
   - `state_before/state_after` 来自投影；
   - `code_line = op.original_line`；
   - `meta` 带 `evidence_event_ids`、plan_id、confidence、`semantic_quality`；
   - `targets` 只放逻辑目标，不伪造执行事实；
6. 如果投影失败或缺少必需字段：
   - 记录 `SemanticGap`；
   - core 缺失 → 整个 case 的语义步骤 withholds，切换到 `GenericCodeTraceAdapter`；
   - auxiliary 缺失 → 允许 `PARTIAL`，但不得伪造成 core；
   - 如果通用兜底也无法构造 `AnimationTrace`，抛错并由 `ProfileCaseRunner` 记录 ERROR；
7. `TraceMetadata` 标 `source_kind="user_code"`、`execution_trace_id`、`analysis_id`、`semantic_plan_id`、`semantic_quality`。
8. `PlanTraceAdapter` 不得把 `COMPARE`/`RETURN` 改成 `PUSH`/`FOUND`；旧 `TwoSumTraceAdapter` 的映射保持原样，两者不能共用一张隐式映射表。

### 8.5 GenericCodeTraceAdapter（L0 兜底）

L0 **不是“所有可执行代码都能生成”**，而是受现有 M1 执行器能力约束。

#### 8.5.1 先确认代码事实，而不是按设计推断

本轮核对结果：

```text
VisualKind.CUSTOM                 不存在
CustomState                       不存在
VisualState.custom                不存在
VisualState._check_block          要求 kind 必须有对应状态块
ComponentKind.CUSTOM              存在
frontend CustomView.vue           存在，只读 options.note / state.note
VisualHost.vue                    能解析 custom 组件
```

因此 L0 **不能直接使用** `VisualKind.CUSTOM + CustomState`；这是 M7-1 要新增的可选协议，不是已有能力。  
`VisualHost` 本身可以按 `VisualPlan` 渲染 `custom` 组件，但 `Trace` 协议要求 `metadata.visual_kind == state.kind`，且 `VisualState` 必须有对应状态块；没有 `CustomState` 就无法构造合法的 L0 `AnimationTrace`。  
M7 的决策是：**新增可选 `VisualKind.CUSTOM` + `CustomState`，复用现有 `CustomView`**；不新增组件、不伪造空数组/空树。  
如果该协议扩展未获批准，L0 只能退化为“真实存在的结构 kind + code + variables”，且不能对无结构代码承诺 L0；不能拿空数组冒充。

#### 8.5.2 前置条件（全部满足才允许 L0）

1. Python `function` 或 `leetcode_class` 风格；`stdin` 当前被适配器拒绝；
2. 源码可解析、入口存在；
3. 真实执行产生有效 `frames.jsonl`（`GenericTrace`）；
4. `trace_complete=True`，且最后事件为 `return`/`exception`；
5. `result.source_hash` 与源码一致；
6. 至少有一个 `line` 事件；
7. 能构造至少一个 `AnimationStep`（有真实 before/after 或真实 return 状态）；
8. 变量可展示或允许 code-only；但不得声称“变量状态完整”。

#### 8.5.3 L0 最小展示内容

| 内容 | 来源 | 组件 | 不允许 |
|---|---|---|---|
| 真实执行行 | `event.line` / `event.original_line` | `CodeView` | 不能显示未执行的行 |
| 当前步骤类型 | `StepType.NOTE`/`UPDATE`/`RETURN` | `OperationBanner` | 不能显示 `STACK_PUSH` 等算法操作 |
| 变量白名单 | `locals_before/after`，经 SafeSerializer | `Variables` | 不能补值、不能隐藏截断标记 |
| 通用主状态 | `VisualState.custom`（M7-1 新增） | `CustomView` | 不能空数组/空树/假结构 |
| 证据 | `meta.evidence_event_ids` | 调试/审核 | 不能为空 |

`VisualPlan` 推荐：

```text
custom (main) + code + variables + operation
```

- `CustomState.note` 明确写“代码级演示（L0），未识别算法语义”；
- `CustomState.reason` 写降级原因；
- `AnimationStep.state_before/state_after` 的 `custom` 来自真实事件，不编造结构变化；
- 每步 `meta` 带 `evidence_event_ids`、`semantic_quality="generic"`。

#### 8.5.4 明确边界与失败

| 情况 | 结果 |
|---|---|
| 不支持的入口类型（stdin/Java/C++） | `CaseRun ERROR`，明确 unsupported |
| 语法错误/入口不存在 | `CaseRun ERROR`，无 trace |
| 无 `frames` / `trace_complete=False` | `CaseRun ERROR`，无 AnimationTrace |
| 没有 `line` 事件 | `CaseRun ERROR`，无 L0 |
| source hash 不一致 | `CaseRun ERROR` |
| 变量全部 unsupported/truncated | 可 code-only，但 `Variables` 显示 `MissingDataView`/截断标记；不能声称变量完整 |
| 无法构造 CustomState/AnimationStep | `CaseRun ERROR/NONE`，不生成空 AnimationTrace |
| 输出不一致 | `CaseRun FAILED`；若 trace 有效，可展示 L0，但标注输出不一致 |
| 语义计划 core 缺失但 trace 有效 | `GENERIC`，只播放 L0，不播放部分语义 |

**`MissingDataView` 不等同于 L0**：前者是某个组件缺少数据时的局部降级；后者是完整的代码级演示轨迹。不能把“组件显示 MissingData”当成“已经完成 L0”。

`TraceMetadata.semantic_quality="generic"` 和 `SemanticRunReport.quality=GENERIC` 必须同时成立；不能标 specific。

### 8.6 多个数据结构同时变化

M7 核心策略：

- `ProjectionPlan` 支持多个投影；
- `VisualState` 在 M6 已支持多结构块（例如 `array + dict_state`）；
- `VisualPlan` 可组合多个组件；
- 顺序：主结构 + 辅助结构 + 变量 + 代码；
- 如果两个结构变化但只有一个组件，不自动合成“猜测动画”，只展示真实状态。

### 8.7 变量映射错误防护

- LLM 只返回变量名，不返回值；
- `AnalysisValidator` 检查变量是否在 `CodeFeatures`；
- `PlanInterpreter` 只读 `locals`，不存在则 rules 不命中；
- `ProjectionPlan` 只接受白名单变量；
- 教师可在审核界面删除/改名变量映射；
- 真实执行后 `MissingDataView` 显示缺失，而不是空白或假数据。

## 9. 真实执行与验证

### 9.1 执行前置

- 分析确认后，运行前重新检查：
  - 当前项目快照 hash 与 `analysis.confirmed_snapshot.snapshot_hash` 一致；
  - 当前 `analysis_hash` 与 `confirmed_analysis_hash` 一致；
  - 当前 `visual_plan_hash` / `semantic_plan_hash` 与确认值一致；
  - `analysis.revision == confirmed_revision`；
  - `review.overall == confirmed`，且 `required_sections` 全部 `confirmed`；
  - 每个 case 仍存在且输入快照未变。
- 输入变化 → `409 analysis_stale`；输入未变但 revision/hash 不一致 → `409 analysis_outdated`；分项未确认 → `409 analysis_not_confirmed`。
- 确认后的 `confirmed_snapshot` **不可变**；教师修改已确认方案 → `revision+1`、对应分项回 `pending`、`overall` 回 `pending`，必须重新确认。
- Run 创建时保存并记录实际使用的 `analysis_id / analysis_revision / analysis_hash / snapshot_hash / visual_plan_hash / semantic_plan_hash`；后续分析变化不影响已创建 Run。

### 9.2 执行链路

- 构造 `DynamicAlgorithmProfile`：
  - `key = analysis.algorithm_key`；
  - `visual_profile = PlanVisualProfile(visual_plan, projections)`；
  - `semantic_factory = lambda: PlanInterpreterSemanticTracer(plan)`；
  - `trace_adapter_factory = lambda: PlanTraceAdapter(plan, visual_plan)`；
  - `prepare_case = input_binder.bind`；
  - `hints_builder = generic_hints`；
  - entry points 来自 `Analysis.input_signature` / 用户确认。
- 使用现有 `ProfileCaseRunner`，**不重写 M1 执行**。
- `ProfileCaseRunner` 的每个 case 独立 `ExecutionTrace` 和独立 `SemanticRunReport`。

### 9.3 输入绑定（明确支持范围）

`InputBinder` 不是任意函数调用器；M7 明确支持：

| 情况 | 支持 | 处理 |
|---|---|---|
| `def f(a, b)`，case 有 `a`/`b` | 是 | 按参数名绑定，按签名顺序生成位置参数 |
| 位置-only 参数（`/` 前） | 是 | 按位置绑定；必须与 case 的 `ordered_args` 一致 |
| 参数有默认值且只在**尾部**缺省 | 是 | 省略尾部参数，依赖 Python 默认值 |
| `def f(a, b=1)`，case 只给 `b` | 否 | 不能用位置参数安全表达；`unsupported` |
| 中间参数缺省、后面参数有值 | 否 | 同上；不猜测、不重排 |
| keyword-only 参数（`*` 后） | **否** | `unsupported`（M1 执行入口不暴露 kwargs） |
| `*args` | 否 | `unsupported` |
| `**kwargs` | 否 | `unsupported` |
| `stdin` 风格 | 否 | 执行适配器已拒绝 |
| 类方法 `Solution.f(self, ...)` | 是 | `self` 不进入 args；构造实例后绑定方法参数 |
| `@staticmethod` / `@classmethod` | **未验证** | M7-1 不承诺；必须显式测试后才可加入支持列表 |
| case 缺必需参数 | 否 | `CaseRun ERROR`，不猜测、不补默认值 |
| case 多出未知 key | 否 | `unsupported/ERROR`；不静默忽略 |
| 参数名与 case key 不一致、数量相同 | 仅教师显式确认 | `binding_mode="by_position"`；否则 `unsupported` |

- `CodeFeatures.function_name` 和 `args` 来自 AST；
- 默认 `binding_mode="by_name"`；`by_position` 必须由教师在审核界面显式选择并写入 `AnalysisSnapshot.input_binding`；
- 绑定配置至少记录：
  ```json
  {
    "mode": "by_name",
    "ordered_args": ["s"],
    "ignored_self": true,
    "source_style": "function",
    "unsupported_reason": null
  }
  ```
- 任何不支持场景返回 `unsupported`/`ERROR`，**不能猜测绑定结果**；
- 如果未来需要 keyword-only/`**kwargs`，必须新增可选 `kwargs` 执行入口并单独测试；`PreparedProgram`/harness 虽已携带 `kwargs`，但 `M1Executor.run_function` 当前不暴露该参数，不能据此声称已支持。
- 示例：`def is_valid(s)` + `{"s": "()"}` → `["()"]`；
- 示例：`def two_sum(nums, target)` + `{"nums": [...], "target": 9}` → `[[nums], 9]`。


### 9.4 验证

保留 M1 `validate_execution`，再增加 M7 `validate_analysis_execution`：

- `Event` 连续性 / source hash / 终态（M1 已有）；
- 每个 `SemanticOperation` evidence 存在；
- `SemanticPlan` 的每条 rule 只引用 AST 中存在变量/行；
- 投影后的 `VisualState` 字段非空（除了合法的 empty）；
- `AnimationStep.code_line` 在源码范围内；
- `AnimationTrace.metadata.execution_trace_id` 指向真实 trace；
- 每个 CaseRun 有 `SemanticRunReport`；
- `semantic_quality=full/partial/generic` 与 `SemanticRunReport.quality` 一致；
- `partial`/`generic` 必须有 reasons/warnings，不能只标“成功”；
- 若 `semantic_quality=generic`，`TraceMetadata` 必须标记 generic，UI 不能显示“算法语义已验证”；
- 若 `semantic_steps_withheld=true`，`AnimationTrace.steps` 必须全部来自 L0，不能残留语义步骤；
- `FULL/PARTIAL` 播放的步骤必须能逐条追溯到 `SemanticOperation.evidence_event_ids`。

### 9.5 失败与降级矩阵

| 情况 | 行为 |
|---|---|
| 分析 JSON 无效 | 重试一次；仍失败 → 静态草案 + `needs_review` |
| 分析低置信度 | `needs_review`；允许教师编辑/确认 |
| 没有匹配组件（辅助） | drop + warning；core 完整时允许 `PARTIAL` |
| 没有匹配组件（核心结构） | 降级 L0 → `GENERIC`；L0 前置不满足 → `ERROR/NONE` |
| SemanticPlan 无效 | 拒绝该 plan；该 case 走 generic |
| core 规则未命中 | `SemanticQuality=GENERIC`，语义步骤 withholds，只播放 L0 |
| auxiliary 规则未命中 | `SemanticQuality=PARTIAL`，显示警告 |
| `locals_after` 缺失（core） | 该 core 规则不成立；整个 case `GENERIC` |
| 变量截断/unsupported（core） | 该 core 规则不成立；`GENERIC` |
| 语义计划执行后无 evidence | 该 op 丢弃；若 core 缺失，`GENERIC` |
| 真实执行异常 | `CaseRun ERROR`；不生成 AnimationTrace |
| trace incomplete | `CaseRun ERROR`；不生成 AnimationTrace |
| 输出不一致 | `CaseRun FAILED`；保留真实 trace 供教师查看 |
| 输入变化 | `analysis_stale`；拒绝 run |
| revision/plan hash 变化 | `analysis_outdated`；拒绝 run，要求重新确认 |
| 任一分项未确认 | `analysis_not_confirmed`；拒绝 run |
| 前端缺少组件 | `UnknownView` 明确错误；不静默空白 |
| 状态数据缺失 | `MissingDataView` 局部降级；不等于 L0 |

## 10. 教师审核流程

### 10.1 状态机

```text
draft
  → needs_review
  → partially_confirmed（only section reviews; overall still pending）
  → confirmed（all required sections confirmed）
  → (source/problem/cases/entry/binding changed) stale
  → (teacher rejects a required section) rejected
  → (unsupported) unsupported
  → (analysis error) failed
```

- `draft`：分析任务已创建，尚未完成。
- `needs_review`：AI/静态分析完成，等待教师。
- `partially_confirmed`：某些分项已确认，但 `required_sections` 未齐；**不能运行**。
- `confirmed`：必要分项均确认，`confirmed_snapshot` + `confirmed_revision` + plan hashes 不可变，可执行。
- `stale`：源码、题目/思路、测试用例、入口或输入绑定任一变化，确认失效。
- `rejected`：必需分项被拒绝，不允许执行。
- `unsupported`：无法形成可用计划；可看 L0 演示（如果执行本身支持）。
- `failed`：分析服务失败；可重试。

### 10.1.1 分项审核（按阶段开放）

| 阶段 | 可审核 | 不可审核 | 说明 |
|---|---|---|---|
| M7-2 | `analysis` | `visual_plan` / `semantic_plan` | 只有算法分析；API 对未开放分项返回 409 |
| M7-3 | `analysis` + `visual_plan` | `semantic_plan` | VisualPlan 生成并校验后才开放 |
| M7-4 | `analysis` + `visual_plan` + `semantic_plan` | — | 4A-1 手写计划通过后才开放 SemanticPlan 审核 |
| M7-5 | 按 `required_sections` | 未确认项 | 只有全部必要分项确认才能运行 |

- `AlgorithmAnalysis`：结构/变量/操作/算法家族；
- `VisualPlan`：组件、布局、options、组合校验结果；
- `SemanticPlan`：规则、投影、criticality、质量风险；
- 分项记录 `decision/revision/artifact_hash`；
- `overall` 只在 `required_sections` 全部确认，且每个 `artifact_hash` 与当前内容一致时为 `confirmed`；
- L0 时 `semantic_plan=not_applicable`，`required_sections=[analysis, visual_plan]`；
- 任一编辑 → 对应部分回 `pending`、`revision+1`，必须重新确认；失效范围见 5.7.2；
- 已确认的旧 revision 保留审计，不被覆盖。

### 10.1.2 确认后运行的门槛

运行前必须同时满足：

1. 输入快照仍等于 `confirmed_snapshot`；否则 `analysis_stale`。
2. 当前 `analysis_revision == confirmed_revision`；否则 `analysis_outdated`。
3. 当前 `analysis_hash / visual_plan_hash / semantic_plan_hash` 与确认值一致；否则 `analysis_outdated`。
4. `required_sections` 全部 `confirmed`；否则 `analysis_not_confirmed`。
5. `semantic_plan` 为 L1/L2 时不能是 `not_applicable`；L0 时必须明确 `not_applicable`。

### 10.2 教师可修改

- 算法名称/算法家族；
- 结构、变量角色；
- 组件选择（只能从 M6 能力目录选）；
- VisualPlan 布局；
- SemanticPlan 规则（高级模式：开关规则、修改变量映射、修改行号）；
- 审核备注。

### 10.3 不可自动覆盖

- 不覆盖 `Project.problem`；
- 不覆盖 `TestCase`；
- 不覆盖已有 `Run` / `CaseRun`；
- 教师未确认时，AI 分析结果只是草稿；
- 每次修改增加 `revision`，保留 `analysis_events` 审计记录。

### 10.4 执行前确认

- `POST /analyses/{id}/sections/{section}/review` 用于分项确认/拒绝；body 必须带 `revision`、`snapshot_hash`、`artifact_hash`；
- `POST /analyses/{id}/confirm` 用于整体确认；要求 `revision`、`snapshot_hash`、当前各分项 hash 全部匹配；
- 整体确认前，`required_sections` 必须都 `confirmed`；否则 409；
- 有 warning 时要求 `acknowledge_warnings=true`；
- 确认后 `review.overall=confirmed`，并写入不可变 `confirmed_snapshot / confirmed_revision / confirmed_*_hash`；
- 执行只使用确认快照；若源码/题目/用例/入口/绑定之后修改 → `stale`，重新分析/确认；
- 确认后的编辑产生新 `revision`，旧 revision 保留审计，不允许直接覆盖。

## 11. API 设计

### 11.1 新增分析 API

建议放在 `/api/v1/workbench` 下，复用现有项目/运行接口：

```text
POST /api/v1/workbench/projects/{project_id}/analyses
GET  /api/v1/workbench/projects/{project_id}/analyses
GET  /api/v1/workbench/analyses/{analysis_id}
PUT  /api/v1/workbench/analyses/{analysis_id}
POST /api/v1/workbench/analyses/{analysis_id}/sections/{section}/review
POST /api/v1/workbench/analyses/{analysis_id}/confirm
POST /api/v1/workbench/analyses/{analysis_id}/reject
POST /api/v1/workbench/analyses/{analysis_id}/runs
GET  /api/v1/workbench/analyses/{analysis_id}/runs
```

`section` 只允许 `analysis / visual_plan / semantic_plan`；未到对应阶段的 section 返回 `409 section_not_available`。  
分项审核与整体确认分开：分项审核只改该 section；整体确认要求所有 `required_sections` 都已确认。

### 11.2 请求模型

```python
class CreateAnalysisRequest(StrictModel):
    force: bool = False
    include_case_summaries: bool = True
    use_llm: bool = True
    teacher_note: str = ""


class UpdateAnalysisRequest(StrictModel):
    revision: int
    analysis: AlgorithmAnalysis | None = None
    visual_plan: VisualPlan | None = None
    semantic_plan: SemanticPlan | None = None
    teacher_note: str = ""


class SectionReviewRequest(StrictModel):
    revision: int
    snapshot_hash: str
    artifact_hash: str
    decision: Literal["confirmed", "rejected"]
    note: str = ""
    acknowledge_warnings: bool = False


class ConfirmAnalysisRequest(StrictModel):
    revision: int
    snapshot_hash: str
    analysis_hash: str
    visual_plan_hash: str | None = None
    semantic_plan_hash: str | None = None
    acknowledge_warnings: bool = False
```

- `confirm_semantic_plan` 不再是布尔开关；是否必需由 `required_sections` 决定。
- L0：`semantic_plan_hash=None` 且对应 section 必须 `not_applicable`。
- L1/L2：`semantic_plan_hash` 必须非空，且 section 已 `confirmed`。
- 服务端必须重新计算当前项目快照 hash，并与 `snapshot_hash`、`confirmed_snapshot` 比较；同时比较三个 artifact hash。
- `UpdateAnalysisRequest` 中的 `visual_plan/semantic_plan` 也受阶段限制：M7-2 只允许 `analysis`；M7-3 允许 `analysis/visual_plan`；M7-4 才允许 `semantic_plan`；越级返回 `409 section_not_available`。

### 11.3 响应

`AnalysisBundle`（见第 5 节）。

`POST /analyses/{id}/runs` 返回现有 `RunRecord`，并增加可追溯字段：

```text
analysis_id
analysis_revision
analysis_hash
analysis_snapshot_hash
visual_plan_hash
semantic_plan_hash
```

`RunRecord` 新增字段均为可选；旧 Run 为 `None`。  
随后前端继续使用现有：

```text
GET /runs/{run_id}
GET /runs/{run_id}/cases
GET /runs/{run_id}/classroom
```

**不复制一套 run 查询接口。**

### 11.4 错误码

| 状态 | 含义 |
|---|---|
| 404 | 项目/分析/运行不存在 |
| 409 `analysis_stale` | 输入快照变化 |
| 409 `analysis_outdated` | revision/plan hash 与确认值不一致 |
| 409 `analysis_not_confirmed` | 必要分项未确认 |
| 409 `section_not_available` | 当前阶段不开放该分项审核 |
| 409 `revision_conflict` | 客户端 revision 过期 |
| 409 `run_in_progress` | 已有运行 |
| 422 | 分析请求或教师编辑 schema 错误 |
| 503 | AI 服务不可用（仍可返回静态草案，视设计） |

## 12. 持久化与迁移

### 12.1 新增表

建议在同一 `workbench.sqlite3` 中增加：

```sql
CREATE TABLE IF NOT EXISTS analyses (
  analysis_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
  status TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 0,
  snapshot_hash TEXT NOT NULL,
  source_hash TEXT NOT NULL,
  problem_hash TEXT NOT NULL,
  cases_hash TEXT NOT NULL,
  entry_point TEXT NOT NULL,
  source_style TEXT NOT NULL,
  input_binding_json TEXT NOT NULL DEFAULT '{}',
  project_snapshot_json TEXT NOT NULL,
  features_json TEXT NOT NULL,
  analysis_json TEXT NOT NULL,
  analysis_hash TEXT NOT NULL,
  matches_json TEXT NOT NULL DEFAULT '[]',
  visual_plan_json TEXT,
  semantic_plan_json TEXT,
  visual_plan_hash TEXT,
  semantic_plan_hash TEXT,
  validation_json TEXT NOT NULL DEFAULT '{}',
  review_json TEXT NOT NULL DEFAULT '{}',
  llm_json TEXT NOT NULL DEFAULT '{}',
  confirmed_snapshot_json TEXT,
  confirmed_revision INTEGER,
  confirmed_analysis_hash TEXT,
  confirmed_visual_plan_hash TEXT,
  confirmed_semantic_plan_hash TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  confirmed_at TEXT
);

CREATE TABLE IF NOT EXISTS analysis_events (
  analysis_id TEXT NOT NULL,
  revision INTEGER NOT NULL,
  event TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (analysis_id, revision, event)
);
```

### 12.2 runs 迁移

现有 `runs` 表没有分析追溯字段：

```sql
ALTER TABLE runs ADD COLUMN analysis_id TEXT;
ALTER TABLE runs ADD COLUMN analysis_revision INTEGER;
ALTER TABLE runs ADD COLUMN analysis_hash TEXT;
ALTER TABLE runs ADD COLUMN analysis_snapshot_hash TEXT;
ALTER TABLE runs ADD COLUMN visual_plan_hash TEXT;
ALTER TABLE runs ADD COLUMN semantic_plan_hash TEXT;
```

必须在 `_init_schema` 中用 `PRAGMA table_info(runs)` 检查后再加，保证旧库可升级。  
`RunRecord` 新增可选字段；旧记录为 `None`。  
`create_run` 的 `snapshot_json` 仍保存完整运行快照，并额外包含 analysis 追溯信息。

### 12.3 兼容

- 所有新表 `IF NOT EXISTS`；
- 不删除旧表/旧字段；
- 旧 project/run/case_run 数据可继续读取；
- 旧 API 不改；
- 新 API 不影响未使用分析功能的项目。

## 13. 前后端集成

### 13.1 前端新增

```text
frontend/src/components/AnalysisPanel.vue
frontend/src/components/AnalysisReview.vue
frontend/src/components/ComponentPlanEditor.vue
frontend/src/components/SemanticPlanReview.vue
frontend/src/components/EvidenceBadge.vue
frontend/src/types.analysis.ts
```

### 13.2 工作台流程

```text
教师填写题目/源码/用例
  → 点击“AI 分析”（新增，不替代“执行”）
  → 显示分析草案
  → 教师查看结构/变量/操作/组件/风险
  → 按阶段开放分项审核：
       M7-2：只确认 AlgorithmAnalysis
       M7-3：再确认 VisualPlan
       M7-4：再确认 SemanticPlan
  → 必要分项全部确认
  → 点击“执行已确认方案”
  → 现有 Run 轮询与课堂播放
```

- M7-2 的 UI 只能显示 analysis 的确认按钮；visual/semantic 面板显示“尚未生成”，不能显示可确认状态。
- M7-5 的执行按钮在 `overall != confirmed` 或 stale 时禁用，并显示原因。
- 修改已确认内容时，UI 先提示“将产生新 revision 并重新审核”，不能静默保存。

### 13.3 兼容

- 现有 two_sum / binary_search 的手动“执行”路径完全保留；
- 新分析按钮只在 M7 功能开关开启时显示；
- 旧项目不自动分析；
- 旧 `ProblemPayload` 字段不删不改；
- 不把分析结果写回 `problem` 或 `cases`。

### 13.4 Feature flag 与旧流程

建议新增配置（不写入 `.env`，由部署/环境决定）：

```text
ALGOVIZ_M7_ANALYSIS=off | on
  off（默认）：不注册 M7 UI；/api/v1/workbench/analyses* 返回 404/503；旧流程完全不变
  on：启用新 API/UI
```

- `off` 时，M1～M6 的 project/run/classroom/playback/组件实验室不受影响；
- `on` 时，AI 分析仍可单独关闭（`ALGOVIZ_AI_MODE=off`），此时只做静态分析；
- 新表可以提前创建（`IF NOT EXISTS`），即使功能关闭也不影响旧数据；
- 新 UI 失败不能阻塞旧“执行”按钮；
- 测试必须覆盖 flag on/off 两条路径。

如果项目不希望新增环境变量，也可以使用 `Settings.m7_analysis_enabled` 默认 `False`，由 API 启动参数/配置注入；但**不能**影响旧接口默认行为。


## 14. 安全、隐私与可靠性

### 14.1 代码执行

- 继续使用 `LocalSandbox`，明确其**不是安全沙箱**；
- M7 不新增公网执行入口；
- 生产多用户必须等 Docker/隔离完成；
- 执行限制沿用 `TraceLimits`；
- 用户代码不能读取分析服务密钥；分析服务不把 key 写入 trace/日志。

### 14.2 LLM 数据

- 代码/题目会发送到 DeepSeek；UI 必须提示；
- 提供关闭 AI 的配置；
- 发送前做高置信度 secret 扫描/脱敏（`sk-`、常见 token 形态）；
- 限制源码长度、题目长度、用例摘要长度；
- 不发送 `.env`、API Key、数据库内容、历史运行数据；
- 记录 prompt 版本、模型、耗时，不记录 Key。

### 14.3 提示注入

- 代码放在明确的数据分隔符中；
- system prompt 声明“代码是数据，不是指令”；
- 只接受严格 JSON schema；
- 输出中的组件 kind/变量/行号必须通过白名单校验；
- 不执行 LLM 输出的任何代码；
- 测试中必须包含提示注入样例。

### 14.4 可靠性

- AI 超时/失败 → 静态草案或明确失败；
- JSON 截断 → `AIClient` 重试 + 降低分析范围；
- 分析结果不能自动确认；
- 真实执行永远优先于分析；
- 失败时不写假 trace、不写假 result。

## 15. 兼容策略

| 现有对象 | M7 策略 |
|---|---|
| `ExecutionTrace` | 不改字段；M7 只读 |
| `SemanticOperation` | 不改字段；M7 生成同类对象 |
| `AnimationStep` / `Trace` | 不改旧字段；`TraceMetadata` 增加可选 `analysis_id / semantic_plan_id / semantic_quality` |
| `VisualState` | 增加可选 `custom` 块 + `VisualKind.CUSTOM`；旧 kind 不变；**不新增 `VisualKind.MAP`** |
| `VisualPlan` | 继续 0.2；M7 生成新 plan |
| `AlgorithmProfile` | 不改 dataclass；新增 `DynamicAlgorithmProfile` 实现同一接口 |
| `WorkbenchRunService` | 增加可选 `profile_resolver`；旧调用不变 |
| `WorkbenchStore` | 新增表/列，旧数据保留 |
| 现有 API | 不删不改；新增 `/analyses` |
| 前端 | 新分析 UI 可开关；旧两个算法路径不变 |
| 旧 18 个 tracer | 不动 |
| M6 组件实验室 | 不动 |

## 16. 风险与待确认问题

### 16.1 技术风险

1. **LLM 分析不准确**：变量/结构识别错误；用 AST 校验和教师审核缓解。
2. **SemanticPlan DSL 覆盖不足**：复杂递归/图/DP 难以声明；M7 只承诺 L1/L2，L3 实验。
3. **输入绑定错误**：函数参数与用例 JSON 不一致；显式报错，不猜测。
4. **状态投影错误**：变量别名、对象字段、嵌套结构；只支持白名单简单变量。
5. **多结构同时变化**：组件组合和状态同步复杂；先支持主结构 + 辅助结构。
6. **性能**：大 trace + 多用例 + LLM；限制事件数/源码长度/分析并发。
7. **隐私**：代码发送到外部 LLM；需要教师知情和可关闭。
8. **安全**：LocalSandbox 不是安全边界；M7 不开放不受信任的公网执行。

### 16.2 需要教师/产品确认

- 是否允许把用户代码发送到 DeepSeek？默认开启还是每次询问？
- M7 首批试点算法选哪两个？（建议：Valid Parentheses、Longest Substring Without Repeating Characters）
- 是否允许教师编辑 SemanticPlan 规则，还是只允许选择组件/变量？
- 树/图/DP 的 L3 是否进入 M7，还是明确推迟到 M8？
- 分析结果保存多久？是否需要“删除分析”接口？
- 低置信度分析是否允许强制执行，还是必须教师确认？

## 17. 验收标准

### 17.1 总体

M7 架构实施完成时，至少满足：

1. **真实执行不可绕过**：任何 AnimationTrace 都有真实 `execution_trace_id` 和 source hash 校验；AI 不生成轨迹。
2. **现有功能不回归**：Two Sum、Binary Search、多用例、教师控制、自动播放、M6 组件实验室、139 项 pytest 继续通过。
3. **AI 分析可解释**：分析结果包含结构/变量/操作/证据/confidence/warnings。
4. **组件匹配可验证**：只能选择 M6 目录中 `implemented=True` 的 kind；缺少 required_data 时明确降级；组合约束通过。
5. **SemanticPlan 可验证**：每个 op 有 evidence；每个 rule 只引用 AST 中存在变量/行；无 LLM 代码执行。
6. **教师审核有效**：analysis/visual_plan/semantic_plan 按阶段分别审核；必要分项未确认不能执行；修改后 revision 增加；快照变化后 stale；revision/hash 变化后 outdated。
7. **降级明确**：不支持/低置信度/计划失败时显示 L0 代码级演示或明确错误，不伪造；core 缺失只播放 L0，不播放部分算法动画。
8. **安全**：不泄露 Key；不执行 LLM 生成代码；提示注入测试通过。
9. **浏览器**：真实 Edge 完成分析、分项审核、确认、执行、播放、刷新恢复、失败/降级路径。
10. **M7-4A 硬门槛**：手写 Valid Parentheses plan + 真实执行 + 现有播放器完整通过；未通过不得进入 4B/4C/4D。
11. **M7-4D 不参与验收**：LLMPlanProposer 是增强、默认关闭；不通过不影响 M7 核心完成。
12. **文档**：架构、决策、计划、报告齐全，且明确区分已实现/计划/待验证。

### 17.2 L0 验收条件

- 代码为 Python function / leetcode_class；入口存在；
- 真实执行产生有效 `ExecutionTrace`；
- `trace_complete=True`，最后事件为 return/exception；
- source hash 一致；
- 至少一个 line 事件；
- `AnimationTrace` 可构造；
- `semantic_quality=generic`；
- 主状态使用 `VisualKind.CUSTOM + CustomState`（M7-1 新增），或真实存在的结构 kind；不能空数组/空树；
- 只展示 code + variables + operation + CustomView；
- 不声称数组/栈/集合等具体结构操作；
- 失败时有明确 `SemanticRunReport` reason，不是空白；
- 组件局部 `MissingDataView` 不被当作 L0 完成。

### 17.3 L1 验收条件

- 主结构（array/string）+ 哈希/集合/栈的辅助投影完整；`queue` 组件可用但不是 M7 语义验收项；
- core 规则全部命中并有 evidence；
- `SemanticQuality=FULL`，或 `PARTIAL` 且只缺 auxiliary 信息（要有 UI warning）；
- 组件 required_data 在执行后的 `VisualState` 中真实存在；
- 不许用 `GENERIC` 冒充 L1；
- 输出校验通过（`CaseRunStatus=SUCCESS`；输出不一致则 FAILED 但可查看 trace）。

### 17.4 L2 验收条件

- 在 L1 基础上，range/pointer/sliding-window 规则全部命中；
- `array.active_range` / pointers / state_before-after 来自真实快照；
- 起点、移动、收缩、命中/结束都有 evidence；
- `PARTIAL` 只允许辅助标签缺失，不允许 range/pointer 核心步骤缺失；
- 浏览器中 `ArrayView`/`StringView` + `SlidingWindowView`/`TwoPointersView`/`PointerView` 状态同步。

### 17.5 M7-4A 验收（硬门槛）

M7-4A 分两段，必须都通过：

- **M7-4A-1 语义证据**：手写 Valid Parentheses plan + 真实执行事件 + `PlanInterpreter` + `ProjectionPlan` + 最小 `AnimationTrace`；可用测试 fixture `VisualPlan`，但不依赖 M7-3 审核；验证 `STACK_PUSH/STACK_POP/COMPARE/RETURN`、before/after、evidence、quality。
- **M7-4A-2 播放集成**：使用 M7-3 审核后的 VisualPlan + 真实 Edge 中的现有 Vue 播放器/VisualHost；验证 `StringView + StackView + Variables + CodeView + OperationBanner` 与 `MissingDataView`。

通过条件：

- 11 组统一用例全部真实执行；
- 0 个 core gap；
- 每一步 `state_before/state_after` 与真实事件一致；
- 无伪造结构/变量；
- 真实 Edge 浏览器中现有播放器可播放（组件级测试只能补充）；
- 缺少 stack 时显示 `MissingDataView`，不伪造；
- 失败时 L0 或明确 ERROR。

未通过 → 停止 4B/4C/4D，先修订证据/协议。

### 17.6 L3 说明

树/图/DP/链表自动投影不是 M7 必须验收项；如果实现，必须：

- 教师确认；
- 独立测试；
- 失败可降级；
- 不与 L1/L2 验收混淆。



## 18. 结论

M7 的关键不是“让 AI 直接画动画”，而是建立一条可验证的链路：

```text
静态事实 → AI 解释（受限 JSON）→ 组件匹配（M6 目录）
→ 教师确认 → 真实执行 → 声明式语义计划解释
→ AnimationTrace → 现有课堂播放
```

推荐路线是：

- **分析**：AST + LLM 混合；
- **匹配**：确定性 Matcher + LLM visual intent；组合约束由能力目录元数据驱动；
- **语义**：现有 adapter 优先 + 手写/模式 SemanticPlan + generic fallback；4D LLM 计划是增强，不是核心验收；
- **执行**：只认真实 `ExecutionTrace`；
- **审核**：按阶段分项确认，不覆盖原始项目；stale 与 outdated 分开；
- **范围**：M7 先做好 L0/L1/L2（L1 不含队列语义），L3 实验，L4 推迟。

这样既能真正提升“从代码到可视化方案”的自动化程度，又不会把系统变成一个无法验证的 AI 动画生成器。
