from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from aksis.shared.types import new_id, utc_now


class RunStatus(str, Enum):
    RUNNING = "RUNNING"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class StepStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class PlannedAction:
    type: str
    tool_name: str | None = None
    args: dict[str, Any] | None = None
    final_response: str | None = None
    reasoning: str = ""
    current_step: str = ""
    pending_steps: list[str] = field(default_factory=list)


@dataclass
class AgentRun:
    session_id: str
    objective: str
    status: RunStatus = RunStatus.RUNNING
    id: str = field(default_factory=new_id)
    started_at: datetime = field(default_factory=utc_now)
    completed_at: datetime | None = None


@dataclass
class RunStep:
    run_id: str
    reasoning: str
    action: PlannedAction | None
    observation: dict[str, Any] | None
    status: StepStatus
    created_at: datetime = field(default_factory=utc_now)
    duration_ms: int = 0
    id: str = field(default_factory=new_id)
