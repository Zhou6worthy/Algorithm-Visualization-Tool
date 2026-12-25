# AlgoViz 项目交接文档

> 生成时间：2026-12-25  
> 当前里程碑：M7-1 / M7-2 / M7-3 已完成（M7 半程），M7-4A 是下一个硬门槛。  
> 本文是唯一的总览入口，细节以各里程碑报告为准（见文末索引）。

## 一、项目是什么

**AI 算法课堂备课与演示辅助工具**。教师输入算法题目、Python 源码和多个测试用例，系统通过静态分析、AI 分析、组件匹配和**真实代码执行**，生成可审核、可播放的算法可视化方案。

不可动摇的四条安全底线（贯穿 M1～M7 所有设计）：

1. **AI 不得伪造执行结果**——`AnimationTrace` 只能来自真实代码执行（`ExecutionTrace`）；
2. **AI 不得生成并执行代码**——LLM 只输出受限 JSON（分析结果/语义计划），从不输出 Vue/Python 可执行代码；
3. **教师保留最终控制权**——分析结果按阶段分项审核（analysis / visual_plan / semantic_plan），全部确认后才能执行；
4. **不支持的算法明确降级**——L0 代码级演示或明确报错，绝不生成"看似正确的动画"。

## 二、技术栈与运行环境

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12（`.venv`），FastAPI，Pydantic 2（`extra="forbid"` 严格模式） |
| 前端 | Vue 3 + TypeScript + Vite（`frontend/`），Vitest |
| 存储 | SQLite（`output/workbench.sqlite3`，所有表 `IF NOT EXISTS`） |
| 执行 | 本地子进程 + `sys.settrace` 追踪（`LocalSandbox`，**非安全沙箱**） |
| 渲染 | Manim + FFmpeg（M2 教学视频链路） |
| 语音 | Edge TTS |
| AI | DeepSeek（OpenAI 兼容 `AIClient.chat_json`，严格 JSON + 截断重试 + 降级） |

### Windows 环境注意事项（踩过的坑，必须遵守）

- **pytest**：临时目录在系统盘会报 `WinError 5`，必须用 `--basetemp='D:\work\算法可视化工具\_pytest_xxx' -p no:cacheprovider`；
- **前端命令**：系统默认 Node v10 太旧，必须用 `D:\Program_Files_\nvm\v24.19.0` 下的 node/npm（PATH 前置）；
- **Vite build**：esbuild 会报 Access denied，需先建 `D:\work\esbuild_tmp` 并设 `TEMP/TMP` 指向它；
- **浏览器检查**：Edge 子进程低完整性级导致 CDP 超时，测试脚本已带 `--no-sandbox --disable-gpu-sandbox`；脚本自身用完会留 `algoviz_m5_edge_*` 临时目录，跑完要清理；
- **`.env` 含真实 DeepSeek API Key**：禁止打印、复制、修改或提交；所有 M7 设计已确保 Key 不进 trace/日志/分析 JSON。

## 三、当前进度总览

```text
M1 ✅ 真实执行追踪           （ExecutionTrace / PythonTraceCollector / 证据契约）
M2 ✅ 教学视频生成           （Two Sum 教学计划 / HTML / MP4）
M3 ✅ 视觉协议 v0.1/v0.2     （VisualPlan / ComponentSpec / LayoutBox / Manim 组件）
M4 ✅ 工作台                 （FastAPI + SQLite + Vue，项目/用例/运行/后台线程）
M5 ✅ 双算法闭环             （Two Sum + Binary Search Profile / 多用例 / 课堂播放）
M6 ✅ 视觉协议 v2 + 组件体系 （27 个能力目录 kind / 27 个 Vue 组件 / 能力 API / 组件实验室）
M7 🔶 AI 自动分析与可视化生成
     M7-0  ✅ 架构审计与文档冻结
     M7-1  ✅ 分析协议 / CanonicalHasher / InputBinder / CodeFeatures / AnalysisStore / feature flag
     M7-2  ✅ LLM 分析 + 校验 + 分项审核 API
     M7-3  ✅ 组件匹配 + VisualPlan 生成 + 组合校验
     M7-4A ⬜ 手写 SemanticPlan 语义证据验证（4A-1）+ 播放集成（4A-2）  ← 下一个硬门槛
     M7-4B ⬜ PatternPlanSynthesizer（stack/array/hash）
     M7-4C ⬜ Longest Substring（two pointers/sliding window/set）
     M7-4D ⬜ LLMPlanProposer（可选增强，默认关闭，不参与验收）
     M7-5  ⬜ 分析运行集成（确认后真实执行 + Run 追溯）
     M7-6  ⬜ 浏览器 E2E / 安全 / 回归 / 文档
     M7-7  ⬜ AI 测试用例建议（已决定推迟到 M8）
M8+  ⬜ 未规划（L3 树/图/DP 自动投影、L4 递归调用栈、测试用例建议、多语言等）
```

