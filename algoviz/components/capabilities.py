"""M6 组件能力目录。

这是机器可读的单一来源：后端 API、前端生成文件和测试都从它读取。
能力描述只说明“组件能消费什么数据、支持什么操作”，不包含算法实现。
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Iterable, Literal

from pydantic import Field, field_validator

from ..protocol.events import StrictModel
from ..protocol.visual import ComponentKind


class ComponentCategory(str, Enum):
    STRUCTURE = "structure"
    OPERATION = "operation"
    EXECUTION = "execution"
    TEACHING = "teaching"
    SUPPORT = "support"


class LayoutRequirement(StrictModel):
    preferred_slot: str = "main"
    aspect: Literal["wide", "square", "tall", "free"] = "free"
    can_share_row: bool = True
    min_width_ratio: float = Field(default=0.2, gt=0.0, le=1.0)


class ComponentCapability(StrictModel):
    component_kind: ComponentKind
    component_name: str = Field(min_length=1)
    category: ComponentCategory
    supported_structures: list[str] = Field(default_factory=list)
    supported_operations: list[str] = Field(default_factory=list)
    required_data: list[str] = Field(default_factory=list)
    optional_data: list[str] = Field(default_factory=list)
    supported_highlights: list[str] = Field(default_factory=list)
    layout_requirements: LayoutRequirement = Field(default_factory=LayoutRequirement)
    example_usage: str = ""
    protocol_version: Literal["2.0"] = "2.0"
    description: str = ""
    implemented: bool = True
    # M7-3 组合元数据（可选，默认空；旧目录/API 兼容）。
    exclusive_group: str | None = None
    required_inputs: list[str] = Field(default_factory=list)
    compatible_components: list[str] = Field(default_factory=list)
    projection_sources: list[str] = Field(default_factory=list)
    composition_constraints: dict[str, Any] = Field(default_factory=dict)

    @field_validator("supported_structures", "supported_operations", "required_data")
    @classmethod
    def _no_empty_items(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("能力目录的条目不能为空字符串")
        return value


class ComponentCapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[ComponentKind, ComponentCapability] = {}

    def register(self, capability: ComponentCapability, *, replace: bool = False) -> None:
        kind = capability.component_kind
        if kind in self._capabilities and not replace:
            raise ValueError(f"组件能力已注册：{kind.value}")
        self._capabilities[kind] = capability

    def get(self, kind: ComponentKind | str) -> ComponentCapability:
        try:
            resolved = kind if isinstance(kind, ComponentKind) else ComponentKind(kind)
        except ValueError as exc:
            raise KeyError(f"未注册的组件能力：{kind}") from exc
        try:
            return self._capabilities[resolved]
        except KeyError as exc:
            raise KeyError(f"未注册的组件能力：{resolved.value}") from exc

    def has(self, kind: ComponentKind | str) -> bool:
        try:
            resolved = kind if isinstance(kind, ComponentKind) else ComponentKind(kind)
        except ValueError:
            return False
        return resolved in self._capabilities

    def all(self) -> list[ComponentCapability]:
        return list(self._capabilities.values())

    def kinds(self) -> list[ComponentKind]:
        return list(self._capabilities)

    def query(
        self,
        *,
        structure: str | None = None,
        operation: str | None = None,
        category: ComponentCategory | str | None = None,
    ) -> list[ComponentCapability]:
        result = self.all()
        if structure:
            result = [item for item in result if structure in item.supported_structures]
        if operation:
            result = [item for item in result if operation in item.supported_operations]
        if category:
            resolved = category if isinstance(category, ComponentCategory) else ComponentCategory(category)
            result = [item for item in result if item.category == resolved]
        return result

    def to_payload(self) -> list[dict[str, Any]]:
        return [item.model_dump(mode="json") for item in self.all()]

    def __len__(self) -> int:
        return len(self._capabilities)

    def __contains__(self, item: object) -> bool:
        if isinstance(item, ComponentKind):
            return item in self._capabilities
        if isinstance(item, str):
            try:
                return ComponentKind(item) in self._capabilities
            except ValueError:
                return False
        return False

    def __iter__(self) -> Iterable[ComponentCapability]:
        return iter(self._capabilities.values())


def build_default_capability_registry() -> ComponentCapabilityRegistry:
    """构建默认组件能力目录。

    这里描述的是前端真实组件的输入契约；Manim Registry 是否注册同一
    kind 是另一个问题，不能混为一谈。
    """
    registry = ComponentCapabilityRegistry()

    def add(
        kind: ComponentKind,
        name: str,
        category: ComponentCategory,
        structures: list[str],
        operations: list[str],
        required: list[str],
        optional: list[str],
        highlights: list[str],
        example: str,
        *,
        description: str = "",
        slot: str = "main",
        aspect: Literal["wide", "square", "tall", "free"] = "free",
        can_share_row: bool = True,
        exclusive_group: str | None = None,
        required_inputs: list[str] | None = None,
        compatible_components: list[str] | None = None,
        projection_sources: list[str] | None = None,
        composition_constraints: dict[str, Any] | None = None,
    ) -> None:
        registry.register(
            ComponentCapability(
                component_kind=kind,
                component_name=name,
                category=category,
                supported_structures=structures,
                supported_operations=operations,
                required_data=required,
                optional_data=optional,
                supported_highlights=highlights,
                layout_requirements=LayoutRequirement(
                    preferred_slot=slot,
                    aspect=aspect,
                    can_share_row=can_share_row,
                ),
                example_usage=example,
                description=description,
                exclusive_group=exclusive_group,
                required_inputs=required_inputs or [],
                compatible_components=compatible_components or [],
                projection_sources=projection_sources or [],
                composition_constraints=composition_constraints or {},
            )
        )

    add(
        ComponentKind.ARRAY,
        "ArrayView",
        ComponentCategory.STRUCTURE,
        ["array"],
        ["init", "visit", "compare", "swap", "update", "found", "pointer_move", "range_update"],
        ["state.array.values"],
        [
            "state.array.pointers",
            "state.array.active_range",
            "state.array.found_indices",
            "state.array.selected_indices",
            "state.array.visited_indices",
            "state.array.inactive_indices",
            "state.array.target",
        ],
        ["active_element", "selected_element", "visited_element", "inactive_element", "found_element", "active_range", "pointer"],
        "ArrayView 读取 VisualState.array，可用于排序、查找、Two Sum、滑动窗口等。",
        description="数组元素、索引、指针、区间和 found 高亮。",
        slot="array",
        aspect="wide",
    )
    add(
        ComponentKind.HASH_MAP,
        "HashMapView",
        ComponentCategory.STRUCTURE,
        ["map"],
        ["init", "visit", "compare", "insert", "update", "found"],
        ["state.dict_state.entries"],
        ["state.dict_state.lookup_key", "state.dict_state.lookup_status", "state.dict_state.highlighted_keys"],
        ["active_element", "hit", "miss", "new_entry"],
        "HashMapView 读取 VisualState.dict_state，可用于 Two Sum、计数、缓存等。",
        description="键值对、查询键、HIT/MISS 和新增条目高亮。",
        slot="hash_map",
        aspect="square",
    )
    add(
        ComponentKind.SEARCH_RANGE,
        "SearchRangeView",
        ComponentCategory.OPERATION,
        ["array"],
        ["init", "visit", "compare", "pointer_move", "range_update", "found"],
        ["state.array.values", "state.array.active_range"],
        ["state.array.pointers"],
        ["active_range", "pointer", "found_element"],
        "SearchRangeView 读取 array.active_range 与 left/right/mid 指针。",
        description="二分查找的候选区间和指针位置。",
        slot="search_range",
        aspect="square",
    )
    add(
        ComponentKind.VARIABLES,
        "VariableView",
        ComponentCategory.TEACHING,
        ["variables"],
        ["init", "visit", "compare", "update", "note"],
        ["step_views.variables"],
        ["state.variables"],
        ["changed"],
        "VariableView 读取 Profile 投影后的 VariableRow，不认识具体算法变量名。",
        description="通用变量行；具体显示哪些变量由 Profile 投影决定。",
        slot="variables",
        aspect="square",
    )
    add(
        ComponentKind.CODE,
        "CodeView",
        ComponentCategory.SUPPORT,
        [],
        ["current_code_line"],
        ["code", "step.code_line"],
        ["language", "window"],
        ["current_code_line"],
        "CodeView 读取源码和 step.code_line，与算法无关。",
        description="源码、行号和当前执行行高亮。",
        slot="code",
        aspect="tall",
        can_share_row=False,
    )
    add(
        ComponentKind.STRING,
        "StringView",
        ComponentCategory.STRUCTURE,
        ["string"],
        ["init", "visit", "compare", "pointer_move", "range_update", "found"],
        ["state.string.value"],
        ["state.string.pointers", "state.string.active_range", "state.string.matched_indices", "state.string.pattern"],
        ["active_element", "matched_element", "active_range", "pointer"],
        "StringView 读取 VisualState.string，可用于子串、回文、字符匹配。",
        description="字符串字符、下标、匹配位置和指针。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.MATRIX,
        "MatrixView",
        ComponentCategory.STRUCTURE,
        ["matrix"],
        ["init", "visit", "compare", "update", "dp_update", "backtrack", "found"],
        ["state.matrix.table"],
        ["state.matrix.row_headers", "state.matrix.col_headers", "state.matrix.current", "state.matrix.highlight", "state.matrix.path", "state.matrix.legend"],
        ["active_element", "selected_element", "path", "dp_update"],
        "MatrixView 读取 VisualState.matrix，可用于 DP、网格和二维表。",
        description="二维表格、表头、当前单元格、路径和依赖高亮。",
        slot="structure",
        aspect="square",
    )
    add(
        ComponentKind.LINKED_LIST,
        "LinkedListView",
        ComponentCategory.STRUCTURE,
        ["linked_list"],
        ["init", "visit", "insert", "delete", "pointer_move", "found"],
        ["state.linked_list.nodes"],
        ["state.linked_list.head", "state.linked_list.pointers", "state.linked_list.current", "state.linked_list.visited"],
        ["active_element", "visited_element", "pointer"],
        "LinkedListView 读取 nodes/next/prev，可用于反转、删除、合并。",
        description="链表节点、连接关系、指针和访问状态。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.STACK,
        "StackView",
        ComponentCategory.STRUCTURE,
        ["stack"],
        ["init", "push", "pop", "visit", "compare"],
        ["state.stack.items"],
        ["state.stack.top", "state.stack.pushed_index", "state.stack.popped_value"],
        ["active_element", "push", "pop"],
        "StackView 读取 items/top，可用于括号匹配、单调栈、DFS。",
        description="栈元素、栈顶和 push/pop 状态。",
        slot="aux",
        aspect="tall",
    )
    add(
        ComponentKind.QUEUE,
        "QueueView",
        ComponentCategory.STRUCTURE,
        ["queue"],
        ["init", "enqueue", "dequeue", "visit", "compare"],
        ["state.queue.items"],
        ["state.queue.front", "state.queue.rear", "state.queue.enqueued_index", "state.queue.dequeued_value"],
        ["active_element", "enqueue", "dequeue"],
        "QueueView 读取 items/front/rear，可用于 BFS、任务调度。",
        description="队列元素、队首/队尾和入队/出队状态。",
        slot="aux",
        aspect="wide",
    )
    add(
        ComponentKind.DEQUE,
        "DequeView",
        ComponentCategory.STRUCTURE,
        ["queue"],
        ["init", "push", "pop", "enqueue", "dequeue", "visit"],
        ["state.queue.items"],
        ["state.queue.front", "state.queue.rear", "state.queue.deque"],
        ["active_element", "push", "pop"],
        "DequeView 读取 queue 并开启 deque 选项，支持两端操作。",
        description="双端队列；与 QueueView 共享状态块。",
        slot="aux",
        aspect="wide",
    )
    add(
        ComponentKind.SET,
        "SetView",
        ComponentCategory.STRUCTURE,
        ["set"],
        ["init", "insert", "delete", "visit", "compare", "found"],
        ["state.set_state.items"],
        ["state.set_state.lookup_key", "state.set_state.lookup_status", "state.set_state.highlighted"],
        ["active_element", "hit", "miss"],
        "SetView 读取 VisualState.set_state，可用于去重、成员判断。",
        description="集合元素、查找键和 HIT/MISS 状态。",
        slot="aux",
        aspect="square",
    )
    add(
        ComponentKind.POINTERS,
        "PointerView",        ComponentCategory.OPERATION,
        ["array", "linked_list", "tree", "graph", "string"],
        ["init", "pointer_move", "visit", "compare"],
        ["state.pointers"],
        ["state.array.pointers", "state.linked_list.pointers", "state.string.pointers"],
        ["pointer", "active_element"],
        "PointerView 读取 VisualState.pointers，展示跨结构的指针集合。",
        description="通用指针/索引列表，不推导算法语义。",
        slot="pointers",
        aspect="wide",
    )
    add(
        ComponentKind.OPERATION,
        "OperationBanner",
        ComponentCategory.OPERATION,
        [],
        ["visit", "compare", "swap", "insert", "delete", "pointer_move", "push", "pop", "enqueue", "dequeue", "node_visit", "edge_visit", "backtrack", "range_update", "dp_update", "call", "return"],
        ["step.type"],
        ["step.targets", "step.description", "step.code_line"],
        ["current_code_line"],
        "OperationBanner 读取 step.type/targets，统一展示当前操作。",
        description="算法操作徽标，可复用于所有结构。",
        slot="operation",
        aspect="wide",
    )
    add(
        ComponentKind.BINARY_TREE,
        "BinaryTreeView",
        ComponentCategory.STRUCTURE,
        ["tree"],
        ["init", "visit", "node_visit", "compare", "insert", "delete", "backtrack", "push", "pop"],
        ["state.tree.nodes"],
        ["state.tree.root", "state.tree.visited", "state.tree.current", "state.tree.frontier"],
        ["active_element", "visited_element", "frontier", "path"],
        "BinaryTreeView 读取 TreeNodeState.left/right，自动计算层级布局。",
        description="二叉树节点、边、访问和当前节点高亮。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.TREE,
        "TreeView",
        ComponentCategory.STRUCTURE,
        ["tree"],
        ["init", "visit", "node_visit", "compare", "insert", "delete", "backtrack"],
        ["state.tree.nodes"],
        ["state.tree.root", "state.tree.visited", "state.tree.current", "state.tree.frontier"],
        ["active_element", "visited_element", "frontier", "path"],
        "TreeView 与 BinaryTreeView 共享 TreeState，可配置通用树。",
        description="通用树结构视图；当前实现支持二叉树字段。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.HEAP,
        "HeapView",
        ComponentCategory.STRUCTURE,
        ["array", "tree"],
        ["init", "compare", "swap", "insert", "delete", "visit"],
        ["state.array.values"],
        ["state.array.found_indices", "state.array.selected_indices"],
        ["active_element", "selected_element", "found_element"],
        "HeapView 读取 array.values，按 i -> 2i+1/2i+2 布局成堆。",
        description="将数组按完全二叉树布局展示；验证同一数组数据可被不同组件复用。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.GRAPH,
        "GraphView",
        ComponentCategory.STRUCTURE,
        ["graph"],
        ["init", "visit", "node_visit", "edge_visit", "relax", "backtrack", "found"],
        ["state.graph.nodes", "state.graph.edges"],
        ["state.graph.visited", "state.graph.frontier", "state.graph.distances", "state.graph.current", "state.graph.path"],
        ["active_element", "visited_element", "active_edge", "path", "frontier"],
        "GraphView 读取 nodes/edges，支持有向和无向、权重、访问和路径。",
        description="图节点、边、权重、访问、路径和当前节点。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.DIRECTED_GRAPH,
        "DirectedGraphView",
        ComponentCategory.STRUCTURE,
        ["graph"],
        ["init", "visit", "node_visit", "edge_visit", "relax", "backtrack"],
        ["state.graph.nodes", "state.graph.edges"],
        ["state.graph.path", "state.graph.distances"],
        ["active_element", "active_edge", "path"],
        "DirectedGraphView 是 GraphView 的有向图预设。",
        description="有向图预设；仍消费同一 GraphState。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.WEIGHTED_GRAPH,
        "WeightedGraphView",
        ComponentCategory.STRUCTURE,
        ["graph"],
        ["init", "visit", "node_visit", "edge_visit", "relax", "found"],
        ["state.graph.nodes", "state.graph.edges"],
        ["state.graph.distances", "state.graph.path"],
        ["active_edge", "path"],
        "WeightedGraphView 是 GraphView 的带权图预设。",
        description="带权图预设；边权来自 GraphEdgeState.weight。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.SLIDING_WINDOW,
        "SlidingWindowView",
        ComponentCategory.OPERATION,
        ["array", "string"],
        ["init", "visit", "compare", "pointer_move", "range_update", "found"],
        ["state.array.values", "state.array.active_range"],
        ["state.array.pointers", "state.string.value"],
        ["active_range", "pointer", "active_element"],
        "SlidingWindowView 读取 active_range 和左右指针。",
        description="滑动窗口区间、窗口内容和长度。",
        slot="operation",
        aspect="wide",
    )
    add(
        ComponentKind.TWO_POINTERS,
        "TwoPointersView",
        ComponentCategory.OPERATION,
        ["array", "string"],
        ["init", "visit", "compare", "pointer_move", "found"],
        ["state.array.values", "state.array.pointers"],
        ["state.array.selected_indices", "state.string.pointers"],
        ["pointer", "active_element", "selected_element"],
        "TwoPointersView 读取 left/right 指针和数组值。",
        description="双指针位置、当前值和距离。",
        slot="operation",
        aspect="wide",
    )
    add(
        ComponentKind.DP_TABLE,
        "DPTableView",
        ComponentCategory.STRUCTURE,
        ["matrix"],
        ["init", "visit", "compare", "dp_update", "backtrack", "found"],
        ["state.matrix.table"],
        ["state.matrix.current", "state.matrix.highlight", "state.matrix.path", "state.matrix.legend", "state.matrix.cell_notes"],
        ["active_element", "path", "dp_update"],
        "DPTableView 读取 MatrixState，展示 DP 表格、当前单元格和路径。",
        description="动态规划表格视图。",
        slot="structure",
        aspect="square",
    )
    add(
        ComponentKind.CALL_STACK,
        "CallStackView",
        ComponentCategory.EXECUTION,
        ["call_stack"],
        ["call", "return", "visit", "note"],
        ["state.call_stack.frames"],
        ["state.call_stack.frames[].locals", "state.call_stack.frames[].line"],
        ["active_element", "call", "return"],
        "CallStackView 读取 frames，展示函数名、行号和局部变量。",
        description="调用栈帧；由后端提供，不由组件推导。",
        slot="aux",
        aspect="tall",
    )
    add(
        ComponentKind.RECURSION_TREE,
        "RecursionTreeView",
        ComponentCategory.STRUCTURE,
        ["tree"],
        ["call", "return", "node_visit", "backtrack"],
        ["state.tree.nodes"],
        ["state.tree.root", "state.tree.current", "state.tree.visited"],
        ["active_element", "visited_element", "path"],
        "RecursionTreeView 读取 TreeState，以递归调用树样式展示。",
        description="递归树；与 BinaryTreeView 共享 TreeState。",
        slot="structure",
        aspect="wide",
    )
    add(
        ComponentKind.PATH,
        "PathView",
        ComponentCategory.OPERATION,
        ["graph", "array"],
        ["init", "visit", "edge_visit", "found", "backtrack"],
        ["state.graph.path"],
        ["state.graph.nodes", "state.graph.edges", "state.array.values"],
        ["path", "active_edge", "found_element"],
        "PathView 读取 graph.path 或数组 found_indices，展示路径片段。",
        description="路径/结果链展示。",
        slot="path",
        aspect="wide",
    )
    add(
        ComponentKind.CUSTOM,
        "CustomView",
        ComponentCategory.SUPPORT,
        ["custom"],
        ["note"],
        [],
        ["state.note"],
        [],
        "CustomView 是未注册组件的明确 fallback，不渲染伪数据。",
        description="自定义/未知组件占位；生产环境应优先注册真实组件。",
        slot="custom",
        aspect="free",
        can_share_row=False,
    )
    # M7-3：给能力目录补充组合元数据（幂等；旧字段不受影响）。
    _apply_combination_metadata(registry)
    return registry


def _apply_combination_metadata(registry: ComponentCapabilityRegistry) -> None:
    metadata: dict[ComponentKind, dict[str, Any]] = {
        ComponentKind.ARRAY: {"projection_sources": ["array"]},
        ComponentKind.HASH_MAP: {"projection_sources": ["dict_state"]},
        ComponentKind.SEARCH_RANGE: {"required_inputs": ["active_range"], "projection_sources": ["array"]},
        ComponentKind.VARIABLES: {"projection_sources": ["variables"]},
        ComponentKind.CODE: {"projection_sources": ["code"]},
        ComponentKind.STRING: {"projection_sources": ["string"]},
        ComponentKind.MATRIX: {"exclusive_group": "table_display", "projection_sources": ["matrix"]},
        ComponentKind.LINKED_LIST: {"projection_sources": ["linked_list"]},
        ComponentKind.STACK: {"projection_sources": ["stack"]},
        ComponentKind.QUEUE: {"exclusive_group": "queue_display", "projection_sources": ["queue"]},
        ComponentKind.DEQUE: {"exclusive_group": "queue_display", "projection_sources": ["queue"]},
        ComponentKind.SET: {"projection_sources": ["set_state"]},
        ComponentKind.POINTERS: {"projection_sources": ["pointers"]},
        ComponentKind.OPERATION: {"projection_sources": ["operation"]},
        ComponentKind.BINARY_TREE: {"exclusive_group": "tree_display", "projection_sources": ["tree"]},
        ComponentKind.TREE: {"exclusive_group": "tree_display", "projection_sources": ["tree"]},
        ComponentKind.HEAP: {"projection_sources": ["array"]},
        ComponentKind.GRAPH: {"exclusive_group": "graph_display", "projection_sources": ["graph"]},
        ComponentKind.DIRECTED_GRAPH: {"exclusive_group": "graph_display", "projection_sources": ["graph"]},
        ComponentKind.WEIGHTED_GRAPH: {"exclusive_group": "graph_display", "projection_sources": ["graph"]},
        ComponentKind.SLIDING_WINDOW: {
            "required_inputs": ["active_range"],
            "projection_sources": ["array", "string"],
        },
        ComponentKind.TWO_POINTERS: {
            "required_inputs": ["pointers"],
            "projection_sources": ["array", "string"],
        },
        ComponentKind.DP_TABLE: {"exclusive_group": "table_display", "projection_sources": ["matrix"]},
        ComponentKind.CALL_STACK: {"projection_sources": ["call_stack"]},
        ComponentKind.RECURSION_TREE: {"exclusive_group": "tree_display", "projection_sources": ["tree"]},
        ComponentKind.PATH: {"required_inputs": ["path"], "projection_sources": ["graph", "array"]},
        ComponentKind.CUSTOM: {"projection_sources": ["custom"]},
    }
    for kind, update in metadata.items():
        capability = registry.get(kind)
        registry.register(capability.model_copy(update=update), replace=True)


_default_registry: ComponentCapabilityRegistry | None = None


def get_capability_registry() -> ComponentCapabilityRegistry:
    global _default_registry
    if _default_registry is None:
        _default_registry = build_default_capability_registry()
    return _default_registry
