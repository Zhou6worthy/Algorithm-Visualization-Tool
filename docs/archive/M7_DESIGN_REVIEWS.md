# M7 设计阶段报告与审查记录（归档）

> 本文件合并了 M7 设计阶段的 3 份过程文档，仅供追溯；**当前有效的设计文档是**`docs/architecture/M7_ARCHITECTURE.md`、`M7_IMPLEMENTATION_PLAN.md`、`M7_ARCHITECTURE_DECISIONS.md`，实施结果见 `docs/reports/M7_IMPLEMENTATION_REPORT.md`，进度总览见 `docs/PROJECT_HANDOVER.md`。

---

## M7 架构阶段报告

> 原文件：`docs/reports/M7_ARCHITECTURE_REPORT.md`（已合并归档）

> 本报告是 M7 首轮架构阶段报告。独立审查后的修订见 M7 预实施审查修订报告（本文第 2 部分）；最终一致性修订见 M7 最终文档一致性审查报告（本文第 3 部分）。如多处冲突，以最终审查报告和当前三份 M7 文档为准。

> 本轮只做 M7 架构设计，不开始大规模编码。  
> 已完成的文档：
> - [M7_ARCHITECTURE.md](../architecture/M7_ARCHITECTURE.md)
> - [M7_IMPLEMENTATION_PLAN.md](../architecture/M7_IMPLEMENTATION_PLAN.md)
> - [M7_ARCHITECTURE_DECISIONS.md](../architecture/M7_ARCHITECTURE_DECISIONS.md)

### 1. 本轮实际检查了哪些文件

#### 1.1 执行与语义

- `algoviz/protocol/execution.py`
- `algoviz/execution/orchestrator.py`
- `algoviz/execution/profile_case_runner.py`
- `algoviz/execution/case_runner.py`
- `algoviz/execution/semantic.py`
- `algoviz/execution/binary_search_semantic.py`
- `algoviz/execution/trace_adapter.py`
- `algoviz/execution/binary_search_trace_adapter.py`
- `algoviz/execution/validator.py`
- `algoviz/execution/static_analyzer.py`
- `algoviz/execution/python_adapter.py`
- `algoviz/execution/harness.py`
- `algoviz/execution/safe_serializer.py`
- `algoviz/execution/sandbox.py`

#### 1.2 协议与教学

- `algoviz/protocol/events.py`
- `algoviz/protocol/visual.py`
- `algoviz/protocol/cases.py`
- `algoviz/protocol/hints.py`
- `algoviz/protocol/teaching.py`
- `algoviz/protocol/__init__.py`
- `algoviz/teaching/classroom.py`
- `algoviz/teaching/playback.py`
- `algoviz/teaching/two_sum_profile.py`
- `algoviz/teaching/binary_search_visual_profile.py`
- `algoviz/algorithms/profiles.py`

#### 1.3 工作台与 AI

- `algoviz/workbench/models.py`
- `algoviz/workbench/store.py`
- `algoviz/workbench/service.py`
- `algoviz/workbench/api.py`
- `algoviz/api/app.py`
- `algoviz/ai/client.py`
- `algoviz/ai/parser.py`
- `algoviz/ai/prompts.py`
- `algoviz/config.py`

#### 1.4 M6 组件能力

- `algoviz/components/capabilities.py`
- `algoviz/components/api.py`
- `frontend/src/components/registry.ts`
- `frontend/src/components/VisualHost.vue`
- `frontend/src/types.ts`
- `frontend/src/api.ts`
- `frontend/src/App.vue`

#### 1.5 文档与测试

- `docs/architecture/M6_ARCHITECTURE_REVIEW.md`
- `docs/reports/M6_IMPLEMENTATION_REPORT.md`
- `docs/reports/M5_IMPLEMENTATION_REPORT.md`
- `tests/test_m6_*.py`
- 当前 `pytest` 全量测试

#### 1.6 基线验证

实际运行：

```text
pytest -q
139 passed
0 failed / 0 errors / 0 skipped
```

本轮没有修改任何应用代码、`.env`、数据库、历史输出或用户数据。  
`docs/` 中只新增 M7 设计文档和本报告。

### 2. 当前架构可以直接复用的部分

#### 2.1 执行链

`M1Executor.run_function()` 已经接受外部传入的 `semantic` 和 `trace_adapter`：

```python
result = executor.run_function(
    name=run_id,
    source=source,
    style=style,
    entry_point=entry_point,
    args=args,
    input_data=input_data,
    expected_output=expected,
    check_output=expected is not None,
    semantic=profile.semantic_factory(),
    trace_adapter=profile.trace_adapter_factory(),
    algorithm_hint=profile.key,
)
```

这意味着 M7 **不需要重写执行器**，只需要构造 `DynamicAlgorithmProfile`，提供：

- `semantic_factory`：返回 `PlanInterpreterSemanticTracer`；
- `trace_adapter_factory`：返回 `PlanTraceAdapter`；
- `visual_profile`：提供 `build_visual_plan()` 与 `project_variables()`；
- `prepare_case`：绑定测试用例输入；
- `hints_builder`：通用/空提示。

#### 2.2 Profile 接口

现有 `AlgorithmProfile` 字段：

```text
key / title / category
visual_profile
semantic_factory
trace_adapter_factory
prepare_case
hints_builder
function_entry_point / class_entry_point
description
```

M7 可以新增 `DynamicAlgorithmProfile`，实现同一接口；不需要改 dataclass，也不需要把动态算法注册进全局 registry。

#### 2.3 课堂装配

`build_classroom_deck()` 已经接收 `AlgorithmProfile`：

- `profile.build_visual_plan()`
- `profile.project_variables(step.state_after, step)`
- `profile.build_hints(trace)`

M7 只需提供动态 profile，就能复用现有 deck / step_views / hints / 前端播放。

#### 2.4 组件能力

`ComponentCapabilityRegistry` 已经提供：

- `all()`
- `get(kind)`
- `has(kind)`
- `query(structure=..., operation=..., category=...)`
- `to_payload()`

M7 Matcher 可以用这些接口做候选集和评分；不需要读取 Vue 源码。

#### 2.5 工作台与播放

- `WorkbenchStore` 已有 project/problem/case/run/case_run；
- `WorkbenchRunService` 已有后台执行、持久化、课堂数据；
- `PlaybackController` / Vue `usePlayback` 已支持教师手动与自动播放；
- `VisualHost` 已支持动态组件、UnknownView、MissingDataView。

### 3. 需要新增的接口

#### 3.1 协议

```text
algoviz/protocol/analysis.py
  AnalysisStatus / StructureKind / VariableRole / AdapterDecision
  AlgorithmAnalysis / CodeFeatures / Evidence
  ComponentMatch / AnalysisValidation / AnalysisReview
  SemanticRule / SemanticPlan / ProjectionPlan
  AnalysisBundle
```

#### 3.2 分析服务

```text
algoviz/analysis/
  code_features.py
  analyzer.py
  prompts.py
  validator.py
  matcher.py
  layout_templates.py
  plan_synthesizer.py
  plan_interpreter.py
  projection.py
  trace_planner.py
  profile_factory.py
  service.py
  store.py
```

#### 3.3 工作台 API

