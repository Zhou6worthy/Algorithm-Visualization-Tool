"""组件能力目录的只读 API。

M7 的 AI 组件匹配器可以直接查询这些端点，不需要读取 Vue 源码。
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..protocol.visual import ComponentKind
from .capabilities import ComponentCategory, get_capability_registry


def create_component_router() -> APIRouter:
    router = APIRouter(prefix="/api/v1/components", tags=["components"])

    @router.get("")
    def list_capabilities(
        structure: str | None = Query(default=None, description="按数据结构过滤，例如 array/tree/graph"),
        operation: str | None = Query(default=None, description="按操作过滤，例如 compare/pointer_move"),
        category: str | None = Query(default=None, description="structure/operation/execution/teaching/support"),
    ) -> list[dict]:
        registry = get_capability_registry()
        resolved_category: ComponentCategory | None = None
        if category:
            try:
                resolved_category = ComponentCategory(category)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=f"未知组件分类：{category}") from exc
        return [
            item.model_dump(mode="json")
            for item in registry.query(structure=structure, operation=operation, category=resolved_category)
        ]

    @router.get("/{kind}")
    def get_capability(kind: str) -> dict:
        try:
            resolved = ComponentKind(kind)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=f"未知组件类型：{kind}") from exc
        registry = get_capability_registry()
        if not registry.has(resolved):
            raise HTTPException(status_code=404, detail=f"组件能力未注册：{kind}")
        return registry.get(resolved).model_dump(mode="json")

    return router
