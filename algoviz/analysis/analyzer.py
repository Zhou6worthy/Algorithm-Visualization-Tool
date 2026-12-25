"""M7 AlgorithmAnalyzer：AST 静态分析 + 可选 LLM 解释，产出 AlgorithmAnalysis。

不落库、不审核、不生成 VisualPlan/SemanticPlan、不执行代码。
"""
from __future__ import annotations

import logging
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from ..ai.client import AIClient
from ..algorithms.profiles import list_profiles
from ..components.capabilities import get_capability_registry
from ..config import Settings, get_settings
from ..protocol.analysis import (
    AdapterDecision,
    AlgorithmAnalysis,
    AnalysisSource,
    CodeFeatures,
    ComplexityEstimate,
    DetectedOperation,
    DetectedStructure,
    DetectedVariable,
    Evidence,
    StructureKind,
    VariableRole,
)
from .prompts import build_analysis_user_prompt, SYSTEM_PROMPT
from .validator import AnalysisValidator

log = logging.getLogger("algoviz.analysis")


class AlgorithmAnalyzer:
    def __init__(
        self,
        settings: Settings | None = None,
        ai_client: AIClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.ai = ai_client or AIClient(self.settings)
        self.capability_kinds = [kind.value for kind in get_capability_registry().kinds()]
        self.existing_profiles = [profile.key for profile in list_profiles()]
        self.validator = AnalysisValidator(self.capability_kinds, self.existing_profiles)

    def analyze(
        self,
        features: CodeFeatures,
        problem: dict[str, Any],
        cases: list[dict[str, Any]],
        *,
        source_style: str,
        use_llm: bool = True,
    ) -> tuple[AlgorithmAnalysis, dict[str, Any]]:
        static = self.analyze_static(features, problem, source_style)
        usage: dict[str, Any] = {"status": "unused", "reason": "未触发大模型调用", "calls": 0}
        if use_llm and self.ai.available:
            llm = self._llm_analysis(features, problem, cases)
            if llm is not None:
                usage = {"status": "used", "reason": "", "calls": 1, "model": self.settings.deepseek_model}
                return llm, usage
            usage = {"status": "failed", "reason": self.ai.last_error or "大模型调用失败", "calls": 1}
        return static, usage

    # ------------------------------------------------------------------ 静态分析
    def analyze_static(
        self,
        features: CodeFeatures,
        problem: dict[str, Any],
        source_style: str,
    ) -> AlgorithmAnalysis:
        input_param = self._input_param(features, source_style)
        structures = self._structures(features, input_param)
        variables = self._variables(features, input_param)
        operations = self._operations(features)
        family = self._family(structures)
        adapter_decision, existing_key = self._adapter_decision(problem, structures)

        return AlgorithmAnalysis(
            algorithm_key=self._algorithm_key(problem, features),
            title=str(problem.get("title") or features.function_name or "未命名算法"),
            family=family,
            confidence=0.35,
            input_signature=features.args,
            structures=structures,
            variables=variables,
            operations=operations,
            phases=[],
            visual_intent=self._visual_intent(structures, operations),
            complexity=ComplexityEstimate(basis="static", confidence=0.2),
            adapter_decision=adapter_decision,
            existing_profile_key=existing_key,
            warnings=["静态分析为低置信度草案，需教师确认"],
            source=AnalysisSource.STATIC,
        )

    def _input_param(self, features: CodeFeatures, source_style: str) -> str | None:
        params = list(features.args)
        if source_style == "leetcode_class" and params and params[0] in {"self", "cls"}:
            params = params[1:]
        return params[0] if params else None

    def _structures(self, features: CodeFeatures, input_param: str | None) -> list[DetectedStructure]:
        structures: list[DetectedStructure] = []
        if input_param:
            kind = self._input_structure_kind(input_param)
            structures.append(
                DetectedStructure(
                    structure_id="input",
                    kind=kind,
                    variable=input_param,
                    role="input",
                    confidence=0.3,
                    evidence=[Evidence(kind="identifier", detail=f"输入参数 {input_param}", identifier=input_param, confidence=0.5)],
                )
            )
        for candidate in features.container_candidates:
            structures.append(
                DetectedStructure(
                    structure_id=f"cont_{candidate.variable}",
                    kind=candidate.kind,
                    variable=candidate.variable,
                    role="container",
                    confidence=0.6,
                    evidence=[Evidence(kind="ast", detail=candidate.evidence, line=candidate.line, identifier=candidate.variable, confidence=0.7)],
                )
            )
        return structures

    def _variables(self, features: CodeFeatures, input_param: str | None) -> list[DetectedVariable]:
        variables: list[DetectedVariable] = []
        if input_param:
            variables.append(
                DetectedVariable(
                    name=input_param,
                    role=VariableRole.INPUT,
                    confidence=0.9,
                    evidence=[Evidence(kind="identifier", detail="输入参数", identifier=input_param, confidence=0.9)],
                )
            )
        loop_targets = {t for loop in features.loops for t in loop.target_names}
        for var in sorted(set(features.writes.keys()) - {input_param}):
            role = VariableRole.VALUE
            if var in loop_targets:
                role = VariableRole.VALUE
            if var in {c.variable for c in features.container_candidates}:
                role = VariableRole.CONTAINER
            variables.append(
                DetectedVariable(
                    name=var,
                    role=role,
                    confidence=0.5,
                    evidence=[Evidence(kind="line", detail=f"写入 {var}", line=features.writes[var][0] if features.writes[var] else None, identifier=var, confidence=0.5)],
                )
            )
        return variables

    def _operations(self, features: CodeFeatures) -> list[DetectedOperation]:
        operations: list[DetectedOperation] = []
        container_kinds = {c.variable: c.kind for c in features.container_candidates}
        for call in features.calls:
            var = call.receiver
            kind = container_kinds.get(var)
            op: str | None = None
            if call.name == "append" and kind == StructureKind.STACK:
                op = "stack_push"
            elif call.name == "pop" and kind == StructureKind.STACK:
                op = "stack_pop"
            elif call.name == "add" and kind == StructureKind.SET:
                op = "set_add"
            elif call.name == "remove" and kind == StructureKind.SET:
                op = "set_remove"
            elif call.name == "append" and kind == StructureKind.ARRAY:
                op = "update"
            if op:
                operations.append(
                    DetectedOperation(
                        op=op,
                        line=call.line,
                        variables=[var] if var else [],
                        confidence=0.6,
                        evidence=[Evidence(kind="line", detail=f"{var}.{call.name}", line=call.line, identifier=var, confidence=0.7)],
                    )
                )
        for branch in features.branches:
            operations.append(
                DetectedOperation(
                    op="compare",
                    line=branch.line,
                    variables=[],
                    confidence=0.5,
                    evidence=[Evidence(kind="ast", detail=branch.condition, line=branch.line, confidence=0.6)],
                )
            )
        if features.returns:
            operations.append(
                DetectedOperation(
                    op="return",
                    line=None,
                    variables=[],
                    confidence=0.9,
                    evidence=[Evidence(kind="ast", detail="存在 return 语句", confidence=0.9)],
                )
            )
        return operations

    def _family(self, structures: list[DetectedStructure]) -> str:
        kind_map = {
            StructureKind.STACK: "stack",
            StructureKind.SET: "set",
            StructureKind.MAP: "hash",
            StructureKind.QUEUE: "queue",
            StructureKind.MATRIX: "dp",
            StructureKind.TREE: "tree",
            StructureKind.GRAPH: "graph",
            StructureKind.ARRAY: "array",
            StructureKind.STRING: "string",
        }
        present = {structure.kind for structure in structures}
        priority = [
            StructureKind.STACK,
            StructureKind.SET,
            StructureKind.MAP,
            StructureKind.QUEUE,
            StructureKind.MATRIX,
            StructureKind.TREE,
            StructureKind.GRAPH,
            StructureKind.ARRAY,
            StructureKind.STRING,
        ]
        for kind in priority:
            if kind in present:
                return kind_map[kind]
        return "unknown"

    def _adapter_decision(
        self,
        problem: dict[str, Any],
        structures: list[DetectedStructure],
    ) -> tuple[AdapterDecision, str | None]:
        algorithm = str(problem.get("algorithm") or "")
        if algorithm in self.existing_profiles:
            return AdapterDecision.REUSE_EXISTING, algorithm
        if any(s.kind not in {StructureKind.VARIABLES} for s in structures):
            return AdapterDecision.SYNTHESIZE_PLAN, None
        return AdapterDecision.GENERIC_ONLY, None

    def _algorithm_key(self, problem: dict[str, Any], features: CodeFeatures) -> str:
        algorithm = str(problem.get("algorithm") or "").strip()
        return algorithm or features.function_name or "auto"

    def _visual_intent(self, structures: list[DetectedStructure], operations: list[DetectedOperation]) -> list[str]:
        intent: list[str] = []
        kind_to_component = {
            StructureKind.ARRAY: "array",
            StructureKind.STRING: "string",
            StructureKind.STACK: "stack",
            StructureKind.SET: "set",
            StructureKind.MAP: "hash_map",
            StructureKind.QUEUE: "queue",
            StructureKind.MATRIX: "matrix",
        }
        for structure in structures:
            component = kind_to_component.get(structure.kind)
            if component and component not in intent:
                intent.append(component)
        if operations:
            intent.append("operation")
        if any(s.variable for s in structures):
            intent.append("variables")
        intent.append("code")
        return [item for item in intent if item in self.capability_kinds]

    # ------------------------------------------------------------------ LLM
    def _llm_analysis(
        self,
        features: CodeFeatures,
        problem: dict[str, Any],
        cases: list[dict[str, Any]],
    ) -> AlgorithmAnalysis | None:
        case_summaries = [
            {"case_id": c.get("case_id"), "input_keys": sorted((c.get("input_data") or {}).keys())}
            for c in cases
        ]
        self.ai.start_usage()
        raw = self.ai.chat_json(
            SYSTEM_PROMPT,
            build_analysis_user_prompt(
                problem=problem,
                features=features,
                case_summaries=case_summaries,
                capability_kinds=self.capability_kinds,
                existing_profiles=self.existing_profiles,
            ),
            temperature=0.2,
            max_tokens=2600,
            purpose="m7_analysis",
        )
        self.ai.finish_usage()
        if raw is None:
            return None
        try:
            analysis = self._parse_llm(raw, features, problem)
        except (PydanticValidationError, KeyError, TypeError, ValueError) as exc:
            log.warning("LLM 分析结果无效，回退静态分析：%s", exc)
            return None
        # LLM 没有给出任何结构或操作 → 视为无效，回退静态分析。
        if not analysis.structures and not analysis.operations:
            log.warning("LLM 分析结果为空（无结构/操作），回退静态分析")
            return None
        validation = self.validator.validate(analysis, features)
        if validation.errors:
            log.warning("LLM 分析结果未通过校验，回退静态分析：%s", validation.errors)
            return None
        return analysis

    def _parse_llm(self, raw: dict[str, Any], features: CodeFeatures, problem: dict[str, Any]) -> AlgorithmAnalysis:
        static = self.analyze_static(features, problem, "function")
        adapter_decision = raw.get("adapter_decision", "synthesize_plan")
        existing_key = raw.get("existing_profile_key")
        if adapter_decision == "reuse_existing" and existing_key not in self.existing_profiles:
            existing_key = None
            adapter_decision = "synthesize_plan"
        return AlgorithmAnalysis(
            algorithm_key=raw.get("algorithm_key") or static.algorithm_key,
            title=raw.get("title") or static.title,
            family=raw.get("family") or static.family,
            confidence=_clamp_float(raw.get("confidence"), 0.5),
            input_signature=features.args,
            output_hint=raw.get("output_hint", ""),
            structures=[DetectedStructure(**item) for item in raw.get("structures", [])],
            variables=[DetectedVariable(**item) for item in raw.get("variables", [])],
            operations=[DetectedOperation(**item) for item in raw.get("operations", [])],
            phases=raw.get("phases", []),
            visual_intent=raw.get("visual_intent", []),
            complexity=static.complexity,
            adapter_decision=AdapterDecision(adapter_decision),
            existing_profile_key=existing_key,
            warnings=[],
            source=AnalysisSource.HYBRID,
        )

    def _input_structure_kind(self, name: str) -> StructureKind:
        n = name.lower().strip()
        if n in {"s", "text", "string", "str", "word", "sentence"} or "string" in n or "str" in n:
            return StructureKind.STRING
        if n in {"nums", "arr", "array", "a", "list", "numbers", "values", "data"}:
            return StructureKind.ARRAY
        if n in {"matrix", "grid", "board", "table"}:
            return StructureKind.MATRIX
        return StructureKind.VARIABLES


def _clamp_float(value: Any, default: float) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, min(1.0, result))
