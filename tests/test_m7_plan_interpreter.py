"""M7-4A-1: teacher plan against real Valid Parentheses execution traces."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from algoviz.analysis import PlanInterpreter, PlanTraceAdapter
from algoviz.execution.orchestrator import M1Executor
from algoviz.protocol.analysis import SemanticPlan
from algoviz.protocol.events import StepType


ROOT = Path(__file__).parent
PLAN = SemanticPlan.model_validate_json((ROOT / "fixtures/m7/valid_parentheses_semantic_plan.json").read_text(encoding="utf-8"))
CASES = json.loads((ROOT / "fixtures/m7/valid_parentheses_cases.json").read_text(encoding="utf-8"))
SOURCE = (ROOT / "fixtures/m7/valid_parentheses_solution.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case_id"])
def test_teacher_plan_uses_real_execution_for_all_pilot_cases(tmp_path: Path, case: dict) -> None:
    run = M1Executor(tmp_path).run_function(
        name=case["case_id"], source=SOURCE, style="function", entry_point="is_valid",
        args=[case["input_data"]["s"]], input_data=case["input_data"],
        expected_output=case["expected_output"], check_output=True,
        semantic=PlanInterpreter(PLAN), trace_adapter=PlanTraceAdapter(PLAN),
        algorithm_hint="valid_parentheses",
    )
    execution, animation = run.execution, run.trace
    assert execution.validation.trace_verified
    assert execution.result.actual_output == case["expected_output"]
    assert animation.metadata.execution_trace_id == execution.trace_id
    assert animation.steps
    for step in animation.steps:
        assert step.meta["evidence_event_ids"]
        assert all(1 <= event_id <= len(execution.events) for event_id in step.meta["evidence_event_ids"])
        if step.visual_action in {"stack_push", "stack_pop"}:
            assert step.state_before.stack is not None and step.state_after.stack is not None
            assert step.state_before.stack.items != step.state_after.stack.items


def test_plan_emits_push_pop_compare_and_return_steps(tmp_path: Path) -> None:
    run = M1Executor(tmp_path).run_function(
        name="nested", source=SOURCE, style="function", entry_point="is_valid",
        args=["([])"], input_data={"s": "([])"}, expected_output=True, check_output=True,
        semantic=PlanInterpreter(PLAN), trace_adapter=PlanTraceAdapter(PLAN),
        algorithm_hint="valid_parentheses",
    )
    types = [step.type for step in run.trace.steps]
    assert StepType.PUSH in types
    assert StepType.POP in types
    assert StepType.COMPARE in types
    assert StepType.RETURN in types


def test_missing_core_rule_withholds_all_semantic_steps(tmp_path: Path) -> None:
    strict_plan = PLAN.model_copy(update={"required_core_rules": ["return_value", "stack_push"]})
    run = M1Executor(tmp_path).run_function(
        name="empty_core_gap", source=SOURCE, style="function", entry_point="is_valid",
        args=[""], input_data={"s": ""}, expected_output=True, check_output=True,
        semantic=PlanInterpreter(strict_plan), trace_adapter=PlanTraceAdapter(strict_plan),
        algorithm_hint="valid_parentheses",
    )
    assert run.execution.semantic_quality == "generic"
    assert all(step.type == StepType.NOTE for step in run.trace.steps)
    assert all(step.visual_action == "generic_line" for step in run.trace.steps)
