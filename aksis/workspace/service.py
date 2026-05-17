from __future__ import annotations

from pathlib import Path

from aksis.storage.sqlite import SQLiteStorage
from aksis.workspace.models import Workspace


class WorkspaceService:
    def __init__(self, storage: SQLiteStorage) -> None:
        self.storage = storage

    def open_workspace(self, root_path: str, name: str | None = None) -> Workspace:
        canonical = str(Path(root_path).resolve())
        existing = self.storage.get_workspace_by_root(canonical)
        if existing is not None:
            return existing
        workspace_name = name or Path(canonical).name
        workspace = Workspace(name=workspace_name, root_path=canonical)
        return self.storage.create_workspace(workspace)