### 当前测试基线（2026-12-25 实测）

| 检查项 | 结果 |
|---|---|
| 后端 pytest（含 9 个新 M7 测试文件） | **188 collected，全绿** |
| 前端 Vitest | **30 passed** |
| TypeScript 类型检查（vue-tsc） | 通过 |
| 前端生产构建（vite build） | 通过 |
| M6 浏览器检查（38 项） | 全过，0 JS 错误 |
| M5 浏览器检查（27 项） | 全过，0 JS 错误 |
| 真实 DeepSeek 分析（有效括号） | `family=stack, confidence=0.97, source=hybrid` |

### ⚠️ 重要的仓库状态事实

**整个 M6 + M7 产出目前全部未提交 Git。** 仓库只有一个早期提交 `fb70990`，工作树里有约 87 项改动/未跟踪文件（M6 组件体系 + M7 全部代码 + 全部文档）。接手后第一件事建议是分批提交（先 `algoviz/` 协议与组件，再 `frontend/`，再 `docs/`），保持可回滚。

## 四、已完成工作明细

### M1：真实执行追踪（地基）

- `M1Executor.run_function`：通用执行入口，**算法语义由调用方注入**（`semantic` + `trace_adapter` 参数）——这是 M7 插入动态语义计划的现成扩展点；
- `PythonTraceCollector`：`sys.settrace` 收集 `call/line/return/exception` 事件 + locals 快照；
- `SafeSerializer`：locals 截断/序列化边界（最多 50 key、set 转排序列表、dict 键字符串化、自定义对象 unsupported）；
- `validate_execution`：事件连续性 / source hash / 终态 / 证据 ID / 返回值一致性。

**执行证据契约（M7 文档 2.7 节固化，SemanticPlan 的硬约束）**：
- `call` 事件只有 `locals_before`，**没有 after**；
- `line` 事件的 `locals_after` 由**同 frame 下一个事件**补写；
- `return/exception` 的 before == after，`changed` 为空；
- `BranchArc` 是 AST 行号推断，不是运行时分支 ID。

### M2～M5：教学链路与工作台

- M2：Two Sum 教学视频（Manim + TTS + FFmpeg）；
- M3：视觉协议 0.1/0.2（组件/槽位/归一化布局）；M3-3～M3-8：多组件、装配、多用例、播放、提示、课堂 deck；
- M4：工作台（项目/题目/用例/运行 CRUD、后台执行线程、快照式 run）；
- M5：Two Sum + Binary Search 双 `AlgorithmProfile`（`semantic_factory` + `trace_adapter_factory` 闭包模式——M7 的 `DynamicAlgorithmProfile` 要复用同一接口）、课堂播放器、刷新恢复。

### M6：视觉协议 v2 + 组件能力体系

- **27 个机器可读 `ComponentCapability`**（`algoviz/components/capabilities.py`，唯一来源）；
- **27 个 Vue 组件 kind**（`frontend/src/components/registry.ts`），两侧由测试强制一致；
- `VisualHost` + `MissingDataView`（缺数据显式降级）+ `UnknownView`（未知 kind 显式报错）；
- `GET /api/v1/components` 能力 API + 组件实验室页面（`/components`）；
- 协议示例明确标注"非真实执行"（sample-warning）；
- 前端能力目录由 `scripts/export_component_capabilities.py` 生成 `frontend/src/generated/component-capabilities.ts`（改后端目录后必须重新生成，测试会校验一致性）。

### M7-1/2/3：AI 分析链路（本轮新完成，全部真实实现）

**新增 13 个后端模块**（`algoviz/analysis/` + `algoviz/protocol/analysis.py` + `algoviz/workbench/analysis_api.py`）：

