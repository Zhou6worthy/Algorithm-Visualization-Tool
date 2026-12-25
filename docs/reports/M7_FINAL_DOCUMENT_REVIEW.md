# M7 最终文档一致性审查报告

> 审查对象：`M7_ARCHITECTURE.md`、`M7_IMPLEMENTATION_PLAN.md`、`M7_ARCHITECTURE_DECISIONS.md`、`M7_PRE_IMPLEMENTATION_REVIEW.md`。  
> 本轮只修订文档，**未开始 M7-1 或其他 M7 编码**。  
> 未修改 `.env`、API Key、数据库、历史执行输出、用户测试用例或 M1～M6 代码。

## 1. 审查方式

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

## 2. 发现的问题

### 2.1 阶段依赖错误

原文档中存在：

```text
M7-4A → 4B → 4C → 4D → M7-5
```

问题：

- 4A-1（语义证据）本可在 M7-1 后独立验证，却被 M7-3 阻塞；
- 4A-2（播放器集成）与 4A-1 混为一个阶段，失败时无法判断是语义不足还是播放器问题；
- M7-5 被 4D 阻塞，但 4D 只是 LLM 提议增强，不是核心；
- 4C 与 M7-5 本可部分并行，却被排成严格串行。

### 2.2 分项审核生命周期不完整

原 M7-2 只有 `AlgorithmAnalysis`，但文档仍写“analysis/visual_plan/semantic_plan 分别确认”，没有说明：

- M7-2 时 VisualPlan/SemanticPlan 尚不存在；
- M7-3 才能审核 VisualPlan；
- M7-4 才能审核 SemanticPlan；
- M7-5 如何判断“当前执行路径所需分项”。

### 2.3 服务命名和职责冲突

原文档同时出现：

```text
algoviz/analysis/service.py
algoviz/workbench/analysis_service.py
AnalysisService
AnalysisRunService
```

其中 `workbench/analysis_service.py` 既被写成“分析编排”，又被写成 `AnalysisRunService`，职责重叠。  
`AnalysisService` 同时做分析、持久化、审核、确认，违反单一职责。

### 2.4 Valid Parentheses 示例与用例矛盾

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

### 2.5 协议层命名重复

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

### 2.6 L0 的 CUSTOM 状态不存在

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

### 2.7 队列范围过大

原 4B 标题是 stack/array/hash，但任务列表又加入 queue；M6 有 `QueueView` 不代表 M7 必须支持队列语义。  
这会导致：

- 4B 范围膨胀；
- queue 的 `ENQUEUE/DEQUEUE` 没有对应 `SemanticKind`；
- 验收标准模糊。

### 2.8 SetView 回退策略自相矛盾

一处写“SetView 不存在时 fallback 到 HashMapView”，另一处写“不允许 HashMapView 冒充 SetView”。  
真实代码 SetView 存在，但回退策略必须统一为：

- 运行时缺失 → `UnknownView` 或 L0；
- 不静默换 HashMapView。

### 2.9 组合约束过度硬编码

原 `ComponentCombinationValidator` 直接按 `matrix/dp_table/tree/...` 字符串判断。  
每加一个组件就要改 Matcher，长期不可维护，也无法解释。

### 2.10 Canonical hash / InputBinder 未固化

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

### 2.11 质量判定仍可能产生“部分算法动画”

原文档写“core 缺失 → GENERIC”，但没有明确：

- 已匹配的 core ops 是否还能播放；
- 是否会把部分 core 步骤拼成一个看起来完整的动画。

这是本轮必须堵住的欺骗性 UI 风险。

## 3. 修订内容

### 3.1 阶段与依赖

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

### 3.2 分项审核生命周期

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

### 3.3 服务职责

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

### 3.4 Valid Parentheses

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

### 3.5 协议分层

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

### 3.6 L0

