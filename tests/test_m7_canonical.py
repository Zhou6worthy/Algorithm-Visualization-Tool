"""M7 CanonicalHasher 测试：稳定、可复现、区分 None 与空字符串。"""
from __future__ import annotations

from algoviz.analysis.canonical import CanonicalHasher, canonical_json


def test_source_hash_stable_and_sensitive() -> None:
    assert CanonicalHasher.source_hash("def f():\n    return 1") == CanonicalHasher.source_hash("def f():\n    return 1")
    assert CanonicalHasher.source_hash("def f():\n    return 1") != CanonicalHasher.source_hash("def f():\n    return 2")


def test_source_hash_not_formatted() -> None:
    a = "def f():\n    return 1"
    b = "def f():\n        return 1"  # 缩进不同
    assert CanonicalHasher.source_hash(a) != CanonicalHasher.source_hash(b)


def test_canonical_json_key_order_independent() -> None:
    assert canonical_json({"a": 1, "b": 2}) == canonical_json({"b": 2, "a": 1})


def test_canonical_json_none_vs_empty_string() -> None:
    assert canonical_json({"x": None}) != canonical_json({"x": ""})


def test_canonical_json_newline_normalized() -> None:
    assert canonical_json({"t": "a\r\nb"}) == canonical_json({"t": "a\nb"})


def test_snapshot_hash_changes_with_input() -> None:
    problem = {"title": "T", "description": "", "idea": "", "algorithm": "auto"}
    cases = [{"case_id": "c1", "name": "n", "input_data": {"s": "()"}, "expected_output": True, "source": "user", "description": ""}]
    base = dict(source="def f(s):\n    return True", problem=problem, cases=cases, entry_point="f", source_style="function", input_binding={})
    h1 = CanonicalHasher.snapshot_hash(**base)
    assert h1 == CanonicalHasher.snapshot_hash(**base)

    h2 = CanonicalHasher.snapshot_hash(**{**base, "source": "def f(s):\n    return False"})
    assert h1 != h2

    h3 = CanonicalHasher.snapshot_hash(**{**base, "cases": [dict(cases[0], expected_output=False)]})
    assert h1 != h3

    h4 = CanonicalHasher.snapshot_hash(**{**base, "entry_point": "g"})
    assert h1 != h4

    h5 = CanonicalHasher.snapshot_hash(**{**base, "input_binding": {"mode": "by_position"}})
    assert h1 != h5


def test_cases_order_matters() -> None:
    cases_a = [
        {"case_id": "a", "name": "a", "input_data": {}, "expected_output": 1, "source": "user", "description": ""},
        {"case_id": "b", "name": "b", "input_data": {}, "expected_output": 2, "source": "user", "description": ""},
    ]
    cases_b = list(reversed(cases_a))
    assert CanonicalHasher.cases_hash(cases_a) != CanonicalHasher.cases_hash(cases_b)
