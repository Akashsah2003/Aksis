from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolSchema:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ChatMessage:
    role: str
    content: str


@dataclass
class ChatRequest:
    model: str
    messages: list[ChatMessage]
    tools: list[ToolSchema] = field(default_factory=list)
    response_schema: dict[str, Any] | None = None
    temperature: float = 0.0


@dataclass
class ChatResponse:
    message: str
    raw: dict[str, Any] = field(default_factory=dict)
