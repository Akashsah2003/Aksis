from __future__ import annotations

import asyncio
from pathlib import Path

from aksis.inference.manager import InferenceManager
from aksis.inference.models import ChatRequest, ChatResponse
from aksis.inference.registry import ProviderRegistry
from aksis.inference.structured_output import StructuredOutputHandler
from aksis.providers.base import ProviderAdapter
from aksis.runtime.engine import RuntimeEngine
from aksis.runtime.executor import ToolExecutor
from aksis.runtime.planner import Planner
from aksis.runtime.validator import ActionValidator
from aksis.storage.sqlite import SQLiteStorage
from aksis.workspace.service import WorkspaceService
from aksis.sessions.service import SessionService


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


class FlakyProvider(ProviderAdapter):
    def __init__(self) -> None:
        self.calls = 0

    async def generate(self, request: ChatRequest) -> ChatResponse:
        self.calls += 1
        if self.calls == 1:
            raise TimeoutError("transient timeout")
        return ChatResponse(message='{"type":"final","message":"done"}', raw={})

    async def stream_generate(self, request: ChatRequest):  # pragma: no cover
        yield ""


class FakeExecutor(ToolExecutor):
    async def execute(self, action):
        return {"success": True, "content": f"ran:{action.tool_name}"}


def make_session(tmp_path: Path) -> tuple[SQLiteStorage, str]:
    storage = SQLiteStorage(tmp_path / ".aksis" / "aksis.db")
    ws = WorkspaceService(storage).open_workspace(str(tmp_path))
    session = SessionService(storage).create_session(ws.id, "runtime-test")
    return storage, session.id


def test_runtime_completes_on_final_action(tmp_path: Path) -> None:
    storage, session_id = make_session(tmp_path)
    registry = ProviderRegistry()
    registry.register("fake", SequencedProvider(['{"type":"final","message":"done"}']))
    inference = InferenceManager(registry, StructuredOutputHandler())
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=FakeExecutor(),
        provider_name="fake",
        model="dummy",
    )

    run = asyncio.run(engine.execute(session_id, "Finish task"))

    assert run.status.value == "COMPLETED"
    steps = storage.list_run_steps(run.id)
    assert len(steps) == 1
    assert steps[0].action is not None
    assert steps[0].action.type == "final"


def test_runtime_executes_tool_then_final(tmp_path: Path) -> None:
    storage, session_id = make_session(tmp_path)
    registry = ProviderRegistry()
    registry.register(
        "fake",
        SequencedProvider(
            [
                '{"type":"tool_call","tool":"read_file","args":{"path":"README.md"}}',
                '{"type":"final","message":"done"}',
            ]
        ),
    )
    inference = InferenceManager(registry, StructuredOutputHandler())
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=FakeExecutor(),
        provider_name="fake",
        model="dummy",
    )

    run = asyncio.run(engine.execute(session_id, "Read file and finish"))

    assert run.status.value == "COMPLETED"
    steps = storage.list_run_steps(run.id)
    assert len(steps) == 2
    assert steps[0].action is not None
    assert steps[0].action.type == "tool_call"
    assert steps[1].action is not None
    assert steps[1].action.type == "final"


def test_runtime_retries_on_inference_error(tmp_path: Path) -> None:
    storage, session_id = make_session(tmp_path)
    registry = ProviderRegistry()
    registry.register("fake", FlakyProvider())
    inference = InferenceManager(registry, StructuredOutputHandler())
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=FakeExecutor(),
        provider_name="fake",
        model="dummy",
        max_retries=2,
    )

    run = asyncio.run(engine.execute(session_id, "Finish task"))
    assert run.status.value == "COMPLETED"


def test_runtime_compacts_large_tool_observation_for_context(tmp_path: Path) -> None:
    storage, session_id = make_session(tmp_path)
    registry = ProviderRegistry()
    registry.register(
        "fake",
        SequencedProvider(
            [
                '{"type":"tool_call","tool":"read_file","args":{"path":"README.md"}}',
                '{"type":"final","message":"done"}',
            ]
        ),
    )

    class BigOutputExecutor(ToolExecutor):
        async def execute(self, action):
            return {"success": True, "content": "x" * 5000}

    inference = InferenceManager(registry, StructuredOutputHandler())
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=BigOutputExecutor(),
        provider_name="fake",
        model="dummy",
    )

    run = asyncio.run(engine.execute(session_id, "Read file and summarize"))
    assert run.status.value == "COMPLETED"
    compacted = engine._compact_observation_for_context({"content": "x" * 5000})
    assert len(compacted["content"]) < 2000
    assert "omitted" in compacted["content"]


def test_planner_normalizes_shorthand_tool_action() -> None:
    planner = Planner()
    action = planner.plan({"type": "terminal", "args": {"cmd": "echo hi"}})
    assert action.type == "tool_call"
    assert action.tool_name == "terminal"
    assert action.args == {"cmd": "echo hi"}


def test_runtime_rejects_unknown_tool_and_recovers(tmp_path: Path) -> None:
    storage, session_id = make_session(tmp_path)
    registry = ProviderRegistry()
    registry.register(
        "fake",
        SequencedProvider(
            [
                '{"type":"tool_call","tool":"tool_result","args":{"cached":false}}',
                '{"type":"final","message":"done"}',
            ]
        ),
    )
    inference = InferenceManager(registry, StructuredOutputHandler())
    engine = RuntimeEngine(
        storage=storage,
        inference=inference,
        planner=Planner(),
        validator=ActionValidator(),
        executor=FakeExecutor(),
        provider_name="fake",
        model="dummy",
        max_retries=2,
    )

    run = asyncio.run(engine.execute(session_id, "Finish task"))
    assert run.status.value == "COMPLETED"
