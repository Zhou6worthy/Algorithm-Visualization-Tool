# M7 实施报告（M7-1 / M7-2 / M7-3）

> 对应任务：`C:\Users\40497\Desktop\M7.md`（仓库外任务文件）与 M7 架构/计划/ADR（最终审查过程记录见 `docs/archive/M7_DESIGN_REVIEWS.md`）。  
> 本轮完成 M7-1、M7-2、M7-3 的实际代码与测试；未实现 M7-4/4A、M7-5、M7-6、M7-7。  
> 未修改 `.env`、API Key、历史运行数据或 M1～M6 既有测试基线。

## 1. 实际完成的功能

1. **M7-1 分析协议与基础设施**
   - 新增 `algoviz/protocol/analysis.py`：`AnalysisStatus / AnalysisSource / StructureKind / VariableRole / AdapterDecision / Criticality / SemanticQuality / SemanticGapKind / ReviewDecision`、`CodeFeatures`、`AlgorithmAnalysis`、`ComponentMatch / VisualPlanProposal`、五类投影 + `CustomState / CustomProjection`、`SemanticRule / SemanticPlan / SemanticRunReport`、`AnalysisValidation / SectionReview / AnalysisReview / AnalysisSnapshot / AnalysisBundle`。
   - 协议扩展：`VisualKind.CUSTOM`、`VisualState.custom`（`CustomState`）、`SemanticKind.STACK_PUSH/STACK_POP/SET_ADD/SET_REMOVE/RANGE_UPDATE`（旧 trace 不受影响）。
   - `CanonicalHasher`：源码原始字节 SHA-256；JSON 稳定规范化 + 域前缀。
   - `InputBinder`：参数名/位置-only/尾部默认值/LeetCode 类方法；keyword-only、`*args`、`**kwargs`、stdin、缺参、多 key 明确 unsupported/ERROR，不猜测。
   - `CodeFeatureAnalyzer`：签名、读写、下标、循环/分支、调用、递归、容器候选、绑定候选。
   - 静态 `AlgorithmAnalyzer`：无 LLM 也能产出低置信度草案。
   - `AnalysisStore`：`analyses` / `analysis_events` 表 + `runs` 追溯列迁移。
   - Feature flag `ALGOVIZ_M7_ANALYSIS`（默认 off）。

2. **M7-2 AI 算法分析与分项审核 API**
   - `AnalysisService`（创建/编辑/重分析，revision/hash/stale）。
   - `AnalysisReviewService`（分项审核 + 整体确认 + stale/outdated/revision 校验）。
   - LLM 分析（`AIClient.chat_json`，严格 JSON + `AnalysisValidator` 校验，非法即回退静态）。
   - API：`POST /projects/{id}/analyses`、`GET`、`PUT`、`POST /sections/{section}/review`、`POST /confirm`、`POST /reject`、`POST /visual-plan`。

3. **M7-3 组件匹配与 VisualPlan 生成**
   - `ComponentMatcher`（确定性匹配，`visual_intent` 仅作提示）。
   - `LayoutTemplateRegistry` + `ComponentCombinationValidator`（能力目录元数据驱动：`exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`）。
   - 能力目录补充组合元数据，前端类型与生成文件同步。

## 2. 新增 / 修改的核心文件

### 新增（后端）

```text
algoviz/protocol/analysis.py
algoviz/analysis/__init__.py
algoviz/analysis/canonical.py
algoviz/analysis/input_binder.py
algoviz/analysis/code_features.py
algoviz/analysis/analyzer.py
algoviz/analysis/prompts.py
algoviz/analysis/validator.py
algoviz/analysis/store.py
algoviz/analysis/service.py
algoviz/analysis/review.py
algoviz/analysis/matcher.py
algoviz/analysis/layout_templates.py
algoviz/analysis/combination.py
algoviz/workbench/analysis_api.py
```

### 修改（后端）

```text
algoviz/protocol/events.py      # VisualKind.CUSTOM + CustomState + VisualState.custom
algoviz/protocol/execution.py   # SemanticKind 扩展
algoviz/protocol/__init__.py    # 导出新模型
algoviz/components/capabilities.py # 组合元数据
algoviz/config.py               # ALGOVIZ_M7_ANALYSIS
algoviz/api/app.py              # 接入分析 store/service/review/router
```

### 新增 / 修改（前端）

```text
frontend/src/types.ts                          # CustomState / VisualState.custom / ComponentCapability 元数据
frontend/src/components/state.ts               # requiredBlock("custom")
frontend/src/components/CustomView.vue         # custom.note 读取 fallback
frontend/src/generated/component-capabilities.ts  # 重新生成
```

### 测试

```text
tests/test_m7_models.py
tests/test_m7_canonical.py
tests/test_m7_input_binder.py
tests/test_m7_code_features.py
tests/test_m7_store.py
tests/test_m7_llm_analysis.py
tests/test_m7_matcher.py
tests/test_m7_combination.py
tests/test_m7_analysis_api.py
```

## 3. 各模块调用关系

```text
HTTP（algoviz/workbench/analysis_api.py）
  → AnalysisService（algoviz/analysis/service.py）
       ├─ CodeFeatureAnalyzer（code_features.py）
       ├─ InputBinder（input_binder.py）
       ├─ CanonicalHasher（canonical.py）
       ├─ AlgorithmAnalyzer（analyzer.py）
       │     ├─ AIClient.chat_json（ai/client.py）
       │     └─ AnalysisValidator（validator.py）
       └─ ComponentMatcher（matcher.py）
             ├─ ComponentCapabilityRegistry（components/capabilities.py）
             ├─ LayoutTemplateRegistry（layout_templates.py）
             └─ ComponentCombinationValidator（combination.py）
  → AnalysisStore（store.py，读写 analyses / analysis_events）

HTTP（sections/confirm/reject）
  → AnalysisReviewService（review.py）→ AnalysisStore
```

