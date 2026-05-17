from __future__ import annotations

from dataclasses import dataclass


PROMPT_VERSION = "runtime-v1"


@dataclass(frozen=True)
class PromptBundle:
    system_prompt: str
    task_prompt: str
    context_prompt: str
    tool_prompt: str
    repair_prompt: str
    version: str = PROMPT_VERSION


class RuntimePromptFactory:
    def build(
        self,
        objective: str,
        available_tools: list[str],
        context: str = "",
    ) -> PromptBundle:
        tool_list = ", ".join(sorted(available_tools)) if available_tools else "(none)"
        system_prompt = (
            "You are Aksis deterministic runtime planner.\n"
            "Return JSON only. No markdown. No prose outside JSON.\n"
            'Allowed outputs:\n{"type":"tool_call","tool":"<name>","args":{...}}\n'
            '{"type":"final","message":"..."}\n'
            "For repository/file/code tasks, you MUST call tools first before final.\n"
            "Never claim to have read/executed anything unless tool results confirm it."
        )
        task_prompt = f"Objective:\n{objective}"
        context_prompt = f"Context:\n{context or '(none)'}"
        tool_prompt = (
            "Tools available:\n"
            f"{tool_list}\n"
            "Use exact tool names. If info is missing and tool exists, call tool first."
        )
        repair_prompt = (
            "If previous action was invalid, emit a corrected JSON action immediately."
        )
        return PromptBundle(
            system_prompt=system_prompt,
            task_prompt=task_prompt,
            context_prompt=context_prompt,
            tool_prompt=tool_prompt,
            repair_prompt=repair_prompt,
        )
