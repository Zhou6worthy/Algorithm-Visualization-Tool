# M6 实施报告：通用算法可视化组件体系

> 对应任务：`C:\Users\40497\Desktop\m6.md`  
> 实施范围：M6 统一视觉协议、通用组件库、组件能力目录、动态装配、组件实验室、测试与回归。  
> 本轮**没有**新增第三个算法 Profile、算法 Tracer、AI 自动分析、TTS、MP4、Java/C++，也没有把 LocalSandbox 描述为生产级安全沙箱。

## 0. 安全扫描结果（开发前）

先检查了项目中的个人敏感信息，再开始 M6 开发。

### 检查方式

- 检查 Git 跟踪文件、Git 历史、工作区文件；
- 搜索 `sk-...`、`api_key`、`password`、`secret`、GitHub/OpenAI/AWS token 形态；
- 搜索 `C:\Users\...`、邮箱、手机号等个人标识；
- 检查 `.env`、`.env.example`、`.gitignore`、Git remote；
- 检查 `/health` 等运行时接口是否返回完整密钥。

### 结论

| 项目 | 结果 |
|---|---|
| `.env` 是否被 Git 跟踪 | **否**。`.gitignore` 包含 `.env`，`git ls-files` 中没有 `.env` |
| Git 历史是否提交过 `.env` | **否**。`git log --all -- .env` 无记录 |
| 跟踪源码中是否有真实 API Key | **无**。完整 `sk-...` 只出现在未跟踪的 `.env` |
| `.env.example` | Key 为空，只有占位配置 |
| 个人路径/邮箱/手机号 | 跟踪文件中未发现 |
| 测试中的 Key | `tests/test_ai_gui.py` 使用假 Key `sk-abcdef123456`，并断言不会写入响应 |
| 运行时 `/health` | 只返回掩码（首尾少量字符），不返回完整 Key |

当前 `.env` 中确实存在真实 DeepSeek Key，但它**没有被提交**。本次没有读取、复制或写入报告真实 Key。  
生产环境仍建议把 `.env` 权限限制为当前用户，并避免把 `output/`、日志或截图上传到公开仓库。

## 1. 现有架构审查

完整审查见：[M6_ARCHITECTURE_REVIEW.md](../architecture/M6_ARCHITECTURE_REVIEW.md)。

审查结论摘要：

1. `AnimationTrace` 已有 array/tree/graph/matrix/dict/variables，但缺少字符串、链表、栈、队列、集合、调用栈。
2. `VisualPlan` 有组件、槽位、归一化布局，但没有协议版本策略，也没有能力目录。
3. Vue P0 组件的视觉逻辑是通用的，但 props 不统一，`VisualHost` 只做 kind 映射，没有“必要数据”校验。
4. 存在多套相似表达：`VisualKind` / `ComponentKind`、`DictState` / map、`VariableView` / `ClassroomVariable` / `VariableRow`、各结构自己的 pointers。
5. 组件内部**没有**发现 `if algorithm == ...` 或 Two Sum 专属变量；问题主要在装配层和缺失协议。
6. 新增组件需要同时补 Vue Registry、能力目录、CSS slot，但不需要改 `App.vue` 主流程。

## 2. 统一视觉协议 v2

### 2.1 兼容策略

- 保留旧 `Trace` / `AnimationStep` / `VisualState` 字段和语义；
- 只新增可选字段和枚举值，旧 JSON 不需要迁移；
- `VisualPlan.schema_version` 接受 `0.1` 和 `0.2`，新计划默认 `0.2`；
- `ClassroomDeck.schema_version` 保持 `3.8`，未改既有教学协议；
- 旧 18 个 tracer 和 M1/M2/M5 执行链未改。

### 2.2 新增状态块

