"""生成 M6 组件实验室的演示数据。

数据分两类，前端必须原样展示来源，不能混称：
- ``real_execution``：复用旧 tracer 的真实 Trace，或 M2 真实 Two Sum trace；
- ``protocol_sample``：只为展示字符串/链表/栈/队列/集合/调用栈等
  组件协议而构造的状态序列，不是算法执行结果。

运行：
    .\\.venv\\Scripts\\python.exe scripts\\m6_build_gallery.py
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from algoviz.algorithms.registry import execute_task  # noqa: E402
from algoviz.protocol.events import (  # noqa: E402
    AnimationStep,
    ArrayState,
    CallStackFrameState,
    CallStackState,
    Complexity,
    DictEntryView,
    DictState,
    InputSource,
    LinkedListNodeState,
    LinkedListState,
    PointerView,
    QueueState,
    SetState,
    StackState,
    StepType,
    StringState,
    Trace,
    TraceMetadata,
    VariableView,
    VisualKind,
    VisualState,
)
from algoviz.protocol.teaching import TaskSpec  # noqa: E402
from algoviz.protocol.visual import (  # noqa: E402
    ComponentKind,
    ComponentSpec,
    LayoutBox,
    VisualPlan,
)

OUTPUT = ROOT / "frontend" / "src" / "gallery" / "demos.json"

SLOTS: dict[str, LayoutBox] = {
    "main": LayoutBox(x=0.02, y=0.52, width=0.66, height=0.42),
    "aux": LayoutBox(x=0.70, y=0.52, width=0.28, height=0.42),
    "operation": LayoutBox(x=0.02, y=0.05, width=0.66, height=0.16),
    "path": LayoutBox(x=0.02, y=0.25, width=0.66, height=0.18),
    "code": LayoutBox(x=0.70, y=0.05, width=0.28, height=0.42),
}


def _spec(component_id: str, kind: ComponentKind, slot: str, title: str, **options: Any) -> ComponentSpec:
    return ComponentSpec(
        component_id=component_id,
        kind=kind,
        slot=slot,
        title=title,
        options={"title": title, **options},
    )


def _plan(components: list[ComponentSpec]) -> VisualPlan:
    return VisualPlan(schema_version="0.2", components=components, slots=SLOTS)


def _meta(
    algorithm: str,
    title: str,
    visual_kind: VisualKind,
    *,
    code: str,
    source: InputSource = InputSource.PRESET,
    description: str = "",
    category: str = "custom",
) -> TraceMetadata:
    return TraceMetadata(
        algorithm=algorithm,
        title=title,
        category=category,
        visual_kind=visual_kind,
        source=source,
        complexity=Complexity(time="示例", space="示例"),
        code=code,
        code_language="python",
        description=description,
        tags=["gallery"],
    )


def _step(
    step_id: int,
    step_type: StepType,
    description: str,
    before: VisualState,
    after: VisualState,
    *,
    targets: list[str | int] | None = None,
    code_line: int | None = None,
) -> AnimationStep:
    return AnimationStep(
        step_id=step_id,
        type=step_type,
        targets=targets or [],
        description=description,
        code_line=code_line,
        state_before=before,
        state_after=after,
    )


def _sample(
    demo_id: str,
    name: str,
    trace: Trace,
    plan: VisualPlan,
    description: str,
) -> dict[str, Any]:
    return {
        "demo_id": demo_id,
        "name": name,
        "source": "protocol_sample",
        "verified": False,
        "algorithm": trace.metadata.algorithm,
        "description": description,
        "visual_plan": plan.model_dump(mode="json"),
        "trace": trace.model_dump(mode="json"),
    }


def _real(
    demo_id: str,
    name: str,
    trace: Trace,
    plan: VisualPlan,
    description: str,
) -> dict[str, Any]:
    return {
        "demo_id": demo_id,
        "name": name,
        "source": "real_execution",
        "verified": trace.verified,
        "algorithm": trace.metadata.algorithm,
        "description": description,
        "visual_plan": plan.model_dump(mode="json"),
        "trace": trace.model_dump(mode="json"),
    }


def real_demos() -> list[dict[str, Any]]:
    demos: list[dict[str, Any]] = []

    bubble = execute_task(TaskSpec(algorithm="bubble_sort", params={"array": [5, 3, 8, 1, 9, 2]})).trace
    demos.append(
        _real(
            "real_bubble_sort",
            "真实执行 · 冒泡排序",
            bubble,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组", active_pointer="j"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "旧 tracer 真实执行；ArrayView 与 OperationBanner 复用。",
        )
    )

    tree = execute_task(TaskSpec(algorithm="tree_inorder", params={"values": [4, 2, 6, 1, 3, 5, 7]})).trace
    demos.append(
        _real(
            "real_tree_inorder",
            "真实执行 · 二叉树中序",
            tree,
            _plan(
                [
                    _spec("tree", ComponentKind.BINARY_TREE, "main", "二叉树"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "旧树 tracer 真实 Trace；BinaryTreeView 读取 TreeState。",
        )
    )

    bfs = execute_task(
        TaskSpec(
            algorithm="bfs",
            params={
                "nodes": ["A", "B", "C", "D", "E", "F"],
                "edges": [["A", "B"], ["A", "C"], ["B", "D"], ["C", "E"], ["D", "F"]],
                "start": "A",
            },
        )
    ).trace
    demos.append(
        _real(
            "real_bfs",
            "真实执行 · BFS 图遍历",
            bfs,
            _plan(
                [
                    _spec("graph", ComponentKind.GRAPH, "main", "图"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "旧图 tracer 真实 Trace；GraphView 读取 GraphState。",
        )
    )

    dijkstra = execute_task(
        TaskSpec(
            algorithm="dijkstra",
            params={
                "nodes": ["A", "B", "C", "D"],
                "edges": [["A", "B", 4], ["A", "C", 2], ["C", "B", 1], ["B", "D", 5], ["C", "D", 8]],
                "start": "A",
                "target": "D",
                "directed": True,
            },
        )
    ).trace
    demos.append(
        _real(
            "real_dijkstra",
            "真实执行 · Dijkstra 最短路",
            dijkstra,
            _plan(
                [
                    _spec("graph", ComponentKind.WEIGHTED_GRAPH, "main", "带权图"),
                    _spec("path", ComponentKind.PATH, "path", "最短路径"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "旧 Dijkstra tracer 真实 Trace；WeightedGraphView + PathView 共用 GraphState。",
        )
    )

    knapsack = execute_task(
        TaskSpec(
            algorithm="knapsack",
            params={"weights": [2, 3, 4], "values": [3, 4, 5], "capacity": 5},
        )
    ).trace
    demos.append(
        _real(
            "real_knapsack",
            "真实执行 · 0-1 背包 DP",
            knapsack,
            _plan(
                [
                    _spec("dp", ComponentKind.DP_TABLE, "main", "DP 表"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "旧 DP tracer 真实 Trace；DPTableView 读取 MatrixState。",
        )
    )

    two_sum_path = ROOT / "output" / "m2" / "two_sum_function" / "animation_events.json"
    if two_sum_path.exists():
        trace = Trace.model_validate_json(two_sum_path.read_text(encoding="utf-8"))
        demos.append(
            _real(
                "real_two_sum",
                "真实执行 · Two Sum 哈希表",
                trace,
                _plan(
                    [
                        _spec("array", ComponentKind.ARRAY, "main", "数组 nums", active_pointer="i"),
                        _spec(
                            "hash_map",
                            ComponentKind.HASH_MAP,
                            "aux",
                            "哈希表 seen",
                            key_header="key",
                            value_header="index",
                            max_rows=4,
                        ),
                        _spec("variables", ComponentKind.VARIABLES, "operation", "关键变量", max_rows=5),
                        _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                    ]
                ),
                "M2 真实 Two Sum trace；ArrayView + HashMapView + VariableView 组合。",
            )
        )
    return demos


def sample_demos() -> list[dict[str, Any]]:
    demos: list[dict[str, Any]] = []

    # ---------- String / sliding window ----------
    string_code = "left = 0\nfor right, ch in enumerate(s):\n    window.add(ch)\n    while len(window) < right - left + 1:\n        window.remove(s[left]); left += 1"
    s0 = VisualState(
        kind=VisualKind.STRING,
        string=StringState(
            value="abcabcbb",
            pointers={"left": 0, "right": 2},
            active_range=[0, 2],
            matched_indices=[0, 1, 2],
            pattern="abc",
            note="当前窗口 abc",
        ),
    )
    s1 = VisualState(
        kind=VisualKind.STRING,
        string=StringState(
            value="abcabcbb",
            pointers={"left": 1, "right": 3},
            active_range=[1, 3],
            matched_indices=[1, 2, 3],
            pattern="bca",
            note="窗口右移，去掉重复 a",
        ),
    )
    s2 = VisualState(
        kind=VisualKind.STRING,
        string=StringState(
            value="abcabcbb",
            pointers={"left": 3, "right": 5},
            active_range=[3, 5],
            matched_indices=[3, 4, 5],
            pattern="abc",
            note="最长无重复子串长度 3",
        ),
    )
    trace = Trace(
        metadata=_meta("gallery_string_window", "字符串 · 滑动窗口", VisualKind.STRING, code=string_code),
        steps=[
            _step(0, StepType.INIT, "初始化窗口", s0, s0, code_line=1),
            _step(1, StepType.RANGE_UPDATE, "窗口右移", s0, s1, targets=[0, 1], code_line=3),
            _step(2, StepType.FOUND, "得到最长窗口", s1, s2, targets=[3, 5], code_line=2),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_string_window",
            "协议示例 · 字符串窗口",
            trace,
            _plan(
                [
                    _spec("string", ComponentKind.STRING, "main", "字符串 s"),
                    _spec("pointers", ComponentKind.POINTERS, "aux", "指针"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "StringView + PointerView 的协议示例，不是算法执行。",
        )
    )

    # ---------- Linked list ----------
    list_code = "prev = None\ncur = head\nwhile cur:\n    nxt = cur.next\n    cur.next = prev\n    prev, cur = cur, nxt"
    base_nodes = [
        LinkedListNodeState(id="n1", value=1, next="n2"),
        LinkedListNodeState(id="n2", value=2, next="n3"),
        LinkedListNodeState(id="n3", value=3, next=None),
    ]
    l0 = VisualState(
        kind=VisualKind.LINKED_LIST,
        linked_list=LinkedListState(
            nodes=base_nodes,
            head="n1",
            pointers={"prev": None, "cur": "n1", "next": "n2"},
            current="n1",
        ),
    )
    l1 = VisualState(
        kind=VisualKind.LINKED_LIST,
        linked_list=LinkedListState(
            nodes=[
                LinkedListNodeState(id="n1", value=1, next=None),
                LinkedListNodeState(id="n2", value=2, next="n1"),
                LinkedListNodeState(id="n3", value=3, next="n2"),
            ],
            head="n3",
            pointers={"prev": "n1", "cur": "n2", "next": "n3"},
            current="n2",
            visited=["n1"],
        ),
    )
    l2 = VisualState(
        kind=VisualKind.LINKED_LIST,
        linked_list=LinkedListState(
            nodes=[
                LinkedListNodeState(id="n1", value=1, next=None),
                LinkedListNodeState(id="n2", value=2, next="n1"),
                LinkedListNodeState(id="n3", value=3, next="n2"),
            ],
            head="n3",
            pointers={"prev": "n3", "cur": None, "next": None},
            current="n3",
            visited=["n1", "n2", "n3"],
        ),
    )
    trace = Trace(
        metadata=_meta("gallery_linked_list", "链表 · 反转", VisualKind.LINKED_LIST, code=list_code),
        steps=[
            _step(0, StepType.INIT, "初始化三个指针", l0, l0, code_line=1),
            _step(1, StepType.POINTER_MOVE, "cur 前进，局部反转", l0, l1, targets=["cur", "n2"], code_line=5),
            _step(2, StepType.COMPLETE, "反转完成", l1, l2, targets=["n3"], code_line=6),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_linked_list",
            "协议示例 · 链表反转",
            trace,
            _plan(
                [
                    _spec("list", ComponentKind.LINKED_LIST, "main", "链表"),
                    _spec("pointers", ComponentKind.POINTERS, "aux", "指针"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "LinkedListView 的协议示例；不声称真实执行。",
        )
    )

    # ---------- Stack ----------
    stack_code = "stack = []\nfor ch in s:\n    if ch == '(':\n        stack.append(ch)\n    elif ch == ')':\n        stack.pop()"
    states = [
        VisualState(kind=VisualKind.STACK, stack=StackState(name="stack", items=[], top=None)),
        VisualState(kind=VisualKind.STACK, stack=StackState(name="stack", items=[1], top=0, pushed_index=0)),
        VisualState(kind=VisualKind.STACK, stack=StackState(name="stack", items=[1, 2], top=1, pushed_index=1)),
        VisualState(kind=VisualKind.STACK, stack=StackState(name="stack", items=[1, 2, 3], top=2, pushed_index=2)),
        VisualState(kind=VisualKind.STACK, stack=StackState(name="stack", items=[1, 2], top=1, popped_value=3)),
    ]
    trace = Trace(
        metadata=_meta("gallery_stack", "栈 · push/pop", VisualKind.STACK, code=stack_code),
        steps=[
            _step(0, StepType.INIT, "空栈", states[0], states[0], code_line=1),
            _step(1, StepType.PUSH, "push 1", states[0], states[1], targets=[1], code_line=4),
            _step(2, StepType.PUSH, "push 2", states[1], states[2], targets=[2], code_line=4),
            _step(3, StepType.PUSH, "push 3", states[2], states[3], targets=[3], code_line=4),
            _step(4, StepType.POP, "pop 3", states[3], states[4], targets=[3], code_line=6),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_stack",
            "协议示例 · 栈",
            trace,
            _plan(
                [
                    _spec("stack", ComponentKind.STACK, "main", "栈"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "StackView 的协议示例；push/pop 状态来自显式状态，不是执行追踪。",
        )
    )

    # ---------- Queue / Deque ----------
    queue_code = "queue = deque()\nqueue.append(start)\nwhile queue:\n    node = queue.popleft()\n    for nxt in graph[node]:\n        queue.append(nxt)"
    q0 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="queue", items=[], front=0, rear=None))
    q1 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="queue", items=[1], front=0, rear=0, enqueued_index=0))
    q2 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="queue", items=[1, 2], front=0, rear=1, enqueued_index=1))
    q3 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="queue", items=[2], front=0, rear=0, dequeued_value=1))
    trace = Trace(
        metadata=_meta("gallery_queue", "队列 · BFS 入队/出队", VisualKind.QUEUE, code=queue_code),
        steps=[
            _step(0, StepType.INIT, "空队列", q0, q0, code_line=1),
            _step(1, StepType.ENQUEUE, "enqueue 1", q0, q1, targets=[1], code_line=2),
            _step(2, StepType.ENQUEUE, "enqueue 2", q1, q2, targets=[2], code_line=6),
            _step(3, StepType.DEQUEUE, "dequeue 1", q2, q3, targets=[1], code_line=4),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_queue",
            "协议示例 · 队列",
            trace,
            _plan(
                [
                    _spec("queue", ComponentKind.QUEUE, "main", "队列"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "QueueView 的协议示例。",
        )
    )
    d0 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="deque", items=[2], front=0, rear=0, deque=True))
    d1 = VisualState(kind=VisualKind.QUEUE, queue=QueueState(name="deque", items=[1, 2, 3], front=0, rear=2, deque=True, enqueued_index=2))
    trace = Trace(
        metadata=_meta("gallery_deque", "双端队列 · 两端操作", VisualKind.QUEUE, code=queue_code),
        steps=[
            _step(0, StepType.INIT, "初始双端队列", d0, d0, code_line=1),
            _step(1, StepType.ENQUEUE, "右端入队 3", d0, d1, targets=[3], code_line=6),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_deque",
            "协议示例 · 双端队列",
            trace,
            _plan(
                [
                    _spec("deque", ComponentKind.DEQUE, "main", "双端队列"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                ]
            ),
            "DequeView 的协议示例；复用 QueueState + deque 标记。",
        )
    )

    # ---------- Set ----------
    set_code = "seen = set()\nfor x in nums:\n    if target - x in seen:\n        return True\n    seen.add(x)"
    set0 = VisualState(kind=VisualKind.SET, set_state=SetState(name="seen", items=[]))
    set1 = VisualState(kind=VisualKind.SET, set_state=SetState(name="seen", items=["2"], highlighted=["2"]))
    set2 = VisualState(kind=VisualKind.SET, set_state=SetState(name="seen", items=["2", "7"], lookup_key="2", lookup_status="hit", highlighted=["2"]))
    set3 = VisualState(kind=VisualKind.SET, set_state=SetState(name="seen", items=["2", "7"], lookup_key="9", lookup_status="miss"))
    trace = Trace(
        metadata=_meta("gallery_set", "集合 · 查找", VisualKind.SET, code=set_code),
        steps=[
            _step(0, StepType.INIT, "空集合", set0, set0, code_line=1),
            _step(1, StepType.INSERT, "加入 2", set0, set1, targets=["2"], code_line=5),
            _step(2, StepType.FOUND, "查找 2 命中", set1, set2, targets=["2"], code_line=3),
            _step(3, StepType.COMPARE, "查找 9 未命中", set2, set3, targets=["9"], code_line=3),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_set",
            "协议示例 · 集合",
            trace,
            _plan(
                [
                    _spec("set", ComponentKind.SET, "main", "集合 seen"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "SetView 通过 HASH_MAP kind 的通用 map 语义展示；协议示例。",
        )
    )

    # ---------- Call stack ----------
    call_code = "def solve(n):\n    if n <= 1:\n        return 1\n    return n * solve(n - 1)\n\nsolve(3)"
    c0 = VisualState(
        kind=VisualKind.STACK,
        stack=StackState(name="call stack", items=["solve(3)"], top=0),
        call_stack=CallStackState(frames=[CallStackFrameState(id="f1", function="solve", line=1, locals={"n": "3"})]),
    )
    c1 = VisualState(
        kind=VisualKind.STACK,
        stack=StackState(name="call stack", items=["solve(3)", "solve(2)"], top=1, pushed_index=1),
        call_stack=CallStackState(
            frames=[
                CallStackFrameState(id="f1", function="solve", line=4, locals={"n": "3"}),
                CallStackFrameState(id="f2", function="solve", line=1, locals={"n": "2"}, parent_id="f1"),
            ]
        ),
    )
    c2 = VisualState(
        kind=VisualKind.STACK,
        stack=StackState(name="call stack", items=["solve(3)", "solve(2)", "solve(1)"], top=2, pushed_index=2),
        call_stack=CallStackState(
            frames=[
                CallStackFrameState(id="f1", function="solve", line=4, locals={"n": "3"}),
                CallStackFrameState(id="f2", function="solve", line=4, locals={"n": "2"}, parent_id="f1"),
                CallStackFrameState(id="f3", function="solve", line=2, locals={"n": "1"}, parent_id="f2"),
            ]
        ),
    )
    trace = Trace(
        metadata=_meta("gallery_call_stack", "调用栈 · 递归", VisualKind.STACK, code=call_code),
        steps=[
            _step(0, StepType.CALL, "调用 solve(3)", c0, c0, targets=["solve(3)"], code_line=6),
            _step(1, StepType.CALL, "调用 solve(2)", c0, c1, targets=["solve(2)"], code_line=4),
            _step(2, StepType.CALL, "调用 solve(1)", c1, c2, targets=["solve(1)"], code_line=2),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_call_stack",
            "协议示例 · 调用栈",
            trace,
            _plan(
                [
                    _spec("callstack", ComponentKind.CALL_STACK, "main", "调用栈"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "CallStackView 的协议示例；调用帧由后端状态块提供。",
        )
    )

    # ---------- Binary search ----------
    search_code = "left, right = 0, len(nums) - 1\nwhile left <= right:\n    mid = (left + right) // 2\n    if nums[mid] == target:\n        return mid\n    elif nums[mid] < target:\n        left = mid + 1\n    else:\n        right = mid - 1\nreturn -1"
    b0 = VisualState(
        kind=VisualKind.ARRAY,
        array=ArrayState(values=[1, 3, 5, 7, 9, 11], pointers={"left": 0, "mid": 2, "right": 5}, active_range=[0, 5], target=7),
    )
    b1 = VisualState(
        kind=VisualKind.ARRAY,
        array=ArrayState(values=[1, 3, 5, 7, 9, 11], pointers={"left": 3, "mid": 4, "right": 5}, active_range=[3, 5], target=7),
    )
    b2 = VisualState(
        kind=VisualKind.ARRAY,
        array=ArrayState(values=[1, 3, 5, 7, 9, 11], pointers={"left": 3, "mid": 3, "right": 5}, active_range=[3, 5], target=7, found_indices=[3]),
    )
    trace = Trace(
        metadata=_meta("gallery_binary_search", "二分查找 · 区间", VisualKind.ARRAY, code=search_code),
        steps=[
            _step(0, StepType.INIT, "初始区间 [0, 5]", b0, b0, code_line=1),
            _step(1, StepType.RANGE_UPDATE, "nums[2] < target，left = 3", b0, b1, targets=[2, 3], code_line=7),
            _step(2, StepType.FOUND, "nums[3] == target", b1, b2, targets=[3], code_line=5),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_binary_search",
            "协议示例 · 二分区间",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组 nums", active_pointer="mid"),
                    _spec("range", ComponentKind.SEARCH_RANGE, "aux", "搜索区间"),
                    _spec("pointers", ComponentKind.POINTERS, "path", "指针"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "SearchRangeView + PointerView 的协议示例；不是 M5 真实执行 trace。",
        )
    )

    # ---------- Array operation demos ----------
    def array_state(
        values: list[int],
        *,
        pointers: dict[str, int] | None = None,
        active_range: list[int] | None = None,
        selected: list[int] | None = None,
        found: list[int] | None = None,
        target: int | None = None,
    ) -> VisualState:
        return VisualState(
            kind=VisualKind.ARRAY,
            array=ArrayState(
                values=values,
                pointers=pointers or {},
                active_range=active_range,
                selected_indices=selected or [],
                found_indices=found or [],
                target=target,
            ),
        )

    # sliding window on array
    w0 = array_state([1, 2, 3, 4, 5], active_range=[0, 2], pointers={"left": 0, "right": 2})
    w1 = array_state([1, 2, 3, 4, 5], active_range=[1, 3], pointers={"left": 1, "right": 3})
    trace = Trace(
        metadata=_meta("gallery_window_array", "数组 · 滑动窗口", VisualKind.ARRAY, code="left = 0\nfor right in range(len(nums)):\n    window += nums[right]\n    while window > limit:\n        window -= nums[left]; left += 1"),
        steps=[
            _step(0, StepType.INIT, "窗口 [0, 2]", w0, w0, code_line=1),
            _step(1, StepType.RANGE_UPDATE, "窗口右移", w0, w1, targets=[1, 3], code_line=3),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_sliding_window",
            "协议示例 · 滑动窗口",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组 nums"),
                    _spec("window", ComponentKind.SLIDING_WINDOW, "path", "滑动窗口"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "SlidingWindowView 读取 array.active_range 的协议示例。",
        )
    )

    # two pointers
    p0 = array_state([1, 2, 4, 7, 11], pointers={"left": 0, "right": 4})
    p1 = array_state([1, 2, 4, 7, 11], pointers={"left": 1, "right": 3}, selected=[1, 3])
    trace = Trace(
        metadata=_meta("gallery_two_pointers", "数组 · 双指针", VisualKind.ARRAY, code="left, right = 0, len(nums) - 1\nwhile left < right:\n    total = nums[left] + nums[right]\n    if total == target:\n        return [left, right]\n    if total < target:\n        left += 1\n    else:\n        right -= 1"),
        steps=[
            _step(0, StepType.INIT, "left=0, right=4", p0, p0, code_line=1),
            _step(1, StepType.POINTER_MOVE, "left 右移", p0, p1, targets=["left", "right"], code_line=6),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_two_pointers",
            "协议示例 · 双指针",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组 nums"),
                    _spec("two", ComponentKind.TWO_POINTERS, "path", "双指针"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "TwoPointersView 读取 array.pointers 的协议示例。",
        )
    )

    # heap
    h0 = array_state([9, 7, 8, 3, 5], selected=[0])
    h1 = array_state([9, 7, 8, 3, 5], selected=[0, 1], found=[0])
    trace = Trace(
        metadata=_meta("gallery_heap", "堆 · 数组布局", VisualKind.ARRAY, code="heap = [9, 7, 8, 3, 5]\n# i -> 2i+1, 2i+2"),
        steps=[
            _step(0, StepType.INIT, "数组作为完全二叉树", h0, h0),
            _step(1, StepType.COMPARE, "比较父节点与子节点", h0, h1, targets=[0, 1]),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_heap",
            "协议示例 · 堆布局",
            trace,
            _plan(
                [
                    _spec("heap", ComponentKind.HEAP, "main", "堆"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                ]
            ),
            "HeapView 读取 array.values 并按堆索引布局；与 ArrayView 共用同一状态。",
        )
    )

    # pointers
    ptr0 = array_state([10, 20, 30, 40], pointers={"i": 1, "j": 3})
    trace = Trace(
        metadata=_meta("gallery_pointers", "数组 · 指针集合", VisualKind.ARRAY, code="i, j = 1, 3\n# 指针位置来自真实状态"),
        steps=[_step(0, StepType.POINTER_MOVE, "i=1, j=3", ptr0, ptr0, targets=["i", "j"])],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_pointers",
            "协议示例 · 通用指针",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组"),
                    _spec("pointers", ComponentKind.POINTERS, "path", "指针"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                ]
            ),
            "PointerView 从 array.pointers 派生的协议示例。",
        )
    )

    # path from array found indices
    path_state = array_state([1, 2, 3, 4], found=[1, 2])
    trace = Trace(
        metadata=_meta("gallery_path", "数组 · 结果路径", VisualKind.ARRAY, code="path = [1, 2]\n# 结果下标"),
        steps=[_step(0, StepType.FOUND, "结果下标 [1, 2]", path_state, path_state, targets=[1, 2])],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_path",
            "协议示例 · 结果路径",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组"),
                    _spec("path", ComponentKind.PATH, "path", "结果路径"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                ]
            ),
            "PathView 读取 array.found_indices 的协议示例。",
        )
    )

    # operation banner only vocabulary
    op_state = array_state([4, 1, 3], selected=[1])
    trace = Trace(
        metadata=_meta("gallery_operation", "通用操作 · 词汇表", VisualKind.ARRAY, code="swap(nums, i, j)"),
        steps=[
            _step(0, StepType.SWAP, "交换 i=0, j=1", op_state, op_state, targets=[0, 1], code_line=1),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_operation",
            "协议示例 · 通用操作",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组"),
                    _spec("operation", ComponentKind.OPERATION, "operation", "当前操作"),
                ]
            ),
            "OperationBanner 的统一操作词汇示例。",
        )
    )

    # hash map protocol sample for completeness
    hm0 = VisualState(kind=VisualKind.ARRAY, array=ArrayState(values=[2, 7, 11, 15]), dict_state=DictState(entries=[]))
    hm1 = VisualState(
        kind=VisualKind.ARRAY,
        array=ArrayState(values=[2, 7, 11, 15], pointers={"i": 1}),
        dict_state=DictState(
            entries=[DictEntryView(key="2", value=0)],
            lookup_key="2",
            lookup_status="hit",
            highlighted_keys=["2"],
        ),
    )
    trace = Trace(
        metadata=_meta("gallery_hash_map", "哈希表 · 查找", VisualKind.ARRAY, code="seen = {}\nfor i, x in enumerate(nums):\n    need = target - x\n    if need in seen:\n        return [seen[need], i]\n    seen[x] = i"),
        steps=[
            _step(0, StepType.INIT, "空哈希表", hm0, hm0, code_line=1),
            _step(1, StepType.FOUND, "查找 2 命中", hm0, hm1, targets=["2"], code_line=4),
        ],
        verified=False,
        verification_notes=["protocol_sample: 非算法执行结果"],
    )
    demos.append(
        _sample(
            "sample_hash_map",
            "协议示例 · 哈希表",
            trace,
            _plan(
                [
                    _spec("array", ComponentKind.ARRAY, "main", "数组 nums"),
                    _spec("hash_map", ComponentKind.HASH_MAP, "aux", "哈希表 seen", key_header="key", value_header="index"),
                    _spec("variables", ComponentKind.VARIABLES, "operation", "变量", max_rows=3),
                    _spec("code", ComponentKind.CODE, "code", "CODE", window=14),
                ]
            ),
            "HashMapView 的协议示例；真实 Two Sum 请看 real_two_sum。",
        )
    )

    return demos


def main() -> int:
    demos = real_demos() + sample_demos()
    seen: set[str] = set()
    for demo in demos:
        if demo["demo_id"] in seen:
            raise SystemExit(f"重复 demo_id: {demo['demo_id']}")
        seen.add(demo["demo_id"])
    payload = {
        "schema_version": "2.0",
        "generated_by": "scripts/m6_build_gallery.py",
        "component_kinds": sorted(
            {component["kind"] for demo in demos for component in demo["visual_plan"]["components"]}
        ),
        "demos": demos,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes, {len(demos)} demos)")
    for demo in demos:
        print(f"  {demo['source']:18s} {demo['demo_id']:28s} steps={len(demo['trace']['steps'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
