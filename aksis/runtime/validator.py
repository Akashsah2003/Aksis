from __future__ import annotations

from aksis.runtime.models import PlannedAction


class ActionValidator:
    def validate(self, action: PlannedAction) -> None:
        if action.type == "tool_call":
            if not action.tool_name:
                raise ValueError("Tool call requires 'tool' name.")
            if action.args is not None and not isinstance(action.args, dict):
                raise ValueError("Tool call args must be an object.")
            return
        if action.type == "final":
            if action.final_response is None:
                raise ValueError("Final action requires message.")
            return
        raise ValueError(f"Unsupported action type: {action.type}")
