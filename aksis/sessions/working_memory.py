from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from aksis.shared.types import utc_now


@dataclass
class SessionState:
    session_id: str
    goal: str = ""
    status: str = "active"  # active | blocked | completed
    completed_steps: list[str] = field(default_factory=list)
    pending_steps: list[str] = field(default_factory=list)
    current_step: str = ""
    working_context: dict[str, Any] = field(default_factory=dict)
    last_action: str = ""
    last_result: str = ""
    failures: list[str] = field(default_factory=list)
    updated_at: datetime = field(default_factory=utc_now)


@dataclass
class SessionSummary:
    session_id: str
    summary_text: str = ""
    key_decisions: list[str] = field(default_factory=list)
    updated_at: datetime = field(default_factory=utc_now)