| 模块 | 职责（严格单一） |
|---|---|
| `protocol/analysis.py` | 全部 M7 协议模型（`AlgorithmAnalysis/CodeFeatures/SemanticPlan/AnalysisBundle/SectionReview/...`） |
| `analysis/canonical.py` | `CanonicalHasher`：源码原始字节 SHA-256；JSON 稳定规范化 + 域前缀 |
| `analysis/input_binder.py` | 参数绑定；不支持场景明确报错（keyword-only/`*args`/`**kwargs`/stdin/缺参/多 key） |
| `analysis/code_features.py` | AST 事实：签名/读写/下标/循环分支/调用/递归/容器候选 |
| `analysis/analyzer.py` | 静态 + LLM 混合分析；LLM 非法输出回退静态 |
| `analysis/prompts.py` | M7 提示词（"代码是数据"；严格 JSON schema） |
| `analysis/validator.py` | `AnalysisValidator`（变量/行号/枚举/组件 kind 交叉校验）+ `SemanticPlanValidator`（映射表校验） |
| `analysis/store.py` | `analyses/analysis_events` 表 + `runs` 追溯列迁移（`PRAGMA table_info` 检查后 ALTER） |
| `analysis/service.py` | `AnalysisService`：创建/编辑/重分析/revision/hash/stale；不审核不运行 |
| `analysis/review.py` | `AnalysisReviewService`：分项审核/整体确认/stale-outdated 校验 |
| `analysis/matcher.py` | `ComponentMatcher`：确定性组件选择（LLM 只给 visual_intent 提示） |
| `analysis/layout_templates.py` | 6 个有限布局模板（不做自动布局引擎） |
| `analysis/combination.py` | `ComponentCombinationValidator`：能力目录元数据驱动，不按组件名硬编码 |

**协议扩展（全部可选字段，旧 trace 不迁移）**：
- `VisualKind.CUSTOM` + `VisualState.custom`（`CustomState`：L0 代码级演示的主状态，复用现有 `CustomView`）；
- `SemanticKind.STACK_PUSH/STACK_POP/SET_ADD/SET_REMOVE/RANGE_UPDATE`；
- `ComponentCapability` 新增 5 个可选组合元数据字段。

**API（前缀 `/api/v1/workbench`，feature flag `ALGOVIZ_M7_ANALYSIS` 默认 off，off 时 404）**：
```text
POST /projects/{id}/analyses          创建分析（静态+可选LLM）
POST /analyses/{id}/visual-plan       生成 VisualPlan
POST /analyses/{id}/sections/{section}/review   分项审核（analysis/visual_plan/semantic_plan）
POST /analyses/{id}/confirm           整体确认
POST /analyses/{id}/reject            拒绝
PUT  /analyses/{id}                   教师编辑（revision 乐观锁）
```

**分项审核生命周期（M7 核心机制）**：
- M7-2 只能审核 analysis；M7-3 生成 VisualPlan 后才能审核 visual_plan；M7-4A 产出 SemanticPlan 后才能审核 semantic_plan；越级返回 `409 section_not_available`；
- 输入变化（源码/题目/用例/入口/绑定）→ `stale`（409 analysis_stale）；
- 输入没变但内容/revision 变了 → `outdated`；
- L0 路径 `required_sections=[analysis, visual_plan]`，semantic_plan 为 not_applicable；L1/L2 三项全要确认；
- 确认后的快照/哈希不可静默覆盖，编辑产生新 revision。

**已实测验证的关键路径**：
- 真实 DeepSeek 调用成功（有效括号 → stack 家族，confidence 0.97，hybrid）；
- 真实调用中出现过两类失败并被安全拦截：token 截断（自动扩 token 重试）、LLM 自造非法枚举值（严格 schema 拒绝 → 回退静态草案）——降级路径是实测过的，不是纸面设计；
- VisualPlan 真实生成：有效括号 → `code+variables+operation+string(main)+stack(aux)`，`pairs` 哈希表因有限布局槽位不足被显式丢弃并给 warning（不静默保留）；
- 无结构代码 → L0 fallback（`fallback_code_vars` 模板 + custom 组件）。

## 五、M7 核心设计决策（接手必读）

