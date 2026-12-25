# M6 架构审查与组件实施清单

> 本文档只描述**审查时的真实代码**和本轮计划。  
> “已实现 / 已测试 / 已验证”会在 `M6_IMPLEMENTATION_REPORT.md` 中单独标注，不能把本文的目标当成已完成功能。

## 1. 审查范围

实际检查的文件：

- 协议：`algoviz/protocol/events.py`、`algoviz/protocol/visual.py`、`algoviz/protocol/cases.py`、`algoviz/protocol/hints.py`
- 算法侧：`algoviz/algorithms/profiles.py`、`algoviz/algorithms/registry.py`
- 执行侧：`algoviz/execution/*`（M1/M5 链路）
- 教学侧：`algoviz/teaching/classroom.py`、`algoviz/teaching/two_sum_profile.py`、`algoviz/teaching/binary_search_visual_profile.py`
- 后端工作台：`algoviz/workbench/api.py`、`algoviz/workbench/service.py`、`algoviz/workbench/store.py`
- 前端：`frontend/src/App.vue`、`frontend/src/types.ts`、`frontend/src/components/*`
- 测试与产物：`tests/*`、`output/m2`、`output/m5`

## 2. 现状结论

### 2.1 AnimationTrace 能表达什么

已具备：

| 数据结构 | 字段 | 使用方 |
|---|---|---|
| 数组 | `ArrayState`：`values / pointers / active_range / found_indices / target` | 排序、查找、Two Sum、Binary Search |
| 树 | `TreeState`：`nodes / root / visited / current / frontier` | 旧树 tracer |
| 图 | `GraphState`：`nodes / edges / visited / frontier / distances / path` | 旧图 tracer |
| 矩阵 | `MatrixState`：`table / current / highlight / path / dependencies` | 旧 DP tracer |
| 哈希表 | `DictState`：`entries / lookup_key / lookup_status` | Two Sum |
| 变量 | `VariableView` | M1 / M5 |
| 代码行 | `AnimationStep.code_line` | 所有算法 |

不足：

1. 没有字符串、链表、栈、队列、集合、调用栈的正式状态块。
2. 指针只存在于 `ArrayState.pointers` 和各结构自己的字段里，没有统一的 `PointerView`。
3. 没有通用的高亮/注释模型；`found_indices`、`current`、`highlight` 各自命名。
4. `StepType` 缺少 `insert / delete / pointer_move / range_update / dp_update / node_visit / edge_visit / call / return`。
5. `VisualState.kind` 是“主结构”枚举，无法表达“数组 + 栈”“图 + 路径”这类组合状态；目前靠可选字段绕过，但没有写入协议。

### 2.2 VisualPlan 能表达什么

已有：

- `ComponentKind`：`array / hash_map / code / variables / search_range / tree / graph / dp_table / call_stack / custom`
- `ComponentSpec`：`component_id / kind / slot / title / options`
- `LayoutBox`：0..1 归一化坐标
- `VisualPlan`：`components / slots / theme`
- 后端 `ComponentRegistry` 与 `VisualAssembler`（Manim 侧，只注册了 array/hash_map/variables/code）
- 前端 `VisualHost` + `visualComponentRegistry`（只注册了 array/hash_map/variables/code/search_range）

不足：

1. `VisualPlan` 没有协议版本策略；`0.1` 只有隐式语义。
2. `options` 没有 schema；组件需要自己解析，缺少“必要数据”声明。
3. 布局扩展实际依赖 `style.css` 的 `data-slot` 规则；新增 slot 需要同时改 CSS。
4. 后端 Manim Registry 和前端 Vue Registry 是两套注册表，没有能力目录把它们对齐。
5. `VisualHost` 对缺失数据只会渲染空状态，没有明确“缺少必要数据”的错误/降级协议。

### 2.3 Vue 组件是否真正通用

结论：**P0 五个组件的视觉逻辑是通用的，但输入约定不统一。**

