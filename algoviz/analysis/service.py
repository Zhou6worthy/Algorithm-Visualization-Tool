"""M7 AnalysisService：创建/编辑分析草稿；不审核、不确认、不运行。"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from ..config import Settings, get_settings
from ..protocol.analysis import (
    AdapterDecision,
    AlgorithmAnalysis,
    AnalysisBundle,
    AnalysisReview,
    AnalysisSnapshot,
    AnalysisStatus,
    AnalysisValidation,
    ReviewDecision,
    SectionReview,
)
from ..protocol.visual import VisualPlan
from .analyzer import AlgorithmAnalyzer
from .canonical import CanonicalHasher
from .code_features import CodeFeatureAnalyzer
from .input_binder import InputBinder
from .matcher import ComponentMatcher
from .store import AnalysisStore
from .validator import AnalysisValidator

log = logging.getLogger("algoviz.analysis")


class AnalysisServiceError(ValueError):
    pass


class AnalysisNotFound(KeyError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AnalysisService:
    def __init__(
        self,
        store: AnalysisStore,
        *,
        settings: Settings | None = None,
        analyzer: AlgorithmAnalyzer | None = None,
    ) -> None:
        self.store = store
        self.settings = settings or get_settings()
        self.analyzer = analyzer or AlgorithmAnalyzer(self.settings)
        self.features_analyzer = CodeFeatureAnalyzer()
        self.binder = InputBinder()
        self.matcher = ComponentMatcher()
        self.validator = AnalysisValidator(
            self.analyzer.capability_kinds,
            self.analyzer.existing_profiles,
        )

    # ------------------------------------------------------------------ create
    def create(self, project_id: str, *, use_llm: bool = True, force: bool = False) -> AnalysisBundle:
        project_input = self.store.get_project_input(project_id)
        if project_input is None:
            raise AnalysisNotFound(project_id)
        problem = project_input["problem"]
        cases = project_input["cases"]
        source = str(problem.get("source") or "")
        source_style = str(problem.get("source_style") or "function")
        if not source.strip():
            raise AnalysisServiceError("源码为空，无法分析")

        try:
            features = self.features_analyzer.analyze(source, source_style=source_style)
            signature = self.binder.extract_signature(source, source_style)
        except (SyntaxError, ValueError) as exc:
            raise AnalysisServiceError(f"源码解析失败：{exc}") from exc
        input_binding = self._build_binding(cases, signature)

        snapshot = AnalysisSnapshot(
            source_hash=CanonicalHasher.source_hash(source),
            problem_hash=CanonicalHasher.problem_hash(problem),
            cases_hash=CanonicalHasher.cases_hash(cases),
            entry_point=signature.entry_point,
            source_style=source_style,  # type: ignore[arg-type]
            language="python",
            input_binding=input_binding,
            snapshot_hash=CanonicalHasher.snapshot_hash(
                source=source,
                problem=problem,
                cases=cases,
                entry_point=signature.entry_point,
                source_style=source_style,
                input_binding=input_binding,
            ),
        )

        analysis, usage = self.analyzer.analyze(
            features,
            problem,
            cases,
            source_style=source_style,
            use_llm=use_llm,
        )
        validation = self.validator.validate(analysis, features)

        bundle = AnalysisBundle(
            project_id=project_id,
            snapshot=snapshot,
            revision=0,
            status=AnalysisStatus.NEEDS_REVIEW,
            analysis=analysis,
            analysis_hash=CanonicalHasher.analysis_hash(analysis),
            features=features,
            validation=validation,
            review=self._initial_review(analysis),
            llm_usage=usage,
            created_at=_now(),
            updated_at=_now(),
        )
        return self.store.create(bundle)

    def _build_binding(self, cases: list[dict[str, Any]], signature: Any) -> dict[str, Any]:
        base = {
            "mode": "by_name",
            "ordered_args": [p.name for p in signature.positional_params],
            "ignored_self": False,
            "source_style": signature.source_style,
            "unsupported_reason": None,
        }
        if not cases:
            return base
        first = cases[0].get("input_data") or {}
        result = self.binder.bind(first, signature, mode="by_name")
        if result.unsupported_reason:
            base["unsupported_reason"] = result.unsupported_reason
        if result.ignored_self:
            base["ignored_self"] = True
        return base

    def _initial_review(self, analysis: AlgorithmAnalysis) -> AnalysisReview:
        needs_semantic = analysis.adapter_decision not in {
            AdapterDecision.GENERIC_ONLY,
            AdapterDecision.UNSUPPORTED,
        }
        return AnalysisReview(
            analysis=SectionReview(decision=ReviewDecision.PENDING),
            visual_plan=SectionReview(decision=ReviewDecision.PENDING),
            semantic_plan=SectionReview(
                decision=ReviewDecision.PENDING if needs_semantic else ReviewDecision.NOT_APPLICABLE
            ),
            required_sections=(
                ["analysis", "visual_plan", "semantic_plan"]
                if needs_semantic
                else ["analysis", "visual_plan"]
            ),
        )

    # ------------------------------------------------------------------ read
    def get(self, analysis_id: str) -> AnalysisBundle | None:
        bundle = self.store.get(analysis_id)
        if bundle is None:
            return None
        refreshed = self._refresh_staleness(bundle)
        return refreshed

    def list(self, project_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        return self.store.list(project_id, limit=limit)

    def generate_visual_plan(self, analysis_id: str) -> AnalysisBundle:
        bundle = self.store.get(analysis_id)
        if bundle is None:
            raise AnalysisNotFound(analysis_id)
        bundle = self._refresh_staleness(bundle)
        proposal = self.matcher.match(bundle.analysis, bundle.features)
        review = bundle.review.model_copy(deep=True)
        review.visual_plan = SectionReview(decision=ReviewDecision.PENDING)
        review.overall = ReviewDecision.PENDING
        updated = bundle.model_copy(
            update={
                "matches": proposal.matches,
                "visual_plan": proposal.visual_plan,
                "visual_plan_hash": (
                    CanonicalHasher.visual_plan_hash(proposal.visual_plan)
                    if proposal.visual_plan is not None
                    else None
                ),
                "validation": bundle.validation.model_copy(
                    update={
                        "component_data_ok": proposal.visual_plan is not None,
                        "warnings": list(bundle.validation.warnings) + list(proposal.warnings),
                    }
                ),
                "review": review,
                "updated_at": _now(),
            }
        )
        return self.store.update(updated)

    def _refresh_staleness(self, bundle: AnalysisBundle) -> AnalysisBundle:
        if bundle.status in {AnalysisStatus.STALE, AnalysisStatus.FAILED, AnalysisStatus.REJECTED}:
            return bundle
        current = self._current_snapshot_hash(bundle.project_id)
        if current is not None and current != bundle.snapshot.snapshot_hash:
            bundle = bundle.model_copy(update={"status": AnalysisStatus.STALE})
            self.store.update(bundle)
        return bundle

    def _current_snapshot_hash(self, project_id: str) -> str | None:
        project_input = self.store.get_project_input(project_id)
        if project_input is None:
            return None
        problem = project_input["problem"]
        cases = project_input["cases"]
        source = str(problem.get("source") or "")
        source_style = str(problem.get("source_style") or "function")
        try:
            signature = self.binder.extract_signature(source, source_style)
        except (SyntaxError, ValueError):
            return None
        binding = self._build_binding(cases, signature)
        return CanonicalHasher.snapshot_hash(
            source=source,
            problem=problem,
            cases=cases,
            entry_point=signature.entry_point,
            source_style=source_style,
            input_binding=binding,
        )

    # ------------------------------------------------------------------ update
    def update(
        self,
        analysis_id: str,
        *,
        revision: int,
        analysis: AlgorithmAnalysis | None = None,
        visual_plan: VisualPlan | None = None,
        semantic_plan: Any | None = None,
        teacher_note: str = "",
    ) -> AnalysisBundle:
        bundle = self.store.get(analysis_id)
        if bundle is None:
            raise AnalysisNotFound(analysis_id)
        if bundle.revision != revision:
            raise AnalysisServiceError(f"revision 冲突：期望 {bundle.revision}，收到 {revision}")
        if semantic_plan is not None:
            raise AnalysisServiceError("semantic_plan 尚不支持编辑（M7-4 开放）")

        updated = bundle.model_copy(update={"revision": bundle.revision + 1, "updated_at": _now()})
        review = updated.review.model_copy(deep=True)
        review.overall = ReviewDecision.PENDING
        review.edited_fields = list(review.edited_fields)
        if teacher_note:
            review.note = teacher_note

        if analysis is not None:
            updated.analysis = analysis
            updated.analysis_hash = CanonicalHasher.analysis_hash(analysis)
            updated.validation = self.validator.validate(analysis, updated.features)
            review.analysis = SectionReview(decision=ReviewDecision.PENDING)
            review.visual_plan = SectionReview(decision=ReviewDecision.PENDING)
            review.semantic_plan = SectionReview(decision=ReviewDecision.PENDING)
            review.edited_fields.append("analysis")
        if visual_plan is not None:
            updated.visual_plan = visual_plan
            updated.visual_plan_hash = CanonicalHasher.visual_plan_hash(visual_plan)
            review.visual_plan = SectionReview(decision=ReviewDecision.PENDING)
            review.semantic_plan = SectionReview(decision=ReviewDecision.PENDING)
            review.edited_fields.append("visual_plan")

        # 编辑后任何 confirmed_* 指纹失效。
        updated.confirmed_analysis_hash = None
        updated.confirmed_visual_plan_hash = None
        updated.confirmed_semantic_plan_hash = None
        updated.confirmed_revision = None
        updated.review = review
        updated.status = AnalysisStatus.NEEDS_REVIEW
        return self.store.update(updated)
