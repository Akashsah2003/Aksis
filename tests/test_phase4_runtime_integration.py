from __future__ import annotations

import asyncio
from pathlib import Path

from aksis.inference.manager import InferenceManager
from aksis.inference.models import ChatRequest, ChatResponse
from aksis.inference.registry import ProviderRegistry
from aksis.inference.structured_output import StructuredOutputHandler
from aksis.providers.base import ProviderAdapter
from aksis.runtime.engine import RuntimeEngine
from aksis.runtime.executor import RuntimeToolExecutor
from aksis.runtime.planner import Planner
from aksis.runtime.validator import ActionValidator
from aksis.sessions.service import SessionService
from aksis.storage.sqlite import SQLiteStorage
from aksis.tools.runtime import ToolRuntime
from aksis.workspace.service import WorkspaceService


class SequencedProvider(ProviderAdapter):
    def __init__(self, payloads: list[str]) -> None:
        self.payloads = payloads
        self.idx = 0

    async def generate(self, request: ChatRequest) -> ChatResponse:
        payload = self.payloads[self.idx]
        self.idx += 1
        return ChatResponse(message=payload, raw={})

    async def stream_generate(self, request: ChatRequest):  # pragma: no cover
        yield ""


def test_runtime_executes_native_tool(tmp_path: Path) -> None:
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    ws = WorkspaceService(storage).open_workspace(str(tmp_path))
    session = SessionService(storage).create_session(ws.id, "phase4")

    registry = ProviderRegistry()
    registry.register(
        "fake",
        SequencedProvider(
            [
                '{"type":"tool_call","tool":"write_file","args":{"path":"out.txt","content":"hello"}}',
                '{"type":"final","message":"done"}',
            ]
        ),
    )
    inference = InferenceManager(registry, StructuredOutputHandler())
    executor = RuntimeToolExecutor(ToolRuntime(workspace_root=str(tmp_path)))
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=executor,
        provider_name="fake",
        model="dummy",
    )

    run = asyncio.run(engine.execute(session.id, "Write output and finish"))
    assert run.status.value == "COMPLETED"
    assert (tmp_path / "out.txt").read_text(encoding="utf-8") == "hello"
