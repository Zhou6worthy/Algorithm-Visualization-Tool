"""M7 ComponentMatcher：从 M6 能力目录为分析结果选择组件并生成 VisualPlan。

确定性匹配为主，LLM 只提供 ``visual_intent`` 提示；本模块不生成 Vue 代码，
也不做语义解释。有限布局模板最多支持一个主结构 + 一个辅助结构 + code +
variables + operation；超出槽位的结构组件会被显式丢弃并给出原因。
"""
from __future__ import annotations

from ..components.capabilities import ComponentCapabilityRegistry, get_capability_registry
from ..protocol.analysis import (
    AlgorithmAnalysis,
    CodeFeatures,
    ComponentMatch,
    StructureKind,
    VisualPlanProposal,
)
from ..protocol.visual import ComponentKind, ComponentSpec, VisualPlan
from .combination import ComponentCombinationValidator
from .layout_templates import LayoutTemplate, LayoutTemplateRegistry

_STRUCTURE_TO_COMPONENT: dict[StructureKind, str] = {
    StructureKind.ARRAY: "array",
    StructureKind.STRING: "string",
    StructureKind.MATRIX: "matrix",
    StructureKind.LINKED_LIST: "linked_list",
    StructureKind.TREE: "tree",
    StructureKind.GRAPH: "graph",
    StructureKind.STACK: "stack",
    StructureKind.QUEUE: "queue",
    StructureKind.SET: "set",
    StructureKind.MAP: "hash_map",
}

_PROJECTION_SOURCE: set[str] = {
    "array",
    "string",
    "matrix",
    "linked_list",
    "tree",
    "graph",
    "stack",
    "queue",
    "set",
    "hash_map",
}