`AnalysisService` 不审核、不运行；`AnalysisReviewService` 不分析、不执行；`AnalysisStore` 只做持久化；`analysis_api.py` 只做 HTTP 映射。

## 4. 数据结构和协议变化

- `VisualState` 新增可选 `custom: CustomState | None`；`VisualKind` 新增 `CUSTOM`；旧 trace 不需要迁移。
- `SemanticKind` 新增 `STACK_PUSH/STACK_POP/SET_ADD/SET_REMOVE/RANGE_UPDATE`。
- `ComponentCapability` 新增可选 `exclusive_group / required_inputs / compatible_components / projection_sources / composition_constraints`。
- 新增 `analyses`、`analysis_events` 表；`runs` 新增 6 个可选追溯列（`analysis_id / analysis_revision / analysis_hash / analysis_snapshot_hash / visual_plan_hash / semantic_plan_hash`）。
- 数据库仍为同一个 `workbench.sqlite3`；所有新表 `IF NOT EXISTS`，旧数据可读。

## 5. AI 分析的真实运行结果

本轮用真实 DeepSeek 客户端对「有效括号」做了分析（`use_llm=True`）：

```text
source: hybrid
family: stack
confidence: 0.97
structures: string(s) + stack(stack) + map(pairs)
operations: compare / stack_push / compare / hash_lookup / compare / return / stack_pop / return
llm_usage: {status: used, calls: 1}
```

说明：

- 首次调用出现 `finish_reason=length`（截断），`AIClient` 自动按文档要求重试扩 token；
- 早期一次真实调用返回了非法 `evidence.kind`（模型自造 `input_binding`），被严格 schema 拒绝并回退静态草案——这验证了“LLM 非法 JSON → 安全降级”路径；
- 收紧提示词中的枚举后，真实调用返回了合法 HYBRID 结果（如上）。
- LLM 路径另以 fake client 单测覆盖（合法/非法/关闭/None 四条路径）。

## 6. VisualPlan 的真实生成结果

对「有效括号」的静态 + 匹配结果：

```text
layout_template: structure_full_code
fallback: false
components: code + variables + operation + string(main) + stack(aux)
deselected: hash_map（pairs 映射表因有限布局槽位不足被丢弃并给出 warning）
```

对「无结构代码」（如 `def inc(x): return x+1`）走 L0 fallback：

```text
layout_template: fallback_code_vars
components: code + variables + operation + custom
```

## 7. 测试命令与结果

```text
# 后端全量（新增 + 回归）
python -m pytest -q --basetemp='D:\work\算法可视化工具\_pytest_m7full' -p no:cacheprovider
→ 188 tests collected, 全绿（0 failed / 0 errors）

# 前端单元测试
npm run test:unit
→ 30 passed

# TypeScript 类型检查
npm run typecheck
→ 通过

# 前端生产构建
npm run build
→ 构建成功

# M6 浏览器回归
python scripts/m6_browser_check.py
→ 38 checks passed

# M5 浏览器回归
python scripts/m5_browser_check.py
→ 27 checks passed（browser_errors 为空）
```

失败项：无。  
（历史存在的 `pydub.audioop` DeprecationWarning 与 `TestCasePayload` 的 PytestCollectionWarning 属既有告警，不影响结果。）

## 8. 尚未完成的功能与技术风险

尚未完成（按计划属后续阶段）：

- M7-4A 语义证据验证与播放器集成（`PlanInterpreter` / `ProjectionPlan` / `PlanTraceAdapter` 尚未实现）；
- M7-5 分析运行集成（`AnalysisRunService` 未实现；`runs` 追溯列已迁移但未写入）；
- M7-6 浏览器 E2E / 安全回归；
- M7-7 AI 测试用例建议（明确推迟 M8）；
- 前端分析面板 / 审核 UI（`AnalysisPanel.vue` 等未实现，本轮为后端能力 + 协议）。

技术风险：

1. LLM 输出仍可能因 token 截断或枚举幻觉而回退静态（已有安全降级，但准确率依赖提示词与模型）。
2. `SetState.items` 为字符串；混合类型集合投影可能碰撞（M7-4C 需处理）。
3. 有限布局模板最多一个主结构 + 一个辅助结构，超出会被丢弃（已给出明确原因）。
4. `InputBinder` 不支持 keyword-only/`*args`/`**kwargs`（文档明确不支持，非缺陷）。
5. `runs` 追溯列已迁移但 M7-5 前不会被写入，避免与旧 run 路径冲突。

## 9. M7-4A 是否具备开始条件

**具备。** M7-4A 的前置依赖已就绪：

- `SemanticPlan / SemanticRule / Projection / SemanticKind` 协议已冻结；
- `SemanticPlanValidator`（映射表校验）已实现；
- `InputBinder` 支持 Valid Parentheses 的 `def is_valid(s)` + `{"s": "..."}`；
- 真实执行链路（`M1Executor.run_function` + `ProfileCaseRunner`）保持不变，可插入手写 plan；
- `StringView / StackView / Variables / CodeView / OperationBanner` 与 `MissingDataView` 已在 M6 就绪；
- 4A 硬门槛（4A-1 语义证据 + 4A-2 播放集成）仍按文档执行，不因 M7-1..3 完成而提前跳过。

下一步应先实现 4A-1（手写 Valid Parentheses `SemanticPlan` + `PlanInterpreter` + `ProjectionPlan` + `PlanTraceAdapter`），通过后再进入 4A-2。
