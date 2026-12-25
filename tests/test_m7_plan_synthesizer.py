from __future__ import annotations

import pytest

from algoviz.analysis import CodeFeatureAnalyzer, PatternPlanSynthesizer, PlanInterpreter, PlanTraceAdapter, SemanticPlanValidator
from algoviz.execution.orchestrator import M1Executor
from algoviz.protocol.execution import SemanticKind


STACK_SOURCE = '''def check(s):
    stack = []
    for ch in s:
        if ch == "(":
            stack.append(ch)
        else:
            if stack:
                stack.pop()
    return not stack
'''

ARRAY_SOURCE = '''def total(nums):
    result = 0
    for value in nums:
        result += value
    return result
'''

HASH_SOURCE = '''def find(nums, target):
    seen = {}
    for value in nums:
        if value in seen:
            return seen[value]
        seen[value] = value
    return None
'''


@pytest.mark.parametrize(
    ("source", "expected_kind", "required_ops"),
    [
        (STACK_SOURCE, "stack", {SemanticKind.STACK_PUSH, SemanticKind.STACK_POP}),
        (ARRAY_SOURCE, "array", {SemanticKind.VISIT}),
        (HASH_SOURCE, "hash", {SemanticKind.HASH_LOOKUP, SemanticKind.HASH_INSERT}),
    ],
)
def test_synthesizes_only_supported_deterministic_patterns(source: str, expected_kind: str, required_ops: set[SemanticKind]) -> None:
    features = CodeFeatureAnalyzer().analyze(source)
    plan = PatternPlanSynthesizer().synthesize(features)
    assert plan is not None
    assert plan.plan_id == f"pattern_{expected_kind}_v1"
    assert required_ops.issubset({rule.op_kind for rule in plan.rules})
    assert SemanticPlanValidator().validate(plan) == []


def test_unsupported_and_ambiguous_sources_return_no_plan() -> None:
    features = CodeFeatureAnalyzer().analyze("def f(x):\n    return x * 2\n")
    assert PatternPlanSynthesizer().synthesize(features) is None


def test_indexed_list_pop_is_not_misclassified_as_stack() -> None:
    source = "def f(items):\n    items.append(1)\n    return items.pop(0)\n"
    plan = PatternPlanSynthesizer().synthesize(CodeFeatureAnalyzer().analyze(source))
    assert plan is None


def test_generated_stack_plan_uses_after_evidence_for_mutations() -> None:
    features = CodeFeatureAnalyzer().analyze(STACK_SOURCE)
    plan = PatternPlanSynthesizer().synthesize(features)
    assert plan is not None
    mutations = [rule for rule in plan.rules if rule.op_kind in {SemanticKind.STACK_PUSH, SemanticKind.STACK_POP}]
    assert mutations and all(rule.requires_after for rule in mutations)
    assert all(rule.criticality.value == "auxiliary" for rule in mutations)


@pytest.mark.parametrize(
    ("source", "args", "input_data", "expected", "expected_kinds"),
    [
        (ARRAY_SOURCE, [[2, 3]], {"nums": [2, 3]}, 5, {SemanticKind.VISIT}),
        (HASH_SOURCE, [[1, 4, 2], 4], {"nums": [1, 4, 2], "target": 4}, 1,
         {SemanticKind.HASH_LOOKUP, SemanticKind.HASH_INSERT}),
        (STACK_SOURCE, ["()"], {"s": "()"}, True,
         {SemanticKind.STACK_PUSH, SemanticKind.STACK_POP}),
    ],
)
def test_array_and_hash_plans_interpret_real_execution(tmp_path, source, args, input_data, expected, expected_kinds) -> None:
    features = CodeFeatureAnalyzer().analyze(source)
    plan = PatternPlanSynthesizer().synthesize(features)
    assert plan is not None
    run = M1Executor(tmp_path).run_function(
        name=plan.plan_id, source=source, style="function", entry_point=features.function_name,
        args=args, input_data=input_data, expected_output=expected, check_output=True,
        semantic=PlanInterpreter(plan), trace_adapter=PlanTraceAdapter(plan), algorithm_hint=plan.plan_id,
    )
    assert run.execution.validation.trace_verified
    assert expected_kinds.issubset({operation.kind for operation in run.execution.semantic_ops})
    assert run.trace.metadata.execution_trace_id == run.execution.trace_id
    assert all(step.meta["evidence_event_ids"] for step in run.trace.steps)
