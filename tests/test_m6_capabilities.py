"""M6 组件能力目录与 API 测试。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from algoviz.components.api import create_component_router
from algoviz.components.capabilities import (
    ComponentCategory,
    build_default_capability_registry,
    get_capability_registry,
)
from algoviz.protocol.visual import ComponentKind

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_TS = ROOT / "frontend" / "src" / "components" / "registry.ts"
GENERATED_TS = ROOT / "frontend" / "src" / "generated" / "component-capabilities.ts"
COMPONENTS_DIR = ROOT / "frontend" / "src" / "components"


def _frontend_registry_kinds() -> set[str]:
    text = REGISTRY_TS.read_text(encoding="utf-8")
    # 只匹配 Registry 对象中恰好两格缩进的顶层 kind。
    return set(re.findall(r"^  ([a-z_]+): \{$", text, re.MULTILINE))


def test_catalog_matches_frontend_registry() -> None:
    catalog = {item.component_kind.value for item in get_capability_registry()}
    frontend = _frontend_registry_kinds()
    assert catalog == frontend, f"catalog-only={catalog - frontend}, frontend-only={frontend - catalog}"


def test_catalog_entries_are_well_formed() -> None:
    registry = get_capability_registry()
    assert len(registry) >= 25
    for capability in registry:
        assert isinstance(capability.component_kind, ComponentKind)
        assert capability.protocol_version == "2.0"
        assert capability.component_name
        assert capability.category in set(ComponentCategory)
        if capability.component_kind is not ComponentKind.CUSTOM:
            assert capability.required_data, f"{capability.component_kind} 缺少 required_data"
        assert capability.layout_requirements.preferred_slot
        assert capability.example_usage
        assert capability.implemented is True


def test_query_by_structure_operation_and_category() -> None:
    registry = build_default_capability_registry()
    tree_kinds = {item.component_kind for item in registry.query(structure="tree")}
    assert ComponentKind.BINARY_TREE in tree_kinds
    assert ComponentKind.TREE in tree_kinds
    assert ComponentKind.RECURSION_TREE in tree_kinds

    pointer_kinds = {item.component_kind for item in registry.query(operation="pointer_move")}
    assert ComponentKind.ARRAY in pointer_kinds
    assert ComponentKind.POINTERS in pointer_kinds
    assert ComponentKind.TWO_POINTERS in pointer_kinds

    swap_kinds = {item.component_kind for item in registry.query(operation="swap")}
    assert {ComponentKind.ARRAY, ComponentKind.HEAP} <= swap_kinds

    operation_kinds = {item.component_kind for item in registry.query(category="operation")}
    assert ComponentKind.OPERATION in operation_kinds
    assert ComponentKind.SEARCH_RANGE in operation_kinds


def test_registry_rejects_duplicate_and_unknown_kind() -> None:
    registry = build_default_capability_registry()
    with pytest.raises(ValueError):
        registry.register(next(iter(registry)))
    with pytest.raises(KeyError):
        registry.get("not_a_component")
    assert not registry.has("not_a_component")
    assert ComponentKind.ARRAY in registry


def test_generated_typescript_is_up_to_date() -> None:
    spec = importlib.util.spec_from_file_location(
        "export_component_capabilities",
        ROOT / "scripts" / "export_component_capabilities.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert GENERATED_TS.read_text(encoding="utf-8") == module.render(), (
        "前端能力目录过期；请运行 scripts/export_component_capabilities.py"
    )
    payload = get_capability_registry().to_payload()
    parsed = json.loads(GENERATED_TS.read_text(encoding="utf-8").split("= ", 1)[1].rsplit(";\n\nexport function", 1)[0])
    assert parsed == payload


def test_component_capability_api() -> None:
    app = FastAPI()
    app.include_router(create_component_router())
    client = TestClient(app)

    response = client.get("/api/v1/components")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == len(get_capability_registry())
    kinds = {item["component_kind"] for item in items}
    assert {"array", "hash_map", "tree", "graph", "stack", "queue", "set", "call_stack"} <= kinds

    filtered = client.get("/api/v1/components", params={"structure": "graph"})
    assert filtered.status_code == 200
    assert {item["component_kind"] for item in filtered.json()} >= {"graph", "directed_graph", "weighted_graph"}

    filtered = client.get("/api/v1/components", params={"operation": "pointer_move"})
    assert filtered.status_code == 200
    assert any(item["component_kind"] == "pointers" for item in filtered.json())

    one = client.get("/api/v1/components/array")
    assert one.status_code == 200
    assert one.json()["component_name"] == "ArrayView"

    missing = client.get("/api/v1/components/not_a_component")
    assert missing.status_code == 404

    bad_category = client.get("/api/v1/components", params={"category": "not_a_category"})
    assert bad_category.status_code == 422


def test_generic_components_do_not_contain_algorithm_semantics() -> None:
    forbidden = re.compile(r"\b(two_sum|binary_search|TwoSum|BinarySearch)\b|need\s*=\s*|seen\[")
    offenders: list[str] = []
    for path in COMPONENTS_DIR.glob("*"):
        if path.suffix not in {".vue", ".ts"} or path.name.endswith(".test.ts"):
            continue
        text = path.read_text(encoding="utf-8")
        if forbidden.search(text):
            offenders.append(path.name)
    assert offenders == [], f"通用组件包含算法语义：{offenders}"
