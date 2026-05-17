from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from aksis.runtime.models import PlannedAction
from aksis.tools.runtime import ToolRuntime


class ToolExecutor(ABC):
    def available_tools(self) -> list[str]:
        return []

    def get_tool_metadata(self) -> list[dict[str, Any]]:
        return []

    @abstractmethod
    async def execute(self, action: PlannedAction) -> dict[str, Any]:
        raise NotImplementedError


class NullToolExecutor(ToolExecutor):
    async def execute(self, action: PlannedAction) -> dict[str, Any]:
        return {
            "success": False,
            "error": f"Tool '{action.tool_name}' is not available yet.",
        }


class RuntimeToolExecutor(ToolExecutor):
    def __init__(self, tools: ToolRuntime) -> None:
        self.tools = tools

    def available_tools(self) -> list[str]:
        return self.tools.available_tools()

    def get_tool_metadata(self) -> list[dict[str, Any]]:
        return self.tools.get_tool_metadata()

    async def execute(self, action: PlannedAction) -> dict[str, Any]:
        if action.tool_name is None:
            return {"success": False, "error": "Tool name missing."}
        return await self.tools.execute(action.tool_name, action.args or {})
