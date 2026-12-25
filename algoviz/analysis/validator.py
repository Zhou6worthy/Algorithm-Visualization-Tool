"""M7 AnalysisValidator：校验分析结果与 AST 事实的一致性（不保证算法正确性）。"""
from __future__ import annotations

from typing import Any

from ..protocol.analysis import (
    AlgorithmAnalysis,
    AnalysisValidation,
    CodeFeatures,
    SemanticPlan,
)
from ..protocol.execution import SemanticKind

# M7 允许的 SemanticKind -> StepType 映射（与架构 5.6.2 一致）。
ALLOWED_STEP_TYPE_MAP = {
    SemanticKind.INIT: "init",
    SemanticKind.VISIT: "visit",
    SemanticKind.COMPARE: "compare",
    SemanticKind.HASH_LOOKUP: "compare",
    SemanticKind.HASH_INSERT: "insert",
    SemanticKind.POINTER_MOVE: "pointer_move",
    SemanticKind.DP_UPDATE: "dp_update",
    SemanticKind.TREE_VISIT: "node_visit",
    SemanticKind.GRAPH_RELAX: "relax",
    SemanticKind.RETURN: "return",
    SemanticKind.COMPLETE: "complete",
    SemanticKind.GENERIC_LINE: "note",
    SemanticKind.STACK_PUSH: "push",
    SemanticKind.STACK_POP: "pop",
    SemanticKind.SET_ADD: "insert",
    SemanticKind.SET_REMOVE: "delete",
    SemanticKind.RANGE_UPDATE: "range_update",
}

# 禁止出现在分析结果里的“执行结果/越权”字段。
_FORBIDDEN_KEYS = {"execution", "trace", "output", "result", "animation", "expected_output"}


class AnalysisValidator:
    def __init__(self, capability_kinds: list[str], existing_profile_keys: list[str]) -> None:
        self.capability_kinds = set(capability_kinds)
        self.existing_profile_keys = set(existing_profile_keys)

    def validate(self, analysis: AlgorithmAnalysis, features: CodeFeatures) -> AnalysisValidation:
        errors: list[str] = []
        warnings: list[str] = []
        allowed_names = set(features.args) | set(features.reads.keys()) | set(features.writes.keys())

        schema_ok = True
        if set(analysis.input_signature) - set(features.args):
            schema_ok = False
            errors.append(
                f"input_signature 含有非函数参数：{sorted(set(analysis.input_signature) - set(features.args))}"
            )

        evidence_ok = True
        for structure in analysis.structures:
            if structure.variable not in allowed_names:
                evidence_ok = False
                errors.append(f"结构 {structure.structure_id} 引用了不存在的变量 {structure.variable!r}")
        for variable in analysis.variables:
            if variable.name not in allowed_names:
                evidence_ok = False
                errors.append(f"变量 {variable.name!r} 不在参数/读写集合中")
        for operation in analysis.operations:
            for var in operation.variables:
                if var not in allowed_names:
                    evidence_ok = False
                    errors.append(f"操作 {operation.op!r} 引用了不存在的变量 {var!r}")

        static_consistency_ok = True
        for operation in analysis.operations:
            if operation.line is not None and not (1 <= operation.line <= features.source_lines):
                static_consistency_ok = False
                errors.append(f"操作 {operation.op!r} 行号越界：{operation.line}")

        source_hash_ok = True  # 源码 hash 由调用方保证；这里只校验一致性。
        component_data_ok = True
        for kind in analysis.visual_intent:
            if kind not in self.capability_kinds:
                component_data_ok = False
                errors.append(f"visual_intent 引用了未注册的组件 kind：{kind!r}")

        if analysis.existing_profile_key and analysis.existing_profile_key not in self.existing_profile_keys:
            component_data_ok = False
            errors.append(f"existing_profile_key 未注册：{analysis.existing_profile_key!r}")

        if any(key in _FORBIDDEN_KEYS for key in _forbidden_scan(analysis)):
            evidence_ok = False
            errors.append("分析结果包含疑似执行结果/越权字段")

        return AnalysisValidation(
            schema_ok=schema_ok,
            evidence_ok=evidence_ok,
            static_consistency_ok=static_consistency_ok,
            source_hash_ok=source_hash_ok,
            component_data_ok=component_data_ok,
            semantic_plan_ok=False,
            executable=False,
            errors=errors,
            warnings=warnings,
        )


class SemanticPlanValidator:
    """校验 SemanticPlan 的映射表与 core 规则推导（M7-4A 使用，本阶段仅提供校验）。"""

    def validate(self, plan: SemanticPlan) -> list[str]:
        errors: list[str] = []
        seen: set[SemanticKind] = set()
        for mapping in plan.step_type_map:
            expected = ALLOWED_STEP_TYPE_MAP.get(mapping.semantic_kind)
            if expected is None:
                errors.append(f"未定义的 SemanticKind 映射：{mapping.semantic_kind.value}")
            elif mapping.step_type.value != expected:
                errors.append(
                    f"非法映射 {mapping.semantic_kind.value} -> {mapping.step_type.value}（期望 {expected}）"
                )
            if mapping.semantic_kind in seen:
                errors.append(f"重复的 SemanticKind 映射：{mapping.semantic_kind.value}")
            seen.add(mapping.semantic_kind)

        core_ids = {rule.rule_id for rule in plan.rules if rule.criticality.value == "core"}
        declared = set(plan.required_core_rules)
        if declared and declared != core_ids:
            errors.append("required_core_rules 与 criticality=core 的规则不一致")
        if not declared and not core_ids:
            errors.append("SemanticPlan 没有任何 core 规则")
        return errors


def _forbidden_scan(analysis: AlgorithmAnalysis) -> list[str]:
    """扫描分析结果里可能夹带的执行结果/越权字段。"""
    found: list[str] = []
    for structure in analysis.structures:
        found.extend(key for key in structure.shape_hint if key in _FORBIDDEN_KEYS)
    return found