```text
POST /api/v1/workbench/projects/{project_id}/analyses
GET  /api/v1/workbench/projects/{project_id}/analyses
GET  /api/v1/workbench/analyses/{analysis_id}
PUT  /api/v1/workbench/analyses/{analysis_id}
POST /api/v1/workbench/analyses/{analysis_id}/confirm
POST /api/v1/workbench/analyses/{analysis_id}/reject
POST /api/v1/workbench/analyses/{analysis_id}/runs
GET  /api/v1/workbench/analyses/{analysis_id}/runs
```

#### 3.4 现有代码的必要小改动

- `WorkbenchRunService`：增加可选 `profile_resolver`，默认仍 `get_profile`。
- `WorkbenchStore`：
  - 新增 `analyses` / `analysis_events`；
  - `runs` 增加 `analysis_id` 列（迁移）。
- `RunRecord`：增加可选 `analysis_id`。
- `TraceMetadata`：可选 `analysis_id` / `semantic_plan_id` / `semantic_quality`。
- `VisualState`：建议增加可选 `custom` 块 + `VisualKind.CUSTOM`，用于 L0 兜底；否则只能用现有组合并明确“不伪造结构”。

这些改动都应是**可选、向后兼容**的；不删除旧字段/旧 API。

### 4. 当前架构的不足与不确定性

#### 4.1 已确认的不足

1. 没有 `AlgorithmAnalysis`/`SemanticPlan` 协议。
2. 没有任意代码的 `CodeFeatureAnalyzer`；`StaticFacts` 缺少读写/调用图。
3. `WorkbenchRunService` 固定 `get_profile(algorithm)`，无法直接运行动态 profile。
4. `WorkbenchStore` 没有分析表/分析审核。
5. `VisualState` 必须有主状态块，L0 代码级演示没有合适的 generic 状态。
6. `ComponentCapabilityRegistry.query` 单条件，匹配器需要内存多条件评分。
7. `AIClient.chat_json` 不做 schema/证据校验。
8. `ProblemPayload.algorithm` 前端下拉只有两个算法；分析流程需要独立入口。
9. `Two Sum / Binary Search` 的 `verify`/hints 是算法专用，动态 profile 需要通用 hints。
10. `LocalSandbox` 仍只适合本机可信代码，M7 不应扩大执行信任边界。

#### 4.2 设计上的不确定性

- **LLM 分析准确率**：没有真实基准；需要 fake client + 教师审核 + 失败降级。
- **SemanticPlan DSL 的表达力**：能否覆盖除试点外的常见算法，需要 M7-4 实测；不排除只支持 L1/L2。
- **树/图/DP 的投影**：M6 组件存在，但任意代码到 TreeState/GraphState/MatrixState 的投影很难，建议 L3 实验或 M8。
- **输入绑定**：不同教师的测试用例 JSON key 与函数参数不一致；自动绑定可能失败，必须允许教师确认。
- **可视化组合**：多结构同时变化的布局/信息密度需要教师反馈；不能只靠自动布局。
- **代码外发隐私**：教师是否接受代码发送到 DeepSeek，需要产品确认；默认应可关闭。
- **提示注入**：只能降低风险，不能完全消除；schema/白名单/不执行代码是必要边界。
- **复杂度**：LLM 给出的复杂度不能作为证明；只能作为教学提示，并标注依据/置信度。

### 5. 推荐实施顺序

#### 推荐顺序

```text
M7-0 架构审计（本轮）
M7-1 分析协议 + CodeFeatureAnalyzer + AnalysisStore + 静态草案
M7-2 LLM 分析 + Validator + 审核 API
M7-3 ComponentMatcher + VisualPlan 提案 + 只读审核 UI
M7-4 SemanticPlan DSL + 解释器 + Projection + L0 兜底 + 两个试点
M7-5 AnalysisRunService + 教师编辑/确认 + 前端完整流程
M7-6 真实浏览器 + 安全 + 回归 + 文档
M7-7（可选）AI 测试用例建议 → 建议 M8
```

#### 为什么这个顺序

1. 先协议和存储，避免 LLM prompt 反复改 schema。
2. 先静态分析，保证 AI 关闭时也有可用草案。
3. 先 Matcher，可以在不执行的情况下验证组件选择。
4. 先 SemanticPlan，能最早暴露“规则 DSL 是否够用”。
5. 再接运行，避免把未验证的分析直接放进课堂。
6. 最后浏览器/安全，覆盖旧路径回归。

#### 不建议的顺序

- 先做完整前端 AI 面板，再补后端协议；
- 先做 LLM 生成 adapter，再考虑校验；
- 先做树/图/DP 自动投影，再验证数组/栈等基础模式；
- 直接把分析结果写回 project/problem/cases。

### 6. 预计最困难的技术问题

按难度排序：

1. **任意代码到语义操作的可靠映射**：变量别名、动态类型、容器嵌套、递归。
2. **状态投影的正确性**：`locals_before/after`、多结构同步、truncation/unsupported。
3. **SemanticPlan DSL 的表达力与安全性平衡**：太弱覆盖不足，太强变成一门语言。
4. **LLM 输出校验与提示注入防护**：schema 只能保证结构，不能保证语义正确。
5. **输入绑定**：教师用例 JSON 与函数签名不一致。
6. **多结构组件的布局与信息密度**：自动组合容易信息过载。
7. **教师审核 UI**：既要可解释，又不能暴露过多内部复杂度。
8. **真实执行失败/降级路径**：必须清楚区分分析失败、执行失败、适配失败。
9. **测试策略**：AI 不确定，必须 fake client + 真实执行 + 浏览器三层测试。
10. **性能/成本**：大代码、大 trace、多用例、LLM 调用次数。

### 7. 哪些功能应推迟到 M8

- AI 自动生成/修改/插入测试用例；
- AI 自动生成并执行 SemanticAdapter 代码；
- 任意树/图/DP/递归的完整自动语义；
- Java / C++ / stdin 支持；
- Docker 生产沙箱/多租户；
- 账户、权限、协作、云端部署；
- 自动生成完整教学讲解/提示词（M7 只做基础 hints）；
- 跨算法自动迁移已确认的 SemanticPlan；
- 自动修复失败的分析计划。

### 8. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| LLM 幻觉 | 错误结构/变量/组件 | AST cross-check、schema、教师确认 |
| 提示注入 | 越权指令 | 代码数据分隔、system 约束、JSON schema、不执行输出 |
| 假轨迹 | 教学错误 | 真实执行唯一来源、evidence、source hash |
| 组件不存在 | 前端空白 | 只允许能力目录 kind、UnknownView |
| 数据缺失 | 空组件 | MissingDataView、Matcher 降级 |
| 执行失败 | 无演示 | 明确错误，不补假轨迹 |
| 代码外发 | 隐私 | 可关闭、提示、脱敏、限制长度 |
| LocalSandbox 不安全 | 安全边界 | 明确限制、不开放公网执行 |
| 旧系统回归 | 课堂不可用 | feature flag、旧路径不变、全量回归 |
| 规则 DSL 不够 | 覆盖不足 | L0/L1/L2 分级，L3 实验，M8 扩展 |

### 9. 验收标准（架构阶段）

本轮架构阶段验收：

1. 三份设计文档完成，且明确区分已实现/计划/待验证；
2. 实际代码审计，不虚构接口；
3. 发现并记录 M1～M6 的缺口；
4. 给出可执行的阶段计划、文件清单、测试要求；
5. 给出关键技术决策的备选方案与推荐理由；
6. 明确真实执行、教师审核、错误降级、安全边界；
7. 不修改 `.env`、数据库、历史输出、用户数据；
8. 不开始大规模编码；
9. 当前基线 139 pytest 通过；
10. 等待教师审核后再进入 M7-1。

