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


def test_file_objective_requires_tool_before_final(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("hello readme", encoding="utf-8")
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    ws = WorkspaceService(storage).open_workspace(str(tmp_path))
    session = SessionService(storage).create_session(ws.id, "guard-test")

    registry = ProviderRegistry()
    registry.register(
        "fake",
        SequencedProvider(
            [
                '{"type":"final","message":"summary without reading"}',
                '{"type":"tool_call","tool":"read_file","args":{"path":"README.md"}}',
                '{"type":"final","message":"proper summary"}',
            ]
        ),
    )

    engine = RuntimeEngine(
        storage=storage,
        inference=InferenceManager(registry, StructuredOutputHandler()),
        planner=Planner(),
        validator=ActionValidator(),
        executor=RuntimeToolExecutor(ToolRuntime(workspace_root=str(tmp_path))),
        provider_name="fake",
        model="dummy",
        max_steps=5,
    )

    run = asyncio.run(engine.execute(session.id, "Read README.md and return a final summary"))
    assert run.status.value == "COMPLETED"
    steps = storage.list_run_steps(run.id)
    assert len(steps) == 2
    assert steps[0].action is not None and steps[0].action.type == "tool_call"
    assert steps[1].action is not None and steps[1].action.type == "final"
