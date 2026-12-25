"""M7 CodeFeatureAnalyzer 测试。"""
from __future__ import annotations

from algoviz.analysis.code_features import CodeFeatureAnalyzer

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


def test_valid_paren_features() -> None:
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    assert features.function_name == "is_valid"
    assert features.args == ["s"]
    assert features.returns == 3
    assert features.loops, "应检测到 for 循环"
    assert features.branches, "应检测到 if 分支"
    stack = [c for c in features.container_candidates if c.variable == "stack"]
    assert stack and stack[0].kind.value == "stack"
    pairs = [c for c in features.container_candidates if c.variable == "pairs"]
    assert pairs and pairs[0].kind.value == "map"
    assert not features.has_recursion


def test_recursion_detected() -> None:
    features = CodeFeatureAnalyzer().analyze("def fib(n):\n    if n < 2:\n        return n\n    return fib(n-1) + fib(n-2)", source_style="function")
    assert features.has_recursion


def test_array_candidate() -> None:
    features = CodeFeatureAnalyzer().analyze("def f(nums):\n    out = []\n    for x in nums:\n        out.append(x)\n    return out", source_style="function")
    arrays = [c for c in features.container_candidates if c.kind.value == "array"]
    assert any(c.variable in {"nums", "out"} for c in arrays)
