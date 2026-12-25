"""Pure projections from a real event locals snapshot to VisualState."""
from __future__ import annotations

import json
from typing import Any

from ..protocol.analysis import (
    ArrayProjection, CustomProjection, MapProjection, Projection,
    SequenceProjection, SemanticPlan, VariablesProjection,
)
from ..protocol.events import (
    ArrayState, CustomState, DictEntryView, DictState, StackState,
    SetState, StringState, VariableView, VisualKind, VisualState,
)


class ProjectionPlan:
    def __init__(self, plan: SemanticPlan) -> None:
        self.plan = plan

    def project(self, locals_snapshot: dict[str, Any], *, input_data: dict[str, Any] | None = None) -> VisualState:
        data = input_data or {}
        values: dict[str, Any] = {}
        state = VisualState(kind=self.plan.primary_visual_kind, **self._base(self.plan.primary_visual_kind))
        for projection in self.plan.projections:
            if isinstance(projection, ArrayProjection):
                raw = self._read(locals_snapshot, projection.values_var)
                if isinstance(raw, (list, tuple, str)):
                    pointers = {name: locals_snapshot[var] for name, var in projection.pointers.items() if var in locals_snapshot and isinstance(locals_snapshot[var], int)}
                    state.array = ArrayState(values=list(raw), pointers=pointers)
            elif isinstance(projection, SequenceProjection) and projection.target == "stack":
                raw = self._read(locals_snapshot, projection.items_var)
                if isinstance(raw, (list, tuple)):
                    state.stack = StackState(name=projection.items_var, items=list(raw), top=len(raw) - 1 if raw else None)
            elif isinstance(projection, SequenceProjection) and projection.target == "set":
                raw = self._read(locals_snapshot, projection.items_var)
                if isinstance(raw, (set, frozenset)):
                    state.set_state = SetState(name=projection.items_var, items=sorted(str(item) for item in raw))
            elif isinstance(projection, MapProjection):
                raw = self._read(locals_snapshot, projection.entries_var)
                if isinstance(raw, dict):
                    state.dict_state = DictState(entries=[DictEntryView(key=str(k), value=v) for k, v in raw.items()])
            elif isinstance(projection, VariablesProjection):
                values.update({name: locals_snapshot[name] for name in projection.names if name in locals_snapshot})
            elif isinstance(projection, CustomProjection) and self.plan.primary_visual_kind == VisualKind.CUSTOM:
                state.custom = CustomState(heading=projection.heading, note=projection.note, reason=projection.reason)
        if self.plan.primary_visual_kind == VisualKind.STRING:
            string_var = next((p.values_var for p in self.plan.projections if isinstance(p, ArrayProjection)), None)
            raw_string = locals_snapshot.get(string_var) if string_var else data.get("s", data.get("text", ""))
            if isinstance(raw_string, str):
                state.string = StringState(value=raw_string, name=string_var or "input")
        state.variables = [VariableView(name=name, type=type(value).__name__, value=json.dumps(value, ensure_ascii=False, default=str)) for name, value in values.items()]
        return state

    @staticmethod
    def _read(snapshot: dict[str, Any], name: str) -> Any:
        return snapshot.get(name)

    @staticmethod
    def _base(kind: VisualKind) -> dict[str, Any]:
        if kind == VisualKind.STRING:
            return {"string": StringState(value="")}
        if kind == VisualKind.STACK:
            return {"stack": StackState()}
        if kind == VisualKind.ARRAY:
            return {"array": ArrayState(values=[])}
        if kind == VisualKind.CUSTOM:
            return {"custom": CustomState()}
        raise ValueError(f"ProjectionPlan 不支持主状态：{kind.value}")
