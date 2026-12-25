"""M7 分析 API 测试：创建/分析/分项审核/确认/过期。"""
from __future__ import annotations

from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from algoviz.analysis.review import AnalysisReviewService
from algoviz.analysis.service import AnalysisService
from algoviz.analysis.store import AnalysisStore
from algoviz.config import Settings
from algoviz.workbench.analysis_api import create_analysis_router
from algoviz.workbench.api import create_workbench_router
from algoviz.workbench.service import WorkbenchRunService
from algoviz.workbench.store import WorkbenchStore

VALID_PAREN = '''def is_valid(s):
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
        else:
            return False
    return not stack
'''

INC = "def inc(x):\n    return x + 1"


def _make_app(tmp_path, *, enabled: bool = True) -> FastAPI:
    settings = Settings()
    settings.m7_analysis_enabled = enabled
    settings.output_dir = tmp_path / "out"
    settings.output_dir.mkdir(parents=True, exist_ok=True)

    wb = WorkbenchStore(settings.workbench_db_path)
    ws = WorkbenchRunService(wb, settings, max_workers=1)
    st = AnalysisStore(settings.workbench_db_path)
    svc = AnalysisService(st, settings=settings)
    rev = AnalysisReviewService(st)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        ws.close()
        wb.close()
        st.close()

    app = FastAPI(lifespan=lifespan)
    app.include_router(create_workbench_router(wb, ws))
    app.include_router(create_analysis_router(st, svc, rev, settings))
    return app


def _create_project(client: TestClient, *, source: str, algorithm: str) -> str:
    response = client.post(
        "/api/v1/workbench/projects",
        json={
            "name": "p",
            "problem": {"title": "t", "source": source, "algorithm": algorithm, "source_style": "function"},
            "cases": [{"case_id": "c1", "name": "ok", "input_data": {"s": "()"}, "expected_output": True}],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["project_id"]


def test_flag_off_returns_404(tmp_path) -> None:
    app = _make_app(tmp_path, enabled=False)
    with TestClient(app) as client:
        response = client.post("/api/v1/workbench/projects/does-not-matter/analyses", json={"use_llm": False})
        assert response.status_code == 404


def test_l0_analysis_review_and_confirm(tmp_path) -> None:
    app = _make_app(tmp_path)
    with TestClient(app) as client:
        project_id = _create_project(client, source=INC, algorithm="inc")
        created = client.post(
            f"/api/v1/workbench/projects/{project_id}/analyses", json={"use_llm": False}
        )
        assert created.status_code == 201, created.text
        bundle = created.json()
        analysis_id = bundle["analysis_id"]
        assert bundle["status"] == "needs_review"
        assert bundle["review"]["required_sections"] == ["analysis", "visual_plan"]

        # 未生成 VisualPlan 前，visual_plan 分项不可审核。
        not_ready = client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/sections/visual_plan/review",
            json={"revision": 0, "snapshot_hash": bundle["snapshot"]["snapshot_hash"], "artifact_hash": "x", "decision": "confirmed"},
        )
        assert not_ready.status_code == 409
        assert not_ready.json()["detail"]["code"] == "section_not_available"

        # 生成 VisualPlan。
        plan = client.post(f"/api/v1/workbench/analyses/{analysis_id}/visual-plan")
        assert plan.status_code == 200, plan.text
        bundle = plan.json()
        assert bundle["visual_plan_hash"]

        # 确认 analysis + visual_plan。
        client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/sections/analysis/review",
            json={"revision": 0, "snapshot_hash": bundle["snapshot"]["snapshot_hash"], "artifact_hash": bundle["analysis_hash"], "decision": "confirmed"},
        )
        client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/sections/visual_plan/review",
            json={"revision": 0, "snapshot_hash": bundle["snapshot"]["snapshot_hash"], "artifact_hash": bundle["visual_plan_hash"], "decision": "confirmed"},
        )
        confirmed = client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/confirm",
            json={"revision": 0, "snapshot_hash": bundle["snapshot"]["snapshot_hash"], "analysis_hash": bundle["analysis_hash"], "visual_plan_hash": bundle["visual_plan_hash"]},
        )
        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["status"] == "confirmed"


def test_l1_confirm_blocked_without_semantic_plan(tmp_path) -> None:
    app = _make_app(tmp_path)
    with TestClient(app) as client:
        project_id = _create_project(client, source=VALID_PAREN, algorithm="valid_parentheses")
        created = client.post(
            f"/api/v1/workbench/projects/{project_id}/analyses", json={"use_llm": False}
        ).json()
        analysis_id = created["analysis_id"]
        assert created["review"]["required_sections"] == ["analysis", "visual_plan", "semantic_plan"]

        client.post(f"/api/v1/workbench/analyses/{analysis_id}/visual-plan")
        client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/sections/analysis/review",
            json={"revision": 0, "snapshot_hash": created["snapshot"]["snapshot_hash"], "artifact_hash": created["analysis_hash"], "decision": "confirmed"},
        )
        bundle = client.get(f"/api/v1/workbench/analyses/{analysis_id}").json()
        client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/sections/visual_plan/review",
            json={"revision": 0, "snapshot_hash": created["snapshot"]["snapshot_hash"], "artifact_hash": bundle["visual_plan_hash"], "decision": "confirmed"},
        )
        blocked = client.post(
            f"/api/v1/workbench/analyses/{analysis_id}/confirm",
            json={"revision": 0, "snapshot_hash": created["snapshot"]["snapshot_hash"], "analysis_hash": created["analysis_hash"], "visual_plan_hash": bundle["visual_plan_hash"]},
        )
        assert blocked.status_code == 409
        assert blocked.json()["detail"]["code"] == "analysis_not_confirmed"


def test_source_change_marks_stale(tmp_path) -> None:
    app = _make_app(tmp_path)
    with TestClient(app) as client:
        project_id = _create_project(client, source=VALID_PAREN, algorithm="valid_parentheses")
        bundle = client.post(
            f"/api/v1/workbench/projects/{project_id}/analyses", json={"use_llm": False}
        ).json()
        analysis_id = bundle["analysis_id"]
        # 修改源码。
        changed = VALID_PAREN.replace("return not stack", "return True")
        response = client.put(
            f"/api/v1/workbench/projects/{project_id}",
            json={
                "name": "p",
                "problem": {"title": "t", "source": changed, "algorithm": "valid_parentheses", "source_style": "function"},
                "cases": [{"case_id": "c1", "name": "ok", "input_data": {"s": "()"}, "expected_output": True}],
            },
        )
        assert response.status_code == 200, response.text
        refreshed = client.get(f"/api/v1/workbench/analyses/{analysis_id}")
        assert refreshed.status_code == 200
        assert refreshed.json()["status"] == "stale"
