"""Interpret a reviewed SemanticPlan against real M1 execution events."""
from __future__ import annotations

from typing import Any

from ..protocol.analysis import (
    Criticality,
    RuleGuard,
    SemanticGap,
    SemanticPlan,
    SemanticRunReport,
    SemanticRule,
    SemanticQuality,
)
from ..protocol.execution import (
    BranchArc,
    ExecutionEvent,
    GenericTrace,
    SemanticKind,
    SemanticOperation,
    StaticFacts,
)
from ..execution.semantic import SemanticContext, SemanticResult


class PlanInterpreter:
    """Turn rule matches into operations without inventing locals or events."""

    def __init__(self, plan: SemanticPlan) -> None:
        self.plan = plan

    def analyze(self, generic: GenericTrace, static: StaticFacts, context: SemanticContext) -> SemanticResult:
        events = generic.events
        by_id = {event.event_id: event for event in events}
        next_by_id: dict[int, ExecutionEvent] = {}
        for frame in {event.frame_id for event in events}:
            frame_events = [event for event in events if event.frame_id == frame]
            for current, following in zip(frame_events, frame_events[1:]):
                next_by_id[current.event_id] = following
        arc_by_from: dict[int, list[BranchArc]] = {}
        for arc in generic.arcs:
            if arc.from_event_id is not None:
                arc_by_from.setdefault(arc.from_event_id, []).append(arc)

        operations: list[SemanticOperation] = []
        gaps: list[SemanticGap] = []
        matched: set[str] = set()
        attempted: list[int] = []
        rules = sorted(self.plan.rules, key=lambda rule: (-rule.priority, rule.rule_id))
        for event in events:
            for rule in rules:
                if not self._matches(rule, event, arc_by_from.get(event.event_id, [])):
                    continue
                after_event = next_by_id.get(event.event_id)
                if rule.requires_after and (after_event is None or event.after_event_id != after_event.event_id):
                    gaps.append(SemanticGap(rule_id=rule.rule_id, kind="after_missing", criticality=rule.criticality, event_id=event.event_id, detail="缺少同 frame 下一事件确认的 after 快照"))
                    continue
                after = (event.locals_after or {}) if not rule.requires_after else (after_event.locals_before or {})
                if rule.requires_after and event.locals_after is None:
                    gaps.append(SemanticGap(rule_id=rule.rule_id, kind="after_missing", criticality=rule.criticality, event_id=event.event_id, detail="执行事件没有 after 快照"))
                    continue
                names = set(rule.value_vars) | set(rule.require_changed) | {g.variable for g in rule.trigger.guards}
                names |= {source for source in rule.targets.values()}
                missing = sorted(name for name in names if name not in event.locals_before or (rule.requires_after and name not in after))
                if missing:
                    gaps.append(SemanticGap(rule_id=rule.rule_id, kind="variable_missing", criticality=rule.criticality, event_id=event.event_id, detail="缺少变量快照：" + ", ".join(missing)))
                    continue
                if any(name not in event.changed for name in rule.require_changed):
                    continue
                before_values = {name: event.locals_before[name] for name in rule.value_vars}
                after_values = {name: after[name] for name in rule.value_vars}
                targets = [after.get(name, event.locals_before.get(name, name)) for name in rule.targets.values()]
                data = self._operation_data(rule.op_kind, before_values, after_values)
                if rule.op_kind == SemanticKind.RETURN:
                    data["return"] = event.return_value
                    after_values["return"] = event.return_value
                operations.append(SemanticOperation(
                    op_id=len(operations), kind=rule.op_kind,
                    evidence_event_ids=[event.event_id] + ([after_event.event_id] if rule.requires_after and after_event else []),
                    original_line=event.original_line or event.line, targets=targets,
                    values_before=before_values, values_after=after_values,
                    confidence=rule.confidence, description=rule.description or rule.rule_id, data=data,
                ))
                attempted.append(event.event_id)
                matched.add(rule.rule_id)

        core = list(self.plan.required_core_rules) or [r.rule_id for r in self.plan.rules if r.criticality == Criticality.CORE]
        core_gaps = [rule_id for rule_id in core if rule_id not in matched]
        for rule_id in core_gaps:
            if not any(g.rule_id == rule_id for g in gaps):
                gaps.append(SemanticGap(rule_id=rule_id, kind="rule_not_matched", criticality=Criticality.CORE, detail="计划要求的核心规则没有真实事件匹配"))
        report = SemanticRunReport(
            quality=(SemanticQuality.GENERIC if core_gaps else SemanticQuality.PARTIAL if gaps else SemanticQuality.FULL),
            level="L1", core_rules=core, matched_core_rules=[r for r in core if r in matched],
            auxiliary_rules=[r.rule_id for r in self.plan.rules if r.criticality != Criticality.CORE],
            matched_auxiliary_rules=[r.rule_id for r in self.plan.rules if r.criticality != Criticality.CORE and r.rule_id in matched],
            attempted_operations=attempted, gaps=gaps, semantic_steps_withheld=bool(core_gaps),
            fallback_used=bool(core_gaps and self.plan.generic_fallback),
            reasons=["核心语义规则未全部获得执行证据"] if core_gaps else [],
        )
        if core_gaps:
            operations = []
            # L0 line summaries are generated only from real changed locals.
            for event in events:
                if event.event == "line" and event.changed:
                    operations.append(SemanticOperation(
                        op_id=len(operations), kind=SemanticKind.GENERIC_LINE,
                        evidence_event_ids=[event.event_id], original_line=event.original_line or event.line,
                        values_before={n: event.locals_before.get(n) for n in event.changed},
                        values_after={n: (event.locals_after or {}).get(n) for n in event.changed},
                        description=f"执行第 {event.line} 行",
                    ))
        result = SemanticResult(operations, [e.event_id for e in events if e.event == "line" and e.event_id not in attempted], "generic" if core_gaps else "specific", report.reasons)
        result.report = report
        return result

    def _matches(self, rule: SemanticRule, event: ExecutionEvent, arcs: list[BranchArc]) -> bool:
        trigger = rule.trigger
        if event.event not in trigger.event_types or (trigger.lines and (event.original_line or event.line) not in trigger.lines):
            return False
        if trigger.changed_any and not set(trigger.changed_any).intersection(event.changed):
            return False
        if trigger.branch_kind and not any(arc.kind == trigger.branch_kind for arc in arcs):
            return False
        for guard in trigger.guards:
            value = event.locals_before.get(guard.variable)
            if guard.variable not in event.locals_before or (guard.exists and value is None):
                return False
            if guard.type_is and type(value).__name__ != guard.type_is:
                return False
            if guard.equals is not None and value != guard.equals:
                return False
        return True

    @staticmethod
    def _operation_data(kind: SemanticKind, before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
        if kind == SemanticKind.STACK_PUSH:
            old, new = next(iter(before.values()), []), next(iter(after.values()), [])
            return {"value": new[-1]} if isinstance(old, list) and isinstance(new, list) and len(new) == len(old) + 1 else {}
        if kind == SemanticKind.STACK_POP:
            old, new = next(iter(before.values()), []), next(iter(after.values()), [])
            return {"value": old[-1]} if isinstance(old, list) and isinstance(new, list) and len(old) == len(new) + 1 else {}
        if kind == SemanticKind.HASH_LOOKUP:
            entries = next((value for value in before.values() if isinstance(value, dict)), None)
            key = next((value for value in before.values() if not isinstance(value, dict)), None)
            return {"key": str(key), "hit": key in entries} if entries is not None else {}
        if kind == SemanticKind.HASH_INSERT:
            old = next((value for value in before.values() if isinstance(value, dict)), None)
            new = next((value for value in after.values() if isinstance(value, dict)), None)
            if old is None or new is None:
                return {}
            changed = [key for key in new if key not in old or old[key] != new[key]]
            if len(changed) == 1:
                key = changed[0]
                return {"key": str(key), "value": new[key]}
            return {}
        return {}
