"""M7 AnalysisReviewService：分项审核与整体确认；不分析、不运行。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from ..protocol.analysis import (
    AdapterDecision,
    AnalysisBundle,
    AnalysisStatus,
    ReviewDecision,
    SectionReview,
)
from .canonical import CanonicalHasher
from .input_binder import InputBinder
from .store import AnalysisStore

SectionName = Literal["analysis", "visual_plan", "semantic_plan"]


class ReviewError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AnalysisReviewService:
    def __init__(self, store: AnalysisStore) -> None:
        self.store = store
        self.binder = InputBinder()

    # ------------------------------------------------------------------ 分项审核
    def review_section(
        self,
        analysis_id: str,
        section: SectionName,
        *,
        decision: Literal["confirmed", "rejected"],
        revision: int,
        snapshot_hash: str,
        artifact_hash: str,
        note: str = "",
    ) -> AnalysisBundle:
        bundle = self._load(analysis_id)
        if bundle.revision != revision:
            raise ReviewError("revision_conflict", f"revision 冲突：期望 {bundle.revision}，收到 {revision}")
        self._assert_not_stale(bundle)

        if section not in self._available_sections(bundle):
            raise ReviewError("section_not_available", f"当前阶段不开放 {section} 分项审核")
        expected = self._artifact_hash(bundle, section)
        if expected is None or expected != artifact_hash:
            raise ReviewError("analysis_outdated", f"{section} 内容 hash 与确认值不一致")

        review = bundle.review.model_copy(deep=True)
        current = getattr(review, section)
        new_section = SectionReview(
            decision=ReviewDecision(decision),
            revision=revision,
            artifact_hash=artifact_hash,
            note=note,
            decided_at=_now(),
            decided_by="teacher",
        )
        setattr(review, section, new_section)
        review.required_sections = self._required_sections(bundle)
        review.overall = self._compute_overall(review, bundle)
        updated = bundle.model_copy(
            update={
                "review": review,
                "status": self._status_for(review),
                "updated_at": _now(),
            }
        )
        self.store.update(updated)
        self.store.record_event(analysis_id, revision, f"review.{section}", {"decision": decision})
        return updated

    # ------------------------------------------------------------------ 整体确认
    def confirm(
        self,
        analysis_id: str,
        *,
        revision: int,
        snapshot_hash: str,
        analysis_hash: str,
        visual_plan_hash: str | None = None,
        semantic_plan_hash: str | None = None,
    ) -> AnalysisBundle:
        bundle = self._load(analysis_id)
        if bundle.revision != revision:
            raise ReviewError("revision_conflict", f"revision 冲突：期望 {bundle.revision}，收到 {revision}")
        self._assert_not_stale(bundle)

        required = self._required_sections(bundle)
        for section in required:
            section_review: SectionReview = getattr(bundle.review, section)
            if section_review.decision != ReviewDecision.CONFIRMED:
                raise ReviewError("analysis_not_confirmed", f"分项 {section} 未确认")
            if section_review.artifact_hash != self._artifact_hash(bundle, section):
                raise ReviewError("analysis_outdated", f"分项 {section} 的 hash 与确认值不一致")

        if bundle.analysis_hash != analysis_hash:
            raise ReviewError("analysis_outdated", "analysis_hash 与当前内容不一致")

        review = bundle.review.model_copy(deep=True)
        review.overall = ReviewDecision.CONFIRMED
        review.confirmed_at = _now()
        review.confirmed_by = "teacher"
        review.confirmed_snapshot_hash = snapshot_hash
        review.confirmed_revision = revision
        updated = bundle.model_copy(
            update={
                "review": review,
                "status": AnalysisStatus.CONFIRMED,
                "confirmed_snapshot": bundle.snapshot,
                "confirmed_revision": revision,
                "confirmed_analysis_hash": bundle.analysis_hash,
                "confirmed_visual_plan_hash": bundle.visual_plan_hash,
                "confirmed_semantic_plan_hash": bundle.semantic_plan_hash,
                "updated_at": _now(),
            }
        )
        self.store.update(updated)
        self.store.record_event(analysis_id, revision, "confirm", {"required_sections": required})
        return updated

    # ------------------------------------------------------------------ 拒绝
    def reject(self, analysis_id: str, *, note: str = "") -> AnalysisBundle:
        bundle = self._load(analysis_id)
        review = bundle.review.model_copy(deep=True)
        review.overall = ReviewDecision.REJECTED
        review.analysis = SectionReview(decision=ReviewDecision.REJECTED, note=note, decided_at=_now())
        updated = bundle.model_copy(
            update={"review": review, "status": AnalysisStatus.REJECTED, "updated_at": _now()}
        )
        self.store.update(updated)
        self.store.record_event(analysis_id, bundle.revision, "reject", {"note": note})
        return updated

    # ------------------------------------------------------------------ helpers
    def _load(self, analysis_id: str) -> AnalysisBundle:
        bundle = self.store.get(analysis_id)
        if bundle is None:
            raise ReviewError("not_found", "分析不存在")
        return bundle

    def _assert_not_stale(self, bundle: AnalysisBundle) -> None:
        if bundle.status == AnalysisStatus.STALE:
            raise ReviewError("analysis_stale", "输入已变化，分析结果过期")
        current = self._current_snapshot_hash(bundle.project_id)
        if current is not None and current != bundle.snapshot.snapshot_hash:
            stale = bundle.model_copy(update={"status": AnalysisStatus.STALE})
            self.store.update(stale)
            raise ReviewError("analysis_stale", "输入已变化，分析结果过期")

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
        binding = self._binding(cases, signature)
        return CanonicalHasher.snapshot_hash(
            source=source,
            problem=problem,
            cases=cases,
            entry_point=signature.entry_point,
            source_style=source_style,
            input_binding=binding,
        )

    def _binding(self, cases: list[dict[str, Any]], signature: Any) -> dict[str, Any]:
        base = {
            "mode": "by_name",
            "ordered_args": [p.name for p in signature.positional_params],
            "ignored_self": False,
            "source_style": signature.source_style,
            "unsupported_reason": None,
        }
        if not cases:
            return base
        result = self.binder.bind(cases[0].get("input_data") or {}, signature, mode="by_name")
        if result.unsupported_reason:
            base["unsupported_reason"] = result.unsupported_reason
        if result.ignored_self:
            base["ignored_self"] = True
        return base

    def _available_sections(self, bundle: AnalysisBundle) -> set[SectionName]:
        sections: set[SectionName] = {"analysis"}
        if bundle.visual_plan is not None:
            sections.add("visual_plan")
        if bundle.semantic_plan is not None:
            sections.add("semantic_plan")
        return sections

    def _required_sections(self, bundle: AnalysisBundle) -> list[SectionName]:
        # L0（generic/unsupported）只需要 analysis + visual_plan；
        # L1/L2 还需要 semantic_plan。
        needs_semantic = bundle.analysis.adapter_decision not in {
            AdapterDecision.GENERIC_ONLY,
            AdapterDecision.UNSUPPORTED,
        }
        if needs_semantic:
            return ["analysis", "visual_plan", "semantic_plan"]
        return ["analysis", "visual_plan"]

    def _artifact_hash(self, bundle: AnalysisBundle, section: SectionName) -> str | None:
        if section == "analysis":
            return bundle.analysis_hash
        if section == "visual_plan":
            return bundle.visual_plan_hash
        if section == "semantic_plan":
            return bundle.semantic_plan_hash
        return None

    def _compute_overall(self, review: Any, bundle: AnalysisBundle) -> ReviewDecision:
        for section in self._required_sections(bundle):
            if getattr(review, section).decision != ReviewDecision.CONFIRMED:
                return ReviewDecision.PENDING
        return ReviewDecision.CONFIRMED

    def _status_for(self, review: Any) -> AnalysisStatus:
        if review.overall == ReviewDecision.CONFIRMED:
            return AnalysisStatus.CONFIRMED
        if review.overall == ReviewDecision.REJECTED:
            return AnalysisStatus.REJECTED
        any_confirmed = any(
            getattr(review, section).decision == ReviewDecision.CONFIRMED
            for section in ("analysis", "visual_plan", "semantic_plan")
        )
        return AnalysisStatus.PARTIALLY_CONFIRMED if any_confirmed else AnalysisStatus.NEEDS_REVIEW