后续实现阶段验收见 [M7_IMPLEMENTATION_PLAN.md](../architecture/M7_IMPLEMENTATION_PLAN.md) 第 12 节。

### 10. 结论

当前 M1～M6 已经提供了 M7 最重要的地基：

- 真实 `ExecutionTrace`；
- 可插拔 `SemanticAdapter` / `TraceAdapter`；
- `AlgorithmProfile` / `ProfileCaseRunner`；
- `ClassroomDeck` 与课堂播放；
- M6 组件能力目录与动态装配。

M7 不应重写这些，而应新增：

```text
分析协议 + AST 特征 + LLM 受限分析
+ 确定性组件匹配
+ 声明式 SemanticPlan 解释器
+ 教师审核
+ 动态 AlgorithmProfile
```

推荐的核心原则：

> **AI 负责理解与建议，真实执行负责事实，教师负责确认，组件目录负责边界。**

本轮到此停止，等待教师审核和确认，不自行进入 M7-1 编码。


---

## M7 预实施审查修订报告

> 原文件：`docs/archive/M7_DESIGN_REVIEWS.md（原 docs/reports/M7_PRE_IMPLEMENTATION_REVIEW.md）`（已合并归档）

> 对应审查意见：M7 实施计划独立审查。  
> 本轮只修订架构、实施计划、决策记录，并新增本报告；**未开始 M7 编码**。  
> 未修改 `.env`、数据库、历史输出或用户原始数据。  
> **后续修订**：最终一轮一致性修订见 `M7 最终文档一致性审查报告（本文第 3 部分）`；若两文冲突，以最终审查报告和当前架构/计划/ADR 为准。

### 1. 本轮工作方式

1. 先重新检查真实代码，不根据旧报告推断。
2. 重点核对：
   - `PythonTraceCollector` 的事件与 locals 快照语义；
   - `SafeSerializer` 的截断/集合/字典行为；
   - `BranchArc` 的生成方式；
   - `SetView` 是否真实存在、是否注册、是否有能力目录；
   - `PythonExecutionAdapter`/`harness.py` 支持的执行风格与输入绑定范围。
3. 根据核对结果修订三份文档。
4. 重新验证基线测试。

基线结果：

```text
pytest -q
139 passed
0 failed / 0 errors / 0 skipped
```

### 2. 真实代码核对结果

#### 2.1 执行事件与 locals

依据 `algoviz/execution/collector.py`：

| 事件 | 实际字段 |
|---|---|
| `call` | 有 `locals_before`；`locals_after=None`；`changed=[]`；无 `after_event_id` |
| `line` | 有 `locals_before`；`locals_after` 由同 frame 下一个事件补写；`after_event_id` 指向下一个事件；`changed` 在补写时计算 |
| `return` | `locals_before=locals_after=current`；`changed=[]`；带 `return_value` |
| `exception` | `locals_before=locals_after=current`；`changed=[]`；带异常信息 |

其它事实：

- 最后 pending line 如果没有后续事件，`locals_after` 保持 `None`，`trace_complete=False`；
- `SafeSerializer` 最多保留 50 个 key；值受预算限制；
- set 转成排序 list，不能恢复插入顺序；
- dict 非原始 key 被跳过，key 转字符串；
- 自定义对象默认 `unsupported`；
- 截断/不支持会写成 `{"$truncated": ...}` / `{"$unsupported": ...}`；
- `BranchArc` 先 sequential，再由 AST 行号标记 `if_true/if_false/loop_back`，不是运行时分支 ID。

#### 2.2 SetView

实际核对：

```text
frontend/src/components/SetView.vue             存在（43 行）
frontend/src/components/registry.ts  set        已注册
algoviz/protocol/visual.py ComponentKind.SET    存在
algoviz/components/capabilities.py ComponentKind.SET 已注册
```

因此审查意见中“SetState 协议是否存在、前端是否真有 SetView”的疑虑，实际结论是：

> **SetView 确实存在，并已注册、已有能力目录。M7 不需要用 HashMapView 冒充 SetView。**

M7 仍需新增的是 `set_state` **投影**与计划规则，不是组件本身。

#### 2.3 执行/输入支持范围

依据 `python_adapter.py` / `harness.py`：

- 支持 `function` / `leetcode_class`；
- `stdin` 被显式拒绝；
- `M1Executor.run_function` 只传位置参数 `args`，没有 `kwargs`；
- `*args`/`**kwargs`/keyword-only 目前没有安全绑定路径；
- `harness._resolve_callable` 对类会 `cls()` 实例化，再调用方法。

### 3. 审查意见逐项处理

#### 3.1 SemanticPlan 证据链

**审查意见**：检查现有事件/locals/arcs 是否足够；不允许假设每个事件都有完整 locals；增加 M7-4A 原型。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md`
  - 新增 **2.7 执行证据契约与限制**：明确 `call` 无 after、`line` after 由同 frame 下一事件确认、`return/exception` changed 为空、快照截断、set 顺序不可恢复、BranchArc 是推断。
  - 5.6 增加 `SemanticRule.criticality/requires_after/allow_truncated`。
  - 8.3 明确 PlanInterpreter 不得假设 after。
  - 8.4 明确 before/after 获取规则。
  - 9.4/9.5 增加证据缺失的降级。
- `M7_IMPLEMENTATION_PLAN.md`
  - 0 节修订摘要。
  - 7 节 M7-4A 原型必须验证 10 条证据/状态条件。
  - 测试增加 `call` 无 after、`line` after 确认、截断、set 差集等用例。

**真实代码依据**：`collector.py`、`safe_serializer.py`、`static_analyzer.py`。

**尚未解决的风险**：

- 复杂嵌套对象/别名仍可能无法投影；
- `locals_after` 缺失时，某些 core rule 可能无法成立；
- 这些正是 M7-4A 要验证的 go/no-go 条件。

#### 3.2 语义计划部分失败

**审查意见**：重新设计单条规则失败/关键规则缺失/辅助信息缺失；不能把不完整语义伪装成完整演示；每个 CaseRun 独立质量；L0/L1/L2 验收条件。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md`
  - 5.6 新增 `SemanticQuality`（FULL/PARTIAL/GENERIC/NONE）、`SemanticGap`、`SemanticRunReport`。
  - 5.6 明确：
    - core 全命中 + 证据完整 → FULL；
    - core 全命中、auxiliary 缺失 → PARTIAL；
    - **任一 core 缺失 → GENERIC，不允许标 partial 算法演示**；
    - 无有效 trace → NONE。
  - 8.3.1 明确 CaseRunStatus 与 SemanticQuality 是两个维度。
  - 8.4/8.5 明确 PlanTraceAdapter/GenericCodeTraceAdapter 的失败条件。
  - 17.2/17.3/17.4 新增 L0/L1/L2 验收条件。
- `M7_IMPLEMENTATION_PLAN.md`
  - 7 节任务/测试/验收加入 `SemanticRunReport`；
  - 每个 case 独立 report；
  - core 缺失 → GENERIC；auxiliary 缺失 → PARTIAL。

**真实代码依据**：`ExecutionEvent.changed` 只对 line 补写；`validate_execution` 只校验执行完整性，不做语义质量。因此质量必须由 M7 独立报告。

