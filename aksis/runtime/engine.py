from __future__ import annotations

import json
import re
import time
import traceback

from aksis.context.engine import ContextEngine
from aksis.inference.manager import InferenceManager
from aksis.inference.models import ChatMessage, ChatRequest
from aksis.memory.engine import MemoryManager
from aksis.prompts.runtime import RuntimePromptFactory
from aksis.runtime.executor import ToolExecutor
from aksis.runtime.models import AgentRun, PlannedAction, RunStatus, RunStep, StepStatus
from aksis.runtime.planner import Planner
from aksis.runtime.validator import ActionValidator
from aksis.sessions.working_memory_manager import WorkingMemoryManager
from aksis.shared.types import utc_now
from aksis.storage.sqlite import SQLiteStorage


from typing import Any, Callable

# Simple event type for UI feedback
RuntimeEvent = dict[str, Any]
RuntimeCallback = Callable[[RuntimeEvent], None]


class RuntimeEngine:
    def __init__(
        self,
        storage: SQLiteStorage,
        inference: InferenceManager,
        planner: Planner,
        validator: ActionValidator,
        executor: ToolExecutor,
        provider_name: str,
        model: str,
        max_steps: int = 8,
        max_retries: int = 2,
        prompt_factory: RuntimePromptFactory | None = None,
        context_engine: ContextEngine | None = None,
        memory_manager: MemoryManager | None = None,
        working_memory_manager: WorkingMemoryManager | None = None,
    ) -> None:
        self.storage = storage
        self.inference = inference
        self.planner = planner
        self.validator = validator
        self.executor = executor
        self.provider_name = provider_name
        self.model = model
        self.max_steps = max_steps
        self.max_retries = max_retries
        self.prompt_factory = prompt_factory or RuntimePromptFactory()
        self.context_engine = context_engine or ContextEngine(
            inference=inference,
            model=model,
            provider_name=provider_name,
            prompt_factory=self.prompt_factory,
            workspace_root=storage.db_path.parent.parent.as_posix(), # Resolves to the project root
        )
        self.memory_manager = memory_manager or MemoryManager(
            storage=storage,
            inference=inference,
            model=model,
            provider_name=provider_name,
            prompt_factory=self.prompt_factory,
        )
        self.working_memory_manager = working_memory_manager or WorkingMemoryManager(
            storage=storage,
            inference=inference,
            model=model,
            provider_name=provider_name,
            prompt_factory=self.prompt_factory,
        )

    async def execute(
        self,
        session_id: str,
        objective: str,
        on_event: RuntimeCallback | None = None,
    ) -> AgentRun:
        def emit(event_type: str, **kwargs: Any) -> None:
            if on_event:
                on_event({"type": event_type, "timestamp": time.perf_counter(), **kwargs})

        # Reconstruct session history
        history: list[ChatMessage] = []
        previous_runs = self.storage.list_runs_for_session(session_id)
        # Only take last 5 runs to avoid initial overflow before compaction
        for prev_run in previous_runs[-5:]:
            history.append(ChatMessage(role="user", content=prev_run.objective))
            steps = self.storage.list_run_steps(prev_run.id)
            for step in steps:
                if step.action and step.action.type == "final":
                    history.append(ChatMessage(role="assistant", content=step.action.final_response or ""))
                    break

        # Load WMS state and summary
        wms_state = self.working_memory_manager.get_or_create_state(session_id, objective)
        wms_summary = self.working_memory_manager.get_summary(session_id)

        run = self.storage.create_run(AgentRun(session_id=session_id, objective=objective))
        steps: list[RunStep] = []
        prompts = self.prompt_factory.build(
            objective=objective,
            available_tools=self.executor.available_tools(),
            tool_metadata=self.executor.get_tool_metadata(),
        )
        # Initial conversation includes history
        conversation: list[ChatMessage] = [
            ChatMessage(role="system", content=prompts.system_prompt),
            ChatMessage(role="user", content=prompts.task_prompt),
            *history,
            ChatMessage(role="user", content=prompts.context_prompt),
            ChatMessage(role="user", content=prompts.tool_prompt),
        ]
        schema = {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {"type": "string"},
                "reasoning": {"type": "string"},
                "current_step": {"type": "string"},
                "pending_steps": {"type": "array", "items": {"type": "string"}},
                "tool": {"type": "string"},
                "args": {"type": "object"},
                "message": {"type": "string"},
            },
        }

        try:
            successful_tool_calls = 0
            for _ in range(self.max_steps):
                step_started = time.perf_counter()
                emit("step_start")
                
                emit("thought_start")
                action = await self._next_action(conversation, schema, prompts.repair_prompt, session_id, wms_state, wms_summary)
                emit("thought_end", action=action)

                if action.type == "final":
                    if self._requires_tool_first(objective) and successful_tool_calls == 0:
                        conversation.append(
                            ChatMessage(
                                role="user",
                                content=(
                                    "Invalid final action: this objective requires at least one tool_call "
                                    "before final. Use an available tool now."
                                ),
                            )
                        )
                        emit("error", message="Final response rejected: tool call required first.")
                        continue
                    
                    # Update WMS State
                    await self.working_memory_manager.update_state_after_step(
                        session_id=session_id,
                        action_type="final",
                        tool_name=None,
                        args=None,
                        observation={"message": action.final_response},
                        reasoning=action.reasoning,
                        current_step=action.current_step,
                        pending_steps=action.pending_steps
                    )

                    step = RunStep(
                        run_id=run.id,
                        reasoning="Final response selected.",
                        action=action,
                        observation={"message": action.final_response},
                        status=StepStatus.COMPLETED,
                        duration_ms=int((time.perf_counter() - step_started) * 1000),
                    )
                    self.storage.create_run_step(step)
                    steps.append(step)
                    run.status = RunStatus.COMPLETED
                    run.completed_at = utc_now()
                    self.storage.update_run_status(run.id, run.status, run.completed_at)
                    await self.memory_manager.extract_and_store(run, steps)
                    
                    # Periodic summary refresh
                    await self.working_memory_manager.refresh_summary(session_id, conversation)
                    
                    emit("run_complete", status="COMPLETED")
                    return run

                emit("tool_start", tool=action.tool_name, args=action.args)
                observation = await self.executor.execute(action)
                emit("tool_end", tool=action.tool_name, success=observation.get("success"))

                # Update WMS State
                await self.working_memory_manager.update_state_after_step(
                    session_id=session_id,
                    action_type="tool_call",
                    tool_name=action.tool_name,
                    args=action.args,
                    observation=observation,
                    reasoning=action.reasoning,
                    current_step=action.current_step,
                    pending_steps=action.pending_steps
                )

                if observation.get("success"):
                    successful_tool_calls += 1
                step = RunStep(
                    run_id=run.id,
                    reasoning=f"Executed tool '{action.tool_name}'.",
                    action=action,
                    observation=observation,
                    status=StepStatus.COMPLETED if observation.get("success") else StepStatus.FAILED,
                    duration_ms=int((time.perf_counter() - step_started) * 1000),
                )
                self.storage.create_run_step(step)
                steps.append(step)
                conversation.append(
                    ChatMessage(
                        role="assistant",
                        content=json.dumps(
                            {
                                "type": "tool_result",
                                "tool": action.tool_name,
                                "result": self._compact_observation_for_context(observation),
                            }
                        ),
                    )
                )
            run.status = RunStatus.FAILED
            run.completed_at = utc_now()
            self.storage.update_run_status(run.id, run.status, run.completed_at)
            await self.memory_manager.extract_and_store(run, steps)
            emit("run_complete", status="FAILED", message="Max steps reached.")
            return run
        except Exception as exc:
            emit("error", message=str(exc))
            step = RunStep(
                run_id=run.id,
                reasoning="Runtime failure.",
                action=None,
                observation={
                    "error": str(exc),
                    "error_type": type(exc).__name__,
                    "traceback": traceback.format_exc(),
                },
                status=StepStatus.FAILED,
                duration_ms=0,
            )
            self.storage.create_run_step(step)
            steps.append(step)
            run.status = RunStatus.FAILED
            run.completed_at = utc_now()
            self.storage.update_run_status(run.id, run.status, run.completed_at)
            await self.memory_manager.extract_and_store(run, steps)
            emit("run_complete", status="FAILED", message=str(exc))
            return run

    async def _next_action(
        self,
        conversation: list[ChatMessage],
        schema: dict,
        repair_prompt: str,
        session_id: str,
        state: SessionState | None = None,
        summary: SessionSummary | None = None,
    ) -> PlannedAction:
        last_error: Exception | None = None

        # Retrieve memories
        workspace_id = self._get_workspace_id_for_session(session_id)
        memories = self.memory_manager.retrieve(workspace_id, session_id)

        for _ in range(self.max_retries + 1):
            compacted_conversation = await self.context_engine.compact(conversation, memories, state, summary)
            request = ChatRequest(
                model=self.model,
                messages=compacted_conversation,
                response_schema=schema,
                temperature=0.0,
            )
            try:
                result = await self.inference.generate(self.provider_name, request)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                conversation.append(
                    ChatMessage(
                        role="user",
                        content=(
                            f"Inference error: {type(exc).__name__}. "
                            "Retry and return a valid JSON action."
                        ),
                    )
                )
                continue
            payload = result.structured
            if payload is None:
                last_error = ValueError("Structured output missing.")
                conversation.append(ChatMessage(role="user", content="Return valid JSON object only."))
                continue
            try:
                action = self.planner.plan(payload)
                self.validator.validate(action)
                if action.type == "tool_call":
                    available = set(self.executor.available_tools())
                    if available and action.tool_name not in available:
                        raise ValueError(
                            f"Unknown tool '{action.tool_name}'. Use one of: {', '.join(sorted(available))}"
                        )
                return action
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                conversation.append(
                    ChatMessage(
                        role="user",
                        content=f"Invalid action: {exc}. Return valid action JSON only.",
                    )
                )
                conversation.append(
                    ChatMessage(
                        role="user",
                        content=f"Repair guidance: {repair_prompt}",
                    )
                )
        raise RuntimeError(f"Could not get valid action from model: {last_error}")

    def _compact_observation_for_context(self, observation: dict) -> dict:
        compact = dict(observation)
        for key in ("content", "stdout", "stderr"):
            value = compact.get(key)
            if isinstance(value, str):
                compact[key] = self._truncate_text(value, 1400)
        return compact

    def _truncate_text(self, text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        head = text[: max_chars // 2]
        tail = text[-(max_chars // 2) :]
        omitted = len(text) - len(head) - len(tail)
        return f"{head}\n\n... [omitted {omitted} chars] ...\n\n{tail}"

    def _get_workspace_id_for_session(self, session_id: str) -> str:
        with self.storage.connect() as conn:
            row = conn.execute("SELECT workspace_id FROM sessions WHERE id = ?", (session_id,)).fetchone()
            return row["workspace_id"] if row else "unknown"

    def _requires_tool_first(self, objective: str) -> bool:
        lowered = objective.lower()
        # More specific patterns to avoid forcing tools on simple queries
        patterns = [
            r"\bread\b.*\bfile\b",
            r"\bwrite\b.*\bfile\b",
            r"\bedit\b.*\bfile\b",
            r"\bshow\b.*\bcode\b",
            r"\blist\b.*\bfiles\b",
            r"\brun\b.*\btests\b",
            r"\bsearch\b",
            r"\bfind\b",
            r"\bgit\b",
        ]
        return any(re.search(p, lowered) for p in patterns)
