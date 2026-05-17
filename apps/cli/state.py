from __future__ import annotations

from pathlib import Path

from aksis.inference.manager import InferenceManager
from aksis.inference.registry import ProviderRegistry
from aksis.inference.structured_output import StructuredOutputHandler
from aksis.providers.ollama import OllamaAdapter
from aksis.runtime.engine import RuntimeEngine
from aksis.runtime.executor import RuntimeToolExecutor
from aksis.runtime.planner import Planner
from aksis.runtime.validator import ActionValidator
from aksis.sessions.service import SessionService
from aksis.storage.sqlite import SQLiteStorage
from aksis.tools.runtime import ToolRuntime
from aksis.workspace.service import WorkspaceService


def storage_for_path(root_path: str) -> SQLiteStorage:
    root = Path(root_path).resolve()
    return SQLiteStorage(root / ".aksis" / "aksis.db")


def workspace_service(root_path: str) -> WorkspaceService:
    return WorkspaceService(storage_for_path(root_path))


def session_service(root_path: str) -> SessionService:
    return SessionService(storage_for_path(root_path))


def runtime_engine(
    root_path: str,
    provider_name: str = "ollama",
    model: str = "qwen2.5-coder:7b",
    ollama_url: str = "http://localhost:11434",
    ollama_timeout_s: float = 180.0,
) -> RuntimeEngine:
    storage = storage_for_path(root_path)
    registry = ProviderRegistry()
    if provider_name == "ollama":
        registry.register("ollama", OllamaAdapter(base_url=ollama_url, timeout_s=ollama_timeout_s))
    inference = InferenceManager(registry, StructuredOutputHandler())
    tool_runtime = ToolRuntime(workspace_root=str(Path(root_path).resolve()))
    return RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=RuntimeToolExecutor(tool_runtime),
        provider_name=provider_name,
        model=model,
    )