```text
StringState          value / name / pointers / active_range / matched_indices / pattern
LinkedListNodeState  id / value / next / prev / x / highlighted
LinkedListState      nodes / head / pointers / current / visited / title
StackState           name / items / top / pushed_index / popped_value
QueueState           name / items / front / rear / enqueued_index / dequeued_value / deque
SetState             name / items / lookup_key / lookup_status / highlighted
CallStackFrameState  id / function / line / locals / parent_id
CallStackState       frames
PointerView          name / index / target / label / kind
Annotation           id / target / text / kind
```

`VisualState` 新增可选字段：

```text
string / linked_list / stack / queue / set_state / call_stack
pointers[] / annotations[]
```

`ArrayState` 新增通用高亮：

```text
selected_indices / visited_indices / inactive_indices
```

`VisualKind` 新增：

```text
string / linked_list / stack / queue / set
```

`dict_state` 继续承担 map 语义，没有新增重复的 `MapState`。

### 2.3 操作词汇

`StepType` 在保留旧值的基础上新增：

```text
insert / delete / pointer_move / range_update / dp_update
node_visit / edge_visit / call / return
```

没有引入第二套 operation 枚举；当前操作统一由 `AnimationStep.type + targets + code_line` 表达。

### 2.4 组合状态

`VisualState.kind` 仍表示主结构；其它结构块可以同时存在。例如：

```python
VisualState(
    kind=VisualKind.ARRAY,
    array=ArrayState(...),
    stack=StackState(...),
    queue=QueueState(...),
    dict_state=DictState(...),
)
```

这样“数组 + 栈”“图 + 路径”“数组 + 哈希表”不需要新协议。

## 3. 组件清单与完成状态

### P0：已有组件整理与通用化

| 组件 | 状态 | 本轮实际改动 |
|---|---|---|
| ArrayView | 已实现、已测试 | 支持 `state` / `options`；新增 selected/visited/inactive；保留 step 兼容 |
| HashMapView | 已实现、已测试 | 支持 `state` / `options`；fresh 判定改为基于步骤类型与 before/after diff |
| SearchRangeView | 已实现、已测试 | 支持 `state` / `options`；保留 left/right/mid |
| VariableView | 已实现、已测试 | 同时接受 `ClassroomStepView` 与通用 `VariableRow[]` |
| CodeView | 已实现、已测试 | 新增窗口、行号开关、语言标题、自动滚动 |
| VisualHost | 已实现、已测试 | 统一传入 before/after/step/view/code/options；未知 kind 与缺少数据都有明确状态 |

### P1：常见线性结构

| 组件 | 状态 | 消费数据 |
|---|---|---|
| StringView | 已实现、已测试、浏览器验证 | `state.string` |
| MatrixView | 已实现、已测试、浏览器验证（经 DP） | `state.matrix` |
| LinkedListView | 已实现、已测试、浏览器验证 | `state.linked_list` |
| StackView | 已实现、已测试、浏览器验证 | `state.stack` |
| QueueView | 已实现、已测试、浏览器验证 | `state.queue` |
| DequeView | 已实现、已测试、浏览器验证 | `state.queue` + `deque=true` |
| PointerView | 已实现、已测试、浏览器验证 | `state.pointers`，缺失时从各结构 pointers 派生 |
| OperationBanner | 已实现、已测试、浏览器验证 | `step.type/targets/description` |

### P2：树与图

| 组件 | 状态 | 消费数据 |
|---|---|---|
| BinaryTreeView | 已实现、已测试、真实执行验证 | `state.tree`，自动计算层级布局 |
| TreeView | 已实现（与 BinaryTreeView 共享实现） | `state.tree` |
| HeapView | 已实现、已测试、浏览器验证 | `state.array`，按 i→2i+1/2i+2 布局 |
| GraphView | 已实现、已测试、真实执行验证 | `state.graph` |
| DirectedGraphView | 已实现、已测试 | `GraphView` 的有向图预设 |
| WeightedGraphView | 已实现、已测试、真实执行验证 | `GraphView` 的带权图预设 |

### P3：算法专用表达

