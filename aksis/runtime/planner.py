from __future__ import annotations

from typing import Any

from aksis.runtime.models import PlannedAction


class Planner:
    def plan(self, payload: dict[str, Any]) -> PlannedAction:
        action_type = payload.get("type")
        reasoning = payload.get("reasoning", "")
        current_step = payload.get("current_step", "")
        pending_steps = payload.get("pending_steps", [])

        if action_type == "tool_call":
            return PlannedAction(
                type="tool_call",
                tool_name=payload.get("tool"),
                args=payload.get("args") or {},
                reasoning=reasoning,
                current_step=current_step,
                pending_steps=pending_steps,
            )
        if action_type == "final":
            return PlannedAction(
                type="final",
                final_response=payload.get("message", ""),
                reasoning=reasoning,
                current_step=current_step,
                pending_steps=pending_steps,
            )
        # Some local models emit shorthand tool actions like:
        # {"type":"terminal","args":{...}} instead of tool_call.
        # Normalize these into canonical tool_call actions.
        if isinstance(action_type, str) and action_type and action_type not in {"tool_call", "final"}:
            return PlannedAction(
                type="tool_call",
                tool_name=action_type,
                args=payload.get("args") or {},
                reasoning=reasoning,
                current_step=current_step,
                pending_steps=pending_steps,
            )
        raise ValueError(f"Unsupported action type: {action_type}")