| 组件 | 当前 props | 是否含算法语义 | 问题 |
|---|---|---|---|
| `ArrayView` | `step` | 否 | 只读 `state_after.array`，无法接收独立状态/options |
| `HashMapView` | `step` | 否 | 用 `step.meta.key` 判断 fresh，依赖 trace 约定 |
| `SearchRangeView` | `step` | 否 | 只适用于 `array.pointers` 的 left/right/mid |
| `VariableView` | `view` | 否 | 只接受 `ClassroomStepView`，不能直接接受 `VariableRow` |
| `CodeView` | `code / activeLine` | 否 | 基本通用，但没有窗口/滚动/options |

没有发现组件内部写 `if algorithm == "two_sum"` 或读取 `need/seen`，这一点符合 M5 结论。

### 2.4 重复的视觉状态表达

1. `VisualKind`（array/tree/graph/matrix）与 `ComponentKind`（array/tree/graph/dp_table…）是两套枚举，命名不完全一致。
2. `DictState` 实际就是通用的 map；再加一个 `MapState` 会重复。
3. `VariableView`、`ClassroomVariable`、`VariableRow` 三个模型字段几乎相同。
4. 指针：`ArrayState.pointers`、`GraphState.current/frontier/path`、`TreeState.current/frontier` 各自表达。
5. 操作：`StepType` 和教学文案 `visual_action` 都在描述“发生了什么”，没有统一的机器可读 operation。
6. 高亮：`found_indices`、`visited`、`highlight`、`active_range`、`edge.active` 命名不统一。

**M6 的处理原则：能复用就不新增模型；新增只为确实缺失的结构。**

## 3. M6 统一视觉协议（v2）设计

### 3.1 兼容策略

- 保留 `Trace` / `AnimationStep` / `VisualState` 已有字段和语义。
- 只新增**可选字段**和新枚举值；旧 JSON 不需要迁移。
- `VisualPlan.schema_version` 接受 `0.1` 和 `0.2`，新 Profile 使用 `0.2`；旧计划继续有效。
- 新状态块全部 `None` 默认，没有新字段的旧算法照常运行。

### 3.2 新增状态块

```text
StringState        value / pointers / active_range / matched_indices / pattern
LinkedListState    nodes / head / pointers / current / visited
StackState         name / items / top / pushed_index / popped_value
QueueState         name / items / front / rear / enqueued_index / dequeued_value / deque
SetState           name / items / lookup_key / lookup_status / highlighted
CallStackState     frames(function / line / locals)
PointerView        name / index / target / label / kind
Annotation         id / target / text / kind
```

`VisualState` 增加对应可选字段；`VisualKind` 增加 `string / linked_list / stack / queue / set`。  
`dict_state` 继续承担 map 语义，不新增重复的 `MapState`。

### 3.3 操作与高亮

- `StepType` 增加：`insert / delete / pointer_move / range_update / dp_update / node_visit / edge_visit / call / return`。
- `ArrayState` 增加：`selected_indices / visited_indices / inactive_indices`。
- 统一“当前操作”由 `AnimationStep.type + targets + code_line` 表达；不新增第二套 operation 枚举。
- 组件的 `options` 只放视觉配置，不放算法语义。

### 3.4 组件能力目录（供 M7 AI 查询）

新增机器可读模型：

```text
component_kind
component_name
category
supported_structures
supported_operations
required_data
optional_data
supported_highlights
layout_requirements
example_usage
protocol_version
```

目录由 Python 单一来源维护，通过 `/api/v1/components` 暴露；同时导出 `frontend/src/generated/component-capabilities.ts`，前端只读生成文件，避免两套手写说明。

## 4. 组件实施清单

### P0：已有组件整理与通用化

