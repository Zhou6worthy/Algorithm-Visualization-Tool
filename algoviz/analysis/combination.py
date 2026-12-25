"""M7 ComponentCombinationValidator：组件组合硬约束/警告（能力目录元数据驱动）。"""
from __future__ import annotations

from collections import Counter
from typing import Any

from ..components.capabilities import ComponentCapabilityRegistry
from ..protocol.visual import ComponentKind, VisualPlan

_MAX_WARN = 5
_MAX_ERROR = 7


class ComponentCombinationValidator:
    def __init__(self, registry: ComponentCapabilityRegistry) -> None:
        self.registry = registry

    def validate_kinds(self, kinds: list[ComponentKind]) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        counts = Counter(kinds)

        # 1) exclusive_group 互斥。
        groups: dict[str, ComponentKind] = {}
        for kind in kinds:
            capability = self.registry.get(kind)
            group = capability.exclusive_group
            if not group:
                continue
            if group in groups:
                errors.append(f"组件 {groups[group].value} 与 {kind.value} 互斥（exclusive_group={group}）")
            groups[group] = kind

        # 2) 数量阈值与单例。
        if len(kinds) > _MAX_ERROR:
            errors.append(f"组件数量超过 {_MAX_ERROR}：{len(kinds)}")
        elif len(kinds) > _MAX_WARN:
            warnings.append(f"组件数量超过 {_MAX_WARN}：{len(kinds)}")

        for kind, count in counts.items():
            if kind == ComponentKind.CODE and count > 1:
                errors.append("code 组件最多一个")
            if kind in {ComponentKind.VARIABLES, ComponentKind.OPERATION} and count > 1:
                errors.append(f"{kind.value} 组件最多一个")

        # 3) compatible_components：非空时只允许与列出的 kind 组合。
        kind_set = set(kinds)
        for kind in kinds:
            capability = self.registry.get(kind)
            if capability.compatible_components:
                others = kind_set - {kind}
                if others and not others <= set(capability.compatible_components):
                    warnings.append(f"组件 {kind.value} 与其它组件组合可能不兼容")

        # 4) required_inputs：由其它组件的 projection_sources 提供，否则警告。
        provided = set()
        for kind in kinds:
            provided.update(self.registry.get(kind).projection_sources)
        for kind in kinds:
            capability = self.registry.get(kind)
            missing = [item for item in capability.required_inputs if item not in provided]
            if missing:
                warnings.append(f"组件 {kind.value} 缺少投影输入：{', '.join(missing)}")

        return errors, warnings

    def validate_plan(self, plan: VisualPlan) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        slot_owners: dict[str, str] = {}
        for component in plan.components:
            if component.slot in slot_owners:
                errors.append(
                    f"组件 {slot_owners[component.slot]} 与 {component.component_id} 占用同一 slot：{component.slot}"
                )
            slot_owners[component.slot] = component.component_id

        used_boxes = [plan.slots[component.slot] for component in plan.components if component.slot in plan.slots]
        for index, left in enumerate(used_boxes):
            for right in used_boxes[index + 1:]:
                if _overlap(left, right):
                    warnings.append(f"布局框重叠：{left.model_dump(mode='json')} 与 {right.model_dump(mode='json')}")
        return errors, warnings


def _overlap(left: Any, right: Any) -> bool:
    x_overlap = left.x < right.x + right.width and right.x < left.x + left.width
    y_overlap = left.y < right.y + right.height and right.y < left.y + left.height
    return x_overlap and y_overlap
