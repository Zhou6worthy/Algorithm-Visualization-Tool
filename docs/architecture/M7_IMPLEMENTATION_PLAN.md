# M7 实施计划：AI 自动算法分析与可视化生成

> 本文件是实施计划，不是已完成功能。  
> 依赖架构：[M7_ARCHITECTURE.md](M7_ARCHITECTURE.md)。  
> 当前基线：M6 完成；已重新验证 pytest 139 passed、前端 30 项、M6 浏览器 38 项、M5 浏览器 27 项。  
> 本轮只修订文档，**未开始 M7-1 编码**。

## 0. 本轮修订摘要

本轮以独立评审者身份做了最后一次一致性修订，重点不是增加功能，而是消除阶段、审核、服务、协议和测试之间的矛盾：

1. **阶段依赖**：拆出 `M7-4A-1`（语义证据）和 `M7-4A-2`（播放集成）；`M7-4A-1` 只依赖 M7-1，可与 M7-2/M7-3 并行；`M7-4A-2` 依赖 M7-3；`M7-5` 不再依赖 `M7-4D`。
2. **4D 定位**：`M7-4D` 是增强功能，默认关闭，不参与 M7 核心验收；`M7-7` 明确移到 M8。
3. **分项审核**：M7-2 只能审核 AlgorithmAnalysis；M7-3 才能审核 VisualPlan；M7-4 才能审核 SemanticPlan；M7-5 只在当前路径的 `required_sections` 全部确认后运行。
4. **服务拆分**：取消 `algoviz/workbench/analysis_service.py`；新增 `analysis/service.py`、`analysis/review.py`、`workbench/analysis_run_service.py`，职责单一。
5. **协议映射**：新增 `SemanticKind -> StepType -> AnimationStep -> VisualState -> VisualComponent` 的固定映射；`SET_ADD/SET_REMOVE` 与 `INSERT/DELETE` 分层，不重复。
6. **L0 真实边界**：重新核对后确认 `VisualKind.CUSTOM`/`CustomState` 不存在；M7-1 新增可选协议，复用现有 `CustomView`，不伪造结构。
7. **Valid Parentheses**：修正示例代码对非括号字符的处理，统一 11 组用例，保留 `"abc" -> False`。
8. **组合约束**：能力目录增加可选组合元数据，`ComponentCombinationValidator` 不按组件名硬编码。
9. **SetView**：使用真实 SetView，set 差异用 before/after 差集，不按排序列表推断插入顺序。
10. **Canonical hash / InputBinder**：固化规范化规则和不支持场景，禁止猜测绑定。

## 1. 实施原则

1. **先协议、后 AI**：先冻结可校验模型、canonical hash、存储，再接 LLM。
2. **先静态、后生成**：AST 事实稳定后，再让 LLM 解释与建议。
3. **先匹配、后执行**：组件匹配和 VisualPlan 先可预览、可审核，再接入运行。
4. **先复用、后新增**：Two Sum / Binary Search 继续走现有 adapter。
5. **每阶段可回退**：`ALGOVIZ_M7_ANALYSIS=off` 默认；旧 API/UI 不改。
6. **失败必须明确**：AI 不可用、JSON 无效、组件缺失、执行失败、语义 core 缺失都必须有状态。
7. **不做大规模重构**：M1～M6 的执行、协议、组件、播放器不重写。
8. **阶段门槛不是形式**：4A 是语义层的 go/no-go，不通过就停。

## 2. 阶段总览

| 阶段 | 目标 | 依赖 | 规模 | 是否 M7 核心 |
|---|---|---|---|---|
| M7-0 | 架构审计、接口确认、基线验证 | 无 | 已完成（文档） | 是 |
| M7-1 | 协议、canonical hash、InputBinder、CodeFeatures、分析存储、静态草案 | M7-0 | M | 是 |
| M7-2 | LLM 分析、校验、**仅 AlgorithmAnalysis 审核 API** | M7-1 | M | 是 |
| M7-3 | 组件匹配、VisualPlan、组合校验、**VisualPlan 审核**、只读 UI | M7-1/2 | M | 是 |
| M7-4 | 语义层总称：4A/4B/4C/4D | 见各子阶段 | L | 是（4D 除外） |
| M7-4A-1 | 手写 Valid Parentheses SemanticPlan + 真实执行事件的最小语义验证 | M7-1 | M | 是，硬门槛 |
| M7-4A-2 | 审核后的 VisualPlan + 真实 Edge 中的现有 Vue 播放器集成验证 | M7-4A-1 + M7-3 | M | 是，硬门槛 |
| M7-4B | PatternPlanSynthesizer：stack / array / hash | M7-4A-1 + M7-4A-2 | M | 是 |
| M7-4C | Longest Substring：two pointers / sliding window / set | M7-4B | M | 是 |
| M7-4D | LLMPlanProposer（可选增强） | M7-4C + M7-5 | S/M | **否** |
| M7-5 | 确认后的真实执行、课堂数据、完整前端流程 | M7-4A-2 + M7-4B | L | 是 |
| M7-6 | 浏览器 E2E、安全、回归、文档 | M7-5 + M7-4C | M | 是 |
| M7-7 | AI 测试用例建议 | 无（M8） | — | **否，M8** |

规模是相对工作量，不是工时承诺。  
`M7-4` 是**总称**，不是与 4A/4B/4C/4D 并列的独立阶段；阶段表里不得再把 `M7-4` 当成“一个必须先完成的阶段”。

## 3. 依赖关系与阶段规则

```text
M7-0
  └─ M7-1
       ├─ M7-2
       │    └─ M7-3
       │         └─ M7-4A-2
       │              ├─ M7-4B
       │              │    ├─ M7-4C
       │              │    │    └─ M7-6
       │              │    └─ M7-5
       │              │         └─ M7-6
       │              └─ (4A-1 已在 M7-1 后完成)
       └─ M7-4A-1（可与 M7-2/M7-3 并行）
```

规则：

1. **M7-4A-1 只依赖 M7-1**：不依赖 LLM、Matcher、审核 API。它验证“手写计划 + 真实事件”是否足够；可以最早开始，和 M7-2/M7-3 并行。
2. **M7-4A-2 依赖 M7-3**：需要审核后的 VisualPlan 和真实 Edge 中的现有播放器；不能只用单元测试代替。
3. **4A 硬门槛 = 4A-1 + 4A-2 都通过**。只通过 4A-1 不够；只通过 4A-2 也不可能（没有语义计划）。
4. **M7-4B 依赖 4A-1 + 4A-2**：4A 不通过，禁止写 PatternPlanSynthesizer。
5. **M7-4C 依赖 4B**：滑动窗口/集合模式建立在 4B 的规则/投影基础上。
6. **M7-5 依赖 4A-2 + 4B，不依赖 4D**：没有 LLM 计划也能完成“分析 → 审核 → 确认 → 执行 → 播放”。
7. **M7-4C 与 M7-5 可部分并行**：M7-5 先接 4A/4B 的路径；Longest Substring 的端到端验收放到 M7-6 前完成。
8. **M7-4D 不阻塞 M7-5/M7-6**：默认关闭；失败只影响“LLM 提议计划”这一增强能力。
9. **M7-7 不进入 M7 依赖图**：测试用例建议需要正确性 oracle，放到 M8；M7 不把 AI 生成用例作为验收门槛。

