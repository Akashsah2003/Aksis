from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from aksis.inference.models import ChatMessage, ChatRequest
from aksis.memory.models import Memory, MemoryType
from aksis.prompts.runtime import RuntimePromptFactory

if TYPE_CHECKING:
    from aksis.inference.manager import InferenceManager
    from aksis.runtime.models import AgentRun, RunStep
    from aksis.storage.sqlite import SQLiteStorage

logger = logging.getLogger(__name__)


class MemoryManager:
    """Extracts and retrieves high-signal facts from agent interactions."""

    def __init__(
        self,
        storage: SQLiteStorage,
        inference: InferenceManager,
        model: str,
        provider_name: str,
        prompt_factory: RuntimePromptFactory | None = None,
    ) -> None:
        self.storage = storage
        self.inference = inference
        self.model = model
        self.provider_name = provider_name
        self.prompt_factory = prompt_factory or RuntimePromptFactory()

    async def extract_and_store(self, run: AgentRun, steps: list[RunStep]) -> list[Memory]:
        """Analyzes a run and its steps to extract long-term memories."""
        if not steps:
            return []

        history_text = self._format_run_history(run, steps)
        extraction_prompt = self.prompt_factory.build_memory_extraction_prompt(history_text)

        request = ChatRequest(
            model=self.model,
            messages=[ChatMessage(role="user", content=extraction_prompt)],
            temperature=0.0,
        )

        try:
            result = await self.inference.generate(self.provider_name, request)
            facts = self._parse_facts(result.response.message)
            
            memories: list[Memory] = []
            for fact in facts:
                memory = Memory(
                    workspace_id=self._get_workspace_id_for_session(run.session_id),
                    session_id=run.session_id,
                    memory_type=MemoryType.SESSION,
                    content=fact,
                )
                self.storage.create_memory(memory)
                memories.append(memory)
                logger.info("Extracted memory: %s", fact)
            
            return memories
        except Exception as exc:
            logger.error("Failed to extract memories: %s", exc)
            return []

    def retrieve(self, workspace_id: str, session_id: str | None = None) -> list[Memory]:
        """Retrieves memories relevant to the current context."""
        rows = self.storage.list_memories(workspace_id, session_id)
        return [
            Memory(
                id=row["id"],
                workspace_id=row["workspace_id"],
                session_id=row["session_id"],
                memory_type=MemoryType(row["memory_type"]),
                content=row["content"],
                created_at=row["created_at"] if isinstance(row["created_at"], datetime) else datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]

    def _format_run_history(self, run: AgentRun, steps: list[RunStep]) -> str:
        lines = [f"Objective: {run.objective}", f"Status: {run.status.value}", "Steps:"]
        for i, step in enumerate(steps, 1):
            lines.append(f"{i}. Reasoning: {step.reasoning}")
            if step.action and step.action.tool_name:
                lines.append(f"   Action: call {step.action.tool_name}({step.action.args})")
            if step.observation:
                obs_summary = str(step.observation).replace("\n", " ")[:200]
                lines.append(f"   Observation: {obs_summary}...")
        return "\n".join(lines)

    def _parse_facts(self, text: str) -> list[str]:
        """Parses bullet points or numbered lists into individual facts."""
        facts: list[str] = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            # Remove bullets like -, *, 1.
            cleaned = line.lstrip("-*•0123456789. ").strip()
            if cleaned:
                facts.append(cleaned)
        return facts

    def _get_workspace_id_for_session(self, session_id: str) -> str:
        # In a real system, we'd look this up properly. For now, we assume it's linked correctly in storage.
        # SQLiteStorage.list_sessions uses workspace_id, so we could query it.
        with self.storage.connect() as conn:
            row = conn.execute("SELECT workspace_id FROM sessions WHERE id = ?", (session_id,)).fetchone()
            return row["workspace_id"] if row else "unknown"
