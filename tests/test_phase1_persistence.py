from __future__ import annotations

from pathlib import Path

from aksis.runtime.models import AgentRun, RunStep, StepStatus
from aksis.sessions.service import SessionService
from aksis.storage.sqlite import SQLiteStorage
from aksis.workspace.service import WorkspaceService


def test_workspace_open_is_idempotent(tmp_path: Path) -> None:
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    service = WorkspaceService(storage)

    ws1 = service.open_workspace(str(tmp_path))
    ws2 = service.open_workspace(str(tmp_path))

    assert ws1.id == ws2.id
    assert ws1.root_path == ws2.root_path


def test_create_and_list_sessions(tmp_path: Path) -> None:
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    workspace = WorkspaceService(storage).open_workspace(str(tmp_path))
    sessions = SessionService(storage)

    created = sessions.create_session(workspace.id, "Fix failing tests")
    listed = sessions.list_sessions(workspace.id)

    assert len(listed) == 1
    assert listed[0].id == created.id
    assert listed[0].title == "Fix failing tests"


def test_run_step_persists_timing_fields(tmp_path: Path) -> None:
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    workspace = WorkspaceService(storage).open_workspace(str(tmp_path))
    session = SessionService(storage).create_session(workspace.id, "timing")
    run = storage.create_run(AgentRun(session_id=session.id, objective="obj"))
    step = storage.create_run_step(
        RunStep(
            run_id=run.id,
            reasoning="timed step",
            action=None,
            observation={"ok": True},
            status=StepStatus.COMPLETED,
            duration_ms=123,
        )
    )
    loaded = storage.list_run_steps(run.id)
    assert len(loaded) == 1
    assert loaded[0].duration_ms == 123
    assert loaded[0].created_at is not None
