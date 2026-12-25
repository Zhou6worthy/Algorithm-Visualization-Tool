"""M7 ComponentMatcher 测试：组件选择与 VisualPlan 生成。"""
from __future__ import annotations

from algoviz.analysis.code_features import CodeFeatureAnalyzer
from algoviz.analysis.matcher import ComponentMatcher
from algoviz.analysis.analyzer import AlgorithmAnalyzer

VALID_PAREN = '''def is_valid(s):
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            return False
    return not stack
'''

TWO_SUM = '''def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return [seen[need], i]
        seen[x] = i
    return []
'''

ARRAY_SCAN = '''def max_value(nums):
    best = nums[0]
    for x in nums:
        if x > best:
            best = x
    return best
'''

NO_STRUCTURE = "def inc(x):\n    return x + 1"


def _proposal(source, algorithm="auto"):
    problem = {"title": "t", "description": "", "idea": "", "algorithm": algorithm}
    features = CodeFeatureAnalyzer().analyze(source, source_style="function")
    analysis, _ = AlgorithmAnalyzer().analyze(features, problem, [], source_style="function", use_llm=False)
    return ComponentMatcher().match(analysis, features)


def test_array_scan_selects_array() -> None:
    proposal = _proposal(ARRAY_SCAN)
    kinds = {c.kind.value for c in proposal.visual_plan.components}
    assert "array" in kinds
    assert "code" in kinds
    assert proposal.fallback_used is False


def test_two_sum_selects_hash_map() -> None:
    proposal = _proposal(TWO_SUM, algorithm="two_sum")
    kinds = {c.kind.value for c in proposal.visual_plan.components}
    assert "array" in kinds
    assert "hash_map" in kinds


def test_valid_paren_selects_stack_and_drops_map() -> None:
    proposal = _proposal(VALID_PAREN, algorithm="valid_parentheses")
    kinds = {c.kind.value for c in proposal.visual_plan.components}
    assert "string" in kinds
    assert "stack" in kinds
    assert "hash_map" not in kinds  # pairs 因槽位不足被丢弃
    assert any(m.kind.value == "hash_map" and not m.selected for m in proposal.matches)


def test_no_structure_falls_back() -> None:
    proposal = _proposal(NO_STRUCTURE)
    assert proposal.fallback_used is True
    assert proposal.layout_template == "fallback_code_vars"
    kinds = {c.kind.value for c in proposal.visual_plan.components}
    assert "custom" in kinds
    assert "code" in kinds


def test_visual_plan_is_valid() -> None:
    proposal = _proposal(VALID_PAREN, algorithm="valid_parentheses")
    plan = proposal.visual_plan
    assert plan is not None
    assert plan.schema_version == "0.2"
    assert plan.components
    assert all(component.slot in plan.slots for component in plan.components)