**尚未解决的风险**：

- 哪些规则算 core 需要按算法模板定义；
- 教师可能不同意“core 缺失即 generic”，需要 UI 解释；
- auxiliary 缺失的 UI 表达需要真实浏览器验证。

#### 3.3 分析快照与版本管理

**审查意见**：统一 M7-2 和 ADR-006 的 stale 条件；分析至少绑定源码、题目、测试用例、入口参数；确认后不可变；教师修改产生新 revision；Run 可追溯实际 revision/plan。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md`
  - 5.7 新增 `AnalysisSnapshot`：source_hash、problem_hash、cases_hash、entry_point、source_style、input_binding、snapshot_hash。
  - `AnalysisBundle` 增加 `snapshot`、`confirmed_snapshot`、`visual_plan_hash`、`semantic_plan_hash`。
  - 9.1 执行前置改为检查完整 snapshot + 分项确认。
  - 10.1 状态机改为“源码/题目/用例/入口/绑定任一变化 → stale”。
  - 10.4 确认绑定 `confirmed_snapshot`；编辑产生新 revision + 重审。
  - 11.3 Run 响应增加 `analysis_id / analysis_revision / snapshot_hash / visual_plan_hash / semantic_plan_hash`。
  - 12.1/12.2 表结构增加相应字段/迁移。
- `M7_IMPLEMENTATION_PLAN.md`
  - M7-2 明确快照字段与 stale 条件；
  - M7-5 明确 Run 追溯字段；
  - M7-6 浏览器增加“修改题目/用例/入口 → stale”。
- `M7_ARCHITECTURE_DECISIONS.md`
  - ADR-006 更新为完整快照、不可变确认、Run 追溯。

**真实代码依据**：现有 `WorkbenchStore` 只有 `source_hash` 概念，`runs` 无 analysis 字段；需要新增列/表，且必须迁移。

**尚未解决的风险**：

- canonical hash 的规范化规则（JSON key 顺序、字符串空行、用例顺序）需要实现时固定；
- `entry_point`/绑定配置变化是否一定 stale，需要产品确认；
- 迁移必须兼容旧 SQLite。

#### 3.4 L0 兜底边界

**审查意见**：不再承诺所有可执行代码；明确依赖现有执行器支持且产生有效 ExecutionTrace；增加降级原因/错误状态。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md`
  - 8.5 重写：L0 前置条件（Python function/class、入口存在、frames、trace_complete、source hash、至少一个 line 事件、变量可表示）。
  - 8.5 增加 L0 失败表（语法/入口/trace incomplete/无 line/source hash/stdin/输出不一致）。
  - 17.2 新增 L0 验收条件。
- `M7_ARCHITECTURE_DECISIONS.md`
  - ADR-009 把“所有可执行代码”改为“M1 支持且产生有效 trace 的代码”；不满足 → ERROR。
- `M7_IMPLEMENTATION_PLAN.md`
  - 7 节 GenericCodeTraceAdapter 明确前置条件；
  - 测试加入无 line/无 trace → ERROR/NONE。

**真实代码依据**：`PythonExecutionAdapter` 拒绝 stdin；`harness` 可能无 frames；`collector.finish` 在 pending line 时 `trace_complete=False`。

**尚未解决的风险**：

- “变量可表示”与“允许只展示代码行”的边界需要 UI 明确；
- 输出不一致时是否仍显示 L0 需要教师确认；
- 代码级演示的视觉质量需浏览器验证。

#### 3.5 M7-4A 最小原型

