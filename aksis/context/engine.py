from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

from aksis.inference.models import ChatMessage, ChatRequest
from aksis.prompts.runtime import RuntimePromptFactory

if TYPE_CHECKING:
    from aksis.inference.manager import InferenceManager
    from aksis.memory.models import Memory
    from aksis.sessions.working_memory import SessionState, SessionSummary

logger = logging.getLogger(__name__)


class ContextEngine:
    """Manages context window for local models by budgeting and summarizing history."""

    def __init__(
        self,
        inference: InferenceManager,
        model: str,
        provider_name: str,
        max_tokens: int = 4000,
        keep_recent: int = 4,
        prompt_factory: RuntimePromptFactory | None = None,
        workspace_root: str | None = None,
    ) -> None:
        self.inference = inference
        self.model = model
        self.provider_name = provider_name
        self.max_tokens = max_tokens
        self.keep_recent = keep_recent
        self.prompt_factory = prompt_factory or RuntimePromptFactory()
        self.workspace_root = Path(workspace_root) if workspace_root else None

    def estimate_tokens(self, messages: list[ChatMessage]) -> int:
        """Simple character-based token estimation (1 token ~= 4 chars)."""
        total_chars = sum(len(m.content) for m in messages)
        return total_chars // 4

    async def compact(
        self,
        messages: list[ChatMessage],
        memories: list[Memory] | None = None,
        state: SessionState | None = None,
        summary: SessionSummary | None = None,
    ) -> list[ChatMessage]:
        """Reduces message list if it exceeds the token budget and injects memories/state."""
        
        # Inject Workspace Overview if root is known
        if self.workspace_root:
            overview = self._get_workspace_overview()
            overview_msg = ChatMessage(
                role="system",
                content=f"### WORKSPACE OVERVIEW\nRoot: {self.workspace_root}\nFiles:\n{overview}"
            )
            # Insert after system prompt
            messages.insert(1, overview_msg)
        
        # Inject memories if provided
        if memories:
            memory_text = "\n".join([f"• {m.content}" for m in memories])
            memory_message = ChatMessage(
                role="system",
                content=(
                    "### LONG-TERM MEMORY (WORKSPACE/SESSION)\n"
                    "The following facts have been preserved from earlier interactions:\n\n"
                    f"{memory_text}"
                ),
            )
            # Insert after the first message (usually system prompt)
            messages = [messages[0], memory_message, *messages[1:]]

        # Inject Session Summary and State if provided
        if summary and summary.summary_text:
            summary_msg = ChatMessage(
                role="system",
                content=(
                    "### SESSION NARRATIVE SUMMARY\n"
                    f"{summary.summary_text}\n\n"
                    "Key Decisions:\n" + "\n".join([f"• {d}" for d in summary.key_decisions])
                ),
            )
            # Insert after the first few messages
            messages.insert(1, summary_msg)

        if state:
            state_text = (
                "### CURRENT SESSION STATE\n"
                f"Goal: {state.goal}\n"
                f"Status: {state.status}\n"
                f"Completed Steps: {', '.join(state.completed_steps) or 'None'}\n"
                f"Pending Steps: {', '.join(state.pending_steps) or 'None'}\n"
                f"Current Step: {state.current_step or 'None'}\n"
                f"Last Action: {state.last_action or 'None'} -> {state.last_result or 'None'}\n"
            )
            if state.failures:
                state_text += "Failures: " + "; ".join(state.failures) + "\n"
            
            state_msg = ChatMessage(role="system", content=state_text)
            messages.insert(1, state_msg)

        if self.estimate_tokens(messages) <= self.max_tokens:
            return messages

        logger.info("Context limit reached (%d tokens). Compacting history...", self.estimate_tokens(messages))

        # We must preserve the initial system/task/tool setup prompts.
        # In aksis.runtime.engine, these are the first 4 messages.
        fixed_count = 4
        if len(messages) <= fixed_count + self.keep_recent:
            # If we can't summarize without losing too much recent context, we just return
            # (or we could be more aggressive, but this is safer for now).
            return messages

        fixed_messages = messages[:fixed_count]
        recent_messages = messages[-self.keep_recent :]
        to_summarize = messages[fixed_count : -self.keep_recent]

        if not to_summarize:
            return messages

        summary_text = await self._summarize_messages(to_summarize)
        
        summary_message = ChatMessage(
            role="system",
            content=(
                "### PREVIOUS INTERACTION SUMMARY (COMPACTED)\n"
                "The following is a summary of earlier steps to save context space. "
                "Use this for continuity, but focus on the new messages below.\n\n"
                f"{summary_text}"
            ),
        )

        compacted = [*fixed_messages, summary_message, *recent_messages]
        logger.info("Compaction complete. New size: %d tokens", self.estimate_tokens(compacted))
        return compacted

    async def _summarize_messages(self, messages: list[ChatMessage]) -> str:
        """Uses the LLM to summarize a block of messages."""
        history_text = "\n".join([f"{m.role.upper()}: {m.content}" for m in messages])
        summary_prompt = self.prompt_factory.build_summarization_prompt(history_text)

        request = ChatRequest(
            model=self.model,
            messages=[ChatMessage(role="user", content=summary_prompt)],
            temperature=0.0,
        )

        try:
            result = await self.inference.generate(self.provider_name, request)
            return result.response.message
        except Exception as exc:
            logger.error("Failed to summarize context: %s", exc)
            return "[Error: Failed to summarize history, some context may be lost]"

    def _get_workspace_overview(self) -> str:
        """Returns a simplified tree-like string of the workspace files."""
        if not self.workspace_root or not self.workspace_root.exists():
            return "(Empty or inaccessible)"
        
        files = []
        try:
            for root, _, filenames in os.walk(self.workspace_root):
                # Ignore hidden dirs and specific large ones
                rel_root = os.path.relpath(root, self.workspace_root)
                parts = rel_root.split(os.sep)
                if any(p.startswith(".") or p == "__pycache__" or p == "node_modules" for p in parts):
                    continue

                level = 0 if rel_root == "." else rel_root.count(os.sep) + 1
                indent = "  " * level
                if rel_root != ".":
                    files.append(f"{indent}{os.path.basename(root)}/")
                
                sub_indent = "  " * (level + 1)
                for f in filenames:
                    if not f.startswith("."):
                        files.append(f"{sub_indent}{f}")
                
                if len(files) > 40:
                    files.append(f"{sub_indent}... (truncated)")
                    break
        except Exception:
            return "(Error reading directory)"
            
        return "\n".join(files) or "(Empty directory)"