| 组件 | 状态 | 消费数据 |
|---|---|---|
| SlidingWindowView | 已实现、已测试、浏览器验证 | `array/string.active_range` + pointers |
| TwoPointersView | 已实现、已测试、浏览器验证 | `array/string.pointers` |
| DPTableView | 已实现、已测试、真实执行验证 | `state.matrix` |
| CallStackView | 已实现、已测试、浏览器验证 | `state.call_stack` |
| RecursionTreeView | 已实现、已测试 | `state.tree` 的递归树预设 |
| PathView | 已实现、已测试、真实执行验证 | `graph.path` 或 `array.found_indices` |

### 兜底

| 组件 | 状态 | 说明 |
|---|---|---|
| CustomView | 已实现、已测试 | CUSTOM 显式 fallback；不渲染伪数据 |
| MissingDataView | 已实现、已测试 | 缺少必要状态时显示原因，不猜测 |
| UnknownView | 已实现、既有 | 未注册 kind 的明确错误 |

**总共 27 个 machine-readable 能力条目，对应 27 个 Vue 组件 kind。**

## 4. ComponentCapability Registry

### 4.1 单一来源

Python：

```text
algoviz/components/capabilities.py
```

模型字段：

```text
component_kind / component_name / category
supported_structures / supported_operations
required_data / optional_data / supported_highlights
layout_requirements / example_usage
protocol_version / description / implemented
```

查询 API：

```text
GET /api/v1/components
GET /api/v1/components?structure=graph
GET /api/v1/components?operation=pointer_move
GET /api/v1/components?category=operation
GET /api/v1/components/{kind}
```

前端生成文件：

```text
frontend/src/generated/component-capabilities.ts
```

由 `scripts/export_component_capabilities.py` 生成；pytest 会校验生成文件与 Python 目录一致，防止两套手写说明漂移。

### 4.2 示例：ArrayView 能力

```json
{
  "component_kind": "array",
  "component_name": "ArrayView",
  "category": "structure",
  "supported_structures": ["array"],
  "supported_operations": [
    "init", "visit", "compare", "swap", "update",
    "found", "pointer_move", "range_update"
  ],
  "required_data": ["state.array.values"],
  "optional_data": [
    "state.array.pointers",
    "state.array.active_range",
    "state.array.found_indices",
    "state.array.selected_indices",
    "state.array.visited_indices",
    "state.array.inactive_indices",
    "state.array.target"
  ],
  "supported_highlights": [
    "active_element", "selected_element", "visited_element",
    "inactive_element", "found_element", "active_range", "pointer"
  ],
  "layout_requirements": {
    "preferred_slot": "array",
    "aspect": "wide",
    "can_share_row": true,
    "min_width_ratio": 0.2
  },
  "example_usage": "ArrayView 读取 VisualState.array，可用于排序、查找、Two Sum、滑动窗口等。",
  "protocol_version": "2.0",
  "implemented": true
}
```

### 4.3 查询示例

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/components?structure=graph
Invoke-RestMethod http://127.0.0.1:8000/api/v1/components?operation=pointer_move
Invoke-RestMethod http://127.0.0.1:8000/api/v1/components/array
```

## 5. 动态装配流程

```text
AlgorithmProfile / 组件实验室 demo
  → VisualPlan(schema_version=0.2, components + slots + options)
  → FastAPI JSON
  → Vue visualComponentRegistry(kind → Vue component)
  → VisualHost
       ├─ 未知 kind → UnknownView
       ├─ 缺少必要数据 → MissingDataView
       └─ 正常 → 组件只读 VisualState / AnimationStep / context
  → 组件组合布局（CSS data-slot）
