# M7 预实施审查修订报告

> 对应审查意见：M7 实施计划独立审查。  
> 本轮只修订架构、实施计划、决策记录，并新增本报告；**未开始 M7 编码**。  
> 未修改 `.env`、数据库、历史输出或用户原始数据。  
> **后续修订**：最终一轮一致性修订见 `M7_FINAL_DOCUMENT_REVIEW.md`；若两文冲突，以最终审查报告和当前架构/计划/ADR 为准。

## 1. 本轮工作方式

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

## 2. 真实代码核对结果

### 2.1 执行事件与 locals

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

### 2.2 SetView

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

### 2.3 执行/输入支持范围

依据 `python_adapter.py` / `harness.py`：

- 支持 `function` / `leetcode_class`；
- `stdin` 被显式拒绝；
- `M1Executor.run_function` 只传位置参数 `args`，没有 `kwargs`；
- `*args`/`**kwargs`/keyword-only 目前没有安全绑定路径；
- `harness._resolve_callable` 对类会 `cls()` 实例化，再调用方法。

## 3. 审查意见逐项处理

### 3.1 SemanticPlan 证据链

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

### 3.2 语义计划部分失败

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

### 3.3 分析快照与版本管理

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

### 3.4 L0 兜底边界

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

### 3.5 M7-4A 最小原型

**审查意见**：先人工编写最小 SemanticPlan JSON，先验证 Valid Parentheses，通过后再 PatternSynthesizer 和 Longest Substring，LLM 更后。

**是否采纳**：**完全采纳**。

**修改内容**：

- `M7_IMPLEMENTATION_PLAN.md`
  - 阶段表加入 M7-4A/B/C/D；
  - 7 节新增 M7-4A 详细范围、10 条验证、硬门槛；
  - M7-4B/C/D 明确顺序；
  - 测试新增 `test_m7_4a_prototype.py`；
  - 4A 边界用例当时扩展为 10 组；最终修订统一为 11 组，并拆分 4A-1/4A-2，见 `M7_FINAL_DOCUMENT_REVIEW.md`；
  - 4A 不通过 → 停止。
- `M7_ARCHITECTURE_DECISIONS.md`
  - 新增 ADR-013：4A 是语义层硬门槛。
- `M7_ARCHITECTURE.md`
  - 8.6/17 引用 4A 的门槛。

**真实代码依据**：现有 `M1Executor` 可插入自定义 semantic/trace_adapter；`StackView`/`StringView` 已存在；`PythonTraceCollector` 的 line before/after 正好可用于 stack append/pop。

**尚未解决的风险**：

- 4A 可能证明 `locals_after` 对某些 stack 操作不足；
- 若不足，必须先修订协议/计划，再继续；不能带病进入 4B。

### 3.6 SetView 能力缺口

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

### 3.7 AST 事实、算法推断、执行语义证据是否分层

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

### 3.8 InputBinder 支持范围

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

### 3.9 ComponentMatcher 组合约束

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

### 3.10 AlgorithmAnalysis 和 SemanticPlan 分别审核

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

### 3.11 Feature flag 是否影响旧流程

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

### 3.12 两个试点的边界用例

**是否采纳**：**采纳并扩展**。

**修改内容**：

- `M7_IMPLEMENTATION_PLAN.md` 15.1/15.2 增加：
  - Valid Parentheses：`""`、`"("`、`")"`、`"((("`、`"([{}])"`、`"abc"`；
  - Longest Substring：`""`、`"a"`、`"au"`、`"abba"`、`"dvdf"`、`"tmmzuxt"`、`" "`。
- 4A 只做 Valid Parentheses，4C 才做 Longest Substring。

**尚未解决的风险**：

- 边界用例的 expected output 必须由用户/教师确认；
- 空格/Unicode 输入需要 SafeSerializer/前端显示验证。

## 4. 修改了哪些文档/章节

### 4.1 `M7_ARCHITECTURE.md`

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

### 4.2 `M7_IMPLEMENTATION_PLAN.md`

- 阶段总览：拆出 M7-4A/B/C/D。
- 新增 0 节“审查修订摘要”。
- M7-2：完整快照、stale、分项审核。
- M7-3：组合约束、SetView、combination.py。
- M7-4：4A 详细门槛；4B/4C/4D 顺序；证据契约；SemanticRunReport。
- M7-5：Run 追溯字段、每 case semantic report。
- M7-6：stale/分项/quality/feature flag/SetView 浏览器测试。
- 测试/文件/依赖/试点边界用例更新。

### 4.3 `M7_ARCHITECTURE_DECISIONS.md`

- ADR-003：证据链限制、部分失败、4A 门槛。
- ADR-006：完整快照、不可变确认、Run 追溯。
- ADR-009：L0 边界修正。
- ADR-012：SetView 真实组件。
- ADR-013：4A 硬门槛。
- 决策汇总更新。

## 5. 是否新增了不必要的抽象层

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

## 6. 尚未解决的风险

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

## 7. 结论

### 7.1 是否具备开始 M7-1 的条件？

**有条件具备。**  
M7-1 的范围是协议、CodeFeatureAnalyzer、AnalysisStore、静态草案；这些不依赖 LLM/语义计划，当前架构和证据审计已足够支撑。  
条件：

- 教师确认修订后的架构与 ADR；
- 保持 feature flag 默认关闭；
- 不修改 M1～M6 执行链路；
- 先写模型/存储/静态分析测试，再进入 M7-2。

### 7.2 M7-4A 最小原型的前置条件是否明确？

**明确。**

- 只做 Valid Parentheses；
- 只用手写 `SemanticPlan` JSON；
- 只用真实执行；
- 只用 `StringView + StackView + Variables + CodeView + OperationBanner`；
- 验证 `call` 无 after、`line` after 确认、stack push/pop、return、损坏/缺失时 generic/ERROR；
- 现有播放器可播放；
- 4A 不通过，禁止进入 4B/4C/4D。

### 7.3 是否存在尚未解决的阻塞问题？

**没有立即阻塞 M7-1 的问题。**  
但存在一个明确的**语义层 go/no-go 门槛**：

> M7-4A 是否能用现有 `locals_before/after` 正确还原 Valid Parentheses 的栈状态。

如果 4A 失败，M7-4B/4C/4D 必须停止，先修订证据/协议；不能在假设上继续写 PatternSynthesizer 或 LLMPlanProposer。

### 7.4 下一步

建议教师审核：

1. 是否批准开始 M7-1；
2. 是否接受 M7-4A 作为硬门槛；
3. 是否接受 L0/L1/L2 范围与 L3 推迟；
4. 是否接受分项审核/不可变快照/Feature flag；
5. 是否确认 SetView 现状（已存在）与 set 操作扩展方向。

本轮到此停止，不进入 M7-1 编码。

> 最终一致性审查后的结论调整为 **B：可以开始 M7-1，但存在必须在 M7-1 内解决的前置问题**。详见 `M7_FINAL_DOCUMENT_REVIEW.md`。