- 明确 `VisualKind.CUSTOM`/`CustomState` 当前不存在；
- M7-1 增加可选 `VisualKind.CUSTOM + CustomState`，复用现有 `CustomView`；
- 不新增 `VisualKind.MAP`；
- L0 最小展示：真实行、真实变量、通用步骤、证据；
- 明确不支持入口、trace incomplete、无 line、hash 不符、变量截断/无法构造状态；
- `MissingDataView` 不等于 L0；
- L0 失败返回 ERROR/NONE，不生成空 AnimationTrace。

### 3.7 4B/4C 范围

- 4B：stack、array、hash；
- 4C：two pointers、sliding window、set；
- queue 不列为 M7 必须交付；
- 不因为 M6 有 QueueView 就默认 queue 语义；
- `QUEUE_ENQUEUE/DEQUEUE` 不新增到 M7 SemanticKind。

### 3.8 SetView

- 保留真实 SetView；
- `SetState` 来源是真实 set 的 SafeSerializer 排序 list；
- `SequenceProjection(target="set")` 只投影；
- `SET_ADD/SET_REMOVE` 用 before/after 差集；
- 不依赖排序推断插入顺序；
- `SetState.items` 是字符串，混合类型碰撞 → gap；
- 不回退 HashMapView。

### 3.9 组合约束

- 能力目录增加可选：
  `exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`；
- Validator 读元数据，不按组件名硬编码；
- 覆盖 matrix/dp、tree 三兄弟、graph 三兄弟、queue/deque、search_range/sliding_window 同源、projection 重复、slot 重叠；
- core 组件缺失 → L0/GENERIC 或 ERROR；auxiliary 缺失 → PARTIAL。

### 3.10 Canonical hash / InputBinder

- 源码原始 UTF-8 字节，不格式化；
- JSON key 排序、固定分隔、换行归一、NFC、`None`/空字符串、用例顺序、case_id；
- 域前缀；
- InputBinder 只支持参数名/位置-only/尾部默认值/LeetCode class/self；
- keyword-only/*args/**kwargs/stdin/缺参/多 key 明确失败；
- `by_position` 必须教师确认；
- 不猜测。

### 3.11 质量判定

- FULL：core + auxiliary 全命中；
- PARTIAL：core 全命中，auxiliary 缺失；
- GENERIC：任一 core 缺失；**语义步骤 withholds，只播放 L0**；
- NONE：无 trace/无可播放步骤；
- `CaseRunStatus` 与 `SemanticQuality` 独立；
- 不允许把 GENERIC/PARTIAL 显示成“完整算法演示”。

### 3.12 最终交叉检查（12 项）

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

## 4. 修改的文件

- `docs/architecture/M7_ARCHITECTURE.md`
- `docs/architecture/M7_IMPLEMENTATION_PLAN.md`
- `docs/architecture/M7_ARCHITECTURE_DECISIONS.md`
- `docs/reports/M7_PRE_IMPLEMENTATION_REVIEW.md`（补充“最终修订”指针）
- `docs/reports/M7_FINAL_DOCUMENT_REVIEW.md`（本文件）

本轮没有修改任何应用代码。

## 5. 仍然存在的风险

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

## 6. 尚未验证的假设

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

## 7. 结论

### 7.1 选择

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

### 7.2 M7-1 第一批具体任务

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

### 7.3 M7-1 不应提前实现

- LLM 分析；
- 组件匹配/VisualPlan；
- SemanticPlan 解释器/播放集成；
- 分项审核 UI；
- 运行集成；
- 浏览器 E2E；
- 4B/4C/4D。

### 7.4 M7-4A 硬性通过条件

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

### 7.5 4A 失败时必须停止

- 停止 4B/4C/4D；
- 停止 M7-5 语义路径；
- 不写 PatternPlanSynthesizer/LLMPlanProposer；
- 不用单元测试绕过 4A-2；
- 回到证据契约/投影/协议修订，重新评审。

本轮到此停止，不进入 M7-1 编码。
