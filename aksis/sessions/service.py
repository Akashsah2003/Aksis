from __future__ import annotations

from aksis.sessions.models import Session
from aksis.storage.sqlite import SQLiteStorage


class SessionService:
    def __init__(self, storage: SQLiteStorage) -> None:
        self.storage = storage

    def create_session(self, workspace_id: str, title: str) -> Session:
        session = Session(workspace_id=workspace_id, title=title)
        return self.storage.create_session(session)

    def list_sessions(self, workspace_id: str, limit: int = 50, offset: int = 0) -> list[Session]:
        return self.storage.list_sessions(workspace_id=workspace_id, limit=limit, offset=offset)
