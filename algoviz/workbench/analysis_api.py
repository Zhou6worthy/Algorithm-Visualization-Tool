"""FastAPI 路由：M7 分析 / 审核 API（只做 HTTP 映射，不含业务逻辑）。"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from ..config import Settings
from ..protocol.analysis import AlgorithmAnalysis, AnalysisStatus
from ..protocol.visual import VisualPlan


class _M7Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateAnalysisRequest(_M7Model):
    force: bool = False
    include_case_summaries: bool = True
    use_llm: bool = True
    teacher_note: str = ""


class UpdateAnalysisRequest(_M7Model):
    revision: int = Field(ge=0)
    analysis: AlgorithmAnalysis | None = None
    visual_plan: VisualPlan | None = None
    semantic_plan: Any = None
    teacher_note: str = ""


class SectionReviewRequest(_M7Model):
    revision: int = Field(ge=0)
    snapshot_hash: str
    artifact_hash: str
    decision: Literal["confirmed", "rejected"]
    note: str = ""
    acknowledge_warnings: bool = False


class ConfirmAnalysisRequest(_M7Model):
    revision: int = Field(ge=0)
    snapshot_hash: str
    analysis_hash: str
    visual_plan_hash: str | None = None
    semantic_plan_hash: str | None = None
    acknowledge_warnings: bool = False


class RejectRequest(_M7Model):
    note: str = ""


def _ensure_enabled(settings: Settings) -> None:
    if not settings.m7_analysis_enabled:
        raise HTTPException(status_code=404, detail="M7 分析功能未启用（ALGOVIZ_M7_ANALYSIS=off）")


def _review_error_to_http(exc: Exception) -> HTTPException:
    code = getattr(exc, "code", None)
    if code == "not_found":
        return HTTPException(status_code=404, detail=str(exc))
    if code in {
        "analysis_stale",
        "analysis_outdated",
        "analysis_not_confirmed",
        "section_not_available",
        "revision_conflict",
        "run_in_progress",
    }:
        return HTTPException(status_code=409, detail={"code": code, "message": str(exc)})
    return HTTPException(status_code=409, detail=str(exc))


def create_analysis_router(
    store: Any,
    service: Any,
    review: Any,
    settings: Settings,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/workbench", tags=["analysis"])

    @router.post("/projects/{project_id}/analyses", status_code=status.HTTP_201_CREATED)
    def create_analysis(project_id: str, request: CreateAnalysisRequest) -> dict:
        _ensure_enabled(settings)
        try:
            bundle = service.create(project_id, use_llm=request.use_llm, force=request.force)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="项目不存在") from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return bundle.model_dump(mode="json")

    @router.get("/projects/{project_id}/analyses")
    def list_analyses(project_id: str, limit: int = Query(default=30, ge=1, le=200)) -> list[dict]:
        _ensure_enabled(settings)
        return service.list(project_id, limit=limit)

    @router.get("/analyses/{analysis_id}")
    def get_analysis(analysis_id: str) -> dict:
        _ensure_enabled(settings)
        bundle = service.get(analysis_id)
        if bundle is None:
            raise HTTPException(status_code=404, detail="分析不存在")
        return bundle.model_dump(mode="json")

    @router.put("/analyses/{analysis_id}")
    def update_analysis(analysis_id: str, request: UpdateAnalysisRequest) -> dict:
        _ensure_enabled(settings)
        try:
            bundle = service.update(
                analysis_id,
                revision=request.revision,
                analysis=request.analysis,
                visual_plan=request.visual_plan,
                semantic_plan=request.semantic_plan,
                teacher_note=request.teacher_note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="分析不存在") from exc
        except ValueError as exc:
            if "revision" in str(exc):
                raise HTTPException(status_code=409, detail={"code": "revision_conflict", "message": str(exc)}) from exc
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return bundle.model_dump(mode="json")

    @router.post("/analyses/{analysis_id}/visual-plan")
    def generate_visual_plan(analysis_id: str) -> dict:
        _ensure_enabled(settings)
        try:
            bundle = service.generate_visual_plan(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="分析不存在") from exc
        return bundle.model_dump(mode="json")

    @router.post("/analyses/{analysis_id}/sections/{section}/review")
    def review_section(analysis_id: str, section: str, request: SectionReviewRequest) -> dict:
        _ensure_enabled(settings)
        if section not in {"analysis", "visual_plan", "semantic_plan"}:
            raise HTTPException(status_code=422, detail="未知分项，只允许 analysis/visual_plan/semantic_plan")
        try:
            bundle = review.review_section(
                analysis_id,
                section,  # type: ignore[arg-type]
                decision=request.decision,
                revision=request.revision,
                snapshot_hash=request.snapshot_hash,
                artifact_hash=request.artifact_hash,
                note=request.note,
            )
        except Exception as exc:  # noqa: BLE001
            raise _review_error_to_http(exc) from exc
        return bundle.model_dump(mode="json")

    @router.post("/analyses/{analysis_id}/confirm")
    def confirm_analysis(analysis_id: str, request: ConfirmAnalysisRequest) -> dict:
        _ensure_enabled(settings)
        try:
            bundle = review.confirm(
                analysis_id,
                revision=request.revision,
                snapshot_hash=request.snapshot_hash,
                analysis_hash=request.analysis_hash,
                visual_plan_hash=request.visual_plan_hash,
                semantic_plan_hash=request.semantic_plan_hash,
            )
        except Exception as exc:  # noqa: BLE001
            raise _review_error_to_http(exc) from exc
        return bundle.model_dump(mode="json")

    @router.post("/analyses/{analysis_id}/reject")
    def reject_analysis(analysis_id: str, request: RejectRequest) -> dict:
        _ensure_enabled(settings)
        try:
            bundle = review.reject(analysis_id, note=request.note)
        except Exception as exc:  # noqa: BLE001
            raise _review_error_to_http(exc) from exc
        return bundle.model_dump(mode="json")

    return router