class ComponentMatcher:
    def __init__(self, registry: ComponentCapabilityRegistry | None = None) -> None:
        self.registry = registry or get_capability_registry()
        self.templates = LayoutTemplateRegistry()
        self.validator = ComponentCombinationValidator(self.registry)

    def match(self, analysis: AlgorithmAnalysis, features: CodeFeatures) -> VisualPlanProposal:
        warnings: list[str] = []
        matches: list[ComponentMatch] = []

        matches.append(self._match(ComponentKind.CODE, score=4.0, reasons=["有源码必选 code 组件"]))
        if analysis.variables:
            matches.append(self._match(ComponentKind.VARIABLES, score=3.0, reasons=["分析出变量，需 variables 组件"]))
        if analysis.operations:
            matches.append(self._match(ComponentKind.OPERATION, score=3.0, reasons=["分析出语义操作，需 operation 组件"]))

        input_structs = [s for s in analysis.structures if s.role == "input"]
        container_structs = [s for s in analysis.structures if s.role == "container"]

        structure_matches: list[ComponentMatch] = []
        for structure in input_structs:
            match = self._structure_match(structure, analysis, primary=True)
            if match:
                structure_matches.append(match)
            else:
                warnings.append(f"输入结构 {structure.variable!r}（{structure.kind.value}）无匹配组件")
        for structure in container_structs:
            match = self._structure_match(structure, analysis, primary=False)
            if match:
                structure_matches.append(match)
            else:
                warnings.append(f"容器结构 {structure.variable!r}（{structure.kind.value}）无匹配组件")

        # 有限布局：最多一个主结构（input）+ 一个辅助结构（container）。
        selected_structures = [m for m in structure_matches if m.selected]
        main_structures = [m for m in selected_structures if m.kind.value in _PROJECTION_SOURCE and m.options.get("role") == "main"]
        if not main_structures and selected_structures:
            main_structures = selected_structures[:1]
        aux_structures = [m for m in selected_structures if m not in main_structures]

        # 超出一个辅助结构 → 丢弃，给出明确原因。
        if len(aux_structures) > 1:
            for extra in aux_structures[1:]:
                extra.selected = False
                extra.missing = ["slot"]
                extra.reasons.append("有限布局模板只有主结构 + 一个辅助结构槽位，已丢弃")
                warnings.append(f"结构组件 {extra.kind.value} 因槽位不足被丢弃")

        matches.extend(structure_matches)

        selected = [m for m in matches if m.selected]
        has_structure = any(m.kind.value in _PROJECTION_SOURCE for m in selected)
        fallback_used = not has_structure

        layout_name = self._choose_template(selected, fallback_used)
        template = self.templates.get(layout_name)
        _, comb_warnings = self.validator.validate_kinds([m.kind for m in selected])
        warnings.extend(comb_warnings)

        visual_plan = self._build_plan(selected, main_structures, template, fallback_used)
        if not fallback_used and not main_structures:
            warnings.append("未选出主结构组件")

        return VisualPlanProposal(
            visual_plan=visual_plan,
            matches=matches,
            layout_template=layout_name,
            fallback_used=fallback_used,
            warnings=warnings,
        )

    # ------------------------------------------------------------------ helpers
    def _match(self, kind: ComponentKind, *, score: float, reasons: list[str]) -> ComponentMatch:
        capability = self.registry.get(kind)
        return ComponentMatch(
            kind=kind,
            score=score,
            selected=True,
            required_data=list(capability.required_data),
            available_data=list(capability.required_data),
            reasons=reasons,
            missing=[],
            options={},
        )

    def _structure_match(self, structure: Any, analysis: AlgorithmAnalysis, *, primary: bool) -> ComponentMatch | None:
        component_name = _STRUCTURE_TO_COMPONENT.get(structure.kind)
        if component_name is None:
            return None
        try:
            kind = ComponentKind(component_name)
        except ValueError:
            return None
        capability = self.registry.get(kind)
        score = 4.0 if primary else 2.0
        if any(op.op in capability.supported_operations for op in analysis.operations):
            score += 2.0
        if primary:
            score += 1.0
        return ComponentMatch(
            kind=kind,
            score=score,
            selected=True,
            required_data=list(capability.required_data),
            available_data=list(capability.required_data),
            reasons=[f"结构变量 {structure.variable} 映射为 {component_name}"],
            missing=[],
            options={"role": "main" if primary else "aux"},
        )

    def _choose_template(self, selected: list[ComponentMatch], fallback_used: bool) -> str:
        # 非 fallback 统一使用主结构 + 辅助结构 + variables + operation + code 的完整模板，
        # 避免 variables/operation 与 aux 结构组件争抢同一个 slot。
        return "fallback_code_vars" if fallback_used else "structure_full_code"

    def _build_plan(
        self,
        selected: list[ComponentMatch],
        main_structures: list[ComponentMatch],
        template: LayoutTemplate,
        fallback_used: bool,
    ) -> VisualPlan:
        components: list[ComponentSpec] = []
        used_slots: set[str] = set()
        main_ids = {id(m) for m in main_structures}

        for index, match in enumerate(selected):
            kind = match.kind
            slot = self._slot_for(kind, is_main=id(match) in main_ids, template=template)
            if slot in used_slots:
                slot = "aux"
            used_slots.add(slot)
            components.append(
                ComponentSpec(
                    component_id=f"comp_{index}_{kind.value}",
                    kind=kind,
                    slot=slot,
                    title=self.registry.get(kind).component_name,
                    options={},
                )
            )
        if fallback_used and not any(c.kind == ComponentKind.CUSTOM for c in components):
            components.append(
                ComponentSpec(
                    component_id="comp_fallback_custom",
                    kind=ComponentKind.CUSTOM,
                    slot="custom",
                    title="代码级演示",
                    options={},
                )
            )
        return VisualPlan(
            schema_version="0.2",
            components=components,
            slots={name: box for name, box in template.slots.items()},
            theme="dark",
        )

    def _slot_for(self, kind: ComponentKind, *, is_main: bool, template: LayoutTemplate) -> str:
        preferred = template.preferred.get(kind.value)
        if preferred:
            return preferred
        if kind.value in _PROJECTION_SOURCE:
            if is_main:
                return "main" if "main" in template.slots else "aux"
            return "aux"
        return "aux"