这些在 `M7_ARCHITECTURE_DECISIONS.md`（ADR-001～017）有完整论证，这里只列结论：

1. **分析 = AST 事实 + LLM 解释 + 确定性校验**；LLM 不能修改 AST 事实；
2. **组件匹配 = 确定性 Matcher**，LLM 只提供 `visual_intent`；组件只能选目录中 `implemented=True` 的 kind；
3. **语义优先级**：现有 Two Sum/Binary Search adapter > 手写 SemanticPlan（4A）> 模式合成（4B/4C）> LLM 计划（4D，增强）> L0 兜底；
4. **真实执行是唯一轨迹来源**：分析阶段不执行代码，执行阶段不调 LLM；
5. **质量分级**：`FULL`（core+auxiliary 全命中）/ `PARTIAL`（core 全命中、auxiliary 缺失）/ `GENERIC`（任一 core 缺失→**语义步骤整体扣留，只播 L0**）/ `NONE`（无有效 trace）；
6. **M7-4A 是硬门槛**：4A-1（语义证据）+ 4A-2（真实 Edge 播放器集成）都通过才能进 4B；失败必须停下修协议，不许绕过；
7. **阶段依赖以证据门槛为准**：4A-1 只依赖 M7-1（可并行开发）；M7-5 不依赖 4D；
8. **SemanticKind/StepType 分层**：语义层 `STACK_PUSH` → 播放层 `PUSH`；`SET_ADD→INSERT`、`SET_REMOVE→DELETE` 是分层不是重复；映射表固定，`SemanticPlanValidator` 拒绝任意映射；
9. **组合约束由能力目录元数据驱动**，不在 Matcher 里写组件名分支；
10. **协议演进只加可选字段**，旧 JSON/旧库/旧 API 全兼容。

## 六、未来工作方向

### 最近：M7-4A（下一个动作，硬门槛）

**前置条件已全部就绪**（协议冻结、`SemanticPlanValidator`、`InputBinder` 支持有效括号、真实执行链路可插、`StringView/StackView/Variables/CodeView/OperationBanner/MissingDataView` 都在）。

**4A-1 语义证据（只依赖 M7-1，可立即开始）**：
- 实现 `algoviz/analysis/plan_interpreter.py`（`SemanticPlan` + 真实事件 → `SemanticOperation[]`，接口与 `TwoSumSemanticTracer.analyze(generic, static, context)` 一致，可直接插进 `M1Executor.run_function`）；
- 实现 `algoviz/analysis/projection.py`（before/after locals → `VisualState`）；
- 实现 `algoviz/analysis/trace_planner.py`（`ExecutionTrace` + plan → `AnimationTrace`，遵守证据契约：after 只能来自 `after_event_id` 同 frame 下一事件，绝不跨 frame、不从 call 读 after）；
- 手写 `tests/fixtures/m7/valid_parentheses_semantic_plan.json`（`source="teacher"`，只用 `STACK_PUSH/STACK_POP/COMPARE/RETURN`）；
- 11 组统一用例 `tests/fixtures/m7/valid_parentheses_cases.json`（含 `"abc"→False`，示例代码用修正版——非括号字符走 else 分支返回 False，否则 `pairs[ch]` 会 KeyError）；
- 验收：0 core gap、每步 before/after 与事件一致、core 缺失时 withholds 语义步骤只播 L0。

**4A-2 播放集成（依赖 M7-3，必须真实 Edge 浏览器，不能用单测绕过）**：
- 用审核确认后的 VisualPlan + 现有 Vue 播放器播放真实 trace；
- 验收：五组件真实渲染、缺 stack 显示 `MissingDataView`、刷新可恢复。

**失败时必须停止 4B/4C/4D 和 M7-5 语义路径，回证据契约/投影/协议修订。**

### 中期：M7-4B → 4C → M7-5 → M7-6

