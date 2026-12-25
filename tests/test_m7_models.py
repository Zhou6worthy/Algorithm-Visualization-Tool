"""M7 协议模型测试：VisualKind.CUSTOM、SemanticKind、CodeFeatures、SemanticPlan。"""
from __future__ import annotations

import pytest

from algoviz.analysis.code_features import CodeFeatureAnalyzer
from algoviz.analysis.validator import SemanticPlanValidator
from algoviz.protocol.analysis import (
    AlgorithmAnalysis,
    AnalysisBundle,
    AnalysisStatus,
    Criticality,
    ReviewDecision,
    SemanticPlan,
    SemanticRule,
    StepTypeMapping,
)
from algoviz.protocol.events import CustomState, StepType, VisualKind, VisualState
from algoviz.protocol.execution import SemanticKind

VALID_PAREN = '''def is_valid(s):
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        else:
            if not stack or stack[-1] != ch:
                return False
            stack.pop()
    return not stack
'''


def test_visual_kind_custom_and_custom_state() -> None:
    assert VisualKind.CUSTOM == "custom"
    state = VisualState(kind=VisualKind.CUSTOM, custom=CustomState(note="L0", reason="无结构"))
    assert state.custom is not None
    assert state.custom.note == "L0"


def test_visual_state_requires_block() -> None:
    with pytest.raises(Exception):
        VisualState(kind=VisualKind.STRING)


def test_semantic_kind_extensions() -> None:
    assert SemanticKind.STACK_PUSH == "stack_push"
    assert SemanticKind.STACK_POP == "stack_pop"
    assert SemanticKind.SET_ADD == "set_add"
    assert SemanticKind.SET_REMOVE == "set_remove"
    assert SemanticKind.RANGE_UPDATE == "range_update"


def test_code_features_round_trip() -> None:
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    assert features.function_name == "is_valid"
    assert features.args == ["s"]
    assert features.returns == 2
    assert features.source_lines >= 10
    kinds = {c.kind.value for c in features.container_candidates}
    assert "stack" in kinds
    assert features.source_hash


def test_analysis_bundle_requires_project_id() -> None:
    with pytest.raises(Exception):
        AnalysisBundle(analysis_id="a1", snapshot=None)  # type: ignore[arg-type]


def test_semantic_plan_round_trip_and_validation() -> None:
    plan = SemanticPlan(
        plan_id="vp1",
        primary_visual_kind=VisualKind.STRING,
        rules=[
            SemanticRule(
                rule_id="push",
                criticality=Criticality.CORE,
                op_kind=SemanticKind.STACK_PUSH,
            )
        ],
        required_core_rules=["push"],
        step_type_map=[StepTypeMapping(semantic_kind=SemanticKind.STACK_PUSH, step_type=StepType.PUSH)],
    )
    assert plan.primary_visual_kind == VisualKind.STRING
    assert SemanticPlanValidator().validate(plan) == []


def test_semantic_plan_rejects_bad_mapping() -> None:
    plan = SemanticPlan(
        plan_id="vp2",
        primary_visual_kind=VisualKind.STRING,
        rules=[SemanticRule(rule_id="push", criticality=Criticality.CORE, op_kind=SemanticKind.STACK_PUSH)],
        required_core_rules=["push"],
        step_type_map=[StepTypeMapping(semantic_kind=SemanticKind.STACK_PUSH, step_type=StepType.COMPARE)],
    )
    errors = SemanticPlanValidator().validate(plan)
    assert any("非法映射" in error for error in errors)


def test_enums() -> None:
    assert AnalysisStatus.PARTIALLY_CONFIRMED == "partially_confirmed"
    assert ReviewDecision.NOT_APPLICABLE == "not_applicable"