**审查意见**：先人工编写最小 SemanticPlan JSON，先验证 Valid Parentheses，通过后再 PatternSynthesizer 和 Longest Substring，LLM 更后。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_IMPLEMENTATION_PLAN.md`
  - 阶段表加入 M7-4A/B/C/D；
  - 7 节新增 M7-4A 详细范围、10 条验证、硬门槛；
  - M7-4B/C/D 明确顺序；
  - 测试新增 `test_m7_4a_prototype.py`；
  - 4A 边界用例当时扩展为 10 组；最终修订统一为 11 组，并拆分 4A-1/4A-2，见 `M7 最终文档一致性审查报告（本文第 3 部分）`；
  - 4A 不通过 → 停止。
- `M7_ARCHITECTURE_DECISIONS.md`
  - 新增 ADR-013：4A 是语义层硬门槛。
- `M7_ARCHITECTURE.md`
  - 8.6/17 引用 4A 的门槛。

**真实代码依据**：现有 `M1Executor` 可插入自定义 semantic/trace_adapter；`StackView`/`StringView` 已存在；`PythonTraceCollector` 的 line before/after 正好可用于 stack append/pop。

**尚未解决的风险**：

- 4A 可能证明 `locals_after` 对某些 stack 操作不足；
- 若不足，必须先修订协议/计划，再继续；不能带病进入 4B。

#### 3.6 SetView 能力缺口

**审查意见**：确认 M6 是否真有 SetView；不要把 SetState 协议当成前端组件；若不存在，明确复用 HashMapView 或新增 SetView；同步 M7-3/4。

**是否采纳**：**采纳，但审查前提与真实代码不一致**。

**真实结论**：

- `frontend/src/components/SetView.vue` **确实存在**；
- `registry.ts` 的 `set` 已注册；
- `ComponentKind.SET` 与能力目录已注册；
- M6 组件测试覆盖；
- 因此不需要新增 SetView，也不需要用 HashMapView 冒充。

**修改内容**：

- `M7_ARCHITECTURE.md`
  - 2.3/2.6 记录 SetView 复核；
  - 7.5 组合约束；
  - 7.6 SetView 实际能力；
  - 17 验收加入 set 投影/SetView。
- `M7_IMPLEMENTATION_PLAN.md`
  - M7-3 任务加入 SetView 数据来源与 gap 规则；
  - M7-4C 明确 SetView；
  - 测试加入 SetView 由 set_state 提供。
- `M7_ARCHITECTURE_DECISIONS.md`
  - 新增 ADR-012。

**尚未解决的风险**：

- `SetView` 只展示 items/lookup/highlight；插入/删除动画没有独立事件类型；
- 需要 `SemanticKind` 扩展（SET_ADD/SET_REMOVE）或映射到 INSERT/DELETE；
- set 快照排序，不能做“按插入顺序”的动画。

#### 3.7 AST 事实、算法推断、执行语义证据是否分层

**是否采纳**：**采纳并强化**。

**修改内容**：

- `M7_ARCHITECTURE.md` 6.1/6.4/6.5：
  - AST/CodeFeatures 是事实；
  - LLM 是解释/建议；
  - ExecutionEvent 是执行事实；
  - SemanticOperation 必须有 evidence；
  - 四层不允许混用。
- 2.7 明确 `BranchArc` 是推断。
- 8.3.1 明确语义质量不等于输出正确性。

**尚未解决的风险**：

- LLM 可能把 AST 事实和推断混在一段自然语言里；需要结构化 evidence 字段；
- 教师 UI 必须区分“AST 事实/LLM 推断/执行证据”。

#### 3.8 InputBinder 支持范围

**是否采纳**：**采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md` 9.3 新增支持范围表：
  - 参数名/位置/尾部默认值；
  - keyword-only/**kwargs/**args/stdin 不支持；
  - 类方法 self 不进入 args；
  - 缺参数/多 key → ERROR。
- `M7_IMPLEMENTATION_PLAN.md` 7 节/测试同步。

**真实代码依据**：`M1Executor.run_function` 只有 `args`，`harness` 只 `target(*args)`；`PythonExecutionAdapter` 拒绝 stdin。

**尚未解决的风险**：

- 如果试点需要 keyword-only，必须新增可选 `kwargs` 执行入口，不能在 M7-4A 假设支持；
- 默认参数非尾部时无法用位置参数安全表达。

#### 3.9 ComponentMatcher 组合约束

**是否采纳**：**采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md` 7.5 新增组合约束：
  - matrix/dp_table、tree 系、graph 系、queue/deque 互斥；
  - 同一 projection 不重复；
  - code/variables/operation 数量；
  - search_range/sliding_window range 同源；
  - 组件数量阈值、slot 唯一、布局重叠。
- `M7_IMPLEMENTATION_PLAN.md` M7-3 新增 `combination.py` 与测试。

**尚未解决的风险**：

- 互斥/同源规则需要真实组件测试；
- 教师手动覆盖时仍必须通过组合校验。

#### 3.10 AlgorithmAnalysis 和 SemanticPlan 分别审核

**是否采纳**：**采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md` 5.7/10.1.1：
  - `ReviewDecision`；
  - analysis / visual_plan / semantic_plan 分别确认；
  - overall 只在必要部分确认后成立；
  - L0 可 semantic_plan=not_applicable；
  - 任一编辑 → 对应 pending + revision+1。
- `M7_IMPLEMENTATION_PLAN.md` M7-2/M7-5 同步。

**尚未解决的风险**：

- UI 复杂度增加；
- 教师是否愿意审核 SemanticPlan 规则需要可用性验证；
- 需要“高级模式”折叠。

#### 3.11 Feature flag 是否影响旧流程

**是否采纳**：**采纳**。

**修改内容**：

- `M7_ARCHITECTURE.md` 13.4：
  - `ALGOVIZ_M7_ANALYSIS=off` 默认；
  - off 时新 API/UI 不启用，旧流程完全不变；
  - on 时 AI 仍可单独关闭；
  - 新表可提前创建，不影响旧数据。
- `M7_IMPLEMENTATION_PLAN.md` M7-6 浏览器加入 flag off 回归。

**尚未解决的风险**：

- 具体配置名/默认值需实现时确认；
- 不能把新开关写入 `.env` 示例并强制开启。

#### 3.12 两个试点的边界用例

**是否采纳**：**采纳并扩展**。

**修改内容**：

- `M7_IMPLEMENTATION_PLAN.md` 15.1/15.2 增加：
  - Valid Parentheses：`""`、`"("`、`")"`、`"((("`、`"([{}])"`、`"abc"`；
  - Longest Substring：`""`、`"a"`、`"au"`、`"abba"`、`"dvdf"`、`"tmmzuxt"`、`" "`。
- 4A 只做 Valid Parentheses，4C 才做 Longest Substring。

**尚未解决的风险**：

- 边界用例的 expected output 必须由用户/教师确认；
- 空格/Unicode 输入需要 SafeSerializer/前端显示验证。

### 4. 修改了哪些文档/章节

#### 4.1 `M7_ARCHITECTURE.md`

- 2.6：SetView 复核、VisualKind MAP/CUSTOM 缺口。
- 2.7：新增“执行证据契约与限制”。
- 5.6：SemanticQuality/SemanticGap/SemanticRunReport；SemanticRule 扩展；SemanticKind 扩展；SemanticPlan 加 required_core_rules。
- 5.7：AnalysisSnapshot；AnalysisBundle 快照/plan hash；分项审核。
- 7.5/7.6：组件组合约束、SetView 实际能力。
- 8.3/8.3.1/8.4/8.5：证据缺失、部分失败、L0 边界。
- 9.1/9.3/9.4/9.5：完整快照、InputBinder 范围、语义报告、降级矩阵。
- 10.1/10.1.1/10.4：stale 条件、分项审核、不可变确认。
- 11.3：Run 追溯字段。
- 12.1/12.2：analysis 表字段、runs 迁移。
- 13.4：feature flag。
- 17.2/17.3/17.4：L0/L1/L2 验收。

#### 4.2 `M7_IMPLEMENTATION_PLAN.md`

- 阶段总览：拆出 M7-4A/B/C/D。
- 新增 0 节“审查修订摘要”。
- M7-2：完整快照、stale、分项审核。
- M7-3：组合约束、SetView、combination.py。
- M7-4：4A 详细门槛；4B/4C/4D 顺序；证据契约；SemanticRunReport。
- M7-5：Run 追溯字段、每 case semantic report。
- M7-6：stale/分项/quality/feature flag/SetView 浏览器测试。
- 测试/文件/依赖/试点边界用例更新。

#### 4.3 `M7_ARCHITECTURE_DECISIONS.md`

- ADR-003：证据链限制、部分失败、4A 门槛。
- ADR-006：完整快照、不可变确认、Run 追溯。
- ADR-009：L0 边界修正。
- ADR-012：SetView 真实组件。
- ADR-013：4A 硬门槛。
- 决策汇总更新。

### 5. 是否新增了不必要的抽象层

本轮修订增加了三个必要的小结构，没有新增平行执行系统：

| 新增 | 为什么必要 | 是否替代现有模块 |
|---|---|---|
| `SemanticRunReport` | 每个 CaseRun 必须独立表达 FULL/PARTIAL/GENERIC/NONE 与缺口 | 否，只作为 `CaseRun` 的可选附加数据 |
| `AnalysisSnapshot` | 统一 stale 条件、绑定源码/题目/用例/入口/绑定、支持不可变确认 | 否，是 `AnalysisBundle` 内的值对象，不执行代码 |
| `ComponentCombinationValidator` | 防止 Matcher 选出一组互斥/重复/超出布局的组件 | 否，是 M7-3 的校验函数，不替代 VisualPlan |

以下抽象被明确**拒绝**：

- 新的一套执行器；
- LLM 生成 SemanticAdapter 代码；
- 新的 Vue 渲染器；
- 新的一套 run/playback 接口；
- 为了“通用”而重写 M1～M6。

### 6. 尚未解决的风险

1. **证据是否足够**：M7-4A 才能最终证明 `locals_before/after` 对 Valid Parentheses 的 stack push/pop 足够；如果不足，需要修订协议/计划。
2. **core/auxiliary 划分**：每个算法模式如何定义 core 规则，尚未实现验证。
3. **Set 操作动画**：`SemanticKind` 扩展方案（SET_ADD/SET_REMOVE）尚未实现；SetView 目前只有 items/lookup 高亮。
4. **InputBinder 限制**：keyword-only/**kwargs 不支持；如果试点需要，必须扩展 M1 执行入口。
5. **canonical hash 规则**：题目/用例的规范化需要实现时固定，避免误 stale。
6. **LLM 分析准确率/隐私**：仍然存在；需要教师审核、可关闭、脱敏。
7. **L0 视觉质量**：代码+变量+CustomView 的演示效果需真实浏览器验证。
8. **组合约束/布局**：互斥与信息密度规则需要真实组件测试。
9. **L3 树/图/DP**：仍不是 M7 承诺；是否进入 M7 需教师确认。
10. **旧接口兼容**：新表/列迁移、feature flag off 必须有回归测试。

### 7. 结论

#### 7.1 是否具备开始 M7-1 的条件？

**有条件具备。**  
M7-1 的范围是协议、CodeFeatureAnalyzer、AnalysisStore、静态草案；这些不依赖 LLM/语义计划，当前架构和证据审计已足够支撑。  
条件：

- 教师确认修订后的架构与 ADR；
- 保持 feature flag 默认关闭；
- 不修改 M1～M6 执行链路；
- 先写模型/存储/静态分析测试，再进入 M7-2。

#### 7.2 M7-4A 最小原型的前置条件是否明确？

**明确。**

- 只做 Valid Parentheses；
- 只用手写 `SemanticPlan` JSON；
- 只用真实执行；
- 只用 `StringView + StackView + Variables + CodeView + OperationBanner`；
- 验证 `call` 无 after、`line` after 确认、stack push/pop、return、损坏/缺失时 generic/ERROR；
- 现有播放器可播放；
- 4A 不通过，禁止进入 4B/4C/4D。

#### 7.3 是否存在尚未解决的阻塞问题？

**没有立即阻塞 M7-1 的问题。**  
但存在一个明确的**语义层 go/no-go 门槛**：

> M7-4A 是否能用现有 `locals_before/after` 正确还原 Valid Parentheses 的栈状态。

如果 4A 失败，M7-4B/4C/4D 必须停止，先修订证据/协议；不能在假设上继续写 PatternSynthesizer 或 LLMPlanProposer。

#### 7.4 下一步

建议教师审核：

1. 是否批准开始 M7-1；
2. 是否接受 M7-4A 作为硬门槛；
3. 是否接受 L0/L1/L2 范围与 L3 推迟；
4. 是否接受分项审核/不可变快照/Feature flag；
5. 是否确认 SetView 现状（已存在）与 set 操作扩展方向。

本轮到此停止，不进入 M7-1 编码。

> 最终一致性审查后的结论调整为 **B：可以开始 M7-1，但存在必须在 M7-1 内解决的前置问题**。详见 `M7 最终文档一致性审查报告（本文第 3 部分）`。


---

## M7 最终文档一致性审查报告

> 原文件：`docs/archive/M7_DESIGN_REVIEWS.md（原 docs/reports/M7_FINAL_DOCUMENT_REVIEW.md）`（已合并归档）

> 审查对象：`M7_ARCHITECTURE.md`、`M7_IMPLEMENTATION_PLAN.md`、`M7_ARCHITECTURE_DECISIONS.md`、`M7 预实施审查修订报告（本文第 2 部分）`。  
> 本轮只修订文档，**未开始 M7-1 或其他 M7 编码**。  
> 未修改 `.env`、API Key、数据库、历史执行输出、用户测试用例或 M1～M6 代码。

### 1. 审查方式

1. 先读四份文档，不把文档中的“已实现”当作事实。
2. 再核对真实代码：
   - `algoviz/protocol/events.py`
   - `algoviz/protocol/execution.py`
   - `algoviz/protocol/visual.py`
   - `algoviz/execution/collector.py`
   - `algoviz/execution/safe_serializer.py`
   - `algoviz/execution/orchestrator.py`
   - `algoviz/execution/harness.py`
   - `algoviz/execution/python_adapter.py`
   - `algoviz/execution/profile_case_runner.py`
   - `algoviz/components/capabilities.py`
   - `frontend/src/components/SetView.vue`
   - `frontend/src/components/CustomView.vue`
   - `frontend/src/components/VisualHost.vue`
   - `frontend/src/components/registry.ts`
   - `frontend/src/components/state.ts`
3. 以代码为准修正文档；发现文档与代码冲突时，在本书面记录。
4. 重新跑基线测试。
5. 做一次“阶段/依赖/服务/文件/用例/协议”交叉检查。

基线：

```text
pytest -q
139 passed
0 failed / 0 errors / 0 skipped
```

### 2. 发现的问题

#### 2.1 阶段依赖错误

原文档中存在：

```text
M7-4A → 4B → 4C → 4D → M7-5
```

问题：

- 4A-1（语义证据）本可在 M7-1 后独立验证，却被 M7-3 阻塞；
- 4A-2（播放器集成）与 4A-1 混为一个阶段，失败时无法判断是语义不足还是播放器问题；
- M7-5 被 4D 阻塞，但 4D 只是 LLM 提议增强，不是核心；
- 4C 与 M7-5 本可部分并行，却被排成严格串行。

#### 2.2 分项审核生命周期不完整

原 M7-2 只有 `AlgorithmAnalysis`，但文档仍写“analysis/visual_plan/semantic_plan 分别确认”，没有说明：

- M7-2 时 VisualPlan/SemanticPlan 尚不存在；
- M7-3 才能审核 VisualPlan；
- M7-4 才能审核 SemanticPlan；
- M7-5 如何判断“当前执行路径所需分项”。

#### 2.3 服务命名和职责冲突

原文档同时出现：

```text
algoviz/analysis/service.py
algoviz/workbench/analysis_service.py
AnalysisService
AnalysisRunService
```

其中 `workbench/analysis_service.py` 既被写成“分析编排”，又被写成 `AnalysisRunService`，职责重叠。  
`AnalysisService` 同时做分析、持久化、审核、确认，违反单一职责。

#### 2.4 Valid Parentheses 示例与用例矛盾

原示例：

```python
def is_valid(s):
    ...
    else:
        if not stack or stack[-1] != pairs[ch]:
            return False
        stack.pop()
```

测试包含 `"abc" -> False`，但输入 `a` 会执行 `pairs['a']`，抛 `KeyError`。  
这不是“用例错”，而是示例代码没有处理非括号字符。

#### 2.5 协议层命名重复

文档同时使用：

- `SemanticKind`
- `StepType`
- `STACK_PUSH`
- `STACK_POP`
- `COMPARE`
- `RETURN`
- `INSERT`
- `DELETE`
- `SET_ADD`
- `SET_REMOVE`

但没有明确：

- `SemanticKind` 和 `StepType` 谁负责什么；
- `SET_ADD` 与 `INSERT` 是否重复；
- `COMPARE/RETURN` 是否有 StepType；
- 哪些操作不改变结构状态；
- 哪些必须 before/after。

#### 2.6 L0 的 CUSTOM 状态不存在

原文档写：

```text
L0 使用 VisualKind.CUSTOM + CustomState
```

真实代码核对：

```text
VisualKind.CUSTOM                 不存在
CustomState                       不存在
VisualState.custom                不存在
ComponentKind.CUSTOM              存在
frontend CustomView.vue           存在
VisualHost.vue                    能渲染 custom 组件
CustomView.vue                    只读 note
```

因此原文档把“组件层 CUSTOM”误当成“状态协议层 CUSTOM”。  
`VisualState._check_block` 要求 kind 必须有对应块，L0 无法只靠现有协议构造主状态。

#### 2.7 队列范围过大

原 4B 标题是 stack/array/hash，但任务列表又加入 queue；M6 有 `QueueView` 不代表 M7 必须支持队列语义。  
这会导致：

- 4B 范围膨胀；
- queue 的 `ENQUEUE/DEQUEUE` 没有对应 `SemanticKind`；
- 验收标准模糊。

#### 2.8 SetView 回退策略自相矛盾

一处写“SetView 不存在时 fallback 到 HashMapView”，另一处写“不允许 HashMapView 冒充 SetView”。  
真实代码 SetView 存在，但回退策略必须统一为：

- 运行时缺失 → `UnknownView` 或 L0；
- 不静默换 HashMapView。

#### 2.9 组合约束过度硬编码

原 `ComponentCombinationValidator` 直接按 `matrix/dp_table/tree/...` 字符串判断。  
每加一个组件就要改 Matcher，长期不可维护，也无法解释。

#### 2.10 Canonical hash / InputBinder 未固化

原文档只说“canonical hash”，没有规定：

- JSON key 顺序；
- 分隔符；
- 换行；
- NFC；
- `None` 与空字符串；
- 用例顺序；
- case_id；
- 源码是否格式化。

InputBinder 也缺少：

- 位置-only；
- 尾部默认值；
- 缺参/多参；
- LeetCode class/self；
- keyword-only/*args/**kwargs/stdin 的明确失败。

#### 2.11 质量判定仍可能产生“部分算法动画”

原文档写“core 缺失 → GENERIC”，但没有明确：

- 已匹配的 core ops 是否还能播放；
- 是否会把部分 core 步骤拼成一个看起来完整的动画。

这是本轮必须堵住的欺骗性 UI 风险。

### 3. 修订内容

#### 3.1 阶段与依赖

- 拆出：
  - `M7-4A-1`：只依赖 M7-1，验证手写 plan + 真实事件；
  - `M7-4A-2`：依赖 M7-3，验证审核后的 VisualPlan + 现有播放器。
- 4A 总门槛 = 4A-1 + 4A-2 都通过。
- 4A-1 可与 M7-2/M7-3 并行。
- 4B 依赖 4A-1 + 4A-2。
- 4C 依赖 4B。
- M7-5 依赖 4A-2 + 4B，不依赖 4D。
- 4C 与 M7-5 可部分并行，M7-6 最终验收前完成。
- 4D 是增强，默认关闭，不参与完成定义。
- M7-7 移到 M8，不进入依赖图。

#### 3.2 分项审核生命周期

- M7-2 只开放 analysis；
- M7-3 开放 analysis + visual_plan；
- M7-4 开放 analysis + visual_plan + semantic_plan；
  - 第一份 SemanticPlan 在 4A-1 通过后开放审核；
  - 4B/4C 的新计划仍走同一分项审核；
  - 不要求等 4C 全部结束才开放；
- M7-5 只按当前路径的 `required_sections` 运行；
- L0：analysis + visual_plan，semantic_plan=not_applicable；
- L1/L2：三者都必须 confirmed；
- 输入变化 → stale；
- 方案变化 → revision+1 / outdated；
- 确认后的快照和计划不可静默覆盖。

#### 3.3 服务职责

唯一划分：

```text
analysis/analyzer.py            AlgorithmAnalyzer
analysis/service.py             AnalysisService（创建/编辑/分析草稿）
analysis/review.py              AnalysisReviewService（分项审核/确认）
analysis/store.py               AnalysisStore（持久化）
protocol/analysis.py            M7 协议模型
workbench/analysis_api.py       路由
workbench/analysis_run_service.py AnalysisRunService（执行）
```

**删除** `algoviz/workbench/analysis_service.py` 的规划，避免两个 AnalysisService。

#### 3.4 Valid Parentheses

示例改为：

```python
def is_valid(s):
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            return False
    return not stack
```

- `"abc"` 在第一个字符返回 `False`，与 expected 一致；
- 非括号字符被判非法，是教学扩展；
- 11 组用例统一放入 `tests/fixtures/m7/valid_parentheses_cases.json`；
- M7-4A、4A 验收、第 16 节、M7-6 E2E、`tests/test_m7_pilots.py` 共用该 fixture。

#### 3.5 协议分层

新增固定映射：

```text
ExecutionEvent
  → SemanticOperation
  → SemanticKind
  → StepType
  → AnimationStep
  → VisualState
  → VisualComponent
```

关键规则：

- `STACK_PUSH -> PUSH`；
- `STACK_POP -> POP`；
- `SET_ADD -> INSERT`；
- `SET_REMOVE -> DELETE`；
- `COMPARE -> COMPARE`；
- `RETURN -> RETURN`；
- `SET_ADD/SET_REMOVE` 与 `INSERT/DELETE` 分层，不是重复语义；
- 不改变旧 `TwoSumTraceAdapter` 的映射；
- `SemanticKind` 不是 StepType，组件不推断语义。

#### 3.6 L0

- 明确 `VisualKind.CUSTOM`/`CustomState` 当前不存在；
- M7-1 增加可选 `VisualKind.CUSTOM + CustomState`，复用现有 `CustomView`；
- 不新增 `VisualKind.MAP`；
- L0 最小展示：真实行、真实变量、通用步骤、证据；
- 明确不支持入口、trace incomplete、无 line、hash 不符、变量截断/无法构造状态；
- `MissingDataView` 不等于 L0；
- L0 失败返回 ERROR/NONE，不生成空 AnimationTrace。

#### 3.7 4B/4C 范围

- 4B：stack、array、hash；
- 4C：two pointers、sliding window、set；
- queue 不列为 M7 必须交付；
- 不因为 M6 有 QueueView 就默认 queue 语义；
- `QUEUE_ENQUEUE/DEQUEUE` 不新增到 M7 SemanticKind。

#### 3.8 SetView

- 保留真实 SetView；
- `SetState` 来源是真实 set 的 SafeSerializer 排序 list；
- `SequenceProjection(target="set")` 只投影；
- `SET_ADD/SET_REMOVE` 用 before/after 差集；
- 不依赖排序推断插入顺序；
- `SetState.items` 是字符串，混合类型碰撞 → gap；
- 不回退 HashMapView。

#### 3.9 组合约束

- 能力目录增加可选：
  `exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`；
- Validator 读元数据，不按组件名硬编码；
- 覆盖 matrix/dp、tree 三兄弟、graph 三兄弟、queue/deque、search_range/sliding_window 同源、projection 重复、slot 重叠；
- core 组件缺失 → L0/GENERIC 或 ERROR；auxiliary 缺失 → PARTIAL。

#### 3.10 Canonical hash / InputBinder

- 源码原始 UTF-8 字节，不格式化；
- JSON key 排序、固定分隔、换行归一、NFC、`None`/空字符串、用例顺序、case_id；
- 域前缀；
- InputBinder 只支持参数名/位置-only/尾部默认值/LeetCode class/self；
- keyword-only/*args/**kwargs/stdin/缺参/多 key 明确失败；
- `by_position` 必须教师确认；
- 不猜测。

#### 3.11 质量判定

- FULL：core + auxiliary 全命中；
- PARTIAL：core 全命中，auxiliary 缺失；
- GENERIC：任一 core 缺失；**语义步骤 withholds，只播放 L0**；
- NONE：无 trace/无可播放步骤；
- `CaseRunStatus` 与 `SemanticQuality` 独立；
- 不允许把 GENERIC/PARTIAL 显示成“完整算法演示”。

#### 3.12 最终交叉检查（12 项）

1. **架构/ADR/计划无互相矛盾**：4A 拆分、4D 增强、M7-7 推迟已同步到三份文档。
2. **阶段依赖图与阶段总览一致**：4A-1 只依赖 M7-1；4A-2 依赖 M7-3；M7-5 不依赖 4D；4C 与 M7-5 可部分并行。
3. **文件总表与阶段任务一致**：`analysis/service.py`、`analysis/review.py`、`workbench/analysis_run_service.py` 唯一；`workbench/analysis_service.py` 明确不创建。
4. **每个新增模型有用途**：`AnalysisSnapshot/SectionReview/SemanticRunReport/CustomState` 均在对应章节有使用场景，不是孤立模型。
5. **每个服务职责单一**：分析、审核、存储、运行分离；API 只做 HTTP 映射。
6. **API 确认流程与分项审核生命周期一致**：M7-2 只 analysis；M7-3 加 visual；M7-4 加 semantic；M7-5 按 required_sections 运行。
7. **测试用例/算法示例/验收条件一致**：Valid Parentheses 代码、11 组 fixture、4A 门槛、M7-6 E2E、`test_m7_pilots.py` 使用同一来源。
8. **SemanticKind/StepType/AnimationStep 映射明确**：固定表 + 证据 + state_effect + requires_after；`SET_ADD/REMOVE` 不重复。
9. **L0/PARTIAL/GENERIC/NONE 边界明确**：core 缺失只播放 L0；auxiliary 缺失才 PARTIAL；无 trace 为 NONE；MissingDataView 不是 L0。
10. **4A 是真正门槛**：4A-1 语义证据 + 4A-2 播放集成都通过才算通过；失败停止 4B/4C/4D。
11. **M1～M6 兼容/feature flag 不变**：默认关闭；旧 API/UI/执行链路不动；`VisualKind.CUSTOM` 是可选字段。
12. **没有把未验证能力写成已实现**：`VisualKind.CUSTOM`/`CustomState` 明确标为 M7-1 新增；SetView/CustomView 有代码依据；其余标为计划/待验证。

### 4. 修改的文件

- `docs/architecture/M7_ARCHITECTURE.md`
- `docs/architecture/M7_IMPLEMENTATION_PLAN.md`
- `docs/architecture/M7_ARCHITECTURE_DECISIONS.md`
- `docs/archive/M7_DESIGN_REVIEWS.md（原 docs/reports/M7_PRE_IMPLEMENTATION_REVIEW.md）`（补充“最终修订”指针）
- `docs/archive/M7_DESIGN_REVIEWS.md（原 docs/reports/M7_FINAL_DOCUMENT_REVIEW.md）`（本文件）

本轮没有修改任何应用代码。

### 5. 仍然存在的风险

1. **4A 证据是否足够**：现有 `locals_before/after` 对 Valid Parentheses 的 stack push/pop 是否足够，只有 4A-1 能证明。
2. **core/auxiliary 划分**：每个模式如何定义 core，仍需 4A/4B 的真实 fixture 验证。
3. **Set 差异展示**：`SetState.items` 是字符串，混合类型可能碰撞；`SetView` 目前没有 added/removed 专用字段，4C 可能需要可选扩展。
4. **InputBinder 限制**：keyword-only/*args/**kwargs 不支持；如果试点需要，必须扩展 M1 执行入口，不能在本轮假设。
5. **canonical hash 误 stale**：换行/NFC/浮点表示需要固定向量测试；源码不能格式化。
6. **LLM 分析准确率/隐私**：仍存在；需要教师审核、可关闭、脱敏。
7. **L0 视觉质量**：CustomView 目前只显示 note，代码/变量/操作由其他组件承担；真实浏览器效果待验证。
8. **组合元数据迁移**：给 `ComponentCapability` 加可选字段需要兼容旧测试/API 输出。
9. **分项审核 UI 复杂度**：教师是否愿意逐项确认，需要可用性验证。
10. **4D 未验证**：LLMPlanProposer 的表达力和安全性未证明；默认关闭、不参与验收。

### 6. 尚未验证的假设

- `VisualKind.CUSTOM + CustomState` 能在不破坏旧 trace 的前提下加入；
- `CustomView.vue` 能消费 `custom.note` 而不需要重写；
- M7-3 的 VisualPlan 能在现有 `VisualHost` 中正常预览；
- `ComponentCapability` 新字段不会破坏 `/api/v1/components` 旧消费者；
- `AnalysisStore` 与 `WorkbenchStore` 共享同一个 SQLite 时不会产生锁/迁移冲突；
- 4A-1 的 `line` after 规则能覆盖 `stack.append/pop`；
- 4A-2 的播放器不需要修改就能播放 `custom` 主状态；
- `SetView` 的字符串化不会让 Longest Substring 之外的类型失真；
- 11 组 Valid Parentheses 在真实执行中全部符合预期。

这些假设必须在 M7-1/4A 中用代码和真实执行验证，不能写成“已完成”。

### 7. 结论

#### 7.1 选择

**B：可以开始 M7-1，但存在必须在 M7-1 内解决的前置问题。**

不是 A，因为 M7-1 必须先解决：

- `VisualKind.CUSTOM + CustomState` 协议（L0 需要）；
- canonical hash 固定规则；
- InputBinder 明确失败语义；
- `SemanticKind` 扩展和协议映射冻结；
- `AnalysisStore`/`runs` 迁移；
- feature flag 骨架。

这些不是架构阻塞，而是 M7-1 范围内的必做项。  
也不是 C，因为阶段、审核、服务、映射、用例的架构矛盾已经消除；没有需要“停下来重新设计”的开放问题。

#### 7.2 M7-1 第一批具体任务

1. 冻结 `protocol/analysis.py` 模型；
2. 加 `VisualKind.CUSTOM + CustomState`；
3. 加 `SemanticKind.STACK_PUSH/POP/SET_ADD/SET_REMOVE/RANGE_UPDATE`；
4. 实现 `CanonicalHasher` + 固定向量测试；
5. 实现 `InputBinder` + 不支持场景测试；
6. 实现 `CodeFeatureAnalyzer`；
7. 实现静态 `AlgorithmAnalyzer`；
8. 实现 `AnalysisStore` + 旧库迁移；
9. 加 feature flag 骨架；
10. 跑 139 回归。

#### 7.3 M7-1 不应提前实现

- LLM 分析；
- 组件匹配/VisualPlan；
- SemanticPlan 解释器/播放集成；
- 分项审核 UI；
- 运行集成；
- 浏览器 E2E；
- 4B/4C/4D。

#### 7.4 M7-4A 硬性通过条件

**4A-1**：

- 仅 Valid Parentheses；
- 仅手写 `SemanticPlan` JSON；
- 真实执行；
- 11 组统一用例；
- `STACK_PUSH/STACK_POP/COMPARE/RETURN` 有 evidence；
- 每步 `state_before/state_after` 与事件一致；
- core 缺失 → GENERIC + withholds；
- 0 core gap。

**4A-2**：

- 使用 M7-3 审核后的 VisualPlan；
- 真实 Edge 中的现有 Vue 播放器/VisualHost；
- `StringView + StackView + Variables + CodeView + OperationBanner`；
- `MissingDataView` 不伪造；
- 可播放；刷新后可重新加载同一份 fixture trace/VisualPlan（不要求 M7-5 Run 接口）。

**两者都通过，才算 4A 通过。**

#### 7.5 4A 失败时必须停止

- 停止 4B/4C/4D；
- 停止 M7-5 语义路径；
- 不写 PatternPlanSynthesizer/LLMPlanProposer；
- 不用单元测试绕过 4A-2；
- 回到证据契约/投影/协议修订，重新评审。

本轮到此停止，不进入 M7-1 编码。