```

- `VisualHost` 统一传入 `step / view / code / stateBefore / stateAfter / options`；
- `ComponentSpec.options` 只放视觉配置；
- 组件不导入 `ExecutionTrace`、`SemanticOperation`、Two Sum adapter/planner；
- 新增组件只需注册到 Vue Registry + 能力目录 + CSS slot，不需要改 `App.vue` 主流程。

## 6. 组件实验室

新增独立入口：

```text
/components          （FastAPI）
/components.html     （构建产物）
```

前端：

```text
frontend/components.html
frontend/src/gallery-main.ts
frontend/src/GalleryApp.vue
frontend/src/gallery/demos.json
```

### 6.1 演示来源

共 21 个 demo：

- **6 个真实执行 demo**：
  - 冒泡排序（旧 tracer 真实 Trace）
  - 二叉树中序（旧 tracer 真实 Trace）
  - BFS（旧 tracer 真实 Trace）
  - Dijkstra（旧 tracer 真实 Trace）
  - 0-1 背包 DP（旧 tracer 真实 Trace）
  - Two Sum（M2 真实 `animation_events.json`）
- **15 个协议示例 demo**：
  - 字符串窗口、链表反转、栈、队列、双端队列、集合、调用栈、二分区间、滑动窗口、双指针、堆、通用指针、结果路径、通用操作、哈希表。

**协议示例在页面上有明确警告：状态由后端显式构造，不是算法执行结果。**  
真实执行与协议示例在侧边栏、徽标和 `data-testid="gallery-source"` 中区分。

### 6.2 能力

- 左侧 demo 列表；
- 主区域按 VisualPlan 动态装配组件；
- 上一步/下一步/时间轴/自动播放/暂停/速度；
- 能力目录展示；
- 刷新恢复；
- 与主工作台共用同一套 `VisualHost` / Registry。

## 7. 测试结果

### 7.1 后端 pytest

```text
139 passed
0 failed
0 errors
0 skipped
time = 32.64s
```

构成：

- 旧测试（M1～M5 与 18 算法）：119；
- M6 新增：20。

M6 新增测试文件：

```text
tests/test_m6_protocol.py       7
tests/test_m6_capabilities.py   7
tests/test_m6_gallery.py        6
```

覆盖：

- 旧 VisualState 兼容；
- 新结构块 round-trip；
- 主结构 + 多结构组合；
- 新 StepType；
- VisualPlan 0.1/0.2；
- 能力目录字段、查询、API；
- 前端 Registry 与 Python 目录一致；
- 生成 TS 与 Python 目录一致；
- 通用组件源码不含算法语义；
- gallery 真实/示例来源、步骤连续性、状态 kind 一致性。

### 7.2 前端

```text
npm run test:unit
30 passed

npm run typecheck
passed

