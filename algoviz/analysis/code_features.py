"""M7 CodeFeatureAnalyzer：从 AST 提取可信代码特征（不执行、不判断输出）。"""
from __future__ import annotations

import ast
from collections import defaultdict
from typing import Any

from ..protocol.analysis import (
    ArgBinding,
    CallFact,
    CodeFeatures,
    ContainerCandidate,
    StructureKind,
    SubscriptFact,
)
from ..protocol.execution import (
    AssignmentFact,
    BranchFact,
    LoopFact,
)
from .canonical import CanonicalHasher
from .input_binder import FunctionSignature, InputBinder


class CodeFeatureAnalyzer:
    def __init__(self) -> None:
        self._binder = InputBinder()

    def analyze(
        self,
        source: str,
        *,
        source_style: str = "function",
    ) -> CodeFeatures:
        tree = ast.parse(source, filename="user_solution.py")
        signature = self._binder.extract_signature(source, source_style)

        loops: list[LoopFact] = []
        branches: list[BranchFact] = []
        assignments: list[AssignmentFact] = []
        subscripts: list[SubscriptFact] = []
        calls: list[CallFact] = []
        imports: list[str] = []
        returns = 0
        reads: dict[str, list[int]] = defaultdict(list)
        writes: dict[str, list[int]] = defaultdict(list)
        container_candidates: list[ContainerCandidate] = []

        func = self._entry_node(tree, source_style)
        body_nodes = list(ast.walk(func)) if func is not None else list(ast.walk(tree))

        for arg in signature.params:
            writes[arg.name].append(1 if func is None else getattr(func, "lineno", 1))

        for node in body_nodes:
            if isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
                loops.append(self._loop_fact(node))
            elif isinstance(node, ast.If):
                branches.append(self._branch_fact(node))
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    self._collect_assignment(target, node, assignments, subscripts, writes)
            elif isinstance(node, ast.AugAssign):
                assignments.append(AssignmentFact(line=node.lineno, target=ast.unparse(node.target), kind="augassign"))
                if isinstance(node.target, ast.Subscript):
                    subscripts.append(SubscriptFact(target=ast.unparse(node.target), line=node.lineno, kind="write"))
            elif isinstance(node, ast.AnnAssign):
                if isinstance(node.target, ast.Name):
                    assignments.append(AssignmentFact(line=node.lineno, target=node.target.id, kind="assign"))
                    writes[node.target.id].append(node.lineno)
            elif isinstance(node, ast.Return):
                returns += 1
            elif isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")
            elif isinstance(node, ast.Name):
                if isinstance(node.ctx, ast.Load):
                    reads[node.id].append(node.lineno)
                elif isinstance(node.ctx, ast.Store):
                    writes[node.id].append(node.lineno)
            elif isinstance(node, ast.Subscript):
                if isinstance(node.ctx, ast.Load):
                    subscripts.append(SubscriptFact(target=ast.unparse(node), line=node.lineno, kind="read"))
            elif isinstance(node, ast.Call):
                calls.append(self._call_fact(node))

        # 去重 + 排序
        def _dedup(mapping: dict[str, list[int]]) -> dict[str, list[int]]:
            return {key: sorted(set(value)) for key, value in mapping.items()}

        reads = _dedup(reads)
        writes = _dedup(writes)
        container_candidates = self._container_candidates(body_nodes, calls)

        has_recursion = any(call.name == signature.name for call in calls)
        input_binding = self._arg_bindings(signature)

        return CodeFeatures(
            source_hash=CanonicalHasher.source_hash(source),
            function_name=signature.name,
            args=[p.name for p in signature.params],
            returns=returns,
            loops=loops,
            branches=branches,
            assignments=assignments,
            reads=reads,
            writes=writes,
            subscripts=subscripts,
            calls=calls,
            imports=sorted(set(filter(None, imports))),
            has_recursion=has_recursion,
            container_candidates=container_candidates,
            input_binding=input_binding,
            source_lines=len(source.splitlines()),
        )

    # ------------------------------------------------------------------ helpers
    def _entry_node(self, tree: ast.Module, source_style: str) -> ast.AST | None:
        if source_style == "function":
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return node
            return None
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "Solution":
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        return item
        return None

    def _loop_fact(self, node: ast.AST) -> LoopFact:
        body_start = min((item.lineno for item in node.body), default=node.lineno)  # type: ignore[attr-defined]
        body_end = max((getattr(item, "end_lineno", item.lineno) for item in node.body), default=body_start)  # type: ignore[attr-defined]
        targets: list[str] = []
        target = getattr(node, "target", None)
        if isinstance(target, ast.Name):
            targets = [target.id]
        elif isinstance(target, (ast.Tuple, ast.List)):
            targets = [item.id for item in target.elts if isinstance(item, ast.Name)]
        return LoopFact(
            node_id=f"loop@{node.lineno}",
            line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            body_start=body_start,
            body_end=body_end,
            target_names=targets,
        )

    def _branch_fact(self, node: ast.If) -> BranchFact:
        body_start = min((item.lineno for item in node.body), default=node.lineno)
        body_end = max((getattr(item, "end_lineno", item.lineno) for item in node.body), default=body_start)
        orelse_start = orelse_end = None
        if node.orelse:
            orelse_start = min(item.lineno for item in node.orelse)
            orelse_end = max(getattr(item, "end_lineno", item.lineno) for item in node.orelse)
        try:
            condition = ast.unparse(node.test)
        except Exception:  # noqa: BLE001
            condition = ""
        return BranchFact(
            node_id=f"if@{node.lineno}",
            line=node.lineno,
            condition=condition,
            body_start=body_start,
            body_end=body_end,
            orelse_start=orelse_start,
            orelse_end=orelse_end,
        )

    def _collect_assignment(
        self,
        target: ast.expr,
        node: ast.Assign,
        assignments: list[AssignmentFact],
        subscripts: list[SubscriptFact],
        writes: dict[str, list[int]],
    ) -> None:
        if isinstance(target, ast.Subscript):
            assignments.append(AssignmentFact(line=node.lineno, target=ast.unparse(target), kind="subscript"))
            subscripts.append(SubscriptFact(target=ast.unparse(target), line=node.lineno, kind="write"))
        elif isinstance(target, ast.Name):
            assignments.append(AssignmentFact(line=node.lineno, target=target.id, kind="assign"))
            writes[target.id].append(node.lineno)

    def _call_fact(self, node: ast.Call) -> CallFact:
        receiver = None
        name = ""
        if isinstance(node.func, ast.Attribute):
            name = node.func.attr
            if isinstance(node.func.value, ast.Name):
                receiver = node.func.value.id
            elif isinstance(node.func.value, ast.Call):
                receiver = "call"
        elif isinstance(node.func, ast.Name):
            name = node.func.id
        args = [ast.unparse(arg) if not isinstance(arg, ast.Starred) else f"*{ast.unparse(arg.value)}" for arg in node.args]
        return CallFact(name=name, line=node.lineno, receiver=receiver, args=args)

    def _container_candidates(self, nodes: list[ast.AST], calls: list[CallFact]) -> list[ContainerCandidate]:
        candidates: list[ContainerCandidate] = []
        for node in nodes:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                var = node.targets[0].id
                value = node.value
                kind = self._literal_kind(value)
                if kind is not None:
                    candidates.append(ContainerCandidate(variable=var, kind=kind, line=node.lineno, evidence=f"{var} = {ast.unparse(value)}"))
        # 二次判断：list 变量带 append+pop → 栈。
        by_var: dict[str, list[ContainerCandidate]] = defaultdict(list)
        for candidate in candidates:
            by_var[candidate.variable].append(candidate)
        methods_by_var: dict[str, set[str]] = defaultdict(set)
        for call in calls:
            if call.receiver:
                methods_by_var[call.receiver].add(call.name)
        append_vars = {r for r, names in methods_by_var.items() if "append" in names}
        pop_vars = {r for r, names in methods_by_var.items() if "pop" in names}
        for var, items in by_var.items():
            if var in append_vars and var in pop_vars and any(item.kind == StructureKind.ARRAY for item in items):
                candidates = [
                    ContainerCandidate(
                        variable=var,
                        kind=StructureKind.STACK,
                        line=items[0].line,
                        evidence=f"{var} 有 append 与 pop 调用",
                    )
                    if item.kind == StructureKind.ARRAY
                    else item
                    for item in candidates
                ]
        return candidates

    def _literal_kind(self, value: ast.expr) -> StructureKind | None:
        if isinstance(value, (ast.List, ast.ListComp)):
            return StructureKind.ARRAY
        if isinstance(value, (ast.Set, ast.SetComp)):
            return StructureKind.SET
        if isinstance(value, (ast.Dict, ast.DictComp)):
            return StructureKind.MAP
        if isinstance(value, ast.Call):
            if isinstance(value.func, ast.Name):
                if value.func.id == "set":
                    return StructureKind.SET
                if value.func.id == "dict":
                    return StructureKind.MAP
                if value.func.id == "list":
                    return StructureKind.ARRAY
                if value.func.id == "deque":
                    return StructureKind.QUEUE
            if isinstance(value.func, ast.Attribute) and value.func.attr == "deque":
                return StructureKind.QUEUE
        return None

    def _arg_bindings(self, signature: FunctionSignature) -> list[ArgBinding]:
        result: list[ArgBinding] = []
        for param in signature.params:
            result.append(
                ArgBinding(
                    name=param.name,
                    kind=param.kind,
                    has_default=param.has_default,
                    source_key=param.name if param.kind in {"positional", "positional_only"} else None,
                )
            )
        return result
