from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
from typing import Iterator

from aksis.runtime.models import AgentRun, RunStatus, RunStep, StepStatus
from aksis.sessions.models import Session, SessionStatus
from aksis.workspace.models import Workspace


def _to_iso(value: datetime) -> str:
    return value.isoformat()


def _from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value)


class SQLiteStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS workspaces (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    root_path TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    workspace_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    compact_summary TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
                );

                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions(id)
                );

                CREATE TABLE IF NOT EXISTS run_steps (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL,
                    reasoning TEXT NOT NULL,
                    action_json TEXT,
                    observation_json TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (run_id) REFERENCES runs(id)
                );
                """
            )
            self._migrate_schema(conn)

    def _migrate_schema(self, conn: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(run_steps)").fetchall()
        }
        if "created_at" not in columns:
            conn.execute(
                "ALTER TABLE run_steps ADD COLUMN created_at TEXT NOT NULL DEFAULT '1970-01-01T00:00:00+00:00'"
            )
        if "duration_ms" not in columns:
            conn.execute("ALTER TABLE run_steps ADD COLUMN duration_ms INTEGER NOT NULL DEFAULT 0")

    def create_workspace(self, workspace: Workspace) -> Workspace:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO workspaces (id, name, root_path, created_at, updated_at)
                VALUES (:id, :name, :root_path, :created_at, :updated_at)
                """,
                {
                    **asdict(workspace),
                    "created_at": _to_iso(workspace.created_at),
                    "updated_at": _to_iso(workspace.updated_at),
                },
            )
        return workspace

    def get_workspace_by_root(self, root_path: str) -> Workspace | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM workspaces WHERE root_path = ?",
                (root_path,),
            ).fetchone()
        if row is None:
            return None
        return Workspace(
            id=row["id"],
            name=row["name"],
            root_path=row["root_path"],
            created_at=_from_iso(row["created_at"]),
            updated_at=_from_iso(row["updated_at"]),
        )

    def create_session(self, session: Session) -> Session:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (id, workspace_id, title, status, compact_summary, created_at, updated_at)
                VALUES (:id, :workspace_id, :title, :status, :compact_summary, :created_at, :updated_at)
                """,
                {
                    "id": session.id,
                    "workspace_id": session.workspace_id,
                    "title": session.title,
                    "status": session.status.value,
                    "compact_summary": session.compact_summary,
                    "created_at": _to_iso(session.created_at),
                    "updated_at": _to_iso(session.updated_at),
                },
            )
        return session

    def list_sessions(self, workspace_id: str, limit: int = 50, offset: int = 0) -> list[Session]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM sessions
                WHERE workspace_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (workspace_id, limit, offset),
            ).fetchall()
        return [
            Session(
                id=row["id"],
                workspace_id=row["workspace_id"],
                title=row["title"],
                status=SessionStatus(row["status"]),
                compact_summary=row["compact_summary"],
                created_at=_from_iso(row["created_at"]),
                updated_at=_from_iso(row["updated_at"]),
            )
            for row in rows
        ]

    def create_run(self, run: AgentRun) -> AgentRun:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (id, session_id, objective, status, started_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run.id,
                    run.session_id,
                    run.objective,
                    run.status.value,
                    _to_iso(run.started_at),
                    _to_iso(run.completed_at) if run.completed_at else None,
                ),
            )
        return run

    def update_run_status(self, run_id: str, status: RunStatus, completed_at: datetime | None = None) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE runs
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                (
                    status.value,
                    _to_iso(completed_at) if completed_at else None,
                    run_id,
                ),
            )

    def create_run_step(self, step: RunStep) -> RunStep:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO run_steps (id, run_id, reasoning, action_json, observation_json, status, created_at, duration_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    step.id,
                    step.run_id,
                    step.reasoning,
                    json.dumps(
                        {
                            "type": step.action.type,
                            "tool_name": step.action.tool_name,
                            "args": step.action.args,
                            "final_response": step.action.final_response,
                        }
                    )
                    if step.action
                    else None,
                    json.dumps(step.observation) if step.observation is not None else None,
                    step.status.value,
                    _to_iso(step.created_at),
                    step.duration_ms,
                ),
            )
        return step

    def list_run_steps(self, run_id: str) -> list[RunStep]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM run_steps
                WHERE run_id = ?
                ORDER BY rowid ASC
                """,
                (run_id,),
            ).fetchall()
        steps: list[RunStep] = []
        for row in rows:
            action = json.loads(row["action_json"]) if row["action_json"] else None
            step = RunStep(
                id=row["id"],
                run_id=row["run_id"],
                reasoning=row["reasoning"],
                action=None,
                observation=json.loads(row["observation_json"]) if row["observation_json"] else None,
                status=StepStatus(row["status"]),
                created_at=_from_iso(row["created_at"]),
                duration_ms=row["duration_ms"] if row["duration_ms"] is not None else 0,
            )
            if action is not None:
                from aksis.runtime.models import PlannedAction

                step.action = PlannedAction(
                    type=action.get("type"),
                    tool_name=action.get("tool_name"),
                    args=action.get("args"),
                    final_response=action.get("final_response"),
                )
            steps.append(step)
        return steps
