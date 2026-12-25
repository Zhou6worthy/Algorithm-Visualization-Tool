"""Build replayable AnimationTrace steps backed by an ExecutionTrace."""
from __future__ import annotations

from typing import Any

from ..protocol.analysis import SemanticPlan, SemanticRunReport
from ..protocol.events import (
    AnimationStep, Complexity, InputSource, StepType, Trace, TraceMetadata, VisualKind,
)
from ..protocol.execution import ExecutionTrace, SemanticKind
from .projection import ProjectionPlan


_STEP_MAP = {
    SemanticKind.INIT: StepType.INIT,
    SemanticKind.VISIT: StepType.VISIT,
    SemanticKind.COMPARE: StepType.COMPARE,
    SemanticKind.RETURN: StepType.RETURN,
    SemanticKind.COMPLETE: StepType.COMPLETE,
    SemanticKind.GENERIC_LINE: StepType.NOTE,
    SemanticKind.STACK_PUSH: StepType.PUSH,
    SemanticKind.STACK_POP: StepType.POP,
    SemanticKind.SET_ADD: StepType.INSERT,
    SemanticKind.SET_REMOVE: StepType.DELETE,
    SemanticKind.RANGE_UPDATE: StepType.RANGE_UPDATE,
    SemanticKind.HASH_INSERT: StepType.INSERT,
    SemanticKind.HASH_LOOKUP: StepType.COMPARE,
    SemanticKind.POINTER_MOVE: StepType.POINTER_MOVE,
}


class PlanTraceAdapter:
    def __init__(self, plan: SemanticPlan) -> None:
        self.plan = plan
        self.projection = ProjectionPlan(plan)

    def adapt(self, execution: ExecutionTrace, report: SemanticRunReport | None = None) -> Trace:
        for mapping in self.plan.step_type_map:
            fixed = _STEP_MAP.get(mapping.semantic_kind)
            if fixed is None or fixed != mapping.step_type:
                raise ValueError(f"SemanticPlan 映射不符合固定协议：{mapping.semantic_kind.value} -> {mapping.step_type.value}")
        events = {event.event_id: event for event in execution.events}
        steps: list[AnimationStep] = []
        for operation in execution.semantic_ops:
            step_type = _STEP_MAP.get(operation.kind)
            if step_type is None:
                raise ValueError(f"SemanticKind 没有固定 StepType 映射：{operation.kind.value}")
            evidence = [events[event_id] for event_id in operation.evidence_event_ids if event_id in events]
            if not evidence:
                raise ValueError(f"operation {operation.op_id} 没有有效真实事件证据")
            first = evidence[0]
            if operation.kind in {SemanticKind.RETURN, SemanticKind.COMPLETE}:
                before_locals = after_locals = first.locals_before
            else:
                before_locals = first.locals_before
                after_locals = first.locals_after or (evidence[1].locals_before if len(evidence) > 1 else first.locals_before)
            before = self.projection.project(before_locals, input_data=execution.input)
            after = self.projection.project(after_locals, input_data=execution.input)
            steps.append(AnimationStep(
                step_id=len(steps), type=step_type, targets=operation.targets,
                description=operation.description or operation.kind.value,
                narration=operation.description or operation.kind.value,
                code_line=first.original_line or first.line,
                visual_action=operation.kind.value,
                state_before=before, state_after=after,
                meta={"evidence_event_ids": operation.evidence_event_ids, "semantic_kind": operation.kind.value, "confidence": operation.confidence, **operation.data},
            ))
        quality = report.quality.value if report else ("generic" if execution.semantic_quality == "generic" else "full")
        mode = self.plan.plan_id.removeprefix("pattern_").removesuffix("_v1")
        title = {"stack": "算法演示 · 栈", "array": "算法演示 · 数组", "hash": "算法演示 · 哈希表"}.get(mode, "Valid Parentheses · 栈")
        metadata = TraceMetadata(
            algorithm="valid_parentheses" if mode.startswith("valid_parentheses") else mode or "custom",
            title=title, category="custom",
            visual_kind=self.plan.primary_visual_kind, language="python", source=InputSource.SOURCE_CODE,
            input=execution.input, expected_output={"return": execution.expected_output},
            complexity=Complexity(time="O(n)", space="O(n)", note="由手写计划描述；步骤来自真实执行事件"),
            code=execution.program.source, code_language="python", source_kind="user_code",
            execution_trace_id=execution.trace_id, description="真实执行事件驱动的栈语义演示",
        )
        return Trace(
            metadata=metadata, steps=steps,
            result={
                "return": execution.result.actual_output,
                "semantic_quality": quality,
                **({"semantic_report": report.model_dump(mode="json")} if report else {}),
            },
            verified=execution.validation.trace_verified,
            verification_notes=execution.validation.notes + execution.validation.errors,
        )
