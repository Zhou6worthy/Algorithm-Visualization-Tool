"""M7 AlgorithmAnalyzer LLM 路径测试（fake client，不访问真实网络）。"""
from __future__ import annotations

from algoviz.analysis.analyzer import AlgorithmAnalyzer
from algoviz.analysis.code_features import CodeFeatureAnalyzer
from algoviz.config import Settings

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

PROBLEM = {"title": "有效的括号", "description": "", "idea": "", "algorithm": "valid_parentheses"}
CASES = [{"case_id": "c1", "name": "ok", "input_data": {"s": "()"}, "expected_output": True}]

VALID_LLM = {
    "algorithm_key": "valid_parentheses",
    "title": "有效的括号",
    "family": "stack",
    "confidence": 0.9,
    "structures": [
        {"structure_id": "s1", "kind": "string", "variable": "s", "role": "input", "confidence": 0.9},
        {"structure_id": "s2", "kind": "stack", "variable": "stack", "role": "container", "confidence": 0.9},
    ],
    "variables": [
        {"name": "ch", "role": "value", "confidence": 0.8},
        {"name": "stack", "role": "container", "confidence": 0.8},
    ],
    "operations": [
        {"op": "stack_push", "line": 6, "variables": ["stack", "ch"], "confidence": 0.8},
        {"op": "compare", "line": 8, "variables": ["stack"], "confidence": 0.8},
        {"op": "stack_pop", "line": 10, "variables": ["stack"], "confidence": 0.8},
        {"op": "return", "line": 13, "variables": [], "confidence": 0.9},
    ],
    "phases": ["遍历字符"],
    "visual_intent": ["string", "stack", "operation", "variables", "code"],
    "adapter_decision": "synthesize_plan",
}


class FakeAI:
    def __init__(self, result=None, available=True) -> None:
        self.result = result
        self._available = available
        self.last_error = None
        self.purposes: list[str] = []

    @property
    def available(self) -> bool:
        return self._available

    def start_usage(self) -> None:
        pass

    def finish_usage(self) -> dict:
        return {}

    def chat_json(self, system: str, user: str, **kwargs) -> dict | None:
        self.purposes.append(kwargs.get("purpose"))
        return self.result


def _analyzer(result, available=True) -> tuple[AlgorithmAnalyzer, FakeAI]:
    fake = FakeAI(result=result, available=available)
    analyzer = AlgorithmAnalyzer(settings=Settings(), ai_client=fake)
    return analyzer, fake


def test_llm_valid_merges_to_hybrid() -> None:
    analyzer, fake = _analyzer(VALID_LLM)
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    analysis, usage = analyzer.analyze(features, PROBLEM, CASES, source_style="function", use_llm=True)
    assert analysis.source.value == "hybrid"
    assert analysis.confidence == 0.9
    assert analysis.family == "stack"
    assert usage["status"] == "used"
    assert fake.purposes == ["m7_analysis"]


def test_llm_invalid_falls_back_to_static() -> None:
    analyzer, _ = _analyzer({"nonsense": True})
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    analysis, usage = analyzer.analyze(features, PROBLEM, CASES, source_style="function", use_llm=True)
    assert analysis.source.value == "static"
    assert usage["status"] == "failed"


def test_ai_unavailable_returns_static() -> None:
    analyzer, _ = _analyzer(VALID_LLM, available=False)
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    analysis, usage = analyzer.analyze(features, PROBLEM, CASES, source_style="function", use_llm=True)
    assert analysis.source.value == "static"
    assert usage["status"] == "unused"


def test_llm_none_result_falls_back() -> None:
    analyzer, _ = _analyzer(None)
    features = CodeFeatureAnalyzer().analyze(VALID_PAREN, source_style="function")
    analysis, _ = analyzer.analyze(features, PROBLEM, CASES, source_style="function", use_llm=True)
    assert analysis.source.value == "static"
