"""M7 CanonicalHasher：统一的版本哈希规则。

原则：
- 源码 hash 直接对原始 UTF-8 字节做 SHA-256，不做任何格式化；
- 题目/用例/绑定/计划等 JSON 做稳定规范化（key 排序、固定分隔符、
  换行归一、NFC），再套域前缀做 SHA-256；
- ``None`` 与空字符串严格区分，不合并。
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

_SCHEMA_PREFIX = "algoviz:m7"


def _normalize(value: Any) -> Any:
    """规范化一个 JSON 值：文本统一换行 + NFC；dict 按 key 排序；list 保序。"""
    if isinstance(value, str):
        text = value.replace("\r\n", "\n").replace("\r", "\n")
        return unicodedata.normalize("NFC", text)
    if isinstance(value, dict):
        return {str(key): _normalize(item) for key, item in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(
        _normalize(value),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
    )


class CanonicalHasher:
    """域前缀 + 稳定 JSON 规范化，避免不同对象类型之间的 hash 碰撞。"""

    @staticmethod
    def source_hash(source: str) -> str:
        return hashlib.sha256(source.encode("utf-8")).hexdigest()

    @staticmethod
    def problem_hash(problem: dict[str, Any]) -> str:
        payload = {
            "title": problem.get("title", ""),
            "description": problem.get("description", ""),
            "idea": problem.get("idea", ""),
            "algorithm": problem.get("algorithm", ""),
        }
        return CanonicalHasher._domain("problem", payload)

    @staticmethod
    def cases_hash(cases: list[dict[str, Any]]) -> str:
        payload = [
            {
                "case_id": case.get("case_id"),
                "name": case.get("name", ""),
                "input_data": case.get("input_data", {}),
                "expected_output": case.get("expected_output"),
                "source": case.get("source", "user"),
                "description": case.get("description", ""),
            }
            for case in cases
        ]
        return CanonicalHasher._domain("cases", payload)

    @staticmethod
    def snapshot_hash(
        *,
        source: str,
        problem: dict[str, Any],
        cases: list[dict[str, Any]],
        entry_point: str,
        source_style: str,
        input_binding: dict[str, Any],
    ) -> str:
        payload = {
            "source_hash": CanonicalHasher.source_hash(source),
            "problem_hash": CanonicalHasher.problem_hash(problem),
            "cases_hash": CanonicalHasher.cases_hash(cases),
            "entry_point": entry_point,
            "source_style": source_style,
            "language": "python",
            "input_binding": input_binding,
        }
        return CanonicalHasher._domain("snapshot", payload)

    @staticmethod
    def analysis_hash(analysis: Any) -> str:
        return CanonicalHasher._domain("analysis", CanonicalHasher._dump(analysis))

    @staticmethod
    def visual_plan_hash(plan: Any) -> str:
        return CanonicalHasher._domain("visual_plan", CanonicalHasher._dump(plan))

    @staticmethod
    def semantic_plan_hash(plan: Any) -> str:
        return CanonicalHasher._domain("semantic_plan", CanonicalHasher._dump(plan))

    @staticmethod
    def _dump(model: Any) -> Any:
        if hasattr(model, "model_dump"):
            return model.model_dump(mode="json")
        return model

    @staticmethod
    def _domain(domain: str, value: Any) -> str:
        return hashlib.sha256(
            f"{_SCHEMA_PREFIX}:{domain}:1\n".encode("utf-8") + canonical_json(value).encode("utf-8")
        ).hexdigest()