## 4. M7-0：架构审计与契约冻结（已完成文档）

### 目标

- 以实际代码确认 M1～M6 数据流。
- 确认可插入点：`M1Executor.run_function`、`ProfileCaseRunner`、`AlgorithmProfile`、`ComponentCapabilityRegistry`、`WorkbenchStore`。
- 记录缺口：无分析模型、无声明式语义计划、`WorkbenchRunService` 固定 profile、无 analysis 表、`VisualState` 无 custom 块。
- 提交四份设计/评审文档。
- 不编码。

### 交付

- `docs/architecture/M7_ARCHITECTURE.md`
- `docs/architecture/M7_IMPLEMENTATION_PLAN.md`
- `docs/architecture/M7_ARCHITECTURE_DECISIONS.md`
- `docs/reports/M7_ARCHITECTURE_REPORT.md`
- `docs/reports/M7_PRE_IMPLEMENTATION_REVIEW.md`
- `docs/reports/M7_FINAL_DOCUMENT_REVIEW.md`

### 验收

- 文档中的“已存在”均能在真实代码找到；
- 明确标出“计划/待验证”；
- 基线 139 pytest 通过；
- 不修改 `.env`、数据库、历史输出、用户数据。

## 5. M7-1：协议、canonical hash、InputBinder、代码特征与存储

### 目标

建立不依赖 LLM 的地基：协议模型、canonical hash、输入绑定、AST 特征、静态草案、分析存储。

### 后端文件

新增：

```text
algoviz/protocol/analysis.py
algoviz/analysis/__init__.py
algoviz/analysis/code_features.py
algoviz/analysis/analyzer.py          # 先只做 static analyzer
algoviz/analysis/validator.py         # schema + static consistency
algoviz/analysis/canonical.py         # CanonicalHasher
algoviz/analysis/input_binder.py      # InputBinder
algoviz/analysis/store.py             # AnalysisStore
```

修改：

```text
algoviz/protocol/events.py            # 可选 VisualKind.CUSTOM + CustomState
algoviz/protocol/execution.py         # 可选 SemanticKind 扩展（STACK_* / SET_* / RANGE_UPDATE）
algoviz/protocol/__init__.py          # 导出新模型
frontend/src/types.ts                 # VisualState.custom（仅类型，若本阶段做协议对齐）
algoviz/workbench/store.py            # 只加 runs 追溯列；不把 analysis 表塞进 WorkbenchStore
algoviz/api/app.py                    # 可选 include analysis router（flag off 时不暴露）
```

### 第一批具体任务（按顺序）

1. **冻结协议模型**：
   - `AnalysisStatus / AnalysisStructure / VariableRole / AdapterDecision / Criticality / SemanticQuality / ReviewDecision`；
   - `AnalysisSnapshot / SectionReview / AnalysisReview / AnalysisBundle`；
   - `SemanticGap / SemanticRunReport / SemanticPlan / SemanticRule / Projection`；
   - `VisualKind.CUSTOM + CustomState`；
   - `SemanticKind.STACK_PUSH/POP/SET_ADD/SET_REMOVE/RANGE_UPDATE`。
2. **CanonicalHasher**：
   - source 原始 UTF-8 字节 SHA-256；
   - JSON key 排序、分隔符、换行、NFC、`None`/空字符串、用例顺序、case_id；
   - 域前缀；
   - 单元测试固定向量。
3. **InputBinder**：
   - 参数名/位置/尾部默认值/位置-only/LeetCode class/self；
   - keyword-only、`*args`、`**kwargs`、stdin、缺参、多 key 明确 unsupported/ERROR；
   - 不猜测 `by_position`，必须教师显式确认。
4. **CodeFeatureAnalyzer**：
   - 签名/参数；
   - 读/写变量行号；
   - 下标读写；
   - 循环/分支/递归；
   - 容器候选（list/dict/set/deque/heap）；
   - 调用名/行号；
   - 输入绑定候选。
5. **静态 AlgorithmAnalyzer**：
   - 只产出低/中置信度草案；
   - 不调用 LLM；
   - `status=needs_review` 或 `unsupported`。
6. **AnalysisStore**：
   - `analyses` / `analysis_events`；
   - `runs.analysis_*` 迁移；
   - 旧数据不受影响。
7. **AnalysisValidator**：
   - schema；
   - 变量必须来自 CodeFeatures；
   - 行号范围；
   - 允许枚举；
   - 不执行任何代码。
8. **Feature flag**：
   - `ALGOVIZ_M7_ANALYSIS=off` 默认；
   - off 时 M7 API/UI 不可用，旧流程不变。

### 前端

本阶段不要求主 UI；可加只读 JSON 调试页，不进入主流程。  
若做 `VisualState.custom` 类型对齐，只加类型/渲染 fallback，不改播放器逻辑。

### 测试

- `tests/test_m7_models.py`
  - round-trip；
  - 非法状态/未知 kind；
  - `AnalysisBundle` 约束；
  - `VisualKind.CUSTOM` / `CustomState` 校验。
- `tests/test_m7_canonical.py`
  - key 顺序无关；
  - 换行/NFC/None/空字符串；
  - 用例顺序与 case_id；
  - 源码格式化不会被 hash “洗白”。
