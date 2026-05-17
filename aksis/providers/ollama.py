from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx

from aksis.inference.models import ChatRequest, ChatResponse
from aksis.providers.base import ProviderAdapter


class OllamaAdapter(ProviderAdapter):
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        timeout_s: float = 180.0,
        num_predict: int = 384,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.num_predict = num_predict

    async def generate(self, request: ChatRequest) -> ChatResponse:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": self.num_predict,
            },
        }
        if request.response_schema is not None:
            payload["format"] = request.response_schema
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
        content = data.get("message", {}).get("content", "")
        return ChatResponse(message=content, raw=data)

    async def stream_generate(self, request: ChatRequest) -> AsyncIterator[str]:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": True,
            "options": {
                "temperature": request.temperature,
                "num_predict": self.num_predict,
            },
        }
        if request.response_schema is not None:
            payload["format"] = request.response_schema
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    yield line
