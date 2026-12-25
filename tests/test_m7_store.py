"""M7 AnalysisStore 测试：新表、迁移、读写。"""
from __future__ import annotations

import sqlite3

import pytest

from algoviz.analysis.service import AnalysisService
from algoviz.analysis.store import AnalysisStore
from algoviz.workbench.models import ProjectPayload, ProblemPayload, TestCasePayload
from algoviz.workbench.store import WorkbenchStore

SRC = "def is_valid(s):\n    return s == ''"


@pytest.fixture
def stores(tmp_path):
    db = tmp_path / "wb.sqlite3"
    wb = WorkbenchStore(db)
    st = AnalysisStore(db)
    yield wb, st, db
    wb.close()
    st.close()


def test_analysis_store_migrates_run_columns(stores) -> None:
    wb, st, db = stores
    conn = sqlite3.connect(str(db))
    names = {row[1] for row in conn.execute("PRAGMA table_info(runs)")}
    conn.close()
    assert "analysis_id" in names
    assert "analysis_snapshot_hash" in names


def test_create_and_get_bundle(stores) -> None:
    wb, st, _ = stores
    wb.create_project(
        ProjectPayload(
            name="valid",
            problem=ProblemPayload(title="有效括号", source=SRC, algorithm="valid_parentheses", source_style="function"),
            cases=[TestCasePayload(case_id="c1", name="ok", input_data={"s": "()"}, expected_output=True)],
        )
    )
    project_id = wb.list_projects()[0].project_id
    service = AnalysisService(st)
    bundle = service.create(project_id, use_llm=False)
    assert bundle.analysis_id
    loaded = st.get(bundle.analysis_id)
    assert loaded is not None
    assert loaded.analysis_hash == bundle.analysis_hash
    assert loaded.snapshot.snapshot_hash == bundle.snapshot.snapshot_hash
    assert loaded.features.function_name == "is_valid"


def test_list_analyses(stores) -> None:
    wb, st, _ = stores
    wb.create_project(
        ProjectPayload(
            name="valid",
            problem=ProblemPayload(title="有效括号", source=SRC, algorithm="valid_parentheses", source_style="function"),
            cases=[TestCasePayload(case_id="c1", name="ok", input_data={"s": "()"}, expected_output=True)],
        )
    )
    project_id = wb.list_projects()[0].project_id
    service = AnalysisService(st)
    service.create(project_id, use_llm=False)
    items = st.list(project_id)
    assert len(items) == 1
    assert items[0]["status"] == "needs_review"
