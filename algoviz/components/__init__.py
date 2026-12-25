"""M6 组件能力目录包。"""
from .capabilities import (
    ComponentCapability,
    ComponentCapabilityRegistry,
    ComponentCategory,
    LayoutRequirement,
    build_default_capability_registry,
    get_capability_registry,
)

__all__ = [
    "ComponentCapability",
    "ComponentCapabilityRegistry",
    "ComponentCategory",
    "LayoutRequirement",
    "build_default_capability_registry",
    "get_capability_registry",
]
