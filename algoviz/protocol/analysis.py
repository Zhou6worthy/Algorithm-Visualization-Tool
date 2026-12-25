"""M7 分析协议：AI 算法分析、组件匹配、状态投影与语义计划。

这些模型是 M7 计划新增，不是 M1～M6 已有代码。它们只描述“分析结果和
方案”，不包含任何可执行代码或真实执行事实。真实执行数据仍由
``ExecutionTrace`` / ``AnimationTrace`` 承载。
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Annotated, Literal

from pydantic import Field

from .events import CustomState, StepType, StrictModel, VisualKind
from .execution import AssignmentFact, BranchFact, LoopFact, SemanticKind
from .visual import ComponentKind, VisualPlan


# --------------------------------------------------------------------------- 枚举
class AnalysisStatus(str, Enum):
    DRAFT = "draft"
    NEEDS_REVIEW = "needs_review"
    PARTIALLY_CONFIRMED = "partially_confirmed"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    UNSUPPORTED = "unsupported"
    STALE = "stale"
    FAILED = "failed"


class AnalysisSource(str, Enum):
    STATIC = "static"
    LLM = "llm"
    TEACHER = "teacher"
    HYBRID = "hybrid"


class StructureKind(str, Enum):
    ARRAY = "array"
    STRING = "string"
    MATRIX = "matrix"
    LINKED_LIST = "linked_list"
    TREE = "tree"
    GRAPH = "graph"
    STACK = "stack"
    QUEUE = "queue"
    SET = "set"
    MAP = "map"
    VARIABLES = "variables"


class VariableRole(str, Enum):
    INPUT = "input"
    INDEX = "index"
    POINTER = "pointer"
    VALUE = "value"
    ACCUMULATOR = "accumulator"
    CONTAINER = "container"
    RESULT = "result"
    OTHER = "other"


class AdapterDecision(str, Enum):
    REUSE_EXISTING = "reuse_existing"
    SYNTHESIZE_PLAN = "synthesize_plan"
    GENERIC_ONLY = "generic_only"
    UNSUPPORTED = "unsupported"


class Criticality(str, Enum):
    CORE = "core"
    AUXILIARY = "auxiliary"


class SemanticQuality(str, Enum):
    FULL = "full"
    PARTIAL = "partial"
    GENERIC = "generic"
    NONE = "none"


class SemanticGapKind(str, Enum):
    RULE_NOT_MATCHED = "rule_not_matched"
    AFTER_MISSING = "after_missing"
    VARIABLE_MISSING = "variable_missing"
    VALUE_TRUNCATED = "value_truncated"
    PROJECTION_UNSUPPORTED = "projection_unsupported"
    COMPONENT_DATA_MISSING = "component_data_missing"
    TRACE_INCOMPLETE = "trace_incomplete"


class ReviewDecision(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    NOT_APPLICABLE = "not_applicable"


# --------------------------------------------------------------------------- 代码特征
class ArgBinding(StrictModel):
    """一个函数参数的绑定事实（来自 AST，不是猜测）。"""

    name: str
    kind: Literal[
        "positional", "positional_only", "keyword_only", "var_positional", "var_keyword"
    ] = "positional"
    has_default: bool = False
    source_key: str | None = None


class SubscriptFact(StrictModel):
    """obj[key] 的读或写。"""

    target: str
    line: int
    kind: Literal["read", "write"] = "read"


class CallFact(StrictModel):
    """一次方法/函数调用（调用名、接收者、行号）。"""

    name: str
    line: int
    receiver: str | None = None
    args: list[str] = Field(default_factory=list)


class ContainerCandidate(StrictModel):
    """从 AST 推断出的容器候选（低置信度，非执行事实）。"""

    variable: str
    kind: StructureKind
    line: int
    evidence: str = ""


class CodeFeatures(StrictModel):
    """可信 AST 事实；LLM 只能基于它解释，不能修改它。"""

    schema_version: Literal["1.0"] = "1.0"
    source_hash: str
    function_name: str
    args: list[str]
    returns: int
    loops: list[LoopFact]
    branches: list[BranchFact]
    assignments: list[AssignmentFact]
    reads: dict[str, list[int]]
    writes: dict[str, list[int]]
    subscripts: list[SubscriptFact]
    calls: list[CallFact]
    imports: list[str]
    has_recursion: bool
    container_candidates: list[ContainerCandidate]
    input_binding: list[ArgBinding]
    source_lines: int = 0


# --------------------------------------------------------------------------- 算法分析
class Evidence(StrictModel):
    kind: Literal["ast", "line", "identifier", "llm", "teacher"]
    detail: str
    line: int | None = None
    identifier: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class DetectedStructure(StrictModel):
    structure_id: str
    kind: StructureKind
    variable: str
    role: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[Evidence] = Field(default_factory=list)
    shape_hint: dict[str, Any] = Field(default_factory=dict)


class DetectedVariable(StrictModel):
    name: str
    role: VariableRole
    type_hint: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[Evidence] = Field(default_factory=list)


class DetectedOperation(StrictModel):
    op: str
    line: int | None = None
    variables: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[Evidence] = Field(default_factory=list)


class ComplexityEstimate(StrictModel):
    time: str = "未知"
    space: str = "未知"
    basis: Literal["static", "llm", "teacher", "sample"] = "static"
    confidence: float = 0.3


class AlgorithmAnalysis(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    algorithm_key: str = "auto"
    title: str
    family: str = "unknown"
    confidence: float = Field(ge=0.0, le=1.0)
    input_signature: list[str] = Field(default_factory=list)
    output_hint: str = ""
    structures: list[DetectedStructure] = Field(default_factory=list)
    variables: list[DetectedVariable] = Field(default_factory=list)
    operations: list[DetectedOperation] = Field(default_factory=list)
    phases: list[str] = Field(default_factory=list)
    visual_intent: list[str] = Field(default_factory=list)
    complexity: ComplexityEstimate = Field(default_factory=ComplexityEstimate)
    adapter_decision: AdapterDecision
    existing_profile_key: str | None = None
    warnings: list[str] = Field(default_factory=list)
    source: AnalysisSource = AnalysisSource.STATIC
    evidence: list[Evidence] = Field(default_factory=list)


# --------------------------------------------------------------------------- 组件匹配
class ComponentMatch(StrictModel):
    kind: ComponentKind
    score: float
    selected: bool
    required_data: list[str] = Field(default_factory=list)
    available_data: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    options: dict[str, Any] = Field(default_factory=dict)


class VisualPlanProposal(StrictModel):
    visual_plan: VisualPlan | None = None
    matches: list[ComponentMatch] = Field(default_factory=list)
    layout_template: str = ""
    fallback_used: bool = False
    warnings: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- 状态投影
class ArrayProjection(StrictModel):
    target: Literal["array"] = "array"
    values_var: str
    pointers: dict[str, str] = Field(default_factory=dict)
    range_left_var: str | None = None
    range_right_var: str | None = None
    found_var: str | None = None
    target_var: str | None = None


class MapProjection(StrictModel):
    target: Literal["dict_state"] = "dict_state"
    entries_var: str
    lookup_key_var: str | None = None
    lookup_status_var: str | None = None


class SequenceProjection(StrictModel):
    target: Literal["stack", "queue", "set"]
    items_var: str
    front_var: str | None = None
    rear_var: str | None = None


class VariablesProjection(StrictModel):
    target: Literal["variables"] = "variables"
    names: list[str] = Field(default_factory=list)
    changed_only: bool = False


class CustomProjection(StrictModel):
    target: Literal["custom"] = "custom"
    heading: str = "代码级演示"
    note: str = ""
    reason: str = ""


Projection = Annotated[
    ArrayProjection | MapProjection | SequenceProjection | VariablesProjection | CustomProjection,
    Field(discriminator="target"),
]


# --------------------------------------------------------------------------- 语义计划
class SemanticGap(StrictModel):
    rule_id: str
    kind: SemanticGapKind
    criticality: Criticality
    event_id: int | None = None
    detail: str = ""


class SemanticRunReport(StrictModel):
    quality: SemanticQuality = SemanticQuality.NONE
    level: Literal["L0", "L1", "L2", "L3", "unknown"] = "unknown"
    core_rules: list[str] = Field(default_factory=list)
    matched_core_rules: list[str] = Field(default_factory=list)
    auxiliary_rules: list[str] = Field(default_factory=list)
    matched_auxiliary_rules: list[str] = Field(default_factory=list)
    attempted_operations: list[int] = Field(default_factory=list)
    gaps: list[SemanticGap] = Field(default_factory=list)
    semantic_steps_withheld: bool = False
    fallback_used: bool = False
    reasons: list[str] = Field(default_factory=list)


class RuleGuard(StrictModel):
    variable: str
    exists: bool = True
    equals: Any = None
    type_is: str | None = None


class RuleTrigger(StrictModel):
    event_types: list[Literal["line", "return", "exception"]] = Field(default_factory=lambda: ["line"])
    lines: list[int] = Field(default_factory=list)
    changed_any: list[str] = Field(default_factory=list)
    branch_kind: Literal["if_true", "if_false", "loop_back"] | None = None
    guards: list[RuleGuard] = Field(default_factory=list)


class SemanticRule(StrictModel):
    rule_id: str
    priority: int = 0
    criticality: Criticality = Criticality.AUXILIARY
    trigger: RuleTrigger = Field(default_factory=RuleTrigger)
    op_kind: SemanticKind
    targets: dict[str, str] = Field(default_factory=dict)
    value_vars: list[str] = Field(default_factory=list)
    description: str = ""
    confidence: float = 0.7
    require_changed: list[str] = Field(default_factory=list)
    requires_after: bool = True
    allow_truncated: bool = False


class StepTypeMapping(StrictModel):
    semantic_kind: SemanticKind
    step_type: StepType


class SemanticPlan(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    plan_id: str
    source: Literal["pattern", "llm", "teacher", "existing"] = "pattern"
    primary_visual_kind: VisualKind
    projections: list[Projection] = Field(default_factory=list)
    rules: list[SemanticRule] = Field(default_factory=list)
    required_core_rules: list[str] = Field(default_factory=list)
    step_type_map: list[StepTypeMapping] = Field(default_factory=list)
    generic_fallback: bool = True
    confidence: float = 0.5
    warnings: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- 校验与审核
class AnalysisValidation(StrictModel):
    schema_ok: bool = False
    evidence_ok: bool = False
    static_consistency_ok: bool = False
    source_hash_ok: bool = False
    component_data_ok: bool = False
    semantic_plan_ok: bool = False
    executable: bool = False
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SectionReview(StrictModel):
    """一个分项的审核记录；绑定 revision 和内容 hash。"""

    decision: ReviewDecision = ReviewDecision.PENDING
    revision: int = 0
    artifact_hash: str | None = None
    note: str = ""
    decided_at: str | None = None
    decided_by: str = "teacher"


class AnalysisReview(StrictModel):
    analysis: SectionReview = Field(default_factory=SectionReview)
    visual_plan: SectionReview = Field(default_factory=SectionReview)
    semantic_plan: SectionReview = Field(default_factory=SectionReview)
    overall: ReviewDecision = ReviewDecision.PENDING
    required_sections: list[
        Literal["analysis", "visual_plan", "semantic_plan"]
    ] = Field(default_factory=list)
    edited_fields: list[str] = Field(default_factory=list)
    note: str = ""
    confirmed_at: str | None = None
    confirmed_by: str = "teacher"
    confirmed_snapshot_hash: str | None = None
    confirmed_revision: int | None = None


class AnalysisSnapshot(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    source_hash: str
    problem_hash: str
    cases_hash: str
    entry_point: str
    source_style: Literal["function", "leetcode_class"]
    language: Literal["python"] = "python"
    input_binding: dict[str, Any] = Field(default_factory=dict)
    snapshot_hash: str


class AnalysisBundle(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    analysis_id: str = ""
    project_id: str
    snapshot: AnalysisSnapshot
    revision: int = 0
    status: AnalysisStatus = AnalysisStatus.NEEDS_REVIEW
    analysis: AlgorithmAnalysis
    analysis_hash: str
    features: CodeFeatures
    matches: list[ComponentMatch] = Field(default_factory=list)
    visual_plan: VisualPlan | None = None
    semantic_plan: SemanticPlan | None = None
    visual_plan_hash: str | None = None
    semantic_plan_hash: str | None = None
    validation: AnalysisValidation = Field(default_factory=AnalysisValidation)
    review: AnalysisReview = Field(default_factory=AnalysisReview)
    llm_usage: dict[str, Any] = Field(default_factory=dict)
    confirmed_snapshot: AnalysisSnapshot | None = None
    confirmed_revision: int | None = None
    confirmed_analysis_hash: str | None = None
    confirmed_visual_plan_hash: str | None = None
    confirmed_semantic_plan_hash: str | None = None
    created_at: str = ""
    updated_at: str = ""
