from __future__ import annotations

import json
import re
import time
import traceback

from aksis.inference.manager import InferenceManager
from aksis.inference.models import ChatMessage, ChatRequest
from aksis.prompts.runtime import RuntimePromptFactory
from aksis.runtime.executor import ToolExecutor
from aksis.runtime.models import AgentRun, PlannedAction, RunStatus, RunStep, StepStatus
from aksis.runtime.planner import Planner
from aksis.runtime.validator import ActionValidator
from aksis.shared.types import utc_now
from aksis.storage.sqlite import SQLiteStorage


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

    async def execute(self, session_id: str, objective: str) -> AgentRun:
        run = self.storage.create_run(AgentRun(session_id=session_id, objective=objective))
        prompts = self.prompt_factory.build(
            objective=objective,
            available_tools=self.executor.available_tools(),
        )
        conversation: list[ChatMessage] = [
            ChatMessage(role="system", content=prompts.system_prompt),
            ChatMessage(role="user", content=prompts.task_prompt),
            ChatMessage(role="user", content=prompts.context_prompt),
            ChatMessage(role="user", content=prompts.tool_prompt),
        ]
        schema = {
            "type": "object",
            "required": ["type"],
            "properties": {
                "type": {"type": "string"},
                "tool": {"type": "string"},
                "args": {"type": "object"},
                "message": {"type": "string"},
            },
        }

        try:
            successful_tool_calls = 0
            for _ in range(self.max_steps):
                step_started = time.perf_counter()
                action = await self._next_action(conversation, schema, prompts.repair_prompt)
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
                        continue
                    self.storage.create_run_step(
                        RunStep(
                            run_id=run.id,
                            reasoning="Final response selected.",
                            action=action,
                            observation={"message": action.final_response},
                            status=StepStatus.COMPLETED,
                            duration_ms=int((time.perf_counter() - step_started) * 1000),
                        )
                    )
                    run.status = RunStatus.COMPLETED
                    run.completed_at = utc_now()
                    self.storage.update_run_status(run.id, run.status, run.completed_at)
                    return run

                observation = await self.executor.execute(action)
                if observation.get("success"):
                    successful_tool_calls += 1
                self.storage.create_run_step(
                    RunStep(
                        run_id=run.id,
                        reasoning=f"Executed tool '{action.tool_name}'.",
                        action=action,
                        observation=observation,
                        status=StepStatus.COMPLETED if observation.get("success") else StepStatus.FAILED,
                        duration_ms=int((time.perf_counter() - step_started) * 1000),
                    )
                )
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
            return run
        except Exception as exc:
            self.storage.create_run_step(
                RunStep(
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
            )
            run.status = RunStatus.FAILED
            run.completed_at = utc_now()
            self.storage.update_run_status(run.id, run.status, run.completed_at)
            return run

    async def _next_action(
        self,
        conversation: list[ChatMessage],
        schema: dict,
        repair_prompt: str,
    ) -> PlannedAction:
        last_error: Exception | None = None
        for _ in range(self.max_retries + 1):
            request = ChatRequest(
                model=self.model,
                messages=conversation,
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

    def _requires_tool_first(self, objective: str) -> bool:
        lowered = objective.lower()
        patterns = [
            r"\bread\b",
            r"\bfile\b",
            r"\bcode\b",
            r"\brepo\b",
            r"\bsummar",
            r"\bsearch\b",
            r"\bfind\b",
            r"\bgit\b",
            r"\bcreate\b.*\bfile\b",
            r"\bwrite\b.*\bfile\b",
        ]
        return any(re.search(p, lowered) for p in patterns)