- `tests/test_m7_input_binder.py`
  - 参数名、位置-only、尾部默认值、class/self；
  - keyword-only/*args/**kwargs/stdin/缺参/多 key 明确失败；
  - 不产生猜测绑定。
- `tests/test_m7_code_features.py`
  - 参数、读写、下标、循环、递归、容器候选；
  - 复杂代码不崩溃（只做 AST）。
- `tests/test_m7_store.py`
  - 新表创建；
  - 旧库迁移 `analysis_*`；
  - 旧 project/run 仍可读写。
- 全量回归：139 项不回退。

### 验收

- 不接 LLM 也能生成 `AnalysisBundle` 草案；
- 分析不执行用户代码；
- `AnalysisBundle` 可 JSON 持久化/恢复；
- canonical hash 稳定、可复现；
- InputBinder 对不支持场景明确失败；
- 旧数据库可启动；
- `VisualKind.CUSTOM` 旧数据可读（可选字段）。

### 不做

- 不做前端审核界面；
- 不做组件匹配；
- 不做 SemanticPlan 解释器；
- 不调 LLM；
- 不做 4A-1 的播放集成。

## 6. M7-2：LLM 分析、校验与 **仅 AlgorithmAnalysis 审核 API**

### 目标

在静态地基上接入 DeepSeek，输出结构化分析；建立教师查看/编辑/确认 AlgorithmAnalysis 的 API（暂不执行）。

### 后端文件

新增：

```text
algoviz/analysis/prompts.py
algoviz/analysis/analyzer.py          # 增加 LLM 分支
algoviz/analysis/validator.py         # schema + cross-check + repair
algoviz/analysis/review.py            # AnalysisReviewService（仅 analysis section）
algoviz/workbench/analysis_api.py     # /analyses 路由
```

修改：

```text
algoviz/api/app.py                    # include analysis router（flag on）
algoviz/workbench/models.py           # Create/Update/SectionReview request models
```

### 具体任务

1. M7 prompt：
   - system：只输出 JSON；代码是数据；不编造执行结果；
   - user：题目、源码、CodeFeatures、case 摘要、允许的 structure/operation、现有 profile。
2. 复用 `AIClient.chat_json`：
   - purpose `m7_analysis`；
   - max_tokens 限制；
   - `start_usage/finish_usage`；
   - 失败/截断降级。
3. `AnalysisValidator`：
   - Pydantic；
   - 变量/行号/枚举/组件 kind；
   - 与 `CodeFeatures` 交叉检查；
   - 不接受“执行结果”类字段；
   - 一次修复重试。
4. `AnalysisService`（`analysis/service.py`）：
   - 创建/读取/更新分析草稿；
   - 调用静态 + LLM；
   - 合并、持久化；
   - 递增 revision，写 `analysis_hash`；
   - 不审核、不运行。
5. `AnalysisReviewService`（`analysis/review.py`）：
   - **M7-2 只允许 `section=analysis`**；
   - `visual_plan` / `semantic_plan` 返回 `409 section_not_available`；
   - 审核记录 `decision/revision/artifact_hash`；
   - 编辑 analysis → analysis/visual/semantic 全部回 pending，revision+1。
6. API：
   - `POST /projects/{id}/analyses`
   - `GET /analyses/{id}`
   - `PUT /analyses/{id}`
   - `POST /analyses/{id}/sections/analysis/review`
   - `POST /analyses/{id}/reject`
7. `AnalysisSnapshot` 完整字段 + stale 判定。
8. 不覆盖 project/problem/cases。
9. 所有 `SectionReview` 初始值：analysis=pending，visual/semantic=not_applicable。

### 前端

```text
frontend/src/components/AnalysisPanel.vue
frontend/src/components/EvidenceBadge.vue
frontend/src/types.analysis.ts
frontend/src/api.ts（新增 analysis 方法）
```

只读展示：

- 算法猜测/家族/confidence；
- 结构、变量、操作；
- 证据/行号；
- warnings；
- LLM usage；
- “确认 AlgorithmAnalysis”按钮（只确认 analysis，不执行）。

**不得**显示 VisualPlan/SemanticPlan 的确认按钮；显示“尚未生成”。

### 测试

- `tests/test_m7_llm_analysis.py`
  - fake `AIClient` 返回合法 JSON → needs_review；
  - 未知 kind/变量/行号 → 拒绝；
  - 截断/非 JSON → 静态草案；
  - AI disabled → 静态草案；
  - 提示注入文本不被当指令；
  - 不产生执行轨迹。
- `tests/test_m7_analysis_api.py`
  - 创建/读取/更新/审核 analysis；
  - `section=visual_plan` → 409 `section_not_available`；
  - revision 冲突；
  - snapshot 变化（源码/题目/用例/入口/绑定）→ stale；
  - 404/409/422；
  - analysis 确认后 overall 仍 pending。
- 全量回归 139。

### 验收

- AI 开/关/失败三条路径都有明确结果；
- 教师可查看、修改、确认 AlgorithmAnalysis；
- 不能提前确认 VisualPlan/SemanticPlan；
- 无执行、无 AnimationTrace、无假结果；
- 不泄露 Key；
- 分析结果不覆盖项目原数据。

### 不做

- 不执行分析方案；
- 不做组件匹配；
- 不做 VisualPlan/SemanticPlan 审核；
- 不自动确认。

## 7. M7-3：组件匹配、VisualPlan 与 **VisualPlan 审核**

### 目标

让分析结果真正“使用 M6 能力目录”，生成可审核的 VisualPlan；开放 visual_plan 分项审核。

### 后端文件

新增：

```text
algoviz/analysis/matcher.py
algoviz/analysis/layout_templates.py
algoviz/analysis/combination.py       # ComponentCombinationValidator
```

修改：

```text
algoviz/analysis/service.py           # 分析完成后调用 matcher
algoviz/analysis/review.py            # 开放 visual_plan section
algoviz/components/capabilities.py    # 可选组合元数据
algoviz/workbench/analysis_api.py     # 返回 matches / visual_plan
```

### 具体任务

1. 从 `analysis.structures/operations` 生成 role requirements。
2. 查询 `get_capability_registry()`：
   - 硬过滤 `implemented=True`；
   - `required_data` 可由 projection 提供；
   - 未知 kind 拒绝；
   - 前端 Registry 不存在的 kind 拒绝（测试保证两侧一致）。
3. 评分与硬约束：
   - `implemented=True`；
   - required_data 可由 projection 提供；
   - 不选未知 kind；
   - 不选前端 Registry 不存在的 kind。
4. 布局模板：
   - `single_structure_code`
   - `structure_aux_code`
   - `array_aux_vars_code`
   - `multi_structure_code`
   - `fallback_code_vars`
5. `VisualPlan` 校验：
   - component_id 唯一；
   - slot 存在；
   - 所有 kind 在目录；
   - 组件数量 5 warning / 7 reject。
6. **能力目录驱动组合**：
   - 给 `ComponentCapability` 增加可选：
     `exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`；
   - `ComponentCombinationValidator` 只读元数据，不按组件名硬编码；
   - 无法表达的规则注册为具名 `constraint_id`，不在 Matcher 散落 `if`；
   - 覆盖 matrix/dp_table、tree 三兄弟、graph 三兄弟、queue/deque、search_range/sliding_window 同源、projection 重复消费、slot 重叠。
7. 数据缺失：
   - auxiliary 缺失 → drop + warning，core 完整允许 PARTIAL；
   - core 结构缺失 → 不生成 L1/L2，降级 L0/GENERIC；L0 不可用 → ERROR。
8. SetView：
   - 真实 `SetView` + `set_state`；
   - `SequenceProjection(target="set")` 提供 items；
   - 不静默用 HashMapView 冒充；
   - set 差异由 before/after 差集计算。
9. 教师可修改组件选择（只能从目录选）。
10. **开放 visual_plan 审核**：
    - `section=visual_plan` 只允许在 M7-3 后；
    - 编辑 visual_plan → visual pending + revision+1；若 projection/组件数据契约变化，semantic 也回 pending。

### 前端

- `ComponentPlanEditor.vue`：
  - 显示匹配分数/理由；
  - 组件多选/排序；
  - 布局模板选择；
  - warning；
  - 预览 `VisualHost`（无 trace 时用空状态）。
- 只允许目录中的 kind；未知/禁用不可选。
- 增加“确认 VisualPlan”按钮；SemanticPlan 仍显示“尚未生成”。

### 测试

- `tests/test_m7_matcher.py`
  - 数组扫描 → array/operation/variables/code；
  - 哈希 → array/hash_map/variables/code；
  - 栈 → string/stack/operation/variables/code；
  - 缺少 required_data → drop；
  - 未知 kind → 拒绝；
  - 布局 slot 校验；
  - 互斥组件组合 → 拒绝；
  - 超过 5 个 warning；
  - SetView 由 set_state 投影提供，不冒充 HashMapView。
- `tests/test_m7_combination.py`
  - 元数据驱动的 exclusive_group；
  - same range source；
  - projection 重复消费；
  - slot 重叠；
  - core/aux 缺失分级。
- `tests/test_m7_analysis_api.py`
  - matches 返回；
  - visual_plan 审核开放；
  - semantic_plan 仍 409；
  - 教师修改 plan 后 revision 增加；
  - 非法 kind 422。
- 前端 Vitest：
  - `ComponentPlanEditor` 只显示目录能力；
  - 选择未知 kind 不出现。

### 验收

- 所有选中的 kind 都能在 M6 能力目录和 Vue Registry 找到；
- 每个 component.slot 存在；
- 缺少数据有明确 warning/fallback；
- core 缺失不会显示成 L1/L2；
- 教师可修改并保存 VisualPlan、确认 visual_plan。

### 不做

- 不做 SemanticPlan 解释器；
- 不做真实执行；
- 不做自动布局引擎（只用模板）；
- 不新增 SetView（已存在）。

## 8. M7-4：语义层（4A/4B/4C/4D）

### 目标

让真实事件变成可验证的语义操作，并保留安全兜底。  
`M7-4` 是总称；实际执行顺序是 4A-1 → 4A-2 → 4B → 4C（4D 可选）。

### 8.1 M7-4A-1：语义证据最小验证（只依赖 M7-1）

**目标**：在写 PatternSynthesizer/LLM 之前，验证“手写计划 + 真实事件”是否足够。

范围：

- 只做 **Valid Parentheses**；
- 只用手写 `tests/fixtures/m7/valid_parentheses_semantic_plan.json`（`source="teacher"`，不是 LLM 生成）；
- 只用真实用户代码、真实执行；
- 只用 `PlanInterpreter + ProjectionPlan + PlanTraceAdapter`；
- 可用测试 fixture `VisualPlan` 仅用于构造最小 `AnimationTrace`，不代表 M7-3 审核结果，也不进入 UI；
- 不做 Matcher、不做前端、不调用 LLM；
- 不引入 PatternSynthesizer、Longest Substring、LLMPlanProposer。

必须验证：

1. `line.locals_before` 提供 `stack` 前状态；
2. `line.locals_after`（同 frame 下一事件确认）提供操作后状态；
3. `call`/`return` 没有 after 时计划不误读；
4. `stack.append` / `stack.pop` 生成 `STACK_PUSH/STACK_POP`；
5. 早退 `return False` 与最终 `return not stack` 都产生真实步骤；
6. `AnimationStep.state_before/state_after` 与事件一致；
7. core 规则缺失 → `GENERIC` 且不播放部分语义步骤；
8. 变量截断/缺失 → gap，不伪造；
9. 计划不依赖 set 顺序、dict 非字符串 key、截断变量；
10. `SemanticRunReport` 的 FULL/PARTIAL/GENERIC/NONE 可由 fixture 驱动验证。

**通过后还不能进入 4B**，必须等 4A-2。

### 8.2 M7-4A-2：播放集成（依赖 4A-1 + M7-3）

**目标**：把已验证的语义轨迹接到审核后的 VisualPlan 和现有播放器。

范围：

- 使用 M7-3 生成的、教师确认的 `VisualPlan`；
- 使用现有 `VisualHost` / Vue 播放器；
- 只用 `StringView + StackView + Variables + CodeView + OperationBanner`；
- 不重构播放器、不新增组件；
- 必须至少有 **真实 Edge 浏览器播放证据**（组件级测试只能作为补充，不能替代）；
- 必须有真实 trace。

必须验证：

1. `StringView` 显示真实输入字符串；
2. `StackView` 显示真实 stack before/after；
3. `OperationBanner` 显示真实 push/pop/compare/return；
4. `Variables` 显示真实变量，缺失/截断有标记；
5. `CodeView` 高亮真实执行行；
6. `MissingDataView` 在缺少 stack 时显示，不伪造；
7. 现有播放器可逐步播放、暂停、跳转；
8. `meta.evidence_event_ids` 可在审核/调试中查看；
9. core 缺失时整个 case 只播放 L0；
10. 刷新页面后能重新加载同一份 fixture trace/VisualPlan（不要求 M7-5 的完整 Run 接口）。

**4A 门槛 = 4A-1 + 4A-2 全部通过。**

### 8.3 M7-4B：PatternPlanSynthesizer（stack / array / hash）

只做三类模式：

- stack push/pop；
- array scan/update；
- hash lookup/insert。

不做：

- queue/deque；
- tree/graph/DP；
- recursion/call stack；
- two pointers/sliding window/set（4C）。

要求：

- 从 Valid Parentheses 手写计划抽象 stack 模式；
- 每个模式有 `criticality/requires_after/allow_truncated`；
- 每个模式有正例 + 反例；
- 低置信度不自动确认；
- 复用 4A 的 `PlanInterpreter`，不新写第二套解释器；
- 生成计划必须通过 `SemanticPlanValidator`；
- 不执行用户代码、不编造事件。

### 8.4 M7-4C：Longest Substring（two pointers / sliding window / set）

只做：

- two pointers；
- sliding window；
- set add/remove。

不做：

- queue；
- tree/graph/DP；
- LLM 计划生成。

要求：

- 使用 `StringView/ArrayView + SlidingWindowView + PointerView + SetView + Variables + CodeView`；
- 验证 left/right/range/set 的真实状态；
- set 使用 before/after 集合差，不依赖顺序；
- `SetState.items` 是字符串，混合类型碰撞必须报 gap；
- 边界：空串、单字符、全重复、全唯一、窗口收缩、`abba`；
- `SET_ADD/SET_REMOVE` 只产生一个语义操作，映射 `INSERT/DELETE`；
- `SetView` 只展示，不推断。

### 8.5 M7-4D：LLMPlanProposer（可选增强，不是核心验收）

- 只在 4A/4B/4C 和 M7-5 之后接入；
- LLM 只输出 `SemanticPlan` JSON；
- 必须通过 `SemanticPlanValidator`；
- 失败/低置信度 → 不自动确认；
- 不允许 LLM 生成可执行代码；
- 默认关闭，需 feature flag；
- **不参与 M7 完成定义**；可以推迟到 M8。

### 8.6 语义质量与失败处理

每个 `CaseRun` 独立计算 `SemanticRunReport`：

```text
core_rules / matched_core_rules
auxiliary_rules / matched_auxiliary_rules
attempted_operations
gaps[]
quality = FULL / PARTIAL / GENERIC / NONE
semantic_steps_withheld
fallback_used
reasons[]
```

判定：

- 无有效 trace / 无可播放步骤 → `NONE`；`CaseRun ERROR`。
- 任一 core 规则缺失/无 after/变量截断 → `GENERIC`；**语义步骤 withholds，只播放 L0**，不能保留“部分算法动画”。
- core 全命中 + auxiliary 全命中 → `FULL`。
- core 全命中 + auxiliary 缺失 → `PARTIAL`；保留 core 步骤，显示 warning。
- `required_core_rules` 为空但可从 core 规则推导 → 允许；推导后没有任何 core 规则 → plan 无效，不能进入质量判定。
- `CaseRunStatus` 与 `SemanticQuality` 是两个维度；输出正确不等于语义完整。

### 8.7 后端文件（4A/4B/4C/4D 共用）

新增：

```text
algoviz/analysis/plan_synthesizer.py
algoviz/analysis/plan_interpreter.py
algoviz/analysis/projection.py
algoviz/analysis/trace_planner.py
algoviz/analysis/profile_factory.py
```

修改：

```text
algoviz/protocol/analysis.py      # M7-1 已创建；4A 只扩展 SemanticPlan/Rule 字段
algoviz/protocol/events.py        # VisualKind.CUSTOM + CustomState（M7-1 已加；4A 使用）
algoviz/analysis/review.py        # 4A-1 通过后开放 semantic_plan section
algoviz/execution/validator.py    # 或新增 M7 validator，不破坏旧校验
```

### 8.8 前端

- `SemanticPlanReview.vue`：
  - 规则列表、行号、变量、criticality、confidence；
  - 开关/禁用 auxiliary 规则；
  - core 规则不可被 UI 静默删除；
  - warning；
  - 高级模式才显示原始 JSON。

### 8.9 测试

- `tests/test_m7_plan_models.py`
- `tests/test_m7_plan_interpreter.py`
  - 证据完整性；
  - `call` 无 after 不误读；
  - `line` after 由同 frame 下一事件确认；
  - `locals` 缺失/截断不命中；
  - branch hit/miss；
  - 顺序/op_id；
  - 无 return → generic。
- `tests/test_m7_projection.py`
  - array/map/stack/set；
  - set 使用 before/after 集合差，不依赖顺序；
  - 多结构；
  - unsupported/truncated → fallback；
  - `state_before/after` 与事件一致；
  - custom 主状态。
- `tests/test_m7_4a_prototype.py`
  - 4A-1 全量；
  - 11 组 Valid Parentheses；
  - 0 core gap；
  - core 缺失时 withholds。
- `tests/test_m7_pilots.py`
  - 4A/4B/4C 端到端；
  - 多用例独立 trace + 独立 `SemanticRunReport`；
  - 输出不一致 → FAILED；
  - 执行异常 → ERROR；
  - core 缺失 → GENERIC；auxiliary 缺失 → PARTIAL。
- `tests/test_m7_generic_fallback.py`
  - L0 仅在前置条件满足时生成；
  - 不声称 specific；
  - 不伪造结构值；
  - 无 line/无 trace → ERROR/NONE；
  - `MissingDataView` 不被当作 L0。
- 回归：Two Sum / Binary Search 使用旧 adapter，结果不变。

### 8.10 验收

- **4A-1**：手写 plan + 真实事件 + 解释器/投影通过；
- **4A-2**：审核后的 VisualPlan + 现有播放器通过；
- **4A 总门槛**：两者都通过，才允许 4B；
- **4B**：stack/array/hash 至少一个正例 + 一个反例；
- **4C**：Longest Substring 边界用例通过；
- 两个试点算法能真实执行并生成有 evidence 的 AnimationTrace；
- 用户代码输出正确性仍由 M1 validator 校验；
- core 失败时是 GENERIC，不是“部分算法演示”；
- 计划失败时有 L0 兜底（且 L0 条件满足）；
- 不执行 LLM 生成代码；
- 不新增算法 Tracer。

### 8.11 M7-4A 硬门槛（不降低）

- 仅 Valid Parentheses；
- 仅手写 plan JSON；
- 真实执行；
- 11 组统一用例（见第 16 节）；
- 每一步 `state_before/state_after` 与事件一致；
- 真实 Edge 浏览器中现有 Vue 播放器可播放；
- 缺少 stack 时 `MissingDataView`，不伪造；
- 0 个 core gap；
- 4A-1 + 4A-2 都通过；
- 如果 4A 不通过：**停止**，不写 PatternSynthesizer/LLMPlanProposer，不进入 4B/4C/4D，不把 M7-5 的语义路径当作已完成。

### 8.12 不做

- 不保证任意树/图/DP；
- 不做递归调用栈自动语义（L4）；
- 不做多语言；
- 不做生产 Docker；
- 不做 queue 语义模式；
- 不做 LLM 生成代码。

## 9. M7-5：分析运行集成与教师完整流程

### 依赖

`M7-4A-2 + M7-4B`。不依赖 `M7-4D`。  
M7-5 先接 4A/4B 的路径；4C 的 Longest Substring 端到端在 M7-6 前补齐。

### 目标

把确认后的分析方案接入现有工作台执行与播放。

### 后端文件

新增：

```text
algoviz/workbench/analysis_run_service.py   # AnalysisRunService
algoviz/workbench/analysis_api.py           # /analyses/{id}/runs
```

修改：

```text
algoviz/workbench/service.py                # 可选 profile_resolver 注入
algoviz/workbench/store.py                  # analysis_id/revision/hash + create_run
algoviz/workbench/models.py                 # RunRecord 可选追溯字段
```

**不新增** `algoviz/workbench/analysis_service.py`。

### 具体任务

1. `WorkbenchRunService` 增加可选 `profile_resolver`：
   - 默认仍 `get_profile(algorithm)`；
   - 旧 run 行为不变。
2. `AnalysisRunService`：
   - 读取 confirmed analysis / `confirmed_snapshot`；
   - 校验 `snapshot_hash`、`analysis_revision`、`analysis_hash`、`visual_plan_hash`、`semantic_plan_hash`、`required_sections`；
   - 构建 `DynamicAlgorithmProfile`；
   - 调用 `ProfileCaseRunner.run_cases`；
   - `build_classroom_deck`；
   - 复用现有 `complete_run` / `case_runs`；
   - 写 runs 追溯字段；
   - 每个 case 保存 `semantic_report`。
3. `POST /analyses/{id}/runs`：
   - 输入变化 → 409 `analysis_stale`；
   - revision/hash 变化 → 409 `analysis_outdated`；
   - 分项未确认 → 409 `analysis_not_confirmed`；
   - running → 409 `run_in_progress`；
   - 成功 → 现有 `RunRecord`（含追溯字段）。
4. 前端：
   - “AI 分析” → “分项审核” → “确认” → “执行已确认方案”；
   - 现有“执行”按钮保留给 two_sum/binary_search 手动路径；
   - 分析结果不覆盖 problem/cases；
   - 刷新恢复 analysis 和 run；
   - 显示 FULL/PARTIAL/GENERIC 与 reasons；
   - core 缺失时显示“仅代码级演示”，不能显示“完整算法演示”；
   - `overall != confirmed` / stale / outdated 时禁用执行并显示原因。
5. 多用例：
   - 每个 case 独立 trace + 独立 semantic report；
   - 切换 case、手动/自动播放沿用现有逻辑。

### 前端文件

```text
frontend/src/App.vue                 # 新增分析入口，不重构
frontend/src/components/AnalysisPanel.vue
frontend/src/components/AnalysisReview.vue
frontend/src/components/ComponentPlanEditor.vue
frontend/src/components/SemanticPlanReview.vue
frontend/src/types.analysis.ts
frontend/src/api.ts
```

### 测试

- `tests/test_m7_analysis_run.py`
  - 未确认不能跑；
  - 任一分项未确认不能跑；
  - stale 不能跑；
  - outdated 不能跑；
  - 确认后真实执行；
  - run/case_run/classroom 完整；
  - run 记录 analysis revision/hash/snapshot/plan hashes；
  - 每个 case 有 semantic report；
  - 多用例独立；
  - 旧 two_sum/binary_search run 仍走旧路径。
- `tests/test_m7_analysis_api.py`
  - run 端点；
  - 409/404；
  - analysis 追溯字段持久化。
- 前端 Vitest：
  - 分析面板状态；
  - 组件编辑校验；
  - 分项审核；
  - 不对未知 kind 发请求。

### 验收

- 教师能完成：输入 → 分析 → 分项审核 → 确认 → 执行 → 播放；
- 旧流程不变；
- 分析失败可重试；
- 不覆盖原始项目；
- 刷新恢复；
- 没有 4D 也能完成。

## 10. M7-6：真实浏览器、安全与回归

### 目标

用真实 Edge 验证完整流程，并做失败/安全测试。

### 测试

- 启动 FastAPI + 真实 SQLite + 构建后的 Vue；
- 浏览器 E2E：
  1. 创建项目（Two Sum）→ 旧流程回归；
  2. 创建 Binary Search → 旧流程回归；
  3. 创建 Valid Parentheses（11 组统一 fixture）→ **手写 plan（4A）** → analysis/visual/semantic 分项审核 → 确认 → 执行 → 播放；
  4. 创建 Longest Substring → 模式 plan（4C）→ 执行 → SetView/SlidingWindow；
  5. 修改源码/题目/用例/入口/绑定 → `analysis_stale`；
  6. 修改已确认方案 → `analysis_outdated` / 重新审核；
  7. 拒绝/未确认/分项未确认 → 不能执行；
  8. AI 关闭 → 静态草案；
  9. LLM 返回非法 JSON → 降级；
  10. 组件缺失 → fallback；
  11. core 规则缺失 → GENERIC 徽标 + 只播放 L0；
  12. auxiliary 缺失 → PARTIAL 徽标；
  13. 执行失败/无 line → 明确错误、无假轨迹；
  14. 刷新恢复 analysis + run + 追溯字段；
  15. feature flag off → 旧 UI/API 正常，M7 API 明确不可用；
  16. 0 JavaScript 错误。
- 安全测试：
  - 提示注入代码（注释/字符串中的“忽略指令”）不改变 schema/执行；
  - LLM 输出包含未知 kind/变量/行号 → 拒绝；
  - API Key 不出现在响应/日志/分析 JSON；
  - 不执行 LLM 代码。
- 回归：
  - 139 pytest；
  - 前端 30 + 新增；
  - M6 组件实验室 38 项；
  - M5 Two Sum/Binary Search 27 项。
- 文档：
  - `docs/reports/M7_IMPLEMENTATION_REPORT.md`
  - 更新 `docs/README.md`。

### 验收

- 所有 M7 新路径有真实浏览器证据；
- 旧路径 0 回归；
- 失败/降级路径有截图和 JSON 证据；
- 不把“分析草案”说成“已验证”。

## 11. M7-7：AI 测试用例建议（M8，不进入 M7）

### 结论

**确认放到 M8。** M7 不实现、不设计为验收门槛、不进入依赖图。

### 原因

- 自动生成测试用例需要正确性 oracle/覆盖分析；
- 错误用例会污染“AC 代码”判断；
- 必须真实执行验证，且不能自动认为预期正确；
- 与 M7 核心“分析 + 组件 + 语义”耦合较低。

### 如果 M8 做

- 只生成“候选用例”；
- `source=ai_generated`；
- 不自动插入 `cases`；
- 教师确认后才加入；
- 必须真实执行；
- UI 明确“AI 建议，不是正确性证明”。

## 12. 模块与服务总表

### 12.1 后端新增

```text
algoviz/protocol/analysis.py
algoviz/analysis/__init__.py
algoviz/analysis/code_features.py
algoviz/analysis/analyzer.py
algoviz/analysis/prompts.py
algoviz/analysis/validator.py
algoviz/analysis/canonical.py
algoviz/analysis/input_binder.py
algoviz/analysis/store.py
algoviz/analysis/service.py
algoviz/analysis/review.py
algoviz/analysis/matcher.py
algoviz/analysis/layout_templates.py
algoviz/analysis/combination.py
algoviz/analysis/plan_synthesizer.py
algoviz/analysis/plan_interpreter.py
algoviz/analysis/projection.py
algoviz/analysis/trace_planner.py
algoviz/analysis/profile_factory.py
algoviz/workbench/analysis_api.py
algoviz/workbench/analysis_run_service.py
tests/fixtures/m7/valid_parentheses_semantic_plan.json
tests/fixtures/m7/valid_parentheses_cases.json
```

**明确不创建**：

```text
algoviz/workbench/analysis_service.py
```

### 12.2 后端修改

```text
algoviz/protocol/__init__.py
algoviz/protocol/events.py        # VisualKind.CUSTOM + CustomState
algoviz/protocol/execution.py     # SemanticKind 扩展
algoviz/protocol/cases.py         # CaseRun 可选 semantic_report
algoviz/workbench/store.py        # 只加 runs 追溯列；analyses/analysis_events 由 AnalysisStore 负责
algoviz/workbench/models.py       # RunRecord 可选追溯字段 + semantic_report
algoviz/workbench/service.py      # 可选 profile_resolver
algoviz/components/capabilities.py# 可选组合元数据
algoviz/api/app.py                # include router
```

**不动**：

```text
algoviz/execution/orchestrator.py 的核心执行逻辑
algoviz/execution/semantic.py
algoviz/execution/trace_adapter.py
algoviz/execution/binary_search_*
algoviz/algorithms/profiles.py 的既有两个 profile
algoviz/tracers/*
algoviz/render/*
frontend/src/components/VisualHost.vue（除非仅加 custom 类型；不重构）
```

### 12.3 前端新增

```text
frontend/src/types.analysis.ts
frontend/src/components/AnalysisPanel.vue
frontend/src/components/AnalysisReview.vue
frontend/src/components/ComponentPlanEditor.vue
frontend/src/components/SemanticPlanReview.vue
frontend/src/components/EvidenceBadge.vue
```

### 12.4 前端修改

```text
frontend/src/App.vue
frontend/src/api.ts
frontend/src/types.ts             # VisualState.custom
frontend/src/style.css
frontend/src/components/state.ts  # requiredBlock("custom")
frontend/src/components/CustomView.vue # 加 custom.note 读取 fallback（最小改动，不重写）
```

### 12.5 测试新增

```text
tests/test_m7_models.py
tests/test_m7_canonical.py
tests/test_m7_input_binder.py
tests/test_m7_code_features.py
tests/test_m7_store.py
tests/test_m7_llm_analysis.py
tests/test_m7_analysis_api.py
tests/test_m7_matcher.py
tests/test_m7_combination.py
tests/test_m7_plan_models.py
tests/test_m7_plan_interpreter.py
tests/test_m7_projection.py
tests/test_m7_4a_prototype.py
tests/test_m7_pilots.py
tests/test_m7_generic_fallback.py
tests/test_m7_analysis_run.py
frontend/src/components/m7-analysis.test.ts
scripts/m7_browser_check.py
```

### 12.6 服务职责唯一划分

| 服务 | 文件 | 负责 | 不负责 |
|---|---|---|---|
| `AlgorithmAnalyzer` | `analysis/analyzer.py` | 静态 + LLM 分析，产出 `AlgorithmAnalysis` | 落库、审核、运行 |
| `AnalysisService` | `analysis/service.py` | 创建/编辑分析草稿、调用 Analyzer、revision/hash | 审核、确认、运行 |
| `AnalysisReviewService` | `analysis/review.py` | 分项审核、整体确认、stale/outdated 校验 | LLM、重新分析、执行 |
| `AnalysisStore` | `analysis/store.py` | analyses/analysis_events 持久化 | 业务编排 |
| `AnalysisRunService` | `workbench/analysis_run_service.py` | 确认后真实执行、课堂数据、Run 追溯 | 分析、审核 |
| `analysis_api.py` | `workbench/analysis_api.py` | HTTP 路由/状态码 | 业务逻辑 |

不再有“一个 AnalysisService 同时做分析、审核、运行”的设计。

## 13. 分项审核与确认生命周期

### 13.1 分项开放顺序

| 阶段 | analysis | visual_plan | semantic_plan |
|---|---|---|---|
| M7-2 | 可确认 | not_applicable | not_applicable |
| M7-3 | 可确认 | 可确认 | not_applicable |
| M7-4 | 可确认 | 可确认 | 4A-1 通过后可确认 |
| M7-5 | 必须确认 | 必须确认 | L1/L2 必须确认；L0 not_applicable |

- M7-2 的 API 对 `visual_plan/semantic_plan` 返回 `409 section_not_available`。
- M7-3 对 `semantic_plan` 返回 409。
- 未到阶段的 section 不能被前端显示为可确认。
- `M7-4` 是语义层总称：**第一份可审核 SemanticPlan 在 4A-1 产出并通过语义证据校验后开放**；4B/4C 生成的新计划仍走同一个 semantic_plan 分项审核。不是等 4C 全部结束才允许审核，否则 4B/4C 的计划无法被教师确认。

### 13.2 输入变化 vs 方案变化

| 变化 | 结果 | API |
|---|---|---|
| 源码/题目/用例/入口/绑定变化 | `stale`；所有分项确认失效 | 409 `analysis_stale` |
| 编辑 AlgorithmAnalysis | revision+1；analysis/visual/semantic 回 pending | 409 `analysis_not_confirmed` |
| 编辑 VisualPlan | revision+1；visual 回 pending；必要时 semantic 回 pending | 409 `analysis_not_confirmed` |
| 编辑 SemanticPlan | revision+1；semantic 回 pending | 409 `analysis_not_confirmed` |
| revision 落后 | 客户端 revision 过期 | 409 `revision_conflict` |
| 确认后 hash 不一致 | 方案已变 | 409 `analysis_outdated` |

### 13.3 审核/确认/运行 API

```text
POST /analyses/{id}/sections/{section}/review   分项确认/拒绝
POST /analyses/{id}/confirm                     整体确认
POST /analyses/{id}/runs                        执行已确认方案
```

- `section` 只允许 `analysis / visual_plan / semantic_plan`；
- 未到阶段的 section → 409 `section_not_available`；
- 分项 body 带 `revision + snapshot_hash + artifact_hash`；
- 整体确认带 `revision + snapshot_hash + analysis_hash + visual_plan_hash + semantic_plan_hash`；
- 运行前重新校验 `snapshot_hash/revision/hashes/required_sections`。

### 13.4 四个标识的职责

| 标识 | 绑定 | 用途 |
|---|---|---|
| `snapshot_hash` | 输入快照 | stale 判定 |
| `analysis_revision` | bundle 编辑代次 | 并发控制/审计 |
| `analysis_hash` | AlgorithmAnalysis 内容 | analysis 分项确认 |
| `visual_plan_hash` | VisualPlan 内容 | visual 分项确认 + Run |
| `semantic_plan_hash` | SemanticPlan 内容 | semantic 分项确认 + Run |

整体确认绑定：`confirmed_snapshot + confirmed_revision + confirmed_analysis_hash + confirmed_visual_plan_hash + confirmed_semantic_plan_hash`。  
确认后的内容不可静默覆盖；编辑必须产生新 revision。

## 14. SemanticKind / StepType / AnimationStep 映射要点

完整表见 `M7_ARCHITECTURE.md` 5.6.2。实施时必须遵守：

- `SemanticKind` 是语义层，`StepType` 是播放层；
- `STACK_PUSH -> PUSH`、`STACK_POP -> POP`；
- `SET_ADD -> INSERT`、`SET_REMOVE -> DELETE`，不是两个语义操作；
- `COMPARE -> COMPARE`、`RETURN -> RETURN`，都有 StepType；
- `VISIT/HASH_LOOKUP/COMPARE/RETURN/COMPLETE` 不改变结构状态；
- `STACK_* / SET_* / HASH_INSERT / DP_UPDATE / RANGE_UPDATE` 必须 before/after 证据；
- `AnimationStep` 每步都有 before/after；无变化操作允许相同，但必须来自真实快照；
- 组件只读 `VisualState`，不推断语义；
- 队列 `ENQUEUE/DEQUEUE` 是保留 StepType，M7 不生成对应 SemanticKind。

## 15. 测试与验收门槛

### 15.1 每个阶段必须满足

1. 全量旧测试通过（当前 139）；
2. 新协议有单元测试；
3. 新 API 有 404/409/422 错误路径；
4. AI 路径用 fake client，不依赖真实网络；
5. 不把分析结果当执行结果；
6. 不泄露 Key；
7. 不删除旧接口/旧 tracer；
8. 文档更新；
9. 任何 doc 中的“已实现”必须有代码依据。

### 15.2 关键回归

```text
pytest -q                          → 139 + 新增 全绿
npm run test:unit                  → 30 + 新增 全绿
npm run typecheck                  → 通过
npm run build                      → 通过
m6_browser_check.py                → 38 项不回归
m5_browser_check.py                → 27 项不回归
m7_browser_check.py                → 新流程全绿
```

### 15.3 关键验收场景

- Two Sum 真实执行和组件不变；
- Binary Search 真实执行和组件不变；
- **M7-4A：Valid Parentheses 手写 plan + 真实事件 + StackView + 播放器**；
- Longest Substring 真实执行 + SetView/SlidingWindowView + 真实 trace；
- SetView 由 `set_state` 投影提供，不冒充 HashMapView；
- AI 关闭仍有静态草案；
- LLM 非法 JSON 有降级；
- 未确认/分项未确认不能跑；
- 源码/题目/用例/入口/绑定修改后 analysis stale；
- 已确认方案修改后 outdated / 重新审核；
- core 缺失 → GENERIC + L0；auxiliary 缺失 → PARTIAL；
- 执行失败/无 line → 无假轨迹、明确错误；
- 0 JavaScript 错误。

## 16. 试点算法与统一用例

### 16.1 Valid Parentheses（4A，栈）

**修正后的示例代码**（非括号字符显式判非法，保留 `"abc" -> False`）：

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

说明：

- 原示例遇到 `a` 会在 `pairs[ch]` 触发 `KeyError`，与 `"abc" -> False` 矛盾；
- 本计划选择“非括号字符一律非法”，因此 `"abc"` 在第一个字符就返回 `False`，用例与代码一致；
- 这是教学扩展，不声称等同 LeetCode 原始输入保证；测试文档必须写明。

**统一用例（11 组，所有位置同一份 fixture）**：

| # | input | expected | 覆盖 |
|---|---|---|---|
| 1 | `""` | `True` | 空串 |
| 2 | `"()"` | `True` | 单对 |
| 3 | `"()[]{}"` | `True` | 多对并列 |
| 4 | `"(]"` | `False` | 类型不匹配 |
| 5 | `"([)]"` | `False` | 交叉不匹配 |
| 6 | `"{[]}"` | `True` | 嵌套 |
| 7 | `"("` | `False` | 未闭合 |
| 8 | `")"` | `False` | 空栈/早退 |
| 9 | `"((("` | `False` | 全左括号 |
| 10 | `"([{}])"` | `True` | 深度嵌套 |
| 11 | `"abc"` | `False` | 非括号字符非法 |

唯一来源：`tests/fixtures/m7/valid_parentheses_cases.json`。  
M7-4A、4A 验收、第 16 节、M7-6 E2E、`tests/test_m7_pilots.py` 必须读取同一个 fixture，不得各自复制一份。

验证：

- `StringView`、`StackView`、`OperationBanner`、`VariableView`、`CodeView`；
- push/pop/compare/return；
- 真实执行；
- 无树/图/DP。

### 16.2 Longest Substring Without Repeating Characters（4C，滑动窗口 + 集合）

```python
def length_of_longest_substring(s):
    left = 0
    best = 0
    window = set()
    for right, ch in enumerate(s):
        while ch in window:
            window.remove(s[left])
            left += 1
        window.add(ch)
        best = max(best, right - left + 1)
    return best
```

用例（4C 至少覆盖）：

- `"abcabcbb"` → `3`
- `"bbbbb"` → `1`
- `"pwwkew"` → `3`
- `""` → `0`
- `"a"` → `1`
- `"au"` → `2`（全唯一）
- `"abba"` → `2`（窗口收缩/重复处理）
- `"dvdf"` → `3`
- `"tmmzuxt"` → `5`
- `" "` → `1`（空格字符）

验证：

- `StringView` / `ArrayView`、`SlidingWindowView`、`PointerView`、`SetView`、`VariableView`、`CodeView`；
- left/right/range/set；
- 真实执行；
- 多用例；
- SetView 使用真实 `set_state`；set 快照为排序 list，不依赖插入顺序；
- `SET_ADD/SET_REMOVE` 用 before/after 差集，映射 `INSERT/DELETE`。

选择原因：覆盖数组/字符串、集合、指针、区间、循环、分支，且不依赖树/图/DP 的复杂投影。

## 17. 风险控制与回滚

- 新 API 默认 feature flag 关闭；
- 新表只增不删；
- 旧 `WorkbenchRunService` 默认行为不变；
- 分析失败不影响手动 two_sum/binary_search；
- 每个阶段可单独回滚代码，不回滚数据库（表可保留）；
- 不在 `.env` 中写死新开关；通过配置读取；
- `VisualKind.CUSTOM` 是可选字段，旧 trace 可读；
- 4A 失败只停止语义扩展，不影响 M7-1/2/3 和 L0。

## 18. 完成定义

M7 完成不等于“任意算法都能自动可视化”。完成定义是：

1. 教师能对新的、真实可执行的 Python 代码发起分析；
2. 系统给出结构化、可审核、带证据的分析；
3. 系统从 M6 能力目录生成可组合 VisualPlan，并通过组合约束；
4. 系统用真实执行 + 声明式语义计划生成 AnimationTrace；
5. M7-4A-1 + 4A-2 手写 Valid Parentheses 计划通过；
6. 每个 CaseRun 有独立 `SemanticRunReport`，FULL/PARTIAL/GENERIC 显示正确；
7. core 缺失时只播放 L0，不显示“部分算法动画”；
8. 失败时明确降级/报错，不伪造；
9. 旧 Two Sum / Binary Search / 课堂播放 / 组件实验室不回归；
10. 测试、浏览器、文档齐全；
11. M7-4D 和 M7-7 不参与完成定义。

满足以上条件后停止，不自动进入 M8。

## 19. 首批任务与停止条件

### 19.1 可以开始 M7-1 后，第一批只做

1. 协议模型冻结（含 `VisualKind.CUSTOM/CustomState`、`SemanticKind` 扩展、`SemanticRunReport`）；
2. `CanonicalHasher` + 固定向量测试；
3. `InputBinder` + 不支持场景测试；
4. `CodeFeatureAnalyzer`；
5. 静态 `AlgorithmAnalyzer`；
6. `AnalysisStore` + 迁移；
7. feature flag 骨架；
8. 旧测试 139 回归。

### 19.2 M7-1 不应提前实现

- LLM 分析（M7-2）；
- 组件匹配/VisualPlan（M7-3）；
- SemanticPlan 解释器/播放集成（M7-4A）；
- 分项审核 UI（M7-2/M7-3）；
- 运行集成（M7-5）；
- 浏览器 E2E（M7-6）。

### 19.3 4A 失败时必须停止

如果 4A-1 或 4A-2 任一不通过：

- 停止 M7-4B/4C/4D；
- 停止 M7-5 的语义路径；
- 不写 PatternPlanSynthesizer/LLMPlanProposer；
- 不用单元测试“绕过”4A-2；
- 回到证据契约/投影/协议修订，重新评审。
