"""M7 ComponentCombinationValidator 测试。"""
from __future__ import annotations

from algoviz.analysis.combination import ComponentCombinationValidator
from algoviz.components.capabilities import get_capability_registry
from algoviz.protocol.visual import ComponentKind, ComponentSpec, LayoutBox, VisualPlan


def _validator():
    return ComponentCombinationValidator(get_capability_registry())


def test_exclusive_group_matrix_dp_table() -> None:
    errors, _ = _validator().validate_kinds([ComponentKind.MATRIX, ComponentKind.DP_TABLE])
    assert any("互斥" in error for error in errors)


def test_queue_deque_exclusive() -> None:
    errors, _ = _validator().validate_kinds([ComponentKind.QUEUE, ComponentKind.DEQUE])
    assert any("互斥" in error for error in errors)


def test_too_many_components() -> None:
    kinds = [
        ComponentKind.ARRAY,
        ComponentKind.STRING,
        ComponentKind.STACK,
        ComponentKind.SET,
        ComponentKind.HASH_MAP,
        ComponentKind.QUEUE,
        ComponentKind.TREE,
        ComponentKind.GRAPH,
    ]
    errors, _ = _validator().validate_kinds(kinds)
    assert any("超过" in error for error in errors)


def test_slot_collision_detected() -> None:
    plan = VisualPlan(
        schema_version="0.2",
        components=[
            ComponentSpec(component_id="a", kind=ComponentKind.STACK, slot="aux"),
            ComponentSpec(component_id="b", kind=ComponentKind.SET, slot="aux"),
        ],
        slots={"aux": LayoutBox(x=0, y=0, width=1, height=1), "code": LayoutBox(x=0, y=0, width=0.3, height=1)},
        theme="dark",
    )
    errors, _ = _validator().validate_plan(plan)
    assert any("同一 slot" in error for error in errors)


def test_set_projection_source() -> None:
    registry = get_capability_registry()
    capability = registry.get(ComponentKind.SET)
    assert "set_state" in capability.projection_sources
