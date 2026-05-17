from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from aksis.inference.models import ChatMessage, ChatRequest
from aksis.sessions.working_memory import SessionState, SessionSummary
from aksis.shared.types import utc_now

if TYPE_CHECKING:
    from aksis.inference.manager import InferenceManager
    from aksis.prompts.runtime import RuntimePromptFactory
    from aksis.storage.sqlite import SQLiteStorage

logger = logging.getLogger(__name__)


class WorkingMemoryManager:
    """Manages the structured session state and narrative summary (WMS)."""

    def __init__(
        self,
        storage: SQLiteStorage,
        inference: InferenceManager,
        model: str,
        provider_name: str,
        prompt_factory: RuntimePromptFactory,
    ) -> None:
        self.storage = storage
        self.inference = inference
        self.model = model
        self.provider_name = provider_name
        self.prompt_factory = prompt_factory

    def get_or_create_state(self, session_id: str, goal: str = "") -> SessionState:
        state = self.storage.get_session_state(session_id)
        if state is None:
            state = SessionState(session_id=session_id, goal=goal)
            self.storage.save_session_state(state)
        elif goal and state.goal != goal:
            state.goal = goal
            self.storage.save_session_state(state)
        return state

    def get_summary(self, session_id: str) -> SessionSummary:
        summary = self.storage.get_session_summary(session_id)
        if summary is None:
            summary = SessionSummary(session_id=session_id)
            self.storage.save_session_summary(summary)
        return summary

    async def update_state_after_step(
        self,
        session_id: str,
        action_type: str,
        tool_name: str | None,
        args: dict[str, Any] | None,
        observation: dict[str, Any] | None,
        reasoning: str = "",
        current_step: str = "",
        pending_steps: list[str] | None = None,
    ) -> SessionState:
        state = self.get_or_create_state(session_id)
        
        # Sync planning fields if provided by the model
        if current_step:
            if state.current_step and state.current_step != current_step:
                state.completed_steps.append(state.current_step)
            state.current_step = current_step
        
        if pending_steps is not None:
            state.pending_steps = pending_steps

        if action_type == "tool_call":
            state.last_action = tool_name or "unknown"
            if observation:
                if observation.get("success"):
                    state.last_result = "Success"
                else:
                    state.last_result = f"Error: {observation.get('error')}"
                    state.failures.append(state.last_result)
        
        elif action_type == "final":
            state.status = "completed"
            if not state.current_step:
                state.current_step = "Finished"
            
        state.updated_at = utc_now()
        self.storage.save_session_state(state)
        return state

    async def refresh_summary(self, session_id: str, messages: list[ChatMessage]) -> SessionSummary:
        """Periodically condenses chat history into a SessionSummary."""
        state = self.get_or_create_state(session_id)
        summary = self.get_summary(session_id)
        
        history_text = "\n".join([f"{m.role.upper()}: {m.content}" for m in messages])
        
        # Use a specialized prompt for WMS summary
        prompt = (
            "You are a working memory assistant. Condense the following session history into a structured narrative.\n"
            "CONTEXT:\n"
            f"Goal: {state.goal}\n"
            f"Completed Steps: {', '.join(state.completed_steps)}\n\n"
            "--- RECENT HISTORY ---\n"
            f"{history_text}\n"
            "--- END HISTORY ---\n\n"
            "OUTPUT FORMAT:\n"
            "Summary: <1-2 paragraphs describing current progress>\n"
            "Decisions: <Bullet points of key architectural or logic decisions>\n"
        )

        request = ChatRequest(
            model=self.model,
            messages=[ChatMessage(role="user", content=prompt)],
            temperature=0.0,
        )

        try:
            result = await self.inference.generate(self.provider_name, request)
            text = result.response.message
            
            # Simple parsing
            summary_part = ""
            decisions = []
            if "Summary:" in text:
                parts = text.split("Decisions:")
                summary_part = parts[0].replace("Summary:", "").strip()
                if len(parts) > 1:
                    decisions = [d.lstrip("-*• ").strip() for d in parts[1].splitlines() if d.strip()]
            
            summary.summary_text = summary_part or text
            summary.key_decisions = decisions or summary.key_decisions
            summary.updated_at = utc_now()
            self.storage.save_session_summary(summary)
            
        except Exception as exc:
            logger.error("Failed to refresh session summary: %s", exc)
            
        return summary
