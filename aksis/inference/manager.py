from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aksis.inference.models import ChatRequest, ChatResponse
from aksis.inference.registry import ProviderRegistry
from aksis.inference.structured_output import StructuredOutputHandler


@dataclass
class InferenceResult:
    response: ChatResponse
    structured: dict[str, Any] | None = None


class InferenceManager:
    def __init__(self, registry: ProviderRegistry, structured_output: StructuredOutputHandler) -> None:
        self.registry = registry
        self.structured_output = structured_output

    async def generate(self, provider_name: str, request: ChatRequest) -> InferenceResult:
        provider = self.registry.get(provider_name)
        response = await provider.generate(request)
        if request.response_schema is None:
            return InferenceResult(response=response)
        structured = self.structured_output.parse_and_validate(response.message, request.response_schema)
        return InferenceResult(response=response, structured=structured)
