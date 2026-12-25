"""M7 InputBinder 测试：支持范围与明确失败，不猜测绑定。"""
from __future__ import annotations

import pytest

from algoviz.analysis.input_binder import InputBinder, InputBinderError


def test_bind_by_name() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def two_sum(nums, target):\n    return []", "function")
    result = binder.bind({"nums": [1, 2], "target": 9}, sig)
    assert result.ok
    assert result.ordered_args == [[1, 2], 9]


def test_bind_single_param_valid_paren() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def is_valid(s):\n    return True", "function")
    result = binder.bind({"s": "()"}, sig)
    assert result.ok
    assert result.ordered_args == ["()"]


def test_trailing_default_omitted() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a, b=1):\n    return a", "function")
    result = binder.bind({"a": 10}, sig)
    assert result.ok
    assert result.ordered_args == [10]


def test_missing_required_unsupported() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a, b):\n    return a", "function")
    result = binder.bind({"a": 10}, sig)
    assert not result.ok
    assert "缺少必需参数" in result.unsupported_reason


def test_extra_key_unsupported() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a):\n    return a", "function")
    result = binder.bind({"a": 1, "b": 2}, sig)
    assert not result.ok
    assert "多余" in result.unsupported_reason


def test_keyword_only_unsupported() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a, *, b):\n    return a", "function")
    result = binder.bind({"a": 1, "b": 2}, sig)
    assert not result.ok
    assert "keyword-only" in result.unsupported_reason


def test_varargs_unsupported() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a, *args):\n    return a", "function")
    result = binder.bind({"a": 1}, sig)
    assert not result.ok
    assert "*args" in result.unsupported_reason


def test_class_method_skips_self() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("class Solution:\n    def is_valid(self, s):\n        return True", "leetcode_class")
    assert sig.entry_point == "Solution.is_valid"
    result = binder.bind({"s": "()"}, sig)
    assert result.ok
    assert result.ignored_self
    assert result.ordered_args == ["()"]


def test_by_position_requires_explicit_keys() -> None:
    binder = InputBinder()
    sig = binder.extract_signature("def f(a, b):\n    return a", "function")
    result = binder.bind({"x": 1, "y": 2}, sig, mode="by_position")
    assert not result.ok
    assert "ordered_source_keys" in result.unsupported_reason
    result2 = binder.bind({"x": 1, "y": 2}, sig, mode="by_position", ordered_source_keys=["x", "y"])
    assert result2.ok
    assert result2.ordered_args == [1, 2]


def test_missing_entry_raises() -> None:
    binder = InputBinder()
    with pytest.raises(InputBinderError):
        binder.extract_signature("x = 1", "function")
