# M7 架构阶段报告：实际审计、接口与实施建议

> 本报告是 M7 首轮架构阶段报告。独立审查后的修订见 [M7_PRE_IMPLEMENTATION_REVIEW.md](M7_PRE_IMPLEMENTATION_REVIEW.md)；最终一致性修订见 [M7_FINAL_DOCUMENT_REVIEW.md](M7_FINAL_DOCUMENT_REVIEW.md)。如多处冲突，以最终审查报告和当前三份 M7 文档为准。

> 本轮只做 M7 架构设计，不开始大规模编码。  
> 已完成的文档：
> - [M7_ARCHITECTURE.md](../architecture/M7_ARCHITECTURE.md)
> - [M7_IMPLEMENTATION_PLAN.md](../architecture/M7_IMPLEMENTATION_PLAN.md)
> - [M7_ARCHITECTURE_DECISIONS.md](../architecture/M7_ARCHITECTURE_DECISIONS.md)

## 1. 本轮实际检查了哪些文件

### 1.1 执行与语义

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

### 1.2 协议与教学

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

### 1.3 工作台与 AI

- `algoviz/workbench/models.py`
- `algoviz/workbench/store.py`
- `algoviz/workbench/service.py`
- `algoviz/workbench/api.py`
- `algoviz/api/app.py`
- `algoviz/ai/client.py`
- `algoviz/ai/parser.py`
- `algoviz/ai/prompts.py`
- `algoviz/config.py`

### 1.4 M6 组件能力

- `algoviz/components/capabilities.py`
- `algoviz/components/api.py`
- `frontend/src/components/registry.ts`
- `frontend/src/components/VisualHost.vue`
- `frontend/src/types.ts`
- `frontend/src/api.ts`
- `frontend/src/App.vue`

### 1.5 文档与测试

- `docs/architecture/M6_ARCHITECTURE_REVIEW.md`
- `docs/reports/M6_IMPLEMENTATION_REPORT.md`
- `docs/reports/M5_IMPLEMENTATION_REPORT.md`
- `tests/test_m6_*.py`
- 当前 `pytest` 全量测试

### 1.6 基线验证

实际运行：

```text
pytest -q
139 passed
0 failed / 0 errors / 0 skipped
```

本轮没有修改任何应用代码、`.env`、数据库、历史输出或用户数据。  
`docs/` 中只新增 M7 设计文档和本报告。

## 2. 当前架构可以直接复用的部分

### 2.1 执行链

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

### 2.2 Profile 接口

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

### 2.3 课堂装配

`build_classroom_deck()` 已经接收 `AlgorithmProfile`：

- `profile.build_visual_plan()`
- `profile.project_variables(step.state_after, step)`
- `profile.build_hints(trace)`

M7 只需提供动态 profile，就能复用现有 deck / step_views / hints / 前端播放。

### 2.4 组件能力

`ComponentCapabilityRegistry` 已经提供：

- `all()`
- `get(kind)`
- `has(kind)`
- `query(structure=..., operation=..., category=...)`
- `to_payload()`

M7 Matcher 可以用这些接口做候选集和评分；不需要读取 Vue 源码。

### 2.5 工作台与播放

- `WorkbenchStore` 已有 project/problem/case/run/case_run；
- `WorkbenchRunService` 已有后台执行、持久化、课堂数据；
- `PlaybackController` / Vue `usePlayback` 已支持教师手动与自动播放；
- `VisualHost` 已支持动态组件、UnknownView、MissingDataView。

## 3. 需要新增的接口

### 3.1 协议

```text
algoviz/protocol/analysis.py
  AnalysisStatus / StructureKind / VariableRole / AdapterDecision
  AlgorithmAnalysis / CodeFeatures / Evidence
  ComponentMatch / AnalysisValidation / AnalysisReview
  SemanticRule / SemanticPlan / ProjectionPlan
  AnalysisBundle
```

### 3.2 分析服务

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

### 3.3 工作台 API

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

### 3.4 现有代码的必要小改动

- `WorkbenchRunService`：增加可选 `profile_resolver`，默认仍 `get_profile`。
- `WorkbenchStore`：
  - 新增 `analyses` / `analysis_events`；
  - `runs` 增加 `analysis_id` 列（迁移）。
- `RunRecord`：增加可选 `analysis_id`。
- `TraceMetadata`：可选 `analysis_id` / `semantic_plan_id` / `semantic_quality`。
- `VisualState`：建议增加可选 `custom` 块 + `VisualKind.CUSTOM`，用于 L0 兜底；否则只能用现有组合并明确“不伪造结构”。

这些改动都应是**可选、向后兼容**的；不删除旧字段/旧 API。

## 4. 当前架构的不足与不确定性

### 4.1 已确认的不足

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

### 4.2 设计上的不确定性

- **LLM 分析准确率**：没有真实基准；需要 fake client + 教师审核 + 失败降级。
- **SemanticPlan DSL 的表达力**：能否覆盖除试点外的常见算法，需要 M7-4 实测；不排除只支持 L1/L2。
- **树/图/DP 的投影**：M6 组件存在，但任意代码到 TreeState/GraphState/MatrixState 的投影很难，建议 L3 实验或 M8。
- **输入绑定**：不同教师的测试用例 JSON key 与函数参数不一致；自动绑定可能失败，必须允许教师确认。
- **可视化组合**：多结构同时变化的布局/信息密度需要教师反馈；不能只靠自动布局。
- **代码外发隐私**：教师是否接受代码发送到 DeepSeek，需要产品确认；默认应可关闭。
- **提示注入**：只能降低风险，不能完全消除；schema/白名单/不执行代码是必要边界。
- **复杂度**：LLM 给出的复杂度不能作为证明；只能作为教学提示，并标注依据/置信度。

## 5. 推荐实施顺序

### 推荐顺序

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

### 为什么这个顺序

1. 先协议和存储，避免 LLM prompt 反复改 schema。
2. 先静态分析，保证 AI 关闭时也有可用草案。
3. 先 Matcher，可以在不执行的情况下验证组件选择。
4. 先 SemanticPlan，能最早暴露“规则 DSL 是否够用”。
5. 再接运行，避免把未验证的分析直接放进课堂。
6. 最后浏览器/安全，覆盖旧路径回归。

### 不建议的顺序

- 先做完整前端 AI 面板，再补后端协议；
- 先做 LLM 生成 adapter，再考虑校验；
- 先做树/图/DP 自动投影，再验证数组/栈等基础模式；
- 直接把分析结果写回 project/problem/cases。

## 6. 预计最困难的技术问题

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

## 7. 哪些功能应推迟到 M8

- AI 自动生成/修改/插入测试用例；
- AI 自动生成并执行 SemanticAdapter 代码；
- 任意树/图/DP/递归的完整自动语义；
- Java / C++ / stdin 支持；
- Docker 生产沙箱/多租户；
- 账户、权限、协作、云端部署；
- 自动生成完整教学讲解/提示词（M7 只做基础 hints）；
- 跨算法自动迁移已确认的 SemanticPlan；
- 自动修复失败的分析计划。

## 8. 风险与缓解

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

## 9. 验收标准（架构阶段）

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

## 10. 结论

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
