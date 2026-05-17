from __future__ import annotations

import asyncio

from aksis.inference.manager import InferenceManager
from aksis.inference.models import ChatMessage, ChatRequest, ChatResponse
from aksis.inference.registry import ProviderRegistry
from aksis.inference.structured_output import StructuredOutputHandler
from aksis.providers.base import ProviderAdapter


class FakeProvider(ProviderAdapter):
    def __init__(self, text: str) -> None:
        self.text = text

    async def generate(self, request: ChatRequest) -> ChatResponse:
        return ChatResponse(message=self.text, raw={"ok": True})

    async def stream_generate(self, request: ChatRequest):  # pragma: no cover
        yield self.text


def test_inference_manager_structured_output_validates() -> None:
    registry = ProviderRegistry()
    registry.register("fake", FakeProvider('{"type":"final","message":"done"}'))
    manager = InferenceManager(registry, StructuredOutputHandler())
    request = ChatRequest(
        model="dummy",
        messages=[ChatMessage(role="user", content="hello")],
        response_schema={
            "type": "object",
            "required": ["type", "message"],
            "properties": {
                "type": {"type": "string"},
                "message": {"type": "string"},
            },
        },
    )

    result = asyncio.run(manager.generate("fake", request))

    assert result.structured is not None
    assert result.structured["type"] == "final"
    assert result.structured["message"] == "done"


def test_structured_output_repairs_wrapped_json() -> None:
    registry = ProviderRegistry()
    registry.register("fake", FakeProvider('noise {"type":"tool_call","tool":"read_file"} trailer'))
    manager = InferenceManager(registry, StructuredOutputHandler())
    request = ChatRequest(
        model="dummy",
        messages=[ChatMessage(role="user", content="hello")],
        response_schema={
            "type": "object",
            "required": ["type", "tool"],
            "properties": {
                "type": {"type": "string"},
                "tool": {"type": "string"},
            },
        },
    )

    result = asyncio.run(manager.generate("fake", request))

    assert result.structured is not None
    assert result.structured["type"] == "tool_call"
    assert result.structured["tool"] == "read_file"
