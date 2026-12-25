"""M6 统一视觉协议 v2 测试。"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from algoviz.protocol.events import (
    AnimationStep,
    Annotation,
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
    VisualKind,
    VisualState,
)
from algoviz.protocol.visual import (
    ComponentKind,
    ComponentSpec,
    LayoutBox,
    VisualPlan,
)


def _box() -> LayoutBox:
    return LayoutBox(x=0, y=0, width=1, height=1)


def _metadata(kind: VisualKind) -> TraceMetadata:
    return TraceMetadata(
        algorithm="unit",
        title="unit",
        category="custom",
        visual_kind=kind,
        source=InputSource.PRESET,
        complexity=Complexity(time="O(1)", space="O(1)"),
    )


def test_legacy_array_state_still_parses_and_new_highlights_are_optional() -> None:
    state = VisualState(kind=VisualKind.ARRAY, array=ArrayState(values=[3, 1, 2]))
    payload = state.model_dump(mode="json")
    assert payload["array"]["selected_indices"] == []
    assert payload["array"]["visited_indices"] == []
    assert payload["array"]["inactive_indices"] == []
    assert VisualState.model_validate(payload) == state


def test_new_structure_blocks_round_trip() -> None:
    states = [
        VisualState(
            kind=VisualKind.STRING,
            string=StringState(
                value="abc",
                pointers={"left": 0, "right": 2},
                active_range=[0, 2],
                matched_indices=[2],
                pattern="ab",
            ),
        ),
        VisualState(
            kind=VisualKind.LINKED_LIST,
            linked_list=LinkedListState(
                nodes=[
                    LinkedListNodeState(id="n1", value=1, next="n2"),
                    LinkedListNodeState(id="n2", value=2),
                ],
                head="n1",
                pointers={"cur": "n1"},
            ),
        ),
        VisualState(
            kind=VisualKind.STACK,
            stack=StackState(items=[1, 2], top=1, pushed_index=1),
        ),
        VisualState(
            kind=VisualKind.QUEUE,
            queue=QueueState(items=[1, 2], front=0, rear=1, enqueued_index=1),
        ),
        VisualState(
            kind=VisualKind.SET,
            set_state=SetState(items=["a"], lookup_key="a", lookup_status="hit", highlighted=["a"]),
        ),
        VisualState(
            kind=VisualKind.ARRAY,
            array=ArrayState(values=[1]),
            call_stack=CallStackState(
                frames=[CallStackFrameState(id="f1", function="solve", line=1, locals={"n": "1"})]
            ),
            pointers=[PointerView(name="i", index=0)],
            annotations=[Annotation(text="note", kind="step")],
        ),
    ]
    for state in states:
        payload = state.model_dump(mode="json")
        assert VisualState.model_validate(payload) == state


def test_kind_requires_its_own_block() -> None:
    with pytest.raises(ValidationError, match="缺少 string"):
        VisualState(kind=VisualKind.STRING)
    with pytest.raises(ValidationError, match="缺少 set_state"):
        VisualState(kind=VisualKind.SET)
    with pytest.raises(ValidationError, match="缺少 stack"):
        VisualState(kind=VisualKind.STACK)


def test_operation_vocabulary_is_additive() -> None:
    old = {"init", "compare", "swap", "update", "visit", "push", "pop", "enqueue", "dequeue"}
    new = {"insert", "delete", "pointer_move", "range_update", "dp_update", "node_visit", "edge_visit", "call", "return"}
    values = {item.value for item in StepType}
    assert old <= values
    assert new <= values


def test_visual_plan_accepts_0_1_and_0_2_and_rejects_bad_references() -> None:
    old = VisualPlan(
        schema_version="0.1",
        components=[ComponentSpec(component_id="code", kind=ComponentKind.CODE, slot="right")],
        slots={"right": _box()},
    )
    new = VisualPlan(
        schema_version="0.2",
        components=[ComponentSpec(component_id="code", kind=ComponentKind.CODE, slot="right")],
        slots={"right": _box()},
    )
    assert old.schema_version == "0.1"
    assert new.schema_version == "0.2"

    with pytest.raises(ValidationError):
        VisualPlan(
            components=[
                ComponentSpec(component_id="same", kind=ComponentKind.CODE, slot="right"),
                ComponentSpec(component_id="same", kind=ComponentKind.ARRAY, slot="right"),
            ],
            slots={"right": _box()},
        )
    with pytest.raises(ValidationError):
        VisualPlan(
            components=[ComponentSpec(component_id="code", kind=ComponentKind.CODE, slot="missing")],
            slots={"right": _box()},
        )


def test_trace_with_new_visual_kind_validates_contiguous_steps() -> None:
    state = VisualState(kind=VisualKind.STRING, string=StringState(value="ab"))
    step = AnimationStep(
        step_id=0,
        type=StepType.VISIT,
        targets=[0],
        description="访问字符",
        code_line=1,
        state_before=state,
        state_after=state,
    )
    trace = Trace(metadata=_metadata(VisualKind.STRING), steps=[step])
    assert trace.steps[0].state_after.kind == VisualKind.STRING

    with pytest.raises(ValidationError, match="step_id"):
        Trace(metadata=_metadata(VisualKind.STRING), steps=[step.model_copy(update={"step_id": 1})])


def test_visual_state_can_combine_multiple_structures() -> None:
    """主结构 + 辅助结构共存，不丢真实执行信息。"""
    state = VisualState(
        kind=VisualKind.ARRAY,
        array=ArrayState(values=[1, 2, 3], pointers={"i": 1}),
        stack=StackState(items=[1], top=0),
        queue=QueueState(items=[2, 3], front=0, rear=1),
        dict_state=DictState(entries=[DictEntryView(key="1", value=0)]),
    )
    assert state.array is not None
    assert state.stack is not None
    assert state.queue is not None
    assert state.dict_state is not None
    assert VisualState.model_validate(state.model_dump(mode="json")) == state