- **4B**：`PatternPlanSynthesizer`，只做 stack/array/hash 三类模式（**queue 明确不做**，M6 有 QueueView ≠ M7 承诺队列语义；`QUEUE_ENQUEUE/DEQUEUE` 不加入 SemanticKind）；
- **4C**：Longest Substring（two pointers/sliding window/set；set 差异用 before/after 集合差，不依赖排序列表推断插入顺序；`SetState.items` 是字符串，混合类型碰撞要记 gap）；
- **M7-5**：`workbench/analysis_run_service.py`（`AnalysisRunService`：确认校验 → `DynamicAlgorithmProfile` → 复用 `ProfileCaseRunner` 真实执行 → 写 Run 追溯字段 + 每 case `SemanticRunReport`）；注意 **不创建** `workbench/analysis_service.py`（架构文档明确禁止，避免双 AnalysisService）；
- **M7-6**：浏览器 E2E（分项审核/stale/outdated/GENERIC 徽标/feature flag off 回归）、提示注入测试、全量回归。

### 远期：M8+

- L3 树/图/DP/链表自动投影（实验性）、L4 递归调用栈；
- AI 测试用例建议（M7-7 已明确推迟，需要正确性 oracle）；
- keyword-only/`**kwargs` 输入绑定（需扩展 M1 执行入口，目前明确 unsupported）；
- 前端分析 UI（`AnalysisPanel/AnalysisReview/ComponentPlanEditor/SemanticPlanReview/EvidenceBadge` 均未实现，本轮只做了后端能力）。

### 已知技术风险（接手者优先评估）

1. **4A 证据是否足够**：`locals_before/after` 对栈 push/pop 是否够用，只有 4A-1 能证明（这是设硬门槛的原因）；
2. core/auxiliary 规则划分靠模式定义，4A/4B fixture 验证前不可靠；
3. `SetState.items` 字符串化在混合类型集合上可能碰撞；
4. LLM 输出仍有截断/枚举幻觉风险（有降级，但准确率依赖提示词维护——改 schema 时记得同步 `prompts.py` 的 SCHEMA_HINT）；
5. 有限布局只有主结构+一个辅助结构，第三个结构组件会被丢弃（有意为之，防止信息过载）；
6. 全部 M6/M7 产出未提交 Git。

## 七、常用命令速查

```powershell
# 后端全量测试（必须用 D 盘 basetemp）
.venv\Scripts\python.exe -m pytest -q --basetemp='D:\work\算法可视化工具\_pytest_run' -p no:cacheprovider

# 前端（必须用 Node 24）
$env:PATH = 'D:\Program_Files_\nvm\v24.19.0;' + $env:PATH
npm run test:unit      # 在 frontend/
npm run typecheck
npm run build          # 需先建 D:\work\esbuild_tmp 并设 TEMP/TMP

# 浏览器回归
.venv\Scripts\python.exe scripts\m6_browser_check.py   # 38 项
.venv\Scripts\python.exe scripts\m5_browser_check.py   # 27 项

# 改了能力目录后必须重新生成前端目录
.venv\Scripts\python.exe scripts\export_component_capabilities.py

# 启动 M7 分析功能（默认关闭）
$env:ALGOVIZ_M7_ANALYSIS = 'on'   # off/未设 = 404，旧流程完全不受影响
```

## 八、文档索引

**M7（当前工作核心）**：
- 架构：`docs/architecture/M7_ARCHITECTURE.md`（2.7 证据契约、5.6.2 映射表、5.7 审核生命周期是必读节）
- 计划：`docs/architecture/M7_IMPLEMENTATION_PLAN.md`（阶段依赖、4A 硬门槛、第 16 节试点用例）
- 决策：`docs/architecture/M7_ARCHITECTURE_DECISIONS.md`（ADR-001～017）
- 报告：`docs/reports/M7_IMPLEMENTATION_REPORT.md`（M7-1/2/3 实施细节）→ `M7_FINAL_DOCUMENT_REVIEW.md`（最终一致性审查，冲突时以它为准）→ `M7_PRE_IMPLEMENTATION_REVIEW.md` → `M7_ARCHITECTURE_REPORT.md`（最旧）

**M1～M6**：`docs/reports/M*_REPORT/IMPLEMENTATION_REPORT.md`、`docs/architecture/M3/M5/M6_*.md`

**总索引**：`docs/README.md`

---

**一句话交接**：M1～M6 是可靠的地基（真实执行 + 27 组件能力体系），M7-1/2/3 让"AI 分析 → 教师分项审核 → 组件方案"链路跑通了；下一步 M7-4A 用手写的有效括号 SemanticPlan 证明"声明式计划 + 真实事件"这条路线成立——成了就铺 4B/4C/M7-5，不成立就回协议层修，绝不在假设上堆代码。
