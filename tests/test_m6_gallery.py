"""M6 组件实验室演示数据测试。

必须区分真实执行与协议示例；不能把 protocol_sample 描述成算法执行。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from algoviz.components.capabilities import get_capability_registry
from algoviz.protocol.events import Trace, VisualKind
from algoviz.protocol.visual import VisualPlan

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "frontend" / "src" / "gallery" / "demos.json"


@pytest.fixture(scope="module")
def payload() -> dict:
    return json.loads(DEMOS.read_text(encoding="utf-8"))


def test_gallery_is_valid_and_ids_are_unique(payload: dict) -> None:
    assert payload["schema_version"] == "2.0"
    demos = payload["demos"]
    assert len(demos) >= 15
    ids = [demo["demo_id"] for demo in demos]
    assert len(ids) == len(set(ids))
    for demo in demos:
        assert demo["source"] in {"real_execution", "protocol_sample"}
        assert demo["description"]
        plan = VisualPlan.model_validate(demo["visual_plan"])
        trace = Trace.model_validate(demo["trace"])
        assert plan.components
        assert trace.steps
        assert trace.metadata.code is not None
        # 每个组件 kind 都必须在能力目录中。
        for component in plan.components:
            assert get_capability_registry().has(component.kind), component.kind


def test_protocol_samples_are_not_marked_as_verified_execution(payload: dict) -> None:
    for demo in payload["demos"]:
        if demo["source"] == "protocol_sample":
            assert demo["verified"] is False
            assert any("protocol_sample" in note for note in demo["trace"]["verification_notes"])
        else:
            trace = Trace.model_validate(demo["trace"])
            assert trace.metadata.visual_kind in {
                VisualKind.ARRAY,
                VisualKind.TREE,
                VisualKind.GRAPH,
                VisualKind.MATRIX,
            }


def test_real_execution_covers_new_visual_components(payload: dict) -> None:
    real = [demo for demo in payload["demos"] if demo["source"] == "real_execution"]
    kinds = {component["kind"] for demo in real for component in demo["visual_plan"]["components"]}
    assert {"array", "binary_tree", "graph", "dp_table", "path", "weighted_graph"} <= kinds
    assert any(demo["algorithm"] == "two_sum" for demo in real)
    assert any(demo["algorithm"] == "dijkstra" for demo in real)
    assert any(demo["algorithm"] == "knapsack_01" for demo in real)


def test_protocol_samples_cover_linear_structures(payload: dict) -> None:
    samples = [demo for demo in payload["demos"] if demo["source"] == "protocol_sample"]
    kinds = {component["kind"] for demo in samples for component in demo["visual_plan"]["components"]}
    assert {"string", "linked_list", "stack", "queue", "deque", "set", "call_stack"} <= kinds
    assert {"sliding_window", "two_pointers", "pointers", "operation", "search_range"} <= kinds


def test_steps_are_contiguous_and_state_kind_matches_metadata(payload: dict) -> None:
    for demo in payload["demos"]:
        trace = Trace.model_validate(demo["trace"])
        assert [step.step_id for step in trace.steps] == list(range(len(trace.steps)))
        for step in trace.steps:
            assert step.state_before.kind == trace.metadata.visual_kind
            assert step.state_after.kind == trace.metadata.visual_kind


def test_real_tree_and_graph_traces_have_real_states(payload: dict) -> None:
    by_id = {demo["demo_id"]: demo for demo in payload["demos"]}
    tree = Trace.model_validate(by_id["real_tree_inorder"]["trace"])
    assert tree.metadata.visual_kind == VisualKind.TREE
    assert any(step.state_after.tree and step.state_after.tree.nodes for step in tree.steps)

    graph = Trace.model_validate(by_id["real_bfs"]["trace"])
    assert graph.metadata.visual_kind == VisualKind.GRAPH
    assert any(step.state_after.graph and step.state_after.graph.nodes for step in graph.steps)

    dp = Trace.model_validate(by_id["real_knapsack"]["trace"])
    assert dp.metadata.visual_kind == VisualKind.MATRIX
    assert any(step.state_after.matrix and step.state_after.matrix.table for step in dp.steps)