| 组件 | 本轮动作 |
|---|---|
| `ArrayView` | 增加 `state / options` 输入，保留 `step` 兼容；支持 selected/visited/inactive |
| `HashMapView` | 增加 `state / options`；fresh 判定不再只依赖 `meta.key` |
| `SearchRangeView` | 增加 `state / options`；保留 left/right/mid 约定 |
| `VariableView` | 同时接受 `ClassroomStepView` 与通用 `VariableRow[]` |
| `CodeView` | 增加窗口、行号、自动滚动、语言标题 |
| `VisualHost` | 统一传入 `stateBefore/stateAfter/step/view/code/options`；缺失必要数据明确降级 |
| `VisualPlan` | `schema_version 0.2`；新增 slot 样式规则 |

### P1：常见线性结构

`StringView`、`MatrixView`、`LinkedListView`、`StackView`、`QueueView`、`DequeView`、`PointerView`、`OperationBanner`

### P2：树与图

`BinaryTreeView`、`HeapView`、`GraphView`、`DirectedGraphView`、`WeightedGraphView`

### P3：算法专用表达

`SlidingWindowView`、`TwoPointersView`、`DPTableView`、`CallStackView`、`RecursionTreeView`、`PathView`

说明：

- `DirectedGraphView` / `WeightedGraphView` 是 `GraphView` 的真实预设包装，不是空组件。
- `DPTableView` 读取 `MatrixState`，不是新算法。
- `RecursionTreeView` 读取 `TreeState`，不是新 tracer。
- 不为 Tree/Graph/DP/CallStack 新增算法 Tracer；它们只消费已有状态或协议示例。

## 5. 动态装配流程

```text
AlgorithmProfile / gallery demo
  → VisualPlan(components + slots + options, schema 0.2)
  → FastAPI JSON
  → Vue visualComponentRegistry (kind → Vue component)
  → VisualHost (validates required data, renders component)
  → components read only VisualState / AnimationStep / context
```

- 未知 `kind` → `UnknownView` 明确错误。
- 缺少必要状态块 → `MissingDataView` 明确降级，不伪造数据。
- 新组件只需注册到 registry + catalog + CSS slot，不改 `App.vue` 主流程。

## 6. 真实数据与浏览器验证策略

主工作台继续使用 Two Sum / Binary Search 的真实执行轨迹做回归。

新增组件需要真实数据验证，采用两条来源：

1. **真实执行**：复用旧 18 个 tracer 的真实 `Trace`（树、图、DP、排序数组、Dijkstra 路径），生成 `real_execution` 演示。
2. **协议示例**：字符串、链表、栈、队列、集合、调用栈目前没有对应 tracer，使用明确的 `protocol_sample` 状态，仅用于组件能力展示，不冒充算法执行。

浏览器测试必须区分这两类来源；`protocol_sample` 不得被描述为真实算法执行结果。

## 7. 测试计划

### 后端

- 新状态块序列化/反序列化；
- 旧 VisualState 兼容；
- 操作枚举；
- VisualPlan 0.1/0.2；
- 能力目录字段、查询、API；
- 生成 TS 与 Python 目录一致；
- gallery 真实/示例来源标记正确；
- 旧 119 项测试不回退。

### 前端

- 每个组件基础渲染（Vue SSR 字符串）；
- 空状态；
- 数据更新；
- 高亮更新；
- 未知 kind；
- 缺少必要数据；
- 组合渲染；
- 能力目录生成文件可导入；
- typecheck / build。

### 真实浏览器（Edge + CDP）

- Two Sum 回归；
- Binary Search 回归；
- Array / HashMap / SearchRange 状态变化；
- 至少两个新增组件的真实数据展示和状态更新；
- 多组件组合布局；
- 播放、上一步/下一步、跳转、自动播放；
- 刷新恢复；
- 能力目录 API 查询。

## 8. 本轮明确不做

- 不新增第三个算法 Profile / Tracer；
- 不实现 AI 自动算法分析、AI 自动 Profile、AI 自动用例；
- 不实现 TTS / MP4 / Java / C++；
- 不把 LocalSandbox 描述为生产级沙箱；
- 不删除旧接口、旧 tracer、旧 `visuals.py`、旧 `pipeline.py`；
- 不重写 M1～M5 协议。
