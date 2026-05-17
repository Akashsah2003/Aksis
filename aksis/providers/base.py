from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from aksis.inference.models import ChatRequest, ChatResponse


class ProviderAdapter(ABC):
    @abstractmethod
    async def generate(self, request: ChatRequest) -> ChatResponse:
        raise NotImplementedError

    @abstractmethod
    async def stream_generate(self, request: ChatRequest) -> AsyncIterator[str]:
        raise NotImplementedError
