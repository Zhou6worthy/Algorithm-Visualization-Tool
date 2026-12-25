"""M7 AnalysisStore：analyses / analysis_events 的读写与 runs 迁移。

与 WorkbenchStore 共用同一个 ``workbench.sqlite3``，但只负责分析相关的表与
runs 的追溯列；不调用 LLM、不做审核决策、不执行代码。
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..protocol.analysis import (
    AnalysisBundle,
    AnalysisSnapshot,
    AnalysisStatus,
    ComponentMatch,
    SemanticPlan,
)
from ..protocol.visual import VisualPlan


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _loads(value: str | None, fallback: Any) -> Any:
    if value is None:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


_RUN_TRACE_COLUMNS = {
    "analysis_id": "TEXT",
    "analysis_revision": "INTEGER",
    "analysis_hash": "TEXT",
    "analysis_snapshot_hash": "TEXT",
    "visual_plan_hash": "TEXT",
    "semantic_plan_hash": "TEXT",
}


class AnalysisStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    analysis_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                    status TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0,
                    snapshot_hash TEXT NOT NULL,
                    source_hash TEXT NOT NULL,
                    problem_hash TEXT NOT NULL,
                    cases_hash TEXT NOT NULL,
                    entry_point TEXT NOT NULL,
                    source_style TEXT NOT NULL,
                    input_binding_json TEXT NOT NULL DEFAULT '{}',
                    project_snapshot_json TEXT NOT NULL,
                    features_json TEXT NOT NULL,
                    analysis_json TEXT NOT NULL,
                    analysis_hash TEXT NOT NULL,
                    matches_json TEXT NOT NULL DEFAULT '[]',
                    visual_plan_json TEXT,
                    semantic_plan_json TEXT,
                    visual_plan_hash TEXT,
                    semantic_plan_hash TEXT,
                    validation_json TEXT NOT NULL DEFAULT '{}',
                    review_json TEXT NOT NULL DEFAULT '{}',
                    llm_json TEXT NOT NULL DEFAULT '{}',
                    confirmed_snapshot_json TEXT,
                    confirmed_revision INTEGER,
                    confirmed_analysis_hash TEXT,
                    confirmed_visual_plan_hash TEXT,
                    confirmed_semantic_plan_hash TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    confirmed_at TEXT
                );
                CREATE TABLE IF NOT EXISTS analysis_events (
                    analysis_id TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    event TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (analysis_id, revision, event)
                );
                """
            )
            self._migrate_run_columns()

    def _migrate_run_columns(self) -> None:
        existing = {row["name"] for row in self._conn.execute("PRAGMA table_info(runs)")}
        for name, sql_type in _RUN_TRACE_COLUMNS.items():
            if name not in existing:
                self._conn.execute(f"ALTER TABLE runs ADD COLUMN {name} {sql_type}")

    # ------------------------------------------------------------------ 项目输入
    def get_project_input(self, project_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT pr.title, pr.description, pr.idea, pr.source, pr.language,
                       pr.algorithm, pr.source_style
                FROM problems pr WHERE pr.project_id = ?
                """,
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            cases = self._cases(project_id)
        return {
            "problem": {
                "title": row["title"],
                "description": row["description"],
                "idea": row["idea"],
                "source": row["source"],
                "language": row["language"],
                "algorithm": row["algorithm"],
                "source_style": row["source_style"],
            },
            "cases": cases,
        }

    def _cases(self, project_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM test_cases WHERE project_id = ? ORDER BY sort_order, case_id",
            (project_id,),
        ).fetchall()
        return [
            {
                "case_id": row["case_id"],
                "name": row["name"],
                "input_data": _loads(row["input_json"], {}),
                "expected_output": _loads(row["expected_json"], None),
                "source": row["source"],
                "description": row["description"],
            }
            for row in rows
        ]

    # ------------------------------------------------------------------ analyses
    def create(self, bundle: AnalysisBundle) -> AnalysisBundle:
        if not bundle.analysis_id:
            bundle = bundle.model_copy(update={"analysis_id": f"ana_{uuid.uuid4().hex[:12]}"})
        self._upsert(bundle)
        self.record_event(bundle.analysis_id, bundle.revision, "created", {"status": bundle.status.value})
        return bundle

    def update(self, bundle: AnalysisBundle) -> AnalysisBundle:
        self._upsert(bundle)
        self.record_event(bundle.analysis_id, bundle.revision, "updated", {"status": bundle.status.value})
        return bundle

    def _upsert(self, bundle: AnalysisBundle) -> None:
        snapshot = bundle.snapshot
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO analyses(
                    analysis_id, project_id, status, revision, snapshot_hash, source_hash,
                    problem_hash, cases_hash, entry_point, source_style, input_binding_json,
                    project_snapshot_json, features_json, analysis_json, analysis_hash,
                    matches_json, visual_plan_json, semantic_plan_json, visual_plan_hash,
                    semantic_plan_hash, validation_json, review_json, llm_json,
                    confirmed_snapshot_json, confirmed_revision, confirmed_analysis_hash,
                    confirmed_visual_plan_hash, confirmed_semantic_plan_hash,
                    created_at, updated_at, confirmed_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(analysis_id) DO UPDATE SET
                    status=excluded.status, revision=excluded.revision,
                    snapshot_hash=excluded.snapshot_hash, source_hash=excluded.source_hash,
                    problem_hash=excluded.problem_hash, cases_hash=excluded.cases_hash,
                    entry_point=excluded.entry_point, source_style=excluded.source_style,
                    input_binding_json=excluded.input_binding_json,
                    project_snapshot_json=excluded.project_snapshot_json,
                    features_json=excluded.features_json, analysis_json=excluded.analysis_json,
                    analysis_hash=excluded.analysis_hash, matches_json=excluded.matches_json,
                    visual_plan_json=excluded.visual_plan_json,
                    semantic_plan_json=excluded.semantic_plan_json,
                    visual_plan_hash=excluded.visual_plan_hash,
                    semantic_plan_hash=excluded.semantic_plan_hash,
                    validation_json=excluded.validation_json, review_json=excluded.review_json,
                    llm_json=excluded.llm_json,
                    confirmed_snapshot_json=excluded.confirmed_snapshot_json,
                    confirmed_revision=excluded.confirmed_revision,
                    confirmed_analysis_hash=excluded.confirmed_analysis_hash,
                    confirmed_visual_plan_hash=excluded.confirmed_visual_plan_hash,
                    confirmed_semantic_plan_hash=excluded.confirmed_semantic_plan_hash,
                    updated_at=excluded.updated_at, confirmed_at=excluded.confirmed_at
                """,
                (
                    bundle.analysis_id,
                    bundle.project_id,
                    bundle.status.value,
                    bundle.revision,
                    snapshot.snapshot_hash,
                    snapshot.source_hash,
                    snapshot.problem_hash,
                    snapshot.cases_hash,
                    snapshot.entry_point,
                    snapshot.source_style,
                    _json(snapshot.input_binding),
                    _json(self._project_snapshot(bundle)),
                    _json(bundle.features.model_dump(mode="json")),
                    _json(bundle.analysis.model_dump(mode="json")),
                    bundle.analysis_hash,
                    _json([m.model_dump(mode="json") for m in bundle.matches]),
                    _json(bundle.visual_plan.model_dump(mode="json")) if bundle.visual_plan else None,
                    _json(bundle.semantic_plan.model_dump(mode="json")) if bundle.semantic_plan else None,
                    bundle.visual_plan_hash,
                    bundle.semantic_plan_hash,
                    _json(bundle.validation.model_dump(mode="json")),
                    _json(bundle.review.model_dump(mode="json")),
                    _json(bundle.llm_usage),
                    _json(bundle.confirmed_snapshot.model_dump(mode="json")) if bundle.confirmed_snapshot else None,
                    bundle.confirmed_revision,
                    bundle.confirmed_analysis_hash,
                    bundle.confirmed_visual_plan_hash,
                    bundle.confirmed_semantic_plan_hash,
                    bundle.created_at,
                    bundle.updated_at,
                    bundle.review.confirmed_at,
                ),
            )

    def _project_snapshot(self, bundle: AnalysisBundle) -> dict[str, Any]:
        return {
            "analysis_id": bundle.analysis_id,
            "project_id": bundle.project_id,
            "snapshot_hash": bundle.snapshot.snapshot_hash,
        }

    def get(self, analysis_id: str) -> AnalysisBundle | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM analyses WHERE analysis_id = ?", (analysis_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_bundle(row)

    def list(self, project_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        query = "SELECT analysis_id, project_id, status, revision, snapshot_hash, updated_at FROM analyses"
        params: list[Any] = []
        if project_id:
            query += " WHERE project_id = ?"
            params.append(project_id)
        query += " ORDER BY updated_at DESC, rowid DESC LIMIT ?"
        params.append(limit)
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def record_event(self, analysis_id: str, revision: int, event: str, payload: dict[str, Any]) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO analysis_events(analysis_id, revision, event, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(analysis_id, revision, event) DO UPDATE SET payload_json=excluded.payload_json
                """,
                (analysis_id, revision, event, _json(payload), _now()),
            )

    def _row_to_bundle(self, row: sqlite3.Row) -> AnalysisBundle:
        from ..protocol.analysis import AnalysisReview, AnalysisValidation, AlgorithmAnalysis, CodeFeatures

        snapshot = AnalysisSnapshot(
            source_hash=row["source_hash"],
            problem_hash=row["problem_hash"],
            cases_hash=row["cases_hash"],
            entry_point=row["entry_point"],
            source_style=row["source_style"],
            language="python",
            input_binding=_loads(row["input_binding_json"], {}),
            snapshot_hash=row["snapshot_hash"],
        )
        return AnalysisBundle(
            analysis_id=row["analysis_id"],
            project_id=row["project_id"],
            snapshot=snapshot,
            revision=int(row["revision"]),
            status=AnalysisStatus(row["status"]),
            analysis=AlgorithmAnalysis.model_validate(_loads(row["analysis_json"], {})),
            analysis_hash=row["analysis_hash"],
            features=CodeFeatures.model_validate(_loads(row["features_json"], {})),
            matches=[ComponentMatch.model_validate(item) for item in _loads(row["matches_json"], [])],
            visual_plan=VisualPlan.model_validate(_loads(row["visual_plan_json"], None)) if _loads(row["visual_plan_json"], None) else None,
            semantic_plan=SemanticPlan.model_validate(_loads(row["semantic_plan_json"], None)) if _loads(row["semantic_plan_json"], None) else None,
            visual_plan_hash=row["visual_plan_hash"],
            semantic_plan_hash=row["semantic_plan_hash"],
            validation=AnalysisValidation.model_validate(_loads(row["validation_json"], {})),
            review=AnalysisReview.model_validate(_loads(row["review_json"], {})),
            llm_usage=_loads(row["llm_json"], {}),
            confirmed_snapshot=AnalysisSnapshot.model_validate(_loads(row["confirmed_snapshot_json"], None)) if _loads(row["confirmed_snapshot_json"], None) else None,
            confirmed_revision=row["confirmed_revision"],
            confirmed_analysis_hash=row["confirmed_analysis_hash"],
            confirmed_visual_plan_hash=row["confirmed_visual_plan_hash"],
            confirmed_semantic_plan_hash=row["confirmed_semantic_plan_hash"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def close(self) -> None:
        with self._lock:
            self._conn.close()
