"""M7 有限布局模板：不做自动布局引擎，只提供归一化槽位。"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..protocol.visual import LayoutBox


@dataclass(frozen=True)
class LayoutTemplate:
    name: str
    slots: dict[str, LayoutBox]
    preferred: dict[str, str] = field(default_factory=dict)

    def slot_for(self, kind: str, fallback: str = "main") -> str:
        return self.preferred.get(kind, fallback)


def _box(x: float, y: float, width: float, height: float) -> LayoutBox:
    return LayoutBox(x=x, y=y, width=width, height=height)


_TEMPLATES: dict[str, LayoutTemplate] = {
    "single_structure_code": LayoutTemplate(
        name="single_structure_code",
        slots={"main": _box(0.3, 0.0, 0.7, 1.0), "code": _box(0.0, 0.0, 0.3, 1.0)},
        preferred={"code": "code"},
    ),
    "structure_aux_code": LayoutTemplate(
        name="structure_aux_code",
        slots={
            "main": _box(0.3, 0.0, 0.45, 1.0),
            "aux": _box(0.75, 0.0, 0.25, 1.0),
            "code": _box(0.0, 0.0, 0.3, 1.0),
        },
        preferred={"code": "code", "variables": "aux", "operation": "aux"},
    ),
    "array_aux_vars_code": LayoutTemplate(
        name="array_aux_vars_code",
        slots={
            "main": _box(0.3, 0.0, 0.45, 1.0),
            "aux": _box(0.75, 0.5, 0.25, 0.5),
            "variables": _box(0.75, 0.0, 0.25, 0.5),
            "code": _box(0.0, 0.0, 0.3, 1.0),
        },
        preferred={"code": "code", "variables": "variables"},
    ),
    "multi_structure_code": LayoutTemplate(
        name="multi_structure_code",
        slots={
            "main": _box(0.3, 0.0, 0.35, 1.0),
            "aux": _box(0.65, 0.0, 0.35, 1.0),
            "code": _box(0.0, 0.0, 0.3, 1.0),
        },
        preferred={"code": "code"},
    ),
    "structure_full_code": LayoutTemplate(
        name="structure_full_code",
        slots={
            "main": _box(0.3, 0.0, 0.4, 1.0),
            "aux": _box(0.7, 0.5, 0.3, 0.5),
            "variables": _box(0.7, 0.25, 0.3, 0.25),
            "operation": _box(0.7, 0.0, 0.3, 0.25),
            "code": _box(0.0, 0.0, 0.3, 1.0),
        },
        preferred={"code": "code", "variables": "variables", "operation": "operation"},
    ),
    "fallback_code_vars": LayoutTemplate(
        name="fallback_code_vars",
        slots={
            "code": _box(0.0, 0.0, 0.35, 1.0),
            "variables": _box(0.35, 0.5, 0.65, 0.5),
            "operation": _box(0.35, 0.25, 0.65, 0.25),
            "custom": _box(0.35, 0.0, 0.65, 0.25),
        },
        preferred={"code": "code", "variables": "variables", "operation": "operation", "custom": "custom"},
    ),
}


class LayoutTemplateRegistry:
    def get(self, name: str) -> LayoutTemplate:
        if name not in _TEMPLATES:
            raise KeyError(f"未注册的布局模板：{name}")
        return _TEMPLATES[name]

    def names(self) -> list[str]:
        return list(_TEMPLATES)