npm run build
passed
```

前端测试构成：

- 旧 Registry 测试：2；
- M6 组件测试：28。

M6 组件测试覆盖：

- 27 个能力 kind 与 Registry 对齐；
- P0 五个组件；
- 字符串、链表、栈、队列、双端队列、集合、指针、操作；
- 二叉树、堆、图、有向图、带权图；
- 矩阵、DP 表、调用栈、递归树、路径、滑动窗口、双指针；
- 空状态；
- 状态/高亮更新；
- 未知 kind；
- 缺少必要数据；
- 多组件组合渲染。

### 7.3 真实浏览器（Edge + CDP）

M6：

```text
38 checks passed
8 screenshots
0 JavaScript errors
elapsed 7.85s
```

M5 回归（Two Sum + Binary Search 完整 GUI 流程）：

```text
27 checks passed
7 screenshots
0 JavaScript errors
elapsed 15.81s
```

证据：

- [M6 browser_check.json](../../../output/m6/browser_check.json)
- [M5 browser_check.json](../../../output/m5/browser_check.json)
- [M6 截图目录](../../../output/m6/screenshots)

### 7.4 截图

- [01 组件实验室总览](../../../output/m6/screenshots/01_gallery_overview.png)
- [02 真实树执行](../../../output/m6/screenshots/02_real_tree.png)
- [03 真实 Dijkstra 带权图 + 路径](../../../output/m6/screenshots/03_real_dijkstra.png)
- [04 真实背包 DP 表](../../../output/m6/screenshots/04_real_dp.png)
- [05 协议示例 · 栈](../../../output/m6/screenshots/05_stack_sample.png)
- [06 多组件组合](../../../output/m6/screenshots/06_multi_components.png)
- [07 播放控制](../../../output/m6/screenshots/07_playback.png)
- [08 主工作台入口](../../../output/m6/screenshots/08_workbench_link.png)

## 8. Two Sum / Binary Search 回归

### 8.1 后端

- M1 9 项、M2 8 项、M3 多项、M4 5 项、M5 8 项全部通过；
- 18 个旧 tracer 的 25 个参数化/行为测试全部通过；
- 旧 `Trace` / `ExecutionTrace` / `SemanticOperation` 字段语义未改；
- Two Sum 与 Binary Search Profile 仍生成各自的 VisualPlan。

### 8.2 浏览器

M5 脚本重新运行通过：

- 创建 Binary Search 项目；
- 编辑 CodeMirror 源码并保存；
- 6 个用例真实执行成功；
- `array / search_range / variables / code` 动态组件；
- step 0、下一步/上一步、时间轴跳转；
- 自动播放、暂停、继续、2× 速度；
- 切换用例后从 step 0 开始，旧 timer 不推进；
- 刷新恢复；
- 未知组件错误态；
- 切回 Two Sum 后使用 `hash_map`，不出现 `search_range`；
- 0 JavaScript 错误。

## 9. 新增 / 修改文件

### 9.1 新增后端

```text
algoviz/components/__init__.py
algoviz/components/capabilities.py
algoviz/components/api.py
scripts/export_component_capabilities.py
scripts/m6_build_gallery.py
scripts/m6_browser_check.py
tests/test_m6_protocol.py
tests/test_m6_capabilities.py
tests/test_m6_gallery.py
docs/architecture/M6_ARCHITECTURE_REVIEW.md
```

### 9.2 修改后端

```text
algoviz/protocol/events.py       新增结构块、StepType、VisualKind
algoviz/protocol/visual.py       新增 ComponentKind、VisualPlan 0.2
algoviz/protocol/__init__.py     导出新模型
algoviz/api/app.py               挂载能力 API、组件实验室入口
scripts/m5_browser_check.py      仅测试 harness：no-sandbox + 清理 Edge 进程
```

### 9.3 新增前端

```text
frontend/components.html
frontend/src/GalleryApp.vue
frontend/src/gallery-main.ts
frontend/src/gallery/types.ts
frontend/src/gallery/demos.json
frontend/src/generated/component-capabilities.ts
frontend/src/components/state.ts
frontend/src/components/treeLayout.ts

