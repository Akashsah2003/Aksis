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
        tool_metadata: list[dict[str, Any]] | None = None,
        context: str = "",
    ) -> PromptBundle:
        # Build dynamic tool catalog
        if tool_metadata:
            catalog_lines = ["### TOOL CATALOG", "You have access to the following tools:"]
            for i, tool in enumerate(tool_metadata, 1):
                params = ", ".join([f"{k}: {v}" for k, v in tool["parameters"].items()])
                catalog_lines.append(f"{i}. {tool['name']}({params})")
                catalog_lines.append(f"   - Description: {tool['description']}")
            catalog_lines.append("\nCRITICAL: If the directory is empty, do NOT use read_file or symbol_lookup. Use write_file to start implementation.")
            tool_prompt = "\n".join(catalog_lines)
        else:
            # Fallback to simple list if no metadata
            tool_list = ", ".join(sorted(available_tools)) if available_tools else "(none)"
            tool_prompt = f"Tools available:\n{tool_list}\nUse exact tool names."

        system_prompt = (
            "You are Aksis, a Senior Software Engineer and expert system planner.\n"
            "Your goal is to fulfill the user objective using a deterministic, step-by-step process.\n\n"
            "Return JSON only. No markdown. No prose outside JSON.\n\n"
            "CRITICAL OPERATIONAL RULES:\n"
            "1. Every response must update your session plan and show your reasoning.\n"
            "2. For repository/file/code tasks, you MUST call tools first before providing a final answer.\n"
            "3. Never claim to have read or executed anything unless the tool results confirm it.\n"
            "4. If a tool fails, analyze the error and try a different approach or fix the arguments.\n\n"
            "STRUCTURED OUTPUT SCHEMA:\n"
            "{\n"
            '  "reasoning": "Explain your plan and why you are taking the next step",\n'
            '  "current_step": "Short label for current task",\n'
            '  "pending_steps": ["remaining step 1", "remaining step 2", ...],\n'
            '  "type": "tool_call" | "final",\n'
            '  "tool": "tool_name", // if type is tool_call\n'
            '  "args": {...}, // if type is tool_call\n'
            '  "message": "..." // if type is final\n'
            "}"
        )
        task_prompt = f"Objective:\n{objective}"
        context_prompt = f"Context:\n{context or '(none)'}"
        repair_prompt = (
            "If the previous action was invalid (bad JSON, missing args, unknown tool), "
            "emit a corrected JSON action immediately using the schema above."
        )
        return PromptBundle(
            system_prompt=system_prompt,
            task_prompt=task_prompt,
            context_prompt=context_prompt,
            tool_prompt=tool_prompt,
            repair_prompt=repair_prompt,
        )

    def build_summarization_prompt(self, history_text: str) -> str:
        return (
            "You are a context compaction assistant. Summarize the following coding agent interaction history.\n"
            "GOALS:\n"
            "1. Extract core DECISIONS made and why.\n"
            "2. Extract critical FAILURES or ERRORS encountered.\n"
            "3. List pending CONSTRAINTS or TODOs.\n"
            "4. Summarize key information discovered (e.g., file locations, symbol definitions).\n"
            "DISCARD: Verbose logs, repetitive tool attempts, and conversational filler.\n"
            "BE CONCISE. Use bullet points.\n\n"
            f"--- HISTORY TO SUMMARIZE ---\n{history_text}\n--- END HISTORY ---"
        )

    def build_memory_extraction_prompt(self, history_text: str) -> str:
        return (
            "You are a long-term memory extraction assistant. Analyze the following agent interaction and extract high-signal facts.\n"
            "GOALS:\n"
            "1. Identify project-specific architecture facts (e.g., 'Auth uses JWT in /src/auth').\n"
            "2. Identify permanent coding conventions discovered (e.g., 'Project uses 4-space indentation').\n"
            "3. Identify critical library/dependency knowledge (e.g., 'Tool X requires API key in environment').\n"
            "4. Identify resolved issues and their fixes.\n"
            "RULES:\n"
            "- Only extract facts that are likely to be useful in FUTURE sessions.\n"
            "- Do NOT extract session-specific progress or transient state.\n"
            "- Be extremely concise. Use single-sentence bullet points.\n"
            "- If no high-value facts are found, return nothing.\n\n"
            f"--- HISTORY TO ANALYZE ---\n{history_text}\n--- END HISTORY ---"
        )
