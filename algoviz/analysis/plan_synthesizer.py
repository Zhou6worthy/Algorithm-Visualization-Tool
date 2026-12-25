"""Conservative, deterministic SemanticPlan synthesis from AST facts."""
from __future__ import annotations

import re

from ..protocol.analysis import (
    ArrayProjection,
    CodeFeatures,
    Criticality,
    MapProjection,
    RuleTrigger,
    SemanticPlan,
    SemanticRule,
    SequenceProjection,
    VariablesProjection,
)
from ..protocol.events import StepType, VisualKind
from ..protocol.execution import SemanticKind
from .validator import SemanticPlanValidator


class PatternPlanSynthesizer:
    """Recognize only visible stack/array/hash idioms; uncertain code returns None."""

    def __init__(self, validator: SemanticPlanValidator | None = None) -> None:
        self.validator = validator or SemanticPlanValidator()

    def synthesize(self, features: CodeFeatures, *, algorithm_hint: str | None = None) -> SemanticPlan | None:
        calls_by_receiver: dict[str, set[str]] = {}
        no_arg_pop_receivers: set[str] = set()
        for call in features.calls:
            if call.receiver:
                calls_by_receiver.setdefault(call.receiver, set()).add(call.name)
                if call.name == "pop" and not call.args:
                    no_arg_pop_receivers.add(call.receiver)
        stack_vars = [name for name, methods in calls_by_receiver.items() if "append" in methods and name in no_arg_pop_receivers]
        if len(stack_vars) == 1:
            plan = self._stack_plan(features, stack_vars[0])
        else:
            plan = self._hash_plan(features) or self._array_plan(features)
        if plan is None or self.validator.validate(plan):
            return None
        return plan

    def _stack_plan(self, features: CodeFeatures, name: str) -> SemanticPlan | None:
        append = sorted({call.line for call in features.calls if call.receiver == name and call.name == "append"})
        pop = sorted({call.line for call in features.calls if call.receiver == name and call.name == "pop"})
        if not append or not pop:
            return None
        input_name = features.args[0] if features.args else None
        projections = [SequenceProjection(target="stack", items_var=name), VariablesProjection(names=[name])]
        primary = VisualKind.STACK
        if input_name:
            projections.insert(0, ArrayProjection(values_var=input_name))
            primary = VisualKind.STRING
        rules = [
            SemanticRule(rule_id="stack_push", priority=20, criticality=Criticality.AUXILIARY,
                         trigger=RuleTrigger(event_types=["line"], lines=append, changed_any=[name]),
                         op_kind=SemanticKind.STACK_PUSH, value_vars=[name], description="栈元素入栈",
                         confidence=.9, require_changed=[name], requires_after=True),
            SemanticRule(rule_id="stack_pop", priority=20, criticality=Criticality.AUXILIARY,
                         trigger=RuleTrigger(event_types=["line"], lines=pop, changed_any=[name]),
                         op_kind=SemanticKind.STACK_POP, value_vars=[name], description="栈顶元素出栈",
                         confidence=.9, require_changed=[name], requires_after=True),
            self._return_rule(),
        ]
        return self._plan("stack", primary, projections, rules)

    def _array_plan(self, features: CodeFeatures) -> SemanticPlan | None:
        arrays = [c.variable for c in features.container_candidates if c.kind.value == "array"]
        arrays.extend(name for name in features.args if name not in arrays)
        if not features.loops or not arrays:
            return None
        target_names = sorted({name for loop in features.loops for name in loop.target_names})
        rules: list[SemanticRule] = [self._return_rule()]
        if target_names:
            loop_targets = target_names
            rules.append(SemanticRule(
                rule_id="array_scan", priority=10, criticality=Criticality.AUXILIARY,
                trigger=RuleTrigger(event_types=["line"], lines=[loop.line for loop in features.loops], changed_any=loop_targets),
                op_kind=SemanticKind.VISIT, targets={"index": loop_targets[0]},
                description="访问循环中的当前元素", confidence=.75, requires_after=False,
            ))
        projections = [ArrayProjection(values_var=arrays[0]), VariablesProjection(names=target_names)]
        return self._plan("array", VisualKind.ARRAY, projections, rules)

    def _hash_plan(self, features: CodeFeatures) -> SemanticPlan | None:
        maps = [candidate.variable for candidate in features.container_candidates if candidate.kind.value == "map"]
        if len(maps) != 1:
            return None
        name = maps[0]
        lookup_lines: list[int] = []
        key_names: list[str] = []
        for branch in features.branches:
            match = re.fullmatch(r"([A-Za-z_]\w*)\s+in\s+([A-Za-z_]\w*)", branch.condition.strip())
            if match and match.group(2) == name:
                lookup_lines.append(branch.line)
                key_names.append(match.group(1))
        insert_lines = [assignment.line for assignment in features.assignments if assignment.kind == "subscript" and assignment.target.startswith(name + "[")]
        if not lookup_lines and not insert_lines:
            return None
        rules: list[SemanticRule] = [self._return_rule()]
        if lookup_lines:
            key = key_names[0]
            for suffix, branch_kind, description in (
                ("hit", "if_true", "哈希表查找命中"),
                ("miss", "if_false", "哈希表查找未命中"),
            ):
                rules.append(SemanticRule(
                    rule_id=f"hash_lookup_{suffix}", priority=10, criticality=Criticality.AUXILIARY,
                    trigger=RuleTrigger(event_types=["line"], lines=lookup_lines, branch_kind=branch_kind),
                    op_kind=SemanticKind.HASH_LOOKUP, value_vars=[name, key], description=description,
                    confidence=.8, requires_after=False,
                ))
        if insert_lines:
            rules.append(SemanticRule(
                rule_id="hash_insert", priority=10, criticality=Criticality.AUXILIARY,
                trigger=RuleTrigger(event_types=["line"], lines=insert_lines, changed_any=[name]),
                op_kind=SemanticKind.HASH_INSERT, value_vars=[name], description="更新哈希表条目",
                confidence=.8, require_changed=[name], requires_after=True,
            ))
        input_name = features.args[0] if features.args else None
        projections = [MapProjection(entries_var=name), VariablesProjection(names=[name])]
        primary = VisualKind.ARRAY
        if input_name:
            projections.insert(0, ArrayProjection(values_var=input_name))
        return self._plan("hash", primary, projections, rules)

    def _plan(self, mode: str, primary: VisualKind, projections: list, rules: list[SemanticRule]) -> SemanticPlan:
        return SemanticPlan(
            plan_id=f"pattern_{mode}_v1", source="pattern", primary_visual_kind=primary,
            projections=projections, rules=rules,
            required_core_rules=["return_value"],
            step_type_map=[
                {"semantic_kind": SemanticKind.RETURN, "step_type": StepType.RETURN},
                *([{"semantic_kind": SemanticKind.STACK_PUSH, "step_type": StepType.PUSH}] if mode == "stack" else []),
                *([{"semantic_kind": SemanticKind.STACK_POP, "step_type": StepType.POP}] if mode == "stack" else []),
                *([{"semantic_kind": SemanticKind.VISIT, "step_type": StepType.VISIT}] if mode == "array" else []),
                *([{"semantic_kind": SemanticKind.HASH_LOOKUP, "step_type": StepType.COMPARE}, {"semantic_kind": SemanticKind.HASH_INSERT, "step_type": StepType.INSERT}] if mode == "hash" else []),
            ],
            generic_fallback=True, confidence=.85,
            warnings=["模式匹配来自 AST 特征；具体操作仍需真实执行事件证据"],
        )

    @staticmethod
    def _return_rule() -> SemanticRule:
        return SemanticRule(rule_id="return_value", priority=1, criticality=Criticality.CORE,
                            trigger=RuleTrigger(event_types=["return"]), op_kind=SemanticKind.RETURN,
                            description="函数返回真实结果", confidence=1.0, requires_after=False)