frontend/src/components/StringView.vue
frontend/src/components/MatrixView.vue
frontend/src/components/LinkedListView.vue
frontend/src/components/StackView.vue
frontend/src/components/QueueView.vue
frontend/src/components/DequeView.vue
frontend/src/components/SetView.vue
frontend/src/components/PointerView.vue
frontend/src/components/OperationBanner.vue
frontend/src/components/BinaryTreeView.vue
frontend/src/components/TreeView.vue
frontend/src/components/HeapView.vue
frontend/src/components/GraphView.vue
frontend/src/components/DirectedGraphView.vue
frontend/src/components/WeightedGraphView.vue
frontend/src/components/SlidingWindowView.vue
frontend/src/components/TwoPointersView.vue
frontend/src/components/DPTableView.vue
frontend/src/components/CallStackView.vue
frontend/src/components/RecursionTreeView.vue
frontend/src/components/PathView.vue
frontend/src/components/CustomView.vue
frontend/src/components/MissingDataView.vue
frontend/src/components/m6-components.test.ts
```

### 9.4 修改前端

```text
frontend/src/types.ts            新增状态/能力类型
frontend/src/components/registry.ts  注册 27 个 kind
frontend/src/components/VisualHost.vue  统一上下文与缺失数据降级
frontend/src/components/ArrayView.vue
frontend/src/components/HashMapView.vue
frontend/src/components/SearchRangeView.vue
frontend/src/components/VariableView.vue
frontend/src/components/CodeView.vue
frontend/src/style.css           新组件与实验室样式
frontend/src/App.vue             仅新增“组件实验室”入口链接
frontend/vite.config.ts          多页面构建 components.html
frontend/src/components/registry.test.ts 保留
```

### 9.5 构建产物

```text
algoviz/api/static/workbench/components.html
algoviz/api/static/workbench/index.html
algoviz/api/static/workbench/assets/*
```

旧 assets 被 Vite 重新构建替换，这是构建产物更新，不是手工删除源码。

## 10. 已知限制

1. **没有新增算法 Profile / Tracer。** 真实 demo 只复用旧 18 个 tracer 和 M2 Two Sum；字符串/链表/栈/队列/集合/调用栈使用协议示例，页面上明确标注。
2. **组件能力目录是手工维护的单一来源。** pytest 保证 Python 与生成 TS 同步，但新增组件仍需同时更新 Vue Registry、Python catalog、CSS slot。
3. **图布局是简单归一化/环形布局**，不是力导向或分层图算法；复杂图可能重叠。
4. **树只支持二叉字段** `left/right`；通用多叉树需要新增 child list 协议。
5. **Deque 复用 QueueState**；Map 复用 `HASH_MAP`/`dict_state`，没有独立 MapState。
6. **DirectedGraphView / WeightedGraphView 是 GraphView 预设**，不是独立绘制实现。
7. **RecursionTreeView 复用 TreeState**，没有把调用栈和递归树自动合成。
8. **CodeView 是行级高亮**，不做语法解析或语义着色。
9. **协议示例不是执行结果**；不能被引用为算法正确性证据。
10. **LocalSandbox 仍只适合本机可信代码**；不是生产级安全沙箱。
11. **M6 浏览器测试使用 `--no-sandbox`**：本会话 Python 进程为低完整性令牌，Edge 的渲染器在低完整性下无法响应 CDP；这是测试 harness 的兼容参数，不是产品运行要求。脚本同时清理测试 Edge 进程。
12. **没有 AI 自动组件匹配**；组件能力目录只是为 M7 提供查询基础。
13. **没有 TTS、MP4、Java/C++、Docker 生产隔离**；这些仍不在 M6 范围。

## 11. M7 可直接使用的接口

### 11.1 查询组件能力

```text
GET /api/v1/components
GET /api/v1/components?structure={structure}
GET /api/v1/components?operation={operation}
GET /api/v1/components?category={category}
GET /api/v1/components/{kind}
```

返回字段见第 4 节。

### 11.2 Python 侧

```python
from algoviz.components.capabilities import get_capability_registry

registry = get_capability_registry()
array_caps = registry.query(structure="array")
pointer_caps = registry.query(operation="pointer_move")
cap = registry.get("array")
```

### 11.3 前端侧

```ts
import { COMPONENT_CAPABILITIES, findCapability } from "./generated/component-capabilities";

const cap = findCapability("heap");
```

### 11.4 VisualPlan

```python
VisualPlan(
    schema_version="0.2",
    components=[ComponentSpec(...)],
    slots={"main": LayoutBox(...)},
)
```

M7 的 AI 组件匹配器应输出：

```text
组件 kind 列表 + slot 布局 + options
```

而不是直接生成 Vue 模板或算法执行逻辑。

## 12. 结论

M6 已完成：

- 统一视觉协议 v2（向后兼容）；
- 27 个机器可读组件能力；
- 27 个 Vue 组件 kind；
- P0/P1/P2/P3 组件实际实现；
- VisualHost 动态装配、未知组件与缺少数据显式处理；
- 组件实验室 21 个 demo（6 真实执行 + 15 协议示例）；
- 后端 139 项、前端 30 项测试通过；
- M6 38 项、M5 27 项真实 Edge 浏览器检查通过；
- Two Sum / Binary Search 完整回归通过。

未进入 M7：没有实现 AI 自动算法分析、AI 自动 Profile、AI 自动测试用例或自动组件匹配。
